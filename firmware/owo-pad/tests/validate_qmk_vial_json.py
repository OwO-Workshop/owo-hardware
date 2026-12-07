#!/usr/bin/env python3
"""Schema, pinout, QMK/Vial single-source-of-truth, and build-graph validator for OwO Pad."""

from __future__ import annotations

import json
import os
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
EXPECTED_DEBOUNCE_MS = 5
EXPECTED_LAYER_COUNT = 4
EXPECTED_MACRO_COUNT = 16
QMK_RGB_MATRIX_MAX_X = 224
QMK_RGB_MATRIX_MAX_Y = 64
VIAL_UID_BYTE_LENGTH = 8
EXPECTED_USB_DISCONNECT_MS = 50
EXPECTED_REPO_URL = "https://github.com/OwO-Workshop/owo-hardware"
EXPECTED_USB_VID = "0x1209"
PID_CODES_RESERVED_PREFIXES = ("0", "1")
HEX_USB_ID_PATTERN = re.compile(r"^0x[0-9A-Fa-f]{4}$")

# Single-pass C lexer matching string literals, char literals, block comments, and line comments.
C_LEX_PATTERN = re.compile(
    r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*.*?\*/|//[^\n]*',
    flags=re.DOTALL,
)


def fail(message: str) -> None:
    print(f"VALIDATION FAIL: {message}", file=sys.stderr)
    sys.exit(1)


def read_text_file(path: Path) -> str:
    if not path.is_file():
        fail(f"missing required file: {path}")
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        fail(f"failed to read {path}: {exc}")


def load_json(path: Path) -> dict:
    raw_text = read_text_file(path)
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        fail(f"failed to parse JSON {path}: {exc}")
    if not isinstance(data, dict):
        fail(f"top-level JSON in {path} must be an object")
    return data


def strip_c_comments(source: str) -> str:
    def replace_token(match: re.Match[str]) -> str:
        token = match.group(0)
        if token.startswith(("//", "/*")):
            return ("\n" * token.count("\n")) + " "
        return token

    return C_LEX_PATTERN.sub(replace_token, source)


def mask_c_string_literals(source: str) -> str:
    """Replace contents of string/char literals with spaces so brace/call scans never match literals."""
    def mask_token(match: re.Match[str]) -> str:
        token = match.group(0)
        if token.startswith(('"', "'")):
            return token[0] + (" " * max(0, len(token) - 2)) + token[-1]
        return token

    return C_LEX_PATTERN.sub(mask_token, source)


def parse_make_var_tokens(makefile_text: str, var_name: str) -> list[str]:
    joined = re.sub(r"\\\r?\n", " ", makefile_text)
    tokens: list[str] = []
    pattern = re.compile(rf"^\s*{re.escape(var_name)}\s*(\+=|:=|=)\s*(.*)$", re.MULTILINE)
    for match in pattern.finditer(joined):
        operator = match.group(1)
        rhs = match.group(2).split("#", 1)[0]
        rhs_tokens = rhs.split()
        if operator in ("=", ":="):
            tokens = rhs_tokens
        else:
            tokens.extend(rhs_tokens)
    return tokens


