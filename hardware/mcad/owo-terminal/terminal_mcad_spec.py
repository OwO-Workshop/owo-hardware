"""Pure parametric mechanical CAD specification, 3-axis CNC DFM & tolerance engine for OwO Terminal V3.

Single source of truth for GitHub issue #8 (datasheet-locked preliminary CNC build ahead of
Gate 1 #22 physical caliper freeze):
  - ADR-0011: 78.0 x 67.0 x 50.0 mm Pure 02 Slim Cyberdeck Wedge, 35.0 deg AMOLED ramp,
    Path B stepped pocket, 6x flank ribs, rear micro-dot grille, Same Sky CES-693118-34L200,
    coplanar Z = 4.5-6.7 mm smoky PC Diffuser Rim & 3.5 mm satin-brass skirt.
  - ADR-0012: 5-pin Mill-Max 829-22-005-20-001101 at Z_pogo = 10.17 mm contact centerline
    (11.44 mm insulator top), notched 48.0 x 9.6 x 1.0 mm front alignment recess matching
    #11 OwO Pad's 47.8 x 9.4 x 0.95 mm tongue, captive blind Ø8.0 x 3.0 mm N52 U-channels,
    1.00 mm Ni-plated 1018 steel L-flange keeper, zero Ø4x2 Hall trigger magnet pocket.
  - #7 / #11 / #29 Parity: 70.0 x 48.0 x 1.60 mm motherboard at Z = 7.30-8.90 mm,
    Y in [4.68, 52.68] mm so Terminal J3 PTH sits at Y = +9.730 mm (exact 0.000 mm match to
    #11 OwO Pad's terminal_pogo_pth_y_mm = 9.730 mm -> +0.699 mm Mill-Max mid-stroke).

Canonical World Coordinate Frame (shared with #11 OwO Pad & #31 System Assembly):
  - X = 0.00 mm: Bilateral symmetry centerplane (Datum C); +X = right viewing AMOLED.
  - Y = 0.00 mm: Flush Terminal-to-Pad front dock wall (Datum B); +Y = rearward into Terminal.
  - Z = 0.00 mm: Desk surface; +Z = upward (Datum A = Z = 6.70 mm Shell-to-Diffuser plane).
"""

from __future__ import annotations

import math
from typing import Any

# ---------------------------------------------------------------------------
# 1. Gate 1 #22 Hold Notice
# ---------------------------------------------------------------------------

GATE1_HOLD_BANNER = (
    "GATE 1 #22 HOLD: Do NOT release CNC aluminum tooling until #22 confirms bare AMOLED "
    "glass/COF chin, CES-693118, and Ø8×3 mm magnet pull calipers"
)

# ---------------------------------------------------------------------------
# 2. Locked ADR-0011 Outer Envelope & 35.0 deg Display Ramp (mm)
# ---------------------------------------------------------------------------

TERMINAL_WIDTH_MM: float = 78.00
TERMINAL_DEPTH_MM: float = 67.00
TERMINAL_HEIGHT_MM: float = 50.00
TERMINAL_CENTER_Y_MM: float = TERMINAL_DEPTH_MM * 0.5  # +33.50 mm

FRONT_DOCK_WALL_HEIGHT_MM: float = 20.00
DISPLAY_RAMP_ANGLE_DEG: float = 35.00
DISPLAY_RAMP_ANGLE_RAD: float = math.radians(DISPLAY_RAMP_ANGLE_DEG)

DISPLAY_RAMP_RISE_MM: float = TERMINAL_HEIGHT_MM - FRONT_DOCK_WALL_HEIGHT_MM  # 30.00 mm
DISPLAY_RAMP_RUN_MM: float = DISPLAY_RAMP_RISE_MM / math.tan(DISPLAY_RAMP_ANGLE_RAD)  # 42.8444 mm
DISPLAY_RAMP_SLOPE_LENGTH_MM: float = DISPLAY_RAMP_RISE_MM / math.sin(DISPLAY_RAMP_ANGLE_RAD)  # 52.3036 mm
TOP_CROWN_FLAT_DEPTH_MM: float = TERMINAL_DEPTH_MM - DISPLAY_RAMP_RUN_MM  # 24.1556 mm

EXTERIOR_CORNER_RADIUS_MM: float = 1.80
SHELL_SIDE_WALL_THICKNESS_MM: float = 2.50
SHELL_CEILING_THICKNESS_MM: float = 2.50
SHELL_INNER_CEILING_Z_MM: float = TERMINAL_HEIGHT_MM - SHELL_CEILING_THICKNESS_MM
RAMP_NORMAL_WALL_THICKNESS_MM: float = 3.40  # Leaves 1.40 mm solid floor behind 2.00 mm Tier-2 AMOLED cradle
BOSS_RAMP_TRIM_NORMAL_DEPTH_MM: float = 2.60  # Buries boss tops 0.80 mm into 3.40 mm ramp wall while staying 0.60 mm below 2.00 mm Tier-2 AMOLED floor
FRONT_KEEPER_BAY_CEILING_Z_MM: float = 20.15  # Intersects 3.40 mm inner ramp at Y = 6.14 mm so front bay has zero 3-axis undercut
REAR_LOCAL_WEB_THICKNESS_MM: float = 1.50  # Constant down to Z = 6.70 mm to avoid a rear-wall undercut
REAR_INNER_WEB_Y_MM: float = TERMINAL_DEPTH_MM - REAR_LOCAL_WEB_THICKNESS_MM
CAVITY_INTERNAL_FILLET_MM: float = 3.00  # Rear 40.80 mm deep corners: Ø6.0 mm endmill -> L/D = 6.80:1 (<= 7.0:1)
CAVITY_FRONT_CORNER_FILLET_MM: float = 2.50  # Shallow front corners under webbed H1/H2 bosses (clears WC R1.40 PCB)

# 6x Machined Horizontal CNC Flank Ribs on +/-X flanks
FLANK_RIB_Z_LEVELS_MM: tuple[float, ...] = (13.50, 19.00, 24.50, 30.00, 35.50, 41.00)
FLANK_RIB_HEIGHT_MM: float = 1.65
FLANK_RIB_DEPTH_MM: float = 1.15  # Remaining wall = 2.50 - 1.15 = 1.35 mm

# ---------------------------------------------------------------------------
# 3. Coplanar Plinth Stack (Z = 0.00-6.70 mm, IDENTICAL to #11 OwO Pad)
# ---------------------------------------------------------------------------

DESK_PLANE_Z_MM: float = 0.00
SILICONE_DESK_GAP_MM: float = 1.00
SILICONE_FOOT_THICKNESS_MM: float = 1.59  # COTS 1/16" (1.59 mm) 50A silicone w/ factory silicone PSA in 0.59 mm pocket -> 1.00 mm gap
SILICONE_FOOT_POCKET_DEPTH_MM: float = 0.59
SILICONE_FOOT_POCKET_WIDTH_MM: float = 70.40
SILICONE_FOOT_POCKET_DEPTH_Y_MM: float = 59.40
BASE_SCREW_SEAT_Z_MM: float = SILICONE_DESK_GAP_MM + SILICONE_FOOT_POCKET_DEPTH_MM  # 1.59 mm

BRASS_SKIRT_BOTTOM_Z_MM: float = 1.00
BRASS_SKIRT_TOP_Z_MM: float = 4.50
BRASS_SKIRT_HEIGHT_MM: float = BRASS_SKIRT_TOP_Z_MM - BRASS_SKIRT_BOTTOM_Z_MM  # 3.50 mm

DIFFUSER_BOTTOM_Z_MM: float = 4.50
DIFFUSER_TOP_Z_MM: float = 6.70  # Datum A (Shell-to-Base metal Z-stop plane & visible light-bar aperture top)
DIFFUSER_HEIGHT_MM: float = DIFFUSER_TOP_Z_MM - DIFFUSER_BOTTOM_Z_MM  # 2.20 mm visible light-bar aperture
DIFFUSER_AXIAL_FLOAT_CLEARANCE_MM: float = 0.08  # Controlled Z float below metal Z-stops (2.12 +/- 0.05 max 2.17 == min 2.17 brass Z-stop, zero clamp bind)
DIFFUSER_BODY_TOP_Z_MM: float = round(DIFFUSER_TOP_Z_MM - DIFFUSER_AXIAL_FLOAT_CLEARANCE_MM, 4)  # 6.62 mm
DIFFUSER_BODY_HEIGHT_MM: float = round(DIFFUSER_BODY_TOP_Z_MM - DIFFUSER_BOTTOM_Z_MM, 4)  # 2.12 mm
DIFFUSER_INSET_MM: float = 0.60
DIFFUSER_OUTER_WIDTH_MM: float = TERMINAL_WIDTH_MM - 2.0 * DIFFUSER_INSET_MM  # 76.80 mm
DIFFUSER_OUTER_DEPTH_MM: float = TERMINAL_DEPTH_MM - 2.0 * DIFFUSER_INSET_MM  # 65.80 mm
DIFFUSER_WALL_THICKNESS_MM: float = 3.60
DIFFUSER_INNER_WIDTH_MM: float = DIFFUSER_OUTER_WIDTH_MM - 2.0 * DIFFUSER_WALL_THICKNESS_MM  # 69.60 mm
DIFFUSER_INNER_DEPTH_MM: float = DIFFUSER_OUTER_DEPTH_MM - 2.0 * DIFFUSER_WALL_THICKNESS_MM  # 58.60 mm
DIFFUSER_INNER_Y_MIN_MM: float = DIFFUSER_INSET_MM + DIFFUSER_WALL_THICKNESS_MM  # 4.20 mm
DIFFUSER_INNER_Y_MAX_MM: float = TERMINAL_DEPTH_MM - DIFFUSER_INSET_MM - DIFFUSER_WALL_THICKNESS_MM  # 62.80 mm
DIFFUSER_CORNER_RADIUS_MM: float = 1.30
DIFFUSER_INNER_CORNER_RADIUS_MM: float = 1.00
DIFFUSER_THERMAL_RADIAL_CLEARANCE_MM: float = 0.15  # Modeled via Brass Base centering lip
BRASS_DIFFUSER_LIP_HEIGHT_MM: float = 0.50  # Z = 4.50..5.00 mm positive XY registration lip
BRASS_DIFFUSER_LIP_WIDTH_MM: float = DIFFUSER_INNER_WIDTH_MM - 2.0 * DIFFUSER_THERMAL_RADIAL_CLEARANCE_MM  # 69.30 mm
BRASS_DIFFUSER_LIP_Y_MIN_MM: float = DIFFUSER_INNER_Y_MIN_MM + DIFFUSER_THERMAL_RADIAL_CLEARANCE_MM  # 4.35 mm
BRASS_DIFFUSER_LIP_Y_MAX_MM: float = DIFFUSER_INNER_Y_MAX_MM - DIFFUSER_THERMAL_RADIAL_CLEARANCE_MM  # 62.65 mm

# 4x integral CNC brass Z-stop pads (Z = 4.50..6.70 mm) carrying Shell-to-Base preload metal-to-metal (#188)
BRASS_Z_STOP_PADS_XY_BOUNDS_MM: tuple[tuple[float, float, float, float], ...] = (
    (-28.00, 2.90, -24.00, 4.50),   # Front-left under solid shell front wall
    (24.00, 2.90, 28.00, 4.50),     # Front-right under solid shell front wall
    (-37.20, 57.00, -35.80, 61.00), # Rear-left under solid shell flank wall
    (35.80, 57.00, 37.20, 61.00),   # Rear-right under solid shell flank wall
)
BRASS_Z_STOP_CORNER_RADIUS_MM: float = 0.35
DIFFUSER_Z_STOP_RELIEF_CLEARANCE_MM: float = 0.15  # CTE slip; leaves >= 1.05 mm flank / 2.15 mm front PC wall
DIFFUSER_Z_STOP_POCKET_CORNER_RADIUS_MM: float = 0.50

# Realistic COTS plinth tolerance contributors (mm, +/-1-sigma / spec band, #188 / #304)
PLINTH_SILICONE_SHEET_TOL_MM: float = 0.120  # COTS 1/16" (1.59 mm) 50A silicone sheet (+/-0.10-0.15 mm commercial, unpaired lots)
PLINTH_SILICONE_SAME_LOT_TOL_MM: float = 0.025  # Within-sheet thickness variation when Terminal+Pad feet are cut from same sheet lot
PLINTH_SILICONE_PSA_TOL_MM: float = 0.030    # Factory silicone PSA adhesive
PLINTH_FOOT_POCKET_TOL_MM: float = 0.030     # CNC brass silicone foot pocket depth
PLINTH_BRASS_SKIRT_TOL_MM: float = 0.030     # CNC brass exterior skirt height
PLINTH_DIFFUSER_PC_TOL_MM: float = 0.050     # Precision CNC polycarbonate diffuser rim Z-height (2.12 +/- 0.05 -> max 2.17 == min brass Z-stop)
PLINTH_MAX_RELATIVE_RSS_MM: float = 0.280    # Honest COTS unpaired docked coplanar step limit (+/-0.20-0.28 mm band)

# ---------------------------------------------------------------------------
# 4. #7 PCB Mounting & #11 Dock Parity (70.0 x 48.0 x 1.60 mm, Z = 7.30-8.90 mm)
# ---------------------------------------------------------------------------

PCB_WIDTH_MM: float = 70.00
PCB_DEPTH_MM: float = 48.00
PCB_THICKNESS_MM: float = 1.60
PCB_Z_BOTTOM_MM: float = 7.30
PCB_Z_TOP_MM: float = PCB_Z_BOTTOM_MM + PCB_THICKNESS_MM  # 8.90 mm
PCB_WORLD_X_MIN_MM: float = -PCB_WIDTH_MM * 0.5  # -35.00 mm
# Shifts J3 PTH (local Y=5.05) to World Y=+9.730 mm -> exact 0.000 mm match to #11 OwO Pad!
PCB_WORLD_Y_ORIGIN_MM: float = 4.68
PCB_WORLD_Y_MAX_MM: float = PCB_WORLD_Y_ORIGIN_MM + PCB_DEPTH_MM  # 52.68 mm
PCB_RF_KEEPOUT_LOCAL_BOUNDS_MM: tuple[float, float, float, float] = (0.00, 10.50, 9.50, 33.50)

# Exact H1..H4 local PCB coordinates from #7 generate_terminal_pcb.py
PCB_H1_H4_LOCAL_XY_MM: tuple[tuple[float, float], ...] = (
    (4.50, 4.00),
    (65.50, 4.00),
    (4.50, 44.00),
    (65.50, 44.00),
)
PCB_MOUNTING_HOLES_WORLD_XY_MM: tuple[tuple[float, float], ...] = tuple(
    (round(lx - PCB_WIDTH_MM * 0.5, 4), round(ly + PCB_WORLD_Y_ORIGIN_MM, 4))
    for lx, ly in PCB_H1_H4_LOCAL_XY_MM
)
PCB_MOUNTING_HOLE_DRILL_MM: float = 2.70
PCB_STANDOFF_OD_MM: float = 5.20
SHELL_M25_BOSS_OD_MM: float = 5.60
SHELL_M25_BOSS_Z_MIN_MM: float = 9.10  # +0.20 mm clearance above nominal 8.90 mm PCB top (clears +0.16 mm FR-4)
SHELL_INTERNAL_WALL_TIE_FILLET_MM: float = 2.00  # Ø4.0 mm concave wall-tie fillet on webbed H1/H2 bosses (L/D = 4.30)
SHELL_M25_TAP_DRILL_MM: float = 2.05  # M2.5x0.45-6H minor tap drill (H1/H2 full-height columns)
SHELL_M25_THREAD_DEPTH_MM: float = 6.50
SHELL_M25_DRILL_DEPTH_MM: float = 8.50
BRASS_H3_H4_TAP_DRILL_MM: float = 2.05  # M2.5 top-down PCB screws into Brass Base standoffs

# 2x full-height rear-corner M1.4 Shell-to-Base clamping screws (0 undercuts, >=1.00 mm walls, <=2.5xD tap, clears 70.10 mm WC speaker)
REAR_CORNER_SCREW_XY_MM: tuple[tuple[float, float], ...] = (
    (-36.60, 64.60),
    (+36.60, 64.60),
)
REAR_CORNER_THREAD_NOMINAL_MM: float = 1.40
REAR_CORNER_SCREW_LENGTH_MM: float = 7.00  # M1.4x7 mm: tip Z=9.45 mm -> 2.75 mm (1.96xD) engagement, +0.75 mm clear of 10.20 mm thread bottom (0 bottoming vs M1.4x8)
REAR_CORNER_TAP_DRILL_MM: float = 1.10  # M1.4x0.30-6H minor tap drill straight up into beveled rear corner gusset
REAR_CORNER_THREAD_DEPTH_MM: float = 3.50  # 2.50xD <= 2.5xD (eliminates M1.6 3.44xD tap breakage risk)
REAR_CORNER_DRILL_DEPTH_MM: float = 4.50
REAR_CORNER_CLEARANCE_DRILL_MM: float = 1.60
REAR_CORNER_CBORE_DIAMETER_MM: float = 2.80  # ISO 14580 / DIN 912 M1.4 head Ø2.60 max
REAR_CORNER_CBORE_DEPTH_MM: float = 1.45  # Leaves 2.05 mm solid brass underhead web in 3.50 mm skirt
REAR_CORNER_BEVEL_SPEAKER_OFFSET_MM: float = 2.53  # Offset from WC speaker R2.0 corner (+/-33.05, 62.50): +0.53 mm WC clear, 1.045 mm minor tap wall
REAR_CORNER_COLUMN_Y_MIN_MM: float = 61.20  # Wire channel Y_max=61.20: flat span [54.50, 58.70] covers Y=55.5 mm & >=2.85 mm Al wall from tap

# 2x COTS press-fit steel front-cheek Shell-Diffuser-Base locating dowels (0 undercuts, ahead of PCB, #182/#198)
SHELL_TO_BASE_DOWEL_PIN_SPEC: str = "ISO 2338 Ø2.00 m6 x 6.0 mm hardened steel"
SHELL_TO_BASE_DOWEL_DIAMETER_MM: float = 2.00
SHELL_TO_BASE_DOWEL_PIN_LENGTH_MM: float = 6.00  # Standard ISO 2338 COTS length with built-in chamfered ends
SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM: float = 2.00  # Blind Ø2.00 P7/M7 bore Z=2.50..4.50 (1.0xD press-fit, 1.50 mm solid brass floor)
SHELL_TO_BASE_DOWEL_TOP_Z_MM: float = round(
    BRASS_SKIRT_TOP_Z_MM - SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM + SHELL_TO_BASE_DOWEL_PIN_LENGTH_MM, 4
)  # 8.50 mm (passes cleanly through Z=4.50..6.70 Diffuser Rim)
SHELL_TO_BASE_DOWEL_SHELL_ENGAGEMENT_MM: float = round(
    SHELL_TO_BASE_DOWEL_TOP_Z_MM - DIFFUSER_TOP_Z_MM, 4
)  # 1.80 mm into Top Shell (<= 2.20 mm for hinged FPC serviceability)
SHELL_TO_BASE_DOWEL_SHELL_BORE_DEPTH_MM: float = 3.00  # Blind Ø2.00 H7 bore Z=6.70..9.70 (1.80 mm pin engagement + 1.20 mm bottoming clearance)
SHELL_TO_BASE_DOWEL_XY_MM: tuple[tuple[float, float], ...] = (
    (-36.25, 2.75),
    (+36.25, 2.75),
)

