"""Automated verification suite for OwO-Custom-Parts project-dedicated KiCad 10 library (ADR-0014).

Validates the native KiCad 10 library (OwO-Custom-Parts.kicad_sym + OwO-Custom-Parts.pretty +
OwO-Custom-Parts.3dshapes), ADR-0011 MPN coverage across OwO Terminal S1-Audio (V3) and 2x1 OwO Pad,
datasheet pin/pad counts, zero generic library prefixes, PCBWay turnkey BOM attributes, passive R/C/L
consolidation bounds, geometric pad non-overlap, window-pane thermal paste ratios, milling cutouts,
courtyard containment, and critical 27-component datasheet audit locks.
"""

from __future__ import annotations

import math
import pathlib
import unittest
from typing import Any


LIBRARIES_DIR = pathlib.Path(__file__).resolve().parent
SYM_PATH = LIBRARIES_DIR / "OwO-Custom-Parts.kicad_sym"
PRETTY_DIR = LIBRARIES_DIR / "OwO-Custom-Parts.pretty"
SHAPES_DIR = LIBRARIES_DIR / "OwO-Custom-Parts.3dshapes"
LEGACY_LBR_PATH = LIBRARIES_DIR / "OwO-Custom-Parts.lbr"
LEGACY_FLBR_PATH = LIBRARIES_DIR / "OwO-Custom-Parts.flbr"
PASSIVE_DOC_PATH = LIBRARIES_DIR / "passive-bom-consolidation.md"
VERIFICATION_DOC_PATH = LIBRARIES_DIR / "library-verification-table.md"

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

