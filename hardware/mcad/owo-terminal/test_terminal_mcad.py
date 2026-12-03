#!/usr/bin/env python3
"""TDD geometry, 3-axis CNC DFM, tolerance stackup & Fusion script tests for OwO Terminal S1-Audio (V3).

Verifies GitHub issue #8 deliverables against:
  - ADR-0011 (78.0 x 67.0 x 50.0 mm V3 envelope, coplanar Z = 4.5-6.7 mm plinth,
    35.0 deg AMOLED ramp, Path B stepped pocket, rear micro-dot grille & CES-693118)
  - ADR-0012 (5-pin Mill-Max 829-22-005 at Z_pogo = 10.17 mm CL / 11.44 mm insulator top,
    zero Hall trigger magnet pocket, widened 16.6 mm steel keeper U-notch)
  - #7 OwO Terminal V3 PCB mounting holes (H1..H4), USB-C (J1/J2), pogo (J3), RF keepout
  - #11 OwO Pad front/rear mating dock interface (48.0x9.6x1.0 mm recess vs 47.8x9.4x0.95 mm tongue)
  - 3-axis CNC zero-undercut rules, Gate 1 #22 HOLD banners, and mock Fusion API execution.
"""

from __future__ import annotations

import ast
import json
import math
import pathlib
import sys
import tempfile
import unittest

MCAD_DIR = pathlib.Path(__file__).resolve().parent
if str(MCAD_DIR) not in sys.path:
    sys.path.insert(0, str(MCAD_DIR))

import build_terminal_mcad  # noqa: E402
import terminal_mcad_spec as spec  # noqa: E402


class TestLockedEnvelopeAndPlinthDatums(unittest.TestCase):
    """Verify ADR-0011 outer envelope, 35 deg ramp, flank ribs, and Z=0-6.7 mm coplanar plinth."""

    def test_outer_envelope_matches_adr0011(self) -> None:
        self.assertAlmostEqual(spec.TERMINAL_WIDTH_MM, 78.00, places=3)
        self.assertAlmostEqual(spec.TERMINAL_DEPTH_MM, 67.00, places=3)
        self.assertAlmostEqual(spec.TERMINAL_HEIGHT_MM, 50.00, places=3)
        self.assertAlmostEqual(spec.FRONT_DOCK_WALL_HEIGHT_MM, 20.00, places=3)
        self.assertAlmostEqual(spec.DISPLAY_RAMP_ANGLE_DEG, 35.00, places=3)
        self.assertAlmostEqual(spec.DISPLAY_RAMP_RISE_MM, 30.00, places=3)
        self.assertAlmostEqual(spec.DISPLAY_RAMP_RUN_MM, 42.8444, places=3)
        self.assertAlmostEqual(spec.TOP_CROWN_FLAT_DEPTH_MM, 24.1556, places=3)
        self.assertAlmostEqual(spec.DISPLAY_RAMP_SLOPE_LENGTH_MM, 52.3036, places=3)

    def test_coplanar_plinth_stack_matches_owo_pad(self) -> None:
        self.assertAlmostEqual(spec.DESK_PLANE_Z_MM, 0.00, places=3)
        self.assertAlmostEqual(spec.SILICONE_DESK_GAP_MM, 1.00, places=3)
        self.assertAlmostEqual(spec.BRASS_SKIRT_BOTTOM_Z_MM, 1.00, places=3)
        self.assertAlmostEqual(spec.BRASS_SKIRT_TOP_Z_MM, 4.50, places=3)
        self.assertAlmostEqual(spec.BRASS_SKIRT_HEIGHT_MM, 3.50, places=3)
        self.assertAlmostEqual(spec.DIFFUSER_BOTTOM_Z_MM, 4.50, places=3)
        self.assertAlmostEqual(spec.DIFFUSER_TOP_Z_MM, 6.70, places=3)
        self.assertAlmostEqual(spec.DIFFUSER_HEIGHT_MM, 2.20, places=3)
        self.assertAlmostEqual(spec.DIFFUSER_INSET_MM, 0.60, places=3)
        self.assertAlmostEqual(spec.DIFFUSER_OUTER_WIDTH_MM, 76.80, places=3)
        self.assertAlmostEqual(spec.DIFFUSER_OUTER_DEPTH_MM, 65.80, places=3)
        self.assertGreaterEqual(spec.DIFFUSER_THERMAL_RADIAL_CLEARANCE_MM, 0.15)

    def test_flank_ribs_keep_safe_remaining_wall(self) -> None:
        self.assertEqual(len(spec.FLANK_RIB_Z_LEVELS_MM), 6)
        remaining_wall = spec.SHELL_SIDE_WALL_THICKNESS_MM - spec.FLANK_RIB_DEPTH_MM
        self.assertGreaterEqual(remaining_wall, 1.35)
        for z_level in spec.FLANK_RIB_Z_LEVELS_MM:
            y_front, y_back = spec.compute_flank_rib_y_span(z_level)
            self.assertGreater(y_back - y_front, 12.0)
            self.assertLess(y_back, spec.TERMINAL_DEPTH_MM - 3.0)

    def test_brass_base_mandatory_relief_pockets(self) -> None:
        # 1. -X ESP32-S3 RF relief pocket (14.4 x 28.0 mm, Z <= 3.50 mm)
        self.assertAlmostEqual(spec.BRASS_RF_POCKET_WIDTH_MM, 14.40, places=3)
        self.assertAlmostEqual(spec.BRASS_RF_POCKET_DEPTH_MM, 28.00, places=3)
        self.assertLessEqual(spec.BRASS_RF_POCKET_FLOOR_Z_MM, 3.50)
        rf_air_gap = spec.PCB_Z_BOTTOM_MM - spec.BRASS_RF_POCKET_FLOOR_Z_MM
        self.assertAlmostEqual(rf_air_gap, 3.80, places=3)
        # Must fully cover #7 PCB -X 9.5 x 23.0 mm antenna keepout in world coordinates
        pcb_rf_x_min = spec.PCB_WORLD_X_MIN_MM + spec.PCB_RF_KEEPOUT_LOCAL_BOUNDS_MM[0]
        pcb_rf_x_max = spec.PCB_WORLD_X_MIN_MM + spec.PCB_RF_KEEPOUT_LOCAL_BOUNDS_MM[2]
        pcb_rf_y_min = spec.PCB_WORLD_Y_ORIGIN_MM + spec.PCB_RF_KEEPOUT_LOCAL_BOUNDS_MM[1]
        pcb_rf_y_max = spec.PCB_WORLD_Y_ORIGIN_MM + spec.PCB_RF_KEEPOUT_LOCAL_BOUNDS_MM[3]
        self.assertLessEqual(spec.BRASS_RF_POCKET_X_MIN_MM, pcb_rf_x_min + 0.65)
        self.assertGreaterEqual(spec.BRASS_RF_POCKET_X_MAX_MM, pcb_rf_x_max + 2.0)
        self.assertLessEqual(spec.BRASS_RF_POCKET_Y_MIN_MM, pcb_rf_y_min)
        self.assertGreaterEqual(spec.BRASS_RF_POCKET_Y_MAX_MM, pcb_rf_y_max)

        # 2. Front 5-pin Mill-Max 829 tail relief pocket (Z <= 4.20 mm)
        self.assertLessEqual(spec.BRASS_POGO_POCKET_FLOOR_Z_MM, 4.20)
        self.assertGreaterEqual(spec.BRASS_POGO_POCKET_WIDTH_MM, spec.POGO_CONNECTOR_WIDTH_MM + 4.0)
        tail_clearance = spec.POGO_TAIL_TIP_Z_MM - spec.BRASS_POGO_POCKET_FLOOR_Z_MM
        self.assertAlmostEqual(tail_clearance, 1.47, places=2)
        self.assertGreaterEqual(tail_clearance, 1.40)


