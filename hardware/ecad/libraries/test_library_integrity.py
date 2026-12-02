"""Automated verification suite for OwO-Custom-Parts Fusion Electronics library.

Validates XML structure, native Fusion .flbr archive integrity and parity,
ADR-0011 MPN coverage across OwO Terminal S1-Audio (V3) and 2x1 OwO Pad,
datasheet pin/pad counts, zero generic library prefixes, PCBWay turnkey BOM
attributes, passive R/C/L consolidation bounds, geometric pad non-overlap,
window-pane thermal paste ratios, milling cutouts, and critical datasheet
package locks.
"""

from __future__ import annotations

import math
import pathlib
import unittest
import xml.etree.ElementTree as ET
import zipfile
import zlib


LIBRARIES_DIR = pathlib.Path(__file__).resolve().parent
LIBRARY_XML_PATH = LIBRARIES_DIR / "OwO-Custom-Parts.lbr"
LIBRARY_ARCHIVE_PATH = LIBRARIES_DIR / "OwO-Custom-Parts.flbr"
PASSIVE_DOC_PATH = LIBRARIES_DIR / "passive-bom-consolidation.md"
VERIFICATION_DOC_PATH = LIBRARIES_DIR / "library-verification-table.md"

REQUIRED_FUSION_ARCHIVE_ENTRIES = (
    "Manifest.dat",
    "Properties.dat",
    "Library Document Asset[Active]/Manifest.dat",
)
EMBEDDED_LIBRARY_BLOB_PREFIX = "Library Document Asset[Active]/electron.BlobParts/"
EMBEDDED_LIBRARY_SUFFIX = ".lbr"

FORBIDDEN_GENERIC_PREFIXES = (
    "GPLIB_",
    "SPARKFUN",
    "ADAFRUIT",
    "RCL_",
    "R-US_",
    "C-EU_",
    "GENERIC_",
)

REQUIRED_BOM_ATTRIBUTES = ("MANUFACTURER", "MPN", "SUPPLIER", "SUPPLIER_PN")

REQUIRED_ACTIVE_AND_CONNECTOR_SPECS: dict[str, dict[str, object]] = {
    "ESP32_S3_WROOM_1_N16R8_MCU": {
        "mpn": "ESP32-S3-WROOM-1-N16R8",
        "symbol_pins": 41,
        "smd_pads": 49,
        "pth_pads": 0,
        "npth_holes": 0,
        "has_thermal_paste_windowpane": True,
        "requires_rf_keepout": True,
    },
    "MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB": {
        "mpn": "USB2514B-AEZC",
        "symbol_pins": 37,
        "smd_pads": 37,
        "pth_pads": 0,
        "npth_holes": 0,
        "has_thermal_paste_windowpane": True,
    },
    "SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE": {
        "mpn": "CP2102N-A02-GQFN24R",
        "symbol_pins": 25,
        "smd_pads": 25,
        "pth_pads": 0,
        "npth_holes": 0,
        "has_thermal_paste_windowpane": True,
    },
    "ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER": {
        "mpn": "MAX98357AETE+T",
        "symbol_pins": 17,
        "smd_pads": 17,
        "pth_pads": 0,
        "npth_holes": 0,
        "has_thermal_paste_windowpane": True,
    },
    "TI_LM27762_BIPOLAR_AMOLED_PMIC": {
        "mpn": "LM27762DSSR",
        "symbol_pins": 13,
        "smd_pads": 13,
        "pth_pads": 0,
        "npth_holes": 0,
        "has_thermal_paste_windowpane": True,
    },
    "TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR": {
        "mpn": "TPS562201DDCR",
        "symbol_pins": 6,
        "smd_pads": 6,
        "pth_pads": 0,
        "npth_holes": 0,
    },
    "TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH": {
        "mpn": "TPS2553DBVR",
        "symbol_pins": 6,
        "smd_pads": 6,
        "pth_pads": 0,
        "npth_holes": 0,
    },
    "ST_USBLC6_2SC6_USB2_ESD_PROTECTION": {
        "mpn": "USBLC6-2SC6",
        "symbol_pins": 6,
        "smd_pads": 6,
        "pth_pads": 0,
        "npth_holes": 0,
    },
    "TI_TPS7A2033_LOW_NOISE_3V3_LDO": {
        "mpn": "TPS7A2033PDBVR",
        "symbol_pins": 5,
        "smd_pads": 5,
        "pth_pads": 0,
        "npth_holes": 0,
    },
    "TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER": {
        "mpn": "SN74LV1T34DBVR",
        "symbol_pins": 5,
        "smd_pads": 5,
        "pth_pads": 0,
        "npth_holes": 0,
    },
    "ONSEMI_MMBT3904_NPN_TRANSISTOR": {
        "mpn": "MMBT3904LT1G",
        "symbol_pins": 3,
        "smd_pads": 3,
        "pth_pads": 0,
        "npth_holes": 0,
    },
    "OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED": {
        "mpn": "SK6812MINI-E",
        "symbol_pins": 4,
        "smd_pads": 4,
        "pth_pads": 0,
        "npth_holes": 0,
        "requires_milling_layer": True,
    },
    "RASPBERRY_PI_RP2040_MICROCONTROLLER": {
        "mpn": "SC0914(7)",
        "symbol_pins": 57,
        "smd_pads": 57,
        "pth_pads": 0,
        "npth_holes": 0,
        "has_thermal_paste_windowpane": True,
        "requires_gang_stop_mask": True,
    },
    "GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH": {
        "mpn": "GD25Q16ESIGR",
        "symbol_pins": 8,
        "smd_pads": 8,
        "pth_pads": 0,
        "npth_holes": 0,
        "min_pad_center_span_mm": 6.0,
    },
    "TI_TPS2116_PRIORITY_POWER_MULTIPLEXER": {
        "mpn": "TPS2116DRLR",
        "symbol_pins": 8,
        "smd_pads": 8,
        "pth_pads": 0,
        "npth_holes": 0,
    },
    "TI_TS3USB221A_USB2_DATA_MULTIPLEXER": {
        "mpn": "TS3USB221ARSER",
        "symbol_pins": 10,
        "smd_pads": 10,
        "pth_pads": 0,
        "npth_holes": 0,
        "requires_gang_stop_mask": True,
    },
    "HIROSE_FH35C_45PIN_DISPLAY_ZIF": {
        "mpn": "FH35C-45S-0.3SHW(50)",
        "symbol_pins": 47,
        "smd_pads": 47,
        "pth_pads": 0,
        "npth_holes": 0,
        "requires_custom_cream": True,
    },
    "GCT_USB4105_USB_C_RECEPTACLE": {
        "mpn": "USB4105-GF-A",
        "symbol_pins": 13,
        "smd_pads": 12,
        "pth_pads": 4,
        "npth_holes": 2,
        "requires_milling_layer": True,
    },
    "MILL_MAX_829_5PIN_SPRING_POGO_HEADER": {
        "mpn": "829-22-005-20-001101",
        "symbol_pins": 5,
        "smd_pads": 0,
        "pth_pads": 5,
        "npth_holes": 2,
    },
    "MILL_MAX_399_5PIN_FLAT_POGO_TARGET": {
        "mpn": "399-10-105-10-008000",
        "symbol_pins": 5,
        "smd_pads": 0,
        "pth_pads": 5,
        "npth_holes": 0,
    },
    "JST_SM02B_GHS_TB_SPEAKER_HEADER": {
        "mpn": "SM02B-GHS-TB",
        "symbol_pins": 4,
        "smd_pads": 4,
        "pth_pads": 0,
        "npth_holes": 0,
    },
    "KAILH_CPG151101S11_MX_HOTSWAP_SOCKET": {
        "mpn": "CPG151101S11",
        "symbol_pins": 2,
        "smd_pads": 2,
        "pth_pads": 0,
        "npth_holes": 5,
    },
    "ABRACON_ABM8_24MHZ_CRYSTAL": {
        "mpn": "ABM8-24.000MHZ-B2-T",
        "symbol_pins": 4,
        "smd_pads": 4,
        "pth_pads": 0,
        "npth_holes": 0,
    },
    "ABRACON_ABM8_12MHZ_CRYSTAL": {
        "mpn": "ABM8-272-T3",
        "symbol_pins": 4,
        "smd_pads": 4,
        "pth_pads": 0,
        "npth_holes": 0,
    },
    "TDK_SPM4020T_3R3M_POWER_INDUCTOR": {
        "mpn": "SPM4020T-3R3M-LR",
        "symbol_pins": 2,
        "smd_pads": 2,
        "pth_pads": 0,
        "npth_holes": 0,
    },
}

