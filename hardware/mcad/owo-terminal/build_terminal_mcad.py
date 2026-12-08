#!/usr/bin/env python3
"""Deterministic pure-Python build123d (OpenCASCADE) MCAD generator, 2D CNC PDF drawer & PCBWay pack for OwO Terminal V3.

Implements GitHub issue #73 (FOSS build123d port of #8, datasheet-locked preliminary CNC build ahead
of Gate 1 #22 physical caliper freeze):
  - Generates 5 manifold B-Rep components in OpenCASCADE via build123d:
      1. OWO-V3-SHL-001    (CNC 6061-T6 Matte-Black Anodized Top Shell, 78.0x67.0x50.0 mm)
      2. OWO-V3-BAS-001    (CNC C36000 Satin-Brass Weighted Base w/ RF, Pogo & Split USB-C Cradles)
      3. OWO-V3-DIF-001    (CNC Smoky Polycarbonate Coplanar Diffuser Rim, Z = 4.5-6.7 mm)
      4. OWO-MAG-001    (1.00 mm Ni-Plated AISI 1018 Steel Bolted L-Flange Keeper w/ R1.0 bend)
      5. OWO-V3-COUPON-001 (54.0x22.0x22.0 mm Gate 1 #22 Front Dock Bench Test Coupon)
  - Runs exact OpenCASCADE B-Rep .intersect() interference checks (4-part assembled Terminal AND
    Coupon+Keeper, failing fast on any collision), verifies MANIFOLD_SOLID_BREP counts in every
    exported .step, generates automated multi-view 2D CNC engineering drawing .pdf files
    (project_to_viewport -> ExportSVG -> cairosvg), records SHA-256 checksums & real-material masses
    in mcad-signoff.json, and emits PCBWay CNC notes/manifest/verification report.

GATE 1 #22 HOLD: Do NOT release CNC aluminum tooling until #22 confirms bare AMOLED
glass/COF chin, CES-693118, and Ø8x3 mm magnet pull calipers.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import math
import os
import pathlib
import sys
import textwrap
import xml.etree.ElementTree as ET
from typing import Any

import build123d
from build123d import (
    Align,
    Axis,
    Box,
    BuildLine,
    BuildSketch,
    Compound,
    Cylinder,
    ExportSVG,
    Line,
    LineType,
    Locations,
    Mesher,
    Plane,
    Polyline,
    Pos,
    RectangleRounded,
    Shape,
    SlotOverall,
    ThreePointArc,
    Unit,
    export_obj,
    export_step,
    export_stl,
    extrude,
    fillet,
    make_face,
)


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


_ensure_macos_cairo_library_path()

try:
    import cairosvg
except (ImportError, OSError) as exc:
    raise RuntimeError(
        "Failed to load cairosvg / native Cairo library required for 2D CNC PDF export. "
        "On macOS arm64, ensure Homebrew cairo is installed and set "
        "DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib."
    ) from exc

MCAD_DIR = pathlib.Path(__file__).resolve().parent
MCAD_ROOT_DIR = MCAD_DIR.parent
for _path in (MCAD_DIR, MCAD_ROOT_DIR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import cots_cut_templates  # noqa: E402
import keeper_flat_pattern  # noqa: E402
import terminal_mcad_spec as spec  # noqa: E402

SVG_NAMESPACE = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NAMESPACE)

DETERMINISTIC_STEP_TIMESTAMP = "2026-01-01T00:00:00"
INTERFERENCE_VOLUME_TOLERANCE_MM3 = 1e-4
ALL_PART_NUMBERS: tuple[str, ...] = (
    "OWO-V3-SHL-001",
    "OWO-V3-BAS-001",
    "OWO-V3-DIF-001",
    "OWO-MAG-001",
    "OWO-V3-COUPON-001",
)
ASSEMBLED_PART_NUMBERS: tuple[str, ...] = (
    "OWO-V3-SHL-001",
    "OWO-V3-BAS-001",
    "OWO-V3-DIF-001",
    "OWO-MAG-001",
)


# ---------------------------------------------------------------------------
# Coordinate Planes & Shared 2D/3D Geometry Primitives (RULE-027)
# ---------------------------------------------------------------------------

def _plane_yz(x_mm: float) -> Plane:
    """Return a YZ plane at world X=x_mm (local +X=world +Y, +Y=world +Z, +Z=world +X)."""
    return Plane(origin=(x_mm, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))


def _plane_xz(y_mm: float) -> Plane:
    """Return an XZ plane at world Y=y_mm (local +X=world +X, +Y=world +Z, +Z=world -Y)."""
    return Plane(origin=(0.0, y_mm, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))


def _plane_ramp() -> Plane:
    """Return the 35.0 deg AMOLED ramp plane centered at DISPLAY_SLOPE_CENTER_S_MM (+Z outward)."""
    ramp_sin = math.sin(spec.DISPLAY_RAMP_ANGLE_RAD)
    ramp_cos = math.cos(spec.DISPLAY_RAMP_ANGLE_RAD)
    origin = (
        0.0,
        spec.DISPLAY_SLOPE_CENTER_S_MM * ramp_cos,
        spec.FRONT_DOCK_WALL_HEIGHT_MM + spec.DISPLAY_SLOPE_CENTER_S_MM * ramp_sin,
    )
    return Plane(origin=origin, x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -ramp_sin, +ramp_cos))


def _make_rounded_rect_prism_xy(
    x_min: float,
    y_min: float,
    x_max: float,
    y_max: float,
    radius_mm: float,
    z_min: float,
    z_max: float,
) -> Shape:
    """Create a vertical rounded-rectangle prism spanning [x_min, x_max] x [y_min, y_max] x [z_min, z_max]."""
    width = x_max - x_min
    depth = y_max - y_min
    height = z_max - z_min
    if width <= 0.0 or depth <= 0.0 or height <= 0.0:
        raise ValueError(f"Non-positive prism dimensions: {width}x{depth}x{height} mm")
    if radius_mm <= 0.0 or 2.0 * radius_mm >= min(width, depth):
        raise ValueError(f"Invalid rounded rect radius={radius_mm} for {width:.2f}x{depth:.2f} mm")
    center_x = 0.5 * (x_min + x_max)
    center_y = 0.5 * (y_min + y_max)
    with BuildSketch(Plane.XY.offset(z_min)) as sketch:
        with Locations((center_x, center_y)):
            RectangleRounded(width, depth, radius_mm)
    return extrude(sketch.sketch, amount=height)


def _make_box_bounds(
    x_min: float,
    y_min: float,
    z_min: float,
    x_max: float,
    y_max: float,
    z_max: float,
) -> Shape:
    """Create an axis-aligned solid box from explicit world min/max coordinates (mm)."""
    size_x = x_max - x_min
    size_y = y_max - y_min
    size_z = z_max - z_min
    if size_x <= 0.0 or size_y <= 0.0 or size_z <= 0.0:
        raise ValueError(f"Non-positive box bounds: ({x_min},{y_min},{z_min})..({x_max},{y_max},{z_max})")
    return Pos(x_min, y_min, z_min) * Box(
        size_x, size_y, size_z, align=(Align.MIN, Align.MIN, Align.MIN)
    )


def _make_cylinders_z_compound(
    centers_xy_mm: tuple[tuple[float, float], ...],
    radius_mm: float,
    z_min: float,
    z_max: float,
) -> Compound:
    """Create a Compound of vertical cylinders aligned along world Z from z_min to z_max."""
    height = z_max - z_min
    if radius_mm <= 0.0 or height <= 0.0:
        raise ValueError(f"Invalid cylinder radius={radius_mm} or height={height}")
    cylinders = [
        Pos(center_x, center_y, z_min)
        * Cylinder(radius_mm, height, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for center_x, center_y in centers_xy_mm
    ]
    return Compound(children=cylinders)


def _make_polygon_yz_symmetric_x(
    points_yz_mm: list[tuple[float, float]],
    full_x_width_mm: float,
) -> Shape:
    """Extrude a closed YZ polygon symmetrically along world X spanning [-w/2, +w/2]."""
    if len(points_yz_mm) < 3 or full_x_width_mm <= 0.0:
        raise ValueError("Polygon requires >= 3 points and positive full_x_width_mm")
    with BuildSketch(_plane_yz(0.0)) as sketch:
        with BuildLine():
            Polyline(*points_yz_mm, close=True)
        make_face()
    return extrude(sketch.sketch, amount=full_x_width_mm * 0.5, both=True)


def _make_ramp_trim_cutter() -> Shape:
    """Create the piecewise ramp-trim cutter (>= FRONT_KEEPER_BAY_CEILING_Z_MM + 0.50, then 35.0 deg slope)."""
    z_floor = spec.FRONT_KEEPER_BAY_CEILING_Z_MM + 0.50
    z_offset = spec.BOSS_RAMP_TRIM_NORMAL_DEPTH_MM / math.cos(spec.DISPLAY_RAMP_ANGLE_RAD)
    y_knee = (z_floor - (spec.FRONT_DOCK_WALL_HEIGHT_MM - z_offset)) / math.tan(spec.DISPLAY_RAMP_ANGLE_RAD)
    y_trim_max = 22.0
    z_trim_rear = spec.boss_ramp_trim_z_at_y(y_trim_max)
    z_trim_top = z_trim_rear + 15.0
    return _make_polygon_yz_symmetric_x(
        [
            (0.0, z_floor),
            (y_knee, z_floor),
            (y_trim_max, z_trim_rear),
            (y_trim_max, z_trim_top),
            (0.0, z_trim_top),
        ],
        spec.TERMINAL_WIDTH_MM + 4.0,
    )


def _make_bottom_open_arch_cutter(
    center_x_mm: float,
    width_mm: float,
    z_bottom_mm: float,
    z_top_mm: float,
    top_radius_mm: float,
    y_start_mm: float,
    cut_depth_neg_y_mm: float,
) -> Shape:
    """Create a bottom-open USB-C arch cutter extruded along -Y from y_start_mm."""
    arch_height_mm = z_top_mm - z_bottom_mm
    if top_radius_mm <= 0.0:
        raise ValueError(f"top_radius_mm must be positive, got {top_radius_mm}")
    if width_mm <= 2.0 * top_radius_mm:
        raise ValueError(f"Arch width_mm={width_mm} must exceed 2 * top_radius_mm={2.0 * top_radius_mm}")
    if arch_height_mm <= top_radius_mm:
        raise ValueError(f"Arch height={arch_height_mm} must exceed top_radius_mm={top_radius_mm}")
    if cut_depth_neg_y_mm <= 0.0:
        raise ValueError(f"cut_depth_neg_y_mm must be positive, got {cut_depth_neg_y_mm}")

    half_width_mm = width_mm * 0.5
    arc_diag_offset_mm = top_radius_mm * (1.0 - math.sqrt(0.5))
    x_left = center_x_mm - half_width_mm
    x_right = center_x_mm + half_width_mm

    with BuildSketch(_plane_xz(y_start_mm)) as sketch:
        with BuildLine():
            Line((x_left, z_bottom_mm), (x_right, z_bottom_mm))
            Line((x_right, z_bottom_mm), (x_right, z_top_mm - top_radius_mm))
            ThreePointArc(
                (x_right, z_top_mm - top_radius_mm),
                (x_right - arc_diag_offset_mm, z_top_mm - arc_diag_offset_mm),
                (x_right - top_radius_mm, z_top_mm),
            )
            Line((x_right - top_radius_mm, z_top_mm), (x_left + top_radius_mm, z_top_mm))
            ThreePointArc(
                (x_left + top_radius_mm, z_top_mm),
                (x_left + arc_diag_offset_mm, z_top_mm - arc_diag_offset_mm),
                (x_left, z_top_mm - top_radius_mm),
            )
            Line((x_left, z_top_mm - top_radius_mm), (x_left, z_bottom_mm))
        make_face()
    return extrude(sketch.sketch, amount=cut_depth_neg_y_mm)


def _make_front_notched_recess_cutter(
    recess_width_mm: float = spec.DOCK_RECESS_WIDTH_MM,
    notch_half_width_mm: float = spec.DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM,
    top_corner_radius_mm: float = spec.DOCK_RECESS_CORNER_RADIUS_MM,
    bottom_corner_radius_mm: float = spec.DOCK_RECESS_BOTTOM_CORNER_RADIUS_MM,
    notch_corner_radius_mm: float = spec.DOCK_RECESS_NOTCH_CORNER_RADIUS_MM,
    z_min: float = spec.DOCK_RECESS_Z_MIN_MM,
    z_notch: float = spec.DOCK_RECESS_POGO_NOTCH_Z_MIN_MM,
    z_max: float = spec.DOCK_RECESS_Z_MAX_MM,
    depth_mm: float = spec.DOCK_RECESS_DEPTH_MM,
) -> Shape:
    """Create the ADR-0012 front notched alignment recess cutter with machinable radii on all internal corners."""
    recess_half_width_mm = recess_width_mm * 0.5
    if depth_mm <= 0.0:
        raise ValueError(f"depth_mm must be positive, got {depth_mm}")
    if top_corner_radius_mm <= 0.0 or bottom_corner_radius_mm <= 0.0 or notch_corner_radius_mm <= 0.0:
        raise ValueError("All recess corner radii must be positive")
    if notch_half_width_mm <= notch_corner_radius_mm or recess_half_width_mm - bottom_corner_radius_mm <= notch_half_width_mm:
        raise ValueError("Invalid recess/notch widths for requested corner radii")
    if z_max - z_min <= top_corner_radius_mm + bottom_corner_radius_mm or z_min - z_notch <= notch_corner_radius_mm:
        raise ValueError("Invalid recess/notch Z bounds for requested corner radii")
    d_top = top_corner_radius_mm * (1.0 - math.sqrt(0.5))
    d_bot = bottom_corner_radius_mm * (1.0 - math.sqrt(0.5))
    d_notch = notch_corner_radius_mm * (1.0 - math.sqrt(0.5))

    with BuildSketch(_plane_xz(-0.10)) as sketch:
        with BuildLine():
            Line((-recess_half_width_mm + bottom_corner_radius_mm, z_min), (-notch_half_width_mm, z_min))
            Line((-notch_half_width_mm, z_min), (-notch_half_width_mm, z_notch + notch_corner_radius_mm))
            ThreePointArc(
                (-notch_half_width_mm, z_notch + notch_corner_radius_mm),
                (-notch_half_width_mm + d_notch, z_notch + d_notch),
                (-notch_half_width_mm + notch_corner_radius_mm, z_notch),
            )
            Line(
                (-notch_half_width_mm + notch_corner_radius_mm, z_notch),
                (+notch_half_width_mm - notch_corner_radius_mm, z_notch),
            )
            ThreePointArc(
                (+notch_half_width_mm - notch_corner_radius_mm, z_notch),
                (+notch_half_width_mm - d_notch, z_notch + d_notch),
                (+notch_half_width_mm, z_notch + notch_corner_radius_mm),
            )
            Line((+notch_half_width_mm, z_notch + notch_corner_radius_mm), (+notch_half_width_mm, z_min))
            Line((+notch_half_width_mm, z_min), (+recess_half_width_mm - bottom_corner_radius_mm, z_min))
            ThreePointArc(
                (+recess_half_width_mm - bottom_corner_radius_mm, z_min),
                (+recess_half_width_mm - d_bot, z_min + d_bot),
                (+recess_half_width_mm, z_min + bottom_corner_radius_mm),
            )
            Line(
                (+recess_half_width_mm, z_min + bottom_corner_radius_mm),
                (+recess_half_width_mm, z_max - top_corner_radius_mm),
            )
            ThreePointArc(
                (+recess_half_width_mm, z_max - top_corner_radius_mm),
                (+recess_half_width_mm - d_top, z_max - d_top),
                (+recess_half_width_mm - top_corner_radius_mm, z_max),
            )
            Line(
                (+recess_half_width_mm - top_corner_radius_mm, z_max),
                (-recess_half_width_mm + top_corner_radius_mm, z_max),
            )
            ThreePointArc(
                (-recess_half_width_mm + top_corner_radius_mm, z_max),
                (-recess_half_width_mm + d_top, z_max - d_top),
                (-recess_half_width_mm, z_max - top_corner_radius_mm),
            )
            Line(
                (-recess_half_width_mm, z_max - top_corner_radius_mm),
                (-recess_half_width_mm, z_min + bottom_corner_radius_mm),
            )
            ThreePointArc(
                (-recess_half_width_mm, z_min + bottom_corner_radius_mm),
                (-recess_half_width_mm + d_bot, z_min + d_bot),
                (-recess_half_width_mm + bottom_corner_radius_mm, z_min),
            )
        make_face()
    # Plane.XZ z_dir is world -Y, so negative amount extrudes along world +Y to Y = depth_mm.
    return extrude(sketch.sketch, amount=-(depth_mm + 0.10))


def _make_rounded_pogo_cutout_cutter(
    width_mm: float = spec.POGO_CUTOUT_WIDTH_MM,
    z_min_mm: float = spec.POGO_CUTOUT_Z_MIN_MM,
    z_max_mm: float = spec.POGO_CUTOUT_Z_MAX_MM,
    corner_radius_mm: float = spec.POGO_CUTOUT_CORNER_RADIUS_MM,
    y_end_mm: float = spec.MAGNET_CHANNEL_Y_MAX_MM + 0.50,
) -> Shape:
    """Create a front 5-pin pogo through-slot cutter with machinable XZ corner radii."""
    height_mm = z_max_mm - z_min_mm
    if corner_radius_mm <= 0.0:
        raise ValueError(f"corner_radius_mm must be positive, got {corner_radius_mm}")
    if width_mm <= 2.0 * corner_radius_mm or height_mm <= 2.0 * corner_radius_mm:
        raise ValueError(f"Invalid pogo cutout {width_mm:.2f}x{height_mm:.2f} mm for R{corner_radius_mm:.2f}")
    if y_end_mm <= 0.0:
        raise ValueError(f"y_end_mm must be positive, got {y_end_mm}")
    z_center_mm = 0.5 * (z_min_mm + z_max_mm)
    with BuildSketch(_plane_xz(-0.10)) as sketch:
        with Locations((0.0, z_center_mm)):
            RectangleRounded(width_mm, height_mm, corner_radius_mm)
    return extrude(sketch.sketch, amount=-(y_end_mm + 0.10))


def _make_webbed_h1_h2_boss(
    hole_x_mm: float,
    hole_y_mm: float,
    boss_radius_mm: float,
    wall_tie_radius_mm: float,
    inner_half_width_mm: float,
    cavity_y_front_mm: float,
    z_min_mm: float,
    z_max_mm: float,
) -> Shape:
    """Create a corner-webbed H1/H2 boss tied solidly to front & side walls with tangent concave fillets."""
    if hole_x_mm == 0.0:
        raise ValueError("hole_x_mm must be non-zero for bilateral H1/H2 bosses")
    if boss_radius_mm <= 0.0 or wall_tie_radius_mm <= 0.0 or z_max_mm <= z_min_mm:
        raise ValueError("Boss radius, wall-tie radius, and height must be positive")
    s = -1.0 if hole_x_mm < 0.0 else +1.0
    ax = abs(hole_x_mm)
    if ax >= inner_half_width_mm - wall_tie_radius_mm or cavity_y_front_mm + wall_tie_radius_mm >= hole_y_mm:
        raise ValueError("Webbed H1/H2 boss geometry cannot fit tangent wall-tie fillets inside cavity bounds")
    x_in = ax - boss_radius_mm
    y_rear = hole_y_mm + boss_radius_mm
    x_bury = inner_half_width_mm + 0.50
    y_bury = cavity_y_front_mm - 0.50
    k = 1.0 - math.sqrt(0.5)
    d_tie = wall_tie_radius_mm * k
    d_boss = boss_radius_mm * k

    def pt(x_pos: float, y_pos: float) -> tuple[float, float]:
        return (s * x_pos, y_pos)

    with BuildSketch(Plane.XY.offset(z_min_mm)) as sketch:
        with BuildLine():
            # Concave R(wall_tie) fillet from front cavity wall into boss inner X face.
            ThreePointArc(
                pt(x_in - wall_tie_radius_mm, cavity_y_front_mm),
                pt(x_in - d_tie, cavity_y_front_mm + d_tie),
                pt(x_in, cavity_y_front_mm + wall_tie_radius_mm),
            )
            Line(pt(x_in, cavity_y_front_mm + wall_tie_radius_mm), pt(x_in, hole_y_mm))
            # Convex R(boss_radius) corner centered on (hole_x, hole_y).
            ThreePointArc(
                pt(x_in, hole_y_mm),
                pt(x_in + d_boss, y_rear - d_boss),
                pt(ax, y_rear),
            )
            Line(pt(ax, y_rear), pt(inner_half_width_mm - wall_tie_radius_mm, y_rear))
            # Concave R(wall_tie) fillet from boss rear Y face into side cavity wall.
            ThreePointArc(
                pt(inner_half_width_mm - wall_tie_radius_mm, y_rear),
                pt(inner_half_width_mm - d_tie, y_rear + d_tie),
                pt(inner_half_width_mm, y_rear + wall_tie_radius_mm),
            )
            # Bury back edges 0.50 mm into solid shell walls for watertight boolean union.
            Line(pt(inner_half_width_mm, y_rear + wall_tie_radius_mm), pt(x_bury, y_rear + wall_tie_radius_mm))
            Line(pt(x_bury, y_rear + wall_tie_radius_mm), pt(x_bury, y_bury))
            Line(pt(x_bury, y_bury), pt(x_in - wall_tie_radius_mm, y_bury))
            Line(pt(x_in - wall_tie_radius_mm, y_bury), pt(x_in - wall_tie_radius_mm, cavity_y_front_mm))
        make_face()
    return extrude(sketch.sketch, amount=z_max_mm - z_min_mm)


def _cut_front_dock_features(
    target_solid: Shape,
    base_z_mm: float,
    keeper_boss_top_z_mm: float,
    trim_keeper_bosses_to_ramp: bool = False,
) -> Shape:
    """Apply shared ADR-0012 front 5-pin magnetic dock cuts & keeper bosses on Shell and Coupon (RULE-027)."""
    result = target_solid - _make_front_notched_recess_cutter()
    result = result - _make_rounded_pogo_cutout_cutter()

    magnet_half_width_mm = spec.MAGNET_CHANNEL_WIDTH_MM * 0.5
    dogbone_radius_mm = spec.MAGNET_CHANNEL_DOGBONE_RADIUS_MM
    dogbone_center_y_mm = spec.MAGNET_CHANNEL_Y_MIN_MM + dogbone_radius_mm
    dogbone_overall_width_mm = 2.0 * (spec.MAGNET_CHANNEL_DOGBONE_HALF_FLAT_X_MM + dogbone_radius_mm)
    magnet_cut_z_min = base_z_mm - 0.10
    magnet_cut_height = spec.MAGNET_CHANNEL_TOP_Z_MM - magnet_cut_z_min
    magnet_cutters: list[Shape] = []
    for side_sign in (-1.0, +1.0):
        magnet_cx = side_sign * spec.MAGNET_X_OFFSET_MM
        # Extend rear of channel cleanly into the open cavity (+1.00 mm) so rear corner fillets never pinch.
        main_channel = _make_rounded_rect_prism_xy(
            magnet_cx - magnet_half_width_mm,
            spec.MAGNET_CHANNEL_Y_MIN_MM,
            magnet_cx + magnet_half_width_mm,
            spec.MAGNET_CHANNEL_Y_MAX_MM + 1.00,
            spec.MAGNET_CHANNEL_CORNER_RADIUS_MM,
            magnet_cut_z_min,
            spec.MAGNET_CHANNEL_TOP_Z_MM,
        )
        # Swept front X-dogbone endmill pass tangent to Y_min keeps the 0.50 mm Al front skin 100% untouched.
        with BuildSketch(Plane.XY.offset(magnet_cut_z_min)) as dogbone_sketch:
            with Locations((magnet_cx, dogbone_center_y_mm)):
                SlotOverall(dogbone_overall_width_mm, 2.0 * dogbone_radius_mm)
        dogbone_relief = extrude(dogbone_sketch.sketch, amount=magnet_cut_height)
        magnet_cutters.append(main_channel + dogbone_relief)
    result = result - Compound(children=magnet_cutters)

    keeper_boss_bottom_z = spec.KEEPER_BOTTOM_Z_MM + spec.KEEPER_THICKNESS_MM
    keeper_centers = tuple((keeper_x, spec.KEEPER_SCREW_Y_MM) for keeper_x in spec.KEEPER_SCREW_X_COORDS_MM)
    keeper_bosses: Shape = _make_cylinders_z_compound(
        keeper_centers,
        spec.KEEPER_BOSS_OD_MM * 0.5,
        keeper_boss_bottom_z,
        keeper_boss_top_z_mm,
    )
    if trim_keeper_bosses_to_ramp:
        keeper_bosses = keeper_bosses - _make_ramp_trim_cutter()
    result = result + keeper_bosses

    keeper_drills = _make_cylinders_z_compound(
        keeper_centers,
        spec.KEEPER_BOSS_TAP_DRILL_MM * 0.5,
        keeper_boss_bottom_z - 0.10,
        keeper_boss_bottom_z + 6.00,
    )
    return result - keeper_drills


# ---------------------------------------------------------------------------
# Five Terminal S1-Audio (V3) B-Rep Component Builders
# ---------------------------------------------------------------------------

def _bevel_and_fillet_cavity_corners(
    cavity: Shape,
    inner_half_width: float,
    cavity_y_front: float,
    label: str = "cavity",
) -> Shape:
    """Bevel rear cavity corners for >=1.00 mm M1.4 tap wall & >=0.50 mm WC speaker clearance, then fillet all vertical corners."""
    bevel = spec.compute_rear_corner_bevel()
    y_bevel = bevel["y_bevel_at_side_wall_mm"]
    x_bevel = bevel["x_bevel_at_rear_web_mm"]

    bevel_z_min = spec.DIFFUSER_TOP_Z_MM - 2.0
    bevel_height = (spec.SHELL_INNER_CEILING_Z_MM + 2.0) - bevel_z_min
    bevel_cutters: list[Shape] = []
    for side_sign in (-1.0, +1.0):
        with BuildSketch(Plane.XY.offset(bevel_z_min)) as sk_bevel:
            with BuildLine():
                Polyline(
                    (side_sign * inner_half_width, y_bevel),
                    (side_sign * (inner_half_width + 1.0), y_bevel),
                    (side_sign * (inner_half_width + 1.0), spec.REAR_INNER_WEB_Y_MM + 1.0),
                    (side_sign * x_bevel, spec.REAR_INNER_WEB_Y_MM + 1.0),
                    (side_sign * x_bevel, spec.REAR_INNER_WEB_Y_MM),
                    close=True,
                )
            make_face()
        bevel_cutters.append(extrude(sk_bevel.sketch, amount=bevel_height))
    cavity = cavity - Compound(children=bevel_cutters)

    front_edges = [
        edge
        for edge in cavity.edges().filter_by(Axis.Z)
        if abs(abs(edge.center().X) - inner_half_width) < 0.25
        and abs(edge.center().Y - cavity_y_front) < 0.25
    ]
    rear_bevel_edges = [
        edge
        for edge in cavity.edges().filter_by(Axis.Z)
        if (
            abs(abs(edge.center().X) - inner_half_width) < 0.25
            and abs(edge.center().Y - y_bevel) < 0.25
        )
        or (
            abs(abs(edge.center().X) - x_bevel) < 0.25
            and abs(edge.center().Y - spec.REAR_INNER_WEB_Y_MM) < 0.25
        )
    ]
    if len(front_edges) != 2 or len(rear_bevel_edges) != 4:
        raise RuntimeError(
            f"Expected 2 front + 4 rear bevel vertical {label} edges, "
            f"found {len(front_edges)} + {len(rear_bevel_edges)}"
        )
    cavity = fillet(rear_bevel_edges, radius=spec.CAVITY_INTERNAL_FILLET_MM)
    return fillet(front_edges, radius=spec.CAVITY_FRONT_CORNER_FILLET_MM)


def build_top_shell() -> Shape:
    """Build OWO-V3-SHL-001 (CNC 6061-T6 Matte-Black Anodized Top Shell, 78.0x67.0x50.0 mm)."""
    half_width = spec.TERMINAL_WIDTH_MM * 0.5
    inner_half_width = half_width - spec.SHELL_SIDE_WALL_THICKNESS_MM

    # 1. Outer rounded prism intersected with 35.0 deg Pure 02 Cyberdeck Wedge YZ silhouette.
    outer_prism = _make_rounded_rect_prism_xy(
        -half_width,
        0.0,
        +half_width,
        spec.TERMINAL_DEPTH_MM,
        spec.EXTERIOR_CORNER_RADIUS_MM,
        spec.DIFFUSER_TOP_Z_MM,
        spec.TERMINAL_HEIGHT_MM,
    )
    wedge = _make_polygon_yz_symmetric_x(
        [
            (-1.0, spec.DIFFUSER_TOP_Z_MM - 1.0),
            (spec.TERMINAL_DEPTH_MM + 1.0, spec.DIFFUSER_TOP_Z_MM - 1.0),
            (spec.TERMINAL_DEPTH_MM + 1.0, spec.TERMINAL_HEIGHT_MM + 0.5),
            (spec.DISPLAY_RAMP_RUN_MM, spec.TERMINAL_HEIGHT_MM),
            (0.0, spec.FRONT_DOCK_WALL_HEIGHT_MM),
            (-1.0, spec.FRONT_DOCK_WALL_HEIGHT_MM),
        ],
        spec.TERMINAL_WIDTH_MM + 4.0,
    )
    shell = outer_prism & wedge

    # 2. Single open 3-axis hollow cavity with R3.00 rear / R2.50 front vertical CNC corner fillets.
    z_offset_ramp = spec.RAMP_NORMAL_WALL_THICKNESS_MM / math.cos(spec.DISPLAY_RAMP_ANGLE_RAD)
    y_knee_front = (
        spec.FRONT_KEEPER_BAY_CEILING_Z_MM - (spec.FRONT_DOCK_WALL_HEIGHT_MM - z_offset_ramp)
    ) / math.tan(spec.DISPLAY_RAMP_ANGLE_RAD)
    y_knee_top = (
        spec.SHELL_INNER_CEILING_Z_MM - (spec.FRONT_DOCK_WALL_HEIGHT_MM - z_offset_ramp)
    ) / math.tan(spec.DISPLAY_RAMP_ANGLE_RAD)

    cavity = _make_polygon_yz_symmetric_x(
        [
            (spec.MAGNET_CHANNEL_Y_MAX_MM, spec.DIFFUSER_TOP_Z_MM - 1.0),
            (spec.REAR_INNER_WEB_Y_MM, spec.DIFFUSER_TOP_Z_MM - 1.0),
            (spec.REAR_INNER_WEB_Y_MM, spec.SHELL_INNER_CEILING_Z_MM),
            (y_knee_top, spec.SHELL_INNER_CEILING_Z_MM),
            (y_knee_front, spec.FRONT_KEEPER_BAY_CEILING_Z_MM),
            (spec.MAGNET_CHANNEL_Y_MAX_MM, spec.FRONT_KEEPER_BAY_CEILING_Z_MM),
        ],
        2.0 * inner_half_width,
    )
    cavity = _bevel_and_fillet_cavity_corners(
        cavity, inner_half_width, spec.MAGNET_CHANNEL_Y_MAX_MM, label="CNC cavity"
    )
    shell = shell - cavity

    # 2b. +X stepped vertical speaker wire-exit relief channel (L/D <= 6.0:1, behind flank ribs, aligned to Y=55.5 mm).
    wire_channel = _make_rounded_rect_prism_xy(
        inner_half_width - 5.00,
        spec.SPEAKER_WIRE_CHANNEL_Y_MIN_MM,
        spec.SPEAKER_WIRE_CHANNEL_X_MAX_MM,
        spec.SPEAKER_WIRE_CHANNEL_Y_MAX_MM,
        spec.SPEAKER_WIRE_CHANNEL_CORNER_RADIUS_MM,
        spec.DIFFUSER_TOP_Z_MM - 1.0,
        spec.SPEAKER_WIRE_CHANNEL_Z_MAX_MM,
    )
    shell = shell - wire_channel

    # 2c. 2x integral Top Shell ceiling retention ribs (0 undercuts from -Z; positive -Y stop for CES-693118).
    retention_ribs = [
        _make_rounded_rect_prism_xy(
            x_min,
            spec.SPEAKER_RETENTION_RIB_Y_MIN_MM,
            x_max,
            spec.SPEAKER_RETENTION_RIB_Y_MAX_MM,
            spec.SPEAKER_RETENTION_RIB_CORNER_RADIUS_MM,
            spec.SPEAKER_RETENTION_RIB_Z_MIN_MM,
            spec.SHELL_INNER_CEILING_Z_MM + 0.50,
        )
        for x_min, x_max in spec.SPEAKER_RETENTION_RIB_X_SPANS_MM
    ]
    shell = shell + Compound(children=retention_ribs)

    # 3. Full-height corner-webbed H1/H2 bosses (Z >= 9.10 mm, sloped-trimmed to 35 deg ramp) + M2.5 tap drills.
    h1_h2_coords = spec.PCB_MOUNTING_HOLES_WORLD_XY_MM[:2]
    h1_boss_radius = spec.SHELL_M25_BOSS_OD_MM * 0.5
    h1_boss_raw_top_z = spec.boss_ramp_trim_z_at_y(h1_h2_coords[0][1] + h1_boss_radius) + 2.0

    ramp_trim = _make_ramp_trim_cutter()
    for hole_x, hole_y in h1_h2_coords:
        boss = _make_webbed_h1_h2_boss(
            hole_x_mm=hole_x,
            hole_y_mm=hole_y,
            boss_radius_mm=h1_boss_radius,
            wall_tie_radius_mm=spec.SHELL_INTERNAL_WALL_TIE_FILLET_MM,
            inner_half_width_mm=inner_half_width,
            cavity_y_front_mm=spec.MAGNET_CHANNEL_Y_MAX_MM,
            z_min_mm=spec.SHELL_M25_BOSS_Z_MIN_MM,
            z_max_mm=h1_boss_raw_top_z,
        )
        shell = shell + (boss - ramp_trim)

    shell = shell - _make_cylinders_z_compound(
        h1_h2_coords,
        spec.SHELL_M25_TAP_DRILL_MM * 0.5,
        spec.SHELL_M25_BOSS_Z_MIN_MM - 0.10,
        spec.SHELL_M25_BOSS_Z_MIN_MM + spec.SHELL_M25_DRILL_DEPTH_MM,
    )

    # 4. Rear corner M1.4 tap drills (housed cleanly inside beveled R3.00 rear cavity corners) + front cheek dowel bores.
    shell = shell - _make_cylinders_z_compound(
        spec.REAR_CORNER_SCREW_XY_MM,
        spec.REAR_CORNER_TAP_DRILL_MM * 0.5,
        spec.DIFFUSER_TOP_Z_MM - 0.10,
        spec.DIFFUSER_TOP_Z_MM + spec.REAR_CORNER_DRILL_DEPTH_MM,
    )
    shell = shell - _make_cylinders_z_compound(
        spec.SHELL_TO_BASE_DOWEL_XY_MM,
        spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM * 0.5,
        spec.DIFFUSER_TOP_Z_MM - 0.10,
        spec.DIFFUSER_TOP_Z_MM + spec.SHELL_TO_BASE_DOWEL_SHELL_BORE_DEPTH_MM,
    )

    # 5. ADR-0012 front 5-pin magnetic dock features + ramp-trimmed M2.0 keeper bosses.
    keeper_boss_raw_top_z = (
        spec.boss_ramp_trim_z_at_y(spec.KEEPER_SCREW_Y_MM + spec.KEEPER_BOSS_OD_MM * 0.5) + 2.0
    )
    shell = _cut_front_dock_features(
        shell,
        base_z_mm=spec.DIFFUSER_TOP_Z_MM,
        keeper_boss_top_z_mm=keeper_boss_raw_top_z,
        trim_keeper_bosses_to_ramp=True,
    )

    # 6. 6x machined horizontal CNC flank ribs on +/-X flanks.
    rib_cutters: list[Shape] = []
    for side_sign in (-1.0, +1.0):
        plane_x = side_sign * (half_width + 0.10)
        with BuildSketch(_plane_yz(plane_x)) as sketch_ribs:
            for rib_z in spec.FLANK_RIB_Z_LEVELS_MM:
                y_front, y_back = spec.compute_flank_rib_y_span(rib_z)
                with Locations((0.5 * (y_front + y_back), rib_z)):
                    SlotOverall(y_back - y_front, spec.FLANK_RIB_HEIGHT_MM)
        cut_amount = -side_sign * (spec.FLANK_RIB_DEPTH_MM + 0.10)
        rib_cutters.append(extrude(sketch_ribs.sketch, amount=cut_amount))
    shell = shell - Compound(children=rib_cutters)

    # 7. Path B two-tier stepped AMOLED pocket + FPC pass-through slot on 35.0 deg ramp.
    ramp_plane = _plane_ramp()
    ramp_cut_specs = (
        (
            spec.DISPLAY_OUTER_POCKET_WIDTH_MM,
            spec.DISPLAY_OUTER_POCKET_HEIGHT_MM,
            spec.DISPLAY_OUTER_POCKET_CORNER_RADIUS_MM,
            0.0,
            0.0,
            spec.DISPLAY_OUTER_POCKET_DEPTH_MM,
        ),
        (
            spec.DISPLAY_INNER_CRADLE_WIDTH_MM,
            spec.DISPLAY_INNER_CRADLE_HEIGHT_MM,
            spec.DISPLAY_OUTER_POCKET_CORNER_RADIUS_MM,
            0.0,
            0.0,
            spec.DISPLAY_INNER_CRADLE_DEPTH_MM,
        ),
        (
            spec.DISPLAY_FPC_SLOT_WIDTH_MM,
            spec.DISPLAY_FPC_SLOT_HEIGHT_MM,
            spec.DISPLAY_FPC_SLOT_CORNER_RADIUS_MM,
            spec.DISPLAY_FPC_SLOT_X_OFFSET_MM,
            spec.DISPLAY_FPC_SLOT_SLOPE_OFFSET_MM,
            spec.RAMP_NORMAL_WALL_THICKNESS_MM + 2.0,
        ),
    )
    ramp_cutters: list[Shape] = []
    for width_mm, height_mm, radius_mm, x_mm, slope_y_mm, depth_mm in ramp_cut_specs:
        with BuildSketch(ramp_plane.offset(0.20)) as sketch_pocket:
            with Locations((x_mm, slope_y_mm)):
                RectangleRounded(width_mm, height_mm, radius_mm)
        ramp_cutters.append(extrude(sketch_pocket.sketch, amount=-(depth_mm + 0.20)))
    shell = shell - Compound(children=ramp_cutters)

    # 8. Rear wall: bottom-open USB-C arches + 215x staggered hex micro-dot speaker grille.
    rear_cut_depth = spec.REAR_LOCAL_WEB_THICKNESS_MM + 1.60
    usbc_cutters = [
        _make_bottom_open_arch_cutter(
            port_x,
            spec.REAR_USBC_PORTAL_WIDTH_MM,
            spec.DIFFUSER_TOP_Z_MM - 0.10,
            spec.REAR_USBC_PORTAL_TOP_Z_MM,
            spec.REAR_USBC_PORTAL_TOP_RADIUS_MM,
            spec.TERMINAL_DEPTH_MM + 0.10,
            rear_cut_depth,
        )
        for port_x in spec.REAR_USBC_X_OFFSETS_MM
    ]
    shell = shell - Compound(children=usbc_cutters)

    grille_holes = spec.generate_rear_grille_hole_centers()
    grille_radius = spec.REAR_GRILLE_HOLE_DIAMETER_MM * 0.5
    grille_plane = _plane_xz(spec.TERMINAL_DEPTH_MM + 0.10)
    grille_cylinders = [
        grille_plane
        * Pos(hole_x, hole_z, 0.0)
        * Cylinder(grille_radius, rear_cut_depth, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for hole_x, hole_z in grille_holes
    ]
    return shell - Compound(children=grille_cylinders)


def build_top_shell_mjf() -> Shape:
    """Build OWO-V3-SHL-001-MJF (HP MJF PA12 EVT prototype shell, >= 0.80 mm walls, heat-set bosses)."""
    m = spec.MJF_SHELL_SPEC
    half_width = spec.TERMINAL_WIDTH_MM * 0.5
    inner_half_width = half_width - spec.SHELL_SIDE_WALL_THICKNESS_MM

    # 1. Identical ADR-0011 78.0 x 67.0 x 50.0 mm outer Pure 02 Cyberdeck Wedge envelope.
    outer_prism = _make_rounded_rect_prism_xy(
        -half_width,
        0.0,
        +half_width,
        spec.TERMINAL_DEPTH_MM,
        spec.EXTERIOR_CORNER_RADIUS_MM,
        spec.DIFFUSER_TOP_Z_MM,
        spec.TERMINAL_HEIGHT_MM,
    )
    wedge = _make_polygon_yz_symmetric_x(
        [
            (-1.0, spec.DIFFUSER_TOP_Z_MM - 1.0),
            (spec.TERMINAL_DEPTH_MM + 1.0, spec.DIFFUSER_TOP_Z_MM - 1.0),
            (spec.TERMINAL_DEPTH_MM + 1.0, spec.TERMINAL_HEIGHT_MM + 0.5),
            (spec.DISPLAY_RAMP_RUN_MM, spec.TERMINAL_HEIGHT_MM),
            (0.0, spec.FRONT_DOCK_WALL_HEIGHT_MM),
            (-1.0, spec.FRONT_DOCK_WALL_HEIGHT_MM),
        ],
        spec.TERMINAL_WIDTH_MM + 4.0,
    )
    shell = outer_prism & wedge

    # 2. Hollow interior cavity shifted rearward to accommodate thickened 0.85 mm magnet skin + MJF clearance.
    z_offset_ramp = spec.RAMP_NORMAL_WALL_THICKNESS_MM / math.cos(spec.DISPLAY_RAMP_ANGLE_RAD)
    y_knee_front = (
        spec.FRONT_KEEPER_BAY_CEILING_Z_MM - (spec.FRONT_DOCK_WALL_HEIGHT_MM - z_offset_ramp)
    ) / math.tan(spec.DISPLAY_RAMP_ANGLE_RAD)
    y_knee_top = (
        spec.SHELL_INNER_CEILING_Z_MM - (spec.FRONT_DOCK_WALL_HEIGHT_MM - z_offset_ramp)
    ) / math.tan(spec.DISPLAY_RAMP_ANGLE_RAD)
    cavity_y_front = m["magnet_channel_y_max_mm"]

    cavity = _make_polygon_yz_symmetric_x(
        [
            (cavity_y_front, spec.DIFFUSER_TOP_Z_MM - 1.0),
            (spec.REAR_INNER_WEB_Y_MM, spec.DIFFUSER_TOP_Z_MM - 1.0),
            (spec.REAR_INNER_WEB_Y_MM, spec.SHELL_INNER_CEILING_Z_MM),
            (y_knee_top, spec.SHELL_INNER_CEILING_Z_MM),
            (y_knee_front, spec.FRONT_KEEPER_BAY_CEILING_Z_MM),
            (cavity_y_front, spec.FRONT_KEEPER_BAY_CEILING_Z_MM),
        ],
        2.0 * inner_half_width,
    )
    cavity = _bevel_and_fillet_cavity_corners(
        cavity, inner_half_width, cavity_y_front, label="MJF cavity"
    )
    shell = shell - cavity

    # 2a. Lower PCB-zone front relief (Z <= 9.10 mm, strictly below H1/H2 boss base & Z=10.80..18.80 mm magnets)
    # clears nominal (Y=4.68 mm) and worst-case +0.16 mm FR-4 PCBs while keeping 3.28 mm front dock wall (#177).
    pcb_lower_relief = _make_rounded_rect_prism_xy(
        -inner_half_width,
        m["pcb_lower_cavity_y_front_mm"],
        +inner_half_width,
        cavity_y_front + 5.00,
        spec.CAVITY_FRONT_CORNER_FILLET_MM,
        spec.DIFFUSER_TOP_Z_MM - 1.0,
        m["pcb_lower_cavity_z_max_mm"],
    )
    shell = shell - pcb_lower_relief

    # 2b. +X vertical speaker wire-exit relief channel.
    wire_channel = _make_rounded_rect_prism_xy(
        inner_half_width - 5.00,
        spec.SPEAKER_WIRE_CHANNEL_Y_MIN_MM,
        spec.SPEAKER_WIRE_CHANNEL_X_MAX_MM,
        spec.SPEAKER_WIRE_CHANNEL_Y_MAX_MM,
        spec.SPEAKER_WIRE_CHANNEL_CORNER_RADIUS_MM,
        spec.DIFFUSER_TOP_Z_MM - 1.0,
        spec.SPEAKER_WIRE_CHANNEL_Z_MAX_MM,
    )
    shell = shell - wire_channel

    # 2c. Speaker ceiling retention ribs with +0.18 mm MJF Y clearance.
    retention_ribs = [
        _make_rounded_rect_prism_xy(
            x_min,
            spec.SPEAKER_RETENTION_RIB_Y_MIN_MM,
            x_max,
            m["speaker_retention_rib_y_max_mm"],
            spec.SPEAKER_RETENTION_RIB_CORNER_RADIUS_MM,
            spec.SPEAKER_RETENTION_RIB_Z_MIN_MM,
            spec.SHELL_INNER_CEILING_Z_MM + 0.50,
        )
        for x_min, x_max in spec.SPEAKER_RETENTION_RIB_X_SPANS_MM
    ]
    shell = shell + Compound(children=retention_ribs)

    # 3. Thickened corner-webbed H1/H2 bosses for M2.5 brass heat-set inserts (Z >= 9.10 mm, OD 6.40 mm, pilot Ø4.00 mm).
    h1_h2_coords = spec.PCB_MOUNTING_HOLES_WORLD_XY_MM[:2]
    h1_boss_radius = m["m25_boss_od_mm"] * 0.5
    h1_boss_raw_top_z = spec.boss_ramp_trim_z_at_y(h1_h2_coords[0][1] + h1_boss_radius) + 2.0

    ramp_trim = _make_ramp_trim_cutter()
    for hole_x, hole_y in h1_h2_coords:
        boss = _make_webbed_h1_h2_boss(
            hole_x_mm=hole_x,
            hole_y_mm=hole_y,
            boss_radius_mm=h1_boss_radius,
            wall_tie_radius_mm=spec.SHELL_INTERNAL_WALL_TIE_FILLET_MM,
            inner_half_width_mm=inner_half_width,
            cavity_y_front_mm=cavity_y_front,
            z_min_mm=spec.SHELL_M25_BOSS_Z_MIN_MM,
            z_max_mm=h1_boss_raw_top_z,
        )
        shell = shell + (boss - ramp_trim)

    shell = shell - _make_cylinders_z_compound(
        h1_h2_coords,
        m["m25_heatset_pilot_mm"] * 0.5,
        spec.SHELL_M25_BOSS_Z_MIN_MM - 0.10,
        spec.SHELL_M25_BOSS_Z_MIN_MM + m["m25_pilot_depth_mm"],
    )

    # 4. Rear corner M1.4 PA12 thread-forming pilots (beveled corner provides >= 0.995 mm wall) + widened dowel slip bores.
    shell = shell - _make_cylinders_z_compound(
        spec.REAR_CORNER_SCREW_XY_MM,
        m["rear_corner_pilot_mm"] * 0.5,
        spec.DIFFUSER_TOP_Z_MM - 0.10,
        spec.DIFFUSER_TOP_Z_MM + spec.REAR_CORNER_DRILL_DEPTH_MM,
    )
    shell = shell - _make_cylinders_z_compound(
        spec.SHELL_TO_BASE_DOWEL_XY_MM,
        m["dowel_bore_diameter_mm"] * 0.5,
        spec.DIFFUSER_TOP_Z_MM - 0.10,
        spec.DIFFUSER_TOP_Z_MM + spec.SHELL_TO_BASE_DOWEL_SHELL_BORE_DEPTH_MM,
    )

    # 5. MJF front dock recess (+0.18 mm/side, +0.16 mm axial), rounded pogo cutout, 0.85 mm magnet skins, M2 heat-set bosses.
    shell = shell - _make_front_notched_recess_cutter(
        recess_width_mm=m["dock_recess_width_mm"],
        notch_half_width_mm=m["dock_recess_pogo_notch_half_width_mm"],
        z_min=m["dock_recess_z_min_mm"],
        z_notch=m["dock_recess_pogo_notch_z_min_mm"],
        z_max=m["dock_recess_z_max_mm"],
        depth_mm=m["dock_recess_depth_mm"],
    )

    shell = shell - _make_rounded_pogo_cutout_cutter(
        width_mm=m["pogo_cutout_width_mm"],
        z_min_mm=m["pogo_cutout_z_min_mm"],
        z_max_mm=m["pogo_cutout_z_max_mm"],
        y_end_mm=cavity_y_front + 0.50,
    )

    mag_half_w = m["magnet_channel_width_mm"] * 0.5
    dogbone_r = m["magnet_channel_dogbone_radius_mm"]
    dogbone_cy = m["magnet_channel_y_min_mm"] + dogbone_r
    dogbone_w = 2.0 * (m["magnet_channel_dogbone_half_flat_x_mm"] + dogbone_r)
    mag_cut_z_min = spec.DIFFUSER_TOP_Z_MM - 0.10
    mag_cut_h = m["magnet_channel_top_z_mm"] - mag_cut_z_min
    mag_cutters: list[Shape] = []
    for side_sign in (-1.0, +1.0):
        mag_cx = side_sign * spec.MAGNET_X_OFFSET_MM
        main_ch = _make_rounded_rect_prism_xy(
            mag_cx - mag_half_w,
            m["magnet_channel_y_min_mm"],
            mag_cx + mag_half_w,
            cavity_y_front + 1.00,
            m["magnet_channel_corner_radius_mm"],
            mag_cut_z_min,
            m["magnet_channel_top_z_mm"],
        )
        with BuildSketch(Plane.XY.offset(mag_cut_z_min)) as db_sketch:
            with Locations((mag_cx, dogbone_cy)):
                SlotOverall(dogbone_w, 2.0 * dogbone_r)
        mag_cutters.append(main_ch + extrude(db_sketch.sketch, amount=mag_cut_h))
    shell = shell - Compound(children=mag_cutters)

    keeper_boss_bottom_z = m["keeper_boss_bottom_z_mm"]
    keeper_screw_y = m["keeper_screw_y_mm"]
    keeper_boss_raw_top_z = (
        spec.boss_ramp_trim_z_at_y(keeper_screw_y + m["m2_keeper_boss_od_mm"] * 0.5) + 2.0
    )
    keeper_centers = tuple((kx, keeper_screw_y) for kx in spec.KEEPER_SCREW_X_COORDS_MM)
    keeper_bosses = _make_cylinders_z_compound(
        keeper_centers,
        m["m2_keeper_boss_od_mm"] * 0.5,
        keeper_boss_bottom_z,
        keeper_boss_raw_top_z,
    ) - ramp_trim
    shell = shell + keeper_bosses
    shell = shell - _make_cylinders_z_compound(
        keeper_centers,
        m["m2_heatset_pilot_mm"] * 0.5,
        keeper_boss_bottom_z - 0.10,
        keeper_boss_bottom_z + m["m2_keeper_pilot_depth_mm"],
    )

    # 6. 6x horizontal flank ribs.
    rib_cutters: list[Shape] = []
    for side_sign in (-1.0, +1.0):
        plane_x = side_sign * (half_width + 0.10)
        with BuildSketch(_plane_yz(plane_x)) as sketch_ribs:
            for rib_z in spec.FLANK_RIB_Z_LEVELS_MM:
                y_front, y_back = spec.compute_flank_rib_y_span(rib_z)
                with Locations((0.5 * (y_front + y_back), rib_z)):
                    SlotOverall(y_back - y_front, spec.FLANK_RIB_HEIGHT_MM)
        cut_amount = -side_sign * (spec.FLANK_RIB_DEPTH_MM + 0.10)
        rib_cutters.append(extrude(sketch_ribs.sketch, amount=cut_amount))
    shell = shell - Compound(children=rib_cutters)

    # 7. Path B stepped AMOLED pocket + FPC slot with +0.18 mm/side MJF clearance.
    ramp_plane = _plane_ramp()
    ramp_cut_specs = (
        (
            m["display_outer_pocket_width_mm"],
            m["display_outer_pocket_height_mm"],
            spec.DISPLAY_OUTER_POCKET_CORNER_RADIUS_MM,
            0.0,
            0.0,
            spec.DISPLAY_OUTER_POCKET_DEPTH_MM,
        ),
        (
            m["display_inner_cradle_width_mm"],
            m["display_inner_cradle_height_mm"],
            spec.DISPLAY_OUTER_POCKET_CORNER_RADIUS_MM,
            0.0,
            0.0,
            spec.DISPLAY_INNER_CRADLE_DEPTH_MM,
        ),
        (
            m["display_fpc_slot_width_mm"],
            m["display_fpc_slot_height_mm"],
            spec.DISPLAY_FPC_SLOT_CORNER_RADIUS_MM,
            spec.DISPLAY_FPC_SLOT_X_OFFSET_MM,
            spec.DISPLAY_FPC_SLOT_SLOPE_OFFSET_MM,
            spec.RAMP_NORMAL_WALL_THICKNESS_MM + 2.0,
        ),
    )
    ramp_cutters: list[Shape] = []
    for width_mm, height_mm, radius_mm, x_mm, slope_y_mm, depth_mm in ramp_cut_specs:
        with BuildSketch(ramp_plane.offset(0.20)) as sketch_pocket:
            with Locations((x_mm, slope_y_mm)):
                RectangleRounded(width_mm, height_mm, radius_mm)
        ramp_cutters.append(extrude(sketch_pocket.sketch, amount=-(depth_mm + 0.20)))
    shell = shell - Compound(children=ramp_cutters)

    # 8. Rear wall: widened USB-C arches + depowder-safe micro-dot grille (>= 0.85 mm ligament).
    rear_cut_depth = spec.REAR_LOCAL_WEB_THICKNESS_MM + 1.60
    usbc_cutters = [
        _make_bottom_open_arch_cutter(
            port_x,
            m["rear_usbc_portal_width_mm"],
            spec.DIFFUSER_TOP_Z_MM - 0.10,
            m["rear_usbc_portal_top_z_mm"],
            spec.REAR_USBC_PORTAL_TOP_RADIUS_MM,
            spec.TERMINAL_DEPTH_MM + 0.10,
            rear_cut_depth,
        )
        for port_x in spec.REAR_USBC_X_OFFSETS_MM
    ]
    shell = shell - Compound(children=usbc_cutters)

    mjf_grille_holes = spec.generate_rear_grille_hole_centers(pitch_x_mm=m["rear_grille_hex_pitch_mm"])
    grille_radius = m["rear_grille_hole_diameter_mm"] * 0.5
    grille_plane = _plane_xz(spec.TERMINAL_DEPTH_MM + 0.10)
    grille_cylinders = [
        grille_plane
        * Pos(hole_x, hole_z, 0.0)
        * Cylinder(grille_radius, rear_cut_depth, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for hole_x, hole_z in mjf_grille_holes
    ]
    return shell - Compound(children=grille_cylinders)


def build_brass_base() -> Shape:
    """Build OWO-V3-BAS-001 (Pure 2-Setup CNC C36000 Satin-Brass Weighted Base)."""
    half_width = spec.TERMINAL_WIDTH_MM * 0.5

    # 1. Exterior satin-brass skirt (78.0 x 67.0 mm, Z = 1.00..4.50 mm).
    base = _make_rounded_rect_prism_xy(
        -half_width,
        0.0,
        +half_width,
        spec.TERMINAL_DEPTH_MM,
        spec.EXTERIOR_CORNER_RADIUS_MM,
        spec.BRASS_SKIRT_BOTTOM_Z_MM,
        spec.BRASS_SKIRT_TOP_Z_MM,
    )

    # 2. Underside recessed silicone foot pocket (70.40 x 59.40 mm, Z = 1.00..1.59 mm).
    foot_half_width = spec.SILICONE_FOOT_POCKET_WIDTH_MM * 0.5
    foot_half_depth = spec.SILICONE_FOOT_POCKET_DEPTH_Y_MM * 0.5
    base = base - _make_rounded_rect_prism_xy(
        -foot_half_width,
        spec.TERMINAL_CENTER_Y_MM - foot_half_depth,
        +foot_half_width,
        spec.TERMINAL_CENTER_Y_MM + foot_half_depth,
        1.20,
        spec.BRASS_SKIRT_BOTTOM_Z_MM - 0.10,
        spec.BRASS_SKIRT_BOTTOM_Z_MM + spec.SILICONE_FOOT_POCKET_DEPTH_MM,
    )

    # 3. Positive 0.50 mm Diffuser Rim centering lip (69.30 x 58.30 mm -> 0.15 mm/side CTE slip).
    lip_half_width = spec.BRASS_DIFFUSER_LIP_WIDTH_MM * 0.5
    base = base + _make_rounded_rect_prism_xy(
        -lip_half_width,
        spec.BRASS_DIFFUSER_LIP_Y_MIN_MM,
        +lip_half_width,
        spec.BRASS_DIFFUSER_LIP_Y_MAX_MM,
        spec.DIFFUSER_INNER_CORNER_RADIUS_MM,
        spec.BRASS_SKIRT_TOP_Z_MM,
        spec.BRASS_SKIRT_TOP_Z_MM + spec.BRASS_DIFFUSER_LIP_HEIGHT_MM,
    )

    # 4. Internal ballast block lowered to Z = 5.20 mm.
    ballast_half_width = spec.BRASS_BALLAST_WIDTH_MM * 0.5
    base = base + _make_rounded_rect_prism_xy(
        -ballast_half_width,
        spec.BRASS_BALLAST_Y_MIN_MM,
        +ballast_half_width,
        spec.BRASS_BALLAST_Y_MAX_MM,
        1.20,
        spec.BRASS_SKIRT_TOP_Z_MM,
        spec.BRASS_BALLAST_TOP_Z_MM,
    )

    # 5. Split left/right open-top rear USB-C U-cradles (0 foil walls, open D5 channel).
    cradle_blocks = [
        _make_box_bounds(
            port_x - spec.BRASS_USBC_CRADLE_OUTER_HALF_W_MM,
            spec.BRASS_USBC_CRADLE_Y_MIN_MM,
            spec.BRASS_SKIRT_TOP_Z_MM,
            port_x + spec.BRASS_USBC_CRADLE_OUTER_HALF_W_MM,
            spec.BRASS_USBC_CRADLE_Y_MAX_MM,
            spec.BRASS_USBC_CRADLE_TOP_Z_MM,
        )
        for port_x in spec.REAR_USBC_X_OFFSETS_MM
    ]
    base = base + Compound(children=cradle_blocks)

    channel_half_width = spec.REAR_USBC_PORTAL_WIDTH_MM * 0.5
    cradle_channels = [
        _make_box_bounds(
            port_x - channel_half_width,
            spec.BRASS_USBC_CRADLE_Y_MIN_MM - 0.50,
            spec.BRASS_USBC_CRADLE_FLOOR_Z_MM,
            port_x + channel_half_width,
            spec.BRASS_USBC_CRADLE_Y_MAX_MM + 0.50,
            spec.BRASS_USBC_CRADLE_TOP_Z_MM + 0.50,
        )
        for port_x in spec.REAR_USBC_X_OFFSETS_MM
    ]
    base = base - Compound(children=cradle_channels)

    # 6. Mandatory relief pockets: -X ESP32-S3 RF window (Z=3.50) & front 5-pin 829 tail pocket (Z=4.20).
    rf_pocket = _make_rounded_rect_prism_xy(
        spec.BRASS_RF_POCKET_X_MIN_MM,
        spec.BRASS_RF_POCKET_Y_MIN_MM,
        spec.BRASS_RF_POCKET_X_MAX_MM,
        spec.BRASS_RF_POCKET_Y_MAX_MM,
        2.00,
        spec.BRASS_RF_POCKET_FLOOR_Z_MM,
        spec.BRASS_BALLAST_TOP_Z_MM + 0.20,
    )
    pogo_relief_half_width = spec.BRASS_POGO_POCKET_WIDTH_MM * 0.5
    pogo_pocket = _make_rounded_rect_prism_xy(
        -pogo_relief_half_width,
        spec.BRASS_POGO_POCKET_Y_MIN_MM,
        +pogo_relief_half_width,
        spec.BRASS_POGO_POCKET_Y_MAX_MM,
        2.00,
        spec.BRASS_POGO_POCKET_FLOOR_Z_MM,
        spec.BRASS_BALLAST_TOP_Z_MM + 0.20,
    )
    base = base - Compound(children=[rf_pocket, pogo_pocket])

    # 7. 4x PCB standoffs (Z=7.30) + 2x solid front-edge PCB datum pads (>=1.20 mm thick).
    base = base + _make_cylinders_z_compound(
        spec.PCB_MOUNTING_HOLES_WORLD_XY_MM,
        spec.PCB_STANDOFF_OD_MM * 0.5,
        spec.BRASS_SKIRT_TOP_Z_MM,
        spec.PCB_Z_BOTTOM_MM,
    )
    stop_half_w = spec.PCB_FRONT_DATUM_STOP_WIDTH_MM * 0.5
    stop_half_t = spec.PCB_FRONT_DATUM_STOP_THICKNESS_MM * 0.5
    datum_stops = [
        _make_rounded_rect_prism_xy(
            stop_x - stop_half_w,
            stop_y - stop_half_t,
            stop_x + stop_half_w,
            stop_y + stop_half_t,
            spec.PCB_FRONT_DATUM_STOP_CORNER_RADIUS_MM,
            spec.BRASS_SKIRT_TOP_Z_MM,
            spec.BRASS_SKIRT_TOP_Z_MM + spec.PCB_FRONT_DATUM_STOP_HEIGHT_MM,
        )
        for stop_x, stop_y in spec.PCB_FRONT_DATUM_STOP_XY_MM
    ]
    z_stop_pads = [
        _make_rounded_rect_prism_xy(
            x0,
            y0,
            x1,
            y1,
            spec.BRASS_Z_STOP_CORNER_RADIUS_MM,
            spec.BRASS_SKIRT_TOP_Z_MM,
            spec.DIFFUSER_TOP_Z_MM,
        )
        for x0, y0, x1, y1 in spec.BRASS_Z_STOP_PADS_XY_BOUNDS_MM
    ]
    base = base + Compound(children=[*datum_stops, *z_stop_pads])

    # 8. Fastener holes, flat CBOREs & 2x blind reamed press-fit bores for COTS ISO 2338 steel dowel pins.
    h1_h2_coords = spec.PCB_MOUNTING_HOLES_WORLD_XY_MM[:2]
    h3_h4_coords = spec.PCB_MOUNTING_HOLES_WORLD_XY_MM[2:]
    fastener_cuts = [
        _make_cylinders_z_compound(
            h1_h2_coords,
            spec.PCB_MOUNTING_HOLE_DRILL_MM * 0.5,
            spec.BASE_SCREW_SEAT_Z_MM - 0.10,
            spec.BASE_SCREW_SEAT_Z_MM + 7.00,
        ),
        _make_cylinders_z_compound(
            h1_h2_coords,
            2.50,
            spec.BASE_SCREW_SEAT_Z_MM - 0.10,
            spec.BASE_SCREW_SEAT_Z_MM + 1.70,
        ),
        _make_cylinders_z_compound(
            h3_h4_coords,
            spec.BRASS_H3_H4_TAP_DRILL_MM * 0.5,
            spec.PCB_Z_BOTTOM_MM - 4.50,
            spec.PCB_Z_BOTTOM_MM + 0.10,
        ),
        _make_cylinders_z_compound(
            spec.REAR_CORNER_SCREW_XY_MM,
            spec.REAR_CORNER_CLEARANCE_DRILL_MM * 0.5,
            spec.BRASS_SKIRT_BOTTOM_Z_MM - 0.10,
            spec.BRASS_SKIRT_BOTTOM_Z_MM + 4.50,
        ),
        _make_cylinders_z_compound(
            spec.REAR_CORNER_SCREW_XY_MM,
            spec.REAR_CORNER_CBORE_DIAMETER_MM * 0.5,
            spec.BRASS_SKIRT_BOTTOM_Z_MM - 0.10,
            spec.BRASS_SKIRT_BOTTOM_Z_MM + spec.REAR_CORNER_CBORE_DEPTH_MM,
        ),
        _make_cylinders_z_compound(
            spec.SHELL_TO_BASE_DOWEL_XY_MM,
            spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM * 0.5,
            spec.BRASS_SKIRT_TOP_Z_MM - spec.SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM,
            spec.BRASS_SKIRT_TOP_Z_MM + 0.10,
        ),
    ]
    return base - Compound(children=fastener_cuts)


def build_diffuser_rim() -> Shape:
    """Build OWO-V3-DIF-001 (Coplanar Smoky PC Diffuser Rim, Z = 4.50..6.65 mm w/ +0.05 mm axial float)."""
    outer_half_width = spec.DIFFUSER_OUTER_WIDTH_MM * 0.5
    inner_half_width = spec.DIFFUSER_INNER_WIDTH_MM * 0.5
    z_cut_min = spec.DIFFUSER_BOTTOM_Z_MM - 0.20
    z_cut_max = spec.DIFFUSER_BODY_TOP_Z_MM + 0.20

    rim = _make_rounded_rect_prism_xy(
        -outer_half_width,
        spec.DIFFUSER_INSET_MM,
        +outer_half_width,
        spec.TERMINAL_DEPTH_MM - spec.DIFFUSER_INSET_MM,
        spec.DIFFUSER_CORNER_RADIUS_MM,
        spec.DIFFUSER_BOTTOM_Z_MM,
        spec.DIFFUSER_BODY_TOP_Z_MM,
    )
    inner_cut = _make_rounded_rect_prism_xy(
        -inner_half_width,
        spec.DIFFUSER_INNER_Y_MIN_MM,
        +inner_half_width,
        spec.DIFFUSER_INNER_Y_MAX_MM,
        spec.DIFFUSER_INNER_CORNER_RADIUS_MM,
        z_cut_min,
        z_cut_max,
    )
    dowel_cut_radius = (spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM + 0.05) * 0.5
    dowel_cuts = _make_cylinders_z_compound(
        spec.SHELL_TO_BASE_DOWEL_XY_MM,
        dowel_cut_radius,
        z_cut_min,
        z_cut_max,
    )
    # Open inner corner U-relief from each front dowel into the inner cavity (eliminates <1.00 mm inner PC web).
    dowel_inner_reliefs = [
        _make_box_bounds(
            dowel_x if dowel_x < 0.0 else inner_half_width - 0.20,
            dowel_y - dowel_cut_radius,
            z_cut_min,
            -inner_half_width + 0.20 if dowel_x < 0.0 else dowel_x,
            spec.DIFFUSER_INNER_Y_MIN_MM + 0.20,
            z_cut_max,
        )
        for dowel_x, dowel_y in spec.SHELL_TO_BASE_DOWEL_XY_MM
    ]
    rear_screw_cuts = _make_cylinders_z_compound(
        spec.REAR_CORNER_SCREW_XY_MM,
        spec.REAR_CORNER_CLEARANCE_DRILL_MM * 0.5,
        z_cut_min,
        z_cut_max,
    )
    datum_pocket_half_w = spec.DIFFUSER_DATUM_POCKET_WIDTH_MM * 0.5
    datum_pocket_y_max = spec.DIFFUSER_INNER_Y_MIN_MM + spec.DIFFUSER_DATUM_POCKET_CORNER_RADIUS_MM + 0.20
    datum_pad_pockets = [
        _make_rounded_rect_prism_xy(
            stop_x - datum_pocket_half_w,
            spec.DIFFUSER_DATUM_POCKET_Y_MIN_MM,
            stop_x + datum_pocket_half_w,
            datum_pocket_y_max,
            spec.DIFFUSER_DATUM_POCKET_CORNER_RADIUS_MM,
            z_cut_min,
            z_cut_max,
        )
        for stop_x, _ in spec.PCB_FRONT_DATUM_STOP_XY_MM
    ]
    z_clr = spec.DIFFUSER_Z_STOP_RELIEF_CLEARANCE_MM
    z_rad = spec.DIFFUSER_Z_STOP_POCKET_CORNER_RADIUS_MM
    z_stop_pockets: list[Shape] = []
    for x0, y0, x1, y1 in spec.BRASS_Z_STOP_PADS_XY_BOUNDS_MM:
        if y1 <= spec.DIFFUSER_INNER_Y_MIN_MM + 1.0:
            z_stop_pockets.append(
                _make_rounded_rect_prism_xy(
                    x0 - z_clr,
                    y0 - z_clr,
                    x1 + z_clr,
                    spec.DIFFUSER_INNER_Y_MIN_MM + z_rad + 0.20,
                    z_rad,
                    z_cut_min,
                    z_cut_max,
                )
            )
        elif x0 < 0.0:
            z_stop_pockets.append(
                _make_rounded_rect_prism_xy(
                    x0 - z_clr,
                    y0 - z_clr,
                    -inner_half_width + z_rad + 0.20,
                    y1 + z_clr,
                    z_rad,
                    z_cut_min,
                    z_cut_max,
                )
            )
        else:
            z_stop_pockets.append(
                _make_rounded_rect_prism_xy(
                    inner_half_width - z_rad - 0.20,
                    y0 - z_clr,
                    x1 + z_clr,
                    y1 + z_clr,
                    z_rad,
                    z_cut_min,
                    z_cut_max,
                )
            )
    return rim - Compound(
        children=[inner_cut, dowel_cuts, *dowel_inner_reliefs, rear_screw_cuts, *datum_pad_pockets, *z_stop_pockets]
    )


def build_steel_keeper() -> Shape:
    """Build OWO-MAG-001 (1.00 mm Ni-Plated AISI 1018 Steel Bolted L-Flange Keeper w/ true R1.0 bend)."""
    y_front = spec.KEEPER_FRONT_Y_MM
    thickness_mm = spec.KEEPER_THICKNESS_MM
    inner_bend_radius_mm = spec.KEEPER_INNER_BEND_RADIUS_MM
    outer_bend_radius_mm = inner_bend_radius_mm + thickness_mm
    y_rear = y_front + spec.KEEPER_FLANGE_DEPTH_MM
    z_bottom = spec.KEEPER_BOTTOM_Z_MM
    z_top = spec.KEEPER_TOP_Z_MM
    inner_arc_diag_mm = inner_bend_radius_mm * (1.0 - math.sqrt(0.5))
    outer_arc_diag_mm = outer_bend_radius_mm * (1.0 - math.sqrt(0.5))

    with BuildSketch(_plane_yz(0.0)) as sketch_l:
        with BuildLine():
            Line((y_front, z_top), (y_front + thickness_mm, z_top))
            Line((y_front + thickness_mm, z_top), (y_front + thickness_mm, z_bottom + thickness_mm + inner_bend_radius_mm))
            ThreePointArc(
                (y_front + thickness_mm, z_bottom + thickness_mm + inner_bend_radius_mm),
                (y_front + thickness_mm + inner_arc_diag_mm, z_bottom + thickness_mm + inner_arc_diag_mm),
                (y_front + thickness_mm + inner_bend_radius_mm, z_bottom + thickness_mm),
            )
            Line((y_front + thickness_mm + inner_bend_radius_mm, z_bottom + thickness_mm), (y_rear, z_bottom + thickness_mm))
            Line((y_rear, z_bottom + thickness_mm), (y_rear, z_bottom))
            Line((y_rear, z_bottom), (y_front + outer_bend_radius_mm, z_bottom))
            ThreePointArc(
                (y_front + outer_bend_radius_mm, z_bottom),
                (y_front + outer_arc_diag_mm, z_bottom + outer_arc_diag_mm),
                (y_front, z_bottom + outer_bend_radius_mm),
            )
            Line((y_front, z_bottom + outer_bend_radius_mm), (y_front, z_top))
        make_face()
    keeper = extrude(sketch_l.sketch, amount=spec.KEEPER_WIDTH_MM * 0.5, both=True)

    notch_z_min = z_bottom - 0.50
    notch_z_max = z_bottom + spec.KEEPER_POGO_NOTCH_HEIGHT_MM
    notch_height = notch_z_max - notch_z_min
    notch_center_z = 0.5 * (notch_z_min + notch_z_max)
    notch_y_start = y_front - 1.00
    notch_y_depth = (y_rear + 1.00) - notch_y_start
    with BuildSketch(_plane_xz(notch_y_start)) as sketch_notch:
        with Locations((0.0, notch_center_z)):
            RectangleRounded(
                spec.KEEPER_POGO_NOTCH_WIDTH_MM,
                notch_height,
                spec.KEEPER_POGO_NOTCH_CORNER_RADIUS_MM,
            )
    notch_cutter = extrude(sketch_notch.sketch, amount=-notch_y_depth)
    hole_cuts = _make_cylinders_z_compound(
        tuple((keeper_x, spec.KEEPER_SCREW_Y_MM) for keeper_x in spec.KEEPER_SCREW_X_COORDS_MM),
        spec.KEEPER_SCREW_CLEARANCE_DRILL_MM * 0.5,
        z_bottom - 0.50,
        z_bottom + thickness_mm + 0.50,
    )
    return keeper - Compound(children=[notch_cutter, hole_cuts])


def build_dock_test_coupon() -> Shape:
    """Build OWO-V3-COUPON-001 (54.0 x 22.0 x 22.0 mm Gate 1 #22 bench coupon fitting production keeper)."""
    coupon = spec.DOCK_TEST_COUPON_SPEC
    half_width = coupon["width_mm"] * 0.5
    z_min = coupon["z_min_mm"]
    z_max = coupon["z_max_mm"]
    wall_thickness = coupon["wall_thickness_mm"]

    block = _make_box_bounds(-half_width, 0.0, z_min, +half_width, coupon["depth_mm"], z_max)
    rear_bay = _make_box_bounds(
        -(half_width - wall_thickness),
        spec.MAGNET_CHANNEL_Y_MAX_MM,
        z_min - 0.20,
        +(half_width - wall_thickness),
        coupon["depth_mm"] + 1.00,
        spec.FRONT_KEEPER_BAY_CEILING_Z_MM,
    )
    coupon_solid = block - rear_bay
    return _cut_front_dock_features(
        coupon_solid,
        base_z_mm=z_min,
        keeper_boss_top_z_mm=spec.FRONT_KEEPER_BAY_CEILING_Z_MM + 0.50,
        trim_keeper_bosses_to_ramp=False,
    )


def build_dock_test_coupon_mjf() -> Shape:
    """Build OWO-V3-COUPON-001-MJF (HP MJF PA12 / 0.12 mm FDM Gate 1 #22 bench coupon, >= 0.80 mm skin & M2 heat-set)."""
    coupon = spec.DOCK_TEST_COUPON_SPEC
    m = spec.MJF_SHELL_SPEC
    half_width = coupon["width_mm"] * 0.5
    z_min = coupon["z_min_mm"]
    z_max = coupon["z_max_mm"]
    wall_thickness = coupon["wall_thickness_mm"]

    block = _make_box_bounds(-half_width, 0.0, z_min, +half_width, coupon["depth_mm"], z_max)
    rear_bay = _make_box_bounds(
        -(half_width - wall_thickness),
        m["magnet_channel_y_max_mm"],
        z_min - 0.20,
        +(half_width - wall_thickness),
        coupon["depth_mm"] + 1.00,
        spec.FRONT_KEEPER_BAY_CEILING_Z_MM,
    )
    coupon_solid = block - rear_bay

    coupon_solid = coupon_solid - _make_front_notched_recess_cutter(
        recess_width_mm=m["dock_recess_width_mm"],
        notch_half_width_mm=m["dock_recess_pogo_notch_half_width_mm"],
        z_min=m["dock_recess_z_min_mm"],
        z_notch=m["dock_recess_pogo_notch_z_min_mm"],
        z_max=m["dock_recess_z_max_mm"],
        depth_mm=m["dock_recess_depth_mm"],
    )
    coupon_solid = coupon_solid - _make_rounded_pogo_cutout_cutter(
        width_mm=m["pogo_cutout_width_mm"],
        z_min_mm=m["pogo_cutout_z_min_mm"],
        z_max_mm=m["pogo_cutout_z_max_mm"],
        y_end_mm=m["magnet_channel_y_max_mm"] + 0.50,
    )

    mag_half_w = m["magnet_channel_width_mm"] * 0.5
    dogbone_r = m["magnet_channel_dogbone_radius_mm"]
    dogbone_cy = m["magnet_channel_y_min_mm"] + dogbone_r
    dogbone_w = 2.0 * (m["magnet_channel_dogbone_half_flat_x_mm"] + dogbone_r)
    mag_cut_z_min = z_min - 0.10
    mag_cut_h = m["magnet_channel_top_z_mm"] - mag_cut_z_min
    mag_cutters: list[Shape] = []
    for side_sign in (-1.0, +1.0):
        mag_cx = side_sign * spec.MAGNET_X_OFFSET_MM
        main_ch = _make_rounded_rect_prism_xy(
            mag_cx - mag_half_w,
            m["magnet_channel_y_min_mm"],
            mag_cx + mag_half_w,
            m["magnet_channel_y_max_mm"] + 1.00,
            m["magnet_channel_corner_radius_mm"],
            mag_cut_z_min,
            m["magnet_channel_top_z_mm"],
        )
        with BuildSketch(Plane.XY.offset(mag_cut_z_min)) as db_sketch:
            with Locations((mag_cx, dogbone_cy)):
                SlotOverall(dogbone_w, 2.0 * dogbone_r)
        mag_cutters.append(main_ch + extrude(db_sketch.sketch, amount=mag_cut_h))
    coupon_solid = coupon_solid - Compound(children=mag_cutters)

    keeper_boss_bottom_z = m["keeper_boss_bottom_z_mm"]
    keeper_screw_y = m["keeper_screw_y_mm"]
    keeper_centers = tuple((kx, keeper_screw_y) for kx in spec.KEEPER_SCREW_X_COORDS_MM)
    coupon_solid = coupon_solid + _make_cylinders_z_compound(
        keeper_centers,
        m["m2_keeper_boss_od_mm"] * 0.5,
        keeper_boss_bottom_z,
        spec.FRONT_KEEPER_BAY_CEILING_Z_MM + 0.50,
    )
    coupon_solid = coupon_solid - _make_cylinders_z_compound(
        keeper_centers,
        m["m2_heatset_pilot_mm"] * 0.5,
        keeper_boss_bottom_z - 0.10,
        keeper_boss_bottom_z + m["m2_keeper_pilot_depth_mm"],
    )
    return coupon_solid


def _export_cover_glass_and_cots_templates(pcbway_dir: pathlib.Path) -> list[pathlib.Path]:
    """Export OWO-V3-GLS-001 bezel mask DXF/SVG and Terminal COTS knife/laser-cut DXF templates (#176)."""
    glass_dir = pcbway_dir / "07-cover-glass"
    glass_dxf = glass_dir / "OWO-V3-GLS-001-bezel-mask.dxf"
    glass_svg = glass_dir / "OWO-V3-GLS-001-bezel-mask.svg"
    cots_cut_templates.export_cover_glass_bezel_mask_dxf(
        glass_dxf,
        glass_width_mm=spec.DISPLAY_COVER_GLASS_WIDTH_MM,
        glass_height_mm=spec.DISPLAY_COVER_GLASS_HEIGHT_MM,
        glass_corner_radius_mm=spec.DISPLAY_COVER_GLASS_CORNER_RADIUS_MM,
        vhb_inner_width_mm=spec.DISPLAY_INNER_CRADLE_WIDTH_MM,
        vhb_inner_height_mm=spec.DISPLAY_INNER_CRADLE_HEIGHT_MM,
    )
    cots_cut_templates.export_cover_glass_bezel_mask_svg(
        glass_svg,
        glass_width_mm=spec.DISPLAY_COVER_GLASS_WIDTH_MM,
        glass_height_mm=spec.DISPLAY_COVER_GLASS_HEIGHT_MM,
        glass_corner_radius_mm=spec.DISPLAY_COVER_GLASS_CORNER_RADIUS_MM,
    )
    cots_dir = pcbway_dir / "08-cots-cut-templates"
    exported = [glass_dxf, glass_svg]
    for dxf_file, exporter in (
        (cots_dir / "OWO-V3-FOOT-001-silicone-foot.dxf", cots_cut_templates.export_terminal_silicone_foot_dxf),
        (cots_dir / "OWO-V3-PORON-AMOLED-001.dxf", cots_cut_templates.export_terminal_poron_amoled_dxf),
        (
            cots_dir / "OWO-V3-PORON-SPK-PRELOAD-001.dxf",
            cots_cut_templates.export_terminal_poron_speaker_preload_dxf,
        ),
        (cots_dir / "OWO-V3-VHB-AMOLED-001.dxf", cots_cut_templates.export_terminal_vhb_amoled_dxf),
    ):
        exporter(dxf_file)
        exported.append(dxf_file)
    return exported


def build_cover_glass() -> Shape:
    """Build Path B custom optical cover glass OWO-V3-GLS-001 (53.56 x 40.72 x 0.55 mm, R0.75 corners)."""
    with BuildSketch(Plane.XY) as sk:
        RectangleRounded(
            spec.DISPLAY_COVER_GLASS_WIDTH_MM,
            spec.DISPLAY_COVER_GLASS_HEIGHT_MM,
            spec.DISPLAY_COVER_GLASS_CORNER_RADIUS_MM,
        )
    return extrude(sk.sketch, amount=spec.DISPLAY_COVER_GLASS_THICKNESS_MM)


def build_all_parts() -> dict[str, dict[str, Any]]:
    """Build all 5 OwO Terminal S1-Audio V3 B-Rep components and return structured part metadata."""
    parts: dict[str, dict[str, Any]] = {
        "OWO-V3-SHL-001": {
            "part_number": "OWO-V3-SHL-001",
            "name": "CNC_Aluminum_Top_Shell",
            "folder": "02-cnc-aluminum-shell",
            "material": "6061-T6 Aluminum (Bead Blast #120 + Type II Matte Black Anodize)",
            "density_key": "6061-T6_ALUMINUM",
            "shape": build_top_shell(),
        },
        "OWO-V3-BAS-001": {
            "part_number": "OWO-V3-BAS-001",
            "name": "CNC_Brass_Weighted_Base",
            "folder": "03-cnc-weighted-base",
            "material": "C36000 Free-Machining Brass (Bead Blast #120 + Matte Clear Lacquer)",
            "density_key": "C36000_BRASS",
            "shape": build_brass_base(),
        },
        "OWO-V3-DIF-001": {
            "part_number": "OWO-V3-DIF-001",
            "name": "Smoky_Polycarbonate_Diffuser_Rim",
            "folder": "04-diffuser-rim",
            "material": "Smoky-Grey Translucent Polycarbonate (#220 Matte Bead Frost, NO gloss polish)",
            "density_key": "POLYCARBONATE",
            "shape": build_diffuser_rim(),
        },
        "OWO-MAG-001": {
            "part_number": "OWO-MAG-001",
            "name": "Dock_1018_Steel_Bolted_L_Flange_Keeper",
            "folder": "05-steel-keeper",
            "material": "AISI 1018 Cold-Rolled Steel (1.00 mm Laser + R1.0 90 deg Bend + 5-10 um Electroless Ni)",
            "density_key": "AISI_1018_STEEL",
            "shape": build_steel_keeper(),
        },
        "OWO-V3-COUPON-001": {
            "part_number": "OWO-V3-COUPON-001",
            "name": "OwO_Terminal_Dock_Test_Coupon",
            "folder": "06-dock-test-coupon",
            "material": "HP PA12 (MJF) or PLA/PETG (Gate 1 #22 ~$10 bench pull/pogo coupon)",
            "density_key": "HP_PA12_MJF",
            "shape": build_dock_test_coupon(),
        },
    }
    for part_number, info in parts.items():
        shape: Shape = info["shape"]
        solids = shape.solids()
        if len(solids) != 1 or not shape.is_valid:
            raise RuntimeError(
                f"{part_number} failed B-Rep validity gate: solids={len(solids)}, valid={shape.is_valid}"
            )
    return parts


# ---------------------------------------------------------------------------
# OpenCASCADE B-Rep Interference Checking & Metrics
# ---------------------------------------------------------------------------

def _extract_shape_metrics(shape: Shape, density_g_cm3: float) -> dict[str, Any]:
    """Compute bounding box (mm), volume (cm^3), surface area (cm^2), and mass (g) for a B-Rep shape."""
    bbox = shape.bounding_box()
    volume_cm3 = float(shape.volume) / 1000.0
    area_cm2 = float(shape.area) / 100.0
    mass_g = volume_cm3 * density_g_cm3
    return {
        "bbox_min_mm": [round(bbox.min.X, 3), round(bbox.min.Y, 3), round(bbox.min.Z, 3)],
        "bbox_max_mm": [round(bbox.max.X, 3), round(bbox.max.Y, 3), round(bbox.max.Z, 3)],
        "size_mm": [round(bbox.size.X, 3), round(bbox.size.Y, 3), round(bbox.size.Z, 3)],
        "volume_cm3": round(volume_cm3, 3),
        "area_cm2": round(area_cm2, 3),
        "mass_g": round(mass_g, 2),
    }


def _intersection_volume_mm3(shape_a: Shape, shape_b: Shape) -> float:
    """Return exact OpenCASCADE B-Rep boolean intersection volume in mm^3 (0.0 for disjoint or touching)."""
    bbox_a = shape_a.bounding_box()
    bbox_b = shape_b.bounding_box()
    if (
        bbox_a.max.X <= bbox_b.min.X + 1e-6
        or bbox_b.max.X <= bbox_a.min.X + 1e-6
        or bbox_a.max.Y <= bbox_b.min.Y + 1e-6
        or bbox_b.max.Y <= bbox_a.min.Y + 1e-6
        or bbox_a.max.Z <= bbox_b.min.Z + 1e-6
        or bbox_b.max.Z <= bbox_a.min.Z + 1e-6
    ):
        return 0.0
    overlap = shape_a & shape_b
    if overlap is None:
        return 0.0
    solids = overlap.solids() if hasattr(overlap, "solids") else []
    if not solids:
        return 0.0
    return float(sum(solid.volume for solid in solids))


def _make_n52_magnet_and_sweep(magnet_cx_mm: float, y_front_mm: float) -> tuple[Shape, Shape]:
    """Create a Ø8.0 x 3.0 mm N52 magnet cylinder and its full vertical -Z insertion sweep."""
    radius_mm = spec.MAGNET_DIAMETER_MM * 0.5
    magnet_plane = Plane(
        origin=(magnet_cx_mm, y_front_mm, spec.MAGNET_Z_CENTER_MM),
        x_dir=(1.0, 0.0, 0.0),
        z_dir=(0.0, 1.0, 0.0),
    )
    magnet = magnet_plane * Cylinder(
        radius=radius_mm,
        height=spec.MAGNET_THICKNESS_MM,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )
    sweep_stem = _make_box_bounds(
        magnet_cx_mm - radius_mm,
        y_front_mm,
        spec.DIFFUSER_TOP_Z_MM,
        magnet_cx_mm + radius_mm,
        y_front_mm + spec.MAGNET_THICKNESS_MM,
        spec.MAGNET_Z_CENTER_MM,
    )
    return magnet, (sweep_stem + magnet).clean()


def check_magnet_seating_and_sweep(shell_shape: Shape, label: str) -> None:
    """Verify 0.0000 mm^3 B-Rep clash for flush & DP420-bonded Ø8x3 N52 discs + vertical -Z sweep."""
    collisions: list[str] = []
    for side_label, side_sign in (("left", -1.0), ("right", +1.0)):
        magnet_cx = side_sign * spec.MAGNET_X_OFFSET_MM
        for pose_label, y_front in (
            ("flush", spec.MAGNET_CHANNEL_Y_MIN_MM),
            ("dp420_nominal", spec.MAGNET_CHANNEL_Y_MIN_MM + 0.06),
        ):
            magnet, sweep = _make_n52_magnet_and_sweep(magnet_cx, y_front)
            mag_vol = _intersection_volume_mm3(shell_shape, magnet)
            sweep_vol = _intersection_volume_mm3(shell_shape, sweep)
            if mag_vol > INTERFERENCE_VOLUME_TOLERANCE_MM3:
                collisions.append(f"{label}_{side_label}_{pose_label}_magnet={mag_vol:.4f}mm3")
            if sweep_vol > INTERFERENCE_VOLUME_TOLERANCE_MM3:
                collisions.append(f"{label}_{side_label}_{pose_label}_sweep={sweep_vol:.4f}mm3")
    if collisions:
        raise RuntimeError(f"Magnet seating/sweep B-Rep collision(s) in '{label}': {collisions}")


def check_brep_interferences(parts: list[dict[str, Any]], label: str) -> list[dict[str, Any]]:
    """Pairwise OpenCASCADE B-Rep .intersect() check; raises RuntimeError on any solid overlap."""
    pairs: list[dict[str, Any]] = []
    for index_a in range(len(parts)):
        for index_b in range(index_a + 1, len(parts)):
            part_a = parts[index_a]
            part_b = parts[index_b]
            overlap_volume_mm3 = _intersection_volume_mm3(part_a["shape"], part_b["shape"])
            if overlap_volume_mm3 > INTERFERENCE_VOLUME_TOLERANCE_MM3:
                pairs.append({
                    "entity_one": part_a["name"],
                    "entity_two": part_b["name"],
                    "volume_cm3": round(overlap_volume_mm3 / 1000.0, 6),
                })
    if pairs:
        raise RuntimeError(f"OpenCASCADE B-Rep interference check '{label}' found {len(pairs)} collision(s): {pairs}")
    return pairs


def validate_step_file(step_path: pathlib.Path, expected_solids: int = 1) -> None:
    """Verify an exported STEP file is non-empty and contains the expected MANIFOLD_SOLID_BREP count."""
    if expected_solids < 1:
        raise ValueError(f"expected_solids must be >= 1, got {expected_solids}")
    if not step_path.is_file() or step_path.stat().st_size == 0:
        raise RuntimeError(f"Exported STEP file missing or empty: {step_path}")
    step_text = step_path.read_text(encoding="utf-8", errors="replace")
    solid_count = step_text.count("MANIFOLD_SOLID_BREP")
    if solid_count != expected_solids:
        raise RuntimeError(
            f"Exported STEP file expected {expected_solids} MANIFOLD_SOLID_BREP solid(s), "
            f"found {solid_count}: {step_path}"
        )


# ---------------------------------------------------------------------------
# Automated 2D CNC Engineering Drawing PDF Generator (project_to_viewport -> SVG -> PDF)
# ---------------------------------------------------------------------------

def _project_view_svg_fragment(
    shape: Shape,
    view_direction: tuple[float, float, float],
    viewport_up: tuple[float, float, float],
    box_x: float,
    box_y: float,
    box_width: float,
    box_height: float,
    view_label: str,
    include_hidden: bool = True,
) -> str:
    """Project a B-Rep shape along pure direction view_direction (look_at origin) into an SVG box."""
    padding_mm = 4.5
    avail_width = box_width - 2.0 * padding_mm
    avail_height = box_height - 2.0 * padding_mm - 5.5
    if avail_width <= 0.0 or avail_height <= 0.0:
        raise ValueError(
            f"Drawing box too small for view '{view_label}': "
            f"avail={avail_width:.2f}x{avail_height:.2f} mm"
        )

    # Pure direction vector + look_at=(0,0,0) prevents center-of-mass tilt on asymmetric parts.
    visible, hidden = shape.project_to_viewport(
        view_direction, viewport_up=viewport_up, look_at=(0.0, 0.0, 0.0)
    )
    all_edges = list(visible) + (list(hidden) if include_hidden else [])
    if not all_edges:
        raise RuntimeError(f"View '{view_label}' produced zero projected edges")

    projected_bbox = Compound(children=all_edges).bounding_box()
    raw_width = max(projected_bbox.size.X, 1e-3)
    raw_height = max(projected_bbox.size.Y, 1e-3)
    estimated_scale = min(avail_width / raw_width, avail_height / raw_height)

    # Normalize stroke weight by zoom scale so every view prints at uniform ISO 0.26 / 0.13 mm width.
    visible_weight = 0.26 / estimated_scale
    hidden_weight = 0.13 / estimated_scale

    exporter = ExportSVG(unit=Unit.MM, scale=1.0, margin=0.0)
    exporter.add_layer("visible", line_color=(0.067, 0.067, 0.067), line_weight=visible_weight)
    exporter.add_layer(
        "hidden", line_color=(0.55, 0.55, 0.55), line_weight=hidden_weight, line_type=LineType.HIDDEN
    )
    exporter.add_shape(visible, layer="visible")
    if include_hidden and hidden:
        exporter.add_shape(hidden, layer="hidden")

    svg_buffer = io.BytesIO()
    exporter.write(svg_buffer)
    try:
        root = ET.fromstring(svg_buffer.getvalue().decode("utf-8"))
    except ET.ParseError as exc:
        raise RuntimeError(f"ExportSVG emitted malformed XML for view '{view_label}'") from exc

    raw_viewbox = root.attrib.get("viewBox")
    if not raw_viewbox:
        raise RuntimeError(f"ExportSVG output missing viewBox attribute for view '{view_label}'")
    viewbox_tokens = raw_viewbox.split()
    if len(viewbox_tokens) != 4:
        raise RuntimeError(f"Unexpected viewBox '{raw_viewbox}' for view '{view_label}'")
    viewbox_x, viewbox_y, viewbox_width, viewbox_height = (float(token) for token in viewbox_tokens)
    viewbox_width = max(viewbox_width, 1e-3)
    viewbox_height = max(viewbox_height, 1e-3)

    scale = min(avail_width / viewbox_width, avail_height / viewbox_height)
    draw_width = viewbox_width * scale
    draw_height = viewbox_height * scale
    draw_x = box_x + (box_width - draw_width) * 0.5
    draw_y = box_y + 2.5 + (avail_height - draw_height) * 0.5

    inner_chunks = [ET.tostring(child, encoding="unicode") for child in root]
    return (
        f'<rect x="{box_x:.2f}" y="{box_y:.2f}" width="{box_width:.2f}" height="{box_height:.2f}" '
        f'fill="#ffffff" stroke="#cbd5e1" stroke-width="0.25"/>'
        f'<svg x="{draw_x:.2f}" y="{draw_y:.2f}" width="{draw_width:.2f}" height="{draw_height:.2f}" '
        f'viewBox="{viewbox_x:.4f} {viewbox_y:.4f} {viewbox_width:.4f} {viewbox_height:.4f}" '
        f'preserveAspectRatio="xMidYMid meet">'
        f'{"".join(inner_chunks)}'
        f"</svg>"
        f'<text x="{box_x + 2.5:.2f}" y="{box_y + box_height - 2.0:.2f}" '
        f'font-family="Helvetica, Arial, sans-serif" font-size="2.7" font-weight="bold" fill="#1e293b">'
        f"{html.escape(view_label)} (SCALE {scale:.2f}:1)</text>"
    )


def _drawing_callouts_for_part(part_number: str, grille_count: int) -> dict[str, Any]:
    """Return spec-derived critical dimensions, tolerances, datums & orthographic view directions."""
    h1_x, h1_y = spec.PCB_MOUNTING_HOLES_WORLD_XY_MM[0]
    h3_x, h3_y = spec.PCB_MOUNTING_HOLES_WORLD_XY_MM[2]
    rear_screw_x, rear_screw_y = spec.REAR_CORNER_SCREW_XY_MM[0]
    dowel_x, dowel_y = spec.SHELL_TO_BASE_DOWEL_XY_MM[0]
    keeper_screw_x = abs(spec.KEEPER_SCREW_X_COORDS_MM[0])
    usbc_x = abs(spec.REAR_USBC_X_OFFSETS_MM[0])
    stackups = spec.compute_tolerance_stackups()

    if part_number == "OWO-V3-SHL-001":
        pogo_cutout_h = spec.POGO_CUTOUT_Z_MAX_MM - spec.POGO_CUTOUT_Z_MIN_MM
        amoled_floor = spec.RAMP_NORMAL_WALL_THICKNESS_MM - spec.DISPLAY_INNER_CRADLE_DEPTH_MM
        return {
            "title": "UPPER ENCLOSURE SHELL (S1-AUDIO V3)",
            "material_short": "6061-T6 Aluminum Billet",
            "finish_short": "#120-150 Bead Blast + Type II Matte Black Anodize",
            "general_tol": "ISO 2768-m",
            "views": [
                ("FRONT VIEW (-Y DOCK)", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), False),
                ("TOP VIEW (+Z RAMP)", (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), False),
                ("REAR VIEW (+Y GRILLE/USB-C)", (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), False),
                ("ISOMETRIC VIEW", (1.0, -1.0, 0.8), (0.0, 0.0, 1.0), False),
            ],
            "callouts": [
                f"ENVELOPE: {spec.TERMINAL_WIDTH_MM:.2f} x {spec.TERMINAL_DEPTH_MM:.2f} x {spec.TERMINAL_HEIGHT_MM - spec.DIFFUSER_TOP_Z_MM:.2f} mm (Z={spec.DIFFUSER_TOP_Z_MM:.2f}..{spec.TERMINAL_HEIGHT_MM:.2f})",
                f"RAMP: {spec.DISPLAY_RAMP_ANGLE_DEG:.1f} +/-0.1 deg | FRONT WALL: {spec.FRONT_DOCK_WALL_HEIGHT_MM:.2f} mm",
                f"DATUM A: Bottom Rim Z={spec.DIFFUSER_TOP_Z_MM:.2f} (Flat 0.03) | B: Y=0.00 | C: X=0.00",
                f"AMOLED T1: {spec.DISPLAY_OUTER_POCKET_WIDTH_MM:.2f}x{spec.DISPLAY_OUTER_POCKET_HEIGHT_MM:.2f}x{spec.DISPLAY_OUTER_POCKET_DEPTH_MM:.2f} +/-0.03 (R{spec.DISPLAY_OUTER_POCKET_CORNER_RADIUS_MM:.2f})",
                f"AMOLED T2: {spec.DISPLAY_INNER_CRADLE_WIDTH_MM:.2f}x{spec.DISPLAY_INNER_CRADLE_HEIGHT_MM:.2f}x{spec.DISPLAY_INNER_CRADLE_DEPTH_MM:.2f} +/-0.05 ({amoled_floor:.2f} floor)",
                f"DOCK RECESS: {spec.DOCK_RECESS_WIDTH_MM:.2f} +0.05/-0 x {spec.DOCK_RECESS_HEIGHT_MM:.2f} +0.05/-0 x {spec.DOCK_RECESS_DEPTH_MM:.2f} +0.05/-0",
                f"5-PIN POGO SLOT: {spec.POGO_CUTOUT_WIDTH_MM:.2f} +/-0.05 x {pogo_cutout_h:.2f} R{spec.POGO_CUTOUT_CORNER_RADIUS_MM:.2f} (CL Z={spec.POGO_CONTACT_CENTERLINE_Z_MM:.2f})",
                f"MAGNET CHANNELS: 2x X=+/-{spec.MAGNET_X_OFFSET_MM:.2f}, {spec.MAGNET_CHANNEL_WIDTH_MM:.2f}x{spec.MAGNET_CHANNEL_DEPTH_MM:.2f}, R{spec.MAGNET_CHANNEL_CORNER_RADIUS_MM:.2f}+X-DOGBONE (L/D 7.61:1)",
                f"MAGNET SKIN: {spec.MAGNET_FRONT_SKIN_MM:.2f} +/-0.05 (chatter risk: light climb-mill finish; inspect from Datum B via ultrasonic/pin)",
                f"REAR GRILLE: {grille_count}x Ø{spec.REAR_GRILLE_HOLE_DIAMETER_MM:.2f} +/-0.05 HEX {spec.REAR_GRILLE_HEX_PITCH_MM:.2f} ({spec.REAR_LOCAL_WEB_THICKNESS_MM:.2f} WEB; sacrificial backing / internal exit-burr removal)",
                f"REAR USB-C ARCHES: 2x X=+/-{usbc_x:.2f}, W={spec.REAR_USBC_PORTAL_WIDTH_MM:.2f}, Z={spec.DIFFUSER_TOP_Z_MM:.2f}..{spec.REAR_USBC_PORTAL_TOP_Z_MM:.2f} (R{spec.REAR_USBC_PORTAL_TOP_RADIUS_MM:.1f})",
                f"THREADS: 2x M2.5-6H (+/-{abs(h1_x):.2f},{h1_y:.2f}) | 2x M1.4x0.30-6H x{spec.REAR_CORNER_THREAD_DEPTH_MM:.1f} (+/-{abs(rear_screw_x):.2f},{rear_screw_y:.2f})",
                f"KEEPER/DOWELS: 2x M2.0 (+/-{keeper_screw_x:.2f},{spec.KEEPER_SCREW_Y_MM:.2f}) | 2x Ø{spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM:.2f} H7 (+0.010/-0) mask or post-anodize ream",
                "ANODIZE: Same tank lot as OWO-PAD-SHL-001. RACK IN TAPPED HOLES ONLY.",
                f"5-AXIS CNC (3+2 INDEXED) + SOFT-JAW FLIP: 6 orientations (-Z/+Z/35 deg/-Y/+Y/+/-X), 0 undercuts, R{spec.CAVITY_INTERNAL_FILLET_MM:.2f} beveled rear corners.",
            ],
        }

    if part_number == "OWO-V3-BAS-001":
        rf_air_gap = spec.PCB_Z_BOTTOM_MM - spec.BRASS_RF_POCKET_FLOOR_Z_MM
        pogo_tail_gap = spec.POGO_TAIL_TIP_Z_MM - spec.BRASS_POGO_POCKET_FLOOR_Z_MM
        pogo_pocket_depth = spec.BRASS_POGO_POCKET_Y_MAX_MM - spec.BRASS_POGO_POCKET_Y_MIN_MM
        cradle_inner_x = usbc_x - spec.BRASS_USBC_CRADLE_OUTER_HALF_W_MM
        cradle_outer_x = usbc_x + spec.BRASS_USBC_CRADLE_OUTER_HALF_W_MM
        return {
            "title": "SATIN-BRASS WEIGHTED BASE (S1-AUDIO V3)",
            "material_short": "C36000 Free-Machining Brass",
            "finish_short": "#120 Bead Blast + Matte Clear Anti-Tarnish Lacquer",
            "general_tol": "ISO 2768-m",
            "views": [
                ("TOP VIEW (+Z CAVITY/CRADLES)", (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), True),
                ("BOTTOM VIEW (-Z FOOT/CBORES)", (0.0, 0.0, -1.0), (0.0, -1.0, 0.0), False),
                ("FRONT VIEW (-Y SKIRT)", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), True),
                ("ISOMETRIC VIEW", (1.0, -1.0, 0.8), (0.0, 0.0, 1.0), False),
            ],
            "callouts": [
                f"ENVELOPE: {spec.TERMINAL_WIDTH_MM:.2f} x {spec.TERMINAL_DEPTH_MM:.2f} x {spec.BRASS_USBC_CRADLE_TOP_Z_MM - spec.BRASS_SKIRT_BOTTOM_Z_MM:.2f} mm (Z={spec.BRASS_SKIRT_BOTTOM_Z_MM:.2f}..{spec.BRASS_USBC_CRADLE_TOP_Z_MM:.2f})",
                f"SKIRT HEIGHT: {spec.BRASS_SKIRT_HEIGHT_MM:.2f} +/-0.03 mm (Z={spec.BRASS_SKIRT_BOTTOM_Z_MM:.2f}..{spec.BRASS_SKIRT_TOP_Z_MM:.2f}, Flat 0.025)",
                f"FOOT POCKET (-Z): {spec.SILICONE_FOOT_POCKET_WIDTH_MM:.1f} x {spec.SILICONE_FOOT_POCKET_DEPTH_Y_MM:.1f} x {spec.SILICONE_FOOT_POCKET_DEPTH_MM:.2f} +/-0.03 mm",
                f"DIFFUSER LIP: {spec.BRASS_DIFFUSER_LIP_WIDTH_MM:.2f} x {spec.BRASS_DIFFUSER_LIP_Y_MAX_MM - spec.BRASS_DIFFUSER_LIP_Y_MIN_MM:.2f} x {spec.BRASS_DIFFUSER_LIP_HEIGHT_MM:.2f} ({spec.DIFFUSER_THERMAL_RADIAL_CLEARANCE_MM:.2f}/side slip)",
                f"BALLAST TOP: Z={spec.BRASS_BALLAST_TOP_Z_MM:.2f} mm (+1.15 clear of USB4105 stakes)",
                f"-X RF RELIEF: {spec.BRASS_RF_POCKET_WIDTH_MM:.1f}x{spec.BRASS_RF_POCKET_DEPTH_MM:.1f} mm, FLOOR Z <= {spec.BRASS_RF_POCKET_FLOOR_Z_MM:.2f} (+{rf_air_gap:.2f} gap)",
                f"POGO TAIL RELIEF: {spec.BRASS_POGO_POCKET_WIDTH_MM:.1f}x{pogo_pocket_depth:.1f} mm, FLOOR Z <= {spec.BRASS_POGO_POCKET_FLOOR_Z_MM:.2f} (+{pogo_tail_gap:.2f} gap)",
                f"PCB STANDOFFS (4x): Top Z={spec.PCB_Z_BOTTOM_MM:.2f} +/-0.05 mm at H1..H4",
                f"H3/H4 TAPS: 2x M2.5-6H (Ø{spec.BRASS_H3_H4_TAP_DRILL_MM:.2f}x4.5) at (+/-{abs(h3_x):.2f},{h3_y:.2f}); MASK H4 (+{abs(h3_x):.2f},{h3_y:.2f}) BARE BRASS (NO LACQUER) FOR ESD GND",
                f"H1/H2 CBORES: 2x Ø{spec.PCB_MOUNTING_HOLE_DRILL_MM:.2f} THRU + Ø5.00x1.70 (-Z) at (+/-{abs(h1_x):.2f},{h1_y:.2f})",
                f"REAR M1.4 CBORES: 2x Ø{spec.REAR_CORNER_CLEARANCE_DRILL_MM:.2f} THRU + Ø{spec.REAR_CORNER_CBORE_DIAMETER_MM:.2f}x{spec.REAR_CORNER_CBORE_DEPTH_MM:.2f} (-Z) at (+/-{abs(rear_screw_x):.2f},{rear_screw_y:.2f})",
                f"DOWEL BORES: 2x Ø{spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM:.2f} P7/M7 x{spec.SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM:.2f} blind press-fit ({spec.SHELL_TO_BASE_DOWEL_PIN_SPEC})",
                f"PCB DATUM PADS: 2x {spec.PCB_FRONT_DATUM_STOP_WIDTH_MM:.1f}x{spec.PCB_FRONT_DATUM_STOP_THICKNESS_MM:.2f}x{spec.PCB_FRONT_DATUM_STOP_HEIGHT_MM:.1f} at (+/-{abs(spec.PCB_FRONT_DATUM_STOP_XY_MM[0][0]):.2f},{spec.PCB_FRONT_DATUM_STOP_XY_MM[0][1]:.2f})",
                f"USB-C CRADLES / SPEAKER Z-DATUM: Open-top X=[-{cradle_outer_x:.0f},-{cradle_inner_x:.0f}],[+{cradle_inner_x:.0f},+{cradle_outer_x:.0f}], top Z={spec.BRASS_USBC_CRADLE_TOP_Z_MM:.2f}",
                "PURE 2-SETUP 3-AXIS CNC (+Z top features, -Z foot pocket & CBOREs).",
            ],
        }

    if part_number == "OWO-V3-DIF-001":
        light_bar_rss = stackups["light_bar_z670_step"]["relative_rss_mm"]
        return {
            "title": "COPLANAR SMOKY PC DIFFUSER RIM (S1-AUDIO V3)",
            "material_short": "Smoky-Grey Translucent Polycarbonate (~35-45% T)",
            "finish_short": "Fine CNC + #220 Matte Bead Frost (NO GLOSS POLISH)",
            "general_tol": "ISO 2768-c",
            "views": [
                ("TOP VIEW (+Z PROFILE)", (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), True),
                ("FRONT VIEW (-Y HEIGHT)", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), True),
                ("RIGHT VIEW (+X)", (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), True),
                ("ISOMETRIC VIEW", (1.0, -1.0, 0.8), (0.0, 0.0, 1.0), False),
            ],
            "callouts": [
                f"OUTER PROFILE: {spec.DIFFUSER_OUTER_WIDTH_MM:.2f} x {spec.DIFFUSER_OUTER_DEPTH_MM:.2f} +/-0.08 mm ({spec.DIFFUSER_INSET_MM:.2f} inset, R{spec.DIFFUSER_CORNER_RADIUS_MM:.2f})",
                f"INNER WINDOW: {spec.DIFFUSER_INNER_WIDTH_MM:.2f} x {spec.DIFFUSER_INNER_DEPTH_MM:.2f} +/-0.08 mm (R{spec.DIFFUSER_INNER_CORNER_RADIUS_MM:.2f})",
                f"MACHINED HEIGHT: {spec.DIFFUSER_BODY_HEIGHT_MM:.2f} +/-{spec.PLINTH_DIFFUSER_PC_TOL_MM:.2f} mm (Z={spec.DIFFUSER_BOTTOM_Z_MM:.2f}..{spec.DIFFUSER_BODY_TOP_Z_MM:.2f}, +{spec.DIFFUSER_AXIAL_FLOAT_CLEARANCE_MM:.2f} mm float below 4x Brass Z-stops @ Z={spec.DIFFUSER_TOP_Z_MM:.2f})",
                f"COPLANAR APERTURE: Z={spec.DIFFUSER_BOTTOM_Z_MM:.2f}..{spec.DIFFUSER_TOP_Z_MM:.2f} mm (+/-{light_bar_rss:.3f} mm realistic COTS RSS vs OwO Pad)",
                f"CTE RADIAL CLEARANCE: {spec.DIFFUSER_THERMAL_RADIAL_CLEARANCE_MM:.2f} mm/side over Brass lip & 4x Brass Z-stop relief pockets (>=1.05 mm PC wall)",
                f"FRONT DOWEL U-RELIEF: 2x Ø{spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM + 0.05:.2f} inner-open at (+/-{abs(dowel_x):.2f}, {dowel_y:.2f}) (>=1.125 mm outer PC wall)",
                f"REAR M1.4 HOLES: 2x Ø{spec.REAR_CORNER_CLEARANCE_DRILL_MM:.2f} THRU at (+/-{abs(rear_screw_x):.2f}, {rear_screw_y:.2f}) (>=1.00 mm PC wall)",
                "ESC & COOLANT BAN: NO anaerobic threadlockers (Loctite/CA) or oil/ester CNC coolants; use PC-compatible water-soluble coolant or air-mist.",
                "ANNEAL & MASKING: Mandatory 120 C x 2 hr post-CNC stress-relief anneal (slow oven cool); MASK Z=4.50 & Z=6.65 mating faces before #220 bead frost.",
                "DO NOT GLOSS VAPOR-POLISH EXTERIOR (prevents 6x SK6812MINI-E hotspots).",
            ],
        }

    if part_number == "OWO-MAG-001":
        flat_metrics = keeper_flat_pattern.compute_keeper_flat_pattern_metrics(
            width_mm=spec.KEEPER_WIDTH_MM,
            height_mm=spec.KEEPER_HEIGHT_MM,
            flange_depth_mm=spec.KEEPER_FLANGE_DEPTH_MM,
            thickness_mm=spec.KEEPER_THICKNESS_MM,
            inner_bend_radius_mm=spec.KEEPER_INNER_BEND_RADIUS_MM,
            notch_width_mm=spec.KEEPER_POGO_NOTCH_WIDTH_MM,
            notch_height_mm=spec.KEEPER_POGO_NOTCH_HEIGHT_MM,
            notch_corner_radius_mm=spec.KEEPER_POGO_NOTCH_CORNER_RADIUS_MM,
            hole_x_offset_mm=keeper_screw_x,
            hole_oml_offset_mm=spec.KEEPER_SCREW_OML_OFFSET_MM,
            hole_diameter_mm=spec.KEEPER_SCREW_CLEARANCE_DRILL_MM,
            k_factor=spec.KEEPER_K_FACTOR,
        )
        return {
            "title": "1018 STEEL BOLTED L-FLANGE FLUX KEEPER (SHARED SKU)",
            "material_short": "1.00 mm AISI 1018 Cold-Rolled Steel (NO 304/316 SS)",
            "finish_short": "5-10 um Electroless Nickel Plating",
            "general_tol": "ISO 2768-m",
            "views": [
                ("FRONT VIEW (OML B)", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), True),
                ("TOP VIEW (+Z FLANGE)", (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), True),
                ("RIGHT VIEW (+X L-BEND)", (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), True),
                ("ISOMETRIC VIEW", (1.0, -1.0, 0.8), (0.0, 0.0, 1.0), False),
            ],
            "callouts": [
                f"STOCK THICKNESS: {spec.KEEPER_THICKNESS_MM:.2f} +/-0.05 mm AISI 1018 (Alt: 430 Ferritic SS)",
                "STRICTLY FERROMAGNETIC: NEVER substitute non-magnetic 304/316 SS!",
                f"DATUMS: A=Flange Bottom | B=Vertical OML Bend Face | C=Centerplane X=0.00",
                f"FORMED OML: {spec.KEEPER_WIDTH_MM:.2f} W x {spec.KEEPER_HEIGHT_MM:.2f} H vertical | {spec.KEEPER_FLANGE_DEPTH_MM:.2f} mm L-flange",
                f"PRESS-BRAKE BEND: 1x 90.0 +/-0.5 deg, Inside R{spec.KEEPER_INNER_BEND_RADIUS_MM:.2f}, K={spec.KEEPER_K_FACTOR:.2f} (Flat {flat_metrics['width_mm']:.2f}x{flat_metrics['flat_length_mm']:.2f} mm)",
                f"5-PIN POGO U-NOTCH: {spec.KEEPER_POGO_NOTCH_WIDTH_MM:.2f} x {spec.KEEPER_POGO_NOTCH_HEIGHT_MM:.2f} mm (R{spec.KEEPER_POGO_NOTCH_CORNER_RADIUS_MM:.2f}, {flat_metrics['top_bridge_height_mm']:.2f} top bridge)",
                f"MOUNTING HOLES: 2x Ø{spec.KEEPER_SCREW_CLEARANCE_DRILL_MM:.2f} +/-0.05 at X=+/-{keeper_screw_x:.2f}, {spec.KEEPER_SCREW_OML_OFFSET_MM:.2f} mm from OML ({flat_metrics['hole_to_bend_tangent_mm']:.2f} to bend, {flat_metrics['hole_to_flange_edge_mm']:.2f} to edge)",
                "FLAT PATTERN: OWO-MAG-001-flat.dxf (Fiber Laser + 90 deg Air-Bend + 5-10 um Electroless Ni)",
            ],
        }

    if part_number == "OWO-V3-COUPON-001":
        coupon = spec.DOCK_TEST_COUPON_SPEC
        bay_width = coupon["width_mm"] - 2.0 * coupon["wall_thickness_mm"]
        bay_clearance = (bay_width - spec.KEEPER_WIDTH_MM) * 0.5
        pogo_cutout_h = spec.POGO_CUTOUT_Z_MAX_MM - spec.POGO_CUTOUT_Z_MIN_MM
        pogo_nom_stroke = stackups["pogo_axial_compression"]["nominal_compression_mm"]
        return {
            "title": "GATE 1 #22 FRONT DOCK BENCH TEST COUPON (PROTO)",
            "material_short": "HP PA12 (MJF Dyed Black) or FDM PLA/PETG",
            "finish_short": "As-Printed MJF Dyed Black (~$10 Proto Fixture)",
            "general_tol": "ISO 2768-c",
            "views": [
                ("FRONT VIEW (-Y DOCK)", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), True),
                ("TOP VIEW (+Z BAY)", (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), True),
                ("RIGHT VIEW (+X)", (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), True),
                ("ISOMETRIC VIEW", (1.0, -1.0, 0.8), (0.0, 0.0, 1.0), False),
            ],
            "callouts": [
                "NON-PRODUCTION GATE 1 #22 BENCH VERIFICATION FIXTURE",
                f"ENVELOPE: {coupon['width_mm']:.2f} x {coupon['depth_mm']:.2f} x {coupon['height_mm']:.2f} mm (Z={coupon['z_min_mm']:.2f}..{coupon['z_max_mm']:.2f})",
                f"REAR KEEPER BAY: {bay_width:.2f} mm W (+{bay_clearance:.2f}/side clear of {spec.KEEPER_WIDTH_MM:.2f} mm keeper)",
                f"DOCK RECESS: 1:1 production {spec.DOCK_RECESS_WIDTH_MM:.2f}x{spec.DOCK_RECESS_HEIGHT_MM:.2f}x{spec.DOCK_RECESS_DEPTH_MM:.2f} mm notched",
                f"5-PIN POGO SLOT: {spec.POGO_CUTOUT_WIDTH_MM:.2f} x {pogo_cutout_h:.2f} mm (CL Z={spec.POGO_CONTACT_CENTERLINE_Z_MM:.2f})",
                f"MAGNET CHANNELS: 2x X=+/-{spec.MAGNET_X_OFFSET_MM:.2f}, SKIN {spec.MAGNET_FRONT_SKIN_MM:.2f} mm",
                "BENCH TEST 1: Pull force with 2x Ø8x3 N52 + 1018 keeper (1.0-1.5 kgf)",
                f"BENCH TEST 2: Mill-Max 829 <-> 399 stroke ({pogo_nom_stroke:.3f} mm nom, 0.25-1.25 OK)",
                f"BENCH TEST 3: Zero-bind fit w/ Pad {spec.PAD_TONGUE_WIDTH_MM:.1f}x{spec.PAD_TONGUE_HEIGHT_MM:.1f}x{spec.PAD_TONGUE_PROTRUSION_MM:.2f} tongue",
            ],
        }

    if part_number == "OWO-V3-GLS-001":
        border_x = 0.5 * (
            spec.DISPLAY_COVER_GLASS_WIDTH_MM - cots_cut_templates.COVER_GLASS_APERTURE_WIDTH_MM
        )
        border_y = 0.5 * (
            spec.DISPLAY_COVER_GLASS_HEIGHT_MM - cots_cut_templates.COVER_GLASS_APERTURE_HEIGHT_MM
        )
        return {
            "title": "PATH B 2.41\" AMOLED OPTICAL COVER GLASS",
            "material_short": "Chem. Strengthened Aluminosilicate (Gorilla 3 / equiv.)",
            "finish_short": "CNC Ground + Micro-Chamfer | Side-B Black Silkscreen",
            "general_tol": "ISO 2768-f / Optical",
            "views": [
                ("FRONT VIEW (+Z SIDE A)", (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), False),
                ("BOTTOM EDGE (-Y)", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), False),
                ("RIGHT EDGE (+X)", (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), False),
                ("ISOMETRIC VIEW", (1.0, -1.0, 0.8), (0.0, 0.0, 1.0), False),
            ],
            "callouts": [
                f"OUTLINE: {spec.DISPLAY_COVER_GLASS_WIDTH_MM:.2f} +/-0.05 x {spec.DISPLAY_COVER_GLASS_HEIGHT_MM:.2f} +/-0.05 mm, 4x R{spec.DISPLAY_COVER_GLASS_CORNER_RADIUS_MM:.2f} +/-0.05",
                f"THICKNESS: {spec.DISPLAY_COVER_GLASS_THICKNESS_MM:.2f} +/-{spec.DISPLAY_COVER_GLASS_THICKNESS_TOL_MM:.2f} mm; FLATNESS <= 0.05 mm TIR",
                "MATERIAL: Chem. strengthened aluminosilicate (CS>=600 MPa, DOL>=30 um)",
                "EDGES: CNC ground + 0.05-0.10 x 45 deg micro-chamfer both sides (0 chips)",
                f"SIDE-B MASK: Matte-black 2-pass ink OD>=4.0, aperture {cots_cut_templates.COVER_GLASS_APERTURE_WIDTH_MM:.2f}x{cots_cut_templates.COVER_GLASS_APERTURE_HEIGHT_MM:.2f} +/-0.10",
                f"MASK ARTWORK: OWO-V3-GLS-001-bezel-mask.dxf/.svg (borders {border_x:.2f}X / {border_y:.2f}Y)",
                "OPTICAL: T >= 91% (400-700 nm); optional Side-A AR + AF (>=110 deg WCA)",
                "COSMETIC: MIL-PRF-13830B 40-20 inside aperture / 60-40 outside; 0 bubbles",
                "PACKING: Peel-off PET film both sides; slotted ESD foam tray (+20% spares)",
            ],
        }

    raise ValueError(f"Unknown Terminal MCAD part_number for 2D drawing: {part_number!r}")


