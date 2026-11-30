# OwO Terminal & OwO Pad — v1 Technical Specification

Status: Draft v1.2 (locked architecture baseline — updated per ADR-0008)

## 1. Product Vision & Goals

**OwO** is an open-source visual and audio AI companion desktop hardware family comprising:
- **OwO Terminal:** A desktop AMOLED + Foley audio AI companion terminal with an integrated 4-port USB 2.0 hub and **Ambient RGB** underglow.
- **OwO Pad:** A matching CNC matte-black detachable 3-key hot-swap mechanical companion keypad that snaps magnetically onto the front of **OwO Terminal** with zero cables—or detaches anywhere on the desk over its own rear USB-C port.

Together they read and feel like a single miniature desktop computer, while **OwO Terminal**'s rear Hub Port 1 USB-C remains **100% backwards-compatible** with a **Wooting UwU Stealth** or any standard USB-C peripheral.

Primary goals:
1. **Gift-grade industrial design:** Matching CNC bead-blasted matte-black anodized aluminum housings, **Weighted Bases**, smoky polycarbonate **Diffuser Rims**, a crisp 2.41" 4:3 AMOLED, warm passive-radiator Foley acoustics, and quiet tactile hot-swap switches.
2. **Productizable open-source engineering:** Clean modular architecture, Tier-1 multi-year component longevity, turnkey PCBWay manufacturability, and a zero-install GitHub Pages **Web Configurator**.
3. **Zero-friction AI integration:** Open **Wire Protocol** plus a one-line-install **Mini MCP** server so Claude sessions and local scripts drive **Avatar States**, **Status Cards**, **Ambient RGB**, and **Foley Clips** directly.
4. **Zero-maintenance ownership:** Single host USB-C cable (no wall power brick), zero external buttons or touchscreen on **OwO Terminal**, no on-device web server, and unbrickable USB recovery/**Factory Wipe**.

---

## 2. System Architecture

```mermaid
flowchart LR
    HOST["Host PC / Mac (USB-C Power + Data)"] --> HUB["Microchip USB2514B (4-Port USB 2.0 Hub)"]

    HUB -->|"Port 1 + TPS2553 + USBLC6-2SC6"| REAR_USB["Rear USB-C -> Wooting UwU Stealth / USB-C Peripheral"]
    HUB -->|"Port 2 (Native USB)"| MCU["ESP32-S3-WROOM-1-N16R8 (CDC / WebSerial / JTAG)"]
    HUB -->|"Port 3"| UART["Silicon Labs CP2102N (UART0 + DTR/RTS Auto-Reset)"]
    HUB -->|"Port 4 + TPS2553 + USBLC6-2SC6"| POGO["Front 4-Pin Magnetic Pogo Dock (5V, D-, D+, GND)"]
    UART --> MCU
    POGO -->|"Zero-Cable Snap-On"| PAD["OwO Pad (3-Key 5-Pin MX Hot-Swap + Own Rear USB-C)"]

    HOST -->|"5V VBUS"| BUCK["TI TPS562201 (3.3V Buck)"]
    BUCK --> MCU
    BUCK --> DISP_PWR["Display Rails (LM27762 + TPS7A2033)"]
    HOST -->|"5V VBUS (TPS2553 Soft-Start)"| AMP["Analog Devices MAX98357A (I2S Class-D, 3.2W @ 4Ω)"]
    HOST -->|"5V VBUS (<=200mA SW Cap)"| RGB["6x Addressable RGB LEDs (Diffuser Rim)"]

    MCU -->|"QSPI"| AMOLED["2.41-inch 600x450 RM690B0 AMOLED (Touch Unconnected)"]
    MCU -->|"I2S"| AMP
    MCU -->|"RMT GPIO"| LVL["TI SN74LV1T34 (3.3V->5V)"]
    LVL --> RGB
    AMP --> SPK["30-40mm High-Excursion Driver + Mini Passive Radiator"]
```

---

## 3. OwO Terminal Electrical & Single Motherboard Specification

### 3.1 Modular Sub-Block Philosophy

All core **OwO Terminal** electronics live on a **Single Motherboard** (4-layer FR-4, ENIG finish) to avoid fragile multi-PCB stacks unless a strictly warranted mechanical interface (such as a front magnetic pogo carrier/header) is required.

The schematic and PCB layout are partitioned into cleanly decoupled functional sub-blocks with explicit signal/power boundaries so a future revision can swap the display panel or audio amp without re-engineering the rest of the board:

| Sub-Block | Core Components | Clean Interface Boundary |
|---|---|---|
| **USB Hub & IO** | `Microchip USB2514B`, `TI TPS2553` (×3: Port 1 rear USB-C, Port 4 front Magnetic Pogo Dock, audio soft-start), `ST USBLC6-2SC6` (×3: upstream, Port 1, Port 4), `Silicon Labs CP2102N` + auto-reset transistors, `TI TPS562201`, front 4-pin Magnetic Pogo Dock header | 5V VBUS, regulated 3.3V rail, USB2 D+/D− to MCU, UART0 TX/RX + `EN`/`GPIO0`, Port 1 rear USB-C, Port 4 front pogo (`5V`, `D-`, `D+`, `GND`) |
| **MCU** | `Espressif ESP32-S3-WROOM-1-N16R8` (16 MB Flash, 8 MB PSRAM, integrated Wi-Fi/BLE antenna), internal Recovery Pads | QSPI bus, I2S bus, RMT RGB GPIO, USB D+/D−, UART0, reset/boot lines |
| **Display + Rails** | `RM690B0` 2.41" AMOLED FPC connector (`FH35C-45S-0.3SHW(50)`), `TI LM27762DSSR` (`±3.6 V`), `TI TPS7A2033PDBVR` (`3.3 V`), reset/TE GPIOs | QSPI (`CS`, `CLK`, `D0–D3`), `RST`, `TE`, `PWR_EN`, 3.3V/5V input |
| **Audio I2S** | `Analog Devices MAX98357A`, gain/SD_MODE strapping, `TPS2553` soft-start + `470 µF` reservoir, ferrite/EMI output filter, 2-pin speaker header | I2S (`BCLK`, `LRCLK`, `DOUT`), `SD_MODE`, 5V rail |
| **Ambient RGB (sub-circuit)** | `TI SN74LV1T34` 3.3V→5V level shifter, 6× `SK6812MINI-E` (or `WS2812B-2020`) LEDs, local decoupling | Single RMT GPIO (`RGB_DATA`), 5V VBUS, GND |

### 3.2 Tier-1 BOM Policy

- **Fewest unique parts:** Consolidate resistor, capacitor, and protection IC part numbers aggressively (e.g., Port 4 Magnetic Pogo Dock reuses the exact same `TPS2553DBVR` and `USBLC6-2SC6` MPNs—zero new unique silicon).
- **Standard packages:** `0603` passives; `SOIC`, `QFN`, `SOT-23` ICs (no fine-pitch BGA or exotic wafer-level CSP).
- **Tier-1 longevity:** Core silicon strictly from high-stock Tier-1 manufacturers (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `ST`, `Hirose`) sourceable through PCBWay turnkey assembly and open-source distributors 3+ years from v1 release.
- **MCU longevity:** `ESP32-S3-WROOM-1-N16R8` carries Espressif's 12-year longevity commitment and provides ample PSRAM (8 MB) for full-frame AMOLED double-buffering and Flash (16 MB) for avatars and uncompressed Foley `.wav` assets.

### 3.3 Power & USB Topology

- **Host-powered only:** **OwO Terminal** draws power exclusively from a host PC/Mac USB-C port. It is never designed for standalone wall-adapter operation.
- **Upstream USB-C:** 5.1 kΩ pulldowns on `CC1`/`CC2` for standard USB-C 5V sourcing, protected by `ST USBLC6-2SC6`.
- **Hub Port 1 (Rear downstream USB-C — UwU Stealth / Peripheral Compatibility):** Feeds a rear downstream USB-C port via a `TI TPS2553` current-limited 5V distribution switch and `ST USBLC6-2SC6` ESD protection. Keeps 100% backwards-compatibility with a **Wooting UwU Stealth** (using a clean underside pass-through groove if routed beneath the terminal) or any standard USB-C keypad/peripheral.
- **Hub Port 2 (ESP32-S3 Native USB):** Direct USB 2.0 connection for low-latency CDC/WebSerial **Wire Protocol** traffic and USB-JTAG debugging.
- **Hub Port 3 (Unbrickable Auto-Reset):** `Silicon Labs CP2102N` wired to `ESP32-S3` `UART0` plus standard dual-transistor `DTR`/`RTS` auto-reset into `EN` and `GPIO0`. Even if firmware crashes native USB or corrupts flash, the terminal remains 100% flashable and wipeable over the single host USB-C cable.
- **Hub Port 4 (Front 4-Pin Magnetic Pogo Dock — OwO Pad):** Utilizes the fourth `USB2514B` downstream port to drive a front-mounted 4-pin **Magnetic Pogo Dock** (`5V`, `D-`, `D+`, `GND`), independently protected by a shared-MPN `TI TPS2553` current-limited switch and `ST USBLC6-2SC6` ESD array (zero new unique IC silicon). Lets **OwO Pad** snap flush onto the front of **OwO Terminal** with zero cables.
- **System 3.3V rail:** `TI TPS562201` synchronous buck regulator converts 5V VBUS cleanly for the ESP32-S3, USB hub, and logic rails.
- **Power budget target:** Stay comfortably within a 1.5A USB-C host port budget under typical combined load (one docked keypad—**OwO Pad** on Port 4 or **UwU Stealth** on Port 1—~200–450 mA with RGB, ESP32-S3 + QSPI AMOLED ~250–350 mA, **Ambient RGB** software-capped ≤150–200 mA, MAX98357A burst Foley peaks ~300–500 mA buffered by the `TPS2553` soft-started `470 µF` bulk cap).

### 3.4 Zero External Controls

- **No physical buttons, switches, or touchscreen** on the exterior of **OwO Terminal**.
- Power state is binary: plugged in or unplugged.
- **Recovery Pads:** Three unpopulated internal test pads (`GND`, `EN`, `GPIO0`) are placed on the **Single Motherboard** strictly for bench recovery if hardware bring-up requires manual boot strapping.

### 3.5 Addressable RGB Sub-Circuit

- **Topology:** 4–8 addressable RGB LEDs (baseline: 6× reverse-mount `SK6812MINI-E`, or `WS2812B-2020` / `SK6812-3535`) powered from 5V VBUS with per-LED `100 nF` decoupling and local bulk capacitance.
- **Data path:** Driven by one dedicated `ESP32-S3` RMT-capable GPIO through a Tier-1 `TI SN74LV1T34` (`SOT-23-5`) 3.3V→5V single-gate level shifter (with `220 Ω` series damping and `10 kΩ` input pulldown to prevent boot-time flicker; diode-drop supply fallback permitted only for early breadboarding).
- **Software current cap:** Firmware enforces a strict global current/brightness cap of **≤150–200 mA** across all **Ambient RGB** modes so underglow never starves the docked **OwO Pad** / **UwU Stealth** or `MAX98357A` Foley peaks.

---

## 4. Display Specification

- **Panel class:** Standard 2.4" desktop terminal scale.
- **Locked panel:** `2.41"` `600×450` (4:3 landscape) `RM690B0` QSPI AMOLED (`BOE B024JMV-N50-6DP0` / `GDOJ024C45`, ~311 PPI, true-black emissive pixels, high contrast behind matte-black bezel).
- **Touch interface:** Physically unconnected; **OwO Terminal** is strictly non-touch to keep the glass clean and eliminate accidental inputs.
- **Early firmware prototyping:** Bring-up and initial graphics/protocol development run on an off-the-shelf **Waveshare 2.41" AMOLED dev board** before v1 **Single Motherboard** spins arrive.

---

## 5. Mechanical, Enclosure & Industrial Design

### 5.1 Locked Industrial Design Envelope — Cyberdeck Wedge (ADR-0008)

The v1 mechanical envelope locks **Concept B — Cyberdeck Wedge** (`docs/adr/0008-cyberdeck-wedge-industrial-design.md`, `docs/mockups/02-cyberdeck-wedge/`):

- **OwO Terminal dimensions:** `78.0 mm` (W) × `86.0 mm` (D) × `20.0 mm` front → `58.0 mm` rear (H), rising along a `35.0°` reclined display plane (`66.25 mm` slope) to a flat `58.0 mm` rear crown (`Y = 55.07–86.0 mm`).
- **Combined docked footprint:** Mates flush at its `20.0 mm` front dock wall to **OwO Pad** (`75.0 × 56.6 × 20.0 mm`, `28.2 mm` XDA keycap tops) for a continuous `78.0 × 142.6 × 58.0 mm` desktop wedge; bottom edge of the AMOLED cover glass sits at `Z = 29.43 mm` to clear the keycaps at desk eye levels.
- **Display & flank detailing:** `51.56 × 38.72 mm` cover glass inset flush into a `0.65 mm` CNC pocket on the `35.0°` deck; precision-milled horizontal CNC flank ribs (`2.0 mm` tall × `1.6 mm` deep stadium slots, `4.7 mm` pitch, `≥ 2.0 mm` internal backing wall); zero external buttons, switches, or knobs.
- **Horizontal motherboard & sealed acoustic cavity:** A flat lower PCB bay (`~68 × 72 × 7.5 mm` envelope) sits beneath an airtight acoustic isolation bulkhead, leaving `~112 cm³` (`110–115 cm³` / `0.112 L`, inside the `0.10–0.15 L` `DMA45-4` + passive radiator band) behind a 16-slot CNC rear acoustic grille (`Z = 22.0–50.0 mm`), with `2×` recessed rear USB-C ports at `X = ±14.0 mm, Z = 12.6 mm`.

### 5.2 Materials & Finish (PCBWay Turnkey)

- **Production main housings (OwO Terminal & OwO Pad):** CNC-machined 6061-T6 aluminum, fine bead-blasted, Type II matte-black anodized so both halves share one cohesive cyberdeck aesthetic and also harmonize with the matte-black **Wooting UwU Stealth** (`75.00 × 56.60 × 20.00 mm`).
- **Early structural prototypes:** MJF PA12 black nylon (PCBWay) for rapid dimensional, acoustic (`DMA58-PR` vs. `DMA45-PR` rear-wall fitment), and **Hidden Coupling** / **Magnetic Pogo Dock** iteration before committing CNC tooling.
- **Weighted Base:** CNC-machined `C36000` satin-brass (or stainless steel) bottom plate (`4.5 mm` thick on **OwO Terminal** with `1.0 mm` bottom / `0.55 mm` top chamfers; `3.5 mm` on **OwO Pad**) adding low-center-of-gravity heft so keypresses never shift the docked assembly.
- **Diffuser Rim:** Thin smoky-translucent polycarbonate rim (`2.5 mm` high, `76.8 × 84.8 mm` on **OwO Terminal** with `0.6 mm` inset architectural reveal; `2.2 mm` on **OwO Pad**) sandwiched between the anodized aluminum shell and **Weighted Base**, casting uniform **Ambient RGB** underglow onto the desk without breaking the **Sealed Acoustic Chamber**.
- **Desk interface:** Custom recessed matte-black silicone foot pad (`1.0 mm` desk gap) bonded flush into the **Weighted Base**, concealing bottom M2.5 fasteners.

### 5.3 Hidden Coupling & Magnetic Pogo Dock

- **Front Magnetic Pogo Dock (OwO Pad primary):** `1.0 mm` recessed front CNC alignment step (`73.4 × 10.6 mm`) and `Z = 14.8 mm` docking centerline housing opposing `Ø6.0 mm` N52 alignment magnets (`X = ±22.0 mm`) and a 4-pin spring-loaded `Mill-Max` pogo header (`5V`, `D-`, `D+`, `GND`, `2.54 mm` pitch, Hub Port 4) that snaps **OwO Pad** flush against **OwO Terminal** with zero visible cables and zero connector strain during typing.
- **Rear Hub Port 1 USB-C (UwU Stealth & generic USB-C compatibility):** Rear downstream USB-C port (`X = +14.0 mm, Z = 12.6 mm`) paired with an optional clean underside cable pass-through groove so a **Wooting UwU Stealth** (or any third-party USB-C keypad/peripheral) can dock neatly in front of **OwO Terminal**.
- **RF clearance:** Enclosure design preserves an unobstructed RF window or non-shielded aperture aligned with the `ESP32-S3-WROOM-1` PCB antenna for optional Wi-Fi/BLE.
- **Prototyping & DFM reference:** Parametric geometry and datum coordinates live in `docs/mockups/02-cyberdeck-wedge/` (`NOTES.md` and `hardware/mockups/02-cyberdeck-wedge/build_mockup.py`), progressing through MJF PA12 mechanical verification in `#8` before CNC sign-off.

---

## 6. Acoustic Specification

- **Amplifier:** `Analog Devices MAX98357A` filterless I2S Class-D mono amp (up to 3.2W into 4Ω at 5V, strapped to `6 dB` gain, soft-clipping, no I2C configuration required).
- **Driver:** Quality 30–40 mm high-excursion 4Ω full-range micro-driver (baseline: Dayton Audio `DMA45-4`; slim DigiKey/Mouser Tier-1 alt: PUI `AS03604MR-N50-R`).
- **Enclosure acoustics:** Airtight `150 cm³` **Sealed Acoustic Chamber** integrated into the housing and tuned with a matching miniature passive radiator (baseline: Dayton Audio `DMA58-PR` / compact `DMA45-PR`; PUI alt: `APR050SO-R`) to extend low-mid warmth and eliminate tinny "smart speaker / buzzer" timbre on **Foley Clips**.
- **Isolation:** Elastomeric gasket/mounting decouples driver vibration from the CNC housing and desk surface.

---

## 7. OwO Pad Companion Keypad Specification

**OwO Pad** is the sibling 3-key mechanical companion keypad engineered to dock seamlessly with **OwO Terminal** or operate standalone anywhere on the desk. Full electrical architecture, MCU selection, pogo/USB-C dual-source protection/muxing, and switch acoustic recommendations are tracked in `docs/research/owo-pad-architecture.md`.

### 7.1 Industrial Design & Materials

- **Cohesive family aesthetic:** CNC bead-blasted matte-black anodized 6061 aluminum upper shell, CNC brass or stainless steel **Weighted Base**, flush recessed matte-black silicone desk pad, and a smoky-translucent polycarbonate **Diffuser Rim** matching **OwO Terminal**'s underglow profile.
- **Zero-cable docked silhouette:** Front-to-back height, chamfer angle, width, and **Diffuser Rim** alignment mate cleanly against **OwO Terminal**'s front docking face so the docked pair reads as one sculpted miniature computer.

### 7.2 Dual-Mode Connectivity (Snap-On + Standalone)

- **Snap-on docked mode (zero cables):** Rear-mounted flush 4-pin gold-plated pogo contact pads (`5V`, `D-`, `D+`, `GND`) flanked by recessed N52 alignment magnets snap onto **OwO Terminal**'s front Hub Port 4 **Magnetic Pogo Dock**.
- **Standalone detached mode:** Dedicated rear USB-C receptacle (with `5.1 kΩ` CC pulldowns and `ST USBLC6-2SC6` ESD protection) lets **OwO Pad** run independently anywhere on the desk as a standalone 3-key USB HID keypad.
- **Safe source arbitration:** Power and USB data paths between the rear pogo pads and rear USB-C port must prevent back-feeding and stub reflections when switching modes (exact circuit defined in `docs/research/owo-pad-architecture.md`).

### 7.3 Switches, Hot-Swap & Acoustics

- **Hot-swap sockets:** 3× **5-pin MX hot-swap sockets (`Kailh CPG151101S11`)** so recipients can freely swap any 3-pin or 5-pin MX-compatible switches and keycaps without soldering.
- **Stock switch feel:** Ships stock with a **high-quality quiet tactile** MX switch paired with understated matte-black keycaps (specific switch candidates evaluated in `docs/research/owo-pad-architecture.md`).
- **Lighting:** Addressable RGB underglow (through the smoky **Diffuser Rim**) plus optional per-key accent LEDs, current-budgeted to coexist cleanly with **OwO Terminal** on a single host USB-C port.

### 7.4 Firmware & Zero-Install Web Configurator

- **USB HID standard:** Enumerates cleanly as a standard USB HID keyboard/media/macro keypad (plus WebHID/WebSerial configuration interface) on macOS, Windows, and Linux with zero drivers.
- **Web Configurator:** Configured directly in the shared GitHub Pages **Web Configurator** (keymaps, layers, macros, and RGB synchronization with **OwO Terminal**—never an on-device web server).

---

## 8. OwO Terminal Firmware Specification

Target MCU: `ESP32-S3-WROOM-1-N16R8` (16 MB Flash, 8 MB Octal PSRAM).

Core modules:
1. **Display engine:** QSPI DMA driver for `RM690B0` (600×450, 16-bit RGB565), double-buffered in PSRAM, targeting smooth 60 FPS **Avatar State** animations and crisp anti-aliased **Status Cards**.
2. **Foley audio engine:** I2S DMA playback of PCM `.wav` **Foley Clips** stored in Flash (or streamed/cached over USB) with non-blocking mixing, 85 Hz HPF DSP, soft fade-in/out to prevent clicks, and host-configurable volume.
3. **Ambient RGB engine:** Non-blocking ESP32-S3 RMT driver for the 4–8 addressable LEDs with a hard software current cap (**≤150–200 mA**), supporting **Avatar State**-reactive modes (idle breathe, thinking pulse, success, error), static/gradient colors, and **OwO Pad** / **UwU Stealth** RGB sync.
4. **Wire Protocol handler:** Runs over ESP32-S3 native USB CDC (`Port 2`) with framed commands, checksums/framing resilience, and structured acknowledgements.
5. **Asset & config storage:** Dedicated LittleFS/SPIFFS asset partition for avatars and **Foley Clips** plus NVS for user preferences (including RGB mode/brightness) and optional Wi-Fi credentials (Wi-Fi radio stays off unless explicitly configured).
6. **Factory Wipe routine:** Single command erases NVS user config, Wi-Fi credentials, and user asset partition, restoring stock gift-ready **Avatar States**, **Ambient RGB** defaults, and **Foley Clips**, then reboots cleanly.
7. **Explicit non-goal:** Firmware MUST NOT host a Wi-Fi captive portal or embedded HTTP web server.

---

## 9. Open Wire Protocol

**OwO Terminal** exposes a clean, documented, hackable serial protocol over USB CDC so both official tooling and community scripts can control it.

Required v1 command capabilities:
- `device.info` / `device.ping`: Firmware version, hardware rev, storage free space, active **Avatar State**, volume.
- `avatar.set`: Switch active **Avatar State** (e.g., `idle`, `thinking`, `working`, `happy`, `alert`, `sleeping`) with optional mood parameters or duration.
- `anim.play`: Trigger a one-shot animation or custom uploaded sprite/loop.
- `card.show` / `card.clear`: Render structured **Status Cards** (title, body lines, progress bar, accent color, monospace terminal snippet).
- `frame.push`: Stream raw/compressed framebuffers (RGB565 / RLE / QOI) for custom graphics, shaders, or community apps.
- `foley.play`: Trigger a stored **Foley Clip** by ID/name with optional volume/pitch override.
- `rgb.set`: Configure **Ambient RGB** underglow (`follow_avatar`, `breathe`, `pulse`, `solid`, `pad_sync`, `uwu_match`, `off`), RGB color/palette, animation speed, and brightness (clamped to the ≤150–200 mA current budget).
- `asset.upload` / `asset.list` / `asset.delete`: Manage avatar packs and `.wav` **Foley Clips** in Flash.
- `config.get` / `config.set`: Brightness, volume, **Ambient RGB** defaults, default idle state, optional Wi-Fi credentials.
- `system.factory_wipe`: Execute full **Factory Wipe**.

Exact binary/COBS framing and schema will be finalized during firmware prototyping and documented in `docs/PROTOCOL.md`.

---

## 10. Web Configurator (GitHub Pages)

Modeled directly after Wooting's no-install browser experience:
- **Hosting:** Static web application hosted on **GitHub Pages** (built from `host/web/`).
- **Transport:** Browser **WebSerial API** (for **OwO Terminal**) and **WebHID / WebSerial** (for **OwO Pad**) in Chromium-based browsers.
- **No on-device web server:** Zero captive portal, zero on-device HTML/JS serving on either **OwO Terminal** or **OwO Pad**.
- **OwO Terminal capabilities:**
  - Live preview and customization of **Avatar States**, **Status Card** themes, and **Ambient RGB** underglow (**Avatar State** reactivity, static/animated presets, or **OwO Pad** / **UwU Stealth** RGB sync).
  - Upload, audition, and assign Foley `.wav` Clips; adjust master volume, AMOLED brightness, and underglow brightness cap.
  - Optional Wi-Fi configuration (disabled by default).
  - One-click firmware updates directly from GitHub Releases (using `esptool-js` over the `CP2102N` **Unbrickable Auto-Reset** port).
  - One-click **Factory Wipe** (clears user data/Wi-Fi and optionally reflashes stock release image for re-gifting).
- **OwO Pad capabilities:**
  - Instant keymap, layer, and macro editing with live press preview.
  - Underglow/per-key RGB presets and one-click RGB sync with **OwO Terminal**.
  - Firmware update and factory default reset over USB (docked via **Magnetic Pogo Dock** or detached via rear USB-C).

---

## 11. Mini MCP Server

- **Purpose:** Lets Claude sessions (and other MCP-compatible agents) drive **OwO Terminal** visuals, **Ambient RGB**, and audio natively during coding, research, and agent runs.
- **Distribution:** Lightweight package installable via a **one-line Claude command pointing at a GitHub URL** (e.g., `claude mcp add owo-terminal -- <runner> github:constdecimalserrno/owo-terminal...`).
- **Transport:** Auto-discovers **OwO Terminal** over USB serial (by USB VID/PID or **Wire Protocol** handshake) with graceful no-op/error reporting when unplugged.
- **Core MCP tools:**
  - `set_avatar_state(state, subtitle?)`
  - `set_ambient_rgb(mode, color?, brightness?)`
  - `show_status_card(title, lines, progress?, accent?)`
  - `play_foley(clip, volume?)`
  - `clear_card()`
  - `get_terminal_status()`

---

## 12. Toolchain, Fabrication & Open-Source Deliverables

- **ECAD / MCAD:** Autodesk Fusion 360 + Fusion Electronics (EAGLE), assisted via MCP servers (`groundplane-studio/fusion-electronics-mcp` and `AutodeskFusion360/FusionMCPSample`).
- **Committed hardware artifacts (`hardware/`):**
  - Native CAD/ECAD sources: `.fsch`, `.fbrd`, `.f3d` (for both **OwO Terminal** and **OwO Pad**)
  - Interchange formats: `.step` assemblies/parts, schematic PDFs
  - Turnkey PCBWay manufacturing pack: Gerbers, drill files, centroid/CPL, BOM CSV, CNC/MJF drawings & finish specs
- **Repository layout:** `hardware/`, `firmware/`, `host/`, `docs/`.
- **Licensing:**
  - Hardware (`hardware/`): **CERN-OHL-P v2** (`LICENSE-HARDWARE`)
  - Software, firmware, host tooling (`firmware/`, `host/`): **MIT** (`LICENSE-SOFTWARE`)
