"""Generate parametric 3D STEP component envelopes for OwO-Custom-Parts.3dshapes/.

Produces lightweight, datasheet-accurate ISO-10303-21 STEP AP214 solid models for all
23 populated footprints in ``hardware/ecad/libraries/OwO-Custom-Parts.pretty/`` using
``build123d`` so KiCad 10 ``pcb export step`` and ``pcb render`` embed true physical
component envelopes (including downward THT tails on Mill-Max 829/399 and bottom-side
Kailh hot-swap sockets) for #31 OpenCASCADE enclosure clearance checks.

Coordinate convention: KiCad 3D local coordinates have +X = footprint +X,
+Y = footprint -Y (north in top view), and Z = 0 on the component mounting surface
(F.Cu for top-placed parts, with negative Z extending through the 1.60 mm PCB).
"""

from __future__ import annotations

import pathlib

from build123d import Color, Compound, Plane, Solid, export_step

LIBRARIES_DIR = pathlib.Path(__file__).resolve().parent
SHAPES_DIR = LIBRARIES_DIR / "OwO-Custom-Parts.3dshapes"

COLOR_EPOXY = Color(0.14, 0.14, 0.16)
COLOR_METAL = Color(0.76, 0.78, 0.80)
COLOR_GOLD = Color(0.85, 0.68, 0.22)
COLOR_WHITE = Color(0.92, 0.91, 0.88)
COLOR_CERAMIC = Color(0.55, 0.38, 0.22)
COLOR_PCB_DARK = Color(0.10, 0.11, 0.12)
COLOR_PLASTIC_BLK = Color(0.18, 0.18, 0.20)
COLOR_FERRITE = Color(0.24, 0.24, 0.26)
COLOR_LED_LENS = Color(0.95, 0.95, 0.90)


def _box(
    dx: float,
    dy: float,
    dz: float,
    cx: float = 0.0,
    cy: float = 0.0,
    z0: float = 0.0,
    color: Color = COLOR_EPOXY,
) -> Solid:
    """Create a world-baked colored box centered at (cx, cy) spanning [z0, z0 + dz]."""
    plane = Plane(origin=(cx - dx * 0.5, cy - dy * 0.5, z0))
    part = Solid.make_box(dx, dy, dz, plane=plane)
    part.color = color
    return part


def _cyl_z(
    radius: float,
    height: float,
    cx: float,
    cy: float,
    z0: float,
    color: Color = COLOR_GOLD,
) -> Solid:
    """Create a world-baked vertical cylinder centered at (cx, cy) spanning [z0, z0 + height]."""
    part = Solid.make_cylinder(radius, height, plane=Plane(origin=(cx, cy, z0)))
    part.color = color
    return part


def _cyl_y(
    radius: float,
    length: float,
    cx: float,
    y0: float,
    cz: float,
    color: Color = COLOR_GOLD,
) -> Solid:
    """Create a world-baked horizontal cylinder along +Y from y0 to y0 + length at (cx, cz)."""
    plane = Plane(origin=(cx, y0, cz), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0))
    part = Solid.make_cylinder(radius, length, plane=plane)
    part.color = color
    return part


def _smd_chip(length_x: float, width_y: float, height_z: float, body_color: Color) -> Compound:
    """Create a two-terminal SMD chip passive (0603/0805) with metallic endcaps."""
    cap_x = length_x * 0.22
    mid_x = length_x - 2.0 * cap_x
    offset_x = (mid_x + cap_x) * 0.5
    return Compound(
        children=[
            _box(mid_x, width_y, height_z, 0.0, 0.0, 0.0, body_color),
            _box(cap_x, width_y, height_z, -offset_x, 0.0, 0.0, COLOR_METAL),
            _box(cap_x, width_y, height_z, offset_x, 0.0, 0.0, COLOR_METAL),
        ]
    )


