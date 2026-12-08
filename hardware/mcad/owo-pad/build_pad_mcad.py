"""Parametric MCAD specification, offline verification engine, and pure-Python build123d
(OpenCASCADE OCP) B-Rep + 2D PDF drawing generator for the 2x1 Smooth-Top OwO Pad
(ADR-0011 + ADR-0012 + ADR-0014 + PR #39, Issue #11).

Architecture:
  1. Pure-stdlib locked specification (PadMcadSpec) + tolerance stackups + 3-axis CNC DFM
     audit + real merged #29 ECAD 88-component 3D clearance audit (runs offline & in CI).
  2. Manufacturing pack generator (FAB-NOTES-CNC.txt, mcad-verification-report.md,
     mcad-manifest.json) carrying an explicit GATE 1 #22 HOLD ahead of caliper freeze.
  3. Headless FOSS build123d (OpenCASCADE OCP) B-Rep parametric builder constructing all 5
     manifold solids with exact .intersect() 0-interference sign-off:
       - OWO-PAD-SHL-001     (CNC 6061-T6 matte-black anodized aluminum upper shell)
       - OWO-PAD-BAS-001     (CNC C36000 satin-brass weighted base)
       - OWO-PAD-DIF-001     (CNC smoky-grey polycarbonate coplanar diffuser rim)
       - OWO-MAG-001     (1.00 mm Ni-plated 1018 steel bolted L-flange magnet keeper)
       - OWO-PAD-COUPON-001  (50 x 20 x 22 mm Gate 1 #22 rear dock bench test coupon)
     exporting PCBWay-structured .step, .stl, automated 2D multi-view engineering drawing
     .pdf files (via build123d project_to_viewport + cairosvg), preview .png renders, and
     mcad-signoff.json with SHA-256 checksums.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import html
import json
import math
import os
import pathlib
import re
import sys
from typing import Any
import xml.etree.ElementTree as ET


def _ensure_macos_cairo_library_path() -> None:
    """Expose Homebrew's libcairo.2.dylib to uv-managed CPython on Apple Silicon macOS."""
    if sys.platform != "darwin":
        return
    homebrew_lib = pathlib.Path("/opt/homebrew/lib")
    if not homebrew_lib.is_dir():
        return
    existing = os.environ.get("DYLD_FALLBACK_LIBRARY_PATH", "")
    parts = [part for part in existing.split(":") if part]
    if str(homebrew_lib) not in parts:
        os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = ":".join([*parts, str(homebrew_lib)])


def _import_cairosvg() -> Any:
    """Ensure macOS Homebrew Cairo discovery before lazily importing cairosvg."""
    _ensure_macos_cairo_library_path()
    try:
        import cairosvg  # type: ignore[import-not-found]
    except (ImportError, OSError) as exc:
        raise RuntimeError(
            "Failed to load cairosvg / native Cairo library required for 2D CNC PDF/PNG export. "
            "On macOS arm64, ensure Homebrew cairo is installed and set "
            "DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib."
        ) from exc
    return cairosvg


#: Directory containing this MCAD generator and exported artifacts.
MCAD_DIR = pathlib.Path(__file__).resolve().parent
#: Repository root directory derived from hardware/mcad/owo-pad/.
REPO_ROOT = MCAD_DIR.parents[2]
#: Canonical KiCad 10 OwO Pad 4-layer PCB path (ADR-0014).
DEFAULT_PAD_BRD_PATH = REPO_ROOT / "hardware" / "ecad" / "owo-pad" / "OwO-Pad-2x1.kicad_pcb"
#: Canonical KiCad 10 OwO Pad 1.50 mm FR-4 switch plate path (ADR-0014).
DEFAULT_PLATE_BRD_PATH = (
    REPO_ROOT
    / "hardware"
    / "ecad"
    / "owo-pad"
    / "switch-plate"
    / "OwO-Pad-Switch-Plate-1p5mm.kicad_pcb"
)
DEFAULT_PLATE_STEP_PATH = (
    REPO_ROOT
    / "hardware"
    / "ecad"
    / "owo-pad"
    / "switch-plate"
    / "OwO-Pad-Switch-Plate-1p5mm.step"
)

#: Deterministic ISO-8601 timestamp for reproducible OpenCASCADE STEP headers.
DETERMINISTIC_STEP_TIMESTAMP = "2026-12-03T00:00:00Z"
#: Floating-point tolerance for geometric inequality comparisons (mm).
FLOAT_EPS_MM = 1e-6
#: Minimum solid volume (mm^3) counted as a real OpenCASCADE B-Rep interference.
INTERFERENCE_VOLUME_EPS_MM3 = 1e-4
#: Minimum solid aluminum CNC web between shifted rear USB-C slot and left magnet U-channel (mm).
MIN_USBC_TO_MAGNET_WEB_MM = 2.05
#: Minimum solid aluminum/MJF wall between rear USB-C overmold arch and left magnet swept front X-dogbone (mm).
MIN_USBC_TO_MAGNET_OUTER_WEB_MM = 0.80
#: Minimum per-side radial thermal expansion slip for polycarbonate diffuser rim inside metal rabbets (mm).
MIN_DIFFUSER_THERMAL_SLIP_MM = 0.12
#: IPC-4101 +/-10% worst-case thickness tolerance on 1.60 mm FR-4 PCB (mm).
FR4_PCB_THICKNESS_TOL_MM = 0.16
#: Controlled 1.60 +/- 0.10 mm FR-4 PCB thickness tolerance callout (mm, #175).
FR4_PCB_THICKNESS_TOL_CONTROLLED_MM = 0.10
#: Mill-Max 829/399 insulator height tolerance (+/-0.005 in = +/-0.130 mm, #175).
MILL_MAX_INSULATOR_HEIGHT_TOL_MM = 0.130
#: Mill-Max 829 plunger axial length tolerance (+/-0.006 in = +/-0.152 mm, #175).
MILL_MAX_829_PLUNGER_LENGTH_TOL_MM = 0.152
#: Mill-Max 399 target axial length tolerance (+/-0.005 in = +/-0.127 mm, #175).
MILL_MAX_399_TARGET_LENGTH_TOL_MM = 0.127
#: Unfixtured Pad J2 (Mill-Max 399) bench hand-solder PTH float (+/-0.102 mm, zero alignment pegs, #175).
PAD_399_SOLDER_FLOAT_FREEHAND_MM = 0.102
#: Fixtured Pad J2 (Mill-Max 399) PTH solder float using OWO-JIG-POGO-EVT alignment jig (mm, #175).
PAD_399_SOLDER_FLOAT_JIG_MM = 0.040
#: Unfixtured Pad J2 bench hand-solder pitch tilt (> 0.5 deg, #175).
PAD_399_PITCH_TILT_FREEHAND_DEG = 1.00
#: Fixtured Pad J2 pitch tilt using OWO-JIG-POGO-EVT alignment jig (< 0.5 deg, #175).
PAD_399_PITCH_TILT_JIG_DEG = 0.25
#: Pegged Terminal J3 (2x Ø1.45 mm NPTH) + EVT jig pitch tilt (deg, #175).
TERM_829_PITCH_TILT_DEG = 0.15
#: Terminal J3 NPTH alignment peg axial / lateral play (mm, #175).
TERM_829_NPTH_PLAY_Y_MM = 0.035
TERM_829_NPTH_PLAY_X_MM = 0.050
#: Precision CNC PCB Y/Z/X datum and dock seam axial seating tolerances (mm, #175).
POGO_CNC_PCB_Y_DATUM_TOL_MM = 0.030
POGO_CNC_PCB_Z_DATUM_TOL_MM = 0.030
POGO_CNC_PCB_X_DATUM_TOL_MM = 0.050
POGO_DOCK_SEAM_AXIAL_SEATING_TOL_MM = 0.025
#: Minimum M2.0 thread engagement into 6061-T6 aluminum bosses (1.75D = 3.50 mm).
MIN_M2_THREAD_ENGAGEMENT_MM = 3.50
#: Minimum blind tap-hole tip clearance above M2.0 screw tip (mm).
MIN_M2_BLIND_TIP_CLEARANCE_MM = 1.00
#: Minimum clearance from bottom of Kailh CPG151101S11 MX hot-swap sockets to brass base pocket floor (mm).
MIN_KAILH_FLOOR_CLEARANCE_MM = 1.75
#: Minimum clearance from Mill-Max 399 solder tail tips to brass base pocket floor (mm).
MIN_POGO_TAIL_FLOOR_CLEARANCE_MM = 1.95
#: Realistic COTS plinth tolerance contributors (mm, #188).
PLINTH_SILICONE_SHEET_TOL_MM = 0.120  # COTS 1/16" (1.59 mm) 50A silicone sheet (+/-0.10-0.15 mm commercial)
PLINTH_SILICONE_PSA_TOL_MM = 0.030    # Factory silicone PSA adhesive
PLINTH_FOOT_POCKET_TOL_MM = 0.030     # CNC brass silicone foot pocket depth
PLINTH_BRASS_SKIRT_TOL_MM = 0.030     # CNC brass exterior skirt height
PLINTH_DIFFUSER_PC_TOL_MM = 0.080     # ISO 2768-c CNC polycarbonate diffuser rim height
#: Maximum allowable relative RSS Z-step between Terminal and Pad coplanar plinth seams (mm, realistic COTS band).
MAX_PLINTH_RELATIVE_RSS_MM = 0.28
#: Mill-Max 829-22-005-20-001101 maximum rated plunger stroke (0.055 in = 1.397 mm).
POGO_MAX_STROKE_MM = 1.397
#: Minimum worst-case axial pogo compression for reliable gold-on-gold wipe (mm).
POGO_SAFE_MIN_COMP_MM = 0.25
#: Maximum worst-case axial pogo compression preserving >= 0.147 mm anti-bottoming cushion (mm).
POGO_SAFE_MAX_COMP_MM = 1.25
#: Mill-Max 399-10-105-10-008000 flat target face distance ahead of PTH row (0.220 in = 5.588 mm).
MILL_MAX_399_TARGET_FACE_FROM_PTH_MM = 5.588
#: Mill-Max 829-22-005-20-001101 uncompressed plunger tip distance ahead of PTH row (0.415 in = 10.541 mm).
MILL_MAX_829_UNCOMPRESSED_FROM_PTH_MM = 10.541
#: Mill-Max 829 recommended 50% mid-stroke nominal compression (0.0275 in = 0.699 mm).
MILL_MAX_829_MID_STROKE_MM = 0.699
#: Mill-Max 399 flat gold target pad diameter (0.072 in = 1.829 mm).
MILL_MAX_399_TARGET_DIAM_MM = 1.829
#: Mill-Max 829 spherical plunger contact tip diameter (0.042 in = 1.067 mm).
MILL_MAX_829_PLUNGER_DIAM_MM = 1.067
#: GCT USB4105-GF-A stainless shell outer width (mm, datasheet p. 1).
GCT_USB4105_BODY_WIDTH_MM = 8.94
#: GCT USB4105-GF-A stainless shell outer height above PCB top (mm, datasheet p. 1).
GCT_USB4105_BODY_HEIGHT_MM = 3.31
#: GCT USB4105-GF-A shell-stake protrusion below PCB bottom face (mm, datasheet p. 1).
GCT_USB4105_SHELL_STAKE_BELOW_PCB_MM = 0.95
#: GCT USB4105-GF-A front mouth Y offset from footprint origin in R180 orientation (mm).
GCT_USB4105_MOUTH_OFFSET_FROM_ORIGIN_Y_MM = 2.60
#: GCT USB4105-GF-A rear-to-front body depth along Y (mm, datasheet p. 1).
GCT_USB4105_BODY_DEPTH_MM = 7.35
#: Kailh CPG151101S11 MX hot-swap socket bottom protrusion below PCB underside (mm).
KAILH_SOCKET_BELOW_PCB_MM = 1.85
#: Standard MX mechanical switch full travel before bottom-out (mm).
KEYCAP_SWITCH_TRAVEL_MM = 4.00
#: Calibrated 2-pair Ø8x3 N52 + 1.0 mm 1018 steel keeper gross pull at 1.20 mm nominal air gap (N).
MAGNET_GROSS_PULL_AT_1P20MM_N = 16.58
#: Calibrated exponential decay constant for Ø8x3 N52 + 1018 keeper across 1.0–2.0 mm gap (1/mm).
MAGNET_PULL_DECAY_PER_MM = 0.972
#: Nominal magnetic air gap reference point for pull-force calibration (mm).
MAGNET_PULL_REF_GAP_MM = 1.20
#: Worst-case extra gap tolerance above nominal (skin +/-0.10, relief +0.05, plating +0.02, epoxy +0.08 mm).
MAGNET_GAP_WORST_CASE_DELTA_MM = 0.25
#: Mill-Max 829 mid-stroke spring push-back per pin (60 gf = 0.5884 N).
POGO_SPRING_FORCE_PER_PIN_N = 0.5884
#: Standard gravity conversion constant (m/s^2) for Newton-to-kgf conversion.
STANDARD_GRAVITY_M_S2 = 9.80665
#: Low-profile M2.0 x 4 mm ISO 14580 cheese/wafer-head screw head diameter (mm).
KEEPER_SCREW_HEAD_DIAM_MM = 3.80
#: Verified Terminal shell part number from merged #8 OwO Terminal V3 MCAD.
TERMINAL_SHELL_PART_NUMBER = "OWO-V3-SHL-001"
#: Material densities (g/cm^3) for mass estimation from exact OpenCASCADE B-Rep volumes.
PART_DENSITIES_G_CM3: dict[str, float] = {
    "OWO-PAD-SHL-001": 2.70,
    "OWO-PAD-BAS-001": 8.49,
    "OWO-PAD-DIF-001": 1.20,
    "OWO-MAG-001": 7.87,
    "OWO-PAD-COUPON-001": 1.01,
}
#: Regular expression parsing EAGLE element rotation strings (e.g., R0, R90, MR180, SMR270).
EAGLE_ROTATION_RE = re.compile(r"^(?:S)?(M)?R(\d+(?:\.\d+)?)$")

#: Verified datasheet package envelopes (half_x_mm, half_y_mm, height_mm) for all #29 OwO Pad footprints.
PACKAGE_HEIGHT_MM: dict[str, tuple[float, float, float]] = {
    "CRYSTAL_SMD_3225_4PAD_ABM8": (1.60, 1.25, 0.80),
    "DIODE_SOD123FL_SMF": (1.85, 0.95, 1.08),
    "DIODE_SOD323_SC76": (1.35, 0.68, 1.10),
    "GCT_USB4105_GF_A_USBC_16PIN": (4.47, 3.68, 3.31),
    "KAILH_CPG151101S11_MX_5PIN_HOTSWAP": (7.00, 7.00, 1.85),
    "MILL_MAX_399_5PIN_RA_TARGET_THT": (6.35, 2.80, 2.54),
    "MOUNTING_HOLE_M2_0_NPTH_2P2MM": (1.10, 1.10, 0.00),
    "MOUNTING_HOLE_M2_0_PTH_GND_2P2MM": (1.10, 1.10, 0.00),
    "OPTICAL_FIDUCIAL_ENIG_1P0MM": (0.50, 0.50, 0.05),
    "QFN56_7X7MM_0P40MM_RP2040_GANG_MASK": (3.50, 3.50, 0.90),
    "SK6812MINI_E_REVERSE_MOUNT_CUTOUT": (3.50, 1.60, 0.65),
    "SMD_0603_METRIC_1608": (0.85, 0.45, 0.55),
    "SMD_0805_METRIC_2012": (1.05, 0.65, 1.45),
    "SOP8_208MIL_WIDE_1P27MM_PITCH": (3.95, 2.65, 1.75),
    "SOT23_5_0P95MM_PITCH": (1.45, 1.45, 1.45),
    "SOT23_6_0P95MM_PITCH": (1.45, 1.45, 1.45),
    "SOT583_DRL0008A_NO_EPAD": (0.85, 1.05, 0.60),
    "TEST_PAD_ENIG_1P6MM_DNP": (0.80, 0.80, 0.05),
    "UQFN10_RSE0010A_GANG_MASK": (1.00, 0.75, 0.55),
}


@dataclass(frozen=True)
class PadMcadSpec:
    """Single source of truth for all 2x1 OwO Pad mechanical datums (mm, world Z-up)."""

    body_width_mm: float = 78.00
    body_depth_mm: float = 40.00
    body_height_mm: float = 20.00
    outer_corner_radius_mm: float = 1.80
    top_exterior_chamfer_mm: float = 0.50
    bottom_brass_chamfer_mm: float = 0.40

    z_desk_mm: float = 0.00
    z_brass_bottom_mm: float = 1.00
    z_brass_top_mm: float = 4.50
    z_diffuser_bottom_mm: float = 4.50
    z_diffuser_top_mm: float = 6.70
    diffuser_axial_float_clearance_mm: float = 0.05
    diffuser_inset_mm: float = 0.60
    diffuser_outer_corner_radius_mm: float = 1.30
    diffuser_lip_width_mm: float = 74.50
    diffuser_lip_depth_mm: float = 36.50
    diffuser_lip_height_mm: float = 0.45
    diffuser_lip_corner_radius_mm: float = 1.85
    diffuser_rabbet_width_mm: float = 74.80
    diffuser_rabbet_depth_mm: float = 36.80
    diffuser_rabbet_height_mm: float = 0.50
    diffuser_inner_width_mm: float = 71.00
    diffuser_inner_depth_mm: float = 34.40
    diffuser_inner_corner_radius_mm: float = 1.50
    diffuser_magnet_stop_width_mm: float = 7.96
    diffuser_magnet_stop_y_min_mm: float = -1.80
    diffuser_magnet_stop_y_max_mm: float = -0.60
    diffuser_magnet_stop_z_max_mm: float = 10.70

    # 4x integral brass Z-stop pads (Z=4.50..7.20 mm) outboard of H1..H4 carrying 4x M2.0 preload metal-to-metal (#188)
    brass_z_stop_x_min_mm: float = 35.80
    brass_z_stop_x_max_mm: float = 37.20
    brass_z_stop_length_y_mm: float = 4.00
    brass_z_stop_pc_clearance_mm: float = 0.15
    brass_z_stop_pocket_corner_radius_mm: float = 0.50

    brass_foot_pocket_width_mm: float = 71.60
    brass_foot_pocket_depth_mm: float = 32.40
    brass_foot_pocket_floor_z_mm: float = 1.59
    brass_foot_pocket_corner_radius_mm: float = 1.60
    brass_pocket_floor_z_mm: float = 3.70
    brass_standoff_od_mm: float = 4.40
    brass_screw_through_diam_mm: float = 2.20
    brass_csk_top_diam_mm: float = 4.20

    shell_cavity_width_mm: float = 73.00
    shell_cavity_y_min_mm: float = -38.00
    shell_cavity_y_max_mm: float = -1.90
    shell_cavity_ceiling_z_mm: float = 17.80
    shell_cavity_corner_radius_mm: float = 2.00
    shell_m2_boss_od_mm: float = 4.60
    shell_m2_boss_upper_od_mm: float | None = None
    shell_m2_boss_step_z_mm: float | None = None
    shell_m2_boss_z_min_mm: float = 9.10
    shell_m2_tap_drill_mm: float = 1.60
    shell_m2_upper_clearance_bore_mm: float | None = None
    shell_m2_thread_top_z_mm: float = 16.50
    h1_h4_screw_length_mm: float = 12.00
    shell_pcb_datum_pad_half_x_mm: float = 36.10
    shell_pcb_datum_pad_y_min_mm: float = -15.00
    shell_pcb_datum_pad_y_max_mm: float = -11.00
    shell_pcb_datum_pad_z_min_mm: float = 7.20
    shell_pcb_datum_pad_z_max_mm: float = 17.80

    key_well_width_mm: float = 59.00
    key_well_depth_mm: float = 19.60
    key_well_corner_radius_mm: float = 1.50
    key_well_chamfer_mm: float = 0.35
    key_row_y_mm: float = -22.50
    key_centers_x_mm: tuple[float, float, float] = (-19.05, 0.00, 19.05)
    keycap_base_z_mm: float = 20.00
    keycap_height_mm: float = 8.80

    pcb_z_bottom_mm: float = 7.30
    pcb_z_top_mm: float = 8.90
    pcb_origin_world_x_mm: float = -36.00
    pcb_origin_world_y_mm: float = -36.50
    mounting_holes_world_xy_mm: tuple[tuple[float, float], ...] = (
        (-33.00, -33.20),
        (33.00, -33.20),
        (-33.00, -13.00),
        (33.00, -13.00),
    )
    switch_plate_width_mm: float = 71.60
    switch_plate_depth_mm: float = 24.40
    switch_plate_z_bottom_mm: float = 12.40
    switch_plate_z_top_mm: float = 13.90
    switch_plate_origin_world_x_mm: float = -35.80
    switch_plate_origin_world_y_mm: float = -35.40
    switch_plate_corner_notch_radius_mm: float = 2.60

    rear_usbc_center_x_mm: float = -29.00
    rear_usbc_center_z_mm: float = 10.63
    rear_usbc_inner_width_mm: float = 9.60
    rear_usbc_inner_height_mm: float = 4.20
    rear_usbc_overmold_width_mm: float = 13.20
    rear_usbc_overmold_top_z_mm: float = 14.55
    rear_usbc_overmold_top_radius_mm: float = 2.40
    rear_usbc_overmold_depth_y_mm: float = 0.45

    pogo_pin_count: int = 5
    pogo_center_x_mm: float = 0.00
    pogo_contact_center_z_mm: float = 10.17
    pogo_insulator_top_z_mm: float = 11.44
    pogo_cutout_width_mm: float = 13.80
    pogo_cutout_z_min_mm: float = 8.70
    pogo_cutout_z_max_mm: float = 11.95
    pogo_cutout_corner_radius_mm: float = 0.50
    pogo_pth_y_mm: float = -5.70
    pogo_tail_tip_z_mm: float = 5.70
    terminal_pogo_pth_y_mm: float = 9.730

    terminal_recess_width_mm: float = 48.00
    terminal_recess_height_mm: float = 9.60
    terminal_recess_depth_y_mm: float = 1.00
    terminal_recess_corner_radius_mm: float = 2.00
    tongue_width_mm: float = 47.80
    tongue_z_min_mm: float = 9.80
    tongue_z_max_mm: float = 19.20
    tongue_protrusion_y_mm: float = 0.95
    tongue_corner_radius_mm: float = 2.00
    tongue_notch_half_x_mm: float = 7.20
    tongue_notch_z_max_mm: float = 12.25
    tongue_notch_corner_radius_mm: float = 0.80

    magnet_center_x_mm: float = 16.50
    magnet_center_z_mm: float = 14.80
    magnet_diameter_mm: float = 8.00
    magnet_thickness_mm: float = 3.00
    magnet_skin_thickness_mm: float = 0.50
    magnet_lower_wall_thickness_mm: float = 0.50
    magnet_upper_pocket_z_min_mm: float = 10.30
    magnet_channel_width_mm: float = 8.16
    magnet_channel_depth_y_mm: float = 3.12
    magnet_channel_ceiling_z_mm: float = 18.88
    # Ø2.10 mm cutter (R1.05 mm, L/D=5.80<=6.0) + swept front X-dogbone (+/-4.02 mm flat span) above Z=10.30 mm:
    # 0.0000 mm^3 flush N52 seating, intact Y=0.00 rear Class-A wall below tongue, and +0.83 mm web to X=-29.00 USB-C arch.
    magnet_channel_corner_radius_mm: float = 1.05
    magnet_channel_dogbone_radius_mm: float = 1.05
    magnet_channel_dogbone_half_flat_x_mm: float = 4.02
    has_hall_trigger_magnet_pocket: bool = False

    keeper_width_mm: float = 45.00
    keeper_thickness_mm: float = 1.00
    keeper_inner_bend_radius_mm: float = 1.00
    keeper_z_min_mm: float = 11.30
    keeper_z_max_mm: float = 19.20
    keeper_pogo_notch_width_mm: float = 16.60
    keeper_pogo_notch_z_max_mm: float = 15.20
    keeper_pogo_notch_corner_radius_mm: float = 0.50
    keeper_flange_depth_y_mm: float = 7.50
    keeper_k_factor: float = 0.42
    keeper_bolt_xy_mm: tuple[tuple[float, float], ...] = (
        (-16.50, -7.42),
        (16.50, -7.42),
    )
    keeper_boss_od_mm: float = 4.00
    keeper_boss_z_min_mm: float = 12.30
    keeper_m2_tap_drill_mm: float | None = None
    keeper_bolt_hole_diam_mm: float = 2.20
    keeper_screw_head_height_mm: float = 1.10
    keeper_slot_y_min_mm: float = -4.60
    keeper_slot_half_x_mm: float = 23.55
    keeper_slot_corner_radius_mm: float = 1.00
    keeper_slot_top_clearance_mm: float = 0.05

    coupon_width_mm: float = 50.00
    coupon_depth_mm: float = 20.00
    coupon_z_min_mm: float = 6.70
    coupon_height_mm: float = 22.00
    coupon_cavity_width_mm: float = 46.00
    coupon_cavity_y_min_mm: float = -12.50
    coupon_pull_hole_y_mm: float = -16.25
    coupon_pull_hole_diam_mm: float = 5.00

    @property
    def rear_usbc_overmold_height_mm(self) -> float:
        """Derived vertical height of the rear USB-C bottom-open arch above Datum A."""
        return round(self.rear_usbc_overmold_top_z_mm - self.z_diffuser_top_mm, 4)

    @property
    def center_y_mm(self) -> float:
        """World Y center of the 40.00 mm OwO Pad body (-20.00 mm)."""
        return -0.5 * self.body_depth_mm

    @property
    def diffuser_outer_width_mm(self) -> float:
        """Visible Diffuser Rim outer X width after bilateral inset."""
        return self.body_width_mm - 2.0 * self.diffuser_inset_mm

    @property
    def diffuser_outer_depth_mm(self) -> float:
        """Visible Diffuser Rim outer Y depth after bilateral inset."""
        return self.body_depth_mm - 2.0 * self.diffuser_inset_mm

    @property
    def keycap_top_z_mm(self) -> float:
        """Nominal world Z height to the top of installed XDA PBT keycaps."""
        return self.keycap_base_z_mm + self.keycap_height_mm

    @property
    def tongue_height_mm(self) -> float:
        """Derived vertical height of the rear male alignment tongue."""
        return round(self.tongue_z_max_mm - self.tongue_z_min_mm, 4)

    @property
    def pogo_target_face_y_mm(self) -> float:
        """World Y plane of the Mill-Max 399 flat gold target pads."""
        return self.pogo_pth_y_mm + MILL_MAX_399_TARGET_FACE_FROM_PTH_MM

    @property
    def pogo_mated_pth_to_pth_mm(self) -> float:
        """Docked center-to-center Y spacing between Terminal 829 and Pad 399 PTH rows."""
        return self.terminal_pogo_pth_y_mm - self.pogo_pth_y_mm

    @property
    def magnet_front_y_mm(self) -> float:
        """World Y front face of Pad N52 magnets behind the 0.50 mm solid tongue skin."""
        return self.tongue_protrusion_y_mm - self.magnet_skin_thickness_mm

    @property
    def magnet_channel_y_min_mm(self) -> float:
        """World Y rear seating land of the captive magnet U-channels."""
        return self.magnet_front_y_mm - self.magnet_channel_depth_y_mm

    @property
    def magnet_channel_dogbone_half_extent_x_mm(self) -> float:
        """Half-width from magnet center to outer X edge of the swept front X-dogbone."""
        return self.magnet_channel_dogbone_half_flat_x_mm + self.magnet_channel_dogbone_radius_mm

    @property
    def keeper_y_max_mm(self) -> float:
        """World Y front contact plane of the 1.00 mm steel flux keeper."""
        return self.magnet_channel_y_min_mm

    @property
    def keeper_y_min_mm(self) -> float:
        """World Y rear face of the keeper vertical plate."""
        return self.keeper_y_max_mm - self.keeper_thickness_mm

    @property
    def keeper_inner_bend_end_y_mm(self) -> float:
        """World Y tangent line where the R1.00 mm inner press-brake bend terminates."""
        return self.keeper_y_min_mm - self.keeper_inner_bend_radius_mm

    @property
    def keeper_flange_y_min_mm(self) -> float:
        """World Y front edge of the keeper horizontal bolted L-flange."""
        return self.keeper_y_max_mm - self.keeper_flange_depth_y_mm

    @property
    def usbc_cut_start_y_mm(self) -> float:
        """World Y start plane for rear USB-C cuts strictly ahead of the +0.95 mm tongue."""
        return self.tongue_protrusion_y_mm + 0.50

    @property
    def diffuser_body_top_z_mm(self) -> float:
        """Machined top Z of OWO-PAD-DIF-001 main body with controlled axial float below Shell Datum A."""
        return round(self.z_diffuser_top_mm - self.diffuser_axial_float_clearance_mm, 4)

    @property
    def diffuser_body_height_mm(self) -> float:
        """Machined visible body height of OWO-PAD-DIF-001 (2.15 mm w/ 0.05 mm axial float)."""
        return round(self.diffuser_body_top_z_mm - self.z_diffuser_bottom_mm, 4)

    @property
    def coupon_z_max_mm(self) -> float:
        """World Z top face of the Gate 1 #22 dock test coupon matching #8."""
        return round(self.coupon_z_min_mm + self.coupon_height_mm, 4)


#: Canonical locked specification instance for Issue #11 Rev A.
LOCKED_PAD_MCAD_SPEC = PadMcadSpec()


# ---------------------------------------------------------------------------
# Pure Analytical Tolerance Stackups & CNC DFM Verification (Offline + CI)
# ---------------------------------------------------------------------------


def _rss(values: tuple[float, ...]) -> float:
    """Return root-sum-square (RSS) of independent tolerance contributors."""
    return math.sqrt(sum(value * value for value in values))


