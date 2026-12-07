"""Deterministic DXF/SVG cut-template and optical cover glass artwork generators (#176).

Single source of truth for:
- OwO Terminal custom Path B optical cover glass (OWO-V3-GLS-001) bezel mask DXF/SVG and drawing notes.
- OwO Terminal and OwO Pad knife/laser-cut COTS templates (same-sheet-lot 1/16" 50A silicone desk feet
  with perimeter relief, anti-rock center relief, and EVT screw-access cutouts; Rogers PORON 4701-30 pads;
  and 0.25 mm 3M VHB perimeter frame).
"""

from __future__ import annotations

import math
import pathlib
from typing import Any

_DETERMINISTIC_FINGERPRINT_GUID = "{17600001-0000-4000-8000-000000000001}"
_DETERMINISTIC_VERSION_GUID = "{17600001-0000-4000-8000-000000000002}"

COVER_GLASS_ACTIVE_AREA_WIDTH_MM: float = 48.96
COVER_GLASS_ACTIVE_AREA_HEIGHT_MM: float = 36.72
COVER_GLASS_APERTURE_WIDTH_MM: float = 49.16  # >= 49.0 mm (+0.10 mm/side over 48.96 mm active area)
COVER_GLASS_APERTURE_HEIGHT_MM: float = 36.92  # >= 36.8 mm (+0.10 mm/side over 36.72 mm active area)
COVER_GLASS_APERTURE_CORNER_RADIUS_MM: float = 0.30

# Terminal silicone foot cut template (local origin = pocket center (0, 33.50 mm))
TERM_FOOT_WIDTH_MM: float = 70.00  # 0.20 mm/side perimeter relief inside 70.40 mm pocket
TERM_FOOT_HEIGHT_MM: float = 59.00  # 0.20 mm/side perimeter relief inside 59.40 mm pocket
TERM_FOOT_CORNER_RADIUS_MM: float = 1.20
TERM_FOOT_CENTER_RELIEF_W_MM: float = 46.00  # Anti-rock center-belly relief cutout
TERM_FOOT_CENTER_RELIEF_H_MM: float = 35.00
TERM_FOOT_CENTER_RELIEF_R_MM: float = 4.00
TERM_FOOT_SCREW_ACCESS_DIAM_MM: float = 6.00  # Clears Ø5.00 mm H1/H2 M2.5 CBORE by +0.50 mm/side
TERM_FOOT_SCREW_LOCAL_XY_MM: tuple[tuple[float, float], ...] = (
    (-30.50, round(8.68 - 33.50, 4)),  # (-30.50, -24.82)
    (+30.50, round(8.68 - 33.50, 4)),  # (+30.50, -24.82)
)

# Pad silicone foot cut template (local origin = pocket center (0, -20.00 mm))
PAD_FOOT_WIDTH_MM: float = 71.20  # 0.20 mm/side perimeter relief inside 71.60 mm pocket
PAD_FOOT_HEIGHT_MM: float = 32.00  # 0.20 mm/side perimeter relief inside 32.40 mm pocket
PAD_FOOT_CORNER_RADIUS_MM: float = 1.60
PAD_FOOT_CENTER_RELIEF_W_MM: float = 48.00  # Anti-rock center-belly relief cutout
PAD_FOOT_CENTER_RELIEF_H_MM: float = 14.00
PAD_FOOT_CENTER_RELIEF_R_MM: float = 3.00
PAD_FOOT_SCREW_NOTCH_RADIUS_MM: float = 2.50  # Open +/-X U-notch clearing Ø4.20 mm CSK (+0.40 mm/side, zero slivers)
PAD_FOOT_SCREW_LOCAL_XY_MM: tuple[tuple[float, float], ...] = (
    (-33.00, -13.20),  # H1 (-33.00, -33.20 world)
    (+33.00, -13.20),  # H2 (+33.00, -33.20 world)
    (-33.00, +7.00),   # H3 (-33.00, -13.00 world)
    (+33.00, +7.00),   # H4 (+33.00, -13.00 world)
)


