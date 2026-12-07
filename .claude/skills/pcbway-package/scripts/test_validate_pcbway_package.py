#!/usr/bin/env python3
"""Unit tests for validate_pcbway_package.py, including Black & Gold PCB finish enforcement (#41)."""

from __future__ import annotations

import csv
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import validate_pcbway_package


def _test_tmp_root() -> str | None:
    env_override = os.environ.get("OWO_TMP_DIR", "").strip() or os.environ.get("TMPDIR", "").strip()
    if env_override:
        Path(env_override).mkdir(parents=True, exist_ok=True)
        return env_override
    return None


# Verbatim template from .claude/skills/pcbway-package/references/pcb-pcba-schemas.md
FULL_TEMPLATE_FAB_NOTES = """OWO TERMINAL S1-AUDIO (V3) SINGLE MOTHERBOARD — FABRICATION & ASSEMBLY NOTES
Revision: v1.0 (Locked ADR-0011 / ADR-0012)

1. BOARD STACKUP & DIMENSIONS
   - Dimensions: 70.0 x 48.0 mm (OwO Pad: 72.0 x 34.5 mm)
   - Layers: 4-Layer FR-4 (TG150+)
   - Finished Thickness: 1.6 mm (+/-10%)
   - Stackup: L1 (Top Signal/USB) / L2 (Solid GND) / L3 (Power/Signal) / L4 (Bottom Signal/GND)
   - Copper Weight: 1 oz outer layers, 0.5 oz (or 1 oz) inner layers
   - RF Keepout: Maintain 9.5 x 23.0 mm 4-layer zero-copper keepout at -X ESP32-S3 antenna edge.

2. CONTROLLED IMPEDANCE
   - 90 Ohm (+/-10%) differential impedance on L1 USB 2.0 D+/D- pairs referenced to L2 GND.
   - PCBWay CAM is authorized to adjust USB diff trace width/gap slightly per production prepreg stackup to hit 90 Ohm +/-10%.

3. SURFACE FINISH, MASK & SILKSCREEN
   - Surface Finish: ENIG (2U" Gold), Lead-Free RoHS — DO NOT SUBSTITUTE HASL (0.3 mm pitch FPC & WSON/QFN coplanarity required).
   - Solder Mask: Matte Black (top & bottom).
   - Silkscreen: White (top & bottom).
   - Order Number: Remove PCBWay order number (or place on Bottom silkscreen outside -X ESP32-S3 antenna keepout).

4. SMT ASSEMBLY, THT & STENCIL
   - Stencil: 0.10 mm (4 mil) electropolished laser-cut stainless stencil for 0.3 mm pitch Hirose FH35C-45S-0.3SHW(50), 12-WSON, and TQFN-16/QFN parts.
   - Polarity: Follow Assembly-Top.pdf / Assembly-Bottom.pdf for Pin-1 markers, JST SM02B-GHS-TB orientation, and reverse-mount SK6812MINI-E cutouts.
   - THT Connectors: Seat 5-pin Mill-Max 829-22-005-20-001101 (Terminal) / 399-10-105-10-008000 (Pad) dead-flush to PCB top face (Z_pogo = 10.17 mm contact centerline / 11.44 mm insulator top).
   - DNP: Do not populate parts marked DNP in BOM (internal GND/EN/GPIO0 Recovery Pads).
   - Sourcing: Tier-1 silicon MPNs — NO substitutions without written engineering approval (lock MAX98357AETE+T, USB2514B-AEZC-TR/BI-AEZG-TR, TPS2553DBVR, W25Q16JVSSIQ/GD25Q16ESIGR 208-mil, 829-22-005-20-001101, 399-10-105-10-008000).

5. QUALITY & TESTING
   - Fabrication: IPC-A-600 Class 2, 100% electrical flying-probe test.
   - Assembly: IPC-A-610 Class 2, lead-free RoHS reflow.
"""


def _write_text_or_bytes(path: Path, content: str | bytes) -> None:
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8")


def _write_minimal_pcb_package(
    root: Path,
    fab_notes: str | bytes = FULL_TEMPLATE_FAB_NOTES,
    zip_fab_notes: str | bytes | None = None,
    bom_content: str | bytes | None = None,
    cpl_content: str | bytes | None = None,
) -> Path:
    pcb_dir = root / "01-pcb-pcba"
    pcb_dir.mkdir(parents=True, exist_ok=True)

    gerber_zip = pcb_dir / "owo-mobo-v1-gerbers.zip"
    with zipfile.ZipFile(gerber_zip, "w") as zf:
        for ext in (".GTL", ".GL2", ".GL3", ".GBL", ".GTS", ".GBS", ".GTO", ".GBO", ".GTP", ".GKO"):
            zf.writestr(f"owo-mobo{ext}", f"G04 {ext}*\nM02*\n")
        zf.writestr("owo-mobo-PTH.DRL", "M48\nMETRIC\nM30\n")
        zip_content = fab_notes if zip_fab_notes is None else zip_fab_notes
        zf.writestr("FAB-NOTES.txt", zip_content)

    _write_text_or_bytes(pcb_dir / "FAB-NOTES.txt", fab_notes)

    (pcb_dir / "owo-mobo-v1-Assembly-Top.pdf").write_bytes(b"%PDF-1.4\n%%EOF\n")
    default_bom = (
        "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
        "1,U1,1,Espressif,ESP32-S3-WROOM-1-N16R8,ESP32-S3 Module,SMD Module,SMT,DigiKey / LCSC,1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202,\n"
    )
    _write_text_or_bytes(pcb_dir / "owo-mobo-v1-BOM.csv", default_bom if bom_content is None else bom_content)

    default_cpl = (
        "Designator,Mid X,Mid Y,Layer,Rotation\n"
        "U1,15.0,20.0,Top,0\n"
    )
    _write_text_or_bytes(pcb_dir / "owo-mobo-v1-CPL.csv", default_cpl if cpl_content is None else cpl_content)
    return root