def compute_tolerance_stackups(spec: PadMcadSpec) -> dict[str, float]:
    """Compute coplanar plinth, 5-pin pogo axial/radial, magnet pull, and keycap stackups.

    All radial slip and magnetic air-gap metrics are derived directly from `spec` fields so
    parameter sweeps accurately propagate into engineering pass/fail limits.
    """
    unit_z4p5_rss = _rss(
        (
            PLINTH_SILICONE_SHEET_TOL_MM,
            PLINTH_SILICONE_PSA_TOL_MM,
            PLINTH_FOOT_POCKET_TOL_MM,
            PLINTH_BRASS_SKIRT_TOL_MM,
        )
    )
    unit_z6p7_rss = _rss(
        (
            PLINTH_SILICONE_SHEET_TOL_MM,
            PLINTH_SILICONE_PSA_TOL_MM,
            PLINTH_FOOT_POCKET_TOL_MM,
            PLINTH_BRASS_SKIRT_TOL_MM,
            PLINTH_DIFFUSER_PC_TOL_MM,
        )
    )
    relative_z4p5_rss = math.sqrt(2.0) * unit_z4p5_rss
    relative_z6p7_rss = math.sqrt(2.0) * unit_z6p7_rss

    terminal_uncompressed_tip_y = spec.terminal_pogo_pth_y_mm - MILL_MAX_829_UNCOMPRESSED_FROM_PTH_MM
    axial_nominal_compression = spec.pogo_target_face_y_mm - terminal_uncompressed_tip_y
    axial_contributors = (
        MILL_MAX_829_PLUNGER_LENGTH_TOL_MM,
        MILL_MAX_399_TARGET_LENGTH_TOL_MM,
        PAD_399_SOLDER_FLOAT_JIG_MM,
        TERM_829_NPTH_PLAY_Y_MM,
        POGO_CNC_PCB_Y_DATUM_TOL_MM,
        POGO_CNC_PCB_Y_DATUM_TOL_MM,
        POGO_DOCK_SEAM_AXIAL_SEATING_TOL_MM,
    )
    axial_unfix_contributors = (
        MILL_MAX_829_PLUNGER_LENGTH_TOL_MM,
        MILL_MAX_399_TARGET_LENGTH_TOL_MM,
        PAD_399_SOLDER_FLOAT_FREEHAND_MM,
        TERM_829_NPTH_PLAY_Y_MM,
        POGO_CNC_PCB_Y_DATUM_TOL_MM,
        POGO_CNC_PCB_Y_DATUM_TOL_MM,
        POGO_DOCK_SEAM_AXIAL_SEATING_TOL_MM,
    )
    axial_rss = _rss(axial_contributors)
    axial_worst_case = sum(axial_contributors)
    axial_unfix_wc = sum(axial_unfix_contributors)

    radial_allowable = 0.5 * (MILL_MAX_399_TARGET_DIAM_MM - MILL_MAX_829_PLUNGER_DIAM_MM)
    tongue_slip_x = 0.5 * (spec.terminal_recess_width_mm - spec.tongue_width_mm)
    tongue_slip_z = 0.5 * (spec.terminal_recess_height_mm - spec.tongue_height_mm)
    pad_399_tilt_jig = MILL_MAX_399_TARGET_FACE_FROM_PTH_MM * math.tan(math.radians(PAD_399_PITCH_TILT_JIG_DEG))
    pad_399_tilt_freehand = MILL_MAX_399_TARGET_FACE_FROM_PTH_MM * math.tan(
        math.radians(PAD_399_PITCH_TILT_FREEHAND_DEG)
    )
    term_829_tilt = MILL_MAX_829_UNCOMPRESSED_FROM_PTH_MM * math.tan(math.radians(TERM_829_PITCH_TILT_DEG))

    radial_x_contributors = (
        tongue_slip_x,
        POGO_CNC_PCB_X_DATUM_TOL_MM,
        POGO_CNC_PCB_X_DATUM_TOL_MM,
        TERM_829_NPTH_PLAY_X_MM,
        PAD_399_SOLDER_FLOAT_JIG_MM,
    )
    radial_z_contributors = (
        tongue_slip_z,
        POGO_CNC_PCB_Z_DATUM_TOL_MM,
        POGO_CNC_PCB_Z_DATUM_TOL_MM,
        FR4_PCB_THICKNESS_TOL_CONTROLLED_MM,
        FR4_PCB_THICKNESS_TOL_CONTROLLED_MM,
        MILL_MAX_INSULATOR_HEIGHT_TOL_MM,
        MILL_MAX_INSULATOR_HEIGHT_TOL_MM,
        PAD_399_SOLDER_FLOAT_JIG_MM,
        pad_399_tilt_jig,
        term_829_tilt,
    )
    radial_z_unmitigated = (
        tongue_slip_z,
        POGO_CNC_PCB_Z_DATUM_TOL_MM,
        POGO_CNC_PCB_Z_DATUM_TOL_MM,
        FR4_PCB_THICKNESS_TOL_MM,
        FR4_PCB_THICKNESS_TOL_MM,
        MILL_MAX_INSULATOR_HEIGHT_TOL_MM,
        MILL_MAX_INSULATOR_HEIGHT_TOL_MM,
        PAD_399_SOLDER_FLOAT_FREEHAND_MM,
        pad_399_tilt_freehand,
        term_829_tilt,
    )
    radial_z_top_referenced = (
        tongue_slip_z,
        POGO_CNC_PCB_Z_DATUM_TOL_MM,
        POGO_CNC_PCB_Z_DATUM_TOL_MM,
        0.000,
        0.000,
        MILL_MAX_INSULATOR_HEIGHT_TOL_MM,
        MILL_MAX_INSULATOR_HEIGHT_TOL_MM,
        PAD_399_SOLDER_FLOAT_JIG_MM,
        pad_399_tilt_jig,
        term_829_tilt,
    )
    radial_x_rss = _rss(radial_x_contributors)
    radial_x_wc = sum(radial_x_contributors)
    radial_z_rss = _rss(radial_z_contributors)
    radial_z_wc = sum(radial_z_contributors)
    radial_z_unmit_rss = _rss(radial_z_unmitigated)
    radial_z_unmit_wc = sum(radial_z_unmitigated)
    radial_z_topref_rss = _rss(radial_z_top_referenced)
    radial_z_topref_wc = sum(radial_z_top_referenced)
    radial_rss = math.hypot(radial_x_rss, radial_z_rss)
    radial_worst_case = radial_z_wc

    axial_relief_mm = spec.terminal_recess_depth_y_mm - spec.tongue_protrusion_y_mm
    magnet_gap_nominal = 0.50 + spec.magnet_skin_thickness_mm + axial_relief_mm + 0.07 + 0.08
    magnet_gap_worst_case = magnet_gap_nominal + MAGNET_GAP_WORST_CASE_DELTA_MM
    gross_pull_nominal_n = MAGNET_GROSS_PULL_AT_1P20MM_N * math.exp(
        -MAGNET_PULL_DECAY_PER_MM * (magnet_gap_nominal - MAGNET_PULL_REF_GAP_MM)
    )
    gross_pull_worst_case_n = MAGNET_GROSS_PULL_AT_1P20MM_N * math.exp(
        -MAGNET_PULL_DECAY_PER_MM * (magnet_gap_worst_case - MAGNET_PULL_REF_GAP_MM)
    )
    pogo_5pin_pushback_n = spec.pogo_pin_count * POGO_SPRING_FORCE_PER_PIN_N
    net_pull_nominal_kgf = (gross_pull_nominal_n - pogo_5pin_pushback_n) / STANDARD_GRAVITY_M_S2
    net_pull_worst_case_kgf = (gross_pull_worst_case_n - pogo_5pin_pushback_n) / STANDARD_GRAVITY_M_S2

    keycap_bottom_out_z = spec.keycap_base_z_mm - KEYCAP_SWITCH_TRAVEL_MM
    keycap_bottom_out_clearance = keycap_bottom_out_z - spec.switch_plate_z_top_mm

    return {
        "plinth_z4p5_nominal_step_mm": round(spec.z_brass_top_mm - 4.50, 4),
        "plinth_z6p7_nominal_step_mm": round(spec.z_diffuser_top_mm - 6.70, 4),
        "plinth_z4p5_relative_rss_mm": round(relative_z4p5_rss, 4),
        "plinth_z6p7_relative_rss_mm": round(relative_z6p7_rss, 4),
        "pogo_axial_nominal_compression_mm": round(axial_nominal_compression, 4),
        "pogo_axial_rss_mm": round(axial_rss, 4),
        "pogo_axial_wc_min_mm": round(axial_nominal_compression - axial_worst_case, 4),
        "pogo_axial_wc_max_mm": round(axial_nominal_compression + axial_worst_case, 4),
        "pogo_axial_unfixtured_wc_min_mm": round(axial_nominal_compression - axial_unfix_wc, 4),
        "pogo_axial_unfixtured_wc_max_mm": round(axial_nominal_compression + axial_unfix_wc, 4),
        "pogo_radial_allowable_mm": round(radial_allowable, 4),
        "pogo_radial_rss_mm": round(radial_rss, 4),
        "pogo_radial_wc_mm": round(radial_worst_case, 4),
        "pogo_radial_x_rss_mm": round(radial_x_rss, 4),
        "pogo_radial_x_wc_mm": round(radial_x_wc, 4),
        "pogo_radial_z_rss_mm": round(radial_z_rss, 4),
        "pogo_radial_z_wc_mm": round(radial_z_wc, 4),
        "pogo_radial_z_unmitigated_rss_mm": round(radial_z_unmit_rss, 4),
        "pogo_radial_z_unmitigated_wc_mm": round(radial_z_unmit_wc, 4),
        "pogo_radial_z_top_referenced_rss_mm": round(radial_z_topref_rss, 4),
        "pogo_radial_z_top_referenced_wc_mm": round(radial_z_topref_wc, 4),
        "magnet_gap_nominal_mm": round(magnet_gap_nominal, 4),
        "pogo_5pin_pushback_n": round(pogo_5pin_pushback_n, 4),
        "magnet_net_pull_nominal_kgf": round(net_pull_nominal_kgf, 4),
        "magnet_net_pull_wc_kgf": round(net_pull_worst_case_kgf, 4),
        "keycap_bottom_out_clearance_mm": round(keycap_bottom_out_clearance, 4),
    }


def _tongue_corner_radial_clearance_mm(spec: PadMcadSpec) -> float:
    """Compute minimum radial clearance between #8 R2.00 recess corner and Pad tongue outer corner."""
    recess_half_x = 0.5 * spec.terminal_recess_width_mm
    recess_half_z = 0.5 * spec.terminal_recess_height_mm
    recess_radius = spec.terminal_recess_corner_radius_mm
    recess_arc_cx = recess_half_x - recess_radius
    recess_arc_cz = recess_half_z - recess_radius

    tongue_half_x = 0.5 * spec.tongue_width_mm
    tongue_half_z = 0.5 * spec.tongue_height_mm
    tongue_radius = spec.tongue_corner_radius_mm
    tongue_arc_cx = tongue_half_x - tongue_radius
    tongue_arc_cz = tongue_half_z - tongue_radius
    diag_unit = math.sqrt(0.5)
    tongue_diag_x = tongue_arc_cx + tongue_radius * diag_unit
    tongue_diag_z = tongue_arc_cz + tongue_radius * diag_unit
    distance_from_recess_arc_center = math.hypot(
        tongue_diag_x - recess_arc_cx,
        tongue_diag_z - recess_arc_cz,
    )
    return recess_radius - distance_from_recess_arc_center


def audit_cnc_dfm(spec: PadMcadSpec) -> dict[str, Any]:
    """Verify 3-axis CNC machinability, wall webs, magnet drop-in path, keeper bend DFM & ADR-0012."""
    failures: list[str] = []

    flank_wall_mm = 0.5 * (spec.body_width_mm - spec.shell_cavity_width_mm)
    front_wall_mm = spec.shell_cavity_y_min_mm - (-spec.body_depth_mm)
    rear_wall_mm = 0.0 - spec.shell_cavity_y_max_mm
    left_magnet_dogbone_outer_x = -(spec.magnet_center_x_mm + spec.magnet_channel_dogbone_half_extent_x_mm)
    usbc_inner_right_x = spec.rear_usbc_center_x_mm + 0.5 * spec.rear_usbc_inner_width_mm
    usbc_overmold_right_x = spec.rear_usbc_center_x_mm + 0.5 * spec.rear_usbc_overmold_width_mm
    usbc_to_magnet_inner_web_mm = left_magnet_dogbone_outer_x - usbc_inner_right_x
    usbc_to_magnet_outer_web_mm = left_magnet_dogbone_outer_x - usbc_overmold_right_x
    usbc_inner_wall_thickness_mm = abs(spec.shell_cavity_y_max_mm) - spec.rear_usbc_overmold_depth_y_mm
    # GCT USB4105-GF-A datasheet p.1 ("Plug and Receptacle Mating View"): 1.85 Min exposed metal tongue
    # from PCB rear edge mouth (Y=-2.00) -> seated overmold front sits at Y=-0.15 mm (0.15 mm inside Y=0).
    usbc_overmold_axial_margin_mm = spec.rear_usbc_overmold_depth_y_mm - 0.15
    usbc_cut_overhang_margin_mm = spec.usbc_cut_start_y_mm - spec.tongue_protrusion_y_mm
    roof_above_cavity_mm = spec.body_height_mm - spec.shell_cavity_ceiling_z_mm
    roof_above_magnet_mm = spec.body_height_mm - spec.magnet_channel_ceiling_z_mm
    roof_above_keeper_mm = spec.body_height_mm - spec.keeper_z_max_mm
    brass_floor_thickness_mm = spec.brass_pocket_floor_z_mm - spec.brass_foot_pocket_floor_z_mm
    diffuser_radial_slip_x_mm = 0.5 * (spec.diffuser_rabbet_width_mm - spec.diffuser_lip_width_mm)
    diffuser_radial_slip_y_mm = 0.5 * (spec.diffuser_rabbet_depth_mm - spec.diffuser_lip_depth_mm)
    kailh_floor_clearance_mm = (spec.pcb_z_bottom_mm - KAILH_SOCKET_BELOW_PCB_MM) - spec.brass_pocket_floor_z_mm
    pogo_tail_floor_clearance_mm = spec.pogo_tail_tip_z_mm - spec.brass_pocket_floor_z_mm
    tongue_notch_pogo_x_margin_mm = spec.tongue_notch_half_x_mm - 0.5 * spec.pogo_cutout_width_mm
    tongue_notch_pogo_z_margin_mm = spec.tongue_notch_z_max_mm - spec.pogo_cutout_z_max_mm
    tongue_corner_radial_clearance_mm = _tongue_corner_radial_clearance_mm(spec)

    boss_radius = 0.5 * spec.keeper_boss_od_mm
    bolt_hole_radius = 0.5 * spec.keeper_bolt_hole_diam_mm
    keeper_boss_max_y = max(bolt_y + boss_radius for _bolt_x, bolt_y in spec.keeper_bolt_xy_mm)
    keeper_hole_max_y = max(bolt_y + bolt_hole_radius for _bolt_x, bolt_y in spec.keeper_bolt_xy_mm)
    keeper_hole_min_y = min(bolt_y - bolt_hole_radius for _bolt_x, bolt_y in spec.keeper_bolt_xy_mm)
    keeper_boss_to_bend_clearance_mm = spec.keeper_inner_bend_end_y_mm - keeper_boss_max_y
    keeper_hole_to_bend_clearance_mm = spec.keeper_inner_bend_end_y_mm - keeper_hole_max_y
    keeper_hole_to_flange_edge_mm = keeper_hole_min_y - spec.keeper_flange_y_min_mm
    keeper_boss_to_magnet_channel_mm = spec.magnet_channel_y_min_mm - keeper_boss_max_y
    keeper_slot_flat_half_x_mm = spec.keeper_slot_half_x_mm - spec.keeper_slot_corner_radius_mm
    keeper_slot_x_clearance_mm = keeper_slot_flat_half_x_mm - 0.5 * spec.keeper_width_mm
    datum_rib_roof_gap_mm = spec.shell_cavity_ceiling_z_mm - spec.shell_pcb_datum_pad_z_max_mm
    diffuser_stop_to_magnet_gap_mm = (
        (spec.magnet_center_z_mm - 0.5 * spec.magnet_diameter_mm) - spec.diffuser_magnet_stop_z_max_mm
    )
    h1_h4_screw_tip_z_mm = spec.brass_foot_pocket_floor_z_mm + spec.h1_h4_screw_length_mm
    h1_h4_thread_engagement_mm = h1_h4_screw_tip_z_mm - spec.shell_m2_boss_z_min_mm
    h1_h4_blind_tip_clearance_mm = spec.shell_m2_thread_top_z_mm - h1_h4_screw_tip_z_mm
    h1_h4_pcb_wc_clearance_mm = spec.shell_m2_boss_z_min_mm - (spec.pcb_z_top_mm + FR4_PCB_THICKNESS_TOL_MM)
    h1_h4_drill_depth_mm = spec.shell_m2_thread_top_z_mm - spec.shell_m2_boss_z_min_mm
    h1_h4_drill_ld = h1_h4_drill_depth_mm / spec.shell_m2_tap_drill_mm
    h1_h4_drill_point_118_mm = 0.5 * spec.shell_m2_tap_drill_mm / math.tan(math.radians(59.0))
    h1_h4_roof_above_drill_point_mm = spec.body_height_mm - (
        spec.shell_m2_thread_top_z_mm + h1_h4_drill_point_118_mm
    )
    magnet_channel_min_endmill_diam_mm = 2.0 * min(
        spec.magnet_channel_corner_radius_mm,
        spec.magnet_channel_dogbone_radius_mm,
    )
    magnet_channel_endmill_ld = (
        spec.magnet_channel_ceiling_z_mm - spec.z_diffuser_top_mm
    ) / magnet_channel_min_endmill_diam_mm
    keeper_boss_to_slot_wall_mm = spec.keeper_slot_y_min_mm - keeper_boss_max_y
    pogo_cutout_top_clearance_mm = spec.pogo_cutout_z_max_mm - spec.pogo_insulator_top_z_mm
    csk_radius_mm = 0.5 * spec.brass_csk_top_diam_mm
    foot_pocket_half_x_mm = 0.5 * spec.brass_foot_pocket_width_mm
    foot_pocket_y_min_mm = spec.center_y_mm - 0.5 * spec.brass_foot_pocket_depth_mm
    foot_pocket_y_max_mm = spec.center_y_mm + 0.5 * spec.brass_foot_pocket_depth_mm
    brass_csk_to_foot_pocket_x_mm = min(
        foot_pocket_half_x_mm - (abs(hx) + csk_radius_mm) for hx, _hy in spec.mounting_holes_world_xy_mm
    )
    brass_csk_to_foot_pocket_y_mm = min(
        min((hy - csk_radius_mm) - foot_pocket_y_min_mm, foot_pocket_y_max_mm - (hy + csk_radius_mm))
        for _hx, hy in spec.mounting_holes_world_xy_mm
    )

    checks: list[tuple[str, bool, str]] = [
        ("flank_wall_thickness", flank_wall_mm >= 2.00 - FLOAT_EPS_MM, f"Flank wall {flank_wall_mm:.2f} mm < 2.00 mm"),
        ("front_wall_thickness", front_wall_mm >= 1.80 - FLOAT_EPS_MM, f"Front wall {front_wall_mm:.2f} mm < 1.80 mm"),
        ("rear_wall_thickness", rear_wall_mm >= 1.80 - FLOAT_EPS_MM, f"Rear wall {rear_wall_mm:.2f} mm < 1.80 mm"),
        (
            "usbc_to_magnet_inner_web",
            usbc_to_magnet_inner_web_mm >= MIN_USBC_TO_MAGNET_WEB_MM - FLOAT_EPS_MM,
            f"USB-C inner web {usbc_to_magnet_inner_web_mm:.2f} mm < {MIN_USBC_TO_MAGNET_WEB_MM:.2f} mm",
        ),
        (
            "usbc_to_magnet_outer_web",
            usbc_to_magnet_outer_web_mm >= MIN_USBC_TO_MAGNET_OUTER_WEB_MM - FLOAT_EPS_MM,
            f"USB-C overmold arch wall to left magnet dogbone {usbc_to_magnet_outer_web_mm:.2f} mm < {MIN_USBC_TO_MAGNET_OUTER_WEB_MM:.2f} mm (CNC/MJF foil wall risk)",
        ),
        (
            "usbc_inner_wall_thickness",
            usbc_inner_wall_thickness_mm >= 1.20 - FLOAT_EPS_MM,
            f"USB-C solid inner wall {usbc_inner_wall_thickness_mm:.2f} mm < 1.20 mm",
        ),
        (
            "usbc_overmold_axial_margin",
            usbc_overmold_axial_margin_mm >= 0.25 - FLOAT_EPS_MM,
            f"USB-C axial plug margin {usbc_overmold_axial_margin_mm:.2f} mm < 0.25 mm past Y=-0.15 mm",
        ),
        (
            "usbc_overmold_clears_chunky_braided",
            spec.rear_usbc_overmold_width_mm >= 13.20 - FLOAT_EPS_MM
            and spec.rear_usbc_overmold_top_z_mm >= 14.45 - FLOAT_EPS_MM,
            f"USB-C arch {spec.rear_usbc_overmold_width_mm:.2f} x Z_top={spec.rear_usbc_overmold_top_z_mm:.2f} clips 13.0x7.5 mm braided plug",
        ),
        (
            "magnet_channel_cnc_corner_radius",
            spec.magnet_channel_corner_radius_mm >= 0.75 - FLOAT_EPS_MM
            and spec.magnet_channel_dogbone_radius_mm >= 0.75 - FLOAT_EPS_MM,
            f"Magnet channel R{spec.magnet_channel_corner_radius_mm:.2f}/dogbone R{spec.magnet_channel_dogbone_radius_mm:.2f} mm requires < Ø1.5 mm tool",
        ),
        (
            "magnet_channel_endmill_ld",
            magnet_channel_endmill_ld <= 6.00 + FLOAT_EPS_MM,
            f"Magnet channel endmill L/D {magnet_channel_endmill_ld:.2f}xD > 6.00xD (Ø{magnet_channel_min_endmill_diam_mm:.2f} mm)",
        ),
        (
            "magnet_channel_corner_flush_relief",
            spec.magnet_channel_dogbone_half_flat_x_mm >= 0.5 * spec.magnet_diameter_mm - FLOAT_EPS_MM,
            f"Magnet channel R{spec.magnet_channel_corner_radius_mm:.2f} + X-dogbone +/-{spec.magnet_channel_dogbone_half_flat_x_mm:.2f} mm pinches Ø{spec.magnet_diameter_mm:.1f} N52 flush",
        ),
        (
            "magnet_lower_rear_wall_intact",
            spec.magnet_lower_wall_thickness_mm >= 0.50 - FLOAT_EPS_MM
            and spec.magnet_upper_pocket_z_min_mm >= spec.tongue_z_min_mm + 0.40 - FLOAT_EPS_MM,
            f"Lower magnet wall {spec.magnet_lower_wall_thickness_mm:.2f} mm / upper Z_min {spec.magnet_upper_pocket_z_min_mm:.2f} mm risks Y=0.00 blowthrough below tongue",
        ),
        (
            "usbc_no_floating_tongue_overhang",
            usbc_cut_overhang_margin_mm >= 0.25 - FLOAT_EPS_MM,
            f"USB-C cut start Y margin ahead of tongue {usbc_cut_overhang_margin_mm:.2f} mm < 0.25 mm",
        ),
        ("roof_above_cavity", roof_above_cavity_mm >= 2.00 - FLOAT_EPS_MM, f"Top deck {roof_above_cavity_mm:.2f} mm < 2.00 mm"),
        ("roof_above_magnet", roof_above_magnet_mm >= 1.00 - FLOAT_EPS_MM, f"Magnet roof {roof_above_magnet_mm:.2f} mm < 1.00 mm"),
        ("roof_above_keeper", roof_above_keeper_mm >= 0.70 - FLOAT_EPS_MM, f"Keeper slot roof {roof_above_keeper_mm:.2f} mm < 0.70 mm"),
        ("brass_floor_thickness", brass_floor_thickness_mm >= 2.00 - FLOAT_EPS_MM, f"Brass floor {brass_floor_thickness_mm:.2f} mm < 2.00 mm"),
        (
            "diffuser_thermal_slip_x",
            diffuser_radial_slip_x_mm >= MIN_DIFFUSER_THERMAL_SLIP_MM - FLOAT_EPS_MM,
            f"Diffuser X thermal slip {diffuser_radial_slip_x_mm:.3f} mm < {MIN_DIFFUSER_THERMAL_SLIP_MM:.3f} mm",
        ),
        (
            "diffuser_thermal_slip_y",
            diffuser_radial_slip_y_mm >= MIN_DIFFUSER_THERMAL_SLIP_MM - FLOAT_EPS_MM,
            f"Diffuser Y thermal slip {diffuser_radial_slip_y_mm:.3f} mm < {MIN_DIFFUSER_THERMAL_SLIP_MM:.3f} mm",
        ),
        (
            "kailh_floor_clearance",
            kailh_floor_clearance_mm >= MIN_KAILH_FLOOR_CLEARANCE_MM - FLOAT_EPS_MM,
            f"Kailh clearance {kailh_floor_clearance_mm:.2f} mm < {MIN_KAILH_FLOOR_CLEARANCE_MM:.2f} mm",
        ),
        (
            "pogo_tail_floor_clearance",
            pogo_tail_floor_clearance_mm >= MIN_POGO_TAIL_FLOOR_CLEARANCE_MM - FLOAT_EPS_MM,
            f"Pogo tail clearance {pogo_tail_floor_clearance_mm:.2f} mm < {MIN_POGO_TAIL_FLOOR_CLEARANCE_MM:.2f} mm",
        ),
        (
            "tongue_notch_x_clearance",
            tongue_notch_pogo_x_margin_mm >= 0.25 - FLOAT_EPS_MM,
            f"Tongue notch X margin {tongue_notch_pogo_x_margin_mm:.2f} mm < 0.25 mm (clips pogo window)",
        ),
        (
            "tongue_notch_z_clearance",
            tongue_notch_pogo_z_margin_mm >= 0.25 - FLOAT_EPS_MM,
            f"Tongue notch Z margin {tongue_notch_pogo_z_margin_mm:.2f} mm < 0.25 mm (clips pogo window)",
        ),
        (
            "tongue_corner_clears_terminal_recess",
            tongue_corner_radial_clearance_mm >= 0.08 - FLOAT_EPS_MM,
            f"Tongue outer corner radial clearance {tongue_corner_radial_clearance_mm:.3f} mm < 0.08 mm vs #8 R2.00 recess",
        ),
        (
            "keeper_boss_to_bend_clearance",
            keeper_boss_to_bend_clearance_mm >= 0.50 - FLOAT_EPS_MM,
            f"Keeper boss collides with R1.0 bend tangent ({keeper_boss_to_bend_clearance_mm:.2f} mm < 0.50 mm)",
        ),
        (
            "keeper_hole_to_bend_dfm",
            keeper_hole_to_bend_clearance_mm >= 1.50 - FLOAT_EPS_MM,
            f"Keeper M2 hole-to-bend clearance {keeper_hole_to_bend_clearance_mm:.2f} mm < 1.50 mm (1.5t)",
        ),
        (
            "keeper_hole_to_flange_edge_dfm",
            keeper_hole_to_flange_edge_mm >= 1.50 - FLOAT_EPS_MM,
            f"Keeper M2 hole-to-edge margin {keeper_hole_to_flange_edge_mm:.2f} mm < 1.50 mm (1.5t)",
        ),
        (
            "magnet_vertical_dropin_clear_of_bosses",
            keeper_boss_to_magnet_channel_mm >= 1.50 - FLOAT_EPS_MM,
            f"Keeper boss crowds magnet insertion lane ({keeper_boss_to_magnet_channel_mm:.2f} mm < 1.50 mm)",
        ),
        (
            "keeper_slot_clears_plate_width",
            keeper_slot_x_clearance_mm >= 0.04 - FLOAT_EPS_MM,
            f"Keeper upper slot corner clip ({keeper_slot_x_clearance_mm:.3f} mm < 0.04 mm)",
        ),
        (
            "datum_rib_no_undercut",
            abs(datum_rib_roof_gap_mm) <= FLOAT_EPS_MM,
            f"Shell PCB X-datum ribs stop {datum_rib_roof_gap_mm:.2f} mm below cavity roof (3-axis undercut!)",
        ),
        (
            "diffuser_magnet_stop_clearance",
            0.05 <= diffuser_stop_to_magnet_gap_mm <= 0.30,
            f"Diffuser magnet-stop gap {diffuser_stop_to_magnet_gap_mm:.2f} mm outside [0.05, 0.30 mm]",
        ),
        (
            "hall_trigger_magnet_removed",
            not spec.has_hall_trigger_magnet_pocket,
            "Legacy Hall trigger magnet pocket must be absent per ADR-0012",
        ),
        (
            "internal_corner_radii",
            spec.shell_cavity_corner_radius_mm >= 1.50 - FLOAT_EPS_MM
            and spec.key_well_corner_radius_mm >= 1.50 - FLOAT_EPS_MM,
            "Internal CNC vertical corner radii must be >= 1.50 mm",
        ),
        (
            "h1_h4_thread_engagement",
            h1_h4_thread_engagement_mm >= MIN_M2_THREAD_ENGAGEMENT_MM - FLOAT_EPS_MM,
            f"H1-H4 M2.0 thread engagement {h1_h4_thread_engagement_mm:.2f} mm < {MIN_M2_THREAD_ENGAGEMENT_MM:.2f} mm",
        ),
        (
            "h1_h4_blind_tip_clearance",
            h1_h4_blind_tip_clearance_mm >= MIN_M2_BLIND_TIP_CLEARANCE_MM - FLOAT_EPS_MM,
            f"H1-H4 blind tap-hole tip clearance {h1_h4_blind_tip_clearance_mm:.2f} mm < {MIN_M2_BLIND_TIP_CLEARANCE_MM:.2f} mm",
        ),
        (
            "h1_h4_pcb_z_decoupling",
            h1_h4_pcb_wc_clearance_mm > FLOAT_EPS_MM,
            f"H1-H4 shell boss Z={spec.shell_m2_boss_z_min_mm:.2f} mm over-constrains worst-case +0.16 mm FR-4 PCB (clearance={h1_h4_pcb_wc_clearance_mm:.3f} mm <= 0)",
        ),
        (
            "keeper_boss_to_slot_wall",
            keeper_boss_to_slot_wall_mm >= 0.80 - FLOAT_EPS_MM,
            f"Keeper boss-to-slot wall {keeper_boss_to_slot_wall_mm:.2f} mm < 0.80 mm (thin CNC sliver)",
        ),
        (
            "h1_h4_drill_ld",
            h1_h4_drill_depth_mm <= 8.00 + FLOAT_EPS_MM and h1_h4_drill_ld <= 5.00 + FLOAT_EPS_MM,
            f"H1-H4 blind M2.0 drill {h1_h4_drill_depth_mm:.2f} mm ({h1_h4_drill_ld:.2f}xD) exceeds 8.00 mm / 5.00xD",
        ),
        (
            "h1_h4_roof_above_drill_point",
            h1_h4_roof_above_drill_point_mm >= 2.00 - FLOAT_EPS_MM,
            f"H1-H4 solid roof above 118° drill point {h1_h4_roof_above_drill_point_mm:.2f} mm < 2.00 mm (top-deck breakthrough risk)",
        ),
        (
            "pogo_cutout_top_clearance",
            pogo_cutout_top_clearance_mm >= 0.45 - FLOAT_EPS_MM,
            f"Rear pogo cutout top clearance {pogo_cutout_top_clearance_mm:.2f} mm < 0.45 mm nominal (tight vs +0.34 mm stackup)",
        ),
        (
            "brass_csk_to_foot_pocket_x",
            brass_csk_to_foot_pocket_x_mm >= 0.50 - FLOAT_EPS_MM,
            f"H1-H4 CSK to underside foot pocket X wall {brass_csk_to_foot_pocket_x_mm:.2f} mm < 0.50 mm (feather-edge risk)",
        ),
        (
            "brass_csk_to_foot_pocket_y",
            brass_csk_to_foot_pocket_y_mm >= 0.50 - FLOAT_EPS_MM,
            f"H1-H4 CSK to underside foot pocket Y wall {brass_csk_to_foot_pocket_y_mm:.2f} mm < 0.50 mm (feather-edge risk)",
        ),
    ]

    for check_name, passed, message in checks:
        if not passed:
            failures.append(f"{check_name}: {message}")

    return {
        "passed": len(failures) == 0,
        "failures": failures,
        "metrics": {
            "flank_wall_mm": round(flank_wall_mm, 3),
            "front_wall_mm": round(front_wall_mm, 3),
            "rear_wall_mm": round(rear_wall_mm, 3),
            "usbc_to_magnet_inner_web_mm": round(usbc_to_magnet_inner_web_mm, 3),
            "usbc_to_magnet_outer_web_mm": round(usbc_to_magnet_outer_web_mm, 3),
            "usbc_inner_wall_thickness_mm": round(usbc_inner_wall_thickness_mm, 3),
            "usbc_overmold_axial_margin_mm": round(usbc_overmold_axial_margin_mm, 3),
            "roof_above_cavity_mm": round(roof_above_cavity_mm, 3),
            "roof_above_magnet_mm": round(roof_above_magnet_mm, 3),
            "roof_above_keeper_mm": round(roof_above_keeper_mm, 3),
            "brass_floor_thickness_mm": round(brass_floor_thickness_mm, 3),
            "diffuser_radial_thermal_slip_x_mm": round(diffuser_radial_slip_x_mm, 3),
            "diffuser_radial_thermal_slip_y_mm": round(diffuser_radial_slip_y_mm, 3),
            "kailh_to_brass_floor_clearance_mm": round(kailh_floor_clearance_mm, 3),
            "pogo_tail_to_brass_floor_clearance_mm": round(pogo_tail_floor_clearance_mm, 3),
            "tongue_notch_pogo_x_margin_mm": round(tongue_notch_pogo_x_margin_mm, 3),
            "tongue_notch_pogo_z_margin_mm": round(tongue_notch_pogo_z_margin_mm, 3),
            "tongue_corner_radial_clearance_mm": round(tongue_corner_radial_clearance_mm, 3),
            "keeper_boss_to_bend_clearance_mm": round(keeper_boss_to_bend_clearance_mm, 3),
            "keeper_hole_to_bend_clearance_mm": round(keeper_hole_to_bend_clearance_mm, 3),
            "keeper_hole_to_flange_edge_mm": round(keeper_hole_to_flange_edge_mm, 3),
            "keeper_boss_to_magnet_channel_mm": round(keeper_boss_to_magnet_channel_mm, 3),
            "diffuser_stop_to_magnet_gap_mm": round(diffuser_stop_to_magnet_gap_mm, 3),
            "h1_h4_thread_engagement_mm": round(h1_h4_thread_engagement_mm, 3),
            "h1_h4_blind_tip_clearance_mm": round(h1_h4_blind_tip_clearance_mm, 3),
            "h1_h4_pcb_wc_clearance_mm": round(h1_h4_pcb_wc_clearance_mm, 3),
            "h1_h4_drill_depth_mm": round(h1_h4_drill_depth_mm, 3),
            "h1_h4_drill_ld": round(h1_h4_drill_ld, 3),
            "h1_h4_roof_above_drill_point_mm": round(h1_h4_roof_above_drill_point_mm, 3),
            "magnet_channel_endmill_ld": round(magnet_channel_endmill_ld, 3),
            "keeper_boss_to_slot_wall_mm": round(keeper_boss_to_slot_wall_mm, 3),
            "pogo_cutout_top_clearance_mm": round(pogo_cutout_top_clearance_mm, 3),
            "brass_csk_to_foot_pocket_x_mm": round(brass_csk_to_foot_pocket_x_mm, 3),
            "brass_csk_to_foot_pocket_y_mm": round(brass_csk_to_foot_pocket_y_mm, 3),
        },
    }


# ---------------------------------------------------------------------------
# Merged #29 ECAD 88-Component 3D Clearance Audit
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Aabb3D:
    """Axis-aligned 3D bounding box in world millimeters."""

    name: str
    x0: float
    x1: float
    y0: float
    y1: float
    z0: float
    z1: float

    def overlaps(self, other: Aabb3D, eps: float = 1e-4) -> bool:
        """Return True when two boxes strictly intersect beyond `eps` along all three axes."""
        return (
            self.x0 < other.x1 - eps
            and self.x1 > other.x0 + eps
            and self.y0 < other.y1 - eps
            and self.y1 > other.y0 + eps
            and self.z0 < other.z1 - eps
            and self.z1 > other.z0 + eps
        )


def _parse_eagle_rotation(rotation_text: str) -> tuple[bool, float]:
    """Parse an EAGLE element `rot` attribute into `(is_mirrored, angle_deg)`."""
    match = EAGLE_ROTATION_RE.match(rotation_text.strip())
    if match is None:
        raise ValueError(f"Unsupported EAGLE rotation syntax: {rotation_text!r}")
    is_mirrored = match.group(1) == "M"
    angle_deg = float(match.group(2)) % 360.0
    return is_mirrored, angle_deg


