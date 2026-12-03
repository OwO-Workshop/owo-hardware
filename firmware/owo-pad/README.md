# OwO Pad RP2040 QMK / Vial Firmware

Open-source `RP2040` QMK + Vial WebHID firmware and host-compiled C11 core test suite for the locked **`2×1` Smooth-Top OwO Pad** (`78.0 × 40.0 × 20.0 mm`, `72.0 × 34.5 mm` 4-layer ENIG PCB at `Z = 7.30–8.90 mm`, per [`ADR-0011`](../../docs/adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md)).

## Architecture

- **`core/`** — Pure C11 modules with zero QMK/ChibiOS dependencies (100% compiled directly into `keyboards/owo_pad/rules.mk` and verified under host ASan/UBSan + QMK integration tests):
  - `owo_pad_error.h` — Permanent numeric domain error codes (`PROG-069`).
  - `owo_pad_pins.h` — Locked `RP2040` pinout (`GP2`/`GP3`/`GP4`, `GP16`, `GP29`) with compile-time `_Static_assert` and runtime validation, included by `owo_pad.c` and cross-checked against `keyboard.json` and `config.h` by `validate_qmk_vial_json.py`.
  - `owo_pad_rgb_budget.c/.h` — Exact integer tenths-of-mA (`100 µA`) current estimator and hard `≤ 148.2 mA` (`1482` tenths mA) limiter invoked directly by `owo_pad.c` (`enforce_safe_rgb_brightness`) across all `7×` dual-side `SK6812MINI-E` LEDs.
  - `owo_pad_usb_source.c/.h` — Non-blocking wrap-safe `USB_SRC_DET` state machine (`20 ms` debounce, exact `50 ms` soft USB `D+` pull-up disconnect → re-enumeration, mid-disconnect reversal tracking bounded by `200 ms`, `500 ms` cooldown) invoked directly by `owo_pad.c`.
- **`keyboards/owo_pad/`** — Complete Vial-ready QMK keyboard package (`keyboard.json` as data-driven single source of truth, `config.h`, `rules.mk`, `mcuconf.h`, `halconf.h`, `owo_pad.h`, `owo_pad.c`, `keymaps/vial/`).
- **`tests/`** — Strict `-std=c11 -Wall -Wextra -Werror -Wpedantic -Wshadow -Wconversion -fsanitize=address,undefined` core unit tests + host-compiled `owo_pad.c`/`keymaps/vial/keymap.c` QMK integration tests + `validate_qmk_vial_json.py` schema/pinout/build-graph validator.

## Locked RP2040 Hardware Pinout (`03-owo-pad-schematic-and-pinout.md`)

| Signal | RP2040 GPIO | Physical Function |
|---|---|---|
| `KEY1_L` (`SW1`) | `GP2` (Pin 4) | Direct-pin Left MX hot-swap switch (`X = -19.05 mm`), internal pull-up, active-LOW |
| `KEY2_M` (`SW2`) | `GP3` (Pin 5) | Direct-pin Middle MX hot-swap switch (`X = 0.00 mm`), internal pull-up, active-LOW |
| `KEY3_R` (`SW3`) | `GP4` (Pin 6) | Direct-pin Right MX hot-swap switch (`X = +19.05 mm`), internal pull-up, active-LOW |
| `RGB_DATA_3V3` | `GP16` (Pin 27) | Hardware PIO0 WS2812/SK6812 output via `TI SN74LV1T34DBVR` (`3.3V → 5V`) |
| `USB_SRC_DET` | `GP29` (Pin 41) | `TI TPS2116DRLR` open-drain `ST` (`10 kΩ` PU to `3V3_SYS`): `HIGH` = Rear USB-C, `LOW` = Magnetic Pogo Dock |

- **QSPI Flash:** `GigaDevice GD25Q16ESIGR` (`208-mil SOP-8`, 2 MB, QMK `W25Q080` `boot2` compatible; 2nd-source `Winbond W25Q128JVSIQ`).

## `7× SK6812MINI-E` RGB Current Budget (`≤ 148.2 mA`)