def extract_c_functions(source: str) -> tuple[dict[str, str], dict[str, str]]:
    """Return (exported_funcs, static_funcs) mapping function_name -> body for top-level C definitions."""
    clean = mask_c_string_literals(strip_c_comments(source))
    exported_funcs: dict[str, str] = {}
    static_funcs: dict[str, str] = {}

    signature_pattern = re.compile(
        r"(?m)^\s*(?:(static)\s+)?(?:inline\s+)?(?!typedef\b|_Static_assert\b|#)"
        r"(?:(?:const|volatile|unsigned|signed|struct|enum|union)\s+)*"
        r"[a-zA-Z_][a-zA-Z0-9_]*[\s\*]+([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^;{}]*\)\s*\{"
    )

    cursor = 0
    while cursor < len(clean):
        match = signature_pattern.search(clean, cursor)
        if not match:
            break

        is_static = match.group(1) is not None
        func_name = match.group(2)
        brace_start = match.end() - 1
        depth = 0
        position = brace_start
        body: str | None = None

        while position < len(clean):
            char = clean[position]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    body = clean[brace_start + 1 : position]
                    cursor = position + 1
                    break
            position += 1

        if body is None:
            fail(f"unbalanced braces while parsing C function {func_name!r}")

        target_map = static_funcs if is_static else exported_funcs
        if func_name in target_map:
            fail(f"duplicate C function definition {func_name!r}")
        target_map[func_name] = body

    return exported_funcs, static_funcs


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

    kb_usb = kb.get("usb")
    if not isinstance(kb_usb, dict):
        fail(f"keyboard.json usb must be an object, got {type(kb_usb).__name__}")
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
    kb_config = strip_c_comments(read_text_file(kb_dir / "config.h"))
    vial_config = strip_c_comments(read_text_file(vial_dir / "config.h"))
    usb_header = strip_c_comments(read_text_file(root / "core" / "owo_pad_usb_source.h"))
    pins_header = strip_c_comments(read_text_file(root / "core" / "owo_pad_pins.h"))
    owo_pad_c = strip_c_comments(read_text_file(kb_dir / "owo_pad.c"))

    # Verify USB_SRC_DET pin and zero duplicate pins across all 5 assigned GPIOs.
    src_match = re.search(
        r"(?m)^\s*#\s*define\s+OWO_PAD_USB_SRC_DET_PIN\s+(GP\d+)\s*$", kb_config
    )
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
        match = re.search(
            rf"(?m)^\s*#\s*define\s+{macro_name}\s+(\d+)u\s*$", pins_header
        )
        if not match or int(match.group(1)) != expected_gpio:
            fail(
                f"core/owo_pad_pins.h {macro_name} drifted from keyboard.json/config.h "
                f"({expected_gpio})"
            )

    # Guard against macro redefinitions and duplicate data-driven QMK definitions.
    for forbidden in (
        "OWO_PAD_USB_HANDOFF_DEBOUNCE_MS",
        "OWO_PAD_USB_HANDOFF_DISCONNECT_MS",
        "OWO_PAD_USB_HANDOFF_COOLDOWN_MS",
        "DIRECT_PINS",
        "WS2812_DI_PIN",
        "RGB_MATRIX_MAXIMUM_BRIGHTNESS",
    ):
        if re.search(rf"(?m)^\s*#\s*define\s+{forbidden}\b", kb_config):
            fail(
                f"keyboards/owo_pad/config.h must not duplicate {forbidden} "
                "(defined in JSON or core/)"
            )

    if "led_config_t g_led_config" in owo_pad_c:
        fail("owo_pad.c must not redefine g_led_config (auto-generated from keyboard.json)")

    # Verify 50 ms soft disconnect constant in single source of truth core/owo_pad_usb_source.h.
    disc_match = re.search(
        r"(?m)^\s*#\s*define\s+OWO_PAD_USB_HANDOFF_DISCONNECT_MS\s+(\d+)u\s*$", usb_header
    )
    if not disc_match or int(disc_match.group(1)) != EXPECTED_USB_DISCONNECT_MS:
        fail(
            f"core/owo_pad_usb_source.h must define OWO_PAD_USB_HANDOFF_DISCONNECT_MS "
            f"{EXPECTED_USB_DISCONNECT_MS}u"
        )

    # Verify 8-byte non-zero Vial UID and unlock combo (Key 0 + Key 2).
    uid_match = re.search(
        r"(?m)^\s*#\s*define\s+VIAL_KEYBOARD_UID\s+\{([^}]+)\}\s*$", vial_config
    )
    if not uid_match:
        fail("keymaps/vial/config.h missing VIAL_KEYBOARD_UID")
    uid_bytes = [token.strip() for token in uid_match.group(1).split(",") if token.strip()]
    if len(uid_bytes) != VIAL_UID_BYTE_LENGTH:
        fail(
            f"VIAL_KEYBOARD_UID must have exactly {VIAL_UID_BYTE_LENGTH} bytes, "
            f"got {len(uid_bytes)}"
        )
    parsed_bytes = []
    for token in uid_bytes:
        try:
            value = int(token, 16)
        except ValueError:
            fail(f"VIAL_KEYBOARD_UID byte {token!r} is not valid hex")
        if not (0 <= value <= 0xFF):
            fail(f"VIAL_KEYBOARD_UID byte {token!r} out of 0x00..0xFF range")
        parsed_bytes.append(value)
    if all(byte == 0 for byte in parsed_bytes):
        fail("VIAL_KEYBOARD_UID must not be all zeros")

    if not re.search(
        r"(?m)^\s*#\s*define\s+VIAL_UNLOCK_COMBO_ROWS\s+\{\s*0\s*,\s*0\s*\}\s*$", vial_config
    ):
        fail("keymaps/vial/config.h missing VIAL_UNLOCK_COMBO_ROWS { 0, 0 }")
    if not re.search(
        r"(?m)^\s*#\s*define\s+VIAL_UNLOCK_COMBO_COLS\s+\{\s*0\s*,\s*2\s*\}\s*$", vial_config
    ):
        fail("keymaps/vial/config.h missing VIAL_UNLOCK_COMBO_COLS { 0, 2 }")


