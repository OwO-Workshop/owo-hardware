"""Regression test suite for ADR-0014 KiCad 10 ECAD migration.

Validates the migrated project-owned custom library (OwO-Custom-Parts.kicad_sym +
OwO-Custom-Parts.pretty + OwO-Custom-Parts.3dshapes), all three native KiCad 10
projects (OwO Terminal S1-Audio V3, 2x1 OwO Pad Rev A, and 1.5 mm FR-4 Switch Plate),
PCBWay 4-layer Black & Gold .kicad_dru rules, .kicad_jobset definitions, validator-GREEN
PCBWay packages with GATE 1 #22 HOLD banners, machine-readable kicad-signoff.json
digests, populated 3D PCB .step exports, and Black & Gold 3D render PNGs.

CI-compatible under both stdlib ``python3 -m unittest`` (Linux runners without KiCad or
build123d) and ``uv run --directory hardware pytest`` (runs live ``kicad-cli`` ERC/DRC
and OpenCASCADE ``build123d.import_step()`` checks when available).
"""

from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ECAD_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = ECAD_DIR.parents[1]
LIBRARIES_DIR = ECAD_DIR / "libraries"
TERMINAL_DIR = ECAD_DIR / "owo-terminal"
PAD_DIR = ECAD_DIR / "owo-pad"
PLATE_DIR = PAD_DIR / "switch-plate"
VALIDATOR_SCRIPT = (
    REPO_ROOT / ".claude" / "skills" / "pcbway-package" / "scripts" / "validate_pcbway_package.py"
)

SYM_PATH = LIBRARIES_DIR / "OwO-Custom-Parts.kicad_sym"
PRETTY_DIR = LIBRARIES_DIR / "OwO-Custom-Parts.pretty"
SHAPES_DIR = LIBRARIES_DIR / "OwO-Custom-Parts.3dshapes"

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def _find_kicad_cli() -> str | None:
    """Return local kicad-cli path if installed, otherwise None (for headless CI)."""
    found = shutil.which("kicad-cli")
    if found:
        return found
    mac_path = pathlib.Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
    if mac_path.is_file():
        return str(mac_path)
    return None


