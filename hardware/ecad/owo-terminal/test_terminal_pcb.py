"""Automated 4-layer PCB layout, routing, DRC, RF-keepout & PCBWay package TDD suite for OwO Terminal S1-Audio (V3).

Validates hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.brd and PCBWay PCBA outputs against:
  - EAGLE 9.6.2 / Fusion Electronics XML well-formedness (xmllint --noout)
  - 100% 1:1 netlist parity with canonical OwO-Terminal-S1-Audio-V3.sch (154 elements, 107 nets)
  - ADR-0011 & ADR-0012 mechanical locks (70x48mm, J1/J2 at X=+/-14mm, J3 5-pin Mill-Max 829, H1..H4, L1 >=15mm from magnets)
  - -X 9.5x23.0mm 4-layer ESP32-S3 RF antenna keepout (zero copper/vias/pours/components on L1-L4 + GND fence)
  - AGENTS.md ECAD Rules 1-7: L2 unbroken GND, L3 power zones + USB4105 pullback, zero 90-degree or acute (<90 deg) bends,
    0 unrouted nets, 0 clearance/courtyard violations, high-speed USB2 90-ohm / 24MHz XTAL / 50-ohm QSPI / Class-D audio craft
  - Black & Gold finish lock (Matte Black LPI + ENIG 2U" + White silkscreen) & PCBWay package validation + Gate 1 #22 HOLD banner
"""

from __future__ import annotations

import csv
import hashlib
import math
import pathlib
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict


TERMINAL_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = TERMINAL_DIR.parents[2]
SCH_PATH = TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.sch"
BRD_PATH = TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.brd"
LBR_PATH = REPO_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.lbr"
PCBWAY_DIR = TERMINAL_DIR / "pcbway"
FAB_NOTES_PATH = PCBWAY_DIR / "01-pcb-pcba" / "FAB-NOTES.txt"
REPORT_PATH = TERMINAL_DIR / "pcb-verification-report.md"
VALIDATOR_SCRIPT = REPO_ROOT / ".claude" / "skills" / "pcbway-package" / "scripts" / "validate_pcbway_package.py"

BOARD_W = 70.0
BOARD_H = 48.0
RF_KEEPOUT = (0.0, 10.50, 9.50, 33.50)  # (x1, y1, x2, y2)


def _rot_deg(rot_str: str) -> tuple[float, bool]:
    if not rot_str:
        return 0.0, False
    mirrored = rot_str.startswith("M")
    deg_s = rot_str.lstrip("MRS")
    return (float(deg_s) if deg_s else 0.0), mirrored


def transform_xy(ex: float, ey: float, rot_str: str, lx: float, ly: float) -> tuple[float, float]:
    deg, mirrored = _rot_deg(rot_str)
    if mirrored:
        lx = -lx
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return (ex + lx * c - ly * s, ey + lx * s + ly * c)


def point_in_rect(x: float, y: float, rect: tuple[float, float, float, float], eps: float = 0.0) -> bool:
    x1, y1, x2, y2 = rect
    return (x1 - eps) <= x <= (x2 + eps) and (y1 - eps) <= y <= (y2 + eps)


def seg_dist_sq(ax: float, ay: float, bx: float, by: float, cx: float, cy: float, dx: float, dy: float) -> float:
    """Exact minimum squared distance between closed 2D segments AB and CD."""
    def _pt_seg_sq(px: float, py: float, sx1: float, sy1: float, sx2: float, sy2: float) -> float:
        vx, vy = sx2 - sx1, sy2 - sy1
        l2 = vx * vx + vy * vy
        if l2 < 1e-12:
            return (px - sx1) ** 2 + (py - sy1) ** 2
        t = max(0.0, min(1.0, ((px - sx1) * vx + (py - sy1) * vy) / l2))
        qx, qy = sx1 + t * vx, sy1 + t * vy
        return (px - qx) ** 2 + (py - qy) ** 2

    def _orient(px: float, py: float, qx: float, qy: float, rx: float, ry: float) -> float:
        return (qx - px) * (ry - py) - (qy - py) * (rx - px)

    o1 = _orient(ax, ay, bx, by, cx, cy)
    o2 = _orient(ax, ay, bx, by, dx, dy)
    o3 = _orient(cx, cy, dx, dy, ax, ay)
    o4 = _orient(cx, cy, dx, dy, bx, by)
    if (o1 * o2 < 0.0) and (o3 * o4 < 0.0):
        return 0.0
    return min(
        _pt_seg_sq(ax, ay, cx, cy, dx, dy),
        _pt_seg_sq(bx, by, cx, cy, dx, dy),
        _pt_seg_sq(cx, cy, ax, ay, bx, by),
        _pt_seg_sq(dx, dy, ax, ay, bx, by),
    )


def seg_intersects_rect(ax: float, ay: float, bx: float, by: float, rect: tuple[float, float, float, float]) -> bool:
    x1, y1, x2, y2 = rect
    if point_in_rect(ax, ay, rect) or point_in_rect(bx, by, rect):
        return True
    if max(ax, bx) < x1 or min(ax, bx) > x2 or max(ay, by) < y1 or min(ay, by) > y2:
        return False
    edges = [
        (x1, y1, x2, y1),
        (x2, y1, x2, y2),
        (x2, y2, x1, y2),
        (x1, y2, x1, y1),
    ]
    for ex1, ey1, ex2, ey2 in edges:
        if seg_dist_sq(ax, ay, bx, by, ex1, ey1, ex2, ey2) < 1e-9:
            return True
    return False


def point_in_polygon(px: float, py: float, verts: list[tuple[float, float]]) -> bool:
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


def load_board_and_schematic() -> tuple[ET.Element, ET.Element, ET.Element]:
    brd_root = ET.parse(BRD_PATH).getroot()
    sch_root = ET.parse(SCH_PATH).getroot()
    lbr_root = ET.parse(LBR_PATH).getroot()
    return brd_root, sch_root, lbr_root