def _component_world_aabbs(spec: PadMcadSpec, element: ET.Element) -> list[Aabb3D]:
    """Convert an EAGLE board `<element>` into physically accurate 3D world AABB(s) (mm)."""
    refdes = element.attrib["name"]
    package_name = element.attrib["package"]
    if package_name not in PACKAGE_HEIGHT_MM:
        raise ValueError(f"Unknown ECAD package height for {refdes}: {package_name!r}")
    half_x, half_y, height_mm = PACKAGE_HEIGHT_MM[package_name]
    is_mirrored, angle_deg = _parse_eagle_rotation(element.attrib.get("rot", "R0"))
    if abs(angle_deg - 90.0) < 1e-3 or abs(angle_deg - 270.0) < 1e-3:
        half_x, half_y = half_y, half_x

    world_x = float(element.attrib["x"]) + spec.pcb_origin_world_x_mm
    world_y = float(element.attrib["y"]) + spec.pcb_origin_world_y_mm

    if package_name == "KAILH_CPG151101S11_MX_5PIN_HOTSWAP":
        # Kailh hot-swap sockets mount exclusively on the bottom side (-Z below PCB)
        return [
            Aabb3D(
                name=refdes,
                x0=world_x - half_x,
                x1=world_x + half_x,
                y0=world_y - half_y,
                y1=world_y + half_y,
                z0=spec.pcb_z_bottom_mm - height_mm,
                z1=spec.pcb_z_bottom_mm,
            )
        ]
    if package_name == "MILL_MAX_399_5PIN_RA_TARGET_THT":
        # Split top insulator (Z=8.90..11.44, Y up to -0.112) from bottom TH solder tails at PTH row (Y=-5.70)
        return [
            Aabb3D(
                name=refdes,
                x0=world_x - half_x,
                x1=world_x + half_x,
                y0=world_y - 0.50,
                y1=world_y + MILL_MAX_399_TARGET_FACE_FROM_PTH_MM,
                z0=spec.pcb_z_top_mm,
                z1=spec.pcb_z_top_mm + height_mm,
            ),
            Aabb3D(
                name=f"{refdes}_tails",
                x0=world_x - half_x,
                x1=world_x + half_x,
                y0=world_y - 0.50,
                y1=world_y + 0.50,
                z0=spec.pogo_tail_tip_z_mm,
                z1=spec.pcb_z_bottom_mm,
            ),
        ]
    if package_name == "GCT_USB4105_GF_A_USBC_16PIN":
        # Split top stainless shell (Z=8.90..12.21) from bottom TH shield stakes (Y=-8.78..-4.60, Z=6.35..7.30)
        return [
            Aabb3D(
                name=refdes,
                x0=world_x - half_x,
                x1=world_x + half_x,
                y0=world_y + GCT_USB4105_MOUTH_OFFSET_FROM_ORIGIN_Y_MM - GCT_USB4105_BODY_DEPTH_MM,
                y1=world_y + GCT_USB4105_MOUTH_OFFSET_FROM_ORIGIN_Y_MM,
                z0=spec.pcb_z_top_mm,
                z1=spec.pcb_z_top_mm + height_mm,
            ),
            Aabb3D(
                name=f"{refdes}_stakes",
                x0=world_x - half_x,
                x1=world_x + half_x,
                y0=world_y - 4.50,
                y1=world_y + 0.40,
                z0=spec.pcb_z_bottom_mm - GCT_USB4105_SHELL_STAKE_BELOW_PCB_MM,
                z1=spec.pcb_z_bottom_mm,
            ),
        ]
    if is_mirrored:
        return [
            Aabb3D(
                name=refdes,
                x0=world_x - half_x,
                x1=world_x + half_x,
                y0=world_y - half_y,
                y1=world_y + half_y,
                z0=spec.pcb_z_bottom_mm - height_mm,
                z1=spec.pcb_z_bottom_mm,
            )
        ]
    return [
        Aabb3D(
            name=refdes,
            x0=world_x - half_x,
            x1=world_x + half_x,
            y0=world_y - half_y,
            y1=world_y + half_y,
            z0=spec.pcb_z_top_mm,
            z1=spec.pcb_z_top_mm + height_mm,
        )
    ]


def _mcad_keepout_solids(spec: PadMcadSpec) -> list[Aabb3D]:
    """Return conservative 3D AABBs for all internal MCAD solids that must clear PCB components."""
    solids: list[Aabb3D] = []
    half_body_width = 0.5 * spec.body_width_mm

    solids.append(
        Aabb3D(
            name="OWO-PAD-BAS-001_floor",
            x0=-half_body_width,
            x1=half_body_width,
            y0=-spec.body_depth_mm,
            y1=0.0,
            z0=spec.z_brass_bottom_mm,
            z1=spec.brass_pocket_floor_z_mm,
        )
    )
    standoff_radius = 0.5 * spec.brass_standoff_od_mm
    shell_boss_radius = 0.5 * spec.shell_m2_boss_od_mm
    brass_rabbet_floor_z = spec.z_brass_top_mm - spec.diffuser_rabbet_height_mm
    for hole_index, (hole_x, hole_y) in enumerate(spec.mounting_holes_world_xy_mm, start=1):
        solids.append(
            Aabb3D(
                name=f"OWO-PAD-BAS-001_standoff_H{hole_index}",
                x0=hole_x - standoff_radius,
                x1=hole_x + standoff_radius,
                y0=hole_y - standoff_radius,
                y1=hole_y + standoff_radius,
                z0=spec.brass_pocket_floor_z_mm,
                z1=spec.pcb_z_bottom_mm,
            )
        )
        brass_web_x0, brass_web_x1 = (
            (-0.5 * spec.diffuser_inner_width_mm, hole_x)
            if hole_x < 0.0
            else (hole_x, 0.5 * spec.diffuser_inner_width_mm)
        )
        solids.append(
            Aabb3D(
                name=f"OWO-PAD-BAS-001_standoff_web_H{hole_index}",
                x0=brass_web_x0,
                x1=brass_web_x1,
                y0=hole_y - standoff_radius,
                y1=hole_y + standoff_radius,
                z0=spec.brass_pocket_floor_z_mm,
                z1=brass_rabbet_floor_z,
            )
        )
        solids.append(
            Aabb3D(
                name=f"OWO-PAD-SHL-001_boss_H{hole_index}",
                x0=hole_x - shell_boss_radius,
                x1=hole_x + shell_boss_radius,
                y0=hole_y - shell_boss_radius,
                y1=hole_y + shell_boss_radius,
                z0=spec.shell_m2_boss_z_min_mm,
                z1=spec.shell_cavity_ceiling_z_mm,
            )
        )
        web_half_y = min(shell_boss_radius, 1.80)
        web_x0, web_x1 = (-0.5 * spec.shell_cavity_width_mm, hole_x) if hole_x < 0.0 else (hole_x, 0.5 * spec.shell_cavity_width_mm)
        solids.append(
            Aabb3D(
                name=f"OWO-PAD-SHL-001_boss_web_H{hole_index}",
                x0=web_x0,
                x1=web_x1,
                y0=hole_y - web_half_y,
                y1=hole_y + web_half_y,
                z0=spec.shell_m2_boss_z_min_mm,
                z1=spec.shell_cavity_ceiling_z_mm,
            )
        )

    diffuser_z_min = spec.z_diffuser_bottom_mm - spec.diffuser_lip_height_mm
    diffuser_z_max = spec.z_diffuser_top_mm + spec.diffuser_lip_height_mm
    diffuser_outer_half_x = 0.5 * spec.diffuser_outer_width_mm
    diffuser_inner_half_x = 0.5 * spec.diffuser_inner_width_mm
    diffuser_outer_y_min = spec.center_y_mm - 0.5 * spec.diffuser_outer_depth_mm
    diffuser_outer_y_max = spec.center_y_mm + 0.5 * spec.diffuser_outer_depth_mm
    diffuser_inner_y_min = spec.center_y_mm - 0.5 * spec.diffuser_inner_depth_mm
    diffuser_inner_y_max = spec.center_y_mm + 0.5 * spec.diffuser_inner_depth_mm

    solids.extend(
        [
            Aabb3D(
                name="OWO-PAD-DIF-001_wall_rear",
                x0=-diffuser_outer_half_x,
                x1=diffuser_outer_half_x,
                y0=diffuser_inner_y_max,
                y1=diffuser_outer_y_max,
                z0=diffuser_z_min,
                z1=diffuser_z_max,
            ),
            Aabb3D(
                name="OWO-PAD-DIF-001_wall_front",
                x0=-diffuser_outer_half_x,
                x1=diffuser_outer_half_x,
                y0=diffuser_outer_y_min,
                y1=diffuser_inner_y_min,
                z0=diffuser_z_min,
                z1=diffuser_z_max,
            ),
            Aabb3D(
                name="OWO-PAD-DIF-001_wall_left",
                x0=-diffuser_outer_half_x,
                x1=-diffuser_inner_half_x,
                y0=diffuser_outer_y_min,
                y1=diffuser_outer_y_max,
                z0=diffuser_z_min,
                z1=diffuser_z_max,
            ),
            Aabb3D(
                name="OWO-PAD-DIF-001_wall_right",
                x0=diffuser_inner_half_x,
                x1=diffuser_outer_half_x,
                y0=diffuser_outer_y_min,
                y1=diffuser_outer_y_max,
                z0=diffuser_z_min,
                z1=diffuser_z_max,
            ),
        ]
    )
    stop_half_x = 0.5 * spec.diffuser_magnet_stop_width_mm
    for side_label, magnet_x in (("left", -spec.magnet_center_x_mm), ("right", spec.magnet_center_x_mm)):
        solids.append(
            Aabb3D(
                name=f"OWO-PAD-DIF-001_magnet_stop_{side_label}",
                x0=magnet_x - stop_half_x,
                x1=magnet_x + stop_half_x,
                y0=spec.diffuser_magnet_stop_y_min_mm,
                y1=spec.diffuser_magnet_stop_y_max_mm,
                z0=spec.z_diffuser_top_mm,
                z1=spec.diffuser_magnet_stop_z_max_mm,
            )
        )

    cavity_half_x = 0.5 * spec.shell_cavity_width_mm
    solids.extend(
        [
            Aabb3D(
                name="OWO-PAD-SHL-001_roof_rear",
                x0=-half_body_width,
                x1=half_body_width,
                y0=spec.key_row_y_mm + 0.5 * spec.key_well_depth_mm,
                y1=0.0,
                z0=spec.shell_cavity_ceiling_z_mm,
                z1=spec.body_height_mm,
            ),
            Aabb3D(
                name="OWO-PAD-SHL-001_pcb_datum_rib_left",
                x0=-cavity_half_x,
                x1=-spec.shell_pcb_datum_pad_half_x_mm,
                y0=spec.shell_pcb_datum_pad_y_min_mm,
                y1=spec.shell_pcb_datum_pad_y_max_mm,
                z0=spec.shell_pcb_datum_pad_z_min_mm,
                z1=spec.shell_pcb_datum_pad_z_max_mm,
            ),
            Aabb3D(
                name="OWO-PAD-SHL-001_pcb_datum_rib_right",
                x0=spec.shell_pcb_datum_pad_half_x_mm,
                x1=cavity_half_x,
                y0=spec.shell_pcb_datum_pad_y_min_mm,
                y1=spec.shell_pcb_datum_pad_y_max_mm,
                z0=spec.shell_pcb_datum_pad_z_min_mm,
                z1=spec.shell_pcb_datum_pad_z_max_mm,
            ),
        ]
    )

    notch_half_x = 0.5 * spec.keeper_pogo_notch_width_mm
    keeper_half_x = 0.5 * spec.keeper_width_mm
    solids.extend(
        [
            Aabb3D(
                name="OWO-MAG-001_vertical_left",
                x0=-keeper_half_x,
                x1=-notch_half_x,
                y0=spec.keeper_y_min_mm,
                y1=spec.keeper_y_max_mm,
                z0=spec.keeper_z_min_mm,
                z1=spec.keeper_z_max_mm,
            ),
            Aabb3D(
                name="OWO-MAG-001_vertical_right",
                x0=notch_half_x,
                x1=keeper_half_x,
                y0=spec.keeper_y_min_mm,
                y1=spec.keeper_y_max_mm,
                z0=spec.keeper_z_min_mm,
                z1=spec.keeper_z_max_mm,
            ),
            Aabb3D(
                name="OWO-MAG-001_vertical_bridge",
                x0=-notch_half_x,
                x1=notch_half_x,
                y0=spec.keeper_y_min_mm,
                y1=spec.keeper_y_max_mm,
                z0=spec.keeper_pogo_notch_z_max_mm,
                z1=spec.keeper_z_max_mm,
            ),
            Aabb3D(
                name="OWO-MAG-001_flange_left",
                x0=-keeper_half_x,
                x1=-notch_half_x,
                y0=spec.keeper_flange_y_min_mm,
                y1=spec.keeper_y_max_mm,
                z0=spec.keeper_z_min_mm,
                z1=spec.keeper_z_min_mm + spec.keeper_thickness_mm,
            ),
            Aabb3D(
                name="OWO-MAG-001_flange_right",
                x0=notch_half_x,
                x1=keeper_half_x,
                y0=spec.keeper_flange_y_min_mm,
                y1=spec.keeper_y_max_mm,
                z0=spec.keeper_z_min_mm,
                z1=spec.keeper_z_min_mm + spec.keeper_thickness_mm,
            ),
        ]
    )
    screw_head_radius = 0.5 * KEEPER_SCREW_HEAD_DIAM_MM
    keeper_boss_radius = 0.5 * spec.keeper_boss_od_mm
    for side_label, (bolt_x, bolt_y) in zip(("left", "right"), spec.keeper_bolt_xy_mm):
        solids.append(
            Aabb3D(
                name=f"M2_keeper_bolt_head_{side_label}",
                x0=bolt_x - screw_head_radius,
                x1=bolt_x + screw_head_radius,
                y0=bolt_y - screw_head_radius,
                y1=bolt_y + screw_head_radius,
                z0=spec.keeper_z_min_mm - spec.keeper_screw_head_height_mm,
                z1=spec.keeper_z_min_mm,
            )
        )
        solids.append(
            Aabb3D(
                name=f"OWO-PAD-SHL-001_keeper_boss_{side_label}",
                x0=bolt_x - keeper_boss_radius,
                x1=bolt_x + keeper_boss_radius,
                y0=bolt_y - keeper_boss_radius,
                y1=bolt_y + keeper_boss_radius,
                z0=spec.keeper_boss_z_min_mm,
                z1=spec.shell_cavity_ceiling_z_mm,
            )
        )

    magnet_radius = 0.5 * spec.magnet_diameter_mm
    for side_label, magnet_x in (("left", -spec.magnet_center_x_mm), ("right", spec.magnet_center_x_mm)):
        solids.append(
            Aabb3D(
                name=f"N52_magnet_{side_label}",
                x0=magnet_x - magnet_radius,
                x1=magnet_x + magnet_radius,
                y0=spec.magnet_front_y_mm - spec.magnet_thickness_mm,
                y1=spec.magnet_front_y_mm,
                z0=spec.magnet_center_z_mm - magnet_radius,
                z1=spec.magnet_center_z_mm + magnet_radius,
            )
        )

    solids.append(
        Aabb3D(
            name="OWO-PAD-PLT-001_switch_plate",
            x0=spec.switch_plate_origin_world_x_mm,
            x1=spec.switch_plate_origin_world_x_mm + spec.switch_plate_width_mm,
            y0=spec.switch_plate_origin_world_y_mm,
            y1=spec.switch_plate_origin_world_y_mm + spec.switch_plate_depth_mm,
            z0=spec.switch_plate_z_bottom_mm,
            z1=spec.switch_plate_z_top_mm,
        )
    )
    return solids


def _load_kicad_pcb_elements(pcb_path: pathlib.Path) -> list[ET.Element]:
    """Parse footprints from a KiCad 10 .kicad_pcb into EAGLE-compatible Element wrappers (Y_pcb = -Y_kicad)."""
    text = pcb_path.read_text(encoding="utf-8")
    if not text.lstrip().startswith("(kicad_pcb"):
        raise ValueError(f"Not a KiCad 10 .kicad_pcb file: {pcb_path}")
    elements: list[ET.Element] = []
    for fm in re.finditer(r'\t\(footprint "([^"]+)"(.*?)\n\t\)', text, re.S):
        fp_full, body = fm.group(1), fm.group(2)
        pkg = fp_full.split(":", 1)[1] if ":" in fp_full else fp_full
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', body)
        at_m = re.search(r'\n\t\t\(at ([^ ]+) ([^ )]+)(?: ([^ )]+))?\)', body)
        ly_m = re.search(r'\n\t\t\(layer "([^"]+)"\)', body)
        if not (ref_m and at_m and ly_m):
            continue
        x = float(at_m.group(1))
        y = -float(at_m.group(2))
        rot_deg = int(round(float(at_m.group(3) or "0"))) % 360
        layer = ly_m.group(1)
        rot_str = f"MR{rot_deg}" if layer == "B.Cu" else f"R{rot_deg}"
        elements.append(
            ET.Element(
                "element",
                {"name": ref_m.group(1), "package": pkg, "x": f"{x:.4f}", "y": f"{y:.4f}", "rot": rot_str},
            )
        )
    return elements


def _load_kicad_plate_hole_centers(plate_path: pathlib.Path) -> list[tuple[float, float]]:
    """Extract M2.0 corner clearance centers (Y_pcb = -Y_kicad) from switch-plate KiCad 10 .kicad_pcb."""
    text = plate_path.read_text(encoding="utf-8")
    if not text.lstrip().startswith("(kicad_pcb"):
        raise ValueError(f"Not a KiCad 10 .kicad_pcb file: {plate_path}")
    centers: list[tuple[float, float]] = []
    arc_re = re.compile(
        r'\(gr_arc\s+\(start ([^ ]+) ([^ )]+)\)\s+\(mid ([^ ]+) ([^ )]+)\)\s+\(end ([^ ]+) ([^ )]+)\).*?\(layer "Edge\.Cuts"\)',
        re.S,
    )
    for m in arc_re.finditer(text):
        x1, y1 = float(m.group(1)), -float(m.group(2))
        x2, y2 = float(m.group(3)), -float(m.group(4))
        x3, y3 = float(m.group(5)), -float(m.group(6))
        d = 2.0 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
        if abs(d) < 1e-6:
            continue
        ux = ((x1 * x1 + y1 * y1) * (y2 - y3) + (x2 * x2 + y2 * y2) * (y3 - y1) + (x3 * x3 + y3 * y3) * (y1 - y2)) / d
        uy = ((x1 * x1 + y1 * y1) * (x3 - x2) + (x2 * x2 + y2 * y2) * (x1 - x3) + (x3 * x3 + y3 * y3) * (x2 - x1)) / d
        radius = math.hypot(x1 - ux, y1 - uy)
        if 2.0 <= radius <= 3.0:
            centers.append((ux, uy))
    return centers


def audit_ecad_clearances(
    spec: PadMcadSpec,
    brd_path: pathlib.Path = DEFAULT_PAD_BRD_PATH,
    plate_brd_path: pathlib.Path = DEFAULT_PLATE_BRD_PATH,
) -> dict[str, Any]:
    """Cross-check MCAD 1:1 against canonical KiCad 10 OwO-Pad-2x1.kicad_pcb & switch-plate .kicad_pcb."""
    try:
        elements = _load_kicad_pcb_elements(brd_path)
        plate_hole_xy = _load_kicad_plate_hole_centers(plate_brd_path)
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Failed to parse KiCad 10 ECAD PCB files: {exc}") from exc

    elements_by_name = {element.attrib["name"]: element for element in elements}
    failures: list[str] = []
    collisions: list[str] = []

    max_hole_error_mm = 0.0
    for hole_index, (expected_x, expected_y) in enumerate(spec.mounting_holes_world_xy_mm, start=1):
        hole_element = elements_by_name.get(f"H{hole_index}")
        if hole_element is None:
            failures.append(f"Missing PCB mounting hole H{hole_index}")
            continue
        world_x = float(hole_element.attrib["x"]) + spec.pcb_origin_world_x_mm
        world_y = float(hole_element.attrib["y"]) + spec.pcb_origin_world_y_mm
        error_mm = math.hypot(world_x - expected_x, world_y - expected_y)
        max_hole_error_mm = max(max_hole_error_mm, error_mm)
        if error_mm > 0.01:
            failures.append(
                f"H{hole_index} world mismatch: PCB ({world_x:.3f},{world_y:.3f}) vs MCAD ({expected_x:.3f},{expected_y:.3f})"
            )

    plate_holes = [
        (
            px + spec.switch_plate_origin_world_x_mm,
            py + spec.switch_plate_origin_world_y_mm,
        )
        for px, py in plate_hole_xy
    ]
    for expected_x, expected_y in spec.mounting_holes_world_xy_mm:
        if not any(math.hypot(plate_x - expected_x, plate_y - expected_y) <= 0.01 for plate_x, plate_y in plate_holes):
            failures.append(f"Switch plate missing M2.0 hole at world ({expected_x:.2f}, {expected_y:.2f})")

    max_switch_error_mm = 0.0
    for switch_index, expected_switch_x in enumerate(spec.key_centers_x_mm, start=1):
        switch_element = elements_by_name.get(f"SW{switch_index}")
        if switch_element is None:
            failures.append(f"Missing PCB switch SW{switch_index}")
            continue
        world_x = float(switch_element.attrib["x"]) + spec.pcb_origin_world_x_mm
        world_y = float(switch_element.attrib["y"]) + spec.pcb_origin_world_y_mm
        error_mm = math.hypot(world_x - expected_switch_x, world_y - spec.key_row_y_mm)
        max_switch_error_mm = max(max_switch_error_mm, error_mm)
        if error_mm > 0.01:
            failures.append(
                f"SW{switch_index} mismatch: PCB ({world_x:.3f},{world_y:.3f}) vs MCAD ({expected_switch_x:.3f},{spec.key_row_y_mm:.3f})"
            )

    j1_world_x_mm = 0.0
    j1_element = elements_by_name.get("J1")
    if j1_element is None:
        failures.append("Missing PCB USB-C receptacle J1")
    else:
        j1_world_x_mm = float(j1_element.attrib["x"]) + spec.pcb_origin_world_x_mm
        j1_z_min = spec.pcb_z_top_mm
        j1_z_max = spec.pcb_z_top_mm + GCT_USB4105_BODY_HEIGHT_MM
        cutout_x_min = spec.rear_usbc_center_x_mm - 0.5 * spec.rear_usbc_inner_width_mm
        cutout_x_max = spec.rear_usbc_center_x_mm + 0.5 * spec.rear_usbc_inner_width_mm
        cutout_z_min = spec.rear_usbc_center_z_mm - 0.5 * spec.rear_usbc_inner_height_mm
        cutout_z_max = spec.rear_usbc_center_z_mm + 0.5 * spec.rear_usbc_inner_height_mm
        if abs(j1_world_x_mm - spec.rear_usbc_center_x_mm) > 0.01:
            failures.append(f"J1 USB-C X mismatch: PCB {j1_world_x_mm:.3f} vs MCAD {spec.rear_usbc_center_x_mm:.3f}")
        if (j1_world_x_mm - 0.5 * GCT_USB4105_BODY_WIDTH_MM) < cutout_x_min + 0.15 or (
            j1_world_x_mm + 0.5 * GCT_USB4105_BODY_WIDTH_MM
        ) > cutout_x_max - 0.15:
            failures.append("J1 USB-C body X width lacks >= 0.15 mm/side clearance in cutout")
        if j1_z_min < cutout_z_min + 0.10 or j1_z_max > cutout_z_max - 0.10:
            failures.append(
                f"J1 USB-C Z shell [{j1_z_min:.2f}, {j1_z_max:.2f}] clipped by cutout [{cutout_z_min:.2f}, {cutout_z_max:.2f}]"
            )

    j2_target_face_y_mm = 0.0
    j2_element = elements_by_name.get("J2")
    if j2_element is None:
        failures.append("Missing PCB 5-pin pogo target strip J2")
    else:
        j2_world_x = float(j2_element.attrib["x"]) + spec.pcb_origin_world_x_mm
        j2_world_y = float(j2_element.attrib["y"]) + spec.pcb_origin_world_y_mm
        j2_target_face_y_mm = j2_world_y + MILL_MAX_399_TARGET_FACE_FROM_PTH_MM
        if abs(j2_world_x - spec.pogo_center_x_mm) > 0.01:
            failures.append(f"J2 pogo X mismatch: PCB {j2_world_x:.3f} vs MCAD {spec.pogo_center_x_mm:.3f}")
        if abs(j2_world_y - spec.pogo_pth_y_mm) > 0.01:
            failures.append(f"J2 pogo PTH Y mismatch: PCB {j2_world_y:.3f} vs MCAD {spec.pogo_pth_y_mm:.3f}")
        if (
            spec.pogo_cutout_z_min_mm > spec.pcb_z_top_mm - 0.15
            or spec.pogo_cutout_z_max_mm < spec.pogo_insulator_top_z_mm + 0.15
        ):
            failures.append("J2 pogo insulator Z=[8.90, 11.44] lacks >= 0.15 mm clearance in cutout")

    diffuser_inner_half_x = 0.5 * spec.diffuser_inner_width_mm
    diffuser_inner_y_min = spec.center_y_mm - 0.5 * spec.diffuser_inner_depth_mm
    diffuser_inner_y_max = spec.center_y_mm + 0.5 * spec.diffuser_inner_depth_mm
    underglow_leds_ok = 0
    for led_ref in ("D4", "D5", "D6", "D7"):
        led_element = elements_by_name.get(led_ref)
        if led_element is None:
            failures.append(f"Missing underglow LED {led_ref}")
            continue
        led_x = float(led_element.attrib["x"]) + spec.pcb_origin_world_x_mm
        led_y = float(led_element.attrib["y"]) + spec.pcb_origin_world_y_mm
        if (-diffuser_inner_half_x + 1.0 <= led_x <= diffuser_inner_half_x - 1.0) and (
            diffuser_inner_y_min + 1.0 <= led_y <= diffuser_inner_y_max - 1.0
        ):
            underglow_leds_ok += 1
        else:
            failures.append(f"Underglow LED {led_ref} ({led_x:.2f},{led_y:.2f}) too close to Diffuser Rim inner wall")

    c5_clearance_mm = 0.0
    c5_element = elements_by_name.get("C5")
    if c5_element is not None:
        c5_box = _component_world_aabbs(spec, c5_element)[0]
        c5_clearance_mm = diffuser_inner_y_max - c5_box.y1

    keepout_solids = _mcad_keepout_solids(spec)
    cavity_half_x = 0.5 * spec.shell_cavity_width_mm
    for element in elements:
        for component_box in _component_world_aabbs(spec, element):
            # J2 top insulator intentionally protrudes through rear pogo cutout to Y = -0.112 mm
            if component_box.name != "J2":
                if component_box.x0 < -cavity_half_x or component_box.x1 > cavity_half_x:
                    collisions.append(
                        f"{component_box.name} X=[{component_box.x0:.2f},{component_box.x1:.2f}] hits shell flank wall"
                    )
                if component_box.y0 < spec.shell_cavity_y_min_mm or component_box.y1 > spec.shell_cavity_y_max_mm:
                    collisions.append(
                        f"{component_box.name} Y=[{component_box.y0:.2f},{component_box.y1:.2f}] hits shell front/rear wall"
                    )
            for solid in keepout_solids:
                if component_box.overlaps(solid):
                    collisions.append(
                        f"{component_box.name} Z=[{component_box.z0:.2f},{component_box.z1:.2f}] overlaps "
                        f"{solid.name} Z=[{solid.z0:.2f},{solid.z1:.2f}]"
                    )

    if collisions:
        failures.extend(collisions)

    return {
        "passed": len(failures) == 0,
        "total_pcb_elements_audited": len(elements),
        "max_mounting_hole_error_mm": round(max_hole_error_mm, 5),
        "max_switch_center_error_mm": round(max_switch_error_mm, 5),
        "j1_usbc_world_x_mm": round(j1_world_x_mm, 4),
        "j2_pogo_target_face_y_mm": round(j2_target_face_y_mm, 4),
        "underglow_leds_inside_diffuser_window": underglow_leds_ok,
        "c5_to_diffuser_clearance_mm": round(c5_clearance_mm, 4),
        "collisions": collisions,
        "failures": failures,
    }


# ---------------------------------------------------------------------------
# Manufacturing Notes, Verification Report & Manifest Generation
# ---------------------------------------------------------------------------


def _round_envelope(values: tuple[float, float, float]) -> list[float]:
    """Round an XYZ bounding envelope tuple to 3 decimal places for clean JSON output."""
    return [round(value, 3) for value in values]


def part_catalog(spec: PadMcadSpec) -> list[dict[str, Any]]:
    """Return canonical 5-part PCBWay CNC/sheet-metal manifest for OwO Pad."""
    return [
        {
            "part_number": "OWO-PAD-SHL-001",
            "name": "OwO_Pad_Shell_6061T6",
            "pcbway_dir": "pcbway/02-cnc-aluminum-shell",
            "material": "6061-T6 Aluminum",
            "finish": f"#120-#150 Glass Bead Blast + Type II Matte Black Anodize (SAME tank batch as {TERMINAL_SHELL_PART_NUMBER})",
            "tolerance_grade": "ISO 2768-m",
            "process": "3-Axis CNC (3 setups: -Z cavity/magnets, +Z top/key well, +Y dock/USB-C)",
            "envelope_mm": _round_envelope(
                (
                    spec.body_width_mm,
                    spec.body_depth_mm + spec.tongue_protrusion_y_mm,
                    spec.body_height_mm - spec.z_diffuser_top_mm,
                )
            ),
            "step_relpath": "pcbway/02-cnc-aluminum-shell/OWO-PAD-SHL-001.step",
            "pdf_relpath": "pcbway/02-cnc-aluminum-shell/OWO-PAD-SHL-001.pdf",
            "stl_relpath": "pcbway/05-mjf-prototype/OWO-PAD-SHL-001-MJF.stl",
        },
        {
            "part_number": "OWO-PAD-BAS-001",
            "name": "OwO_Pad_Weighted_Base_C36000",
            "pcbway_dir": "pcbway/03-cnc-weighted-base",
            "material": "C36000 Free-Machining Brass",
            "finish": "#120 Glass Bead Blast + Matte Clear Anti-Tarnish Lacquer",
            "tolerance_grade": "ISO 2768-m",
            "process": "3-Axis CNC (2 setups: -Z foot recess/CSK, +Z pocket/rabbet/standoffs)",
            "envelope_mm": _round_envelope(
                (
                    spec.body_width_mm,
                    spec.body_depth_mm,
                    spec.pcb_z_bottom_mm - spec.z_brass_bottom_mm,
                )
            ),
            "step_relpath": "pcbway/03-cnc-weighted-base/OWO-PAD-BAS-001.step",
            "pdf_relpath": "pcbway/03-cnc-weighted-base/OWO-PAD-BAS-001.pdf",
            "stl_relpath": "pcbway/03-cnc-weighted-base/OWO-PAD-BAS-001.stl",
        },
        {
            "part_number": "OWO-PAD-DIF-001",
            "name": "OwO_Pad_Diffuser_Rim_SmokyPC",
            "pcbway_dir": "pcbway/04-diffuser-rim",
            "material": "Smoky-Grey Translucent Polycarbonate (~35-45% T)",
            "finish": "Fine CNC + #220 Matte Bead Frost (DO NOT gloss vapor-polish!)",
            "tolerance_grade": "ISO 2768-c",
            "process": "3-Axis CNC (2 setups; includes 2x integral rear magnet-stop risers)",
            "envelope_mm": _round_envelope(
                (
                    spec.diffuser_outer_width_mm,
                    spec.diffuser_outer_depth_mm,
                    spec.diffuser_magnet_stop_z_max_mm - (spec.z_diffuser_bottom_mm - spec.diffuser_lip_height_mm),
                )
            ),
            "step_relpath": "pcbway/04-diffuser-rim/OWO-PAD-DIF-001.step",
            "pdf_relpath": "pcbway/04-diffuser-rim/OWO-PAD-DIF-001.pdf",
            "stl_relpath": "pcbway/04-diffuser-rim/OWO-PAD-DIF-001.stl",
        },
        {
            "part_number": "OWO-MAG-001",
            "name": "OwO_Pad_Magnet_Keeper_1018Steel",
            "pcbway_dir": "pcbway/05-steel-keeper",
            "material": "1.00 mm AISI 1018 Cold-Rolled Steel (Alt: 430 Ferritic SS; NEVER 304/316!)",
            "finish": "5-10 um Electroless Nickel Plating",
            "tolerance_grade": "ISO 2768-m",
            "process": f"Fiber Laser Cut (OWO-MAG-001-flat.dxf, K={spec.keeper_k_factor:.2f}) + 1x 90-deg R{spec.keeper_inner_bend_radius_mm:.1f} Brake Bend ({spec.keeper_flange_depth_y_mm:.1f} mm flange)",
            "envelope_mm": _round_envelope(
                (
                    spec.keeper_width_mm,
                    spec.keeper_flange_depth_y_mm,
                    spec.keeper_z_max_mm - spec.keeper_z_min_mm,
                )
            ),
            "step_relpath": "pcbway/05-steel-keeper/OWO-MAG-001.step",
            "pdf_relpath": "pcbway/05-steel-keeper/OWO-MAG-001.pdf",
            "stl_relpath": "pcbway/05-steel-keeper/OWO-MAG-001.stl",
            "dxf_relpath": "pcbway/05-steel-keeper/OWO-MAG-001-flat.dxf",
            "drawing_notes_relpath": "pcbway/05-steel-keeper/DRAWING-NOTES.txt",
        },
        {
            "part_number": "OWO-PAD-COUPON-001",
            "name": "OwO_Pad_Dock_Test_Coupon",
            "pcbway_dir": "pcbway/06-dock-test-coupon",
            "material": "HP MJF PA12 Nylon (or 6061-T6 sample)",
            "finish": "Dyed Black (bench test coupon mating OWO-V3-COUPON-001 in #22)",
            "tolerance_grade": "ISO 2768-c",
            "process": "MJF 3D Print / 3-Axis CNC",
            "envelope_mm": _round_envelope(
                (spec.coupon_width_mm, spec.coupon_depth_mm + spec.tongue_protrusion_y_mm, spec.coupon_height_mm)
            ),
            "step_relpath": "pcbway/06-dock-test-coupon/OWO-PAD-COUPON-001.step",
            "pdf_relpath": "pcbway/06-dock-test-coupon/OWO-PAD-COUPON-001.pdf",
            "stl_relpath": "pcbway/06-dock-test-coupon/OWO-PAD-COUPON-001.stl",
        },
    ]


def _status_badge(passed: bool) -> str:
    """Return markdown bold PASS/FAIL status tag computed dynamically from a boolean check."""
    return "**PASS**" if passed else "**FAIL**"