class TestFrontFivePinMagneticDockAndPadInterface(unittest.TestCase):
    """Verify ADR-0012 5-pin pogo cutout, notched alignment recess, blind magnet channels & steel keeper."""

    def test_five_pin_pogo_cutout_centered_on_true_contact_z(self) -> None:
        self.assertAlmostEqual(spec.PCB_Z_BOTTOM_MM, 7.30, places=3)
        self.assertAlmostEqual(spec.PCB_Z_TOP_MM, 8.90, places=3)
        self.assertAlmostEqual(spec.POGO_CONTACT_CENTERLINE_Z_MM, 10.17, places=3)
        self.assertAlmostEqual(spec.POGO_INSULATOR_TOP_Z_MM, 11.44, places=3)
        self.assertAlmostEqual(spec.POGO_CUTOUT_WIDTH_MM, 13.80, places=3)
        self.assertAlmostEqual(spec.POGO_CUTOUT_Z_MIN_MM, 8.70, places=3)
        self.assertAlmostEqual(spec.POGO_CUTOUT_Z_MAX_MM, 11.70, places=3)
        # Pogo cutout clears full 12.70 mm wide x [8.90..11.44] mm insulator body
        self.assertGreater(spec.POGO_CUTOUT_WIDTH_MM, spec.POGO_CONNECTOR_WIDTH_MM + 0.80)
        self.assertLess(spec.POGO_CUTOUT_Z_MIN_MM, spec.PCB_Z_TOP_MM)
        self.assertGreater(spec.POGO_CUTOUT_Z_MAX_MM, spec.POGO_INSULATOR_TOP_Z_MM)

    def test_alignment_recess_matches_pad_and_notches_clear_of_pogo(self) -> None:
        self.assertAlmostEqual(spec.DOCK_RECESS_WIDTH_MM, 48.00, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_HEIGHT_MM, 9.60, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_DEPTH_MM, 1.00, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_Z_MIN_MM, 9.70, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_Z_MAX_MM, 19.30, places=3)
        # Axial relief vs #11 OwO Pad 47.80 x 9.40 x 0.95 mm tongue
        self.assertAlmostEqual(spec.DOCK_RECESS_WIDTH_MM - spec.PAD_TONGUE_WIDTH_MM, 0.20, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_HEIGHT_MM - spec.PAD_TONGUE_HEIGHT_MM, 0.20, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_DEPTH_MM - spec.PAD_TONGUE_PROTRUSION_MM, 0.05, places=3)
        # Explicit central notch around X in [-7.20, +7.20] so recess lip never clips pogo cutout
        self.assertAlmostEqual(spec.DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM, 7.20, places=3)
        self.assertGreater(
            spec.DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM,
            spec.POGO_CUTOUT_WIDTH_MM * 0.5,
        )
        self.assertLessEqual(spec.DOCK_RECESS_POGO_NOTCH_Z_MIN_MM, spec.POGO_CUTOUT_Z_MIN_MM)

    def test_captive_blind_magnet_channels_and_zero_hall_pocket(self) -> None:
        self.assertAlmostEqual(spec.MAGNET_X_OFFSET_MM, 16.50, places=3)
        self.assertAlmostEqual(spec.MAGNET_Z_CENTER_MM, 14.80, places=3)
        self.assertAlmostEqual(spec.MAGNET_DIAMETER_MM, 8.00, places=3)
        self.assertAlmostEqual(spec.MAGNET_THICKNESS_MM, 3.00, places=3)
        self.assertAlmostEqual(spec.MAGNET_FRONT_SKIN_MM, 0.50, places=3)
        self.assertAlmostEqual(spec.MAGNET_CHANNEL_WIDTH_MM, 8.16, places=3)
        self.assertAlmostEqual(spec.MAGNET_CHANNEL_DEPTH_MM, 3.12, places=3)
        self.assertAlmostEqual(spec.MAGNET_CHANNEL_TOP_Z_MM, 18.88, places=3)
        # Solid aluminum roof above channel & web between magnet channel and pogo notch
        roof = spec.FRONT_DOCK_WALL_HEIGHT_MM - spec.MAGNET_CHANNEL_TOP_Z_MM
        self.assertAlmostEqual(roof, 1.12, places=3)
        inner_mag_channel_x = spec.MAGNET_X_OFFSET_MM - spec.MAGNET_CHANNEL_WIDTH_MM * 0.5
        web_to_pogo_notch = inner_mag_channel_x - spec.DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM
        self.assertGreaterEqual(web_to_pogo_notch, 3.70)
        # ADR-0012 explicitly forbids any Hall trigger magnet pocket
        self.assertFalse(spec.HAS_HALL_TRIGGER_MAGNET_POCKET)

    def test_steel_keeper_geometry_and_slope_clearance(self) -> None:
        self.assertAlmostEqual(spec.KEEPER_THICKNESS_MM, 1.00, places=3)
        self.assertAlmostEqual(spec.KEEPER_INNER_BEND_RADIUS_MM, 1.00, places=3)
        self.assertAlmostEqual(spec.KEEPER_WIDTH_MM, 46.00, places=3)
        self.assertAlmostEqual(spec.KEEPER_HEIGHT_MM, 9.20, places=3)
        self.assertAlmostEqual(spec.KEEPER_FLANGE_DEPTH_MM, 6.50, places=3)
        self.assertGreaterEqual(spec.KEEPER_POGO_NOTCH_WIDTH_MM, 16.60)
        self.assertEqual(spec.KEEPER_SCREW_X_COORDS_MM, (-11.00, +11.00))
        self.assertAlmostEqual(spec.KEEPER_SCREW_Y_MM, 8.80, places=3)
        inner_slope_z = spec.inner_ramp_z_at_y(spec.KEEPER_FRONT_Y_MM)
        self.assertGreater(inner_slope_z - spec.KEEPER_TOP_Z_MM, 0.40)
        self.assertLess(spec.KEEPER_BOTTOM_Z_MM, spec.MAGNET_Z_CENTER_MM - spec.MAGNET_DIAMETER_MM * 0.5)
        self.assertGreater(spec.KEEPER_TOP_Z_MM, spec.MAGNET_Z_CENTER_MM + spec.MAGNET_DIAMETER_MM * 0.5)
        keeper_bend_end_y = spec.KEEPER_FRONT_Y_MM + spec.KEEPER_THICKNESS_MM + spec.KEEPER_INNER_BEND_RADIUS_MM
        keeper_boss_front_y = spec.KEEPER_SCREW_Y_MM - spec.KEEPER_BOSS_OD_MM * 0.5
        self.assertGreaterEqual(keeper_boss_front_y - keeper_bend_end_y, 0.15)
        # Verify sloped ramp-trim of H1/H2 & Keeper bosses clears Tier-2 AMOLED & merges into ceiling
        self.assertGreaterEqual(
            spec.BOSS_RAMP_TRIM_NORMAL_DEPTH_MM - spec.DISPLAY_INNER_CRADLE_DEPTH_MM, 0.45
        )
        for center_y, radius in (
            (spec.PCB_MOUNTING_HOLES_WORLD_XY_MM[0][1], spec.SHELL_M25_BOSS_OD_MM * 0.5),
            (spec.KEEPER_SCREW_Y_MM, spec.KEEPER_BOSS_OD_MM * 0.5),
        ):
            for edge_y in (center_y - radius, center_y + radius):
                self.assertGreaterEqual(
                    spec.boss_ramp_trim_z_at_y(edge_y) - spec.inner_ramp_z_at_y(edge_y), 0.70
                )
                self.assertLess(spec.boss_ramp_trim_z_at_y(edge_y), spec.outer_ramp_z_at_y(edge_y) - 2.50)


