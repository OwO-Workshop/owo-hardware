#!/usr/bin/env python3
"""Regression tests for OwO Pad 1.5 mm FR-4 switch plate MX corner dogbone reliefs (#131)."""

from __future__ import annotations

import math
import pathlib
import re
import unittest
import zipfile

PLATE_DIR = pathlib.Path(__file__).resolve().parent
PLATE_PCB = PLATE_DIR / "OwO-Pad-Switch-Plate-1p5mm.kicad_pcb"
FAB_NOTES = PLATE_DIR / "README-FAB-NOTES.txt"
GERBER_ZIP = PLATE_DIR / "gerbers-kicad10" / "OwO-Pad-Switch-Plate-1p5mm-gerbers.zip"

SWITCH_CENTERS_MM = (
    (16.75, -12.90),
    (35.80, -12.90),
    (54.85, -12.90),
)
CUTOUT_HALF_MM = 7.00
BOARD_W_MM = 71.60
BOARD_H_MM = 24.40


def _circle_from_3_points(
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
) -> tuple[float, float, float]:
    """Return (cx, cy, radius) for the circle passing through three non-collinear points."""
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    d = 2.0 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        raise ValueError(f"Collinear arc points: {p1}, {p2}, {p3}")
    ux = (
        (x1 * x1 + y1 * y1) * (y2 - y3)
        + (x2 * x2 + y2 * y2) * (y3 - y1)
        + (x3 * x3 + y3 * y3) * (y1 - y2)
    ) / d
    uy = (
        (x1 * x1 + y1 * y1) * (x3 - x2)
        + (x2 * x2 + y2 * y2) * (x1 - x3)
        + (x3 * x3 + y3 * y3) * (x2 - x1)
    ) / d
    return ux, uy, math.hypot(x1 - ux, y1 - uy)


def _parse_edge_cuts(pcb_text: str) -> tuple[list[tuple[tuple[float, float], tuple[float, float]]], list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]]]:
    """Extract all Edge.Cuts gr_line and gr_arc primitives from a KiCad 10 .kicad_pcb."""
    lines: list[tuple[tuple[float, float], tuple[float, float]]] = []
    arcs: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]] = []

    line_re = re.compile(
        r'\(gr_line\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\).*?\(layer\s+"Edge\.Cuts"\)',
        re.S,
    )
    arc_re = re.compile(
        r'\(gr_arc\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(mid\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\).*?\(layer\s+"Edge\.Cuts"\)',
        re.S,
    )

    for m in line_re.finditer(pcb_text):
        lines.append(((float(m.group(1)), float(m.group(2))), (float(m.group(3)), float(m.group(4)))))
    for m in arc_re.finditer(pcb_text):
        arcs.append(
            (
                (float(m.group(1)), float(m.group(2))),
                (float(m.group(3)), float(m.group(4))),
                (float(m.group(5)), float(m.group(6))),
            )
        )
    return lines, arcs


def _group_closed_loops(
    lines: list[tuple[tuple[float, float], tuple[float, float]]],
    arcs: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]],
    tol: float = 1e-3,
) -> list[dict[str, list]]:
    """Group Edge.Cuts segments into closed loops and assert every vertex has degree 2."""
    segments: list[tuple[str, tuple[float, float], tuple[float, float], object]] = []
    for seg in lines:
        segments.append(("line", seg[0], seg[1], seg))
    for arc in arcs:
        segments.append(("arc", arc[0], arc[2], arc))

    def key(pt: tuple[float, float]) -> tuple[int, int]:
        return (round(pt[0] / tol), round(pt[1] / tol))

    adj: dict[tuple[int, int], list[int]] = {}
    for idx, (_, p0, p1, _) in enumerate(segments):
        adj.setdefault(key(p0), []).append(idx)
        adj.setdefault(key(p1), []).append(idx)

    for pt_key, incident in adj.items():
        if len(incident) != 2:
            raise AssertionError(f"Unclosed or branched Edge.Cuts vertex near {pt_key}: degree={len(incident)}")

    visited: set[int] = set()
    loops: list[dict[str, list]] = []
    for start_idx in range(len(segments)):
        if start_idx in visited:
            continue
        loop = {"lines": [], "arcs": []}
        stack = [start_idx]
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            kind, p0, p1, obj = segments[cur]
            loop["lines" if kind == "line" else "arcs"].append(obj)
            for nb in adj[key(p0)] + adj[key(p1)]:
                if nb not in visited:
                    stack.append(nb)
        loops.append(loop)
    return loops


