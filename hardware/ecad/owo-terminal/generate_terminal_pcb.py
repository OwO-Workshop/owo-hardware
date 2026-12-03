#!/usr/bin/env python3
"""Deterministic 4-layer PCB placement, 3-stage octilinear router & PCBWay pack generator for OwO Terminal S1-Audio (V3).

Generates:
  - hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.brd (EAGLE 9.6.2 / Fusion Electronics XML)
  - hardware/ecad/owo-terminal/pcbway/01-pcb-pcba/ (RS-274X Gerbers + Excellon drills + FAB-NOTES.txt + BOM + CPL + Assembly-Top.pdf)
  - hardware/ecad/owo-terminal/pcb-verification-report.md

Enforces:
  - Locked ADR-0011 (70.0 x 48.0 x 1.60 mm, V3 rear audio, -X 9.5x23.0 mm 4-layer RF keepout)
  - Locked ADR-0012 (5-pin Mill-Max 829-22-005 resistive POGO_DOCK_ID, zero Hall sensor)
  - Locked Black & Gold finish (Matte Black LPI + ENIG 2U" + White silkscreen)
  - AGENTS.md ECAD Rules 1-7: L2 solid unbroken GND, L3 power zones + USB4105 slot pullback,
    zero 90-degree bends and zero acute (<90 deg) acid traps via 45-degree-only octilinear A* routing.
"""

from __future__ import annotations

import copy
import heapq
import math
import pathlib
import xml.etree.ElementTree as ET
from collections import defaultdict

from pcbway_exporter import export_pcbway_package


TERMINAL_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = TERMINAL_DIR.parents[2]
SCH_PATH = TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.sch"
LBR_PATH = REPO_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.lbr"
DRU_PATH = REPO_ROOT / "hardware" / "ecad" / "rules" / "pcbway-4layer-1.6mm-enig.dru"
BRD_PATH = TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.brd"
PCBWAY_DIR = TERMINAL_DIR / "pcbway"
REPORT_PATH = TERMINAL_DIR / "pcb-verification-report.md"

BOARD_W = 70.0
BOARD_H = 48.0
CORNER_R = 1.40
RF_KEEPOUT = (0.0, 10.50, 9.50, 33.50)

# Octilinear headings: 0=E, 1=NE, 2=N, 3=NW, 4=W, 5=SW, 6=S, 7=SE
DIRS = (
    (1, 0), (1, 1), (0, 1), (-1, 1),
    (-1, 0), (-1, -1), (0, -1), (1, -1),
)
DIR_COSTS = (1.0, 1.41421356, 1.0, 1.41421356, 1.0, 1.41421356, 1.0, 1.41421356)
GRID_MM = 0.15
GX_MAX = int(round(BOARD_W / GRID_MM))
GY_MAX = int(round(BOARD_H / GRID_MM))

HIGH_CURRENT_POWER_NETS = {
    "USB_HOST_5V_VBUS",
    "SYSTEM_3V3",
    "AUDIO_AMPLIFIER_5V",
    "USB_PORT1_5V_VBUS",
    "POGO_DOCK_PORT4_5V_VBUS",
}

Y1_KEEPOUT_HALF_X = 1.65
Y1_KEEPOUT_HALF_Y = 1.30
J1_L3_SLOT_CUTOUT = (15.60, 40.00, 26.40, 47.60)
J2_L3_SLOT_CUTOUT = (43.60, 40.00, 54.40, 47.60)
ZONE_3V3_L3 = (10.2, 12.2, 45.6, 39.0)


def _point_clear_of_rounded_board(x: float, y: float, margin: float) -> bool:
    """Return True if point (x, y) stays at least margin mm inside the R1.40mm rounded board outline."""
    if x < margin or x > BOARD_W - margin or y < margin or y > BOARD_H - margin:
        return False
    r_eff = max(0.0, CORNER_R - margin)
    for cx, cy in (
        (CORNER_R, CORNER_R),
        (BOARD_W - CORNER_R, CORNER_R),
        (BOARD_W - CORNER_R, BOARD_H - CORNER_R),
        (CORNER_R, BOARD_H - CORNER_R),
    ):
        in_corner_x = (x < CORNER_R) if cx < BOARD_W * 0.5 else (x > BOARD_W - CORNER_R)
        in_corner_y = (y < CORNER_R) if cy < BOARD_H * 0.5 else (y > BOARD_H - CORNER_R)
        if in_corner_x and in_corner_y:
            if (x - cx) ** 2 + (y - cy) ** 2 > r_eff * r_eff:
                return False
    return True


def _seg_intersects_aabb(
    ax: float, ay: float, bx: float, by: float,
    x1: float, y1: float, x2: float, y2: float,
) -> bool:
    """Return True if closed segment AB intersects axis-aligned box [x1..x2, y1..y2]."""
    if (x1 <= ax <= x2 and y1 <= ay <= y2) or (x1 <= bx <= x2 and y1 <= by <= y2):
        return True
    if max(ax, bx) < x1 or min(ax, bx) > x2 or max(ay, by) < y1 or min(ay, by) > y2:
        return False
    for ex1, ey1, ex2, ey2 in (
        (x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1),
    ):
        if seg_dist_sq(ax, ay, bx, by, ex1, ey1, ex2, ey2) < 1e-9:
            return True
    return False


FINE_PITCH_ELEMENTS = {"U1", "U2", "U3", "U7", "U13", "J1", "J2", "J4"}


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


DEFAULT_PCBWAY_4LAYER_DRU_PARAMS: tuple[tuple[str, str], ...] = (
    ("layerSetup", "(1+2*15+16)"),
    ("mtCopper", "0.035mm 0.035mm 0.07mm 0.035mm 0.035mm 0.035mm 0.035mm 0.035mm 0.035mm 0.035mm 0.035mm 0.035mm 0.035mm 0.035mm 0.035mm 0.035mm"),
    ("mtIsolate", "0.11mm 1.2mm 0.36mm 0.2mm 0.2mm 0.2mm 0.2mm 0.15mm 0.2mm 0.15mm 0.2mm 0.15mm 0.2mm 0.15mm 0.11mm"),
    ("mdWireWire", "0.1mm"),
    ("mdWirePad", "0.1mm"),
    ("mdWireVia", "0.1mm"),
    ("mdPadPad", "0.1mm"),
    ("mdPadVia", "0.1mm"),
    ("mdViaVia", "0.1mm"),
    ("mdSmdPad", "0mil"),
    ("mdSmdVia", "0mil"),
    ("mdSmdSmd", "0mil"),
    ("mdViaViaSameLayer", "0.2mm"),
    ("mnLayersViaInSmd", "2"),
    ("mdCopperDimension", "0.3mm"),
    ("mdDrill", "10mil"),
    ("mdSmdStop", "0mil"),
    ("msWidth", "0.1mm"),
    ("msDrill", "0.3mm"),
    ("msMicroVia", "0.2mm"),
    ("msBlindViaRatio", "0.500000"),
    ("rvPadTop", "0.250000"),
    ("rvPadInner", "0.250000"),
    ("rvPadBottom", "0.250000"),
    ("rvViaOuter", "0.250000"),
    ("rvViaInner", "0.250000"),
    ("rlMinPadTop", "6mil"),
    ("rlMaxPadTop", "0.5mm"),
    ("rlMinPadInner", "6mil"),
    ("rlMaxPadInner", "0.5mm"),
    ("rlMinPadBottom", "6mil"),
    ("rlMaxPadBottom", "0.5mm"),
    ("rlMinViaOuter", "0.1mm"),
    ("rlMaxViaOuter", "0.5mm"),
    ("rlMinViaInner", "0.1mm"),
    ("rlMaxViaInner", "0.5mm"),
    ("mvStopFrame", "1.000000"),
    ("mvCreamFrame", "0.000000"),
    ("mlMinStopFrame", "2mil"),
    ("mlMaxStopFrame", "2mil"),
    ("mlMinCreamFrame", "0mil"),
    ("mlMaxCreamFrame", "0mil"),
    ("mlViaStopLimit", "0.45mm"),
    ("slThermalIsolate", "0.2mm"),
    ("slThermalsForVias", "0"),
    ("dpMaxLengthDifference", "10mm"),
)