def _sha256(path: pathlib.Path) -> str:
    """Return lowercase hex SHA-256 digest for ``path``."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _assert_balanced_sexpr(test: unittest.TestCase, path: pathlib.Path) -> str:
    """Read a KiCad S-expression file and verify balanced parentheses outside strings/comments."""
    text = path.read_text(encoding="utf-8")
    depth = 0
    in_str = False
    escape = False
    for line in text.splitlines():
        if not in_str and line.lstrip().startswith("#"):
            continue
        for ch in line:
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
                depth += 1
            elif ch == ")":
                depth -= 1
                test.assertGreaterEqual(depth, 0, f"Unexpected ')' in {path}")
    test.assertEqual(depth, 0, f"Unbalanced S-expression in {path} (depth={depth})")
    test.assertFalse(in_str, f"Unterminated string literal in {path}")
    return text


def _extract_symbol_blocks(sym_text: str) -> dict[str, str]:
    """Split a .kicad_sym library into balanced top-level (symbol "NAME" ...) blocks."""
    start_lib = sym_text.find("(")
    end_lib = sym_text.rfind(")")
    inner = sym_text[start_lib + 1 : end_lib]
    inner = inner[len("kicad_symbol_lib") :]
    blocks: dict[str, str] = {}
    depth = 0
    in_str = False
    escape = False
    start = -1
    for i, ch in enumerate(inner):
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
                blk = inner[start : i + 1]
                m = re.match(r'\(symbol\s+"([^"]+)"', blk)
                if m:
                    blocks[m.group(1)] = blk
                start = -1
    return blocks


class TestKiCad10LibraryParity(unittest.TestCase):
    """Verify pin-for-pin symbol/footprint self-consistency of OwO-Custom-Parts KiCad 10 library."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.sym_text = SYM_PATH.read_text(encoding="utf-8")

    def test_01_symbol_library_valid_and_matches_footprints(self) -> None:
        _assert_balanced_sexpr(self, SYM_PATH)
        self.assertIn("(kicad_symbol_lib", self.sym_text)
        self.assertIn("(version 20251024)", self.sym_text)

        sym_blocks = _extract_symbol_blocks(self.sym_text)
        kicad_syms = set(sym_blocks)
        self.assertGreaterEqual(len(kicad_syms), 65, f"Unexpectedly few symbols: {len(kicad_syms)}")
        self.assertIn("POWER_RAIL_FLAG", kicad_syms)

        mod_pads: dict[str, set[str]] = {}
        for mod_path in PRETTY_DIR.glob("*.kicad_mod"):
            txt = mod_path.read_text(encoding="utf-8")
            mod_pads[mod_path.stem] = set(re.findall(r'\n\t\(pad "([^"]+)"', txt))

        for sym_name, blk in sorted(sym_blocks.items()):
            actual_pin_nums = re.findall(r'\(pin\s+\S+\s+\S+.*?\(number\s+"([^"]+)"', blk, re.S)
            if not sym_name.startswith(("MOUNTING_HOLE_", "OPTICAL_FIDUCIAL_")):
                self.assertTrue(actual_pin_nums, f"Symbol {sym_name} has zero pins")
            fp_m = re.search(r'\(property\s+"Footprint"\s+"([^"]*)"', blk)
            if fp_m and fp_m.group(1):
                fp_val = fp_m.group(1)
                self.assertTrue(
                    fp_val.startswith("OwO-Custom-Parts:"),
                    f"Symbol {sym_name} references non-project footprint {fp_val}",
                )
                fp_stem = fp_val.split(":", 1)[1]
                self.assertIn(fp_stem, mod_pads, f"Symbol {sym_name} references missing footprint {fp_stem}")
                missing_pads = sorted(set(actual_pin_nums) - mod_pads[fp_stem])
                self.assertEqual(
                    missing_pads,
                    [],
                    f"Symbol {sym_name} pins missing from footprint {fp_stem}: {missing_pads}",
                )

    def test_04_symbol_library_readability_margins_and_label_placement(self) -> None:
        """Verify every IC/connector symbol has >=12 mm center text clearance and outside Ref/Value."""
        sym_blocks = _extract_symbol_blocks(self.sym_text)
        for name, blk in sorted(sym_blocks.items()):
            if name.startswith(("SUPPLY_", "POWER_RAIL_FLAG", "RESISTOR_", "CAPACITOR_", "TDK_SPM", "MOUNTING_", "OPTICAL_", "BENCH_", "ONSEMI_", "KAILH_", "LITTELFUSE_", "NEXPERIA_")):
                continue
            rects = re.findall(
                r"\(rectangle\s+\(start\s+([^ ]+)\s+([^)]+)\)\s+\(end\s+([^ ]+)\s+([^)]+)\)",
                blk,
                re.S,
            )
            self.assertTrue(rects, f"{name} missing body rectangle")
            x1, y1, x2, y2 = (float(v) for v in rects[0])
            x_min, x_max = min(x1, x2), max(x1, x2)
            y_min, y_max = min(y1, y2), max(y1, y2)

            pins = re.findall(
                r'\(pin\s+\S+\s+\S+\s+\(at\s+([^ ]+)\s+([^ ]+)\s+([^)]+)\).*?\(name\s+"([^"]+)"\s+\(effects\s+\(font\s+\(size\s+([^ ]+)',
                blk,
                re.S,
            )
            left_w = 0.0
            right_w = 0.0
            for px_s, _py_s, ang_s, pname, fsize_s in pins:
                px, ang, fsize = float(px_s), float(ang_s), float(fsize_s)
                est_w = len(pname) * fsize * 0.85
                if abs(ang) < 1.0 and px < 0:
                    left_w = max(left_w, est_w)
                elif abs(ang - 180.0) < 1.0 and px > 0:
                    right_w = max(right_w, est_w)
            if left_w > 0 and right_w > 0:
                clear_gap = (x_max - x_min) - 2.032 - left_w - right_w
                self.assertGreaterEqual(
                    clear_gap,
                    12.0,
                    f"Symbol {name} center gap {clear_gap:.2f} mm < 12.0 mm (box={x_max - x_min:.2f}, L={left_w:.2f}, R={right_w:.2f})",
                )

            ref_m = re.search(r'\(property\s+"Reference"\s+"[^"]*"\s+\(at\s+([^ ]+)\s+([^ ]+)\s+', blk)
            val_m = re.search(r'\(property\s+"Value"\s+"[^"]*"\s+\(at\s+([^ ]+)\s+([^ ]+)\s+', blk)
            self.assertIsNotNone(ref_m, f"{name} missing Reference property")
            self.assertIsNotNone(val_m, f"{name} missing Value property")
            self.assertGreater(float(ref_m.group(2)), y_max, f"{name} Reference not above symbol box")
            self.assertLess(float(val_m.group(2)), y_min, f"{name} Value not below symbol box")

    def test_02_footprint_library_valid_and_3d_models(self) -> None:
        mod_files = {p.stem: p for p in PRETTY_DIR.glob("*.kicad_mod")}
        self.assertEqual(
            len(mod_files),
            32,
            f"Expected 32 footprints in OwO-Custom-Parts.pretty, found {len(mod_files)}",
        )

        model_refs = 0
        for name, mod_path in sorted(mod_files.items()):
            txt = _assert_balanced_sexpr(self, mod_path)
            self.assertNotIn('"UNDEFINED"', txt, f"{name} contains UNDEFINED layer")

            actual_pads = len(re.findall(r'\n\t\(pad "', txt))
            self.assertGreater(actual_pads, 0, f"Footprint {name} has zero pads/holes")

            m_model = re.search(r'\(model "([^"]+)"', txt)
            if m_model:
                model_refs += 1
                step_name = pathlib.Path(m_model.group(1)).name
                step_file = SHAPES_DIR / step_name
                self.assertTrue(step_file.is_file(), f"Missing 3D STEP model {step_file} referenced by {name}")
                self.assertGreater(step_file.stat().st_size, 1024, f"Empty STEP model {step_file}")

        self.assertEqual(model_refs, 26, "Expected 26 populated footprints to reference 3D STEP envelopes")

        # Verify SK6812MINI-E cutout on Edge.Cuts and GCT_USB4105 plated oval slots + clean NPTH
        sk_txt = (PRETTY_DIR / "SK6812MINI_E_REVERSE_MOUNT_CUTOUT.kicad_mod").read_text(encoding="utf-8")
        self.assertIn('(layer "Edge.Cuts")', sk_txt)
        usb_txt = (PRETTY_DIR / "GCT_USB4105_GF_A_USBC_16PIN.kicad_mod").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"\(drill oval ", usb_txt)), 4)
        self.assertNotIn('(size 0.9548 0.9548)', usb_txt)

    def test_03_project_library_tables_exist(self) -> None:
        for directory in (LIBRARIES_DIR, TERMINAL_DIR, PAD_DIR, PLATE_DIR):
            for tbl in ("sym-lib-table", "fp-lib-table"):
                tbl_path = directory / tbl
                self.assertTrue(tbl_path.is_file(), f"Missing {tbl_path}")
                txt = _assert_balanced_sexpr(self, tbl_path)
                self.assertIn('"OwO-Custom-Parts"', txt)


