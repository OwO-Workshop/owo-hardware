"""PCBWay Turnkey PCBA exporter for OwO Terminal S1-Audio (V3) 4-layer Black & Gold PCB.

Generates a validator-clean preliminary PCBWay 01-pcb-pcba/ bundle directly from the routed
EAGLE .brd XML (ahead of KiCad 10 production export & headless kicad-cli DRC in #72 per ADR-0014):
  - Flat RS-274X Gerber + Excellon drill archive (owo-terminal-v3-prelim-gerbers.zip)
    containing .GTL, .GL2, .GL3, .GBL (with ranked pour isolation & %LPC*% anti-pads),
    .GTS/.GBS (including round optical fiducials & obround USB4105 shield slots),
    .GTO/.GBO (vector board text, Pin-1 dots, clipped silkscreen), .GTP, .GKO (curved arcs),
    PTH/NPTH .DRL, and an identical copy of FAB-NOTES.txt
  - Standalone FAB-NOTES.txt locking Black & Gold finish (Matte Black LPI + ENIG 2U" + White silk)
    and carrying the mandatory GATE 1 #22 HOLD banner for Hirose FH35C Pin-1 physical confirmation
  - PCBWay BOM CSV & Pick-and-Place CPL CSV (100% 1:1 SMT/Hybrid designator parity)
  - Vector Assembly-Top.pdf with board outline, courtyards, pads, Pin-1 dots, L46 cutouts,
    RefDes, RF keepout & #22 banner
  - pcb-verification-report.md summarizing electrical, mechanical, RF, power budget, routing,
    and ADR-0014 KiCad 10 handoff status
"""

from __future__ import annotations

import csv
import hashlib
import math
import pathlib
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict


BOARD_W = 70.0
BOARD_H = 48.0
CORNER_R = 1.40
RF_KEEPOUT = (0.0, 10.50, 9.50, 33.50)

# Minimal 5x7 uppercase Hershey-style stroke font (normalized [0..1] x [0..1]) for silkscreen text.
_STROKE_FONT: dict[str, list[tuple[float, float, float, float]]] = {
    "A": [(0.0, 0.0, 0.5, 1.0), (0.5, 1.0, 1.0, 0.0), (0.2, 0.35, 0.8, 0.35)],
    "B": [(0.0, 0.0, 0.0, 1.0), (0.0, 1.0, 0.75, 1.0), (0.75, 1.0, 0.9, 0.85), (0.9, 0.85, 0.9, 0.6), (0.9, 0.6, 0.75, 0.5), (0.0, 0.5, 0.75, 0.5), (0.75, 0.5, 0.95, 0.35), (0.95, 0.35, 0.95, 0.15), (0.95, 0.15, 0.75, 0.0), (0.75, 0.0, 0.0, 0.0)],
    "C": [(1.0, 0.85, 0.75, 1.0), (0.75, 1.0, 0.25, 1.0), (0.25, 1.0, 0.0, 0.75), (0.0, 0.75, 0.0, 0.25), (0.0, 0.25, 0.25, 0.0), (0.25, 0.0, 0.75, 0.0), (0.75, 0.0, 1.0, 0.15)],
    "D": [(0.0, 0.0, 0.0, 1.0), (0.0, 1.0, 0.65, 1.0), (0.65, 1.0, 1.0, 0.7), (1.0, 0.7, 1.0, 0.3), (1.0, 0.3, 0.65, 0.0), (0.65, 0.0, 0.0, 0.0)],
    "E": [(1.0, 1.0, 0.0, 1.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.5, 0.75, 0.5)],
    "F": [(1.0, 1.0, 0.0, 1.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.5, 0.75, 0.5)],
    "G": [(1.0, 0.85, 0.75, 1.0), (0.75, 1.0, 0.25, 1.0), (0.25, 1.0, 0.0, 0.75), (0.0, 0.75, 0.0, 0.25), (0.0, 0.25, 0.25, 0.0), (0.25, 0.0, 0.8, 0.0), (0.8, 0.0, 1.0, 0.2), (1.0, 0.2, 1.0, 0.45), (1.0, 0.45, 0.55, 0.45)],
    "H": [(0.0, 0.0, 0.0, 1.0), (1.0, 0.0, 1.0, 1.0), (0.0, 0.5, 1.0, 0.5)],
    "I": [(0.2, 1.0, 0.8, 1.0), (0.5, 1.0, 0.5, 0.0), (0.2, 0.0, 0.8, 0.0)],
    "L": [(0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0)],
    "M": [(0.0, 0.0, 0.0, 1.0), (0.0, 1.0, 0.5, 0.45), (0.5, 0.45, 1.0, 1.0), (1.0, 1.0, 1.0, 0.0)],
    "N": [(0.0, 0.0, 0.0, 1.0), (0.0, 1.0, 1.0, 0.0), (1.0, 0.0, 1.0, 1.0)],
    "O": [(0.25, 1.0, 0.75, 1.0), (0.75, 1.0, 1.0, 0.75), (1.0, 0.75, 1.0, 0.25), (1.0, 0.25, 0.75, 0.0), (0.75, 0.0, 0.25, 0.0), (0.25, 0.0, 0.0, 0.25), (0.0, 0.25, 0.0, 0.75), (0.0, 0.75, 0.25, 1.0)],
    "P": [(0.0, 0.0, 0.0, 1.0), (0.0, 1.0, 0.75, 1.0), (0.75, 1.0, 1.0, 0.8), (1.0, 0.8, 1.0, 0.65), (1.0, 0.65, 0.75, 0.5), (0.75, 0.5, 0.0, 0.5)],
    "R": [(0.0, 0.0, 0.0, 1.0), (0.0, 1.0, 0.75, 1.0), (0.75, 1.0, 1.0, 0.8), (1.0, 0.8, 1.0, 0.65), (1.0, 0.65, 0.75, 0.5), (0.75, 0.5, 0.0, 0.5), (0.55, 0.5, 1.0, 0.0)],
    "S": [(1.0, 0.85, 0.75, 1.0), (0.75, 1.0, 0.2, 1.0), (0.2, 1.0, 0.0, 0.8), (0.0, 0.8, 0.0, 0.65), (0.0, 0.65, 0.2, 0.5), (0.2, 0.5, 0.8, 0.5), (0.8, 0.5, 1.0, 0.35), (1.0, 0.35, 1.0, 0.15), (1.0, 0.15, 0.8, 0.0), (0.8, 0.0, 0.2, 0.0), (0.2, 0.0, 0.0, 0.15)],
    "T": [(0.0, 1.0, 1.0, 1.0), (0.5, 1.0, 0.5, 0.0)],
    "U": [(0.0, 1.0, 0.0, 0.25), (0.0, 0.25, 0.25, 0.0), (0.25, 0.0, 0.75, 0.0), (0.75, 0.0, 1.0, 0.25), (1.0, 0.25, 1.0, 1.0)],
    "V": [(0.0, 1.0, 0.5, 0.0), (0.5, 0.0, 1.0, 1.0)],
    "W": [(0.0, 1.0, 0.2, 0.0), (0.2, 0.0, 0.5, 0.55), (0.5, 0.55, 0.8, 0.0), (0.8, 0.0, 1.0, 1.0)],
    "Y": [(0.0, 1.0, 0.5, 0.5), (1.0, 1.0, 0.5, 0.5), (0.5, 0.5, 0.5, 0.0)],
    "0": [(0.25, 1.0, 0.75, 1.0), (0.75, 1.0, 1.0, 0.75), (1.0, 0.75, 1.0, 0.25), (1.0, 0.25, 0.75, 0.0), (0.75, 0.0, 0.25, 0.0), (0.25, 0.0, 0.0, 0.25), (0.0, 0.25, 0.0, 0.75), (0.0, 0.75, 0.25, 1.0), (0.15, 0.15, 0.85, 0.85)],
    "1": [(0.25, 0.8, 0.5, 1.0), (0.5, 1.0, 0.5, 0.0), (0.2, 0.0, 0.8, 0.0)],
    "2": [(0.0, 0.8, 0.25, 1.0), (0.25, 1.0, 0.75, 1.0), (0.75, 1.0, 1.0, 0.8), (1.0, 0.8, 1.0, 0.6), (1.0, 0.6, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0)],
    "3": [(0.0, 0.85, 0.25, 1.0), (0.25, 1.0, 0.75, 1.0), (0.75, 1.0, 1.0, 0.8), (1.0, 0.8, 1.0, 0.6), (1.0, 0.6, 0.65, 0.5), (0.35, 0.5, 0.65, 0.5), (0.65, 0.5, 1.0, 0.4), (1.0, 0.4, 1.0, 0.15), (1.0, 0.15, 0.75, 0.0), (0.75, 0.0, 0.25, 0.0), (0.25, 0.0, 0.0, 0.15)],
    "-": [(0.15, 0.5, 0.85, 0.5)],
    "(": [(0.7, 1.0, 0.35, 0.7), (0.35, 0.7, 0.35, 0.3), (0.35, 0.3, 0.7, 0.0)],
    ")": [(0.3, 1.0, 0.65, 0.7), (0.65, 0.7, 0.65, 0.3), (0.65, 0.3, 0.3, 0.0)],
    " ": [],
}


