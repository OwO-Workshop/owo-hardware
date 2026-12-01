# OwO Terminal & OwO Pad — Locked Hardware Technical Specification

Status: **v2.0 — Locked Hardware Specification** (per [`ADR-0010`](./adr/0010-speakerless-s1-pure-02-slim-wedge.md) — Speakerless `S1` Pure `02` Slim Cyberdeck Wedge + `2×1` Smooth-Top `OwO Pad` + Coplanar `Z = 4.5–6.7 mm` RGB Light Bar)

## 1. Product Vision & Goals

**OwO** is an open-source visual AI companion desktop hardware family comprising:
- **OwO Terminal (`S1`):** An ultra-slim speakerless desktop AMOLED AI companion terminal (`78.0 × 58.0 × 47.0 mm`) with an integrated 4-port USB 2.0 hub and coplanar **Ambient RGB** underglow.
- **OwO Pad (`2×1`):** A matching CNC matte-black detachable smooth-top 3-key hot-swap mechanical companion keypad (`78.0 × 40.0 × 20.0 mm`) that snaps magnetically onto the front of **OwO Terminal** with zero cables—or detaches anywhere on the desk over its own rear USB-C port.

Together they form a compact **`78.0 × 98.0 × 47.0 mm`** desktop cyberdeck (under `10 cm` deep) with one continuous laser-level RGB light bar (`Z = 4.5–6.7 mm`), while **OwO Terminal**'s rear Hub Port 1 USB-C remains **100% backwards-compatible** with a **Wooting UwU Stealth** or any standard USB-C peripheral.