class TestDisplayPocketRearAudioAndPcbParity(unittest.TestCase):
    """Verify Path B AMOLED pocket, rear micro-dot grille, CES-693118 clearances & #7 PCB parity."""

    def test_path_b_stepped_amoled_pocket_and_flushness(self) -> None:
        self.assertAlmostEqual(spec.DISPLAY_OUTER_POCKET_WIDTH_MM, 54.16, places=3)
        self.assertAlmostEqual(spec.DISPLAY_OUTER_POCKET_HEIGHT_MM, 41.32, places=3)
        self.assertAlmostEqual(spec.DISPLAY_OUTER_POCKET_DEPTH_MM, 0.83, places=3)
        self.assertAlmostEqual(spec.DISPLAY_INNER_CRADLE_WIDTH_MM, 51.96, places=3)
        self.assertAlmostEqual(spec.DISPLAY_INNER_CRADLE_HEIGHT_MM, 39.12, places=3)
        self.assertAlmostEqual(spec.DISPLAY_INNER_CRADLE_DEPTH_MM, 2.10, places=3)
        self.assertAlmostEqual(spec.DISPLAY_PORON_THICKNESS_MM, 0.45, places=3)
        floor_remaining = spec.RAMP_NORMAL_WALL_THICKNESS_MM - spec.DISPLAY_INNER_CRADLE_DEPTH_MM
        self.assertGreaterEqual(floor_remaining, 1.20)
        stackup = spec.compute_tolerance_stackups()
        self.assertLessEqual(stackup["amoled_path_b_flushness"]["rss_mm"], 0.06)

    def test_rear_micro_dot_grille_pattern_and_ligament(self) -> None:
        holes = spec.generate_rear_grille_hole_centers()
        self.assertGreaterEqual(len(holes), 180)
        self.assertLessEqual(len(holes), 260)
        min_x, max_x = spec.REAR_GRILLE_X_SPAN_MM
        min_z, max_z = spec.REAR_GRILLE_Z_SPAN_MM
        r = spec.REAR_GRILLE_HOLE_DIAMETER_MM * 0.5
        for hx, hz in holes:
            self.assertGreaterEqual(hx - r, min_x - 1e-6)
            self.assertLessEqual(hx + r, max_x + 1e-6)
            self.assertGreaterEqual(hz - r, min_z - 1e-6)
            self.assertLessEqual(hz + r, max_z + 1e-6)
        # Minimum center-to-center distance >= 2.20 mm -> ligament >= 0.70 mm
        min_dist = min(
            math.hypot(holes[i][0] - holes[j][0], holes[i][1] - holes[j][1])
            for i in range(len(holes))
            for j in range(i + 1, len(holes))
        )
        self.assertGreaterEqual(min_dist, spec.REAR_GRILLE_HEX_PITCH_MM - 1e-4)
        self.assertGreaterEqual(min_dist - spec.REAR_GRILLE_HOLE_DIAMETER_MM, 0.69)

    def test_rear_speaker_clearances_all_positive(self) -> None:
        clearances = spec.compute_rear_speaker_clearances()
        self.assertGreaterEqual(clearances["normal_to_inner_ramp_mm"], 2.00)
        self.assertGreaterEqual(clearances["to_inner_ceiling_mm"], 1.50)
        self.assertGreaterEqual(clearances["side_x_per_side_mm"], 1.50)
        self.assertGreaterEqual(clearances["above_usbc_overmold_portal_mm"], 0.40)
        self.assertGreaterEqual(clearances["above_mated_jst_gh_mm"], 1.25)

    def test_pcb_h1_h4_and_rear_usbc_parity_with_issue_7(self) -> None:
        self.assertAlmostEqual(spec.PCB_WORLD_Y_ORIGIN_MM, 4.68, places=3)
        self.assertAlmostEqual(spec.POGO_PTH_WORLD_Y_MM, 9.730, places=3)
        expected_world_holes = (
            (-30.50, 8.68),
            (+30.50, 8.68),
            (-30.50, 48.68),
            (+30.50, 48.68),
        )
        self.assertEqual(spec.PCB_MOUNTING_HOLES_WORLD_XY_MM, expected_world_holes)
        for (lx, ly), (wx, wy) in zip(spec.PCB_H1_H4_LOCAL_XY_MM, expected_world_holes):
            self.assertAlmostEqual(lx - spec.PCB_WIDTH_MM * 0.5, wx, places=3)
            self.assertAlmostEqual(ly + spec.PCB_WORLD_Y_ORIGIN_MM, wy, places=3)
        # Front-cheek Ø2.0 mm locating dowels sit inside solid Y=0..4.62 front dock wall (zero undercut)
        self.assertEqual(len(spec.SHELL_TO_BASE_DOWEL_XY_MM), 2)
        for dx, dy in spec.SHELL_TO_BASE_DOWEL_XY_MM:
            self.assertLess(dy, spec.PCB_WORLD_Y_ORIGIN_MM - 1.0)
            self.assertGreater(abs(dx), spec.PCB_WIDTH_MM * 0.5)
        # Rear dual USB-C coordinates match true GCT USB4105-GF-A centerline Z = 10.63 mm
        self.assertEqual(spec.REAR_USBC_X_OFFSETS_MM, (-14.00, +14.00))
        self.assertAlmostEqual(spec.REAR_USBC_Z_CENTER_MM, 10.63, places=3)
        self.assertGreaterEqual(spec.REAR_USBC_PORTAL_WIDTH_MM, 13.80)
        self.assertGreaterEqual(spec.REAR_USBC_PORTAL_HEIGHT_MM, 6.80)
        # Split open-top Brass Base rear USB-C cradles clear PCB rear edge, Diffuser lip, and D5 LED at X=0
        self.assertGreater(spec.BRASS_USBC_CRADLE_Y_MIN_MM, spec.PCB_WORLD_Y_MAX_MM)
        self.assertLess(spec.BRASS_USBC_CRADLE_Y_MAX_MM, spec.BRASS_DIFFUSER_LIP_Y_MAX_MM)
        self.assertGreater(abs(spec.REAR_USBC_X_OFFSETS_MM[0]) - spec.BRASS_USBC_CRADLE_OUTER_HALF_W_MM, 4.50)
        # Lowered brass ballast Z = 5.20 mm clears USB4105 stakes (Z = 6.35 mm) by >= 1.10 mm
        self.assertLessEqual(spec.BRASS_BALLAST_TOP_Z_MM, 5.25)
        # Positive 0.50 mm Brass Base centering lip provides exact 0.15 mm/side Diffuser CTE slip
        self.assertAlmostEqual(
            (spec.DIFFUSER_INNER_WIDTH_MM - spec.BRASS_DIFFUSER_LIP_WIDTH_MM) * 0.5,
            spec.DIFFUSER_THERMAL_RADIAL_CLEARANCE_MM,
            places=3,
        )


