# UWU-terminal v1 Technical Specification

Status: Draft v1.0 (locked architecture baseline)

## 1. Product Vision & Goals

**UWU-terminal** is an open-source visual and audio AI companion desktop terminal engineered to dock directly with a **Wooting UwU Stealth** (3-key Hall-effect keypad with RGB underglow) so the pair reads and feels like a tiny standalone desktop computer.

Primary goals:
1. **Gift-grade industrial design:** Machined matte-black anodized aluminum, weighted metal base, crisp 4:3 AMOLED, and warm passive-radiator Foley acoustics.
2. **Wooting-adoptable engineering:** Clean open-source architecture, Tier-1 multi-year component longevity, turnkey PCBWay manufacturability, and zero-install WebSerial configuration matching Wooting's product ethos.
3. **Zero-friction AI integration:** Open Wire Protocol plus a one-line-install **Mini MCP** server so Claude sessions and local scripts drive Avatar States, Status Cards, and Foley Clips directly.
4. **Zero-maintenance ownership:** No wall power brick, no physical buttons, no touchscreen, no on-device web server, and unbrickable USB recovery/Factory Wipe.

---

## 2. System Architecture

```mermaid
flowchart LR
    HOST["Host PC / Mac (USB-C Power + Data)"] --> HUB["Microchip USB2514B (4-Port USB 2.0 Hub)"]

    HUB -->|"Port 1 + TPS2553 + USBLC6-2SC6"| UWU["Recessed USB-C -> Wooting UwU Stealth"]
    HUB -->|"Port 2 (Native USB)"| MCU["ESP32-S3-WROOM-1-N16R8 (CDC / WebSerial / JTAG)"]
    HUB -->|"Port 3"| UART["Silicon Labs CP2102N (UART0 + DTR/RTS Auto-Reset)"]
    UART --> MCU

    HOST -->|"5V VBUS"| BUCK["TI TPS562201 (3.3V Buck)"]
    BUCK --> MCU
    BUCK --> DISP_PWR["Display Rails"]
    HOST -->|"5V VBUS"| AMP["Analog Devices MAX98357A (I2S Class-D, 3.2W @ 4Ω)"]
    HOST -->|"5V VBUS (≤200mA SW Cap)"| RGB["6x Addressable RGB LEDs (Diffuser Rim)"]

    MCU -->|"QSPI"| AMOLED["2.41-inch 600x450 RM690B0 AMOLED (Touch Unconnected)"]
    MCU -->|"I2S"| AMP
    MCU -->|"RMT GPIO"| LVL["TI SN74LV1T34 (3.3V->5V)"]
    LVL --> RGB
    AMP --> SPK["30-40mm High-Excursion Driver + Mini Passive Radiator"]
```

---

## 3. Electrical & Single Motherboard Specification

### 3.1 Modular Sub-Block Philosophy

All core electronics live on a **Single Motherboard** (4-layer FR-4, ENIG finish) to avoid fragile multi-PCB stacks unless a proven off-the-shelf adapter is strictly warranted (e.g., recessed USB-C coupling geometry if required mechanically).

The schematic and PCB layout are partitioned into four cleanly decoupled functional sub-blocks with explicit signal/power boundaries so a future revision can swap the display panel or audio amp without re-engineering the rest of the board:

| Sub-Block | Core Components | Clean Interface Boundary |
|---|---|---|
| **USB Hub & IO** | `Microchip USB2514B`, `TI TPS2553`, `ST USBLC6-2SC6` (×2), `Silicon Labs CP2102N` + auto-reset transistors, `TI TPS562201` | 5V VBUS, regulated 3.3V rail, USB2 D+/D− to MCU, UART0 TX/RX + `EN`/`GPIO0` |
| **MCU** | `Espressif ESP32-S3-WROOM-1-N16R8` (16 MB Flash, 8 MB PSRAM, integrated Wi-Fi/BLE antenna), internal Recovery Pads | QSPI bus, I2S bus, RMT RGB GPIO, USB D+/D−, UART0, reset/boot lines |
| **Display + Rails** | `RM690B0` 2.41" AMOLED FPC connector, display power rails/enable, reset/TE GPIOs | QSPI (`CS`, `CLK`, `D0–D3`), `RST`, `TE`, `PWR_EN`, 3.3V/5V input |
| **Audio I2S** | `Analog Devices MAX98357A`, gain/SD_MODE strapping, ferrite/EMI output filter, 2-pin speaker header | I2S (`BCLK`, `LRCLK`, `DOUT`), `SD_MODE`, 5V rail |
| **Ambient RGB (sub-circuit)** | `TI SN74LV1T34` 3.3V→5V level shifter, 6× `SK6812MINI-E` (or `WS2812B-2020`) LEDs, local decoupling | Single RMT GPIO (`RGB_DATA`), 5V VBUS, GND |