def _wrap_drawing_callouts(callouts: list[str], max_width: int = 60) -> list[str]:
    """Wrap numbered 2D CNC drawing callouts so every rendered line fits cleanly inside the A4 notes panel."""
    wrapped_lines: list[str] = []
    for idx, line in enumerate(callouts, start=1):
        chunks = textwrap.wrap(
            line,
            width=max_width,
            initial_indent=f"{idx:02d}. ",
            subsequent_indent="    ",
            break_long_words=True,
            break_on_hyphens=False,
        )
        wrapped_lines.extend(chunks if chunks else [f"{idx:02d}. "])
    return wrapped_lines


def generate_engineering_drawing_pdf(
    part_info: dict[str, Any],
    metrics: dict[str, Any],
    pdf_path: pathlib.Path,
    grille_count: int | None = None,
) -> pathlib.Path:
    """Generate a multi-view A4 landscape 2D CNC engineering drawing PDF via project_to_viewport + cairosvg."""
    part_number = part_info["part_number"]
    shape: Shape = part_info["shape"]
    resolved_grille_count = (
        grille_count if grille_count is not None else len(spec.generate_rear_grille_hole_centers())
    )
    meta = _drawing_callouts_for_part(part_number, resolved_grille_count)

    sheet_width, sheet_height = 297.0, 210.0
    margin = 7.0
    banner_height = 8.0
    views_x = margin + 2.0
    views_y = margin + banner_height + 2.0
    views_total_width = 188.0
    views_total_height = sheet_height - margin - views_y - 2.0
    gap = 3.0
    quadrant_width = (views_total_width - gap) * 0.5
    quadrant_height = (views_total_height - gap) * 0.5

    quadrants = (
        (views_x, views_y, quadrant_width, quadrant_height),
        (views_x + quadrant_width + gap, views_y, quadrant_width, quadrant_height),
        (views_x, views_y + quadrant_height + gap, quadrant_width, quadrant_height),
        (views_x + quadrant_width + gap, views_y + quadrant_height + gap, quadrant_width, quadrant_height),
    )

    view_fragments: list[str] = []
    for (view_label, direction, up_vec, show_hidden), (quad_x, quad_y, quad_w, quad_h) in zip(
        meta["views"], quadrants
    ):
        fragment = _project_view_svg_fragment(
            shape,
            view_direction=direction,
            viewport_up=up_vec,
            box_x=quad_x,
            box_y=quad_y,
            box_width=quad_w,
            box_height=quad_h,
            view_label=view_label,
            include_hidden=show_hidden,
        )
        view_fragments.append(fragment)

    panel_x = views_x + views_total_width + gap
    panel_width = sheet_width - margin - 2.0 - panel_x
    title_height = 54.0
    notes_y = views_y
    notes_height = views_total_height - title_height - gap
    title_y = notes_y + notes_height + gap

    wrapped_callouts = _wrap_drawing_callouts(meta["callouts"], max_width=60)
    header_h = 6.5
    usable_h = notes_height - header_h - 3.0
    line_step = min(4.2, usable_h / max(len(wrapped_callouts), 1))
    font_size = min(1.95, line_step * 0.62)
    note_lines_svg: list[str] = [
        f'<rect x="{panel_x:.2f}" y="{notes_y:.2f}" width="{panel_width:.2f}" height="{notes_height:.2f}" '
        f'fill="#f8fafc" stroke="#334155" stroke-width="0.35"/>',
        f'<rect x="{panel_x:.2f}" y="{notes_y:.2f}" width="{panel_width:.2f}" height="{header_h:.2f}" fill="#1e293b"/>',
        f'<text x="{panel_x + 2.5:.2f}" y="{notes_y + 4.4:.2f}" '
        f'font-family="Helvetica, Arial, sans-serif" font-size="3.0" font-weight="bold" fill="#ffffff">'
        f"CRITICAL DIMENSIONS, DATUMS &amp; FAB NOTES (MM)</text>",
    ]
    cursor_y = notes_y + header_h + line_step
    for rendered_line in wrapped_callouts:
        is_continuation = rendered_line.startswith("    ")
        text_x = panel_x + (4.2 if is_continuation else 2.0)
        note_lines_svg.append(
            f'<text x="{text_x:.2f}" y="{cursor_y:.2f}" '
            f'font-family="Helvetica, Arial, sans-serif" font-size="{font_size:.2f}" fill="#0f172a">'
            f"{html.escape(rendered_line.lstrip() if is_continuation else rendered_line)}</text>"
        )
        cursor_y += line_step

    size_str = f"{metrics['size_mm'][0]:.2f} x {metrics['size_mm'][1]:.2f} x {metrics['size_mm'][2]:.2f} mm"
    title_rows = (
        ("PROJECT", "OwO Terminal S1-Audio (V3) — ADR-0011 / ADR-0012"),
        ("PART NUMBER", f"{part_number}   |   REV A (PRELIMINARY)"),
        ("DESCRIPTION", meta["title"]),
        ("MATERIAL", meta["material_short"]),
        ("FINISH", meta["finish_short"]),
        ("BBOX / MASS", f"{size_str}  |  {metrics['volume_cm3']:.3f} cm³  |  {metrics['mass_g']:.2f} g"),
        ("TOL / PROJ", f"{meta['general_tol']}  |  ORTHOGRAPHIC MULTI-VIEW (MM)  |  build123d {build123d.__version__}"),
    )
    title_svg: list[str] = [
        f'<rect x="{panel_x:.2f}" y="{title_y:.2f}" width="{panel_width:.2f}" height="{title_height:.2f}" '
        f'fill="#ffffff" stroke="#0f172a" stroke-width="0.45"/>',
    ]
    row_height = title_height / len(title_rows)
    for row_index, (key, val) in enumerate(title_rows):
        row_y = title_y + row_index * row_height
        if row_index > 0:
            title_svg.append(
                f'<line x1="{panel_x:.2f}" y1="{row_y:.2f}" x2="{panel_x + panel_width:.2f}" y2="{row_y:.2f}" '
                f'stroke="#64748b" stroke-width="0.22"/>'
            )
        title_svg.append(
            f'<text x="{panel_x + 2.0:.2f}" y="{row_y + 3.0:.2f}" '
            f'font-family="Helvetica, Arial, sans-serif" font-size="1.95" font-weight="bold" fill="#475569">'
            f"{html.escape(key)}</text>"
        )
        title_svg.append(
            f'<text x="{panel_x + 2.0:.2f}" y="{row_y + 6.1:.2f}" '
            f'font-family="Helvetica, Arial, sans-serif" font-size="2.3" font-weight="bold" fill="#0f172a">'
            f"{html.escape(val)}</text>"
        )

    svg_doc = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="{SVG_NAMESPACE}" width="{sheet_width}mm" height="{sheet_height}mm" viewBox="0 0 {sheet_width} {sheet_height}">
  <rect x="0" y="0" width="{sheet_width}" height="{sheet_height}" fill="#ffffff"/>
  <rect x="{margin}" y="{margin}" width="{sheet_width - 2 * margin}" height="{sheet_height - 2 * margin}" fill="none" stroke="#0f172a" stroke-width="0.60"/>
  <rect x="{margin + 1.2}" y="{margin + 1.2}" width="{sheet_width - 2 * margin - 2.4}" height="{banner_height}" fill="#b91c1c"/>
  <text x="{sheet_width * 0.5:.2f}" y="{margin + 6.4:.2f}" text-anchor="middle" font-family="Helvetica, Arial, sans-serif" font-size="3.1" font-weight="bold" fill="#ffffff">{html.escape(spec.GATE1_HOLD_BANNER)}</text>
  {"".join(view_fragments)}
  {"".join(note_lines_svg)}
  {"".join(title_svg)}