class TestDfmToleranceStackupsAndCoupon(unittest.TestCase):
    """Verify 3-axis CNC DFM checks, RSS/WC stackups, mass budget & Dock Test Coupon."""

    def test_all_tolerance_stackups_pass(self) -> None:
        stackups = spec.compute_tolerance_stackups()
        self.assertLessEqual(stackups["light_bar_z450_step"]["relative_rss_mm"], 0.12)
        self.assertLessEqual(stackups["light_bar_z670_step"]["relative_rss_mm"], 0.12)
        self.assertLessEqual(stackups["pogo_radial_alignment"]["wc_mm"], 0.381)
        self.assertLessEqual(stackups["pogo_radial_alignment"]["rss_mm"], 0.20)
        self.assertGreaterEqual(stackups["pogo_axial_compression"]["rss_min_mm"], 0.25)
        self.assertLessEqual(stackups["pogo_axial_compression"]["rss_max_mm"], 1.25)
        self.assertGreater(stackups["pogo_axial_compression"]["wc_min_mm"], 0.15)
        self.assertLess(stackups["pogo_axial_compression"]["wc_max_mm"], 1.397)

    def test_3axis_dfm_audit_passes_with_zero_undercuts(self) -> None:
        dfm = spec.run_3axis_dfm_audit()
        self.assertTrue(dfm["all_passed"], msg=f"DFM failures: {dfm['failures']}")
        self.assertEqual(dfm["undercut_count"], 0)
        self.assertEqual(dfm["failures"], [])

    def test_dock_test_coupon_matches_production_datums(self) -> None:
        coupon = spec.DOCK_TEST_COUPON_SPEC
        self.assertAlmostEqual(coupon["width_mm"], 54.00, places=3)
        self.assertAlmostEqual(coupon["depth_mm"], 22.00, places=3)
        self.assertAlmostEqual(coupon["height_mm"], 22.00, places=3)
        self.assertAlmostEqual(coupon["z_min_mm"], spec.DIFFUSER_TOP_Z_MM, places=3)
        coupon_bay_width = coupon["width_mm"] - 2.0 * coupon["wall_thickness_mm"]
        self.assertGreaterEqual(coupon_bay_width - spec.KEEPER_WIDTH_MM, 2.00)
        stackups = spec.compute_tolerance_stackups()
        self.assertAlmostEqual(stackups["pogo_axial_compression"]["nominal_compression_mm"], 0.699, places=3)

    def test_invalid_inputs_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            spec.inner_ramp_z_at_y(-1.0)
        with self.assertRaises(ValueError):
            spec.inner_ramp_z_at_y(spec.TERMINAL_DEPTH_MM + 5.0)
        with self.assertRaises(ValueError):
            spec.compute_flank_rib_y_span(2.0)


