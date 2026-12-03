# 09 — Firmware Bring-Up, Hardware Bench Qualification & 10-Unit Gift QC Plan

**Status:** Execution-Ready Manufacturing & Software Bring-Up Plan (v2.0 Speakerless — `ADR-0010`)  
**Scope:** Parallel pre-PCB software delivery (`#9` Firmware, `#10` Mini MCP & Web Configurator, `#11` `OwO Pad` QMK/Vial), Rev A PCB 10-step electrical bench sign-off (`OwO Terminal S1` + `OwO Pad`), and 10-unit gift batch 2-minute automated QC qualification.  
**Normative References:** [`docs/SPEC.md`](../SPEC.md) (v2.0), [`docs/adr/0010-speakerless-s1-pure-02-slim-wedge.md`](../adr/0010-speakerless-s1-pure-02-slim-wedge.md), [`docs/research/rm690b0-amoled.md`](../research/rm690b0-amoled.md), [`docs/research/owo-pad-architecture.md`](../research/owo-pad-architecture.md), [`hardware/BOM.md`](../../hardware/BOM.md).

> **Speakerless v1 Boundary (`ADR-0010`):** Onboard speaker, I2S DMA audio, `MAX98357A`, Foley `.wav` playback (`foley.play`), and acoustic leak tests are **explicitly excluded from v1** across firmware, Wire Protocol, Mini MCP, Web Configurator, and EOL QC.

---

## 1. Pre-PCB Parallel Software Track (`#9` & `#10` — Buildable Now Before PCBs Arrive)

All four software deliverables (`firmware/owo-terminal/`, `firmware/owo-pad/`, `host/mcp/`, `host/web/`) can reach **feature-complete, CI-tested v1** on off-the-shelf dev hardware *while PCBWay fabricates Rev A*. No software milestone blocks on custom PCBs.

### 1.1 Pre-PCB Dev Hardware Bench Kit (Order Day 1)

| Target | Off-the-Shelf Dev Hardware | Hardware Delta vs. Rev A Production PCB | Isolated Behind |
|---|---|---|---|
| **OwO Terminal (`#9`)** | `Waveshare ESP32-S3-Touch-AMOLED-2.41` (**SKU `30563`** bare ~$55 or **SKU `30589`** cased ~$65, **verify V2 / `Rev2.0` silkscreen**) + external 6-LED `SK6812MINI-E` / `WS2812B` strip + `SN74LV1T34` breakout on `J8` | Waveshare V2 uses GPIO Matrix `GPIO9–14` for QSPI, `TCA9554 EXIO0` for `DISP_RST`, always-on display rails, and onboard `FT6336` touch (disabled in FW). Rev A uses native `SPI2` IO MUX `GPIO9–14`, direct `GPIO8` reset, and MCU-sequenced `GPIO17`/`GPIO18` power enables. | `firmware/owo-terminal/boards/board_hal.h` |
| **OwO Pad (`#11`)** | Any `$4` `RP2040` board (`Raspberry Pi Pico` / `RP2040-Zero`) + 3× MX switches (`TTC Silent Bluish White V2`) + 6× `SK6812MINI-E` + toggle switch simulating `TPS2116` `ST` (`USB_SRC_DET`) | Identical `RP2040` + `w25q080` `boot2` flash timing (`GD25Q16ETIGR`); pin map differs only in `info.json` / `config.h`. | `firmware/owo-pad/keyboards/owo/pad/` |
| **Host Back-Compat** | Existing `Wooting UwU Stealth` + generic powered USB 2.0 hub (simulating `USB2514B` topology) | Validates dual-port (`Port 2` CDC + `Port 3` `CP2102N` UART) + `UwU Stealth` HID coexistence on macOS/Windows/Linux. | `host/mcp/` & `host/web/` |

---

### 1.2 `firmware/owo-terminal/` (`ESP-IDF v5.3+` / PlatformIO) — Layered Pure-Core + Driver Architecture

To guarantee **TDD in host-native CI** while keeping hardware bring-up surgical, `firmware/owo-terminal/` enforces a strict one-way dependency boundary: **`drivers/` and `app/` depend on `core/`; `core/` NEVER includes ESP-IDF, FreeRTOS, or hardware headers.**

```mermaid
flowchart TB
    subgraph CORE["Pure Testable Core (C17/C++20 — Zero ESP-IDF Deps, Host-Native CI + ASan/UBSan)"]
        PROTO["wire_protocol<br/>COBS + CRC16 + JSON/Binary Frame Parser"]
        AVATAR["avatar_sm<br/>Avatar State Machine + Dirty-Rect Planner<br/>(2-px align, +16 GRAM offset math)"]
        CARD["status_card<br/>Structured Card Layout & Diff Engine"]
        RGBCORE["rgb_budget<br/>Modes + Hard <=150-200 mA Current Cap"]
        WIPE["factory_wipe<br/>Wipe Sequencer over Abstract Storage Port"]
    end

    subgraph HAL["Thin Board HAL (board_hal.h)"]
        WS["waveshare_v2_bsp<br/>(Pre-PCB Dev Board)"]
        REVA["owo_terminal_rev_a_bsp<br/>(Single Motherboard)"]
    end

    subgraph DRV["ESP-IDF Hardware Drivers (FreeRTOS Tasks)"]
        QSPI["rm690b0_qspi_drv<br/>40 MHz SPI2 + TE 60 FPS DMA Strips<br/>Sec 8.4 Rail Sequencing"]
        RMT["sk6812_rmt_drv<br/>RMT TX + Defense-in-Depth Cap"]
        CDC["usb_cdc_drv<br/>TinyUSB Native CDC (Port 2)"]
        STORE["storage_esp_drv<br/>NVS + LittleFS Asset Partition"]
    end

    PROTO --> AVATAR
    PROTO --> CARD
    PROTO --> RGBCORE
    PROTO --> WIPE
    AVATAR --> QSPI
    CARD --> QSPI
    RGBCORE --> RMT
    CDC --> PROTO
    WIPE --> STORE
    QSPI --> HAL
    RMT --> HAL
```

#### A. Pure Testable Core (`firmware/owo-terminal/components/owo_core/`)
Compiled and verified on every commit via host-native `cmake` / PlatformIO `[env:native]` (`clang`/`gcc` with `-Wall -Wextra -Werror -fsanitize=address,undefined`) using **Unity / Catch2** before flashing any board:

1. **`wire_protocol` (JSON Control + Binary Frame Parser):**
   - **Framing:** COBS (`0x00` packet delimiter) + 2-byte `CRC-16/CCITT-FALSE` trailer over USB CDC (`Port 2`). Zero dynamic heap allocations on hot path (fixed static RX/TX ring buffers).
   - **Control commands (UTF-8 JSON payload, frame type `0x01`):** `device.info`, `device.ping`, `avatar.set`, `anim.play`, `card.show`, `card.clear`, `rgb.set`, `asset.upload` (chunked with SHA-256 commit), `asset.list`, `asset.delete`, `config.get`, `config.set`, `system.factory_wipe`, plus optional configurator-subscribed `telemetry.state` event frames (`20–30 Hz` when connected, `0` overhead when disconnected).
   - **Binary pixel stream (`frame.push`, frame type `0x02`):** Compact header (`x, y, w, h, encoding = {RGB565_RAW | RGB565_RLE | QOI}, seq`) + payload for low-latency custom shaders and host-pushed graphics.
   - **Error handling:** Every malformed frame, bad CRC, unknown command, out-of-bounds rect, or oversized payload returns a deterministic structured NACK (`{ "ok": false, "err": "ERR_CRC" | "ERR_BOUNDS" | ... }`) and resyncs cleanly at the next `0x00` delimiter — never crashes or hangs.