def generate_manufacturing_pack(
    out_dir: pathlib.Path = MCAD_DIR,
    spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC,
    brd_path: pathlib.Path = DEFAULT_PAD_BRD_PATH,
    plate_brd_path: pathlib.Path = DEFAULT_PLATE_BRD_PATH,
) -> dict[str, pathlib.Path]:
    """Write FAB-NOTES-CNC.txt, mcad-verification-report.md, and mcad-manifest.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    stackups = compute_tolerance_stackups(spec)
    dfm = audit_cnc_dfm(spec)
    ecad_audit = audit_ecad_clearances(spec, brd_path=brd_path, plate_brd_path=plate_brd_path)
    parts = part_catalog(spec)

    signoff_path = out_dir / "mcad-signoff.json"
    signoff: dict[str, Any] | None = None
    if signoff_path.is_file():
        try:
            signoff = json.loads(signoff_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Failed to read MCAD sign-off JSON {signoff_path}: {exc}") from exc

    hold_banner = (
        "GATE 1 #22 HOLD: Do NOT release CNC aluminum tooling until #22 confirms "
        "Cherry MX2A-G1NB + Kailh CPG151101S11 + XDA stack height, 399-10-105 Z_pogo, "
        "and Ø8×3 mm magnet pull calipers."
    )
    keeper_height_mm = round(spec.keeper_z_max_mm - spec.keeper_z_min_mm, 2)
    bolt_x_abs = abs(spec.keeper_bolt_xy_mm[0][0])
    bolt_y_val = spec.keeper_bolt_xy_mm[0][1]

    fab_lines = [
        "OwO Pad 2x1 Rev A — PCBWay CNC & Sheet-Metal Fabrication Notes (#11)",
        "====================================================================",
        "",
        "********************************************************************",
        f"*** {hold_banner}",
        "********************************************************************",
        "",
        f"Baseline Spec        : ADR-0011 + ADR-0012 + ADR-0014 + PR #39 ({spec.body_width_mm:.1f} x {spec.body_depth_mm:.1f} x {spec.body_height_mm:.1f} mm)",
        "CAD Generator        : Pure-Python build123d (OpenCASCADE OCP) — 100% FOSS deterministic B-Rep & 2D PDF",
        f"ECAD Synchronization : 1:1 locked to merged #29 OwO-Pad-2x1.brd (Z={spec.pcb_z_bottom_mm:.2f}-{spec.pcb_z_top_mm:.2f} mm)",
        f"                       and OwO-Pad-Switch-Plate-1p5mm.brd ({spec.switch_plate_width_mm:.1f} x {spec.switch_plate_depth_mm:.1f} x 1.5 mm, Z={spec.switch_plate_z_bottom_mm:.2f}-{spec.switch_plate_z_top_mm:.2f} mm)",
        "General Tolerances   : ISO 2768-m (Metals) | ISO 2768-c (Polycarbonate) | Units: mm",
        "",
        "1. OWO-PAD-SHL-001 — Upper Shell (6061-T6 Aluminum, 3-Axis CNC)",
        "   - Finish          : #120-#150 Glass Bead Blast + Type II Matte Black Anodize.",
        f"                       MANDATORY: Anodize in the EXACT SAME tank batch as OwO Terminal V3 ({TERMINAL_SHELL_PART_NUMBER}).",
        "   - Cosmetic / Rack : All exterior faces CLASS-A COSMETIC. Rack EXCLUSIVELY inside blind internal M2.0 bosses.",
        f"   - Tapped Threads  : 4x M2.0x0.4-6H (H1..H4 at +/-33.00, -33.20 / -13.00 mm, bosses Z={spec.shell_m2_boss_z_min_mm:.2f}..{spec.shell_cavity_ceiling_z_mm:.2f} mm, tap drill Ø{spec.shell_m2_tap_drill_mm:.2f} mm to Z={spec.shell_m2_thread_top_z_mm:.2f} mm -> {dfm['metrics']['h1_h4_thread_engagement_mm']:.2f} mm engagement, {dfm['metrics']['h1_h4_blind_tip_clearance_mm']:.2f} mm tip clearance);",
        f"                       2x M2.0x0.4-6H vertical -Z keeper bosses (Ø{spec.keeper_boss_od_mm:.2f} OD) at (+/-{bolt_x_abs:.2f}, {bolt_y_val:.2f} mm).",
        "                       Mask/plug tapped holes prior to anodize OR chase post-anodize to pass 6H Go/No-Go gauge.",
        f"   - ESD Ground Mask : MASK/KEEP BARE CONDUCTIVE ALUMINUM (NO Type II anodize) on H3 boss bottom seating face (X=-33.00, Y=-13.00 mm, Z={spec.shell_m2_boss_z_min_mm:.2f} mm) and H3 M2.0x0.4-6H thread (or post-anodize spot-face & chase bare) for single-point chassis ESD GND bond.",
        f"   - Critical Dims   : Bottom Datum A (Z={spec.z_diffuser_top_mm:.2f} mm) flatness 0.03 mm.",
        f"                       Rear alignment tongue {spec.tongue_width_mm:.2f} +0.00/-0.05 x {spec.tongue_height_mm:.2f} +0.00/-0.05 x {spec.tongue_protrusion_y_mm:.2f} +0.00/-0.05 mm,",
        f"                       outer corners R{spec.tongue_corner_radius_mm:.2f} mm (clears #8 R{spec.terminal_recess_corner_radius_mm:.2f} mm recess by +{dfm['metrics']['tongue_corner_radial_clearance_mm']:.3f} mm),",
        f"                       central U-notch X in [-{spec.tongue_notch_half_x_mm:.2f}, +{spec.tongue_notch_half_x_mm:.2f}], Z in [{spec.pogo_cutout_z_min_mm:.2f}, {spec.tongue_notch_z_max_mm:.2f}].",
        f"                       Rear 5-pin pogo cutout {spec.pogo_cutout_width_mm:.2f} x {spec.pogo_cutout_z_max_mm - spec.pogo_cutout_z_min_mm:.2f} mm (Z in [{spec.pogo_cutout_z_min_mm:.2f}, {spec.pogo_cutout_z_max_mm:.2f}], Z_pogo={spec.pogo_contact_center_z_mm:.2f} mm, R{spec.pogo_cutout_corner_radius_mm:.2f}).",
        f"                       Stepped -Z blind magnet U-channels at X=+/-{spec.magnet_center_x_mm:.2f}, Z={spec.z_diffuser_top_mm:.2f}..{spec.magnet_channel_ceiling_z_mm:.2f} mm (lower Z<{spec.magnet_upper_pocket_z_min_mm:.2f} capped at Y<=-{spec.magnet_lower_wall_thickness_mm:.2f} mm for intact Y=0.00 Class-A wall):",
        f"                       width {spec.magnet_channel_width_mm:.2f} +0.05/-0.00 mm, depth {spec.magnet_channel_depth_y_mm:.2f} +/-0.05 mm behind {spec.magnet_skin_thickness_mm:.2f} +/-0.05 mm solid Al tongue skin,",
        f"                       Ø{2.0 * spec.magnet_channel_corner_radius_mm:.2f} mm 3-axis CNC cutter (R{spec.magnet_channel_corner_radius_mm:.2f} mm corners, L/D={dfm['metrics']['magnet_channel_endmill_ld']:.2f}xD <= 6.0) + swept front X-dogbone (R{spec.magnet_channel_dogbone_radius_mm:.2f} mm, +/-{spec.magnet_channel_dogbone_half_flat_x_mm:.2f} mm flat span tangent to Y=+{spec.magnet_front_y_mm:.2f} mm above Z={spec.magnet_upper_pocket_z_min_mm:.2f} mm; 0.0000 mm^3 flush N52 seating, 0.50 mm skin intact). ZERO Ø4x2 Hall pocket.",
        f"                       Full-height vertical PCB X-datum ribs at X=+/-{spec.shell_pcb_datum_pad_half_x_mm:.2f} mm (Z={spec.shell_pcb_datum_pad_z_min_mm:.2f}..{spec.shell_pcb_datum_pad_z_max_mm:.2f} mm, zero undercut).",
        f"                       Key well {spec.key_well_width_mm:.2f} +/-0.05 x {spec.key_well_depth_mm:.2f} +/-0.05 mm (R{spec.key_well_corner_radius_mm:.2f} corners) centered at Y={spec.key_row_y_mm:.2f} mm.",
        f"                       Shifted rear USB-C at X={spec.rear_usbc_center_x_mm:.2f} +/-0.05 mm, Z={spec.rear_usbc_center_z_mm:.2f} +/-0.05 mm (bottom-open {spec.rear_usbc_overmold_width_mm:.2f} x Z_top={spec.rear_usbc_overmold_top_z_mm:.2f} R{spec.rear_usbc_overmold_top_radius_mm:.2f} x {spec.rear_usbc_overmold_depth_y_mm:.2f} mm",
        f"                       arch recess clears USB-IF max & 13.0x7.5 mm braided plugs with +{dfm['metrics']['usbc_overmold_axial_margin_mm']:.2f} mm axial margin; preserves +{dfm['metrics']['usbc_to_magnet_inner_web_mm']:.2f} mm inner web & +{dfm['metrics']['usbc_to_magnet_outer_web_mm']:.2f} mm solid outer arch wall).",
        "",
        "2. OWO-PAD-BAS-001 — Weighted Base (C36000 Free-Machining Brass, 3-Axis CNC)",
        "   - Finish          : #120 Glass Bead Blast + Matte Clear Anti-Tarnish Lacquer.",
        f"   - ESD Ground Mask : MASK/KEEP BARE CONDUCTIVE BRASS (NO clear anti-tarnish lacquer) on H3 standoff top seating face (X=-33.00, Y=-13.00 mm, Z={spec.pcb_z_bottom_mm:.2f} mm) and Ø{spec.brass_screw_through_diam_mm:.2f} thru/CSK bore so H3 M2.0 fastener forms a conductive single-point chassis ESD GND bond.",
        f"   - Critical Dims   : Exterior skirt height {spec.z_brass_top_mm - spec.z_brass_bottom_mm:.2f} +/-0.03 mm (Z={spec.z_brass_bottom_mm:.2f}..{spec.z_brass_top_mm:.2f} mm), parallelism 0.025 mm | A.",
        f"                       Underside silicone foot pocket {spec.brass_foot_pocket_width_mm:.2f} x {spec.brass_foot_pocket_depth_mm:.2f} x {spec.brass_foot_pocket_floor_z_mm - spec.z_brass_bottom_mm:.2f} +/-0.03 mm",
        f"                       (exterior bottom chamfer {spec.bottom_brass_chamfer_mm:.2f} mm ONLY; keep foot pocket rim sharp!).",
        f"                       Interior floor Z={spec.brass_pocket_floor_z_mm:.2f} +/-0.05 mm (+{dfm['metrics']['pogo_tail_to_brass_floor_clearance_mm']:.2f} mm below Mill-Max 399 tails, +{dfm['metrics']['kailh_to_brass_floor_clearance_mm']:.2f} mm below Kailh).",
        f"                       4x integral PCB standoffs at H1..H4 to Z={spec.pcb_z_bottom_mm:.2f} +/-0.03 mm (Ø{spec.brass_standoff_od_mm:.2f} OD, webbed into X=+/-{0.5 * spec.diffuser_inner_width_mm:.2f} pocket wall Z={spec.brass_pocket_floor_z_mm:.2f}..{spec.z_brass_top_mm - spec.diffuser_rabbet_height_mm:.2f} mm, Ø{spec.brass_screw_through_diam_mm:.2f} thru, Ø{spec.brass_csk_top_diam_mm:.2f} x 90° CSK, +{dfm['metrics']['brass_csk_to_foot_pocket_x_mm']:.2f} mm X / +{dfm['metrics']['brass_csk_to_foot_pocket_y_mm']:.2f} mm Y clearance to foot pocket wall).",
        f"   - Fastener Stack  : 4x M2.0 x {spec.h1_h4_screw_length_mm:.0f} mm ISO 14581 flat-head CSK Torx T6 screws + 4x compliant 0.51 mm (0.020\") Rogers PORON 4701-30 preload pads between PCB (Z={spec.pcb_z_top_mm:.2f}) & extended shell bosses (Z={spec.shell_m2_boss_z_min_mm:.2f} mm); floating 1.5 mm FR-4 switch plate registered by 3x MX switches + COTS Rogers PORON 4701-30 plate/case foam (zero rigid spacers, zero FR-4/Diffuser Rim Z-overconstraint).",
        "",
        "3. OWO-PAD-DIF-001 — Coplanar Diffuser Rim (Smoky-Grey Translucent Polycarbonate, 3-Axis CNC)",
        f"   - Metal Z-Stops   : 4x M2.0 clamp preload is carried metal-to-metal by 4x integral brass Z-stop pads (X=+/-{spec.brass_z_stop_x_min_mm:.2f}..+/-{spec.brass_z_stop_x_max_mm:.2f}, Z={spec.z_brass_top_mm:.2f}..{spec.z_diffuser_top_mm + spec.diffuser_rabbet_height_mm:.2f} mm) on OWO-PAD-BAS-001 contacting OWO-PAD-SHL-001 rabbet ceiling; PC diffuser floats with +{spec.diffuser_axial_float_clearance_mm:.2f} mm nominal axial clearance (ZERO clamping through bare PC).",
        "   - ESC / Coolant   : BAN anaerobic threadlockers (Loctite, cyanoacrylates) and oil/ester-based CNC coolants; machine with PC-compatible water-soluble coolant or air-mist only.",
        "   - Stress Anneal   : MANDATORY 120 C x 2 hr post-machining stress-relief anneal (slow oven cool <=20 C/hr) before bead frost.",
        f"   - Finish & Mask   : MASK top (Z={spec.diffuser_body_top_z_mm:.2f} mm) and bottom (Z={spec.z_diffuser_bottom_mm:.2f} mm) Z-mating faces before #220 Matte Bead Frost on exterior vertical walls only. DO NOT gloss vapor-polish!",
        f"   - Critical Dims   : Machined body height {spec.diffuser_body_height_mm:.2f} +/-{PLINTH_DIFFUSER_PC_TOL_MM:.2f} mm (ISO 2768-c, Z={spec.z_diffuser_bottom_mm:.2f}..{spec.diffuser_body_top_z_mm:.2f} mm inside Z={spec.z_diffuser_bottom_mm:.2f}..{spec.z_diffuser_top_mm:.2f} mm coplanar aperture; realistic COTS step +/-{stackups['plinth_z4p5_relative_rss_mm']:.3f} mm @ Z=4.50 / +/-{stackups['plinth_z6p7_relative_rss_mm']:.3f} mm @ Z=6.70 RSS from +/-{PLINTH_SILICONE_SHEET_TOL_MM:.3f} silicone, +/-{PLINTH_SILICONE_PSA_TOL_MM:.3f} PSA, +/-{PLINTH_FOOT_POCKET_TOL_MM:.3f} pocket, +/-{PLINTH_BRASS_SKIRT_TOL_MM:.3f} brass skirt, +/-{PLINTH_DIFFUSER_PC_TOL_MM:.3f} CNC PC).",
        f"                       Outer perimeter {spec.diffuser_outer_width_mm:.2f} x {spec.diffuser_outer_depth_mm:.2f} mm ({spec.diffuser_inset_mm:.2f} mm inset); locating lips {spec.diffuser_lip_width_mm:.2f} x {spec.diffuser_lip_depth_mm:.2f} mm",
        f"                       ({dfm['metrics']['diffuser_radial_thermal_slip_x_mm']:.2f} mm/side X & {dfm['metrics']['diffuser_radial_thermal_slip_y_mm']:.2f} mm/side Y radial thermal slip); inner window {spec.diffuser_inner_width_mm:.2f} x {spec.diffuser_inner_depth_mm:.2f} mm w/ 4x inner brass Z-stop relief notches (>=1.05 mm outer PC wall).",
        f"                       2x integral vertical magnet-stop risers at X=+/-{spec.magnet_center_x_mm:.2f} ({spec.diffuser_magnet_stop_width_mm:.2f} mm W, Y=[{spec.diffuser_magnet_stop_y_min_mm:.2f},{spec.diffuser_magnet_stop_y_max_mm:.2f}], Z={spec.diffuser_body_top_z_mm:.2f}..{spec.diffuser_magnet_stop_z_max_mm:.2f} mm)",
        "                       seal the -Z magnet entry slots and provide true 6-DOF lower mechanical capture.",
        "",
        "4. OWO-MAG-001 — Bolted Magnet Flux Keeper (1.00 mm AISI 1018 Steel, Laser + 1 Bend)",
        "   - Material Rule   : AISI 1018 Cold-Rolled Steel + 5-10 um Electroless Nickel (Alt: 430 Ferritic SS).",
        "                       NEVER substitute 304 or 316 Austenitic Stainless Steel (non-magnetic, 0% flux boost!).",
        f"   - Flat Pattern    : pcbway/05-steel-keeper/OWO-MAG-001-flat.dxf (K={spec.keeper_k_factor:.2f}) + DRAWING-NOTES.txt (local OML datums).",
        f"   - Geometry        : {spec.keeper_width_mm:.2f} x {keeper_height_mm:.2f} mm vertical OML plate, true R{spec.keeper_inner_bend_radius_mm:.2f} inner bend,",
        f"                       {spec.keeper_flange_depth_y_mm:.2f} mm horizontal OML L-flange, widened {spec.keeper_pogo_notch_width_mm:.2f} mm central pogo U-notch,",
        f"                       2x Ø{spec.keeper_bolt_hole_diam_mm:.2f} mm holes at X=+/-{bolt_x_abs:.2f} mm, {spec.keeper_y_max_mm - bolt_y_val:.2f} mm from OML bend face for 2x M2.0 x 4 mm low-profile Torx screws",
        f"                       (head <= {spec.keeper_screw_head_height_mm:.2f} mm, clears RP2040 Z=9.80 mm by +{(spec.keeper_z_min_mm - spec.keeper_screw_head_height_mm - 9.80):.2f} mm). Bond Ø8x3 N52 (S-Left / N-Right) w/ 3M DP420 Black.",
        "",
        f"5. OWO-PAD-COUPON-001 — Gate 1 #22 Bench Dock Test Coupon ({spec.coupon_width_mm:.1f} x {spec.coupon_depth_mm:.1f} x {spec.coupon_height_mm:.1f} mm, Z={spec.coupon_z_min_mm:.2f}..{spec.coupon_z_max_mm:.2f} mm)",
        "   - Purpose         : Order 1x MJF PA12 (or CNC sample, ~$10) sharing Datum A Z_min=6.70 mm with OWO-V3-COUPON-001",
        f"                       to verify magnetic pull (~{stackups['magnet_net_pull_nominal_kgf']:.2f} kgf target via Ø{spec.coupon_pull_hole_diam_mm:.1f} mm pull-gauge hole), Mill-Max 399/829",
        f"                       {stackups['pogo_axial_nominal_compression_mm']:.2f} mm mid-stroke compression, and R{spec.tongue_corner_radius_mm:.2f} tongue fit BEFORE releasing production tooling.",
        "",
        "6. COTS Sheet Knife/Laser-Cut Templates — pcbway/07-cots-cut-templates/ (#176)",
        "   - Silicone Foot   : OWO-PAD-FOOT-001-silicone-foot.dxf — COTS 1/16\" (1.59 mm) 50A matte-black silicone w/ factory silicone PSA.",
        "                       MANDATORY SAME-SHEET-LOT CUTTING with OWO-V3-FOOT-001-silicone-foot.dxf for paired kits (eliminates lot-to-lot step).",
        "                       71.20 x 32.00 mm R1.60 (0.20 mm/side perimeter relief), 48.0 x 14.0 mm R3.0 anti-rock center relief,",
        "                       and 4x R2.50 mm open +/-X perimeter U-notches at H1-H4 for EVT Torx fastener service without peeling the foot.",
        "   - Poron Foams     : OWO-PAD-PORON-PRELOAD-001.dxf (0.51 mm Rogers PORON 4701-30 H1-H4 washers) +",
        "                       OWO-PAD-PORON-PLATE-001.dxf (1.00 mm Rogers PORON 4701-30 plate damping foam w/ 3x MX cutouts).",
    ]
    fab_notes_path = out_dir / "FAB-NOTES-CNC.txt"
    fab_notes_path.write_text("\n".join(fab_lines) + "\n", encoding="utf-8")

    # Export COTS knife/laser-cut DXF templates into pcbway/07-cots-cut-templates/ (#176).
    mcad_root = pathlib.Path(__file__).resolve().parent.parent
    if str(mcad_root) not in sys.path:
        sys.path.insert(0, str(mcad_root))
    import cots_cut_templates  # noqa: E402

    cots_dir = out_dir / "pcbway" / "07-cots-cut-templates"
    cots_dir.mkdir(parents=True, exist_ok=True)
    cots_cut_templates.export_pad_silicone_foot_dxf(cots_dir / "OWO-PAD-FOOT-001-silicone-foot.dxf")
    cots_cut_templates.export_pad_poron_preload_dxf(cots_dir / "OWO-PAD-PORON-PRELOAD-001.dxf")
    cots_cut_templates.export_pad_poron_plate_dxf(cots_dir / "OWO-PAD-PORON-PLATE-001.dxf")
    (cots_dir / "CUT-TEMPLATE-NOTES.txt").write_text(
        cots_cut_templates.render_pad_cut_template_notes(), encoding="utf-8"
    )

    signoff_section: list[str] = []
    if signoff is not None:
        signoff_section = [
            "",
            "## 5. Headless OpenCASCADE (`build123d`) B-Rep & 2D Drawing Sign-Off",
            "",
            f"- **CAD Engine (`ADR-0014`):** `{signoff['cad_engine']}`",
            f"- **B-Rep Interference Check (`.intersect()`):** `{signoff['interference_count']}` interferences across all 4 assembled OwO Pad solids + magnet insertion sweep",
            f"- **Assembled STEP:** `{signoff['assembly_step_relpath']}`",
            "",
            "| Part Number | Component | Volume (`cm³`) | Est. Mass (`g`) | STEP Export | 2D Drawing PDF |",
            "|---|---|---:|---:|---|---|",
        ]
        for part_entry in signoff["parts"]:
            signoff_section.append(
                f"| `{part_entry['part_number']}` | `{part_entry['name']}` | `{part_entry['volume_cm3']:.3f}` | "
                f"`{part_entry['mass_g']:.1f}` | `{part_entry['step_relpath']}` | `{part_entry['pdf_relpath']}` |"
            )
    else:
        signoff_section = [
            "",
            "## 5. Headless OpenCASCADE (`build123d`) B-Rep Sign-Off",
            "",
            "- Status: **Pending B-Rep build** (`build_pad_mcad.py --build-cad`).",
        ]

    plinth_z4p5_ok = stackups["plinth_z4p5_relative_rss_mm"] <= MAX_PLINTH_RELATIVE_RSS_MM
    plinth_z6p7_ok = stackups["plinth_z6p7_relative_rss_mm"] <= MAX_PLINTH_RELATIVE_RSS_MM
    pogo_axial_ok = (
        stackups["pogo_axial_wc_min_mm"] >= POGO_SAFE_MIN_COMP_MM
        and stackups["pogo_axial_wc_max_mm"] <= POGO_SAFE_MAX_COMP_MM
    )
    pogo_radial_ok = (
        stackups["pogo_radial_rss_mm"] <= stackups["pogo_radial_allowable_mm"]
        and stackups["pogo_radial_z_rss_mm"] <= stackups["pogo_radial_allowable_mm"]
        and stackups["pogo_radial_x_wc_mm"] <= stackups["pogo_radial_allowable_mm"]
    )
    magnet_pull_ok = stackups["magnet_net_pull_wc_kgf"] >= 1.00
    keycap_ok = stackups["keycap_bottom_out_clearance_mm"] >= 1.50

    report_lines = [
        "# OwO Pad `2×1` Rev A — MCAD Verification Report (`#11`)",
        "",
        f"> **WARNING — {hold_banner}**",
        "",
        f"- **Locked Envelope (`ADR-0011`):** `{spec.body_width_mm:.2f} × {spec.body_depth_mm:.2f} × {spec.body_height_mm:.2f} mm` (`{spec.keycap_top_z_mm:.2f} mm` nominal to XDA PBT keycap tops, inside `28.60–29.00 mm`)",
        f"- **Coplanar Plinth (`Z = {spec.z_desk_mm:.2f}–{spec.z_diffuser_top_mm:.2f} mm`):** `{spec.z_brass_bottom_mm:.2f} mm` silicone gap → `{spec.z_brass_top_mm - spec.z_brass_bottom_mm:.2f} mm` C36000 brass skirt → `{spec.z_diffuser_top_mm - spec.z_diffuser_bottom_mm:.2f} mm` smoky PC Diffuser Rim (`{spec.diffuser_outer_width_mm:.2f} × {spec.diffuser_outer_depth_mm:.2f} mm`, `0.00 mm` nominal step vs `#8`)",
        f"- **ECAD Lock (`#29`):** Cross-checked against `hardware/ecad/owo-pad/OwO-Pad-2x1.brd` (`{ecad_audit['total_pcb_elements_audited']}` elements) & `OwO-Pad-Switch-Plate-1p5mm.brd` (`{ecad_audit['max_mounting_hole_error_mm']:.3f} mm` mounting-hole & `{ecad_audit['max_switch_center_error_mm']:.3f} mm` switch-center error)",
        "",
        "## 1. Key Engineering Reconciliations Against Merged `#29` PCB & `#8` Terminal V3",
        "",
        f"1. **Rear USB-C Z-Datum (`Z = {spec.rear_usbc_center_z_mm:.2f} mm` vs legacy `10.00 mm`):** On the co-leveled `Z = {spec.pcb_z_bottom_mm:.2f}–{spec.pcb_z_top_mm:.2f} mm` PCB (`ADR-0011`), `GCT USB4105-GF-A` (`gct-usb4105-gf-a.pdf` p. 1, `1.85 Min` exposed metal tongue) spans `Z = {spec.pcb_z_top_mm:.2f}–{spec.pcb_z_top_mm + GCT_USB4105_BODY_HEIGHT_MM:.2f} mm` with centerline `1.73 mm` above PCB top → **`Z = {spec.rear_usbc_center_z_mm:.2f} mm`**. Both the `{spec.rear_usbc_inner_width_mm:.2f} × {spec.rear_usbc_inner_height_mm:.2f} mm` inner slot and `{spec.rear_usbc_overmold_width_mm:.2f} mm × Z={spec.z_diffuser_top_mm:.2f}..{spec.rear_usbc_overmold_top_z_mm:.2f} mm` (`R{spec.rear_usbc_overmold_top_radius_mm:.2f}`, `{spec.rear_usbc_overmold_depth_y_mm:.2f} mm` deep) bottom-open arch cut cleanly from `Y = +{spec.usbc_cut_start_y_mm:.2f} mm` (clearing both USB-IF R2.3 max and `13.0 × 7.5 mm` chunky braided plugs with `+{dfm['metrics']['usbc_overmold_axial_margin_mm']:.2f} mm` axial margin while preserving **`+{dfm['metrics']['usbc_to_magnet_inner_web_mm']:.2f} mm`** inner web across the `{dfm['metrics']['usbc_inner_wall_thickness_mm']:.2f} mm` solid inner wall).",
        f"2. **Stepped Captive Magnet U-Channels + Integral Diffuser Magnet-Stop Risers:** Both `Ø{spec.magnet_diameter_mm:.1f} × {spec.magnet_thickness_mm:.1f} mm` N52 channels cap the lower `-Z` entry (`Z < {spec.magnet_upper_pocket_z_min_mm:.2f} mm`) at `Y <= -{spec.magnet_lower_wall_thickness_mm:.2f} mm` (preserving a 100% solid `Y = 0.00 mm` rear Class-A wall below the tongue) and step forward to `Y = +{spec.magnet_front_y_mm:.2f} mm` behind the `{spec.magnet_skin_thickness_mm:.2f} mm` solid tongue skin above `Z = {spec.magnet_upper_pocket_z_min_mm:.2f} mm` (2-stage L-path magnet insertion). Two integral vertical risers on `OWO-PAD-DIF-001` (`{spec.diffuser_magnet_stop_width_mm:.2f} mm` wide, `Y ∈ [{spec.diffuser_magnet_stop_y_min_mm:.2f}, {spec.diffuser_magnet_stop_y_max_mm:.2f}]`, `Z = {spec.z_diffuser_top_mm:.2f}..{spec.diffuser_magnet_stop_z_max_mm:.2f} mm`) seal the lower entry slot and provide true 6-DOF `-Z` capture while clearing the `#29` PCB rear edge (`Y = -2.00 mm`) by `+0.20 mm`.",
        f"3. **`1018` Steel L-Flange Keeper w/ True `R{spec.keeper_inner_bend_radius_mm:.1f}` Bend (`{spec.keeper_width_mm:.2f} × {keeper_height_mm:.2f} mm`, `Z = {spec.keeper_z_min_mm:.2f}–{spec.keeper_z_max_mm:.2f} mm`):** Bolted from `-Z` into `2× Ø{spec.keeper_boss_od_mm:.2f} mm` CNC bosses at `(±{bolt_x_abs:.2f}, {bolt_y_val:.2f} mm)` (`+{dfm['metrics']['keeper_boss_to_bend_clearance_mm']:.2f} mm` clear of the `R{spec.keeper_inner_bend_radius_mm:.1f}` inner bend, `+{dfm['metrics']['keeper_boss_to_magnet_channel_mm']:.2f} mm` behind the magnet insertion lane). Using `2× M2.0 × 4 mm` low-profile screws (`≤ {spec.keeper_screw_head_height_mm:.2f} mm` head) clears `RP2040` (`Z = 9.80 mm`) by `+{(spec.keeper_z_min_mm - spec.keeper_screw_head_height_mm - 9.80):.2f} mm`, `U5/U6/U7` (`10.35 mm`) by `+{(spec.keeper_z_min_mm - 10.35):.2f} mm`, and `J1` by `+0.53 mm` → **0 collisions across all 88 `#29` parts**.",
        f"4. **Alignment Tongue `R{spec.tongue_corner_radius_mm:.2f} mm` Corners & `#8` Bench Coupon Parity:** Filleting the `{spec.tongue_width_mm:.2f} × {spec.tongue_height_mm:.2f} × {spec.tongue_protrusion_y_mm:.2f} mm` male tongue to `R{spec.tongue_corner_radius_mm:.2f} mm` guarantees `+{dfm['metrics']['tongue_corner_radial_clearance_mm']:.3f} mm` radial clearance inside `#8`'s `R{spec.terminal_recess_corner_radius_mm:.2f} mm` recess, and `OWO-PAD-COUPON-001` shares `Z = {spec.coupon_z_min_mm:.2f}–{spec.coupon_z_max_mm:.2f} mm` directly with `OWO-V3-COUPON-001`.",
        "",
        "## 2. Tolerance Stackup Summary",
        "",
        "| Stackup Metric | Computed Value | Spec Limit | Status |",
        "|---|---:|---:|---|",
        f"| Coplanar Plinth Step @ `Z = 4.50 mm` (Rel RSS) | `±{stackups['plinth_z4p5_relative_rss_mm']:.3f} mm` | `≤ ±{MAX_PLINTH_RELATIVE_RSS_MM:.3f} mm` | {_status_badge(plinth_z4p5_ok)} |",
        f"| Coplanar Plinth Step @ `Z = 6.70 mm` (Rel RSS) | `±{stackups['plinth_z6p7_relative_rss_mm']:.3f} mm` | `≤ ±{MAX_PLINTH_RELATIVE_RSS_MM:.3f} mm` | {_status_badge(plinth_z6p7_ok)} |",
        f"| 5-Pin Pogo Axial Compression (Nom / WC Range) | `{stackups['pogo_axial_nominal_compression_mm']:.3f} mm` (`[{stackups['pogo_axial_wc_min_mm']:.2f}, {stackups['pogo_axial_wc_max_mm']:.2f}]`) | `[{POGO_SAFE_MIN_COMP_MM:.2f}, {POGO_SAFE_MAX_COMP_MM:.2f} mm]` | {_status_badge(pogo_axial_ok)} |",
        f"| 5-Pin Pogo Radial Misalignment (2D `3σ` RSS / `X` WC / `Z` 10-term WC, controlled `1.60 ± 0.10 mm` FR-4 + `OWO-JIG-POGO-EVT`) | `±{stackups['pogo_radial_rss_mm']:.3f}` / `±{stackups['pogo_radial_x_wc_mm']:.3f}` / `±{stackups['pogo_radial_z_wc_mm']:.3f} mm` | `≤ ±{stackups['pogo_radial_allowable_mm']:.3f} mm` RSS | {_status_badge(pogo_radial_ok)} |",
        f"| Captive N52 Net Pull After `{stackups['pogo_5pin_pushback_n']:.2f} N` Pogo (Nom / WC) | `{stackups['magnet_net_pull_nominal_kgf']:.2f} / {stackups['magnet_net_pull_wc_kgf']:.2f} kgf` | `≥ 1.00 kgf` WC | {_status_badge(magnet_pull_ok)} |",
        f"| Keycap Bottom-Out Clearance to FR-4 Plate | `+{stackups['keycap_bottom_out_clearance_mm']:.2f} mm` | `≥ +1.50 mm` | {_status_badge(keycap_ok)} |",
        "",
        "## 3. Merged `#29` ECAD 88-Component 3D Clearance Audit",
        "",
        f"- **Elements Audited:** `{ecad_audit['total_pcb_elements_audited']}` (`{len(ecad_audit['collisions'])}` 3D AABB collisions; status: {_status_badge(ecad_audit['passed'])})",
        f"- **Max Mounting Hole Error (`H1..H4` PCB + Switch Plate):** `{ecad_audit['max_mounting_hole_error_mm']:.4f} mm`",
        f"- **Max Switch Center Error (`SW1..SW3`):** `{ecad_audit['max_switch_center_error_mm']:.4f} mm`",
        f"- **`J1` USB-C World X / `J2` Pogo Target Face Y:** `{ecad_audit['j1_usbc_world_x_mm']:.2f} mm` / `{ecad_audit['j2_pogo_target_face_y_mm']:.3f} mm`",
        f"- **Underglow LEDs (`D4..D7`) Inside Diffuser Optical Window:** `{ecad_audit['underglow_leds_inside_diffuser_window']} / 4`",
        f"- **Closest Bottom Cap (`C5`) to Diffuser Inner Rear Wall:** `+{ecad_audit['c5_to_diffuser_clearance_mm']:.2f} mm`",
        "",
        "## 4. 3-Axis CNC DFM Metrics",
        "",
        f"- **Overall DFM Audit Status:** {_status_badge(dfm['passed'])}",
        f"- **USB-C to Left Magnet Inner Web:** `+{dfm['metrics']['usbc_to_magnet_inner_web_mm']:.2f} mm` (`≥ {MIN_USBC_TO_MAGNET_WEB_MM:.2f} mm` lock)",
        f"- **Diffuser Rim Thermal Expansion Radial Slip (`X` / `Y`):** `+{dfm['metrics']['diffuser_radial_thermal_slip_x_mm']:.2f} / +{dfm['metrics']['diffuser_radial_thermal_slip_y_mm']:.2f} mm/side` (`≥ {MIN_DIFFUSER_THERMAL_SLIP_MM:.2f} mm/side`)",
        f"- **Kailh Socket / `Mill-Max 399` Tail Clearance to Brass Floor (`Z = {spec.brass_pocket_floor_z_mm:.2f} mm`):** `+{dfm['metrics']['kailh_to_brass_floor_clearance_mm']:.2f} mm` / `+{dfm['metrics']['pogo_tail_to_brass_floor_clearance_mm']:.2f} mm`",
        f"- **Tongue `R{spec.tongue_corner_radius_mm:.2f}` Corner Radial Clearance vs `#8` Recess:** `+{dfm['metrics']['tongue_corner_radial_clearance_mm']:.3f} mm`",
        f"- **Keeper Boss to `R{spec.keeper_inner_bend_radius_mm:.1f}` Bend / Magnet Insertion Lane:** `+{dfm['metrics']['keeper_boss_to_bend_clearance_mm']:.2f} mm` / `+{dfm['metrics']['keeper_boss_to_magnet_channel_mm']:.2f} mm`",
        f"- **H1–H4 `M2.0 × {spec.h1_h4_screw_length_mm:.0f} mm` CSK Thread Engagement / Blind Tip Clearance / WC PCB Clearance:** `{dfm['metrics']['h1_h4_thread_engagement_mm']:.2f} mm` (`≥ {MIN_M2_THREAD_ENGAGEMENT_MM:.2f} mm`) / `{dfm['metrics']['h1_h4_blind_tip_clearance_mm']:.2f} mm` (`≥ {MIN_M2_BLIND_TIP_CLEARANCE_MM:.2f} mm`) / `+{dfm['metrics']['h1_h4_pcb_wc_clearance_mm']:.2f} mm` (zero FR-4/Diffuser Rim Z-overconstraint, zero rigid spacers)",
        *signoff_section,
    ]
    report_path = out_dir / "mcad-verification-report.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    manifest = {
        "issue": 11,
        "cad_stack": "ADR-0014 FOSS (build123d + OpenCASCADE OCP + cairosvg)",
        "gate1_hold": hold_banner,
        "spec": asdict(spec),
        "derived_datums": {
            "center_y_mm": round(spec.center_y_mm, 4),
            "diffuser_outer_width_mm": round(spec.diffuser_outer_width_mm, 4),
            "diffuser_outer_depth_mm": round(spec.diffuser_outer_depth_mm, 4),
            "keycap_top_z_mm": round(spec.keycap_top_z_mm, 4),
            "tongue_height_mm": round(spec.tongue_height_mm, 4),
            "pogo_target_face_y_mm": round(spec.pogo_target_face_y_mm, 4),
            "pogo_mated_pth_to_pth_mm": round(spec.pogo_mated_pth_to_pth_mm, 4),
            "magnet_front_y_mm": round(spec.magnet_front_y_mm, 4),
            "magnet_channel_y_min_mm": round(spec.magnet_channel_y_min_mm, 4),
            "keeper_y_min_mm": round(spec.keeper_y_min_mm, 4),
            "keeper_y_max_mm": round(spec.keeper_y_max_mm, 4),
            "keeper_inner_bend_end_y_mm": round(spec.keeper_inner_bend_end_y_mm, 4),
            "keeper_flange_y_min_mm": round(spec.keeper_flange_y_min_mm, 4),
            "coupon_z_max_mm": round(spec.coupon_z_max_mm, 4),
        },
        "tolerance_stackups": stackups,
        "cnc_dfm_audit": dfm,
        "ecad_clearance_audit": ecad_audit,
        "parts": parts,
    }
    manifest_path = out_dir / "mcad-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    mcad_root = pathlib.Path(__file__).resolve().parent.parent
    if str(mcad_root) not in sys.path:
        sys.path.insert(0, str(mcad_root))
    import keeper_flat_pattern  # noqa: E402

    diffuser_notes_path = out_dir / "pcbway" / "04-diffuser-rim" / "DRAWING-NOTES.txt"
    diffuser_notes_path.parent.mkdir(parents=True, exist_ok=True)
    diffuser_notes_path.write_text(
        f"*** {hold_banner} ***\n\n"
        f"PART NUMBER : OWO-PAD-DIF-001 (Rev A — Preliminary Datasheet-Locked)\n"
        f"PART NAME   : OwO Pad 2x1 Coplanar Smoky PC Diffuser Rim\n"
        f"MATERIAL    : Smoky-Grey Translucent Polycarbonate (~35-45% T, Makrolon / Lexan)\n"
        f"ESC CONTROL : BAN anaerobic threadlockers (Loctite, cyanoacrylates) and oil/ester-based CNC coolants; machine with PC-compatible water-soluble coolant or air-mist only.\n"
        f"ANNEAL      : MANDATORY 120 C x 2 hr post-machining stress-relief anneal (slow oven cool <=20 C/hr) before bead frost.\n"
        f"FINISH      : MASK top (Z={spec.diffuser_body_top_z_mm:.2f} mm) and bottom (Z={spec.z_diffuser_bottom_mm:.2f} mm) Z-mating faces before #220 Matte Bead Frost on exterior vertical walls only (DO NOT GLOSS VAPOR-POLISH!).\n"
        f"Z-STOPS     : 4x M2.0 fastener preload is carried metal-to-metal by 4x integral brass Z-stop pads on OWO-PAD-BAS-001 contacting OWO-PAD-SHL-001 rabbet ceiling (Z={spec.z_diffuser_top_mm + spec.diffuser_rabbet_height_mm:.2f} mm); PC diffuser floats with +{spec.diffuser_axial_float_clearance_mm:.2f} mm nominal axial clearance (ZERO clamping through bare PC).\n"
        f"CRITICAL    : Machined height {spec.diffuser_body_height_mm:.2f} +/-{PLINTH_DIFFUSER_PC_TOL_MM:.2f} mm (ISO 2768-c) inside Z={spec.z_diffuser_bottom_mm:.2f}..{spec.z_diffuser_top_mm:.2f} mm coplanar aperture (+/-{stackups['plinth_z6p7_relative_rss_mm']:.3f} mm realistic COTS RSS step vs OwO Terminal);\n"
        f"              Outer {spec.diffuser_outer_width_mm:.2f} x {spec.diffuser_outer_depth_mm:.2f} +/-0.08 mm ({spec.diffuser_inset_mm:.2f} mm inset); Inner {spec.diffuser_inner_width_mm:.2f} x {spec.diffuser_inner_depth_mm:.2f} +/-0.08 mm;\n"
        f"              Locating lips {spec.diffuser_lip_width_mm:.2f} x {spec.diffuser_lip_depth_mm:.2f} x {spec.diffuser_lip_height_mm:.2f} mm ({dfm['metrics']['diffuser_radial_thermal_slip_x_mm']:.2f} mm/side CTE slip) w/ 4x inner brass Z-stop relief notches (>=1.05 mm outer PC wall);\n"
        f"              2x integral vertical magnet-stop risers at X=+/-{spec.magnet_center_x_mm:.2f} ({spec.diffuser_magnet_stop_width_mm:.2f} mm W, Y=[{spec.diffuser_magnet_stop_y_min_mm:.2f}, {spec.diffuser_magnet_stop_y_max_mm:.2f}], Z={spec.diffuser_body_top_z_mm:.2f}..{spec.diffuser_magnet_stop_z_max_mm:.2f} mm).\n",
        encoding="utf-8",
    )

    keeper_notes_path = out_dir / "pcbway" / "05-steel-keeper" / "DRAWING-NOTES.txt"
    keeper_notes_path.parent.mkdir(parents=True, exist_ok=True)
    keeper_notes_path.write_text(
        keeper_flat_pattern.render_keeper_drawing_notes(
            hold_banner=keeper_flat_pattern.KEEPER_GATE1_HOLD_BANNER,
            width_mm=spec.keeper_width_mm,
            height_mm=round(spec.keeper_z_max_mm - spec.keeper_z_min_mm, 4),
            flange_depth_mm=spec.keeper_flange_depth_y_mm,
            thickness_mm=spec.keeper_thickness_mm,
            inner_bend_radius_mm=spec.keeper_inner_bend_radius_mm,
            notch_width_mm=spec.keeper_pogo_notch_width_mm,
            notch_height_mm=round(spec.keeper_pogo_notch_z_max_mm - spec.keeper_z_min_mm, 4),
            notch_corner_radius_mm=spec.keeper_pogo_notch_corner_radius_mm,
            hole_x_offset_mm=bolt_x_abs,
            hole_oml_offset_mm=round(spec.keeper_y_max_mm - bolt_y_val, 4),
            hole_diameter_mm=spec.keeper_bolt_hole_diam_mm,
            k_factor=spec.keeper_k_factor,
        ),
        encoding="utf-8",
    )

    mjf_spec = make_mjf_pad_spec(spec)
    mjf_notes_path = out_dir / "pcbway" / "05-mjf-prototype" / "PRINT-NOTES.txt"
    mjf_notes_path.parent.mkdir(parents=True, exist_ok=True)
    mjf_notes_path.write_text(
        f"{keeper_flat_pattern.KEEPER_GATE1_HOLD_BANNER}\n\n"
        f"PART NUMBER : OWO-PAD-SHL-001-MJF (2x1 Smooth-Top OwO Pad EVT MJF Prototype Shell)\n"
        f"FILES       : OWO-PAD-SHL-001-MJF.3mf (preferred), OWO-PAD-SHL-001-MJF.stl, OWO-PAD-SHL-001-MJF.step\n"
        f"PROCESS     : PCBWay 3D Printing — HP Multi Jet Fusion PA12 (Nylon 12), Dyed Black, glass bead-blasted (NO vapor smoothing).\n"
        f"              Standard tolerance +/-0.20 mm (min 0.3%). All walls >= 0.80 mm; mating clearances widened +0.18 mm/side over CNC.\n"
        f"HEAT-SET    : (1) Corner H1-H4 stepped bosses: 4x M2 short brass heat-set inserts\n"
        f"                  MPN: McMaster-Carr 94180A311 (M2x0.4, L=3.0 mm, OD=3.6 mm) OR CNC Kitchen M2x3.0 Short\n"
        f"                  Stepped pilot: Ø{mjf_spec.shell_m2_tap_drill_mm:.2f} mm (Z={mjf_spec.shell_m2_boss_z_min_mm:.2f}..{mjf_spec.shell_m2_boss_step_z_mm:.2f} mm, Ø{mjf_spec.shell_m2_boss_od_mm:.2f} mm lower boss)\n"
        f"                  + Ø{mjf_spec.shell_m2_upper_clearance_bore_mm:.2f} mm upper tip clearance bore (Z={mjf_spec.shell_m2_boss_step_z_mm:.2f}..{mjf_spec.shell_m2_thread_top_z_mm:.2f} mm, Ø{mjf_spec.shell_m2_boss_upper_od_mm:.2f} mm upper boss clearing FR-4 switch plate).\n"
        f"              (2) Steel keeper (OWO-MAG-001) bosses (+/-16.50, Y={mjf_spec.keeper_bolt_xy_mm[0][1]:.2f} mm): 2x M2.0x4 mm direct PA12 thread-forming screws\n"
        f"                  Pilot bore: Ø{(mjf_spec.keeper_m2_tap_drill_mm or mjf_spec.shell_m2_tap_drill_mm):.2f} mm x 5.00 mm deep in Ø{mjf_spec.keeper_boss_od_mm:.2f} mm bend- & plate-clear boss ({0.5 * (mjf_spec.keeper_boss_od_mm - (mjf_spec.keeper_m2_tap_drill_mm or mjf_spec.shell_m2_tap_drill_mm)):.3f} mm wall, >=0.35 mm to FR-4 switch plate).\n"
        f"              (Terminal H1/H2 uses M2.5 McMaster 94180A321 Ø4.00 x 7.00 mm pilot and Terminal rear corners use M1.4 Ø1.20 mm PA12 thread-forming; Pad uses M2 heat-set on H1-H4 and M2 PA12 thread-forming on keeper bosses.)\n"
        f"MAGNET PULL : MJF blind magnet front skin is {mjf_spec.magnet_skin_thickness_mm:.2f} mm (vs {spec.magnet_skin_thickness_mm:.2f} mm CNC 6061-T6), placing magnet_front_y={mjf_spec.magnet_front_y_mm:.2f} mm (solid {-mjf_spec.magnet_front_y_mm:.2f} mm wall at Y=0.00 above tongue Z={mjf_spec.tongue_z_max_mm:.2f}..{mjf_spec.magnet_channel_ceiling_z_mm:.2f} mm).\n"
        f"              Paired with OWO-V3-SHL-001-MJF (0.85 mm skin), the combined MJF skin gap is {0.85 + mjf_spec.magnet_skin_thickness_mm:.2f} mm (0.85 mm + {mjf_spec.magnet_skin_thickness_mm:.2f} mm)\n"
        f"              vs. 1.00 mm CNC (0.50 mm + 0.50 mm). Expect reduced magnetic bench pull force on MJF prints; use CNC coupons\n"
        f"              (OWO-PAD-COUPON-001 + OWO-V3-COUPON-001) or a 1.00 mm shim fixture for final 1.0-1.5 kgf pull signoff.\n",
        encoding="utf-8",
    )

    coupon_notes_path = out_dir / "pcbway" / "06-dock-test-coupon" / "PRINT-NOTES.txt"
    coupon_notes_path.parent.mkdir(parents=True, exist_ok=True)
    coupon_notes_path.write_text(
        f"{keeper_flat_pattern.KEEPER_GATE1_HOLD_BANNER}\n\n"
        f"PART NUMBERS: OWO-PAD-COUPON-001-MJF (.step/.stl/.3mf) — MJF PA12 / FDM PLA/PETG Gate 1 #22 Bench Coupon (USE FOR 3D PRINTING)\n"
        f"              OWO-PAD-COUPON-001     (.step/.stl/.pdf) — CNC 6061-T6 Reference Coupon (0.50 mm skin, Ø1.60 mm M2 tap, 0.10 mm/side slip)\n"
        f"ENVELOPE    : {spec.coupon_width_mm:.1f} x {spec.coupon_depth_mm:.1f} x {spec.coupon_height_mm:.1f} mm (Z={spec.coupon_z_min_mm:.2f}..{spec.coupon_z_max_mm:.2f} mm, mates OWO-V3-COUPON-001-MJF)\n"
        f"PROCESS     : (1) PCBWay HP Multi Jet Fusion PA12 (Dyed Black, bead-blasted, ~$10, +/-0.20 mm tolerance); OR\n"
        f"              (2) Bench FDM fallback: 0.12 mm layer height, 0.40 mm nozzle, PLA or PETG, 4 perimeters, 25-30% gyroid infill,\n"
        f"                  print flat on Datum A (Z={spec.coupon_z_min_mm:.2f} mm) with NO supports inside magnet pockets.\n"
        f"HEAT-SET    : 2x M2.0x4 mm direct PA12 thread-forming screws for OWO-MAG-001 steel keeper (+/-16.50, Y={mjf_spec.keeper_bolt_xy_mm[0][1]:.2f} mm; shell H1-H4 use McMaster-Carr 94180A311 Ø3.20 mm heat-set pilots):\n"
        f"              Pilot bore: Ø{(mjf_spec.keeper_m2_tap_drill_mm or mjf_spec.shell_m2_tap_drill_mm):.2f} mm x 5.00 mm deep in Ø{mjf_spec.keeper_boss_od_mm:.2f} mm bend- & plate-clear boss ({0.5 * (mjf_spec.keeper_boss_od_mm - (mjf_spec.keeper_m2_tap_drill_mm or mjf_spec.shell_m2_tap_drill_mm)):.3f} mm wall).\n"
        f"SLIP FIT    : MJF tongue ({mjf_spec.tongue_width_mm:.2f} mm W, Z={mjf_spec.tongue_z_min_mm:.2f}..{mjf_spec.tongue_z_max_mm:.2f} mm, protrusion {mjf_spec.tongue_protrusion_y_mm:.2f} mm)\n"
        f"              provides 0.46 mm/side X, 0.46 mm bottom Z, and 0.36 mm top Z slip (>= 0.25 mm/side) into OWO-V3-COUPON-001-MJF so MJF/FDM prints mate zero-bind.\n"
        f"BENCH TESTS : (1) Verify 5-pin Mill-Max 399-10-105 <-> 829-22-005 alignment & 0.25-1.25 mm compression stroke (nominal 0.699 mm);\n"
        f"              (2) Verify zero-bind tongue/recess mating and OWO-MAG-001 bolted keeper retention with 2x Ø8.0x3.0 mm N52 magnets (Ø{spec.coupon_pull_hole_diam_mm:.2f} mm pull-gauge hole at Y={spec.coupon_pull_hole_y_mm:.2f} mm);\n"
        f"              (3) MAGNET PULL NOTE: MJF combined skin gap is {0.85 + mjf_spec.magnet_skin_thickness_mm:.2f} mm (0.85 mm Terminal + {mjf_spec.magnet_skin_thickness_mm:.2f} mm Pad, solid {-mjf_spec.magnet_front_y_mm:.2f} mm wall above tongue) vs. 1.00 mm CNC (0.50 mm + 0.50 mm),\n"
        f"                  yielding reduced bench pull force on MJF/FDM prints. Use CNC coupons (OWO-PAD-COUPON-001 + OWO-V3-COUPON-001) or a 1.00 mm shim test for final 1.0-1.5 kgf pull signoff.\n",
        encoding="utf-8",
    )

    return {
        "fab_notes_path": fab_notes_path,
        "report_path": report_path,
        "manifest_path": manifest_path,
        "keeper_drawing_notes_path": keeper_notes_path,
        "mjf_print_notes_path": mjf_notes_path,
        "coupon_print_notes_path": coupon_notes_path,
    }


# ---------------------------------------------------------------------------
# Pure-Python build123d (OpenCASCADE OCP) Parametric B-Rep Builder (ADR-0014)
# ---------------------------------------------------------------------------


def _prism_xy(
    x0_mm: float,
    y0_mm: float,
    x1_mm: float,
    y1_mm: float,
    z0_mm: float,
    z1_mm: float,
    radius_mm: float = 0.0,
) -> Any:
    """Create a solid prism extruded along +Z from a rounded rectangle in world XY."""
    import build123d as b3d  # type: ignore[import-not-found]

    width_mm = x1_mm - x0_mm
    depth_mm = y1_mm - y0_mm
    height_mm = z1_mm - z0_mm
    if width_mm <= 0.0 or depth_mm <= 0.0 or height_mm <= 0.0:
        raise ValueError(f"Invalid XY prism extents: X=[{x0_mm},{x1_mm}] Y=[{y0_mm},{y1_mm}] Z=[{z0_mm},{z1_mm}]")
    center_x = 0.5 * (x0_mm + x1_mm)
    center_y = 0.5 * (y0_mm + y1_mm)
    clamped_radius = min(radius_mm, 0.45 * width_mm, 0.45 * depth_mm)

    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(b3d.Plane.XY.offset(z0_mm)):
            with b3d.Locations((center_x, center_y)):
                if clamped_radius > 1e-4:
                    b3d.RectangleRounded(width_mm, depth_mm, clamped_radius)
                else:
                    b3d.Rectangle(width_mm, depth_mm)
        b3d.extrude(amount=height_mm)
    return builder.part


def _prism_xz(
    x0_mm: float,
    z0_mm: float,
    x1_mm: float,
    z1_mm: float,
    y0_mm: float,
    y1_mm: float,
    radius_mm: float = 0.0,
) -> Any:
    """Create a solid prism spanning world Y in [y0_mm, y1_mm] from a rounded rectangle in world XZ."""
    import build123d as b3d  # type: ignore[import-not-found]

    width_mm = x1_mm - x0_mm
    height_mm = z1_mm - z0_mm
    depth_mm = y1_mm - y0_mm
    if width_mm <= 0.0 or height_mm <= 0.0 or depth_mm <= 0.0:
        raise ValueError(f"Invalid XZ prism extents: X=[{x0_mm},{x1_mm}] Y=[{y0_mm},{y1_mm}] Z=[{z0_mm},{z1_mm}]")
    center_x = 0.5 * (x0_mm + x1_mm)
    center_z = 0.5 * (z0_mm + z1_mm)
    clamped_radius = min(radius_mm, 0.45 * width_mm, 0.45 * height_mm)

    # Plane with x_dir=+X, z_dir=-Y has y_dir = z_dir x x_dir = +Z; negative extrude moves along +Y.
    xz_plane = b3d.Plane(origin=(0.0, y0_mm, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))
    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(xz_plane):
            with b3d.Locations((center_x, center_z)):
                if clamped_radius > 1e-4:
                    b3d.RectangleRounded(width_mm, height_mm, clamped_radius)
                else:
                    b3d.Rectangle(width_mm, height_mm)
        b3d.extrude(amount=-depth_mm)
    return builder.part


def _stadium_xz(
    center_x_mm: float,
    center_z_mm: float,
    width_mm: float,
    height_mm: float,
    y0_mm: float,
    y1_mm: float,
) -> Any:
    """Create a horizontal stadium solid spanning world Y in [y0_mm, y1_mm] in world XZ."""
    import build123d as b3d  # type: ignore[import-not-found]

    depth_mm = y1_mm - y0_mm
    if depth_mm <= 0.0:
        raise ValueError(f"Invalid stadium Y span: [{y0_mm}, {y1_mm}]")
    xz_plane = b3d.Plane(origin=(0.0, y0_mm, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))
    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(xz_plane):
            with b3d.Locations((center_x_mm, center_z_mm)):
                b3d.SlotOverall(width_mm, height_mm)
        b3d.extrude(amount=-depth_mm)
    return builder.part


def _bottom_open_arch_xz(
    center_x_mm: float,
    width_mm: float,
    z_bottom_mm: float,
    z_top_mm: float,
    top_radius_mm: float,
    y0_mm: float,
    y1_mm: float,
) -> Any:
    """Create a bottom-open USB-C arch solid spanning world Y in [y0_mm, y1_mm] in world XZ."""
    import build123d as b3d  # type: ignore[import-not-found]

    depth_mm = y1_mm - y0_mm
    if (
        depth_mm <= 0.0
        or top_radius_mm <= 0.0
        or width_mm <= 2.0 * top_radius_mm
        or (z_top_mm - z_bottom_mm) <= top_radius_mm
    ):
        raise ValueError(
            f"Invalid bottom-open arch params: W={width_mm}, Z=[{z_bottom_mm},{z_top_mm}], R={top_radius_mm}, Y=[{y0_mm},{y1_mm}]"
        )
    half_w = 0.5 * width_mm
    x_left = center_x_mm - half_w
    x_right = center_x_mm + half_w
    arc_diag = top_radius_mm * (1.0 - math.sqrt(0.5))
    xz_plane = b3d.Plane(origin=(0.0, y0_mm, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))
    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(xz_plane):
            with b3d.BuildLine():
                b3d.Line((x_left, z_bottom_mm), (x_right, z_bottom_mm))
                b3d.Line((x_right, z_bottom_mm), (x_right, z_top_mm - top_radius_mm))
                b3d.ThreePointArc(
                    (x_right, z_top_mm - top_radius_mm),
                    (x_right - arc_diag, z_top_mm - arc_diag),
                    (x_right - top_radius_mm, z_top_mm),
                )
                b3d.Line((x_right - top_radius_mm, z_top_mm), (x_left + top_radius_mm, z_top_mm))
                b3d.ThreePointArc(
                    (x_left + top_radius_mm, z_top_mm),
                    (x_left + arc_diag, z_top_mm - arc_diag),
                    (x_left, z_top_mm - top_radius_mm),
                )
                b3d.Line((x_left, z_top_mm - top_radius_mm), (x_left, z_bottom_mm))
            b3d.make_face()
        b3d.extrude(amount=-depth_mm)
    return builder.part


def _cylinder_xy(center_x_mm: float, center_y_mm: float, diameter_mm: float, z0_mm: float, z1_mm: float) -> Any:
    """Create a vertical cylinder centered at `(center_x_mm, center_y_mm)` spanning Z in [z0_mm, z1_mm]."""
    import build123d as b3d  # type: ignore[import-not-found]

    height_mm = z1_mm - z0_mm
    if height_mm <= 0.0 or diameter_mm <= 0.0:
        raise ValueError(f"Invalid cylinder params: diam={diameter_mm}, Z=[{z0_mm},{z1_mm}]")
    return b3d.Pos(center_x_mm, center_y_mm, z0_mm) * b3d.Cylinder(
        radius=0.5 * diameter_mm,
        height=height_mm,
        align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
    )


def _chamfer_planar_edges(
    solid: Any,
    z_mm: float,
    chamfer_mm: float,
    x_bounds_mm: tuple[float, float] | None = None,
    y_bounds_mm: tuple[float, float] | None = None,
    exclude_box_xy_mm: tuple[float, float, float, float] | None = None,
    tolerance_mm: float = 0.08,
) -> Any:
    """Chamfer all edges lying on horizontal plane `z_mm` matching optional XY filters."""
    selected_edges = []
    for edge in solid.edges():
        bbox = edge.bounding_box()
        if abs(bbox.min.Z - z_mm) <= tolerance_mm and abs(bbox.max.Z - z_mm) <= tolerance_mm:
            mid_x = 0.5 * (bbox.min.X + bbox.max.X)
            mid_y = 0.5 * (bbox.min.Y + bbox.max.Y)
            if x_bounds_mm and not (x_bounds_mm[0] <= mid_x <= x_bounds_mm[1]):
                continue
            if y_bounds_mm and not (y_bounds_mm[0] <= mid_y <= y_bounds_mm[1]):
                continue
            if exclude_box_xy_mm:
                ex0, ex1, ey0, ey1 = exclude_box_xy_mm
                if ex0 <= mid_x <= ex1 and ey0 <= mid_y <= ey1:
                    continue
            selected_edges.append(edge)
    if not selected_edges:
        raise RuntimeError(f"No planar edges found at Z={z_mm} mm for {chamfer_mm} mm chamfer")
    return solid.chamfer(chamfer_mm, None, selected_edges)


def _add_rear_dock_features(target_solid: Any, spec: PadMcadSpec, base_z_mm: float) -> Any:
    """Apply shared ADR-0012 rear 5-pin magnetic dock geometry to Shell and Coupon (RULE-027)."""
    solid = target_solid

    tongue = _prism_xz(
        -0.5 * spec.tongue_width_mm,
        spec.tongue_z_min_mm,
        0.5 * spec.tongue_width_mm,
        spec.tongue_z_max_mm,
        -0.20,
        spec.tongue_protrusion_y_mm,
        spec.tongue_corner_radius_mm,
    )
    solid = solid + tongue

    tongue_notch = _prism_xz(
        -spec.tongue_notch_half_x_mm,
        spec.pogo_cutout_z_min_mm,
        spec.tongue_notch_half_x_mm,
        spec.tongue_notch_z_max_mm,
        0.0,
        spec.usbc_cut_start_y_mm,
        spec.tongue_notch_corner_radius_mm,
    )
    solid = solid - tongue_notch

    for bolt_x, bolt_y in spec.keeper_bolt_xy_mm:
        solid = solid + _cylinder_xy(
            bolt_x,
            bolt_y,
            spec.keeper_boss_od_mm,
            spec.keeper_boss_z_min_mm,
            spec.shell_cavity_ceiling_z_mm + 0.50,
        )
    for bolt_x, bolt_y in spec.keeper_bolt_xy_mm:
        keeper_tap_drill = (
            spec.keeper_m2_tap_drill_mm
            if spec.keeper_m2_tap_drill_mm is not None
            else spec.shell_m2_tap_drill_mm
        )
        solid = solid - _cylinder_xy(
            bolt_x,
            bolt_y,
            keeper_tap_drill,
            spec.keeper_boss_z_min_mm - 0.10,
            spec.keeper_boss_z_min_mm + 5.00,
        )

    # Stepped -Z magnet channels: lower zone (Z < magnet_upper_pocket_z_min_mm) stops behind Y=0.00 so the
    # rear Class-A wall below the tongue stays 100% solid; upper pocket + front X-dogbone sits behind the 0.50 mm tongue skin.
    import build123d as b3d  # type: ignore[import-not-found]

    magnet_half_width = 0.5 * spec.magnet_channel_width_mm
    dogbone_radius = spec.magnet_channel_dogbone_radius_mm
    dogbone_center_y = spec.magnet_front_y_mm - dogbone_radius
    dogbone_overall_width = 2.0 * spec.magnet_channel_dogbone_half_extent_x_mm
    cut_z_min = base_z_mm - 0.10
    upper_z_min = spec.magnet_upper_pocket_z_min_mm
    # Keep lower diffuser-riser pocket at Y <= -magnet_lower_wall_thickness_mm up to Z=10.80 mm when MJF magnet_front_y_mm sits deeper so OWO-PAD-DIF-001 clears by 0.0000 mm^3.
    deeper_mjf_front = spec.magnet_front_y_mm < -spec.magnet_lower_wall_thickness_mm - FLOAT_EPS_MM
    lower_z_max = (
        max(upper_z_min + 0.05, spec.diffuser_magnet_stop_z_max_mm + 0.10)
        if deeper_mjf_front
        else upper_z_min + 0.05
    )
    lower_cut_height = lower_z_max - cut_z_min
    upper_cut_height = spec.magnet_channel_ceiling_z_mm - upper_z_min
    lower_y_max = -spec.magnet_lower_wall_thickness_mm if deeper_mjf_front else min(spec.magnet_front_y_mm, -spec.magnet_lower_wall_thickness_mm)
    lower_dogbone_center_y = lower_y_max - dogbone_radius
    for magnet_x in (-spec.magnet_center_x_mm, spec.magnet_center_x_mm):
        lower_channel = _prism_xy(
            magnet_x - magnet_half_width,
            spec.magnet_channel_y_min_mm - 0.50,
            magnet_x + magnet_half_width,
            lower_y_max,
            cut_z_min,
            lower_z_max,
            spec.magnet_channel_corner_radius_mm,
        )
        with b3d.BuildSketch(b3d.Plane.XY.offset(cut_z_min)) as lower_dogbone_sketch:
            with b3d.Locations((magnet_x, lower_dogbone_center_y)):
                b3d.SlotOverall(dogbone_overall_width, 2.0 * dogbone_radius)
        lower_dogbone_relief = b3d.extrude(lower_dogbone_sketch.sketch, amount=lower_cut_height)
        upper_channel = _prism_xy(
            magnet_x - magnet_half_width,
            spec.magnet_channel_y_min_mm - 0.50,
            magnet_x + magnet_half_width,
            spec.magnet_front_y_mm,
            upper_z_min,
            spec.magnet_channel_ceiling_z_mm,
            spec.magnet_channel_corner_radius_mm,
        )
        # Swept front X-dogbone pass tangent to magnet_front_y_mm above upper_z_min keeps both tongue skin and lower wall intact.
        with b3d.BuildSketch(b3d.Plane.XY.offset(upper_z_min)) as dogbone_sketch:
            with b3d.Locations((magnet_x, dogbone_center_y)):
                b3d.SlotOverall(dogbone_overall_width, 2.0 * dogbone_radius)
        dogbone_relief = b3d.extrude(dogbone_sketch.sketch, amount=upper_cut_height)
        solid = solid - (lower_channel + lower_dogbone_relief + upper_channel + dogbone_relief)

    solid = solid - _prism_xy(
        -spec.keeper_slot_half_x_mm,
        spec.keeper_slot_y_min_mm,
        spec.keeper_slot_half_x_mm,
        spec.keeper_y_max_mm + 0.10,
        spec.shell_cavity_ceiling_z_mm - 0.30,
        spec.keeper_z_max_mm + spec.keeper_slot_top_clearance_mm,
        spec.keeper_slot_corner_radius_mm,
    )

    solid = solid - _prism_xz(
        -0.5 * spec.pogo_cutout_width_mm,
        spec.pogo_cutout_z_min_mm,
        0.5 * spec.pogo_cutout_width_mm,
        spec.pogo_cutout_z_max_mm,
        spec.shell_cavity_y_max_mm - 1.50,
        spec.usbc_cut_start_y_mm,
        spec.pogo_cutout_corner_radius_mm,
    )
    return solid


def build_shell_solid(spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC) -> Any:
    """Build OWO-PAD-SHL-001 (CNC 6061-T6 Matte-Black Anodized Aluminum Upper Shell)."""
    half_body_width = 0.5 * spec.body_width_mm
    solid = _prism_xy(
        -half_body_width,
        -spec.body_depth_mm,
        half_body_width,
        0.0,
        spec.z_diffuser_top_mm,
        spec.body_height_mm,
        spec.outer_corner_radius_mm,
    )

    solid = solid - _prism_xy(
        -0.5 * spec.diffuser_rabbet_width_mm,
        spec.center_y_mm - 0.5 * spec.diffuser_rabbet_depth_mm,
        0.5 * spec.diffuser_rabbet_width_mm,
        spec.center_y_mm + 0.5 * spec.diffuser_rabbet_depth_mm,
        spec.z_diffuser_top_mm - 0.10,
        spec.z_diffuser_top_mm + spec.diffuser_rabbet_height_mm,
        spec.shell_cavity_corner_radius_mm,
    )

    solid = solid - _prism_xy(
        -0.5 * spec.shell_cavity_width_mm,
        spec.shell_cavity_y_min_mm,
        0.5 * spec.shell_cavity_width_mm,
        spec.shell_cavity_y_max_mm,
        spec.z_diffuser_top_mm - 0.10,
        spec.shell_cavity_ceiling_z_mm,
        spec.shell_cavity_corner_radius_mm,
    )

    # Full-height vertical ribs to ceiling prevent a 3-axis horizontal overhang undercut
    cavity_half_x = 0.5 * spec.shell_cavity_width_mm
    solid = solid + _prism_xy(
        -cavity_half_x - 0.20,
        spec.shell_pcb_datum_pad_y_min_mm,
        -spec.shell_pcb_datum_pad_half_x_mm,
        spec.shell_pcb_datum_pad_y_max_mm,
        spec.shell_pcb_datum_pad_z_min_mm,
        spec.shell_pcb_datum_pad_z_max_mm + 0.20,
    )
    solid = solid + _prism_xy(
        spec.shell_pcb_datum_pad_half_x_mm,
        spec.shell_pcb_datum_pad_y_min_mm,
        cavity_half_x + 0.20,
        spec.shell_pcb_datum_pad_y_max_mm,
        spec.shell_pcb_datum_pad_z_min_mm,
        spec.shell_pcb_datum_pad_z_max_mm + 0.20,
    )

    if (spec.shell_m2_boss_upper_od_mm is None) != (spec.shell_m2_boss_step_z_mm is None):
        raise ValueError("shell_m2_boss_upper_od_mm and shell_m2_boss_step_z_mm must both be set or both be None")
    if spec.shell_m2_boss_upper_od_mm is not None and spec.shell_m2_boss_step_z_mm is not None:
        upper_bore_mm = (
            spec.shell_m2_upper_clearance_bore_mm
            if spec.shell_m2_upper_clearance_bore_mm is not None
            else spec.shell_m2_tap_drill_mm
        )
        if upper_bore_mm <= 0.0:
            raise ValueError(f"shell_m2_upper_clearance_bore_mm must be positive, got {upper_bore_mm}")
        boss_spans = (
            (spec.shell_m2_boss_od_mm, spec.shell_m2_boss_z_min_mm, spec.shell_m2_boss_step_z_mm),
            (spec.shell_m2_boss_upper_od_mm, spec.shell_m2_boss_step_z_mm - 0.10, spec.shell_cavity_ceiling_z_mm + 0.50),
        )
        bore_spans = (
            (spec.shell_m2_tap_drill_mm, spec.shell_m2_boss_z_min_mm - 0.10, spec.shell_m2_boss_step_z_mm),
            (upper_bore_mm, spec.shell_m2_boss_step_z_mm - 0.10, spec.shell_m2_thread_top_z_mm),
        )
    else:
        boss_spans = ((spec.shell_m2_boss_od_mm, spec.shell_m2_boss_z_min_mm, spec.shell_cavity_ceiling_z_mm + 0.50),)
        bore_spans = ((spec.shell_m2_tap_drill_mm, spec.shell_m2_boss_z_min_mm - 0.10, spec.shell_m2_thread_top_z_mm),)

    boss_radius = 0.5 * spec.shell_m2_boss_od_mm
    web_half_y = min(boss_radius, 1.80)
    for hole_x, hole_y in spec.mounting_holes_world_xy_mm:
        for diam_mm, z0_mm, z1_mm in boss_spans:
            solid = solid + _cylinder_xy(hole_x, hole_y, diam_mm, z0_mm, z1_mm)
        # Web each H1-H4 boss directly into the adjacent cavity flank wall to eliminate narrow 9.25xD slits.
        web_x0, web_x1 = (-cavity_half_x - 0.20, hole_x) if hole_x < 0.0 else (hole_x, cavity_half_x + 0.20)
        solid = solid + _prism_xy(
            web_x0,
            hole_y - web_half_y,
            web_x1,
            hole_y + web_half_y,
            spec.shell_m2_boss_z_min_mm,
            spec.shell_cavity_ceiling_z_mm + 0.50,
        )
    for hole_x, hole_y in spec.mounting_holes_world_xy_mm:
        for diam_mm, z0_mm, z1_mm in bore_spans:
            solid = solid - _cylinder_xy(hole_x, hole_y, diam_mm, z0_mm, z1_mm)

    solid = _add_rear_dock_features(solid, spec, spec.z_diffuser_top_mm)

    solid = solid - _prism_xy(
        -0.5 * spec.key_well_width_mm,
        spec.key_row_y_mm - 0.5 * spec.key_well_depth_mm,
        0.5 * spec.key_well_width_mm,
        spec.key_row_y_mm + 0.5 * spec.key_well_depth_mm,
        spec.shell_cavity_ceiling_z_mm - 1.00,
        spec.body_height_mm + 0.50,
        spec.key_well_corner_radius_mm,
    )

    # Start USB-C cuts strictly ahead of +0.95 mm tongue so no floating overhang remains
    solid = solid - _stadium_xz(
        spec.rear_usbc_center_x_mm,
        spec.rear_usbc_center_z_mm,
        spec.rear_usbc_inner_width_mm,
        spec.rear_usbc_inner_height_mm,
        spec.shell_cavity_y_max_mm - 1.50,
        spec.usbc_cut_start_y_mm,
    )
    solid = solid - _bottom_open_arch_xz(
        spec.rear_usbc_center_x_mm,
        spec.rear_usbc_overmold_width_mm,
        spec.z_diffuser_top_mm - 0.10,
        spec.rear_usbc_overmold_top_z_mm,
        spec.rear_usbc_overmold_top_radius_mm,
        -spec.rear_usbc_overmold_depth_y_mm,
        spec.usbc_cut_start_y_mm,
    )

    key_well_box = (
        -0.5 * spec.key_well_width_mm - 1.0,
        0.5 * spec.key_well_width_mm + 1.0,
        spec.key_row_y_mm - 0.5 * spec.key_well_depth_mm - 1.0,
        spec.key_row_y_mm + 0.5 * spec.key_well_depth_mm + 1.0,
    )
    solid = _chamfer_planar_edges(
        solid,
        z_mm=spec.body_height_mm,
        chamfer_mm=spec.top_exterior_chamfer_mm,
        exclude_box_xy_mm=key_well_box,
    )
    solid = _chamfer_planar_edges(
        solid,
        z_mm=spec.body_height_mm,
        chamfer_mm=spec.key_well_chamfer_mm,
        x_bounds_mm=(key_well_box[0], key_well_box[1]),
        y_bounds_mm=(key_well_box[2], key_well_box[3]),
    )
    solid.label = "OWO-PAD-SHL-001"
    return solid


def build_shell_mjf_solid(spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC) -> Any:
    """Build OWO-PAD-SHL-001-MJF (HP MJF PA12 EVT prototype shell, >= 0.80 mm walls, M2 heat-set bosses)."""
    solid = build_shell_solid(make_mjf_pad_spec(spec))
    solid.label = "OWO-PAD-SHL-001-MJF"
    return solid


def make_mjf_pad_spec(spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC) -> PadMcadSpec:
    """Derive a DFM-compliant HP MJF PA12 prototype PadMcadSpec from the locked CNC aluminum spec."""
    clearance_per_side = 0.18
    axial_clearance = 0.16
    # 1.85 mm skin places magnet_front_y_mm = -0.90 mm (solid 0.90 mm >= 0.85 mm wall at Y=0.00 above tongue Z=18.64..19.06 mm, 0.0000 mm^3 N52 magnet clash).
    magnet_skin_mjf = 1.85
    magnet_depth_mjf = round(spec.magnet_channel_depth_y_mm + clearance_per_side, 4)
    magnet_y_min_mjf = round((spec.tongue_protrusion_y_mm - magnet_skin_mjf) - magnet_depth_mjf, 4)
    keeper_y_shift = round(magnet_y_min_mjf - spec.magnet_channel_y_min_mm, 4)
    shifted_keeper_bolts = tuple((bx, round(by + keeper_y_shift, 4)) for bx, by in spec.keeper_bolt_xy_mm)
    return replace(
        spec,
        diffuser_rabbet_width_mm=round(spec.diffuser_rabbet_width_mm + 2.0 * clearance_per_side, 4),
        diffuser_rabbet_depth_mm=round(spec.diffuser_rabbet_depth_mm + 2.0 * clearance_per_side, 4),
        diffuser_rabbet_height_mm=round(spec.diffuser_rabbet_height_mm + axial_clearance, 4),
        shell_m2_boss_od_mm=5.20,
        shell_m2_boss_upper_od_mm=4.40,
        shell_m2_boss_step_z_mm=12.10,
        shell_m2_tap_drill_mm=3.20,
        shell_m2_upper_clearance_bore_mm=2.40,
        shell_m2_thread_top_z_mm=16.50,
        shell_pcb_datum_pad_half_x_mm=round(spec.shell_pcb_datum_pad_half_x_mm + clearance_per_side, 4),
        key_well_width_mm=round(spec.key_well_width_mm + 2.0 * clearance_per_side, 4),
        key_well_depth_mm=round(spec.key_well_depth_mm + 2.0 * clearance_per_side, 4),
        rear_usbc_inner_width_mm=round(spec.rear_usbc_inner_width_mm + 2.0 * clearance_per_side, 4),
        rear_usbc_inner_height_mm=round(spec.rear_usbc_inner_height_mm + 2.0 * clearance_per_side, 4),
        rear_usbc_overmold_width_mm=round(spec.rear_usbc_overmold_width_mm + 2.0 * clearance_per_side, 4),
        rear_usbc_overmold_top_z_mm=round(spec.rear_usbc_overmold_top_z_mm + clearance_per_side, 4),
        pogo_cutout_width_mm=round(spec.pogo_cutout_width_mm + 2.0 * clearance_per_side, 4),
        pogo_cutout_z_min_mm=round(spec.pogo_cutout_z_min_mm - clearance_per_side, 4),
        pogo_cutout_z_max_mm=round(spec.pogo_cutout_z_max_mm + clearance_per_side, 4),
        tongue_width_mm=round(spec.tongue_width_mm - 2.0 * clearance_per_side, 4),
        tongue_z_min_mm=round(spec.tongue_z_min_mm + clearance_per_side, 4),
        tongue_z_max_mm=18.64,
        tongue_notch_half_x_mm=round(spec.tongue_notch_half_x_mm + clearance_per_side, 4),
        tongue_notch_z_max_mm=round(spec.tongue_notch_z_max_mm + clearance_per_side, 4),
        magnet_skin_thickness_mm=magnet_skin_mjf,
        magnet_channel_width_mm=round(spec.magnet_channel_width_mm + 2.0 * clearance_per_side, 4),
        magnet_channel_depth_y_mm=magnet_depth_mjf,
        magnet_channel_ceiling_z_mm=round(spec.magnet_channel_ceiling_z_mm + clearance_per_side, 4),
        magnet_channel_corner_radius_mm=0.40,
        magnet_channel_dogbone_radius_mm=0.40,
        magnet_channel_dogbone_half_flat_x_mm=4.10,
        keeper_z_max_mm=19.20,
        keeper_slot_top_clearance_mm=0.00,
        keeper_bolt_xy_mm=shifted_keeper_bolts,
        keeper_boss_od_mm=3.40,
        keeper_boss_z_min_mm=12.35,
        keeper_m2_tap_drill_mm=1.75,
        keeper_slot_y_min_mm=round(magnet_y_min_mjf - 1.50, 4),
        keeper_slot_half_x_mm=round(spec.keeper_slot_half_x_mm + clearance_per_side, 4),
        keeper_slot_corner_radius_mm=0.70,
    )


def audit_mjf_dfm(mjf_spec: PadMcadSpec) -> dict[str, Any]:
    """Verify HP MJF PA12 minimum walls (>= 0.80 mm), heat-set bosses, and magnet-to-USB-C web."""
    min_wall_mm = 0.80
    left_magnet_dogbone_outer_x = -(
        mjf_spec.magnet_center_x_mm + mjf_spec.magnet_channel_dogbone_half_extent_x_mm
    )
    usbc_overmold_right_x = mjf_spec.rear_usbc_center_x_mm + 0.5 * mjf_spec.rear_usbc_overmold_width_mm
    usbc_to_magnet_outer_web_mm = left_magnet_dogbone_outer_x - usbc_overmold_right_x
    roof_above_magnet_mm = mjf_spec.body_height_mm - mjf_spec.magnet_channel_ceiling_z_mm
    roof_above_keeper_slot_mm = mjf_spec.body_height_mm - (
        mjf_spec.keeper_z_max_mm + mjf_spec.keeper_slot_top_clearance_mm
    )
    roof_above_h1_h4_bores_mm = mjf_spec.body_height_mm - mjf_spec.shell_m2_thread_top_z_mm
    diffuser_rabbet_outer_x_wall_mm = 0.5 * (mjf_spec.body_width_mm - mjf_spec.diffuser_rabbet_width_mm)
    diffuser_rabbet_outer_y_wall_mm = 0.5 * (mjf_spec.body_depth_mm - mjf_spec.diffuser_rabbet_depth_mm)
    h1_h4_boss_wall_mm = 0.5 * (mjf_spec.shell_m2_boss_od_mm - mjf_spec.shell_m2_tap_drill_mm)
    if (mjf_spec.shell_m2_boss_upper_od_mm is None) != (mjf_spec.shell_m2_boss_step_z_mm is None):
        raise ValueError("shell_m2_boss_upper_od_mm and shell_m2_boss_step_z_mm must both be set or both be None")
    if mjf_spec.shell_m2_boss_upper_od_mm is not None and mjf_spec.shell_m2_boss_step_z_mm is not None:
        upper_bore = (
            mjf_spec.shell_m2_upper_clearance_bore_mm
            if mjf_spec.shell_m2_upper_clearance_bore_mm is not None
            else mjf_spec.shell_m2_tap_drill_mm
        )
        h1_h4_upper_boss_wall_mm = 0.5 * (mjf_spec.shell_m2_boss_upper_od_mm - upper_bore)
        h1_h4_insert_depth_mm = mjf_spec.shell_m2_boss_step_z_mm - mjf_spec.shell_m2_boss_z_min_mm
        h1_h4_step_axial_clearance_mm = mjf_spec.switch_plate_z_bottom_mm - mjf_spec.shell_m2_boss_step_z_mm
        plate_zone_boss_od_mm = (
            mjf_spec.shell_m2_boss_upper_od_mm
            if h1_h4_step_axial_clearance_mm >= 0.30 - FLOAT_EPS_MM
            else mjf_spec.shell_m2_boss_od_mm
        )
    else:
        h1_h4_upper_boss_wall_mm = h1_h4_boss_wall_mm
        h1_h4_insert_depth_mm = mjf_spec.shell_m2_thread_top_z_mm - mjf_spec.shell_m2_boss_z_min_mm
        h1_h4_step_axial_clearance_mm = 0.0
        plate_zone_boss_od_mm = mjf_spec.shell_m2_boss_od_mm
    h1_h4_boss_to_switch_plate_clearance_mm = (
        mjf_spec.switch_plate_corner_notch_radius_mm - 0.5 * plate_zone_boss_od_mm
    )
    keeper_tap_drill = (
        mjf_spec.keeper_m2_tap_drill_mm
        if mjf_spec.keeper_m2_tap_drill_mm is not None
        else mjf_spec.shell_m2_tap_drill_mm
    )
    keeper_boss_wall_mm = 0.5 * (mjf_spec.keeper_boss_od_mm - keeper_tap_drill)
    keeper_boss_max_y = max(by + 0.5 * mjf_spec.keeper_boss_od_mm for _bx, by in mjf_spec.keeper_bolt_xy_mm)
    keeper_boss_min_y = min(by - 0.5 * mjf_spec.keeper_boss_od_mm for _bx, by in mjf_spec.keeper_bolt_xy_mm)
    keeper_boss_to_switch_plate_mm = keeper_boss_min_y - (
        mjf_spec.switch_plate_origin_world_y_mm + mjf_spec.switch_plate_depth_mm
    )
    keeper_boss_to_slot_wall_mm = mjf_spec.keeper_slot_y_min_mm - keeper_boss_max_y
    keeper_bend_end_y = (
        mjf_spec.keeper_y_max_mm - mjf_spec.keeper_thickness_mm - mjf_spec.keeper_inner_bend_radius_mm
    )
    mjf_keeper_boss_bend_clearance_mm = keeper_bend_end_y - keeper_boss_max_y
    above_tongue_front_wall_mm = round(-mjf_spec.magnet_front_y_mm, 4)

    checks: list[tuple[str, bool, str]] = [
        ("magnet_skin_thickness", mjf_spec.magnet_skin_thickness_mm >= min_wall_mm - FLOAT_EPS_MM, f"{mjf_spec.magnet_skin_thickness_mm:.2f} mm"),
        ("magnet_above_tongue_front_wall", above_tongue_front_wall_mm >= 0.85 - FLOAT_EPS_MM, f"wall={above_tongue_front_wall_mm:.2f} mm (magnet_front_y={mjf_spec.magnet_front_y_mm:.2f} mm)"),
        ("magnet_inside_main_body", mjf_spec.magnet_front_y_mm <= -0.85 + FLOAT_EPS_MM, f"magnet_front_y={mjf_spec.magnet_front_y_mm:.2f} mm"),
        ("keeper_boss_to_switch_plate_clearance", keeper_boss_to_switch_plate_mm >= 0.35 - FLOAT_EPS_MM, f"{keeper_boss_to_switch_plate_mm:.3f} mm"),
        ("usbc_to_magnet_outer_web", usbc_to_magnet_outer_web_mm >= min_wall_mm - FLOAT_EPS_MM, f"{usbc_to_magnet_outer_web_mm:.2f} mm"),
        ("roof_above_magnet", roof_above_magnet_mm >= min_wall_mm - FLOAT_EPS_MM, f"{roof_above_magnet_mm:.2f} mm"),
        ("roof_above_keeper_slot", roof_above_keeper_slot_mm >= min_wall_mm - FLOAT_EPS_MM, f"{roof_above_keeper_slot_mm:.2f} mm"),
        ("roof_above_h1_h4_bores", roof_above_h1_h4_bores_mm >= min_wall_mm - FLOAT_EPS_MM, f"{roof_above_h1_h4_bores_mm:.2f} mm"),
        ("diffuser_rabbet_outer_wall", min(diffuser_rabbet_outer_x_wall_mm, diffuser_rabbet_outer_y_wall_mm) >= min_wall_mm - FLOAT_EPS_MM, f"{min(diffuser_rabbet_outer_x_wall_mm, diffuser_rabbet_outer_y_wall_mm):.2f} mm"),
        ("h1_h4_m2_heatset_boss_wall", h1_h4_boss_wall_mm >= 1.00 - FLOAT_EPS_MM, f"{h1_h4_boss_wall_mm:.2f} mm"),
        ("h1_h4_m2_heatset_insert_depth", h1_h4_insert_depth_mm >= 3.00 - FLOAT_EPS_MM, f"{h1_h4_insert_depth_mm:.2f} mm"),
        ("h1_h4_upper_boss_wall", h1_h4_upper_boss_wall_mm >= min_wall_mm - FLOAT_EPS_MM, f"{h1_h4_upper_boss_wall_mm:.2f} mm"),
        (
            "h1_h4_boss_to_switch_plate_clearance",
            h1_h4_boss_to_switch_plate_clearance_mm >= 0.35 - FLOAT_EPS_MM,
            f"{h1_h4_boss_to_switch_plate_clearance_mm:.3f} mm",
        ),
        ("keeper_m2_heatset_boss_wall", keeper_boss_wall_mm >= min_wall_mm - FLOAT_EPS_MM, f"{keeper_boss_wall_mm:.2f} mm"),
        ("keeper_boss_to_slot_wall", keeper_boss_to_slot_wall_mm >= min_wall_mm - FLOAT_EPS_MM, f"{keeper_boss_to_slot_wall_mm:.2f} mm"),
        (
            "mjf_keeper_boss_bend_clearance",
            mjf_keeper_boss_bend_clearance_mm >= 0.13 - FLOAT_EPS_MM,
            f"{mjf_keeper_boss_bend_clearance_mm:.3f} mm",
        ),
    ]
    failures = [f"{name}: {detail}" for name, passed, detail in checks if not passed]
    return {
        "passed": len(failures) == 0,
        "failures": failures,
        "usbc_to_magnet_outer_web_mm": round(usbc_to_magnet_outer_web_mm, 4),
        "roof_above_keeper_slot_mm": round(roof_above_keeper_slot_mm, 4),
        "roof_above_h1_h4_bores_mm": round(roof_above_h1_h4_bores_mm, 4),
        "magnet_skin_thickness_mm": mjf_spec.magnet_skin_thickness_mm,
        "magnet_gap_delta_per_shell_mm": round(mjf_spec.magnet_skin_thickness_mm - LOCKED_PAD_MCAD_SPEC.magnet_skin_thickness_mm, 4),
        "h1_h4_boss_wall_mm": round(h1_h4_boss_wall_mm, 4),
        "h1_h4_upper_boss_wall_mm": round(h1_h4_upper_boss_wall_mm, 4),
        "h1_h4_step_axial_clearance_mm": round(h1_h4_step_axial_clearance_mm, 4),
        "h1_h4_boss_to_switch_plate_clearance_mm": round(h1_h4_boss_to_switch_plate_clearance_mm, 4),
        "keeper_boss_wall_mm": round(keeper_boss_wall_mm, 4),
        "keeper_boss_to_slot_wall_mm": round(keeper_boss_to_slot_wall_mm, 4),
        "mjf_keeper_boss_bend_clearance_mm": round(mjf_keeper_boss_bend_clearance_mm, 4),
    }


def build_brass_base_solid(spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC) -> Any:
    """Build OWO-PAD-BAS-001 (CNC C36000 Satin-Brass Weighted Base)."""
    import build123d as b3d  # type: ignore[import-not-found]

    half_body_width = 0.5 * spec.body_width_mm
    solid = _prism_xy(
        -half_body_width,
        -spec.body_depth_mm,
        half_body_width,
        0.0,
        spec.z_brass_bottom_mm,
        spec.z_brass_top_mm,
        spec.outer_corner_radius_mm,
    )

    solid = solid - _prism_xy(
        -0.5 * spec.diffuser_rabbet_width_mm,
        spec.center_y_mm - 0.5 * spec.diffuser_rabbet_depth_mm,
        0.5 * spec.diffuser_rabbet_width_mm,
        spec.center_y_mm + 0.5 * spec.diffuser_rabbet_depth_mm,
        spec.z_brass_top_mm - spec.diffuser_rabbet_height_mm,
        spec.z_brass_top_mm + 0.10,
        spec.shell_cavity_corner_radius_mm,
    )

    solid = solid - _prism_xy(
        -0.5 * spec.diffuser_inner_width_mm,
        spec.center_y_mm - 0.5 * spec.diffuser_inner_depth_mm,
        0.5 * spec.diffuser_inner_width_mm,
        spec.center_y_mm + 0.5 * spec.diffuser_inner_depth_mm,
        spec.brass_pocket_floor_z_mm,
        spec.z_brass_top_mm + 0.10,
        spec.shell_cavity_corner_radius_mm,
    )

    solid = solid - _prism_xy(
        -0.5 * spec.brass_foot_pocket_width_mm,
        spec.center_y_mm - 0.5 * spec.brass_foot_pocket_depth_mm,
        0.5 * spec.brass_foot_pocket_width_mm,
        spec.center_y_mm + 0.5 * spec.brass_foot_pocket_depth_mm,
        spec.z_brass_bottom_mm - 0.10,
        spec.brass_foot_pocket_floor_z_mm,
        spec.brass_foot_pocket_corner_radius_mm,
    )

    standoff_radius = 0.5 * spec.brass_standoff_od_mm
    pocket_half_x = 0.5 * spec.diffuser_inner_width_mm
    rabbet_floor_z = spec.z_brass_top_mm - spec.diffuser_rabbet_height_mm
    rabbet_ceiling_z = spec.z_diffuser_top_mm + spec.diffuser_rabbet_height_mm
    z_stop_half_y = 0.5 * spec.brass_z_stop_length_y_mm
    for hole_x, hole_y in spec.mounting_holes_world_xy_mm:
        solid = solid + _cylinder_xy(
            hole_x,
            hole_y,
            spec.brass_standoff_od_mm,
            spec.brass_pocket_floor_z_mm - 0.20,
            spec.pcb_z_bottom_mm,
        )
        # Web each standoff into the X=±35.50 inner pocket wall up to Z=4.00 rabbet floor to eliminate 0.30 mm CNC slits
        web_x0, web_x1 = (-(pocket_half_x + 0.10), hole_x) if hole_x < 0.0 else (hole_x, pocket_half_x + 0.10)
        solid = solid + _prism_xy(
            web_x0,
            hole_y - standoff_radius,
            web_x1,
            hole_y + standoff_radius,
            spec.brass_pocket_floor_z_mm - 0.20,
            rabbet_floor_z,
        )
        # Integral brass Z-stop pad (Z=4.50..7.20 mm) + Z=4.00..4.50 skirt bridge carrying 4x M2.0 preload metal-to-metal (#188)
        if hole_x < 0.0:
            stop_x0, stop_x1 = -spec.brass_z_stop_x_max_mm, -spec.brass_z_stop_x_min_mm
            bridge_x0, bridge_x1 = -(0.5 * spec.diffuser_rabbet_width_mm + 0.10), -spec.brass_z_stop_x_min_mm
        else:
            stop_x0, stop_x1 = spec.brass_z_stop_x_min_mm, spec.brass_z_stop_x_max_mm
            bridge_x0, bridge_x1 = spec.brass_z_stop_x_min_mm, 0.5 * spec.diffuser_rabbet_width_mm + 0.10
        solid = solid + _prism_xy(
            bridge_x0,
            hole_y - (z_stop_half_y - 0.35),
            bridge_x1,
            hole_y + (z_stop_half_y - 0.35),
            rabbet_floor_z - 0.20,
            spec.z_brass_top_mm,
            0.35,
        )
        solid = solid + _prism_xy(
            stop_x0,
            hole_y - z_stop_half_y,
            stop_x1,
            hole_y + z_stop_half_y,
            spec.z_brass_top_mm - 0.10,
            rabbet_ceiling_z,
            0.35,
        )

    csk_depth = 0.5 * (spec.brass_csk_top_diam_mm - spec.brass_screw_through_diam_mm)
    for hole_x, hole_y in spec.mounting_holes_world_xy_mm:
        solid = solid - _cylinder_xy(
            hole_x,
            hole_y,
            spec.brass_screw_through_diam_mm,
            spec.z_brass_bottom_mm - 0.20,
            spec.pcb_z_bottom_mm + 0.20,
        )
        csk_cone = b3d.Pos(hole_x, hole_y, spec.brass_foot_pocket_floor_z_mm - 0.05) * b3d.Cone(
            bottom_radius=0.5 * spec.brass_csk_top_diam_mm + 0.05,
            top_radius=0.5 * spec.brass_screw_through_diam_mm,
            height=csk_depth + 0.05,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        solid = solid - csk_cone

    # Exclude foot pocket edges so the 0.59 mm silicone retaining lip is not chamfered away
    foot_pocket_exclusion_box = (
        -0.5 * spec.brass_foot_pocket_width_mm - 1.0,
        0.5 * spec.brass_foot_pocket_width_mm + 1.0,
        spec.center_y_mm - 0.5 * spec.brass_foot_pocket_depth_mm - 1.0,
        spec.center_y_mm + 0.5 * spec.brass_foot_pocket_depth_mm + 1.0,
    )
    solid = _chamfer_planar_edges(
        solid,
        z_mm=spec.z_brass_bottom_mm,
        chamfer_mm=spec.bottom_brass_chamfer_mm,
        exclude_box_xy_mm=foot_pocket_exclusion_box,
    )
    solid.label = "OWO-PAD-BAS-001"
    return solid


def build_diffuser_solid(spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC) -> Any:
    """Build OWO-PAD-DIF-001 (CNC Smoky-Grey Polycarbonate Coplanar Diffuser Rim + magnet stops + Z-stop reliefs)."""
    solid = _prism_xy(
        -0.5 * spec.diffuser_outer_width_mm,
        spec.center_y_mm - 0.5 * spec.diffuser_outer_depth_mm,
        0.5 * spec.diffuser_outer_width_mm,
        spec.center_y_mm + 0.5 * spec.diffuser_outer_depth_mm,
        spec.z_diffuser_bottom_mm,
        spec.diffuser_body_top_z_mm,
        spec.diffuser_outer_corner_radius_mm,
    )

    solid = solid + _prism_xy(
        -0.5 * spec.diffuser_lip_width_mm,
        spec.center_y_mm - 0.5 * spec.diffuser_lip_depth_mm,
        0.5 * spec.diffuser_lip_width_mm,
        spec.center_y_mm + 0.5 * spec.diffuser_lip_depth_mm,
        spec.z_diffuser_bottom_mm - spec.diffuser_lip_height_mm,
        spec.diffuser_body_top_z_mm + spec.diffuser_lip_height_mm,
        spec.diffuser_lip_corner_radius_mm,
    )

    # Integral vertical risers seal the -Z magnet entry slots and provide 6-DOF lower capture
    stop_half_width = 0.5 * spec.diffuser_magnet_stop_width_mm
    for magnet_x in (-spec.magnet_center_x_mm, spec.magnet_center_x_mm):
        solid = solid + _prism_xy(
            magnet_x - stop_half_width,
            spec.diffuser_magnet_stop_y_min_mm,
            magnet_x + stop_half_width,
            spec.diffuser_magnet_stop_y_max_mm,
            spec.diffuser_body_top_z_mm - 0.20,
            spec.diffuser_magnet_stop_z_max_mm,
            0.20,
        )

    z_cut_min = spec.z_diffuser_bottom_mm - spec.diffuser_lip_height_mm - 0.50
    z_cut_max = spec.diffuser_magnet_stop_z_max_mm + 0.50
    solid = solid - _prism_xy(
        -0.5 * spec.diffuser_inner_width_mm,
        spec.center_y_mm - 0.5 * spec.diffuser_inner_depth_mm,
        0.5 * spec.diffuser_inner_width_mm,
        spec.center_y_mm + 0.5 * spec.diffuser_inner_depth_mm,
        z_cut_min,
        z_cut_max,
        spec.diffuser_inner_corner_radius_mm,
    )

    # 4x inner-open relief notches clearing the integral brass Z-stop pads (leaves >= 1.05 mm outer PC wall)
    pocket_half_x = 0.5 * spec.diffuser_inner_width_mm
    z_clr = spec.brass_z_stop_pc_clearance_mm
    z_rad = spec.brass_z_stop_pocket_corner_radius_mm
    z_stop_half_y = 0.5 * spec.brass_z_stop_length_y_mm + z_clr
    for hole_x, hole_y in spec.mounting_holes_world_xy_mm:
        if hole_x < 0.0:
            nx0, nx1 = -(spec.brass_z_stop_x_max_mm + z_clr), -pocket_half_x + z_rad + 0.20
        else:
            nx0, nx1 = pocket_half_x - z_rad - 0.20, spec.brass_z_stop_x_max_mm + z_clr
        solid = solid - _prism_xy(
            nx0,
            hole_y - z_stop_half_y,
            nx1,
            hole_y + z_stop_half_y,
            z_cut_min,
            z_cut_max,
            z_rad,
        )

    solid.label = "OWO-PAD-DIF-001"
    return solid


def build_keeper_solid(spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC) -> Any:
    """Build OWO-MAG-001 (1.00 mm Ni-plated 1018 steel L-flange keeper with true R1.0 bend)."""
    import build123d as b3d  # type: ignore[import-not-found]

    y_front = spec.keeper_y_max_mm
    thickness_mm = spec.keeper_thickness_mm
    y_back = spec.keeper_y_min_mm
    inner_bend_radius = spec.keeper_inner_bend_radius_mm
    outer_bend_radius = inner_bend_radius + thickness_mm
    y_flange_end = spec.keeper_flange_y_min_mm
    z_bottom = spec.keeper_z_min_mm
    z_top = spec.keeper_z_max_mm
    inner_arc_inset = inner_bend_radius * (1.0 - math.sqrt(0.5))
    outer_arc_inset = outer_bend_radius * (1.0 - math.sqrt(0.5))

    # Plane with origin=(-W/2, 0, 0), x_dir=+Y, z_dir=+X has y_dir = z_dir x x_dir = +Z.
    yz_plane = b3d.Plane(
        origin=(-0.5 * spec.keeper_width_mm, 0.0, 0.0),
        x_dir=(0.0, 1.0, 0.0),
        z_dir=(1.0, 0.0, 0.0),
    )
    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(yz_plane):
            with b3d.BuildLine():
                b3d.Line((y_front, z_top), (y_back, z_top))
                b3d.Line((y_back, z_top), (y_back, z_bottom + thickness_mm + inner_bend_radius))
                b3d.ThreePointArc(
                    (y_back, z_bottom + thickness_mm + inner_bend_radius),
                    (y_back - inner_arc_inset, z_bottom + thickness_mm + inner_arc_inset),
                    (y_back - inner_bend_radius, z_bottom + thickness_mm),
                )
                b3d.Line((y_back - inner_bend_radius, z_bottom + thickness_mm), (y_flange_end, z_bottom + thickness_mm))
                b3d.Line((y_flange_end, z_bottom + thickness_mm), (y_flange_end, z_bottom))
                b3d.Line((y_flange_end, z_bottom), (y_front - outer_bend_radius, z_bottom))
                b3d.ThreePointArc(
                    (y_front - outer_bend_radius, z_bottom),
                    (y_front - outer_arc_inset, z_bottom + outer_arc_inset),
                    (y_front, z_bottom + outer_bend_radius),
                )
                b3d.Line((y_front, z_bottom + outer_bend_radius), (y_front, z_top))
            b3d.make_face()
        b3d.extrude(amount=spec.keeper_width_mm)
    solid = builder.part

    solid = solid - _prism_xz(
        -0.5 * spec.keeper_pogo_notch_width_mm,
        z_bottom - 0.50,
        0.5 * spec.keeper_pogo_notch_width_mm,
        spec.keeper_pogo_notch_z_max_mm,
        y_flange_end - 1.00,
        y_front + 1.00,
        spec.keeper_pogo_notch_corner_radius_mm,
    )

    for bolt_x, bolt_y in spec.keeper_bolt_xy_mm:
        solid = solid - _cylinder_xy(
            bolt_x,
            bolt_y,
            spec.keeper_bolt_hole_diam_mm,
            z_bottom - 0.50,
            z_bottom + thickness_mm + 0.50,
        )
    solid.label = "OWO-MAG-001"
    return solid


def build_dock_coupon_solid(spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC) -> Any:
    """Build standalone OWO-PAD-COUPON-001 (50 x 20 x 22 mm, Z = 6.70..28.70 mm matching #8)."""
    half_coupon_width = 0.5 * spec.coupon_width_mm
    solid = _prism_xy(
        -half_coupon_width,
        -spec.coupon_depth_mm,
        half_coupon_width,
        0.0,
        spec.coupon_z_min_mm,
        spec.coupon_z_max_mm,
        1.50,
    )

    solid = solid - _prism_xy(
        -0.5 * spec.coupon_cavity_width_mm,
        spec.coupon_cavity_y_min_mm,
        0.5 * spec.coupon_cavity_width_mm,
        spec.shell_cavity_y_max_mm,
        spec.coupon_z_min_mm - 0.10,
        spec.shell_cavity_ceiling_z_mm,
        1.50,
    )

    solid = _add_rear_dock_features(solid, spec, spec.coupon_z_min_mm)

    solid = solid - _cylinder_xy(
        0.0,
        spec.coupon_pull_hole_y_mm,
        spec.coupon_pull_hole_diam_mm,
        spec.coupon_z_min_mm - 0.20,
        spec.coupon_z_max_mm + 0.20,
    )
    solid.label = "OWO-PAD-COUPON-001"
    return solid


def build_dock_coupon_mjf_solid(spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC) -> Any:
    """Build OWO-PAD-COUPON-001-MJF (HP MJF PA12 / 0.12 mm FDM Gate 1 #22 bench coupon, >= 0.80 mm skin & M2 heat-set)."""
    solid = build_dock_coupon_solid(make_mjf_pad_spec(spec))
    solid.label = "OWO-PAD-COUPON-001-MJF"
    return solid


def build_all_pad_solids(spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC) -> dict[str, Any]:
    """Construct all 5 OwO Pad B-Rep solids in memory using pure-Python build123d."""
    return {
        "OWO-PAD-SHL-001": build_shell_solid(spec),
        "OWO-PAD-BAS-001": build_brass_base_solid(spec),
        "OWO-PAD-DIF-001": build_diffuser_solid(spec),
        "OWO-MAG-001": build_keeper_solid(spec),
        "OWO-PAD-COUPON-001": build_dock_coupon_solid(spec),
    }


def _shape_volume_mm3(shape: Any) -> float:
    """Safely sum solid volumes across build123d Shape or ShapeList results (RULE-025)."""
    if shape is None:
        return 0.0
    solids = shape.solids() if hasattr(shape, "solids") else []
    if solids:
        return sum(float(s.volume) for s in solids)
    return float(shape.volume) if hasattr(shape, "volume") else 0.0


def analyze_brep_interferences(solids: dict[str, Any], spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC) -> list[str]:
    """Run exact OpenCASCADE .intersect() checks across the 4 assembled parts, magnet sweeps & USB-C wall integrity."""
    import build123d as b3d  # type: ignore[import-not-found]

    production_names = ("OWO-PAD-SHL-001", "OWO-PAD-BAS-001", "OWO-PAD-DIF-001", "OWO-MAG-001")
    interferences: list[str] = []
    for idx_a in range(len(production_names)):
        for idx_b in range(idx_a + 1, len(production_names)):
            name_a = production_names[idx_a]
            name_b = production_names[idx_b]
            vol_mm3 = _shape_volume_mm3(solids[name_a].intersect(solids[name_b]))
            if vol_mm3 > INTERFERENCE_VOLUME_EPS_MM3:
                interferences.append(f"{name_a} vs {name_b}: vol={vol_mm3:.4f} mm^3")

    # Verify 2-stage L-path magnet insertion sweep & 0.0000 mm^3 flush/DP420 seating for both Ø8.0x3.0 N52 discs
    # against Shell, Coupon, Diffuser magnet stops, and Steel Keeper!
    magnet_radius = 0.5 * spec.magnet_diameter_mm
    for side_label, magnet_x in (("left", -spec.magnet_center_x_mm), ("right", spec.magnet_center_x_mm)):
        for pose_label, y_front in (
            ("flush", spec.magnet_front_y_mm),
            ("dp420_nominal", spec.magnet_front_y_mm - 0.06),
        ):
            seated_magnet = (
                b3d.Pos(magnet_x, y_front - spec.magnet_thickness_mm, spec.magnet_center_z_mm)
                * b3d.Rot(-90, 0, 0)
                * b3d.Cylinder(
                    radius=magnet_radius,
                    height=spec.magnet_thickness_mm,
                    align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
                )
            )
            for check_name in ("OWO-PAD-SHL-001", "OWO-PAD-COUPON-001", "OWO-PAD-DIF-001", "OWO-MAG-001"):
                if check_name not in solids:
                    continue
                vol_mm3 = _shape_volume_mm3(seated_magnet.intersect(solids[check_name]))
                if vol_mm3 > INTERFERENCE_VOLUME_EPS_MM3:
                    interferences.append(
                        f"N52_magnet_{side_label}_{pose_label} vs {check_name}: vol={vol_mm3:.4f} mm^3"
                    )

            # Two-stage L-path magnet insertion: (1) straight -Z lift behind intact lower rear Class-A wall,
            # then (2) horizontal +Y slide into seated tongue pocket above Z = magnet_upper_pocket_z_min_mm.
            lift_y_front = min(y_front, -spec.magnet_lower_wall_thickness_mm - 0.05)
            sweep_stem = _prism_xy(
                magnet_x - magnet_radius,
                lift_y_front - spec.magnet_thickness_mm,
                magnet_x + magnet_radius,
                lift_y_front,
                spec.z_diffuser_top_mm,
                spec.magnet_center_z_mm,
            )
            slide_span = (
                b3d.Pos(magnet_x, lift_y_front - spec.magnet_thickness_mm, spec.magnet_center_z_mm)
                * b3d.Rot(-90, 0, 0)
                * b3d.Cylinder(
                    radius=magnet_radius,
                    height=(y_front - lift_y_front) + spec.magnet_thickness_mm,
                    align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
                )
            )
            sweep_solid = (sweep_stem + slide_span).clean()
            for check_name in ("OWO-PAD-SHL-001", "OWO-PAD-COUPON-001"):
                if check_name not in solids:
                    continue
                vol_sweep = _shape_volume_mm3(sweep_solid.intersect(solids[check_name]))
                if vol_sweep > INTERFERENCE_VOLUME_EPS_MM3:
                    interferences.append(
                        f"N52_vertical_dropin_{side_label}_{pose_label} vs {check_name}: vol={vol_sweep:.4f} mm^3"
                    )

    # Verify solid aluminum wall bridge between rear USB-C overmold arch and left blind magnet pocket (zero breakthrough)
    # plus 100% intact 0.50 mm aluminum front tongue skin in front of both magnets.
    shell = solids.get("OWO-PAD-SHL-001")
    if shell is not None:
        arch_right_x = spec.rear_usbc_center_x_mm + 0.5 * spec.rear_usbc_overmold_width_mm
        mag_left_x = -(spec.magnet_center_x_mm + spec.magnet_channel_dogbone_half_extent_x_mm)
        if mag_left_x <= arch_right_x:
            interferences.append(
                f"OWO-PAD-SHL-001 USB-C overmold arch ({arch_right_x:.2f}) breaches left magnet pocket ({mag_left_x:.2f})"
            )
        else:
            wall_probe = _prism_xy(
                arch_right_x,
                -spec.rear_usbc_overmold_depth_y_mm,
                mag_left_x,
                0.0,
                spec.z_diffuser_top_mm,
                spec.rear_usbc_overmold_top_z_mm,
            )
            expected_wall_vol = (
                (mag_left_x - arch_right_x)
                * spec.rear_usbc_overmold_depth_y_mm
                * (spec.rear_usbc_overmold_top_z_mm - spec.z_diffuser_top_mm)
            )
            actual_wall_vol = _shape_volume_mm3(shell.intersect(wall_probe))
            if abs(actual_wall_vol - expected_wall_vol) > 1e-2:
                interferences.append(
                    f"OWO-PAD-SHL-001 USB-C-to-magnet wall breach: solid={actual_wall_vol:.4f} vs expected={expected_wall_vol:.4f} mm^3"
                )
        for side_label, magnet_x in (("left", -spec.magnet_center_x_mm), ("right", spec.magnet_center_x_mm)):
            skin_probe = _prism_xy(
                magnet_x - 0.5 * spec.magnet_channel_width_mm,
                spec.magnet_front_y_mm,
                magnet_x + 0.5 * spec.magnet_channel_width_mm,
                spec.tongue_protrusion_y_mm,
                spec.magnet_center_z_mm - magnet_radius,
                spec.magnet_center_z_mm + magnet_radius,
            )
            expected_skin_vol = spec.magnet_channel_width_mm * spec.magnet_skin_thickness_mm * spec.magnet_diameter_mm
            actual_skin_vol = _shape_volume_mm3(shell.intersect(skin_probe))
            if abs(actual_skin_vol - expected_skin_vol) > 1e-2:
                interferences.append(
                    f"OWO-PAD-SHL-001 {side_label} 0.50 mm magnet front skin compromised: {actual_skin_vol:.4f} vs {expected_skin_vol:.4f} mm^3"
                )
            # Verify intact Y=0.00 rear Class-A wall below tongue (Z in [z_diffuser_top_mm, tongue_z_min_mm])
            lower_wall_probe_depth = spec.magnet_lower_wall_thickness_mm - 0.05
            half_span_x = spec.magnet_channel_dogbone_half_extent_x_mm
            lower_wall_probe = _prism_xy(
                magnet_x - half_span_x,
                -lower_wall_probe_depth,
                magnet_x + half_span_x,
                0.0,
                spec.z_diffuser_top_mm,
                spec.tongue_z_min_mm,
            )
            expected_lower_vol = (
                (2.0 * half_span_x)
                * lower_wall_probe_depth
                * (spec.tongue_z_min_mm - spec.z_diffuser_top_mm)
            )
            actual_lower_vol = _shape_volume_mm3(shell.intersect(lower_wall_probe))
            if abs(actual_lower_vol - expected_lower_vol) > 1e-2:
                interferences.append(
                    f"OWO-PAD-SHL-001 {side_label} rear Class-A wall below tongue breached: {actual_lower_vol:.4f} vs {expected_lower_vol:.4f} mm^3"
                )

    # Verify 0.0000 mm^3 OpenCASCADE B-Rep interference against PCB (Z=7.30..8.90) & notched switch plate STEP (Z=12.40..13.90) (#133)
    pcb_solid = _prism_xy(
        spec.pcb_origin_world_x_mm,
        spec.pcb_origin_world_y_mm,
        spec.pcb_origin_world_x_mm + 72.00,
        spec.pcb_origin_world_y_mm + 34.50,
        spec.pcb_z_bottom_mm,
        spec.pcb_z_top_mm,
        1.50,
    )
    for check_name in production_names:
        vol_pcb = _shape_volume_mm3(pcb_solid.intersect(solids[check_name]))
        if vol_pcb > INTERFERENCE_VOLUME_EPS_MM3:
            interferences.append(f"OwO-Pad-2x1_PCB vs {check_name}: vol={vol_pcb:.4f} mm^3")

    if not DEFAULT_PLATE_STEP_PATH.is_file():
        interferences.append(f"Missing switch plate STEP for B-Rep interference check: {DEFAULT_PLATE_STEP_PATH}")
    else:
        plate_step = b3d.Pos(
            spec.switch_plate_origin_world_x_mm,
            spec.switch_plate_origin_world_y_mm,
            spec.switch_plate_z_bottom_mm,
        ) * b3d.import_step(str(DEFAULT_PLATE_STEP_PATH))
        for check_name in production_names:
            vol_plate = _shape_volume_mm3(plate_step.intersect(solids[check_name]))
            if vol_plate > INTERFERENCE_VOLUME_EPS_MM3:
                interferences.append(f"OwO-Pad-Switch-Plate-1p5mm vs {check_name}: vol={vol_plate:.4f} mm^3")

    return interferences


# ---------------------------------------------------------------------------
# Automated 2D Multi-View CNC Drawing PDF & Preview PNG Generator
# ---------------------------------------------------------------------------


def _edges_to_svg_paths(edges: Any, scale: float, tx: float, ty: float, flip_y: bool = True) -> list[str]:
    """Convert projected 2D build123d edges into compact SVG `<path d='...'/>` strings."""
    paths: list[str] = []
    for edge in edges:
        edge_len = float(edge.length)
        if edge_len < 1e-4:
            continue
        geom_type = edge.geom_type
        if geom_type == "LINE":
            start_pt = edge.start_point()
            end_pt = edge.end_point()
            points = [start_pt, end_pt]
        else:
            sample_count = max(12, min(48, int(math.ceil(edge_len * 2.5))))
            points = [edge.position_at(step / sample_count) for step in range(sample_count + 1)]
        coords = []
        for point in points:
            sx = tx + point.X * scale
            sy = ty + (-point.Y if flip_y else point.Y) * scale
            coords.append(f"{sx:.2f},{sy:.2f}")
        paths.append("M " + " L ".join(coords))
    return paths


def _render_view_group(
    shape: Any,
    view_direction: tuple[float, float, float],
    up_vec: tuple[float, float, float],
    box_x: float,
    box_y: float,
    box_w: float,
    box_h: float,
    title: str,
    stroke_color: str = "#111827",
    hidden_color: str = "#9CA3AF",
    title_font_size: float = 3.2,
) -> str:
    """Project `shape` orthographically along `view_direction` into a scaled SVG `<g>`."""
    bbox = shape.bounding_box()
    center = (
        0.5 * (float(bbox.min.X) + float(bbox.max.X)),
        0.5 * (float(bbox.min.Y) + float(bbox.max.Y)),
        0.5 * (float(bbox.min.Z) + float(bbox.max.Z)),
    )
    dir_len = math.sqrt(sum(component * component for component in view_direction))
    origin = tuple(center[idx] + (view_direction[idx] / dir_len) * 1000.0 for idx in range(3))
    visible_edges, hidden_edges = shape.project_to_viewport(origin, viewport_up=up_vec, look_at=center)
    all_edges = list(visible_edges) + list(hidden_edges)
    if not all_edges:
        return ""
    min_x = min(edge.bounding_box().min.X for edge in all_edges)
    max_x = max(edge.bounding_box().max.X for edge in all_edges)
    min_y = min(edge.bounding_box().min.Y for edge in all_edges)
    max_y = max(edge.bounding_box().max.Y for edge in all_edges)
    span_x = max(max_x - min_x, 1e-3)
    span_y = max(max_y - min_y, 1e-3)
    padding = 8.0
    scale = min((box_w - 2.0 * padding) / span_x, (box_h - 2.0 * padding - 7.0) / span_y)
    mid_x = 0.5 * (min_x + max_x)
    mid_y = 0.5 * (min_y + max_y)
    tx = box_x + 0.5 * box_w - mid_x * scale
    ty = box_y + 0.5 * (box_h - 6.0) + mid_y * scale

    hidden_paths = _edges_to_svg_paths(hidden_edges, scale, tx, ty)
    visible_paths = _edges_to_svg_paths(visible_edges, scale, tx, ty)

    lines = [
        f'  <g id="{html.escape(title.replace(" ", "_"))}">',
        f'    <rect x="{box_x:.2f}" y="{box_y:.2f}" width="{box_w:.2f}" height="{box_h:.2f}" fill="#FFFFFF" stroke="#E5E7EB" stroke-width="0.25"/>',
        f'    <text x="{box_x + 3.0:.2f}" y="{box_y + box_h - 2.5:.2f}" font-family="Helvetica,Arial,sans-serif" font-size="{title_font_size:.2f}" font-weight="bold" fill="#374151">{html.escape(title)} (Scale {scale:.2f}:1)</text>',
    ]
    if hidden_paths:
        lines.append(
            f'    <path d="{" ".join(hidden_paths)}" fill="none" stroke="{hidden_color}" stroke-width="0.16" stroke-dasharray="1.2,0.9" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    if visible_paths:
        lines.append(
            f'    <path d="{" ".join(visible_paths)}" fill="none" stroke="{stroke_color}" stroke-width="0.30" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    lines.append("  </g>")
    return "\n".join(lines)


def _drawing_callouts_for_part(part_num: str, spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC) -> dict[str, Any]:
    """Return explicit PCBWay CNC/sheet-metal engineering callouts, datums & tolerances for each Pad part."""
    bolt_x_abs = abs(spec.keeper_bolt_xy_mm[0][0])
    bolt_y_val = spec.keeper_bolt_xy_mm[0][1]
    keeper_height_mm = spec.keeper_z_max_mm - spec.keeper_z_min_mm
    hole_oml_mm = round(spec.keeper_y_max_mm - bolt_y_val, 4)
    pogo_cutout_h_mm = spec.pogo_cutout_z_max_mm - spec.pogo_cutout_z_min_mm
    h1_h4_drill_depth_mm = spec.shell_m2_thread_top_z_mm - spec.shell_m2_boss_z_min_mm
    foot_depth_z_mm = spec.brass_foot_pocket_floor_z_mm - spec.z_brass_bottom_mm
    brass_floor_thickness_mm = spec.brass_pocket_floor_z_mm - spec.brass_foot_pocket_floor_z_mm
    rabbet_floor_z_mm = spec.z_brass_top_mm - spec.diffuser_rabbet_height_mm
    hole_x_abs = abs(spec.mounting_holes_world_xy_mm[0][0])
    hole_ys = sorted({hy for _hx, hy in spec.mounting_holes_world_xy_mm})
    csk_radius_mm = 0.5 * spec.brass_csk_top_diam_mm
    csk_clear_x_mm = min(
        0.5 * spec.brass_foot_pocket_width_mm - (abs(hx) + csk_radius_mm)
        for hx, _hy in spec.mounting_holes_world_xy_mm
    )
    csk_clear_y_mm = min(
        min(
            (hy - csk_radius_mm) - (spec.center_y_mm - 0.5 * spec.brass_foot_pocket_depth_mm),
            (spec.center_y_mm + 0.5 * spec.brass_foot_pocket_depth_mm) - (hy + csk_radius_mm),
        )
        for _hx, hy in spec.mounting_holes_world_xy_mm
    )
    diffuser_slip_mm = 0.5 * (spec.diffuser_rabbet_width_mm - spec.diffuser_lip_width_mm)

    if part_num == "OWO-PAD-SHL-001":
        return {
            "material_short": "6061-T6 Aluminum (3-Axis CNC)",
            "finish_short": "#120-#150 Bead Blast + Type II Matte Black (batch w/ V3)",
            "datum_summary": (
                f"DATUM A: Bottom Diffuser Seat Z={spec.z_diffuser_top_mm:.2f} (Flatness 0.03) | "
                "DATUM B: Rear Dock Face Y=0.00 | DATUM C: Centerplane X=0.00"
            ),
            "callouts": [
                f"ENVELOPE: {spec.body_width_mm:.2f} x {spec.body_depth_mm:.2f} x {spec.body_height_mm - spec.z_diffuser_top_mm:.2f} mm (Z={spec.z_diffuser_top_mm:.2f}..{spec.body_height_mm:.2f}, R{spec.outer_corner_radius_mm:.2f} corners, C{spec.top_exterior_chamfer_mm:.2f} top).",
                f"DATUM A (Z={spec.z_diffuser_top_mm:.2f}): Flatness 0.03 mm. DATUM B (Y=0.00): Perp 0.03 | A. General Tol: ISO 2768-m.",
                f"H1-H4 THREADS: 4x M2.0x0.4-6H at X=+/-{hole_x_abs:.2f}, Y={hole_ys[0]:.2f}/{hole_ys[-1]:.2f} (Ø{spec.shell_m2_tap_drill_mm:.2f} tap drill x {h1_h4_drill_depth_mm:.2f} deep from Z={spec.shell_m2_boss_z_min_mm:.2f} to Z={spec.shell_m2_thread_top_z_mm:.2f}).",
                f"KEEPER BOSSES: 2x M2.0x0.4-6H at X=+/-{bolt_x_abs:.2f}, Y={bolt_y_val:.2f} (Ø{spec.keeper_boss_od_mm:.2f} OD, Z={spec.keeper_boss_z_min_mm:.2f}..{spec.shell_cavity_ceiling_z_mm:.2f}). Mask/chase 6H.",
                f"REAR TONGUE: {spec.tongue_width_mm:.2f} +0.00/-0.05 x {spec.tongue_height_mm:.2f} +0.00/-0.05 x {spec.tongue_protrusion_y_mm:.2f} +0.00/-0.05 (R{spec.tongue_corner_radius_mm:.2f}, Z={spec.tongue_z_min_mm:.2f}..{spec.tongue_z_max_mm:.2f}).",
                f"POGO CUTOUT: {spec.pogo_cutout_width_mm:.2f} x {pogo_cutout_h_mm:.2f} +/-0.05 (Z={spec.pogo_cutout_z_min_mm:.2f}..{spec.pogo_cutout_z_max_mm:.2f}, Z_pogo={spec.pogo_contact_center_z_mm:.2f}, R{spec.pogo_cutout_corner_radius_mm:.2f}); notch +/-{spec.tongue_notch_half_x_mm:.2f}.",
                f"REAR USB-C: X={spec.rear_usbc_center_x_mm:.2f} +/-0.05, Z={spec.rear_usbc_center_z_mm:.2f} +/-0.05 ({spec.rear_usbc_inner_width_mm:.2f}x{spec.rear_usbc_inner_height_mm:.2f} inner; {spec.rear_usbc_overmold_width_mm:.2f}xZ{spec.rear_usbc_overmold_top_z_mm:.2f} R{spec.rear_usbc_overmold_top_radius_mm:.2f} x {spec.rear_usbc_overmold_depth_y_mm:.2f} arch).",
                f"KEY WELL: {spec.key_well_width_mm:.2f} +/-0.05 x {spec.key_well_depth_mm:.2f} +/-0.05 (R{spec.key_well_corner_radius_mm:.2f}, C{spec.key_well_chamfer_mm:.2f}) centered at Y={spec.key_row_y_mm:.2f}.",
                f"MAGNET POCKETS: 2x X=+/-{spec.magnet_center_x_mm:.2f}, W={spec.magnet_channel_width_mm:.2f} +0.05/-0.00, skin {spec.magnet_skin_thickness_mm:.2f} +/-0.05, R{spec.magnet_channel_corner_radius_mm:.2f} CNC dogbone.",
                f"PCB X-DATUM RIBS: X=+/-{spec.shell_pcb_datum_pad_half_x_mm:.2f} +/-0.04 (Z={spec.shell_pcb_datum_pad_z_min_mm:.2f}..{spec.shell_pcb_datum_pad_z_max_mm:.2f}). Rabbet: {spec.diffuser_rabbet_width_mm:.2f}x{spec.diffuser_rabbet_depth_mm:.2f}x{spec.diffuser_rabbet_height_mm:.2f}.",
                "COSMETIC: #120-#150 Bead Blast + Type II Matte Black Anodize (SAME batch as OWO-V3-SHL-001). Rack in blind M2 bosses only.",
                f"ESD MASK (H3): Mask/keep bare conductive Al (NO anodize) on H3 boss face Z={spec.shell_m2_boss_z_min_mm:.2f} & M2.0-6H thread at (-{hole_x_abs:.2f},{hole_ys[-1]:.2f}).",
            ],
            "view_tags": (
                f"{spec.body_width_mm:.2f} x {spec.body_depth_mm:.2f} | Key Well {spec.key_well_width_mm:.2f}x{spec.key_well_depth_mm:.2f}",
                f"Tongue {spec.tongue_width_mm:.2f} | Pogo {spec.pogo_cutout_width_mm:.2f} | USB-C X={spec.rear_usbc_center_x_mm:.2f}",
                f"Z={spec.z_diffuser_top_mm:.2f}..{spec.body_height_mm:.2f} | Datum A Z={spec.z_diffuser_top_mm:.2f}",
                "4x M2.0x0.4-6H (H1-H4) + 2x M2.0x0.4-6H Keeper",
            ),
        }

    if part_num == "OWO-PAD-BAS-001":
        return {
            "material_short": "C36000 Free-Machining Brass (3-Axis CNC)",
            "finish_short": "#120 Glass Bead Blast + Matte Clear Anti-Tarnish Lacquer",
            "datum_summary": (
                f"DATUM A: Top Diffuser Seat Z={spec.z_brass_top_mm:.2f} (Parallelism 0.025 | A) | "
                "DATUM B: Rear Face Y=0.00 | DATUM C: Centerplane X=0.00"
            ),
            "callouts": [
                f"ENVELOPE: {spec.body_width_mm:.2f} x {spec.body_depth_mm:.2f} mm, skirt H={spec.z_brass_top_mm - spec.z_brass_bottom_mm:.2f} +/-0.03 (Z={spec.z_brass_bottom_mm:.2f}..{spec.z_brass_top_mm:.2f}), R{spec.outer_corner_radius_mm:.2f} corners.",
                f"DATUM A (Z={spec.z_brass_top_mm:.2f}): Flatness 0.025 mm; Parallelism 0.025 | A to Z={spec.z_brass_bottom_mm:.2f}. DATUM B: Y=0.00. Tol: ISO 2768-m.",
                f"FOOT POCKET (-Z): {spec.brass_foot_pocket_width_mm:.2f} x {spec.brass_foot_pocket_depth_mm:.2f} x {foot_depth_z_mm:.2f} +/-0.03 (Z={spec.z_brass_bottom_mm:.2f}..{spec.brass_foot_pocket_floor_z_mm:.2f}, R{spec.brass_foot_pocket_corner_radius_mm:.2f}).",
                f"SHARP FOOT RIM: Chamfer C{spec.bottom_brass_chamfer_mm:.2f} on exterior perimeter ONLY; keep inner foot pocket rim sharp ({foot_depth_z_mm:.2f} mm lip).",
                f"H1-H4 HOLES & CSK: 4x Ø{spec.brass_screw_through_diam_mm:.2f} THRU, CSK Ø{spec.brass_csk_top_diam_mm:.2f} x 90° from Z={spec.brass_foot_pocket_floor_z_mm:.2f} at X=+/-{hole_x_abs:.2f}, Y={hole_ys[0]:.2f}/{hole_ys[-1]:.2f} (+/-0.03).",
                f"CSK CLEARANCE: +{csk_clear_x_mm:.2f} mm X / +{csk_clear_y_mm:.2f} mm Y solid brass floor margin to foot pocket wall (zero feather-edge).",
                f"INTEGRAL STANDOFFS: 4x Ø{spec.brass_standoff_od_mm:.2f} OD at H1-H4 to Z={spec.pcb_z_bottom_mm:.2f} +/-0.03 (webbed to X=+/-{0.5 * spec.diffuser_inner_width_mm:.2f} wall Z={spec.brass_pocket_floor_z_mm:.2f}..{rabbet_floor_z_mm:.2f}).",
                f"INTERIOR FLOOR: Z={spec.brass_pocket_floor_z_mm:.2f} +/-0.05 ({brass_floor_thickness_mm:.2f} mm solid floor thickness); inner pocket {spec.diffuser_inner_width_mm:.2f} x {spec.diffuser_inner_depth_mm:.2f} (R{spec.shell_cavity_corner_radius_mm:.2f}).",
                f"DIFFUSER RABBET: {spec.diffuser_rabbet_width_mm:.2f} x {spec.diffuser_rabbet_depth_mm:.2f} x {spec.diffuser_rabbet_height_mm:.2f} +/-0.03 (floor Z={rabbet_floor_z_mm:.2f}).",
                "FINISH: C36000 Free-Machining Brass, #120 Glass Bead Blast + Matte Clear Anti-Tarnish Lacquer.",
                f"ESD MASK (H3): Mask/keep bare conductive brass (NO lacquer) on H3 standoff face Z={spec.pcb_z_bottom_mm:.2f} & thru/CSK bore at (-{hole_x_abs:.2f},{hole_ys[-1]:.2f}).",
            ],
            "view_tags": (
                f"{spec.body_width_mm:.2f} x {spec.body_depth_mm:.2f} | Foot Pocket {spec.brass_foot_pocket_width_mm:.2f}x{spec.brass_foot_pocket_depth_mm:.2f}",
                f"Skirt {spec.z_brass_top_mm - spec.z_brass_bottom_mm:.2f} +/-0.03 | Standoffs Z={spec.pcb_z_bottom_mm:.2f} +/-0.03",
                f"Datum A Z={spec.z_brass_top_mm:.2f} | Floor Z={spec.brass_pocket_floor_z_mm:.2f}",
                f"4x Ø{spec.brass_screw_through_diam_mm:.2f} THRU, CSK Ø{spec.brass_csk_top_diam_mm:.2f}x90°",
            ),
        }

    if part_num == "OWO-PAD-DIF-001":
        stackups = compute_tolerance_stackups(spec)
        return {
            "material_short": "Smoky-Grey Translucent Polycarbonate (3-Axis CNC)",
            "finish_short": "Fine CNC + #220 Matte Bead Frost (NO gloss vapor-polish)",
            "datum_summary": (
                f"DATUM A: Bottom Seat Z={spec.z_diffuser_bottom_mm:.2f} (Parallelism 0.03 | A) | "
                f"DATUM B: Rear Face Y=-{spec.diffuser_inset_mm:.2f} | DATUM C: Centerplane X=0.00"
            ),
            "callouts": [
                f"MACHINED BODY: H={spec.diffuser_body_height_mm:.2f} +/-{PLINTH_DIFFUSER_PC_TOL_MM:.2f} (Z={spec.z_diffuser_bottom_mm:.2f}..{spec.diffuser_body_top_z_mm:.2f}, +{spec.diffuser_axial_float_clearance_mm:.2f} float below 4x Brass Z-stops @ Z={spec.z_diffuser_top_mm + spec.diffuser_rabbet_height_mm:.2f}).",
                f"DATUM A (Z={spec.z_diffuser_bottom_mm:.2f}): Flatness 0.03 mm. General Tol: ISO 2768-c. Realistic COTS step +/-{stackups['plinth_z6p7_relative_rss_mm']:.3f} mm RSS vs Terminal.",
                f"OUTER PERIMETER: {spec.diffuser_outer_width_mm:.2f} x {spec.diffuser_outer_depth_mm:.2f} +/-0.08 ({spec.diffuser_inset_mm:.2f} mm inset, R{spec.diffuser_outer_corner_radius_mm:.2f} corners).",
                f"LOCATING LIPS (+/-Z): {spec.diffuser_lip_width_mm:.2f} x {spec.diffuser_lip_depth_mm:.2f} x {spec.diffuser_lip_height_mm:.2f} +/-0.05 ({diffuser_slip_mm:.2f} mm/side slip) + 4x inner Z-stop relief notches (>=1.05 mm PC wall).",
                f"INNER OPTICAL WINDOW: {spec.diffuser_inner_width_mm:.2f} x {spec.diffuser_inner_depth_mm:.2f} +/-0.08 (R{spec.diffuser_inner_corner_radius_mm:.2f} corners).",
                f"MAGNET-STOP RISERS: 2x integral at X=+/-{spec.magnet_center_x_mm:.2f}, W={spec.diffuser_magnet_stop_width_mm:.2f} +/-0.05, Y=[{spec.diffuser_magnet_stop_y_min_mm:.2f}, {spec.diffuser_magnet_stop_y_max_mm:.2f}], Z={spec.diffuser_body_top_z_mm:.2f}..{spec.diffuser_magnet_stop_z_max_mm:.2f}.",
                "ESC & COOLANT BAN: NO anaerobic threadlockers (Loctite/CA) or oil/ester CNC coolants; use PC-compatible water-soluble coolant or air-mist.",
                f"ANNEAL & MASK: Mandatory 120 C x 2 hr post-CNC stress-relief anneal; MASK Z={spec.z_diffuser_bottom_mm:.2f} & Z={spec.diffuser_body_top_z_mm:.2f} mating faces before #220 bead frost. DO NOT vapor-polish!",
            ],
            "view_tags": (
                f"Outer {spec.diffuser_outer_width_mm:.2f}x{spec.diffuser_outer_depth_mm:.2f} | Window {spec.diffuser_inner_width_mm:.2f}x{spec.diffuser_inner_depth_mm:.2f}",
                f"Body {spec.diffuser_body_height_mm:.2f} +/-{PLINTH_DIFFUSER_PC_TOL_MM:.2f} (+{spec.diffuser_axial_float_clearance_mm:.2f} float) | Risers Z={spec.diffuser_magnet_stop_z_max_mm:.2f}",
                f"Datum A Z={spec.z_diffuser_bottom_mm:.2f} | Lip {spec.diffuser_lip_height_mm:.2f} mm",
                "2x Magnet-Stop Risers + 4x Z-Stop Reliefs",
            ),
        }

    if part_num == "OWO-MAG-001":
        return {
            "material_short": f"{spec.keeper_thickness_mm:.2f} mm AISI 1018 CRS (Alt: 430 SS; NEVER 304/316!)",
            "finish_short": "5-10 um Electroless Nickel Plating (Deburr all laser edges)",
            "datum_summary": (
                "LOCAL OML DATUMS — DATUM A: Bottom Flange Face | "
                "DATUM B: Outer Bend OML Face | DATUM C: Symmetry Plane X=0.00"
            ),
            "callouts": [
                f"MATERIAL: {spec.keeper_thickness_mm:.2f} mm AISI 1018 Cold-Rolled Steel + 5-10 um Electroless Nickel (Alt: 430 Ferritic SS).",
                "CRITICAL RULE: NEVER substitute 304/316 Austenitic SS (non-magnetic, 0% flux boost!).",
                f"VERTICAL PLATE: {spec.keeper_width_mm:.2f} +/-0.05 x {keeper_height_mm:.2f} +/-0.05 mm ({spec.keeper_thickness_mm:.2f} mm thick).",
                f"HORIZONTAL L-FLANGE: {spec.keeper_flange_depth_y_mm:.2f} +/-0.05 mm from OML; true R{spec.keeper_inner_bend_radius_mm:.2f} inner bend (90° +/-0.5°, K={spec.keeper_k_factor:.2f}).",
                f"MOUNTING HOLES: 2x Ø{spec.keeper_bolt_hole_diam_mm:.2f} +/-0.05 THRU at X=+/-{bolt_x_abs:.2f} +/-0.05, {hole_oml_mm:.2f} +/-0.05 mm from OML bend face.",
                f"POGO U-NOTCH: {spec.keeper_pogo_notch_width_mm:.2f} +/-0.05 W x {spec.keeper_pogo_notch_z_max_mm - spec.keeper_z_min_mm:.2f} +/-0.05 H (R{spec.keeper_pogo_notch_corner_radius_mm:.2f} inner corners).",
                "FLAT PATTERN: Use pcbway/05-steel-keeper/OWO-MAG-001-flat.dxf + DRAWING-NOTES.txt (shared Terminal/Pad SKU).",
                "GENERAL TOL: ISO 2768-m | Deburr all laser edges cleanly prior to electroless nickel plating.",
            ],
            "view_tags": (
                f"W={spec.keeper_width_mm:.2f} | Flange={spec.keeper_flange_depth_y_mm:.2f} | 2x Ø{spec.keeper_bolt_hole_diam_mm:.2f}",
                f"H={keeper_height_mm:.2f} | U-Notch {spec.keeper_pogo_notch_width_mm:.2f}x{spec.keeper_pogo_notch_z_max_mm - spec.keeper_z_min_mm:.2f}",
                f"t={spec.keeper_thickness_mm:.2f} | R{spec.keeper_inner_bend_radius_mm:.2f} Bend | Hole {hole_oml_mm:.2f} OML",
                f"AISI 1018 CRS + ENP | K={spec.keeper_k_factor:.2f}",
            ),
        }

    if part_num == "OWO-PAD-COUPON-001":
        return {
            "material_short": "HP PA12 Nylon (MJF Dyed Black) or CNC 6061-T6 Sample",
            "finish_short": "As-sintered MJF Dyed Black / Raw CNC Bench Sample",
            "datum_summary": (
                f"DATUM A: Bottom Bench Plane Z={spec.coupon_z_min_mm:.2f} (Flatness 0.03) | "
                "DATUM B: Rear Dock Face Y=0.00 | DATUM C: Centerplane X=0.00"
            ),
            "callouts": [
                f"ENVELOPE: {spec.coupon_width_mm:.2f} x {spec.coupon_depth_mm:.2f} x {spec.coupon_height_mm:.2f} mm (Z={spec.coupon_z_min_mm:.2f}..{spec.coupon_z_max_mm:.2f}, matches OWO-V3-COUPON-001).",
                f"DATUM A (Z={spec.coupon_z_min_mm:.2f}): Flatness 0.03 mm. DATUM B: Rear Dock Face Y=0.00. Tol: ISO 2768-c / MJF +/-0.15.",
                f"REAR TONGUE: {spec.tongue_width_mm:.2f} +0.00/-0.05 x {spec.tongue_height_mm:.2f} +0.00/-0.05 x {spec.tongue_protrusion_y_mm:.2f} +0.00/-0.05 (R{spec.tongue_corner_radius_mm:.2f}).",
                f"POGO CUTOUT: {spec.pogo_cutout_width_mm:.2f} x {pogo_cutout_h_mm:.2f} +/-0.05 (Z={spec.pogo_cutout_z_min_mm:.2f}..{spec.pogo_cutout_z_max_mm:.2f}, Z_pogo={spec.pogo_contact_center_z_mm:.2f}, R{spec.pogo_cutout_corner_radius_mm:.2f}).",
                f"MAGNET POCKETS: 2x X=+/-{spec.magnet_center_x_mm:.2f}, Z={spec.magnet_center_z_mm:.2f} (Ø{spec.magnet_diameter_mm:.1f}x{spec.magnet_thickness_mm:.1f} N52, {spec.magnet_skin_thickness_mm:.2f} +/-0.05 skin).",
                f"KEEPER BOSSES: 2x M2.0x0.4-6H at X=+/-{bolt_x_abs:.2f}, Y={bolt_y_val:.2f} (Ø{spec.keeper_boss_od_mm:.2f} OD).",
                f"PULL-GAUGE HOLE: 1x Ø{spec.coupon_pull_hole_diam_mm:.2f} +/-0.05 THRU centered on top tab for Gate 1 #22 pull force test.",
                "PROCESS: HP MJF PA12 Nylon (Dyed Black) or CNC 6061-T6 bench test sample prior to Gate 1 release.",
            ],
            "view_tags": (
                f"{spec.coupon_width_mm:.2f} x {spec.coupon_depth_mm:.2f} | Pull Hole Ø{spec.coupon_pull_hole_diam_mm:.2f}",
                f"Tongue {spec.tongue_width_mm:.2f} | Pogo {spec.pogo_cutout_width_mm:.2f}x{pogo_cutout_h_mm:.2f}",
                f"Z={spec.coupon_z_min_mm:.2f}..{spec.coupon_z_max_mm:.2f} | Datum A Z={spec.coupon_z_min_mm:.2f}",
                "Gate 1 #22 Bench Dock Test Coupon",
            ),
        }

    raise ValueError(f"Unknown OwO Pad part number for 2D drawing callouts: {part_num!r}")


def build_part_drawing_svg(
    solid: Any,
    part_meta: dict[str, Any],
    mass_g: float,
    spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC,
) -> str:
    """Build an A4-landscape 2D CNC engineering drawing SVG with 4 views, callout panel, datums & title block."""
    bbox = solid.bounding_box()
    dx = bbox.max.X - bbox.min.X
    dy = bbox.max.Y - bbox.min.Y
    dz = bbox.max.Z - bbox.min.Z
    part_num = part_meta["part_number"]
    part_name = part_meta["name"]
    tol_grade = part_meta["tolerance_grade"]
    callout_spec = _drawing_callouts_for_part(part_num, spec)
    view_tags = callout_spec["view_tags"]

    # 2x2 orthographic/isometric views on left (X=9..195, Y=17..201), callout panel + title block on right (X=198..288)
    views = [
        _render_view_group(
            solid, (0.0, 0.0, 200.0), (0.0, 1.0, 0.0), 9.0, 17.0, 91.5, 90.0, f"TOP (+Z) | {view_tags[0]}", title_font_size=2.05
        ),
        _render_view_group(
            solid, (0.0, 200.0, 0.0), (0.0, 0.0, 1.0), 103.5, 17.0, 91.5, 90.0, f"REAR (+Y) | {view_tags[1]}", title_font_size=2.05
        ),
        _render_view_group(
            solid, (200.0, 0.0, 0.0), (0.0, 0.0, 1.0), 9.0, 110.0, 91.5, 91.0, f"RIGHT (+X) | {view_tags[2]}", title_font_size=2.05
        ),
        _render_view_group(
            solid, (140.0, -140.0, 110.0), (0.0, 0.0, 1.0), 103.5, 110.0, 91.5, 91.0, f"ISO | {view_tags[3]}", title_font_size=2.05
        ),
    ]

    panel_x = 198.0
    panel_w = 90.0
    notes_y = 17.0
    notes_h = 124.0
    title_y = 144.0
    title_h = 57.0

    callout_svg: list[str] = [
        f'  <rect x="{panel_x:.1f}" y="{notes_y:.1f}" width="{panel_w:.1f}" height="{notes_h:.1f}" fill="#F8FAFC" stroke="#111827" stroke-width="0.40"/>',
        f'  <rect x="{panel_x:.1f}" y="{notes_y:.1f}" width="{panel_w:.1f}" height="6.2" fill="#1E293B"/>',
        f'  <text x="{panel_x + 2.2:.1f}" y="{notes_y + 4.2:.1f}" font-family="Helvetica,Arial,sans-serif" font-size="2.6" font-weight="bold" fill="#FFFFFF">CRITICAL DIMENSIONS, DATUMS &amp; FAB NOTES (MM)</text>',
        f'  <rect x="{panel_x + 1.5:.1f}" y="{notes_y + 7.4:.1f}" width="{panel_w - 3.0:.1f}" height="7.4" fill="#EFF6FF" stroke="#1D4ED8" stroke-width="0.25"/>',
    ]
    datum_summary = callout_spec["datum_summary"]
    datum_mid = datum_summary.find(" | DATUM B:")
    if datum_mid != -1:
        datum_line_1 = datum_summary[:datum_mid]
        datum_line_2 = datum_summary[datum_mid + 3 :]
    else:
        datum_line_1 = datum_summary[:64]
        datum_line_2 = datum_summary[64:]
    callout_svg.append(
        f'  <text x="{panel_x + 2.5:.1f}" y="{notes_y + 10.4:.1f}" font-family="Helvetica,Arial,sans-serif" font-size="1.85" font-weight="bold" fill="#1E3A8A">{html.escape(datum_line_1)}</text>'
    )
    callout_svg.append(
        f'  <text x="{panel_x + 2.5:.1f}" y="{notes_y + 13.6:.1f}" font-family="Helvetica,Arial,sans-serif" font-size="1.85" font-weight="bold" fill="#1E3A8A">{html.escape(datum_line_2)}</text>'
    )

    cursor_y = notes_y + 18.8
    max_chars = 66
    for idx, raw_line in enumerate(callout_spec["callouts"], start=1):
        prefix = f"{idx:02d}. "
        words = raw_line.split()
        wrapped: list[str] = []
        current = prefix
        for word in words:
            candidate = f"{current}{word}" if current == prefix else f"{current} {word}"
            if len(candidate) <= max_chars:
                current = candidate
            else:
                wrapped.append(current)
                current = f"    {word}"
        wrapped.append(current)
        for line_i, seg in enumerate(wrapped):
            callout_svg.append(
                f'  <text x="{panel_x + 2.0:.1f}" y="{cursor_y:.2f}" font-family="Helvetica,Arial,sans-serif" font-size="1.85" fill="#0F172A">{html.escape(seg)}</text>'
            )
            cursor_y += 2.75 if line_i < len(wrapped) - 1 else 3.85

    if part_num == "OWO-MAG-001":
        mcad_root = pathlib.Path(__file__).resolve().parent.parent
        if str(mcad_root) not in sys.path:
            sys.path.insert(0, str(mcad_root))
        import keeper_flat_pattern  # noqa: E402

        bolt_x_abs = abs(spec.keeper_bolt_xy_mm[0][0])
        hole_oml_mm = round(spec.keeper_y_max_mm - spec.keeper_bolt_xy_mm[0][1], 4)
        flat = keeper_flat_pattern.compute_keeper_flat_pattern_metrics(
            width_mm=spec.keeper_width_mm,
            height_mm=round(spec.keeper_z_max_mm - spec.keeper_z_min_mm, 4),
            flange_depth_mm=spec.keeper_flange_depth_y_mm,
            thickness_mm=spec.keeper_thickness_mm,
            inner_bend_radius_mm=spec.keeper_inner_bend_radius_mm,
            notch_width_mm=spec.keeper_pogo_notch_width_mm,
            notch_height_mm=round(spec.keeper_pogo_notch_z_max_mm - spec.keeper_z_min_mm, 4),
            notch_corner_radius_mm=spec.keeper_pogo_notch_corner_radius_mm,
            hole_x_offset_mm=bolt_x_abs,
            hole_oml_offset_mm=hole_oml_mm,
            hole_diameter_mm=spec.keeper_bolt_hole_diam_mm,
            k_factor=spec.keeper_k_factor,
        )
        bbox_val = f"W:{dx:.2f} x Flg:{dy:.2f} x H:{dz:.2f} | Flat {flat['width_mm']:.2f}x{flat['flat_length_mm']:.2f} (K={flat['k_factor']:.2f})"
    else:
        bbox_val = f"X:{dx:.2f} [{bbox.min.X:.2f},{bbox.max.X:.2f}] | Y:{dy:.2f} | Z:{dz:.2f} [{bbox.min.Z:.2f},{bbox.max.Z:.2f}]"

    title_rows = (
        ("PART NUMBER / REV", f"{part_num}  —  OwO Pad 2x1 Rev A (PRELIMINARY)"),
        ("DESCRIPTION", part_name),
        ("MATERIAL", callout_spec["material_short"]),
        ("FINISH", callout_spec["finish_short"]),
        ("ENVELOPE (MM)", bbox_val),
        ("MASS / GENERAL TOL", f"Est. {mass_g:.1f} g  |  {tol_grade}  |  Units: mm (3rd-Angle)"),
        ("CAD / LICENSE", "build123d (OCP)  |  CERN-OHL-P-2.0  |  Sheet 1 of 1 (A4)"),
    )
    title_svg: list[str] = [
        f'  <rect x="{panel_x:.1f}" y="{title_y:.1f}" width="{panel_w:.1f}" height="{title_h:.1f}" fill="#FFFFFF" stroke="#111827" stroke-width="0.45"/>',
    ]
    row_h = title_h / len(title_rows)
    for row_idx, (key, val) in enumerate(title_rows):
        ry = title_y + row_idx * row_h
        if row_idx > 0:
            title_svg.append(
                f'  <line x1="{panel_x:.1f}" y1="{ry:.2f}" x2="{panel_x + panel_w:.1f}" y2="{ry:.2f}" stroke="#64748B" stroke-width="0.22"/>'
            )
        title_svg.append(
            f'  <text x="{panel_x + 2.0:.1f}" y="{ry + 2.8:.2f}" font-family="Helvetica,Arial,sans-serif" font-size="1.8" font-weight="bold" fill="#475569">{html.escape(key)}</text>'
        )
        title_svg.append(
            f'  <text x="{panel_x + 2.0:.1f}" y="{ry + 6.2:.2f}" font-family="Helvetica,Arial,sans-serif" font-size="2.15" font-weight="bold" fill="#0F172A">{html.escape(val[:68])}</text>'
        )

    return "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">',
            '  <rect x="0" y="0" width="297" height="210" fill="#F9FAFB"/>',
            '  <rect x="6" y="6" width="285" height="198" fill="#FFFFFF" stroke="#111827" stroke-width="0.6"/>',
            '  <rect x="9" y="8" width="279" height="6.5" fill="#991B1B"/>',
            '  <text x="148.5" y="12.4" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="3.1" font-weight="bold" fill="#FFFFFF">GATE 1 #22 HOLD — PRELIMINARY ENGINEERING DRAWING (DO NOT RELEASE CNC TOOLING BEFORE CALIPER FREEZE)</text>',
            *views,
            *callout_svg,
            *title_svg,
            "</svg>",
        ]
    )


def export_part_drawing_pdf(
    solid: Any,
    part_meta: dict[str, Any],
    mass_g: float,
    pdf_path: pathlib.Path,
    spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC,
) -> pathlib.Path:
    """Generate a 4-view A4-landscape 2D CNC engineering drawing PDF via build123d + cairosvg."""
    cairosvg = _import_cairosvg()
    svg_doc = build_part_drawing_svg(solid, part_meta, mass_g, spec=spec)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    cairosvg.svg2pdf(bytestring=svg_doc.encode("utf-8"), write_to=str(pdf_path))
    if not pdf_path.is_file() or pdf_path.stat().st_size < 1000:
        raise RuntimeError(f"Generated 2D drawing PDF is missing or empty: {pdf_path}")
    return pdf_path


def _export_preview_png(
    shape: Any,
    origin: tuple[float, float, float],
    up_vec: tuple[float, float, float],
    title: str,
    subtitle: str,
    png_path: pathlib.Path,
) -> pathlib.Path:
    """Render a crisp 1280x960 vector-projected preview PNG from a build123d B-Rep shape."""
    cairosvg = _import_cairosvg()

    view_svg = _render_view_group(
        shape,
        origin,
        up_vec,
        12.0,
        22.0,
        296.0,
        204.0,
        subtitle,
        stroke_color="#0F172A",
        hidden_color="#CBD5E1",
    )
    svg_doc = "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="960" viewBox="0 0 320 240">',
            '  <rect x="0" y="0" width="320" height="240" fill="#F8FAFC"/>',
            '  <rect x="0" y="0" width="320" height="17" fill="#0F172A"/>',
            f'  <text x="12" y="11.2" font-family="Helvetica,Arial,sans-serif" font-size="6.0" font-weight="bold" fill="#F8FAFC">{html.escape(title)}</text>',
            '  <text x="308" y="11.2" text-anchor="end" font-family="Helvetica,Arial,sans-serif" font-size="4.2" fill="#94A3B8">build123d / OpenCASCADE OCP (ADR-0014)</text>',
            view_svg,
            "</svg>",
        ]
    )
    png_path.parent.mkdir(parents=True, exist_ok=True)
    cairosvg.svg2png(bytestring=svg_doc.encode("utf-8"), write_to=str(png_path))
    if not png_path.is_file() or png_path.stat().st_size < 1000:
        raise RuntimeError(f"Generated preview PNG is missing or empty: {png_path}")
    return png_path


