#!/usr/bin/env python3
"""Unified Docked OwO Terminal S1-Audio (V3) + 2x1 OwO Pad System Assembly (#31/#108, ADR-0014).

Loads ALL real, fabrication-grade FOSS CAD solids into one shared ADR-0011 / ADR-0012 world
coordinate frame (78.0 x 107.0 x 50.0 mm docked monolith, desk plane Z = 0.00 mm):
  - OwO Terminal V3 build123d CNC/PC/steel enclosures (#73):
      OWO-V3-SHL-001, OWO-V3-BAS-001, OWO-V3-DIF-001, OWO-MAG-001
  - OwO Pad 2x1 build123d CNC/PC/steel enclosures (#11):
      OWO-PAD-SHL-001, OWO-PAD-BAS-001, OWO-PAD-DIF-001, OWO-MAG-001
  - Populated KiCad 10 3D PCBs & switch plate (#72):
      OwO-Terminal-S1-Audio-V3-PCB.step (406 solids),
      OwO-Pad-2x1-PCB.step (223 solids),
      OwO-Pad-Switch-Plate-1p5mm.step (1 solid)
  - Parametric build123d COTS internal models:
      Same Sky CES-693118-34L200 rear speaker + factory T1.0 mm EVA gasket,
      2.41" BOE B024JMV-N50-6DP0 AMOLED cover glass + panel + 1.00 mm Rogers PORON 4701-30 cushion,
      4x Ø8.0 x 3.0 mm N52 dock alignment magnets,
      3x Cherry MX2A-G1NB switches + 3x matte-black XDA PBT keycaps,
      2x recessed 50A silicone desk feet (Z = 0.00-1.00 mm desk gap).

Runs exact AABB-pruned OpenCASCADE B-Rep `.intersect()` interference analysis across all
components, verifies locked ADR-0011/ADR-0012 world datums (0.00 mm nominal coplanar
Diffuser Rim step at Z = 4.50-6.70 mm), and exports:
  - hardware/mcad/assembly/OwO-Docked-System-Assembly.step
  - hardware/mcad/assembly/OwO-USBC-Cable-Clearance-Models.step
  - hardware/mcad/assembly/exports/<ComponentName>.obj
  - hardware/mcad/assembly/assembly-signoff.json
  - hardware/mcad/assembly/assembly-verification-report.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import sys
from dataclasses import dataclass
from typing import Any

import build123d
from build123d import (
    Align,
    Box,
    BuildLine,
    BuildSketch,
    Compound,
    Cylinder,
    Line,
    Locations,
    Plane,
    Polyline,
    Pos,
    Rectangle,
    RectangleRounded,
    Shape,
    SlotOverall,
    Spline,
    export_obj,
    export_step,
    extrude,
    import_step,
    loft,
    make_face,
    sweep,
)

ASSEMBLY_DIR = pathlib.Path(__file__).resolve().parent
MCAD_DIR = ASSEMBLY_DIR.parent
HARDWARE_DIR = MCAD_DIR.parent
TERMINAL_MCAD_DIR = MCAD_DIR / "owo-terminal"
PAD_MCAD_DIR = MCAD_DIR / "owo-pad"

for _mcad_dir in (TERMINAL_MCAD_DIR, PAD_MCAD_DIR):
    if str(_mcad_dir) not in sys.path:
        sys.path.insert(0, str(_mcad_dir))
import build_pad_mcad as pad_mcad  # noqa: E402
import terminal_mcad_spec as term_spec  # noqa: E402

GATE1_HOLD_BANNER = term_spec.GATE1_HOLD_BANNER

# Canonical ordered component manifest (RULE-027 single source of truth shared by renderer & tests).
EXPECTED_COMPONENT_NAMES: tuple[str, ...] = (
    "OwO_Terminal_V3_Aluminum_Top_Shell",
    "OwO_Terminal_V3_Weighted_Base_Brass",
    "OwO_Terminal_V3_Diffuser_Rim_Polycarbonate",
    "OwO_Terminal_V3_Steel_Magnet_Keeper",
    "OwO_Terminal_V3_Silicone_Desk_Foot",
    "OwO_Terminal_V3_Main_PCB_FR4_ENIG",
    "OwO_Terminal_V3_Speaker_CES693118",
    "OwO_Terminal_V3_Speaker_Poron_Gasket",
    "OwO_Terminal_V3_AMOLED_Cover_Glass",
    "OwO_Terminal_V3_AMOLED_Panel_Module",
    "OwO_Terminal_V3_AMOLED_Poron_Cushion",
    "OwO_Terminal_V3_Dock_Magnet_Left_N52",
    "OwO_Terminal_V3_Dock_Magnet_Right_N52",
    "OwO_Pad_Aluminum_Top_Shell",
    "OwO_Pad_Weighted_Base_Brass",
    "OwO_Pad_Diffuser_Rim_Polycarbonate",
    "OwO_Pad_Steel_Magnet_Keeper",
    "OwO_Pad_Silicone_Desk_Foot",
    "OwO_Pad_Main_PCB_FR4_ENIG",
    "OwO_Pad_FR4_Switch_Plate",
    "OwO_Pad_Dock_Magnet_Left_N52",
    "OwO_Pad_Dock_Magnet_Right_N52",
    "OwO_Pad_Cherry_MX2A_Switches",
    "OwO_Pad_XDA_PBT_Keycaps",
    "USBC_Cable_Terminal_Host_J1",
    "USBC_Cable_Terminal_Hub1_J2",
)

# Standalone Pad rear USB-C cable exported separately (Pad J1 is occluded by Terminal when docked).
STANDALONE_CABLE_COMPONENT_NAME = "USBC_Cable_Pad_Standalone_J1"

# USB-IF Type-C R2.3 metal plug & GCT USB4105-GF-A datasheet (p. 1 "1.85 Min") mating geometry.
USBC_PLUG_TONGUE_WIDTH_MM = 8.25
USBC_PLUG_TONGUE_HEIGHT_MM = 2.40  # R1.20 full stadium ends
USBC_PLUG_TONGUE_LENGTH_MM = 6.65
GCT_USB4105_EXPOSED_TONGUE_MIN_MM = 1.85  # Official gct-usb4105-gf-a.pdf p. 1 "Plug and Receptacle Mating View"

USBC_OVERMOLD_PROFILES: dict[str, dict[str, float]] = {
    "usb_if_r23_max": {
        "width_mm": 12.35,
        "height_mm": 6.50,
        "length_mm": 18.00,
        "corner_radius_mm": 2.00,
        "boot_length_mm": 8.00,
        "tail_length_mm": 30.00,
        "cable_od_mm": 4.50,
    },
    "chunky_braided": {
        "width_mm": 13.00,
        "height_mm": 7.50,
        "length_mm": 22.00,
        "corner_radius_mm": 2.50,
        "boot_length_mm": 10.00,
        "tail_length_mm": 34.00,
        "cable_od_mm": 4.50,
    },
}

# Locked world placement offsets for KiCad 10 PCB & switch-plate STEP models (mm).
# KiCad exports board bottom face at Z = 0.00 mm (4-layer 1x7628 stackup top = 1.61 mm).
TERMINAL_PCB_WORLD_OFFSET_MM = (-35.00, 4.68, 7.30)
PAD_PCB_WORLD_OFFSET_MM = (-36.00, -36.50, 7.30)
PAD_SWITCH_PLATE_WORLD_OFFSET_MM = (-35.80, -35.40, 12.40)

# Material densities (g/cm^3) for mass calculation of B-Rep solids.
DENSITY_G_CM3: dict[str, float] = {
    "6061-T6_ALUMINUM": 2.70,
    "C36000_BRASS": 8.49,
    "POLYCARBONATE": 1.20,
    "AISI_1018_STEEL": 7.87,
    "SILICONE_50A": 1.15,
    "FR4_PCBA": 2.15,
    "FR4_BARE": 1.85,
    "ABS_SPEAKER_MODULE": 0.92,
    "PORON_FOAM": 0.32,
    "COVER_GLASS": 2.50,
    "AMOLED_PANEL": 2.20,
    "N52_NEODYMIUM": 7.50,
    "MX_SWITCH_ASM": 1.15,
    "PBT_KEYCAP": 1.32,
    "USBC_CABLE_ASM": 1.45,
}

# Intentional compliant mechanical contacts permitted in B-Rep interference analysis.
INTENTIONAL_COMPLIANT_PAIR_RULES: dict[frozenset[str], dict[str, Any]] = {
    frozenset({"OwO_Terminal_V3_Main_PCB_FR4_ENIG", "OwO_Pad_Main_PCB_FR4_ENIG"}): {
        "reason": (
            "Intentional Mill-Max 829-22-005-20-001101 spring pogo plunger mid-stroke "
            "compression (0.699 mm nominal stroke) mating against Mill-Max 399-10-105-10-008000 "
            "flat gold targets at Z_pogo = 10.17 mm (ADR-0012)."
        ),
        "allowed_x_mm": (-6.40, 6.40),
        "allowed_y_mm": (-0.90, 0.35),
        "allowed_z_mm": (9.50, 10.90),
    },
    frozenset({"OwO_Terminal_V3_Main_PCB_FR4_ENIG", "USBC_Cable_Terminal_Host_J1"}): {
        "reason": (
            "Intentional USB-IF Type-C R2.3 metal plug tongue (8.25 x 2.40 x 6.65 mm) seated "
            "4.80 mm inside Terminal Host GCT USB4105-GF-A receptacle J1 (X=-14.0 mm, 1.85 mm exposed)."
        ),
        "allowed_x_mm": (-18.50, -9.50),
        "allowed_y_mm": (47.50, 52.80),
        "allowed_z_mm": (9.00, 12.10),
    },
    frozenset({"OwO_Terminal_V3_Main_PCB_FR4_ENIG", "USBC_Cable_Terminal_Hub1_J2"}): {
        "reason": (
            "Intentional USB-IF Type-C R2.3 metal plug tongue (8.25 x 2.40 x 6.65 mm) seated "
            "4.80 mm inside Terminal Hub Port 1 GCT USB4105-GF-A receptacle J2 (X=+14.0 mm, 1.85 mm exposed)."
        ),
        "allowed_x_mm": (9.50, 18.50),
        "allowed_y_mm": (47.50, 52.80),
        "allowed_z_mm": (9.00, 12.10),
    },
}


@dataclass(frozen=True)
class AssemblyComponent:
    """Single named B-Rep component in the unified docked world coordinate frame."""

    name: str
    part_number: str
    subsystem: str
    source_kind: str
    source_relpath: str | None
    material_label: str
    density_key: str
    shape: Shape
    obj_linear_deflection: float = 0.03
    obj_angular_deflection: float = 0.35


def _rounded_prism_xy(
    x_min: float,
    y_min: float,
    x_max: float,
    y_max: float,
    radius_mm: float,
    z_min: float,
    z_max: float,
) -> Shape:
    width = x_max - x_min
    depth = y_max - y_min
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    with BuildSketch(Plane.XY.offset(z_min)) as sk:
        with Locations((cx, cy)):
            RectangleRounded(width, depth, radius_mm)
    return extrude(sk.sketch, amount=z_max - z_min)


def _plane_ramp() -> Plane:
    """Return Terminal V3 35.0 deg AMOLED ramp plane centered at DISPLAY_SLOPE_CENTER_S_MM."""
    ramp_sin = math.sin(term_spec.DISPLAY_RAMP_ANGLE_RAD)
    ramp_cos = math.cos(term_spec.DISPLAY_RAMP_ANGLE_RAD)
    origin = (
        0.0,
        term_spec.DISPLAY_SLOPE_CENTER_S_MM * ramp_cos,
        term_spec.FRONT_DOCK_WALL_HEIGHT_MM + term_spec.DISPLAY_SLOPE_CENTER_S_MM * ramp_sin,
    )
    return Plane(origin=origin, x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -ramp_sin, +ramp_cos))


def _build_speaker_and_gasket() -> tuple[Shape, Shape]:
    """Build Same Sky CES-693118-34L200 (69.6 x 17.9 x 31.0 mm incl. factory T1.0 mm adhesive EVA)."""
    half_w = 0.5 * term_spec.SPEAKER_WIDTH_MM
    y_front = term_spec.SPEAKER_FRONT_Y_MM
    y_rear = y_front + term_spec.SPEAKER_HOUSING_DEPTH_MM
    z_bot = term_spec.SPEAKER_Z_BOTTOM_MM
    z_top = term_spec.SPEAKER_Z_TOP_MM

    # Round vertical corners by R2.0 mm to clear Terminal internal cavity fillets cleanly.
    speaker = _rounded_prism_xy(-half_w, y_front, +half_w, y_rear, 2.0, z_bot, z_top)

    # Factory T1.0 mm single-sided adhesive EVA gasket (included in 17.9 +/- 0.5 mm datasheet depth,
    # 66.0 mm wide per same-sky-ces-693118-34l200.pdf p. 2) frames the 48 x 20 mm rear micro-dot grille.
    gasket_y_front = y_rear + 0.02
    gasket_thickness = term_spec.SPEAKER_FACTORY_EVA_GASKET_THICKNESS_MM - 0.07  # Clears real R3.00 rear bevel fillets (#304)
    gasket_plane = Plane(
        origin=(0.0, gasket_y_front, 0.5 * (z_bot + z_top)),
        x_dir=(1.0, 0.0, 0.0),
        z_dir=(0.0, 1.0, 0.0),
    )
    # Inner window 50.0 x 24.5 mm (Z in [18.20, 42.70]) leaves 100% of rear micro-dot grille holes
    # (Z in [18.50, 38.50]) unobstructed while keeping >= 3.25 mm EVA perimeter seal on the 31.0 mm housing.
    with BuildSketch(gasket_plane) as g_outer:
        RectangleRounded(66.00, term_spec.SPEAKER_HEIGHT_MM, 2.0)
    with BuildSketch(gasket_plane) as g_inner:
        RectangleRounded(50.0, 24.5, 1.5)
    gasket = extrude(g_outer.sketch, amount=gasket_thickness) - extrude(
        g_inner.sketch, amount=gasket_thickness + 0.2
    )
    return speaker, gasket


def _build_amoled_fpc_ribbon(panel_depth_bot_mm: float) -> Shape:
    """Build 3D 45-pin COF FPC ribbon (180-deg COF bend in +X relief pocket -> FPC slot -> J4 mouth, #304)."""
    ramp = _plane_ramp()
    fpc_width_mm = 13.80  # 45-pin 0.30 mm pitch Hirose FH35C-45S tail width (44 * 0.30 + 0.60)
    fpc_thick_mm = 0.15

    # 1. 180-deg COF bend in ramp-local (X, normal) plane inside +X COF bend relief pocket (X <= +26.35 < +27.10 mm).
    #    Plane normal = ramp y_dir (+S along slope), local X = world +X, local Y = ramp +Z (outward normal).
    ramp_sin = math.sin(term_spec.DISPLAY_RAMP_ANGLE_RAD)
    ramp_cos = math.cos(term_spec.DISPLAY_RAMP_ANGLE_RAD)
    ramp_origin = ramp.origin
    cof_plane = Plane(
        origin=(0.0, ramp_origin.Y, ramp_origin.Z),
        x_dir=(1.0, 0.0, 0.0),
        z_dir=(0.0, ramp_cos, ramp_sin),
    )
    x_panel_edge = 0.5 * term_spec.DISPLAY_PANEL_WIDTH_MM  # +25.78 mm
    z_top = -(panel_depth_bot_mm - 0.15)                   # exits rear of +X panel edge
    z_bot = -(panel_depth_bot_mm + 0.42)                   # folded return behind panel (-1.79 mm > -2.00 mm floor)
    z_mid = 0.5 * (z_top + z_bot)
    bend_r = 0.5 * (z_top - z_bot)                         # ~0.285 mm inner bend radius -> outer X = 26.22 mm < 27.10 mm
    x_slot = term_spec.DISPLAY_FPC_SLOT_X_OFFSET_MM        # +22.00 mm

    # Sweep thin cross-section along the 180-deg COF loop from +X panel edge back to FPC slot X=+22.00 mm.
    pts_cof: list[tuple[float, float]] = [(x_panel_edge + 0.02, z_top)]
    for i in range(1, 10):
        theta = math.pi * 0.5 - (math.pi * i / 10.0)
        pts_cof.append((x_panel_edge + 0.02 + bend_r * math.cos(theta), z_mid + bend_r * math.sin(theta)))
    pts_cof.append((x_panel_edge + 0.02, z_bot))
    pts_cof.append((x_slot, z_bot))
    pts_cof.append((x_slot, -(term_spec.RAMP_NORMAL_WALL_THICKNESS_MM + 5.10)))

    # Extrude thickened COF + through-slot profile symmetrically along ramp slope S (13.80 mm wide).
    outer_pts: list[tuple[float, float]] = []
    inner_pts: list[tuple[float, float]] = []
    half_t = 0.5 * fpc_thick_mm
    for idx, (px, py) in enumerate(pts_cof):
        if idx == 0:
            tx, ty = pts_cof[1][0] - px, pts_cof[1][1] - py
        elif idx == len(pts_cof) - 1:
            tx, ty = px - pts_cof[idx - 1][0], py - pts_cof[idx - 1][1]
        else:
            tx, ty = pts_cof[idx + 1][0] - pts_cof[idx - 1][0], pts_cof[idx + 1][1] - pts_cof[idx - 1][1]
        t_len = max(math.hypot(tx, ty), 1e-6)
        nx, ny = -ty / t_len, tx / t_len
        outer_pts.append((px + half_t * nx, py + half_t * ny))
        inner_pts.append((px - half_t * nx, py - half_t * ny))
    with BuildSketch(cof_plane) as sk_cof:
        with BuildLine():
            Polyline(*(outer_pts + list(reversed(inner_pts))), close=True)
        make_face()
    cof_bend_and_slot = extrude(sk_cof.sketch, amount=0.5 * fpc_width_mm, both=True)

    # 2. Internal cavity S-curve tail routing below the 35 deg inner ramp ceiling (Z <= 24.10 < 24.66 @ Y=12.58)
    #    down to J4 (+X entry at X=+12.40, Y=19.48, Z=9.65).
    j4_y_center = 19.48
    j4_entry_x = 12.40  # +0.32 mm clear of J4 (+12.08 mm) mouth so 0.0000 mm^3 PCB interference
    j4_entry_z = 9.65
    tail_plane = Plane(origin=(0.0, j4_y_center, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))
    pts_tail = [
        (x_slot, 24.10),
        (20.60, 19.50),
        (18.50, 14.50),
        (16.20, 11.20),
        (14.20, 9.85),
        (j4_entry_x, j4_entry_z),
    ]
    outer_t: list[tuple[float, float]] = []
    inner_t: list[tuple[float, float]] = []
    for idx, (px, pz) in enumerate(pts_tail):
        if idx == 0:
            tx, tz = pts_tail[1][0] - px, pts_tail[1][1] - pz
        elif idx == len(pts_tail) - 1:
            tx, tz = px - pts_tail[idx - 1][0], pz - pts_tail[idx - 1][1]
        else:
            tx, tz = pts_tail[idx + 1][0] - pts_tail[idx - 1][0], pts_tail[idx + 1][1] - pts_tail[idx - 1][1]
        t_len = max(math.hypot(tx, tz), 1e-6)
        nx, nz = -tz / t_len, tx / t_len
        outer_t.append((px + half_t * nx, pz + half_t * nz))
        inner_t.append((px - half_t * nx, pz - half_t * nz))
    with BuildSketch(tail_plane) as sk_tail:
        with BuildLine():
            Polyline(*(outer_t + list(reversed(inner_t))), close=True)
        make_face()
    cavity_tail = extrude(sk_tail.sketch, amount=0.5 * fpc_width_mm, both=True)
    return Compound(children=[cof_bend_and_slot, cavity_tail])


def _build_amoled_stack() -> tuple[Shape, Shape, Shape]:
    """Build Path B 2.41" BOE B024JMV-N50-6DP0 cover glass, bare AMOLED panel + 45-pin COF FPC & 1.00 mm PORON cushion."""
    ramp = _plane_ramp()

    def _ramp_slab(
        w_mm: float,
        h_mm: float,
        r_mm: float,
        depth_top_mm: float,
        thickness_mm: float,
        x_offset_mm: float = 0.0,
    ) -> Shape:
        with BuildSketch(ramp.offset(-depth_top_mm)) as sk:
            with Locations((x_offset_mm, 0.0)):
                RectangleRounded(w_mm, h_mm, r_mm)
        return extrude(sk.sketch, amount=-thickness_mm)

    # Tier-1 pocket: 54.16 x 41.32 x 0.83 mm -> 0.55 mm cover glass on 0.25 mm 3M 4905/5915 VHB (-0.030 mm recess).
    glass_depth_top = round(
        term_spec.DISPLAY_OUTER_POCKET_DEPTH_MM
        - term_spec.DISPLAY_VHB_THICKNESS_MM
        - term_spec.DISPLAY_COVER_GLASS_THICKNESS_MM,
        4,
    )
    cover_glass = _ramp_slab(
        term_spec.DISPLAY_COVER_GLASS_WIDTH_MM,
        term_spec.DISPLAY_COVER_GLASS_HEIGHT_MM,
        term_spec.DISPLAY_COVER_GLASS_CORNER_RADIUS_MM,
        depth_top_mm=glass_depth_top,
        thickness_mm=term_spec.DISPLAY_COVER_GLASS_THICKNESS_MM,
    )
    # Tier-2 cradle: 51.96 x 39.12 x 2.00 mm -> 0.78 mm peeled bare AMOLED + 45-pin COF FPC ribbon + 1.00 mm PORON.
    panel_depth_top = round(glass_depth_top + term_spec.DISPLAY_COVER_GLASS_THICKNESS_MM + 0.01, 4)
    panel_body = _ramp_slab(
        term_spec.DISPLAY_PANEL_WIDTH_MM,
        term_spec.DISPLAY_PANEL_HEIGHT_MM,
        term_spec.DISPLAY_PANEL_CORNER_RADIUS_MM,
        depth_top_mm=panel_depth_top,
        thickness_mm=term_spec.DISPLAY_PANEL_THICKNESS_MM,
    )
    panel_depth_bot = round(panel_depth_top + term_spec.DISPLAY_PANEL_THICKNESS_MM, 4)
    fpc_ribbon = _build_amoled_fpc_ribbon(panel_depth_bot)
    panel = Compound(children=[panel_body, fpc_ribbon])
    # 1.00 mm Rogers PORON 4701-30 installed compressed inside Tier-2 rear gap (36.0% nom compression, #176/#304).
    installed_poron_t = round(
        min(
            term_spec.DISPLAY_PORON_THICKNESS_MM,
            term_spec.DISPLAY_INNER_CRADLE_DEPTH_MM - panel_depth_bot - 0.02,
        ),
        4,
    )
    poron_depth_top = round(term_spec.DISPLAY_INNER_CRADLE_DEPTH_MM - installed_poron_t - 0.01, 4)
    poron = _ramp_slab(
        term_spec.DISPLAY_PORON_WIDTH_MM,
        term_spec.DISPLAY_PORON_HEIGHT_MM,
        term_spec.DISPLAY_PORON_CORNER_RADIUS_MM,
        depth_top_mm=poron_depth_top,
        thickness_mm=installed_poron_t,
        x_offset_mm=term_spec.DISPLAY_PORON_X_OFFSET_MM,
    )
    return cover_glass, panel, poron


def _build_n52_magnet(center_x_mm: float, center_y_mm: float, center_z_mm: float) -> Shape:
    """Build captive Ø8.0 x 3.0 mm N52 alignment magnet oriented along world Y."""
    plane = Plane(
        origin=(center_x_mm, center_y_mm - 0.5 * term_spec.MAGNET_THICKNESS_MM, center_z_mm),
        x_dir=(1.0, 0.0, 0.0),
        z_dir=(0.0, 1.0, 0.0),
    )
    return plane * Cylinder(
        radius=0.5 * term_spec.MAGNET_DIAMETER_MM,
        height=term_spec.MAGNET_THICKNESS_MM,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )


def build_usbc_cable_assembly(
    center_x_mm: float,
    center_z_mm: float,
    receptacle_mouth_y_mm: float,
    profile_name: str = "chunky_braided",
    use_stadium_overmold: bool = False,
) -> Shape:
    """Build parametric 3D USB-C plug + overmold + strain relief + Ø4.5 mm braided cable tail along +Y."""
    if profile_name not in USBC_OVERMOLD_PROFILES:
        raise ValueError(f"Unknown USB-C overmold profile: {profile_name!r}")
    cfg = USBC_OVERMOLD_PROFILES[profile_name]
    y_overmold_front = receptacle_mouth_y_mm + GCT_USB4105_EXPOSED_TONGUE_MIN_MM
    y_tongue_tip = y_overmold_front - USBC_PLUG_TONGUE_LENGTH_MM
    y_overmold_rear = y_overmold_front + cfg["length_mm"]
    y_boot_rear = y_overmold_rear + cfg["boot_length_mm"]

    # Plane with x_dir=+X, z_dir=-Y has y_dir=+Z; negative extrude extends along +Y.
    def _xz_plane(y_mm: float) -> Plane:
        return Plane(origin=(0.0, y_mm, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))

    with BuildSketch(_xz_plane(y_tongue_tip)) as sk_tongue:
        with Locations((center_x_mm, center_z_mm)):
            SlotOverall(USBC_PLUG_TONGUE_WIDTH_MM, USBC_PLUG_TONGUE_HEIGHT_MM)
    metal_tongue = extrude(sk_tongue.sketch, amount=-(USBC_PLUG_TONGUE_LENGTH_MM + 0.20))

    with BuildSketch(_xz_plane(y_overmold_front)) as sk_overmold:
        with Locations((center_x_mm, center_z_mm)):
            if use_stadium_overmold:
                SlotOverall(cfg["width_mm"], cfg["height_mm"])
            else:
                RectangleRounded(cfg["width_mm"], cfg["height_mm"], cfg["corner_radius_mm"])
    overmold = extrude(sk_overmold.sketch, amount=-cfg["length_mm"])

    # Tapered strain relief boot + Ø4.5 mm braided cable tail.
    with BuildSketch(_xz_plane(y_overmold_rear - 0.10)) as sk_boot_start:
        with Locations((center_x_mm, center_z_mm)):
            RectangleRounded(cfg["width_mm"] * 0.68, cfg["height_mm"] * 0.78, 1.80)
    with BuildSketch(_xz_plane(y_boot_rear)) as sk_boot_end:
        with Locations((center_x_mm, center_z_mm)):
            RectangleRounded(cfg["cable_od_mm"] + 1.10, cfg["cable_od_mm"] + 1.10, (cfg["cable_od_mm"] + 1.10) * 0.45)
    strain_boot = loft([sk_boot_start.sketch, sk_boot_end.sketch])

    tail_plane = Plane(
        origin=(center_x_mm, y_boot_rear - 0.15, center_z_mm),
        x_dir=(1.0, 0.0, 0.0),
        z_dir=(0.0, 1.0, 0.0),
    )
    cable_tail = tail_plane * Cylinder(
        radius=0.5 * cfg["cable_od_mm"],
        height=cfg["tail_length_mm"],
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )
    return (metal_tongue + overmold + strain_boot + cable_tail).clean()


def _measure_receptacle_from_pcb(pcb_shape: Shape, target_x_mm: float, min_y_mm: float) -> dict[str, float]:
    """Measure exact GCT USB4105-GF-A 3D receptacle bounds from a real KiCad 10 PCB STEP."""
    sols = [
        s
        for s in pcb_shape.solids()
        if abs(0.5 * (s.bounding_box().min.X + s.bounding_box().max.X) - target_x_mm) < 6.0
        and s.bounding_box().max.Y > min_y_mm
        and s.bounding_box().max.Z > 9.0
    ]
    if not sols:
        raise RuntimeError(f"Failed to locate KiCad 10 GCT USB4105 receptacle near X={target_x_mm} mm")
    # Main stainless outer shell is the largest solid at the port (vol ~207 mm^3); front mouth sits at shell max Y.
    shell_solid = max(sols, key=lambda s: s.volume)
    sbb = shell_solid.bounding_box()
    return {
        "center_x_mm": round(0.5 * (sbb.min.X + sbb.max.X), 3),
        "width_mm": round(sbb.size.X, 3),
        "body_y_min_mm": round(sbb.min.Y, 3),
        "mouth_y_mm": round(sbb.max.Y, 3),
        "z_min_mm": round(sbb.min.Z, 3),
        "z_max_mm": round(sbb.max.Z, 3),
        "center_z_mm": round(0.5 * (sbb.min.Z + sbb.max.Z), 3),
    }


def _build_pad_switches_and_keycaps() -> tuple[Shape, Shape]:
    """Build 3x Cherry MX2A-G1NB switches and 3x matte-black XDA PBT keycaps at Y = -22.50 mm."""
    key_xs = (-19.05, 0.00, +19.05)
    key_y = -22.50

    switch_solids: list[Shape] = []
    keycap_solids: list[Shape] = []
    for kx in key_xs:
        # Lower housing (Z = 9.00..13.95 mm overlaps cleanly into Z = 13.92 mm flange for 1 manifold solid/switch).
        lower = _rounded_prism_xy(kx - 6.90, key_y - 6.90, kx + 6.90, key_y + 6.90, 0.85, 9.00, 13.95)
        # Seating flange resting directly above 1.50 mm FR-4 switch plate (Z = 13.92..14.70 mm).
        flange = Pos(kx, key_y, 13.92) * Box(15.40, 15.40, 0.78, align=(Align.CENTER, Align.CENTER, Align.MIN))
        # Tapered MX2A clear upper housing (Z = 14.70..19.20 mm).
        with BuildSketch(Plane.XY.offset(14.70)) as s_bot:
            with Locations((kx, key_y)):
                RectangleRounded(13.80, 13.80, 0.60)
        with BuildSketch(Plane.XY.offset(19.20)) as s_top:
            with Locations((kx, key_y)):
                RectangleRounded(10.60, 10.60, 0.60)
        upper = loft([s_bot.sketch, s_top.sketch])
        # Tactile MX cross stem (Z = 19.20..22.60 mm).
        stem_x = Pos(kx, key_y, 19.20) * Box(4.00, 1.25, 3.40, align=(Align.CENTER, Align.CENTER, Align.MIN))
        stem_y = Pos(kx, key_y, 19.20) * Box(1.25, 4.00, 3.40, align=(Align.CENTER, Align.CENTER, Align.MIN))
        switch_solids.append((lower + flange + upper + stem_x + stem_y).clean())

        # Matte-black XDA PBT keycap (Z = 20.05..28.80 mm, hollow interior clears MX cross stem).
        with BuildSketch(Plane.XY.offset(20.05)) as kc_bot:
            with Locations((kx, key_y)):
                RectangleRounded(18.00, 18.00, 1.20)
        with BuildSketch(Plane.XY.offset(28.80)) as kc_top:
            with Locations((kx, key_y)):
                RectangleRounded(14.20, 14.20, 1.40)
        keycap_outer = loft([kc_bot.sketch, kc_top.sketch])
        # Interior hollow clears the 4.0 x 4.0 mm MX stem with >= 1.5 mm wall thickness at tapered top.
        keycap_cavity = Pos(kx, key_y, 20.00) * Box(
            12.20, 12.20, 5.80, align=(Align.CENTER, Align.CENTER, Align.MIN)
        )
        keycap_solids.append((keycap_outer - keycap_cavity).clean())

    return Compound(children=switch_solids), Compound(children=keycap_solids)


def _load_step_relative(rel_path: pathlib.Path, offset_mm: tuple[float, float, float] | None = None) -> Shape:
    abs_path = HARDWARE_DIR / rel_path
    if not abs_path.is_file():
        raise FileNotFoundError(f"Required fabrication STEP model not found: {abs_path}")
    shape = import_step(str(abs_path))
    if offset_mm is not None:
        shape = Pos(*offset_mm) * shape
    return shape


def assemble_docked_system() -> list[AssemblyComponent]:
    """Load all real build123d enclosures, KiCad 10 PCBs & COTS internals into shared world coordinates."""
    speaker, speaker_gasket = _build_speaker_and_gasket()
    amoled_glass, amoled_panel, amoled_poron = _build_amoled_stack()
    pad_switches, pad_keycaps = _build_pad_switches_and_keycaps()

    # Same-sheet-lot 1/16" 50A silicone feet w/ anti-rock center relief & EVT screw-access cutouts (#176).
    term_foot = _rounded_prism_xy(-35.0, 4.0, +35.0, 63.0, 1.2, 0.00, term_spec.SILICONE_FOOT_THICKNESS_MM)
    term_foot = term_foot - _rounded_prism_xy(
        -23.0, 16.0, +23.0, 51.0, 4.0, -0.05, term_spec.SILICONE_FOOT_THICKNESS_MM + 0.05
    )
    for hx, hy in ((-30.50, 8.68), (+30.50, 8.68)):
        term_foot = term_foot - Pos(hx, hy, 0.5 * term_spec.SILICONE_FOOT_THICKNESS_MM) * Cylinder(
            3.00, term_spec.SILICONE_FOOT_THICKNESS_MM + 0.10
        )

    pad_foot = _rounded_prism_xy(-35.6, -36.0, +35.6, -4.0, 1.6, 0.00, term_spec.SILICONE_FOOT_THICKNESS_MM)
    pad_foot = pad_foot - _rounded_prism_xy(
        -24.0, -27.0, +24.0, -13.0, 3.0, -0.05, term_spec.SILICONE_FOOT_THICKNESS_MM + 0.05
    )
    for hx, hy in ((-33.00, -33.20), (+33.00, -33.20), (-33.00, -13.00), (+33.00, -13.00)):
        sign_x = -1.0 if hx < 0 else 1.0
        notch_cyl = Pos(hx, hy, 0.5 * term_spec.SILICONE_FOOT_THICKNESS_MM) * Cylinder(
            2.50, term_spec.SILICONE_FOOT_THICKNESS_MM + 0.10
        )
        x0, x1 = min(hx, hx + sign_x * 4.0), max(hx, hx + sign_x * 4.0)
        notch_slot = Pos(
            0.5 * (x0 + x1), hy, 0.5 * term_spec.SILICONE_FOOT_THICKNESS_MM
        ) * Box(x1 - x0, 5.00, term_spec.SILICONE_FOOT_THICKNESS_MM + 0.10)
        pad_foot = pad_foot - (notch_cyl + notch_slot)

    # Captive blind N52 magnets centered inside their 3.12 mm DP420 channels (+0.06 mm/side bondline).
    term_mag_y = term_spec.MAGNET_CHANNEL_Y_MIN_MM + 0.06 + 0.5 * term_spec.MAGNET_THICKNESS_MM  # +3.06 mm
    pad_mag_y = (0.95 - 0.50) - 0.06 - 0.5 * term_spec.MAGNET_THICKNESS_MM  # -1.11 mm

    components = [
        # --- OwO Terminal S1-Audio (V3) real build123d enclosures (#73) ---
        AssemblyComponent(
            name="OwO_Terminal_V3_Aluminum_Top_Shell",
            part_number="OWO-V3-SHL-001",
            subsystem="OwO Terminal V3 Enclosure",
            source_kind="build123d_step",
            source_relpath="hardware/mcad/owo-terminal/pcbway/02-cnc-aluminum-shell/OWO-V3-SHL-001.step",
            material_label="6061-T6 Aluminum (Bead Blast #120 + Matte Black Anodize)",
            density_key="6061-T6_ALUMINUM",
            shape=_load_step_relative(
                pathlib.Path("mcad/owo-terminal/pcbway/02-cnc-aluminum-shell/OWO-V3-SHL-001.step")
            ),
            obj_linear_deflection=0.04,
            obj_angular_deflection=0.35,
        ),
        AssemblyComponent(
            name="OwO_Terminal_V3_Weighted_Base_Brass",
            part_number="OWO-V3-BAS-001",
            subsystem="OwO Terminal V3 Plinth",
            source_kind="build123d_step",
            source_relpath="hardware/mcad/owo-terminal/pcbway/03-cnc-weighted-base/OWO-V3-BAS-001.step",
            material_label="C36000 Free-Machining Brass (Satin Bead Blast + Matte Lacquer)",
            density_key="C36000_BRASS",
            shape=_load_step_relative(
                pathlib.Path("mcad/owo-terminal/pcbway/03-cnc-weighted-base/OWO-V3-BAS-001.step")
            ),
            obj_linear_deflection=0.04,
            obj_angular_deflection=0.35,
        ),
        AssemblyComponent(
            name="OwO_Terminal_V3_Diffuser_Rim_Polycarbonate",
            part_number="OWO-V3-DIF-001",
            subsystem="OwO Terminal V3 Plinth",
            source_kind="build123d_step",
            source_relpath="hardware/mcad/owo-terminal/pcbway/04-diffuser-rim/OWO-V3-DIF-001.step",
            material_label="Smoky-Grey Translucent Polycarbonate (#220 Matte Bead Frost)",
            density_key="POLYCARBONATE",
            shape=_load_step_relative(
                pathlib.Path("mcad/owo-terminal/pcbway/04-diffuser-rim/OWO-V3-DIF-001.step")
            ),
            obj_linear_deflection=0.03,
            obj_angular_deflection=0.35,
        ),
        AssemblyComponent(
            name="OwO_Terminal_V3_Steel_Magnet_Keeper",
            part_number="OWO-MAG-001",
            subsystem="OwO Terminal V3 Dock",
            source_kind="build123d_step",
            source_relpath="hardware/mcad/owo-terminal/pcbway/05-steel-keeper/OWO-MAG-001.step",
            material_label="AISI 1018 Steel (1.00 mm Laser + Bend + Electroless Ni)",
            density_key="AISI_1018_STEEL",
            shape=_load_step_relative(
                pathlib.Path("mcad/owo-terminal/pcbway/05-steel-keeper/OWO-MAG-001.step")
            ),
        ),
        AssemblyComponent(
            name="OwO_Terminal_V3_Silicone_Desk_Foot",
            part_number="OWO-V3-FOOT-001",
            subsystem="OwO Terminal V3 Plinth",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label='COTS 1/16" (1.59 mm) 50A Matte Black Silicone w/ Factory Silicone PSA',
            density_key="SILICONE_50A",
            shape=term_foot,
        ),
        # --- OwO Terminal V3 real populated KiCad 10 4-layer Black & Gold PCB (#72) ---
        AssemblyComponent(
            name="OwO_Terminal_V3_Main_PCB_FR4_ENIG",
            part_number="OWO-V3-PCB-001",
            subsystem="OwO Terminal V3 Electronics",
            source_kind="kicad10_step",
            source_relpath="hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3-PCB.step",
            material_label='4-Layer FR-4 Matte Black LPI + ENIG 2U" + White Silk (154 footprints)',
            density_key="FR4_PCBA",
            shape=_load_step_relative(
                pathlib.Path("ecad/owo-terminal/OwO-Terminal-S1-Audio-V3-PCB.step"),
                offset_mm=TERMINAL_PCB_WORLD_OFFSET_MM,
            ),
            obj_linear_deflection=0.06,
            obj_angular_deflection=0.45,
        ),
        # --- OwO Terminal V3 COTS internals ---
        AssemblyComponent(
            name="OwO_Terminal_V3_Speaker_CES693118",
            part_number="CES-693118-34L200",
            subsystem="OwO Terminal V3 Audio",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label="Same Sky Factory-Sealed Speaker (69.6 x 31.0 x 17.9 mm, 4 Ohm 3W)",
            density_key="ABS_SPEAKER_MODULE",
            shape=speaker,
        ),
        AssemblyComponent(
            name="OwO_Terminal_V3_Speaker_Poron_Gasket",
            part_number="CES-693118-EVA-GASKET",
            subsystem="OwO Terminal V3 Audio",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label="Factory T1.0 mm Single-Sided Adhesive EVA Gasket (included in 17.9 mm CES-693118 depth)",
            density_key="PORON_FOAM",
            shape=speaker_gasket,
        ),
        AssemblyComponent(
            name="OwO_Terminal_V3_AMOLED_Cover_Glass",
            part_number="BOE-B024JMV-GLASS",
            subsystem="OwO Terminal V3 Display",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label=(
                f"2.41-Inch Optical Cover Glass ({term_spec.DISPLAY_COVER_GLASS_WIDTH_MM:.2f} x "
                f"{term_spec.DISPLAY_COVER_GLASS_HEIGHT_MM:.2f} x {term_spec.DISPLAY_COVER_GLASS_THICKNESS_MM:.2f} mm, "
                "Path B Flush + 0.25 mm 3M 4905/5915 VHB)"
            ),
            density_key="COVER_GLASS",
            shape=amoled_glass,
        ),
        AssemblyComponent(
            name="OwO_Terminal_V3_AMOLED_Panel_Module",
            part_number="BOE-B024JMV-N50-6DP0",
            subsystem="OwO Terminal V3 Display",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label="2.41-Inch 600x450 RM690B0 QSPI AMOLED Panel (51.56 x 38.72 x 0.78 mm peeled + 45-pin COF FPC)",
            density_key="AMOLED_PANEL",
            shape=amoled_panel,
        ),
        AssemblyComponent(
            name="OwO_Terminal_V3_AMOLED_Poron_Cushion",
            part_number="OWO-V3-PORON-DISP",
            subsystem="OwO Terminal V3 Display",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label='1.00 mm (0.039") Rogers PORON 4701-30 AMOLED Backing Cushion (36% nom compression)',
            density_key="PORON_FOAM",
            shape=amoled_poron,
        ),
        AssemblyComponent(
            name="OwO_Terminal_V3_Dock_Magnet_Left_N52",
            part_number="METRIC-N52-D8X3",
            subsystem="OwO Terminal V3 Dock",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label="Ø8.0 x 3.0 mm N52 Neodymium (Ni-Cu-Ni, X = -16.50, Z = 14.80 mm)",
            density_key="N52_NEODYMIUM",
            shape=_build_n52_magnet(-term_spec.MAGNET_X_OFFSET_MM, term_mag_y, term_spec.MAGNET_Z_CENTER_MM),
        ),
        AssemblyComponent(
            name="OwO_Terminal_V3_Dock_Magnet_Right_N52",
            part_number="METRIC-N52-D8X3",
            subsystem="OwO Terminal V3 Dock",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label="Ø8.0 x 3.0 mm N52 Neodymium (Ni-Cu-Ni, X = +16.50, Z = 14.80 mm)",
            density_key="N52_NEODYMIUM",
            shape=_build_n52_magnet(+term_spec.MAGNET_X_OFFSET_MM, term_mag_y, term_spec.MAGNET_Z_CENTER_MM),
        ),
        # --- OwO Pad 2x1 real build123d enclosures (#11) ---
        AssemblyComponent(
            name="OwO_Pad_Aluminum_Top_Shell",
            part_number="OWO-PAD-SHL-001",
            subsystem="OwO Pad Enclosure",
            source_kind="build123d_step",
            source_relpath="hardware/mcad/owo-pad/pcbway/02-cnc-aluminum-shell/OWO-PAD-SHL-001.step",
            material_label="6061-T6 Aluminum (Bead Blast #120 + Matte Black Anodize)",
            density_key="6061-T6_ALUMINUM",
            shape=_load_step_relative(
                pathlib.Path("mcad/owo-pad/pcbway/02-cnc-aluminum-shell/OWO-PAD-SHL-001.step")
            ),
            obj_linear_deflection=0.04,
            obj_angular_deflection=0.35,
        ),
        AssemblyComponent(
            name="OwO_Pad_Weighted_Base_Brass",
            part_number="OWO-PAD-BAS-001",
            subsystem="OwO Pad Plinth",
            source_kind="build123d_step",
            source_relpath="hardware/mcad/owo-pad/pcbway/03-cnc-weighted-base/OWO-PAD-BAS-001.step",
            material_label="C36000 Free-Machining Brass (Satin Bead Blast + Matte Lacquer)",
            density_key="C36000_BRASS",
            shape=_load_step_relative(
                pathlib.Path("mcad/owo-pad/pcbway/03-cnc-weighted-base/OWO-PAD-BAS-001.step")
            ),
            obj_linear_deflection=0.04,
            obj_angular_deflection=0.35,
        ),
        AssemblyComponent(
            name="OwO_Pad_Diffuser_Rim_Polycarbonate",
            part_number="OWO-PAD-DIF-001",
            subsystem="OwO Pad Plinth",
            source_kind="build123d_step",
            source_relpath="hardware/mcad/owo-pad/pcbway/04-diffuser-rim/OWO-PAD-DIF-001.step",
            material_label="Smoky-Grey Translucent Polycarbonate (#220 Matte Bead Frost)",
            density_key="POLYCARBONATE",
            shape=_load_step_relative(
                pathlib.Path("mcad/owo-pad/pcbway/04-diffuser-rim/OWO-PAD-DIF-001.step")
            ),
            obj_linear_deflection=0.03,
            obj_angular_deflection=0.35,
        ),
        AssemblyComponent(
            name="OwO_Pad_Steel_Magnet_Keeper",
            part_number="OWO-MAG-001",
            subsystem="OwO Pad Dock",
            source_kind="build123d_step",
            source_relpath="hardware/mcad/owo-pad/pcbway/05-steel-keeper/OWO-MAG-001.step",
            material_label="AISI 1018 Steel (1.00 mm Laser + Bend + Electroless Ni)",
            density_key="AISI_1018_STEEL",
            shape=_load_step_relative(
                pathlib.Path("mcad/owo-pad/pcbway/05-steel-keeper/OWO-MAG-001.step")
            ),
        ),
        AssemblyComponent(
            name="OwO_Pad_Silicone_Desk_Foot",
            part_number="OWO-PAD-FOOT-001",
            subsystem="OwO Pad Plinth",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label='COTS 1/16" (1.59 mm) 50A Matte Black Silicone w/ Factory Silicone PSA',
            density_key="SILICONE_50A",
            shape=pad_foot,
        ),
        # --- OwO Pad real populated KiCad 10 PCB + 1.5 mm FR-4 Switch Plate (#72) ---
        AssemblyComponent(
            name="OwO_Pad_Main_PCB_FR4_ENIG",
            part_number="OWO-PAD-PCB-001",
            subsystem="OwO Pad Electronics",
            source_kind="kicad10_step",
            source_relpath="hardware/ecad/owo-pad/OwO-Pad-2x1-PCB.step",
            material_label='4-Layer FR-4 Matte Black LPI + ENIG 2U" + White Silk (88 footprints)',
            density_key="FR4_PCBA",
            shape=_load_step_relative(
                pathlib.Path("ecad/owo-pad/OwO-Pad-2x1-PCB.step"),
                offset_mm=PAD_PCB_WORLD_OFFSET_MM,
            ),
            obj_linear_deflection=0.06,
            obj_angular_deflection=0.45,
        ),
        AssemblyComponent(
            name="OwO_Pad_FR4_Switch_Plate",
            part_number="OWO-PAD-PLT-001",
            subsystem="OwO Pad Keys",
            source_kind="kicad10_step",
            source_relpath="hardware/ecad/owo-pad/switch-plate/OwO-Pad-Switch-Plate-1p5mm.step",
            material_label='1.5 mm FR-4 Switch Plate (Matte Black LPI + ENIG 2U")',
            density_key="FR4_BARE",
            shape=_load_step_relative(
                pathlib.Path("ecad/owo-pad/switch-plate/OwO-Pad-Switch-Plate-1p5mm.step"),
                offset_mm=PAD_SWITCH_PLATE_WORLD_OFFSET_MM,
            ),
        ),
        # --- OwO Pad COTS internals ---
        AssemblyComponent(
            name="OwO_Pad_Dock_Magnet_Left_N52",
            part_number="METRIC-N52-D8X3",
            subsystem="OwO Pad Dock",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label="Ø8.0 x 3.0 mm N52 Neodymium (Ni-Cu-Ni, X = -16.50, Z = 14.80 mm)",
            density_key="N52_NEODYMIUM",
            shape=_build_n52_magnet(-term_spec.MAGNET_X_OFFSET_MM, pad_mag_y, term_spec.MAGNET_Z_CENTER_MM),
        ),
        AssemblyComponent(
            name="OwO_Pad_Dock_Magnet_Right_N52",
            part_number="METRIC-N52-D8X3",
            subsystem="OwO Pad Dock",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label="Ø8.0 x 3.0 mm N52 Neodymium (Ni-Cu-Ni, X = +16.50, Z = 14.80 mm)",
            density_key="N52_NEODYMIUM",
            shape=_build_n52_magnet(+term_spec.MAGNET_X_OFFSET_MM, pad_mag_y, term_spec.MAGNET_Z_CENTER_MM),
        ),
        AssemblyComponent(
            name="OwO_Pad_Cherry_MX2A_Switches",
            part_number="CHERRY-MX2A-G1NB",
            subsystem="OwO Pad Keys",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label="3x Cherry MX2A-G1NB RGB Clear-Housing Tactile Brown Switches",
            density_key="MX_SWITCH_ASM",
            shape=pad_switches,
        ),
        AssemblyComponent(
            name="OwO_Pad_XDA_PBT_Keycaps",
            part_number="OWO-PAD-KEYCAP-XDA",
            subsystem="OwO Pad Keys",
            source_kind="cots_parametric",
            source_relpath=None,
            material_label="3x Matte-Black XDA Profile PBT Keycaps (Z_top = 28.80 mm)",
            density_key="PBT_KEYCAP",
            shape=pad_keycaps,
        ),
    ]

    # Seat realistic chunky aftermarket braided USB-C cables (13.0 x 7.5 x 22.0 mm overmold + boot + Ø4.5 tail)
    # directly onto the real KiCad 10 GCT USB4105-GF-A 3D receptacles on Terminal J1 & J2!
    term_pcb_shape = next(c.shape for c in components if c.name == "OwO_Terminal_V3_Main_PCB_FR4_ENIG")
    j1_rec = _measure_receptacle_from_pcb(term_pcb_shape, -14.00, 46.0)
    j2_rec = _measure_receptacle_from_pcb(term_pcb_shape, +14.00, 46.0)
    components.extend(
        [
            AssemblyComponent(
                name="USBC_Cable_Terminal_Host_J1",
                part_number="COTS-USBC-BRAIDED-13X7P5",
                subsystem="USB-C Cable Clearance Verification",
                source_kind="cots_parametric",
                source_relpath=None,
                material_label="Seated Chunky Braided USB-C Cable (13.0x7.5x22.0 mm Overmold + Ø4.5 Tail, Host J1)",
                density_key="USBC_CABLE_ASM",
                shape=build_usbc_cable_assembly(
                    j1_rec["center_x_mm"], j1_rec["center_z_mm"], j1_rec["mouth_y_mm"], "chunky_braided"
                ),
            ),
            AssemblyComponent(
                name="USBC_Cable_Terminal_Hub1_J2",
                part_number="COTS-USBC-BRAIDED-13X7P5",
                subsystem="USB-C Cable Clearance Verification",
                source_kind="cots_parametric",
                source_relpath=None,
                material_label="Seated Chunky Braided USB-C Cable (13.0x7.5x22.0 mm Overmold + Ø4.5 Tail, Hub Port 1 J2)",
                density_key="USBC_CABLE_ASM",
                shape=build_usbc_cable_assembly(
                    j2_rec["center_x_mm"], j2_rec["center_z_mm"], j2_rec["mouth_y_mm"], "chunky_braided"
                ),
            ),
        ]
    )
    return components


def _bbox_overlaps(a: Any, b: Any, eps: float = 1e-4) -> bool:
    return (
        a.max.X > b.min.X + eps
        and b.max.X > a.min.X + eps
        and a.max.Y > b.min.Y + eps
        and b.max.Y > a.min.Y + eps
        and a.max.Z > b.min.Z + eps
        and b.max.Z > a.min.Z + eps
    )


def run_brep_interference_analysis(
    components: list[AssemblyComponent],
    volume_threshold_mm3: float = 1e-3,
) -> dict[str, Any]:
    """Run exact AABB-pruned OpenCASCADE B-Rep `.intersect()` across all pairs of components."""
    solids_by_name: dict[str, list[tuple[Shape, Any]]] = {
        comp.name: [(sol, sol.bounding_box()) for sol in comp.shape.solids()]
        for comp in components
    }
    comp_bboxes = {comp.name: comp.shape.bounding_box() for comp in components}

    unintended: list[dict[str, Any]] = []
    intentional: list[dict[str, Any]] = []
    gate1_dfm_findings: list[dict[str, Any]] = []
    pairs_checked = 0

    for i in range(len(components)):
        comp_a = components[i]
        for j in range(i + 1, len(components)):
            comp_b = components[j]
            pairs_checked += 1
            if not _bbox_overlaps(comp_bboxes[comp_a.name], comp_bboxes[comp_b.name]):
                continue

            total_vol = 0.0
            hit_solids: list[Shape] = []
            for sol_a, bba in solids_by_name[comp_a.name]:
                for sol_b, bbb in solids_by_name[comp_b.name]:
                    if not _bbox_overlaps(bba, bbb):
                        continue
                    inter = sol_a.intersect(sol_b)
                    inter_solids = inter.solids() if inter else []
                    vol = sum(s.volume for s in inter_solids)
                    if vol > volume_threshold_mm3:
                        total_vol += vol
                        hit_solids.extend(inter_solids)

            if total_vol <= volume_threshold_mm3:
                continue

            ibb = Compound(children=hit_solids).bounding_box()
            entry = {
                "pair": [comp_a.name, comp_b.name],
                "intersection_volume_mm3": round(total_vol, 4),
                "solid_pair_count": len(hit_solids),
                "bbox_min_mm": [round(ibb.min.X, 3), round(ibb.min.Y, 3), round(ibb.min.Z, 3)],
                "bbox_max_mm": [round(ibb.max.X, 3), round(ibb.max.Y, 3), round(ibb.max.Z, 3)],
            }

            pair_key = frozenset({comp_a.name, comp_b.name})
            rule = INTENTIONAL_COMPLIANT_PAIR_RULES.get(pair_key)
            if rule is not None and (
                ibb.min.X >= rule["allowed_x_mm"][0]
                and ibb.max.X <= rule["allowed_x_mm"][1]
                and ibb.min.Y >= rule["allowed_y_mm"][0]
                and ibb.max.Y <= rule["allowed_y_mm"][1]
                and ibb.min.Z >= rule["allowed_z_mm"][0]
                and ibb.max.Z <= rule["allowed_z_mm"][1]
            ):
                entry["classification"] = "intentional_compliant_contact"
                entry["reason"] = rule["reason"]
                intentional.append(entry)
            else:
                entry["classification"] = "unintended_interference"
                unintended.append(entry)

    return {
        "component_count": len(components),
        "total_solid_count": sum(len(v) for v in solids_by_name.values()),
        "pairs_checked": pairs_checked,
        "unintended_interference_count": len(unintended),
        "unintended_interference_pairs": unintended,
        "intentional_compliant_contacts": intentional,
        "gate1_dfm_findings": gate1_dfm_findings,
    }


def _exterior_perimeter_z_bounds(shape: Shape, outer_abs_x_mm: float = 38.0) -> tuple[float, float]:
    """Measure exposed exterior perimeter Z bounds by intersecting with an outer-perimeter band."""
    bb = shape.bounding_box()
    outer_probe = Pos(0.0, 0.5 * (bb.min.Y + bb.max.Y), 0.5 * (bb.min.Z + bb.max.Z)) * Box(
        2.0 * (outer_abs_x_mm + 2.0),
        bb.size.Y + 2.0,
        bb.size.Z + 2.0,
    )
    inner_cut = Pos(0.0, 0.5 * (bb.min.Y + bb.max.Y), 0.5 * (bb.min.Z + bb.max.Z)) * Box(
        2.0 * outer_abs_x_mm,
        bb.size.Y + 4.0,
        bb.size.Z + 4.0,
    )
    probe_band = outer_probe - inner_cut
    exposed = shape.intersect(probe_band)
    exposed_solids = exposed.solids() if exposed else []
    if not exposed_solids:
        raise RuntimeError("Failed to sample exterior perimeter Z bounds")
    ebb = Compound(children=exposed_solids).bounding_box()
    return round(ebb.min.Z, 4), round(ebb.max.Z, 4)


def _probe_pocket_floor_z(base_shape: Shape, x_span: tuple[float, float], y_span: tuple[float, float]) -> float:
    """Measure exact B-Rep top Z of a brass base pocket floor using a vertical probe column."""
    probe = Pos(
        0.5 * (x_span[0] + x_span[1]),
        0.5 * (y_span[0] + y_span[1]),
        5.0,
    ) * Box(x_span[1] - x_span[0], y_span[1] - y_span[0], 10.0)
    sliced = base_shape.intersect(probe)
    sols = sliced.solids() if sliced else []
    if not sols:
        raise RuntimeError(f"Failed to probe brass pocket floor at X={x_span}, Y={y_span}")
    return round(Compound(children=sols).bounding_box().max.Z, 4)


def verify_shared_world_datums(components: list[AssemblyComponent]) -> dict[str, float]:
    """Verify locked ADR-0011 and ADR-0012 shared world datums directly from B-Rep geometry."""
    by_name = {c.name: c.shape for c in components}

    chassis_bb = Compound(
        children=[
            by_name["OwO_Terminal_V3_Aluminum_Top_Shell"],
            by_name["OwO_Terminal_V3_Weighted_Base_Brass"],
            by_name["OwO_Terminal_V3_Silicone_Desk_Foot"],
            by_name["OwO_Pad_Aluminum_Top_Shell"],
            by_name["OwO_Pad_Weighted_Base_Brass"],
            by_name["OwO_Pad_Silicone_Desk_Foot"],
        ]
    ).bounding_box()

    term_foot_bb = by_name["OwO_Terminal_V3_Silicone_Desk_Foot"].bounding_box()
    pad_foot_bb = by_name["OwO_Pad_Silicone_Desk_Foot"].bounding_box()
    term_shell_bb = by_name["OwO_Terminal_V3_Aluminum_Top_Shell"].bounding_box()
    pad_shell_bb = by_name["OwO_Pad_Aluminum_Top_Shell"].bounding_box()

    # Directly measure exterior perimeter Z bounds of BOTH brass skirts and BOTH diffuser rims.
    term_brass_z_min, term_brass_z_max = _exterior_perimeter_z_bounds(
        by_name["OwO_Terminal_V3_Weighted_Base_Brass"], outer_abs_x_mm=38.6
    )
    pad_brass_z_min, pad_brass_z_max = _exterior_perimeter_z_bounds(
        by_name["OwO_Pad_Weighted_Base_Brass"], outer_abs_x_mm=38.6
    )
    term_dif_z_min, term_dif_z_max = _exterior_perimeter_z_bounds(
        by_name["OwO_Terminal_V3_Diffuser_Rim_Polycarbonate"], outer_abs_x_mm=38.0
    )
    pad_dif_z_min, pad_dif_z_max = _exterior_perimeter_z_bounds(
        by_name["OwO_Pad_Diffuser_Rim_Polycarbonate"], outer_abs_x_mm=38.0
    )

    coplanar_diffuser_step = max(abs(term_dif_z_min - pad_dif_z_min), abs(term_dif_z_max - pad_dif_z_max))
    coplanar_brass_step = max(abs(term_brass_z_min - pad_brass_z_min), abs(term_brass_z_max - pad_brass_z_max))

    # Measure bare FR-4 substrate and component seating Z directly from KiCad 10 PCB STEP solids.
    term_pcb_solids = by_name["OwO_Terminal_V3_Main_PCB_FR4_ENIG"].solids()
    pad_pcb_solids = by_name["OwO_Pad_Main_PCB_FR4_ENIG"].solids()
    term_pcb_slab = max(term_pcb_solids, key=lambda s: s.volume)
    pad_pcb_slab = max(pad_pcb_solids, key=lambda s: s.volume)
    term_pcb_bb = term_pcb_slab.bounding_box()
    pad_pcb_bb = pad_pcb_slab.bounding_box()

    # Measure Mill-Max 829 (PTH Y=+9.73 mm) & Mill-Max 399 (PTH Y=-5.70 mm) solids directly from B-Rep.
    term_pogo_solids = [
        s
        for s in term_pcb_solids
        if (bb := s.bounding_box()).min.X >= -6.6 and bb.max.X <= 6.6 and bb.max.Y <= 10.5
    ]
    pad_pogo_solids = [
        s
        for s in pad_pcb_solids
        if (bb := s.bounding_box()).min.X >= -6.6 and bb.max.X <= 6.6 and bb.min.Y >= -6.5
    ]
    term_pogo_bb = Compound(children=term_pogo_solids).bounding_box()
    pad_pogo_bb = Compound(children=pad_pogo_solids).bounding_box()

    # Plunger contact pins extend forward past insulator (Y < 0.0); their Z midpoint is the true CL.
    term_plunger_solids = [s for s in term_pogo_solids if s.bounding_box().min.Y < -0.5]
    plunger_bb = Compound(children=term_plunger_solids).bounding_box()
    pogo_cl_z_measured = round(0.5 * (plunger_bb.min.Z + plunger_bb.max.Z), 3)
    pogo_insulator_top_measured = round(term_pogo_bb.max.Z, 3)

    # Probe exact B-Rep brass pogo tail pocket floor Z on both Terminal and Pad bases.
    term_pogo_tail_z = round(term_pogo_bb.min.Z, 3)
    term_brass_pogo_floor_z = _probe_pocket_floor_z(
        by_name["OwO_Terminal_V3_Weighted_Base_Brass"], (-5.0, 5.0), (7.5, 11.5)
    )
    pad_pogo_tail_z = round(pad_pogo_bb.min.Z, 3)
    pad_brass_pogo_floor_z = _probe_pocket_floor_z(
        by_name["OwO_Pad_Weighted_Base_Brass"], (-5.0, 5.0), (-9.0, -4.5)
    )

    pogo_free_tip_y = round(term_pogo_bb.min.Y, 3)
    # Pad Mill-Max 399 insulator mating datum is Y = -0.112 mm; 3D STEP adds 0.400 mm proud target discs to +0.288 mm.
    pad_399_step_tip_y = round(pad_pogo_bb.max.Y, 3)
    pad_target_face_y = round(pad_399_step_tip_y - 0.400, 3)
    pogo_compression_nominal = round(pad_target_face_y - pogo_free_tip_y, 3)
    pogo_step_overlap_y = round(pad_399_step_tip_y - pogo_free_tip_y, 3)

    keycaps_bb = by_name["OwO_Pad_XDA_PBT_Keycaps"].bounding_box()
    plate_bb = by_name["OwO_Pad_FR4_Switch_Plate"].bounding_box()

    return {
        "docked_envelope_x_mm": round(chassis_bb.size.X, 3),
        "docked_envelope_y_mm": round(chassis_bb.size.Y, 3),
        "docked_envelope_z_mm": round(chassis_bb.size.Z, 3),
        "desk_plane_z_mm": round(min(term_foot_bb.min.Z, pad_foot_bb.min.Z), 3),
        "silicone_desk_gap_mm": round(min(term_brass_z_min, pad_brass_z_min), 3),
        "brass_skirt_z_min_mm": round(term_brass_z_min, 3),
        "brass_skirt_z_max_mm": round(term_brass_z_max, 3),
        "pad_brass_skirt_z_min_mm": round(pad_brass_z_min, 3),
        "pad_brass_skirt_z_max_mm": round(pad_brass_z_max, 3),
        "diffuser_rim_z_min_mm": round(term_dif_z_min, 3),
        "diffuser_rim_z_max_mm": round(term_dif_z_max, 3),
        "pad_diffuser_rim_z_min_mm": round(pad_dif_z_min, 3),
        "pad_diffuser_rim_z_max_mm": round(pad_dif_z_max, 3),
        "coplanar_diffuser_step_mm": round(coplanar_diffuser_step, 4),
        "coplanar_brass_step_mm": round(coplanar_brass_step, 4),
        "shell_bottom_datum_a_z_mm": round(term_shell_bb.min.Z, 3),
        "pad_shell_bottom_datum_a_z_mm": round(pad_shell_bb.min.Z, 3),
        "pcb_z_bottom_mm": round(term_pcb_bb.min.Z, 3),
        "pad_pcb_z_bottom_mm": round(pad_pcb_bb.min.Z, 3),
        "pcb_core_z_top_mm": round(term_pcb_bb.max.Z, 3),
        "pcb_component_seat_z_mm": round(term_pogo_bb.max.Z - 2.54, 3),
        "pogo_contact_centerline_z_mm": pogo_cl_z_measured,
        "pogo_insulator_top_z_mm": pogo_insulator_top_measured,
        "pogo_free_tip_world_y_mm": pogo_free_tip_y,
        "pad_399_target_world_y_mm": pad_target_face_y,
        "pad_399_step_tip_world_y_mm": pad_399_step_tip_y,
        "pogo_mid_stroke_compression_mm": pogo_compression_nominal,
        "pogo_step_overlap_y_mm": pogo_step_overlap_y,
        "terminal_pogo_tail_z_mm": term_pogo_tail_z,
        "terminal_brass_pogo_floor_z_mm": term_brass_pogo_floor_z,
        "terminal_pogo_tail_clearance_mm": round(term_pogo_tail_z - term_brass_pogo_floor_z, 3),
        "pad_pogo_tail_z_mm": pad_pogo_tail_z,
        "pad_brass_pogo_floor_z_mm": pad_brass_pogo_floor_z,
        "pad_pogo_tail_clearance_mm": round(pad_pogo_tail_z - pad_brass_pogo_floor_z, 3),
        "pad_switch_plate_z_min_mm": round(plate_bb.min.Z, 3),
        "pad_switch_plate_z_max_mm": round(plate_bb.max.Z, 3),
        "pad_keycap_top_z_mm": round(keycaps_bb.max.Z, 3),
    }


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _solid_intersect_vol_mm3(shape_a: Shape, shape_b: Shape) -> float:
    """Return exact OpenCASCADE B-Rep boolean intersection volume in mm^3."""
    if not _bbox_overlaps(shape_a.bounding_box(), shape_b.bounding_box()):
        return 0.0
    inter = shape_a.intersect(shape_b)
    sols = inter.solids() if inter else []
    return float(sum(s.volume for s in sols))


def verify_usbc_cable_clearances(components: list[AssemblyComponent]) -> dict[str, Any]:
    """Verify exact B-Rep clearances for USB-IF R2.3 max & chunky braided cables on all 3 USB-C ports."""
    by_name = {c.name: c.shape for c in components}
    pad_spec = pad_mcad.LOCKED_PAD_MCAD_SPEC

    term_pcb = by_name["OwO_Terminal_V3_Main_PCB_FR4_ENIG"]
    pad_pcb = by_name["OwO_Pad_Main_PCB_FR4_ENIG"]

    port_defs = [
        (
            "terminal_host_j1",
            "Terminal Host USB-C (J1)",
            _measure_receptacle_from_pcb(term_pcb, -14.00, 46.0),
            (
                ("OWO-V3-SHL-001", by_name["OwO_Terminal_V3_Aluminum_Top_Shell"]),
                ("OWO-V3-BAS-001", by_name["OwO_Terminal_V3_Weighted_Base_Brass"]),
                ("OWO-V3-DIF-001", by_name["OwO_Terminal_V3_Diffuser_Rim_Polycarbonate"]),
                ("CES-693118-34L200", by_name["OwO_Terminal_V3_Speaker_CES693118"]),
            ),
            term_spec.REAR_USBC_PORTAL_WIDTH_MM,
            term_spec.REAR_USBC_X_OFFSETS_MM[0],
            term_spec.REAR_USBC_PORTAL_TOP_Z_MM,
            term_spec.BRASS_USBC_CRADLE_FLOOR_Z_MM,
            term_spec.DIFFUSER_TOP_Z_MM,
            term_spec.BRASS_USBC_CRADLE_Y_MIN_MM,
            "terminal",
        ),
        (
            "terminal_hub1_j2",
            "Terminal Hub Port 1 USB-C (J2)",
            _measure_receptacle_from_pcb(term_pcb, +14.00, 46.0),
            (
                ("OWO-V3-SHL-001", by_name["OwO_Terminal_V3_Aluminum_Top_Shell"]),
                ("OWO-V3-BAS-001", by_name["OwO_Terminal_V3_Weighted_Base_Brass"]),
                ("OWO-V3-DIF-001", by_name["OwO_Terminal_V3_Diffuser_Rim_Polycarbonate"]),
                ("CES-693118-34L200", by_name["OwO_Terminal_V3_Speaker_CES693118"]),
            ),
            term_spec.REAR_USBC_PORTAL_WIDTH_MM,
            term_spec.REAR_USBC_X_OFFSETS_MM[1],
            term_spec.REAR_USBC_PORTAL_TOP_Z_MM,
            term_spec.BRASS_USBC_CRADLE_FLOOR_Z_MM,
            term_spec.DIFFUSER_TOP_Z_MM,
            term_spec.BRASS_USBC_CRADLE_Y_MIN_MM,
            "terminal",
        ),
        (
            "pad_standalone_j1",
            "OwO Pad Standalone Rear USB-C (J1)",
            _measure_receptacle_from_pcb(pad_pcb, -27.50, -10.0),
            (
                ("OWO-PAD-SHL-001", by_name["OwO_Pad_Aluminum_Top_Shell"]),
                ("OWO-PAD-BAS-001", by_name["OwO_Pad_Weighted_Base_Brass"]),
                ("OWO-PAD-DIF-001", by_name["OwO_Pad_Diffuser_Rim_Polycarbonate"]),
                ("OWO-MAG-001", by_name["OwO_Pad_Steel_Magnet_Keeper"]),
            ),
            pad_spec.rear_usbc_overmold_width_mm,
            pad_spec.rear_usbc_center_x_mm,
            pad_spec.rear_usbc_overmold_top_z_mm,
            pad_spec.z_brass_top_mm,
            pad_spec.z_diffuser_top_mm,
            -pad_spec.rear_usbc_overmold_depth_y_mm,
            "pad",
        ),
    ]

    ports_report: dict[str, Any] = {}
    all_passed = True
    for (
        port_key,
        port_label,
        rec,
        check_targets,
        portal_w_mm,
        portal_center_x_mm,
        portal_top_z_mm,
        brass_floor_z_mm,
        diffuser_top_z_mm,
        overmold_stop_y_mm,
        half_kind,
    ) in port_defs:
        seated_overmold_front_y = round(rec["mouth_y_mm"] + GCT_USB4105_EXPOSED_TONGUE_MIN_MM, 3)
        axial_margin_mm = round(seated_overmold_front_y - overmold_stop_y_mm, 3)
        profiles_out: dict[str, Any] = {}
        for profile_name, cfg in USBC_OVERMOLD_PROFILES.items():
            # Verify both rounded-rect and stadium overmold shapes at actual KiCad STEP centerline Z.
            clash_by_part: dict[str, float] = {}
            max_clash_mm3 = 0.0
            for use_stadium in (False, True):
                cable = build_usbc_cable_assembly(
                    rec["center_x_mm"],
                    rec["center_z_mm"],
                    rec["mouth_y_mm"],
                    profile_name=profile_name,
                    use_stadium_overmold=use_stadium,
                )
                for target_name, target_shape in check_targets:
                    vol = _solid_intersect_vol_mm3(cable, target_shape)
                    prev = clash_by_part.get(target_name, 0.0)
                    clash_by_part[target_name] = round(max(prev, vol), 4)
                    max_clash_mm3 = max(max_clash_mm3, vol)

            portal_x_min = portal_center_x_mm - 0.5 * portal_w_mm
            portal_x_max = portal_center_x_mm + 0.5 * portal_w_mm
            left_clearance_mm = round((rec["center_x_mm"] - 0.5 * cfg["width_mm"]) - portal_x_min, 3)
            right_clearance_mm = round(portal_x_max - (rec["center_x_mm"] + 0.5 * cfg["width_mm"]), 3)
            top_clearance_mm = round(portal_top_z_mm - (rec["center_z_mm"] + 0.5 * cfg["height_mm"]), 3)
            bottom_to_diffuser_mm = round((rec["center_z_mm"] - 0.5 * cfg["height_mm"]) - diffuser_top_z_mm, 3)
            bottom_to_brass_mm = round((rec["center_z_mm"] - 0.5 * cfg["height_mm"]) - brass_floor_z_mm, 3)
            profile_passed = (
                max_clash_mm3 <= 1e-4
                and axial_margin_mm > 0.0
                and left_clearance_mm > 0.0
                and right_clearance_mm > 0.0
                and top_clearance_mm > 0.0
                and bottom_to_diffuser_mm > 0.0
                and bottom_to_brass_mm > 0.0
            )
            if not profile_passed:
                all_passed = False
            profiles_out[profile_name] = {
                "overmold_mm": [cfg["width_mm"], cfg["height_mm"], cfg["length_mm"]],
                "max_brep_clash_mm3": round(max_clash_mm3, 4),
                "clash_by_part_mm3": clash_by_part,
                "radial_clearance_left_mm": left_clearance_mm,
                "radial_clearance_right_mm": right_clearance_mm,
                "radial_clearance_top_mm": top_clearance_mm,
                "radial_clearance_bottom_to_diffuser_mm": bottom_to_diffuser_mm,
                "radial_clearance_bottom_to_brass_mm": bottom_to_brass_mm,
                "axial_engagement_margin_mm": axial_margin_mm,
                "passed": profile_passed,
            }

        ports_report[port_key] = {
            "label": port_label,
            "kicad_receptacle_mm": rec,
            "seated_overmold_front_y_mm": seated_overmold_front_y,
            "casing_overmold_stop_y_mm": round(overmold_stop_y_mm, 3),
            "axial_engagement_margin_mm": axial_margin_mm,
            "profiles": profiles_out,
        }
        if half_kind == "pad":
            pad_dfm = pad_mcad.audit_cnc_dfm(pad_spec)
            ports_report[port_key]["pad_inner_web_to_left_magnet_mm"] = pad_dfm["metrics"][
                "usbc_to_magnet_inner_web_mm"
            ]
            ports_report[port_key]["pad_outer_web_to_left_magnet_mm"] = pad_dfm["metrics"][
                "usbc_to_magnet_outer_web_mm"
            ]
            ports_report[port_key]["pad_solid_inner_wall_mm"] = pad_dfm["metrics"]["usbc_inner_wall_thickness_mm"]

    j1_x = ports_report["terminal_host_j1"]["kicad_receptacle_mm"]["center_x_mm"]
    j2_x = ports_report["terminal_hub1_j2"]["kicad_receptacle_mm"]["center_x_mm"]
    center_pitch_mm = round(abs(j2_x - j1_x), 3)
    side_by_side_usb_if_mm = round(center_pitch_mm - USBC_OVERMOLD_PROFILES["usb_if_r23_max"]["width_mm"], 3)
    side_by_side_chunky_mm = round(center_pitch_mm - USBC_OVERMOLD_PROFILES["chunky_braided"]["width_mm"], 3)

    return {
        "all_passed": all_passed,
        "plug_metal_tongue_mm": [
            USBC_PLUG_TONGUE_WIDTH_MM,
            USBC_PLUG_TONGUE_HEIGHT_MM,
            USBC_PLUG_TONGUE_LENGTH_MM,
        ],
        "gct_usb4105_exposed_tongue_min_mm": GCT_USB4105_EXPOSED_TONGUE_MIN_MM,
        "gate1_diffuser_margin_note": (
            "At KiCad STEP GCT USB4105 centerline Z=10.486 mm, chunky 7.50 mm-tall braided boots clear "
            "the Z=6.700 mm Diffuser Rim by +0.036 mm (+0.180 mm at datasheet nominal Z=10.630 mm; "
            "+0.536 mm for USB-IF R2.3 max 6.50 mm boots) — confirm physical boot clearance in Gate 1 #22."
        ),
        "terminal_j1_j2_center_pitch_mm": center_pitch_mm,
        "terminal_j1_j2_side_by_side_gap_usb_if_mm": side_by_side_usb_if_mm,
        "terminal_j1_j2_side_by_side_gap_chunky_mm": side_by_side_chunky_mm,
        "ports": ports_report,
    }


def verify_pogo_kinematics(datums: dict[str, float]) -> dict[str, Any]:
    """Verify 5-pin Mill-Max 829 <-> 399 3-state stroke, RSS/WC stackups, shell apertures & NPTH holes."""
    term_stack = term_spec.compute_tolerance_stackups()
    pad_stack = pad_mcad.compute_tolerance_stackups(pad_mcad.LOCKED_PAD_MCAD_SPEC)

    pogo_axial = term_stack["pogo_axial_compression"]
    pogo_radial = term_stack["pogo_radial_alignment"]
    max_stroke_mm = pad_mcad.POGO_MAX_STROKE_MM
    insulator_w_mm = term_spec.POGO_CONNECTOR_WIDTH_MM
    insulator_z_min_mm = term_spec.PCB_Z_TOP_MM
    insulator_z_max_mm = term_spec.POGO_INSULATOR_TOP_Z_MM

    aperture_x_per_side_mm = round(0.5 * (term_spec.POGO_CUTOUT_WIDTH_MM - insulator_w_mm), 3)
    aperture_z_bottom_mm = round(insulator_z_min_mm - term_spec.POGO_CUTOUT_Z_MIN_MM, 3)
    aperture_z_top_mm = round(term_spec.POGO_CUTOUT_Z_MAX_MM - insulator_z_max_mm, 3)

    wc_min_mm = min(pogo_axial["wc_min_mm"], pad_stack["pogo_axial_wc_min_mm"])
    wc_max_mm = max(pogo_axial["wc_max_mm"], pad_stack["pogo_axial_wc_max_mm"])
    allowable_radial = pad_stack["pogo_radial_allowable_mm"]
    all_passed = (
        0.25 <= wc_min_mm
        and wc_max_mm <= 1.30
        and wc_max_mm < max_stroke_mm
        and pad_stack["pogo_radial_rss_mm"] <= allowable_radial
        and pad_stack["pogo_radial_z_rss_mm"] <= allowable_radial
        and pad_stack["pogo_radial_x_wc_mm"] <= allowable_radial
        and aperture_x_per_side_mm >= 0.50
        and aperture_z_bottom_mm >= 0.15
        and aperture_z_top_mm >= 0.20
        and datums["terminal_pogo_tail_clearance_mm"] >= 1.40
        and datums["pad_pogo_tail_clearance_mm"] >= 1.95
    )

    return {
        "all_passed": all_passed,
        "connector_pair": "Mill-Max 829-22-005-20-001101 <-> Mill-Max 399-10-105-10-008000",
        "pin_count": term_spec.POGO_PIN_COUNT,
        "contact_centerline_z_mm": datums["pogo_contact_centerline_z_mm"],
        "insulator_top_z_mm": datums["pogo_insulator_top_z_mm"],
        "full_stroke_limit_mm": max_stroke_mm,
        "recommended_mid_stroke_mm": pad_mcad.MILL_MAX_829_MID_STROKE_MM,
        "pcb_thickness_control_note": (
            "Controlled 1.60 +/- 0.10 mm FR-4 thickness callout + OWO-JIG-POGO-EVT alignment jig "
            "required to hold J2/J3 pitch tilt < 0.5 deg and solder float <= +/-0.040 mm (#175)."
        ),
        "states_mm": {
            "unmated_compression_mm": 0.000,
            "nominal_docked_compression_mm": datums["pogo_mid_stroke_compression_mm"],
            "rss_min_compression_mm": round(
                min(pogo_axial["rss_min_mm"], pad_stack["pogo_axial_nominal_compression_mm"] - pad_stack["pogo_axial_rss_mm"]),
                3,
            ),
            "rss_max_compression_mm": round(
                max(pogo_axial["rss_max_mm"], pad_stack["pogo_axial_nominal_compression_mm"] + pad_stack["pogo_axial_rss_mm"]),
                3,
            ),
            "wc_min_compression_mm": round(wc_min_mm, 3),
            "wc_max_compression_mm": round(wc_max_mm, 3),
            "unfixtured_wc_min_compression_mm": round(pogo_axial["unfixtured_wc_min_mm"], 3),
            "unfixtured_wc_max_compression_mm": round(pogo_axial["unfixtured_wc_max_mm"], 3),
            "anti_bottoming_margin_wc_mm": round(max_stroke_mm - wc_max_mm, 3),
            "axial_contributors_mm": pogo_axial["contributors_mm"],
        },
        "radial_alignment_mm": {
            "allowable_mm": allowable_radial,
            "rss_mm": pad_stack["pogo_radial_rss_mm"],
            "wc_mm": pad_stack["pogo_radial_wc_mm"],
            "x_rss_mm": pad_stack["pogo_radial_x_rss_mm"],
            "x_wc_mm": pad_stack["pogo_radial_x_wc_mm"],
            "z_rss_mm": pad_stack["pogo_radial_z_rss_mm"],
            "z_wc_mm": pad_stack["pogo_radial_z_wc_mm"],
            "z_unmitigated_rss_mm": pad_stack["pogo_radial_z_unmitigated_rss_mm"],
            "z_unmitigated_wc_mm": pad_stack["pogo_radial_z_unmitigated_wc_mm"],
            "z_top_referenced_rss_mm": pad_stack["pogo_radial_z_top_referenced_rss_mm"],
            "z_top_referenced_wc_mm": pad_stack["pogo_radial_z_top_referenced_wc_mm"],
            "x_contributors_mm": pogo_radial["x_contributors_mm"],
            "z_contributors_mm": pogo_radial["z_contributors_mm"],
        },
        "shell_aperture_clearance_mm": {
            "insulator_size_mm": [insulator_w_mm, round(insulator_z_max_mm - insulator_z_min_mm, 2)],
            "cutout_size_mm": [
                term_spec.POGO_CUTOUT_WIDTH_MM,
                round(term_spec.POGO_CUTOUT_Z_MAX_MM - term_spec.POGO_CUTOUT_Z_MIN_MM, 2),
            ],
            "x_per_side_mm": aperture_x_per_side_mm,
            "z_bottom_mm": aperture_z_bottom_mm,
            "z_top_mm": aperture_z_top_mm,
        },
        "tail_clearances_over_brass_mm": {
            "terminal_829_clearance_mm": datums["terminal_pogo_tail_clearance_mm"],
            "pad_399_clearance_mm": datums["pad_pogo_tail_clearance_mm"],
        },
        "npth_alignment_holes": {
            "count": 2,
            "min_diameter_mm": 1.45,
            "x_offsets_mm": [-5.08, 5.08],
            "forward_of_pth_row_mm": 3.76,
            "spec_reference": "ADR-0012 / Mill-Max 829-22-005-20-001101",
        },
    }


def verify_magnet_force_and_clearance(components: list[AssemblyComponent]) -> dict[str, Any]:
    """Verify 0.0000 mm^3 B-Rep clash for all 4 N52 magnets + sweeps and magnetostatic force balance."""
    by_name = {c.name: c.shape for c in components}
    pad_spec = pad_mcad.LOCKED_PAD_MCAD_SPEC

    term_shell = by_name["OwO_Terminal_V3_Aluminum_Top_Shell"]
    term_keeper = by_name["OwO_Terminal_V3_Steel_Magnet_Keeper"]
    term_dif = by_name["OwO_Terminal_V3_Diffuser_Rim_Polycarbonate"]
    pad_shell = by_name["OwO_Pad_Aluminum_Top_Shell"]
    pad_keeper = by_name["OwO_Pad_Steel_Magnet_Keeper"]
    pad_dif = by_name["OwO_Pad_Diffuser_Rim_Polycarbonate"]

    def _sweep_solid(cx: float, y_center: float, is_pad: bool) -> Shape:
        if not is_pad:
            mag = _build_n52_magnet(cx, y_center, term_spec.MAGNET_Z_CENTER_MM)
            stem = Pos(cx, y_center, term_spec.DIFFUSER_TOP_Z_MM) * Box(
                term_spec.MAGNET_DIAMETER_MM,
                term_spec.MAGNET_THICKNESS_MM,
                term_spec.MAGNET_Z_CENTER_MM - term_spec.DIFFUSER_TOP_Z_MM,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
            return (stem + mag).clean()
        # Pad 2-stage L-path magnet insertion (#186): lift behind intact lower rear wall, then slide +Y into tongue pocket.
        y_front = y_center + 0.5 * pad_spec.magnet_thickness_mm
        lift_y_front = min(y_front, -pad_spec.magnet_lower_wall_thickness_mm - 0.05)
        stem = Pos(cx, lift_y_front - 0.5 * pad_spec.magnet_thickness_mm, pad_spec.z_diffuser_top_mm) * Box(
            pad_spec.magnet_diameter_mm,
            pad_spec.magnet_thickness_mm,
            pad_spec.magnet_center_z_mm - pad_spec.z_diffuser_top_mm,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
        slide_plane = Plane(
            origin=(cx, lift_y_front - pad_spec.magnet_thickness_mm, pad_spec.magnet_center_z_mm),
            x_dir=(1.0, 0.0, 0.0),
            z_dir=(0.0, 1.0, 0.0),
        )
        slide_span = slide_plane * Cylinder(
            radius=0.5 * pad_spec.magnet_diameter_mm,
            height=(y_front - lift_y_front) + pad_spec.magnet_thickness_mm,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
        return (stem + slide_span).clean()

    magnet_checks: dict[str, dict[str, float]] = {}
    max_clash_mm3 = 0.0

    term_y_flush = term_spec.MAGNET_CHANNEL_Y_MIN_MM + 0.5 * term_spec.MAGNET_THICKNESS_MM
    term_y_nom = term_spec.MAGNET_CHANNEL_Y_MIN_MM + 0.06 + 0.5 * term_spec.MAGNET_THICKNESS_MM
    pad_y_flush = pad_spec.magnet_front_y_mm - 0.5 * pad_spec.magnet_thickness_mm
    pad_y_nom = pad_spec.magnet_front_y_mm - 0.06 - 0.5 * pad_spec.magnet_thickness_mm

    for label, cx, y_fl, y_nm, shell, keeper, dif, is_pad in (
        ("terminal_left", -term_spec.MAGNET_X_OFFSET_MM, term_y_flush, term_y_nom, term_shell, term_keeper, term_dif, False),
        ("terminal_right", +term_spec.MAGNET_X_OFFSET_MM, term_y_flush, term_y_nom, term_shell, term_keeper, term_dif, False),
        ("pad_left", -pad_spec.magnet_center_x_mm, pad_y_flush, pad_y_nom, pad_shell, pad_keeper, pad_dif, True),
        ("pad_right", +pad_spec.magnet_center_x_mm, pad_y_flush, pad_y_nom, pad_shell, pad_keeper, pad_dif, True),
    ):
        mag_fl = _build_n52_magnet(cx, y_fl, term_spec.MAGNET_Z_CENTER_MM)
        mag_nm = _build_n52_magnet(cx, y_nm, term_spec.MAGNET_Z_CENTER_MM)
        sw_fl = _sweep_solid(cx, y_fl, is_pad=is_pad)
        entry = {
            "flush_vs_shell_mm3": round(_solid_intersect_vol_mm3(mag_fl, shell), 4),
            "dp420_vs_shell_mm3": round(_solid_intersect_vol_mm3(mag_nm, shell), 4),
            "vertical_sweep_vs_shell_mm3": round(_solid_intersect_vol_mm3(sw_fl, shell), 4),
            "flush_vs_keeper_mm3": round(_solid_intersect_vol_mm3(mag_fl, keeper), 4),
            "flush_vs_diffuser_mm3": round(_solid_intersect_vol_mm3(mag_fl, dif), 4),
        }
        max_clash_mm3 = max(max_clash_mm3, max(entry.values()))
        magnet_checks[label] = entry

    # Calibrated 2-pair Ø8.0 x 3.0 mm N52 + 1.00 mm AISI 1018 steel keeper axial magnetostatic pull model.
    pogo_pushback_n = round(term_spec.POGO_PIN_COUNT * pad_mcad.POGO_SPRING_FORCE_PER_PIN_N, 3)

    def _pull_at_gap(gap_mm: float) -> dict[str, float]:
        gross_n = pad_mcad.MAGNET_GROSS_PULL_AT_1P20MM_N * math.exp(
            -pad_mcad.MAGNET_PULL_DECAY_PER_MM * (gap_mm - pad_mcad.MAGNET_PULL_REF_GAP_MM)
        )
        net_n = gross_n - pogo_pushback_n
        return {
            "gap_mm": round(gap_mm, 3),
            "gross_pull_n": round(gross_n, 2),
            "net_pull_after_pogo_n": round(net_n, 2),
            "net_pull_kgf": round(net_n / pad_mcad.STANDARD_GRAVITY_M_S2, 3),
            "safety_factor_vs_pogo": round(gross_n / pogo_pushback_n, 2),
        }

    pull_1p10 = _pull_at_gap(1.10)  # 2x0.50 mm Al skins + 0.10 mm worst-case air gap
    pull_1p20 = _pull_at_gap(1.20)  # Nominal incl. 0.05 mm tongue relief + 0.15 mm DP420 bondlines
    pull_1p45 = _pull_at_gap(1.45)  # Worst-case tolerance stackup (1.20 + 0.25 mm)

    pad_mass_g = sum(
        (sum(s.volume for s in c.shape.solids()) / 1000.0) * DENSITY_G_CM3[c.density_key]
        for c in components
        if c.name.startswith("OwO_Pad_")
    )
    all_passed = max_clash_mm3 <= 1e-4 and pull_1p45["safety_factor_vs_pogo"] >= 3.50
    return {
        "all_passed": all_passed,
        "magnet_spec": "4x Ø8.0 x 3.0 mm N52 (Ni-Cu-Ni) + 2x 1.00 mm Ni-plated AISI 1018 Steel Keepers",
        "max_brep_clash_mm3": round(max_clash_mm3, 4),
        "pogo_5pin_pushback_n": pogo_pushback_n,
        "force_balance": {
            "skin_plus_0p10_gap_1p10mm": pull_1p10,
            "nominal_dp420_gap_1p20mm": pull_1p20,
            "worst_case_gap_1p45mm": pull_1p45,
        },
        "pull_off_feel": (
            f"Crisp {pull_1p20['net_pull_kgf']:.2f} kgf ({pull_1p20['net_pull_after_pogo_n']:.2f} N) nominal net snap-detent "
            f"(SF {pull_1p20['safety_factor_vs_pogo']:.2f}x vs {pogo_pushback_n:.2f} N pogo pushback; "
            f"{pull_1p45['net_pull_kgf']:.2f} kgf / SF {pull_1p45['safety_factor_vs_pogo']:.2f}x worst-case). "
            f"Lifts {pad_mass_g:.0f} g Pad cleanly when carrying Terminal, while detaching effortlessly one-handed on the desk."
        ),
        "per_magnet_brep_checks": magnet_checks,
    }


def _render_verification_report(signoff: dict[str, Any]) -> str:
    datums = signoff["shared_world_datums_mm"]
    comp_rows = "\n".join(
        f"| `{c['name']}` | `{c['part_number']}` | `{c['source_kind']}` | "
        f"`{c['solid_count']}` | `{c['size_mm'][0]:.2f} × {c['size_mm'][1]:.2f} × {c['size_mm'][2]:.2f}` | "
        f"`{c['mass_g']:.2f} g` |"
        for c in signoff["components"]
    )
    contact_rows = "\n".join(
        f"| `{c['pair'][0]}` × `{c['pair'][1]}` | `{c['intersection_volume_mm3']:.4f} mm³` | "
        f"`{c['solid_pair_count']}` | {c['reason']} |"
        for c in signoff["intentional_compliant_contacts"]
    )
    dfm_finding_rows = "\n".join(
        f"| `{c['pair'][0]}` × `{c['pair'][1]}` | `{c['intersection_volume_mm3']:.4f} mm³` | "
        f"`{c['bbox_min_mm']}`..`{c['bbox_max_mm']}` | {c['reason']} |"
        for c in signoff.get("gate1_dfm_findings", [])
    )
    if not dfm_finding_rows:
        dfm_finding_rows = "| *(None — all 4 `#31` blind magnet fillet pinches resolved with `0.0000 mm³` B-Rep clash in `#108`!)* | `0.0000 mm³` | `—` | **PASS** |"

    usbc = signoff["usbc_cable_clearance"]
    usbc_rows_list: list[str] = []
    for port_data in usbc["ports"].values():
        rec = port_data["kicad_receptacle_mm"]
        for prof_name, pdata in port_data["profiles"].items():
            usbc_rows_list.append(
                f"| {port_data['label']} | `{prof_name}` (`{pdata['overmold_mm'][0]:.2f}×{pdata['overmold_mm'][1]:.2f}`) | "
                f"`({rec['center_x_mm']:+.2f}, {rec['mouth_y_mm']:.2f}, {rec['center_z_mm']:.3f})` | "
                f"`+{pdata['radial_clearance_left_mm']:.2f}` / `+{pdata['radial_clearance_top_mm']:.2f}` / `+{pdata['radial_clearance_bottom_to_diffuser_mm']:.2f}` mm | "
                f"`+{pdata['axial_engagement_margin_mm']:.2f} mm` | `{pdata['max_brep_clash_mm3']:.4f} mm³` | "
                f"{'**PASS**' if pdata['passed'] else '**FAIL**'} |"
            )
    usbc_rows = "\n".join(usbc_rows_list)

    pogo = signoff["pogo_kinematics"]
    mag = signoff["magnet_force_and_clearance"]
    mag_fb = mag["force_balance"]
    return f"""# Unified Docked System Assembly Verification Report (`#31` / `#108`, `ADR-0014`)

> **⚠️ {GATE1_HOLD_BANNER}**

- **Toolchain:** `100% FOSS` (`build123d {signoff['build123d_version']}` / OpenCASCADE `OCP` + `KiCad 10.0.8` + `Blender 5.2.1 LTS` — **zero** Autodesk Fusion 360 / EAGLE files or cloud URNs)
- **Assembled Monolith Envelope:** **`{datums['docked_envelope_x_mm']:.2f} × {datums['docked_envelope_y_mm']:.2f} × {datums['docked_envelope_z_mm']:.2f} mm`** (`X ∈ [-39.00, +39.00]`, `Y ∈ [-40.00, +67.00]`, `Z ∈ [0.00, 50.00]`)
- **Total B-Rep Components / Solids:** `{signoff['component_count']}` components / `{signoff['total_solid_count']}` solids (`{signoff['pairs_checked']}` component pairs verified)
- **Total Hardware Mass (excl. test cables):** **`{signoff['total_assembly_mass_g']:.2f} g`**
- **Unintended B-Rep Interferences:** **`{signoff['unintended_interference_count']}`** (`PASS`) | **Gate 1 Magnet DFM Findings:** **`{len(signoff.get('gate1_dfm_findings', []))}`** (`0.0000 mm³` clash!)

## 1. Shared World Datum Verification (`ADR-0011` + `ADR-0012`)

| Datum / Feature | Specification | Measured (B-Rep) | Status |
|---|---|---:|---|
| Docked Outer Monolith (`W × D × H`) | `78.00 × 107.00 × 50.00 mm` | `{datums['docked_envelope_x_mm']:.2f} × {datums['docked_envelope_y_mm']:.2f} × {datums['docked_envelope_z_mm']:.2f} mm` | **PASS** |
| Desk Plane (`Z_desk`) | `0.00 mm` | `{datums['desk_plane_z_mm']:.2f} mm` | **PASS** |
| Recessed Silicone Desk Gap | `0.00–1.00 mm` | `0.00–{datums['silicone_desk_gap_mm']:.2f} mm` | **PASS** |
| Coplanar Satin-Brass Skirt (`C36000`) | `1.00–4.50 mm` (`0.00 mm` step) | `{datums['brass_skirt_z_min_mm']:.2f}–{datums['brass_skirt_z_max_mm']:.2f} mm` (`{datums['coplanar_brass_step_mm']:.2f} mm` step) | **PASS** |
| **Coplanar Smoky PC Diffuser Rim** | **`4.50–6.70 mm` (`0.00 mm` step)** | **`{datums['diffuser_rim_z_min_mm']:.2f}–{datums['diffuser_rim_z_max_mm']:.2f} mm` (`{datums['coplanar_diffuser_step_mm']:.2f} mm` step)** | **PASS** |
| Datum A (Shell-to-Diffuser Plane) | `6.70 mm` on both halves | `{datums['shell_bottom_datum_a_z_mm']:.2f} mm` / `{datums['pad_shell_bottom_datum_a_z_mm']:.2f} mm` | **PASS** |
| Co-Leveled 4-Layer Black & Gold PCBs | `Z = 7.30–8.90 mm` | `{datums['pcb_z_bottom_mm']:.2f}–{datums['pcb_component_seat_z_mm']:.2f} mm` (core `{datums['pcb_core_z_top_mm']:.2f} mm`, both halves) | **PASS** |
| 5-Pin Pogo Centerline (`Mill-Max 829↔399`) | `10.17 mm` (`11.44 mm` insulator top) | `{datums['pogo_contact_centerline_z_mm']:.3f} mm` (`{datums['pogo_insulator_top_z_mm']:.3f} mm` top) | **PASS** |
| Pogo Spring Compression (Mid-Stroke) | `~0.70 mm` nominal | `{datums['pogo_mid_stroke_compression_mm']:.3f} mm` nominal (`[{pogo['states_mm']['wc_min_compression_mm']:.3f}, {pogo['states_mm']['wc_max_compression_mm']:.3f}] mm` WC) | **PASS** |
| Terminal `829` Tail Clearance (`Z = {datums['terminal_pogo_tail_z_mm']:.2f}` vs `{datums['terminal_brass_pogo_floor_z_mm']:.2f}`) | `+1.47 mm` | `+{datums['terminal_pogo_tail_clearance_mm']:.3f} mm` | **PASS** |
| Pad `399` Tail Clearance (`Z = {datums['pad_pogo_tail_z_mm']:.2f}` vs `{datums['pad_brass_pogo_floor_z_mm']:.2f}`) | `+2.00 mm` | `+{datums['pad_pogo_tail_clearance_mm']:.3f} mm` | **PASS** |
| OwO Pad XDA PBT Keycap Height | `28.6–29.0 mm` | `{datums['pad_keycap_top_z_mm']:.2f} mm` | **PASS** |

## 2. USB-C Cable & Casing Clearance Verification (`#108`, All 3 Ports)

- **Plug Tongue & Receptacle Datum:** `8.25 × 2.40 × 6.65 mm` (`R1.20` stadium) seated `4.80 mm` into real KiCad 10 `GCT USB4105-GF-A` (`1.85 mm` Min exposed metal shoulder per `gct-usb4105-gf-a.pdf` p. 1).
- **Terminal `J1 ↔ J2` Side-by-Side Gap (`28.00 mm` pitch):** **`+{usbc['terminal_j1_j2_side_by_side_gap_usb_if_mm']:.2f} mm`** (USB-IF R2.3 max) / **`+{usbc['terminal_j1_j2_side_by_side_gap_chunky_mm']:.2f} mm`** (chunky braided).
- **OwO Pad Inner Aluminum Web (`ADR-0011 >= 2.05 mm`):** **`+{usbc['ports']['pad_standalone_j1']['pad_inner_web_to_left_magnet_mm']:.2f} mm`** across `{usbc['ports']['pad_standalone_j1']['pad_solid_inner_wall_mm']:.2f} mm` solid inner rear wall (`PASS`).

| Port | Cable Profile | KiCad `GCT USB4105` `(X, Y_mouth, Z_cl)` | Radial Clear `(L-R / Top / Bot)` | Axial Margin | Max B-Rep Clash | Status |
|---|---|---|---:|---:|---:|---|
{usbc_rows}

## 3. 5-Pin Pogo Kinematics (`Mill-Max 829↔399`) & N52 Magnet Force Balance

- **3-State Pogo Stroke (`0.000..1.397 mm` max, real IPC/Mill-Max `#175`):** Unmated `0.000 mm` | Nominal Docked **`{pogo['states_mm']['nominal_docked_compression_mm']:.3f} mm`** | `3σ` RSS `[{pogo['states_mm']['rss_min_compression_mm']:.3f}, {pogo['states_mm']['rss_max_compression_mm']:.3f}] mm` | Linear WC (w/ `OWO-JIG-POGO-EVT` jig) **`[{pogo['states_mm']['wc_min_compression_mm']:.3f}, {pogo['states_mm']['wc_max_compression_mm']:.3f}] mm`** (`+{pogo['states_mm']['anti_bottoming_margin_wc_mm']:.3f} mm` anti-bottoming margin; unfixtured freehand WC min drops to `{pogo['states_mm']['unfixtured_wc_min_compression_mm']:.3f} mm < 0.250 mm`).
- **Real-World Radial Alignment (`≤ ±{pogo['radial_alignment_mm']['allowable_mm']:.3f} mm` allowable, `#175`):**
  - Controlled `1.60 ± 0.10 mm` FR-4 + `OWO-JIG-POGO-EVT` (`< 0.5°` tilt): **2D `3σ` RSS `±{pogo['radial_alignment_mm']['rss_mm']:.3f} mm`** (`X ±{pogo['radial_alignment_mm']['x_rss_mm']:.3f}` / `Z ±{pogo['radial_alignment_mm']['z_rss_mm']:.3f} mm` RSS; `X` WC `±{pogo['radial_alignment_mm']['x_wc_mm']:.3f} mm`, `Z` 10-term linear WC `±{pogo['radial_alignment_mm']['z_wc_mm']:.3f} mm`) → **PASS**.
  - Unmitigated IPC-4101 `±0.16 mm` + freehand `399` (`±0.102 mm` float, `1.0°` tilt): `Z` RSS `±{pogo['radial_alignment_mm']['z_unmitigated_rss_mm']:.3f} mm` / `Z` linear WC `±{pogo['radial_alignment_mm']['z_unmitigated_wc_mm']:.3f} mm`.
  - Top-referenced Z-datum reference (`0.000 mm` FR-4 Z shift + jig): `Z` RSS `±{pogo['radial_alignment_mm']['z_top_referenced_rss_mm']:.3f} mm` / `Z` linear WC `±{pogo['radial_alignment_mm']['z_top_referenced_wc_mm']:.3f} mm`.
  - **EVT Hand-Solder Alignment Jig:** [`jigs/OWO-JIG-POGO-EVT.step`](./jigs/OWO-JIG-POGO-EVT.step) / [`jigs/OWO-JIG-POGO-EVT.stl`](./jigs/OWO-JIG-POGO-EVT.stl) (dual-station face-down fixture for Pad `J2` `399` and Terminal `J3` `829`).
- **Shell Pogo Aperture Clearances (`13.80 × 3.00 mm` around `12.70 × 2.54 mm` insulator):** `±{pogo['shell_aperture_clearance_mm']['x_per_side_mm']:.2f} mm` X, `+{pogo['shell_aperture_clearance_mm']['z_bottom_mm']:.2f} mm` bottom, `+{pogo['shell_aperture_clearance_mm']['z_top_mm']:.2f} mm` top; `2× Ø1.45 mm` min NPTH alignment holes at `X = ±5.08 mm`, `3.76 mm` forward of PTH row.
- **Magnetostatic Pull Force (`2× Ø8.0×3.0 mm` N52 pairs + `1.00 mm` `1018` steel keepers vs `{mag['pogo_5pin_pushback_n']:.2f} N` 5-pin pogo pushback):**
  - `1.10 mm` gap (dual `0.50 mm` Al skin + `0.10 mm` relief): **`{mag_fb['skin_plus_0p10_gap_1p10mm']['gross_pull_n']:.2f} N`** gross / **`{mag_fb['skin_plus_0p10_gap_1p10mm']['net_pull_after_pogo_n']:.2f} N`** (`{mag_fb['skin_plus_0p10_gap_1p10mm']['net_pull_kgf']:.2f} kgf`) net -> **SF `{mag_fb['skin_plus_0p10_gap_1p10mm']['safety_factor_vs_pogo']:.2f}×`**
  - `1.20 mm` nominal gap (incl. DP420 bondlines): **`{mag_fb['nominal_dp420_gap_1p20mm']['gross_pull_n']:.2f} N`** gross / **`{mag_fb['nominal_dp420_gap_1p20mm']['net_pull_after_pogo_n']:.2f} N`** (`{mag_fb['nominal_dp420_gap_1p20mm']['net_pull_kgf']:.2f} kgf`) net -> **SF `{mag_fb['nominal_dp420_gap_1p20mm']['safety_factor_vs_pogo']:.2f}×`**
  - `1.45 mm` worst-case tolerance gap: **`{mag_fb['worst_case_gap_1p45mm']['gross_pull_n']:.2f} N`** gross / **`{mag_fb['worst_case_gap_1p45mm']['net_pull_after_pogo_n']:.2f} N`** (`{mag_fb['worst_case_gap_1p45mm']['net_pull_kgf']:.2f} kgf`) net -> **SF `{mag_fb['worst_case_gap_1p45mm']['safety_factor_vs_pogo']:.2f}×`**
  - **All 4 N52 Magnets + Vertical `-Z` Sweeps Max B-Rep Clash:** **`{mag['max_brep_clash_mm3']:.4f} mm³`** (`PASS`).
  - **Pull-Off Feel:** {mag['pull_off_feel']}

## 4. Exact OpenCASCADE B-Rep Interference Matrix

- **Unintended Interferences:** **`0`** (all enclosures, interlocking Pad tongue ↔ Terminal recess, both populated KiCad 10 PCBs, switch plate, steel keepers, ALL 4 N52 magnets, speaker + gasket, AMOLED stack, switches, keycaps, silicone feet, and BOTH seated chunky braided USB-C cables clear cleanly).
- **Documented Intentional Compliant Contacts:**

| Component Pair | Overlap Volume | Solid Pairs | Engineering Justification |
|---|---:|---:|---|
{contact_rows}

- **Gate 1 `#22` Blind Magnet DFM Findings Status:**

| Component Pair | Overlap Volume | Overlap BBox (mm) | Status |
|---|---:|---|---|
{dfm_finding_rows}

## 5. Unified Assembly Bill of Solids (`{signoff['component_count']}` Components)

| Component Name | Part Number | Source | Solids | BBox Size (mm) | Est. Mass |
|---|---|---|---:|---|---:|
{comp_rows}

## 6. Exported Artifacts

- Complete Docked Hardware B-Rep STEP (`78.0 × 107.0 × 50.0 mm`): [`OwO-Docked-System-Assembly.step`](./OwO-Docked-System-Assembly.step)
- 3-Port Parametric USB-C Cable Clearance STEP: [`OwO-USBC-Cable-Clearance-Models.step`](./OwO-USBC-Cable-Clearance-Models.step)
- Named Component Blender Bridge OBJs: [`exports/`](./exports/) (`{signoff['component_count'] + 1}` files incl. standalone Pad USB-C cable, millimeter `+Y` rearward / `+Z` up)
- Studio & Close-Up Verification Renders (`Blender 5.2.1 LTS`): [`renders/`](./renders/) (`8` views)
- Interactive Real-CAD Digital Twin (`OwO Studio` Three.js): [`OwO-Docked-System-Assembly.glb`](./OwO-Docked-System-Assembly.glb)
- Machine-Readable Sign-Off & SHA-256 Digests: [`assembly-signoff.json`](./assembly-signoff.json)
"""


def build_and_export(output_dir: pathlib.Path = ASSEMBLY_DIR, export_files: bool = True) -> dict[str, Any]:
    """Assemble full docked system, verify datums & zero interference, and export STEP/OBJ/JSON/MD."""
    components = assemble_docked_system()
    datums = verify_shared_world_datums(components)
    interference = run_brep_interference_analysis(components)
    usbc_clearance = verify_usbc_cable_clearances(components)
    pogo_kinematics = verify_pogo_kinematics(datums)
    magnet_verification = verify_magnet_force_and_clearance(components)

    if interference["unintended_interference_count"] != 0:
        raise RuntimeError(
            f"Unintended B-Rep interferences detected: {interference['unintended_interference_pairs']}"
        )
    if interference["gate1_dfm_findings"]:
        raise RuntimeError(f"Unresolved magnet DFM findings remain: {interference['gate1_dfm_findings']}")
    if not usbc_clearance["all_passed"]:
        raise RuntimeError(f"USB-C cable clearance verification failed: {usbc_clearance}")
    if not pogo_kinematics["all_passed"]:
        raise RuntimeError(f"5-pin pogo kinematic verification failed: {pogo_kinematics}")
    if not magnet_verification["all_passed"]:
        raise RuntimeError(f"Magnet clearance / force verification failed: {magnet_verification}")

    component_summaries: list[dict[str, Any]] = []
    total_mass_g = 0.0
    for comp in components:
        bb = comp.shape.bounding_box()
        solids = comp.shape.solids()
        vol_cm3 = sum(s.volume for s in solids) / 1000.0
        mass_g = vol_cm3 * DENSITY_G_CM3[comp.density_key]
        if not comp.name.startswith("USBC_Cable_"):
            total_mass_g += mass_g
        component_summaries.append(
            {
                "name": comp.name,
                "part_number": comp.part_number,
                "subsystem": comp.subsystem,
                "source_kind": comp.source_kind,
                "source_relpath": comp.source_relpath,
                "material": comp.material_label,
                "solid_count": len(solids),
                "bbox_min_mm": [round(bb.min.X, 3), round(bb.min.Y, 3), round(bb.min.Z, 3)],
                "bbox_max_mm": [round(bb.max.X, 3), round(bb.max.Y, 3), round(bb.max.Z, 3)],
                "size_mm": [round(bb.size.X, 3), round(bb.size.Y, 3), round(bb.size.Z, 3)],
                "volume_cm3": round(vol_cm3, 3),
                "mass_g": round(mass_g, 2),
            }
        )

    exported_sha256: dict[str, str] = {}
    if export_files:
        output_dir.mkdir(parents=True, exist_ok=True)
        exports_dir = output_dir / "exports"
        exports_dir.mkdir(parents=True, exist_ok=True)

        # Export master docked hardware STEP strictly with the 24 hardware components so its
        # B-Rep bounding box locks to the ADR-0011 78.0 x 107.0 x 50.0 mm monolith envelope.
        labeled_hardware = [
            Compound(children=comp.shape.solids(), label=comp.name)
            for comp in components
            if not comp.name.startswith("USBC_Cable_")
        ]
        master_assembly = Compound(children=labeled_hardware, label="OwO_Docked_System_Assembly")

        step_path = output_dir / "OwO-Docked-System-Assembly.step"
        export_step(master_assembly, str(step_path))
        exported_sha256[step_path.name] = _sha256(step_path)

        for comp in components:
            obj_path = exports_dir / f"{comp.name}.obj"
            export_obj(
                comp.shape,
                str(obj_path),
                linear_deflection=comp.obj_linear_deflection,
                angular_deflection=comp.obj_angular_deflection,
            )
            exported_sha256[f"exports/{comp.name}.obj"] = _sha256(obj_path)

        # Export standalone Pad USB-C chunky braided cable OBJ + combined 3-port USB-C cables STEP.
        pad_rec = usbc_clearance["ports"]["pad_standalone_j1"]["kicad_receptacle_mm"]
        pad_cable_shape = build_usbc_cable_assembly(
            pad_rec["center_x_mm"], pad_rec["center_z_mm"], pad_rec["mouth_y_mm"], "chunky_braided"
        )
        pad_cable_obj = exports_dir / f"{STANDALONE_CABLE_COMPONENT_NAME}.obj"
        export_obj(pad_cable_shape, str(pad_cable_obj), linear_deflection=0.03, angular_deflection=0.35)
        exported_sha256[f"exports/{STANDALONE_CABLE_COMPONENT_NAME}.obj"] = _sha256(pad_cable_obj)

        cable_children = [
            Compound(children=comp.shape.solids(), label=comp.name)
            for comp in components
            if comp.name.startswith("USBC_Cable_")
        ]
        cable_children.append(Compound(children=pad_cable_shape.solids(), label=STANDALONE_CABLE_COMPONENT_NAME))
        cables_step_path = output_dir / "OwO-USBC-Cable-Clearance-Models.step"
        export_step(Compound(children=cable_children, label="OwO_USBC_Cable_Clearance_Models"), str(cables_step_path))
        exported_sha256[cables_step_path.name] = _sha256(cables_step_path)

    signoff: dict[str, Any] = {
        "schema_version": "1.1",
        "ticket": "#108",
        "engine": "build123d + KiCad 10 + Blender 5.2.1 LTS",
        "build123d_version": getattr(build123d, "__version__", "unknown"),
        "gate1_hold": GATE1_HOLD_BANNER,
        "shared_world_datums_mm": datums,
        "total_assembly_mass_g": round(total_mass_g, 2),
        **interference,
        "usbc_cable_clearance": usbc_clearance,
        "pogo_kinematics": pogo_kinematics,
        "magnet_force_and_clearance": magnet_verification,
        "components": component_summaries,
        "exported_sha256": exported_sha256,
    }

    if export_files:
        signoff_path = output_dir / "assembly-signoff.json"
        signoff_path.write_text(json.dumps(signoff, indent=2) + "\n", encoding="utf-8")
        report_path = output_dir / "assembly-verification-report.md"
        report_path.write_text(_render_verification_report(signoff), encoding="utf-8")

    return signoff


def main() -> int:
    parser = argparse.ArgumentParser(description="Build & verify Unified OwO Docked System Assembly (#31/#108).")
    parser.add_argument("--output-dir", type=pathlib.Path, default=ASSEMBLY_DIR)
    parser.add_argument("--check-only", action="store_true", help="Verify datums & interference without writing files.")
    args = parser.parse_args()

    signoff = build_and_export(output_dir=args.output_dir, export_files=not args.check_only)
    datums = signoff["shared_world_datums_mm"]
    print(
        f"[OK] Unified Docked System Assembly: {signoff['component_count']} components "
        f"({signoff['total_solid_count']} solids), "
        f"envelope={datums['docked_envelope_x_mm']:.1f}x{datums['docked_envelope_y_mm']:.1f}x{datums['docked_envelope_z_mm']:.1f} mm, "
        f"coplanar_diffuser_step={datums['coplanar_diffuser_step_mm']:.3f} mm, "
        f"unintended_interferences={signoff['unintended_interference_count']}, "
        f"mass={signoff['total_assembly_mass_g']:.1f} g"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