class TestFabNotesBlackAndGoldValidation(unittest.TestCase):
    def test_full_verbatim_template_passes(self) -> None:
        errors = validate_pcbway_package.validate_fab_notes_finish(FULL_TEMPLATE_FAB_NOTES, "FAB-NOTES.txt")
        self.assertEqual(errors, [])

    def test_valid_microinch_smart_quotes_and_compound_negations_pass(self) -> None:
        for notes in (
            "Surface Finish: ENIG 2 µin immersion gold (RoHS, no HASL)\n"
            "Solder Mask: Matte-Black LPI (top & bottom, no green)\n",
            "Surface Finish: ENIG (2U” Gold) — NEVER USE HASL OR GREEN SOLDER MASK\n"
            "Solder Mask: Matte Black (not standard green)\n",
            "Surface Finish: ENIG 2 µ\" Gold, HASL not allowed\n"
            "Solder Mask: Matte Black LPI\n"
            "LEDs: Red/Green/Blue SK6812MINI-E\n"
            "Compliance: RoHS / Green lead-free\n",
            "Surface Finish: ENIG 2uin gold — DO NOT SUBSTITUTE WITH HASL\n"
            "Solder Mask: matte black LPI\n",
        ):
            with self.subTest(notes=notes):
                errors = validate_pcbway_package.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
                self.assertEqual(errors, [])

    def test_missing_matte_black_fails(self) -> None:
        notes = (
            'Surface Finish: ENIG (2U" Gold), Lead-Free RoHS\n'
            "Solder Mask: Glossy Black (top & bottom)\n"
            "Silkscreen: White\n"
        )
        errors = validate_pcbway_package.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertEqual(
            errors,
            ["FAB-NOTES.txt: missing required 'Matte Black' LPI solder mask specification"],
        )

    def test_unscoped_matte_black_outside_mask_line_fails(self) -> None:
        notes = (
            'Surface Finish: ENIG (2U" Gold)\n'
            "Enclosure: Matte Black anodized aluminum\n"
            "Solder Mask: Blue (top & bottom)\n"
        )
        errors = validate_pcbway_package.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertEqual(
            errors,
            ["FAB-NOTES.txt: missing required 'Matte Black' LPI solder mask specification"],
        )

    def test_green_solder_mask_rejected(self) -> None:
        notes = (
            'Surface Finish: ENIG (2U" Gold), Lead-Free RoHS\n'
            "Solder Mask: Green (top & bottom)\n"
            "Silkscreen: White\n"
        )
        errors = validate_pcbway_package.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertEqual(
            errors,
            [
                "FAB-NOTES.txt: Green solder mask is disallowed; specify Matte Black LPI solder mask",
                "FAB-NOTES.txt: missing required 'Matte Black' LPI solder mask specification",
            ],
        )

    def test_missing_enig_fails(self) -> None:
        notes = (
            "Surface Finish: OSP Lead-Free\n"
            "Solder Mask: Matte Black (top & bottom)\n"
        )
        errors = validate_pcbway_package.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertEqual(
            errors,
            ["FAB-NOTES.txt: missing required 'ENIG 2U\"' (2 µin) immersion gold surface finish specification"],
        )

    def test_wrong_enig_thickness_and_uncoupled_2u_rejected(self) -> None:
        for notes in (
            'Surface Finish: ENIG (1U" Gold)\nSolder Mask: Matte Black\n',
            'Surface Finish: ENIG (0.2U" Gold)\nSolder Mask: Matte Black\n',
            "Surface Finish: ENIG (1.2 µin Gold)\nSolder Mask: Matte Black\n",
            'Surface Finish: ENIG (1U" Gold)\nPogo plating: 2 µin gold\nSolder Mask: Matte Black\n',
            'Surface Finish: ENIG (1U" Gold) — do not use 2U"\nSolder Mask: Matte Black\n',
        ):
            with self.subTest(notes=notes):
                errors = validate_pcbway_package.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
                self.assertEqual(
                    errors,
                    ["FAB-NOTES.txt: missing required 'ENIG 2U\"' (2 µin) immersion gold surface finish specification"],
                )

    def test_positive_hasl_request_rejected(self) -> None:
        notes = (
            "Surface Finish: Lead-Free HASL\n"
            "Solder Mask: Matte Black (top & bottom)\n"
        )
        errors = validate_pcbway_package.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertEqual(
            errors,
            [
                'FAB-NOTES.txt: HASL surface finish is disallowed; specify ENIG 2U" immersion gold',
                "FAB-NOTES.txt: missing required 'ENIG 2U\"' (2 µin) immersion gold surface finish specification",
            ],
        )

    def test_newline_does_not_bleed_negation_onto_hasl_line(self) -> None:
        notes = (
            'Surface Finish: ENIG (2U" Gold)\n'
            "Panelize: No\n"
            "HASL finish\n"
            "Solder Mask: Matte Black\n"
        )
        errors = validate_pcbway_package.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertEqual(
            errors,
            ['FAB-NOTES.txt: HASL surface finish is disallowed; specify ENIG 2U" immersion gold'],
        )

    def test_hasl_alongside_enig_still_rejected(self) -> None:
        notes = (
            'Surface Finish: Lead-Free HASL or ENIG (2U" Gold)\n'
            "Solder Mask: Matte Black (top & bottom)\n"
        )
        errors = validate_pcbway_package.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertEqual(
            errors,
            ['FAB-NOTES.txt: HASL surface finish is disallowed; specify ENIG 2U" immersion gold'],
        )

    def test_negated_matte_black_or_negated_enig_does_not_pass(self) -> None:
        notes = (
            'Surface Finish: Do not use HASL or ENIG 2U"\n'
            "Solder Mask: Do not apply Matte Black\n"
        )
        errors = validate_pcbway_package.validate_fab_notes_finish(notes, "FAB-NOTES.txt")
        self.assertEqual(
            errors,
            [
                "FAB-NOTES.txt: missing required 'Matte Black' LPI solder mask specification",
                "FAB-NOTES.txt: missing required 'ENIG 2U\"' (2 µin) immersion gold surface finish specification",
            ],
        )

    def test_end_to_end_cli_passes_valid_pcb_package(self) -> None:
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), fab_notes=FULL_TEMPLATE_FAB_NOTES)
            completed_process = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "validate_pcbway_package.py"), "--pcb-only", str(package_root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed_process.returncode, 0, completed_process.stderr)
            self.assertIn("GREEN:", completed_process.stdout)

    def test_end_to_end_cli_fails_green_hasl_package(self) -> None:
        bad_notes = "Surface Finish: HASL\nSolder Mask: Green\n"
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), fab_notes=bad_notes)
            completed_process = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "validate_pcbway_package.py"), "--pcb-only", str(package_root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(completed_process.returncode, 0)
            self.assertIn("HASL surface finish is disallowed", completed_process.stderr)
            self.assertIn("Green solder mask is disallowed", completed_process.stderr)

    def test_end_to_end_fails_when_bundled_zip_fab_notes_drifts_or_has_green_mask(self) -> None:
        bad_zip_notes = 'Surface Finish: ENIG (2U" Gold)\nSolder Mask: Green\n'
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
            package_root = _write_minimal_pcb_package(
                Path(tmp),
                fab_notes=FULL_TEMPLATE_FAB_NOTES,
                zip_fab_notes=bad_zip_notes,
            )
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertTrue(any("gerbers.zip:FAB-NOTES.txt" in err and "Green" in err for err in errors), errors)
            self.assertTrue(any("FAB-NOTES.txt mismatch" in err for err in errors), errors)

    def test_invalid_utf8_fab_notes_handled_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), fab_notes=b"\xff\xfe\x00bad")
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertTrue(any("failed to decode UTF-8" in err for err in errors), errors)


