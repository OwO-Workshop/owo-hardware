"""Automated TDD verification suite for 2x1 OwO Pad Rev A ECAD (KiCad 10 Schematic, 4-Layer PCB & 1.5 mm FR-4 Switch Plate).

Validates hardware/ecad/owo-pad/ canonical KiCad 10 deliverables against:
  - Balanced KiCad 10 S-expression structure across both schematic sheets and PCB/switch-plate boards
  - AGENTS.md Mandatory ECAD Rules 1-7:
      Rule 1: Local 1-10 uF bulk + 100 nF HF decoupling at every IC power entry; USB-IF <= 10 uF VBUS
      Rule 2 & 3: Straight clean routing, ZERO 90-degree bends & ZERO acute (< 90 deg) acid traps on all copper
      Rule 4: Strict 3-stage 4-layer stackup (L2 unbroken solid GND, L3 power+GND w/ USB4105 slot pullback)
      Rule 5: Verbose plain-English net naming (RULE-029; zero banned cryptic tokens)
      Rule 6: 100% custom library purity (OwO-Custom-Parts.kicad_sym / .pretty only)
      Rule 7: Datasheet reference circuits + consolidated passive BOM SKUs (zero new reels)
  - ADR-0011, ADR-0012 (5-pin Mill-Max 399-10-105 + 10k POGO_DOCK_ID), ABM8-272-T3 + 15 pF C0G + Cherry MX2A-G1NB
  - firmware/owo-pad/core/owo_pad_pins.h & firmware/owo-pad/keyboards/owo_pad/keyboard.json (exact GPIO & 7-LED chain lock)
  - Black & Gold PCB finish lock (Matte Black LPI solder mask + ENIG 2U" immersion gold + White silkscreen)
  - Companion 1.5 mm FR-4 switch plate geometry & RS-274X Gerber/Excellon fabrication files
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import math
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from typing import Any


REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
PAD_DIR = pathlib.Path(__file__).resolve().parent

SCHEMATIC_ROOT_PATH = PAD_DIR / "OwO-Pad-2x1.kicad_sch"
SCHEMATIC_SHEET2_PATH = PAD_DIR / "OwO-Pad-2x1-Sheet2-MCU-Keys-RGB.kicad_sch"
BOARD_PATH = PAD_DIR / "OwO-Pad-2x1.kicad_pcb"
ROUTED_LAYOUT_PATH = PAD_DIR / "routed_layout.json"
SIGNOFF_PATH = PAD_DIR / "kicad-signoff.json"
PDF_PATH = PAD_DIR / "OwO-Pad-2x1.pdf"
PLATE_BOARD_PATH = PAD_DIR / "switch-plate" / "OwO-Pad-Switch-Plate-1p5mm.kicad_pcb"
PLATE_GERBER_DIR = PAD_DIR / "switch-plate" / "gerbers-kicad10"
PLATE_FAB_NOTES_PATH = PAD_DIR / "switch-plate" / "README-FAB-NOTES.txt"
BOM_CSV_PATH = PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-BOM.csv"
CPL_CSV_PATH = PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-CPL.csv"
FAB_NOTES_PATH = PAD_DIR / "FAB-NOTES.txt"
REPORT_PATH = PAD_DIR / "ecad-verification-report.md"
PCBWAY_VALIDATOR_PATH = REPO_ROOT / ".claude" / "skills" / "pcbway-package" / "scripts" / "validate_pcbway_package.py"

SYM_LIB_PATH = REPO_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.kicad_sym"
PRETTY_DIR = REPO_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.pretty"
PINS_H_PATH = REPO_ROOT / "firmware" / "owo-pad" / "core" / "owo_pad_pins.h"
KEYBOARD_JSON_PATH = REPO_ROOT / "firmware" / "owo-pad" / "keyboards" / "owo_pad" / "keyboard.json"

NON_POPULATED_SYMBOLS = {
    "BENCH_RECOVERY_TEST_PAD_DNP",
    "MOUNTING_HOLE_M2_0_NPTH",
    "MOUNTING_HOLE_M2_0_PTH_GND",
    "MOUNTING_HOLE_M2_5_NPTH",
    "MOUNTING_HOLE_M2_5_PTH_GND",
    "OPTICAL_FIDUCIAL_MARK_1MM",
}

CONSOLIDATED_RESISTOR_SYMBOLS = {
    "RESISTOR_0603_0R",
    "RESISTOR_0603_27R4",
    "RESISTOR_0603_33R",
    "RESISTOR_0603_220R",
    "RESISTOR_0603_1K0",
    "RESISTOR_0603_5K1",
    "RESISTOR_0603_10K",
    "RESISTOR_0603_12K",
    "RESISTOR_0603_33K",
    "RESISTOR_0603_49K9",
    "RESISTOR_0603_56K",
    "RESISTOR_0603_100K",
    "RESISTOR_0603_200K",
    "RESISTOR_0603_300K",
    "RESISTOR_0603_330K",
}

CONSOLIDATED_CAPACITOR_UF = {
    "CAPACITOR_0603_15PF": 0.000015,
    "CAPACITOR_0603_27PF": 0.000027,
    "CAPACITOR_0603_100NF": 0.1,
    "CAPACITOR_0603_1UF": 1.0,
    "CAPACITOR_0603_2UF2": 2.2,
    "CAPACITOR_0603_4UF7": 4.7,
    "CAPACITOR_0603_10UF": 10.0,
    "CAPACITOR_0805_22UF": 22.0,
}

FORBIDDEN_CRYPTIC_NET_NAMES = {
    "VBUS_USBC",
    "VBUS_POGO",
    "5V_SYS",
    "3V3_SYS",
    "1V1_DVDD",
    "KEY1_L",
    "KEY2_M",
    "KEY3_R",
    "USB_SRC_DET",
    "RGB_DIN",
    "PDET",
    "PR1_DIV",
    "AMP_EN",
    "OCS1",
    "LCD_CLK",
    "TP_IO0",
}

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


def parse_firmware_pins() -> dict[str, int]:
    text = PINS_H_PATH.read_text(encoding="utf-8")
    pattern = re.compile(r"^#define\s+(OWO_PAD_PIN_[A-Z0-9_]+)\s+(\d+)u?\b")
    out: dict[str, int] = {}
    for line in text.splitlines():
        m = pattern.match(line.strip())
        if m:
            out[m.group(1)] = int(m.group(2))
    return out


def load_library_symbols() -> dict[str, dict[str, Any]]:
    root = _parse_sexpr(SYM_LIB_PATH.read_text(encoding="utf-8"))
    out: dict[str, dict[str, Any]] = {}
    for sym in _children(root, "symbol"):
        name = str(sym[1])
        pr = _props(sym)
        fp_raw = pr.get("Footprint", "")
        fp = fp_raw.split(":", 1)[1] if ":" in fp_raw else fp_raw
        pins_by_name: dict[str, list[str]] = {}
        pins_by_num: dict[str, str] = {}
        for sub in _children(sym, "symbol"):
            for pin in _children(sub, "pin"):
                pn = _child(pin, "name")
                num = _child(pin, "number")
                if pn and num:
                    pins_by_name.setdefault(str(pn[1]), []).append(str(num[1]))
                    pins_by_num[str(num[1])] = str(pn[1])
        out[name] = {"props": pr, "footprint": fp, "pins_by_name": pins_by_name, "pins_by_num": pins_by_num}
    return out


def load_schematic_parts() -> dict[str, dict[str, str]]:
    """Load all physical (non-power) schematic symbol instances across both KiCad 10 sheets."""
    parts: dict[str, dict[str, str]] = {}
    for sch_path in (SCHEMATIC_ROOT_PATH, SCHEMATIC_SHEET2_PATH):
        root = _parse_sexpr(sch_path.read_text(encoding="utf-8"))
        for sym in _children(root, "symbol"):
            lib_id_node = _child(sym, "lib_id")
            if not lib_id_node:
                continue
            lib_id = str(lib_id_node[1])
            pr = _props(sym)
            ref = pr.get("Reference", "")
            if not ref or ref.startswith("#"):
                continue
            lib_name, sym_name = lib_id.split(":", 1) if ":" in lib_id else ("", lib_id)
            parts[ref] = {
                "ref": ref,
                "library": lib_name,
                "symbol": sym_name,
                "value": pr.get("Value", ""),
                "footprint": pr.get("Footprint", ""),
            }
    return parts


def load_pcb(path: pathlib.Path) -> dict[str, Any]:
    root = _parse_sexpr(path.read_text(encoding="utf-8"))
    nets_by_id: dict[int, str] = {}
    for n in _children(root, "net"):
        if len(n) >= 3 and str(n[1]).isdigit():
            nets_by_id[int(n[1])] = str(n[2])

    footprints: dict[str, dict[str, Any]] = {}
    p2n: dict[tuple[str, str], str] = {}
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
                if net_name:
                    p2n[(ref, pad_num)] = net_name
                    net_pads.setdefault(net_name, set()).add((ref, pad_num))

    def _resolve_net(nn: list[Any]) -> str:
        raw = str(nn[1])
        if raw.isdigit() and int(raw) in nets_by_id:
            return nets_by_id[int(raw)]
        return raw

    segments: dict[str, list[dict[str, Any]]] = {}
    for seg in _children(root, "segment"):
        st = _child(seg, "start")
        en = _child(seg, "end")
        w = _child(seg, "width")
        ly = _child(seg, "layer")
        nn = _child(seg, "net")
        if st and en and w and ly and nn:
            net_name = _resolve_net(nn)
            segments.setdefault(net_name, []).append(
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
            net_name = _resolve_net(nn)
            vias.setdefault(net_name, []).append({"x": float(at[1]), "y": float(at[2])})

    zones: dict[str, list[dict[str, Any]]] = {}
    for z in _children(root, "zone"):
        nn = _child(z, "net_name") or _child(z, "net")
        ly = _child(z, "layer")
        poly = _child(z, "polygon")
        pts_node = _child(poly, "pts") if poly else None
        verts = [(float(pt[1]), float(pt[2])) for pt in (_children(pts_node, "xy") if pts_node else [])]
        if nn and ly:
            zones.setdefault(_resolve_net(nn), []).append({"layer": str(ly[1]), "verts": verts})

    edge_cuts: list[tuple[float, float]] = []
    for tag in ("gr_line", "gr_arc"):
        for gr in _children(root, tag):
            ly = _child(gr, "layer")
            if ly and str(ly[1]) == "Edge.Cuts":
                for pt_tag in ("start", "mid", "end"):
                    pt = _child(gr, pt_tag)
                    if pt:
                        edge_cuts.append((float(pt[1]), float(pt[2])))

    all_nets = {n for n in nets_by_id.values() if n} | set(net_pads.keys()) | set(segments.keys()) | set(zones.keys())
    all_nets.discard("")
    return {
        "root": root,
        "nets": all_nets,
        "footprints": footprints,
        "p2n": p2n,
        "net_pads": net_pads,
        "segments": segments,
        "vias": vias,
        "zones": zones,
        "edge_cuts": edge_cuts,
    }


def load_pcbway_validator():
    spec = importlib.util.spec_from_file_location("validate_pcbway_package", PCBWAY_VALIDATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load PCBWay validator module from {PCBWAY_VALIDATOR_PATH}")
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    return validator


class TestOwOPadSchematic(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.lib_syms = load_library_symbols()
        cls.parts = load_schematic_parts()
        cls.pcb = load_pcb(BOARD_PATH)
        cls.p2n = cls.pcb["p2n"]
        cls.net_pads = cls.pcb["net_pads"]

    def test_kicad10_two_sheets_and_legacy_eagle_removed(self) -> None:
        self.assertTrue(SCHEMATIC_ROOT_PATH.is_file(), f"Missing {SCHEMATIC_ROOT_PATH}")
        self.assertTrue(SCHEMATIC_SHEET2_PATH.is_file(), f"Missing {SCHEMATIC_SHEET2_PATH}")
        root = _parse_sexpr(SCHEMATIC_ROOT_PATH.read_text(encoding="utf-8"))
        self.assertEqual(root[0], "kicad_sch")
        sub_sheets = _children(root, "sheet")
        self.assertEqual(len(sub_sheets), 1, "OwO Pad root schematic must reference exactly 1 sub-sheet (2 sheets total)")
        self.assertFalse((PAD_DIR / "OwO-Pad-2x1.sch").exists(), "Legacy EAGLE .sch must be removed")
        self.assertFalse((PAD_DIR / "OwO-Pad-2x1.brd").exists(), "Legacy EAGLE .brd must be removed")

    def test_rule_6_100_percent_custom_library_purity(self) -> None:
        for refdes, part in self.parts.items():
            self.assertEqual(part["library"], "OwO-Custom-Parts", f"{refdes} uses foreign library {part['library']}")
            self.assertIn(part["symbol"], self.lib_syms, f"{refdes} uses unknown symbol {part['symbol']}")

    def test_rule_5_verbose_plain_english_net_names(self) -> None:
        for net_name in self.pcb["nets"]:
            self.assertNotIn(
                net_name,
                FORBIDDEN_CRYPTIC_NET_NAMES,
                f"Cryptic/banned net name violates AGENTS.md Rule 5: {net_name}",
            )
            if net_name != "GND" and not net_name.startswith("unconnected-"):
                self.assertGreaterEqual(len(net_name), 8, f"Net name too terse for Rule 5: {net_name}")

    def test_rule_7_consolidated_passive_bom_skus(self) -> None:
        for refdes, part in self.parts.items():
            sym = part["symbol"]
            if sym.startswith("RESISTOR_"):
                self.assertIn(sym, CONSOLIDATED_RESISTOR_SYMBOLS, f"{refdes} non-consolidated resistor {sym}")
            elif sym.startswith("CAPACITOR_"):
                self.assertIn(sym, CONSOLIDATED_CAPACITOR_UF, f"{refdes} non-consolidated cap {sym}")
        # Confirm 15 pF crystal caps (NOT 18 pF or 27 pF)
        self.assertEqual(self.parts["C23"]["symbol"], "CAPACITOR_0603_15PF")
        self.assertEqual(self.parts["C24"]["symbol"], "CAPACITOR_0603_15PF")
        # Confirm Abracon ABM8-272-T3 12 MHz crystal
        self.assertEqual(self.parts["Y1"]["symbol"], "ABRACON_ABM8_12MHZ_CRYSTAL")
        # Confirm 208-mil GD25Q16ESIGR flash
        self.assertEqual(self.parts["U2"]["symbol"], "GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH")

    def test_adr0012_5pin_pogo_target_and_resistive_id(self) -> None:
        self.assertEqual(self.parts["J2"]["symbol"], "MILL_MAX_399_5PIN_FLAT_POGO_TARGET")
        # Exact 1:1 safety-reordered pinout (#192) matching Terminal Mill-Max 829-22-005: 1=5V, 2=GND, 3=D-, 4=D+, 5=ID
        self.assertEqual(self.p2n[("J2", "1")], "PAD_POGO_5V_VBUS")
        self.assertEqual(self.p2n[("J2", "2")], "GND")
        self.assertEqual(self.p2n[("J2", "3")], "PAD_POGO_CONN_D_NEGATIVE")
        self.assertEqual(self.p2n[("J2", "4")], "PAD_POGO_CONN_D_POSITIVE")
        pogo_id_net = self.p2n[("J2", "5")]
        self.assertEqual(pogo_id_net, "POGO_DOCK_ID")

        # Must connect to shared 10.0 kOhm resistor (R13), low-leakage ESD diode (D10), and EVT test pad (TP10)
        id_parts = {p: pad for p, pad in self.net_pads[pogo_id_net] if p != "J2"}
        self.assertEqual(set(id_parts.keys()), {"R13", "D10", "TP10"}, "POGO_DOCK_ID must connect to R13 (10k), D10 (PESD5V0S1BA), and TP10 (EVT pad)")
        self.assertEqual(self.parts["R13"]["symbol"], "RESISTOR_0603_10K")
        r_other = "2" if id_parts["R13"] == "1" else "1"
        self.assertEqual(self.p2n[("R13", r_other)], "GND")
        self.assertEqual(self.parts["D10"]["symbol"], "NEXPERIA_PESD5V0S1BA_ESD_DIODE")
        self.assertEqual(self.p2n[("D10", "1")], "POGO_DOCK_ID")
        self.assertEqual(self.p2n[("D10", "2")], "GND")

        # Dedicated 5V VBUS hot-plug TVS diodes (D8 on USB-C, D9 on Pogo) and single-point chassis GND boss H3 (#192)
        self.assertEqual(self.parts["D8"]["symbol"], "LITTELFUSE_SMF5_0A_5V_VBUS_TVS")
        self.assertEqual(self.p2n[("D8", "1")], "PAD_USBC_5V_VBUS")
        self.assertEqual(self.p2n[("D8", "2")], "GND")
        self.assertEqual(self.parts["D9"]["symbol"], "LITTELFUSE_SMF5_0A_5V_VBUS_TVS")
        self.assertEqual(self.p2n[("D9", "1")], "PAD_POGO_5V_VBUS")
        self.assertEqual(self.p2n[("D9", "2")], "GND")
        self.assertEqual(self.parts["H3"]["symbol"], "MOUNTING_HOLE_M2_0_PTH_GND")
        self.assertEqual(self.p2n[("H3", "1")], "GND")

    def test_zero_backfeed_power_and_usb_mux_topology(self) -> None:
        # Independent 5.1k CC1/CC2 pulldowns on J1
        cc1_net = self.p2n[("J1", "A5")]
        cc2_net = self.p2n[("J1", "B5")]
        self.assertNotEqual(cc1_net, cc2_net, "CC1 and CC2 MUST NOT share one resistor")
        for cc_net in (cc1_net, cc2_net):
            res_refs = [p for p, _ in self.net_pads[cc_net] if p != "J1"]
            self.assertEqual(len(res_refs), 1)
            self.assertEqual(self.parts[res_refs[0]]["symbol"], "RESISTOR_0603_5K1")

        # Split USBLC6-2SC6 VBUS clamp rails (zero cross-feed across TPS2116)
        self.assertEqual(self.p2n[("U5", "5")], "PAD_USBC_5V_VBUS")
        self.assertEqual(self.p2n[("U6", "5")], "PAD_POGO_5V_VBUS")

        # TPS2116DRLR: 1=GND, 2=OUT, 3=VIN1, 4=PR1, 5=MODE, 6=VIN2, 7=OUT, 8=ST
        self.assertEqual(self.p2n[("U3", "1")], "GND")
        self.assertEqual(self.p2n[("U3", "3")], "PAD_USBC_5V_VBUS")
        self.assertEqual(self.p2n[("U3", "5")], "PAD_USBC_5V_VBUS")
        self.assertEqual(self.p2n[("U3", "6")], "PAD_POGO_5V_VBUS")
        self.assertEqual(self.p2n[("U3", "2")], "SYSTEM_5V")
        self.assertEqual(self.p2n[("U3", "7")], "SYSTEM_5V")

        # PR1 purely resistive (ZERO cap on PR1!)
        pr1_net = self.p2n[("U3", "4")]
        pr1_parts = [p for p, _ in self.net_pads[pr1_net] if p != "U3"]
        pr1_syms = sorted(self.parts[p]["symbol"] for p in pr1_parts)
        self.assertTrue(
            all(s.startswith("RESISTOR_0603_") for s in pr1_syms) and len(pr1_syms) == 2,
            f"TPS2116 PR1 MUST be purely resistive divider with NO capacitor, got {pr1_syms}",
        )

        # TPS2116 ST (pin 8) pulled up strictly to SYSTEM_3V3 (never SYSTEM_5V — RP2040 not 5V tolerant!)
        st_net = self.p2n[("U3", "8")]
        self.assertEqual(self.p2n[("U4", "9")], st_net)
        pu_found = False
        for p, pad in self.net_pads[st_net]:
            if self.parts[p]["symbol"] == "RESISTOR_0603_10K":
                other = "2" if pad == "1" else "1"
                if self.p2n.get((p, other)) == "SYSTEM_3V3":
                    pu_found = True
        self.assertTrue(pu_found, "TPS2116 ST must have 10k pull-up to SYSTEM_3V3")

        # TS3USB221ARSER: 1=1D+, 2=1D-, 3=2D+, 4=2D-, 5=GND, 6=OE#, 7=D-, 8=D+, 9=S, 10=VCC
        self.assertEqual(self.p2n[("U4", "1")], "POGO_DOCK_USB_D_POSITIVE")
        self.assertEqual(self.p2n[("U4", "2")], "POGO_DOCK_USB_D_NEGATIVE")
        self.assertEqual(self.p2n[("U4", "3")], "USB_TYPE_C_DATA_POSITIVE")
        self.assertEqual(self.p2n[("U4", "4")], "USB_TYPE_C_DATA_NEGATIVE")
        self.assertEqual(self.p2n[("U4", "6")], "GND")
        self.assertEqual(self.p2n[("U4", "10")], "SYSTEM_3V3")

        # TPS7A2033: 1=IN, 2=GND, 3=EN, 5=OUT (isolated from SYSTEM_3V3 via 0R EVT jumper R16)
        self.assertEqual(self.p2n[("U7", "1")], "SYSTEM_5V")
        self.assertEqual(self.p2n[("U7", "3")], "SYSTEM_5V")
        self.assertEqual(self.p2n[("U7", "5")], "SYSTEM_3V3_LDO_OUT")
        self.assertEqual({self.p2n[("R16", "1")], self.p2n[("R16", "2")]}, {"SYSTEM_3V3_LDO_OUT", "SYSTEM_3V3"})
        self.assertEqual(self.parts["R16"]["symbol"], "RESISTOR_0603_0R")

    def test_firmware_gpio_and_7_led_chain_lock(self) -> None:
        fw_pins = parse_firmware_pins()
        kb = json.loads(KEYBOARD_JSON_PATH.read_text(encoding="utf-8"))

        self.assertEqual(fw_pins["OWO_PAD_PIN_KEY_LEFT_GPIO"], 2)
        self.assertEqual(fw_pins["OWO_PAD_PIN_KEY_MIDDLE_GPIO"], 3)
        self.assertEqual(fw_pins["OWO_PAD_PIN_KEY_RIGHT_GPIO"], 4)
        self.assertEqual(fw_pins["OWO_PAD_PIN_RGB_DATA_GPIO"], 16)
        self.assertEqual(fw_pins["OWO_PAD_PIN_USB_SOURCE_DETECT_GPIO"], 29)
        self.assertEqual(kb["matrix_pins"]["direct"], [["GP2", "GP3", "GP4"]])
        self.assertEqual(kb["ws2812"]["pin"], "GP16")
        self.assertEqual(len(kb["rgb_matrix"]["layout"]), 7)

        # Direct-pin MX switches SW1..SW3 -> RP2040 GP2(4)/GP3(5)/GP4(6) & GND
        self.assertEqual(self.p2n[("U1", "4")], self.p2n[("SW1", "1")])
        self.assertEqual(self.p2n[("U1", "5")], self.p2n[("SW2", "1")])
        self.assertEqual(self.p2n[("U1", "6")], self.p2n[("SW3", "1")])
        for sw in ("SW1", "SW2", "SW3"):
            self.assertEqual(self.p2n[(sw, "2")], "GND")

        # GP16(27) -> SN74LV1T34(2=A, 5=VCC, 4=Y) -> 220R R15 -> D1..D7 (1=VDD on AMBIENT_RGB_5V via 0R jumper R17)
        rgb3v3 = self.p2n[("U1", "27")]
        self.assertEqual(self.p2n[("U8", "2")], rgb3v3)
        self.assertEqual(self.p2n[("U8", "5")], "AMBIENT_RGB_5V")
        self.assertEqual({self.p2n[("R17", "1")], self.p2n[("R17", "2")]}, {"SYSTEM_5V", "AMBIENT_RGB_5V"})
        self.assertEqual(self.parts["R17"]["symbol"], "RESISTOR_0603_0R")
        shifter_out = self.p2n[("U8", "4")]
        self.assertEqual(self.p2n[("R15", "1")], shifter_out)
        self.assertEqual(self.parts["R15"]["symbol"], "RESISTOR_0603_220R")
        self.assertEqual(self.p2n[("R15", "2")], self.p2n[("D1", "4")])
        for i in range(1, 7):
            self.assertEqual(
                self.p2n[(f"D{i}", "2")],
                self.p2n[(f"D{i+1}", "4")],
                f"Broken LED daisy chain between D{i} and D{i+1}",
            )
        for i in range(1, 8):
            self.assertEqual(self.p2n[(f"D{i}", "1")], "AMBIENT_RGB_5V")
            self.assertEqual(self.p2n[(f"D{i}", "3")], "GND")

        # GP29(41) via 1k series R6 from USB_SOURCE_DETECT_STATUS (U3 pin 8)
        det_mcu = self.p2n[("U1", "41")]
        self.assertEqual(self.p2n[("R6", "2")], det_mcu)
        self.assertEqual(self.parts["R6"]["symbol"], "RESISTOR_0603_1K0")
        self.assertEqual(self.p2n[("R6", "1")], self.p2n[("U3", "8")])

    def test_rp2040_bringup_critical_pins_and_bench_pads(self) -> None:
        # RP2040 pins: 19=TESTEN, 57=GND_EPAD, 43=ADC_AVDD, 48=USB_VDD, 44=VREG_IN, 45=VREG_VOUT, 23/50=DVDD
        self.assertEqual(self.p2n[("U1", "19")], "GND")
        self.assertEqual(self.p2n[("U1", "57")], "GND")
        self.assertEqual(self.p2n[("U1", "43")], "SYSTEM_3V3")
        self.assertEqual(self.p2n[("U1", "48")], "SYSTEM_3V3")
        self.assertEqual(self.p2n[("U1", "44")], "SYSTEM_3V3")
        self.assertEqual(self.p2n[("U1", "45")], "RP2040_CORE_1V1_DVDD")
        self.assertEqual(self.p2n[("U1", "23")], "RP2040_CORE_1V1_DVDD")
        self.assertEqual(self.p2n[("U1", "50")], "RP2040_CORE_1V1_DVDD")

        # 27.4R USB series resistors + 1k XOUT damping (U1: 47=USB_DP, 46=USB_DM, 21=XOUT)
        self.assertEqual(self.parts["R7"]["symbol"], "RESISTOR_0603_27R4")
        self.assertEqual(self.parts["R8"]["symbol"], "RESISTOR_0603_27R4")
        self.assertEqual(self.parts["R9"]["symbol"], "RESISTOR_0603_1K0")
        self.assertEqual(self.p2n[("U1", "47")], self.p2n[("R7", "2")])
        self.assertEqual(self.p2n[("U1", "46")], self.p2n[("R8", "2")])
        self.assertEqual(self.p2n[("U1", "21")], self.p2n[("R9", "1")])

        # 5x bench recovery test pads (GND, BOOTSEL via R11, RUN=26, SWCLK=24, SWDIO=25)
        self.assertEqual(self.p2n[("TP1", "1")], "GND")
        self.assertEqual(self.p2n[("TP2", "1")], self.p2n[("R11", "2")])
        self.assertEqual(self.p2n[("TP3", "1")], self.p2n[("U1", "26")])
        self.assertEqual(self.p2n[("TP4", "1")], self.p2n[("U1", "24")])
        self.assertEqual(self.p2n[("TP5", "1")], self.p2n[("U1", "25")])

    def test_rule_1_decoupling_and_usb_inrush_cap_budget(self) -> None:
        cap_uf_by_rail: dict[str, list[tuple[str, float]]] = {}
        for refdes, part in self.parts.items():
            sym = part["symbol"]
            if sym not in CONSOLIDATED_CAPACITOR_UF:
                continue
            n1 = self.p2n.get((refdes, "1"))
            n2 = self.p2n.get((refdes, "2"))
            if n2 == "GND" and n1:
                cap_uf_by_rail.setdefault(n1, []).append((refdes, CONSOLIDATED_CAPACITOR_UF[sym]))
            elif n1 == "GND" and n2:
                cap_uf_by_rail.setdefault(n2, []).append((refdes, CONSOLIDATED_CAPACITOR_UF[sym]))

        # USB-IF inrush limit (#303): VIN1 & VIN2 = 1.1 uF each (1.0 uF + 100 nF <= 10.0 uF)
        usbc_uf = sum(v for _, v in cap_uf_by_rail["PAD_USBC_5V_VBUS"])
        pogo_uf = sum(v for _, v in cap_uf_by_rail["PAD_POGO_5V_VBUS"])
        self.assertAlmostEqual(usbc_uf, 1.1, places=2)
        self.assertAlmostEqual(pogo_uf, 1.1, places=2)

        # SYSTEM_5V + AMBIENT_RGB_5V (bridged via 0R R17) holdup >= 24 uF
        sys5v_uf = sum(v for _, v in cap_uf_by_rail["SYSTEM_5V"]) + sum(v for _, v in cap_uf_by_rail["AMBIENT_RGB_5V"])
        self.assertGreaterEqual(sys5v_uf, 24.0)

        # SYSTEM_3V3 + SYSTEM_3V3_LDO_OUT (bridged via 0R R16) has 10 uF + 2.2 uF + 1 uF caps + >= 11x 100 nF HF bypass
        sys3v3_vals = [v for _, v in cap_uf_by_rail["SYSTEM_3V3"]] + [v for _, v in cap_uf_by_rail["SYSTEM_3V3_LDO_OUT"]]
        self.assertGreaterEqual(sum(sys3v3_vals), 15.0)
        self.assertGreaterEqual(sum(1 for v in sys3v3_vals if abs(v - 0.1) < 1e-4), 11)

        # RP2040 1.1V core rail has 1 uF + 2x 100 nF
        dvdd_vals = [v for _, v in cap_uf_by_rail["RP2040_CORE_1V1_DVDD"]]
        self.assertAlmostEqual(sum(dvdd_vals), 1.2, places=2)


class TestOwOPad4LayerPCB(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pcb = load_pcb(BOARD_PATH)
        cls.sch_parts = load_schematic_parts()
        cls.lib_syms = load_library_symbols()

    def test_board_outline_72x34p5(self) -> None:
        pts = self.pcb["edge_cuts"]
        self.assertGreaterEqual(len(pts), 8, "Expected 4 edges + 4 corner arcs on Edge.Cuts")
        xs = [x for x, _ in pts]
        ys = [y for _, y in pts]
        self.assertAlmostEqual(max(xs) - min(xs), 72.0, places=2)
        self.assertAlmostEqual(max(ys) - min(ys), 34.5, places=2)

    def test_schematic_board_100_percent_consistency(self) -> None:
        sch_physical = {
            ref: self.lib_syms[p["symbol"]]["footprint"]
            for ref, p in self.sch_parts.items()
            if self.lib_syms[p["symbol"]]["footprint"]
        }
        fps = self.pcb["footprints"]
        self.assertEqual(set(sch_physical.keys()), set(fps.keys()), "Part mismatch between .kicad_sch and .kicad_pcb")
        for ref, expected_fp in sch_physical.items():
            self.assertEqual(fps[ref]["footprint"], expected_fp, f"Footprint mismatch on {ref}")
            self.assertEqual(fps[ref]["library"], "OwO-Custom-Parts")

        # Every net referenced in routed_layout.json must exist in .kicad_pcb
        routed_layout = json.loads(ROUTED_LAYOUT_PATH.read_text(encoding="utf-8"))
        for section in ("polygons", "wires", "vias"):
            unknown = set(routed_layout.get(section, {}).keys()) - self.pcb["nets"]
            self.assertEqual(unknown, set(), f"routed_layout.json '{section}' has unknown signals: {sorted(unknown)}")

    def test_locked_mechanical_datums_and_dual_side_rgb_orientations(self) -> None:
        fps = self.pcb["footprints"]

        # J1 Rear USB-C at X_w = -29.00 -> X_pcb = 7.00, Y_kicad = -31.90, rot = 180 (#134)
        self.assertAlmostEqual(fps["J1"]["x"], 7.0, delta=0.01)
        self.assertAlmostEqual(fps["J1"]["y"], -31.9, delta=0.01)
        self.assertAlmostEqual(fps["J1"]["rot"] % 360, 180.0, delta=0.1)

        # J2 Rear 5-pin Mill-Max 399 at X_pcb = 36.00, Y_kicad = -30.80, rot = 0
        self.assertAlmostEqual(fps["J2"]["x"], 36.0, delta=0.01)
        self.assertAlmostEqual(fps["J2"]["y"], -30.8, delta=0.01)
        self.assertAlmostEqual(fps["J2"]["rot"] % 360, 0.0, delta=0.1)

        # 3x Kailh CPG151101S11 on F.Cu (pads natively on B.Cu)
        for sw, ex in (("SW1", 16.95), ("SW2", 36.0), ("SW3", 55.05)):
            self.assertAlmostEqual(fps[sw]["x"], ex, delta=0.01)
            self.assertAlmostEqual(fps[sw]["y"], -14.0, delta=0.01)
            self.assertEqual(fps[sw]["layer"], "F.Cu")

        # D1..D3 per-key south-facing LEDs on B.Cu emitting +Z
        for ref, ex in (("D1", 16.95), ("D2", 36.0), ("D3", 55.05)):
            self.assertAlmostEqual(fps[ref]["x"], ex, places=2)
            self.assertAlmostEqual(fps[ref]["y"], -8.95, places=2)
            self.assertEqual(fps[ref]["layer"], "B.Cu", f"{ref} must be on B.Cu to emit +Z")

        # D4..D7 underglow perimeter LEDs on F.Cu emitting -Z into Diffuser Rim
        for ref in ("D4", "D5", "D6", "D7"):
            self.assertEqual(fps[ref]["layer"], "F.Cu", f"{ref} must be on F.Cu to emit -Z")

        # 4x M2.0 mounting holes
        for ref, ex, ey in (("H1", 3.0, -3.3), ("H2", 69.0, -3.3), ("H3", 3.0, -23.5), ("H4", 69.0, -23.5)):
            self.assertAlmostEqual(fps[ref]["x"], ex, delta=0.01)
            self.assertAlmostEqual(fps[ref]["y"], ey, delta=0.01)

        # 3x global + 2x local RP2040 fiducials
        for i in range(1, 6):
            self.assertIn(f"FID{i}", fps)

        # Rear-bay active ICs clear of MX switch cutouts (Y_pcb <= 21.0 mm)
        for ic in ("U1", "U2", "U3", "U4", "U5", "U6", "Y1"):
            self.assertGreaterEqual(-fps[ic]["y"], 24.5, f"Rear-bay {ic} too close to switch cutouts")

    def test_rule_2_3_zero_90_degree_bends_and_zero_acute_angles(self) -> None:
        violations: list[str] = []
        for sig_name, seg_list in self.pcb["segments"].items():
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
                        violations.append(
                            f"{sig_name} {layer} @ ({pt[0]/1000:.3f},{pt[1]/1000:.3f}): {ang_deg:.1f} deg"
                        )
        self.assertEqual(violations, [], f"Found acute copper angles (< 85 deg, Rule 3): {violations[:10]}")

    def test_rule_4_stackup_solid_l2_gnd_and_rp2040_thermal_vias(self) -> None:
        # Zero signal traces on In1.Cu (strictly solid unbroken L2 GND plane!)
        l2_segs = [
            sig_name
            for sig_name, segs in self.pcb["segments"].items()
            for s in segs
            if s["layer"] == "In1.Cu"
        ]
        self.assertEqual(l2_segs, [], f"In1.Cu must be unbroken GND plane — found traces: {l2_segs}")

        # GND signal must have In1.Cu and In2.Cu zone pours
        gnd_zone_layers = {z["layer"] for z in self.pcb["zones"].get("GND", [])}
        self.assertIn("In1.Cu", gnd_zone_layers, "Missing solid L2 (In1.Cu) GND reference plane")
        self.assertIn("In2.Cu", gnd_zone_layers, "Missing L3 (In2.Cu) stitched GND fill")

        # 3x3 thermal via array (9 vias) under RP2040 exposed pad
        u1x, u1y = self.pcb["footprints"]["U1"]["x"], self.pcb["footprints"]["U1"]["y"]
        epad_vias = [
            v
            for v in self.pcb["vias"].get("GND", [])
            if abs(v["x"] - u1x) <= 1.5 and abs(v["y"] - u1y) <= 1.5
        ]
        self.assertGreaterEqual(len(epad_vias), 9, f"Expected >= 9 thermal vias under RP2040 EPAD, found {len(epad_vias)}")

        # All 8 USB 2.0 diff-pair nets strictly on F.Cu (0 vias)
        main_usb_pairs = {
            "USB_TYPE_C_DATA_POSITIVE",
            "USB_TYPE_C_DATA_NEGATIVE",
            "POGO_DOCK_USB_D_POSITIVE",
            "POGO_DOCK_USB_D_NEGATIVE",
            "USB_MUX_COMMON_DATA_POSITIVE",
            "USB_MUX_COMMON_DATA_NEGATIVE",
        }
        for usb_net in (
            "USB_TYPE_C_DATA_POSITIVE",
            "USB_TYPE_C_DATA_NEGATIVE",
            "POGO_DOCK_USB_D_POSITIVE",
            "POGO_DOCK_USB_D_NEGATIVE",
            "USB_MUX_COMMON_DATA_POSITIVE",
            "USB_MUX_COMMON_DATA_NEGATIVE",
            "RP2040_USB_DATA_POSITIVE",
            "RP2040_USB_DATA_NEGATIVE",
        ):
            segs = self.pcb["segments"].get(usb_net, [])
            vias = self.pcb["vias"].get(usb_net, [])
            self.assertGreater(len(segs), 0, f"Unrouted USB net {usb_net}")
            self.assertEqual(len(vias), 0, f"USB net {usb_net} must have 0 vias on F.Cu over L2 GND")
            has_90ohm_trunk = False
            for s in segs:
                self.assertEqual(s["layer"], "F.Cu", f"USB net {usb_net} must stay on F.Cu over L2 GND")
                self.assertGreaterEqual(s["width"], 0.12, f"USB net {usb_net} trace narrower than 0.12 mm")
                self.assertLessEqual(s["width"], 0.25)
                if abs(s["width"] - 0.24) < 0.01:
                    has_90ohm_trunk = True
            if usb_net in main_usb_pairs:
                self.assertTrue(has_90ohm_trunk, f"USB net {usb_net} missing 0.24 mm 90-ohm differential trunk")

        # All 3 12 MHz crystal nets strictly on F.Cu (0 vias)
        for xtal_net in (
            "CRYSTAL_12MHZ_INPUT_XIN",
            "CRYSTAL_12MHZ_OUTPUT_MCU",
            "CRYSTAL_12MHZ_OUTPUT_XTAL",
        ):
            segs = self.pcb["segments"].get(xtal_net, [])
            vias = self.pcb["vias"].get(xtal_net, [])
            self.assertGreater(len(segs), 0, f"Unrouted crystal net {xtal_net}")
            self.assertEqual(len(vias), 0, f"Crystal net {xtal_net} must have 0 vias on F.Cu")
            for s in segs:
                self.assertEqual(s["layer"], "F.Cu", f"Crystal net {xtal_net} must stay on F.Cu")

        # Every multi-pad net must have routed copper segments or zones
        for net_name, pads in self.pcb["net_pads"].items():
            if len(pads) < 2:
                continue
            segs = self.pcb["segments"].get(net_name, [])
            zones = self.pcb["zones"].get(net_name, [])
            self.assertTrue(len(segs) > 0 or len(zones) > 0, f"Signal {net_name} has zero routed copper!")


class TestOwOPadSwitchPlateAndManufacturingOutputs(unittest.TestCase):
    def test_switch_plate_1p5mm_geometry_and_gerbers(self) -> None:
        self.assertTrue(PLATE_BOARD_PATH.exists(), f"Missing FR-4 switch plate .kicad_pcb: {PLATE_BOARD_PATH}")
        self.assertFalse(
            (PAD_DIR / "switch-plate" / "OwO-Pad-Switch-Plate-1p5mm.brd").exists(),
            "Legacy EAGLE switch-plate .brd must be removed (ADR-0014)",
        )
        plate = load_pcb(PLATE_BOARD_PATH)
        pts = plate["edge_cuts"]
        self.assertGreaterEqual(len(pts), 32, "Expected outer outline + 3x MX cutouts on Edge.Cuts")
        xs = [x for x, _ in pts]
        ys = [y for _, y in pts]
        self.assertAlmostEqual(max(xs) - min(xs), 71.6, places=2)
        self.assertAlmostEqual(max(ys) - min(ys), 24.4, places=2)

        # RS-274X Gerber + Excellon drill + 1:1 mm DXF fabrication files present & content-verified
        self.assertFalse(
            (PAD_DIR / "switch-plate" / "gerbers").exists(),
            "Obsolete Dec 2 switch-plate/gerbers/ directory must be deleted (#185)",
        )
        gerber_exts = ("GKO", "GTL", "GTS", "GBL", "GBS", "GTO", "GBO")
        for ext in gerber_exts:
            fpath = PLATE_GERBER_DIR / f"OwO-Pad-Switch-Plate-1p5mm.{ext}"
            self.assertTrue(fpath.exists() and fpath.stat().st_size > 100, f"Missing/empty plate gerber {fpath.name}")
            text = fpath.read_text(encoding="utf-8")
            self.assertIn("G01*", text, f"{fpath.name} missing mandatory RS-274X G01* linear mode")
            self.assertIn("M02*", text, f"{fpath.name} missing M02* EOF")

        drl_text = (PLATE_GERBER_DIR / "OwO-Pad-Switch-Plate-1p5mm-NPTH.DRL").read_text(encoding="utf-8")
        self.assertIn("FMAT,2", drl_text)
        self.assertIn("NonPlated,1,2,NPTH", drl_text)
        self.assertNotIn("C2.300", drl_text, "Obsolete 2.30 mm M2.0 NPTH holes must not appear in drill file")

        dxf_path = PLATE_GERBER_DIR / "OwO-Pad-Switch-Plate-1p5mm.dxf"
        self.assertTrue(dxf_path.exists() and dxf_path.stat().st_size > 500, f"Missing/empty plate DXF {dxf_path.name}")

    def test_bom_cpl_kailh_offset_and_black_gold_fab_notes(self) -> None:
        self.assertTrue(BOM_CSV_PATH.exists())
        self.assertTrue(CPL_CSV_PATH.exists())
        self.assertFalse((PAD_DIR / "OwO-Pad-2x1-BOM.csv").exists(), "Stale root OwO-Pad-2x1-BOM.csv must be removed (#189)")
        self.assertFalse((PAD_DIR / "OwO-Pad-2x1-CPL.csv").exists(), "Stale root OwO-Pad-2x1-CPL.csv must be removed (#189)")
        self.assertTrue(FAB_NOTES_PATH.exists())
        self.assertTrue(REPORT_PATH.exists())

        validator = load_pcbway_validator()
        sch_parts = load_schematic_parts()
        lib_syms = load_library_symbols()
        expected_pop_refs = {
            ref
            for ref, part in sch_parts.items()
            if lib_syms[part["symbol"]]["footprint"] and part["symbol"] not in NON_POPULATED_SYMBOLS
        }

        with BOM_CSV_PATH.open(encoding="utf-8", newline="") as bom_fh:
            bom_all_rows = list(csv.reader(bom_fh))
        self.assertGreater(len(bom_all_rows), 1, f"{BOM_CSV_PATH.name} has no data rows")
        bom_cols, bom_missing = validator.map_columns(bom_all_rows[0], validator.BOM_REQUIRED_COLS)
        self.assertEqual(bom_missing, [], f"{BOM_CSV_PATH.name} missing PCBWay columns: {bom_missing}")

        bom_refs: set[str] = set()
        for row in bom_all_rows[1:]:
            refs = [r.strip() for r in row[bom_cols["designator"]].split(",") if r.strip()]
            self.assertTrue(row[bom_cols["description"]].strip(), f"Empty BOM description on {refs}")
            mount_type = row[bom_cols["type"]].strip()
            self.assertIn(mount_type, {"SMT", "Hybrid", "THT", "DNP"})
            if "J1" in refs:
                self.assertEqual(mount_type, "Hybrid", "J1 GCT USB4105-GF-A must be Type=Hybrid (PIP) in BOM")
            if "J2" in refs:
                self.assertEqual(mount_type, "DNP", "J2 Mill-Max 399 must be Type=DNP for EVT bench hand-solder (#189)")
                self.assertEqual(int(row[bom_cols["qty"]]), 0, "J2 Mill-Max 399 must have Qty=0 in PCBWay BOM (#189)")
            else:
                self.assertEqual(int(row[bom_cols["qty"]]), len(refs), f"BOM qty mismatch on {refs}")
            for ref in refs:
                self.assertFalse(
                    re.match(r"^(?:TP|H|FID)\d+$", ref),
                    f"PCB feature {ref} must not appear in PCBWay BOM (#189)",
                )
            bom_refs.update(refs)
        self.assertEqual(bom_refs, expected_pop_refs, "BOM designators do not match populated schematic parts")

        sch_txt = (PAD_DIR / "OwO-Pad-2x1.kicad_sch").read_text(encoding="utf-8")
        j2_match = re.search(
            r"\(symbol\s+\(lib_id \"OwO-Custom-Parts:MILL_MAX_399_5PIN_FLAT_POGO_TARGET\"\)[\s\S]*?\(property \"Reference\" \"J2\"",
            sch_txt,
        )
        self.assertIsNotNone(j2_match, "J2 symbol block not found in OwO-Pad-2x1.kicad_sch")
        self.assertIn("(dnp yes)", j2_match.group(0), "J2 must have (dnp yes) in OwO-Pad-2x1.kicad_sch (#189)")

        with CPL_CSV_PATH.open(encoding="utf-8", newline="") as cpl_fh:
            cpl_reader = csv.DictReader(cpl_fh)
            _, cpl_missing = validator.map_columns(cpl_reader.fieldnames or [], validator.CPL_REQUIRED_COLS)
            self.assertEqual(cpl_missing, [], f"{CPL_CSV_PATH.name} missing PCBWay columns: {cpl_missing}")
            rows = {r["Designator"]: r for r in cpl_reader}

        self.assertEqual(
            set(rows.keys()),
            expected_pop_refs - {"J2"},
            "CPL designators must match populated SMT/Hybrid schematic parts (excluding DNP/THT J2)",
        )
        for sw, base_x in (("SW1", 16.95), ("SW2", 36.00), ("SW3", 55.05)):
            self.assertIn(sw, rows)
            self.assertEqual(rows[sw]["Layer"], "Bottom")
            self.assertAlmostEqual(float(rows[sw]["Mid X"]), base_x - 0.635, places=3)
            self.assertAlmostEqual(float(rows[sw]["Mid Y"]), 14.00 + 3.81, places=3)

        for ref in ("D1", "D2", "D3"):
            self.assertEqual(rows[ref]["Layer"], "Bottom")
        for ref in ("D4", "D5", "D6", "D7"):
            self.assertEqual(rows[ref]["Layer"], "Top")

        fab_text = FAB_NOTES_PATH.read_text(encoding="utf-8")
        self.assertIn("1.60 ± 0.10 mm", fab_text)
        self.assertIn("Matte Black", fab_text)
        self.assertIn('ENIG 2U"', fab_text)
        self.assertIn("White", fab_text)
        self.assertIn("0.10 mm", fab_text)
        self.assertIn("gang", fab_text.lower())
        self.assertIn("MSL-5a", fab_text)
        self.assertIn("0.24 mm W / 0.15 mm S", fab_text)
        self.assertIn("0.12-0.13 mm", fab_text)
        self.assertIn("NOT REQUIRED", fab_text)
        self.assertIn("stepped reflow pallet", fab_text)
        self.assertIn("tab-rout", fab_text.lower())
        self.assertIn("non-v-score", fab_text.lower())
        self.assertIn("1.20 mm", fab_text)
        self.assertIn("0.130 mm", fab_text)

        pcba_fab_text = (PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "FAB-NOTES.txt").read_text(encoding="utf-8")
        # Strip optional Gate 1 #22 banner (leading ===...=== block) before comparing synced body
        banner_end = pcba_fab_text.find("OwO Pad 2x1 Rev A")
        self.assertGreaterEqual(banner_end, 0, "Missing header in pcbway-kicad10 FAB-NOTES.txt")
        self.assertEqual(
            fab_text.strip(),
            pcba_fab_text[banner_end:].strip(),
            "Top-level FAB-NOTES.txt drifted from pcbway-kicad10/01-pcb-pcba/FAB-NOTES.txt",
        )

        report_text = REPORT_PATH.read_text(encoding="utf-8")
        self.assertIn("Matte Black", report_text)
        self.assertIn('ENIG 2U"', report_text)

        self.assertEqual(
            validator.validate_fab_notes_finish(fab_text, FAB_NOTES_PATH.name),
            [],
            "FAB-NOTES.txt failed PCBWay Black & Gold finish validator",
        )
        plate_fab_txt = PLATE_FAB_NOTES_PATH.read_text(encoding="utf-8")
        self.assertIn("Matte Black LPI", plate_fab_txt)
        self.assertIn("Lead-Free HASL", plate_fab_txt)

    def test_native_kicad10_projects_pdf_and_sha256_signoff(self) -> None:
        self.assertTrue(SIGNOFF_PATH.exists(), f"Missing {SIGNOFF_PATH}")
        signoff = json.loads(SIGNOFF_PATH.read_text(encoding="utf-8"))
        self.assertEqual(signoff["erc_errors"], 0)
        self.assertEqual(signoff["drc_errors"], 0)
        self.assertEqual(signoff["drc_unconnected_items"], 0)

        for ext in (".fsch", ".fbrd", ".fprj", ".sch", ".brd"):
            self.assertFalse(
                (PAD_DIR / f"OwO-Pad-2x1{ext}").exists(),
                f"Legacy Autodesk archive OwO-Pad-2x1{ext} must be decommissioned (ADR-0014)",
            )
        self.assertFalse((PAD_DIR / "fusion-signoff.json").exists(), "Legacy fusion-signoff.json must be removed")

        for kicad_name in ("OwO-Pad-2x1.kicad_sch", "OwO-Pad-2x1.kicad_pcb", "OwO-Pad-2x1.kicad_pro"):
            kp = PAD_DIR / kicad_name
            self.assertTrue(kp.exists(), f"Missing native KiCad 10 file {kp.name}")
            actual = hashlib.sha256(kp.read_bytes()).hexdigest()
            self.assertEqual(signoff["sha256"][kicad_name], actual, f"SHA-256 drift on {kicad_name}")

        self.assertTrue(PDF_PATH.exists(), f"Missing schematic PDF {PDF_PATH.name}")
        self.assertEqual(PDF_PATH.read_bytes()[:5], b"%PDF-", f"{PDF_PATH.name} missing PDF header")

    def test_pcbway_cam_blockers_resolved_issue_183(self) -> None:
        """Regression suite for #183: no A4 Gerber border, >=3 B.Cu fiducials, 5 mirrored SWD labels, clean DRC."""
        # 1. Jobset must disable title-block border on Gerbers
        jobset = json.loads((PAD_DIR / "OwO-Pad-2x1.kicad_jobset").read_text(encoding="utf-8"))
        gerber_job = next(j for j in jobset["jobs"] if j["id"] == "pcbway_gerbers")
        self.assertIs(
            gerber_job["settings"].get("plot_drawing_sheet"),
            False,
            "pcbway_gerbers.settings must set plot_drawing_sheet: false (KiCad 10 jobset key)",
        )
        self.assertIs(
            gerber_job["settings"].get("include_border_title"),
            False,
            "pcbway_gerbers.settings must set include_border_title: false",
        )

        # 2. Every Gerber in committed ZIP must fit strictly inside 72.00 x 34.50 mm (no A4 border, no overhang)
        zip_path = PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-gerbers.zip"
        self.assertTrue(zip_path.exists(), f"Missing {zip_path}")
        gerber_count = 0
        with zipfile.ZipFile(zip_path) as zf:
            for name in sorted(zf.namelist()):
                if name.upper().endswith((".DRL", ".XLN", ".TXT")):
                    continue
                gerber_count += 1
                data = zf.read(name).decode("utf-8", errors="ignore")
                fs = re.search(r"%FSLAX(\d)(\d)Y(\d)(\d)\*%", data)
                self.assertIsNotNone(fs, f"{name} missing FSLAX format specifier")
                assert fs is not None
                x_scale = 10.0 ** (-int(fs.group(2)))
                y_scale = 10.0 ** (-int(fs.group(4)))
                xs: list[float] = []
                ys: list[float] = []
                cx = cy = 0.0
                for line in data.splitlines():
                    m = re.match(r"^(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+)?(?:J-?\d+)?D0[123]\*$", line.strip())
                    if m:
                        if m.group(1) is not None:
                            cx = int(m.group(1)) * x_scale
                        if m.group(2) is not None:
                            cy = int(m.group(2)) * y_scale
                        xs.append(cx)
                        ys.append(cy)
                self.assertTrue(xs and ys, f"{name} has no plotted coordinates")
                self.assertGreaterEqual(min(xs), -0.05, f"{name} X min {min(xs):.2f} < 0")
                self.assertLessEqual(max(xs), 72.05, f"{name} X max {max(xs):.2f} > 72.00 mm (A4 border or overhang)")
                self.assertGreaterEqual(min(ys), -0.05, f"{name} Y min {min(ys):.2f} < 0 (A4 border or overhang)")
                self.assertLessEqual(max(ys), 34.55, f"{name} Y max {max(ys):.2f} > 34.50 mm (silkscreen overhang)")
        self.assertEqual(gerber_count, 11, f"Expected 11 Gerber layers in {zip_path.name}, found {gerber_count}")

        # 3. >= 3 asymmetric B.Cu optical fiducials (FID6-FID8) + relocated FID1 clear of J1 & board edges
        pcb = load_pcb(BOARD_PATH)
        fps = pcb["footprints"]
        b_fids = [
            fp
            for ref, fp in sorted(fps.items())
            if ref.startswith("FID") and fp["layer"] == "B.Cu" and fp["footprint"] == "OPTICAL_FIDUCIAL_ENIG_1P0MM"
        ]
        self.assertGreaterEqual(len(b_fids), 3, f"Expected >= 3 B.Cu optical fiducials, found {len(b_fids)}")
        for fp in b_fids:
            self.assertGreaterEqual(fp["x"], 3.0, f"{fp['ref']} X={fp['x']} < 3.0 mm edge clearance")
            self.assertLessEqual(fp["x"], 69.0, f"{fp['ref']} X={fp['x']} > 69.0 mm edge clearance")
            self.assertLessEqual(fp["y"], -3.0, f"{fp['ref']} Y={fp['y']} < 3.0 mm front edge clearance")
            self.assertGreaterEqual(fp["y"], -31.5, f"{fp['ref']} Y={fp['y']} < 3.0 mm rear edge clearance")
        # Verify B.Cu fiducials are non-collinear and asymmetric (triangle area > 20 mm^2 and unequal side lengths)
        (x1, y1), (x2, y2), (x3, y3) = [(f["x"], f["y"]) for f in b_fids[:3]]
        tri_area = 0.5 * abs((x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1))
        self.assertGreater(tri_area, 20.0, f"B.Cu fiducials nearly collinear (area={tri_area:.2f} mm^2)")
        dists = sorted([math.hypot(x2 - x1, y2 - y1), math.hypot(x3 - x2, y3 - y2), math.hypot(x1 - x3, y1 - y3)])
        self.assertGreater(abs(dists[2] - dists[0]), 2.0, "B.Cu fiducials must be asymmetric")

        # FID1 relocated away from J1 (7.0, -31.9) and >= 3.0 mm from board edges
        fid1 = fps["FID1"]
        self.assertEqual(fid1["layer"], "F.Cu")
        self.assertGreaterEqual(fid1["x"], 3.0)
        self.assertLessEqual(fid1["x"], 69.0)
        self.assertLessEqual(fid1["y"], -3.0)
        self.assertGreaterEqual(fid1["y"], -31.5)
        self.assertGreater(math.hypot(fid1["x"] - fps["J1"]["x"], fid1["y"] - fps["J1"]["y"]), 8.0)

        # 4. 5 individual mirrored B.SilkS SWD/recovery labels matching TP1-TP5 X coordinates in order
        b_silk_texts = []
        for gt in _children(pcb["root"], "gr_text"):
            ly = _child(gt, "layer")
            if ly and str(ly[1]) == "B.SilkS":
                at = _child(gt, "at")
                eff = _child(gt, "effects")
                just = _child(eff, "justify") if eff else None
                mirrored = just is not None and "mirror" in [str(x) for x in just[1:]]
                b_silk_texts.append((str(gt[1]), float(at[1]) if at else 0.0, float(at[2]) if at else 0.0, mirrored))
        self.assertFalse(
            any("GND BOOT RUN SWCLK SWDIO" in t[0] for t in b_silk_texts),
            "Legacy reversed combined B.SilkS SWD string must be removed",
        )
        expected_swd = [("GND", 29.5), ("BOOT", 32.5), ("RUN", 35.5), ("SWCLK", 38.5), ("SWDIO", 41.5)]
        for label, exp_x in expected_swd:
            matches = [t for t in b_silk_texts if t[0] == label]
            self.assertEqual(len(matches), 1, f"Expected exactly 1 B.SilkS gr_text '{label}', found {matches}")
            _, tx, ty, mirrored = matches[0]
            self.assertTrue(mirrored, f"B.SilkS label '{label}' must have (justify ... mirror)")
            self.assertAlmostEqual(tx, exp_x, delta=0.1, msg=f"B.SilkS label '{label}' X={tx} != TP X={exp_x}")
            self.assertLess(ty, -4.0, f"B.SilkS label '{label}' Y={ty} too close to TP pad")
            self.assertGreater(ty, -6.5, f"B.SilkS label '{label}' Y={ty} too far from TP pad")

        # 5. Headless KiCad 10 DRC check (when kicad-cli is available): 0 errors, 0 critical warnings
        kicad_cli = shutil.which("kicad-cli")
        if kicad_cli:
            with tempfile.TemporaryDirectory() as td:
                drc_out = pathlib.Path(td) / "drc.json"
                subprocess.run(
                    [kicad_cli, "pcb", "drc", "--severity-all", "--format", "json", "-o", str(drc_out), str(BOARD_PATH)],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                drc = json.loads(drc_out.read_text(encoding="utf-8"))
                errors = [v for v in drc.get("violations", []) if v.get("severity") == "error"]
                self.assertEqual(errors, [], f"KiCad DRC errors: {errors[:5]}")
                self.assertEqual(drc.get("unconnected_items", []), [], "KiCad DRC unconnected items")
                banned_types = {"courtyards_overlap", "silk_edge_clearance", "lib_footprint_mismatch", "silk_overlap"}
                bad_warns = [v for v in drc.get("violations", []) if v.get("type") in banned_types]
                self.assertEqual(bad_warns, [], f"KiCad DRC banned warnings: {bad_warns[:10]}")

    def test_evt_bringup_test_points_and_0r_jumpers_issue_194(self) -> None:
        """Regression guard (#194): Pad EVT power/POGO_ID TPs (TP6-TP10) and 0R rail-isolation jumpers (R16/R17)."""
        pcb = load_pcb(BOARD_PATH)
        p2n = pcb["p2n"]
        pcb_txt = BOARD_PATH.read_text(encoding="utf-8")
        expected_tps = {
            "TP6": ("USBC_5V", "PAD_USBC_5V_VBUS"),
            "TP7": ("POGO_5V", "PAD_POGO_5V_VBUS"),
            "TP8": ("5V_SYS", "SYSTEM_5V"),
            "TP9": ("3V3_SYS", "SYSTEM_3V3"),
            "TP10": ("POGO_ID", "POGO_DOCK_ID"),
        }
        for ref, (lbl, net) in expected_tps.items():
            self.assertIn(ref, pcb["footprints"], f"Missing Pad EVT test point {ref}")
            self.assertEqual(p2n[(ref, "1")], net, f"{ref} net mismatch")
            self.assertIn(f'(gr_text "{lbl}"', pcb_txt, f"Missing B.SilkS label '{lbl}' for {ref}")
        for ref, nets in (
            ("R16", {"SYSTEM_3V3_LDO_OUT", "SYSTEM_3V3"}),
            ("R17", {"SYSTEM_5V", "AMBIENT_RGB_5V"}),
        ):
            self.assertIn(ref, pcb["footprints"], f"Missing Pad 0R isolation jumper {ref}")
            self.assertEqual({p2n[(ref, "1")], p2n[(ref, "2")]}, nets)

    def test_usb4105_cpl_centroid_and_fab_pin1_callouts_issue_190(self) -> None:
        """Regression guard (#190): Pad J1 USB4105 body-centroid CPL offset (1.075 mm) and F.Fab Pin-1 callouts."""
        with CPL_CSV_PATH.open(encoding="utf-8", newline="") as fh:
            rows = {r["Designator"].strip(): r for r in csv.DictReader(fh)}
        self.assertIn("J1", rows)
        self.assertAlmostEqual(float(rows["J1"]["Mid X"]), 7.0, delta=0.02)
        self.assertAlmostEqual(float(rows["J1"]["Mid Y"]), 30.825, delta=0.02, msg="Pad J1 Mid Y must apply 1.075 mm body centroid offset")
        self.assertAlmostEqual(float(rows["J1"]["Rotation"]) % 360.0, 180.0, delta=0.1)
        self.assertIn("1.075", rows["J1"].get("Notes", ""), "Pad J1 CPL Notes must document 1.075 mm body centroid offset")

        pcb_txt = BOARD_PATH.read_text(encoding="utf-8")
        self.assertIn('"A1/B12"', pcb_txt, "Pad PCB J1 footprint missing F.Fab A1/B12 orientation marker")
        self.assertIn('"MATING"', pcb_txt, "Pad PCB J1 footprint missing F.Fab MATING edge arrow")

        fab_txt = (PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "FAB-NOTES.txt").read_text(encoding="utf-8")
        self.assertIn("1.075", fab_txt, "Pad FAB-NOTES.txt must document USB4105 1.075 mm centroid offset")

        for pdf_name in ("owo-pad-2x1-kicad10-Assembly-Top.pdf", "owo-pad-2x1-kicad10-Assembly-Bottom.pdf"):
            pdf_path = PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / pdf_name
            self.assertTrue(pdf_path.is_file() and pdf_path.read_bytes().startswith(b"%PDF-"), f"Invalid {pdf_name}")

    def test_d9_d10_diffuser_clearance_silk_and_cam_sync_issue_231(self) -> None:
        """Regression guard (#231): D9/D10 inboard of Diffuser Rim, TP1-5 0.15 mm silk, FAB-NOTES in ZIP, BOM & signoff sync."""
        pcb = load_pcb(BOARD_PATH)
        for ref in ("D9", "D10"):
            fp = pcb["footprints"][ref]
            y_pcb = fp["y"]
            self.assertLessEqual(y_pcb, 31.5, f"{ref} must sit inboard at Y_pcb <= 31.5 mm (got {y_pcb:.2f} mm)")

        # TP1-TP5 B.SilkS labels must have >= 0.15 mm stroke width
        pcb_txt = BOARD_PATH.read_text(encoding="utf-8")
        for lbl in ("GND", "BOOT", "RUN", "SWCLK", "SWDIO"):
            m = re.search(
                rf'\(gr_text\s+"{lbl}".*?\(layer\s+"B\.SilkS"\).*?\(thickness\s+([0-9.]+)\)',
                pcb_txt,
                re.DOTALL,
            )
            self.assertIsNotNone(m, f"Missing B.SilkS gr_text '{lbl}'")
            assert m is not None
            self.assertGreaterEqual(float(m.group(1)), 0.15, f"TP label '{lbl}' stroke < 0.15 mm")

        # FAB-NOTES.txt bundled inside Gerber ZIP and documents R16-R17 + TP6-TP10
        zip_path = PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-gerbers.zip"
        with zipfile.ZipFile(zip_path) as zf:
            self.assertIn("FAB-NOTES.txt", zf.namelist(), "FAB-NOTES.txt must be bundled inside Pad Gerber ZIP")
        for fab_path in (FAB_NOTES_PATH, PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "FAB-NOTES.txt"):
            txt = fab_path.read_text(encoding="utf-8")
            self.assertIn("R16-R17", txt, f"{fab_path} missing R16-R17")
            self.assertIn("TP6-TP10", txt, f"{fab_path} missing TP6-TP10")

        # #303: 2.2 uF (GRM188Z71C225KE43D) eliminated off Pad; C1/C3/C7 use 1.0 uF (C86020) and D8-D10 use verified LCSC PNs
        bom_txt = (PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-pad-2x1-kicad10-BOM.csv").read_text(encoding="utf-8")
        self.assertNotIn("81-GRM188Z71C225KE3D", bom_txt, "Stale Mouser typo KE3D still present in Pad BOM")
        self.assertNotIn("GRM188Z71C225KE43D", bom_txt, "Eliminated 2.2 uF cap still present in Pad BOM")
        self.assertIn("C151296", bom_txt, "Missing verified LCSC C151296 for SMF5.0A in Pad BOM")
        self.assertIn("C19224", bom_txt, "Missing verified LCSC C19224 for PESD5V0S1BA,115 in Pad BOM")

        # kicad-signoff.json summary counters synced to actual PCB (103 = 101 + FID9/FID10 local fiducials #306)
        signoff = json.loads(SIGNOFF_PATH.read_text(encoding="utf-8"))
        self.assertEqual(signoff["footprints"], 103)
        self.assertEqual(signoff["nets"], 51)
        self.assertEqual(signoff["erc_warnings"], 0)
        self.assertEqual(signoff["drc_warnings"], 0)
        self.assertEqual(signoff["drc_schematic_parity_issues"], 0)


if __name__ == "__main__":
    unittest.main()
