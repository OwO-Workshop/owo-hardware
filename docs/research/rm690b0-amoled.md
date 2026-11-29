# Research: 2.41" 600×450 RM690B0 QSPI AMOLED Bare Panel, FPC Interface & Power Rails

- **Issue:** `#4` (unblocks `#7` Single Motherboard schematic/PCB and `#9` firmware bring-up)
- **Date:** 2026-11-29
- **Policy Alignment:** `docs/SPEC.md`, `docs/adr/0001-tier1-single-motherboard-bom.md`, `docs/adr/0003-241-amoled-and-sealed-foley-acoustics.md`

---

## Executive Decisions

1. **Bare Panel Family:** Standard **BOE 2.41" (2.4" nominal) 450×600 LTPS AMOLED** driven by **Raydium RM690B0** (`B024JMV-N50-6DP0` / `024JMV-N50-6DP0`; distributor equivalents: Good Display `GDOJ024C45`, Densitron `DMA024QZHXNT0-1A`, DisplayModule `DMKTO0240R4CA`), ordered **non-touch** (or leaving the separate 6-pin touch tail unpopulated).
2. **Mating FPC Connector:** **45-pin, 0.3 mm pitch, dual-contact back-flip ZIF FPC** — **`Hirose FH35C-45S-0.3SHW(50)`** (primary, 0.9 mm height; ~2,008 DigiKey stock, ~$3.73 @ qty 1) with **`Molex 502598-4591`** (second source, 1.15 mm height, DigiKey/Mouser stocked).
3. **Power-Rail Architecture (Tier-1 BOM):** Do **not** copy LilyGo T4-S3's WLCSP `BV6804` (non-Tier-1, chip-scale BGA) or Waveshare's proprietary 30-pin on-FPC boost module, and **do not** use `TPS65631W`/`TPS65632` (fixed `+4.6 V` `ELVDD` exceeds this panel's `+3.6 V` nominal spec). Instead, power the Display Sub-Block directly from **5 V VBUS** using:
   - **`TI LM27762DSSR`** (`12-WSON`, 25k+ DigiKey / 18k+ Mouser / 39k+ LCSC, ~$1.71 @ qty 10) → low-noise, inductorless **`ELVDD = +3.60 V`** and **`ELVSS = −3.61 V`** (up to ±250 mA; panel max draw is 72.4 mA).
   - **`TI TPS7A2033PDBVR`** (`SOT-23-5`, 7.5k+ DigiKey / 91k+ LCSC, ~$0.10–$0.35; drop-in alternates `TLV75533PDBVR` / `LP5907MFX-3.3/NOPB`) → isolated clean **`3.3 V`** for `VCI` and `VDDIO`.
4. **QSPI Routing & FPS Reality:** Route QSPI to **`ESP32-S3` native `SPI2` IO MUX pins (`GPIO 9–14`)** so firmware can run 100% in-spec at **40 MHz** (37 FPS full-frame ceiling; **60 FPS TE-synced** via partial dirty-rect updates for Avatar States) while keeping the hardware option for **80 MHz** full-frame testing.
5. **BOM Budget Alert:** `hardware/BOM.md` budgets **$16.50** for display + FPC. Realistic small-batch landed cost at **qty 10–25** is **$28–$38** (~$24–$34 bare panel + ~$3.50 connector), dropping to **$16–$22** at **qty 100+**.
6. **Pre-PCB Firmware Dev Board (`#9`):** Confirmed **`Waveshare ESP32-S3-Touch-AMOLED-2.41`** (**SKU `30563`** bare ~$50–$55 / **SKU `30589`** enclosed ~$60–$65). Watch **V1 vs V2 (`Rev2.0`)** pin differences.

---

## 1. Bare Panel Part Numbers, Mechanical Envelope & FPC Connector

### 1.1 Canonical Panel & Cross-References

All mainstream 2.41" 450×600 / 600×450 `RM690B0` rigid AMOLED modules share the same underlying BOE LTPS glass (`024JMV` family, natively 450×600 portrait rotated 90° in software to 600×450 4:3 landscape):

| Source / Vendor | Part Number | Touch Variant | Notes |
|---|---|---|---|
| **BOE / OEM Glass** | `B024JMV-N50-6DP0` / `024JMV-N50-6DP0` | Bare glass (no TP) | Canonical OEM glass code used across Shenzhen suppliers (`Panox`, `Hicenda`, `Youritech`, `DooMaker`, `ET-024JMV-N50-6DP0`, `ZB024JMV-N50-6DP0`). |
| **Good Display** | `GDOJ024C45` | Bare rigid AMOLED | MOQ 1 sample available; 45-pin FPC. |
| **Densitron** | `DMA024QZHXNT0-1A` | Bare rigid AMOLED | Published electrical test conditions (`ELVDD = +3.6 V`, `ELVSS = −3.6 V`, `I_ELVSS = 67 mA` typ / `72.4 mA` max). |
| **DisplayModule** | `DMKTO0240R4CA` | Bare rigid AMOLED | Direct western e-commerce sample availability (~$59–$69 single unit). |

> **Important architectural finding from primary schematics:**
> - **LilyGo T4-S3** (`T4-S3-240719.pdf`, Sheet 3) uses this exact **45-pin bare panel FPC** directly into `FH35C-45S-0.3SHW(50)`, with capacitive touch on a completely separate 6-pin FPC (`AFC04-S06ECA-00`). For UWU-terminal, buying the bare non-touch SKU (or leaving any touch tail unconnected) cleanly enforces zero external controls.
> - **Waveshare `ESP32-S3-Touch-AMOLED-2.41 V2`** (`ESP32-S3-Touch-AMOLED-2.41-Schematic-V2.0.pdf`) does **not** expose the 45-pin bare glass FPC on its main PCB. It mates a custom **30-pin B2B connector (`J9`)** to a Waveshare display sub-assembly that integrates an on-FPC boost regulator and touch lines. Do **not** design our Single Motherboard around Waveshare's proprietary 30-pin B2B pinout.

### 1.2 Mechanical Dimensions & Mounting

| Parameter | Specification | Primary Source |
|---|---|---|
| **Diagonal** | 2.41" (2.4" nominal) | BOE `024JMV` / DisplayModule / Good Display |
| **Resolution & Pixel Pitch** | `450 (RGB) × 600` native (`600 × 450` landscape), `81.6 × 81.6 µm` (~311 PPI) | DisplayModule / Panelook |
| **Active Area** | **`36.72 × 48.96 mm`** (portrait) / **`48.96 × 36.72 mm`** (landscape) | DisplayModule / Panelook *(note: Good Display web summary has a typo printing 31.72; `450 × 0.0816 mm = 36.72 mm`)* |
| **Panel Outline (Glass)** | **`38.72 × 51.56 mm`** (portrait) / **`51.56 × 38.72 mm`** (landscape) | DisplayModule / Good Display `GDOJ024C45` |
| **Nominal Bezel Margins** | ~1.0 mm left/right/top; ~1.6 mm bottom chin (FPC/COF side) | Derived from outline vs. active area; verify exact asymmetrical chin offset on vendor CAD drawing before CNC cut |
| **Module Thickness (Non-Touch)** | **`0.90 mm` typ** (rigid glass + polarizer; ~0.5–0.9 mm depending on rear foam/EMI tape; add cover lens if used) | Good Display `GDOJ024C45` / Chance Display |
| **Luminance / Contrast** | ~680–800 cd/m² (nits), 100,000:1 | Panox / Good Display / Densitron |
| **Operating Temp** | −20 °C to +80 °C | Densitron `DMA024QZHXNT0-1A` |
| **FPC Tail Geometry & Bend** | 45-pin 0.3 mm staggered dual-row gold fingers, ~0.3 mm stiffener thickness at termination; keep bend radius **≥ 0.6 mm** (target **≥ 1.0–1.5 mm** inside enclosure) and never crease near glass COF bond or stiffener edge | Standard rigid-AMOLED FPC rules; confirm exact FPC tail length/exit offset against ordered vendor drawing prior to PCB rev 1 freeze |
| **Enclosure Mounting** | Rigid AMOLED glass must sit in a CNC recessed pocket with thin **die-cut matte-black 3M VHB / acrylic PSA perimeter tape** (0.2–0.3 mm) + compressible PORON foam backing pad behind the glass so thermal/mechanical stress never loads the substrate. Flush matte/anti-glare PMMA or Gorilla cover glass optional (or exposed polarizer flush-bezel with protective lip). | Industrial design baseline for CNC 6061 housing |