# 2x solid front-edge PCB datum pads on Brass Base registering Y = 4.68 mm PCB edge (>=1.20 mm thick, 2.93:1 full aspect)
PCB_FRONT_DATUM_STOP_XY_MM: tuple[tuple[float, float], ...] = (
    (-16.50, 3.95),
    (+16.50, 3.95),
)
PCB_FRONT_DATUM_STOP_WIDTH_MM: float = 3.00  # X in [+/-15.00, +/-18.00], centered inside blind magnet U-channel (+/-12.42..+/-20.58)
PCB_FRONT_DATUM_STOP_THICKNESS_MM: float = 1.40  # Y in [3.25, 4.65], +0.03 mm clearance to Y=4.68 PCB front edge (4.10/1.40 = 2.93:1 <= 3.0:1)
PCB_FRONT_DATUM_STOP_HEIGHT_MM: float = 4.10  # Z in [4.50, 8.60], +2.20 mm below Z=10.80 N52 magnet bottom
PCB_FRONT_DATUM_STOP_CORNER_RADIUS_MM: float = 0.35  # Concentric w/ R0.50 Diffuser Rim relief pocket (+0.15 mm CTE slip)
DIFFUSER_DATUM_POCKET_WIDTH_MM: float = 3.30  # +0.15 mm/side CTE slip around 3.00 mm brass datum pads
DIFFUSER_DATUM_POCKET_Y_MIN_MM: float = 3.10  # 3.25 - 0.15 CTE slip; leaves 2.50 mm solid PC front wall (Y=0.60..3.10)
DIFFUSER_DATUM_POCKET_CORNER_RADIUS_MM: float = 0.50

# ---------------------------------------------------------------------------
# 5. Brass Base Internal Ballast, Mandatory Relief Pockets & Split USB-C Cradles
# ---------------------------------------------------------------------------

BRASS_BALLAST_WIDTH_MM: float = 68.80  # X in [-34.40, +34.40]
BRASS_BALLAST_Y_MIN_MM: float = 5.00
BRASS_BALLAST_Y_MAX_MM: float = 61.40
BRASS_BALLAST_TOP_Z_MM: float = 5.20  # +2.10 mm below PCB (+1.15 mm clear of USB4105 stakes + bright RGB trough)

# Mandatory ADR-0011 Relief 1: -X ESP32-S3 RF Window (14.4 x 28.0 mm, Z <= 3.50 mm)
BRASS_RF_POCKET_WIDTH_MM: float = 14.40
BRASS_RF_POCKET_DEPTH_MM: float = 28.00
BRASS_RF_POCKET_X_MIN_MM: float = -34.65  # Stays inside Diffuser Rim seating ledge (-34.80) while clearing RF window
BRASS_RF_POCKET_X_MAX_MM: float = BRASS_RF_POCKET_X_MIN_MM + BRASS_RF_POCKET_WIDTH_MM  # -20.25 mm
BRASS_RF_POCKET_Y_MIN_MM: float = 13.00  # Covers #7 PCB Y=[15.18, 38.18] w/ +2.18 mm margin
BRASS_RF_POCKET_Y_MAX_MM: float = BRASS_RF_POCKET_Y_MIN_MM + BRASS_RF_POCKET_DEPTH_MM  # 41.00 mm
BRASS_RF_POCKET_FLOOR_Z_MM: float = 3.50  # +3.80 mm air gap below Z = 7.30 mm PCB bottom

# Mandatory ADR-0011 + ADR-0012 Relief 2: Front 5-pin Mill-Max 829 tail pocket (Z <= 4.20 mm)
BRASS_POGO_POCKET_WIDTH_MM: float = 18.00  # X in [-9.00, +9.00], widened for 5-pin 12.70 mm strip
BRASS_POGO_POCKET_Y_MIN_MM: float = 5.00
BRASS_POGO_POCKET_Y_MAX_MM: float = 15.00
BRASS_POGO_POCKET_FLOOR_Z_MM: float = 4.20  # +1.47 mm clearance below Z = 5.67 mm 829 tail tips

# Silicone Thermal Gap Pad (TIM) bridging PCB bottom thermal zone (Z = 7.30 mm) to Brass Ballast (Z = 5.20 mm) (#184)
THERMAL_TIM_PAD_SKU: str = "Henkel Bergquist TGP3000ULM-0.100-02-0816"
THERMAL_TIM_PAD_ALT_SKU: str = "t-Global TG-A3500 (2.5 mm, 3.5 W/m·K)"
THERMAL_TIM_PAD_CONDUCTIVITY_W_MK: float = 3.0
THERMAL_TIM_PAD_WIDTH_MM: float = 25.00
THERMAL_TIM_PAD_DEPTH_MM: float = 15.00
THERMAL_TIM_PAD_THICKNESS_MM: float = 2.50
THERMAL_TIM_PAD_THICKNESS_TOL_MM: float = 0.25  # +/-10% Henkel Bergquist ULM / silicone sheet tolerance
THERMAL_TIM_PAD_CENTER_X_MM: float = +14.00  # Directly under TPS562201, MAX98357A, LM27762, TPS7A2033 & TPS2553
THERMAL_TIM_PAD_CENTER_Y_MM: float = 30.00
THERMAL_TIM_PAD_X_MIN_MM: float = round(THERMAL_TIM_PAD_CENTER_X_MM - THERMAL_TIM_PAD_WIDTH_MM * 0.5, 4)  # +1.50 mm
THERMAL_TIM_PAD_X_MAX_MM: float = round(THERMAL_TIM_PAD_CENTER_X_MM + THERMAL_TIM_PAD_WIDTH_MM * 0.5, 4)  # +26.50 mm
THERMAL_TIM_PAD_Y_MIN_MM: float = round(THERMAL_TIM_PAD_CENTER_Y_MM - THERMAL_TIM_PAD_DEPTH_MM * 0.5, 4)  # 22.50 mm
THERMAL_TIM_PAD_Y_MAX_MM: float = round(THERMAL_TIM_PAD_CENTER_Y_MM + THERMAL_TIM_PAD_DEPTH_MM * 0.5, 4)  # 37.50 mm
THERMAL_TIM_PAD_Z_BOTTOM_MM: float = BRASS_BALLAST_TOP_Z_MM  # 5.20 mm
THERMAL_TIM_PAD_Z_TOP_COMPRESSED_MM: float = PCB_Z_BOTTOM_MM  # 7.30 mm
THERMAL_TIM_PAD_CNC_STEP_TOL_MM: float = 0.030  # Same-setup CNC brass ballast-to-standoff step tolerance
THERMAL_TIM_PAD_PCB_BOW_TOL_MM: float = 0.050  # Local PCB bow/flatness across 25 mm span between standoffs
THERMAL_TIM_PAD_MIN_COMPRESSION_PCT: float = 10.0
THERMAL_TIM_PAD_MAX_COMPRESSION_PCT: float = 30.0
# PCB bottom-side & through-hole keepout coordinates (all TP1-TP12 from OwO-Terminal-S1-Audio-V3.kicad_pcb, synced post-#230)
PCB_BCU_RECOVERY_PADS_WORLD_XY_MM: tuple[tuple[float, float], ...] = (
    (+13.00, 13.18),  # TP1 GND
    (+16.50, 13.18),  # TP2 EN
    (+20.00, 13.18),  # TP3 GPIO0
    (-13.50, 22.68),  # TP4 5V_VBUS
    (-7.50, 25.18),   # TP5 3V3_SYS
    (+6.50, 18.43),   # TP6 ELVDD
    (+4.00, 17.18),   # TP7 ELVSS
    (+32.25, 20.18),  # TP8 AUDIO_5V
    (-10.00, 10.68),  # TP9 POGO_ID
    (-19.00, 34.18),  # TP10 UART0_TX
    (-6.25, 30.43),   # TP11 UART0_RX
    (-16.00, 32.18),  # TP12 GND
)
PCB_BCU_RECOVERY_PAD_RADIUS_MM: float = 1.00
PCB_USBC_STAKES_WORLD_Y_MIN_MM: float = 45.00  # Forward-most GCT USB4105-GF-A through-hole stake extent
PCB_RGB_LEDS_WORLD_XY_MM: tuple[tuple[float, float], ...] = (
    (-20.20, 7.48),   # D1
    (+20.20, 7.48),   # D2
    (+32.20, 28.68),  # D3
    (+23.50, 49.88),  # D4
    (0.00, 49.88),    # D5
    (-23.50, 49.88),  # D6
)
PCB_RGB_LED_HALF_EXTENT_MM: float = 1.60  # SK6812MINI-E 3.2 x 2.8 mm reverse-mount package

# Split Left/Right Open-Top Rear USB-C U-Cradles on Brass Base (0 foil walls, 0 Setup 3, open D5 optical path)
REAR_USBC_X_OFFSETS_MM: tuple[float, float] = (-14.00, +14.00)
REAR_USBC_Z_CENTER_MM: float = PCB_Z_TOP_MM + 1.73  # 10.63 mm exact GCT USB4105-GF-A centerline
REAR_USBC_PORTAL_WIDTH_MM: float = 14.60  # Clears USB-IF max (12.35) & chunky braided (13.00) overmolds + margin
REAR_USBC_PORTAL_TOP_Z_MM: float = 14.55  # Bottom-open arch down to Z = 6.70 mm (clears 7.50 mm chunky overmold)
REAR_USBC_PORTAL_TOP_RADIUS_MM: float = 2.20  # Clears R2.50 chunky aftermarket & stadium USB-C overmolds
REAR_USBC_PORTAL_HEIGHT_MM: float = REAR_USBC_PORTAL_TOP_Z_MM - DIFFUSER_TOP_Z_MM  # 7.85 mm arch height
BRASS_USBC_CRADLE_OUTER_HALF_W_MM: float = 9.00  # Each cradle spans port_x +/- 9.00 -> X in [-23,-5] & [+5,+23]
BRASS_USBC_CRADLE_Y_MIN_MM: float = 53.00  # +0.32 mm behind PCB rear edge Y = 52.68 mm
BRASS_USBC_CRADLE_Y_MAX_MM: float = 62.50  # +0.15 mm inside centering lip / +0.30 mm clear of Diffuser
BRASS_USBC_CRADLE_TOP_Z_MM: float = 14.95  # Open-top U-cradle & 4x flat Z-datum support ledges under CES-693118
BRASS_USBC_CRADLE_FLOOR_Z_MM: float = 6.55  # Leaves 2.05 mm solid brass below channel; clears 7.50 mm chunky cable

# ---------------------------------------------------------------------------
# 6. Front 5-Pin Magnetic Pogo Dock (ADR-0012 — Locked 1:1 with #11 OwO Pad)
# ---------------------------------------------------------------------------

POGO_PIN_COUNT: int = 5
POGO_PITCH_MM: float = 2.54
POGO_CONNECTOR_WIDTH_MM: float = POGO_PIN_COUNT * POGO_PITCH_MM  # 12.70 mm
POGO_CONTACT_CENTERLINE_Z_MM: float = PCB_Z_TOP_MM + 1.27  # 10.17 mm exact (.050" above PCB)
POGO_INSULATOR_TOP_Z_MM: float = PCB_Z_TOP_MM + 2.54  # 11.44 mm exact (.100" above PCB)
POGO_TAIL_TIP_Z_MM: float = POGO_CONTACT_CENTERLINE_Z_MM - 4.50  # 5.67 mm (.177" below CL)
POGO_PTH_ROW_LOCAL_Y_MM: float = 5.05  # From #7 J3 placement
POGO_PTH_TO_FREE_TIP_MM: float = 10.541  # Official Mill-Max 829 .415" total length
POGO_PTH_WORLD_Y_MM: float = round(PCB_WORLD_Y_ORIGIN_MM + POGO_PTH_ROW_LOCAL_Y_MM, 4)  # +9.730 mm
POGO_FREE_TIP_WORLD_Y_MM: float = round(POGO_PTH_WORLD_Y_MM - POGO_PTH_TO_FREE_TIP_MM, 4)  # -0.811 mm
# Verified from merged #29 OwO-Pad-2x1.brd & #11 build_pad_mcad.py: J2 PTH Y=-5.700 + 5.588 = -0.112 mm
PAD_399_TARGET_WORLD_Y_MM: float = -0.112

# Real-world IPC-4101 & Mill-Max 829<->399 pogo tolerance contributors (mm / deg, #175)
POGO_RADIAL_ALLOWABLE_MM: float = 0.381  # (1.829 - 1.067) / 2
POGO_MAX_STROKE_MM: float = 1.397        # Mill-Max 829 full plunger stroke (0.055 in)
POGO_SAFE_MIN_COMP_MM: float = 0.250     # Min reliable gold-on-gold wipe compression
POGO_SAFE_MAX_COMP_MM: float = 1.250     # Max safe compression (>= 0.147 mm anti-bottoming cushion)
POGO_FR4_THICKNESS_TOL_STANDARD_MM: float = 0.160    # IPC-4101 1.60 mm +/- 10%
POGO_FR4_THICKNESS_TOL_CONTROLLED_MM: float = 0.100  # Controlled 1.60 +/- 0.10 mm fab callout
POGO_MILL_MAX_829_INSULATOR_TOL_MM: float = 0.130    # Mill-Max 829 +/- 0.005" insulator height
POGO_MILL_MAX_399_INSULATOR_TOL_MM: float = 0.130    # Mill-Max 399 +/- 0.005" insulator height
POGO_MILL_MAX_829_PLUNGER_LENGTH_TOL_MM: float = 0.152  # Mill-Max 829 +/- 0.006" axial length
POGO_MILL_MAX_399_TARGET_LENGTH_TOL_MM: float = 0.127   # Mill-Max 399 +/- 0.005" axial length
POGO_PAD_399_SOLDER_FLOAT_FREEHAND_MM: float = 0.102    # Unfixtured Pad J2 PTH hand-solder float (0 pegs)
POGO_PAD_399_SOLDER_FLOAT_JIG_MM: float = 0.040         # Fixtured Pad J2 PTH float w/ OWO-JIG-POGO-EVT
POGO_PAD_399_PITCH_TILT_FREEHAND_DEG: float = 1.00      # Unfixtured Pad J2 hand-solder pitch tilt (> 0.5 deg)
POGO_PAD_399_PITCH_TILT_JIG_DEG: float = 0.345          # Fixtured Pad J2 pitch tilt from OWO-JIG-POGO-EVT (atan2(0.080, 13.30) = 0.345 deg)
POGO_TERM_829_PITCH_TILT_DEG: float = 0.482             # Fixtured Terminal J3 pitch tilt from OWO-JIG-POGO-EVT (atan2(0.080, 9.50) = 0.482 deg)
POGO_MILL_MAX_PIN_POS_TOL_MM: float = 0.051             # Mill-Max +/-0.002" (+/-0.051 mm) pin-to-housing positional tolerance
POGO_TERM_829_NPTH_PLAY_Y_MM: float = 0.035             # Terminal J3 NPTH alignment peg axial play
POGO_TERM_829_NPTH_PLAY_X_MM: float = 0.050             # Terminal J3 NPTH alignment peg lateral play
POGO_CNC_PCB_Y_DATUM_TOL_MM: float = 0.030              # ISO 2768-f CNC PCB Y datum stop / boss
POGO_CNC_PCB_Z_DATUM_TOL_MM: float = 0.030              # Metal Z-stop Datum A to PCB standoff Z
POGO_CNC_PCB_X_DATUM_TOL_MM: float = 0.050              # CNC PCB X registration
POGO_DOCK_SEAM_AXIAL_SEATING_TOL_MM: float = 0.025      # Flush anodized dock wall seating
PAD_399_TARGET_FROM_PTH_MM: float = 5.588               # Mill-Max 399 0.220" PTH-to-target lever arm

POGO_CUTOUT_WIDTH_MM: float = 13.80  # X in [-6.90, +6.90]
POGO_CUTOUT_Z_MIN_MM: float = DIFFUSER_TOP_Z_MM  # 6.70 mm bottom-open arch (eliminates -Z assembly deadlock over J3 & dowels; closed by Diffuser/Base)
POGO_CUTOUT_Z_MAX_MM: float = 11.95  # +0.51 mm over 11.44 mm nom Mill-Max 829 top (+0.17 mm over +0.34 mm WC stackup)
POGO_CUTOUT_CORNER_RADIUS_MM: float = 0.60  # Ø1.20 mm endmill top arch corners through 4.62 mm front wall (L/D = 3.85:1)

# Front Alignment Recess (01-magnet-retention-and-dock.md — matches #11 OwO Pad tongue)
DOCK_RECESS_WIDTH_MM: float = 48.00  # X in [-24.00, +24.00]
DOCK_RECESS_HEIGHT_MM: float = 9.60
DOCK_RECESS_DEPTH_MM: float = 1.00  # Y in [0.00, +1.00]
DOCK_RECESS_Z_MIN_MM: float = 9.70
DOCK_RECESS_Z_MAX_MM: float = DOCK_RECESS_Z_MIN_MM + DOCK_RECESS_HEIGHT_MM  # 19.30 mm
DOCK_RECESS_CORNER_RADIUS_MM: float = 2.00
DOCK_RECESS_BOTTOM_CORNER_RADIUS_MM: float = 2.00  # Matches #11 OwO Pad R2.00 tongue outer corners
DOCK_RECESS_NOTCH_CORNER_RADIUS_MM: float = 0.50  # Ø1.00 mm endmill on 1.00 mm deep pogo notch bottom corners (L/D = 1.0)
DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM: float = 7.20  # Explicit notch around X in [-7.20, +7.20]
DOCK_RECESS_POGO_NOTCH_Z_MIN_MM: float = 8.70

# Mating #11 OwO Pad Tongue (reference verification constants)
PAD_TONGUE_WIDTH_MM: float = 47.80
PAD_TONGUE_HEIGHT_MM: float = 9.40
PAD_TONGUE_PROTRUSION_MM: float = 0.95  # 0.05 mm axial relief inside 1.00 mm Terminal recess

# Captive Bottom-Loaded (-Z) Blind N52 Magnet U-Channels (ZERO Ø4x2 Hall pocket per ADR-0012)
MAGNET_X_OFFSET_MM: float = 16.50
MAGNET_Z_CENTER_MM: float = 14.80
MAGNET_DIAMETER_MM: float = 8.00
MAGNET_THICKNESS_MM: float = 3.00
MAGNET_FRONT_SKIN_MM: float = 0.50  # Solid 6061-T6 skin behind Y = 1.00 mm recess floor
MAGNET_CHANNEL_WIDTH_MM: float = 8.16
MAGNET_CHANNEL_DEPTH_MM: float = 3.12  # 3.00 mm magnet + 0.12 mm DP420 bondline
MAGNET_CHANNEL_CORNER_RADIUS_MM: float = 0.80  # Ø1.60 mm endmill (L/D=7.6)
MAGNET_CHANNEL_DOGBONE_RADIUS_MM: float = 0.80  # Front X-dogbone relief so Ø8x3 N52 seats 0.0000 mm³ flush
MAGNET_CHANNEL_DOGBONE_HALF_FLAT_X_MM: float = 4.04  # Swept flat skin span +/-4.04 mm (> 4.00 mm magnet radius)
MAGNET_CHANNEL_Y_MIN_MM: float = DOCK_RECESS_DEPTH_MM + MAGNET_FRONT_SKIN_MM  # 1.50 mm
MAGNET_CHANNEL_Y_MAX_MM: float = MAGNET_CHANNEL_Y_MIN_MM + MAGNET_CHANNEL_DEPTH_MM  # 4.62 mm
MAGNET_CHANNEL_TOP_Z_MM: float = MAGNET_Z_CENTER_MM + MAGNET_DIAMETER_MM * 0.5 + 0.08  # 18.88 mm
HAS_HALL_TRIGGER_MAGNET_POCKET: bool = False