</svg>
"""
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        cairosvg.svg2pdf(bytestring=svg_doc.encode("utf-8"), write_to=str(pdf_path))
    except Exception as exc:
        raise RuntimeError(f"cairosvg failed rendering 2D CNC PDF for {part_number} -> {pdf_path}") from exc
    if not pdf_path.is_file() or pdf_path.stat().st_size == 0:
        raise RuntimeError(f"Generated 2D CNC engineering drawing PDF missing or empty: {pdf_path}")
    return pdf_path


# ---------------------------------------------------------------------------
# Full B-Rep Build, Verification, Export & Sign-Off Pipeline
# ---------------------------------------------------------------------------

def build_and_export_assembly(
    output_dir: pathlib.Path,
    prebuilt_parts: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build (or reuse) all 5 parts, verify 0 B-Rep clashes, export STEP/STL/OBJ/2D PDFs & sign-off JSON."""
    parts = prebuilt_parts if prebuilt_parts is not None else build_all_parts()
    assembled_parts = [parts[part_number] for part_number in ASSEMBLED_PART_NUMBERS]
    coupon_info = parts["OWO-V3-COUPON-001"]
    keeper_info = parts["OWO-MAG-001"]

    # Fail-fast OpenCASCADE B-Rep interference checks.
    interference_pairs = check_brep_interferences(assembled_parts, "Terminal_4Part_Assembly")
    coupon_pairs = check_brep_interferences([coupon_info, keeper_info], "Coupon_Plus_Steel_Keeper")
    check_magnet_seating_and_sweep(parts["OWO-V3-SHL-001"]["shape"], "OWO-V3-SHL-001")
    check_magnet_seating_and_sweep(coupon_info["shape"], "OWO-V3-COUPON-001")

    pcbway_dir = output_dir / "pcbway"
    exports_dir = output_dir / "exports"
    pcbway_dir.mkdir(parents=True, exist_ok=True)
    exports_dir.mkdir(parents=True, exist_ok=True)

    exported_files: list[str] = []

    def _record_export(path: pathlib.Path, expected_step_solids: int | None = None) -> None:
        if expected_step_solids is not None:
            validate_step_file(path, expected_solids=expected_step_solids)
        elif not path.is_file() or path.stat().st_size == 0:
            raise RuntimeError(f"Expected exported file missing or empty: {path}")
        exported_files.append(str(path.relative_to(output_dir)))

    # 1. Full 4-part assembled Terminal STEP (excludes Gate 1 bench coupon).
    assembly_children: list[Shape] = []
    for part in assembled_parts:
        labeled = part["shape"].moved(Pos(0, 0, 0))
        labeled.label = f"{part['part_number']}_{part['name']}"
        assembly_children.append(labeled)
    assembly_compound = Compound(label="OwO_Terminal_S1_Audio_V3_Assembly", children=assembly_children)
    asm_step = output_dir / "OwO-Terminal-S1-Audio-V3-Assembly.step"
    export_step(assembly_compound, str(asm_step), unit=Unit.MM, timestamp=DETERMINISTIC_STEP_TIMESTAMP)
    _record_export(asm_step, expected_step_solids=len(assembled_parts))

    grille_count = len(spec.generate_rear_grille_hole_centers())
    component_summaries: list[dict[str, Any]] = []
    body_counts: dict[str, int] = {}

    for part_number in ALL_PART_NUMBERS:
        part = parts[part_number]
        shape: Shape = part["shape"]
        part_dir = pcbway_dir / part["folder"]
        part_dir.mkdir(parents=True, exist_ok=True)

        density = spec.MATERIAL_DENSITY_G_CM3[part["density_key"]]
        metrics = _extract_shape_metrics(shape, density)
        body_counts[f"{part_number}_{part['name']}"] = len(shape.solids())

        # Per-part MANIFOLD_SOLID_BREP STEP.
        step_path = part_dir / f"{part_number}.step"
        labeled_part = shape.moved(Pos(0, 0, 0))
        labeled_part.label = f"{part_number}_{part['name']}"
        export_step(labeled_part, str(step_path), unit=Unit.MM, timestamp=DETERMINISTIC_STEP_TIMESTAMP)
        _record_export(step_path, expected_step_solids=1)

        # Automated 2D CNC engineering drawing PDF.
        pdf_path = part_dir / f"{part_number}.pdf"
        generate_engineering_drawing_pdf(part, metrics, pdf_path, grille_count=grille_count)
        _record_export(pdf_path)

        if part_number == "OWO-MAG-001":
            dxf_path = part_dir / "OWO-MAG-001-flat.dxf"
            keeper_flat_pattern.export_keeper_flat_pattern_dxf(
                dxf_path,
                width_mm=spec.KEEPER_WIDTH_MM,
                height_mm=spec.KEEPER_HEIGHT_MM,
                flange_depth_mm=spec.KEEPER_FLANGE_DEPTH_MM,
                thickness_mm=spec.KEEPER_THICKNESS_MM,
                inner_bend_radius_mm=spec.KEEPER_INNER_BEND_RADIUS_MM,
                notch_width_mm=spec.KEEPER_POGO_NOTCH_WIDTH_MM,
                notch_height_mm=spec.KEEPER_POGO_NOTCH_HEIGHT_MM,
                notch_corner_radius_mm=spec.KEEPER_POGO_NOTCH_CORNER_RADIUS_MM,
                hole_x_offset_mm=abs(spec.KEEPER_SCREW_X_COORDS_MM[0]),
                hole_oml_offset_mm=spec.KEEPER_SCREW_OML_OFFSET_MM,
                hole_diameter_mm=spec.KEEPER_SCREW_CLEARANCE_DRILL_MM,
                k_factor=spec.KEEPER_K_FACTOR,
            )
            _record_export(dxf_path)

        # Gate 1 coupon STL (shell MJF prototype is exported separately from build_top_shell_mjf()).
        if part_number == "OWO-V3-COUPON-001":
            stl_path = part_dir / f"{part_number}.stl"
            export_stl(shape, str(stl_path), tolerance=0.02, angular_tolerance=0.25)
            _record_export(stl_path)

        # Millimeter OBJ exports for Blender / downstream rendering bridge (lean 0.03 mm deflection).
        if part_number != "OWO-V3-COUPON-001":
            obj_path = exports_dir / f"{part['name']}.obj"
            export_obj(shape, str(obj_path), linear_deflection=0.03, angular_deflection=0.35)
            _record_export(obj_path)

        component_summaries.append({
            "part_number": part_number,
            "name": part["name"],
            "material": part["material"],
            **metrics,
        })

    # Dedicated HP MJF PA12 prototype shell variant (distinct from CNC 6061-T6 aluminum solid).
    mjf_dfm_audit = spec.audit_mjf_dfm()
    if not mjf_dfm_audit["passed"]:
        raise RuntimeError(f"Terminal MJF DFM audit failed: {mjf_dfm_audit['failures']}")
    mjf_shell_shape = build_top_shell_mjf()
    if not mjf_shell_shape.is_valid or len(mjf_shell_shape.solids()) != 1:
        raise RuntimeError("OWO-V3-SHL-001-MJF must be a valid single manifold solid")
    shifted_keeper = parts["OWO-MAG-001"]["shape"].moved(Pos(0.0, spec.MJF_SHELL_SPEC["keeper_y_shift_mm"], 0.0))
    check_brep_interferences(
        [
            {"part_number": "OWO-V3-SHL-001-MJF", "name": "MJF_Shell", "shape": mjf_shell_shape},
            parts["OWO-V3-BAS-001"],
            parts["OWO-V3-DIF-001"],
            {"part_number": "OWO-MAG-001-SHIFTED", "name": "Steel_Keeper_MJF_Pos", "shape": shifted_keeper},
        ],
        "Terminal_MJF_4Part_Assembly",
    )
    mjf_dir = pcbway_dir / "05-mjf-prototype"
    mjf_dir.mkdir(parents=True, exist_ok=True)
    mjf_step_path = mjf_dir / "OWO-V3-SHL-001-MJF.step"
    mjf_stl_path = mjf_dir / "OWO-V3-SHL-001-MJF.stl"
    mjf_3mf_path = mjf_dir / "OWO-V3-SHL-001-MJF.3mf"
    mjf_labeled = mjf_shell_shape.moved(Pos(0, 0, 0))
    mjf_labeled.label = "OWO-V3-SHL-001-MJF_Top_Shell_HP_PA12"
    export_step(mjf_labeled, str(mjf_step_path), unit=Unit.MM, timestamp=DETERMINISTIC_STEP_TIMESTAMP)
    _record_export(mjf_step_path, expected_step_solids=1)
    export_stl(mjf_shell_shape, str(mjf_stl_path), tolerance=spec.MJF_MESH_CHORD_DEVIATION_MM, angular_tolerance=0.1)
    _record_export(mjf_stl_path)
    mesher = Mesher()
    mesher.add_shape(
        mjf_labeled,
        linear_deflection=spec.MJF_MESH_CHORD_DEVIATION_MM,
        angular_deflection=0.1,
        part_number="OWO-V3-SHL-001-MJF",
    )
    mesher.write(mjf_3mf_path)
    _record_export(mjf_3mf_path)
    mjf_metrics = _extract_shape_metrics(mjf_shell_shape, spec.MATERIAL_DENSITY_G_CM3["HP_PA12_MJF"])

    # Dedicated HP MJF PA12 / 0.12 mm FDM Gate 1 #22 dock test coupon (0.85 mm skin, M2 heat-set, >=0.25 mm/side slip).
    mjf_coupon_shape = build_dock_test_coupon_mjf()
    if not mjf_coupon_shape.is_valid or len(mjf_coupon_shape.solids()) != 1:
        raise RuntimeError("OWO-V3-COUPON-001-MJF must be a valid single manifold solid")
    check_brep_interferences(
        [
            {"part_number": "OWO-V3-COUPON-001-MJF", "name": "MJF_Dock_Coupon", "shape": mjf_coupon_shape},
            {"part_number": "OWO-MAG-001-SHIFTED", "name": "Steel_Keeper_MJF_Pos", "shape": shifted_keeper},
        ],
        "Terminal_MJF_Coupon_Keeper",
    )
    coupon_dir = pcbway_dir / "06-dock-test-coupon"
    coupon_dir.mkdir(parents=True, exist_ok=True)
    mjf_coupon_step = coupon_dir / "OWO-V3-COUPON-001-MJF.step"
    mjf_coupon_stl = coupon_dir / "OWO-V3-COUPON-001-MJF.stl"
    mjf_coupon_3mf = coupon_dir / "OWO-V3-COUPON-001-MJF.3mf"
    mjf_coupon_labeled = mjf_coupon_shape.moved(Pos(0, 0, 0))
    mjf_coupon_labeled.label = "OWO-V3-COUPON-001-MJF_Dock_Test_Coupon_HP_PA12"
    export_step(mjf_coupon_labeled, str(mjf_coupon_step), unit=Unit.MM, timestamp=DETERMINISTIC_STEP_TIMESTAMP)
    _record_export(mjf_coupon_step, expected_step_solids=1)
    export_stl(mjf_coupon_shape, str(mjf_coupon_stl), tolerance=spec.MJF_MESH_CHORD_DEVIATION_MM, angular_tolerance=0.1)
    _record_export(mjf_coupon_stl)
    coupon_mesher = Mesher()
    coupon_mesher.add_shape(
        mjf_coupon_labeled,
        linear_deflection=spec.MJF_MESH_CHORD_DEVIATION_MM,
        angular_deflection=0.1,
        part_number="OWO-V3-COUPON-001-MJF",
    )
    coupon_mesher.write(mjf_coupon_3mf)
    _record_export(mjf_coupon_3mf)
    mjf_coupon_metrics = _extract_shape_metrics(mjf_coupon_shape, spec.MATERIAL_DENSITY_G_CM3["HP_PA12_MJF"])

    # Custom Path B optical cover glass fabrication package (07-cover-glass/, #176).
    glass_shape = build_cover_glass()
    if not glass_shape.is_valid or len(glass_shape.solids()) != 1:
        raise RuntimeError("OWO-V3-GLS-001 must be a valid single manifold solid")
    glass_dir = pcbway_dir / "07-cover-glass"
    glass_dir.mkdir(parents=True, exist_ok=True)
    glass_step = glass_dir / "OWO-V3-GLS-001.step"
    glass_labeled = glass_shape.moved(Pos(0, 0, 0))
    glass_labeled.label = "OWO-V3-GLS-001_AMOLED_Optical_Cover_Glass"
    export_step(glass_labeled, str(glass_step), unit=Unit.MM, timestamp=DETERMINISTIC_STEP_TIMESTAMP)
    _record_export(glass_step, expected_step_solids=1)
    glass_metrics = _extract_shape_metrics(glass_shape, spec.MATERIAL_DENSITY_G_CM3["ALUMINOSILICATE_GLASS"])
    glass_pdf = glass_dir / "OWO-V3-GLS-001.pdf"
    generate_engineering_drawing_pdf(
        {
            "part_number": "OWO-V3-GLS-001",
            "name": "AMOLED_Optical_Cover_Glass",
            "material": "Chemically Strengthened Aluminosilicate Glass (0.55 +/- 0.03 mm)",
            "shape": glass_shape,
        },
        glass_metrics,
        glass_pdf,
        grille_count=grille_count,
    )
    _record_export(glass_pdf)
    for template_path in _export_cover_glass_and_cots_templates(pcbway_dir):
        _record_export(template_path)

    exported_sha256 = {
        rel_path: hashlib.sha256((output_dir / rel_path).read_bytes()).hexdigest()
        for rel_path in exported_files
    }

    summary: dict[str, Any] = {
        "schema_version": "2.0",
        "engine": "build123d",
        "build123d_version": build123d.__version__,
        "gate1_hold": spec.GATE1_HOLD_BANNER,
        "parameter_count": len(spec.FUSION_USER_PARAMETERS),
        "interference_count": len(interference_pairs),
        "interference_pairs": interference_pairs,
        "coupon_keeper_interference_count": len(coupon_pairs),
        "components": component_summaries,
        "exported_files": exported_files,
        "exported_sha256": exported_sha256,
        "grille_hole_count": grille_count,
        "body_counts": body_counts,
        "mjf_prototype": {
            "part_number": "OWO-V3-SHL-001-MJF",
            "material": "HP PA12 Nylon (MJF Dyed Black)",
            "magnet_gap_delta_per_shell_mm": spec.MJF_SHELL_SPEC["magnet_gap_delta_per_shell_mm"],
            "fastener_notes": f"M2.5 H1/H2 brass heat-set inserts (pilot 4.00 mm), M2 keeper brass heat-set inserts (pilot 3.20 mm), M1.4 rear-corner PA12 thread-forming screws (pilot {spec.MJF_SHELL_SPEC['rear_corner_pilot_mm']:.2f} mm x {spec.REAR_CORNER_DRILL_DEPTH_MM:.2f} mm)",
            "dfm_audit": mjf_dfm_audit,
            **mjf_metrics,
        },
        "mjf_coupon": {
            "part_number": "OWO-V3-COUPON-001-MJF",
            "material": "HP PA12 Nylon (MJF Dyed Black) or 0.12 mm FDM PLA/PETG",
            "magnet_front_skin_mm": spec.MJF_SHELL_SPEC["magnet_front_skin_mm"],
            "m2_heatset_pilot_mm": spec.MJF_SHELL_SPEC["m2_heatset_pilot_mm"],
            "keeper_y_shift_mm": spec.MJF_SHELL_SPEC["keeper_y_shift_mm"],
            **mjf_coupon_metrics,
        },
    }
    signoff_path = output_dir / "mcad-signoff.json"
    signoff_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    generate_offline_manufacturing_pack(output_dir, mcad_signoff=summary)
    return summary