2. **`avatar_sm` (`Avatar State` State Machine & Dirty-Rect Engine):**
   - Pure transition table covering stock v1 states: `idle`, `thinking`, `working`, `happy`, `alert`, `sleeping`, plus timed `anim.play` one-shot overlay that reverts deterministically to the underlying state on completion.
   - Computes minimal dirty rectangles per animation tick and applies **RM690B0 window normalization** in pure math: rounds `x1, y1` down to even (`val & ~1`), rounds `x2, y2` up to odd (`val | 1`), clamps to `600×450`, and exposes the panel **`+16` GRAM Y-offset** (`0x36 = 0x30` landscape) as an explicit pure coordinate transform verified by unit tests.
3. **`status_card` (Status Card Layout Engine):**
   - Pure layout & rasterizer producing clipped dirty-rects into an abstract RGB565 framebuffer: header title, optional accent bar, wrapped body lines, determinate/indeterminate progress bar (`0–100%`), and monospace terminal snippet block.
   - Coexists cleanly with `avatar_sm` (full-card mode or corner-mini-avatar mode) and restores the active `Avatar State` immediately on `card.clear`.
4. **`rgb_budget` (`Ambient RGB` Engine & Hard `≤150–200 mA` Current Cap):**
   - Pure fixed-point current model for `6× SK6812MINI-E` (`I_idle ≈ 1 mA/LED`, `I_max_channel ≈ 20 mA`, `I_full_white ≈ 60 mA/LED` → `360 mA` uncapped).
   - Enforces a **hard compile-time ceiling `OWO_RGB_MAX_MA = 180` (configurable strictly within `≤150–200 mA`)**: sums predicted milliamps across all 6 LEDs every frame and uniformly down-scales RGB channels whenever `I_est > OWO_RGB_MAX_MA`, preserving hue accuracy while guaranteeing hardware power safety.
   - Implements all v1 modes: `follow_avatar`, `breathe`, `pulse`, `solid`, `pad_sync`, `uwu_match`, `off`.
5. **`factory_wipe` (Gift-Ready Reset Orchestrator):**
   - Pure state machine accepting injected storage/reboot callbacks (`erase_nvs_user()`, `erase_wifi_creds()`, `format_asset_fs()`, `seed_stock_defaults()`, `reboot()`). Unit tests verify partial-failure error propagation, idempotency, and guaranteed restoration of stock `idle` avatar + default `Ambient RGB` with `wifi_enabled = false`.

#### B. Hardware Drivers & Board BSP (`firmware/owo-terminal/components/owo_drivers/`)
1. **`rm690b0_qspi_drv` (`RM690B0` QSPI @ 40 MHz + `TE` 60 FPS Partial Dirty-Rect):**
   - **Clock:** **`40 MHz`** (`SPI2` APB `/2`), 100% inside RM690B0's `50 MHz` max write spec (`tSCYC ≥ 20 ns`). Optional bench-only `Kconfig` flag for `80 MHz` characterization on Rev A IO MUX pins (never default in production).
   - **Buffering:** Full `600×450` RGB565 double-buffered canvas in 8 MB Octal PSRAM (`2 × 540 KB = 1.08 MB`) paired with **`2× 54 KB` internal SRAM `MALLOC_CAP_DMA` ping-pong transfer strips** (1/10 screen height each) so PSRAM reads overlap cleanly with GDMA QSPI bursts.
   - **TE Synchronization (`GPIO21`):** Interrupt on `DISP_TE` rising edge (`0x35 = 0x00`) releases the render semaphore. Typical Avatar State dirty rects (`≤40%` area = `≤10.8 ms` @ 40 MHz) lock cleanly to **60.0 FPS (`16.67 ms`)** with zero tearing; full-screen `Status Card` swaps complete in `27.0 ms` (~30–34 FPS).
   - **Native Brightness Dimming:** MIPI DCS `0x51` (`WRDISBV`, `0x00–0xFF`) with gamma-corrected perceptual steps; no external PWM or `SWIRE` (`0x5A`/`0x5B` BV6804 commands explicitly omitted).
   - **RM690B0 Sec 8.4 Power Sequencing (Rev A BSP):**
     - *Power-On:* Hold QSPI & `DISP_RST` (`GPIO8`) LOW → assert `DISP_VDD_EN` (`GPIO17`) HIGH (`TPS7A2033` → `+3.30 V`) → wait `≥10 ms` → pulse `DISP_RST` LOW `≥10 ms`, HIGH → wait `≥20 ms` → QSPI init (`0xFE=0x20`, `0x26=0x0A`, `0x24=0x80`, `0xFE=0x00`, `0x36=0x30`, `0x3A=0x55`, `0x35=0x00`, `0x51=0x00`, `0x11 SLPOUT`) → assert `DISP_EL_EN` (`GPIO18`) HIGH (`LM27762` → `±3.60 V`) → wait `≥80 ms` → flush black GRAM → `0x29 DISPON` → ramp `0x51`.
     - *Power-Off / Recovery Cycle:* `0x28 DISPOFF` → `0x10 SLPIN` → `DISP_EL_EN` LOW (active discharge) → wait `≥85 ms` → QSPI/RST LOW → `DISP_VDD_EN` LOW.
2. **`sk6812_rmt_drv` (`SK6812MINI-E` RMT Driver):**
   - Non-blocking `driver/rmt_tx.h` encoder (`T0H=0.3 µs, T0L=0.9 µs, T1H=0.6 µs, T1L=0.6 µs, RESET ≥80 µs`), pinned to Core 0 away from Core 1 render loop.
   - Re-verifies `rgb_budget` cap (`≤200 mA`) immediately before DMA transmit as hardware safety defense-in-depth.
3. **`usb_cdc_drv` (`Port 2` Native USB CDC):**
   - `esp_tinyusb` CDC-ACM (`VID/PID` configurable via Kconfig; default Espressif/pid.codes assignment) with zero-copy ring buffer into `wire_protocol`.
   - **Explicit Non-Goals Guardrail:** `CONFIG_ESP_HTTP_SERVER` and softAP captive portal components are **forbidden** from `sdkconfig.defaults`; Wi-Fi STA radio stays powered down (`esp_wifi_stop`) at boot unless `config.wifi_enabled == true`.

#### C. Pin-Map Matrix (`board_hal.h`)