# 1.00 mm Ni-Plated AISI 1018 Steel Bolted L-Flange Magnetic Flux Keeper (shared OWO-MAG-001 w/ #11 OwO Pad)
KEEPER_THICKNESS_MM: float = 1.00
KEEPER_INNER_BEND_RADIUS_MM: float = 1.00  # Bend tangent ends at Y = 4.62 + 1.00 + 1.00 = 6.62 mm
KEEPER_K_FACTOR: float = 0.42  # 1.00 mm AISI 1018 CRS R1.00 90 deg air-bend (0.40-0.44 range)
KEEPER_WIDTH_MM: float = 45.00  # X in [-22.50, +22.50] (100% shared OWO-MAG-001 SKU w/ OwO Pad)
KEEPER_HEIGHT_MM: float = 7.90
KEEPER_BOTTOM_Z_MM: float = 11.30  # Clears Z=8.90 PCB + 0.90 mm C50 (Z=9.80) by +0.40 mm (1.10 low-head) / +0.20 mm (1.30 ISO 7380)
KEEPER_TOP_Z_MM: float = KEEPER_BOTTOM_Z_MM + KEEPER_HEIGHT_MM  # 19.20 mm (+0.95 mm below 20.15 bay roof)
KEEPER_FRONT_Y_MM: float = MAGNET_CHANNEL_Y_MAX_MM  # 4.62 mm
KEEPER_FLANGE_DEPTH_MM: float = 7.50  # Y in [4.62, 12.12] mm (passes >=1.5t hole-to-bend & hole-to-edge DFM)
KEEPER_POGO_NOTCH_WIDTH_MM: float = 16.60  # Widened for 5-pin 12.70 mm Mill-Max 829 (+1.95 mm/side)
KEEPER_POGO_NOTCH_HEIGHT_MM: float = 3.90  # Z in [11.30, 15.20], leaves 4.00 mm continuous top bridge
KEEPER_POGO_NOTCH_CORNER_RADIUS_MM: float = 0.50  # Matches OwO Pad keeper_pogo_notch_corner_radius_mm
# Placed at X = +/-16.50 mm, 4.75 mm from OML bend face (hole-to-bend 1.65 mm, hole-to-edge 1.65 mm, boss-to-bend 0.75 mm)
KEEPER_SCREW_X_COORDS_MM: tuple[float, float] = (-16.50, +16.50)
KEEPER_SCREW_OML_OFFSET_MM: float = 4.75  # Local part datum measured from OML bend face
KEEPER_SCREW_Y_MM: float = round(KEEPER_FRONT_Y_MM + KEEPER_SCREW_OML_OFFSET_MM, 4)  # 9.37 mm
KEEPER_SCREW_CLEARANCE_DRILL_MM: float = 2.20
KEEPER_BOSS_TAP_DRILL_MM: float = 1.60  # M2.0x0.4-6H minor tap drill
KEEPER_BOSS_OD_MM: float = 4.00  # Front edge Y=7.37 (+0.75 mm clear of R1.0 bend at Y=6.62)

# ---------------------------------------------------------------------------
# 7. Path B Two-Tier Stepped AMOLED Pocket (35.0 deg Ramp)
# ---------------------------------------------------------------------------

DISPLAY_PORON_THICKNESS_MM: float = 1.00  # COTS 0.039" (1.00 mm) Rogers PORON 4701-30 (#176: eliminates 0% rattle)
DISPLAY_PORON_WIDTH_MM: float = 43.00  # X in [-25.00, +18.00], stops +1.00 mm clear of +X FPC slot (#198)
DISPLAY_PORON_X_OFFSET_MM: float = -3.50  # Terminates at X_max = +18.00 mm (clear of X in [+19.00, +25.00] slot)
DISPLAY_PORON_HEIGHT_MM: float = 37.00
DISPLAY_PORON_CORNER_RADIUS_MM: float = 0.50
DISPLAY_OUTER_POCKET_WIDTH_MM: float = 54.16
DISPLAY_OUTER_POCKET_HEIGHT_MM: float = 41.32
DISPLAY_OUTER_POCKET_DEPTH_MM: float = 0.83  # +/-0.03 mm critical glass ledge
DISPLAY_OUTER_POCKET_DEPTH_TOL_MM: float = 0.030
DISPLAY_OUTER_POCKET_CORNER_RADIUS_MM: float = 0.80  # Ø1.6 mm endmill relief
DISPLAY_INNER_CRADLE_WIDTH_MM: float = 51.96
DISPLAY_INNER_CRADLE_HEIGHT_MM: float = 39.12
DISPLAY_INNER_CRADLE_DEPTH_MM: float = 2.00  # +/-0.05 mm inner cradle (#304: 1.40 mm floor, 0.60 mm boss clr, 36.0% nom / 10.5% WC Poron)
DISPLAY_INNER_CRADLE_DEPTH_TOL_MM: float = 0.050
# +X 45-pin COF 180-deg bend relief pocket in Tier-2 cradle (clears 1.00 mm max COF fold at X=+25.78..+26.78 mm, AB-J240-A800R p. 5)
DISPLAY_COF_RELIEF_X_MIN_MM: float = 24.50
DISPLAY_COF_RELIEF_X_MAX_MM: float = 27.10  # >= +27.10 mm (+0.32 mm beyond +26.78 mm 1.00 mm max COF bend outer radius)
DISPLAY_COF_RELIEF_HEIGHT_MM: float = 24.00  # Matches 24.00 mm FPC span along ramp slope S
DISPLAY_COF_RELIEF_CORNER_RADIUS_MM: float = 0.80  # Shared Ø1.60 mm Tier-2 endmill
DISPLAY_COVER_GLASS_WIDTH_MM: float = 53.56
DISPLAY_COVER_GLASS_HEIGHT_MM: float = 40.72
DISPLAY_COVER_GLASS_CORNER_RADIUS_MM: float = 0.75
DISPLAY_COVER_GLASS_THICKNESS_MM: float = 0.55  # +/-0.03 mm Option A optical cover glass (#135)
DISPLAY_COVER_GLASS_THICKNESS_TOL_MM: float = 0.030
DISPLAY_VHB_THICKNESS_MM: float = 0.25  # +/-0.025 mm 3M VHB 4914 perimeter frame (alt: 0.20 mm 3M 5907)
DISPLAY_VHB_THICKNESS_TOL_MM: float = 0.025
DISPLAY_OCA_OPTIONAL_THICKNESS_MM: float = 0.125  # Optional 0.10-0.15 mm OCA (3M 8146-5) sensitivity check (#176)
DISPLAY_OCA_OPTIONAL_THICKNESS_TOL_MM: float = 0.025
DISPLAY_ANODIZE_DIFF_TOL_MM: float = 0.015
DISPLAY_PANEL_WIDTH_MM: float = 51.56
DISPLAY_PANEL_HEIGHT_MM: float = 38.72
DISPLAY_PANEL_CORNER_RADIUS_MM: float = 0.50
DISPLAY_PANEL_THICKNESS_MM: float = 0.78  # +/-0.15 mm peeled bare B024JMV-N50-6DP0 / AB-J240-A800R body (#304)
DISPLAY_PANEL_THICKNESS_TOL_MM: float = 0.150
DISPLAY_PANEL_FOLDED_FPC_MAX_MM: float = 1.00  # Max local thickness over 180-deg COF fold (AB-J240-A800R p. 5, clear of Poron at X>+18)
DISPLAY_NOTE7_MIN_BACK_GAP_MM: float = 0.30  # AB-J240-A800R p. 5 Note 7 minimum back gap
DISPLAY_PORON_MIN_COMPRESSION_PCT: float = 5.0  # Strict > 0% min compression (eliminates air-gap rattle, #176)
DISPLAY_PORON_MAX_COMPRESSION_PCT: float = 55.0  # Rogers PORON 4701-30 RSS compression ceiling (< 50% nom, <= 55% RSS)
DISPLAY_FPC_RIGID_BLOCK_WIDTH_MM: float = 19.23  # AB-J240-A800R p. 5 potted rigid component block along ramp slope S
DISPLAY_FPC_SLOT_WIDTH_MM: float = 6.00  # Along X, inside +X 38.72 mm short edge (X in [+19.00, +25.00], #198)
DISPLAY_FPC_SLOT_HEIGHT_MM: float = 24.00  # Along ramp slope S (R1.50 -> 21.00 mm flat S-span, +1.77 mm over 19.23 mm block)
DISPLAY_FPC_SLOT_CORNER_RADIUS_MM: float = 1.50
DISPLAY_FPC_SLOT_X_OFFSET_MM: float = +22.00  # +X short edge (X in [+19.00, +25.00], +0.98 mm lip inside Tier-2 cradle)
DISPLAY_FPC_SLOT_SLOPE_OFFSET_MM: float = 0.00  # Centered on 38.72 mm short edge (World Y=23.37, Z=32.21 mm)
DISPLAY_SLOPE_CENTER_S_MM: float = DISPLAY_RAMP_SLOPE_LENGTH_MM * 0.5

# ---------------------------------------------------------------------------
# 8. Rear-Firing Factory-Sealed Audio (Same Sky CES-693118-34L200)
# ---------------------------------------------------------------------------

SPEAKER_WIDTH_MM: float = 69.60
SPEAKER_WIDTH_TOL_MM: float = 0.50
SPEAKER_MAX_WIDTH_MM: float = SPEAKER_WIDTH_MM + SPEAKER_WIDTH_TOL_MM  # 70.10 mm worst-case
SPEAKER_HEIGHT_MM: float = 31.00
SPEAKER_HEIGHT_TOL_MM: float = 0.50
SPEAKER_MAX_HEIGHT_MM: float = SPEAKER_HEIGHT_MM + SPEAKER_HEIGHT_TOL_MM  # 31.50 mm worst-case
SPEAKER_DEPTH_MM: float = 17.90  # Includes factory T1.0 mm single-sided adhesive EVA (datasheet p. 2)
SPEAKER_DEPTH_TOL_MM: float = 0.50
SPEAKER_MAX_DEPTH_MM: float = SPEAKER_DEPTH_MM + SPEAKER_DEPTH_TOL_MM  # 18.40 mm worst-case
SPEAKER_FACTORY_EVA_GASKET_THICKNESS_MM: float = 1.00  # Included inside SPEAKER_DEPTH_MM (not additive)
SPEAKER_GASKET_THICKNESS_MM: float = SPEAKER_FACTORY_EVA_GASKET_THICKNESS_MM
SPEAKER_HOUSING_DEPTH_MM: float = SPEAKER_DEPTH_MM - SPEAKER_FACTORY_EVA_GASKET_THICKNESS_MM  # 16.90 mm ABS+PC body
SPEAKER_Z_BOTTOM_MM: float = 14.95  # Positively seated on 4x Brass Base USB-C cradle Z-datum ledges
SPEAKER_Z_TOP_MM: float = SPEAKER_Z_BOTTOM_MM + SPEAKER_HEIGHT_MM  # 45.95 mm (46.45 mm WC)
SPEAKER_FRONT_Y_MM: float = REAR_INNER_WEB_Y_MM - SPEAKER_DEPTH_MM  # 47.60 mm (zero double-counted EVA)
SPEAKER_FRONT_Y_WC_MM: float = REAR_INNER_WEB_Y_MM - SPEAKER_MAX_DEPTH_MM  # 47.10 mm worst-case front face
MATED_JST_GH_TOP_Z_MM: float = PCB_Z_TOP_MM + 4.25  # 13.15 mm

# +X 3-axis undercut-free vertical wire-exit relief channel (behind flank ribs, routes 30 AWG leads to J5)
SPEAKER_WIRE_CHANNEL_X_MAX_MM: float = 37.60  # Leaves 1.40 mm solid Al wall (>= 1.35 mm) & +2.55 mm WC clearance
SPEAKER_WIRE_CHANNEL_Y_MIN_MM: float = 52.00  # +1.00 mm behind flank rib y_back = 51.00 mm; flat span [54.50, 58.70] covers Y=55.5 mm
SPEAKER_WIRE_CHANNEL_Y_MAX_MM: float = REAR_CORNER_COLUMN_Y_MIN_MM  # 61.20 mm (clear of +X rear corner M1.4 column)
SPEAKER_WIRE_CHANNEL_Z_MAX_MM: float = 34.70  # 28.00 mm depth from Z=6.70 mm (+4.25 mm past speaker mid-height -> L/D = 5.60:1)
SPEAKER_WIRE_CHANNEL_CORNER_RADIUS_MM: float = 2.50  # Ø5.0 mm endmill -> 4.20 mm flat X=+37.60 mm wire-exit zone

# 2x integral Top Shell ceiling retention ribs (0 undercuts from -Z) + 2.00 mm compliant Poron preload pads (#176)
SPEAKER_RETENTION_RIB_X_SPANS_MM: tuple[tuple[float, float], ...] = (
    (-22.00, -14.00),
    (+14.00, +22.00),
)
SPEAKER_RETENTION_RIB_Y_MIN_MM: float = 44.75  # Inside flat Z=47.50 mm top crown (+1.91 mm behind Y=42.84 ramp)
SPEAKER_RETENTION_RIB_Y_MAX_MM: float = 46.35  # +0.75 mm rigid Al clearance to 47.10 mm WC-max speaker
SPEAKER_RETENTION_RIB_Z_MIN_MM: float = 40.00  # Overlaps upper 5.95 mm of speaker Z=[14.95, 45.95]
SPEAKER_RETENTION_RIB_CORNER_RADIUS_MM: float = 0.50  # Machinable vertical corner radius on ceiling retention ribs
SPEAKER_PRELOAD_PORON_THICKNESS_MM: float = 2.00  # 2x stacked 1.00 mm Rogers PORON 4701-30 pads (8.0 x 6.0 mm) on +Y rib face
SPEAKER_PRELOAD_PORON_TOL_MM: float = 0.10  # 2-ply 1.00 mm Poron thickness tolerance (+/-0.10 mm)
REAR_INNER_WEB_TOL_MM: float = 0.10  # Local rear web CNC tolerance (+/-0.10 mm per FAB-NOTES-CNC.txt)
SPEAKER_FRONT_Y_WC_MAX_MM: float = REAR_INNER_WEB_Y_MM - (SPEAKER_DEPTH_MM - SPEAKER_DEPTH_TOL_MM)  # 48.10 mm WC-min speaker

REAR_GRILLE_X_SPAN_MM: tuple[float, float] = (-24.00, +24.00)
REAR_GRILLE_Z_SPAN_MM: tuple[float, float] = (18.50, 38.50)
REAR_GRILLE_HOLE_DIAMETER_MM: float = 1.50
REAR_GRILLE_HEX_PITCH_MM: float = 2.35  # 0.85 mm ligament >= 0.80 mm PCBWay CNC & MJF floor (#304)

# ---------------------------------------------------------------------------
# 9. Bonus Gate 1 #22 Dock Test Coupon (54.0 x 22.0 x 22.0 mm Front Dock Slice)
# ---------------------------------------------------------------------------

DOCK_TEST_COUPON_SPEC: dict[str, float] = {
    "width_mm": 54.00,  # 49.00 mm rear bay -> +2.00 mm/side clearance for 45.00 mm shared OWO-MAG-001 keeper
    "depth_mm": 22.00,  # Y in [0.00, 22.00]
    "height_mm": 22.00,  # Z in [6.70, 28.70]
    "z_min_mm": DIFFUSER_TOP_Z_MM,
    "z_max_mm": DIFFUSER_TOP_Z_MM + 22.00,
    "wall_thickness_mm": 2.50,
}

# ---------------------------------------------------------------------------
# 10. Material Densities (g/cm^3) & Fusion Reference Parameters Manifest
# ---------------------------------------------------------------------------

MATERIAL_DENSITY_G_CM3: dict[str, float] = {
    "6061-T6_ALUMINUM": 2.70,
    "C36000_BRASS": 8.49,
    "POLYCARBONATE": 1.20,
    "AISI_1018_STEEL": 7.87,
    "HP_PA12_MJF": 1.01,
    "ALUMINOSILICATE_GLASS": 2.45,
}

# Registered in Fusion's User Parameters table as canonical script-synchronized design metadata
FUSION_USER_PARAMETERS: tuple[tuple[str, float, str, str], ...] = (
    ("W_BODY", TERMINAL_WIDTH_MM, "mm", "Locked ADR-0011 outer body width"),
    ("D_TERM", TERMINAL_DEPTH_MM, "mm", "Locked ADR-0011 V3 outer depth"),
    ("H_TERM", TERMINAL_HEIGHT_MM, "mm", "Locked ADR-0011 V3 crown height"),
    ("H_FRONT_WALL", FRONT_DOCK_WALL_HEIGHT_MM, "mm", "Vertical front dock wall height"),
    ("SLOPE_DEG", DISPLAY_RAMP_ANGLE_DEG, "deg", "Continuous unbroken AMOLED ramp angle"),
    ("Z_FOOT_GAP", SILICONE_DESK_GAP_MM, "mm", "Coplanar silicone desk gap"),
    ("Z_BRASS_SKIRT", BRASS_SKIRT_HEIGHT_MM, "mm", "Coplanar C36000 satin-brass skirt height"),
    ("Z_DIFFUSER", DIFFUSER_HEIGHT_MM, "mm", "Coplanar smoky PC Diffuser Rim height"),
    ("INSET_DIFFUSER", DIFFUSER_INSET_MM, "mm", "Architectural perimeter reveal inset"),
    ("T_WALL_SIDE", SHELL_SIDE_WALL_THICKNESS_MM, "mm", "Nominal CNC aluminum side wall thickness"),
    ("T_WALL_RAMP", RAMP_NORMAL_WALL_THICKNESS_MM, "mm", "Normal ramp wall behind Path B AMOLED pocket"),
    ("T_WEB_REAR", REAR_LOCAL_WEB_THICKNESS_MM, "mm", "Local rear wall web behind micro-dot grille"),
    ("R_CORNER_EXT", EXTERIOR_CORNER_RADIUS_MM, "mm", "Exterior vertical corner fillet radius"),
    ("R_CAVITY_INT", CAVITY_INTERNAL_FILLET_MM, "mm", "Internal CNC cavity vertical corner fillet"),
    ("Z_PCB_BOT", PCB_Z_BOTTOM_MM, "mm", "Co-leveled PCB bottom Z datum"),
    ("Z_PCB_TOP", PCB_Z_TOP_MM, "mm", "Co-leveled PCB top Z datum"),
    ("Y_PCB_ORIGIN", PCB_WORLD_Y_ORIGIN_MM, "mm", "PCB front edge world Y (locks J3 PTH at +9.730 mm)"),
    ("Z_POGO_CL", POGO_CONTACT_CENTERLINE_Z_MM, "mm", "True Mill-Max 829-22-005 plunger centerline Z"),
    ("W_POGO_CUTOUT", POGO_CUTOUT_WIDTH_MM, "mm", "Front 5-pin pogo cutout width"),
    ("W_DOCK_RECESS", DOCK_RECESS_WIDTH_MM, "mm", "Front dock alignment recess width (01 spec)"),
    ("H_DOCK_RECESS", DOCK_RECESS_HEIGHT_MM, "mm", "Front dock alignment recess height"),
    ("D_DOCK_RECESS", DOCK_RECESS_DEPTH_MM, "mm", "Front dock alignment recess depth"),
    ("X_MAGNET", MAGNET_X_OFFSET_MM, "mm", "Bilateral captive N52 magnet X offset"),
    ("Z_MAGNET", MAGNET_Z_CENTER_MM, "mm", "Captive N52 magnet center Z"),
    ("W_MAG_CHANNEL", MAGNET_CHANNEL_WIDTH_MM, "mm", "Bottom-loaded blind magnet U-channel width"),
    ("D_MAG_CHANNEL", MAGNET_CHANNEL_DEPTH_MM, "mm", "Bottom-loaded blind magnet U-channel depth"),
    ("T_MAG_SKIN", MAGNET_FRONT_SKIN_MM, "mm", "Solid 6061-T6 front aluminum skin over magnets"),
    ("D_AMOLED_T1", DISPLAY_OUTER_POCKET_DEPTH_MM, "mm", "Path B Tier-1 optical cover glass shelf depth"),
    ("D_AMOLED_T2", DISPLAY_INNER_CRADLE_DEPTH_MM, "mm", "Path B Tier-2 bare AMOLED cradle depth"),
    ("X_USBC_REAR", abs(REAR_USBC_X_OFFSETS_MM[0]), "mm", "Dual rear USB-C bilateral X offset"),
    ("Z_USBC_REAR", REAR_USBC_Z_CENTER_MM, "mm", "Dual rear USB-C GCT USB4105 true centerline Z"),
)


