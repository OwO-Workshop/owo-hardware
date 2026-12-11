#!/usr/bin/env python3
"""TDD geometry, 3-axis CNC DFM, tolerance stackup & build123d B-Rep tests for OwO Terminal S1-Audio (V3).

Verifies GitHub issue #73 (FOSS build123d port of #8) deliverables against:
  - ADR-0011 (78.0 x 67.0 x 50.0 mm V3 envelope, coplanar Z = 4.5-6.7 mm plinth,
    35.0 deg AMOLED ramp, Path B stepped pocket, rear micro-dot grille & CES-693118)
  - ADR-0012 (5-pin Mill-Max 829-22-005 at Z_pogo = 10.17 mm CL / 11.44 mm insulator top,
    zero Hall trigger magnet pocket, widened 16.6 mm steel keeper U-notch)
  - #7 OwO Terminal V3 PCB mounting holes (H1..H4), USB-C (J1/J2), pogo (J3), RF keepout
  - #11 OwO Pad front/rear mating dock interface (48.0x9.6x1.0 mm recess vs 47.8x9.4x0.95 mm tongue)
  - Frozen Rev A STEP baselines (+/-0.001 mm bbox, +/-0.5% volume/mass), OpenCASCADE B-Rep
    0-interference checks, true orthographic 2D CNC PDF drawings, SHA-256 digests, and PCBWay validation.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import math
import pathlib
import re
import sys
import tempfile
import unittest

MCAD_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = MCAD_DIR.parents[2]
if str(MCAD_DIR) not in sys.path:
    sys.path.insert(0, str(MCAD_DIR))

import build_terminal_mcad  # noqa: E402
import terminal_mcad_spec as spec  # noqa: E402

# Locked Rev A + #108/#136/#140/#181/#182/#188/#198 STEP baselines (updated after #188 brass Z-stops & PC float/U-reliefs).
REV_A_STEP_BASELINES: dict[str, dict[str, object]] = {
    "OWO-V3-SHL-001": {
        "bbox_min_mm": (-39.0, 0.0, 6.7),
        "bbox_max_mm": (39.0, 67.0, 50.0),
        "size_mm": (78.0, 67.0, 43.3),
        "volume_cm3": 31.199,
        "mass_g": 84.24,
    },
    "OWO-V3-BAS-001": {
        "bbox_min_mm": (-39.0, 0.0, 1.0),
        "bbox_max_mm": (39.0, 67.0, 14.95),
        "size_mm": (78.0, 67.0, 13.95),
        "volume_cm3": 18.849,
        "mass_g": 160.03,
    },
    "OWO-V3-DIF-001": {
        "bbox_min_mm": (-38.4, 0.6, 4.5),
        "bbox_max_mm": (38.4, 66.4, 6.62),
        "size_mm": (76.8, 65.8, 2.12),
        "volume_cm3": 1.944,
        "mass_g": 2.33,
    },
    "OWO-MAG-001": {
        "bbox_min_mm": (-22.5, 4.62, 11.3),
        "bbox_max_mm": (22.5, 12.12, 19.2),
        "size_mm": (45.0, 7.5, 7.9),
        "volume_cm3": 0.4496,
        "mass_g": 3.54,
    },
    "OWO-V3-COUPON-001": {
        "bbox_min_mm": (-27.0, 0.0, 6.7),
        "bbox_max_mm": (27.0, 22.0, 28.7),
        "size_mm": (54.0, 22.0, 22.0),
        "volume_cm3": 13.428,
        "mass_g": round(13.428 * spec.MATERIAL_DENSITY_G_CM3["HP_PA12_MJF"], 2),
    },
}


def _load_pcbway_validator():
    validator_path = REPO_ROOT / ".claude" / "skills" / "pcbway-package" / "scripts" / "validate_pcbway_package.py"
    module_spec = importlib.util.spec_from_file_location("validate_pcbway_package", validator_path)
    if module_spec is None or module_spec.loader is None:
        raise RuntimeError(f"Unable to load PCBWay validator from {validator_path}")
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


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
        self.assertAlmostEqual(spec.SILICONE_FOOT_THICKNESS_MM, 1.59, places=3)
        self.assertAlmostEqual(spec.SILICONE_FOOT_POCKET_DEPTH_MM, 0.59, places=3)
        self.assertAlmostEqual(spec.BASE_SCREW_SEAT_Z_MM, 1.59, places=3)
        self.assertAlmostEqual(
            spec.SILICONE_FOOT_THICKNESS_MM - spec.SILICONE_FOOT_POCKET_DEPTH_MM,
            spec.SILICONE_DESK_GAP_MM,
            places=3,
        )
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
        self.assertAlmostEqual(spec.BRASS_RF_POCKET_WIDTH_MM, 14.40, places=3)
        self.assertAlmostEqual(spec.BRASS_RF_POCKET_DEPTH_MM, 28.00, places=3)
        self.assertLessEqual(spec.BRASS_RF_POCKET_FLOOR_Z_MM, 3.50)
        rf_air_gap = spec.PCB_Z_BOTTOM_MM - spec.BRASS_RF_POCKET_FLOOR_Z_MM
        self.assertAlmostEqual(rf_air_gap, 3.80, places=3)
        pcb_rf_x_min = spec.PCB_WORLD_X_MIN_MM + spec.PCB_RF_KEEPOUT_LOCAL_BOUNDS_MM[0]
        pcb_rf_x_max = spec.PCB_WORLD_X_MIN_MM + spec.PCB_RF_KEEPOUT_LOCAL_BOUNDS_MM[2]
        pcb_rf_y_min = spec.PCB_WORLD_Y_ORIGIN_MM + spec.PCB_RF_KEEPOUT_LOCAL_BOUNDS_MM[1]
        pcb_rf_y_max = spec.PCB_WORLD_Y_ORIGIN_MM + spec.PCB_RF_KEEPOUT_LOCAL_BOUNDS_MM[3]
        self.assertLessEqual(spec.BRASS_RF_POCKET_X_MIN_MM, pcb_rf_x_min + 0.65)
        self.assertGreaterEqual(spec.BRASS_RF_POCKET_X_MAX_MM, pcb_rf_x_max + 2.0)
        self.assertLessEqual(spec.BRASS_RF_POCKET_Y_MIN_MM, pcb_rf_y_min)
        self.assertGreaterEqual(spec.BRASS_RF_POCKET_Y_MAX_MM, pcb_rf_y_max)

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
        self.assertAlmostEqual(spec.POGO_CUTOUT_Z_MIN_MM, spec.DIFFUSER_TOP_Z_MM, places=3)
        self.assertGreaterEqual(spec.POGO_CUTOUT_Z_MAX_MM, 11.90)
        self.assertAlmostEqual(spec.POGO_CUTOUT_Z_MAX_MM, 11.95, places=3)
        self.assertGreaterEqual(spec.POGO_CUTOUT_Z_MAX_MM - spec.POGO_INSULATOR_TOP_Z_MM, 0.45)
        self.assertGreaterEqual(spec.POGO_CUTOUT_CORNER_RADIUS_MM, 0.50)
        self.assertGreater(spec.POGO_CUTOUT_WIDTH_MM, spec.POGO_CONNECTOR_WIDTH_MM + 0.80)
        self.assertLess(spec.POGO_CUTOUT_Z_MIN_MM, spec.PCB_Z_TOP_MM)
        self.assertGreater(spec.POGO_CUTOUT_Z_MAX_MM, spec.POGO_INSULATOR_TOP_Z_MM)

    def test_alignment_recess_matches_pad_and_notches_clear_of_pogo(self) -> None:
        self.assertAlmostEqual(spec.DOCK_RECESS_WIDTH_MM, 48.00, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_HEIGHT_MM, 9.60, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_DEPTH_MM, 1.00, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_Z_MIN_MM, 9.70, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_Z_MAX_MM, 19.30, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_WIDTH_MM - spec.PAD_TONGUE_WIDTH_MM, 0.20, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_HEIGHT_MM - spec.PAD_TONGUE_HEIGHT_MM, 0.20, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_DEPTH_MM - spec.PAD_TONGUE_PROTRUSION_MM, 0.05, places=3)
        self.assertAlmostEqual(spec.DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM, 7.20, places=3)
        self.assertGreater(
            spec.DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM,
            spec.POGO_CUTOUT_WIDTH_MM * 0.5,
        )
        # Front pogo cutout is a bottom-open arch down to Datum A Z=6.70 mm (#304); recess notch transitions cleanly at Z=8.70 mm.
        self.assertLessEqual(spec.POGO_CUTOUT_Z_MIN_MM, spec.DOCK_RECESS_POGO_NOTCH_Z_MIN_MM)

    def test_captive_blind_magnet_channels_and_zero_hall_pocket(self) -> None:
        self.assertAlmostEqual(spec.MAGNET_X_OFFSET_MM, 16.50, places=3)
        self.assertAlmostEqual(spec.MAGNET_Z_CENTER_MM, 14.80, places=3)
        self.assertAlmostEqual(spec.MAGNET_DIAMETER_MM, 8.00, places=3)
        self.assertAlmostEqual(spec.MAGNET_THICKNESS_MM, 3.00, places=3)
        self.assertAlmostEqual(spec.MAGNET_FRONT_SKIN_MM, 0.50, places=3)
        self.assertAlmostEqual(spec.MAGNET_CHANNEL_WIDTH_MM, 8.16, places=3)
        self.assertAlmostEqual(spec.MAGNET_CHANNEL_DEPTH_MM, 3.12, places=3)
        self.assertAlmostEqual(spec.MAGNET_CHANNEL_TOP_Z_MM, 18.88, places=3)
        roof = spec.FRONT_DOCK_WALL_HEIGHT_MM - spec.MAGNET_CHANNEL_TOP_Z_MM
        self.assertAlmostEqual(roof, 1.12, places=3)
        inner_mag_channel_x = spec.MAGNET_X_OFFSET_MM - spec.MAGNET_CHANNEL_WIDTH_MM * 0.5
        web_to_pogo_notch = inner_mag_channel_x - spec.DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM
        self.assertGreaterEqual(web_to_pogo_notch, 3.70)
        self.assertFalse(spec.HAS_HALL_TRIGGER_MAGNET_POCKET)

    def test_steel_keeper_geometry_and_slope_clearance(self) -> None:
        self.assertAlmostEqual(spec.KEEPER_THICKNESS_MM, 1.00, places=3)
        self.assertAlmostEqual(spec.KEEPER_INNER_BEND_RADIUS_MM, 1.00, places=3)
        self.assertAlmostEqual(spec.KEEPER_WIDTH_MM, 45.00, places=3)
        self.assertAlmostEqual(spec.KEEPER_HEIGHT_MM, 7.90, places=3)
        self.assertAlmostEqual(spec.KEEPER_BOTTOM_Z_MM, 11.30, places=3)
        self.assertAlmostEqual(spec.KEEPER_TOP_Z_MM, 19.20, places=3)
        self.assertAlmostEqual(spec.KEEPER_FLANGE_DEPTH_MM, 7.50, places=3)
        self.assertGreaterEqual(spec.KEEPER_POGO_NOTCH_WIDTH_MM, 16.60)
        self.assertAlmostEqual(spec.KEEPER_POGO_NOTCH_HEIGHT_MM, 3.90, places=3)
        self.assertAlmostEqual(spec.KEEPER_POGO_NOTCH_CORNER_RADIUS_MM, 0.50, places=3)
        self.assertEqual(spec.KEEPER_SCREW_X_COORDS_MM, (-16.50, +16.50))
        self.assertAlmostEqual(spec.KEEPER_SCREW_OML_OFFSET_MM, 4.75, places=3)
        self.assertAlmostEqual(spec.KEEPER_SCREW_Y_MM, 9.37, places=3)
        inner_slope_z = spec.inner_ramp_z_at_y(spec.KEEPER_FRONT_Y_MM)
        self.assertGreater(inner_slope_z - spec.KEEPER_TOP_Z_MM, 0.40)
        self.assertGreater(spec.KEEPER_TOP_Z_MM, spec.MAGNET_Z_CENTER_MM + spec.MAGNET_DIAMETER_MM * 0.5)
        keeper_bend_end_y = spec.KEEPER_FRONT_Y_MM + spec.KEEPER_THICKNESS_MM + spec.KEEPER_INNER_BEND_RADIUS_MM
        keeper_boss_front_y = spec.KEEPER_SCREW_Y_MM - spec.KEEPER_BOSS_OD_MM * 0.5
        keeper_hole_front_y = spec.KEEPER_SCREW_Y_MM - spec.KEEPER_SCREW_CLEARANCE_DRILL_MM * 0.5
        keeper_hole_rear_margin = (spec.KEEPER_FRONT_Y_MM + spec.KEEPER_FLANGE_DEPTH_MM) - (
            spec.KEEPER_SCREW_Y_MM + spec.KEEPER_SCREW_CLEARANCE_DRILL_MM * 0.5
        )
        self.assertGreaterEqual(keeper_boss_front_y - keeper_bend_end_y, 0.50 - 1e-6)
        self.assertGreaterEqual(keeper_hole_front_y - keeper_bend_end_y, 1.50 - 1e-6)
        self.assertGreaterEqual(keeper_hole_rear_margin, 1.50 - 1e-6)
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

    def test_keeper_screw_heads_clear_terminal_pcb_components(self) -> None:
        """Regression test (#132): M2.0 keeper screw heads clear R22, C50, D1, D2, FID4 & FID5 on F.Cu."""
        pcb_path = REPO_ROOT / "hardware" / "ecad" / "owo-terminal" / "OwO-Terminal-S1-Audio-V3.kicad_pcb"
        self.assertTrue(pcb_path.is_file(), f"Missing Terminal KiCad PCB: {pcb_path}")
        pcb_text = pcb_path.read_text(encoding="utf-8")

        def extract_footprint_pose(ref: str) -> tuple[float, float, float, str]:
            idx = pcb_text.find(f'"Reference" "{ref}"')
            self.assertNotEqual(idx, -1, f"Reference {ref} not found in {pcb_path.name}")
            start = pcb_text.rfind("(footprint ", 0, idx)
            self.assertNotEqual(start, -1, f"Footprint block start not found for {ref}")
            depth, end = 0, start
            while end < len(pcb_text):
                ch = pcb_text[end]
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        break
                end += 1
            block = pcb_text[start : end + 1]
            m_at = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", block)
            m_layer = re.search(r'\(layer\s+"([^"]+)"\)', block)
            self.assertIsNotNone(m_at, f"Missing (at ...) for {ref}")
            self.assertIsNotNone(m_layer, f"Missing (layer ...) for {ref}")
            assert m_at is not None and m_layer is not None
            kicad_x = float(m_at.group(1))
            kicad_y = float(m_at.group(2))
            rot_deg = float(m_at.group(3) or 0.0)
            world_x = kicad_x + spec.PCB_WORLD_X_MIN_MM
            world_y = spec.PCB_WORLD_Y_ORIGIN_MM - kicad_y
            return world_x, world_y, rot_deg, m_layer.group(1)

        def dist_point_to_box(
            px: float, py: float, x_min: float, y_min: float, x_max: float, y_max: float
        ) -> float:
            dx = max(x_min - px, 0.0, px - x_max)
            dy = max(y_min - py, 0.0, py - y_max)
            return math.hypot(dx, dy)

        screw_head_radius_mm = 1.90  # Ø3.80 mm M2.0 low-head / ISO 7380 button-head screw
        low_head_bottom_z_mm = spec.KEEPER_BOTTOM_Z_MM - 1.10
        button_head_bottom_z_mm = spec.KEEPER_BOTTOM_Z_MM - 1.30

        c50_top_z_mm = spec.PCB_Z_TOP_MM + 0.90  # 8.90 + 0.90 = 9.80 mm (0603 MLCC max height)
        self.assertGreaterEqual(
            low_head_bottom_z_mm,
            10.20,
            f"1.10 mm low-head screw bottom Z={low_head_bottom_z_mm:.2f} mm < 10.20 mm (+0.40 mm over C50)",
        )
        self.assertGreaterEqual(
            low_head_bottom_z_mm - c50_top_z_mm,
            0.40 - 1e-6,
            f"Low-head Z clearance over C50 ({c50_top_z_mm:.2f} mm) is {low_head_bottom_z_mm - c50_top_z_mm:+.2f} mm",
        )
        self.assertGreaterEqual(
            button_head_bottom_z_mm,
            10.00,
            f"1.30 mm ISO 7380 button-head screw bottom Z={button_head_bottom_z_mm:.2f} mm < 10.00 mm (+0.20 mm over C50)",
        )
        self.assertGreaterEqual(
            button_head_bottom_z_mm - c50_top_z_mm,
            0.20 - 1e-6,
            f"Button-head Z clearance over C50 ({c50_top_z_mm:.2f} mm) is {button_head_bottom_z_mm - c50_top_z_mm:+.2f} mm",
        )

        # (local_length_x, local_width_y, max_height_above_fcu_mm, must_clear_xy_footprint)
        checked_components: dict[str, tuple[float, float, float, bool]] = {
            "R22": (1.60, 0.80, 0.55, True),
            "C50": (1.60, 0.80, 0.90, False),
            "D1": (3.20, 2.80, 0.35, True),
            "D2": (3.20, 2.80, 0.35, True),
            "FID4": (1.00, 1.00, 0.05, True),
            "FID5": (1.00, 1.00, 0.05, True),
        }
        screw_centers = tuple((sx, spec.KEEPER_SCREW_Y_MM) for sx in spec.KEEPER_SCREW_X_COORDS_MM)

        for ref, (body_l, body_w, body_h, require_xy_clear) in checked_components.items():
            wx, wy, rot_deg, layer = extract_footprint_pose(ref)
            self.assertEqual(layer, "F.Cu", f"{ref} expected on F.Cu, got {layer}")
            if abs((rot_deg % 180.0) - 90.0) < 1e-3:
                hx, hy = body_w * 0.5, body_l * 0.5
            else:
                hx, hy = body_l * 0.5, body_w * 0.5
            min_body_dist = min(
                dist_point_to_box(sx, sy, wx - hx, wy - hy, wx + hx, wy + hy) for sx, sy in screw_centers
            )
            xy_clearance = min_body_dist - screw_head_radius_mm
            z_clearance_low = low_head_bottom_z_mm - (spec.PCB_Z_TOP_MM + body_h)
            z_clearance_btn = button_head_bottom_z_mm - (spec.PCB_Z_TOP_MM + body_h)
            if require_xy_clear:
                self.assertGreater(
                    xy_clearance,
                    0.0,
                    f"{ref} body at ({wx:.2f}, {wy:.2f}) intrudes into Ø3.80 mm keeper screw head by {xy_clearance:+.3f} mm",
                )
            # Zero 3D XY/Z interference for every checked F.Cu component
            self.assertTrue(
                xy_clearance > 0.0 or (z_clearance_low > 0.0 and z_clearance_btn > 0.0),
                f"3D interference with {ref}: xy_clear={xy_clearance:+.3f} mm, z_clear_low={z_clearance_low:+.3f} mm",
            )


class TestDisplayPocketRearAudioAndPcbParity(unittest.TestCase):
    """Verify Path B AMOLED pocket, rear micro-dot grille, CES-693118 clearances & #7 PCB parity."""

    def test_path_b_stepped_amoled_pocket_and_flushness(self) -> None:
        self.assertAlmostEqual(spec.DISPLAY_OUTER_POCKET_WIDTH_MM, 54.16, places=3)
        self.assertAlmostEqual(spec.DISPLAY_OUTER_POCKET_HEIGHT_MM, 41.32, places=3)
        self.assertAlmostEqual(spec.DISPLAY_OUTER_POCKET_DEPTH_MM, 0.83, places=3)
        self.assertAlmostEqual(spec.DISPLAY_INNER_CRADLE_WIDTH_MM, 51.96, places=3)
        self.assertAlmostEqual(spec.DISPLAY_INNER_CRADLE_HEIGHT_MM, 39.12, places=3)
        self.assertAlmostEqual(spec.DISPLAY_INNER_CRADLE_DEPTH_MM, 2.00, places=3)
        self.assertGreaterEqual(spec.DISPLAY_COF_RELIEF_X_MAX_MM, 27.10)
        self.assertAlmostEqual(spec.DISPLAY_PORON_THICKNESS_MM, 1.00, places=3)
        self.assertAlmostEqual(spec.DISPLAY_COVER_GLASS_WIDTH_MM, 53.56, places=3)
        self.assertAlmostEqual(spec.DISPLAY_COVER_GLASS_HEIGHT_MM, 40.72, places=3)
        self.assertAlmostEqual(spec.DISPLAY_COVER_GLASS_CORNER_RADIUS_MM, 0.75, places=3)
        self.assertAlmostEqual(spec.DISPLAY_COVER_GLASS_THICKNESS_MM, 0.55, places=3)
        self.assertAlmostEqual(spec.DISPLAY_COVER_GLASS_THICKNESS_TOL_MM, 0.030, places=3)
        self.assertAlmostEqual(spec.DISPLAY_VHB_THICKNESS_MM, 0.25, places=3)
        self.assertAlmostEqual(spec.DISPLAY_VHB_THICKNESS_TOL_MM, 0.025, places=3)
        self.assertAlmostEqual(spec.DISPLAY_PANEL_THICKNESS_MM, 0.78, places=3)
        self.assertAlmostEqual(spec.DISPLAY_PANEL_THICKNESS_TOL_MM, 0.150, places=3)
        floor_remaining = spec.RAMP_NORMAL_WALL_THICKNESS_MM - spec.DISPLAY_INNER_CRADLE_DEPTH_MM
        self.assertGreaterEqual(floor_remaining, 1.20)
        stackup = spec.compute_tolerance_stackups()
        flushness = stackup["amoled_path_b_flushness"]
        self.assertLessEqual(flushness["nominal_step_mm"], 0.0)
        self.assertAlmostEqual(flushness["nominal_step_mm"], -0.030, places=3)
        self.assertLessEqual(flushness["rss_mm"], 0.10)
        self.assertLessEqual(flushness["rss_mm"], 0.06)
        rear_gap = stackup["amoled_tier2_rear_gap"]
        self.assertGreater(rear_gap["wc_min_gap_mm"], 0.30)
        self.assertAlmostEqual(rear_gap["nom_poron_compression_pct"], 36.0, delta=0.5)
        self.assertAlmostEqual(rear_gap["wc_min_poron_compression_pct"], 10.5, delta=0.5)
        self.assertGreater(rear_gap["wc_min_poron_compression_pct"], 0.0)
        self.assertGreater(rear_gap["rss_min_poron_compression_pct"], 0.0)
        self.assertLess(rear_gap["nom_poron_compression_pct"], 50.0)
        self.assertLessEqual(rear_gap["rss_max_poron_compression_pct"], 55.0)
        self.assertGreater(rear_gap["folded_fpc_wc_min_gap_mm"], 0.30)
        self.assertGreater(rear_gap["oca_optional_rss_min_gap_mm"], 0.30)

    def test_display_fpc_slot_aligns_with_short_edge_exit_and_clears_rf_speaker(self) -> None:
        """Regression guard (#128/#198): +X short-edge FPC slot passes 19.23 mm rigid block & clears RF/speaker/Poron."""
        self.assertAlmostEqual(spec.DISPLAY_FPC_SLOT_WIDTH_MM, 6.00, places=3)
        self.assertAlmostEqual(spec.DISPLAY_FPC_SLOT_HEIGHT_MM, 24.00, places=3)
        self.assertAlmostEqual(spec.DISPLAY_FPC_SLOT_CORNER_RADIUS_MM, 1.50, places=3)
        self.assertAlmostEqual(spec.DISPLAY_FPC_SLOT_X_OFFSET_MM, 22.00, places=3)
        self.assertAlmostEqual(spec.DISPLAY_FPC_SLOT_SLOPE_OFFSET_MM, 0.00, places=3)

        # Flat S-span >= 20.50 mm (21.00 mm nominal) clears 19.23 mm AB-J240-A800R rigid component block (#198)
        flat_s_span = spec.DISPLAY_FPC_SLOT_HEIGHT_MM - 2.0 * spec.DISPLAY_FPC_SLOT_CORNER_RADIUS_MM
        self.assertGreaterEqual(flat_s_span, 20.50)
        self.assertAlmostEqual(flat_s_span, 21.00, places=3)

        slot_x_min = spec.DISPLAY_FPC_SLOT_X_OFFSET_MM - spec.DISPLAY_FPC_SLOT_WIDTH_MM * 0.5
        slot_x_max = spec.DISPLAY_FPC_SLOT_X_OFFSET_MM + spec.DISPLAY_FPC_SLOT_WIDTH_MM * 0.5
        cradle_half_x = spec.DISPLAY_INNER_CRADLE_WIDTH_MM * 0.5
        self.assertGreater(slot_x_min, 0.0)
        self.assertAlmostEqual(cradle_half_x - slot_x_max, 0.98, places=2)
        self.assertGreaterEqual(cradle_half_x - slot_x_max, 0.95)

        # 1.00 mm Poron pad stops at X <= +18.00 mm, staying clear of X in [+19.00, +25.00] FPC slot (#198/#176)
        poron_x_max = spec.DISPLAY_PORON_X_OFFSET_MM + spec.DISPLAY_PORON_WIDTH_MM * 0.5
        poron_x_min = spec.DISPLAY_PORON_X_OFFSET_MM - spec.DISPLAY_PORON_WIDTH_MM * 0.5
        self.assertLessEqual(poron_x_max, 18.00 + 1e-6)
        self.assertGreaterEqual(poron_x_min, -cradle_half_x + 0.50)
        self.assertLessEqual(poron_x_max, slot_x_min - 1.00 + 1e-6)

        # MJF PA12 shell inherits +0.18 mm/side clearance -> 6.36 x 24.36 mm (21.36 mm flat S-span) (#198)
        self.assertAlmostEqual(spec.MJF_SHELL_SPEC["display_fpc_slot_width_mm"], 6.36, places=3)
        self.assertAlmostEqual(spec.MJF_SHELL_SPEC["display_fpc_slot_height_mm"], 24.36, places=3)

        # Clears -X ESP32-S3 RF keepout by > 40 mm
        pcb_rf_x_max = spec.PCB_WORLD_X_MIN_MM + spec.PCB_RF_KEEPOUT_LOCAL_BOUNDS_MM[2]
        self.assertGreater(slot_x_min - pcb_rf_x_max, 40.0)

        # Clears rear speaker (Y >= 47.10 mm WC) and stays centered on 38.72 mm short edge
        ang = math.radians(spec.DISPLAY_RAMP_ANGLE_DEG)
        s_top = spec.DISPLAY_SLOPE_CENTER_S_MM + spec.DISPLAY_FPC_SLOT_HEIGHT_MM * 0.5
        y_inner_max = s_top * math.cos(ang) + spec.RAMP_NORMAL_WALL_THICKNESS_MM * math.sin(ang)
        self.assertLess(y_inner_max, spec.SPEAKER_FRONT_Y_MM - 14.0)

        # DFM audit enforces FPC slot rigid-block clearance & dowel serviceability (#198)
        dfm = spec.run_3axis_dfm_audit()
        check_names = {c["name"] for c in dfm["checks"]}
        self.assertIn("display_fpc_slot_rigid_block_and_poron_clearance", check_names)
        self.assertIn("dowel_shell_engagement_serviceability", check_names)

    def test_rear_micro_dot_grille_pattern_and_ligament(self) -> None:
        holes = spec.generate_rear_grille_hole_centers()
        self.assertGreaterEqual(len(holes), 180)
        self.assertLessEqual(len(holes), 260)
        min_x, max_x = spec.REAR_GRILLE_X_SPAN_MM
        min_z, max_z = spec.REAR_GRILLE_Z_SPAN_MM
        radius = spec.REAR_GRILLE_HOLE_DIAMETER_MM * 0.5
        for hole_x, hole_z in holes:
            self.assertGreaterEqual(hole_x - radius, min_x - 1e-6)
            self.assertLessEqual(hole_x + radius, max_x + 1e-6)
            self.assertGreaterEqual(hole_z - radius, min_z - 1e-6)
            self.assertLessEqual(hole_z + radius, max_z + 1e-6)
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

    def test_rear_speaker_column_clearance_wire_relief_eva_depth_and_retention(self) -> None:
        """Regression guard (#136): column clearance, +X wire relief, single EVA depth & retention."""
        # 1. Non-double-counted 17.9 +/- 0.5 mm depth (includes factory T1.0 mm EVA)
        self.assertAlmostEqual(spec.SPEAKER_MAX_WIDTH_MM, 70.10, places=3)
        self.assertAlmostEqual(spec.SPEAKER_MAX_HEIGHT_MM, 31.50, places=3)
        self.assertAlmostEqual(spec.SPEAKER_MAX_DEPTH_MM, 18.40, places=3)
        self.assertAlmostEqual(
            spec.SPEAKER_FRONT_Y_MM,
            spec.REAR_INNER_WEB_Y_MM - spec.SPEAKER_DEPTH_MM,
            places=3,
        )
        self.assertAlmostEqual(spec.SPEAKER_FRONT_Y_MM, 47.60, places=3)

        # 2. Rear corner column solid inner face clears worst-case 70.10 mm speaker by >= 0.50 mm/side
        wc_col_clearance = spec.REAR_CORNER_COLUMN_INNER_X_MM - spec.SPEAKER_MAX_WIDTH_MM * 0.5
        nom_col_clearance = spec.REAR_CORNER_COLUMN_INNER_X_MM - spec.SPEAKER_WIDTH_MM * 0.5
        self.assertGreaterEqual(wc_col_clearance, 0.50)
        self.assertGreaterEqual(nom_col_clearance, 1.00)

        # 3. +X axial 30 AWG wire-exit relief channel >= 2.50 mm WC & preserves >= 1.35 mm wall
        wire_wc_clearance = spec.SPEAKER_WIRE_CHANNEL_X_MAX_MM - spec.SPEAKER_MAX_WIDTH_MM * 0.5
        wire_remaining_wall = spec.TERMINAL_WIDTH_MM * 0.5 - spec.SPEAKER_WIRE_CHANNEL_X_MAX_MM
        self.assertGreaterEqual(wire_wc_clearance, 2.50)
        self.assertGreaterEqual(wire_remaining_wall, 1.35)
        for z_level in spec.FLANK_RIB_Z_LEVELS_MM:
            _, y_back = spec.compute_flank_rib_y_span(z_level)
            self.assertLess(y_back, spec.SPEAKER_WIRE_CHANNEL_Y_MIN_MM - 0.50)

        # 4. Positive Z-datum support on Brass Base + -Y ceiling retention stops on Top Shell
        self.assertAlmostEqual(spec.BRASS_USBC_CRADLE_TOP_Z_MM, spec.SPEAKER_Z_BOTTOM_MM, places=3)
        self.assertLess(spec.SPEAKER_RETENTION_RIB_Y_MAX_MM, spec.SPEAKER_FRONT_Y_WC_MM - 0.20)
        self.assertLess(spec.SPEAKER_RETENTION_RIB_Z_MIN_MM, spec.SPEAKER_Z_TOP_MM - 4.0)
        clearances = spec.compute_rear_speaker_clearances()
        self.assertGreaterEqual(clearances["rear_corner_column_wc_per_side_mm"], 0.50)
        self.assertGreaterEqual(clearances["wire_exit_wc_mm"], 2.50)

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
        self.assertEqual(len(spec.SHELL_TO_BASE_DOWEL_XY_MM), 2)
        for dx, dy in spec.SHELL_TO_BASE_DOWEL_XY_MM:
            self.assertLess(dy, spec.PCB_WORLD_Y_ORIGIN_MM - 1.0)
            self.assertGreater(abs(dx), spec.PCB_WIDTH_MM * 0.5)
        self.assertEqual(spec.REAR_USBC_X_OFFSETS_MM, (-14.00, +14.00))
        self.assertAlmostEqual(spec.REAR_USBC_Z_CENTER_MM, 10.63, places=3)
        self.assertGreaterEqual(spec.REAR_USBC_PORTAL_WIDTH_MM, 13.80)
        self.assertGreaterEqual(spec.REAR_USBC_PORTAL_HEIGHT_MM, 6.80)
        self.assertGreater(spec.BRASS_USBC_CRADLE_Y_MIN_MM, spec.PCB_WORLD_Y_MAX_MM)
        self.assertLess(spec.BRASS_USBC_CRADLE_Y_MAX_MM, spec.BRASS_DIFFUSER_LIP_Y_MAX_MM)
        self.assertGreater(abs(spec.REAR_USBC_X_OFFSETS_MM[0]) - spec.BRASS_USBC_CRADLE_OUTER_HALF_W_MM, 4.50)
        self.assertLessEqual(spec.BRASS_BALLAST_TOP_Z_MM, 5.25)
        self.assertAlmostEqual(
            (spec.DIFFUSER_INNER_WIDTH_MM - spec.BRASS_DIFFUSER_LIP_WIDTH_MM) * 0.5,
            spec.DIFFUSER_THERMAL_RADIAL_CLEARANCE_MM,
            places=3,
        )


class TestDfmToleranceStackupsAndCoupon(unittest.TestCase):
    """Verify 3-axis CNC DFM checks, RSS/WC stackups, mass budget & Dock Test Coupon."""

    def test_all_tolerance_stackups_pass(self) -> None:
        stackups = spec.compute_tolerance_stackups()
        self.assertLessEqual(stackups["light_bar_z450_step"]["relative_rss_mm"], spec.PLINTH_MAX_RELATIVE_RSS_MM)
        self.assertLessEqual(stackups["light_bar_z670_step"]["relative_rss_mm"], spec.PLINTH_MAX_RELATIVE_RSS_MM)
        radial = stackups["pogo_radial_alignment"]
        self.assertLessEqual(radial["rss_mm"], spec.POGO_RADIAL_ALLOWABLE_MM)
        self.assertLessEqual(radial["z_rss_mm"], spec.POGO_RADIAL_ALLOWABLE_MM)
        self.assertLessEqual(radial["x_wc_mm"], spec.POGO_RADIAL_ALLOWABLE_MM)
        # Real-world IPC-4101 + Mill-Max 829/399 contributors must be explicitly itemized (#175).
        self.assertIn("mill_max_829_insulator_height_mm", radial["z_contributors_mm"])
        self.assertIn("mill_max_399_insulator_height_mm", radial["z_contributors_mm"])
        self.assertIn("term_fr4_pcb_thickness_mm", radial["z_contributors_mm"])
        self.assertIn("pad_399_pth_solder_float_z_mm", radial["z_contributors_mm"])
        self.assertIn("pad_399_pitch_tilt_z_mm", radial["z_contributors_mm"])
        self.assertGreater(radial["z_unmitigated_rss_mm"], radial["z_rss_mm"])
        self.assertLess(radial["z_top_referenced_rss_mm"], radial["z_rss_mm"])

        axial = stackups["pogo_axial_compression"]
        self.assertGreaterEqual(axial["rss_min_mm"], spec.POGO_SAFE_MIN_COMP_MM)
        self.assertLessEqual(axial["rss_max_mm"], spec.POGO_SAFE_MAX_COMP_MM)
        self.assertGreaterEqual(axial["wc_min_mm"], spec.POGO_SAFE_MIN_COMP_MM)
        self.assertLessEqual(axial["wc_max_mm"], spec.POGO_SAFE_MAX_COMP_MM)
        self.assertLess(axial["wc_max_mm"], spec.POGO_MAX_STROKE_MM)
        self.assertLess(axial["unfixtured_wc_min_mm"], spec.POGO_SAFE_MIN_COMP_MM)
        self.assertIn("mill_max_829_plunger_length_mm", axial["contributors_mm"])
        self.assertIn("mill_max_399_target_length_mm", axial["contributors_mm"])
        self.assertIn("pad_399_pth_solder_float_y_mm", axial["contributors_mm"])

    def test_3axis_dfm_audit_passes_with_zero_undercuts(self) -> None:
        dfm = spec.run_3axis_dfm_audit()
        self.assertTrue(dfm["all_passed"], msg=f"DFM failures: {dfm['failures']}")
        self.assertEqual(dfm["undercut_count"], 0)
        self.assertEqual(dfm["failures"], [])
        check_names = {c["name"] for c in dfm["checks"]}
        self.assertIn("amoled_path_b_flushness", check_names)
        self.assertIn("amoled_note7_rear_gap", check_names)
        self.assertIn("amoled_poron_compression", check_names)
        self.assertIn("speaker_wire_exit_relief_wall", check_names)
        self.assertIn("speaker_mechanical_retention", check_names)
        self.assertIn("speaker_wire_channel_endmill_ld", check_names)
        self.assertIn("h1_h2_boss_z_stop_and_front_web", check_names)
        self.assertIn("cavity_corner_endmill_ld", check_names)
        self.assertIn("front_dock_and_internal_corner_radii", check_names)
        self.assertIn("pogo_cutout_z_stackup_clearance", check_names)

    def test_terminal_cnc_pockets_corners_and_boss_pogo_stackups(self) -> None:
        """Regression test (#181): wire channel L/D & Y=55.5 alignment, webbed H1/H2, cavity L/D, corner radii & pogo Z."""
        # 1. +X speaker wire-exit channel L/D <= 6.0:1, flat span covers Y=55.5 mm, wall >= 1.35 mm.
        wire_depth = spec.SPEAKER_WIRE_CHANNEL_Z_MAX_MM - spec.DIFFUSER_TOP_Z_MM
        wire_ld = wire_depth / (2.0 * spec.SPEAKER_WIRE_CHANNEL_CORNER_RADIUS_MM)
        self.assertLessEqual(wire_ld, 6.0)
        flat_y_min = spec.SPEAKER_WIRE_CHANNEL_Y_MIN_MM + spec.SPEAKER_WIRE_CHANNEL_CORNER_RADIUS_MM
        flat_y_max = spec.SPEAKER_WIRE_CHANNEL_Y_MAX_MM - spec.SPEAKER_WIRE_CHANNEL_CORNER_RADIUS_MM
        self.assertLessEqual(flat_y_min, 55.0)
        self.assertGreaterEqual(flat_y_max, 56.5)
        self.assertGreater(spec.SPEAKER_WIRE_CHANNEL_Z_MAX_MM, spec.SPEAKER_Z_BOTTOM_MM + 0.5 * spec.SPEAKER_HEIGHT_MM)

        # 2. H1/H2 boss Z-stop raised to 9.10 mm (+0.20 mm over nominal 8.90 mm PCB top) + machinable wall tie.
        self.assertAlmostEqual(spec.SHELL_M25_BOSS_Z_MIN_MM, 9.10, places=3)
        self.assertGreaterEqual(spec.SHELL_M25_BOSS_Z_MIN_MM - spec.PCB_Z_TOP_MM, 0.20 - 1e-6)
        self.assertGreaterEqual(spec.SHELL_INTERNAL_WALL_TIE_FILLET_MM, 1.50)

        # 3. Main cavity vertical corner L/D <= 7.0:1 (rear 40.80 mm deep) and shallow front corner fillet >= 2.00 mm.
        rear_cavity_ld = (spec.SHELL_INNER_CEILING_Z_MM - spec.DIFFUSER_TOP_Z_MM) / (
            2.0 * spec.CAVITY_INTERNAL_FILLET_MM
        )
        self.assertLessEqual(rear_cavity_ld, 7.0)
        self.assertGreaterEqual(spec.CAVITY_FRONT_CORNER_FILLET_MM, 2.00)

        # 4. Zero sharp R=0.00 mm internal corners on front dock recess, pogo cutout, and retention ribs.
        self.assertGreaterEqual(spec.DOCK_RECESS_BOTTOM_CORNER_RADIUS_MM, 0.80)
        self.assertGreaterEqual(spec.DOCK_RECESS_NOTCH_CORNER_RADIUS_MM, 0.50)
        self.assertGreaterEqual(spec.POGO_CUTOUT_CORNER_RADIUS_MM, 0.50)
        self.assertGreaterEqual(spec.SPEAKER_RETENTION_RIB_CORNER_RADIUS_MM, 0.50)
        self.assertGreaterEqual(spec.POGO_CUTOUT_Z_MAX_MM, 11.90)

    def test_issue_182_rear_m14_walls_tap_depth_brass_datum_pads_and_pressfit_dowels(self) -> None:
        """Regression test (#182): M1.4 rear fasteners >= 1.00 mm wall & <= 2.5xD, >= 1.20 mm datum pads, COTS dowels."""
        # 1. Rear corner M1.4x0.30 fastener spec and <= 2.5xD tap depth.
        self.assertEqual(spec.REAR_CORNER_SCREW_XY_MM, ((-36.60, 64.60), (+36.60, 64.60)))
        self.assertAlmostEqual(spec.REAR_CORNER_THREAD_NOMINAL_MM, 1.40, places=3)
        self.assertAlmostEqual(spec.REAR_CORNER_TAP_DRILL_MM, 1.10, places=3)
        self.assertAlmostEqual(spec.REAR_CORNER_THREAD_DEPTH_MM, 3.50, places=3)
        self.assertLessEqual(
            spec.REAR_CORNER_THREAD_DEPTH_MM / spec.REAR_CORNER_THREAD_NOMINAL_MM,
            2.50 + 1e-6,
        )
        self.assertAlmostEqual(spec.REAR_CORNER_DRILL_DEPTH_MM, 4.50, places=3)
        self.assertAlmostEqual(spec.REAR_CORNER_CLEARANCE_DRILL_MM, 1.60, places=3)
        self.assertAlmostEqual(spec.REAR_CORNER_CBORE_DIAMETER_MM, 2.80, places=3)
        self.assertAlmostEqual(spec.REAR_CORNER_CBORE_DEPTH_MM, 1.45, places=3)

        # 2. Brass Base rear CBORE >= 1.00 mm wall to straight edges, R1.80 corner arc, and silicone foot pocket.
        sx, sy = abs(spec.REAR_CORNER_SCREW_XY_MM[0][0]), spec.REAR_CORNER_SCREW_XY_MM[0][1]
        cbore_r = spec.REAR_CORNER_CBORE_DIAMETER_MM * 0.5
        self.assertGreaterEqual(spec.TERMINAL_WIDTH_MM * 0.5 - sx - cbore_r, 1.00 - 1e-6)
        self.assertGreaterEqual(spec.TERMINAL_DEPTH_MM - sy - cbore_r, 1.00 - 1e-6)
        ext_cx = spec.TERMINAL_WIDTH_MM * 0.5 - spec.EXTERIOR_CORNER_RADIUS_MM
        ext_cy = spec.TERMINAL_DEPTH_MM - spec.EXTERIOR_CORNER_RADIUS_MM
        ext_corner_wall = min(
            math.hypot(spec.TERMINAL_WIDTH_MM * 0.5 - sx, ext_cy - sy),
            math.hypot(ext_cx - sx, spec.TERMINAL_DEPTH_MM - sy),
        ) - cbore_r
        self.assertGreaterEqual(ext_corner_wall, 1.00 - 1e-6)
        foot_corner_cx = spec.SILICONE_FOOT_POCKET_WIDTH_MM * 0.5 - 1.20
        foot_corner_cy = spec.TERMINAL_CENTER_Y_MM + spec.SILICONE_FOOT_POCKET_DEPTH_Y_MM * 0.5 - 1.20
        foot_wall = math.hypot(sx - foot_corner_cx, sy - foot_corner_cy) - 1.20 - cbore_r
        self.assertGreaterEqual(foot_wall, 1.00 - 1e-6)
        self.assertGreaterEqual(spec.BRASS_SKIRT_HEIGHT_MM - spec.REAR_CORNER_CBORE_DEPTH_MM, 2.00 - 1e-6)

        # 2b. Shell rear M1.4 bevel wall: >= 1.00 mm to Ø1.10 minor tap drill (1.045 mm) & 0.895 mm to Ø1.40 major crest.
        bevel = spec.compute_rear_corner_bevel()
        self.assertGreaterEqual(bevel["tap_minor_radial_wall_mm"], 1.00)
        self.assertAlmostEqual(bevel["tap_minor_radial_wall_mm"], 1.045, places=2)
        self.assertAlmostEqual(bevel["tap_major_radial_wall_mm"], 0.895, places=2)
        self.assertGreaterEqual(bevel["speaker_wc_gap_mm"], 0.50)

        # 3. Brass Base PCB front datum pads >= 1.20 mm thick and true full aspect ratio <= 3.00:1.
        self.assertEqual(spec.PCB_FRONT_DATUM_STOP_XY_MM, ((-16.50, 3.95), (+16.50, 3.95)))
        self.assertAlmostEqual(spec.PCB_FRONT_DATUM_STOP_WIDTH_MM, 3.00, places=3)
        self.assertAlmostEqual(spec.PCB_FRONT_DATUM_STOP_THICKNESS_MM, 1.40, places=3)
        self.assertGreaterEqual(spec.PCB_FRONT_DATUM_STOP_THICKNESS_MM, 1.20)
        self.assertAlmostEqual(spec.PCB_FRONT_DATUM_STOP_HEIGHT_MM, 4.10, places=3)
        self.assertLessEqual(
            spec.PCB_FRONT_DATUM_STOP_HEIGHT_MM / spec.PCB_FRONT_DATUM_STOP_THICKNESS_MM,
            3.00 + 1e-6,
        )

        # 4. Press-fit COTS ISO 2338 steel dowel pins + blind reamed brass bores (>= 1.00 mm floor & outer wall, <= 2.20 mm shell engagement per #198).
        self.assertIn("ISO 2338", spec.SHELL_TO_BASE_DOWEL_PIN_SPEC)
        self.assertIn("6.0 mm", spec.SHELL_TO_BASE_DOWEL_PIN_SPEC)
        self.assertAlmostEqual(spec.SHELL_TO_BASE_DOWEL_PIN_LENGTH_MM, 6.00, places=3)
        self.assertAlmostEqual(spec.SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM, 2.00, places=3)
        self.assertAlmostEqual(spec.SHELL_TO_BASE_DOWEL_SHELL_BORE_DEPTH_MM, 3.00, places=3)
        self.assertAlmostEqual(spec.SHELL_TO_BASE_DOWEL_TOP_Z_MM, 8.50, places=3)
        self.assertAlmostEqual(spec.SHELL_TO_BASE_DOWEL_SHELL_ENGAGEMENT_MM, 1.80, places=3)
        self.assertLessEqual(spec.SHELL_TO_BASE_DOWEL_SHELL_ENGAGEMENT_MM, 2.20)
        self.assertGreaterEqual(
            spec.BRASS_SKIRT_HEIGHT_MM - spec.SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM,
            1.00 - 1e-6,
        )

        # 5. DFM audit enforces all #182 checks.
        dfm = spec.run_3axis_dfm_audit()
        check_names = {c["name"] for c in dfm["checks"]}
        self.assertIn("rear_corner_m14_wall_and_tap_depth", check_names)
        self.assertIn("brass_base_pcb_datum_pad_thickness", check_names)
        self.assertIn("brass_base_pressfit_dowel_bore", check_names)

        # 6. BOM.md updated with M1.4 & ISO 2338 steel dowel pins.
        bom_text = (REPO_ROOT / "hardware" / "BOM.md").read_text(encoding="utf-8")
        self.assertIn("ISO 2338", bom_text)
        self.assertIn("M1.4/M2/M2.5", bom_text)
        self.assertNotIn("M1.6/M2/M2.5", bom_text)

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


class TestBuild123dBrepRegressionAndCncPack(unittest.TestCase):
    """Verify build123d B-Rep geometry, Rev A STEP regression, 0-interference, and 2D CNC PDFs."""

    _tmpdir: tempfile.TemporaryDirectory[str]
    _out_dir: pathlib.Path
    _parts: dict[str, dict[str, object]]
    _summary: dict[str, object]

    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls._out_dir = pathlib.Path(cls._tmpdir.name)
        cls._parts = build_terminal_mcad.build_all_parts()
        cls._summary = build_terminal_mcad.build_and_export_assembly(
            output_dir=cls._out_dir,
            prebuilt_parts=cls._parts,
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmpdir.cleanup()

    def test_builder_uses_build123d_with_zero_fusion_imports(self) -> None:
        src = (MCAD_DIR / "build_terminal_mcad.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        imported_modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_modules.add(node.module)
        self.assertFalse(
            any(mod.startswith("adsk") for mod in imported_modules),
            msg=f"Unexpected Autodesk Fusion import found: {imported_modules}",
        )
        self.assertIn("build123d", imported_modules)

    def test_all_five_parts_single_valid_solid_and_rev_a_regression_parity(self) -> None:
        self.assertEqual(set(self._parts.keys()), set(REV_A_STEP_BASELINES.keys()))
        components_by_part = {comp["part_number"]: comp for comp in self._summary["components"]}

        for part_number, baseline in REV_A_STEP_BASELINES.items():
            shape = self._parts[part_number]["shape"]
            self.assertEqual(len(shape.solids()), 1, msg=f"{part_number} must be 1 solid body")
            self.assertTrue(shape.is_valid, msg=f"{part_number} B-Rep is not valid")

            bbox = shape.bounding_box()
            actual_vectors = {
                "bbox_min_mm": (bbox.min.X, bbox.min.Y, bbox.min.Z),
                "bbox_max_mm": (bbox.max.X, bbox.max.Y, bbox.max.Z),
                "size_mm": (bbox.size.X, bbox.size.Y, bbox.size.Z),
            }
            for field_name, got_vec in actual_vectors.items():
                for axis, got, expected in zip(("X", "Y", "Z"), got_vec, baseline[field_name]):
                    self.assertAlmostEqual(
                        got, expected, delta=0.001, msg=f"{part_number} {field_name}.{axis} drift"
                    )

            actual_vol_cm3 = shape.volume / 1000.0
            expected_vol_cm3 = float(baseline["volume_cm3"])
            vol_rel_err = abs(actual_vol_cm3 - expected_vol_cm3) / expected_vol_cm3
            self.assertLessEqual(
                vol_rel_err,
                0.005,
                msg=(
                    f"{part_number} volume drift {vol_rel_err:.4%}: "
                    f"got {actual_vol_cm3:.6f} cm^3 vs Rev A {expected_vol_cm3:.6f} cm^3"
                ),
            )

            actual_mass_g = float(components_by_part[part_number]["mass_g"])
            expected_mass_g = float(baseline["mass_g"])
            mass_rel_err = abs(actual_mass_g - expected_mass_g) / expected_mass_g
            self.assertLessEqual(
                mass_rel_err,
                0.005,
                msg=(
                    f"{part_number} mass drift {mass_rel_err:.4%}: "
                    f"got {actual_mass_g:.2f} g vs baseline {expected_mass_g:.2f} g"
                ),
            )

    def test_orthographic_2d_projection_has_zero_oblique_tilt(self) -> None:
        from build123d import Compound

        keeper_shape = self._parts["OWO-MAG-001"]["shape"]
        vis_right, _ = keeper_shape.project_to_viewport(
            (1.0, 0.0, 0.0), viewport_up=(0.0, 0.0, 1.0), look_at=(0.0, 0.0, 0.0)
        )
        right_size = Compound(children=list(vis_right)).bounding_box().size
        self.assertAlmostEqual(right_size.X, spec.KEEPER_FLANGE_DEPTH_MM, delta=0.05)
        self.assertAlmostEqual(right_size.Y, spec.KEEPER_HEIGHT_MM, delta=0.05)

        shell_shape = self._parts["OWO-V3-SHL-001"]["shape"]
        vis_front, _ = shell_shape.project_to_viewport(
            (0.0, -1.0, 0.0), viewport_up=(0.0, 0.0, 1.0), look_at=(0.0, 0.0, 0.0)
        )
        front_size = Compound(children=list(vis_front)).bounding_box().size
        self.assertAlmostEqual(front_size.X, spec.TERMINAL_WIDTH_MM, delta=0.05)
        self.assertAlmostEqual(front_size.Y, spec.TERMINAL_HEIGHT_MM - spec.DIFFUSER_TOP_Z_MM, delta=0.05)

    def test_zero_brep_interferences_and_fail_fast_on_overlap(self) -> None:
        from build123d import Box, Pos

        self.assertEqual(self._summary["interference_count"], 0)
        self.assertEqual(self._summary["coupon_keeper_interference_count"], 0)

        overlapping_parts = [
            {"part_number": "BOX-A", "name": "BoxA", "shape": Pos(0, 0, 0) * Box(10, 10, 10)},
            {"part_number": "BOX-B", "name": "BoxB", "shape": Pos(5, 0, 0) * Box(10, 10, 10)},
        ]
        with self.assertRaisesRegex(RuntimeError, "collision"):
            build_terminal_mcad.check_brep_interferences(overlapping_parts, "Synthetic_Overlap")

    def test_blind_magnet_dogbone_zero_clash_and_usbc_cable_clearances(self) -> None:
        from build123d import Box, BuildSketch, Locations, Plane, Pos, RectangleRounded, SlotOverall, extrude

        shell = self._parts["OWO-V3-SHL-001"]["shape"]
        base = self._parts["OWO-V3-BAS-001"]["shape"]
        diffuser = self._parts["OWO-V3-DIF-001"]["shape"]
        coupon = self._parts["OWO-V3-COUPON-001"]["shape"]

        # Verify 0.0000 mm^3 clash for flush & DP420 Ø8x3 N52 magnets + full vertical -Z insertion sweep.
        build_terminal_mcad.check_magnet_seating_and_sweep(shell, "OWO-V3-SHL-001")
        build_terminal_mcad.check_magnet_seating_and_sweep(coupon, "OWO-V3-COUPON-001")

        # Verify 0.50 mm solid 6061-T6 front skin behind Y=1.00 recess floor is 100% intact across magnet face.
        for side_sign in (-1.0, +1.0):
            skin_probe = Pos(side_sign * spec.MAGNET_X_OFFSET_MM, 1.25, spec.MAGNET_Z_CENTER_MM) * Box(
                spec.MAGNET_DIAMETER_MM, 0.48, 2.00
            )
            skin_vol = build_terminal_mcad._intersection_volume_mm3(shell, skin_probe)
            self.assertAlmostEqual(skin_vol, spec.MAGNET_DIAMETER_MM * 0.48 * 2.00, delta=0.05)

        # Verify BOTH USB-IF R2.3 max (12.35x6.50) and chunky braided (13.00x7.50) plugs clear J1 & J2.
        y_mouth = spec.PCB_WORLD_Y_MAX_MM
        y_overmold_front = y_mouth + 1.85
        for port_x in spec.REAR_USBC_X_OFFSETS_MM:
            for overmold_w, overmold_h, overmold_len, overmold_r in (
                (12.35, 6.50, 18.0, 2.0),
                (13.00, 7.50, 22.0, 2.5),
            ):
                xz_tip = Plane(origin=(0.0, y_overmold_front - 6.65, 0.0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
                with BuildSketch(xz_tip) as sk_t:
                    with Locations((port_x, 10.486)):
                        SlotOverall(8.25, 2.40)
                tongue = extrude(sk_t.sketch, amount=-6.65)
                xz_om = Plane(origin=(0.0, y_overmold_front, 0.0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
                with BuildSketch(xz_om) as sk_o:
                    with Locations((port_x, 10.486)):
                        RectangleRounded(overmold_w, overmold_h, overmold_r)
                cable = (tongue + extrude(sk_o.sketch, amount=-overmold_len)).clean()
                for target_name, target_shape in (
                    ("OWO-V3-SHL-001", shell),
                    ("OWO-V3-BAS-001", base),
                    ("OWO-V3-DIF-001", diffuser),
                ):
                    vol = build_terminal_mcad._intersection_volume_mm3(cable, target_shape)
                    self.assertLessEqual(
                        vol,
                        1e-4,
                        msg=f"Terminal USB-C clash at X={port_x} ({overmold_w}x{overmold_h}) vs {target_name}: {vol:.4f} mm^3",
                    )

    def test_worst_case_speaker_envelope_wire_keepout_and_retention_brep(self) -> None:
        """B-Rep regression (#136): WC 70.10x18.40x31.50 speaker + wire keepout clear; Z-datum & -Y stop engage."""
        shell = self._parts["OWO-V3-SHL-001"]["shape"]
        base = self._parts["OWO-V3-BAS-001"]["shape"]

        # 1. Worst-case CES-693118-34L200 housing (70.10 x 17.40 x 31.50 mm, excluding 1.0 mm EVA) + EVA (66.5 x 1.0 x 31.5)
        wc_housing = build_terminal_mcad._make_rounded_rect_prism_xy(
            -spec.SPEAKER_MAX_WIDTH_MM * 0.5,
            spec.SPEAKER_FRONT_Y_WC_MM,
            +spec.SPEAKER_MAX_WIDTH_MM * 0.5,
            spec.REAR_INNER_WEB_Y_MM - spec.SPEAKER_FACTORY_EVA_GASKET_THICKNESS_MM,
            2.0,
            spec.SPEAKER_Z_BOTTOM_MM,
            spec.SPEAKER_Z_BOTTOM_MM + spec.SPEAKER_MAX_HEIGHT_MM,
        )
        # Compliant T1.0 mm factory EVA gasket (65.60 mm chamfered/compressed span clears real R3.00 rear bevel fillets, #304).
        wc_eva = build_terminal_mcad._make_box_bounds(
            -32.80,
            spec.REAR_INNER_WEB_Y_MM - spec.SPEAKER_FACTORY_EVA_GASKET_THICKNESS_MM,
            spec.SPEAKER_Z_BOTTOM_MM,
            +32.80,
            spec.REAR_INNER_WEB_Y_MM - 0.05,
            spec.SPEAKER_Z_BOTTOM_MM + spec.SPEAKER_MAX_HEIGHT_MM,
        )
        for label, probe in (("wc_housing", wc_housing), ("wc_eva", wc_eva)):
            for target_name, target_shape in (("OWO-V3-SHL-001", shell), ("OWO-V3-BAS-001", base)):
                vol = build_terminal_mcad._intersection_volume_mm3(probe, target_shape)
                self.assertLessEqual(vol, 1e-4, msg=f"{label} clashes with {target_name}: {vol:.4f} mm^3")

        # 2. +X axial 30 AWG wire-exit bend keepout (2.50 mm deep past +35.05 mm WC speaker in wire-routing Z zone)
        wire_keepout = build_terminal_mcad._make_box_bounds(
            spec.SPEAKER_MAX_WIDTH_MM * 0.5,
            spec.SPEAKER_WIRE_CHANNEL_Y_MIN_MM + spec.SPEAKER_WIRE_CHANNEL_CORNER_RADIUS_MM + 0.05,
            spec.SPEAKER_Z_BOTTOM_MM,
            spec.SPEAKER_MAX_WIDTH_MM * 0.5 + 2.50,
            spec.SPEAKER_WIRE_CHANNEL_Y_MAX_MM - spec.SPEAKER_WIRE_CHANNEL_CORNER_RADIUS_MM - 0.05,
            spec.SPEAKER_WIRE_CHANNEL_Z_MAX_MM - 0.05,
        )
        wire_clash = build_terminal_mcad._intersection_volume_mm3(wire_keepout, shell)
        self.assertLessEqual(wire_clash, 1e-4, msg=f"+X wire keepout clashes with shell: {wire_clash:.4f} mm^3")

        # 3. Positive Z-datum support: Brass Base cradles engage speaker bottom at Z = 14.95 mm
        z_support_probe = build_terminal_mcad._make_box_bounds(
            -23.00, 53.50, spec.SPEAKER_Z_BOTTOM_MM - 0.20, +23.00, 62.00, spec.SPEAKER_Z_BOTTOM_MM
        )
        support_vol = build_terminal_mcad._intersection_volume_mm3(z_support_probe, base)
        self.assertGreater(support_vol, 5.0, msg="Brass Base missing positive Z-datum support under speaker")

        # 4. Positive -Y mechanical retention: Shell ceiling ribs sit directly in front of upper speaker face
        rib_probe = build_terminal_mcad._make_box_bounds(
            -22.00,
            spec.SPEAKER_RETENTION_RIB_Y_MIN_MM,
            spec.SPEAKER_RETENTION_RIB_Z_MIN_MM,
            +22.00,
            spec.SPEAKER_RETENTION_RIB_Y_MAX_MM,
            spec.SPEAKER_Z_TOP_MM,
        )
        rib_vol = build_terminal_mcad._intersection_volume_mm3(rib_probe, shell)
        self.assertGreater(rib_vol, 100.0, msg="Top Shell missing integral -Y speaker retention ribs")

    def test_cnc_shell_pockets_webbed_bosses_and_pcb_pogo_stackup_brep(self) -> None:
        """B-Rep regression (#181): webbed H1/H2 bosses, WC FR-4 PCB, WC pogo insulator, Pad tongue & Y=55.5 wire exit."""
        shell = self._parts["OWO-V3-SHL-001"]["shape"]

        # 1. H1/H2 bosses webbed solid forward to Y = 4.62 mm (zero 1.26 mm blind slot & zero ceiling undercut at Y=4.62).
        for hole_x, _ in spec.PCB_MOUNTING_HOLES_WORLD_XY_MM[:2]:
            web_probe = build_terminal_mcad._make_box_bounds(
                hole_x - 2.00,
                spec.MAGNET_CHANNEL_Y_MAX_MM + 0.05,
                spec.SHELL_M25_BOSS_Z_MIN_MM + 0.50,
                hole_x + 2.00,
                5.80,
                spec.FRONT_KEEPER_BAY_CEILING_Z_MM + 0.10,
            )
            web_vol = build_terminal_mcad._intersection_volume_mm3(web_probe, shell)
            expected_vol = 4.00 * (5.80 - (spec.MAGNET_CHANNEL_Y_MAX_MM + 0.05)) * (
                (spec.FRONT_KEEPER_BAY_CEILING_Z_MM + 0.10) - (spec.SHELL_M25_BOSS_Z_MIN_MM + 0.50)
            )
            self.assertAlmostEqual(
                web_vol,
                expected_vol,
                delta=0.25,
                msg=f"H1/H2 boss at X={hole_x} not webbed solid to front wall & ceiling (blind slot or undercut detected)",
            )

        # 2. Worst-case +0.16 mm FR-4 PCB (70.20 x 48.10 x 1.76 mm, R1.40 corners, Z=7.30..9.06 mm) clears shell 100%.
        wc_pcb = build_terminal_mcad._make_rounded_rect_prism_xy(
            -35.10,
            spec.PCB_WORLD_Y_ORIGIN_MM - 0.05,
            +35.10,
            spec.PCB_WORLD_Y_MAX_MM + 0.05,
            1.40,
            spec.PCB_Z_BOTTOM_MM,
            spec.PCB_Z_TOP_MM + 0.16,
        )
        pcb_clash = build_terminal_mcad._intersection_volume_mm3(wc_pcb, shell)
        self.assertLessEqual(pcb_clash, 1e-4, msg=f"WC +0.16 mm FR-4 PCB clashes with shell: {pcb_clash:.4f} mm^3")

        # 3. Worst-case Mill-Max 829 insulator (+0.34 mm Z stackup -> Z=8.90..11.78 mm) clears rounded pogo cutout.
        wc_pogo_insulator = build_terminal_mcad._make_box_bounds(
            -spec.POGO_CONNECTOR_WIDTH_MM * 0.5,
            -0.50,
            spec.PCB_Z_TOP_MM,
            +spec.POGO_CONNECTOR_WIDTH_MM * 0.5,
            spec.MAGNET_CHANNEL_Y_MAX_MM + 1.00,
            spec.POGO_INSULATOR_TOP_Z_MM + 0.34,
        )
        pogo_clash = build_terminal_mcad._intersection_volume_mm3(wc_pogo_insulator, shell)
        self.assertLessEqual(pogo_clash, 1e-4, msg=f"WC Mill-Max 829 insulator clashes with pogo cutout: {pogo_clash:.4f} mm^3")

        # 4. Mating OwO Pad tongue (47.80 x 9.40 x 0.95 mm, R2.00 corners) clears rounded front dock recess.
        from build123d import BuildSketch, Locations, RectangleRounded, extrude

        with BuildSketch(build_terminal_mcad._plane_xz(0.0)) as tongue_sketch:
            with Locations((0.0, 0.5 * (spec.DOCK_RECESS_Z_MIN_MM + spec.DOCK_RECESS_Z_MAX_MM))):
                RectangleRounded(spec.PAD_TONGUE_WIDTH_MM, spec.PAD_TONGUE_HEIGHT_MM, 2.00)
        pad_tongue = extrude(tongue_sketch.sketch, amount=-spec.PAD_TONGUE_PROTRUSION_MM)
        tongue_clash = build_terminal_mcad._intersection_volume_mm3(pad_tongue, shell)
        self.assertLessEqual(tongue_clash, 1e-4, msg=f"OwO Pad tongue clashes with front dock recess: {tongue_clash:.4f} mm^3")

        # 5. +X wire-exit channel clears CES-693118 lead exit centered at Y = 55.5 mm.
        lead_exit_probe = build_terminal_mcad._make_box_bounds(
            spec.SPEAKER_MAX_WIDTH_MM * 0.5,
            54.60,
            spec.SPEAKER_Z_BOTTOM_MM,
            spec.SPEAKER_WIRE_CHANNEL_X_MAX_MM - 0.05,
            56.40,
            spec.SPEAKER_WIRE_CHANNEL_Z_MAX_MM - 0.05,
        )
        lead_clash = build_terminal_mcad._intersection_volume_mm3(lead_exit_probe, shell)
        self.assertLessEqual(lead_clash, 1e-4, msg=f"+X Y=55.5 mm speaker lead probe clashes with shell: {lead_clash:.4f} mm^3")

    def test_issue_182_brep_rear_m14_bevel_datum_pads_dowel_bores_and_fab_notes(self) -> None:
        """B-Rep & fab-doc regression (#182): M1.4 >= 1.00 mm wall, blind dowel bores, solid datum pads, 5-axis notes."""
        from build123d import Cylinder, Pos

        shell = self._parts["OWO-V3-SHL-001"]["shape"]
        base = self._parts["OWO-V3-BAS-001"]["shape"]
        diffuser = self._parts["OWO-V3-DIF-001"]["shape"]

        # 1. Brass Base has blind press-fit dowel bores (Z=2.50..4.50) and Top Shell has shortened 3.00 mm bores (Z=6.70..9.70) (#182/#198).
        for dx, dy in spec.SHELL_TO_BASE_DOWEL_XY_MM:
            bore_void = Pos(dx, dy, 2.60) * Cylinder(0.90, 1.80, align=(build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.MIN))
            self.assertLessEqual(
                build_terminal_mcad._intersection_volume_mm3(bore_void, base),
                1e-4,
                msg=f"Brass Base missing blind dowel bore at ({dx}, {dy})",
            )
            floor_probe = Pos(dx, dy, 1.05) * Cylinder(0.90, 1.40, align=(build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.MIN))
            expected_floor = math.pi * (0.90**2) * 1.40
            self.assertAlmostEqual(
                build_terminal_mcad._intersection_volume_mm3(floor_probe, base),
                expected_floor,
                delta=0.05,
                msg=f"Brass Base blind dowel bore breaches >= 1.50 mm floor at ({dx}, {dy})",
            )
            protrusion_probe = Pos(dx, dy, 4.60) * Cylinder(0.90, 2.00, align=(build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.MIN))
            self.assertLessEqual(
                build_terminal_mcad._intersection_volume_mm3(protrusion_probe, base),
                1e-4,
                msg=f"Brass Base still has monolithic protruding dowel pin at ({dx}, {dy})",
            )
            shell_bore_void = Pos(dx, dy, 6.80) * Cylinder(0.90, 2.80, align=(build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.MIN))
            self.assertLessEqual(
                build_terminal_mcad._intersection_volume_mm3(shell_bore_void, shell),
                1e-4,
                msg=f"Top Shell missing 3.00 mm blind dowel bore at ({dx}, {dy})",
            )
            shell_above_bore = Pos(dx, dy, 9.85) * Cylinder(0.90, 1.20, align=(build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.MIN))
            expected_above = math.pi * (0.90**2) * 1.20
            self.assertAlmostEqual(
                build_terminal_mcad._intersection_volume_mm3(shell_above_bore, shell),
                expected_above,
                delta=0.05,
                msg=f"Top Shell dowel bore deeper than 3.00 mm (Z=9.70) at ({dx}, {dy})",
            )

        # 2. Brass Base PCB front datum pads are solid >= 1.20 mm thick and clear Diffuser Rim pockets.
        for px, py in spec.PCB_FRONT_DATUM_STOP_XY_MM:
            pad_probe = build_terminal_mcad._make_box_bounds(px - 1.10, py - 0.55, 5.10, px + 1.10, py + 0.55, 8.50)
            expected_pad = 2.20 * 1.10 * 3.40
            self.assertAlmostEqual(
                build_terminal_mcad._intersection_volume_mm3(pad_probe, base),
                expected_pad,
                delta=0.10,
                msg=f"Brass Base PCB datum pad at ({px}, {py}) not solid >= 1.20 mm",
            )

        # 3. Shell rear M1.4 tap drills at (+/-36.60, 64.60) have >= 1.00 mm solid Al radial wall & stop at 4.50 mm depth.
        for sx, sy in spec.REAR_CORNER_SCREW_XY_MM:
            tap_r = spec.REAR_CORNER_TAP_DRILL_MM * 0.5
            ring_outer = Pos(sx, sy, spec.DIFFUSER_TOP_Z_MM + 0.10) * Cylinder(
                tap_r + 0.99,
                spec.REAR_CORNER_DRILL_DEPTH_MM - 0.20,
                align=(build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.MIN),
            )
            ring_inner = Pos(sx, sy, spec.DIFFUSER_TOP_Z_MM + 0.05) * Cylinder(
                tap_r + 0.02,
                spec.REAR_CORNER_DRILL_DEPTH_MM,
                align=(build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.MIN),
            )
            wall_ring = ring_outer - ring_inner
            expected_ring = float(wall_ring.volume)
            actual_ring = build_terminal_mcad._intersection_volume_mm3(wall_ring, shell)
            self.assertAlmostEqual(
                actual_ring,
                expected_ring,
                delta=0.08,
                msg=f"Shell rear M1.4 tap at ({sx}, {sy}) violates >= 1.00 mm radial wall: {actual_ring:.3f}/{expected_ring:.3f} mm^3",
            )
            # Diffuser Rim rear M1.4 clearance hole is Ø1.60 at (+/-36.60, 64.60).
            dif_hole_void = Pos(sx, sy, spec.DIFFUSER_BOTTOM_Z_MM + 0.10) * Cylinder(
                0.75, 2.00, align=(build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.CENTER, build_terminal_mcad.Align.MIN)
            )
            self.assertLessEqual(
                build_terminal_mcad._intersection_volume_mm3(dif_hole_void, diffuser),
                1e-4,
                msg=f"Diffuser Rim missing Ø1.60 clearance hole at ({sx}, {sy})",
            )

        # 4. 5-axis CNC notes, anodize masking/reaming, grille exit-burr, magnet skin chatter, synced diffuser notes.
        shell_notes = (self._out_dir / "pcbway" / "02-cnc-aluminum-shell" / "DRAWING-NOTES.txt").read_text(encoding="utf-8")
        dif_notes = (self._out_dir / "pcbway" / "04-diffuser-rim" / "DRAWING-NOTES.txt").read_text(encoding="utf-8")
        fab_notes = (self._out_dir / "pcbway" / "FAB-NOTES-CNC.txt").read_text(encoding="utf-8")
        manifest = json.loads((self._out_dir / "pcbway" / "pcbway-cnc-manifest.json").read_text(encoding="utf-8"))

        self.assertIn("5-Axis CNC", shell_notes)
        self.assertNotIn("3-AXIS OPS", shell_notes)
        self.assertIn("ream", shell_notes.lower())
        self.assertIn("burr", shell_notes.lower())
        self.assertIn("chatter", shell_notes.lower())

        self.assertIn("5-Axis CNC", fab_notes)
        self.assertIn("ream", fab_notes.lower())
        self.assertIn("burr", fab_notes.lower())
        self.assertIn("chatter", fab_notes.lower())

        self.assertIn("Ø1.60", dif_notes)
        self.assertIn("M1.4", dif_notes)
        self.assertNotIn("Ø2.20", dif_notes)
        self.assertNotIn("M2.0", dif_notes)

        shell_manifest = next(p for p in manifest["parts"] if p["part_number"] == "OWO-V3-SHL-001")
        self.assertIn("5-Axis CNC", shell_manifest["process"])
        self.assertIn("ISO 2338", json.dumps(manifest))

        # 5. Wrapped 2D CNC PDF drawing callouts stay <= 64 chars and strictly inside A4 notes box Y bounds.
        grille_count = len(spec.generate_rear_grille_hole_centers())
        notes_height = 127.0
        header_h = 6.5
        for part_number in build_terminal_mcad.ALL_PART_NUMBERS:
            callouts = build_terminal_mcad._drawing_callouts_for_part(part_number, grille_count)["callouts"]
            wrapped = build_terminal_mcad._wrap_drawing_callouts(callouts, max_width=60)
            self.assertGreater(len(wrapped), 0)
            for line in wrapped:
                self.assertLessEqual(
                    len(line),
                    64,
                    msg=f"{part_number} wrapped PDF callout exceeds 64 chars ({len(line)}): {line!r}",
                )
            line_step = min(4.2, (notes_height - header_h - 3.0) / max(len(wrapped), 1))
            last_y_rel = header_h + len(wrapped) * line_step
            self.assertLessEqual(
                last_y_rel,
                notes_height - 2.0,
                msg=f"{part_number} wrapped PDF callouts overflow notes box bottom ({last_y_rel:.2f} > {notes_height - 2.0})",
            )

    def test_step_validation_fails_fast_on_empty_or_wrong_solid_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_step = pathlib.Path(tmpdir) / "empty.step"
            bad_step.write_text("ISO-10303-21;\nEND-ISO-10303-21;\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "MANIFOLD_SOLID_BREP"):
                build_terminal_mcad.validate_step_file(bad_step)

            one_solid = pathlib.Path(tmpdir) / "one.step"
            one_solid.write_text("MANIFOLD_SOLID_BREP('only_one');\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "expected 4"):
                build_terminal_mcad.validate_step_file(one_solid, expected_solids=4)

    def test_exported_bundle_has_steps_2d_pdfs_sha256_foss_signoff_and_pcbway_validator_green(self) -> None:
        exported_files = list(self._summary["exported_files"])
        self.assertFalse(any(f.endswith(".f3d") for f in exported_files))
        self.assertTrue(any(f.endswith(".stl") for f in exported_files))
        self.assertTrue(any(f.endswith(".obj") for f in exported_files))

        asm_step = self._out_dir / "OwO-Terminal-S1-Audio-V3-Assembly.step"
        build_terminal_mcad.validate_step_file(asm_step, expected_solids=4)

        expected_pdfs = (
            "pcbway/02-cnc-aluminum-shell/OWO-V3-SHL-001.pdf",
            "pcbway/03-cnc-weighted-base/OWO-V3-BAS-001.pdf",
            "pcbway/04-diffuser-rim/OWO-V3-DIF-001.pdf",
            "pcbway/05-steel-keeper/OWO-MAG-001.pdf",
            "pcbway/06-dock-test-coupon/OWO-V3-COUPON-001.pdf",
        )
        for rel_pdf in expected_pdfs:
            pdf_path = self._out_dir / rel_pdf
            self.assertTrue(pdf_path.is_file(), msg=f"Missing 2D CNC drawing PDF: {rel_pdf}")
            raw_pdf = pdf_path.read_bytes()
            self.assertTrue(raw_pdf.startswith(b"%PDF-"), msg=f"{rel_pdf} is not a valid PDF")
            self.assertGreater(len(raw_pdf), 4096, msg=f"{rel_pdf} is unexpectedly tiny")
            self.assertIn(rel_pdf, exported_files)

        rel_dxf = "pcbway/05-steel-keeper/OWO-MAG-001-flat.dxf"
        dxf_path = self._out_dir / rel_dxf
        self.assertTrue(dxf_path.is_file(), msg=f"Missing keeper flat-pattern DXF: {rel_dxf}")
        self.assertIn(rel_dxf, exported_files)
        import ezdxf

        dxf_doc = ezdxf.readfile(str(dxf_path))
        self.assertEqual(dxf_doc.header["$INSUNITS"], 4)
        self.assertIn("OUTLINE", dxf_doc.layers)
        self.assertIn("BEND_CENTERLINE", dxf_doc.layers)
        msp = dxf_doc.modelspace()
        circles = list(msp.query('CIRCLE[layer=="OUTLINE"]'))
        bend_lines = list(msp.query('LINE[layer=="BEND_CENTERLINE"]'))
        self.assertEqual(len(circles), 2)
        self.assertEqual(len(bend_lines), 2)
        for circle in circles:
            self.assertAlmostEqual(circle.dxf.radius, 0.5 * spec.KEEPER_SCREW_CLEARANCE_DRILL_MM, places=3)

        keeper_notes = (self._out_dir / "pcbway" / "05-steel-keeper" / "DRAWING-NOTES.txt").read_text(
            encoding="utf-8"
        )
        self.assertIn("4.75 mm from OML", keeper_notes)
        self.assertIn("K=0.42", keeper_notes)
        self.assertIn("OWO-MAG-001-flat.dxf", keeper_notes)
        self.assertNotIn("Y = 8.75", keeper_notes)
        self.assertNotIn(f"Y = {spec.KEEPER_SCREW_Y_MM:.2f}", keeper_notes)

        keeper_callouts = " ".join(build_terminal_mcad._drawing_callouts_for_part("OWO-MAG-001", 100)["callouts"])
        self.assertIn("4.75 mm from OML", keeper_callouts)
        self.assertIn("K=0.42", keeper_callouts)
        self.assertNotIn("Y=8.75", keeper_callouts)
        self.assertNotIn(f"Y={spec.KEEPER_SCREW_Y_MM:.2f}", keeper_callouts)

        signoff_path = self._out_dir / "mcad-signoff.json"
        self.assertTrue(signoff_path.is_file())
        signoff = json.loads(signoff_path.read_text(encoding="utf-8"))
        self.assertEqual(signoff["engine"], "build123d")
        self.assertNotIn("cloud_saved", signoff)
        for comp in signoff["components"]:
            self.assertNotIn("fusion_material", comp)
            self.assertNotIn("fusion_mass_g", comp)
            self.assertGreater(comp["mass_g"], 0.0)

        # Verify every recorded SHA-256 digest matches the exported file on disk.
        self.assertEqual(set(signoff["exported_sha256"].keys()), set(exported_files))
        for rel_path, expected_digest in signoff["exported_sha256"].items():
            actual_digest = hashlib.sha256((self._out_dir / rel_path).read_bytes()).hexdigest()
            self.assertEqual(actual_digest, expected_digest, msg=f"SHA-256 mismatch on {rel_path}")

        # Verify PCBWay package validator check_cnc_dir passes with 0 errors across all CNC folders.
        validator = _load_pcbway_validator()
        errors: list[str] = []
        for dirname in (
            "02-cnc-aluminum-shell",
            "03-cnc-weighted-base",
            "04-diffuser-rim",
            "05-steel-keeper",
            "06-dock-test-coupon",
        ):
            validator.check_cnc_dir(self._out_dir / "pcbway" / dirname, errors)
        self.assertEqual(errors, [], msg=f"PCBWay CNC validation errors: {errors}")

    def test_offline_manufacturing_pack_and_cli_analytical_fallback(self) -> None:
        fab_notes = (self._out_dir / "pcbway" / "FAB-NOTES-CNC.txt").read_text(encoding="utf-8")
        report = (self._out_dir / "mcad-verification-report.md").read_text(encoding="utf-8")
        manifest = json.loads(
            (self._out_dir / "pcbway" / "pcbway-cnc-manifest.json").read_text(encoding="utf-8")
        )
        for doc in (fab_notes, report):
            self.assertIn("GATE 1 #22 HOLD", doc)
            self.assertIn("10.17 mm", doc)
            self.assertIn("48.00", doc)
            self.assertIn("CES-693118-34L200", doc)
            self.assertIn("0.83", doc)
        self.assertEqual(len(manifest["parts"]), 6)
        self.assertTrue(all(part["mass_source"] == "build123d_brep" for part in manifest["parts"]))
        self.assertGreater(manifest["cost_summary_usd"]["qty_10_25_total_per_unit"], 35.0)
        self.assertLess(manifest["cost_summary_usd"]["qty_10_25_total_per_unit"], 48.0)

        # CLI --generate-pack on an empty directory must cleanly emit analytical estimates.
        with tempfile.TemporaryDirectory() as fallback_dir:
            exit_code = build_terminal_mcad.main(["--generate-pack", "--output-dir", fallback_dir])
            self.assertEqual(exit_code, 0)
            fallback_manifest = json.loads(
                (pathlib.Path(fallback_dir) / "pcbway" / "pcbway-cnc-manifest.json").read_text(encoding="utf-8")
            )
            self.assertTrue(all(part["mass_source"] == "analytical_estimate" for part in fallback_manifest["parts"]))

        # Partial/malformed signoff dict must fail fast instead of mislabeling analytical estimates.
        with tempfile.TemporaryDirectory() as bad_dir:
            with self.assertRaises(ValueError):
                build_terminal_mcad.generate_offline_manufacturing_pack(
                    pathlib.Path(bad_dir), mcad_signoff={"components": []}
                )


class TestTerminalMjfPa12PrototypeShell(unittest.TestCase):
    """Verify dedicated DFM-compliant HP MJF PA12 prototype shell variant (OWO-V3-SHL-001-MJF, #137)."""

    def test_mjf_dfm_audit_walls_bosses_and_mating_clearances(self) -> None:
        mjf = spec.MJF_SHELL_SPEC
        audit = spec.audit_mjf_dfm()
        self.assertTrue(audit["passed"], msg=f"Terminal MJF DFM audit failed: {audit['failures']}")

        # All walls >= 0.80 mm (blind magnet front skin, recess top lip, rear grille ligament, boss walls).
        self.assertGreaterEqual(mjf["magnet_front_skin_mm"], 0.80)
        self.assertGreater(mjf["magnet_front_skin_mm"], spec.MAGNET_FRONT_SKIN_MM)
        self.assertGreaterEqual(audit["recess_top_lip_normal_mm"], 0.80)
        self.assertGreaterEqual(
            mjf["rear_grille_hex_pitch_mm"] - mjf["rear_grille_hole_diameter_mm"],
            0.80,
        )

        # M2.5 (H1/H2) and M2 (keeper) brass heat-set insert pilot bores and >= 0.80 mm boss walls.
        self.assertGreaterEqual(mjf["m25_heatset_pilot_mm"], 3.90)
        self.assertLessEqual(mjf["m25_heatset_pilot_mm"], 4.20)
        self.assertGreaterEqual(0.5 * (mjf["m25_boss_od_mm"] - mjf["m25_heatset_pilot_mm"]), 1.00)
        self.assertGreaterEqual(mjf["m2_heatset_pilot_mm"], 3.10)
        self.assertLessEqual(mjf["m2_heatset_pilot_mm"], 3.30)
        self.assertGreaterEqual(0.5 * (mjf["m2_keeper_boss_od_mm"] - mjf["m2_heatset_pilot_mm"]), 0.80)
        self.assertGreaterEqual(audit["mjf_keeper_boss_bend_clearance_mm"], 0.13)
        self.assertGreaterEqual(audit["pcb_lower_front_wall_mm"], 0.80)
        self.assertGreaterEqual(audit["pcb_front_clearance_mm"], 0.18)

        # +0.15-0.20 mm/side mating clearances over CNC nominal.
        for label, delta in (
            ("dock_recess_width", 0.5 * (mjf["dock_recess_width_mm"] - spec.DOCK_RECESS_WIDTH_MM)),
            ("dock_recess_bottom", spec.DOCK_RECESS_Z_MIN_MM - mjf["dock_recess_z_min_mm"]),
            ("dock_recess_depth", mjf["dock_recess_depth_mm"] - spec.DOCK_RECESS_DEPTH_MM),
            ("pogo_cutout_width", 0.5 * (mjf["pogo_cutout_width_mm"] - spec.POGO_CUTOUT_WIDTH_MM)),
            ("magnet_channel_width", 0.5 * (mjf["magnet_channel_width_mm"] - spec.MAGNET_CHANNEL_WIDTH_MM)),
            ("magnet_channel_depth", mjf["magnet_channel_depth_mm"] - spec.MAGNET_CHANNEL_DEPTH_MM),
            ("amoled_outer_width", 0.5 * (mjf["display_outer_pocket_width_mm"] - spec.DISPLAY_OUTER_POCKET_WIDTH_MM)),
            ("amoled_inner_width", 0.5 * (mjf["display_inner_cradle_width_mm"] - spec.DISPLAY_INNER_CRADLE_WIDTH_MM)),
            ("usbc_portal_width", 0.5 * (mjf["rear_usbc_portal_width_mm"] - spec.REAR_USBC_PORTAL_WIDTH_MM)),
        ):
            self.assertGreaterEqual(delta, 0.15, msg=f"{label} MJF clearance {delta:.3f} mm < 0.15 mm")
            self.assertLessEqual(delta, 0.20, msg=f"{label} MJF clearance {delta:.3f} mm > 0.20 mm")

    def test_mjf_shell_brep_distinct_exports_and_pcbway_validator_green(self) -> None:
        cnc_shell = build_terminal_mcad.build_top_shell()
        mjf_shell = build_terminal_mcad.build_top_shell_mjf()
        self.assertEqual(len(mjf_shell.solids()), 1)
        self.assertNotAlmostEqual(float(cnc_shell.volume), float(mjf_shell.volume), places=1)

        # Verify committed 05-mjf-prototype exports exist, are distinct from CNC STEP, and pass validator GREEN.
        cnc_step = MCAD_DIR / "pcbway" / "02-cnc-aluminum-shell" / "OWO-V3-SHL-001.step"
        mjf_dir = MCAD_DIR / "pcbway" / "05-mjf-prototype"
        mjf_step = mjf_dir / "OWO-V3-SHL-001-MJF.step"
        mjf_stl = mjf_dir / "OWO-V3-SHL-001-MJF.stl"
        mjf_3mf = mjf_dir / "OWO-V3-SHL-001-MJF.3mf"
        for artifact in (mjf_step, mjf_stl, mjf_3mf):
            self.assertTrue(artifact.is_file(), msg=f"Missing MJF export: {artifact}")
            self.assertGreater(artifact.stat().st_size, 1024, msg=f"Empty/tiny MJF export: {artifact}")

        build_terminal_mcad.validate_step_file(mjf_step, expected_solids=1)
        cnc_sha = hashlib.sha256(cnc_step.read_bytes()).hexdigest()
        mjf_sha = hashlib.sha256(mjf_step.read_bytes()).hexdigest()
        self.assertNotEqual(cnc_sha, mjf_sha, msg="MJF STEP must differ from CNC aluminum STEP")

        # Zero *-MJF.stl duplicates may pollute 02-cnc-aluminum-shell/ (#178).
        cnc_shell_dir = MCAD_DIR / "pcbway" / "02-cnc-aluminum-shell"
        self.assertEqual(
            list(cnc_shell_dir.glob("*-MJF.stl")),
            [],
            msg="02-cnc-aluminum-shell/ must not contain duplicate *-MJF.stl meshes",
        )

        validator = _load_pcbway_validator()
        errors: list[str] = []
        validator.check_mjf_dir(mjf_dir, errors)
        self.assertEqual(errors, [], msg=f"PCBWay MJF validation errors: {errors}")

    def test_mjf_dock_test_coupon_brep_zero_interference_and_exports(self) -> None:
        """Verify MJF/FDM-compliant Gate 1 dock test coupon (OWO-V3-COUPON-001-MJF, #178)."""
        from build123d import Pos

        cnc_coupon = build_terminal_mcad.build_dock_test_coupon()
        mjf_coupon = build_terminal_mcad.build_dock_test_coupon_mjf()
        self.assertTrue(mjf_coupon.is_valid)
        self.assertEqual(len(mjf_coupon.solids()), 1)
        self.assertNotAlmostEqual(float(cnc_coupon.volume), float(mjf_coupon.volume), places=1)

        bb = mjf_coupon.bounding_box()
        self.assertAlmostEqual(float(bb.size.X), spec.DOCK_TEST_COUPON_SPEC["width_mm"], places=2)
        self.assertAlmostEqual(float(bb.size.Y), spec.DOCK_TEST_COUPON_SPEC["depth_mm"], places=2)
        self.assertAlmostEqual(float(bb.size.Z), spec.DOCK_TEST_COUPON_SPEC["height_mm"], places=2)

        keeper_mjf = build_terminal_mcad.build_steel_keeper().moved(
            Pos(0.0, spec.MJF_SHELL_SPEC["keeper_y_shift_mm"], 0.0)
        )
        overlap = build_terminal_mcad._intersection_volume_mm3(mjf_coupon, keeper_mjf)
        self.assertLessEqual(
            overlap,
            1e-4,
            msg=f"OWO-V3-COUPON-001-MJF interferes with shifted OWO-MAG-001: {overlap:.6f} mm^3",
        )

        coupon_dir = MCAD_DIR / "pcbway" / "06-dock-test-coupon"
        cnc_step = coupon_dir / "OWO-V3-COUPON-001.step"
        mjf_step = coupon_dir / "OWO-V3-COUPON-001-MJF.step"
        mjf_stl = coupon_dir / "OWO-V3-COUPON-001-MJF.stl"
        mjf_3mf = coupon_dir / "OWO-V3-COUPON-001-MJF.3mf"
        for artifact in (mjf_step, mjf_stl, mjf_3mf):
            self.assertTrue(artifact.is_file(), msg=f"Missing Terminal MJF coupon export: {artifact}")
            self.assertGreater(artifact.stat().st_size, 1024, msg=f"Empty/tiny Terminal MJF coupon export: {artifact}")
        build_terminal_mcad.validate_step_file(mjf_step, expected_solids=1)
        self.assertNotEqual(
            hashlib.sha256(cnc_step.read_bytes()).hexdigest(),
            hashlib.sha256(mjf_step.read_bytes()).hexdigest(),
            msg="MJF coupon STEP must differ from CNC coupon STEP",
        )

        signoff = json.loads((MCAD_DIR / "mcad-signoff.json").read_text(encoding="utf-8"))
        self.assertIn("mjf_coupon", signoff)
        self.assertEqual(signoff["mjf_coupon"]["part_number"], "OWO-V3-COUPON-001-MJF")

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
                self.assertIn(token, notes, msg=f"Terminal {label}/PRINT-NOTES.txt missing '{token}'")
        for token in ("94180A321", "4.00", "M1.4", "1.20 mm", "36.60", "64.60"):
            self.assertIn(token, mjf_notes, msg=f"Terminal 05-mjf-prototype/PRINT-NOTES.txt missing '{token}'")
        self.assertIn("OWO-V3-COUPON-001-MJF", coupon_notes)
        self.assertIn("0.12 mm", coupon_notes)

        board_toml = (MCAD_DIR.parent.parent / "owo-board.toml").read_text(encoding="utf-8")
        self.assertIn(
            'mjf_stl = "hardware/mcad/owo-terminal/pcbway/05-mjf-prototype/OWO-V3-SHL-001-MJF.stl"',
            board_toml,
        )
        self.assertNotIn("02-cnc-aluminum-shell/OWO-V3-SHL-001-MJF.stl", board_toml)
        self.assertIn("OWO-V3-COUPON-001-MJF.step", board_toml)

    def test_mjf_shell_brep_zero_interference_with_mates(self) -> None:
        """Full OpenCASCADE B-Rep .intersect() check for OWO-V3-SHL-001-MJF against all internal/external mates (#177)."""
        from build123d import Pos

        mjf_shell = build_terminal_mcad.build_top_shell_mjf()
        base = build_terminal_mcad.build_brass_base()
        diffuser = build_terminal_mcad.build_diffuser_rim()
        keeper_mjf = build_terminal_mcad.build_steel_keeper().moved(
            Pos(0.0, spec.MJF_SHELL_SPEC["keeper_y_shift_mm"], 0.0)
        )
        pcb_wc = build_terminal_mcad._make_rounded_rect_prism_xy(
            -35.10,
            spec.PCB_WORLD_Y_ORIGIN_MM - 0.05,
            35.10,
            spec.PCB_WORLD_Y_MAX_MM + 0.05,
            1.40,
            spec.PCB_Z_BOTTOM_MM,
            spec.PCB_Z_TOP_MM + 0.16,
        )
        for mate_name, mate_shape in (
            ("OWO-MAG-001-MJF-SHIFTED", keeper_mjf),
            ("OWO-V3-PCB-WC", pcb_wc),
            ("OWO-V3-BAS-001", base),
            ("OWO-V3-DIF-001", diffuser),
        ):
            overlap = build_terminal_mcad._intersection_volume_mm3(mjf_shell, mate_shape)
            self.assertLessEqual(
                overlap,
                1e-4,
                msg=f"OWO-V3-SHL-001-MJF interferes with {mate_name}: {overlap:.6f} mm^3",
            )

    def test_issue_188_diffuser_wall_blowout_z_stops_esc_notes_and_plinth_stackup(self) -> None:
        """Regression test (#188): >=1.00 mm PC walls, brass Z-stops, PC float, ESC/anneal/mask notes, honest plinth RSS."""
        # 1. Zero < 1.00 mm polycarbonate walls around front dowels, rear M1.4 screws, datum pads, and brass Z-stops.
        outer_x = spec.DIFFUSER_OUTER_WIDTH_MM * 0.5
        outer_y_min = spec.DIFFUSER_INSET_MM
        outer_y_max = spec.TERMINAL_DEPTH_MM - spec.DIFFUSER_INSET_MM

        dowel_x = abs(spec.SHELL_TO_BASE_DOWEL_XY_MM[0][0])
        dowel_y = spec.SHELL_TO_BASE_DOWEL_XY_MM[0][1]
        dowel_cut_r = (spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM + 0.05) * 0.5
        self.assertGreaterEqual(outer_x - dowel_x - dowel_cut_r, 1.00 - 1e-6)
        self.assertGreaterEqual(dowel_y - outer_y_min - dowel_cut_r, 1.00 - 1e-6)

        rc_x = abs(spec.REAR_CORNER_SCREW_XY_MM[0][0])
        rc_y = spec.REAR_CORNER_SCREW_XY_MM[0][1]
        rc_r = spec.REAR_CORNER_CLEARANCE_DRILL_MM * 0.5
        self.assertGreaterEqual(outer_x - rc_x - rc_r, 1.00 - 1e-6)
        self.assertGreaterEqual(outer_y_max - rc_y - rc_r, 1.00 - 1e-6)
        self.assertGreaterEqual(rc_x - spec.DIFFUSER_INNER_WIDTH_MM * 0.5 - rc_r, 1.00 - 1e-6)
        self.assertGreaterEqual(rc_y - spec.DIFFUSER_INNER_Y_MAX_MM - rc_r, 1.00 - 1e-6)

        # 2. Metal-to-metal brass Z-stops carry clamp load to Z=6.70 mm while PC diffuser floats with >=0.05 mm axial clearance.
        self.assertGreaterEqual(spec.DIFFUSER_AXIAL_FLOAT_CLEARANCE_MM, 0.05 - 1e-6)
        self.assertAlmostEqual(
            spec.DIFFUSER_BODY_TOP_Z_MM,
            spec.DIFFUSER_TOP_Z_MM - spec.DIFFUSER_AXIAL_FLOAT_CLEARANCE_MM,
            places=4,
        )
        diffuser = build_terminal_mcad.build_diffuser_rim()
        base = build_terminal_mcad.build_brass_base()
        shell = build_terminal_mcad.build_top_shell()
        self.assertAlmostEqual(float(diffuser.bounding_box().max.Z), spec.DIFFUSER_BODY_TOP_Z_MM, delta=0.005)
        self.assertLessEqual(build_terminal_mcad._intersection_volume_mm3(base, diffuser), 1e-4)
        self.assertLessEqual(build_terminal_mcad._intersection_volume_mm3(shell, diffuser), 1e-4)
        self.assertLessEqual(build_terminal_mcad._intersection_volume_mm3(shell, base), 1e-4)

        # Probe all 4 brass Z-stop pads just below Z=6.70 mm to prove solid brass rises to Datum A under solid aluminum.
        for x0, y0, x1, y1 in spec.BRASS_Z_STOP_PADS_XY_BOUNDS_MM:
            pad_probe = build_terminal_mcad._make_box_bounds(
                x0 + 0.05, y0 + 0.05, spec.DIFFUSER_TOP_Z_MM - 0.10, x1 - 0.05, y1 - 0.05, spec.DIFFUSER_TOP_Z_MM - 0.01
            )
            self.assertGreater(
                build_terminal_mcad._intersection_volume_mm3(base, pad_probe),
                0.05,
                msg=f"Missing brass Z-stop pad at ({x0}, {y0})..({x1}, {y1})",
            )
            self.assertLessEqual(
                build_terminal_mcad._intersection_volume_mm3(diffuser, pad_probe),
                1e-4,
                msg=f"Diffuser collides with brass Z-stop pad at ({x0}, {y0})..({x1}, {y1})",
            )

        # 3. Honest unpaired vs paired same-lot COTS plinth stackup (#188/#304).
        stackups = spec.compute_tolerance_stackups()
        self.assertGreaterEqual(stackups["light_bar_z450_step"]["unpaired_relative_rss_mm"], 0.18)
        self.assertLessEqual(stackups["light_bar_z450_step"]["unpaired_relative_rss_mm"], 0.28)
        self.assertGreaterEqual(stackups["light_bar_z670_step"]["unpaired_relative_rss_mm"], 0.19)
        self.assertLessEqual(stackups["light_bar_z670_step"]["unpaired_relative_rss_mm"], 0.28)
        self.assertLess(stackups["light_bar_z450_step"]["paired_same_lot_relative_rss_mm"], 0.10)
        self.assertLess(stackups["light_bar_z670_step"]["paired_same_lot_relative_rss_mm"], 0.12)

        # 4. Drawing notes and FAB-NOTES-CNC.txt dynamically match M1.4 and mandate PC ESC ban, 120 C anneal, & Z-face masking.
        pcbway_dir = MCAD_DIR / "pcbway"
        fab_notes = (pcbway_dir / "FAB-NOTES-CNC.txt").read_text(encoding="utf-8")
        dif_notes = (pcbway_dir / "04-diffuser-rim" / "DRAWING-NOTES.txt").read_text(encoding="utf-8")
        self.assertNotIn("2.20", dif_notes)
        self.assertIn(f"{spec.REAR_CORNER_CLEARANCE_DRILL_MM:.2f}", dif_notes)
        self.assertIn("M1.4", dif_notes)
        for label, text in (("FAB-NOTES-CNC.txt", fab_notes), ("04-diffuser-rim/DRAWING-NOTES.txt", dif_notes)):
            for token in ("Loctite", "120", "anneal", "Mask", "Z-stop"):
                self.assertIn(token.lower(), text.lower(), msg=f"Terminal {label} missing '{token}'")

    def test_issue_176_cover_glass_gaskets_and_cots_templates(self) -> None:
        """Regression (#176): 07-cover-glass fab pack, Poron/speaker preload stackups, COTS DXFs & BOM lock."""
        pcbway_dir = MCAD_DIR / "pcbway"

        # 1. Custom optical cover glass fabrication package (07-cover-glass/) + manifest registration.
        glass_dir = pcbway_dir / "07-cover-glass"
        for fname in (
            "OWO-V3-GLS-001.step",
            "OWO-V3-GLS-001.pdf",
            "OWO-V3-GLS-001-bezel-mask.dxf",
            "OWO-V3-GLS-001-bezel-mask.svg",
            "DRAWING-NOTES.txt",
        ):
            fpath = glass_dir / fname
            self.assertTrue(fpath.is_file() and fpath.stat().st_size > 0, msg=f"Missing/empty {fpath}")

        manifest = json.loads((pcbway_dir / "pcbway-cnc-manifest.json").read_text(encoding="utf-8"))
        glass_entry = next((p for p in manifest["parts"] if p["part_number"] == "OWO-V3-GLS-001"), None)
        self.assertIsNotNone(glass_entry, msg="OWO-V3-GLS-001 not registered in pcbway-cnc-manifest.json")
        self.assertEqual(glass_entry["folder"], "07-cover-glass")
        self.assertEqual(glass_entry["envelope_mm"], [53.56, 40.72, 0.55])

        # 2. AMOLED Poron + VHB/OCA stackup (min > 0% zero rattle, nom < 50%, Note 7 > 0.30 mm) & speaker preload.
        stackups = spec.compute_tolerance_stackups()
        rear_gap = stackups["amoled_tier2_rear_gap"]
        self.assertGreater(rear_gap["wc_min_poron_compression_pct"], 0.0)
        self.assertLess(rear_gap["nom_poron_compression_pct"], 50.0)
        self.assertLessEqual(rear_gap["rss_max_poron_compression_pct"], 55.0)
        self.assertGreater(rear_gap["oca_optional_rss_min_gap_mm"], 0.30)

        spk = stackups["rear_speaker_eva_preload"]
        self.assertGreater(spk["preload_wc_min_mm"], 0.0)
        self.assertGreater(spk["preload_nom_mm"], 0.0)
        self.assertLess(spk["combined_stack_wc_max_compression_pct"], 50.0)

        # 3. COTS cut templates (08-cots-cut-templates/) + same-sheet-lot & EVT screw-access notes.
        cots_dir = pcbway_dir / "08-cots-cut-templates"
        for fname in (
            "OWO-V3-FOOT-001-silicone-foot.dxf",
            "OWO-V3-PORON-AMOLED-001.dxf",
            "OWO-V3-PORON-SPK-PRELOAD-001.dxf",
            "OWO-V3-VHB-AMOLED-001.dxf",
            "CUT-TEMPLATE-NOTES.txt",
        ):
            fpath = cots_dir / fname
            self.assertTrue(fpath.is_file() and fpath.stat().st_size > 0, msg=f"Missing/empty {fpath}")

        # 4. AGENTS.md & hardware/BOM.md doc/MPN/carry-over syncs.
        repo_root = MCAD_DIR.parents[2]
        agents_text = (repo_root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("0.45 mm` Poron", agents_text)
        self.assertIn("1.00 mm` Rogers `PORON 4701-30`", agents_text)

        bom_text = (repo_root / "hardware" / "BOM.md").read_text(encoding="utf-8")
        for token in (
            "OWO-V3-GLS-001",
            "4701-30-20020-04",
            "4701-30-20039-04",
            "3M VHB 4914",
            "2281-DP420BLACK50ML-ND",
            "same-sheet-lot",
            "1-hand",
            "45.0 × 7.5 × 7.9 mm",
            "ISO 2338 Ø2.00 m6 × 6.0 mm",
        ):
            self.assertIn(token, bom_text, msg=f"hardware/BOM.md missing '{token}'")
        self.assertNotIn("45.0 × 6.5 × 7.9 mm", bom_text)
        self.assertNotIn("ISO 2338 Ø2.00 m6 × 8.0 mm", bom_text)

    def test_issue_184_thermal_tim_pad_compression_keepouts_and_bom(self) -> None:
        """Regression (#184): 2.50 mm 3 W/m·K silicone TIM pad compression, keepouts, fab notes, manifest & BOM."""
        # 1. Locked TIM pad dimensions & world placement on Z=5.20..7.30 mm brass ballast.
        self.assertAlmostEqual(spec.THERMAL_TIM_PAD_WIDTH_MM, 25.00, places=3)
        self.assertAlmostEqual(spec.THERMAL_TIM_PAD_DEPTH_MM, 15.00, places=3)
        self.assertAlmostEqual(spec.THERMAL_TIM_PAD_THICKNESS_MM, 2.50, places=3)
        self.assertAlmostEqual(spec.THERMAL_TIM_PAD_CONDUCTIVITY_W_MK, 3.0, places=2)
        self.assertAlmostEqual(spec.THERMAL_TIM_PAD_Z_BOTTOM_MM, spec.BRASS_BALLAST_TOP_Z_MM, places=3)
        self.assertAlmostEqual(spec.THERMAL_TIM_PAD_Z_TOP_COMPRESSED_MM, spec.PCB_Z_BOTTOM_MM, places=3)
        self.assertGreater(spec.THERMAL_TIM_PAD_X_MIN_MM, -spec.BRASS_BALLAST_WIDTH_MM * 0.5)
        self.assertLess(spec.THERMAL_TIM_PAD_X_MAX_MM, spec.BRASS_BALLAST_WIDTH_MM * 0.5)
        self.assertGreater(spec.THERMAL_TIM_PAD_Y_MIN_MM, spec.BRASS_BALLAST_Y_MIN_MM)
        self.assertLess(spec.THERMAL_TIM_PAD_Y_MAX_MM, spec.PCB_WORLD_Y_MAX_MM)

        # 2. Compression ratio: 10-30% nominal & PCB/standoff WC stackup; >0% & <=30% full datasheet WC.
        stackups = spec.compute_tolerance_stackups()
        self.assertIn("thermal_tim_pad_compression", stackups)
        tim = stackups["thermal_tim_pad_compression"]
        self.assertAlmostEqual(tim["nominal_gap_mm"], 2.10, places=3)
        self.assertAlmostEqual(tim["nominal_compression_pct"], 16.0, places=1)
        self.assertGreaterEqual(tim["nominal_compression_pct"], spec.THERMAL_TIM_PAD_MIN_COMPRESSION_PCT)
        self.assertLessEqual(tim["nominal_compression_pct"], spec.THERMAL_TIM_PAD_MAX_COMPRESSION_PCT)
        self.assertGreaterEqual(tim["gap_wc_min_compression_pct"], spec.THERMAL_TIM_PAD_MIN_COMPRESSION_PCT)
        self.assertLessEqual(tim["gap_wc_max_compression_pct"], spec.THERMAL_TIM_PAD_MAX_COMPRESSION_PCT)
        self.assertGreater(tim["full_wc_min_compression_pct"], 0.0)
        self.assertLessEqual(tim["full_wc_max_compression_pct"], spec.THERMAL_TIM_PAD_MAX_COMPRESSION_PCT)

        # 3. Analytical keepout checks: zero overlap with RF pocket, pogo pocket, H1..H4, B.Cu pads, USB-C stakes, LEDs.
        clearances = spec.compute_thermal_tim_pad_clearances()
        self.assertGreater(clearances["rf_pocket_clearance_mm"], 10.0)
        self.assertGreater(clearances["pogo_pocket_clearance_mm"], 5.0)
        self.assertGreater(clearances["min_standoff_clearance_mm"], 5.0)
        self.assertEqual(len(spec.PCB_BCU_RECOVERY_PADS_WORLD_XY_MM), 12)
        self.assertGreaterEqual(clearances["min_bcu_testpad_clearance_mm"], 3.0)
        self.assertGreater(clearances["usbc_stakes_clearance_mm"], 5.0)
        self.assertGreater(clearances["min_rgb_led_clearance_mm"], 2.0)
        self.assertGreater(clearances["usbc_cradle_clearance_mm"], 5.0)
        self.assertGreater(clearances["ballast_edge_margin_mm"], 5.0)

        # 4. DFM audit enforces TIM pad compression & keepouts.
        dfm = spec.run_3axis_dfm_audit()
        check_names = {c["name"] for c in dfm["checks"]}
        self.assertIn("brass_base_thermal_tim_pad", check_names)
        self.assertTrue(dfm["all_passed"], msg=f"DFM failures: {dfm['failures']}")

        # 5. Regenerated fab pack, manifest & BOM.md list the Tier-1 COTS 2.50 mm 3 W/m·K TIM pad.
        pcbway_dir = MCAD_DIR / "pcbway"
        base_notes = (pcbway_dir / "03-cnc-weighted-base" / "DRAWING-NOTES.txt").read_text(encoding="utf-8")
        fab_notes = (pcbway_dir / "FAB-NOTES-CNC.txt").read_text(encoding="utf-8")
        report = (MCAD_DIR / "mcad-verification-report.md").read_text(encoding="utf-8")
        manifest = json.loads((pcbway_dir / "pcbway-cnc-manifest.json").read_text(encoding="utf-8"))
        bom_text = (REPO_ROOT / "hardware" / "BOM.md").read_text(encoding="utf-8")

        for label, text in (
            ("03-cnc-weighted-base/DRAWING-NOTES.txt", base_notes),
            ("FAB-NOTES-CNC.txt", fab_notes),
            ("mcad-verification-report.md", report),
        ):
            self.assertIn("TGP3000ULM", text, msg=f"{label} missing TGP3000ULM TIM pad SKU")
            self.assertIn("2.50", text, msg=f"{label} missing 2.50 mm TIM pad thickness")
        self.assertIn("debris", base_notes.lower())
        self.assertIn("debris", fab_notes.lower())
        # Bare-metal ESD grounding lacquer mask callout on Terminal H4 (+30.50, 48.68 mm) (#232).
        self.assertIn("ESD MASK", base_notes)
        self.assertIn("H4 standoff", base_notes)
        self.assertIn("ESD GROUND MASK", fab_notes)
        self.assertIn("H4 standoff", fab_notes)

        cots = manifest["cots_enclosure_items_usd"]
        self.assertIn("thermal_tim_pad", cots)
        self.assertIn("TGP3000ULM-0.100-02-0816", cots["thermal_tim_pad"])
        self.assertAlmostEqual(cots["thermal_tim_pad_qty_10_25"], 0.60, places=2)
        self.assertAlmostEqual(cots["thermal_tim_pad_qty_100"], 0.30, places=2)

        for token in (
            "TGP3000ULM-0.100-02-0816",
            "TG-A3500",
            "3.0 W/m·K",
            "25.0 × 15.0",
            "$117.08",
            "$88.33",
            "$161.44",
            "$119.05",
        ):
            self.assertIn(token, bom_text, msg=f"hardware/BOM.md missing '{token}'")

    def test_issue_304_r3_rear_fillets_pogo_arch_cof_relief_and_notes(self) -> None:
        """Regression (#304): 4x R3.00 rear bevel fillets in CNC & MJF STEP, bottom-open pogo arch, COF relief & notes."""
        from build123d import GeomType, import_step

        pcbway_dir = MCAD_DIR / "pcbway"

        # 1. B-Rep assertion: 4x R3.00 mm cylindrical faces exist at rear bevel corners in BOTH CNC & MJF STEPs.
        for label, step_path in (
            ("OWO-V3-SHL-001", pcbway_dir / "02-cnc-aluminum-shell" / "OWO-V3-SHL-001.step"),
            ("OWO-V3-SHL-001-MJF", pcbway_dir / "05-mjf-prototype" / "OWO-V3-SHL-001-MJF.step"),
        ):
            self.assertTrue(step_path.is_file(), msg=f"Missing {step_path}")
            shape = import_step(str(step_path))
            r3_rear_faces = [
                f
                for f in shape.faces()
                if f.geom_type == GeomType.CYLINDER
                and abs(f.radius - spec.CAVITY_INTERNAL_FILLET_MM) < 0.02
                and f.center().Y > 55.0
                and abs(f.center().X) > 25.0
            ]
            self.assertGreaterEqual(
                len(r3_rear_faces),
                4,
                msg=f"{label} must preserve 4x R3.00 mm rear bevel cylindrical faces, found {len(r3_rear_faces)}",
            )

        # 2. Bottom-open front pogo arch (Z_min=6.70 mm), rear grille ligament >= 0.85 mm, M1.4x7, diffuser 2.12 +/- 0.05.
        self.assertAlmostEqual(spec.POGO_CUTOUT_Z_MIN_MM, spec.DIFFUSER_TOP_Z_MM, places=4)
        self.assertAlmostEqual(spec.MJF_SHELL_SPEC["pogo_cutout_z_min_mm"], spec.DIFFUSER_TOP_Z_MM, places=4)
        self.assertGreaterEqual(spec.REAR_GRILLE_HEX_PITCH_MM - spec.REAR_GRILLE_HOLE_DIAMETER_MM, 0.85 - 1e-6)
        self.assertAlmostEqual(spec.REAR_CORNER_SCREW_LENGTH_MM, 7.00, places=3)
        self.assertAlmostEqual(spec.DIFFUSER_BODY_HEIGHT_MM, 2.12, places=3)
        self.assertAlmostEqual(spec.PLINTH_DIFFUSER_PC_TOL_MM, 0.050, places=3)
        self.assertAlmostEqual(spec.POGO_PAD_399_PITCH_TILT_JIG_DEG, 0.345, places=3)
        self.assertAlmostEqual(spec.POGO_TERM_829_PITCH_TILT_DEG, 0.482, places=3)
        self.assertAlmostEqual(spec.POGO_MILL_MAX_PIN_POS_TOL_MM, 0.051, places=3)

        # 3. Synced PRINT-NOTES (1.85 mm / 2.70 mm), M1.4x7, and N/S magnet polarity keying callouts.
        mjf_notes = (pcbway_dir / "05-mjf-prototype" / "PRINT-NOTES.txt").read_text(encoding="utf-8")
        self.assertIn("1.85 mm", mjf_notes)
        self.assertIn("2.70 mm", mjf_notes)
        self.assertIn("M1.4x7", mjf_notes)
        self.assertNotIn("0.95 mm", mjf_notes)

        fab_notes = (pcbway_dir / "FAB-NOTES-CNC.txt").read_text(encoding="utf-8")
        keeper_notes = (pcbway_dir / "05-steel-keeper" / "DRAWING-NOTES.txt").read_text(encoding="utf-8")
        for label, text in (("FAB-NOTES-CNC.txt", fab_notes), ("05-steel-keeper/DRAWING-NOTES.txt", keeper_notes)):
            self.assertIn("NORTH (N)", text, msg=f"{label} missing N/S polarity keying")
            self.assertIn("SOUTH (S)", text, msg=f"{label} missing N/S polarity keying")


if __name__ == "__main__":
    unittest.main()