class TestSwitchPlateDogbones(unittest.TestCase):
    """Verify OwO Pad 1.5 mm FR-4 switch plate MX cutouts have valid corner dogbone reliefs."""

    def test_01_four_closed_edge_cuts_loops_and_12_dogbone_corners(self) -> None:
        pcb_text = PLATE_PCB.read_text(encoding="utf-8")
        lines, arcs = _parse_edge_cuts(pcb_text)
        loops = _group_closed_loops(lines, arcs)
        self.assertEqual(len(loops), 4, f"Expected 1 outer outline + 3 MX cutouts, got {len(loops)} loops")

        cutout_loops = []
        outer_loops = []
        for loop in loops:
            xs = [p[0] for seg in loop["lines"] for p in seg]
            if max(xs) - min(xs) > 50.0:
                outer_loops.append(loop)
            else:
                cutout_loops.append(loop)

        self.assertEqual(len(outer_loops), 1, "Expected exactly 1 outer board outline loop")
        self.assertEqual(len(cutout_loops), 3, "Expected exactly 3 MX switch cutout loops")

        cutout_loops.sort(key=lambda lp: sum(p[0] for seg in lp["lines"] for p in seg) / (2 * len(lp["lines"])))

        max_bulge_mm = 0.0
        for (cx, cy), loop in zip(SWITCH_CENTERS_MM, cutout_loops):
            self.assertEqual(len(loop["lines"]), 4, f"Cutout at ({cx}, {cy}) should have 4 straight walls")
            self.assertEqual(len(loop["arcs"]), 4, f"Cutout at ({cx}, {cy}) should have 4 corner dogbone arcs")

            # Verify all four flat 14.00 mm snap-clip seating walls stay intact
            x_walls = []
            y_walls = []
            for p0, p1 in loop["lines"]:
                if abs(p0[0] - p1[0]) < 1e-4:
                    x_walls.append((p0[0], abs(p1[1] - p0[1])))
                elif abs(p0[1] - p1[1]) < 1e-4:
                    y_walls.append((p0[1], abs(p1[0] - p0[0])))
                else:
                    self.fail(f"Non-orthogonal cutout wall segment: {p0} -> {p1}")

            self.assertEqual(len(x_walls), 2)
            self.assertEqual(len(y_walls), 2)
            x_vals = sorted(w[0] for w in x_walls)
            y_vals = sorted(w[0] for w in y_walls)
            self.assertAlmostEqual(x_vals[0], cx - CUTOUT_HALF_MM, places=3)
            self.assertAlmostEqual(x_vals[1], cx + CUTOUT_HALF_MM, places=3)
            self.assertAlmostEqual(y_vals[0], cy - CUTOUT_HALF_MM, places=3)
            self.assertAlmostEqual(y_vals[1], cy + CUTOUT_HALF_MM, places=3)

            for _, wall_len in x_walls + y_walls:
                self.assertGreaterEqual(
                    wall_len,
                    11.0,
                    f"Flat snap-clip wall too short ({wall_len:.3f} mm < 11.0 mm) at cutout ({cx}, {cy})",
                )

            # Verify all 4 corner dogbones clear the exact 14.00 x 14.00 mm square corners
            corners = [
                (cx - CUTOUT_HALF_MM, cy - CUTOUT_HALF_MM),
                (cx - CUTOUT_HALF_MM, cy + CUTOUT_HALF_MM),
                (cx + CUTOUT_HALF_MM, cy - CUTOUT_HALF_MM),
                (cx + CUTOUT_HALF_MM, cy + CUTOUT_HALF_MM),
            ]
            for corner_x, corner_y in corners:
                best_arc = min(
                    loop["arcs"],
                    key=lambda a: math.hypot(a[1][0] - corner_x, a[1][1] - corner_y),
                )
                ox, oy, radius = _circle_from_3_points(*best_arc)
                self.assertGreaterEqual(
                    radius,
                    0.80,
                    f"Dogbone arc radius {radius:.3f} mm too small for 1.6 mm PCBWay router bit at ({corner_x}, {corner_y})",
                )
                self.assertLessEqual(
                    radius,
                    1.00,
                    f"Dogbone arc radius {radius:.3f} mm unnecessarily large at ({corner_x}, {corner_y})",
                )

                # Arc midpoint must reach or clear the exact square corner (never inward fillet!)
                mid_x, mid_y = best_arc[1]
                self.assertGreaterEqual(
                    abs(mid_x - cx),
                    CUTOUT_HALF_MM - 1e-3,
                    f"Corner ({corner_x}, {corner_y}) encroaches inward in X: mid_x={mid_x}",
                )
                self.assertGreaterEqual(
                    abs(mid_y - cy),
                    CUTOUT_HALF_MM - 1e-3,
                    f"Corner ({corner_x}, {corner_y}) encroaches inward in Y: mid_y={mid_y}",
                )

                # Exact corner (corner_x, corner_y) must lie on or inside the dogbone relief circle
                dist_corner_to_center = math.hypot(corner_x - ox, corner_y - oy)
                self.assertLessEqual(
                    dist_corner_to_center,
                    radius + 1e-3,
                    f"Square corner ({corner_x}, {corner_y}) not cleared by dogbone circle (dist={dist_corner_to_center:.4f} > R={radius:.4f})",
                )

                # Outward bulge beyond 14.00 mm square must stay hidden under 15.60 mm MX flange (< 0.35 mm)
                bulge_x = max(0.0, abs(ox - cx) + radius - CUTOUT_HALF_MM)
                bulge_y = max(0.0, abs(oy - cy) + radius - CUTOUT_HALF_MM)
                bulge = max(bulge_x, bulge_y)
                max_bulge_mm = max(max_bulge_mm, bulge)
                self.assertLessEqual(
                    bulge,
                    0.35,
                    f"Dogbone outward bulge {bulge:.3f} mm exceeds 0.35 mm flange-hiding limit",
                )

        # Inter-cutout web clearance between adjacent cutouts (nominal 5.05 mm - 2 * bulge)
        inter_cutout_web = (SWITCH_CENTERS_MM[1][0] - SWITCH_CENTERS_MM[0][0]) - 2.0 * (CUTOUT_HALF_MM + max_bulge_mm)
        self.assertGreaterEqual(inter_cutout_web, 4.35, f"Inter-cutout web too thin: {inter_cutout_web:.3f} mm")

        # Bottom web (Y=-19.90 - bulge to Y=-24.40) and top web (Y=-5.90 + bulge to Y=0.0)
        bottom_web = (BOARD_H_MM - abs(SWITCH_CENTERS_MM[0][1] - CUTOUT_HALF_MM)) - max_bulge_mm
        top_web = abs(SWITCH_CENTERS_MM[0][1] + CUTOUT_HALF_MM) - max_bulge_mm
        self.assertGreaterEqual(bottom_web, 4.0, f"Bottom web too thin: {bottom_web:.3f} mm")
        self.assertGreaterEqual(top_web, 5.0, f"Top web too thin: {top_web:.3f} mm")

    def test_02_fab_notes_and_gerber_zip_document_dogbone_reliefs(self) -> None:
        fab_text = FAB_NOTES.read_text(encoding="utf-8")
        self.assertNotIn("R0.50", fab_text, "Stale R0.50 mm corner radius still present in README-FAB-NOTES.txt")
        self.assertIn("dogbone", fab_text.lower(), "README-FAB-NOTES.txt must document corner dogbone reliefs")
        self.assertIn("14.00 x 14.00 mm", fab_text)

        self.assertTrue(GERBER_ZIP.is_file(), f"Missing Gerber ZIP {GERBER_ZIP}")
        with zipfile.ZipFile(GERBER_ZIP) as zf:
            zip_fab = zf.read("FAB-NOTES.txt").decode("utf-8")
        self.assertEqual(zip_fab, fab_text, "FAB-NOTES.txt inside Gerber ZIP does not match README-FAB-NOTES.txt")

    def test_03_corner_boss_clearance_notches_and_no_m2_holes(self) -> None:
        """Regression test (#133): 4x corner U-notches clear Ø4.60 mm shell bosses by >= 0.20 mm/side; zero M2 NPTH holes."""
        pcb_text = PLATE_PCB.read_text(encoding="utf-8")
        self.assertNotIn("np_thru_hole", pcb_text, "Legacy 2.30 mm M2 NPTH holes must be removed (#133)")
        self.assertNotIn("UNK_HOLE_", pcb_text, "Legacy UNK_HOLE footprints must be removed (#133)")

        lines, arcs = _parse_edge_cuts(pcb_text)
        loops = _group_closed_loops(lines, arcs)
        outer_loops = [
            lp for lp in loops if max(p[0] for seg in lp["lines"] for p in seg) - min(p[0] for seg in lp["lines"] for p in seg) > 50.0
        ]
        self.assertEqual(len(outer_loops), 1)
        outer = outer_loops[0]

        boss_centers_kicad = (
            (2.80, -2.20),
            (68.80, -2.20),
            (2.80, -22.40),
            (68.80, -22.40),
        )
        min_clear_radius_mm = 2.30 + 0.20  # Ø4.60 mm boss radius (2.30) + >= 0.20 mm radial clearance

        self.assertEqual(len(outer["arcs"]), 4, "Outer outline must have 4 concave corner boss clearance arcs")
        for bx, by in boss_centers_kicad:
            best_arc = min(
                outer["arcs"],
                key=lambda a: math.hypot(_circle_from_3_points(*a)[0] - bx, _circle_from_3_points(*a)[1] - by),
            )
            ox, oy, radius = _circle_from_3_points(*best_arc)
            self.assertAlmostEqual(ox, bx, delta=0.05, msg=f"Corner notch arc center X mismatch for boss ({bx}, {by})")
            self.assertAlmostEqual(oy, by, delta=0.05, msg=f"Corner notch arc center Y mismatch for boss ({bx}, {by})")
            self.assertGreaterEqual(
                radius,
                min_clear_radius_mm - 1e-3,
                f"Corner notch radius {radius:.3f} mm < {min_clear_radius_mm:.2f} mm for Ø4.60 mm boss at ({bx}, {by})",
            )

            # Verify no outer straight segment intrudes within min_clear_radius_mm of boss center
            for (x0, y0), (x1, y1) in outer["lines"]:
                dx, dy = x1 - x0, y1 - y0
                seg_len_sq = dx * dx + dy * dy
                t = max(0.0, min(1.0, ((bx - x0) * dx + (by - y0) * dy) / seg_len_sq)) if seg_len_sq > 0 else 0.0
                px, py = x0 + t * dx, y0 + t * dy
                dist = math.hypot(bx - px, by - py)
                self.assertGreaterEqual(
                    dist,
                    min_clear_radius_mm - 1e-3,
                    f"Outer edge ({x0},{y0})->({x1},{y1}) too close ({dist:.3f} mm) to boss ({bx},{by})",
                )

        fab_text = FAB_NOTES.read_text(encoding="utf-8")
        self.assertNotIn("2.30 mm NPTH", fab_text)
        self.assertIn("notch", fab_text.lower())


if __name__ == "__main__":
    unittest.main()
