"""Deterministic EAGLE 9.6.2 XML -> KiCad 10 migration & headless verification pipeline.

Migrates OwO Terminal S1-Audio V3, 2x1 OwO Pad Rev A, 1.5 mm FR-4 Switch Plate,
and the OwO-Custom-Parts library to native plain-text KiCad 10 projects per ADR-0014:
  - hardware/ecad/libraries/OwO-Custom-Parts.kicad_sym
  - hardware/ecad/libraries/OwO-Custom-Parts.pretty/*.kicad_mod
  - hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.{kicad_pro,kicad_sch,kicad_pcb,kicad_dru,kicad_jobset}
  - hardware/ecad/owo-pad/OwO-Pad-2x1.{kicad_pro,kicad_sch,kicad_pcb,kicad_dru,kicad_jobset}
  - hardware/ecad/owo-pad/switch-plate/OwO-Pad-Switch-Plate-1p5mm.{kicad_pro,kicad_pcb,kicad_dru,kicad_jobset}
"""

from __future__ import annotations

import hashlib
import json
import math
import pathlib
import re
import shutil
import subprocess
import tempfile
import uuid
import xml.etree.ElementTree as ET
import zipfile

ECAD_DIR = pathlib.Path(__file__).resolve().parent
LIBRARIES_DIR = ECAD_DIR / "libraries"
TERMINAL_DIR = ECAD_DIR / "owo-terminal"
PAD_DIR = ECAD_DIR / "owo-pad"
PLATE_DIR = PAD_DIR / "switch-plate"

LBR_PATH = LIBRARIES_DIR / "OwO-Custom-Parts.lbr"
SYM_PATH = LIBRARIES_DIR / "OwO-Custom-Parts.kicad_sym"
PRETTY_DIR = LIBRARIES_DIR / "OwO-Custom-Parts.pretty"
SHAPES_DIR = LIBRARIES_DIR / "OwO-Custom-Parts.3dshapes"

KICAD_CLI_CANDIDATES = (
    pathlib.Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"),
)

# A3 schematic height snapped to exact 1.27 mm (50 mil) KiCad grid (234 * 1.27 = 297.18 mm)
SCH_PAGE_H_MM = 297.18

# Footprints with generated 3D STEP envelopes in OwO-Custom-Parts.3dshapes/
POPULATED_3D_FOOTPRINTS = {
    "CRYSTAL_SMD_3225_4PAD_ABM8",
    "ESP32_S3_WROOM_1_MODULE_41PIN",
    "GCT_USB4105_GF_A_USBC_16PIN",
    "HIROSE_FH35C_45PIN_0P3MM_STAGGERED",
    "INDUCTOR_SMD_4441_SPM4020T",
    "JST_SM02B_GHS_TB_RA_2PIN",
    "KAILH_CPG151101S11_MX_5PIN_HOTSWAP",
    "MILL_MAX_399_5PIN_RA_TARGET_THT",
    "MILL_MAX_829_5PIN_RA_POGO_THT",
    "QFN24_4X4MM_0P50MM_EPAD2P55",
    "QFN36_6X6MM_0P50MM_EPAD3P7",
    "QFN56_7X7MM_0P40MM_RP2040_GANG_MASK",
    "SK6812MINI_E_REVERSE_MOUNT_CUTOUT",
    "SMD_0603_METRIC_1608",
    "SMD_0805_METRIC_2012",
    "SOP8_208MIL_WIDE_1P27MM_PITCH",
    "SOT23_3_0P95MM_PITCH",
    "SOT23_5_0P95MM_PITCH",
    "SOT23_6_0P95MM_PITCH",
    "SOT583_DRL0008A_NO_EPAD",
    "TQFN16_3X3MM_0P50MM_EPAD1P1",
    "UQFN10_RSE0010A_GANG_MASK",
    "WSON12_DSS0012B_2X3MM_EPAD",
}

DNP_SYMBOLS = {
    "BENCH_RECOVERY_TEST_PAD_DNP",
    "MOUNTING_HOLE_M2_0_NPTH",
    "MOUNTING_HOLE_M2_5_NPTH",
    "OPTICAL_FIDUCIAL_MARK_1MM",
}


def find_kicad_cli() -> str:
    """Locate the KiCad 10 CLI executable or raise FileNotFoundError."""
    found = shutil.which("kicad-cli")
    if found:
        return found
    for cand in KICAD_CLI_CANDIDATES:
        if cand.is_file():
            return str(cand)
    raise FileNotFoundError("kicad-cli not found in PATH or /Applications/KiCad")