# ---------------------------------------------------------------------------
# Offline PCBWay CNC Manufacturing Pack & Verification Report Generator
# ---------------------------------------------------------------------------

def _validate_mcad_signoff(mcad_signoff: dict[str, Any] | None) -> dict[str, Any] | None:
    """Validate mcad-signoff.json structure and completeness; return None if absent, else raise on malformed data."""
    if mcad_signoff is None:
        return None
    if not isinstance(mcad_signoff, dict):
        raise ValueError("mcad_signoff must be a dict or None")
    required_keys = ("components", "parameter_count", "interference_count", "exported_files")
    missing_keys = [key for key in required_keys if key not in mcad_signoff]
    if missing_keys:
        raise ValueError(f"mcad_signoff missing required keys: {missing_keys}")
    components = mcad_signoff["components"]
    if not isinstance(components, list) or not components:
        raise ValueError("mcad_signoff['components'] must be a non-empty list")
    by_part = {comp.get("part_number"): comp for comp in components if isinstance(comp, dict)}
    missing_parts = [part_number for part_number in ALL_PART_NUMBERS if part_number not in by_part]
    if missing_parts:
        raise ValueError(f"mcad_signoff['components'] missing required parts: {missing_parts}")
    for part_number in ALL_PART_NUMBERS:
        if "mass_g" not in by_part[part_number]:
            raise ValueError(f"mcad_signoff component '{part_number}' missing 'mass_g'")
    return mcad_signoff


