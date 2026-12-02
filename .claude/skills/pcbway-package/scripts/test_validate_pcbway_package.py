#!/usr/bin/env python3
"""Unit tests for validate_pcbway_package.py, including Black & Gold PCB finish enforcement (#41)."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import validate_pcbway_package as vpp


def _test_tmp_root() -> str | None:
    env_dir = os.environ.get("OWO_TMP_DIR") or os.environ.get("TMPDIR")
    if env_dir:
        path = Path(env_dir) / "owo-terminal" / "test-validate-pcbway"
        path.mkdir(parents=True, exist_ok=True)
        return str(path)
    tabletop = Path("/Volumes/Tabletop/.tmp")
    if tabletop.is_dir():
        path = tabletop / "owo-terminal" / "test-validate-pcbway"
        path.mkdir(parents=True, exist_ok=True)
        return str(path)
    return None


VALID_FAB_NOTES = """OWO TERMINAL S1-AUDIO (V3) SINGLE MOTHERBOARD — FABRICATION & ASSEMBLY NOTES
Revision: v1.0 (Locked ADR-0011)

1. BOARD STACKUP & DIMENSIONS
   - Dimensions: 70.0 x 48.0 mm (OwO Pad: 72.0 x 34.5 mm)
   - Layers: 4-Layer FR-4 (TG150+)
   - Finished Thickness: 1.6 mm (+/-10%)

