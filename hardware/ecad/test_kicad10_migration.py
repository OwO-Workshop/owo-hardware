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

import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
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

LBR_PATH = LIBRARIES_DIR / "OwO-Custom-Parts.lbr"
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
    """Verify pin-for-pin and footprint-for-footprint parity of OwO-Custom-Parts KiCad 10 library."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.lbr_root = ET.parse(LBR_PATH).getroot()
        cls.sym_text = SYM_PATH.read_text(encoding="utf-8")

    def test_01_symbol_library_covers_all_eagle_devicesets_and_pins(self) -> None:
        _assert_balanced_sexpr(self, SYM_PATH)
        self.assertIn("(kicad_symbol_lib", self.sym_text)
        self.assertIn("(version 20251024)", self.sym_text)

        sym_blocks = _extract_symbol_blocks(self.sym_text)
        kicad_syms = set(sym_blocks)
        eagle_dsets = {ds.attrib["name"] for ds in self.lbr_root.findall(".//devicesets/deviceset")}
        missing = sorted(eagle_dsets - kicad_syms)
        self.assertEqual(missing, [], f"Missing KiCad symbols for EAGLE devicesets: {missing}")
        self.assertIn("POWER_RAIL_FLAG", kicad_syms)

        # Verify 1:1 pin-name and pad-mapped pin-count parity for every EAGLE deviceset
        eagle_sym_pin_names = {
            s.attrib["name"]: {p.attrib["name"] for p in s.findall("pin")}
            for s in self.lbr_root.findall(".//symbols/symbol")
        }
        for ds in self.lbr_root.findall(".//devicesets/deviceset"):
            ds_name = ds.attrib["name"]
            gate = ds.find(".//gate")
            self.assertIsNotNone(gate, f"{ds_name} missing gate")
            expected_names = eagle_sym_pin_names[gate.attrib["symbol"]]
            self.assertIn(ds_name, sym_blocks, f"Symbol block not found for {ds_name}")
            blk = sym_blocks[ds_name]
            actual_names = set(re.findall(r'\(pin\s+\S+\s+\S+.*?\(name\s+"([^"]+)"', blk, re.S))
            self.assertEqual(
                actual_names,
                expected_names,
                f"Pin name set mismatch on {ds_name}",
            )
            # In KiCad, multi-pad EAGLE connects (e.g. ESP32 9x EPAD_1..EPAD_9) expand to stacked pins
            connects = ds.findall(".//device/connects/connect")
            expected_total = (
                sum(len(c.attrib["pad"].split()) for c in connects)
                if connects
                else len(expected_names)
            )
            actual_total = len(re.findall(r"\(pin\s+\S+\s+\S+", blk))
            self.assertEqual(
                actual_total,
                expected_total,
                f"Pad-mapped pin count mismatch on {ds_name}: KiCad={actual_total} vs EAGLE={expected_total}",
            )

    def test_02_footprint_library_covers_all_eagle_packages_and_3d_models(self) -> None:
        eagle_pkgs = {p.attrib["name"]: p for p in self.lbr_root.findall(".//packages/package")}
        mod_files = {p.stem: p for p in PRETTY_DIR.glob("*.kicad_mod")}
        self.assertEqual(
            sorted(mod_files),
            sorted(eagle_pkgs),
            "OwO-Custom-Parts.pretty footprints must match EAGLE packages 1:1",
        )

        model_refs = 0
        for name, mod_path in sorted(mod_files.items()):
            txt = _assert_balanced_sexpr(self, mod_path)
            self.assertNotIn('"UNDEFINED"', txt, f"{name} contains UNDEFINED layer")

            pkg = eagle_pkgs[name]
            expected_pads = len(pkg.findall("smd")) + len(pkg.findall("pad")) + len(pkg.findall("hole"))
            actual_pads = len(re.findall(r'\n\t\(pad "', txt))
            self.assertEqual(
                actual_pads,
                expected_pads,
                f"Pad/hole count mismatch on {name}: KiCad={actual_pads} vs EAGLE={expected_pads}",
            )

            m_model = re.search(r'\(model "([^"]+)"', txt)
            if m_model:
                model_refs += 1
                step_name = pathlib.Path(m_model.group(1)).name
                step_file = SHAPES_DIR / step_name
                self.assertTrue(step_file.is_file(), f"Missing 3D STEP model {step_file} referenced by {name}")
                self.assertGreater(step_file.stat().st_size, 1024, f"Empty STEP model {step_file}")

        self.assertEqual(model_refs, 23, "Expected 23 populated footprints to reference 3D STEP envelopes")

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
            (TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pcb", 154, 4),
            (PAD_DIR / "OwO-Pad-2x1.kicad_pcb", 88, 4),
            (PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_pcb", 4, 2),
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
                res = subprocess.run(
                    [
                        kicad_cli,
                        "pcb",
                        "drc",
                        "--refill-zones",
                        "--format",
                        "json",
                        "--severity-error",
                        "--exit-code-violations",
                        "-o",
                        str(out_json),
                        str(pcb_path),
                    ],
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(res.returncode, 0, f"Live DRC failed on {name}:\n{res.stdout}\n{res.stderr}")
                data = json.loads(out_json.read_text(encoding="utf-8"))
                self.assertEqual(len(data.get("violations", [])), 0, f"DRC errors on {name}")
                self.assertEqual(len(data.get("unconnected_items", [])), 0, f"Unconnected items on {name}")


if __name__ == "__main__":
    unittest.main()
