"""Shared OWO-MAG-001 sheet-metal flat-pattern DXF and local-datum drawing notes generator.

Single source of truth shared by OwO Terminal S1-Audio (V3) and OwO Pad MCAD builds so
both `05-steel-keeper/` PCBWay folders ship byte-identical `OWO-MAG-001-flat.dxf` and
`DRAWING-NOTES.txt` deliverables using local OML part datums (zero world-Y references).
"""

from __future__ import annotations

import math
import pathlib
from typing import Any

KEEPER_K_FACTOR_DEFAULT: float = 0.42  # 1.00 mm AISI 1018 CRS, R1.00 90 deg air-bend (0.40-0.44 range)
KEEPER_GATE1_HOLD_BANNER: str = (
    "GATE 1 #22 HOLD: Do NOT release CNC aluminum or sheet-metal tooling until #22 confirms "
    "Ø8×3 mm magnet pull calipers and Mill-Max 829/399 dock bench fit"
)

_DETERMINISTIC_FINGERPRINT_GUID = "{17400001-0000-4000-8000-000000000001}"
_DETERMINISTIC_VERSION_GUID = "{17400001-0000-4000-8000-000000000002}"


def compute_keeper_flat_pattern_metrics(
    *,
    width_mm: float = 45.00,
    height_mm: float = 7.90,
    flange_depth_mm: float = 7.50,
    thickness_mm: float = 1.00,
    inner_bend_radius_mm: float = 1.00,
    notch_width_mm: float = 16.60,
    notch_height_mm: float = 3.90,
    notch_corner_radius_mm: float = 0.50,
    hole_x_offset_mm: float = 16.50,
    hole_oml_offset_mm: float = 4.75,
    hole_diameter_mm: float = 2.20,
    k_factor: float = KEEPER_K_FACTOR_DEFAULT,
) -> dict[str, float]:
    """Compute exact 90-degree sheet-metal bend allowance, flat blank, and local-datum DFM metrics."""
    if not (0.40 <= k_factor <= 0.44):
        raise ValueError(f"K-factor {k_factor} outside 1.00 mm AISI 1018 CRS air-bend range [0.40, 0.44]")
    if thickness_mm <= 0.0 or inner_bend_radius_mm <= 0.0:
        raise ValueError("Keeper thickness and inner bend radius must be positive")
    outside_setback_mm = inner_bend_radius_mm + thickness_mm
    if flange_depth_mm <= outside_setback_mm or height_mm <= outside_setback_mm:
        raise ValueError("Keeper flange depth and height must exceed outside setback (R_in + t)")
    if width_mm <= notch_width_mm or notch_corner_radius_mm <= 0.0 or hole_diameter_mm <= 0.0:
        raise ValueError("Keeper width must exceed notch width, and notch radius / hole diameter must be positive")

    bend_allowance_mm = 0.5 * math.pi * (inner_bend_radius_mm + k_factor * thickness_mm)
    bend_deduction_mm = 2.0 * outside_setback_mm - bend_allowance_mm
    flat_flange_leg_mm = flange_depth_mm - outside_setback_mm
    flat_vertical_leg_mm = height_mm - outside_setback_mm
    flat_length_mm = flat_flange_leg_mm + bend_allowance_mm + flat_vertical_leg_mm
    bend_centerline_y_mm = flat_flange_leg_mm + 0.5 * bend_allowance_mm
    hole_center_y_mm = flange_depth_mm - hole_oml_offset_mm
    top_bridge_height_mm = height_mm - notch_height_mm
    notch_top_y_mm = flat_length_mm - top_bridge_height_mm

    hole_radius_mm = 0.5 * hole_diameter_mm
    hole_to_bend_tangent_mm = (hole_oml_offset_mm - hole_radius_mm) - outside_setback_mm
    hole_to_flange_edge_mm = flange_depth_mm - (hole_oml_offset_mm + hole_radius_mm)

    return {
        "width_mm": round(width_mm, 4),
        "height_mm": round(height_mm, 4),
        "flange_depth_mm": round(flange_depth_mm, 4),
        "thickness_mm": round(thickness_mm, 4),
        "inner_bend_radius_mm": round(inner_bend_radius_mm, 4),
        "k_factor": round(k_factor, 4),
        "bend_allowance_mm": round(bend_allowance_mm, 4),
        "bend_deduction_mm": round(bend_deduction_mm, 4),
        "flat_length_mm": round(flat_length_mm, 4),
        "bend_centerline_y_mm": round(bend_centerline_y_mm, 4),
        "hole_x_offset_mm": round(hole_x_offset_mm, 4),
        "hole_oml_offset_mm": round(hole_oml_offset_mm, 4),
        "hole_center_y_mm": round(hole_center_y_mm, 4),
        "hole_diameter_mm": round(hole_diameter_mm, 4),
        "notch_width_mm": round(notch_width_mm, 4),
        "notch_height_mm": round(notch_height_mm, 4),
        "notch_corner_radius_mm": round(notch_corner_radius_mm, 4),
        "notch_top_y_mm": round(notch_top_y_mm, 4),
        "top_bridge_height_mm": round(top_bridge_height_mm, 4),
        "hole_to_bend_tangent_mm": round(hole_to_bend_tangent_mm, 4),
        "hole_to_flange_edge_mm": round(hole_to_flange_edge_mm, 4),
    }


