"""Automated TDD verification suite for 2x1 OwO Pad Rev A ECAD (Schematic, 4-Layer PCB & 1.5 mm FR-4 Switch Plate).

Validates hardware/ecad/owo-pad/ deliverables against:
  - EAGLE 9.6.2 / Fusion Electronics XML structure (xmllint --noout)
  - AGENTS.md Mandatory ECAD Rules 1-7:
      Rule 1: Local 1-10 uF bulk + 100 nF HF decoupling at every IC power entry; USB-IF <= 10 uF VBUS
      Rule 2 & 3: Straight clean routing, ZERO 90-degree bends & ZERO acute (< 90 deg) acid traps on all copper
      Rule 4: Strict 3-stage 4-layer stackup (L2 unbroken solid GND, L3 power+GND w/ USB4105 slot pullback)
      Rule 5: Verbose plain-English net naming (RULE-029; zero banned cryptic tokens)
      Rule 6: 100% custom library purity (OwO-Custom-Parts.lbr only)
      Rule 7: Datasheet reference circuits + consolidated passive BOM SKUs (zero new reels)
  - ADR-0011, ADR-0012 (5-pin Mill-Max 399-10-105 + 10k POGO_DOCK_ID), PR #39 (ABM8-272-T3 + 15 pF C0G + Cherry MX2A-G1NA)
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
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET


REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
PAD_DIR = pathlib.Path(__file__).resolve().parent
if str(PAD_DIR) not in sys.path:
    sys.path.insert(0, str(PAD_DIR))

from generate_owo_pad_ecad import (  # noqa: E402
    KAILH_CPL_OFFSET_MM,
    NON_POPULATED_DEVICESETS,
    parse_eagle_rotation,
    transform_xy,
)
SCHEMATIC_PATH = PAD_DIR / "OwO-Pad-2x1.sch"
BOARD_PATH = PAD_DIR / "OwO-Pad-2x1.brd"
ROUTED_LAYOUT_PATH = PAD_DIR / "routed_layout.json"
SIGNOFF_PATH = PAD_DIR / "kicad-signoff.json"
PDF_PATH = PAD_DIR / "OwO-Pad-2x1.pdf"
PLATE_BOARD_PATH = PAD_DIR / "switch-plate" / "OwO-Pad-Switch-Plate-1p5mm.brd"
PLATE_GERBER_DIR = PAD_DIR / "switch-plate" / "gerbers"
PLATE_FAB_NOTES_PATH = PAD_DIR / "switch-plate" / "README-FAB-NOTES.txt"
BOM_CSV_PATH = PAD_DIR / "OwO-Pad-2x1-BOM.csv"
CPL_CSV_PATH = PAD_DIR / "OwO-Pad-2x1-CPL.csv"
FAB_NOTES_PATH = PAD_DIR / "FAB-NOTES.txt"
REPORT_PATH = PAD_DIR / "ecad-verification-report.md"
PCBWAY_VALIDATOR_PATH = REPO_ROOT / ".claude" / "skills" / "pcbway-package" / "scripts" / "validate_pcbway_package.py"

LIBRARY_PATH = REPO_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.lbr"
PINS_H_PATH = REPO_ROOT / "firmware" / "owo-pad" / "core" / "owo_pad_pins.h"
KEYBOARD_JSON_PATH = REPO_ROOT / "firmware" / "owo-pad" / "keyboards" / "owo_pad" / "keyboard.json"

CONSOLIDATED_RESISTOR_DEVICESETS = {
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

COPPER_LAYERS = {"1", "2", "15", "16"}


def parse_firmware_pins() -> dict[str, int]:
    text = PINS_H_PATH.read_text(encoding="utf-8")
    pattern = re.compile(r"^#define\s+(OWO_PAD_PIN_[A-Z0-9_]+)\s+(\d+)u?\b")
    out: dict[str, int] = {}
    for line in text.splitlines():
        m = pattern.match(line.strip())
        if m:
            out[m.group(1)] = int(m.group(2))
    return out


def load_schematic() -> tuple[ET.Element, dict[str, ET.Element], dict[str, list[tuple[str, str]]]]:
    tree = ET.parse(SCHEMATIC_PATH)
    root = tree.getroot()
    parts = {p.attrib["name"]: p for p in root.findall("./drawing/schematic/parts/part")}
    nets: dict[str, list[tuple[str, str]]] = {}
    for sheet in root.findall("./drawing/schematic/sheets/sheet"):
        for net in sheet.findall("./nets/net"):
            conns = nets.setdefault(net.attrib["name"], [])
            for seg in net.findall("./segment"):
                for pinref in seg.findall("./pinref"):
                    conns.append((pinref.attrib["part"], pinref.attrib["pin"]))
    return root, parts, nets


def pin_to_net(nets: dict[str, list[tuple[str, str]]]) -> dict[tuple[str, str], str]:
    mapping: dict[tuple[str, str], str] = {}
    for net_name, conns in nets.items():
        for part, pin in conns:
            key = (part, pin)
            if key in mapping and mapping[key] != net_name:
                raise AssertionError(
                    f"Pin {part}.{pin} is double-wired to conflicting nets: {mapping[key]} and {net_name}"
                )
            mapping[key] = net_name
    return mapping


def load_board(path: pathlib.Path) -> tuple[ET.Element, dict[str, ET.Element], dict[str, ET.Element]]:
    tree = ET.parse(path)
    root = tree.getroot()
    elements = {e.attrib["name"]: e for e in root.findall("./drawing/board/elements/element")}
    signals = {s.attrib["name"]: s for s in root.findall("./drawing/board/signals/signal")}
    return root, elements, signals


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
        if not SCHEMATIC_PATH.exists():
            raise FileNotFoundError(f"Missing schematic: {SCHEMATIC_PATH}")
        cls.root, cls.parts, cls.nets = load_schematic()
        cls.p2n = pin_to_net(cls.nets)
        cls.lib_root = ET.parse(LIBRARY_PATH).getroot()

    def test_xml_well_formed_and_two_sheets(self) -> None:
        res = subprocess.run(["xmllint", "--noout", str(SCHEMATIC_PATH)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"xmllint failed: {res.stderr}")
        sheets = self.root.findall("./drawing/schematic/sheets/sheet")
        self.assertEqual(len(sheets), 2, "OwO Pad schematic must have exactly 2 sheets")

    def test_rule_6_100_percent_custom_library_purity(self) -> None:
        libs = self.root.findall("./drawing/schematic/libraries/library")
        self.assertEqual(len(libs), 1)
        self.assertEqual(libs[0].attrib["name"], "OwO-Custom-Parts")

        valid_ds = {ds.attrib["name"] for ds in self.lib_root.findall("./drawing/library/devicesets/deviceset")}
        for refdes, part in self.parts.items():
            self.assertEqual(part.attrib["library"], "OwO-Custom-Parts", f"{refdes} uses foreign library")
            self.assertIn(part.attrib["deviceset"], valid_ds, f"{refdes} uses unknown deviceset")

    def test_rule_5_verbose_plain_english_net_names(self) -> None:
        for net_name in self.nets:
            self.assertNotIn(
                net_name,
                FORBIDDEN_CRYPTIC_NET_NAMES,
                f"Cryptic/banned net name violates AGENTS.md Rule 5: {net_name}",
            )
            if net_name != "GND":
                self.assertGreaterEqual(len(net_name), 8, f"Net name too terse for Rule 5: {net_name}")

    def test_rule_7_consolidated_passive_bom_skus(self) -> None:
        for refdes, part in self.parts.items():
            ds = part.attrib["deviceset"]
            if ds.startswith("RESISTOR_"):
                self.assertIn(ds, CONSOLIDATED_RESISTOR_DEVICESETS, f"{refdes} non-consolidated resistor {ds}")
            elif ds.startswith("CAPACITOR_"):
                self.assertIn(ds, CONSOLIDATED_CAPACITOR_UF, f"{refdes} non-consolidated cap {ds}")
        # Confirm 15 pF crystal caps (NOT 18 pF or 27 pF) per PR #39
        self.assertEqual(self.parts["C23"].attrib["deviceset"], "CAPACITOR_0603_15PF")
        self.assertEqual(self.parts["C24"].attrib["deviceset"], "CAPACITOR_0603_15PF")
        # Confirm Abracon ABM8-272-T3 12 MHz crystal
        self.assertEqual(self.parts["Y1"].attrib["deviceset"], "ABRACON_ABM8_12MHZ_CRYSTAL")
        # Confirm 208-mil GD25Q16ESIGR flash
        self.assertEqual(self.parts["U2"].attrib["deviceset"], "GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH")

    def test_adr0012_5pin_pogo_target_and_resistive_id(self) -> None:
        self.assertEqual(self.parts["J2"].attrib["deviceset"], "MILL_MAX_399_5PIN_FLAT_POGO_TARGET")
        # Exact 1:1 pinout matching Terminal Mill-Max 829-22-005
        self.assertEqual(self.p2n[("J2", "PIN1_POWER_5V_VBUS")], "PAD_POGO_5V_VBUS")
        self.assertEqual(self.p2n[("J2", "PIN2_USB_D_MINUS")], "POGO_DOCK_USB_D_NEGATIVE")
        self.assertEqual(self.p2n[("J2", "PIN3_USB_D_PLUS")], "POGO_DOCK_USB_D_POSITIVE")
        self.assertEqual(self.p2n[("J2", "PIN4_GROUND")], "GND")
        pogo_id_net = self.p2n[("J2", "PIN5_POGO_DOCK_ID")]
        self.assertEqual(pogo_id_net, "POGO_DOCK_ID")

        # Must be tied to GND strictly via a single shared 10.0 kOhm resistor
        id_parts = [(p, pin) for p, pin in self.nets[pogo_id_net] if p != "J2"]
        self.assertEqual(len(id_parts), 1, "POGO_DOCK_ID must connect only to 10k resistor")
        r_ref = id_parts[0][0]
        self.assertEqual(self.parts[r_ref].attrib["deviceset"], "RESISTOR_0603_10K")
        other_pin = "TERMINAL_2" if id_parts[0][1] == "TERMINAL_1" else "TERMINAL_1"
        self.assertEqual(self.p2n[(r_ref, other_pin)], "GND")

    def test_zero_backfeed_power_and_usb_mux_topology(self) -> None:
        # Independent 5.1k CC1/CC2 pulldowns on J1
        cc1_net = self.p2n[("J1", "CONFIG_CHANNEL_CC1_A5")]
        cc2_net = self.p2n[("J1", "CONFIG_CHANNEL_CC2_B5")]
        self.assertNotEqual(cc1_net, cc2_net, "CC1 and CC2 MUST NOT share one resistor")
        for cc_net in (cc1_net, cc2_net):
            res_refs = [p for p, _ in self.nets[cc_net] if p != "J1"]
            self.assertEqual(len(res_refs), 1)
            self.assertEqual(self.parts[res_refs[0]].attrib["deviceset"], "RESISTOR_0603_5K1")

        # Split USBLC6-2SC6 VBUS clamp rails (zero cross-feed across TPS2116!)
        self.assertEqual(self.p2n[("U5", "VBUS_CLAMP_RAIL")], "PAD_USBC_5V_VBUS")
        self.assertEqual(self.p2n[("U6", "VBUS_CLAMP_RAIL")], "PAD_POGO_5V_VBUS")

        # TPS2116DRLR MODE = VIN1, PR1 = 330k / 100k purely resistive (ZERO cap on PR1!)
        self.assertEqual(self.p2n[("U3", "PRIORITY_INPUT_USBC_VIN1")], "PAD_USBC_5V_VBUS")
        self.assertEqual(self.p2n[("U3", "MODE_SELECT_PRIORITY")], "PAD_USBC_5V_VBUS")
        self.assertEqual(self.p2n[("U3", "FALLBACK_INPUT_POGO_VIN2")], "PAD_POGO_5V_VBUS")
        self.assertEqual(self.p2n[("U3", "MUXED_POWER_OUTPUT_VOUT_P2")], "SYSTEM_5V")
        self.assertEqual(self.p2n[("U3", "MUXED_POWER_OUTPUT_VOUT_P7")], "SYSTEM_5V")

        pr1_net = self.p2n[("U3", "PRIORITY_THRESHOLD_PR1")]
        pr1_parts = [p for p, _ in self.nets[pr1_net] if p != "U3"]
        pr1_ds = sorted(self.parts[p].attrib["deviceset"] for p in pr1_parts)
        self.assertEqual(
            pr1_ds,
            ["RESISTOR_0603_100K", "RESISTOR_0603_330K"],
            "TPS2116 PR1 MUST be purely resistive 330k/100k with NO capacitor (passive-bom-consolidation.md guard)",
        )

        # TPS2116 ST pulled up strictly to SYSTEM_3V3 (never SYSTEM_5V — RP2040 not 5V tolerant!)
        st_net = self.p2n[("U3", "SOURCE_STATUS_OPEN_DRAIN_ST")]
        self.assertEqual(self.p2n[("U4", "CHANNEL_SELECT_INPUT_S")], st_net)
        pu_found = False
        for p, pin in self.nets[st_net]:
            if self.parts[p].attrib["deviceset"] == "RESISTOR_0603_10K":
                other = "TERMINAL_2" if pin == "TERMINAL_1" else "TERMINAL_1"
                if self.p2n[(p, other)] == "SYSTEM_3V3":
                    pu_found = True
        self.assertTrue(pu_found, "TPS2116 ST must have 10k pull-up to SYSTEM_3V3")

        # TS3USB221ARSER polarity: 1D = Pogo (S=LOW), 2D = USB-C (S=HIGH), OE# = GND, VCC = SYSTEM_3V3
        self.assertEqual(self.p2n[("U4", "PORT1_POGO_USB_D_POSITIVE_1DP")], "POGO_DOCK_USB_D_POSITIVE")
        self.assertEqual(self.p2n[("U4", "PORT1_POGO_USB_D_NEGATIVE_1DN")], "POGO_DOCK_USB_D_NEGATIVE")
        self.assertEqual(self.p2n[("U4", "PORT2_USBC_USB_D_POSITIVE_2DP")], "USB_TYPE_C_DATA_POSITIVE")
        self.assertEqual(self.p2n[("U4", "PORT2_USBC_USB_D_NEGATIVE_2DN")], "USB_TYPE_C_DATA_NEGATIVE")
        self.assertEqual(self.p2n[("U4", "OUTPUT_ENABLE_ACTIVE_LOW_OE_N")], "GND")
        self.assertEqual(self.p2n[("U4", "POWER_SUPPLY_3V3_VCC")], "SYSTEM_3V3")

        # TPS7A2033 EN tied to IN = SYSTEM_5V (internal 500k PD trap!)
        self.assertEqual(self.p2n[("U7", "POWER_INPUT_IN")], "SYSTEM_5V")
        self.assertEqual(self.p2n[("U7", "ENABLE_ACTIVE_HIGH_EN")], "SYSTEM_5V")
        self.assertEqual(self.p2n[("U7", "REGULATED_3V3_OUTPUT_OUT")], "SYSTEM_3V3")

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

        # Direct-pin MX switches SW1..SW3 -> GP2/GP3/GP4 & GND
        self.assertEqual(self.p2n[("U1", "GPIO2_KEY1_LEFT")], self.p2n[("SW1", "SWITCH_CONTACT_GPIO_PIN1")])
        self.assertEqual(self.p2n[("U1", "GPIO3_KEY2_MIDDLE")], self.p2n[("SW2", "SWITCH_CONTACT_GPIO_PIN1")])
        self.assertEqual(self.p2n[("U1", "GPIO4_KEY3_RIGHT")], self.p2n[("SW3", "SWITCH_CONTACT_GPIO_PIN1")])
        for sw in ("SW1", "SW2", "SW3"):
            self.assertEqual(self.p2n[(sw, "SWITCH_CONTACT_GROUND_PIN2")], "GND")

        # GP16 -> SN74LV1T34 -> 220R -> D1 -> D2 -> D3 -> D4 -> D5 -> D6 -> D7
        rgb3v3 = self.p2n[("U1", "GPIO16_AMBIENT_RGB_DATA")]
        self.assertEqual(self.p2n[("U8", "LOGIC_INPUT_3V3_A")], rgb3v3)
        self.assertEqual(self.p2n[("U8", "SUPPLY_VOLTAGE_5V_VCC")], "SYSTEM_5V")
        shifter_out = self.p2n[("U8", "LEVEL_SHIFTED_OUTPUT_5V_Y")]
        self.assertEqual(self.p2n[("R15", "TERMINAL_1")], shifter_out)
        self.assertEqual(self.parts["R15"].attrib["deviceset"], "RESISTOR_0603_220R")
        self.assertEqual(self.p2n[("R15", "TERMINAL_2")], self.p2n[("D1", "DATA_INPUT_DIN")])
        for i in range(1, 7):
            self.assertEqual(
                self.p2n[(f"D{i}", "DATA_OUTPUT_DOUT")],
                self.p2n[(f"D{i+1}", "DATA_INPUT_DIN")],
                f"Broken LED daisy chain between D{i} and D{i+1}",
            )
        for i in range(1, 8):
            self.assertEqual(self.p2n[(f"D{i}", "POWER_5V_VDD")], "SYSTEM_5V")
            self.assertEqual(self.p2n[(f"D{i}", "GROUND_CHAMFER_PIN3")], "GND")

        # GP29 via 1k series R6 from USB_SOURCE_DETECT_STATUS
        det_mcu = self.p2n[("U1", "GPIO29_ADC3_USB_SOURCE_DETECT")]
        self.assertEqual(self.p2n[("R6", "TERMINAL_2")], det_mcu)
        self.assertEqual(self.parts["R6"].attrib["deviceset"], "RESISTOR_0603_1K0")
        self.assertEqual(self.p2n[("R6", "TERMINAL_1")], self.p2n[("U3", "SOURCE_STATUS_OPEN_DRAIN_ST")])

    def test_rp2040_bringup_critical_pins_and_bench_pads(self) -> None:
        self.assertEqual(self.p2n[("U1", "FACTORY_TEST_TIE_TO_GROUND")], "GND")
        self.assertEqual(self.p2n[("U1", "GROUND_EXPOSED_THERMAL_PAD")], "GND")
        self.assertEqual(self.p2n[("U1", "ADC_ANALOG_SUPPLY_3V3_AVDD")], "SYSTEM_3V3")
        self.assertEqual(self.p2n[("U1", "USB_PHY_SUPPLY_3V3_USB_VDD")], "SYSTEM_3V3")
        self.assertEqual(self.p2n[("U1", "INTERNAL_LDO_INPUT_VREG_VIN")], "SYSTEM_3V3")
        self.assertEqual(self.p2n[("U1", "INTERNAL_LDO_1V1_VREG_VOUT")], "RP2040_CORE_1V1_DVDD")
        self.assertEqual(self.p2n[("U1", "DIGITAL_CORE_1V1_DVDD_P23")], "RP2040_CORE_1V1_DVDD")
        self.assertEqual(self.p2n[("U1", "DIGITAL_CORE_1V1_DVDD_P50")], "RP2040_CORE_1V1_DVDD")
        self.assertNotEqual(self.p2n[("U1", "INTERNAL_LDO_1V1_VREG_VOUT")], "SYSTEM_3V3")

        # 27.4R USB series resistors + 1k XOUT damping
        self.assertEqual(self.parts["R7"].attrib["deviceset"], "RESISTOR_0603_27R4")
        self.assertEqual(self.parts["R8"].attrib["deviceset"], "RESISTOR_0603_27R4")
        self.assertEqual(self.parts["R9"].attrib["deviceset"], "RESISTOR_0603_1K0")
        self.assertEqual(self.p2n[("U1", "USB_FULL_SPEED_D_POSITIVE")], self.p2n[("R7", "TERMINAL_2")])
        self.assertEqual(self.p2n[("U1", "USB_FULL_SPEED_D_NEGATIVE")], self.p2n[("R8", "TERMINAL_2")])
        self.assertEqual(self.p2n[("U1", "CRYSTAL_12MHZ_OUTPUT_XOUT")], self.p2n[("R9", "TERMINAL_1")])

        # 5x bench recovery test pads (GND, BOOTSEL, RUN, SWCLK, SWDIO)
        self.assertEqual(self.p2n[("TP1", "TEST_POINT")], "GND")
        self.assertEqual(self.p2n[("TP2", "TEST_POINT")], self.p2n[("R11", "TERMINAL_2")])
        self.assertEqual(self.p2n[("TP3", "TEST_POINT")], self.p2n[("U1", "GLOBAL_RESET_ACTIVE_LOW_RUN")])
        self.assertEqual(self.p2n[("TP4", "TEST_POINT")], self.p2n[("U1", "SWD_DEBUG_CLOCK_SWCLK")])
        self.assertEqual(self.p2n[("TP5", "TEST_POINT")], self.p2n[("U1", "SWD_DEBUG_DATA_SWDIO")])

    def test_rule_1_decoupling_and_usb_inrush_cap_budget(self) -> None:
        # Compute cap totals per power rail
        cap_uf_by_rail: dict[str, list[tuple[str, float]]] = {}
        for refdes, part in self.parts.items():
            ds = part.attrib["deviceset"]
            if ds not in CONSOLIDATED_CAPACITOR_UF:
                continue
            n1 = self.p2n.get((refdes, "TERMINAL_1"))
            n2 = self.p2n.get((refdes, "TERMINAL_2"))
            if n2 == "GND" and n1:
                cap_uf_by_rail.setdefault(n1, []).append((refdes, CONSOLIDATED_CAPACITOR_UF[ds]))
            elif n1 == "GND" and n2:
                cap_uf_by_rail.setdefault(n2, []).append((refdes, CONSOLIDATED_CAPACITOR_UF[ds]))

        # USB-IF inrush limit: VIN1 & VIN2 <= 10.2 uF each (10 uF + 100 nF)
        usbc_uf = sum(v for _, v in cap_uf_by_rail["PAD_USBC_5V_VBUS"])
        pogo_uf = sum(v for _, v in cap_uf_by_rail["PAD_POGO_5V_VBUS"])
        self.assertAlmostEqual(usbc_uf, 10.1, places=2)
        self.assertAlmostEqual(pogo_uf, 10.1, places=2)

        # SYSTEM_5V holdup >= 22 uF (22 uF 0805 + 1 uF LDO IN + 1 uF LV1T34 + 100nF caps)
        sys5v_uf = sum(v for _, v in cap_uf_by_rail["SYSTEM_5V"])
        self.assertGreaterEqual(sys5v_uf, 24.0)

        # SYSTEM_3V3 has 10 uF + 2.2 uF + 1 uF caps + >= 11x 100 nF HF bypass
        sys3v3_vals = [v for _, v in cap_uf_by_rail["SYSTEM_3V3"]]
        self.assertGreaterEqual(sum(sys3v3_vals), 15.0)
        self.assertGreaterEqual(sum(1 for v in sys3v3_vals if abs(v - 0.1) < 1e-4), 11)

        # RP2040 1.1V core rail has 1 uF + 2x 100 nF
        dvdd_vals = [v for _, v in cap_uf_by_rail["RP2040_CORE_1V1_DVDD"]]
        self.assertAlmostEqual(sum(dvdd_vals), 1.2, places=2)

    def test_zero_schematic_wire_to_foreign_pin_collisions(self) -> None:
        syms = {s.attrib["name"]: s for s in self.lib_root.findall("./drawing/library/symbols/symbol")}
        ds_sym = {
            ds.attrib["name"]: ds.find("./gates/gate").attrib["symbol"]
            for ds in self.lib_root.findall("./drawing/library/devicesets/deviceset")
            if ds.find("./gates/gate") is not None
        }

        collisions: list[str] = []
        for s_idx, sheet in enumerate(self.root.findall("./drawing/schematic/sheets/sheet"), start=1):
            pin_coords: dict[tuple[str, str], tuple[float, float]] = {}
            for inst in sheet.findall("./instances/instance"):
                ref = inst.attrib["part"]
                ix, iy = float(inst.attrib["x"]), float(inst.attrib["y"])
                rot = inst.attrib.get("rot", "R0")
                sym = syms[ds_sym[self.parts[ref].attrib["deviceset"]]]
                for p in sym.findall("./pin"):
                    rx, ry = transform_xy(float(p.attrib["x"]), float(p.attrib["y"]), rot)
                    pin_coords[(ref, p.attrib["name"])] = (round(ix + rx, 3), round(iy + ry, 3))

            for net in sheet.findall("./nets/net"):
                nname = net.attrib["name"]
                owned_pins = {
                    (pr.attrib["part"], pr.attrib["pin"])
                    for seg in net.findall("./segment")
                    for pr in seg.findall("./pinref")
                }
                for seg in net.findall("./segment"):
                    for w in seg.findall("./wire"):
                        x1, y1, x2, y2 = float(w.attrib["x1"]), float(w.attrib["y1"]), float(w.attrib["x2"]), float(w.attrib["y2"])
                        minx, maxx = min(x1, x2) - 1e-2, max(x1, x2) + 1e-2
                        miny, maxy = min(y1, y2) - 1e-2, max(y1, y2) + 1e-2
                        for (pref, pname), (px, py) in pin_coords.items():
                            if (pref, pname) in owned_pins:
                                continue
                            if minx <= px <= maxx and miny <= py <= maxy:
                                # Check perpendicular distance to segment
                                dx, dy = x2 - x1, y2 - y1
                                seg_len = math.hypot(dx, dy)
                                dist = (
                                    abs(dy * px - dx * py + x2 * y1 - y2 * x1) / seg_len
                                    if seg_len > 1e-6
                                    else math.hypot(px - x1, py - y1)
                                )
                                if dist < 0.05:
                                    collisions.append(f"S{s_idx} net {nname} wire touches foreign pin {pref}.{pname} at ({px},{py})")
        self.assertEqual(collisions, [], f"Schematic wire/pin collisions found: {collisions[:10]}")


class TestOwOPad4LayerPCB(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not BOARD_PATH.exists():
            raise FileNotFoundError(f"Missing PCB board: {BOARD_PATH}")
        cls.broot, cls.elements, cls.signals = load_board(BOARD_PATH)
        cls.sroot, cls.sparts, cls.snets = load_schematic()
        cls.lib_root = ET.parse(LIBRARY_PATH).getroot()

    def test_board_xml_well_formed_and_outline_72x34p5(self) -> None:
        res = subprocess.run(["xmllint", "--noout", str(BOARD_PATH)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"xmllint failed on .brd: {res.stderr}")

        dim_wires = [
            w for w in self.broot.findall("./drawing/board/plain/wire") if w.attrib.get("layer") == "20"
        ]
        self.assertGreaterEqual(len(dim_wires), 8, "Expected 4 edges + 4 corner arcs on Layer 20 Dimension")
        xs = [float(w.attrib["x1"]) for w in dim_wires] + [float(w.attrib["x2"]) for w in dim_wires]
        ys = [float(w.attrib["y1"]) for w in dim_wires] + [float(w.attrib["y2"]) for w in dim_wires]
        self.assertAlmostEqual(min(xs), 0.0, places=2)
        self.assertAlmostEqual(max(xs), 72.0, places=2)
        self.assertAlmostEqual(min(ys), 0.0, places=2)
        self.assertAlmostEqual(max(ys), 34.5, places=2)

    def test_schematic_board_100_percent_consistency(self) -> None:
        # Every non-supply schematic part must exist on board with exact matching package and pad-level contactrefs
        ds_to_pkg: dict[str, str] = {}
        ds_pin_to_pads: dict[str, dict[str, list[str]]] = {}
        for ds in self.lib_root.findall("./drawing/library/devicesets/deviceset"):
            dev = ds.find("./devices/device")
            if dev is not None and "package" in dev.attrib:
                ds_name = ds.attrib["name"]
                ds_to_pkg[ds_name] = dev.attrib["package"]
                ds_pin_to_pads[ds_name] = {
                    conn.attrib["pin"]: conn.attrib["pad"].split()
                    for conn in dev.findall("./connects/connect")
                }

        sch_physical = {
            ref: ds_to_pkg[p.attrib["deviceset"]]
            for ref, p in self.sparts.items()
            if p.attrib["deviceset"] in ds_to_pkg
        }
        self.assertEqual(set(sch_physical.keys()), set(self.elements.keys()), "Part mismatch between .sch and .brd")
        for ref, expected_pkg in sch_physical.items():
            self.assertEqual(self.elements[ref].attrib["package"], expected_pkg, f"Package mismatch on {ref}")
            self.assertEqual(self.elements[ref].attrib["library"], "OwO-Custom-Parts")

        # Verify exact net-by-net AND pad-level <contactref> parity between .sch and .brd
        expected_contacts: dict[str, set[tuple[str, str]]] = {}
        for net_name, conns in self.snets.items():
            pads: set[tuple[str, str]] = set()
            for part_ref, pin_name in conns:
                if part_ref not in sch_physical:
                    continue
                ds_name = self.sparts[part_ref].attrib["deviceset"]
                for pad_name in ds_pin_to_pads[ds_name][pin_name]:
                    pads.add((part_ref, pad_name))
            if pads:
                expected_contacts[net_name] = pads

        self.assertEqual(set(expected_contacts.keys()), set(self.signals.keys()), "Signal net set mismatch between .sch and .brd")
        for net_name, sch_pads in expected_contacts.items():
            brd_pads = {
                (cr.attrib["element"], cr.attrib["pad"])
                for cr in self.signals[net_name].findall("./contactref")
            }
            self.assertEqual(sch_pads, brd_pads, f"Pad-level contactref mismatch on net {net_name}")

        # Every net referenced in routed_layout.json must exist in .brd (zero orphaned/stale routing nets)
        routed_layout = json.loads(ROUTED_LAYOUT_PATH.read_text(encoding="utf-8"))
        for section in ("polygons", "wires", "vias"):
            unknown = set(routed_layout.get(section, {}).keys()) - set(self.signals.keys())
            self.assertEqual(unknown, set(), f"routed_layout.json '{section}' has unknown signals: {sorted(unknown)}")

    def test_locked_mechanical_datums_and_dual_side_rgb_orientations(self) -> None:
        def pose(ref: str) -> tuple[float, float, str]:
            e = self.elements[ref]
            return float(e.attrib["x"]), float(e.attrib["y"]), e.attrib.get("rot", "R0")

        # J1 Rear USB-C at X_w = -29.00 -> X_pcb = 7.00, Y_pcb = 31.90 (PCB_EDGE at 34.50), R180 (#134)
        self.assertEqual(pose("J1"), (7.0, 31.9, "R180"))
        # Verify J1 in native KiCad 10 PCB matches X_pcb = 7.00 mm within <= 0.01 mm (#134)
        kicad_pcb_text = (PAD_DIR / "OwO-Pad-2x1.kicad_pcb").read_text(encoding="utf-8")
        j1_match = re.search(
            r'\(footprint\s+"OwO-Custom-Parts:GCT_USB4105_GF_A_USBC_16PIN".*?\(at\s+([0-9.-]+)\s+([0-9.-]+)',
            kicad_pcb_text,
            re.S,
        )
        self.assertIsNotNone(j1_match, "J1 GCT_USB4105_GF_A_USBC_16PIN footprint not found in OwO-Pad-2x1.kicad_pcb")
        assert j1_match is not None
        self.assertAlmostEqual(float(j1_match.group(1)), 7.0, delta=0.01)
        self.assertAlmostEqual(float(j1_match.group(2)), -31.9, delta=0.01)
        # J2 Rear 5-pin Mill-Max 399 at X_w = 0.00 -> X_pcb = 36.00, Y_pcb = 30.80, R0 (1:1 world-X mating!)
        self.assertEqual(pose("J2"), (36.0, 30.8, "R0"))

        # 3x Kailh CPG151101S11 unmirrored R0 (pads natively on layer 16 Bottom!)
        self.assertEqual(pose("SW1"), (16.95, 14.0, "R0"))
        self.assertEqual(pose("SW2"), (36.0, 14.0, "R0"))
        self.assertEqual(pose("SW3"), (55.05, 14.0, "R0"))

        # D1..D3 per-key south-facing LEDs: mirrored on BOTTOM (MR*) shining +Z up through switches
        for ref, ex in (("D1", 16.95), ("D2", 36.0), ("D3", 55.05)):
            x, y, rot = pose(ref)
            self.assertAlmostEqual(x, ex, places=2)
            self.assertAlmostEqual(y, 8.95, places=2)
            self.assertTrue(rot.startswith("MR"), f"{ref} must be mirrored (BOTTOM) to emit +Z, got {rot}")

        # D4..D7 underglow perimeter LEDs: unmirrored on TOP (R*) shining -Z into Z=4.5-6.7 mm Diffuser Rim
        for ref in ("D4", "D5", "D6", "D7"):
            _, _, rot = pose(ref)
            self.assertFalse(rot.startswith("M"), f"{ref} must be unmirrored (TOP) to emit -Z, got {rot}")

        # 4x M2.0 mounting holes
        self.assertEqual(pose("H1")[:2], (3.0, 3.3))
        self.assertEqual(pose("H2")[:2], (69.0, 3.3))
        self.assertEqual(pose("H3")[:2], (3.0, 23.5))
        self.assertEqual(pose("H4")[:2], (69.0, 23.5))

        # 3x global + 2x local RP2040 fiducials
        for i in range(1, 6):
            self.assertIn(f"FID{i}", self.elements)

        # Rear-bay active ICs clear of Y_pcb = 25.50 mm switch plate rear edge
        for ic in ("U1", "U2", "U3", "U4", "U5", "U6", "Y1"):
            _, y, _ = pose(ic)
            self.assertGreaterEqual(y, 26.5, f"Rear-bay {ic} too close to Y_pcb=25.50 switch plate edge (y={y})")

    def test_rule_2_3_zero_90_degree_bends_and_zero_acute_angles(self) -> None:
        violations: list[str] = []
        for sig_name, sig in self.signals.items():
            # Group copper wire segments by layer
            by_layer: dict[str, list[tuple[float, float, float, float]]] = {}
            for w in sig.findall("./wire"):
                layer = w.attrib.get("layer", "")
                if layer not in COPPER_LAYERS:
                    continue
                x1, y1, x2, y2 = float(w.attrib["x1"]), float(w.attrib["y1"]), float(w.attrib["x2"]), float(w.attrib["y2"])
                if math.hypot(x2 - x1, y2 - y1) < 1e-4:
                    continue
                by_layer.setdefault(layer, []).append((x1, y1, x2, y2))

            for layer, segs in by_layer.items():
                # Build endpoint adjacency graph (quantized to 0.001 mm)
                adj: dict[tuple[int, int], list[tuple[float, float]]] = {}
                for x1, y1, x2, y2 in segs:
                    k1 = (round(x1 * 1000), round(y1 * 1000))
                    k2 = (round(x2 * 1000), round(y2 * 1000))
                    vx, vy = x2 - x1, y2 - y1
                    L = math.hypot(vx, vy)
                    adj.setdefault(k1, []).append((vx / L, vy / L))
                    adj.setdefault(k2, []).append((-vx / L, -vy / L))

                for pt, vecs in adj.items():
                    if len(vecs) < 2:
                        continue
                    for i in range(len(vecs)):
                        for j in range(i + 1, len(vecs)):
                            dot = max(-1.0, min(1.0, vecs[i][0] * vecs[j][0] + vecs[i][1] * vecs[j][1]))
                            ang_deg = math.degrees(math.acos(dot))
                            # Adjacent trace segments meeting at <= 95 deg (90 deg corner or acute acid trap!)
                            if ang_deg <= 95.0:
                                violations.append(
                                    f"{sig_name} L{layer} @ ({pt[0]/1000:.3f},{pt[1]/1000:.3f}): {ang_deg:.1f} deg"
                                )
        self.assertEqual(violations, [], f"Found 90-deg or acute copper angles (Rule 3): {violations[:10]}")

    def test_rule_4_stackup_solid_l2_gnd_and_rp2040_thermal_vias(self) -> None:
        # Zero signal traces on Layer 2 (strictly solid unbroken GND plane!)
        l2_wires = []
        for sig_name, sig in self.signals.items():
            for w in sig.findall("./wire"):
                if w.attrib.get("layer") == "2":
                    l2_wires.append(sig_name)
        self.assertEqual(l2_wires, [], f"Layer 2 must be unbroken GND plane — found traces: {l2_wires}")

        # GND signal must have L2 full-board polygon pour
        gnd_sig = self.signals["GND"]
        gnd_poly_layers = {p.attrib["layer"] for p in gnd_sig.findall("./polygon")}
        self.assertIn("2", gnd_poly_layers, "Missing solid L2 GND reference plane polygon")
        self.assertIn("15", gnd_poly_layers, "Missing L3 stitched GND fill polygon")

        # L3 non-GND power pours (SYSTEM_5V / SYSTEM_3V3) must pull back >= 0.50 mm from J1 plated shield slots
        j1_x, j1_y = float(self.elements["J1"].attrib["x"]), float(self.elements["J1"].attrib["y"])
        j1_slot_points = [
            (j1_x - 4.32, j1_y - 1.98),
            (j1_x + 4.32, j1_y - 1.98),
            (j1_x - 4.32, j1_y + 1.82),
            (j1_x + 4.32, j1_y + 1.82),
        ]

        def point_in_poly(px: float, py: float, verts: list[tuple[float, float]]) -> bool:
            inside = False
            n = len(verts)
            for idx in range(n):
                x1, y1 = verts[idx]
                x2, y2 = verts[(idx + 1) % n]
                if ((y1 > py) != (y2 > py)) and (px < (x2 - x1) * (py - y1) / (y2 - y1) + x1):
                    inside = not inside
            return inside

        def point_to_seg_dist(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
            dx, dy = x2 - x1, y2 - y1
            l2 = dx * dx + dy * dy
            if l2 < 1e-12:
                return math.hypot(px - x1, py - y1)
            t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
            return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

        for pwr_net in ("SYSTEM_5V", "SYSTEM_3V3"):
            l3_polys = [p for p in self.signals[pwr_net].findall("./polygon") if p.attrib["layer"] == "15"]
            self.assertGreater(len(l3_polys), 0, f"Missing L3 power zone polygon on {pwr_net}")
            for poly in l3_polys:
                verts = [(float(v.attrib["x"]), float(v.attrib["y"])) for v in poly.findall("./vertex")]
                for sx, sy in j1_slot_points:
                    self.assertFalse(
                        point_in_poly(sx, sy, verts),
                        f"L3 {pwr_net} pour covers J1 plated shield slot at ({sx:.2f}, {sy:.2f})",
                    )
                    min_edge_d = min(
                        point_to_seg_dist(sx, sy, verts[i][0], verts[i][1], verts[(i + 1) % len(verts)][0], verts[(i + 1) % len(verts)][1])
                        for i in range(len(verts))
                    )
                    self.assertGreaterEqual(
                        min_edge_d,
                        0.50 + 0.60,
                        f"L3 {pwr_net} pour encroaches within 0.50 mm of J1 plated slot ({sx:.2f},{sy:.2f}): dist={min_edge_d:.2f}",
                    )

        # 3x3 thermal via array (9 vias, 0.30 mm drill) under RP2040 exposed pad
        u1x, u1y = float(self.elements["U1"].attrib["x"]), float(self.elements["U1"].attrib["y"])
        epad_vias = [
            v
            for v in gnd_sig.findall("./via")
            if abs(float(v.attrib["x"]) - u1x) <= 1.5 and abs(float(v.attrib["y"]) - u1y) <= 1.5
        ]
        self.assertGreaterEqual(len(epad_vias), 9, f"Expected >= 9 thermal vias under RP2040 EPAD, found {len(epad_vias)}")

        # All 8 USB 2.0 diff-pair nets strictly on L1 (0 vias); the 6 main pre-termination pairs have 0.24 mm 90-ohm trunks,
        # while the short (<3 mm) post-27.4R QFN-56 pin stubs (RP2040_USB_DATA_+/-) neck down to 0.12-0.24 mm.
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
            wires = self.signals[usb_net].findall("./wire")
            vias = self.signals[usb_net].findall("./via")
            self.assertGreater(len(wires), 0, f"Unrouted USB net {usb_net}")
            self.assertEqual(len(vias), 0, f"USB net {usb_net} must have 0 vias on L1 over L2 GND")
            has_90ohm_trunk = False
            for w in wires:
                self.assertEqual(w.attrib["layer"], "1", f"USB net {usb_net} must stay on L1 over L2 GND")
                width = float(w.attrib["width"])
                self.assertGreaterEqual(width, 0.12, f"USB net {usb_net} wire narrower than 0.12 mm neckdown")
                self.assertLessEqual(width, 0.25)
                if abs(width - 0.24) < 0.01:
                    has_90ohm_trunk = True
            if usb_net in main_usb_pairs:
                self.assertTrue(has_90ohm_trunk, f"USB net {usb_net} missing 0.24 mm 90-ohm differential trunk")

        # All 3 12 MHz crystal nets strictly on L1 (0 vias)
        for xtal_net in (
            "CRYSTAL_12MHZ_INPUT_XIN",
            "CRYSTAL_12MHZ_OUTPUT_MCU",
            "CRYSTAL_12MHZ_OUTPUT_XTAL",
        ):
            wires = self.signals[xtal_net].findall("./wire")
            vias = self.signals[xtal_net].findall("./via")
            self.assertGreater(len(wires), 0, f"Unrouted crystal net {xtal_net}")
            self.assertEqual(len(vias), 0, f"Crystal net {xtal_net} must have 0 vias on L1")
            for w in wires:
                self.assertEqual(w.attrib["layer"], "1", f"Crystal net {xtal_net} must stay on L1")

        # Every non-GND signal must have routed copper wires (zero dangling airwire-only signals)
        for sig_name, sig in self.signals.items():
            contacts = sig.findall("./contactref")
            if len(contacts) < 2:
                continue
            wires = sig.findall("./wire")
            polys = sig.findall("./polygon")
            self.assertTrue(len(wires) > 0 or len(polys) > 0, f"Signal {sig_name} has zero routed copper!")


class TestOwOPadSwitchPlateAndManufacturingOutputs(unittest.TestCase):
    def test_switch_plate_1p5mm_geometry_and_gerbers(self) -> None:
        self.assertTrue(PLATE_BOARD_PATH.exists(), f"Missing FR-4 switch plate .brd: {PLATE_BOARD_PATH}")
        res = subprocess.run(["xmllint", "--noout", str(PLATE_BOARD_PATH)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"xmllint failed on switch plate: {res.stderr}")

        root = ET.parse(PLATE_BOARD_PATH).getroot()
        plain = root.find("./drawing/board/plain")
        self.assertIsNotNone(plain)
        dim_wires = [w for w in plain.findall("./wire") if w.attrib.get("layer") == "20"]
        xs = [float(w.attrib["x1"]) for w in dim_wires] + [float(w.attrib["x2"]) for w in dim_wires]
        ys = [float(w.attrib["y1"]) for w in dim_wires] + [float(w.attrib["y2"]) for w in dim_wires]
        self.assertAlmostEqual(max(xs) - min(xs), 71.6, places=2)
        self.assertAlmostEqual(max(ys) - min(ys), 24.4, places=2)

        # 3x 14.00 x 14.00 mm (R0.50) MX switch cutouts on Layer 46 Milling aligned to SW1..SW3
        mill_wires = [w for w in plain.findall("./wire") if w.attrib.get("layer") == "46"]
        self.assertEqual(len(mill_wires), 24, "Expected 3 MX cutouts x 8 segments (4 edges + 4 R0.50 arcs)")
        for sw_cx in (16.75, 35.80, 54.85):
            local_w = [
                w
                for w in mill_wires
                if sw_cx - 7.1 <= float(w.attrib["x1"]) <= sw_cx + 7.1
                and sw_cx - 7.1 <= float(w.attrib["x2"]) <= sw_cx + 7.1
            ]
            self.assertEqual(len(local_w), 8, f"Expected 8 milling wires for MX cutout centered at X={sw_cx}")
            cxs = [float(w.attrib["x1"]) for w in local_w] + [float(w.attrib["x2"]) for w in local_w]
            cys = [float(w.attrib["y1"]) for w in local_w] + [float(w.attrib["y2"]) for w in local_w]
            self.assertAlmostEqual(min(cxs), sw_cx - 7.0, places=2)
            self.assertAlmostEqual(max(cxs), sw_cx + 7.0, places=2)
            self.assertAlmostEqual(min(cys), 12.90 - 7.0, places=2)
            self.assertAlmostEqual(max(cys), 12.90 + 7.0, places=2)

        # 4x M2.0 holes aligned to PCB mounting holes & decorative ENIG rings >= 0.30 mm inside board edges
        holes = plain.findall("./hole")
        self.assertEqual(len(holes), 4)
        expected_holes = {(2.80, 2.20), (68.80, 2.20), (2.80, 22.40), (68.80, 22.40)}
        actual_holes = {(round(float(h.attrib["x"]), 2), round(float(h.attrib["y"]), 2)) for h in holes}
        self.assertEqual(actual_holes, expected_holes)
        for h in holes:
            self.assertAlmostEqual(float(h.attrib["drill"]), 2.3, places=2)

        for circ in plain.findall("./circle"):
            cx, cy = float(circ.attrib["x"]), float(circ.attrib["y"])
            outer_r = float(circ.attrib["radius"]) + float(circ.attrib["width"]) / 2.0
            inner_r = float(circ.attrib["radius"]) - float(circ.attrib["width"]) / 2.0
            self.assertGreater(inner_r, 1.15, "Switch-plate ENIG ring overlaps 2.30 mm M2 hole")
            self.assertGreaterEqual(cx - outer_r, 0.30, f"Switch-plate ring violates left 0.30 mm edge clearance: {cx - outer_r}")
            self.assertLessEqual(cx + outer_r, 71.60 - 0.30, f"Switch-plate ring violates right edge clearance: {cx + outer_r}")
            self.assertGreaterEqual(cy - outer_r, 0.30, f"Switch-plate ring violates front edge clearance: {cy - outer_r}")
            self.assertLessEqual(cy + outer_r, 24.40 - 0.30, f"Switch-plate ring violates rear edge clearance: {cy + outer_r}")

        # RS-274X Gerber + Excellon drill fabrication files present & content-verified
        gerber_exts = ("GKO", "GTL", "GTS", "GBL", "GBS", "GTO")
        coord_re = re.compile(r"^X(\d{6})Y(\d{6})D0([12])\*$")
        for ext in gerber_exts:
            fpath = PLATE_GERBER_DIR / f"OwO-Pad-Switch-Plate-1p5mm.{ext}"
            self.assertTrue(fpath.exists() and fpath.stat().st_size > 100, f"Missing/empty plate gerber {fpath.name}")
            text = fpath.read_text(encoding="utf-8")
            self.assertIn("G01*", text, f"{fpath.name} missing mandatory RS-274X G01* linear mode")
            self.assertIn("M02*", text, f"{fpath.name} missing M02* EOF")

        # .GKO must contain rounded R1.00 outer loop (zero sharp (0,0) corner) + 3x MX cutout loops
        gko_lines = (PLATE_GERBER_DIR / "OwO-Pad-Switch-Plate-1p5mm.GKO").read_text(encoding="utf-8").splitlines()
        d02_count = sum(1 for ln in gko_lines if ln.endswith("D02*"))
        self.assertEqual(d02_count, 4, "Switch-plate .GKO must contain 1 outer outline + 3 MX cutout loops")
        self.assertNotIn("X000000Y000000D02*", gko_lines, "Switch-plate .GKO must use R1.00 rounded corners, not sharp (0,0)")
        self.assertNotIn("X000000Y000000D01*", gko_lines, "Switch-plate .GKO must use R1.00 rounded corners, not sharp (0,0)")

        # .GTL/.GBL copper ring vertices must stay >= 0.30 mm from plate edges (accounting for aperture half-width)
        for ext, half_w in (("GTL", 0.15), ("GBL", 0.15), ("GTS", 0.18), ("GBS", 0.18)):
            lines = (PLATE_GERBER_DIR / f"OwO-Pad-Switch-Plate-1p5mm.{ext}").read_text(encoding="utf-8").splitlines()
            coords = [
                (int(m.group(1)) / 10000.0, int(m.group(2)) / 10000.0)
                for ln in lines
                if (m := coord_re.match(ln))
            ]
            self.assertGreater(len(coords), 90, f"{ext} missing 4x ENIG ring loops")
            self.assertGreaterEqual(min(y for _, y in coords) - half_w, 0.30, f"{ext} violates front edge clearance")
            self.assertLessEqual(max(y for _, y in coords) + half_w, 24.40 - 0.30, f"{ext} overhangs/violates rear edge")

        # .GTO silkscreen registration marks must not overlap M2 holes/ENIG rings
        gto_lines = (PLATE_GERBER_DIR / "OwO-Pad-Switch-Plate-1p5mm.GTO").read_text(encoding="utf-8").splitlines()
        gto_coords = [
            (int(m.group(1)) / 10000.0, int(m.group(2)) / 10000.0)
            for ln in gto_lines
            if (m := coord_re.match(ln))
        ]
        self.assertGreaterEqual(len(gto_coords), 4)
        for gx, gy in gto_coords:
            for hx, hy in expected_holes:
                self.assertGreater(math.hypot(gx - hx, gy - hy), 2.5, f".GTO mark ({gx},{gy}) overlaps M2 ring at ({hx},{hy})")

        # .XLN Excellon drill file must specify FMAT,2, T01C2.300, and all 4 exact hole coordinates
        xln_text = (PLATE_GERBER_DIR / "OwO-Pad-Switch-Plate-1p5mm.XLN").read_text(encoding="utf-8")
        self.assertIn("FMAT,2", xln_text)
        self.assertIn("T01C2.300", xln_text)
        for hx, hy in expected_holes:
            self.assertIn(f"X{hx:.3f}Y{hy:.3f}", xln_text)

    def test_bom_cpl_kailh_offset_and_black_gold_fab_notes(self) -> None:
        self.assertTrue(BOM_CSV_PATH.exists())
        self.assertTrue(CPL_CSV_PATH.exists())
        self.assertTrue(FAB_NOTES_PATH.exists())
        self.assertTrue(REPORT_PATH.exists())

        validator = load_pcbway_validator()
        _, sch_parts, _ = load_schematic()
        lib_root = ET.parse(LIBRARY_PATH).getroot()
        pkg_ds = {
            ds.attrib["name"]
            for ds in lib_root.findall("./drawing/library/devicesets/deviceset")
            if (dev := ds.find("./devices/device")) is not None and "package" in dev.attrib
        }
        expected_pop_refs = {
            ref
            for ref, part in sch_parts.items()
            if part.attrib["deviceset"] in pkg_ds and part.attrib["deviceset"] not in NON_POPULATED_DEVICESETS
        }

        # BOM CSV must pass official PCBWay validator column mapping & match populated schematic parts 1:1
        with BOM_CSV_PATH.open(encoding="utf-8", newline="") as bom_fh:
            bom_all_rows = list(csv.reader(bom_fh))
        self.assertGreater(len(bom_all_rows), 1, "OwO-Pad-2x1-BOM.csv has no data rows")
        bom_cols, bom_missing = validator.map_columns(bom_all_rows[0], validator.BOM_REQUIRED_COLS)
        self.assertEqual(bom_missing, [], f"OwO-Pad-2x1-BOM.csv missing PCBWay columns: {bom_missing}")

        bom_refs: set[str] = set()
        for row in bom_all_rows[1:]:
            refs = [r.strip() for r in row[bom_cols["designator"]].split(",") if r.strip()]
            self.assertEqual(int(row[bom_cols["qty"]]), len(refs), f"BOM qty mismatch on {refs}")
            self.assertTrue(row[bom_cols["description"]].strip(), f"Empty BOM description on {refs}")
            mount_type = row[bom_cols["type"]].strip()
            self.assertIn(mount_type, {"SMT", "Hybrid", "THT"})
            if "J1" in refs:
                self.assertEqual(mount_type, "Hybrid", "J1 GCT USB4105-GF-A must be Type=Hybrid (PIP) in BOM")
            if "J2" in refs:
                self.assertEqual(mount_type, "THT", "J2 Mill-Max 399 must be Type=THT in BOM")
            bom_refs.update(refs)
        self.assertEqual(bom_refs, expected_pop_refs, "BOM designators do not match populated schematic parts")

        # CPL CSV must pass official PCBWay validator column mapping, match BOM 1:1, and apply Kailh Bottom offset
        with CPL_CSV_PATH.open(encoding="utf-8", newline="") as cpl_fh:
            cpl_reader = csv.DictReader(cpl_fh)
            _, cpl_missing = validator.map_columns(cpl_reader.fieldnames or [], validator.CPL_REQUIRED_COLS)
            self.assertEqual(cpl_missing, [], f"OwO-Pad-2x1-CPL.csv missing PCBWay columns: {cpl_missing}")
            rows = {r["Designator"]: r for r in cpl_reader}

        self.assertEqual(set(rows.keys()), expected_pop_refs, "CPL designators do not match BOM/schematic parts")
        for sw, base_x in (("SW1", 16.95), ("SW2", 36.00), ("SW3", 55.05)):
            self.assertIn(sw, rows)
            self.assertEqual(rows[sw]["Layer"], "Bottom")
            self.assertAlmostEqual(float(rows[sw]["Mid X"]), base_x - 0.635, places=3)
            self.assertAlmostEqual(float(rows[sw]["Mid Y"]), 14.00 + 3.81, places=3)

        # Verify rotation-aware transform_xy() & parse_eagle_rotation() math for Kailh CPL centroid offset
        self.assertEqual(transform_xy(*KAILH_CPL_OFFSET_MM, "R0"), (-0.635, 3.81))
        self.assertEqual(transform_xy(*KAILH_CPL_OFFSET_MM, "R90"), (-3.81, -0.635))
        self.assertEqual(transform_xy(*KAILH_CPL_OFFSET_MM, "R180"), (0.635, -3.81))
        self.assertEqual(transform_xy(*KAILH_CPL_OFFSET_MM, "R270"), (3.81, 0.635))
        with self.assertRaises(ValueError):
            parse_eagle_rotation("R45")

        # Verify D1..D3 Bottom and D4..D7 Top in CPL
        for ref in ("D1", "D2", "D3"):
            self.assertEqual(rows[ref]["Layer"], "Bottom")
        for ref in ("D4", "D5", "D6", "D7"):
            self.assertEqual(rows[ref]["Layer"], "Top")

        # Black & Gold Matte Black + ENIG 2U" + White silkscreen + MSL-3 + CAM impedance lock in FAB-NOTES & report
        fab_text = FAB_NOTES_PATH.read_text(encoding="utf-8")
        self.assertIn("Matte Black", fab_text)
        self.assertIn('ENIG 2U"', fab_text)
        self.assertIn("White", fab_text)
        self.assertIn("0.10 mm", fab_text)
        self.assertIn("gang", fab_text.lower())
        self.assertIn("MSL-3", fab_text)
        self.assertIn("0.20-0.27 mm", fab_text)

        report_text = REPORT_PATH.read_text(encoding="utf-8")
        self.assertIn("Matte Black", report_text)
        self.assertIn('ENIG 2U"', report_text)

        # Validate Black & Gold finish lock via official PCBWay validator script on BOTH board & switch plate fab notes
        self.assertEqual(
            validator.validate_fab_notes_finish(fab_text, FAB_NOTES_PATH.name),
            [],
            "FAB-NOTES.txt failed PCBWay Black & Gold finish validator",
        )
        self.assertEqual(
            validator.validate_fab_notes_finish(PLATE_FAB_NOTES_PATH.read_text(encoding="utf-8"), PLATE_FAB_NOTES_PATH.name),
            [],
            "switch-plate/README-FAB-NOTES.txt failed PCBWay Black & Gold finish validator",
        )

    def test_native_kicad10_projects_pdf_and_sha256_signoff(self) -> None:
        self.assertTrue(SIGNOFF_PATH.exists(), f"Missing {SIGNOFF_PATH}")
        signoff = json.loads(SIGNOFF_PATH.read_text(encoding="utf-8"))
        self.assertEqual(signoff["erc_errors"], 0)
        self.assertEqual(signoff["drc_errors"], 0)
        self.assertEqual(signoff["drc_unconnected_items"], 0)

        for ext in (".fsch", ".fbrd", ".fprj"):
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


if __name__ == "__main__":
    unittest.main()