3. SURFACE FINISH, MASK & SILKSCREEN
   - Surface Finish: ENIG (2U" Gold), Lead-Free RoHS — DO NOT SUBSTITUTE HASL (0.3 mm pitch FPC & WSON/QFN coplanarity required).
   - Solder Mask: Matte Black (top & bottom).
   - Silkscreen: White (top & bottom).
"""


def _write_minimal_pcb_package(
    root: Path,
    fab_notes: str = VALID_FAB_NOTES,
    zip_fab_notes: str | None = None,
) -> Path:
    pcb_dir = root / "01-pcb-pcba"
    pcb_dir.mkdir(parents=True, exist_ok=True)

    gerber_zip = pcb_dir / "owo-mobo-v1-gerbers.zip"
    with zipfile.ZipFile(gerber_zip, "w") as zf:
        for ext in (".GTL", ".GL2", ".GL3", ".GBL", ".GTS", ".GBS", ".GTO", ".GBO", ".GTP", ".GKO"):
            zf.writestr(f"owo-mobo{ext}", f"G04 {ext}*\nM02*\n")
        zf.writestr("owo-mobo-PTH.DRL", "M48\nMETRIC\nM30\n")
        zf.writestr("FAB-NOTES.txt", fab_notes if zip_fab_notes is None else zip_fab_notes)

    (pcb_dir / "FAB-NOTES.txt").write_text(fab_notes, encoding="utf-8")
    (pcb_dir / "owo-mobo-v1-Assembly-Top.pdf").write_bytes(b"%PDF-1.4\n%%EOF\n")
    (pcb_dir / "owo-mobo-v1-BOM.csv").write_text(
        "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Remarks\n"
        "1,U1,1,Espressif,ESP32-S3-WROOM-1-N16R8,ESP32-S3 Module,SMD Module,SMT,\n",
        encoding="utf-8",
    )
    (pcb_dir / "owo-mobo-v1-CPL.csv").write_text(
        "Designator,Mid X,Mid Y,Layer,Rotation\n"
        "U1,15.0,20.0,Top,0\n",
        encoding="utf-8",
    )
    return root


class TestFabNotesBlackAndGoldValidation(unittest.TestCase):
    def test_valid_template_with_do_not_substitute_hasl_passes(self) -> None:
        errors = vpp.validate_fab_notes_finish(VALID_FAB_NOTES, "FAB-NOTES.txt")
        self.assertEqual(errors, [])

    def test_valid_microinch_and_hyphenated_matte_black_passes(self) -> None:
        notes = (
            "Surface Finish: ENIG 2 µin immersion gold (RoHS, no HASL)\n"
            "Solder Mask: Matte-Black LPI (top & bottom, no green)\n"
            "Silkscreen: White\n"
        )
        errors = vpp.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertEqual(errors, [])

    def test_valid_uin_spelling_passes(self) -> None:
        notes = (
            "Surface Finish: ENIG 2uin gold\n"
            "Solder Mask: matte black LPI\n"
        )
        errors = vpp.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertEqual(errors, [])

    def test_missing_matte_black_fails(self) -> None:
        notes = (
            'Surface Finish: ENIG (2U" Gold), Lead-Free RoHS\n'
            "Solder Mask: Glossy Black (top & bottom)\n"
            "Silkscreen: White\n"
        )
        errors = vpp.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertTrue(any("matte black" in err.lower() for err in errors), errors)

    def test_green_solder_mask_rejected(self) -> None:
        notes = (
            'Surface Finish: ENIG (2U" Gold), Lead-Free RoHS\n'
            "Solder Mask: Green (top & bottom)\n"
            "Silkscreen: White\n"
        )
        errors = vpp.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertTrue(any("green" in err.lower() for err in errors), errors)
        self.assertTrue(any("matte black" in err.lower() for err in errors), errors)

    def test_missing_enig_fails(self) -> None:
        notes = (
            "Surface Finish: OSP Lead-Free\n"
            "Solder Mask: Matte Black (top & bottom)\n"
        )
        errors = vpp.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertTrue(any("enig" in err.lower() for err in errors), errors)

    def test_enig_1u_instead_of_2u_fails(self) -> None:
        notes = (
            'Surface Finish: ENIG (1U" Gold), Lead-Free RoHS\n'
            "Solder Mask: Matte Black (top & bottom)\n"
        )
        errors = vpp.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertTrue(any('2u"' in err.lower() or "enig" in err.lower() for err in errors), errors)

    def test_positive_hasl_request_rejected(self) -> None:
        notes = (
            "Surface Finish: Lead-Free HASL\n"
            "Solder Mask: Matte Black (top & bottom)\n"
        )
        errors = vpp.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertTrue(any("hasl" in err.lower() for err in errors), errors)
        self.assertTrue(any("enig" in err.lower() for err in errors), errors)

    def test_hasl_alongside_enig_still_rejected(self) -> None:
        notes = (
            'Surface Finish: Lead-Free HASL or ENIG (2U" Gold)\n'
            "Solder Mask: Matte Black (top & bottom)\n"
        )
        errors = vpp.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertTrue(any("hasl" in err.lower() for err in errors), errors)

    def test_negated_matte_black_does_not_pass(self) -> None:
        notes = (
            'Surface Finish: ENIG (2U" Gold)\n'
            "Solder Mask: Do not use Matte Black\n"
        )
        errors = vpp.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertTrue(any("matte black" in err.lower() for err in errors), errors)

    def test_end_to_end_cli_passes_valid_pcb_package(self) -> None:
        with tempfile.TemporaryDirectory(dir=_test_tmp_root()) as tmp:
            pkg = _write_minimal_pcb_package(Path(tmp), fab_notes=VALID_FAB_NOTES)
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "validate_pcbway_package.py"), "--pcb-only", str(pkg)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("GREEN:", proc.stdout)

    def test_end_to_end_cli_fails_green_hasl_package(self) -> None:
        bad_notes = "Surface Finish: HASL\nSolder Mask: Green\n"
        with tempfile.TemporaryDirectory(dir=_test_tmp_root()) as tmp:
            pkg = _write_minimal_pcb_package(Path(tmp), fab_notes=bad_notes)
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "validate_pcbway_package.py"), "--pcb-only", str(pkg)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("HASL", proc.stderr)
            self.assertIn("Green", proc.stderr)

    def test_end_to_end_fails_when_bundled_zip_fab_notes_has_green_mask(self) -> None:
        bad_zip_notes = 'Surface Finish: ENIG (2U" Gold)\nSolder Mask: Green\n'
        with tempfile.TemporaryDirectory(dir=_test_tmp_root()) as tmp:
            pkg = _write_minimal_pcb_package(
                Path(tmp),
                fab_notes=VALID_FAB_NOTES,
                zip_fab_notes=bad_zip_notes,
            )
            errors: list[str] = []
            warnings: list[str] = []
            vpp.check_pcb_pcba(pkg / "01-pcb-pcba", errors, warnings)
            self.assertTrue(any("gerbers.zip" in err and "green" in err.lower() for err in errors), errors)


if __name__ == "__main__":
    unittest.main()