# ---------------------------------------------------------------------------
# 11. Pure Analytical Geometry, Grille, Clearances, Tolerance & DFM Functions
# ---------------------------------------------------------------------------

def outer_ramp_z_at_y(y_mm: float) -> float:
    """Return exterior top surface Z (mm) along Y in [0.0, TERMINAL_DEPTH_MM]."""
    if y_mm < 0.0 or y_mm > TERMINAL_DEPTH_MM:
        raise ValueError(f"y_mm must be inside [0.0, {TERMINAL_DEPTH_MM}], got {y_mm}")
    if y_mm <= DISPLAY_RAMP_RUN_MM:
        return FRONT_DOCK_WALL_HEIGHT_MM + y_mm * math.tan(DISPLAY_RAMP_ANGLE_RAD)
    return TERMINAL_HEIGHT_MM


def inner_ramp_z_at_y(y_mm: float) -> float:
    """Return internal cavity ceiling Z (mm) along Y in [0.0, TERMINAL_DEPTH_MM]."""
    if y_mm < 0.0 or y_mm > TERMINAL_DEPTH_MM:
        raise ValueError(f"y_mm must be inside [0.0, {TERMINAL_DEPTH_MM}], got {y_mm}")
    z_ramp_inner = (
        FRONT_DOCK_WALL_HEIGHT_MM
        + y_mm * math.tan(DISPLAY_RAMP_ANGLE_RAD)
        - (RAMP_NORMAL_WALL_THICKNESS_MM / math.cos(DISPLAY_RAMP_ANGLE_RAD))
    )
    return min(SHELL_INNER_CEILING_Z_MM, max(FRONT_KEEPER_BAY_CEILING_Z_MM, z_ramp_inner))


def boss_ramp_trim_z_at_y(y_mm: float) -> float:
    """Return the sloped boss-trim ceiling Z (mm) at y_mm, clamped >= FRONT_KEEPER_BAY_CEILING_Z_MM + 0.50.

    Lies BOSS_RAMP_TRIM_NORMAL_DEPTH_MM (2.60 mm) normal inside the outer 35.0 deg ramp so
    trimmed bosses penetrate 0.80 mm into the 3.40 mm ramp wall (zero undercut) while staying
    0.50 mm below the 2.10 mm Tier-2 AMOLED cradle floor and >= 0.50 mm above the flat front
    keeper bay ceiling (preventing any undercut at Y = 4.62 mm on webbed H1/H2 bosses).
    Raises ValueError if y_mm falls outside [0.0, TERMINAL_DEPTH_MM].
    """
    z_slope = outer_ramp_z_at_y(y_mm) - (BOSS_RAMP_TRIM_NORMAL_DEPTH_MM / math.cos(DISPLAY_RAMP_ANGLE_RAD))
    return max(FRONT_KEEPER_BAY_CEILING_Z_MM + 0.50, z_slope)


def compute_flank_rib_y_span(rib_z_mm: float) -> tuple[float, float]:
    """Return (y_front_mm, y_back_mm) for a machined horizontal flank rib at rib_z_mm."""
    if rib_z_mm < DIFFUSER_TOP_Z_MM + 2.0 or rib_z_mm > TERMINAL_HEIGHT_MM - 4.0:
        raise ValueError(f"rib_z_mm={rib_z_mm} outside valid shell flank range")
    y_back = TERMINAL_DEPTH_MM - 16.00  # 51.00 mm: +1.00 mm ahead of +X speaker wire-exit relief channel
    if rib_z_mm <= FRONT_DOCK_WALL_HEIGHT_MM - 0.80:
        y_front = 5.50
    else:
        y_front = ((rib_z_mm + 0.90) - FRONT_DOCK_WALL_HEIGHT_MM) / math.tan(DISPLAY_RAMP_ANGLE_RAD) + 4.60
    return (round(y_front, 4), round(y_back, 4))


def generate_rear_grille_hole_centers(
    pitch_x_mm: float = REAR_GRILLE_HEX_PITCH_MM,
) -> tuple[tuple[float, float], ...]:
    """Generate staggered hexagonal (X, Z) hole centers for the rear micro-dot grille."""
    pitch_x = pitch_x_mm
    pitch_z = pitch_x_mm * math.sin(math.radians(60.0))
    radius = REAR_GRILLE_HOLE_DIAMETER_MM * 0.5
    x_min, x_max = REAR_GRILLE_X_SPAN_MM
    z_min, z_max = REAR_GRILLE_Z_SPAN_MM

    centers: list[tuple[float, float]] = []
    row_idx = 0
    z_cursor = z_min + radius
    while z_cursor <= z_max - radius + 1e-6:
        row_offset = (pitch_x * 0.5) if (row_idx % 2 == 1) else 0.0
        x_cursor = x_min + radius + row_offset
        while x_cursor <= x_max - radius + 1e-6:
            centers.append((round(x_cursor, 4), round(z_cursor, 4)))
            x_cursor += pitch_x
        z_cursor += pitch_z
        row_idx += 1
    return tuple(centers)


def compute_rear_corner_bevel() -> dict[str, float]:
    """Compute exact rear-corner bevel geometry & clearances from WC speaker R2.0 corner to M1.4 screw."""
    rc_x = abs(REAR_CORNER_SCREW_XY_MM[0][0])
    rc_y = REAR_CORNER_SCREW_XY_MM[0][1]
    inner_half_width = TERMINAL_WIDTH_MM * 0.5 - SHELL_SIDE_WALL_THICKNESS_MM
    speaker_corner_r = 2.00
    speaker_wc_arc_cx = SPEAKER_MAX_WIDTH_MM * 0.5 - speaker_corner_r
    speaker_nom_arc_cx = SPEAKER_WIDTH_MM * 0.5 - speaker_corner_r
    speaker_arc_cy = (REAR_INNER_WEB_Y_MM - SPEAKER_FACTORY_EVA_GASKET_THICKNESS_MM) - speaker_corner_r
    dx = rc_x - speaker_wc_arc_cx
    dy = rc_y - speaker_arc_cy
    center_dist = math.hypot(dx, dy)
    nx = dx / center_dist
    ny = dy / center_dist
    offset = REAR_CORNER_BEVEL_SPEAKER_OFFSET_MM

    y_bevel = speaker_arc_cy + (offset - (inner_half_width - speaker_wc_arc_cx) * nx) / ny
    x_bevel = speaker_wc_arc_cx + (offset - (REAR_INNER_WEB_Y_MM - speaker_arc_cy) * ny) / nx
    x_at_speaker_arc_y = speaker_wc_arc_cx + offset / nx

    return {
        "nx": nx,
        "ny": ny,
        "center_dist_mm": center_dist,
        "y_bevel_at_side_wall_mm": y_bevel,
        "x_bevel_at_rear_web_mm": x_bevel,
        "x_at_speaker_arc_y_mm": round(x_at_speaker_arc_y, 4),
        "speaker_wc_gap_mm": offset - speaker_corner_r,
        "speaker_nom_gap_mm": offset + (speaker_wc_arc_cx - speaker_nom_arc_cx) * nx - speaker_corner_r,
        "tap_minor_radial_wall_mm": center_dist - offset - REAR_CORNER_TAP_DRILL_MM * 0.5,
        "tap_major_radial_wall_mm": center_dist - offset - REAR_CORNER_THREAD_NOMINAL_MM * 0.5,
    }


REAR_CORNER_COLUMN_INNER_X_MM: float = round(compute_rear_corner_bevel()["x_at_speaker_arc_y_mm"], 2)


def compute_rear_speaker_clearances() -> dict[str, float]:
    """Compute exact analytical clearances for Same Sky CES-693118-34L200 inside V3 shell."""
    d_to_outer_ramp = (
        SPEAKER_FRONT_Y_MM * math.sin(DISPLAY_RAMP_ANGLE_RAD)
        - (SPEAKER_Z_TOP_MM - FRONT_DOCK_WALL_HEIGHT_MM) * math.cos(DISPLAY_RAMP_ANGLE_RAD)
    )
    normal_to_inner_ramp = d_to_outer_ramp - RAMP_NORMAL_WALL_THICKNESS_MM
    to_inner_ceiling = SHELL_INNER_CEILING_Z_MM - SPEAKER_Z_TOP_MM
    inner_cavity_width = TERMINAL_WIDTH_MM - 2.0 * SHELL_SIDE_WALL_THICKNESS_MM
    side_x_per_side = (inner_cavity_width - SPEAKER_WIDTH_MM) * 0.5
    above_usbc_portal = SPEAKER_Z_BOTTOM_MM - REAR_USBC_PORTAL_TOP_Z_MM
    above_mated_jst = SPEAKER_Z_BOTTOM_MM - MATED_JST_GH_TOP_Z_MM
    rear_col_wc = REAR_CORNER_COLUMN_INNER_X_MM - SPEAKER_MAX_WIDTH_MM * 0.5
    rear_col_nom = REAR_CORNER_COLUMN_INNER_X_MM - SPEAKER_WIDTH_MM * 0.5
    wire_exit_wc = SPEAKER_WIRE_CHANNEL_X_MAX_MM - SPEAKER_MAX_WIDTH_MM * 0.5
    retention_rib_wc = SPEAKER_FRONT_Y_WC_MM - SPEAKER_RETENTION_RIB_Y_MAX_MM

    return {
        "normal_to_inner_ramp_mm": round(normal_to_inner_ramp, 4),
        "horizontal_to_inner_ramp_mm": round(normal_to_inner_ramp / math.sin(DISPLAY_RAMP_ANGLE_RAD), 4),
        "to_inner_ceiling_mm": round(to_inner_ceiling, 4),
        "side_x_per_side_mm": round(side_x_per_side, 4),
        "above_usbc_overmold_portal_mm": round(above_usbc_portal, 4),
        "above_mated_jst_gh_mm": round(above_mated_jst, 4),
        "rear_corner_column_wc_per_side_mm": round(rear_col_wc, 4),
        "rear_corner_column_nom_per_side_mm": round(rear_col_nom, 4),
        "wire_exit_wc_mm": round(wire_exit_wc, 4),
        "retention_rib_wc_gap_mm": round(retention_rib_wc, 4),
    }


def _rss(tolerances: tuple[float, ...]) -> float:
    return math.sqrt(sum(t * t for t in tolerances))


def _box_to_box_signed_clearance(
    a_bounds: tuple[float, float, float, float],
    b_bounds: tuple[float, float, float, float],
) -> float:
    """Return Euclidean clearance (>0) between two 2D AABBs, or negative penetration depth when overlapping."""
    ax0, ay0, ax1, ay1 = a_bounds
    bx0, by0, bx1, by1 = b_bounds
    dx = max(bx0 - ax1, ax0 - bx1)
    dy = max(by0 - ay1, ay0 - by1)
    if dx > 0.0 and dy > 0.0:
        return math.hypot(dx, dy)
    return max(dx, dy)


def _point_to_box_signed_clearance(
    px: float, py: float, radius: float, box_bounds: tuple[float, float, float, float]
) -> float:
    """Return signed clearance (>0 clear, <=0 overlapping) between a circle and a 2D AABB."""
    bx0, by0, bx1, by1 = box_bounds
    dx = max(bx0 - px, 0.0, px - bx1)
    dy = max(by0 - py, 0.0, py - by1)
    if dx > 0.0 or dy > 0.0:
        return math.hypot(dx, dy) - radius
    return -min(px - bx0, bx1 - px, py - by0, by1 - py) - radius


def compute_thermal_tim_pad_clearances() -> dict[str, float]:
    """Compute exact 2D XY clearances from the Brass Base thermal TIM pad to all keepouts (#184)."""
    tim_box = (
        THERMAL_TIM_PAD_X_MIN_MM,
        THERMAL_TIM_PAD_Y_MIN_MM,
        THERMAL_TIM_PAD_X_MAX_MM,
        THERMAL_TIM_PAD_Y_MAX_MM,
    )
    rf_box = (
        BRASS_RF_POCKET_X_MIN_MM,
        BRASS_RF_POCKET_Y_MIN_MM,
        BRASS_RF_POCKET_X_MAX_MM,
        BRASS_RF_POCKET_Y_MAX_MM,
    )
    pogo_box = (
        -BRASS_POGO_POCKET_WIDTH_MM * 0.5,
        BRASS_POGO_POCKET_Y_MIN_MM,
        +BRASS_POGO_POCKET_WIDTH_MM * 0.5,
        BRASS_POGO_POCKET_Y_MAX_MM,
    )
    rf_clearance = _box_to_box_signed_clearance(tim_box, rf_box)
    pogo_clearance = _box_to_box_signed_clearance(tim_box, pogo_box)
    standoff_clearance = min(
        _point_to_box_signed_clearance(hx, hy, PCB_STANDOFF_OD_MM * 0.5, tim_box)
        for hx, hy in PCB_MOUNTING_HOLES_WORLD_XY_MM
    )
    bcu_testpad_clearance = min(
        _point_to_box_signed_clearance(tx, ty, PCB_BCU_RECOVERY_PAD_RADIUS_MM, tim_box)
        for tx, ty in PCB_BCU_RECOVERY_PADS_WORLD_XY_MM
    )
    rgb_led_clearance = min(
        _box_to_box_signed_clearance(
            tim_box,
            (
                lx - PCB_RGB_LED_HALF_EXTENT_MM,
                ly - PCB_RGB_LED_HALF_EXTENT_MM,
                lx + PCB_RGB_LED_HALF_EXTENT_MM,
                ly + PCB_RGB_LED_HALF_EXTENT_MM,
            ),
        )
        for lx, ly in PCB_RGB_LEDS_WORLD_XY_MM
    )
    usbc_stakes_clearance = min(
        _box_to_box_signed_clearance(
            tim_box,
            (port_x - 5.50, PCB_USBC_STAKES_WORLD_Y_MIN_MM, port_x + 5.50, PCB_WORLD_Y_MAX_MM),
        )
        for port_x in REAR_USBC_X_OFFSETS_MM
    )
    usbc_cradle_clearance = min(
        _box_to_box_signed_clearance(
            tim_box,
            (
                port_x - BRASS_USBC_CRADLE_OUTER_HALF_W_MM,
                BRASS_USBC_CRADLE_Y_MIN_MM,
                port_x + BRASS_USBC_CRADLE_OUTER_HALF_W_MM,
                BRASS_USBC_CRADLE_Y_MAX_MM,
            ),
        )
        for port_x in REAR_USBC_X_OFFSETS_MM
    )
    ballast_edge_margin = min(
        THERMAL_TIM_PAD_X_MIN_MM - (-BRASS_BALLAST_WIDTH_MM * 0.5),
        (BRASS_BALLAST_WIDTH_MM * 0.5) - THERMAL_TIM_PAD_X_MAX_MM,
        THERMAL_TIM_PAD_Y_MIN_MM - BRASS_BALLAST_Y_MIN_MM,
        BRASS_BALLAST_Y_MAX_MM - THERMAL_TIM_PAD_Y_MAX_MM,
    )
    return {
        "rf_pocket_clearance_mm": round(rf_clearance, 4),
        "pogo_pocket_clearance_mm": round(pogo_clearance, 4),
        "min_standoff_clearance_mm": round(standoff_clearance, 4),
        "min_bcu_testpad_clearance_mm": round(bcu_testpad_clearance, 4),
        "usbc_stakes_clearance_mm": round(usbc_stakes_clearance, 4),
        "min_rgb_led_clearance_mm": round(rgb_led_clearance, 4),
        "usbc_cradle_clearance_mm": round(usbc_cradle_clearance, 4),
        "ballast_edge_margin_mm": round(ballast_edge_margin, 4),
    }