class _FakePoint3D:
    def __init__(self, x: float, y: float, z: float) -> None:
        self.x, self.y, self.z = x, y, z


class _FakeValueInput:
    def __init__(self, value: object) -> None:
        self.value = value


class _FakeBoundingBox:
    def __init__(self) -> None:
        self.minPoint = _FakePoint3D(-3.9, 0.0, 0.0)
        self.maxPoint = _FakePoint3D(3.9, 6.7, 5.0)


class _FakePhysProps:
    mass = 0.250
    volume = 40.0
    area = 120.0


class _FakeBody:
    def __init__(self, name: str) -> None:
        self.name = name
        self.boundingBox = _FakeBoundingBox()
        self.physicalProperties = _FakePhysProps()
        self.material = None


class _FakeExtrudeFeature:
    def __init__(self, name: str, body: _FakeBody) -> None:
        self.name = name
        self.bodies = _FakeCollection([body])


class _FakeCollection:
    def __init__(self, items: list | None = None) -> None:
        self._items = list(items) if items else []

    @property
    def count(self) -> int:
        return len(self._items)

    def item(self, idx: int) -> object:
        return self._items[idx]

    def add(self, obj: object) -> None:
        self._items.append(obj)

    def __iter__(self):
        return iter(self._items)

    def __len__(self) -> int:
        return len(self._items)