def _new_deterministic_dxf() -> Any:
    """Create a deterministic R2010 millimeter ezdxf document."""
    import ezdxf  # type: ignore[import-not-found]
    from ezdxf import units  # type: ignore[import-not-found]

    prev_fixed_meta = ezdxf.options.write_fixed_meta_data_for_testing
    ezdxf.options.write_fixed_meta_data_for_testing = True
    try:
        doc = ezdxf.new("R2010")
        doc.units = units.MM
        doc.header["$INSUNITS"] = 4
        doc.header["$MEASUREMENT"] = 1
        doc.header["$FINGERPRINTGUID"] = _DETERMINISTIC_FINGERPRINT_GUID
        doc.header["$VERSIONGUID"] = _DETERMINISTIC_VERSION_GUID
        doc.header["$TDCREATE"] = 0.0
        doc.header["$TDUPDATE"] = 0.0
        doc.header["$TDUCREATE"] = 0.0
        doc.header["$TDUUPDATE"] = 0.0
    finally:
        ezdxf.options.write_fixed_meta_data_for_testing = prev_fixed_meta
    return doc


def _save_deterministic_dxf(doc: Any, dxf_path: pathlib.Path) -> None:
    """Save a byte-for-byte deterministic ezdxf document."""
    import ezdxf  # type: ignore[import-not-found]

    prev_fixed_meta = ezdxf.options.write_fixed_meta_data_for_testing
    ezdxf.options.write_fixed_meta_data_for_testing = True
    try:
        doc.classes.classes = dict(sorted(doc.classes.classes.items()))
        dxf_path.parent.mkdir(parents=True, exist_ok=True)
        doc.saveas(str(dxf_path))
    finally:
        ezdxf.options.write_fixed_meta_data_for_testing = prev_fixed_meta


def _add_rounded_rect_lwpolyline(
    msp: Any,
    *,
    cx: float,
    cy: float,
    width_mm: float,
    height_mm: float,
    radius_mm: float,
    layer: str,
) -> None:
    """Add a closed rounded rectangle with exact arc bulges centered at (cx, cy)."""
    hw = 0.5 * width_mm
    hh = 0.5 * height_mm
    r = min(radius_mm, hw, hh)
    if r <= 1e-6:
        pts = [
            (cx - hw, cy - hh, 0.0, 0.0, 0.0),
            (cx + hw, cy - hh, 0.0, 0.0, 0.0),
            (cx + hw, cy + hh, 0.0, 0.0, 0.0),
            (cx - hw, cy + hh, 0.0, 0.0, 0.0),
        ]
    else:
        bulge = math.tan(math.pi / 8.0)  # +90 deg CCW arc
        pts = [
            (cx - hw + r, cy - hh, 0.0, 0.0, 0.0),
            (cx + hw - r, cy - hh, 0.0, 0.0, bulge),
            (cx + hw, cy - hh + r, 0.0, 0.0, 0.0),
            (cx + hw, cy + hh - r, 0.0, 0.0, bulge),
            (cx + hw - r, cy + hh, 0.0, 0.0, 0.0),
            (cx - hw + r, cy + hh, 0.0, 0.0, bulge),
            (cx - hw, cy + hh - r, 0.0, 0.0, 0.0),
            (cx - hw, cy - hh + r, 0.0, 0.0, bulge),
        ]
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})