def _build_fab_notes_cnc_text(
    clearances: dict[str, float],
    stackups: dict[str, dict[str, float]],
    grille_count: int,
) -> str:
    h1_x, h1_y = spec.PCB_MOUNTING_HOLES_WORLD_XY_MM[0]
    h3_x, h3_y = spec.PCB_MOUNTING_HOLES_WORLD_XY_MM[2]
    rc_x, rc_y = spec.REAR_CORNER_SCREW_XY_MM[0]
    dw_x, dw_y = spec.SHELL_TO_BASE_DOWEL_XY_MM[0]
    pogo_comp = stackups["pogo_axial_compression"]
    return f"""================================================================================
OwO Terminal S1-Audio (V3) — PCBWay Turnkey CNC, Laser & Prototype Fab Notes (#73)
================================================================================

>>> {spec.GATE1_HOLD_BANNER} <<<

STATUS: Preliminary Datasheet-Locked Build (ADR-0011 + ADR-0012 + ADR-0014 FOSS build123d + #7/#11/#29 Parity)
COORDINATE DATUMS (Shared 1:1 with #11 OwO Pad & #31 System Assembly):
  - Datum A: Z = {spec.DIFFUSER_TOP_Z_MM:.2f} mm (Shell-to-Diffuser Rim mating plane; flatness 0.03 mm)
  - Datum B: Y = 0.00 mm (Flush front dock wall mating plane; perp 0.05 | A)
  - Datum C: X = 0.00 mm (Bilateral symmetry centerplane)
  - Desk Plane: Z = 0.00 mm (+Z up, +Y rearward into Terminal, +X right viewing AMOLED)
GENERAL TOLERANCES: ISO 2768-m (Metals: 6061-T6, C36000, 1018) | ISO 2768-c (PC)

1. PART MANIFEST & SURFACE FINISHES
--------------------------------------------------------------------------------
  [1] 02-cnc-aluminum-shell/OWO-V3-SHL-001.step + OWO-V3-SHL-001.pdf
      Material : 6061-T6 Aluminum Billet ({spec.TERMINAL_WIDTH_MM:.1f} x {spec.TERMINAL_DEPTH_MM:.1f} x {spec.TERMINAL_HEIGHT_MM:.1f} mm outer envelope)
      Finish   : #120-#150 Glass Bead Blast + Type II Sulphuric Matte Black Anodize
      Batching : MUST anodize in the EXACT same tank lot as #11 OwO Pad (OWO-PAD-SHL-001)
      Racking  : RACK EXCLUSIVELY inside internal blind M2.5 or M2.0 tapped holes.
                 ZERO rack marks on flanks, 35.0 deg ramp, flat crown, or front/rear walls.
      Process  : 5-Axis CNC (3+2 indexed) + soft-jaw flip covering all 6 tool orientations (-Z, +Z, 35.0 deg ramp, -Y, +Y, +/-X; 0 undercuts).
      Threads  : 2x Front H1/H2 M2.5x0.45-6H (depth {spec.SHELL_M25_THREAD_DEPTH_MM:.1f} / Ø{spec.SHELL_M25_TAP_DRILL_MM:.2f} x {spec.SHELL_M25_DRILL_DEPTH_MM:.1f} drill) at (+/-{abs(h1_x):.2f}, {h1_y:.2f}) [corner-webbed to Y={spec.MAGNET_CHANNEL_Y_MAX_MM:.2f}, Z-stop {spec.SHELL_M25_BOSS_Z_MIN_MM:.2f} mm]
                 2x Rear Corner M1.4x0.30-6H (depth {spec.REAR_CORNER_THREAD_DEPTH_MM:.1f} [2.50xD] / Ø{spec.REAR_CORNER_TAP_DRILL_MM:.2f} x {spec.REAR_CORNER_DRILL_DEPTH_MM:.1f} drill) at (+/-{abs(rc_x):.2f}, {rc_y:.2f}) [beveled + R{spec.CAVITY_INTERNAL_FILLET_MM:.2f} rear cavity corners, >=1.00 mm wall]
                 2x Keeper M2.0x0.4-6H (depth 4.5 / Ø{spec.KEEPER_BOSS_TAP_DRILL_MM:.2f} x 6.0 drill) at (+/-{abs(spec.KEEPER_SCREW_X_COORDS_MM[0]):.2f}, {spec.KEEPER_SCREW_Y_MM:.2f}) [full-height to ramp]
                 Mask/plug all tapped holes prior to anodizing OR chase post-anodize w/ 6H gauge.
      Dowels   : 2x Ø{spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM:.2f} H7 (+0.010/-0.000) locating bores (depth {spec.SHELL_TO_BASE_DOWEL_SHELL_BORE_DEPTH_MM:.1f}) at (+/-{abs(dw_x):.2f}, {dw_y:.2f}) in solid front dock cheeks.
                 CRITICAL ANODIZE NOTE: Mask/plug Ø2.00 H7 dowel bores prior to Type II anodizing OR post-anodize ream to Ø2.00 H7 (+0.010/-0.000) so COTS {spec.SHELL_TO_BASE_DOWEL_PIN_SPEC} pins seat slip-fit with zero bind.
      Exclusions: Zero external buttons, zero rotary dial, zero tally LEDs (ADR-0002),
                 zero DIY acoustic chamber, zero shell O-rings, zero Ø4x2 Hall pocket (ADR-0012).

  [2] 03-cnc-weighted-base/OWO-V3-BAS-001.step + OWO-V3-BAS-001.pdf
      Material : C36000 Free-Machining Brass ({spec.TERMINAL_WIDTH_MM:.1f} x {spec.TERMINAL_DEPTH_MM:.1f} mm; {spec.BRASS_SKIRT_HEIGHT_MM:.2f} +/- 0.03 mm exterior skirt)
      Finish   : #120 Glass Bead Blast + Matte Clear Anti-Tarnish Lacquer (or Clear PVD)
                 ESD GROUND MASK: MASK/KEEP BARE CONDUCTIVE BRASS (NO clear lacquer/PVD) on H4 standoff top seating face (+{abs(h3_x):.2f}, {h3_y:.2f} mm, Z={spec.PCB_Z_BOTTOM_MM:.2f} mm) and H4 M2.5x0.45-6H thread (plug prior to lacquer or chase bare) for single-point chassis ESD GND bond.
      Setups   : Pure 2-Setup 3-Axis CNC (+Z top features, -Z underside foot pocket & CBOREs)
      Features : Underside silicone foot pocket ({spec.SILICONE_FOOT_POCKET_WIDTH_MM:.1f} x {spec.SILICONE_FOOT_POCKET_DEPTH_Y_MM:.1f} x {spec.SILICONE_FOOT_POCKET_DEPTH_MM:.2f} +/- 0.03 mm);
                 2x concealed H1/H2 M2.5 flat CBOREs (Ø5.00 x 1.70 mm for low-head M2.5 SHCS);
                 2x rear-corner M1.4 underside flat CBOREs (Ø{spec.REAR_CORNER_CBORE_DIAMETER_MM:.2f} x {spec.REAR_CORNER_CBORE_DEPTH_MM:.2f} mm, >=1.00 mm wall, 2.05 mm web) at (+/-{abs(rc_x):.2f}, {rc_y:.2f});
                 2x H3/H4 top-down M2.5x0.45-6H tapped PCB standoffs at (+/-{abs(h3_x):.2f}, {h3_y:.2f});
                 {spec.BRASS_DIFFUSER_LIP_HEIGHT_MM:.2f} mm Diffuser centering lip ({spec.BRASS_DIFFUSER_LIP_WIDTH_MM:.2f} x {spec.BRASS_DIFFUSER_LIP_Y_MAX_MM - spec.BRASS_DIFFUSER_LIP_Y_MIN_MM:.2f} mm -> {spec.DIFFUSER_THERMAL_RADIAL_CLEARANCE_MM:.2f} mm/side CTE slip);
                 Internal ballast Z={spec.BRASS_BALLAST_TOP_Z_MM:.2f} mm (+1.15 mm clear of USB4105 stakes + bright RGB trough);
                 Thermal TIM pad zone: X=[{spec.THERMAL_TIM_PAD_X_MIN_MM:+.2f}, {spec.THERMAL_TIM_PAD_X_MAX_MM:+.2f}], Y=[{spec.THERMAL_TIM_PAD_Y_MIN_MM:.2f}, {spec.THERMAL_TIM_PAD_Y_MAX_MM:.2f}] at Z={spec.BRASS_BALLAST_TOP_Z_MM:.2f} +/- {spec.THERMAL_TIM_PAD_CNC_STEP_TOL_MM:.2f} mm (ref. Z={spec.PCB_Z_BOTTOM_MM:.2f} mm PCB standoffs) MUST be milled flat, smooth, and free of debris/burrs for {spec.THERMAL_TIM_PAD_WIDTH_MM:.1f}x{spec.THERMAL_TIM_PAD_DEPTH_MM:.1f}x{spec.THERMAL_TIM_PAD_THICKNESS_MM:.2f} mm {spec.THERMAL_TIM_PAD_CONDUCTIVITY_W_MK:.1f} W/m·K silicone pad ({spec.THERMAL_TIM_PAD_SKU}; 2nd src {spec.THERMAL_TIM_PAD_ALT_SKU});
                 Mandatory -X {spec.BRASS_RF_POCKET_WIDTH_MM:.1f}x{spec.BRASS_RF_POCKET_DEPTH_MM:.1f} mm ESP32-S3 RF pocket (Z={spec.BRASS_RF_POCKET_FLOOR_Z_MM:.2f} mm, +3.80 mm air gap);
                 Front 5-pin Mill-Max 829 tail pocket ({spec.BRASS_POGO_POCKET_WIDTH_MM:.1f}x10.0 mm, Z={spec.BRASS_POGO_POCKET_FLOOR_Z_MM:.2f} mm, +1.47 mm clearance);
                 2x blind reamed Ø{spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM:.2f} P7/M7 x {spec.SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM:.2f} mm press-fit bores ({spec.BRASS_SKIRT_HEIGHT_MM - spec.SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM:.2f} mm solid floor) for COTS {spec.SHELL_TO_BASE_DOWEL_PIN_SPEC} pins (NO monolithic machined brass pins);
                 2x solid front-edge PCB datum pads ({spec.PCB_FRONT_DATUM_STOP_WIDTH_MM:.2f} x {spec.PCB_FRONT_DATUM_STOP_THICKNESS_MM:.2f} x {spec.PCB_FRONT_DATUM_STOP_HEIGHT_MM:.2f} mm at (+/-{abs(spec.PCB_FRONT_DATUM_STOP_XY_MM[0][0]):.2f}, {spec.PCB_FRONT_DATUM_STOP_XY_MM[0][1]:.2f}));
                 Split left/right open-top rear USB-C U-cradles (Y={spec.BRASS_USBC_CRADLE_Y_MIN_MM:.2f}..{spec.BRASS_USBC_CRADLE_Y_MAX_MM:.2f}, top Z={spec.BRASS_USBC_CRADLE_TOP_Z_MM:.2f} speaker Z-datum, open X=[-5,+5] for D5 LED).

  [3] 04-diffuser-rim/OWO-V3-DIF-001.step + OWO-V3-DIF-001.pdf
      Material : Smoky-Grey Translucent Polycarbonate (~35-45% T), {spec.DIFFUSER_OUTER_WIDTH_MM:.1f} x {spec.DIFFUSER_OUTER_DEPTH_MM:.1f} x {spec.DIFFUSER_BODY_HEIGHT_MM:.2f} mm
      Z-Stops  : Fastener preload carried metal-to-metal by 4x integral CNC brass Z-stop pads (Z={spec.DIFFUSER_BOTTOM_Z_MM:.2f}..{spec.DIFFUSER_TOP_Z_MM:.2f} mm) on OWO-V3-BAS-001;
                 PC diffuser floats with +{spec.DIFFUSER_AXIAL_FLOAT_CLEARANCE_MM:.2f} mm nominal axial clearance (Z={spec.DIFFUSER_BOTTOM_Z_MM:.2f}..{spec.DIFFUSER_BODY_TOP_Z_MM:.2f} mm; ZERO clamp load through bare PC).
      ESC/Anneal: BAN anaerobic threadlockers (Loctite, cyanoacrylates) and oil/ester-based CNC coolants; use PC-compatible water-soluble coolant or air-mist only.
                  MANDATORY 120 C x 2 hr post-machining stress-relief anneal (slow oven cool <=20 C/hr).
      Finish   : MASK top (Z={spec.DIFFUSER_BODY_TOP_Z_MM:.2f} mm) and bottom (Z={spec.DIFFUSER_BOTTOM_Z_MM:.2f} mm) Z-mating faces before #220 Matte Bead Frost on exterior vertical walls only.
                 DO NOT GLOSS VAPOR-POLISH EXTERIOR FACES (prevents 6x SK6812MINI-E hotspots!).
      Critical : Machined Z height {spec.DIFFUSER_BODY_HEIGHT_MM:.2f} +/- {spec.PLINTH_DIFFUSER_PC_TOL_MM:.2f} mm (ISO 2768-c); coplanar Z={spec.DIFFUSER_BOTTOM_Z_MM:.2f}-{spec.DIFFUSER_TOP_Z_MM:.2f} mm
                 realistic COTS light bar step +/-{stackups['light_bar_z450_step']['relative_rss_mm']:.3f} mm @ Z=4.50 / +/-{stackups['light_bar_z670_step']['relative_rss_mm']:.3f} mm @ Z=6.70 RSS (COTS 1/16" silicone +/-{spec.PLINTH_SILICONE_SHEET_TOL_MM:.3f}, PSA +/-{spec.PLINTH_SILICONE_PSA_TOL_MM:.3f}, foot pocket +/-{spec.PLINTH_FOOT_POCKET_TOL_MM:.3f}, brass skirt +/-{spec.PLINTH_BRASS_SKIRT_TOL_MM:.3f}, CNC PC +/-{spec.PLINTH_DIFFUSER_PC_TOL_MM:.3f} mm).

  [4] 05-steel-keeper/OWO-MAG-001.step + OWO-MAG-001-flat.dxf + OWO-MAG-001.pdf
      Material : {spec.KEEPER_THICKNESS_MM:.2f} mm AISI 1018 Cold-Rolled Steel (Alt: 430 Ferritic SS; NEVER 304/316 SS!)
      Process  : Fiber laser cut (OWO-MAG-001-flat.dxf, K={spec.KEEPER_K_FACTOR:.2f}) + single 90 deg R{spec.KEEPER_INNER_BEND_RADIUS_MM:.1f} bend ({spec.KEEPER_FLANGE_DEPTH_MM:.2f} mm bottom L-flange) + 5-10 um Electroless Ni
      Features : {spec.KEEPER_WIDTH_MM:.2f} x {spec.KEEPER_HEIGHT_MM:.2f} mm vertical plate, {spec.KEEPER_POGO_NOTCH_WIDTH_MM:.2f} x {spec.KEEPER_POGO_NOTCH_HEIGHT_MM:.2f} mm 5-pin pogo central U-notch,
                 2x Ø{spec.KEEPER_SCREW_CLEARANCE_DRILL_MM:.2f} mm vertical M2.0 bolt holes at X = +/-{abs(spec.KEEPER_SCREW_X_COORDS_MM[0]):.2f} mm, {spec.KEEPER_SCREW_OML_OFFSET_MM:.2f} mm from OML bend face.

  [5] 06-dock-test-coupon/OWO-V3-COUPON-001.step, .stl & .pdf (Gate 1 #22 Bench Fixture)
      Material : HP PA12 (MJF Dyed Black) or FDM PLA/PETG (~$10 bench pull & pogo test slice)
      Features : {spec.DOCK_TEST_COUPON_SPEC['width_mm']:.1f} x {spec.DOCK_TEST_COUPON_SPEC['depth_mm']:.1f} x {spec.DOCK_TEST_COUPON_SPEC['height_mm']:.1f} mm 1:1 front dock slice (49.0 mm rear bay fits production {spec.KEEPER_WIDTH_MM:.1f} mm steel keeper).

  [6] 07-cover-glass/OWO-V3-GLS-001.step + .pdf + OWO-V3-GLS-001-bezel-mask.dxf/.svg + DRAWING-NOTES.txt
      Material : Chemically Strengthened Aluminosilicate Glass ({spec.DISPLAY_COVER_GLASS_WIDTH_MM:.2f} x {spec.DISPLAY_COVER_GLASS_HEIGHT_MM:.2f} x {spec.DISPLAY_COVER_GLASS_THICKNESS_MM:.2f} +/- {spec.DISPLAY_COVER_GLASS_THICKNESS_TOL_MM:.2f} mm, R{spec.DISPLAY_COVER_GLASS_CORNER_RADIUS_MM:.2f})
      Bezel    : Side-B opaque matte-black silkscreen ink (OD>=4.0), viewing aperture {cots_cut_templates.COVER_GLASS_APERTURE_WIDTH_MM:.2f} x {cots_cut_templates.COVER_GLASS_APERTURE_HEIGHT_MM:.2f} mm framing 48.96 x 36.72 mm active area.
      Sourcing : Custom optical glass fab (~$150-$300 NRE, 2-3 wk lead time, $3.50/ea @ qty 10-25, $1.80/ea @ qty 100; order +20% spares).

  [7] 08-cots-cut-templates/ (Silicone Foot, Poron Pads & VHB Frame DXFs + CUT-TEMPLATE-NOTES.txt)
      Foot Lot : MANDATORY SAME-SHEET-LOT CUTTING of OWO-V3-FOOT-001-silicone-foot.dxf & OWO-PAD-FOOT-001-silicone-foot.dxf
                 from 1/16" (1.59 mm) 50A matte-black silicone w/ factory silicone PSA (0.20 mm/side perimeter relief,
                 46.0 x 35.0 mm central anti-rock relief, 2x Ø6.0 mm EVT H1/H2 screw-access cutouts — zero peeling to service).
      Preload  : 1.00 mm Rogers PORON 4701-30 AMOLED backing (OWO-V3-PORON-AMOLED-001.dxf) + 2x stacked 1.00 mm (2.00 mm)
                 speaker ceiling-rib preload pads (OWO-V3-PORON-SPK-PRELOAD-001.dxf) + 0.25 mm 3M VHB 4914 frame (OWO-V3-VHB-AMOLED-001.dxf).

2. BOXED CRITICAL TOLERANCES (2D ENGINEERING DRAWINGS)
--------------------------------------------------------------------------------
  - Path B Stepped AMOLED Pocket ({spec.DISPLAY_RAMP_ANGLE_DEG:.1f} +/- 0.1 deg ramp):
      Tier-1 cover-glass ledge: {spec.DISPLAY_OUTER_POCKET_WIDTH_MM:.2f} +/- 0.05 x {spec.DISPLAY_OUTER_POCKET_HEIGHT_MM:.2f} +/- 0.05 x {spec.DISPLAY_OUTER_POCKET_DEPTH_MM:.2f} +/- 0.03 mm (R{spec.DISPLAY_OUTER_POCKET_CORNER_RADIUS_MM:.2f} corners)
      Cover glass + VHB stack : {spec.DISPLAY_COVER_GLASS_WIDTH_MM:.2f} x {spec.DISPLAY_COVER_GLASS_HEIGHT_MM:.2f} x {spec.DISPLAY_COVER_GLASS_THICKNESS_MM:.2f} +/- {spec.DISPLAY_COVER_GLASS_THICKNESS_TOL_MM:.2f} mm glass (R{spec.DISPLAY_COVER_GLASS_CORNER_RADIUS_MM:.2f}) + {spec.DISPLAY_VHB_THICKNESS_MM:.2f} +/- {spec.DISPLAY_VHB_THICKNESS_TOL_MM:.3f} mm 3M VHB 4914
      Tier-2 AMOLED cradle    : {spec.DISPLAY_INNER_CRADLE_WIDTH_MM:.2f} +/- 0.05 x {spec.DISPLAY_INNER_CRADLE_HEIGHT_MM:.2f} +/- 0.05 x {spec.DISPLAY_INNER_CRADLE_DEPTH_MM:.2f} +/- 0.05 mm ({spec.DISPLAY_PORON_THICKNESS_MM:.2f} mm Poron; Note 7 rear gap {stackups['amoled_tier2_rear_gap']['wc_min_gap_mm']:.3f} mm WC > 0.30 mm; {stackups['amoled_tier2_rear_gap']['nom_poron_compression_pct']:.1f}% nom / [{stackups['amoled_tier2_rear_gap']['rss_min_poron_compression_pct']:.1f}%, {stackups['amoled_tier2_rear_gap']['rss_max_poron_compression_pct']:.1f}%] RSS / {stackups['amoled_tier2_rear_gap']['wc_min_poron_compression_pct']:.1f}% WC-min > 0% zero rattle)
      Flushness RSS           : +/-{stackups['amoled_path_b_flushness']['rss_mm']:.3f} mm ({stackups['amoled_path_b_flushness']['nominal_step_mm']:+.3f} mm nominal micro-recess)
  - Front 5-Pin Magnetic Pogo Dock (ADR-0012, Locked 1:1 w/ #11 OwO Pad):
      Alignment recess        : {spec.DOCK_RECESS_WIDTH_MM:.2f} +0.05/-0.00 x {spec.DOCK_RECESS_HEIGHT_MM:.2f} +0.05/-0.00 x {spec.DOCK_RECESS_DEPTH_MM:.2f} +0.05/-0.00 mm (Z={spec.DOCK_RECESS_Z_MIN_MM:.2f}..{spec.DOCK_RECESS_Z_MAX_MM:.2f}, R{spec.DOCK_RECESS_CORNER_RADIUS_MM:.2f} top/R{spec.DOCK_RECESS_BOTTOM_CORNER_RADIUS_MM:.2f} bottom/R{spec.DOCK_RECESS_NOTCH_CORNER_RADIUS_MM:.2f} notch)
                                Explicitly notched across X in [-{spec.DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM:.2f}, +{spec.DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM:.2f}] down to Z={spec.DOCK_RECESS_POGO_NOTCH_Z_MIN_MM:.2f} mm!
      5-Pin Pogo Cutout       : {spec.POGO_CUTOUT_WIDTH_MM:.2f} +/- 0.05 mm W (X in [-6.90, +6.90]) x Z in [{spec.POGO_CUTOUT_Z_MIN_MM:.2f}, {spec.POGO_CUTOUT_Z_MAX_MM:.2f}] (R{spec.POGO_CUTOUT_CORNER_RADIUS_MM:.2f} corners)
                                Centered on Mill-Max 829-22-005 contact CL Z_pogo = {spec.POGO_CONTACT_CENTERLINE_Z_MM:.2f} mm (insulator top {spec.POGO_INSULATOR_TOP_Z_MM:.2f} mm).
      Axial Mated Stroke      : Terminal PTH Y={pogo_comp['terminal_pth_world_y_mm']:.3f} <-> Pad 399 target Y={pogo_comp['pad_target_world_y_mm']:.3f} -> {pogo_comp['nominal_compression_mm']:.3f} mm nom (RSS [{pogo_comp['rss_min_mm']:.3f}, {pogo_comp['rss_max_mm']:.3f}] mm).
      Captive Magnet Channels : 2x at X = +/-{spec.MAGNET_X_OFFSET_MM:.2f} +/- 0.05 mm, Z_center = {spec.MAGNET_Z_CENTER_MM:.2f} mm (milled from -Z, R{spec.MAGNET_CHANNEL_CORNER_RADIUS_MM:.2f} corners + swept R{spec.MAGNET_CHANNEL_DOGBONE_RADIUS_MM:.2f} front X-dogbones, 7.61:1 L/D Ø1.60 mm long-reach carbide finish endmill)
                                Width {spec.MAGNET_CHANNEL_WIDTH_MM:.2f} +0.05/-0.00 mm, Depth {spec.MAGNET_CHANNEL_DEPTH_MM:.2f} +/- 0.05 mm, Ceiling Z = {spec.MAGNET_CHANNEL_TOP_Z_MM:.2f} +/- 0.05 mm
                                Front solid 6061-T6 skin: {spec.MAGNET_FRONT_SKIN_MM:.2f} +/- 0.05 mm (HIGH CHATTER RISK at 7.61:1 L/D: use light radial climb-mill finish pass; inspect skin thickness from Datum B Y=1.00 mm recess floor via ultrasonic / pin-gauge; 0.0000 mm^3 flush N52 seating!).
      Radial Pogo Alignment   : 2D RSS +/-{stackups['pogo_radial_alignment']['rss_mm']:.3f} mm (X +/-{stackups['pogo_radial_alignment']['x_rss_mm']:.3f} / Z +/-{stackups['pogo_radial_alignment']['z_rss_mm']:.3f} mm RSS; X WC +/-{stackups['pogo_radial_alignment']['x_wc_mm']:.3f} mm, Z 10-term WC +/-{stackups['pogo_radial_alignment']['z_wc_mm']:.3f} mm; allowable +/-0.381 mm RSS w/ controlled 1.60 +/- 0.10 mm FR-4 + OWO-JIG-POGO-EVT jig).
  - Rear Micro-Dot Speaker Grille & Same Sky CES-693118-34L200:
      Grille zone             : X in [-24.0, +24.0], Z in [18.5, 38.5], {grille_count}x Ø{spec.REAR_GRILLE_HOLE_DIAMETER_MM:.2f} +/- 0.05 mm
                                staggered hex pitch {spec.REAR_GRILLE_HEX_PITCH_MM:.2f} mm (min ligament 0.70 mm).
                                DEBURR NOTE: Use sacrificial internal backing plug when drilling 215x Ø1.50 mm holes through 1.50 mm rear web AND perform internal exit-burr removal so factory T1.0 mm speaker EVA gasket seals flat with zero puncture.
      Local rear web          : {spec.REAR_LOCAL_WEB_THICKNESS_MM:.2f} +/- 0.10 mm (Y_inner = {spec.REAR_INNER_WEB_Y_MM:.2f} mm open to Z={spec.DIFFUSER_TOP_Z_MM:.2f} mm -> 0 undercuts).
      Speaker clearances      : +{clearances['normal_to_inner_ramp_mm']:.2f} mm normal to 35 deg ramp, +{clearances['to_inner_ceiling_mm']:.2f} mm ceiling,
                                +{clearances['side_x_per_side_mm']:.2f} mm/side X, +{clearances['above_usbc_overmold_portal_mm']:.2f} mm above USB-C arches,
                                +{clearances['above_mated_jst_gh_mm']:.2f} mm above mated JST SM02B-GHS-TB.
  - Dual Rear USB-C Ports (X = +/-14.00 +/- 0.05 mm, GCT USB4105 true Z = {spec.REAR_USBC_Z_CENTER_MM:.2f} +/- 0.05 mm):
      Overmold arches         : 2x {spec.REAR_USBC_PORTAL_WIDTH_MM:.2f} mm W bottom-open arches (Z={spec.DIFFUSER_TOP_Z_MM:.2f}..{spec.REAR_USBC_PORTAL_TOP_Z_MM:.2f} mm, R{spec.REAR_USBC_PORTAL_TOP_RADIUS_MM:.2f} top corners) aligned to split open-top Brass Base U-cradles.
"""