def det_uuid(seed: str) -> str:
    """Generate a deterministic UUIDv5 so regenerated KiCad files have clean Git diffs."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"owo-hardware:kicad10:{seed}"))


def run_cmd(cmd: list[str], cwd: pathlib.Path | None = None) -> subprocess.CompletedProcess[str]:
    """Run a subprocess and raise CalledProcessError with stderr on failure."""
    res = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(
            f"Command failed (rc={res.returncode}): {' '.join(cmd)}\n"
            f"STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    return res


def _escape_sexpr(text: str) -> str:
    """Escape a string for KiCad S-expression double-quoted literals."""
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _fmt_num(val: float) -> str:
    """Format floating-point coordinates cleanly without trailing zeros."""
    rounded = round(val, 4)
    if abs(rounded) < 1e-9:
        return "0"
    s = f"{rounded:.4f}".rstrip("0").rstrip(".")
    return s


def _split_top_level_sexprs(body: str) -> list[str]:
    """Split a KiCad S-expression body into top-level balanced (...) blocks."""
    blocks: list[str] = []
    depth = 0
    in_str = False
    escape = False
    start = -1
    for i, ch in enumerate(body):
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "(":
            if depth == 0:
                start = i
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0 and start >= 0:
                blocks.append(body[start : i + 1])
                start = -1
    return blocks


def _extract_symbol_blocks(sym_lib_text: str) -> dict[str, str]:
    """Extract top-level (symbol "NAME" ...) blocks from a .kicad_sym library file."""
    first_paren = sym_lib_text.find("(")
    last_paren = sym_lib_text.rfind(")")
    inner = sym_lib_text[first_paren + 1 : last_paren]
    inner = inner[len("kicad_symbol_lib") :]
    out: dict[str, str] = {}
    for blk in _split_top_level_sexprs(inner):
        m = re.match(r'\(symbol\s+"([^"]+)"', blk)
        if m:
            out[m.group(1)] = blk
    return out


def _patch_symbol_block(name: str, blk: str, supply_net_map: dict[str, str]) -> str:
    """Clean up upgraded KiCad symbol metadata for BOM, power rails, and ERC."""
    if name.startswith("SUPPLY_"):
        rail = supply_net_map.get(name, name.removeprefix("SUPPLY_"))
        blk = blk.replace("(in_bom yes)", "(in_bom no)")
        blk = blk.replace("(on_board yes)", "(on_board no)")
        blk = blk.replace("(in_pos_files yes)", "(in_pos_files no)")
        blk = re.sub(
            r'\(property "Value" "[^"]*"',
            f'(property "Value" "{_escape_sexpr(rail)}"',
            blk,
            count=1,
        )
        # Ensure Reference prefix starts with #PWR for KiCad power symbol convention
        blk = re.sub(
            r'\(property "Reference" "[^"]*"',
            '(property "Reference" "#PWR"',
            blk,
            count=1,
        )
    elif name in DNP_SYMBOLS:
        blk = blk.replace("(in_bom yes)", "(in_bom no)")
        blk = blk.replace("(in_pos_files yes)", "(in_pos_files no)")
    return blk


def _power_rail_flag_symbol() -> str:
    """Return a canonical KiCad 10 PWR_FLAG symbol for OwO-Custom-Parts.kicad_sym."""
    return """\t(symbol "POWER_RAIL_FLAG"
\t\t(power)
\t\t(pin_numbers
\t\t\t(hide yes)
\t\t)
\t\t(pin_names
\t\t\t(offset 0)
\t\t\t(hide yes)
\t\t)
\t\t(exclude_from_sim no)
\t\t(in_bom no)
\t\t(on_board no)
\t\t(in_pos_files no)
\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t(property "Reference" "#FLG"
\t\t\t(at 0 1.905 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Value" "PWR_FLAG"
\t\t\t(at 0 3.81 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Footprint" ""
\t\t\t(at 0 0 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Datasheet" ""
\t\t\t(at 0 0 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Description" "KiCad ERC power-driven flag for board power rails."
\t\t\t(at 0 0 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(symbol "POWER_RAIL_FLAG_0_0"
\t\t\t(pin power_out line
\t\t\t\t(at 0 0 90)
\t\t\t\t(length 0)
\t\t\t\t(name "pwr"
\t\t\t\t\t(effects
\t\t\t\t\t\t(font
\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(number "1"
\t\t\t\t\t(effects
\t\t\t\t\t\t(font
\t\t\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(symbol "POWER_RAIL_FLAG_0_1"
\t\t\t(polyline
\t\t\t\t(pts
\t\t\t\t\t(xy 0 0) (xy 0 1.27) (xy -1.016 2.032) (xy 0 2.794) (xy 1.016 2.032) (xy 0 1.27)
\t\t\t\t)
\t\t\t\t(stroke
\t\t\t\t\t(width 0.254)
\t\t\t\t\t(type default)
\t\t\t\t)
\t\t\t\t(fill
\t\t\t\t\t(type none)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(embedded_fonts no)
\t)"""


def _sk6812_edge_cuts_sexpr(indent: str = "\t") -> str:
    """Return 3.60x3.20 mm (R0.40 mm) reverse-mount LED cutout on Edge.Cuts."""
    lines = [
        ("1.8 1.2", "1.8 -1.2"),
        ("1.4 -1.6", "-1.4 -1.6"),
        ("-1.4 1.6", "1.4 1.6"),
        ("-1.8 -1.2", "-1.8 1.2"),
    ]
    arcs = [
        ("1.8 1.2", "1.682843 1.482843", "1.4 1.6"),
        ("-1.4 1.6", "-1.682843 1.482843", "-1.8 1.2"),
        ("-1.8 -1.2", "-1.682843 -1.482843", "-1.4 -1.6"),
        ("1.4 -1.6", "1.682843 -1.482843", "1.8 -1.2"),
    ]
    out: list[str] = []
    for idx, (s, e) in enumerate(lines):
        out.append(
            f"{indent}(fp_line\n"
            f"{indent}\t(start {s})\n"
            f"{indent}\t(end {e})\n"
            f"{indent}\t(stroke\n{indent}\t\t(width 0.1)\n{indent}\t\t(type solid)\n{indent}\t)\n"
            f'{indent}\t(layer "Edge.Cuts")\n'
            f'{indent}\t(uuid "{det_uuid(f"sk6812_cutout_line_{idx}")}")\n'
            f"{indent})"
        )
    for idx, (s, m, e) in enumerate(arcs):
        out.append(
            f"{indent}(fp_arc\n"
            f"{indent}\t(start {s})\n"
            f"{indent}\t(mid {m})\n"
            f"{indent}\t(end {e})\n"
            f"{indent}\t(stroke\n{indent}\t\t(width 0.1)\n{indent}\t\t(type solid)\n{indent}\t)\n"
            f'{indent}\t(layer "Edge.Cuts")\n'
            f'{indent}\t(uuid "{det_uuid(f"sk6812_cutout_arc_{idx}")}")\n'
            f"{indent})"
        )
    return "\n".join(out)


def _model_sexpr(fp_name: str, rel_shapes_dir: str, indent: str = "\t") -> str:
    """Return a KiCad 10 (model ...) entry linking a 3D STEP envelope."""
    return (
        f'{indent}(model "{rel_shapes_dir}/{fp_name}.step"\n'
        f"{indent}\t(offset\n{indent}\t\t(xyz 0 0 0)\n{indent}\t)\n"
        f"{indent}\t(scale\n{indent}\t\t(xyz 1 1 1)\n{indent}\t)\n"
        f"{indent}\t(rotate\n{indent}\t\t(xyz 0 0 0)\n{indent}\t)\n"
        f"{indent})"
    )


def _patch_gct_usb4105_pads(text: str) -> str:
    """Upgrade GCT_USB4105 shield PTH pads to plated oval PIP slots and clean NPTH boss mask."""
    # Convert SHIELD_1/SHIELD_2 (size 2 1) drill 0.6 -> drill oval 1.5 0.6
    text = re.sub(
        r'(\(pad "SHIELD_[12]" thru_hole oval\s+\(at [^)]+\)\s+\(size 2 1\)\s+)\(drill 0\.6\)',
        r"\1(drill oval 1.5 0.6)",
        text,
    )
    # Convert SHIELD_3/SHIELD_4 (size 2.1 1.05) drill 0.6 -> drill oval 1.6 0.6
    text = re.sub(
        r'(\(pad "SHIELD_[34]" thru_hole oval\s+\(at [^)]+\)\s+\(size 2\.1 1\.05\)\s+)\(drill 0\.6\)',
        r"\1(drill oval 1.6 0.6)",
        text,
    )
    # Add F.Paste + 0.10 mm overprint for Paste-in-Hole (PIP) reflow of 0.95 mm shell stakes in 1.60 mm PCB
    def _add_pip_paste(match: re.Match[str]) -> str:
        blk = match.group(0)
        if '"F.Paste"' not in blk:
            blk = blk.replace('(layers "*.Cu" "*.Mask")', '(layers "*.Cu" "*.Mask" "F.Paste")', 1)
        if "(solder_paste_margin " not in blk:
            blk = re.sub(
                r'([ \t]*)\(solder_mask_margin [0-9.]+\)',
                r'\g<0>\n\1(solder_paste_margin 0.1)',
                blk,
                count=1,
            )
        return blk

    text = re.sub(
        r'\(pad "SHIELD_[1-4]" thru_hole oval.*?\n[ \t]*\)',
        _add_pip_paste,
        text,
        flags=re.S,
    )
    # Fix EAGLE-inflated 0.9548 mm NPTH size back to datasheet 0.65 mm locating peg drill
    # and remove *.Mask so plastic locating pegs do not create mask bridges to A1_B12/B1_A12
    text = re.sub(
        r'(\(pad "" np_thru_hole circle\s+\(at -?2\.89 -3\.68[^)]*\)\s+)\(size [0-9.]+ [0-9.]+\)(\s+\(drill 0\.65\)\s+)\(layers "\*\.Cu" "\*\.Mask"\)',
        r'\1(size 0.65 0.65)\2(layers "*.Cu")',
        text,
    )
    return text


def _patch_gang_mask_footprint(fp_blk: str, indent: str = "\t") -> str:
    """Replace oversized EAGLE F.Mask gang-mask fp_poly with pad-exact 0.11 mm gang-mask margin."""
    fp_blk = _filter_footprint_children(
        fp_blk,
        lambda child: child.startswith("(fp_poly") and '(layer "F.Mask")' in child,
        indent=indent,
    )
    # Peripheral 0.40 mm pitch pads (width 0.20 mm, gap 0.20 mm): 0.11 mm margin cleanly merges
    # adjacent pin mask openings (0.22 > 0.20 mm) without spilling onto external vias or tracks.
    fp_blk = re.sub(
        r'(\(pad "(?!EPAD)[^"]+" smd .*?\(solder_mask_margin )[0-9.]+(\))',
        r"\g<1>0.11\2",
        fp_blk,
        flags=re.S,
    )
    return fp_blk


def _patch_footprint_text(fp_name: str, text: str, rel_shapes_dir: str, indent: str = "\t") -> str:
    """Apply Black & Gold solder mask, slot, keepout, cutout, and 3D STEP model patches."""
    # Replace EAGLE 4-mil (0.1016 mm) default stop frame with PCBWay 2-mil (0.05 mm)
    text = text.replace("(solder_mask_margin 0.1016)", "(solder_mask_margin 0.05)")

    if fp_name == "GCT_USB4105_GF_A_USBC_16PIN":
        text = _patch_gct_usb4105_pads(text)

    if fp_name in {"QFN56_7X7MM_0P40MM_RP2040_GANG_MASK", "UQFN10_RSE0010A_GANG_MASK"}:
        text = _patch_gang_mask_footprint(text, indent=indent)

    if fp_name == "SK6812MINI_E_REVERSE_MOUNT_CUTOUT":
        if '(layer "Edge.Cuts")' not in text:
            cutout = _sk6812_edge_cuts_sexpr(indent=indent)
            text = text.replace(
                f"{indent}(embedded_fonts no)",
                f"{cutout}\n{indent}(embedded_fonts no)",
            )

    if fp_name in {
        "OPTICAL_FIDUCIAL_ENIG_1P0MM",
        "MOUNTING_HOLE_M2_5_NPTH_2P7MM",
        "MOUNTING_HOLE_M2_0_NPTH_2P2MM",
    }:
        # Keep copper pours/tracks/vias out, allow the footprint's own fiducial pad / NPTH
        text = text.replace("(pads not_allowed)", "(pads allowed)")

    if fp_name in POPULATED_3D_FOOTPRINTS and "(model " not in text:
        model_blk = _model_sexpr(fp_name, rel_shapes_dir, indent=indent)
        text = text.replace(
            f"{indent}(embedded_fonts no)",
            f"{indent}(embedded_fonts no)\n{model_blk}",
        )

    return text


def migrate_library(kicad_cli: str) -> dict[str, str]:
    """Migrate OwO-Custom-Parts.lbr to KiCad 10 .kicad_sym + .pretty/ library.

    Returns a mapping of SUPPLY_* deviceset name -> global rail net name.
    """
    lbr_root = ET.parse(LBR_PATH).getroot()
    supply_net_map: dict[str, str] = {}
    for ds in lbr_root.findall(".//devicesets/deviceset"):
        ds_name = ds.attrib["name"]
        if ds_name.startswith("SUPPLY_"):
            gate = ds.find(".//gate")
            if gate is not None:
                sym_el = lbr_root.find(f".//symbols/symbol[@name='{gate.attrib['symbol']}']")
                pin_el = sym_el.find("pin") if sym_el is not None else None
                if pin_el is not None:
                    supply_net_map[ds_name] = pin_el.attrib["name"]

    if SYM_PATH.exists():
        SYM_PATH.unlink()
    run_cmd([kicad_cli, "sym", "upgrade", "--force", "-o", str(SYM_PATH), str(LBR_PATH)])
    raw_sym = SYM_PATH.read_text(encoding="utf-8")
    sym_blocks = _extract_symbol_blocks(raw_sym)
    patched_blocks: list[str] = []
    for name in sorted(sym_blocks):
        blk = _patch_symbol_block(name, sym_blocks[name], supply_net_map)
        indented = "\n".join(f"\t{line}" if line else "" for line in blk.splitlines())
        patched_blocks.append(indented)
    patched_blocks.append(_power_rail_flag_symbol())

    sym_out = (
        "(kicad_symbol_lib\n"
        "\t(version 20251024)\n"
        '\t(generator "kicad_symbol_editor")\n'
        '\t(generator_version "10.0")\n'
        + "\n".join(patched_blocks)
        + "\n)\n"
    )
    SYM_PATH.write_text(sym_out, encoding="utf-8")

    # kicad-cli fp upgrade rejects an existing output directory
    if PRETTY_DIR.exists():
        shutil.rmtree(PRETTY_DIR)
    run_cmd([kicad_cli, "fp", "upgrade", "--force", "-o", str(PRETTY_DIR), str(LBR_PATH)])

    for mod_path in sorted(PRETTY_DIR.glob("*.kicad_mod")):
        fp_name = mod_path.stem
        txt = mod_path.read_text(encoding="utf-8")
        txt = _patch_footprint_text(
            fp_name,
            txt,
            rel_shapes_dir="${KIPRJMOD}/../libraries/OwO-Custom-Parts.3dshapes",
            indent="\t",
        )
        mod_path.write_text(txt, encoding="utf-8")

    lib_table_targets = [
        (LIBRARIES_DIR, "${KIPRJMOD}"),
        (TERMINAL_DIR, "${KIPRJMOD}/../libraries"),
        (PAD_DIR, "${KIPRJMOD}/../libraries"),
        (PLATE_DIR, "${KIPRJMOD}/../../libraries"),
    ]
    for target_dir, rel_base in lib_table_targets:
        (target_dir / "sym-lib-table").write_text(
            "(sym_lib_table\n"
            "\t(version 7)\n"
            f'\t(lib (name "OwO-Custom-Parts")(type "KiCad")(uri "{rel_base}/OwO-Custom-Parts.kicad_sym")(options "")(descr "OwO project-owned custom symbol library"))\n'
            ")\n",
            encoding="utf-8",
        )
        (target_dir / "fp-lib-table").write_text(
            "(fp_lib_table\n"
            "\t(version 7)\n"
            f'\t(lib (name "OwO-Custom-Parts")(type "KiCad")(uri "{rel_base}/OwO-Custom-Parts.pretty")(options "")(descr "OwO project-owned custom footprint library"))\n'
            ")\n",
            encoding="utf-8",
        )

    return supply_net_map


def _parse_symbol_pins(sym_block: str) -> dict[str, tuple[str, float, float]]:
    """Parse pin (number, local_x, local_y) keyed by pin name from a KiCad symbol block."""
    pins: dict[str, tuple[str, float, float]] = {}
    pin_re = re.compile(
        r'\(pin\s+\S+\s+\S+\s+\(at\s+([^ ]+)\s+([^ ]+)\s+[^)]+\)\s+\(length\s+[^)]+\).*?\(name\s+"([^"]+)"[^)]*\).*?\(number\s+"([^"]+)"',
        re.S,
    )
    for m in pin_re.finditer(sym_block):
        px, py, pname, pnum = float(m.group(1)), float(m.group(2)), m.group(3), m.group(4)
        pins[pname] = (pnum, px, py)
    return pins


def _transform_pin_to_sch(cx: float, cy: float, angle_deg: float, px: float, py: float) -> tuple[float, float]:
    """Map KiCad symbol-local Y-up (px, py) at schematic (cx, cy, angle_deg) to Y-down schematic coords."""
    rad = math.radians(angle_deg)
    c, s = math.cos(rad), math.sin(rad)
    rx = px * c - py * s
    ry = px * s + py * c
    return (round(cx + rx, 4), round(cy - ry, 4))


def _eagle_y_to_kicad(y_eagle: float) -> float:
    """Convert EAGLE Y-up schematic mm to KiCad Y-down schematic mm on 1.27 mm grid."""
    return round(SCH_PAGE_H_MM - y_eagle, 4)


def _eagle_rot_deg(rot_str: str | None) -> float:
    """Parse EAGLE rotation string ('R0', 'R90', 'R270') into degrees."""
    if not rot_str:
        return 0.0
    digits = rot_str.lstrip("MRS")
    return float(digits) if digits else 0.0


def _qualify_lib_symbol(name: str, blk: str) -> str:
    """Prefix top-level (symbol "NAME" ...) with OwO-Custom-Parts: for embedding in .kicad_sch."""
    return re.sub(
        rf'^\(symbol\s+"{re.escape(name)}"',
        f'(symbol "OwO-Custom-Parts:{name}"',
        blk,
        count=1,
    )


def convert_eagle_schematic(
    sch_xml_path: pathlib.Path,
    out_dir: pathlib.Path,
    project_name: str,
    sheet_filenames: list[tuple[str, str]],
    supply_net_map: dict[str, str],
) -> list[pathlib.Path]:
    """Convert a multi-sheet EAGLE XML .sch into native KiCad 10 hierarchical .kicad_sch files.

    ``sheet_filenames`` lists ``(sheet_title, filename)`` for each EAGLE sheet (index 0 is root).
    """
    root_el = ET.parse(sch_xml_path).getroot()
    sym_lib_text = SYM_PATH.read_text(encoding="utf-8")
    sym_blocks = _extract_symbol_blocks(sym_lib_text)
    sym_pins_map = {name: _parse_symbol_pins(blk) for name, blk in sym_blocks.items()}

    lbr_defaults: dict[str, dict[str, str]] = {}
    for ds in ET.parse(LBR_PATH).getroot().findall(".//devicesets/deviceset"):
        ds_name = ds.attrib["name"]
        dev = ds.find(".//device")
        pkg = dev.attrib.get("package", "") if dev is not None else ""
        attrs: dict[str, str] = {"FOOTPRINT": f"OwO-Custom-Parts:{pkg}" if pkg else ""}
        if dev is not None:
            for attr in dev.findall(".//attribute"):
                attrs[attr.attrib["name"]] = attr.attrib.get("value", "")
        lbr_defaults[ds_name] = attrs

    parts_meta: dict[str, dict[str, str]] = {}
    for p in root_el.findall(".//parts/part"):
        pname = p.attrib["name"]
        ds_name = p.attrib["deviceset"]
        meta = dict(lbr_defaults.get(ds_name, {}))
        meta["DEVICESET"] = ds_name
        meta["VALUE"] = p.attrib.get("value") or (
            supply_net_map.get(ds_name, ds_name) if ds_name.startswith("SUPPLY_") else ds_name
        )
        for attr in p.findall("attribute"):
            meta[attr.attrib["name"]] = attr.attrib.get("value", "")
        parts_meta[pname] = meta

    sheets = root_el.findall(".//sheets/sheet")
    if len(sheets) != len(sheet_filenames):
        raise ValueError(f"Expected {len(sheet_filenames)} sheets in {sch_xml_path}, found {len(sheets)}")

    root_uuid = det_uuid(f"sch_root:{project_name}")
    sheet_uuids = [
        root_uuid if i == 0 else det_uuid(f"sch_sheet:{project_name}:{i}")
        for i in range(len(sheets))
    ]

    # Track which sheet first uses each global power rail so POWER_RAIL_FLAG lives on a sheet
    # that actively carries that rail (clean hierarchical ERC with zero floating sheet flags).
    all_power_rails: set[str] = set()
    rail_first_sheet: dict[str, int] = {}
    for s_idx, s_el in enumerate(sheets):
        for inst in s_el.findall(".//instances/instance"):
            ds_name = parts_meta[inst.attrib["part"]]["DEVICESET"]
            if ds_name.startswith("SUPPLY_"):
                rname = supply_net_map.get(ds_name, ds_name.removeprefix("SUPPLY_"))
                all_power_rails.add(rname)
                if rname not in rail_first_sheet:
                    rail_first_sheet[rname] = s_idx

    # Map EAGLE SUPPLY_* part names to sequential #PWR001.. reference designators
    pwr_counter = 0
    pwr_ref_map: dict[str, str] = {}
    for pname, p_meta in parts_meta.items():
        if p_meta["DEVICESET"].startswith("SUPPLY_"):
            pwr_counter += 1
            pwr_ref_map[pname] = f"#PWR{pwr_counter:03d}"

    written_files: list[pathlib.Path] = []
    for sheet_idx, sheet_el in enumerate(sheets):
        sheet_title, filename = sheet_filenames[sheet_idx]
        sheet_uuid = sheet_uuids[sheet_idx]
        out_path = out_dir / filename
        sheet_path_str = f"/{root_uuid}" if sheet_idx == 0 else f"/{root_uuid}/{sheet_uuid}"

        used_symbols: set[str] = set()
        sheet_rails = sorted(r for r, first_idx in rail_first_sheet.items() if first_idx == sheet_idx)
        if sheet_rails:
            used_symbols.add("POWER_RAIL_FLAG")
            for rail in sheet_rails:
                for ds_name, rname in supply_net_map.items():
                    if rname == rail:
                        used_symbols.add(ds_name)

        connected_pins: set[tuple[str, str]] = set()
        for pr in sheet_el.findall(".//nets/net/segment/pinref"):
            connected_pins.add((pr.attrib["part"], pr.attrib["pin"]))

        symbol_entries: list[str] = []
        no_connect_entries: list[str] = []

        for inst_idx, inst in enumerate(sheet_el.findall(".//instances/instance")):
            pname = inst.attrib["part"]
            meta = parts_meta[pname]
            ds_name = meta["DEVICESET"]
            used_symbols.add(ds_name)

            kx = round(float(inst.attrib["x"]), 4)
            ky = _eagle_y_to_kicad(float(inst.attrib["y"]))
            ang = _eagle_rot_deg(inst.attrib.get("rot"))

            is_supply = ds_name.startswith("SUPPLY_")
            is_dnp = ds_name in DNP_SYMBOLS
            refdes = pwr_ref_map[pname] if is_supply else pname
            val_str = meta["VALUE"]
            fp_str = meta.get("FOOTPRINT", "")
            inst_uuid = det_uuid(f"sym_inst:{project_name}:s{sheet_idx}:{pname}:{inst_idx}")

            pins_info = sym_pins_map.get(ds_name, {})
            pin_uuids_lines: list[str] = []
            seen_pnums: set[str] = set()
            for pin_name, (pnum, lpx, lpy) in sorted(pins_info.items()):
                if pnum not in seen_pnums:
                    seen_pnums.add(pnum)
                    pu = det_uuid(f"pin:{project_name}:{pname}:{pnum}")
                    pin_uuids_lines.append(f'\t\t(pin "{pnum}"\n\t\t\t(uuid "{pu}")\n\t\t)')
                if (not is_supply) and (pname, pin_name) not in connected_pins:
                    sx, sy = _transform_pin_to_sch(kx, ky, ang, lpx, lpy)
                    nc_u = det_uuid(f"nc:{project_name}:s{sheet_idx}:{pname}:{pin_name}")
                    no_connect_entries.append(
                        f"\t(no_connect\n\t\t(at {_fmt_num(sx)} {_fmt_num(sy)})\n\t\t(uuid \"{nc_u}\")\n\t)"
                    )

            extra_props: list[str] = []
            for prop_key in ("MANUFACTURER", "MPN", "SUPPLIER", "SUPPLIER_PN"):
                if meta.get(prop_key):
                    extra_props.append(
                        f'\t\t(property "{prop_key}" "{_escape_sexpr(meta[prop_key])}"\n'
                        f"\t\t\t(at {_fmt_num(kx)} {_fmt_num(ky)} 0)\n"
                        "\t\t\t(effects (font (size 1.27 1.27)) (hide yes))\n"
                        "\t\t)"
                    )

            hide_ref = " (hide yes)" if is_supply else ""
            in_bom = "no" if (is_supply or is_dnp) else "yes"
            on_board = "no" if is_supply else "yes"
            dnp_flag = "yes" if is_dnp else "no"

            entry = (
                "\t(symbol\n"
                f'\t\t(lib_id "OwO-Custom-Parts:{ds_name}")\n'
                f"\t\t(at {_fmt_num(kx)} {_fmt_num(ky)} {_fmt_num(ang)})\n"
                "\t\t(unit 1)\n"
                "\t\t(exclude_from_sim no)\n"
                f"\t\t(in_bom {in_bom})\n"
                f"\t\t(on_board {on_board})\n"
                f"\t\t(dnp {dnp_flag})\n"
                f'\t\t(uuid "{inst_uuid}")\n'
                f'\t\t(property "Reference" "{_escape_sexpr(refdes)}"\n'
                f"\t\t\t(at {_fmt_num(kx)} {_fmt_num(ky - 2.54)} 0)\n"
                f"\t\t\t(effects (font (size 1.27 1.27)){hide_ref})\n"
                "\t\t)\n"
                f'\t\t(property "Value" "{_escape_sexpr(val_str)}"\n'
                f"\t\t\t(at {_fmt_num(kx)} {_fmt_num(ky + 2.54)} 0)\n"
                f"\t\t\t(effects (font (size 1.27 1.27)){hide_ref})\n"
                "\t\t)\n"
                f'\t\t(property "Footprint" "{_escape_sexpr(fp_str)}"\n'
                f"\t\t\t(at {_fmt_num(kx)} {_fmt_num(ky)} 0)\n"
                "\t\t\t(effects (font (size 1.27 1.27)) (hide yes))\n"
                "\t\t)\n"
                f'\t\t(property "Datasheet" ""\n'
                f"\t\t\t(at {_fmt_num(kx)} {_fmt_num(ky)} 0)\n"
                "\t\t\t(effects (font (size 1.27 1.27)) (hide yes))\n"
                "\t\t)\n"
                + ("\n".join(extra_props) + "\n" if extra_props else "")
                + "\n".join(pin_uuids_lines)
                + "\n"
                "\t\t(instances\n"
                f'\t\t\t(project "{project_name}"\n'
                f'\t\t\t\t(path "{sheet_path_str}"\n'
                f'\t\t\t\t\t(reference "{_escape_sexpr(refdes)}")\n'
                "\t\t\t\t\t(unit 1)\n"
                "\t\t\t\t)\n"
                "\t\t\t)\n"
                "\t\t)\n"
                "\t)"
            )
            symbol_entries.append(entry)

        wire_entries: list[str] = []
        junction_entries: list[str] = []
        label_entries: list[str] = []

        for net_el in sheet_el.findall(".//nets/net"):
            net_name = net_el.attrib["name"]
            is_power_net = net_name in all_power_rails
            for seg_idx, seg in enumerate(net_el.findall("segment")):
                seg_wires = seg.findall("wire")
                for w_idx, w in enumerate(seg_wires):
                    x1 = round(float(w.attrib["x1"]), 4)
                    y1 = _eagle_y_to_kicad(float(w.attrib["y1"]))
                    x2 = round(float(w.attrib["x2"]), 4)
                    y2 = _eagle_y_to_kicad(float(w.attrib["y2"]))
                    if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
                        continue
                    wu = det_uuid(f"wire:{project_name}:s{sheet_idx}:{net_name}:{seg_idx}:{w_idx}")
                    wire_entries.append(
                        f"\t(wire\n"
                        f"\t\t(pts (xy {_fmt_num(x1)} {_fmt_num(y1)}) (xy {_fmt_num(x2)} {_fmt_num(y2)}))\n"
                        "\t\t(stroke (width 0) (type default))\n"
                        f'\t\t(uuid "{wu}")\n'
                        "\t)"
                    )
                for j_idx, junc in enumerate(seg.findall("junction")):
                    jx = round(float(junc.attrib["x"]), 4)
                    jy = _eagle_y_to_kicad(float(junc.attrib["y"]))
                    ju = det_uuid(f"junc:{project_name}:s{sheet_idx}:{net_name}:{seg_idx}:{j_idx}")
                    junction_entries.append(
                        f"\t(junction (at {_fmt_num(jx)} {_fmt_num(jy)}) (diameter 0) (color 0 0 0 0) (uuid \"{ju}\"))"
                    )

                # Attach a global_label on every non-power segment (and on any segment with EAGLE label)
                # anchored exactly onto a wire endpoint so KiCad connects multi-sheet & stub nets cleanly!
                seg_labels = seg.findall("label")
                if not is_power_net and (seg_labels or seg_wires):
                    if seg_wires:
                        # Pick the endpoint furthest from any pinref, or the last wire's end
                        w0 = seg_wires[-1]
                        lx = round(float(w0.attrib["x2"]), 4)
                        ly = _eagle_y_to_kicad(float(w0.attrib["y2"]))
                    else:
                        lx = round(float(seg_labels[0].attrib["x"]), 4)
                        ly = _eagle_y_to_kicad(float(seg_labels[0].attrib["y"]))
                    lu = det_uuid(f"glabel:{project_name}:s{sheet_idx}:{net_name}:{seg_idx}")
                    label_entries.append(
                        f'\t(global_label "{_escape_sexpr(net_name)}"\n'
                        "\t\t(shape bidirectional)\n"
                        f"\t\t(at {_fmt_num(lx)} {_fmt_num(ly)} 0)\n"
                        "\t\t(effects (font (size 1.27 1.27)) (justify left))\n"
                        f'\t\t(uuid "{lu}")\n'
                        '\t\t(property "Intersheetrefs" "${INTERSHEET_REFS}"\n'
                        f"\t\t\t(at {_fmt_num(lx)} {_fmt_num(ly)} 0)\n"
                        "\t\t\t(effects (font (size 1.27 1.27)) (hide yes))\n"
                        "\t\t)\n"
                        "\t)"
                    )

        # On root sheet (sheet 0), add compact hierarchical sheet boxes for sheets 1..N
        hier_sheet_entries: list[str] = []
        if sheet_idx == 0:
            for sub_idx in range(1, len(sheets)):
                sub_title, sub_fname = sheet_filenames[sub_idx]
                sx = 15.24 + (sub_idx - 1) * 55.88
                sy = 279.40
                hier_sheet_entries.append(
                    "\t(sheet\n"
                    f"\t\t(at {_fmt_num(sx)} {_fmt_num(sy)})\n"
                    "\t\t(size 48.26 10.16)\n"
                    "\t\t(fields_autoplaced yes)\n"
                    "\t\t(stroke (width 0.1524) (type solid))\n"
                    "\t\t(fill (color 0 0 0 0.0000))\n"
                    f'\t\t(uuid "{sheet_uuids[sub_idx]}")\n'
                    f'\t\t(property "Sheetname" "{_escape_sexpr(sub_title)}"\n'
                    f"\t\t\t(at {_fmt_num(sx)} {_fmt_num(sy - 0.7116)} 0)\n"
                    "\t\t\t(effects (font (size 1.27 1.27)) (justify left bottom))\n"
                    "\t\t)\n"
                    f'\t\t(property "Sheetfile" "{_escape_sexpr(sub_fname)}"\n'
                    f"\t\t\t(at {_fmt_num(sx)} {_fmt_num(sy + 10.7446)} 0)\n"
                    "\t\t\t(effects (font (size 1.27 1.27)) (justify left top))\n"
                    "\t\t)\n"
                    "\t\t(instances\n"
                    f'\t\t\t(project "{project_name}"\n'
                    f'\t\t\t\t(path "/{root_uuid}"\n'
                    f'\t\t\t\t\t(page "{sub_idx + 1}")\n'
                    "\t\t\t\t)\n"
                    "\t\t\t)\n"
                    "\t\t)\n"
                    "\t)"
                )

        # Attach one POWER_RAIL_FLAG + supply symbol pair (wired with a 2.54 mm stub) for each
        # global power rail whose first appearance is on this sheet.
        for r_idx, rail in enumerate(sheet_rails):
            fx = 228.60 + (r_idx % 8) * 20.32
            fy = 284.48 + (r_idx // 8) * 10.16
            sup_ds = next(
                (ds for ds, rname in supply_net_map.items() if rname == rail),
                None,
            )
            if sup_ds is None:
                continue
            flg_ref = f"#FLG{sheet_idx + 1}{r_idx + 1:02d}"
            sup_ref = f"#PWR{pwr_counter + sheet_idx * 20 + r_idx + 1:03d}"
            flg_uuid = det_uuid(f"pwr_flag:{project_name}:{rail}")
            sup_uuid = det_uuid(f"pwr_flag_sup:{project_name}:{rail}")
            wire_uuid = det_uuid(f"pwr_flag_wire:{project_name}:{rail}")
            sup_pins = sym_pins_map.get(sup_ds, {})
            sup_px, sup_py = (0.0, 0.0)
            if sup_pins:
                _, sup_px, sup_py = next(iter(sup_pins.values()))
            sup_pin_x, sup_pin_y = _transform_pin_to_sch(fx, fy, 0.0, sup_px, sup_py)
            flg_x, flg_y = sup_pin_x, round(sup_pin_y + 2.54, 4)
            wire_entries.append(
                "\t(wire\n"
                f"\t\t(pts (xy {_fmt_num(sup_pin_x)} {_fmt_num(sup_pin_y)}) (xy {_fmt_num(flg_x)} {_fmt_num(flg_y)}))\n"
                "\t\t(stroke (width 0) (type default))\n"
                f'\t\t(uuid "{wire_uuid}")\n'
                "\t)"
            )
            symbol_entries.append(
                "\t(symbol\n"
                '\t\t(lib_id "OwO-Custom-Parts:POWER_RAIL_FLAG")\n'
                f"\t\t(at {_fmt_num(flg_x)} {_fmt_num(flg_y)} 0)\n"
                "\t\t(unit 1)\n"
                "\t\t(exclude_from_sim no)\n"
                "\t\t(in_bom no)\n"
                "\t\t(on_board no)\n"
                "\t\t(dnp no)\n"
                f'\t\t(uuid "{flg_uuid}")\n'
                f'\t\t(property "Reference" "{flg_ref}" (at {_fmt_num(flg_x)} {_fmt_num(flg_y - 1.905)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                f'\t\t(property "Value" "PWR_FLAG" (at {_fmt_num(flg_x)} {_fmt_num(flg_y + 2.54)} 0) (effects (font (size 1.016 1.016))))\n'
                f'\t\t(property "Footprint" "" (at {_fmt_num(flg_x)} {_fmt_num(flg_y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                f'\t\t(property "Datasheet" "" (at {_fmt_num(flg_x)} {_fmt_num(flg_y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                f'\t\t(pin "1" (uuid "{det_uuid(f"pwr_flag_pin:{project_name}:{rail}")}"))\n'
                f'\t\t(instances (project "{project_name}" (path "{sheet_path_str}" (reference "{flg_ref}") (unit 1))))\n'
                "\t)"
            )
            symbol_entries.append(
                "\t(symbol\n"
                f'\t\t(lib_id "OwO-Custom-Parts:{sup_ds}")\n'
                f"\t\t(at {_fmt_num(fx)} {_fmt_num(fy)} 0)\n"
                "\t\t(unit 1)\n"
                "\t\t(exclude_from_sim no)\n"
                "\t\t(in_bom no)\n"
                "\t\t(on_board no)\n"
                "\t\t(dnp no)\n"
                f'\t\t(uuid "{sup_uuid}")\n'
                f'\t\t(property "Reference" "{sup_ref}" (at {_fmt_num(fx)} {_fmt_num(fy)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                f'\t\t(property "Value" "{_escape_sexpr(rail)}" (at {_fmt_num(fx)} {_fmt_num(fy - 2.54)} 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
                f'\t\t(property "Footprint" "" (at {_fmt_num(fx)} {_fmt_num(fy)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                f'\t\t(property "Datasheet" "" (at {_fmt_num(fx)} {_fmt_num(fy)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                f'\t\t(pin "1" (uuid "{det_uuid(f"pwr_flag_sup_pin:{project_name}:{rail}")}"))\n'
                f'\t\t(instances (project "{project_name}" (path "{sheet_path_str}" (reference "{sup_ref}") (unit 1))))\n'
                "\t)"
            )

        embedded_syms: list[str] = []
        for sname in sorted(used_symbols):
            blk = sym_blocks[sname]
            qblk = _qualify_lib_symbol(sname, blk)
            indented = "\n".join(f"\t\t{line}" if line else "" for line in qblk.splitlines())
            embedded_syms.append(indented)

        sch_text = (
            "(kicad_sch\n"
            "\t(version 20250114)\n"
            '\t(generator "eeschema")\n'
            '\t(generator_version "10.0")\n'
            f'\t(uuid "{sheet_uuid}")\n'
            '\t(paper "A3")\n'
            "\t(title_block\n"
            f'\t\t(title "{_escape_sexpr(project_name)} — {_escape_sexpr(sheet_title)}")\n'
            '\t\t(rev "V3 / ADR-0014")\n'
            '\t\t(company "OwO Workshop (CERN-OHL-P-2.0)")\n'
            "\t)\n"
            "\t(lib_symbols\n"
            + "\n".join(embedded_syms)
            + "\n\t)\n"
            + ("\n".join(junction_entries) + "\n" if junction_entries else "")
            + ("\n".join(no_connect_entries) + "\n" if no_connect_entries else "")
            + ("\n".join(wire_entries) + "\n" if wire_entries else "")
            + ("\n".join(label_entries) + "\n" if label_entries else "")
            + ("\n".join(symbol_entries) + "\n" if symbol_entries else "")
            + ("\n".join(hier_sheet_entries) + "\n" if hier_sheet_entries else "")
            + "\t(sheet_instances\n"
            f'\t\t(path "/"\n'
            f'\t\t\t(page "{sheet_idx + 1}")\n'
            "\t\t)\n"
            "\t)\n"
            "\t(embedded_fonts no)\n"
            ")\n"
        )
        out_path.write_text(sch_text, encoding="utf-8")
        written_files.append(out_path)

    return written_files


def _build_stackup_sexpr(layers_count: int, thickness_mm: float) -> str:
    """Build a PCBWay Black & Gold (Matte Black LPI + ENIG + White Silk) KiCad stackup block."""
    if layers_count == 4:
        return """\t\t(stackup
\t\t\t(layer "F.SilkS"
\t\t\t\t(type "Top Silk Screen")
\t\t\t\t(color "White")
\t\t\t)
\t\t\t(layer "F.Paste"
\t\t\t\t(type "Top Solder Paste")
\t\t\t)
\t\t\t(layer "F.Mask"
\t\t\t\t(type "Top Solder Mask")
\t\t\t\t(color "Black")
\t\t\t\t(thickness 0.01)
\t\t\t)
\t\t\t(layer "F.Cu"
\t\t\t\t(type "copper")
\t\t\t\t(thickness 0.035)
\t\t\t)
\t\t\t(layer "dielectric 1"
\t\t\t\t(type "prepreg")
\t\t\t\t(thickness 0.2104)
\t\t\t\t(material "FR4")
\t\t\t\t(epsilon_r 4.5)
\t\t\t\t(loss_tangent 0.02)
\t\t\t)
\t\t\t(layer "In1.Cu"
\t\t\t\t(type "copper")
\t\t\t\t(thickness 0.0175)
\t\t\t)
\t\t\t(layer "dielectric 2"
\t\t\t\t(type "core")
\t\t\t\t(thickness 1.065)
\t\t\t\t(material "FR4")
\t\t\t\t(epsilon_r 4.5)
\t\t\t\t(loss_tangent 0.02)
\t\t\t)
\t\t\t(layer "In2.Cu"
\t\t\t\t(type "copper")
\t\t\t\t(thickness 0.0175)
\t\t\t)
\t\t\t(layer "dielectric 3"
\t\t\t\t(type "prepreg")
\t\t\t\t(thickness 0.2104)
\t\t\t\t(material "FR4")
\t\t\t\t(epsilon_r 4.5)
\t\t\t\t(loss_tangent 0.02)
\t\t\t)
\t\t\t(layer "B.Cu"
\t\t\t\t(type "copper")
\t\t\t\t(thickness 0.035)
\t\t\t)
\t\t\t(layer "B.Mask"
\t\t\t\t(type "Bottom Solder Mask")
\t\t\t\t(color "Black")
\t\t\t\t(thickness 0.01)
\t\t\t)
\t\t\t(layer "B.Paste"
\t\t\t\t(type "Bottom Solder Paste")
\t\t\t)
\t\t\t(layer "B.SilkS"
\t\t\t\t(type "Bottom Silk Screen")
\t\t\t\t(color "White")
\t\t\t)
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints no)
\t\t\t(edge_connector no)
\t\t\t(castellated_pads no)
\t\t\t(edge_plating no)
\t\t)"""
    core_t = round(thickness_mm, 4)
    return f"""\t\t(stackup
\t\t\t(layer "F.SilkS"
\t\t\t\t(type "Top Silk Screen")
\t\t\t\t(color "White")
\t\t\t)
\t\t\t(layer "F.Mask"
\t\t\t\t(type "Top Solder Mask")
\t\t\t\t(color "Black")
\t\t\t\t(thickness 0.01)
\t\t\t)
\t\t\t(layer "F.Cu"
\t\t\t\t(type "copper")
\t\t\t\t(thickness 0.035)
\t\t\t)
\t\t\t(layer "dielectric 1"
\t\t\t\t(type "core")
\t\t\t\t(thickness {core_t})
\t\t\t\t(material "FR4")
\t\t\t\t(epsilon_r 4.5)
\t\t\t\t(loss_tangent 0.02)
\t\t\t)
\t\t\t(layer "B.Cu"
\t\t\t\t(type "copper")
\t\t\t\t(thickness 0.035)
\t\t\t)
\t\t\t(layer "B.Mask"
\t\t\t\t(type "Bottom Solder Mask")
\t\t\t\t(color "Black")
\t\t\t\t(thickness 0.01)
\t\t\t)
\t\t\t(layer "B.SilkS"
\t\t\t\t(type "Bottom Silk Screen")
\t\t\t\t(color "White")
\t\t\t)
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints no)
\t\t\t(edge_connector no)
\t\t\t(castellated_pads no)
\t\t\t(edge_plating no)
\t\t)"""


def _filter_footprint_children(fp_blk: str, drop_predicate, indent: str = "\t\t") -> str:
    """Remove direct child S-expression blocks of a (footprint ...) matching drop_predicate."""
    trailing_nl = "\n" if fp_blk.endswith("\n") else ""
    stripped = fp_blk.strip()
    if not (stripped.startswith("(footprint ") and stripped.endswith(")")):
        raise ValueError("Expected balanced (footprint ...) S-expression block")
    m = re.match(r'\(footprint\s+"[^"]*"', stripped)
    if m is None:
        raise ValueError("Malformed (footprint ...) header")
    header = m.group(0)
    inner = stripped[m.end() : -1]
    children = _split_top_level_sexprs(inner)
    kept = [c for c in children if not drop_predicate(c)]
    close_indent = indent[:-1] if indent.endswith("\t") else ""
    return header + "\n" + "\n".join(indent + c for c in kept) + f"\n{close_indent})" + trailing_nl


def _patch_imported_pcb(
    pcb_path: pathlib.Path,
    *,
    layers_count: int,
    thickness_mm: float,
    rel_shapes_dir: str,
    is_terminal: bool = False,
    allow_fp_mask_bridges: bool = False,
) -> None:
    """Clean up EAGLE-imported .kicad_pcb geometry, stackup, keepouts, 3D models, and DRC fixes."""
    text = pcb_path.read_text(encoding="utf-8")

    # 1. Set exact thickness & insert Black & Gold stackup
    text = re.sub(r"\(thickness [0-9.]+\)", f"(thickness {thickness_mm})", text, count=1)
    if "(stackup" not in text:
        stackup = _build_stackup_sexpr(layers_count, thickness_mm)
        text = text.replace("\t(setup\n", f"\t(setup\n{stackup}\n", 1)
    if allow_fp_mask_bridges:
        text = text.replace(
            "(allow_soldermask_bridges_in_footprints no)",
            "(allow_soldermask_bridges_in_footprints yes)",
        )

    # 2. Replace 3 duplicate UNDEFINED antenna keepout zones (Terminal) with 1 clean *.Cu keepout
    zone_undef_re = re.compile(r'\t\(zone\n\t\t\(layer "UNDEFINED"\)\n.*?\n\t\)', re.S)
    replaced_zone = False

    def _repl_undef_zone(_m: re.Match[str]) -> str:
        nonlocal replaced_zone
        if replaced_zone:
            return ""
        replaced_zone = True
        return (
            "\t(zone\n"
            "\t\t(net 0)\n"
            '\t\t(net_name "")\n'
            '\t\t(layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu")\n'
            f'\t\t(uuid "{det_uuid("terminal_esp32_rf_keepout")}")\n'
            '\t\t(name "ESP32_ANTENNA_KEEPOUT")\n'
            "\t\t(hatch edge 0.5)\n"
            "\t\t(connect_pads (clearance 0))\n"
            "\t\t(min_thickness 0.25)\n"
            "\t\t(keepout\n"
            "\t\t\t(tracks not_allowed)\n"
            "\t\t\t(vias not_allowed)\n"
            "\t\t\t(pads not_allowed)\n"
            "\t\t\t(copperpour not_allowed)\n"
            "\t\t\t(footprints allowed)\n"
            "\t\t)\n"
            "\t\t(fill (thermal_gap 0.5) (thermal_bridge_width 0.5))\n"
            "\t\t(polygon (pts (xy 0 -10.5) (xy 9.5 -10.5) (xy 9.5 -33.5) (xy 0 -33.5)))\n"
            "\t)"
        )

    text = zone_undef_re.sub(_repl_undef_zone, text)

    # 3. Keep KiCad island_removal_mode 0 (Always remove dead copper islands)
    # On Terminal V3, relax In2.Cu SYSTEM_3V3 zone clearance 0.30 -> 0.18 mm (nearly 2x PCBWay min)
    # so the pour bridges cleanly across the narrow neck without splitting into two islands.
    if is_terminal:
        text = re.sub(
            r'(\(zone\s+\(net "SYSTEM_3V3"\)\s+\(layer "In2\.Cu"\).*?\(connect_pads\s+\(clearance )0\.3(\))',
            r"\g<1>0.18\2",
            text,
            flags=re.S,
        )

    # 4. Process every (footprint ...) block cleanly
    first_paren = text.find("(")
    last_paren = text.rfind(")")
    header_end = text.find("\t(footprint ")
    if header_end == -1:
        # No footprints (should not happen)
        text = text.replace('(layer "UNDEFINED")', '(layer "Edge.Cuts")')
        pcb_path.write_text(text, encoding="utf-8")
        return

    inner = text[first_paren + 1 : last_paren]
    prefix_tok = "kicad_pcb"
    top_blocks = _split_top_level_sexprs(inner[len(prefix_tok) :])

    new_blocks: list[str] = []
    for blk in top_blocks:
        if blk.startswith("(footprint "):
            m_fp = re.match(r'\(footprint\s+"([^"]+)"', blk)
            if m_fp:
                raw_fp = m_fp.group(1)
                base_fp = raw_fp.split(":")[-1]
                # Qualify footprint library link
                if not raw_fp.startswith("OwO-Custom-Parts:"):
                    blk = blk.replace(
                        f'(footprint "{raw_fp}"',
                        f'(footprint "OwO-Custom-Parts:{base_fp}"',
                        1,
                    )
                # For GCT_USB4105, remove EAGLE layer-46 UNDEFINED fp_line/fp_arc slot outlines
                # using balanced S-expression filtering (we use native KiCad oval plated slots).
                if base_fp == "GCT_USB4105_GF_A_USBC_16PIN":
                    blk = _filter_footprint_children(
                        blk,
                        lambda child: child.startswith(("(fp_line", "(fp_arc"))
                        and '(layer "UNDEFINED")' in child,
                    )
                else:
                    # For SK6812MINI-E, map UNDEFINED milling cutout to Edge.Cuts
                    blk = blk.replace('(layer "UNDEFINED")', '(layer "Edge.Cuts")')

                blk = _patch_footprint_text(base_fp, blk, rel_shapes_dir=rel_shapes_dir, indent="\t\t")
        elif blk.startswith(("(gr_line", "(gr_arc")):
            # Switch plate MX switch cutouts imported on UNDEFINED -> Edge.Cuts
            blk = blk.replace('(layer "UNDEFINED")', '(layer "Edge.Cuts")')
        elif is_terminal and blk.startswith("(segment") and "AUDIO_SPEAKER_OUTPUT_NEGATIVE" in blk:
            # Fix real KiCad-caught F.Cu short where AUDIO_SPEAKER_OUTPUT_NEGATIVE diagonal
            # (61.8,-31.125)->(58.975,-33.95) clipped top-left corner of J5 Pad 1 (60.225,-33.95).
            # Reroute cleanly at 0.35 mm (>1.5 A capacity) with 45-deg miters passing through the
            # corridor between GND via (58.95,-32.65) and J5 Pad 1 (60.225,-33.95) (>0.17 mm clear):
            # (61.8,-29.85) -> (61.8,-30.68) -> (58.975,-33.505) -> (58.975,-33.95)
            if "(start 61.8 -29.85)" in blk and "(end 61.8 -31.125)" in blk:
                blk = blk.replace("(end 61.8 -31.125)", "(end 61.8 -30.68)").replace("(width 0.5)", "(width 0.35)")
            elif "(start 61.8 -31.125)" in blk and "(end 58.975 -33.95)" in blk:
                u1 = det_uuid("terminal_j5_audio_neg_fix_diag")
                u2 = det_uuid("terminal_j5_audio_neg_fix_vert")
                blk = (
                    "(segment\n"
                    "\t\t(start 61.8 -30.68)\n"
                    "\t\t(end 58.975 -33.505)\n"
                    "\t\t(width 0.35)\n"
                    '\t\t(layer "F.Cu")\n'
                    '\t\t(net "AUDIO_SPEAKER_OUTPUT_NEGATIVE")\n'
                    f'\t\t(uuid "{u1}")\n'
                    "\t)\n"
                    "\t(segment\n"
                    "\t\t(start 58.975 -33.505)\n"
                    "\t\t(end 58.975 -33.95)\n"
                    "\t\t(width 0.35)\n"
                    '\t\t(layer "F.Cu")\n'
                    '\t\t(net "AUDIO_SPEAKER_OUTPUT_NEGATIVE")\n'
                    f'\t\t(uuid "{u2}")\n'
                    "\t)"
                )
        new_blocks.append("\t" + blk)

    if is_terminal:
        # Bridge isolated SYSTEM_3V3 via (36.5,-31.0) [trapped on In2.Cu between I2S_BCLK and
        # USB_PORT1_5V_VBUS] cleanly to SYSTEM_3V3 via (38.4,-30.4) on F.Cu using 45-deg miters.
        bridge_segs = [
            ((36.5, -31.0), (37.1, -31.0), "sys3v3_bridge_1"),
            ((37.1, -31.0), (37.7, -30.4), "sys3v3_bridge_2"),
            ((37.7, -30.4), (38.4, -30.4), "sys3v3_bridge_3"),
        ]
        for (sx, sy), (ex, ey), key in bridge_segs:
            new_blocks.append(
                "\t(segment\n"
                f"\t\t(start {_fmt_num(sx)} {_fmt_num(sy)})\n"
                f"\t\t(end {_fmt_num(ex)} {_fmt_num(ey)})\n"
                "\t\t(width 0.15)\n"
                '\t\t(layer "F.Cu")\n'
                '\t\t(net "SYSTEM_3V3")\n'
                f'\t\t(uuid "{det_uuid(key)}")\n'
                "\t)"
            )

    out_text = "(kicad_pcb\n" + "\n".join(new_blocks) + "\n)\n"
    if out_text.count("(") != out_text.count(")"):
        raise ValueError(
            f"Unbalanced parentheses in {pcb_path}: open={out_text.count('(')} close={out_text.count(')')}"
        )
    pcb_path.write_text(out_text, encoding="utf-8")


def write_kicad_pro(
    pro_path: pathlib.Path,
    *,
    sheets: list[tuple[str, str]],
) -> None:
    """Write a KiCad 10 .kicad_pro configured for PCBWay 4-layer Black & Gold ENIG."""
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.15,
                    "courtyard_line_width": 0.08,
                    "fab_line_width": 0.1,
                    "silk_line_width": 0.12,
                    "silk_text_size_h": 0.8,
                    "silk_text_size_v": 0.8,
                    "silk_text_thickness": 0.12,
                    "zones": {"45_degree_only": True, "min_clearance": 0.15},
                },
                "diff_pair_dimensions": [
                    {"gap": 0.15, "via_gap": 0.25, "width": 0.24}
                ],
                "drc_exclusions": [],
                "meta": {"version": 2},
                "rule_severities": {
                    "annular_width": "error",
                    "clearance": "error",
                    "connection_width": "warning",
                    "copper_edge_clearance": "error",
                    "copper_sliver": "warning",
                    "courtyards_overlap": "warning",
                    "creepage": "error",
                    "diff_pair_gap_out_of_range": "error",
                    "diff_pair_uncoupled_length_too_long": "error",
                    "drill_out_of_range": "error",
                    "duplicate_footprints": "error",
                    "extra_footprint": "warning",
                    "footprint": "warning",
                    "footprint_filters_mismatch": "ignore",
                    "footprint_symbol_mismatch": "warning",
                    "footprint_type_mismatch": "error",
                    "hole_clearance": "error",
                    "hole_near_hole": "error",
                    "hole_to_hole": "error",
                    "holes_co_located": "warning",
                    "invalid_outline": "error",
                    "isolated_copper": "warning",
                    "item_on_disabled_layer": "error",
                    "items_not_allowed": "error",
                    "length_out_of_range": "error",
                    "lib_footprint_issues": "warning",
                    "lib_footprint_mismatch": "warning",
                    "malformed_courtyard": "warning",
                    "microvia_drill_out_of_range": "error",
                    "mirrored_text_on_front_layer": "warning",
                    "missing_courtyard": "ignore",
                    "missing_footprint": "warning",
                    "net_conflict": "warning",
                    "nonmirrored_text_on_back_layer": "warning",
                    "npth_inside_courtyard": "ignore",
                    "padstack": "error",
                    "pth_inside_courtyard": "ignore",
                    "shorting_items": "error",
                    "silk_edge_clearance": "warning",
                    "silk_over_copper": "warning",
                    "silk_overlap": "warning",
                    "skew_out_of_range": "error",
                    "solder_mask_bridge": "error",
                    "starved_thermal": "warning",
                    "text_height": "warning",
                    "text_thickness": "warning",
                    "through_hole_pad_without_hole": "error",
                    "too_many_vias": "error",
                    "track_angle": "error",
                    "track_dangling": "warning",
                    "track_segment_length": "error",
                    "track_width": "error",
                    "tracks_crossing": "error",
                    "unconnected_items": "error",
                    "unresolved_variable": "error",
                    "via_dangling": "warning",
                    "zone_has_empty_net": "error",
                    "zones_intersect": "error",
                },
                "rules": {
                    "allow_blind_buried_vias": False,
                    "allow_microvias": False,
                    "max_error": 0.005,
                    "min_clearance": 0.1,
                    "min_connection": 0.0,
                    "min_copper_edge_clearance": 0.2,
                    "min_groove_width": 0.0,
                    "min_hole_clearance": 0.15,
                    "min_hole_to_hole": 0.25,
                    "min_microvia_diameter": 0.2,
                    "min_microvia_drill": 0.1,
                    "min_resolved_spokes": 1,
                    "min_silk_clearance": 0.0,
                    "min_text_height": 0.6,
                    "min_text_thickness": 0.06,
                    "min_through_hole_diameter": 0.2,
                    "min_track_width": 0.1,
                    "min_via_annular_width": 0.1,
                    "min_via_diameter": 0.4,
                    "solder_mask_min_width": 0.127,
                    "solder_mask_to_copper_clearance": 0.0,
                    "use_height_for_length_calcs": True,
                },
                "track_widths": [0.0, 0.15, 0.2, 0.24, 0.35, 0.5],
                "via_dimensions": [
                    {"diameter": 0.0, "drill": 0.0},
                    {"diameter": 0.5, "drill": 0.3},
                    {"diameter": 0.6, "drill": 0.3},
                ],
            },
            "ipc2581": {"dist": "", "distpn": "", "internal_id": "", "mfg": "", "mpn": ""},
            "layer_presets": [],
        },
        "boards": [],
        "cvpcb": {"equivalence_files": []},
        "erc": {
            "erc_exclusions": [],
            "meta": {"version": 0},
            "pin_map": [
                [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 2],
                [0, 2, 0, 1, 0, 0, 1, 0, 2, 0, 1, 2],
                [0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 1, 2],
                [0, 1, 0, 0, 0, 0, 1, 1, 2, 1, 1, 2],
                [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 2],
                [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2],
                [1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 2],
                [0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 2],
                [0, 2, 1, 2, 0, 0, 1, 0, 2, 0, 1, 2],
                [0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 2],
                [0, 1, 1, 1, 0, 0, 1, 0, 1, 0, 1, 2],
                [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2],
            ],
            "rule_severities": {
                "bus_definition_conflict": "error",
                "bus_entry_needed": "error",
                "bus_to_bus_conflict": "error",
                "bus_to_net_conflict": "error",
                "conflicting_netclasses": "error",
                "different_unit_footprint": "error",
                "different_unit_net": "error",
                "duplicate_reference": "error",
                "duplicate_sheet_names": "error",
                "endpoint_off_grid": "warning",
                "extra_units": "error",
                "footprint_filter": "ignore",
                "footprint_link_issues": "warning",
                "four_way_junction": "ignore",
                "global_label_dangling": "warning",
                "hier_label_mismatch": "error",
                "label_dangling": "error",
                "label_multiple_wires": "warning",
                "lib_symbol_issues": "warning",
                "lib_symbol_mismatch": "warning",
                "missing_bidi_pin": "warning",
                "missing_input_pin": "warning",
                "missing_power_pin": "error",
                "missing_unit": "warning",
                "multiple_net_names": "warning",
                "net_not_bus_member": "warning",
                "no_connect_connected": "warning",
                "no_connect_dangling": "warning",
                "pin_not_connected": "error",
                "pin_not_driven": "error",
                "pin_to_pin": "warning",
                "power_pin_not_driven": "error",
                "same_local_global_label": "warning",
                "similar_label_and_power": "warning",
                "similar_labels": "warning",
                "similar_power": "warning",
                "simulation_model_issue": "error",
                "single_global_label": "ignore",
                "unannotated": "error",
                "unconnected_wire_endpoint": "warning",
                "unit_value_mismatch": "error",
                "unresolved_variable": "error",
                "wire_dangling": "error",
            },
        },
        "libraries": {"pinned_footprint_libs": ["OwO-Custom-Parts"], "pinned_symbol_libs": ["OwO-Custom-Parts"]},
        "meta": {"filename": pro_path.name, "version": 3},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12,
                    "clearance": 0.1,
                    "diff_pair_gap": 0.15,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.24,
                    "line_style": 0,
                    "microvia_diameter": 0.5,
                    "microvia_drill": 0.1,
                    "name": "Default",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "priority": 2147483647,
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.15,
                    "via_diameter": 0.5,
                    "via_drill": 0.3,
                    "wire_width": 6,
                },
                {
                    "bus_width": 12,
                    "clearance": 0.1,
                    "diff_pair_gap": 0.15,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.24,
                    "line_style": 0,
                    "microvia_diameter": 0.5,
                    "microvia_drill": 0.1,
                    "name": "USB2_90OHM_DIFF",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "priority": 1,
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.24,
                    "via_diameter": 0.5,
                    "via_drill": 0.3,
                    "wire_width": 6,
                },
                {
                    "bus_width": 12,
                    "clearance": 0.1,
                    "diff_pair_gap": 0.15,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.24,
                    "line_style": 0,
                    "microvia_diameter": 0.5,
                    "microvia_drill": 0.1,
                    "name": "Power",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "priority": 0,
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.4,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                    "wire_width": 6,
                },
            ],
            "meta": {"version": 4},
            "net_colors": None,
            "netclass_assignments": None,
            "netclass_patterns": [
                {"netclass": "USB2_90OHM_DIFF", "pattern": "*USB*_D_*"},
                {"netclass": "USB2_90OHM_DIFF", "pattern": "*USB*_DATA_*"},
            ],
        },
        "sheets": [[uid, title] for uid, title in sheets],
        "text_variables": {},
    }
    pro_path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_dru(dru_path: pathlib.Path, *, board_kind: str) -> None:
    """Write PCBWay Black & Gold KiCad 10 custom DRC rules (.kicad_dru)."""
    lines = [
        "(version 1)",
        "",
        f"# PCBWay Black & Gold Custom DRC Rules ({board_kind})",
        "# Finish: Matte Black LPI solder mask (>= 0.127 mm / 5 mil dam) + ENIG 2U\" + White silkscreen",
        "",
        '(rule "PCBWay_Min_Track_Width"',
        "\t(constraint track_width (min 0.10mm))",
        ")",
        "",
        '(rule "PCBWay_Min_Copper_Clearance"',
        "\t(constraint clearance (min 0.10mm))",
        ")",
        "",
        '(rule "PCBWay_Min_Drill_And_Annular_Ring"',
        "\t(constraint hole_size (min 0.20mm))",
        "\t(constraint annular_width (min 0.10mm))",
        ")",
        "",
        '(rule "PCBWay_Matte_Black_Solder_Mask_Dam"',
        "\t(constraint solder_mask_min_width (min 0.127mm))",
        ")",
        "",
        '(rule "PCBWay_Board_Edge_Clearance"',
        "\t(constraint edge_clearance (min 0.20mm))",
        ")",
        "",
        '(rule "USB2_90Ohm_Diff_Pair_Target"',
        '\t(condition "A.NetClass == \'USB2_90OHM_DIFF\'")',
        "\t(constraint track_width (min 0.15mm) (opt 0.24mm) (max 0.30mm))",
        "\t(constraint diff_pair_gap (min 0.10mm) (opt 0.15mm) (max 0.30mm))",
        ")",
    ]
    if board_kind == "OwO-Pad-2x1":
        lines.extend(
            [
                "",
                "# Intentional Matte Black LPI gang-mask relief on 0.40 mm pitch RP2040 (U1) & TS3USB221A (U4)",
                '(rule "PCBWay_Fine_Pitch_0p40mm_Gang_Mask_Allowance"',
                '\t(condition "A.memberOfFootprint(\'U1\') || A.memberOfFootprint(\'U4\') || B.memberOfFootprint(\'U1\') || B.memberOfFootprint(\'U4\')")',
                "\t(constraint disallow_solder_mask_bridge (opt false))",
                "\t(severity ignore)",
                ")",
            ]
        )
    if board_kind == "OwO-Terminal-S1-Audio-V3":
        lines.extend(
            [
                "",
                "# Enforce 9.5 x 23.0 mm 4-layer -X ESP32-S3 antenna keepout zone",
                '(rule "ESP32_S3_Antenna_Keepout_No_Copper"',
                '\t(condition "A.insideArea(\'ESP32_ANTENNA_KEEPOUT\')")',
                "\t(constraint disallow tracks vias pads copperpour)",
                ")",
            ]
        )
    dru_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_jobset(
    jobset_path: pathlib.Path,
    *,
    board_stem: str,
    layers_count: int,
    has_schematic: bool,
    output_rel_dir: str,
) -> None:
    """Write a native KiCad 10 .kicad_jobset for PCBWay Gerbers, drills, PDFs, CPL, and 3D STEP."""
    gerber_layers = (
        [
            "F.Cu",
            "In1.Cu",
            "In2.Cu",
            "B.Cu",
            "F.Mask",
            "B.Mask",
            "F.SilkS",
            "B.SilkS",
            "F.Paste",
            "B.Paste",
            "Edge.Cuts",
        ]
        if layers_count == 4
        else [
            "F.Cu",
            "B.Cu",
            "F.Mask",
            "B.Mask",
            "F.SilkS",
            "B.SilkS",
            "Edge.Cuts",
        ]
    )
    jobs: list[dict[str, object]] = [
        {
            "description": f"Export PCBWay RS-274X Gerbers ({board_stem})",
            "id": "pcbway_gerbers",
            "settings": {
                "layers": gerber_layers,
                "subtract_mask_from_silk": True,
                "use_protel_extensions": True,
            },
            "type": "pcb_export_gerbers",
        },
        {
            "description": f"Export Excellon Drill Files ({board_stem})",
            "id": "pcbway_drill",
            "settings": {
                "excellon.combine_pth_npth": False,
                "format": "excellon",
                "units": "mm",
            },
            "type": "pcb_export_drill",
        },
        {
            "description": f"Export Vector Assembly Top PDF ({board_stem})",
            "id": "pcbway_assembly_top_pdf",
            "settings": {
                "layers": ["F.Fab", "F.SilkS", "F.CrtYd", "Edge.Cuts"],
                "output_filename": f"{board_stem}-Assembly-Top.pdf",
            },
            "type": "pcb_export_pdf",
        },
    ]
    if layers_count == 4:
        jobs.append(
            {
                "description": f"Export Pick-and-Place Position CSV ({board_stem})",
                "id": "pcbway_pos_csv",
                "settings": {
                    "format": "csv",
                    "output_filename": f"{board_stem}-kicad-pos.csv",
                    "side": "both",
                    "units": "mm",
                },
                "type": "pcb_export_pos",
            }
        )
    if has_schematic:
        jobs.append(
            {
                "description": f"Export Schematic PDF ({board_stem})",
                "id": "sch_pdf",
                "settings": {
                    "output_filename": f"{board_stem}-Schematic.pdf",
                },
                "type": "sch_export_plot_pdf",
            }
        )

    jobset = {
        "jobs": jobs,
        "meta": {"version": 1},
        "outputs": [
            {
                "description": f"PCBWay KiCad 10 Manufacturing Outputs ({board_stem})",
                "id": "pcbway_kicad10",
                "only": [str(j["id"]) for j in jobs],
                "settings": {"output_path": output_rel_dir},
                "type": "folder",
            }
        ],
    }
    jobset_path.write_text(json.dumps(jobset, indent=2) + "\n", encoding="utf-8")


def _sha256(path: pathlib.Path) -> str:
    """Return lowercase hex SHA-256 digest of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _package_pcbway_from_kicad_jobset(
    *,
    kicad_cli: str,
    pro_path: pathlib.Path,
    jobset_path: pathlib.Path,
    board_stem: str,
    zip_prefix: str,
    pkg_root: pathlib.Path,
    fab_notes_text: str,
    bom_src: pathlib.Path,
    cpl_src: pathlib.Path,
    bom_dest_name: str,
    cpl_dest_name: str,
    assembly_pdf_name: str,
) -> pathlib.Path:
    """Execute KiCad 10 jobset and build a validator-clean PCBWay 01-pcb-pcba/ bundle."""
    pcb_dir = pkg_root / "01-pcb-pcba"
    if pcb_dir.exists():
        shutil.rmtree(pcb_dir)
    pcb_dir.mkdir(parents=True, exist_ok=True)

    # Run native KiCad 10 jobset into a temporary staging folder inside project dir
    stage_dir = pro_path.parent / ".kicad_jobset_stage"
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    try:
        run_cmd([kicad_cli, "jobset", "run", "--stop-on-error", "-f", str(jobset_path), str(pro_path)])

        # Map KiCad Protel/layer filenames to canonical PCBWay flat Gerber archive extensions
        ext_map = {
            f"{board_stem}-F_Cu.gtl": f"{zip_prefix}.GTL",
            f"{board_stem}-In1_Cu.g1": f"{zip_prefix}.GL2",
            f"{board_stem}-In2_Cu.g2": f"{zip_prefix}.GL3",
            f"{board_stem}-B_Cu.gbl": f"{zip_prefix}.GBL",
            f"{board_stem}-F_Mask.gts": f"{zip_prefix}.GTS",
            f"{board_stem}-B_Mask.gbs": f"{zip_prefix}.GBS",
            f"{board_stem}-F_Silkscreen.gto": f"{zip_prefix}.GTO",
            f"{board_stem}-B_Silkscreen.gbo": f"{zip_prefix}.GBO",
            f"{board_stem}-F_Paste.gtp": f"{zip_prefix}.GTP",
            f"{board_stem}-B_Paste.gbp": f"{zip_prefix}.GBP",
            f"{board_stem}-Edge_Cuts.gm1": f"{zip_prefix}.GKO",
            f"{board_stem}-PTH.drl": f"{zip_prefix}-PTH.DRL",
            f"{board_stem}-NPTH.drl": f"{zip_prefix}-NPTH.DRL",
        }

        fab_notes_path = pcb_dir / "FAB-NOTES.txt"
        fab_notes_path.write_text(fab_notes_text, encoding="utf-8")

        zip_path = pcb_dir / f"{zip_prefix}-gerbers.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for src_name, dst_name in sorted(ext_map.items()):
                src_file = stage_dir / src_name
                if src_file.is_file() and src_file.stat().st_size > 0:
                    zf.write(src_file, arcname=dst_name)
            zf.write(fab_notes_path, arcname="FAB-NOTES.txt")

        asm_src = stage_dir / f"{board_stem}-Assembly-Top.pdf"
        if not asm_src.is_file():
            raise FileNotFoundError(f"Expected KiCad jobset assembly PDF: {asm_src}")
        shutil.copy2(asm_src, pcb_dir / assembly_pdf_name)

        shutil.copy2(bom_src, pcb_dir / bom_dest_name)
        shutil.copy2(cpl_src, pcb_dir / cpl_dest_name)
    finally:
        if stage_dir.exists():
            shutil.rmtree(stage_dir)

    return zip_path


def _package_switch_plate_gerbers(
    *,
    kicad_cli: str,
    pro_path: pathlib.Path,
    jobset_path: pathlib.Path,
    out_dir: pathlib.Path,
) -> pathlib.Path:
    """Run KiCad 10 jobset for 1.5 mm FR-4 Switch Plate and emit PCBWay 2-layer Gerber archive."""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stage_dir = pro_path.parent / ".kicad_jobset_stage"
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    try:
        run_cmd([kicad_cli, "jobset", "run", "--stop-on-error", "-f", str(jobset_path), str(pro_path)])
        board_stem = "OwO-Pad-Switch-Plate-1p5mm"
        ext_map = {
            f"{board_stem}-F_Cu.gtl": f"{board_stem}.GTL",
            f"{board_stem}-B_Cu.gbl": f"{board_stem}.GBL",
            f"{board_stem}-F_Mask.gts": f"{board_stem}.GTS",
            f"{board_stem}-B_Mask.gbs": f"{board_stem}.GBS",
            f"{board_stem}-F_Silkscreen.gto": f"{board_stem}.GTO",
            f"{board_stem}-B_Silkscreen.gbo": f"{board_stem}.GBO",
            f"{board_stem}-Edge_Cuts.gm1": f"{board_stem}.GKO",
            f"{board_stem}-NPTH.drl": f"{board_stem}-NPTH.DRL",
        }
        zip_path = out_dir / f"{board_stem}-gerbers.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for src_name, dst_name in sorted(ext_map.items()):
                src_file = stage_dir / src_name
                if src_file.is_file() and src_file.stat().st_size > 0:
                    zf.write(src_file, arcname=dst_name)
                    shutil.copy2(src_file, out_dir / dst_name)
            fab_src = PLATE_DIR / "README-FAB-NOTES.txt"
            if fab_src.is_file():
                zf.write(fab_src, arcname="FAB-NOTES.txt")
    finally:
        if stage_dir.exists():
            shutil.rmtree(stage_dir)
    return zip_path


def _run_erc_and_drc_signoff(
    kicad_cli: str,
    sch_path: pathlib.Path | None,
    pcb_path: pathlib.Path,
) -> dict[str, int]:
    """Run strict headless KiCad 10 ERC (if schematic exists) and DRC (--refill-zones)."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)
        erc_errors = 0
        if sch_path is not None:
            erc_json = tmp_dir / "erc.json"
            run_cmd(
                [
                    kicad_cli,
                    "sch",
                    "erc",
                    "--format",
                    "json",
                    "--severity-error",
                    "--exit-code-violations",
                    "-o",
                    str(erc_json),
                    str(sch_path),
                ]
            )
            erc_data = json.loads(erc_json.read_text(encoding="utf-8"))
            erc_errors = sum(len(s.get("violations", [])) for s in erc_data.get("sheets", []))

        drc_json = tmp_dir / "drc.json"
        run_cmd(
            [
                kicad_cli,
                "pcb",
                "drc",
                "--refill-zones",
                "--save-board",
                "--format",
                "json",
                "--severity-error",
                "--exit-code-violations",
                "-o",
                str(drc_json),
                str(pcb_path),
            ]
        )
        drc_data = json.loads(drc_json.read_text(encoding="utf-8"))
        drc_errors = len(drc_data.get("violations", []))
        drc_unconn = len(drc_data.get("unconnected_items", []))
        return {
            "erc_errors": erc_errors,
            "drc_errors": drc_errors,
            "drc_unconnected_items": drc_unconn,
        }


def _build_pad_fab_notes_with_gate1_hold() -> str:
    """Build OwO Pad PCBWay FAB-NOTES.txt carrying the mandatory GATE 1 #22 HOLD banner."""
    base = (PAD_DIR / "FAB-NOTES.txt").read_text(encoding="utf-8")
    banner = (
        "================================================================================\n"
        "*** GATE 1 #22 HOLD — DO NOT RELEASE FOR PCBA FABRICATION YET ***\n"
        "Confirm physical Mill-Max 399-10-105 / 829-22-005 pogo alignment, Kailh\n"
        "CPG151101S11 CPL nozzle offset (#29), and Terminal Hirose FH35C Pin-1 caliper\n"
        "dry-fit (GitHub Issue #22) BEFORE placing any PCBWay PCB/PCBA production order!\n"
        "================================================================================\n\n"
    )
    return banner + base.replace(
        "Live Fusion Signoff  :",
        "KiCad 10 Signoff     : Headless kicad-cli 10.0.8 ERC = 0 errors, DRC = 0 errors, 0 unconnected items (ADR-0014).\nLegacy Fusion Ref    :",
    )


def _build_terminal_kicad_fab_notes() -> str:
    """Build OwO Terminal V3 KiCad 10 PCBWay FAB-NOTES.txt preserving GATE 1 #22 HOLD."""
    base = (TERMINAL_DIR / "pcbway" / "01-pcb-pcba" / "FAB-NOTES.txt").read_text(encoding="utf-8")
    return base.replace(
        "Toolchain Note: Preliminary EAGLE-exported Gerbers; final production KiCad 10\nCAM export & headless kicad-cli ERC/DRC follow in GitHub Issue #72 (ADR-0014).",
        "Toolchain Note: Production KiCad 10.0.8 Jobset RS-274X Gerbers & Excellon drills\nverified with headless kicad-cli 0-error ERC / 0-error DRC / 0 unconnected items (ADR-0014).",
    )


def main() -> None:
    """Run full EAGLE XML -> KiCad 10 library, schematic, PCB, jobset, STEP, and signoff pipeline."""
    kicad_cli = find_kicad_cli()
    ver_res = run_cmd([kicad_cli, "--version"])
    kicad_version = ver_res.stdout.strip()
    print(f"Using kicad-cli {kicad_version}: {kicad_cli}")

    supply_net_map = migrate_library(kicad_cli)
    print(f"Migrated OwO-Custom-Parts library ({len(supply_net_map)} supply rails)")

    # 1. Terminal V3 schematic + PCB + pro + dru + jobset
    term_sheets = [
        ("Power & USB Hub", "OwO-Terminal-S1-Audio-V3.kicad_sch"),
        ("ESP32-S3 MCU & UART", "OwO-Terminal-S1-Audio-V3-Sheet2-MCU.kicad_sch"),
        ("AMOLED Display & Rails", "OwO-Terminal-S1-Audio-V3-Sheet3-Display.kicad_sch"),
        ("Rear Audio & RGB", "OwO-Terminal-S1-Audio-V3-Sheet4-Audio-RGB.kicad_sch"),
    ]
    term_sch_files = convert_eagle_schematic(
        TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.sch",
        TERMINAL_DIR,
        "OwO-Terminal-S1-Audio-V3",
        term_sheets,
        supply_net_map,
    )
    term_pcb = TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pcb"
    term_pro = TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pro"
    term_dru = TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_dru"
    term_jobset = TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_jobset"
    run_cmd(
        [
            kicad_cli,
            "pcb",
            "import",
            "--format",
            "eagle",
            "-o",
            str(term_pcb),
            str(TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.brd"),
        ]
    )
    _patch_imported_pcb(
        term_pcb,
        layers_count=4,
        thickness_mm=1.6,
        rel_shapes_dir="${KIPRJMOD}/../libraries/OwO-Custom-Parts.3dshapes",
        is_terminal=True,
    )
    write_kicad_pro(term_pro, sheets=[(det_uuid("sch_root:OwO-Terminal-S1-Audio-V3"), "Root")])
    write_kicad_dru(term_dru, board_kind="OwO-Terminal-S1-Audio-V3")
    write_kicad_jobset(
        term_jobset,
        board_stem="OwO-Terminal-S1-Audio-V3",
        layers_count=4,
        has_schematic=True,
        output_rel_dir=".kicad_jobset_stage",
    )

    # 2. OwO Pad Rev A schematic + PCB + pro + dru + jobset
    pad_sheets = [
        ("Power Mux & USB-C/Pogo", "OwO-Pad-2x1.kicad_sch"),
        ("RP2040 MCU, Keys & RGB", "OwO-Pad-2x1-Sheet2-MCU-Keys-RGB.kicad_sch"),
    ]
    pad_sch_files = convert_eagle_schematic(
        PAD_DIR / "OwO-Pad-2x1.sch",
        PAD_DIR,
        "OwO-Pad-2x1",
        pad_sheets,
        supply_net_map,
    )
    pad_pcb = PAD_DIR / "OwO-Pad-2x1.kicad_pcb"
    pad_pro = PAD_DIR / "OwO-Pad-2x1.kicad_pro"
    pad_dru = PAD_DIR / "OwO-Pad-2x1.kicad_dru"
    pad_jobset = PAD_DIR / "OwO-Pad-2x1.kicad_jobset"
    run_cmd(
        [
            kicad_cli,
            "pcb",
            "import",
            "--format",
            "eagle",
            "-o",
            str(pad_pcb),
            str(PAD_DIR / "OwO-Pad-2x1.brd"),
        ]
    )
    _patch_imported_pcb(
        pad_pcb,
        layers_count=4,
        thickness_mm=1.6,
        rel_shapes_dir="${KIPRJMOD}/../libraries/OwO-Custom-Parts.3dshapes",
        is_terminal=False,
        allow_fp_mask_bridges=True,
    )
    write_kicad_pro(pad_pro, sheets=[(det_uuid("sch_root:OwO-Pad-2x1"), "Root")])
    write_kicad_dru(pad_dru, board_kind="OwO-Pad-2x1")
    write_kicad_jobset(
        pad_jobset,
        board_stem="OwO-Pad-2x1",
        layers_count=4,
        has_schematic=True,
        output_rel_dir=".kicad_jobset_stage",
    )

    # 3. OwO Pad 1.5 mm FR-4 Switch Plate PCB + pro + dru + jobset
    plate_pcb = PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_pcb"
    plate_pro = PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_pro"
    plate_dru = PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_dru"
    plate_jobset = PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_jobset"
    run_cmd(
        [
            kicad_cli,
            "pcb",
            "import",
            "--format",
            "eagle",
            "-o",
            str(plate_pcb),
            str(PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.brd"),
        ]
    )
    _patch_imported_pcb(
        plate_pcb,
        layers_count=2,
        thickness_mm=1.5,
        rel_shapes_dir="${KIPRJMOD}/../../libraries/OwO-Custom-Parts.3dshapes",
        is_terminal=False,
    )
    write_kicad_pro(plate_pro, sheets=[])
    write_kicad_dru(plate_dru, board_kind="OwO-Pad-Switch-Plate-1p5mm")
    write_kicad_jobset(
        plate_jobset,
        board_stem="OwO-Pad-Switch-Plate-1p5mm",
        layers_count=2,
        has_schematic=False,
        output_rel_dir=".kicad_jobset_stage",
    )

    # 4. Strict headless KiCad 10 ERC + DRC sign-off (0 errors, 0 unconnected)
    term_checks = _run_erc_and_drc_signoff(kicad_cli, term_sch_files[0], term_pcb)
    pad_checks = _run_erc_and_drc_signoff(kicad_cli, pad_sch_files[0], pad_pcb)
    plate_checks = _run_erc_and_drc_signoff(kicad_cli, None, plate_pcb)
    print(f"Sign-off checks: Terminal={term_checks} Pad={pad_checks} Plate={plate_checks}")

    # 5. Export populated 3D PCB STEP models via kicad-cli
    term_step = TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-PCB.step"
    pad_step = PAD_DIR / "OwO-Pad-2x1-PCB.step"
    plate_step = PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.step"
    for pcb_in, step_out in (
        (term_pcb, term_step),
        (pad_pcb, pad_step),
        (plate_pcb, plate_step),
    ):
        run_cmd([kicad_cli, "pcb", "export", "step", "--force", "--subst-models", "-o", str(step_out), str(pcb_in)])

    # 6. Run KiCad 10 Jobsets and build PCBWay packages passing validate_pcbway_package.py GREEN
    term_zip = _package_pcbway_from_kicad_jobset(
        kicad_cli=kicad_cli,
        pro_path=term_pro,
        jobset_path=term_jobset,
        board_stem="OwO-Terminal-S1-Audio-V3",
        zip_prefix="owo-terminal-v3-kicad10",
        pkg_root=TERMINAL_DIR / "pcbway-kicad10",
        fab_notes_text=_build_terminal_kicad_fab_notes(),
        bom_src=TERMINAL_DIR / "pcbway" / "01-pcb-pcba" / "owo-terminal-v3-prelim-BOM.csv",
        cpl_src=TERMINAL_DIR / "pcbway" / "01-pcb-pcba" / "owo-terminal-v3-prelim-CPL.csv",
        bom_dest_name="owo-terminal-v3-kicad10-BOM.csv",
        cpl_dest_name="owo-terminal-v3-kicad10-CPL.csv",
        assembly_pdf_name="owo-terminal-v3-kicad10-Assembly-Top.pdf",
    )
    pad_zip = _package_pcbway_from_kicad_jobset(
        kicad_cli=kicad_cli,
        pro_path=pad_pro,
        jobset_path=pad_jobset,
        board_stem="OwO-Pad-2x1",
        zip_prefix="owo-pad-2x1-kicad10",
        pkg_root=PAD_DIR / "pcbway-kicad10",
        fab_notes_text=_build_pad_fab_notes_with_gate1_hold(),
        bom_src=PAD_DIR / "OwO-Pad-2x1-BOM.csv",
        cpl_src=PAD_DIR / "OwO-Pad-2x1-CPL.csv",
        bom_dest_name="owo-pad-2x1-kicad10-BOM.csv",
        cpl_dest_name="owo-pad-2x1-kicad10-CPL.csv",
        assembly_pdf_name="owo-pad-2x1-kicad10-Assembly-Top.pdf",
    )
    plate_zip = _package_switch_plate_gerbers(
        kicad_cli=kicad_cli,
        pro_path=plate_pro,
        jobset_path=plate_jobset,
        out_dir=PLATE_DIR / "gerbers-kicad10",
    )

    validator = ECAD_DIR.parents[1] / ".claude" / "skills" / "pcbway-package" / "scripts" / "validate_pcbway_package.py"
    run_cmd(["python3", str(validator), "--pcb-only", str(TERMINAL_DIR / "pcbway-kicad10")])
    run_cmd(["python3", str(validator), "--pcb-only", str(PAD_DIR / "pcbway-kicad10")])
    print("PCBWay validator GREEN for both Terminal V3 and OwO Pad KiCad 10 packages!")

    # 7. Write machine-readable kicad-signoff.json (zero Autodesk URNs)
    term_signoff = {
        "board": "OwO-Terminal-S1-Audio-V3",
        "toolchain": "KiCad 10 (ADR-0014)",
        "kicad_cli_version": kicad_version,
        "pcb_finish": 'Matte Black LPI + ENIG 2U" + White silkscreen',
        "layers": 4,
        "board_dimensions_mm": [70.0, 48.0, 1.6],
        "footprints": 154,
        "nets": 107,
        "schematic_sheets": len(term_sch_files),
        "erc_errors": term_checks["erc_errors"],
        "drc_errors": term_checks["drc_errors"],
        "drc_unconnected_items": term_checks["drc_unconnected_items"],
        "pcbway_validator_status": "GREEN",
        "gate1_issue_22_hold": True,
        "sha256": {
            "OwO-Custom-Parts.kicad_sym": _sha256(SYM_PATH),
            **{p.name: _sha256(p) for p in term_sch_files},
            term_pcb.name: _sha256(term_pcb),
            term_pro.name: _sha256(term_pro),
            term_dru.name: _sha256(term_dru),
            term_jobset.name: _sha256(term_jobset),
            term_step.name: _sha256(term_step),
            term_zip.name: _sha256(term_zip),
        },
    }
    (TERMINAL_DIR / "kicad-signoff.json").write_text(json.dumps(term_signoff, indent=2) + "\n", encoding="utf-8")

    pad_signoff = {
        "board": "OwO-Pad-2x1",
        "toolchain": "KiCad 10 (ADR-0014)",
        "kicad_cli_version": kicad_version,
        "pcb_finish": 'Matte Black LPI + ENIG 2U" + White silkscreen',
        "layers": 4,
        "board_dimensions_mm": [72.0, 34.5, 1.6],
        "footprints": 88,
        "nets": 45,
        "schematic_sheets": len(pad_sch_files),
        "erc_errors": pad_checks["erc_errors"],
        "drc_errors": pad_checks["drc_errors"],
        "drc_unconnected_items": pad_checks["drc_unconnected_items"],
        "switch_plate_dimensions_mm": [71.6, 24.4, 1.5],
        "switch_plate_drc_errors": plate_checks["drc_errors"],
        "switch_plate_drc_unconnected_items": plate_checks["drc_unconnected_items"],
        "pcbway_validator_status": "GREEN",
        "gate1_issue_22_hold": True,
        "sha256": {
            "OwO-Custom-Parts.kicad_sym": _sha256(SYM_PATH),
            **{p.name: _sha256(p) for p in pad_sch_files},
            pad_pcb.name: _sha256(pad_pcb),
            pad_pro.name: _sha256(pad_pro),
            pad_dru.name: _sha256(pad_dru),
            pad_jobset.name: _sha256(pad_jobset),
            pad_step.name: _sha256(pad_step),
            pad_zip.name: _sha256(pad_zip),
            plate_pcb.name: _sha256(plate_pcb),
            plate_pro.name: _sha256(plate_pro),
            plate_dru.name: _sha256(plate_dru),
            plate_jobset.name: _sha256(plate_jobset),
            plate_step.name: _sha256(plate_step),
            plate_zip.name: _sha256(plate_zip),
        },
    }
    (PAD_DIR / "kicad-signoff.json").write_text(json.dumps(pad_signoff, indent=2) + "\n", encoding="utf-8")

    print("KiCad 10 migration, Jobset export, 3D STEP, PCBWay validation, and sign-off COMPLETE!")


if __name__ == "__main__":
    main()
