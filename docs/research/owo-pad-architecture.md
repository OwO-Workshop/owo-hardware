# OwO Pad Hardware Architecture & Quiet Tactile Switch Research

**Status:** Research & Architecture Proposal (v1)  
**Scope:** Companion detachable 3-key hot-swap MX keypad (`OwO Pad`) for `OwO Terminal` (`USB2514B` Hub Port 4), adhering to the [Tier-1 BOM Policy](../../docs/SPEC.md#32-tier-1-bom-policy) and zero-install GitHub Pages configurator ethos.

---

## Executive Summary (#1 Picks)

| Subsystem | #1 Recommendation | Key Spec / Verified Part | Why It Wins |
|---|---|---|---|
| **Docking Interface** | **Discrete Mill-Max 4-Pin Pogo + External N52 Magnets** | Terminal: `Mill-Max 829-22-004-20-001101` (2.54 mm R/A) + `TPS2553DBVR` + `USBLC6-2SC6` + optional `DRV5032` Hall-enable.<br>Pad: `Mill-Max 399-10-104-10-008000` (or ENIG pads) + 2× opposite-pole N52 `Ø6×3 mm` magnets. | Tier-1 DigiKey/Mouser multi-year stock, rigid CNC retention (~1.5–2.2 kgf vs. flimsy ~0.4 kgf integrated connectors), impossible-to-reverse magnetic keying, and zero exposed spring pins on the portable Pad. |
| **Power & Data Handoff** | **`TI TPS2116DRLR` + `TI TS3USB221ARSER`** *(gull-wing alt: `onsemi FSUSB42MUX`)* | `TPS2116` (`SOT-583`, 2.5 A, 40 mΩ, RCB; 32k+ DK / 55k+ LCSC) + `TS3USB221A` (`UQFN-10`, 1.1 GHz; 15k+ DK / 97k+ LCSC) | Single-IC priority power mux (`VIN1` = USB-C priority, `VIN2` = Pogo) with zero back-feed and open-drain `ST` driving `TS3USB221A` `S` directly. Total IC cost ~$0.62–$1.60. |
| **MCU & Configurator** | **`Raspberry Pi RP2040` (`SC0914`)** + **`GigaDevice GD25Q16ETIGR`** | Active silicon (50k–83k+ LCSC, ~$0.70–$0.85), active 16 Mbit SOP-8 QSPI flash, native **QMK + Vial WebHID** | Unbrickable ROM UF2 drag-and-drop bootloader, PIO RGB engine, zero flash-size risk, instant browser keymap/macro/RGB config via self-hosted `vial-web` on GitHub Pages. |
| **Hot-Swap & Stock Switch** | **`Kailh CPG151101S11`** + **`TTC Silent Bluish White V2`** *(Runner-up: `Gazzew Boba U4 62g RGB Clear Top`)* | 5-pin hot-swap sockets (`$0.025`/ea LCSC); `TTC Silent Bluish White V2` (`42 g` act / `~58 g` peak / `3.5 mm`, factory lubed, RGB-friendly) | Best balance of snappy, non-mushy tactile crispness and office-quiet desk acoustics (~$1.80–$2.25 for 3 switches/unit). |
| **Est. `OwO Pad` Unit BOM** | **~$44.00** *(qty 10–25)* / **~$30.40** *(qty 100)* | Complete CNC 6061 aluminum shell + weighted brass/SS base + PC diffuser + electronics + switches + PBT keycaps | Gift-grade CNC heft & hot-swap MX at lower cost than a retail Wooting UwU Stealth (~$55–$60). |

---

## 1. Magnetic 4-Pin USB Pogo Connector vs. Discrete Pogo Pins + Magnets

### 1.1 Architecture Trade-Off

| Approach | Verified Parts & Sourcing | Pull Force & Alignment | Longevity & Risk | Verdict |
|---|---|---|---|---|
| **Discrete Mill-Max 4-Pin R/A Pogo + External N52 Magnets + CNC Lip** | Terminal: `Mill-Max 829-22-004-20-001101` (4-pos, 2.54 mm R/A spring pins, ~$6–$8 qty 1 DK/Mouser).<br>Pad: `Mill-Max 399-10-104-10-008000` target strip (or flush ENIG gold pads).<br>Magnets: 2× N52 `Ø6×3 mm` (K&J / McMaster). | **High (~1.5–2.2 kgf)** across full enclosure width + `1.0 mm` CNC alignment lip absorbs all keystroke shear. | **Excellent (Tier-1, 10+ yr).** Standard `0.100"` pitch, 1M-cycle gold brass plungers, multi-source magnets. | **#1 Production Pick** |
| **EDAC POGO+ 685/686 Magnetic 4-Pin R/A** | Female R/A: `EDAC 686L0421350120E` (DigiKey `151-686L0421350120E-ND`); Male `685` series (~$3–$7/pair DK/Mouser). | **Low (~0.3–0.5 kgf)** — still requires external N52 enclosure magnets to stop Pad rocking on keypress. | **Moderate.** Western-distributed, but exact R/A male/female dash-number stock is thin and single-vendor locked. | Viable backup (electrical only) |
| **CFE / HytePro / Adafruit 5358 Integrated 4-Pin R/A Magnetic** | `Adafruit PID 5358` (2.54 mm R/A 4-pin magnetic pair, ~$5); CFE / Yiwei `MG04254FRA1S1N` (2.2/2.54 mm). | **Low (~0.3–0.5 kgf)** — fine for cables, insufficient alone for a ~180 g CNC keypad. | **Poor for 3-yr Tier-1 BOM.** Not stocked as standard catalog parts on DigiKey/Mouser/LCSC; factory-direct MOQs. | **Early MJF Prototype Only** |

**Key mechanical rule:** Even if an integrated magnetic connector is tested during early MJF prototyping (`Adafruit PID 5358`), a heavy CNC aluminum + brass `OwO Pad` (~160–220 g) **must** use wide-spaced external N52 magnets and a subtle `1.0 mm` CNC interlocking alignment lip so downward typing forces transfer into aluminum-on-aluminum contact rather than stressing pogo plungers.

### 1.2 Orientation, Polarity Keying & Pinout Safety

- **Keep spring pins on `OwO Terminal`, flat targets on `OwO Pad`:** Recessing the `Mill-Max 829` spring plungers inside a shallow front bezel pocket on the stationary Terminal keeps the portable `OwO Pad` snag-free with flush gold contacts on its rear wall.
- **Impossible-to-reverse magnetic keying:** Mount two N52 `Ø6×3 mm` magnets left and right of the pogo window with opposite polarity facing outward (`N` Left / `S` Right on Terminal; `S` Left / `N` Right on Pad). Attempting to dock backwards produces immediate magnetic repulsion before pins can touch.
- **Pinout (4-pin `2.54 mm` horizontal row, Terminal front face, Left → Right):**

| Pin | Signal | Routing & Safety Role |
|---:|---|---|
| **1** | `GND` | Outer edge; thick ground pour return path. |
| **2** | `D-` | Center differential pair (`90 Ω` controlled impedance, length-matched to `D+`). |
| **3** | `D+` | Center differential pair (`90 Ω` controlled impedance). |
| **4** | `+5V` (`VBUS_P4`) | Outer edge; sourced via `TI TPS2553DBVR` (`ILIM ≈ 500 mA`). |

### 1.3 Hot-Plug & Exposed-Pin Protection (Both Sides)

1. **OwO Terminal side (`USB2514B` Hub Port 4):**
   - **`TI TPS2553DBVR`** (shared MPN from Terminal BOM, `SOT-23-6`, `R_ILIM = 49.9 kΩ` → `~500 mA` current limit + soft-start) prevents a short across exposed front pogo pins from browning out the Terminal or host USB port.
   - **`ST USBLC6-2SC6`** (shared MPN, `SOT-23-6`) directly behind the pogo header clamps ±15 kV air / ±8 kV contact ESD on `D+`, `D-`, and `+5V`.
   - **Recommended $0.35 "Zero-Live-Pin" upgrade:** Place a micro-power omnipolar/unipolar Hall-effect switch (**`TI DRV5032FA`** / **`DRV5032DU`**, `SOT-23-3`, ~$0.35, 30k+ DK/LCSC) behind the Terminal's front aluminum/PC wall aligned with one Pad N52 magnet, gating `TPS2553DBVR` `EN`. Result: **Terminal front pogo pins sit at `0 V` whenever `OwO Pad` is undocked** (100% immune to keys/paperclips) and soft-start cleanly only after the Pad snaps flush.
2. **OwO Pad side:**
   - **`ST USBLC6-2SC6`** directly at the rear pogo target contacts.
   - **`TI TPS2116DRLR`** integrated Reverse-Current Blocking (RCB) ensures **Pad rear pogo contacts sit at `0 V` whenever running standalone via USB-C** — zero back-feed onto exposed pads.

---

## 2. Automatic Docked (Pogo) vs. Detached (USB-C) Handoff Circuit

### 2.1 Why Dedicated Power Mux + USB Mux Beats Schottky OR-ing

Dual Schottky diodes drop `0.35–0.45 V` (degrading `5 V` addressable LED headroom to ~4.55 V), leak reverse current when warm, and still require a separate comparator/divider to switch USB `D+/D-`. Pairing two tiny Tier-1 TI ICs solves power, reverse blocking, and USB 2.0 data switching with **zero back-feed** and `<10 mV` drop at 200 mA.

### 2.2 Selected Handoff Components (Verified Active Stock)

| Role | Part Number | Manufacturer | Package | Key Specs | Verified Stock & Unit Price |
|---|---|---|---|---|---|
| **Priority Power Mux** | **`TPS2116DRLR`** | Texas Instruments | `SOT-583` (8-pin) | `1.6–5.5 V`, `2.5 A`, `40 mΩ`, true RCB on both inputs, `ST` open-drain status, controlled slew | **32k–44k DK / 55k+ LCSC** (`$0.38` LCSC / `$1.14` DK qty 1) |
| **USB 2.0 1:2 Data Mux (#1)** | **`TS3USB221ARSER`** | Texas Instruments | `UQFN-10` (2.0×1.5 mm) | `1.1 GHz` BW, `~6 Ω` R_ON, `5.5 V`-tolerant I/Os, `1.8 V`-compatible `S`/`OE#`, `VCC = 3.3 V` | **14.8k DK / 97.3k LCSC** (`$0.24` LCSC / `$0.91` DK qty 1) |
| **USB 2.0 1:2 Data Mux (Gull-Wing Alt)** | **`FSUSB42MUX`** | onsemi | `MSOP-10` (0.5 mm pitch) | Identical truth table (`SEL`/`OE#`), `720 MHz` BW, easier hand rework & AOI inspection | **52k+ DK / 17k–23k LCSC** (`$0.48` LCSC / `$0.86` DK qty 1) |

*(Note: `TS3USB221DRCR` in 3×3 mm VSON is currently 0-stock on DigiKey — use `TS3USB221ARSER` for PCBWay SMT or `FSUSB42MUX` if gull-wing leads are preferred.)*

### 2.3 Handoff Topology & Pin-Level Truth Table

```mermaid
flowchart LR
    USBC["Rear USB-C (5V, D+/D-)<br/>+ USBLC6-2SC6 + 5.1k CC"] -->|"VIN1 (Priority)"| PMUX["TI TPS2116DRLR<br/>(MODE=VIN1, PR1=330k/100k)"]
    POGO["4-Pin Pogo Dock (5V, D+/D-)<br/>+ USBLC6-2SC6"] -->|"VIN2 (Fallback)"| PMUX

    PMUX -->|"VOUT (5V_SYS)"| LDO["TI TPS7A2033PDBVR<br/>(3.3V Rail)"]
    PMUX -->|"VOUT (5V_SYS)"| RGB["6x SK6812MINI-E<br/>(via SN74LV1T34)"]
    PMUX -->|"ST (10k pull-up to 3.3V)"| DMUX["TI TS3USB221ARSER<br/>(VCC=3.3V, OE#=GND)"]
    PMUX -.->|"ST -> GPIO USB_SRC_DET"| MCU["RP2040<br/>(50ms soft re-enum)"]

    USBC -->|"2D+ / 2D-"| DMUX
    POGO -->|"1D+ / 1D-"| DMUX
    DMUX -->|"D+ / D- (27Ω)"| MCU
```

**Pin-level wiring (`USB-C = Priority`, `Pogo = Automatic Fallback`):**
- **`TPS2116DRLR`:**
  - `VIN1` (Pin 3) = `VBUS_USBC` (with `10 µF` ceramic cap, respecting USB inrush limit).
  - `VIN2` (Pin 6) = `VBUS_POGO` (with `10 µF` ceramic cap).
  - `MODE` (Pin 5) = tied to `VIN1`.
  - `PR1` (Pin 4) = resistor divider from `VIN1` (`R_top = 330 kΩ`, `R_bot = 100 kΩ` → switches at `V_REF = 1.0 V` ⇒ **`4.30 V`** threshold).
  - `VOUT` (Pins 2 & 7 tied together) = `5V_SYS` (feeds `TPS7A2033PDBVR` 3.3 V LDO and RGB LEDs).
  - `ST` (Pin 8, open-drain) = pulled up via **`10 kΩ` to `3.3V`** (from Pad's LDO), wired directly to `TS3USB221ARSER` `S` (Pin 9) and one `RP2040` GPIO (`USB_SRC_DET`).
- **`TS3USB221ARSER`:**
  - `VCC` (Pin 10) = `3.3V`; `OE#` (Pin 6) = `GND`.
  - `1D+` / `1D-` (Pins 1, 2) = **Pogo Dock** `D+` / `D-`.
  - `2D+` / `2D-` (Pins 3, 4) = **Rear USB-C** `D+` / `D-`.
  - `D+` / `D-` (Pins 8, 7) = `RP2040` USB `DP` / `DM` (via standard `27 Ω` series resistors).

| Physical State | `VIN1` (USB-C) | `VIN2` (Pogo) | `TPS2116` `VOUT` | `ST` (`S`) | `TS3USB221A` Route | Back-Feed Risk |
|---|---|---|---|---|---|---|
| **Docked Only** | `0 V` | `5 V` | `VIN2` (Pogo) | **LOW (`0 V`)** | `1D+/1D-` (**Pogo** → RP2040) | **None** (RCB active on `VIN1`) |
| **Standalone USB-C** | `5 V` | `0 V` | `VIN1` (USB-C) | **HIGH (`3.3 V`)** | `2D+/2D-` (**USB-C** → RP2040) | **None** (RCB active on `VIN2`; Pogo `0 V`) |
| **Both Connected** | `5 V` | `5 V` | `VIN1` (USB-C) | **HIGH (`3.3 V`)** | `2D+/2D-` (**USB-C** → RP2040) | **None** (RCB blocks Terminal ↔ PC cross-feed; Pogo `D+/D-` Hi-Z) |

**Seamless hot-handoff firmware hook:** Monitoring `USB_SRC_DET` (`ST`) with a pin-change interrupt on `RP2040` lets QMK briefly toggle the internal USB `D+` pull-up off for `50 ms` whenever the user plugs/unplugs USB-C while docked, forcing clean USB re-enumeration on the newly active host without power cycling.

---

## 3. MCU Selection & Zero-Install Web Configurator Compatibility

### 3.1 Candidate Comparison

| Criterion | **`RP2040` (`SC0914`)** *(Winner)* | **`STM32G0B1CBT6`** | **`STM32F072CBT6`** | **`ESP32-S3-WROOM-1-N16R8`** |
|---|---|---|---|---|
| **Core & Clock** | Dual Cortex-M0+ @ 133 MHz + 8× PIO | Cortex-M0+ @ 64 MHz | Cortex-M0 @ 48 MHz | Dual Xtensa LX7 @ 240 MHz |
| **Flash / RAM** | External 2 MB QSPI (`GD25Q16E`) / 264 KB | 128–512 KB / 144 KB | 128 KB / 16 KB *(tight!)* | 16 MB / 8 MB PSRAM |
| **QMK + Vial WebHID** | **Tier-1 native** (`vial-qmk`, zero size ceiling) | Native (`vial-qmk`) | Native, but 128 KB easily overflows w/ Vial + RGB Matrix + macros | **Not officially supported** in upstream QMK/Vial (custom firmware burden) |
| **Zero-Install Bootloader** | **ROM UF2 drag-and-drop** (unbrickable, zero drivers on macOS/Win/Linux) | USB DFU (needs WinUSB/Zadig on Windows or WebDFU) | USB DFU (needs WinUSB/Zadig on Windows) | `esptool-js` WebSerial (good, but requires custom web stack) |
| **Active Power Draw** | **~25–35 mA** (~1 mA USB suspend) | ~15–25 mA | ~20–30 mA | ~60–100 mA (overkill idle heat in tiny CNC shell) |
| **Verified Stock & Price** | **50k–83k+ LCSC / 10k+ DK** (`$0.70–$0.85`) + flash (`$0.40–$1.10`) | **0 DK / ~600 LCSC** (`$5.91–$7.96` — supply bottleneck) | ~15k DK / ~1.7k LCSC (`$2.50–$6.00`) | High stock (`$4.50` — shared w/ Terminal) |
| **PCB / BOM Fit** | `QFN-56` + `SOP-8` flash + `12 MHz` xtal + shared `3.3V` LDO | `LQFP-48`, expensive & scarce | `LQFP-48`, aging silicon | Large `18×25.5 mm` RF module wastes board space & needs RF window |

### 3.2 #1 Recommendation: `Raspberry Pi RP2040` (`SC0914`)

1. **Zero-install Wooting-grade browser UX:** Running `vial-qmk` on `RP2040` gives recipients instant WebHID keymap, multi-layer, macro, tap-dance, combo, and per-key/underglow RGB configuration in Chromium browsers with **zero IDE or driver install**. It works immediately at `vial.rocks`, and because `vial-kb/vial-web` is open-source, we can **self-host Vial Web directly inside `host/web/` on GitHub Pages** as a tab alongside the `OwO Terminal` WebSerial configurator.
2. **Unbrickable with Zero External Controls:** `RP2040`'s mask-ROM UF2 bootloader cannot be overwritten. Users enter bootloader via QMK `QK_BOOT` key combo or one click inside the web configurator, while an unpopulated internal `BOOTSEL` + `GND` pad pair satisfies bench recovery (matching `OwO Terminal`'s zero-external-button rule).
3. **Active QSPI Flash Selection (Important EOL Catch):** Legacy `W25Q16JVSNIQ` / `W25Q16JVSSIQ` / `W25Q16JVUXIQ` SKUs are now flagged **EOL/NRND** at DigiKey. Specify:
   - **Primary (Active):** **`GigaDevice GD25Q16ETIGR`** (16 Mbit / 2 MB, `SOP-8`, Active, 6.5k–8.5k+ DigiKey `$0.95–$1.10`, deep LCSC stock `$0.35–$0.65`, 100% compatible with QMK's default `w25q080` `boot2`).
   - **2nd Source (Active):** **`Winbond W25Q128JVSIQ`** (`SOIC-8`, Active, 49k–122k+ DigiKey, 8.5k–21k+ LCSC, `$1.36–$1.82` LCSC).
4. **BOM Consolidation with `OwO Terminal`:** `OwO Pad` reuses the exact Terminal MPNs for its `3.3 V` LDO (`TPS7A2033PDBVR`), ESD diodes (`USBLC6-2SC6`), RGB level shifter (`SN74LV1T34DBVR`), addressable LEDs (`SK6812MINI-E`), USB-C receptacle (`GCT USB4105-GF-A`), and `0603` passives.

---

## 4. Hot-Swap Socket, Lighting & Quiet Tactile Stock Switch Selection

### 4.1 Hot-Swap Socket, Switch Plate & Lighting

- **Hot-Swap Sockets:** 3× **`Kailh CPG151101S11`** (5-pin MX SMD hot-swap sockets, tens of thousands in stock at LCSC for **`~$0.025/ea`**, PCBWay turnkey standard). Standard **`19.05 mm`** center-to-center pitch matches Wooting UwU Stealth ergonomics and accepts any 3-pin or 5-pin MX switch.
- **Switch Plate & Acoustics:** Include a **`1.5 mm` matte-black FR4 (or polycarbonate) switch plate** plus a thin `Poron` plate-to-PCB foam sheet and bottom case foam. A plate guarantees zero wobble for 3-pin and 5-pin switches alike and kills hollow aluminum ping.
- **Per-Key RGB + Underglow:** 3× **`SK6812MINI-E`** (`LCSC C5149201`, shared MPN) reverse-mounted **south-facing** under each switch (eliminates Cherry-profile keycap interference) + 3× **`SK6812MINI-E`** along the perimeter illuminating a matching smoky polycarbonate **Diffuser Rim**. Driven off one `RP2040` PIO GPIO through **`TI SN74LV1T34DBVR`** (`SOT-23-5`), software-capped at **`≤120–150 mA`** in QMK (`RGB_MATRIX_MAXIMUM_BRIGHTNESS`) so total Pad draw stays **~150–190 mA** — comfortably inside Terminal's 500 mA Port 4 limit and 1.5 A total host budget.

### 4.2 Quiet Tactile Stock Switch Comparison (Top 5)

| Switch | Actuation / Peak / Bottom-Out | Travel | Pins & RGB Compatibility | Feel & Crispness (Anti-Mush) | Desk Noise Level | Factory Lube & Quality | Availability & Cost (3 pcs / unit) |
|---|---|---|---|---|---|---|---|
| **1. `TTC Silent Bluish White V2`** *(Winner)* | `42 g` / `~58 g` / `50 g` | `2.0 / 3.5 mm` | 3-pin *(some 5-pin batches)*; **clear PC top (great RGB)** | **Crispest bottom-out of the group.** Dual-silencing (bottom housing silicone + muted top rail) avoids spongy stem-pad mush; snappy medium-rounded bump. | **Very quiet** — soft muted "puc" (~38–42 dB); zero clack, office/call safe. | **Excellent** factory lube, dual-stage long spring, minimal wobble. | Moderate-to-good across mechanical vendors (`$0.60–$0.75/sw` → **`$1.80–$2.25`**) |
| **2. `Gazzew Boba U4` (`62g`, RGB Clear Top)** *(Runner-Up)* | `45 g` / `~60 g` / `62 g` | `1.7–2.0 / 3.6–4.0 mm` | **5-pin**; **must order RGB Clear Top** (standard white blocks LEDs) | Huge, immediate, D-shaped tactile bump right at the top; **softer/cushioned bottom-out** due to thick silicone stem pads. | **Quietest overall** (~35–38 dB); library/mic-proof dull thud. | Very tight tolerances; light factory spring/leaf lube (rails dry by design). | **Widest global stock** (RingerKeys, Thock King, RNDKBD; `$0.55–$0.70/sw` → **`$1.65–$2.10`**) |
| **3. `Lichicx Raw Silent Tactile`** *(Geon x Lichicx)* | `46 g` / `52–62 g` / `57.5 g` | `2.0 / 4.0 mm` | **5-pin**; PC top (good RGB) | Unique **Topre-dome-like** refined cushion, POM+PTFE low-friction stem, minimal mush & very low wobble. | **Ultra-quiet** (~36–40 dB), very clean acoustics. | **Best-in-class** stock factory lube; zero spring ping. | **Boutique / sporadic batches** (Geon, Divinikey; `$0.50–$0.65/sw` → **`$1.50–$1.95`**) |
| **4. `Akko V3 Penguin Silent Tactile`** | `43–45 g` / `~55 g` / `65 g` | `2.0 / 3.3 mm` | **5-pin**; opaque PA housing w/ **LED slot** (reduced RGB diffusion) | Crisp early P-shaped bump with short `3.3 mm` travel; slightly muted/cushioned bottom-out. | **Very quiet** (~38–42 dB), great office value. | Good factory lube for budget tier; slight stem wobble vs. TTC/Gazzew. | **High retail stock** (Akko direct, Amazon, 45-packs; `$0.30–$0.42/sw` → **`$0.90–$1.26`**) |
| **5. `Durock Shrimp Silent T1`** | `52 g` / `67 g` / `67 g` | `2.0 / 3.8 mm` | **5-pin**; translucent smoke housing (tints RGB slightly) | Heaviest, sharpest T1-style bump; firmer bottom-out than Boba U4, resists accidental presses. | **Quiet** (~38–43 dB), deeper damped thud. | Light factory lube; occasional leaf/spring tick out of box. | Good stock (Divinikey, Amazon, AliExpress; `$0.60–$0.75/sw` → **`$1.80–$2.25`**) |

### 4.3 Final Stock Switch Recommendation

- **#1 Stock Pick: `TTC Silent Bluish White V2`** — Because `OwO Pad` is a 3-key gift-grade desk instrument (frequent intentional triggers for Claude/AI macros, push-to-talk, media, or shortcuts), **tactile crispness without rubbery mush** matters more than shaving the last 2 dB of silence. TTC's bottom-housing silicone architecture feels genuinely mechanical while staying unobtrusive on calls, its clear PC top passes per-key RGB cleanly, and our `1.5 mm` switch plate stabilizes 3-pin or 5-pin housings identically.
- **Runner-Up (Drop-In Backup if TTC Stock Dips or Ultra-Silence Is Preferred): `Gazzew Boba U4 (62g, RGB Clear Top)`** — Ubiquitous authorized vendor network, 5-pin mount, unmistakable zero-pre-travel tactile event, and the quietest desk footprint in the industry. *(Always specify the **RGB Clear Top** SKU so per-key `SK6812MINI-E` illumination shines cleanly.)*

---

## 5. Estimated `OwO Pad` Unit BOM (Qty 10–25 vs. Qty 100)

Target envelope matching `OwO Terminal`'s industrial design: `~75 × 48 × 24 mm` (same `75 mm` width as Wooting UwU Stealth, bead-blasted matte-black CNC 6061 aluminum top shell, CNC C360 brass/304 SS weighted base, smoky PC Diffuser Rim).

| Subsystem | Part / Description | Manufacturer | Package | Qty | Qty 10–25 Ext. ($) | Qty 100 Ext. ($) | Notes |
|---|---|---|---|---:|---:|---:|---|
| **MCU** | `RP2040` (`SC0914`) Dual Cortex-M0+ | Raspberry Pi | QFN-56 | 1 | 0.85 | 0.70 | 50k–83k+ LCSC / 10k+ DK |
| **Flash** | `GD25Q16ETIGR` 16 Mbit (2 MB) QSPI NOR Flash | GigaDevice | SOP-8 | 1 | 0.75 | 0.50 | Active; 2nd source `W25Q128JVSIQ` |
| **Clock** | 12.000 MHz Crystal (±30 ppm, 12–18 pF) | Abracon / NDK | SMD-3225 | 1 | 0.30 | 0.20 | Standard multi-source |
| **Power Mux** | `TPS2116DRLR` 2.5 A Priority Power Mux w/ RCB | Texas Instruments | SOT-583 | 1 | 0.95 | 0.55 | 32k+ DK / 55k+ LCSC |
| **USB Data Mux** | `TS3USB221ARSER` 1.1 GHz USB 2.0 1:2 Switch | Texas Instruments | UQFN-10 | 1 | 0.65 | 0.30 | 15k+ DK / 97k+ LCSC *(alt: `FSUSB42MUX`)* |
| **3.3V LDO** | `TPS7A2033PDBVR` Ultra-Low-Noise 3.3V LDO | Texas Instruments | SOT-23-5 | 1 | 0.35 | 0.20 | Shared MPN w/ OwO Terminal |
| **ESD** | `USBLC6-2SC6` Dual-Line USB 2.0 ESD Protection | STMicroelectronics | SOT-23-6 | 2 | 0.70 | 0.50 | Shared MPN (USB-C + Pogo) |
| **RGB Shifter** | `SN74LV1T34DBVR` 3.3V→5V Level Shifter | Texas Instruments | SOT-23-5 | 1 | 0.18 | 0.12 | Shared MPN w/ OwO Terminal |
| **RGB LEDs** | `SK6812MINI-E` Reverse-Mount Addressable RGB | Opsco | 3.2×2.8 mm | 6 | 0.42 | 0.30 | Shared MPN (3 per-key + 3 underglow) |
| **Hot-Swap** | `CPG151101S11` 5-Pin MX Hot-Swap Sockets | Kailh | SMD | 3 | 0.15 | 0.09 | 10k+ LCSC (`~$0.025`/ea) |
| **USB-C Port** | `USB4105-GF-A` 16-Pin USB 2.0 Receptacle | GCT | SMD/TH | 1 | 0.75 | 0.55 | Shared MPN; 40k–80k+ DK |
| **Dock (Pad Side)** | `Mill-Max 399-10-104-10-008000` Target + 2× N52 `Ø6×3 mm` | Mill-Max / K&J | 2.54 mm / Disc | 1 set | 2.50 | 1.80 | Drops to ~$0.90 if using ENIG PCB target pads |
| **Passives** | Consolidated `0603` R/C (~30 pcs: 5.1k, 27Ω, 10k, 330k/100k, MLCCs) | Yageo / Murata | 0603 | 1 lot | 0.85 | 0.55 | Shared values w/ Terminal |
| **PCB + Plate + PCBA** | 4-Layer ENIG PCB (~70×38 mm) + SMT + 1.5 mm FR4 Switch Plate | PCBWay | Custom | 1 set | 5.50 | 3.20 | Single-sided SMT (sockets + LEDs on bottom) |
| **Stock Switches** | `TTC Silent Bluish White V2` Quiet Tactile MX | TTC | 3/5-Pin MX | 3 | 2.10 | 1.65 | Alt: `Gazzew Boba U4 62g RGB` (~$1.95 / $1.50) |
| **Keycaps** | 1U Thick Matte-Black PBT Keycaps (Blank or Subtle Legend) | OEM / KBDfans | Cherry/OEM | 3 | 1.80 | 1.05 | Matches matte-black anodized shell |
| **CNC Top Shell** | CNC 6061 Aluminum, Bead-Blasted Matte-Black Anodized | PCBWay CNC | Custom CNC | 1 | 14.50 | 10.50 | Early proto: MJF PA12 (~$6–$8) |
| **Weighted Base** | CNC C360 Brass or 304 Stainless Base Plate | PCBWay CNC | Custom CNC | 1 | 7.50 | 5.50 | Low-CG desk heft |
| **Diffuser Rim** | Smoky-Translucent Polycarbonate Underglow Rim | PCBWay CNC/SLA | Custom PC | 1 | 1.20 | 0.80 | Matches Terminal Diffuser Rim |
| **Foams & Misc** | Poron plate/case foam, recessed silicone foot pad, M2 SS screws | McMaster / Die-Cut | Assorted | 1 lot | 2.00 | 1.35 | Kills ping; hides bottom screws |
| **Total `OwO Pad` BOM** | | | | | **$44.00** | **$30.41** | **Range: ~$40–$48 (qty 10–25) / ~$28–$34 (qty 100)** |

### Terminal-Side Delta (Hub Port 4 Dock Hardware)

Adding the matching magnetic pogo dock to `OwO Terminal` (`USB2514B` Port 4) adds **~$8.50** (qty 10–25) / **~$6.20** (qty 100) to the Terminal BOM:
- `Mill-Max 829-22-004-20-001101` 4-pos R/A spring pogo header (`~$6.20` / `~$4.70`)
- `TI TPS2553DBVR` Port 4 current-limited switch (`$0.85` / `$0.55`, shared MPN)
- `ST USBLC6-2SC6` Port 4 ESD protection (`$0.35` / `$0.25`, shared MPN)
- Optional `TI DRV5032` Hall-effect dock-presence enable (`$0.35` / `$0.25`) + 2× N52 `Ø6×3 mm` magnets (`$0.75` / `$0.45`).