Primary goals:
1. **Gift-grade industrial design:** Matching CNC bead-blasted matte-black anodized 6061 aluminum housings (`6×` machined flank ribs, unbroken `35.0°` ramp, unbroken rear wall), satin-brass **Weighted Bases** (`3.5 mm` exterior skirt), coplanar smoky polycarbonate **Diffuser Rims** (`Z = 4.5–6.7 mm`), a crisp `2.41"` 4:3 AMOLED, and quiet tactile hot-swap MX switches (`TTC Silent Bluish White V2` + matte-black XDA PBT caps).
2. **Productizable open-source engineering:** Clean modular architecture, Tier-1 multi-year component longevity, `9.5 / 10` turnkey PCBWay 3-axis CNC manufacturability, `~6–8 min/unit` zero-solder assembly, `~$104` small-batch (`~$80` qty-100) Terminal BOM, and a zero-install GitHub Pages **Web Configurator**.
3. **Zero-friction AI integration:** Open **Wire Protocol** plus a one-line-install **Mini MCP** server so Claude sessions and local scripts drive **Avatar States**, **Status Cards**, and **Ambient RGB** directly.
4. **Zero-maintenance ownership:** Single host USB-C cable (no wall power brick), zero external buttons or touchscreen on **OwO Terminal**, no on-device web server, and unbrickable USB recovery/**Factory Wipe**.

---

## 2. System Architecture

```mermaid
flowchart LR
    HOST["Host PC / Mac (USB-C Power + Data)"] --> HUB["Microchip USB2514B (4-Port USB 2.0 Hub)"]

    HUB -->|"Port 1 + TPS2553 + USBLC6-2SC6"| REAR_USB["Rear USB-C -> Wooting UwU Stealth / USB-C Peripheral"]
    HUB -->|"Port 2 (Native USB)"| MCU["ESP32-S3-WROOM-1-N16R8 (CDC / WebSerial / JTAG)"]
    HUB -->|"Port 3"| UART["Silicon Labs CP2102N (UART0 + DTR/RTS Auto-Reset)"]
    HUB -->|"Port 4 + TPS2553 + USBLC6-2SC6 + DRV5032"| POGO["Front 4-Pin Magnetic Pogo Dock (5V, D-, D+, GND)"]
    UART --> MCU
    POGO -->|"Zero-Cable Snap-On"| PAD["OwO Pad (RP2040 + 3-Key 5-Pin MX Hot-Swap + Own Rear USB-C)"]

    HOST -->|"5V VBUS"| BUCK["TI TPS562201 (3.3V Buck)"]
    BUCK --> MCU
    BUCK --> DISP_PWR["Display Rails (LM27762 + TPS7A2033)"]
    HOST -->|"5V VBUS (<=200mA SW Cap)"| RGB["6x SK6812MINI-E RGB (Coplanar Z = 4.5-6.7 mm Rim)"]

    MCU -->|"QSPI"| AMOLED["2.41-inch 600x450 BOE RM690B0 AMOLED (Touch Unconnected)"]
    MCU -->|"RMT GPIO"| LVL["TI SN74LV1T34 (3.3V->5V)"]
    LVL --> RGB
```

---

## 3. OwO Terminal Electrical & Single Motherboard Specification

### 3.1 Modular Sub-Block Philosophy

All core **OwO Terminal** electronics live on a single **`70.0 × 48.0 mm`** **Single Motherboard** (4-layer FR-4, ENIG finish) inside the open single-cavity `S1` housing (zero internal isolation bulkhead, `+9.06 mm` vertical clearance below the `35.0°` AMOLED backing wall).

The schematic and PCB layout are partitioned into cleanly decoupled functional sub-blocks with explicit signal/power boundaries so future revisions can swap the display panel or add optional v2 subsystems cleanly:

| Sub-Block | Core Components | Clean Interface Boundary |
|---|---|---|
| **USB Hub & IO** | `Microchip USB2514B`, `TI TPS2553` (×2: Port 1 rear USB-C, Port 4 front Magnetic Pogo Dock), `ST USBLC6-2SC6` (×3: upstream, Port 1, Port 4), `Silicon Labs CP2102N` + auto-reset transistors, `TI TPS562201`, `TI DRV5032` Hall switch, front 4-pin `Mill-Max 829` Magnetic Pogo Dock header | 5V VBUS, regulated 3.3V rail, USB2 D+/D− to MCU, UART0 TX/RX + `EN`/`GPIO0`, Port 1 rear USB-C, Port 4 front pogo (`5V`, `D-`, `D+`, `GND`) |
| **MCU** | `Espressif ESP32-S3-WROOM-1-N16R8` (16 MB Flash, 8 MB PSRAM, integrated Wi-Fi/BLE antenna), internal Recovery Pads | QSPI bus, RMT RGB GPIO, USB D+/D−, UART0, reset/boot lines |
| **Display + Rails** | `RM690B0` 2.41" AMOLED FPC connector (`Hirose FH35C-45S-0.3SHW(50)`), `TI LM27762DSSR` (`±3.6 V`), `TI TPS7A2033PDBVR` (`3.3 V`), reset/TE GPIOs | QSPI (`CS`, `CLK`, `D0–D3`), `RST`, `TE`, `PWR_EN`, 3.3V/5V input |
| **Ambient RGB (sub-circuit)** | `TI SN74LV1T34DBVR` 3.3V→5V level shifter, 6× `SK6812MINI-E` (or `WS2812B-2020`) LEDs aligned to `Z = 4.5–6.7 mm` Diffuser Rim, local decoupling | Single RMT GPIO (`RGB_DATA`), 5V VBUS, GND |

*(Audio I2S sub-block — `MAX98357A`, `470 µF` bulk cap, audio soft-start `TPS2553`, and `JST-GH` header — is **removed for v1** per `ADR-0010`.)*

### 3.2 Tier-1 BOM Policy

- **Fewest unique parts:** Consolidate resistor, capacitor, and protection IC part numbers aggressively (Port 1 and Port 4 reuse the exact same `TPS2553DBVR` and `USBLC6-2SC6` MPNs—zero redundant unique silicon).
- **Standard packages:** `0603` passives; `SOIC`, `QFN`, `SOT-23` ICs (no fine-pitch BGA or exotic wafer-level CSP).
- **Tier-1 longevity:** Core silicon strictly from high-stock Tier-1 manufacturers (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `ST`, `Hirose`, `Mill-Max`) sourceable through PCBWay turnkey assembly and open-source distributors 3+ years from v1 release.
- **MCU longevity:** `ESP32-S3-WROOM-1-N16R8` carries Espressif's 12-year longevity commitment and provides ample PSRAM (8 MB) for full-frame 60 FPS AMOLED double-buffering and Flash (16 MB) for rich avatar packs and custom animations.

### 3.3 Power & USB Topology

- **Host-powered only:** **OwO Terminal** draws power exclusively from a host PC/Mac USB-C port (`X = -14.0 mm, Z = 10.5 mm`). It is never designed for standalone wall-adapter operation.
- **Upstream USB-C:** 5.1 kΩ pulldowns on `CC1`/`CC2` for standard USB-C 5V sourcing, protected by `ST USBLC6-2SC6`.
- **Hub Port 1 (Rear downstream USB-C — UwU Stealth / Peripheral Compatibility):** Feeds the rear downstream USB-C port (`X = +14.0 mm, Z = 10.5 mm`) via a `TI TPS2553` current-limited 5V distribution switch and `ST USBLC6-2SC6` ESD protection. Keeps 100% backwards-compatibility with a **Wooting UwU Stealth** (using a clean underside pass-through groove if routed beneath the terminal) or any standard USB-C keypad/peripheral.
- **Hub Port 2 (ESP32-S3 Native USB):** Direct USB 2.0 connection for low-latency CDC/WebSerial **Wire Protocol** traffic and USB-JTAG debugging.
- **Hub Port 3 (Unbrickable Auto-Reset):** `Silicon Labs CP2102N` wired to `ESP32-S3` `UART0` plus standard dual-transistor `DTR`/`RTS` auto-reset into `EN` and `GPIO0`. Even if firmware crashes native USB or corrupts flash, the terminal remains 100% flashable and wipeable over the single host USB-C cable.
- **Hub Port 4 (Front 4-Pin Magnetic Pogo Dock — OwO Pad):** Utilizes the fourth `USB2514B` downstream port to drive the front-mounted 4-pin **Magnetic Pogo Dock** (`5V`, `D-`, `D+`, `GND`, `Z = 14.8 mm`), independently protected by a shared-MPN `TI TPS2553` current-limited switch (gated by `TI DRV5032` so front pins sit at `0 V` whenever undocked) and `ST USBLC6-2SC6` ESD array.
- **System 3.3V rail:** `TI TPS562201` synchronous buck regulator converts 5V VBUS cleanly for the ESP32-S3, USB hub, and logic rails.
- **Power budget target (Massive USB 5V Headroom):** Without a Class-D speaker amplifier or `470 µF` inrush reservoir, worst-case combined load stays comfortably under **~0.8–1.0 A** (leaving generous margin inside both 1.5 A USB-C and standard 900 mA USB 3.0 ports): ESP32-S3 + QSPI AMOLED `~250–350 mA`, **Ambient RGB** software-capped `≤150–200 mA`, and one docked keypad (**OwO Pad** on Port 4 `≤180 mA` or **UwU Stealth** on Port 1 `~200–400 mA`).

### 3.4 Zero External Controls

- **No physical buttons, switches, or touchscreen** on the exterior of **OwO Terminal**.
- Power state is binary: plugged in or unplugged.
- **Recovery Pads:** Three unpopulated internal test pads (`GND`, `EN`, `GPIO0`) are placed on the **Single Motherboard** strictly for bench recovery if hardware bring-up requires manual boot strapping.

### 3.5 Addressable RGB Sub-Circuit

- **Topology:** 4–8 addressable RGB LEDs (baseline: 6× reverse-mount `SK6812MINI-E`, or `WS2812B-2020` / `SK6812-3535`) powered from 5V VBUS with per-LED `100 nF` decoupling and local bulk capacitance, aligned cleanly to the coplanar **`Z = 4.5–6.7 mm` Diffuser Rim**.
- **Data path:** Driven by one dedicated `ESP32-S3` RMT-capable GPIO through a Tier-1 `TI SN74LV1T34DBVR` (`SOT-23-5`) 3.3V→5V single-gate level shifter (with `220 Ω` series damping and `10 kΩ` input pulldown to prevent boot-time flicker).
- **Software current cap:** Firmware enforces a strict global current/brightness cap of **≤150–200 mA** across all **Ambient RGB** modes.

---

## 4. Display Specification

- **Panel class:** Standard 2.4" desktop terminal scale.
- **Locked panel:** `2.41"` `600×450` (4:3 landscape) `RM690B0` QSPI AMOLED (`BOE B024JMV-N50-6DP0` / `GDOJ024C45`, ~311 PPI, true-black emissive pixels, high contrast behind matte-black bezel).
- **Touch interface:** Physically unconnected; **OwO Terminal** is strictly non-touch to keep the glass clean and eliminate accidental inputs.
- **Early firmware prototyping:** Bring-up and initial graphics/protocol development run on an off-the-shelf **Waveshare 2.41" AMOLED dev board** before v1 **Single Motherboard** spins arrive.

---

## 5. Mechanical, Enclosure & Industrial Design

### 5.1 Locked Industrial Design Envelope — Speakerless `S1` Pure `02` Slim Cyberdeck Wedge (`ADR-0010`)

The final v1 mechanical envelope locks **`S1` — Pure `02` Slim Cyberdeck Wedge (Speakerless) + `2×1` Smooth-Top `OwO Pad`** ([`docs/adr/0010-speakerless-s1-pure-02-slim-wedge.md`](./adr/0010-speakerless-s1-pure-02-slim-wedge.md), superseding `ADR-0009`):

- **OwO Terminal `S1` dimensions:** **`78.0 mm` (W) × `58.0 mm` (D) × `47.0 mm` (H)** (`172.02 cm³` solid volume — **`−52.3%`** vs. `ADR-0009`; `~115 cm³` open single cavity — **`−61.0%`**):
  - **Front vertical dock wall (`Y = 0.0 mm`):** **`20.0 mm`** (`Z = 0.0–20.0 mm`), matching `OwO Pad` & `Wooting UwU Stealth` at `0.00 mm` height step.
  - **Continuous unbroken `35.0°` display ramp:** `38.56 mm` horizontal run (`Y = 0.0–38.56 mm`), `27.00 mm` rise (`Z = 20.0–47.0 mm`), `47.07 mm` slope length.
  - **Flat smooth top crown:** **`19.44 mm`** deep (`Y = 38.56–58.0 mm`, `Z = 47.0 mm`).
  - **Signature CNC flank styling (`±X`):** **`6×` machined horizontal CNC flank ribs** (`Z = 13.5–38.8 mm`, `1.15 × 1.65 mm`) reviving the iconic `02-cyberdeck-wedge` aesthetic.
  - **Unbroken sleek rear wall (`Y = +58.0 mm`):** Zero speaker holes and zero acoustic grille — **ONLY `2×` recessed USB-C ports at `X = ±14.0 mm, Z = 10.5 mm`** (`X = -14.0` Host Upstream, `X = +14.0` Hub Port 1 Downstream; `+2.0 mm` solid aluminum below the cutouts above the `Z = 6.7 mm` Diffuser Rim).
- **Combined docked footprint (`Terminal + Pad`):** **`78.0 × 98.0 × 47.0 mm`** (under `10 cm` deep!) with flush `0.00 mm` width, `20.0 mm` dock height, and coplanar `Z = 4.5–6.7 mm` RGB light-bar alignment.
- **Flush AMOLED plane:** `51.56 × 38.72 mm` cover glass (`48.96 × 36.72 mm` active area) inset flush into a `52.16 × 39.32 × 0.65 mm` CNC pocket on the `35.0°` ramp (`4.18 mm` top/bottom slope margins, `13.22 mm` symmetrical side cheeks; **`Y_glass = [3.42, 35.14] mm`**, **`Z_glass = [22.40, 44.60] mm`**, **`Y_active = [4.22, 34.30] mm`**, **`Z_active = [23.00, 44.06] mm`**).
- **Open single-cavity PCB packaging:** `70.0 × 48.0 mm` 4-layer ENIG **Single Motherboard** inside the `73.0 × 53.0 mm` interior (`2.5 mm` walls; max SMT `Z ≤ 11.5 mm` vs. lowest AMOLED backing wall `Z = 20.56 mm` → **`+9.06 mm` vertical clearance**). Zero airtight bulkhead, zero O-ring, **`9.5 / 10` PCBWay 3-axis CNC score**, and **`~6–8 min/unit` zero-solder assembly**.
- **LEGO scale homage reference:** Real `1:1` classic LEGO **`Part 3039`** (`2×2` `45°` short slope) + **`Part 3069`** (`2×1` smooth flat tile) / **`Part 2412b`** (alongside `Part 3298`).

### 5.2 Materials, Finish & Mandatory Coplanar Light-Bar Plinth (PCBWay Turnkey)

- **Production main housings (OwO Terminal & OwO Pad):** CNC-machined 6061-T6 aluminum, fine bead-blasted, Type II matte-black anodized with hairline `0.50 mm` chamfers so both halves read as one cohesive monolithic instrument and harmonize with the matte-black **Wooting UwU Stealth** (`75.00 × 56.60 × 20.00 mm`).
- **Early structural prototypes:** MJF PA12 black nylon (PCBWay) for rapid dimensional, **Magnetic Pogo Dock**, and **Hidden Coupling** verification before committing CNC tooling.
- **Weighted Base (`3.5 mm` Exterior Skirt + Internal Terminal Ballast):** CNC-machined `C36000` satin-brass (or 304 stainless steel) bottom plate locked strictly to a **`3.5 mm` exterior skirt (`Z = 1.0–4.5 mm`) on BOTH OwO Terminal and OwO Pad** (`0.80 mm` bottom / `0.50 mm` top chamfers). **Thicker internal brass ballast inside the Terminal's base cavity** (`> Z = 4.5 mm`, clear of the PCB standoffs) provides substantial desk heft without ever shifting the exterior brass-to-diffuser seam.
- **Diffuser Rim (Mandatory Coplanar Light-Bar Datum — `ADR-0006` / `ADR-0010`):** Thin smoky-translucent polycarbonate rim locked strictly at **`Z = 4.5–6.7 mm` (`2.2 mm` high, `0.60 mm` inset architectural reveal) on BOTH OwO Terminal and OwO Pad** (`76.8 × 56.8 mm` on Terminal / `76.8 × 38.8 mm` on Pad). Enforcing the identical plinth stack (`1.0 mm` recessed silicone gap `Z = 0.0–1.0 mm` → `3.5 mm` exterior satin-brass skirt `Z = 1.0–4.5 mm` → **`2.2 mm` smoky polycarbonate Diffuser Rim at `Z = 4.5–6.7 mm`**) guarantees the docked pair forms **one continuous, unbroken, laser-level LED light bar**.
- **Desk interface:** Custom recessed matte-black silicone foot pad (`1.0 mm` desk gap, `Z = 0.0–1.0 mm`) bonded flush into the **Weighted Base**, concealing bottom Torx fasteners.

### 5.3 Hidden Coupling & Magnetic Pogo Dock

- **Front Magnetic Pogo Dock (OwO Pad primary):** `1.0 mm` recessed front CNC alignment step (`Z = 9.5–19.3 mm`) and `Z = 14.8 mm` docking centerline housing opposite-pole keyed `Ø6.0 × 3.0 mm` N52 alignment magnets (**`X = ±16.5 mm`**, Terminal `N`-Left / `S`-Right) with a `TI DRV5032` Hall-effect dock-presence sensor (`0 V` when undocked) and a centered 4-pin spring-loaded `Mill-Max 829-22-004-20-001101` pogo header (`5V`, `D-`, `D+`, `GND`, `2.54 mm` pitch, Hub Port 4) that snaps **OwO Pad** flush against **OwO Terminal** with zero visible cables and zero connector strain during typing.
- **Rear Hub Port 1 USB-C (UwU Stealth & generic USB-C compatibility):** Rear downstream USB-C port (`X = +14.0 mm, Z = 10.5 mm`) paired with an optional clean underside cable pass-through groove so a **Wooting UwU Stealth** (`75.0 × 56.6 × 20.0 mm`) or any third-party USB-C keypad/peripheral can dock neatly in front of **OwO Terminal**.
- **RF clearance:** Enclosure design preserves an unobstructed RF window aligned with the `ESP32-S3-WROOM-1` PCB antenna facing the `-X` smoky polycarbonate **Diffuser Rim** for optional Wi-Fi/BLE.

---

## 6. Acoustic Scope (Deferred to v2+ — `ADR-0010`)

Onboard speaker and Foley audio (`MAX98357A`, `Dayton DMA45-4`, `DMA58-PR`, `470 µF` cap, audio soft-start `TPS2553`, sealed acoustic chamber, and rear acoustic grille) are **dropped for v1** per [`ADR-0010`](./adr/0010-speakerless-s1-pure-02-slim-wedge.md). Desktop PCs and Macs already provide superior speakers/headphones; removing the acoustic chamber cuts Terminal solid volume by `−52.3%`, saves `~$24.57/unit` in small-batch BOM, eliminates airtight gasket/leak-test assembly steps, and raises PCBWay CNC manufacturability to `9.5 / 10`. Historical acoustic research (`docs/research/` / `ADR-0003`) remains archived for optional v2+ hardware variants.

---

## 7. OwO Pad Companion Keypad Specification

**OwO Pad** is the sibling `2×1` smooth-top 3-key mechanical companion keypad engineered to dock seamlessly with **OwO Terminal `S1`** or operate standalone anywhere on the desk. Full electrical architecture, MCU selection, pogo/USB-C dual-source protection/muxing, and switch acoustic recommendations are tracked in `docs/research/owo-pad-architecture.md`.

### 7.1 Industrial Design, Locked `2×1` Smooth-Top Envelope & Materials (`ADR-0010`)

- **Locked `2×1` smooth-top envelope:** **`78.0 mm` (W) × `40.0 mm` (D) × `20.0 mm` (H)** (`28.2 mm` to top of 3× matte-black XDA PBT keycaps on `19.05 mm` pitch; smooth flat anodized top deck; hairline `0.50 mm` 45° CNC chamfers) matching **OwO Terminal `S1`**'s `78.0 mm` width for a **`78.0 × 98.0 × 47.0 mm`** docked monolith.
- **Internal key-well & rear-bay layout:** `3×` MX switches (`58.5 × 19.0 mm` CNC key well) centered forward at `Y_keys = -22.5 mm` inside a **`72.0 × 34.5 mm`** 4-layer ENIG PCB (`Z = 6.80–8.40 mm`) + `1.5 mm` FR-4 switch plate (`Z = 11.90–13.40 mm`), leaving an `8.0 mm` front bezel, `9.75 mm` symmetrical side cheeks, and a clean **`13.0 mm` rear bay** housing the standalone rear USB-C (`GCT USB4105-GF-A` at `X = -26.0 mm, Z = 10.0 mm`, `+6.53 mm` clear of left inner wall), centered `Mill-Max 399` 4-pin target strip (`X = 0.0 mm, Z = 14.8 mm`), keyed N52 magnets (`X = ±16.5 mm, Z = 14.8 mm`), and `RP2040` / `GD25Q16ETIGR` / `TPS2116` / `TS3USB221A` silicon with zero overlaps.
- **Cohesive family aesthetic & Coplanar RGB Light-Bar Datum (`ADR-0006` / `ADR-0010`):** CNC bead-blasted matte-black anodized 6061 aluminum upper shell, `1.0 mm` flush recessed matte-black silicone desk gap (`Z = 0.0–1.0 mm`), **`3.5 mm` exterior CNC `C36000` satin-brass Weighted Base skirt (`Z = 1.0–4.5 mm`)**, and a **`2.2 mm` smoky-translucent polycarbonate Diffuser Rim locked strictly at `Z = 4.5–6.7 mm`** (`76.8 × 38.8 mm`, `0.60 mm` inset reveal)—laser-level coplanar with **OwO Terminal `S1`**'s `Z = 4.5–6.7 mm` Diffuser Rim.

### 7.2 Dual-Mode Connectivity (Snap-On + Standalone)

- **Snap-on docked mode (zero cables):** Rear-mounted flush 4-pin gold-plated `Mill-Max 399-10-104-10-008000` pogo contact pads (`X = 0.0 mm, Z = 14.8 mm`; `5V`, `D-`, `D+`, `GND`) flanked by opposite-pole keyed `Ø6.0 × 3.0 mm` N52 alignment magnets (`X = ±16.5 mm, Z = 14.8 mm`; Pad `S`-Left / `N`-Right) snap onto **OwO Terminal**'s front Hub Port 4 **Magnetic Pogo Dock**.
- **Standalone detached mode:** Dedicated rear `GCT USB4105-GF-A` USB-C receptacle (`X = -26.0 mm, Z = 10.0 mm`, with `5.1 kΩ` CC pulldowns and `ST USBLC6-2SC6` ESD protection) lets **OwO Pad** run independently anywhere on the desk as a standalone 3-key USB HID keypad.
- **Safe source arbitration:** Power and USB data paths between the rear pogo pads and rear USB-C port prevent back-feeding and stub reflections when switching modes via `TI TPS2116DRLR` + `TI TS3USB221ARSER` (`docs/research/owo-pad-architecture.md`).

### 7.3 Switches, Hot-Swap & Acoustics

- **Hot-swap sockets:** 3× **5-pin MX hot-swap sockets (`Kailh CPG151101S11`)** so recipients can freely swap any 3-pin or 5-pin MX-compatible switches and keycaps without soldering.
- **Stock switch feel:** Ships stock with **`TTC Silent Bluish White V2`** quiet tactile MX switches paired with understated matte-black 1U **XDA PBT** keycaps (`28.2 mm` rim / `27.6 mm` dish).
- **Lighting:** `6× SK6812MINI-E` addressable RGB LEDs (3× south-facing per-key + 3× front perimeter underglow through the coplanar `Z = 4.5–6.7 mm` smoky **Diffuser Rim**), current-capped `≤120–150 mA`.

### 7.4 Firmware & Zero-Install Web Configurator

- **USB HID standard:** Runs native **QMK + Vial WebHID** on `RP2040` + `GD25Q16ETIGR`, enumerating cleanly as a standard USB HID keyboard/media/macro keypad on macOS, Windows, and Linux with zero drivers.
- **Web Configurator:** Configured directly in the shared GitHub Pages **Web Configurator** (keymaps, layers, macros, and coplanar RGB synchronization with **OwO Terminal**—never an on-device web server).

---

## 8. OwO Terminal Firmware Specification

Target MCU: `ESP32-S3-WROOM-1-N16R8` (16 MB Flash, 8 MB Octal PSRAM).

Core modules:
1. **Display engine:** QSPI DMA driver for `RM690B0` (600×450, 16-bit RGB565), double-buffered in PSRAM, targeting smooth 60 FPS **Avatar State** animations and crisp anti-aliased **Status Cards**.
2. **Ambient RGB engine:** Non-blocking ESP32-S3 RMT driver for the 4–8 addressable LEDs with a hard software current cap (**≤150–200 mA**), supporting **Avatar State**-reactive modes (idle breathe, thinking pulse, success, error), static/gradient colors, and **OwO Pad** / **UwU Stealth** coplanar RGB sync.
3. **Wire Protocol handler:** Runs over ESP32-S3 native USB CDC (`Port 2`) with framed commands, checksums/framing resilience, and structured acknowledgements.
4. **Asset & config storage:** Dedicated LittleFS/SPIFFS asset partition for custom avatars and animations plus NVS for user preferences (AMOLED brightness, RGB mode/brightness, default idle state) and optional Wi-Fi credentials (Wi-Fi radio stays off unless explicitly configured).
5. **Factory Wipe routine:** Single command erases NVS user config, Wi-Fi credentials, and user asset partition, restoring stock gift-ready **Avatar States** and **Ambient RGB** defaults, then reboots cleanly.
6. **Explicit non-goals:** Firmware MUST NOT host a Wi-Fi captive portal or embedded HTTP web server, and carries no I2S/Foley audio subsystem in v1 (`ADR-0010`).

---

## 9. Open Wire Protocol

**OwO Terminal** exposes a clean, documented, hackable serial protocol over USB CDC so both official tooling and community scripts can control it.

Required v1 command capabilities:
- `device.info` / `device.ping`: Firmware version, hardware rev, storage free space, active **Avatar State**, brightness, RGB state.
- `avatar.set`: Switch active **Avatar State** (e.g., `idle`, `thinking`, `working`, `happy`, `alert`, `sleeping`) with optional mood parameters or duration.
- `anim.play`: Trigger a one-shot animation or custom uploaded sprite/loop.
- `card.show` / `card.clear`: Render structured **Status Cards** (title, body lines, progress bar, accent color, monospace terminal snippet).
- `frame.push`: Stream raw/compressed framebuffers (RGB565 / RLE / QOI) for custom graphics, shaders, or community apps.
- `rgb.set`: Configure **Ambient RGB** underglow (`follow_avatar`, `breathe`, `pulse`, `solid`, `pad_sync`, `uwu_match`, `off`), RGB color/palette, animation speed, and brightness (clamped to the ≤150–200 mA current budget).
- `asset.upload` / `asset.list` / `asset.delete`: Manage custom avatar packs and animations in Flash.
- `config.get` / `config.set`: AMOLED brightness, **Ambient RGB** defaults, default idle state, optional Wi-Fi credentials.
- `telemetry.state` *(optional configurator-subscribed event @ `20–30 Hz`; `0` overhead when disconnected)*: Lightweight state frames streaming live dock/undock (`DRV5032` Hall) state, active RGB/AMOLED state, and extensible fields for rotary dial angle and future modular OwO Hub body telemetry (joint angles, capacitive petting zones, IMU tilt, ToF gaze vectors) to the Web Configurator 3D Digital Twin.
- `system.factory_wipe`: Execute full **Factory Wipe**.

*(Note: `foley.play` and audio volume fields are dropped from v1 per `ADR-0010`.)*

Exact binary/COBS framing and schema will be finalized during firmware prototyping and documented in `docs/PROTOCOL.md`.

---

## 10. Web Configurator (GitHub Pages)

Modeled directly after Wooting's no-install browser experience:
- **Hosting:** Static web application hosted on **GitHub Pages** (built from `host/web/`).
- **Transport:** Browser **WebSerial API** (for **OwO Terminal**) and **Vial WebHID** (for **OwO Pad**) in Chromium-based browsers.
- **No on-device web server:** Zero captive portal, zero on-device HTML/JS serving on either **OwO Terminal** or **OwO Pad**.
- **Embedded Real-Time 3D Digital Twin (Three.js, 60 FPS):** Interactive 3D viewer of the active OwO hardware (`OwO Terminal S1` + `OwO Pad`, plus future modular OwO Hub bodies) embedded directly inside the live configuration workspace:
  - **Config → Twin & Hardware:** Live RGB **Diffuser Rim** color/mode edits, AMOLED **Avatar State** / **Status Card** previews, brightness sliders, and **OwO Pad** keymap tests update both the connected hardware (WebSerial / Vial WebHID) and the 3D model simultaneously.
  - **Hardware → Twin (Live State Telemetry):** Physical **OwO Pad** key presses depress the corresponding 3D XDA keycap (`3.6 mm`), magnetic dock/undock (`DRV5032` Hall event) animates **OwO Pad** snapping/detaching in 3D, optional rotary dial turns spin the 3D dial, and any articulated Hub bodies (`OwO Luxo`, `Clockwork OwO`, `Mini R.O.B.`, etc.) mirror live joint angles, capacitive petting zones, IMU tilt, and ToF gaze vectors in real time over lightweight Wire Protocol `telemetry.state` frames.
  - **Offline Preview Mode:** Even before plugging in USB-C, visitors on GitHub Pages can orbit and preview live configurations on the 3D Digital Twin.
- **OwO Terminal capabilities:**
  - Live preview and customization of **Avatar States**, **Status Card** themes, and **Ambient RGB** underglow (**Avatar State** reactivity, static/animated presets, or **OwO Pad** / **UwU Stealth** coplanar RGB sync).
  - Upload and manage custom avatar packs/sprites; adjust AMOLED brightness and underglow brightness cap.
  - Optional Wi-Fi configuration (disabled by default).
  - One-click firmware updates directly from GitHub Releases (using `esptool-js` over the `CP2102N` **Unbrickable Auto-Reset** port).
  - One-click **Factory Wipe** (clears user data/Wi-Fi and optionally reflashes stock release image for re-gifting).
- **OwO Pad capabilities:**
  - Instant keymap, layer, and macro editing with live press preview via Vial WebHID.
  - Underglow/per-key RGB presets and one-click coplanar RGB light-bar sync with **OwO Terminal**.
  - Firmware update and factory default reset over USB (docked via **Magnetic Pogo Dock** or detached via rear USB-C).

---

## 11. Mini MCP Server

- **Purpose:** Lets Claude sessions (and other MCP-compatible agents) drive **OwO Terminal** visuals and **Ambient RGB** natively during coding, research, and agent runs.
- **Distribution:** Lightweight package installable via a **one-line Claude command pointing at a GitHub URL** (e.g., `claude mcp add owo-terminal -- <runner> github:constdecimalserrno/owo-terminal...`).
- **Transport:** Auto-discovers **OwO Terminal** over USB serial (by USB VID/PID or **Wire Protocol** handshake) with graceful no-op/error reporting when unplugged.
- **Core MCP tools (v1 speakerless):**
  - `set_avatar_state(state, subtitle?)`
  - `set_ambient_rgb(mode, color?, brightness?)`
  - `show_status_card(title, lines, progress?, accent?)`
  - `clear_card()`
  - `get_terminal_status()`

---

## 12. Toolchain, Fabrication & Open-Source Deliverables

- **ECAD / MCAD:** Autodesk Fusion 360 + Fusion Electronics (EAGLE), assisted via MCP servers (`groundplane-studio/fusion-electronics-mcp` and `AutodeskFusion360/FusionMCPSample`).
- **Committed hardware artifacts (`hardware/`):**
  - Native CAD/ECAD sources: `.fsch`, `.fbrd`, `.f3d` (for both **OwO Terminal `S1`** and **`2×1` OwO Pad**)
  - Interchange formats: `.step` assemblies/parts, schematic PDFs
  - Turnkey PCBWay manufacturing pack: Gerbers, drill files, centroid/CPL, BOM CSV, CNC/MJF drawings & finish specs
- **Repository layout:** `hardware/`, `firmware/`, `host/`, `docs/`.
- **Licensing:**
  - Hardware (`hardware/`): **CERN-OHL-P v2** (`LICENSE-HARDWARE`)
  - Software, firmware, host tooling (`firmware/`, `host/`): **MIT** (`LICENSE-SOFTWARE`)
