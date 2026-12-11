"""Comprehensive automated verification suite for OwO Terminal S1-Audio (V3) 4-layer KiCad 10 PCB.

Validates hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.kicad_pcb against:
  - Balanced KiCad 10 S-expression & 4-layer stackup (F.Cu, In1.Cu, In2.Cu, B.Cu)
  - Black & Gold finish lock (Matte Black solder mask, ENIG immersion gold, White silkscreen)
  - Exact 1:1 schematic/PCB component & netlist parity (154 components, 100% OwO-Custom-Parts)
  - Locked ADR-0011 / ADR-0012 mechanical datums (70.0x48.0 mm outline, H1..H4, J1/J2, J3, U1, L1, D1..D6)
  - -X ESP32-S3 RF antenna keepout strictly copper-free on all 4 layers + shield-edge GND via fence
  - L2 (In1.Cu) unbroken GND reference plane (0 signal traces) + zero acute (< 85 deg) trace bends
  - High-speed USB 2.0 90-ohm differential pairs, 24 MHz crystal, Display QSPI bus, Class-D speaker pair
  - PCBWay KiCad 10 turnkey package validation (validate_pcbway_package.py --pcb-only GREEN) & GATE 1 #22 HOLD
"""

from __future__ import annotations

import csv
import json
import math
import pathlib
import re
import subprocess
import sys
import unittest
import zipfile
from typing import Any


REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
TERM_DIR = pathlib.Path(__file__).resolve().parent
PCB_PATH = TERM_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pcb"
DRU_PATH = TERM_DIR / "OwO-Terminal-S1-Audio-V3.kicad_dru"
JOBSET_PATH = TERM_DIR / "OwO-Terminal-S1-Audio-V3.kicad_jobset"
SCHEMATIC_SHEETS = (
    TERM_DIR / "OwO-Terminal-S1-Audio-V3.kicad_sch",
    TERM_DIR / "OwO-Terminal-S1-Audio-V3-Sheet2-MCU.kicad_sch",
    TERM_DIR / "OwO-Terminal-S1-Audio-V3-Sheet3-Display.kicad_sch",
    TERM_DIR / "OwO-Terminal-S1-Audio-V3-Sheet4-Audio-RGB.kicad_sch",
)
SYM_LIB_PATH = REPO_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.kicad_sym"
PCBWAY_DIR = TERM_DIR / "pcbway-kicad10"
FAB_NOTES_PATH = PCBWAY_DIR / "01-pcb-pcba" / "FAB-NOTES.txt"
GERBER_ZIP_PATH = PCBWAY_DIR / "01-pcb-pcba" / "owo-terminal-v3-kicad10-gerbers.zip"
REPORT_PATH = TERM_DIR / "pcb-verification-report.md"
VALIDATOR_SCRIPT = REPO_ROOT / ".claude" / "skills" / "pcbway-package" / "scripts" / "validate_pcbway_package.py"

BOARD_W = 70.0
BOARD_H = 48.0
# KiCad Y = -EAGLE Y -> RF keepout X in [0.0, 9.5], Y_eagle in [10.5, 33.5] -> Y_kicad in [-33.5, -10.5]
RF_KEEPOUT = (0.0, -33.5, 9.5, -10.5)
COPPER_LAYERS = {"F.Cu", "In1.Cu", "In2.Cu", "B.Cu"}


def _parse_sexpr(text: str) -> list[Any]:
    tokens: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch in " \t\r\n":
            i += 1
        elif ch in "()":
            tokens.append(ch)
            i += 1
        elif ch == '"':
            j = i + 1
            buf: list[str] = []
            while j < n:
                c = text[j]
                if c == "\\" and j + 1 < n:
                    buf.append(text[j + 1])
                    j += 2
                elif c == '"':
                    j += 1
                    break
                else:
                    buf.append(c)
                    j += 1
            tokens.append("".join(buf))
            i = j
        else:
            j = i
            while j < n and text[j] not in " \t\r\n()":
                j += 1
            tokens.append(text[i:j])
            i = j
    stack: list[list[Any]] = [[]]
    for tok in tokens:
        if tok == "(":
            node: list[Any] = []
            stack[-1].append(node)
            stack.append(node)
        elif tok == ")":
            if len(stack) == 1:
                raise AssertionError("Unmatched ')' in KiCad S-expression")
            stack.pop()
        else:
            stack[-1].append(tok)
    if len(stack) != 1 or len(stack[0]) != 1:
        raise AssertionError("Malformed top-level KiCad S-expression")
    return stack[0][0]


def _children(node: list[Any], tag: str) -> list[list[Any]]:
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == tag]


def _child(node: list[Any], tag: str) -> list[Any] | None:
    for c in node[1:]:
        if isinstance(c, list) and c and c[0] == tag:
            return c
    return None


def _props(node: list[Any]) -> dict[str, str]:
    return {str(p[1]): str(p[2]) for p in _children(node, "property")}


def point_in_rect(px: float, py: float, rect: tuple[float, float, float, float], eps: float = 0.0) -> bool:
    return (rect[0] - eps <= px <= rect[2] + eps) and (rect[1] - eps <= py <= rect[3] + eps)


def seg_intersects_rect(
    x1: float, y1: float, x2: float, y2: float, rect: tuple[float, float, float, float]
) -> bool:
    for i in range(11):
        t = i / 10.0
        if point_in_rect(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, rect, eps=-0.01):
            return True
    return False