REQUIRED_MECHANICAL_AND_TEST_DEVICES = (
    "BENCH_RECOVERY_TEST_PAD_DNP",
    "MOUNTING_HOLE_M2_5_NPTH",
    "MOUNTING_HOLE_M2_0_NPTH",
    "OPTICAL_FIDUCIAL_MARK_1MM",
)

REQUIRED_PASSIVE_RESISTOR_VALUES = (
    "0R",
    "27R4",
    "33R",
    "220R",
    "1K0",
    "5K1",
    "10K",
    "12K",
    "33K",
    "49K9",
    "56K",
    "100K",
    "200K",
    "330K",
)

REQUIRED_PASSIVE_CAPACITOR_VALUES = (
    "0603_15PF",
    "0603_27PF",
    "0603_100NF",
    "0603_1UF",
    "0603_2UF2",
    "0603_4UF7",
    "0603_10UF",
    "0805_22UF",
)

REQUIRED_SUPPLY_DEVICESETS = (
    "SUPPLY_GROUND_GND",
    "SUPPLY_USB_HOST_5V_VBUS",
    "SUPPLY_SYSTEM_3V3",
    "SUPPLY_SYSTEM_5V",
    "SUPPLY_AUDIO_AMPLIFIER_5V",
    "SUPPLY_DISPLAY_LOGIC_3V3",
    "SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD",
    "SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS",
    "SUPPLY_USB_PORT1_5V_VBUS",
    "SUPPLY_POGO_DOCK_PORT4_5V_VBUS",
    "SUPPLY_PAD_USBC_5V_VBUS",
    "SUPPLY_PAD_POGO_5V_VBUS",
    "SUPPLY_RP2040_CORE_1V1_DVDD",
)


def load_library_root() -> ET.Element:
    if not LIBRARY_XML_PATH.exists():
        raise AssertionError(f"Library XML not found: {LIBRARY_XML_PATH}")
    tree = ET.parse(LIBRARY_XML_PATH)
    root = tree.getroot()
    if root.tag != "eagle":
        raise AssertionError(f"Expected <eagle> root element, got <{root.tag}>")
    return root


def _index_unique(elements: list[ET.Element], kind: str) -> dict[str, ET.Element]:
    indexed: dict[str, ET.Element] = {}
    for el in elements:
        name = el.attrib["name"]
        if name in indexed:
            raise AssertionError(f"Duplicate {kind} name in library XML: {name}")
        indexed[name] = el
    return indexed


def index_library(root: ET.Element) -> tuple[dict[str, ET.Element], dict[str, ET.Element], dict[str, ET.Element]]:
    library = root.find("./drawing/library")
    if library is None:
        raise AssertionError("Missing ./drawing/library element")
    packages = _index_unique(library.findall("./packages/package"), "package")
    symbols = _index_unique(library.findall("./symbols/symbol"), "symbol")
    devicesets = _index_unique(library.findall("./devicesets/deviceset"), "deviceset")
    return packages, symbols, devicesets


def get_primary_device(deviceset: ET.Element) -> ET.Element:
    devices = deviceset.findall("./devices/device")
    if not devices:
        raise AssertionError(f"Deviceset {deviceset.attrib['name']} has no <device>")
    return devices[0]


def get_device_attributes(device: ET.Element) -> dict[str, str]:
    tech = device.find("./technologies/technology")
    if tech is None:
        return {}
    return {attr.attrib["name"]: attr.attrib.get("value", "") for attr in tech.findall("./attribute")}


def get_pad_to_pin_map(deviceset: ET.Element) -> dict[str, str]:
    return {c.attrib["pad"]: c.attrib["pin"] for c in get_primary_device(deviceset).findall("./connects/connect")}


def get_courtyard_x_extent(pkg: ET.Element) -> float:
    return max(
        abs(float(w.attrib[k]))
        for w in pkg.findall("./wire")
        if w.attrib.get("layer") == "39"
        for k in ("x1", "x2")
    )


def smd_rect(smd: ET.Element) -> tuple[float, float, float, float]:
    x = float(smd.attrib["x"])
    y = float(smd.attrib["y"])
    dx = float(smd.attrib["dx"])
    dy = float(smd.attrib["dy"])
    rot = smd.attrib.get("rot", "R0")
    if rot in ("R90", "R270"):
        dx, dy = dy, dx
    return (x - dx / 2.0, y - dy / 2.0, x + dx / 2.0, y + dy / 2.0)


def pad_rect(pad: ET.Element) -> tuple[float, float, float, float]:
    x = float(pad.attrib["x"])
    y = float(pad.attrib["y"])
    diam = float(pad.attrib["diameter"])
    shape = pad.attrib.get("shape", "round")
    rot = pad.attrib.get("rot", "R0")
    dx, dy = (2.0 * diam, diam) if shape == "long" else (diam, diam)
    if rot in ("R90", "R270"):
        dx, dy = dy, dx
    return (x - dx / 2.0, y - dy / 2.0, x + dx / 2.0, y + dy / 2.0)


def rects_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], eps: float = 1e-4) -> bool:
    return (a[0] < b[2] - eps) and (a[2] > b[0] + eps) and (a[1] < b[3] - eps) and (a[3] > b[1] + eps)


def point_to_rect_distance(px: float, py: float, rect: tuple[float, float, float, float]) -> float:
    dx = max(rect[0] - px, 0.0, px - rect[2])
    dy = max(rect[1] - py, 0.0, py - rect[3])
    return math.hypot(dx, dy)


def segment_to_rect_distance(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    rect: tuple[float, float, float, float],
    samples: int = 20,
) -> float:
    best = float("inf")
    for idx in range(samples + 1):
        t = idx / samples
        d = point_to_rect_distance(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, rect)
        if d < best:
            best = d
    return best