### 3.2 Tier-1 BOM Policy

- **Fewest unique parts:** Consolidate resistor and capacitor values aggressively.
- **Standard packages:** `0603` passives; `SOIC`, `QFN`, `SOT-23` ICs (no fine-pitch BGA or exotic wafer-level CSP).
- **Tier-1 longevity:** Core silicon strictly from high-stock Tier-1 manufacturers (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `ST`) sourceable through PCBWay turnkey assembly and open-source distributors 3+ years from v1 release.
- **MCU longevity:** `ESP32-S3-WROOM-1-N16R8` carries Espressif's 12-year longevity commitment and provides ample PSRAM (8 MB) for full-frame AMOLED double-buffering and Flash (16 MB) for avatars and uncompressed Foley `.wav` assets.

### 3.3 Power & USB Topology

- **Host-powered only:** UWU-terminal draws power exclusively from a host PC/Mac USB-C port. It is never designed for standalone wall-adapter operation.
- **Upstream USB-C:** 5.1 kΩ pulldowns on `CC1`/`CC2` for standard USB-C 5V sourcing, protected by `ST USBLC6-2SC6`.
- **Hub Port 1 (UwU Stealth pass-through):** Feeds a recessed downstream USB-C port via a `TI TPS2553` current-limited 5V distribution switch (programmed to protect upstream host ports against downstream faults while supporting full UwU Stealth RGB brightness) and `ST USBLC6-2SC6` ESD protection.
- **Hub Port 2 (ESP32-S3 Native USB):** Direct USB 2.0 connection for low-latency CDC/WebSerial Wire Protocol traffic and USB-JTAG debugging.
- **Hub Port 3 (Unbrickable Auto-Reset):** `Silicon Labs CP2102N` wired to `ESP32-S3` `UART0` plus standard dual-transistor `DTR`/`RTS` auto-reset into `EN` and `GPIO0`. Even if firmware crashes native USB or corrupts flash, the terminal remains 100% flashable and wipeable over the single host USB-C cable.
- **System 3.3V rail:** `TI TPS562201` synchronous buck regulator converts 5V VBUS cleanly for the ESP32-S3, USB hub, and logic rails.
- **Power budget target:** Stay comfortably within a 1.5A USB-C host port budget under typical combined load (UwU Stealth with RGB ~300–450 mA, ESP32-S3 + QSPI AMOLED ~250–350 mA, **Ambient RGB** software-capped ≤150–200 mA, MAX98357A burst Foley peaks ~300–500 mA with local bulk capacitance on 5V).

### 3.4 Zero External Controls

- **No physical buttons, switches, or touchscreen** on the exterior.
- Power state is binary: plugged in or unplugged.
- **Recovery Pads:** Three unpopulated internal test pads (`GND`, `EN`, `GPIO0`) are placed on the Single Motherboard strictly for bench recovery if hardware bring-up requires manual boot strapping.

### 3.5 Addressable RGB Sub-Circuit

- **Topology:** 4–8 addressable RGB LEDs (baseline: 6× reverse-mount `SK6812MINI-E`, or `WS2812B-2020` / `SK6812-3535`) powered from 5V VBUS with per-LED `100 nF` decoupling and local bulk capacitance.
- **Data path:** Driven by one dedicated `ESP32-S3` RMT-capable GPIO through a Tier-1 `TI SN74LV1T34` (`SOT-23-5`) 3.3V→5V single-gate level shifter (with `220 Ω` series damping and `10 kΩ` input pulldown to prevent boot-time flicker; diode-drop supply fallback permitted only for early breadboarding).
- **Software current cap:** Firmware enforces a strict global current/brightness cap of **≤150–200 mA** across all **Ambient RGB** modes so underglow never starves the docked UwU Stealth or `MAX98357A` Foley peaks.

---

## 4. Display Specification

- **Panel class:** Standard 2.4" desktop terminal scale.
- **Locked panel:** `2.41"` `600×450` (4:3 landscape) `RM690B0` QSPI AMOLED (~311 PPI, true-black emissive pixels, high contrast behind matte-black bezel).
- **Touch interface:** Physically unconnected; UWU-terminal is strictly non-touch to keep the glass clean and eliminate accidental inputs.
- **Early firmware prototyping:** Bring-up and initial graphics/protocol development run on an off-the-shelf **Waveshare 2.41" AMOLED dev board** before v1 Single Motherboard spins arrive.