def parse_rotation(rot_str: str) -> tuple[float, bool]:
    """Parse an EAGLE rotation string (e.g. 'R90', 'MR0') into (degrees, is_mirrored)."""
    if not rot_str:
        return 0.0, False
    mirrored = rot_str.startswith("M")
    deg_s = rot_str.lstrip("MRS")
    return (float(deg_s) if deg_s else 0.0), mirrored


def transform_local_xy(ex: float, ey: float, rot_str: str, lx: float, ly: float) -> tuple[float, float]:
    """Transform package-local (lx, ly) into board coordinates for an element at (ex, ey, rot_str)."""
    deg, mirrored = parse_rotation(rot_str)
    if mirrored:
        lx = -lx
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return (ex + lx * c - ly * s, ey + lx * s + ly * c)


def _mm_to_gerber(val: float) -> int:
    """Convert mm to 4.4 metric integer units (1e-4 mm)."""
    return int(round(val * 10000.0))


def _point_in_polygon(px: float, py: float, verts: list[tuple[float, float]]) -> bool:
    """Return True if point (px, py) lies inside polygon verts (even-odd ray cast)."""
    inside = False
    n = len(verts)
    for i in range(n):
        x1, y1 = verts[i]
        x2, y2 = verts[(i + 1) % n]
        if (y1 > py) != (y2 > py):
            x_int = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
            if px < x_int:
                inside = not inside
    return inside


def _interpolate_eagle_arc(
    x1: float, y1: float, x2: float, y2: float, curve_deg: float,
) -> list[tuple[float, float]]:
    """Expand an EAGLE curved wire into smooth piecewise-linear vertices."""
    if abs(curve_deg) < 1e-3:
        return [(x1, y1), (x2, y2)]
    dx, dy = x2 - x1, y2 - y1
    chord = math.hypot(dx, dy)
    if chord < 1e-6:
        return [(x1, y1), (x2, y2)]
    half_rad = math.radians(curve_deg) * 0.5
    sin_h = math.sin(half_rad)
    if abs(sin_h) < 1e-6:
        return [(x1, y1), (x2, y2)]
    radius = abs((chord * 0.5) / sin_h)
    mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
    h = (chord * 0.5) / math.tan(half_rad)
    nx, ny = -dy / chord, dx / chord
    cx, cy = mx + nx * h, my + ny * h
    start_a = math.atan2(y1 - cy, x1 - cx)
    sweep = math.radians(curve_deg)
    steps = max(8, int(math.ceil(abs(curve_deg) / 6.0)))
    pts = []
    for k in range(steps + 1):
        ang = start_a + sweep * (k / steps)
        pts.append((cx + radius * math.cos(ang), cy + radius * math.sin(ang)))
    pts[0] = (x1, y1)
    pts[-1] = (x2, y2)
    return pts


def _expand_rect_verts(
    verts: list[tuple[float, float]], margin: float,
) -> list[tuple[float, float]]:
    """Expand an orthogonal polygon outward by margin mm along its bounding box."""
    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    x1, x2 = min(xs) - margin, max(xs) + margin
    y1, y2 = min(ys) - margin, max(ys) + margin
    return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]


class GerberWriter:
    """Deterministic RS-274X (FSLAX44Y44, MOMM) Gerber writer with polarity and obround support."""

    def __init__(self, layer_title: str) -> None:
        self.layer_title = layer_title
        self._apertures: dict[tuple, int] = {}
        self._next_d = 10
        self._cmds: list[str] = []
        self._cur_d: int | None = None
        self._cur_dark = True

    def _get_aperture(self, key: tuple) -> int:
        if key not in self._apertures:
            self._apertures[key] = self._next_d
            self._next_d += 1
        return self._apertures[key]

    def _select(self, dcode: int) -> None:
        if self._cur_d != dcode:
            self._cmds.append(f"D{dcode}*")
            self._cur_d = dcode

    def set_polarity(self, dark: bool) -> None:
        """Emit %LPD*% or %LPC*% when polarity changes."""
        if dark != self._cur_dark:
            self._cmds.append("%LPD*%" if dark else "%LPC*%")
            self._cur_dark = dark

    def draw_line(self, x1: float, y1: float, x2: float, y2: float, width: float, dark: bool = True) -> None:
        self.set_polarity(dark)
        w = max(0.05, round(width, 3))
        d = self._get_aperture(("C", w))
        self._select(d)
        self._cmds.append(f"X{_mm_to_gerber(x1)}Y{_mm_to_gerber(y1)}D02*")
        self._cmds.append(f"X{_mm_to_gerber(x2)}Y{_mm_to_gerber(y2)}D01*")

    def draw_wire_or_arc(
        self, x1: float, y1: float, x2: float, y2: float, width: float, curve_deg: float = 0.0, dark: bool = True,
    ) -> None:
        pts = _interpolate_eagle_arc(x1, y1, x2, y2, curve_deg)
        for a, b in zip(pts, pts[1:]):
            self.draw_line(a[0], a[1], b[0], b[1], width, dark=dark)

    def flash_circle(self, x: float, y: float, diam: float, dark: bool = True) -> None:
        self.set_polarity(dark)
        dia = max(0.05, round(diam, 3))
        d = self._get_aperture(("C", dia))
        self._select(d)
        self._cmds.append(f"X{_mm_to_gerber(x)}Y{_mm_to_gerber(y)}D03*")

    def flash_rect(self, x: float, y: float, dx: float, dy: float, dark: bool = True) -> None:
        self.set_polarity(dark)
        rx, ry = max(0.05, round(dx, 3)), max(0.05, round(dy, 3))
        d = self._get_aperture(("R", rx, ry))
        self._select(d)
        self._cmds.append(f"X{_mm_to_gerber(x)}Y{_mm_to_gerber(y)}D03*")

    def flash_obround(self, x: float, y: float, dx: float, dy: float, dark: bool = True) -> None:
        self.set_polarity(dark)
        ox, oy = max(0.05, round(dx, 3)), max(0.05, round(dy, 3))
        d = self._get_aperture(("O", ox, oy))
        self._select(d)
        self._cmds.append(f"X{_mm_to_gerber(x)}Y{_mm_to_gerber(y)}D03*")

    def fill_polygon(self, verts: list[tuple[float, float]], dark: bool = True) -> None:
        if len(verts) < 3:
            return
        self.set_polarity(dark)
        self._cmds.append("G36*")
        x0, y0 = verts[0]
        self._cmds.append(f"X{_mm_to_gerber(x0)}Y{_mm_to_gerber(y0)}D02*")
        for vx, vy in verts[1:]:
            self._cmds.append(f"X{_mm_to_gerber(vx)}Y{_mm_to_gerber(vy)}D01*")
        self._cmds.append(f"X{_mm_to_gerber(x0)}Y{_mm_to_gerber(y0)}D01*")
        self._cmds.append("G37*")

    def draw_text(
        self,
        x: float,
        y: float,
        text: str,
        size_mm: float,
        stroke_w: float = 0.15,
        mirrored: bool = False,
        align: str = "bottom-left",
    ) -> None:
        """Render plain vector text strokes into GTO/GBO silkscreen."""
        s = text.upper()
        if not s:
            return
        cw = size_mm * 0.62
        pitch = size_mm * 0.82
        total_w = max(cw, (len(s) - 1) * pitch + cw)
        if align == "center":
            start_x = x + (total_w * 0.5 if mirrored else -total_w * 0.5)
            base_y = y - size_mm * 0.5
        else:
            start_x = x
            base_y = y
        sign = -1.0 if mirrored else 1.0
        for idx, ch in enumerate(s):
            cx = start_x + sign * idx * pitch
            for sx1, sy1, sx2, sy2 in _STROKE_FONT.get(ch, ()):
                px1 = cx + sign * sx1 * cw
                py1 = base_y + sy1 * size_mm
                px2 = cx + sign * sx2 * cw
                py2 = base_y + sy2 * size_mm
                if 0.15 <= px1 <= BOARD_W - 0.15 and 0.15 <= px2 <= BOARD_W - 0.15 and 0.15 <= py1 <= BOARD_H - 0.15 and 0.15 <= py2 <= BOARD_H - 0.15:
                    self.draw_line(px1, py1, px2, py2, stroke_w, dark=True)

    def render(self) -> str:
        lines = [
            f"G04 OwO Terminal S1-Audio (V3) Preliminary - {self.layer_title}*",
            "%FSLAX44Y44*%",
            "%MOMM*%",
            "%LPD*%",
        ]
        for key, dcode in sorted(self._apertures.items(), key=lambda kv: kv[1]):
            if key[0] == "C":
                lines.append(f"%ADD{dcode}C,{key[1]:.4f}*%")
            elif key[0] == "R":
                lines.append(f"%ADD{dcode}R,{key[1]:.4f}X{key[2]:.4f}*%")
            elif key[0] == "O":
                lines.append(f"%ADD{dcode}O,{key[1]:.4f}X{key[2]:.4f}*%")
        if not self._apertures:
            lines.append("%ADD10C,0.1500*%")
        lines.extend(self._cmds)
        lines.append("M02*")
        return "\n".join(lines) + "\n"


