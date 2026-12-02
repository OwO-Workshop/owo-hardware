"""Automated electrical, BOM, pinout, and ECAD-rule verification suite for OwO Terminal S1-Audio (V3).

Validates hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.sch against:
  - EAGLE 9.6.2 XML structure (xmllint --noout)
  - AGENTS.md ECAD Rules 1-7 (library purity, local decoupling, <=10 uF unswitched VBUS,
    verbose plain-English net naming, datasheet reference circuits, passive BOM consolidation)
  - firmware/components/owo_core/include/owo_pins.h (100% ESP32-S3 GPIO lock + GPIO35-37 NC)
  - ADR-0011 (V3 rear audio MAX98357A + 3rd TPS2553 + 2x 22 uF + JST SM02B-GHS-TB)
  - ADR-0012 (5-pin Mill-Max 829-22-005 resistive POGO_DOCK_ID, zero Hall sensor, 2x MMBT3904)
"""

from __future__ import annotations

import csv
import pathlib
import re
import subprocess
import unittest
import xml.etree.ElementTree as ET
import zipfile


REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
SCHEMATIC_PATH = pathlib.Path(__file__).resolve().parent / "OwO-Terminal-S1-Audio-V3.sch"
LIBRARY_PATH = REPO_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.lbr"
OWO_PINS_H_PATH = REPO_ROOT / "firmware" / "components" / "owo_core" / "include" / "owo_pins.h"
REPORT_PATH = pathlib.Path(__file__).resolve().parent / "schematic-verification-report.md"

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
}


def parse_owo_pins_v3() -> dict[str, int]:
    """Parse active CONFIG_OWO_BOARD_TERMINAL_V3 and shared GPIO macros from owo_pins.h."""
    text = OWO_PINS_H_PATH.read_text(encoding="utf-8")
    in_v3_block = False
    in_shared_block = False
    pins: dict[str, int] = {}
    macro_re = re.compile(r"^#define\s+(OWO_PIN_[A-Z0-9_]+)\s+(\d+)\b")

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
            match = macro_re.match(stripped)
            if match:
                pins[match.group(1)] = int(match.group(2))
    return pins


def load_schematic_model() -> tuple[ET.Element, dict[str, ET.Element], dict[str, list[tuple[str, str]]]]:
    """Parse schematic XML into root, parts-by-name, and merged net->[(part, pin)] map."""
    tree = ET.parse(SCHEMATIC_PATH)
    root = tree.getroot()
    parts: dict[str, ET.Element] = {}
    for part in root.findall("./drawing/schematic/parts/part"):
        parts[part.attrib["name"]] = part

    nets: dict[str, list[tuple[str, str]]] = {}
    for sheet in root.findall("./drawing/schematic/sheets/sheet"):
        for net in sheet.findall("./nets/net"):
            net_name = net.attrib["name"]
            conns = nets.setdefault(net_name, [])
            for seg in net.findall("./segment"):
                for pinref in seg.findall("./pinref"):
                    conns.append((pinref.attrib["part"], pinref.attrib["pin"]))
    return root, parts, nets


def pin_to_net_map(nets: dict[str, list[tuple[str, str]]]) -> dict[tuple[str, str], str]:
    """Invert net map to (part, pin) -> net_name."""
    mapping: dict[tuple[str, str], str] = {}
    for net_name, conns in nets.items():
        for part_name, pin_name in conns:
            mapping[(part_name, pin_name)] = net_name
    return mapping


def load_library_symbols() -> dict[str, dict[str, dict[str, str]]]:
    """Load symbol pin metadata from OwO-Custom-Parts.lbr keyed by deviceset name."""
    tree = ET.parse(LIBRARY_PATH)
    root = tree.getroot()
    symbols: dict[str, dict[str, dict[str, str]]] = {}
    for sym in root.findall("./drawing/library/symbols/symbol"):
        pin_map: dict[str, dict[str, str]] = {}
        for pin in sym.findall("./pin"):
            pin_map[pin.attrib["name"]] = dict(pin.attrib)
        symbols[sym.attrib["name"]] = pin_map

    ds_pins: dict[str, dict[str, dict[str, str]]] = {}
    for ds in root.findall("./drawing/library/devicesets/deviceset"):
        gate = ds.find("./gates/gate")
        if gate is not None:
            ds_pins[ds.attrib["name"]] = symbols[gate.attrib["symbol"]]
    return ds_pins


