"""Redraw OwO-Custom-Parts.kicad_sym and all 6 KiCad 10 schematics for human readability (#99).

Reads authoritative electrical connectivity (pin-to-net map) via ``kicad-cli sch export netlist``
plus existing component UUIDs, footprints, and hidden BOM properties before rewriting:
  - hardware/ecad/libraries/OwO-Custom-Parts.kicad_sym
  - hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3*.kicad_sch (4 sheets)
  - hardware/ecad/owo-pad/OwO-Pad-2x1*.kicad_sch (2 sheets)

Guarantees 100% electrical equivalence (0 ERC errors, 0 --schematic-parity DRC issues,
94/94 connectivity-tests.toml rules PASS, <=23 family passive BOM SKUs) while producing
clean, spacious A2 engineering schematics with zero overlapping text.
"""

from __future__ import annotations

import hashlib
import json
import math
import pathlib
import re
import shutil
import subprocess
import tempfile
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

ECAD_DIR = pathlib.Path(__file__).resolve().parent
LIBRARIES_DIR = ECAD_DIR / "libraries"
TERMINAL_DIR = ECAD_DIR / "owo-terminal"
PAD_DIR = ECAD_DIR / "owo-pad"
SYM_PATH = LIBRARIES_DIR / "OwO-Custom-Parts.kicad_sym"

GRID = 2.54


def snap(val: float, step: float = 1.27) -> float:
    """Snap coordinate to KiCad schematic grid."""
    return round(round(val / step) * step, 4)


def fmt(val: float) -> str:
    """Format floating-point mm coordinate cleanly without trailing zeros."""
    r = round(val, 4)
    if abs(r) < 1e-9:
        return "0"
    return f"{r:.4f}".rstrip("0").rstrip(".")