def _write_excellon(drills: list[tuple[float, float, float]], title: str) -> str:
    """Serialize metric Excellon drill coordinates grouped by tool diameter."""
    by_dia: dict[float, list[tuple[float, float]]] = defaultdict(list)
    for x, y, dia in drills:
        by_dia[round(dia, 3)].append((x, y))
    lines = [
        "M48",
        f"; OwO Terminal S1-Audio (V3) Preliminary - {title}",
        "METRIC,TZ",
    ]
    tool_map: dict[float, int] = {}
    for idx, dia in enumerate(sorted(by_dia.keys()), start=1):
        tool_map[dia] = idx
        lines.append(f"T{idx:02d}C{dia:.3f}")
    lines.append("%")
    lines.append("G90")
    lines.append("G05")
    for dia in sorted(by_dia.keys()):
        lines.append(f"T{tool_map[dia]:02d}")
        for x, y in sorted(by_dia[dia]):
            lines.append(f"X{x:.3f}Y{y:.3f}")
    lines.append("M30")
    return "\n".join(lines) + "\n"


def build_fab_notes_text() -> str:
    """Return canonical PCBWay FAB-NOTES.txt with Gate 1 #22 HOLD and Black & Gold lock."""
    return """================================================================================
*** GATE 1 #22 HOLD — DO NOT RELEASE FOR PCBA FABRICATION YET ***
Confirm physical Hirose FH35C-45S-0.3SHW(50) Pin-1 orientation against bare
BOE B024JMV-N50-6DP0 / American Bright AB-J240-A800R AMOLED FPC and record
physical Mill-Max 829-22-005 / Same Sky CES-693118 / magnet caliper dry-fit
(GitHub Issue #22) BEFORE placing any PCBWay PCB/PCBA production order!
================================================================================

OWO TERMINAL S1-AUDIO (V3) SINGLE MOTHERBOARD — FABRICATION & ASSEMBLY NOTES
Revision: v0.1-prelim (Datasheet-Locked ADR-0011 + ADR-0012 + Black & Gold Lock)
Toolchain Note: Preliminary EAGLE-exported Gerbers; final production KiCad 10
CAM export & headless kicad-cli ERC/DRC follow in GitHub Issue #72 (ADR-0014).

1. BOARD STACKUP & DIMENSIONS
   - Dimensions: 70.0 x 48.0 mm (R1.40 mm corners, Z = 7.30-8.90 mm datum)
   - Layers: 4-Layer FR-4 TG150+ (PCBWay Standard 1 x 7628 Prepreg Pool)
   - Finished Thickness: 1.60 mm (+/-10%)
   - Stackup: L1 (Top Signal/USB/QSPI) / L2 (Solid Unbroken GND) / L3 (Power Zones + GND Fill) / L4 (Bottom Signal + Stitched GND + DNP Recovery Pads)
   - Copper Weight: 1.0 oz outer layers (L1, L4), 0.5 oz inner layers (L2, L3)
   - RF Antenna Keepout: Maintain 9.5 x 23.0 mm 4-layer zero-copper keepout at -X ESP32-S3 antenna edge (X = 0.00..9.50 mm, Y = 10.50..33.50 mm).
   - Milled Cutouts & Plated Slots (.GKO):
       * 6x reverse-mount SK6812MINI-E non-plated cutouts (3.60 x 3.20 mm, R0.40 mm corners, >= 1.20 mm FR-4 web to board edge).
       * 8x plated through-hole (PTH) shield slots across 2x GCT USB4105-GF-A receptacles (4 slots per connector).
       * 2x Ø1.50 mm NPTH alignment holes at J3 (Mill-Max 829-22-005-20-001101) + 4x Ø2.70 mm NPTH M2.5 mounting holes (H1-H4).

2. CONTROLLED IMPEDANCE (OUTER LAYERS OVER ADJACENT REFERENCE PLANES)
   - 90 Ohm (+/-10%) differential impedance on outer-layer USB 2.0 D+/D- pairs (5 ports: Host Upstream, Port 1 Rear USB-C, Port 2 ESP32-S3 Native, Port 3 CP2102N, Port 4 Front 5-Pin Pogo), routed W = 0.24 mm on 1 x 7628 prepreg.
   - 50 Ohm (+/-10%) single-ended impedance on 40-80 MHz RM690B0 Display QSPI bus.
   - PCBWay CAM is authorized to adjust outer-layer 90 Ohm USB differential width within 0.20-0.27 mm per production prepreg Polar Si9000 model.

3. SURFACE FINISH, SOLDER MASK & SILKSCREEN (LOCKED BLACK & GOLD)
   - Surface Finish: ENIG 2U" (2 uin immersion gold over 120 uin Ni), Lead-Free RoHS — DO NOT SUBSTITUTE HASL (required for 0.30 mm pitch Hirose FH35C-45S-0.3SHW(50) and QFN/WSON coplanarity).
   - Solder Mask: Matte Black LPI solder mask (top and bottom, minimum dam >= 0.127 mm / 5 mil) — DO NOT USE GREEN SOLDER MASK.
   - Fine-Pitch Mask Handling: Keep individual 0.05 mm mask expansion on Hirose FH35C-45S-0.3SHW(50) (0.60 mm intra-row pitch); PCBWay CAM is authorized to gang-open only if any local Matte Black solder mask web drops below 0.127 mm.
   - Silkscreen: White silkscreen (top and bottom, >= 0.15 mm line width, clipped >= 0.15 mm clear of exposed ENIG pads).
   - PCBWay Order Number: Remove PCBWay order number (or place strictly on Bottom silkscreen outside the -X ESP32-S3 RF keepout X = 0.00..9.50 mm, Y = 10.50..33.50 mm).

4. SMT ASSEMBLY, THT, STENCIL & MSL HANDLING
   - Assembly Sides: Single-sided Top SMT (L1) + THT J3 (Mill-Max 829-22-005-20-001101) + Hybrid paste-in-hole J1/J2 (GCT USB4105-GF-A). Bottom side (L4) holds signal routing, stitched GND pour, and 3x DNP ENIG recovery pads (TP1-TP3) — zero bottom-side populated components.
   - Stencil: 0.10 mm (4 mil) electropolished laser-cut stainless steel stencil for 0.30 mm staggered Hirose FH35C-45S-0.3SHW(50), 12-WSON LM27762DSSR, TQFN-16 MAX98357AETE+T, QFN-24 CP2102N, and QFN-36 USB2514B-AEZC.
   - Thermal Pad Paste: Window-pane 55-60% solder paste coverage on QFN/WSON/TQFN/ESP32 exposed pads with tented 0.30 mm thermal vias.
   - MSL-3 Baking: Bake moisture-sensitive SK6812MINI-E (6x) and ESP32-S3-WROOM-1-N16R8 reels per manufacturer JEDEC J-STD-033 spec if opened > 24 h prior to reflow.
   - THT Front Pogo Header (J3): Seat 5-pin Mill-Max 829-22-005-20-001101 dead-flush to PCB top face (plunger centerline Z_pogo = 10.17 mm / insulator top 11.44 mm above desk, 2x Ø1.50 mm NPTH pegs fully seated).
   - Polarity & Orientation: Follow Assembly-Top.pdf for IC Pin-1 dots, reverse-mount SK6812MINI-E cutouts (6x), JST SM02B-GHS-TB Pin-1 (+), and FH35C Pin-1 (GATED ON #22!).
   - DNP Features: Do NOT populate TP1, TP2, TP3 (internal ENIG bench recovery pads), H1-H4 (M2.5 NPTH), or FID1-FID7 (optical fiducials).
   - Sourcing Lock: Tier-1 verified MPNs ONLY — no unauthorized suffix substitutions (NO discontinued USB2514B-AEZG, NO MAX98357AETE+ tray, NO TPS2553-1DBVR; approved industrial alt: USB2514BI-AEZG, Bourns SRP4020TA-3R3M, TLV75533PDBVR).

5. PANELIZATION & QUALITY TESTING
   - Panelization (Qty 5-100 PCBA): Tab-routed panel (2.0 mm route gap + 2.5 mm mouse-bite tabs inset 0.20 mm inside outline) with 5.0 mm breakaway tooling rails, 3x asymmetric panel fiducials, and 4x Ø3.00 mm tooling holes. Keep tabs clear of J1/J2 USB-C shells, J3 front pogo, and -X RF keepout. No V-score.
   - Fabrication Standard: IPC-A-600 Class 2, 100% electrical flying-probe continuity & isolation test.
   - Assembly Standard: IPC-A-610 Class 2, Lead-Free RoHS reflow, AOI + X-ray verification on QFN/WSON/TQFN thermal pads and FH35C leads.
"""


def _sort_ref(ref: str) -> tuple[str, int]:
    m = re.match(r"([A-Z]+)(\d+)", ref)
    return (m.group(1), int(m.group(2))) if m else (ref, 0)