def _part_signoff_entry(
    part_meta: dict[str, Any],
    solid: Any,
    step_path: pathlib.Path,
    pdf_path: pathlib.Path,
) -> dict[str, Any]:
    """Build a canonical sign-off record with OpenCASCADE volume, mass, bbox, and SHA-256 digests."""
    part_number = part_meta["part_number"]
    volume_cm3 = float(solid.volume) / 1000.0
    mass_g = volume_cm3 * PART_DENSITIES_G_CM3[part_number]
    bbox = solid.bounding_box()
    return {
        "part_number": part_number,
        "name": part_meta["name"],
        "volume_cm3": round(volume_cm3, 4),
        "mass_g": round(mass_g, 2),
        "bbox_mm": {
            "x": [round(float(bbox.min.X), 3), round(float(bbox.max.X), 3)],
            "y": [round(float(bbox.min.Y), 3), round(float(bbox.max.Y), 3)],
            "z": [round(float(bbox.min.Z), 3), round(float(bbox.max.Z), 3)],
        },
        "step_relpath": part_meta["step_relpath"],
        "stl_relpath": part_meta["stl_relpath"],
        "pdf_relpath": part_meta["pdf_relpath"],
        "step_sha256": hashlib.sha256(step_path.read_bytes()).hexdigest(),
        "pdf_sha256": hashlib.sha256(pdf_path.read_bytes()).hexdigest(),
    }