REQUIRED_ACTIVE_AND_CONNECTOR_SPECS: dict[str, dict[str, Any]] = {
    "ESP32_S3_WROOM_1_N16R8_MCU": {
        "mpn": "ESP32-S3-WROOM-1-N16R8",
        "symbol_pins": 49,
        "smd_pads": 49,
        "pth_pads": 0,
        "npth_holes": 0,
        "has_thermal_paste_windowpane": True,
        "requires_rf_keepout": True,
    },
    "MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB": {
        "mpn": "USB2514B-AEZC-TR",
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
        "mpn": "W25Q16JVSSIQ TR",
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
        "symbol_pins": 16,
        "smd_pads": 12,
        "pth_pads": 4,
        "npth_holes": 2,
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
        "mpn": "SM02B-GHS-TB(LF)(SN)",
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
    "LITTELFUSE_SMF5_0A_5V_VBUS_TVS": {
        "mpn": "SMF5.0A",
        "symbol_pins": 2,
        "smd_pads": 2,
        "pth_pads": 0,
        "npth_holes": 0,
    },
    "NEXPERIA_PESD5V0S1BA_ESD_DIODE": {
        "mpn": "PESD5V0S1BA,115",
        "symbol_pins": 2,
        "smd_pads": 2,
        "pth_pads": 0,
        "npth_holes": 0,
    },
}

REQUIRED_MECHANICAL_AND_TEST_DEVICES = (
    "BENCH_RECOVERY_TEST_PAD_DNP",
    "MOUNTING_HOLE_M2_5_NPTH",
    "MOUNTING_HOLE_M2_5_PTH_GND",
    "MOUNTING_HOLE_M2_0_NPTH",
    "MOUNTING_HOLE_M2_0_PTH_GND",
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


def _parse_sexpr(text: str) -> list[Any]:
    """Parse a KiCad S-expression document into nested Python lists."""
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


def _find_children(node: list[Any], tag: str) -> list[list[Any]]:
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == tag]


def _find_child(node: list[Any], tag: str) -> list[Any] | None:
    for c in node[1:]:
        if isinstance(c, list) and c and c[0] == tag:
            return c
    return None


def load_symbols() -> dict[str, dict[str, Any]]:
    """Parse OwO-Custom-Parts.kicad_sym into indexed symbol dictionaries."""
    if not SYM_PATH.is_file():
        raise AssertionError(f"KiCad 10 symbol library not found: {SYM_PATH}")
    root = _parse_sexpr(SYM_PATH.read_text(encoding="utf-8"))
    if root[0] != "kicad_symbol_lib":
        raise AssertionError(f"Expected kicad_symbol_lib root, got {root[0]!r}")

    symbols: dict[str, dict[str, Any]] = {}
    for sym in _find_children(root, "symbol"):
        name = str(sym[1])
        if name in symbols:
            raise AssertionError(f"Duplicate symbol in {SYM_PATH.name}: {name}")
        props: dict[str, str] = {}
        for p in _find_children(sym, "property"):
            props[str(p[1])] = str(p[2])
        pins: list[dict[str, str]] = []
        for sub in _find_children(sym, "symbol"):
            for pin in _find_children(sub, "pin"):
                p_name = _find_child(pin, "name")
                p_num = _find_child(pin, "number")
                pins.append(
                    {
                        "type": str(pin[1]),
                        "style": str(pin[2]),
                        "name": str(p_name[1]) if p_name else "",
                        "number": str(p_num[1]) if p_num else "",
                    }
                )
        fp_raw = props.get("Footprint", "")
        fp_name = fp_raw.split(":", 1)[1] if ":" in fp_raw else fp_raw
        symbols[name] = {
            "name": name,
            "props": props,
            "footprint": fp_name,
            "footprint_raw": fp_raw,
            "pins": pins,
        }
    return symbols


def load_footprints() -> dict[str, dict[str, Any]]:
    """Parse all *.kicad_mod files in OwO-Custom-Parts.pretty/."""
    if not PRETTY_DIR.is_dir():
        raise AssertionError(f"KiCad 10 footprint library not found: {PRETTY_DIR}")
    footprints: dict[str, dict[str, Any]] = {}
    for mod_path in sorted(PRETTY_DIR.glob("*.kicad_mod")):
        root = _parse_sexpr(mod_path.read_text(encoding="utf-8"))
        if root[0] != "footprint":
            raise AssertionError(f"Expected footprint root in {mod_path.name}, got {root[0]!r}")
        name = mod_path.stem
        descr_node = _find_child(root, "descr")
        descr = str(descr_node[1]) if descr_node and len(descr_node) > 1 else ""

        smds: list[dict[str, Any]] = []
        pths: list[dict[str, Any]] = []
        npths: list[dict[str, Any]] = []
        for pad in _find_children(root, "pad"):
            pad_num = str(pad[1])
            pad_kind = str(pad[2])
            pad_shape = str(pad[3])
            at = _find_child(pad, "at")
            size = _find_child(pad, "size")
            layers_node = _find_child(pad, "layers")
            drill_node = _find_child(pad, "drill")
            x = float(at[1]) if at else 0.0
            y = float(at[2]) if at else 0.0
            rot = float(at[3]) if at and len(at) > 3 else 0.0
            dx = float(size[1]) if size else 0.0
            dy = float(size[2]) if size else 0.0
            layers = [str(x) for x in layers_node[1:]] if layers_node else []
            drill = 0.0
            if drill_node:
                if len(drill_node) >= 3 and str(drill_node[1]) == "oval":
                    drill = float(drill_node[2])
                elif len(drill_node) >= 2:
                    drill = float(drill_node[1])
            rec = {
                "name": pad_num,
                "kind": pad_kind,
                "shape": pad_shape,
                "x": x,
                "y": y,
                "rot": rot,
                "dx": dx,
                "dy": dy,
                "layers": layers,
                "drill": drill,
            }
            if pad_kind == "smd":
                smds.append(rec)
            elif pad_kind == "thru_hole":
                pths.append(rec)
            elif pad_kind == "np_thru_hole":
                npths.append(rec)

        rects: list[dict[str, Any]] = []
        for r in _find_children(root, "fp_rect"):
            st = _find_child(r, "start")
            en = _find_child(r, "end")
            ly = _find_child(r, "layer")
            if st and en and ly:
                x1, y1 = float(st[1]), float(st[2])
                x2, y2 = float(en[1]), float(en[2])
                rects.append(
                    {
                        "x1": min(x1, x2),
                        "y1": min(y1, y2),
                        "x2": max(x1, x2),
                        "y2": max(y1, y2),
                        "layer": str(ly[1]),
                    }
                )
        for poly in _find_children(root, "fp_poly"):
            pts_node = _find_child(poly, "pts")
            ly = _find_child(poly, "layer")
            if pts_node and ly:
                pts = [(float(pt[1]), float(pt[2])) for pt in _find_children(pts_node, "xy")]
                if pts:
                    rects.append(
                        {
                            "x1": min(x for x, _ in pts),
                            "y1": min(y for _, y in pts),
                            "x2": max(x for x, _ in pts),
                            "y2": max(y for _, y in pts),
                            "layer": str(ly[1]),
                        }
                    )

        lines: list[dict[str, Any]] = []
        for ln in _find_children(root, "fp_line"):
            st = _find_child(ln, "start")
            en = _find_child(ln, "end")
            ly = _find_child(ln, "layer")
            stroke = _find_child(ln, "stroke")
            w_node = _find_child(stroke, "width") if stroke else None
            if st and en and ly:
                lines.append(
                    {
                        "x1": float(st[1]),
                        "y1": float(st[2]),
                        "x2": float(en[1]),
                        "y2": float(en[2]),
                        "layer": str(ly[1]),
                        "width": float(w_node[1]) if w_node else 0.0,
                    }
                )

        circles: list[dict[str, Any]] = []
        for ci in _find_children(root, "fp_circle"):
            ct = _find_child(ci, "center")
            en = _find_child(ci, "end")
            ly = _find_child(ci, "layer")
            stroke = _find_child(ci, "stroke")
            w_node = _find_child(stroke, "width") if stroke else None
            if ct and en and ly:
                cx, cy = float(ct[1]), float(ct[2])
                ex, ey = float(en[1]), float(en[2])
                circles.append(
                    {
                        "x": cx,
                        "y": cy,
                        "radius": math.hypot(ex - cx, ey - cy),
                        "layer": str(ly[1]),
                        "width": float(w_node[1]) if w_node else 0.0,
                    }
                )

        zones: list[dict[str, Any]] = []
        for z in _find_children(root, "zone"):
            ly = _find_child(z, "layer")
            lys = _find_child(z, "layers")
            z_layers = [str(ly[1])] if ly else ([str(v) for v in lys[1:]] if lys else [])
            poly = _find_child(z, "polygon")
            pts_node = _find_child(poly, "pts") if poly else None
            pts = [
                (float(pt[1]), float(pt[2]))
                for pt in (_find_children(pts_node, "xy") if pts_node else [])
            ]
            zones.append(
                {
                    "layers": z_layers,
                    "is_keepout": _find_child(z, "keepout") is not None,
                    "pts": pts,
                }
            )

        footprints[name] = {
            "name": name,
            "descr": descr,
            "smds": smds,
            "pths": pths,
            "npths": npths,
            "rects": rects,
            "lines": lines,
            "circles": circles,
            "zones": zones,
        }
    return footprints


def pad_bbox(pad: dict[str, Any]) -> tuple[float, float, float, float]:
    dx, dy = pad["dx"], pad["dy"]
    rot = abs(pad["rot"]) % 180.0
    if abs(rot - 90.0) < 1.0:
        dx, dy = dy, dx
    return (pad["x"] - dx / 2.0, pad["y"] - dy / 2.0, pad["x"] + dx / 2.0, pad["y"] + dy / 2.0)


def rects_overlap(
    a: tuple[float, float, float, float],
    b: tuple[float, float, float, float],
    eps: float = 1e-4,
) -> bool:
    return (a[0] < b[2] - eps) and (a[2] > b[0] + eps) and (a[1] < b[3] - eps) and (a[3] > b[1] + eps)


def get_courtyard_x_extent(fp: dict[str, Any]) -> float:
    xs = [abs(ln[k]) for ln in fp["lines"] if ln["layer"] == "F.CrtYd" for k in ("x1", "x2")]
    return max(xs)


def get_pad_to_pin_map(sym: dict[str, Any]) -> dict[str, str]:
    return {p["number"]: p["name"] for p in sym["pins"]}


class TestOwOCustomPartsLibrary(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.symbols = load_symbols()
        cls.footprints = load_footprints()

    def test_zero_generic_or_community_prefixes(self) -> None:
        all_names = list(self.footprints) + list(self.symbols)
        self.assertGreater(len(all_names), 0)
        for name in all_names:
            upper = name.upper()
            for forbidden in FORBIDDEN_GENERIC_PREFIXES:
                self.assertFalse(
                    upper.startswith(forbidden),
                    f"Forbidden generic/community prefix '{forbidden}' found in '{name}'",
                )

    def test_verbose_plain_english_names(self) -> None:
        for sym_name in self.symbols:
            self.assertGreaterEqual(len(sym_name), 8, f"Symbol name too short/cryptic: {sym_name}")
            self.assertRegex(sym_name, r"^[A-Z0-9_]+$", f"Non-canonical symbol name: {sym_name}")

    def test_all_required_active_and_connector_devices_present_and_verified(self) -> None:
        for sym_name, spec in REQUIRED_ACTIVE_AND_CONNECTOR_SPECS.items():
            with self.subTest(symbol=sym_name):
                self.assertIn(sym_name, self.symbols, f"Missing required symbol: {sym_name}")
                sym = self.symbols[sym_name]
                props = sym["props"]

                for required_attr in REQUIRED_BOM_ATTRIBUTES:
                    self.assertIn(required_attr, props, f"{sym_name} missing BOM attribute {required_attr}")
                    self.assertTrue(props[required_attr].strip(), f"{sym_name} empty BOM attribute {required_attr}")
                self.assertEqual(props["MPN"], spec["mpn"], f"{sym_name} MPN mismatch")
                self.assertEqual(len(sym["pins"]), spec["symbol_pins"], f"{sym_name} symbol pin count mismatch")

                fp_name = sym["footprint"]
                self.assertIn(fp_name, self.footprints, f"{sym_name} missing footprint {fp_name}")
                fp = self.footprints[fp_name]
                self.assertEqual(len(fp["smds"]), spec["smd_pads"], f"{sym_name} SMD pad count mismatch")
                self.assertEqual(len(fp["pths"]), spec["pth_pads"], f"{sym_name} PTH pad count mismatch")
                self.assertEqual(len(fp["npths"]), spec["npth_holes"], f"{sym_name} NPTH hole count mismatch")

                if spec.get("has_thermal_paste_windowpane"):
                    paste_rects = [r for r in fp["rects"] if r["layer"] == "F.Paste"]
                    self.assertGreaterEqual(
                        len(paste_rects),
                        2,
                        f"{sym_name} thermal pad must have segmented window-pane F.Paste rectangles",
                    )

                if spec.get("requires_milling_layer"):
                    cut_lines = [ln for ln in fp["lines"] if ln["layer"] == "Edge.Cuts"]
                    self.assertGreaterEqual(len(cut_lines), 4, f"{sym_name} missing Edge.Cuts cutout outline")

                if spec.get("requires_gang_stop_mask"):
                    mask_rects = [r for r in fp["rects"] if r["layer"] == "F.Mask"]
                    self.assertGreaterEqual(len(mask_rects), 2, f"{sym_name} missing gang-opened F.Mask")

                if spec.get("requires_custom_cream"):
                    paste_rects = [r for r in fp["rects"] if r["layer"] == "F.Paste"]
                    self.assertGreaterEqual(len(paste_rects), 45, f"{sym_name} missing custom 0.10mm-stencil F.Paste")

                if spec.get("requires_rf_keepout"):
                    keepout_zones = [z for z in fp["zones"] if z["is_keepout"]]
                    self.assertGreaterEqual(len(keepout_zones), 1, f"{sym_name} missing RF copper keepout zone")

                if "min_pad_center_span_mm" in spec:
                    xs = [s["x"] for s in fp["smds"]]
                    span = max(xs) - min(xs)
                    self.assertGreaterEqual(
                        span,
                        float(spec["min_pad_center_span_mm"]),
                        f"{sym_name} SOP-8 pad span {span:.2f} mm is too narrow for 208-mil package",
                    )

    def test_critical_datasheet_pinout_locks(self) -> None:
        # 1. TI TPS2553DBVR (SOT-23-6 DBV): 1=IN, 2=GND, 3=EN, 4=FAULT#, 5=ILIM, 6=OUT
        tps_pins = get_pad_to_pin_map(self.symbols["TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH"])
        self.assertEqual(tps_pins["1"], "IN")
        self.assertEqual(tps_pins["2"], "GND")
        self.assertEqual(tps_pins["3"], "EN")
        self.assertEqual(tps_pins["4"], "FAULT#")
        self.assertEqual(tps_pins["5"], "ILIM")
        self.assertEqual(tps_pins["6"], "OUT")

        # 2. Opsco SK6812MINI-E: 1=VDD, 2=DOUT, 3=GND (chamfer), 4=DIN
        led_pins = get_pad_to_pin_map(self.symbols["OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED"])
        self.assertEqual(led_pins["1"], "VDD")
        self.assertEqual(led_pins["2"], "DOUT")
        self.assertEqual(led_pins["3"], "GND")
        self.assertEqual(led_pins["4"], "DIN")

        # 3. ESP32-S3-WROOM-1-N16R8: GPIO35-37 strictly NC + V3 audio GPIOs match owo_pins.h
        esp_sym = self.symbols["ESP32_S3_WROOM_1_N16R8_MCU"]
        esp_pins = get_pad_to_pin_map(esp_sym)
        esp_types = {p["number"]: p["type"] for p in esp_sym["pins"]}
        for pad_num, gpio in (("28", "35"), ("29", "36"), ("30", "37")):
            self.assertIn("NC", esp_pins[pad_num])
            self.assertIn(gpio, esp_pins[pad_num])
            self.assertEqual(esp_types[pad_num], "no_connect")
        self.assertEqual(esp_pins["6"], "GPIO6")
        self.assertEqual(esp_pins["7"], "GPIO7")
        self.assertEqual(esp_pins["8"], "GPIO15")
        self.assertEqual(esp_pins["9"], "GPIO16")
        self.assertEqual(esp_pins["31"], "GPIO38")

        # 4. ADR-0012 + #192: 5-pin Mill-Max 829/399 safety-reordered pinout (1=5V, 2=GND, 3=D-, 4=D+, 5=ID)
        for pogo_sym in ("MILL_MAX_829_5PIN_SPRING_POGO_HEADER", "MILL_MAX_399_5PIN_FLAT_POGO_TARGET"):
            pogo_pins = get_pad_to_pin_map(self.symbols[pogo_sym])
            self.assertEqual(pogo_pins["1"], "5V_VBUS", f"{pogo_sym} pin 1 must be 5V_VBUS")
            self.assertEqual(pogo_pins["2"], "GND", f"{pogo_sym} pin 2 must be GND (separating 5V from D-)")
            self.assertEqual(pogo_pins["3"], "USB_D-", f"{pogo_sym} pin 3 must be USB_D-")
            self.assertEqual(pogo_pins["4"], "USB_D+", f"{pogo_sym} pin 4 must be USB_D+")
            self.assertEqual(pogo_pins["5"], "DOCK_ID", f"{pogo_sym} pin 5 must be DOCK_ID")

        mm399_props = self.symbols["MILL_MAX_399_5PIN_FLAT_POGO_TARGET"]["props"]
        self.assertEqual(mm399_props["MPN"], "399-10-105-10-008000")
        self.assertNotIn("009000", mm399_props["MPN"])
        for sym_name in self.symbols:
            self.assertNotIn("DRV5032", sym_name, "ADR-0012 removed TI DRV5032FADBZR Hall sensor")
            self.assertNotIn("829_4PIN", sym_name, "ADR-0012 replaced 4-pin pogo with 5-pin")
            self.assertNotIn("399_4PIN", sym_name, "ADR-0012 replaced 4-pin target with 5-pin")

        # 5. Hirose FH35C explicitly flags #22 Pin-1 dry-fit verification gate
        fh35c_props = self.symbols["HIROSE_FH35C_45PIN_DISPLAY_ZIF"]["props"]
        self.assertIn("#22", fh35c_props.get("VERIFICATION_GATE", ""))

        # 6. TI TPS2116DRLR SOT-583 strictly has NO thermal pad (8 pads only, none named EP/PAD/9)
        tps2116_fp = self.footprints[self.symbols["TI_TPS2116_PRIORITY_POWER_MULTIPLEXER"]["footprint"]]
        tps2116_pads = {s["name"] for s in tps2116_fp["smds"]}
        self.assertEqual(tps2116_pads, {"1", "2", "3", "4", "5", "6", "7", "8"})

        # 7. Silicon Labs CP2102N is QFN-24 (4x4 mm), NOT QFN-28
        cp_fp = self.footprints[self.symbols["SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE"]["footprint"]]
        cp_xs = [abs(s["x"]) for s in cp_fp["smds"]]
        self.assertLess(max(cp_xs), 2.3, "CP2102N footprint exceeds 4x4 mm QFN-24 envelope (looks like QFN-28)")

        # 8. Microchip USB2514B Pin 30 = USBDM_UP (D-), Pin 31 = USBDP_UP (D+) per DS00001692E p.9 & 11
        hub_pins = get_pad_to_pin_map(self.symbols["MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB"])
        self.assertEqual(hub_pins["30"], "USBDM_UP")
        self.assertEqual(hub_pins["31"], "USBDP_UP")

        # 9. TPS562201 SW pin electrical type is 'output' for clean ERC on passive inductor L1
        buck_sym = self.symbols["TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR"]
        sw_pin = next(p for p in buck_sym["pins"] if p["name"] == "SW")
        self.assertEqual(sw_pin["type"], "output")

    def test_mechanical_test_pads_fiducials_and_supplies_present(self) -> None:
        for name in REQUIRED_MECHANICAL_AND_TEST_DEVICES:
            self.assertIn(name, self.symbols, f"Missing mechanical/test symbol: {name}")
        for supply_name in REQUIRED_SUPPLY_DEVICESETS:
            self.assertIn(supply_name, self.symbols, f"Missing supply symbol: {supply_name}")
        # Optical fiducial & mounting holes MUST carry copper keepout zones
        fid_fp = self.footprints["OPTICAL_FIDUCIAL_ENIG_1P0MM"]
        self.assertTrue(any(z["is_keepout"] for z in fid_fp["zones"]), "Fiducial missing copper keepout zone")
        for mh_fp_name in ("MOUNTING_HOLE_M2_5_NPTH_2P7MM", "MOUNTING_HOLE_M2_0_NPTH_2P2MM"):
            mh_fp = self.footprints[mh_fp_name]
            keepout_layers = {ly for z in mh_fp["zones"] if z["is_keepout"] for ly in z["layers"]}
            self.assertTrue(
                {"F.Cu", "B.Cu"}.issubset(keepout_layers) or "*.Cu" in keepout_layers,
                f"{mh_fp_name} missing F.Cu/B.Cu copper keepout zones",
            )

    def test_consolidated_passive_bom_completeness_and_sku_bounds(self) -> None:
        resistor_syms = [n for n in self.symbols if n.startswith("RESISTOR_0603_")]
        capacitor_syms = [n for n in self.symbols if n.startswith("CAPACITOR_")]
        inductor_syms = [n for n in self.symbols if "INDUCTOR" in n]

        self.assertLessEqual(len(resistor_syms), 15, f"Too many resistor SKUs ({len(resistor_syms)} > 15): {resistor_syms}")
        self.assertLessEqual(len(capacitor_syms), 9, f"Too many capacitor SKUs ({len(capacitor_syms)} > 9): {capacitor_syms}")
        self.assertEqual(len(inductor_syms), 1, f"Expected exactly 1 power inductor SKU, got: {inductor_syms}")
        for cap_name in capacitor_syms:
            self.assertNotIn("18PF", cap_name, "Erroneous 18 pF crystal load cap must be replaced by 27 pF / 15 pF")

        for pool, values, kind in (
            (resistor_syms, REQUIRED_PASSIVE_RESISTOR_VALUES, "0603 resistor"),
            (capacitor_syms, REQUIRED_PASSIVE_CAPACITOR_VALUES, "MLCC capacitor"),
        ):
            for val in values:
                matches = [n for n in pool if n.endswith(f"_{val}")]
                self.assertEqual(len(matches), 1, f"Missing consolidated {kind} for {val}")
                props = self.symbols[matches[0]]["props"]
                for req in REQUIRED_BOM_ATTRIBUTES:
                    self.assertTrue(props.get(req, "").strip(), f"{matches[0]} missing {req}")

    def test_symbol_to_footprint_pin_mapping_and_unique_pads(self) -> None:
        for fp_name, fp in self.footprints.items():
            copper_names = [p["name"] for p in fp["smds"] + fp["pths"]]
            self.assertEqual(len(copper_names), len(set(copper_names)), f"Duplicate pad name in footprint {fp_name}")

        for sym_name, sym in self.symbols.items():
            fp_name = sym["footprint"]
            if not fp_name:
                continue
            with self.subTest(symbol=sym_name):
                self.assertTrue(
                    sym["footprint_raw"].startswith("OwO-Custom-Parts:"),
                    f"{sym_name} uses non-project footprint {sym['footprint_raw']}",
                )
                self.assertIn(fp_name, self.footprints, f"{sym_name} references unknown footprint {fp_name}")
                fp = self.footprints[fp_name]
                fp_pads = {p["name"] for p in fp["smds"] + fp["pths"]}
                sym_pin_nums = [p["number"] for p in sym["pins"]]
                self.assertEqual(len(sym_pin_nums), len(set(sym_pin_nums)), f"Duplicate pin number in {sym_name}")
                for num in sym_pin_nums:
                    self.assertIn(num, fp_pads, f"{sym_name} pin {num} missing from footprint {fp_name}")

    def test_zero_overlapping_copper_pads_in_any_package(self) -> None:
        for fp_name, fp in self.footprints.items():
            with self.subTest(footprint=fp_name):
                pths = [(p["name"], pad_bbox(p)) for p in fp["pths"]]
                top_smds = [(s["name"], pad_bbox(s)) for s in fp["smds"] if "F.Cu" in s["layers"]]
                bot_smds = [(s["name"], pad_bbox(s)) for s in fp["smds"] if "B.Cu" in s["layers"]]

                for layer_name, smd_list in (("F.Cu", top_smds), ("B.Cu", bot_smds)):
                    combined = smd_list + pths
                    for i in range(len(combined)):
                        for j in range(i + 1, len(combined)):
                            name_a, ra = combined[i]
                            name_b, rb = combined[j]
                            self.assertFalse(
                                rects_overlap(ra, rb),
                                f"Footprint {fp_name} {layer_name} has overlapping copper pads {name_a} and {name_b}: {ra} vs {rb}",
                            )

                # Zero degenerate zero-length lines on Edge.Cuts in ANY footprint
                for ln in fp["lines"]:
                    if ln["layer"] == "Edge.Cuts":
                        seg_len = math.hypot(ln["x2"] - ln["x1"], ln["y2"] - ln["y1"])
                        self.assertGreater(seg_len, 1e-4, f"Footprint {fp_name} has zero-length Edge.Cuts line")

    def test_silkscreen_dfm_line_widths(self) -> None:
        """Enforce PCBWay matte-black LPI silkscreen DFM: >=0.15 mm line width."""
        for fp_name, fp in self.footprints.items():
            with self.subTest(footprint=fp_name):
                for elem in fp["lines"] + fp["circles"]:
                    if elem["layer"] not in ("F.SilkS", "B.SilkS"):
                        continue
                    self.assertGreaterEqual(
                        elem["width"],
                        0.15 - 1e-4,
                        f"{fp_name} silkscreen width {elem['width']} < 0.15 mm",
                    )

    def test_27_component_datasheet_audit_regression_locks(self) -> None:
        """Explicit regression tests locking every single bug caught in the 27-subagent datasheet audit."""
        # Audit #1: ESP32-S3-WROOM-1-N16R8 (KiCad Y = -EAGLE Y: Pin 1 @ Y=-5.26, Pin 14/27 @ Y=+11.25)
        esp_fp = self.footprints["ESP32_S3_WROOM_1_MODULE_41PIN"]
        esp_smds = {s["name"]: s for s in esp_fp["smds"]}
        self.assertAlmostEqual(esp_smds["1"]["y"], -5.26, places=3)
        self.assertAlmostEqual(esp_smds["14"]["y"], 11.25, places=3)
        self.assertAlmostEqual(esp_smds["27"]["y"], 11.25, places=3)
        self.assertAlmostEqual(esp_smds["40"]["y"], -5.26, places=3)
        esp_keepouts = [z for z in esp_fp["zones"] if z["is_keepout"]]
        self.assertGreaterEqual(len(esp_keepouts), 1)
        self.assertTrue(any(max(y for _, y in z["pts"]) <= -6.74 for z in esp_keepouts if z["pts"]))

        # Audit #2: USB2514B-AEZC (GD/GE = 4.60..4.70 mm, pads 0.28x0.90 @ ±2.75..±2.80)
        hub_fp = self.footprints["QFN36_6X6MM_0P50MM_EPAD3P7"]
        hub_smds = {s["name"]: s for s in hub_fp["smds"]}
        self.assertAlmostEqual(abs(hub_smds["1"]["x"]), 2.75, places=3)
        self.assertAlmostEqual(hub_smds["1"]["dx"], 0.90, places=3)
        self.assertAlmostEqual(hub_smds["1"]["dy"], 0.28, places=3)
        gd_inner_span = 2.0 * (abs(hub_smds["1"]["x"]) - hub_smds["1"]["dx"] / 2.0)
        self.assertGreaterEqual(gd_inner_span, 4.59)
        self.assertLessEqual(gd_inner_span, 4.71)

        # Audit #3: CP2102N-A02-GQFN24R (Pin 15=SUSPENDb, Pin 17=SUSPEND, 0.30x0.80 after #100 dam fix, 2.55 EPAD, 4x paste, no C135541)
        cp_sym = self.symbols["SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE"]
        cp_pins = get_pad_to_pin_map(cp_sym)
        self.assertEqual(cp_pins["15"], "SUSPENDb")
        self.assertEqual(cp_pins["17"], "SUSPEND")
        self.assertNotIn("C135541", cp_sym["props"]["SUPPLIER_PN"])
        self.assertIn("silabs-cp2102n.pdf", cp_sym["props"]["Datasheet"])
        cp_fp = self.footprints[cp_sym["footprint"]]
        cp_smds = {s["name"]: s for s in cp_fp["smds"]}
        self.assertAlmostEqual(cp_smds["1"]["dx"], 0.80, places=3)
        self.assertAlmostEqual(cp_smds["1"]["dy"], 0.27, places=3)
        self.assertAlmostEqual(cp_smds["25"]["dx"], 2.55, places=3)
        self.assertAlmostEqual(cp_smds["25"]["dy"], 2.55, places=3)
        cp_paste = [r for r in cp_fp["rects"] if r["layer"] == "F.Paste"]
        self.assertEqual(len(cp_paste), 4)

        # Audit #4: MAX98357AETE+T (EPAD 1.10x1.10 mm, all F.Paste strictly inside ±0.55 mm)
        amp_sym = self.symbols["ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER"]
        amp_fp = self.footprints[amp_sym["footprint"]]
        amp_smds = {s["name"]: s for s in amp_fp["smds"]}
        self.assertAlmostEqual(amp_smds["17"]["dx"], 1.10, places=3)
        self.assertAlmostEqual(amp_smds["17"]["dy"], 1.10, places=3)
        amp_paste = [r for r in amp_fp["rects"] if r["layer"] == "F.Paste"]
        self.assertEqual(len(amp_paste), 4)
        for r in amp_paste:
            self.assertGreaterEqual(r["x1"], -0.55)
            self.assertLessEqual(r["x2"], 0.55)
            self.assertGreaterEqual(r["y1"], -0.55)
            self.assertLessEqual(r["y2"], 0.55)

        # Audit #5: TPS7A2033PDBVR (TI DBV0005A x=±1.30, 1.10x0.60, courtyard > ±1.85, primary SBVS338H)
        sot5_fp = self.footprints["SOT23_5_0P95MM_PITCH"]
        sot5_smds = {s["name"]: s for s in sot5_fp["smds"]}
        self.assertAlmostEqual(sot5_smds["1"]["x"], -1.30, places=3)
        self.assertAlmostEqual(sot5_smds["5"]["x"], 1.30, places=3)
        self.assertAlmostEqual(sot5_smds["1"]["dx"], 1.10, places=3)
        self.assertAlmostEqual(sot5_smds["1"]["dy"], 0.60, places=3)
        self.assertGreater(get_courtyard_x_extent(sot5_fp), 1.85)
        ldo_props = self.symbols["TI_TPS7A2033_LOW_NOISE_3V3_LDO"]["props"]
        self.assertIn("tps7a20.pdf", ldo_props["Datasheet"])

        # Audit #6: Hirose FH35C-45S-0.3SHW(50) (2.15 inner gap, 3.60 outer span, 2.40 paste gap, tabs 46/47 @ ±7.30)
        fh_fp = self.footprints["HIROSE_FH35C_45PIN_0P3MM_STAGGERED"]
        fh_smds = {s["name"]: s for s in fh_fp["smds"]}
        odd_r = pad_bbox(fh_smds["1"])
        even_r = pad_bbox(fh_smds["2"])
        self.assertAlmostEqual(even_r[1] - odd_r[3], 2.150, places=3)
        self.assertAlmostEqual(even_r[3] - odd_r[1], 3.600, places=3)
        self.assertAlmostEqual(fh_smds["46"]["x"], -7.30, places=3)
        self.assertAlmostEqual(fh_smds["46"]["y"], -1.125, places=3)
        self.assertAlmostEqual(fh_smds["46"]["dx"], 0.40, places=3)
        self.assertAlmostEqual(fh_smds["46"]["dy"], 0.95, places=3)
        self.assertNotIn("F.Paste", fh_smds["46"]["layers"])
        fh_paste = [r for r in fh_fp["rects"] if r["layer"] == "F.Paste"]
        self.assertEqual(len(fh_paste), 47)

        # Audit #7: GCT USB4105-GF-A (SMDs y=-4.755, SHIELD_3/4 y=-4.18, NPTH y=-3.68, PCB_EDGE y=+2.60)
        usbc_fp = self.footprints["GCT_USB4105_GF_A_USBC_16PIN"]
        for s in usbc_fp["smds"]:
            self.assertAlmostEqual(s["y"], -4.755, places=3)
        usbc_pths = {p["name"]: p for p in usbc_fp["pths"]}
        self.assertAlmostEqual(usbc_pths["SHIELD_3"]["y"], -4.18, places=3)
        self.assertAlmostEqual(usbc_pths["SHIELD_4"]["y"], -4.18, places=3)
        usbc_holes = sorted((h["x"], h["y"], h["drill"]) for h in usbc_fp["npths"])
        self.assertEqual(usbc_holes, [(-2.89, -3.68, 0.65), (2.89, -3.68, 0.65)])
        self.assertIn("3.31 mm", usbc_fp["descr"])

        # Audit #8: Mill-Max 829-22-005-20-001101 (2x NPTH alignment holes @ ±5.08,+3.76; drill >= 0.84; Z_pogo=10.17)
        mm829_fp = self.footprints["MILL_MAX_829_5PIN_RA_POGO_THT"]
        for p in mm829_fp["pths"]:
            self.assertGreaterEqual(p["drill"], 0.84)
        mm829_holes = sorted((h["x"], h["y"], h["drill"]) for h in mm829_fp["npths"])
        self.assertEqual(len(mm829_holes), 2)
        self.assertAlmostEqual(mm829_holes[0][0], -5.08, places=3)
        self.assertAlmostEqual(mm829_holes[0][1], 3.76, places=3)
        self.assertGreaterEqual(mm829_holes[0][2], 1.45)
        self.assertAlmostEqual(mm829_holes[1][0], 5.08, places=3)
        self.assertAlmostEqual(mm829_holes[1][1], 3.76, places=3)
        self.assertGreaterEqual(mm829_holes[1][2], 1.45)
        self.assertIn("10.17 mm", mm829_fp["descr"])

        # Audit #9: Mill-Max 399-10-105-10-008000 (drill 0.66..0.70, Z_pogo=10.17, fixed URL)
        mm399_fp = self.footprints["MILL_MAX_399_5PIN_RA_TARGET_THT"]
        for p in mm399_fp["pths"]:
            self.assertGreaterEqual(p["drill"], 0.65)
            self.assertLessEqual(p["drill"], 0.70)
        self.assertIn("10.17 mm", mm399_fp["descr"])
        mm399_props = self.symbols["MILL_MAX_399_5PIN_FLAT_POGO_TARGET"]["props"]
        self.assertIn("mill-max-399-10-105-10-008000.pdf", mm399_props["Datasheet"])

        # Audit #10: Opsco SK6812MINI-E (1=TR, 2=BR, 3=BL chamfer, 4=TL in EAGLE -> inverted Y in KiCad; 3.60x3.20 cutout)
        led_fp = self.footprints["SK6812MINI_E_REVERSE_MOUNT_CUTOUT"]
        led_smds = {s["name"]: s for s in led_fp["smds"]}
        self.assertGreater(led_smds["1"]["x"], 0)
        self.assertLess(led_smds["1"]["y"], 0)
        self.assertGreater(led_smds["2"]["x"], 0)
        self.assertGreater(led_smds["2"]["y"], 0)
        self.assertLess(led_smds["3"]["x"], 0)
        self.assertGreater(led_smds["3"]["y"], 0)
        self.assertLess(led_smds["4"]["x"], 0)
        self.assertLess(led_smds["4"]["y"], 0)
        cut_xs = [abs(ln[k]) for ln in led_fp["lines"] if ln["layer"] == "Edge.Cuts" for k in ("x1", "x2")]
        cut_ys = [abs(ln[k]) for ln in led_fp["lines"] if ln["layer"] == "Edge.Cuts" for k in ("y1", "y2")]
        self.assertAlmostEqual(max(cut_xs), 1.80, places=3)
        self.assertAlmostEqual(max(cut_ys), 1.60, places=3)
        inner_pad_x = min(min(abs(pad_bbox(s)[0]), abs(pad_bbox(s)[2])) for s in led_smds.values())
        self.assertGreaterEqual(inner_pad_x - max(cut_xs), 0.30 - 1e-4)

        # Audit #12: TDK SPM4020T-3R3M-LR unified dual-source pads (1.65 mm TDK inner gap, 5.20 mm Bourns outer span)
        ind_fp = self.footprints["INDUCTOR_SMD_4441_SPM4020T"]
        ind_smds = {s["name"]: pad_bbox(s) for s in ind_fp["smds"]}
        self.assertAlmostEqual(ind_smds["2"][0] - ind_smds["1"][2], 1.650, places=3)
        self.assertAlmostEqual(ind_smds["2"][2] - ind_smds["1"][0], 5.200, places=3)
        ind_props = self.symbols["TDK_SPM4020T_3R3M_POWER_INDUCTOR"]["props"]
        self.assertIn("spm4020-lr", ind_props["Datasheet"])

        # Audit #13: Kailh CPG151101S11 (B.Cu bottom SMD @ -7.36/+6.09, Ø3.00 mm boss holes)
        kailh_fp = self.footprints["KAILH_CPG151101S11_MX_5PIN_HOTSWAP"]
        kailh_smds = {s["name"]: s for s in kailh_fp["smds"]}
        self.assertIn("B.Cu", kailh_smds["1"]["layers"])
        self.assertIn("B.Cu", kailh_smds["2"]["layers"])
        self.assertAlmostEqual(kailh_smds["1"]["x"], -7.36, places=3)
        self.assertAlmostEqual(kailh_smds["2"]["x"], 6.09, places=3)
        boss_holes = [h for h in kailh_fp["npths"] if h["y"] < -1.0]
        self.assertEqual(len(boss_holes), 2)
        for bh in boss_holes:
            self.assertAlmostEqual(bh["drill"], 3.00, places=3)

        # Audit #11b: ABM8-272-T3 explicit -R50 alternate + Pin-1 silk dot
        xtal12_props = self.symbols["ABRACON_ABM8_12MHZ_CRYSTAL"]["props"]
        self.assertIn("ABM8-12.000MHZ-10-R50-D1X-T", xtal12_props["ALTERNATE_MPN"])
        xtal_fp = self.footprints["CRYSTAL_SMD_3225_4PAD_ABM8"]
        xtal_dots = [c for c in xtal_fp["circles"] if c["layer"] == "F.SilkS"]
        self.assertEqual(len(xtal_dots), 1)
        self.assertAlmostEqual(xtal_dots[0]["x"], -2.20, places=3)
        self.assertAlmostEqual(xtal_dots[0]["y"], 1.65, places=3)

        # Audit #14 + #191: Pad QSPI Flash standardized on Winbond W25Q16JVSSIQ (2 MB, C131025) w/ GD25Q16ESIGR (2 MB, C2922792) 2nd source
        gd_props = self.symbols["GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH"]["props"]
        self.assertNotIn("C726386", gd_props["SUPPLIER_PN"])
        self.assertIn("C131025", gd_props["SUPPLIER_PN"])
        self.assertIn("C2922792", gd_props["ALTERNATE_MPN"])
        self.assertIn("gigadevice-gd25q16e.pdf", gd_props["Datasheet"])
        sop8_fp = self.footprints["SOP8_208MIL_WIDE_1P27MM_PITCH"]
        self.assertGreaterEqual(get_courtyard_x_extent(sop8_fp), 4.60)

    def test_every_package_courtyard_contains_all_copper_pads(self) -> None:
        """Verify every footprint courtyard (F.CrtYd / B.CrtYd) encloses all copper pads on its side."""
        for fp_name, fp in self.footprints.items():
            with self.subTest(footprint=fp_name):
                for copper_layer, cy_layer in (("F.Cu", "F.CrtYd"), ("B.Cu", "B.CrtYd")):
                    smds = [s for s in fp["smds"] if copper_layer in s["layers"]]
                    pths = fp["pths"] if copper_layer == "F.Cu" else []
                    if not smds and not pths:
                        continue
                    cy_lines = [ln for ln in fp["lines"] if ln["layer"] == cy_layer]
                    cy_circles = [c for c in fp["circles"] if c["layer"] == cy_layer]
                    self.assertTrue(
                        cy_lines or cy_circles,
                        f"Footprint {fp_name} has copper on {copper_layer} but no courtyard on {cy_layer}",
                    )
                    if cy_lines:
                        xs = [ln[k] for ln in cy_lines for k in ("x1", "x2")]
                        ys = [ln[k] for ln in cy_lines for k in ("y1", "y2")]
                        cy_x1, cy_x2, cy_y1, cy_y2 = min(xs), max(xs), min(ys), max(ys)
                    else:
                        cx, cy, r = cy_circles[0]["x"], cy_circles[0]["y"], cy_circles[0]["radius"]
                        cy_x1, cy_x2, cy_y1, cy_y2 = cx - r, cx + r, cy - r, cy + r

                    for label, rect in [(f"SMD {s['name']}", pad_bbox(s)) for s in smds] + [
                        (f"PTH {p['name']}", pad_bbox(p)) for p in pths
                    ]:
                        rx1, ry1, rx2, ry2 = rect
                        self.assertGreaterEqual(rx1, cy_x1 - 1e-4, f"{fp_name} {label} x1={rx1} outside courtyard {cy_x1}")
                        self.assertLessEqual(rx2, cy_x2 + 1e-4, f"{fp_name} {label} x2={rx2} outside courtyard {cy_x2}")
                        self.assertGreaterEqual(ry1, cy_y1 - 1e-4, f"{fp_name} {label} y1={ry1} outside courtyard {cy_y1}")
                        self.assertLessEqual(ry2, cy_y2 + 1e-4, f"{fp_name} {label} y2={ry2} outside courtyard {cy_y2}")

    def test_companion_verification_docs_exist_and_cover_library(self) -> None:
        self.assertTrue(PASSIVE_DOC_PATH.exists(), f"Missing {PASSIVE_DOC_PATH}")
        self.assertTrue(VERIFICATION_DOC_PATH.exists(), f"Missing {VERIFICATION_DOC_PATH}")
        ver_text = VERIFICATION_DOC_PATH.read_text(encoding="utf-8")
        passive_text = PASSIVE_DOC_PATH.read_text(encoding="utf-8")
        for sym_name, spec in REQUIRED_ACTIVE_AND_CONNECTOR_SPECS.items():
            self.assertIn(sym_name, ver_text, f"{sym_name} missing from library-verification-table.md")
            self.assertIn(str(spec["mpn"]), ver_text, f"{spec['mpn']} missing from library-verification-table.md")
        for val in REQUIRED_PASSIVE_RESISTOR_VALUES:
            sym_name = f"RESISTOR_0603_{val}"
            mpn = self.symbols[sym_name]["props"]["MPN"]
            self.assertIn(sym_name, passive_text, f"{sym_name} missing from passive-bom-consolidation.md")
            self.assertIn(mpn, passive_text, f"{mpn} missing from passive-bom-consolidation.md")
        for val in REQUIRED_PASSIVE_CAPACITOR_VALUES:
            sym_name = f"CAPACITOR_{val}"
            mpn = self.symbols[sym_name]["props"]["MPN"]
            self.assertIn(sym_name, passive_text, f"{sym_name} missing from passive-bom-consolidation.md")
            self.assertIn(mpn, passive_text, f"{mpn} missing from passive-bom-consolidation.md")

    def test_native_kicad10_library_present_and_legacy_eagle_decommissioned(self) -> None:
        self.assertFalse(
            LEGACY_FLBR_PATH.exists(),
            f"Legacy Autodesk library archive must be decommissioned (ADR-0014): {LEGACY_FLBR_PATH}",
        )
        self.assertFalse(
            LEGACY_LBR_PATH.exists(),
            f"Legacy EAGLE library XML must be decommissioned (ADR-0014): {LEGACY_LBR_PATH}",
        )
        self.assertTrue(SYM_PATH.is_file(), f"Missing native KiCad 10 symbol library: {SYM_PATH}")
        self.assertTrue(PRETTY_DIR.is_dir(), f"Missing native KiCad 10 footprint library: {PRETTY_DIR}")
        self.assertTrue(SHAPES_DIR.is_dir(), f"Missing native KiCad 10 3D shapes directory: {SHAPES_DIR}")
        self.assertEqual(len(self.footprints), 32, "Expected 32 native KiCad 10 footprints")
        self.assertGreaterEqual(len(self.symbols), 69, "Expected >= 69 native KiCad 10 symbols")


if __name__ == "__main__":
    unittest.main()
