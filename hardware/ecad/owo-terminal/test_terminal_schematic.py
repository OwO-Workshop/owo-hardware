"""Automated electrical, BOM, pinout, and KiCad 10 verification suite for OwO Terminal S1-Audio (V3).

Validates hardware/ecad/owo-terminal/ canonical KiCad 10 schematics and PCB netlist against:
  - Balanced KiCad 10 S-expression structure across all 4 modular schematic sheets
  - AGENTS.md ECAD Rules 1-7 (library purity, local decoupling, <=10 uF unswitched VBUS,
    verbose plain-English net naming, datasheet reference circuits, passive BOM consolidation)
  - firmware/components/owo_core/include/owo_pins.h (100% ESP32-S3 GPIO lock + GPIO35-37 NC)
  - ADR-0011 (V3 rear audio MAX98357A + 3rd TPS2553 + 2x 22 uF + JST SM02B-GHS-TB + SD_MODE protection)
  - ADR-0012 (5-pin Mill-Max 829-22-005 resistive POGO_DOCK_ID, zero Hall sensor, 2x MMBT3904)
  - Espressif DevKitC CP2102N dual-MMBT3904 auto-reset 4-state truth table
  - Native KiCad 10 projects (.kicad_sch/.kicad_pcb/.kicad_pro), 4-sheet PDF, BOM CSV, and SHA-256 sign-off (ADR-0014)
"""

from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import re
import unittest
from typing import Any


REPOSITORY_ROOT = pathlib.Path(__file__).resolve().parents[3]
TERMINAL_DIR = pathlib.Path(__file__).resolve().parent
SCHEMATIC_SHEETS = (
    TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_sch",
    TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet2-MCU.kicad_sch",
    TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet3-Display.kicad_sch",
    TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet4-Audio-RGB.kicad_sch",
)
PCB_PATH = TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pcb"
SYM_LIB_PATH = REPOSITORY_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.kicad_sym"
OWO_PINS_HEADER_PATH = REPOSITORY_ROOT / "firmware" / "components" / "owo_core" / "include" / "owo_pins.h"
REPORT_PATH = TERMINAL_DIR / "schematic-verification-report.md"
KICAD_SIGNOFF_PATH = TERMINAL_DIR / "kicad-signoff.json"