class _FakeSketchCurves:
    def __init__(self) -> None:
        self.sketchLines = self
        self.sketchCircles = self
        self.sketchArcs = self
        self.lines: list = []

    def addByTwoPoints(self, p1, p2):
        line = ("line", p1, p2)
        self.lines.append(line)
        return line

    def addTwoPointRectangle(self, p1, p2):
        rect = [("rect", p1, p2)]
        self.lines.extend(rect)
        return rect

    def addByCenterRadius(self, center, radius):
        circle = ("circle", center, radius)
        self.lines.append(circle)
        return circle

    def addByCenterStartSweep(self, center, start, sweep):
        arc = ("arc", center, start, sweep)
        self.lines.append(arc)
        return arc

    def addByThreePoints(self, start, mid, end):
        arc = ("arc3", start, mid, end)
        self.lines.append(arc)
        return arc


class _FakeSketch:
    def __init__(self, name: str) -> None:
        self.name = name
        self.sketchCurves = _FakeSketchCurves()
        self.profiles = _FakeCollection([object()])
        self.isComputeDeferred = False

    def modelToSketchSpace(self, pt: _FakePoint3D) -> _FakePoint3D:
        return pt

    def addCenterToCenterSlot(self, p1, p2, width):
        self.sketchCurves.lines.append(("slot", p1, p2, width))
        return []


class _FakeSketches:
    def __init__(self) -> None:
        self.items: list[_FakeSketch] = []

    def add(self, plane) -> _FakeSketch:
        sk = _FakeSketch(f"Sketch_{len(self.items)}")
        self.items.append(sk)
        return sk


class _FakePlaneInput:
    def setByOffset(self, plane, offset):
        return True

    def setByAngle(self, line, angle, plane):
        return True


class _FakeConstructionPlanes:
    def createInput(self):
        return _FakePlaneInput()

    def add(self, inp):
        return object()


class _FakeExtrudeInput:
    def __init__(self, profile, op) -> None:
        self.profile = profile
        self.operation = op
        self.participantBodies: list = []

    def setOneSideExtent(self, extent, direction):
        return True

    def setTwoSidesExtent(self, ext1, ext2):
        return True

    def setSymmetricExtent(self, dist, is_full):
        return True


class _FakeExtrudeFeatures:
    def __init__(self, bodies: _FakeCollection) -> None:
        self._bodies = bodies
        self.calls: list[str] = []

    def createInput(self, profile, op):
        return _FakeExtrudeInput(profile, op)

    def add(self, inp):
        if inp.operation == "NEW_BODY":
            body = _FakeBody(f"Body_{self._bodies.count}")
            self._bodies.add(body)
        else:
            body = self._bodies.item(0) if self._bodies.count else _FakeBody("Body_0")
        self.calls.append(str(inp.operation))
        return _FakeExtrudeFeature("Extrude", body)


