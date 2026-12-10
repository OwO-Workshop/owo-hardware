# OwO Terminal S1-Audio (`V3`) Firmware

ESP-IDF v5.3+ firmware for **OwO Terminal `S1-Audio (V3)`** (`ESP32-S3-WROOM-1-N16R8`, `2.41"` `600×450` `RM690B0` QSPI AMOLED, `MAX98357AETE+T` rear-firing `Same Sky CES-693118-34L200` `300 Hz` audio, `6× SK6812MINI-E` coplanar Ambient RGB, and Open Wire Protocol v1 over native USB CDC).

## Architecture

- **`components/owo_core/`** — Pure C11 core with zero ESP-IDF or FreeRTOS dependencies, 100% host-compilable and unit-tested with ASan/UBSan:
  - `owo_pins.h`: Board pin maps (`CONFIG_OWO_BOARD_TERMINAL_V3` vs `CONFIG_OWO_BOARD_WAVESHARE_241`) with compile-time `_Static_assert` guards enforcing `GPIO35–37` strictly `NC` (Octal PSRAM) and locked `ADR-0012` `GPIO1`/`GPIO2`/`GPIO5` assignments.
  - `owo_pogo_dock`: `ADR-0012` 5-pin resistive `POGO_DOCK_ID` ADC voltage window state machine (`1.35–1.95 V` valid Pad, `< 0.5 V` short rejection, `> 2.8 V` open, safe-OFF intermediate bands, active-LOW Port 4 overcurrent fault latch).
  - `owo_cobs_crc`: COBS codec, `CRC-16/CCITT-FALSE`, and frame pack/unpack.
  - `owo_audio_dsp`: Mandatory `300 Hz` 2nd-order Butterworth HPF, `6 dB` ceiling soft-clip limiter, mono 16-bit PCM WAV header validator, and 3rd `TI TPS2553DBVR` soft-start sequencing state machine.
  - `owo_rgb_budget`: `6× SK6812MINI-E` current model + hard `≤180 mA` default (`≤200 mA` hard ceiling) scaler.
  - `owo_display_core`: `RM690B0` 2-pixel alignment + `+16` GRAM Y-offset transform, `Avatar State` state machine, and `Status Card` state.
  - `owo_state`: Persistent config validation and checked 1-click `Factory Wipe` orchestrator.
  - `owo_protocol`: Streaming byte-by-byte Wire Protocol v1 dispatcher and opt-in `telemetry.state` builder (`docs/PROTOCOL.md`).
- **`components/owo_drivers/`** — Thin ESP-IDF hardware adapters (`rm690b0_qspi_drv`, `max98357_i2s_drv`, `sk6812_rmt_drv`, `pogo_dock_drv`, `usb_cdc_drv`, `storage_esp_drv`).
- **`main/app_main.c`** — Composition root wiring `owo_core` to `owo_drivers`. Zero on-device HTTP server or captive portal (`ADR-0004`).

## Structured Logging (`ESP_LOG*` → `owo-hw-broker`)

All `ESP_LOG[EWIDV]` calls use lowercase snake_case `static const char *TAG` constants (`owo_main`, `rm690b0_qspi`, `storage_esp`, `usb_cdc`, `sk6812_rmt`, `pogo_dock_drv`, `max98357_i2s`) that map 1:1 onto canonical `.owo-spec/policies/logging.md` levels (`error`/`warn`/`info`/`debug`/`trace`) when bridged by `owo-hw-broker` into `~/Library/Logs/OwO/hardware.jsonl` (`service: "hardware"`, `target: "firmware.esp32"`). See `docs/PROTOCOL.md` §8 for the full contract and `ADR-0002` redaction rules.

## Running Host Unit & Integration Tests (No ESP-IDF Required)

Compiles and runs the full TDD test suite across **both** `CONFIG_OWO_BOARD_TERMINAL_V3` and `CONFIG_OWO_BOARD_WAVESHARE_241` under `-std=c11 -Wall -Wextra -Werror -Wpedantic -Wshadow -Wconversion -fsanitize=address,undefined`:

```sh
make -C firmware test
```

## Building & Flashing with ESP-IDF v5.3+

```sh
cd firmware
idf.py set-target esp32s3
# Select CONFIG_OWO_BOARD_WAVESHARE_241 (pre-PCB bench bring-up) or CONFIG_OWO_BOARD_TERMINAL_V3 (production):
idf.py menuconfig
idf.py build
idf.py -p /dev/cu.usbserial-* flash monitor
```
