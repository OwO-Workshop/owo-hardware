"""TDD geometry, tolerance, ECAD clearance, #8 dock parity, OpenCASCADE B-Rep, and PCBWay CNC
test suite for 2x1 OwO Pad MCAD (#11, ADR-0011 + ADR-0012 + ADR-0014).

Runs offline with Python stdlib in minimal CI and automatically executes live OpenCASCADE
(`build123d`) B-Rep 0-interference verification when `build123d` is available.
"""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


MCAD_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = MCAD_DIR.parents[2]
TERMINAL_MCAD_DIR = REPO_ROOT / "hardware" / "mcad" / "owo-terminal"
PCBWAY_SCRIPTS_DIR = REPO_ROOT / ".claude" / "skills" / "pcbway-package" / "scripts"
PAD_BRD_PATH = REPO_ROOT / "hardware" / "ecad" / "owo-pad" / "OwO-Pad-2x1.kicad_pcb"
PLATE_BRD_PATH = (
    REPO_ROOT
    / "hardware"
    / "ecad"
    / "owo-pad"
    / "switch-plate"
    / "OwO-Pad-Switch-Plate-1p5mm.kicad_pcb"
)

for import_dir in (MCAD_DIR, TERMINAL_MCAD_DIR, PCBWAY_SCRIPTS_DIR):
    if str(import_dir) not in sys.path:
        sys.path.insert(0, str(import_dir))

import build_pad_mcad as pad_mcad  # noqa: E402
import terminal_mcad_spec as terminal_spec  # noqa: E402
import validate_pcbway_package as pcbway_validator  # noqa: E402