class TestOwOCustomPartsLibrary(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.root = load_library_root()
        cls.packages, cls.symbols, cls.devicesets = index_library(cls.root)

    def test_zero_generic_or_community_prefixes(self) -> None:
        all_names = list(self.packages) + list(self.symbols) + list(self.devicesets)
        self.assertGreater(len(all_names), 0)
        for name in all_names:
            upper = name.upper()
            for forbidden in FORBIDDEN_GENERIC_PREFIXES:
                self.assertFalse(
                    upper.startswith(forbidden),
                    f"Forbidden generic/community prefix '{forbidden}' found in '{name}'",
                )

    def test_verbose_plain_english_names(self) -> None:
        for ds_name in self.devicesets:
            self.assertGreaterEqual(len(ds_name), 8, f"Deviceset name too short/cryptic: {ds_name}")
            self.assertRegex(ds_name, r"^[A-Z0-9_]+$", f"Non-canonical deviceset name: {ds_name}")

    def test_all_required_active_and_connector_devices_present_and_verified(self) -> None:
        for ds_name, spec in REQUIRED_ACTIVE_AND_CONNECTOR_SPECS.items():
            with self.subTest(deviceset=ds_name):
                self.assertIn(ds_name, self.devicesets, f"Missing required deviceset: {ds_name}")
                ds = self.devicesets[ds_name]
                device = get_primary_device(ds)
                attrs = get_device_attributes(device)

                for required_attr in REQUIRED_BOM_ATTRIBUTES:
                    self.assertIn(required_attr, attrs, f"{ds_name} missing BOM attribute {required_attr}")
                    self.assertTrue(attrs[required_attr].strip(), f"{ds_name} empty BOM attribute {required_attr}")
                self.assertEqual(attrs["MPN"], spec["mpn"], f"{ds_name} MPN mismatch")

                gates = ds.findall("./gates/gate")
                self.assertGreaterEqual(len(gates), 1)
                total_sym_pins = sum(len(self.symbols[g.attrib["symbol"]].findall("./pin")) for g in gates)
                self.assertEqual(total_sym_pins, spec["symbol_pins"], f"{ds_name} symbol pin count mismatch")

                pkg_name = device.attrib["package"]
                pkg = self.packages[pkg_name]
                smds = pkg.findall("./smd")
                pads = pkg.findall("./pad")
                holes = pkg.findall("./hole")
                self.assertEqual(len(smds), spec["smd_pads"], f"{ds_name} SMD pad count mismatch")
                self.assertEqual(len(pads), spec["pth_pads"], f"{ds_name} PTH pad count mismatch")
                self.assertEqual(len(holes), spec["npth_holes"], f"{ds_name} NPTH hole count mismatch")

                if spec.get("has_thermal_paste_windowpane"):
                    cream_rects = [r for r in pkg.findall("./rectangle") if r.attrib.get("layer") == "31"]
                    self.assertGreaterEqual(
                        len(cream_rects),
                        2,
                        f"{ds_name} thermal pad must have segmented window-pane tCream (layer 31) rectangles",
                    )

                if spec.get("requires_milling_layer"):
                    mill_wires = [w for w in pkg.findall("./wire") if w.attrib.get("layer") == "46"]
                    self.assertGreaterEqual(len(mill_wires), 4, f"{ds_name} missing layer 46 Milling outline")

                if spec.get("requires_gang_stop_mask"):
                    stop_rects = [r for r in pkg.findall("./rectangle") if r.attrib.get("layer") == "29"]
                    self.assertGreaterEqual(len(stop_rects), 2, f"{ds_name} missing gang-opened tStop (layer 29)")

                if spec.get("requires_custom_cream"):
                    cream_rects = [r for r in pkg.findall("./rectangle") if r.attrib.get("layer") == "31"]
                    self.assertGreaterEqual(len(cream_rects), 45, f"{ds_name} missing custom 0.10mm-stencil tCream")

                if spec.get("requires_rf_keepout"):
                    restrict_rects = [
                        r for r in pkg.findall("./rectangle") if r.attrib.get("layer") in ("41", "42", "43")
                    ]
                    self.assertGreaterEqual(len(restrict_rects), 2, f"{ds_name} missing RF copper keepout layers")

                if "min_pad_center_span_mm" in spec:
                    xs = [float(s.attrib["x"]) for s in smds]
                    span = max(xs) - min(xs)
                    self.assertGreaterEqual(
                        span,
                        float(spec["min_pad_center_span_mm"]),
                        f"{ds_name} SOP-8 pad span {span:.2f} mm is too narrow for 208-mil package",
                    )

    def test_critical_datasheet_pinout_locks(self) -> None:
        # 1. TI TPS2553DBVR (SOT-23-6 DBV): 1=IN, 2=GND, 3=EN, 4=FAULT_N, 5=ILIM, 6=OUT
        tps_connects = get_pad_to_pin_map(self.devicesets["TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH"])
        self.assertEqual(tps_connects["1"], "POWER_INPUT_IN")
        self.assertEqual(tps_connects["2"], "GROUND")
        self.assertEqual(tps_connects["3"], "ENABLE_ACTIVE_HIGH")
        self.assertEqual(tps_connects["4"], "OVERCURRENT_FAULT_N")
        self.assertEqual(tps_connects["5"], "CURRENT_LIMIT_SET_ILIM")
        self.assertEqual(tps_connects["6"], "POWER_OUTPUT_OUT")

        # 2. Opsco SK6812MINI-E: 1=VDD, 2=DOUT, 3=GND (chamfer!), 4=DIN
        led_connects = get_pad_to_pin_map(self.devicesets["OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED"])
        self.assertEqual(led_connects["1"], "POWER_5V_VDD")
        self.assertEqual(led_connects["2"], "DATA_OUTPUT_DOUT")
        self.assertEqual(led_connects["3"], "GROUND_CHAMFER_PIN3")
        self.assertEqual(led_connects["4"], "DATA_INPUT_DIN")

        # 3. ESP32-S3-WROOM-1-N16R8: GPIO35-37 strictly NC + V3 audio GPIOs match owo_pins.h
        esp_connects = get_pad_to_pin_map(self.devicesets["ESP32_S3_WROOM_1_N16R8_MCU"])
        for pad_num, gpio in (("28", "35"), ("29", "36"), ("30", "37")):
            self.assertIn("DO_NOT_CONNECT_OCTAL_PSRAM", esp_connects[pad_num])
            self.assertIn(gpio, esp_connects[pad_num])
        self.assertEqual(esp_connects["6"], "GPIO6_AUDIO_I2S_BCLK")
        self.assertEqual(esp_connects["7"], "GPIO7_AUDIO_I2S_LRCLK")
        self.assertEqual(esp_connects["8"], "GPIO15_AUDIO_I2S_DIN")
        self.assertEqual(esp_connects["9"], "GPIO16_AUDIO_AMP_SD_MODE")
        self.assertEqual(esp_connects["31"], "GPIO38_AUDIO_POWER_ENABLE")

        # 4. ADR-0012: 5-pin Mill-Max 829/399 lock (NO 4-pin -004/-104, NO -009000, NO DRV5032 Hall sensor!)
        mm829_connects = get_pad_to_pin_map(self.devicesets["MILL_MAX_829_5PIN_SPRING_POGO_HEADER"])
        self.assertEqual(mm829_connects["1"], "PIN1_POWER_5V_VBUS")
        self.assertEqual(mm829_connects["2"], "PIN2_USB_D_MINUS")
        self.assertEqual(mm829_connects["3"], "PIN3_USB_D_PLUS")
        self.assertEqual(mm829_connects["4"], "PIN4_GROUND")
        self.assertEqual(mm829_connects["5"], "PIN5_POGO_DOCK_ID")

        mm399_attrs = get_device_attributes(get_primary_device(self.devicesets["MILL_MAX_399_5PIN_FLAT_POGO_TARGET"]))
        self.assertEqual(mm399_attrs["MPN"], "399-10-105-10-008000")
        self.assertNotIn("009000", mm399_attrs["MPN"])
        for ds_name in self.devicesets:
            self.assertNotIn("DRV5032", ds_name, "ADR-0012 removed TI DRV5032FADBZR Hall sensor")
            self.assertNotIn("829_4PIN", ds_name, "ADR-0012 replaced 4-pin pogo with 5-pin")
            self.assertNotIn("399_4PIN", ds_name, "ADR-0012 replaced 4-pin target with 5-pin")

        # 5. Hirose FH35C explicitly flags #22 Pin-1 dry-fit verification gate
        fh35c_attrs = get_device_attributes(get_primary_device(self.devicesets["HIROSE_FH35C_45PIN_DISPLAY_ZIF"]))
        self.assertIn("#22", fh35c_attrs.get("VERIFICATION_GATE", ""))

        # 6. TI TPS2116DRLR SOT-583 strictly has NO thermal pad (8 pads only, none named EP/PAD/9)
        tps2116_pkg = self.packages[get_primary_device(self.devicesets["TI_TPS2116_PRIORITY_POWER_MULTIPLEXER"]).attrib["package"]]
        tps2116_pads = {s.attrib["name"] for s in tps2116_pkg.findall("./smd")}
        self.assertEqual(tps2116_pads, {"1", "2", "3", "4", "5", "6", "7", "8"})

        # 7. Silicon Labs CP2102N is QFN-24 (4x4 mm), NOT QFN-28
        cp_pkg = self.packages[get_primary_device(self.devicesets["SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE"]).attrib["package"]]
        cp_xs = [abs(float(s.attrib["x"])) for s in cp_pkg.findall("./smd")]
        self.assertLess(max(cp_xs), 2.3, "CP2102N footprint exceeds 4x4 mm QFN-24 envelope (looks like QFN-28)")

        # 8. Microchip USB2514B Pin 30 = USBDM_UP (D-), Pin 31 = USBDP_UP (D+) per DS00001692E p.9 & 11
        hub_connects = get_pad_to_pin_map(self.devicesets["MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB"])
        self.assertEqual(hub_connects["30"], "USB_UPSTREAM_D_NEGATIVE_USBDM_UP")
        self.assertEqual(hub_connects["31"], "USB_UPSTREAM_D_POSITIVE_USBDP_UP")

        # 9. TPS562201 SW pin direction is 'out' for clean ERC on passive inductor L1
        buck_sym = self.symbols["TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR_SYMBOL"]
        sw_pin = next(p for p in buck_sym.findall("./pin") if p.attrib["name"] == "SWITCH_NODE_OUTPUT_SW")
        self.assertEqual(sw_pin.attrib["direction"], "out")

    def test_mechanical_test_pads_fiducials_and_supplies_present(self) -> None:
        for name in REQUIRED_MECHANICAL_AND_TEST_DEVICES:
            self.assertIn(name, self.devicesets, f"Missing mechanical/test deviceset: {name}")
        for supply_name in REQUIRED_SUPPLY_DEVICESETS:
            self.assertIn(supply_name, self.devicesets, f"Missing supply deviceset: {supply_name}")
        # Optical fiducial & mounting holes MUST carry layer 41/42 copper restrict barriers
        fid_pkg = self.packages["OPTICAL_FIDUCIAL_ENIG_1P0MM"]
        self.assertTrue(any(c.attrib.get("layer") == "41" for c in fid_pkg.findall("./circle")))
        for mh_pkg_name in ("MOUNTING_HOLE_M2_5_NPTH_2P7MM", "MOUNTING_HOLE_M2_0_NPTH_2P2MM"):
            mh_pkg = self.packages[mh_pkg_name]
            layers = {c.attrib.get("layer") for c in mh_pkg.findall("./circle")}
            self.assertTrue({"41", "42"}.issubset(layers), f"{mh_pkg_name} missing 41/42 copper restrict")

    def test_consolidated_passive_bom_completeness_and_sku_bounds(self) -> None:
        resistor_ds = [n for n in self.devicesets if n.startswith("RESISTOR_0603_")]
        capacitor_ds = [n for n in self.devicesets if n.startswith("CAPACITOR_")]
        inductor_ds = [n for n in self.devicesets if "INDUCTOR" in n]

        self.assertLessEqual(len(resistor_ds), 14, f"Too many resistor SKUs ({len(resistor_ds)} > 14): {resistor_ds}")
        self.assertLessEqual(len(capacitor_ds), 8, f"Too many capacitor SKUs ({len(capacitor_ds)} > 8): {capacitor_ds}")
        self.assertEqual(len(inductor_ds), 1, f"Expected exactly 1 power inductor SKU, got: {inductor_ds}")
        for cap_name in capacitor_ds:
            self.assertNotIn("18PF", cap_name, "Erroneous 18 pF crystal load cap must be replaced by 27 pF / 15 pF")

        for pool, values, kind in (
            (resistor_ds, REQUIRED_PASSIVE_RESISTOR_VALUES, "0603 resistor"),
            (capacitor_ds, REQUIRED_PASSIVE_CAPACITOR_VALUES, "MLCC capacitor"),
        ):
            for val in values:
                matches = [n for n in pool if n.endswith(f"_{val}")]
                self.assertEqual(len(matches), 1, f"Missing consolidated {kind} for {val}")
                attrs = get_device_attributes(get_primary_device(self.devicesets[matches[0]]))
                for req in REQUIRED_BOM_ATTRIBUTES:
                    self.assertTrue(attrs.get(req, "").strip(), f"{matches[0]} missing {req}")

    def test_all_referenced_layers_declared_and_connects_valid(self) -> None:
        declared_layers = {el.attrib["number"] for el in self.root.findall("./drawing/layers/layer")}
        for container_name, container in list(self.packages.items()) + list(self.symbols.items()):
            for child in container:
                layer = child.attrib.get("layer")
                if layer is not None:
                    self.assertIn(layer, declared_layers, f"{container_name} uses undeclared layer {layer}")

        for sym_name, sym in self.symbols.items():
            pin_names = [p.attrib["name"] for p in sym.findall("./pin")]
            self.assertEqual(len(pin_names), len(set(pin_names)), f"Duplicate pin name in symbol {sym_name}")

        for pkg_name, pkg in self.packages.items():
            pad_names = [el.attrib["name"] for el in pkg.findall("./smd") + pkg.findall("./pad")]
            self.assertEqual(len(pad_names), len(set(pad_names)), f"Duplicate pad name in package {pkg_name}")

        for ds_name, ds in self.devicesets.items():
            with self.subTest(deviceset=ds_name):
                gates = {g.attrib["name"]: self.symbols[g.attrib["symbol"]] for g in ds.findall("./gates/gate")}
                for device in ds.findall("./devices/device"):
                    pkg_name = device.attrib.get("package", "")
                    if not pkg_name:
                        continue
                    pkg = self.packages[pkg_name]
                    pkg_pads = {el.attrib["name"] for el in pkg.findall("./smd") + pkg.findall("./pad")}
                    connected_pins: set[tuple[str, str]] = set()
                    claimed_pads: set[str] = set()
                    for conn in device.findall("./connects/connect"):
                        gate_name = conn.attrib["gate"]
                        pin_name = conn.attrib["pin"]
                        pad_tokens = conn.attrib["pad"].split()
                        self.assertIn(gate_name, gates, f"{ds_name} connect references unknown gate {gate_name}")
                        sym_pins = {p.attrib["name"] for p in gates[gate_name].findall("./pin")}
                        self.assertIn(pin_name, sym_pins, f"{ds_name} connect references unknown pin {pin_name}")
                        if len(pad_tokens) > 1:
                            self.assertEqual(conn.attrib.get("route"), "all", f"{ds_name} multi-pad connect {pin_name} missing route='all'")
                        for pad_tok in pad_tokens:
                            self.assertIn(pad_tok, pkg_pads, f"{ds_name} connect references unknown pad {pad_tok}")
                            self.assertNotIn(pad_tok, claimed_pads, f"{ds_name} maps pad {pad_tok} to multiple pins")
                            claimed_pads.add(pad_tok)
                        connected_pins.add((gate_name, pin_name))

                    for gate_name, sym in gates.items():
                        for pin in sym.findall("./pin"):
                            self.assertIn(
                                (gate_name, pin.attrib["name"]),
                                connected_pins,
                                f"{ds_name} has unconnected symbol pin {gate_name}.{pin.attrib['name']}",
                            )

    def test_zero_overlapping_copper_pads_in_any_package(self) -> None:
        for pkg_name, pkg in self.packages.items():
            with self.subTest(package=pkg_name):
                pths = [(p.attrib["name"], pad_rect(p)) for p in pkg.findall("./pad")]
                smds_by_layer: dict[str, list[tuple[str, tuple[float, float, float, float]]]] = {}
                for s in pkg.findall("./smd"):
                    layer = s.attrib.get("layer", "1")
                    smds_by_layer.setdefault(layer, []).append((s.attrib["name"], smd_rect(s)))

                # Check SMD-vs-SMD and SMD-vs-PTH on every copper layer
                for layer in ("1", "16"):
                    combined = list(smds_by_layer.get(layer, [])) + pths
                    for i in range(len(combined)):
                        for j in range(i + 1, len(combined)):
                            name_a, ra = combined[i]
                            name_b, rb = combined[j]
                            self.assertFalse(
                                rects_overlap(ra, rb),
                                f"Package {pkg_name} layer {layer} has overlapping copper pads {name_a} and {name_b}: {ra} vs {rb}",
                            )

                # Zero degenerate zero-length wires on Layer 46 Milling in ANY package
                for w in pkg.findall("./wire"):
                    if w.attrib.get("layer") == "46":
                        seg_len = math.hypot(
                            float(w.attrib["x2"]) - float(w.attrib["x1"]),
                            float(w.attrib["y2"]) - float(w.attrib["y1"]),
                        )
                        self.assertGreater(
                            seg_len,
                            1e-4,
                            f"Package {pkg_name} has degenerate zero-length layer 46 milling wire",
                        )

    def test_silkscreen_dfm_width_and_tstop_clearance(self) -> None:
        """Enforce PCBWay matte-black LPI silkscreen DFM: >=0.15 mm line width & >=0.15 mm clearance to tStop."""
        mask_expansion = 0.05
        min_clearance = 0.15
        for pkg_name, pkg in self.packages.items():
            with self.subTest(package=pkg_name):
                top_stop_rects = []
                for s in pkg.findall("./smd"):
                    if s.attrib.get("layer", "1") == "1" and s.attrib.get("stop", "yes") != "no":
                        x1, y1, x2, y2 = smd_rect(s)
                        top_stop_rects.append((x1 - mask_expansion, y1 - mask_expansion, x2 + mask_expansion, y2 + mask_expansion))
                for p in pkg.findall("./pad"):
                    x1, y1, x2, y2 = pad_rect(p)
                    top_stop_rects.append((x1 - mask_expansion, y1 - mask_expansion, x2 + mask_expansion, y2 + mask_expansion))
                for r in pkg.findall("./rectangle"):
                    if r.attrib.get("layer") == "29":
                        top_stop_rects.append(
                            (float(r.attrib["x1"]), float(r.attrib["y1"]), float(r.attrib["x2"]), float(r.attrib["y2"]))
                        )

                for elem in pkg.findall("./wire") + pkg.findall("./circle"):
                    layer = elem.attrib.get("layer")
                    if layer not in ("21", "22"):
                        continue
                    width = float(elem.attrib["width"])
                    self.assertGreaterEqual(width, 0.15 - 1e-4, f"{pkg_name} silkscreen width {width} < 0.15 mm")
                    if layer != "21":
                        continue
                    if elem.tag == "circle":
                        cx, cy, rad = float(elem.attrib["x"]), float(elem.attrib["y"]), float(elem.attrib["radius"])
                        for sr in top_stop_rects:
                            clr = point_to_rect_distance(cx, cy, sr) - (rad + width / 2.0)
                            # Allow enclosing silkscreen ring around a pad (e.g. TEST_PAD circle strictly outside pad)
                            inside_ring = (
                                cx - rad + width / 2.0 <= sr[0]
                                and cx + rad - width / 2.0 >= sr[2]
                                and cy - rad + width / 2.0 <= sr[1]
                                and cy + rad - width / 2.0 >= sr[3]
                            )
                            if inside_ring:
                                max_corner = max(
                                    math.hypot(sr[ix] - cx, sr[iy] - cy)
                                    for ix in (0, 2)
                                    for iy in (1, 3)
                                )
                                # For a round pad (roundness=100), effective radius is half-width
                                pad_r = (sr[2] - sr[0]) / 2.0
                                ring_clr = (rad - width / 2.0) - pad_r
                                self.assertGreaterEqual(
                                    ring_clr,
                                    min_clearance - 1e-3,
                                    f"{pkg_name} silk ring clearance {ring_clr:.3f} < 0.15 mm (max_corner={max_corner:.3f})",
                                )
                            else:
                                self.assertGreaterEqual(
                                    clr,
                                    min_clearance - 1e-3,
                                    f"{pkg_name} silk circle @ ({cx},{cy}) clears tStop {sr} by {clr:.3f} < 0.15 mm",
                                )
                    else:
                        x1, y1 = float(elem.attrib["x1"]), float(elem.attrib["y1"])
                        x2, y2 = float(elem.attrib["x2"]), float(elem.attrib["y2"])
                        for sr in top_stop_rects:
                            clr = segment_to_rect_distance(x1, y1, x2, y2, sr) - width / 2.0
                            self.assertGreaterEqual(
                                clr,
                                min_clearance - 1e-3,
                                f"{pkg_name} silk wire ({x1},{y1})->({x2},{y2}) clears tStop {sr} by {clr:.3f} < 0.15 mm",
                            )

    def test_27_component_datasheet_audit_regression_locks(self) -> None:
        """Explicit regression tests locking every single bug caught in the 27-subagent datasheet audit."""
        # Audit #1: ESP32-S3-WROOM-1-N16R8 (+0.45 mm side-pad shift, restrict y1=6.75, silk dot >= 0.20 mm clear)
        esp_pkg = self.packages["ESP32_S3_WROOM_1_MODULE_41PIN"]
        esp_smds = {s.attrib["name"]: s for s in esp_pkg.findall("./smd")}
        self.assertAlmostEqual(float(esp_smds["1"].attrib["y"]), 5.26, places=3)
        self.assertAlmostEqual(float(esp_smds["14"].attrib["y"]), -11.25, places=3)
        self.assertAlmostEqual(float(esp_smds["27"].attrib["y"]), -11.25, places=3)
        self.assertAlmostEqual(float(esp_smds["40"].attrib["y"]), 5.26, places=3)
        pad1_top = float(esp_smds["1"].attrib["y"]) + float(esp_smds["1"].attrib["dy"]) / 2.0
        for layer in ("41", "42", "43"):
            rects = [r for r in esp_pkg.findall("./rectangle") if r.attrib.get("layer") == layer]
            self.assertEqual(len(rects), 1)
            self.assertAlmostEqual(float(rects[0].attrib["y1"]), 6.75, places=3)
            self.assertGreater(float(rects[0].attrib["y1"]) - pad1_top, 1.0)
        esp_dots = [c for c in esp_pkg.findall("./circle") if c.attrib.get("layer") == "21"]
        self.assertEqual(len(esp_dots), 1)
        dot_x, dot_y = float(esp_dots[0].attrib["x"]), float(esp_dots[0].attrib["y"])
        dot_r = float(esp_dots[0].attrib["radius"]) + float(esp_dots[0].attrib["width"]) / 2.0
        self.assertGreaterEqual(math.hypot(dot_x - (-9.50), dot_y - pad1_top) - dot_r, 0.20)

        # Audit #2: USB2514B-AEZC (GD/GE = 4.60..4.70 mm, pads 0.28x0.90 @ ±2.75..±2.80)
        hub_pkg = self.packages["QFN36_6X6MM_0P50MM_EPAD3P7"]
        hub_smds = {s.attrib["name"]: s for s in hub_pkg.findall("./smd")}
        self.assertAlmostEqual(abs(float(hub_smds["1"].attrib["x"])), 2.75, places=3)
        self.assertAlmostEqual(float(hub_smds["1"].attrib["dx"]), 0.90, places=3)
        self.assertAlmostEqual(float(hub_smds["1"].attrib["dy"]), 0.28, places=3)
        gd_inner_span = 2.0 * (abs(float(hub_smds["1"].attrib["x"])) - float(hub_smds["1"].attrib["dx"]) / 2.0)
        self.assertGreaterEqual(gd_inner_span, 4.59)
        self.assertLessEqual(gd_inner_span, 4.71)

        # Audit #3: CP2102N-A02-GQFN24R (Pin 15=SUSPENDb, Pin 17=SUSPEND, 0.30x0.85, 2.55 EPAD, 4x 0.90 paste, no C135541)
        cp_ds = self.devicesets["SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE"]
        cp_dev = get_primary_device(cp_ds)
        cp_connects = get_pad_to_pin_map(cp_ds)
        self.assertEqual(cp_connects["15"], "USB_SUSPEND_ACTIVE_LOW_OUTPUT")
        self.assertEqual(cp_connects["17"], "USB_SUSPEND_OUTPUT")
        cp_attrs = get_device_attributes(cp_dev)
        self.assertNotIn("C135541", cp_attrs["SUPPLIER_PN"])
        self.assertIn("silabs-cp2102n.pdf", cp_attrs["DATASHEET"])
        cp_pkg = self.packages[cp_dev.attrib["package"]]
        cp_smds = {s.attrib["name"]: s for s in cp_pkg.findall("./smd")}
        self.assertAlmostEqual(float(cp_smds["1"].attrib["dx"]), 0.85, places=3)
        self.assertAlmostEqual(float(cp_smds["1"].attrib["dy"]), 0.30, places=3)
        self.assertAlmostEqual(float(cp_smds["25"].attrib["dx"]), 2.55, places=3)
        self.assertAlmostEqual(float(cp_smds["25"].attrib["dy"]), 2.55, places=3)
        cp_cream = [r for r in cp_pkg.findall("./rectangle") if r.attrib.get("layer") == "31"]
        self.assertEqual(len(cp_cream), 4)
        for r in cp_cream:
            self.assertAlmostEqual(float(r.attrib["x2"]) - float(r.attrib["x1"]), 0.90, places=3)
            self.assertAlmostEqual(float(r.attrib["y2"]) - float(r.attrib["y1"]), 0.90, places=3)

        # Audit #4: MAX98357AETE+T (EPAD 1.10x1.10 mm, all tCream strictly inside ±0.55 mm, 50-65% fill)
        amp_dev = get_primary_device(self.devicesets["ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER"])
        amp_pkg = self.packages[amp_dev.attrib["package"]]
        amp_smds = {s.attrib["name"]: s for s in amp_pkg.findall("./smd")}
        self.assertAlmostEqual(float(amp_smds["17"].attrib["dx"]), 1.10, places=3)
        self.assertAlmostEqual(float(amp_smds["17"].attrib["dy"]), 1.10, places=3)
        amp_cream = [r for r in amp_pkg.findall("./rectangle") if r.attrib.get("layer") == "31"]
        self.assertEqual(len(amp_cream), 4)
        paste_area = 0.0
        for r in amp_cream:
            x1, y1, x2, y2 = (float(r.attrib[k]) for k in ("x1", "y1", "x2", "y2"))
            self.assertGreaterEqual(x1, -0.55)
            self.assertLessEqual(x2, 0.55)
            self.assertGreaterEqual(y1, -0.55)
            self.assertLessEqual(y2, 0.55)
            paste_area += (x2 - x1) * (y2 - y1)
        fill_ratio = paste_area / (1.10 * 1.10)
        self.assertGreaterEqual(fill_ratio, 0.50)
        self.assertLessEqual(fill_ratio, 0.65)

        # Audit #5: TPS7A2033PDBVR (TI DBV0005A x=±1.30, 1.10x0.60, courtyard > ±1.85, primary SBVS338H)
        sot5_pkg = self.packages["SOT23_5_0P95MM_PITCH"]
        sot5_smds = {s.attrib["name"]: s for s in sot5_pkg.findall("./smd")}
        self.assertAlmostEqual(float(sot5_smds["1"].attrib["x"]), -1.30, places=3)
        self.assertAlmostEqual(float(sot5_smds["5"].attrib["x"]), 1.30, places=3)
        self.assertAlmostEqual(float(sot5_smds["1"].attrib["dx"]), 1.10, places=3)
        self.assertAlmostEqual(float(sot5_smds["1"].attrib["dy"]), 0.60, places=3)
        self.assertGreater(get_courtyard_x_extent(sot5_pkg), 1.85)
        ldo_attrs = get_device_attributes(get_primary_device(self.devicesets["TI_TPS7A2033_LOW_NOISE_3V3_LDO"]))
        self.assertIn("tps7a20.pdf", ldo_attrs["DATASHEET"])

        # Audit #6: Hirose FH35C-45S-0.3SHW(50) (2.15 inner gap, 3.60 outer span, 2.40 paste gap, tabs 46/47 @ ±7.30,+1.125)
        fh_pkg = self.packages["HIROSE_FH35C_45PIN_0P3MM_STAGGERED"]
        fh_smds = {s.attrib["name"]: s for s in fh_pkg.findall("./smd")}
        odd_r = smd_rect(fh_smds["1"])
        even_r = smd_rect(fh_smds["2"])
        self.assertAlmostEqual(odd_r[1] - even_r[3], 2.150, places=3)
        self.assertAlmostEqual(odd_r[3] - even_r[1], 3.600, places=3)
        self.assertAlmostEqual(float(fh_smds["46"].attrib["x"]), -7.30, places=3)
        self.assertAlmostEqual(float(fh_smds["46"].attrib["y"]), 1.125, places=3)
        self.assertAlmostEqual(float(fh_smds["46"].attrib["dx"]), 0.40, places=3)
        self.assertAlmostEqual(float(fh_smds["46"].attrib["dy"]), 0.95, places=3)
        self.assertEqual(fh_smds["46"].attrib.get("cream"), "no")
        fh_cream = [r for r in fh_pkg.findall("./rectangle") if r.attrib.get("layer") == "31"]
        self.assertEqual(len(fh_cream), 47)
        odd_sig_paste = [r for r in fh_cream if math.isclose(float(r.attrib["y2"]), 1.8, abs_tol=1e-4) and abs(float(r.attrib["x1"])) < 7.0]
        even_sig_paste = [r for r in fh_cream if math.isclose(float(r.attrib["y1"]), -1.8, abs_tol=1e-4) and abs(float(r.attrib["x1"])) < 7.0]
        self.assertEqual(len(odd_sig_paste), 23)
        self.assertEqual(len(even_sig_paste), 22)
        self.assertAlmostEqual(float(odd_sig_paste[0].attrib["y1"]) - float(even_sig_paste[0].attrib["y2"]), 2.400, places=3)

        # Audit #7: GCT USB4105-GF-A (SMDs y=4.755, SHIELD_3/4 y=4.18, NPTH y=3.68, R90 shields, PCB_EDGE y=-2.60)
        usbc_pkg = self.packages["GCT_USB4105_GF_A_USBC_16PIN"]
        for s in usbc_pkg.findall("./smd"):
            self.assertAlmostEqual(float(s.attrib["y"]), 4.755, places=3)
        usbc_pads = {p.attrib["name"]: p for p in usbc_pkg.findall("./pad")}
        for pname in ("SHIELD_1", "SHIELD_2", "SHIELD_3", "SHIELD_4"):
            self.assertEqual(usbc_pads[pname].attrib.get("rot"), "R90")
        self.assertAlmostEqual(float(usbc_pads["SHIELD_3"].attrib["y"]), 4.18, places=3)
        self.assertAlmostEqual(float(usbc_pads["SHIELD_4"].attrib["y"]), 4.18, places=3)
        usbc_holes = sorted((float(h.attrib["x"]), float(h.attrib["y"]), float(h.attrib["drill"])) for h in usbc_pkg.findall("./hole"))
        self.assertEqual(usbc_holes, [(-2.89, 3.68, 0.65), (2.89, 3.68, 0.65)])
        edge_wires = [w for w in usbc_pkg.findall("./wire") if w.attrib.get("layer") == "48"]
        self.assertTrue(any(abs(float(w.attrib["y1"]) - (-2.60)) < 1e-3 for w in edge_wires))
        self.assertIn("3.31 mm", usbc_pkg.findtext("./description", ""))

        # Audit #8: Mill-Max 829-22-005-20-001101 (2x NPTH alignment holes @ ±5.08,-3.76; drill >= 0.84; -Y body; Z_pogo=10.17)
        mm829_pkg = self.packages["MILL_MAX_829_5PIN_RA_POGO_THT"]
        for p in mm829_pkg.findall("./pad"):
            self.assertGreaterEqual(float(p.attrib["drill"]), 0.84)
        mm829_holes = sorted((float(h.attrib["x"]), float(h.attrib["y"]), float(h.attrib["drill"])) for h in mm829_pkg.findall("./hole"))
        self.assertEqual(len(mm829_holes), 2)
        self.assertAlmostEqual(mm829_holes[0][0], -5.08, places=3)
        self.assertAlmostEqual(mm829_holes[0][1], -3.76, places=3)
        self.assertGreaterEqual(mm829_holes[0][2], 1.45)
        self.assertAlmostEqual(mm829_holes[1][0], 5.08, places=3)
        self.assertAlmostEqual(mm829_holes[1][1], -3.76, places=3)
        self.assertGreaterEqual(mm829_holes[1][2], 1.45)
        mm829_docu_ys = [float(w.attrib[k]) for w in mm829_pkg.findall("./wire") if w.attrib.get("layer") == "51" for k in ("y1", "y2")]
        self.assertAlmostEqual(min(mm829_docu_ys), -10.54, places=2)
        self.assertLess(max(mm829_docu_ys), 0.50)
        self.assertIn("10.17 mm", mm829_pkg.findtext("./description", ""))

        # Audit #9: Mill-Max 399-10-105-10-008000 (drill 0.66..0.70, +Y target face @ +5.588, Z_pogo=10.17, fixed URL)
        mm399_pkg = self.packages["MILL_MAX_399_5PIN_RA_TARGET_THT"]
        for p in mm399_pkg.findall("./pad"):
            self.assertGreaterEqual(float(p.attrib["drill"]), 0.65)
            self.assertLessEqual(float(p.attrib["drill"]), 0.70)
        mm399_docu_ys = [float(w.attrib[k]) for w in mm399_pkg.findall("./wire") if w.attrib.get("layer") == "51" for k in ("y1", "y2")]
        self.assertAlmostEqual(max(mm399_docu_ys), 5.588, places=3)
        self.assertGreaterEqual(min(mm399_docu_ys), -0.01)
        self.assertIn("10.17 mm", mm399_pkg.findtext("./description", ""))
        mm399_attrs = get_device_attributes(get_primary_device(self.devicesets["MILL_MAX_399_5PIN_FLAT_POGO_TARGET"]))
        self.assertIn("mill-max-399-10-105-10-008000.pdf", mm399_attrs["DATASHEET"])

        # Audit #10: Opsco SK6812MINI-E (CW Layer 1: 1=TR, 2=BR, 3=BL chamfer, 4=TL; 3.60x3.20 cutout; >=0.30 mm clearance)
        led_pkg = self.packages["SK6812MINI_E_REVERSE_MOUNT_CUTOUT"]
        led_smds = {s.attrib["name"]: s for s in led_pkg.findall("./smd")}
        self.assertGreater(float(led_smds["1"].attrib["x"]), 0)
        self.assertGreater(float(led_smds["1"].attrib["y"]), 0)
        self.assertGreater(float(led_smds["2"].attrib["x"]), 0)
        self.assertLess(float(led_smds["2"].attrib["y"]), 0)
        self.assertLess(float(led_smds["3"].attrib["x"]), 0)
        self.assertLess(float(led_smds["3"].attrib["y"]), 0)
        self.assertLess(float(led_smds["4"].attrib["x"]), 0)
        self.assertGreater(float(led_smds["4"].attrib["y"]), 0)
        mill_xs = [abs(float(w.attrib[k])) for w in led_pkg.findall("./wire") if w.attrib.get("layer") == "46" for k in ("x1", "x2")]
        mill_ys = [abs(float(w.attrib[k])) for w in led_pkg.findall("./wire") if w.attrib.get("layer") == "46" for k in ("y1", "y2")]
        self.assertAlmostEqual(max(mill_xs), 1.80, places=3)
        self.assertAlmostEqual(max(mill_ys), 1.60, places=3)
        inner_pad_x = min(min(abs(smd_rect(s)[0]), abs(smd_rect(s)[2])) for s in led_smds.values())
        self.assertGreaterEqual(inner_pad_x - max(mill_xs), 0.30 - 1e-4)

        # Audit #12: TDK SPM4020T-3R3M-LR unified dual-source pads (1.65 mm TDK inner gap, 5.20 mm Bourns outer span)
        ind_pkg = self.packages["INDUCTOR_SMD_4441_SPM4020T"]
        ind_smds = {s.attrib["name"]: smd_rect(s) for s in ind_pkg.findall("./smd")}
        self.assertAlmostEqual(ind_smds["2"][0] - ind_smds["1"][2], 1.650, places=3)
        self.assertAlmostEqual(ind_smds["2"][2] - ind_smds["1"][0], 5.200, places=3)
        ind_attrs = get_device_attributes(get_primary_device(self.devicesets["TDK_SPM4020T_3R3M_POWER_INDUCTOR"]))
        self.assertIn("spm4020-lr", ind_attrs["DATASHEET"])

        # Audit #13: Kailh CPG151101S11 (layer="16" bottom SMD @ -7.36/+6.09, Ø3.00 mm boss holes, top-view chirality)
        kailh_pkg = self.packages["KAILH_CPG151101S11_MX_5PIN_HOTSWAP"]
        kailh_smds = {s.attrib["name"]: s for s in kailh_pkg.findall("./smd")}
        self.assertEqual(kailh_smds["1"].attrib.get("layer"), "16")
        self.assertEqual(kailh_smds["2"].attrib.get("layer"), "16")
        self.assertAlmostEqual(float(kailh_smds["1"].attrib["x"]), -7.36, places=3)
        self.assertAlmostEqual(float(kailh_smds["2"].attrib["x"]), 6.09, places=3)
        boss_holes = [h for h in kailh_pkg.findall("./hole") if float(h.attrib["y"]) > 1.0]
        self.assertEqual(len(boss_holes), 2)
        for bh in boss_holes:
            self.assertAlmostEqual(float(bh.attrib["drill"]), 3.00, places=3)

        # Audit #11b (Round-2 polish): ABM8-272-T3 explicit -R50 alternate + Pin-1 silk dot clear of Pad 1 tStop
        xtal12_attrs = get_device_attributes(get_primary_device(self.devicesets["ABRACON_ABM8_12MHZ_CRYSTAL"]))
        self.assertIn("ABM8-12.000MHZ-10-R50-D1X-T", xtal12_attrs["ALTERNATE_MPN"])
        xtal_pkg = self.packages["CRYSTAL_SMD_3225_4PAD_ABM8"]
        xtal_dots = [c for c in xtal_pkg.findall("./circle") if c.attrib.get("layer") == "21"]
        self.assertEqual(len(xtal_dots), 1)
        self.assertAlmostEqual(float(xtal_dots[0].attrib["x"]), -2.20, places=3)
        self.assertAlmostEqual(float(xtal_dots[0].attrib["y"]), -1.65, places=3)

        # Audit #14: GD25Q16ESIGR polish (C2922792 not C726386, wide SOP8 courtyard >= ±4.60, primary GigaDevice datasheet)
        gd_attrs = get_device_attributes(get_primary_device(self.devicesets["GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH"]))
        self.assertNotIn("C726386", gd_attrs["SUPPLIER_PN"])
        self.assertIn("C2922792", gd_attrs["SUPPLIER_PN"])
        self.assertIn("gigadevice-gd25q16e.pdf", gd_attrs["DATASHEET"])
        sop8_pkg = self.packages["SOP8_208MIL_WIDE_1P27MM_PITCH"]
        self.assertGreaterEqual(get_courtyard_x_extent(sop8_pkg), 4.60)

    def test_every_package_courtyard_contains_all_copper_pads(self) -> None:
        """Verify every package courtyard (layer 39 tKeepout / layer 40 bKeepout) encloses all pads on its side."""
        for pkg_name, pkg in self.packages.items():
            with self.subTest(package=pkg_name):
                for copper_layer, cy_layer in (("1", "39"), ("16", "40")):
                    smds = [s for s in pkg.findall("./smd") if s.attrib.get("layer", "1") == copper_layer]
                    pths = pkg.findall("./pad") if copper_layer == "1" else []
                    if not smds and not pths:
                        continue
                    cy_wires = [w for w in pkg.findall("./wire") if w.attrib.get("layer") == cy_layer]
                    cy_circles = [c for c in pkg.findall("./circle") if c.attrib.get("layer") == cy_layer]
                    self.assertTrue(
                        cy_wires or cy_circles,
                        f"Package {pkg_name} has copper on layer {copper_layer} but no courtyard on layer {cy_layer}",
                    )
                    if cy_wires:
                        xs = [float(w.attrib[k]) for w in cy_wires for k in ("x1", "x2")]
                        ys = [float(w.attrib[k]) for w in cy_wires for k in ("y1", "y2")]
                        cy_x1, cy_x2, cy_y1, cy_y2 = min(xs), max(xs), min(ys), max(ys)
                    else:
                        cx = float(cy_circles[0].attrib["x"])
                        cy = float(cy_circles[0].attrib["y"])
                        r = float(cy_circles[0].attrib["radius"])
                        cy_x1, cy_x2, cy_y1, cy_y2 = cx - r, cx + r, cy - r, cy + r

                    for label, rect in [(f"SMD {s.attrib['name']}", smd_rect(s)) for s in smds] + [
                        (f"PTH {p.attrib['name']}", pad_rect(p)) for p in pths
                    ]:
                        rx1, ry1, rx2, ry2 = rect
                        self.assertGreaterEqual(rx1, cy_x1 - 1e-4, f"{pkg_name} {label} x1={rx1} outside courtyard {cy_x1}")
                        self.assertLessEqual(rx2, cy_x2 + 1e-4, f"{pkg_name} {label} x2={rx2} outside courtyard {cy_x2}")
                        self.assertGreaterEqual(ry1, cy_y1 - 1e-4, f"{pkg_name} {label} y1={ry1} outside courtyard {cy_y1}")
                        self.assertLessEqual(ry2, cy_y2 + 1e-4, f"{pkg_name} {label} y2={ry2} outside courtyard {cy_y2}")

    def test_companion_verification_docs_exist_and_cover_library(self) -> None:
        self.assertTrue(PASSIVE_DOC_PATH.exists(), f"Missing {PASSIVE_DOC_PATH}")
        self.assertTrue(VERIFICATION_DOC_PATH.exists(), f"Missing {VERIFICATION_DOC_PATH}")
        ver_text = VERIFICATION_DOC_PATH.read_text(encoding="utf-8")
        passive_text = PASSIVE_DOC_PATH.read_text(encoding="utf-8")
        for ds_name, spec in REQUIRED_ACTIVE_AND_CONNECTOR_SPECS.items():
            self.assertIn(ds_name, ver_text, f"{ds_name} missing from library-verification-table.md")
            self.assertIn(str(spec["mpn"]), ver_text, f"{spec['mpn']} missing from library-verification-table.md")
        for ds_name, ds in self.devicesets.items():
            if ds_name.startswith(("RESISTOR_0603_", "CAPACITOR_")):
                mpn = get_device_attributes(get_primary_device(ds))["MPN"]
                self.assertIn(ds_name, passive_text, f"{ds_name} missing from passive-bom-consolidation.md")
                self.assertIn(mpn, passive_text, f"{mpn} missing from passive-bom-consolidation.md")

    def test_native_fusion_flbr_archive_valid_and_in_parity(self) -> None:
        self.assertTrue(
            LIBRARY_ARCHIVE_PATH.is_file(),
            f"Missing native Fusion library archive: {LIBRARY_ARCHIVE_PATH}",
        )
        self.assertTrue(
            zipfile.is_zipfile(LIBRARY_ARCHIVE_PATH),
            f"Native Fusion library archive is not a valid ZIP file: {LIBRARY_ARCHIVE_PATH}",
        )

        try:
            with zipfile.ZipFile(LIBRARY_ARCHIVE_PATH, "r") as archive:
                corrupt_member = archive.testzip()
                self.assertIsNone(
                    corrupt_member,
                    f"Corrupt ZIP member in {LIBRARY_ARCHIVE_PATH}: {corrupt_member}",
                )
                archive_namelist = archive.namelist()
                archive_names = set(archive_namelist)
                for required_entry in REQUIRED_FUSION_ARCHIVE_ENTRIES:
                    self.assertIn(
                        required_entry,
                        archive_names,
                        f"Missing required Fusion archive entry '{required_entry}' in {LIBRARY_ARCHIVE_PATH}",
                    )
                embedded_library_members = [
                    name
                    for name in archive_namelist
                    if name.startswith(EMBEDDED_LIBRARY_BLOB_PREFIX) and name.endswith(EMBEDDED_LIBRARY_SUFFIX)
                ]
                self.assertEqual(
                    len(embedded_library_members),
                    1,
                    f"Expected exactly 1 embedded .lbr blob under {EMBEDDED_LIBRARY_BLOB_PREFIX}, got: {embedded_library_members}",
                )
                embedded_xml_bytes = archive.read(embedded_library_members[0])
        except (zipfile.BadZipFile, OSError, RuntimeError, zlib.error) as exc:
            self.fail(f"Failed to read Fusion library ZIP archive {LIBRARY_ARCHIVE_PATH}: {exc}")

        try:
            embedded_root = ET.fromstring(embedded_xml_bytes)
        except ET.ParseError as exc:
            self.fail(f"Embedded library XML inside {LIBRARY_ARCHIVE_PATH} is malformed: {exc}")

        self.assertEqual(
            embedded_root.tag,
            "eagle",
            f"Expected <eagle> root in embedded archive XML, got <{embedded_root.tag}>",
        )
        embedded_packages, embedded_symbols, embedded_devicesets = index_library(embedded_root)
        self.assertEqual(
            set(embedded_packages),
            set(self.packages),
            "Native .flbr package set drifted from OwO-Custom-Parts.lbr",
        )
        self.assertEqual(
            set(embedded_symbols),
            set(self.symbols),
            "Native .flbr symbol set drifted from OwO-Custom-Parts.lbr",
        )
        self.assertEqual(
            set(embedded_devicesets),
            set(self.devicesets),
            "Native .flbr deviceset set drifted from OwO-Custom-Parts.lbr",
        )


if __name__ == "__main__":
    unittest.main()