class TestCsvEncodingHardening(unittest.TestCase):
    def test_utf8_and_utf8_bom_cpl_with_degree_symbol_pass_with_zero_warnings(self) -> None:
        utf8_cpl = "Designator,Mid X,Mid Y,Layer,Rotation\nU1,15.0mm,20.0mm,Top,90°\n"
        for cpl_payload in (utf8_cpl.encode("utf-8"), b"\xef\xbb\xbf" + utf8_cpl.encode("utf-8")):
            with self.subTest(has_bom=cpl_payload.startswith(b"\xef\xbb\xbf")):
                with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
                    package_root = _write_minimal_pcb_package(Path(tmp), cpl_content=cpl_payload)
                    errors: list[str] = []
                    warnings: list[str] = []
                    validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
                    self.assertEqual(errors, [])
                    self.assertEqual(warnings, [])

    def test_latin1_windows1252_cpl_with_degree_symbol_validates_with_warning(self) -> None:
        cp1252_cpl = b"Designator,Mid X,Mid Y,Layer,Rotation\nU1,15.0mm,20.0mm,Top,90\xb0\n"
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), cpl_content=cp1252_cpl)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertEqual(errors, [])
            self.assertEqual(len(warnings), 1, warnings)
            self.assertIn("cp1252", warnings[0].lower())
            self.assertIn("owo-mobo-v1-CPL.csv", warnings[0])

            completed_process = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "validate_pcbway_package.py"), "--pcb-only", str(package_root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed_process.returncode, 0, completed_process.stderr)
            self.assertIn("WARN:", completed_process.stdout)
            self.assertIn("GREEN:", completed_process.stdout)

    def test_windows1252_cpl_still_catches_invalid_rotation_after_decoding(self) -> None:
        cp1252_bad_rotation_cpl = b"Designator,Mid X,Mid Y,Layer,Rotation\nU1,15.0mm,20.0mm,Top,bad\xb0\n"
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), cpl_content=cp1252_bad_rotation_cpl)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn("non-numeric rotation", errors[0])
            self.assertEqual(len(warnings), 1, warnings)
            self.assertIn("cp1252", warnings[0].lower())

    def test_windows1252_bom_csv_decodes_with_warning_and_validates(self) -> None:
        cp1252_bom = (
            b"Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
            b"1,U1,1,Espressif,ESP32-S3-WROOM-1-N16R8,Module 10\xb5F,SMD Module,SMT,DigiKey / LCSC,1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202,\n"
        )
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), bom_content=cp1252_bom)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertEqual(errors, [])
            self.assertEqual(len(warnings), 1, warnings)
            self.assertIn("cp1252", warnings[0].lower())
            self.assertIn("owo-mobo-v1-BOM.csv", warnings[0])

    def test_utf16_bom_cpl_reports_structured_error_without_crashing(self) -> None:
        for utf16_payload in (b"\xff\xfe", b"\xff\xfeD\x00e\x00s\x00", b"\xfe\xff\x00D"):
            with self.subTest(payload=utf16_payload):
                with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
                    package_root = _write_minimal_pcb_package(Path(tmp), cpl_content=utf16_payload)
                    errors: list[str] = []
                    warnings: list[str] = []
                    validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
                    self.assertEqual(len(errors), 1, errors)
                    self.assertIn("failed to parse CPL", errors[0])
                    self.assertIn("UTF-16/UTF-32 BOM", errors[0])
                    self.assertEqual(warnings, [])

    def test_binary_nul_garbage_cpl_reports_structured_error_without_crashing(self) -> None:
        binary_garbage = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), cpl_content=binary_garbage)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn("failed to parse CPL", errors[0])
            self.assertIn("NUL bytes", errors[0])
            self.assertEqual(warnings, [])

            completed_process = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "validate_pcbway_package.py"), "--pcb-only", str(package_root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(completed_process.returncode, 0)
            self.assertNotIn("Traceback", completed_process.stderr)
            self.assertIn("failed to parse CPL", completed_process.stderr)

    def test_invalid_cp1252_bytes_cpl_reports_structured_error_without_crashing(self) -> None:
        invalid_cp1252_cpl = b"Designator,Mid X,Mid Y,Layer,Rotation\nU1,15.0,20.0,Top,\x81\x8d\x8f\x90\x9d\n"
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), cpl_content=invalid_cp1252_cpl)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn("failed to parse CPL", errors[0])
            self.assertIn("cp1252", errors[0])
            self.assertEqual(warnings, [])

    def test_bom_parse_failure_reports_single_structured_error(self) -> None:
        invalid_bom = b"Line #,Designator\n1,\x81\x8d\x8f\x90\x9d\n"
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), bom_content=invalid_bom)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn("failed to parse BOM", errors[0])
            self.assertEqual(warnings, [])

    def test_header_only_cpl_reports_no_data_rows(self) -> None:
        header_only_cpl = "Designator,Mid X,Mid Y,Layer,Rotation\n\n"
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), cpl_content=header_only_cpl)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn("CPL has no data rows", errors[0])
            self.assertEqual(warnings, [])

    def test_csv_error_on_cp1252_cpl_leaves_warnings_clean(self) -> None:
        cp1252_cpl = b"Designator,Mid X,Mid Y,Layer,Rotation\nU1,15.0mm,20.0mm,Top,90\xb0\n"
        previous_limit = csv.field_size_limit()
        try:
            csv.field_size_limit(4)
            with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-validate-pcbway-") as tmp:
                package_root = _write_minimal_pcb_package(Path(tmp), cpl_content=cp1252_cpl)
                errors: list[str] = []
                warnings: list[str] = []
                validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
                self.assertEqual(len(errors), 2, errors)
                self.assertTrue(any("failed to parse BOM" in err for err in errors), errors)
                self.assertTrue(any("failed to parse CPL" in err for err in errors), errors)
                self.assertEqual(warnings, [])
        finally:
            csv.field_size_limit(previous_limit)