| Signal | Waveshare V2 (`#9` Pre-PCB) | OwO Terminal Rev A (`Single Motherboard`) | Notes |
|---|---|---|---|
| `DISP_CS` | `GPIO9` (Matrix) | **`GPIO10`** (`FSPICS0` Native IO MUX) | `33 Ω` series on Rev A |
| `DISP_CLK` | `GPIO10` (Matrix) | **`GPIO12`** (`FSPICLK` Native IO MUX) | `33 Ω` series on Rev A |
| `DISP_D0..D3` | `GPIO11, 12, 13, 14` | **`GPIO11, 13, 14, 9`** (`FSPID/Q/WP/HD`) | Native IO MUX bypasses 40 MHz matrix ceiling |
| `DISP_RST` | `TCA9554 EXIO0` (I2C) | **`GPIO8`** (direct, `33 Ω`, `10 kΩ` PU to `OLED_VDD3V3`) | Eliminates I2C expander |
| `DISP_TE` | `GPIO21` | **`GPIO21`** | Rising-edge VSYNC ISR |
| `DISP_VDD_EN` | No-op (hardwired 3V3) | **`GPIO17`** (`10 kΩ` PD) | Enables `TPS7A2033PDBVR` |
| `DISP_EL_EN` | No-op (on-FPC `3V3`) | **`GPIO18`** (`10 kΩ` PD) | Enables `LM27762DSSR` `EN+`/`EN-` |
| `RGB_DATA` | Spare `J8` GPIO (e.g., `GPIO38`) | Dedicated RMT GPIO (e.g., **`GPIO4`**) | `10 kΩ` PD → `SN74LV1T34DBVR` → `220 Ω` |
| Touch (`FT6336`) | **Disabled (`EXAMPLE_USE_TOUCH=0`)** | **Unpopulated / NC** | Zero external controls policy |

#### D. `firmware/owo-pad/` (`vial-qmk` on `RP2040` — Buildable Now on Any RP2040 Dev Board)
- Base fork: `vial-kb/vial-qmk` keyboard target `keyboards/owo/pad/`.
- Flash boot2: default `w25q080` (100% compatible with active `GigaDevice GD25Q16ETIGR` and 2nd-source `W25Q128JVSIQ`).
- Matrix: 3 direct-pin GPIO inputs (`DIRECT_PINS`) for the 3× `Kailh CPG151101S11` sockets (zero diodes needed, 1000 Hz USB polling, `SYM_DEFER_PK` 5 ms debounce).
- Lighting: `WS2812_DRIVER = vendor` (RP2040 PIO) driving 6× `SK6812MINI-E` (3 south-facing per-key + 3 front `Z = 4.5–6.7 mm` Diffuser Rim underglow) with `RGB_MATRIX_MAXIMUM_BRIGHTNESS` clamped so total LED draw stays **`≤120–150 mA`**.
- **Seamless Hot-Handoff Hook (`USB_SRC_DET`):** Pin-change interrupt on the `RP2040` GPIO wired to `TPS2116DRLR` `ST` (pulled up `10 kΩ` to `3.3 V`). On either edge (USB-C plugged or unplugged while docked), firmware invokes `usb_disconnect()` (`SIE_CTRL.PULLUP_EN = 0`) for **`50 ms`** then `usb_connect()`, forcing deterministic USB re-enumeration on the newly active host without power cycling.

---

### 1.3 `host/mcp/` — 1-Line Claude Mini MCP Server

- **Runtime & Packaging:** TypeScript (Node `≥20`, minimal dependencies: `@modelcontextprotocol/sdk` + `serialport`, bundled via `tsup` into a single prebuilt `dist/cli.js` committed or published on release/branch so zero native compilation is required at install time; fallback pure-JS/prebuilt `serialport` binaries for macOS arm64/x64, Linux, Windows).
- **1-Line Zero-Install Claude Setup:**
  - *Recommended (zero-friction `npx` directly from GitHub release tag or standalone mirror package):*
    ```bash
    claude mcp add owo-terminal -- npx -y github:constdecimalserrno/owo-terminal
    ```
    *(Implementation detail: keep a thin root `package.json` with `"bin": { "owo-terminal-mcp": "./host/mcp/dist/cli.js" }` pointing at the prebuilt bundle—or publish `@owo-terminal/mcp` alongside the GitHub tarball—because `npx github:owner/repo` resolves the repo root `package.json` directly without requiring subdirectory cloning.)*
- **Auto-Discovery & Resilience:**
  - Scans USB serial ports matching OwO Terminal's `Port 2` VID/PID (falling back to probing Espressif CDC ports with `device.ping` + 250 ms timeout).
  - Caches port handle, auto-reconnects on hot-plug, and returns a clean non-fatal MCP tool response (`{ "connected": false, "message": "OwO Terminal not detected on USB" }`) when unplugged so Claude sessions never crash.
- **Exact v1 MCP Tools (`host/mcp/src/tools.ts`):**

| MCP Tool | Input Schema (Summary) | Wire Protocol Mapping | Behavior / Constraints |
|---|---|---|---|
| **`set_avatar_state`** | `{ state: "idle" \| "thinking" \| "working" \| "happy" \| "alert" \| "sleeping", subtitle?: string, duration_ms?: number }` | `avatar.set` (or `anim.play` when `duration_ms` set) | Switches visual `Avatar State` at 60 FPS TE-synced; optionally updates `follow_avatar` Ambient RGB. |
| **`show_status_card`** | `{ title: string, lines: string[], progress?: number (0..100), accent?: "#RRGGBB", mono_snippet?: string, clear?: boolean }` | `card.show` / `card.clear` | Renders structured telemetry/progress card on `600×450` AMOLED; passing `clear: true` (or dedicated `clear_card` alias) dismisses back to active avatar. |
| **`push_frame`** | `{ format: "rgb565_rle" \| "qoi" \| "png_base64", data_base64: string, x?: number, y?: number, w?: number, h?: number }` | `frame.push` (binary frame type `0x02`) | Host-side decoder converts PNG/raw into 2-px-aligned RGB565/RLE/QOI rect and streams over CDC for custom graphics, charts, or shaders. |
| **`set_ambient_rgb`** | `{ mode: "follow_avatar" \| "breathe" \| "pulse" \| "solid" \| "pad_sync" \| "uwu_match" \| "off", color?: "#RRGGBB", brightness?: number (0..100), speed?: number (0..100) }` | `rgb.set` | Drives the 6× `SK6812MINI-E` coplanar `Z = 4.5–6.7 mm` Diffuser Rim; firmware enforces `≤150–200 mA` hard cap regardless of input. |
| **`get_device_info`** | `{}` | `device.info` | Returns `{ fw_version, hw_rev, serial, active_avatar, card_active, amoled_brightness, rgb_mode, rgb_ma_est, free_storage_kb, uptime_s }`. |

*(Also expose `clear_card` as a lightweight convenience alias to `card.clear` matching `docs/SPEC.md` Sec 11; explicitly omit any `play_foley` tool per `ADR-0010`.)*

- **Host-Native CI Tests (`host/mcp/test/`):** Mock serial transport testing COBS framing, CRC mismatch retry, unplug/replug recovery, PNG→RGB565 RLE encoding, and all 5 MCP tool schemas via `vitest`.

---

### 1.4 `host/web/` — GitHub Pages Wooting-Style Web Configurator

Static TypeScript + Vite SPA deployed automatically via GitHub Actions to `https://constdecimalserrno.github.io/owo-terminal/`. **Zero backend, zero on-device HTTP server, zero captive portal (`ADR-0004`).** Chromium WebSerial + WebHID feature-detection banner guides Safari/Firefox users cleanly.