def export_cover_glass_bezel_mask_dxf(
    dxf_path: pathlib.Path,
    *,
    glass_width_mm: float = 53.56,
    glass_height_mm: float = 40.72,
    glass_corner_radius_mm: float = 0.75,
    aperture_width_mm: float = COVER_GLASS_APERTURE_WIDTH_MM,
    aperture_height_mm: float = COVER_GLASS_APERTURE_HEIGHT_MM,
    aperture_corner_radius_mm: float = COVER_GLASS_APERTURE_CORNER_RADIUS_MM,
    active_width_mm: float = COVER_GLASS_ACTIVE_AREA_WIDTH_MM,
    active_height_mm: float = COVER_GLASS_ACTIVE_AREA_HEIGHT_MM,
    vhb_inner_width_mm: float = 51.96,
    vhb_inner_height_mm: float = 39.12,
) -> dict[str, float]:
    """Export deterministic R2010 mm DXF for OWO-V3-GLS-001 black silkscreen bezel mask."""
    if aperture_width_mm < active_width_mm or aperture_height_mm < active_height_mm:
        raise ValueError("Viewing aperture must be >= AMOLED active area")
    if aperture_width_mm >= glass_width_mm or aperture_height_mm >= glass_height_mm:
        raise ValueError("Viewing aperture must fit inside cover glass outline")

    doc = _new_deterministic_dxf()
    doc.layers.add("GLASS_OUTLINE", color=7)
    doc.layers.add("BEZEL_APERTURE", color=1)
    doc.layers.add("ACTIVE_AREA_REF", color=3)
    doc.layers.add("VHB_BOND_ZONE_REF", color=5)
    msp = doc.modelspace()

    _add_rounded_rect_lwpolyline(
        msp, cx=0.0, cy=0.0, width_mm=glass_width_mm, height_mm=glass_height_mm,
        radius_mm=glass_corner_radius_mm, layer="GLASS_OUTLINE",
    )
    _add_rounded_rect_lwpolyline(
        msp, cx=0.0, cy=0.0, width_mm=aperture_width_mm, height_mm=aperture_height_mm,
        radius_mm=aperture_corner_radius_mm, layer="BEZEL_APERTURE",
    )
    _add_rounded_rect_lwpolyline(
        msp, cx=0.0, cy=0.0, width_mm=active_width_mm, height_mm=active_height_mm,
        radius_mm=0.0, layer="ACTIVE_AREA_REF",
    )
    _add_rounded_rect_lwpolyline(
        msp, cx=0.0, cy=0.0, width_mm=vhb_inner_width_mm, height_mm=vhb_inner_height_mm,
        radius_mm=0.80, layer="VHB_BOND_ZONE_REF",
    )

    _save_deterministic_dxf(doc, dxf_path)
    return {
        "glass_width_mm": glass_width_mm,
        "glass_height_mm": glass_height_mm,
        "aperture_width_mm": aperture_width_mm,
        "aperture_height_mm": aperture_height_mm,
        "border_x_mm": round(0.5 * (glass_width_mm - aperture_width_mm), 4),
        "border_y_mm": round(0.5 * (glass_height_mm - aperture_height_mm), 4),
    }


def export_cover_glass_bezel_mask_svg(
    svg_path: pathlib.Path,
    *,
    glass_width_mm: float = 53.56,
    glass_height_mm: float = 40.72,
    glass_corner_radius_mm: float = 0.75,
    aperture_width_mm: float = COVER_GLASS_APERTURE_WIDTH_MM,
    aperture_height_mm: float = COVER_GLASS_APERTURE_HEIGHT_MM,
    aperture_corner_radius_mm: float = COVER_GLASS_APERTURE_CORNER_RADIUS_MM,
    active_width_mm: float = COVER_GLASS_ACTIVE_AREA_WIDTH_MM,
    active_height_mm: float = COVER_GLASS_ACTIVE_AREA_HEIGHT_MM,
) -> None:
    """Export 1:1 millimeter SVG silkscreen bezel mask artwork for OWO-V3-GLS-001."""
    ax = round(0.5 * (glass_width_mm - aperture_width_mm), 4)
    ay = round(0.5 * (glass_height_mm - aperture_height_mm), 4)
    act_x = round(0.5 * (glass_width_mm - active_width_mm), 4)
    act_y = round(0.5 * (glass_height_mm - active_height_mm), 4)
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     width="{glass_width_mm:.2f}mm" height="{glass_height_mm:.2f}mm"
     viewBox="0 0 {glass_width_mm:.2f} {glass_height_mm:.2f}">
  <title>OWO-V3-GLS-001 Side-B Black Silkscreen Bezel Mask (1:1 mm)</title>
  <defs>
    <mask id="bezel-aperture-cutout">
      <rect x="0" y="0" width="{glass_width_mm:.2f}" height="{glass_height_mm:.2f}"
            rx="{glass_corner_radius_mm:.2f}" ry="{glass_corner_radius_mm:.2f}" fill="#ffffff"/>
      <rect x="{ax:.2f}" y="{ay:.2f}" width="{aperture_width_mm:.2f}" height="{aperture_height_mm:.2f}"
            rx="{aperture_corner_radius_mm:.2f}" ry="{aperture_corner_radius_mm:.2f}" fill="#000000"/>
    </mask>
  </defs>
  <!-- Opaque Matte-Black Ceramic/Silkscreen Ink Zone (Side B, OD >= 4.0) -->
  <g id="BEZEL_SILKSCREEN_BLACK">
    <rect x="0" y="0" width="{glass_width_mm:.2f}" height="{glass_height_mm:.2f}"
          rx="{glass_corner_radius_mm:.2f}" ry="{glass_corner_radius_mm:.2f}"
          fill="#0a0a0a" mask="url(#bezel-aperture-cutout)"/>
  </g>
  <!-- Glass Outer Profile Reference -->
  <g id="GLASS_OUTLINE">
    <rect x="0" y="0" width="{glass_width_mm:.2f}" height="{glass_height_mm:.2f}"
          rx="{glass_corner_radius_mm:.2f}" ry="{glass_corner_radius_mm:.2f}"
          fill="none" stroke="#ff0000" stroke-width="0.08"/>
  </g>
  <!-- Viewing Aperture Reference ({aperture_width_mm:.2f} x {aperture_height_mm:.2f} mm) -->
  <g id="BEZEL_APERTURE">
    <rect x="{ax:.2f}" y="{ay:.2f}" width="{aperture_width_mm:.2f}" height="{aperture_height_mm:.2f}"
          rx="{aperture_corner_radius_mm:.2f}" ry="{aperture_corner_radius_mm:.2f}"
          fill="none" stroke="#00aa00" stroke-width="0.08"/>
  </g>
  <!-- AMOLED Active Area Reference ({active_width_mm:.2f} x {active_height_mm:.2f} mm) -->
  <g id="ACTIVE_AREA_REF">
    <rect x="{act_x:.2f}" y="{act_y:.2f}" width="{active_width_mm:.2f}" height="{active_height_mm:.2f}"
          fill="none" stroke="#0066ff" stroke-width="0.06" stroke-dasharray="0.6 0.4"/>
  </g>
