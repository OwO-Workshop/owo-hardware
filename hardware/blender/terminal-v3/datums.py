"""Canonical ADR-0011 + ADR-0012 OwO Terminal S1-Audio (V3) dimensional datums (millimeters).

Single source of truth for exterior envelope (78.0 x 67.0 x 50.0 mm), coplanar
Z = 4.5-6.7 mm plinth, 35.0 deg AMOLED ramp, rear micro-dot grille, factory-sealed
CES-693118 speaker, captive Ø8x3 mm N52 magnetic dock with 5-pin Mill-Max 829
(829-22-005-20-001101, ADR-0012), and 1:1 datasheet IC/connector footprints.
All dimensions are stored in millimeters; Blender scene scale uses MM = 0.001 m.
"""

import math
from mathutils import Vector

MM = 0.001

# Exterior V3 Industrial Design Envelope (ADR-0011: 78.0 x 67.0 x 50.0 mm)
TERMINAL_WIDTH_MM = 78.0
TERMINAL_DEPTH_MM = 67.0
TERMINAL_HEIGHT_MM = 50.0
TERMINAL_CENTER_Y_MM = TERMINAL_DEPTH_MM * 0.5  # +33.50 mm (Y in [0.0, +67.0])
CORNER_RADIUS_MM = 1.80
CNC_CHAMFER_MM = 0.50
SHELL_WALL_THICKNESS_MM = 2.50
FRONT_DOCK_WALL_HEIGHT_MM = 20.0
DISPLAY_RAMP_ANGLE_DEG = 35.0
DISPLAY_RAMP_ANGLE_RAD = math.radians(DISPLAY_RAMP_ANGLE_DEG)

# Derived 35.0 deg ramp metrics
DISPLAY_RAMP_RISE_MM = TERMINAL_HEIGHT_MM - FRONT_DOCK_WALL_HEIGHT_MM  # 30.00 mm
DISPLAY_RAMP_RUN_MM = DISPLAY_RAMP_RISE_MM / math.tan(DISPLAY_RAMP_ANGLE_RAD)  # 42.8444 mm
DISPLAY_RAMP_SLOPE_LEN_MM = DISPLAY_RAMP_RISE_MM / math.sin(DISPLAY_RAMP_ANGLE_RAD)  # 52.3036 mm

RAMP_NORMAL = Vector(
    (0.0, -math.sin(DISPLAY_RAMP_ANGLE_RAD), math.cos(DISPLAY_RAMP_ANGLE_RAD))
)
RAMP_TANGENT = Vector(
    (0.0, math.cos(DISPLAY_RAMP_ANGLE_RAD), math.sin(DISPLAY_RAMP_ANGLE_RAD))
)

# Mandatory Coplanar Exterior Plinth Z-Stack (IDENTICAL to OwO Pad, ADR-0006/0011)
Z_FOOT_BOTTOM_MM = 0.00
FOOT_PAD_THICKNESS_MM = 1.45  # 1.00 mm exposed desk gap + 0.45 mm seated into brass pocket
Z_BRASS_BOTTOM_MM = 1.00
Z_BRASS_TOP_MM = 4.50  # 3.50 mm exterior satin-brass C36000 skirt
Z_DIFFUSER_BOTTOM_MM = 4.50
Z_DIFFUSER_TOP_MM = 6.70  # 2.20 mm coplanar smoky polycarbonate Diffuser Rim
DIFFUSER_INSET_MM = 0.60  # 76.8 x 65.8 mm outer perimeter

# Internal brass ballast & mandatory relief pockets (ADR-0011 P0 locks)
BRASS_BALLAST_TOP_Z_MM = 6.20
BRASS_RF_POCKET_FLOOR_Z_MM = 3.50  # -X 14.4 x 28.0 mm relief (+3.80 mm below PCB)
BRASS_POGO_POCKET_FLOOR_Z_MM = 4.20  # Mill-Max 829 tail relief (+1.65 mm below Z=5.85)
BASE_SCREW_SEAT_Z_MM = 1.50  # Brass underside pocket floor (above 1.45 mm silicone pad)

# 4-Layer ENIG Motherboard PCB (70.0 x 48.0 x 1.60 mm, Z = 7.30-8.90 mm)
PCB_WIDTH_MM = 70.0
PCB_DEPTH_MM = 48.0
PCB_THICKNESS_MM = 1.60
PCB_Z_BOTTOM_MM = 7.30
PCB_Z_TOP_MM = 8.90
PCB_MID_Z_MM = 0.5 * (PCB_Z_BOTTOM_MM + PCB_Z_TOP_MM)
PCB_CENTER_Y_MM = 30.0  # Y in [6.0, 54.0] mm
PCB_REAR_Y_MM = PCB_CENTER_Y_MM + PCB_DEPTH_MM * 0.5  # 54.0 mm
PCB_CORNER_RADIUS_MM = 1.40
PCB_SCREW_COORDS_XY_MM = (
    (-30.5, 10.0),
    (+30.5, 10.0),
    (-30.5, 50.0),
    (+30.5, 50.0),
)