### 1.3 Mating FPC Connector (Board Side)

The bare panel's 45-pin staggered 0.3 mm FPC tail mates with standard dual-contact back-flip 0.3 mm ZIF connectors (verified on `T4-S3-240719.pdf` Sheet 3 `P8`):

| Role | Manufacturer & MPN | Specs | Stock & Est. Price | Notes |
|---|---|---|---|---|
| **Primary** | **Hirose `FH35C-45S-0.3SHW(50)`** (alt pack `(99)`) | 45-pos, 0.3 mm pitch, 0.9 mm mated height, back-flip, top/bottom dual contact, SMT | DigiKey: **~2,008 in stock** (~$3.73 @ 1, ~$2.50–$3.00 @ 10–100); Mouser & TME stocked | Verified exact MPN used on LilyGo T4-S3; Tier-1 Hirose longevity. Note: sparse on LCSC — PCBWay turnkey sources from DigiKey/Mouser or consignment. |
| **Second Source** | **Molex `502598-4591`** (`5025984591`) | 45-pos, 0.3 mm pitch, 1.15 mm mated height, Easy-On back-flip, dual contact, SMT | DigiKey & Mouser stocked | Commonly listed on `024JMV-N50-6DP0` panel datasheets. Verify pad footprint differences before substituting; lock one footprint per PCB rev. |