</svg>
"""
    svg_path.parent.mkdir(parents=True, exist_ok=True)
    svg_path.write_text(svg, encoding="utf-8")


def render_cover_glass_drawing_notes(
    *,
    hold_banner: str,
    glass_width_mm: float = 53.56,
    glass_height_mm: float = 40.72,
    glass_thickness_mm: float = 0.55,
    glass_thickness_tol_mm: float = 0.03,
    glass_corner_radius_mm: float = 0.75,
    aperture_width_mm: float = COVER_GLASS_APERTURE_WIDTH_MM,
    aperture_height_mm: float = COVER_GLASS_APERTURE_HEIGHT_MM,
) -> str:
    """Render fabrication, optical, vendor, NRE, and lead-time notes for OWO-V3-GLS-001."""
    border_x = 0.5 * (glass_width_mm - aperture_width_mm)
    border_y = 0.5 * (glass_height_mm - aperture_height_mm)
    return (
        f"*** {hold_banner} ***\n\n"
        "PART NUMBER : OWO-V3-GLS-001 (Rev A — Path B Optical Cover Glass)\n"
        "PART NAME   : OwO Terminal S1-Audio (V3) 2.41\" AMOLED Protective Cover Glass\n"
        "FILES       : OWO-V3-GLS-001.step, OWO-V3-GLS-001.pdf,\n"
        "              OWO-V3-GLS-001-bezel-mask.dxf, OWO-V3-GLS-001-bezel-mask.svg\n"
        "MATERIAL    : Chemically Strengthened Aluminosilicate Glass (Corning Gorilla Glass 3 / AGC Dragontrail /\n"
        "              Schott Xensation equivalent; fallback: chemically strengthened soda-lime, CS >= 600 MPa, DOL >= 30 um).\n"
        f"DIMENSIONS  : {glass_width_mm:.2f} +/- 0.05 x {glass_height_mm:.2f} +/- 0.05 x "
        f"{glass_thickness_mm:.2f} +/- {glass_thickness_tol_mm:.2f} mm; 4x R{glass_corner_radius_mm:.2f} +/- 0.05 mm corners.\n"
        "FLATNESS    : <= 0.05 mm TIR across full 53.56 x 40.72 mm span.\n"
        "EDGE FINISH : Precision CNC ground perimeter + 0.05-0.10 mm x 45 deg safety micro-chamfer on BOTH sides\n"
        "              (zero edge chips > 0.05 mm; no raw score-and-break edges).\n"
        "BEZEL MASK  : Side B (rear/internal bonding face) opaque matte-black ceramic/silkscreen ink (2-pass, OD >= 4.0,\n"
        "              zero pinholes under 1000-lux backlight). Centered viewing aperture:\n"
        f"              {aperture_width_mm:.2f} +/- 0.10 x {aperture_height_mm:.2f} +/- 0.10 mm (R{COVER_GLASS_APERTURE_CORNER_RADIUS_MM:.2f} corners,\n"
        f"              concentricity <= 0.10 mm to outer edges; borders {border_x:.2f} mm L/R x {border_y:.2f} mm T/B).\n"
        f"              Frames 48.96 x 36.72 mm AMOLED active area (+0.10 mm/side) and hides 0.80 mm 3M VHB 4914 bond frame.\n"
        "OPTICAL     : Visible transmittance >= 91% (400-700 nm, bare) / >= 94% w/ optional Side-A AR coating.\n"
        "              Optional Side-A AR + oleophobic AF coating (water contact angle >= 110 deg, steel-wool 2500 cycles).\n"
        "COSMETIC    : MIL-PRF-13830B 40-20 scratch-dig inside viewing aperture; 60-40 outside aperture; zero bubbles/inclusions.\n"
        "PACKAGING   : Individual protective peel-off PET films on Side A and Side B; ship in slotted ESD foam tray.\n"
        "SOURCING    : Custom optical glass fab (Shenzhen optical glass partner — e.g., Saida Glass / Kela Glass / PCBWay Partner).\n"
        "NRE & COST  : Silkscreen + CNC fixture NRE ~$150-$300 one-time; unit est. $3.50/ea @ qty 10-25, $1.80/ea @ qty 100.\n"
        "LEAD TIME   : 2-3 weeks from artwork sign-off. ORDER +20% SPARES to cover assembly breakage.\n"
    )


def export_terminal_silicone_foot_dxf(dxf_path: pathlib.Path) -> None:
    """Export knife/laser-cut DXF for Terminal 1/16\" 50A silicone foot (anti-rock + EVT H1/H2 cutouts)."""
    doc = _new_deterministic_dxf()
    doc.layers.add("CUT_OUTLINE", color=7)
    doc.layers.add("CUT_INTERNAL", color=1)
    msp = doc.modelspace()

    _add_rounded_rect_lwpolyline(
        msp, cx=0.0, cy=0.0, width_mm=TERM_FOOT_WIDTH_MM, height_mm=TERM_FOOT_HEIGHT_MM,
        radius_mm=TERM_FOOT_CORNER_RADIUS_MM, layer="CUT_OUTLINE",
    )
    _add_rounded_rect_lwpolyline(
        msp, cx=0.0, cy=0.0, width_mm=TERM_FOOT_CENTER_RELIEF_W_MM, height_mm=TERM_FOOT_CENTER_RELIEF_H_MM,
        radius_mm=TERM_FOOT_CENTER_RELIEF_R_MM, layer="CUT_INTERNAL",
    )
    for sx, sy in TERM_FOOT_SCREW_LOCAL_XY_MM:
        msp.add_circle((sx, sy), radius=0.5 * TERM_FOOT_SCREW_ACCESS_DIAM_MM, dxfattribs={"layer": "CUT_INTERNAL"})

    _save_deterministic_dxf(doc, dxf_path)


