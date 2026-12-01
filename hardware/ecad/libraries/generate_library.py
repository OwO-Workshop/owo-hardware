"""Deterministic generator for OwO-Custom-Parts Fusion Electronics library.

Generates the project-dedicated EAGLE/Fusion Electronics XML library
(OwO-Custom-Parts.lbr) plus companion verification and passive-BOM
consolidation documentation for both OwO Terminal S1-Audio (V3) and
2x1 OwO Pad per ADR-0011 and AGENTS.md ECAD rules.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import pathlib
import sys
import xml.etree.ElementTree as ET


OUTPUT_DIR = pathlib.Path(__file__).resolve().parent
LIBRARY_LBR_PATH = OUTPUT_DIR / "OwO-Custom-Parts.lbr"
PASSIVE_DOC_PATH = OUTPUT_DIR / "passive-bom-consolidation.md"
VERIFICATION_DOC_PATH = OUTPUT_DIR / "library-verification-table.md"


@dataclass(frozen=True)
class PinDefinition:
    pad: str
    name: str
    direction: str
    side: str  # "left", "right", "top", "bottom"


@dataclass(frozen=True)
class BomAttributes:
    manufacturer: str
    mpn: str
    supplier: str
    supplier_pn: str
    alternate_mpn: str
    datasheet: str
    verification_gate: str = "VERIFIED_AGAINST_PRIMARY_DATASHEET"


@dataclass(frozen=True)
class ConsolidatedPassiveSpec:
    deviceset_name: str
    category: str  # "resistor" or "capacitor"
    package_name: str
    value_label: str
    spec_summary: str
    terminal_qty: int
    pad_qty: int
    usage_notes: str
    bom: BomAttributes


STANDARD_LAYERS: tuple[tuple[str, str, str, str], ...] = (
    ("1", "Top", "4", "1"),
    ("2", "Route2", "16", "1"),
    ("15", "Route15", "23", "1"),
    ("16", "Bottom", "1", "1"),
    ("17", "Pads", "2", "1"),
    ("18", "Vias", "2", "1"),
    ("19", "Unrouted", "6", "1"),
    ("20", "Dimension", "24", "1"),
    ("21", "tPlace", "7", "1"),
    ("22", "bPlace", "7", "1"),
    ("23", "tOrigins", "15", "1"),
    ("24", "bOrigins", "15", "1"),
    ("25", "tNames", "7", "1"),
    ("26", "bNames", "7", "1"),
    ("27", "tValues", "7", "1"),
    ("28", "bValues", "7", "1"),
    ("29", "tStop", "7", "3"),
    ("30", "bStop", "7", "6"),
    ("31", "tCream", "7", "4"),
    ("32", "bCream", "7", "5"),
    ("35", "tGlue", "7", "4"),
    ("36", "bGlue", "7", "5"),
    ("39", "tKeepout", "4", "11"),
    ("40", "bKeepout", "1", "11"),
    ("41", "tRestrict", "4", "10"),
    ("42", "bRestrict", "1", "10"),
    ("43", "vRestrict", "2", "10"),
    ("44", "Drills", "7", "1"),
    ("45", "Holes", "7", "1"),
    ("46", "Milling", "3", "1"),
    ("48", "Document", "7", "1"),
    ("49", "Reference", "7", "1"),
    ("51", "tDocu", "7", "1"),
    ("52", "bDocu", "7", "1"),
    ("91", "Nets", "2", "1"),
    ("92", "Busses", "1", "1"),
    ("93", "Pins", "2", "1"),
    ("94", "Symbols", "4", "1"),
    ("95", "Names", "7", "1"),
    ("96", "Values", "7", "1"),
    ("97", "Info", "7", "1"),
    ("98", "Guide", "6", "1"),
)


def fmt(value: float) -> str:
    rounded = round(value, 4)
    if abs(rounded) < 1e-6:
        return "0"
    text = f"{rounded:.4f}".rstrip("0").rstrip(".")
    return text


def add_wire(
    parent: ET.Element,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    width: float,
    layer: str,
    curve: float | None = None,
) -> None:
    attrs = {
        "x1": fmt(x1),
        "y1": fmt(y1),
        "x2": fmt(x2),
        "y2": fmt(y2),
        "width": fmt(width),
        "layer": layer,
    }
    if curve is not None:
        attrs["curve"] = fmt(curve)
    ET.SubElement(parent, "wire", attrs)


def add_rect(parent: ET.Element, x1: float, y1: float, x2: float, y2: float, layer: str) -> None:
    ET.SubElement(
        parent,
        "rectangle",
        {"x1": fmt(min(x1, x2)), "y1": fmt(min(y1, y2)), "x2": fmt(max(x1, x2)), "y2": fmt(max(y1, y2)), "layer": layer},
    )


def add_circle(parent: ET.Element, x: float, y: float, radius: float, width: float, layer: str) -> None:
    ET.SubElement(
        parent,
        "circle",
        {"x": fmt(x), "y": fmt(y), "radius": fmt(radius), "width": fmt(width), "layer": layer},
    )


def add_text(
    parent: ET.Element,
    x: float,
    y: float,
    size: float,
    layer: str,
    content: str,
    align: str = "bottom-left",
) -> None:
    el = ET.SubElement(
        parent,
        "text",
        {"x": fmt(x), "y": fmt(y), "size": fmt(size), "layer": layer, "align": align},
    )
    el.text = content


def add_smd(
    parent: ET.Element,
    name: str,
    x: float,
    y: float,
    dx: float,
    dy: float,
    layer: str = "1",
    roundness: int = 0,
    rot: str = "R0",
    stop: bool = True,
    cream: bool = True,
) -> None:
    attrs = {
        "name": name,
        "x": fmt(x),
        "y": fmt(y),
        "dx": fmt(dx),
        "dy": fmt(dy),
        "layer": layer,
    }
    if roundness > 0:
        attrs["roundness"] = str(roundness)
    if rot != "R0":
        attrs["rot"] = rot
    if not stop:
        attrs["stop"] = "no"
    if not cream:
        attrs["cream"] = "no"
    ET.SubElement(parent, "smd", attrs)


def add_pth_pad(
    parent: ET.Element,
    name: str,
    x: float,
    y: float,
    drill: float,
    diameter: float,
    shape: str = "round",
    rot: str = "R0",
) -> None:
    attrs = {
        "name": name,
        "x": fmt(x),
        "y": fmt(y),
        "drill": fmt(drill),
        "diameter": fmt(diameter),
        "shape": shape,
    }
    if rot != "R0":
        attrs["rot"] = rot
    ET.SubElement(parent, "pad", attrs)


def add_hole(parent: ET.Element, x: float, y: float, drill: float) -> None:
    ET.SubElement(parent, "hole", {"x": fmt(x), "y": fmt(y), "drill": fmt(drill)})


def add_box_outline(parent: ET.Element, half_w: float, half_h: float, width: float, layer: str) -> None:
    add_wire(parent, -half_w, -half_h, half_w, -half_h, width, layer)
    add_wire(parent, half_w, -half_h, half_w, half_h, width, layer)
    add_wire(parent, half_w, half_h, -half_w, half_h, width, layer)
    add_wire(parent, -half_w, half_h, -half_w, -half_h, width, layer)


def add_courtyard_and_labels(
    pkg: ET.Element,
    body_w: float,
    body_h: float,
    courtyard_margin: float = 0.35,
    pin1_marker: tuple[float, float] | None = None,
) -> None:
    hw, hh = body_w / 2.0, body_h / 2.0
    add_box_outline(pkg, hw, hh, 0.12, "51")
    add_box_outline(pkg, hw + courtyard_margin, hh + courtyard_margin, 0.08, "39")
    if pin1_marker is not None:
        add_circle(pkg, pin1_marker[0], pin1_marker[1], 0.15, 0.15, "21")
    add_text(pkg, 0.0, hh + courtyard_margin + 0.55, 0.8, "25", ">NAME", align="bottom-center")
    add_text(pkg, 0.0, -(hh + courtyard_margin + 0.55), 0.8, "27", ">VALUE", align="top-center")


def add_windowpane_cream(
    pkg: ET.Element,
    cx: float,
    cy: float,
    pad_w: float,
    pad_h: float,
    cols: int,
    rows: int,
    target_fill: float = 0.58,
) -> None:
    """Split thermal pad paste into window-pane apertures (~55-60% coverage)."""
    scale = math.sqrt(target_fill)
    total_paste_w = pad_w * scale
    total_paste_h = pad_h * scale
    pane_w = total_paste_w / cols
    pane_h = total_paste_h / rows
    gap_x = (pad_w - total_paste_w) / (cols + 1)
    gap_y = (pad_h - total_paste_h) / (rows + 1)
    start_x = cx - pad_w / 2.0
    start_y = cy - pad_h / 2.0
    for col in range(cols):
        x1 = start_x + gap_x * (col + 1) + pane_w * col
        x2 = x1 + pane_w
        for row in range(rows):
            y1 = start_y + gap_y * (row + 1) + pane_h * row
            y2 = y1 + pane_h
            add_rect(pkg, x1, y1, x2, y2, "31")


def add_rounded_milling_cutout(
    pkg: ET.Element,
    width: float,
    height: float,
    radius: float,
    cx: float = 0.0,
    cy: float = 0.0,
) -> None:
    hw, hh = width / 2.0, height / 2.0
    r = min(radius, hw, hh)
    eps = 1e-6
    if (hw - r) <= eps and (hh - r) > eps:
        # Vertical stadium slot (e.g., GCT USB4105 0.60x1.40/1.70 mm): 2 vertical straights + 2x 180-deg arcs, zero degenerate wires
        add_wire(pkg, cx - hw, cy - hh + r, cx + hw, cy - hh + r, 0.1, "46", curve=180.0)
        add_wire(pkg, cx + hw, cy - hh + r, cx + hw, cy + hh - r, 0.1, "46")
        add_wire(pkg, cx + hw, cy + hh - r, cx - hw, cy + hh - r, 0.1, "46", curve=180.0)
        add_wire(pkg, cx - hw, cy + hh - r, cx - hw, cy - hh + r, 0.1, "46")
        return
    if (hh - r) <= eps and (hw - r) > eps:
        # Horizontal stadium slot: 2 horizontal straights + 2x 180-deg arcs, zero degenerate wires
        add_wire(pkg, cx - hw + r, cy - hh, cx + hw - r, cy - hh, 0.1, "46")
        add_wire(pkg, cx + hw - r, cy - hh, cx + hw - r, cy + hh, 0.1, "46", curve=180.0)
        add_wire(pkg, cx + hw - r, cy + hh, cx - hw + r, cy + hh, 0.1, "46")
        add_wire(pkg, cx - hw + r, cy + hh, cx - hw + r, cy - hh, 0.1, "46", curve=180.0)
        return
    # General rounded rectangle: 4 straight sides + 4 90-degree corner arcs on layer 46 Milling
    add_wire(pkg, cx - hw + r, cy - hh, cx + hw - r, cy - hh, 0.1, "46")
    add_wire(pkg, cx + hw - r, cy - hh, cx + hw, cy - hh + r, 0.1, "46", curve=90.0)
    add_wire(pkg, cx + hw, cy - hh + r, cx + hw, cy + hh - r, 0.1, "46")
    add_wire(pkg, cx + hw, cy + hh - r, cx + hw - r, cy + hh, 0.1, "46", curve=90.0)
    add_wire(pkg, cx + hw - r, cy + hh, cx - hw + r, cy + hh, 0.1, "46")
    add_wire(pkg, cx - hw + r, cy + hh, cx - hw, cy + hh - r, 0.1, "46", curve=90.0)
    add_wire(pkg, cx - hw, cy + hh - r, cx - hw, cy - hh + r, 0.1, "46")
    add_wire(pkg, cx - hw, cy - hh + r, cx - hw + r, cy - hh, 0.1, "46", curve=90.0)


def add_qfn_package(
    packages_el: ET.Element,
    name: str,
    description: str,
    pins_per_side: int,
    pitch: float,
    body_size: float,
    pad_center_offset: float,
    pad_len: float,
    pad_wid: float,
    epad_size: float,
    pane_grid: tuple[int, int],
    gang_stop: bool = False,
    custom_epad_cream_rects: tuple[tuple[float, float, float, float], ...] | None = None,
) -> None:
    pkg = ET.SubElement(packages_el, "package", {"name": name})
    ET.SubElement(pkg, "description").text = description
    half_span = (pins_per_side - 1) * pitch / 2.0

    # Side 1 (Left, top to bottom): 1..N
    for idx in range(pins_per_side):
        pin_num = str(idx + 1)
        y = half_span - idx * pitch
        add_smd(
            pkg,
            pin_num,
            -pad_center_offset,
            y,
            pad_len,
            pad_wid,
            roundness=25,
            stop=not gang_stop,
            cream=not gang_stop,
        )
        if gang_stop:
            add_rect(
                pkg,
                -pad_center_offset - pad_len / 2.0 + 0.02,
                y - 0.09,
                -pad_center_offset + pad_len / 2.0 - 0.02,
                y + 0.09,
                "31",
            )
    # Side 2 (Bottom, left to right): N+1..2N
    for idx in range(pins_per_side):
        pin_num = str(pins_per_side + idx + 1)
        x = -half_span + idx * pitch
        add_smd(
            pkg,
            pin_num,
            x,
            -pad_center_offset,
            pad_wid,
            pad_len,
            roundness=25,
            stop=not gang_stop,
            cream=not gang_stop,
        )
        if gang_stop:
            add_rect(
                pkg,
                x - 0.09,
                -pad_center_offset - pad_len / 2.0 + 0.02,
                x + 0.09,
                -pad_center_offset + pad_len / 2.0 - 0.02,
                "31",
            )
    # Side 3 (Right, bottom to top): 2N+1..3N
    for idx in range(pins_per_side):
        pin_num = str(2 * pins_per_side + idx + 1)
        y = -half_span + idx * pitch
        add_smd(
            pkg,
            pin_num,
            pad_center_offset,
            y,
            pad_len,
            pad_wid,
            roundness=25,
            stop=not gang_stop,
            cream=not gang_stop,
        )
        if gang_stop:
            add_rect(
                pkg,
                pad_center_offset - pad_len / 2.0 + 0.02,
                y - 0.09,
                pad_center_offset + pad_len / 2.0 - 0.02,
                y + 0.09,
                "31",
            )
    # Side 4 (Top, right to left): 3N+1..4N
    for idx in range(pins_per_side):
        pin_num = str(3 * pins_per_side + idx + 1)
        x = half_span - idx * pitch
        add_smd(
            pkg,
            pin_num,
            x,
            pad_center_offset,
            pad_wid,
            pad_len,
            roundness=25,
            stop=not gang_stop,
            cream=not gang_stop,
        )
        if gang_stop:
            add_rect(
                pkg,
                x - 0.09,
                pad_center_offset - pad_len / 2.0 + 0.02,
                x + 0.09,
                pad_center_offset + pad_len / 2.0 - 0.02,
                "31",
            )

    if gang_stop:
        # Continuous gang-opened matte-black LPI solder mask window per side
        win_half_span = half_span + pad_wid / 2.0 + 0.05
        win_inner = pad_center_offset - pad_len / 2.0 - 0.05
        win_outer = pad_center_offset + pad_len / 2.0 + 0.05
        add_rect(pkg, -win_outer, -win_half_span, -win_inner, win_half_span, "29")
        add_rect(pkg, win_inner, -win_half_span, win_outer, win_half_span, "29")
        add_rect(pkg, -win_half_span, -win_outer, win_half_span, -win_inner, "29")
        add_rect(pkg, -win_half_span, win_inner, win_half_span, win_outer, "29")

    # Exposed thermal ground pad with segmented window-pane paste
    epad_name = str(pins_per_side * 4 + 1)
    add_smd(pkg, epad_name, 0.0, 0.0, epad_size, epad_size, cream=False)
    if custom_epad_cream_rects is not None:
        for rx1, ry1, rx2, ry2 in custom_epad_cream_rects:
            add_rect(pkg, rx1, ry1, rx2, ry2, "31")
    else:
        add_windowpane_cream(pkg, 0.0, 0.0, epad_size, epad_size, pane_grid[0], pane_grid[1])

    corner = max(body_size / 2.0, pad_center_offset + pad_len / 2.0) + 0.35
    add_courtyard_and_labels(
        pkg,
        body_size,
        body_size,
        courtyard_margin=max(0.65, (pad_center_offset + pad_len / 2.0 - body_size / 2.0) + 0.30),
        pin1_marker=(-corner, corner),
    )


def add_sot23_package(
    packages_el: ET.Element,
    name: str,
    description: str,
    pin_count: int,
    row_x_offset: float,
    pad_len: float,
    pad_wid: float,
    body_w: float,
    body_h: float,
) -> None:
    pkg = ET.SubElement(packages_el, "package", {"name": name})
    ET.SubElement(pkg, "description").text = description
    pitch = 0.95
    if pin_count == 3:
        # SOT-23-3: Pin 1 bottom-left, Pin 2 bottom-right, Pin 3 top-center (onsemi Case 318 / TI DBZ)
        add_smd(pkg, "1", -pitch, -row_x_offset, pad_wid, pad_len, roundness=15)
        add_smd(pkg, "2", pitch, -row_x_offset, pad_wid, pad_len, roundness=15)
        add_smd(pkg, "3", 0.0, row_x_offset, pad_wid, pad_len, roundness=15)
        cy_hw = max(body_w / 2.0, pitch + pad_wid / 2.0) + 0.25
        cy_hh = max(body_h / 2.0, row_x_offset + pad_len / 2.0) + 0.25
        add_box_outline(pkg, body_w / 2.0, body_h / 2.0, 0.12, "51")
        add_box_outline(pkg, cy_hw, cy_hh, 0.08, "39")
        add_circle(pkg, -1.55, -1.75, 0.15, 0.15, "21")
        add_text(pkg, 0.0, cy_hh + 0.55, 0.8, "25", ">NAME", align="bottom-center")
        add_text(pkg, 0.0, -(cy_hh + 0.55), 0.8, "27", ">VALUE", align="top-center")
    elif pin_count == 5:
        # SOT-23-5 (TI DBV0005A): Left column 1,2,3 (top->bot), Right column 4 (bot), 5 (top)
        add_smd(pkg, "1", -row_x_offset, pitch, pad_len, pad_wid, roundness=15)
        add_smd(pkg, "2", -row_x_offset, 0.0, pad_len, pad_wid, roundness=15)
        add_smd(pkg, "3", -row_x_offset, -pitch, pad_len, pad_wid, roundness=15)
        add_smd(pkg, "4", row_x_offset, -pitch, pad_len, pad_wid, roundness=15)
        add_smd(pkg, "5", row_x_offset, pitch, pad_len, pad_wid, roundness=15)
        cy_hw = max(body_w / 2.0, row_x_offset + pad_len / 2.0) + 0.25
        cy_hh = max(body_h / 2.0, pitch + pad_wid / 2.0) + 0.25
        add_box_outline(pkg, body_w / 2.0, body_h / 2.0, 0.12, "51")
        add_box_outline(pkg, cy_hw, cy_hh, 0.08, "39")
        add_circle(pkg, -(cy_hw + 0.05), cy_hh - 0.05, 0.15, 0.15, "21")
        add_text(pkg, 0.0, cy_hh + 0.55, 0.8, "25", ">NAME", align="bottom-center")
        add_text(pkg, 0.0, -(cy_hh + 0.55), 0.8, "27", ">VALUE", align="top-center")
    elif pin_count == 6:
        # SOT-23-6 (DBV/DDC/SOT23-6L): Left 1,2,3 (top->bot), Right 4,5,6 (bot->top)
        add_smd(pkg, "1", -row_x_offset, pitch, pad_len, pad_wid, roundness=15)
        add_smd(pkg, "2", -row_x_offset, 0.0, pad_len, pad_wid, roundness=15)
        add_smd(pkg, "3", -row_x_offset, -pitch, pad_len, pad_wid, roundness=15)
        add_smd(pkg, "4", row_x_offset, -pitch, pad_len, pad_wid, roundness=15)
        add_smd(pkg, "5", row_x_offset, 0.0, pad_len, pad_wid, roundness=15)
        add_smd(pkg, "6", row_x_offset, pitch, pad_len, pad_wid, roundness=15)
        cy_hw = max(body_w / 2.0, row_x_offset + pad_len / 2.0) + 0.25
        cy_hh = max(body_h / 2.0, pitch + pad_wid / 2.0) + 0.25
        add_box_outline(pkg, body_w / 2.0, body_h / 2.0, 0.12, "51")
        add_box_outline(pkg, cy_hw, cy_hh, 0.08, "39")
        add_circle(pkg, -(cy_hw + 0.05), cy_hh - 0.05, 0.15, 0.15, "21")
        add_text(pkg, 0.0, cy_hh + 0.55, 0.8, "25", ">NAME", align="bottom-center")
        add_text(pkg, 0.0, -(cy_hh + 0.55), 0.8, "27", ">VALUE", align="top-center")
    else:
        raise ValueError(f"Unsupported SOT-23 pin_count: {pin_count}")


def build_all_packages(packages_el: ET.Element) -> None:
    # 1. ESP32-S3-WROOM-1-N16R8 (Espressif Datasheet v1.8 Fig 10-1 p.42 & Fig 11-1 p.45)
    esp = ET.SubElement(packages_el, "package", {"name": "ESP32_S3_WROOM_1_MODULE_41PIN"})
    ET.SubElement(esp, "description").text = (
        "Espressif ESP32-S3-WROOM-1-N16R8 (18.0 x 25.5 x 3.1 mm) per Datasheet v1.8 Fig 10-1/11-1. "
        "Side pads Y=+5.26..-11.25 (7.49 mm top edge to Pin 1/40 center, 1.50 mm bottom edge to Pin 14/27 center), "
        "9-pad 3x3 thermal GND matrix (60% paste), 6.0 x 18.0 mm antenna restrict zone (Y=+6.75..+12.75), "
        "and 9.5 x 23.0 mm ADR-0011 board RF keepout outline (Y=+6.75..+16.25) on layer 48 Document."
    )
    # Origin at center of 18.0 x 25.5 mm module (Y in [-12.75, +12.75]):
    # Per Fig 10-1/11-1: 7.49 + 16.51 + 1.50 = 25.50 mm exact -> Pin 1/40 center Y = +12.75 - 7.49 = +5.26 mm,
    # Pin 14/27 center Y = -12.75 + 1.50 = -11.25 mm (pitch 1.27 mm, pad 1.50 x 0.90 mm @ X = ±8.75 mm).
    y_pin1 = 5.26
    for i in range(14):
        add_smd(esp, str(i + 1), -8.75, y_pin1 - i * 1.27, 1.50, 0.90)
    # Bottom row Pins 15..26 (12 pads, 1.27 mm pitch, centered at X=0 -> span 11*1.27 = 13.97 mm)
    # Protrude 0.50 mm below module bottom (-12.75) -> center Y = -12.75 - 0.50 + 0.75 = -12.50 mm
    x_pin15 = -11 * 1.27 / 2.0
    for i in range(12):
        add_smd(esp, str(15 + i), x_pin15 + i * 1.27, -12.50, 0.90, 1.50)
    # Right column Pins 27..40 (14 pads, bottom to top: -11.25 up to +5.26)
    y_pin27 = y_pin1 - 13 * 1.27
    for i in range(14):
        add_smd(esp, str(27 + i), 8.75, y_pin27 + i * 1.27, 1.50, 0.90)
    # 3x3 GND thermal matrix (Pin 41 = EPAD_1..EPAD_9): 0.90x0.90 pads at 1.40 mm pitch
    # Center at X = -9.0 + 7.5 = -1.50 mm, Y = -12.75 + 10.29 = -2.46 mm per Fig 11-1
    epad_cx, epad_cy = -1.50, -2.46
    idx = 1
    for row in (-1, 0, 1):
        for col in (-1, 0, 1):
            px = epad_cx + col * 1.40
            py = epad_cy + row * 1.40
            add_smd(esp, f"EPAD_{idx}", px, py, 0.90, 0.90, cream=False)
            # 60% paste coverage per sub-pad to prevent module float during reflow
            add_rect(esp, px - 0.35, py - 0.35, px + 0.35, py + 0.35, "31")
            idx += 1
    # Mandatory copper restrict over 6.0 x 18.0 mm module antenna zone (Y = +6.75..+12.75, clears Pad 1/40 +5.71 by 1.04 mm)
    add_rect(esp, -9.0, 6.75, 9.0, 12.75, "41")
    add_rect(esp, -9.0, 6.75, 9.0, 12.75, "42")
    add_rect(esp, -9.0, 6.75, 9.0, 12.75, "43")
    # ADR-0011 extended 9.5 x 23.0 mm board RF keepout reference on layer 48 Document (Y = +6.75..+16.25)
    add_wire(esp, -11.5, 6.75, 11.5, 6.75, 0.12, "48")
    add_wire(esp, 11.5, 6.75, 11.5, 16.25, 0.12, "48")
    add_wire(esp, 11.5, 16.25, -11.5, 16.25, 0.12, "48")
    add_wire(esp, -11.5, 16.25, -11.5, 6.75, 0.12, "48")
    add_text(esp, 0.0, 9.75, 1.0, "48", "ANTENNA_KEEPOUT_NO_COPPER_L1_TO_L4", align="center")
    add_courtyard_and_labels(esp, 18.0, 25.5, courtyard_margin=0.80, pin1_marker=(-10.10, 5.95))

    # 2. Microchip USB2514B-AEZC (36-QFN Legacy / identical land pattern to 36-SQFN /M2 per DS00001692E pp.48-49)
    add_qfn_package(
        packages_el,
        name="QFN36_6X6MM_0P50MM_EPAD3P7",
        description=(
            "Microchip 36-Lead QFN (Legacy; pin/footprint-identical to 36-SQFN /M2) 6.0x6.0x0.90 mm, 0.50 mm pitch "
            "per DS00001692E pp.48-49: GD/GE=4.60 mm (0.28x0.90 mm pads @ ±2.75 mm), 3.70x3.70 mm EPAD w/ 3x3 paste. "
            "Append -TR for Tape & Reel (USB2514B-AEZC-TR / USB2514BI-AEZG-TR)."
        ),
        pins_per_side=9,
        pitch=0.50,
        body_size=6.0,
        pad_center_offset=2.75,
        pad_len=0.90,
        pad_wid=0.28,
        epad_size=3.70,
        pane_grid=(3, 3),
    )

    # 3. Silicon Labs CP2102N-A02-GQFN24R (QFN-24 4.0x4.0 mm, Table 7.2 pp.39-40: 0.30x0.85 pads @ ±1.95, 2.55x2.55 EPAD, 2x2 0.90 mm paste @ 1.20 mm pitch)
    add_qfn_package(
        packages_el,
        name="QFN24_4X4MM_0P50MM_EPAD2P55",
        description=(
            "Silicon Labs QFN-24 4.0x4.0x0.75 mm (NOT QFN-28), 0.50 mm pitch per Rev 1.5 Table 7.2 pp.39-40: "
            "0.30x0.85 mm perimeter pads @ ±1.95 mm, 2.55x2.55 mm EPAD w/ 2x2 0.90x0.90 mm tCream on 1.20 mm pitch."
        ),
        pins_per_side=6,
        pitch=0.50,
        body_size=4.0,
        pad_center_offset=1.95,
        pad_len=0.85,
        pad_wid=0.30,
        epad_size=2.55,
        pane_grid=(2, 2),
        custom_epad_cream_rects=(
            (-1.05, -1.05, -0.15, -0.15),
            (0.15, -1.05, 1.05, -0.15),
            (-1.05, 0.15, -0.15, 1.05),
            (0.15, 0.15, 1.05, 1.05),
        ),
    )

    # 4. Analog Devices MAX98357AETE+T (TQFN-16 3.0x3.0 mm Outline 21-0136 T1633-4 pp.35/37: 1.10x1.10 mm EPAD, 4x 0.42x0.42 paste strictly inside ±0.55 mm)
    add_qfn_package(
        packages_el,
        name="TQFN16_3X3MM_0P50MM_EPAD1P1",
        description=(
            "Analog Devices TQFN-16 3.0x3.0x0.75 mm (Outline 21-0136 T1633-4, pp.35/37), 0.50 mm pitch: "
            "0.28x0.80 mm perimeter pads @ ±1.40 mm, 1.10x1.10 mm EPAD w/ 2x2 0.42x0.42 mm tCream (58.3%, strictly inside ±0.55 mm)."
        ),
        pins_per_side=4,
        pitch=0.50,
        body_size=3.0,
        pad_center_offset=1.40,
        pad_len=0.80,
        pad_wid=0.28,
        epad_size=1.10,
        pane_grid=(2, 2),
        custom_epad_cream_rects=(
            (-0.50, -0.50, -0.08, -0.08),
            (0.08, -0.50, 0.50, -0.08),
            (-0.50, 0.08, -0.08, 0.50),
            (0.08, 0.08, 0.50, 0.50),
        ),
    )

    # 5. TI LM27762DSSR (DSS0012B 12-WSON 2.0x3.0 mm, TI p.28 exact: 12x 0.50x0.25 @ X=±0.95, EP 1.00x2.65)
    lm = ET.SubElement(packages_el, "package", {"name": "WSON12_DSS0012B_2X3MM_EPAD"})
    ET.SubElement(lm, "description").text = (
        "Texas Instruments DSS0012B 12-WSON (2.0x3.0x0.75 mm, 0.50 mm pitch) per ti-lm27762.pdf p.28. "
        "Exposed thermal pad 1.00x2.65 mm with 1x3 window-pane solder paste (~58% coverage)."
    )
    for i in range(6):
        y = 1.25 - i * 0.50
        add_smd(lm, str(i + 1), -0.95, y, 0.50, 0.25, roundness=20)
        add_smd(lm, str(12 - i), 0.95, y, 0.50, 0.25, roundness=20)
    add_smd(lm, "13", 0.0, 0.0, 1.00, 2.65, cream=False)
    add_windowpane_cream(lm, 0.0, 0.0, 1.00, 2.65, cols=1, rows=3)
    add_courtyard_and_labels(lm, 2.0, 3.0, courtyard_margin=0.45, pin1_marker=(-1.45, 1.65))

    # 6. SOT-23-6 (DDC / DBV / SOT23-6L) — exact ST p.13 & TI DDC/DBV footprint (2.30 mm row span, 0.60x1.10 pads)
    add_sot23_package(
        packages_el,
        name="SOT23_6_0P95MM_PITCH",
        description="Standard 6-pin SOT-23 (TI DBV/DDC, ST SOT23-6L), 0.95 mm pitch, 2.30 mm row center-to-center.",
        pin_count=6,
        row_x_offset=1.15,
        pad_len=1.10,
        pad_wid=0.58,
        body_w=1.60,
        body_h=2.90,
    )

    # 7. SOT-23-5 (TI DBV0005A exact per SBVS338H p.57 & SCLS743E p.24: 2.60 mm row C-to-C @ X=±1.30, 1.10x0.60 pads)
    add_sot23_package(
        packages_el,
        name="SOT23_5_0P95MM_PITCH",
        description="Standard 5-pin SOT-23 (TI DBV0005A per SBVS338H p.57 / SCLS743E p.24), 0.95 mm pitch, 2.60 mm row C-to-C (1.10x0.60 mm pads @ ±1.30 mm), ±2.10x±1.70 mm courtyard.",
        pin_count=5,
        row_x_offset=1.30,
        pad_len=1.10,
        pad_wid=0.60,
        body_w=1.60,
        body_h=2.90,
    )

    # 8. SOT-23-3 (TI DBZ & onsemi Case 318 Style 6: 0.56x0.95 pads, 0.95 half-pitch, 1.95 mm vertical center-to-center)
    add_sot23_package(
        packages_el,
        name="SOT23_3_0P95MM_PITCH",
        description="Standard 3-pin SOT-23 (TI DBZ / onsemi Case 318), 0.95 mm half-pitch, 1.95 mm vertical span.",
        pin_count=3,
        row_x_offset=0.975,
        pad_len=0.95,
        pad_wid=0.56,
        body_w=2.90,
        body_h=1.30,
    )

    # 9. Opsco SK6812MINI-E Reverse-Mount 3228 RGB LED (opsco-sk6812mini-e.pdf Rev02 p.4 Sec.4 back/solder-side view!)
    # Viewed from +Z on Layer 1 (back of LED, emitting lens facing DOWN -Z): CLOCKWISE 1->2->3->4!
    # Pin 1 VDD (Top-Right), Pin 2 DOUT (Bottom-Right), Pin 3 GND chamfer (Bottom-Left!), Pin 4 DIN (Top-Left)
    led = ET.SubElement(packages_el, "package", {"name": "SK6812MINI_E_REVERSE_MOUNT_CUTOUT"})
    ET.SubElement(led, "description").text = (
        "Opsco SK6812MINI-E reverse-mount addressable RGB LED per Rev02 p.4 Sec.4 (Top solder-side / back-of-LED view = CW). "
        "Pin 1 VDD (TR), Pin 2 DOUT (BR), Pin 3 GND chamfer (BL!), Pin 4 DIN (TL). "
        "3.60x3.20 mm (R0.40) Layer 46 Milling cutout clears 3.30x2.90 mm max square body with 0.30 mm copper-to-milling DRC clearance."
    )
    add_smd(led, "1", 2.80, 0.75, 1.40, 0.82)
    add_smd(led, "2", 2.80, -0.75, 1.40, 0.82)
    add_smd(led, "3", -2.80, -0.75, 1.40, 0.82)
    add_smd(led, "4", -2.80, 0.75, 1.40, 0.82)
    add_rounded_milling_cutout(led, width=3.60, height=3.20, radius=0.40)
    # Chamfer indicator on silkscreen at Pin 3 (Bottom-Left) + Pin 1 dot (Top-Right, >=0.23 mm clear of Pad 1)
    add_wire(led, -1.95, -1.45, -1.45, -1.95, 0.15, "21")
    add_courtyard_and_labels(led, 7.20, 3.20, courtyard_margin=0.40, pin1_marker=(3.85, 1.45))

    # 10. Raspberry Pi RP2040 (QFN-56, 7.0x7.0 mm, 0.40 mm pitch, 3.20x3.20 mm EPAD, gang-opened tStop per Fig 168 p.585)
    add_qfn_package(
        packages_el,
        name="QFN56_7X7MM_0P40MM_RP2040_GANG_MASK",
        description="Raspberry Pi RP2040 QFN-56 (7.0x7.0 mm, 0.40 mm pitch) per Datasheet Fig 168 p.585. "
        "3.20x3.20 mm GND EPAD (Pin 57) w/ 2x2 window-pane paste + gang-opened tStop per row for matte-black LPI.",
        pins_per_side=14,
        pitch=0.40,
        body_size=7.0,
        pad_center_offset=3.4375,
        pad_len=0.875,
        pad_wid=0.20,
        epad_size=3.20,
        pane_grid=(2, 2),
        gang_stop=True,
    )

    # 11. GigaDevice GD25Q16ESIGR / Winbond W25Q128JVSIQ (208-mil wide SOP-8, 1.27 mm pitch)
    soic8 = ET.SubElement(packages_el, "package", {"name": "SOP8_208MIL_WIDE_1P27MM_PITCH"})
    ET.SubElement(soic8, "description").text = (
        "208-mil wide SOP-8 (5.28 mm body, 7.90 mm lead span, 1.27 mm pitch, ±4.65 mm courtyard) for GigaDevice GD25Q16ESIGR "
        "and 100% drop-in 2nd-source Winbond W25Q128JVSIQ (NOT 150-mil narrow SOP-8)."
    )
    for i in range(4):
        y = 1.905 - i * 1.27
        add_smd(soic8, str(i + 1), -3.50, y, 1.80, 0.65)
        add_smd(soic8, str(8 - i), 3.50, y, 1.80, 0.65)
    add_box_outline(soic8, 2.65, 2.65, 0.12, "51")
    add_box_outline(soic8, 4.65, 3.25, 0.08, "39")
    add_circle(soic8, -4.80, 2.35, 0.15, 0.15, "21")
    add_text(soic8, 0.0, 3.80, 0.8, "25", ">NAME", align="bottom-center")
    add_text(soic8, 0.0, -3.80, 0.8, "27", ">VALUE", align="top-center")

    # 12. TI TPS2116DRLR (DRL0008A SOT-583 1.6x2.1 mm, TI p.23 exact: 8x 0.67x0.30 @ X=±0.74, NO THERMAL PAD!)
    drl = ET.SubElement(packages_el, "package", {"name": "SOT583_DRL0008A_NO_EPAD"})
    ET.SubElement(drl, "description").text = (
        "Texas Instruments DRL0008A SOT-583 8-pin (1.6x2.1x0.60 mm, 0.50 mm pitch) per ti-tps2116.pdf p.23. "
        "STRICTLY NO EXPOSED THERMAL PAD."
    )
    for i in range(4):
        y = 0.75 - i * 0.50
        add_smd(drl, str(i + 1), -0.74, y, 0.67, 0.30, roundness=20)
        add_smd(drl, str(8 - i), 0.74, y, 0.67, 0.30, roundness=20)
    add_courtyard_and_labels(drl, 1.60, 2.10, courtyard_margin=0.40, pin1_marker=(-1.35, 1.15))

    # 13. TI TS3USB221ARSER (RSE0010A UQFN-10 1.5x2.0 mm, TI p.25 exact: 8 side pads + 2 end pads, NO EPAD, gang tStop)
    rse = ET.SubElement(packages_el, "package", {"name": "UQFN10_RSE0010A_GANG_MASK"})
    ET.SubElement(rse, "description").text = (
        "Texas Instruments RSE0010A UQFN-10 (1.5x2.0x0.55 mm) per ti-ts3usb221a.pdf p.25. "
        "4 pads/side (0.50 mm pitch, X=±0.675) + 2 end pads (Pins 5,10 @ Y=±0.90), NO thermal pad, gang-opened tStop."
    )
    side_y = (0.75, 0.25, -0.25, -0.75)
    side_h = (0.25, 0.20, 0.20, 0.25)
    for i in range(4):
        add_smd(rse, str(i + 1), -0.675, side_y[i], 0.55, side_h[i], roundness=20, stop=False, cream=False)
        add_rect(rse, -0.92, side_y[i] - 0.085, -0.43, side_y[i] + 0.085, "31")
        add_smd(rse, str(9 - i), 0.675, side_y[i], 0.55, side_h[i], roundness=20, stop=False, cream=False)
        add_rect(rse, 0.43, side_y[i] - 0.085, 0.92, side_y[i] + 0.085, "31")
    add_smd(rse, "5", 0.0, -0.90, 0.30, 0.60, roundness=20, cream=False)
    add_rect(rse, -0.12, -1.16, 0.12, -0.64, "31")
    add_smd(rse, "10", 0.0, 0.90, 0.30, 0.60, roundness=20, cream=False)
    add_rect(rse, -0.12, 0.64, 0.12, 1.16, "31")
    # Gang-opened tStop windows on left/right 4-pin rows for matte-black LPI
    add_rect(rse, -1.00, -0.93, -0.35, 0.93, "29")
    add_rect(rse, 0.35, -0.93, 1.00, 0.93, "29")
    add_courtyard_and_labels(rse, 1.50, 2.00, courtyard_margin=0.45, pin1_marker=(-1.25, 1.15))

    # 14. Hirose FH35C-45S-0.3SHW(50) (Hirose FH35C Catalog pp.3-4 & p.12 exact!)
    fh = ET.SubElement(packages_el, "package", {"name": "HIROSE_FH35C_45PIN_0P3MM_STAGGERED"})
    ET.SubElement(fh, "description").text = (
        "Hirose FH35C-45S-0.3SHW(50) 45-pos 0.30 mm staggered back-flip ZIF FPC connector (15.1x3.35x0.90 mm closed, 4.20 mm actuator open) "
        "per Hirose Catalog pp.3-4/12. Odd row (+Y FRONT/FPC-entry): 0.30x0.80 @ Y=+1.400; Even row (-Y REAR/actuator): 0.30x0.65 @ Y=-1.475 "
        "(2.150 mm inner copper gap, 3.600 mm outer span, 2.875 mm C-to-C). Outer-aligned 0.10 mm stencil paste (2.400 mm inner paste gap). "
        "Hold-down tabs 46/47: 0.40x0.95 @ (±7.30, +1.125) w/ 0.30x0.70 outer-aligned paste. PHYSICAL GATE #22: confirm Pin-1 before Gerber freeze."
    )
    # 45 staggered pins centered at X=0: Pin i (1..45) at X = (i - 23) * 0.30 mm
    # Odd pins (1,3..45, 23 pins) on +Y FRONT/FPC-entry row: Y = +1.400 (Y in [+1.000, +1.800]), paste flush at +1.800 ([+1.150, +1.800])
    # Even pins (2,4..44, 22 pins) on -Y REAR/actuator row: Y = -1.475 (Y in [-1.800, -1.150]), paste flush at -1.800 ([-1.800, -1.250])
    for pin_idx in range(1, 46):
        x = (pin_idx - 23) * 0.30
        if pin_idx % 2 == 1:
            add_smd(fh, str(pin_idx), x, 1.400, 0.30, 0.80, cream=False)
            add_rect(fh, x - 0.115, 1.150, x + 0.115, 1.800, "31")
        else:
            add_smd(fh, str(pin_idx), x, -1.475, 0.30, 0.65, cream=False)
            add_rect(fh, x - 0.115, -1.800, x + 0.115, -1.250, "31")
    # Reinforcing metal fitting hold-down tabs (Pins 46, 47) on ODD/FPC-entry (+Y) side per Hirose p.4:
    # 0.40 x 0.95 mm copper at |X| in [7.10, 7.50], Y in [+0.650, +1.600] -> center (±7.30, +1.125)
    # 0.30 x 0.70 mm outer-edge-aligned 0.10 mm stencil paste at |X| in [7.20, 7.50], Y in [+0.900, +1.600]
    add_smd(fh, "46", -7.30, 1.125, 0.40, 0.95, cream=False)
    add_rect(fh, -7.50, 0.900, -7.20, 1.600, "31")
    add_smd(fh, "47", 7.30, 1.125, 0.40, 0.95, cream=False)
    add_rect(fh, 7.20, 0.900, 7.50, 1.600, "31")
    # Closed body 15.10x3.35 mm (tDocu), actuator-open clearance to Y=-2.525 (Document), courtyard, FPC-entry/actuator markings
    add_box_outline(fh, 7.55, 1.675, 0.12, "51")
    add_wire(fh, -7.55, -2.525, 7.55, -2.525, 0.10, "48")
    add_wire(fh, -8.10, -2.80, 8.10, -2.80, 0.08, "39")
    add_wire(fh, 8.10, -2.80, 8.10, 2.40, 0.08, "39")
    add_wire(fh, 8.10, 2.40, -8.10, 2.40, 0.08, "39")
    add_wire(fh, -8.10, 2.40, -8.10, -2.80, 0.08, "39")
    add_circle(fh, -6.60, 2.25, 0.15, 0.15, "21")
    add_text(fh, 0.0, 2.05, 0.65, "48", "FPC_ENTRY_SIDE_(+Y_ODD_1..45)", align="bottom-center")
    add_text(fh, 0.0, -2.10, 0.65, "48", "BACK_FLIP_ACTUATOR_(-Y_EVEN_2..44)", align="top-center")
    add_text(fh, 0.0, 2.95, 0.8, "25", ">NAME", align="bottom-center")
    add_text(fh, 0.0, -3.25, 0.8, "27", ">VALUE", align="top-center")

    # 15. GCT USB4105-GF-A (gct-usb4105-gf-a.pdf Rev B4 Sheet 1/2 exact!)
    # Origin: X=0 centerline, Y=0 front shield slot centerline; PCB_EDGE at Y=-2.60; rear body at Y=+4.75;
    # 12 SMD pads at Y=+4.755 (spanning 4.18..5.33); rear shield slots SHIELD_3/4 at Y=+4.18; 2x NPTH Ø0.65 at (±2.89, +3.68).
    usbc = ET.SubElement(packages_el, "package", {"name": "GCT_USB4105_GF_A_USBC_16PIN"})
    ET.SubElement(usbc, "description").text = (
        "GCT USB4105-GF-A 16-pin USB 2.0 Type-C receptacle (8.94x7.35x3.31 mm H, 1.73 mm centerline, 0.95 mm shell stakes) "
        "per GCT Rev B4 Sheet 1/2: 12 SMD pads @ Y=+4.755, 4 vertical R90 PTH shield slots @ Y=0 / +4.18 (layer 46 Milling), "
        "2x Ø0.65 mm NPTH locating holes @ (±2.89, +3.68), PCB_EDGE @ Y=-2.60 mm."
    )
    usbc_pads: tuple[tuple[str, float, float], ...] = (
        ("A1_B12", -3.20, 0.60),
        ("A4_B9", -2.40, 0.60),
        ("B8", -1.75, 0.30),
        ("A5", -1.25, 0.30),
        ("B7", -0.75, 0.30),
        ("A6", -0.25, 0.30),
        ("A7", 0.25, 0.30),
        ("B6", 0.75, 0.30),
        ("A8", 1.25, 0.30),
        ("B5", 1.75, 0.30),
        ("B4_A9", 2.40, 0.60),
        ("B1_A12", 3.20, 0.60),
    )
    for pad_name, px, pw in usbc_pads:
        add_smd(usbc, pad_name, px, 4.755, pw, 1.15)
    # 4 vertical (rot="R90") PTH shield stake pads + non-degenerate layer 46 Milling slots at X = ±4.32 mm:
    # Front stakes @ Y=0.00: 0.60x1.40 slot, 1.00x2.00 vertical long copper pad (>= 1.00x1.80 spec)
    # Rear stakes @ Y=+4.18: 0.60x1.70 slot, 1.05x2.10 vertical long copper pad (exact 2.10 mm length, 0.295 mm clear of A1_B12)
    add_pth_pad(usbc, "SHIELD_1", -4.32, 0.00, drill=0.60, diameter=1.00, shape="long", rot="R90")
    add_pth_pad(usbc, "SHIELD_2", 4.32, 0.00, drill=0.60, diameter=1.00, shape="long", rot="R90")
    add_pth_pad(usbc, "SHIELD_3", -4.32, 4.18, drill=0.60, diameter=1.05, shape="long", rot="R90")
    add_pth_pad(usbc, "SHIELD_4", 4.32, 4.18, drill=0.60, diameter=1.05, shape="long", rot="R90")
    add_rounded_milling_cutout(usbc, 0.60, 1.40, 0.30, cx=-4.32, cy=0.00)
    add_rounded_milling_cutout(usbc, 0.60, 1.40, 0.30, cx=4.32, cy=0.00)
    add_rounded_milling_cutout(usbc, 0.60, 1.70, 0.30, cx=-4.32, cy=4.18)
    add_rounded_milling_cutout(usbc, 0.60, 1.70, 0.30, cx=4.32, cy=4.18)
    # 2 NPTH plastic positioning peg holes Ø0.65 mm at X = ±2.89 mm, Y = +3.68 mm
    add_hole(usbc, -2.89, 3.68, 0.65)
    add_hole(usbc, 2.89, 3.68, 0.65)
    # PCB edge reference line on layer 48 Document & 8.94x7.35 mm body outline on layer 51 tDocu (Y = -2.60..+4.75)
    add_wire(usbc, -5.20, -2.60, 5.20, -2.60, 0.15, "48")
    add_text(usbc, 0.0, -3.05, 0.7, "48", "PCB_EDGE", align="top-center")
    add_wire(usbc, -4.47, -2.60, 4.47, -2.60, 0.12, "51")
    add_wire(usbc, 4.47, -2.60, 4.47, 4.75, 0.12, "51")
    add_wire(usbc, 4.47, 4.75, -4.47, 4.75, 0.12, "51")
    add_wire(usbc, -4.47, 4.75, -4.47, -2.60, 0.12, "51")
    add_wire(usbc, -5.15, -2.95, 5.15, -2.95, 0.08, "39")
    add_wire(usbc, 5.15, -2.95, 5.15, 5.65, 0.08, "39")
    add_wire(usbc, 5.15, 5.65, -5.15, 5.65, 0.08, "39")
    add_wire(usbc, -5.15, 5.65, -5.15, -2.95, 0.08, "39")
    add_text(usbc, 0.0, 5.95, 0.8, "25", ">NAME", align="bottom-center")
    add_text(usbc, 0.0, -3.95, 0.8, "27", ">VALUE", align="top-center")

    # 16. Mill-Max 829-22-005-20-001101 (5-pin 2.54 mm R/A THT spring pogo header, Datasheet pp.1-4 exact!)
    mm829 = ET.SubElement(packages_el, "package", {"name": "MILL_MAX_829_5PIN_RA_POGO_THT"})
    ET.SubElement(mm829, "description").text = (
        "Mill-Max 829-22-005-20-001101 5-pin 2.54 mm R/A THT spring pogo header (ADR-0012: Pin #0929, 0.635 mm tail, "
        "Ø0.90 mm PTH >= 0.84 mm min / Ø1.65 mm pad, 2x Ø1.50 mm NPTH alignment holes @ (±5.08, -3.76) per p.4, "
        "asymmetric -Y plungers to Y=-10.54 mm). Plunger centerline Z_pogo = 10.17 mm (1.27 mm above Z=8.90 mm PCB top; 11.44 mm insulator top)."
    )
    for i in range(5):
        x = (i - 2.0) * 2.54
        add_pth_pad(mm829, str(i + 1), x, 0.0, drill=0.90, diameter=1.65, shape="square" if i == 0 else "round")
    # Mandatory 2x NPTH alignment holes (>= 1.45 mm min per Datasheet p.4) for 0.99 mm square pegs under Pin 1 & Pin 5
    add_hole(mm829, -5.08, -3.76, 1.50)
    add_hole(mm829, 5.08, -3.76, 1.50)
    # Asymmetric -Y R/A body outline (tDocu): tail bend +0.32..-3.28, insulator -3.28..-7.47, uncompressed plungers -7.47..-10.54
    add_wire(mm829, -5.40, 0.32, 5.40, 0.32, 0.12, "51")
    add_wire(mm829, 5.40, 0.32, 5.40, -3.28, 0.12, "51")
    add_wire(mm829, -5.40, -3.28, -5.40, 0.32, 0.12, "51")
    add_wire(mm829, -6.35, -3.28, 6.35, -3.28, 0.12, "51")
    add_wire(mm829, 6.35, -3.28, 6.35, -7.47, 0.12, "51")
    add_wire(mm829, 6.35, -7.47, -6.35, -7.47, 0.12, "51")
    add_wire(mm829, -6.35, -7.47, -6.35, -3.28, 0.12, "51")
    for i in range(5):
        px = (i - 2.0) * 2.54
        add_wire(mm829, px - 0.50, -7.47, px - 0.50, -10.54, 0.10, "51")
        add_wire(mm829, px - 0.50, -10.54, px + 0.50, -10.54, 0.10, "51")
        add_wire(mm829, px + 0.50, -10.54, px + 0.50, -7.47, 0.10, "51")
    # Mid-stroke (-9.84) & full compression (-9.14) reference lines + mating direction on layer 48 Document
    add_wire(mm829, -6.35, -9.84, 6.35, -9.84, 0.08, "48")
    add_wire(mm829, -6.35, -9.14, 6.35, -9.14, 0.08, "48")
    add_text(mm829, 0.0, -5.35, 0.8, "48", "PLUNGERS_FACE_-Y", align="center")
    # Courtyard (tKeepout layer 39)
    add_wire(mm829, -6.85, -10.80, 6.85, -10.80, 0.08, "39")
    add_wire(mm829, 6.85, -10.80, 6.85, 1.20, 0.08, "39")
    add_wire(mm829, 6.85, 1.20, -6.85, 1.20, 0.08, "39")
    add_wire(mm829, -6.85, 1.20, -6.85, -10.80, 0.08, "39")
    # Pin-1 silkscreen dot strictly clear (>= 0.40 mm) of square Pad 1
    add_circle(mm829, -5.08, 1.45, 0.15, 0.15, "21")
    add_text(mm829, 0.0, 1.85, 0.8, "25", ">NAME", align="bottom-center")
    add_text(mm829, 0.0, -11.35, 0.8, "27", ">VALUE", align="top-center")

    # 17. Mill-Max 399-10-105-10-008000 (5-pin 2.54 mm R/A THT flat gold target MM #1940, Datasheet pp.1-2 exact!)
    mm399 = ET.SubElement(packages_el, "package", {"name": "MILL_MAX_399_5PIN_RA_TARGET_THT"})
    ET.SubElement(mm399, "description").text = (
        "Mill-Max 399-10-105-10-008000 5-pin 2.54 mm R/A THT flat gold target strip (ADR-0012: Pin #1940, NOT -009000!, "
        "0.457 mm tail, Ø0.68 mm PTH / Ø1.50 mm pad, asymmetric +Y target face @ Y=+5.588 mm opposite 829's -Y plungers for 1-to-1 R0 mating). "
        "Target centerline Z_pogo = 10.17 mm (1.27 mm above Z=8.90 mm PCB top; 11.44 mm insulator top)."
    )
    for i in range(5):
        x = (i - 2.0) * 2.54
        add_pth_pad(mm399, str(i + 1), x, 0.0, drill=0.68, diameter=1.50, shape="square" if i == 0 else "round")
    # Asymmetric +Y R/A target body outline (tDocu): bent tail 0..+2.794, insulator +2.794..+5.588 (flat gold face @ +5.588)
    add_wire(mm399, -5.40, 0.00, 5.40, 0.00, 0.12, "51")
    add_wire(mm399, 5.40, 0.00, 5.40, 2.794, 0.12, "51")
    add_wire(mm399, -5.40, 2.794, -5.40, 0.00, 0.12, "51")
    add_wire(mm399, -6.35, 2.794, 6.35, 2.794, 0.12, "51")
    add_wire(mm399, 6.35, 2.794, 6.35, 5.588, 0.12, "51")
    add_wire(mm399, 6.35, 5.588, -6.35, 5.588, 0.20, "51")
    add_wire(mm399, -6.35, 5.588, -6.35, 2.794, 0.12, "51")
    add_text(mm399, 0.0, 4.20, 0.8, "48", "MATING_TARGET_FACE_+Y", align="center")
    # Courtyard (tKeepout layer 39)
    add_wire(mm399, -6.85, -1.10, 6.85, -1.10, 0.08, "39")
    add_wire(mm399, 6.85, -1.10, 6.85, 6.10, 0.08, "39")
    add_wire(mm399, 6.85, 6.10, -6.85, 6.10, 0.08, "39")
    add_wire(mm399, -6.85, 6.10, -6.85, -1.10, 0.08, "39")
    # Pin-1 silkscreen dot strictly clear (>= 0.47 mm) of square Pad 1
    add_circle(mm399, -5.08, -1.45, 0.15, 0.15, "21")
    add_text(mm399, 0.0, 6.55, 0.8, "25", ">NAME", align="bottom-center")
    add_text(mm399, 0.0, -1.85, 0.8, "27", ">VALUE", align="top-center")

    # 18. JST SM02B-GHS-TB (2-pin 1.25 mm R/A side-entry SMT GH speaker header + 2 tabs, jst-gh-series.pdf p.2)
    jst = ET.SubElement(packages_el, "package", {"name": "JST_SM02B_GHS_TB_RA_2PIN"})
    ET.SubElement(jst, "description").text = (
        "JST SM02B-GHS-TB 2-pin 1.25 mm side-entry R/A SMT GH header (5.75x4.05x4.25 mm mated H) per eGH.pdf p.2. "
        "Mates with GHR-02V-S for Same Sky CES-693118-34L200 rear speaker."
    )
    # Signal pads 1 & 2: 0.60x1.70 mm at X = ±0.625, Y = +1.85 mm (3.7..5.4 mm from front edge; centered at Y=0 -> -2.7..+2.7)
    add_smd(jst, "1", -0.625, 1.85, 0.60, 1.70)
    add_smd(jst, "2", 0.625, 1.85, 0.60, 1.70)
    # Reinforcement tabs M1 & M2: 1.00x2.70 mm at X = ±2.475 mm (0.625 + 1.35 + 0.50), Y = -1.35 mm
    add_smd(jst, "M1", -2.475, -1.35, 1.00, 2.70)
    add_smd(jst, "M2", 2.475, -1.35, 1.00, 2.70)
    add_courtyard_and_labels(jst, 5.75, 5.40, courtyard_margin=0.45, pin1_marker=(-1.20, 2.95))

    # 19. Kailh CPG151101S11 5-Pin MX Hot-Swap Socket (KHA-PG1511-094EN p.1 & KH-PS1607-10 p.9 + Cherry MX p.2)
    # CRITICAL: SMD pads 1 & 2 MUST be on layer="16" (Bottom copper) while the 5 NPTH holes stay in unmirrored Top-View
    # south-facing orientation — placing at R0 on Top puts MX switch on Top & Kailh socket on Bottom with ZERO chirality flip!
    kailh = ET.SubElement(packages_el, "package", {"name": "KAILH_CPG151101S11_MX_5PIN_HOTSWAP"})
    ET.SubElement(kailh, "description").text = (
        "Kailh CPG151101S11 5-pin Cherry MX hot-swap socket per KHA-PG1511-094EN p.1 / KH-PS1607-10 p.9 & Cherry MX spec p.2. "
        "Place unmirrored (R0 on Top): Top-View south-facing 5-pin NPTH holes (Ø4.00 center, 2x Ø1.70 stabilizers, 2x Ø3.00 socket bosses) "
        "+ Bottom-copper (layer 16) SMD pads 2.55x2.50 @ (-7.36,+2.54) and (+6.09,+5.08) (13.45 mm pitch, 0.775 mm hole clearance). "
        "RGB NOTE: Use transparent-housing Cherry MX2A-G1NA (3-pin RGB, supported by 1.5 mm plate) or TTC Silent Bluish White V2; "
        "MX2A-G1NW has opaque black housing that blocks south-facing per-key RGB."
    )
    # Switch center at (0,0), south-facing LED on -Y (Y=-5.08), switch pins on +Y: (-3.81, +2.54) and (+2.54, +5.08)
    add_hole(kailh, 0.0, 0.0, 4.00)
    add_hole(kailh, -5.08, 0.0, 1.70)
    add_hole(kailh, 5.08, 0.0, 1.70)
    add_hole(kailh, -3.81, 2.54, 3.00)
    add_hole(kailh, 2.54, 5.08, 3.00)
    add_smd(kailh, "1", -7.36, 2.54, 2.55, 2.50, layer="16")
    add_smd(kailh, "2", 6.09, 5.08, 2.55, 2.50, layer="16")
    # Top 14.0x14.0 mm switch body (tDocu), 18.2x18.2 mm 1U XDA keycap keepout (tKeepout), Bottom socket outline (bDocu/bKeepout)
    add_box_outline(kailh, 7.0, 7.0, 0.12, "51")
    add_box_outline(kailh, 9.1, 9.1, 0.08, "39")
    add_wire(kailh, -6.085, 0.25, 4.815, 0.25, 0.12, "52")
    add_wire(kailh, 4.815, 0.25, 4.815, 7.35, 0.12, "52")
    add_wire(kailh, 4.815, 7.35, -6.085, 7.35, 0.12, "52")
    add_wire(kailh, -6.085, 7.35, -6.085, 0.25, 0.12, "52")
    add_wire(kailh, -9.00, 0.00, 7.75, 0.00, 0.08, "40")
    add_wire(kailh, 7.75, 0.00, 7.75, 7.75, 0.08, "40")
    add_wire(kailh, 7.75, 7.75, -9.00, 7.75, 0.08, "40")
    add_wire(kailh, -9.00, 7.75, -9.00, 0.00, 0.08, "40")
    add_text(kailh, 0.0, 9.6, 0.8, "25", ">NAME", align="bottom-center")
    add_text(kailh, 0.0, -9.6, 0.8, "27", ">VALUE", align="top-center")

    # 20. Abracon ABM8 SMD-3225 Crystal (abracon-abm8.pdf p.2 exact: 4x 1.30x1.05 pads @ X=±1.15, Y=±0.875)
    xtal = ET.SubElement(packages_el, "package", {"name": "CRYSTAL_SMD_3225_4PAD_ABM8"})
    ET.SubElement(xtal, "description").text = (
        "Abracon ABM8 SMD-3225 4-pad ceramic crystal (3.2x2.5x0.80 mm) per abracon-abm8.pdf p.2. "
        "Top view: Pin 1 XTAL1 (BL), Pin 2 GND (BR), Pin 3 XTAL2 (TR), Pin 4 GND (TL)."
    )
    add_smd(xtal, "1", -1.15, -0.875, 1.30, 1.05)
    add_smd(xtal, "2", 1.15, -0.875, 1.30, 1.05)
    add_smd(xtal, "3", 1.15, 0.875, 1.30, 1.05)
    add_smd(xtal, "4", -1.15, 0.875, 1.30, 1.05)
    add_courtyard_and_labels(xtal, 3.20, 2.50, courtyard_margin=0.45, pin1_marker=(-2.20, -1.65))

    # 21. TDK SPM4020T-3R3M-LR / Bourns SRP4020TA-3R3M Shielded Inductor (unified dual-source pad: 1.65 mm TDK inner gap, 5.20 mm Bourns outer span)
    ind = ET.SubElement(packages_el, "package", {"name": "INDUCTOR_SMD_4441_SPM4020T"})
    ET.SubElement(ind, "description").text = (
        "TDK SPM4020T-3R3M-LR (4.4x4.1x2.0 mm, p.3) & 2nd-source Bourns SRP4020TA-3R3M (2.2 mm max H, p.1) "
        "unified dual-source land pattern: 1.775x2.40 mm pads @ X=±1.7125 mm (exact 1.65 mm TDK inner gap, exact 5.20 mm Bourns outer span)."
    )
    add_smd(ind, "1", -1.7125, 0.0, 1.775, 2.40)
    add_smd(ind, "2", 1.7125, 0.0, 1.775, 2.40)
    add_box_outline(ind, 2.20, 2.05, 0.12, "51")
    add_box_outline(ind, 2.95, 2.55, 0.08, "39")
    add_text(ind, 0.0, 3.10, 0.8, "25", ">NAME", align="bottom-center")
    add_text(ind, 0.0, -3.10, 0.8, "27", ">VALUE", align="top-center")

    # 22. Consolidated 0603 Passive Package (IPC-7351B Level B nominal 1608 metric: pads ±1.25x±0.475, courtyard ±1.50x±0.75)
    p0603 = ET.SubElement(packages_el, "package", {"name": "SMD_0603_METRIC_1608"})
    ET.SubElement(p0603, "description").text = "Custom verified IPC-7351B 0603 (1608 metric) SMD resistor/capacitor land pattern (courtyard ±1.50x±0.75 mm)."
    add_smd(p0603, "1", -0.80, 0.0, 0.90, 0.95, roundness=10)
    add_smd(p0603, "2", 0.80, 0.0, 0.90, 0.95, roundness=10)
    add_box_outline(p0603, 0.80, 0.425, 0.12, "51")
    add_box_outline(p0603, 1.50, 0.75, 0.08, "39")
    add_text(p0603, 0.0, 1.30, 0.8, "25", ">NAME", align="bottom-center")
    add_text(p0603, 0.0, -1.30, 0.8, "27", ">VALUE", align="top-center")

    # 23. Consolidated 0805 Passive Package (IPC-7351B Level B nominal 2012 metric: pads ±1.475x±0.675, courtyard ±1.75x±0.95)
    p0805 = ET.SubElement(packages_el, "package", {"name": "SMD_0805_METRIC_2012"})
    ET.SubElement(p0805, "description").text = "Custom verified IPC-7351B 0805 (2012 metric) SMD bulk MLCC land pattern (courtyard ±1.75x±0.95 mm)."
    add_smd(p0805, "1", -0.95, 0.0, 1.05, 1.35, roundness=10)
    add_smd(p0805, "2", 0.95, 0.0, 1.05, 1.35, roundness=10)
    add_box_outline(p0805, 1.00, 0.625, 0.12, "51")
    add_box_outline(p0805, 1.75, 0.95, 0.08, "39")
    add_text(p0805, 0.0, 1.50, 0.8, "25", ">NAME", align="bottom-center")
    add_text(p0805, 0.0, -1.50, 0.8, "27", ">VALUE", align="top-center")

    # 24. Bench Recovery Test Pad (DNP, Ø1.60 mm ENIG bare copper pad)
    tp = ET.SubElement(packages_el, "package", {"name": "TEST_PAD_ENIG_1P6MM_DNP"})
    ET.SubElement(tp, "description").text = "Unpopulated Ø1.60 mm ENIG bench recovery/SWD test pad (DNP)."
    add_smd(tp, "1", 0.0, 0.0, 1.60, 1.60, roundness=100, cream=False)
    add_circle(tp, 0.0, 0.0, 1.00, 0.12, "21")
    add_circle(tp, 0.0, 0.0, 1.15, 0.08, "39")
    add_text(tp, 0.0, 1.35, 0.8, "25", ">NAME", align="bottom-center")

    # 25. M2.5 NPTH Mounting Hole (Terminal MH1-MH4: Ø2.70 mm drill, Ø5.60 mm keepout)
    mh25 = ET.SubElement(packages_el, "package", {"name": "MOUNTING_HOLE_M2_5_NPTH_2P7MM"})
    ET.SubElement(mh25, "description").text = "Terminal M2.5 clearance NPTH mounting hole (Ø2.70 mm drill, Ø5.60 mm keepout)."
    add_hole(mh25, 0.0, 0.0, 2.70)
    add_circle(mh25, 0.0, 0.0, 2.25, 0.12, "21")
    add_circle(mh25, 0.0, 0.0, 2.80, 0.10, "39")
    add_text(mh25, 0.0, 3.10, 0.8, "25", ">NAME", align="bottom-center")

    # 26. M2.0 NPTH Mounting Hole (Pad MH1-MH4: Ø2.20 mm drill, Ø4.80 mm keepout)
    mh20 = ET.SubElement(packages_el, "package", {"name": "MOUNTING_HOLE_M2_0_NPTH_2P2MM"})
    ET.SubElement(mh20, "description").text = "OwO Pad M2.0 clearance NPTH mounting hole (Ø2.20 mm drill, Ø4.80 mm keepout)."
    add_hole(mh20, 0.0, 0.0, 2.20)
    add_circle(mh20, 0.0, 0.0, 2.10, 0.12, "21")
    add_circle(mh20, 0.0, 0.0, 2.40, 0.10, "39")
    add_text(mh20, 0.0, 2.70, 0.8, "25", ">NAME", align="bottom-center")

    # 27. Optical Fiducial Mark (Ø1.00 mm bare ENIG copper, Ø2.00 mm tStop, Ø3.00 mm keepout)
    fid = ET.SubElement(packages_el, "package", {"name": "OPTICAL_FIDUCIAL_ENIG_1P0MM"})
    ET.SubElement(fid, "description").text = "PCBWay optical alignment fiducial (Ø1.00 mm ENIG copper, Ø2.00 mm tStop, Ø3.00 mm keepout)."
    add_smd(fid, "FID", 0.0, 0.0, 1.00, 1.00, roundness=100, stop=False, cream=False)
    add_circle(fid, 0.0, 0.0, 1.00, 0.0, "29")
    add_circle(fid, 0.0, 0.0, 1.50, 0.10, "39")
    add_text(fid, 0.0, 1.75, 0.8, "25", ">NAME", align="bottom-center")


def add_box_symbol(
    symbols_el: ET.Element,
    name: str,
    pins: list[PinDefinition],
    half_width_mm: float = 15.24,
) -> None:
    sym = ET.SubElement(symbols_el, "symbol", {"name": name})
    left_pins = [p for p in pins if p.side == "left"]
    right_pins = [p for p in pins if p.side == "right"]
    max_rows = max(len(left_pins), len(right_pins), 1)
    step = 2.54
    half_h = max((max_rows + 1) * step / 2.0, 5.08)
    # Snap half_h to 2.54 mm grid
    half_h = math.ceil(half_h / step) * step
    add_box_outline(sym, half_width_mm, half_h, 0.254, "94")

    pin_len = 5.08
    for idx, pin in enumerate(left_pins):
        y = half_h - (idx + 1) * step
        ET.SubElement(
            sym,
            "pin",
            {
                "name": pin.name,
                "x": fmt(-(half_width_mm + pin_len)),
                "y": fmt(y),
                "length": "middle",
                "direction": pin.direction,
                "rot": "R0",
            },
        )
    for idx, pin in enumerate(right_pins):
        y = half_h - (idx + 1) * step
        ET.SubElement(
            sym,
            "pin",
            {
                "name": pin.name,
                "x": fmt(half_width_mm + pin_len),
                "y": fmt(y),
                "length": "middle",
                "direction": pin.direction,
                "rot": "R180",
            },
        )
    add_text(sym, -half_width_mm, half_h + 1.27, 1.778, "95", ">NAME")
    add_text(sym, -half_width_mm, -(half_h + 2.54), 1.778, "96", ">VALUE")


def add_passive_symbols(symbols_el: ET.Element) -> None:
    # Resistor symbol (2-pin horizontal on 2.54 mm grid)
    res = ET.SubElement(symbols_el, "symbol", {"name": "PASSIVE_RESISTOR_SYMBOL"})
    add_wire(res, -2.54, -0.889, 2.54, -0.889, 0.254, "94")
    add_wire(res, 2.54, -0.889, 2.54, 0.889, 0.254, "94")
    add_wire(res, 2.54, 0.889, -2.54, 0.889, 0.254, "94")
    add_wire(res, -2.54, 0.889, -2.54, -0.889, 0.254, "94")
    ET.SubElement(res, "pin", {"name": "TERMINAL_1", "x": "-5.08", "y": "0", "visible": "off", "length": "short", "direction": "pas"})
    ET.SubElement(res, "pin", {"name": "TERMINAL_2", "x": "5.08", "y": "0", "visible": "off", "length": "short", "direction": "pas", "rot": "R180"})
    add_text(res, -2.54, 1.524, 1.524, "95", ">NAME")
    add_text(res, -2.54, -2.794, 1.524, "96", ">VALUE")

    # Capacitor symbol (non-polarized MLCC)
    cap = ET.SubElement(symbols_el, "symbol", {"name": "PASSIVE_CAPACITOR_SYMBOL"})
    add_wire(cap, -0.635, -1.778, -0.635, 1.778, 0.254, "94")
    add_wire(cap, 0.635, -1.778, 0.635, 1.778, 0.254, "94")
    add_wire(cap, -2.54, 0.0, -0.635, 0.0, 0.254, "94")
    add_wire(cap, 0.635, 0.0, 2.54, 0.0, 0.254, "94")
    ET.SubElement(cap, "pin", {"name": "TERMINAL_1", "x": "-5.08", "y": "0", "visible": "off", "length": "short", "direction": "pas"})
    ET.SubElement(cap, "pin", {"name": "TERMINAL_2", "x": "5.08", "y": "0", "visible": "off", "length": "short", "direction": "pas", "rot": "R180"})
    add_text(cap, -2.54, 2.286, 1.524, "95", ">NAME")
    add_text(cap, -2.54, -3.556, 1.524, "96", ">VALUE")

    # Shielded Power Inductor symbol
    ind = ET.SubElement(symbols_el, "symbol", {"name": "SHIELDED_POWER_INDUCTOR_SYMBOL"})
    for idx in range(4):
        x1 = -2.54 + idx * 1.27
        add_wire(ind, x1, 0.0, x1 + 1.27, 0.0, 0.254, "94", curve=-180.0)
    add_wire(ind, -2.54, 1.27, 2.54, 1.27, 0.254, "94")
    ET.SubElement(ind, "pin", {"name": "WINDING_1", "x": "-5.08", "y": "0", "visible": "off", "length": "short", "direction": "pas"})
    ET.SubElement(ind, "pin", {"name": "WINDING_2", "x": "5.08", "y": "0", "visible": "off", "length": "short", "direction": "pas", "rot": "R180"})
    add_text(ind, -2.54, 1.778, 1.524, "95", ">NAME")
    add_text(ind, -2.54, -2.54, 1.524, "96", ">VALUE")

    # Single-pin test pad / mechanical / fiducial symbols
    tp = ET.SubElement(symbols_el, "symbol", {"name": "BENCH_TEST_PAD_SYMBOL"})
    add_circle(tp, 0.0, 0.0, 1.27, 0.254, "94")
    ET.SubElement(tp, "pin", {"name": "TEST_POINT", "x": "-5.08", "y": "0", "visible": "pin", "length": "middle", "direction": "pas"})
    add_text(tp, 0.0, 1.778, 1.524, "95", ">NAME", align="bottom-center")

    mh = ET.SubElement(symbols_el, "symbol", {"name": "MECHANICAL_MOUNTING_HOLE_SYMBOL"})
    add_circle(mh, 0.0, 0.0, 1.905, 0.254, "94")
    add_circle(mh, 0.0, 0.0, 0.889, 0.254, "94")
    add_text(mh, 0.0, 2.54, 1.524, "95", ">NAME", align="bottom-center")

    fid = ET.SubElement(symbols_el, "symbol", {"name": "OPTICAL_FIDUCIAL_SYMBOL"})
    add_circle(fid, 0.0, 0.0, 1.27, 0.254, "94")
    add_wire(fid, -1.905, 0.0, 1.905, 0.0, 0.1524, "94")
    add_wire(fid, 0.0, -1.905, 0.0, 1.905, 0.1524, "94")
    add_text(fid, 0.0, 2.286, 1.524, "95", ">NAME", align="bottom-center")


def add_supply_symbol_and_deviceset(
    symbols_el: ET.Element,
    devicesets_el: ET.Element,
    deviceset_name: str,
    net_pin_name: str,
    is_ground: bool,
) -> None:
    sym_name = f"{deviceset_name}_SYMBOL"
    sym = ET.SubElement(symbols_el, "symbol", {"name": sym_name})
    if is_ground:
        add_wire(sym, -1.905, -2.54, 1.905, -2.54, 0.254, "94")
        add_wire(sym, -1.27, -3.175, 1.27, -3.175, 0.254, "94")
        add_wire(sym, -0.635, -3.81, 0.635, -3.81, 0.254, "94")
        ET.SubElement(sym, "pin", {"name": net_pin_name, "x": "0", "y": "0", "visible": "off", "length": "short", "direction": "sup", "rot": "R270"})
        add_text(sym, 0.0, -5.08, 1.524, "96", ">VALUE", align="top-center")
    else:
        add_wire(sym, -1.27, 2.54, 1.27, 2.54, 0.254, "94")
        add_wire(sym, -1.27, 2.54, 0.0, 3.81, 0.254, "94")
        add_wire(sym, 1.27, 2.54, 0.0, 3.81, 0.254, "94")
        ET.SubElement(sym, "pin", {"name": net_pin_name, "x": "0", "y": "0", "visible": "off", "length": "short", "direction": "sup", "rot": "R90"})
        add_text(sym, 0.0, 4.445, 1.524, "96", ">VALUE", align="bottom-center")

    ds = ET.SubElement(devicesets_el, "deviceset", {"name": deviceset_name, "prefix": "SUPPLY"})
    ET.SubElement(ds, "description").text = f"OwO custom supply symbol for global rail {net_pin_name}."
    gates = ET.SubElement(ds, "gates")
    ET.SubElement(gates, "gate", {"name": "G$1", "symbol": sym_name, "x": "0", "y": "0"})
    devices = ET.SubElement(ds, "devices")
    dev = ET.SubElement(devices, "device", {"name": ""})
    techs = ET.SubElement(dev, "technologies")
    ET.SubElement(techs, "technology", {"name": ""})


def add_deviceset(
    devicesets_el: ET.Element,
    name: str,
    prefix: str,
    symbol_name: str,
    package_name: str,
    description: str,
    connects: list[tuple[str, str]],
    bom: BomAttributes | None,
    uservalue: bool = False,
) -> None:
    ds = ET.SubElement(
        devicesets_el,
        "deviceset",
        {"name": name, "prefix": prefix, "uservalue": "yes" if uservalue else "no"},
    )
    ET.SubElement(ds, "description").text = description
    gates = ET.SubElement(ds, "gates")
    ET.SubElement(gates, "gate", {"name": "G$1", "symbol": symbol_name, "x": "0", "y": "0"})
    devices = ET.SubElement(ds, "devices")
    dev = ET.SubElement(devices, "device", {"name": "", "package": package_name})
    if connects:
        conns_el = ET.SubElement(dev, "connects")
        for pin_name, pad_name in connects:
            attrs = {"gate": "G$1", "pin": pin_name, "pad": pad_name}
            if " " in pad_name:
                attrs["route"] = "all"
            ET.SubElement(conns_el, "connect", attrs)
    techs = ET.SubElement(dev, "technologies")
    tech = ET.SubElement(techs, "technology", {"name": ""})
    if bom is not None:
        for attr_name, attr_val in (
            ("MANUFACTURER", bom.manufacturer),
            ("MPN", bom.mpn),
            ("SUPPLIER", bom.supplier),
            ("SUPPLIER_PN", bom.supplier_pn),
            ("ALTERNATE_MPN", bom.alternate_mpn),
            ("DATASHEET", bom.datasheet),
            ("VERIFICATION_GATE", bom.verification_gate),
        ):
            ET.SubElement(tech, "attribute", {"name": attr_name, "value": attr_val, "constant": "no"})


def get_consolidated_passives() -> tuple[ConsolidatedPassiveSpec, ...]:
    return (
        # --- 14 Consolidated 0603 Resistors ---
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_0R",
            "resistor",
            "SMD_0603_METRIC_1608",
            "0R",
            "0 Ω Jumper 1/10W 0603",
            1,
            0,
            "Terminal: MAX98357A R_GAIN to VDD (6 dB = 1.61 W 0% clip per ADR-0011).",
            BomAttributes("Yageo", "RC0603JR-070RL", "LCSC / DigiKey", "C21189 / 311-0.0GRCT-ND", "KOA RK73Z1JTTD", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_27R4",
            "resistor",
            "SMD_0603_METRIC_1608",
            "27.4R",
            "27.4 Ω ±1% 1/10W 0603",
            0,
            2,
            "Pad: RP2040 USB_DP/USB_DM series termination (Raspberry Pi HDG mandatory).",
            BomAttributes("Yageo", "RC0603FR-0727R4L", "LCSC / DigiKey", "C22966 / 311-27.4HRCT-ND", "Panasonic ERJ-3EKF27R4V", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_33R",
            "resistor",
            "SMD_0603_METRIC_1608",
            "33R",
            "33.0 Ω ±1% 1/10W 0603",
            7,
            0,
            "Terminal: AMOLED RM690B0 QSPI CLK/CS/D0-D3/RST series damping within 5 mm of ESP32-S3.",
            BomAttributes("Yageo", "RC0603FR-0733RL", "LCSC / DigiKey", "C23140 / 311-33.0HRCT-ND", "Panasonic ERJ-3EKF33R0V", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_220R",
            "resistor",
            "SMD_0603_METRIC_1608",
            "220R",
            "220 Ω ±1% 1/10W 0603",
            1,
            1,
            "SHARED: SN74LV1T34 -> first SK6812MINI-E DIN series damping on both boards.",
            BomAttributes("Yageo", "RC0603FR-07220RL", "LCSC / DigiKey", "C22962 / 311-220HRCT-ND", "Panasonic ERJ-3EKF2200V", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_1K0",
            "resistor",
            "SMD_0603_METRIC_1608",
            "1.0K",
            "1.00 kΩ ±1% 1/10W 0603",
            2,
            3,
            "SHARED: Terminal CP2102N UART0 TX/RX isolation (eliminates 330 Ω SKU); Pad RP2040 XOUT damping, BOOTSEL tap, USB_SRC_DET series.",
            BomAttributes("Yageo", "RC0603FR-071KL", "LCSC / DigiKey", "C21190 / 311-1.00KHRCT-ND", "Panasonic ERJ-3EKF1001V", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_5K1",
            "resistor",
            "SMD_0603_METRIC_1608",
            "5.1K",
            "5.10 kΩ ±1% 1/10W 0603",
            2,
            2,
            "SHARED: Mandatory independent USB-C CC1/CC2 Rd sink pulldowns (Terminal Host J1 + Pad J1).",
            BomAttributes("Yageo", "RC0603FR-075K1L", "LCSC / DigiKey", "C23186 / 311-5.10KHRCT-ND", "Panasonic ERJ-3EKF5101V", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_10K",
            "resistor",
            "SMD_0603_METRIC_1608",
            "10K",
            "10.0 kΩ ±1% 1/10W 0603",
            17,
            6,
            "SHARED (ADR-0012): Terminal POGO_DOCK_ID 10k pull-up + Pad POGO_DOCK_ID 10k pull-down (0 new SKUs!), USB2514B OCS_N1-4 & RESET_N, TPS562201 R2, 2x MMBT3904 auto-reset, ESP32 EN/IO0, CP2102N RSTb, MAX98357A/Audio EN PD, Display enables/RESX/IM1, RGB PD, Pad RUN/CS#/ST PU.",
            BomAttributes("Yageo", "RC0603FR-0710KL", "LCSC / DigiKey", "C25804 / 311-10.0KHRCT-ND", "Panasonic ERJ-3EKF1002V", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_12K",
            "resistor",
            "SMD_0603_METRIC_1608",
            "12.0K",
            "12.0 kΩ ±1% 1/10W 0603",
            1,
            0,
            "Terminal: Mandatory USB2514B Pin 35 RBIAS ±1% precision transceiver bias resistor.",
            BomAttributes("Yageo", "RC0603FR-0712KL", "LCSC / DigiKey", "C22790 / 311-12.0KHRCT-ND", "Panasonic ERJ-3EKF1202V", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_33K",
            "resistor",
            "SMD_0603_METRIC_1608",
            "33.0K",
            "33.0 kΩ ±1% 1/10W 0603",
            2,
            0,
            "Terminal: TPS562201 R1 (3.302 V exact) + consolidated top leg of CP2102N VBUS divider (33.0k/49.9k -> 3.01 V, eliminates 22.1k SKU).",
            BomAttributes("Yageo", "RC0603FR-0733KL", "LCSC / DigiKey", "C22980 / 311-33.0KHRCT-ND", "Panasonic ERJ-3EKF3302V", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_49K9",
            "resistor",
            "SMD_0603_METRIC_1608",
            "49.9K",
            "49.9 kΩ ±1% 1/10W 0603",
            4,
            0,
            "Terminal: 3x TPS2553DBVR R_ILIM (490 mA min / 520 mA typ per SLVS841G p.7) + consolidated CP2102N VBUS bottom divider (eliminates 44.2k & 47.5k SKUs).",
            BomAttributes("Yageo", "RC0603FR-0749K9L", "LCSC / DigiKey", "C23183 / 311-49.9KHRCT-ND", "Panasonic ERJ-3EKF4992V", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_56K",
            "resistor",
            "SMD_0603_METRIC_1608",
            "56.0K",
            "56.0 kΩ ±1% 1/10W 0603",
            2,
            0,
            "Terminal: Port 1 Rear Downstream USB-C CC1/CC2 Rp pull-ups to switched VBUS_P1 (Default 500 mA USB-C DFP spec).",
            BomAttributes("Yageo", "RC0603FR-0756KL", "LCSC / DigiKey", "C23201 / 311-56.0KHRCT-ND", "Panasonic ERJ-3EKF5602V", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_100K",
            "resistor",
            "SMD_0603_METRIC_1608",
            "100K",
            "100 kΩ ±1% 1/10W 0603",
            10,
            1,
            "SHARED: Terminal USB2514B CFG_SEL/NON_REM/VBUS_DET, TPS562201 EN, TPS2553 P1 EN PD, LM27762 FB+/FB- bottom; Pad TPS2116 PR1 bottom.",
            BomAttributes("Yageo", "RC0603FR-07100KL", "LCSC / DigiKey", "C25803 / 311-100KHRCT-ND", "Panasonic ERJ-3EKF1003V", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_200K",
            "resistor",
            "SMD_0603_METRIC_1608",
            "200K",
            "200 kΩ ±1% 1/10W 0603",
            2,
            0,
            "Terminal: LM27762 FB+ (+3.60 V) + consolidated FB- (-3.66 V, eliminates one-off 196 kΩ SKU inside AMOLED spec).",
            BomAttributes("Yageo", "RC0603FR-07200KL", "LCSC / DigiKey", "C25811 / 311-200KHRCT-ND", "Panasonic ERJ-3EKF2003V", "Yageo RC0603"),
        ),
        ConsolidatedPassiveSpec(
            "RESISTOR_0603_330K",
            "resistor",
            "SMD_0603_METRIC_1608",
            "330K",
            "330 kΩ ±1% 1/10W 0603",
            0,
            1,
            "Pad: TPS2116 PR1 top divider with 100 kΩ (4.30 V exact USB-C priority switchover).",
            BomAttributes("Yageo", "RC0603FR-07330KL", "LCSC / DigiKey", "C23003 / 311-330KHRCT-ND", "Panasonic ERJ-3EKF3303V", "Yageo RC0603"),
        ),
        # --- 8 Consolidated MLCC Capacitors (7x 0603 + 1x 0805 22 uF) ---
        ConsolidatedPassiveSpec(
            "CAPACITOR_0603_15PF_0603",
            "capacitor",
            "SMD_0603_METRIC_1608",
            "15pF",
            "15 pF 50V C0G/NP0 ±5% 0603",
            0,
            2,
            "Pad: Crystal load caps for RP2040 official Abracon ABM8-272-T3 (12 MHz, CL=10 pF, ESR<=50 Ω; C1=C2=2*10-5=15 pF per RP2040 p.211).",
            BomAttributes("Murata", "GRM1885C1H150JA01D", "DigiKey / LCSC", "490-1406-1-ND / C1644", "Samsung CL10C150JB8NNNC", "Murata GRM188"),
        ),
        ConsolidatedPassiveSpec(
            "CAPACITOR_0603_27PF_0603",
            "capacitor",
            "SMD_0603_METRIC_1608",
            "27pF",
            "27 pF 50V C0G/NP0 ±5% 0603",
            2,
            0,
            "Terminal: Crystal load caps for USB2514B Abracon ABM8-24.000MHZ-B2-T (24 MHz, CL=18 pF; C1=C2=2*18-8.5≈27 pF per DS00001692E p.44 Fig 7-2).",
            BomAttributes("Murata", "GRM1885C1H270JA01D", "DigiKey / LCSC", "490-1410-1-ND / C1653", "Samsung CL10C270JB8NNNC", "Murata GRM188"),
        ),
        ConsolidatedPassiveSpec(
            "CAPACITOR_0603_100NF_0603",
            "capacitor",
            "SMD_0603_METRIC_1608",
            "100nF",
            "100 nF 25V X7R ±10% 0603",
            28,
            24,
            "SHARED: Universal IC HF decoupling, 13x SK6812MINI-E, TPS562201 VBST, 5x USBLC6-2SC6, MAX98357A VDD, FPC rails.",
            BomAttributes("Murata", "GRM188R71E104KA01D", "DigiKey / LCSC", "490-1524-1-ND / C1591", "Samsung CL10B104KA8NNNC", "Murata GRM188"),
        ),
        ConsolidatedPassiveSpec(
            "CAPACITOR_0603_1UF_0603",
            "capacitor",
            "SMD_0603_METRIC_1608",
            "1uF",
            "1.0 µF 25V X7R ±10% 0603",
            7,
            4,
            "SHARED: Terminal USB2514B CRFILT/PLLFILT/RESET_N, ESP32 EN, CP2102N, LM27762 C_FLY, TPS7A2033 IN; Pad RP2040 VREG_VIN/VOUT, TPS7A2033 IN, Flash VCC.",
            BomAttributes("Murata", "GRM188R71E105KA12D", "DigiKey / LCSC", "490-10474-1-ND / C15849", "Samsung CL10B105KA8NNNC", "Murata GRM188"),
        ),
        ConsolidatedPassiveSpec(
            "CAPACITOR_0603_2UF2_0603",
            "capacitor",
            "SMD_0603_METRIC_1608",
            "2.2uF",
            "2.2 µF 16V X7R ±10% 0603",
            2,
            1,
            "SHARED: Terminal LM27762 VIN & CP negative reservoir; Pad TPS7A2033 3.3V output.",
            BomAttributes("Murata", "GRM188R71C225KE15D", "DigiKey / LCSC", "490-10475-1-ND / C23630", "Samsung CL10B225KO8NNNC", "Murata GRM188"),
        ),
        ConsolidatedPassiveSpec(
            "CAPACITOR_0603_4UF7_0603",
            "capacitor",
            "SMD_0603_METRIC_1608",
            "4.7uF",
            "4.7 µF 10V X5R ±10% 0603",
            2,
            0,
            "Terminal: TPS562201 VIN (keeps unswitched 5V_VBUS strictly 9.1 uF <= 10 uF USB 2.0 spec) + USB2514B VDD33 bulk.",
            BomAttributes("Murata", "GRM188R61A475KA73D", "DigiKey / LCSC", "490-5523-1-ND / C19666", "Samsung CL10A475KP8NNNC", "Murata GRM188"),
        ),
        ConsolidatedPassiveSpec(
            "CAPACITOR_0603_10UF_0603",
            "capacitor",
            "SMD_0603_METRIC_1608",
            "10uF",
            "10 µF 10V X5R ±10% 0603",
            5,
            3,
            "SHARED: Terminal ESP32 3V3, VBUS_P4, OLED ELVDD/ELVSS/VDD3V3; Pad TPS2116 VIN1/VIN2 (<=10 uF inrush) & 3V3_SYS bulk.",
            BomAttributes("Murata", "GRM188R61A106ME69D", "DigiKey / LCSC", "490-10476-1-ND / C19702", "Samsung CL10A106MP8NNNC", "Murata GRM188"),
        ),
        ConsolidatedPassiveSpec(
            "CAPACITOR_0805_22UF_0805",
            "capacitor",
            "SMD_0805_METRIC_2012",
            "22uF",
            "22 µF 10V X5R ±20% 0805",
            5,
            1,
            "SHARED (ADR-0011): Terminal 2x 22 uF MAX98357A audio rail behind 3rd TPS2553 + 2x TPS562201 3V3_SYS + 1x VBUS_P1; Pad 1x TPS2116 5V_SYS switchover holdup.",
            BomAttributes("Murata", "GRM21BR61A226ME51L", "DigiKey / LCSC", "490-10483-1-ND / C45783", "Samsung CL21A226MPQNNNE", "Murata GRM21B"),
        ),
    )


def build_active_and_connector_catalog() -> list[dict[str, object]]:
    """Return every verified active IC, connector, socket, crystal, and inductor."""
    # 1. ESP32-S3-WROOM-1-N16R8 (41 logical pins, 49 SMD pads via 9-pad EPAD)
    esp_pins = [
        PinDefinition("1", "GROUND_PIN1", "pwr", "left"),
        PinDefinition("2", "POWER_3V3_INPUT", "pwr", "left"),
        PinDefinition("3", "CHIP_ENABLE_EN", "in", "left"),
        PinDefinition("4", "GPIO4_AMBIENT_RGB_DATA", "io", "left"),
        PinDefinition("5", "GPIO5_POGO_DOCK_ID_ADC_SENSE", "io", "left"),
        PinDefinition("6", "GPIO6_SPARE", "io", "left"),
        PinDefinition("7", "GPIO7_SPARE", "io", "left"),
        PinDefinition("8", "GPIO15_SPARE", "io", "left"),
        PinDefinition("9", "GPIO16_SPARE", "io", "left"),
        PinDefinition("10", "GPIO17_DISPLAY_VDD_ENABLE", "io", "left"),
        PinDefinition("11", "GPIO18_DISPLAY_EL_ENABLE", "io", "left"),
        PinDefinition("12", "GPIO8_DISPLAY_RESET_N", "io", "left"),
        PinDefinition("13", "GPIO19_NATIVE_USB_D_NEGATIVE", "io", "left"),
        PinDefinition("14", "GPIO20_NATIVE_USB_D_POSITIVE", "io", "left"),
        PinDefinition("15", "GPIO3_STRAPPING_JTAG", "io", "left"),
        PinDefinition("16", "GPIO46_STRAPPING_BOOT_LOG", "io", "left"),
        PinDefinition("17", "GPIO9_DISPLAY_QSPI_DATA3", "io", "left"),
        PinDefinition("18", "GPIO10_DISPLAY_QSPI_CHIP_SELECT_N", "io", "left"),
        PinDefinition("19", "GPIO11_DISPLAY_QSPI_DATA0", "io", "left"),
        PinDefinition("20", "GPIO12_DISPLAY_QSPI_CLOCK", "io", "left"),
        PinDefinition("21", "GPIO13_DISPLAY_QSPI_DATA1", "io", "left"),
        PinDefinition("22", "GPIO14_DISPLAY_QSPI_DATA2", "io", "right"),
        PinDefinition("23", "GPIO21_DISPLAY_TEARING_EFFECT", "io", "right"),
        PinDefinition("24", "GPIO47_SPARE", "io", "right"),
        PinDefinition("25", "GPIO48_SPARE", "io", "right"),
        PinDefinition("26", "GPIO45_STRAPPING_VDD_SPI", "io", "right"),
        PinDefinition("27", "GPIO0_BOOT_MODE_STRAPPING", "io", "right"),
        PinDefinition("28", "DO_NOT_CONNECT_OCTAL_PSRAM_IO35", "nc", "right"),
        PinDefinition("29", "DO_NOT_CONNECT_OCTAL_PSRAM_IO36", "nc", "right"),
        PinDefinition("30", "DO_NOT_CONNECT_OCTAL_PSRAM_IO37", "nc", "right"),
        PinDefinition("31", "GPIO38_SPARE", "io", "right"),
        PinDefinition("32", "GPIO39_JTAG_MTCK", "io", "right"),
        PinDefinition("33", "GPIO40_JTAG_MTDO", "io", "right"),
        PinDefinition("34", "GPIO41_JTAG_MTDI", "io", "right"),
        PinDefinition("35", "GPIO42_JTAG_MTMS", "io", "right"),
        PinDefinition("36", "GPIO44_UART0_RECEIVE_RXD0", "io", "right"),
        PinDefinition("37", "GPIO43_UART0_TRANSMIT_TXD0", "io", "right"),
        PinDefinition("38", "GPIO2_SPARE", "io", "right"),
        PinDefinition("39", "GPIO1_SPARE", "io", "right"),
        PinDefinition("40", "GROUND_PIN40", "pwr", "right"),
        PinDefinition("EPAD_1 EPAD_2 EPAD_3 EPAD_4 EPAD_5 EPAD_6 EPAD_7 EPAD_8 EPAD_9", "GROUND_THERMAL_PAD_41", "pwr", "right"),
    ]

    # 2. Microchip USB2514B-AEZC (36 pins + EP 37; Pin 30 = USBDM_UP, Pin 31 = USBDP_UP verified from DS00001692E p.9 & 11!)
    hub_pins = [
        PinDefinition("30", "USB_UPSTREAM_D_NEGATIVE_USBDM_UP", "io", "left"),
        PinDefinition("31", "USB_UPSTREAM_D_POSITIVE_USBDP_UP", "io", "left"),
        PinDefinition("27", "USB_UPSTREAM_VBUS_DETECT", "in", "left"),
        PinDefinition("33", "CRYSTAL_24MHZ_INPUT_XTALIN", "in", "left"),
        PinDefinition("32", "CRYSTAL_24MHZ_OUTPUT_XTALOUT", "out", "left"),
        PinDefinition("26", "HUB_RESET_ACTIVE_LOW_RESET_N", "in", "left"),
        PinDefinition("35", "TRANSCEIVER_BIAS_RESISTOR_RBIAS", "pas", "left"),
        PinDefinition("14", "CORE_REGULATOR_FILTER_CRFILT", "pas", "left"),
        PinDefinition("34", "PLL_REGULATOR_FILTER_PLLFILT", "pas", "left"),
        PinDefinition("22", "STRAP_SDA_NON_REMOVABLE_1", "io", "left"),
        PinDefinition("24", "STRAP_SCL_CONFIG_SELECT_0", "io", "left"),
        PinDefinition("25", "STRAP_HS_IND_CONFIG_SELECT_1", "io", "left"),
        PinDefinition("28", "STRAP_SUSP_IND_NON_REMOVABLE_0", "io", "left"),
        PinDefinition("11", "FACTORY_TEST_TIE_TO_GROUND", "in", "left"),
        PinDefinition("5", "ANALOG_POWER_3V3_VDDA33_P5", "pwr", "left"),
        PinDefinition("10", "ANALOG_POWER_3V3_VDDA33_P10", "pwr", "left"),
        PinDefinition("29", "ANALOG_POWER_3V3_VDDA33_P29", "pwr", "left"),
        PinDefinition("36", "ANALOG_POWER_3V3_VDDA33_P36", "pwr", "left"),
        PinDefinition("15", "DIGITAL_POWER_3V3_VDD33_P15", "pwr", "left"),
        PinDefinition("23", "DIGITAL_POWER_3V3_VDD33_P23", "pwr", "left"),
        PinDefinition("1", "PORT1_DOWNSTREAM_D_NEGATIVE", "io", "right"),
        PinDefinition("2", "PORT1_DOWNSTREAM_D_POSITIVE", "io", "right"),
        PinDefinition("12", "PORT1_POWER_ENABLE_PRTPWR1", "out", "right"),
        PinDefinition("13", "PORT1_OVERCURRENT_SENSE_OCS_N1", "in", "right"),
        PinDefinition("3", "PORT2_DOWNSTREAM_D_NEGATIVE", "io", "right"),
        PinDefinition("4", "PORT2_DOWNSTREAM_D_POSITIVE", "io", "right"),
        PinDefinition("16", "PORT2_POWER_ENABLE_PRTPWR2", "out", "right"),
        PinDefinition("17", "PORT2_OVERCURRENT_SENSE_OCS_N2", "in", "right"),
        PinDefinition("6", "PORT3_DOWNSTREAM_D_NEGATIVE", "io", "right"),
        PinDefinition("7", "PORT3_DOWNSTREAM_D_POSITIVE", "io", "right"),
        PinDefinition("18", "PORT3_POWER_ENABLE_PRTPWR3", "out", "right"),
        PinDefinition("19", "PORT3_OVERCURRENT_SENSE_OCS_N3", "in", "right"),
        PinDefinition("8", "PORT4_DOWNSTREAM_D_NEGATIVE", "io", "right"),
        PinDefinition("9", "PORT4_DOWNSTREAM_D_POSITIVE", "io", "right"),
        PinDefinition("20", "PORT4_POWER_ENABLE_PRTPWR4", "out", "right"),
        PinDefinition("21", "PORT4_OVERCURRENT_SENSE_OCS_N4", "in", "right"),
        PinDefinition("37", "GROUND_EXPOSED_THERMAL_PAD", "pwr", "right"),
    ]

    # 3. Silicon Labs CP2102N-A02-GQFN24R (QFN-24 4x4 mm + EP 25)
    cp2102n_pins = [
        PinDefinition("3", "USB_DATA_POSITIVE_DP", "io", "left"),
        PinDefinition("4", "USB_DATA_NEGATIVE_DN", "io", "left"),
        PinDefinition("8", "USB_VBUS_SENSE_DIVIDER_INPUT", "in", "left"),
        PinDefinition("7", "REGULATOR_INPUT_VREGIN", "pwr", "left"),
        PinDefinition("6", "DIGITAL_SUPPLY_VDD", "pwr", "left"),
        PinDefinition("5", "IO_SUPPLY_VIO", "pwr", "left"),
        PinDefinition("9", "RESET_ACTIVE_LOW_RSTB", "in", "left"),
        PinDefinition("2", "GROUND_PIN2", "pwr", "left"),
        PinDefinition("25", "GROUND_EXPOSED_THERMAL_PAD", "pwr", "left"),
        PinDefinition("10", "NO_CONNECT_PIN10", "nc", "left"),
        PinDefinition("16", "NO_CONNECT_PIN16", "nc", "left"),
        PinDefinition("15", "USB_SUSPEND_ACTIVE_LOW_OUTPUT", "out", "left"),
        PinDefinition("17", "USB_SUSPEND_OUTPUT", "out", "left"),
        PinDefinition("21", "UART_TRANSMIT_TXD", "out", "right"),
        PinDefinition("20", "UART_RECEIVE_RXD", "in", "right"),
        PinDefinition("19", "UART_REQUEST_TO_SEND_RTS", "out", "right"),
        PinDefinition("23", "UART_DATA_TERMINAL_READY_DTR", "out", "right"),
        PinDefinition("18", "UART_CLEAR_TO_SEND_CTS", "in", "right"),
        PinDefinition("22", "UART_DATA_SET_READY_DSR", "in", "right"),
        PinDefinition("24", "UART_DATA_CARRIER_DETECT_DCD", "in", "right"),
        PinDefinition("1", "UART_RING_INDICATOR_RI_CLK", "io", "right"),
        PinDefinition("14", "GPIO0_TRANSMIT_TOGGLE", "io", "right"),
        PinDefinition("13", "GPIO1_RECEIVE_TOGGLE", "io", "right"),
        PinDefinition("12", "GPIO2_RS485_CONTROL", "io", "right"),
        PinDefinition("11", "GPIO3_WAKEUP", "io", "right"),
    ]

    # 4. Analog Devices MAX98357AETE+T (TQFN-16 + EP 17, adi-max98357a.pdf p.15 exact!)
    amp_pins = [
        PinDefinition("1", "I2S_SERIAL_DATA_INPUT_DIN", "in", "left"),
        PinDefinition("16", "I2S_BIT_CLOCK_BCLK", "in", "left"),
        PinDefinition("14", "I2S_LEFT_RIGHT_CLOCK_LRCLK", "in", "left"),
        PinDefinition("4", "SHUTDOWN_AND_CHANNEL_SD_MODE", "in", "left"),
        PinDefinition("2", "GAIN_AND_TDM_SLOT_SELECT", "in", "left"),
        PinDefinition("7", "POWER_SUPPLY_5V_VDD_P7", "pwr", "left"),
        PinDefinition("8", "POWER_SUPPLY_5V_VDD_P8", "pwr", "left"),
        PinDefinition("3", "GROUND_PIN3", "pwr", "left"),
        PinDefinition("11", "GROUND_PIN11", "pwr", "left"),
        PinDefinition("9", "SPEAKER_CLASS_D_OUTPUT_POSITIVE", "out", "right"),
        PinDefinition("10", "SPEAKER_CLASS_D_OUTPUT_NEGATIVE", "out", "right"),
        PinDefinition("15", "GROUND_PIN15", "pwr", "right"),
        PinDefinition("17", "GROUND_EXPOSED_THERMAL_PAD", "pwr", "right"),
        PinDefinition("5", "NO_CONNECT_PIN5", "nc", "right"),
        PinDefinition("6", "NO_CONNECT_PIN6", "nc", "right"),
        PinDefinition("12", "NO_CONNECT_PIN12", "nc", "right"),
        PinDefinition("13", "NO_CONNECT_PIN13", "nc", "right"),
    ]

    # 5. TI LM27762DSSR (12-WSON + EP 13, ti-lm27762.pdf p.4 exact!)
    lm_pins = [
        PinDefinition("3", "POWER_INPUT_5V_VIN", "pwr", "left"),
        PinDefinition("12", "POSITIVE_LDO_ENABLE_EN_POS", "in", "left"),
        PinDefinition("8", "NEGATIVE_LDO_ENABLE_EN_NEG", "in", "left"),
        PinDefinition("10", "FLYING_CAPACITOR_POSITIVE_C1P", "pas", "left"),
        PinDefinition("9", "FLYING_CAPACITOR_NEGATIVE_C1N", "pas", "left"),
        PinDefinition("4", "GROUND_PIN4", "pwr", "left"),
        PinDefinition("13", "GROUND_EXPOSED_THERMAL_PAD", "pwr", "left"),
        PinDefinition("11", "POSITIVE_REGULATED_OUTPUT_ELVDD", "pwr", "right"),
        PinDefinition("2", "POSITIVE_FEEDBACK_INPUT_FB_POS", "in", "right"),
        PinDefinition("6", "NEGATIVE_REGULATED_OUTPUT_ELVSS", "pwr", "right"),
        PinDefinition("7", "NEGATIVE_FEEDBACK_INPUT_FB_NEG", "in", "right"),
        PinDefinition("5", "CHARGE_PUMP_RESERVOIR_CP", "pas", "right"),
        PinDefinition("1", "POWER_GOOD_OPEN_DRAIN_PGOOD", "oc", "right"),
    ]

    # 6. TI TPS562201DDCR (SOT-23-6 DDC, ti-tps562201.pdf p.3 exact!)
    buck_pins = [
        PinDefinition("3", "POWER_INPUT_5V_VIN", "pwr", "left"),
        PinDefinition("5", "ENABLE_ACTIVE_HIGH_EN", "in", "left"),
        PinDefinition("1", "GROUND", "pwr", "left"),
        PinDefinition("2", "SWITCH_NODE_OUTPUT_SW", "pwr", "right"),
        PinDefinition("6", "BOOTSTRAP_GATE_DRIVE_VBST", "pas", "right"),
        PinDefinition("4", "OUTPUT_VOLTAGE_FEEDBACK_VFB", "in", "right"),
    ]

    # 7. TI TPS2553DBVR (SOT-23-6 DBV, ti-tps2553.pdf SLVS841G p.4 exact!)
    tps2553_pins = [
        PinDefinition("1", "POWER_INPUT_IN", "pwr", "left"),
        PinDefinition("3", "ENABLE_ACTIVE_HIGH", "in", "left"),
        PinDefinition("2", "GROUND", "pwr", "left"),
        PinDefinition("6", "POWER_OUTPUT_OUT", "pwr", "right"),
        PinDefinition("4", "OVERCURRENT_FAULT_N", "oc", "right"),
        PinDefinition("5", "CURRENT_LIMIT_SET_ILIM", "pas", "right"),
    ]

    # 8. ST USBLC6-2SC6 (SOT-23-6L, st-usblc6-2.pdf p.1 exact!)
    esd_pins = [
        PinDefinition("1", "DATA_LINE_1_CONNECTOR_SIDE", "io", "left"),
        PinDefinition("2", "GROUND", "pwr", "left"),
        PinDefinition("3", "DATA_LINE_2_CONNECTOR_SIDE", "io", "left"),
        PinDefinition("6", "DATA_LINE_1_CONTROLLER_SIDE", "io", "right"),
        PinDefinition("5", "VBUS_CLAMP_RAIL", "pwr", "right"),
        PinDefinition("4", "DATA_LINE_2_CONTROLLER_SIDE", "io", "right"),
    ]

    # 9. TI TPS7A2033PDBVR (SOT-23-5 DBV, TI TPS7A20 datasheet exact!)
    ldo_pins = [
        PinDefinition("1", "POWER_INPUT_IN", "pwr", "left"),
        PinDefinition("3", "ENABLE_ACTIVE_HIGH_EN", "in", "left"),
        PinDefinition("2", "GROUND", "pwr", "left"),
        PinDefinition("5", "REGULATED_3V3_OUTPUT_OUT", "pwr", "right"),
        PinDefinition("4", "NO_CONNECT_PIN4", "nc", "right"),
    ]

    # 10. TI SN74LV1T34DBVR (SOT-23-5 DBV, ti-sn74lv1t34.pdf p.4 exact!)
    shifter_pins = [
        PinDefinition("2", "LOGIC_INPUT_3V3_A", "in", "left"),
        PinDefinition("1", "NO_CONNECT_PIN1", "nc", "left"),
        PinDefinition("3", "GROUND", "pwr", "left"),
        PinDefinition("5", "SUPPLY_VOLTAGE_5V_VCC", "pwr", "right"),
        PinDefinition("4", "LEVEL_SHIFTED_OUTPUT_5V_Y", "out", "right"),
    ]

    # 11. onsemi MMBT3904LT1G (SOT-23-3 Case 318 Style 6, onsemi-mmbt3904lt1g.pdf p.1 & 10 exact!)
    npn_pins = [
        PinDefinition("1", "BASE", "in", "left"),
        PinDefinition("3", "COLLECTOR", "pas", "right"),
        PinDefinition("2", "EMITTER", "pas", "right"),
    ]

    # 13. Opsco SK6812MINI-E (opsco-sk6812mini-e.pdf Rev02 p.4 exact: Pin 3 = GND chamfer!)
    rgb_pins = [
        PinDefinition("1", "POWER_5V_VDD", "pwr", "left"),
        PinDefinition("4", "DATA_INPUT_DIN", "in", "left"),
        PinDefinition("2", "DATA_OUTPUT_DOUT", "out", "right"),
        PinDefinition("3", "GROUND_CHAMFER_PIN3", "pwr", "right"),
    ]

    # 14. Raspberry Pi RP2040 (QFN-56 + EP 57, raspberry-pi-rp2040.pdf Fig 3 p.13 exact!)
    rp2040_pins = [
        PinDefinition("1", "IO_SUPPLY_3V3_IOVDD_P1", "pwr", "left"),
        PinDefinition("10", "IO_SUPPLY_3V3_IOVDD_P10", "pwr", "left"),
        PinDefinition("22", "IO_SUPPLY_3V3_IOVDD_P22", "pwr", "left"),
        PinDefinition("33", "IO_SUPPLY_3V3_IOVDD_P33", "pwr", "left"),
        PinDefinition("42", "IO_SUPPLY_3V3_IOVDD_P42", "pwr", "left"),
        PinDefinition("49", "IO_SUPPLY_3V3_IOVDD_P49", "pwr", "left"),
        PinDefinition("43", "ADC_ANALOG_SUPPLY_3V3_AVDD", "pwr", "left"),
        PinDefinition("48", "USB_PHY_SUPPLY_3V3_USB_VDD", "pwr", "left"),
        PinDefinition("44", "INTERNAL_LDO_INPUT_VREG_VIN", "pwr", "left"),
        PinDefinition("45", "INTERNAL_LDO_1V1_VREG_VOUT", "pwr", "left"),
        PinDefinition("23", "DIGITAL_CORE_1V1_DVDD_P23", "pwr", "left"),
        PinDefinition("50", "DIGITAL_CORE_1V1_DVDD_P50", "pwr", "left"),
        PinDefinition("57", "GROUND_EXPOSED_THERMAL_PAD", "pwr", "left"),
        PinDefinition("20", "CRYSTAL_12MHZ_INPUT_XIN", "in", "left"),
        PinDefinition("21", "CRYSTAL_12MHZ_OUTPUT_XOUT", "out", "left"),
        PinDefinition("26", "GLOBAL_RESET_ACTIVE_LOW_RUN", "in", "left"),
        PinDefinition("19", "FACTORY_TEST_TIE_TO_GROUND", "in", "left"),
        PinDefinition("24", "SWD_DEBUG_CLOCK_SWCLK", "in", "left"),
        PinDefinition("25", "SWD_DEBUG_DATA_SWDIO", "io", "left"),
        PinDefinition("46", "USB_FULL_SPEED_D_NEGATIVE", "io", "left"),
        PinDefinition("47", "USB_FULL_SPEED_D_POSITIVE", "io", "left"),
        PinDefinition("56", "QSPI_FLASH_CHIP_SELECT_SS_N", "io", "left"),
        PinDefinition("52", "QSPI_FLASH_CLOCK_SCLK", "io", "left"),
        PinDefinition("53", "QSPI_FLASH_DATA0_SD0", "io", "left"),
        PinDefinition("55", "QSPI_FLASH_DATA1_SD1", "io", "left"),
        PinDefinition("54", "QSPI_FLASH_DATA2_SD2", "io", "left"),
        PinDefinition("51", "QSPI_FLASH_DATA3_SD3", "io", "left"),
        PinDefinition("2", "GPIO0", "io", "right"),
        PinDefinition("3", "GPIO1", "io", "right"),
        PinDefinition("4", "GPIO2_KEY1_LEFT", "io", "right"),
        PinDefinition("5", "GPIO3_KEY2_MIDDLE", "io", "right"),
        PinDefinition("6", "GPIO4_KEY3_RIGHT", "io", "right"),
        PinDefinition("7", "GPIO5", "io", "right"),
        PinDefinition("8", "GPIO6", "io", "right"),
        PinDefinition("9", "GPIO7", "io", "right"),
        PinDefinition("11", "GPIO8", "io", "right"),
        PinDefinition("12", "GPIO9", "io", "right"),
        PinDefinition("13", "GPIO10", "io", "right"),
        PinDefinition("14", "GPIO11", "io", "right"),
        PinDefinition("15", "GPIO12", "io", "right"),
        PinDefinition("16", "GPIO13", "io", "right"),
        PinDefinition("17", "GPIO14", "io", "right"),
        PinDefinition("18", "GPIO15", "io", "right"),
        PinDefinition("27", "GPIO16_AMBIENT_RGB_DATA", "io", "right"),
        PinDefinition("28", "GPIO17", "io", "right"),
        PinDefinition("29", "GPIO18", "io", "right"),
        PinDefinition("30", "GPIO19", "io", "right"),
        PinDefinition("31", "GPIO20", "io", "right"),
        PinDefinition("32", "GPIO21", "io", "right"),
        PinDefinition("34", "GPIO22", "io", "right"),
        PinDefinition("35", "GPIO23", "io", "right"),
        PinDefinition("36", "GPIO24", "io", "right"),
        PinDefinition("37", "GPIO25", "io", "right"),
        PinDefinition("38", "GPIO26_ADC0", "io", "right"),
        PinDefinition("39", "GPIO27_ADC1", "io", "right"),
        PinDefinition("40", "GPIO28_ADC2", "io", "right"),
        PinDefinition("41", "GPIO29_ADC3_USB_SOURCE_DETECT", "io", "right"),
    ]

    # 15. GigaDevice GD25Q16ESIGR (208-mil SOP-8 matching Winbond W25Q128JVSIQ p.6)
    flash_pins = [
        PinDefinition("1", "CHIP_SELECT_ACTIVE_LOW_CS_N", "in", "left"),
        PinDefinition("6", "SERIAL_CLOCK_SCLK", "in", "left"),
        PinDefinition("8", "POWER_SUPPLY_3V3_VCC", "pwr", "left"),
        PinDefinition("4", "GROUND", "pwr", "left"),
        PinDefinition("5", "DATA_IO0_SI", "io", "right"),
        PinDefinition("2", "DATA_IO1_SO", "io", "right"),
        PinDefinition("3", "DATA_IO2_WRITE_PROTECT_N", "io", "right"),
        PinDefinition("7", "DATA_IO3_HOLD_RESET_N", "io", "right"),
    ]

    # 16. TI TPS2116DRLR (SOT-583 8-pin, NO thermal pad, ti-tps2116.pdf p.4 exact!)
    pmux_pins = [
        PinDefinition("3", "PRIORITY_INPUT_USBC_VIN1", "pwr", "left"),
        PinDefinition("6", "FALLBACK_INPUT_POGO_VIN2", "pwr", "left"),
        PinDefinition("4", "PRIORITY_THRESHOLD_PR1", "in", "left"),
        PinDefinition("5", "MODE_SELECT_PRIORITY", "in", "left"),
        PinDefinition("1", "GROUND", "pwr", "left"),
        PinDefinition("2", "MUXED_POWER_OUTPUT_VOUT_P2", "pwr", "right"),
        PinDefinition("7", "MUXED_POWER_OUTPUT_VOUT_P7", "pwr", "right"),
        PinDefinition("8", "SOURCE_STATUS_OPEN_DRAIN_ST", "oc", "right"),
    ]

    # 17. TI TS3USB221ARSER (UQFN-10, ti-ts3usb221a.pdf p.3 exact!)
    dmux_pins = [
        PinDefinition("1", "PORT1_POGO_USB_D_POSITIVE_1DP", "io", "left"),
        PinDefinition("2", "PORT1_POGO_USB_D_NEGATIVE_1DN", "io", "left"),
        PinDefinition("3", "PORT2_USBC_USB_D_POSITIVE_2DP", "io", "left"),
        PinDefinition("4", "PORT2_USBC_USB_D_NEGATIVE_2DN", "io", "left"),
        PinDefinition("9", "CHANNEL_SELECT_INPUT_S", "in", "left"),
        PinDefinition("6", "OUTPUT_ENABLE_ACTIVE_LOW_OE_N", "in", "left"),
        PinDefinition("8", "COMMON_MCU_USB_D_POSITIVE_DP", "io", "right"),
        PinDefinition("7", "COMMON_MCU_USB_D_NEGATIVE_DN", "io", "right"),
        PinDefinition("10", "POWER_SUPPLY_3V3_VCC", "pwr", "right"),
        PinDefinition("5", "GROUND", "pwr", "right"),
    ]

    # 18. Hirose FH35C-45S-0.3SHW(50) (45 staggered pins + 2 retention tabs 46/47)
    fh35c_signal_map: dict[int, tuple[str, str]] = {
        1: ("PIN01_GROUND", "pwr"),
        2: ("PIN02_GROUND", "pwr"),
        3: ("PIN03_DISPLAY_NEGATIVE_3V6_ELVSS", "pwr"),
        4: ("PIN04_DISPLAY_NEGATIVE_3V6_ELVSS", "pwr"),
        5: ("PIN05_GROUND", "pwr"),
        6: ("PIN06_DISPLAY_POSITIVE_3V6_ELVDD", "pwr"),
        7: ("PIN07_DISPLAY_POSITIVE_3V6_ELVDD", "pwr"),
        8: ("PIN08_GROUND", "pwr"),
        9: ("PIN09_DISPLAY_ANALOG_3V3_VCI", "pwr"),
        10: ("PIN10_GROUND", "pwr"),
        11: ("PIN11_DISPLAY_LOGIC_3V3_VDDIO", "pwr"),
        12: ("PIN12_GROUND", "pwr"),
        13: ("PIN13_SECONDARY_TE1_NC", "nc"),
        14: ("PIN14_SWIRE_UNUSED", "nc"),
        15: ("PIN15_DISPLAY_TEARING_EFFECT_TE", "out"),
        16: ("PIN16_DISPLAY_RESET_ACTIVE_LOW_RESX", "in"),
        17: ("PIN17_GROUND", "pwr"),
        18: ("PIN18_DISPLAY_QSPI_DATA0_SDI", "io"),
        19: ("PIN19_DISPLAY_QSPI_DATA1_DCX", "io"),
        20: ("PIN20_DISPLAY_QSPI_CLOCK_SCL", "in"),
        21: ("PIN21_DISPLAY_QSPI_CHIP_SELECT_CSX", "in"),
        22: ("PIN22_DISPLAY_QSPI_DATA2_D0", "io"),
        23: ("PIN23_DISPLAY_QSPI_DATA3_D1", "io"),
        24: ("PIN24_PARALLEL_D2_NC", "nc"),
        25: ("PIN25_PARALLEL_D3_NC", "nc"),
        26: ("PIN26_PARALLEL_D4_NC", "nc"),
        27: ("PIN27_PARALLEL_D5_NC", "nc"),
        28: ("PIN28_PARALLEL_D6_NC", "nc"),
        29: ("PIN29_PARALLEL_D7_NC", "nc"),
        30: ("PIN30_GROUND", "pwr"),
        31: ("PIN31_INTERFACE_MODE_IM1_HIGH", "in"),
        32: ("PIN32_INTERFACE_MODE_IM0_LOW", "in"),
        33: ("PIN33_GROUND", "pwr"),
        34: ("PIN34_GROUND", "pwr"),
        35: ("PIN35_MIPI_D0P_NC", "nc"),
        36: ("PIN36_MIPI_D0N_NC", "nc"),
        37: ("PIN37_GROUND", "pwr"),
        38: ("PIN38_GROUND", "pwr"),
        39: ("PIN39_MIPI_CLKP_NC", "nc"),
        40: ("PIN40_MIPI_CLKN_NC", "nc"),
        41: ("PIN41_GROUND", "pwr"),
        42: ("PIN42_GROUND", "pwr"),
        43: ("PIN43_FACTORY_OTP_MTP_NC", "nc"),
        44: ("PIN44_GROUND", "pwr"),
        45: ("PIN45_GROUND", "pwr"),
        46: ("PIN46_MECHANICAL_RETENTION_TAB_LEFT", "pwr"),
        47: ("PIN47_MECHANICAL_RETENTION_TAB_RIGHT", "pwr"),
    }
    fh35c_pins = [
        PinDefinition(str(i), fh35c_signal_map[i][0], fh35c_signal_map[i][1], "left" if i <= 24 else "right")
        for i in range(1, 48)
    ]

    # 19. GCT USB4105-GF-A (12 SMD pads + 4 PTH shield tabs unified into 13 clean schematic pins)
    usbc_pins = [
        PinDefinition("A4_B9", "USB_VBUS_POWER_A4_B9", "pwr", "left"),
        PinDefinition("B4_A9", "USB_VBUS_POWER_B4_A9", "pwr", "left"),
        PinDefinition("A6", "USB_DATA_POSITIVE_DP1_A6", "io", "left"),
        PinDefinition("B6", "USB_DATA_POSITIVE_DP2_B6", "io", "left"),
        PinDefinition("A7", "USB_DATA_NEGATIVE_DN1_A7", "io", "left"),
        PinDefinition("B7", "USB_DATA_NEGATIVE_DN2_B7", "io", "left"),
        PinDefinition("A5", "CONFIG_CHANNEL_CC1_A5", "io", "right"),
        PinDefinition("B5", "CONFIG_CHANNEL_CC2_B5", "io", "right"),
        PinDefinition("A8", "SIDEBAND_USE_SBU1_A8", "nc", "right"),
        PinDefinition("B8", "SIDEBAND_USE_SBU2_B8", "nc", "right"),
        PinDefinition("A1_B12", "GROUND_A1_B12", "pwr", "right"),
        PinDefinition("B1_A12", "GROUND_B1_A12", "pwr", "right"),
        PinDefinition("SHIELD_1 SHIELD_2 SHIELD_3 SHIELD_4", "CHASSIS_SHIELD_GROUND", "pwr", "right"),
    ]

    # 19-20. Mill-Max 829 & 399 5-pin Magnetic Pogo Dock pair (ADR-0012: 5V, D-, D+, GND, POGO_DOCK_ID)
    pogo_pins = [
        PinDefinition("1", "PIN1_POWER_5V_VBUS", "pwr", "left"),
        PinDefinition("2", "PIN2_USB_D_MINUS", "io", "left"),
        PinDefinition("3", "PIN3_USB_D_PLUS", "io", "left"),
        PinDefinition("4", "PIN4_GROUND", "pwr", "left"),
        PinDefinition("5", "PIN5_POGO_DOCK_ID", "io", "left"),
    ]

    # 22. JST SM02B-GHS-TB 2-pin Speaker Header + 2 Mechanical Tabs
    jst_pins = [
        PinDefinition("1", "SPEAKER_POSITIVE_PIN1", "pas", "left"),
        PinDefinition("2", "SPEAKER_NEGATIVE_PIN2", "pas", "left"),
        PinDefinition("M1", "MOUNTING_TAB_LEFT_M1", "pas", "right"),
        PinDefinition("M2", "MOUNTING_TAB_RIGHT_M2", "pas", "right"),
    ]

    # 23. Kailh CPG151101S11 5-pin MX Hot-Swap Socket
    kailh_pins = [
        PinDefinition("1", "SWITCH_CONTACT_GPIO_PIN1", "pas", "left"),
        PinDefinition("2", "SWITCH_CONTACT_GROUND_PIN2", "pas", "right"),
    ]

    # 24-25. Abracon ABM8 4-pad Crystal (24 MHz & 12 MHz)
    xtal_pins = [
        PinDefinition("1", "CRYSTAL_TERMINAL_1_XTAL1", "pas", "left"),
        PinDefinition("3", "CRYSTAL_TERMINAL_2_XTAL2", "pas", "right"),
        PinDefinition("2", "CASE_SHIELD_GROUND_PIN2", "pwr", "left"),
        PinDefinition("4", "CASE_SHIELD_GROUND_PIN4", "pwr", "right"),
    ]

    return [
        {
            "name": "ESP32_S3_WROOM_1_N16R8_MCU",
            "prefix": "U",
            "package": "ESP32_S3_WROOM_1_MODULE_41PIN",
            "pins": esp_pins,
            "half_w": 22.86,
            "board": "OwO Terminal V3",
            "description": "Espressif ESP32-S3-WROOM-1-N16R8 (16 MB Flash, 8 MB Octal PSRAM). GPIO35-37 strictly NC.",
            "bom": BomAttributes(
                "Espressif Systems",
                "ESP32-S3-WROOM-1-N16R8",
                "DigiKey / LCSC",
                "1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202",
                "None (do NOT sub WROOM-1U)",
                "hardware/datasheets/esp32-s3-wroom-1.pdf",
            ),
        },
        {
            "name": "MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB",
            "prefix": "U",
            "package": "QFN36_6X6MM_0P50MM_EPAD3P7",
            "pins": hub_pins,
            "half_w": 22.86,
            "board": "OwO Terminal V3",
            "description": "Microchip USB2514B-AEZC 4-port Hi-Speed USB 2.0 Hub (36-QFN Legacy; pin/footprint-identical to 36-SQFN /M2). Pin 30=USBDM_UP, Pin 31=USBDP_UP per DS00001692E p.9.",
            "bom": BomAttributes(
                "Microchip Technology",
                "USB2514B-AEZC",
                "DigiKey / Mouser",
                "USB2514B-AEZC-ND / 886-USB2514B-AEZC",
                "USB2514B-AEZC-TR / USB2514BI-AEZG-TR / USB2514BT/M2 (NEVER commercial -AEZG)",
                "hardware/datasheets/microchip-usb2514b.pdf",
            ),
        },
        {
            "name": "SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE",
            "prefix": "U",
            "package": "QFN24_4X4MM_0P50MM_EPAD2P55",
            "pins": cp2102n_pins,
            "half_w": 22.86,
            "board": "OwO Terminal V3",
            "description": "Silicon Labs CP2102N-A02-GQFN24R USB-to-UART0 Bridge (4x4 mm QFN-24, NOT QFN-28). Pin 15=SUSPENDb, Pin 17=SUSPEND per Rev 1.5 pp.29-30. Requires 33k/49.9k VBUS divider.",
            "bom": BomAttributes(
                "Silicon Labs",
                "CP2102N-A02-GQFN24R",
                "DigiKey / Mouser",
                "336-5888-1-ND / 634-CP2102NA02G24R",
                "CP2102N-A02-GQFN24",
                "https://www.silabs.com/documents/public/data-sheets/cp2102n-datasheet.pdf",
            ),
        },
        {
            "name": "ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER",
            "prefix": "U",
            "package": "TQFN16_3X3MM_0P50MM_EPAD1P1",
            "pins": amp_pins,
            "half_w": 22.86,
            "board": "OwO Terminal V3",
            "description": "Analog Devices MAX98357AETE+T Filterless I2S Class-D Audio Amplifier (TQFN-16 Outline 21-0136 T1633-4, 1.10x1.10 mm EPAD, Tape & Reel). 0R R_GAIN->VDD = 6 dB.",
            "bom": BomAttributes(
                "Analog Devices",
                "MAX98357AETE+T",
                "DigiKey / Mouser",
                "MAX98357AETE+TCT-ND / 700-MAX98357AETE+T",
                "None (NOT tray suffix +)",
                "hardware/datasheets/adi-max98357a.pdf",
            ),
        },
        {
            "name": "TI_LM27762_BIPOLAR_AMOLED_PMIC",
            "prefix": "U",
            "package": "WSON12_DSS0012B_2X3MM_EPAD",
            "pins": lm_pins,
            "half_w": 22.86,
            "board": "OwO Terminal V3",
            "description": "Texas Instruments LM27762DSSR Bipolar Charge Pump + LDOs (±3.6 V AMOLED rails, DSS0012B 12-WSON w/ 1.00x2.65 mm EPAD).",
            "bom": BomAttributes(
                "Texas Instruments",
                "LM27762DSSR",
                "DigiKey / LCSC",
                "296-45507-1-ND / C181414",
                "LM27762DSST",
                "hardware/datasheets/ti-lm27762.pdf",
            ),
        },
        {
            "name": "TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR",
            "prefix": "U",
            "package": "SOT23_6_0P95MM_PITCH",
            "pins": buck_pins,
            "half_w": 20.32,
            "board": "OwO Terminal V3",
            "description": "Texas Instruments TPS562201DDCR 5V->3.3V 2A Synchronous Buck Regulator (SOT-23-6 DDC).",
            "bom": BomAttributes(
                "Texas Instruments",
                "TPS562201DDCR",
                "DigiKey / LCSC",
                "296-43548-1-ND / C133470",
                "TPS562208DDCR",
                "hardware/datasheets/ti-tps562201.pdf",
            ),
        },
        {
            "name": "TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH",
            "prefix": "U",
            "package": "SOT23_6_0P95MM_PITCH",
            "pins": tps2553_pins,
            "half_w": 20.32,
            "board": "OwO Terminal V3 (x3)",
            "description": "Texas Instruments TPS2553DBVR Current-Limited 5V Switch (SOT-23-6 DBV). Verified SLVS841G p.4 pinout: 1=IN, 2=GND, 3=EN, 4=FAULT, 5=ILIM, 6=OUT.",
            "bom": BomAttributes(
                "Texas Instruments",
                "TPS2553DBVR",
                "DigiKey / LCSC",
                "296-24815-1-ND / C141492",
                "TPS2553DDBVR (NEVER -1DBVR latch-off)",
                "hardware/datasheets/ti-tps2553.pdf",
            ),
        },
        {
            "name": "ST_USBLC6_2SC6_USB2_ESD_PROTECTION",
            "prefix": "U",
            "package": "SOT23_6_0P95MM_PITCH",
            "pins": esd_pins,
            "half_w": 20.32,
            "board": "SHARED (Terminal x3, Pad x2)",
            "description": "STMicroelectronics USBLC6-2SC6 Dual-Line Flow-Through USB 2.0 + VBUS ESD Protection (SOT-23-6L).",
            "bom": BomAttributes(
                "STMicroelectronics",
                "USBLC6-2SC6",
                "DigiKey / LCSC",
                "497-5235-1-ND / C7519",
                "USBLC6-2SC6Y",
                "hardware/datasheets/st-usblc6-2.pdf",
            ),
        },
        {
            "name": "TI_TPS7A2033_LOW_NOISE_3V3_LDO",
            "prefix": "U",
            "package": "SOT23_5_0P95MM_PITCH",
            "pins": ldo_pins,
            "half_w": 20.32,
            "board": "SHARED (Terminal x1, Pad x1)",
            "description": "Texas Instruments TPS7A2033PDBVR 300 mA Ultra-Low-Noise 3.3V LDO (SOT-23-5 TI DBV0005A per SBVS338H p.57).",
            "bom": BomAttributes(
                "Texas Instruments",
                "TPS7A2033PDBVR",
                "DigiKey / LCSC",
                "296-TPS7A2033PDBVRCT-ND / C2847812",
                "TLV75533PDBVR / LP5907MFX-3.3/NOPB",
                "https://www.ti.com/lit/ds/symlink/tps7a20.pdf (SBVS338H Rev. H; 2nd-src: hardware/datasheets/ti-tlv755p-alt.pdf)",
            ),
        },
        {
            "name": "TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER",
            "prefix": "U",
            "package": "SOT23_5_0P95MM_PITCH",
            "pins": shifter_pins,
            "half_w": 20.32,
            "board": "SHARED (Terminal x1, Pad x1)",
            "description": "Texas Instruments SN74LV1T34DBVR Single-Gate 3.3V->5V Logic Level Shifter (SOT-23-5 DBV). Do NOT sub LVC1G34.",
            "bom": BomAttributes(
                "Texas Instruments",
                "SN74LV1T34DBVR",
                "DigiKey / LCSC",
                "296-37157-1-ND / C100024",
                "SN74LV1T34QDBVRQ1",
                "hardware/datasheets/ti-sn74lv1t34.pdf",
            ),
        },
        {
            "name": "ONSEMI_MMBT3904_NPN_TRANSISTOR",
            "prefix": "Q",
            "package": "SOT23_3_0P95MM_PITCH",
            "pins": npn_pins,
            "half_w": 12.70,
            "board": "OwO Terminal V3 (x2, ADR-0012 auto-reset only)",
            "description": "onsemi MMBT3904LT1G General-Purpose NPN Transistor (SOT-23 Case 318 Style 6: 1=B, 2=E, 3=C). Qty 2x per ADR-0012 (auto-reset only).",
            "bom": BomAttributes(
                "onsemi",
                "MMBT3904LT1G",
                "DigiKey / LCSC",
                "MMBT3904LT1GOSCT-ND / C20526",
                "Diodes MMBT3904-7-F / Nexperia PMBT3904,215",
                "hardware/datasheets/onsemi-mmbt3904lt1g.pdf",
            ),
        },
        {
            "name": "OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED",
            "prefix": "D",
            "package": "SK6812MINI_E_REVERSE_MOUNT_CUTOUT",
            "pins": rgb_pins,
            "half_w": 17.78,
            "board": "SHARED (Terminal x6, Pad x7)",
            "description": "Opsco SK6812MINI-E Reverse-Mount 3228 Addressable RGB LED (CW Top solder-side: 1=VDD TR, 2=DOUT BR, 3=GND BL chamfer, 4=DIN TL) w/ 3.60x3.20 mm (R0.40) Milling Cutout.",
            "bom": BomAttributes(
                "Opsco Optoelectronics",
                "SK6812MINI-E",
                "LCSC",
                "C5149201",
                "SK6812MINI-EA / WS2812B-Mini-E",
                "hardware/datasheets/opsco-sk6812mini-e.pdf",
            ),
        },
        {
            "name": "RASPBERRY_PI_RP2040_MICROCONTROLLER",
            "prefix": "U",
            "package": "QFN56_7X7MM_0P40MM_RP2040_GANG_MASK",
            "pins": rp2040_pins,
            "half_w": 22.86,
            "board": "OwO Pad 2x1",
            "description": "Raspberry Pi RP2040 (SC0914(7)) Dual Cortex-M0+ MCU (QFN-56 7x7 mm, 0.40 mm pitch, gang-opened tStop).",
            "bom": BomAttributes(
                "Raspberry Pi",
                "SC0914(7)",
                "DigiKey / LCSC",
                "2648-SC0914(7)CT-ND / C2040",
                "SC0914(13)",
                "hardware/datasheets/raspberry-pi-rp2040.pdf",
            ),
        },
        {
            "name": "GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH",
            "prefix": "U",
            "package": "SOP8_208MIL_WIDE_1P27MM_PITCH",
            "pins": flash_pins,
            "half_w": 20.32,
            "board": "OwO Pad 2x1",
            "description": "GigaDevice GD25Q16ESIGR 16 Mbit QSPI NOR Flash (208-mil wide SOP-8 matching 2nd-source Winbond W25Q128JVSIQ).",
            "bom": BomAttributes(
                "GigaDevice",
                "GD25Q16ESIGR",
                "Mouser / LCSC",
                "913-GD25Q16ESIGR / C2922792",
                "Winbond W25Q128JVSIQ (208-mil SOIC-8)",
                "https://download.gigadevice.com/Datasheet/DS-00473-GD25Q16E-Rev1.3.pdf (2nd-src: hardware/datasheets/winbond-w25q128jv.pdf)",
            ),
        },
        {
            "name": "TI_TPS2116_PRIORITY_POWER_MULTIPLEXER",
            "prefix": "U",
            "package": "SOT583_DRL0008A_NO_EPAD",
            "pins": pmux_pins,
            "half_w": 22.86,
            "board": "OwO Pad 2x1",
            "description": "Texas Instruments TPS2116DRLR 2.5 A Priority Power Mux w/ RCB (SOT-583 8-pin, STRICTLY NO THERMAL PAD).",
            "bom": BomAttributes(
                "Texas Instruments",
                "TPS2116DRLR",
                "DigiKey / LCSC",
                "296-TPS2116DRLRCT-ND / C2982907",
                "TPS2116DRLT",
                "hardware/datasheets/ti-tps2116.pdf",
            ),
        },
        {
            "name": "TI_TS3USB221A_USB2_DATA_MULTIPLEXER",
            "prefix": "U",
            "package": "UQFN10_RSE0010A_GANG_MASK",
            "pins": dmux_pins,
            "half_w": 22.86,
            "board": "OwO Pad 2x1",
            "description": "Texas Instruments TS3USB221ARSER 1.1 GHz USB 2.0 1:2 Data Mux (UQFN-10 RSE0010A, NO thermal pad, gang tStop).",
            "bom": BomAttributes(
                "Texas Instruments",
                "TS3USB221ARSER",
                "DigiKey / LCSC",
                "296-30295-1-ND / C139543",
                "None in UQFN-10 (NEVER 0-stock DRCR)",
                "hardware/datasheets/ti-ts3usb221a.pdf",
            ),
        },
        {
            "name": "HIROSE_FH35C_45PIN_DISPLAY_ZIF",
            "prefix": "J",
            "package": "HIROSE_FH35C_45PIN_0P3MM_STAGGERED",
            "pins": fh35c_pins,
            "half_w": 25.40,
            "board": "OwO Terminal V3",
            "description": "Hirose FH35C-45S-0.3SHW(50) 45-Pin 0.30 mm Staggered AMOLED ZIF FPC Connector (0.10 mm stencil paste). Flagged for #22 Pin-1 dry-fit confirmation.",
            "bom": BomAttributes(
                "Hirose Electric",
                "FH35C-45S-0.3SHW(50)",
                "DigiKey / Mouser",
                "HFV145CT-ND / 798-FH35C-45S-0.3SHW50",
                "FH35C-45S-0.3SHW(99)",
                "https://www.hirose.com/product/series/FH35C",
                verification_gate="PENDING_PHYSICAL_DRY_FIT_CONFIRMATION_ISSUE_#22",
            ),
        },
        {
            "name": "GCT_USB4105_USB_C_RECEPTACLE",
            "prefix": "J",
            "package": "GCT_USB4105_GF_A_USBC_16PIN",
            "pins": usbc_pins,
            "half_w": 20.32,
            "board": "SHARED (Terminal x2, Pad x1)",
            "description": "GCT USB4105-GF-A 16-Pin USB 2.0 Type-C Receptacle (12 SMD pads + 4 PTH 46 Milling shield slots + 2 NPTH holes).",
            "bom": BomAttributes(
                "GCT (Global Connector Technology)",
                "USB4105-GF-A",
                "DigiKey / Mouser",
                "2073-USB4105-GF-ACT-ND / 640-USB4105-GF-A",
                "USB4105-GF-A-120",
                "hardware/datasheets/gct-usb4105-gf-a.pdf",
            ),
        },
        {
            "name": "MILL_MAX_829_5PIN_SPRING_POGO_HEADER",
            "prefix": "J",
            "package": "MILL_MAX_829_5PIN_RA_POGO_THT",
            "pins": pogo_pins,
            "half_w": 17.78,
            "board": "OwO Terminal V3",
            "description": "Mill-Max 829-22-005-20-001101 5-Pin 2.54 mm R/A Spring Pogo Header (ADR-0012: 5V, D-, D+, GND, POGO_DOCK_ID; Z_pogo=10.17 mm plunger centerline / 11.44 mm insulator top; Ø0.90 mm PTH + 2x Ø1.50 mm NPTH).",
            "bom": BomAttributes(
                "Mill-Max Manufacturing Corp.",
                "829-22-005-20-001101",
                "DigiKey / Mouser",
                "ED90351-ND / 575-8292200520001101",
                "None (direct mating pair w/ 399-10-105-10-008000)",
                "https://www.mill-max.com/products/spring-loaded/pogo-pin-header-strip/829/20-001101/829-22-005-20-001101",
            ),
        },
        {
            "name": "MILL_MAX_399_5PIN_FLAT_POGO_TARGET",
            "prefix": "J",
            "package": "MILL_MAX_399_5PIN_RA_TARGET_THT",
            "pins": pogo_pins,
            "half_w": 17.78,
            "board": "OwO Pad 2x1",
            "description": "Mill-Max 399-10-105-10-008000 5-Pin 2.54 mm R/A Flat Gold Target Strip (ADR-0012: MM #1940, NOT -009000!; Z_pogo=10.17 mm target centerline / 11.44 mm insulator top; Ø0.68 mm PTH; +Y target face opposite 829 -Y plungers).",
            "bom": BomAttributes(
                "Mill-Max Manufacturing Corp.",
                "399-10-105-10-008000",
                "DigiKey / Mouser",
                "ED90596-ND / 575-3991010510008000",
                "None (NEVER -009000 male pin header)",
                "https://www.mill-max.com/products/mating-target/pad-connector-with-flat-face/399/10-008000/399-10-105-10-008000",
            ),
        },
        {
            "name": "JST_SM02B_GHS_TB_SPEAKER_HEADER",
            "prefix": "J",
            "package": "JST_SM02B_GHS_TB_RA_2PIN",
            "pins": jst_pins,
            "half_w": 17.78,
            "board": "OwO Terminal V3",
            "description": "JST SM02B-GHS-TB 2-Pin 1.25 mm Side-Entry R/A SMT GH Speaker Header (4.25 mm mated H, mates GHR-02V-S for Same Sky CES-693118-34L200).",
            "bom": BomAttributes(
                "JST Sales America",
                "SM02B-GHS-TB",
                "DigiKey / Mouser",
                "455-1566-1-ND / 306-SM02B-GHS-TB",
                "SM02B-GHS-TB(LF)(SN)",
                "hardware/datasheets/jst-gh-series.pdf",
            ),
        },
        {
            "name": "KAILH_CPG151101S11_MX_HOTSWAP_SOCKET",
            "prefix": "SW",
            "package": "KAILH_CPG151101S11_MX_5PIN_HOTSWAP",
            "pins": kailh_pins,
            "half_w": 17.78,
            "board": "OwO Pad 2x1 (x3)",
            "description": "Kailh CPG151101S11 5-Pin Cherry MX Hot-Swap Socket (place R0 unmirrored on Top: bottom layer-16 SMD pads @ -7.36/+6.09, Ø3.00 mm boss holes; use RGB-transparent Cherry MX2A-G1NA or TTC Silent Bluish White V2 since MX2A-G1NW is opaque black).",
            "bom": BomAttributes(
                "Kailh (Kaihua Electronics)",
                "CPG151101S11",
                "LCSC",
                "C2803347",
                "Gateron GTMX-HS",
                "hardware/datasheets/kailh-cpg151101s11.pdf",
            ),
        },
        {
            "name": "ABRACON_ABM8_24MHZ_CRYSTAL",
            "prefix": "Y",
            "package": "CRYSTAL_SMD_3225_4PAD_ABM8",
            "pins": xtal_pins,
            "half_w": 17.78,
            "board": "OwO Terminal V3",
            "description": "Abracon ABM8-24.000MHZ-B2-T 24.000 MHz Crystal (±20 ppm, 18 pF CL, SMD-3225 4-pad) for USB2514B (pair w/ 2x 27 pF C0G load caps).",
            "bom": BomAttributes(
                "Abracon LLC",
                "ABM8-24.000MHZ-B2-T",
                "DigiKey / Mouser",
                "535-9127-1-ND / 815-ABM8-24-B2-T",
                "NDK NX3225SA-24.000M-STD-CSR-1",
                "hardware/datasheets/abracon-abm8.pdf",
            ),
        },
        {
            "name": "ABRACON_ABM8_12MHZ_CRYSTAL",
            "prefix": "Y",
            "package": "CRYSTAL_SMD_3225_4PAD_ABM8",
            "pins": xtal_pins,
            "half_w": 17.78,
            "board": "OwO Pad 2x1",
            "description": "Abracon ABM8-272-T3 12.000 MHz Crystal (official RP2040 spec p.211 Table 258: 10 pF CL, <=50 Ω ESR, SMD-3225 4-pad; pair w/ 2x 15 pF C0G load caps + 1.0 kΩ XOUT).",
            "bom": BomAttributes(
                "Abracon LLC",
                "ABM8-272-T3",
                "DigiKey / Mouser",
                "535-13702-1-ND / 815-ABM8-272-T3",
                "Abracon ABM8-12.000MHZ-10-R50-D1X-T / ECS-120-10-33-CKM-TR",
                "hardware/datasheets/abracon-abm8.pdf",
            ),
        },
        {
            "name": "TDK_SPM4020T_3R3M_POWER_INDUCTOR",
            "prefix": "L",
            "package": "INDUCTOR_SMD_4441_SPM4020T",
            "pins": None,  # Uses dedicated shielded inductor symbol
            "symbol_override": "SHIELDED_POWER_INDUCTOR_SYMBOL",
            "connects_override": [("WINDING_1", "1"), ("WINDING_2", "2")],
            "board": "OwO Terminal V3",
            "description": "TDK SPM4020T-3R3M-LR 3.3 µH Shielded Metal-Composite Power Inductor (Isat=5.0 A typ, Itemp=3.5 A typ, 4.4x4.1x2.0 mm; dual-source pads for Bourns SRP4020TA-3R3M 2.2 mm H).",
            "bom": BomAttributes(
                "TDK Corporation",
                "SPM4020T-3R3M-LR",
                "DigiKey / Mouser",
                "445-175234-1-ND / 810-SPM4020T-3R3M-LR",
                "Bourns SRP4020TA-3R3M",
                "https://product.tdk.com/system/files/dam/doc/product/inductor/inductor/smd/catalog/inductor_commercial_power_spm4020-lr_en.pdf (2nd-src: hardware/datasheets/bourns-srp4020ta-3r3m-alt.pdf)",
            ),
        },
    ]


def build_library_xml() -> tuple[ET.Element, list[dict[str, object]], tuple[ConsolidatedPassiveSpec, ...]]:
    eagle = ET.Element("eagle", {"version": "9.6.2"})
    drawing = ET.SubElement(eagle, "drawing")
    settings = ET.SubElement(drawing, "settings")
    ET.SubElement(settings, "setting", {"alwaysvectorfont": "no"})
    ET.SubElement(settings, "setting", {"verticaltext": "up"})
    ET.SubElement(
        drawing,
        "grid",
        {
            "distance": "0.1",
            "unitdist": "inch",
            "unit": "inch",
            "style": "lines",
            "multiple": "1",
            "display": "yes",
            "altdistance": "0.01",
            "altunitdist": "inch",
            "altunit": "inch",
        },
    )
    layers_el = ET.SubElement(drawing, "layers")
    for num, name, color, fill in STANDARD_LAYERS:
        ET.SubElement(
            layers_el,
            "layer",
            {"number": num, "name": name, "color": color, "fill": fill, "visible": "yes", "active": "yes"},
        )

    library = ET.SubElement(drawing, "library")
    ET.SubElement(library, "description").text = (
        "Project-dedicated custom Fusion Electronics library for OwO Terminal S1-Audio (V3) and "
        "2x1 OwO Pad (ADR-0011). 100% datasheet-verified, zero generic/community library parts."
    )
    packages_el = ET.SubElement(library, "packages")
    symbols_el = ET.SubElement(library, "symbols")
    devicesets_el = ET.SubElement(library, "devicesets")

    build_all_packages(packages_el)
    add_passive_symbols(symbols_el)

    catalog = build_active_and_connector_catalog()
    for item in catalog:
        ds_name = str(item["name"])
        if item.get("symbol_override"):
            sym_name = str(item["symbol_override"])
            connects = list(item["connects_override"])  # type: ignore[arg-type]
        else:
            sym_name = f"{ds_name}_SYMBOL"
            pins: list[PinDefinition] = item["pins"]  # type: ignore[assignment]
            add_box_symbol(symbols_el, sym_name, pins, half_width_mm=float(item["half_w"]))  # type: ignore[arg-type]
            connects = [(p.name, p.pad) for p in pins]
        add_deviceset(
            devicesets_el,
            name=ds_name,
            prefix=str(item["prefix"]),
            symbol_name=sym_name,
            package_name=str(item["package"]),
            description=str(item["description"]),
            connects=connects,
            bom=item["bom"],  # type: ignore[arg-type]
        )

    passives = get_consolidated_passives()
    for spec in passives:
        sym_name = "PASSIVE_RESISTOR_SYMBOL" if spec.category == "resistor" else "PASSIVE_CAPACITOR_SYMBOL"
        prefix = "R" if spec.category == "resistor" else "C"
        add_deviceset(
            devicesets_el,
            name=spec.deviceset_name,
            prefix=prefix,
            symbol_name=sym_name,
            package_name=spec.package_name,
            description=f"{spec.spec_summary} — {spec.usage_notes}",
            connects=[("TERMINAL_1", "1"), ("TERMINAL_2", "2")],
            bom=spec.bom,
        )

    # Mechanical, DNP recovery test pads, and optical fiducials
    add_deviceset(
        devicesets_el,
        name="BENCH_RECOVERY_TEST_PAD_DNP",
        prefix="TP",
        symbol_name="BENCH_TEST_PAD_SYMBOL",
        package_name="TEST_PAD_ENIG_1P6MM_DNP",
        description="Unpopulated Ø1.60 mm ENIG bench recovery/SWD pad (Terminal GND/EN/GPIO0; Pad GND/BOOTSEL/RUN/SWCLK/SWDIO).",
        connects=[("TEST_POINT", "1")],
        bom=BomAttributes("PCB Feature", "DNP_ENIG_TEST_PAD_1P6MM", "PCBWay", "DNP", "None", "docs/mfg-prep/04-pcb-stackup-and-pcba-dfm.md"),
        uservalue=True,
    )
    add_deviceset(
        devicesets_el,
        name="MOUNTING_HOLE_M2_5_NPTH",
        prefix="H",
        symbol_name="MECHANICAL_MOUNTING_HOLE_SYMBOL",
        package_name="MOUNTING_HOLE_M2_5_NPTH_2P7MM",
        description="OwO Terminal V3 M2.5 clearance NPTH mounting hole (Ø2.70 mm drill, Ø5.60 mm keepout).",
        connects=[],
        bom=BomAttributes("PCB Feature", "NPTH_MOUNTING_HOLE_M2_5", "PCBWay", "DNP", "None", "docs/mfg-prep/04-pcb-stackup-and-pcba-dfm.md"),
    )
    add_deviceset(
        devicesets_el,
        name="MOUNTING_HOLE_M2_0_NPTH",
        prefix="H",
        symbol_name="MECHANICAL_MOUNTING_HOLE_SYMBOL",
        package_name="MOUNTING_HOLE_M2_0_NPTH_2P2MM",
        description="OwO Pad M2.0 clearance NPTH mounting hole (Ø2.20 mm drill, Ø4.80 mm keepout).",
        connects=[],
        bom=BomAttributes("PCB Feature", "NPTH_MOUNTING_HOLE_M2_0", "PCBWay", "DNP", "None", "docs/mfg-prep/04-pcb-stackup-and-pcba-dfm.md"),
    )
    add_deviceset(
        devicesets_el,
        name="OPTICAL_FIDUCIAL_MARK_1MM",
        prefix="FID",
        symbol_name="OPTICAL_FIDUCIAL_SYMBOL",
        package_name="OPTICAL_FIDUCIAL_ENIG_1P0MM",
        description="PCBWay optical alignment fiducial (Ø1.00 mm bare ENIG copper, Ø2.00 mm tStop, Ø3.00 mm keepout).",
        connects=[],
        bom=BomAttributes("PCB Feature", "OPTICAL_FIDUCIAL_1P0MM", "PCBWay", "DNP", "None", "docs/mfg-prep/04-pcb-stackup-and-pcba-dfm.md"),
    )

    # Verbose project-owned power & ground supply symbols (zero external supply library dependency!)
    for ds_name, pin_name, is_gnd in (
        ("SUPPLY_GROUND_GND", "GND", True),
        ("SUPPLY_USB_HOST_5V_VBUS", "USB_HOST_5V_VBUS", False),
        ("SUPPLY_SYSTEM_3V3", "SYSTEM_3V3", False),
        ("SUPPLY_SYSTEM_5V", "SYSTEM_5V", False),
        ("SUPPLY_AUDIO_AMPLIFIER_5V", "AUDIO_AMPLIFIER_5V", False),
        ("SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD", "DISPLAY_POSITIVE_3V6_ELVDD", False),
        ("SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS", "DISPLAY_NEGATIVE_3V6_ELVSS", False),
        ("SUPPLY_RP2040_CORE_1V1_DVDD", "RP2040_CORE_1V1_DVDD", False),
    ):
        add_supply_symbol_and_deviceset(symbols_el, devicesets_el, ds_name, pin_name, is_gnd)

    return eagle, catalog, passives


def write_passive_consolidation_doc(passives: tuple[ConsolidatedPassiveSpec, ...]) -> None:
    resistors = [p for p in passives if p.category == "resistor"]
    capacitors = [p for p in passives if p.category == "capacitor"]
    lines = [
        "# OwO Family Consolidated Passive BOM Specification (`ADR-0011` Rule 7)",
        "",
        "Single consolidated resistor, capacitor, and inductor feeder specification shared across BOTH **OwO Terminal `S1-Audio (V3)`** (`70.0 × 48.0 mm`) and **`2×1` OwO Pad** (`72.0 × 34.5 mm`).",
        "",
        "## Consolidation Summary",
        "",
        f"- **Consolidated `0603` Resistors:** **{len(resistors)} unique SKUs** (`5` shared across both boards; eliminated `330 Ω`, `22.1 kΩ`, `44.2 kΩ`, `47.5 kΩ`, and `196 kΩ` one-off reels).",
        f"- **Consolidated MLCC Capacitors:** **{len(capacitors)} unique SKUs** (`7× 0603` + `1× 0805` `22 µF 10V X5R` per `ADR-0011`; `5` shared across both boards + exact `27 pF` Terminal `24 MHz` & `15 pF` Pad `12 MHz` crystal load caps per datasheet audit).",
        "- **Consolidated Power Inductor:** **1 unique SKU** (`TDK SPM4020T-3R3M-LR`, `3.3 µH`, `Isat = 5.0 A typ`, `Itemp = 3.5 A typ`, 2nd-source `Bourns SRP4020TA-3R3M`).",
        f"- **Total Passive R/C/L Feeder Reels (Entire Hardware Family):** **{len(resistors) + len(capacitors) + 1} unique SKUs**.",
        "",
        "## 1. Consolidated `0603` Resistors (`14` Unique SKUs)",
        "",
        "| Deviceset (`OwO-Custom-Parts.flbr`) | Value / Spec | Manufacturer & MPN | Supplier P/N | Term Qty | Pad Qty | Consolidation Rationale & Circuit Usage |",
        "|---|---|---|---|---:|---:|---|",
    ]
    for r in resistors:
        lines.append(
            f"| `{r.deviceset_name}` | `{r.spec_summary}` | `{r.bom.manufacturer}` `{r.bom.mpn}` | `{r.bom.supplier_pn}` | {r.terminal_qty} | {r.pad_qty} | {r.usage_notes} |"
        )
    lines.extend(
        [
            "",
            f"## 2. Consolidated MLCC Capacitors (`{len(capacitors)}` Unique SKUs)",
            "",
            "| Deviceset (`OwO-Custom-Parts.flbr`) | Value / Spec | Manufacturer & MPN | Supplier P/N | Term Qty | Pad Qty | Consolidation Rationale & Circuit Usage |",
            "|---|---|---|---|---:|---:|---|",
        ]
    )
    for c in capacitors:
        lines.append(
            f"| `{c.deviceset_name}` | `{c.spec_summary}` | `{c.bom.manufacturer}` `{c.bom.mpn}` | `{c.bom.supplier_pn}` | {c.terminal_qty} | {c.pad_qty} | {c.usage_notes} |"
        )
    lines.extend(
        [
            "",
            "## 3. Power Inductor (`1` Unique SKU)",
            "",
            "| Deviceset (`OwO-Custom-Parts.flbr`) | Spec | Manufacturer & MPN | Supplier P/N | Term Qty | Pad Qty | Notes |",
            "|---|---|---|---|---:|---:|---|",
            "| `TDK_SPM4020T_3R3M_POWER_INDUCTOR` | `3.3 µH`, `Isat=5.0 A typ`, `Itemp=3.5 A typ`, `4.4×4.1×2.0 mm` | `TDK Corporation` `SPM4020T-3R3M-LR` | `445-175234-1-ND / 810-SPM4020T-3R3M-LR` | 1 | 0 | Unified dual-source pad (`1.65 mm` TDK gap / `5.20 mm` Bourns outer); 2nd-source `Bourns SRP4020TA-3R3M` (`2.2 mm` max H); keep `≥15 mm` from front N52 magnets. |",
            "",
            "## 4. `ADR-0012` 5-Pin Resistive `POGO_DOCK_ID` & Datasheet Audit Deltas",
            "",
            "- Switched Magnetic Pogo Dock from 4-pin + `TI DRV5032FADBZR` Hall sensor to **5-pin `Mill-Max 829-22-005-20-001101` / `399-10-105-10-008000`** (`5V`, `USB_D_MINUS`, `USB_D_PLUS`, `GND`, `POGO_DOCK_ID`). **Datasheet Audit Height Correction:** Actual plunger/target centerline is **`Z_pogo = 10.17 mm`** (`1.27 mm` above `Z = 8.90 mm` PCB top; `11.44 mm` is the top of the `2.54 mm` insulator body).",
            "- **`TI DRV5032FADBZR` removed** from BOM and library (`-1` active silicon SKU); **`onsemi MMBT3904LT1G`** drops from **`3× → 2×`** (ESP32-S3 auto-reset pair only).",
            "- `POGO_DOCK_ID` `10 kΩ / 10 kΩ` resistive ADC window detect reuses existing **`RESISTOR_0603_10K`** (`RC0603FR-0710KL`) — **`0` new passive SKUs** added.",
            "- **Crystal Load Cap & RP2040 XOSC Fix:** Replaced erroneous shared `18 pF` load cap with **`27 pF`** (`GRM1885C1H270JA01D`) for Terminal `24 MHz` `ABM8-24.000MHZ-B2-T` (`CL = 18 pF`) and switched OwO Pad `12 MHz` crystal to official RP2040 **`Abracon ABM8-272-T3`** (`CL = 10 pF`, `ESR ≤ 50 Ω`) paired with **`15 pF`** (`GRM1885C1H150JA01D`) + `1.0 kΩ` `XOUT` damping.",
            "- **OwO Pad Switch RGB Compatibility Note (Upstream BOM Follow-Up):** Official Cherry MX2A Brown datasheet confirms `MX2A-G1NW` has an opaque black housing (`RGB: no`) that optically blocks south-facing per-key `SK6812MINI-E` light; use transparent-housing **`Cherry MX2A-G1NA`** (3-pin RGB, fully supported by the `1.5 mm` FR-4 switch plate + 5-pin Kailh sockets) or `TTC Silent Bluish White V2` for RGB builds.",
            "",
            "## 5. USB 2.0 `≤ 10 µF` Unswitched VBUS Capacitance Lock (`Rule 1`)",
            "",
            "- OwO Terminal unswitched `USB_HOST_5V_VBUS` stays strictly **`9.1 µF` nominal** (`4.7 µF + 100 nF` `TPS562201`, `2.2 µF + 100 nF` `LM27762`, `1.0 µF` `TPS7A2033`, `3× 100 nF` `TPS2553` inputs + `100 nF` `USBLC6` + `7× 100 nF` RGB/shifter).",
            "- All `22 µF 0805` audio (`2×` `MAX98357A`), `VBUS_P1` (`1×`), `3V3_SYS` (`2×`), and `VBUS_P4` (`10 µF`) bulk capacitors sit strictly downstream of `TPS2553DBVR` soft-start load switches or the `TPS562201DDCR` buck.",
            "",
        ]
    )
    PASSIVE_DOC_PATH.write_text("\n".join(lines), encoding="utf-8")


def write_verification_table_doc(
    catalog: list[dict[str, object]],
    passives: tuple[ConsolidatedPassiveSpec, ...],
) -> None:
    lines = [
        "# OwO-Custom-Parts Pinout & Footprint Verification Matrix (`ADR-0011` + `ADR-0012`)",
        "",
        "- **Library File (Fusion Cloud):** `OwO/Libraries/OwO-Custom-Parts` (`OwO-Custom-Parts.flbr`)",
        "- **Version-Controlled Canonical XML:** [`hardware/ecad/libraries/OwO-Custom-Parts.lbr`](./OwO-Custom-Parts.lbr)",
        "- **Automated Integrity Suite:** [`hardware/ecad/libraries/test_library_integrity.py`](./test_library_integrity.py)",
        "- **Policy:** 100% custom-authored and pin-for-pin verified against primary manufacturer datasheets (zero generic/community library parts).",
        "",
        "## Critical Rev-A Datasheet Bugs Caught & Locked (Initial Authoring + 27-Subagent Audit)",
        "",
        "1. **`ESP32-S3-WROOM-1-N16R8` (`esp32-s3-wroom-1.pdf` v1.8 Fig 10-1/11-1):** Shifted all 28 side pads `+0.45 mm` to `Y = +5.26..-11.25` (`7.49 + 16.51 + 1.50 = 25.50 mm` exact), moved `41/42/43` antenna restrict to `Y = [+6.75, +12.75]` (`1.04 mm` clear of Pad 1/40 `+5.71`), moved Pin-1 dot to `(-10.10, +5.95)`.",
        "2. **`Microchip USB2514B-AEZC` (`microchip-usb2514b.pdf` `DS00001692E` pp. 9, 11, 48–49):** Locked `Pin 30 = USBDM_UP` (`D−`), `Pin 31 = USBDP_UP` (`D+`), and moved perimeter pads inward to `±2.75 mm`, `0.28 × 0.90 mm` (`GD/GE = 4.60 mm` exact).",
        "3. **`Silicon Labs CP2102N-A02-GQFN24R` (Rev 1.5 pp. 29–30, 39–40):** Un-swapped `Pin 15 = SUSPENDb` (active-low) and `Pin 17 = SUSPEND` (active-high), updated land pattern to `0.30 × 0.85 mm` + `2.55 × 2.55 mm` EPAD w/ `2×2` `0.90 mm` `tCream` on `1.20 mm` pitch, removed bogus LCSC `C135541`.",
        "4. **`Analog Devices MAX98357AETE+T` (`adi-max98357a.pdf` Outline `21-0136 T1633-4` pp. 35/37):** Shrunk EPAD `1.70 → 1.10 × 1.10 mm` with `4× 0.42 × 0.42 mm` `tCream` strictly inside `±0.55 mm` (`58.3%`, zero paste overhang).",
        "5. **`TI TPS2553DBVR` (`ti-tps2553.pdf` `SLVS841G` p. 4 `DBV` SOT-23-6):** Locked `1=IN, 2=GND, 3=EN, 4=FAULT_N, 5=ILIM, 6=OUT` and `R_ILIM = 49.9 kΩ`.",
        "6. **`TI TPS7A2033PDBVR` (`SBVS338H` p. 57 `DBV0005A`):** Moved `SOT23_5_0P95MM_PITCH` pads to `X = ±1.30 mm` (`2.60 mm` pitch, `1.10 × 0.60 mm`), widened courtyard to `±2.10 × ±1.70 mm`, cited primary `SBVS338H`.",
        "7. **`Hirose FH35C-45S-0.3SHW(50)` (Catalog pp. 3–4, 12):** Locked `2.150 mm` inner copper gap (`+1.400` odd FRONT/FPC-entry, `-1.475` even REAR/actuator), `2.400 mm` outer-aligned inner paste gap, and hold-down tabs `46/47` `0.40 × 0.95 mm @ (±7.30, +1.125)` w/ `0.30 × 0.70 mm` outer-aligned paste. Flagged `PENDING_PHYSICAL_DRY_FIT_CONFIRMATION_ISSUE_#22`.",
        '8. **`GCT USB4105-GF-A` (`gct-usb4105-gf-a.pdf` Rev B4 Sheet 1/2):** Locked 12 SMD pads @ `Y = +4.755`, rear `SHIELD_3/4` @ `Y = +4.18`, `2× Ø0.65 mm` NPTH @ `(±2.89, +3.68)`, vertical `rot="R90"` PTH shield pads (`1.00 × 2.00` front / `1.05 × 2.10` rear), zero degenerate milling wires, `PCB_EDGE` @ `Y = -2.60`, height `3.31 mm`.',
        "9. **`Mill-Max 829-22-005-20-001101` & `399-10-105-10-008000` (`ADR-0012`):** Added `2× Ø1.50 mm` NPTH alignment holes @ `(±5.08, -3.76)` & `Ø0.90 mm` PTH on `829`, tightened `399` PTH to `Ø0.68 mm`, drew opposing `-Y` plunger (`-10.54 mm`) and `+Y` flat target (`+5.588 mm`) asymmetric bodies for 1-to-1 `R0` mating, corrected actual plunger/target centerline height `Z_pogo = 10.17 mm` (`1.27 mm` above `Z = 8.90 mm` PCB top; `11.44 mm` is insulator top), fixed `399` datasheet URL.",
        "10. **`Opsco SK6812MINI-E` (`opsco-sk6812mini-e.pdf` Rev 02 p. 4):** Un-mirrored Layer 1 Top solder-side footprint to **CW** (`1=VDD TR, 2=DOUT BR, 3=GND BL chamfer, 4=DIN TL`), enlarged cutout to `3.60 × 3.20 mm (R0.40)` with exact `0.30 mm` copper-to-milling DRC clearance.",
        "11. **`Abracon ABM8` Crystals & Load Caps:** Replaced erroneous `18 pF` load cap with `27 pF` (`24 MHz` Terminal) and switched Pad `12 MHz` to official RP2040 `ABM8-272-T3` (`10 pF CL`, `≤50 Ω ESR`) + `15 pF` caps.",
        "12. **`TDK SPM4020T-3R3M-LR` (TDK p. 3 + Bourns p. 1):** Unified dual-source pads `1.775 × 2.40 mm @ ±1.7125 mm` (`1.65 mm` TDK inner gap, `5.20 mm` Bourns outer span) and cited primary TDK datasheet.",
        '13. **`Kailh CPG151101S11` + `Cherry MX2A` (`kailh-cpg151101s11.pdf` p. 1/9):** Moved SMD pads to **`layer="16"`** (Bottom copper) at exact `(-7.36, +2.54)` & `(+6.09, +5.08)` (`13.45 mm` pitch, `0.775 mm` hole clearance) with `Ø3.00 mm` boss holes so unmirrored `R0` placement has ZERO chirality flip; noted `MX2A-G1NA` (transparent RGB) vs opaque `MX2A-G1NW`.',
        "14. **`GigaDevice GD25Q16ESIGR` (`DS-00473-GD25Q16E-Rev1.3`):** Updated LCSC `C726386 → C2922792`, widened `SOP8_208MIL_WIDE_1P27MM_PITCH` courtyard to `±4.65 mm`, cited primary GigaDevice datasheet.",
        "",
        f"## Active Silicon, Connectors, Hot-Swap Sockets, Crystals & Inductor (`{len(catalog)}` Devices)",
        "",
        "| Deviceset Name | Board(s) | Primary MPN | Package | Primary Datasheet | Verification Gate |",
        "|---|---|---|---|---|---|",
    ]
    for item in catalog:
        bom: BomAttributes = item["bom"]  # type: ignore[assignment]
        lines.append(
            f"| `{item['name']}` | {item['board']} | `{bom.mpn}` | `{item['package']}` | `{bom.datasheet}` | `{bom.verification_gate}` |"
        )
    lines.extend(
        [
            "",
            "## Additional Library Entries",
            "",
            f"- **Consolidated Passive R/C Devices:** `{len(passives)}` (`14` `0603` resistors + `{sum(1 for p in passives if p.category == 'capacitor')}` MLCC capacitors — see [`passive-bom-consolidation.md`](./passive-bom-consolidation.md)).",
            "- **Mechanical, Bench Recovery & Optical Features:** `4` (`BENCH_RECOVERY_TEST_PAD_DNP`, `MOUNTING_HOLE_M2_5_NPTH`, `MOUNTING_HOLE_M2_0_NPTH`, `OPTICAL_FIDUCIAL_MARK_1MM`).",
            "- **Verbose Power & Ground Supply Symbols:** `8` (`SUPPLY_GROUND_GND`, `SUPPLY_USB_HOST_5V_VBUS`, `SUPPLY_SYSTEM_3V3`, `SUPPLY_SYSTEM_5V`, `SUPPLY_AUDIO_AMPLIFIER_5V`, `SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD`, `SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS`, `SUPPLY_RP2040_CORE_1V1_DVDD`).",
            f"- **Grand Total Devicesets in `OwO-Custom-Parts.lbr`:** **`{len(catalog) + len(passives) + 4 + 8}`**.",
            "",
        ]
    )
    VERIFICATION_DOC_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    eagle, catalog, passives = build_library_xml()
    ET.indent(eagle, space="  ")
    xml_body = ET.tostring(eagle, encoding="unicode")
    full_xml = '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE eagle SYSTEM "eagle.dtd">\n' + xml_body + "\n"
    LIBRARY_LBR_PATH.write_text(full_xml, encoding="utf-8")
    write_passive_consolidation_doc(passives)
    write_verification_table_doc(catalog, passives)
    print(f"Generated {LIBRARY_LBR_PATH} ({len(catalog)} active/connector + {len(passives)} passive + 12 mech/supply = {len(catalog) + len(passives) + 12} devicesets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
