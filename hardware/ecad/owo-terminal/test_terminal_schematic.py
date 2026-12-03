"""Automated electrical, BOM, pinout, geometry, and Fusion-export verification suite for OwO Terminal S1-Audio (V3).

Validates hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.sch and live Fusion exports against:
  - EAGLE 9.6.2 XML well-formedness (xmllint --noout)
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
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from generate_terminal_schematic import CAPACITOR_MICROFARAD_BY_DEVICESET, rotate_xy


REPOSITORY_ROOT = pathlib.Path(__file__).resolve().parents[3]
SCHEMATIC_PATH = pathlib.Path(__file__).resolve().parent / "OwO-Terminal-S1-Audio-V3.sch"
LIBRARY_PATH = REPOSITORY_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.lbr"
OWO_PINS_HEADER_PATH = REPOSITORY_ROOT / "firmware" / "components" / "owo_core" / "include" / "owo_pins.h"
REPORT_PATH = pathlib.Path(__file__).resolve().parent / "schematic-verification-report.md"
KICAD_SIGNOFF_PATH = pathlib.Path(__file__).resolve().parent / "kicad-signoff.json"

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


def load_schematic_model() -> tuple[ET.Element, dict[str, ET.Element], dict[str, list[tuple[str, str]]]]:
    """Parse schematic XML into root, parts-by-name, and merged net->[(part, pin)] map."""
    tree = ET.parse(SCHEMATIC_PATH)
    root = tree.getroot()
    parts = {part.attrib["name"]: part for part in root.findall("./drawing/schematic/parts/part")}

    nets: dict[str, list[tuple[str, str]]] = {}
    for sheet in root.findall("./drawing/schematic/sheets/sheet"):
        for net in sheet.findall("./nets/net"):
            connections = nets.setdefault(net.attrib["name"], [])
            for segment in net.findall("./segment"):
                for pinref in segment.findall("./pinref"):
                    connections.append((pinref.attrib["part"], pinref.attrib["pin"]))
    return root, parts, nets


def pin_to_net_map(nets: dict[str, list[tuple[str, str]]]) -> dict[tuple[str, str], str]:
    """Invert net map to (part, pin) -> net_name, failing loudly on double-wired pins."""
    mapping: dict[tuple[str, str], str] = {}
    for net_name, connections in nets.items():
        for part_name, pin_name in connections:
            key = (part_name, pin_name)
            if key in mapping and mapping[key] != net_name:
                raise AssertionError(
                    f"Pin {part_name}.{pin_name} is wired to two distinct nets: {mapping[key]} and {net_name}"
                )
            mapping[key] = net_name
    return mapping


def load_library_symbols() -> dict[str, dict[str, dict[str, str]]]:
    """Load symbol pin metadata from OwO-Custom-Parts.lbr keyed by deviceset name."""
    root = ET.parse(LIBRARY_PATH).getroot()
    symbols: dict[str, dict[str, dict[str, str]]] = {}
    for symbol in root.findall("./drawing/library/symbols/symbol"):
        symbols[symbol.attrib["name"]] = {pin.attrib["name"]: dict(pin.attrib) for pin in symbol.findall("./pin")}

    deviceset_pins: dict[str, dict[str, dict[str, str]]] = {}
    for deviceset in root.findall("./drawing/library/devicesets/deviceset"):
        gate = deviceset.find("./gates/gate")
        if gate is not None:
            deviceset_pins[deviceset.attrib["name"]] = symbols[gate.attrib["symbol"]]
    return deviceset_pins


class TestOwOTerminalV3Schematic(unittest.TestCase):
    """Comprehensive verification of the OwO Terminal S1-Audio (V3) 4-sheet schematic."""

    @classmethod
    def setUpClass(cls) -> None:
        if not SCHEMATIC_PATH.exists():
            raise AssertionError(f"Schematic file does not exist: {SCHEMATIC_PATH}")
        cls.root, cls.parts, cls.nets = load_schematic_model()
        cls.pin_net = pin_to_net_map(cls.nets)
        cls.library_deviceset_pins = load_library_symbols()

    def _single_part_of_deviceset(self, deviceset: str) -> str:
        matches = [name for name, element in self.parts.items() if element.attrib["deviceset"] == deviceset]
        self.assertEqual(len(matches), 1, f"Expected exactly 1 part of deviceset {deviceset}, found {matches}")
        return matches[0]

    def test_01_xmllint_well_formed_and_four_modular_sheets(self) -> None:
        result = subprocess.run(
            ["xmllint", "--noout", str(SCHEMATIC_PATH)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, f"xmllint failed: {result.stderr}")

        sheets = self.root.findall("./drawing/schematic/sheets/sheet")
        self.assertEqual(len(sheets), 4, "Schematic must contain exactly 4 modular sheets")
        descriptions = [sheet.findtext("description", "") for sheet in sheets]
        expected_tokens = [
            "POWER_USB_HUB_AND_DOCK_IO",
            "ESP32_S3_MCU_AND_USB_UART_BRIDGE",
            "AMOLED_DISPLAY_AND_POWER_RAILS",
            "REAR_AUDIO_AND_AMBIENT_RGB",
        ]
        for expected, actual in zip(expected_tokens, descriptions):
            self.assertIn(expected, actual)

    def test_02_100_percent_custom_library_purity(self) -> None:
        libraries = self.root.findall("./drawing/schematic/libraries/library")
        self.assertEqual(len(libraries), 1)
        self.assertEqual(libraries[0].attrib["name"], "OwO-Custom-Parts")

        for part_name, part in self.parts.items():
            self.assertEqual(
                part.attrib.get("library"),
                "OwO-Custom-Parts",
                f"Part {part_name} references non-project library {part.attrib.get('library')}",
            )
            deviceset = part.attrib["deviceset"]
            self.assertIn(
                deviceset,
                self.library_deviceset_pins,
                f"Part {part_name} uses deviceset {deviceset} not present in OwO-Custom-Parts.lbr",
            )

    def test_03_all_pinrefs_exist_in_library_and_have_valid_segments(self) -> None:
        for net_name, connections in self.nets.items():
            for part_name, pin_name in connections:
                self.assertIn(part_name, self.parts, f"Net {net_name} references unknown part {part_name}")
                deviceset = self.parts[part_name].attrib["deviceset"]
                self.assertIn(
                    pin_name,
                    self.library_deviceset_pins[deviceset],
                    f"Net {net_name} references unknown pin {pin_name} on {part_name} ({deviceset})",
                )
                direction = self.library_deviceset_pins[deviceset][pin_name].get("direction", "io")
                self.assertNotEqual(
                    direction,
                    "nc",
                    f"NC pin {part_name}.{pin_name} must never be wired to net {net_name}",
                )

    def test_04_every_power_pin_connected_and_decoupled(self) -> None:
        for part_name, part in self.parts.items():
            deviceset = part.attrib["deviceset"]
            if deviceset.startswith("SUPPLY_"):
                continue
            for pin_name, pin_meta in self.library_deviceset_pins[deviceset].items():
                if pin_meta.get("direction") == "pwr":
                    self.assertIn(
                        (part_name, pin_name),
                        self.pin_net,
                        f"Power pin {part_name}.{pin_name} ({deviceset}) is unconnected",
                    )

        power_rails = {
            "USB_HOST_5V_VBUS",
            "SYSTEM_3V3",
            "USB_PORT1_5V_VBUS",
            "POGO_DOCK_PORT4_5V_VBUS",
            "DISPLAY_LOGIC_3V3",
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
            CAPACITOR_MICROFARAD_BY_DEVICESET[self.parts[cap].attrib["deviceset"]] for cap in capacitors
        )
        self.assertGreaterEqual(total_microfarads, 1.0, "USB 2.0 requires >= 1.0 uF on VBUS")
        self.assertLessEqual(
            total_microfarads,
            10.0,
            f"USB 2.0 §7.2.4.1 violation: unswitched USB_HOST_5V_VBUS capacitance is {total_microfarads:.2f} uF (> 10.0 uF)",
        )
        for capacitor_name in capacitors:
            self.assertNotEqual(
                self.parts[capacitor_name].attrib["deviceset"],
                "CAPACITOR_0805_22UF",
                f"22 uF capacitor {capacitor_name} must sit behind a soft-start switch or buck, not unswitched VBUS",
            )

    def test_06_esp32_s3_gpios_match_owo_pins_h_and_gpio35_37_strictly_nc(self) -> None:
        esp32_refdes = self._single_part_of_deviceset("ESP32_S3_WROOM_1_N16R8_MCU")

        for forbidden_pin in [
            "DO_NOT_CONNECT_OCTAL_PSRAM_IO35",
            "DO_NOT_CONNECT_OCTAL_PSRAM_IO36",
            "DO_NOT_CONNECT_OCTAL_PSRAM_IO37",
            "GPIO3_STRAPPING_JTAG",
            "GPIO45_STRAPPING_VDD_SPI",
            "GPIO46_STRAPPING_BOOT_LOG",
        ]:
            self.assertNotIn(
                (esp32_refdes, forbidden_pin),
                self.pin_net,
                f"Forbidden/strapping ESP32-S3 pin {forbidden_pin} must stay strictly unconnected",
            )

        firmware_pins = parse_owo_pins_v3()
        expected_pin_to_firmware_macro = {
            "GPIO10_DISPLAY_QSPI_CHIP_SELECT_N": ("OWO_PIN_DISP_CS", 10),
            "GPIO12_DISPLAY_QSPI_CLOCK": ("OWO_PIN_DISP_CLK", 12),
            "GPIO11_DISPLAY_QSPI_DATA0": ("OWO_PIN_DISP_D0", 11),
            "GPIO13_DISPLAY_QSPI_DATA1": ("OWO_PIN_DISP_D1", 13),
            "GPIO14_DISPLAY_QSPI_DATA2": ("OWO_PIN_DISP_D2", 14),
            "GPIO9_DISPLAY_QSPI_DATA3": ("OWO_PIN_DISP_D3", 9),
            "GPIO8_DISPLAY_RESET_N": ("OWO_PIN_DISP_RST", 8),
            "GPIO21_DISPLAY_TEARING_EFFECT": ("OWO_PIN_DISP_TE", 21),
            "GPIO17_DISPLAY_VDD_ENABLE": ("OWO_PIN_DISP_VDD_EN", 17),
            "GPIO18_DISPLAY_EL_ENABLE": ("OWO_PIN_DISP_EL_EN", 18),
            "GPIO4_AMBIENT_RGB_DATA": ("OWO_PIN_RGB_DATA", 4),
            "GPIO5_POGO_DOCK_ID_ADC_SENSE": ("OWO_PIN_POGO_DOCK_ID_ADC", 5),
            "GPIO1_SPARE": ("OWO_PIN_POGO_DOCK_POWER_ENABLE", 1),
            "GPIO2_SPARE": ("OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N", 2),
            "GPIO6_AUDIO_I2S_BCLK": ("OWO_PIN_AUDIO_BCLK", 6),
            "GPIO7_AUDIO_I2S_LRCLK": ("OWO_PIN_AUDIO_LRCLK", 7),
            "GPIO15_AUDIO_I2S_DIN": ("OWO_PIN_AUDIO_DIN", 15),
            "GPIO16_AUDIO_AMP_SD_MODE": ("OWO_PIN_AUDIO_SD_MODE", 16),
            "GPIO38_AUDIO_POWER_ENABLE": ("OWO_PIN_AUDIO_PWR_EN", 38),
            "GPIO19_NATIVE_USB_D_NEGATIVE": ("OWO_PIN_USB_DN", 19),
            "GPIO20_NATIVE_USB_D_POSITIVE": ("OWO_PIN_USB_DP", 20),
            "GPIO43_UART0_TRANSMIT_TXD0": ("OWO_PIN_UART0_TX", 43),
            "GPIO44_UART0_RECEIVE_RXD0": ("OWO_PIN_UART0_RX", 44),
        }
        for symbol_pin, (macro_name, expected_gpio) in expected_pin_to_firmware_macro.items():
            self.assertEqual(firmware_pins.get(macro_name), expected_gpio, f"owo_pins.h drift detected for {macro_name}")
            self.assertIn(
                (esp32_refdes, symbol_pin),
                self.pin_net,
                f"ESP32-S3 pin {symbol_pin} ({macro_name}={expected_gpio}) must be connected in schematic",
            )

        self.assertEqual(
            self.pin_net.get((esp32_refdes, "GPIO1_SPARE")),
            "POGO_DOCK_POWER_ENABLE",
            "ADR-0012 POGO_DOCK_POWER_ENABLE must be driven by ESP32-S3 GPIO1_SPARE",
        )
        self.assertEqual(
            self.pin_net.get((esp32_refdes, "GPIO2_SPARE")),
            "POGO_DOCK_PORT4_OVERCURRENT_N",
            "Port 4 TPS2553 active-LOW overcurrent fault must be monitored by ESP32-S3 GPIO2_SPARE",
        )

    def test_07_adr0012_5pin_pogo_dock_and_zero_hall_sensor(self) -> None:
        all_devicesets = [element.attrib["deviceset"] for element in self.parts.values()]
        for deviceset in all_devicesets:
            self.assertNotIn("DRV5032", deviceset)
            self.assertNotIn("HALL", deviceset)
        self.assertEqual(
            all_devicesets.count("ONSEMI_MMBT3904_NPN_TRANSISTOR"),
            2,
            "ADR-0012 mandates exactly 2x MMBT3904LT1G (ESP32 auto-reset only, zero 3rd Hall inverter)",
        )

        pogo_refdes = self._single_part_of_deviceset("MILL_MAX_829_5PIN_SPRING_POGO_HEADER")
        self.assertEqual(self.pin_net[(pogo_refdes, "PIN1_POWER_5V_VBUS")], "POGO_DOCK_PORT4_5V_VBUS")
        self.assertEqual(self.pin_net[(pogo_refdes, "PIN4_GROUND")], "GND")
        self.assertEqual(self.pin_net[(pogo_refdes, "PIN2_USB_D_MINUS")], "POGO_DOCK_CONNECTOR_D_NEGATIVE")
        self.assertEqual(self.pin_net[(pogo_refdes, "PIN3_USB_D_PLUS")], "POGO_DOCK_CONNECTOR_D_POSITIVE")
        raw_id_net = self.pin_net[(pogo_refdes, "PIN5_POGO_DOCK_ID")]

        # Verify Port 4 TPS2553 enable & USBLC6 ESD pass-through to USB2514B Port 4
        self.assertEqual(self.pin_net[("U6", "ENABLE_ACTIVE_HIGH")], "POGO_DOCK_POWER_ENABLE")
        self.assertEqual(self.pin_net[("U6", "OVERCURRENT_FAULT_N")], "POGO_DOCK_PORT4_OVERCURRENT_N")
        self.assertEqual(self.pin_net[("U12", "DATA_LINE_1_CONNECTOR_SIDE")], "POGO_DOCK_CONNECTOR_D_POSITIVE")
        self.assertEqual(self.pin_net[("U12", "DATA_LINE_2_CONNECTOR_SIDE")], "POGO_DOCK_CONNECTOR_D_NEGATIVE")
        self.assertEqual(self.pin_net[("U12", "DATA_LINE_1_CONTROLLER_SIDE")], "USB_PORT4_POGO_HUB_D_POSITIVE")
        self.assertEqual(self.pin_net[("U12", "DATA_LINE_2_CONTROLLER_SIDE")], "USB_PORT4_POGO_HUB_D_NEGATIVE")

        self.assertTrue(
            self._has_resistor_between(raw_id_net, "SYSTEM_3V3", "RESISTOR_0603_10K"),
            "ADR-0012 requires 10 kOhm pull-up from Pin 5 POGO_DOCK_ID to SYSTEM_3V3",
        )
        self.assertTrue(
            self._has_resistor_between(raw_id_net, "POGO_DOCK_ID_ADC", "RESISTOR_0603_10K"),
            "ADR-0012 requires 10 kOhm series resistor from Pin 5 POGO_DOCK_ID to POGO_DOCK_ID_ADC",
        )
        self.assertGreaterEqual(
            len(self._capacitors_between("POGO_DOCK_ID_ADC", "GND", "CAPACITOR_0603_100NF")),
            1,
            "ADR-0012 requires 100 nF RC filter cap on POGO_DOCK_ID_ADC to GND",
        )
        self.assertTrue(
            self._has_resistor_between("POGO_DOCK_POWER_ENABLE", "GND", "RESISTOR_0603_10K"),
            "ADR-0012 requires 10 kOhm pull-down on POGO_DOCK_POWER_ENABLE to guarantee 0.00 V at reset",
        )

    def test_08_adr0011_v3_rear_audio_chain_and_soft_start(self) -> None:
        all_devicesets = [element.attrib["deviceset"] for element in self.parts.values()]
        self.assertEqual(all_devicesets.count("TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH"), 3)
        self.assertEqual(all_devicesets.count("ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER"), 1)
        self.assertEqual(all_devicesets.count("JST_SM02B_GHS_TB_SPEAKER_HEADER"), 1)

        audio_22uf = self._capacitors_between("AUDIO_AMPLIFIER_5V", "GND", "CAPACITOR_0805_22UF")
        self.assertEqual(len(audio_22uf), 2, "ADR-0011 requires 2x 22 uF 0805 MLCCs on AUDIO_AMPLIFIER_5V")
        audio_100nf = self._capacitors_between("AUDIO_AMPLIFIER_5V", "GND", "CAPACITOR_0603_100NF")
        self.assertGreaterEqual(len(audio_100nf), 1)

        amplifier_refdes = self._single_part_of_deviceset("ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER")
        gain_net = self.pin_net[(amplifier_refdes, "GAIN_AND_TDM_SLOT_SELECT")]
        self.assertTrue(
            self._has_resistor_between(gain_net, "AUDIO_AMPLIFIER_5V", "RESISTOR_0603_0R"),
            "MAX98357A GAIN must strap via 0 Ohm resistor to AUDIO_AMPLIFIER_5V for 6 dB gain",
        )
        self.assertTrue(
            self._has_resistor_between("AUDIO_POWER_ENABLE", "GND", "RESISTOR_0603_10K"),
            "AUDIO_POWER_ENABLE requires 10 kOhm pull-down to GND",
        )
        # Series 1.0 kOhm protects SD_MODE (VDD+0.3V abs-max) when U14 audio rail is off + 10 kOhm boot-mute PD.
        sd_mode_pin_net = self.pin_net[(amplifier_refdes, "SHUTDOWN_AND_CHANNEL_SD_MODE")]
        self.assertTrue(
            self._has_resistor_between("AUDIO_AMPLIFIER_SD_MODE", sd_mode_pin_net, "RESISTOR_0603_1K0"),
            "MAX98357A SD_MODE requires 1.0 kOhm series protection resistor from ESP32-S3 GPIO16",
        )
        self.assertTrue(
            self._has_resistor_between(sd_mode_pin_net, "GND", "RESISTOR_0603_10K"),
            "MAX98357A SD_MODE pin requires 10 kOhm pull-down to GND for boot mute",
        )

    def test_09_datasheet_p0_traps_usb_hub_cp2102n_auto_reset_display_and_rgb(self) -> None:
        hub_refdes = self._single_part_of_deviceset("MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB")
        self.assertEqual(self.pin_net[(hub_refdes, "FACTORY_TEST_TIE_TO_GROUND")], "GND")
        self.assertTrue(
            self._has_resistor_between(self.pin_net[(hub_refdes, "TRANSCEIVER_BIAS_RESISTOR_RBIAS")], "GND", "RESISTOR_0603_12K")
        )
        # DS00001692E Table 3-2: CRFILT and PLLFILT max capacitance is 0.1 uF (CAPACITOR_0603_100NF).
        self.assertEqual(
            len(self._capacitors_between(self.pin_net[(hub_refdes, "CORE_REGULATOR_FILTER_CRFILT")], "GND", "CAPACITOR_0603_100NF")),
            1,
            "USB2514B CRFILT must use 0.1 uF (<=0.1 uF datasheet max)",
        )
        self.assertEqual(
            len(self._capacitors_between(self.pin_net[(hub_refdes, "PLL_REGULATOR_FILTER_PLLFILT")], "GND", "CAPACITOR_0603_100NF")),
            1,
            "USB2514B PLLFILT must use 0.1 uF (<=0.1 uF datasheet max)",
        )
        for ocs_pin in [
            "PORT1_OVERCURRENT_SENSE_OCS_N1",
            "PORT2_OVERCURRENT_SENSE_OCS_N2",
            "PORT3_OVERCURRENT_SENSE_OCS_N3",
            "PORT4_OVERCURRENT_SENSE_OCS_N4",
        ]:
            self.assertTrue(
                self._has_resistor_between(self.pin_net[(hub_refdes, ocs_pin)], "SYSTEM_3V3", "RESISTOR_0603_10K"),
                f"USB2514B {ocs_pin} must have 10 kOhm pull-up to SYSTEM_3V3",
            )
        for strap_pin in [
            "STRAP_SDA_NON_REMOVABLE_1",
            "STRAP_SCL_CONFIG_SELECT_0",
            "STRAP_HS_IND_CONFIG_SELECT_1",
            "STRAP_SUSP_IND_NON_REMOVABLE_0",
        ]:
            self.assertTrue(
                self._has_resistor_between(self.pin_net[(hub_refdes, strap_pin)], "GND", "RESISTOR_0603_100K"),
                f"USB2514B {strap_pin} must strap LOW via 100 kOhm to GND",
            )
        self.assertEqual(
            len(self._capacitors_between(self.pin_net[(hub_refdes, "CRYSTAL_24MHZ_INPUT_XTALIN")], "GND", "CAPACITOR_0603_27PF")),
            1,
        )
        self.assertEqual(
            len(self._capacitors_between(self.pin_net[(hub_refdes, "CRYSTAL_24MHZ_OUTPUT_XTALOUT")], "GND", "CAPACITOR_0603_27PF")),
            1,
        )

        # CP2102N supply, 33k/49.9k VBUS divider, 4.7 uF bulk cap, 1.0 kOhm RSTb pull-up, UART0 cross-wiring
        cp2102n_refdes = self._single_part_of_deviceset("SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE")
        self.assertEqual(self.pin_net[(cp2102n_refdes, "REGULATOR_INPUT_VREGIN")], "SYSTEM_3V3")
        self.assertEqual(self.pin_net[(cp2102n_refdes, "DIGITAL_SUPPLY_VDD")], "SYSTEM_3V3")
        self.assertEqual(self.pin_net[(cp2102n_refdes, "IO_SUPPLY_VIO")], "SYSTEM_3V3")
        vbus_node = self.pin_net[(cp2102n_refdes, "USB_VBUS_SENSE_DIVIDER_INPUT")]
        self.assertTrue(self._has_resistor_between(vbus_node, "USB_HOST_5V_VBUS", "RESISTOR_0603_33K"))
        self.assertTrue(self._has_resistor_between(vbus_node, "GND", "RESISTOR_0603_49K9"))
        self.assertTrue(
            self._has_resistor_between(self.pin_net[(cp2102n_refdes, "RESET_ACTIVE_LOW_RSTB")], "SYSTEM_3V3", "RESISTOR_0603_1K0"),
            "CP2102N RSTb should use datasheet-recommended 1.0 kOhm pull-up to SYSTEM_3V3",
        )
        self.assertEqual(self.parts["C32"].attrib["deviceset"], "CAPACITOR_0603_4UF7")
        self.assertTrue(
            self._has_resistor_between("ESP32_UART0_TX_MCU", self.pin_net[(cp2102n_refdes, "UART_RECEIVE_RXD")], "RESISTOR_0603_1K0")
        )
        self.assertTrue(
            self._has_resistor_between(self.pin_net[(cp2102n_refdes, "UART_TRANSMIT_TXD")], "ESP32_UART0_RX_MCU", "RESISTOR_0603_1K0")
        )

        # Espressif DevKitC Q1/Q2 auto-reset 4-state esptool truth table (active-LOW CP2102N DTR_N and RTS_N)
        dtr_n = self.pin_net[(cp2102n_refdes, "UART_DATA_TERMINAL_READY_DTR")]
        rts_n = self.pin_net[(cp2102n_refdes, "UART_REQUEST_TO_SEND_RTS")]
        self.assertEqual(self.pin_net[("Q1", "COLLECTOR")], "ESP32_CHIP_ENABLE_EN")
        self.assertEqual(self.pin_net[("Q1", "EMITTER")], rts_n)
        self.assertTrue(self._has_resistor_between(dtr_n, self.pin_net[("Q1", "BASE")], "RESISTOR_0603_10K"))
        self.assertEqual(self.pin_net[("Q2", "COLLECTOR")], "ESP32_BOOT_MODE_GPIO0")
        self.assertEqual(self.pin_net[("Q2", "EMITTER")], dtr_n)
        self.assertTrue(self._has_resistor_between(rts_n, self.pin_net[("Q2", "BASE")], "RESISTOR_0603_10K"))

        # Verify simulated NPN truth table for all 4 (DTR, RTS) logical states (True => pin LOW)
        for dtr_asserted, rts_asserted, expected_en_low, expected_io0_low in [
            (False, False, False, False),
            (True, True, False, False),
            (False, True, True, False),
            (True, False, False, True),
        ]:
            dtr_level = 0 if dtr_asserted else 1
            rts_level = 0 if rts_asserted else 1
            q1_on = dtr_level == 1 and rts_level == 0
            q2_on = rts_level == 1 and dtr_level == 0
            self.assertEqual(q1_on, expected_en_low)
            self.assertEqual(q2_on, expected_io0_low)

        # Buck TPS562201 (33k/10k -> 3.302V) and Bipolar LM27762 (200k/100k -> +3.60V / -3.66V) dividers
        self.assertTrue(self._has_resistor_between("SYSTEM_3V3", "SYSTEM_BUCK_FEEDBACK_NODE", "RESISTOR_0603_33K"))
        self.assertTrue(self._has_resistor_between("SYSTEM_BUCK_FEEDBACK_NODE", "GND", "RESISTOR_0603_10K"))
        self.assertTrue(
            self._has_resistor_between("DISPLAY_POSITIVE_3V6_ELVDD", "DISPLAY_PMIC_POSITIVE_FEEDBACK", "RESISTOR_0603_200K")
        )
        self.assertTrue(self._has_resistor_between("DISPLAY_PMIC_POSITIVE_FEEDBACK", "GND", "RESISTOR_0603_100K"))
        self.assertTrue(
            self._has_resistor_between("DISPLAY_NEGATIVE_3V6_ELVSS", "DISPLAY_PMIC_NEGATIVE_FEEDBACK", "RESISTOR_0603_200K")
        )
        self.assertTrue(self._has_resistor_between("DISPLAY_PMIC_NEGATIVE_FEEDBACK", "GND", "RESISTOR_0603_100K"))

        # Display FH35C: IM1 pulled to DISPLAY_LOGIC_3V3, IM0 -> GND, RESX pulled to DISPLAY_LOGIC_3V3
        display_zif_refdes = self._single_part_of_deviceset("HIROSE_FH35C_45PIN_DISPLAY_ZIF")
        self.assertEqual(self.pin_net[(display_zif_refdes, "PIN32_INTERFACE_MODE_IM0_LOW")], "GND")
        self.assertTrue(
            self._has_resistor_between(
                self.pin_net[(display_zif_refdes, "PIN31_INTERFACE_MODE_IM1_HIGH")], "DISPLAY_LOGIC_3V3", "RESISTOR_0603_10K"
            )
        )
        self.assertTrue(
            self._has_resistor_between(
                self.pin_net[(display_zif_refdes, "PIN16_DISPLAY_RESET_ACTIVE_LOW_RESX")],
                "DISPLAY_LOGIC_3V3",
                "RESISTOR_0603_10K",
            )
        )

        # 6x SK6812MINI-E + SN74LV1T34 + 7x optical fiducials (3 global + 2 USB2514B + 2 FH35C)
        all_devicesets = [element.attrib["deviceset"] for element in self.parts.values()]
        self.assertEqual(all_devicesets.count("OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED"), 6)
        self.assertEqual(all_devicesets.count("TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER"), 1)
        self.assertEqual(all_devicesets.count("OPTICAL_FIDUCIAL_MARK_1MM"), 7)

    def test_10_consolidated_passive_bom_and_no_dangling_nets_or_cryptic_names(self) -> None:
        for part_name, part in self.parts.items():
            deviceset = part.attrib["deviceset"]
            if deviceset.startswith("RESISTOR_"):
                self.assertIn(deviceset, CONSOLIDATED_RESISTOR_DEVICESETS, f"Non-consolidated resistor {part_name}: {deviceset}")
            if deviceset.startswith("CAPACITOR_"):
                self.assertIn(
                    deviceset, CAPACITOR_MICROFARAD_BY_DEVICESET, f"Non-consolidated capacitor {part_name}: {deviceset}"
                )

        for net_name, connections in self.nets.items():
            self.assertGreaterEqual(len(connections), 2, f"Single-pin dangling net detected: {net_name} -> {connections}")
            self.assertNotIn(
                net_name,
                FORBIDDEN_CRYPTIC_NET_TOKENS,
                f"Cryptic net name violates RULE-029 / ECAD Rule 5: {net_name}",
            )

        for part_name, part in self.parts.items():
            deviceset = part.attrib["deviceset"]
            for pin_name, pin_meta in self.library_deviceset_pins[deviceset].items():
                if pin_meta.get("direction") not in ("in", "io"):
                    continue
                if any(
                    token in pin_name for token in ("ENABLE", "RESET", "SD_MODE", "VBUS_DETECT", "VBUS_SENSE", "FEEDBACK")
                ):
                    self.assertIn(
                        (part_name, pin_name),
                        self.pin_net,
                        f"Control/enable/reset input {part_name}.{pin_name} is floating",
                    )

    def test_11_verification_report_matches_schematic_and_signoff_hash(self) -> None:
        self.assertTrue(REPORT_PATH.exists(), f"Missing verification report: {REPORT_PATH}")
        report_text = REPORT_PATH.read_text(encoding="utf-8")
        schematic_sha256 = hashlib.sha256(SCHEMATIC_PATH.read_bytes()).hexdigest()
        self.assertIn("OwO-Terminal-S1-Audio-V3", report_text)
        self.assertIn(schematic_sha256, report_text)
        self.assertIn("`9.20 µF` nominal", report_text)
        self.assertIn("ADR-0012", report_text)

    def test_12_every_pinref_wire_endpoint_matches_symbol_geometry(self) -> None:
        checked_pinrefs = 0
        for sheet_index, sheet in enumerate(self.root.findall("./drawing/schematic/sheets/sheet"), 1):
            instances = {
                inst.attrib["part"]: (float(inst.attrib["x"]), float(inst.attrib["y"]), inst.attrib.get("rot", "R0"))
                for inst in sheet.findall("./instances/instance")
            }
            for net in sheet.findall("./nets/net"):
                for segment in net.findall("./segment"):
                    wire_endpoints: set[tuple[float, float]] = set()
                    for wire in segment.findall("./wire"):
                        wire_endpoints.add((round(float(wire.attrib["x1"]), 3), round(float(wire.attrib["y1"]), 3)))
                        wire_endpoints.add((round(float(wire.attrib["x2"]), 3), round(float(wire.attrib["y2"]), 3)))
                    for pinref in segment.findall("./pinref"):
                        checked_pinrefs += 1
                        part_name = pinref.attrib["part"]
                        pin_name = pinref.attrib["pin"]
                        inst_x, inst_y, rotation = instances[part_name]
                        pin_meta = self.library_deviceset_pins[self.parts[part_name].attrib["deviceset"]][pin_name]
                        rotated_x, rotated_y = rotate_xy(float(pin_meta["x"]), float(pin_meta["y"]), rotation)
                        world_point = (round(inst_x + rotated_x, 3), round(inst_y + rotated_y, 3))
                        self.assertIn(
                            world_point,
                            wire_endpoints,
                            f"Sheet {sheet_index} net {net.attrib['name']} pinref {part_name}.{pin_name} at {world_point} has no wire endpoint",
                        )
        self.assertGreater(checked_pinrefs, 600)

    def test_13_zero_wire_pin_or_supply_geometry_collisions(self) -> None:
        """Verify zero overlapping pins, zero wires overlapping pin stems, and zero cross-net short contacts."""
        pin_lengths_mm = {"point": 0.0, "short": 2.54, "middle": 5.08, "long": 7.62}
        stem_vectors = {"R0": (1.0, 0.0), "R90": (0.0, 1.0), "R180": (-1.0, 0.0), "R270": (0.0, -1.0)}

        def bboxes_overlap(
            a1: tuple[float, float], a2: tuple[float, float], b1: tuple[float, float], b2: tuple[float, float]
        ) -> bool:
            eps = 1e-3
            return not (
                max(a1[0], a2[0]) < min(b1[0], b2[0]) - eps
                or max(b1[0], b2[0]) < min(a1[0], a2[0]) - eps
                or max(a1[1], a2[1]) < min(b1[1], b2[1]) - eps
                or max(b1[1], b2[1]) < min(a1[1], a2[1]) - eps
            )

        def point_on_segment(point: tuple[float, float], start: tuple[float, float], end: tuple[float, float]) -> bool:
            eps = 1e-3
            if not bboxes_overlap(point, point, start, end):
                return False
            cross = abs((point[0] - start[0]) * (end[1] - start[1]) - (point[1] - start[1]) * (end[0] - start[0]))
            return cross <= eps

        def segments_collinear_overlap(
            a1: tuple[float, float], a2: tuple[float, float], b1: tuple[float, float], b2: tuple[float, float]
        ) -> bool:
            eps = 1e-3
            if abs(a1[1] - a2[1]) < eps and abs(b1[1] - b2[1]) < eps and abs(a1[1] - b1[1]) < eps:
                return min(max(a1[0], a2[0]), max(b1[0], b2[0])) - max(min(a1[0], a2[0]), min(b1[0], b2[0])) > eps
            if abs(a1[0] - a2[0]) < eps and abs(b1[0] - b2[0]) < eps and abs(a1[0] - b1[0]) < eps:
                return min(max(a1[1], a2[1]), max(b1[1], b2[1])) - max(min(a1[1], a2[1]), min(b1[1], b2[1])) > eps
            return False

        for sheet_index, sheet in enumerate(self.root.findall("./drawing/schematic/sheets/sheet"), 1):
            pins_geometry: list[tuple[str, str, tuple[float, float], tuple[float, float]]] = []
            for instance in sheet.findall("./instances/instance"):
                part_name = instance.attrib["part"]
                inst_x, inst_y = float(instance.attrib["x"]), float(instance.attrib["y"])
                inst_rotation = instance.attrib.get("rot", "R0")
                deviceset = self.parts[part_name].attrib["deviceset"]
                for pin_name, pin_meta in self.library_deviceset_pins[deviceset].items():
                    rotated_x, rotated_y = rotate_xy(float(pin_meta["x"]), float(pin_meta["y"]), inst_rotation)
                    pin_origin = (round(inst_x + rotated_x, 3), round(inst_y + rotated_y, 3))
                    pin_rotation = pin_meta.get("rot", "R0")
                    self.assertIn(pin_rotation, stem_vectors, f"Unsupported pin rotation {pin_rotation}")
                    stem_dx, stem_dy = rotate_xy(*stem_vectors[pin_rotation], inst_rotation)
                    length_mm = pin_lengths_mm.get(pin_meta.get("length", "short"), 2.54)
                    pin_body_end = (round(pin_origin[0] + stem_dx * length_mm, 3), round(pin_origin[1] + stem_dy * length_mm, 3))
                    pins_geometry.append((part_name, pin_name, pin_origin, pin_body_end))

            for index_a in range(len(pins_geometry)):
                part_a, pin_a, a0, a1 = pins_geometry[index_a]
                for index_b in range(index_a + 1, len(pins_geometry)):
                    part_b, pin_b, b0, b1 = pins_geometry[index_b]
                    if part_a == part_b:
                        continue
                    self.assertFalse(
                        a0 == b0 or segments_collinear_overlap(a0, a1, b0, b1),
                        f"Sheet {sheet_index}: pin overlap between {part_a}.{pin_a} {a0}->{a1} and {part_b}.{pin_b} {b0}->{b1}",
                    )

            wires_geometry: list[tuple[str, tuple[float, float], tuple[float, float]]] = []
            for net in sheet.findall("./nets/net"):
                net_name = net.attrib["name"]
                for segment in net.findall("./segment"):
                    for wire in segment.findall("./wire"):
                        start = (round(float(wire.attrib["x1"]), 3), round(float(wire.attrib["y1"]), 3))
                        end = (round(float(wire.attrib["x2"]), 3), round(float(wire.attrib["y2"]), 3))
                        wires_geometry.append((net_name, start, end))

            for net_name, start, end in wires_geometry:
                for part_name, pin_name, pin_origin, pin_body_end in pins_geometry:
                    if segments_collinear_overlap(start, end, pin_origin, pin_body_end):
                        self.fail(
                            f"Sheet {sheet_index}: net {net_name} wire {start}->{end} overlaps pin stem {part_name}.{pin_name}"
                        )
                    if point_on_segment(pin_origin, start, end):
                        pin_net_name = self.pin_net.get((part_name, pin_name))
                        self.assertEqual(
                            pin_net_name,
                            net_name,
                            f"Sheet {sheet_index}: net {net_name} wire {start}->{end} hits foreign pin {part_name}.{pin_name} (net={pin_net_name})",
                        )

            for index_a in range(len(wires_geometry)):
                net_a, a1, a2 = wires_geometry[index_a]
                for index_b in range(index_a + 1, len(wires_geometry)):
                    net_b, b1, b2 = wires_geometry[index_b]
                    if net_a == net_b:
                        continue
                    if (
                        segments_collinear_overlap(a1, a2, b1, b2)
                        or point_on_segment(a1, b1, b2)
                        or point_on_segment(a2, b1, b2)
                        or point_on_segment(b1, a1, a2)
                        or point_on_segment(b2, a1, a2)
                    ):
                        self.fail(
                            f"Sheet {sheet_index}: net {net_a} wire {a1}->{a2} shorts into net {net_b} wire {b1}->{b2}"
                        )

    def test_14_kicad10_exports_present_and_exact_bom_parity(self) -> None:
        """Verify native KiCad 10 projects, 4-sheet PDF, exact BOM CSV parity, and SHA-256 sign-off."""
        output_dir = SCHEMATIC_PATH.parent
        brd_path = output_dir / "OwO-Terminal-S1-Audio-V3.brd"
        self.assertTrue(brd_path.exists(), f"Missing routed 4-layer board: {brd_path}")
        self.assertIn('(1+2*15+16)', brd_path.read_text(encoding="utf-8"))

        for extension in ("fsch", "fbrd", "fprj"):
            self.assertFalse(
                (output_dir / f"OwO-Terminal-S1-Audio-V3.{extension}").exists(),
                f"Legacy Autodesk archive OwO-Terminal-S1-Audio-V3.{extension} must be decommissioned (ADR-0014)",
            )
        self.assertFalse((output_dir / "fusion-signoff.json").exists(), "Legacy fusion-signoff.json must be removed")

        pdf_path = output_dir / "OwO-Terminal-S1-Audio-V3.pdf"
        self.assertTrue(pdf_path.exists(), f"Missing schematic PDF: {pdf_path}")
        pdf_pages = re.findall(rb"/Type\s*/Page\b", pdf_path.read_bytes())
        self.assertEqual(len(pdf_pages), 4, f"Expected 4 pages in schematic PDF, found {len(pdf_pages)}")

        expected_bom: dict[str, set[str]] = {}
        for part_name, part in self.parts.items():
            deviceset = part.attrib["deviceset"]
            if not deviceset.startswith("SUPPLY_"):
                expected_bom.setdefault(deviceset, set()).add(part_name)

        bom_path = output_dir / "OwO-Terminal-S1-Audio-V3-bom.csv"
        self.assertTrue(bom_path.exists(), f"Missing BOM CSV: {bom_path}")
        actual_bom: dict[str, set[str]] = {}
        with bom_path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                refdes_set = {token.strip() for token in row["RefDes"].split(",") if token.strip()}
                self.assertEqual(int(row["Qty"]), len(refdes_set))
                self.assertTrue(row["Description"].strip(), f"Blank Description on BOM row {row['Deviceset']}")
                actual_bom.setdefault(row["Deviceset"], set()).update(refdes_set)
        self.assertEqual(actual_bom, expected_bom)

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
            kp = output_dir / kicad_name
            self.assertTrue(kp.exists(), f"Missing native KiCad 10 file: {kp}")
            self.assertEqual(signoff["sha256"][kicad_name], hashlib.sha256(kp.read_bytes()).hexdigest())

    def _capacitors_between(
        self, net_a: str, net_b: str, deviceset_filter: str | None = None
    ) -> list[str]:
        found: list[str] = []
        for part_name, part in self.parts.items():
            deviceset = part.attrib["deviceset"]
            if not deviceset.startswith("CAPACITOR_"):
                continue
            if deviceset_filter is not None and deviceset != deviceset_filter:
                continue
            net_one = self.pin_net.get((part_name, "TERMINAL_1"))
            net_two = self.pin_net.get((part_name, "TERMINAL_2"))
            if {net_one, net_two} == {net_a, net_b}:
                found.append(part_name)
        return sorted(found)

    def _has_resistor_between(self, net_a: str, net_b: str, deviceset: str) -> bool:
        for part_name, part in self.parts.items():
            if part.attrib["deviceset"] != deviceset:
                continue
            net_one = self.pin_net.get((part_name, "TERMINAL_1"))
            net_two = self.pin_net.get((part_name, "TERMINAL_2"))
            if {net_one, net_two} == {net_a, net_b}:
                return True
        return False


if __name__ == "__main__":
    unittest.main(verbosity=2)