def export_pad_silicone_foot_dxf(dxf_path: pathlib.Path) -> None:
    """Export knife/laser-cut DXF for Pad 1/16\" 50A silicone foot (anti-rock + 4x EVT H1-H4 cutouts)."""
    doc = _new_deterministic_dxf()
    doc.layers.add("CUT_OUTLINE", color=7)
    doc.layers.add("CUT_INTERNAL", color=1)
    msp = doc.modelspace()

    hw = 0.5 * PAD_FOOT_WIDTH_MM  # 35.60
    hh = 0.5 * PAD_FOOT_HEIGHT_MM  # 16.00
    r = PAD_FOOT_CORNER_RADIUS_MM  # 1.60
    rn = PAD_FOOT_SCREW_NOTCH_RADIUS_MM  # 2.50
    sx_abs = abs(PAD_FOOT_SCREW_LOCAL_XY_MM[0][0])  # 33.00
    y_bot_screw = PAD_FOOT_SCREW_LOCAL_XY_MM[0][1]  # -13.20
    y_top_screw = PAD_FOOT_SCREW_LOCAL_XY_MM[2][1]  # +7.00
    bot_notch_x = sx_abs - rn  # 30.50 (clears Ø4.20 CSK at +/-33.00 by +0.40 mm)
    bot_notch_y = y_bot_screw + rn  # -10.70
    bulge_ccw90 = math.tan(math.pi / 8.0)
    bulge_cw90 = -bulge_ccw90
    bulge_cw180 = -1.0  # 180 deg CW semicircle (inward U-notch at H3/H4)

    # Trace strictly non-self-intersecting CCW perimeter:
    # - Bottom H1/H2 corners: clean open corner relief (|X|>=30.50, Y<=-10.70, R2.50 inner fillet)
    #   completely inside the R1.60 brass foot pocket with zero backtracking or fragile slivers.
    # - Upper H3/H4 edges: R2.50 open +/-X semicircular U-notches at Y=+7.00.
    pts = [
        (-bot_notch_x, -hh, 0.0, 0.0, 0.0),
        (+bot_notch_x, -hh, 0.0, 0.0, 0.0),
        (+bot_notch_x, bot_notch_y - rn, 0.0, 0.0, bulge_cw90),
        (+bot_notch_x + rn, bot_notch_y, 0.0, 0.0, 0.0),
        (+hw, bot_notch_y, 0.0, 0.0, 0.0),
        # +X upper screw U-notch (H4 at +33.00, +7.00)
        (+hw, y_top_screw - rn, 0.0, 0.0, 0.0),
        (+sx_abs, y_top_screw - rn, 0.0, 0.0, bulge_cw180),
        (+sx_abs, y_top_screw + rn, 0.0, 0.0, 0.0),
        (+hw, y_top_screw + rn, 0.0, 0.0, 0.0),
        (+hw, +hh - r, 0.0, 0.0, bulge_ccw90),
        (+hw - r, +hh, 0.0, 0.0, 0.0),
        (-hw + r, +hh, 0.0, 0.0, bulge_ccw90),
        (-hw, +hh - r, 0.0, 0.0, 0.0),
        # -X upper screw U-notch (H3 at -33.00, +7.00)
        (-hw, y_top_screw + rn, 0.0, 0.0, 0.0),
        (-sx_abs, y_top_screw + rn, 0.0, 0.0, bulge_cw180),
        (-sx_abs, y_top_screw - rn, 0.0, 0.0, 0.0),
        (-hw, y_top_screw - rn, 0.0, 0.0, 0.0),
        # -X bottom corner relief (H1 at -33.00, -13.20)
        (-hw, bot_notch_y, 0.0, 0.0, 0.0),
        (-bot_notch_x - rn, bot_notch_y, 0.0, 0.0, bulge_cw90),
        (-bot_notch_x, bot_notch_y - rn, 0.0, 0.0, 0.0),
    ]
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "CUT_OUTLINE"})
    _add_rounded_rect_lwpolyline(
        msp, cx=0.0, cy=0.0, width_mm=PAD_FOOT_CENTER_RELIEF_W_MM, height_mm=PAD_FOOT_CENTER_RELIEF_H_MM,
        radius_mm=PAD_FOOT_CENTER_RELIEF_R_MM, layer="CUT_INTERNAL",
    )

    _save_deterministic_dxf(doc, dxf_path)