def load_pcb(path: pathlib.Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    root = _parse_sexpr(text)
    nets_by_id: dict[int, str] = {}
    for n in _children(root, "net"):
        if len(n) >= 3 and str(n[1]).isdigit():
            nets_by_id[int(n[1])] = str(n[2])

    def _resolve_net(nn: list[Any]) -> str:
        raw = str(nn[1])
        if raw.isdigit() and int(raw) in nets_by_id:
            return nets_by_id[int(raw)]
        return raw

    footprints: dict[str, dict[str, Any]] = {}
    net_pads: dict[str, set[tuple[str, str]]] = {}
    for fp in _children(root, "footprint"):
        fp_full = str(fp[1])
        lib_name, fp_name = fp_full.split(":", 1) if ":" in fp_full else ("", fp_full)
        pr = _props(fp)
        ref = pr.get("Reference", "")
        at = _child(fp, "at")
        ly = _child(fp, "layer")
        x = float(at[1]) if at else 0.0
        y = float(at[2]) if at else 0.0
        rot = float(at[3]) if at and len(at) > 3 else 0.0
        layer = str(ly[1]) if ly else ""
        if ref:
            footprints[ref] = {
                "ref": ref,
                "library": lib_name,
                "footprint": fp_name,
                "x": x,
                "y": y,
                "rot": rot,
                "layer": layer,
            }
        for pad in _children(fp, "pad"):
            pad_num = str(pad[1])
            net_node = _child(pad, "net")
            if ref and net_node:
                net_name = str(net_node[2]) if len(net_node) >= 3 else str(net_node[1])
                if net_name and not net_name.startswith("unconnected-"):
                    net_pads.setdefault(net_name, set()).add((ref, pad_num))

    segments: dict[str, list[dict[str, Any]]] = {}
    for seg in _children(root, "segment"):
        st = _child(seg, "start")
        en = _child(seg, "end")
        w = _child(seg, "width")
        ly = _child(seg, "layer")
        nn = _child(seg, "net")
        if st and en and w and ly and nn:
            segments.setdefault(_resolve_net(nn), []).append(
                {
                    "x1": float(st[1]),
                    "y1": float(st[2]),
                    "x2": float(en[1]),
                    "y2": float(en[2]),
                    "width": float(w[1]),
                    "layer": str(ly[1]),
                }
            )

    vias: dict[str, list[dict[str, Any]]] = {}
    for v in _children(root, "via"):
        at = _child(v, "at")
        nn = _child(v, "net")
        if at and nn:
            vias.setdefault(_resolve_net(nn), []).append({"x": float(at[1]), "y": float(at[2])})

    zones: dict[str, list[dict[str, Any]]] = {}
    keepout_zones: list[dict[str, Any]] = []
    for z in _children(root, "zone"):
        nn = _child(z, "net_name") or _child(z, "net")
        ly = _child(z, "layer")
        lys = _child(z, "layers")
        z_layers = [str(ly[1])] if ly else ([str(v) for v in lys[1:]] if lys else [])
        poly = _child(z, "polygon")
        pts_node = _child(poly, "pts") if poly else None
        verts = [(float(pt[1]), float(pt[2])) for pt in (_children(pts_node, "xy") if pts_node else [])]
        if _child(z, "keepout") is not None:
            keepout_zones.append({"layers": z_layers, "verts": verts})
        elif nn and z_layers:
            for layer_name in z_layers:
                zones.setdefault(_resolve_net(nn), []).append({"layer": layer_name, "verts": verts})

    edge_cuts: list[tuple[float, float]] = []
    for tag in ("gr_line", "gr_arc"):
        for gr in _children(root, tag):
            ly = _child(gr, "layer")
            if ly and str(ly[1]) == "Edge.Cuts":
                for pt_tag in ("start", "mid", "end"):
                    pt = _child(gr, pt_tag)
                    if pt:
                        edge_cuts.append((float(pt[1]), float(pt[2])))

    return {
        "text": text,
        "root": root,
        "footprints": footprints,
        "net_pads": net_pads,
        "segments": segments,
        "vias": vias,
        "zones": zones,
        "keepout_zones": keepout_zones,
        "edge_cuts": edge_cuts,
    }


def load_schematic_physical_parts() -> dict[str, str]:
    lib_root = _parse_sexpr(SYM_LIB_PATH.read_text(encoding="utf-8"))
    sym_to_fp: dict[str, str] = {}
    for sym in _children(lib_root, "symbol"):
        pr = _props(sym)
        fp_raw = pr.get("Footprint", "")
        if fp_raw:
            sym_to_fp[str(sym[1])] = fp_raw.split(":", 1)[1] if ":" in fp_raw else fp_raw

    parts: dict[str, str] = {}
    for sheet_path in SCHEMATIC_SHEETS:
        root = _parse_sexpr(sheet_path.read_text(encoding="utf-8"))
        for sym in _children(root, "symbol"):
            lib_id_node = _child(sym, "lib_id")
            if not lib_id_node:
                continue
            pr = _props(sym)
            ref = pr.get("Reference", "")
            if not ref or ref.startswith("#"):
                continue
            sym_name = str(lib_id_node[1]).split(":", 1)[-1]
            if sym_name in sym_to_fp:
                parts[ref] = sym_to_fp[sym_name]
    return parts


class TestTerminalV3PCB(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not PCB_PATH.is_file():
            raise AssertionError(f"Missing KiCad 10 PCB file: {PCB_PATH}")
        cls.pcb = load_pcb(PCB_PATH)
        cls.fps = cls.pcb["footprints"]
        cls.sch_parts = load_schematic_physical_parts()

    def test_01_kicad10_four_layer_stackup_and_black_and_gold_finish(self) -> None:
        txt = self.pcb["text"]
        self.assertIn('(copper_finish "ENIG")', txt)
        self.assertIn('(color "Black")', txt)
        self.assertIn('(color "White")', txt)
        for layer in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"):
            self.assertIn(f'"{layer}"', txt, f"Missing 4-layer stackup layer {layer}")
        dru_txt = DRU_PATH.read_text(encoding="utf-8")
        self.assertIn("0.10mm", dru_txt)
        self.assertIn("0.127mm", dru_txt)
        self.assertFalse((TERM_DIR / "OwO-Terminal-S1-Audio-V3.brd").exists(), "Legacy EAGLE .brd must be removed")

    def test_02_exact_1to1_schematic_pcb_component_parity(self) -> None:
        self.assertEqual(len(self.fps), 168, f"Expected 168 board footprints, got {len(self.fps)}")
        self.assertEqual(set(self.fps.keys()), set(self.sch_parts.keys()))
        for ref, expected_fp in self.sch_parts.items():
            self.assertEqual(self.fps[ref]["library"], "OwO-Custom-Parts")
            self.assertEqual(self.fps[ref]["footprint"], expected_fp, f"Footprint mismatch on {ref}")

    def test_03_mechanical_outline_and_locked_connector_coordinates(self) -> None:
        pts = self.pcb["edge_cuts"]
        self.assertGreaterEqual(len(pts), 8, "Expected 70x48mm rounded-corner outline on Edge.Cuts")
        xs = [x for x, _ in pts]
        ys = [y for _, y in pts]
        self.assertAlmostEqual(max(xs) - min(xs), BOARD_W, places=2)
        self.assertAlmostEqual(max(ys) - min(ys), BOARD_H, places=2)

        # Mounting holes H1..H4 (KiCad Y = -EAGLE Y)
        expected_holes = {(4.5, -4.0), (65.5, -4.0), (4.5, -44.0), (65.5, -44.0)}
        actual_holes = {
            (round(self.fps[h]["x"], 2), round(self.fps[h]["y"], 2))
            for h in ("H1", "H2", "H3", "H4")
        }
        self.assertEqual(actual_holes, expected_holes)

        # Rear USB-C J1 (Host, X=21.0) & J2 (Port 1, X=49.0), Y_kicad=-45.40, rot=180
        for ref, exp_x in (("J1", 21.0), ("J2", 49.0)):
            self.assertAlmostEqual(self.fps[ref]["x"], exp_x, places=2)
            self.assertAlmostEqual(self.fps[ref]["y"], -45.40, places=2)
            self.assertAlmostEqual(self.fps[ref]["rot"] % 360, 180.0, places=1)

        # Front 5-pin Mill-Max 829 J3 at X=35.0, rot=0
        self.assertAlmostEqual(self.fps["J3"]["x"], 35.0, places=2)
        self.assertAlmostEqual(self.fps["J3"]["rot"] % 360, 0.0, places=1)

        # ESP32-S3 U1 oriented with antenna facing -X
        self.assertAlmostEqual(self.fps["U1"]["x"], 16.25, places=2)
        self.assertAlmostEqual(self.fps["U1"]["y"], -22.00, places=2)

        # Buck inductor L1 >= 15.0 mm from front captive Ø8x3 N52 magnets at (18.5, +4.0) & (51.5, +4.0) in KiCad Y
        lx, ly = self.fps["L1"]["x"], self.fps["L1"]["y"]
        for mx, my in ((18.5, 4.0), (51.5, 4.0)):
            self.assertGreaterEqual(math.hypot(lx - mx, ly - my), 15.0, "L1 too close to N52 dock magnet")

    def test_04_rf_antenna_keepout_strictly_copper_free_and_via_fence(self) -> None:
        for nname, segs in self.pcb["segments"].items():
            for s in segs:
                if s["layer"] not in COPPER_LAYERS:
                    continue
                self.assertFalse(
                    seg_intersects_rect(s["x1"], s["y1"], s["x2"], s["y2"], RF_KEEPOUT),
                    f"RF keepout violation: trace on net {nname} {s['layer']}",
                )
        for nname, via_list in self.pcb["vias"].items():
            for v in via_list:
                self.assertFalse(
                    point_in_rect(v["x"], v["y"], RF_KEEPOUT, eps=0.25),
                    f"RF keepout violation: via on net {nname} at ({v['x']},{v['y']})",
                )

        # Explicit keepout zone covering -X antenna region
        self.assertIn('"ESP32_ANTENNA_KEEPOUT"', self.pcb["text"])

        # Shield-edge GND stitching vias along X ~= 9.60..10.25 mm, Y_kicad in [-33.0, -11.0]
        gnd_vias = self.pcb["vias"].get("GND", [])
        fence_vias = [v for v in gnd_vias if 9.60 <= v["x"] <= 10.25 and -33.0 <= v["y"] <= -11.0]
        self.assertGreaterEqual(len(fence_vias), 2, f"Expected >=2 GND shield-edge fence vias, found {len(fence_vias)}")

    def test_05_l2_unbroken_gnd_and_zero_acute_bends(self) -> None:
        l2_traces = [
            nname
            for nname, segs in self.pcb["segments"].items()
            for s in segs
            if s["layer"] == "In1.Cu"
        ]
        self.assertEqual(l2_traces, [], f"L2 (In1.Cu) must be unbroken GND plane — found traces: {l2_traces}")

        gnd_zone_layers = {z["layer"] for z in self.pcb["zones"].get("GND", [])}
        self.assertIn("In1.Cu", gnd_zone_layers, "Missing solid L2 (In1.Cu) GND plane zone")

        # High-speed USB/QSPI/crystal nets must have zero acute (< 85 deg) trace bends
        violations: list[str] = []
        for sig_name, seg_list in self.pcb["segments"].items():
            if not sig_name.startswith(("USB_", "POGO_DOCK_CONNECTOR_D_", "DISPLAY_QSPI_")):
                continue
            if "VBUS" in sig_name:
                continue
            by_layer: dict[str, list[tuple[float, float, float, float]]] = {}
            for s in seg_list:
                if s["layer"] not in COPPER_LAYERS:
                    continue
                if math.hypot(s["x2"] - s["x1"], s["y2"] - s["y1"]) < 1e-4:
                    continue
                by_layer.setdefault(s["layer"], []).append((s["x1"], s["y1"], s["x2"], s["y2"]))
            for layer, segs in by_layer.items():
                adj: dict[tuple[int, int], list[tuple[float, float]]] = {}
                for x1, y1, x2, y2 in segs:
                    k1 = (round(x1 * 1000), round(y1 * 1000))
                    k2 = (round(x2 * 1000), round(y2 * 1000))
                    vx, vy = x2 - x1, y2 - y1
                    length = math.hypot(vx, vy)
                    adj.setdefault(k1, []).append((vx / length, vy / length))
                    adj.setdefault(k2, []).append((-vx / length, -vy / length))
                for pt, vecs in adj.items():
                    if len(vecs) != 2:
                        continue
                    dot = max(-1.0, min(1.0, vecs[0][0] * vecs[1][0] + vecs[0][1] * vecs[1][1]))
                    ang_deg = math.degrees(math.acos(dot))
                    if ang_deg < 85.0:
                        violations.append(f"{sig_name} {layer} @ ({pt[0]/1000:.3f},{pt[1]/1000:.3f}): {ang_deg:.1f} deg")
        self.assertEqual(violations, [], f"Found acute high-speed copper angles (< 85 deg): {violations[:10]}")

    def test_06_high_speed_usb_xtal_qspi_and_audio_craft(self) -> None:
        def net_length(nname: str) -> float:
            return sum(
                math.hypot(s["x2"] - s["x1"], s["y2"] - s["y1"])
                for s in self.pcb["segments"].get(nname, [])
                if s["layer"] in ("F.Cu", "In2.Cu", "B.Cu")
            )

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
            self.assertLessEqual(abs(lp - ln), 1.25, f"USB diff pair skew > 1.25mm (#129): {dp}={lp:.2f}, {dn}={ln:.2f}")
            for n in (dp, dn):
                widths = {round(s["width"], 2) for s in self.pcb["segments"].get(n, [])}
                self.assertTrue(widths and min(widths) >= 0.15, f"{n} trace narrower than 0.15mm (got {widths})")

        # 24 MHz crystal traces short & matched
        l_xi = net_length("USB_HUB_CRYSTAL_24MHZ_IN")
        l_xo = net_length("USB_HUB_CRYSTAL_24MHZ_OUT")
        self.assertLessEqual(max(l_xi, l_xo), 8.5, f"24MHz crystal traces too long: {l_xi:.2f}, {l_xo:.2f}")
        self.assertLessEqual(abs(l_xi - l_xo), 2.5, f"24MHz crystal skew too large: {l_xi:.2f} vs {l_xo:.2f}")

        # Display QSPI 33-ohm damping resistors placed near U1 & bus <= 35 mm
        u1x = self.fps["U1"]["x"]
        for r in ("R33", "R34", "R35", "R36", "R37", "R38", "R39"):
            rx = self.fps[r]["x"]
            self.assertLessEqual(abs(rx - (u1x + 12.50)), 10.0, f"QSPI damping {r} too far from U1 pins: X={rx:.2f}")
        qspi_clk_len = net_length("DISPLAY_QSPI_CLOCK") + net_length("DISPLAY_QSPI_CLOCK_FPC")
        self.assertLessEqual(qspi_clk_len, 35.0, f"QSPI clock too long: {qspi_clk_len:.2f}mm")

        # Class-D Audio speaker differential output >= 0.50 mm wide & short (<= 18 mm)
        for spk in ("AUDIO_SPEAKER_OUTPUT_POSITIVE", "AUDIO_SPEAKER_OUTPUT_NEGATIVE"):
            spk_segs = self.pcb["segments"].get(spk, [])
            self.assertTrue(spk_segs, f"{spk} unrouted")
            self.assertTrue(any(s["width"] >= 0.50 for s in spk_segs), f"{spk} needs >=0.50mm width")
            self.assertLessEqual(net_length(spk), 18.0, f"{spk} too long: {net_length(spk):.2f}mm")

    def test_07_pcbway_package_and_gate1_hold_validation(self) -> None:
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
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"PCBWay validator failed:\n{proc.stdout}\n{proc.stderr}")
        self.assertIn("GREEN:", proc.stdout)

        self.assertTrue(REPORT_PATH.is_file(), f"Missing {REPORT_PATH}")
        rep = REPORT_PATH.read_text(encoding="utf-8")
        self.assertIn("#22", rep)
        self.assertIn("Matte Black", rep)
        self.assertIn("ADR-0014", rep, "Verification report must document ADR-0014 KiCad 10 handoff")

        bom_path = PCBWAY_DIR / "01-pcb-pcba" / "owo-terminal-v3-kicad10-BOM.csv"
        with bom_path.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(rows), 38)
        bad_desc = [r["MPN"] for r in rows if len(r["Description"].strip()) < 6]
        self.assertEqual(bad_desc, [], f"Truncated BOM descriptions detected: {bad_desc}")

    def test_08_jobset_gerber_envelope_empty_gbp_and_fab_notes_tables(self) -> None:
        jobset = json.loads(JOBSET_PATH.read_text(encoding="utf-8"))
        gerber_jobs = [j for j in jobset["jobs"] if j.get("id") == "pcbway_gerbers"]
        self.assertEqual(len(gerber_jobs), 1, "Expected single pcbway_gerbers job")
        self.assertIs(
            gerber_jobs[0]["settings"].get("plot_drawing_sheet"),
            False,
            "pcbway_gerbers.settings must explicitly set plot_drawing_sheet: false",
        )

        self.assertTrue(GERBER_ZIP_PATH.is_file(), f"Missing {GERBER_ZIP_PATH}")
        gerber_exts = (".GTL", ".GL2", ".GL3", ".GBL", ".GTS", ".GBS", ".GTO", ".GBO", ".GTP", ".GBP", ".GKO")

        def _parse_gerber_xy_mm(text: str) -> tuple[list[tuple[float, float]], int]:
            fmt = re.search(r"%FSLAX(\d)(\d)Y(\d)(\d)\*%", text)
            self.assertIsNotNone(fmt, "Missing RS-274X %FSLAX...*% format statement")
            x_scale = 10.0 ** int(fmt.group(2))
            y_scale = 10.0 ** int(fmt.group(4))
            pts: list[tuple[float, float]] = []
            draw_or_flash = 0
            cur_x: float | None = None
            cur_y: float | None = None
            for m in re.finditer(r"(?:X(-?\d+))?(?:Y(-?\d+))?D0([123])\*", text):
                if m.group(1) is None and m.group(2) is None:
                    continue
                if m.group(1) is not None:
                    cur_x = int(m.group(1)) / x_scale
                if m.group(2) is not None:
                    cur_y = int(m.group(2)) / y_scale
                if cur_x is not None and cur_y is not None:
                    pts.append((cur_x, cur_y))
                if m.group(3) in ("1", "3"):
                    draw_or_flash += 1
            return pts, draw_or_flash

        with zipfile.ZipFile(GERBER_ZIP_PATH) as zf:
            gko_text = zf.read("owo-terminal-v3-kicad10.GKO").decode("utf-8")
            gko_pts, gko_draws = _parse_gerber_xy_mm(gko_text)
            self.assertGreater(gko_draws, 0, "GKO outline must contain plotted board edge draws")
            gko_min_x = min(x for x, _ in gko_pts)
            gko_max_x = max(x for x, _ in gko_pts)
            gko_min_y = min(y for _, y in gko_pts)
            gko_max_y = max(y for _, y in gko_pts)
            self.assertAlmostEqual(gko_max_x - gko_min_x, BOARD_W, delta=0.10)
            self.assertAlmostEqual(gko_max_y - gko_min_y, BOARD_H, delta=0.10)

            gbp_bytes = zf.read("owo-terminal-v3-kicad10.GBP")
            self.assertLess(len(gbp_bytes), 1024, f"GBP must be < 1 KB (empty paste), got {len(gbp_bytes)} B")
            gbp_pts, gbp_draws = _parse_gerber_xy_mm(gbp_bytes.decode("utf-8"))
            self.assertEqual(gbp_draws, 0, f"GBP must have zero draws/flashes, got {gbp_draws}")
            self.assertEqual(gbp_pts, [], "GBP must contain zero plotted coordinates")

            for ext in gerber_exts:
                member = f"owo-terminal-v3-kicad10{ext}"
                pts, _ = _parse_gerber_xy_mm(zf.read(member).decode("utf-8"))
                if not pts:
                    continue
                min_x, max_x = min(x for x, _ in pts), max(x for x, _ in pts)
                min_y, max_y = min(y for _, y in pts), max(y for _, y in pts)
                self.assertGreaterEqual(min_x, gko_min_x - 0.10, f"{member} min X {min_x:.2f} outside board outline")
                self.assertLessEqual(max_x, gko_max_x + 0.10, f"{member} max X {max_x:.2f} outside board outline")
                self.assertGreaterEqual(min_y, gko_min_y - 0.10, f"{member} min Y {min_y:.2f} outside board outline")
                self.assertLessEqual(max_y, gko_max_y + 0.10, f"{member} max Y {max_y:.2f} outside board outline")

            zip_fab_notes = zf.read("FAB-NOTES.txt").decode("utf-8")

        standalone_fab_notes = FAB_NOTES_PATH.read_text(encoding="utf-8")
        self.assertEqual(standalone_fab_notes, zip_fab_notes, "FAB-NOTES.txt in ZIP must match standalone copy")
        for token in (
            ".GTL", ".GL2", ".GL3", ".GBL",
            ".GTS", ".GBS", ".GTO", ".GBO",
            ".GTP", ".GBP", ".GKO",
            "-PTH.DRL", "-NPTH.DRL",
            "0.2104 mm", "1.065 mm",
        ):
            self.assertIn(token, standalone_fab_notes, f"FAB-NOTES.txt missing required CAM token: {token}")

    def test_09_dfm_u13_no_vippo_silkscreen_and_usb_diff_symmetry(self) -> None:
        """Regression guard (#196): U13 no-VIPPO, >=0.15 mm silkscreen, FAB-NOTES impedance/thickness, USB2 symmetry."""
        # 1. U13 Pad 17 (60.40, -29.60, 1.1x1.1 mm) must contain ZERO vias and zero .kicad_dru exemption.
        u13 = self.fps["U13"]
        u13_epad = (u13["x"] - 0.55, u13["y"] - 0.55, u13["x"] + 0.55, u13["y"] + 0.55)
        for nname, via_list in self.pcb["vias"].items():
            for v in via_list:
                self.assertFalse(
                    point_in_rect(v["x"], v["y"], u13_epad, eps=0.05),
                    f"U13 Pad 17 unfilled via-in-pad violation: net={nname} at ({v['x']}, {v['y']})",
                )
        dru_txt = DRU_PATH.read_text(encoding="utf-8")
        self.assertNotIn("MemberOfFootprint('U13')", dru_txt, "U13 Pad 17 must not be exempted from no-VIPPO DRC")

        # 2. FAB-NOTES.txt: 1.60 ± 0.10 mm thickness, no 50 Ohm Display QSPI coupon claim, bottom-tented EPAD note.
        fab_txt = FAB_NOTES_PATH.read_text(encoding="utf-8")
        self.assertIn("1.60 ± 0.10 mm", fab_txt, "FAB-NOTES.txt missing #175 controlled FR-4 thickness 1.60 ± 0.10 mm")
        self.assertNotIn("QSPI 50 Ohm", fab_txt, "FAB-NOTES.txt stackup table must not claim 50 Ohm on Display QSPI")
        self.assertNotIn("50 Ohm (+/-10%) single-ended", fab_txt, "FAB-NOTES.txt must not claim 50 Ohm QSPI coupon")
        self.assertIn("bottom-side tented", fab_txt.lower(), "FAB-NOTES.txt must clarify bottom-side tented EPAD vias")

        # 3. .kicad_pro silkscreen defaults >= 0.15 mm
        pro = json.loads((TERM_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pro").read_text(encoding="utf-8"))
        defs = pro["board"]["design_settings"]["defaults"]
        self.assertGreaterEqual(defs["silk_line_width"], 0.15)
        self.assertGreaterEqual(defs["silk_text_thickness"], 0.15)

        # 4. All .GTO / .GBO Gerber draw apertures >= 0.15 mm
        with zipfile.ZipFile(GERBER_ZIP_PATH) as zf:
            for ext in (".GTO", ".GBO"):
                gt = zf.read(f"owo-terminal-v3-kicad10{ext}").decode("utf-8")
                thin_aps = [
                    (m.group(1), float(m.group(2)))
                    for m in re.finditer(r"%ADD(\d+)C,([0-9.]+)\*%", gt)
                    if float(m.group(2)) < 0.15 - 1e-6
                ]
                self.assertEqual(thin_aps, [], f"{ext} has silkscreen apertures < 0.15 mm: {thin_aps}")

        # 5. All USB 2.0 diff pairs have symmetric via counts, matching layer sets, nearby GND stitching vias, and 0.24 mm coupled routing
        gnd_vias = self.pcb["vias"].get("GND", [])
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
            vp = self.pcb["vias"].get(dp, [])
            vn = self.pcb["vias"].get(dn, [])
            self.assertEqual(len(vp), len(vn), f"Asymmetric via count on {dp} ({len(vp)}) vs {dn} ({len(vn)})")
            lp = {s["layer"] for s in self.pcb["segments"].get(dp, [])}
            ln = {s["layer"] for s in self.pcb["segments"].get(dn, [])}
            self.assertEqual(lp, ln, f"Asymmetric layer set on {dp} ({lp}) vs {dn} ({ln})")
            for net in (dp, dn):
                segs = self.pcb["segments"].get(net, [])
                total_len = sum(math.hypot(s["x2"] - s["x1"], s["y2"] - s["y1"]) for s in segs)
                coupled_len = sum(
                    math.hypot(s["x2"] - s["x1"], s["y2"] - s["y1"])
                    for s in segs
                    if s["width"] >= 0.235
                )
                self.assertGreaterEqual(
                    coupled_len / total_len if total_len else 0.0,
                    0.50,
                    f"{net}: coupled 0.24 mm fraction {coupled_len:.2f}/{total_len:.2f} mm < 50%",
                )
                for v in self.pcb["vias"].get(net, []):
                    nearest_gnd = min(
                        (math.hypot(g["x"] - v["x"], g["y"] - v["y"]) for g in gnd_vias),
                        default=99.0,
                    )
                    self.assertLessEqual(
                        nearest_gnd,
                        2.60,
                        f"{net} via at ({v['x']},{v['y']}) missing adjacent GND stitching via (nearest {nearest_gnd:.2f} mm)",
                    )

        # 6. Live kicad-cli DRC WITHOUT --refill-zones (guards against stale saved copper pours in Gerbers)
        import shutil
        import tempfile

        kicad_cli = shutil.which("kicad-cli")
        if kicad_cli is None:
            mac_cli = pathlib.Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
            if mac_cli.is_file():
                kicad_cli = str(mac_cli)
        if kicad_cli is not None:
            with tempfile.TemporaryDirectory() as tmp:
                drc_out = pathlib.Path(tmp) / "drc_no_refill.json"
                proc = subprocess.run(
                    [
                        kicad_cli, "pcb", "drc",
                        "--schematic-parity",
                        "--format", "json",
                        "--severity-error",
                        "--exit-code-violations",
                        "-o", str(drc_out),
                        str(PCB_PATH),
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    f"Live DRC without --refill-zones failed (stale copper zones?):\n{proc.stdout}\n{proc.stderr}",
                )
                drc_data = json.loads(drc_out.read_text(encoding="utf-8"))
                self.assertEqual(drc_data.get("violations", []), [])
                self.assertEqual(drc_data.get("unconnected_items", []), [])

    def test_10_evt_bringup_test_points_0r_jumpers_and_cp2102n_doc_sync(self) -> None:
        """Regression guard (#194): EVT power/signal TPs, 0R rail-isolation jumpers, and CP2102N 49.9k/100k doc sync."""
        expected_tps = {
            "TP4": ("5V_VBUS", "USB_HOST_5V_VBUS"),
            "TP5": ("3V3_SYS", "SYSTEM_3V3"),
            "TP6": ("ELVDD", "DISPLAY_POSITIVE_3V6_ELVDD"),
            "TP7": ("ELVSS", "DISPLAY_NEGATIVE_3V6_ELVSS"),
            "TP8": ("AUDIO_5V", "AUDIO_AMPLIFIER_5V"),
            "TP9": ("POGO_ID", "POGO_DOCK_ID_ADC"),
            "TP10": ("UART0_TX", "ESP32_UART0_TX_MCU"),
            "TP11": ("UART0_RX", "ESP32_UART0_RX_MCU"),
            "TP12": ("GND", "GND"),
        }
        pcb_txt = PCB_PATH.read_text(encoding="utf-8")
        pad_nets: dict[tuple[str, str], str] = {}
        for fp_node in _children(_parse_sexpr(pcb_txt), "footprint"):
            ref = _props(fp_node).get("Reference", "")
            for pad_node in _children(fp_node, "pad"):
                net_node = _child(pad_node, "net")
                if net_node and len(net_node) >= 2:
                    pad_nets[(ref, str(pad_node[1]))] = str(net_node[-1])
        for ref, (lbl, net) in expected_tps.items():
            self.assertIn(ref, self.fps, f"Missing Terminal EVT test point {ref}")
            self.assertEqual(pad_nets[(ref, "1")], net, f"{ref} net mismatch")
            self.assertIn(f'(gr_text "{lbl}"', pcb_txt, f"Missing B.SilkS label '{lbl}' for {ref}")
            self.assertGreater(self.fps[ref]["x"], 9.5, f"{ref} intrudes into -X RF keepout")

        expected_jumpers = {
            "R59": {"SYSTEM_3V3_BUCK_OUT", "SYSTEM_3V3"},
            "R60": {"DISPLAY_LOGIC_3V3_LDO_OUT", "DISPLAY_LOGIC_3V3"},
            "R61": {"AUDIO_5V_SWITCH_OUT", "AUDIO_AMPLIFIER_5V"},
        }
        for ref, nets in expected_jumpers.items():
            self.assertIn(ref, self.fps, f"Missing Terminal 0R isolation jumper {ref}")
            self.assertEqual({pad_nets[(ref, "1")], pad_nets[(ref, "2")]}, nets)

        # CP2102N VBUS divider doc sync: 49.9 kOhm / 100 kOhm (R30/R31), zero stale 33.0 kOhm / 49.9 kOhm refs
        repo_root = TERM_DIR.parents[2]
        for rel in (
            "AGENTS.md",
            "docs/SPEC.md",
            "hardware/ecad/libraries/OwO-Custom-Parts.kicad_sym",
            "hardware/ecad/owo-terminal/pcbway-kicad10/01-pcb-pcba/owo-terminal-v3-kicad10-BOM.csv",
        ):
            txt = (repo_root / rel).read_text(encoding="utf-8")
            self.assertNotIn("33.0 kΩ / 49.9 kΩ", txt, f"Stale 33.0 kΩ / 49.9 kΩ reference in {rel}")
            self.assertNotIn("33k/49.9k", txt, f"Stale 33k/49.9k reference in {rel}")
            self.assertIn("49.9 kΩ / 100 kΩ", txt, f"Missing 49.9 kΩ / 100 kΩ CP2102N divider doc in {rel}")

    def test_11_usb4105_cpl_centroid_sot23_rotation_and_fab_pin1_callouts_issue_190(self) -> None:
        """Regression guard (#190): USB4105 CPL centroid, MMBT3904 IPC-7351B rotation, and F.Fab Pin-1 callouts."""
        cpl_path = TERM_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-terminal-v3-kicad10-CPL.csv"
        with cpl_path.open(encoding="utf-8", newline="") as fh:
            cpl = {r["Designator"].strip(): r for r in csv.DictReader(fh)}

        def _num(val: str) -> float:
            return float(re.sub(r"(mm|deg)$", "", val.strip(), flags=re.IGNORECASE))

        # 1. USB4105 J1/J2 body-centroid offset: local (0, -1.075 mm) rotated 180 deg -> Y_cpl = 45.400 - 1.075 = 44.325 mm
        for ref, exp_x in (("J1", 21.0), ("J2", 49.0)):
            self.assertIn(ref, cpl, f"Missing {ref} in Terminal CPL")
            self.assertAlmostEqual(_num(cpl[ref]["Mid X"]), exp_x, delta=0.02, msg=f"{ref} CPL Mid X mismatch")
            self.assertAlmostEqual(_num(cpl[ref]["Mid Y"]), 44.325, delta=0.02, msg=f"{ref} CPL Mid Y must use 1.075 mm body centroid")
            self.assertAlmostEqual(_num(cpl[ref]["Rotation"]) % 360.0, 180.0, delta=0.1)
            self.assertIn("1.075", cpl[ref].get("Notes", ""), f"{ref} CPL Notes must document 1.075 mm centroid offset")

        # 2. SOT23_3_0P95MM_PITCH follows IPC-7351B 0 deg (Pin 1 TL, Pin 2 BL, Pin 3 R); Q1/Q2 placed & exported at 90.0 deg
        pretty_dir = TERM_DIR.parent / "libraries" / "OwO-Custom-Parts.pretty"
        sot_fp = _parse_sexpr((pretty_dir / "SOT23_3_0P95MM_PITCH.kicad_mod").read_text(encoding="utf-8"))
        sot_pads = {}
        for pad in _children(sot_fp, "pad"):
            at = _child(pad, "at")
            sot_pads[str(pad[1])] = (float(at[1]), float(at[2]))
        self.assertAlmostEqual(sot_pads["1"][0], -0.975, delta=0.02)
        self.assertAlmostEqual(sot_pads["1"][1], -0.95, delta=0.02)
        self.assertAlmostEqual(sot_pads["2"][0], -0.975, delta=0.02)
        self.assertAlmostEqual(sot_pads["2"][1], 0.95, delta=0.02)
        self.assertAlmostEqual(sot_pads["3"][0], 0.975, delta=0.02)
        self.assertAlmostEqual(sot_pads["3"][1], 0.0, delta=0.02)

        for ref in ("Q1", "Q2"):
            self.assertAlmostEqual(self.fps[ref]["rot"] % 360.0, 90.0, delta=0.1, msg=f"{ref} PCB rotation must be 90 deg (IPC-7351B)")
            self.assertAlmostEqual(_num(cpl[ref]["Rotation"]) % 360.0, 90.0, delta=0.1, msg=f"{ref} CPL rotation must be 90.0 deg")

        # 3. F.Fab Pin-1 / polarity / mating-edge callouts in library footprints
        usb_mod = (pretty_dir / "GCT_USB4105_GF_A_USBC_16PIN.kicad_mod").read_text(encoding="utf-8")
        self.assertIn('"A1/B12"', usb_mod)
        self.assertIn('"MATING"', usb_mod)
        sk_mod = (pretty_dir / "SK6812MINI_E_REVERSE_MOUNT_CUTOUT.kicad_mod").read_text(encoding="utf-8")
        self.assertRegex(sk_mod, r'\(fp_circle[\s\S]*?\(layer "F\.Fab"\)')
        fh_mod = (pretty_dir / "HIROSE_FH35C_45PIN_0P3MM_STAGGERED.kicad_mod").read_text(encoding="utf-8")
        self.assertRegex(fh_mod, r'\(fp_circle[\s\S]*?\(layer "F\.Fab"\)')
        sot_mod = (pretty_dir / "SOT23_3_0P95MM_PITCH.kicad_mod").read_text(encoding="utf-8")
        self.assertRegex(sot_mod, r'\(fp_circle[\s\S]*?\(layer "F\.Fab"\)')

        # 4. FAB-NOTES.txt documents USB4105 centroid offset & MMBT3904 IPC-7351B orientation; Assembly-Top.pdf valid
        fab_txt = FAB_NOTES_PATH.read_text(encoding="utf-8")
        self.assertIn("1.075", fab_txt)
        self.assertIn("IPC-7351B", fab_txt)
        asm_pdf = TERM_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-terminal-v3-kicad10-Assembly-Top.pdf"
        self.assertTrue(asm_pdf.is_file() and asm_pdf.read_bytes().startswith(b"%PDF-"))

    def test_12_round2_audit_r3_l1_lpi_dams_tim_tps_fab_gto_bom_issue_230(self) -> None:
        """Regression guard (#230): R3/L1 clearance, >=0.127mm LPI dams, TP1-12 TIM clearance, GTO %LPC*%, FAB-NOTES & BOM."""
        root = self.pcb["root"]

        def _transform(lx: float, ly: float, fx: float, fy: float, rot_deg: float) -> tuple[float, float]:
            rad = math.radians(-rot_deg)
            c, s = math.cos(rad), math.sin(rad)
            return fx + lx * c - ly * s, fy + lx * s + ly * c

        def _fp_crtyd_bbox(fp_node: list[Any], fx: float, fy: float, rot_deg: float) -> tuple[float, float, float, float]:
            xs: list[float] = []
            ys: list[float] = []
            for tag in ("fp_line", "fp_rect"):
                for item in _children(fp_node, tag):
                    ly = _child(item, "layer")
                    if ly and str(ly[1]) in ("F.CrtYd", "B.CrtYd"):
                        for pt_tag in ("start", "end"):
                            pt = _child(item, pt_tag)
                            if pt:
                                wx, wy = _transform(float(pt[1]), float(pt[2]), fx, fy, rot_deg)
                                xs.append(wx)
                                ys.append(wy)
            return (min(xs), min(ys), max(xs), max(ys))

        fp_nodes = {
            _props(fp).get("Reference", ""): fp
            for fp in _children(root, "footprint")
            if _props(fp).get("Reference", "")
        }

        # 1. R3 clear of L1 (0 courtyard/body overlap)
        r3_bb = _fp_crtyd_bbox(fp_nodes["R3"], self.fps["R3"]["x"], self.fps["R3"]["y"], self.fps["R3"]["rot"])
        l1_bb = _fp_crtyd_bbox(fp_nodes["L1"], self.fps["L1"]["x"], self.fps["L1"]["y"], self.fps["L1"]["rot"])
        dx_rl = max(0.0, max(r3_bb[0] - l1_bb[2], l1_bb[0] - r3_bb[2]))
        dy_rl = max(0.0, max(r3_bb[1] - l1_bb[3], l1_bb[1] - r3_bb[3]))
        self.assertGreater(
            math.hypot(dx_rl, dy_rl),
            0.0,
            f"R3 courtyard {r3_bb} overlaps L1 courtyard {l1_bb}",
        )

        # 2. All inter-footprint different-net pad pairs have >= 0.127 mm Matte Black LPI solder mask dam
        mask_margin = 0.05
        pads: list[dict[str, Any]] = []
        for ref, fp_node in fp_nodes.items():
            fx, fy, rot = self.fps[ref]["x"], self.fps[ref]["y"], self.fps[ref]["rot"]
            for pad in _children(fp_node, "pad"):
                pnum = str(pad[1])
                pat = _child(pad, "at")
                psz = _child(pad, "size")
                ply = _child(pad, "layers")
                pnet = _child(pad, "net")
                if not (pat and psz and ply):
                    continue
                layers = {str(v) for v in ply[1:]}
                net_name = str(pnet[2]) if (pnet and len(pnet) >= 3) else ""
                px, py = _transform(float(pat[1]), float(pat[2]), fx, fy, rot)
                prot = (float(pat[3]) if len(pat) > 3 else 0.0)
                pw, ph = float(psz[1]), float(psz[2])
                # Axis-aligned bounding box of rotated pad
                arad = math.radians(prot)
                c, s = abs(math.cos(arad)), abs(math.sin(arad))
                bw = pw * c + ph * s
                bh = pw * s + ph * c
                for side, ml in (("F", "F.Mask"), ("B", "B.Mask")):
                    if ml in layers or "*.Mask" in layers:
                        pads.append(
                            {
                                "ref": ref,
                                "num": pnum,
                                "net": net_name,
                                "side": side,
                                "x1": px - bw / 2.0 - mask_margin,
                                "y1": py - bh / 2.0 - mask_margin,
                                "x2": px + bw / 2.0 + mask_margin,
                                "y2": py + bh / 2.0 + mask_margin,
                            }
                        )

        dam_violations: list[str] = []
        for i in range(len(pads)):
            a = pads[i]
            for j in range(i + 1, len(pads)):
                b = pads[j]
                if a["side"] != b["side"] or a["ref"] == b["ref"]:
                    continue
                if a["net"] and a["net"] == b["net"]:
                    continue
                dx = max(0.0, max(a["x1"] - b["x2"], b["x1"] - a["x2"]))
                dy = max(0.0, max(a["y1"] - b["y2"], b["y1"] - a["y2"]))
                if dx == 0.0 and dy == 0.0:
                    dam = -min(min(a["x2"], b["x2"]) - max(a["x1"], b["x1"]), min(a["y2"], b["y2"]) - max(a["y1"], b["y1"]))
                else:
                    dam = math.hypot(dx, dy)
                if dam < 0.127 - 1e-6:
                    dam_violations.append(
                        f"[{a['side']}] {a['ref']}.{a['num']}({a['net']})<->{b['ref']}.{b['num']}({b['net']}): {dam:.4f}mm"
                    )
        self.assertEqual(dam_violations, [], f"Matte Black LPI mask dams < 0.127 mm: {dam_violations}")

        # 3. TP1-TP12 edge-to-edge clearance >= 3.00 mm from 25x15 mm TIM pad (X in [+1.5,+26.5], Y in [22.5,37.5] world)
        tim_x1, tim_x2 = 1.5, 26.5
        tim_y1, tim_y2 = 22.5, 37.5
        tp_radius = 0.80
        for idx in range(1, 13):
            ref = f"TP{idx}"
            self.assertIn(ref, self.fps, f"Missing {ref}")
            wx = self.fps[ref]["x"] - 35.0
            wy = 4.68 - self.fps[ref]["y"]
            dx = max(0.0, max(tim_x1 - wx, wx - tim_x2))
            dy = max(0.0, max(tim_y1 - wy, wy - tim_y2))
            if dx == 0.0 and dy == 0.0:
                edge_clr = -min(wx - tim_x1, tim_x2 - wx, wy - tim_y1, tim_y2 - wy) - tp_radius
            else:
                edge_clr = math.hypot(dx, dy) - tp_radius
            self.assertGreaterEqual(
                edge_clr,
                3.00 - 1e-6,
                f"{ref} @ world ({wx:+.2f}, {wy:.2f}) has TIM edge clearance {edge_clr:.2f} mm < 3.00 mm",
            )

        # 4. GTO/GBO have %LPC*% solder-mask subtraction & FAB-NOTES.txt synced for H4 PTH GND + TP1-TP12
        fab_txt = FAB_NOTES_PATH.read_text(encoding="utf-8")
        self.assertNotIn("H1-H4 (M2.5 NPTH)", fab_txt)
        self.assertNotIn("Non-Plated Holes (H1-H4", fab_txt)
        self.assertNotIn("4x Ø2.70 mm NPTH M2.5 mounting holes (H1-H4)", fab_txt)
        self.assertNotIn("3x DNP ENIG recovery pads (TP1-TP3)", fab_txt)
        self.assertIn("TP1-TP12", fab_txt)
        with zipfile.ZipFile(GERBER_ZIP_PATH) as zf:
            gto_txt = zf.read("owo-terminal-v3-kicad10.GTO").decode("utf-8", errors="ignore")
            gbo_txt = zf.read("owo-terminal-v3-kicad10.GBO").decode("utf-8", errors="ignore")
            zip_fab = zf.read("FAB-NOTES.txt").decode("utf-8")
            self.assertIn("%LPC*%", gto_txt, "GTO missing %LPC*% solder-mask subtraction")
            self.assertIn("%LPC*%", gbo_txt, "GBO missing %LPC*% solder-mask subtraction")
            self.assertEqual(zip_fab, fab_txt, "FAB-NOTES.txt inside Gerber ZIP drifted from standalone FAB-NOTES.txt")

        # 5. BOM CSV uses stocked T520B157M006ATE070 (399-4732-1-ND), drops invalid C2831185, and eliminates 2.2 uF (#303)
        bom_path = TERM_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-terminal-v3-kicad10-BOM.csv"
        with bom_path.open(encoding="utf-8", newline="") as fh:
            bom_rows = {r["MPN"]: r for r in csv.DictReader(fh)}
        self.assertNotIn("T520B157M010ATE070", bom_rows)
        self.assertEqual(bom_rows["T520B157M006ATE070"]["Supplier"], "DigiKey")
        self.assertEqual(bom_rows["T520B157M006ATE070"]["Supplier PN"], "399-4732-1-ND")
        self.assertNotIn("C2831185", bom_rows["T520B157M006ATE070"]["Supplier PN"])
        self.assertNotIn("GRM188Z71C225KE43D", bom_rows)


if __name__ == "__main__":
    unittest.main()