class TestStrictCplParity(unittest.TestCase):
    """Verify exact 1:1 cpl_designators == bom_smt_hybrid_designators parity (#85)."""

    def test_exact_smt_and_hybrid_parity_with_excluded_bom_types_passes(self) -> None:
        bom = (
            "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
            "1,U1,1,Espressif,ESP32-S3-WROOM-1-N16R8,MCU Module,SMD Module,SMT,DigiKey / LCSC,1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202,\n"
            "2,J1,1,GCT,USB4105-GF-A,USB-C Receptacle,USB-C-16P,Hybrid,DigiKey / Mouser,2073-USB4105-GF-ACT-ND / 640-USB4105-GF-A,Paste-in-hole\n"
            "3,J3,1,Mill-Max,829-22-005-20-001101,5-Pin Pogo Header,Pogo-5P,THT,Mouser,575-8292200520001101,\n"
            "4,J4,0,Mill-Max,399-10-105-10-008000,5-Pin Pogo Target,Pogo-5P,DNP,Mouser,575-3991010510008000,DNP — bench hand-solder for EVT\n"
        )
        cpl = (
            "Designator,Mid X,Mid Y,Layer,Rotation\n"
            "U1,15.0,20.0,Top,0\n"
            "J1,21.0,48.0,Top,180\n"
        )
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-strict-cpl-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), bom_content=bom, cpl_content=cpl)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertEqual(errors, [])
            self.assertEqual(warnings, [])

    def test_dnp_designator_in_cpl_rejected_red(self) -> None:
        bom = (
            "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
            "1,U1,1,Espressif,ESP32-S3-WROOM-1-N16R8,MCU Module,SMD Module,SMT,DigiKey / LCSC,1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202,\n"
            "2,J3,0,Mill-Max,829-22-005-20-001101,5-Pin Pogo Header,Pogo-5P,DNP,Mouser,575-8292200520001101,DNP — bench hand-solder for EVT\n"
        )
        cpl = (
            "Designator,Mid X,Mid Y,Layer,Rotation\n"
            "U1,15.0,20.0,Top,0\n"
            "J3,35.0,5.0,Top,0\n"
        )
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-strict-cpl-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), bom_content=bom, cpl_content=cpl)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertTrue(
                any("BOM/CPL mismatch" in err and "J3" in err for err in errors),
                errors,
            )

    def test_tht_designator_in_cpl_rejected_red(self) -> None:
        bom = (
            "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
            "1,U1,1,Espressif,ESP32-S3-WROOM-1-N16R8,MCU Module,SMD Module,SMT,DigiKey / LCSC,1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202,\n"
            "2,J2,1,Mill-Max,399-10-105-10-008000,5-Pin Pogo Target,Pogo-5P,THT,DigiKey / Mouser,ED8364-05-ND / 575-3991010510008000,\n"
        )
        cpl = (
            "Designator,Mid X,Mid Y,Layer,Rotation\n"
            "U1,15.0,20.0,Top,0\n"
            "J2,36.0,30.8,Top,0\n"
        )
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-strict-cpl-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), bom_content=bom, cpl_content=cpl)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertTrue(
                any("BOM/CPL mismatch" in err and "J2" in err for err in errors),
                errors,
            )

    def test_mechanical_and_fiducial_designators_in_cpl_rejected_red(self) -> None:
        bom = (
            "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
            "1,U1,1,Espressif,ESP32-S3-WROOM-1-N16R8,MCU Module,SMD Module,SMT,DigiKey / LCSC,1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202,\n"
            "2,H1,1,PCB Feature,NPTH_M25,Mounting Hole,NPTH-2P7,Mechanical,PCBWay,DNP,\n"
            "3,FID1,1,PCB Feature,FID_1MM,Optical Fiducial,FID-1MM,Fiducial,PCBWay,DNP,\n"
        )
        cpl = (
            "Designator,Mid X,Mid Y,Layer,Rotation\n"
            "U1,15.0,20.0,Top,0\n"
            "H1,4.0,4.0,Top,0\n"
            "FID1,6.0,6.0,Top,0\n"
        )
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-strict-cpl-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), bom_content=bom, cpl_content=cpl)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertTrue(
                any("BOM/CPL mismatch" in err and "H1" in err and "FID1" in err for err in errors),
                errors,
            )

    def test_missing_hybrid_designator_in_cpl_rejected_red(self) -> None:
        bom = (
            "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
            "1,U1,1,Espressif,ESP32-S3-WROOM-1-N16R8,MCU Module,SMD Module,SMT,DigiKey / LCSC,1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202,\n"
            "2,J1,1,GCT,USB4105-GF-A,USB-C Receptacle,USB-C-16P,Hybrid,DigiKey / Mouser,2073-USB4105-GF-ACT-ND / 640-USB4105-GF-A,\n"
        )
        cpl = (
            "Designator,Mid X,Mid Y,Layer,Rotation\n"
            "U1,15.0,20.0,Top,0\n"
        )
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-strict-cpl-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), bom_content=bom, cpl_content=cpl)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertTrue(
                any("BOM/CPL mismatch" in err and "J1" in err for err in errors),
                errors,
            )