def compute_tolerance_stackups() -> dict[str, dict[str, float]]:
    """Compute all critical 1D/2D RSS and worst-case tolerance stackups from exact world datums."""
    # 1. Coplanar RGB Light Bar (Z = 4.50 and Z = 6.70 mm across docked Terminal/Pad seam, honest unpaired & paired RSS #188/#304)
    z450_unit_tols = (
        PLINTH_SILICONE_SHEET_TOL_MM,
        PLINTH_SILICONE_PSA_TOL_MM,
        PLINTH_FOOT_POCKET_TOL_MM,
        PLINTH_BRASS_SKIRT_TOL_MM,
    )
    z670_unit_tols = z450_unit_tols + (PLINTH_DIFFUSER_PC_TOL_MM,)
    z450_unit_rss = _rss(z450_unit_tols)
    z670_unit_rss = _rss(z670_unit_tols)
    z450_paired_tols = (
        PLINTH_SILICONE_SAME_LOT_TOL_MM,
        PLINTH_SILICONE_PSA_TOL_MM,
        PLINTH_FOOT_POCKET_TOL_MM,
        PLINTH_BRASS_SKIRT_TOL_MM,
    )
    z670_paired_tols = z450_paired_tols + (PLINTH_DIFFUSER_PC_TOL_MM,)
    z450_paired_unit_rss = _rss(z450_paired_tols)
    z670_paired_unit_rss = _rss(z670_paired_tols)

    # 2. Path B Two-Tier Stepped AMOLED Flushness (decoupled from +/-0.10 mm bare panel)
    amoled_nominal_step = (
        DISPLAY_COVER_GLASS_THICKNESS_MM + DISPLAY_VHB_THICKNESS_MM - DISPLAY_OUTER_POCKET_DEPTH_MM
    )
    amoled_tols = (
        DISPLAY_OUTER_POCKET_DEPTH_TOL_MM,
        DISPLAY_VHB_THICKNESS_TOL_MM,
        DISPLAY_COVER_GLASS_THICKNESS_TOL_MM,
        DISPLAY_ANODIZE_DIFF_TOL_MM,
    )
    amoled_rss = _rss(amoled_tols)
    amoled_wc = sum(amoled_tols)

    # 2b. Path B Tier-2 Rear Gap (AB-J240-A800R Note 7 > 0.30 mm) & 1.00 mm Poron Compression (0% < C < 50%, #176)
    # Glass bottom rests on VHB at depth = Tier-1 depth - VHB thickness (Tier-1 and Tier-2 share the same
    # Setup 2 anodize bath, so anodize build cancels between the two pocket floors).
    glass_bottom_nom = DISPLAY_OUTER_POCKET_DEPTH_MM - DISPLAY_VHB_THICKNESS_MM
    glass_bottom_wc_min = (
        (DISPLAY_OUTER_POCKET_DEPTH_MM - DISPLAY_OUTER_POCKET_DEPTH_TOL_MM)
        - (DISPLAY_VHB_THICKNESS_MM + DISPLAY_VHB_THICKNESS_TOL_MM)
    )
    glass_bottom_wc_max = (
        (DISPLAY_OUTER_POCKET_DEPTH_MM + DISPLAY_OUTER_POCKET_DEPTH_TOL_MM)
        - (DISPLAY_VHB_THICKNESS_MM - DISPLAY_VHB_THICKNESS_TOL_MM)
    )
    tier2_depth_wc_min = DISPLAY_INNER_CRADLE_DEPTH_MM - DISPLAY_INNER_CRADLE_DEPTH_TOL_MM
    tier2_depth_wc_max = DISPLAY_INNER_CRADLE_DEPTH_MM + DISPLAY_INNER_CRADLE_DEPTH_TOL_MM
    panel_min_body = DISPLAY_PANEL_THICKNESS_MM - DISPLAY_PANEL_THICKNESS_TOL_MM
    panel_max_body = DISPLAY_PANEL_THICKNESS_MM + DISPLAY_PANEL_THICKNESS_TOL_MM
    rear_gap_nom = DISPLAY_INNER_CRADLE_DEPTH_MM - glass_bottom_nom - DISPLAY_PANEL_THICKNESS_MM
    rear_gap_rss = _rss((
        DISPLAY_INNER_CRADLE_DEPTH_TOL_MM,
        DISPLAY_OUTER_POCKET_DEPTH_TOL_MM,
        DISPLAY_VHB_THICKNESS_TOL_MM,
        DISPLAY_PANEL_THICKNESS_TOL_MM,
    ))
    rear_gap_rss_min = rear_gap_nom - rear_gap_rss
    rear_gap_rss_max = rear_gap_nom + rear_gap_rss
    rear_gap_wc_min = tier2_depth_wc_min - glass_bottom_wc_max - panel_max_body
    rear_gap_wc_max = tier2_depth_wc_max - glass_bottom_wc_min - panel_min_body
    folded_fpc_wc_min = tier2_depth_wc_min - glass_bottom_wc_max - DISPLAY_PANEL_FOLDED_FPC_MAX_MM
    poron_nom_compression_pct = (DISPLAY_PORON_THICKNESS_MM - rear_gap_nom) / DISPLAY_PORON_THICKNESS_MM * 100.0
    poron_rss_min_compression_pct = (DISPLAY_PORON_THICKNESS_MM - rear_gap_rss_max) / DISPLAY_PORON_THICKNESS_MM * 100.0
    poron_rss_max_compression_pct = (DISPLAY_PORON_THICKNESS_MM - rear_gap_rss_min) / DISPLAY_PORON_THICKNESS_MM * 100.0
    poron_wc_min_compression_pct = (DISPLAY_PORON_THICKNESS_MM - rear_gap_wc_max) / DISPLAY_PORON_THICKNESS_MM * 100.0
    poron_wc_max_compression_pct = (DISPLAY_PORON_THICKNESS_MM - rear_gap_wc_min) / DISPLAY_PORON_THICKNESS_MM * 100.0
    # Optional 0.10-0.15 mm OCA (3M 8146-5) sensitivity check
    oca_rear_gap_nom = rear_gap_nom - DISPLAY_OCA_OPTIONAL_THICKNESS_MM
    oca_rear_gap_rss = _rss((
        DISPLAY_INNER_CRADLE_DEPTH_TOL_MM,
        DISPLAY_OUTER_POCKET_DEPTH_TOL_MM,
        DISPLAY_VHB_THICKNESS_TOL_MM,
        DISPLAY_PANEL_THICKNESS_TOL_MM,
        DISPLAY_OCA_OPTIONAL_THICKNESS_TOL_MM,
    ))
    oca_rear_gap_rss_min = oca_rear_gap_nom - oca_rear_gap_rss
    oca_rear_gap_wc_min = rear_gap_wc_min - (DISPLAY_OCA_OPTIONAL_THICKNESS_MM + DISPLAY_OCA_OPTIONAL_THICKNESS_TOL_MM)
    oca_poron_nom_compression_pct = (
        (DISPLAY_PORON_THICKNESS_MM - oca_rear_gap_nom) / DISPLAY_PORON_THICKNESS_MM * 100.0
    )

    # 2c. Rear speaker CES-693118 compliant preload stack (2.00 mm Poron on ribs + T1.0 mm factory EVA, #176)
    # Includes speaker depth (+/-0.50 mm), rear CNC web (+/-0.10 mm), and 2-ply Poron (+/-0.10 mm) tolerances.
    spk_rib_gap_nom = SPEAKER_FRONT_Y_MM - SPEAKER_RETENTION_RIB_Y_MAX_MM
    spk_rib_gap_wc_min = SPEAKER_FRONT_Y_WC_MM - SPEAKER_RETENTION_RIB_Y_MAX_MM
    spk_rib_gap_wc_max = SPEAKER_FRONT_Y_WC_MAX_MM - SPEAKER_RETENTION_RIB_Y_MAX_MM
    spk_compliant_total = SPEAKER_PRELOAD_PORON_THICKNESS_MM + SPEAKER_FACTORY_EVA_GASKET_THICKNESS_MM
    spk_preload_nom_mm = SPEAKER_PRELOAD_PORON_THICKNESS_MM - spk_rib_gap_nom
    spk_preload_rss_tol = _rss((SPEAKER_DEPTH_TOL_MM, REAR_INNER_WEB_TOL_MM, SPEAKER_PRELOAD_PORON_TOL_MM))
    spk_preload_wc_tol = SPEAKER_DEPTH_TOL_MM + REAR_INNER_WEB_TOL_MM + SPEAKER_PRELOAD_PORON_TOL_MM
    spk_preload_wc_min_mm = spk_preload_nom_mm - spk_preload_wc_tol
    spk_preload_wc_max_mm = spk_preload_nom_mm + spk_preload_wc_tol
    spk_combined_nom_pct = spk_preload_nom_mm / spk_compliant_total * 100.0
    spk_combined_wc_min_pct = spk_preload_wc_min_mm / spk_compliant_total * 100.0
    spk_combined_wc_max_pct = spk_preload_wc_max_mm / spk_compliant_total * 100.0

    # 3. 5-Pin Mill-Max 829 -> #11/#29 Pad Mill-Max 399 Axial Compression (real IPC/Mill-Max model, #175)
    nominal_pogo_compression = round(PAD_399_TARGET_WORLD_Y_MM - POGO_FREE_TIP_WORLD_Y_MM, 4)
    pogo_axial_contributors = {
        "mill_max_829_plunger_length_mm": POGO_MILL_MAX_829_PLUNGER_LENGTH_TOL_MM,
        "mill_max_399_target_length_mm": POGO_MILL_MAX_399_TARGET_LENGTH_TOL_MM,
        "pad_399_pth_solder_float_y_mm": POGO_PAD_399_SOLDER_FLOAT_JIG_MM,
        "term_829_npth_y_play_mm": POGO_TERM_829_NPTH_PLAY_Y_MM,
        "term_cnc_pcb_y_datum_mm": POGO_CNC_PCB_Y_DATUM_TOL_MM,
        "pad_cnc_pcb_y_datum_mm": POGO_CNC_PCB_Y_DATUM_TOL_MM,
        "dock_seam_axial_seating_mm": POGO_DOCK_SEAM_AXIAL_SEATING_TOL_MM,
    }
    pogo_axial_unfixtured_contributors = dict(
        pogo_axial_contributors,
        pad_399_pth_solder_float_y_mm=POGO_PAD_399_SOLDER_FLOAT_FREEHAND_MM,
    )
    pogo_axial_rss = _rss(tuple(pogo_axial_contributors.values()))
    pogo_axial_wc = sum(pogo_axial_contributors.values())
    pogo_axial_unfix_rss = _rss(tuple(pogo_axial_unfixtured_contributors.values()))
    pogo_axial_unfix_wc = sum(pogo_axial_unfixtured_contributors.values())

    # 4. 5-Pin Pogo Radial Alignment (X & Z, allowable = (1.829 - 1.067) / 2 = +/-0.381 mm, #175)
    tongue_slip_x = round(0.5 * (DOCK_RECESS_WIDTH_MM - PAD_TONGUE_WIDTH_MM), 4)
    tongue_slip_z = round(0.5 * (DOCK_RECESS_HEIGHT_MM - PAD_TONGUE_HEIGHT_MM), 4)
    pogo_radial_x_contributors = {
        "tongue_recess_x_slip_mm": tongue_slip_x,
        "term_cnc_pcb_x_datum_mm": POGO_CNC_PCB_X_DATUM_TOL_MM,
        "pad_cnc_pcb_x_datum_mm": POGO_CNC_PCB_X_DATUM_TOL_MM,
        "term_829_npth_x_play_mm": POGO_TERM_829_NPTH_PLAY_X_MM,
        "pad_399_pth_solder_float_x_mm": POGO_PAD_399_SOLDER_FLOAT_JIG_MM,
        "mill_max_pin_pos_x_mm": POGO_MILL_MAX_PIN_POS_TOL_MM,
    }
    pad_399_tilt_jig_mm = round(PAD_399_TARGET_FROM_PTH_MM * math.tan(math.radians(POGO_PAD_399_PITCH_TILT_JIG_DEG)), 4)
    pad_399_tilt_freehand_mm = round(
        PAD_399_TARGET_FROM_PTH_MM * math.tan(math.radians(POGO_PAD_399_PITCH_TILT_FREEHAND_DEG)), 4
    )
    term_829_tilt_mm = round(POGO_PTH_TO_FREE_TIP_MM * math.tan(math.radians(POGO_TERM_829_PITCH_TILT_DEG)), 4)
    pogo_radial_z_contributors = {
        "tongue_recess_z_slip_mm": tongue_slip_z,
        "term_cnc_z_datum_mm": POGO_CNC_PCB_Z_DATUM_TOL_MM,
        "pad_cnc_z_datum_mm": POGO_CNC_PCB_Z_DATUM_TOL_MM,
        "term_fr4_pcb_thickness_mm": POGO_FR4_THICKNESS_TOL_CONTROLLED_MM,
        "pad_fr4_pcb_thickness_mm": POGO_FR4_THICKNESS_TOL_CONTROLLED_MM,
        "mill_max_829_insulator_height_mm": POGO_MILL_MAX_829_INSULATOR_TOL_MM,
        "mill_max_399_insulator_height_mm": POGO_MILL_MAX_399_INSULATOR_TOL_MM,
        "pad_399_pth_solder_float_z_mm": POGO_PAD_399_SOLDER_FLOAT_JIG_MM,
        "pad_399_pitch_tilt_z_mm": pad_399_tilt_jig_mm,
        "term_829_pitch_tilt_z_mm": term_829_tilt_mm,
    }
    pogo_radial_z_unmitigated = dict(
        pogo_radial_z_contributors,
        term_fr4_pcb_thickness_mm=POGO_FR4_THICKNESS_TOL_STANDARD_MM,
        pad_fr4_pcb_thickness_mm=POGO_FR4_THICKNESS_TOL_STANDARD_MM,
        pad_399_pth_solder_float_z_mm=POGO_PAD_399_SOLDER_FLOAT_FREEHAND_MM,
        pad_399_pitch_tilt_z_mm=pad_399_tilt_freehand_mm,
    )
    pogo_radial_z_top_referenced = dict(
        pogo_radial_z_contributors,
        term_fr4_pcb_thickness_mm=0.000,
        pad_fr4_pcb_thickness_mm=0.000,
    )
    pogo_radial_x_rss = _rss(tuple(pogo_radial_x_contributors.values()))
    pogo_radial_x_wc = sum(pogo_radial_x_contributors.values())
    pogo_radial_z_rss = _rss(tuple(pogo_radial_z_contributors.values()))
    pogo_radial_z_wc = sum(pogo_radial_z_contributors.values())
    pogo_radial_z_unmit_rss = _rss(tuple(pogo_radial_z_unmitigated.values()))
    pogo_radial_z_unmit_wc = sum(pogo_radial_z_unmitigated.values())
    pogo_radial_z_topref_rss = _rss(tuple(pogo_radial_z_top_referenced.values()))
    pogo_radial_z_topref_wc = sum(pogo_radial_z_top_referenced.values())
    pogo_radial_2d_rss = math.hypot(pogo_radial_x_rss, pogo_radial_z_rss)

    # 5. Silicone Thermal TIM Pad Compression across Brass Ballast Z=5.20..PCB Z=7.30 mm (#184)
    tim_gap_nom = THERMAL_TIM_PAD_Z_TOP_COMPRESSED_MM - THERMAL_TIM_PAD_Z_BOTTOM_MM
    tim_gap_wc_tol = THERMAL_TIM_PAD_CNC_STEP_TOL_MM + THERMAL_TIM_PAD_PCB_BOW_TOL_MM
    tim_gap_wc_min = tim_gap_nom - tim_gap_wc_tol
    tim_gap_wc_max = tim_gap_nom + tim_gap_wc_tol
    tim_nom_pct = (THERMAL_TIM_PAD_THICKNESS_MM - tim_gap_nom) / THERMAL_TIM_PAD_THICKNESS_MM * 100.0
    tim_gap_wc_min_pct = (THERMAL_TIM_PAD_THICKNESS_MM - tim_gap_wc_max) / THERMAL_TIM_PAD_THICKNESS_MM * 100.0
    tim_gap_wc_max_pct = (THERMAL_TIM_PAD_THICKNESS_MM - tim_gap_wc_min) / THERMAL_TIM_PAD_THICKNESS_MM * 100.0
    tim_full_rss_tol = _rss((
        THERMAL_TIM_PAD_THICKNESS_TOL_MM,
        THERMAL_TIM_PAD_CNC_STEP_TOL_MM,
        THERMAL_TIM_PAD_PCB_BOW_TOL_MM,
    ))
    tim_full_rss_min_pct = (
        (THERMAL_TIM_PAD_THICKNESS_MM - tim_gap_nom - tim_full_rss_tol) / THERMAL_TIM_PAD_THICKNESS_MM * 100.0
    )
    tim_full_rss_max_pct = (
        (THERMAL_TIM_PAD_THICKNESS_MM - tim_gap_nom + tim_full_rss_tol) / THERMAL_TIM_PAD_THICKNESS_MM * 100.0
    )
    tim_t_min = THERMAL_TIM_PAD_THICKNESS_MM - THERMAL_TIM_PAD_THICKNESS_TOL_MM
    tim_t_max = THERMAL_TIM_PAD_THICKNESS_MM + THERMAL_TIM_PAD_THICKNESS_TOL_MM
    tim_full_wc_min_pct = (tim_t_min - tim_gap_wc_max) / tim_t_min * 100.0
    tim_full_wc_max_pct = (tim_t_max - tim_gap_wc_min) / tim_t_max * 100.0

    return {
        "light_bar_z450_step": {
            "unit_rss_mm": round(z450_unit_rss, 4),
            "relative_rss_mm": round(z450_unit_rss * math.sqrt(2.0), 4),
            "unpaired_relative_rss_mm": round(z450_unit_rss * math.sqrt(2.0), 4),
            "paired_same_lot_relative_rss_mm": round(z450_paired_unit_rss * math.sqrt(2.0), 4),
            "relative_wc_mm": round(sum(z450_unit_tols) * 2.0, 4),
        },
        "light_bar_z670_step": {
            "unit_rss_mm": round(z670_unit_rss, 4),
            "relative_rss_mm": round(z670_unit_rss * math.sqrt(2.0), 4),
            "unpaired_relative_rss_mm": round(z670_unit_rss * math.sqrt(2.0), 4),
            "paired_same_lot_relative_rss_mm": round(z670_paired_unit_rss * math.sqrt(2.0), 4),
            "relative_wc_mm": round(sum(z670_unit_tols) * 2.0, 4),
        },
        "amoled_path_b_flushness": {
            "nominal_step_mm": round(amoled_nominal_step, 4),
            "rss_mm": round(amoled_rss, 4),
            "wc_min_mm": round(amoled_nominal_step - amoled_wc, 4),
            "wc_max_mm": round(amoled_nominal_step + amoled_wc, 4),
        },
        "amoled_tier2_rear_gap": {
            "glass_bottom_nom_mm": round(glass_bottom_nom, 4),
            "glass_bottom_wc_min_mm": round(glass_bottom_wc_min, 4),
            "glass_bottom_wc_max_mm": round(glass_bottom_wc_max, 4),
            "nominal_gap_mm": round(rear_gap_nom, 4),
            "rss_min_gap_mm": round(rear_gap_rss_min, 4),
            "rss_max_gap_mm": round(rear_gap_rss_max, 4),
            "wc_min_gap_mm": round(rear_gap_wc_min, 4),
            "wc_max_gap_mm": round(rear_gap_wc_max, 4),
            "nom_poron_compression_pct": round(poron_nom_compression_pct, 2),
            "rss_min_poron_compression_pct": round(poron_rss_min_compression_pct, 2),
            "rss_max_poron_compression_pct": round(poron_rss_max_compression_pct, 2),
            "wc_min_poron_compression_pct": round(poron_wc_min_compression_pct, 2),
            "wc_max_poron_compression_pct": round(poron_wc_max_compression_pct, 2),
            "folded_fpc_wc_min_gap_mm": round(folded_fpc_wc_min, 4),
            "oca_optional_nominal_gap_mm": round(oca_rear_gap_nom, 4),
            "oca_optional_rss_min_gap_mm": round(oca_rear_gap_rss_min, 4),
            "oca_optional_wc_min_gap_mm": round(oca_rear_gap_wc_min, 4),
            "oca_optional_nom_poron_compression_pct": round(oca_poron_nom_compression_pct, 2),
            "note7_min_gap_mm": DISPLAY_NOTE7_MIN_BACK_GAP_MM,
            "min_poron_compression_pct": DISPLAY_PORON_MIN_COMPRESSION_PCT,
            "max_poron_compression_pct": DISPLAY_PORON_MAX_COMPRESSION_PCT,
        },
        "rear_speaker_eva_preload": {
            "rib_rigid_gap_nom_mm": round(spk_rib_gap_nom, 4),
            "rib_rigid_gap_wc_min_mm": round(spk_rib_gap_wc_min, 4),
            "rib_rigid_gap_wc_max_mm": round(spk_rib_gap_wc_max, 4),
            "preload_poron_thickness_mm": SPEAKER_PRELOAD_PORON_THICKNESS_MM,
            "preload_nom_mm": round(spk_preload_nom_mm, 4),
            "preload_wc_min_mm": round(spk_preload_wc_min_mm, 4),
            "preload_wc_max_mm": round(spk_preload_wc_max_mm, 4),
            "combined_stack_nom_compression_pct": round(spk_combined_nom_pct, 2),
            "combined_stack_wc_min_compression_pct": round(spk_combined_wc_min_pct, 2),
            "combined_stack_wc_max_compression_pct": round(spk_combined_wc_max_pct, 2),
        },
        "pogo_axial_compression": {
            "terminal_pth_world_y_mm": POGO_PTH_WORLD_Y_MM,
            "free_tip_world_y_mm": POGO_FREE_TIP_WORLD_Y_MM,
            "pad_target_world_y_mm": PAD_399_TARGET_WORLD_Y_MM,
            "nominal_compression_mm": nominal_pogo_compression,
            "rss_mm": round(pogo_axial_rss, 4),
            "rss_min_mm": round(nominal_pogo_compression - pogo_axial_rss, 4),
            "rss_max_mm": round(nominal_pogo_compression + pogo_axial_rss, 4),
            "wc_mm": round(pogo_axial_wc, 4),
            "wc_min_mm": round(nominal_pogo_compression - pogo_axial_wc, 4),
            "wc_max_mm": round(nominal_pogo_compression + pogo_axial_wc, 4),
            "unfixtured_rss_mm": round(pogo_axial_unfix_rss, 4),
            "unfixtured_wc_min_mm": round(nominal_pogo_compression - pogo_axial_unfix_wc, 4),
            "unfixtured_wc_max_mm": round(nominal_pogo_compression + pogo_axial_unfix_wc, 4),
            "contributors_mm": pogo_axial_contributors,
        },
        "pogo_radial_alignment": {
            "allowable_mm": POGO_RADIAL_ALLOWABLE_MM,
            "rss_mm": round(pogo_radial_2d_rss, 4),
            "wc_mm": round(pogo_radial_z_wc, 4),
            "x_rss_mm": round(pogo_radial_x_rss, 4),
            "x_wc_mm": round(pogo_radial_x_wc, 4),
            "z_rss_mm": round(pogo_radial_z_rss, 4),
            "z_wc_mm": round(pogo_radial_z_wc, 4),
            "z_unmitigated_rss_mm": round(pogo_radial_z_unmit_rss, 4),
            "z_unmitigated_wc_mm": round(pogo_radial_z_unmit_wc, 4),
            "z_top_referenced_rss_mm": round(pogo_radial_z_topref_rss, 4),
            "z_top_referenced_wc_mm": round(pogo_radial_z_topref_wc, 4),
            "x_contributors_mm": pogo_radial_x_contributors,
            "z_contributors_mm": pogo_radial_z_contributors,
        },
        "thermal_tim_pad_compression": {
            "nominal_gap_mm": round(tim_gap_nom, 4),
            "gap_wc_min_mm": round(tim_gap_wc_min, 4),
            "gap_wc_max_mm": round(tim_gap_wc_max, 4),
            "pad_thickness_mm": THERMAL_TIM_PAD_THICKNESS_MM,
            "pad_thickness_tol_mm": THERMAL_TIM_PAD_THICKNESS_TOL_MM,
            "nominal_compression_pct": round(tim_nom_pct, 2),
            "gap_wc_min_compression_pct": round(tim_gap_wc_min_pct, 2),
            "gap_wc_max_compression_pct": round(tim_gap_wc_max_pct, 2),
            "full_rss_min_compression_pct": round(tim_full_rss_min_pct, 2),
            "full_rss_max_compression_pct": round(tim_full_rss_max_pct, 2),
            "full_wc_min_compression_pct": round(tim_full_wc_min_pct, 2),
            "full_wc_max_compression_pct": round(tim_full_wc_max_pct, 2),
        },
    }