def export_terminal_poron_amoled_dxf(
    dxf_path: pathlib.Path,
    *,
    width_mm: float = 43.00,
    height_mm: float = 37.00,
    corner_radius_mm: float = 0.50,
) -> None:
    """Export knife/laser-cut DXF for Terminal 1.00 mm Rogers PORON 4701-30 AMOLED backing pad."""
    doc = _new_deterministic_dxf()
    doc.layers.add("CUT_OUTLINE", color=7)
    msp = doc.modelspace()
    _add_rounded_rect_lwpolyline(
        msp, cx=0.0, cy=0.0, width_mm=width_mm, height_mm=height_mm,
        radius_mm=corner_radius_mm, layer="CUT_OUTLINE",
    )
    _save_deterministic_dxf(doc, dxf_path)


def export_terminal_poron_speaker_preload_dxf(
    dxf_path: pathlib.Path,
    *,
    pad_width_mm: float = 8.00,
    pad_height_mm: float = 6.00,
    corner_radius_mm: float = 0.50,
    count: int = 4,
) -> None:
    """Export knife/laser-cut DXF for 4x 1.00 mm Rogers PORON 4701-30 speaker rib preload pads (stack 2x/rib = 2.00 mm)."""
    doc = _new_deterministic_dxf()
    doc.layers.add("CUT_OUTLINE", color=7)
    msp = doc.modelspace()
    pitch_x = pad_width_mm + 4.0
    start_x = -0.5 * (count - 1) * pitch_x
    for idx in range(count):
        _add_rounded_rect_lwpolyline(
            msp, cx=start_x + idx * pitch_x, cy=0.0, width_mm=pad_width_mm, height_mm=pad_height_mm,
            radius_mm=corner_radius_mm, layer="CUT_OUTLINE",
        )
    _save_deterministic_dxf(doc, dxf_path)