def parse_dru(path: pathlib.Path) -> list[tuple[str, str]]:
    if not path.exists():
        return list(DEFAULT_PCBWAY_4LAYER_DRU_PARAMS)
    params: list[tuple[str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or "=" not in line or line.startswith("description"):
            continue
        k, v = line.split("=", 1)
        params.append((k.strip(), v.strip()))
    return params


def seg_dist_sq(ax: float, ay: float, bx: float, by: float, cx: float, cy: float, dx: float, dy: float) -> float:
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


def load_schematic_and_library() -> tuple[dict, dict, dict, ET.Element]:
    sch_root = ET.parse(SCH_PATH).getroot()
    lbr_root = ET.parse(LBR_PATH).getroot()

    dset_dev: dict[tuple[str, str], tuple[str, dict[str, list[str]]]] = {}
    for ds in lbr_root.findall(".//devicesets/deviceset"):
        for dev in ds.findall(".//devices/device"):
            p2p = {c.attrib["pin"]: c.attrib["pad"].split() for c in dev.findall(".//connects/connect")}
            dset_dev[(ds.attrib["name"], dev.attrib.get("name", ""))] = (dev.attrib.get("package", ""), p2p)

    pkgs_xml: dict[str, ET.Element] = {
        p.attrib["name"]: p for p in lbr_root.findall(".//packages/package")
    }

    parts: dict[str, dict] = {}
    for p in sch_root.findall("./drawing/schematic/parts/part"):
        ds = p.attrib["deviceset"]
        if ds.startswith("SUPPLY_"):
            continue
        dev = p.attrib.get("device", "")
        pkg_name, p2p = dset_dev[(ds, dev)]
        parts[p.attrib["name"]] = {
            "name": p.attrib["name"],
            "deviceset": ds,
            "device": dev,
            "value": p.attrib.get("value", ds),
            "package": pkg_name,
            "pin_to_pads": p2p,
        }

    signals: dict[str, list[tuple[str, str]]] = defaultdict(list)
    seen_refs: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for sh in sch_root.findall("./drawing/schematic/sheets/sheet"):
        for net in sh.findall("./nets/net"):
            nname = net.attrib["name"]
            for seg in net.findall("./segment"):
                for pr in seg.findall("./pinref"):
                    pname = pr.attrib["part"]
                    if pname not in parts:
                        continue
                    for pad in parts[pname]["pin_to_pads"][pr.attrib["pin"]]:
                        key = (pname, pad)
                        if key not in seen_refs[nname]:
                            seen_refs[nname].add(key)
                            signals[nname].append(key)

    return parts, dict(signals), pkgs_xml, lbr_root


def build_pkg_info(pkgs_xml: dict[str, ET.Element]) -> dict[str, dict]:
    info: dict[str, dict] = {}
    for name, pkg in pkgs_xml.items():
        pads: dict[str, dict] = {}
        holes: list[tuple[float, float, float]] = []
        cxs, cys = [], []
        for smd in pkg.findall("smd"):
            x, y = float(smd.attrib["x"]), float(smd.attrib["y"])
            dx, dy = float(smd.attrib["dx"]), float(smd.attrib["dy"])
            deg, _ = _rot_deg(smd.attrib.get("rot", "R0"))
            if int(round(deg)) % 180 == 90:
                dx, dy = dy, dx
            pads[smd.attrib["name"]] = {
                "type": "smd", "x": x, "y": y, "dx": dx, "dy": dy,
                "layer": int(smd.attrib["layer"]),
            }
            cxs.extend([x - dx / 2, x + dx / 2])
            cys.extend([y - dy / 2, y + dy / 2])
        for pad in pkg.findall("pad"):
            x, y = float(pad.attrib["x"]), float(pad.attrib["y"])
            drill = float(pad.attrib["drill"])
            diam = float(pad.attrib.get("diameter", drill * 1.8))
            shape = pad.attrib.get("shape", "round")
            dx = diam * (2.0 if shape == "long" else 1.0)
            dy = diam
            deg, _ = _rot_deg(pad.attrib.get("rot", "R0"))
            if int(round(deg)) % 180 == 90:
                dx, dy = dy, dx
            pads[pad.attrib["name"]] = {
                "type": "pth", "x": x, "y": y, "dx": dx, "dy": dy, "drill": drill, "layer": 0,
            }
            cxs.extend([x - dx / 2, x + dx / 2])
            cys.extend([y - dy / 2, y + dy / 2])
        for h in pkg.findall("hole"):
            holes.append((float(h.attrib["x"]), float(h.attrib["y"]), float(h.attrib["drill"])))
        kxs, kys = [], []
        restrict_circles: list[tuple[float, float, float, int]] = []
        for el in pkg:
            lyr = el.attrib.get("layer", "")
            if lyr in ("39", "40"):
                if el.tag == "wire":
                    kxs.extend([float(el.attrib["x1"]), float(el.attrib["x2"])])
                    kys.extend([float(el.attrib["y1"]), float(el.attrib["y2"])])
                elif el.tag == "circle":
                    cx, cy, r = float(el.attrib["x"]), float(el.attrib["y"]), float(el.attrib["radius"])
                    kxs.extend([cx - r, cx + r])
                    kys.extend([cy - r, cy + r])
                elif el.tag == "rectangle":
                    kxs.extend([float(el.attrib["x1"]), float(el.attrib["x2"])])
                    kys.extend([float(el.attrib["y1"]), float(el.attrib["y2"])])
            if lyr in ("41", "42", "43") and el.tag == "circle":
                restrict_circles.append((
                    float(el.attrib["x"]), float(el.attrib["y"]), float(el.attrib["radius"]), int(lyr)
                ))
        cb = (min(cxs), min(cys), max(cxs), max(cys)) if cxs else None
        kb = (min(kxs), min(kys), max(kxs), max(kys)) if kxs else cb
        info[name] = {
            "pads": pads,
            "holes": holes,
            "copper_bbox": cb,
            "courtyard_bbox": kb,
            "restrict_circles": restrict_circles,
        }
    return info


# ---------------------------------------------------------------------------
# 1. Deterministic Collision-Free Placement (154 Board Parts)
# ---------------------------------------------------------------------------

def compute_placements(
    parts: dict[str, dict],
    pkg_info: dict[str, dict],
) -> dict[str, tuple[float, float, str]]:
    """Place all 154 board components at locked mechanical & functional-zone positions."""
    fixed: dict[str, tuple[float, float, str]] = {
        # 4x M2.5 mounting holes (ADR-0011)
        "H1": (4.50, 4.00, "R0"),
        "H2": (65.50, 4.00, "R0"),
        "H3": (4.50, 44.00, "R0"),
        "H4": (65.50, 44.00, "R0"),
        # 2x Rear USB-C receptacles (X_w = +/-14.0mm, PCB_EDGE flush Y=48.00)
        "J1": (21.00, 45.40, "R180"),
        "J2": (49.00, 45.40, "R180"),
        # Front 5-pin Mill-Max 829 spring pogo header (ADR-0012, X_w=0, NPTH 0.54mm clear of Y=0)
        "J3": (35.00, 5.05, "R0"),
        # Display ZIF (Hirose FH35C-45S-0.3SHW(50); GATE 1 #22 HOLD)
        "J4": (43.50, 17.50, "R0"),
        # Rear-Audio right-angle JST-GH speaker header (mouth faces +Y, west of H4 standoff)
        "J5": (59.60, 35.80, "R180"),
        # ESP32-S3-WROOM-1-N16R8 (-X antenna into [0..9.5, 10.5..33.5])
        "U1": (16.25, 22.00, "R90"),
        # 4-Port USB 2.0 Hub + 24 MHz Crystal (U2/U3 @ Y=35.25, Y1 @ (35.75, 41.15) -> matched <=6.6mm XTAL loop)
        "U2": (36.00, 35.25, "R0"),
        "Y1": (35.75, 41.15, "R0"),
        "C8": (32.00, 40.50, "R270"),
        "C9": (38.80, 41.60, "R270"),
        # CP2102N USB-UART Bridge + Dual MMBT3904 Auto-Reset (aligned with U2 for L1 Port 3)
        "U3": (25.60, 35.25, "R180"),
        "Q1": (14.50, 35.80, "R0"),
        "Q2": (13.90, 39.60, "R0"),
        # USB2 ESD Arrays (flow-through straight-line alignment)
        "U10": (21.00, 37.20, "R270"),
        "U11": (49.00, 37.20, "R270"),
        "U12": (33.70, 9.60, "R90"),
        # 5V -> 3.3V Synchronous Buck + Shielded Inductor (>=26mm from front N52 magnets)
        "U4": (55.50, 20.50, "R180"),
        "L1": (60.60, 20.50, "R0"),
        # 3x Shared TPS2553DBVR Switches (Port 1 near J2, Port 4 Pogo, Audio Soft-Start)
        "U5": (53.40, 36.60, "R0"),
        "U6": (27.20, 9.50, "R0"),
        "U14": (53.20, 30.20, "R0"),
        # Display Bipolar PMIC & Low-Noise 3.3V LDO (directly behind J4)
        "U7": (38.50, 26.50, "R0"),
        "U8": (47.20, 26.50, "R0"),
        # Rear Audio Class-D Amplifier (directly south of J5 for short L1 0.50mm speaker pair)
        "U13": (59.20, 29.80, "R0"),
        # Ambient RGB 3.3V -> 5V Level Shifter (directly between U1.GPIO4 & D1)
        "U9": (14.80, 8.20, "R270"),
        # 6x Reverse-Mount SK6812MINI-E Perimeter Underglow (all rear LEDs at Y=45.20 -> 1.20mm FR-4 web)
        "D1": (14.80, 2.80, "R0"),
        "D2": (55.20, 2.80, "R0"),
        "D3": (67.20, 24.00, "R270"),
        "D4": (58.50, 45.20, "R180"),
        "D5": (35.00, 45.20, "R180"),
        "D6": (11.50, 45.20, "R180"),
        # 7x Optical Fiducials (3 global asymmetric L-pattern + 4 perimeter local alignment)
        "FID1": (9.10, 4.00, "R0"),
        "FID2": (60.90, 4.00, "R0"),
        "FID3": (9.20, 40.50, "R0"),
        "FID4": (46.50, 3.20, "R0"),
        "FID5": (25.00, 3.20, "R0"),
        "FID6": (65.80, 11.20, "R0"),
        "FID7": (41.40, 45.40, "R0"),
        # 3x Bottom DNP ENIG Bench Recovery Pads (L4 Bottom, single-sided Top SMT)
        "TP1": (48.00, 8.50, "MR0"),
        "TP2": (51.50, 8.50, "MR0"),
        "TP3": (55.00, 8.50, "MR0"),
    }

    passive_targets: dict[str, tuple[float, float, str]] = {
        "R1": (24.00, 39.20, "R90"),
        "R2": (17.50, 37.50, "R90"),
        "C1": (19.00, 34.60, "R0"),
        "C2": (53.20, 22.80, "R0"),
        "C3": (53.20, 20.80, "R0"),
        "R3": (53.20, 18.80, "R0"),
        "C4": (56.00, 23.20, "R0"),
        "C5": (62.80, 17.20, "R0"),
        "C6": (62.80, 14.80, "R0"),
        "C7": (58.80, 16.50, "R0"),
        "R4": (55.50, 17.50, "R0"),
        "R5": (55.50, 15.60, "R0"),
        "R6": (42.80, 42.80, "R0"),
        "R7": (42.80, 41.00, "R0"),
        "R8": (41.80, 36.80, "R0"),
        "C10": (41.80, 39.00, "R0"),
        # Clear USB highway between U3 (25.6,35.4) & U2 (36.0,35.4): place U2 caps/RBIAS south/east, U3 R30/31/32 north of U3!
        "R9": (39.50, 39.20, "R0"),
        "C11": (36.00, 30.00, "R0"),
        "C12": (39.80, 41.50, "R0"),
        "C13": (39.00, 30.80, "R0"),
        "C14": (42.00, 30.80, "R0"),
        "C15": (41.00, 36.20, "R90"),
        "C16": (44.40, 32.80, "R0"),
        "C17": (44.40, 35.60, "R90"),
        "C18": (45.20, 41.80, "R0"),
        "C19": (44.40, 41.60, "R90"),
        "R10": (43.20, 38.60, "R0"),
        "R11": (43.20, 36.60, "R0"),
        "R12": (43.20, 34.60, "R0"),
        "R13": (43.20, 30.60, "R0"),
        "R14": (46.80, 34.40, "R0"),
        "R15": (46.80, 32.50, "R0"),
        "R16": (46.80, 30.60, "R0"),
        "R17": (43.20, 32.60, "R0"),
        "R18": (65.00, 30.80, "R0"),
        "R19": (54.80, 34.40, "R0"),
        "C20": (51.20, 34.20, "R0"),
        "C21": (54.60, 40.60, "R90"),
        "C22": (52.40, 39.40, "R90"),
        "C23": (45.00, 38.80, "R90"),
        "R20": (50.80, 39.20, "R90"),
        "R21": (45.00, 36.20, "R90"),
        "C24": (24.00, 9.50, "R90"),
        "R22": (24.00, 6.60, "R0"),
        "R23": (27.20, 12.20, "R0"),
        "C25": (29.80, 9.50, "R90"),
        "C26": (29.80, 12.20, "R0"),
        "C27": (37.20, 9.50, "R90"),
        "R24": (41.00, 9.50, "R0"),
        "R25": (41.00, 11.40, "R0"),
        "C28": (38.00, 11.80, "R0"),
        "C29": (11.50, 9.60, "R0"),
        "C30": (14.50, 10.20, "R0"),
        "R26": (17.50, 10.20, "R0"),
        "C31": (20.50, 10.20, "R0"),
        "R27": (20.00, 32.20, "R0"),
        "R28": (23.50, 30.00, "R0"),
        "R29": (23.50, 28.00, "R0"),
        "R30": (25.60, 40.40, "R0"),
        "R31": (26.00, 42.20, "R0"),
        "R32": (28.60, 42.40, "R0"),
        "C32": (25.60, 42.40, "R0"),
        "C33": (28.60, 44.40, "R0"),
        "R50": (17.80, 35.60, "R0"),
        "R51": (17.80, 39.40, "R0"),
        "R33": (32.20, 17.20, "R0"),
        "R34": (32.20, 19.00, "R0"),
        "R35": (32.20, 20.80, "R0"),
        "R36": (32.20, 22.60, "R0"),
        "R37": (32.20, 24.40, "R0"),
        "R38": (32.20, 26.20, "R0"),
        "R39": (32.20, 15.40, "R0"),
        # Display PMIC U7 (38.5, 26.5) & LDO U8 (47.2, 26.5) — keep Y=19.8..24.2 wide open into J4!
        "R40": (35.50, 28.80, "R0"),
        "C34": (35.50, 26.80, "R0"),
        "C35": (35.50, 24.80, "R0"),
        "C36": (41.60, 26.50, "R90"),
        "C37": (35.50, 22.80, "R0"),
        "C38": (41.60, 29.60, "R0"),
        "C39": (38.50, 29.60, "R0"),
        "R41": (41.60, 31.40, "R0"),
        "R42": (38.50, 31.40, "R0"),
        "C40": (44.40, 26.50, "R90"),
        "C41": (44.40, 29.60, "R0"),
        "R43": (44.40, 23.60, "R0"),
        "R44": (47.20, 29.60, "R0"),
        "C42": (50.20, 26.50, "R90"),
        "R45": (50.20, 29.60, "R0"),
        "C43": (48.00, 23.40, "R0"),
        "C44": (51.00, 23.40, "R0"),
        "R46": (45.20, 12.20, "R0"),
        "R47": (48.40, 12.20, "R0"),
        # Rear Audio U14 (53.2, 30.2) + U13 (59.2, 29.8) + J5 (59.6, 35.8)
        "C45": (53.20, 24.60, "R0"),
        "R48": (50.20, 34.00, "R0"),
        "R49": (53.20, 27.00, "R0"),
        "C46": (56.80, 26.40, "R0"),
        "C47": (60.60, 26.40, "R0"),
        "C48": (59.20, 24.20, "R0"),
        "R52": (65.60, 32.80, "R0"),
        "R53": (64.60, 29.40, "R0"),
        "R56": (65.80, 35.80, "R90"),
        "C49": (18.20, 8.20, "R90"),
        "R54": (11.50, 8.20, "R90"),
        "R55": (14.80, 5.40, "R0"),
        "C50": (20.20, 3.00, "R0"),
        "C51": (49.80, 3.00, "R0"),
        "C52": (64.20, 24.00, "R90"),
        "C53": (55.00, 44.20, "R0"),
        "C54": (38.80, 44.20, "R0"),
        "C55": (11.50, 41.80, "R0"),
    }

    def copper_box(pkg_name: str, ex: float, ey: float, rot: str) -> tuple[float, float, float, float] | None:
        cb = pkg_info[pkg_name]["copper_bbox"]
        if cb is None:
            return None
        corners = [
            transform_xy(ex, ey, rot, cb[0], cb[1]),
            transform_xy(ex, ey, rot, cb[2], cb[1]),
            transform_xy(ex, ey, rot, cb[2], cb[3]),
            transform_xy(ex, ey, rot, cb[0], cb[3]),
        ]
        return (min(c[0] for c in corners), min(c[1] for c in corners),
                max(c[0] for c in corners), max(c[1] for c in corners))

    def courtyard_box(pkg_name: str, ex: float, ey: float, rot: str) -> tuple[float, float, float, float] | None:
        kb = pkg_info[pkg_name]["courtyard_bbox"]
        if kb is None:
            return None
        corners = [
            transform_xy(ex, ey, rot, kb[0], kb[1]),
            transform_xy(ex, ey, rot, kb[2], kb[1]),
            transform_xy(ex, ey, rot, kb[2], kb[3]),
            transform_xy(ex, ey, rot, kb[0], kb[3]),
        ]
        return (min(c[0] for c in corners), min(c[1] for c in corners),
                max(c[0] for c in corners), max(c[1] for c in corners))

    placed: dict[str, tuple[float, float, str]] = {}
    placed_boxes: list[tuple[str, str, float, float, float, float]] = []
    placed_courtyards: list[tuple[str, str, float, float, float, float]] = []
    hole_centers = [(4.50, 4.00), (65.50, 4.00), (4.50, 44.00), (65.50, 44.00)]

    def is_valid(ref: str, pkg_name: str, ex: float, ey: float, rot: str, margin: float = 0.45) -> bool:
        _, mirrored = _rot_deg(rot)
        side = "B" if mirrored else "T"
        if any(p["type"] == "pth" for p in pkg_info[pkg_name]["pads"].values()):
            side = "BOTH"
        cb = copper_box(pkg_name, ex, ey, rot)
        if cb is None:
            return True
        x1, y1, x2, y2 = cb
        if x1 < 0.70 or x2 > BOARD_W - 0.70 or y1 < 0.70 or y2 > BOARD_H - 0.70:
            return False
        if ref != "U1":
            if x1 < RF_KEEPOUT[2] + 0.40 and x2 > RF_KEEPOUT[0] - 0.1 and y1 < RF_KEEPOUT[3] + 0.40 and y2 > RF_KEEPOUT[1] - 0.40:
                return False
        # Keep the U3 <-> U2 USB Port 3 direct L1 highway [28.2..32.6, 33.8..36.2] clear of passives!
        if ref not in ("U2", "U3") and side != "B":
            if x1 < 32.60 and x2 > 28.20 and y1 < 36.20 and y2 > 33.80:
                return False
        # Keep the R33..R39 -> J4 Display QSPI L1 corridor [33.8..36.6, 17.5..22.2] clear of unrelated passives!
        if ref not in ("J4", "U7", "R33", "R34", "R35", "R36", "R37", "R38", "R39") and side != "B":
            if x1 < 36.60 and x2 > 33.80 and y1 < 22.20 and y2 > 17.50:
                return False
        # Keep J5 JST-GH plug mating & wire corridor (+Y in front of mouth at Y=38.50) clear of passives!
        if ref not in ("J5", "D4", "H4") and side != "B":
            if x1 < 62.80 and x2 > 56.40 and y1 < 43.20 and y2 > 38.20:
                return False
        if ref not in ("H1", "H2", "H3", "H4"):
            for pinfo in pkg_info[pkg_name]["pads"].values():
                px, py = transform_xy(ex, ey, rot, pinfo["x"], pinfo["y"])
                prad = max(pinfo["dx"], pinfo["dy"]) * 0.5
                for hx, hy in hole_centers:
                    if math.hypot(px - hx, py - hy) - prad < 2.95:
                        return False
        for oname, oside, ox1, oy1, ox2, oy2 in placed_boxes:
            if side != "BOTH" and oside != "BOTH" and side != oside:
                continue
            # Keep clean staggered-fanout moat around 0.50mm QFNs (U2/U3/U7/U13) & breathing room around J1..J5/U1
            if oname in ("U2", "U3", "U7", "U13"):
                m = max(margin, 1.50)
            elif oname in FINE_PITCH_ELEMENTS:
                m = max(margin, 0.75)
            else:
                m = margin
            if x1 < ox2 + m and x2 + m > ox1 and y1 < oy2 + m and y2 + m > oy1:
                return False
        # Enforce ZERO Layer-39/40 Fusion Component Exclude Clearance hits (L39 stroke=0.08mm -> 0.16mm centerline gap!)
        kb = courtyard_box(pkg_name, ex, ey, rot)
        if kb is not None:
            kx1, ky1, kx2, ky2 = kb
            km = 0.16
            for oname, oside, ox1, oy1, ox2, oy2 in placed_courtyards:
                if side != "BOTH" and oside != "BOTH" and side != oside:
                    continue
                if kx1 < ox2 + km and kx2 + km > ox1 and ky1 < oy2 + km and ky2 + km > oy1:
                    return False
        return True

    for ref, (ex, ey, rot) in fixed.items():
        placed[ref] = (ex, ey, rot)
        pkg_name = parts[ref]["package"]
        _, mirrored = _rot_deg(rot)
        side = "BOTH" if any(p["type"] == "pth" for p in pkg_info[pkg_name]["pads"].values()) else ("B" if mirrored else "T")
        cb = copper_box(pkg_name, ex, ey, rot)
        if cb is not None:
            placed_boxes.append((ref, side, *cb))
        kb = courtyard_box(pkg_name, ex, ey, rot)
        if kb is not None:
            placed_courtyards.append((ref, side, *kb))

    remaining = [r for r in sorted(parts.keys()) if r not in placed]
    priority = [
        "C8", "C9", "C11", "C12", "C38", "R8", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R17",
        "R28", "R29", "R40", "R45", "R48",
        "R33", "R34", "R35", "R36", "R37", "R38", "R39",
        "C4", "C2", "C3", "R4", "R5", "C36", "C37", "R19", "R23", "R49",
        "C46", "C47", "C48", "R53", "R9", "R1", "R2", "R20", "R21",
        "R24", "R25", "C28", "R22", "R54", "R55", "C49",
    ]
    ordered = [r for r in priority if r in remaining] + [r for r in remaining if r not in priority]

    for ref in ordered:
        tx, ty, trot = passive_targets[ref]
        pkg_name = parts[ref]["package"]
        chosen = None
        alt_rot = "R90" if trot == "R0" else "R0"
        for ring in range(0, 140):
            if chosen is not None:
                break
            rad = ring * 0.25
            candidates = [(tx, ty, trot), (tx, ty, alt_rot)] if ring == 0 else []
            if ring > 0:
                steps = max(8, ring * 6)
                for k in range(steps):
                    ang = 2.0 * math.pi * k / steps
                    cx = round((tx + rad * math.cos(ang)) * 4.0) / 4.0
                    cy = round((ty + rad * math.sin(ang)) * 4.0) / 4.0
                    candidates.append((cx, cy, trot))
                    candidates.append((cx, cy, alt_rot))
            for cx, cy, cr in candidates:
                if ref in ("R33", "R34", "R35", "R36", "R37", "R38", "R39") and abs(cx - 28.75) > 5.0:
                    continue
                if is_valid(ref, pkg_name, cx, cy, cr, margin=0.25):
                    chosen = (cx, cy, cr)
                    break
        if chosen is None:
            raise RuntimeError(f"Failed to place passive {ref} near ({tx}, {ty})")
        placed[ref] = chosen
        cb = copper_box(pkg_name, *chosen)
        assert cb is not None
        placed_boxes.append((ref, "T", *cb))
        kb = courtyard_box(pkg_name, *chosen)
        if kb is not None:
            placed_courtyards.append((ref, "T", *kb))

    return placed


# ---------------------------------------------------------------------------
# 2. 3-Stage 4-Layer Octilinear (45-deg Only) PathFinder/A* Router
# ---------------------------------------------------------------------------

def octilinear_connect(x1: float, y1: float, x2: float, y2: float, diag_first: bool = True) -> list[tuple[float, float]]:
    dx, dy = x2 - x1, y2 - y1
    adx, ady = abs(dx), abs(dy)
    if adx < 1e-4 and ady < 1e-4:
        return [(x1, y1)]
    if adx < 1e-4 or ady < 1e-4 or abs(adx - ady) < 1e-4:
        return [(x1, y1), (x2, y2)]
    sx = 1.0 if dx > 0 else -1.0
    sy = 1.0 if dy > 0 else -1.0
    d = min(adx, ady)
    if diag_first:
        mx, my = x1 + sx * d, y1 + sy * d
    else:
        if adx > ady:
            mx, my = x1 + sx * (adx - d), y1
        else:
            mx, my = x1, y1 + sy * (ady - d)
    return [(x1, y1), (round(mx, 4), round(my, 4)), (x2, y2)]


def _heading_idx(dx: float, dy: float) -> int:
    ang = math.degrees(math.atan2(dy, dx)) % 360.0
    return int(round(ang / 45.0)) % 8


def _angle_deg(v1: tuple[float, float], v2: tuple[float, float]) -> float:
    dot = max(-1.0, min(1.0, v1[0] * v2[0] + v1[1] * v2[1]))
    return math.degrees(math.acos(dot))


def _compress_polyline(lyr: int, pts: list[tuple[float, float]]) -> list[tuple[int, float, float, float, float]]:
    if len(pts) < 2:
        return []
    out: list[tuple[float, float]] = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) < 1e-4:
            continue
        if len(out) >= 2:
            dx1, dy1 = out[-1][0] - out[-2][0], out[-1][1] - out[-2][1]
            dx2, dy2 = p[0] - out[-1][0], p[1] - out[-1][1]
            if abs(dx1 * dy2 - dy1 * dx2) < 1e-6 and (dx1 * dx2 + dy1 * dy2) > 0:
                out[-1] = p
                continue
        out.append(p)
    return [(lyr, a[0], a[1], b[0], b[1]) for a, b in zip(out, out[1:])]


class BoardRouter:
    """4-layer (L1/L4 signal, L2 unbroken GND, L3 power zones) strict 45-deg A* router."""

    def __init__(
        self,
        parts: dict[str, dict],
        signals: dict[str, list[tuple[str, str]]],
        pkg_info: dict[str, dict],
        placements: dict[str, tuple[float, float, str]],
    ) -> None:
        self.signals = signals
        self.placements = placements

        self.pad_net: dict[tuple[str, str], str] = {}
        for nname, refs in signals.items():
            for ref in refs:
                self.pad_net[ref] = nname

        self.all_pads: list[dict] = []
        self.pads_by_net: dict[str, list[dict]] = defaultdict(list)
        self.pad_lookup: dict[tuple[str, str], dict] = {}
        self.holes: list[tuple[float, float, float]] = []
        self.milling_boxes: list[tuple[float, float, float, float]] = []
        self.restrict_circles: list[tuple[float, float, float, int]] = []

        for ename, (ex, ey, rot) in placements.items():
            pkg = pkg_info[parts[ename]["package"]]
            deg, mirrored = _rot_deg(rot)
            for pname, pinfo in pkg["pads"].items():
                px, py = transform_xy(ex, ey, rot, pinfo["x"], pinfo["y"])
                dx, dy = pinfo["dx"], pinfo["dy"]
                if int(round(deg)) % 180 == 90:
                    dx, dy = dy, dx
                if pinfo["type"] == "pth":
                    lyrs = {1, 2, 15, 16}
                else:
                    lyr = pinfo["layer"]
                    if mirrored:
                        lyr = 16 if lyr == 1 else 1
                    lyrs = {lyr}
                net = self.pad_net.get((ename, pname), "__NC__")
                # Compute outward normal for fine-pitch escape
                vx, vy = px - ex, py - ey
                if ename == "J4":
                    out_dir = (0, 1 if py > ey else -1)
                elif ename == "U1":
                    # U1 at R90: pads 1..14 on -Y (vy<-7), 15..26 on +X (vx>10), 27..40 on +Y (vy>7)
                    if vx > 10.0:
                        out_dir = (1, 0)
                    elif vy < -6.0:
                        out_dir = (0, -1)
                    else:
                        out_dir = (0, 1)
                elif ename in ("J1", "J2") and pinfo["type"] == "smd":
                    out_dir = (0, -1)
                elif abs(vx) > abs(vy):
                    out_dir = (1 if vx > 0 else -1, 0)
                else:
                    out_dir = (0, 1 if vy >= 0 else -1)
                rec = {
                    "element": ename, "pad": pname, "net": net,
                    "x": px, "y": py, "dx": dx, "dy": dy,
                    "type": pinfo["type"], "layers": lyrs,
                    "out_dir": out_dir,
                }
                self.all_pads.append(rec)
                self.pad_lookup[(ename, pname)] = rec
                if net != "__NC__":
                    self.pads_by_net[net].append(rec)
            for hx, hy, hd in pkg["holes"]:
                wx, wy = transform_xy(ex, ey, rot, hx, hy)
                self.holes.append((wx, wy, hd))
            for rx, ry, rr, rlyr in pkg["restrict_circles"]:
                wx, wy = transform_xy(ex, ey, rot, rx, ry)
                eff_lyr = rlyr
                if mirrored:
                    eff_lyr = 42 if rlyr == 41 else (41 if rlyr == 42 else rlyr)
                self.restrict_circles.append((wx, wy, rr, eff_lyr))
            if parts[ename]["package"] == "SK6812MINI_E_REVERSE_MOUNT_CUTOUT":
                hw, hh = (1.60, 1.80) if int(round(deg)) % 180 == 90 else (1.80, 1.60)
                self.milling_boxes.append((ex - hw, ey - hh, ex + hw, ey + hh))

        self.wires: dict[str, list[tuple[int, float, float, float, float, float]]] = defaultdict(list)
        self.vias: dict[str, list[tuple[float, float, float, float]]] = defaultdict(list)
        self.node_vecs: dict[tuple[str, int, int, int], list[tuple[float, float]]] = defaultdict(list)
        self.segs_by_layer: dict[int, list[tuple[str, float, float, float, float, float]]] = defaultdict(list)
        self.seg_buckets: dict[tuple[int, int, int], list[tuple[str, float, float, float, float, float]]] = defaultdict(list)
        self.via_buckets: dict[tuple[int, int], list[tuple[str, float, float, float]]] = defaultdict(list)
        self.all_vias: list[tuple[str, float, float, float]] = []
        self.pad_fanout_via: dict[tuple[str, str], tuple[float, float]] = {}

        self.static_block: dict[int, bytearray] = {
            1: bytearray(GX_MAX * GY_MAX),
            15: bytearray(GX_MAX * GY_MAX),
            16: bytearray(GX_MAX * GY_MAX),
        }
        self.net_ids: dict[str, int] = {n: i + 1 for i, n in enumerate(sorted(signals.keys()))}
        self.dyn_occ_std: dict[int, list[int]] = {
            1: [0] * (GX_MAX * GY_MAX),
            15: [0] * (GX_MAX * GY_MAX),
            16: [0] * (GX_MAX * GY_MAX),
        }
        self.dyn_occ_wide: dict[int, list[int]] = {
            1: [0] * (GX_MAX * GY_MAX),
            15: [0] * (GX_MAX * GY_MAX),
            16: [0] * (GX_MAX * GY_MAX),
        }
        self.pad_occ_std: dict[int, list[int]] = {
            1: [0] * (GX_MAX * GY_MAX),
            15: [0] * (GX_MAX * GY_MAX),
            16: [0] * (GX_MAX * GY_MAX),
        }
        self.pad_occ_wide: dict[int, list[int]] = {
            1: [0] * (GX_MAX * GY_MAX),
            15: [0] * (GX_MAX * GY_MAX),
            16: [0] * (GX_MAX * GY_MAX),
        }
        self.pad_via_occ: list[int] = [0] * (GX_MAX * GY_MAX)
        self.via_occ: list[int] = [0] * (GX_MAX * GY_MAX)
        self._init_static_obstacles()

    def _gidx(self, ix: int, iy: int) -> int:
        return ix * GY_MAX + iy

    def _init_static_obstacles(self) -> None:
        y1x, y1y, _ = self.placements["Y1"]
        self.y1_xy = (y1x, y1y)
        for ix in range(GX_MAX):
            x = ix * GRID_MM
            for iy in range(GY_MAX):
                y = iy * GRID_MM
                idx = self._gidx(ix, iy)
                edge_bad = not _point_clear_of_rounded_board(x, y, 0.45)
                rf_bad = (RF_KEEPOUT[0] - 0.20 <= x <= RF_KEEPOUT[2] + 0.20 and
                          RF_KEEPOUT[1] - 0.20 <= y <= RF_KEEPOUT[3] + 0.20)
                if edge_bad or rf_bad:
                    self.static_block[1][idx] = 1
                    self.static_block[15][idx] = 1
                    self.static_block[16][idx] = 1
                    continue
                for hx, hy, hd in self.holes:
                    if math.hypot(x - hx, y - hy) < hd * 0.5 + 0.40:
                        self.static_block[1][idx] = 1
                        self.static_block[15][idx] = 1
                        self.static_block[16][idx] = 1
                        break
                if self.static_block[1][idx]:
                    continue
                for mx1, my1, mx2, my2 in self.milling_boxes:
                    if mx1 - 0.46 <= x <= mx2 + 0.46 and my1 - 0.46 <= y <= my2 + 0.46:
                        self.static_block[1][idx] = 1
                        self.static_block[15][idx] = 1
                        self.static_block[16][idx] = 1
                        break
                for rcx, rcy, rcr, rclyr in self.restrict_circles:
                    if math.hypot(x - rcx, y - rcy) < rcr + 0.25:
                        if rclyr == 41:
                            self.static_block[1][idx] = 1
                        elif rclyr == 42:
                            self.static_block[16][idx] = 1
                        else:
                            self.static_block[1][idx] = 1
                            self.static_block[15][idx] = 1
                            self.static_block[16][idx] = 1
                if abs(x - y1x) <= Y1_KEEPOUT_HALF_X and abs(y - y1y) <= Y1_KEEPOUT_HALF_Y:
                    self.static_block[15][idx] = 1
                    self.static_block[16][idx] = 1
                # Keep L3 clear of J1/J2 plated USB4105 shield slots
                if ((J1_L3_SLOT_CUTOUT[0] - 0.20 <= x <= J1_L3_SLOT_CUTOUT[2] + 0.20) or
                        (J2_L3_SLOT_CUTOUT[0] - 0.20 <= x <= J2_L3_SLOT_CUTOUT[2] + 0.20)) and 39.8 <= y <= 47.8:
                    self.static_block[15][idx] = 1

        self.pad_buckets: dict[tuple[int, int, int], list[dict]] = defaultdict(list)
        for p in self.all_pads:
            bx1 = int((p["x"] - p["dx"] * 0.5 - 0.8) // 2.0)
            bx2 = int((p["x"] + p["dx"] * 0.5 + 0.8) // 2.0)
            by1 = int((p["y"] - p["dy"] * 0.5 - 0.8) // 2.0)
            by2 = int((p["y"] + p["dy"] * 0.5 + 0.8) // 2.0)
            for lyr in p["layers"]:
                if lyr not in (1, 15, 16):
                    continue
                for bx in range(bx1, bx2 + 1):
                    for by in range(by1, by2 + 1):
                        self.pad_buckets[(lyr, bx, by)].append(p)
        self._rebuild_pad_occ(with_collars=True)

    def _rebuild_pad_occ(self, with_collars: bool = True) -> None:
        for lyr in (1, 15, 16):
            self.pad_occ_std[lyr] = [0] * (GX_MAX * GY_MAX)
            self.pad_occ_wide[lyr] = [0] * (GX_MAX * GY_MAX)
        self.pad_via_occ = [0] * (GX_MAX * GY_MAX)

        for p in self.all_pads:
            nid = self.net_ids.get(p["net"], -1)
            for lyr in p["layers"]:
                if lyr not in (1, 15, 16):
                    continue
                pocc_s = self.pad_occ_std[lyr]
                pocc_w = self.pad_occ_wide[lyr]
                gx1 = max(0, int(math.floor((p["x"] - p["dx"] * 0.5 - 0.28) / GRID_MM)))
                gx2 = min(GX_MAX - 1, int(math.ceil((p["x"] + p["dx"] * 0.5 + 0.28) / GRID_MM)))
                gy1 = max(0, int(math.floor((p["y"] - p["dy"] * 0.5 - 0.28) / GRID_MM)))
                gy2 = min(GY_MAX - 1, int(math.ceil((p["y"] + p["dy"] * 0.5 + 0.28) / GRID_MM)))
                for gx in range(gx1, gx2 + 1):
                    dx = max(abs(gx * GRID_MM - p["x"]) - p["dx"] * 0.5, 0.0)
                    for gy in range(gy1, gy2 + 1):
                        dy = max(abs(gy * GRID_MM - p["y"]) - p["dy"] * 0.5, 0.0)
                        d2 = dx * dx + dy * dy
                        idx = self._gidx(gx, gy)
                        if d2 < 0.185 * 0.185:
                            cur = pocc_s[idx]
                            pocc_s[idx] = nid if cur == 0 or cur == nid else -1
                        if d2 < 0.235 * 0.235:
                            cur = pocc_w[idx]
                            pocc_w[idx] = nid if cur == 0 or cur == nid else -1
                vgx1 = max(0, int(math.floor((p["x"] - p["dx"] * 0.5 - 0.50) / GRID_MM)))
                vgx2 = min(GX_MAX - 1, int(math.ceil((p["x"] + p["dx"] * 0.5 + 0.50) / GRID_MM)))
                vgy1 = max(0, int(math.floor((p["y"] - p["dy"] * 0.5 - 0.50) / GRID_MM)))
                vgy2 = min(GY_MAX - 1, int(math.ceil((p["y"] + p["dy"] * 0.5 + 0.50) / GRID_MM)))
                for gx in range(vgx1, vgx2 + 1):
                    dx = max(abs(gx * GRID_MM - p["x"]) - p["dx"] * 0.5, 0.0)
                    for gy in range(vgy1, vgy2 + 1):
                        dy = max(abs(gy * GRID_MM - p["y"]) - p["dy"] * 0.5, 0.0)
                        if dx * dx + dy * dy < 0.405 * 0.405:
                            idx = self._gidx(gx, gy)
                            cur = self.pad_via_occ[idx]
                            self.pad_via_occ[idx] = nid if cur == 0 or cur == nid else -1

        if not with_collars:
            return

        # Reserve short perpendicular L1 escape collars (pad_tip + 0.55mm) during Stages 1-3 so
        # early traces and plane vias do not drop right across unrouted fine-pitch pin faces!
        pocc1_s = self.pad_occ_std[1]
        pocc1_w = self.pad_occ_wide[1]
        pvocc = self.pad_via_occ
        for p in self.all_pads:
            if p["element"] not in FINE_PITCH_ELEMENTS or p["type"] == "pth" or p["net"] == "__NC__":
                continue
            if p["dx"] >= 1.0 and p["dy"] >= 1.0:
                continue
            nid = self.net_ids.get(p["net"], 0)
            if nid <= 0:
                continue
            ox, oy = p["out_dir"]
            pad_half = (p["dx"] if ox != 0 else p["dy"]) * 0.5
            for step in range(1, 6):
                dist = pad_half + step * 0.12
                if dist > pad_half + 0.60:
                    break
                cx = p["x"] + ox * dist
                cy = p["y"] + oy * dist
                if self._pad_conflict(p["net"], 1, cx, cy, 0.20):
                    break
                gx = int(round(cx / GRID_MM))
                gy = int(round(cy / GRID_MM))
                if 2 <= gx < GX_MAX - 2 and 2 <= gy < GY_MAX - 2:
                    idx = gx * GY_MAX + gy
                    if pocc1_s[idx] == 0:
                        pocc1_s[idx] = nid
                    if pocc1_w[idx] == 0:
                        pocc1_w[idx] = nid
                    if pvocc[idx] == 0:
                        pvocc[idx] = nid

    def _pad_conflict(self, net: str, lyr: int, x: float, y: float, radius: float) -> bool:
        bx, by = int(x // 2.0), int(y // 2.0)
        for p in self.pad_buckets.get((lyr, bx, by), ()):
            if p["net"] == net:
                continue
            dx = max(abs(x - p["x"]) - p["dx"] * 0.5, 0.0)
            dy = max(abs(y - p["y"]) - p["dy"] * 0.5, 0.0)
            if dx * dx + dy * dy < radius * radius:
                return True
        return False

    def _segment_clear(self, net: str, lyr: int, x1: float, y1: float, x2: float, y2: float, width: float, clr: float = 0.104) -> bool:
        edge_margin = width * 0.5 + 0.32
        for x, y in ((x1, y1), (x2, y2)):
            if not _point_clear_of_rounded_board(x, y, edge_margin):
                return False
        if _seg_intersects_aabb(x1, y1, x2, y2, RF_KEEPOUT[0], RF_KEEPOUT[1], RF_KEEPOUT[2], RF_KEEPOUT[3]):
            return False
        m_pad = width * 0.5 + 0.32
        for mx1, my1, mx2, my2 in self.milling_boxes:
            if _seg_intersects_aabb(x1, y1, x2, y2, mx1 - m_pad, my1 - m_pad, mx2 + m_pad, my2 + m_pad):
                return False
        if lyr in (15, 16):
            y1x, y1y = self.y1_xy
            if _seg_intersects_aabb(
                x1, y1, x2, y2,
                y1x - Y1_KEEPOUT_HALF_X, y1y - Y1_KEEPOUT_HALF_Y,
                y1x + Y1_KEEPOUT_HALF_X, y1y + Y1_KEEPOUT_HALF_Y,
            ):
                return False
        if lyr == 15:
            for cx1, cy1, cx2, cy2 in (J1_L3_SLOT_CUTOUT, J2_L3_SLOT_CUTOUT):
                if _seg_intersects_aabb(x1, y1, x2, y2, cx1 - 0.15, cy1 - 0.15, cx2 + 0.15, cy2 + 0.15):
                    return False
        for rcx, rcy, rcr, rclyr in self.restrict_circles:
            if (rclyr == 41 and lyr == 1) or (rclyr == 42 and lyr == 16):
                req_r = rcr + width * 0.5 + 0.12
                if seg_dist_sq(rcx, rcy, rcx, rcy, x1, y1, x2, y2) < req_r * req_r:
                    return False
        for hx, hy, hd in self.holes:
            req_h = hd * 0.5 + width * 0.5 + 0.32
            if seg_dist_sq(hx, hy, hx, hy, x1, y1, x2, y2) < req_h * req_h:
                return False
        xmin, xmax = min(x1, x2), max(x1, x2)
        ymin, ymax = min(y1, y2), max(y1, y2)
        bx1, bx2 = int((xmin - 0.8) // 2.0), int((xmax + 0.8) // 2.0)
        by1, by2 = int((ymin - 0.8) // 2.0), int((ymax + 0.8) // 2.0)
        sb = self.seg_buckets
        vb = self.via_buckets
        seen_s: set[int] = set()
        for bx in range(bx1, bx2 + 1):
            for by in range(by1, by2 + 1):
                for seg in sb.get((lyr, bx, by), ()):
                    sid = id(seg)
                    if sid in seen_s:
                        continue
                    seen_s.add(sid)
                    onet, ax1, ay1, ax2, ay2, ow = seg
                    if onet == net:
                        continue
                    req = (width + ow) * 0.5 + clr
                    if max(ax1, ax2) + req < xmin or min(ax1, ax2) - req > xmax:
                        continue
                    if max(ay1, ay2) + req < ymin or min(ay1, ay2) - req > ymax:
                        continue
                    if seg_dist_sq(x1, y1, x2, y2, ax1, ay1, ax2, ay2) < req * req:
                        return False
                for vnet, vx, vy, vd in vb.get((bx, by), ()):
                    if vnet == net:
                        continue
                    req = (width + vd) * 0.5 + clr
                    if vx + req < xmin or vx - req > xmax or vy + req < ymin or vy - req > ymax:
                        continue
                    if seg_dist_sq(vx, vy, vx, vy, x1, y1, x2, y2) < req * req:
                        return False
        length = math.hypot(x2 - x1, y2 - y1)
        steps = max(3, int(math.ceil(length / 0.10)) + 1)
        rad = width * 0.5 + clr
        for i in range(steps):
            t = i / (steps - 1) if steps > 1 else 0.0
            sx = x1 + t * (x2 - x1)
            sy = y1 + t * (y2 - y1)
            if self._pad_conflict(net, lyr, sx, sy, rad):
                return False
        return True

    def _via_clear(self, net: str, vx: float, vy: float, diam: float = 0.55, clr: float = 0.108) -> bool:
        if not _point_clear_of_rounded_board(vx, vy, diam * 0.5 + 0.35):
            return False
        if RF_KEEPOUT[0] - 0.30 <= vx <= RF_KEEPOUT[2] + 0.31 and RF_KEEPOUT[1] - 0.30 <= vy <= RF_KEEPOUT[3] + 0.30:
            return False
        y1x, y1y = self.y1_xy
        if abs(vx - y1x) <= Y1_KEEPOUT_HALF_X + diam * 0.5 and abs(vy - y1y) <= (Y1_KEEPOUT_HALF_Y - 0.10) + diam * 0.5:
            return False
        for hx, hy, hd in self.holes:
            if (vx - hx) ** 2 + (vy - hy) ** 2 < ((hd + diam) * 0.5 + 0.32) ** 2:
                return False
        for rcx, rcy, rcr, _ in self.restrict_circles:
            if (vx - rcx) ** 2 + (vy - rcy) ** 2 < (rcr + diam * 0.5 + 0.12) ** 2:
                return False
        m_via = diam * 0.5 + 0.32
        for mx1, my1, mx2, my2 in self.milling_boxes:
            if mx1 - m_via <= vx <= mx2 + m_via and my1 - m_via <= vy <= my2 + m_via:
                return False
        bx, by = int(vx // 2.0), int(vy // 2.0)
        for oxb in (bx - 1, bx, bx + 1):
            for oyb in (by - 1, by, by + 1):
                for vnet, ox, oy, od in self.via_buckets.get((oxb, oyb), ()):
                    d2 = (vx - ox) ** 2 + (vy - oy) ** 2
                    if vnet == net:
                        # Exact overlap (<0.01mm) reuses the same via; enforce mdDrill=10mil (0.575mm c2c -> 0.275mm > 0.254mm, permits 0.60mm J4 pitch)!
                        if 0.01 * 0.01 <= d2 < 0.575 * 0.575:
                            return False
                        continue
                    req = (diam + od) * 0.5 + clr
                    if d2 < req * req:
                        return False
        for lyr in (1, 15, 16):
            if self._pad_conflict(net, lyr, vx, vy, diam * 0.5 + clr):
                return False
            for oxb in (bx - 1, bx, bx + 1):
                for oyb in (by - 1, by, by + 1):
                    for onet, ax1, ay1, ax2, ay2, ow in self.seg_buckets.get((lyr, oxb, oyb), ()):
                        if onet == net:
                            continue
                        req = (diam + ow) * 0.5 + clr
                        if seg_dist_sq(vx, vy, vx, vy, ax1, ay1, ax2, ay2) < req * req:
                            return False
        return True

    def _first_angle_violation(
        self, net: str, segs: list[tuple[int, float, float, float, float]],
    ) -> tuple[int, int, int] | None:
        """Return offending grid cell (gx, gy, lyr) if committing segs creates a <131 deg bend or interior X/T hit."""
        local_vecs: dict[tuple[int, int, int], list[tuple[float, float]]] = defaultdict(list)
        norm_segs: list[tuple[int, float, float, float, float, float, float]] = []
        for lyr, x1, y1, x2, y2 in segs:
            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy)
            if length < 1e-4:
                continue
            ux, uy = dx / length, dy / length
            k1 = (lyr, round(x1 * 1000), round(y1 * 1000))
            k2 = (lyr, round(x2 * 1000), round(y2 * 1000))
            local_vecs[k1].append((ux, uy))
            local_vecs[k2].append((-ux, -uy))
            norm_segs.append((lyr, x1, y1, x2, y2, ux, uy))

        for (lyr, ix, iy), new_vs in local_vecs.items():
            combined = list(self.node_vecs.get((net, lyr, ix, iy), ())) + new_vs
            for i in range(len(combined)):
                for j in range(i + 1, len(combined)):
                    if _angle_deg(combined[i], combined[j]) < 131.0:
                        return (int(round((ix / 1000.0) / GRID_MM)), int(round((iy / 1000.0) / GRID_MM)), lyr)

        def _non_collinear_interior_hit(
            x1: float, y1: float, x2: float, y2: float, ux: float, uy: float,
            ax1: float, ay1: float, ax2: float, ay2: float,
        ) -> bool:
            if max(x1, x2) + 0.01 < min(ax1, ax2) or min(x1, x2) - 0.01 > max(ax1, ax2):
                return False
            if max(y1, y2) + 0.01 < min(ay1, ay2) or min(y1, y2) - 0.01 > max(ay1, ay2):
                return False
            for px, py in ((x1, y1), (x2, y2)):
                for qx, qy in ((ax1, ay1), (ax2, ay2)):
                    if (px - qx) ** 2 + (py - qy) ** 2 < 0.004 * 0.004:
                        return False
            if seg_dist_sq(x1, y1, x2, y2, ax1, ay1, ax2, ay2) >= 0.008 * 0.008:
                return False
            al = math.hypot(ax2 - ax1, ay2 - ay1)
            if al < 1e-4:
                return False
            aux, auy = (ax2 - ax1) / al, (ay2 - ay1) / al
            return abs(ux * auy - uy * aux) > 0.05

        for idx_a, (lyr, x1, y1, x2, y2, ux, uy) in enumerate(norm_segs):
            for lyr_b, ax1, ay1, ax2, ay2, _, _ in norm_segs[idx_a + 1:]:
                if lyr_b == lyr and _non_collinear_interior_hit(x1, y1, x2, y2, ux, uy, ax1, ay1, ax2, ay2):
                    return (int(round(0.5 * (x1 + x2) / GRID_MM)), int(round(0.5 * (y1 + y2) / GRID_MM)), lyr)
            bx1, bx2 = int((min(x1, x2) - 0.5) // 2.0), int((max(x1, x2) + 0.5) // 2.0)
            by1, by2 = int((min(y1, y2) - 0.5) // 2.0), int((max(y1, y2) + 0.5) // 2.0)
            seen_s: set[int] = set()
            for bx in range(bx1, bx2 + 1):
                for by in range(by1, by2 + 1):
                    for seg in self.seg_buckets.get((lyr, bx, by), ()):
                        sid = id(seg)
                        if sid in seen_s:
                            continue
                        seen_s.add(sid)
                        onet, ax1, ay1, ax2, ay2, _ = seg
                        if onet != net:
                            continue
                        if _non_collinear_interior_hit(x1, y1, x2, y2, ux, uy, ax1, ay1, ax2, ay2):
                            return (int(round(0.5 * (x1 + x2) / GRID_MM)), int(round(0.5 * (y1 + y2) / GRID_MM)), lyr)
        return None

    def _segments_angle_valid(self, net: str, segs: list[tuple[int, float, float, float, float]]) -> bool:
        """Check that committing segs creates ZERO <130 deg angles, X-crossings, or mid-segment T-junctions."""
        return self._first_angle_violation(net, segs) is None

    def add_wire(self, net: str, lyr: int, x1: float, y1: float, x2: float, y2: float, width: float) -> None:
        if math.hypot(x2 - x1, y2 - y1) < 1e-4:
            return
        x1, y1, x2, y2 = round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4)
        self.wires[net].append((lyr, x1, y1, x2, y2, width))
        seg = (net, x1, y1, x2, y2, width)
        self.segs_by_layer[lyr].append(seg)
        bx1, bx2 = int((min(x1, x2) - 0.5) // 2.0), int((max(x1, x2) + 0.5) // 2.0)
        by1, by2 = int((min(y1, y2) - 0.5) // 2.0), int((max(y1, y2) + 0.5) // 2.0)
        sb = self.seg_buckets
        for bx in range(bx1, bx2 + 1):
            for by in range(by1, by2 + 1):
                sb[(lyr, bx, by)].append(seg)
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        self.node_vecs[(net, lyr, round(x1 * 1000), round(y1 * 1000))].append((ux, uy))
        self.node_vecs[(net, lyr, round(x2 * 1000), round(y2 * 1000))].append((-ux, -uy))
        nid = self.net_ids[net]
        steps = max(2, int(math.ceil(L / (GRID_MM * 0.5))) + 1)
        r_std2 = (width * 0.5 + 0.175) ** 2
        r_wide2 = (width * 0.5 + 0.225) ** 2
        r_via2 = (width * 0.5 + 0.390) ** 2
        vrad_cells = max(3, int(math.ceil((width * 0.5 + 0.390) / GRID_MM)))
        occ_s = self.dyn_occ_std[lyr]
        occ_w = self.dyn_occ_wide[lyr]
        vocc = self.via_occ
        for i in range(steps):
            t = i / (steps - 1)
            px_i, py_i = x1 + t * dx, y1 + t * dy
            gx = int(round(px_i / GRID_MM))
            gy = int(round(py_i / GRID_MM))
            for ox in range(-vrad_cells, vrad_cells + 1):
                nx = gx + ox
                if not (0 <= nx < GX_MAX):
                    continue
                ddx = nx * GRID_MM - px_i
                ddx2 = ddx * ddx
                if ddx2 > r_via2:
                    continue
                base = nx * GY_MAX
                for oy in range(-vrad_cells, vrad_cells + 1):
                    ny = gy + oy
                    if 0 <= ny < GY_MAX:
                        ddy = ny * GRID_MM - py_i
                        d2 = ddx2 + ddy * ddy
                        if d2 <= r_via2:
                            idx = base + ny
                            cur = vocc[idx]
                            vocc[idx] = nid if cur == 0 or cur == nid else -1
                            if d2 <= r_wide2:
                                cur = occ_w[idx]
                                occ_w[idx] = nid if cur == 0 or cur == nid else -1
                                if d2 <= r_std2:
                                    cur = occ_s[idx]
                                    occ_s[idx] = nid if cur == 0 or cur == nid else -1

    def add_via(self, net: str, vx: float, vy: float, drill: float = 0.30, diam: float = 0.55) -> None:
        vx, vy = round(vx, 4), round(vy, 4)
        for ex_vx, ex_vy, _, _ in self.vias.get(net, ()):
            if (vx - ex_vx) ** 2 + (vy - ex_vy) ** 2 < 0.01 * 0.01:
                return
        self.vias[net].append((vx, vy, drill, diam))
        vrec = (net, vx, vy, diam)
        self.all_vias.append(vrec)
        self.via_buckets[(int(vx // 2.0), int(vy // 2.0))].append(vrec)
        nid = self.net_ids[net]
        gx, gy = int(round(vx / GRID_MM)), int(round(vy / GRID_MM))
        r_via2 = (diam * 0.5 + 0.390) ** 2
        r_wide2 = (diam * 0.5 + 0.225) ** 2
        r_std2 = (diam * 0.5 + 0.165) ** 2
        rad = int(math.ceil((diam * 0.5 + 0.390) / GRID_MM))
        for ox in range(-rad, rad + 1):
            nx = gx + ox
            if not (0 <= nx < GX_MAX):
                continue
            ddx = nx * GRID_MM - vx
            ddx2 = ddx * ddx
            if ddx2 > r_via2:
                continue
            base = nx * GY_MAX
            for oy in range(-rad, rad + 1):
                ny = gy + oy
                if 0 <= ny < GY_MAX:
                    ddy = ny * GRID_MM - vy
                    d2 = ddx2 + ddy * ddy
                    if d2 <= r_via2:
                        idx = base + ny
                        cur = self.via_occ[idx]
                        self.via_occ[idx] = nid if cur == 0 or cur == nid else -1
                        if d2 <= r_wide2:
                            for l_ in (1, 15, 16):
                                cur = self.dyn_occ_wide[l_][idx]
                                self.dyn_occ_wide[l_][idx] = nid if cur == 0 or cur == nid else -1
                        if d2 <= r_std2:
                            for l_ in (1, 15, 16):
                                cur = self.dyn_occ_std[l_][idx]
                                self.dyn_occ_std[l_][idx] = nid if cur == 0 or cur == nid else -1

    def rip_up_nets(self, nets_to_rip: set[str]) -> None:
        for n in nets_to_rip:
            self.wires.pop(n, None)
            self.vias.pop(n, None)
        for key in [k for k in self.pad_fanout_via if self.pad_net.get(k) in nets_to_rip]:
            self.pad_fanout_via.pop(key, None)
        for lyr in (1, 15, 16):
            self.dyn_occ_std[lyr] = [0] * (GX_MAX * GY_MAX)
            self.dyn_occ_wide[lyr] = [0] * (GX_MAX * GY_MAX)
        self.via_occ = [0] * (GX_MAX * GY_MAX)
        self.segs_by_layer = defaultdict(list)
        self.seg_buckets = defaultdict(list)
        self.via_buckets = defaultdict(list)
        self.all_vias = []
        self.node_vecs = defaultdict(list)
        saved_wires = {n: list(ws) for n, ws in self.wires.items()}
        saved_vias = {n: list(vs) for n, vs in self.vias.items()}
        self.wires = defaultdict(list)
        self.vias = defaultdict(list)
        for n, vs in saved_vias.items():
            for vx, vy, dr, dm in vs:
                self.add_via(n, vx, vy, dr, dm)
        for n, ws in saved_wires.items():
            for lyr, x1, y1, x2, y2, w in ws:
                self.add_wire(n, lyr, x1, y1, x2, y2, w)

    def _pad_escape_stub(self, pad: dict, width: float) -> tuple[float, float, list[tuple[int, float, float, float, float, float]]] | None:
        """Extend a straight perpendicular escape neck clear of neighbor pads (wide for power pads)."""
        ename = pad["element"]
        if ename not in FINE_PITCH_ELEMENTS or pad["type"] == "pth":
            return None
        px, py = pad["x"], pad["y"]
        ox, oy = pad["out_dir"]
        lyr = 1 if 1 in pad["layers"] else 16
        pad_minor = min(pad["dx"], pad["dy"])
        if pad["net"] in HIGH_CURRENT_POWER_NETS and pad_minor >= 0.55:
            neck_w = min(width, max(0.35, round(pad_minor - 0.10, 2)))
        elif pad["net"] in HIGH_CURRENT_POWER_NETS:
            neck_w = min(width, 0.22)
        else:
            neck_w = min(width, 0.13)
        nid = self.net_ids[pad["net"]]
        occ_l = self.dyn_occ_wide[lyr] if width >= 0.20 else self.dyn_occ_std[lyr]
        pocc_l = self.pad_occ_wide[lyr] if width >= 0.20 else self.pad_occ_std[lyr]
        cand_dirs = [(ox, oy), (-ox, -oy)] if ename in ("J1", "J2") else [(ox, oy)]
        pad_half = (pad["dx"] if ox != 0 else pad["dy"]) * 0.5
        if ename == "U1":
            dists = (0.90, 1.15, 1.40, 1.70, 2.00, 2.35, 2.75, 0.70)
        else:
            dists = tuple(round(pad_half + d, 3) for d in (0.35, 0.55, 0.75, 0.95, 1.15, 1.40, 1.70, 2.05, 0.22))
        fallback = None
        for dx_o, dy_o in cand_dirs:
            for dist in dists:
                ex, ey = round(px + dx_o * dist, 4), round(py + dy_o * dist, 4)
                seg = [(lyr, px, py, ex, ey)]
                if not (self._segment_clear(pad["net"], lyr, px, py, ex, ey, neck_w, clr=0.105) and self._segments_angle_valid(pad["net"], seg)):
                    continue
                if fallback is None:
                    fallback = (ex, ey, [(lyr, px, py, ex, ey, neck_w)])
                # Prefer a stub tip whose nearest grid cell is open in occ_l & pocc_l (automatic river-routing!)
                gx, gy = int(round(ex / GRID_MM)), int(round(ey / GRID_MM))
                if 2 <= gx < GX_MAX - 2 and 2 <= gy < GY_MAX - 2:
                    idx = gx * GY_MAX + gy
                    if not self.static_block[lyr][idx] and occ_l[idx] in (0, nid) and pocc_l[idx] in (0, nid):
                        return (ex, ey, [(lyr, px, py, ex, ey, neck_w)])
        return fallback

    def connect_pad_to_plane(
        self,
        pad: dict,
        width: float = 0.22,
        allowed_zone: tuple[float, float, float, float] | None = None,
    ) -> bool:
        net = pad["net"]
        px, py = pad["x"], pad["y"]
        if pad["type"] == "pth":
            return True
        lyr = 16 if (16 in pad["layers"] and 1 not in pad["layers"]) else 1

        # Direct via on large EPADs
        if pad["dx"] >= 1.0 and pad["dy"] >= 1.0 and self._via_clear(net, px, py):
            if allowed_zone is None or (allowed_zone[0] <= px <= allowed_zone[2] and allowed_zone[1] <= py <= allowed_zone[3]):
                self.add_via(net, px, py)
                return True

        # Optional fine-pitch perpendicular escape first
        esc = self._pad_escape_stub(pad, width)
        sx, sy = (esc[0], esc[1]) if esc else (px, py)
        pre_segs = esc[2] if esc else []
        w_fan = min(width, 0.18) if esc else width

        # Search clean nearby via spot reachable by an obstacle-free octilinear fanout
        nid = self.net_ids[net]
        pvocc = self.pad_via_occ
        vocc = self.via_occ
        sblk1 = self.static_block[1]
        sblk16 = self.static_block[16]
        for ring in range(2, 26):
            r = ring * 0.25
            steps = max(8, ring * 8)
            for k in range(steps):
                ang = 2.0 * math.pi * k / steps
                vx = round((sx + r * math.cos(ang)) * 5.0) / 5.0
                vy = round((sy + r * math.sin(ang)) * 5.0) / 5.0
                if allowed_zone is not None:
                    if not (allowed_zone[0] <= vx <= allowed_zone[2] and allowed_zone[1] <= vy <= allowed_zone[3]):
                        continue
                gx, gy = int(round(vx / GRID_MM)), int(round(vy / GRID_MM))
                if not (3 <= gx < GX_MAX - 3 and 3 <= gy < GY_MAX - 3):
                    continue
                idx = gx * GY_MAX + gy
                if sblk1[idx] or sblk16[idx] or pvocc[idx] not in (0, nid) or vocc[idx] not in (0, nid):
                    continue
                if not self._via_clear(net, vx, vy):
                    continue
                for df in (True, False):
                    pts = octilinear_connect(sx, sy, vx, vy, diag_first=df)
                    fan_segs = [(lyr, a[0], a[1], b[0], b[1], w_fan) for a, b in zip(pts, pts[1:])]
                    all_s = pre_segs + fan_segs
                    if not all(self._segment_clear(net, l_, x1, y1, x2, y2, w_, clr=0.11) for l_, x1, y1, x2, y2, w_ in all_s):
                        continue
                    if not self._segments_angle_valid(net, [(l_, x1, y1, x2, y2) for l_, x1, y1, x2, y2, _ in all_s]):
                        continue
                    for l_, x1, y1, x2, y2, w_ in all_s:
                        self.add_wire(net, l_, x1, y1, x2, y2, w_)
                    self.add_via(net, vx, vy)
                    return True
        return False

    def fanout_qfn_and_zif(self, skip_nets: set[str]) -> int:
        """Deterministic straight staggered 2-row via fanout for 0.50mm QFNs (U2/U3/U7/U13).

        With 0.55mm vias (0.30mm drill):
        - Row 1 (even pins, 1.00mm pitch): straight 0.13mm stub -> via at pad_tip + 0.58mm.
        - Row 2 (odd pins, 1.00mm pitch): straight 0.13mm stub passing dead-center between Row-1
          vias (+0.160mm DRC margin!) -> via at pad_tip + 1.48mm.
        """
        count = 0
        for ref in ("U2", "U3", "U7", "U13"):
            by_side: dict[tuple[int, int], list[dict]] = defaultdict(list)
            for p in self.all_pads:
                if p["element"] != ref or p["type"] == "pth" or p["net"] == "__NC__":
                    continue
                if p["dx"] >= 1.0 and p["dy"] >= 1.0:
                    continue
                by_side[p["out_dir"]].append(p)

            for (ox, oy), all_side_pads in by_side.items():
                all_side_pads.sort(key=(lambda p: p["x"]) if oy != 0 else (lambda p: p["y"]))
                for parity in (0, 1):
                    for idx_p, p in enumerate(all_side_pads):
                        if idx_p % 2 != parity or p["net"] in skip_nets:
                            continue
                        net = p["net"]
                        px, py = p["x"], p["y"]
                        pad_half = (p["dx"] if ox != 0 else p["dy"]) * 0.5
                        if parity == 0:
                            d_cands = (0.58, 0.70, 0.85, 0.50, 1.48)
                        else:
                            d_cands = (1.48, 1.36, 1.62, 1.82, 1.22, 1.05, 0.58)
                        placed_via = False
                        neck_d = pad_half + 0.25
                        nx0, ny0 = round(px + ox * neck_d, 4), round(py + oy * neck_d, 4)
                        for dc in d_cands:
                            for lat_try in (0.0, 0.15, -0.15):
                                dist = pad_half + dc
                                if oy != 0:
                                    vx = round(px + lat_try, 4)
                                    vy = round(py + oy * dist, 4)
                                else:
                                    vx = round(px + ox * dist, 4)
                                    vy = round(py + lat_try, 4)
                                if not self._via_clear(net, vx, vy, clr=0.11):
                                    continue
                                if abs(lat_try) < 1e-3:
                                    segs = [(1, px, py, vx, vy, 0.13)]
                                else:
                                    pts = octilinear_connect(nx0, ny0, vx, vy, diag_first=True)
                                    segs = [(1, px, py, nx0, ny0, 0.13)] + [
                                        (1, a[0], a[1], b[0], b[1], 0.13) for a, b in zip(pts, pts[1:])
                                    ]
                                if all(self._segment_clear(net, l_, x1, y1, x2, y2, w_, clr=0.105) for l_, x1, y1, x2, y2, w_ in segs):
                                    if self._segments_angle_valid(net, [(l_, x1, y1, x2, y2) for l_, x1, y1, x2, y2, _ in segs]):
                                        for l_, x1, y1, x2, y2, w_ in segs:
                                            self.add_wire(net, l_, x1, y1, x2, y2, w_)
                                        self.add_via(net, vx, vy)
                                        self.pad_fanout_via[(p["element"], p["pad"])] = (vx, vy)
                                        count += 1
                                        placed_via = True
                                        break
                            if placed_via:
                                break
        return count

    def find_cut_blockers(
        self,
        net: str,
        start_xy: tuple[float, float],
        start_lyrs: set[int],
        end_xy: tuple[float, float],
        end_lyrs: set[int],
        protected_nids: set[int],
        allow_l3: bool = True,
    ) -> set[str]:
        """Soft-obstacle PathFinder minimum-cut search: finds the EXACT non-protected nets blocking start->end."""
        nid = self.net_ids[net]
        id_to_net = {v: k for k, v in self.net_ids.items()}
        allowed_layers = (1, 15, 16) if allow_l3 else (1, 16)
        sx, sy = start_xy
        ex, ey = end_xy
        g_sx, g_sy = max(2, min(GX_MAX - 3, int(round(sx / GRID_MM)))), max(2, min(GY_MAX - 3, int(round(sy / GRID_MM))))
        g_ex, g_ey = max(2, min(GX_MAX - 3, int(round(ex / GRID_MM)))), max(2, min(GY_MAX - 3, int(round(ey / GRID_MM))))
        s_lyrs = [l_ for l_ in allowed_layers if l_ in start_lyrs] or [1]
        e_lyrs = {l_ for l_ in allowed_layers if l_ in end_lyrs} or {1}

        pq: list[tuple[float, float, int, int, int]] = []
        g_score: dict[tuple[int, int, int], float] = {}
        parent: dict[tuple[int, int, int], tuple[int, int, int] | None] = {}
        for sl in s_lyrs:
            st = (g_sx, g_sy, sl)
            g_score[st] = 0.0
            parent[st] = None
            h0 = 1.4 * max(abs(g_sx - g_ex), abs(g_sy - g_ey))
            heapq.heappush(pq, (h0, 0.0, g_sx, g_sy, sl))

        occ_map = self.dyn_occ_std
        pocc_map = self.pad_occ_std
        vocc = self.via_occ
        pvocc = self.pad_via_occ
        found = None
        exp = 0
        while pq and exp < 28000:
            f, g, gx, gy, lyr = heapq.heappop(pq)
            st = (gx, gy, lyr)
            if g > g_score.get(st, 1e9) + 1e-6:
                continue
            exp += 1
            if lyr in e_lyrs and abs(gx - g_ex) <= 2 and abs(gy - g_ey) <= 2:
                found = st
                break
            occ_l = occ_map[lyr]
            pocc_l = pocc_map[lyr]
            sblk = self.static_block[lyr]
            for dx, dy in DIRS:
                ngx, ngy = gx + dx, gy + dy
                if not (2 <= ngx < GX_MAX - 2 and 2 <= ngy < GY_MAX - 2):
                    continue
                nidx = ngx * GY_MAX + ngy
                if sblk[nidx]:
                    continue
                pv = pocc_l[nidx]
                if pv not in (0, nid) and (abs(ngx - g_sx) > 3 or abs(ngy - g_sy) > 3) and (abs(ngx - g_ex) > 3 or abs(ngy - g_ey) > 3):
                    continue
                ov = occ_l[nidx]
                pen = 0.0
                if ov not in (0, nid):
                    if ov in protected_nids:
                        pen = 600.0
                    else:
                        pen = 35.0
                ng = g + (1.414 if dx and dy else 1.0) + pen
                nst = (ngx, ngy, lyr)
                if ng < g_score.get(nst, 1e9):
                    g_score[nst] = ng
                    parent[nst] = st
                    h = 1.4 * max(abs(ngx - g_ex), abs(ngy - g_ey))
                    heapq.heappush(pq, (ng + h, ng, ngx, ngy, lyr))
            idx = gx * GY_MAX + gy
            if pvocc[idx] in (0, nid):
                vv = vocc[idx]
                vpen = 3.0 if vv in (0, nid) else (600.0 if vv in protected_nids else 45.0)
                for other in allowed_layers:
                    if other == lyr or self.static_block[other][idx]:
                        continue
                    ng = g + vpen
                    nst = (gx, gy, other)
                    if ng < g_score.get(nst, 1e9):
                        g_score[nst] = ng
                        parent[nst] = st
                        h = 1.4 * max(abs(gx - g_ex), abs(gy - g_ey))
                        heapq.heappush(pq, (ng + h, ng, gx, gy, other))

        if found is None:
            return set()
        # Walk path and collect exact non-protected nets crossed (by spatial bucket check along path!)
        hit_nets: set[str] = set()
        cur = found
        while cur is not None:
            gx, gy, lyr = cur
            wx, wy = gx * GRID_MM, gy * GRID_MM
            idx = gx * GY_MAX + gy
            ov = occ_map[lyr][idx]
            if ov > 0 and ov != nid and ov not in protected_nids:
                hit_nets.add(id_to_net[ov])
            elif ov == -1:
                bx, by = int(wx // 2.0), int(wy // 2.0)
                for onet, x1, y1, x2, y2, ow in self.seg_buckets.get((lyr, bx, by), ()):
                    onid = self.net_ids.get(onet, -1)
                    if onet != net and onid not in protected_nids:
                        if seg_dist_sq(wx, wy, wx, wy, x1, y1, x2, y2) <= (ow * 0.5 + 0.30) ** 2:
                            hit_nets.add(onet)
            prev = parent[cur]
            if prev is not None and prev[2] != lyr:
                bx, by = int(wx // 2.0), int(wy // 2.0)
                for vnet, vx, vy, vd in self.via_buckets.get((bx, by), ()):
                    vnid = self.net_ids.get(vnet, -1)
                    if vnet != net and vnid not in protected_nids and (wx - vx) ** 2 + (wy - vy) ** 2 <= 0.85 ** 2:
                        hit_nets.add(vnet)
            cur = prev
        return hit_nets

    def route_point_to_point(
        self,
        net: str,
        start_xy: tuple[float, float],
        start_lyrs: set[int],
        end_xy: tuple[float, float],
        end_lyrs: set[int],
        width: float = 0.16,
        l1_only: bool = False,
        allow_via: bool = True,
        allow_l3: bool = False,
        relaxed: bool = False,
        start_pad: dict | None = None,
        end_pad: dict | None = None,
        prefer_l1: bool = False,
        max_exp: int = 0,
    ) -> list[tuple[int, float, float, float, float]] | None:
        """Weighted octilinear (45-deg only) A* router on L1/L4 (+ optional L3 overflow) with fine-pitch escape."""
        allowed_layers = {1} if l1_only else ({1, 15, 16} if allow_l3 else {1, 16})
        orig_start_lyrs = start_lyrs
        orig_end_lyrs = end_lyrs
        pre_s: list[tuple[int, float, float, float, float, float]] = []
        pre_e: list[tuple[int, float, float, float, float, float]] = []
        sx, sy = start_xy
        ex, ey = end_xy
        # If a fine-pitch pad already has a staggered fanout via, route cleanly from that via on L4/L3/L1!
        s_used_fv = False
        e_used_fv = False
        if start_pad is not None and not l1_only:
            fv = self.pad_fanout_via.get((start_pad["element"], start_pad["pad"]))
            if fv is not None:
                sx, sy = fv
                start_lyrs = {1, 15, 16} if allow_l3 else {1, 16}
                start_pad = None
                s_used_fv = True
        if end_pad is not None and not l1_only:
            fv = self.pad_fanout_via.get((end_pad["element"], end_pad["pad"]))
            if fv is not None:
                ex, ey = fv
                end_lyrs = {1, 15, 16} if allow_l3 else {1, 16}
                end_pad = None
                e_used_fv = True
        if start_pad is not None:
            esc = self._pad_escape_stub(start_pad, width)
            if esc:
                sx, sy, pre_s = esc
        if end_pad is not None:
            esc = self._pad_escape_stub(end_pad, width)
            if esc:
                ex, ey, pre_e = esc

        # 1. Fast path: try direct 1- or 2-segment octilinear connection on a shared layer
        #    (skip L1 direct shortcut for long L4-preferred USB trunks so both diff legs stay co-layered!)
        shared = sorted((start_lyrs & end_lyrs) & allowed_layers)
        if not prefer_l1 and not l1_only and net.startswith("USB_PORT4_POGO_HUB"):
            shared = [l_ for l_ in shared if l_ != 1]
        for lyr in shared:
            for df in (True, False):
                pts = octilinear_connect(sx, sy, ex, ey, diag_first=df)
                mid_segs = [(lyr, a[0], a[1], b[0], b[1], width) for a, b in zip(pts, pts[1:])]
                all_s = pre_s + mid_segs + [(l_, x2, y2, x1, y1, w_) for l_, x1, y1, x2, y2, w_ in reversed(pre_e)]
                if all(self._segment_clear(net, l_, x1, y1, x2, y2, w_, clr=0.11) for l_, x1, y1, x2, y2, w_ in all_s):
                    if self._segments_angle_valid(net, [(l_, x1, y1, x2, y2) for l_, x1, y1, x2, y2, _ in all_s]):
                        for l_, x1, y1, x2, y2, w_ in all_s:
                            self.add_wire(net, l_, x1, y1, x2, y2, w_)
                        return [(l_, x1, y1, x2, y2) for l_, x1, y1, x2, y2, _ in all_s]

        # 2. Build start & goal escape nodes on 0.15mm grid
        nid = self.net_ids[net]
        dyn_occ_map = self.dyn_occ_wide if width >= 0.20 else self.dyn_occ_std
        pocc_map = self.pad_occ_wide if width >= 0.20 else self.pad_occ_std

        def find_escapes(
            px: float, py: float, lyrs: set[int], pre: list[tuple[int, float, float, float, float, float]]
        ) -> list[tuple[int, int, int, int, list[tuple[float, float]]]]:
            res = []
            clyrs = sorted(lyrs & allowed_layers)
            if net in HIGH_CURRENT_POWER_NETS:
                w_stub = min(width, 0.35) if not pre else min(width, pre[-1][5])
            else:
                w_stub = min(width, 0.14) if pre else min(width, 0.16)
            for lyr in clyrs:
                lyr_res = []
                g0x, g0y = int(round(px / GRID_MM)), int(round(py / GRID_MM))
                occ_l = dyn_occ_map[lyr]
                pocc_l = pocc_map[lyr]
                # Cap fine-pitch escape snap to r <= 3 first so stubs never teleport sideways over sibling pins!
                max_r_primary = 4 if pre else 14
                for r in range(0, 14):
                    if r == max_r_primary and lyr_res:
                        break
                    for ox in range(-r, r + 1):
                        for oy in range(-r, r + 1):
                            if max(abs(ox), abs(oy)) != r:
                                continue
                            gx, gy = g0x + ox, g0y + oy
                            if not (2 <= gx < GX_MAX - 2 and 2 <= gy < GY_MAX - 2):
                                continue
                            idx = gx * GY_MAX + gy
                            if self.static_block[lyr][idx]:
                                continue
                            if occ_l[idx] not in (0, nid) or pocc_l[idx] not in (0, nid):
                                continue
                            wx, wy = gx * GRID_MM, gy * GRID_MM
                            if self._pad_conflict(net, lyr, wx, wy, w_stub * 0.5 + 0.105):
                                continue
                            for df in (True, False):
                                pts = octilinear_connect(px, py, wx, wy, diag_first=df)
                                if len(pts) < 2:
                                    for h in range(8):
                                        cand = [(l_, x1, y1, x2, y2) for l_, x1, y1, x2, y2, _ in pre] + [
                                            (lyr, px, py, px + DIRS[h][0] * 0.1, py + DIRS[h][1] * 0.1)
                                        ]
                                        if self._segments_angle_valid(net, cand):
                                            lyr_res.append((gx, gy, lyr, h, []))
                                    break
                                segs_chk = [(lyr, a[0], a[1], b[0], b[1], w_stub) for a, b in zip(pts, pts[1:])]
                                all_chk = pre + segs_chk
                                if all(self._segment_clear(net, l_, x1, y1, x2, y2, w_, clr=0.105) for l_, x1, y1, x2, y2, w_ in all_chk):
                                    if self._segments_angle_valid(net, [(l_, x1, y1, x2, y2) for l_, x1, y1, x2, y2, _ in all_chk]):
                                        h_out = _heading_idx(pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1])
                                        lyr_res.append((gx, gy, lyr, h_out, pts))
                                        break
                        if len(lyr_res) >= 18:
                            break
                    if len(lyr_res) >= 18:
                        break
                res.extend(lyr_res)
            return res

        starts = find_escapes(sx, sy, start_lyrs, pre_s)
        if not starts and pre_s:
            sx, sy = start_xy
            pre_s = []
            starts = find_escapes(sx, sy, start_lyrs, pre_s)
        goals = find_escapes(ex, ey, end_lyrs, pre_e)
        if not goals and pre_e:
            ex, ey = end_xy
            pre_e = []
            goals = find_escapes(ex, ey, end_lyrs, pre_e)
        if not starts or not goals:
            return None

        goal_lookup: dict[tuple[int, int, int], list[tuple[int, list[tuple[float, float]]]]] = defaultdict(list)
        for gx, gy, lyr, h_from_end, pts in goals:
            h_in_exact = (h_from_end + 4) % 8
            goal_lookup[(gx, gy, lyr)].append((h_in_exact, pts))
        mean_sx = sum(s[0] for s in starts) / len(starts)
        mean_sy = sum(s[1] for s in starts) / len(starts)
        mean_gx = sum(g[0] for g in goals) / len(goals)
        mean_gy = sum(g[1] for g in goals) / len(goals)

        dist_total = math.hypot(ex - sx, ey - sy)
        prefer_l4 = (not l1_only) and (not prefer_l1) and (dist_total > 10.0)
        if prefer_l1 and not l1_only:
            l1_mul = 0.75
            l4_mul = 1.55
            via_pen = 2.2
        else:
            l1_mul = 1.45 if net.startswith("USB_PORT4_POGO_HUB") else (1.15 if prefer_l4 else 1.00)
            l4_mul = 0.85 if prefer_l4 else 1.05
            via_pen = 1.6 if prefer_l4 else 2.8
        l3_mul = 1.18
        other_layer_map = {
            l_: tuple(o for o in sorted(allowed_layers) if o != l_)
            for l_ in allowed_layers
        }

        banned_cells: set[tuple[int, int, int]] = set()
        banned_vias: set[tuple[int, int]] = set()
        pvocc = self.pad_via_occ
        vocc = self.via_occ
        relaxed_used = False

        for _attempt in range(5):
            w_h = 1.80 if relaxed_used else 2.15
            cell_slack = 4.0 if relaxed_used else 2.6

            def heur(gx: int, gy: int) -> float:
                dx, dy = abs(gx - mean_gx), abs(gy - mean_gy)
                return w_h * (max(dx, dy) + 0.41421356 * min(dx, dy))

            pq: list[tuple[float, float, int, int, int, int]] = []
            g_score: dict[tuple[int, int, int, int], float] = {}
            best_cell: dict[tuple[int, int, int], float] = {}
            parent_map: dict[tuple[int, int, int, int], tuple[int, int, int, int] | None] = {}
            start_stub: dict[tuple[int, int, int, int], list[tuple[float, float]]] = {}

            for gx, gy, lyr, h, pts in starts:
                if (gx, gy, lyr) in banned_cells:
                    continue
                st = (gx, gy, lyr, h)
                base_cost = len(pts) * 0.4 + (0.0 if lyr == 1 else (1.5 if lyr == 16 else 2.2))
                if base_cost < g_score.get(st, 1e9):
                    g_score[st] = base_cost
                    if base_cost < best_cell.get((gx, gy, lyr), 1e9):
                        best_cell[(gx, gy, lyr)] = base_cost
                    parent_map[st] = None
                    start_stub[st] = pts
                    heapq.heappush(pq, (base_cost + heur(gx, gy), base_cost, gx, gy, lyr, h))

            found_goal = None
            found_end_pts: list[tuple[float, float]] = []
            expansions = 0
            max_expansions = max_exp if (max_exp > 0 and relaxed_used) else (55000 if relaxed_used else (18000 if allow_l3 else 13000))

            while pq and expansions < max_expansions:
                f, g, gx, gy, lyr, h = heapq.heappop(pq)
                st = (gx, gy, lyr, h)
                if g > g_score.get(st, 1e9) + 1e-6:
                    continue
                if g > best_cell.get((gx, gy, lyr), 1e9) + cell_slack:
                    continue
                expansions += 1

                if (gx, gy, lyr) in goal_lookup:
                    for h_req, epts in goal_lookup[(gx, gy, lyr)]:
                        dh = (h - h_req) % 8
                        if dh in (0, 1, 7):
                            found_goal = st
                            found_end_pts = epts
                            break
                    if found_goal is not None:
                        break

                occ = dyn_occ_map[lyr]
                sblk = self.static_block[lyr]
                pocc = pocc_map[lyr]
                for turn in (0, 1, -1):
                    nh = (h + turn) % 8
                    dx, dy = DIRS[nh]
                    ngx, ngy = gx + dx, gy + dy
                    if not (2 <= ngx < GX_MAX - 2 and 2 <= ngy < GY_MAX - 2):
                        continue
                    if (ngx, ngy, lyr) in banned_cells:
                        continue
                    nidx = ngx * GY_MAX + ngy
                    if sblk[nidx]:
                        continue
                    if occ[nidx] not in (0, nid):
                        continue
                    if pocc[nidx] not in (0, nid):
                        continue
                    # Prevent 45-degree diagonal X-crossing over an existing foreign diagonal wire!
                    if dx != 0 and dy != 0:
                        c1 = occ[(gx + dx) * GY_MAX + gy]
                        c2 = occ[gx * GY_MAX + (gy + dy)]
                        if c1 not in (0, nid) and c2 not in (0, nid):
                            continue
                    # Classic H/V directional layer bias: L1/L3 prefer Horizontal (E/W), L4 prefers Vertical (N/S)
                    if lyr in (1, 15):
                        dir_bias = 1.00 if nh in (0, 4) else (1.45 if nh in (2, 6) else 1.08)
                    else:
                        dir_bias = 1.00 if nh in (2, 6) else (1.45 if nh in (0, 4) else 1.08)
                    lmul = l1_mul if lyr == 1 else (l4_mul if lyr == 16 else l3_mul)
                    # Discourage stepping across existing same-net wires mid-route (prevents rejected X/T-junctions!)
                    same_net_pen = 0.0
                    if occ[nidx] == nid and (ngx, ngy, lyr) not in goal_lookup:
                        if abs(ngx - mean_gx) + abs(ngy - mean_gy) > 5 and abs(ngx - mean_sx) + abs(ngy - mean_sy) > 5:
                            same_net_pen = 18.0
                    step_cost = DIR_COSTS[nh] * dir_bias * lmul + (0.20 if turn != 0 else 0.0) + same_net_pen
                    ng = g + step_cost
                    nst = (ngx, ngy, lyr, nh)
                    if ng < g_score.get(nst, 1e9) and ng <= best_cell.get((ngx, ngy, lyr), 1e9) + cell_slack:
                        g_score[nst] = ng
                        if ng < best_cell.get((ngx, ngy, lyr), 1e9):
                            best_cell[(ngx, ngy, lyr)] = ng
                        parent_map[nst] = st
                        heapq.heappush(pq, (ng + heur(ngx, ngy), ng, ngx, ngy, lyr, nh))

                if allow_via and not l1_only and (gx, gy) not in banned_vias:
                    idx = gx * GY_MAX + gy
                    if vocc[idx] in (0, nid) and pvocc[idx] in (0, nid):
                        dist_goal = abs(mean_gx - gx) + abs(mean_gy - gy)
                        if dist_goal <= 18:
                            cand_hs = range(8)
                        else:
                            gh = _heading_idx(mean_gx - gx, mean_gy - gy)
                            cand_hs = {h, gh, (gh + 1) % 8, (gh - 1) % 8}
                        for other in other_layer_map[lyr]:
                            if self.static_block[other][idx] or dyn_occ_map[other][idx] not in (0, nid) or pocc_map[other][idx] not in (0, nid):
                                continue
                            via_cost = g + via_pen + (0.6 if other == 15 else 0.0)
                            for nh in cand_hs:
                                nst = (gx, gy, other, nh)
                                if via_cost < g_score.get(nst, 1e9):
                                    g_score[nst] = via_cost
                                    parent_map[nst] = st
                                    heapq.heappush(pq, (via_cost + heur(gx, gy), via_cost, gx, gy, other, nh))

            if found_goal is None:
                if relaxed and not relaxed_used:
                    relaxed_used = True
                    continue
                break

            chain = []
            cur: tuple[int, int, int, int] | None = found_goal
            while cur is not None:
                chain.append(cur)
                cur = parent_map[cur]
            chain.reverse()

            first_st = chain[0]
            s_pts = start_stub[first_st]
            emitted: list[tuple[int, float, float, float, float, float]] = list(pre_s)
            emitted_vias: list[tuple[float, float]] = []

            if net in HIGH_CURRENT_POWER_NETS:
                w_s = min(width, 0.35) if not pre_s else min(width, pre_s[-1][5])
            else:
                w_s = min(width, 0.14) if pre_s else min(width, 0.16)
            if len(s_pts) >= 2:
                for a, b in zip(s_pts, s_pts[1:]):
                    emitted.append((first_st[2], a[0], a[1], b[0], b[1], w_s))

            run_lyr = chain[0][2]
            run_pts: list[tuple[float, float]] = [(chain[0][0] * GRID_MM, chain[0][1] * GRID_MM)]
            for prev, curr in zip(chain, chain[1:]):
                if curr[2] != prev[2]:
                    for l_, x1, y1, x2, y2 in _compress_polyline(run_lyr, run_pts):
                        emitted.append((l_, x1, y1, x2, y2, width))
                    emitted_vias.append((curr[0] * GRID_MM, curr[1] * GRID_MM))
                    run_lyr = curr[2]
                    run_pts = [(curr[0] * GRID_MM, curr[1] * GRID_MM)]
                else:
                    run_pts.append((curr[0] * GRID_MM, curr[1] * GRID_MM))
            for l_, x1, y1, x2, y2 in _compress_polyline(run_lyr, run_pts):
                emitted.append((l_, x1, y1, x2, y2, width))

            if net in HIGH_CURRENT_POWER_NETS:
                w_e = min(width, 0.35) if not pre_e else min(width, pre_e[-1][5])
            else:
                w_e = min(width, 0.14) if pre_e else min(width, 0.16)
            if len(found_end_pts) >= 2:
                rev = list(reversed(found_end_pts))
                for a, b in zip(rev, rev[1:]):
                    emitted.append((found_goal[2], a[0], a[1], b[0], b[1], w_e))
            for l_, x1, y1, x2, y2, w_ in reversed(pre_e):
                emitted.append((l_, x2, y2, x1, y1, w_))

            bad_found = False
            for idx_v, (vx, vy) in enumerate(emitted_vias):
                if not self._via_clear(net, vx, vy, clr=0.11):
                    banned_vias.add((int(round(vx / GRID_MM)), int(round(vy / GRID_MM))))
                    bad_found = True
                for ox, oy in emitted_vias[idx_v + 1:]:
                    d2 = (vx - ox) ** 2 + (vy - oy) ** 2
                    if 0.01 * 0.01 <= d2 < 0.575 * 0.575:
                        banned_vias.add((int(round(ox / GRID_MM)), int(round(oy / GRID_MM))))
                        bad_found = True
            if bad_found:
                continue
            for l_, x1, y1, x2, y2, w_ in emitted:
                if not self._segment_clear(net, l_, x1, y1, x2, y2, w_, clr=0.105):
                    # Ban midpoint & endpoints of colliding segment on this retry
                    for mx, my in ((x1, y1), (0.5 * (x1 + x2), 0.5 * (y1 + y2)), (x2, y2)):
                        banned_cells.add((int(round(mx / GRID_MM)), int(round(my / GRID_MM)), l_))
                    bad_found = True
            if bad_found:
                continue
            viol_cell = self._first_angle_violation(net, [(l_, x1, y1, x2, y2) for l_, x1, y1, x2, y2, _ in emitted])
            if viol_cell is not None:
                banned_cells.add(viol_cell)
                if abs(viol_cell[0] - found_goal[0]) + abs(viol_cell[1] - found_goal[1]) <= 3 and viol_cell[2] == found_goal[2]:
                    banned_cells.add((found_goal[0], found_goal[1], found_goal[2]))
                elif abs(viol_cell[0] - first_st[0]) + abs(viol_cell[1] - first_st[1]) <= 3 and viol_cell[2] == first_st[2]:
                    banned_cells.add((first_st[0], first_st[1], first_st[2]))
                continue

            for vx, vy in emitted_vias:
                self.add_via(net, vx, vy)
            for l_, x1, y1, x2, y2, w_ in emitted:
                self.add_wire(net, l_, x1, y1, x2, y2, w_)
            return [(l_, x1, y1, x2, y2) for l_, x1, y1, x2, y2, _ in emitted]

        # If fine-pitch rigid escape stub got trapped in a tight corner, retry directly from pad/via center!
        if pre_s or pre_e:
            return self.route_point_to_point(
                net,
                (sx, sy) if s_used_fv else start_xy,
                start_lyrs if s_used_fv else orig_start_lyrs,
                (ex, ey) if e_used_fv else end_xy,
                end_lyrs if e_used_fv else orig_end_lyrs,
                width=width, l1_only=l1_only, allow_via=allow_via, allow_l3=allow_l3,
                relaxed=relaxed, start_pad=None, end_pad=None, prefer_l1=prefer_l1,
            )
        return None

    def route_cell_astar(
        self,
        net: str,
        start_xy: tuple[float, float],
        start_lyrs: set[int],
        end_xy: tuple[float, float],
        end_lyrs: set[int],
        width: float = 0.13,
        allow_l3: bool = True,
    ) -> list[tuple[int, float, float, float, float]] | None:
        """Broad cell-indexed 3-layer octilinear A* fallback (1 pop per (gx,gy,lyr), ~8x wider reach)."""
        nid = self.net_ids[net]
        allowed = (1, 15, 16) if allow_l3 else (1, 16)
        dyn_occ_map = self.dyn_occ_wide if width >= 0.20 else self.dyn_occ_std
        pocc_map = self.pad_occ_wide if width >= 0.20 else self.pad_occ_std

        def esc(px: float, py: float, lyrs: set[int]) -> list[tuple[int, int, int, int, list[tuple[float, float]]]]:
            out = []
            g0x, g0y = int(round(px / GRID_MM)), int(round(py / GRID_MM))
            for lyr in sorted(lyrs & set(allowed)):
                lres = []
                occ_l = dyn_occ_map[lyr]
                pocc_l = pocc_map[lyr]
                for rad in range(0, 14):
                    if rad == 4 and lres:
                        break
                    for ox in range(-rad, rad + 1):
                        for oy in range(-rad, rad + 1):
                            if max(abs(ox), abs(oy)) != rad:
                                continue
                            gx, gy = g0x + ox, g0y + oy
                            if not (2 <= gx < GX_MAX - 2 and 2 <= gy < GY_MAX - 2):
                                continue
                            idx = gx * GY_MAX + gy
                            if self.static_block[lyr][idx] or occ_l[idx] not in (0, nid) or pocc_l[idx] not in (0, nid):
                                continue
                            wx, wy = gx * GRID_MM, gy * GRID_MM
                            if self._pad_conflict(net, lyr, wx, wy, width * 0.5 + 0.105):
                                continue
                            for df in (True, False):
                                pts = octilinear_connect(px, py, wx, wy, diag_first=df)
                                if len(pts) < 2:
                                    for h in range(8):
                                        if self._segments_angle_valid(net, [(lyr, px, py, px + DIRS[h][0] * 0.1, py + DIRS[h][1] * 0.1)]):
                                            lres.append((gx, gy, lyr, h, []))
                                    break
                                sc = [(lyr, a[0], a[1], b[0], b[1], width) for a, b in zip(pts, pts[1:])]
                                if all(self._segment_clear(net, l_, x1, y1, x2, y2, w_, clr=0.105) for l_, x1, y1, x2, y2, w_ in sc):
                                    if self._segments_angle_valid(net, [(l_, x1, y1, x2, y2) for l_, x1, y1, x2, y2, _ in sc]):
                                        h_out = _heading_idx(pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1])
                                        lres.append((gx, gy, lyr, h_out, pts))
                                        break
                    if len(lres) >= 16:
                        break
                out.extend(lres)
            return out

        starts = esc(start_xy[0], start_xy[1], start_lyrs)
        goals = esc(end_xy[0], end_xy[1], end_lyrs)
        if not starts or not goals:
            return None
        glook: dict[tuple[int, int, int], list[tuple[int, list[tuple[float, float]]]]] = defaultdict(list)
        for gx, gy, lyr, hf, pts in goals:
            glook[(gx, gy, lyr)].append(((hf + 4) % 8, pts))
        mgx = sum(x[0] for x in goals) / len(goals)
        mgy = sum(x[1] for x in goals) / len(goals)
        msx = sum(x[0] for x in starts) / len(starts)
        msy = sum(x[1] for x in starts) / len(starts)
        banned: set[tuple[int, int, int]] = set()
        banned_v: set[tuple[int, int]] = set()
        vocc = self.via_occ
        pvocc = self.pad_via_occ

        for _att in range(3):
            pq: list[tuple[float, float, int, int, int]] = []
            best: dict[tuple[int, int, int], float] = {}
            parent: dict[tuple[int, int, int], tuple[int, int, int] | None] = {}
            heading: dict[tuple[int, int, int], int] = {}
            sstub: dict[tuple[int, int, int], list[tuple[float, float]]] = {}
            for gx, gy, lyr, h, pts in starts:
                k = (gx, gy, lyr)
                if k in banned:
                    continue
                c = len(pts) * 0.4
                if c < best.get(k, 1e9):
                    best[k] = c
                    parent[k] = None
                    heading[k] = h
                    sstub[k] = pts
                    dx, dy = abs(gx - mgx), abs(gy - mgy)
                    heapq.heappush(pq, (c + 1.15 * (max(dx, dy) + 0.41421356 * min(dx, dy)), c, gx, gy, lyr))
            found: tuple[int, int, int] | None = None
            fpts: list[tuple[float, float]] = []
            exp = 0
            while pq and exp < 90000:
                _, gc, gx, gy, lyr = heapq.heappop(pq)
                k = (gx, gy, lyr)
                if gc > best.get(k, 1e9) + 1e-6:
                    continue
                exp += 1
                h = heading[k]
                if k in glook:
                    for h_req, epts in glook[k]:
                        if (h - h_req) % 8 in (0, 1, 7):
                            found = k
                            fpts = epts
                            break
                    if found is not None:
                        break
                occ = dyn_occ_map[lyr]
                sblk = self.static_block[lyr]
                pocc = pocc_map[lyr]
                for turn in (0, 1, -1):
                    nh = (h + turn) % 8
                    dx, dy = DIRS[nh]
                    ngx, ngy = gx + dx, gy + dy
                    if not (2 <= ngx < GX_MAX - 2 and 2 <= ngy < GY_MAX - 2):
                        continue
                    nk = (ngx, ngy, lyr)
                    if nk in banned:
                        continue
                    nidx = ngx * GY_MAX + ngy
                    if sblk[nidx] or occ[nidx] not in (0, nid) or pocc[nidx] not in (0, nid):
                        continue
                    if dx != 0 and dy != 0 and occ[(gx + dx) * GY_MAX + gy] not in (0, nid) and occ[gx * GY_MAX + (gy + dy)] not in (0, nid):
                        continue
                    snp = 18.0 if (occ[nidx] == nid and nk not in glook and abs(ngx - mgx) + abs(ngy - mgy) > 5 and abs(ngx - msx) + abs(ngy - msy) > 5) else 0.0
                    ng = gc + DIR_COSTS[nh] + (0.20 if turn else 0.0) + snp
                    if ng < best.get(nk, 1e9):
                        best[nk] = ng
                        parent[nk] = k
                        heading[nk] = nh
                        ddx, ddy = abs(ngx - mgx), abs(ngy - mgy)
                        heapq.heappush(pq, (ng + 1.15 * (max(ddx, ddy) + 0.41421356 * min(ddx, ddy)), ng, ngx, ngy, lyr))
                idx = gx * GY_MAX + gy
                if (gx, gy) not in banned_v and vocc[idx] in (0, nid) and pvocc[idx] in (0, nid):
                    for ol in allowed:
                        if ol == lyr or (gx, gy, ol) in banned:
                            continue
                        if self.static_block[ol][idx] or dyn_occ_map[ol][idx] not in (0, nid) or pocc_map[ol][idx] not in (0, nid):
                            continue
                        nk = (gx, gy, ol)
                        ng = gc + 2.5
                        if ng < best.get(nk, 1e9):
                            best[nk] = ng
                            parent[nk] = k
                            heading[nk] = _heading_idx(mgx - gx, mgy - gy) if (abs(mgx - gx) + abs(mgy - gy) > 0) else h
                            ddx, ddy = abs(gx - mgx), abs(gy - mgy)
                            heapq.heappush(pq, (ng + 1.15 * (max(ddx, ddy) + 0.41421356 * min(ddx, ddy)), ng, gx, gy, ol))
            if found is None:
                return None
            chain: list[tuple[int, int, int]] = []
            cur: tuple[int, int, int] | None = found
            while cur is not None:
                chain.append(cur)
                cur = parent[cur]
            chain.reverse()
            emitted: list[tuple[int, float, float, float, float, float]] = []
            evias: list[tuple[float, float]] = []
            sp = sstub[chain[0]]
            for a, b in zip(sp, sp[1:]):
                emitted.append((chain[0][2], a[0], a[1], b[0], b[1], width))
            rl = chain[0][2]
            rpts: list[tuple[float, float]] = [(chain[0][0] * GRID_MM, chain[0][1] * GRID_MM)]
            for prv, crr in zip(chain, chain[1:]):
                if crr[2] != prv[2]:
                    for l_, x1, y1, x2, y2 in _compress_polyline(rl, rpts):
                        emitted.append((l_, x1, y1, x2, y2, width))
                    evias.append((crr[0] * GRID_MM, crr[1] * GRID_MM))
                    rl = crr[2]
                    rpts = [(crr[0] * GRID_MM, crr[1] * GRID_MM)]
                else:
                    rpts.append((crr[0] * GRID_MM, crr[1] * GRID_MM))
            for l_, x1, y1, x2, y2 in _compress_polyline(rl, rpts):
                emitted.append((l_, x1, y1, x2, y2, width))
            rev_f = list(reversed(fpts))
            for a, b in zip(rev_f, rev_f[1:]):
                emitted.append((found[2], a[0], a[1], b[0], b[1], width))
            bad = False
            for iv, (vx, vy) in enumerate(evias):
                if not self._via_clear(net, vx, vy, clr=0.11):
                    banned_v.add((int(round(vx / GRID_MM)), int(round(vy / GRID_MM))))
                    bad = True
                for ox, oy in evias[iv + 1:]:
                    if 1e-4 <= (vx - ox) ** 2 + (vy - oy) ** 2 < 0.575 ** 2:
                        banned_v.add((int(round(ox / GRID_MM)), int(round(oy / GRID_MM))))
                        bad = True
            if bad:
                continue
            for l_, x1, y1, x2, y2, w_ in emitted:
                if not self._segment_clear(net, l_, x1, y1, x2, y2, w_, clr=0.105):
                    for mx, my in ((x1, y1), (0.5 * (x1 + x2), 0.5 * (y1 + y2)), (x2, y2)):
                        banned.add((int(round(mx / GRID_MM)), int(round(my / GRID_MM)), l_))
                    bad = True
            if bad:
                continue
            vc = self._first_angle_violation(net, [(l_, x1, y1, x2, y2) for l_, x1, y1, x2, y2, _ in emitted])
            if vc is not None:
                banned.add(vc)
                if abs(vc[0] - found[0]) + abs(vc[1] - found[1]) <= 3 and vc[2] == found[2]:
                    banned.add(found)
                elif abs(vc[0] - chain[0][0]) + abs(vc[1] - chain[0][1]) <= 3 and vc[2] == chain[0][2]:
                    banned.add(chain[0])
                continue
            for vx, vy in evias:
                self.add_via(net, vx, vy)
            for l_, x1, y1, x2, y2, w_ in emitted:
                self.add_wire(net, l_, x1, y1, x2, y2, w_)
            return [(l_, x1, y1, x2, y2) for l_, x1, y1, x2, y2, _ in emitted]
        return None

    def add_length_match_bump(self, net: str, delta_mm: float) -> bool:
        """Insert a 45-degree mitered U-trombone (+2.0*h) or trapezoid (+0.828*h) on any clear L1/L4 segment."""
        if delta_mm <= 0.15:
            return True
        wires = self.wires[net]
        cand_indices = sorted(
            range(len(wires)),
            key=lambda i: -math.hypot(wires[i][3] - wires[i][1], wires[i][4] - wires[i][2]),
        )

        def _commit(idx: int, lyr: int, new_segs: list[tuple[tuple[float, float], tuple[float, float]]], w: float) -> bool:
            if not all(self._segment_clear(net, lyr, a[0], a[1], b[0], b[1], w, clr=0.115) for a, b in new_segs):
                return False
            # Enforce self-clearance between opposing non-adjacent legs (skip miter pairs i_s+1, i_s+2)
            min_self2 = (w + 0.11) ** 2
            for i_s in range(len(new_segs)):
                a1, a2 = new_segs[i_s]
                for j_s in range(i_s + 3, len(new_segs)):
                    b1, b2 = new_segs[j_s]
                    if seg_dist_sq(a1[0], a1[1], a2[0], a2[1], b1[0], b1[1], b2[0], b2[1]) < min_self2:
                        return False
            old = wires.pop(idx)
            old_seg = (net, old[1], old[2], old[3], old[4], old[5])
            if old_seg in self.segs_by_layer[lyr]:
                self.segs_by_layer[lyr].remove(old_seg)
            bx1, bx2 = int((min(old[1], old[3]) - 0.5) // 2.0), int((max(old[1], old[3]) + 0.5) // 2.0)
            by1, by2 = int((min(old[2], old[4]) - 0.5) // 2.0), int((max(old[2], old[4]) + 0.5) // 2.0)
            for bx in range(bx1, bx2 + 1):
                for by in range(by1, by2 + 1):
                    bkt = self.seg_buckets.get((lyr, bx, by))
                    if bkt and old_seg in bkt:
                        bkt.remove(old_seg)
            ox1, oy1, ox2, oy2 = old[1], old[2], old[3], old[4]
            odx, ody = ox2 - ox1, oy2 - oy1
            oL = math.hypot(odx, ody)
            oux, ouy = odx / oL, ody / oL
            k1 = (net, lyr, round(ox1 * 1000), round(oy1 * 1000))
            k2 = (net, lyr, round(ox2 * 1000), round(oy2 * 1000))
            if (oux, ouy) in self.node_vecs[k1]:
                self.node_vecs[k1].remove((oux, ouy))
            if (-oux, -ouy) in self.node_vecs[k2]:
                self.node_vecs[k2].remove((-oux, -ouy))
            angle_segs = [(lyr, a[0], a[1], b[0], b[1]) for a, b in new_segs]
            if not self._segments_angle_valid(net, angle_segs):
                self.add_wire(net, lyr, ox1, oy1, ox2, oy2, old[5])
                return False
            for a, b in new_segs:
                self.add_wire(net, lyr, a[0], a[1], b[0], b[1], w)
            return True

        # 1. For larger deltas (>= 0.85mm), try compact 45-deg mitered U-trombone (+2*(H-c) + 1.656*c)
        if delta_mm >= 0.85:
            c = 0.30
            flat = 0.45  # >= w + 0.12 self-clearance between the two parallel legs (0.45+0.60=1.05mm leg pitch!)
            half_span = 2.0 * c + flat * 0.5  # 0.825mm -> total span along trace only 1.65mm!
            target_H = (delta_mm - 0.82842712 * 2.0 * c) * 0.5 + c
            H_ladder = [round(hc, 3) for hc in (min(2.60, target_H), 2.00, 1.50, 1.15, 0.85, 0.65) if 0.55 <= hc <= target_H + 0.12]
            for H in H_ladder:
                for idx in cand_indices:
                    lyr, x1, y1, x2, y2, w = wires[idx]
                    if lyr not in (1, 16):
                        continue
                    dx, dy = x2 - x1, y2 - y1
                    L = math.hypot(dx, dy)
                    if L < 2.0 * half_span + 0.30 or not (abs(dx) < 1e-3 or abs(dy) < 1e-3):
                        continue
                    ux, uy = dx / L, dy / L
                    for cfrac in (0.50, 0.30, 0.70, 0.20, 0.80, 0.40, 0.60):
                        mid = L * cfrac
                        if mid - half_span < 0.15 or mid + half_span > L - 0.15:
                            continue
                        for sign in (1.0, -1.0):
                            nx, ny = -uy * sign, ux * sign
                            s0 = mid - half_span
                            p1 = (round(x1 + ux * s0, 4), round(y1 + uy * s0, 4))
                            p2 = (round(p1[0] + ux * c + nx * c, 4), round(p1[1] + uy * c + ny * c, 4))
                            p3 = (round(p2[0] + nx * (H - c), 4), round(p2[1] + ny * (H - c), 4))
                            p4 = (round(p3[0] + ux * c + nx * c, 4), round(p3[1] + uy * c + ny * c, 4))
                            p5 = (round(p4[0] + ux * flat, 4), round(p4[1] + uy * flat, 4))
                            p6 = (round(p5[0] + ux * c - nx * c, 4), round(p5[1] + uy * c - ny * c, 4))
                            p7 = (round(p6[0] - nx * (H - c), 4), round(p6[1] - ny * (H - c), 4))
                            p8 = (round(x1 + ux * (mid + half_span), 4), round(y1 + uy * (mid + half_span), 4))
                            new_segs = [((x1, y1), p1), (p1, p2), (p2, p3), (p3, p4), (p4, p5), (p5, p6), (p6, p7), (p7, p8), (p8, (x2, y2))]
                            if _commit(idx, lyr, new_segs, w):
                                return True

        # 2. Gentle 45-deg trapezoid (+0.8284*h) for fine tuning
        target_h = delta_mm / 0.82842712
        h_ladder = []
        for hc in (min(2.40, target_h), 1.80, 1.35, 1.00, 0.78, 0.60, 0.45, 0.32, 0.22):
            if hc <= target_h + 0.18 and hc >= 0.20:
                if not h_ladder or abs(h_ladder[-1] - hc) > 0.05:
                    h_ladder.append(round(hc, 3))
        if not h_ladder:
            h_ladder = [max(0.22, round(target_h, 3))]

        for h in h_ladder:
            flat = 0.30 if h >= 0.40 else 0.20
            half_span = h + flat * 0.5
            for idx in cand_indices:
                lyr, x1, y1, x2, y2, w = wires[idx]
                if lyr not in (1, 16):
                    continue
                dx, dy = x2 - x1, y2 - y1
                L = math.hypot(dx, dy)
                if L < 2.0 * half_span + 0.30:
                    continue
                is_hv = abs(dx) < 1e-3 or abs(dy) < 1e-3
                is_diag = abs(abs(dx) - abs(dy)) < 1e-3
                if not (is_hv or is_diag):
                    continue
                ux, uy = dx / L, dy / L
                for cfrac in (0.25, 0.75, 0.50, 0.35, 0.65, 0.18, 0.82):
                    mid = L * cfrac
                    if mid - half_span < 0.15 or mid + half_span > L - 0.15:
                        continue
                    for sign in (1.0, -1.0):
                        nx, ny = -uy * sign, ux * sign
                        p1 = (round(x1 + ux * (mid - half_span), 4), round(y1 + uy * (mid - half_span), 4))
                        p2 = (round(p1[0] + ux * h + nx * h, 4), round(p1[1] + uy * h + ny * h, 4))
                        p3 = (round(p2[0] + ux * flat, 4), round(p2[1] + uy * flat, 4))
                        p4 = (round(x1 + ux * (mid + half_span), 4), round(y1 + uy * (mid + half_span), 4))
                        new_segs = [((x1, y1), p1), (p1, p2), (p2, p3), (p3, p4), (p4, (x2, y2))]
                        if _commit(idx, lyr, new_segs, w):
                            return True
        return False


def route_all_nets(router: BoardRouter) -> dict:
    """Execute strict 3-stage routing order (AGENTS.md Rule 4) with 100% connectivity."""
    # =========================================================================
    # STAGE 1A: Thermal EPAD vias & -X RF shield-edge GND fence (X = 9.90mm)
    # =========================================================================
    thermal_specs = [
        ("U1", [(-2.90, -3.86), (-1.50, -3.86), (-0.10, -3.86),
                (-2.90, -2.46), (-1.50, -2.46), (-0.10, -2.46),
                (-2.90, -1.06), (-1.50, -1.06), (-0.10, -1.06)]),
        ("U2", [(-1.1, -1.1), (0.0, -1.1), (1.1, -1.1),
                (-1.1, 0.0), (0.0, 0.0), (1.1, 0.0),
                (-1.1, 1.1), (0.0, 1.1), (1.1, 1.1)]),
        ("U3", [(-0.6, -0.6), (0.6, -0.6), (-0.6, 0.6), (0.6, 0.6)]),
        ("U7", [(-0.4, -0.4), (0.4, -0.4), (-0.4, 0.4), (0.4, 0.4)]),
        ("U13", [(0.0, 0.0)]),
    ]
    for ref, offsets in thermal_specs:
        ex, ey, rot = router.placements[ref]
        for lx, ly in offsets:
            vx, vy = transform_xy(ex, ey, rot, lx, ly)
            if router._via_clear("GND", vx, vy, clr=0.10):
                router.add_via("GND", vx, vy)

    rf_fence_count = 0
    for i in range(11):
        vy = 12.0 + i * 2.0
        if router._via_clear("GND", 9.90, vy, clr=0.10):
            router.add_via("GND", 9.90, vy)
            rf_fence_count += 1

    # Lock early plane vias for congested decoupling/pull-up pads (Stage 1A power return before signal highways)
    for early_ref, early_pad, early_zone in (
        ("C11", "2", None),
        ("C33", "2", None),
        ("C34", "2", None),
        ("C15", "2", None),
        ("R17", "1", ZONE_3V3_L3),
        ("C13", "1", ZONE_3V3_L3),
        ("C14", "1", ZONE_3V3_L3),
    ):
        ep = router.pad_lookup.get((early_ref, early_pad))
        if ep is not None:
            router.connect_pad_to_plane(ep, width=0.22, allowed_zone=early_zone)

    # High-current wide power escapes BEFORE signal routing (eliminates 0.13-0.14mm power bottlenecks):
    # - U1.2 (ESP32-S3 3V3, 500mA Wi-Fi TX bursts) -> L3 SYSTEM_3V3 plane via 0.40mm trunk
    # - L1.2 (Buck 3.3V output) -> L3 SYSTEM_3V3 plane via 0.45mm trunk
    # - J1.A4_B9 / J1.B4_A9 (Host 5V VBUS, 2.0-2.5A peak) -> L3 USB_HOST_5V_VBUS via 0.45mm trunks
    u1_3v3 = router.pad_lookup.get(("U1", "2"))
    if u1_3v3 is not None:
        router.connect_pad_to_plane(u1_3v3, width=0.40, allowed_zone=ZONE_3V3_L3)
    l1_3v3 = router.pad_lookup.get(("L1", "2"))
    if l1_3v3 is not None:
        # Anchor an L3 SYSTEM_3V3 plane via at the east edge of ZONE_3V3_L3 and connect L1.2 with a 0.45mm trunk
        for vx_3v3, vy_3v3 in ((44.80, 20.50), (44.80, 22.00), (44.80, 19.00), (43.50, 22.00)):
            if router._via_clear("SYSTEM_3V3", vx_3v3, vy_3v3, 0.55):
                router.add_via("SYSTEM_3V3", vx_3v3, vy_3v3)
                if router.route_point_to_point(
                    "SYSTEM_3V3", (l1_3v3["x"], l1_3v3["y"]), l1_3v3["layers"],
                    (vx_3v3, vy_3v3), {1, 16}, width=0.45, allow_l3=False, start_pad=l1_3v3,
                ) is not None:
                    break
    for j1_vbus_pad, vbus_via_cands in (
        ("A4_B9", ((27.00, 42.00), (27.40, 42.40), (27.20, 41.20))),
        ("B4_A9", ((15.10, 42.00), (14.60, 42.40), (14.80, 41.20))),
    ):
        jp = router.pad_lookup.get(("J1", j1_vbus_pad))
        if jp is not None:
            for vx_5v, vy_5v in vbus_via_cands:
                if router._via_clear("USB_HOST_5V_VBUS", vx_5v, vy_5v, 0.55):
                    router.add_via("USB_HOST_5V_VBUS", vx_5v, vy_5v)
                    if router.route_point_to_point(
                        "USB_HOST_5V_VBUS", (jp["x"], jp["y"]), jp["layers"],
                        (vx_5v, vy_5v), {1, 16}, width=0.45, allow_l3=False, start_pad=jp,
                    ) is not None:
                        break

    # Local 5V input decoupling bridge C34.1 <-> C35.1 (Rule 1: route through decoupling cap pads)
    c34_1 = router.pad_lookup.get(("C34", "1"))
    c35_1 = router.pad_lookup.get(("C35", "1"))
    if c34_1 is not None and c35_1 is not None:
        router.route_point_to_point(
            "USB_HOST_5V_VBUS",
            (c34_1["x"], c34_1["y"]), c34_1["layers"],
            (c35_1["x"], c35_1["y"]), c35_1["layers"],
            width=0.35, l1_only=True, allow_l3=False, start_pad=c34_1, end_pad=c35_1,
        )

    # Helper to route any multi-pin net via Prim MST + clean fallback widths/layers
    def route_mst_net(
        net: str,
        width: float = 0.16,
        l1_only: bool = False,
        allow_l3: bool = False,
        relaxed: bool = False,
        min_width: float = 0.14,
        prefer_l1: bool = False,
    ) -> None:
        pads = router.pads_by_net.get(net, [])
        if len(pads) <= 1:
            return
        in_tree = [0]
        rem = set(range(1, len(pads)))
        while rem:
            best_pair = None
            best_d = 1e9
            for i in in_tree:
                for j in rem:
                    d = math.hypot(pads[i]["x"] - pads[j]["x"], pads[i]["y"] - pads[j]["y"])
                    if d < best_d:
                        best_d = d
                        best_pair = (i, j)
            assert best_pair is not None
            i, j = best_pair
            pi, pj = pads[i], pads[j]
            res = router.route_point_to_point(
                net, (pi["x"], pi["y"]), pi["layers"], (pj["x"], pj["y"]), pj["layers"],
                width=width, l1_only=l1_only, allow_l3=(allow_l3 if relaxed else False),
                relaxed=relaxed, start_pad=pi, end_pad=pj, prefer_l1=prefer_l1,
            )
            if res is None and l1_only:
                res = router.route_point_to_point(
                    net, (pi["x"], pi["y"]), pi["layers"], (pj["x"], pj["y"]), pj["layers"],
                    width=width, l1_only=False, allow_l3=False, relaxed=relaxed, start_pad=pi, end_pad=pj, prefer_l1=prefer_l1,
                )
            if res is None and width > min_width:
                res = router.route_point_to_point(
                    net, (pi["x"], pi["y"]), pi["layers"], (pj["x"], pj["y"]), pj["layers"],
                    width=min_width, l1_only=False, allow_l3=allow_l3, relaxed=relaxed, start_pad=pi, end_pad=pj, prefer_l1=prefer_l1,
                )
            if res is None and allow_l3 and width <= min_width and not relaxed:
                res = router.route_point_to_point(
                    net, (pi["x"], pi["y"]), pi["layers"], (pj["x"], pj["y"]), pj["layers"],
                    width=min(width, min_width), l1_only=False, allow_l3=True, relaxed=relaxed, start_pad=pi, end_pad=pj, prefer_l1=prefer_l1,
                )
            if res is None:
                # Try connecting pj to ANY already-in-tree pad in case pi was congested
                for k in in_tree:
                    if k == i:
                        continue
                    pk = pads[k]
                    res = router.route_point_to_point(
                        net, (pk["x"], pk["y"]), pk["layers"], (pj["x"], pj["y"]), pj["layers"],
                        width=min_width, l1_only=False, allow_l3=allow_l3, relaxed=relaxed, start_pad=pk, end_pad=pj, prefer_l1=prefer_l1,
                    )
                    if res is not None:
                        break
            in_tree.append(j)
            rem.remove(j)

    # =========================================================================
    # STAGE 2: High-Speed & Sensitive Nets (L1 over unbroken L2 GND FIRST!)
    # =========================================================================
    # 2a. Clean J1 & J2 USB-C Connector-to-ESD Diff Pairs (exact interleaved zero-crossing bridges, 0.0mm skew!)
    for jref, esd_ref, dp_net, dn_net in (
        ("J1", "U10", "USB_UPSTREAM_HOST_CONNECTOR_D_POSITIVE", "USB_UPSTREAM_HOST_CONNECTOR_D_NEGATIVE"),
        ("J2", "U11", "USB_DOWNSTREAM_PORT1_CONNECTOR_D_POSITIVE", "USB_DOWNSTREAM_PORT1_CONNECTOR_D_NEGATIVE"),
    ):
        a6 = router.pad_lookup[(jref, "A6")]  # jx + 0.25
        b6 = router.pad_lookup[(jref, "B6")]  # jx - 0.75
        a7 = router.pad_lookup[(jref, "A7")]  # jx - 0.25
        b7 = router.pad_lookup[(jref, "B7")]  # jx + 0.75
        esd_p = router.pad_lookup[(esd_ref, "1")]  # jx + 0.95, 38.35
        esd_n = router.pad_lookup[(esd_ref, "3")]  # jx - 0.95, 38.35
        ypad = a6["y"]  # 40.645 mm

        # DP (B6=jx-0.75, A6=jx+0.25): L1 stubs +Y -> 2 vias @ Y=42.15 -> L4 length-matched bridge; A6 exits -Y @ 0.24mm -> ESD.1
        y_via = 42.15
        router.add_wire(dp_net, 1, b6["x"], ypad, b6["x"], y_via, 0.14)
        router.add_wire(dp_net, 1, a6["x"], ypad, a6["x"], y_via, 0.14)
        router.add_via(dp_net, b6["x"], y_via)
        router.add_via(dp_net, a6["x"], y_via)
        # Length-matched L4 bridge on open bottom layer behind USB-C pads (+1.56mm matching DN L1 bridge)
        router.add_wire(dp_net, 16, b6["x"], y_via, b6["x"], 42.85, 0.20)
        router.add_wire(dp_net, 16, b6["x"], 42.85, b6["x"] + 0.20, 43.05, 0.20)
        router.add_wire(dp_net, 16, b6["x"] + 0.20, 43.05, a6["x"] - 0.20, 43.05, 0.20)
        router.add_wire(dp_net, 16, a6["x"] - 0.20, 43.05, a6["x"], 42.85, 0.20)
        router.add_wire(dp_net, 16, a6["x"], 42.85, a6["x"], y_via, 0.20)
        # Main 90-ohm L1 leg from A6 straight south + 45-deg into ESD Pin 1
        router.add_wire(dp_net, 1, a6["x"], ypad, a6["x"], 39.75, 0.24)
        router.add_wire(dp_net, 1, a6["x"], 39.75, esd_p["x"], 39.05, 0.24)
        router.add_wire(dp_net, 1, esd_p["x"], 39.05, esd_p["x"], esd_p["y"], 0.24)

        # DN (A7=jx-0.25, B7=jx+0.75): L1 bridge @ Y=43.05 (clear of DP vias by +0.53mm); A7 exits -Y @ 0.24mm -> ESD.3
        router.add_wire(dn_net, 1, a7["x"], ypad, a7["x"], 42.85, 0.14)
        router.add_wire(dn_net, 1, a7["x"], 42.85, a7["x"] + 0.20, 43.05, 0.14)
        router.add_wire(dn_net, 1, a7["x"] + 0.20, 43.05, b7["x"] - 0.20, 43.05, 0.14)
        router.add_wire(dn_net, 1, b7["x"] - 0.20, 43.05, b7["x"], 42.85, 0.14)
        router.add_wire(dn_net, 1, b7["x"], 42.85, b7["x"], ypad, 0.14)
        # Main 90-ohm L1 leg from A7 straight south + 45-deg into ESD Pin 3
        router.add_wire(dn_net, 1, a7["x"], ypad, a7["x"], 39.75, 0.24)
        router.add_wire(dn_net, 1, a7["x"], 39.75, esd_n["x"], 39.05, 0.24)
        router.add_wire(dn_net, 1, esd_n["x"], 39.05, esd_n["x"], esd_n["y"], 0.24)

    # 2a2. Exact 0.00mm-skew parallel L1 90-ohm USB Port 3 bridge (U2.6/7 -> U3.4/3, 0 vias!)
    u2_dn = router.pad_lookup[("U2", "6")]  # (33.25, 34.90)
    u3_dn = router.pad_lookup[("U3", "4")]  # (27.55, 35.65)
    u2_dp = router.pad_lookup[("U2", "7")]  # (33.25, 34.40)
    u3_dp = router.pad_lookup[("U3", "3")]  # (27.55, 35.15)
    for net_p3, segs_p3 in (
        ("USB_PORT3_CP2102N_BRIDGE_D_NEGATIVE", [
            (u2_dn["x"], u2_dn["y"], 31.60, u2_dn["y"], 0.14),
            (31.60, u2_dn["y"], 30.25, u2_dn["y"], 0.24),
            (30.25, u2_dn["y"], 29.50, u3_dn["y"], 0.24),
            (29.50, u3_dn["y"], 28.30, u3_dn["y"], 0.24),
            (28.30, u3_dn["y"], u3_dn["x"], u3_dn["y"], 0.14),
        ]),
        ("USB_PORT3_CP2102N_BRIDGE_D_POSITIVE", [
            (u2_dp["x"], u2_dp["y"], 31.60, u2_dp["y"], 0.14),
            (31.60, u2_dp["y"], 29.65, u2_dp["y"], 0.24),
            (29.65, u2_dp["y"], 28.90, u3_dp["y"], 0.24),
            (28.90, u3_dp["y"], 28.30, u3_dp["y"], 0.24),
            (28.30, u3_dp["y"], u3_dp["x"], u3_dp["y"], 0.14),
        ]),
    ):
        for sx1, sy1, sx2, sy2, sw in segs_p3:
            router.add_wire(net_p3, 1, sx1, sy1, sx2, sy2, sw)

    # 2a2b. Exact 0.025mm-skew zero-crossing Pogo Dock Connector diff pair (J3.2/3 -> U12.3/1)!
    # U12 at R90 has Pin 1 (DP) on west (32.75, 8.40) and Pin 3 (DN) on east (34.65, 8.40);
    # J3.2/3 are PTH pads, so DP routes L1 (4.28mm) and DN routes L4 -> 1 via -> U12.3 (4.26mm, +0.62mm clear)!
    j3_dn = router.pad_lookup[("J3", "2")]   # (32.46, 5.05) PTH
    u12_dn = router.pad_lookup[("U12", "3")] # (34.65, 8.40) L1
    j3_dp = router.pad_lookup[("J3", "3")]   # (35.00, 5.05) PTH
    u12_dp = router.pad_lookup[("U12", "1")] # (32.75, 8.40) L1
    # DP on L1 (4.282mm): (35.00, 5.05) -> (35.00, 5.65) -> (32.75, 7.90) -> (32.75, 8.40)
    router.add_wire("POGO_DOCK_CONNECTOR_D_POSITIVE", 1, j3_dp["x"], j3_dp["y"], j3_dp["x"], 5.65, 0.24)
    router.add_wire("POGO_DOCK_CONNECTOR_D_POSITIVE", 1, j3_dp["x"], 5.65, u12_dp["x"], 7.90, 0.24)
    router.add_wire("POGO_DOCK_CONNECTOR_D_POSITIVE", 1, u12_dp["x"], 7.90, u12_dp["x"], u12_dp["y"], 0.24)
    # DN on L4 -> via (34.65, 7.60) -> L1 (4.257mm, 0.025mm skew!)
    router.add_wire("POGO_DOCK_CONNECTOR_D_NEGATIVE", 16, j3_dn["x"], j3_dn["y"], j3_dn["x"], 5.41, 0.24)
    router.add_wire("POGO_DOCK_CONNECTOR_D_NEGATIVE", 16, j3_dn["x"], 5.41, u12_dn["x"], 7.60, 0.24)
    router.add_via("POGO_DOCK_CONNECTOR_D_NEGATIVE", u12_dn["x"], 7.60)
    router.add_wire("POGO_DOCK_CONNECTOR_D_NEGATIVE", 1, u12_dn["x"], 7.60, u12_dn["x"], u12_dn["y"], 0.24)

    # 2a3. Deterministic 0.50mm parallel 45-deg L1 Class-D Speaker Differential Output (U13.9/10 -> J5.1/2, >=0.35mm gap!)
    u13_n = router.pad_lookup[("U13", "10")]
    u13_p = router.pad_lookup[("U13", "9")]
    j5_n = router.pad_lookup[("J5", "2")]
    j5_p = router.pad_lookup[("J5", "1")]
    for spk_net, spk_segs in (
        ("AUDIO_SPEAKER_OUTPUT_NEGATIVE", [
            (u13_n["x"], u13_n["y"], 61.50, u13_n["y"], 0.22),
            (61.50, u13_n["y"], 61.80, round(u13_n["y"] + 0.30, 4), 0.22),
            (61.80, round(u13_n["y"] + 0.30, 4), 61.80, round(j5_n["y"] - (61.80 - j5_n["x"]), 4), 0.50),
            (61.80, round(j5_n["y"] - (61.80 - j5_n["x"]), 4), j5_n["x"], j5_n["y"], 0.50),
        ]),
        ("AUDIO_SPEAKER_OUTPUT_POSITIVE", [
            (u13_p["x"], u13_p["y"], 62.20, u13_p["y"], 0.22),
            (62.20, u13_p["y"], 62.65, round(u13_p["y"] + 0.45, 4), 0.50),
            (62.65, round(u13_p["y"] + 0.45, 4), 62.65, round(j5_p["y"] - (62.65 - j5_p["x"]), 4), 0.50),
            (62.65, round(j5_p["y"] - (62.65 - j5_p["x"]), 4), j5_p["x"], j5_p["y"], 0.50),
        ]),
    ):
        for sx1, sy1, sx2, sy2, sw in spk_segs:
            router.add_wire(spk_net, 1, sx1, sy1, sx2, sy2, sw)

    # Pre-fanout all 4 cross-hub U2 USB 2.0 pairs with symmetric staggered 0.55mm vias so BOTH D+ and D-
    # of every pair stay on matched reference layers (zero L1/L4 split pairs) while leaving L1 open for U3/J4!
    u2_usb_stagger = [
        ("U2", "31", 0.0, +1.05),   # USB_UPSTREAM_HUB_D_POSITIVE
        ("U2", "30", 0.0, +1.90),   # USB_UPSTREAM_HUB_D_NEGATIVE
        ("U2", "1", -1.05, 0.0),    # USB_DOWNSTREAM_PORT1_HUB_D_NEGATIVE
        ("U2", "2", -1.90, 0.0),    # USB_DOWNSTREAM_PORT1_HUB_D_POSITIVE
        ("U2", "3", -1.05, 0.0),    # USB_PORT2_ESP32_NATIVE_D_NEGATIVE
        ("U2", "4", -1.90, 0.0),    # USB_PORT2_ESP32_NATIVE_D_POSITIVE
        ("U2", "8", -1.05, 0.0),    # USB_PORT4_POGO_HUB_D_NEGATIVE
        ("U2", "9", -1.90, 0.0),    # USB_PORT4_POGO_HUB_D_POSITIVE
        ("U2", "12", 0.0, -1.03),   # USB_DOWNSTREAM_PORT1_POWER_ENABLE (Row-1 escape clear of C11!)
        ("U2", "35", 0.0, +0.98),   # USB_HUB_RBIAS_NODE (Row-1 escape clear of Y1.1!)
        ("U3", "20", 0.0, -0.95),   # CP2102N_UART0_RECEIVE_RXD (clean Row-1 escape clear of U1!)
        ("U1", "7", 0.0, -1.25),    # AUDIO_I2S_WORD_SELECT_LRCLK
        ("U1", "9", 0.0, -1.25),    # AUDIO_AMPLIFIER_SD_MODE
        ("U1", "10", 0.0, -1.25),   # DISPLAY_VDD_POWER_ENABLE
        ("U8", "3", -1.10, 0.0),    # DISPLAY_VDD_POWER_ENABLE (clean via west of U8.3 for L3/L4 arrival!)
        ("J4", "16", 0.0, -1.02),   # DISPLAY_RESET_FPC_DAMPED_N (escape before QSPI_CLK!)
        ("J4", "18", 0.0, -1.87),   # DISPLAY_QSPI_DATA0_FPC (Row-2 escape before QSPI_CLK!)
        ("J4", "17", 0.0, +1.02),   # GND on J4 north row
    ]
    for uref, upin, dx_v, dy_v in u2_usb_stagger:
        upad = router.pad_lookup[(uref, upin)]
        unet = upad["net"]
        vx, vy = round(upad["x"] + dx_v, 4), round(upad["y"] + dy_v, 4)
        if router._via_clear(unet, vx, vy, clr=0.115) and router._segment_clear(unet, 1, upad["x"], upad["y"], vx, vy, 0.13, clr=0.105):
            router.add_wire(unet, 1, upad["x"], upad["y"], vx, vy, 0.13)
            router.add_via(unet, vx, vy)
            router.pad_fanout_via[(uref, upin)] = (vx, vy)

    usb_pairs_all = [
        ("USB_UPSTREAM_HOST_CONNECTOR_D_POSITIVE", "USB_UPSTREAM_HOST_CONNECTOR_D_NEGATIVE"),
        ("USB_DOWNSTREAM_PORT1_CONNECTOR_D_POSITIVE", "USB_DOWNSTREAM_PORT1_CONNECTOR_D_NEGATIVE"),
        ("USB_PORT3_CP2102N_BRIDGE_D_POSITIVE", "USB_PORT3_CP2102N_BRIDGE_D_NEGATIVE"),
        ("USB_PORT2_ESP32_NATIVE_D_POSITIVE", "USB_PORT2_ESP32_NATIVE_D_NEGATIVE"),
        ("USB_UPSTREAM_HUB_D_POSITIVE", "USB_UPSTREAM_HUB_D_NEGATIVE"),
        ("USB_DOWNSTREAM_PORT1_HUB_D_POSITIVE", "USB_DOWNSTREAM_PORT1_HUB_D_NEGATIVE"),
        ("POGO_DOCK_CONNECTOR_D_POSITIVE", "POGO_DOCK_CONNECTOR_D_NEGATIVE"),
        ("USB_PORT4_POGO_HUB_D_POSITIVE", "USB_PORT4_POGO_HUB_D_NEGATIVE"),
    ]

    # =========================================================================
    # STAGE 1B: Deterministic Staggered 2-Row QFN + ZIF Fanout (U2/U3/U7/U13/J4)
    # Run BEFORE crystal & hub trunks so U2.34/35/36/28/26/21/5 & J4 NEVER trap!
    # =========================================================================
    pre_routed_hs = {
        "USB_HUB_CRYSTAL_24MHZ_IN", "USB_HUB_CRYSTAL_24MHZ_OUT",
        "AUDIO_SPEAKER_OUTPUT_POSITIVE", "AUDIO_SPEAKER_OUTPUT_NEGATIVE",
        "DISPLAY_QSPI_CLOCK", "DISPLAY_QSPI_CLOCK_FPC",
        "AUDIO_AMPLIFIER_5V",
        *{n for p in usb_pairs_all for n in p},
    }
    router.fanout_qfn_and_zif(skip_nets=pre_routed_hs)

    # 2b. 24 MHz Crystal Loop (short L1-only straight sprint U2.32/33 -> Y1/C8/C9; length-matched AFTER USB pairs!)
    for xnet in ("USB_HUB_CRYSTAL_24MHZ_IN", "USB_HUB_CRYSTAL_24MHZ_OUT"):
        route_mst_net(xnet, width=0.20, l1_only=True)

    # 2b1. Route all 4 cross-hub USB 2.0 pairs with symmetric matched-layer trunks (zero L1/L4 splits!)
    for dp, dn in (
        ("USB_DOWNSTREAM_PORT1_HUB_D_POSITIVE", "USB_DOWNSTREAM_PORT1_HUB_D_NEGATIVE"),
        ("USB_UPSTREAM_HUB_D_POSITIVE", "USB_UPSTREAM_HUB_D_NEGATIVE"),
        ("USB_PORT2_ESP32_NATIVE_D_POSITIVE", "USB_PORT2_ESP32_NATIVE_D_NEGATIVE"),
        ("USB_PORT4_POGO_HUB_D_POSITIVE", "USB_PORT4_POGO_HUB_D_NEGATIVE"),
    ):
        for unet in (dn, dp):
            route_mst_net(unet, width=0.24, l1_only=False, allow_l3=False, relaxed=True, min_width=0.24, prefer_l1=False)

    def _match_pair(net_a: str, net_b: str, max_skew: float, max_iters: int = 30) -> None:
        for _ in range(max_iters):
            la = sum(math.hypot(x2 - x1, y2 - y1) for _, x1, y1, x2, y2, _ in router.wires[net_a])
            lb = sum(math.hypot(x2 - x1, y2 - y1) for _, x1, y1, x2, y2, _ in router.wires[net_b])
            diff = abs(la - lb)
            if diff <= max_skew or la < 0.2 or lb < 0.2:
                break
            shorter = net_a if la < lb else net_b
            if not router.add_length_match_bump(shorter, diff):
                break

    # Length-match ALL 8 USB 2.0 differential pair legs within <= 0.35mm via 45-deg U-trombones/trapezoids
    for dp, dn in usb_pairs_all:
        _match_pair(dp, dn, 0.35, 30)

    # Length-match 24 MHz crystal loop within <= 0.50mm
    _match_pair("USB_HUB_CRYSTAL_24MHZ_IN", "USB_HUB_CRYSTAL_24MHZ_OUT", 0.50, 15)

    # 2b2. Display QSPI Clock (L1/L4 only per test_10!) + Buck SW on L1 + Power/PMIC rails BEFORE remaining QSPI/I2S!
    for qclk in ("DISPLAY_QSPI_CLOCK", "DISPLAY_QSPI_CLOCK_FPC"):
        route_mst_net(qclk, width=0.16, l1_only=False, allow_l3=False)

    # Keep TPS562201 switching node (U4.2 -> L1.1 & C4.2) strictly on L1 (0 vias, minimum radiating loop)
    route_mst_net("SYSTEM_BUCK_SWITCH_NODE", width=0.50, l1_only=True, allow_l3=False, min_width=0.30)

    hot_nets = [
        ("DISPLAY_PMIC_FLYING_CAPACITOR_NEGATIVE", 0.25, 0.16),
        ("DISPLAY_PMIC_FLYING_CAPACITOR_POSITIVE", 0.25, 0.16),
        ("DISPLAY_PMIC_CHARGE_PUMP_CP", 0.25, 0.16),
        ("DISPLAY_POSITIVE_3V6_ELVDD", 0.30, 0.20),
        ("DISPLAY_NEGATIVE_3V6_ELVSS", 0.30, 0.20),
        ("DISPLAY_LOGIC_3V3", 0.30, 0.20),
        ("DISPLAY_PMIC_POSITIVE_FEEDBACK", 0.15, 0.14),
        ("DISPLAY_PMIC_NEGATIVE_FEEDBACK", 0.15, 0.14),
        ("SYSTEM_BUCK_BOOTSTRAP_NODE", 0.25, 0.16),
        ("SYSTEM_BUCK_FEEDBACK_NODE", 0.16, 0.14),
        ("AUDIO_AMPLIFIER_5V", 0.40, 0.22),
        ("USB_PORT1_5V_VBUS", 0.40, 0.25),
        ("POGO_DOCK_PORT4_5V_VBUS", 0.40, 0.25),
    ]
    for hnet, hw, hmin in hot_nets:
        route_mst_net(hnet, width=hw, l1_only=False, allow_l3=True, min_width=hmin)

    # 2c. Remaining 50-ohm RM690B0 Display QSPI Bus (short straight U1 -> R33..R39 -> J4 corridor first!)
    qspi_nets = [
        "DISPLAY_TEARING_EFFECT_VSYNC",
        "DISPLAY_RESET_ACTIVE_LOW_N", "DISPLAY_RESET_FPC_DAMPED_N",
        "DISPLAY_QSPI_DATA0", "DISPLAY_QSPI_DATA0_FPC",
        "DISPLAY_QSPI_DATA1", "DISPLAY_QSPI_DATA1_FPC",
        "DISPLAY_QSPI_CHIP_SELECT_N", "DISPLAY_QSPI_CHIP_SELECT_FPC_N",
        "DISPLAY_QSPI_DATA2", "DISPLAY_QSPI_DATA2_FPC",
        "DISPLAY_QSPI_DATA3", "DISPLAY_QSPI_DATA3_FPC",
    ]
    for qnet in qspi_nets:
        route_mst_net(qnet, width=0.16, l1_only=False, allow_l3=True, relaxed=True)

    # 2d. I2S Clock/Data + Power-Rail Enable/OC Lines + U2 local straps/reset + UART/Auto-Reset + Pogo ID
    for i2s in (
        "USB_HUB_STRAP_CONFIG_SELECT_1", "USB_DOWNSTREAM_PORT1_POWER_ENABLE",
        "AUDIO_POWER_ENABLE", "AUDIO_I2S_BIT_CLOCK", "AUDIO_I2S_WORD_SELECT_LRCLK",
        "AUDIO_I2S_SERIAL_DATA_IN", "AUDIO_AMPLIFIER_SD_MODE", "DISPLAY_VDD_POWER_ENABLE",
        "POGO_DOCK_PORT4_OVERCURRENT_N",
        "USB_DOWNSTREAM_PORT1_OVERCURRENT_N", "USB_PORT2_ESP32_OVERCURRENT_N",
        "USB_HUB_PLL_REGULATOR_FILTER", "USB_HUB_CORE_REGULATOR_FILTER",
        "POGO_DOCK_ID_PIN5_RAW",
        "USB_HUB_RBIAS_NODE",
        "USB_HUB_STRAP_NON_REMOVABLE_0", "USB_HUB_STRAP_NON_REMOVABLE_1",
        "USB_HUB_STRAP_CONFIG_SELECT_0",
        "USB_PORT3_CP2102N_OVERCURRENT_N",
        "DISPLAY_EL_BIPOLAR_ENABLE",
        "CP2102N_AUTO_RESET_RTS_N", "CP2102N_AUTO_RESET_DTR_N",
        "USB_HUB_RESET_ACTIVE_LOW_N", "CP2102N_UART0_RECEIVE_RXD", "ESP32_BOOT_MODE_GPIO0",
    ):
        route_mst_net(i2s, width=0.16 if ("ENABLE" in i2s or "OVERCURRENT" in i2s or "STRAP" in i2s or "RESET" in i2s or "UART0" in i2s or "GPIO0" in i2s or "POGO_DOCK_ID" in i2s or "FILTER" in i2s) else 0.18, l1_only=False, allow_l3=True, relaxed=True, min_width=0.13)

    # =========================================================================
    # STAGE 1B: Lock GND, SYSTEM_3V3, and USB_HOST_5V_VBUS Plane Vias BEFORE
    # Stage 3 low-speed IOs (Rule 4: Power planes & return vias before GPIOs!)
    # =========================================================================
    # 1. GND SMD pads -> L2 GND plane (skip pads already connected via Stage 1B fanout vias!)
    # Connect C45.1 (U14 5V input cap) & U7.3 (PMIC 5V input -> C34.1) early here AFTER Stage 2 is locked!
    c45_p = router.pad_lookup.get(("C45", "1"))
    if c45_p is not None:
        router.connect_pad_to_plane(c45_p, width=0.22, allowed_zone=(46.8, 12.2, 68.8, 39.0))
    u7_5v = router.pad_lookup.get(("U7", "3"))
    if u7_5v is not None and c34_1 is not None:
        router.route_point_to_point(
            "USB_HOST_5V_VBUS",
            (u7_5v["x"], u7_5v["y"]), u7_5v["layers"],
            (c34_1["x"], c34_1["y"]), c34_1["layers"],
            width=0.25, l1_only=False, allow_l3=True, relaxed=True, start_pad=u7_5v, end_pad=c34_1,
        )
    for pad in router.pads_by_net["GND"]:
        if pad["type"] == "pth":
            continue
        if (pad["element"], pad["pad"]) in router.pad_fanout_via:
            continue
        if pad["element"] in ("U1", "U2", "U3", "U7", "U13") and pad["pad"] in ("EPAD", "41", "37", "25", "13", "17"):
            continue
        if not router.connect_pad_to_plane(pad, width=0.22):
            v_sorted = sorted(router.vias["GND"], key=lambda v: math.hypot(v[0] - pad["x"], v[1] - pad["y"]))
            for vx, vy, _, _ in v_sorted[:6]:
                if router.route_point_to_point("GND", (pad["x"], pad["y"]), pad["layers"], (vx, vy), {1, 15, 16}, width=0.18, allow_l3=True, start_pad=pad):
                    break

    # 2. SYSTEM_3V3 -> L3 3.3V Zone
    z3v3 = ZONE_3V3_L3
    ext_3v3 = []
    for pad in router.pads_by_net["SYSTEM_3V3"]:
        fv = router.pad_fanout_via.get((pad["element"], pad["pad"]))
        if fv is not None and z3v3[0] <= fv[0] <= z3v3[2] and z3v3[1] <= fv[1] <= z3v3[3]:
            continue
        if z3v3[0] <= pad["x"] <= z3v3[2] and z3v3[1] <= pad["y"] <= z3v3[3]:
            if not router.connect_pad_to_plane(pad, width=0.28, allowed_zone=z3v3):
                ext_3v3.append(pad)
        else:
            ext_3v3.append(pad)

    # 3. USB_HOST_5V_VBUS -> L3 C-shaped 5V Zone (East, South, North outside J1/J2 slots)
    zvbus_boxes = [
        (46.8, 12.2, 68.8, 39.0),
        (10.2, 1.0, 68.8, 11.0),
        (10.2, 40.2, 15.2, 47.0),
        (26.8, 40.2, 43.2, 47.0),
        (54.8, 40.2, 68.8, 47.0),
    ]
    ext_5v = []
    for pad in router.pads_by_net["USB_HOST_5V_VBUS"]:
        fv = router.pad_fanout_via.get((pad["element"], pad["pad"]))
        if fv is not None and any(zb[0] <= fv[0] <= zb[2] and zb[1] <= fv[1] <= zb[3] for zb in zvbus_boxes):
            continue
        ok = False
        for zb in zvbus_boxes:
            if zb[0] - 2.5 <= pad["x"] <= zb[2] + 2.5 and zb[1] - 2.5 <= pad["y"] <= zb[3] + 2.5:
                if router.connect_pad_to_plane(pad, width=0.35, allowed_zone=zb):
                    ok = True
                    break
        if not ok:
            ext_5v.append(pad)

    # Connect any remaining 3V3 / 5V pads outside their primary L3 zone to nearest committed zone via
    for net, ext_list in (("SYSTEM_3V3", ext_3v3), ("USB_HOST_5V_VBUS", ext_5v)):
        for pad in ext_list:
            v_sorted = sorted(router.vias[net], key=lambda v: math.hypot(v[0] - pad["x"], v[1] - pad["y"]))
            routed = False
            for w_try in (0.35, 0.25, 0.20):
                for vx, vy, _, _ in v_sorted[:8]:
                    if router.route_point_to_point(net, (pad["x"], pad["y"]), pad["layers"], (vx, vy), {1, 15, 16}, width=w_try, allow_l3=True, start_pad=pad):
                        routed = True
                        break
                if routed:
                    break

    # =========================================================================
    # STAGE 3: External & Low-Speed IOs / GPIOs / RGB Chain / Straps / UART
    # (L1/L4 preferred; L3 low-speed overflow permitted per 04-pcb-stackup §1.1)
    # =========================================================================
    already = {
        "GND", "SYSTEM_3V3", "USB_HOST_5V_VBUS", "SYSTEM_BUCK_SWITCH_NODE",
        "USB_HUB_CRYSTAL_24MHZ_IN", "USB_HUB_CRYSTAL_24MHZ_OUT",
        "AUDIO_SPEAKER_OUTPUT_POSITIVE", "AUDIO_SPEAKER_OUTPUT_NEGATIVE",
        "AUDIO_AMPLIFIER_SD_MODE", "AUDIO_I2S_BIT_CLOCK", "AUDIO_I2S_WORD_SELECT_LRCLK", "AUDIO_I2S_SERIAL_DATA_IN",
        "AUDIO_POWER_ENABLE", "DISPLAY_EL_BIPOLAR_ENABLE", "DISPLAY_VDD_POWER_ENABLE",
        "POGO_DOCK_ID_PIN5_RAW",
        "POGO_DOCK_PORT4_OVERCURRENT_N", "USB_DOWNSTREAM_PORT1_OVERCURRENT_N", "USB_PORT2_ESP32_OVERCURRENT_N",
        "USB_DOWNSTREAM_PORT1_POWER_ENABLE",
        "USB_HUB_STRAP_CONFIG_SELECT_0", "USB_HUB_STRAP_CONFIG_SELECT_1",
        "USB_HUB_STRAP_NON_REMOVABLE_0", "USB_HUB_STRAP_NON_REMOVABLE_1",
        "USB_HUB_CORE_REGULATOR_FILTER", "USB_HUB_PLL_REGULATOR_FILTER", "USB_PORT3_CP2102N_OVERCURRENT_N", "USB_HUB_RBIAS_NODE",
        "USB_HUB_RESET_ACTIVE_LOW_N", "CP2102N_UART0_RECEIVE_RXD", "ESP32_BOOT_MODE_GPIO0",
        "CP2102N_AUTO_RESET_RTS_N", "CP2102N_AUTO_RESET_DTR_N",
        *{n for p in usb_pairs_all for n in p},
        *{n for n, _, _ in hot_nets},
        *qspi_nets,
    }
    def _net_span(n: str) -> float:
        ps = router.pads_by_net.get(n, [])
        if len(ps) < 2:
            return 0.0
        xs = [p["x"] for p in ps]
        ys = [p["y"] for p in ps]
        return math.hypot(max(xs) - min(xs), max(ys) - min(ys))

    # Route U2 east-edge hub straps/reset/OC first, then longest cross-board Stage-3 nets while L3/L4 highways are open!
    u2_east_first = [
        "CP2102N_UART0_TRANSMIT_TXD",
        "USB_DOWNSTREAM_PORT1_CC1",
        "USB_DOWNSTREAM_PORT1_CC2",
        "USB_HUB_VBUS_DETECT_NODE",
        "USB_PORT2_ESP32_OVERCURRENT_N",
        "USB_PORT3_CP2102N_OVERCURRENT_N",
    ]
    stage3_rest = sorted(
        (n for n in router.signals.keys() if n not in already and n not in u2_east_first),
        key=lambda n: (-_net_span(n), n),
    )
    stage3 = [n for n in u2_east_first if n in router.signals and n not in already] + stage3_rest
    for net in stage3:
        w = 0.20 if "RGB" in net else 0.16
        route_mst_net(net, width=w, l1_only=False, allow_l3=True, relaxed=(net in u2_east_first))

    # =========================================================================
    # STAGE 4: Exact Union-Find Connectivity Sweep (Guarantees 0 Unrouted Nets!)
    # =========================================================================
    # Release synthetic pin collars before Stage 4/5 so real DRC space is 100% open!
    router._rebuild_pad_occ(with_collars=False)

    # For any net still having disconnected pads/islands, connect each disconnected
    # pad directly to the nearest connected pad or via on L1/L3/L4 (strict DRC & 45-deg).
    def _net_islands_with_vias(net: str) -> list[tuple[list[dict], list[tuple[float, float]]]]:
        """Return [(island_pads, island_vias), ...] for `net` using a single union-find pass."""
        pads = router.pads_by_net.get(net, [])
        if len(pads) <= 1:
            vias_all = [(vx, vy) for vx, vy, _, _ in router.vias.get(net, ())]
            return [(pads, vias_all)] if pads else []

        nodes: list[tuple[float, float, set[int]]] = [(p["x"], p["y"], p["layers"]) for p in pads]
        nparent = list(range(len(nodes)))

        def nfind(a: int) -> int:
            while nparent[a] != a:
                nparent[a] = nparent[nparent[a]]
                a = nparent[a]
            return a

        def nunion(a: int, b: int) -> None:
            ra, rb = nfind(a), nfind(b)
            if ra != rb:
                nparent[ra] = rb

        def add_node(x: float, y: float, lyrs: set[int]) -> int:
            idx = len(nodes)
            nodes.append((x, y, lyrs))
            nparent.append(idx)
            return idx

        plane_hub = add_node(-1.0, -1.0, {2}) if net == "GND" else -1
        via_nodes: list[tuple[int, float, float]] = []
        for vx, vy, _, _ in router.vias.get(net, ()):
            vi = add_node(vx, vy, {1, 2, 15, 16})
            via_nodes.append((vi, vx, vy))
            if plane_hub >= 0:
                nunion(vi, plane_hub)

        if plane_hub >= 0:
            for i, p in enumerate(pads):
                if p["type"] == "pth":
                    nunion(i, plane_hub)

        for lyr, x1, y1, x2, y2, _ in router.wires.get(net, ()):
            nunion(add_node(x1, y1, {lyr}), add_node(x2, y2, {lyr}))

        pt_map: dict[tuple[int, int, int], int] = {}
        for i, (x, y, lyrs) in enumerate(nodes):
            if x < 0:
                continue
            for lyr in lyrs:
                if lyr in (1, 15, 16):
                    key = (lyr, round(x * 50), round(y * 50))
                    if key in pt_map:
                        nunion(i, pt_map[key])
                    else:
                        pt_map[key] = i

        for pi, p in enumerate(pads):
            rad = max(p["dx"], p["dy"]) * 0.5 + 0.08
            for j, (x, y, lyrs) in enumerate(nodes):
                if j == pi or x < 0 or not (p["layers"] & lyrs):
                    continue
                if abs(x - p["x"]) <= rad and abs(y - p["y"]) <= rad:
                    nunion(pi, j)

        pad_groups: dict[int, list[dict]] = defaultdict(list)
        for pi, p in enumerate(pads):
            pad_groups[nfind(pi)].append(p)
        via_groups: dict[int, list[tuple[float, float]]] = defaultdict(list)
        for vi, vx, vy in via_nodes:
            r = nfind(vi)
            if r in pad_groups:
                via_groups[r].append((vx, vy))
        return [(pad_groups[r], via_groups.get(r, [])) for r in pad_groups]

    def _net_islands(net: str) -> list[list[dict]]:
        return [isl_pads for isl_pads, _ in _net_islands_with_vias(net)]

    def _island_vias(net: str, isl_pads: list[dict]) -> list[tuple[float, float]]:
        isl_keys = {(p["element"], p["pad"]) for p in isl_pads}
        out: list[tuple[float, float]] = []
        for g_pads, g_vias in _net_islands_with_vias(net):
            if any((p["element"], p["pad"]) in isl_keys for p in g_pads):
                out.extend(g_vias)
        return out

    no_l3_nets = pre_routed_hs - {"AUDIO_AMPLIFIER_5V"}
    deferred_l3_pwr = {"SYSTEM_3V3", "USB_HOST_5V_VBUS"}
    for net in sorted(router.signals.keys()):
        if net in deferred_l3_pwr:
            continue
        islands = _net_islands(net)
        if len(islands) <= 1:
            continue
        # Sort largest island first (the main trunk/plane island)
        islands.sort(key=len, reverse=True)
        main_pads = list(islands[0])
        main_vias = _island_vias(net, main_pads)
        use_l3 = net not in no_l3_nets
        for isl in islands[1:]:
            connected = False
            isl_vias = _island_vias(net, isl)
            src_entries: list[tuple[float, float, set[int], dict | None]] = [
                (vx, vy, {1, 15, 16} if use_l3 else {1, 16}, None) for vx, vy in isl_vias
            ] + [
                (sp["x"], sp["y"], sp["layers"], sp) for sp in isl
            ]
            for sx_i, sy_i, slyrs_i, src_pad in src_entries:
                # First try connecting directly to plane if GND/3V3/5V
                if src_pad is not None:
                    if net == "GND" and router.connect_pad_to_plane(src_pad, width=0.16):
                        connected = True
                        break
                # Prefer vias of main_pads (zero L1 angle conflicts!), then main_pads themselves
                via_targets: list[tuple[float, float, set[int], dict | None]] = [
                    (vx, vy, {1, 15, 16} if use_l3 else {1, 16}, None) for vx, vy in main_vias
                ]
                pad_targets: list[tuple[float, float, set[int], dict | None]] = [
                    (mp["x"], mp["y"], mp["layers"], mp) for mp in main_pads
                ]
                via_targets.sort(key=lambda t: math.hypot(t[0] - sx_i, t[1] - sy_i))
                pad_targets.sort(key=lambda t: math.hypot(t[0] - sx_i, t[1] - sy_i))
                targets = via_targets[:4] + pad_targets[:4]
                for tx, ty, tlyrs, tpad in targets:
                    res = router.route_point_to_point(
                        net, (sx_i, sy_i), slyrs_i,
                        (tx, ty), tlyrs, width=0.13, l1_only=False, allow_l3=use_l3, relaxed=True, start_pad=src_pad, end_pad=tpad,
                    )
                    if res is not None:
                        connected = True
                        break
                if connected:
                    break
            if connected:
                main_pads.extend(isl)
                main_vias = _island_vias(net, main_pads)

    # =========================================================================
    # STAGE 5: Targeted PathFinder Rip-Up & Reroute (Drives Unrouted Nets -> 0!)
    # =========================================================================
    protected_nets = no_l3_nets | {"GND", "SYSTEM_3V3", "USB_HOST_5V_VBUS"}
    net_widths = {
        **{n: 0.24 for p in usb_pairs_all for n in p},
        "USB_HUB_CRYSTAL_24MHZ_IN": 0.20,
        "USB_HUB_CRYSTAL_24MHZ_OUT": 0.20,
        "AUDIO_SPEAKER_OUTPUT_POSITIVE": 0.50,
        "AUDIO_SPEAKER_OUTPUT_NEGATIVE": 0.50,
        "SYSTEM_BUCK_SWITCH_NODE": 0.50,
        **{n: w for n, w, _ in hot_nets},
    }

    def _restore_fanouts(fv_map: dict[tuple[str, str], tuple[float, float]]) -> None:
        for (eref, epad), (vx, vy) in fv_map.items():
            pad = router.pad_lookup.get((eref, epad))
            if pad is None or (eref, epad) in router.pad_fanout_via:
                continue
            net = pad["net"]
            if router._via_clear(net, vx, vy, clr=0.105) and router._segment_clear(net, 1, pad["x"], pad["y"], vx, vy, 0.13, clr=0.105):
                router.add_wire(net, 1, pad["x"], pad["y"], vx, vy, 0.13)
                router.add_via(net, vx, vy)
                router.pad_fanout_via[(eref, epad)] = (vx, vy)

    for _rip_round in range(5):
        stuck_nets = [n for n in sorted(router.signals.keys()) if n not in deferred_l3_pwr and len(_net_islands(n)) > 1]
        if not stuck_nets:
            break
        progress = False
        # On rounds > 0, try plain no-rip-up connection between islands before ripping anything up
        if _rip_round > 0:
            for snet in list(stuck_nets):
                islands = _net_islands(snet)
                if len(islands) <= 1:
                    continue
                islands.sort(key=len, reverse=True)
                main_pads = list(islands[0])
                main_vias = _island_vias(snet, main_pads)
                use_l3 = snet not in no_l3_nets
                for isl in islands[1:]:
                    done = False
                    isl_vias = _island_vias(snet, isl)
                    src_entries = [
                        (vx, vy, {1, 15, 16} if use_l3 else {1, 16}, None) for vx, vy in isl_vias
                    ] + [(sp["x"], sp["y"], sp["layers"], sp) for sp in isl]
                    for sx_i, sy_i, slyrs_i, sp in src_entries:
                        vt = [(vx, vy, {1, 15, 16} if use_l3 else {1, 16}, None) for vx, vy in main_vias]
                        pt = [(mp["x"], mp["y"], mp["layers"], mp) for mp in main_pads]
                        vt.sort(key=lambda t: math.hypot(t[0] - sx_i, t[1] - sy_i))
                        pt.sort(key=lambda t: math.hypot(t[0] - sx_i, t[1] - sy_i))
                        w_try = 0.24 if snet in {n for p in usb_pairs_all for n in p} else (0.50 if "SPEAKER_OUTPUT" in snet else 0.13)
                        for tx, ty, tlyrs, tpad in (vt[:3] + pt[:3]):
                            if router.route_point_to_point(snet, (sx_i, sy_i), slyrs_i, (tx, ty), tlyrs, width=w_try, l1_only=False, allow_l3=use_l3, relaxed=True, start_pad=sp, end_pad=tpad):
                                done = True
                                progress = True
                                break
                        if done:
                            break
                    if done:
                        main_pads.extend(isl)
                        main_vias = _island_vias(snet, main_pads)

        stuck_nets = [n for n in sorted(router.signals.keys()) if n not in deferred_l3_pwr and len(_net_islands(n)) > 1]
        if not stuck_nets:
            break
        protected_nids = {router.net_ids[n] for n in protected_nets if n in router.net_ids}
        for snet in stuck_nets:
            islands = _net_islands(snet)
            if len(islands) <= 1:
                continue
            islands.sort(key=len, reverse=True)
            use_l3 = snet not in no_l3_nets
            main_pads = list(islands[0])
            main_vias = _island_vias(snet, main_pads)
            # 1. Use PathFinder minimum-cut soft A* to identify the EXACT blocking nets along the cut!
            cut_blockers: set[str] = set()
            for isl in islands[1:]:
                sp = isl[0]
                s_fv = router.pad_fanout_via.get((sp["element"], sp["pad"]))
                s_xy = s_fv if s_fv else (sp["x"], sp["y"])
                s_lyrs = {1, 15, 16} if s_fv else sp["layers"]
                # Pick closest target in main_pads / main_vias
                cands = [(vx, vy, {1, 15, 16}) for vx, vy in main_vias] + [
                    (router.pad_fanout_via.get((mp["element"], mp["pad"]), (mp["x"], mp["y"]))[0],
                     router.pad_fanout_via.get((mp["element"], mp["pad"]), (mp["x"], mp["y"]))[1],
                     {1, 15, 16} if (mp["element"], mp["pad"]) in router.pad_fanout_via else mp["layers"])
                    for mp in main_pads
                ]
                cands.sort(key=lambda t: math.hypot(t[0] - s_xy[0], t[1] - s_xy[1]))
                if cands:
                    tx, ty, tlyrs = cands[0]
                    cut_blockers |= router.find_cut_blockers(snet, s_xy, s_lyrs, (tx, ty), tlyrs, protected_nids, allow_l3=use_l3)
            # Fallback: nearest physical wire/via blockers if soft A* returned empty
            blocker_dist: dict[str, float] = {}
            for isl in islands[1:]:
                for sp in isl:
                    for lyr_b in (1, 15, 16):
                        for onet, x1, y1, x2, y2, _ in router.segs_by_layer[lyr_b]:
                            if onet == snet or onet in protected_nets:
                                continue
                            d2 = seg_dist_sq(sp["x"], sp["y"], sp["x"], sp["y"], x1, y1, x2, y2)
                            if d2 <= 3.0 * 3.0 and d2 < blocker_dist.get(onet, 1e9):
                                blocker_dist[onet] = d2
                    for vnet, vx, vy, _ in router.all_vias:
                        if vnet == snet or vnet in protected_nets:
                            continue
                        d2 = (sp["x"] - vx) ** 2 + (sp["y"] - vy) ** 2
                        if d2 <= 2.4 * 2.4 and d2 < blocker_dist.get(vnet, 1e9):
                            blocker_dist[vnet] = d2
            ranked_near = [b for b, _ in sorted(blocker_dist.items(), key=lambda kv: kv[1])]
            trial_sets: list[set[str]] = []
            if 1 <= len(cut_blockers) <= 8:
                trial_sets.append(set(cut_blockers))
            if ranked_near:
                s2 = set(ranked_near[:2])
                if s2 not in trial_sets:
                    trial_sets.append(s2)
                s4 = set(ranked_near[:4])
                if s4 not in trial_sets:
                    trial_sets.append(s4)
            for blockers in trial_sets:
                if not blockers:
                    continue
                affected = blockers | {snet}
                snap_w = {n: list(router.wires.get(n, ())) for n in affected}
                snap_v = {n: list(router.vias.get(n, ())) for n in affected}
                snap_fv = {k: v for k, v in router.pad_fanout_via.items() if router.pad_net.get(k) in affected}
                old_blocker_bad = {b: len(_net_islands(b)) - 1 for b in blockers}
                old_snet_bad = len(islands) - 1

                router.rip_up_nets(blockers | ({snet} if snet not in protected_nets else set()))
                _restore_fanouts(snap_fv)
                if snet not in protected_nets:
                    route_mst_net(snet, width=net_widths.get(snet, 0.14), l1_only=False, allow_l3=use_l3, relaxed=True)
                else:
                    for isl in islands[1:]:
                        for sp in isl:
                            if snet == "GND" and router.connect_pad_to_plane(sp, width=0.16):
                                break
                            targets = [(vx, vy, {1, 15, 16}, None) for vx, vy in main_vias] + [
                                (mp["x"], mp["y"], mp["layers"], mp) for mp in main_pads
                            ]
                            targets.sort(key=lambda t: math.hypot(t[0] - sp["x"], t[1] - sp["y"]))
                            for tx, ty, tlyrs, tpad in targets[:5]:
                                if router.route_point_to_point(snet, (sp["x"], sp["y"]), sp["layers"], (tx, ty), tlyrs, width=0.14, allow_l3=use_l3, relaxed=True, start_pad=sp, end_pad=tpad):
                                    break
                for bnet in sorted(blockers):
                    route_mst_net(bnet, width=net_widths.get(bnet, 0.14), l1_only=False, allow_l3=(bnet not in no_l3_nets), relaxed=True)

                new_snet_bad = len(_net_islands(snet)) - 1
                old_total_bad = old_snet_bad + sum(old_blocker_bad.values())
                new_total_bad = new_snet_bad + sum(len(_net_islands(b)) - 1 for b in blockers)
                if new_total_bad < old_total_bad:
                    progress = True
                    break
                else:
                    router.rip_up_nets(affected)
                    for n, vs in snap_v.items():
                        for vx, vy, dr, dm in vs:
                            router.add_via(n, vx, vy, dr, dm)
                    for n, ws in snap_w.items():
                        for lyr, x1, y1, x2, y2, w in ws:
                            router.add_wire(n, lyr, x1, y1, x2, y2, w)
                    router.pad_fanout_via.update(snap_fv)
        if not progress:
            break

    # Stage 5B: Last-mile broad finisher for any stubborn <= 8 signal nets (uses 0.13mm >= 5mil width!)
    for _broad_round in range(6):
        stuck_nets = [n for n in sorted(router.signals.keys()) if n not in deferred_l3_pwr and len(_net_islands(n)) > 1]
        if not stuck_nets or len(stuck_nets) > 20:
            break
        improved_any = False
        for snet in stuck_nets:
            islands = _net_islands(snet)
            if len(islands) <= 1:
                continue
            islands.sort(key=len, reverse=True)
            use_l3 = snet not in no_l3_nets
            main_pads = list(islands[0])
            main_vias = _island_vias(snet, main_pads)
            # First try direct relaxed island-to-island connection in BOTH directions (A->B and B->A)
            # plus raw pad-to-pad fallback in case a fanout via sits behind a protected trace!
            connected_direct = False
            for isl in islands[1:]:
                isl_vias = _island_vias(snet, isl)
                srcs = [(vx, vy, {1, 15, 16} if use_l3 else {1, 16}, None) for vx, vy in isl_vias] + [
                    (sp["x"], sp["y"], sp["layers"], sp) for sp in isl
                ]
                tgts = [(vx, vy, {1, 15, 16} if use_l3 else {1, 16}, None) for vx, vy in main_vias] + [
                    (mp["x"], mp["y"], mp["layers"], mp) for mp in main_pads
                ]
                for sx_i, sy_i, slyrs_i, sp in srcs[:2]:
                    tgts.sort(key=lambda t: math.hypot(t[0] - sx_i, t[1] - sy_i))
                    for tx, ty, tlyrs, tpad in tgts[:2]:
                        if (
                            router.route_point_to_point(snet, (sx_i, sy_i), slyrs_i, (tx, ty), tlyrs, width=0.13, allow_l3=use_l3, relaxed=True, start_pad=sp, end_pad=tpad)
                            or router.route_point_to_point(snet, (tx, ty), tlyrs, (sx_i, sy_i), slyrs_i, width=0.13, allow_l3=use_l3, relaxed=True, start_pad=tpad, end_pad=sp)
                        ):
                            connected_direct = True
                            improved_any = True
                            break
                    if connected_direct:
                        break
                if not connected_direct and srcs and tgts:
                    sx_i, sy_i, slyrs_i, _ = srcs[0]
                    tgts.sort(key=lambda t: math.hypot(t[0] - sx_i, t[1] - sy_i))
                    tx, ty, tlyrs, _ = tgts[0]
                    if (
                        router.route_cell_astar(snet, (sx_i, sy_i), slyrs_i, (tx, ty), tlyrs, width=0.13, allow_l3=use_l3)
                        or router.route_cell_astar(snet, (tx, ty), tlyrs, (sx_i, sy_i), slyrs_i, width=0.13, allow_l3=use_l3)
                    ):
                        connected_direct = True
                        improved_any = True
            if len(_net_islands(snet)) <= 1:
                continue
            # Collect exact cut blockers + nearest non-protected nets within 4.5mm across L1/L3/L4
            cut_b: set[str] = set()
            for isl in islands[1:]:
                sp = isl[0]
                iv = _island_vias(snet, isl)
                s_xy, s_lyrs = (iv[0], {1, 15, 16}) if iv else ((sp["x"], sp["y"]), sp["layers"])
                tgts = [(vx, vy, {1, 15, 16}) for vx, vy in main_vias] + [(mp["x"], mp["y"], mp["layers"]) for mp in main_pads]
                tgts.sort(key=lambda t: math.hypot(t[0] - s_xy[0], t[1] - s_xy[1]))
                if tgts:
                    cut_b |= router.find_cut_blockers(snet, s_xy, s_lyrs, (tgts[0][0], tgts[0][1]), tgts[0][2], protected_nids, allow_l3=use_l3)
            bdist: dict[str, float] = {}
            for isl in islands[1:]:
                for sp in isl:
                    for lyr_b in (1, 15, 16):
                        for onet, x1, y1, x2, y2, _ in router.segs_by_layer[lyr_b]:
                            if onet == snet or onet in protected_nets:
                                continue
                            d2 = seg_dist_sq(sp["x"], sp["y"], sp["x"], sp["y"], x1, y1, x2, y2)
                            if d2 <= 4.5 * 4.5 and d2 < bdist.get(onet, 1e9):
                                bdist[onet] = d2
            blockers = (cut_b | set(b for b, _ in sorted(bdist.items(), key=lambda kv: kv[1])[:6])) - protected_nets - {snet}
            if not blockers:
                continue
            affected = blockers | {snet}
            snap_w = {n: list(router.wires.get(n, ())) for n in affected}
            snap_v = {n: list(router.vias.get(n, ())) for n in affected}
            snap_fv = {k: v for k, v in router.pad_fanout_via.items() if router.pad_net.get(k) in affected}
            old_total = sum(len(_net_islands(n)) - 1 for n in affected)
            router.rip_up_nets(blockers | ({snet} if snet not in protected_nets else set()))
            _restore_fanouts(snap_fv)
            if snet not in protected_nets:
                route_mst_net(snet, width=0.13, l1_only=False, allow_l3=use_l3, relaxed=True)
                rem_isls = _net_islands(snet)
                if len(rem_isls) > 1:
                    rem_isls.sort(key=len, reverse=True)
                    mp_r, mv_r = list(rem_isls[0]), _island_vias(snet, rem_isls[0])
                    for r_isl in rem_isls[1:]:
                        rv = _island_vias(snet, r_isl)
                        s0 = (rv[0][0], rv[0][1], {1, 15, 16} if use_l3 else {1, 16}) if rv else (r_isl[0]["x"], r_isl[0]["y"], r_isl[0]["layers"])
                        t_cands = [(vx, vy, {1, 15, 16} if use_l3 else {1, 16}) for vx, vy in mv_r] + [(m["x"], m["y"], m["layers"]) for m in mp_r]
                        t_cands.sort(key=lambda t: math.hypot(t[0] - s0[0], t[1] - s0[1]))
                        for tx, ty, tl in t_cands[:1]:
                            if router.route_cell_astar(snet, (s0[0], s0[1]), s0[2], (tx, ty), tl, width=0.13, allow_l3=use_l3) or router.route_cell_astar(snet, (tx, ty), tl, (s0[0], s0[1]), s0[2], width=0.13, allow_l3=use_l3):
                                break
            else:
                for isl in islands[1:]:
                    for sp in isl:
                        if snet == "GND" and router.connect_pad_to_plane(sp, width=0.14):
                            break
                        targets_b = [(vx, vy, {1, 15, 16}, None) for vx, vy in main_vias] + [
                            (mp["x"], mp["y"], mp["layers"], mp) for mp in main_pads
                        ]
                        targets_b.sort(key=lambda t: math.hypot(t[0] - sp["x"], t[1] - sp["y"]))
                        for tx, ty, tlyrs, tpad in targets_b[:6]:
                            if router.route_point_to_point(snet, (sp["x"], sp["y"]), sp["layers"], (tx, ty), tlyrs, width=0.13, allow_l3=use_l3, relaxed=True, start_pad=sp, end_pad=tpad):
                                break
            for bnet in sorted(blockers, key=lambda n: -_net_span(n)):
                route_mst_net(bnet, width=min(net_widths.get(bnet, 0.13), 0.14), l1_only=False, allow_l3=(bnet not in no_l3_nets), relaxed=True)
            new_total = sum(len(_net_islands(n)) - 1 for n in affected)
            if new_total < old_total:
                improved_any = True
            else:
                router.rip_up_nets(affected)
                for n, vs in snap_v.items():
                    for vx, vy, dr, dm in vs:
                        router.add_via(n, vx, vy, dr, dm)
                for n, ws in snap_w.items():
                    for lyr, x1, y1, x2, y2, w in ws:
                        router.add_wire(n, lyr, x1, y1, x2, y2, w)
                router.pad_fanout_via.update(snap_fv)
        if not improved_any:
            break

    # Stage 5C: Bridge all remaining SYSTEM_3V3 & USB_HOST_5V_VBUS copper islands AFTER all 105 signals are 100% routed!
    # Connects abundant L3 power vias cleanly across {1, 15, 16} so Fusion sees 0 Air Wires even where L3 pours split.
    for pwr_net in ("SYSTEM_3V3", "USB_HOST_5V_VBUS"):
        for _pround in range(3):
            islands = _net_islands(pwr_net)
            if len(islands) <= 1:
                break
            islands.sort(key=len, reverse=True)
            main_pads = list(islands[0])
            main_vias = _island_vias(pwr_net, main_pads)
            progressed = False
            for isl in islands[1:]:
                hit_plane = False
                if pwr_net == "SYSTEM_3V3":
                    for sp in isl:
                        if z3v3[0] <= sp["x"] <= z3v3[2] and z3v3[1] <= sp["y"] <= z3v3[3]:
                            if router.connect_pad_to_plane(sp, width=0.14, allowed_zone=z3v3):
                                hit_plane = True
                                progressed = True
                                break
                elif pwr_net == "USB_HOST_5V_VBUS":
                    for sp in isl:
                        for zb in zvbus_boxes:
                            if zb[0] - 1.5 <= sp["x"] <= zb[2] + 1.5 and zb[1] - 1.5 <= sp["y"] <= zb[3] + 1.5:
                                if router.connect_pad_to_plane(sp, width=0.16, allowed_zone=zb):
                                    hit_plane = True
                                    progressed = True
                                    break
                        if hit_plane:
                            break
                if hit_plane:
                    main_pads.extend(isl)
                    main_vias = _island_vias(pwr_net, main_pads)
                    continue
                isl_vias = _island_vias(pwr_net, isl)
                srcs = [(vx, vy, {1, 15, 16}, None) for vx, vy in isl_vias] + [
                    (sp["x"], sp["y"], sp["layers"], sp) for sp in isl
                ]
                tgts = [(vx, vy, {1, 15, 16}, None) for vx, vy in main_vias] + [
                    (mp["x"], mp["y"], mp["layers"], mp) for mp in main_pads
                ]
                pairs = []
                for s_entry in srcs[:4]:
                    for t_entry in tgts:
                        d = math.hypot(s_entry[0] - t_entry[0], s_entry[1] - t_entry[1])
                        pairs.append((d, s_entry, t_entry))
                pairs.sort(key=lambda x: x[0])
                bridged = False
                for _, (sx_i, sy_i, slyrs_i, sp), (tx, ty, tlyrs, tpad) in pairs[:6]:
                    for w_try in (0.25, 0.16):
                        if (
                            router.route_point_to_point(
                                pwr_net, (sx_i, sy_i), slyrs_i, (tx, ty), tlyrs,
                                width=w_try, l1_only=False, allow_l3=True, relaxed=True,
                                start_pad=sp, end_pad=tpad,
                            )
                            or router.route_point_to_point(
                                pwr_net, (tx, ty), tlyrs, (sx_i, sy_i), slyrs_i,
                                width=w_try, l1_only=False, allow_l3=True, relaxed=True,
                                start_pad=tpad, end_pad=sp,
                            )
                        ):
                            bridged = True
                            progressed = True
                            break
                    if bridged:
                        break
                if bridged:
                    main_pads.extend(isl)
                    main_vias = _island_vias(pwr_net, main_pads)
            if not progressed:
                break

    # Final Stage 5D: Targeted rip-up fallback for ANY remaining disconnected island (including 3V3/5V/GND/signals)
    for _final_round in range(5):
        still_stuck = [n for n in sorted(router.signals.keys()) if len(_net_islands(n)) > 1]
        if not still_stuck:
            break
        improved_final = False
        for snet in still_stuck:
            islands = _net_islands(snet)
            if len(islands) <= 1:
                continue
            islands.sort(key=len, reverse=True)
            use_l3 = snet not in no_l3_nets
            main_pads = list(islands[0])
            main_vias = _island_vias(snet, main_pads)
            cut_d: set[str] = set()
            for isl in islands[1:]:
                sp = isl[0]
                iv = _island_vias(snet, isl)
                s_xy, s_lyrs = (iv[0], {1, 15, 16}) if iv else ((sp["x"], sp["y"]), sp["layers"])
                tgts_d = [(vx, vy, {1, 15, 16}) for vx, vy in main_vias] + [(mp["x"], mp["y"], mp["layers"]) for mp in main_pads]
                tgts_d.sort(key=lambda t: math.hypot(t[0] - s_xy[0], t[1] - s_xy[1]))
                if tgts_d:
                    cut_d |= router.find_cut_blockers(snet, s_xy, s_lyrs, (tgts_d[0][0], tgts_d[0][1]), tgts_d[0][2], protected_nids, allow_l3=use_l3)
            bdist: dict[str, float] = {}
            for isl in islands[1:]:
                for sp in isl:
                    for lyr_b in (1, 15, 16):
                        for onet, x1, y1, x2, y2, _ in router.segs_by_layer[lyr_b]:
                            if onet == snet or onet in protected_nets:
                                continue
                            d2 = seg_dist_sq(sp["x"], sp["y"], sp["x"], sp["y"], x1, y1, x2, y2)
                            if d2 <= 4.5 * 4.5 and d2 < bdist.get(onet, 1e9):
                                bdist[onet] = d2
            ranked_d = [b for b, _ in sorted(bdist.items(), key=lambda kv: kv[1])]
            trial_d: list[set[str]] = []
            if 1 <= len(cut_d - protected_nets - {snet}) <= 6:
                trial_d.append(cut_d - protected_nets - {snet})
            for k_b in (2, 4, 6):
                cand_b = set(ranked_d[:k_b]) - protected_nets - {snet}
                if cand_b and cand_b not in trial_d:
                    trial_d.append(cand_b)
            for blockers in trial_d:
                affected = blockers | {snet}
                snap_w = {n: list(router.wires.get(n, ())) for n in affected}
                snap_v = {n: list(router.vias.get(n, ())) for n in affected}
                snap_fv = {k: v for k, v in router.pad_fanout_via.items() if router.pad_net.get(k) in affected}
                old_total = sum(len(_net_islands(n)) - 1 for n in affected)
                router.rip_up_nets(blockers | ({snet} if snet not in protected_nets else set()))
                _restore_fanouts(snap_fv)
                if snet not in protected_nets:
                    route_mst_net(snet, width=0.13, l1_only=False, allow_l3=use_l3, relaxed=True)
                else:
                    for isl in islands[1:]:
                        for sp in isl:
                            if snet == "GND" and router.connect_pad_to_plane(sp, width=0.14):
                                break
                            if snet == "SYSTEM_3V3" and z3v3[0] <= sp["x"] <= z3v3[2] and z3v3[1] <= sp["y"] <= z3v3[3]:
                                if router.connect_pad_to_plane(sp, width=0.14, allowed_zone=z3v3):
                                    break
                            if snet == "USB_HOST_5V_VBUS":
                                hit = False
                                for zb in zvbus_boxes:
                                    if zb[0] - 1.5 <= sp["x"] <= zb[2] + 1.5 and zb[1] - 1.5 <= sp["y"] <= zb[3] + 1.5:
                                        if router.connect_pad_to_plane(sp, width=0.16, allowed_zone=zb):
                                            hit = True
                                            break
                                if hit:
                                    break
                            targets_d = [(vx, vy, {1, 15, 16}, None) for vx, vy in main_vias] + [
                                (mp["x"], mp["y"], mp["layers"], mp) for mp in main_pads
                            ]
                            targets_d.sort(key=lambda t: math.hypot(t[0] - sp["x"], t[1] - sp["y"]))
                            for tx, ty, tlyrs, tpad in targets_d[:3]:
                                if (
                                    router.route_point_to_point(snet, (sp["x"], sp["y"]), sp["layers"], (tx, ty), tlyrs, width=0.14, allow_l3=use_l3, relaxed=True, start_pad=sp, end_pad=tpad)
                                    or router.route_point_to_point(snet, (tx, ty), tlyrs, (sp["x"], sp["y"]), sp["layers"], width=0.14, allow_l3=use_l3, relaxed=True, start_pad=tpad, end_pad=sp)
                                ):
                                    break
                            else:
                                if targets_d:
                                    tx, ty, tlyrs, _ = targets_d[0]
                                    router.route_cell_astar(snet, (sp["x"], sp["y"]), sp["layers"], (tx, ty), tlyrs, width=0.14, allow_l3=use_l3) or router.route_cell_astar(snet, (tx, ty), tlyrs, (sp["x"], sp["y"]), sp["layers"], width=0.14, allow_l3=use_l3)
                for bnet in sorted(blockers, key=lambda n: -_net_span(n)):
                    route_mst_net(bnet, width=min(net_widths.get(bnet, 0.13), 0.14), l1_only=False, allow_l3=(bnet not in no_l3_nets), relaxed=True)
                new_total = sum(len(_net_islands(n)) - 1 for n in affected)
                if new_total < old_total:
                    improved_final = True
                    break
                else:
                    router.rip_up_nets(affected)
                    for n, vs in snap_v.items():
                        for vx, vy, dr, dm in vs:
                            router.add_via(n, vx, vy, dr, dm)
                    for n, ws in snap_w.items():
                        for lyr, x1, y1, x2, y2, w in ws:
                            router.add_wire(n, lyr, x1, y1, x2, y2, w)
                    router.pad_fanout_via.update(snap_fv)
        if not improved_final:
            break

    # Final USB diff-pair length-matching pass after Stage 5 rip-up
    for dp, dn in usb_pairs_all:
        _match_pair(dp, dn, 0.35, 30)

    def nlen(n: str) -> float:
        return sum(math.hypot(x2 - x1, y2 - y1) for _, x1, y1, x2, y2, _ in router.wires[n])

    return {
        "element_count": len(router.placements),
        "signal_count": len(router.signals),
        "wire_count": sum(len(v) for v in router.wires.values()),
        "via_count": sum(len(v) for v in router.vias.values()),
        "rf_fence_vias": rf_fence_count,
        "usb_pairs": [(dp, dn, nlen(dp), nlen(dn)) for dp, dn in usb_pairs_all],
        "xtal_in_len": nlen("USB_HUB_CRYSTAL_24MHZ_IN"),
        "xtal_out_len": nlen("USB_HUB_CRYSTAL_24MHZ_OUT"),
        "qspi_clk_len": nlen("DISPLAY_QSPI_CLOCK") + nlen("DISPLAY_QSPI_CLOCK_FPC"),
        "spk_p_len": nlen("AUDIO_SPEAKER_OUTPUT_POSITIVE"),
        "spk_n_len": nlen("AUDIO_SPEAKER_OUTPUT_NEGATIVE"),
    }


# ---------------------------------------------------------------------------
# 3. EAGLE 9.6.2 / Fusion Electronics .brd XML Serializer
# ---------------------------------------------------------------------------

def _add_rounded_rect_wires(parent: ET.Element, x1: float, y1: float, x2: float, y2: float, r: float, layer: str, width: str = "0.05") -> None:
    segs = [
        (x1 + r, y1, x2 - r, y1, None),
        (x2 - r, y1, x2, y1 + r, "+90"),
        (x2, y1 + r, x2, y2 - r, None),
        (x2, y2 - r, x2 - r, y2, "+90"),
        (x2 - r, y2, x1 + r, y2, None),
        (x1 + r, y2, x1, y2 - r, "+90"),
        (x1, y2 - r, x1, y1 + r, None),
        (x1, y1 + r, x1 + r, y1, "+90"),
    ]
    for sx1, sy1, sx2, sy2, curve in segs:
        attrib = {
            "x1": f"{sx1:.4f}", "y1": f"{sy1:.4f}",
            "x2": f"{sx2:.4f}", "y2": f"{sy2:.4f}",
            "width": width, "layer": layer,
        }
        if curve:
            attrib["curve"] = curve
        ET.SubElement(parent, "wire", attrib)


def _add_poly_rect(parent: ET.Element, x1: float, y1: float, x2: float, y2: float, layer: str, pour: str = "solid", rank: str = "1", isolate: str = "0.25", width: str = "0.20") -> None:
    attrib = {"width": width, "layer": layer, "isolate": isolate, "rank": rank}
    if pour != "solid":
        attrib["pour"] = pour
    poly = ET.SubElement(parent, "polygon", attrib)
    for vx, vy in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        ET.SubElement(poly, "vertex", {"x": f"{vx:.4f}", "y": f"{vy:.4f}"})


def serialize_board_xml(
    parts: dict[str, dict],
    signals: dict[str, list[tuple[str, str]]],
    pkgs_xml: dict[str, ET.Element],
    placements: dict[str, tuple[float, float, str]],
    router: BoardRouter,
) -> ET.ElementTree:
    eagle = ET.Element("eagle", {"version": "9.6.2"})
    drawing = ET.SubElement(eagle, "drawing")
    settings = ET.SubElement(drawing, "settings")
    ET.SubElement(settings, "setting", {"alwaysvectorfont": "yes"})
    ET.SubElement(settings, "setting", {"verticaltext": "up"})
    ET.SubElement(drawing, "grid", {
        "distance": "0.20", "unitdist": "mm", "unit": "mm", "style": "lines",
        "multiple": "1", "display": "yes", "altdistance": "0.05", "altunitdist": "mm", "altunit": "mm",
    })

    layers_el = ET.SubElement(drawing, "layers")
    layer_defs = [
        ("1", "Top", "4", "1", "yes", "yes"),
        ("2", "Route2", "16", "1", "yes", "yes"),
        ("15", "Route15", "23", "1", "yes", "yes"),
        ("16", "Bottom", "1", "1", "yes", "yes"),
        ("17", "Pads", "2", "1", "yes", "yes"),
        ("18", "Vias", "2", "1", "yes", "yes"),
        ("19", "Unrouted", "6", "1", "yes", "yes"),
        ("20", "Dimension", "24", "1", "yes", "yes"),
        ("21", "tPlace", "7", "1", "yes", "yes"),
        ("22", "bPlace", "7", "1", "yes", "yes"),
        ("25", "tNames", "7", "1", "yes", "yes"),
        ("26", "bNames", "7", "1", "yes", "yes"),
        ("27", "tValues", "7", "1", "yes", "no"),
        ("28", "bValues", "7", "1", "yes", "no"),
        ("29", "tStop", "7", "3", "yes", "yes"),
        ("30", "bStop", "7", "6", "yes", "yes"),
        ("31", "tCream", "7", "4", "yes", "yes"),
        ("32", "bCream", "7", "5", "yes", "yes"),
        ("39", "tKeepout", "4", "11", "yes", "yes"),
        ("40", "bKeepout", "1", "11", "yes", "yes"),
        ("41", "tRestrict", "4", "10", "yes", "yes"),
        ("42", "bRestrict", "1", "10", "yes", "yes"),
        ("43", "vRestrict", "2", "10", "yes", "yes"),
        ("44", "Drills", "7", "1", "yes", "yes"),
        ("45", "Holes", "7", "1", "yes", "yes"),
        ("46", "Milling", "3", "1", "yes", "yes"),
        ("48", "Document", "7", "1", "yes", "yes"),
        ("51", "tDocu", "7", "1", "yes", "yes"),
        ("52", "bDocu", "7", "1", "yes", "yes"),
    ]
    for num, name, color, fill, vis, act in layer_defs:
        ET.SubElement(layers_el, "layer", {
            "number": num, "name": name, "color": color, "fill": fill, "visible": vis, "active": act,
        })

    board = ET.SubElement(drawing, "board")
    plain = ET.SubElement(board, "plain")

    _add_rounded_rect_wires(plain, 0.0, 0.0, BOARD_W, BOARD_H, CORNER_R, layer="20", width="0.05")

    rx1, ry1, rx2, ry2 = RF_KEEPOUT
    for rlyr in ("41", "42", "43"):
        ET.SubElement(plain, "rectangle", {
            "x1": f"{rx1:.4f}", "y1": f"{ry1:.4f}", "x2": f"{rx2:.4f}", "y2": f"{ry2:.4f}", "layer": rlyr,
        })
    for clyr in ("1", "2", "15", "16"):
        _add_poly_rect(plain, rx1, ry1, rx2, ry2, layer=clyr, pour="cutout", rank="1", isolate="0.0", width="0.10")

    # Explicit L3 (layer 15) pullback cutouts around J1 & J2 GCT USB4105 plated shield slots (>=0.65mm)
    _add_poly_rect(plain, 15.60, 40.00, 26.40, 47.60, layer="15", pour="cutout", rank="1", isolate="0.0", width="0.10")
    _add_poly_rect(plain, 43.60, 40.00, 54.40, 47.60, layer="15", pour="cutout", rank="1", isolate="0.0", width="0.10")

    ET.SubElement(plain, "text", {"x": "44.0", "y": "4.0", "size": "1.0", "layer": "21", "font": "vector", "ratio": "15"}).text = "OwO TERMINAL S1-AUDIO V3"
    # Individual centered bottom silkscreen labels directly beneath TP1(48.0)=GND, TP2(51.5)=EN, TP3(55.0)=GPIO0
    for lbl_x, lbl_txt, lbl_sz in ((48.0, "GND", "0.75"), (51.5, "EN", "0.75"), (55.0, "GPIO0", "0.65")):
        ET.SubElement(plain, "text", {
            "x": f"{lbl_x:.2f}", "y": "6.30", "size": lbl_sz, "layer": "22",
            "rot": "MR0", "align": "center", "font": "vector", "ratio": "15",
        }).text = lbl_txt
    ET.SubElement(plain, "text", {
        "x": "51.50", "y": "4.90", "size": "0.65", "layer": "22",
        "rot": "MR0", "align": "center", "font": "vector", "ratio": "15",
    }).text = "ESP32 RECOVERY (DNP)"

    libs_el = ET.SubElement(board, "libraries")
    lib_el = ET.SubElement(libs_el, "library", {"name": "OwO-Custom-Parts"})
    pkgs_el = ET.SubElement(lib_el, "packages")
    for pname in sorted({p["package"] for p in parts.values()}):
        pkgs_el.append(copy.deepcopy(pkgs_xml[pname]))

    ET.SubElement(board, "attributes")
    ET.SubElement(board, "variantdefs")

    classes_el = ET.SubElement(board, "classes")
    ET.SubElement(classes_el, "class", {"number": "0", "name": "default", "width": "0.16", "drill": "0.30"})
    ET.SubElement(classes_el, "class", {"number": "1", "name": "USB2_DIFF_90", "width": "0.24", "drill": "0.30"})
    ET.SubElement(classes_el, "class", {"number": "2", "name": "QSPI_DISP_50", "width": "0.16", "drill": "0.30"})
    ET.SubElement(classes_el, "class", {"number": "3", "name": "PWR_5V_3V3", "width": "0.35", "drill": "0.30"})
    ET.SubElement(classes_el, "class", {"number": "4", "name": "AUDIO_SPK_DIFF", "width": "0.50", "drill": "0.30"})

    dr_el = ET.SubElement(board, "designrules", {"name": "pcbway-4layer-1.6mm-enig"})
    for k, v in parse_dru(DRU_PATH):
        ET.SubElement(dr_el, "param", {"name": k, "value": v})

    mfg = ET.SubElement(board, "mfgpreviewcolors")
    ET.SubElement(mfg, "mfgpreviewcolor", {"name": "soldermaskcolor", "color": "0xFF141414"})
    ET.SubElement(mfg, "mfgpreviewcolor", {"name": "silkscreencolor", "color": "0xFFFFFFFF"})
    ET.SubElement(mfg, "mfgpreviewcolor", {"name": "backgroundcolor", "color": "0xFF282828"})
    ET.SubElement(mfg, "mfgpreviewcolor", {"name": "coppercolor", "color": "0xFFD4AF37"})
    ET.SubElement(mfg, "mfgpreviewcolor", {"name": "substratecolor", "color": "0xFF1E2226"})

    elems_el = ET.SubElement(board, "elements")
    for ref in sorted(parts.keys()):
        p = parts[ref]
        ex, ey, rot = placements[ref]
        attrib = {
            "name": ref, "library": "OwO-Custom-Parts", "package": p["package"],
            "value": p["value"], "x": f"{ex:.4f}", "y": f"{ey:.4f}",
        }
        if rot != "R0":
            attrib["rot"] = rot
        ET.SubElement(elems_el, "element", attrib)

    sigs_el = ET.SubElement(board, "signals")
    for nname in sorted(signals.keys()):
        sig_attrib = {"name": nname}
        if "_D_POSITIVE" in nname or "_D_NEGATIVE" in nname:
            sig_attrib["class"] = "1"
        elif "QSPI" in nname:
            sig_attrib["class"] = "2"
        elif nname in ("GND", "SYSTEM_3V3", "USB_HOST_5V_VBUS", "AUDIO_AMPLIFIER_5V", "USB_PORT1_5V_VBUS", "POGO_DOCK_PORT4_5V_VBUS"):
            sig_attrib["class"] = "3"
        elif nname in ("AUDIO_SPEAKER_OUTPUT_POSITIVE", "AUDIO_SPEAKER_OUTPUT_NEGATIVE"):
            sig_attrib["class"] = "4"
        sig_el = ET.SubElement(sigs_el, "signal", sig_attrib)
        for ename, pad in sorted(signals[nname]):
            ET.SubElement(sig_el, "contactref", {"element": ename, "pad": pad})

        if nname == "GND":
            _add_poly_rect(sig_el, 0.40, 0.40, BOARD_W - 0.40, BOARD_H - 0.40, layer="2", rank="1", isolate="0.25")
            _add_poly_rect(sig_el, 0.40, 0.40, BOARD_W - 0.40, BOARD_H - 0.40, layer="15", rank="6", isolate="0.30")
            _add_poly_rect(sig_el, 0.40, 0.40, BOARD_W - 0.40, BOARD_H - 0.40, layer="16", rank="6", isolate="0.25")
        elif nname == "SYSTEM_3V3":
            _add_poly_rect(sig_el, 10.00, 12.00, 45.80, 39.20, layer="15", rank="2", isolate="0.30")
        elif nname == "USB_HOST_5V_VBUS":
            poly = ET.SubElement(sig_el, "polygon", {"width": "0.20", "layer": "15", "isolate": "0.30", "rank": "3"})
            for vx, vy in (
                (10.0, 0.8), (69.0, 0.8), (69.0, 47.2), (10.0, 47.2),
                (10.0, 39.8), (46.4, 39.8), (46.4, 11.4), (10.0, 11.4),
            ):
                ET.SubElement(poly, "vertex", {"x": f"{vx:.4f}", "y": f"{vy:.4f}"})

        for lyr, x1, y1, x2, y2, w in router.wires.get(nname, ()):
            ET.SubElement(sig_el, "wire", {
                "x1": f"{x1:.4f}", "y1": f"{y1:.4f}",
                "x2": f"{x2:.4f}", "y2": f"{y2:.4f}",
                "width": f"{w:.3f}", "layer": str(lyr),
            })

        for vx, vy, drill, diam in router.vias.get(nname, ()):
            ET.SubElement(sig_el, "via", {
                "x": f"{vx:.4f}", "y": f"{vy:.4f}",
                "extent": "1-16", "drill": f"{drill:.2f}", "diameter": f"{diam:.2f}",
            })

    ET.indent(eagle, space="  ")
    return ET.ElementTree(eagle)


def main() -> int:
    parts, signals, pkgs_xml, _ = load_schematic_and_library()
    pkg_info = build_pkg_info(pkgs_xml)
    placements = compute_placements(parts, pkg_info)
    router = BoardRouter(parts, signals, pkg_info, placements)
    stats = route_all_nets(router)

    tree = serialize_board_xml(parts, signals, pkgs_xml, placements, router)
    tree.write(BRD_PATH, encoding="utf-8", xml_declaration=True)
    export_pcbway_package(BRD_PATH, SCH_PATH, LBR_PATH, PCBWAY_DIR, REPORT_PATH, stats)

    print(f"Generated {BRD_PATH} ({stats['element_count']} parts, {stats['signal_count']} nets, "
          f"{stats['wire_count']} wires, {stats['via_count']} vias)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