def validate_build_graph_and_live_qmk_wiring(
    root: Path, kb_dir: Path, vial_dir: Path
) -> None:
    core_dir = root / "core"
    core_c_files = sorted(path.name for path in core_dir.glob("*.c"))
    if not core_c_files:
        fail("firmware/owo-pad/core/ must contain at least one .c module")

    rules_mk_text = read_text_file(kb_dir / "rules.mk")

    # Guard against GNU Make '?=' deferring MAKEFILE_LIST evaluation past downstream QMK includes.
    if re.search(r"(?m)^\s*OWO_PAD_CORE_DIR\s*\?=", rules_mk_text):
        fail(
            "keyboards/owo_pad/rules.mk must use immediate expansion (ifndef + :=) for "
            "OWO_PAD_CORE_DIR instead of '?=' so MAKEFILE_LIST resolves cleanly in QMK"
        )
    if not re.search(r"(?m)^\s*OWO_PAD_CORE_DIR\s*:=", rules_mk_text):
        fail("keyboards/owo_pad/rules.mk must assign OWO_PAD_CORE_DIR with ':='")

    rules_mk_srcs = parse_make_var_tokens(rules_mk_text, "SRC")
    if len(rules_mk_srcs) != len(set(rules_mk_srcs)):
        fail(f"keyboards/owo_pad/rules.mk lists duplicate SRC entries: {rules_mk_srcs}")

    missing_from_qmk = [name for name in core_c_files if name not in rules_mk_srcs]
    if missing_from_qmk:
        fail(
            f"core/*.c files missing from keyboards/owo_pad/rules.mk SRC += : "
            f"{missing_from_qmk}"
        )

    for src_name in rules_mk_srcs:
        if not ((core_dir / src_name).is_file() or (kb_dir / src_name).is_file()):
            fail(f"keyboards/owo_pad/rules.mk references missing source file: {src_name}")

    makefile_text = read_text_file(root / "Makefile")
    host_core_tokens = parse_make_var_tokens(makefile_text, "CORE_SRCS")
    for token in host_core_tokens:
        resolved = root / token
        if not resolved.is_file() or resolved.parent != core_dir:
            fail(f"Makefile CORE_SRCS entry {token!r} must resolve to an existing file in core/")
    host_core_srcs = sorted(Path(token).name for token in host_core_tokens)
    if host_core_srcs != core_c_files:
        fail(f"Makefile CORE_SRCS {host_core_srcs} does not match core/*.c {core_c_files}")

    qmk_sources = "\n".join(
        mask_c_string_literals(strip_c_comments(read_text_file(path)))
        for path in (kb_dir / "owo_pad.c", vial_dir / "keymap.c")
    )

    module_exports: dict[str, dict[str, str]] = {}
    all_exports: dict[str, str] = {}
    all_module_bodies: dict[str, dict[str, str]] = {}
    for c_name in core_c_files:
        exported_funcs, static_funcs = extract_c_functions(read_text_file(core_dir / c_name))
        if not exported_funcs:
            fail(f"core/{c_name} exports zero non-static C functions")
        for func_name in exported_funcs:
            if func_name in all_exports:
                fail(f"duplicate exported symbol {func_name!r} across core/*.c")
        module_exports[c_name] = exported_funcs
        all_exports.update(exported_funcs)
        combined_bodies = dict(static_funcs)
        combined_bodies.update(exported_funcs)
        all_module_bodies[c_name] = combined_bodies

    directly_called: set[str] = set()
    for c_name, exported_funcs in module_exports.items():
        called_in_module = {
            func_name
            for func_name in exported_funcs
            if re.search(rf"\b{re.escape(func_name)}\s*\(", qmk_sources)
        }
        if not called_in_module:
            fail(
                f"core/{c_name} is never invoked by keyboards/owo_pad/owo_pad.c or keymap.c "
                f"(exported: {sorted(exported_funcs)})"
            )
        directly_called.update(called_in_module)

    # Transitive reachability across exported and static helpers ensures zero dead exported functions.
    reachable_exports = set(directly_called)
    visited_nodes: set[tuple[str, str]] = set()
    work_queue: list[tuple[str, str]] = []
    for c_name, exported_funcs in module_exports.items():
        for func_name in exported_funcs:
            if func_name in directly_called:
                node = (c_name, func_name)
                visited_nodes.add(node)
                work_queue.append(node)

    while work_queue:
        current_module, current_func = work_queue.pop()
        body = all_module_bodies[current_module].get(current_func, "")

        # Intra-module calls (including static helpers).
        for local_candidate in all_module_bodies[current_module]:
            local_node = (current_module, local_candidate)
            if local_node not in visited_nodes and re.search(
                rf"\b{re.escape(local_candidate)}\s*\(", body
            ):
                visited_nodes.add(local_node)
                work_queue.append(local_node)
                if local_candidate in module_exports[current_module]:
                    reachable_exports.add(local_candidate)

        # Cross-module calls to exported functions.
        for other_module, other_exports in module_exports.items():
            for exported_candidate in other_exports:
                other_node = (other_module, exported_candidate)
                if other_node not in visited_nodes and re.search(
                    rf"\b{re.escape(exported_candidate)}\s*\(", body
                ):
                    visited_nodes.add(other_node)
                    work_queue.append(other_node)
                    reachable_exports.add(exported_candidate)

    dead_exports = sorted(set(all_exports) - reachable_exports)
    if dead_exports:
        fail(
            f"dead exported functions in core/*.c unreachable from QMK entrypoints: "
            f"{dead_exports}"
        )