- **Embedded Real-Time 3D Digital Twin (Three.js, 60 FPS):** Interactive 3D viewport of the active OwO hardware (`OwO Terminal S1` + `OwO Pad`, plus future modular OwO Hub bodies) lives directly inside the configuration workspace:
  - **Config → Twin & Hardware:** Live RGB Diffuser Rim color/mode edits, AMOLED avatar/status-card previews, brightness sliders, and Pad keymap tests update both connected hardware (WebSerial / Vial WebHID) and the 3D model simultaneously.
  - **Hardware → Twin (Live State Telemetry):** Physical `OwO Pad` key presses depress the matching 3D XDA keycap (`3.6 mm`), magnetic dock/undock (`DRV5032` Hall event) [Superseded by ADR-0012: 5-pin resistive POGO_DOCK_ID ADC] animates `OwO Pad` snapping/detaching in 3D, optional rotary dial turns spin the 3D dial, and any articulated Hub bodies (`OwO Luxo`, `Clockwork OwO`, `Mini R.O.B.`, etc.) mirror live joint angles, capacitive petting zones, IMU tilt, and ToF gaze vectors over compact optional Wire Protocol `telemetry.state` frames (`20–30 Hz` when configurator is connected, `0` overhead when disconnected).
  - **Offline Preview Mode:** Visitors on GitHub Pages can orbit and preview live configurations on the 3D Digital Twin before plugging in USB-C.