class TestOwOPadMcadSpecAndStackups(unittest.TestCase):
    """Verify locked ADR-0011, ADR-0012, PR #39, and #8 Terminal V3 dock mating datums."""

    def setUp(self) -> None:
        self.spec = pad_mcad.LOCKED_PAD_MCAD_SPEC

    def test_outer_envelope_and_coplanar_plinth_locks(self) -> None:
        spec = self.spec
        self.assertAlmostEqual(spec.body_width_mm, 78.00, places=3)
        self.assertAlmostEqual(spec.body_depth_mm, 40.00, places=3)
        self.assertAlmostEqual(spec.body_height_mm, 20.00, places=3)
        self.assertAlmostEqual(spec.key_well_width_mm, 59.00, places=3)
        self.assertAlmostEqual(spec.key_well_depth_mm, 19.60, places=3)
        self.assertAlmostEqual(spec.key_row_y_mm, -22.50, places=3)
        self.assertEqual(spec.key_centers_x_mm, (-19.05, 0.00, 19.05))

        self.assertAlmostEqual(spec.z_desk_mm, 0.00, places=3)
        self.assertAlmostEqual(spec.z_brass_bottom_mm, 1.00, places=3)
        self.assertAlmostEqual(spec.z_brass_top_mm, 4.50, places=3)
        self.assertAlmostEqual(spec.z_diffuser_bottom_mm, 4.50, places=3)
        self.assertAlmostEqual(spec.z_diffuser_top_mm, 6.70, places=3)
        self.assertAlmostEqual(spec.diffuser_inset_mm, 0.60, places=3)
        self.assertAlmostEqual(spec.diffuser_outer_width_mm, 76.80, places=3)
        self.assertAlmostEqual(spec.diffuser_outer_depth_mm, 38.80, places=3)

        self.assertAlmostEqual(spec.pcb_z_bottom_mm, 7.30, places=3)
        self.assertAlmostEqual(spec.pcb_z_top_mm, 8.90, places=3)
        self.assertAlmostEqual(spec.brass_foot_pocket_floor_z_mm, 1.59, places=3)
        self.assertAlmostEqual(spec.brass_foot_pocket_floor_z_mm - spec.z_brass_bottom_mm, 0.59, places=3)
        self.assertAlmostEqual(spec.brass_pocket_floor_z_mm, 3.70, places=3)
        self.assertAlmostEqual(spec.brass_pocket_floor_z_mm - spec.brass_foot_pocket_floor_z_mm, 2.11, places=3)
        self.assertAlmostEqual(spec.switch_plate_z_bottom_mm, 12.40, places=3)
        self.assertAlmostEqual(spec.switch_plate_z_top_mm, 13.90, places=3)
        self.assertGreaterEqual(spec.keycap_top_z_mm, 28.60)
        self.assertLessEqual(spec.keycap_top_z_mm, 29.00)

    def test_terminal_v3_dock_and_coupon_parity(self) -> None:
        """Cross-check #11 OwO Pad directly against merged #8 terminal_mcad_spec.py."""
        spec = self.spec
        self.assertAlmostEqual(spec.body_width_mm, terminal_spec.TERMINAL_WIDTH_MM, places=3)
        self.assertAlmostEqual(spec.body_height_mm, terminal_spec.FRONT_DOCK_WALL_HEIGHT_MM, places=3)
        self.assertAlmostEqual(spec.outer_corner_radius_mm, terminal_spec.EXTERIOR_CORNER_RADIUS_MM, places=3)
        self.assertAlmostEqual(spec.z_brass_bottom_mm, terminal_spec.BRASS_SKIRT_BOTTOM_Z_MM, places=3)
        self.assertAlmostEqual(spec.z_brass_top_mm, terminal_spec.BRASS_SKIRT_TOP_Z_MM, places=3)
        self.assertAlmostEqual(spec.z_diffuser_top_mm, terminal_spec.DIFFUSER_TOP_Z_MM, places=3)
        self.assertAlmostEqual(spec.diffuser_inset_mm, terminal_spec.DIFFUSER_INSET_MM, places=3)
        self.assertAlmostEqual(spec.diffuser_outer_corner_radius_mm, terminal_spec.DIFFUSER_CORNER_RADIUS_MM, places=3)
        self.assertAlmostEqual(spec.pcb_z_bottom_mm, terminal_spec.PCB_Z_BOTTOM_MM, places=3)
        self.assertAlmostEqual(spec.pcb_z_top_mm, terminal_spec.PCB_Z_TOP_MM, places=3)

        self.assertEqual(spec.pogo_pin_count, terminal_spec.POGO_PIN_COUNT)
        self.assertAlmostEqual(spec.pogo_contact_center_z_mm, terminal_spec.POGO_CONTACT_CENTERLINE_Z_MM, places=3)
        self.assertAlmostEqual(spec.pogo_insulator_top_z_mm, terminal_spec.POGO_INSULATOR_TOP_Z_MM, places=3)
        self.assertAlmostEqual(spec.pogo_cutout_width_mm, terminal_spec.POGO_CUTOUT_WIDTH_MM, places=3)
        # Terminal opens its front pogo arch down to Datum A Z=6.70 mm for unobstructed -Z assembly (#304); Pad stays 8.70 mm.
        self.assertAlmostEqual(terminal_spec.POGO_CUTOUT_Z_MIN_MM, terminal_spec.DIFFUSER_TOP_Z_MM, places=3)
        self.assertAlmostEqual(spec.pogo_cutout_z_min_mm, 8.70, places=3)
        self.assertGreaterEqual(spec.pogo_cutout_z_max_mm, terminal_spec.POGO_CUTOUT_Z_MAX_MM)
        self.assertAlmostEqual(spec.terminal_pogo_pth_y_mm, terminal_spec.POGO_PTH_WORLD_Y_MM, places=3)
        self.assertAlmostEqual(spec.pogo_target_face_y_mm, terminal_spec.PAD_399_TARGET_WORLD_Y_MM, places=3)

        self.assertAlmostEqual(spec.terminal_recess_width_mm, terminal_spec.DOCK_RECESS_WIDTH_MM, places=3)
        self.assertAlmostEqual(spec.terminal_recess_height_mm, terminal_spec.DOCK_RECESS_HEIGHT_MM, places=3)
        self.assertAlmostEqual(spec.terminal_recess_depth_y_mm, terminal_spec.DOCK_RECESS_DEPTH_MM, places=3)
        self.assertAlmostEqual(spec.tongue_width_mm, terminal_spec.PAD_TONGUE_WIDTH_MM, places=3)
        self.assertAlmostEqual(spec.tongue_height_mm, terminal_spec.PAD_TONGUE_HEIGHT_MM, places=3)
        self.assertAlmostEqual(spec.tongue_protrusion_y_mm, terminal_spec.PAD_TONGUE_PROTRUSION_MM, places=3)
        self.assertGreaterEqual(spec.tongue_corner_radius_mm, terminal_spec.DOCK_RECESS_CORNER_RADIUS_MM - 0.10)

        self.assertAlmostEqual(spec.magnet_center_x_mm, terminal_spec.MAGNET_X_OFFSET_MM, places=3)
        self.assertAlmostEqual(spec.magnet_center_z_mm, terminal_spec.MAGNET_Z_CENTER_MM, places=3)
        self.assertAlmostEqual(spec.magnet_diameter_mm, terminal_spec.MAGNET_DIAMETER_MM, places=3)
        self.assertAlmostEqual(spec.magnet_thickness_mm, terminal_spec.MAGNET_THICKNESS_MM, places=3)
        self.assertAlmostEqual(spec.magnet_skin_thickness_mm, terminal_spec.MAGNET_FRONT_SKIN_MM, places=3)
        self.assertFalse(spec.has_hall_trigger_magnet_pocket)
        self.assertFalse(terminal_spec.HAS_HALL_TRIGGER_MAGNET_POCKET)

        self.assertAlmostEqual(spec.coupon_z_min_mm, terminal_spec.DOCK_TEST_COUPON_SPEC["z_min_mm"], places=3)
        self.assertAlmostEqual(spec.coupon_height_mm, terminal_spec.DOCK_TEST_COUPON_SPEC["height_mm"], places=3)
        self.assertAlmostEqual(spec.coupon_z_max_mm, terminal_spec.DOCK_TEST_COUPON_SPEC["z_max_mm"], places=3)

    def test_tolerance_stackups_pass_all_engineering_limits(self) -> None:
        stackups = pad_mcad.compute_tolerance_stackups(self.spec)

        self.assertAlmostEqual(stackups["plinth_z4p5_nominal_step_mm"], 0.00, places=4)
        self.assertAlmostEqual(stackups["plinth_z6p7_nominal_step_mm"], 0.00, places=4)
        self.assertLessEqual(stackups["plinth_z4p5_relative_rss_mm"], pad_mcad.MAX_PLINTH_RELATIVE_RSS_MM)
        self.assertLessEqual(stackups["plinth_z6p7_relative_rss_mm"], pad_mcad.MAX_PLINTH_RELATIVE_RSS_MM)

        self.assertAlmostEqual(
            stackups["pogo_axial_nominal_compression_mm"],
            pad_mcad.MILL_MAX_829_MID_STROKE_MM,
            delta=0.01,
        )
        self.assertGreaterEqual(stackups["pogo_axial_wc_min_mm"], pad_mcad.POGO_SAFE_MIN_COMP_MM)
        self.assertLessEqual(stackups["pogo_axial_wc_max_mm"], pad_mcad.POGO_SAFE_MAX_COMP_MM)
        self.assertLess(stackups["pogo_axial_wc_max_mm"], pad_mcad.POGO_MAX_STROKE_MM)

        self.assertAlmostEqual(stackups["pogo_radial_allowable_mm"], 0.381, places=3)
        self.assertLessEqual(stackups["pogo_radial_rss_mm"], stackups["pogo_radial_allowable_mm"])
        self.assertLessEqual(stackups["pogo_radial_z_rss_mm"], stackups["pogo_radial_allowable_mm"])
        self.assertLessEqual(stackups["pogo_radial_x_wc_mm"], stackups["pogo_radial_allowable_mm"])
        self.assertGreater(stackups["pogo_radial_z_unmitigated_rss_mm"], stackups["pogo_radial_z_rss_mm"])
        self.assertLess(stackups["pogo_radial_z_top_referenced_rss_mm"], stackups["pogo_radial_z_rss_mm"])
        self.assertLess(stackups["pogo_axial_unfixtured_wc_min_mm"], pad_mcad.POGO_SAFE_MIN_COMP_MM)

        loose_tongue = dataclasses.replace(self.spec, tongue_width_mm=47.40)
        loose_stackups = pad_mcad.compute_tolerance_stackups(loose_tongue)
        self.assertGreater(loose_stackups["pogo_radial_x_wc_mm"], stackups["pogo_radial_x_wc_mm"])
        self.assertGreater(loose_stackups["pogo_radial_rss_mm"], stackups["pogo_radial_rss_mm"])

        self.assertAlmostEqual(stackups["magnet_gap_nominal_mm"], 1.20, delta=0.05)
        self.assertGreaterEqual(stackups["magnet_net_pull_wc_kgf"], 1.00)
        self.assertGreaterEqual(stackups["magnet_net_pull_nominal_kgf"], 1.25)

        thick_skin = dataclasses.replace(self.spec, magnet_skin_thickness_mm=1.00)
        thick_stackups = pad_mcad.compute_tolerance_stackups(thick_skin)
        self.assertLess(
            thick_stackups["magnet_net_pull_nominal_kgf"],
            stackups["magnet_net_pull_nominal_kgf"],
        )

        self.assertGreaterEqual(stackups["keycap_bottom_out_clearance_mm"], 1.50)

    def test_cnc_dfm_audit_passes_and_rejects_all_critical_geometry_violations(self) -> None:
        dfm = pad_mcad.audit_cnc_dfm(self.spec)
        self.assertTrue(dfm["passed"], msg=f"DFM failures: {dfm['failures']}")
        self.assertGreaterEqual(dfm["metrics"]["usbc_to_magnet_inner_web_mm"], 2.05)
        self.assertGreaterEqual(dfm["metrics"]["usbc_to_magnet_outer_web_mm"], 0.80)
        self.assertGreaterEqual(dfm["metrics"]["usbc_inner_wall_thickness_mm"], 1.20)
        self.assertGreaterEqual(dfm["metrics"]["usbc_overmold_axial_margin_mm"], 0.25)
        self.assertGreaterEqual(dfm["metrics"]["diffuser_radial_thermal_slip_x_mm"], 0.12)
        self.assertGreaterEqual(dfm["metrics"]["diffuser_radial_thermal_slip_y_mm"], 0.12)
        self.assertGreaterEqual(dfm["metrics"]["kailh_to_brass_floor_clearance_mm"], 1.75)
        self.assertGreaterEqual(dfm["metrics"]["pogo_tail_to_brass_floor_clearance_mm"], 2.00)
        self.assertGreaterEqual(dfm["metrics"]["keeper_boss_to_bend_clearance_mm"], 0.50)
        self.assertGreaterEqual(dfm["metrics"]["keeper_hole_to_bend_clearance_mm"], 1.50)
        self.assertGreaterEqual(dfm["metrics"]["keeper_hole_to_flange_edge_mm"], 1.50)
        self.assertGreaterEqual(dfm["metrics"]["tongue_corner_radial_clearance_mm"], 0.08)

        bad_usbc = dataclasses.replace(self.spec, rear_usbc_center_x_mm=-26.00)
        self.assertTrue(any("usbc_to_magnet_inner_web" in f for f in pad_mcad.audit_cnc_dfm(bad_usbc)["failures"]))

        shallow_usbc = dataclasses.replace(self.spec, rear_usbc_overmold_depth_y_mm=0.20)
        self.assertTrue(any("usbc_overmold_axial_margin" in f for f in pad_mcad.audit_cnc_dfm(shallow_usbc)["failures"]))

        narrow_overmold = dataclasses.replace(self.spec, rear_usbc_overmold_width_mm=11.80)
        self.assertTrue(any("usbc_overmold_clears_chunky_braided" in f for f in pad_mcad.audit_cnc_dfm(narrow_overmold)["failures"]))

        breaching_overmold = dataclasses.replace(self.spec, rear_usbc_center_x_mm=-28.30)
        self.assertTrue(any("usbc_to_magnet_outer_web" in f for f in pad_mcad.audit_cnc_dfm(breaching_overmold)["failures"]))

        with self.assertRaises(ValueError):
            pad_mcad._bottom_open_arch_xz(-29.00, 13.20, 6.70, 14.55, 0.0, -0.45, 1.45)

        self.assertEqual(pad_mcad._shape_volume_mm3(None), 0.0)

        sharp_tongue = dataclasses.replace(self.spec, tongue_corner_radius_mm=0.00)
        self.assertTrue(any("tongue_corner" in f for f in pad_mcad.audit_cnc_dfm(sharp_tongue)["failures"]))

        bad_boss = dataclasses.replace(self.spec, keeper_bolt_xy_mm=((-16.50, -5.50), (16.50, -5.50)))
        self.assertTrue(any("keeper_boss_to_bend" in f for f in pad_mcad.audit_cnc_dfm(bad_boss)["failures"]))

        legacy_keeper = dataclasses.replace(
            self.spec,
            keeper_flange_depth_y_mm=6.50,
            keeper_bolt_xy_mm=((-16.50, -6.80), (16.50, -6.80)),
        )
        legacy_failures = pad_mcad.audit_cnc_dfm(legacy_keeper)["failures"]
        self.assertTrue(any("keeper_boss_to_bend" in f for f in legacy_failures))
        self.assertTrue(any("keeper_hole_to_bend" in f for f in legacy_failures))
        self.assertTrue(any("keeper_hole_to_flange_edge" in f for f in legacy_failures))

        undercut_ribs = dataclasses.replace(self.spec, shell_pcb_datum_pad_z_max_mm=9.20)
        self.assertTrue(any("datum_rib_no_undercut" in f for f in pad_mcad.audit_cnc_dfm(undercut_ribs)["failures"]))

        tight_diff_y = dataclasses.replace(self.spec, diffuser_lip_depth_mm=36.70)
        self.assertTrue(any("diffuser_thermal_slip_y" in f for f in pad_mcad.audit_cnc_dfm(tight_diff_y)["failures"]))

        bad_tongue = dataclasses.replace(self.spec, tongue_notch_half_x_mm=5.00)
        self.assertTrue(any("tongue_notch" in f for f in pad_mcad.audit_cnc_dfm(bad_tongue)["failures"]))

        bad_hall = dataclasses.replace(self.spec, has_hall_trigger_magnet_pocket=True)
        self.assertTrue(any("hall_trigger" in f for f in pad_mcad.audit_cnc_dfm(bad_hall)["failures"]))

    def test_h1_h4_fastener_engagement_blind_clearance_and_z_stackup_decoupling(self) -> None:
        """Regression test (#133): H1-H4 M2.0x12 CSK engagement >= 3.5 mm, blind clearance >= 1.0 mm, zero FR-4 overconstraint."""
        spec = self.spec
        self.assertFalse(
            hasattr(spec, "pcb_to_plate_spacer_height_mm"),
            "Custom 3.50 mm spacer sleeves must be removed from PadMcadSpec (#133)",
        )
        self.assertGreaterEqual(spec.shell_m2_boss_z_min_mm, 8.90)
        self.assertLessEqual(spec.shell_m2_boss_z_min_mm, 9.10)

        dfm = pad_mcad.audit_cnc_dfm(spec)
        self.assertTrue(dfm["passed"], msg=f"DFM failures: {dfm['failures']}")
        self.assertGreaterEqual(dfm["metrics"]["h1_h4_thread_engagement_mm"], 3.50)
        self.assertGreaterEqual(dfm["metrics"]["h1_h4_blind_tip_clearance_mm"], 1.00)
        self.assertGreater(
            dfm["metrics"]["h1_h4_pcb_wc_clearance_mm"],
            0.0,
            "Worst-case +0.16 mm FR-4 PCB thickness must not contact rigid shell boss and lift shell off Datum A",
        )

        # Negative DFM checks: short engagement, shallow blind hole, and rigid PCB overconstraint must fail
        short_engagement = dataclasses.replace(spec, shell_m2_boss_z_min_mm=13.90)
        self.assertTrue(
            any("h1_h4_thread_engagement" in f for f in pad_mcad.audit_cnc_dfm(short_engagement)["failures"])
        )
        shallow_tap = dataclasses.replace(spec, shell_m2_thread_top_z_mm=14.00)
        self.assertTrue(
            any("h1_h4_blind_tip_clearance" in f for f in pad_mcad.audit_cnc_dfm(shallow_tap)["failures"])
        )
        overconstrained_boss = dataclasses.replace(spec, shell_m2_boss_z_min_mm=8.95)
        self.assertTrue(
            any("h1_h4_pcb_z_decoupling" in f for f in pad_mcad.audit_cnc_dfm(overconstrained_boss)["failures"])
        )

    def test_usbc_shift_r0p80_dogbones_and_zero_sinker_edm_callouts(self) -> None:
        """Regression test (#134/#186): X=-29.00 USB-C, L/D<=6.0 swept front X-dogbones, >=0.80 mm outer web, zero EDM."""
        spec = self.spec
        self.assertAlmostEqual(spec.rear_usbc_center_x_mm, -29.00, places=3)
        self.assertGreaterEqual(spec.magnet_channel_corner_radius_mm, 1.00)
        self.assertGreaterEqual(spec.magnet_channel_dogbone_radius_mm, 1.00)
        self.assertGreaterEqual(spec.magnet_channel_dogbone_half_flat_x_mm, 0.5 * spec.magnet_diameter_mm)

        dfm = pad_mcad.audit_cnc_dfm(spec)
        self.assertTrue(dfm["passed"], msg=f"DFM failures: {dfm['failures']}")
        self.assertGreaterEqual(dfm["metrics"]["usbc_to_magnet_outer_web_mm"], 0.80)
        self.assertLessEqual(dfm["metrics"]["magnet_channel_endmill_ld"], 6.00)

        # Negative DFM checks: un-millable R0.08 pocket, >6xD R0.80 dogbone, or pinched flat span must fail
        edm_pocket = dataclasses.replace(spec, magnet_channel_corner_radius_mm=0.08)
        self.assertTrue(any("magnet_channel_cnc_corner_radius" in f for f in pad_mcad.audit_cnc_dfm(edm_pocket)["failures"]))
        deep_slender_dogbone = dataclasses.replace(
            spec,
            magnet_channel_corner_radius_mm=0.80,
            magnet_channel_dogbone_radius_mm=0.80,
        )
        self.assertTrue(
            any("magnet_channel_endmill_ld" in f for f in pad_mcad.audit_cnc_dfm(deep_slender_dogbone)["failures"])
        )
        pinched_dogbone = dataclasses.replace(spec, magnet_channel_dogbone_half_flat_x_mm=3.50)
        self.assertTrue(any("magnet_channel_corner_flush_relief" in f for f in pad_mcad.audit_cnc_dfm(pinched_dogbone)["failures"]))

        # Zero sinker-EDM / broach callouts in build_pad_mcad.py and FAB-NOTES-CNC.txt
        for path in (MCAD_DIR / "build_pad_mcad.py", MCAD_DIR / "FAB-NOTES-CNC.txt"):
            text = path.read_text(encoding="utf-8").lower()
            self.assertNotIn("sinker-edm", text, f"Found sinker-EDM callout in {path.name}")
            self.assertNotIn("broach", text, f"Found broach callout in {path.name}")

    def test_issue_186_shell_dfm_limits_and_negative_checks(self) -> None:
        """Regression test (#186): magnet L/D<=6, keeper boss/slot wall>=0.80, H1-H4 drill L/D<=5 & roof>=2.0, pogo>=0.45."""
        spec = self.spec
        dfm = pad_mcad.audit_cnc_dfm(spec)
        self.assertTrue(dfm["passed"], msg=f"DFM failures: {dfm['failures']}")

        metrics = dfm["metrics"]
        self.assertLessEqual(metrics["magnet_channel_endmill_ld"], 6.00)
        self.assertGreaterEqual(metrics["keeper_boss_to_slot_wall_mm"], 0.80)
        self.assertLessEqual(metrics["h1_h4_drill_depth_mm"], 8.00)
        self.assertLessEqual(metrics["h1_h4_drill_ld"], 5.00)
        self.assertGreaterEqual(metrics["h1_h4_roof_above_drill_point_mm"], 2.00)
        self.assertGreaterEqual(metrics["pogo_cutout_top_clearance_mm"], 0.45)

        # Negative checks proving each #186 guard rejects the prior defective values
        sliver_slot = dataclasses.replace(spec, keeper_slot_y_min_mm=-5.20)
        self.assertTrue(any("keeper_boss_to_slot_wall" in f for f in pad_mcad.audit_cnc_dfm(sliver_slot)["failures"]))

        deep_drill = dataclasses.replace(spec, shell_m2_thread_top_z_mm=19.30)
        deep_failures = pad_mcad.audit_cnc_dfm(deep_drill)["failures"]
        self.assertTrue(any("h1_h4_drill_ld" in f for f in deep_failures))
        self.assertTrue(any("h1_h4_roof_above_drill_point" in f for f in deep_failures))

        tight_pogo = dataclasses.replace(spec, pogo_cutout_z_max_mm=11.70)
        self.assertTrue(any("pogo_cutout_top_clearance" in f for f in pad_mcad.audit_cnc_dfm(tight_pogo)["failures"]))

        mjf_spec = pad_mcad.make_mjf_pad_spec(spec)
        mjf_boss_max_y = max(by + 0.5 * mjf_spec.keeper_boss_od_mm for _bx, by in mjf_spec.keeper_bolt_xy_mm)
        self.assertGreaterEqual(mjf_spec.keeper_slot_y_min_mm - mjf_boss_max_y, 0.80)

    def test_issue_187_brass_base_dfm_limits_and_negative_checks(self) -> None:
        """Regression test (#187): Brass Base CSK-to-foot-pocket clearance >= 0.50 mm and dynamic USB-C render label."""
        spec = self.spec
        dfm = pad_mcad.audit_cnc_dfm(spec)
        self.assertTrue(dfm["passed"], msg=f"DFM failures: {dfm['failures']}")

        metrics = dfm["metrics"]
        self.assertGreaterEqual(metrics["brass_csk_to_foot_pocket_x_mm"], 0.50)
        self.assertGreaterEqual(metrics["brass_csk_to_foot_pocket_y_mm"], 0.50)

        legacy_narrow_pocket = dataclasses.replace(spec, brass_foot_pocket_width_mm=70.40)
        self.assertTrue(
            any("brass_csk_to_foot_pocket_x" in f for f in pad_mcad.audit_cnc_dfm(legacy_narrow_pocket)["failures"]),
            "Legacy 70.40 mm foot pocket creates 0.05-0.10 mm CSK feather-edge and must fail DFM",
        )

        narrow_y_pocket = dataclasses.replace(spec, brass_foot_pocket_depth_mm=30.00)
        self.assertTrue(
            any("brass_csk_to_foot_pocket_y" in f for f in pad_mcad.audit_cnc_dfm(narrow_y_pocket)["failures"]),
            "Undersized foot pocket depth must fail Y CSK clearance DFM",
        )

        src_text = (MCAD_DIR / "build_pad_mcad.py").read_text(encoding="utf-8")
        self.assertNotIn("X=-27.50", src_text, "Stale hardcoded X=-27.50 USB-C coordinate must be replaced")

    def test_issue_187_all_five_pad_pdf_drawings_have_full_engineering_callouts(self) -> None:
        """Regression test (#187): all 5 Pad 2D CNC drawings include explicit callouts, datums, GD&T & tolerances."""
        spec = self.spec
        expected_tokens_by_part: dict[str, tuple[str, ...]] = {
            "OWO-PAD-SHL-001": (
                "DATUM A",
                "DATUM B",
                "0.03",
                "4x M2.0x0.4-6H",
                "2x M2.0x0.4-6H",
                "X=-29.00",
                "59.00",
                "47.80",
                "13.80",
                "0.50",
            ),
            "OWO-PAD-BAS-001": (
                "DATUM A",
                "DATUM B",
                "0.025",
                "0.03",
                "71.60",
                "0.59",
                "2.20",
                "4.20",
                "90",
                "7.30",
            ),
            "OWO-PAD-DIF-001": (
                "DATUM A",
                "DATUM B",
                "0.03",
                "0.08",
                "76.80",
                "74.50",
                "71.00",
                "7.96",
                "#220",
            ),
            "OWO-MAG-001": (
                "DATUM",
                "AISI 1018",
                "45.00",
                "7.50",
                "R1.00",
                "K=0.42",
                "2.20",
                "4.75",
                "16.60",
            ),
            "OWO-PAD-COUPON-001": (
                "DATUM A",
                "DATUM B",
                "0.03",
                "50.00",
                "47.80",
                "13.80",
                "5.00",
                "2x M2.0x0.4-6H",
            ),
        }

        for part_num, required_tokens in expected_tokens_by_part.items():
            callouts = pad_mcad._drawing_callouts_for_part(part_num, spec)
            joined = "\n".join(callouts["callouts"]) + "\n" + callouts["datum_summary"]
            for token in required_tokens:
                self.assertIn(
                    token,
                    joined,
                    msg=f"Missing required callout token '{token}' in {part_num} 2D drawing callouts",
                )
            self.assertLessEqual(len(callouts["material_short"]), 68)
            self.assertLessEqual(len(callouts["finish_short"]), 68)

        with self.assertRaises(ValueError):
            pad_mcad._drawing_callouts_for_part("OWO-PAD-UNKNOWN-999", spec)


