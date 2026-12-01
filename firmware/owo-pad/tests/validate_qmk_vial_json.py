#!/usr/bin/env python3
"""Schema, pinout, and QMK/Vial single-source-of-truth validator for OwO Pad."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

EXPECTED_DIRECT_PINS = [["GP2", "GP3", "GP4"]]
EXPECTED_WS2812_PIN = "GP16"
EXPECTED_USB_SRC_DET_PIN = "GP29"
EXPECTED_LED_COUNT = 7
EXPECTED_PER_KEY_COUNT = 3
LED_FLAG_UNDERGLOW = 2
LED_FLAG_KEYLIGHT = 4
MAX_SAFE_QMK_BRIGHTNESS = 85
QMK_RGB_MATRIX_MAX_X = 224
QMK_RGB_MATRIX_MAX_Y = 64
VIAL_UID_BYTE_LENGTH = 8
EXPECTED_USB_DISCONNECT_MS = 50


def fail(message: str) -> None:
    print(f"VALIDATION FAIL: {message}", file=sys.stderr)
    sys.exit(1)


def load_json(path: Path) -> dict:
    if not path.is_file():
        fail(f"missing required file: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"failed to parse JSON {path}: {exc}")
    if not isinstance(data, dict):
        fail(f"top-level JSON in {path} must be an object")
    return data


def validate_keyboard_json(kb_dir: Path) -> dict:
    kb = load_json(kb_dir / "keyboard.json")

    if kb.get("processor") != "RP2040":
        fail(f"keyboard.json processor must be RP2040, got {kb.get('processor')!r}")
    if kb.get("bootloader") != "rp2040":
        fail(f"keyboard.json bootloader must be rp2040, got {kb.get('bootloader')!r}")

    direct_pins = kb.get("matrix_pins", {}).get("direct")
    if direct_pins != EXPECTED_DIRECT_PINS:
        fail(f"matrix_pins.direct must be {EXPECTED_DIRECT_PINS}, got {direct_pins!r}")

    ws2812_pin = kb.get("ws2812", {}).get("pin")
    if ws2812_pin != EXPECTED_WS2812_PIN:
        fail(f"ws2812.pin must be {EXPECTED_WS2812_PIN}, got {ws2812_pin!r}")

    layouts = kb.get("layouts", {})
    layout_1x3 = layouts.get("LAYOUT_1x3", {}).get("layout")
    if not isinstance(layout_1x3, list) or len(layout_1x3) != EXPECTED_PER_KEY_COUNT:
        fail("layouts.LAYOUT_1x3.layout must have exactly 3 keys")
    matrices = [entry.get("matrix") for entry in layout_1x3]
    if matrices != [[0, 0], [0, 1], [0, 2]]:
        fail(f"LAYOUT_1x3 matrices must be [[0,0],[0,1],[0,2]], got {matrices!r}")

    rgb = kb.get("rgb_matrix", {})
    rgb_layout = rgb.get("layout")
    if not isinstance(rgb_layout, list) or len(rgb_layout) != EXPECTED_LED_COUNT:
        fail(f"rgb_matrix.layout must define exactly {EXPECTED_LED_COUNT} LEDs")

    max_brightness = rgb.get("max_brightness")
    if not isinstance(max_brightness, int) or not (1 <= max_brightness <= MAX_SAFE_QMK_BRIGHTNESS):
        fail(
            f"rgb_matrix.max_brightness must be in [1, {MAX_SAFE_QMK_BRIGHTNESS}] "
            f"(enforcing <=148.2 mA), got {max_brightness!r}"
        )

    for idx, led in enumerate(rgb_layout):
        x = led.get("x")
        y = led.get("y")
        flags = led.get("flags")
        if not isinstance(x, int) or not (0 <= x <= QMK_RGB_MATRIX_MAX_X):
            fail(f"LED {idx} x coordinate out of QMK 0..{QMK_RGB_MATRIX_MAX_X} range: {x!r}")
        if not isinstance(y, int) or not (0 <= y <= QMK_RGB_MATRIX_MAX_Y):
            fail(f"LED {idx} y coordinate out of QMK 0..{QMK_RGB_MATRIX_MAX_Y} range: {y!r}")
        if idx < EXPECTED_PER_KEY_COUNT:
            if flags != LED_FLAG_KEYLIGHT:
                fail(f"per-key LED {idx} must have flags={LED_FLAG_KEYLIGHT}, got {flags!r}")
            if led.get("matrix") != [0, idx]:
                fail(f"per-key LED {idx} must map to matrix [0, {idx}], got {led.get('matrix')!r}")
        else:
            if flags != LED_FLAG_UNDERGLOW:
                fail(f"underglow LED {idx} must have flags={LED_FLAG_UNDERGLOW}, got {flags!r}")
            if "matrix" in led:
                fail(f"underglow LED {idx} must not bind a key matrix coordinate")

    return kb


def validate_vial_json(vial_dir: Path, kb: dict) -> None:
    vial = load_json(vial_dir / "vial.json")

    if vial.get("name") != "OwO Pad":
        fail(f"vial.json name must be 'OwO Pad', got {vial.get('name')!r}")
    if vial.get("lighting") != "vialrgb":
        fail(f"vial.json lighting must be 'vialrgb', got {vial.get('lighting')!r}")

    kb_usb = kb.get("usb", {})
    if vial.get("vendorId") != kb_usb.get("vid") or vial.get("productId") != kb_usb.get("pid"):
        fail("vial.json vendorId/productId must match keyboard.json usb.vid/usb.pid")

    if vial.get("matrix") != {"rows": 1, "cols": 3}:
        fail(f"vial.json matrix must be {{rows: 1, cols: 3}}, got {vial.get('matrix')!r}")

    keymap = vial.get("layouts", {}).get("keymap")
    if not isinstance(keymap, list) or len(keymap) != 1 or keymap[0] != ["0,0", "0,1", "0,2"]:
        fail(f"vial.json layouts.keymap must be [['0,0', '0,1', '0,2']], got {keymap!r}")


def validate_headers_and_single_source_of_truth(
    root: Path, kb_dir: Path, vial_dir: Path, kb: dict
) -> None:
    kb_config = (kb_dir / "config.h").read_text(encoding="utf-8")
    vial_config = (vial_dir / "config.h").read_text(encoding="utf-8")
    usb_header = (root / "core" / "owo_pad_usb_source.h").read_text(encoding="utf-8")
    pins_header = (root / "core" / "owo_pad_pins.h").read_text(encoding="utf-8")
    owo_pad_c = (kb_dir / "owo_pad.c").read_text(encoding="utf-8")

    # Verify USB_SRC_DET pin and zero duplicate pins across all 5 assigned GPIOs.
    src_match = re.search(r"#define\s+OWO_PAD_USB_SRC_DET_PIN\s+(GP\d+)", kb_config)
    if not src_match or src_match.group(1) != EXPECTED_USB_SRC_DET_PIN:
        fail(f"config.h must define OWO_PAD_USB_SRC_DET_PIN {EXPECTED_USB_SRC_DET_PIN}")

    all_pins = kb["matrix_pins"]["direct"][0] + [kb["ws2812"]["pin"], src_match.group(1)]
    if len(set(all_pins)) != len(all_pins):
        fail(f"duplicate RP2040 GPIO detected across keyboard config: {all_pins}")

    # Cross-check C core/owo_pad_pins.h matches keyboard.json + config.h 1:1 (RULE-027).
    expected_c_pins = {
        "OWO_PAD_PIN_KEY_LEFT_GPIO": int(kb["matrix_pins"]["direct"][0][0][2:]),
        "OWO_PAD_PIN_KEY_MIDDLE_GPIO": int(kb["matrix_pins"]["direct"][0][1][2:]),
        "OWO_PAD_PIN_KEY_RIGHT_GPIO": int(kb["matrix_pins"]["direct"][0][2][2:]),
        "OWO_PAD_PIN_RGB_DATA_GPIO": int(kb["ws2812"]["pin"][2:]),
        "OWO_PAD_PIN_USB_SOURCE_DETECT_GPIO": int(src_match.group(1)[2:]),
    }
    for macro_name, expected_gpio in expected_c_pins.items():
        match = re.search(rf"#define\s+{macro_name}\s+(\d+)u", pins_header)
        if not match or int(match.group(1)) != expected_gpio:
            fail(f"core/owo_pad_pins.h {macro_name} drifted from keyboard.json/config.h ({expected_gpio})")

    # Guard against macro redefinitions and duplicate data-driven QMK definitions.
    for forbidden in (
        "OWO_PAD_USB_HANDOFF_DEBOUNCE_MS",
        "OWO_PAD_USB_HANDOFF_DISCONNECT_MS",
        "OWO_PAD_USB_HANDOFF_COOLDOWN_MS",
        "DIRECT_PINS",
        "WS2812_DI_PIN",
        "RGB_MATRIX_MAXIMUM_BRIGHTNESS",
    ):
        if re.search(rf"#define\s+{forbidden}\b", kb_config):
            fail(f"keyboards/owo_pad/config.h must not duplicate {forbidden} (defined in JSON or core/)")

    if "g_led_config" in owo_pad_c and "led_config_t g_led_config" in owo_pad_c:
        fail("owo_pad.c must not redefine g_led_config (auto-generated from keyboard.json)")

    # Verify 50 ms soft disconnect constant in single source of truth core/owo_pad_usb_source.h.
    disc_match = re.search(r"#define\s+OWO_PAD_USB_HANDOFF_DISCONNECT_MS\s+(\d+)u", usb_header)
    if not disc_match or int(disc_match.group(1)) != EXPECTED_USB_DISCONNECT_MS:
        fail(
            f"core/owo_pad_usb_source.h must define OWO_PAD_USB_HANDOFF_DISCONNECT_MS "
            f"{EXPECTED_USB_DISCONNECT_MS}u"
        )

    # Verify 8-byte non-zero Vial UID and unlock combo (Key 0 + Key 2).
    uid_match = re.search(r"#define\s+VIAL_KEYBOARD_UID\s+\{([^}]+)\}", vial_config)
    if not uid_match:
        fail("keymaps/vial/config.h missing VIAL_KEYBOARD_UID")
    uid_bytes = [tok.strip() for tok in uid_match.group(1).split(",") if tok.strip()]
    if len(uid_bytes) != VIAL_UID_BYTE_LENGTH:
        fail(f"VIAL_KEYBOARD_UID must have exactly {VIAL_UID_BYTE_LENGTH} bytes, got {len(uid_bytes)}")
    parsed_bytes = []
    for tok in uid_bytes:
        try:
            val = int(tok, 16)
        except ValueError:
            fail(f"VIAL_KEYBOARD_UID byte {tok!r} is not valid hex")
        if not (0 <= val <= 0xFF):
            fail(f"VIAL_KEYBOARD_UID byte {tok!r} out of 0x00..0xFF range")
        parsed_bytes.append(val)
    if all(b == 0 for b in parsed_bytes):
        fail("VIAL_KEYBOARD_UID must not be all zeros")

    if not re.search(r"#define\s+VIAL_UNLOCK_COMBO_ROWS\s+\{\s*0\s*,\s*0\s*\}", vial_config):
        fail("keymaps/vial/config.h missing VIAL_UNLOCK_COMBO_ROWS { 0, 0 }")
    if not re.search(r"#define\s+VIAL_UNLOCK_COMBO_COLS\s+\{\s*0\s*,\s*2\s*\}", vial_config):
        fail("keymaps/vial/config.h missing VIAL_UNLOCK_COMBO_COLS { 0, 2 }")


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    kb_dir = root / "keyboards" / "owo_pad"
    vial_dir = kb_dir / "keymaps" / "vial"

    kb = validate_keyboard_json(kb_dir)
    validate_vial_json(vial_dir, kb)
    validate_headers_and_single_source_of_truth(root, kb_dir, vial_dir, kb)

    print("OwO Pad QMK/Vial JSON & header validation: PASS (3 keys, 7 LEDs, 5 unique pins, valid Vial UID)")


if __name__ == "__main__":
    main()