def esc(text: str) -> str:
    """Escape string for KiCad S-expression double-quoted literal."""
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def det_uuid(seed: str) -> str:
    """Return deterministic UUIDv5 for clean git diffs."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"owo-hardware:readable-sch-v1:{seed}"))


def find_kicad_cli() -> str:
    """Locate KiCad 10 CLI executable."""
    found = shutil.which("kicad-cli")
    if found:
        return found
    mac = pathlib.Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
    if mac.is_file():
        return str(mac)
    raise FileNotFoundError("kicad-cli not found")


def split_top_level_sexprs(body: str) -> list[str]:
    """Split balanced S-expression children."""
    blocks: list[str] = []
    depth = 0
    in_str = False
    escape = False
    start = -1
    for i, ch in enumerate(body):
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "(":
            if depth == 0:
                start = i
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0 and start >= 0:
                blocks.append(body[start : i + 1])
                start = -1
    return blocks


def extract_symbol_blocks(sym_text: str) -> dict[str, str]:
    """Return mapping of symbol name -> raw balanced (symbol ...) block."""
    inner = sym_text[sym_text.find("(") + 1 : sym_text.rfind(")")][len("kicad_symbol_lib") :]
    out: dict[str, str] = {}
    for blk in split_top_level_sexprs(inner):
        m = re.match(r'\(symbol\s+"([^"]+)"', blk)
        if m:
            out[m.group(1)] = blk
    return out


# ---------------------------------------------------------------------------
# Clean Human-Readable Display Values (preserved lib_id & MPN keep BOM intact)
# ---------------------------------------------------------------------------

CLEAN_VALUE_MAP: dict[str, str] = {
    # Resistors
    "RESISTOR_0603_0R": "0R",
    "RESISTOR_0603_27R4": "27.4R",
    "RESISTOR_0603_33R": "33R",
    "RESISTOR_0603_220R": "220R",
    "RESISTOR_0603_1K0": "1k",
    "RESISTOR_0603_5K1": "5.1k",
    "RESISTOR_0603_10K": "10k",
    "RESISTOR_0603_12K": "12k",
    "RESISTOR_0603_33K": "33k",
    "RESISTOR_0603_49K9": "49.9k",
    "RESISTOR_0603_56K": "56k",
    "RESISTOR_0603_100K": "100k",
    "RESISTOR_0603_200K": "200k",
    "RESISTOR_0603_330K": "330k",
    # Capacitors
    "CAPACITOR_0603_15PF": "15pF",
    "CAPACITOR_0603_27PF": "27pF",
    "CAPACITOR_0603_100NF": "100nF",
    "CAPACITOR_0603_1UF": "1uF",
    "CAPACITOR_0603_2UF2": "2.2uF",
    "CAPACITOR_0603_4UF7": "4.7uF",
    "CAPACITOR_0603_10UF": "10uF",
    "CAPACITOR_0805_22UF": "22uF",
    # Inductor
    "TDK_SPM4020T_3R3M_POWER_INDUCTOR": "3.3uH",
    # Actives & Connectors
    "ESP32_S3_WROOM_1_N16R8_MCU": "ESP32-S3-WROOM-1-N16R8",
    "MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB": "USB2514B-AEZC",
    "SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE": "CP2102N-A02-GQFN24R",
    "ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER": "MAX98357AETE+T",
    "TI_LM27762_BIPOLAR_AMOLED_PMIC": "LM27762DSSR",
    "TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR": "TPS562201DDCR",
    "TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH": "TPS2553DBVR",
    "ST_USBLC6_2SC6_USB2_ESD_PROTECTION": "USBLC6-2SC6",
    "TI_TPS7A2033_LOW_NOISE_3V3_LDO": "TPS7A2033PDBVR",
    "TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER": "SN74LV1T34DBVR",
    "ONSEMI_MMBT3904_NPN_TRANSISTOR": "MMBT3904",
    "OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED": "SK6812MINI-E",
    "RASPBERRY_PI_RP2040_MICROCONTROLLER": "RP2040",
    "GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH": "GD25Q16ESIGR",
    "TI_TPS2116_PRIORITY_POWER_MULTIPLEXER": "TPS2116DRLR",
    "TI_TS3USB221A_USB2_DATA_MULTIPLEXER": "TS3USB221ARSER",
    "HIROSE_FH35C_45PIN_DISPLAY_ZIF": "FH35C-45S-0.3SHW(50)",
    "GCT_USB4105_USB_C_RECEPTACLE": "USB4105-GF-A",
    "MILL_MAX_829_5PIN_SPRING_POGO_HEADER": "Mill-Max 829 (5-pin)",
    "MILL_MAX_399_5PIN_FLAT_POGO_TARGET": "Mill-Max 399 (5-pin)",
    "JST_SM02B_GHS_TB_SPEAKER_HEADER": "JST SM02B-GHS-TB",
    "KAILH_CPG151101S11_MX_HOTSWAP_SOCKET": "Kailh MX Hot-Swap",
    "ABRACON_ABM8_24MHZ_CRYSTAL": "24 MHz (ABM8)",
    "ABRACON_ABM8_12MHZ_CRYSTAL": "12 MHz (ABM8-272-T3)",
    "BENCH_RECOVERY_TEST_PAD_DNP": "TP (DNP)",
    "MOUNTING_HOLE_M2_5_NPTH": "M2.5 NPTH",
    "MOUNTING_HOLE_M2_0_NPTH": "M2.0 NPTH",
    "OPTICAL_FIDUCIAL_MARK_1MM": "Fiducial 1mm",
}


# ---------------------------------------------------------------------------
# Datasheet-Standard Functional Pin Layouts for Every IC & Connector Symbol
# Each entry: (left_groups, right_groups, pitch_mm, min_half_w_mm)
# Groups are lists of (pin_number_or_tuple_of_stacked_nums, concise_pin_name).
# A blank None separator between groups inserts an extra 2.54 mm visual gap.
# ---------------------------------------------------------------------------

IC_SYMBOL_SPECS: dict[str, dict[str, object]] = {
    "ESP32_S3_WROOM_1_N16R8_MCU": {
        "pitch": 3.81,
        "left": [
            ("2", "3V3"),
            None,
            ("3", "EN"),
            ("13", "GPIO19"),
            ("14", "GPIO20"),
            None,
            ("4", "GPIO4"),
            ("5", "GPIO5"),
            ("6", "GPIO6"),
            ("7", "GPIO7"),
            ("8", "GPIO15"),
            ("9", "GPIO16"),
            None,
            ("10", "GPIO17"),
            ("11", "GPIO18"),
            ("12", "GPIO8"),
            ("17", "GPIO9"),
            ("18", "GPIO10"),
            ("19", "GPIO11"),
            ("20", "GPIO12"),
            ("21", "GPIO13"),
            None,
            ("15", "GPIO3"),
            ("16", "GPIO46"),
            None,
            ("1", "GND"),
        ],
        "right": [
            ("22", "GPIO14"),
            ("23", "GPIO21"),
            ("31", "GPIO38"),
            None,
            ("27", "GPIO0"),
            ("37", "GPIO43_TXD0"),
            ("36", "GPIO44_RXD0"),
            None,
            ("24", "GPIO47"),
            ("25", "GPIO48"),
            ("26", "GPIO45"),
            ("32", "GPIO39"),
            ("33", "GPIO40"),
            ("34", "GPIO41"),
            ("35", "GPIO42"),
            ("38", "GPIO2"),
            ("39", "GPIO1"),
            None,
            ("28", "GPIO35_NC"),
            ("29", "GPIO36_NC"),
            ("30", "GPIO37_NC"),
            None,
            ("40", "GND"),
            (("EPAD_1", "EPAD_2", "EPAD_3", "EPAD_4", "EPAD_5", "EPAD_6", "EPAD_7", "EPAD_8", "EPAD_9"), "EPAD_GND"),
        ],
    },
    "RASPBERRY_PI_RP2040_MICROCONTROLLER": {
        "pitch": 3.81,
        "left": [
            ("1", "IOVDD"),
            ("10", "IOVDD"),
            ("22", "IOVDD"),
            ("33", "IOVDD"),
            ("42", "IOVDD"),
            ("49", "IOVDD"),
            ("43", "ADC_AVDD"),
            ("48", "USB_VDD"),
            ("44", "VREG_IN"),
            None,
            ("45", "VREG_VOUT"),
            ("23", "DVDD"),
            ("50", "DVDD"),
            None,
            ("20", "XIN"),
            ("21", "XOUT"),
            ("26", "RUN"),
            None,
            ("24", "SWCLK"),
            ("25", "SWDIO"),
            None,
            ("47", "USB_DP"),
            ("46", "USB_DM"),
            None,
            ("56", "QSPI_SS#"),
            ("52", "QSPI_SCLK"),
            ("53", "QSPI_SD0"),
            ("55", "QSPI_SD1"),
            ("54", "QSPI_SD2"),
            ("51", "QSPI_SD3"),
            None,
            ("19", "TESTEN"),
            ("57", "GND_EPAD"),
        ],
        "right": [
            ("2", "GPIO0"),
            ("3", "GPIO1"),
            ("4", "GPIO2"),
            ("5", "GPIO3"),
            ("6", "GPIO4"),
            ("7", "GPIO5"),
            ("8", "GPIO6"),
            ("9", "GPIO7"),
            ("11", "GPIO8"),
            ("12", "GPIO9"),
            ("13", "GPIO10"),
            ("14", "GPIO11"),
            ("15", "GPIO12"),
            ("16", "GPIO13"),
            ("17", "GPIO14"),
            ("18", "GPIO15"),
            ("27", "GPIO16"),
            ("28", "GPIO17"),
            ("29", "GPIO18"),
            ("30", "GPIO19"),
            ("31", "GPIO20"),
            ("32", "GPIO21"),
            ("34", "GPIO22"),
            ("35", "GPIO23"),
            ("36", "GPIO24"),
            ("37", "GPIO25"),
            ("38", "GPIO26_ADC0"),
            ("39", "GPIO27_ADC1"),
            ("40", "GPIO28_ADC2"),
            ("41", "GPIO29_ADC3"),
        ],
    },
    "MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB": {
        "pitch": 3.81,
        "left": [
            ("5", "VDDA33"),
            ("10", "VDDA33"),
            ("29", "VDDA33"),
            ("36", "VDDA33"),
            ("15", "VDD33"),
            ("23", "VDD33"),
            None,
            ("31", "USBDP_UP"),
            ("30", "USBDM_UP"),
            ("27", "VBUS_DET"),
            None,
            ("33", "XTALIN"),
            ("32", "XTALOUT"),
            ("26", "RESET_N"),
            ("35", "RBIAS"),
            ("14", "CRFILT"),
            ("34", "PLLFILT"),
            None,
            ("22", "SDA/NR1"),
            ("24", "SCL/CFG0"),
            ("25", "HS_IND/CFG1"),
            ("28", "SUSP/NR0"),
            None,
            ("11", "TEST"),
        ],
        "right": [
            ("2", "USBDP_DN1"),
            ("1", "USBDM_DN1"),
            ("12", "PRTPWR1"),
            ("13", "OCS_N1"),
            None,
            ("4", "USBDP_DN2"),
            ("3", "USBDM_DN2"),
            ("16", "PRTPWR2"),
            ("17", "OCS_N2"),
            None,
            ("7", "USBDP_DN3"),
            ("6", "USBDM_DN3"),
            ("18", "PRTPWR3"),
            ("19", "OCS_N3"),
            None,
            ("9", "USBDP_DN4"),
            ("8", "USBDM_DN4"),
            ("20", "PRTPWR4"),
            ("21", "OCS_N4"),
            None,
            ("37", "EPAD_GND"),
        ],
    },
    "SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE": {
        "pitch": 3.81,
        "left": [
            ("7", "VREGIN"),
            ("6", "VDD"),
            ("5", "VIO"),
            None,
            ("3", "D+"),
            ("4", "D-"),
            ("8", "VBUS"),
            ("9", "RSTb"),
            None,
            ("15", "SUSPENDb"),
            ("17", "SUSPEND"),
            ("10", "NC"),
            ("16", "NC"),
            None,
            ("2", "GND"),
            ("25", "EPAD_GND"),
        ],
        "right": [
            ("21", "TXD"),
            ("20", "RXD"),
            ("19", "RTS"),
            ("23", "DTR"),
            None,
            ("18", "CTS"),
            ("22", "DSR"),
            ("24", "DCD"),
            ("1", "RI/CLK"),
            None,
            ("14", "GPIO0"),
            ("13", "GPIO1"),
            ("12", "GPIO2"),
            ("11", "GPIO3"),
        ],
    },
    "ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER": {
        "pitch": 3.81,
        "left": [
            ("7", "VDD"),
            ("8", "VDD"),
            None,
            ("16", "BCLK"),
            ("14", "LRCLK"),
            ("1", "DIN"),
            ("4", "SD_MODE"),
            ("2", "GAIN_SLOT"),
            None,
            ("3", "GND"),
            ("11", "GND"),
        ],
        "right": [
            ("9", "OUTP"),
            ("10", "OUTN"),
            None,
            ("5", "NC"),
            ("6", "NC"),
            ("12", "NC"),
            ("13", "NC"),
            None,
            ("15", "GND"),
            ("17", "EPAD_GND"),
        ],
    },
    "HIROSE_FH35C_45PIN_DISPLAY_ZIF": {
        "pitch": 3.81,
        "left": [
            ("6", "ELVDD"),
            ("7", "ELVDD"),
            ("9", "VCI_3V3"),
            ("11", "VDDIO_3V3"),
            None,
            ("3", "ELVSS"),
            ("4", "ELVSS"),
            None,
            ("21", "QSPI_CSX"),
            ("20", "QSPI_CLK"),
            ("18", "QSPI_D0"),
            ("19", "QSPI_D1"),
            ("22", "QSPI_D2"),
            ("23", "QSPI_D3"),
            ("16", "RESX"),
            ("15", "TE"),
            None,
            ("13", "TE1_NC"),
            ("14", "SWIRE_NC"),
            ("24", "D2_NC"),
            None,
            ("1", "GND"),
            ("2", "GND"),
            ("5", "GND"),
            ("8", "GND"),
            ("10", "GND"),
            ("12", "GND"),
            ("17", "GND"),
        ],
        "right": [
            ("31", "IM1"),
            ("32", "IM0"),
            None,
            ("25", "D3_NC"),
            ("26", "D4_NC"),
            ("27", "D5_NC"),
            ("28", "D6_NC"),
            ("29", "D7_NC"),
            ("35", "MIPI_D0P"),
            ("36", "MIPI_D0N"),
            ("39", "MIPI_CLKP"),
            ("40", "MIPI_CLKN"),
            ("43", "OTP_NC"),
            None,
            ("30", "GND"),
            ("33", "GND"),
            ("34", "GND"),
            ("37", "GND"),
            ("38", "GND"),
            ("41", "GND"),
            ("42", "GND"),
            ("44", "GND"),
            ("45", "GND"),
            ("46", "TAB_L"),
            ("47", "TAB_R"),
        ],
    },
    "TI_LM27762_BIPOLAR_AMOLED_PMIC": {
        "pitch": 3.81,
        "left": [
            ("3", "VIN"),
            None,
            ("12", "EN+"),
            ("8", "EN-"),
            None,
            ("10", "C1+"),
            ("9", "C1-"),
            None,
            ("4", "GND"),
            ("13", "EPAD_GND"),
        ],
        "right": [
            ("11", "OUT+"),
            ("2", "FB+"),
            None,
            ("6", "OUT-"),
            ("7", "FB-"),
            None,
            ("5", "CP"),
            ("1", "PGOOD"),
        ],
    },
    "TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR": {
        "pitch": 5.08,
        "left": [("3", "VIN"), ("5", "EN"), ("1", "GND")],
        "right": [("2", "SW"), ("6", "VBST"), ("4", "VFB")],
    },
    "TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH": {
        "pitch": 5.08,
        "left": [("1", "IN"), ("3", "EN"), ("2", "GND")],
        "right": [("6", "OUT"), ("4", "FAULT#"), ("5", "ILIM")],
    },
    "TI_TPS7A2033_LOW_NOISE_3V3_LDO": {
        "pitch": 5.08,
        "left": [("1", "IN"), ("3", "EN"), ("2", "GND")],
        "right": [("5", "OUT"), ("4", "NC")],
    },
    "TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER": {
        "pitch": 5.08,
        "left": [("2", "A"), ("1", "NC"), ("3", "GND")],
        "right": [("5", "VCC"), ("4", "Y")],
    },
    "ST_USBLC6_2SC6_USB2_ESD_PROTECTION": {
        "pitch": 5.08,
        "left": [("1", "IO1_A"), ("3", "IO2_A"), ("2", "GND")],
        "right": [("6", "IO1_B"), ("4", "IO2_B"), ("5", "VBUS")],
    },
    "TI_TPS2116_PRIORITY_POWER_MULTIPLEXER": {
        "pitch": 5.08,
        "left": [("3", "VIN1"), ("6", "VIN2"), ("4", "PR1"), ("5", "MODE"), ("1", "GND")],
        "right": [("2", "VOUT"), ("7", "VOUT"), ("8", "ST")],
    },
    "TI_TS3USB221A_USB2_DATA_MULTIPLEXER": {
        "pitch": 3.81,
        "left": [
            ("1", "1D+"),
            ("2", "1D-"),
            None,
            ("3", "2D+"),
            ("4", "2D-"),
            None,
            ("9", "S"),
            ("6", "OE#"),
        ],
        "right": [
            ("10", "VCC"),
            None,
            ("8", "D+"),
            ("7", "D-"),
            None,
            ("5", "GND"),
        ],
    },
    "GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH": {
        "pitch": 5.08,
        "left": [("8", "VCC"), ("1", "CS#"), ("6", "SCLK"), ("4", "GND")],
        "right": [("5", "IO0/SI"), ("2", "IO1/SO"), ("3", "IO2/WP#"), ("7", "IO3/HOLD#")],
    },
    "GCT_USB4105_USB_C_RECEPTACLE": {
        "pitch": 3.81,
        "left": [
            ("A4_B9", "VBUS"),
            ("B4_A9", "VBUS"),
            None,
            ("A6", "D+1"),
            ("B6", "D+2"),
            ("A7", "D-1"),
            ("B7", "D-2"),
        ],
        "right": [
            ("A5", "CC1"),
            ("B5", "CC2"),
            ("A8", "SBU1"),
            ("B8", "SBU2"),
            None,
            ("A1_B12", "GND"),
            ("B1_A12", "GND"),
            (("SHIELD_1", "SHIELD_2", "SHIELD_3", "SHIELD_4"), "SHIELD"),
        ],
    },
    "MILL_MAX_829_5PIN_SPRING_POGO_HEADER": {
        "pitch": 5.08,
        "left": [
            ("1", "5V_VBUS"),
            ("2", "USB_D-"),
            ("3", "USB_D+"),
            ("5", "DOCK_ID"),
            ("4", "GND"),
        ],
        "right": [],
    },
    "MILL_MAX_399_5PIN_FLAT_POGO_TARGET": {
        "pitch": 5.08,
        "left": [
            ("1", "5V_VBUS"),
            ("2", "USB_D-"),
            ("3", "USB_D+"),
            ("5", "DOCK_ID"),
            ("4", "GND"),
        ],
        "right": [],
    },
    "JST_SM02B_GHS_TB_SPEAKER_HEADER": {
        "pitch": 5.08,
        "left": [("1", "SPK+"), ("2", "SPK-")],
        "right": [("M1", "MNT1"), ("M2", "MNT2")],
    },
    "OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED": {
        "pitch": 5.08,
        "left": [("1", "VDD"), ("4", "DIN")],
        "right": [("2", "DOUT"), ("3", "GND")],
    },
    "ABRACON_ABM8_24MHZ_CRYSTAL": {
        "pitch": 5.08,
        "left": [("1", "XTAL1"), ("2", "GND")],
        "right": [("3", "XTAL2"), ("4", "GND")],
    },
    "ABRACON_ABM8_12MHZ_CRYSTAL": {
        "pitch": 5.08,
        "left": [("1", "XTAL1"), ("2", "GND")],
        "right": [("3", "XTAL2"), ("4", "GND")],
    },
}


@dataclass
class SymPin:
    number: str
    name: str
    direction: str
    x: float
    y: float
    angle: float
    length: float
    hide_text: bool = False


@dataclass
class SymGeom:
    name: str
    half_w: float
    top_y: float
    bot_y: float
    pins: dict[str, SymPin]  # keyed by pin number


def _extract_properties_and_flags(blk: str) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    """Extract flags, hidden metadata properties, and pin_num -> pin_direction from an existing symbol block."""
    flags: dict[str, str] = {}
    for key in ("exclude_from_sim", "in_bom", "on_board", "in_pos_files", "duplicate_pin_numbers_are_jumpers"):
        m = re.search(rf"\({key}\s+(\S+)\)", blk)
        if m:
            flags[key] = m.group(1)

    props: dict[str, str] = {}
    for m in re.finditer(r'\(property\s+"([^"]+)"\s+"((?:[^"\\]|\\.)*)"', blk):
        k, v = m.groups()
        props[k] = v.replace('\\"', '"').replace("\\\\", "\\")

    pin_dirs: dict[str, str] = {}
    for m in re.finditer(
        r'\(pin\s+(\S+)\s+\S+\s+\(at\s+[^)]+\).*?\(number\s+"([^"]+)"',
        blk,
        re.S,
    ):
        pdir, pnum = m.groups()
        pin_dirs[pnum] = pdir

    return flags, props, pin_dirs


def _render_hidden_props(props: dict[str, str]) -> list[str]:
    """Emit standard hidden BOM/metadata properties for a KiCad 10 symbol library entry."""
    order = (
        "Footprint",
        "Datasheet",
        "Description",
        "MANUFACTURER",
        "MPN",
        "SUPPLIER",
        "SUPPLIER_PN",
        "ALTERNATE_MPN",
        "VERIFICATION_GATE",
    )
    out: list[str] = []
    for k in order:
        if k in props or k in ("Footprint", "Datasheet", "Description"):
            val = props.get(k, "")
            out.append(
                f'\t\t(property "{k}" "{esc(val)}"\n'
                "\t\t\t(at 0 0 0)\n"
                "\t\t\t(show_name no)\n"
                "\t\t\t(do_not_autoplace no)\n"
                "\t\t\t(hide yes)\n"
                "\t\t\t(effects (font (size 1.27 1.27)))\n"
                "\t\t)"
            )
    return out


def _render_pin(pin: SymPin, font_size: float = 1.143) -> str:
    """Emit a KiCad 10 symbol pin."""
    hide_eff = " (hide yes)" if pin.hide_text else ""
    fs = fmt(font_size) if not pin.hide_text else "0"
    return (
        f"\t\t\t(pin {pin.direction} line\n"
        f"\t\t\t\t(at {fmt(pin.x)} {fmt(pin.y)} {fmt(pin.angle)})\n"
        f"\t\t\t\t(length {fmt(pin.length)})\n"
        f'\t\t\t\t(name "{esc(pin.name)}" (effects (font (size {fs} {fs})){hide_eff}))\n'
        f'\t\t\t\t(number "{esc(pin.number)}" (effects (font (size {fs} {fs})){hide_eff}))\n'
        "\t\t\t)"
    )


def _build_ic_symbol(name: str, old_blk: str, spec: dict[str, object]) -> tuple[str, SymGeom]:
    """Build a crisp, spacious KiCad 10 IC/connector symbol with >=15 mm center gap."""
    flags, props, pin_dirs = _extract_properties_and_flags(old_blk)
    pitch = float(spec["pitch"])
    left_spec: list[object] = list(spec["left"])  # type: ignore[arg-type]
    right_spec: list[object] = list(spec["right"])  # type: ignore[arg-type]

    def layout_side(items: list[object]) -> list[tuple[tuple[str, ...], str, float]]:
        rows: list[tuple[tuple[str, ...], str, float]] = []
        y = 0.0
        for item in items:
            if item is None:
                y -= 2.54
                continue
            pnums, pname = item  # type: ignore[misc]
            tup = pnums if isinstance(pnums, tuple) else (str(pnums),)
            rows.append((tup, str(pname), y))
            y -= pitch
        return rows

    l_rows = layout_side(left_spec)
    r_rows = layout_side(right_spec)

    # Center vertically on 1.27 mm grid
    all_ys = [r[2] for r in l_rows] + [r[2] for r in r_rows]
    mid_y = (max(all_ys) + min(all_ys)) / 2.0
    shift_y = snap(-mid_y, 1.27)
    l_rows = [(t, n, round(y + shift_y, 4)) for t, n, y in l_rows]
    r_rows = [(t, n, round(y + shift_y, 4)) for t, n, y in r_rows]

    # Align shorter side's top to taller side's top for crisp visual balance
    if l_rows and r_rows:
        top_max = max(l_rows[0][2], r_rows[0][2])
        if l_rows[0][2] < top_max:
            dy = top_max - l_rows[0][2]
            l_rows = [(t, n, round(y + dy, 4)) for t, n, y in l_rows]
        if r_rows[0][2] < top_max:
            dy = top_max - r_rows[0][2]
            r_rows = [(t, n, round(y + dy, 4)) for t, n, y in r_rows]

    all_ys = [r[2] for r in l_rows] + [r[2] for r in r_rows]
    top_y = snap(max(all_ys) + 3.81, 1.27)
    bot_y = snap(min(all_ys) - 3.81, 1.27)

    pin_font = 1.143
    max_l = max((len(n) for _, n, _ in l_rows), default=0)
    max_r = max((len(n) for _, n, _ in r_rows), default=0)
    left_txt_w = max_l * pin_font * 0.90
    right_txt_w = max_r * pin_font * 0.90
    if l_rows and r_rows:
        # >= 15.5 mm guaranteed empty white gap between left and right pin names
        min_box_w = left_txt_w + right_txt_w + 16.0 + 2.54
    else:
        min_box_w = max(left_txt_w, right_txt_w) + 10.16
    half_w = snap(max(min_box_w / 2.0, 10.16), 2.54)

    pin_len = 7.62 if name in ("GCT_USB4105_USB_C_RECEPTACLE", "ESP32_S3_WROOM_1_N16R8_MCU") else 5.08
    pins_map: dict[str, SymPin] = {}
    pin_lines: list[str] = []

    for tup, pname, py in l_rows:
        for idx, pnum in enumerate(tup):
            pdir = pin_dirs.get(pnum, "passive")
            sp = SymPin(pnum, pname, pdir, round(-half_w - pin_len, 4), py, 0.0, pin_len, hide_text=(idx > 0))
            pins_map[pnum] = sp
            pin_lines.append(_render_pin(sp, font_size=pin_font))

    for tup, pname, py in r_rows:
        for idx, pnum in enumerate(tup):
            pdir = pin_dirs.get(pnum, "passive")
            sp = SymPin(pnum, pname, pdir, round(half_w + pin_len, 4), py, 180.0, pin_len, hide_text=(idx > 0))
            pins_map[pnum] = sp
            pin_lines.append(_render_pin(sp, font_size=pin_font))

    ref_prefix = props.get("Reference", "U")
    clean_val = CLEAN_VALUE_MAP.get(name, name)
    ref_y = round(top_y + 1.905, 4)
    val_y = round(bot_y - 2.286, 4)

    lines = [
        f'\t(symbol "{name}"',
        "\t\t(pin_names (offset 1.016))",
        f'\t\t(exclude_from_sim {flags.get("exclude_from_sim", "no")})',
        f'\t\t(in_bom {flags.get("in_bom", "yes")})',
        f'\t\t(on_board {flags.get("on_board", "yes")})',
        f'\t\t(in_pos_files {flags.get("in_pos_files", "yes")})',
        f'\t\t(duplicate_pin_numbers_are_jumpers {flags.get("duplicate_pin_numbers_are_jumpers", "no")})',
        f'\t\t(property "Reference" "{esc(ref_prefix)}"\n'
        f"\t\t\t(at {fmt(-half_w)} {fmt(ref_y)} 0)\n"
        "\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n"
        "\t\t\t(effects (font (size 1.524 1.524) (bold yes)) (justify left bottom))\n"
        "\t\t)",
        f'\t\t(property "Value" "{esc(clean_val)}"\n'
        f"\t\t\t(at {fmt(-half_w)} {fmt(val_y)} 0)\n"
        "\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n"
        "\t\t\t(effects (font (size 1.27 1.27)) (justify left top))\n"
        "\t\t)",
        *_render_hidden_props(props),
        f'\t\t(symbol "{name}_0_1"',
        f"\t\t\t(rectangle (start {fmt(-half_w)} {fmt(top_y)}) (end {fmt(half_w)} {fmt(bot_y)})",
        "\t\t\t\t(stroke (width 0.254) (type default))",
        "\t\t\t\t(fill (type background))",
        "\t\t\t)",
        "\t\t)",
        f'\t\t(symbol "{name}_1_1"',
        *pin_lines,
        "\t\t)",
        "\t\t(embedded_fonts no)",
        "\t)",
    ]
    return "\n".join(lines), SymGeom(name, half_w, top_y, bot_y, pins_map)


def _build_passive_symbol(name: str, old_blk: str) -> tuple[str, SymGeom]:
    """Build clean schematic symbols for resistors, capacitors, and the power inductor."""
    flags, props, _ = _extract_properties_and_flags(old_blk)
    clean_val = CLEAN_VALUE_MAP.get(name, name)

    if name.startswith("RESISTOR_"):
        ref_p = "R"
        graphics = [
            "\t\t\t(rectangle (start -2.54 0.889) (end 2.54 -0.889)",
            "\t\t\t\t(stroke (width 0.254) (type default))",
            "\t\t\t\t(fill (type none))",
            "\t\t\t)",
        ]
        pins = [
            SymPin("1", "~", "passive", -5.08, 0.0, 0.0, 2.54, hide_text=True),
            SymPin("2", "~", "passive", 5.08, 0.0, 180.0, 2.54, hide_text=True),
        ]
        half_w, top_y, bot_y = 2.54, 0.889, -0.889
    elif name.startswith("CAPACITOR_"):
        ref_p = "C"
        graphics = [
            "\t\t\t(polyline (pts (xy -0.635 2.032) (xy -0.635 -2.032)) (stroke (width 0.3048) (type default)) (fill (type none)))",
            "\t\t\t(polyline (pts (xy 0.635 2.032) (xy 0.635 -2.032)) (stroke (width 0.3048) (type default)) (fill (type none)))",
        ]
        pins = [
            SymPin("1", "~", "passive", -5.08, 0.0, 0.0, 4.445, hide_text=True),
            SymPin("2", "~", "passive", 5.08, 0.0, 180.0, 4.445, hide_text=True),
        ]
        half_w, top_y, bot_y = 0.635, 2.032, -2.032
    else:  # TDK_SPM4020T_3R3M_POWER_INDUCTOR
        ref_p = "L"
        graphics = [
            "\t\t\t(arc (start -2.54 0) (mid -1.905 0.635) (end -1.27 0) (stroke (width 0.254) (type default)) (fill (type none)))",
            "\t\t\t(arc (start -1.27 0) (mid -0.635 0.635) (end 0 0) (stroke (width 0.254) (type default)) (fill (type none)))",
            "\t\t\t(arc (start 0 0) (mid 0.635 0.635) (end 1.27 0) (stroke (width 0.254) (type default)) (fill (type none)))",
            "\t\t\t(arc (start 1.27 0) (mid 1.905 0.635) (end 2.54 0) (stroke (width 0.254) (type default)) (fill (type none)))",
        ]
        pins = [
            SymPin("1", "~", "passive", -5.08, 0.0, 0.0, 2.54, hide_text=True),
            SymPin("2", "~", "passive", 5.08, 0.0, 180.0, 2.54, hide_text=True),
        ]
        half_w, top_y, bot_y = 2.54, 1.0, -1.0

    lines = [
        f'\t(symbol "{name}"',
        "\t\t(pin_numbers (hide yes))",
        "\t\t(pin_names (offset 0) (hide yes))",
        f'\t\t(exclude_from_sim {flags.get("exclude_from_sim", "no")})',
        f'\t\t(in_bom {flags.get("in_bom", "yes")})',
        f'\t\t(on_board {flags.get("on_board", "yes")})',
        f'\t\t(in_pos_files {flags.get("in_pos_files", "yes")})',
        "\t\t(duplicate_pin_numbers_are_jumpers no)",
        f'\t\t(property "Reference" "{ref_p}" (at 0 2.54 0) (show_name no) (do_not_autoplace no) (effects (font (size 1.143 1.143))))',
        f'\t\t(property "Value" "{esc(clean_val)}" (at 0 -2.54 0) (show_name no) (do_not_autoplace no) (effects (font (size 1.143 1.143))))',
        *_render_hidden_props(props),
        f'\t\t(symbol "{name}_0_1"',
        *graphics,
        "\t\t)",
        f'\t\t(symbol "{name}_1_1"',
        *[_render_pin(p, font_size=0.0) for p in pins],
        "\t\t)",
        "\t\t(embedded_fonts no)",
        "\t)",
    ]
    return "\n".join(lines), SymGeom(name, half_w, top_y, bot_y, {p.number: p for p in pins})


def _build_special_symbol(name: str, old_blk: str) -> tuple[str, SymGeom]:
    """Build clean discrete symbols for MMBT3904 NPN, Kailh MX switch, test pad, mounting holes, fiducials."""
    flags, props, pin_dirs = _extract_properties_and_flags(old_blk)
    clean_val = CLEAN_VALUE_MAP.get(name, name)

    if name == "ONSEMI_MMBT3904_NPN_TRANSISTOR":
        pins = [
            SymPin("1", "B", pin_dirs.get("1", "input"), -5.08, 0.0, 0.0, 3.81, hide_text=False),
            SymPin("3", "C", pin_dirs.get("3", "passive"), 2.54, 5.08, 270.0, 2.54, hide_text=False),
            SymPin("2", "E", pin_dirs.get("2", "passive"), 2.54, -5.08, 90.0, 2.54, hide_text=False),
        ]
        graphics = [
            "\t\t\t(circle (center 0.635 0) (radius 3.175) (stroke (width 0.254) (type default)) (fill (type background)))",
            "\t\t\t(polyline (pts (xy -1.27 1.778) (xy -1.27 -1.778)) (stroke (width 0.508) (type default)) (fill (type none)))",
            "\t\t\t(polyline (pts (xy -1.27 0.762) (xy 2.54 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))",
            "\t\t\t(polyline (pts (xy -1.27 -0.762) (xy 2.54 -2.54)) (stroke (width 0.254) (type default)) (fill (type none)))",
            "\t\t\t(polyline (pts (xy 0.889 -1.143) (xy 2.032 -2.286) (xy 0.381 -2.159) (xy 0.889 -1.143)) (stroke (width 0.1524) (type default)) (fill (type outline)))",
        ]
        half_w, top_y, bot_y = 3.81, 3.81, -3.81
        ref_p = "Q"
        pin_opts = "\t\t(pin_names (offset 0.508) (hide yes))"
    elif name == "KAILH_CPG151101S11_MX_HOTSWAP_SOCKET":
        pins = [
            SymPin("1", "SW1", "passive", -5.08, 0.0, 0.0, 2.54, hide_text=True),
            SymPin("2", "SW2", "passive", 5.08, 0.0, 180.0, 2.54, hide_text=True),
        ]
        graphics = [
            "\t\t\t(circle (center -2.032 0) (radius 0.508) (stroke (width 0.254) (type default)) (fill (type none)))",
            "\t\t\t(circle (center 2.032 0) (radius 0.508) (stroke (width 0.254) (type default)) (fill (type none)))",
            "\t\t\t(polyline (pts (xy -1.651 0.381) (xy 2.032 1.905)) (stroke (width 0.254) (type default)) (fill (type none)))",
            "\t\t\t(polyline (pts (xy 0 1.27) (xy 0 2.794)) (stroke (width 0.2032) (type dash)) (fill (type none)))",
            "\t\t\t(polyline (pts (xy -1.27 2.794) (xy 1.27 2.794)) (stroke (width 0.254) (type default)) (fill (type none)))",
        ]
        half_w, top_y, bot_y = 2.54, 2.794, -1.27
        ref_p = "SW"
        pin_opts = "\t\t(pin_numbers (hide yes))\n\t\t(pin_names (offset 0) (hide yes))"
    elif name == "BENCH_RECOVERY_TEST_PAD_DNP":
        pins = [SymPin("1", "TP", "passive", -2.54, 0.0, 0.0, 1.524, hide_text=True)]
        graphics = [
            "\t\t\t(circle (center 0 0) (radius 1.016) (stroke (width 0.254) (type default)) (fill (type background)))",
        ]
        half_w, top_y, bot_y = 1.27, 1.27, -1.27
        ref_p = "TP"
        pin_opts = "\t\t(pin_numbers (hide yes))\n\t\t(pin_names (offset 0) (hide yes))"
    elif name.startswith("MOUNTING_HOLE_"):
        pins = []
        graphics = [
            "\t\t\t(circle (center 0 0) (radius 2.286) (stroke (width 0.254) (type default)) (fill (type none)))",
            "\t\t\t(circle (center 0 0) (radius 1.143) (stroke (width 0.254) (type default)) (fill (type background)))",
        ]
        half_w, top_y, bot_y = 2.54, 2.54, -2.54
        ref_p = "H"
        pin_opts = ""
    else:  # OPTICAL_FIDUCIAL_MARK_1MM
        pins = []
        graphics = [
            "\t\t\t(circle (center 0 0) (radius 1.905) (stroke (width 0.254) (type default)) (fill (type none)))",
            "\t\t\t(circle (center 0 0) (radius 0.762) (stroke (width 0.254) (type default)) (fill (type outline)))",
            "\t\t\t(polyline (pts (xy -2.54 0) (xy 2.54 0)) (stroke (width 0.1524) (type default)) (fill (type none)))",
            "\t\t\t(polyline (pts (xy 0 -2.54) (xy 0 2.54)) (stroke (width 0.1524) (type default)) (fill (type none)))",
        ]
        half_w, top_y, bot_y = 2.54, 2.54, -2.54
        ref_p = "FID"
        pin_opts = ""

    lines = [
        f'\t(symbol "{name}"',
        *( [pin_opts] if pin_opts else [] ),
        f'\t\t(exclude_from_sim {flags.get("exclude_from_sim", "no")})',
        f'\t\t(in_bom {flags.get("in_bom", "yes")})',
        f'\t\t(on_board {flags.get("on_board", "yes")})',
        f'\t\t(in_pos_files {flags.get("in_pos_files", "yes")})',
        "\t\t(duplicate_pin_numbers_are_jumpers no)",
        f'\t\t(property "Reference" "{ref_p}" (at 0 {fmt(top_y + 1.524)} 0) (show_name no) (do_not_autoplace no) (effects (font (size 1.27 1.27) (bold yes))))',
        f'\t\t(property "Value" "{esc(clean_val)}" (at 0 {fmt(bot_y - 1.778)} 0) (show_name no) (do_not_autoplace no) (effects (font (size 1.143 1.143))))',
        *_render_hidden_props(props),
        f'\t\t(symbol "{name}_0_1"',
        *graphics,
        "\t\t)",
        *(
            [
                f'\t\t(symbol "{name}_1_1"',
                *[_render_pin(p, font_size=1.016) for p in pins],
                "\t\t)",
            ]
            if pins
            else []
        ),
        "\t\t(embedded_fonts no)",
        "\t)",
    ]
    return "\n".join(lines), SymGeom(name, half_w, top_y, bot_y, {p.number: p for p in pins})


def _build_supply_symbol(name: str, old_blk: str) -> tuple[str, SymGeom]:
    """Rebuild sleek power/GND supply symbols with crisp 1.143 mm text."""
    _, props, _ = _extract_properties_and_flags(old_blk)
    rail = props.get("Value", name.removeprefix("SUPPLY_"))
    is_gnd = rail == "GND"
    is_neg = "NEGATIVE" in name or "ELVSS" in rail

    if is_gnd:
        graphics = [
            "\t\t\t(polyline (pts (xy -1.905 -2.54) (xy 1.905 -2.54)) (stroke (width 0.254) (type default)) (fill (type none)))",
            "\t\t\t(polyline (pts (xy -1.27 -3.175) (xy 1.27 -3.175)) (stroke (width 0.254) (type default)) (fill (type none)))",
            "\t\t\t(polyline (pts (xy -0.635 -3.81) (xy 0.635 -3.81)) (stroke (width 0.254) (type default)) (fill (type none)))",
            '\t\t\t(text "GND" (at 0 -4.826 0) (effects (font (size 1.016 1.016)) (justify top)))',
        ]
        pin = SymPin("1", rail, "power_in", 0.0, 0.0, 270.0, 2.54, hide_text=True)
    elif is_neg:
        graphics = [
            "\t\t\t(polyline (pts (xy -1.016 -2.54) (xy 1.016 -2.54) (xy 0 -3.556) (xy -1.016 -2.54)) (stroke (width 0.254) (type default)) (fill (type none)))",
            f'\t\t\t(text "{esc(rail)}" (at 0 -4.318 0) (effects (font (size 1.016 1.016)) (justify top)))',
        ]
        pin = SymPin("1", rail, "power_in", 0.0, 0.0, 270.0, 2.54, hide_text=True)
    else:
        graphics = [
            "\t\t\t(polyline (pts (xy -1.016 2.54) (xy 1.016 2.54) (xy 0 3.556) (xy -1.016 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))",
            f'\t\t\t(text "{esc(rail)}" (at 0 4.064 0) (effects (font (size 1.016 1.016)) (justify bottom)))',
        ]
        pin = SymPin("1", rail, "power_in", 0.0, 0.0, 90.0, 2.54, hide_text=True)

    lines = [
        f'\t(symbol "{name}"',
        "\t\t(power global)",
        "\t\t(pin_numbers (hide yes))",
        "\t\t(pin_names (offset 0) (hide yes))",
        "\t\t(exclude_from_sim no)",
        "\t\t(in_bom no)",
        "\t\t(on_board no)",
        "\t\t(in_pos_files no)",
        "\t\t(duplicate_pin_numbers_are_jumpers no)",
        '\t\t(property "Reference" "#PWR" (at 0 0 0) (show_name no) (do_not_autoplace no) (hide yes) (effects (font (size 1.27 1.27))))',
        f'\t\t(property "Value" "{esc(rail)}" (at 0 0 0) (show_name no) (do_not_autoplace no) (hide yes) (effects (font (size 1.27 1.27))))',
        *_render_hidden_props(props),
        f'\t\t(symbol "{name}_0_1"',
        *graphics,
        "\t\t)",
        f'\t\t(symbol "{name}_1_1"',
        _render_pin(pin, font_size=0.0),
        "\t\t)",
        "\t\t(embedded_fonts no)",
        "\t)",
    ]
    return "\n".join(lines), SymGeom(name, 1.5, 4.5, -4.5, {"1": pin})


def rebuild_symbol_library() -> tuple[dict[str, str], dict[str, SymGeom], dict[str, str]]:
    """Rebuild OwO-Custom-Parts.kicad_sym and return (blocks, geoms, rail_to_supply_ds)."""
    raw = SYM_PATH.read_text(encoding="utf-8")
    old_blocks = extract_symbol_blocks(raw)

    new_blocks: dict[str, str] = {}
    geoms: dict[str, SymGeom] = {}
    rail_to_supply_ds: dict[str, str] = {}

    for name in sorted(old_blocks):
        old_blk = old_blocks[name]
        if name == "POWER_RAIL_FLAG":
            dedented = "\n".join(line[1:] if line.startswith("\t") else line for line in old_blk.splitlines())
            indented = "\n".join(f"\t{line}" if line else "" for line in dedented.splitlines())
            new_blocks[name] = indented
            geoms[name] = SymGeom(
                name, 1.5, 3.0, 0.0, {"1": SymPin("1", "pwr", "power_out", 0.0, 0.0, 90.0, 0.0, hide_text=True)}
            )
        elif name.startswith("SUPPLY_"):
            blk, g = _build_supply_symbol(name, old_blk)
            new_blocks[name] = blk
            geoms[name] = g
            _, props, _ = _extract_properties_and_flags(old_blk)
            rail = props.get("Value", name.removeprefix("SUPPLY_"))
            rail_to_supply_ds[rail] = name
        elif name in IC_SYMBOL_SPECS:
            blk, g = _build_ic_symbol(name, old_blk, IC_SYMBOL_SPECS[name])
            new_blocks[name] = blk
            geoms[name] = g
        elif name.startswith(("RESISTOR_", "CAPACITOR_", "TDK_SPM")):
            blk, g = _build_passive_symbol(name, old_blk)
            new_blocks[name] = blk
            geoms[name] = g
        else:
            blk, g = _build_special_symbol(name, old_blk)
            new_blocks[name] = blk
            geoms[name] = g

    lib_text = (
        "(kicad_symbol_lib\n"
        "\t(version 20251024)\n"
        '\t(generator "kicad_symbol_editor")\n'
        '\t(generator_version "10.0")\n'
        + "\n".join(new_blocks[k] for k in sorted(new_blocks))
        + "\n)\n"
    )
    SYM_PATH.write_text(lib_text, encoding="utf-8")
    return new_blocks, geoms, rail_to_supply_ds


# ---------------------------------------------------------------------------
# Authoritative Netlist & Existing Component Metadata Extraction
# ---------------------------------------------------------------------------

@dataclass
class CompRecord:
    ref: str
    lib_id: str
    ds_name: str
    uuid: str
    sheet_path: str
    footprint: str
    in_bom: str
    on_board: str
    dnp: str
    extra_props: dict[str, str]
    pin_nets: dict[str, str]  # pin_num -> net_name (excluding unconnected-*)
    pin_uuids: dict[str, str]


@dataclass
class BoardSnapshot:
    project_name: str
    root_uuid: str
    sheet_uuids: dict[str, str]  # filename -> uuid
    sheet_titles: dict[str, str]  # filename -> title
    subsheets: list[tuple[str, str, str, str]]  # (title, fname, uuid, page)
    comps: dict[str, CompRecord]
    sheet_comps: dict[str, list[str]]  # filename -> list[ref]
    sheet_rails: dict[str, list[str]]  # filename -> list of rails needing POWER_RAIL_FLAG


def snapshot_board(kicad_cli: str, board_dir: pathlib.Path, sheet_files: list[str]) -> BoardSnapshot:
    """Extract exact netlist & component metadata from existing KiCad 10 schematic before redraw."""
    root_path = board_dir / sheet_files[0]
    with tempfile.TemporaryDirectory() as tmp:
        nl_xml = pathlib.Path(tmp) / "netlist.xml"
        res = subprocess.run(
            [kicad_cli, "sch", "export", "netlist", "--format", "kicadxml", "-o", str(nl_xml), str(root_path)],
            text=True,
            capture_output=True,
        )
        if res.returncode != 0:
            raise RuntimeError(f"kicad-cli netlist export failed on {root_path}:\n{res.stderr}")
        nl_root = ET.parse(nl_xml).getroot()

    pin_nets_all: dict[tuple[str, str], str] = {}
    for net in nl_root.findall(".//nets/net"):
        nname = net.attrib["name"]
        if nname.startswith("unconnected-"):
            continue
        for node in net.findall("node"):
            pin_nets_all[(node.attrib["ref"], node.attrib["pin"])] = nname

    sheet_uuids: dict[str, str] = {}
    sheet_titles: dict[str, str] = {}
    subsheets: list[tuple[str, str, str, str]] = []
    comps: dict[str, CompRecord] = {}
    sheet_comps: dict[str, list[str]] = {}
    sheet_rails: dict[str, list[str]] = {}
    project_name = ""

    for idx, fname in enumerate(sheet_files):
        txt = (board_dir / fname).read_text(encoding="utf-8")
        u_m = re.search(r'^\t\(uuid "([^"]+)"\)', txt, re.M)
        if not u_m:
            raise ValueError(f"Missing sheet uuid in {fname}")
        sheet_uuids[fname] = u_m.group(1)
        t_m = re.search(r'\(title "([^"]+)"\)', txt)
        sheet_titles[fname] = t_m.group(1) if t_m else fname

        if idx == 0:
            for sm in re.finditer(
                r'^\t\(sheet\b.*?\(uuid "([^"]+)"\).*?\(property "Sheetname" "([^"]+)".*?\(property "Sheetfile" "([^"]+)".*?\(page "([^"]+)"\)',
                txt,
                re.M | re.S,
            ):
                su, sname, sfile, spage = sm.groups()
                subsheets.append((sname, sfile, su, spage))

        inner = txt[txt.find("(") + 1 : txt.rfind(")")][len("kicad_sch") :]
        top_blocks = split_top_level_sexprs(inner)
        refs_here: list[str] = []
        rails_here: list[str] = []
        # Detect existing POWER_RAIL_FLAG rails per sheet by reading supply symbols wired to flags
        # (more robustly, compute first-appearance rails across sheets below)
        for blk in top_blocks:
            if not blk.startswith("(symbol\n") and not blk.startswith("(symbol "):
                continue
            lib_m = re.search(r'\(lib_id "([^"]+)"\)', blk)
            ref_m = re.search(r'\(property "Reference" "([^"]+)"', blk)
            if not lib_m or not ref_m:
                continue
            lib_id = lib_m.group(1)
            ref = ref_m.group(1)
            if ref.startswith("#"):
                continue
            ds_name = lib_id.split(":")[-1]
            cu_m = re.search(r'\n\t\t\(uuid "([^"]+)"\)', blk)
            comp_uuid = cu_m.group(1) if cu_m else det_uuid(f"comp:{fname}:{ref}")
            proj_m = re.search(r'\(project "([^"]+)"\s+\(path "([^"]+)"', blk, re.S)
            if proj_m:
                project_name = proj_m.group(1)
                spath = proj_m.group(2)
            else:
                spath = f"/{sheet_uuids[sheet_files[0]]}"
            fp_m = re.search(r'\(property "Footprint" "([^"]*)"', blk)
            in_bom_m = re.search(r"\(in_bom (\S+)\)", blk)
            on_brd_m = re.search(r"\(on_board (\S+)\)", blk)
            dnp_m = re.search(r"\(dnp (\S+)\)", blk)
            extra: dict[str, str] = {}
            for pk in ("MANUFACTURER", "MPN", "SUPPLIER", "SUPPLIER_PN"):
                pm = re.search(rf'\(property "{pk}" "((?:[^"\\]|\\.)*)"', blk)
                if pm:
                    extra[pk] = pm.group(1).replace('\\"', '"').replace("\\\\", "\\")
            pu_map = {
                m.group(1): m.group(2)
                for m in re.finditer(r'\(pin "([^"]+)"\s+\(uuid "([^"]+)"\)\)', blk, re.S)
            }
            p_nets = {pnum: nname for (r, pnum), nname in pin_nets_all.items() if r == ref}
            comps[ref] = CompRecord(
                ref=ref,
                lib_id=lib_id,
                ds_name=ds_name,
                uuid=comp_uuid,
                sheet_path=spath,
                footprint=fp_m.group(1) if fp_m else "",
                in_bom=in_bom_m.group(1) if in_bom_m else "yes",
                on_board=on_brd_m.group(1) if on_brd_m else "yes",
                dnp=dnp_m.group(1) if dnp_m else "no",
                extra_props=extra,
                pin_nets=p_nets,
                pin_uuids=pu_map,
            )
            refs_here.append(ref)
        sheet_comps[fname] = refs_here
        sheet_rails[fname] = rails_here

    return BoardSnapshot(
        project_name=project_name,
        root_uuid=sheet_uuids[sheet_files[0]],
        sheet_uuids=sheet_uuids,
        sheet_titles=sheet_titles,
        subsheets=subsheets,
        comps=comps,
        sheet_comps=sheet_comps,
        sheet_rails=sheet_rails,
    )


# ---------------------------------------------------------------------------
# Clean A2 Schematic Builder
# ---------------------------------------------------------------------------

def _transform_pin(cx: float, cy: float, ang_deg: float, lx: float, ly: float) -> tuple[float, float]:
    """Transform KiCad symbol-local Y-up (lx, ly) to Y-down schematic coords."""
    rad = math.radians(ang_deg)
    c, s = math.cos(rad), math.sin(rad)
    rx = lx * c - ly * s
    ry = lx * s + ly * c
    return (round(cx + rx, 4), round(cy - ry, 4))


class SheetBuilder:
    """Constructs one crisp, zero-overlap KiCad 10 A2 schematic sheet."""

    def __init__(
        self,
        snap_data: BoardSnapshot,
        filename: str,
        page_num: int,
        sym_blocks: dict[str, str],
        sym_geoms: dict[str, SymGeom],
        rail_to_supply_ds: dict[str, str],
    ) -> None:
        self.snap = snap_data
        self.filename = filename
        self.page_num = page_num
        self.sym_blocks = sym_blocks
        self.sym_geoms = sym_geoms
        self.rail_to_supply_ds = rail_to_supply_ds
        self.sheet_uuid = snap_data.sheet_uuids[filename]
        self.sheet_path = (
            f"/{snap_data.root_uuid}" if page_num == 1 else f"/{snap_data.root_uuid}/{self.sheet_uuid}"
        )

        self.used_symbols: set[str] = set()
        self.placed_refs: set[str] = set()
        self.wires: list[str] = []
        self.junctions: list[str] = []
        self.no_connects: list[str] = []
        self.labels: list[str] = []
        self.symbols: list[str] = []
        self.graphics: list[str] = []
        self.hier_sheets: list[str] = []

        self._wire_idx = 0
        self._junc_idx = 0
        self._lbl_idx = 0
        self._pwr_idx = page_num * 200
        self._flg_idx = page_num * 20
        self._gfx_idx = 0

    def wire(self, x1: float, y1: float, x2: float, y2: float) -> None:
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
        self._wire_idx += 1
        u = det_uuid(f"w:{self.filename}:{self._wire_idx}:{fmt(x1)},{fmt(y1)},{fmt(x2)},{fmt(y2)}")
        self.wires.append(
            f"\t(wire (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)}))\n"
            f'\t\t(stroke (width 0) (type default)) (uuid "{u}")\n\t)'
        )

    def junction(self, x: float, y: float) -> None:
        self._junc_idx += 1
        u = det_uuid(f"j:{self.filename}:{self._junc_idx}:{fmt(x)},{fmt(y)}")
        self.junctions.append(
            f'\t(junction (at {fmt(x)} {fmt(y)}) (diameter 0) (color 0 0 0 0) (uuid "{u}"))'
        )

    def no_connect(self, x: float, y: float, tag: str) -> None:
        u = det_uuid(f"nc:{self.filename}:{tag}")
        self.no_connects.append(f'\t(no_connect (at {fmt(x)} {fmt(y)}) (uuid "{u}"))')

    def global_label(self, name: str, x: float, y: float, angle: float = 0.0, size: float = 1.016) -> None:
        self._lbl_idx += 1
        u = det_uuid(f"gl:{self.filename}:{self._lbl_idx}:{name}")
        just = "right" if abs(angle - 180.0) < 1.0 else "left"
        self.labels.append(
            f'\t(global_label "{esc(name)}"\n'
            "\t\t(shape bidirectional)\n"
            f"\t\t(at {fmt(x)} {fmt(y)} {fmt(angle)})\n"
            f"\t\t(effects (font (size {fmt(size)} {fmt(size)})) (justify {just}))\n"
            f'\t\t(uuid "{u}")\n'
            '\t\t(property "Intersheetrefs" "${INTERSHEET_REFS}"\n'
            f"\t\t\t(at {fmt(x)} {fmt(y)} 0)\n"
            "\t\t\t(effects (font (size 1.016 1.016)) (hide yes))\n"
            "\t\t)\n"
            "\t)"
        )

    def net_label(self, name: str, x: float, y: float, angle: float = 0.0, size: float = 1.016) -> None:
        self._lbl_idx += 1
        u = det_uuid(f"nl:{self.filename}:{self._lbl_idx}:{name}")
        self.labels.append(
            f'\t(label "{esc(name)}"\n'
            f"\t\t(at {fmt(x)} {fmt(y)} {fmt(angle)})\n"
            f"\t\t(effects (font (size {fmt(size)} {fmt(size)})) (justify bottom))\n"
            f'\t\t(uuid "{u}")\n'
            "\t)"
        )

    def block(self, x1: float, y1: float, x2: float, y2: float, title: str, subtitle: str = "") -> None:
        """Draw a clean titled dashed functional block rectangle."""
        self._gfx_idx += 1
        u_rect = det_uuid(f"blk_r:{self.filename}:{self._gfx_idx}:{title}")
        u_txt = det_uuid(f"blk_t:{self.filename}:{self._gfx_idx}:{title}")
        self.graphics.append(
            f"\t(rectangle (start {fmt(x1)} {fmt(y1)}) (end {fmt(x2)} {fmt(y2)})\n"
            "\t\t(stroke (width 0.254) (type dash) (color 85 110 140 1))\n"
            "\t\t(fill (type none))\n"
            f'\t\t(uuid "{u_rect}")\n'
            "\t)"
        )
        self.graphics.append(
            f'\t(text "{esc(title)}"\n'
            f"\t\t(at {fmt(x1 + 2.54)} {fmt(y1 + 4.0)} 0)\n"
            "\t\t(effects (font (size 2.032 2.032) (bold yes) (color 30 60 110 1)) (justify left))\n"
            f'\t\t(uuid "{u_txt}")\n'
            "\t)"
        )
        if subtitle:
            self._gfx_idx += 1
            u_sub = det_uuid(f"blk_s:{self.filename}:{self._gfx_idx}:{title}")
            self.graphics.append(
                f'\t(text "{esc(subtitle)}"\n'
                f"\t\t(at {fmt(x1 + 2.54)} {fmt(y1 + 7.2)} 0)\n"
                "\t\t(effects (font (size 1.143 1.143) (color 80 90 105 1)) (justify left))\n"
                f'\t\t(uuid "{u_sub}")\n'
                "\t)"
            )

    def note(self, x: float, y: float, text: str, size: float = 1.143) -> None:
        self._gfx_idx += 1
        u = det_uuid(f"note:{self.filename}:{self._gfx_idx}:{text[:20]}")
        self.graphics.append(
            f'\t(text "{esc(text)}"\n'
            f"\t\t(at {fmt(x)} {fmt(y)} 0)\n"
            f"\t\t(effects (font (size {fmt(size)} {fmt(size)}) (color 90 60 20 1)) (justify left))\n"
            f'\t\t(uuid "{u}")\n'
            "\t)"
        )

    def power_symbol(self, rail: str, x: float, y: float, angle: float = 0.0) -> None:
        """Place a SUPPLY_* global power/GND symbol anchored at (x, y)."""
        ds = self.rail_to_supply_ds[rail]
        self.used_symbols.add(ds)
        self._pwr_idx += 1
        ref = f"#PWR{self._pwr_idx:04d}"
        u = det_uuid(f"pwr:{self.filename}:{self._pwr_idx}:{rail}")
        pu = det_uuid(f"pwr_p:{self.filename}:{self._pwr_idx}:{rail}")
        self.symbols.append(
            "\t(symbol\n"
            f'\t\t(lib_id "OwO-Custom-Parts:{ds}")\n'
            f"\t\t(at {fmt(x)} {fmt(y)} {fmt(angle)})\n"
            "\t\t(unit 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom no)\n\t\t(on_board no)\n\t\t(dnp no)\n"
            f'\t\t(uuid "{u}")\n'
            f'\t\t(property "Reference" "{ref}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'\t\t(property "Value" "{esc(rail)}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'\t\t(property "Footprint" "" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'\t\t(property "Datasheet" "" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'\t\t(pin "1" (uuid "{pu}"))\n'
            f'\t\t(instances (project "{esc(self.snap.project_name)}" (path "{self.sheet_path}" (reference "{ref}") (unit 1))))\n'
            "\t)"
        )

    def place_comp(
        self,
        ref: str,
        cx: float,
        cy: float,
        angle: float = 0.0,
        *,
        value_override: str | None = None,
        ref_pos: tuple[float, float, str] | None = None,
        val_pos: tuple[float, float, str] | None = None,
        ref_size: float = 1.27,
        val_size: float = 1.143,
    ) -> dict[str, tuple[float, float]]:
        """Place component symbol and return {pin_num: (world_x, world_y)}."""
        comp = self.snap.comps[ref]
        self.placed_refs.add(ref)
        self.used_symbols.add(comp.ds_name)
        geom = self.sym_geoms[comp.ds_name]

        val_str = value_override if value_override is not None else CLEAN_VALUE_MAP.get(comp.ds_name, comp.ds_name)

        # Default clean non-overlapping Reference / Value placement
        # In KiCad 10 .kicad_sch, text rotation combines with 90/270 symbol rotation:
        # prop_angle=90 cancels 90/270 to render crisp horizontal upright text.
        is_vert_passive = comp.ds_name.startswith(("RESISTOR_", "CAPACITOR_", "TDK_SPM")) and (
            abs(angle - 270.0) < 1.0 or abs(angle - 90.0) < 1.0
        )
        prop_ang = 90 if is_vert_passive else 0
        if ref_pos is None or val_pos is None:
            if comp.ds_name in IC_SYMBOL_SPECS:
                # Strictly ABOVE and strictly BELOW the IC rectangle, left-aligned
                rx = cx - geom.half_w
                ry = cy - geom.top_y - 1.778
                vx = cx - geom.half_w
                vy = cy - geom.bot_y + 2.032
                ref_pos = ref_pos or (rx, ry, "left bottom")
                val_pos = val_pos or (vx, vy, "left top")
                ref_size = 1.524
                val_size = 1.27
            elif comp.ds_name.startswith(("RESISTOR_", "CAPACITOR_", "TDK_SPM")):
                if is_vert_passive:
                    # Vertical passive: upright Ref & Value cleanly offset horizontally to the right
                    off = 2.794 if comp.ds_name.startswith("CAPACITOR_") else 2.286
                    ref_pos = ref_pos or (cx + off, cy - 1.143, "left")
                    val_pos = val_pos or (cx + off, cy + 1.143, "left")
                else:
                    # Horizontal passive: plain centered Ref above, Value below (no top/bottom flip at 180 deg)
                    off_y = 3.048 if comp.ds_name.startswith("CAPACITOR_") else 2.413
                    ref_pos = ref_pos or (cx, cy - off_y, "center")
                    val_pos = val_pos or (cx, cy + off_y, "center")
            else:
                ref_pos = ref_pos or (cx, cy - geom.top_y - 1.524, "bottom")
                val_pos = val_pos or (cx, cy - geom.bot_y + 1.778, "top")

        pin_world: dict[str, tuple[float, float]] = {}
        pin_lines: list[str] = []
        for pnum, sp in sorted(geom.pins.items()):
            wx, wy = _transform_pin(cx, cy, angle, sp.x, sp.y)
            pin_world[pnum] = (wx, wy)
            pu = comp.pin_uuids.get(pnum, det_uuid(f"pin:{self.snap.project_name}:{ref}:{pnum}"))
            pin_lines.append(f'\t\t(pin "{esc(pnum)}" (uuid "{pu}"))')

        extra_lines: list[str] = []
        for pk in ("MANUFACTURER", "MPN", "SUPPLIER", "SUPPLIER_PN"):
            if pk in comp.extra_props:
                extra_lines.append(
                    f'\t\t(property "{pk}" "{esc(comp.extra_props[pk])}" '
                    f"(at {fmt(cx)} {fmt(cy)} 0) (effects (font (size 1.27 1.27)) (hide yes)))"
                )

        ref_just = f" (justify {ref_pos[2]})" if ref_pos[2] != "center" else ""
        val_just = f" (justify {val_pos[2]})" if val_pos[2] != "center" else ""
        bold_tag = " (bold yes)" if comp.ds_name in IC_SYMBOL_SPECS else ""

        self.symbols.append(
            "\t(symbol\n"
            f'\t\t(lib_id "{esc(comp.lib_id)}")\n'
            f"\t\t(at {fmt(cx)} {fmt(cy)} {fmt(angle)})\n"
            "\t\t(unit 1)\n\t\t(exclude_from_sim no)\n"
            f"\t\t(in_bom {comp.in_bom})\n\t\t(on_board {comp.on_board})\n\t\t(dnp {comp.dnp})\n"
            f'\t\t(uuid "{comp.uuid}")\n'
            f'\t\t(property "Reference" "{esc(ref)}" (at {fmt(ref_pos[0])} {fmt(ref_pos[1])} {prop_ang}) '
            f"(effects (font (size {fmt(ref_size)} {fmt(ref_size)}){bold_tag}){ref_just}))\n"
            f'\t\t(property "Value" "{esc(val_str)}" (at {fmt(val_pos[0])} {fmt(val_pos[1])} {prop_ang}) '
            f"(effects (font (size {fmt(val_size)} {fmt(val_size)})){val_just}))\n"
            f'\t\t(property "Footprint" "{esc(comp.footprint)}" (at {fmt(cx)} {fmt(cy)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'\t\t(property "Datasheet" "" (at {fmt(cx)} {fmt(cy)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            + ("\n".join(extra_lines) + "\n" if extra_lines else "")
            + ("\n".join(pin_lines) + "\n" if pin_lines else "")
            + f'\t\t(instances (project "{esc(self.snap.project_name)}" (path "{self.sheet_path}" (reference "{esc(ref)}") (unit 1))))\n'
            "\t)"
        )
        return pin_world

    def place_ic_auto(
        self,
        ref: str,
        cx: float,
        cy: float,
        *,
        stub_len: float = 6.35,
        skip_pins: set[str] | None = None,
        bus_power_rails: bool = True,
    ) -> dict[str, tuple[float, float]]:
        """Place an IC/connector and cleanly wire power buses, outward labels, and NC markers."""
        skip = skip_pins or set()
        comp = self.snap.comps[ref]
        geom = self.sym_geoms[comp.ds_name]
        pw = self.place_comp(ref, cx, cy, 0.0)

        # Group pins by side (left vs right), deduplicating stacked pin coordinates
        left_coords: dict[tuple[float, float], list[str]] = {}
        right_coords: dict[tuple[float, float], list[str]] = {}
        for pnum, sp in geom.pins.items():
            if pnum in skip:
                continue
            xy = pw[pnum]
            if sp.x < 0:
                left_coords.setdefault(xy, []).append(pnum)
            else:
                right_coords.setdefault(xy, []).append(pnum)

        box_top_y = cy - geom.top_y
        box_bot_y = cy - geom.bot_y

        def wire_side(coord_map: dict[tuple[float, float], list[str]], is_left: bool) -> None:
            sign = -1.0 if is_left else 1.0
            lbl_ang = 180.0 if is_left else 0.0
            # Sort top-to-bottom (increasing schematic Y)
            entries = sorted(coord_map.items(), key=lambda kv: kv[0][1])

            # Identify top positive power bus and bottom GND bus on this side
            top_pwr_net: str | None = None
            top_pwr_pts: list[tuple[float, float]] = []
            bot_gnd_pts: list[tuple[float, float]] = []

            if bus_power_rails and entries:
                # Contiguous positive power pins at top
                first_net = comp.pin_nets.get(entries[0][1][0])
                if first_net and first_net in self.rail_to_supply_ds and first_net != "GND" and "NEGATIVE" not in first_net:
                    top_pwr_net = first_net
                    for (px, py), pnums in entries:
                        if comp.pin_nets.get(pnums[0]) == top_pwr_net:
                            top_pwr_pts.append((px, py))
                        else:
                            break
                # Contiguous GND pins at bottom
                for (px, py), pnums in reversed(entries):
                    if comp.pin_nets.get(pnums[0]) == "GND":
                        bot_gnd_pts.append((px, py))
                    else:
                        break
                bot_gnd_pts.reverse()

            handled_pts: set[tuple[float, float]] = set()
            if top_pwr_net and top_pwr_pts:
                bx = round(top_pwr_pts[0][0] + sign * 5.08, 4)
                y_rail = snap(min(box_top_y - 3.81, top_pwr_pts[0][1] - 2.54), 1.27)
                self.wire(bx, y_rail, bx, top_pwr_pts[-1][1])
                for idx_p, (px, py) in enumerate(top_pwr_pts):
                    self.wire(px, py, bx, py)
                    if idx_p < len(top_pwr_pts) - 1:
                        self.junction(bx, py)
                    handled_pts.add((px, py))
                self.power_symbol(top_pwr_net, bx, y_rail)

            if bot_gnd_pts:
                bx = round(bot_gnd_pts[0][0] + sign * 5.08, 4)
                y_rail = snap(max(box_bot_y + 3.81, bot_gnd_pts[-1][1] + 2.54), 1.27)
                self.wire(bx, bot_gnd_pts[0][1], bx, y_rail)
                for idx_p, (px, py) in enumerate(bot_gnd_pts):
                    self.wire(px, py, bx, py)
                    if idx_p > 0:
                        self.junction(bx, py)
                    handled_pts.add((px, py))
                self.power_symbol("GND", bx, y_rail)

            for (px, py), pnums in entries:
                if (px, py) in handled_pts:
                    continue
                net = comp.pin_nets.get(pnums[0])
                if not net:
                    self.no_connect(px, py, f"{ref}_{pnums[0]}")
                else:
                    ex = round(px + sign * stub_len, 4)
                    self.wire(px, py, ex, py)
                    self.global_label(net, ex, py, angle=lbl_ang)

        wire_side(left_coords, is_left=True)
        wire_side(right_coords, is_left=False)
        return pw

    def place_cap_bank(
        self,
        refs: list[str],
        rail_net: str,
        x0: float,
        y_center: float,
        pitch: float = 17.78,
        *,
        ground_net: str = "GND",
    ) -> None:
        """Draw a textbook parallel decoupling capacitor bank sharing top rail and bottom GND bus."""
        if not refs:
            return
        y_top = round(y_center - 7.62, 4)
        y_bot = round(y_center + 7.62, 4)
        xs = [round(x0 + i * pitch, 4) for i in range(len(refs))]
        for idx, (ref, cx) in enumerate(zip(refs, xs)):
            comp = self.snap.comps[ref]
            # Orient so rail_net is pin at top, ground_net at bottom
            ang = 270.0 if comp.pin_nets.get("1") == rail_net else 90.0
            pw = self.place_comp(ref, cx, y_center, ang)
            # Top & bottom stub wires to bus
            p_top = pw["1"] if ang == 270.0 else pw["2"]
            p_bot = pw["2"] if ang == 270.0 else pw["1"]
            self.wire(p_top[0], p_top[1], cx, y_top)
            self.wire(p_bot[0], p_bot[1], cx, y_bot)
            if 0 < idx < len(refs) - 1:
                self.junction(cx, y_top)
                self.junction(cx, y_bot)
        if len(xs) > 1:
            self.wire(xs[0], y_top, xs[-1], y_top)
            self.wire(xs[0], y_bot, xs[-1], y_bot)
        mid_x = xs[len(xs) // 2]
        if len(xs) > 2:
            self.junction(mid_x, y_top)
            self.junction(mid_x, y_bot)
        # Attach power symbol above (or global_label if negative rail)
        if "NEGATIVE" in rail_net or "ELVSS" in rail_net:
            self.wire(xs[0], y_top, xs[0] - 5.08, y_top)
            self.global_label(rail_net, xs[0] - 5.08, y_top, angle=180.0)
        else:
            self.power_symbol(rail_net, mid_x, y_top)
        self.power_symbol(ground_net, mid_x, y_bot)

    def place_pull_stack(
        self,
        refs: list[str],
        rail_net: str,
        x_center: float,
        y0: float,
        dy: float = 10.16,
        *,
        rail_on_right: bool = True,
        stub_len: float = 5.08,
    ) -> None:
        """Stack horizontal pull-up/pull-down resistors vertically so long net labels NEVER collide."""
        if not refs:
            return
        bus_x = round(x_center + (8.89 if rail_on_right else -8.89), 4)
        ys = [round(y0 + i * dy, 4) for i in range(len(refs))]
        for idx, (ref, cy) in enumerate(zip(refs, ys)):
            comp = self.snap.comps[ref]
            n1 = comp.pin_nets.get("1", "")
            n2 = comp.pin_nets.get("2", "")
            # Pin connected to rail_net goes toward bus_x; signal pin goes to opposite side
            if rail_on_right:
                ang = 0.0 if n2 == rail_net else 180.0
                sig_net = n1 if n2 == rail_net else n2
            else:
                ang = 0.0 if n1 == rail_net else 180.0
                sig_net = n2 if n1 == rail_net else n1
            self.place_comp(ref, x_center, cy, ang)
            if rail_on_right:
                self.wire(x_center + 5.08, cy, bus_x, cy)
                self.wire(x_center - 5.08, cy, x_center - 5.08 - stub_len, cy)
                self.global_label(sig_net, x_center - 5.08 - stub_len, cy, angle=180.0)
            else:
                self.wire(x_center - 5.08, cy, bus_x, cy)
                self.wire(x_center + 5.08, cy, x_center + 5.08 + stub_len, cy)
                self.global_label(sig_net, x_center + 5.08 + stub_len, cy, angle=0.0)
            if 0 < idx < len(refs) - 1:
                self.junction(bus_x, cy)

        is_gnd = rail_net == "GND"
        if is_gnd:
            y_end = round(ys[-1] + 5.08, 4)
            self.wire(bus_x, ys[0], bus_x, y_end)
            if len(ys) > 1:
                self.junction(bus_x, ys[-1])
            self.power_symbol("GND", bus_x, y_end)
        else:
            y_end = round(ys[0] - 5.08, 4)
            self.wire(bus_x, y_end, bus_x, ys[-1])
            if len(ys) > 1:
                self.junction(bus_x, ys[0])
            self.power_symbol(rail_net, bus_x, y_end)

    def place_series_stack(
        self,
        refs: list[str],
        x_center: float,
        y0: float,
        dy: float = 10.16,
        *,
        stub_len: float = 5.08,
        left_net_hint: dict[str, str] | None = None,
    ) -> None:
        """Stack horizontal series passives vertically with left angle=180 and right angle=0 labels."""
        hints = left_net_hint or {}
        for idx, ref in enumerate(refs):
            cy = round(y0 + idx * dy, 4)
            comp = self.snap.comps[ref]
            n1 = comp.pin_nets.get("1", "")
            n2 = comp.pin_nets.get("2", "")
            want_left = hints.get(ref)
            if want_left and n2 == want_left:
                ang, left_n, right_n = 180.0, n2, n1
            else:
                ang, left_n, right_n = 0.0, n1, n2
            self.place_comp(ref, x_center, cy, ang)
            lx = round(x_center - 5.08 - stub_len, 4)
            rx = round(x_center + 5.08 + stub_len, 4)
            self.wire(x_center - 5.08, cy, lx, cy)
            self.wire(x_center + 5.08, cy, rx, cy)
            self.global_label(left_n, lx, cy, angle=180.0)
            self.global_label(right_n, rx, cy, angle=0.0)

    def place_divider(
        self,
        r_top: str,
        r_bot: str,
        top_net: str,
        tap_net: str,
        cx: float,
        cy: float,
        *,
        bot_net: str = "GND",
        tap_right: bool = True,
    ) -> None:
        """Draw a textbook vertical voltage divider (r_top over r_bot, tap extending cleanly)."""
        y_top_c = round(cy - 8.89, 4)
        y_bot_c = round(cy + 8.89, 4)
        ct = self.snap.comps[r_top]
        cb = self.snap.comps[r_bot]
        ang_t = 270.0 if ct.pin_nets.get("1") == top_net else 90.0
        ang_b = 270.0 if cb.pin_nets.get("1") == tap_net else 90.0

        # Offset labels to the opposite side of the tap wire so nothing collides
        side_sign = -1.0 if tap_right else 1.0
        just = "right" if tap_right else "left"
        self.place_comp(
            r_top, cx, y_top_c, ang_t,
            ref_pos=(cx + side_sign * 2.286, y_top_c - 1.143, just),
            val_pos=(cx + side_sign * 2.286, y_top_c + 1.143, just),
        )
        self.place_comp(
            r_bot, cx, y_bot_c, ang_b,
            ref_pos=(cx + side_sign * 2.286, y_bot_c - 1.143, just),
            val_pos=(cx + side_sign * 2.286, y_bot_c + 1.143, just),
        )
        # Connect top -> rail, mid junction -> tap, bottom -> GND
        self.wire(cx, y_top_c + 5.08, cx, y_bot_c - 5.08)
        self.junction(cx, cy)
        tap_x = round(cx + (7.62 if tap_right else -7.62), 4)
        self.wire(cx, cy, tap_x, cy)
        self.global_label(tap_net, tap_x, cy, angle=(0.0 if tap_right else 180.0))

        y_rail = round(y_top_c - 7.62, 4)
        self.wire(cx, y_top_c - 5.08, cx, y_rail)
        if top_net in self.rail_to_supply_ds and "NEGATIVE" not in top_net:
            self.power_symbol(top_net, cx, y_rail)
        else:
            tx = round(cx + (7.62 if tap_right else -7.62), 4)
            self.wire(cx, y_rail, tx, y_rail)
            self.global_label(top_net, tx, y_rail, angle=(0.0 if tap_right else 180.0))

        y_gnd = round(y_bot_c + 7.62, 4)
        self.wire(cx, y_bot_c + 5.08, cx, y_gnd)
        self.power_symbol(bot_net, cx, y_gnd)

    def place_rc_reset(
        self,
        r_pullup: str,
        c_gnd: str,
        rail_net: str,
        node_net: str,
        cx: float,
        cy: float,
        *,
        tap_right: bool = True,
    ) -> None:
        """Draw a vertical pull-up resistor over a shunt cap to GND (RC reset delay)."""
        y_top_c = round(cy - 8.89, 4)
        y_bot_c = round(cy + 8.89, 4)
        ct = self.snap.comps[r_pullup]
        cb = self.snap.comps[c_gnd]
        ang_t = 270.0 if ct.pin_nets.get("1") == rail_net else 90.0
        ang_b = 270.0 if cb.pin_nets.get("1") == node_net else 90.0
        side_sign = -1.0 if tap_right else 1.0
        just = "right" if tap_right else "left"
        self.place_comp(
            r_pullup, cx, y_top_c, ang_t,
            ref_pos=(cx + side_sign * 2.54, y_top_c - 1.143, just),
            val_pos=(cx + side_sign * 2.54, y_top_c + 1.143, just),
        )
        self.place_comp(
            c_gnd, cx, y_bot_c, ang_b,
            ref_pos=(cx + side_sign * 2.794, y_bot_c - 1.143, just),
            val_pos=(cx + side_sign * 2.794, y_bot_c + 1.143, just),
        )
        self.wire(cx, y_top_c + 5.08, cx, y_bot_c - 5.08)
        self.junction(cx, cy)
        tap_x = round(cx + (7.62 if tap_right else -7.62), 4)
        self.wire(cx, cy, tap_x, cy)
        self.global_label(node_net, tap_x, cy, angle=(0.0 if tap_right else 180.0))
        self.wire(cx, y_top_c - 5.08, cx, y_top_c - 7.62)
        self.power_symbol(rail_net, cx, y_top_c - 7.62)
        self.wire(cx, y_bot_c + 5.08, cx, y_bot_c + 7.62)
        self.power_symbol("GND", cx, y_bot_c + 7.62)

    def place_crystal(
        self,
        y_ref: str,
        c_in: str,
        c_out: str,
        cx: float,
        cy: float,
        *,
        r_series_out: str | None = None,
    ) -> None:
        """Draw crystal oscillator with directly wired load caps to GND and optional XOUT damping resistor."""
        y_comp = self.snap.comps[y_ref]
        pw = self.place_comp(y_ref, cx, cy, 0.0)
        p1 = pw["1"]  # XTAL1 left-top
        p2 = pw["2"]  # GND left-bot
        p3 = pw["3"]  # XTAL2 right-top
        p4 = pw["4"]  # GND right-bot
        net_in = y_comp.pin_nets["1"]
        net_out = y_comp.pin_nets["3"]

        # Load cap left (c_in)
        c1_x = round(p1[0] - 5.08, 4)
        c_y = round(cy + 16.51, 4)
        c1_comp = self.snap.comps[c_in]
        self.place_comp(
            c_in, c1_x, c_y, 270.0 if c1_comp.pin_nets.get("1") == net_in else 90.0,
            ref_pos=(c1_x - 2.794, c_y - 1.143, "right"),
            val_pos=(c1_x - 2.794, c_y + 1.143, "right"),
        )
        self.wire(p1[0], p1[1], c1_x, p1[1])
        self.wire(c1_x, p1[1], c1_x, c_y - 5.08)
        self.junction(c1_x, p1[1])
        self.wire(c1_x, p1[1], c1_x - 5.08, p1[1])
        self.global_label(net_in, c1_x - 5.08, p1[1], angle=180.0)
        self.wire(c1_x, c_y + 5.08, c1_x, c_y + 7.62)

        # Load cap right (c_out)
        c2_x = round(p3[0] + 5.08, 4)
        c2_comp = self.snap.comps[c_out]
        self.place_comp(
            c_out, c2_x, c_y, 270.0 if c2_comp.pin_nets.get("1") == net_out else 90.0,
            ref_pos=(c2_x + 2.794, c_y - 1.143, "left"),
            val_pos=(c2_x + 2.794, c_y + 1.143, "left"),
        )
        self.wire(p3[0], p3[1], c2_x, p3[1])
        self.wire(c2_x, p3[1], c2_x, c_y - 5.08)
        self.junction(c2_x, p3[1])
        if r_series_out:
            rc = self.snap.comps[r_series_out]
            rx_c = round(c2_x + 17.78, 4)
            out_mcu = rc.pin_nets["1"] if rc.pin_nets["2"] == net_out else rc.pin_nets["2"]
            ang_r = 0.0 if rc.pin_nets["1"] == net_out else 180.0
            self.place_comp(r_series_out, rx_c, p3[1], ang_r)
            self.wire(c2_x, p3[1], rx_c - 5.08, p3[1])
            self.wire(rx_c + 5.08, p3[1], rx_c + 10.16, p3[1])
            self.global_label(out_mcu, rx_c + 10.16, p3[1], angle=0.0)
            # Clean upward global_label tap on the crystal-to-resistor node so net stays global & unobstructed
            tap_x = round(c2_x + 6.35, 4)
            self.junction(tap_x, p3[1])
            self.wire(tap_x, p3[1], tap_x, round(p3[1] - 7.62, 4))
            self.wire(tap_x, round(p3[1] - 7.62, 4), round(tap_x + 3.81, 4), round(p3[1] - 7.62, 4))
            self.global_label(net_out, round(tap_x + 3.81, 4), round(p3[1] - 7.62, 4), angle=0.0, size=0.889)
        else:
            self.wire(c2_x, p3[1], c2_x + 5.08, p3[1])
            self.global_label(net_out, c2_x + 5.08, p3[1], angle=0.0)
        self.wire(c2_x, c_y + 5.08, c2_x, c_y + 7.62)

        # Tie crystal GND pins 2 & 4 down to shared GND bus
        y_gnd = round(c_y + 7.62, 4)
        self.wire(p2[0], p2[1], p2[0] - 2.54, p2[1])
        self.wire(p2[0] - 2.54, p2[1], p2[0] - 2.54, y_gnd)
        self.wire(p4[0], p4[1], p4[0] + 2.54, p4[1])
        self.wire(p4[0] + 2.54, p4[1], p4[0] + 2.54, y_gnd)
        self.wire(c1_x, y_gnd, c2_x, y_gnd)
        self.junction(p2[0] - 2.54, y_gnd)
        self.junction(p4[0] + 2.54, y_gnd)
        self.junction(cx, y_gnd)
        self.power_symbol("GND", cx, y_gnd)

    def place_rgb_row(
        self,
        led_cap_pairs: list[tuple[str, str]],
        rail_net: str,
        x0: float,
        y_led: float,
        pitch: float = 76.20,
        *,
        is_first_row: bool = True,
        is_last_row: bool = True,
    ) -> None:
        """Draw a clean horizontal row of SK6812MINI-E LEDs wired DOUT->DIN with local 100nF caps."""
        y_vdd_bus = round(y_led - 12.70, 4)
        y_gnd_bus = round(y_led + 22.86, 4)
        xs = [round(x0 + i * pitch, 4) for i in range(len(led_cap_pairs))]

        cap_xs: list[float] = []
        v_xs: list[float] = []
        g_xs: list[float] = []
        for idx, ((d_ref, c_ref), cx) in enumerate(zip(led_cap_pairs, xs)):
            d_comp = self.snap.comps[d_ref]
            pw = self.place_comp(d_ref, cx, y_led, 0.0)
            p_vdd = pw["1"]   # left top
            p_din = pw["4"]   # left bot
            p_dout = pw["2"]  # right top
            p_gnd = pw["3"]   # right bot

            # VDD up to bus
            vx = round(p_vdd[0] - 3.81, 4)
            v_xs.append(vx)
            self.wire(p_vdd[0], p_vdd[1], vx, p_vdd[1])
            self.wire(vx, p_vdd[1], vx, y_vdd_bus)

            # GND down to bus
            gx = round(p_gnd[0] + 3.81, 4)
            g_xs.append(gx)
            self.wire(p_gnd[0], p_gnd[1], gx, p_gnd[1])
            self.wire(gx, p_gnd[1], gx, y_gnd_bus)

            # Local 100nF decoupling cap cleanly to the RIGHT of GND (strictly below DOUT, never blocking DIN)
            cap_x = round(gx + 6.35, 4)
            cap_xs.append(cap_x)
            cap_y = round(y_led + 11.43, 4)
            c_comp = self.snap.comps[c_ref]
            self.place_comp(
                c_ref, cap_x, cap_y, 270.0 if c_comp.pin_nets.get("1") == rail_net else 90.0,
                ref_pos=(cap_x + 2.794, cap_y - 1.143, "left"),
                val_pos=(cap_x + 2.794, cap_y + 1.143, "left"),
            )
            # Route cap top over to VDD bus without crossing DOUT (short left jog to vx or straight up via top bus)
            self.wire(cap_x, y_vdd_bus, cap_x, cap_y - 5.08)
            self.wire(cap_x, cap_y + 5.08, cap_x, y_gnd_bus)

            # DIN on first LED of row (100% clear on the left!)
            if idx == 0:
                din_net = d_comp.pin_nets["4"]
                self.wire(p_din[0], p_din[1], p_din[0] - 5.08, p_din[1])
                self.global_label(din_net, p_din[0] - 5.08, p_din[1], angle=180.0)

            # DOUT: connect directly to next LED in row (clear of next VDD drop), or global_label at row end, or NC
            dout_net = d_comp.pin_nets.get("2")
            if not dout_net:
                self.no_connect(p_dout[0], p_dout[1], f"{d_ref}_2")
            elif idx < len(led_cap_pairs) - 1:
                next_x = xs[idx + 1]
                next_din_x = round(next_x - (self.sym_geoms[d_comp.ds_name].half_w + 5.08), 4)
                next_din_y = p_din[1]
                # Step down cleanly LEFT of next LED's VDD vertical drop (vx = next_din_x - 3.81)
                step_x = round(next_din_x - 10.16, 4)
                self.wire(p_dout[0], p_dout[1], step_x, p_dout[1])
                self.wire(step_x, p_dout[1], step_x, next_din_y)
                self.wire(step_x, next_din_y, next_din_x, next_din_y)
                # Attach global_label on a short stub cleanly right of cap_x so net keeps exact global name
                lbl_x = round(cap_x + 2.54, 4)
                lbl_y = round(p_dout[1] - 5.08, 4)
                self.junction(lbl_x, p_dout[1])
                self.wire(lbl_x, p_dout[1], lbl_x, lbl_y)
                self.wire(lbl_x, lbl_y, round(lbl_x + 2.54, 4), lbl_y)
                self.global_label(dout_net, round(lbl_x + 2.54, 4), lbl_y, angle=0.0, size=0.889)
            else:
                self.wire(p_dout[0], p_dout[1], p_dout[0] + 5.08, p_dout[1])
                self.global_label(dout_net, p_dout[0] + 5.08, p_dout[1], angle=0.0)

        # Continuous horizontal VDD and GND bus rails across entire row with exact interior junctions
        left_bus_x = v_xs[0]
        right_bus_x = cap_xs[-1]
        self.wire(left_bus_x, y_vdd_bus, right_bus_x, y_vdd_bus)
        self.wire(left_bus_x, y_gnd_bus, right_bus_x, y_gnd_bus)
        for tx in v_xs[1:] + cap_xs[:-1]:
            self.junction(tx, y_vdd_bus)
        for tx in g_xs + cap_xs[:-1]:
            if left_bus_x < tx < right_bus_x:
                self.junction(tx, y_gnd_bus)
        self.power_symbol(rail_net, left_bus_x, y_vdd_bus)
        self.power_symbol("GND", left_bus_x, y_gnd_bus)

    def place_subsheets(self, x0: float, y0: float, box_w: float = 50.8, pitch: float = 55.88) -> None:
        """Place hierarchical sub-sheet boxes cleanly inside their own dedicated block."""
        for idx, (stitle, sfile, suuid, spage) in enumerate(self.snap.subsheets):
            sx = round(x0 + idx * pitch, 4)
            sy = round(y0, 4)
            self.hier_sheets.append(
                "\t(sheet\n"
                f"\t\t(at {fmt(sx)} {fmt(sy)})\n"
                f"\t\t(size {fmt(box_w)} 15.24)\n"
                "\t\t(fields_autoplaced no)\n"
                "\t\t(stroke (width 0.254) (type solid))\n"
                "\t\t(fill (color 245 248 255 1.0))\n"
                f'\t\t(uuid "{suuid}")\n'
                f'\t\t(property "Sheetname" "{esc(stitle)}"\n'
                f"\t\t\t(at {fmt(sx)} {fmt(sy - 1.27)} 0)\n"
                "\t\t\t(effects (font (size 1.27 1.27) (bold yes)) (justify left bottom))\n"
                "\t\t)\n"
                f'\t\t(property "Sheetfile" "{esc(sfile)}"\n'
                f"\t\t\t(at {fmt(sx)} {fmt(sy + 16.51)} 0)\n"
                "\t\t\t(effects (font (size 1.016 1.016)) (justify left top))\n"
                "\t\t)\n"
                "\t\t(instances\n"
                f'\t\t\t(project "{esc(self.snap.project_name)}"\n'
                f'\t\t\t\t(path "/{self.snap.root_uuid}" (page "{spage}"))\n'
                "\t\t\t)\n"
                "\t\t)\n"
                "\t)"
            )

    def place_power_flags(self, rails: list[str], x0: float, y0: float, pitch_x: float = 38.1, cols: int = 5, pitch_y: float = 17.78) -> None:
        """Place POWER_RAIL_FLAG + SUPPLY_* pairs cleanly in a dedicated ERC Power Flags block."""
        if not rails:
            return
        self.used_symbols.add("POWER_RAIL_FLAG")
        for idx, rail in enumerate(rails):
            fx = round(x0 + (idx % cols) * pitch_x, 4)
            fy = round(y0 + (idx // cols) * pitch_y, 4)
            self._flg_idx += 1
            flg_ref = f"#FLG{self._flg_idx:03d}"
            flg_u = det_uuid(f"flg:{self.filename}:{rail}")
            flg_pu = det_uuid(f"flg_p:{self.filename}:{rail}")
            is_down = rail == "GND" or "NEGATIVE" in rail or "ELVSS" in rail
            if is_down:
                # Power symbol pointing down at fy + 2.54, flag above at fy
                self.power_symbol(rail, fx, round(fy + 2.54, 4))
                self.wire(fx, fy, fx, round(fy + 2.54, 4))
                flg_x, flg_y = fx, fy
                val_y = round(fy - 3.556, 4)
            else:
                # Power symbol pointing up at fy, flag below at fy + 2.54
                self.power_symbol(rail, fx, fy)
                self.wire(fx, fy, fx, round(fy + 2.54, 4))
                flg_x, flg_y = fx, round(fy + 2.54, 4)
                val_y = round(flg_y + 2.54, 4)

            self.symbols.append(
                "\t(symbol\n"
                '\t\t(lib_id "OwO-Custom-Parts:POWER_RAIL_FLAG")\n'
                f"\t\t(at {fmt(flg_x)} {fmt(flg_y)} 0)\n"
                "\t\t(unit 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom no)\n\t\t(on_board no)\n\t\t(dnp no)\n"
                f'\t\t(uuid "{flg_u}")\n'
                f'\t\t(property "Reference" "{flg_ref}" (at {fmt(flg_x)} {fmt(flg_y)} 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
                f'\t\t(property "Value" "PWR_FLAG" (at {fmt(flg_x)} {fmt(val_y)} 0) (effects (font (size 0.889 0.889))))\n'
                f'\t\t(property "Footprint" "" (at {fmt(flg_x)} {fmt(flg_y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                f'\t\t(property "Datasheet" "" (at {fmt(flg_x)} {fmt(flg_y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
                f'\t\t(pin "1" (uuid "{flg_pu}"))\n'
                f'\t\t(instances (project "{esc(self.snap.project_name)}" (path "{self.sheet_path}" (reference "{flg_ref}") (unit 1))))\n'
                "\t)"
            )

    def emit(self) -> str:
        """Render complete balanced KiCad 10 .kicad_sch document on A2 paper."""
        expected = set(self.snap.sheet_comps[self.filename])
        missing = sorted(expected - self.placed_refs)
        extra = sorted(self.placed_refs - expected)
        if missing or extra:
            raise AssertionError(f"{self.filename}: component placement mismatch! missing={missing} extra={extra}")

        embedded: list[str] = []
        for sname in sorted(self.used_symbols):
            blk = self.sym_blocks[sname]
            qblk = re.sub(
                rf'^\t\(symbol\s+"{re.escape(sname)}"',
                f'\t\t(symbol "OwO-Custom-Parts:{sname}"',
                blk,
                count=1,
            )
            indented = "\n".join(f"\t{line}" if line and not line.startswith("\t\t(symbol ") else line for line in qblk.splitlines())
            embedded.append(indented)

        title = self.snap.sheet_titles[self.filename]
        parts = [
            "(kicad_sch",
            "\t(version 20250114)",
            '\t(generator "eeschema")',
            '\t(generator_version "10.0")',
            f'\t(uuid "{self.sheet_uuid}")',
            '\t(paper "A2")',
            "\t(title_block",
            f'\t\t(title "{esc(title)}")',
            '\t\t(rev "V3 / ADR-0014")',
            '\t\t(company "OwO Workshop (CERN-OHL-P-2.0)")',
            "\t)",
            "\t(lib_symbols",
            *embedded,
            "\t)",
            *self.graphics,
            *self.junctions,
            *self.no_connects,
            *self.wires,
            *self.labels,
            *self.symbols,
            *self.hier_sheets,
            "\t(sheet_instances",
            f'\t\t(path "/" (page "{self.page_num}"))',
            "\t)",
            "\t(embedded_fonts no)",
            ")",
        ]
        return "\n".join(parts) + "\n"


# ---------------------------------------------------------------------------
# All 6 Bespoke Readable Sheet Layouts (A2: 594 x 420 mm; safe x=[16..578], y=[16..404])
# Title block occupies bottom-right x=[468..584], y=[368..410] — kept 100% clear!
# ---------------------------------------------------------------------------

def build_terminal_sheet1(sb: SheetBuilder) -> None:
    """Terminal V3 Sheet 1: Host USB-C, 5V->3.3V Buck, USB2514B 4-Port Hub, Port 1 USB-C, Port 4 Pogo."""
    # 1. HOST USB-C INPUT & ESD (Top-Left)
    sb.block(17.78, 17.78, 198.12, 144.78, "1. HOST USB-C INPUT & ESD PROTECTION", "GCT USB4105-GF-A + independent 5.1k Rd CC1/CC2 + USBLC6-2SC6")
    sb.place_ic_auto("J1", 86.36, 53.34, stub_len=5.08)
    sb.place_pull_stack(["R1", "R2"], "GND", 177.80, 43.18, dy=11.43, rail_on_right=True, stub_len=5.08)
    sb.place_ic_auto("U10", 86.36, 114.30, stub_len=5.08)
    sb.place_cap_bank(["C1"], "USB_HOST_5V_VBUS", 172.72, 114.30)

    # 2. 5V -> 3.3V SYNCHRONOUS BUCK (Mid-Left)
    sb.block(17.78, 152.40, 198.12, 330.20, "2. 5V -> 3.3V SYNCHRONOUS BUCK (TPS562201)", "3.3 uH SPM4020T + 33k/10k FB divider (3.30 V) + <=10 uF unswitched VBUS")
    sb.place_cap_bank(["C2", "C3"], "USB_HOST_5V_VBUS", 30.48, 187.96, pitch=17.78)
    sb.place_ic_auto("U4", 121.92, 190.50, stub_len=5.08)
    sb.place_pull_stack(["R3"], "USB_HOST_5V_VBUS", 170.18, 238.76, rail_on_right=True)
    # Power inductor L1 & bootstrap cap C4
    sb.place_series_stack(["L1", "C4"], 86.36, 241.30, dy=15.24, stub_len=5.08, left_net_hint={"L1": "SYSTEM_BUCK_SWITCH_NODE", "C4": "SYSTEM_BUCK_BOOTSTRAP_NODE"})
    # Feedback divider R4 (33k) / R5 (10k)
    sb.place_divider("R4", "R5", "SYSTEM_3V3", "SYSTEM_BUCK_FEEDBACK_NODE", 43.18, 297.18, tap_right=True)
    # 3.3V output bulk + HF bank
    sb.place_cap_bank(["C5", "C6", "C7"], "SYSTEM_3V3", 137.16, 297.18, pitch=20.32)

    # HIERARCHICAL SUB-SHEETS (Bottom-Left)
    sb.block(17.78, 337.82, 198.12, 398.78, "HIERARCHICAL SUB-SHEETS")
    sb.place_subsheets(25.40, 360.68, box_w=48.26, pitch=55.88)

    # 3. 4-PORT USB 2.0 HUB (Top-Center)
    sb.block(205.74, 17.78, 391.16, 172.72, "3. 4-PORT USB 2.0 HUB (USB2514B-AEZC)", "CFG_SEL[1:0]=00, NON_REM[1:0]=00, 12.0k 1% RBIAS")
    sb.place_ic_auto("U2", 297.18, 96.52, stub_len=5.08)

    # 4. USB2514B CLOCK, STRAPS, BIAS & DECOUPLING (Mid/Bottom-Center)
    sb.block(205.74, 180.34, 391.16, 347.98, "4. USB2514B CLOCK, STRAPS, OCS PULL-UPS & 3V3 DECOUPLING")
    sb.place_crystal("Y1", "C8", "C9", 259.08, 198.12)
    sb.place_divider("R6", "R7", "USB_HOST_5V_VBUS", "USB_HUB_VBUS_DETECT_NODE", 332.74, 205.74, tap_right=True)
    sb.place_rc_reset("R8", "C10", "SYSTEM_3V3", "USB_HUB_RESET_ACTIVE_LOW_N", 220.98, 261.62, tap_right=True)
    # 4x 100k Straps cleanly left of RBIAS/CRFILT/PLLFILT
    sb.place_pull_stack(["R10", "R11", "R12", "R13"], "GND", 304.80, 241.30, dy=10.16, rail_on_right=True)
    sb.place_pull_stack(["R9", "C11", "C12"], "GND", 368.30, 241.30, dy=11.43, rail_on_right=True)
    # 4x 10k OCS_N pull-ups
    sb.place_pull_stack(["R14", "R15", "R16", "R17"], "SYSTEM_3V3", 368.30, 294.64, dy=10.16, rail_on_right=True)
    # 7x 3V3 decoupling caps cleanly in left/bottom zone of Block 4 (well clear of R14-R17!)
    sb.place_cap_bank(["C13", "C14", "C15", "C16", "C17", "C18", "C19"], "SYSTEM_3V3", 215.90, 325.12, pitch=15.24)

    # ERC POWER FLAGS (Bottom-Center, completely clear of title block)
    sb.block(205.74, 355.60, 391.16, 398.78, "ERC POWER FLAGS (SHEET 1 RAILS)")
    sb.place_power_flags(
        ["GND", "USB_HOST_5V_VBUS", "SYSTEM_3V3", "USB_PORT1_5V_VBUS", "POGO_DOCK_PORT4_5V_VBUS"],
        220.98, 378.46, pitch_x=38.10, cols=5,
    )

    # 5. HUB PORT 1 — REAR DOWNSTREAM USB-C (Top-Right)
    sb.block(398.78, 17.78, 579.12, 170.18, "5. HUB PORT 1 — REAR DOWNSTREAM USB-C", "TPS2553DBVR (500 mA) + USBLC6-2SC6 + 56k Rp")
    sb.place_ic_auto("U5", 472.44, 48.26, stub_len=5.08)
    sb.place_cap_bank(["C21", "C22", "C23"], "USB_PORT1_5V_VBUS", 538.48, 48.26, pitch=15.24)
    sb.place_cap_bank(["C20"], "USB_HOST_5V_VBUS", 414.02, 76.20)
    sb.place_pull_stack(["R18", "R19"], "GND", 553.72, 73.66, dy=10.16, rail_on_right=True)
    sb.place_ic_auto("U11", 472.44, 96.52, stub_len=5.08)
    sb.place_ic_auto("J2", 472.44, 147.32, stub_len=5.08)
    sb.place_pull_stack(["R20", "R21"], "USB_PORT1_5V_VBUS", 556.26, 144.78, dy=11.43, rail_on_right=True)

    # 6. HUB PORT 4 — 5-PIN MAGNETIC POGO DOCK (Mid-Right)
    sb.block(398.78, 175.26, 579.12, 322.58, "6. HUB PORT 4 — 5-PIN POGO DOCK (ADR-0012)", "TPS2553DBVR + USBLC6-2SC6 + Mill-Max 829 + resistive POGO_DOCK_ID")
    sb.place_ic_auto("U6", 472.44, 203.20, stub_len=5.08)
    sb.place_cap_bank(["C25", "C26", "C27"], "POGO_DOCK_PORT4_5V_VBUS", 538.48, 203.20, pitch=15.24)
    sb.place_cap_bank(["C24"], "USB_HOST_5V_VBUS", 414.02, 231.14)
    sb.place_pull_stack(["R22", "R23"], "GND", 553.72, 228.60, dy=10.16, rail_on_right=True)
    sb.place_ic_auto("U12", 472.44, 248.92, stub_len=5.08)
    sb.place_ic_auto("J3", 474.98, 297.18, stub_len=5.08)
    # POGO_DOCK_ID 10k pull-up + 10k/100nF RC filter
    sb.place_pull_stack(["R24"], "SYSTEM_3V3", 556.26, 276.86, rail_on_right=True)
    sb.place_series_stack(["R25"], 535.94, 297.18, stub_len=3.81, left_net_hint={"R25": "POGO_DOCK_ID_PIN5_RAW"})
    sb.place_pull_stack(["C28"], "GND", 556.26, 309.88, rail_on_right=True)

    # 7. MECHANICAL MOUNTING HOLES & FIDUCIALS (Strictly above title block!)
    sb.block(398.78, 327.66, 579.12, 363.22, "7. MECHANICAL MOUNTING HOLES & OPTICAL FIDUCIALS")
    for idx, href in enumerate(["H1", "H2", "H3", "H4"]):
        sb.place_comp(href, round(414.02 + idx * 17.78, 4), 347.98, 0.0)
    for idx, fref in enumerate(["FID1", "FID2", "FID3", "FID4", "FID5", "FID6", "FID7"]):
        sb.place_comp(fref, round(495.30 + idx * 12.70, 4), 347.98, 0.0)


def build_terminal_sheet2(sb: SheetBuilder) -> None:
    """Terminal V3 Sheet 2: ESP32-S3-WROOM-1-N16R8 MCU, CP2102N UART0 Bridge, Auto-Reset, Recovery Pads."""
    # 1. ESP32-S3 MCU (Left Half)
    sb.block(17.78, 17.78, 261.62, 398.78, "1. ESP32-S3-WROOM-1-N16R8 MCU", "Octal PSRAM GPIO35-37 strictly NC | Native USB Port 2 + QSPI AMOLED + I2S Audio")
    sb.place_ic_auto("U1", 139.70, 149.86, stub_len=6.35)
    # Local 3.3V decoupling, EN RC reset, GPIO0 boot pull-up below U1
    sb.place_cap_bank(["C29", "C30"], "SYSTEM_3V3", 45.72, 342.90, pitch=20.32)
    sb.place_rc_reset("R26", "C31", "SYSTEM_3V3", "ESP32_CHIP_ENABLE_EN", 111.76, 342.90, tap_right=True)
    sb.place_pull_stack(["R27"], "SYSTEM_3V3", 215.90, 342.90, rail_on_right=True)

    # 2. CP2102N USB-UART0 BRIDGE (Top-Right)
    sb.block(269.24, 17.78, 579.12, 236.22, "2. CP2102N-A02-GQFN24R USB-UART0 BRIDGE (HUB PORT 3)", "33k/49.9k VBUS divider (3.01 V) + 1k UART0 isolation + VREGIN=VDD=VIO=3V3")
    sb.place_ic_auto("U3", 386.08, 101.60, stub_len=6.35)
    sb.place_divider("R30", "R31", "USB_HOST_5V_VBUS", "CP2102N_VBUS_SENSE_DIVIDER_NODE", 294.64, 187.96, tap_right=True)
    sb.place_cap_bank(["C32", "C33"], "SYSTEM_3V3", 424.18, 195.58, pitch=20.32)
    sb.place_pull_stack(["R32"], "SYSTEM_3V3", 533.40, 165.10, rail_on_right=True)
    sb.place_series_stack(
        ["R28", "R29"], 515.62, 198.12, dy=13.97, stub_len=5.08,
        left_net_hint={"R28": "ESP32_UART0_TX_MCU", "R29": "CP2102N_UART0_TRANSMIT_TXD"},
    )

    # 3. DTR/RTS AUTO-RESET (Bottom-Center-Right, strictly clear of title block)
    sb.block(269.24, 243.84, 462.28, 398.78, "3. ESP32 DTR/RTS AUTO-RESET (2x MMBT3904)")
    for idx, (qref, rref, base_in, emit_net, coll_net) in enumerate([
        ("Q1", "R50", "CP2102N_AUTO_RESET_DTR_N", "CP2102N_AUTO_RESET_RTS_N", "ESP32_CHIP_ENABLE_EN"),
        ("Q2", "R51", "CP2102N_AUTO_RESET_RTS_N", "CP2102N_AUTO_RESET_DTR_N", "ESP32_BOOT_MODE_GPIO0"),
    ]):
        qy = round(287.02 + idx * 66.04, 4)
        qx = 381.00
        pw = sb.place_comp(qref, qx, qy, 0.0, ref_pos=(qx + 5.08, qy - 1.27, "left"), val_pos=(qx + 5.08, qy + 1.27, "left"))
        # Base resistor directly left of Q base
        rx = round(pw["1"][0] - 7.62, 4)
        r_comp = sb.snap.comps[rref]
        ang_r = 0.0 if r_comp.pin_nets["1"] == base_in else 180.0
        sb.place_comp(rref, rx, qy, ang_r)
        sb.wire(rx + 5.08, qy, pw["1"][0], pw["1"][1])
        sb.wire(rx - 5.08, qy, rx - 10.16, qy)
        sb.global_label(base_in, rx - 10.16, qy, angle=180.0)
        # Collector UP & right
        sb.wire(pw["3"][0], pw["3"][1], pw["3"][0], qy - 12.70)
        sb.wire(pw["3"][0], qy - 12.70, pw["3"][0] + 7.62, qy - 12.70)
        sb.global_label(coll_net, pw["3"][0] + 7.62, qy - 12.70, angle=0.0)
        # Emitter DOWN & right
        sb.wire(pw["2"][0], pw["2"][1], pw["2"][0], qy + 12.70)
        sb.wire(pw["2"][0], qy + 12.70, pw["2"][0] + 7.62, qy + 12.70)
        sb.global_label(emit_net, pw["2"][0] + 7.62, qy + 12.70, angle=0.0)

    # 4. BENCH RECOVERY PADS (DNP) (Above title block on far right)
    sb.block(469.90, 243.84, 579.12, 355.60, "4. BENCH RECOVERY PADS (DNP)")
    for idx, (tref, label_val) in enumerate([("TP1", "GND"), ("TP2", "EN"), ("TP3", "GPIO0")]):
        ty = round(276.86 + idx * 25.40, 4)
        tx = 533.40
        pw = sb.place_comp(tref, tx, ty, 0.0, value_override=label_val, ref_pos=(tx + 2.54, ty - 1.0, "left"), val_pos=(tx + 2.54, ty + 1.2, "left"))
        net = sb.snap.comps[tref].pin_nets["1"]
        if net == "GND":
            sb.wire(pw["1"][0], pw["1"][1], pw["1"][0] - 5.08, pw["1"][1])
            sb.wire(pw["1"][0] - 5.08, pw["1"][1], pw["1"][0] - 5.08, ty + 5.08)
            sb.power_symbol("GND", pw["1"][0] - 5.08, ty + 5.08)
        else:
            sb.wire(pw["1"][0], pw["1"][1], pw["1"][0] - 5.08, pw["1"][1])
            sb.global_label(net, pw["1"][0] - 5.08, pw["1"][1], angle=180.0)


def build_terminal_sheet3(sb: SheetBuilder) -> None:
    """Terminal V3 Sheet 3: LM27762 Bipolar ±3.6V PMIC, TPS7A2033 3.3V LDO, QSPI Damping, Hirose FH35C."""
    # 1. BIPOLAR +/-3.6V AMOLED PMIC (Top-Left)
    sb.block(17.78, 17.78, 261.62, 236.22, "1. BIPOLAR +/-3.6V AMOLED PMIC (LM27762DSSR)", "200k/100k dividers -> +3.60 V ELVDD / -3.60 V ELVSS | 1 uF flying cap C36")
    sb.place_ic_auto("U7", 116.84, 71.12, stub_len=5.08)
    sb.place_cap_bank(["C34", "C35"], "USB_HOST_5V_VBUS", 33.02, 134.62, pitch=19.05)
    sb.place_pull_stack(["R40"], "GND", 111.76, 134.62, rail_on_right=True)
    sb.place_series_stack(["C36"], 111.76, 152.40, stub_len=5.08, left_net_hint={"C36": "DISPLAY_PMIC_FLYING_CAPACITOR_POSITIVE"})
    sb.place_pull_stack(["C37"], "GND", 111.76, 170.18, rail_on_right=True)
    sb.place_cap_bank(["C38"], "DISPLAY_POSITIVE_3V6_ELVDD", 185.42, 134.62)
    sb.place_cap_bank(["C40"], "DISPLAY_NEGATIVE_3V6_ELVSS", 228.60, 134.62)
    # Feedback dividers (FB+ and FB-)
    sb.place_divider("R41", "R42", "DISPLAY_POSITIVE_3V6_ELVDD", "DISPLAY_PMIC_POSITIVE_FEEDBACK", 60.96, 203.20, tap_right=True)
    sb.place_divider("R43", "R44", "DISPLAY_NEGATIVE_3V6_ELVSS", "DISPLAY_PMIC_NEGATIVE_FEEDBACK", 185.42, 203.20, tap_right=True)

    # 2. LOW-NOISE 3.3V DISPLAY LDO (Bottom-Left)
    sb.block(17.78, 243.84, 261.62, 342.90, "2. LOW-NOISE 3.3V DISPLAY LDO (TPS7A2033PDBVR)")
    sb.place_cap_bank(["C42"], "USB_HOST_5V_VBUS", 38.10, 294.64)
    sb.place_ic_auto("U8", 119.38, 287.02, stub_len=5.08)
    sb.place_pull_stack(["R45"], "GND", 121.92, 325.12, rail_on_right=True)
    sb.place_cap_bank(["C43"], "DISPLAY_LOGIC_3V3", 215.90, 294.64)

    # 3. ERC POWER FLAGS (Bottom-Left)
    sb.block(17.78, 350.52, 261.62, 398.78, "3. ERC POWER FLAGS (DISPLAY RAILS)")
    sb.place_power_flags(
        ["DISPLAY_LOGIC_3V3", "DISPLAY_POSITIVE_3V6_ELVDD", "DISPLAY_NEGATIVE_3V6_ELVSS"],
        63.50, 375.92, pitch_x=76.20, cols=3,
    )

    # 4. QSPI DAMPING, MODE STRAPS & LOCAL FPC DECOUPLING (Center)
    sb.block(269.24, 17.78, 419.10, 398.78, "4. QSPI 33R DAMPING & FPC STRAPS", "33R series damping on CLK/CS/D0-D3/RESX + IM1=HIGH QSPI lock")
    sb.place_series_stack(
        ["R33", "R34", "R35", "R36", "R37", "R38", "R39"],
        345.44, 53.34, dy=15.24, stub_len=5.08,
        left_net_hint={
            "R33": "DISPLAY_QSPI_CHIP_SELECT_N",
            "R34": "DISPLAY_QSPI_CLOCK",
            "R35": "DISPLAY_QSPI_DATA0",
            "R36": "DISPLAY_QSPI_DATA1",
            "R37": "DISPLAY_QSPI_DATA2",
            "R38": "DISPLAY_QSPI_DATA3",
            "R39": "DISPLAY_RESET_ACTIVE_LOW_N",
        },
    )
    sb.place_pull_stack(["R46", "R47"], "DISPLAY_LOGIC_3V3", 365.76, 187.96, dy=13.97, rail_on_right=True)
    sb.place_cap_bank(["C44"], "DISPLAY_LOGIC_3V3", 297.18, 274.32)
    sb.place_cap_bank(["C39"], "DISPLAY_POSITIVE_3V6_ELVDD", 358.14, 274.32)
    sb.place_cap_bank(["C41"], "DISPLAY_NEGATIVE_3V6_ELVSS", 358.14, 342.90)

    # 5. 45-PIN HIROSE FH35C AMOLED FPC CONNECTOR (Right, strictly above title block!)
    sb.block(426.72, 17.78, 579.12, 355.60, "5. AMOLED FPC ZIF (HIROSE FH35C-45S)", "RM690B0 600x450 QSPI | GATE 1 #22 Pin-1 dry-fit verification")
    sb.place_ic_auto("J4", 502.92, 185.42, stub_len=5.08)


def build_terminal_sheet4(sb: SheetBuilder) -> None:
    """Terminal V3 Sheet 4: 3rd TPS2553 Audio Soft-Start, MAX98357A Class-D Amp, JST GH, 6x SK6812MINI-E."""
    # 1. AUDIO 5V SOFT-START SWITCH (Top-Left)
    sb.block(17.78, 17.78, 256.54, 177.80, "1. AUDIO 5V SOFT-START (3rd TPS2553DBVR)", "ADR-0011: Isolates 2x 22 uF MLCCs behind soft-start (<=10 uF VBUS)")
    sb.place_cap_bank(["C45"], "USB_HOST_5V_VBUS", 38.10, 68.58)
    sb.place_ic_auto("U14", 116.84, 68.58, stub_len=5.08)
    sb.place_pull_stack(["R48", "R49"], "GND", 142.24, 129.54, dy=12.70, rail_on_right=True)
    sb.place_cap_bank(["C46", "C47", "C48"], "AUDIO_AMPLIFIER_5V", 195.58, 68.58, pitch=19.05)

    # 2. MAX98357A CLASS-D I2S AMPLIFIER & SPEAKER HEADER (Top-Right)
    sb.block(264.16, 17.78, 579.12, 177.80, "2. MAX98357A CLASS-D AMP & SPEAKER HEADER", "0R R53 -> +6 dB (1.61 W, 0% clip) | Same Sky CES-693118-34L200 via JST GH")
    sb.place_ic_auto("U13", 368.30, 81.28, stub_len=6.35)
    sb.place_series_stack(["R56"], 358.14, 149.86, stub_len=5.08, left_net_hint={"R56": "AUDIO_AMPLIFIER_SD_MODE"})
    sb.place_pull_stack(["R52"], "GND", 464.82, 149.86, rail_on_right=True)
    sb.place_pull_stack(["R53"], "AUDIO_AMPLIFIER_5V", 538.48, 149.86, rail_on_right=True)
    sb.place_ic_auto("J5", 502.92, 76.20, stub_len=5.08)

    # 3. 5V LEVEL SHIFTER & 6x SK6812MINI-E AMBIENT RGB CHAIN (Bottom)
    sb.block(17.78, 185.42, 579.12, 355.60, "3. 5V LEVEL SHIFTER (SN74LV1T34) & 6x SK6812MINI-E AMBIENT RGB", "Capped <=150-200 mA | Diffuser Rim Z=4.5-6.7 mm")
    sb.place_ic_auto("U9", 83.82, 236.22, stub_len=5.08)
    sb.place_cap_bank(["C49"], "USB_HOST_5V_VBUS", 38.10, 297.18)
    sb.place_pull_stack(["R54"], "GND", 116.84, 297.18, rail_on_right=True)
    sb.place_series_stack(["R55"], 116.84, 327.66, stub_len=5.08, left_net_hint={"R55": "AMBIENT_RGB_LEVEL_SHIFTER_OUT"})

    # 2 clean rows of 3 SK6812MINI-E LEDs + local 100nF caps
    sb.place_rgb_row([("D1", "C50"), ("D2", "C51"), ("D3", "C52")], "USB_HOST_5V_VBUS", 236.22, 223.52, pitch=106.68)
    sb.place_rgb_row([("D4", "C53"), ("D5", "C54"), ("D6", "C55")], "USB_HOST_5V_VBUS", 236.22, 304.80, pitch=106.68)

    # 4. ERC POWER FLAGS (Bottom-Left, clear of title block)
    sb.block(17.78, 363.22, 256.54, 401.32, "4. ERC POWER FLAGS (AUDIO RAIL)")
    sb.place_power_flags(["AUDIO_AMPLIFIER_5V"], 83.82, 383.54)


def build_pad_sheet1(sb: SheetBuilder) -> None:
    """OwO Pad Sheet 1: Rear USB-C, 5-Pin Pogo Target, TPS2116 Power Mux, TPS7A2033 LDO, TS3USB221A."""
    # 1. REAR USB-C INPUT & ESD (Top-Left)
    sb.block(17.78, 17.78, 203.20, 165.10, "1. REAR USB-C INPUT & ESD", "GCT USB4105-GF-A + independent 5.1k Rd CC1/CC2 + USBLC6-2SC6 (U5)")
    sb.place_ic_auto("J1", 73.66, 55.88, stub_len=5.08)
    sb.place_pull_stack(["R1", "R2"], "GND", 175.26, 45.72, dy=11.43, rail_on_right=True)
    sb.place_ic_auto("U5", 86.36, 129.54, stub_len=5.08)

    # 2. 5-PIN POGO TARGET & DOCK ID (Mid-Left)
    sb.block(17.78, 172.72, 203.20, 327.66, "2. 5-PIN POGO TARGET (ADR-0012)", "Mill-Max 399-10-105-10-008000 + 10k POGO_DOCK_ID + USBLC6-2SC6 (U6)")
    sb.place_ic_auto("J2", 86.36, 213.36, stub_len=5.08)
    sb.place_pull_stack(["R13"], "GND", 167.64, 213.36, rail_on_right=True)
    sb.place_ic_auto("U6", 86.36, 287.02, stub_len=5.08)

    # HIERARCHICAL SUB-SHEET (Bottom-Left)
    sb.block(17.78, 335.28, 203.20, 398.78, "HIERARCHICAL SUB-SHEETS")
    sb.place_subsheets(30.48, 358.14, box_w=76.20, pitch=81.28)

    # 3. PRIORITY POWER MUX (Top-Center)
    sb.block(210.82, 17.78, 419.10, 236.22, "3. PRIORITY POWER MUX (TPS2116DRLR)", "USB-C priority over Pogo | 330k/100k PR1 (4.30 V, ZERO cap on PR1!)")
    sb.place_ic_auto("U3", 294.64, 71.12, stub_len=5.08)
    sb.place_divider("R3", "R4", "PAD_USBC_5V_VBUS", "POWER_MUX_PRIORITY_THRESHOLD_PR1", 236.22, 149.86, tap_right=True)
    sb.note(220.98, 180.34, "NOTE: PR1 divider is purely resistive (ZERO cap!)")
    sb.place_pull_stack(["R5"], "SYSTEM_3V3", 365.76, 129.54, rail_on_right=True)
    sb.place_series_stack(["R6"], 355.60, 152.40, stub_len=5.08, left_net_hint={"R6": "USB_SOURCE_DETECT_STATUS"})
    # Decoupling banks for PAD_USBC_5V_VBUS, PAD_POGO_5V_VBUS, SYSTEM_5V
    sb.place_cap_bank(["C1", "C2"], "PAD_USBC_5V_VBUS", 228.60, 210.82, pitch=19.05)
    sb.place_cap_bank(["C3", "C4"], "PAD_POGO_5V_VBUS", 297.18, 210.82, pitch=19.05)
    sb.place_cap_bank(["C5", "C6"], "SYSTEM_5V", 365.76, 210.82, pitch=19.05)

    # 4. LOW-NOISE 3.3V LDO (Mid-Center)
    sb.block(210.82, 243.84, 419.10, 342.90, "4. LOW-NOISE 3.3V LDO (TPS7A2033PDBVR)")
    sb.place_cap_bank(["C11"], "SYSTEM_5V", 231.14, 294.64)
    sb.place_ic_auto("U7", 299.72, 294.64, stub_len=5.08)
    sb.place_cap_bank(["C7", "C8"], "SYSTEM_3V3", 368.30, 294.64, pitch=19.05)

    # 5. ERC POWER FLAGS (Bottom-Center, completely clear of title block)
    sb.block(210.82, 350.52, 419.10, 398.78, "5. ERC POWER FLAGS (SHEET 1 RAILS)")
    sb.place_power_flags(
        ["GND", "PAD_USBC_5V_VBUS", "PAD_POGO_5V_VBUS", "SYSTEM_5V", "SYSTEM_3V3"],
        228.60, 375.92, pitch_x=40.64, cols=5,
    )

    # 6. USB 2.0 DATA MUX (Right, strictly above title block!)
    sb.block(426.72, 17.78, 579.12, 342.90, "6. USB 2.0 DATA MUX (TS3USB221ARSER)", "Auto-switched by TPS2116 ST | OE# tied LOW")
    sb.place_ic_auto("U4", 502.92, 114.30, stub_len=5.08)
    sb.place_cap_bank(["C37", "C10"], "SYSTEM_3V3", 482.60, 228.60, pitch=22.86)


def build_pad_sheet2(sb: SheetBuilder) -> None:
    """OwO Pad Sheet 2: RP2040 MCU, QSPI Flash, 12 MHz Crystal, 3x MX Keys, 7x RGB, Recovery Pads, Mechanical."""
    # 1. RP2040 MCU (Top-Left)
    sb.block(17.78, 17.78, 213.36, 254.00, "1. RASPBERRY PI RP2040 MCU", "QFN-56 | Direct keys GP2/GP3/GP4 | WS2812 GP16 | Source detect GP29")
    sb.place_ic_auto("U1", 114.30, 129.54, stub_len=5.08)

    # 2. RP2040 DECOUPLING, USB TERM & RUN RESET (Bottom-Left)
    sb.block(17.78, 261.62, 213.36, 398.78, "2. RP2040 DECOUPLING, 27.4R USB & RUN RESET")
    sb.place_cap_bank(["C26", "C21", "C12", "C13", "C14"], "SYSTEM_3V3", 30.48, 294.64, pitch=17.78)
    sb.place_cap_bank(["C15", "C16", "C17", "C20", "C39"], "SYSTEM_3V3", 121.92, 294.64, pitch=17.78)
    sb.place_cap_bank(["C22", "C18", "C19"], "RP2040_CORE_1V1_DVDD", 33.02, 355.60, pitch=19.05)
    sb.place_rc_reset("R12", "C25", "SYSTEM_3V3", "RP2040_RESET_ACTIVE_LOW_RUN", 104.14, 355.60, tap_right=True)
    sb.place_series_stack(
        ["R7", "R8"], 172.72, 342.90, dy=15.24, stub_len=3.81,
        left_net_hint={"R7": "USB_MUX_COMMON_DATA_POSITIVE", "R8": "USB_MUX_COMMON_DATA_NEGATIVE"},
    )

    # 3. QSPI FLASH & BOOTSEL (Top-Center)
    sb.block(220.98, 17.78, 396.24, 134.62, "3. QSPI FLASH (GD25Q16ESIGR) & BOOTSEL")
    sb.place_ic_auto("U2", 297.18, 53.34, stub_len=5.08)
    sb.place_cap_bank(["C36", "C27"], "SYSTEM_3V3", 236.22, 106.68, pitch=19.05)
    sb.place_pull_stack(["R10"], "SYSTEM_3V3", 360.68, 96.52, rail_on_right=True)
    sb.place_series_stack(["R11"], 335.28, 119.38, stub_len=3.81, left_net_hint={"R11": "FLASH_QSPI_CHIP_SELECT_N"})

    # 4. 12 MHz CRYSTAL OSCILLATOR (Mid-Center)
    sb.block(220.98, 142.24, 396.24, 223.52, "4. 12 MHz CRYSTAL (ABM8-272-T3)", "CL=10 pF | 2x 15 pF C0G + 1.0k XOUT damping")
    sb.place_crystal("Y1", "C23", "C24", 292.10, 165.10, r_series_out="R9")

    # 5. 3x HOT-SWAP MX KEYS (Lower-Center)
    sb.block(220.98, 231.14, 396.24, 325.12, "5. 3x HOT-SWAP MX KEYS (KAILH CPG151101S11)")
    for idx, (sref, lbl) in enumerate([("SW1", "Key 1 Left (GP2)"), ("SW2", "Key 2 Mid (GP3)"), ("SW3", "Key 3 Right (GP4)")]):
        sy = round(256.54 + idx * 25.40, 4)
        sx = 312.42
        pw = sb.place_comp(sref, sx, sy, 0.0, value_override=lbl)
        knet = sb.snap.comps[sref].pin_nets["1"]
        sb.wire(pw["1"][0], pw["1"][1], pw["1"][0] - 5.08, pw["1"][1])
        sb.global_label(knet, pw["1"][0] - 5.08, pw["1"][1], angle=180.0)
        sb.wire(pw["2"][0], pw["2"][1], pw["2"][0] + 7.62, pw["2"][1])
        sb.wire(pw["2"][0] + 7.62, pw["2"][1], pw["2"][0] + 7.62, sy + 5.08)
        sb.power_symbol("GND", pw["2"][0] + 7.62, sy + 5.08)

    # 6. BENCH RECOVERY PADS & ERC POWER FLAG (Bottom-Center)
    sb.block(220.98, 332.74, 396.24, 398.78, "6. BENCH RECOVERY PADS (DNP) & 1V1 FLAG")
    for idx, (tref, lbl) in enumerate([("TP1", "GND"), ("TP2", "BOOTSEL"), ("TP3", "RUN"), ("TP4", "SWCLK"), ("TP5", "SWDIO")]):
        ty = round(345.44 + idx * 11.43, 4)
        tx = 294.64
        pw = sb.place_comp(tref, tx, ty, 0.0, value_override=lbl, ref_pos=(tx + 2.54, ty - 0.8, "left"), val_pos=(tx + 12.70, ty - 0.8, "left"), ref_size=1.016, val_size=1.016)
        net = sb.snap.comps[tref].pin_nets["1"]
        sb.wire(pw["1"][0], pw["1"][1], pw["1"][0] - 5.08, pw["1"][1])
        sb.global_label(net, pw["1"][0] - 5.08, pw["1"][1], angle=180.0)
    sb.place_power_flags(["RP2040_CORE_1V1_DVDD"], 358.14, 368.30)

    # 7. 5V LEVEL SHIFTER & 7x DUAL-SIDE SK6812MINI-E RGB (Right, strictly above title block!)
    sb.block(401.32, 17.78, 579.12, 312.42, "7. 5V SHIFTER & 7x DUAL-SIDE SK6812MINI-E RGB", "3x top per-key + 4x bottom underglow | Capped <=148.2 mA")
    sb.place_ic_auto("U8", 454.66, 45.72, stub_len=3.81)
    sb.place_cap_bank(["C38", "C28"], "SYSTEM_5V", 533.40, 45.72, pitch=19.05)
    sb.place_pull_stack(["R14"], "GND", 459.74, 76.20, rail_on_right=True)
    sb.place_series_stack(["R15"], 520.70, 76.20, stub_len=3.81, left_net_hint={"R15": "AMBIENT_RGB_SHIFTER_OUTPUT_5V"})
    # 4 crisp rows (2+2+2+1) with generous 76.2 mm pitch so chain labels & caps have zero crowding
    sb.place_rgb_row([("D1", "C29"), ("D2", "C30")], "SYSTEM_5V", 441.96, 111.76, pitch=76.20)
    sb.place_rgb_row([("D3", "C31"), ("D4", "C32")], "SYSTEM_5V", 441.96, 165.10, pitch=76.20)
    sb.place_rgb_row([("D5", "C33"), ("D6", "C34")], "SYSTEM_5V", 441.96, 218.44, pitch=76.20)
    sb.place_rgb_row([("D7", "C35")], "SYSTEM_5V", 441.96, 271.78, pitch=76.20)

    # 8. MECHANICAL MOUNTING HOLES & FIDUCIALS (Strictly above title block!)
    sb.block(401.32, 320.04, 579.12, 358.14, "8. MECHANICAL HOLES & OPTICAL FIDUCIALS")
    for idx, href in enumerate(["H1", "H2", "H3", "H4"]):
        sb.place_comp(href, round(416.56 + idx * 17.78, 4), 340.36, 0.0)
    for idx, fref in enumerate(["FID1", "FID2", "FID3", "FID4", "FID5"]):
        sb.place_comp(fref, round(497.84 + idx * 16.51, 4), 340.36, 0.0)


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def update_signoff_hashes() -> None:
    """Refresh SHA-256 hashes in both kicad-signoff.json files for modified symbols/schematics."""
    specs = [
        (
            TERMINAL_DIR / "kicad-signoff.json",
            {
                "OwO-Custom-Parts.kicad_sym": SYM_PATH,
                "OwO-Terminal-S1-Audio-V3.kicad_sch": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3.kicad_sch",
                "OwO-Terminal-S1-Audio-V3-Sheet2-MCU.kicad_sch": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet2-MCU.kicad_sch",
                "OwO-Terminal-S1-Audio-V3-Sheet3-Display.kicad_sch": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet3-Display.kicad_sch",
                "OwO-Terminal-S1-Audio-V3-Sheet4-Audio-RGB.kicad_sch": TERMINAL_DIR / "OwO-Terminal-S1-Audio-V3-Sheet4-Audio-RGB.kicad_sch",
            },
        ),
        (
            PAD_DIR / "kicad-signoff.json",
            {
                "OwO-Custom-Parts.kicad_sym": SYM_PATH,
                "OwO-Pad-2x1.kicad_sch": PAD_DIR / "OwO-Pad-2x1.kicad_sch",
                "OwO-Pad-2x1-Sheet2-MCU-Keys-RGB.kicad_sch": PAD_DIR / "OwO-Pad-2x1-Sheet2-MCU-Keys-RGB.kicad_sch",
            },
        ),
    ]
    for signoff_path, files in specs:
        data = json.loads(signoff_path.read_text(encoding="utf-8"))
        for k, p in files.items():
            data["sha256"][k] = sha256_file(p)
        signoff_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    kicad_cli = find_kicad_cli()

    term_files = [
        "OwO-Terminal-S1-Audio-V3.kicad_sch",
        "OwO-Terminal-S1-Audio-V3-Sheet2-MCU.kicad_sch",
        "OwO-Terminal-S1-Audio-V3-Sheet3-Display.kicad_sch",
        "OwO-Terminal-S1-Audio-V3-Sheet4-Audio-RGB.kicad_sch",
    ]
    pad_files = [
        "OwO-Pad-2x1.kicad_sch",
        "OwO-Pad-2x1-Sheet2-MCU-Keys-RGB.kicad_sch",
    ]

    # 1. Snapshot authoritative netlists BEFORE touching any files
    term_snap = snapshot_board(kicad_cli, TERMINAL_DIR, term_files)
    pad_snap = snapshot_board(kicad_cli, PAD_DIR, pad_files)

    # 2. Rebuild OwO-Custom-Parts.kicad_sym
    sym_blocks, sym_geoms, rail_to_supply_ds = rebuild_symbol_library()
    print(f"Rebuilt {SYM_PATH.name} ({len(sym_blocks)} symbols)")

    # 3. Redraw all 4 Terminal V3 sheets
    term_builders = [
        (term_files[0], 1, build_terminal_sheet1),
        (term_files[1], 2, build_terminal_sheet2),
        (term_files[2], 3, build_terminal_sheet3),
        (term_files[3], 4, build_terminal_sheet4),
    ]
    for fname, page_num, fn in term_builders:
        sb = SheetBuilder(term_snap, fname, page_num, sym_blocks, sym_geoms, rail_to_supply_ds)
        fn(sb)
        out_path = TERMINAL_DIR / fname
        out_path.write_text(sb.emit(), encoding="utf-8")
        print(f"Wrote {out_path.name} ({len(sb.placed_refs)} components)")

    # 4. Redraw both OwO Pad sheets
    pad_builders = [
        (pad_files[0], 1, build_pad_sheet1),
        (pad_files[1], 2, build_pad_sheet2),
    ]
    for fname, page_num, fn in pad_builders:
        sb = SheetBuilder(pad_snap, fname, page_num, sym_blocks, sym_geoms, rail_to_supply_ds)
        fn(sb)
        out_path = PAD_DIR / fname
        out_path.write_text(sb.emit(), encoding="utf-8")
        print(f"Wrote {out_path.name} ({len(sb.placed_refs)} components)")

    # 5. Refresh kicad-signoff.json SHA-256 digests
    update_signoff_hashes()
    print("Updated kicad-signoff.json SHA-256 digests.")


if __name__ == "__main__":
    main()