class TestOwOTerminalV3Schematic(unittest.TestCase):
    """Comprehensive verification of the OwO Terminal S1-Audio (V3) 4-sheet schematic."""

    @classmethod
    def setUpClass(cls) -> None:
        if not SCHEMATIC_PATH.exists():
            raise AssertionError(f"Schematic file does not exist: {SCHEMATIC_PATH}")
        cls.root, cls.parts, cls.nets = load_schematic_model()
        cls.pin_net = pin_to_net_map(cls.nets)
        cls.lib_ds_pins = load_library_symbols()

    def test_01_xmllint_well_formed_and_four_modular_sheets(self) -> None:
        proc = subprocess.run(
            ["xmllint", "--noout", str(SCHEMATIC_PATH)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"xmllint failed: {proc.stderr}")

        sheets = self.root.findall("./drawing/schematic/sheets/sheet")
        self.assertEqual(len(sheets), 4, "Schematic must contain exactly 4 modular sheets")
        descs = [s.findtext("description", "") for s in sheets]
        expected_tokens = [
            "POWER_USB_HUB_AND_DOCK_IO",
            "ESP32_S3_MCU_AND_USB_UART_BRIDGE",
            "AMOLED_DISPLAY_AND_POWER_RAILS",
            "REAR_AUDIO_AND_AMBIENT_RGB",
        ]
        for expected, actual in zip(expected_tokens, descs):
            self.assertIn(expected, actual)

    def test_02_100_percent_custom_library_purity(self) -> None:
        libs = self.root.findall("./drawing/schematic/libraries/library")
        self.assertEqual(len(libs), 1)
        self.assertEqual(libs[0].attrib["name"], "OwO-Custom-Parts")

        for part_name, part in self.parts.items():
            self.assertEqual(
                part.attrib.get("library"),
                "OwO-Custom-Parts",
                f"Part {part_name} references non-project library {part.attrib.get('library')}",
            )
            ds = part.attrib["deviceset"]
            self.assertIn(
                ds,
                self.lib_ds_pins,
                f"Part {part_name} uses deviceset {ds} not present in OwO-Custom-Parts.lbr",
            )

    def test_03_all_pinrefs_exist_in_library_and_have_valid_segments(self) -> None:
        for net_name, conns in self.nets.items():
            for part_name, pin_name in conns:
                self.assertIn(part_name, self.parts, f"Net {net_name} references unknown part {part_name}")
                ds = self.parts[part_name].attrib["deviceset"]
                self.assertIn(
                    pin_name,
                    self.lib_ds_pins[ds],
                    f"Net {net_name} references unknown pin {pin_name} on {part_name} ({ds})",
                )
                direction = self.lib_ds_pins[ds][pin_name].get("direction", "io")
                self.assertNotEqual(
                    direction,
                    "nc",
                    f"NC pin {part_name}.{pin_name} must never be wired to net {net_name}",
                )

    def test_04_every_power_pin_connected_and_decoupled(self) -> None:
        for part_name, part in self.parts.items():
            ds = part.attrib["deviceset"]
            if ds.startswith("SUPPLY_"):
                continue
            for pin_name, pin_meta in self.lib_ds_pins[ds].items():
                if pin_meta.get("direction") == "pwr":
                    self.assertIn(
                        (part_name, pin_name),
                        self.pin_net,
                        f"Power pin {part_name}.{pin_name} ({ds}) is unconnected",
                    )

        # Every power supply rail (except GND) must have at least one decoupling capacitor to GND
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
            caps_on_rail = self._capacitors_between(rail, "GND")
            self.assertGreaterEqual(
                len(caps_on_rail),
                2,
                f"Power rail {rail} must have local bulk + HF decoupling caps to GND, found {caps_on_rail}",
            )

    def test_05_unswitched_usb_vbus_capacitance_strictly_le_10uf(self) -> None:
        caps = self._capacitors_between("USB_HOST_5V_VBUS", "GND")
        total_uf = sum(CONSOLIDATED_CAPACITOR_UF[self.parts[c].attrib["deviceset"]] for c in caps)
        self.assertGreaterEqual(total_uf, 1.0, "USB 2.0 requires >= 1.0 uF on VBUS")
        self.assertLessEqual(
            total_uf,
            10.0,
            f"USB 2.0 §7.2.4.1 violation: unswitched USB_HOST_5V_VBUS capacitance is {total_uf:.2f} uF (> 10.0 uF)",
        )
        # Ensure zero 22 uF caps sit directly on unswitched USB_HOST_5V_VBUS
        for cap_name in caps:
            self.assertNotEqual(
                self.parts[cap_name].attrib["deviceset"],
                "CAPACITOR_0805_22UF",
                f"22 uF capacitor {cap_name} must sit behind a soft-start switch or buck, not unswitched VBUS",
            )

    def test_06_esp32_s3_gpios_match_owo_pins_h_and_gpio35_37_strictly_nc(self) -> None:
        esp_parts = [p for p, el in self.parts.items() if el.attrib["deviceset"] == "ESP32_S3_WROOM_1_N16R8_MCU"]
        self.assertEqual(len(esp_parts), 1)
        esp = esp_parts[0]

        # Strictly NC: Octal PSRAM GPIO35-37 and strapping pins GPIO3, GPIO45, GPIO46
        for forbidden_pin in [
            "DO_NOT_CONNECT_OCTAL_PSRAM_IO35",
            "DO_NOT_CONNECT_OCTAL_PSRAM_IO36",
            "DO_NOT_CONNECT_OCTAL_PSRAM_IO37",
            "GPIO3_STRAPPING_JTAG",
            "GPIO45_STRAPPING_VDD_SPI",
            "GPIO46_STRAPPING_BOOT_LOG",
        ]:
            self.assertNotIn(
                (esp, forbidden_pin),
                self.pin_net,
                f"Forbidden/strapping ESP32-S3 pin {forbidden_pin} must stay strictly unconnected",
            )

        # Match every active macro in firmware/components/owo_core/include/owo_pins.h
        fw_pins = parse_owo_pins_v3()
        expected_pin_to_fw_macro = {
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
            "GPIO5_POGO_DOCK_ID_ADC_SENSE": ("OWO_PIN_DOCK_DET_N", 5),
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
        for sym_pin, (macro_name, expected_gpio) in expected_pin_to_fw_macro.items():
            self.assertEqual(
                fw_pins.get(macro_name),
                expected_gpio,
                f"owo_pins.h drift detected for {macro_name}",
            )
            self.assertIn(
                (esp, sym_pin),
                self.pin_net,
                f"ESP32-S3 pin {sym_pin} ({macro_name}={expected_gpio}) must be connected in schematic",
            )

        # ADR-0012 POGO_DOCK_POWER_ENABLE on clean spare GPIO1
        self.assertEqual(
            self.pin_net.get((esp, "GPIO1_SPARE")),
            "POGO_DOCK_POWER_ENABLE",
            "ADR-0012 POGO_DOCK_POWER_ENABLE must be driven by ESP32-S3 GPIO1_SPARE",
        )

    def test_07_adr0012_5pin_pogo_dock_and_zero_hall_sensor(self) -> None:
        # Zero DRV5032 Hall sensors and exactly 2x MMBT3904LT1G (auto-reset pair only)
        all_ds = [el.attrib["deviceset"] for el in self.parts.values()]
        for ds in all_ds:
            self.assertNotIn("DRV5032", ds)
            self.assertNotIn("HALL", ds)
        self.assertEqual(
            all_ds.count("ONSEMI_MMBT3904_NPN_TRANSISTOR"),
            2,
            "ADR-0012 mandates exactly 2x MMBT3904LT1G (ESP32 auto-reset only, zero 3rd Hall inverter)",
        )

        # 5-pin Mill-Max 829-22-005-20-001101 wiring
        pogo_parts = [p for p, el in self.parts.items() if el.attrib["deviceset"] == "MILL_MAX_829_5PIN_SPRING_POGO_HEADER"]
        self.assertEqual(len(pogo_parts), 1)
        pogo = pogo_parts[0]
        self.assertEqual(self.pin_net[(pogo, "PIN1_POWER_5V_VBUS")], "POGO_DOCK_PORT4_5V_VBUS")
        self.assertEqual(self.pin_net[(pogo, "PIN4_GROUND")], "GND")
        raw_id_net = self.pin_net[(pogo, "PIN5_POGO_DOCK_ID")]

        # 10k pull-up on raw Pin 5 to SYSTEM_3V3, 10k series to POGO_DOCK_ID_ADC, 100nF RC cap to GND
        self.assertTrue(
            self._has_resistor_between(raw_id_net, "SYSTEM_3V3", "RESISTOR_0603_10K"),
            "ADR-0012 requires 10 kOhm pull-up from Pin 5 POGO_DOCK_ID to SYSTEM_3V3",
        )
        self.assertTrue(
            self._has_resistor_between(raw_id_net, "POGO_DOCK_ID_ADC", "RESISTOR_0603_10K"),
            "ADR-0012 requires 10 kOhm series resistor from Pin 5 POGO_DOCK_ID to POGO_DOCK_ID_ADC",
        )
        self.assertTrue(
            len(self._capacitors_between("POGO_DOCK_ID_ADC", "GND", "CAPACITOR_0603_100NF")) >= 1,
            "ADR-0012 requires 100 nF RC filter cap on POGO_DOCK_ID_ADC to GND",
        )
        self.assertTrue(
            self._has_resistor_between("POGO_DOCK_POWER_ENABLE", "GND", "RESISTOR_0603_10K"),
            "ADR-0012 requires 10 kOhm pull-down on POGO_DOCK_POWER_ENABLE to guarantee 0.00 V at reset",
        )

    def test_08_adr0011_v3_rear_audio_chain_and_soft_start(self) -> None:
        all_ds = [el.attrib["deviceset"] for el in self.parts.values()]
        self.assertEqual(all_ds.count("TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH"), 3)
        self.assertEqual(all_ds.count("ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER"), 1)
        self.assertEqual(all_ds.count("JST_SM02B_GHS_TB_SPEAKER_HEADER"), 1)

        # 2x 22 uF 0805 + >=1x 100 nF on AUDIO_AMPLIFIER_5V behind 3rd TPS2553
        audio_22uf = self._capacitors_between("AUDIO_AMPLIFIER_5V", "GND", "CAPACITOR_0805_22UF")
        self.assertEqual(len(audio_22uf), 2, "ADR-0011 requires 2x 22 uF 0805 MLCCs on AUDIO_AMPLIFIER_5V")
        audio_100nf = self._capacitors_between("AUDIO_AMPLIFIER_5V", "GND", "CAPACITOR_0603_100NF")
        self.assertGreaterEqual(len(audio_100nf), 1)

        # 0 Ohm R_GAIN strap to AUDIO_AMPLIFIER_5V (6 dB = 1.61 W, 0% clip)
        amp = [p for p, el in self.parts.items() if el.attrib["deviceset"] == "ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER"][0]
        gain_net = self.pin_net[(amp, "GAIN_AND_TDM_SLOT_SELECT")]
        self.assertTrue(
            self._has_resistor_between(gain_net, "AUDIO_AMPLIFIER_5V", "RESISTOR_0603_0R"),
            "MAX98357A GAIN must strap via 0 Ohm resistor to AUDIO_AMPLIFIER_5V for 6 dB gain",
        )
        self.assertTrue(
            self._has_resistor_between("AUDIO_POWER_ENABLE", "GND", "RESISTOR_0603_10K"),
            "AUDIO_POWER_ENABLE requires 10 kOhm pull-down to GND",
        )
        self.assertTrue(
            self._has_resistor_between("AUDIO_AMPLIFIER_SD_MODE", "GND", "RESISTOR_0603_10K"),
            "AUDIO_AMPLIFIER_SD_MODE requires 10 kOhm pull-down to GND for boot mute",
        )

    def test_09_datasheet_p0_traps_usb_hub_cp2102n_display_and_rgb(self) -> None:
        # USB2514B straps, 27 pF C0G crystal caps, 12k RBIAS, 4x 10k OCS_N, TEST->GND
        hub = [p for p, el in self.parts.items() if el.attrib["deviceset"] == "MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB"][0]
        self.assertEqual(self.pin_net[(hub, "FACTORY_TEST_TIE_TO_GROUND")], "GND")
        self.assertTrue(self._has_resistor_between(self.pin_net[(hub, "TRANSCEIVER_BIAS_RESISTOR_RBIAS")], "GND", "RESISTOR_0603_12K"))
        for ocs_pin in [
            "PORT1_OVERCURRENT_SENSE_OCS_N1",
            "PORT2_OVERCURRENT_SENSE_OCS_N2",
            "PORT3_OVERCURRENT_SENSE_OCS_N3",
            "PORT4_OVERCURRENT_SENSE_OCS_N4",
        ]:
            self.assertTrue(
                self._has_resistor_between(self.pin_net[(hub, ocs_pin)], "SYSTEM_3V3", "RESISTOR_0603_10K"),
                f"USB2514B {ocs_pin} must have 10 kOhm pull-up to SYSTEM_3V3",
            )
        for strap_pin in [
            "STRAP_SDA_NON_REMOVABLE_1",
            "STRAP_SCL_CONFIG_SELECT_0",
            "STRAP_HS_IND_CONFIG_SELECT_1",
            "STRAP_SUSP_IND_NON_REMOVABLE_0",
        ]:
            self.assertTrue(
                self._has_resistor_between(self.pin_net[(hub, strap_pin)], "GND", "RESISTOR_0603_100K"),
                f"USB2514B {strap_pin} must strap LOW via 100 kOhm to GND",
            )
        self.assertEqual(
            len(self._capacitors_between(self.pin_net[(hub, "CRYSTAL_24MHZ_INPUT_XTALIN")], "GND", "CAPACITOR_0603_27PF")),
            1,
        )
        self.assertEqual(
            len(self._capacitors_between(self.pin_net[(hub, "CRYSTAL_24MHZ_OUTPUT_XTALOUT")], "GND", "CAPACITOR_0603_27PF")),
            1,
        )

        # CP2102N VREGIN=VDD=VIO=SYSTEM_3V3 & mandatory 33k/49.9k VBUS divider
        cp = [p for p, el in self.parts.items() if el.attrib["deviceset"] == "SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE"][0]
        self.assertEqual(self.pin_net[(cp, "REGULATOR_INPUT_VREGIN")], "SYSTEM_3V3")
        self.assertEqual(self.pin_net[(cp, "DIGITAL_SUPPLY_VDD")], "SYSTEM_3V3")
        self.assertEqual(self.pin_net[(cp, "IO_SUPPLY_VIO")], "SYSTEM_3V3")
        vbus_node = self.pin_net[(cp, "USB_VBUS_SENSE_DIVIDER_INPUT")]
        self.assertTrue(self._has_resistor_between(vbus_node, "USB_HOST_5V_VBUS", "RESISTOR_0603_33K"))
        self.assertTrue(self._has_resistor_between(vbus_node, "GND", "RESISTOR_0603_49K9"))

        # Display FH35C: IM1 pulled to DISPLAY_LOGIC_3V3 (not SYSTEM_3V3), IM0 -> GND, RESX pulled to DISPLAY_LOGIC_3V3
        zif = [p for p, el in self.parts.items() if el.attrib["deviceset"] == "HIROSE_FH35C_45PIN_DISPLAY_ZIF"][0]
        self.assertEqual(self.pin_net[(zif, "PIN32_INTERFACE_MODE_IM0_LOW")], "GND")
        self.assertTrue(self._has_resistor_between(self.pin_net[(zif, "PIN31_INTERFACE_MODE_IM1_HIGH")], "DISPLAY_LOGIC_3V3", "RESISTOR_0603_10K"))
        self.assertTrue(self._has_resistor_between(self.pin_net[(zif, "PIN16_DISPLAY_RESET_ACTIVE_LOW_RESX")], "DISPLAY_LOGIC_3V3", "RESISTOR_0603_10K"))

        # 6x SK6812MINI-E + SN74LV1T34
        all_ds = [el.attrib["deviceset"] for el in self.parts.values()]
        self.assertEqual(all_ds.count("OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED"), 6)
        self.assertEqual(all_ds.count("TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER"), 1)

    def test_10_consolidated_passive_bom_and_no_dangling_nets_or_cryptic_names(self) -> None:
        # Every passive resistor/capacitor uses consolidated BOM SKU only
        for part_name, part in self.parts.items():
            ds = part.attrib["deviceset"]
            if ds.startswith("RESISTOR_"):
                self.assertIn(ds, CONSOLIDATED_RESISTOR_DEVICESETS, f"Non-consolidated resistor {part_name}: {ds}")
            if ds.startswith("CAPACITOR_"):
                self.assertIn(ds, CONSOLIDATED_CAPACITOR_UF, f"Non-consolidated capacitor {part_name}: {ds}")

        # Zero single-pin dangling nets
        for net_name, conns in self.nets.items():
            self.assertGreaterEqual(
                len(conns),
                2,
                f"Single-pin dangling net detected: {net_name} -> {conns}",
            )
            self.assertNotIn(
                net_name,
                FORBIDDEN_CRYPTIC_NET_TOKENS,
                f"Cryptic net name violates RULE-029 / ECAD Rule 5: {net_name}",
            )

        # Every EN/RESET/FEEDBACK/VBUS_SENSE input pin on every IC must be connected
        for part_name, part in self.parts.items():
            ds = part.attrib["deviceset"]
            for pin_name, pin_meta in self.lib_ds_pins[ds].items():
                if pin_meta.get("direction") not in ("in", "io"):
                    continue
                if any(tok in pin_name for tok in ("ENABLE", "RESET", "SD_MODE", "VBUS_DETECT", "VBUS_SENSE", "FEEDBACK")):
                    self.assertIn(
                        (part_name, pin_name),
                        self.pin_net,
                        f"Control/enable/reset input {part_name}.{pin_name} is floating",
                    )

    def test_11_verification_report_exists(self) -> None:
        self.assertTrue(REPORT_PATH.exists(), f"Missing verification report: {REPORT_PATH}")
        report_text = REPORT_PATH.read_text(encoding="utf-8")
        self.assertIn("OwO-Terminal-S1-Audio-V3", report_text)
        self.assertIn("ADR-0012", report_text)
        self.assertIn("9.2", report_text)

    def test_12_every_pinref_wire_endpoint_matches_symbol_geometry(self) -> None:
        def rot_xy(x: float, y: float, rot: str) -> tuple[float, float]:
            if rot == "R0":
                return (x, y)
            if rot == "R90":
                return (-y, x)
            if rot == "R180":
                return (-x, -y)
            if rot == "R270":
                return (y, -x)
            raise AssertionError(f"Unsupported rotation {rot}")

        checked = 0
        for sidx, sheet in enumerate(self.root.findall("./drawing/schematic/sheets/sheet"), 1):
            inst = {
                i.attrib["part"]: (float(i.attrib["x"]), float(i.attrib["y"]), i.attrib.get("rot", "R0"))
                for i in sheet.findall("./instances/instance")
            }
            for net in sheet.findall("./nets/net"):
                for seg in net.findall("./segment"):
                    pts: set[tuple[float, float]] = set()
                    for w in seg.findall("./wire"):
                        pts.add((round(float(w.attrib["x1"]), 3), round(float(w.attrib["y1"]), 3)))
                        pts.add((round(float(w.attrib["x2"]), 3), round(float(w.attrib["y2"]), 3)))
                    for pr in seg.findall("./pinref"):
                        checked += 1
                        p = pr.attrib["part"]
                        pn = pr.attrib["pin"]
                        ix, iy, r = inst[p]
                        pm = self.lib_ds_pins[self.parts[p].attrib["deviceset"]][pn]
                        rx, ry = rot_xy(float(pm["x"]), float(pm["y"]), r)
                        wx, wy = round(ix + rx, 3), round(iy + ry, 3)
                        self.assertIn(
                            (wx, wy),
                            pts,
                            f"Sheet {sidx} net {net.attrib['name']} pinref {p}.{pn} at ({wx},{wy}) has no wire endpoint",
                        )
        self.assertGreater(checked, 600)

    def test_13_zero_wire_pin_or_supply_geometry_collisions(self) -> None:
        """Verify zero overlapping pins, zero wires overlapping pin stems, and zero cross-net short contacts."""
        pin_len_mm = {"point": 0.0, "short": 2.54, "middle": 5.08, "long": 7.62}

        def rot_xy(x: float, y: float, rot: str) -> tuple[float, float]:
            if rot == "R0":
                return (x, y)
            if rot == "R90":
                return (-y, x)
            if rot == "R180":
                return (-x, -y)
            if rot == "R270":
                return (y, -x)
            raise AssertionError(f"Unsupported rotation {rot}")

        def stem_dir(pin_rot: str) -> tuple[float, float]:
            return {"R0": (1.0, 0.0), "R90": (0.0, 1.0), "R180": (-1.0, 0.0), "R270": (0.0, -1.0)}[pin_rot]

        def seg_bbox_overlap(a1: tuple[float, float], a2: tuple[float, float], b1: tuple[float, float], b2: tuple[float, float]) -> bool:
            eps = 1e-3
            return not (
                max(a1[0], a2[0]) < min(b1[0], b2[0]) - eps
                or max(b1[0], b2[0]) < min(a1[0], a2[0]) - eps
                or max(a1[1], a2[1]) < min(b1[1], b2[1]) - eps
                or max(b1[1], b2[1]) < min(a1[1], a2[1]) - eps
            )

        def point_on_seg(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> bool:
            eps = 1e-3
            if not seg_bbox_overlap(p, p, a, b):
                return False
            cross = abs((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0]))
            return cross <= eps

        def segs_overlap_length(a1: tuple[float, float], a2: tuple[float, float], b1: tuple[float, float], b2: tuple[float, float]) -> bool:
            """True if two axis-aligned segments share more than a single point (collinear overlap)."""
            eps = 1e-3
            a_horiz = abs(a1[1] - a2[1]) < eps
            b_horiz = abs(b1[1] - b2[1]) < eps
            if a_horiz and b_horiz and abs(a1[1] - b1[1]) < eps:
                lo = max(min(a1[0], a2[0]), min(b1[0], b2[0]))
                hi = min(max(a1[0], a2[0]), max(b1[0], b2[0]))
                return hi - lo > eps
            a_vert = abs(a1[0] - a2[0]) < eps
            b_vert = abs(b1[0] - b2[0]) < eps
            if a_vert and b_vert and abs(a1[0] - b1[0]) < eps:
                lo = max(min(a1[1], a2[1]), min(b1[1], b2[1]))
                hi = min(max(a1[1], a2[1]), max(b1[1], b2[1]))
                return hi - lo > eps
            return False

        for sidx, sheet in enumerate(self.root.findall("./drawing/schematic/sheets/sheet"), 1):
            # Collect all pin geometries (p0=connection point, p1=stem body end)
            pins_geom: list[tuple[str, str, tuple[float, float], tuple[float, float]]] = []
            for inst in sheet.findall("./instances/instance"):
                pname = inst.attrib["part"]
                ix, iy = float(inst.attrib["x"]), float(inst.attrib["y"])
                irot = inst.attrib.get("rot", "R0")
                ds = self.parts[pname].attrib["deviceset"]
                for pin_name, pm in self.lib_ds_pins[ds].items():
                    rx, ry = rot_xy(float(pm["x"]), float(pm["y"]), irot)
                    p0 = (round(ix + rx, 3), round(iy + ry, 3))
                    sdx, sdy = stem_dir(pm.get("rot", "R0"))
                    rsdx, rsdy = rot_xy(sdx, sdy, irot)
                    plen = pin_len_mm.get(pm.get("length", "short"), 2.54)
                    p1 = (round(p0[0] + rsdx * plen, 3), round(p0[1] + rsdy * plen, 3))
                    pins_geom.append((pname, pin_name, p0, p1))

            # 1. Zero overlapping pins on the same sheet
            for i in range(len(pins_geom)):
                p_a, pn_a, a0, a1 = pins_geom[i]
                for j in range(i + 1, len(pins_geom)):
                    p_b, pn_b, b0, b1 = pins_geom[j]
                    if p_a == p_b:
                        continue
                    self.assertFalse(
                        a0 == b0 or segs_overlap_length(a0, a1, b0, b1),
                        f"Sheet {sidx}: pin overlap between {p_a}.{pn_a} {a0}->{a1} and {p_b}.{pn_b} {b0}->{b1}",
                    )

            # 2. Collect all net wires on this sheet
            wires_geom: list[tuple[str, tuple[float, float], tuple[float, float]]] = []
            for net in sheet.findall("./nets/net"):
                nname = net.attrib["name"]
                for seg in net.findall("./segment"):
                    for w in seg.findall("./wire"):
                        w1 = (round(float(w.attrib["x1"]), 3), round(float(w.attrib["y1"]), 3))
                        w2 = (round(float(w.attrib["x2"]), 3), round(float(w.attrib["y2"]), 3))
                        wires_geom.append((nname, w1, w2))

            # 3. No wire may overlap any pin stem or touch a foreign pin's connection point
            for nname, w1, w2 in wires_geom:
                for pname, pin_name, p0, p1 in pins_geom:
                    if segs_overlap_length(w1, w2, p0, p1):
                        self.fail(
                            f"Sheet {sidx}: net {nname} wire {w1}->{w2} overlaps pin stem {pname}.{pin_name} {p0}->{p1}"
                        )
                    if point_on_seg(p0, w1, w2):
                        pin_net_name = self.pin_net.get((pname, pin_name))
                        self.assertEqual(
                            pin_net_name,
                            nname,
                            f"Sheet {sidx}: net {nname} wire {w1}->{w2} hits foreign pin {pname}.{pin_name} (net={pin_net_name})",
                        )

            # 4. No two different nets may share a wire endpoint or collinearly overlap
            for i in range(len(wires_geom)):
                n1, a1, a2 = wires_geom[i]
                for j in range(i + 1, len(wires_geom)):
                    n2, b1, b2 = wires_geom[j]
                    if n1 == n2:
                        continue
                    if segs_overlap_length(a1, a2, b1, b2) or point_on_seg(a1, b1, b2) or point_on_seg(a2, b1, b2) or point_on_seg(b1, a1, a2) or point_on_seg(b2, a1, a2):
                        self.fail(
                            f"Sheet {sidx}: net {n1} wire {a1}->{a2} shorts into net {n2} wire {b1}->{b2}"
                        )

    def test_14_fusion_exports_present_and_consistent(self) -> None:
        """Verify live Fusion native archives, linked board, 4-sheet PDF, and BOM CSV match schematic counts."""
        out_dir = SCHEMATIC_PATH.parent
        for ext in ("fsch", "fbrd", "fprj"):
            fpath = out_dir / f"OwO-Terminal-S1-Audio-V3.{ext}"
            self.assertTrue(fpath.exists(), f"Missing native Fusion archive: {fpath}")
            self.assertTrue(zipfile.is_zipfile(fpath), f"Invalid Fusion archive (not zip): {fpath}")

        brd_path = out_dir / "OwO-Terminal-S1-Audio-V3.brd"
        self.assertTrue(brd_path.exists(), f"Missing Fusion-exported board: {brd_path}")
        proc = subprocess.run(["xmllint", "--noout", str(brd_path)], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, f"Board xmllint failed: {proc.stderr}")
        brd_root = ET.parse(brd_path).getroot()
        brd_elements = brd_root.findall("./drawing/board/elements/element")
        brd_signals = brd_root.findall("./drawing/board/signals/signal")
        self.assertEqual(len(brd_elements), 151)
        self.assertEqual(len(brd_signals), 106)

        pdf_path = out_dir / "OwO-Terminal-S1-Audio-V3.pdf"
        self.assertTrue(pdf_path.exists(), f"Missing Fusion schematic PDF: {pdf_path}")
        pdf_pages = re.findall(rb"/Type\s*/Page\b", pdf_path.read_bytes())
        self.assertEqual(len(pdf_pages), 4, f"Expected 4 pages in schematic PDF, found {len(pdf_pages)}")

        bom_path = out_dir / "OwO-Terminal-S1-Audio-V3-bom.csv"
        self.assertTrue(bom_path.exists(), f"Missing Fusion BOM CSV: {bom_path}")
        with bom_path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        total_qty = sum(int(r["Qty"]) for r in rows)
        unique_ds = {r["Deviceset"] for r in rows}
        self.assertEqual(total_qty, 151)
        self.assertEqual(len(unique_ds), 40)

    def _capacitors_between(
        self, net_a: str, net_b: str, deviceset_filter: str | None = None
    ) -> list[str]:
        found: list[str] = []
        for part_name, part in self.parts.items():
            ds = part.attrib["deviceset"]
            if not ds.startswith("CAPACITOR_"):
                continue
            if deviceset_filter is not None and ds != deviceset_filter:
                continue
            n1 = self.pin_net.get((part_name, "TERMINAL_1"))
            n2 = self.pin_net.get((part_name, "TERMINAL_2"))
            if {n1, n2} == {net_a, net_b}:
                found.append(part_name)
        return sorted(found)

    def _has_resistor_between(self, net_a: str, net_b: str, deviceset: str) -> bool:
        for part_name, part in self.parts.items():
            if part.attrib["deviceset"] != deviceset:
                continue
            n1 = self.pin_net.get((part_name, "TERMINAL_1"))
            n2 = self.pin_net.get((part_name, "TERMINAL_2"))
            if {n1, n2} == {net_a, net_b}:
                return True
        return False


if __name__ == "__main__":
    unittest.main(verbosity=2)