---

## 5. Mechanical, Enclosure & Industrial Design

### 5.1 Materials & Finish (PCBWay Turnkey)

- **Production main housing:** CNC-machined 6061 aluminum, fine bead-blasted, matte-black anodized to harmonize visually with the matte-black **Wooting UwU Stealth** (`75 × 57 × 27 mm`) and reflect/frame its RGB underglow cleanly.
- **Early structural prototypes:** MJF PA12 black nylon (PCBWay) for rapid dimensional, acoustic, and Hidden Coupling iteration before committing CNC tooling.
- **Weighted Base:** CNC-machined brass or stainless steel bottom plate adding low-center-of-gravity heft so pressing the docked UwU Stealth never shifts the unit.
- **Diffuser Rim:** Thin smoky-translucent polycarbonate rim/base diffuser (or rear light-pipe) sandwiched between the anodized aluminum shell and **Weighted Base**, matching the Wooting UwU Stealth's rear diffuser aesthetic and casting uniform **Ambient RGB** underglow onto the desk without breaking the **Sealed Acoustic Chamber**.
- **Desk interface:** Custom recessed matte-black silicone foot pad bonded flush into the Weighted Base.

### 5.2 Hidden Coupling & Concept Validation

- **Hidden Coupling:** Recessed USB-C mechanical and electrical interface docking the UwU Stealth directly to UWU-terminal with no exposed loop cable.
- **RF clearance:** Enclosure design preserves an unobstructed RF window or non-shielded aperture aligned with the `ESP32-S3-WROOM-1` PCB antenna for optional Wi-Fi/BLE.
- **Validation path:** Final form factor, viewing angle, **Diffuser Rim** underglow framing, and Hidden Coupling mechanics will be narrowed through **8 distinct concept prototypes** followed by dedicated mechanical prototypes before CNC sign-off.

---

## 6. Acoustic Specification

- **Amplifier:** `Analog Devices MAX98357A` filterless I2S Class-D mono amp (up to 3.2W into 4Ω at 5V, soft-clipping, no I2C configuration required).
- **Driver:** Quality 30–40 mm high-excursion 4Ω full-range micro-driver (target vendors: Tang Band, Dayton Audio, or PUI Audio).
- **Enclosure acoustics:** Airtight **Sealed Acoustic Chamber** integrated into the housing and tuned with a matching miniature passive radiator to extend low-mid warmth and eliminate tinny "smart speaker / buzzer" timbre on Foley Clips.
- **Isolation:** Elastomeric gasket/mounting decouples driver vibration from the CNC housing and desk surface.

---

## 7. Firmware Specification

Target MCU: `ESP32-S3-WROOM-1-N16R8` (16 MB Flash, 8 MB Octal PSRAM).

Core modules:
1. **Display engine:** QSPI DMA driver for `RM690B0` (600×450, 16-bit RGB565), double-buffered in PSRAM, targeting smooth 60 FPS Avatar State animations and crisp anti-aliased Status Cards.
2. **Foley audio engine:** I2S DMA playback of PCM `.wav` Foley Clips stored in Flash (or streamed/cached over USB) with non-blocking mixing, soft fade-in/out to prevent clicks, and host-configurable volume.
3. **Ambient RGB engine:** Non-blocking ESP32-S3 RMT driver for the 4–8 addressable LEDs with a hard software current cap (**≤150–200 mA**), supporting **Avatar State**-reactive modes (idle breathe, thinking pulse, success, error), static/gradient colors, and UwU Stealth RGB matching.
4. **Wire Protocol handler:** Runs over ESP32-S3 native USB CDC (`Port 2`) with framed commands, checksums/framing resilience, and structured acknowledgements.
5. **Asset & config storage:** Dedicated LittleFS/SPIFFS asset partition for avatars and Foley Clips plus NVS for user preferences (including RGB mode/brightness) and optional Wi-Fi credentials (Wi-Fi radio stays off unless explicitly configured).
6. **Factory Wipe routine:** Single command erases NVS user config, Wi-Fi credentials, and user asset partition, restoring stock gift-ready Avatar States, Ambient RGB defaults, and Foley Clips, then reboots cleanly.
7. **Explicit non-goal:** Firmware MUST NOT host a Wi-Fi captive portal or embedded HTTP web server.

---