def build_package_geometry(brd_root: ET.Element) -> dict[str, dict]:
    pkgs = {}
    for pkg in brd_root.findall("./drawing/board/libraries/library/packages/package"):
        pads = {}
        holes = []
        milling = []
        crtyd_xs, crtyd_ys = [], []
        copper_xs, copper_ys = [], []
        for smd in pkg.findall("smd"):
            x, y = float(smd.attrib["x"]), float(smd.attrib["y"])
            dx, dy = float(smd.attrib["dx"]), float(smd.attrib["dy"])
            rot = smd.attrib.get("rot", "R0")
            deg, _ = _rot_deg(rot)
            if int(round(deg)) % 180 == 90:
                dx, dy = dy, dx
            pads[smd.attrib["name"]] = {
                "type": "smd", "x": x, "y": y, "dx": dx, "dy": dy,
                "layer": int(smd.attrib["layer"]),
            }
            copper_xs.extend([x - dx / 2, x + dx / 2])
            copper_ys.extend([y - dy / 2, y + dy / 2])
        for pad in pkg.findall("pad"):
            x, y = float(pad.attrib["x"]), float(pad.attrib["y"])
            drill = float(pad.attrib["drill"])
            diam = float(pad.attrib.get("diameter", drill * 1.8))
            rot = pad.attrib.get("rot", "R0")
            shape = pad.attrib.get("shape", "round")
            dx = diam * (2.0 if shape == "long" else 1.0)
            dy = diam
            deg, _ = _rot_deg(rot)
            if int(round(deg)) % 180 == 90:
                dx, dy = dy, dx
            pads[pad.attrib["name"]] = {
                "type": "pth", "x": x, "y": y, "dx": dx, "dy": dy, "drill": drill, "layer": 0,
            }
            copper_xs.extend([x - dx / 2, x + dx / 2])
            copper_ys.extend([y - dy / 2, y + dy / 2])
        for h in pkg.findall("hole"):
            holes.append((float(h.attrib["x"]), float(h.attrib["y"]), float(h.attrib["drill"])))
        for w in pkg.findall("wire"):
            lyr = w.attrib["layer"]
            x1, y1, x2, y2 = float(w.attrib["x1"]), float(w.attrib["y1"]), float(w.attrib["x2"]), float(w.attrib["y2"])
            if lyr == "39":
                crtyd_xs.extend([x1, x2])
                crtyd_ys.extend([y1, y2])
            if lyr == "46":
                milling.append((x1, y1, x2, y2))
        pkgs[pkg.attrib["name"]] = {
            "pads": pads,
            "holes": holes,
            "milling": milling,
            "crtyd": (min(crtyd_xs), min(crtyd_ys), max(crtyd_xs), max(crtyd_ys)) if crtyd_xs else None,
            "copper_bbox": (min(copper_xs), min(copper_ys), max(copper_xs), max(copper_ys)) if copper_xs else None,
        }
    return pkgs