def _build_per_part_drawing_notes(grille_count: int) -> dict[str, str]:
    hold = f"*** {spec.GATE1_HOLD_BANNER} ***\n\n"
    h1_x, h1_y = spec.PCB_MOUNTING_HOLES_WORLD_XY_MM[0]
    h3_x, h3_y = spec.PCB_MOUNTING_HOLES_WORLD_XY_MM[2]
    rc_x, rc_y = spec.REAR_CORNER_SCREW_XY_MM[0]
    dw_x, dw_y = spec.SHELL_TO_BASE_DOWEL_XY_MM[0]
    light_bar_z670_rss = spec.compute_tolerance_stackups()["light_bar_z670_step"]["relative_rss_mm"]
    return {
        "02-cnc-aluminum-shell/DRAWING-NOTES.txt": hold + f"""PART NUMBER : OWO-V3-SHL-001 (Rev A — Preliminary Datasheet-Locked)
PART NAME   : OwO Terminal S1-Audio (V3) Upper Enclosure Shell
MATERIAL    : Aluminum 6061-T6 (82 x 72 x 54 mm billet)
FINISH      : #120-#150 Glass Bead Blast + Type II Matte Black Anodize (same tank batch as OWO-PAD-SHL-001)
DATUMS      : A = Bottom Rim Z={spec.DIFFUSER_TOP_Z_MM:.2f} (flatness 0.03) | B = Front Dock Y=0.00 (perp 0.05|A) | C = X=0.00
CNC PROCESS : 5-Axis CNC (3+2 indexed) + soft-jaw flip covering all 6 tool orientations (-Z, +Z, 35.0 deg ramp, -Y, +Y, +/-X; 0 undercuts):
              Op 1 (-Z cavity w/ beveled R{spec.CAVITY_INTERNAL_FILLET_MM:.1f} rear / R{spec.CAVITY_FRONT_CORNER_FILLET_MM:.1f} front corners, webbed H1/H2 Z>={spec.SHELL_M25_BOSS_Z_MIN_MM:.2f}, keeper/rear-corner M1.4 bosses, dowels, magnet channels, open rear web);
              Op 2 (soft-jaw flip + 3+2 indexed: +Z crown, 35.0 deg Path B AMOLED pocket R{spec.DISPLAY_OUTER_POCKET_CORNER_RADIUS_MM:.2f} + FPC slot R{spec.DISPLAY_FPC_SLOT_CORNER_RADIUS_MM:.1f}, -Y front notched recess R{spec.DOCK_RECESS_BOTTOM_CORNER_RADIUS_MM:.1f}/R{spec.DOCK_RECESS_NOTCH_CORNER_RADIUS_MM:.1f} + pogo slot R{spec.POGO_CUTOUT_CORNER_RADIUS_MM:.2f}, +Y rear USB-C bottom-open arches + {grille_count}x hex grille, +/-X 6x flank ribs).
THREADS     : 2x Front H1/H2 M2.5x0.45-6H depth {spec.SHELL_M25_THREAD_DEPTH_MM:.1f} (Ø{spec.SHELL_M25_TAP_DRILL_MM:.2f} x {spec.SHELL_M25_DRILL_DEPTH_MM:.1f}) at (+/-{abs(h1_x):.2f}, {h1_y:.2f}) [Z-stop {spec.SHELL_M25_BOSS_Z_MIN_MM:.2f} mm]
              2x Rear Corner M1.4x0.30-6H depth {spec.REAR_CORNER_THREAD_DEPTH_MM:.1f} [2.50xD] (Ø{spec.REAR_CORNER_TAP_DRILL_MM:.2f} x {spec.REAR_CORNER_DRILL_DEPTH_MM:.1f}) at (+/-{abs(rc_x):.2f}, {rc_y:.2f}) [>=1.00 mm wall]
              2x Keeper M2.0x0.4-6H depth 4.5 (Ø{spec.KEEPER_BOSS_TAP_DRILL_MM:.2f} x 6.0) at (+/-{abs(spec.KEEPER_SCREW_X_COORDS_MM[0]):.2f}, {spec.KEEPER_SCREW_Y_MM:.2f})
DOWEL BORES : 2x Ø{spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM:.2f} H7 (+0.010/-0.000) depth {spec.SHELL_TO_BASE_DOWEL_SHELL_BORE_DEPTH_MM:.1f} at (+/-{abs(dw_x):.2f}, {dw_y:.2f}) — MASK BEFORE ANODIZE OR POST-ANODIZE REAM to Ø2.00 H7 for COTS {spec.SHELL_TO_BASE_DOWEL_PIN_SPEC} slip-fit.
GRILLE BURR : {grille_count}x Ø{spec.REAR_GRILLE_HOLE_DIAMETER_MM:.2f} staggered-hex rear grille (1.50 mm web, 0.70 mm ligament): use sacrificial internal backing & remove all internal exit burrs before bead-blast/anodize.
MAGNET SKIN : {spec.MAGNET_FRONT_SKIN_MM:.2f} +/- 0.05 mm blind front magnet skin (7.61:1 L/D Ø1.60 mm long-reach carbide finish endmill): HIGH CHATTER RISK — light radial climb-mill finish pass required; inspect skin thickness from Datum B (Y=1.00 mm recess floor) via ultrasonic / pin-gauge.
CRITICAL    : {spec.DISPLAY_OUTER_POCKET_DEPTH_MM:.2f} +/- 0.03 mm Path B glass shelf;
              {spec.DOCK_RECESS_WIDTH_MM:.2f} +0.05/-0.00 x {spec.DOCK_RECESS_HEIGHT_MM:.2f} +0.05/-0.00 x {spec.DOCK_RECESS_DEPTH_MM:.2f} +0.05/-0.00 notched at X=[-{spec.DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM:.2f},+{spec.DOCK_RECESS_POGO_NOTCH_HALF_WIDTH_MM:.2f}];
              {spec.POGO_CUTOUT_WIDTH_MM:.2f} x {spec.POGO_CUTOUT_Z_MAX_MM - spec.POGO_CUTOUT_Z_MIN_MM:.2f} mm (R{spec.POGO_CUTOUT_CORNER_RADIUS_MM:.2f}) 5-pin pogo slot (Z={spec.POGO_CUTOUT_Z_MIN_MM:.2f}..{spec.POGO_CUTOUT_Z_MAX_MM:.2f}, CL Z_pogo={spec.POGO_CONTACT_CENTERLINE_Z_MM:.2f} mm); RACK INSIDE TAPPED HOLES ONLY.
""",
        "03-cnc-weighted-base/DRAWING-NOTES.txt": hold + f"""PART NUMBER : OWO-V3-BAS-001 (Rev A — Preliminary Datasheet-Locked)
PART NAME   : OwO Terminal S1-Audio (V3) Satin-Brass Weighted Base
MATERIAL    : C36000 Free-Machining Brass
FINISH      : #120 Glass Bead Blast + Matte Clear Anti-Tarnish Lacquer
ESD MASK    : MASK/KEEP BARE CONDUCTIVE BRASS (NO clear anti-tarnish lacquer) on H4 standoff top seating face (+{abs(h3_x):.2f}, {h3_y:.2f} mm, Z={spec.PCB_Z_BOTTOM_MM:.2f} mm) and H4 M2.5x0.45-6H thread (plug prior to lacquer or chase bare) so H4 PTH GND forms a conductive single-point chassis ESD ground.
DATUMS      : A = Top Diffuser Seating Ledge Z={spec.BRASS_SKIRT_TOP_Z_MM:.2f} (flatness 0.025) | B = Front Edge Y=0.00
3-AXIS OPS  : Pure 2-Setup CNC: Setup 1 (+Z centering lip, ballast Z={spec.BRASS_BALLAST_TOP_Z_MM:.2f}, RF & pogo relief pockets, 4x standoffs, H3/H4 taps, 2x blind reamed Ø{spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM:.2f} P7/M7 x {spec.SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM:.2f} press-fit dowel bores, 2x solid {spec.PCB_FRONT_DATUM_STOP_WIDTH_MM:.1f}x{spec.PCB_FRONT_DATUM_STOP_THICKNESS_MM:.2f}x{spec.PCB_FRONT_DATUM_STOP_HEIGHT_MM:.1f} PCB front datum pads, split open-top USB-C U-cradles);
              Setup 2 (-Z underside {spec.SILICONE_FOOT_POCKET_WIDTH_MM:.1f}x{spec.SILICONE_FOOT_POCKET_DEPTH_Y_MM:.1f}x{spec.SILICONE_FOOT_POCKET_DEPTH_MM:.2f} silicone foot pocket + 2x H1/H2 M2.5 CBOREs Ø5.00x1.70 + 2x rear-corner M1.4 CBOREs Ø{spec.REAR_CORNER_CBORE_DIAMETER_MM:.2f}x{spec.REAR_CORNER_CBORE_DEPTH_MM:.2f}).
DOWEL PINS  : Press-fit 2x COTS {spec.SHELL_TO_BASE_DOWEL_PIN_SPEC} pins into Ø{spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM:.2f} P7/M7 x {spec.SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM:.2f} mm blind bores (leaves {spec.BRASS_SKIRT_HEIGHT_MM - spec.SHELL_TO_BASE_DOWEL_BASE_BORE_DEPTH_MM:.2f} mm solid brass floor above Z=1.00 mm; NO monolithic brass pins).
CRITICAL    : Exterior skirt {spec.BRASS_SKIRT_HEIGHT_MM:.2f} +/- 0.03 mm (Z={spec.BRASS_SKIRT_BOTTOM_Z_MM:.2f}..{spec.BRASS_SKIRT_TOP_Z_MM:.2f}); foot pocket {spec.SILICONE_FOOT_POCKET_DEPTH_MM:.2f} +/- 0.03 mm;
              PCB standoff top Z = {spec.PCB_Z_BOTTOM_MM:.2f} +/- 0.05 mm; H3/H4 tapped M2.5x0.45-6H depth 3.5 (Ø2.05 x 4.5) at (+/-{abs(h3_x):.2f}, {h3_y:.2f});
              -X RF pocket {spec.BRASS_RF_POCKET_WIDTH_MM:.1f}x{spec.BRASS_RF_POCKET_DEPTH_MM:.1f} mm floor Z <= {spec.BRASS_RF_POCKET_FLOOR_Z_MM:.2f} mm; front pogo tail pocket {spec.BRASS_POGO_POCKET_WIDTH_MM:.1f}x10.0 mm floor Z <= {spec.BRASS_POGO_POCKET_FLOOR_Z_MM:.2f} mm.
THERMAL TIM : Keep ballast pad zone X=[{spec.THERMAL_TIM_PAD_X_MIN_MM:+.2f}, {spec.THERMAL_TIM_PAD_X_MAX_MM:+.2f}], Y=[{spec.THERMAL_TIM_PAD_Y_MIN_MM:.2f}, {spec.THERMAL_TIM_PAD_Y_MAX_MM:.2f}] at Z={spec.BRASS_BALLAST_TOP_Z_MM:.2f} +/- {spec.THERMAL_TIM_PAD_CNC_STEP_TOL_MM:.2f} mm (ref. Z={spec.PCB_Z_BOTTOM_MM:.2f} mm PCB standoffs) flat, burr-free, and free of debris/oil for {spec.THERMAL_TIM_PAD_WIDTH_MM:.1f}x{spec.THERMAL_TIM_PAD_DEPTH_MM:.1f}x{spec.THERMAL_TIM_PAD_THICKNESS_MM:.2f} mm {spec.THERMAL_TIM_PAD_CONDUCTIVITY_W_MK:.1f} W/m·K silicone TIM pad ({spec.THERMAL_TIM_PAD_SKU}; 2nd src {spec.THERMAL_TIM_PAD_ALT_SKU}).
""",
        "04-diffuser-rim/DRAWING-NOTES.txt": hold + f"""PART NUMBER : OWO-V3-DIF-001 (Rev A — Preliminary Datasheet-Locked)
PART NAME   : OwO Terminal S1-Audio (V3) Coplanar Smoky PC Diffuser Rim
MATERIAL    : Smoky-Grey Translucent Polycarbonate (~35-45% T)
ESC CONTROL : BAN anaerobic threadlockers (Loctite, cyanoacrylates) and oil/ester-based CNC coolants; machine with PC-compatible water-soluble coolant or air-mist only.
ANNEAL      : MANDATORY 120 C x 2 hr post-machining stress-relief anneal (slow oven cool <=20 C/hr) before bead frost.
FINISH      : MASK top (Z={spec.DIFFUSER_BODY_TOP_Z_MM:.2f} mm) and bottom (Z={spec.DIFFUSER_BOTTOM_Z_MM:.2f} mm) Z-mating faces before #220 Matte Bead Frost on exterior vertical walls only (DO NOT GLOSS VAPOR-POLISH!).
Z-STOPS     : Fastener preload is carried metal-to-metal by 4x integral brass Z-stop pads (Z={spec.DIFFUSER_BOTTOM_Z_MM:.2f}..{spec.DIFFUSER_TOP_Z_MM:.2f} mm) on OWO-V3-BAS-001; diffuser floats with +{spec.DIFFUSER_AXIAL_FLOAT_CLEARANCE_MM:.2f} mm nominal axial clearance (ZERO clamping through bare PC).
CRITICAL    : Machined height {spec.DIFFUSER_BODY_HEIGHT_MM:.2f} +/- {spec.PLINTH_DIFFUSER_PC_TOL_MM:.2f} mm (ISO 2768-c) inside Z={spec.DIFFUSER_BOTTOM_Z_MM:.2f}..{spec.DIFFUSER_TOP_Z_MM:.2f} mm coplanar aperture (+/-{light_bar_z670_rss:.3f} mm realistic COTS RSS step vs OwO Pad);
              Outer {spec.DIFFUSER_OUTER_WIDTH_MM:.2f} x {spec.DIFFUSER_OUTER_DEPTH_MM:.2f} +/- 0.08 mm ({spec.DIFFUSER_INSET_MM:.2f} mm inset); Inner {spec.DIFFUSER_INNER_WIDTH_MM:.2f} x {spec.DIFFUSER_INNER_DEPTH_MM:.2f} +/- 0.08 mm ({spec.DIFFUSER_THERMAL_RADIAL_CLEARANCE_MM:.2f} mm/side CTE slip onto Brass lip);
              2x Ø{spec.SHELL_TO_BASE_DOWEL_DIAMETER_MM + 0.05:.2f} inner-open front dowel U-reliefs at (+/-{abs(dw_x):.2f}, {dw_y:.2f}) (>=1.125 mm outer PC wall); 2x Ø{spec.REAR_CORNER_CLEARANCE_DRILL_MM:.2f} rear M1.4 clearance holes at (+/-{abs(rc_x):.2f}, {rc_y:.2f}) (>=1.00 mm PC wall);
              2x inner front-wall datum-pad relief pockets ({spec.DIFFUSER_DATUM_POCKET_WIDTH_MM:.2f} mm W, Y>={spec.DIFFUSER_DATUM_POCKET_Y_MIN_MM:.2f}, R{spec.DIFFUSER_DATUM_POCKET_CORNER_RADIUS_MM:.2f}) at X=+/-{abs(spec.PCB_FRONT_DATUM_STOP_XY_MM[0][0]):.2f} + 4x inner brass Z-stop relief pockets (0.15 mm/side CTE slip, >=1.05 mm outer PC wall).
""",
        "05-steel-keeper/DRAWING-NOTES.txt": keeper_flat_pattern.render_keeper_drawing_notes(
            hold_banner=keeper_flat_pattern.KEEPER_GATE1_HOLD_BANNER,
            width_mm=spec.KEEPER_WIDTH_MM,
            height_mm=spec.KEEPER_HEIGHT_MM,
            flange_depth_mm=spec.KEEPER_FLANGE_DEPTH_MM,
            thickness_mm=spec.KEEPER_THICKNESS_MM,
            inner_bend_radius_mm=spec.KEEPER_INNER_BEND_RADIUS_MM,
            notch_width_mm=spec.KEEPER_POGO_NOTCH_WIDTH_MM,
            notch_height_mm=spec.KEEPER_POGO_NOTCH_HEIGHT_MM,
            notch_corner_radius_mm=spec.KEEPER_POGO_NOTCH_CORNER_RADIUS_MM,
            hole_x_offset_mm=abs(spec.KEEPER_SCREW_X_COORDS_MM[0]),
            hole_oml_offset_mm=spec.KEEPER_SCREW_OML_OFFSET_MM,
            hole_diameter_mm=spec.KEEPER_SCREW_CLEARANCE_DRILL_MM,
            k_factor=spec.KEEPER_K_FACTOR,
        ),
        "05-mjf-prototype/PRINT-NOTES.txt": hold + f"""PART NUMBER : OWO-V3-SHL-001-MJF (OwO Terminal S1-Audio V3 EVT MJF Prototype Shell)
FILES       : OWO-V3-SHL-001-MJF.3mf (preferred), OWO-V3-SHL-001-MJF.stl, OWO-V3-SHL-001-MJF.step
PROCESS     : PCBWay 3D Printing — HP Multi Jet Fusion PA12 (Nylon 12), Dyed Black, glass bead-blasted (NO vapor smoothing).
              Standard tolerance +/-0.20 mm (min 0.3%). All walls >= {spec.MJF_SHELL_SPEC['min_wall_mm']:.2f} mm; mating clearances widened +{spec.MJF_CLEARANCE_PER_SIDE_MM:.2f} mm/side over CNC.
HEAT-SET    : (1) Front PCB H1/H2 bosses (+/-30.50, 8.68 mm): 2x M2.5 brass heat-set inserts
                  MPN: McMaster-Carr 94180A321 (M2.5x0.45, L=3.8 mm, OD=4.6 mm) OR CNC Kitchen M2.5x4.0 Standard / Ruthex M2.5x5.7
                  Pilot bore: Ø{spec.MJF_SHELL_SPEC['m25_heatset_pilot_mm']:.2f} mm x {spec.MJF_SHELL_SPEC['m25_pilot_depth_mm']:.2f} mm deep in Ø{spec.MJF_SHELL_SPEC['m25_boss_od_mm']:.2f} mm boss (1.20 mm wall).
              (2) Steel keeper (OWO-MAG-001) bosses (+/-16.50, Y={spec.MJF_SHELL_SPEC['keeper_screw_y_mm']:.2f} mm): 2x M2 short brass heat-set inserts
                  MPN: McMaster-Carr 94180A311 (M2x0.4, L=3.0 mm, OD=3.6 mm) OR CNC Kitchen M2x3.0 Short
                  Pilot bore: Ø{spec.MJF_SHELL_SPEC['m2_heatset_pilot_mm']:.2f} mm x {spec.MJF_SHELL_SPEC['m2_keeper_pilot_depth_mm']:.2f} mm deep in Ø{spec.MJF_SHELL_SPEC['m2_keeper_boss_od_mm']:.2f} mm bend-clear boss (0.81 mm wall).
REAR SCREWS : 2x Rear-corner PA12 thread-forming screws (+/-{abs(spec.REAR_CORNER_SCREW_XY_MM[0][0]):.2f}, {spec.REAR_CORNER_SCREW_XY_MM[0][1]:.2f} mm): M1.4 thread-forming for thermoplastics
              (e.g., EJOT DELTA PT 14x8 / BN 13262 or M1.4x0.30 self-tapping; supersedes earlier M1.6 Ø1.40 mm draft per #182 beveled rear-corner update).
              Pilot bore: Ø{spec.MJF_SHELL_SPEC['rear_corner_pilot_mm']:.2f} mm x {spec.REAR_CORNER_DRILL_DEPTH_MM:.2f} mm deep (install gently; do not over-torque PA12).
MAGNET PULL : MJF blind magnet front skin is {spec.MJF_SHELL_SPEC['magnet_front_skin_mm']:.2f} mm (vs {spec.MAGNET_FRONT_SKIN_MM:.2f} mm CNC 6061-T6).
              Paired with OWO-PAD-SHL-001-MJF (0.95 mm skin), the combined MJF skin gap is 1.80 mm (0.85 mm + 0.95 mm)
              vs. 1.00 mm CNC (0.50 mm + 0.50 mm). Expect reduced magnetic bench pull force on MJF prints; use CNC coupons
              (OWO-V3-COUPON-001 + OWO-PAD-COUPON-001) or a 1.00 mm shim fixture for final 1.0-1.5 kgf pull signoff.
""",
        "06-dock-test-coupon/PRINT-NOTES.txt": hold + f"""PART NUMBERS: OWO-V3-COUPON-001-MJF (.step/.stl/.3mf) — MJF PA12 / FDM PLA/PETG Gate 1 #22 Bench Coupon (USE FOR 3D PRINTING)
              OWO-V3-COUPON-001     (.step/.stl/.pdf) — CNC 6061-T6 Reference Coupon (0.50 mm skin, Ø1.60 mm M2 tap, 0.10 mm/side slip)
ENVELOPE    : {spec.DOCK_TEST_COUPON_SPEC['width_mm']:.1f} x {spec.DOCK_TEST_COUPON_SPEC['depth_mm']:.1f} x {spec.DOCK_TEST_COUPON_SPEC['height_mm']:.1f} mm (Z={spec.DOCK_TEST_COUPON_SPEC['z_min_mm']:.2f}..{spec.DOCK_TEST_COUPON_SPEC['z_max_mm']:.2f} mm, mates OWO-PAD-COUPON-001-MJF)
PROCESS     : (1) PCBWay HP Multi Jet Fusion PA12 (Dyed Black, bead-blasted, ~$10, +/-0.20 mm tolerance); OR
              (2) Bench FDM fallback: 0.12 mm layer height, 0.40 mm nozzle, PLA or PETG, 4 perimeters, 25-30% gyroid infill,
                  print flat on Datum A (Z={spec.DOCK_TEST_COUPON_SPEC['z_min_mm']:.2f} mm) with NO supports inside magnet pockets.
HEAT-SET    : 2x M2 short brass heat-set inserts for OWO-MAG-001 steel keeper (+/-16.50, Y={spec.MJF_SHELL_SPEC['keeper_screw_y_mm']:.2f} mm):
              MPN: McMaster-Carr 94180A311 (M2x0.4, L=3.0 mm, OD=3.6 mm) OR CNC Kitchen M2x3.0 Short
              Pilot bore: Ø{spec.MJF_SHELL_SPEC['m2_heatset_pilot_mm']:.2f} mm x {spec.MJF_SHELL_SPEC['m2_keeper_pilot_depth_mm']:.2f} mm deep in Ø{spec.MJF_SHELL_SPEC['m2_keeper_boss_od_mm']:.2f} mm bend-clear boss (0.81 mm wall).
              (Terminal full-shell H1/H2 uses M2.5 McMaster 94180A321 Ø4.00 x 7.00 mm pilot and rear corners use M1.4 Ø1.20 mm PA12 thread-forming; not present on front-dock coupon slice.)
SLIP FIT    : MJF notched recess ({spec.MJF_SHELL_SPEC['dock_recess_width_mm']:.2f} mm W, Z={spec.MJF_SHELL_SPEC['dock_recess_z_min_mm']:.2f}..{spec.MJF_SHELL_SPEC['dock_recess_z_max_mm']:.2f} mm, depth {spec.MJF_SHELL_SPEC['dock_recess_depth_mm']:.2f} mm)
              provides 0.46 mm/side X, 0.46 mm bottom Z, and 0.36 mm top Z slip (>= 0.25 mm/side) against OWO-PAD-COUPON-001-MJF so MJF/FDM prints mate zero-bind.
BENCH TESTS : (1) Verify 5-pin Mill-Max 829-22-005 <-> 399-10-105 alignment & 0.25-1.25 mm compression stroke (nominal 0.699 mm);
              (2) Verify zero-bind tongue/recess mating and OWO-MAG-001 bolted keeper retention with 2x Ø8.0x3.0 mm N52 magnets;
              (3) MAGNET PULL NOTE: MJF combined skin gap is 1.80 mm (0.85 mm Terminal + 0.95 mm Pad) vs. 1.00 mm CNC (0.50 mm + 0.50 mm),
                  yielding reduced bench pull force on MJF/FDM prints. Use CNC coupons (OWO-V3-COUPON-001 + OWO-PAD-COUPON-001) or a 1.00 mm shim test for final 1.0-1.5 kgf pull signoff.
""",
        "07-cover-glass/DRAWING-NOTES.txt": cots_cut_templates.render_cover_glass_drawing_notes(
            hold_banner=spec.GATE1_HOLD_BANNER,
            glass_width_mm=spec.DISPLAY_COVER_GLASS_WIDTH_MM,
            glass_height_mm=spec.DISPLAY_COVER_GLASS_HEIGHT_MM,
            glass_thickness_mm=spec.DISPLAY_COVER_GLASS_THICKNESS_MM,
            glass_thickness_tol_mm=spec.DISPLAY_COVER_GLASS_THICKNESS_TOL_MM,
            glass_corner_radius_mm=spec.DISPLAY_COVER_GLASS_CORNER_RADIUS_MM,
        ),
        "08-cots-cut-templates/CUT-TEMPLATE-NOTES.txt": cots_cut_templates.render_terminal_cut_template_notes(),
    }