| Tab | Browser Transport | Capabilities | Key Implementation Details |
|---|---|---|---|
| **Tab 1: `OwO Terminal`** | **WebSerial API** (`Port 2` CDC for runtime; `Port 3` `CP2102N` for flashing/recovery) | • Embedded **Three.js 3D Digital Twin** + live `600×450` AMOLED mirror & **Avatar State** picker<br>• **Status Card** live theme/text preview<br>• **Ambient RGB** wheel, modes, brightness slider + **1-Click Coplanar Sync** with `OwO Pad` / `UwU Stealth`<br>• Custom avatar pack / sprite uploader (PNG → QOI/RGB565 → LittleFS `asset.upload`)<br>• AMOLED brightness (`0x51`) & optional Wi-Fi config (off by default)<br>• **Browser Firmware Flasher (`esptool-js`)** pulling signed `.bin` + `manifest.json` from GitHub Releases<br>• **1-Click Factory Wipe:** Soft wipe (`system.factory_wipe` over Port 2) OR **Unbrickable Hard Wipe + Stock Reflash** (`esptool-js` `erase_flash` + stock image over `CP2102N` Port 3) | Shares the exact TypeScript COBS/CRC Wire Protocol package (`host/protocol/`) with `host/mcp/` so protocol drift is impossible. Subscribes to compact optional `telemetry.state` (`20–30 Hz` when connected, `0` overhead when disconnected) to drive real-time dock/RGB/Hub-body mimic. Uses `esptool-js` `DTR`/`RTS` reset sequence targeting `CP2102N` so even a crashed Terminal recovers in 1 click. |
| **Tab 2: `OwO Pad`** | **WebHID API** (Self-hosted **`vial-web`**) | • Instant 3-key keymap, multi-layer, macro, tap-dance, and combo editing<br>• Live key-press animation synced to the 3D Digital Twin (`3.6 mm` XDA keycap depression)<br>• Per-key + `Z = 4.5–6.7 mm` Diffuser Rim RGB matrix editor<br>• **1-Click Coplanar RGB Sync** (reads Terminal's active hex/mode and pushes matching Vial RGB Lighting command over WebHID)<br>• Bootloader trigger (`QK_BOOT` / Vial soft-reset to `RPI-RP2` UF2 drive) & factory keymap reset | Vendors/builds open-source `vial-kb/vial-web` as an embedded route/tab inside `host/web/` on GitHub Pages (zero external `vial.rocks` runtime dependency). Works identically whether `OwO Pad` is snapped onto Hub Port 4 or detached via its rear USB-C. |

---

### 1.5 Pre-PCB Parallel Software Milestones (Executable Immediately)

| Milestone | Exit Criteria (Verifiable Before PCB Rev A Arrives) |
|---|---|
| **M0 — Repo & CI Scaffold** | `firmware/owo-terminal/`, `firmware/owo-pad/`, `host/protocol/`, `host/mcp/`, `host/web/` created; GitHub Actions runs host-native C++ core tests (ASan/UBSan), `vitest` MCP/protocol tests, `vial-qmk` RP2040 build, and GitHub Pages build on every PR. |
| **M1 — Pure Core + Waveshare V2 Bring-Up** | `RM690B0` 40 MHz QSPI + `TE` 60 FPS dirty-rect demo running on Waveshare V2 (`SKU 30563`); all 6 stock `Avatar States`, `Status Card` renderer, and `≤180 mA` RMT `SK6812MINI-E` demo live; 100% unit test coverage on `wire_protocol`, `avatar_sm`, `rgb_budget`, `factory_wipe`. |
| **M2 — 1-Line Mini MCP End-to-End** | `claude mcp add owo-terminal -- npx -y github:constdecimalserrno/owo-terminal` drives live Waveshare V2 via all 5 MCP tools (`set_avatar_state`, `show_status_card`, `push_frame`, `set_ambient_rgb`, `get_device_info`). |
| **M3 — GitHub Pages Web Configurator + 3D Digital Twin + Vial Tab** | Live GitHub Pages deployment (`host/web/`) embeds the 60 FPS **Three.js 3D Digital Twin** (bidirectional mimic + Offline Preview Mode), configures Waveshare V2 over WebSerial with compact optional `telemetry.state` event hook (`20–30 Hz` when configurator is connected, `0` overhead when disconnected), flashes firmware via `esptool-js`, executes 1-click Factory Wipe, and configures a breadboarded `RP2040` `OwO Pad` via self-hosted Vial WebHID (with live `3.6 mm` 3D keycap depression, dock animation, and coplanar RGB sync). |
| **M4 — Rev A BSP Drop-In Ready** | `owo_terminal_rev_a_bsp` compiles cleanly (`#ifdef BOARD_OWO_TERMINAL_REV_A`) with native IO MUX `GPIO9–14`, `GPIO8` reset, `GPIO17`/`GPIO18` Sec 8.4 rail sequencing, and `host/qc/owo_qc.py` dry-run tested against Waveshare V2 + RP2040 dev bench. |

---

## 2. PCB Rev A Power-On Bring-Up & Electrical Sign-Off Sequence (10-Step Bench Protocol)

Execute strictly in order on the **first bare Rev A `OwO Terminal` (`70.0 × 48.0 mm`)** and **`OwO Pad` (`72.0 × 34.5 mm`)** PCBA sample before powering remaining boards or installing bare AMOLED glass.

### Required Bench Equipment
- Current-limited DC bench PSU (`0–5.5 V`, adjustable `10 mA–2 A` CC limit) + USB-C male breakout pigtail (`VBUS`, `GND`, `CC1/CC2` probe points).
- 4-channel oscilloscope (`≥100 MHz` BW, 10× probes + short ground springs for switching ripple & `TPS2116` handoff capture).
- True-RMS DMM (continuity, Ω, mV accuracy) + inline USB-C power meter (`FNB58` / `Power-Z KM003C` with PC logging).
- Electronic DC load (or `10 Ω / 5 W` + `4.7 Ω / 5 W` test resistors) for `TPS2553` `ILIM` verification.
- Thermal camera (or K-type thermocouple) + stereo microscope (`10–40×`) + reference `Wooting UwU Stealth`.

### 10-Step Electrical Sign-Off Protocol

| Step | Subsystem & Procedure | Exact Probe Points & Expected Pass Values | Hard Abort / Rework Trigger |
|---|---|---|---|
| **1. Visual & Cold Short Check** *(Unpowered)* | Inspect PCBWay SMT under microscope: `FH35C-45S-0.3SHW(50)` 0.3 mm fingers, `USB2514B` QFN-36, `CP2102N` QFN-28, `LM27762DSSR` 12-WSON, `TPS562201`, `ESP32-S3-WROOM-1`. Confirm **AMOLED FPC disconnected** and **`OwO Pad` undocked**. Measure resistance to `GND` on all rails. | `5V_VBUS → GND`: `>10 kΩ` (after cap charge)<br>`3V3_SYS → GND`: `>1 kΩ`<br>`OLED_VDD3V3 → GND`: `>10 kΩ`<br>`OLED_ELVDD / ELVSS → GND`: `>10 kΩ`<br>`VBUS_P1`, `VBUS_P4 → GND`: `>10 kΩ`<br>`CC1`, `CC2 → GND`: **`5.1 kΩ ± 2%`** | Any rail `<50 Ω` to `GND`, solder bridge on `FH35C-45S` pins, or missing `5.1 kΩ` CC pulldowns → **DO NOT POWER ON**. |
| **2. Current-Limited `5.00 V` Smoke Test** *(`100 mA` Limit)* | Set bench PSU to **`5.00 V`**, current limit **`100 mA`** (CC foldback). Apply power to Host Upstream USB-C (`X = -14.0 mm`). Monitor current meter and IR thermal camera for `60 s`. | Steady quiescent draw **`30–75 mA`** (unflashed `ESP32-S3` + `USB2514B` + `CP2102N`), PSU stays in CV mode (not CC-clamped).<br>Verify unenabled rails are OFF:<br>• `OLED_VDD3V3 = 0.00 V` (`GPIO17` `10 kΩ` PD)<br>• `OLED_ELVDD = 0.00 V`, `OLED_ELVSS = 0.00 V` (`GPIO18` `10 kΩ` PD)<br>• `VBUS_P4` (front pogo Pin 4) = **`0.00 V`** (`DRV5032` undocked [Superseded by ADR-0012: locked 5-pin pinout is `Pin 1 = 5V`, `Pin 4 = GND`, `Pin 5 = POGO_DOCK_ID` resistive `10 kΩ` ADC window `1.35–1.95 V` / short `< 0.5 V` — superseding the legacy 4-pin `Pin 4 = +5V` + `DRV5032` steps here]). | Current hits `100 mA` CC clamp or any IC `>50 °C` within `10 s` → **Kill power immediately**, locate short via IR camera. |
| **3. System `3.3 V` + Display Rails (`TPS7A2033` & `LM27762DSSR` Under MCU Enable Sequence)** | 1. Measure `TPS562201DDCR` `3V3_SYS` (DMM + 20 MHz BW-limited scope).<br>2. Flash rail-sequencer test stub (via Step 4/5 or bench probe) with **AMOLED still disconnected**: assert `DISP_VDD_EN` (`GPIO17`) HIGH → measure `TPS7A2033PDBVR`; wait `30 ms` → assert `DISP_EL_EN` (`GPIO18`) HIGH → measure `LM27762DSSR`; then de-assert `DISP_EL_EN` LOW and capture active discharge.<br>3. Raise PSU limit to **`500 mA`**, power down, seat `B024JMV-N50-6DP0` FPC into `FH35C-45S`, run RM690B0 40 MHz QSPI init + color bars. | • `TPS562201` `3V3_SYS`: **`3.30 V ± 2%`** (`3.23–3.37 V`), ripple **`<30 mVpp`**<br>• `TPS7A2033` `OLED_VDD3V3` (FPC Pins 9, 11): **`+3.30 V ± 1.5%`** (`3.25–3.35 V`), ripple **`<10 mVpp`**<br>• `LM27762` `OLED_ELVDD` (Pins 6, 7): **`+3.60 V ± 2%`** (`+3.53 to +3.67 V`)<br>• `LM27762` `OLED_ELVSS` (Pins 3, 4): **`−3.61 V ± 2%`** *(or `−3.66 V` if `200k/100k` consolidated)*<br>• Active discharge on `DISP_EL_EN = LOW`: `<0.2 V` within **`<85 ms`**<br>• AMOLED lights cleanly: `TE` (`GPIO21`) = **`60.0 Hz`** pulse, zero offset clipping (`+16` GRAM Y-offset verified), `0x51` smooth dimming, white-screen `I_EL` delta `~67–75 mA`. | `ELVDD > +3.80 V` or `ELVSS < −3.85 V` or inverted polarity → **NEVER connect AMOLED glass**; inspect `LM27762` `200k`/`196k`/`100k` FB divider & `C_FLY`/`C_CP`. |
| **4. `USB2514B` 4-Port Host Enumeration Check** | Connect Host Upstream USB-C directly to macOS/Linux host (`system_profiler SPUSBDataType` / `lsusb -t` + `dmesg`). Probe `USB2514B` `24.000 MHz` crystal (`XTALOUT` w/ low-C 10× probe). | • `USB2514B` enumerates at **USB 2.0 High-Speed (`480 Mbps`)** with zero bus resets or descriptor retries.<br>• Internal **Port 2** enumerates `ESP32-S3` native USB CDC/JTAG (`12 Mbps`).<br>• Internal **Port 3** enumerates `Silicon Labs CP2102N` UART bridge (`12 Mbps`).<br>• `24.000 MHz ± 30 ppm` clean sine wave. | Hub fails to enumerate or falls back to Full-Speed → verify `USB2514B` `RBIAS` (`12 kΩ` 1%), `RESET_N` RC delay, `90 Ω` `D+/D-` polarity, and `USBLC6-2SC6` orientation. |
| **5. `CP2102N` Unbrickable Auto-Reset & `esptool erase_flash` Wipe Check** | Deliberately flash a **"Hostile Brick" test firmware** that disables ESP32-S3 native USB (`Port 2` vanishes) and enters an infinite WDT-disabled loop. Then run `esptool.py --port <CP2102N_Port3> erase_flash` followed by reflashing production firmware via CLI AND via **`host/web/` `esptool-js`**. Also verify continuity of internal `Recovery Pads` (`GND`, `EN`, `GPIO0`). | • `CP2102N` `DTR`/`RTS` → dual `MMBT3904` auto-reset pulls `EN`/`GPIO0` into ROM download mode on **10/10 consecutive attempts** with zero physical interaction.<br>• `esptool erase_flash` + stock flash succeeds 100% in both CLI and Chromium `esptool-js`.<br>• `Port 2` CDC returns immediately on reboot. | Fails to enter bootloader or requires manual pad short → capture `DTR`, `RTS`, `EN`, `GPIO0` on 4-ch scope and tune `EN` `1 µF` RC timing vs. `GPIO0` hold time. |
| **6. `Ambient RGB` Level Shifter & `≤150–200 mA` Cap Check** | Scope `RGB_DATA` at LED 1 `DIN` (output of `SN74LV1T34DBVR` after `220 Ω` damping). Power-cycle board 5× watching for boot glitch. Command full-white (`#FFFFFF`, 100%) via `rgb.set` and measure `5V_VBUS` current delta. | • Clean `0.0 V → 5.0 V` logic swing (`VIH > 3.5 V`, rise/fall `<25 ns`, overshoot `<0.5 V`).<br>• **Zero LED flash** during cold boot/reset (`10 kΩ` input pulldown works).<br>• All 6× `SK6812MINI-E` light uniformly R/G/B/W.<br>• Full-white `5V_VBUS` delta **`≤200 mA`** (target `150–180 mA` capped, never uncapped `~360 mA`). | Boot-time white flash or `>200 mA` delta → verify `10 kΩ` pulldown on `SN74LV1T34` `A` pin and audit `rgb_budget` cap constant. |
| **7. Hub Port 1 Rear USB-C (`TPS2553` + `UwU Stealth` Compatibility)** | Plug `Wooting UwU Stealth` into rear Hub Port 1 (`X = +14.0 mm, Z = 10.5 mm`). Verify HID + Wootility/WebHID access. Next, connect electronic load to Port 1 `VBUS_P1` and ramp load `0 → 700 mA` + dead-short test while scoping `3V3_SYS` and `5V_VBUS`. | • `UwU Stealth` enumerates on `USB2514B` Port 1 within `<1.5 s`, RGB + Rapid Trigger actuation 100% nominal.<br>• `TPS2553DBVR` (`R_ILIM = 49.9 kΩ`) limits current cleanly at **`~500 mA ± 15%`** (`425–575 mA`), asserts `FAULT#`, and protects upstream host: **`3V3_SYS` stays `3.30 V`**, `ESP32-S3` does **NOT** reset, and Port 1 recovers automatically when overload is removed. | Terminal resets during Port 1 short or `ILIM > 650 mA` → verify `R_ILIM` value (`49.9 kΩ`) and upstream `5V_VBUS` bulk decoupling. |
| **8. Hub Port 4 Front `Magnetic Pogo Dock` & `DRV5032` `0 V`↔`5 V` Safety Check** *[Superseded by ADR-0012: locked 5-pin pinout is `Pin 1 = 5V`, `Pin 4 = GND`, `Pin 5 = POGO_DOCK_ID` resistive `10 kΩ` ADC window `1.35–1.95 V` / short `< 0.5 V` — superseding the legacy 4-pin `Pin 4 = +5V` + `DRV5032` steps here]* | 1. **Undocked:** Probe `Mill-Max 829` Pin 4 (`VBUS_P4`) with DMM; briefly bridge Pin 1 (`GND`) to Pin 4 (`+5V`) with tweezers.<br>2. **Reverse-Polarity Keying:** Approach with `OwO Pad` rotated `180°`.<br>3. **Docked:** Snap `OwO Pad` flush onto front dock (`X = ±16.5 mm` N52 magnets, `Z = 14.8 mm`), scoping `DRV5032` output, `VBUS_P4`, and `5V_VBUS`.<br>4. Ramp load on `VBUS_P4` to verify Port 4 `TPS2553DBVR` `~500 mA` current limit. | • **Undocked `VBUS_P4` = `0.00 V`** (`<50 mV`); deliberate pin short draws **`0 mA`**, zero spark, zero host event.<br>• Reversed Pad produces unmistakable **magnetic repulsion** before pins can touch.<br>• Docked snap trips `DRV5032` cleanly → `TPS2553` soft-starts `VBUS_P4` to **`+5.0 V`** with `5V_VBUS` dip **`<150 mV`** → `OwO Pad` enumerates on `USB2514B` Port 4 within `<1.5 s`.<br>• Port 4 `TPS2553` limits short at `~500 mA` without affecting Terminal or Port 1. | `VBUS_P4 > 0.1 V` while undocked or `DRV5032` fails to trigger through aluminum wall → verify magnet polarity (`N`-L / `S`-R vs. `S`-L / `N`-R), sensor orientation/sensitivity (`DRV5032FA`/`DU`), and `EN` logic polarity. |
| **9. `OwO Pad` Bring-Up & `TPS2116` / `TS3USB221A` Live USB-C↔Pogo Handoff (Zero-Backfeed Scope Check)** | 1. Cold short check + `5.00 V / 100 mA` smoke test on `OwO Pad` rear USB-C (`X = -26.0 mm, Z = 10.0 mm`). Verify `TPS7A2033` = `3.30 V ± 1.5%`, `12.000 MHz` crystal, ROM `RPI-RP2` UF2 mount, flash `vial-qmk` into `GD25Q16ETIGR`, verify 3× Kailh sockets + 6× `SK6812MINI-E` capped `≤150 mA`.<br>2. **4-Ch Oscilloscope Live Handoff Capture:** `Ch1 = VBUS_USBC (VIN1)`, `Ch2 = VBUS_POGO (VIN2)`, `Ch3 = 5V_SYS (VOUT)`, `Ch4 = TPS2116 ST (TS3USB221A S / RP2040 USB_SRC_DET)`. Run all 3 states + 10× live plug/unplug cycles of rear USB-C while docked on Terminal: | • **State A (Standalone USB-C only):** Exposed rear `Mill-Max 399` `VBUS_POGO` = **`0.00 V` (`<10 mV`)** — **ZERO backfeed** (RCB verified); `ST = HIGH (3.3 V)`; `TS3USB221A` routes `2D+/2D-`.<br>• **State B (Docked Pogo only):** `VBUS_USBC` = **`0.00 V` (`<10 mV`)** — **ZERO backfeed**; `ST = LOW (0 V)`; `TS3USB221A` routes `1D+/1D-`.<br>• **State C (Live Dual-Source Handoff — Docked ↔ +USB-C ↔ −USB-C):** `PR1` (`330k/100k`) switches cleanly at **`4.30 V`**; **zero reverse current (`<1 mA`)** or voltage spike on inactive source; `5V_SYS` droop **`<200 mV`** (zero `RP2040` brown-out reset); `RP2040` `USB_SRC_DET` ISR toggles `D+` pull-up off for **`50 ms`** and cleanly re-enumerates on the winning host (`10/10` cycles, zero stuck HID keys). | Any voltage **`>50 mV`** back-fed onto unpowered Pogo pads or USB-C VBUS, or `5V_SYS` droops `<4.2 V` causing `RP2040` reset → **FAIL**; inspect `TPS2116DRLR` `MODE=VIN1`, `PR1` divider (`330k/100k`), `10 µF` `VOUT` capacitance, and `ST` `10 kΩ` pull-up to `3.3 V`. |
| **10. 4-Hour Thermal & USB Current Soak Test** *(Assembled Enclosures)* | Assemble `OwO Terminal S1` + `OwO Pad` in production CNC 6061 aluminum + `C36000` brass `Weighted Base` + coplanar `Z = 4.5–6.7 mm` `Diffuser Rim`. Log inline USB-C meter + host telemetry for **4.0 continuous hours** running: 60 FPS animated `Avatar State` cycling to full-white `Status Card` (`0x51 = 0xFF`) every 60 s + Terminal `Ambient RGB` at max cap (`≤180 mA`) + docked `OwO Pad` RGB at max cap (`≤150 mA`) + `100 ms` Wire Protocol pings + periodic Wi-Fi scan burst.<br>*(Plus 15-min secondary peak check with `Wooting UwU Stealth` on Port 1 instead of `OwO Pad`.)* | • **Typical desktop current** (animated `Avatar State` + 60% RGB + docked Pad): **`<500 mA`** (`~340–460 mA` expected; safe even on 500 mA USB 2.0 hosts).<br>• **Worst-case peak sustained current** (100% white OLED + max-capped Terminal RGB + max-capped Pad RGB + Wi-Fi TX): **`<900 mA`** (`~650–780 mA` expected; comfortable margin inside 900 mA USB 3.0 & 1.5 A USB-C).<br>• **Secondary `UwU Stealth` on Port 1 peak:** `<1,100 mA` (within 1.5 A USB-C).<br>• **Thermal steady-state (`25 °C` ambient):** `LM27762DSSR` `ΔT ≤ +20 °C` (`<55 °C`), `TPS562201` `<65 °C`, `ESP32-S3` `<65 °C`, exterior CNC aluminum `<40 °C`.<br>• **Reliability:** **`0`** USB disconnects, **`0`** CRC errors, **`0`** AMOLED flicker/burn-in artifacts across 4 hours. | Typical draw `≥500 mA`, max sustained draw `≥900 mA`, any USB disconnect/reset, or exterior shell `>42 °C` → tune firmware RGB cap / verify `LM27762` GND thermal vias before freezing Rev A for 10-unit gift batch. |

### Expected Current Budget Reference (Speakerless v1 — `ADR-0010`)

| Load Component | Typical Desktop (mA @ 5 V) | Worst-Case Max (mA @ 5 V) | Enforcement Mechanism |
|---|---:|---:|---|
| `USB2514B` + `CP2102N` + `TPS562201` overhead | `~45 mA` | `~65 mA` | Hardware |
| `ESP32-S3-WROOM-1` (60 FPS QSPI DMA, Wi-Fi off / periodic TX) | `~110 mA` | `~210 mA` *(TX burst)* | Wi-Fi off by default |
| `2.41"` `RM690B0` AMOLED (`LM27762` + `TPS7A2033`, black bg vs. 100% white) | `~55 mA` | `~175 mA` *(2×72.4 mA + VCI)* | Emissive true-black UI |
| Terminal `Ambient RGB` (`6× SK6812MINI-E`) | `~80 mA` | **`≤180 mA`** *(hard cap ≤200 mA)* | `rgb_budget` + RMT driver |
| Docked `OwO Pad` (`RP2040` + `6× SK6812MINI-E` on Port 4) | `~95 mA` | **`≤175 mA`** *(RGB ≤150 mA + MCU)* | QMK `RGB_MATRIX_MAXIMUM_BRIGHTNESS` + `TPS2553` |
| **Combined Docked Pair (`OwO Terminal S1` + `OwO Pad`)** | **`~385 mA` (`<500 mA`)** | **`~805 mA` (`<900 mA`)** | **100% pass inside 500 mA typ / 900 mA max** |

---

## 3. 10-Unit Gift Batch QC Checklist (2-Minute Automated EOL Test)

Every gift pair (**Units `OWO-01` through `OWO-10`**) must pass this **`≤120-second` automated USB EOL script (`host/qc/owo_qc.py`)** plus cosmetic sign-off after final mechanical assembly (`~6–8 min/unit` zero-solder build) and before gift boxing.

### 3.1 Pre-QC Batch Flashing (Done Once Before Enclosure Close-Up or Immediately After)
1. Flash signed production release binary to `OwO Terminal` via `CP2102N` (`Port 3`) and verify SHA-256 boot banner.
2. Drag-and-drop signed `owo_pad_vial.uf2` onto `OwO Pad` (`RPI-RP2` drive) and verify Vial HID PID.
3. Place a reference 2.4 GHz bench Wi-Fi AP at a fixed `2.0 m` distance from the QC mat (SSID `OWO-QC-BENCH`, calibrated against Golden Unit `#01`).
4. Keep a reference `Wooting UwU Stealth` (or golden USB HID dongle) and a USB-C cable connected to the host PC on the QC mat.

### 3.2 Two-Minute Automated USB QC Script Flow (`python3 host/qc/owo_qc.py --unit OWO-01`)

| Time Window | Automated Check / Operator Action | Automated Assertion & Pass Criteria |
|---|---|---|
| **`0:00 – 0:15`**<br>**1. Hub, Ports & Idle Current** | Operator plugs **docked `OwO Terminal` + `OwO Pad`** into the QC station USB-C host cable (via inline logging power meter). | • `USB2514B` (`480 Mbps`) + Port 2 (`ESP32-S3` CDC) + Port 3 (`CP2102N`) + Port 4 (`OwO Pad` Vial HID) all enumerate in **`<3.0 s`**.<br>• `device.info` confirms exact release `fw_version`, `16 MB` Flash, `8 MB` PSRAM, unique MAC/serial.<br>• Idle USB current inside **`120–320 mA`**. |
| **`0:15 – 0:35`**<br>**2. AMOLED Visual & Timing** | Script streams diagnostic test patterns via `frame.push` / `card.show`: Solid **Red → Green → Blue → 100% White → True Black → 1-px Perimeter Alignment Frame**, and sweeps `0x51` brightness `20% → 100%`. | • Firmware reports `TE` lock **`59.5–60.5 Hz`** and `0` QSPI DMA errors.<br>• Inline meter confirms white-screen current step (`+60 to +160 mA`).<br>• **Operator (`Y/N` prompt):** Glass flush in `52.16 × 39.32 mm` CNC pocket, 1-px border fully visible (no bezel clipping / offset error), **0 dead/stuck pixels**, zero dust/lift on VHB tape. |
| **`0:35 – 0:50`**<br>**3. Coplanar `Ambient RGB` (`Z = 4.5–6.7 mm`)** | Script steps Terminal (`rgb.set`) and docked `OwO Pad` (Vial WebHID RGB sync) together through **Red → Green → Blue → Max-Capped White**, then verifies color match across the dock seam. | • Inline meter confirms Terminal full-white RGB delta **`≤200 mA`** and Pad full-white RGB delta **`≤150 mA`** (combined total `<850 mA`).<br>• **Operator (`Y/N` prompt):** All `6 + 6 = 12` LEDs lit, smooth diffusion through smoky PC `Diffuser Rim`, **laser-level unbroken light bar** across `Terminal ↔ Pad` seam with `0.0 mm` vertical step. |
| **`0:50 – 1:05`**<br>**4. Wi-Fi RSSI Through `-X` Diffuser Rim RF Window** | Script issues volatile diagnostic `wifi.scan` (RAM-only, never stored to NVS) targeting `OWO-QC-BENCH` @ `2.0 m` to verify `ESP32-S3-WROOM-1` antenna clearance inside the CNC 6061 aluminum enclosure. | • `OWO-QC-BENCH` detected with **`RSSI ≥ −68 dBm`** (and within **`±6 dB`** of Golden Unit `#01` baseline).<br>• Immediately shuts Wi-Fi radio back OFF (`esp_wifi_stop`). *(Catches misaligned PCB or shorted antenna keepout inside CNC shell.)* |
| **`1:05 – 1:20`**<br>**5. Rear Port 1 `UwU Stealth` Passthrough** | Script prompts operator: *"Plug reference UwU Stealth into Rear Port 1 (`X = +14 mm`)."* Waits up to `10 s`. | • `Wooting UwU Stealth` VID/PID (`0x31E3`) enumerates cleanly on `USB2514B` Port 1.<br>• Zero drop on Port 2/3/4 and total USB current stays `<1,100 mA`. Operator unplugs `UwU Stealth`. |
| **`1:20 – 1:40`**<br>**6. `Magnetic Pogo Dock`, `OwO Pad` Keys & Vial / Standalone USB-C** | 1. Operator pulls `OwO Pad` off front dock (`1 s`) → snaps flush back on.<br>2. Script prompts: *"Press Key 1, Key 2, Key 3"* (listens for HID scan codes + Vial protocol version query).<br>3. Operator plugs secondary QC USB-C cable into Pad's rear USB-C (`X = -26.0 mm`) for `3 s`, then unplugs while docked. | • Undock cleanly drops Port 4; re-dock snaps crisp (zero rock on `1.0 mm` CNC lip) and re-enumerates Port 4 in `<1.5 s`.<br>• Vial protocol version verified (`VIAL_PROTOCOL_VERSION ≥ 6`); **all 3 keys register cleanly once each** (no chatter, smooth `TTC Silent Bluish White V2` tactile feel, straight XDA PBT caps).<br>• Live rear USB-C plug/unplug triggers clean `TPS2116` handoff & `50 ms` re-enumeration with zero error. |
| **`1:40 – 2:00`**<br>**7. `Factory Wipe` & Gift-Ready Seal** | Script sends `system.factory_wipe` over Port 2, waits for clean reboot (`<4 s`), queries `device.info` + `config.get`, and writes `qc-logs/OWO-XX.json`. | • `wifi_configured == false`, `user_assets == 0`, `active_avatar == "idle"`, default soft `Ambient RGB` glowing.<br>• Script prints **`PASS — READY TO BOX`** with timestamp, serial, RSSI, and peak current. |

### 3.3 Final Mechanical & Gift-Box Inspection (30-Second Visual Check Before Sealing)
- [ ] **CNC Finish:** Bead-blasted matte-black anodized 6061-T6 shells (`OwO Terminal` `78×58×47 mm` w/ `6×` flank ribs & unbroken rear wall; `OwO Pad` `78×40×20 mm`) free of tooling chatter, anodize streaks, or dings.
- [ ] **Coplanar Plinth & Desk Stability:** `3.5 mm` satin-brass `C36000` `Weighted Base` skirts (`Z = 1.0–4.5 mm`) scratch-free; `1.0 mm` recessed matte-black silicone feet bonded flat (concealing all bottom Torx fasteners); zero wobble on glass surface plate.
- [ ] **Docked Alignment:** `78.0 × 98.0 × 47.0 mm` docked silhouette sits flush (`≤0.15 mm` width/height step across front `20.0 mm` seam; `Z = 4.5–6.7 mm` `Diffuser Rim` visually continuous).
- [ ] **Box Contents:** `OwO Terminal S1`, `OwO Pad` (`3× TTC Silent Bluish White V2` + matte-black XDA PBT caps), 1× braided USB-C host cable (plus optional short USB-C cable for detached Pad), and printed Quick-Start Card featuring the GitHub Pages **Web Configurator** QR/URL and 1-line **Mini MCP** Claude command.

### 3.4 10-Unit Gift Batch Sign-Off Sheet

| Unit ID | Serial / MAC | FW Rev | Display & TE (60 Hz) | Coplanar RGB (≤200 / ≤150 mA) | Wi-Fi RSSI (`≥−68 dBm`) | Port 1 `UwU` | Pad Keys + Vial + Handoff | Peak Current (`<900 mA`) | Factory Wipe | Final Verdict & Sign-Off |
|---|---|---|---|---:|---:|---|---|---:|---|---|
| `OWO-01` *(Golden)* | | | [ ] | mA | dBm | [ ] | [ ] | mA | [ ] | [ ] PASS / [ ] HOLD |
| `OWO-02` | | | [ ] | mA | dBm | [ ] | [ ] | mA | [ ] | [ ] PASS / [ ] HOLD |
| `OWO-03` | | | [ ] | mA | dBm | [ ] | [ ] | mA | [ ] | [ ] PASS / [ ] HOLD |
| `OWO-04` | | | [ ] | mA | dBm | [ ] | [ ] | mA | [ ] | [ ] PASS / [ ] HOLD |
| `OWO-05` | | | [ ] | mA | dBm | [ ] | [ ] | mA | [ ] | [ ] PASS / [ ] HOLD |
| `OWO-06` | | | [ ] | mA | dBm | [ ] | [ ] | mA | [ ] | [ ] PASS / [ ] HOLD |
| `OWO-07` | | | [ ] | mA | dBm | [ ] | [ ] | mA | [ ] | [ ] PASS / [ ] HOLD |
| `OWO-08` | | | [ ] | mA | dBm | [ ] | [ ] | mA | [ ] | [ ] PASS / [ ] HOLD |
| `OWO-09` | | | [ ] | mA | dBm | [ ] | [ ] | mA | [ ] | [ ] PASS / [ ] HOLD |
| `OWO-10` | | | [ ] | mA | dBm | [ ] | [ ] | mA | [ ] | [ ] PASS / [ ] HOLD |

### 3.5 Quick EOL Failure Triage (Quarantine Rules)
- **RSSI `< −74 dBm` (failing by `>6 dB` vs. Golden Unit):** Open base, inspect `ESP32-S3-WROOM-1` antenna clearance against `-X` polycarbonate `Diffuser Rim` (confirm no misaligned brass standoff or stray foil tape near antenna).
- **Port 4 Intermittent on Keypress:** Verify `1.0 mm` CNC front alignment lip is fully seated without burr interference and `Mill-Max 829` plungers compress freely (`~0.5–0.7 mm` working travel) against `Mill-Max 399` targets.
- **AMOLED Blank / Flicker After Assembly:** Check `FH35C-45S-0.3SHW(50)` back-flip actuator fully latched and FPC bend radius `≥1.0 mm` (never creased near glass COF bond); swap from `+20%` lot-matched spare panels if panel-level defect confirmed.
- **Any Pad Key Fails to Register:** Pop switch out of `Kailh CPG151101S11` hot-swap socket, check for bent MX pin (most common assembly issue), or inspect solder fillet on socket pad.