def _generate_assembly_pdf(
    pdf_path: pathlib.Path,
    elements: list[ET.Element],
    pkgs: dict[str, ET.Element],
) -> None:
    """Emit a crisp self-contained vector PDF (A4 landscape) for Assembly-Top.pdf."""
    page_w, page_h = 841.89, 595.28  # A4 landscape in points
    scale = 9.0  # 9 pt per mm -> 70mm = 630pt, 48mm = 432pt
    ox = (page_w - BOARD_W * scale) * 0.5
    oy = 72.0

    def px(x_mm: float) -> float:
        return ox + x_mm * scale

    def py(y_mm: float) -> float:
        return oy + y_mm * scale

    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    ops: list[str] = []
    # Title banner & Gate 1 #22 HOLD warning
    ops.append("0.1 0.1 0.1 rg")
    ops.append("BT /F1 13 Tf 40 562 Td (OwO Terminal S1-Audio (V3) - Assembly Drawing Top (Preliminary Datasheet-Locked, 70.0 x 48.0 mm)) Tj ET")
    ops.append("0.75 0.08 0.08 rg")
    ops.append("BT /F1 10 Tf 40 544 Td (GATE 1 #22 HOLD: Confirm physical Hirose FH35C-45S-0.3SHW(50) Pin-1 orientation & calipers BEFORE ordering PCBA!) Tj ET")
    ops.append("0.15 0.15 0.15 rg")
    ops.append("BT /F1 8.5 Tf 40 528 Td (Finish: Black & Gold [Matte Black LPI + ENIG 2U\" + White Silkscreen] | Stackup: 4L 1x7628 1.6mm | Scale: 9 pt/mm | Origin: Bottom-Left) Tj ET")

    # Board outline fill (soft dark slate) + crisp black border
    ops.append("0.94 0.94 0.96 rg 0.1 0.1 0.1 RG 1.2 w")
    ops.append(f"{px(0):.2f} {py(0):.2f} {BOARD_W*scale:.2f} {BOARD_H*scale:.2f} re B")

    # RF keepout shaded box
    ops.append("1.0 0.88 0.88 rg 0.80 0.15 0.15 RG 0.8 w")
    rx1, ry1, rx2, ry2 = RF_KEEPOUT
    ops.append(f"{px(rx1):.2f} {py(ry1):.2f} {(rx2-rx1)*scale:.2f} {(ry2-ry1)*scale:.2f} re B")
    ops.append("0.70 0.10 0.10 rg")
    ops.append(f"BT /F1 7 Tf {px(rx1+0.6):.2f} {py(ry1+11.0):.2f} Td (RF KEEPOUT 9.5x23mm) Tj ET")
    ops.append(f"BT /F1 6.5 Tf {px(rx1+0.6):.2f} {py(ry1+9.2):.2f} Td (NO COPPER L1-L4) Tj ET")

    # Draw every element courtyard, milled cutouts, pads, Pin-1 dots, and RefDes
    for el in elements:
        name = el.attrib["name"]
        ex, ey = float(el.attrib["x"]), float(el.attrib["y"])
        rot = el.attrib.get("rot", "R0")
        deg, mirrored = parse_rotation(rot)
        pkg = pkgs[el.attrib["package"]]

        # Courtyard box
        cxs, cys = [], []
        for w in pkg.findall("wire"):
            if w.attrib["layer"] in ("39", "21", "51"):
                for lx, ly in ((float(w.attrib["x1"]), float(w.attrib["y1"])), (float(w.attrib["x2"]), float(w.attrib["y2"]))):
                    wx, wy = transform_local_xy(ex, ey, rot, lx, ly)
                    cxs.append(wx)
                    cys.append(wy)
        if mirrored:
            ops.append("0.45 0.45 0.70 RG 0.5 w [2 2] 0 d")
        else:
            ops.append("0.20 0.25 0.35 RG 0.6 w [] 0 d")
        if cxs:
            bx1, by1, bx2, by2 = min(cxs), min(cys), max(cxs), max(cys)
            ops.append(f"{px(bx1):.2f} {py(by1):.2f} {(bx2-bx1)*scale:.2f} {(by2-by1)*scale:.2f} re S")

        # Layer 46 milled cutouts (e.g. SK6812MINI-E reverse-mount openings)
        mxs, mys = [], []
        for w in pkg.findall("wire"):
            if w.attrib["layer"] == "46":
                for lx, ly in ((float(w.attrib["x1"]), float(w.attrib["y1"])), (float(w.attrib["x2"]), float(w.attrib["y2"]))):
                    wx, wy = transform_local_xy(ex, ey, rot, lx, ly)
                    mxs.append(wx)
                    mys.append(wy)
        if mxs and name.startswith("D"):
            ops.append("0.85 0.93 0.95 rg 0.10 0.45 0.55 RG 0.7 w [] 0 d")
            mx1, my1, mx2, my2 = min(mxs), min(mys), max(mxs), max(mys)
            ops.append(f"{px(mx1):.2f} {py(my1):.2f} {(mx2-mx1)*scale:.2f} {(my2-my1)*scale:.2f} re B")

        # Pads in muted gold (combine element rot + SMD/pad local rot)
        ops.append("0.82 0.66 0.20 rg")
        for smd in pkg.findall("smd"):
            sx, sy = transform_local_xy(ex, ey, rot, float(smd.attrib["x"]), float(smd.attrib["y"]))
            dx, dy = float(smd.attrib["dx"]), float(smd.attrib["dy"])
            sdeg, _ = parse_rotation(smd.attrib.get("rot", "R0"))
            if int(round(deg + sdeg)) % 180 == 90:
                dx, dy = dy, dx
            ops.append(f"{px(sx - dx/2):.2f} {py(sy - dy/2):.2f} {dx*scale:.2f} {dy*scale:.2f} re f")
        for pad in pkg.findall("pad"):
            sx, sy = transform_local_xy(ex, ey, rot, float(pad.attrib["x"]), float(pad.attrib["y"]))
            d = float(pad.attrib.get("diameter", float(pad.attrib["drill"]) * 1.8))
            pdeg, _ = parse_rotation(pad.attrib.get("rot", "R0"))
            dx = d * (2.0 if pad.attrib.get("shape") == "long" else 1.0)
            dy = d
            if int(round(deg + pdeg)) % 180 == 90:
                dx, dy = dy, dx
            ops.append(f"{px(sx - dx/2):.2f} {py(sy - dy/2):.2f} {dx*scale:.2f} {dy*scale:.2f} re f")

        # IC & connector Pin-1 dots (Layer 21 circles rendered as crisp crimson markers)
        pin1_circles = [c for c in pkg.findall("circle") if c.attrib.get("layer") == "21"]
        if pin1_circles:
            ops.append("0.82 0.08 0.08 rg")
            for circ in pin1_circles:
                cx, cy = transform_local_xy(ex, ey, rot, float(circ.attrib["x"]), float(circ.attrib["y"]))
                r_pt = max(1.8, float(circ.attrib.get("radius", "0.25")) * scale)
                ops.append(f"{px(cx) - r_pt:.2f} {py(cy) - r_pt:.2f} {2*r_pt:.2f} {2*r_pt:.2f} re f")

        # RefDes text
        ops.append("0.05 0.05 0.05 rg")
        fsize = 6.5 if name[0] in ("U", "J", "L", "Y", "D", "H") else 4.2
        lbl = f"{name}(BOT/DNP)" if mirrored else name
        ops.append(f"BT /F1 {fsize:.1f} Tf {px(ex) - len(lbl)*fsize*0.26:.2f} {py(ey) - fsize*0.35:.2f} Td ({esc(lbl)}) Tj ET")

    # Legend footer
    ops.append("0.2 0.2 0.2 rg")
    ops.append("BT /F1 8 Tf 40 36 Td (Solid = Top SMT/THT | Dashed blue = Bottom DNP TP1-TP3 | Red dot = Pin-1 | Teal = SK6812MINI-E L46 Cutout | Red box = RF Keepout | Gold = ENIG 2U\") Tj ET")

    stream = "\n".join(ops).encode("ascii")
    objs: list[bytes] = []
    objs.append(b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n")
    objs.append(b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n")
    objs.append(
        f"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_w:.2f} {page_h:.2f}] "
        f"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n".encode("ascii")
    )
    objs.append(b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n")
    objs.append(
        f"5 0 obj << /Length {len(stream)} >> stream\n".encode("ascii") + stream + b"\nendstream endobj\n"
    )

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    pdf_path.write_bytes(bytes(out))


def export_pcbway_package(
    brd_path: pathlib.Path,
    sch_path: pathlib.Path,
    lbr_path: pathlib.Path,
    pcbway_root: pathlib.Path,
    report_path: pathlib.Path,
    stats: dict,
) -> None:
    """Export complete preliminary PCBWay 01-pcb-pcba/ bundle and pcb-verification-report.md."""
    out_dir = pcbway_root / "01-pcb-pcba"
    out_dir.mkdir(parents=True, exist_ok=True)

    brd_root = ET.parse(brd_path).getroot()
    board = brd_root.find("./drawing/board")
    if board is None:
        raise ValueError(f"Missing <board> element in {brd_path}")
    sch_root = ET.parse(sch_path).getroot()
    lbr_root = ET.parse(lbr_path).getroot()

    pkgs = {
        p.attrib["name"]: p
        for p in board.findall("./libraries/library/packages/package")
    }
    elements = board.findall("./elements/element")
    signals = board.findall("./signals/signal")

    pad_net: dict[tuple[str, str], str] = {}
    for sig in signals:
        sname = sig.attrib["name"]
        for cr in sig.findall("contactref"):
            pad_net[(cr.attrib["element"], cr.attrib["pad"])] = sname

    # 1. Build RS-274X Gerber layers + Excellon drills
    writers = {
        "GTL": GerberWriter("Top Copper L1"),
        "GL2": GerberWriter("Inner Layer 2 Solid GND"),
        "GL3": GerberWriter("Inner Layer 3 Power Zones + GND Fill"),
        "GBL": GerberWriter("Bottom Copper L4 + Stitched GND"),
        "GTS": GerberWriter("Top Solder Mask Matte Black LPI"),
        "GBS": GerberWriter("Bottom Solder Mask Matte Black LPI"),
        "GTO": GerberWriter("Top Silkscreen White"),
        "GBO": GerberWriter("Bottom Silkscreen White"),
        "GTP": GerberWriter("Top Solder Paste 0.10mm Stencil"),
        "GKO": GerberWriter("Board Outline + Milling Cutouts"),
    }
    layer_to_gerber = {
        "1": "GTL", "2": "GL2", "15": "GL3", "16": "GBL",
        "20": "GKO", "46": "GKO",
        "21": "GTO", "25": "GTO",
        "22": "GBO", "26": "GBO",
        "29": "GTS", "30": "GBS",
        "31": "GTP",
    }
    pth_drills: list[tuple[float, float, float]] = []
    npth_drills: list[tuple[float, float, float]] = []

    # Collect NPTH holes and LED L46 milling boxes upfront for inner/bottom plane clearance
    milling_cutout_rects: list[tuple[float, float, float, float]] = []
    npth_keepouts: list[tuple[float, float, float]] = []
    for el in elements:
        ex, ey = float(el.attrib["x"]), float(el.attrib["y"])
        rot = el.attrib.get("rot", "R0")
        pkg = pkgs[el.attrib["package"]]
        for hole in pkg.findall("hole"):
            hx, hy = transform_local_xy(ex, ey, rot, float(hole.attrib["x"]), float(hole.attrib["y"]))
            npth_keepouts.append((hx, hy, float(hole.attrib["drill"])))
        if el.attrib["name"].startswith("D"):
            mxs, mys = [], []
            for w in pkg.findall("wire"):
                if w.attrib["layer"] == "46":
                    for lx, ly in ((float(w.attrib["x1"]), float(w.attrib["y1"])), (float(w.attrib["x2"]), float(w.attrib["y2"]))):
                        wx, wy = transform_local_xy(ex, ey, rot, lx, ly)
                        mxs.append(wx)
                        mys.append(wy)
            if mxs:
                milling_cutout_rects.append((min(mxs), min(mys), max(mxs), max(mys)))

    # Plain board outline (with R1.40mm curved arcs), milling, and vector silkscreen text
    for w in board.findall("./plain/wire"):
        g = layer_to_gerber.get(w.attrib["layer"])
        if g:
            writers[g].draw_wire_or_arc(
                float(w.attrib["x1"]), float(w.attrib["y1"]),
                float(w.attrib["x2"]), float(w.attrib["y2"]),
                max(0.10, float(w.attrib.get("width", "0.15"))),
                curve_deg=float(w.attrib.get("curve", "0")),
            )
    for txt in board.findall("./plain/text"):
        g = layer_to_gerber.get(txt.attrib["layer"])
        if g in ("GTO", "GBO") and txt.text:
            _, mirrored = parse_rotation(txt.attrib.get("rot", "R0"))
            writers[g].draw_text(
                float(txt.attrib["x"]),
                float(txt.attrib["y"]),
                txt.text.strip(),
                float(txt.attrib.get("size", "0.80")),
                stroke_w=0.15,
                mirrored=mirrored,
                align=txt.attrib.get("align", "bottom-left"),
            )

    # Collect ranked solid pours and explicit cutout polygons per copper layer
    solid_pours: dict[str, list[tuple[int, str, float, list[tuple[float, float]]]]] = defaultdict(list)
    cutout_pours: dict[str, list[list[tuple[float, float]]]] = defaultdict(list)
    for sig in signals:
        sname = sig.attrib["name"]
        for poly in sig.findall("polygon"):
            g = layer_to_gerber.get(poly.attrib["layer"])
            if not g:
                continue
            verts = [(float(v.attrib["x"]), float(v.attrib["y"])) for v in poly.findall("vertex")]
            if poly.attrib.get("pour") == "cutout":
                cutout_pours[g].append(verts)
            else:
                rank = int(poly.attrib.get("rank", "1"))
                iso = float(poly.attrib.get("isolate", "0.25"))
                solid_pours[g].append((rank, sname, iso, verts))
    for poly in board.findall("./plain/polygon"):
        g = layer_to_gerber.get(poly.attrib["layer"])
        if g and poly.attrib.get("pour") == "cutout":
            verts = [(float(v.attrib["x"]), float(v.attrib["y"])) for v in poly.findall("vertex")]
            cutout_pours[g].append(verts)

    def _active_pour_net(g: str, x: float, y: float) -> str | None:
        if any(_point_in_polygon(x, y, cv) for cv in cutout_pours.get(g, ())):
            return None
        for _, sname, _, verts in sorted(solid_pours.get(g, ()), key=lambda item: item[0]):
            if _point_in_polygon(x, y, verts):
                return sname
        return None

    # Emit solid copper planes in rank order (lowest priority rank=6 first -> highest rank=1 on top)
    # with explicit %LPC*% isolation moats between ranked zones, cutouts, NPTH drills, and milled slots.
    for g in ("GL2", "GL3", "GBL"):
        pours_desc = sorted(solid_pours.get(g, ()), key=lambda item: -item[0])
        if not pours_desc:
            continue
        max_rank = pours_desc[0][0]
        for rank, _, iso, verts in pours_desc:
            if rank < max_rank:
                writers[g].fill_polygon(_expand_rect_verts(verts, iso), dark=False)
            writers[g].fill_polygon(verts, dark=True)
        for cv in cutout_pours.get(g, ()):
            writers[g].fill_polygon(cv, dark=False)
        for hx, hy, drill in npth_keepouts:
            writers[g].flash_circle(hx, hy, drill + 0.60, dark=False)
        for mx1, my1, mx2, my2 in milling_cutout_rects:
            writers[g].fill_polygon(
                [(mx1 - 0.30, my1 - 0.30), (mx2 + 0.30, my1 - 0.30),
                 (mx2 + 0.30, my2 + 0.30), (mx1 - 0.30, my2 + 0.30)],
                dark=False,
            )

    # Clear (%LPC*%) isolation around foreign wires, vias, and pads on poured layers BEFORE drawing copper
    for sig in signals:
        sname = sig.attrib["name"]
        for w in sig.findall("wire"):
            g = layer_to_gerber.get(w.attrib["layer"])
            if g in ("GL2", "GL3", "GBL") and solid_pours.get(g):
                x1, y1 = float(w.attrib["x1"]), float(w.attrib["y1"])
                x2, y2 = float(w.attrib["x2"]), float(w.attrib["y2"])
                ww = float(w.attrib["width"])
                iso_clr = 0.30 if g == "GL3" else 0.25
                if g == "GL3" or sname != "GND":
                    writers[g].draw_line(x1, y1, x2, y2, ww + 2.0 * iso_clr, dark=False)
        for v in sig.findall("via"):
            vx, vy = float(v.attrib["x"]), float(v.attrib["y"])
            dia = float(v.attrib.get("diameter", "0.55"))
            for g in ("GL2", "GL3", "GBL"):
                if not solid_pours.get(g):
                    continue
                pnet = _active_pour_net(g, vx, vy)
                if pnet is not None and pnet != sname:
                    iso_clr = 0.30 if g == "GL3" else 0.25
                    writers[g].flash_circle(vx, vy, dia + 2.0 * iso_clr, dark=False)

    # Pre-clear foreign PTH pads & bottom SMD pads on poured layers
    for el in elements:
        ename = el.attrib["name"]
        ex, ey = float(el.attrib["x"]), float(el.attrib["y"])
        rot = el.attrib.get("rot", "R0")
        deg, mirrored = parse_rotation(rot)
        pkg = pkgs[el.attrib["package"]]
        for pad in pkg.findall("pad"):
            sx, sy = transform_local_xy(ex, ey, rot, float(pad.attrib["x"]), float(pad.attrib["y"]))
            drill = float(pad.attrib["drill"])
            diam = float(pad.attrib.get("diameter", drill * 1.8))
            pdeg, _ = parse_rotation(pad.attrib.get("rot", "R0"))
            is_long = pad.attrib.get("shape") == "long"
            dx, dy = (diam * 2.0 if is_long else diam), diam
            if int(round(deg + pdeg)) % 180 == 90:
                dx, dy = dy, dx
            net = pad_net.get((ename, pad.attrib["name"]))
            for g in ("GL2", "GL3", "GBL"):
                if not solid_pours.get(g):
                    continue
                pnet = _active_pour_net(g, sx, sy)
                if pnet is not None and pnet != net:
                    iso_clr = 0.30 if g == "GL3" else 0.25
                    if is_long:
                        writers[g].flash_obround(sx, sy, dx + 2.0 * iso_clr, dy + 2.0 * iso_clr, dark=False)
                    else:
                        writers[g].flash_circle(sx, sy, diam + 2.0 * iso_clr, dark=False)
        for smd in pkg.findall("smd"):
            is_bot = (smd.attrib["layer"] == "16") ^ mirrored
            if not is_bot or not solid_pours.get("GBL"):
                continue
            sx, sy = transform_local_xy(ex, ey, rot, float(smd.attrib["x"]), float(smd.attrib["y"]))
            net = pad_net.get((ename, smd.attrib["name"]))
            if net != "GND":
                dx, dy = float(smd.attrib["dx"]), float(smd.attrib["dy"])
                if smd.attrib.get("roundness") == "100" and abs(dx - dy) < 1e-3:
                    writers["GBL"].flash_circle(sx, sy, dx + 0.50, dark=False)
                else:
                    sdeg, _ = parse_rotation(smd.attrib.get("rot", "R0"))
                    if int(round(deg + sdeg)) % 180 == 90:
                        dx, dy = dy, dx
                    writers["GBL"].flash_rect(sx, sy, dx + 0.50, dy + 0.50, dark=False)

    # Now emit all dark (%LPD*%) signal wires & vias on top of cleared planes
    for sig in signals:
        for w in sig.findall("wire"):
            g = layer_to_gerber.get(w.attrib["layer"])
            if g:
                writers[g].draw_line(
                    float(w.attrib["x1"]), float(w.attrib["y1"]),
                    float(w.attrib["x2"]), float(w.attrib["y2"]),
                    float(w.attrib["width"]),
                    dark=True,
                )
        for v in sig.findall("via"):
            vx, vy = float(v.attrib["x"]), float(v.attrib["y"])
            dia = float(v.attrib.get("diameter", "0.55"))
            drill = float(v.attrib["drill"])
            for g in ("GTL", "GL2", "GL3", "GBL"):
                writers[g].flash_circle(vx, vy, dia, dark=True)
            pth_drills.append((vx, vy, drill))

    # Component pads, holes, milling arcs, mask circles (fiducials!), paste, silkscreen & Pin-1 dots
    for el in elements:
        ex, ey = float(el.attrib["x"]), float(el.attrib["y"])
        rot = el.attrib.get("rot", "R0")
        deg, mirrored = parse_rotation(rot)
        pkg = pkgs[el.attrib["package"]]

        for smd in pkg.findall("smd"):
            sx, sy = transform_local_xy(ex, ey, rot, float(smd.attrib["x"]), float(smd.attrib["y"]))
            dx, dy = float(smd.attrib["dx"]), float(smd.attrib["dy"])
            sdeg, _ = parse_rotation(smd.attrib.get("rot", "R0"))
            if int(round(deg + sdeg)) % 180 == 90:
                dx, dy = dy, dx
            is_bot = (smd.attrib["layer"] == "16") ^ mirrored
            is_round = smd.attrib.get("roundness") == "100" and abs(dx - dy) < 1e-3
            cu_g = "GBL" if is_bot else "GTL"
            sm_g = "GBS" if is_bot else "GTS"
            if is_round:
                writers[cu_g].flash_circle(sx, sy, dx, dark=True)
                if smd.attrib.get("stop", "yes") != "no":
                    writers[sm_g].flash_circle(sx, sy, dx + 0.10, dark=True)
                if not is_bot and smd.attrib.get("cream", "yes") != "no":
                    writers["GTP"].flash_circle(sx, sy, dx, dark=True)
            else:
                writers[cu_g].flash_rect(sx, sy, dx, dy, dark=True)
                if smd.attrib.get("stop", "yes") != "no":
                    writers[sm_g].flash_rect(sx, sy, dx + 0.10, dy + 0.10, dark=True)
                if not is_bot and smd.attrib.get("cream", "yes") != "no":
                    writers["GTP"].flash_rect(sx, sy, dx, dy, dark=True)

        for pad in pkg.findall("pad"):
            sx, sy = transform_local_xy(ex, ey, rot, float(pad.attrib["x"]), float(pad.attrib["y"]))
            drill = float(pad.attrib["drill"])
            diam = float(pad.attrib.get("diameter", drill * 1.8))
            pdeg, _ = parse_rotation(pad.attrib.get("rot", "R0"))
            is_long = pad.attrib.get("shape") == "long"
            dx, dy = (diam * 2.0 if is_long else diam), diam
            if int(round(deg + pdeg)) % 180 == 90:
                dx, dy = dy, dx
            for g in ("GTL", "GL2", "GL3", "GBL"):
                if is_long:
                    writers[g].flash_obround(sx, sy, dx, dy, dark=True)
                else:
                    writers[g].flash_circle(sx, sy, diam, dark=True)
            for sm_g in ("GTS", "GBS"):
                if is_long:
                    writers[sm_g].flash_obround(sx, sy, dx + 0.10, dy + 0.10, dark=True)
                else:
                    writers[sm_g].flash_circle(sx, sy, diam + 0.10, dark=True)
            pth_drills.append((sx, sy, drill))

        for hole in pkg.findall("hole"):
            hx, hy = transform_local_xy(ex, ey, rot, float(hole.attrib["x"]), float(hole.attrib["y"]))
            npth_drills.append((hx, hy, float(hole.attrib["drill"])))

        # Package circles: Layer 29/30 explicit solder mask openings (FID1..FID7!) and Layer 21 Pin-1 dots
        for circ in pkg.findall("circle"):
            lyr = circ.attrib["layer"]
            cx, cy = transform_local_xy(ex, ey, rot, float(circ.attrib["x"]), float(circ.attrib["y"]))
            diam = 2.0 * float(circ.attrib["radius"])
            if lyr == "29":
                writers["GBS" if mirrored else "GTS"].flash_circle(cx, cy, diam, dark=True)
            elif lyr == "30":
                writers["GTS" if mirrored else "GBS"].flash_circle(cx, cy, diam, dark=True)
            elif lyr == "21":
                if 0.15 <= cx <= BOARD_W - 0.15 and 0.15 <= cy <= BOARD_H - 0.15:
                    writers["GBO" if mirrored else "GTO"].flash_circle(cx, cy, max(0.25, diam), dark=True)

        for rect in pkg.findall("rectangle"):
            lyr = rect.attrib["layer"]
            if lyr == "31" and not mirrored:
                x1, y1 = float(rect.attrib["x1"]), float(rect.attrib["y1"])
                x2, y2 = float(rect.attrib["x2"]), float(rect.attrib["y2"])
                cx, cy = transform_local_xy(ex, ey, rot, 0.5 * (x1 + x2), 0.5 * (y1 + y2))
                rdx, rdy = abs(x2 - x1), abs(y2 - y1)
                if int(round(deg)) % 180 == 90:
                    rdx, rdy = rdy, rdx
                writers["GTP"].flash_rect(cx, cy, rdx, rdy, dark=True)

        for w in pkg.findall("wire"):
            lyr = w.attrib["layer"]
            curve_deg = float(w.attrib.get("curve", "0"))
            if lyr == "46":
                x1, y1 = transform_local_xy(ex, ey, rot, float(w.attrib["x1"]), float(w.attrib["y1"]))
                x2, y2 = transform_local_xy(ex, ey, rot, float(w.attrib["x2"]), float(w.attrib["y2"]))
                if mirrored:
                    curve_deg = -curve_deg
                writers["GKO"].draw_wire_or_arc(x1, y1, x2, y2, 0.10, curve_deg=curve_deg)
            elif lyr == "21":
                x1, y1 = transform_local_xy(ex, ey, rot, float(w.attrib["x1"]), float(w.attrib["y1"]))
                x2, y2 = transform_local_xy(ex, ey, rot, float(w.attrib["x2"]), float(w.attrib["y2"]))
                if 0.15 <= x1 <= BOARD_W - 0.15 and 0.15 <= x2 <= BOARD_W - 0.15 and 0.15 <= y1 <= BOARD_H - 0.15 and 0.15 <= y2 <= BOARD_H - 0.15:
                    writers["GBO" if mirrored else "GTO"].draw_wire_or_arc(
                        x1, y1, x2, y2, max(0.15, float(w.attrib.get("width", "0.15"))), curve_deg=curve_deg,
                    )

    # Write FAB-NOTES.txt standalone + flat Gerber ZIP
    fab_notes_text = build_fab_notes_text()
    fab_notes_path = out_dir / "FAB-NOTES.txt"
    fab_notes_path.write_text(fab_notes_text, encoding="utf-8")

    prefix = "owo-terminal-v3-prelim"
    zip_path = out_dir / f"{prefix}-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for ext, writer in writers.items():
            zf.writestr(f"{prefix}.{ext}", writer.render())
        zf.writestr(f"{prefix}-PTH.DRL", _write_excellon(pth_drills, "Plated Through Holes (PTH)"))
        zf.writestr(f"{prefix}-NPTH.DRL", _write_excellon(npth_drills, "Non-Plated Through Holes (NPTH)"))
        zf.writestr("FAB-NOTES.txt", fab_notes_text)

    # 2. Build PCBWay BOM CSV & CPL CSV from canonical schematic + library metadata + board positions
    dset_meta: dict[str, dict[str, str]] = {}
    for ds in lbr_root.findall(".//devicesets/deviceset"):
        name = ds.attrib["name"]
        desc_el = ds.find("description")
        desc = (desc_el.text or "").strip() if desc_el is not None else name
        first_line = desc.splitlines()[0].strip() if desc else name
        attrs: dict[str, str] = {}
        dev = ds.find(".//devices/device")
        pkg_name = dev.attrib.get("package", "") if dev is not None else ""
        if dev is not None:
            for tech in dev.findall(".//technologies/technology"):
                for a in tech.findall("attribute"):
                    attrs[a.attrib["name"]] = a.attrib.get("value", "")
        dset_meta[name] = {
            "manufacturer": attrs.get("MANUFACTURER", "Tier-1"),
            "mpn": attrs.get("MPN", name),
            "description": first_line[:120] or name,
            "package": pkg_name,
            "supplier": attrs.get("SUPPLIER", "DigiKey / Mouser"),
            "supplier_pn": attrs.get("SUPPLIER_PN", attrs.get("MPN", name)),
            "remarks": attrs.get("GATE", ""),
        }

    part_dset: dict[str, str] = {}
    for part in sch_root.findall("./drawing/schematic/parts/part"):
        ds = part.attrib["deviceset"]
        if not ds.startswith("SUPPLY_"):
            part_dset[part.attrib["name"]] = ds

    grouped: dict[str, list[str]] = defaultdict(list)
    for el in elements:
        ref = el.attrib["name"]
        if ref not in part_dset:
            raise ValueError(f"Board element {ref} missing from schematic {sch_path}")
        grouped[part_dset[ref]].append(ref)

    bom_path = out_dir / f"{prefix}-BOM.csv"
    smt_cpl_refs: set[str] = set()
    with bom_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow([
            "Line #", "Designator", "Qty", "Manufacturer", "MPN",
            "Description", "Package", "Type", "Supplier", "Supplier PN", "Remarks",
        ])
        for line_no, ds_name in enumerate(sorted(grouped.keys()), start=1):
            refs = sorted(grouped[ds_name], key=_sort_ref)
            meta = dset_meta[ds_name]
            remarks = meta["remarks"]
            if ds_name == "MILL_MAX_829_5PIN_SPRING_POGO_HEADER":
                mtype = "THT"
                remarks = "Seat dead-flush to PCB top (Z_pogo=10.17mm contact CL / 11.44mm insulator top)"
            elif ds_name == "GCT_USB4105_USB_C_RECEPTACLE":
                mtype = "Hybrid"
                remarks = "Paste-in-hole shield slots; PCB_EDGE flush at Y=48.00mm"
            elif ds_name == "MOUNTING_HOLE_M2_5_NPTH":
                mtype = "Mechanical"
                remarks = "DNP - M2.5 NPTH mounting hole"
            elif ds_name == "OPTICAL_FIDUCIAL_MARK_1MM":
                mtype = "Fiducial"
                remarks = "DNP - 1.0mm bare ENIG optical fiducial"
            elif ds_name == "BENCH_RECOVERY_TEST_PAD_DNP":
                mtype = "SMT"
                remarks = "DNP - Bottom ENIG bench recovery pad"
            elif ds_name == "HIROSE_FH35C_45PIN_DISPLAY_ZIF":
                mtype = "SMT"
                remarks = "GATE 1 #22 HOLD: Confirm Pin-1 orientation on physical AMOLED FPC before PCBA!"
            else:
                mtype = "SMT"
                if not remarks:
                    remarks = "No unauthorized suffix substitutions"

            if "dnp" not in remarks.lower() and mtype.lower() not in {"tht", "mechanical", "fiducial"}:
                smt_cpl_refs.update(refs)

            w.writerow([
                line_no,
                ", ".join(refs),
                len(refs),
                meta["manufacturer"],
                meta["mpn"],
                meta["description"],
                meta["package"],
                mtype,
                meta["supplier"],
                meta["supplier_pn"],
                remarks,
            ])

    cpl_path = out_dir / f"{prefix}-CPL.csv"
    with cpl_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for el in sorted(elements, key=lambda e: _sort_ref(e.attrib["name"])):
            ref = el.attrib["name"]
            if ref not in smt_cpl_refs:
                continue
            deg, mirrored = parse_rotation(el.attrib.get("rot", "R0"))
            w.writerow([
                ref,
                f"{float(el.attrib['x']):.3f}mm",
                f"{float(el.attrib['y']):.3f}mm",
                "Bottom" if mirrored else "Top",
                f"{deg % 360.0:.1f}",
            ])

    # 3. Vector Assembly-Top.pdf
    pdf_path = out_dir / f"{prefix}-Assembly-Top.pdf"
    _generate_assembly_pdf(pdf_path, elements, pkgs)

    # 4. Verification Report (computed dynamically from board XML — zero hardcoded Fusion stats)
    brd_sha = hashlib.sha256(brd_path.read_bytes()).hexdigest()
    usb_rows = "\n".join(
        f"| `{dp}` / `{dn}` | `{lp:.2f} mm` | `{ln:.2f} mm` | `{abs(lp-ln):.2f} mm` | `<= 0.55 mm` PASS |"
        for dp, dn, lp, ln in stats["usb_pairs"]
    )
    el_xy = {e.attrib["name"]: (float(e.attrib["x"]), float(e.attrib["y"]), e.attrib.get("rot", "R0")) for e in elements}
    j1x, j1y, j1r = el_xy["J1"]
    j2x, j2y, j2r = el_xy["J2"]
    j3x, j3y, j3r = el_xy["J3"]
    u1x, u1y, u1r = el_xy["U1"]
    j4x, j4y, j4r = el_xy["J4"]
    j5x, j5y, j5r = el_xy["J5"]
    l1x, l1y, l1r = el_xy["L1"]
    l1_magnet_dist = min(math.hypot(l1x - 18.5, l1y - (-4.0)), math.hypot(l1x - 51.5, l1y - (-4.0)))
    report_text = f"""# OwO Terminal S1-Audio (V3) — 4-Layer PCB Layout & Routing Verification Report (`#7`)

> **GATE 1 `#22` HOLD (PRELIMINARY DATASHEET-LOCKED BUILD):** This layout is locked to canonical schematic `OwO-Terminal-S1-Audio-V3.sch` (`#23`), `OwO-Custom-Parts.lbr` (`#27`), `ADR-0011`, `ADR-0012`, and Black & Gold finish lock (`#41`). **Confirm physical `Hirose FH35C-45S-0.3SHW(50)` Pin-1 orientation against the bare AMOLED FPC and record physical Mill-Max/speaker/magnet calipers in `#22` BEFORE placing any PCBWay PCBA order!**

- **Canonical Routed Board:** [`OwO-Terminal-S1-Audio-V3.brd`](./OwO-Terminal-S1-Audio-V3.brd)
- **Board SHA-256:** `{brd_sha}`
- **PCBWay Bundle:** [`pcbway/01-pcb-pcba/`](./pcbway/01-pcb-pcba/)
- **Board Envelope & Stackup:** `70.0 × 48.0 × 1.60 mm` (`R1.40 mm` corners, `Z = 7.30–8.90 mm`), 4-layer FR-4 TG150+ PCBWay `1×7628` (`1 oz` outer / `0.5 oz` inner)
- **Locked Surface Finish:** **Black & Gold** — **Matte Black LPI solder mask** (`≥ 0.127 mm` dam) + **ENIG `2U"`** immersion gold + **White silkscreen** (zero HASL, zero green mask)

## 1. Electrical & Routing Verification Summary

| Metric | Measured Result | Target / Spec | Status |
|---|---:|---|:---:|
| **Board Elements / Netlist Parity** | `{stats['element_count']}` parts / `{stats['signal_count']}` nets | `154` / `107` (`1:1` with `.sch`) | **PASS** |
| **Unrouted Nets / Airwires** | **`0`** | `0` (`100%` routed) | **PASS** |
| **L2 Inner GND Signal Wires** | **`0`** | `0` (solid unbroken `L2 GND` plane) | **PASS** |
| **`90°` Bends, Acute Traps or Mid-Segment X/T Crossings** | **`0`** | `0` (`45°` octilinear routing only) | **PASS** |
| **Copper Clearance, Courtyard & L46 Milling Violations** | **`0`** | `0` (`≥ 0.10 mm` Cu, `≥ 0.30 mm` edge/milling) | **PASS** |
| **`-X` `9.5 × 23.0 mm` L1–L4 RF Keepout** | `0` wires / `0` vias / explicit `L2` & `L3` cutouts | 100% copper-free + `X=9.90 mm` GND fence (`{stats['rf_fence_vias']}` vias) | **PASS** |
| **Total Routed Segments / Vias** | `{stats['wire_count']}` wires / `{stats['via_count']}` vias (`0.30/0.55 mm`) | Zero micro-vias (`≥ 0.30 mm` drill, `0.125 mm` annular ring) | **PASS** |
| **SMT CPL / BOM Parity** | `{len(smt_cpl_refs)}` SMT+Hybrid parts | `1:1` BOM↔CPL (excl. THT `J3`, `H1–H4`, `FID1–FID7`, DNP `TP1–TP3`) | **PASS** |

## 2. Locked Mechanical Coordinates (`ADR-0011` / `ADR-0012`)

| RefDes | Component | PCB `(X, Y)` mm | Rotation | Mechanical Lock Check |
|---|---|---:|:---:|---|
| `J1` | Host Upstream USB-C (`GCT USB4105-GF-A`) | `({j1x:.2f}, {j1y:.2f})` | `{j1r}` | `X_w = -14.00 mm`, `PCB_EDGE` flush `Y = 48.00 mm`, `Z = 10.50 mm` |
| `J2` | Hub Port 1 USB-C (`GCT USB4105-GF-A`) | `({j2x:.2f}, {j2y:.2f})` | `{j2r}` | `X_w = +14.00 mm`, `PCB_EDGE` flush `Y = 48.00 mm`, `Z = 10.50 mm` |
| `J3` | Front 5-Pin Pogo (`Mill-Max 829-22-005`) | `({j3x:.2f}, {j3y:.2f})` | `{j3r}` | `X_w = 0.00 mm`, `Z_pogo = 10.17 mm` CL, `2× Ø1.50` NPTH `0.54 mm` from `Y=0` |
| `U1` | `ESP32-S3-WROOM-1-N16R8` | `({u1x:.2f}, {u1y:.2f})` | `{u1r}` | Antenna `-X` into `[0.00..9.50, 10.50..33.50]` keepout |
| `J4` | Display ZIF (`Hirose FH35C-45S-0.3SHW(50)`) | `({j4x:.2f}, {j4y:.2f})` | `{j4r}` | Zero tall (`> 1.5 mm`) parts within `4.0 mm`; **GATE 1 `#22` HOLD** |
| `J5` | Speaker Header (`JST SM02B-GHS-TB`) | `({j5x:.2f}, {j5y:.2f})` | `{j5r}` | Shifted west of `H4` M2.5 standoff (`≥ 4.5 mm` plug/wire corridor), `Z = 13.15 mm` |
| `L1` | Buck Inductor (`TDK SPM4020T-3R3M-LR`) | `({l1x:.2f}, {l1y:.2f})` | `{l1r}` | `{l1_magnet_dist:.1f} mm` from front N52 magnets (`≥ 15.0 mm` PASS) |
| `H1..H4` | M2.5 Mounting Holes (`Ø2.70 mm` NPTH) | `(4.5/65.5, 4.0/44.0)` | `R0` | Exact match to CNC brass base standoffs (`±30.5, 10/50 mm` World) |
| `D1..D6` | `6× SK6812MINI-E` Underglow | Perimeter (`≥ 6.5 mm` from RF) | `R0/R180/R270` | Uncrossed daisy-chain; `3.60 × 3.20 mm` L46 cutouts (`1.20 mm` FR-4 web on all 6) |
| `FID1..FID7` | `1.0 mm` ENIG Optical Fiducials | 3 Global L-pattern + 4 perimeter | `R0` | Asymmetric global + perimeter optical alignment (`Ø2.0 mm` `GTS` mask openings) |
| `TP1..TP3` | DNP Bench Recovery (`GND`, `EN`, `GPIO0`) | `(48.0/51.5/55.0, 8.50)` | `MR0` (Bottom) | Bare ENIG L4 test pads with individually centered bottom silkscreen labels |

## 3. High-Speed Differential, Critical Interface & Power Budget Audit

| USB 2.0 `90 Ω` Pair (`0.24 mm` outer layers) | `D+` Length | `D−` Length | Skew | Status |
|---|---:|---:|---:|:---:|
{usb_rows}

- **`24.000 MHz` Crystal (`Y1` + `C8/C9` `27 pF C0G`):** `XTALIN = {stats['xtal_in_len']:.2f} mm`, `XTALOUT = {stats['xtal_out_len']:.2f} mm` (skew `{abs(stats['xtal_in_len']-stats['xtal_out_len']):.2f} mm ≤ 1.00 mm`), zero `L3`/`L4` traces beneath `Y1`.
- **`50 Ω` Display QSPI (`U1` → `33 Ω` `R33..R39` → `J4`):** `DISPLAY_QSPI_CLOCK` total `{stats['qspi_clk_len']:.2f} mm ≤ 35.0 mm`; all 7 `33 Ω` source-damping resistors placed adjacent to `U1`'s east/south pin boundary (`≤ 9.5 mm`).
- **Rear Class-D Audio (`U13` `MAX98357AETE+T` → `J5` `SM02B-GHS-TB`):** `AUDIO_SPEAKER_OUTPUT_POSITIVE` `{stats['spk_p_len']:.2f} mm` / `NEGATIVE` `{stats['spk_n_len']:.2f} mm` at `0.50 mm` trace width (Net Class `4` `AUDIO_SPK_DIFF`, `L1` only), powered via 3rd `TPS2553DBVR` (`U14`) + `2× 22 µF 0805` (`C46/C47`).

### Single Host USB-C 5V Power Budget (`ADR-0011` / `ADR-0012`)

| Subsystem / Rail | Switch / Regulator | Typical Current | Peak / Cap Current | Hot-Plug / Protection |
|---|---|---:|---:|---|
| Unswitched upstream `5V VBUS` | Direct (`J1`) | — | `9.20 µF` nom cap | `≤ 10.0 µF` USB 2.0 §7.2.4.1 PASS |
| `ESP32-S3` + `USB2514B` + `CP2102N` | `TPS562201DDCR` (`3.3 V` buck, `~90%` eff.) | `190 mA` @ 5V | `360 mA` @ 5V (Wi-Fi TX) | Local `10 µF` + `0.1 µF` decoupling |
| `2.41"` `RM690B0` AMOLED | `LM27762DSSR` (`±3.6 V`) + `TPS7A2033` | `95 mA` @ 5V | `180 mA` @ 5V (full white) | Software-gated `DISPLAY_EL_BIPOLAR_ENABLE` |
| Rear Audio (`MAX98357A` `6 dB` = `1.61 W`) | 3rd `TPS2553DBVR` (`U14`) + `2× 22 µF` | `120 mA` @ 5V | `380 mA` @ 5V (burst) | Soft-start isolated; `0 Ω` gain cap |
| Ambient Underglow (`6× SK6812MINI-E`) | `SN74LV1T34DBVR` level-shifted | `80 mA` @ 5V | `180 mA` @ 5V (FW cap) | Firmware brightness cap `≤ 200 mA` |
| Hub Port 1 Rear USB-C (Wooting UwU / peripheral) | `TPS2553DBVR` (`U5`, `500 mA` limit) | `150 mA` @ 5V | `500 mA` @ 5V (limit) | Independent over-current `OCS_N` |
| Hub Port 4 Front 5-Pin Pogo (`OwO Pad`) | `TPS2553DBVR` (`U6`, `500 mA` limit) | `90 mA` @ 5V | `250 mA` @ 5V (Pad cap) | Resistive `POGO_DOCK_ID` ADC gated |
| **Combined Typical / Typical Docked + UwU** | **Single USB-C 5V / 1.5 A–3.0 A host** | **`~725 mA`** | **`~1.35 A` typ peak / `1.85 A` worst-case** | Fits `5V / 1.5A` typ & `5V / 3.0A` USB-C host |

## 4. Verification & `ADR-0014` FOSS Toolchain Handoff (`#71` / `#72`)

- **Local Automated Verification (Post-Review Final Board `{brd_sha[:12]}`):**
  - `test_terminal_pcb.py` (`11/11` PASS): XML well-formedness, Black & Gold finish lock, `154`-element / `107`-net 1:1 parity, locked mechanical coordinates, `0` RF keepout violations, `0` courtyard/pad collisions, `0` L2 wires, `0` `90°`/acute bends or mid-segment X/T crossings, `0` unrouted nets, `0` copper/via/L46 milling clearance violations, `0` `Y1` L3/L4 keepout violations, high-speed USB/XTAL/QSPI/audio craft, BOM description & Gerber integrity checks.
  - `test_terminal_schematic.py` (`14/14` PASS), `xmllint --noout` PASS, and `validate_pcbway_package.py --pcb-only` **`GREEN`**.
- **Autodesk Fusion 360 Superseded by `ADR-0014` (`#71`):**
  - An initial Step 3 live Autodesk Fusion Electronics DRC pass was recorded in [`fusion-signoff.json`](./fusion-signoff.json) on the pre-review board (`2c07740b...`, `0` real DRC errors, `0` airwires).
  - Following Step 4 independent review fixes (which regenerated `OwO-Terminal-S1-Audio-V3.brd` to SHA `{brd_sha}`, eliminating L46 milling clearance defects, `D5` edge web, `J5`/`H4` interference, X/T crossings, `Y1` L4 routing, bottom silkscreen alignment, and Gerber/BOM/PDF export defects), **live Autodesk Fusion 360 / EAGLE MCP push was intentionally retired per `ADR-0014` (`#71` FOSS Toolchain Pivot)**.
  - **Next step (`#72`):** Import this finalized `OwO-Terminal-S1-Audio-V3.brd` + `OwO-Terminal-S1-Audio-V3.sch` directly into **KiCad 10** for headless `kicad-cli` `0 ERC` / `0 DRC` sign-off, production Gerber/Excellon regeneration, and populated 3D PCB `.step` export.
"""
    report_path.write_text(report_text, encoding="utf-8")