# 2.41" BOE B024JMV-N50-6DP0 / American Bright AB-J240-A800R AMOLED (Path B stepped pocket)
DISPLAY_PANEL_WIDTH_MM = 51.56
DISPLAY_PANEL_HEIGHT_MM = 38.72
DISPLAY_PANEL_THICKNESS_MM = 0.90
DISPLAY_ACTIVE_WIDTH_MM = 48.96
DISPLAY_ACTIVE_HEIGHT_MM = 36.72
DISPLAY_COVER_GLASS_WIDTH_MM = 53.56  # Path B stepped glass ledge
DISPLAY_COVER_GLASS_HEIGHT_MM = 40.72
DISPLAY_COVER_GLASS_THICKNESS_MM = 0.55
DISPLAY_VHB_THICKNESS_MM = 0.25
DISPLAY_PORON_THICKNESS_MM = 0.45
DISPLAY_OUTER_POCKET_WIDTH_MM = 54.16
DISPLAY_OUTER_POCKET_HEIGHT_MM = 41.32
DISPLAY_OUTER_POCKET_DEPTH_MM = 0.83
DISPLAY_INNER_CRADLE_WIDTH_MM = 51.96
DISPLAY_INNER_CRADLE_HEIGHT_MM = 39.12
DISPLAY_INNER_CRADLE_DEPTH_MM = 2.10
DISPLAY_FPC_SLOT_OFFSET_MM = -14.20

DISPLAY_SLOPE_CENTER_S_MM = DISPLAY_RAMP_SLOPE_LEN_MM * 0.5
DISPLAY_CENTER_Y_MM = DISPLAY_SLOPE_CENTER_S_MM * math.cos(DISPLAY_RAMP_ANGLE_RAD)
DISPLAY_CENTER_Z_MM = FRONT_DOCK_WALL_HEIGHT_MM + DISPLAY_SLOPE_CENTER_S_MM * math.sin(
    DISPLAY_RAMP_ANGLE_RAD
)

# Rear-Firing Factory-Sealed Audio Subsystem (ADR-0011 V3: Same Sky CES-693118-34L200)
SPEAKER_WIDTH_MM = 69.60
SPEAKER_HEIGHT_MM = 31.00
SPEAKER_DEPTH_MM = 17.90
SPEAKER_GASKET_THICKNESS_MM = 1.00
SPEAKER_Z_BOTTOM_MM = 14.50  # Z in [14.50, 45.50]: +2.0 ceiling, +2.1 USB-C, +1.35 JST
REAR_GRILLE_X_SPAN_MM = (-24.0, +24.0)
REAR_GRILLE_Z_SPAN_MM = (18.5, 38.5)
REAR_GRILLE_HOLE_DIAMETER_MM = 1.50
REAR_GRILLE_HEX_PITCH_MM = 2.20
REAR_GRILLE_LOCAL_WEB_MM = 1.50

# Front 5-Pin Magnetic Pogo Dock (ADR-0012: 5V, D-, D+, GND, POGO_DOCK_ID) & Rear Dual USB-C
POGO_CENTERLINE_ABOVE_PCB_MM = 2.540
Z_POGO_MM = PCB_Z_TOP_MM + POGO_CENTERLINE_ABOVE_PCB_MM  # 11.440 mm exact
FRONT_POGO_SLOT_WIDTH_MM = 14.20  # Widened +2.54 mm for 5-pin Mill-Max 829-22-005-20-001101
USBC_CENTERLINE_ABOVE_PCB_MM = 1.600
Z_USBC_MM = PCB_Z_TOP_MM + USBC_CENTERLINE_ABOVE_PCB_MM  # 10.500 mm exact
REAR_USBC_X_OFFSETS_MM = (-14.0, +14.0)
MAGNET_X_OFFSET_MM = 16.50
MAGNET_Z_CENTER_MM = 14.80
MAGNET_DIAMETER_MM = 8.00
MAGNET_THICKNESS_MM = 3.00
MAGNET_FRONT_SKIN_MM = 0.50