class _FakeCombineInput:
    def __init__(self, target_body: _FakeBody, tool_bodies: _FakeCollection) -> None:
        self.targetBody = target_body
        self.toolBodies = tool_bodies
        self.operation = None
        self.isKeepToolBodies = False


class _FakeCombineFeatures:
    def __init__(self, bodies: _FakeCollection) -> None:
        self._bodies = bodies
        self.calls: list[tuple[str, int]] = []

    def createInput(self, target_body: _FakeBody, tool_bodies: _FakeCollection) -> _FakeCombineInput:
        return _FakeCombineInput(target_body, tool_bodies)

    def add(self, combine_input: _FakeCombineInput) -> _FakeCombineInput:
        self.calls.append((str(combine_input.operation), combine_input.toolBodies.count))
        if not combine_input.isKeepToolBodies:
            remaining = [b for b in self._bodies if b not in combine_input.toolBodies]
            self._bodies._items = remaining
        return combine_input


class _FakeFeatures:
    def __init__(self, bodies: _FakeCollection) -> None:
        self.extrudeFeatures = _FakeExtrudeFeatures(bodies)
        self.combineFeatures = _FakeCombineFeatures(bodies)


class _FakeComponent:
    def __init__(self, name: str) -> None:
        self.name = name
        self.xYConstructionPlane = object()
        self.xZConstructionPlane = object()
        self.yZConstructionPlane = object()
        self.constructionPlanes = _FakeConstructionPlanes()
        self.sketches = _FakeSketches()
        self.bRepBodies = _FakeCollection()
        self.features = _FakeFeatures(self.bRepBodies)
        self.occurrences = _FakeOccurrences()


class _FakeOccurrence:
    def __init__(self, comp: _FakeComponent) -> None:
        self.component = comp


class _FakeOccurrences:
    def __init__(self) -> None:
        self._items: list[_FakeOccurrence] = []

    def addNewComponent(self, transform) -> _FakeOccurrence:
        occ = _FakeOccurrence(_FakeComponent(f"Comp_{len(self._items)}"))
        self._items.append(occ)
        return occ

    @property
    def count(self) -> int:
        return len(self._items)

    def item(self, idx: int) -> _FakeOccurrence:
        return self._items[idx]

    def __iter__(self):
        return iter(self._items)


class _FakeUserParameters:
    def __init__(self) -> None:
        self.params: dict[str, tuple[str, str]] = {}

    def itemByName(self, name: str):
        return None

    def add(self, name: str, val: _FakeValueInput, unit: str, comment: str):
        self.params[name] = (str(val.value), unit)
        return val


class _FakeExportManager:
    def __init__(self) -> None:
        self.exported_files: list[str] = []

    def createFusionArchiveExportOptions(self, filename, geometry=None):
        return ("f3d", filename)

    def createSTEPExportOptions(self, filename, geometry=None):
        return ("step", filename)

    def createSTLExportOptions(self, geometry, filename=""):
        return ("stl", filename)

    def createOBJExportOptions(self, geometry, filename=""):
        return ("obj", filename)

    def execute(self, options) -> bool:
        _, fname = options
        path = pathlib.Path(fname)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("FAKE_EXPORT_PAYLOAD\n", encoding="utf-8")
        self.exported_files.append(str(path))
        return True


class _FakeDesign:
    def __init__(self) -> None:
        self.designType = None
        self.rootComponent = _FakeComponent("OwO_Terminal_S1_Audio_V3")
        self.userParameters = _FakeUserParameters()
        self.exportManager = _FakeExportManager()

    def createInterferenceInput(self, entities):
        class _Inp:
            areCoincidentFacesIncluded = False
        return _Inp()

    def analyzeInterference(self, inp):
        return _FakeCollection([])


class _FakeFusionAPI:
    """Minimal deterministic mock of adsk.core + adsk.fusion for offline CI testing."""

    class core:
        Point3D = type("Point3D", (), {"create": staticmethod(lambda x, y, z: _FakePoint3D(x, y, z))})
        Matrix3D = type("Matrix3D", (), {"create": staticmethod(lambda: object())})
        ObjectCollection = type("ObjectCollection", (), {"create": staticmethod(lambda: _FakeCollection())})
        ValueInput = type(
            "ValueInput",
            (),
            {
                "createByReal": staticmethod(lambda v: _FakeValueInput(v)),
                "createByString": staticmethod(lambda s: _FakeValueInput(s)),
            },
        )

    class fusion:
        class DesignTypes:
            ParametricDesignType = "PARAMETRIC"

        class FeatureOperations:
            NewBodyFeatureOperation = "NEW_BODY"
            JoinFeatureOperation = "JOIN"
            CutFeatureOperation = "CUT"
            IntersectFeatureOperation = "INTERSECT"

        class ExtentDirections:
            PositiveExtentDirection = "POS"
            NegativeExtentDirection = "NEG"

        DistanceExtentDefinition = type(
            "DistanceExtentDefinition", (), {"create": staticmethod(lambda d: ("dist", d))}
        )