class TestKiCad10ProjectsAndSignoff(unittest.TestCase):
    """Verify KiCad 10 projects, Black & Gold rules, Jobsets, PCBWay packages, STEP, and sign-off."""

    def test_01_all_kicad10_projects_parse_with_black_and_gold_stackup(self) -> None:
        pcb_specs = [
            (TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pcb", 170, 4),
            (PAD_DIR / "OwO-Pad-2x1.kicad_pcb", 103, 4),
            (PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_pcb", 0, 2),
        ]
        for pcb_path, expected_fps, expected_layers in pcb_specs:
            txt = _assert_balanced_sexpr(self, pcb_path)
            self.assertNotIn('"UNDEFINED"', txt, f"{pcb_path.name} contains UNDEFINED layer")
            self.assertIn('(copper_finish "ENIG")', txt, f"{pcb_path.name} missing ENIG finish")
            self.assertIn('(color "Black")', txt, f"{pcb_path.name} missing Matte Black mask color")
            self.assertIn('(color "White")', txt, f"{pcb_path.name} missing White silkscreen color")
            fp_count = len(re.findall(r'^\t\(footprint "', txt, re.M))
            self.assertEqual(fp_count, expected_fps, f"Footprint count drift in {pcb_path.name}")
            if expected_layers == 4:
                self.assertIn('"In1.Cu"', txt)
                self.assertIn('"In2.Cu"', txt)

        # Verify Terminal V3 -X ESP32 antenna keepout zone is present
        term_pcb = (TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pcb").read_text(encoding="utf-8")
        self.assertIn('"ESP32_ANTENNA_KEEPOUT"', term_pcb)

        # Verify all hierarchical schematic sheets parse cleanly
        sch_files = [
            TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_sch",
            TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet2-MCU.kicad_sch",
            TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet3-Display.kicad_sch",
            TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet4-Audio-RGB.kicad_sch",
            PAD_DIR / "OwO-Pad-2x1.kicad_sch",
            PAD_DIR / "OwO-Pad-2x1-Sheet2-MCU-Keys-RGB.kicad_sch",
        ]
        for sch_path in sch_files:
            txt = _assert_balanced_sexpr(self, sch_path)
            self.assertIn("(kicad_sch", txt)

    def test_02_custom_drc_rules_and_jobsets_enforce_pcbway_black_and_gold(self) -> None:
        dru_files = [
            TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_dru",
            PAD_DIR / "OwO-Pad-2x1.kicad_dru",
            PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_dru",
        ]
        for dru in dru_files:
            txt = _assert_balanced_sexpr(self, dru)
            self.assertIn("0.10mm", txt)
            self.assertIn("0.127mm", txt)
            self.assertIn("USB2_90OHM_DIFF", txt)

        jobset_files = [
            TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_jobset",
            PAD_DIR / "OwO-Pad-2x1.kicad_jobset",
            PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_jobset",
        ]
        for js in jobset_files:
            data = json.loads(js.read_text(encoding="utf-8"))
            job_types = {j["type"] for j in data["jobs"]}
            self.assertIn("pcb_export_gerbers", job_types)
            self.assertIn("pcb_export_drill", job_types)
            self.assertIn("pcb_export_pdf", job_types)

    def test_03_kicad_signoff_json_zero_errors_matching_sha256_and_zero_autodesk_urns(self) -> None:
        signoff_specs = [
            (
                TERMINAL_DIR / "kicad-signoff.json",
                {
                    "OwO-Custom-Parts.kicad_sym": SYM_PATH,
                    "OwO-Terminal-S1-Audio-V3.kicad_sch": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_sch",
                    "OwO-Terminal-S1-Audio-V3-Sheet2-MCU.kicad_sch": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet2-MCU.kicad_sch",
                    "OwO-Terminal-S1-Audio-V3-Sheet3-Display.kicad_sch": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet3-Display.kicad_sch",
                    "OwO-Terminal-S1-Audio-V3-Sheet4-Audio-RGB.kicad_sch": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet4-Audio-RGB.kicad_sch",
                    "OwO-Terminal-S1-Audio-V3.kicad_pcb": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pcb",
                    "OwO-Terminal-S1-Audio-V3.kicad_pro": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pro",
                    "OwO-Terminal-S1-Audio-V3.kicad_dru": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_dru",
                    "OwO-Terminal-S1-Audio-V3.kicad_jobset": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_jobset",
                    "OwO-Terminal-S1-Audio-V3-PCB.step": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-PCB.step",
                    "owo-terminal-v3-kicad10-gerbers.zip": TERMINAL_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-terminal-v3-kicad10-gerbers.zip",
                },
            ),
            (
                PAD_DIR / "kicad-signoff.json",
                {
                    "OwO-Custom-Parts.kicad_sym": SYM_PATH,
                    "OwO-Pad-2x1.kicad_sch": PAD_DIR / "OwO-Pad-2x1.kicad_sch",
                    "OwO-Pad-2x1-Sheet2-MCU-Keys-RGB.kicad_sch": PAD_DIR / "OwO-Pad-2x1-Sheet2-MCU-Keys-RGB.kicad_sch",
                    "OwO-Pad-2x1.kicad_pcb": PAD_DIR / "OwO-Pad-2x1.kicad_pcb",
                    "OwO-Pad-2x1.kicad_pro": PAD_DIR / "OwO-Pad-2x1.kicad_pro",
                    "OwO-Pad-2x1.kicad_dru": PAD_DIR / "OwO-Pad-2x1.kicad_dru",
                    "OwO-Pad-2x1.kicad_jobset": PAD_DIR / "OwO-Pad-2x1.kicad_jobset",
                    "OwO-Pad-2x1-PCB.step": PAD_DIR / "OwO-Pad-2x1-PCB.step",
                    "owo-pad-2x1-kicad10-gerbers.zip": PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-gerbers.zip",
                    "OwO-Pad-Switch-Plate-1p5mm.kicad_pcb": PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_pcb",
                    "OwO-Pad-Switch-Plate-1p5mm.kicad_pro": PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_pro",
                    "OwO-Pad-Switch-Plate-1p5mm.kicad_dru": PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_dru",
                    "OwO-Pad-Switch-Plate-1p5mm.kicad_jobset": PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_jobset",
                    "OwO-Pad-Switch-Plate-1p5mm.step": PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.step",
                    "OwO-Pad-Switch-Plate-1p5mm-gerbers.zip": PLATE_DIR / "gerbers-kicad10" / "OwO-Pad-Switch-Plate-1p5mm-gerbers.zip",
                },
            ),
        ]
        for signoff_path, file_map in signoff_specs:
            raw = signoff_path.read_text(encoding="utf-8")
            self.assertNotIn("urn:" + "adsk", raw, f"Autodesk URN forbidden in {signoff_path}")
            data = json.loads(raw)
            self.assertEqual(data["erc_errors"], 0)
            self.assertEqual(data["drc_errors"], 0)
            self.assertEqual(data["drc_unconnected_items"], 0)
            self.assertEqual(data["pcbway_validator_status"], "GREEN")
            self.assertTrue(data["gate1_issue_22_hold"])
            for key, path in file_map.items():
                self.assertEqual(
                    data["sha256"][key],
                    _sha256(path),
                    f"SHA-256 mismatch for {key} in {signoff_path.name}",
                )

    def test_04_pcbway_validator_green_and_gate1_hold_preserved(self) -> None:
        for pkg_root in (TERMINAL_DIR / "pcbway-kicad10", PAD_DIR / "pcbway-kicad10"):
            res = subprocess.run(
                [sys.executable, str(VALIDATOR_SCRIPT), "--pcb-only", str(pkg_root)],
                text=True,
                capture_output=True,
            )
            self.assertEqual(
                res.returncode,
                0,
                f"PCBWay validator failed on {pkg_root}:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}",
            )
            self.assertIn("GREEN:", res.stdout)
            fab = (pkg_root / "01-pcb-pcba" / "FAB-NOTES.txt").read_text(encoding="utf-8")
            self.assertIn("GATE 1", fab.upper())
            self.assertIn("#22", fab)
            self.assertIn("Matte Black", fab)
            self.assertIn('ENIG 2U"', fab)

        plate_zip = PLATE_DIR / "gerbers-kicad10" / "OwO-Pad-Switch-Plate-1p5mm-gerbers.zip"
        self.assertTrue(plate_zip.is_file())
        with zipfile.ZipFile(plate_zip) as zf:
            names = set(zf.namelist())
            self.assertIn("OwO-Pad-Switch-Plate-1p5mm.GKO", names)
            self.assertIn("OwO-Pad-Switch-Plate-1p5mm-NPTH.DRL", names)

    def test_05_step_models_and_black_and_gold_renders_valid(self) -> None:
        step_files = [
            TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-PCB.step",
            PAD_DIR / "OwO-Pad-2x1-PCB.step",
            PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.step",
        ]
        for step_path in step_files:
            self.assertTrue(step_path.is_file(), f"Missing STEP {step_path}")
            head = step_path.read_text(encoding="utf-8", errors="ignore")
            self.assertTrue(head.startswith("ISO-10303-21;"), f"Invalid STEP header in {step_path}")
            self.assertIn("MANIFOLD_SOLID_BREP", head, f"No solid B-rep found in {step_path}")

        render_files = [
            TERMINAL_DIR / "renders" / "OwO-Terminal-S1-Audio-V3-top.png",
            TERMINAL_DIR / "renders" / "OwO-Terminal-S1-Audio-V3-bottom.png",
            TERMINAL_DIR / "renders" / "OwO-Terminal-S1-Audio-V3-iso.png",
            PAD_DIR / "renders" / "OwO-Pad-2x1-top.png",
            PAD_DIR / "renders" / "OwO-Pad-2x1-bottom.png",
            PAD_DIR / "renders" / "OwO-Pad-2x1-iso.png",
            PAD_DIR / "renders" / "OwO-Pad-Switch-Plate-1p5mm-top.png",
        ]
        for png in render_files:
            self.assertTrue(png.is_file(), f"Missing 3D render {png}")
            raw = png.read_bytes()
            self.assertTrue(raw.startswith(PNG_MAGIC), f"Invalid PNG signature in {png}")
            self.assertGreater(len(raw), 50_000, f"Unexpectedly small PNG {png}")

    def test_06_build123d_step_bounding_boxes_when_installed(self) -> None:
        try:
            from build123d import import_step
        except ImportError:
            self.skipTest("build123d not installed in this Python environment (CI stdlib runner)")

        term_shape = import_step(str(TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-PCB.step"))
        tbb = term_shape.bounding_box()
        self.assertAlmostEqual(tbb.size.X, 70.0, places=1)
        self.assertGreaterEqual(tbb.size.Y, 48.0)
        self.assertGreaterEqual(len(term_shape.solids()), 300)
        self.assertGreaterEqual(tbb.max.Z, 5.5, "Terminal populated STEP missing tall components (JST/USB-C)")

        pad_shape = import_step(str(PAD_DIR / "OwO-Pad-2x1-PCB.step"))
        pbb = pad_shape.bounding_box()
        self.assertAlmostEqual(pbb.size.X, 72.0, places=1)
        self.assertGreaterEqual(pbb.size.Y, 34.5)
        self.assertGreaterEqual(len(pad_shape.solids()), 200)
        self.assertLessEqual(pbb.min.Z, -1.5, "OwO Pad populated STEP missing bottom Kailh socket envelope")

        plate_shape = import_step(str(PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.step"))
        sbb = plate_shape.bounding_box()
        self.assertAlmostEqual(sbb.size.X, 71.6, places=1)
        self.assertAlmostEqual(sbb.size.Y, 24.4, places=1)
        self.assertAlmostEqual(sbb.size.Z, 1.5, places=1)

    def test_07_live_kicad_cli_zero_erc_and_zero_drc_when_installed(self) -> None:
        kicad_cli = _find_kicad_cli()
        if kicad_cli is None:
            self.skipTest("kicad-cli not installed in this environment (Linux CI runner)")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = pathlib.Path(tmp)
            for name, sch_path in (
                ("terminal", TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_sch"),
                ("pad", PAD_DIR / "OwO-Pad-2x1.kicad_sch"),
            ):
                out_json = tmp_dir / f"{name}_erc.json"
                res = subprocess.run(
                    [
                        kicad_cli,
                        "sch",
                        "erc",
                        "--format",
                        "json",
                        "--severity-error",
                        "--exit-code-violations",
                        "-o",
                        str(out_json),
                        str(sch_path),
                    ],
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(res.returncode, 0, f"Live ERC failed on {name}:\n{res.stdout}\n{res.stderr}")
                data = json.loads(out_json.read_text(encoding="utf-8"))
                err_count = sum(len(s.get("violations", [])) for s in data.get("sheets", []))
                self.assertEqual(err_count, 0, f"ERC errors found on {name}")

            for name, pcb_path in (
                ("terminal", TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pcb"),
                ("pad", PAD_DIR / "OwO-Pad-2x1.kicad_pcb"),
                ("plate", PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_pcb"),
            ):
                out_json = tmp_dir / f"{name}_drc.json"
                drc_cmd = [
                    kicad_cli,
                    "pcb",
                    "drc",
                    "--refill-zones",
                    "--format",
                    "json",
                    "--severity-error",
                    "--exit-code-violations",
                ]
                if name in ("terminal", "pad"):
                    drc_cmd.append("--schematic-parity")
                drc_cmd.extend(["-o", str(out_json), str(pcb_path)])
                res = subprocess.run(drc_cmd, text=True, capture_output=True)
                self.assertEqual(res.returncode, 0, f"Live DRC failed on {name}:\n{res.stdout}\n{res.stderr}")
                data = json.loads(out_json.read_text(encoding="utf-8"))
                self.assertEqual(len(data.get("violations", [])), 0, f"DRC errors on {name}")
                self.assertEqual(len(data.get("unconnected_items", [])), 0, f"Unconnected items on {name}")
                self.assertEqual(len(data.get("schematic_parity", [])), 0, f"Schematic parity errors on {name}")
                if name in ("terminal", "pad"):
                    parity_all = tmp_dir / f"{name}_drc_all.json"
                    subprocess.run(
                        [
                            kicad_cli,
                            "pcb",
                            "drc",
                            "--schematic-parity",
                            "--format",
                            "json",
                            "--severity-all",
                            "-o",
                            str(parity_all),
                            str(pcb_path),
                        ],
                        text=True,
                        capture_output=True,
                        check=True,
                    )
                    pdata = json.loads(parity_all.read_text(encoding="utf-8"))
                    net_mismatches = [
                        p
                        for p in pdata.get("schematic_parity", [])
                        if p.get("type") == "net_conflict" and "doesn't match net" in p.get("description", "")
                    ]
                    self.assertEqual(
                        net_mismatches,
                        [],
                        f"{name} has connected-pad net_conflict mismatches: {net_mismatches[:5]}",
                    )
                    if name == "terminal":
                        self.assertEqual(
                            pdata.get("schematic_parity", []),
                            [],
                            f"terminal has schematic_parity warnings/errors: {pdata.get('schematic_parity', [])[:5]}",
                        )
                        lib_mismatches = [
                            v for v in pdata.get("violations", []) if v.get("type") == "lib_footprint_mismatch"
                        ]
                        self.assertEqual(
                            lib_mismatches,
                            [],
                            f"terminal has lib_footprint_mismatch warnings: {lib_mismatches[:5]}",
                        )

    def test_08_all_six_schematics_readable_values_labels_and_zones(self) -> None:
        """Regression guard (#99): clean passive values, proper label angles, zero overlaps or duplicate junctions."""
        sch_files = [
            TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_sch",
            TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet2-MCU.kicad_sch",
            TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet3-Display.kicad_sch",
            TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet4-Audio-RGB.kicad_sch",
            PAD_DIR / "OwO-Pad-2x1.kicad_sch",
            PAD_DIR / "OwO-Pad-2x1-Sheet2-MCU-Keys-RGB.kicad_sch",
        ]
        paper_dims = {"A3": (420.0, 297.0), "A2": (594.0, 420.0)}
        for sch_path in sch_files:
            with self.subTest(sheet=sch_path.name):
                txt = sch_path.read_text(encoding="utf-8")
                paper_m = re.search(r'\(paper\s+"(A[23])"\)', txt)
                self.assertIsNotNone(paper_m, f"{sch_path.name} missing paper size")
                pw, ph = paper_dims[paper_m.group(1)]

                bad_vals = re.findall(
                    r'\(property\s+"Value"\s+"((?:RESISTOR|CAPACITOR|TDK_SPM4020T)[^"]*)"',
                    txt,
                )
                self.assertEqual(bad_vals, [], f"{sch_path.name} has verbose passive Values: {bad_vals[:5]}")

                wires = [
                    (float(x1), float(y1), float(x2), float(y2))
                    for x1, y1, x2, y2 in re.findall(
                        r"\(wire\s+\(pts\s+\(xy\s+([^ ]+)\s+([^)]+)\)\s+\(xy\s+([^ ]+)\s+([^)]+)\)\)",
                        txt,
                        re.S,
                    )
                ]
                label_boxes: list[tuple[str, float, float, float, float]] = []
                for lname, lx_s, ly_s, lang_s, fsize_s in re.findall(
                    r'\(global_label\s+"([^"]+)"\s+\(shape\s+\S+\)\s+\(at\s+([^ ]+)\s+([^ ]+)\s+([^)]+)\)\s+\(effects\s+\(font\s+\(size\s+([^ ]+)',
                    txt,
                    re.S,
                ):
                    lx, ly, lang, fsize = float(lx_s), float(ly_s), float(lang_s), float(fsize_s)
                    for x1, y1, x2, y2 in wires:
                        if abs(y1 - y2) < 0.05 and abs(y1 - ly) < 0.05:
                            if abs(x2 - lx) < 0.05:
                                other_x = x1
                            elif abs(x1 - lx) < 0.05:
                                other_x = x2
                            else:
                                continue
                            if abs(lx - other_x) > 0.5:
                                expected_ang = 180.0 if lx < other_x else 0.0
                                self.assertEqual(
                                    lang,
                                    expected_ang,
                                    f"{sch_path.name}: global_label '{lname}' at ({lx},{ly}) must have angle={expected_ang}",
                                )
                    w_est = len(lname) * fsize * 0.78 + 2.0
                    h_half = fsize * 0.80
                    bx1, bx2 = (lx - w_est, lx) if abs(lang - 180.0) < 1.0 else (lx, lx + w_est)
                    label_boxes.append((lname, bx1, ly - h_half, bx2, ly + h_half))

                for i in range(len(label_boxes)):
                    n1, a1, b1, c1, d1 = label_boxes[i]
                    for j in range(i + 1, len(label_boxes)):
                        n2, a2, b2, c2, d2 = label_boxes[j]
                        overlaps = (a1 < c2 - 0.2) and (c1 > a2 + 0.2) and (b1 < d2 - 0.1) and (d1 > b2 + 0.1)
                        self.assertFalse(
                            overlaps,
                            f"{sch_path.name}: colliding global_labels '{n1}' ({a1:.1f}..{c1:.1f}, y={b1:.1f}..{d1:.1f}) and '{n2}' ({a2:.1f}..{c2:.1f}, y={b2:.1f}..{d2:.1f})",
                        )

                juncs = re.findall(r"\(junction\s+\(at\s+([^ ]+)\s+([^)]+)\)", txt)
                self.assertEqual(
                    len(juncs),
                    len(set(juncs)),
                    f"{sch_path.name} contains duplicate junction coordinates",
                )

                sheet_boxes = [
                    (float(sx), float(sy), float(sx) + float(sw), float(sy) + float(sh))
                    for sx, sy, sw, sh in re.findall(
                        r"^\t\(sheet\s+\(at\s+([^ ]+)\s+([^)]+)\)\s+\(size\s+([^ ]+)\s+([^)]+)\)",
                        txt,
                        re.M | re.S,
                    )
                ]
                for lib_id, mx_s, my_s in re.findall(
                    r'^\t\(symbol\s+\(lib_id\s+"OwO-Custom-Parts:((?:MOUNTING_HOLE|OPTICAL_FIDUCIAL|POWER_RAIL_FLAG)[^"]*)"\)\s+\(at\s+([^ ]+)\s+([^ ]+)\s+',
                    txt,
                    re.M | re.S,
                ):
                    mx, my = float(mx_s), float(my_s)
                    if lib_id == "POWER_RAIL_FLAG":
                        in_title = (mx > pw - 125.0) and (my > ph - 52.0)
                        self.assertFalse(
                            in_title,
                            f"{sch_path.name}: POWER_RAIL_FLAG at ({mx},{my}) overlaps title block",
                        )
                    else:
                        for bx1, by1, bx2, by2 in sheet_boxes:
                            overlaps = (bx1 - 6.0 <= mx <= bx2 + 6.0) and (by1 - 6.0 <= my <= by2 + 6.0)
                            self.assertFalse(
                                overlaps,
                                f"{sch_path.name}: {lib_id} at ({mx},{my}) collides with sheet box {(bx1, by1, bx2, by2)}",
                            )

                dashed_boxes = re.findall(
                    r"^\t\(rectangle\s+\(start\s+[^)]+\)\s+\(end\s+[^)]+\)\s+\(stroke\s+\(width\s+[^)]+\)\s+\(type dash\)",
                    txt,
                    re.M | re.S,
                )
                self.assertGreaterEqual(
                    len(dashed_boxes),
                    2,
                    f"{sch_path.name} missing titled sheet-level dashed functional block frames",
                )

    def test_09_redraw_helper_escaping_and_sexpr_error_handling(self) -> None:
        """Verify redraw_kicad10_schematics esc/unesc round-trip and fail-closed S-expr parsing."""
        sys.path.insert(0, str(ECAD_DIR))
        try:
            import redraw_kicad10_schematics as redraw
        finally:
            sys.path.pop(0)
        sample = 'Line1\n"Quoted" \\ path'
        self.assertEqual(redraw.unesc(redraw.esc(sample)), sample)
        with self.assertRaises(ValueError):
            redraw.split_top_level_sexprs("(unclosed (foo)")
        with self.assertRaises(ValueError):
            redraw.split_top_level_sexprs('(unterminated "str)')
        with self.assertRaises(ValueError):
            redraw.unwrap_root_sexpr("(wrong_root)", "kicad_sch")

    def test_10_usb4105_pip_paste_and_pad_hybrid_bom(self) -> None:
        """Verify GCT USB4105 SHIELD_1..4 PIP F.Paste apertures and Pad J1 Hybrid BOM/FAB-NOTES (#130)."""
        shield_names = ("SHIELD_1", "SHIELD_2", "SHIELD_3", "SHIELD_4")

        def _assert_shield_pads_have_pip_paste(block: str, label: str) -> None:
            for sname in shield_names:
                m = re.search(rf'\(pad "{sname}" thru_hole oval(.*?)\n\t+\)', block, re.S)
                self.assertIsNotNone(m, f"{label}: missing {sname} thru_hole oval pad")
                pad_body = m.group(1)
                self.assertIn(
                    '(layers "*.Cu" "*.Mask" "F.Paste")',
                    pad_body,
                    f"{label} {sname}: missing F.Paste layer for PIP reflow",
                )
                self.assertIn(
                    "(solder_paste_margin 0.1)",
                    pad_body,
                    f"{label} {sname}: missing 0.1 mm PIP solder_paste_margin for 0.10 mm stencil",
                )

        # 1. Library footprint
        usb_mod = (PRETTY_DIR / "GCT_USB4105_GF_A_USBC_16PIN.kicad_mod").read_text(encoding="utf-8")
        _assert_shield_pads_have_pip_paste(usb_mod, "GCT_USB4105_GF_A_USBC_16PIN.kicad_mod")

        # 2. Embedded footprints in Terminal (J1, J2) and Pad (J1) PCBs
        for pcb_path, expected_refs in (
            (TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pcb", ("J1", "J2")),
            (PAD_DIR / "OwO-Pad-2x1.kicad_pcb", ("J1",)),
        ):
            pcb_txt = pcb_path.read_text(encoding="utf-8")
            usb_blocks = re.findall(
                r'\t\(footprint "OwO-Custom-Parts:GCT_USB4105_GF_A_USBC_16PIN"(.*?)\n\t\)',
                pcb_txt,
                re.S,
            )
            found_refs: dict[str, str] = {}
            for blk in usb_blocks:
                rm = re.search(r'\(property "Reference" "([^"]+)"', blk)
                self.assertIsNotNone(rm, f"{pcb_path.name}: USB4105 footprint missing Reference")
                found_refs[rm.group(1)] = blk
            for ref in expected_refs:
                self.assertIn(ref, found_refs, f"{pcb_path.name}: missing USB4105 {ref}")
                _assert_shield_pads_have_pip_paste(found_refs[ref], f"{pcb_path.name}:{ref}")

        # 4. Exported .GTP Gerbers emit 16 paste flashes per USB-C receptacle (12 SMD + 4 SHIELD PIP)
        for zip_path, gtp_member, refs in (
            (
                TERMINAL_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-terminal-v3-kicad10-gerbers.zip",
                "owo-terminal-v3-kicad10.GTP",
                ("J1", "J2"),
            ),
            (
                PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-gerbers.zip",
                "owo-pad-2x1-kicad10.GTP",
                ("J1",),
            ),
        ):
            with zipfile.ZipFile(zip_path) as zf:
                gtp_txt = zf.read(gtp_member).decode("utf-8")
            # Locate the oval PIP aperture codes (front 1.20x2.20 mm, rear 1.25x2.30 mm)
            front_ap = re.search(r"%ADD(\d+)O,1\.200000X2\.200000\*%", gtp_txt)
            rear_ap = re.search(r"%ADD(\d+)O,1\.250000X2\.300000\*%", gtp_txt)
            self.assertIsNotNone(front_ap, f"{gtp_member}: missing 1.20x2.20 mm oval PIP aperture for SHIELD_1/2")
            self.assertIsNotNone(rear_ap, f"{gtp_member}: missing 1.25x2.30 mm oval PIP aperture for SHIELD_3/4")
            front_code, rear_code = f"D{front_ap.group(1)}*", f"D{rear_ap.group(1)}*"
            for ref in refs:
                blocks = re.findall(rf"%TO\.C,{ref}\*%.*?%TD\*%", gtp_txt, re.S)
                self.assertTrue(blocks, f"{gtp_member}: missing %TO.C,{ref}*% block")
                combined = "\n".join(blocks)
                flashes = len(re.findall(r"D03\*", combined))
                self.assertEqual(
                    flashes,
                    16,
                    f"{gtp_member} {ref}: expected 16 paste flashes (12 SMD + 4 SHIELD PIP), got {flashes}",
                )
                self.assertIn(front_code, combined, f"{gtp_member} {ref}: missing SHIELD_1/2 PIP aperture {front_code}")
                self.assertIn(rear_code, combined, f"{gtp_member} {ref}: missing SHIELD_3/4 PIP aperture {rear_code}")

        # 5. Pad BOM marks J1 as Type=Hybrid and retains J1 in CPL (single source of truth in pcbway-kicad10)
        for bom_path in (
            PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-BOM.csv",
        ):
            with bom_path.open(encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            j1_rows = [r for r in rows if r.get("Designator") == "J1"]
            self.assertEqual(len(j1_rows), 1, f"{bom_path.name}: expected 1 J1 row")
            self.assertEqual(j1_rows[0]["MPN"], "USB4105-GF-A")
            self.assertEqual(j1_rows[0]["Type"], "Hybrid", f"{bom_path.name}: J1 Type must be Hybrid")

        for cpl_path in (
            PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-CPL.csv",
        ):
            with cpl_path.open(encoding="utf-8", newline="") as fh:
                cpl_rows = list(csv.DictReader(fh))
            j1_cpl = [r for r in cpl_rows if r.get("Designator") == "J1"]
            self.assertEqual(len(j1_cpl), 1, f"{cpl_path.name}: J1 must be retained in CPL")

        # 6. Pad FAB-NOTES.txt calls out Paste-in-Hole reflow for J1
        for fab_path in (
            PAD_DIR / "FAB-NOTES.txt",
            PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "FAB-NOTES.txt",
        ):
            fab_txt = fab_path.read_text(encoding="utf-8")
            self.assertRegex(
                fab_txt,
                r"(?i)paste-in-hole.*J1|J1.*paste-in-hole",
                f"{fab_path}: missing Paste-in-Hole callout for J1",
            )

    def test_11_pre_evt_bom_sourcing_fixes(self) -> None:
        """Verify #139 pre-EVT BOM fixes: MX2A-G1NB, no Molex 502598-4591, Pad R3, LCSC PNs, DNP EVT pogos."""
        # 1. Cherry MX2A-G1NB replaces MX2A-G1NA across BOM, docs, symbol, footprint
        for path in (
            REPO_ROOT / "hardware" / "BOM.md",
            REPO_ROOT / "hardware" / "datasheets" / "README.md",
            REPO_ROOT / "docs" / "SPEC.md",
            REPO_ROOT / "AGENTS.md",
            PRETTY_DIR / "KAILH_CPG151101S11_MX_5PIN_HOTSWAP.kicad_mod",
            SYM_PATH,
        ):
            txt = path.read_text(encoding="utf-8")
            self.assertIn("MX2A-G1NB", txt, f"{path}: missing Cherry MX2A-G1NB")
            self.assertNotIn("MX2A-G1NA", txt, f"{path}: stale Cherry MX2A-G1NA remains")

        # 2. Zero references to obsolete Molex 502598-4591 in hardware/ or docs/
        this_file = pathlib.Path(__file__).resolve()
        for root_dir in (REPO_ROOT / "hardware", REPO_ROOT / "docs"):
            for p in root_dir.rglob("*"):
                if not p.is_file() or p.resolve() == this_file or p.suffix.lower() not in {".md", ".txt", ".csv", ".py", ".json", ".toml", ".kicad_sym", ".kicad_sch", ".kicad_mod"}:
                    continue
                txt = p.read_text(encoding="utf-8", errors="ignore")
                self.assertNotIn("502598-4591", txt, f"{p}: obsolete Molex 502598-4591 remains")

        # 3. Pad R3 is RC0603FR-07100KL (#303: 100k/33k PR1 divider) with no C22980 collision
        for bom_path in (
            PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-BOM.csv",
        ):
            with bom_path.open(encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            r3_rows = [r for r in rows if "R3" in [d.strip() for d in r.get("Designator", "").split(",")]]
            self.assertEqual(len(r3_rows), 1, f"{bom_path.name}: expected 1 R3 row")
            self.assertEqual(r3_rows[0]["MPN"], "RC0603FR-07100KL", f"{bom_path.name}: R3 MPN mismatch")
            self.assertNotIn("C22980", r3_rows[0]["Supplier PN"], f"{bom_path.name}: R3 has C22980 collision")

        # 4. Verified 1:1 LCSC C-numbers in symbol library and EVT BOM CSVs
        expected_lcsc = {
            "USB2514B-AEZC-TR": "C16251",
            "CP2102N-A02-GQFN24R": "C969151",
            "MAX98357AETE+T": "C910544",
            "USB4105-GF-A": "C3020560",
            "SM02B-GHS-TB(LF)(SN)": "C189893",
            "FH35C-45S-0.3SHW(50)": "C424664",
            "SMF5.0A": "C151296",
            "PESD5V0S1BA,115": "C19224",
            "ABM8-272-T3": "C20625731",
        }
        sym_txt = SYM_PATH.read_text(encoding="utf-8")
        for mpn, lcsc in expected_lcsc.items():
            self.assertIn(lcsc, sym_txt, f"OwO-Custom-Parts.kicad_sym: missing LCSC {lcsc} for {mpn}")

        term_bom_path = TERMINAL_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-terminal-v3-kicad10-BOM.csv"
        pad_bom_path = PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-BOM.csv"
        for bom_path, mpns in (
            (term_bom_path, ("USB2514B-AEZC-TR", "CP2102N-A02-GQFN24R", "MAX98357AETE+T", "USB4105-GF-A", "SM02B-GHS-TB(LF)(SN)", "FH35C-45S-0.3SHW(50)", "SMF5.0A", "PESD5V0S1BA,115")),
            (pad_bom_path, ("USB4105-GF-A", "ABM8-272-T3", "SMF5.0A", "PESD5V0S1BA,115")),
        ):
            with bom_path.open(encoding="utf-8", newline="") as fh:
                bom_rows = {r["MPN"]: r for r in csv.DictReader(fh)}
            for mpn in mpns:
                self.assertIn(mpn, bom_rows)
                self.assertIn(expected_lcsc[mpn], bom_rows[mpn]["Supplier PN"], f"{bom_path.name} {mpn}: missing {expected_lcsc[mpn]}")
                self.assertIn("LCSC", bom_rows[mpn]["Supplier"], f"{bom_path.name} {mpn}: Supplier missing LCSC")

        # 5. Terminal J3 and Pad J2 Mill-Max THT pogos marked DNP (Qty=0, Type=DNP) — bench hand-solder for EVT
        for bom_path, desig, mpn in (
            (term_bom_path, "J3", "829-22-005-20-001101"),
            (pad_bom_path, "J2", "399-10-105-10-008000"),
        ):
            with bom_path.open(encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            pogo_rows = [r for r in rows if r.get("Designator") == desig]
            self.assertEqual(len(pogo_rows), 1, f"{bom_path.name}: expected 1 {desig} row")
            self.assertEqual(pogo_rows[0]["MPN"], mpn)
            self.assertEqual(pogo_rows[0]["Qty"], "0", f"{bom_path.name}: {desig} Qty must be 0 for DNP (#189)")
            self.assertEqual(pogo_rows[0]["Type"], "DNP", f"{bom_path.name}: {desig} Type must be DNP (#189)")
            self.assertIn("DNP", pogo_rows[0]["Remarks"], f"{bom_path.name}: {desig} Remarks must mark DNP for EVT")
            self.assertRegex(pogo_rows[0]["Remarks"], r"(?i)hand-solder.*EVT|EVT.*hand-solder")

        for fab_path, desig in (
            (TERMINAL_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "FAB-NOTES.txt", "J3"),
            (PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "FAB-NOTES.txt", "J2"),
            (PAD_DIR / "FAB-NOTES.txt", "J2"),
        ):
            fab_txt = fab_path.read_text(encoding="utf-8")
            self.assertRegex(
                fab_txt,
                rf"(?i){desig}.*DNP.*hand-solder|DNP.*{desig}.*hand-solder",
                f"{fab_path}: missing DNP bench hand-solder EVT note for {desig}",
            )

    def test_191_turnkey_lcsc_sourcing_and_bom_sync(self) -> None:
        """#191: Verify LCSC C-numbers on all commodity 0603/0805 passives, GRM188R61A106ME69D ±20%,
        capacity-matched Pad U2 flash (W25Q16JVSSIQ / GD25Q16ESIGR), Tape & Reel USB2514B-AEZC-TR,
        and synced hardware/BOM.md (Pad USB-C coords, passive counts, Qty 5/10 EVT cost table)."""
        term_bom_path = TERMINAL_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-terminal-v3-kicad10-BOM.csv"
        pad_bom_path = PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-BOM.csv"
        sym_txt = SYM_PATH.read_text(encoding="utf-8")
        bom_md = (REPO_ROOT / "hardware" / "BOM.md").read_text(encoding="utf-8")

        # 1. Every commodity 0603/0805 passive in both BOM CSVs has a verified LCSC C-number
        for bom_path in (term_bom_path, pad_bom_path):
            with bom_path.open(encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            for row in rows:
                pkg = row.get("Package", "")
                if pkg in ("SMD_0603_METRIC_1608", "SMD_0805_METRIC_2012"):
                    self.assertIn(
                        "LCSC",
                        row.get("Supplier", ""),
                        f"{bom_path.name} {row['MPN']}: Supplier missing LCSC",
                    )
                    self.assertRegex(
                        row.get("Supplier PN", ""),
                        r"\bC\d+\b",
                        f"{bom_path.name} {row['MPN']}: Supplier PN missing LCSC C-number",
                    )

        # Verify specific newly-added LCSC C-numbers in Terminal & Pad BOMs
        with term_bom_path.open(encoding="utf-8", newline="") as fh:
            term_rows = {r["MPN"]: r for r in csv.DictReader(fh)}
        with pad_bom_path.open(encoding="utf-8", newline="") as fh:
            pad_rows = {r["MPN"]: r for r in csv.DictReader(fh)}

        for mpn, lcsc in (
            ("GRM188R71E104KA01D", "C77050"),
            ("GRM1885C1H270JA01D", "C85976"),
            ("GRM188R71E105KA12D", "C86020"),
            ("GRM188R61A475KE15D", "C71633"),
            ("RC0603FR-0727R4L", "C22926"),
            ("RC0603FR-07200KL", "C105574"),
            ("RC0603FR-0756KL", "C114630"),
            ("ABM8-24.000MHZ-B2-T", "C596897"),
            ("SPM4020T-3R3M-LR", "C494329"),
            ("USB2514B-AEZC-TR", "C16251"),
        ):
            self.assertIn(mpn, term_rows, f"Terminal BOM missing {mpn}")
            self.assertIn(lcsc, term_rows[mpn]["Supplier PN"], f"Terminal BOM {mpn} missing {lcsc}")

        for mpn, lcsc in (
            ("GRM188R71E104KA01D", "C77050"),
            ("GRM188R71E105KA12D", "C86020"),
            ("RC0603FR-0733KL", "C126359"),
            ("RC0603FR-0727R4L", "C22926"),
            ("W25Q16JVSSIQ TR", "C131025"),
        ):
            self.assertIn(mpn, pad_rows, f"Pad BOM missing {mpn}")
            self.assertIn(lcsc, pad_rows[mpn]["Supplier PN"], f"Pad BOM {mpn} missing {lcsc}")

        # 2. GRM188R61A106ME69D labeled ±20% (never ±10%); eliminated off Pad in #303
        self.assertIn("±20%", term_rows["GRM188R61A106ME69D"]["Description"])
        self.assertNotIn("±10%", term_rows["GRM188R61A106ME69D"]["Description"])
        self.assertNotIn("GRM188R61A106ME69D", pad_rows)
        self.assertNotIn("10 µF 10V X5R ±10% 0603", sym_txt)
        self.assertIn("10 µF 10V X5R ±20% 0603", sym_txt)

        # 3. Pad U2 standardized on W25Q16JVSSIQ TR (2 MB) with capacity-matched GD25Q16ESIGR (2 MB) 2nd source
        self.assertEqual(pad_rows["W25Q16JVSSIQ TR"]["Designator"], "U2")
        self.assertNotIn("GD25Q16ESIGR", pad_rows)
        self.assertNotIn("W25Q128JVSIQ", pad_rows["W25Q16JVSSIQ TR"]["Description"])
        self.assertIn("GD25Q16ESIGR", pad_rows["W25Q16JVSSIQ TR"]["Remarks"])
        self.assertIn("0603WAF2749T5E", pad_rows["RC0603FR-0727R4L"]["Remarks"])
        self.assertNotIn("0603WAF274JT5E", pad_rows["RC0603FR-0727R4L"]["Remarks"])

        # 3b. Pad CPL MPN column matches Pad BOM for C7 and U2
        pad_cpl_path = PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-CPL.csv"
        with pad_cpl_path.open(encoding="utf-8", newline="") as fh:
            pad_cpl_rows = {r["Designator"]: r for r in csv.DictReader(fh)}
        self.assertEqual(pad_cpl_rows["C7"]["MPN"], "GRM188R71E105KA12D")
        self.assertEqual(pad_cpl_rows["U2"]["MPN"], "W25Q16JVSSIQ TR")

        # 4. Terminal U2 uses active Tape & Reel USB2514B-AEZC-TR (never tray USB2514B-AEZC)
        self.assertEqual(term_rows["USB2514B-AEZC-TR"]["Designator"], "U2")
        self.assertNotIn("USB2514B-AEZC", term_rows)

        # 5. hardware/BOM.md synced (Pad USB-C coords, exact passive counts, Qty 5/10 EVT cost table)
        self.assertNotIn("-27.5 mm", bom_md)
        self.assertIn("X = -29.0 mm, Z = 10.63 mm", bom_md)
        self.assertIn("USB2514B-AEZC-TR", bom_md)
        self.assertIn("W25Q16JVSSIQ", bom_md)
        self.assertIn("`114` pcs total", bom_md)
        self.assertIn("`55` pcs total", bom_md)
        self.assertRegex(bom_md, r"(?i)Qty\s*5.*Qty\s*10.*EVT|EVT.*Prototype Cost")


if __name__ == "__main__":
    unittest.main()