def export_keeper_flat_pattern_dxf(
    dxf_path: pathlib.Path,
    *,
    width_mm: float = 45.00,
    height_mm: float = 7.90,
    flange_depth_mm: float = 7.50,
    thickness_mm: float = 1.00,
    inner_bend_radius_mm: float = 1.00,
    notch_width_mm: float = 16.60,
    notch_height_mm: float = 3.90,
    notch_corner_radius_mm: float = 0.50,
    hole_x_offset_mm: float = 16.50,
    hole_oml_offset_mm: float = 4.75,
    hole_diameter_mm: float = 2.20,
    k_factor: float = KEEPER_K_FACTOR_DEFAULT,
) -> dict[str, Any]:
    """Export a deterministic R2010 mm flat-pattern DXF for OWO-MAG-001 with bend centerline."""
    import ezdxf  # type: ignore[import-not-found]
    from ezdxf import units  # type: ignore[import-not-found]

    metrics = compute_keeper_flat_pattern_metrics(
        width_mm=width_mm,
        height_mm=height_mm,
        flange_depth_mm=flange_depth_mm,
        thickness_mm=thickness_mm,
        inner_bend_radius_mm=inner_bend_radius_mm,
        notch_width_mm=notch_width_mm,
        notch_height_mm=notch_height_mm,
        notch_corner_radius_mm=notch_corner_radius_mm,
        hole_x_offset_mm=hole_x_offset_mm,
        hole_oml_offset_mm=hole_oml_offset_mm,
        hole_diameter_mm=hole_diameter_mm,
        k_factor=k_factor,
    )

    prev_fixed_meta = ezdxf.options.write_fixed_meta_data_for_testing
    ezdxf.options.write_fixed_meta_data_for_testing = True
    try:
        doc = ezdxf.new("R2010", setup=["linetypes"])
        doc.units = units.MM
        doc.header["$INSUNITS"] = 4
        doc.header["$MEASUREMENT"] = 1
        doc.header["$TDCREATE"] = 0.0
        doc.header["$TDUPDATE"] = 0.0
        doc.header["$TDUCREATE"] = 0.0
        doc.header["$TDUUPDATE"] = 0.0
        doc.header["$FINGERPRINTGUID"] = _DETERMINISTIC_FINGERPRINT_GUID
        doc.header["$VERSIONGUID"] = _DETERMINISTIC_VERSION_GUID

        doc.layers.add("OUTLINE", color=7, linetype="CONTINUOUS")
        doc.layers.add("BEND_CENTERLINE", color=1, linetype="DASHED")
        doc.layers.add("NOTES", color=3, linetype="CONTINUOUS")

        msp = doc.modelspace()
        half_w = 0.5 * metrics["width_mm"]
        half_notch = 0.5 * metrics["notch_width_mm"]
        flat_len = metrics["flat_length_mm"]
        notch_y = metrics["notch_top_y_mm"]
        r_notch = metrics["notch_corner_radius_mm"]
        cw_90_bulge = -(math.sqrt(2.0) - 1.0)

        outline_points = [
            (-half_w, 0.0, 0.0, 0.0, 0.0),
            (-half_notch, 0.0, 0.0, 0.0, 0.0),
            (-half_notch, notch_y - r_notch, 0.0, 0.0, cw_90_bulge),
            (-half_notch + r_notch, notch_y, 0.0, 0.0, 0.0),
            (half_notch - r_notch, notch_y, 0.0, 0.0, cw_90_bulge),
            (half_notch, notch_y - r_notch, 0.0, 0.0, 0.0),
            (half_notch, 0.0, 0.0, 0.0, 0.0),
            (half_w, 0.0, 0.0, 0.0, 0.0),
            (half_w, flat_len, 0.0, 0.0, 0.0),
            (-half_w, flat_len, 0.0, 0.0, 0.0),
        ]
        msp.add_lwpolyline(outline_points, format="xyseb", close=True, dxfattribs={"layer": "OUTLINE"})

        hole_y = metrics["hole_center_y_mm"]
        hole_r = 0.5 * metrics["hole_diameter_mm"]
        for sign in (-1.0, +1.0):
            msp.add_circle(
                (sign * metrics["hole_x_offset_mm"], hole_y),
                radius=hole_r,
                dxfattribs={"layer": "OUTLINE"},
            )

        bend_y = metrics["bend_centerline_y_mm"]
        msp.add_line((-half_w, bend_y), (-half_notch, bend_y), dxfattribs={"layer": "BEND_CENTERLINE"})
        msp.add_line((half_notch, bend_y), (half_w, bend_y), dxfattribs={"layer": "BEND_CENTERLINE"})

        note_text = (
            f"OWO-MAG-001 FLAT | {metrics['thickness_mm']:.2f}mm AISI 1018 CRS | "
            f"1x 90 DEG UP BEND R{metrics['inner_bend_radius_mm']:.2f} K={metrics['k_factor']:.2f} "
            f"(BA={metrics['bend_allowance_mm']:.2f} BD={metrics['bend_deduction_mm']:.2f}) | "
            f"FLAT {metrics['width_mm']:.2f}x{metrics['flat_length_mm']:.2f}mm | "
            f"HOLES 2x DIA {metrics['hole_diameter_mm']:.2f} @ X=+/-{metrics['hole_x_offset_mm']:.2f}, "
            f"{metrics['hole_oml_offset_mm']:.2f}mm FROM OML"
        )
        msp.add_text(
            note_text,
            height=0.8,
            dxfattribs={"layer": "NOTES", "insert": (-half_w, flat_len + 2.0)},
        )

        doc.classes.classes = dict(sorted(doc.classes.classes.items()))
        dxf_path.parent.mkdir(parents=True, exist_ok=True)
        doc.saveas(str(dxf_path))
    finally:
        ezdxf.options.write_fixed_meta_data_for_testing = prev_fixed_meta
    if not dxf_path.is_file() or dxf_path.stat().st_size < 500:
        raise RuntimeError(f"Generated flat-pattern DXF is missing or empty: {dxf_path}")
    return metrics