def _build_cost_manifest(
    masses_g: dict[str, float],
    grille_count: int,
    mass_source: str,
) -> dict[str, Any]:
    parts = [
        {
            "part_number": "OWO-V3-SHL-001",
            "folder": "02-cnc-aluminum-shell",
            "name": "CNC 6061-T6 Matte-Black Anodized Top Shell",
            "material": "6061-T6 Aluminum",
            "process": "5-Axis CNC (3+2 indexed) + soft-jaw flip (6 tool orientations, 0 undercuts)",
            "envelope_mm": [spec.TERMINAL_WIDTH_MM, spec.TERMINAL_DEPTH_MM, spec.TERMINAL_HEIGHT_MM - spec.DIFFUSER_TOP_Z_MM],
            "mass_g": masses_g["OWO-V3-SHL-001"],
            "mass_source": mass_source,
            "grille_hole_count": grille_count,
            "drawing_pdf": "02-cnc-aluminum-shell/OWO-V3-SHL-001.pdf",
            "est_unit_usd_qty_10_25": 25.60,
            "est_unit_usd_qty_100": 20.40,
        },
        {
            "part_number": "OWO-V3-BAS-001",
            "folder": "03-cnc-weighted-base",
            "name": "CNC C36000 Satin-Brass Weighted Base",
            "material": "C36000 Brass",
            "process": "3-Axis CNC (Pure 2 setups, 0 undercuts)",
            "envelope_mm": [spec.TERMINAL_WIDTH_MM, spec.TERMINAL_DEPTH_MM, spec.BRASS_USBC_CRADLE_TOP_Z_MM - spec.BRASS_SKIRT_BOTTOM_Z_MM],
            "mass_g": masses_g["OWO-V3-BAS-001"],
            "mass_source": mass_source,
            "drawing_pdf": "03-cnc-weighted-base/OWO-V3-BAS-001.pdf",
            "est_unit_usd_qty_10_25": 11.30,
            "est_unit_usd_qty_100": 9.10,
        },
        {
            "part_number": "OWO-V3-DIF-001",
            "folder": "04-diffuser-rim",
            "name": "Coplanar Smoky Polycarbonate Diffuser Rim",
            "material": "Smoky Polycarbonate (#220 Matte Frost)",
            "process": "3-Axis CNC (2 setups)",
            "envelope_mm": [spec.DIFFUSER_OUTER_WIDTH_MM, spec.DIFFUSER_OUTER_DEPTH_MM, spec.DIFFUSER_HEIGHT_MM],
            "mass_g": masses_g["OWO-V3-DIF-001"],
            "mass_source": mass_source,
            "drawing_pdf": "04-diffuser-rim/OWO-V3-DIF-001.pdf",
            "est_unit_usd_qty_10_25": 1.50,
            "est_unit_usd_qty_100": 1.10,
        },
        {
            "part_number": "OWO-MAG-001",
            "folder": "05-steel-keeper",
            "name": "1018 Steel Bolted L-Flange Flux Keeper",
            "material": "AISI 1018 Steel + Electroless Ni",
            "process": "Fiber Laser + 90 deg R1.0 Press-Brake Bend (K=0.42)",
            "envelope_mm": [spec.KEEPER_WIDTH_MM, spec.KEEPER_FLANGE_DEPTH_MM, spec.KEEPER_HEIGHT_MM],
            "mass_g": masses_g["OWO-MAG-001"],
            "mass_source": mass_source,
            "drawing_pdf": "05-steel-keeper/OWO-MAG-001.pdf",
            "flat_pattern_dxf": "05-steel-keeper/OWO-MAG-001-flat.dxf",
            "drawing_notes": "05-steel-keeper/DRAWING-NOTES.txt",
            "est_unit_usd_qty_10_25": 0.75,
            "est_unit_usd_qty_100": 0.45,
        },
        {
            "part_number": "OWO-V3-COUPON-001",
            "folder": "06-dock-test-coupon",
            "name": "Gate 1 #22 Front Dock Bench Test Coupon (Proto Only)",
            "material": "HP PA12 (MJF) / PLA",
            "process": "MJF 3D Print (Non-Production Gate 1 Fixture)",
            "envelope_mm": [
                spec.DOCK_TEST_COUPON_SPEC["width_mm"],
                spec.DOCK_TEST_COUPON_SPEC["depth_mm"],
                spec.DOCK_TEST_COUPON_SPEC["height_mm"],
            ],
            "mass_g": masses_g["OWO-V3-COUPON-001"],
            "mass_source": mass_source,
            "drawing_pdf": "06-dock-test-coupon/OWO-V3-COUPON-001.pdf",
            "est_unit_usd_qty_10_25": 0.00,
            "est_unit_usd_qty_100": 0.00,
            "one_off_proto_est_usd": 10.00,
        },
        {
            "part_number": "OWO-V3-GLS-001",
            "folder": "07-cover-glass",
            "name": "Path B 2.41\" AMOLED Chemically Strengthened Optical Cover Glass",
            "material": "Chemically Strengthened Aluminosilicate Glass",
            "process": "CNC Ground + Micro-Chamfer + 2-Pass Side-B Matte-Black Silkscreen Bezel Mask",
            "bom_category": "display",
            "envelope_mm": [
                spec.DISPLAY_COVER_GLASS_WIDTH_MM,
                spec.DISPLAY_COVER_GLASS_HEIGHT_MM,
                spec.DISPLAY_COVER_GLASS_THICKNESS_MM,
            ],
            "mass_g": round(
                (
                    spec.DISPLAY_COVER_GLASS_WIDTH_MM * spec.DISPLAY_COVER_GLASS_HEIGHT_MM
                    - (4.0 - math.pi) * spec.DISPLAY_COVER_GLASS_CORNER_RADIUS_MM ** 2
                )
                * spec.DISPLAY_COVER_GLASS_THICKNESS_MM
                / 1000.0
                * spec.MATERIAL_DENSITY_G_CM3["ALUMINOSILICATE_GLASS"],
                2,
            ),
            "mass_source": mass_source,
            "step_file": "07-cover-glass/OWO-V3-GLS-001.step",
            "drawing_pdf": "07-cover-glass/OWO-V3-GLS-001.pdf",
            "bezel_mask_dxf": "07-cover-glass/OWO-V3-GLS-001-bezel-mask.dxf",
            "bezel_mask_svg": "07-cover-glass/OWO-V3-GLS-001-bezel-mask.svg",
            "drawing_notes": "07-cover-glass/DRAWING-NOTES.txt",
            "est_unit_usd_qty_10_25": 3.50,
            "est_unit_usd_qty_100": 1.80,
            "est_nre_usd": "150-300",
            "lead_time_weeks": "2-3",
        },
    ]
    cots = {
        "silicone_foot_pad_qty_10_25": 2.00,
        "poron_vhb_dp420_fasteners_qty_10_25": 1.50,
        "thermal_tim_pad_qty_10_25": 0.60,
        "silicone_foot_pad_qty_100": 1.45,
        "poron_vhb_dp420_fasteners_qty_100": 1.10,
        "thermal_tim_pad_qty_100": 0.30,
        "pressfit_dowel_pins": f"2x {spec.SHELL_TO_BASE_DOWEL_PIN_SPEC} (included in poron_vhb_dp420_fasteners lot)",
        "thermal_tim_pad": (
            f"1x {spec.THERMAL_TIM_PAD_SKU} ({spec.THERMAL_TIM_PAD_THICKNESS_MM:.2f} mm, "
            f"{spec.THERMAL_TIM_PAD_CONDUCTIVITY_W_MK:.1f} W/m·K silicone, cut "
            f"{spec.THERMAL_TIM_PAD_WIDTH_MM:.1f} x {spec.THERMAL_TIM_PAD_DEPTH_MM:.1f} mm; "
            f"2nd src: {spec.THERMAL_TIM_PAD_ALT_SKU})"
        ),
        "cut_templates_folder": "08-cots-cut-templates",
        "cut_templates": [
            "08-cots-cut-templates/OWO-V3-FOOT-001-silicone-foot.dxf",
            "08-cots-cut-templates/OWO-V3-PORON-AMOLED-001.dxf",
            "08-cots-cut-templates/OWO-V3-PORON-SPK-PRELOAD-001.dxf",
            "08-cots-cut-templates/OWO-V3-VHB-AMOLED-001.dxf",
            "08-cots-cut-templates/CUT-TEMPLATE-NOTES.txt",
        ],
    }
    enclosure_parts = [p for p in parts if p.get("bom_category") != "display"]
    custom_10_25 = round(sum(part["est_unit_usd_qty_10_25"] for part in enclosure_parts), 2)
    custom_100 = round(sum(part["est_unit_usd_qty_100"] for part in enclosure_parts), 2)
    total_10_25 = round(
        custom_10_25
        + cots["silicone_foot_pad_qty_10_25"]
        + cots["poron_vhb_dp420_fasteners_qty_10_25"]
        + cots["thermal_tim_pad_qty_10_25"],
        2,
    )
    total_100 = round(
        custom_100
        + cots["silicone_foot_pad_qty_100"]
        + cots["poron_vhb_dp420_fasteners_qty_100"]
        + cots["thermal_tim_pad_qty_100"],
        2,
    )

    return {
        "schema_version": "2.0",
        "issue": "#73",
        "engine": "build123d",
        "revision": "RevA-Preliminary-Datasheet-Locked",
        "gate1_hold": spec.GATE1_HOLD_BANNER,
        "locked_adrs": ["ADR-0002", "ADR-0006", "ADR-0011", "ADR-0012", "ADR-0014"],
        "parts": parts,
        "cots_enclosure_items_usd": cots,
        "cost_summary_usd": {
            "custom_fab_qty_10_25": custom_10_25,
            "qty_10_25_total_per_unit": total_10_25,
            "qty_100_total_per_unit": total_100,
            "bom_budget_target_qty_10_25": 43.25,
            "bom_budget_target_qty_100": 33.90,
            "notes": "Computed directly from parts + COTS; aligned to hardware/BOM.md ($42.50 enclosure/base/rim/foot/TIM/misc + $0.75 keeper/magnet set).",
        },
    }