---

## 2. Electrical Interface, Complete 45-Pin Pinout & ESP32-S3 Performance

### 2.1 Complete 45-Pin Bare Panel FPC Pinout (`P8`)

Verified pin-for-pin from LilyGo `T4-S3-240719.pdf` Sheet 3 (`FH35C-45S-0.3SHW(50)`) cross-checked against Raydium `RM690B0 DataSheet_V0.2.pdf` Sections 4.1–4.4:

| Pin | Panel Signal | Dir | UWU-terminal Net / Connection | Notes |
|---:|---|---|---|---|
| 1, 2 | `GND` | P | `GND` | Ground return |
| 3, 4 | `ELVSS` | P | `OLED_ELVSS` (**−3.61 V**) | From `LM27762` `OUT−` + local `10 µF` + `100 nF` MLCC |
| 5 | `GND` | P | `GND` | Ground |
| 6, 7 | `ELVDD` | P | `OLED_ELVDD` (**+3.60 V**) | From `LM27762` `OUT+` + local `10 µF` + `100 nF` MLCC |
| 8 | `GND` | P | `GND` | Ground |
| 9 | `VCI` | P | `OLED_VDD3V3` (**+3.30 V**) | Clean LDO (`TPS7A2033P`); RM690B0 spec `2.70–3.60 V`; feeds internal `AVDD`/`VGH`/`VGL`/`VCL` charge pumps |
| 10 | `GND` | P | `GND` | Ground |
| 11 | `VDDIO` | P | `OLED_VDD3V3` (**+3.30 V**) | RM690B0 spec `1.65–3.30 V`; **3.3 V eliminates level shifters** with ESP32-S3 |
| 12 | `GND` | P | `GND` | Ground |
| 13 | `TE1` | O | `NC` | Secondary TE / status pin; leave open |
| 14 | `SWIRE` | O | `TP_SWIRE` (open) | RM690B0 Sec 4.4: *"If not used, please open this pin."* Route to bench test pad only |
| 15 | `TE` | O | `DISP_TE` → `ESP32-S3 GPIO21` | Tearing Effect (VSYNC) output, active via DCS `0x35` |
| 16 | `RESX` | I | `DISP_RST` → `ESP32-S3 GPIO8` (via `33 Ω`) | Active-low hardware reset; `10 kΩ` pull-up to `OLED_VDD3V3` |
| 17 | `GND` | P | `GND` | Ground |
| 18 | `SDI_RDX` | I/O | `DISP_D0` → `ESP32-S3 GPIO11` (`FSPID`, `33 Ω`) | QSPI Data 0 (command + pixel lane 0) |
| 19 | `DCX` | I/O | `DISP_D1` → `ESP32-S3 GPIO13` (`FSPIQ`, `33 Ω`) | QSPI Data 1 |
| 20 | `SCL` | I | `DISP_CLK` → `ESP32-S3 GPIO12` (`FSPICLK`, `33 Ω`) | QSPI Clock |
| 21 | `CSX` | I | `DISP_CS` → `ESP32-S3 GPIO10` (`FSPICS0`, `33 Ω`) | QSPI Chip Select (active low) |
| 22 | `D0` | I/O | `DISP_D2` → `ESP32-S3 GPIO14` (`FSPIWP`, `33 Ω`) | QSPI Data 2 |
| 23 | `D1` | I/O | `DISP_D3` → `ESP32-S3 GPIO9` (`FSPIHD`, `33 Ω`) | QSPI Data 3 |
| 24–29 | `D2`–`D7` | I | `NC` | Unused 8-bit MCU parallel data lines |
| 30 | `GND` | P | `GND` | Ground |
| 31 | `IM1` | I | Tie to `OLED_VDD3V3` (`10 kΩ`) | `IM[1:0] = 2'b10` selects **QUAD-SPI** (RM690B0 Sec 4.4) |
| 32 | `IM0` | I | Tie to `GND` | `IM[1:0] = 2'b10` selects **QUAD-SPI** |
| 33, 34 | `GND` | P | `GND` | Ground |
| 35, 36 | `D0P`, `D0N` | I | `NC` | Unused MIPI DSI lane 0 |
| 37, 38 | `GND` | P | `GND` | Ground |
| 39, 40 | `CLKP`, `CLKN` | I | `NC` | Unused MIPI DSI clock |
| 41, 42 | `GND` | P | `GND` | Ground |
| 43 | `MTP` | P | `NC` | Factory OTP programming pin; leave open |
| 44, 45 | `GND` | P | `GND` | Ground |
| 46, 47 | Mechanical Tabs | — | `GND` | Connector retention pads tied to PCB ground plane |

> **Series termination:** Place `33 Ω` `0603` series resistors close to the ESP32-S3 on `CLK`, `CS`, `D0–D3`, and `RST` to damp ringing and meet RM690B0's 3.5 ns rise/fall spec without EMI spikes.