def build_all_models() -> dict[str, Compound]:
    """Build 3D STEP compounds keyed by OwO-Custom-Parts footprint stem."""
    models: dict[str, Compound] = {}

    # 1. ESP32-S3-WROOM-1-N16R8: 18.0 x 25.5 x 3.10 mm (antenna on +Y_3d / -Y_fp)
    models["ESP32_S3_WROOM_1_MODULE_41PIN"] = Compound(
        children=[
            _box(18.0, 25.5, 0.80, 0.0, 0.0, 0.0, COLOR_PCB_DARK),
            _box(16.0, 17.5, 2.30, 0.0, -3.50, 0.80, COLOR_METAL),
        ]
    )

    # 2. QFN / TQFN / WSON / UQFN / SOT583 ICs
    models["QFN56_7X7MM_0P40MM_RP2040_GANG_MASK"] = Compound(
        children=[_box(7.0, 7.0, 0.90, 0.0, 0.0, 0.0, COLOR_EPOXY)]
    )
    models["QFN36_6X6MM_0P50MM_EPAD3P7"] = Compound(
        children=[_box(6.0, 6.0, 0.90, 0.0, 0.0, 0.0, COLOR_EPOXY)]
    )
    models["QFN24_4X4MM_0P50MM_EPAD2P55"] = Compound(
        children=[_box(4.0, 4.0, 0.75, 0.0, 0.0, 0.0, COLOR_EPOXY)]
    )
    models["TQFN16_3X3MM_0P50MM_EPAD1P1"] = Compound(
        children=[_box(3.0, 3.0, 0.75, 0.0, 0.0, 0.0, COLOR_EPOXY)]
    )
    models["WSON12_DSS0012B_2X3MM_EPAD"] = Compound(
        children=[_box(2.0, 3.0, 0.75, 0.0, 0.0, 0.0, COLOR_EPOXY)]
    )
    models["UQFN10_RSE0010A_GANG_MASK"] = Compound(
        children=[_box(1.5, 2.0, 0.55, 0.0, 0.0, 0.0, COLOR_EPOXY)]
    )
    models["SOT583_DRL0008A_NO_EPAD"] = Compound(
        children=[_box(1.6, 2.1, 0.60, 0.0, 0.0, 0.0, COLOR_EPOXY)]
    )

    # 3. SOP-8 208-mil wide QSPI flash (GD25Q16ESIGR / W25Q128JVSIQ: A_max=2.16, E_max=8.10 mm)
    models["SOP8_208MIL_WIDE_1P27MM_PITCH"] = Compound(
        children=[
            _box(5.28, 5.28, 2.06, 0.0, 0.0, 0.10, COLOR_EPOXY),
            _box(8.10, 4.40, 0.25, 0.0, 0.0, 0.0, COLOR_METAL),
        ]
    )

    # 4. SOT-23-3 / 5 / 6 packages
    models["SOT23_3_0P95MM_PITCH"] = Compound(
        children=[
            _box(2.90, 1.30, 0.90, 0.0, 0.0, 0.05, COLOR_EPOXY),
            _box(2.30, 2.40, 0.20, 0.0, 0.0, 0.0, COLOR_METAL),
        ]
    )
    models["SOT23_5_0P95MM_PITCH"] = Compound(
        children=[
            _box(1.60, 2.90, 1.10, 0.0, 0.0, 0.05, COLOR_EPOXY),
            _box(2.80, 2.40, 0.20, 0.0, 0.0, 0.0, COLOR_METAL),
        ]
    )
    models["SOT23_6_0P95MM_PITCH"] = Compound(
        children=[
            _box(1.60, 2.90, 1.40, 0.0, 0.0, 0.05, COLOR_EPOXY),
            _box(2.80, 2.40, 0.20, 0.0, 0.0, 0.0, COLOR_METAL),
        ]
    )

    # 5. GCT USB4105-GF-A USB-C receptacle: 8.94 x 7.35 x 3.16 mm
    # F.Fab Y_fp in [-4.75, +2.60] -> Y_3d in [-2.60, +4.75], center cy = +1.075
    models["GCT_USB4105_GF_A_USBC_16PIN"] = Compound(
        children=[
            _box(8.94, 7.35, 3.16, 0.0, 1.075, 0.0, COLOR_METAL),
            _box(7.60, 1.20, 2.00, 0.0, -2.05, 0.58, COLOR_PLASTIC_BLK),
        ]
    )

    # 6. Hirose FH35C-45S-0.3SHW(50) 45-pin 0.30 mm ZIF: 15.10 x 3.35 x 0.90 mm
    models["HIROSE_FH35C_45PIN_0P3MM_STAGGERED"] = Compound(
        children=[
            _box(15.10, 3.35, 0.90, 0.0, 0.0, 0.0, COLOR_WHITE),
            _box(14.00, 0.90, 0.30, 0.0, -1.10, 0.65, COLOR_PLASTIC_BLK),
        ]
    )

    # 7. JST SM02B-GHS-TB right-angle 2-pin 1.25 mm speaker header: 5.75 x 5.40 x 4.25 mm
    models["JST_SM02B_GHS_TB_RA_2PIN"] = Compound(
        children=[_box(5.75, 5.40, 4.25, 0.0, 0.0, 0.0, COLOR_WHITE)]
    )

    # 8. Mill-Max 829-22-005-20-001101 5-pin R/A spring pogo header (ADR-0012):
    # F.Fab insulator Y_fp in [3.28, 7.47] -> Y_3d in [-7.47, -3.28], Z in [0, 2.54]
    # Plungers extend Y_fp [7.47, 10.54] -> Y_3d in [-10.54, -7.47] at Z = 1.27 mm
    # THT tails at Y_3d = 0 extend downward through 1.60 mm PCB to Z = -3.23 mm (global Z=5.67 mm)
    mm829_parts = [_box(12.70, 4.19, 2.54, 0.0, -5.375, 0.0, COLOR_PLASTIC_BLK)]
    for px in (-5.08, -2.54, 0.0, 2.54, 5.08):
        mm829_parts.append(_cyl_y(0.50, 3.07, px, -10.54, 1.27, COLOR_GOLD))
        mm829_parts.append(_cyl_y(0.38, 3.28, px, -3.28, 1.27, COLOR_GOLD))
        mm829_parts.append(_cyl_z(0.38, 4.50, px, 0.0, -3.23, COLOR_GOLD))
    models["MILL_MAX_829_5PIN_RA_POGO_THT"] = Compound(children=mm829_parts)

    # 9. Mill-Max 399-10-105-10-008000 5-pin R/A flat gold target strip (ADR-0012):
    # F.Fab insulator Y_fp in [-5.588, -2.794] -> Y_3d in [+2.794, +5.588], Z in [0, 2.54]
    # THT tails at Y_3d = 0 extend downward to Z = -3.23 mm
    mm399_parts = [_box(12.70, 2.794, 2.54, 0.0, 4.191, 0.0, COLOR_PLASTIC_BLK)]
    for px in (-5.08, -2.54, 0.0, 2.54, 5.08):
        mm399_parts.append(_cyl_y(0.65, 0.40, px, 5.588, 1.27, COLOR_GOLD))
        mm399_parts.append(_cyl_y(0.38, 2.794, px, 0.0, 1.27, COLOR_GOLD))
        mm399_parts.append(_cyl_z(0.38, 4.50, px, 0.0, -3.23, COLOR_GOLD))
    models["MILL_MAX_399_5PIN_RA_TARGET_THT"] = Compound(children=mm399_parts)

    # 10. Kailh CPG151101S11 hot-swap socket (placed on F.Cu, socket sits on B.Cu below 1.60 mm PCB)
    # Bosses at (-3.81, Y_3d=+2.54) and (+2.54, Y_3d=+5.08), pads at (-7.36,+2.54) & (+6.09,+5.08)
    models["KAILH_CPG151101S11_MX_5PIN_HOTSWAP"] = Compound(
        children=[
            _box(9.60, 4.70, 1.85, -0.635, 3.81, -3.45, COLOR_PLASTIC_BLK),
            _box(2.55, 2.50, 0.40, -7.36, 2.54, -2.00, COLOR_METAL),
            _box(2.55, 2.50, 0.40, 6.09, 5.08, -2.00, COLOR_METAL),
        ]
    )

    # 11. Opsco SK6812MINI-E reverse-mount RGB LED (1.78 mm total: +0.84 mm above PCB, -0.94 mm in cutout)
    models["SK6812MINI_E_REVERSE_MOUNT_CUTOUT"] = Compound(
        children=[
            _box(3.20, 2.80, 1.68, 0.0, 0.0, -0.84, COLOR_WHITE),
            _box(2.20, 1.80, 0.10, 0.0, 0.0, -0.94, COLOR_LED_LENS),
            _box(5.60, 2.60, 0.30, 0.0, 0.0, 0.0, COLOR_METAL),
        ]
    )

    # 12. Abracon ABM8 SMD-3225 crystal (3.2 x 2.5 x 0.80 mm)
    models["CRYSTAL_SMD_3225_4PAD_ABM8"] = Compound(
        children=[
            _box(3.20, 2.50, 0.35, 0.0, 0.0, 0.0, COLOR_CERAMIC),
            _box(2.90, 2.20, 0.45, 0.0, 0.0, 0.35, COLOR_METAL),
        ]
    )

    # 13. TDK SPM4020T-3R3M-LR shielded power inductor (4.4 x 4.1 x 2.0 mm)
    models["INDUCTOR_SMD_4441_SPM4020T"] = Compound(
        children=[_box(4.40, 4.10, 2.00, 0.0, 0.0, 0.0, COLOR_FERRITE)]
    )

    # 14. 0603, 0805 & EIA-3528-21 (B-case) SMD passives + SOD-123FL / SOD-323 TVS/ESD diodes
    models["SMD_0603_METRIC_1608"] = _smd_chip(1.60, 0.80, 0.80, COLOR_CERAMIC)
    models["SMD_0805_METRIC_2012"] = _smd_chip(2.00, 1.25, 1.25, COLOR_CERAMIC)
    models["SMD_3528_21_TANTALUM_B"] = Compound(
        children=[
            _box(3.50, 2.80, 1.90, 0.0, 0.0, 0.0, COLOR_EPOXY),
            _box(0.45, 2.20, 0.40, -1.525, 0.0, 0.0, COLOR_METAL),
            _box(0.45, 2.20, 0.40, 1.525, 0.0, 0.0, COLOR_METAL),
        ]
    )
    models["DIODE_SOD123FL_SMF"] = Compound(
        children=[
            _box(2.60, 1.60, 1.08, 0.0, 0.0, 0.0, COLOR_EPOXY),
            _box(0.50, 1.00, 0.25, -1.55, 0.0, 0.0, COLOR_METAL),
            _box(0.50, 1.00, 0.25, 1.55, 0.0, 0.0, COLOR_METAL),
        ]
    )
    models["DIODE_SOD323_SC76"] = Compound(
        children=[
            _box(1.70, 1.25, 0.95, 0.0, 0.0, 0.0, COLOR_EPOXY),
            _box(0.40, 0.35, 0.20, -1.05, 0.0, 0.0, COLOR_METAL),
            _box(0.40, 0.35, 0.20, 1.05, 0.0, 0.0, COLOR_METAL),
        ]
    )

    return models


def main() -> None:
    """Export all 26 parametric 3D STEP component models to OwO-Custom-Parts.3dshapes/."""
    SHAPES_DIR.mkdir(parents=True, exist_ok=True)
    models = build_all_models()
    for name, compound in sorted(models.items()):
        out_path = SHAPES_DIR / f"{name}.step"
        export_step(compound, str(out_path))
    print(f"Exported {len(models)} 3D STEP models to {SHAPES_DIR}")


if __name__ == "__main__":
    main()