def validate_real_keymap_and_config_sync(
    root: Path, kb_dir: Path, vial_dir: Path, kb: dict
) -> None:
    if kb.get("debounce") != EXPECTED_DEBOUNCE_MS:
        fail(
            f"keyboard.json debounce must be {EXPECTED_DEBOUNCE_MS}, got {kb.get('debounce')!r}"
        )

    kb_config = strip_c_comments(read_text_file(kb_dir / "config.h"))
    for macro, expected in (
        ("DYNAMIC_KEYMAP_LAYER_COUNT", EXPECTED_LAYER_COUNT),
        ("DYNAMIC_KEYMAP_MACRO_COUNT", EXPECTED_MACRO_COUNT),
    ):
        match = re.search(rf"(?m)^\s*#\s*define\s+{macro}\s+(\d+)\s*$", kb_config)
        if not match or int(match.group(1)) != expected:
            fail(f"keyboards/owo_pad/config.h must define {macro} {expected}")

    rgb_header = strip_c_comments(read_text_file(root / "core" / "owo_pad_rgb_budget.h"))
    max_val_match = re.search(
        r"(?m)^\s*#\s*define\s+OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS\s+(\d+)u\s*$", rgb_header
    )
    if not max_val_match or int(max_val_match.group(1)) != kb["rgb_matrix"]["max_brightness"]:
        fail(
            "core/owo_pad_rgb_budget.h OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS drifted from "
            "keyboard.json rgb_matrix.max_brightness"
        )

    # Full keymap syntax and keycode values are compiled and asserted in owo_pad_qmk_integration_tests;
    # also guard against extra undeclared layers beyond DYNAMIC_KEYMAP_LAYER_COUNT.
    keymap_c = strip_c_comments(read_text_file(vial_dir / "keymap.c"))
    layout_count = len(re.findall(r"\bLAYOUT_1x3\s*\(", keymap_c))
    if layout_count != EXPECTED_LAYER_COUNT:
        fail(
            f"keymaps/vial/keymap.c must define exactly {EXPECTED_LAYER_COUNT} LAYOUT_1x3 layers, "
            f"found {layout_count}"
        )