### 2.2 ESP32-S3-WROOM-1-N16R8 GPIO Compatibility & Native IO MUX Advantage

On `ESP32-S3-WROOM-1-N16R8`, internal 16 MB Flash and 8 MB Octal PSRAM occupy `GPIO 26–37`, USB D−/D+ use `GPIO 19–20`, UART0 uses `GPIO 43–44`, and strapping pins are `GPIO 0, 3, 45, 46`.

Routing the Display Sub-Block onto **`SPI2` (`FSPI`) native IO MUX pins** avoids every conflict and bypasses the ESP32-S3 GPIO Matrix (which caps reliable SPI speed at ~40 MHz):

| Display Signal | Recommended UWU-terminal GPIO | ESP32-S3 Native IO MUX | Waveshare V2 Dev Board Pin *(for `#9` diff)* |
|---|---|---|---|
| `DISP_CS` | **`GPIO10`** | `FSPICS0` (direct) | `GPIO9` (GPIO Matrix) |
| `DISP_CLK` | **`GPIO12`** | `FSPICLK` (direct) | `GPIO10` (GPIO Matrix) |
| `DISP_D0` | **`GPIO11`** | `FSPID` (direct) | `GPIO11` |
| `DISP_D1` | **`GPIO13`** | `FSPIQ` (direct) | `GPIO12` (GPIO Matrix) |
| `DISP_D2` | **`GPIO14`** | `FSPIWP` (direct) | `GPIO13` (GPIO Matrix) |
| `DISP_D3` | **`GPIO9`** | `FSPIHD` (direct) | `GPIO14` (GPIO Matrix) |
| `DISP_RST` | **`GPIO8`** | General GPIO | `TCA9554 EXIO0` |
| `DISP_TE` | **`GPIO21`** | General GPIO | `GPIO21` |
| `DISP_VDD_EN` | **`GPIO17`** (with `10 kΩ` PD) | General GPIO | Tied high (`3V3`) |
| `DISP_EL_EN` | **`GPIO18`** (with `10 kΩ` PD) | General GPIO | On-FPC `OLED_EN` (`3V3`) |

*(All `GPIO 1–7`, `15–16`, `38–42`, `47–48` remain free for `MAX98357A` I2S audio and diagnostics.)*

### 2.3 RM690B0 QSPI Timing, Driver Quirks & Achievable FPS at 600×450 RGB565

From Raydium `RM690B0 DataSheet_V0.2.pdf` Section 7.6.2 (QUAD-SPI Characteristics):
- **Minimum Write Clock Cycle (`tSCYC`):** **`20 ns` → `50 MHz` maximum datasheet-guaranteed write clock** (`tSCH/tSCL ≥ 6.5 ns`, `tSISU/tSIH ≥ 4 ns`).
- **Minimum Read Clock Cycle:** `150 ns` (`6.67 MHz`).
- **ESP32-S3 `SPI2` clock dividers:** Derived from `80 MHz` APB clock → integer steps are **`80 MHz`** (`/1`), **`40 MHz`** (`/2`), **`26.67 MHz`** (`/3`). Waveshare's official `esp_lcd_sh8601.h` defaults to **`40 MHz`**.

**Exact Bandwidth & Frame-Rate Math (`600 × 450` RGB565 = `270,000 px × 2 B` = `540,000 bytes/frame`):**

| Mode | QSPI Clock | Raw Bandwidth | Full-Frame Transfer Time | Theoretical Max FPS | Practical Sustained FPS (Octal PSRAM + GDMA) | Spec Compliance |
|---|---:|---:|---:|---:|---:|---|
| **In-spec Full Frame** | **40 MHz** | 20.0 MB/s | 27.0 ms | 37.0 FPS | **30–34 FPS** | 100% within RM690B0 50 MHz spec |
| **In-spec Dirty-Rect (40% screen)** | **40 MHz** | 20.0 MB/s | 10.8 ms | 92.6 FPS | **60 FPS TE-synced** (`16.67 ms`) | 100% within RM690B0 50 MHz spec |
| **Overclocked IO MUX Full Frame** | **80 MHz** | 40.0 MB/s | 13.5 ms | 74.1 FPS | **50–60 FPS TE-synced** | Exceeds 50 MHz RM690B0 rating — bench-validate per lot before relying on it |