class TestMergedEcadCrossCheckAndClearances(unittest.TestCase):
    """Cross-check MCAD 1:1 against real merged #29 OwO-Pad-2x1.brd & switch plate XML."""

    def setUp(self) -> None:
        self.spec = pad_mcad.LOCKED_PAD_MCAD_SPEC
        self.assertTrue(PAD_BRD_PATH.is_file(), f"Missing merged #29 PCB: {PAD_BRD_PATH}")
        self.assertTrue(PLATE_BRD_PATH.is_file(), f"Missing merged #29 plate: {PLATE_BRD_PATH}")

    def test_exact_1to1_alignment_and_zero_collision_across_all_101_components(self) -> None:
        audit = pad_mcad.audit_ecad_clearances(self.spec, PAD_BRD_PATH, PLATE_BRD_PATH)
        self.assertEqual(audit["total_pcb_elements_audited"], 101)
        self.assertTrue(audit["passed"], msg=f"ECAD clearance failures: {audit['failures']}")
        self.assertEqual(audit["collisions"], [])
        self.assertAlmostEqual(audit["max_mounting_hole_error_mm"], 0.000, places=4)
        self.assertAlmostEqual(audit["max_switch_center_error_mm"], 0.000, places=4)
        self.assertAlmostEqual(audit["j1_usbc_world_x_mm"], -29.00, places=3)
        self.assertAlmostEqual(audit["j2_pogo_target_face_y_mm"], -0.112, places=3)
        self.assertEqual(audit["underglow_leds_inside_diffuser_window"], 4)
        self.assertGreaterEqual(audit["c5_to_diffuser_clearance_mm"], 0.50)

    def test_collision_detector_catches_low_keeper_narrow_diffuser_and_legacy_usbc(self) -> None:
        low_keeper = dataclasses.replace(self.spec, keeper_z_min_mm=10.50, keeper_boss_z_min_mm=11.50)
        audit_low = pad_mcad.audit_ecad_clearances(low_keeper, PAD_BRD_PATH, PLATE_BRD_PATH)
        self.assertFalse(audit_low["passed"])
        self.assertTrue(
            any("U1" in c or "U3" in c or "U7" in c for c in audit_low["collisions"]),
            msg=f"Expected rear-bay IC collision, got: {audit_low['collisions']}",
        )

        tight_diffuser = dataclasses.replace(self.spec, diffuser_inner_depth_mm=32.80)
        audit_diff = pad_mcad.audit_ecad_clearances(tight_diffuser, PAD_BRD_PATH, PLATE_BRD_PATH)
        self.assertFalse(audit_diff["passed"])
        self.assertTrue(
            any("OWO-PAD-DIF-001_wall_rear" in c for c in audit_diff["collisions"]),
            msg=f"Expected rear diffuser wall collision, got: {audit_diff['collisions']}",
        )

        legacy_usbc = dataclasses.replace(
            self.spec,
            rear_usbc_center_z_mm=10.00,
            rear_usbc_inner_height_mm=3.70,
        )
        audit_usbc = pad_mcad.audit_ecad_clearances(legacy_usbc, PAD_BRD_PATH, PLATE_BRD_PATH)
        self.assertFalse(audit_usbc["passed"])
        self.assertTrue(any("J1" in f or "USB-C" in f for f in audit_usbc["failures"]))

    def test_error_paths_handle_missing_files_and_missing_elements_without_keyerror(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp_dir = pathlib.Path(tmp_str)
            with self.assertRaises(RuntimeError):
                pad_mcad.audit_ecad_clearances(self.spec, tmp_dir / "missing.brd", PLATE_BRD_PATH)

            minimal_brd = tmp_dir / "minimal.kicad_pcb"
            minimal_brd.write_text(
                "(kicad_pcb (version 20260206) (generator pcbnew))\n",
                encoding="utf-8",
            )
            audit = pad_mcad.audit_ecad_clearances(self.spec, minimal_brd, PLATE_BRD_PATH)
            self.assertFalse(audit["passed"])
            self.assertTrue(any("J1" in f for f in audit["failures"]))
            self.assertTrue(any("J2" in f for f in audit["failures"]))
            self.assertTrue(any("D4" in f for f in audit["failures"]))

    def test_board_kicad_elements_sanity_against_spec(self) -> None:
        elements = {el.attrib["name"]: el for el in pad_mcad._load_kicad_pcb_elements(PAD_BRD_PATH)}
        for idx, (hole_x, hole_y) in enumerate(self.spec.mounting_holes_world_xy_mm, start=1):
            element = elements[f"H{idx}"]
            world_x = float(element.attrib["x"]) + self.spec.pcb_origin_world_x_mm
            world_y = float(element.attrib["y"]) + self.spec.pcb_origin_world_y_mm
            self.assertAlmostEqual(world_x, hole_x, places=3)
            self.assertAlmostEqual(world_y, hole_y, places=3)


class TestManufacturingPackAndBuild123dArtifacts(unittest.TestCase):
    """Verify Gate 1 #22 HOLD notes, FOSS build123d exports, 2D PDFs, and PCBWay CNC validator."""

    def setUp(self) -> None:
        self.spec = pad_mcad.LOCKED_PAD_MCAD_SPEC

    def test_generate_manufacturing_pack_contains_mandatory_gate1_hold_and_specs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp_dir = pathlib.Path(tmp_str)
            outputs = pad_mcad.generate_manufacturing_pack(
                out_dir=tmp_dir,
                spec=self.spec,
                brd_path=PAD_BRD_PATH,
                plate_brd_path=PLATE_BRD_PATH,
            )
            fab_notes = outputs["fab_notes_path"].read_text(encoding="utf-8")
            report = outputs["report_path"].read_text(encoding="utf-8")
            manifest = json.loads(outputs["manifest_path"].read_text(encoding="utf-8"))

            for text_name, text in (("FAB-NOTES-CNC.txt", fab_notes), ("mcad-verification-report.md", report)):
                self.assertIn("GATE 1 #22 HOLD", text, msg=f"Missing Gate 1 hold in {text_name}")
                self.assertIn("Cherry MX2A-G1NB", text, msg=f"Missing Cherry MX2A-G1NB in {text_name}")
                self.assertIn("Kailh CPG151101S11", text, msg=f"Missing Kailh CPG151101S11 in {text_name}")
                self.assertIn("399-10-105", text, msg=f"Missing 399-10-105 in {text_name}")
                self.assertIn("Z_pogo", text, msg=f"Missing Z_pogo in {text_name}")
                self.assertIn("1018", text, msg=f"Missing 1018 steel keeper callout in {text_name}")

            self.assertIn("OWO-V3-SHL-001", fab_notes)
            self.assertNotIn("OWO-S1-SHL-001", fab_notes)
            self.assertIn("3.50 +/-0.03 mm", fab_notes)
            self.assertNotIn("spacer sleeve", fab_notes.lower())
            self.assertIn("NEVER", fab_notes)
            self.assertIn("304", fab_notes)
            self.assertIn("OWO-PAD-COUPON-001", fab_notes)
            self.assertEqual(len(manifest["parts"]), 5)
            self.assertTrue(manifest["ecad_clearance_audit"]["passed"])
            self.assertTrue(manifest["cnc_dfm_audit"]["passed"])
            self.assertNotIn("99999999", outputs["manifest_path"].read_text(encoding="utf-8"))
            shell_part = next(p for p in manifest["parts"] if p["part_number"] == "OWO-PAD-SHL-001")
            self.assertAlmostEqual(shell_part["envelope_mm"][1], 40.95, places=3)

    def test_build123d_script_contract_and_clean_ast(self) -> None:
        script_path = MCAD_DIR / "build_pad_mcad.py"
        self.assertTrue(script_path.is_file())
        source = script_path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(script_path))
        top_funcs = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
        self.assertIn("build_all_pad_solids", top_funcs)
        self.assertIn("analyze_brep_interferences", top_funcs)
        self.assertIn("build_and_export_pad_cad", top_funcs)
        self.assertIn("_add_rear_dock_features", top_funcs)
        # Zero Autodesk/Fusion dependencies (ADR-0014); keep build123d/cairosvg lazy for stdlib CI
        self.assertNotIn("adsk.", source)
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertFalse(alias.name.startswith(("adsk", "build123d", "cairosvg")))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith(("adsk", "build123d", "cairosvg")))

    def test_exported_signoff_step_pdf_stl_and_pcbway_cnc_dirs_valid(self) -> None:
        signoff_path = MCAD_DIR / "mcad-signoff.json"
        self.assertTrue(signoff_path.is_file(), f"Missing FOSS MCAD sign-off: {signoff_path}")
        self.assertFalse(list(MCAD_DIR.glob("*.f3d")), "Legacy .f3d files must be removed per ADR-0014")
        self.assertFalse((MCAD_DIR / "fusion-signoff.json").exists(), "Legacy fusion-signoff.json must be removed")

        signoff = json.loads(signoff_path.read_text(encoding="utf-8"))
        self.assertIn("build123d", signoff["cad_engine"])
        self.assertEqual(signoff["interference_count"], 0)
        self.assertEqual(len(signoff["parts"]), 5)

        expected_bboxes = {
            "OWO-PAD-SHL-001": (
                (-39.00, 39.00),
                (-40.00, self.spec.tongue_protrusion_y_mm),
                (self.spec.z_diffuser_top_mm, self.spec.body_height_mm),
            ),
            "OWO-PAD-BAS-001": (
                (-39.00, 39.00),
                (-40.00, 0.00),
                (self.spec.z_brass_bottom_mm, self.spec.pcb_z_bottom_mm),
            ),
            "OWO-PAD-DIF-001": (
                (-0.5 * self.spec.diffuser_outer_width_mm, 0.5 * self.spec.diffuser_outer_width_mm),
                (-self.spec.body_depth_mm + self.spec.diffuser_inset_mm, -self.spec.diffuser_inset_mm),
                (
                    self.spec.z_diffuser_bottom_mm - self.spec.diffuser_lip_height_mm,
                    self.spec.diffuser_magnet_stop_z_max_mm,
                ),
            ),
            "OWO-MAG-001": (
                (-0.5 * self.spec.keeper_width_mm, 0.5 * self.spec.keeper_width_mm),
                (self.spec.keeper_flange_y_min_mm, self.spec.keeper_y_max_mm),
                (self.spec.keeper_z_min_mm, self.spec.keeper_z_max_mm),
            ),
            "OWO-PAD-COUPON-001": (
                (-0.5 * self.spec.coupon_width_mm, 0.5 * self.spec.coupon_width_mm),
                (-self.spec.coupon_depth_mm, self.spec.tongue_protrusion_y_mm),
                (self.spec.coupon_z_min_mm, self.spec.coupon_z_max_mm),
            ),
        }

        for part in signoff["parts"]:
            part_num = part["part_number"]
            self.assertGreater(part["volume_cm3"], 0.0)
            exp_x, exp_y, exp_z = expected_bboxes[part_num]
            bbox = part["bbox_mm"]
            self.assertAlmostEqual(bbox["x"][0], exp_x[0], delta=0.05, msg=f"{part_num} x_min mismatch")
            self.assertAlmostEqual(bbox["x"][1], exp_x[1], delta=0.05, msg=f"{part_num} x_max mismatch")
            self.assertAlmostEqual(bbox["y"][0], exp_y[0], delta=0.05, msg=f"{part_num} y_min mismatch")
            self.assertAlmostEqual(bbox["y"][1], exp_y[1], delta=0.05, msg=f"{part_num} y_max mismatch")
            self.assertAlmostEqual(bbox["z"][0], exp_z[0], delta=0.05, msg=f"{part_num} z_min mismatch")
            self.assertAlmostEqual(bbox["z"][1], exp_z[1], delta=0.05, msg=f"{part_num} z_max mismatch")

            step_path = MCAD_DIR / part["step_relpath"]
            self.assertTrue(step_path.is_file(), f"Missing STEP: {step_path}")
            self.assertGreater(step_path.stat().st_size, 500)
            step_bytes = step_path.read_bytes()
            step_text = step_bytes.decode("utf-8", errors="ignore")
            self.assertIn("ISO-10303-21;", step_text[:200])
            self.assertIn("MANIFOLD_SOLID_BREP", step_text, f"Zero-solid STEP export: {step_path}")
            self.assertEqual(part["step_sha256"], hashlib.sha256(step_bytes).hexdigest())

            pdf_path = MCAD_DIR / part["pdf_relpath"]
            self.assertTrue(pdf_path.is_file(), f"Missing 2D PDF drawing: {pdf_path}")
            pdf_bytes = pdf_path.read_bytes()
            self.assertTrue(pdf_bytes.startswith(b"%PDF-"), f"Invalid PDF header: {pdf_path}")
            self.assertGreater(len(pdf_bytes), 1000)
            self.assertEqual(part["pdf_sha256"], hashlib.sha256(pdf_bytes).hexdigest())

            stl_path = MCAD_DIR / part["stl_relpath"]
            self.assertTrue(stl_path.is_file(), f"Missing STL: {stl_path}")
            self.assertGreater(stl_path.stat().st_size, 500)

        asm_step = MCAD_DIR / signoff["assembly_step_relpath"]
        self.assertTrue(asm_step.is_file())
        self.assertIn("MANIFOLD_SOLID_BREP", asm_step.read_text(encoding="utf-8", errors="ignore"))
        for render_rel in signoff["render_relpaths"]:
            render_path = MCAD_DIR / render_rel
            self.assertTrue(render_path.is_file(), f"Missing render PNG: {render_path}")
            self.assertTrue(render_path.read_bytes().startswith(b"\x89PNG"))
            self.assertGreater(render_path.stat().st_size, 1000)

        # Verify PCBWay CNC directory validator passes GREEN on 02-shell, 03-base, 04-diffuser
        pcbway_errors: list[str] = []
        for cnc_dirname in pcbway_validator.CNC_DIRS:
            pcbway_validator.check_cnc_dir(MCAD_DIR / "pcbway" / cnc_dirname, pcbway_errors)
        self.assertEqual(pcbway_errors, [], msg=f"PCBWay CNC validator errors: {pcbway_errors}")

    @unittest.skipUnless(importlib.util.find_spec("build123d") is not None, "build123d not installed in stdlib venv")
    def test_live_build123d_brep_zero_interferences(self) -> None:
        solids = pad_mcad.build_all_pad_solids(self.spec)
        self.assertEqual(len(solids), 5)
        interferences = pad_mcad.analyze_brep_interferences(solids, self.spec)
        self.assertEqual(interferences, [], msg=f"Live B-Rep interferences: {interferences}")
        # Confirm brass foot pocket rim at Z=1.00 is NOT chamfered (keeps full 0.59 mm pocket lip)
        base_solid = solids["OWO-PAD-BAS-001"]
        foot_edges = [
            edge
            for edge in base_solid.edges()
            if abs(edge.bounding_box().min.Z - 1.00) < 0.02
            and abs(edge.bounding_box().max.Z - 1.00) < 0.02
            and abs(0.5 * (edge.bounding_box().min.X + edge.bounding_box().max.X)) < 36.0
        ]
        self.assertGreater(len(foot_edges), 0, "Brass foot pocket bottom edge at Z=1.00 was erroneously chamfered")

        # Verify BOTH USB-IF R2.3 max (12.35x6.50) and chunky braided (13.00x7.50) seated USB-C cables
        # clear OWO-PAD-SHL-001, OWO-PAD-BAS-001, OWO-PAD-DIF-001 & OWO-MAG-001 with 0.0000 mm^3 clash.
        import build123d as b3d

        y_overmold_front = -2.00 + 1.85  # GCT USB4105-GF-A datasheet p.1 1.85 Min exposed metal tongue
        for overmold_w, overmold_h, overmold_len, overmold_r in (
            (12.35, 6.50, 18.0, 2.0),
            (13.00, 7.50, 22.0, 2.5),
        ):
            xz_tip = b3d.Plane(origin=(0.0, y_overmold_front - 6.65, 0.0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
            with b3d.BuildSketch(xz_tip) as sk_t:
                with b3d.Locations((self.spec.rear_usbc_center_x_mm, 10.486)):
                    b3d.SlotOverall(8.25, 2.40)
            tongue = b3d.extrude(sk_t.sketch, amount=-6.65)
            xz_om = b3d.Plane(origin=(0.0, y_overmold_front, 0.0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
            with b3d.BuildSketch(xz_om) as sk_o:
                with b3d.Locations((self.spec.rear_usbc_center_x_mm, 10.486)):
                    b3d.RectangleRounded(overmold_w, overmold_h, overmold_r)
            cable = (tongue + b3d.extrude(sk_o.sketch, amount=-overmold_len)).clean()
            for pname in ("OWO-PAD-SHL-001", "OWO-PAD-BAS-001", "OWO-PAD-DIF-001", "OWO-MAG-001"):
                common = cable.intersect(solids[pname])
                vol = sum(s.volume for s in common.solids()) if common else 0.0
                self.assertLessEqual(
                    vol,
                    1e-4,
                    msg=f"Pad USB-C clash ({overmold_w}x{overmold_h}) vs {pname}: {vol:.4f} mm^3",
                )

    @unittest.skipUnless(importlib.util.find_spec("build123d") is not None, "build123d not installed in stdlib venv")
    def test_issue_186_brep_zero_rear_wall_blowthrough_and_webbed_bosses(self) -> None:
        """B-Rep regression (#186): solid Y=0.00 wall below tongue (Z=6.70..9.80) and webbed H1-H4 bosses."""
        shell = pad_mcad.build_shell_solid(self.spec)

        # 1. Rear Class-A wall below tongue (Z in [6.70, 9.80]) behind both magnets must be 100% solid at Y=0.00
        wall_depth = 0.45
        for side_label, magnet_x in (("left", -self.spec.magnet_center_x_mm), ("right", self.spec.magnet_center_x_mm)):
            half_span_x = self.spec.magnet_channel_dogbone_half_extent_x_mm
            rear_wall_probe = pad_mcad._prism_xy(
                magnet_x - half_span_x,
                -wall_depth,
                magnet_x + half_span_x,
                0.0,
                self.spec.z_diffuser_top_mm,
                self.spec.tongue_z_min_mm,
            )
            expected_vol = (2.0 * half_span_x) * wall_depth * (self.spec.tongue_z_min_mm - self.spec.z_diffuser_top_mm)
            actual_vol = pad_mcad._shape_volume_mm3(shell.intersect(rear_wall_probe))
            self.assertAlmostEqual(
                actual_vol,
                expected_vol,
                delta=1e-2,
                msg=f"Rear Class-A wall blowthrough on {side_label} magnet zone below tongue: {actual_vol:.4f} vs {expected_vol:.4f} mm^3",
            )

        # 2. All 4 H1-H4 bosses must be solidly webbed into X=+/-36.50 cavity flank walls (zero 1.20 mm slits)
        cavity_half_x = 0.5 * self.spec.shell_cavity_width_mm
        boss_r = 0.5 * self.spec.shell_m2_boss_od_mm
        for idx, (hole_x, hole_y) in enumerate(self.spec.mounting_holes_world_xy_mm, start=1):
            if hole_x < 0.0:
                x0, x1 = -cavity_half_x, hole_x - boss_r
            else:
                x0, x1 = hole_x + boss_r, cavity_half_x
            slit_probe = pad_mcad._prism_xy(
                x0,
                hole_y - 1.50,
                x1,
                hole_y + 1.50,
                self.spec.shell_m2_boss_z_min_mm + 0.10,
                self.spec.shell_cavity_ceiling_z_mm - 0.10,
            )
            expected_web_vol = (x1 - x0) * 3.00 * (self.spec.shell_cavity_ceiling_z_mm - self.spec.shell_m2_boss_z_min_mm - 0.20)
            actual_web_vol = pad_mcad._shape_volume_mm3(shell.intersect(slit_probe))
            self.assertAlmostEqual(
                actual_web_vol,
                expected_web_vol,
                delta=1e-2,
                msg=f"H{idx} boss is not solidly webbed into cavity flank wall: {actual_web_vol:.4f} vs {expected_web_vol:.4f} mm^3",
            )

    @unittest.skipUnless(importlib.util.find_spec("build123d") is not None, "build123d not installed in stdlib venv")
    def test_issue_187_brep_brass_standoff_webs_and_svg_drawing_pipeline(self) -> None:
        """B-Rep regression (#187): Brass Base H1-H4 standoffs webbed into X=±35.50 wall (zero 0.30 mm slits) & SVG callouts."""
        spec = self.spec
        base = pad_mcad.build_brass_base_solid(spec)
        pocket_half_x = 0.5 * spec.diffuser_inner_width_mm
        standoff_r = 0.5 * spec.brass_standoff_od_mm
        rabbet_floor_z = spec.z_brass_top_mm - spec.diffuser_rabbet_height_mm

        for idx, (hole_x, hole_y) in enumerate(spec.mounting_holes_world_xy_mm, start=1):
            if hole_x < 0.0:
                x0, x1 = -pocket_half_x, hole_x - standoff_r
            else:
                x0, x1 = hole_x + standoff_r, pocket_half_x
            slit_probe = pad_mcad._prism_xy(
                x0,
                hole_y - 1.50,
                x1,
                hole_y + 1.50,
                spec.brass_pocket_floor_z_mm + 0.02,
                rabbet_floor_z - 0.02,
            )
            expected_vol = (x1 - x0) * 3.00 * (rabbet_floor_z - spec.brass_pocket_floor_z_mm - 0.04)
            actual_vol = pad_mcad._shape_volume_mm3(base.intersect(slit_probe))
            self.assertAlmostEqual(
                actual_vol,
                expected_vol,
                delta=1e-3,
                msg=f"H{idx} brass standoff is not solidly webbed into X=+/-35.50 wall: {actual_vol:.4f} vs {expected_vol:.4f} mm^3",
            )

            # Above rabbet floor (Z >= 4.05), standoff must not intrude into diffuser inner window (|X| >= 35.50)
            above_probe = pad_mcad._prism_xy(
                x0 if hole_x < 0.0 else x0 + 0.05,
                hole_y - 1.50,
                x1 - 0.05 if hole_x < 0.0 else x1,
                hole_y + 1.50,
                rabbet_floor_z + 0.05,
                spec.pcb_z_bottom_mm - 0.05,
            )
            self.assertLessEqual(
                pad_mcad._shape_volume_mm3(base.intersect(above_probe)),
                1e-4,
                msg=f"H{idx} brass standoff web extends above Z={rabbet_floor_z:.2f} mm into diffuser thermal slip zone",
            )

        # Verify generated SVG for OWO-PAD-BAS-001 embeds full engineering callouts (no FAB-NOTES deferment)
        base_meta = next(p for p in pad_mcad.part_catalog(spec) if p["part_number"] == "OWO-PAD-BAS-001")
        svg_text = pad_mcad.build_part_drawing_svg(base, base_meta, 50.0, spec=spec)
        self.assertIn("CRITICAL DIMENSIONS, DATUMS &amp; FAB NOTES", svg_text)
        self.assertIn("DATUM A", svg_text)
        self.assertIn("71.60", svg_text)
        self.assertNotIn("Refer to FAB-NOTES-CNC.txt", svg_text)

    def test_ensure_macos_cairo_library_path_appends_homebrew_without_duplicates(self) -> None:
        self.assertTrue(
            hasattr(pad_mcad, "_ensure_macos_cairo_library_path"),
            "build_pad_mcad.py must define _ensure_macos_cairo_library_path() matching build_terminal_mcad.py",
        )
        with mock.patch.dict(os.environ, {"DYLD_FALLBACK_LIBRARY_PATH": "/custom/lib"}, clear=False):
            with mock.patch.object(pad_mcad.sys, "platform", "darwin"):
                with mock.patch.object(pathlib.Path, "is_dir", return_value=True):
                    pad_mcad._ensure_macos_cairo_library_path()
                    first = os.environ["DYLD_FALLBACK_LIBRARY_PATH"]
                    self.assertEqual(first, "/custom/lib:/opt/homebrew/lib")
                    pad_mcad._ensure_macos_cairo_library_path()
                    self.assertEqual(os.environ["DYLD_FALLBACK_LIBRARY_PATH"], first)

    def test_cli_offline_output_dir_writes_only_to_target_directory(self) -> None:
        tracked_files = [
            MCAD_DIR / "FAB-NOTES-CNC.txt",
            MCAD_DIR / "mcad-manifest.json",
            MCAD_DIR / "mcad-verification-report.md",
        ]
        before_stats = {
            path: (path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest())
            for path in tracked_files
        }
        with tempfile.TemporaryDirectory() as tmp_str:
            out_dir = pathlib.Path(tmp_str) / "isolated-pad-out"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(MCAD_DIR / "build_pad_mcad.py"),
                    "--offline",
                    "--output-dir",
                    str(out_dir),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                msg=f"build_pad_mcad.py --offline --output-dir failed:\nstdout={proc.stdout}\nstderr={proc.stderr}",
            )
            self.assertTrue((out_dir / "FAB-NOTES-CNC.txt").is_file())
            self.assertTrue((out_dir / "mcad-manifest.json").is_file())
            self.assertTrue((out_dir / "mcad-verification-report.md").is_file())
        after_stats = {
            path: (path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest())
            for path in tracked_files
        }
        self.assertEqual(before_stats, after_stats, "--output-dir mutated tracked MCAD_DIR files")

    def test_mjf_dfm_audit_walls_bosses_and_mating_clearances(self) -> None:
        mjf_spec = pad_mcad.make_mjf_pad_spec(self.spec)
        audit = pad_mcad.audit_mjf_dfm(mjf_spec)
        self.assertTrue(audit["passed"], msg=f"Pad MJF DFM audit failed: {audit['failures']}")

        # All walls >= 0.80 mm (blind magnet skin, magnet-to-USB-C arch web, keeper/H1-H4 roofs, boss walls).
        self.assertGreaterEqual(mjf_spec.magnet_skin_thickness_mm, 0.80)
        self.assertGreater(mjf_spec.magnet_skin_thickness_mm, self.spec.magnet_skin_thickness_mm)
        self.assertLessEqual(mjf_spec.magnet_front_y_mm, 0.0)
        self.assertGreaterEqual(audit["usbc_to_magnet_outer_web_mm"], 0.80)
        self.assertGreaterEqual(audit["roof_above_keeper_slot_mm"], 0.80)
        self.assertGreaterEqual(audit["roof_above_h1_h4_bores_mm"], 0.80)

        # M2 brass heat-set insert pilot bores and >= 0.80 mm radial boss walls on H1-H4 and keeper bosses.
        self.assertGreaterEqual(mjf_spec.shell_m2_tap_drill_mm, 3.10)
        self.assertLessEqual(mjf_spec.shell_m2_tap_drill_mm, 3.30)
        self.assertGreaterEqual(0.5 * (mjf_spec.shell_m2_boss_od_mm - mjf_spec.shell_m2_tap_drill_mm), 1.00)
        keeper_tap_drill = mjf_spec.keeper_m2_tap_drill_mm or mjf_spec.shell_m2_tap_drill_mm
        self.assertGreaterEqual(0.5 * (mjf_spec.keeper_boss_od_mm - keeper_tap_drill), 0.80)
        self.assertGreaterEqual(audit["mjf_keeper_boss_bend_clearance_mm"], 0.13)
        self.assertGreaterEqual(audit["h1_h4_boss_to_switch_plate_clearance_mm"], 0.35)
        unstepped = dataclasses.replace(mjf_spec, shell_m2_boss_upper_od_mm=None, shell_m2_boss_step_z_mm=None)
        self.assertTrue(
            any("h1_h4_boss_to_switch_plate_clearance" in f for f in pad_mcad.audit_mjf_dfm(unstepped)["failures"])
        )
        oversized_keeper = dataclasses.replace(mjf_spec, keeper_boss_od_mm=6.00)
        self.assertTrue(
            any("mjf_keeper_boss_bend_clearance" in f for f in pad_mcad.audit_mjf_dfm(oversized_keeper)["failures"])
        )

        # +0.15-0.20 mm/side mating clearances over CNC nominal (tongue top lowered further for Terminal lip).
        self.assertGreaterEqual(self.spec.tongue_z_max_mm - mjf_spec.tongue_z_max_mm, 0.15)
        for label, delta in (
            ("tongue_width", 0.5 * (self.spec.tongue_width_mm - mjf_spec.tongue_width_mm)),
            ("tongue_bottom", mjf_spec.tongue_z_min_mm - self.spec.tongue_z_min_mm),
            ("diffuser_rabbet_width", 0.5 * (mjf_spec.diffuser_rabbet_width_mm - self.spec.diffuser_rabbet_width_mm)),
            ("diffuser_rabbet_depth", 0.5 * (mjf_spec.diffuser_rabbet_depth_mm - self.spec.diffuser_rabbet_depth_mm)),
            ("magnet_channel_width", 0.5 * (mjf_spec.magnet_channel_width_mm - self.spec.magnet_channel_width_mm)),
            ("magnet_channel_depth", mjf_spec.magnet_channel_depth_y_mm - self.spec.magnet_channel_depth_y_mm),
            ("pogo_cutout_width", 0.5 * (mjf_spec.pogo_cutout_width_mm - self.spec.pogo_cutout_width_mm)),
            ("usbc_overmold_width", 0.5 * (mjf_spec.rear_usbc_overmold_width_mm - self.spec.rear_usbc_overmold_width_mm)),
            ("key_well_width", 0.5 * (mjf_spec.key_well_width_mm - self.spec.key_well_width_mm)),
        ):
            self.assertGreaterEqual(delta, 0.15, msg=f"{label} MJF clearance {delta:.3f} mm < 0.15 mm")
            self.assertLessEqual(delta, 0.20, msg=f"{label} MJF clearance {delta:.3f} mm > 0.20 mm")

    @unittest.skipUnless(importlib.util.find_spec("build123d") is not None, "build123d not installed in stdlib venv")
    def test_mjf_shell_brep_distinct_exports_and_pcbway_validator_green(self) -> None:
        cnc_shell = pad_mcad.build_shell_solid(self.spec)
        mjf_shell = pad_mcad.build_shell_mjf_solid(self.spec)
        self.assertEqual(len(mjf_shell.solids()), 1)
        self.assertNotAlmostEqual(float(cnc_shell.volume), float(mjf_shell.volume), places=1)

        cnc_step = MCAD_DIR / "pcbway" / "02-cnc-aluminum-shell" / "OWO-PAD-SHL-001.step"
        mjf_dir = MCAD_DIR / "pcbway" / "05-mjf-prototype"
        mjf_step = mjf_dir / "OWO-PAD-SHL-001-MJF.step"
        mjf_stl = mjf_dir / "OWO-PAD-SHL-001-MJF.stl"
        mjf_3mf = mjf_dir / "OWO-PAD-SHL-001-MJF.3mf"
        for artifact in (mjf_step, mjf_stl, mjf_3mf):
            self.assertTrue(artifact.is_file(), msg=f"Missing Pad MJF export: {artifact}")
            self.assertGreater(artifact.stat().st_size, 1024, msg=f"Empty/tiny Pad MJF export: {artifact}")

        self.assertIn("MANIFOLD_SOLID_BREP", mjf_step.read_text(encoding="utf-8", errors="ignore"))
        self.assertNotEqual(
            hashlib.sha256(cnc_step.read_bytes()).hexdigest(),
            hashlib.sha256(mjf_step.read_bytes()).hexdigest(),
            msg="Pad MJF STEP must differ from CNC aluminum STEP",
        )
        cnc_shell_dir = MCAD_DIR / "pcbway" / "02-cnc-aluminum-shell"
        self.assertEqual(
            list(cnc_shell_dir.glob("*-MJF.stl")),
            [],
            msg="Pad 02-cnc-aluminum-shell/ must not contain duplicate *-MJF.stl meshes",
        )

        pcbway_errors: list[str] = []
        pcbway_validator.check_mjf_dir(mjf_dir, pcbway_errors)
        self.assertEqual(pcbway_errors, [], msg=f"Pad PCBWay MJF validator errors: {pcbway_errors}")

    @unittest.skipUnless(importlib.util.find_spec("build123d") is not None, "build123d not installed in stdlib venv")
    def test_mjf_dock_test_coupon_brep_zero_interference_and_mated_pair(self) -> None:
        """Verify MJF/FDM-compliant Pad coupon (OWO-PAD-COUPON-001-MJF) against keeper and Terminal MJF coupon (#178)."""
        import build123d as b3d

        mjf_spec = pad_mcad.make_mjf_pad_spec(self.spec)
        cnc_coupon = pad_mcad.build_dock_coupon_solid(self.spec)
        mjf_coupon = pad_mcad.build_dock_coupon_mjf_solid(self.spec)
        self.assertTrue(mjf_coupon.is_valid)
        self.assertEqual(len(mjf_coupon.solids()), 1)
        self.assertNotAlmostEqual(float(cnc_coupon.volume), float(mjf_coupon.volume), places=1)

        # >= 0.25 mm/side tongue-to-recess slip clearance across mated MJF coupon pair.
        term_mjf = terminal_spec.MJF_SHELL_SPEC
        slip_x = 0.5 * (term_mjf["dock_recess_width_mm"] - mjf_spec.tongue_width_mm)
        slip_z_bot = mjf_spec.tongue_z_min_mm - term_mjf["dock_recess_z_min_mm"]
        slip_z_top = term_mjf["dock_recess_z_max_mm"] - mjf_spec.tongue_z_max_mm
        for label, slip in (("X", slip_x), ("Z_bottom", slip_z_bot), ("Z_top", slip_z_top)):
            self.assertGreaterEqual(slip, 0.25 - 1e-4, msg=f"MJF coupon {label} slip {slip:.3f} mm < 0.25 mm/side")

        keeper_y_shift = round(mjf_spec.magnet_channel_y_min_mm - self.spec.magnet_channel_y_min_mm, 4)
        keeper_mjf = pad_mcad.build_keeper_solid(self.spec).moved(b3d.Pos(0.0, keeper_y_shift, 0.0))
        keeper_overlap = pad_mcad._shape_volume_mm3(mjf_coupon.intersect(keeper_mjf))
        self.assertLessEqual(
            keeper_overlap,
            1e-4,
            msg=f"OWO-PAD-COUPON-001-MJF interferes with shifted OWO-MAG-001: {keeper_overlap:.6f} mm^3",
        )

        # Mated Terminal MJF coupon <-> Pad MJF coupon B-Rep .intersect() check at nominal Y=0.00 dock plane.
        import build_terminal_mcad  # noqa: E402

        terminal_mjf_coupon = build_terminal_mcad.build_dock_test_coupon_mjf()
        pair_overlap = pad_mcad._shape_volume_mm3(mjf_coupon.intersect(terminal_mjf_coupon))
        self.assertLessEqual(
            pair_overlap,
            1e-4,
            msg=f"Mated MJF coupon pair interferes: {pair_overlap:.6f} mm^3",
        )

        coupon_dir = MCAD_DIR / "pcbway" / "06-dock-test-coupon"
        cnc_step = coupon_dir / "OWO-PAD-COUPON-001.step"
        mjf_step = coupon_dir / "OWO-PAD-COUPON-001-MJF.step"
        mjf_stl = coupon_dir / "OWO-PAD-COUPON-001-MJF.stl"
        mjf_3mf = coupon_dir / "OWO-PAD-COUPON-001-MJF.3mf"
        for artifact in (mjf_step, mjf_stl, mjf_3mf):
            self.assertTrue(artifact.is_file(), msg=f"Missing Pad MJF coupon export: {artifact}")
            self.assertGreater(artifact.stat().st_size, 1024, msg=f"Empty/tiny Pad MJF coupon export: {artifact}")
        self.assertIn("MANIFOLD_SOLID_BREP", mjf_step.read_text(encoding="utf-8", errors="ignore"))
        self.assertNotEqual(
            hashlib.sha256(cnc_step.read_bytes()).hexdigest(),
            hashlib.sha256(mjf_step.read_bytes()).hexdigest(),
            msg="Pad MJF coupon STEP must differ from CNC coupon STEP",
        )

        signoff = json.loads((MCAD_DIR / "mcad-signoff.json").read_text(encoding="utf-8"))
        self.assertIn("mjf_coupon", signoff)
        self.assertEqual(signoff["mjf_coupon"]["part_number"], "OWO-PAD-COUPON-001-MJF")
        self.assertEqual(signoff["mjf_coupon"]["step_sha256"], hashlib.sha256(mjf_step.read_bytes()).hexdigest())
        self.assertEqual(signoff["mjf_coupon"]["stl_sha256"], hashlib.sha256(mjf_stl.read_bytes()).hexdigest())
        self.assertEqual(signoff["mjf_coupon"]["threemf_sha256"], hashlib.sha256(mjf_3mf.read_bytes()).hexdigest())

    def test_mjf_and_coupon_print_notes_and_board_toml(self) -> None:
        """Verify complete PRINT-NOTES.txt in 05-mjf-prototype & 06-dock-test-coupon and canonical owo-board.toml (#178)."""
        mjf_notes = (MCAD_DIR / "pcbway" / "05-mjf-prototype" / "PRINT-NOTES.txt").read_text(encoding="utf-8")
        coupon_notes = (MCAD_DIR / "pcbway" / "06-dock-test-coupon" / "PRINT-NOTES.txt").read_text(encoding="utf-8")
        for label, notes in (("05-mjf-prototype", mjf_notes), ("06-dock-test-coupon", coupon_notes)):
            for token in (
                "GATE 1 #22 HOLD",
                "HP Multi Jet Fusion PA12",
                "94180A311",
                "3.20 mm",
                "2.70 mm",
                "0.85 mm",
                "1.85 mm",
                "1.00 mm",
            ):
                self.assertIn(token, notes, msg=f"Pad {label}/PRINT-NOTES.txt missing '{token}'")
        self.assertIn("2.40 mm", mjf_notes)
        self.assertIn("OWO-PAD-COUPON-001-MJF", coupon_notes)
        self.assertIn("0.12 mm", coupon_notes)
        self.assertIn("5.00 mm", coupon_notes)
        self.assertIn("-16.25 mm", coupon_notes)

        board_toml = (REPO_ROOT / "hardware" / "owo-board.toml").read_text(encoding="utf-8")
        self.assertIn(
            'mjf_stl = "hardware/mcad/owo-pad/pcbway/05-mjf-prototype/OWO-PAD-SHL-001-MJF.stl"',
            board_toml,
        )
        self.assertNotIn("02-cnc-aluminum-shell/OWO-PAD-SHL-001-MJF.stl", board_toml)
        self.assertIn("OWO-PAD-COUPON-001-MJF.step", board_toml)

    @unittest.skipUnless(importlib.util.find_spec("build123d") is not None, "build123d not installed in stdlib venv")
    def test_mjf_shell_brep_zero_interference_and_switch_plate_clearance(self) -> None:
        """Full OpenCASCADE B-Rep .intersect() & switch-plate radial clearance for OWO-PAD-SHL-001-MJF (#177)."""
        import build123d as b3d

        mjf_spec = pad_mcad.make_mjf_pad_spec(self.spec)
        mjf_shell = pad_mcad.build_shell_mjf_solid(self.spec)
        base = pad_mcad.build_brass_base_solid(self.spec)
        diffuser = pad_mcad.build_diffuser_solid(self.spec)
        keeper_y_shift = round(mjf_spec.magnet_channel_y_min_mm - self.spec.magnet_channel_y_min_mm, 4)
        keeper_mjf = pad_mcad.build_keeper_solid(self.spec).moved(b3d.Pos(0.0, keeper_y_shift, 0.0))
        pad_pcb = pad_mcad._prism_xy(
            self.spec.pcb_origin_world_x_mm,
            self.spec.pcb_origin_world_y_mm,
            self.spec.pcb_origin_world_x_mm + 72.00,
            self.spec.pcb_origin_world_y_mm + 34.50,
            self.spec.pcb_z_bottom_mm,
            self.spec.pcb_z_top_mm,
            1.50,
        )
        plate_step = REPO_ROOT / "hardware" / "ecad" / "owo-pad" / "switch-plate" / "OwO-Pad-Switch-Plate-1p5mm.step"
        self.assertTrue(plate_step.is_file(), msg=f"Missing Pad switch plate STEP: {plate_step}")
        plate_raw = b3d.import_step(str(plate_step))
        plate_bb = plate_raw.bounding_box()
        switch_plate = plate_raw.moved(
            b3d.Location(
                (
                    self.spec.switch_plate_origin_world_x_mm - plate_bb.min.X,
                    self.spec.switch_plate_origin_world_y_mm - plate_bb.min.Y,
                    self.spec.switch_plate_z_bottom_mm - plate_bb.min.Z,
                )
            )
        )

        for mate_name, mate_solid in (
            ("OWO-MAG-001-MJF-SHIFTED", keeper_mjf),
            ("OWO-PAD-PCB", pad_pcb),
            ("OWO-PAD-SWITCH-PLATE-1P5MM", switch_plate),
            ("OWO-PAD-BAS-001", base),
            ("OWO-PAD-DIF-001", diffuser),
        ):
            overlap = pad_mcad._shape_volume_mm3(mjf_shell.intersect(mate_solid))
            self.assertLessEqual(
                overlap,
                1e-4,
                msg=f"OWO-PAD-SHL-001-MJF interferes with {mate_name}: {overlap:.6f} mm^3",
            )

        # Verify >= 0.35 mm radial clearance between MJF H1-H4 bosses and switch plate across Z=12.40..13.90 mm.
        plate_zone_slab = pad_mcad._prism_xy(
            -self.spec.body_width_mm,
            -self.spec.body_depth_mm - 5.0,
            self.spec.body_width_mm,
            5.0,
            self.spec.switch_plate_z_bottom_mm,
            self.spec.switch_plate_z_top_mm,
        )
        mjf_plate_zone = b3d.Compound(mjf_shell.intersect(plate_zone_slab).solids())
        radial_clearance_mm = float(mjf_plate_zone.distance_to(switch_plate))
        self.assertGreaterEqual(
            radial_clearance_mm,
            0.35 - 1e-4,
            msg=f"Pad MJF shell radial clearance to 1.5 mm FR-4 switch plate is {radial_clearance_mm:.4f} mm < 0.35 mm",
        )

    @unittest.skipUnless(importlib.util.find_spec("build123d") is not None, "build123d not installed in stdlib venv")
    def test_terminal_and_pad_shared_keeper_owo_mag_001_geometric_parity(self) -> None:
        """Cross-assembly parity (#132): Terminal and Pad OWO-MAG-001 keepers are 100% identical solids."""
        import build123d as b3d
        import build_terminal_mcad as terminal_mcad

        term_keeper = terminal_mcad.build_steel_keeper()
        pad_keeper = pad_mcad.build_keeper_solid(self.spec)

        # Rotate Terminal keeper 180 deg around Z so its front face (-Y -> +Y) matches Pad's front face,
        # then translate Y so front contact faces coincide (y_pad_front vs -y_term_front).
        y_shift = self.spec.keeper_y_max_mm + terminal_spec.KEEPER_FRONT_Y_MM
        term_aligned = (b3d.Pos(0.0, y_shift, 0.0) * b3d.Rot(0.0, 0.0, 180.0) * term_keeper)

        t_bb = term_aligned.bounding_box()
        p_bb = pad_keeper.bounding_box()
        for axis, expected_size in (("X", 45.00), ("Y", 7.50), ("Z", 7.90)):
            t_size = getattr(t_bb.size, axis)
            p_size = getattr(p_bb.size, axis)
            self.assertAlmostEqual(t_size, expected_size, delta=0.005, msg=f"Terminal keeper {axis} size mismatch")
            self.assertAlmostEqual(p_size, expected_size, delta=0.005, msg=f"Pad keeper {axis} size mismatch")
            self.assertAlmostEqual(t_size, p_size, delta=0.005, msg=f"Keeper {axis} size parity mismatch")

        t_vol_mm3 = float(term_aligned.volume)
        p_vol_mm3 = float(pad_keeper.volume)
        self.assertAlmostEqual(t_vol_mm3, p_vol_mm3, delta=0.01, msg="Keeper volume parity mismatch")

        diff_term_minus_pad = pad_mcad._shape_volume_mm3(term_aligned - pad_keeper)
        diff_pad_minus_term = pad_mcad._shape_volume_mm3(pad_keeper - term_aligned)
        self.assertLess(
            diff_term_minus_pad,
            1e-4,
            msg=f"(term_aligned - pad_keeper) volume = {diff_term_minus_pad:.6f} mm^3 != 0",
        )
        self.assertLess(
            diff_pad_minus_term,
            1e-4,
            msg=f"(pad_keeper - term_aligned) volume = {diff_pad_minus_term:.6f} mm^3 != 0",
        )

        # Flat-pattern DXF and local-datum DRAWING-NOTES.txt must be byte-identical shared SKUs.
        term_keeper_dir = REPO_ROOT / "hardware" / "mcad" / "owo-terminal" / "pcbway" / "05-steel-keeper"
        pad_keeper_dir = REPO_ROOT / "hardware" / "mcad" / "owo-pad" / "pcbway" / "05-steel-keeper"
        for filename in ("OWO-MAG-001-flat.dxf", "DRAWING-NOTES.txt"):
            term_file = term_keeper_dir / filename
            pad_file = pad_keeper_dir / filename
            self.assertTrue(term_file.is_file(), msg=f"Missing Terminal keeper file: {term_file}")
            self.assertTrue(pad_file.is_file(), msg=f"Missing Pad keeper file: {pad_file}")
            self.assertEqual(
                term_file.read_bytes(),
                pad_file.read_bytes(),
                msg=f"Terminal and Pad {filename} must be byte-for-byte identical shared SKUs",
            )
        notes_text = (pad_keeper_dir / "DRAWING-NOTES.txt").read_text(encoding="utf-8")
        self.assertIn("4.75 mm from OML", notes_text)
        self.assertIn("K=0.42", notes_text)
        self.assertNotIn("Y = 8.75", notes_text)
        self.assertNotIn("Y = 9.37", notes_text)

    def test_issue_188_pad_diffuser_z_stops_esc_notes_and_realistic_plinth_stackup(self) -> None:
        """Regression test (#188): Pad brass Z-stops, PC axial float, >=1.00 mm PC wall, ESC/anneal/mask notes, honest plinth RSS."""
        spec = self.spec

        # 1. Controlled axial float clearance so 4x M2.0 preload never clamps through bare polycarbonate.
        self.assertGreaterEqual(spec.diffuser_axial_float_clearance_mm, 0.05 - 1e-6)
        self.assertGreaterEqual(
            0.5 * spec.diffuser_outer_width_mm - (spec.brass_z_stop_x_max_mm + spec.brass_z_stop_pc_clearance_mm),
            1.00 - 1e-6,
            msg="Pad diffuser outer PC wall around brass Z-stop relief notch must be >= 1.00 mm",
        )

        # 2. Verify all 4 brass Z-stop pads rise to Z=7.20 mm Shell rabbet ceiling with 0 interference vs diffuser/shell.
        base = pad_mcad.build_brass_base_solid(spec)
        shell = pad_mcad.build_shell_solid(spec)
        diffuser = pad_mcad.build_diffuser_solid(spec)
        self.assertLessEqual(pad_mcad._shape_volume_mm3(base.intersect(diffuser)), 1e-4)
        self.assertLessEqual(pad_mcad._shape_volume_mm3(shell.intersect(diffuser)), 1e-4)
        self.assertLessEqual(pad_mcad._shape_volume_mm3(shell.intersect(base)), 1e-4)

        rabbet_ceiling_z = spec.z_diffuser_top_mm + spec.diffuser_rabbet_height_mm
        for hole_x, hole_y in spec.mounting_holes_world_xy_mm:
            if hole_x < 0.0:
                x0, x1 = -spec.brass_z_stop_x_max_mm, -spec.brass_z_stop_x_min_mm
            else:
                x0, x1 = spec.brass_z_stop_x_min_mm, spec.brass_z_stop_x_max_mm
            probe = pad_mcad._prism_xy(
                x0 + 0.05,
                hole_y - 0.5 * spec.brass_z_stop_length_y_mm + 0.05,
                x1 - 0.05,
                hole_y + 0.5 * spec.brass_z_stop_length_y_mm - 0.05,
                rabbet_ceiling_z - 0.10,
                rabbet_ceiling_z - 0.01,
            )
            self.assertGreater(
                pad_mcad._shape_volume_mm3(base.intersect(probe)),
                0.05,
                msg=f"Missing Pad brass Z-stop pad near ({hole_x}, {hole_y})",
            )
            self.assertLessEqual(
                pad_mcad._shape_volume_mm3(diffuser.intersect(probe)),
                1e-4,
                msg=f"Pad diffuser interferes with brass Z-stop near ({hole_x}, {hole_y})",
            )

        # 3. Honest unpaired vs paired same-lot COTS silicone + CNC PC plinth stackup (#188/#304).
        stackups = pad_mcad.compute_tolerance_stackups(spec)
        self.assertGreaterEqual(stackups["plinth_z4p5_relative_rss_mm"], 0.18)
        self.assertLessEqual(stackups["plinth_z4p5_relative_rss_mm"], 0.28)
        self.assertGreaterEqual(stackups["plinth_z6p7_relative_rss_mm"], 0.19)
        self.assertLessEqual(stackups["plinth_z6p7_relative_rss_mm"], 0.28)
        self.assertLess(stackups["plinth_z4p5_paired_same_lot_relative_rss_mm"], 0.10)
        self.assertLess(stackups["plinth_z6p7_paired_same_lot_relative_rss_mm"], 0.12)

        # 4. Pad FAB-NOTES-CNC.txt & 04-diffuser-rim/DRAWING-NOTES.txt mandate ESC ban, 120 C anneal, & Z-face masking.
        pad_mcad_dir = REPO_ROOT / "hardware" / "mcad" / "owo-pad"
        fab_notes = (pad_mcad_dir / "FAB-NOTES-CNC.txt").read_text(encoding="utf-8")
        dif_notes_path = pad_mcad_dir / "pcbway" / "04-diffuser-rim" / "DRAWING-NOTES.txt"
        self.assertTrue(dif_notes_path.is_file(), msg=f"Missing {dif_notes_path}")
        dif_notes = dif_notes_path.read_text(encoding="utf-8")
        for label, text in (("FAB-NOTES-CNC.txt", fab_notes), ("04-diffuser-rim/DRAWING-NOTES.txt", dif_notes)):
            for token in ("Loctite", "120", "anneal", "Mask", "Z-stop"):
                self.assertIn(token.lower(), text.lower(), msg=f"Pad {label} missing '{token}'")

    def test_issue_176_pad_cots_cut_templates_and_foot_notes(self) -> None:
        """Regression (#176): Pad 07-cots-cut-templates DXFs & same-sheet-lot / anti-rock / EVT screw-access notes."""
        pad_mcad_dir = REPO_ROOT / "hardware" / "mcad" / "owo-pad"
        cots_dir = pad_mcad_dir / "pcbway" / "07-cots-cut-templates"
        for fname in (
            "OWO-PAD-FOOT-001-silicone-foot.dxf",
            "OWO-PAD-PORON-PRELOAD-001.dxf",
            "OWO-PAD-PORON-PLATE-001.dxf",
            "CUT-TEMPLATE-NOTES.txt",
        ):
            fpath = cots_dir / fname
            self.assertTrue(fpath.is_file() and fpath.stat().st_size > 0, msg=f"Missing/empty {fpath}")
        fab_notes = (pad_mcad_dir / "FAB-NOTES-CNC.txt").read_text(encoding="utf-8")
        for token in ("SAME-SHEET-LOT", "anti-rock", "U-notches", "OWO-PAD-FOOT-001-silicone-foot.dxf"):
            self.assertIn(token, fab_notes, msg=f"Pad FAB-NOTES-CNC.txt missing '{token}'")

    def test_issue_232_mjf_above_tongue_solid_wall_h3_esd_mask_and_pcb_diffuser_zero_clash(self) -> None:
        """Regression (#232): Pad MJF >=0.85 mm solid wall at Y=0, Z in [18.64, 19.06]; H3 ESD mask; 0.0000 mm^3 PCB-vs-Diffuser clash."""
        import build123d as b3d

        spec = pad_mcad.LOCKED_PAD_MCAD_SPEC
        mjf_spec = pad_mcad.make_mjf_pad_spec(spec)
        self.assertLessEqual(mjf_spec.magnet_front_y_mm, -0.85 + 1e-6)

        # 1. Live B-Rep wall probe across Y in [-0.85, 0.00], Z in [18.64, 19.06] + seated N52 magnet 0.0000 mm^3 clash on both MJF shell & coupon.
        mjf_shell = pad_mcad.build_shell_mjf_solid(spec)
        mjf_coupon = pad_mcad.build_dock_coupon_mjf_solid(spec)
        probe_half_w = 4.10
        probe_depth = 0.85
        probe_z0, probe_z1 = 18.64, 19.06
        expected_probe_vol = (2.0 * probe_half_w) * probe_depth * (probe_z1 - probe_z0)
        for part_name, solid in (
            ("OWO-PAD-SHL-001-MJF", mjf_shell),
            ("OWO-PAD-COUPON-001-MJF", mjf_coupon),
        ):
            for mag_x in (-spec.magnet_center_x_mm, spec.magnet_center_x_mm):
                wall_probe = pad_mcad._prism_xy(
                    mag_x - probe_half_w,
                    -probe_depth,
                    mag_x + probe_half_w,
                    0.0,
                    probe_z0,
                    probe_z1,
                    0.0,
                )
                filled_vol = pad_mcad._shape_volume_mm3(solid.intersect(wall_probe))
                self.assertAlmostEqual(
                    filled_vol,
                    expected_probe_vol,
                    delta=0.02,
                    msg=f"{part_name} has through-slot void at X={mag_x:+.2f}, Y=[-0.85,0], Z=[18.64,19.06]: {filled_vol:.4f} vs {expected_probe_vol:.4f} mm^3",
                )
                for pose_name, front_y in (
                    ("flush", mjf_spec.magnet_front_y_mm),
                    ("dp420", mjf_spec.magnet_front_y_mm - 0.06),
                ):
                    magnet_cyl = (
                        b3d.Cylinder(
                            radius=0.5 * mjf_spec.magnet_diameter_mm,
                            height=mjf_spec.magnet_thickness_mm,
                            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MAX),
                        )
                        .rotate(b3d.Axis.X, -90.0)
                        .moved(b3d.Pos(mag_x, front_y, mjf_spec.magnet_center_z_mm))
                    )
                    mag_clash = pad_mcad._shape_volume_mm3(solid.intersect(magnet_cyl))
                    self.assertLessEqual(
                        mag_clash,
                        1e-4,
                        msg=f"{part_name} clashes with {pose_name} N52 magnet at X={mag_x:+.2f}: {mag_clash:.6f} mm^3",
                    )

        # 2. Per-solid B-Rep interference check: OwO-Pad-2x1-PCB.step vs OWO-PAD-DIF-001.step == 0.0000 mm^3.
        pcb_step = REPO_ROOT / "hardware" / "ecad" / "owo-pad" / "OwO-Pad-2x1-PCB.step"
        dif_step = REPO_ROOT / "hardware" / "mcad" / "owo-pad" / "pcbway" / "04-diffuser-rim" / "OWO-PAD-DIF-001.step"
        self.assertTrue(pcb_step.is_file(), msg=f"Missing {pcb_step}")
        self.assertTrue(dif_step.is_file(), msg=f"Missing {dif_step}")
        pcb_raw = b3d.import_step(str(pcb_step))
        pcb_solids = pcb_raw.solids()
        pcb_slab = max(pcb_solids, key=lambda s: s.volume)
        slab_bb = pcb_slab.bounding_box()
        pcb_moved = pcb_raw.moved(
            b3d.Location(
                (
                    spec.pcb_origin_world_x_mm - slab_bb.min.X,
                    spec.pcb_origin_world_y_mm - slab_bb.min.Y,
                    spec.pcb_z_bottom_mm - slab_bb.min.Z,
                )
            )
        )
        dif_solid = b3d.import_step(str(dif_step))
        dif_bb = dif_solid.bounding_box()
        total_clash_mm3 = 0.0
        for s in pcb_moved.solids():
            sbb = s.bounding_box()
            if (
                sbb.max.X <= dif_bb.min.X
                or sbb.min.X >= dif_bb.max.X
                or sbb.max.Y <= dif_bb.min.Y
                or sbb.min.Y >= dif_bb.max.Y
                or sbb.max.Z <= dif_bb.min.Z
                or sbb.min.Z >= dif_bb.max.Z
            ):
                continue
            total_clash_mm3 += pad_mcad._shape_volume_mm3(s.intersect(dif_solid))
        self.assertLessEqual(
            total_clash_mm3,
            1e-4,
            msg=f"Per-solid OwO-Pad-2x1-PCB.step vs OWO-PAD-DIF-001.step clash = {total_clash_mm3:.6f} mm^3",
        )

        # 3. Bare-metal ESD grounding mask callout on Pad H3 in FAB-NOTES-CNC.txt & 2D drawing callouts.
        fab_notes = (MCAD_DIR / "FAB-NOTES-CNC.txt").read_text(encoding="utf-8")
        self.assertIn("ESD Ground Mask", fab_notes)
        self.assertIn("H3 standoff", fab_notes)
        self.assertIn("H3 boss", fab_notes)
        for part_num in ("OWO-PAD-SHL-001", "OWO-PAD-BAS-001"):
            joined = "\n".join(pad_mcad._drawing_callouts_for_part(part_num, spec)["callouts"])
            self.assertIn("ESD MASK (H3)", joined, msg=f"Missing H3 ESD mask callout in {part_num}")


if __name__ == "__main__":
    unittest.main()