- Indices `0..2` (`LED1`–`LED3`): Per-key south-facing LEDs (`BOTTOM` mount shining `+Z`, `LED_FLAG_KEYLIGHT`).
- Indices `3..6` (`LED4`–`LED7`): Perimeter coplanar `Z = 4.5–6.7 mm` **Diffuser Rim** underglow (`TOP` mount shining `-Z`, `LED_FLAG_UNDERGLOW`).
- Worst-case full white (`255,255,255`) at `rgb_matrix.max_brightness = 85` (`OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS`):
  - Quiescent idle draw: `7 × 1.0 mA = 7.0 mA`
  - Active LED draw: `7 × 60.0 mA × (85 / 255) = 140.0 mA`
  - **Total worst-case draw: `147.0 mA ≤ 148.2 mA`** (hardware-safe within Terminal Hub Port 4's `500 mA` limit; `owo_pad.c` also enforces `<= 85` every housekeeping tick as defense-in-depth).

## Default 4-Layer Keymap ("Talk / Hop / Confirm", 100% Vial WebHID Remappable)

Every active key on all 4 layers is physically pressable on 3-key hardware, with `KC_RCTL` unwrapped for zero-lag Talk and `F13` reserved exclusively for Hop:

| Layer | Activation | Key 0 (Left) | Key 1 (Middle) | Key 2 (Right) |
|---|---|---|---|---|
| `0` (`LAYER_BASE`) | Always active | `KC_RCTL` *(unwrapped Talk)* | `LT(LAYER_MACROS, KC_F13)` *(Tap = Hop, Hold = L1)* | `LT(LAYER_RGB, KC_ENT)` *(Tap = Confirm, Hold = L2)* |
| `1` (`LAYER_MACROS`) | Hold Key 1 (Middle) | `KC_F16` *(Macro 1)* | `KC_TRNS` *(held)* | `KC_F17` *(Macro 2)* |
| `2` (`LAYER_RGB`) | Hold Key 2 (Right) | `KC_F18` *(Macro 3)* | `LT(LAYER_UTILITY, KC_NO)` *(Tap = Next RGB effect, Hold = L3)* | `KC_TRNS` *(held)* |
| `3` (`LAYER_UTILITY`) | Hold Key 2 -> Hold Key 1 *(release Key 2 while holding Key 1 to tap `EE_CLR`)* | `QK_BOOT` *(UF2 Bootloader)* | `KC_TRNS` *(held)* | `EE_CLR` *(Reset EEPROM)* |

## Running the Host TDD Suite

Zero RP2040 hardware or ARM toolchain required:

```sh
make -C firmware/owo-pad test
```

This compiles all `core/` modules, `keyboards/owo_pad/owo_pad.c`, `keyboards/owo_pad/keymaps/vial/keymap.c`, and `tests/` with `clang` (`-std=c11 -Wall -Wextra -Werror -Wpedantic -Wshadow -Wconversion -fsanitize=address,undefined`), runs the core unit and QMK integration tests, and executes `python3 tests/validate_qmk_vial_json.py`.

## Building & Flashing `.uf2` with `vial-qmk`

> **Note:** On hosts without `qmk` CLI / `arm-none-eabi-gcc` installed, host tests verify all core logic and JSON/header contracts, while ARM Cortex-M0+ `.uf2` compilation runs inside a `vial-qmk` environment (Linux/macOS/CI).

1. Clone and bootstrap [`vial-kb/vial-qmk`](https://github.com/vial-kb/vial-qmk) with `qmk setup` (installs `arm-none-eabi-gcc`).
2. Symlink `firmware/owo-pad/keyboards/owo_pad` into `vial-qmk/keyboards/owo_pad` (for older `vial-qmk` trees that scan `info.json`, symlink `keyboard.json` to `info.json`; if copying instead of symlinking, pass `OWO_PAD_CORE_DIR=/abs/path/to/firmware/owo-pad/core`).
3. Compile the RP2040 UF2 firmware:
   ```sh
   qmk compile -kb owo_pad -km vial
   ```
4. Enter the unbrickable RP2040 ROM UF2 bootloader (zero external buttons required):
   - **Bootmagic:** Hold **Key 0 (Left)** while plugging in rear USB-C or snapping onto **OwO Terminal**.
   - **Keymap chord:** Hold **Key 2 (Right)**, then hold **Key 1 (Middle)**, and tap **Key 0 (Left)** (`QK_BOOT`).
   - **Bench recovery:** Remove the brass Weighted Base and tweezers-short internal test pads `TP_GND` + `TP_BOOTSEL` while tapping `TP_RUN`.
5. Drag and drop the generated `owo_pad_vial.uf2` onto the mounted `RPI-RP2` drive.
6. Open the GitHub Pages **Web Configurator** (`host/web/`) or `https://vial.rocks` in Chromium to remap keys, macros, layers, and coplanar RGB over WebHID (`VID 0x1209`, `PID 0x0002` — official `pid.codes` test PID pending the human-submitted registration PR documented in [`docs/pid-codes-registration.md`](../../docs/pid-codes-registration.md)).

## Licensing

- Repository sources in `firmware/owo-pad/` (`core/`, `keyboards/owo_pad/`, `tests/`) are licensed under **Apache-2.0** (see root [`LICENSE`](../../LICENSE)).
- Compiled QMK/Vial `.uf2` binaries link against upstream `GPL-2.0-or-later` QMK/Vial firmware; see [`NOTICE-GPLv2.md`](NOTICE-GPLv2.md) for distribution and Corresponding Source terms.