# 1018 Steel Bolted L-Flange Keeper (ADR-0011 + ADR-0012 5-pin center notch)
KEEPER_PLATE_FRONT_Y_MM = 1.0 + MAGNET_FRONT_SKIN_MM + MAGNET_THICKNESS_MM + 0.10  # 4.60 mm
KEEPER_BOTTOM_Z_MM = 10.65  # Leaves +0.25 mm clearance below 1.50 mm screw head above Z=8.90 PCB
KEEPER_HEIGHT_MM = 8.75  # Spans Z = 10.65..19.40 mm
KEEPER_POGO_NOTCH_WIDTH_MM = 16.50  # Widened cleanly for 5-pin Mill-Max 829-22-005
KEEPER_SCREW_X_OFFSET_MM = 21.50
KEEPER_SCREW_Y_MM = KEEPER_PLATE_FRONT_Y_MM + 2.80

# 6x Machined Horizontal CNC Flank Ribs (Z levels for 50.0 mm tall V3 shell)
FLANK_RIB_Z_LEVELS_MM = (13.5, 19.0, 24.5, 30.0, 35.5, 41.0)
FLANK_RIB_HEIGHT_MM = 1.65
FLANK_RIB_DEPTH_MM = 1.15

# Datasheet-exact IC & Connector Package Dimensions (mm)
PACKAGE_DIMS_MM = {
    "ESP32_S3_WROOM_1_N16R8": {
        "x": 25.50, "y": 18.00, "z": 3.10, "shield_x": 18.00, "shield_y": 17.60,
        "pcb_z": 0.80, "antenna_x": 7.50,
    },
    "USB2514BI_AEZG": {"x": 6.00, "y": 6.00, "z": 0.90, "style": "QFN"},
    "CP2102N_A02_GQFN24R": {"x": 4.00, "y": 4.00, "z": 0.75, "style": "QFN"},
    "MAX98357AETE": {"x": 3.00, "y": 3.00, "z": 0.75, "style": "QFN"},
    "LM27762DSSR": {"x": 3.00, "y": 2.00, "z": 0.75, "style": "QFN"},
    "TPS562201DDCR": {"x": 2.90, "y": 1.60, "z": 1.00, "lead_span_y": 2.80, "style": "SOT"},
    "TDK_SPM4020T_3R3M": {"x": 4.40, "y": 4.10, "z": 2.00},
    "TPS2553DBVR": {"x": 2.90, "y": 1.60, "z": 1.15, "lead_span_y": 2.80, "style": "SOT"},
    "USBLC6_2SC6": {"x": 2.90, "y": 1.60, "z": 1.10, "lead_span_y": 2.80, "style": "SOT"},
    "TPS7A2033PDBVR": {"x": 2.90, "y": 1.60, "z": 1.15, "lead_span_y": 2.80, "style": "SOT"},
    "SN74LV1T34DBVR": {"x": 2.90, "y": 1.60, "z": 1.15, "lead_span_y": 2.80, "style": "SOT"},
    "MMBT3904LT1G": {"x": 2.90, "y": 1.30, "z": 1.00, "lead_span_y": 2.50, "style": "SOT"},
    "ABRACON_ABM8_24MHZ": {"x": 3.20, "y": 2.50, "z": 0.80},
    "HIROSE_FH35C_45S": {"x": 15.10, "y": 4.20, "z": 0.90, "pad_span_x": 13.80},
    "GCT_USB4105_GF_A": {
        "x": 8.94, "y": 7.35, "z": 3.16, "inner_w": 8.34, "inner_h": 2.56,
        "rear_overhang": 1.50, "cutout_w": 9.60, "cutout_h": 3.80,
    },
    "MILL_MAX_829_5PIN": {
        "x": 12.70, "insulator_y": 3.80, "insulator_z": 4.191,
        "mid_stroke_reach_y": 7.938, "tail_depth_below_pcb_top": 3.05,
        "plunger_dia": 1.07, "pin_x_offsets": (-5.08, -2.54, 0.0, +2.54, +5.08),
    },
    "JST_SM02B_GHS_TB": {"x": 5.75, "y": 4.50, "z": 4.25},
    "SK6812MINI_E": {
        "x": 3.20, "y": 2.80,
        "above_pcb_z": 0.58, "drop_through_z": 1.20,
    },
    "PASSIVE_0805": {"x": 2.00, "y": 1.25, "z": 1.25},
    "PASSIVE_0603": {"x": 1.60, "y": 0.80, "z": 0.72},
}

# Nested collection structure under root collection OwO_Terminal_V3
ROOT_COLLECTION_NAME = "OwO_Terminal_V3"
COLLECTION_NAMES = (
    "Enclosure",
    "Display_Assembly",
    "Rear_Audio_Assembly",
    "Dock_Magnet_Assembly",
    "Plinth_And_Light_Bar",
    "Fasteners",
    "Motherboard_PCB",
    "Motherboard_ICs_And_Silicon",
    "Motherboard_Connectors",
    "Motherboard_LEDs_And_Passives",
)
