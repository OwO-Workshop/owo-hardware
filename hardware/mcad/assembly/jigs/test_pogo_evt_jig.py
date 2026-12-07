"""TDD B-Rep geometry, SMD clearance, and datum-lock tests for OWO-JIG-POGO-EVT (#175)."""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import unittest

JIGS_DIR = pathlib.Path(__file__).resolve().parent
if str(JIGS_DIR) not in sys.path:
    sys.path.insert(0, str(JIGS_DIR))

STEP_PATH = JIGS_DIR / "OWO-JIG-POGO-EVT.step"
STL_PATH = JIGS_DIR / "OWO-JIG-POGO-EVT.stl"
SIGNOFF_PATH = JIGS_DIR / "jig-signoff.json"


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestPogoEvtAlignmentJig(unittest.TestCase):
    """Verify 3D-printable dual-station EVT hand-solder alignment jig for Pad J2 (399) & Terminal J3 (829)."""

    def test_01_exported_step_stl_and_signoff_sha256(self) -> None:
        self.assertTrue(STEP_PATH.is_file(), f"Missing {STEP_PATH}")
        self.assertTrue(STL_PATH.is_file(), f"Missing {STL_PATH}")
        self.assertTrue(SIGNOFF_PATH.is_file(), f"Missing {SIGNOFF_PATH}")

        step_head = STEP_PATH.read_text(encoding="utf-8", errors="ignore")[:1024]
        self.assertTrue(step_head.startswith("ISO-10303-21;"), "Invalid STEP header")
        self.assertGreater(STEP_PATH.stat().st_size, 10_000)
        self.assertGreater(STL_PATH.stat().st_size, 10_000)

        signoff = json.loads(SIGNOFF_PATH.read_text(encoding="utf-8"))
        self.assertTrue(signoff["all_passed"])
        self.assertEqual(signoff["part_number"], "OWO-JIG-POGO-EVT")
        self.assertEqual(signoff["solid_count"], 1)
        self.assertEqual(signoff["exported_sha256"][STEP_PATH.name], _sha256(STEP_PATH))
        self.assertEqual(signoff["exported_sha256"][STL_PATH.name], _sha256(STL_PATH))

        for station in ("pad_j2_399", "terminal_j3_829"):
            st = signoff["stations"][station]
            self.assertTrue(st["passed"], f"Station {station} failed: {st}")
            self.assertAlmostEqual(st["total_clash_mm3"], 0.0, places=4)
            self.assertEqual(st["clashing_solid_count"], 0)
            self.assertLess(st["max_pitch_tilt_deg"], 0.50)

    def test_02_live_build123d_brep_zero_smd_clash_and_datum_locks(self) -> None:
        try:
            import build123d  # noqa: F401
        except ImportError:
            self.skipTest("build123d not installed in stdlib runner")

        import build_pogo_evt_jig as jig

        spec = jig.LOCKED_JIG_SPEC
        # Verify locked connector cradle Z/Y datums and locating pin clearance fits.
        self.assertAlmostEqual(spec.pcb_seat_z_mm - spec.cradle_depth_mm, 5.45, places=3)
        self.assertGreaterEqual(spec.cradle_width_mm - spec.connector_width_mm, 0.15)
        self.assertLessEqual(spec.cradle_width_mm - spec.connector_width_mm, 0.25)
        self.assertLess(spec.pad_pin_diam_mm, 2.20)
        self.assertLess(spec.term_pin_diam_mm, 2.70)
        self.assertGreaterEqual(spec.pcb_seat_z_mm - spec.base_floor_z_mm, 5.50)

        solid = jig.build_pogo_evt_jig_solid(spec)
        self.assertEqual(len(solid.solids()), 1)
        report = jig.verify_jig_against_pcbs(solid, spec)
        self.assertTrue(report["all_passed"])
        self.assertAlmostEqual(report["stations"]["pad_j2_399"]["total_clash_mm3"], 0.0, places=4)
        self.assertAlmostEqual(report["stations"]["terminal_j3_829"]["total_clash_mm3"], 0.0, places=4)
        self.assertLess(report["stations"]["pad_j2_399"]["max_pitch_tilt_deg"], 0.50)
        self.assertLess(report["stations"]["terminal_j3_829"]["max_pitch_tilt_deg"], 0.50)


if __name__ == "__main__":
    unittest.main()