def export_terminal_vhb_amoled_dxf(
    dxf_path: pathlib.Path,
    *,
    outer_width_mm: float = 53.56,
    outer_height_mm: float = 40.72,
    outer_radius_mm: float = 0.75,
    inner_width_mm: float = 51.96,
    inner_height_mm: float = 39.12,
    inner_radius_mm: float = 0.80,
) -> None:
    """Export knife/laser-cut DXF for 0.25 mm 3M VHB 4914 perimeter cover-glass bond frame (0.80 mm ring)."""
    doc = _new_deterministic_dxf()
    doc.layers.add("CUT_OUTLINE", color=7)
    doc.layers.add("CUT_INTERNAL", color=1)
    msp = doc.modelspace()
    _add_rounded_rect_lwpolyline(
        msp, cx=0.0, cy=0.0, width_mm=outer_width_mm, height_mm=outer_height_mm,
        radius_mm=outer_radius_mm, layer="CUT_OUTLINE",
    )
    _add_rounded_rect_lwpolyline(
        msp, cx=0.0, cy=0.0, width_mm=inner_width_mm, height_mm=inner_height_mm,
        radius_mm=inner_radius_mm, layer="CUT_INTERNAL",
    )
    _save_deterministic_dxf(doc, dxf_path)


def export_pad_poron_preload_dxf(dxf_path: pathlib.Path) -> None:
    """Export knife/laser-cut DXF for 4x 0.51 mm Rogers PORON 4701-30 H1-H4 PCB preload washers."""
    doc = _new_deterministic_dxf()
    doc.layers.add("CUT_OUTLINE", color=7)
    doc.layers.add("CUT_INTERNAL", color=1)
    msp = doc.modelspace()
    for idx in range(4):
        cx = -15.0 + idx * 10.0
        msp.add_circle((cx, 0.0), radius=3.00, dxfattribs={"layer": "CUT_OUTLINE"})
        msp.add_circle((cx, 0.0), radius=1.20, dxfattribs={"layer": "CUT_INTERNAL"})
    _save_deterministic_dxf(doc, dxf_path)


def export_pad_poron_plate_dxf(dxf_path: pathlib.Path) -> None:
    """Export knife/laser-cut DXF for 1.00 mm Rogers PORON 4701-30 Pad plate damping foam (60x21 mm clears H1-H4 bosses)."""
    doc = _new_deterministic_dxf()
    doc.layers.add("CUT_OUTLINE", color=7)
    doc.layers.add("CUT_INTERNAL", color=1)
    msp = doc.modelspace()
    _add_rounded_rect_lwpolyline(
        msp, cx=0.0, cy=0.0, width_mm=60.00, height_mm=21.00, radius_mm=1.00, layer="CUT_OUTLINE",
    )
    for kx in (-19.05, 0.0, +19.05):
        _add_rounded_rect_lwpolyline(
            msp, cx=kx, cy=0.0, width_mm=14.00, height_mm=14.00, radius_mm=0.30, layer="CUT_INTERNAL",
        )
    _save_deterministic_dxf(doc, dxf_path)