## 8. Open Wire Protocol

UWU-terminal exposes a clean, documented, hackable serial protocol over USB CDC so both official tooling and community scripts can control it.

Required v1 command capabilities:
- `device.info` / `device.ping`: Firmware version, hardware rev, storage free space, active Avatar State, volume.
- `avatar.set`: Switch active **Avatar State** (e.g., `idle`, `thinking`, `working`, `happy`, `alert`, `sleeping`) with optional mood parameters or duration.
- `anim.play`: Trigger a one-shot animation or custom uploaded sprite/loop.
- `card.show` / `card.clear`: Render structured **Status Cards** (title, body lines, progress bar, accent color, monospace terminal snippet).
- `frame.push`: Stream raw/compressed framebuffers (RGB565 / RLE / QOI) for custom graphics, shaders, or community apps.
- `foley.play`: Trigger a stored **Foley Clip** by ID/name with optional volume/pitch override.
- `rgb.set`: Configure **Ambient RGB** underglow (`follow_avatar`, `breathe`, `pulse`, `solid`, `uwu_match`, `off`), RGB color/palette, animation speed, and brightness (clamped to the ≤150–200 mA current budget).
- `asset.upload` / `asset.list` / `asset.delete`: Manage avatar packs and `.wav` Foley Clips in Flash.
- `config.get` / `config.set`: Brightness, volume, Ambient RGB defaults, default idle state, optional Wi-Fi credentials.
- `system.factory_wipe`: Execute full **Factory Wipe**.

Exact binary/COBS framing and schema will be finalized during firmware prototyping and documented in `docs/PROTOCOL.md`.

---

## 9. Web Configurator (GitHub Pages)

Modeled directly after Wooting's no-install browser experience:
- **Hosting:** Static web application hosted on **GitHub Pages** (built from `host/web/`).
- **Transport:** Browser **WebSerial API** (Chromium-based browsers).
- **No ESP32 web server:** Zero captive portal, zero on-device HTML/JS serving.
- **Capabilities:**
  - Live preview and customization of Avatar States, Status Card themes, and **Ambient RGB** underglow (Avatar State reactivity, static/animated presets, or UwU Stealth RGB matching).
  - Upload, audition, and assign Foley `.wav` Clips; adjust master volume, AMOLED brightness, and underglow brightness cap.
  - Optional Wi-Fi configuration (disabled by default).
  - One-click firmware updates directly from GitHub Releases (using `esptool-js` over the `CP2102N` Unbrickable Auto-Reset port).
  - One-click **Factory Wipe** (clears user data/Wi-Fi and optionally reflashes stock release image for re-gifting).

---

## 10. Mini MCP Server

- **Purpose:** Lets Claude sessions (and other MCP-compatible agents) drive UWU-terminal visuals and audio natively during coding, research, and agent runs.
- **Distribution:** Lightweight package installable via a **one-line Claude command pointing at a GitHub URL** (e.g., `claude mcp add uwu-terminal -- <runner> github:constdecimalserrno/uwu-terminal...`).
- **Transport:** Auto-discovers UWU-terminal over USB serial (by USB VID/PID or Wire Protocol handshake) with graceful no-op/error reporting when unplugged.
- **Core MCP tools:**
  - `set_avatar_state(state, subtitle?)`
  - `set_ambient_rgb(mode, color?, brightness?)`
  - `show_status_card(title, lines, progress?, accent?)`
  - `play_foley(clip, volume?)`
  - `clear_card()`
  - `get_terminal_status()`

---

## 11. Toolchain, Fabrication & Open-Source Deliverables

- **ECAD / MCAD:** Autodesk Fusion 360 + Fusion Electronics (EAGLE), assisted via MCP servers (`groundplane-studio/fusion-electronics-mcp` and `AutodeskFusion360/FusionMCPSample`).
- **Committed hardware artifacts (`hardware/`):**
  - Native CAD/ECAD sources: `.fsch`, `.fbrd`, `.f3d`
  - Interchange formats: `.step` assemblies/parts, schematic PDFs
  - Turnkey PCBWay manufacturing pack: Gerbers, drill files, centroid/CPL, BOM CSV, CNC/MJF drawings & finish specs
- **Repository layout:** `hardware/`, `firmware/`, `host/`, `docs/`.
- **Licensing:**
  - Hardware (`hardware/`): **CERN-OHL-P v2** (`LICENSE-HARDWARE`)
  - Software, firmware, host tooling (`firmware/`, `host/`): **MIT** (`LICENSE-SOFTWARE`)