class TestFusionGeneratorAndManufacturingPack(unittest.TestCase):
    """Verify build_terminal_mcad.py syntax, mock Fusion execution, and CNC manufacturing pack."""

    def test_fusion_script_valid_python_and_defines_run(self) -> None:
        src = (MCAD_DIR / "build_terminal_mcad.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        top_funcs = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
        self.assertIn("run", top_funcs)
        self.assertIn("build_assembly_in_design", top_funcs)
        self.assertIn("generate_offline_manufacturing_pack", top_funcs)

    def test_mock_fusion_build_creates_all_five_components_and_exports(self) -> None:
        design = _FakeDesign()
        with tempfile.TemporaryDirectory() as tmpdir:
            summary = build_terminal_mcad.build_assembly_in_design(
                design=design,
                api=_FakeFusionAPI,
                output_dir=pathlib.Path(tmpdir),
            )
            self.assertEqual(summary["interference_count"], 0)
            self.assertEqual(summary["coupon_keeper_interference_count"], 0)
            self.assertGreaterEqual(len(design.userParameters.params), 30)
            shell_comp = design.rootComponent.occurrences.item(0).component
            # Both H1/H2 bosses and Keeper bosses must be sloped-trimmed and combined cleanly into 1 solid shell
            self.assertEqual(len(shell_comp.features.combineFeatures.calls), 2)
            self.assertEqual(shell_comp.bRepBodies.count, 1)
            comp_names = {c["part_number"] for c in summary["components"]}
            self.assertEqual(
                comp_names,
                {
                    "OWO-V3-SHL-001",
                    "OWO-V3-BAS-001",
                    "OWO-V3-DIF-001",
                    "OWO-V3-MAG-001",
                    "OWO-V3-COUPON-001",
                },
            )
            self.assertTrue(any(f.endswith(".f3d") for f in design.exportManager.exported_files))
            self.assertTrue(any(f.endswith(".step") for f in design.exportManager.exported_files))
            self.assertTrue(any(f.endswith(".stl") for f in design.exportManager.exported_files))
            self.assertTrue(any(f.endswith(".obj") for f in design.exportManager.exported_files))

    def test_build_fails_fast_on_interference_and_empty_step(self) -> None:
        class _CollisionResult:
            entityOne = type("E", (), {"name": "Shell"})()
            entityTwo = type("E", (), {"name": "Keeper"})()
            interferenceBody = type("B", (), {"volume": 0.12})()

        design = _FakeDesign()
        design.analyzeInterference = lambda inp: _FakeCollection([_CollisionResult()])  # type: ignore[method-assign]
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaisesRegex(RuntimeError, "collision"):
                build_terminal_mcad.build_assembly_in_design(
                    design=design,
                    api=_FakeFusionAPI,
                    output_dir=pathlib.Path(tmpdir),
                )

        design_empty_step = _FakeDesign()
        original_execute = design_empty_step.exportManager.execute

        def _write_empty_step(options):
            kind, fname = options
            if kind == "step":
                path = pathlib.Path(fname)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("ISO-10303-21;\nEND-ISO-10303-21;\n", encoding="utf-8")
                return True
            return original_execute(options)

        design_empty_step.exportManager.execute = _write_empty_step  # type: ignore[method-assign]
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaisesRegex(RuntimeError, "MANIFOLD_SOLID_BREP"):
                build_terminal_mcad.build_assembly_in_design(
                    design=design_empty_step,
                    api=_FakeFusionAPI,
                    output_dir=pathlib.Path(tmpdir),
                )

    def test_offline_manufacturing_pack_contains_gate1_hold_and_specs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = pathlib.Path(tmpdir)
            result = build_terminal_mcad.generate_offline_manufacturing_pack(out_dir)
            fab_notes = (out_dir / "pcbway" / "FAB-NOTES-CNC.txt").read_text(encoding="utf-8")
            report = (out_dir / "mcad-verification-report.md").read_text(encoding="utf-8")
            manifest = json.loads(
                (out_dir / "pcbway" / "pcbway-cnc-manifest.json").read_text(encoding="utf-8")
            )
            for doc in (fab_notes, report):
                self.assertIn("GATE 1 #22 HOLD", doc)
                self.assertIn("10.17 mm", doc)
                self.assertIn("48.00", doc)
                self.assertIn("CES-693118-34L200", doc)
                self.assertIn("0.83", doc)
            self.assertEqual(len(manifest["parts"]), 5)
            self.assertGreater(manifest["cost_summary_usd"]["qty_10_25_total_per_unit"], 35.0)
            self.assertLess(manifest["cost_summary_usd"]["qty_10_25_total_per_unit"], 48.0)
            self.assertTrue(result["dfm"]["all_passed"])


if __name__ == "__main__":
    unittest.main()