CAPACITOR_MICROFARAD_BY_SYMBOL = {
    "CAPACITOR_0603_15PF": 0.000015,
    "CAPACITOR_0603_27PF": 0.000027,
    "CAPACITOR_0603_100NF": 0.1,
    "CAPACITOR_0603_1UF": 1.0,
    "CAPACITOR_0603_2UF2": 2.2,
    "CAPACITOR_0603_4UF7": 4.7,
    "CAPACITOR_0603_10UF": 10.0,
    "CAPACITOR_0805_22UF": 22.0,
    "CAPACITOR_3528_150UF_POLYMER": 150.0,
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

FORBIDDEN_CRYPTIC_NET_TOKENS = {
    "AMP_EN",
    "PDET",
    "OCS1",
    "OCS2",
    "OCS3",
    "OCS4",
    "LCD_CLK",
    "LCD_CS",
    "P4_SW",
    "SPK_P",
    "SPK_N",
    "RGB_DIN",
    "TP_IO0",
    "DOCK_DET_N",
    "DISPLAY_PMIC_FLYING_CAP_POS",
    "DISPLAY_PMIC_FLYING_CAP_NEG",
}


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


def parse_owo_pins_v3() -> dict[str, int]:
    """Parse active CONFIG_OWO_BOARD_TERMINAL_V3 and shared GPIO macros from owo_pins.h."""
    text = OWO_PINS_HEADER_PATH.read_text(encoding="utf-8")
    in_v3_block = False
    in_shared_block = False
    pins: dict[str, int] = {}
    macro_pattern = re.compile(r"^#define\s+(OWO_PIN_[A-Z0-9_]+)\s+(\d+)\b")

    for line in text.splitlines():
        stripped = line.strip()
        if "CONFIG_OWO_BOARD_TERMINAL_V3" in stripped and stripped.startswith("#else"):
            in_v3_block = True
            continue
        if in_v3_block and stripped.startswith("#endif"):
            in_v3_block = False
            in_shared_block = True
            continue
        if in_shared_block and stripped.startswith("_Static_assert"):
            break
        if in_v3_block or in_shared_block:
            match = macro_pattern.match(stripped)
            if match:
                pins[match.group(1)] = int(match.group(2))
    return pins


def load_library_symbols() -> dict[str, dict[str, Any]]:
    root = _parse_sexpr(SYM_LIB_PATH.read_text(encoding="utf-8"))
    out: dict[str, dict[str, Any]] = {}
    for sym in _children(root, "symbol"):
        name = str(sym[1])
        pr = _props(sym)
        pins_by_num: dict[str, dict[str, str]] = {}
        pins_by_name: dict[str, list[str]] = {}
        for sub in _children(sym, "symbol"):
            for pin in _children(sub, "pin"):
                pn = _child(pin, "name")
                num = _child(pin, "number")
                if pn and num:
                    pnum, pname = str(num[1]), str(pn[1])
                    pins_by_num[pnum] = {"name": pname, "type": str(pin[1])}
                    pins_by_name.setdefault(pname, []).append(pnum)
        out[name] = {"props": pr, "pins_by_num": pins_by_num, "pins_by_name": pins_by_name}
    return out


def load_schematic_parts() -> dict[str, dict[str, str]]:
    parts: dict[str, dict[str, str]] = {}
    for sheet_path in SCHEMATIC_SHEETS:
        root = _parse_sexpr(sheet_path.read_text(encoding="utf-8"))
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


def load_pcb_netlist() -> tuple[dict[tuple[str, str], str], dict[str, set[tuple[str, str]]]]:
    root = _parse_sexpr(PCB_PATH.read_text(encoding="utf-8"))
    pad_net: dict[tuple[str, str], str] = {}
    net_pads: dict[str, set[tuple[str, str]]] = {}
    for fp in _children(root, "footprint"):
        pr = _props(fp)
        ref = pr.get("Reference", "")
        if not ref:
            continue
        for pad in _children(fp, "pad"):
            pad_num = str(pad[1])
            net_node = _child(pad, "net")
            if net_node:
                net_name = str(net_node[2]) if len(net_node) >= 3 else str(net_node[1])
                if net_name and not net_name.startswith("unconnected-"):
                    pad_net[(ref, pad_num)] = net_name
                    net_pads.setdefault(net_name, set()).add((ref, pad_num))
    return pad_net, net_pads


class TestOwOTerminalV3Schematic(unittest.TestCase):
    """Comprehensive verification of the OwO Terminal S1-Audio (V3) 4-sheet KiCad 10 schematic."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.lib_syms = load_library_symbols()
        cls.parts = load_schematic_parts()
        cls.pad_net, cls.net_pads = load_pcb_netlist()

    def _single_part_of_symbol(self, sym_name: str) -> str:
        matches = [name for name, info in self.parts.items() if info["symbol"] == sym_name]
        self.assertEqual(len(matches), 1, f"Expected exactly 1 part of symbol {sym_name}, found {matches}")
        return matches[0]

    def _net_of(self, ref: str, pin_name: str) -> str:
        sym = self.parts[ref]["symbol"]
        nums = self.lib_syms[sym]["pins_by_name"].get(pin_name, [])
        self.assertTrue(nums, f"Pin {pin_name} not found on {ref} ({sym})")
        nets = {self.pad_net[(ref, n)] for n in nums if (ref, n) in self.pad_net}
        self.assertEqual(len(nets), 1, f"Expected 1 net on {ref}.{pin_name} (pads {nums}), got {nets}")
        return next(iter(nets))

    def _has_net(self, ref: str, pin_name: str) -> bool:
        sym = self.parts[ref]["symbol"]
        nums = self.lib_syms[sym]["pins_by_name"].get(pin_name, [])
        return any((ref, n) in self.pad_net for n in nums)

    def test_01_kicad10_four_modular_sheets_and_legacy_eagle_removed(self) -> None:
        for sheet_path in SCHEMATIC_SHEETS:
            self.assertTrue(sheet_path.is_file(), f"Missing KiCad 10 schematic sheet: {sheet_path}")
            root = _parse_sexpr(sheet_path.read_text(encoding="utf-8"))
            self.assertEqual(root[0], "kicad_sch")

        root_sch = _parse_sexpr(SCHEMATIC_SHEETS[0].read_text(encoding="utf-8"))
        sub_sheets = _children(root_sch, "sheet")
        self.assertEqual(len(sub_sheets), 3, "Root schematic must reference 3 child sheets (4 sheets total)")
        self.assertFalse((TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.sch").exists(), "Legacy EAGLE .sch must be removed")
        self.assertFalse((TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.brd").exists(), "Legacy EAGLE .brd must be removed")

    def test_02_100_percent_custom_library_purity(self) -> None:
        for part_name, part in self.parts.items():
            self.assertEqual(
                part["library"],
                "OwO-Custom-Parts",
                f"Part {part_name} references non-project library {part['library']}",
            )
            self.assertIn(
                part["symbol"],
                self.lib_syms,
                f"Part {part_name} uses symbol {part['symbol']} not present in OwO-Custom-Parts.kicad_sym",
            )

    def test_03_nc_pins_strictly_unconnected(self) -> None:
        for (ref, pad_num), net_name in self.pad_net.items():
            self.assertIn(ref, self.parts, f"PCB net {net_name} references unknown part {ref}")
            sym = self.parts[ref]["symbol"]
            pin_meta = self.lib_syms[sym]["pins_by_num"].get(pad_num)
            if pin_meta:
                self.assertNotEqual(
                    pin_meta["type"],
                    "no_connect",
                    f"NC pin {ref}.{pad_num} ({pin_meta['name']}) must never be wired to net {net_name}",
                )

    def test_04_every_power_pin_connected_and_decoupled(self) -> None:
        for part_name, part in self.parts.items():
            sym = part["symbol"]
            if sym.startswith("SUPPLY_"):
                continue
            for pad_num, pin_meta in self.lib_syms[sym]["pins_by_num"].items():
                if pin_meta["type"] == "power_in":
                    self.assertIn(
                        (part_name, pad_num),
                        self.pad_net,
                        f"Power pin {part_name}.{pad_num} ({pin_meta['name']}, {sym}) is unconnected",
                    )

        power_rails = {
            "USB_HOST_5V_VBUS",
            "SYSTEM_3V3",
            "USB_PORT1_5V_VBUS",
            "POGO_DOCK_PORT4_5V_VBUS",
            "DISPLAY_LOGIC_3V3_LDO_OUT",
            "DISPLAY_POSITIVE_3V6_ELVDD",
            "DISPLAY_NEGATIVE_3V6_ELVSS",
            "AUDIO_AMPLIFIER_5V",
        }
        for rail in power_rails:
            capacitors_on_rail = self._capacitors_between(rail, "GND")
            self.assertGreaterEqual(
                len(capacitors_on_rail),
                2,
                f"Power rail {rail} must have local bulk + HF decoupling caps to GND, found {capacitors_on_rail}",
            )

    def test_05_unswitched_usb_vbus_capacitance_strictly_le_10uf(self) -> None:
        capacitors = self._capacitors_between("USB_HOST_5V_VBUS", "GND")
        total_microfarads = sum(
            CAPACITOR_MICROFARAD_BY_SYMBOL[self.parts[cap]["symbol"]] for cap in capacitors
        )
        self.assertGreaterEqual(total_microfarads, 1.0, "USB 2.0 requires >= 1.0 uF on VBUS")
        self.assertLessEqual(
            total_microfarads,
            10.0,
            f"USB 2.0 §7.2.4.1 violation: unswitched USB_HOST_5V_VBUS capacitance is {total_microfarads:.2f} uF (> 10.0 uF)",
        )
        for capacitor_name in capacitors:
            self.assertNotEqual(
                self.parts[capacitor_name]["symbol"],
                "CAPACITOR_0805_22UF",
                f"22 uF capacitor {capacitor_name} must sit behind a soft-start switch or buck, not unswitched VBUS",
            )

    def test_06_esp32_s3_gpios_match_owo_pins_h_and_gpio35_37_strictly_nc(self) -> None:
        esp32_ref = self._single_part_of_symbol("ESP32_S3_WROOM_1_N16R8_MCU")

        for forbidden_pin in ("GPIO35_NC", "GPIO36_NC", "GPIO37_NC", "GPIO3", "GPIO45", "GPIO46"):
            self.assertFalse(
                self._has_net(esp32_ref, forbidden_pin),
                f"Forbidden/strapping ESP32-S3 pin {forbidden_pin} must stay strictly unconnected",
            )

        firmware_pins = parse_owo_pins_v3()
        expected_pin_to_firmware_macro = {
            "GPIO10": ("OWO_PIN_DISP_CS", 10),
            "GPIO12": ("OWO_PIN_DISP_CLK", 12),
            "GPIO11": ("OWO_PIN_DISP_D0", 11),
            "GPIO13": ("OWO_PIN_DISP_D1", 13),
            "GPIO14": ("OWO_PIN_DISP_D2", 14),
            "GPIO9": ("OWO_PIN_DISP_D3", 9),
            "GPIO8": ("OWO_PIN_DISP_RST", 8),
            "GPIO21": ("OWO_PIN_DISP_TE", 21),
            "GPIO17": ("OWO_PIN_DISP_VDD_EN", 17),
            "GPIO18": ("OWO_PIN_DISP_EL_EN", 18),
            "GPIO4": ("OWO_PIN_RGB_DATA", 4),
            "GPIO5": ("OWO_PIN_POGO_DOCK_ID_ADC", 5),
            "GPIO1": ("OWO_PIN_POGO_DOCK_POWER_ENABLE", 1),
            "GPIO2": ("OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N", 2),
            "GPIO6": ("OWO_PIN_USB_HOST_CC1_ADC", 6),
            "GPIO7": ("OWO_PIN_USB_HOST_CC2_ADC", 7),
            "GPIO47": ("OWO_PIN_AUDIO_BCLK", 47),
            "GPIO48": ("OWO_PIN_AUDIO_LRCLK", 48),
            "GPIO15": ("OWO_PIN_AUDIO_DIN", 15),
            "GPIO16": ("OWO_PIN_AUDIO_SD_MODE", 16),
            "GPIO38": ("OWO_PIN_AUDIO_PWR_EN", 38),
            "GPIO19": ("OWO_PIN_USB_DN", 19),
            "GPIO20": ("OWO_PIN_USB_DP", 20),
            "GPIO43_TXD0": ("OWO_PIN_UART0_TX", 43),
            "GPIO44_RXD0": ("OWO_PIN_UART0_RX", 44),
        }
        for sym_pin, (macro_name, expected_gpio) in expected_pin_to_firmware_macro.items():
            self.assertEqual(firmware_pins.get(macro_name), expected_gpio, f"owo_pins.h drift detected for {macro_name}")
            self.assertTrue(
                self._has_net(esp32_ref, sym_pin),
                f"ESP32-S3 pin {sym_pin} ({macro_name}={expected_gpio}) must be connected",
            )

        self.assertEqual(self._net_of(esp32_ref, "GPIO1"), "POGO_DOCK_POWER_ENABLE")
        self.assertEqual(self._net_of(esp32_ref, "GPIO2"), "POGO_DOCK_PORT4_OVERCURRENT_N")

    def test_07_adr0012_5pin_pogo_dock_and_zero_hall_sensor(self) -> None:
        all_syms = [info["symbol"] for info in self.parts.values()]
        for sym in all_syms:
            self.assertNotIn("DRV5032", sym)
            self.assertNotIn("HALL", sym)
        self.assertEqual(
            all_syms.count("ONSEMI_MMBT3904_NPN_TRANSISTOR"),
            2,
            "ADR-0012 mandates exactly 2x MMBT3904LT1G (ESP32 auto-reset only, zero 3rd Hall inverter)",
        )

        pogo_ref = self._single_part_of_symbol("MILL_MAX_829_5PIN_SPRING_POGO_HEADER")
        self.assertEqual(self._net_of(pogo_ref, "5V_VBUS"), "POGO_DOCK_PORT4_5V_VBUS")
        self.assertEqual(self._net_of(pogo_ref, "GND"), "GND")
        self.assertEqual(self._net_of(pogo_ref, "USB_D-"), "POGO_DOCK_CONNECTOR_D_NEGATIVE")
        self.assertEqual(self._net_of(pogo_ref, "USB_D+"), "POGO_DOCK_CONNECTOR_D_POSITIVE")
        raw_id_net = self._net_of(pogo_ref, "DOCK_ID")

        self.assertEqual(self._net_of("U6", "EN"), "POGO_DOCK_POWER_ENABLE")
        self.assertEqual(self._net_of("U6", "FAULT#"), "POGO_DOCK_PORT4_OVERCURRENT_N")
        self.assertEqual(self._net_of("U12", "IO1_A"), "POGO_DOCK_CONNECTOR_D_POSITIVE")
        self.assertEqual(self._net_of("U12", "IO2_A"), "POGO_DOCK_CONNECTOR_D_NEGATIVE")
        self.assertEqual(self._net_of("U12", "IO1_B"), "USB_PORT4_POGO_HUB_D_POSITIVE")
        self.assertEqual(self._net_of("U12", "IO2_B"), "USB_PORT4_POGO_HUB_D_NEGATIVE")

        self.assertTrue(self._has_resistor_between(raw_id_net, "SYSTEM_3V3", "RESISTOR_0603_10K"))
        self.assertTrue(self._has_resistor_between(raw_id_net, "POGO_DOCK_ID_ADC", "RESISTOR_0603_10K"))
        self.assertGreaterEqual(len(self._capacitors_between("POGO_DOCK_ID_ADC", "GND", "CAPACITOR_0603_100NF")), 1)
        self.assertTrue(self._has_resistor_between("POGO_DOCK_POWER_ENABLE", "GND", "RESISTOR_0603_10K"))

    def test_08_adr0011_v3_rear_audio_chain_and_soft_start(self) -> None:
        all_syms = [info["symbol"] for info in self.parts.values()]
        self.assertEqual(all_syms.count("TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH"), 3)
        self.assertEqual(all_syms.count("ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER"), 1)
        self.assertEqual(all_syms.count("JST_SM02B_GHS_TB_SPEAKER_HEADER"), 1)

        audio_150uf = self._capacitors_between("AUDIO_AMPLIFIER_5V", "GND", "CAPACITOR_3528_150UF_POLYMER")
        self.assertEqual(len(audio_150uf), 1, "#193 requires 1x 150 uF 3528-21 polymer tantalum (C46) on AUDIO_AMPLIFIER_5V")
        audio_22uf = self._capacitors_between("AUDIO_AMPLIFIER_5V", "GND", "CAPACITOR_0805_22UF")
        self.assertEqual(len(audio_22uf), 1, "#193 pairs C46 polymer bulk with 1x 22 uF 0805 MLCC (C47) on AUDIO_AMPLIFIER_5V")
        audio_100nf = self._capacitors_between("AUDIO_AMPLIFIER_5V", "GND", "CAPACITOR_0603_100NF")
        self.assertGreaterEqual(len(audio_100nf), 1)

        amp_ref = self._single_part_of_symbol("ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER")
        gain_net = self._net_of(amp_ref, "GAIN_SLOT")
        self.assertTrue(self._has_resistor_between(gain_net, "AUDIO_AMPLIFIER_5V", "RESISTOR_0603_0R"))
        self.assertTrue(self._has_resistor_between("AUDIO_POWER_ENABLE", "GND", "RESISTOR_0603_10K"))

        sd_mode_net = self._net_of(amp_ref, "SD_MODE")
        self.assertTrue(self._has_resistor_between("AUDIO_AMPLIFIER_SD_MODE", sd_mode_net, "RESISTOR_0603_1K0"))
        self.assertTrue(self._has_resistor_between(sd_mode_net, "GND", "RESISTOR_0603_10K"))

    def test_09_datasheet_p0_traps_usb_hub_cp2102n_auto_reset_display_and_rgb(self) -> None:
        hub_ref = self._single_part_of_symbol("MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB")
        self.assertEqual(self._net_of(hub_ref, "TEST"), "GND")
        self.assertTrue(self._has_resistor_between(self._net_of(hub_ref, "RBIAS"), "GND", "RESISTOR_0603_12K"))
        self.assertEqual(len(self._capacitors_between(self._net_of(hub_ref, "CRFILT"), "GND", "CAPACITOR_0603_100NF")), 1)
        self.assertEqual(len(self._capacitors_between(self._net_of(hub_ref, "PLLFILT"), "GND", "CAPACITOR_0603_100NF")), 1)
        for ocs_pin in ("OCS_N1", "OCS_N2", "OCS_N3", "OCS_N4"):
            self.assertTrue(self._has_resistor_between(self._net_of(hub_ref, ocs_pin), "SYSTEM_3V3", "RESISTOR_0603_10K"))
        for strap_pin in ("SDA/NR1", "SCL/CFG0", "HS_IND/CFG1", "SUSP/NR0"):
            self.assertTrue(self._has_resistor_between(self._net_of(hub_ref, strap_pin), "GND", "RESISTOR_0603_100K"))
        self.assertEqual(len(self._capacitors_between(self._net_of(hub_ref, "XTALIN"), "GND", "CAPACITOR_0603_27PF")), 1)
        self.assertEqual(len(self._capacitors_between(self._net_of(hub_ref, "XTALOUT"), "GND", "CAPACITOR_0603_27PF")), 1)

        # CP2102N supply, 49.9k/100k VBUS divider (#101), 4.7 uF bulk cap, 1.0 kOhm RSTb pull-up, UART0 cross-wiring
        cp_ref = self._single_part_of_symbol("SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE")
        self.assertEqual(self._net_of(cp_ref, "VREGIN"), "SYSTEM_3V3")
        self.assertEqual(self._net_of(cp_ref, "VDD"), "SYSTEM_3V3")
        self.assertEqual(self._net_of(cp_ref, "VIO"), "SYSTEM_3V3")
        vbus_node = self._net_of(cp_ref, "VBUS")
        self.assertTrue(self._has_resistor_between(vbus_node, "USB_HOST_5V_VBUS", "RESISTOR_0603_49K9"))
        self.assertTrue(self._has_resistor_between(vbus_node, "GND", "RESISTOR_0603_100K"))
        self.assertTrue(self._has_resistor_between(self._net_of(cp_ref, "RSTb"), "SYSTEM_3V3", "RESISTOR_0603_1K0"))
        self.assertEqual(self.parts["C32"]["symbol"], "CAPACITOR_0603_4UF7")
        self.assertTrue(self._has_resistor_between("ESP32_UART0_TX_MCU", self._net_of(cp_ref, "RXD"), "RESISTOR_0603_1K0"))
        self.assertTrue(self._has_resistor_between(self._net_of(cp_ref, "TXD"), "ESP32_UART0_RX_MCU", "RESISTOR_0603_1K0"))

        # Espressif DevKitC Q1/Q2 auto-reset 4-state esptool truth table
        dtr_n = self._net_of(cp_ref, "DTR")
        rts_n = self._net_of(cp_ref, "RTS")
        self.assertEqual(self._net_of("Q1", "C"), "ESP32_CHIP_ENABLE_EN")
        self.assertEqual(self._net_of("Q1", "E"), rts_n)
        self.assertTrue(self._has_resistor_between(dtr_n, self._net_of("Q1", "B"), "RESISTOR_0603_10K"))
        self.assertEqual(self._net_of("Q2", "C"), "ESP32_BOOT_MODE_GPIO0")
        self.assertEqual(self._net_of("Q2", "E"), dtr_n)
        self.assertTrue(self._has_resistor_between(rts_n, self._net_of("Q2", "B"), "RESISTOR_0603_10K"))

        for dtr_asserted, rts_asserted, expected_en_low, expected_io0_low in [
            (False, False, False, False),
            (True, True, False, False),
            (False, True, True, False),
            (True, False, False, True),
        ]:
            dtr_level = 0 if dtr_asserted else 1
            rts_level = 0 if rts_asserted else 1
            self.assertEqual(dtr_level == 1 and rts_level == 0, expected_en_low)
            self.assertEqual(rts_level == 1 and dtr_level == 0, expected_io0_low)

        # Buck TPS562201 (feedback on SYSTEM_3V3_BUCK_OUT upstream of 0R jumper R59) & Bipolar LM27762 dividers
        self.assertTrue(self._has_resistor_between("SYSTEM_3V3_BUCK_OUT", "SYSTEM_BUCK_FEEDBACK_NODE", "RESISTOR_0603_33K"))
        self.assertTrue(self._has_resistor_between("SYSTEM_3V3_BUCK_OUT", "SYSTEM_3V3", "RESISTOR_0603_0R"))
        self.assertTrue(self._has_resistor_between("DISPLAY_LOGIC_3V3_LDO_OUT", "DISPLAY_LOGIC_3V3", "RESISTOR_0603_0R"))
        self.assertTrue(self._has_resistor_between("AUDIO_5V_SWITCH_OUT", "AUDIO_AMPLIFIER_5V", "RESISTOR_0603_0R"))
        self.assertTrue(self._has_resistor_between("SYSTEM_BUCK_FEEDBACK_NODE", "GND", "RESISTOR_0603_10K"))
        self.assertTrue(self._has_resistor_between("DISPLAY_POSITIVE_3V6_ELVDD", "DISPLAY_PMIC_POSITIVE_FEEDBACK", "RESISTOR_0603_200K"))
        self.assertTrue(self._has_resistor_between("DISPLAY_PMIC_POSITIVE_FEEDBACK", "GND", "RESISTOR_0603_100K"))
        self.assertTrue(self._has_resistor_between("DISPLAY_NEGATIVE_3V6_ELVSS", "DISPLAY_PMIC_NEGATIVE_FEEDBACK", "RESISTOR_0603_200K"))
        self.assertTrue(self._has_resistor_between("DISPLAY_PMIC_NEGATIVE_FEEDBACK", "GND", "RESISTOR_0603_100K"))

        # Display FH35C: IM0 -> GND, IM1 -> 10k pull-up, RESX -> 10k pull-up
        zif_ref = self._single_part_of_symbol("HIROSE_FH35C_45PIN_DISPLAY_ZIF")
        self.assertEqual(self._net_of(zif_ref, "IM0"), "GND")
        self.assertTrue(self._has_resistor_between(self._net_of(zif_ref, "IM1"), "DISPLAY_LOGIC_3V3", "RESISTOR_0603_10K"))
        self.assertTrue(self._has_resistor_between(self._net_of(zif_ref, "RESX"), "DISPLAY_LOGIC_3V3", "RESISTOR_0603_10K"))

        all_syms = [info["symbol"] for info in self.parts.values()]
        self.assertEqual(all_syms.count("OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED"), 6)
        self.assertEqual(all_syms.count("TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER"), 1)
        self.assertEqual(all_syms.count("OPTICAL_FIDUCIAL_MARK_1MM"), 7)

    def test_10_consolidated_passive_bom_and_no_dangling_nets_or_cryptic_names(self) -> None:
        for part_name, part in self.parts.items():
            sym = part["symbol"]
            if sym.startswith("RESISTOR_"):
                self.assertIn(sym, CONSOLIDATED_RESISTOR_SYMBOLS, f"Non-consolidated resistor {part_name}: {sym}")
            if sym.startswith("CAPACITOR_"):
                self.assertIn(sym, CAPACITOR_MICROFARAD_BY_SYMBOL, f"Non-consolidated capacitor {part_name}: {sym}")

        for net_name, pads in self.net_pads.items():
            self.assertGreaterEqual(len(pads), 2, f"Single-pin dangling net detected: {net_name} -> {pads}")
            self.assertNotIn(net_name, FORBIDDEN_CRYPTIC_NET_TOKENS, f"Cryptic net name violates Rule 5: {net_name}")

    def test_11_verification_report_and_kicad10_exports_present(self) -> None:
        self.assertTrue(REPORT_PATH.exists(), f"Missing verification report: {REPORT_PATH}")
        report_text = REPORT_PATH.read_text(encoding="utf-8")
        self.assertIn("OwO-Terminal-S1-Audio-V3", report_text)
        self.assertIn("`9.00 µF` nominal", report_text)
        self.assertIn("ADR-0012", report_text)

        for extension in ("fsch", "fbrd", "fprj", "sch", "brd"):
            self.assertFalse(
                (TERMINAL_DIR / f"OwO-Terminal-S1-Audio-V3.{extension}").exists(),
                f"Legacy Autodesk archive OwO-Terminal-S1-Audio-V3.{extension} must be decommissioned (ADR-0014)",
            )
        self.assertFalse((TERMINAL_DIR / "fusion-signoff.json").exists(), "Legacy fusion-signoff.json must be removed")

        pdf_path = TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.pdf"
        self.assertTrue(pdf_path.exists(), f"Missing schematic PDF: {pdf_path}")
        pdf_pages = re.findall(rb"/Type\s*/Page\b", pdf_path.read_bytes())
        self.assertEqual(len(pdf_pages), 4, f"Expected 4 pages in schematic PDF, found {len(pdf_pages)}")

        non_component_prefixes = (
            "SUPPLY_",
            "BENCH_RECOVERY_TEST_PAD_",
            "TEST_PAD_",
            "MOUNTING_HOLE_",
            "OPTICAL_FIDUCIAL_",
        )
        expected_bom_refs = {
            part_name
            for part_name, part in self.parts.items()
            if not part["symbol"].startswith(non_component_prefixes)
        }

        self.assertFalse(
            (TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-bom.csv").exists(),
            "Stale root OwO-Terminal-S1-Audio-V3-bom.csv must be removed (#189)",
        )
        self.assertFalse(
            (TERMINAL_DIR / "pcbway").exists(),
            "Legacy superseded hardware/ecad/owo-terminal/pcbway/ must be removed (#189)",
        )

        bom_path = TERMINAL_DIR / "pcbway-kicad10" / "01-pcb-pcba" / "owo-terminal-v3-kicad10-BOM.csv"
        self.assertTrue(bom_path.exists(), f"Missing KiCad 10 BOM CSV: {bom_path}")
        actual_bom_refs: set[str] = set()
        with bom_path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                refdes_set = {token.strip() for token in row["Designator"].split(",") if token.strip()}
                for ref in refdes_set:
                    self.assertFalse(
                        re.match(r"^(?:TP|H|FID)\d+$", ref),
                        f"PCB feature {ref} must not appear in PCBWay BOM (#189)",
                    )
                if "J3" in refdes_set:
                    self.assertEqual(int(row["Qty"]), 0, "J3 Mill-Max 829 must have Qty=0 in PCBWay BOM (#189)")
                    self.assertEqual(row["Type"].strip(), "DNP", "J3 Mill-Max 829 must have Type=DNP (#189)")
                else:
                    self.assertEqual(int(row["Qty"]), len(refdes_set))
                self.assertTrue(row["Description"].strip(), f"Blank Description on BOM row {row['Designator']}")
                actual_bom_refs.update(refdes_set)
        self.assertEqual(actual_bom_refs, expected_bom_refs)

        sch_txt = (TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_sch").read_text(encoding="utf-8")
        j3_match = re.search(
            r"\(symbol\s+\(lib_id \"OwO-Custom-Parts:MILL_MAX_829_5PIN_SPRING_POGO_HEADER\"\)[\s\S]*?\(property \"Reference\" \"J3\"",
            sch_txt,
        )
        self.assertIsNotNone(j3_match, "J3 symbol block not found in OwO-Terminal-S1-Audio-V3.kicad_sch")
        self.assertIn("(dnp yes)", j3_match.group(0), "J3 must have (dnp yes) in OwO-Terminal-S1-Audio-V3.kicad_sch (#189)")

        self.assertTrue(KICAD_SIGNOFF_PATH.exists(), f"Missing KiCad 10 sign-off manifest: {KICAD_SIGNOFF_PATH}")
        signoff = json.loads(KICAD_SIGNOFF_PATH.read_text(encoding="utf-8"))
        self.assertEqual(signoff["erc_errors"], 0)
        self.assertEqual(signoff["drc_errors"], 0)
        self.assertEqual(signoff["drc_unconnected_items"], 0)
        for kicad_name in (
            "OwO-Terminal-S1-Audio-V3.kicad_sch",
            "OwO-Terminal-S1-Audio-V3.kicad_pcb",
            "OwO-Terminal-S1-Audio-V3.kicad_pro",
        ):
            kp = TERMINAL_DIR / kicad_name
            self.assertTrue(kp.exists(), f"Missing native KiCad 10 file: {kp}")
            self.assertEqual(signoff["sha256"][kicad_name], hashlib.sha256(kp.read_bytes()).hexdigest())

    def _capacitors_between(
        self, net_a: str, net_b: str, symbol_filter: str | None = None
    ) -> list[str]:
        found: list[str] = []
        for part_name, part in self.parts.items():
            sym = part["symbol"]
            if not sym.startswith("CAPACITOR_"):
                continue
            if symbol_filter is not None and sym != symbol_filter:
                continue
            net_one = self.pad_net.get((part_name, "1"))
            net_two = self.pad_net.get((part_name, "2"))
            if {net_one, net_two} == {net_a, net_b}:
                found.append(part_name)
        return sorted(found)

    def _has_resistor_between(self, net_a: str, net_b: str, symbol: str) -> bool:
        for part_name, part in self.parts.items():
            if part["symbol"] != symbol:
                continue
            net_one = self.pad_net.get((part_name, "1"))
            net_two = self.pad_net.get((part_name, "2"))
            if {net_one, net_two} == {net_a, net_b}:
                return True
        return False


if __name__ == "__main__":
    unittest.main(verbosity=2)