def run_3axis_dfm_audit() -> dict[str, Any]:
    """Run deterministic 3-axis CNC & sheet-metal DFM checks with dynamic undercut accounting."""
    checks: list[tuple[str, bool, str, bool]] = []  # (name, passed, detail, is_undercut_check)

    flank_remaining = SHELL_SIDE_WALL_THICKNESS_MM - FLANK_RIB_DEPTH_MM
    checks.append((
        "flank_rib_remaining_wall",
        flank_remaining >= 1.35,
        f"Remaining side wall behind 6x ribs = {flank_remaining:.2f} mm (min 1.35 mm)",
        False,
    ))
    amoled_floor = RAMP_NORMAL_WALL_THICKNESS_MM - DISPLAY_INNER_CRADLE_DEPTH_MM
    checks.append((
        "amoled_tier2_remaining_floor",
        amoled_floor >= 1.20,
        f"Solid 6061 floor under Tier-2 AMOLED cradle = {amoled_floor:.2f} mm (min 1.20 mm)",
        False,
    ))
    stackups = compute_tolerance_stackups()
    flushness = stackups["amoled_path_b_flushness"]
    rear_gap = stackups["amoled_tier2_rear_gap"]
    checks.append((
        "amoled_path_b_flushness",
        flushness["rss_mm"] <= 0.10 and flushness["nominal_step_mm"] <= 0.0,
        (
            f"Path B glass flushness = {flushness['nominal_step_mm']:+.3f} +/- {flushness['rss_mm']:.3f} mm RSS "
            f"(target <= 0.000 nom, <= +/-0.100 mm RSS)"
        ),
        False,
    ))
    checks.append((
        "amoled_note7_rear_gap",
        rear_gap["wc_min_gap_mm"] > DISPLAY_NOTE7_MIN_BACK_GAP_MM
        and rear_gap["folded_fpc_wc_min_gap_mm"] > DISPLAY_NOTE7_MIN_BACK_GAP_MM,
        (
            f"Tier-2 rear gap WC = {rear_gap['wc_min_gap_mm']:.3f} mm (1.00 mm body) / "
            f"{rear_gap['folded_fpc_wc_min_gap_mm']:.3f} mm (1.10 mm folded FPC) > {DISPLAY_NOTE7_MIN_BACK_GAP_MM:.2f} mm Note 7"
        ),
        False,
    ))
    checks.append((
        "amoled_poron_compression",
        rear_gap["wc_min_poron_compression_pct"] > 0.0
        and rear_gap["rss_min_poron_compression_pct"] >= DISPLAY_PORON_MIN_COMPRESSION_PCT
        and rear_gap["nom_poron_compression_pct"] < 50.0
        and rear_gap["rss_max_poron_compression_pct"] <= DISPLAY_PORON_MAX_COMPRESSION_PCT
        and rear_gap["oca_optional_rss_min_gap_mm"] > DISPLAY_NOTE7_MIN_BACK_GAP_MM,
        (
            f"{DISPLAY_PORON_THICKNESS_MM:.2f} mm Poron compression = {rear_gap['nom_poron_compression_pct']:.1f}% nom, "
            f"[{rear_gap['rss_min_poron_compression_pct']:.1f}%, {rear_gap['rss_max_poron_compression_pct']:.1f}%] RSS "
            f"(WC min {rear_gap['wc_min_poron_compression_pct']:.1f}% > 0% zero rattle; "
            f"opt 0.125 mm OCA Note 7 RSS min {rear_gap['oca_optional_rss_min_gap_mm']:.3f} mm > 0.30 mm; "
            f"Poron stops at X=+18.0 mm clear of +X FPC)"
        ),
        False,
    ))
    checks.append((
        "display_cof_bend_relief",
        DISPLAY_COF_RELIEF_X_MAX_MM >= 27.10 - 1e-6
        and DISPLAY_COF_RELIEF_HEIGHT_MM >= 24.00 - 1e-6
        and DISPLAY_COF_RELIEF_X_MAX_MM - (DISPLAY_PANEL_WIDTH_MM * 0.5 + 1.00) >= 0.30 - 1e-6,
        (
            f"+X COF 180-deg bend relief pocket extends to X=+{DISPLAY_COF_RELIEF_X_MAX_MM:.2f} mm "
            f"across {DISPLAY_COF_RELIEF_HEIGHT_MM:.1f} mm FPC span (+{DISPLAY_COF_RELIEF_X_MAX_MM - (DISPLAY_PANEL_WIDTH_MM * 0.5 + 1.00):.2f} mm beyond 1.00 mm max COF fold)"
        ),
        False,
    ))
    magnet_roof = FRONT_DOCK_WALL_HEIGHT_MM - MAGNET_CHANNEL_TOP_Z_MM
    checks.append((
        "magnet_channel_roof",
        magnet_roof >= 1.00,
        f"Solid 6061 roof over blind magnet U-channels = {magnet_roof:.2f} mm (min 1.00 mm)",
        False,
    ))
    magnet_finish_endmill_diam = 2.0 * MAGNET_CHANNEL_CORNER_RADIUS_MM
    magnet_channel_ld = (MAGNET_CHANNEL_TOP_Z_MM - DIFFUSER_TOP_Z_MM) / magnet_finish_endmill_diam
    checks.append((
        "magnet_channel_endmill_ld",
        magnet_channel_ld <= 8.50,
        f"Magnet U-channel Ø{magnet_finish_endmill_diam:.2f} mm finish endmill L/D = {magnet_channel_ld:.2f} (max 8.50 long-reach carbide)",
        False,
    ))
    rib_endmill_ld = FLANK_RIB_DEPTH_MM / 1.50
    checks.append((
        "flank_rib_endmill_ld",
        rib_endmill_ld <= 2.00,
        f"Flank rib Ø1.5 mm endmill L/D = {rib_endmill_ld:.2f} (max 2.00)",
        False,
    ))
    magnet_inner_dogbone_x = MAGNET_X_OFFSET_MM - (
        MAGNET_CHANNEL_DOGBONE_HALF_FLAT_X_MM + MAGNET_CHANNEL_DOGBONE_RADIUS_MM
    )
    web_to_pogo = magnet_inner_dogbone_x - DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM
    checks.append((
        "pogo_to_magnet_web",
        web_to_pogo >= 3.70,
        f"Solid 6061 web between pogo recess notch & magnet X-dogbone = {web_to_pogo:.2f} mm (min 3.70 mm)",
        False,
    ))
    checks.append((
        "magnet_channel_dogbone_flush_relief",
        MAGNET_CHANNEL_CORNER_RADIUS_MM <= 0.80
        and MAGNET_CHANNEL_DOGBONE_HALF_FLAT_X_MM >= MAGNET_DIAMETER_MM * 0.5,
        f"Blind magnet channel R{MAGNET_CHANNEL_CORNER_RADIUS_MM:.2f} + X-dogbone +/-{MAGNET_CHANNEL_DOGBONE_HALF_FLAT_X_MM:.2f} mm clears Ø{MAGNET_DIAMETER_MM:.1f} N52 flush",
        False,
    ))
    checks.append((
        "cavity_internal_fillets",
        CAVITY_INTERNAL_FILLET_MM >= 3.00 and CAVITY_FRONT_CORNER_FILLET_MM >= 2.00,
        f"Internal cavity corners = R{CAVITY_INTERNAL_FILLET_MM:.2f} mm rear / R{CAVITY_FRONT_CORNER_FILLET_MM:.2f} mm front",
        False,
    ))
    cavity_rear_ld = (SHELL_INNER_CEILING_Z_MM - DIFFUSER_TOP_Z_MM) / (2.0 * CAVITY_INTERNAL_FILLET_MM)
    cavity_front_ld = (FRONT_KEEPER_BAY_CEILING_Z_MM - DIFFUSER_TOP_Z_MM) / (2.0 * CAVITY_FRONT_CORNER_FILLET_MM)
    checks.append((
        "cavity_corner_endmill_ld",
        cavity_rear_ld <= 7.00 and cavity_front_ld <= 5.00,
        (
            f"Cavity corner endmill L/D = {cavity_rear_ld:.2f}:1 rear (Ø{2.0 * CAVITY_INTERNAL_FILLET_MM:.1f} mm, max 7.0:1) / "
            f"{cavity_front_ld:.2f}:1 front (Ø{2.0 * CAVITY_FRONT_CORNER_FILLET_MM:.1f} mm)"
        ),
        False,
    ))
    h1_boss_y = PCB_MOUNTING_HOLES_WORLD_XY_MM[0][1]
    h1_boss_radius = SHELL_M25_BOSS_OD_MM * 0.5
    h1_front_overlap = boss_ramp_trim_z_at_y(MAGNET_CHANNEL_Y_MAX_MM) - inner_ramp_z_at_y(MAGNET_CHANNEL_Y_MAX_MM)
    h1_rear_overlap = boss_ramp_trim_z_at_y(h1_boss_y + h1_boss_radius) - inner_ramp_z_at_y(h1_boss_y + h1_boss_radius)
    h1_min_overlap = min(h1_front_overlap, h1_rear_overlap)
    h1_drill_clearance = boss_ramp_trim_z_at_y(h1_boss_y - SHELL_M25_TAP_DRILL_MM * 0.5) - (
        SHELL_M25_BOSS_Z_MIN_MM + SHELL_M25_DRILL_DEPTH_MM
    )
    checks.append((
        "h1_h2_bosses_full_height_zero_undercut",
        h1_min_overlap >= 0.50 and BOSS_RAMP_TRIM_NORMAL_DEPTH_MM >= 2.00 and h1_drill_clearance >= 2.00,
        f"H1/H2 bosses sloped-trimmed {BOSS_RAMP_TRIM_NORMAL_DEPTH_MM:.2f} mm inside outer ramp (min ceiling overlap +{h1_min_overlap:.2f} mm at Y={MAGNET_CHANNEL_Y_MAX_MM:.2f}, +{h1_drill_clearance:.2f} mm above drill, 0 undercuts)",
        True,
    ))
    h1_z_clearance = SHELL_M25_BOSS_Z_MIN_MM - PCB_Z_TOP_MM
    h1_wall_tie_rear_y = h1_boss_y + h1_boss_radius + SHELL_INTERNAL_WALL_TIE_FILLET_MM
    h1_wall_tie_ld = (inner_ramp_z_at_y(h1_wall_tie_rear_y) - DIFFUSER_TOP_Z_MM) / (
        2.0 * SHELL_INTERNAL_WALL_TIE_FILLET_MM
    )
    checks.append((
        "h1_h2_boss_z_stop_and_front_web",
        h1_z_clearance >= 0.20 - 1e-6 and SHELL_INTERNAL_WALL_TIE_FILLET_MM >= 1.50 and h1_wall_tie_ld <= 6.00,
        (
            f"H1/H2 bosses webbed solid to Y={MAGNET_CHANNEL_Y_MAX_MM:.2f} mm front wall (0 blind slot, "
            f"R{SHELL_INTERNAL_WALL_TIE_FILLET_MM:.2f} tie L/D={h1_wall_tie_ld:.2f}:1) & Z-stop {SHELL_M25_BOSS_Z_MIN_MM:.2f} mm "
            f"(+{h1_z_clearance:.2f} mm over nominal PCB top)"
        ),
        False,
    ))
    keeper_boss_radius = KEEPER_BOSS_OD_MM * 0.5
    keeper_front_overlap = boss_ramp_trim_z_at_y(KEEPER_SCREW_Y_MM - keeper_boss_radius) - inner_ramp_z_at_y(
        KEEPER_SCREW_Y_MM - keeper_boss_radius
    )
    keeper_rear_overlap = boss_ramp_trim_z_at_y(KEEPER_SCREW_Y_MM + keeper_boss_radius) - inner_ramp_z_at_y(
        KEEPER_SCREW_Y_MM + keeper_boss_radius
    )
    keeper_min_overlap = min(keeper_front_overlap, keeper_rear_overlap)
    keeper_amoled_floor_clearance = BOSS_RAMP_TRIM_NORMAL_DEPTH_MM - DISPLAY_INNER_CRADLE_DEPTH_MM
    keeper_drill_clearance = boss_ramp_trim_z_at_y(KEEPER_SCREW_Y_MM - KEEPER_BOSS_TAP_DRILL_MM * 0.5) - (
        KEEPER_BOTTOM_Z_MM + KEEPER_THICKNESS_MM + 6.00
    )
    checks.append((
        "keeper_bosses_full_height_zero_undercut",
        keeper_min_overlap >= 0.50 and keeper_amoled_floor_clearance >= 0.40 and keeper_drill_clearance >= 2.00,
        f"M2.0 keeper bosses sloped-trimmed {BOSS_RAMP_TRIM_NORMAL_DEPTH_MM:.2f} mm inside outer ramp (+{keeper_amoled_floor_clearance:.2f} mm below Tier-2 AMOLED, +{keeper_min_overlap:.2f} mm overlap, 0 undercuts)",
        True,
    ))
    rear_corner_x = abs(REAR_CORNER_SCREW_XY_MM[0][0])
    rear_corner_y = REAR_CORNER_SCREW_XY_MM[0][1]
    bevel = compute_rear_corner_bevel()
    rear_corner_tap_radial_wall = bevel["tap_minor_radial_wall_mm"]
    rear_corner_tap_major_wall = bevel["tap_major_radial_wall_mm"]
    rear_corner_tap_outer_wall = min(
        TERMINAL_WIDTH_MM * 0.5 - rear_corner_x,
        TERMINAL_DEPTH_MM - rear_corner_y,
    ) - REAR_CORNER_TAP_DRILL_MM * 0.5
    rear_corner_speaker_wc_gap = bevel["speaker_wc_gap_mm"]
    rear_corner_speaker_nom_gap = bevel["speaker_nom_gap_mm"]
    _, rib_y_back = compute_flank_rib_y_span(FLANK_RIB_Z_LEVELS_MM[0])
    checks.append((
        "rear_corner_columns_zero_undercut",
        rear_corner_speaker_wc_gap >= 0.50
        and rear_corner_tap_radial_wall >= 1.00
        and rear_corner_tap_outer_wall >= 1.00
        and rear_corner_y > rib_y_back + 1.0,
        (
            f"Beveled + R{CAVITY_INTERNAL_FILLET_MM:.2f} rear corner M1.4 columns (screw +/-{rear_corner_x:.2f}, {rear_corner_y:.2f}, "
            f"tap minor wall {rear_corner_tap_radial_wall:.3f} mm / major crest {rear_corner_tap_major_wall:.3f} mm, outer {rear_corner_tap_outer_wall:.2f} mm) "
            f"clear 70.10 mm WC speaker by +{rear_corner_speaker_wc_gap:.2f} mm (+{rear_corner_speaker_nom_gap:.2f} mm nom)"
        ),
        True,
    ))
    cbore_r = REAR_CORNER_CBORE_DIAMETER_MM * 0.5
    cbore_outer_straight_wall = min(
        TERMINAL_WIDTH_MM * 0.5 - rear_corner_x,
        TERMINAL_DEPTH_MM - rear_corner_y,
    ) - cbore_r
    ext_corner_cx = TERMINAL_WIDTH_MM * 0.5 - EXTERIOR_CORNER_RADIUS_MM
    ext_corner_cy = TERMINAL_DEPTH_MM - EXTERIOR_CORNER_RADIUS_MM
    # Minimum distance from (rear_corner_x, rear_corner_y) to exterior R1.80 corner arc (theta in [0, pi/2]).
    ext_corner_arc_dists = [
        math.hypot(TERMINAL_WIDTH_MM * 0.5 - rear_corner_x, ext_corner_cy - rear_corner_y),
        math.hypot(ext_corner_cx - rear_corner_x, TERMINAL_DEPTH_MM - rear_corner_y),
    ]
    if rear_corner_x > ext_corner_cx and rear_corner_y > ext_corner_cy:
        ext_corner_arc_dists.append(
            EXTERIOR_CORNER_RADIUS_MM - math.hypot(rear_corner_x - ext_corner_cx, rear_corner_y - ext_corner_cy)
        )
    cbore_ext_corner_wall = min(ext_corner_arc_dists) - cbore_r
    foot_corner_cx = SILICONE_FOOT_POCKET_WIDTH_MM * 0.5 - 1.20
    foot_corner_cy = TERMINAL_CENTER_Y_MM + SILICONE_FOOT_POCKET_DEPTH_Y_MM * 0.5 - 1.20
    cbore_foot_wall = math.hypot(rear_corner_x - foot_corner_cx, rear_corner_y - foot_corner_cy) - 1.20 - cbore_r
    cbore_underhead_web = BRASS_SKIRT_HEIGHT_MM - REAR_CORNER_CBORE_DEPTH_MM
    tap_depth_ratio = REAR_CORNER_THREAD_DEPTH_MM / REAR_CORNER_THREAD_NOMINAL_MM
    m14_screw_tip_z = BRASS_SKIRT_BOTTOM_Z_MM + REAR_CORNER_CBORE_DEPTH_MM + REAR_CORNER_SCREW_LENGTH_MM
    m14_thread_bottom_z = DIFFUSER_TOP_Z_MM + REAR_CORNER_THREAD_DEPTH_MM
    m14_thread_engagement = m14_screw_tip_z - DIFFUSER_TOP_Z_MM
    m14_bottoming_margin = m14_thread_bottom_z - m14_screw_tip_z
    checks.append((
        "rear_corner_m14_wall_and_tap_depth",
        rear_corner_tap_radial_wall >= 1.00 - 1e-6
        and rear_corner_tap_outer_wall >= 1.00 - 1e-6
        and cbore_outer_straight_wall >= 1.00 - 1e-6
        and cbore_ext_corner_wall >= 1.00 - 1e-6
        and cbore_foot_wall >= 1.00 - 1e-6
        and cbore_underhead_web >= 2.00 - 1e-6
        and tap_depth_ratio <= 2.50 + 1e-6
        and m14_bottoming_margin >= 0.50 - 1e-6
        and m14_thread_engagement >= 2.50 - 1e-6
        and rear_corner_speaker_wc_gap >= 0.50 - 1e-6,
        (
            f"M1.4x{REAR_CORNER_SCREW_LENGTH_MM:.0f} rear corner: Shell tap {REAR_CORNER_THREAD_DEPTH_MM:.2f} mm ({tap_depth_ratio:.2f}xD <= 2.5xD, "
            f"engagement {m14_thread_engagement:.2f} mm / +{m14_bottoming_margin:.2f} mm anti-bottoming margin, "
            f"minor wall {rear_corner_tap_radial_wall:.3f} mm >= 1.00 / major crest {rear_corner_tap_major_wall:.3f} mm), "
            f"Brass CBORE Ø{REAR_CORNER_CBORE_DIAMETER_MM:.2f}x{REAR_CORNER_CBORE_DEPTH_MM:.2f} "
            f"(straight {cbore_outer_straight_wall:.2f} / R{EXTERIOR_CORNER_RADIUS_MM:.2f} corner {cbore_ext_corner_wall:.3f} / "
            f"foot {cbore_foot_wall:.3f} mm >= 1.00, web {cbore_underhead_web:.2f} mm)"
        ),
        False,
    ))
    datum_aspect = PCB_FRONT_DATUM_STOP_HEIGHT_MM / PCB_FRONT_DATUM_STOP_THICKNESS_MM
    checks.append((
        "brass_base_pcb_datum_pad_thickness",
        PCB_FRONT_DATUM_STOP_THICKNESS_MM >= 1.20 - 1e-6 and datum_aspect <= 3.00 + 1e-6,
        (
            f"Brass Base PCB front datum pads = {PCB_FRONT_DATUM_STOP_WIDTH_MM:.2f}x{PCB_FRONT_DATUM_STOP_THICKNESS_MM:.2f}x"
            f"{PCB_FRONT_DATUM_STOP_HEIGHT_MM:.2f} mm (thickness >= 1.20 mm, full aspect {datum_aspect:.2f}:1 <= 3.0:1)"
        ),
        False,
    ))
    dowel_x = abs(SHELL_TO_BASE_DOWEL_XY_MM[0][0])
    dowel_y = SHELL_TO_BASE_DOWEL_XY_MM[0][1]
    dowel_base_floor = BRASS_SKIRT_HEIGHT_MM - SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM
    dowel_outer_wall = min(TERMINAL_WIDTH_MM * 0.5 - dowel_x, dowel_y) - SHELL_TO_BASE_DOWEL_DIAMETER_MM * 0.5
    checks.append((
        "brass_base_pressfit_dowel_bore",
        dowel_base_floor >= 1.00 - 1e-6 and dowel_outer_wall >= 1.00 - 1e-6,
        (
            f"Press-fit {SHELL_TO_BASE_DOWEL_PIN_SPEC} in Ø{SHELL_TO_BASE_DOWEL_DIAMETER_MM:.2f}x"
            f"{SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM:.2f} mm blind brass bore "
            f"(floor {dowel_base_floor:.2f} mm >= 1.00, outer wall {dowel_outer_wall:.2f} mm >= 1.00)"
        ),
        False,
    ))
    dowel_bottom_clearance = SHELL_TO_BASE_DOWEL_SHELL_BORE_DEPTH_MM - SHELL_TO_BASE_DOWEL_SHELL_ENGAGEMENT_MM
    checks.append((
        "dowel_shell_engagement_serviceability",
        1.50 - 1e-6 <= SHELL_TO_BASE_DOWEL_SHELL_ENGAGEMENT_MM <= 2.20 + 1e-6
        and dowel_bottom_clearance >= 1.00 - 1e-6
        and SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM >= SHELL_TO_BASE_DOWEL_DIAMETER_MM - 1e-6,
        (
            f"COTS {SHELL_TO_BASE_DOWEL_PIN_SPEC} engages {SHELL_TO_BASE_DOWEL_SHELL_ENGAGEMENT_MM:.2f} mm "
            f"into Top Shell (Z_top={SHELL_TO_BASE_DOWEL_TOP_Z_MM:.2f} mm <= 8.90, bore depth "
            f"{SHELL_TO_BASE_DOWEL_SHELL_BORE_DEPTH_MM:.2f} mm, +{dowel_bottom_clearance:.2f} mm bottoming clearance)"
        ),
        False,
    ))
    diffuser_outer_half_x = DIFFUSER_OUTER_WIDTH_MM * 0.5
    dowel_pc_wall = min(
        diffuser_outer_half_x - dowel_x,
        dowel_y - DIFFUSER_INSET_MM,
    ) - (SHELL_TO_BASE_DOWEL_DIAMETER_MM + 0.05) * 0.5
    rear_pc_wall = min(
        diffuser_outer_half_x - rear_corner_x,
        (TERMINAL_DEPTH_MM - DIFFUSER_INSET_MM) - rear_corner_y,
        rear_corner_x - DIFFUSER_INNER_WIDTH_MM * 0.5,
        rear_corner_y - DIFFUSER_INNER_Y_MAX_MM,
    ) - REAR_CORNER_CLEARANCE_DRILL_MM * 0.5
    z_stop_flank_pc_wall = diffuser_outer_half_x - (
        max(abs(b[0]) for b in BRASS_Z_STOP_PADS_XY_BOUNDS_MM[2:]) + DIFFUSER_Z_STOP_RELIEF_CLEARANCE_MM
    )
    diffuser_max_h = DIFFUSER_BODY_HEIGHT_MM + PLINTH_DIFFUSER_PC_TOL_MM
    brass_z_stop_min_h = DIFFUSER_HEIGHT_MM - PLINTH_BRASS_SKIRT_TOL_MM
    checks.append((
        "diffuser_pc_min_wall_and_z_stops",
        dowel_pc_wall >= 1.00 - 1e-6
        and rear_pc_wall >= 1.00 - 1e-6
        and z_stop_flank_pc_wall >= 1.00 - 1e-6
        and DIFFUSER_AXIAL_FLOAT_CLEARANCE_MM >= 0.08 - 1e-6
        and diffuser_max_h <= brass_z_stop_min_h + 1e-6,
        (
            f"OWO-V3-DIF-001 min PC walls >= 1.00 mm (dowel outer {dowel_pc_wall:.3f} mm w/ inner U-relief, "
            f"rear M1.4 {rear_pc_wall:.3f} mm, Z-stop flank {z_stop_flank_pc_wall:.3f} mm) + "
            f"{DIFFUSER_BODY_HEIGHT_MM:.2f} +/-{PLINTH_DIFFUSER_PC_TOL_MM:.2f} mm (max {diffuser_max_h:.2f} <= min brass Z-stop {brass_z_stop_min_h:.2f} mm, zero clamp bind)"
        ),
        False,
    ))
    fpc_slot_flat_s = DISPLAY_FPC_SLOT_HEIGHT_MM - 2.0 * DISPLAY_FPC_SLOT_CORNER_RADIUS_MM
    fpc_slot_x_min = DISPLAY_FPC_SLOT_X_OFFSET_MM - DISPLAY_FPC_SLOT_WIDTH_MM * 0.5
    fpc_slot_x_max = DISPLAY_FPC_SLOT_X_OFFSET_MM + DISPLAY_FPC_SLOT_WIDTH_MM * 0.5
    fpc_cradle_lip_x = DISPLAY_INNER_CRADLE_WIDTH_MM * 0.5 - fpc_slot_x_max
    fpc_cradle_lip_s = DISPLAY_INNER_CRADLE_HEIGHT_MM * 0.5 - DISPLAY_FPC_SLOT_HEIGHT_MM * 0.5
    poron_x_max = DISPLAY_PORON_X_OFFSET_MM + DISPLAY_PORON_WIDTH_MM * 0.5
    ang = math.radians(DISPLAY_RAMP_ANGLE_DEG)
    s_bot = DISPLAY_SLOPE_CENTER_S_MM - DISPLAY_FPC_SLOT_HEIGHT_MM * 0.5
    y_slot_inner_min = s_bot * math.cos(ang) + RAMP_NORMAL_WALL_THICKNESS_MM * math.sin(ang)
    h2_boss_x, h2_boss_y = PCB_MOUNTING_HOLES_WORLD_XY_MM[1]
    h2_x_gap = (h2_boss_x - SHELL_M25_BOSS_OD_MM * 0.5) - fpc_slot_x_max
    h2_y_gap = y_slot_inner_min - (h2_boss_y + SHELL_M25_BOSS_OD_MM * 0.5)
    keeper_x_gap = fpc_slot_x_min - (KEEPER_SCREW_X_COORDS_MM[1] + KEEPER_BOSS_OD_MM * 0.5)
    keeper_y_gap = y_slot_inner_min - (KEEPER_SCREW_Y_MM + KEEPER_BOSS_OD_MM * 0.5)
    checks.append((
        "display_fpc_slot_rigid_block_and_poron_clearance",
        fpc_slot_flat_s >= 20.50 - 1e-6
        and fpc_cradle_lip_x >= 0.90 - 1e-6
        and fpc_cradle_lip_s >= 5.00 - 1e-6
        and poron_x_max <= 18.00 + 1e-6
        and poron_x_max <= fpc_slot_x_min - 1.00 + 1e-6
        and h2_x_gap >= 2.00 - 1e-6
        and h2_y_gap >= 1.50 - 1e-6
        and keeper_x_gap >= 0.50 - 1e-6
        and keeper_y_gap >= 1.50 - 1e-6,
        (
            f"AMOLED FPC slot {DISPLAY_FPC_SLOT_WIDTH_MM:.2f}x{DISPLAY_FPC_SLOT_HEIGHT_MM:.2f} mm (R{DISPLAY_FPC_SLOT_CORNER_RADIUS_MM:.2f} -> "
            f"{fpc_slot_flat_s:.2f} mm flat S-span >= 20.50 mm for {DISPLAY_FPC_RIGID_BLOCK_WIDTH_MM:.2f} mm rigid block; "
            f"+{fpc_cradle_lip_x:.2f} mm X / +{fpc_cradle_lip_s:.2f} mm S Tier-2 cradle lip; "
            f"Poron X_max={poron_x_max:.2f} <= +18.00 mm; H2 +{h2_x_gap:.2f}X/+{h2_y_gap:.2f}Y, Keeper +{keeper_x_gap:.2f}X/+{keeper_y_gap:.2f}Y)"
        ),
        False,
    ))
    wire_channel_wall = TERMINAL_WIDTH_MM * 0.5 - SPEAKER_WIRE_CHANNEL_X_MAX_MM
    wire_channel_wc_gap = SPEAKER_WIRE_CHANNEL_X_MAX_MM - SPEAKER_MAX_WIDTH_MM * 0.5
    wire_channel_depth = SPEAKER_WIRE_CHANNEL_Z_MAX_MM - DIFFUSER_TOP_Z_MM
    wire_channel_ld = wire_channel_depth / (2.0 * SPEAKER_WIRE_CHANNEL_CORNER_RADIUS_MM)
    wire_flat_y_min = SPEAKER_WIRE_CHANNEL_Y_MIN_MM + SPEAKER_WIRE_CHANNEL_CORNER_RADIUS_MM
    wire_flat_y_max = SPEAKER_WIRE_CHANNEL_Y_MAX_MM - SPEAKER_WIRE_CHANNEL_CORNER_RADIUS_MM
    checks.append((
        "speaker_wire_exit_relief_wall",
        wire_channel_wall >= 1.35
        and wire_channel_wc_gap >= 2.50
        and SPEAKER_WIRE_CHANNEL_Y_MIN_MM >= rib_y_back + 0.80,
        (
            f"+X vertical wire-exit channel (X={SPEAKER_WIRE_CHANNEL_X_MAX_MM:.2f}, Y={SPEAKER_WIRE_CHANNEL_Y_MIN_MM:.1f}..{SPEAKER_WIRE_CHANNEL_Y_MAX_MM:.1f}, Z<={SPEAKER_WIRE_CHANNEL_Z_MAX_MM:.1f}) "
            f"gives +{wire_channel_wc_gap:.2f} mm WC bend clearance & {wire_channel_wall:.2f} mm Al wall (>=1.35 mm, 0 undercuts)"
        ),
        True,
    ))
    checks.append((
        "speaker_wire_channel_endmill_ld",
        wire_channel_ld <= 6.00 and wire_flat_y_min <= 55.00 and wire_flat_y_max >= 56.50,
        (
            f"+X wire-exit channel Ø{2.0 * SPEAKER_WIRE_CHANNEL_CORNER_RADIUS_MM:.1f} mm endmill L/D = {wire_channel_ld:.2f}:1 "
            f"(depth {wire_channel_depth:.1f} mm, max 6.0:1); flat Y=[{wire_flat_y_min:.1f}, {wire_flat_y_max:.1f}] covers Y=55.5 mm lead exit"
        ),
        False,
    ))
    pogo_z_nom_margin = POGO_CUTOUT_Z_MAX_MM - POGO_INSULATOR_TOP_Z_MM
    pogo_z_wc_margin = POGO_CUTOUT_Z_MAX_MM - (POGO_INSULATOR_TOP_Z_MM + 0.34)
    checks.append((
        "pogo_cutout_z_stackup_clearance",
        POGO_CUTOUT_Z_MAX_MM >= 11.90
        and pogo_z_wc_margin >= 0.10
        and abs(POGO_CUTOUT_Z_MIN_MM - DIFFUSER_TOP_Z_MM) < 1e-6,
        (
            f"Front 5-pin pogo bottom-open arch Z={POGO_CUTOUT_Z_MIN_MM:.2f}..{POGO_CUTOUT_Z_MAX_MM:.2f} mm "
            f"(+{pogo_z_nom_margin:.2f} mm over 11.44 mm nom / +{pogo_z_wc_margin:.2f} mm WC; unobstructed -Z shell assembly)"
        ),
        False,
    ))
    rear_grille_ligament = REAR_GRILLE_HEX_PITCH_MM - REAR_GRILLE_HOLE_DIAMETER_MM
    checks.append((
        "rear_grille_ligament_floor",
        rear_grille_ligament >= 0.80 - 1e-6,
        (
            f"CNC rear micro-dot grille Ø{REAR_GRILLE_HOLE_DIAMETER_MM:.2f} mm @ {REAR_GRILLE_HEX_PITCH_MM:.2f} mm hex pitch "
            f"-> {rear_grille_ligament:.2f} mm ligament (>= 0.80 mm PCBWay CNC/MJF floor)"
        ),
        False,
    ))
    checks.append((
        "front_dock_and_internal_corner_radii",
        DOCK_RECESS_BOTTOM_CORNER_RADIUS_MM >= 0.80
        and DOCK_RECESS_NOTCH_CORNER_RADIUS_MM >= 0.50
        and POGO_CUTOUT_CORNER_RADIUS_MM >= 0.50
        and SHELL_INTERNAL_WALL_TIE_FILLET_MM >= 1.50
        and SPEAKER_RETENTION_RIB_CORNER_RADIUS_MM >= 0.50,
        (
            f"Zero sharp R0.00 corners: recess bottom R{DOCK_RECESS_BOTTOM_CORNER_RADIUS_MM:.2f} / notch R{DOCK_RECESS_NOTCH_CORNER_RADIUS_MM:.2f}, "
            f"pogo R{POGO_CUTOUT_CORNER_RADIUS_MM:.2f}, H1/H2 tie R{SHELL_INTERNAL_WALL_TIE_FILLET_MM:.2f}, ribs R{SPEAKER_RETENTION_RIB_CORNER_RADIUS_MM:.2f}"
        ),
        False,
    ))
    retention_wc_gap = SPEAKER_FRONT_Y_WC_MM - SPEAKER_RETENTION_RIB_Y_MAX_MM
    spk_preload = stackups["rear_speaker_eva_preload"]
    checks.append((
        "speaker_mechanical_retention",
        abs(BRASS_USBC_CRADLE_TOP_Z_MM - SPEAKER_Z_BOTTOM_MM) < 1e-6
        and retention_wc_gap >= 0.25
        and SPEAKER_RETENTION_RIB_Z_MIN_MM <= SPEAKER_Z_TOP_MM - 4.0
        and spk_preload["preload_wc_min_mm"] > 0.0
        and spk_preload["combined_stack_wc_max_compression_pct"] < 50.0,
        (
            f"4x Brass Z-datum ledges at Z={BRASS_USBC_CRADLE_TOP_Z_MM:.2f} mm + 2x Shell ceiling ribs "
            f"(+{retention_wc_gap:.2f} mm rigid WC gap) + 2.00 mm Poron preload pads -> "
            f"+{spk_preload['preload_nom_mm']:.2f} mm nom / +{spk_preload['preload_wc_min_mm']:.2f} mm WC-min "
            f"({spk_preload['combined_stack_nom_compression_pct']:.1f}% nom / {spk_preload['combined_stack_wc_max_compression_pct']:.1f}% WC-max < 50%)"
        ),
        True,
    ))
    checks.append((
        "rear_web_zero_undercut",
        REAR_LOCAL_WEB_THICKNESS_MM >= 1.50,
        f"Rear local web {REAR_LOCAL_WEB_THICKNESS_MM:.2f} mm open to Z={DIFFUSER_TOP_Z_MM:.2f} mm (0 undercuts)",
        True,
    ))
    # Sheet-metal DFM on 1.00 mm AISI 1018 steel keeper (R1.0 inside bend + edge margins, #174)
    keeper_bend_end_y = KEEPER_FRONT_Y_MM + KEEPER_THICKNESS_MM + KEEPER_INNER_BEND_RADIUS_MM
    keeper_boss_bend_gap = (KEEPER_SCREW_Y_MM - KEEPER_BOSS_OD_MM * 0.5) - keeper_bend_end_y
    keeper_hole_bend_gap = (KEEPER_SCREW_Y_MM - KEEPER_SCREW_CLEARANCE_DRILL_MM * 0.5) - keeper_bend_end_y
    keeper_hole_rear_margin = (KEEPER_FRONT_Y_MM + KEEPER_FLANGE_DEPTH_MM) - (
        KEEPER_SCREW_Y_MM + KEEPER_SCREW_CLEARANCE_DRILL_MM * 0.5
    )
    checks.append((
        "keeper_sheet_metal_bend_and_edge_dfm",
        keeper_boss_bend_gap >= 0.50 - 1e-6
        and keeper_hole_bend_gap >= 1.50 - 1e-6
        and keeper_hole_rear_margin >= 1.50 - 1e-6,
        (
            f"Keeper boss-to-bend +{keeper_boss_bend_gap:.2f} mm (>=0.50), "
            f"hole-to-bend {keeper_hole_bend_gap:.2f} mm (>=1.50), "
            f"hole-to-edge {keeper_hole_rear_margin:.2f} mm (>=1.50)"
        ),
        False,
    ))
    # Zero foil bridges on rear USB-C shell arches & brass open-top U-cradles
    brass_cradle_wall = (BRASS_USBC_CRADLE_OUTER_HALF_W_MM * 2.0 - REAR_USBC_PORTAL_WIDTH_MM) * 0.5
    brass_cradle_floor_thick = BRASS_USBC_CRADLE_FLOOR_Z_MM - BRASS_SKIRT_TOP_Z_MM
    checks.append((
        "rear_usbc_no_foil_walls",
        brass_cradle_wall >= 1.50
        and brass_cradle_floor_thick >= 2.00
        and BRASS_USBC_CRADLE_Y_MIN_MM > PCB_WORLD_Y_MAX_MM
        and BRASS_USBC_CRADLE_Y_MAX_MM < BRASS_DIFFUSER_LIP_Y_MAX_MM,
        f"Open-top brass USB-C cradles (wall={brass_cradle_wall:.2f}, floor={brass_cradle_floor_thick:.2f} mm) & bottom-open Al arches (0 foil walls)",
        False,
    ))
    # Coupon cavity clears 45.00 mm shared steel keeper
    coupon_bay_w = DOCK_TEST_COUPON_SPEC["width_mm"] - 2.0 * DOCK_TEST_COUPON_SPEC["wall_thickness_mm"]
    checks.append((
        "coupon_clears_production_keeper",
        coupon_bay_w >= KEEPER_WIDTH_MM + 2.0,
        f"Dock Test Coupon rear bay {coupon_bay_w:.2f} mm clears {KEEPER_WIDTH_MM:.2f} mm steel keeper by +{(coupon_bay_w - KEEPER_WIDTH_MM) * 0.5:.2f} mm/side",
        False,
    ))
    checks.append((
        "adr0012_zero_hall_pocket",
        not HAS_HALL_TRIGGER_MAGNET_POCKET,
        "Zero Ø4x2 mm Hall trigger magnet pocket (ADR-0012 5-pin resistive POGO_DOCK_ID)",
        False,
    ))
    tim_comp = stackups["thermal_tim_pad_compression"]
    tim_clr = compute_thermal_tim_pad_clearances()
    checks.append((
        "brass_base_thermal_tim_pad",
        THERMAL_TIM_PAD_MIN_COMPRESSION_PCT <= tim_comp["gap_wc_min_compression_pct"]
        and tim_comp["gap_wc_max_compression_pct"] <= THERMAL_TIM_PAD_MAX_COMPRESSION_PCT
        and tim_comp["full_wc_min_compression_pct"] > 0.0
        and tim_comp["full_wc_max_compression_pct"] <= THERMAL_TIM_PAD_MAX_COMPRESSION_PCT
        and tim_clr["rf_pocket_clearance_mm"] >= 5.0
        and tim_clr["pogo_pocket_clearance_mm"] >= 3.0
        and tim_clr["min_standoff_clearance_mm"] >= 3.0
        and tim_clr["min_bcu_testpad_clearance_mm"] >= 3.0
        and tim_clr["usbc_stakes_clearance_mm"] >= 3.0
        and tim_clr["min_rgb_led_clearance_mm"] >= 2.0
        and tim_clr["usbc_cradle_clearance_mm"] >= 3.0
        and tim_clr["ballast_edge_margin_mm"] >= 3.0,
        (
            f"{THERMAL_TIM_PAD_WIDTH_MM:.1f}x{THERMAL_TIM_PAD_DEPTH_MM:.1f}x{THERMAL_TIM_PAD_THICKNESS_MM:.2f} mm "
            f"{THERMAL_TIM_PAD_CONDUCTIVITY_W_MK:.1f} W/m·K TIM pad at ({THERMAL_TIM_PAD_CENTER_X_MM:+.1f}, {THERMAL_TIM_PAD_CENTER_Y_MM:.1f}): "
            f"{tim_comp['nominal_compression_pct']:.1f}% nom / [{tim_comp['gap_wc_min_compression_pct']:.1f}%, {tim_comp['gap_wc_max_compression_pct']:.1f}%] gap-WC "
            f"(full-WC [{tim_comp['full_wc_min_compression_pct']:.1f}%, {tim_comp['full_wc_max_compression_pct']:.1f}%] <= 30%); "
            f"RF +{tim_clr['rf_pocket_clearance_mm']:.2f}, pogo +{tim_clr['pogo_pocket_clearance_mm']:.2f}, "
            f"standoffs +{tim_clr['min_standoff_clearance_mm']:.2f}, B.Cu pads +{tim_clr['min_bcu_testpad_clearance_mm']:.2f} mm"
        ),
        False,
    ))

    failures = [f"{name}: {detail}" for name, passed, detail, _ in checks if not passed]
    undercut_count = sum(1 for _, passed, _, is_uc in checks if is_uc and not passed)
    return {
        "all_passed": len(failures) == 0,
        "undercut_count": undercut_count,
        "check_count": len(checks),
        "checks": [{"name": n, "passed": p, "detail": d} for n, p, d, _ in checks],
        "failures": failures,
    }