class TestBomSupplierAndSchemaHardening(unittest.TestCase):
    """Verify canonical BOM headers, Supplier/Supplier PN checks, and duplicate token rejection (#125)."""

    def test_non_canonical_pad_bom_header_rejected_red(self) -> None:
        legacy_pad_bom = (
            "Item,Designators,Qty,Manufacturer,MPN,Description,Package,Type,Deviceset,Supplier_PN\n"
            "1,U1,1,Raspberry Pi,SC0914(7),RP2040 MCU,QFN56,SMT,RP2040,2648-SC0914(7)CT-ND / C2040\n"
        )
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-bom-schema-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), bom_content=legacy_pad_bom)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertTrue(
                any("non-canonical BOM header" in err or "missing required BOM columns" in err for err in errors),
                errors,
            )

    def test_empty_supplier_or_supplier_pn_on_populated_row_rejected_red(self) -> None:
        for label, supplier, supplier_pn, expected_col in (
            ("empty supplier", "", "1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202", "supplier"),
            ("empty supplier pn", "DigiKey / LCSC", "", "supplier pn"),
            ("dnp token on populated row", "DigiKey", "DNP", "supplier pn"),
        ):
            with self.subTest(case=label):
                bom = (
                    "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
                    f"1,U1,1,Espressif,ESP32-S3-WROOM-1-N16R8,MCU Module,SMD Module,SMT,{supplier},{supplier_pn},\n"
                )
                with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-bom-supplier-") as tmp:
                    package_root = _write_minimal_pcb_package(Path(tmp), bom_content=bom)
                    errors: list[str] = []
                    warnings: list[str] = []
                    validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
                    self.assertTrue(
                        any(expected_col in err.lower() for err in errors),
                        f"Expected error mentioning '{expected_col}', got: {errors}",
                    )

    def test_malformed_supplier_pn_tokens_rejected_red(self) -> None:
        for bad_pn in ("C98220 / ", " / 311-10.0KHRCT-ND", "TBD", "N/A", "NONE", "C12"):
            with self.subTest(bad_pn=bad_pn):
                bom = (
                    "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
                    f"1,U1,1,Espressif,ESP32-S3-WROOM-1-N16R8,MCU Module,SMD Module,SMT,DigiKey / LCSC,{bad_pn},\n"
                )
                with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-bom-malformed-") as tmp:
                    package_root = _write_minimal_pcb_package(Path(tmp), bom_content=bom)
                    errors: list[str] = []
                    warnings: list[str] = []
                    validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
                    self.assertTrue(
                        any("malformed" in err.lower() or "supplier pn" in err.lower() for err in errors),
                        f"Expected malformed Supplier PN error for '{bad_pn}', got: {errors}",
                    )

    def test_duplicate_supplier_pn_within_bom_rejected_red_c22980_regression(self) -> None:
        bom = (
            "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
            "1,R4,1,Yageo,RC0603FR-0733KL,33.0 kOhm 1% 0603,SMD_0603,SMT,DigiKey / LCSC,311-33.0KHRCT-ND / C22980,\n"
            "2,R3,1,Yageo,RC0603FR-07300KL,300 kOhm 1% 0603,SMD_0603,SMT,DigiKey / LCSC,311-300KHRCT-ND / C22980,\n"
        )
        cpl = (
            "Designator,Mid X,Mid Y,Layer,Rotation\n"
            "R4,10.0,10.0,Top,0\n"
            "R3,12.0,10.0,Top,0\n"
        )
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-bom-dup-") as tmp:
            package_root = _write_minimal_pcb_package(Path(tmp), bom_content=bom, cpl_content=cpl)
            errors: list[str] = []
            warnings: list[str] = []
            validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
            self.assertTrue(
                any("C22980" in err and "RC0603FR-0733KL" in err and "RC0603FR-07300KL" in err for err in errors),
                errors,
            )

    def test_duplicate_supplier_pn_across_multi_board_cli_rejected_red_c22980(self) -> None:
        term_bom = (
            "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
            "1,R4,1,Yageo,RC0603FR-0733KL,33.0 kOhm 1% 0603,SMD_0603,SMT,DigiKey / LCSC,311-33.0KHRCT-ND / C22980,\n"
        )
        pad_bom = (
            "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
            "1,R3,1,Yageo,RC0603FR-07300KL,300 kOhm 1% 0603,SMD_0603,SMT,DigiKey / LCSC,311-300KHRCT-ND / C22980,\n"
        )
        term_cpl = "Designator,Mid X,Mid Y,Layer,Rotation\nR4,10.0,10.0,Top,0\n"
        pad_cpl = "Designator,Mid X,Mid Y,Layer,Rotation\nR3,12.0,10.0,Top,0\n"
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-bom-multiboard-") as tmp:
            term_root = _write_minimal_pcb_package(Path(tmp) / "terminal", bom_content=term_bom, cpl_content=term_cpl)
            pad_root = _write_minimal_pcb_package(Path(tmp) / "pad", bom_content=pad_bom, cpl_content=pad_cpl)
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "validate_pcbway_package.py"), "--pcb-only", str(term_root), str(pad_root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("C22980", proc.stderr)
            self.assertIn("RC0603FR-0733KL", proc.stderr)
            self.assertIn("RC0603FR-07300KL", proc.stderr)

    def test_shared_supplier_pn_for_same_mpn_across_boards_passes_green(self) -> None:
        shared_bom = (
            "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
            "1,R5,1,Yageo,RC0603FR-0710KL,10.0 kOhm 1% 0603,SMD_0603,SMT,DigiKey / LCSC,311-10.0KHRCT-ND / C98220,\n"
        )
        cpl = "Designator,Mid X,Mid Y,Layer,Rotation\nR5,10.0,10.0,Top,0\n"
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-bom-shared-") as tmp:
            term_root = _write_minimal_pcb_package(Path(tmp) / "terminal", bom_content=shared_bom, cpl_content=cpl)
            pad_root = _write_minimal_pcb_package(Path(tmp) / "pad", bom_content=shared_bom, cpl_content=cpl)
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "validate_pcbway_package.py"), "--pcb-only", str(term_root), str(pad_root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("GREEN:", proc.stdout)


class TestDnpHygieneAndSingleSourceOfTruth(unittest.TestCase):
    """Verify PCB-feature BOM row rejection, DNP Qty=0/Type=DNP rules, and root CSV drift rejection (#189)."""

    def test_pcb_feature_rows_rejected_in_bom(self) -> None:
        cases = (
            ("TP smt qty>0", "2,TP1,1,PCB Feature,DNP_PAD,Recovery Pad,PAD-1P6,SMT,PCBWay,DNP,DNP\n"),
            ("TP dnp qty=0", "2,TP1,0,PCB Feature,DNP_PAD,Recovery Pad,PAD-1P6,DNP,PCBWay,DNP,DNP\n"),
            ("H mechanical", "2,H1,1,PCB Feature,NPTH_M25,Mounting Hole,NPTH-2P7,Mechanical,PCBWay,DNP,DNP\n"),
            ("FID fiducial", "2,FID1,1,PCB Feature,FID_1MM,Optical Fiducial,FID-1MM,Fiducial,PCBWay,DNP,DNP\n"),
            ("TP designator non-pcb-feature mfr", "2,TP3,1,Generic,TP_1P6,Test Pad,PAD-1P6,SMT,DigiKey,1234-ND,\n"),
        )
        for label, bad_row in cases:
            with self.subTest(case=label):
                bom = (
                    "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
                    "1,U1,1,Espressif,ESP32-S3-WROOM-1-N16R8,MCU Module,SMD Module,SMT,DigiKey / LCSC,1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202,\n"
                    + bad_row
                )
                with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-dnp-feature-") as tmp:
                    package_root = _write_minimal_pcb_package(Path(tmp), bom_content=bom)
                    errors: list[str] = []
                    warnings: list[str] = []
                    validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
                    self.assertTrue(
                        any("pcb feature" in err.lower() or "non-component" in err.lower() for err in errors),
                        f"{label}: expected PCB feature rejection, got {errors}",
                    )

    def test_dnp_component_requires_qty_zero_and_type_dnp(self) -> None:
        bad_cases = (
            ("DNP remark with Qty=1 Type=THT", "2,J3,1,Mill-Max,829-22-005-20-001101,Pogo Header,Pogo-5P,THT,Mouser,575-8292200520001101,DNP — bench hand-solder\n"),
            ("Type=DNP with Qty=1", "2,J3,1,Mill-Max,829-22-005-20-001101,Pogo Header,Pogo-5P,DNP,Mouser,575-8292200520001101,DNP — bench hand-solder\n"),
            ("DNP remark with Qty=0 Type=THT", "2,J3,0,Mill-Max,829-22-005-20-001101,Pogo Header,Pogo-5P,THT,Mouser,575-8292200520001101,DNP — bench hand-solder\n"),
        )
        for label, bad_row in bad_cases:
            with self.subTest(case=label):
                bom = (
                    "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
                    "1,U1,1,Espressif,ESP32-S3-WROOM-1-N16R8,MCU Module,SMD Module,SMT,DigiKey / LCSC,1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202,\n"
                    + bad_row
                )
                with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-dnp-qty-") as tmp:
                    package_root = _write_minimal_pcb_package(Path(tmp), bom_content=bom)
                    errors: list[str] = []
                    warnings: list[str] = []
                    validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
                    self.assertTrue(
                        any("dnp" in err.lower() for err in errors),
                        f"{label}: expected DNP Qty=0/Type=DNP error, got {errors}",
                    )

    def test_stale_root_bom_or_cpl_csv_alongside_pcbway_kicad10_rejected_red(self) -> None:
        for stale_name in ("OwO-Pad-2x1-BOM.csv", "OwO-Pad-2x1-BOM.xlsx", "OwO-Pad-2x1-CPL.csv", "OwO-Terminal-S1-Audio-V3-bom.csv"):
            with self.subTest(stale_name=stale_name):
                with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-stale-root-") as tmp:
                    board_dir = Path(tmp) / "owo-board"
                    package_root = _write_minimal_pcb_package(board_dir / "pcbway-kicad10")
                    (board_dir / stale_name).write_text("stale,csv\n1,2\n", encoding="utf-8")
                    proc = subprocess.run(
                        [sys.executable, str(SCRIPT_DIR / "validate_pcbway_package.py"), "--pcb-only", "."],
                        cwd=package_root,
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertNotEqual(proc.returncode, 0, f"{stale_name} should fail validation")
                    self.assertIn(stale_name, proc.stderr)

    def test_non_integer_or_non_finite_qty_rejected_red(self) -> None:
        for bad_qty in ("0.5", "1.5", "inf", "nan"):
            with self.subTest(bad_qty=bad_qty):
                bom = (
                    "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
                    f"1,U1,{bad_qty},Espressif,ESP32-S3-WROOM-1-N16R8,MCU Module,SMD Module,SMT,DigiKey / LCSC,1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202,\n"
                )
                with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-bad-qty-") as tmp:
                    package_root = _write_minimal_pcb_package(Path(tmp), bom_content=bom)
                    errors: list[str] = []
                    warnings: list[str] = []
                    validate_pcbway_package.check_pcb_pcba(package_root / "01-pcb-pcba", errors, warnings)
                    self.assertTrue(
                        any("non-numeric qty" in err.lower() for err in errors),
                        f"{bad_qty}: expected non-numeric Qty error, got {errors}",
                    )

    def test_usb4105_centroid_and_sot23_ipc7351b_rotation_checks_issue_190(self) -> None:
        minimal_pcb = (
            '(kicad_pcb (version 20260206)\n'
            '\t(footprint "OwO-Custom-Parts:GCT_USB4105_GF_A_USBC_16PIN"\n'
            '\t\t(layer "F.Cu")\n'
            '\t\t(at 21 -45.4 180)\n'
            '\t\t(property "Reference" "J1" (at 0 0 0) (layer "F.SilkS"))\n'
            '\t)\n'
            '\t(footprint "OwO-Custom-Parts:SOT23_3_0P95MM_PITCH"\n'
            '\t\t(layer "F.Cu")\n'
            '\t\t(at 14.2 -35.8 90)\n'
            '\t\t(property "Reference" "Q1" (at 0 0 0) (layer "F.SilkS"))\n'
            '\t\t(pad "1" smd roundrect (at -0.975 -0.95) (size 0.95 0.56) (layers "F.Cu"))\n'
            '\t\t(pad "2" smd roundrect (at -0.975 0.95) (size 0.95 0.56) (layers "F.Cu"))\n'
            '\t\t(pad "3" smd roundrect (at 0.975 0) (size 0.95 0.56) (layers "F.Cu"))\n'
            '\t)\n'
            ')\n'
        )
        bom = (
            "Line #,Designator,Qty,Manufacturer,MPN,Description,Package,Type,Supplier,Supplier PN,Remarks\n"
            "1,J1,1,GCT,USB4105-GF-A,USB-C Receptacle,GCT_USB4105_GF_A_USBC_16PIN,Hybrid,DigiKey,2073-USB4105-GF-ACT-ND,\n"
            "2,Q1,1,onsemi,MMBT3904LT1G,NPN Transistor,SOT23_3_0P95MM_PITCH,SMT,DigiKey,MMBT3904LT1GOSCT-ND,\n"
        )
        bad_cpl = (
            "Designator,Mid X,Mid Y,Layer,Rotation,Notes\n"
            "J1,21.000mm,45.400mm,Top,180.0,\n"
            "Q1,14.200mm,35.800mm,Top,0.0,\n"
        )
        good_cpl = (
            "Designator,Mid X,Mid Y,Layer,Rotation,Notes\n"
            "J1,21.000mm,44.325mm,Top,180.0,body centroid offset -1.075 mm\n"
            "Q1,14.200mm,35.800mm,Top,90.0,IPC-7351B 90 deg\n"
        )
        with tempfile.TemporaryDirectory(dir=_test_tmp_root(), prefix="test-cpl-geom-") as tmp:
            board_dir = Path(tmp) / "owo-board"
            board_dir.mkdir(parents=True)
            (board_dir / "Board.kicad_pcb").write_text(minimal_pcb, encoding="utf-8")

            pkg_bad = _write_minimal_pcb_package(board_dir / "pcbway-kicad10", bom_content=bom, cpl_content=bad_cpl)
            errors_bad: list[str] = []
            warnings_bad: list[str] = []
            validate_pcbway_package.check_pcb_pcba(pkg_bad / "01-pcb-pcba", errors_bad, warnings_bad)
            self.assertTrue(any("J1" in e and "centroid" in e.lower() for e in errors_bad), errors_bad)
            self.assertTrue(any("Q1" in e and "rotation" in e.lower() for e in errors_bad), errors_bad)

            pkg_good = _write_minimal_pcb_package(board_dir / "pcbway-kicad10", bom_content=bom, cpl_content=good_cpl)
            errors_good: list[str] = []
            warnings_good: list[str] = []
            validate_pcbway_package.check_pcb_pcba(pkg_good / "01-pcb-pcba", errors_good, warnings_good)
            self.assertEqual(errors_good, [], errors_good)


class TestTmpRootHelper(unittest.TestCase):
    def test_tmp_root_env_precedence_whitespace_and_mkdir(self) -> None:
        base_dir = _test_tmp_root()
        with tempfile.TemporaryDirectory(dir=base_dir, prefix="test-tmp-root-") as tmp:
            nested_owo = Path(tmp) / "nested-owo-tmp"
            nested_tmpdir = Path(tmp) / "nested-tmpdir"

            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("OWO_TMP_DIR", None)
                os.environ.pop("TMPDIR", None)
                self.assertIsNone(_test_tmp_root())

                os.environ["OWO_TMP_DIR"] = ""
                os.environ["TMPDIR"] = "   "
                self.assertIsNone(_test_tmp_root())

                os.environ["OWO_TMP_DIR"] = "  "
                os.environ["TMPDIR"] = f"  {nested_tmpdir}  "
                self.assertEqual(_test_tmp_root(), str(nested_tmpdir))
                self.assertTrue(nested_tmpdir.is_dir())

                os.environ["OWO_TMP_DIR"] = f" {nested_owo} "
                self.assertEqual(_test_tmp_root(), str(nested_owo))
                self.assertTrue(nested_owo.is_dir())


if __name__ == "__main__":
    unittest.main()