**Key firmware takeaways for `#9`:**
- **Design Avatar States around dirty-rect partial refreshes at 40 MHz** (e.g., animated eyes, mouth, waveforms, progress bars on true-black AMOLED background) to hit rock-solid **60 FPS TE-synced** with zero overclocking risk. Full-screen transitions and Status Card swaps run smoothly at ~30–34 FPS at 40 MHz.
- **Keep PSRAM double-buffering + internal SRAM DMA ping-pong strips** (`MALLOC_CAP_DMA`, ~1/10 screen = 54 KB per strip, as used in Waveshare's `example_qspi_with_ram.c`) so PSRAM reads overlap cleanly with QSPI DMA.
- **RM690B0 Panel Quirks (verified in Waveshare `example_qspi_with_ram.c`):**
  1. **16-pixel GRAM offset:** RM690B0 is a 480×600 controller driving a 450×600 glass; add **`+16`** to `y1/y2` in 600×450 landscape (`0x36 = 0x30`) or **`+16`** to `x1/x2` in 450×600 portrait.
  2. **2-pixel window alignment:** `CASET`/`RASET` dirty rectangles must round `x1, y1` down to even (`2M`) and `x2, y2` up to odd (`2N+1`).
  3. **Native brightness dimming:** Controlled over QSPI via MIPI DCS command **`0x51` (`WRDISBV`, `0x00–0xFF`)** — no external PWM or `SWIRE` dimming required.

---

## 3. Power Rails & Tier-1 Modular Display Sub-Block Design

### 3.1 Exact Bare Panel Power Requirements

Verified from Raydium `RM690B0 DataSheet_V0.2.pdf` (Sec 2, 7.4.1, 8.4) and Densitron `DMA024QZHXNT0-1A` (`B024JMV` glass):

| Rail | FPC Pin(s) | Panel Spec (Typ / Range) | Typical / Max Current | Purpose |
|---|---|---|---|---|
| **`VDDIO` (`VDDI`)** | 11 | **3.30 V** (`1.65–3.30 V` RM690B0 spec) | ~2–5 mA | QSPI / logic I/O buffers |
| **`VCI` (`VDD`)** | 9 | **3.30 V** (`2.70–3.60 V` RM690B0 spec) | ~10–15 mA | Analog core + internal charge pumps generating `AVDD` (4.5–6.5 V), `VCL` (−3.5 to −5 V), `VGH` (+3 to +12 V), `VGL` (−2 to −12 V) |
| **`ELVDD`** | 6, 7 | **+3.60 V** typ | **67 mA typ / 72.4 mA max** | Positive OLED anode supply (total white-screen `Pnl`: **483 mW typ / 526 mW max**) |
| **`ELVSS`** | 3, 4 | **−3.60 V** typ | **67 mA typ / 72.4 mA max** | Negative OLED cathode return |
| **`AVDD` (external)** | *None* | *Not required* | — | Generated internally by RM690B0 from `VCI` |
| **`SWIRE`** | 14 | *Optional* | — | Only needed for SWIRE-controlled mobile PMICs (`BV6804`/`SGM3804`); left open when MCU sequences `EN+`/`EN−` |

### 3.2 Reference Designs vs. Tier-1 PMIC Trade Study

| Candidate | Vendor & Package | Input Range | Outputs | Stock & Price | Verdict for UWU-terminal |
|---|---|---|---|---|---|
| **Waveshare V2 approach** | Proprietary on-FPC PMIC (30-pin B2B) | 3.3 V | Hidden on custom FPC | Single-source dev module | **Reject** — proprietary pinout breaks multi-year bare-panel sourcing & OEM adoptability. |
| **LilyGo T4-S3: `BV6804`** | Bravotek, `WLCSP-16` (4×4 BGA) | 3.4–5.5 V | `AVDD` 3.3 V + SIBO `OVDD`/`OVSS` via SWIRE (`0x5A=0x51, 0x5B=0x2E`) | Chinese specialty; not on DigiKey/Mouser | **Reject** — violates Tier-1 BOM Policy (non-Tier-1 vendor + fine-pitch WLCSP). |
| **`SGM3804` / `SGM38042`** | SG Micro, `WLCSP` / `TDFN` | 2.9–4.5 V | Dual boost/invert | LCSC only | **Reject** — non-Tier-1 vendor; not DigiKey/Mouser stocked. |
| **`TI TPS65631WDSKR`** / **`TPS65632ARTER`** | TI, `10-SON` / `16-WQFN` | **2.9–4.5 V** *(cannot use 5 V VBUS)* | **Fixed `+4.6 V`** `VPOS`, SWIRE `−1.4 to −4.4/−5.4 V` `VNEG` | DigiKey: 3.4k (`631W`) / 1.4k (`632A`); sparse on LCSC | **Reject for `B024JMV` glass** — fixed `+4.6 V` `ELVDD` does not match this panel's `+3.6 V` nominal rail; requires 3.3 V input instead of 5 V VBUS. *(Keep as alternate only if a future panel rev mandates +4.6 V ELVDD.)* |
| **`TI TPS65130RGER`** | TI, `24-VQFN` (4×4 mm) | 2.7–5.5 V | Adjustable boost + invert (up to ±15 V, 700 mA sw) | DigiKey/Mouser stocked (~$3.68); sparse LCSC | **Viable Fallback** — higher cost, needs 2 inductors + Schottky diodes, higher switching ripple near antenna/audio. |
| **`ADI ADP5070ACPZ` / `LT3463EDD`** | Analog Devices, `20-LFCSP` / `10-DFN` | 2.85–15 V | Adjustable ±39 V dual switching | DigiKey stocked (~$5–$9) | **Reject** — overkill voltage rating, expensive ($5–$9), requires inductors. |
| **`TI LM27762DSSR` + `TI TPS7A2033PDBVR`** | **TI, `12-WSON` (3×2 mm) + `SOT-23-5`** | **2.7–5.5 V** (direct from **5 V VBUS**) | **Resistor-set `±1.5 V to ±5.0 V`** @ **±250 mA** + clean **3.3 V** @ 300 mA | **`LM27762DSSR`:** 25.3k DigiKey ($1.71 @ 10, $1.39 @ 100), 18k Mouser, 39.1k LCSC. **`TPS7A2033P`:** 7.5k DigiKey ($0.35), 91k LCSC ($0.10). | **RECOMMENDED WINNER** — 100% Tier-1 TI, standard packages, zero inductors, ultra-low LDO ripple, active output discharge, resistor-tunable for future panels. |

### 3.3 Recommended Display Power Circuit (Ready for Fusion Electronics `#7`)

**1. Bipolar OLED Pixel Supply (`U_DISP_EL`: `TI LM27762DSSR`, 12-WSON):**
- **Input:** `5V_VBUS` (4.75–5.25 V) with `10 µF` + `100 nF` `0603` X7R/X5R decoupling (`≥ 10 V` rated). Directly off 5 V VBUS so OLED load never taxes the `TPS562201` 3.3 V buck.
- **Charge pump passives:** Flying cap `C_FLY = 1 µF` (`0603`, ≥ 10 V X7R), CP reservoir `C_CP = 2.2 µF` (`0603`, ≥ 10 V X7R), output caps `C_OUT+ = C_OUT− = 10 µF` (`0603`, ≥ 10 V X5R) + `100 nF` at the FPC pins.
- **Output Voltage Setting (`V_REF+ = +1.20 V`, `V_REF− = −1.22 V`, bottom resistor `≥ 50 kΩ` per TI datasheet):**
  - `ELVDD` (`OUT+`): `R_P1 = 200 kΩ` (1%, 0603), `R_P2 = 100 kΩ` (1%, 0603) → `1.20 × (1 + 200/100) = +3.60 V`.
  - `ELVSS` (`OUT−`): `R_N1 = 196 kΩ` (1%, 0603), `R_N2 = 100 kΩ` (1%, 0603) → `−1.22 × (1 + 196/100) = −3.611 V` *(or consolidate BOM with `200 kΩ / 100 kΩ` → `−3.66 V`)*.
- **Headroom & Thermal Verification:**
  - Worst-case `VBUS = 4.75 V`, max panel load `72.4 mA` (budgeting 100 mA peak): charge pump drop `100 mA × 2.5 Ω = 0.25 V` → CP rail = `−4.50 V`; negative LDO dropout is only `30 mV @ 100 mA`, leaving **`0.86 V` margin** above dropout for `−3.61 V`. Positive LDO dropout is `45 mV @ 100 mA`, leaving **`1.10 V` margin** above dropout for `+3.60 V`.
  - Thermal dissipation at max 72.4 mA white screen: `P_diss ≈ 2 × (5.0 − 3.6) × 0.0724 ≈ 0.203 W`. With `R_θJA = 62.2 °C/W` (thermal pad stitched to GND plane via 4× 0.3 mm vias), **`ΔT ≈ +12.6 °C`** above ambient.
- **Enable & Active Discharge:** Tie `EN+` and `EN−` together to `DISP_EL_EN` (`ESP32-S3 GPIO18` with `10 kΩ` pull-down). When `DISP_EL_EN` goes low, `LM27762` engages internal active discharge switches to bleed `ELVDD`/`ELVSS` cleanly to `0 V`.

**2. Clean Display Logic & Analog Supply (`U_DISP_VDD`: `TI TPS7A2033PDBVR`, SOT-23-5):**
- **Input:** `5V_VBUS` (`1 µF` `0603` in, `10 µF` + `100 nF` `0603` out) → **`OLED_VDD3V3` (+3.30 V)** feeding both `VCI` (Pin 9) and `VDDIO` (Pin 11).
- **Enable:** Driven by `DISP_VDD_EN` (`GPIO17` with `10 kΩ` pull-down) so firmware can perform a true hard power-cycle of the AMOLED controller on recovery without resetting the MCU.
- **Pin-Compatible Drop-In Alternates:** `TI TLV75533PDBVR` (70k+ LCSC) and `TI LP5907MFX-3.3/NOPB` (213k+ DigiKey / 8k+ LCSC).

**3. Power-On / Power-Off Sequence (RM690B0 Sec 8.4 Compliant):**
- **Power-On:**
  1. Keep QSPI pins & `DISP_RST` low; assert `DISP_VDD_EN = HIGH` (`VCI` + `VDDIO` rise to 3.3 V). Wait `≥ 10 ms`.
  2. Pulse `DISP_RST` low `≥ 10 ms`, then high. Wait `≥ 20 ms`.
  3. Send QSPI init commands (`0xFE=0x20`, `0x26=0x0A`, `0x24=0x80`, `0xFE=0x00`, `0x3A=0x55`, `0x35=0x00`, `0x51=0x00`, `0x11 SLPOUT`). Note: omit LilyGo's `0x5A`/`0x5B` BV6804 SWIRE commands.
  4. Assert `DISP_EL_EN = HIGH` (`ELVDD = +3.6 V`, `ELVSS = −3.6 V` ramp cleanly). Wait `≥ 80 ms`.
  5. Write initial black frame to GRAM, send `0x29` (`DISPON`), ramp `0x51` (`WRDISBV`) to configured brightness.
- **Power-Off / Sleep:**
  1. Send `0x28` (`DISPOFF`), `0x10` (`SLPIN`).
  2. De-assert `DISP_EL_EN = LOW` (active discharge bleeds `ELVDD`/`ELVSS`). Wait `≥ 85 ms` (>5 frames @ 60 Hz).
  3. De-assert `DISP_RST = LOW`, set QSPI pins low/Hi-Z, de-assert `DISP_VDD_EN = LOW`.

---

## 4. Sourcing, Realistic Pricing & Longevity Risk Mitigation

### 4.1 Bare Panel Sourcing Channels & Pricing

| Channel | SKU / Reference | MOQ | Est. Lead Time | Unit Price (Qty 1–5) | Est. Unit Price (Qty 10–25) | Est. Unit Price (Qty 100) | Notes |
|---|---|---|---|---:|---:|---:|---|
| **Good Display** (`good-display.com`) | `GDOJ024C45` | 1 pc | 1–2 wks | ~$25–$35 | ~$20–$28 | ~$15–$20 | Direct Chinese manufacturer storefront; non-touch rigid AMOLED; sample-friendly. |
| **Panox Display / Hicenda / Youritech (Alibaba / Direct RFQ)** | `B024JMV-N50-6DP0` / `024JMV-N50-6DP0` | 1–10 pcs | 1–3 wks | ~$22–$32 | ~$18–$26 | ~$14–$18 | Best path for gift-run batch (10–25 pcs) and 100+ OEM pricing; request exact mechanical CAD drawing + batch lot test report before PO. |
| **DisplayModule** (`displaymodule.com`) | `DMKTO0240R4CA` | 1 pc | 3–7 days | $59–$69 | Quote (~$35–$45) | Quote | High markup; useful only for urgent 1–2 pc bench samples. |
| **Densitron** (`densitron.com`) | `DMA024QZHXNT0-1A` | Quote | 4–8 wks | Quote | Quote | Quote | Industrial OEM distribution; best for Wooting-scale volume & formal PCN/EOL notices. |

### 4.2 BOM Delta vs. `hardware/BOM.md`

`hardware/BOM.md` currently budgets **$16.50** for *Display + FPC* and **$1.20** for *Display Rails* at 10–25 unit volume. Verified costs at **qty 10–25**:
- **Bare 2.41" AMOLED panel (`B024JMV-N50-6DP0` / `GDOJ024C45`):** **$20–$28** (qty 100 drops to **$14–$20**).
- **FPC Connector (`Hirose FH35C-45S-0.3SHW(50)`):** **$2.80–$3.73** (DigiKey/Mouser).
- **Display Power Sub-Block (`TI LM27762DSSR` + `TI TPS7A2033PDBVR` + 0603 passives):** **~$2.25** @ qty 10 (**~$1.65** @ qty 100).
- **Net BOM impact at qty 10–25:** **+$8 to +$16/unit** over the initial `$17.70` display+rails placeholder unless ordered at qty 50–100+. Flag for BOM update before prototype batch procurement.

### 4.3 Longevity Risk & Single Motherboard Modular Isolation

- **Risk:** Small rigid AMOLED glass runs (`2.41"` `450×600` `RM690B0`) are consumer-wearable/handheld glass cuts with typical 3–5 year active fab windows — shorter than our Tier-1 silicon (`ESP32-S3` 12-yr, `USB2514B` 10+ yr).
- **Mitigations:**
  1. **Multi-distributor OEM glass:** Selecting the canonical `B024JMV-N50-6DP0` / 45-pin `FH35C` footprint (not Waveshare's proprietary 30-pin B2B) lets us buy identical glass from Good Display, Panox, Densitron, or DisplayModule.
  2. **Lifetime buy for gift batch:** Order +20% spare panels (e.g., 30 panels for a 25-unit batch) from the same fab lot to guarantee uniform color calibration and white point.
  3. **Modular Display Sub-Block boundary:** Per ADR-0001, the Display Sub-Block sits on its own Fusion Electronics schematic sheet and physical PCB zone behind a strict 12-net boundary (`5V_VBUS`, `GND`, 6-wire `SPI2` QSPI, `DISP_RST`, `DISP_TE`, `DISP_VDD_EN`, `DISP_EL_EN`). Swapping to a future 2.4"–2.6" QSPI AMOLED panel (or changing `ELVDD`/`ELVSS` voltages via two `0603` resistors on `LM27762`, or dropping in `TPS65130RGER` / `TPS65631WDSKR` if `+4.6 V` is ever needed) requires zero changes to the USB Hub, MCU, or Audio sub-blocks.

---

## 5. Off-the-Shelf Dev Board Confirmation (`#9` Firmware Bring-Up)

Confirmed ready for immediate pre-PCB graphics, LVGL/DMA, and Wire Protocol development (`#9`):

- **Board:** **`Waveshare ESP32-S3-Touch-AMOLED-2.41`**
  - **SKU `30563`** (bare board, no case): **~$50–$55 USD** (Waveshare direct, RobotShop, The Pi Hut).
  - **SKU `30589`** (with protective case, `-B`): **~$60–$65 USD**.
- **Onboard Silicon Match:** `ESP32-S3R8` (16 MB Flash, 8 MB Octal PSRAM) + 2.41" `600×450` `RM690B0` QSPI AMOLED + USB-C native CDC/JTAG.
- **Bring-Up Caveats for `#9`:**
  1. **Verify V1 vs V2 (`Rev2.0` silkscreen / V2 QC label):** V1 and V2 have incompatible reset/TE pin maps. V2 routes `OLED_RESET` through the onboard `TCA9554` I2C expander (`EXIO0`) and `OLED_TE` to `GPIO21`, whereas our v1 Single Motherboard wires `DISP_RST` directly to `GPIO8` with no I2C expander. Isolate board pin definitions in a thin `board_hal.h` header so `#9` firmware compiles cleanly for both Waveshare V2 and v1 Single Motherboard.
  2. **Ignore touch in firmware:** Set `EXAMPLE_USE_TOUCH = 0` (leave `FT6336` uninitialized) to match UWU-terminal's non-touch UX.
  3. **Audio pairing:** Waveshare 2.41" has no onboard speaker amp; wire an external `MAX98357A` breakout to free expansion header pins (`J8`: `GPIO 38–42` + `USB_5V` / `GND`) for combined visual + Foley prototyping.

---

## Primary Sources Cited

1. Raydium Semiconductor, *RM690B0 Data Sheet Rev 0.2* (`RM690B0 DataSheet_V0.2.pdf`, via `Xinyuan-LilyGO/LilyGo-AMOLED-Series`) — Sec 2, 4.1–4.4, 7.1, 7.4.1, 7.6.2, 8.4.
2. LilyGo, *T4-S3 Schematic* (`T4-S3-240719.pdf`, Sheet 3) and `src/initSequence.cpp` (`Xinyuan-LilyGO/LilyGo-AMOLED-Series`) — 45-pin `FH35C-45S-0.3SHW(50)` pinout & `BV6804` SWIRE config.
3. Waveshare, *ESP32-S3-Touch-AMOLED-2.41 V2.0 Schematic* (`ESP32-S3-Touch-AMOLED-2.41-Schematic-V2.0.pdf`), `example_qspi_with_ram.c`, and `esp_lcd_sh8601.h` (`waveshareteam/ESP32-S3-Touch-AMOLED-2.41-V2`) — 30-pin on-FPC module verification, 16-px offset, 2-px alignment, 40 MHz default QSPI clock.
4. Densitron, *DMA024QZHXNT0-1A Product Specification* (`densitron.jp` / `densitron.com`) — `ELVDD = +3.6 V`, `ELVSS = −3.6 V`, `I_ELVSS = 67 mA` typ / `72.4 mA` max, `Pnl = 483–526 mW`.
5. Good Display (`GDOJ024C45`), DisplayModule (`DMKTO0240R4CA`), Panox Display (`B024JMV-N50-6DP0`) — mechanical outline (`38.72 × 51.56 × 0.90 mm`), active area (`36.72 × 48.96 mm`), pricing & MOQ.
6. Texas Instruments, *LM27762 Datasheet* (`LM27762DSSR`), *TPS7A20 Datasheet* (`TPS7A2033PDBVR`), *TPS65631W* (`SLVSC27`), *TPS65632* (`SLVSCY2`), *TPS65130* — electrical specs, formulas, thermal resistance, DigiKey/Mouser/LCSC stock snapshots.
7. Espressif, *ESP32-S3 Datasheet* — `SPI2` (`FSPI`) IO MUX pin mapping (`GPIO 9–14`).
8. Hirose Electric (`FH35C-45S-0.3SHW(50)`) & Molex (`502598-4591`) — 45-pin 0.3 mm ZIF FPC connector specs and distributor stock.