def build_and_export_pad_cad(
    export_dir: pathlib.Path = MCAD_DIR,
    spec: PadMcadSpec = LOCKED_PAD_MCAD_SPEC,
) -> dict[str, Any]:
    """Build all 5 OwO Pad B-Rep solids, verify 0 interferences, and export STEP/STL/PDF/PNG."""
    import build123d as b3d  # type: ignore[import-not-found]

    solids = build_all_pad_solids(spec)
    interferences = analyze_brep_interferences(solids, spec)
    if interferences:
        raise RuntimeError(f"OpenCASCADE B-Rep interference detected: {interferences}")

    catalog = {entry["part_number"]: entry for entry in part_catalog(spec)}
    part_entries: list[dict[str, Any]] = []

    for part_number, solid in solids.items():
        part_meta = catalog[part_number]
        step_path = export_dir / part_meta["step_relpath"]
        stl_path = export_dir / part_meta["stl_relpath"]
        pdf_path = export_dir / part_meta["pdf_relpath"]
        step_path.parent.mkdir(parents=True, exist_ok=True)

        if not b3d.export_step(solid, step_path, timestamp=DETERMINISTIC_STEP_TIMESTAMP):
            raise RuntimeError(f"OpenCASCADE STEP export failed for {part_number}: {step_path}")
        step_text = step_path.read_text(encoding="utf-8", errors="ignore")
        if "MANIFOLD_SOLID_BREP" not in step_text:
            raise RuntimeError(f"Exported STEP {step_path} lacks MANIFOLD_SOLID_BREP")

        if part_number != "OWO-PAD-SHL-001":
            if not b3d.export_stl(solid, stl_path, tolerance=0.01, angular_tolerance=0.1):
                raise RuntimeError(f"OpenCASCADE STL export failed for {part_number}: {stl_path}")

        mass_g = (float(solid.volume) / 1000.0) * PART_DENSITIES_G_CM3[part_number]
        export_part_drawing_pdf(solid, part_meta, mass_g, pdf_path, spec=spec)
        entry = _part_signoff_entry(part_meta, solid, step_path, pdf_path)
        if part_number == "OWO-MAG-001":
            mcad_root = pathlib.Path(__file__).resolve().parent.parent
            if str(mcad_root) not in sys.path:
                sys.path.insert(0, str(mcad_root))
            import keeper_flat_pattern  # noqa: E402

            dxf_path = export_dir / part_meta["dxf_relpath"]
            bolt_x_abs = abs(spec.keeper_bolt_xy_mm[0][0])
            bolt_y_val = spec.keeper_bolt_xy_mm[0][1]
            keeper_flat_pattern.export_keeper_flat_pattern_dxf(
                dxf_path,
                width_mm=spec.keeper_width_mm,
                height_mm=round(spec.keeper_z_max_mm - spec.keeper_z_min_mm, 4),
                flange_depth_mm=spec.keeper_flange_depth_y_mm,
                thickness_mm=spec.keeper_thickness_mm,
                inner_bend_radius_mm=spec.keeper_inner_bend_radius_mm,
                notch_width_mm=spec.keeper_pogo_notch_width_mm,
                notch_height_mm=round(spec.keeper_pogo_notch_z_max_mm - spec.keeper_z_min_mm, 4),
                notch_corner_radius_mm=spec.keeper_pogo_notch_corner_radius_mm,
                hole_x_offset_mm=bolt_x_abs,
                hole_oml_offset_mm=round(spec.keeper_y_max_mm - bolt_y_val, 4),
                hole_diameter_mm=spec.keeper_bolt_hole_diam_mm,
                k_factor=spec.keeper_k_factor,
            )
            entry["dxf_relpath"] = part_meta["dxf_relpath"]
            entry["dxf_sha256"] = hashlib.sha256(dxf_path.read_bytes()).hexdigest()
        part_entries.append(entry)

    # Dedicated HP MJF PA12 prototype shell variant (distinct from CNC 6061-T6 aluminum solid).
    mjf_spec = make_mjf_pad_spec(spec)
    mjf_audit = audit_mjf_dfm(mjf_spec)
    if not mjf_audit["passed"]:
        raise RuntimeError(f"Pad MJF DFM audit failed: {mjf_audit['failures']}")
    mjf_shell_solid = build_shell_mjf_solid(spec)
    if not mjf_shell_solid.is_valid or len(mjf_shell_solid.solids()) != 1:
        raise RuntimeError("OWO-PAD-SHL-001-MJF must be a valid single manifold solid")
    keeper_y_shift = round(mjf_spec.magnet_channel_y_min_mm - spec.magnet_channel_y_min_mm, 4)
    shifted_keeper = solids["OWO-MAG-001"].moved(b3d.Pos(0.0, keeper_y_shift, 0.0))
    for mate_name, mate_solid in (
        ("OWO-PAD-BAS-001", solids["OWO-PAD-BAS-001"]),
        ("OWO-PAD-DIF-001", solids["OWO-PAD-DIF-001"]),
        ("OWO-MAG-001-SHIFTED", shifted_keeper),
    ):
        overlap = _shape_volume_mm3(mjf_shell_solid.intersect(mate_solid))
        if overlap > INTERFERENCE_VOLUME_EPS_MM3:
            raise RuntimeError(f"OWO-PAD-SHL-001-MJF interferes with {mate_name}: {overlap:.4f} mm^3")
    mjf_dir = export_dir / "pcbway" / "05-mjf-prototype"
    mjf_dir.mkdir(parents=True, exist_ok=True)
    mjf_step_path = mjf_dir / "OWO-PAD-SHL-001-MJF.step"
    mjf_stl_path = mjf_dir / "OWO-PAD-SHL-001-MJF.stl"
    mjf_3mf_path = mjf_dir / "OWO-PAD-SHL-001-MJF.3mf"
    if not b3d.export_step(mjf_shell_solid, mjf_step_path, timestamp=DETERMINISTIC_STEP_TIMESTAMP):
        raise RuntimeError(f"OpenCASCADE MJF STEP export failed: {mjf_step_path}")
    if "MANIFOLD_SOLID_BREP" not in mjf_step_path.read_text(encoding="utf-8", errors="ignore"):
        raise RuntimeError(f"Exported MJF STEP lacks MANIFOLD_SOLID_BREP: {mjf_step_path}")
    if not b3d.export_stl(mjf_shell_solid, mjf_stl_path, tolerance=0.01, angular_tolerance=0.1):
        raise RuntimeError(f"OpenCASCADE MJF STL export failed: {mjf_stl_path}")
    mesher = b3d.Mesher()
    mesher.add_shape(
        mjf_shell_solid,
        linear_deflection=0.01,
        angular_deflection=0.1,
        part_number="OWO-PAD-SHL-001-MJF",
    )
    mesher.write(mjf_3mf_path)
    mjf_volume_cm3 = float(mjf_shell_solid.volume) / 1000.0
    mjf_signoff_entry = {
        "part_number": "OWO-PAD-SHL-001-MJF",
        "material": "HP PA12 Nylon (MJF Dyed Black)",
        "volume_cm3": round(mjf_volume_cm3, 4),
        "mass_g": round(mjf_volume_cm3 * PART_DENSITIES_G_CM3["OWO-PAD-COUPON-001"], 2),
        "magnet_gap_delta_per_shell_mm": mjf_audit["magnet_gap_delta_per_shell_mm"],
        "fastener_notes": "Stepped M2x3.0 mm H1-H4 (pilot 3.20 mm Z=9.10..12.10, Ø2.40 mm tip bore Z=12.10..16.50) and M2 keeper brass heat-set inserts (pilot 3.20 mm)",
        "step_relpath": "pcbway/05-mjf-prototype/OWO-PAD-SHL-001-MJF.step",
        "stl_relpath": "pcbway/05-mjf-prototype/OWO-PAD-SHL-001-MJF.stl",
        "threemf_relpath": "pcbway/05-mjf-prototype/OWO-PAD-SHL-001-MJF.3mf",
        "step_sha256": hashlib.sha256(mjf_step_path.read_bytes()).hexdigest(),
        "stl_sha256": hashlib.sha256(mjf_stl_path.read_bytes()).hexdigest(),
        "threemf_sha256": hashlib.sha256(mjf_3mf_path.read_bytes()).hexdigest(),
        "dfm_audit": mjf_audit,
    }

    # Dedicated HP MJF PA12 / 0.12 mm FDM Gate 1 #22 dock test coupon (0.95 mm skin, M2 heat-set, >=0.25 mm/side slip).
    mjf_coupon_solid = build_dock_coupon_mjf_solid(spec)
    if not mjf_coupon_solid.is_valid or len(mjf_coupon_solid.solids()) != 1:
        raise RuntimeError("OWO-PAD-COUPON-001-MJF must be a valid single manifold solid")
    coupon_keeper_overlap = _shape_volume_mm3(mjf_coupon_solid.intersect(shifted_keeper))
    if coupon_keeper_overlap > INTERFERENCE_VOLUME_EPS_MM3:
        raise RuntimeError(
            f"OWO-PAD-COUPON-001-MJF interferes with OWO-MAG-001-SHIFTED: {coupon_keeper_overlap:.4f} mm^3"
        )
    coupon_dir = export_dir / "pcbway" / "06-dock-test-coupon"
    coupon_dir.mkdir(parents=True, exist_ok=True)
    mjf_coupon_step = coupon_dir / "OWO-PAD-COUPON-001-MJF.step"
    mjf_coupon_stl = coupon_dir / "OWO-PAD-COUPON-001-MJF.stl"
    mjf_coupon_3mf = coupon_dir / "OWO-PAD-COUPON-001-MJF.3mf"
    if not b3d.export_step(mjf_coupon_solid, mjf_coupon_step, timestamp=DETERMINISTIC_STEP_TIMESTAMP):
        raise RuntimeError(f"OpenCASCADE MJF coupon STEP export failed: {mjf_coupon_step}")
    if "MANIFOLD_SOLID_BREP" not in mjf_coupon_step.read_text(encoding="utf-8", errors="ignore"):
        raise RuntimeError(f"Exported MJF coupon STEP lacks MANIFOLD_SOLID_BREP: {mjf_coupon_step}")
    if not b3d.export_stl(mjf_coupon_solid, mjf_coupon_stl, tolerance=0.01, angular_tolerance=0.1):
        raise RuntimeError(f"OpenCASCADE MJF coupon STL export failed: {mjf_coupon_stl}")
    coupon_mesher = b3d.Mesher()
    coupon_mesher.add_shape(
        mjf_coupon_solid,
        linear_deflection=0.01,
        angular_deflection=0.1,
        part_number="OWO-PAD-COUPON-001-MJF",
    )
    coupon_mesher.write(mjf_coupon_3mf)
    if not mjf_coupon_3mf.is_file() or mjf_coupon_3mf.stat().st_size == 0:
        raise RuntimeError(f"OpenCASCADE MJF coupon 3MF export failed: {mjf_coupon_3mf}")
    mjf_coupon_volume_cm3 = float(mjf_coupon_solid.volume) / 1000.0
    mjf_coupon_signoff_entry = {
        "part_number": "OWO-PAD-COUPON-001-MJF",
        "material": "HP PA12 Nylon (MJF Dyed Black) or 0.12 mm FDM PLA/PETG",
        "volume_cm3": round(mjf_coupon_volume_cm3, 4),
        "mass_g": round(mjf_coupon_volume_cm3 * PART_DENSITIES_G_CM3["OWO-PAD-COUPON-001"], 2),
        "magnet_skin_thickness_mm": mjf_spec.magnet_skin_thickness_mm,
        "m2_heatset_pilot_mm": mjf_spec.shell_m2_tap_drill_mm,
        "keeper_y_shift_mm": keeper_y_shift,
        "step_relpath": "pcbway/06-dock-test-coupon/OWO-PAD-COUPON-001-MJF.step",
        "stl_relpath": "pcbway/06-dock-test-coupon/OWO-PAD-COUPON-001-MJF.stl",
        "threemf_relpath": "pcbway/06-dock-test-coupon/OWO-PAD-COUPON-001-MJF.3mf",
        "step_sha256": hashlib.sha256(mjf_coupon_step.read_bytes()).hexdigest(),
        "stl_sha256": hashlib.sha256(mjf_coupon_stl.read_bytes()).hexdigest(),
        "threemf_sha256": hashlib.sha256(mjf_coupon_3mf.read_bytes()).hexdigest(),
    }

    assembly_compound = b3d.Compound(
        label="OwO-Pad-2x1-Enclosure-ASM",
        children=[
            solids["OWO-PAD-SHL-001"],
            solids["OWO-PAD-BAS-001"],
            solids["OWO-PAD-DIF-001"],
            solids["OWO-MAG-001"],
        ],
    )
    assembly_step_relpath = "OwO-Pad-2x1-Enclosure-ASM.step"
    assembly_step_path = export_dir / assembly_step_relpath
    if not b3d.export_step(assembly_compound, assembly_step_path, timestamp=DETERMINISTIC_STEP_TIMESTAMP):
        raise RuntimeError(f"OpenCASCADE assembly STEP export failed: {assembly_step_path}")
    if "MANIFOLD_SOLID_BREP" not in assembly_step_path.read_text(encoding="utf-8", errors="ignore"):
        raise RuntimeError(f"Assembly STEP lacks MANIFOLD_SOLID_BREP: {assembly_step_path}")

    renders_dir = export_dir / "renders"
    front_png = renders_dir / "owo-pad-iso-front.png"
    rear_png = renders_dir / "owo-pad-rear-dock.png"
    coupon_png = renders_dir / "owo-pad-dock-coupon.png"
    _export_preview_png(
        assembly_compound,
        (140.0, -140.0, 110.0),
        (0.0, 0.0, 1.0),
        "OwO Pad 2x1 Rev A — Front Isometric Assembly",
        "4-Part CNC Assembly (78.0 x 40.0 x 20.0 mm, Coplanar Plinth Z=4.5-6.7 mm)",
        front_png,
    )
    _export_preview_png(
        assembly_compound,
        (-125.0, 145.0, 80.0),
        (0.0, 0.0, 1.0),
        "OwO Pad 2x1 Rev A — Rear Magnetic Pogo Dock & USB-C",
        f"R{spec.tongue_corner_radius_mm:.2f} Tongue + 5-Pin Pogo (Z={spec.pogo_contact_center_z_mm:.2f}) + Shifted USB-C (X={spec.rear_usbc_center_x_mm:.2f}, Z={spec.rear_usbc_center_z_mm:.2f})",
        rear_png,
    )
    _export_preview_png(
        solids["OWO-PAD-COUPON-001"],
        (110.0, 120.0, 90.0),
        (0.0, 0.0, 1.0),
        "OWO-PAD-COUPON-001 — Gate 1 #22 Bench Dock Test Coupon",
        "50.0 x 20.0 x 22.0 mm (Z=6.70..28.70 mm matching OWO-V3-COUPON-001)",
        coupon_png,
    )

    signoff = {
        "cad_engine": f"build123d {b3d.__version__} (OpenCASCADE OCP)",
        "interference_count": len(interferences),
        "interference_details": interferences,
        "assembly_step_relpath": assembly_step_relpath,
        "assembly_step_sha256": hashlib.sha256(assembly_step_path.read_bytes()).hexdigest(),
        "render_relpaths": [
            "renders/owo-pad-iso-front.png",
            "renders/owo-pad-rear-dock.png",
            "renders/owo-pad-dock-coupon.png",
        ],
        "parts": part_entries,
        "mjf_prototype": mjf_signoff_entry,
        "mjf_coupon": mjf_coupon_signoff_entry,
    }
    signoff_path = export_dir / "mcad-signoff.json"
    signoff_path.write_text(json.dumps(signoff, indent=2) + "\n", encoding="utf-8")
    generate_manufacturing_pack(out_dir=export_dir, spec=spec)
    return signoff


def main(argv: list[str] | None = None) -> int:
    """CLI entry point: run full build123d B-Rep + PDF build (or offline fab pack if --offline)."""
    import argparse

    parser = argparse.ArgumentParser(description="Build OwO Pad 2x1 Rev A MCAD & PCBWay CNC pack.")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Validate datums, ECAD clearances & DFM and regenerate fab notes/manifest without build123d.",
    )
    parser.add_argument(
        "--output-dir",
        type=pathlib.Path,
        default=MCAD_DIR,
        help="Target output directory (default: hardware/mcad/owo-pad).",
    )
    args = parser.parse_args(argv)
    output_dir = args.output_dir.resolve()
    if args.offline:
        outputs = generate_manufacturing_pack(out_dir=output_dir, spec=LOCKED_PAD_MCAD_SPEC)
        for label, path in outputs.items():
            print(f"Generated {label}: {path}")
        return 0
    signoff = build_and_export_pad_cad(export_dir=output_dir, spec=LOCKED_PAD_MCAD_SPEC)
    print(json.dumps(signoff, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