def _build_verification_report_md(
    clearances: dict[str, float],
    stackups: dict[str, dict[str, float]],
    dfm: dict[str, Any],
    masses_g: dict[str, float],
    grille_count: int,
    mcad_signoff: dict[str, Any] | None = None,
) -> str:
    total_mass_g = sum(mass for part_number, mass in masses_g.items() if part_number != "OWO-V3-COUPON-001")
    mass_label = "OpenCASCADE build123d B-Rep Measured" if mcad_signoff else "Analytical Estimate"
    pogo_comp = stackups["pogo_axial_compression"]
    tim_comp = stackups["thermal_tim_pad_compression"]
    tim_clr = spec.compute_thermal_tim_pad_clearances()
    dfm_rows = "\n".join(
        f"| `{check['name']}` | {check['detail']} | {'**PASS**' if check['passed'] else '**FAIL**'} |"
        for check in dfm["checks"]
    )
    if mcad_signoff:
        comp_rows = "\n".join(
            f"  - `{comp['part_number']}` (`{comp['material']}`): bbox `{comp['size_mm'][0]:.2f} × {comp['size_mm'][1]:.2f} × {comp['size_mm'][2]:.2f} mm`, vol `{comp['volume_cm3']:.3f} cm³`, mass **`{comp['mass_g']:.2f} g`**"
            for comp in mcad_signoff["components"]
        )
        phase_b_section = (
            f"- **OpenCASCADE `build123d` B-Rep Verification (`v{mcad_signoff.get('build123d_version', 'unknown')}`):** **COMPLETE (`0` Interferences)**\n"
            f"  - Locked Design Parameters (`terminal_mcad_spec.py`): `{mcad_signoff['parameter_count']}`\n"
            f"  - Exact B-Rep `.intersect()` collisions: **`{mcad_signoff['interference_count']}`** (4-part Terminal) / **`{mcad_signoff.get('coupon_keeper_interference_count', 0)}`** (Coupon + Keeper)\n"
            f"  - Exported FOSS CAD & CNC artifacts (`MANIFOLD_SOLID_BREP` STEP, 2D CNC PDF drawings, STL, millimeter OBJ, SHA-256 verified): `{len(mcad_signoff['exported_files'])}` files (zero Autodesk cloud URNs or `.f3d` archives)\n"
            f"  - **Note for `#31` Blender Bridge:** `build123d` `.obj` meshes export directly in **millimeters** (`+Y` rearward, `+Z` up).\n"
            f"{comp_rows}\n"
        )
    else:
        phase_b_section = (
            "- **OpenCASCADE `build123d` B-Rep Verification:** Pending live build123d execution.\n"
        )

    return f"""# OwO Terminal S1-Audio (V3) — CNC Enclosure MCAD Verification Report (`#73`)

> **{spec.GATE1_HOLD_BANNER}**

- **Hardware Revision:** `Rev A` (Datasheet-Locked Preliminary CNC Build — FOSS `build123d` / OpenCASCADE)
- **Locked Specs:** `ADR-0011` (`78.0 × 67.0 × 50.0 mm` V3 Rear Audio + Coplanar Plinth), `ADR-0012` (5-Pin Resistive `POGO_DOCK_ID` at `Z_pogo = 10.17 mm` CL / `11.44 mm` insulator top), `#7` Routed PCB (`H1..H4`, `J1..J5`, `-X` RF keepout), `#11` / `#29` OwO Pad Dock Interface.
- **Canonical Coordinate Frame:** `X = 0` bilateral centerplane (`Datum C`), `Y = 0` front dock wall (`Datum B`, `+Y` rearward), `Z = 0` desk plane (`Datum A = Z = 6.70 mm` Shell/Diffuser seam).

## 1. Locked Geometry & Interface Parity

| Interface / Feature | Locked Specification | Modeled Value | Status |
|---|---|---:|:---:|
| **Outer V3 Envelope** | `78.0 × 67.0 × 50.0 mm`, `20.0 mm` front wall, `35.0°` ramp | `78.00 × 67.00 × 50.00 mm` (`42.84 mm` run / `24.16 mm` crown) | **PASS** |
| **Coplanar Plinth Stack** | `1.0` foot → `3.5` brass (`1.0–4.5`) → `2.2` PC (`4.5–6.7`) | Exact `Z = 0.00 / 1.00 / 4.50 / 6.70 mm` (`0.50 mm` brass centering lip -> `0.15 mm/side` CTE slip) | **PASS** |
| **Front 5-Pin Pogo Cutout** | `13.80 mm` W (`X ∈ [-6.90, +6.90]`), `Z ∈ [{spec.POGO_CUTOUT_Z_MIN_MM:.2f}, {spec.POGO_CUTOUT_Z_MAX_MM:.2f}]`, `R{spec.POGO_CUTOUT_CORNER_RADIUS_MM:.2f}` | `Z_pogo = 10.17 mm` CL (`11.44 mm` insulator top, `+{spec.POGO_CUTOUT_Z_MAX_MM - spec.POGO_INSULATOR_TOP_Z_MM:.2f} mm` nom / `+{spec.POGO_CUTOUT_Z_MAX_MM - spec.POGO_INSULATOR_TOP_Z_MM - 0.34:.2f} mm` WC); `J3` PTH `Y = +9.730 mm` (`0.000 mm` match to `#11`) | **PASS** |
| **Front Alignment Recess** | `48.00 × 9.60 × 1.00 mm` (`0.05 mm` relief vs `#11` tongue) | `R2.00` top corners, notched at `X ∈ [-7.20, +7.20]` down to `Z = 8.70 mm` (zero pogo clip) | **PASS** |
| **Captive Blind Magnets** | `2× Ø8.0×3.0 mm` N52 at `X = ±16.50, Z = 14.80 mm` | `8.16 × 3.12 mm` `-Z` U-channels (`R{spec.MAGNET_CHANNEL_CORNER_RADIUS_MM:.2f}` + front X-dogbone relief) behind `0.50 mm` skin (`0` Hall pocket, `0.0000 mm³` flush clash) | **PASS** |
| **Steel L-Flange Keeper** | `1.00 mm` Ni-plated `1018`, `{spec.KEEPER_WIDTH_MM:.1f} × {spec.KEEPER_HEIGHT_MM:.1f} mm` + `{spec.KEEPER_FLANGE_DEPTH_MM:.1f} mm` flange | Shared `OWO-MAG-001` (`R{spec.KEEPER_INNER_BEND_RADIUS_MM:.1f}` bend), `{spec.KEEPER_POGO_NOTCH_WIDTH_MM:.2f} × {spec.KEEPER_POGO_NOTCH_HEIGHT_MM:.2f} mm` (`R{spec.KEEPER_POGO_NOTCH_CORNER_RADIUS_MM:.2f}`) notch, `2× M2.0` at `(±{abs(spec.KEEPER_SCREW_X_COORDS_MM[0]):.2f}, {spec.KEEPER_SCREW_Y_MM:.2f})` | **PASS** |
| **Path B AMOLED Pocket** | `{spec.DISPLAY_OUTER_POCKET_DEPTH_MM:.2f} ± 0.03 mm` glass shelf + `{spec.DISPLAY_INNER_CRADLE_DEPTH_MM:.2f} mm` cradle + `{spec.DISPLAY_PORON_THICKNESS_MM:.2f} mm` Rogers PORON 4701-30 | `54.16×41.32` T1 (`R0.80`) / `51.96×39.12` T2 (`R0.80`) / `{spec.DISPLAY_FPC_SLOT_WIDTH_MM:.1f}×{spec.DISPLAY_FPC_SLOT_HEIGHT_MM:.1f}` `+X` short-edge FPC (`X=+22.0, S=0.0, R{spec.DISPLAY_FPC_SLOT_CORNER_RADIUS_MM:.2f}`, `{spec.RAMP_NORMAL_WALL_THICKNESS_MM - spec.DISPLAY_INNER_CRADLE_DEPTH_MM:.2f} mm` floor; Poron `X ≤ {spec.DISPLAY_PORON_X_OFFSET_MM + spec.DISPLAY_PORON_WIDTH_MM * 0.5:+.1f} mm`) | **PASS** |
| **Rear Micro-Dot Grille** | `X ∈ [-24, +24], Z ∈ [18.5, 38.5]`, `Ø1.50` hex `2.20 mm` | `{grille_count}` holes through `1.50 mm` open rear web (`0.70 mm` ligament) | **PASS** |
| **`#7` PCB Mounting & Zero Undercuts** | `4× M2.5` at `H1..H4` World `(±30.50, 8.68/48.68 mm)` | Corner-webbed `H1/H2` shell columns (`Z ≥ {spec.SHELL_M25_BOSS_Z_MIN_MM:.2f} mm`, `R{spec.SHELL_INTERNAL_WALL_TIE_FILLET_MM:.2f}` ties) + Brass Base tapped `H3/H4` + beveled `R{spec.CAVITY_INTERNAL_FILLET_MM:.2f}` rear-corner `M1.4` columns (`≥ 1.00 mm` wall, `2.50×D`) + `2× {spec.SHELL_TO_BASE_DOWEL_PIN_SPEC}` press-fit front dowels + `2×` solid `{spec.PCB_FRONT_DATUM_STOP_THICKNESS_MM:.2f} mm` brass PCB datum pads | **PASS** |
| **Dual Rear USB-C Reach** | `X = ±14.00`, `GCT USB4105` true `Z = 10.63 mm` | Bottom-open Al arches (`0` foil sliver) + split open-top Brass U-cradles (`0` foil roof, `0` Setup 3, open `D5` LED path) | **PASS** |
| **Brass Relief Pockets** | `-X` RF `14.4×28.0` (`Z ≤ 3.50`) + `829` tail (`Z ≤ 4.20`) | `+3.80 mm` RF air gap & `+1.47 mm` `829` tail clearance; ballast lowered to `Z = 5.20 mm` (`+1.15 mm` clear of `USB4105` stakes) | **PASS** |
| **Thermal TIM Gap Pad (`#184`)** | `{spec.THERMAL_TIM_PAD_WIDTH_MM:.1f} × {spec.THERMAL_TIM_PAD_DEPTH_MM:.1f} × {spec.THERMAL_TIM_PAD_THICKNESS_MM:.2f} mm` (`{spec.THERMAL_TIM_PAD_CONDUCTIVITY_W_MK:.1f} W/m·K`, `{spec.THERMAL_TIM_PAD_SKU}`) | Centered `({spec.THERMAL_TIM_PAD_CENTER_X_MM:+.1f}, {spec.THERMAL_TIM_PAD_CENTER_Y_MM:.1f})` on `Z = {spec.THERMAL_TIM_PAD_Z_BOTTOM_MM:.2f}..{spec.THERMAL_TIM_PAD_Z_TOP_COMPRESSED_MM:.2f} mm` (`{tim_comp['nominal_compression_pct']:.1f}%` nom); clears RF `+{tim_clr['rf_pocket_clearance_mm']:.2f}`, pogo `+{tim_clr['pogo_pocket_clearance_mm']:.2f}`, standoffs `+{tim_clr['min_standoff_clearance_mm']:.2f}`, `B.Cu` pads `+{tim_clr['min_bcu_testpad_clearance_mm']:.2f} mm` | **PASS** |
| **Gate 1 `#22` Test Coupon** | `54.0 × 22.0 × 22.0 mm` front dock slice | `OWO-V3-COUPON-001` `.step` (`MANIFOLD_SOLID_BREP`) + `.stl` + `.pdf`; `49.0 mm` bay fits `{spec.KEEPER_WIDTH_MM:.1f} mm` keeper (`0` collisions) | **PASS** |

## 2. Rear Speaker (`Same Sky CES-693118-34L200`) Clearances

| Clearance Check | Calculated Margin | Minimum Floor | Status |
|---|---:|---:|:---:|
| Normal to inner `35.0°` AMOLED ramp (`3.40 mm` wall) | `+{clearances['normal_to_inner_ramp_mm']:.2f} mm` (`+{clearances['horizontal_to_inner_ramp_mm']:.2f} mm` H) | `≥ +2.00 mm` | **PASS** |
| Below CNC inner ceiling (`Z = 47.50 mm`) | `+{clearances['to_inner_ceiling_mm']:.2f} mm` | `≥ +1.50 mm` | **PASS** |
| Left/Right inner side walls (`±36.50 mm`) | `+{clearances['side_x_per_side_mm']:.2f} mm / side` | `≥ +1.50 mm` | **PASS** |
| Rear corner M1.4 columns (`X_in = ±{spec.REAR_CORNER_COLUMN_INNER_X_MM:.2f} mm`, `70.10 mm` WC) | `+{clearances['rear_corner_column_wc_per_side_mm']:.2f} mm / side` (`+{clearances['rear_corner_column_nom_per_side_mm']:.2f} mm` nom) | `≥ +0.50 mm` | **PASS** |
| `+X` axial `30 AWG` wire-exit relief channel (`X = +{spec.SPEAKER_WIRE_CHANNEL_X_MAX_MM:.2f} mm`, `70.10 mm` WC) | `+{clearances['wire_exit_wc_mm']:.2f} mm` (`1.40 mm` Al wall) | `≥ +2.50 mm` | **PASS** |
| Forward `-Y` ceiling retention ribs (`Y = {spec.SPEAKER_RETENTION_RIB_Y_MIN_MM:.2f}..{spec.SPEAKER_RETENTION_RIB_Y_MAX_MM:.2f} mm`, `18.40 mm` WC) | `+{clearances['retention_rib_wc_gap_mm']:.2f} mm` (`4×` Brass Z-datum at `Z = {spec.BRASS_USBC_CRADLE_TOP_Z_MM:.2f} mm`) | `≥ +0.25 mm` | **PASS** |
| Above rear USB-C arches (`Z = {spec.REAR_USBC_PORTAL_TOP_Z_MM:.2f} mm`) | `+{clearances['above_usbc_overmold_portal_mm']:.2f} mm` | `≥ +0.40 mm` | **PASS** |
| Above mated right-angle `JST SM02B-GHS-TB` (`Z = 13.15 mm`) | `+{clearances['above_mated_jst_gh_mm']:.2f} mm` | `≥ +1.25 mm` | **PASS** |

## 3. Critical 1D/2D Tolerance Stackups

| Stackup | Nominal | `3σ` RSS | Worst-Case | Requirement | Status |
|---|---:|---:|---:|---|:---:|
| Coplanar Light Bar (`Z = 4.50 mm` step, COTS silicone) | `0.00 mm` | `±{stackups['light_bar_z450_step']['relative_rss_mm']:.3f} mm` | `±{stackups['light_bar_z450_step']['relative_wc_mm']:.3f} mm` | `≤ ±{spec.PLINTH_MAX_RELATIVE_RSS_MM:.2f} mm` RSS | **PASS** |
| Coplanar Light Bar (`Z = 6.70 mm` step, COTS + ISO 2768-c PC) | `0.00 mm` | `±{stackups['light_bar_z670_step']['relative_rss_mm']:.3f} mm` | `±{stackups['light_bar_z670_step']['relative_wc_mm']:.3f} mm` | `≤ ±{spec.PLINTH_MAX_RELATIVE_RSS_MM:.2f} mm` RSS | **PASS** |
| Path B AMOLED Glass Flushness | `{stackups['amoled_path_b_flushness']['nominal_step_mm']:+.3f} mm` | `±{stackups['amoled_path_b_flushness']['rss_mm']:.3f} mm` | `[{stackups['amoled_path_b_flushness']['wc_min_mm']:+.3f}, {stackups['amoled_path_b_flushness']['wc_max_mm']:+.3f}] mm` | `≤ ±0.10 mm` RSS | **PASS** |
| Path B Tier-2 Rear Gap (Note 7) | `{stackups['amoled_tier2_rear_gap']['nominal_gap_mm']:.3f} mm` (`{stackups['amoled_tier2_rear_gap']['nom_poron_compression_pct']:.1f}%` Poron) | `[{stackups['amoled_tier2_rear_gap']['rss_min_poron_compression_pct']:.1f}%, {stackups['amoled_tier2_rear_gap']['rss_max_poron_compression_pct']:.1f}%]` Poron | `≥ {stackups['amoled_tier2_rear_gap']['wc_min_gap_mm']:.3f} mm` (WC-min `{stackups['amoled_tier2_rear_gap']['wc_min_poron_compression_pct']:.1f}%` > `0%`) | `> 0.30 mm` / `0% < C < 50%` | **PASS** |
| Rear Speaker Preload (`2.00 mm` Poron + `T1.0 mm` EVA) | `+{stackups['rear_speaker_eva_preload']['preload_nom_mm']:.2f} mm` (`{stackups['rear_speaker_eva_preload']['combined_stack_nom_compression_pct']:.1f}%`) | — | `[+{stackups['rear_speaker_eva_preload']['preload_wc_min_mm']:.2f}, +{stackups['rear_speaker_eva_preload']['preload_wc_max_mm']:.2f}] mm` (`{stackups['rear_speaker_eva_preload']['combined_stack_wc_min_compression_pct']:.1f}%–{stackups['rear_speaker_eva_preload']['combined_stack_wc_max_compression_pct']:.1f}%`) | `> 0%` / `< 50%` | **PASS** |
| 5-Pin Pogo Radial Alignment (`X` / `Z`, controlled `1.60 ± 0.10 mm` FR-4 + `OWO-JIG-POGO-EVT`) | `0.00 mm` | `±{stackups['pogo_radial_alignment']['rss_mm']:.3f} mm` (`X ±{stackups['pogo_radial_alignment']['x_rss_mm']:.3f}` / `Z ±{stackups['pogo_radial_alignment']['z_rss_mm']:.3f}`) | `X ±{stackups['pogo_radial_alignment']['x_wc_mm']:.3f}` / `Z ±{stackups['pogo_radial_alignment']['z_wc_mm']:.3f} mm` | `≤ ±0.381 mm` `3σ` RSS | **PASS** |
| 5-Pin Pogo Axial Stroke (`Y`, `829` → `#11` `399`, real Mill-Max + EVT jig) | `{pogo_comp['nominal_compression_mm']:.3f} mm` | `[{pogo_comp['rss_min_mm']:.3f}, {pogo_comp['rss_max_mm']:.3f}] mm` | `[{pogo_comp['wc_min_mm']:.3f}, {pogo_comp['wc_max_mm']:.3f}] mm` | Inside `[0.25, 1.25]` WC & `< 1.397` | **PASS** |
| Brass Base Thermal TIM Pad (`{spec.THERMAL_TIM_PAD_THICKNESS_MM:.2f} mm` across `2.10 mm` gap) | `{tim_comp['nominal_compression_pct']:.1f}%` (`{tim_comp['nominal_gap_mm']:.2f} mm` gap) | `[{tim_comp['full_rss_min_compression_pct']:.1f}%, {tim_comp['full_rss_max_compression_pct']:.1f}%]` (incl. `±10%` pad) | `[{tim_comp['gap_wc_min_compression_pct']:.1f}%, {tim_comp['gap_wc_max_compression_pct']:.1f}%]` gap-WC (`[{tim_comp['full_wc_min_compression_pct']:.1f}%, {tim_comp['full_wc_max_compression_pct']:.1f}%]` full-WC) | `10–30%` nom/gap-WC; `> 0%` & `≤ 30%` full-WC | **PASS** |

## 4. 5-Axis / 3-Axis CNC & Sheet-Metal DFM Audit (`{dfm['undercut_count']}` Undercuts)

| DFM Rule | Result | Status |
|---|---|:---:|
{dfm_rows}

## 5. Mechanical Mass Budget ({mass_label}) & FOSS B-Rep Sign-Off

- **4-Part Assembled Mechanical Mass:** `OWO-V3-SHL-001` `{masses_g['OWO-V3-SHL-001']} g` (`6061-T6`) + `OWO-V3-BAS-001` `{masses_g['OWO-V3-BAS-001']} g` (`C36000` brass) + `OWO-V3-DIF-001` `{masses_g['OWO-V3-DIF-001']} g` (`PC`) + `OWO-MAG-001` `{masses_g['OWO-MAG-001']} g` (`1018` steel) = **`{total_mass_g:.2f} g`** (`~355–375 g` fully populated with PCB, AMOLED, `CES-693118`, magnets, and silicone foot).
- **Parametric Spec, CNC DFM, TDD & CNC Fab Pack:** **COMPLETE (100% GREEN)**.
{phase_b_section}"""


def generate_offline_manufacturing_pack(
    output_dir: pathlib.Path,
    mcad_signoff: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate PCBWay CNC fab notes, per-part drawing notes, cost manifest & verification report."""
    validated_signoff = _validate_mcad_signoff(mcad_signoff)
    pcbway_dir = output_dir / "pcbway"
    pcbway_dir.mkdir(parents=True, exist_ok=True)

    clearances = spec.compute_rear_speaker_clearances()
    stackups = spec.compute_tolerance_stackups()
    dfm = spec.run_3axis_dfm_audit()
    if validated_signoff is not None:
        masses_g = {
            comp["part_number"]: round(float(comp["mass_g"]), 2)
            for comp in validated_signoff["components"]
        }
        mass_source = "build123d_brep"
    else:
        masses_g = spec.estimate_component_masses_g()
        mass_source = "analytical_estimate"
    grille_count = len(spec.generate_rear_grille_hole_centers())

    fab_notes_path = pcbway_dir / "FAB-NOTES-CNC.txt"
    fab_notes_path.write_text(
        _build_fab_notes_cnc_text(clearances, stackups, grille_count),
        encoding="utf-8",
    )

    for rel_path, content in _build_per_part_drawing_notes(grille_count).items():
        target = pcbway_dir / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    # Export cover glass bezel mask DXF/SVG and COTS knife/laser-cut DXF templates (#176).
    _export_cover_glass_and_cots_templates(pcbway_dir)

    manifest = _build_cost_manifest(masses_g, grille_count, mass_source)
    manifest_path = pcbway_dir / "pcbway-cnc-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    report_path = output_dir / "mcad-verification-report.md"
    report_path.write_text(
        _build_verification_report_md(
            clearances, stackups, dfm, masses_g, grille_count, mcad_signoff=validated_signoff
        ),
        encoding="utf-8",
    )

    return {
        "fab_notes": str(fab_notes_path),
        "manifest": str(manifest_path),
        "report": str(report_path),
        "dfm": dfm,
        "clearances": clearances,
        "stackups": stackups,
        "masses_g": masses_g,
        "grille_hole_count": grille_count,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for building OwO Terminal S1-Audio (V3) B-Rep parts, 2D PDFs, and PCBWay pack."""
    parser = argparse.ArgumentParser(
        description="OwO Terminal S1-Audio (V3) build123d MCAD, 2D CNC PDF & PCBWay pack generator (#73)"
    )
    parser.add_argument(
        "--build",
        action="store_true",
        help="Build all 5 OpenCASCADE B-Rep parts, verify 0 clashes, export STEP/STL/OBJ/2D PDFs & pack.",
    )
    parser.add_argument(
        "--generate-pack",
        action="store_true",
        help="Regenerate offline PCBWay CNC fab notes, drawing notes, cost manifest & report only.",
    )
    parser.add_argument(
        "--output-dir",
        type=pathlib.Path,
        default=MCAD_DIR,
        help="Target output directory (default: hardware/mcad/owo-terminal).",
    )
    args = parser.parse_args(argv)
    if args.build:
        summary = build_and_export_assembly(args.output_dir)
        print(
            f"Built & exported {len(summary['components'])} parts ({len(summary['exported_files'])} files) "
            f"in {args.output_dir}: interference_count={summary['interference_count']}, "
            f"coupon_keeper_interference_count={summary['coupon_keeper_interference_count']}"
        )
        return 0
    if args.generate_pack:
        signoff_path = args.output_dir / "mcad-signoff.json"
        existing_signoff: dict[str, Any] | None = None
        if signoff_path.is_file():
            try:
                existing_signoff = json.loads(signoff_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise RuntimeError(f"Failed to load MCAD signoff JSON from {signoff_path}: {exc}") from exc
        result = generate_offline_manufacturing_pack(args.output_dir, mcad_signoff=existing_signoff)
        print(
            f"Generated CNC pack in {args.output_dir}: "
            f"DFM passed={result['dfm']['all_passed']} ({result['dfm']['check_count']} checks, "
            f"undercuts={result['dfm']['undercut_count']}, {result['grille_hole_count']} rear grille holes)"
        )
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