def validate_usb_ids(kb: dict) -> None:
    if kb.get("url") != EXPECTED_REPO_URL:
        fail(f"keyboard.json url must be {EXPECTED_REPO_URL!r}, got {kb.get('url')!r}")

    kb_usb = kb.get("usb")
    if not isinstance(kb_usb, dict):
        fail(f"keyboard.json usb must be an object, got {type(kb_usb).__name__}")
    vid = kb_usb.get("vid")
    pid = kb_usb.get("pid")
    if vid != EXPECTED_USB_VID:
        fail(f"keyboard.json usb.vid must be {EXPECTED_USB_VID!r}, got {vid!r}")
    if not isinstance(pid, str) or not HEX_USB_ID_PATTERN.match(pid):
        fail(f"keyboard.json usb.pid must match 0xXXXX hex format, got {pid!r}")

    if os.environ.get("OWO_PAD_REQUIRE_OFFICIAL_PID") == "1":
        pid_upper = pid[2:].upper()
        if pid_upper.startswith(PID_CODES_RESERVED_PREFIXES):
            fail(
                f"keyboard.json usb.pid {pid!r} is in reserved pid.codes 0xxx/1xxx range; "
                "assign an official merged pid.codes PID (2xxx..Fxxx)"
            )


def validate_vial_qmk_packaging(root: Path, kb_dir: Path, kb: dict) -> None:
    # Modern vial-kb/vial-qmk errors if info.json coexists with keyboard.json in the same dir;
    # legacy vial-qmk trees require info.json, handled by scripts/build_vial_qmk.sh staging.
    sibling_info = kb_dir / "info.json"
    if sibling_info.exists():
        fail(
            "keyboards/owo_pad/info.json must not coexist with keyboard.json "
            "(vial-qmk _validate_build_target rejects sibling info.json); "
            "scripts/build_vial_qmk.sh generates info.json when targeting legacy vial-qmk trees"
        )

    required_info_compat_keys = (
        "keyboard_name",
        "manufacturer",
        "maintainer",
        "processor",
        "bootloader",
        "usb",
        "matrix_pins",
        "ws2812",
        "rgb_matrix",
        "layouts",
    )
    missing_keys = [key for key in required_info_compat_keys if key not in kb]
    if missing_keys:
        fail(f"keyboard.json missing keys required for vial-qmk info.json compatibility: {missing_keys}")

    build_script = root / "scripts" / "build_vial_qmk.sh"
    if not build_script.is_file():
        fail(f"missing reproducible vial-qmk build script: {build_script}")
    if not os.access(build_script, os.X_OK):
        fail(f"reproducible vial-qmk build script must be executable: {build_script}")

    script_text = read_text_file(build_script)
    for required_token in ("info.json", "keyboard.json", "OWO_PAD_CORE_DIR", "owo_pad"):
        if required_token not in script_text:
            fail(f"scripts/build_vial_qmk.sh missing expected token {required_token!r}")


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    kb_dir = root / "keyboards" / "owo_pad"
    vial_dir = kb_dir / "keymaps" / "vial"

    kb = validate_keyboard_json(kb_dir)
    validate_vial_json(vial_dir, kb)
    validate_usb_ids(kb)
    validate_headers_and_single_source_of_truth(root, kb_dir, vial_dir, kb)
    validate_build_graph_and_live_qmk_wiring(root, kb_dir, vial_dir)
    validate_real_keymap_and_config_sync(root, kb_dir, vial_dir, kb)
    validate_vial_qmk_packaging(root, kb_dir, kb)

    print(
        "OwO Pad QMK/Vial JSON, keymap, header, packaging & build-graph validation: PASS "
        "(3 keys, 7 LEDs, 5 unique pins, 100% live core/*.c QMK wiring, valid Vial UID, vial-qmk packaging)"
    )


if __name__ == "__main__":
    main()