def estimate_component_masses_g(mcad_signoff: dict[str, Any] | None = None) -> dict[str, float]:
    """Return measured OpenCASCADE B-Rep masses when available, else calibrated analytical estimates."""
    if mcad_signoff and mcad_signoff.get("components"):
        return {
            comp["part_number"]: round(float(comp["mass_g"]), 2)
            for comp in mcad_signoff["components"]
        }
    return {
        "OWO-V3-SHL-001": round(31.5 * MATERIAL_DENSITY_G_CM3["6061-T6_ALUMINUM"], 1),
        "OWO-V3-BAS-001": round(21.0 * MATERIAL_DENSITY_G_CM3["C36000_BRASS"], 1),
        "OWO-V3-DIF-001": round(1.85 * MATERIAL_DENSITY_G_CM3["POLYCARBONATE"], 1),
        "OWO-MAG-001": round(0.450 * MATERIAL_DENSITY_G_CM3["AISI_1018_STEEL"], 1),
        "OWO-V3-COUPON-001": round(13.5 * MATERIAL_DENSITY_G_CM3["HP_PA12_MJF"], 1),
    }


# ---------------------------------------------------------------------------
# 12. Dedicated HP MJF PA12 Prototype Shell Spec & DFM Audit (#137)
# ---------------------------------------------------------------------------