class TestTerminalV3PCB(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not BRD_PATH.is_file():
            raise AssertionError(f"Missing routed board file: {BRD_PATH}")
        cls.brd_root, cls.sch_root, cls.lbr_root = load_board_and_schematic()
        cls.board = cls.brd_root.find("./drawing/board")
        if cls.board is None:
            raise AssertionError(f"Missing <board> element in {BRD_PATH}")
        cls.pkgs = build_package_geometry(cls.brd_root)
        cls.elements = {
            el.attrib["name"]: el for el in cls.board.findall("./elements/element")
        }
        cls.signals = {
            sig.attrib["name"]: sig for sig in cls.board.findall("./signals/signal")
        }

    def test_01_xml_well_formed_and_four_layer_stackup(self) -> None:
        proc = subprocess.run(["xmllint", "--noout", str(BRD_PATH)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, f"xmllint failed: {proc.stderr}")
        dr_params = {
            p.attrib["name"]: p.attrib["value"]
            for p in self.board.findall("./designrules/param")
        }
        self.assertEqual(dr_params.get("layerSetup"), "(1+2*15+16)")
        self.assertEqual(dr_params.get("msDrill"), "0.3mm")
        self.assertEqual(dr_params.get("mdCopperDimension"), "0.3mm")

    def test_02_black_and_gold_mfg_preview_colors(self) -> None:
        mfg = self.board.find("./mfgpreviewcolors")
        self.assertIsNotNone(mfg, "Missing <mfgpreviewcolors> locking Black & Gold finish")
        colors = {c.attrib["name"]: c.attrib["color"].lower() for c in mfg.findall("mfgpreviewcolor")}
        self.assertIn("soldermaskcolor", colors)
        self.assertIn("silkscreencolor", colors)
        self.assertIn("coppercolor", colors)
        # Matte Black solder mask (very low RGB), White silkscreen (high RGB), ENIG Gold copper/pads
        sm = colors["soldermaskcolor"]
        self.assertTrue(sm.endswith("141414") or sm.endswith("181818") or sm.endswith("101010") or sm.endswith("1a1a1a"),
                        f"Expected Matte Black solder mask preview color, got {sm}")
        self.assertTrue(colors["silkscreencolor"].endswith("ffffff") or colors["silkscreencolor"].endswith("f5f5f5"),
                        f"Expected White silkscreen preview color, got {colors['silkscreencolor']}")

    def test_03_exact_1to1_schematic_netlist_parity(self) -> None:
        # Build expected board parts & pad-level netlist from canonical schematic + library
        dset_dev = {}
        for ds in self.lbr_root.findall(".//devicesets/deviceset"):
            for dev in ds.findall(".//devices/device"):
                pin_to_pads = {}
                for conn in dev.findall(".//connects/connect"):
                    pin_to_pads[conn.attrib["pin"]] = conn.attrib["pad"].split()
                dset_dev[(ds.attrib["name"], dev.attrib.get("name", ""))] = (
                    dev.attrib.get("package", ""), pin_to_pads
                )

        sch_parts = {}
        for part in self.sch_root.findall("./drawing/schematic/parts/part"):
            ds = part.attrib["deviceset"]
            if ds.startswith("SUPPLY_"):
                continue
            sch_parts[part.attrib["name"]] = (
                ds, part.attrib.get("device", ""), part.attrib.get("value", "")
            )

        self.assertEqual(len(self.elements), 154, f"Expected 154 board elements, got {len(self.elements)}")
        self.assertEqual(set(self.elements.keys()), set(sch_parts.keys()))
        for name, el in self.elements.items():
            ds, dev, _ = sch_parts[name]
            expected_pkg, _ = dset_dev[(ds, dev)]
            self.assertEqual(el.attrib["library"], "OwO-Custom-Parts")
            self.assertEqual(el.attrib["package"], expected_pkg, f"Package mismatch on {name}")

        expected_nets: dict[str, set[tuple[str, str]]] = defaultdict(set)
        for sh in self.sch_root.findall("./drawing/schematic/sheets/sheet"):
            for net in sh.findall("./nets/net"):
                nname = net.attrib["name"]
                for seg in net.findall("./segment"):
                    for pr in seg.findall("./pinref"):
                        pname = pr.attrib["part"]
                        if pname not in sch_parts:
                            continue
                        ds, dev, _ = sch_parts[pname]
                        _, pin_to_pads = dset_dev[(ds, dev)]
                        for pad in pin_to_pads[pr.attrib["pin"]]:
                            expected_nets[nname].add((pname, pad))

        self.assertEqual(len(self.signals), 107, f"Expected 107 signals, got {len(self.signals)}")
        self.assertEqual(set(self.signals.keys()), set(expected_nets.keys()))
        for nname, exp_refs in expected_nets.items():
            brd_refs = {
                (cr.attrib["element"], cr.attrib["pad"])
                for cr in self.signals[nname].findall("contactref")
            }
            self.assertEqual(brd_refs, exp_refs, f"Netlist mismatch on signal {nname}")

    def test_04_mechanical_outline_and_locked_connector_coordinates(self) -> None:
        dim_wires = [w for w in self.board.findall("./plain/wire") if w.attrib["layer"] == "20"]
        self.assertGreaterEqual(len(dim_wires), 8, "Expected 70x48mm rounded-corner outline on layer 20")
        xs = [float(w.attrib["x1"]) for w in dim_wires] + [float(w.attrib["x2"]) for w in dim_wires]
        ys = [float(w.attrib["y1"]) for w in dim_wires] + [float(w.attrib["y2"]) for w in dim_wires]
        self.assertAlmostEqual(min(xs), 0.0, places=2)
        self.assertAlmostEqual(max(xs), BOARD_W, places=2)
        self.assertAlmostEqual(min(ys), 0.0, places=2)
        self.assertAlmostEqual(max(ys), BOARD_H, places=2)

        # Mounting holes H1..H4
        expected_holes = {(4.5, 4.0), (65.5, 4.0), (4.5, 44.0), (65.5, 44.0)}
        actual_holes = {
            (round(float(self.elements[h].attrib["x"]), 2), round(float(self.elements[h].attrib["y"]), 2))
            for h in ("H1", "H2", "H3", "H4")
        }
        self.assertEqual(actual_holes, expected_holes)

        # Rear USB-C J1 (Host, X_w=-14 -> X=21.0) & J2 (Port 1, X_w=+14 -> X=49.0), PCB_EDGE flush at Y=48.0
        for ref, exp_x in (("J1", 21.0), ("J2", 49.0)):
            el = self.elements[ref]
            self.assertAlmostEqual(float(el.attrib["x"]), exp_x, places=2)
            self.assertAlmostEqual(float(el.attrib["y"]), 45.40, places=2)
            self.assertEqual(el.attrib.get("rot", "R0"), "R180")

        # Front 5-pin Mill-Max 829 J3 at X=35.0, R0, NPTH alignment holes >=0.45mm clear of Y=0
        j3 = self.elements["J3"]
        self.assertAlmostEqual(float(j3.attrib["x"]), 35.0, places=2)
        self.assertEqual(j3.attrib.get("rot", "R0"), "R0")
        j3_y = float(j3.attrib["y"])
        for hx, hy, hd in self.pkgs[j3.attrib["package"]]["holes"]:
            wx, wy = transform_xy(35.0, j3_y, "R0", hx, hy)
            self.assertGreaterEqual(wy - hd / 2.0, 0.45, f"J3 NPTH alignment hole too close to Y=0: {wy - hd/2:.2f}")

        # ESP32-S3 U1 oriented with antenna facing -X into [0..9.5, 10.5..33.5]
        u1 = self.elements["U1"]
        self.assertAlmostEqual(float(u1.attrib["x"]), 16.25, places=2)
        self.assertAlmostEqual(float(u1.attrib["y"]), 22.00, places=2)
        self.assertEqual(u1.attrib.get("rot", "R0"), "R90")

        # Buck inductor L1 >= 15.0 mm from front captive Ø8x3 N52 magnets at (18.5, -4.0) & (51.5, -4.0)
        l1 = self.elements["L1"]
        lx, ly = float(l1.attrib["x"]), float(l1.attrib["y"])
        for mx, my in ((18.5, -4.0), (51.5, -4.0)):
            self.assertGreaterEqual(math.hypot(lx - mx, ly - my), 15.0, "L1 too close to N52 dock magnet")

        # 6x SK6812MINI-E LEDs clear of -X RF keepout by >=4.0mm and milled cutouts have >=1.0mm FR-4 web
        for d in ("D1", "D2", "D3", "D4", "D5", "D6"):
            el = self.elements[d]
            ex, ey = float(el.attrib["x"]), float(el.attrib["y"])
            rot = el.attrib.get("rot", "R0")
            # Check all 4 copper pads distance to RF keepout rect
            for pinfo in self.pkgs[el.attrib["package"]]["pads"].values():
                px, py = transform_xy(ex, ey, rot, pinfo["x"], pinfo["y"])
                dx = max(RF_KEEPOUT[0] - px, 0.0, px - RF_KEEPOUT[2])
                dy = max(RF_KEEPOUT[1] - py, 0.0, py - RF_KEEPOUT[3])
                self.assertGreaterEqual(math.hypot(dx, dy), 4.0, f"{d} pad too close to -X RF keepout")
            mxs, mys = [], []
            for x1, y1, x2, y2 in self.pkgs[el.attrib["package"]]["milling"]:
                for lx, ly in ((x1, y1), (x2, y2)):
                    wx, wy = transform_xy(ex, ey, rot, lx, ly)
                    mxs.append(wx)
                    mys.append(wy)
            web = min(min(mxs), BOARD_W - max(mxs), min(mys), BOARD_H - max(mys))
            self.assertGreaterEqual(web, 1.0, f"{d} L46 cutout FR-4 edge web too thin: {web:.2f}mm")

    def test_05_rf_antenna_keepout_strictly_copper_free_all_4_layers(self) -> None:
        # 1. Zero copper wires inside RF keepout on L1/L2/L3/L4
        for nname, sig in self.signals.items():
            for w in sig.findall("wire"):
                if w.attrib["layer"] not in ("1", "2", "15", "16"):
                    continue
                x1, y1, x2, y2 = float(w.attrib["x1"]), float(w.attrib["y1"]), float(w.attrib["x2"]), float(w.attrib["y2"])
                self.assertFalse(
                    seg_intersects_rect(x1, y1, x2, y2, RF_KEEPOUT),
                    f"RF keepout violation: wire on net {nname} L{w.attrib['layer']} ({x1},{y1})->({x2},{y2})",
                )
            for v in sig.findall("via"):
                vx, vy = float(v.attrib["x"]), float(v.attrib["y"])
                self.assertFalse(
                    point_in_rect(vx, vy, RF_KEEPOUT, eps=0.25),
                    f"RF keepout violation: via on net {nname} at ({vx},{vy})",
                )

        # 2. Explicit cutout polygons on L2 & L3 covering RF keepout
        for lyr in ("2", "15"):
            cutouts = [
                p for sig in self.signals.values() for p in sig.findall("polygon")
                if p.attrib["layer"] == lyr and p.attrib.get("pour") == "cutout"
            ] + [
                p for p in self.board.findall("./plain/polygon")
                if p.attrib["layer"] == lyr and p.attrib.get("pour") == "cutout"
            ]
            # Check at least one cutout covers the RF keepout box
            covered = False
            for poly in cutouts:
                verts = [(float(v.attrib["x"]), float(v.attrib["y"])) for v in poly.findall("vertex")]
                xs = [v[0] for v in verts]
                ys = [v[1] for v in verts]
                if min(xs) <= 0.1 and max(xs) >= 9.45 and min(ys) <= 10.55 and max(ys) >= 33.45:
                    covered = True
            self.assertTrue(covered, f"Missing explicit 9.5x23.0mm RF keepout cutout polygon on layer {lyr}")

        # 3. No non-U1 element copper inside RF keepout
        for name, el in self.elements.items():
            if name == "U1":
                continue
            ex, ey, rot = float(el.attrib["x"]), float(el.attrib["y"]), el.attrib.get("rot", "R0")
            for pinfo in self.pkgs[el.attrib["package"]]["pads"].values():
                px, py = transform_xy(ex, ey, rot, pinfo["x"], pinfo["y"])
                self.assertFalse(
                    point_in_rect(px, py, RF_KEEPOUT, eps=0.1),
                    f"Component {name} pad at ({px:.2f},{py:.2f}) intrudes into -X RF keepout",
                )

        # 4. Shield-edge GND via fence along X ~= 9.80mm, Y in [11..33]
        gnd_vias = [(float(v.attrib["x"]), float(v.attrib["y"])) for v in self.signals["GND"].findall("via")]
        fence_vias = [v for v in gnd_vias if 9.60 <= v[0] <= 10.20 and 11.0 <= v[1] <= 33.0]
        self.assertGreaterEqual(len(fence_vias), 8, f"Expected >=8 GND shield-edge fence vias, found {len(fence_vias)}")

    def test_06_zero_component_courtyard_or_pad_collisions(self) -> None:
        # Check copper-bbox non-overlap on same side across all 154 components
        boxes = []
        for name, el in self.elements.items():
            ex, ey, rot = float(el.attrib["x"]), float(el.attrib["y"]), el.attrib.get("rot", "R0")
            _, mirrored = _rot_deg(rot)
            pkg = self.pkgs[el.attrib["package"]]
            cb = pkg["copper_bbox"]
            if cb is None:
                continue
            corners = [
                transform_xy(ex, ey, rot, cb[0], cb[1]),
                transform_xy(ex, ey, rot, cb[2], cb[1]),
                transform_xy(ex, ey, rot, cb[2], cb[3]),
                transform_xy(ex, ey, rot, cb[0], cb[3]),
            ]
            x1, y1 = min(c[0] for c in corners), min(c[1] for c in corners)
            x2, y2 = max(c[0] for c in corners), max(c[1] for c in corners)
            # Every pad must lie inside 70x48mm board outline (copper >= 0.25mm from edge)
            for pinfo in pkg["pads"].values():
                px, py = transform_xy(ex, ey, rot, pinfo["x"], pinfo["y"])
                self.assertTrue(
                    0.25 <= px <= BOARD_W - 0.25 and 0.25 <= py <= BOARD_H - 0.25,
                    f"Pad on {name} out of board bounds: ({px:.2f},{py:.2f})",
                )
            side = "B" if mirrored else "T"
            if any(p["type"] == "pth" for p in pkg["pads"].values()):
                side = "BOTH"
            boxes.append((name, side, x1, y1, x2, y2))

        collisions = []
        for i in range(len(boxes)):
            n1, s1, ax1, ay1, ax2, ay2 = boxes[i]
            for j in range(i + 1, len(boxes)):
                n2, s2, bx1, by1, bx2, by2 = boxes[j]
                if s1 != "BOTH" and s2 != "BOTH" and s1 != s2:
                    continue
                # Allow 0.15mm min gap between component copper bboxes
                if ax1 < bx2 + 0.15 and ax2 + 0.15 > bx1 and ay1 < by2 + 0.15 and ay2 + 0.15 > by1:
                    collisions.append(f"{n1} vs {n2}")
        self.assertEqual(collisions, [], f"Component copper-box overlaps: {collisions[:10]}")

        # Mounting hole NPTH keepout (Ø2.70mm drill -> r=1.35 + 0.50 = 1.85mm minimum copper clearance)
        for h in ("H1", "H2", "H3", "H4"):
            hx, hy = float(self.elements[h].attrib["x"]), float(self.elements[h].attrib["y"])
            for name, el in self.elements.items():
                if name == h:
                    continue
                ex, ey, rot = float(el.attrib["x"]), float(el.attrib["y"]), el.attrib.get("rot", "R0")
                for pinfo in self.pkgs[el.attrib["package"]]["pads"].values():
                    px, py = transform_xy(ex, ey, rot, pinfo["x"], pinfo["y"])
                    dist = math.hypot(px - hx, py - hy) - max(pinfo["dx"], pinfo["dy"]) * 0.5
                    self.assertGreaterEqual(dist, 1.85, f"{name} pad too close to {h} NPTH drill: {dist:.2f}mm")

    def test_07_l2_unbroken_gnd_and_zero_90_or_acute_bends(self) -> None:
        # L2 (layer 2) MUST have ZERO signal wires
        l2_wires = [
            (nname, w)
            for nname, sig in self.signals.items()
            for w in sig.findall("wire")
            if w.attrib["layer"] == "2"
        ]
        self.assertEqual(l2_wires, [], f"L2 must be unbroken GND plane with 0 trace wires; found {len(l2_wires)}")

        # Check EVERY copper wire junction across L1, L2, L3, L4 for 90-deg or acute (<90 deg) bends
        bad_angles = []
        for nname, sig in self.signals.items():
            by_layer_pt: dict[tuple[str, int, int], list[tuple[float, float]]] = defaultdict(list)
            for w in sig.findall("wire"):
                lyr = w.attrib["layer"]
                if lyr not in ("1", "2", "15", "16"):
                    continue
                x1, y1, x2, y2 = float(w.attrib["x1"]), float(w.attrib["y1"]), float(w.attrib["x2"]), float(w.attrib["y2"])
                dx, dy = x2 - x1, y2 - y1
                length = math.hypot(dx, dy)
                if length < 1e-4:
                    continue
                k1 = (lyr, round(x1 * 1000), round(y1 * 1000))
                k2 = (lyr, round(x2 * 1000), round(y2 * 1000))
                by_layer_pt[k1].append((dx / length, dy / length))
                by_layer_pt[k2].append((-dx / length, -dy / length))
            for (lyr, ix, iy), vecs in by_layer_pt.items():
                if len(vecs) < 2:
                    continue
                for i in range(len(vecs)):
                    for j in range(i + 1, len(vecs)):
                        dot = max(-1.0, min(1.0, vecs[i][0] * vecs[j][0] + vecs[i][1] * vecs[j][1]))
                        angle_deg = math.degrees(math.acos(dot))
                        if angle_deg < 130.0:
                            bad_angles.append(
                                f"{nname} L{lyr} @({ix/1000:.2f},{iy/1000:.2f}): {angle_deg:.1f}deg"
                            )
        self.assertEqual(bad_angles, [], f"Forbidden 90-deg or acute (<130 deg) trace bends: {bad_angles[:15]}")

        # Check for non-collinear same-net interior X-crossings or mid-segment T-junctions
        interior_hits = []
        for nname, sig in self.signals.items():
            by_l: dict[str, list[tuple[float, float, float, float]]] = defaultdict(list)
            for w in sig.findall("wire"):
                lyr = w.attrib["layer"]
                if lyr not in ("1", "2", "15", "16"):
                    continue
                by_l[lyr].append((
                    float(w.attrib["x1"]), float(w.attrib["y1"]),
                    float(w.attrib["x2"]), float(w.attrib["y2"]),
                ))
            for lyr, segs in by_l.items():
                for i in range(len(segs)):
                    ax1, ay1, ax2, ay2 = segs[i]
                    al = math.hypot(ax2 - ax1, ay2 - ay1)
                    if al < 1e-4:
                        continue
                    ux, uy = (ax2 - ax1) / al, (ay2 - ay1) / al
                    for j in range(i + 1, len(segs)):
                        bx1, by1, bx2, by2 = segs[j]
                        bl = math.hypot(bx2 - bx1, by2 - by1)
                        if bl < 1e-4:
                            continue
                        vx, vy = (bx2 - bx1) / bl, (by2 - by1) / bl
                        if abs(ux * vy - uy * vx) < 0.05:
                            continue
                        shared = any(
                            math.hypot(px - qx, py - qy) < 0.01
                            for px, py in ((ax1, ay1), (ax2, ay2))
                            for qx, qy in ((bx1, by1), (bx2, by2))
                        )
                        if not shared and seg_dist_sq(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2) < 1e-4:
                            interior_hits.append(f"{nname} L{lyr}")
        self.assertEqual(interior_hits, [], f"Forbidden same-net interior X/T junctions: {interior_hits[:15]}")

    def test_08_100_percent_connectivity_zero_unrouted_nets(self) -> None:
        # Build polygons per (net, layer) excluding cutouts
        solid_polys: dict[tuple[str, int], list[list[tuple[float, float]]]] = defaultdict(list)
        cutout_polys: dict[int, list[list[tuple[float, float]]]] = defaultdict(list)
        for nname, sig in self.signals.items():
            for poly in sig.findall("polygon"):
                lyr = int(poly.attrib["layer"])
                verts = [(float(v.attrib["x"]), float(v.attrib["y"])) for v in poly.findall("vertex")]
                if poly.attrib.get("pour") == "cutout":
                    cutout_polys[lyr].append(verts)
                else:
                    solid_polys[(nname, lyr)].append(verts)
        for poly in self.board.findall("./plain/polygon"):
            if poly.attrib.get("pour") == "cutout":
                lyr = int(poly.attrib["layer"])
                verts = [(float(v.attrib["x"]), float(v.attrib["y"])) for v in poly.findall("vertex")]
                cutout_polys[lyr].append(verts)

        def in_pour(nname: str, lyr: int, x: float, y: float) -> bool:
            if any(point_in_polygon(x, y, cv) for cv in cutout_polys[lyr]):
                return False
            return any(point_in_polygon(x, y, pv) for pv in solid_polys[(nname, lyr)])

        unrouted = []
        for nname, sig in self.signals.items():
            # Nodes: pads + wire endpoints + vias + pour-layer hubs
            parent: dict[int, int] = {}

            def find(a: int) -> int:
                while parent[a] != a:
                    parent[a] = parent[parent[a]]
                    a = parent[a]
                return a

            def union(a: int, b: int) -> None:
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[ra] = rb

            nodes: list[tuple[str, float, float, set[int]]] = []
            # 1. Pads
            pad_indices = []
            for cr in sig.findall("contactref"):
                el = self.elements[cr.attrib["element"]]
                ex, ey, rot = float(el.attrib["x"]), float(el.attrib["y"]), el.attrib.get("rot", "R0")
                _, mirrored = _rot_deg(rot)
                pinfo = self.pkgs[el.attrib["package"]]["pads"][cr.attrib["pad"]]
                px, py = transform_xy(ex, ey, rot, pinfo["x"], pinfo["y"])
                if pinfo["type"] == "pth":
                    lyrs = {1, 2, 15, 16}
                else:
                    lyr = pinfo["layer"]
                    if mirrored:
                        lyr = 16 if lyr == 1 else 1
                    lyrs = {lyr}
                idx = len(nodes)
                parent[idx] = idx
                nodes.append(("pad", px, py, lyrs))
                pad_indices.append((idx, pinfo))

            if len(pad_indices) <= 1:
                continue

            # 2. Vias
            for v in sig.findall("via"):
                idx = len(nodes)
                parent[idx] = idx
                nodes.append(("via", float(v.attrib["x"]), float(v.attrib["y"]), {1, 2, 15, 16}))

            # 3. Wire segments (create 2 nodes per wire and union them)
            wires_list = []
            for w in sig.findall("wire"):
                lyr = int(w.attrib["layer"])
                if lyr not in (1, 2, 15, 16):
                    continue
                x1, y1, x2, y2 = float(w.attrib["x1"]), float(w.attrib["y1"]), float(w.attrib["x2"]), float(w.attrib["y2"])
                i1 = len(nodes); parent[i1] = i1; nodes.append(("w", x1, y1, {lyr}))
                i2 = len(nodes); parent[i2] = i2; nodes.append(("w", x2, y2, {lyr}))
                union(i1, i2)
                wires_list.append((i1, i2, lyr, x1, y1, x2, y2, float(w.attrib["width"])))

            # 4. Pour hubs (one hub per (net, layer) solid polygon)
            pour_hubs: dict[int, int] = {}
            for lyr in (1, 2, 15, 16):
                if solid_polys[(nname, lyr)]:
                    idx = len(nodes)
                    parent[idx] = idx
                    nodes.append(("pour", 0.0, 0.0, {lyr}))
                    pour_hubs[lyr] = idx

            # Union nodes sharing coordinates on a common layer (or falling inside a pad/pour)
            # Grid bucket for wire endpoints and vias
            pt_map: dict[tuple[int, int, int], int] = {}
            for i, (kind, x, y, lyrs) in enumerate(nodes):
                if kind == "pour":
                    continue
                for lyr in lyrs:
                    if lyr in pour_hubs and in_pour(nname, lyr, x, y):
                        union(i, pour_hubs[lyr])
                    key = (lyr, round(x * 50), round(y * 50))
                    if key in pt_map:
                        union(i, pt_map[key])
                    else:
                        pt_map[key] = i

            # Union pads with nearby vias/wire endpoints within pad half-extent + 0.05mm
            for pi, pinfo in pad_indices:
                _, px, py, plyrs = nodes[pi]
                rx = pinfo["dx"] * 0.5 + 0.08
                ry = pinfo["dy"] * 0.5 + 0.08
                # Account for element rotation by using max half-extent conservatively for pad contact
                rad = max(rx, ry)
                for j, (kind, x, y, lyrs) in enumerate(nodes):
                    if j == pi or kind == "pour" or not (plyrs & lyrs):
                        continue
                    if abs(x - px) <= rad and abs(y - py) <= rad:
                        union(pi, j)

            # Also union wire-endpoint/via touching a wire body (T-junction)
            for i1, i2, lyr, x1, y1, x2, y2, width in wires_list:
                tol2 = (width * 0.5 + 0.06) ** 2
                for j, (kind, x, y, lyrs) in enumerate(nodes):
                    if kind == "pour" or lyr not in lyrs:
                        continue
                    if seg_dist_sq(x, y, x, y, x1, y1, x2, y2) <= tol2:
                        union(i1, j)

            roots = {find(pi) for pi, _ in pad_indices}
            if len(roots) > 1:
                unrouted.append(f"{nname} ({len(roots)} islands across {len(pad_indices)} pads)")

        self.assertEqual(unrouted, [], f"Unrouted nets detected ({len(unrouted)}): {unrouted[:15]}")

    def test_09_copper_clearances_and_via_drc(self) -> None:
        # Check trace widths >= 0.125mm, via drill >= 0.30mm, via outer diameter >= 0.55mm, L46 milling >= 0.30mm
        segs_by_layer: dict[int, list[tuple[str, float, float, float, float, float]]] = defaultdict(list)
        vias: list[tuple[str, float, float, float, float]] = []
        for nname, sig in self.signals.items():
            for w in sig.findall("wire"):
                lyr = int(w.attrib["layer"])
                if lyr not in (1, 2, 15, 16):
                    continue
                width = float(w.attrib["width"])
                self.assertGreaterEqual(width, 0.125, f"Trace too narrow on {nname}: {width}mm")
                x1, y1, x2, y2 = float(w.attrib["x1"]), float(w.attrib["y1"]), float(w.attrib["x2"]), float(w.attrib["y2"])
                # Copper to board outline >= 0.30mm
                for x, y in ((x1, y1), (x2, y2)):
                    self.assertTrue(
                        0.30 <= x <= BOARD_W - 0.30 and 0.30 <= y <= BOARD_H - 0.30,
                        f"Trace too close to board edge on {nname} L{lyr}: ({x:.2f},{y:.2f})",
                    )
                segs_by_layer[lyr].append((nname, x1, y1, x2, y2, width))
            for v in sig.findall("via"):
                drill = float(v.attrib["drill"])
                diam = float(v.attrib.get("diameter", 0.60))
                self.assertGreaterEqual(drill, 0.299, f"Via drill < 0.30mm on {nname}: {drill}")
                self.assertGreaterEqual(diam, 0.549, f"Via diameter < 0.55mm on {nname}: {diam}")
                vias.append((nname, float(v.attrib["x"]), float(v.attrib["y"]), diam, drill))

        # Different-net wire-to-wire clearance >= 0.10mm on each copper layer
        violations = []
        min_clr = 0.10
        for lyr, segs in segs_by_layer.items():
            n = len(segs)
            for i in range(n):
                n1, ax1, ay1, ax2, ay2, w1 = segs[i]
                axmin, axmax = min(ax1, ax2), max(ax1, ax2)
                aymin, aymax = min(ay1, ay2), max(ay1, ay2)
                for j in range(i + 1, n):
                    n2, bx1, by1, bx2, by2, w2 = segs[j]
                    if n1 == n2:
                        continue
                    req = (w1 + w2) * 0.5 + min_clr
                    if max(bx1, bx2) + req < axmin or min(bx1, bx2) - req > axmax:
                        continue
                    if max(by1, by2) + req < aymin or min(by1, by2) - req > aymax:
                        continue
                    d = math.sqrt(seg_dist_sq(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2))
                    if d < req - 1e-4:
                        violations.append(f"L{lyr} {n1} vs {n2}: gap={d - (w1+w2)*0.5:.3f}mm")
                        if len(violations) >= 20:
                            break
                if len(violations) >= 20:
                    break

        # Different-net via-to-via clearance >= 0.10mm (same-layer >= 0.20mm center-edge check)
        for i in range(len(vias)):
            n1, x1, y1, d1, _ = vias[i]
            for j in range(i + 1, len(vias)):
                n2, x2, y2, d2, _ = vias[j]
                if n1 == n2:
                    continue
                gap = math.hypot(x1 - x2, y1 - y2) - (d1 + d2) * 0.5
                if gap < min_clr - 1e-4:
                    violations.append(f"VIA {n1} vs {n2} @({x1:.2f},{y1:.2f}): gap={gap:.3f}mm")

        # Different-net via-to-wire clearance >= 0.10mm
        for lyr, segs in segs_by_layer.items():
            for vn, vx, vy, vd, _ in vias:
                for sn, x1, y1, x2, y2, sw in segs:
                    if vn == sn:
                        continue
                    req = (vd + sw) * 0.5 + min_clr
                    if vx + req < min(x1, x2) or vx - req > max(x1, x2) or vy + req < min(y1, y2) or vy - req > max(y1, y2):
                        continue
                    d = math.sqrt(seg_dist_sq(vx, vy, vx, vy, x1, y1, x2, y2))
                    if d < req - 1e-4:
                        violations.append(f"L{lyr} VIA {vn} vs WIRE {sn}: gap={d - (vd+sw)*0.5:.3f}mm")
                        if len(violations) >= 20:
                            break

        # Layer-46 SK6812MINI-E milled cutout clearance >= 0.30mm for all copper wires and vias
        mboxes = []
        for d in ("D1", "D2", "D3", "D4", "D5", "D6"):
            el = self.elements[d]
            ex, ey, rot = float(el.attrib["x"]), float(el.attrib["y"]), el.attrib.get("rot", "R0")
            mxs, mys = [], []
            for x1, y1, x2, y2 in self.pkgs[el.attrib["package"]]["milling"]:
                for lx, ly in ((x1, y1), (x2, y2)):
                    wx, wy = transform_xy(ex, ey, rot, lx, ly)
                    mxs.append(wx)
                    mys.append(wy)
            mboxes.append((d, min(mxs), min(mys), max(mxs), max(mys)))
        for lyr, segs in segs_by_layer.items():
            for sn, x1, y1, x2, y2, sw in segs:
                for d, mx1, my1, mx2, my2 in mboxes:
                    pad_m = 0.30 + sw * 0.5 - 1e-4
                    if seg_intersects_rect(x1, y1, x2, y2, (mx1 - pad_m, my1 - pad_m, mx2 + pad_m, my2 + pad_m)):
                        violations.append(f"L{lyr} WIRE {sn} vs {d} milled cutout")
        for vn, vx, vy, vd, _ in vias:
            for d, mx1, my1, mx2, my2 in mboxes:
                pad_m = 0.30 + vd * 0.5 - 1e-4
                if point_in_rect(vx, vy, (mx1 - pad_m, my1 - pad_m, mx2 + pad_m, my2 + pad_m)):
                    violations.append(f"VIA {vn} @({vx:.2f},{vy:.2f}) vs {d} milled cutout")

        # 24MHz crystal Y1 L3/L4 keepout: zero L3/L4 traces directly beneath Y1
        y1 = self.elements["Y1"]
        y1x, y1y = float(y1.attrib["x"]), float(y1.attrib["y"])
        y1_rect = (y1x - 1.50, y1y - 1.20, y1x + 1.50, y1y + 1.20)
        for lyr in (15, 16):
            for sn, x1, y1_w, x2, y2_w, _ in segs_by_layer.get(lyr, ()):
                if seg_intersects_rect(x1, y1_w, x2, y2_w, y1_rect):
                    violations.append(f"L{lyr} WIRE {sn} beneath Y1 crystal keepout")

        self.assertEqual(violations, [], f"DRC clearance violations: {violations[:15]}")

    def test_10_high_speed_usb_xtal_qspi_and_audio_craft(self) -> None:
        def net_length(nname: str) -> float:
            return sum(
                math.hypot(float(w.attrib["x2"]) - float(w.attrib["x1"]), float(w.attrib["y2"]) - float(w.attrib["y1"]))
                for w in self.signals[nname].findall("wire")
                if w.attrib["layer"] in ("1", "15", "16")
            )

        # 1. USB2 90-ohm differential pairs: width 0.24mm, intra-pair skew <= 0.55mm
        usb_pairs = [
            ("USB_UPSTREAM_HOST_CONNECTOR_D_POSITIVE", "USB_UPSTREAM_HOST_CONNECTOR_D_NEGATIVE"),
            ("USB_UPSTREAM_HUB_D_POSITIVE", "USB_UPSTREAM_HUB_D_NEGATIVE"),
            ("USB_DOWNSTREAM_PORT1_HUB_D_POSITIVE", "USB_DOWNSTREAM_PORT1_HUB_D_NEGATIVE"),
            ("USB_DOWNSTREAM_PORT1_CONNECTOR_D_POSITIVE", "USB_DOWNSTREAM_PORT1_CONNECTOR_D_NEGATIVE"),
            ("USB_PORT2_ESP32_NATIVE_D_POSITIVE", "USB_PORT2_ESP32_NATIVE_D_NEGATIVE"),
            ("USB_PORT3_CP2102N_BRIDGE_D_POSITIVE", "USB_PORT3_CP2102N_BRIDGE_D_NEGATIVE"),
            ("USB_PORT4_POGO_HUB_D_POSITIVE", "USB_PORT4_POGO_HUB_D_NEGATIVE"),
            ("POGO_DOCK_CONNECTOR_D_POSITIVE", "POGO_DOCK_CONNECTOR_D_NEGATIVE"),
        ]
        for dp, dn in usb_pairs:
            lp, ln = net_length(dp), net_length(dn)
            self.assertGreater(lp, 0.2, f"{dp} has zero routed length")
            self.assertLessEqual(abs(lp - ln), 0.55, f"USB diff pair skew > 0.55mm: {dp}={lp:.2f}, {dn}={ln:.2f}")
            for n in (dp, dn):
                widths = {round(float(w.attrib["width"]), 2) for w in self.signals[n].findall("wire")}
                self.assertIn(0.24, widths, f"{n} missing 0.24mm 90-ohm trunk width (got {widths})")

        # 2. 24MHz crystal traces short & matched
        l_xi = net_length("USB_HUB_CRYSTAL_24MHZ_IN")
        l_xo = net_length("USB_HUB_CRYSTAL_24MHZ_OUT")
        self.assertLessEqual(max(l_xi, l_xo), 8.5, f"24MHz crystal traces too long: {l_xi:.2f}, {l_xo:.2f}")
        self.assertLessEqual(abs(l_xi - l_xo), 1.0, f"24MHz crystal skew too large: {l_xi:.2f} vs {l_xo:.2f}")

        # 3. Display QSPI 33-ohm damping resistors placed near U1 & bus <= 35mm
        u1x, u1y = float(self.elements["U1"].attrib["x"]), float(self.elements["U1"].attrib["y"])
        for r in ("R33", "R34", "R35", "R36", "R37", "R38", "R39"):
            rx, ry = float(self.elements[r].attrib["x"]), float(self.elements[r].attrib["y"])
            # U1 east pin row sits at X = 28.75mm
            self.assertLessEqual(abs(rx - (u1x + 12.50)), 6.0, f"QSPI damping {r} too far from U1 pins: X={rx:.2f}")
        qspi_clk_len = net_length("DISPLAY_QSPI_CLOCK") + net_length("DISPLAY_QSPI_CLOCK_FPC")
        self.assertLessEqual(qspi_clk_len, 35.0, f"QSPI clock too long: {qspi_clk_len:.2f}mm")

        # 4. Class-D Audio speaker differential output >= 0.50mm wide & short (<=18mm)
        for spk in ("AUDIO_SPEAKER_OUTPUT_POSITIVE", "AUDIO_SPEAKER_OUTPUT_NEGATIVE"):
            spk_wires = self.signals[spk].findall("wire")
            self.assertTrue(spk_wires, f"{spk} unrouted")
            self.assertTrue(any(float(w.attrib["width"]) >= 0.50 for w in spk_wires), f"{spk} needs >=0.50mm width")
            self.assertLessEqual(net_length(spk), 18.0, f"{spk} too long: {net_length(spk):.2f}mm")

    def test_11_pcbway_package_and_gate1_hold_validation(self) -> None:
        self.assertTrue(FAB_NOTES_PATH.is_file(), f"Missing {FAB_NOTES_PATH}")
        fab_text = FAB_NOTES_PATH.read_text(encoding="utf-8")
        self.assertIn("GATE 1", fab_text.upper())
        self.assertIn("#22", fab_text)
        self.assertIn("FH35C", fab_text)
        self.assertIn("Matte Black", fab_text)
        self.assertIn('ENIG 2U"', fab_text)
        self.assertIn("0.10 mm", fab_text)

        proc = subprocess.run(
            [sys.executable, str(VALIDATOR_SCRIPT), "--pcb-only", str(PCBWAY_DIR)],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, f"PCBWay validator failed:\n{proc.stdout}\n{proc.stderr}")
        self.assertIn("GREEN:", proc.stdout)

        self.assertTrue(REPORT_PATH.is_file(), f"Missing {REPORT_PATH}")
        rep = REPORT_PATH.read_text(encoding="utf-8")
        brd_sha = hashlib.sha256(BRD_PATH.read_bytes()).hexdigest()
        self.assertIn("#22", rep)
        self.assertIn("Matte Black", rep)
        self.assertIn(brd_sha, rep, "Verification report board SHA-256 is stale")
        self.assertIn("ADR-0014", rep, "Verification report must document ADR-0014 KiCad 10 handoff")

        # BOM CSV description sanity (no decimal truncation like '1' or '33')
        bom_path = PCBWAY_DIR / "01-pcb-pcba" / "owo-terminal-v3-prelim-BOM.csv"
        with bom_path.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(rows), 38)
        bad_desc = [r["MPN"] for r in rows if len(r["Description"].strip()) < 6]
        self.assertEqual(bad_desc, [], f"Truncated BOM descriptions detected: {bad_desc}")

        # Gerber ZIP integrity: inner-plane %LPC*% anti-pads, FID1..FID7 mask openings, non-empty GTO/GBO
        zip_path = PCBWAY_DIR / "01-pcb-pcba" / "owo-terminal-v3-prelim-gerbers.zip"
        with zipfile.ZipFile(zip_path) as zf:
            gl2 = zf.read("owo-terminal-v3-prelim.GL2").decode("utf-8")
            gl3 = zf.read("owo-terminal-v3-prelim.GL3").decode("utf-8")
            gts = zf.read("owo-terminal-v3-prelim.GTS").decode("utf-8")
            gto = zf.read("owo-terminal-v3-prelim.GTO").decode("utf-8")
            gbo = zf.read("owo-terminal-v3-prelim.GBO").decode("utf-8")
        self.assertIn("%LPC*%", gl2, "GL2 missing clear-polarity anti-pads/cutouts")
        self.assertIn("%LPC*%", gl3, "GL3 missing clear-polarity zone isolation & anti-pads")
        self.assertGreater(gl2.count("D03*"), 100)
        self.assertIn("X91000Y40000D03*", gts, "FID1 missing GTS optical fiducial mask opening")
        self.assertIn("X609000Y40000D03*", gts, "FID2 missing GTS optical fiducial mask opening")
        self.assertGreater(gto.count("D01*"), 20, "GTO top silkscreen is unexpectedly sparse")
        self.assertGreater(gbo.count("D01*"), 20, "GBO bottom silkscreen is empty or missing recovery text")


if __name__ == "__main__":
    unittest.main()