def render_terminal_cut_template_notes() -> str:
    """Render fabrication notes for OwO Terminal COTS sheet knife/laser-cut DXF templates."""
    return (
        "OwO Terminal S1-Audio (V3) — COTS Sheet Knife/Laser-Cut Templates (#176)\n"
        "=======================================================================\n"
        "Units: Millimeters (1:1 R2010 DXF). Zero die NRE (drag-knife / CO2 laser cut for EVT).\n\n"
        "1. OWO-V3-FOOT-001-silicone-foot.dxf\n"
        "   - Material : COTS 1/16\" (1.59 mm) 50A matte-black silicone rubber sheet w/ factory silicone-compatible PSA.\n"
        "   - Lot Rule : MANDATORY SAME-SHEET-LOT CUTTING with OWO-PAD-FOOT-001-silicone-foot.dxf for paired kits\n"
        "                to eliminate lot-to-lot (+/-0.120 mm) thickness step across the docked coplanar plinth.\n"
        "   - Geometry : 70.00 x 59.00 mm R1.20 (0.20 mm/side perimeter relief inside 70.40 x 59.40 x 0.59 mm brass pocket),\n"
        "                46.00 x 35.00 mm R4.00 central anti-rock relief cutout (perimeter/4-corner desk contact),\n"
        "                2x Ø6.00 mm EVT screw-access cutouts at (+/-30.50, -24.82 mm local) clearing H1/H2 M2.5 CBOREs\n"
        "                so bottom Torx fasteners can be serviced without peeling the silicone foot.\n\n"
        "2. OWO-V3-PORON-AMOLED-001.dxf\n"
        "   - Material : 1.00 mm (0.039\") Rogers PORON 4701-30 Very Soft black urethane foam (MPN 4701-30-20039-04).\n"
        "   - Geometry : 43.00 x 37.00 mm R0.50; align to X in [-25.00, +18.00 mm] in Tier-2 cradle (+1.00 mm clear of +X FPC slot).\n\n"
        "3. OWO-V3-PORON-SPK-PRELOAD-001.dxf\n"
        "   - Material : Same 1.00 mm (0.039\") Rogers PORON 4701-30 sheet (MPN 4701-30-20039-04), PSA-backed.\n"
        "   - Geometry : 4x 8.00 x 6.00 mm R0.50 pads (laminate 2x = 2.00 mm per Top Shell ceiling retention rib at Y=46.20 mm)\n"
        "                providing positive mechanical compression preload to CES-693118 factory T1.0 mm EVA gasket.\n\n"
        "4. OWO-V3-VHB-AMOLED-001.dxf\n"
        "   - Material : 0.25 mm (0.010\") 3M VHB 4914 acrylic foam tape (alt: 0.20 mm black 3M VHB 5907).\n"
        "   - Geometry : 53.56 x 40.72 mm outer R0.75 / 51.96 x 39.12 mm inner R0.80 (0.80 mm perimeter bond ring).\n"
    )


def render_pad_cut_template_notes() -> str:
    """Render fabrication notes for OwO Pad COTS sheet knife/laser-cut DXF templates."""
    return (
        "OwO Pad 2x1 — COTS Sheet Knife/Laser-Cut Templates (#176)\n"
        "=========================================================\n"
        "Units: Millimeters (1:1 R2010 DXF). Zero die NRE (drag-knife / CO2 laser cut for EVT).\n\n"
        "1. OWO-PAD-FOOT-001-silicone-foot.dxf\n"
        "   - Material : COTS 1/16\" (1.59 mm) 50A matte-black silicone rubber sheet w/ factory silicone-compatible PSA.\n"
        "   - Lot Rule : MANDATORY SAME-SHEET-LOT CUTTING with OWO-V3-FOOT-001-silicone-foot.dxf for paired kits\n"
        "                to eliminate lot-to-lot (+/-0.120 mm) thickness step across the docked coplanar plinth.\n"
        "   - Geometry : 71.20 x 32.00 mm R1.60 (0.20 mm/side perimeter relief inside 71.60 x 32.40 x 0.59 mm brass pocket),\n"
        "                48.00 x 14.00 mm R3.00 central anti-rock relief cutout (perimeter/4-corner desk contact),\n"
        "                4x R2.50 mm open +/-X perimeter U-notches at (+/-33.00, -13.20 / +7.00 mm local) clearing H1-H4\n"
        "                M2.0 CSK Torx T6 heads with zero fragile edge slivers so EVT fasteners service without peeling.\n\n"
        "2. OWO-PAD-PORON-PRELOAD-001.dxf\n"
        "   - Material : 0.51 mm (0.020\") Rogers PORON 4701-30 Very Soft black urethane foam (MPN 4701-30-20020-04).\n"
        "   - Geometry : 4x Ø6.00 mm OD / Ø2.40 mm ID washers for H1-H4 PCB-to-shell-boss compliant preload.\n\n"
        "3. OWO-PAD-PORON-PLATE-001.dxf\n"
        "   - Material : 1.00 mm (0.039\") Rogers PORON 4701-30 Very Soft black urethane foam (MPN 4701-30-20039-04).\n"
        "   - Geometry : 60.00 x 21.00 mm R1.00 plate acoustic damping foam (+0.70 mm clear of H1-H4 M2.0 bosses) w/ 3x 14.00 x 14.00 mm MX cutouts.\n"
    )