MJF_MIN_WALL_MM: float = 0.80
MJF_CLEARANCE_PER_SIDE_MM: float = 0.18
MJF_AXIAL_CLEARANCE_MM: float = 0.16
MJF_MESH_CHORD_DEVIATION_MM: float = 0.01

MJF_SHELL_SPEC: dict[str, float] = {
    "min_wall_mm": MJF_MIN_WALL_MM,
    "clearance_per_side_mm": MJF_CLEARANCE_PER_SIDE_MM,
    "axial_clearance_mm": MJF_AXIAL_CLEARANCE_MM,
    # Blind magnet front skin thickened from 0.50 -> 0.85 mm (+0.35 mm EVT gap delta per shell).
    "magnet_front_skin_mm": 0.85,
    "magnet_gap_delta_per_shell_mm": round(0.85 - MAGNET_FRONT_SKIN_MM, 4),
    # Front dock alignment recess (+0.18 mm/side width/bottom, +0.16 mm axial depth; top capped at 19.00 mm so normal lip >= 0.80 mm).
    "dock_recess_width_mm": round(DOCK_RECESS_WIDTH_MM + 2.0 * MJF_CLEARANCE_PER_SIDE_MM, 4),
    "dock_recess_height_mm": round(19.00 - (DOCK_RECESS_Z_MIN_MM - MJF_CLEARANCE_PER_SIDE_MM), 4),
    "dock_recess_depth_mm": round(DOCK_RECESS_DEPTH_MM + MJF_AXIAL_CLEARANCE_MM, 4),
    "dock_recess_z_min_mm": round(DOCK_RECESS_Z_MIN_MM - MJF_CLEARANCE_PER_SIDE_MM, 4),
    "dock_recess_z_max_mm": 19.00,
    "dock_recess_pogo_notch_half_width_mm": round(
        DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM + MJF_CLEARANCE_PER_SIDE_MM, 4
    ),
    "dock_recess_pogo_notch_z_min_mm": round(DOCK_RECESS_POGO_NOTCH_Z_MIN_MM - MJF_CLEARANCE_PER_SIDE_MM, 4),
    # 5-pin pogo cutout (+0.18 mm/side, bottom-open arch down to Z=6.70 mm for unobstructed -Z assembly).
    "pogo_cutout_width_mm": round(POGO_CUTOUT_WIDTH_MM + 2.0 * MJF_CLEARANCE_PER_SIDE_MM, 4),
    "pogo_cutout_z_min_mm": DIFFUSER_TOP_Z_MM,
    "pogo_cutout_z_max_mm": round(POGO_CUTOUT_Z_MAX_MM + MJF_CLEARANCE_PER_SIDE_MM, 4),
    # Captive magnet U-channels (+0.18 mm/side width & depth, 0.85 mm front skin).
    "magnet_channel_width_mm": round(MAGNET_CHANNEL_WIDTH_MM + 2.0 * MJF_CLEARANCE_PER_SIDE_MM, 4),
    "magnet_channel_depth_mm": round(MAGNET_CHANNEL_DEPTH_MM + MJF_CLEARANCE_PER_SIDE_MM, 4),
    "magnet_channel_corner_radius_mm": 0.40,
    "magnet_channel_dogbone_radius_mm": 0.40,
    "magnet_channel_dogbone_half_flat_x_mm": 4.10,
    "magnet_channel_y_min_mm": round(DOCK_RECESS_DEPTH_MM + MJF_AXIAL_CLEARANCE_MM + 0.85, 4),
    "magnet_channel_y_max_mm": round(
        DOCK_RECESS_DEPTH_MM + MJF_AXIAL_CLEARANCE_MM + 0.85 + MAGNET_CHANNEL_DEPTH_MM + MJF_CLEARANCE_PER_SIDE_MM, 4
    ),
    "magnet_channel_top_z_mm": round(MAGNET_CHANNEL_TOP_Z_MM + MJF_CLEARANCE_PER_SIDE_MM, 4),
    # Lower PCB-zone cavity step (Z <= 9.10 mm, below H1/H2 bosses & Z=10.80..18.80 mm magnets) clears PCB at Y=4.68 mm.
    "pcb_lower_cavity_y_front_mm": round(MAGNET_CHANNEL_Y_MAX_MM - MJF_CLEARANCE_PER_SIDE_MM, 4),
    "pcb_lower_cavity_z_max_mm": SHELL_M25_BOSS_Z_MIN_MM,
    # Brass heat-set insert bosses (M2.5 H1/H2, M2 keeper shifted to match shifted keeper Y) & M1.4 PA12 rear corners.
    "m25_heatset_pilot_mm": 4.00,
    "m25_boss_od_mm": 6.40,
    "m25_pilot_depth_mm": 7.00,
    "m2_heatset_pilot_mm": 3.20,
    "m2_keeper_boss_od_mm": 4.82,
    "m2_keeper_pilot_depth_mm": 5.00,
    "keeper_y_shift_mm": round(
        (DOCK_RECESS_DEPTH_MM + MJF_AXIAL_CLEARANCE_MM + 0.85 + MAGNET_CHANNEL_DEPTH_MM + MJF_CLEARANCE_PER_SIDE_MM)
        - MAGNET_CHANNEL_Y_MAX_MM,
        4,
    ),
    "keeper_screw_y_mm": round(
        KEEPER_SCREW_Y_MM
        + (DOCK_RECESS_DEPTH_MM + MJF_AXIAL_CLEARANCE_MM + 0.85 + MAGNET_CHANNEL_DEPTH_MM + MJF_CLEARANCE_PER_SIDE_MM)
        - MAGNET_CHANNEL_Y_MAX_MM,
        4,
    ),
    "keeper_boss_bottom_z_mm": round(KEEPER_BOTTOM_Z_MM + KEEPER_THICKNESS_MM + 0.05, 4),
    "rear_corner_pilot_mm": 1.20,
    "dowel_bore_diameter_mm": round(SHELL_TO_BASE_DOWEL_DIAMETER_MM + 2.0 * MJF_CLEARANCE_PER_SIDE_MM, 4),
    # Path B AMOLED two-tier pocket, +X COF bend relief & FPC slot (+0.18 mm/side).
    "display_outer_pocket_width_mm": round(DISPLAY_OUTER_POCKET_WIDTH_MM + 2.0 * MJF_CLEARANCE_PER_SIDE_MM, 4),
    "display_outer_pocket_height_mm": round(DISPLAY_OUTER_POCKET_HEIGHT_MM + 2.0 * MJF_CLEARANCE_PER_SIDE_MM, 4),
    "display_inner_cradle_width_mm": round(DISPLAY_INNER_CRADLE_WIDTH_MM + 2.0 * MJF_CLEARANCE_PER_SIDE_MM, 4),
    "display_inner_cradle_height_mm": round(DISPLAY_INNER_CRADLE_HEIGHT_MM + 2.0 * MJF_CLEARANCE_PER_SIDE_MM, 4),
    "display_cof_relief_x_min_mm": DISPLAY_COF_RELIEF_X_MIN_MM,
    "display_cof_relief_x_max_mm": round(DISPLAY_COF_RELIEF_X_MAX_MM + MJF_CLEARANCE_PER_SIDE_MM, 4),
    "display_cof_relief_height_mm": round(DISPLAY_COF_RELIEF_HEIGHT_MM + 2.0 * MJF_CLEARANCE_PER_SIDE_MM, 4),
    "display_fpc_slot_width_mm": round(DISPLAY_FPC_SLOT_WIDTH_MM + 2.0 * MJF_CLEARANCE_PER_SIDE_MM, 4),
    "display_fpc_slot_height_mm": round(DISPLAY_FPC_SLOT_HEIGHT_MM + 2.0 * MJF_CLEARANCE_PER_SIDE_MM, 4),
    # Rear USB-C portals, speaker retention ribs, and depowder-safe rear grille (>= 0.85 mm ligament).
    "rear_usbc_portal_width_mm": round(REAR_USBC_PORTAL_WIDTH_MM + 2.0 * MJF_CLEARANCE_PER_SIDE_MM, 4),
    "rear_usbc_portal_top_z_mm": round(REAR_USBC_PORTAL_TOP_Z_MM + MJF_CLEARANCE_PER_SIDE_MM, 4),
    "speaker_retention_rib_y_max_mm": round(SPEAKER_RETENTION_RIB_Y_MAX_MM - MJF_CLEARANCE_PER_SIDE_MM, 4),
    "rear_grille_hole_diameter_mm": REAR_GRILLE_HOLE_DIAMETER_MM,
    "rear_grille_hex_pitch_mm": 2.35,
}


def audit_mjf_dfm() -> dict[str, Any]:
    """Verify HP MJF PA12 minimum walls (>= 0.80 mm), heat-set bosses, and mating clearances."""
    m = MJF_SHELL_SPEC
    min_wall = m["min_wall_mm"]
    m25_wall = 0.5 * (m["m25_boss_od_mm"] - m["m25_heatset_pilot_mm"])
    m2_wall = 0.5 * (m["m2_keeper_boss_od_mm"] - m["m2_heatset_pilot_mm"])
    grille_ligament = m["rear_grille_hex_pitch_mm"] - m["rear_grille_hole_diameter_mm"]
    magnet_roof = FRONT_KEEPER_BAY_CEILING_Z_MM - m["magnet_channel_top_z_mm"]
    recess_top_lip_normal = (FRONT_DOCK_WALL_HEIGHT_MM - m["dock_recess_z_max_mm"]) * math.cos(DISPLAY_RAMP_ANGLE_RAD)
    rc_x = abs(REAR_CORNER_SCREW_XY_MM[0][0])
    rc_y = REAR_CORNER_SCREW_XY_MM[0][1]
    bevel = compute_rear_corner_bevel()
    rear_col_bevel_wall = (
        bevel["center_dist_mm"]
        - REAR_CORNER_BEVEL_SPEAKER_OFFSET_MM
        - 0.5 * m["rear_corner_pilot_mm"]
    )
    rear_col_outer_wall = min(TERMINAL_WIDTH_MM * 0.5 - rc_x, TERMINAL_DEPTH_MM - rc_y) - 0.5 * m["rear_corner_pilot_mm"]
    dowel_outer_wall = min(
        TERMINAL_WIDTH_MM * 0.5 - abs(SHELL_TO_BASE_DOWEL_XY_MM[0][0]),
        SHELL_TO_BASE_DOWEL_XY_MM[0][1],
    ) - 0.5 * m["dowel_bore_diameter_mm"]
    rib_thickness = m["speaker_retention_rib_y_max_mm"] - SPEAKER_RETENTION_RIB_Y_MIN_MM
    keeper_front_y_mjf = KEEPER_FRONT_Y_MM + m["keeper_y_shift_mm"]
    keeper_bend_end_y_mjf = keeper_front_y_mjf + KEEPER_THICKNESS_MM + KEEPER_INNER_BEND_RADIUS_MM
    mjf_keeper_boss_bend_clearance_mm = (
        m["keeper_screw_y_mm"] - 0.5 * m["m2_keeper_boss_od_mm"]
    ) - keeper_bend_end_y_mjf
    pcb_lower_front_wall = m["pcb_lower_cavity_y_front_mm"] - m["dock_recess_depth_mm"]
    pcb_front_clearance = PCB_WORLD_Y_ORIGIN_MM - m["pcb_lower_cavity_y_front_mm"]

    eps = 1e-6
    checks: list[tuple[str, bool, str]] = [
        ("magnet_front_skin", m["magnet_front_skin_mm"] >= min_wall - eps, f"{m['magnet_front_skin_mm']:.2f} mm"),
        ("recess_top_lip_normal", recess_top_lip_normal >= min_wall - eps, f"{recess_top_lip_normal:.3f} mm"),
        ("grille_ligament", grille_ligament >= min_wall - eps, f"{grille_ligament:.2f} mm"),
        ("magnet_channel_roof", magnet_roof >= min_wall - eps, f"{magnet_roof:.2f} mm"),
        ("m25_heatset_boss_wall", m25_wall >= 1.00 - eps, f"{m25_wall:.2f} mm"),
        ("m2_keeper_boss_wall", m2_wall >= min_wall - eps, f"{m2_wall:.2f} mm"),
        (
            "mjf_keeper_boss_bend_clearance",
            mjf_keeper_boss_bend_clearance_mm >= 0.13 - eps,
            f"{mjf_keeper_boss_bend_clearance_mm:.3f} mm",
        ),
        ("pcb_lower_front_wall", pcb_lower_front_wall >= min_wall - eps, f"{pcb_lower_front_wall:.2f} mm"),
        (
            "pcb_front_clearance",
            pcb_front_clearance >= MJF_CLEARANCE_PER_SIDE_MM - eps,
            f"{pcb_front_clearance:.2f} mm",
        ),
        (
            "pcb_lower_cavity_z_bounds",
            PCB_Z_TOP_MM + 0.16 - eps <= m["pcb_lower_cavity_z_max_mm"] <= SHELL_M25_BOSS_Z_MIN_MM + eps,
            f"Z_max={m['pcb_lower_cavity_z_max_mm']:.2f} mm",
        ),
        ("rear_corner_inner_walls", min(rear_col_bevel_wall, rear_col_outer_wall) >= min_wall - eps, f"{min(rear_col_bevel_wall, rear_col_outer_wall):.2f} mm"),
        ("dowel_outer_wall", dowel_outer_wall >= min_wall - eps, f"{dowel_outer_wall:.2f} mm"),
        ("speaker_retention_rib_thickness", rib_thickness >= min_wall - eps, f"{rib_thickness:.2f} mm"),
    ]
    failures = [f"{name}: {detail}" for name, passed, detail in checks if not passed]
    return {
        "passed": len(failures) == 0,
        "failures": failures,
        "min_wall_threshold_mm": min_wall,
        "magnet_front_skin_mm": m["magnet_front_skin_mm"],
        "magnet_gap_delta_per_shell_mm": m["magnet_gap_delta_per_shell_mm"],
        "recess_top_lip_normal_mm": round(recess_top_lip_normal, 4),
        "grille_ligament_mm": round(grille_ligament, 4),
        "m25_boss_wall_mm": round(m25_wall, 4),
        "m2_keeper_boss_wall_mm": round(m2_wall, 4),
        "mjf_keeper_boss_bend_clearance_mm": round(mjf_keeper_boss_bend_clearance_mm, 4),
        "pcb_lower_front_wall_mm": round(pcb_lower_front_wall, 4),
        "pcb_front_clearance_mm": round(pcb_front_clearance, 4),
    }