def render_keeper_drawing_notes(
    *,
    hold_banner: str,
    width_mm: float = 45.00,
    height_mm: float = 7.90,
    flange_depth_mm: float = 7.50,
    thickness_mm: float = 1.00,
    inner_bend_radius_mm: float = 1.00,
    notch_width_mm: float = 16.60,
    notch_height_mm: float = 3.90,
    notch_corner_radius_mm: float = 0.50,
    hole_x_offset_mm: float = 16.50,
    hole_oml_offset_mm: float = 4.75,
    hole_diameter_mm: float = 2.20,
    k_factor: float = KEEPER_K_FACTOR_DEFAULT,
) -> str:
    """Render canonical local-OML-datum DRAWING-NOTES.txt shared by Terminal & Pad 05-steel-keeper/."""
    m = compute_keeper_flat_pattern_metrics(
        width_mm=width_mm,
        height_mm=height_mm,
        flange_depth_mm=flange_depth_mm,
        thickness_mm=thickness_mm,
        inner_bend_radius_mm=inner_bend_radius_mm,
        notch_width_mm=notch_width_mm,
        notch_height_mm=notch_height_mm,
        notch_corner_radius_mm=notch_corner_radius_mm,
        hole_x_offset_mm=hole_x_offset_mm,
        hole_oml_offset_mm=hole_oml_offset_mm,
        hole_diameter_mm=hole_diameter_mm,
        k_factor=k_factor,
    )
    return (
        f"*** {hold_banner} ***\n\n"
        f"PART NUMBER : OWO-MAG-001 (Rev A — Preliminary Datasheet-Locked, Shared Terminal & Pad SKU)\n"
        f"PART NAME   : 1018 Steel Bolted L-Flange Magnetic Flux Keeper (5-Pin Pogo Notch)\n"
        f"MATERIAL    : {m['thickness_mm']:.2f} +/- 0.05 mm AISI 1018 Cold-Rolled Steel (Alt: 430 Ferritic SS — NEVER 304/316 SS!)\n"
        f"PROCESS     : Fiber Laser Cut (OWO-MAG-001-flat.dxf) + 1x 90.0 +/- 0.5 deg Air-Bend "
        f"(R{m['inner_bend_radius_mm']:.2f} inside, K={m['k_factor']:.2f}) + 5-10 um Electroless Ni\n"
        f"DATUMS      : A = Bottom L-Flange Outer Face | B = Vertical Plate Outer Mold Line (OML) | C = Bilateral Centerplane X = 0.00 mm\n"
        f"FLAT BLANK  : {m['width_mm']:.2f} x {m['flat_length_mm']:.2f} mm (K={m['k_factor']:.2f}, BA={m['bend_allowance_mm']:.2f} mm, "
        f"BD={m['bend_deduction_mm']:.2f} mm; bend CL {m['bend_centerline_y_mm']:.2f} mm from flange free edge)\n"
        f"CRITICAL    : {m['width_mm']:.2f} x {m['height_mm']:.2f} mm vertical OML plate; {m['flange_depth_mm']:.2f} mm horizontal OML L-flange;\n"
        f"              {m['notch_width_mm']:.2f} x {m['notch_height_mm']:.2f} mm central 5-pin pogo U-notch "
        f"(symmetric X = +/-{0.5 * m['notch_width_mm']:.2f} mm, R{m['notch_corner_radius_mm']:.2f} inner corners, {m['top_bridge_height_mm']:.2f} mm top bridge);\n"
        f"              2x Ø{m['hole_diameter_mm']:.2f} +/- 0.05 mm bolt holes at X = +/-{m['hole_x_offset_mm']:.2f} mm, "
        f"{m['hole_oml_offset_mm']:.2f} mm from OML bend face ({m['hole_to_bend_tangent_mm']:.2f} mm to R{m['inner_bend_radius_mm']:.2f} bend tangent, "
        f"{m['hole_to_flange_edge_mm']:.2f} mm to flange edge; mates to 2x M2.0x4 mm low-head SS Torx).\n"
        f"MAGNET KEY  : MANDATORY N/S POLARITY KEYING (closed flux loop through OWO-MAG-001 + anti-reversal docking):\n"
        f"              Terminal (OWO-V3-SHL-001, viewing front dock Y=0): Left (X=-16.50 mm) = NORTH (N) facing -Y; Right (X=+16.50 mm) = SOUTH (S) facing -Y.\n"
        f"              Pad (OWO-PAD-SHL-001, mating rear dock Y=0): Left (X=-16.50 mm) = SOUTH (S) facing +Y; Right (X=+16.50 mm) = NORTH (N) facing +Y.\n"
        f"              Verify pole orientation with Gaussmeter / master reference magnet BEFORE bonding Ø8.0x3.0 mm N52 discs w/ 3M DP420 Black.\n"
    )
