# UWU-terminal v1 Bill of Materials

Target unit BOM: **~$100 USD** per complete terminal at volume (**~$90–$96 @ qty 100**), with small-batch gift-run landed cost (**qty 10–25**, excluding the paired Wooting UwU Stealth) estimated at **~$115–$120 USD** following verified `#4` (AMOLED) and `#5` (Acoustics) quotes.

All electronic components adhere to the **Tier-1 BOM Policy**: minimal unique parts, standard packages (`0603` passives, `SOIC`/`QFN`/`SOT-23` ICs), and Tier-1 vendors (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `ST`, `Hirose`) stockable by PCBWay and open-source builders 3+ years out.

## 1. Production Unit BOM (Single Motherboard + Enclosure)

| Subsystem | Part / Description | Manufacturer | Package | Qty | Est. Unit ($) *(Qty 10–25)* | Est. Ext. ($) *(Qty 10–25)* | Sourcing & Longevity Notes |
|---|---|---|---|---:|---:|---:|---|
| **MCU** | `ESP32-S3-WROOM-1-N16R8` (16 MB Flash, 8 MB PSRAM, Wi-Fi/BLE) | Espressif | SMD Module | 1 | 4.50 | 4.50 | 12-yr Espressif longevity guarantee; high stock at DigiKey/Mouser/LCSC/PCBWay |
| **USB Hub** | `USB2514B-AEZC` 4-port USB 2.0 Hub Controller | Microchip | QFN-36 | 1 | 2.60 | 2.60 | Industry-standard Tier-1 USB 2.0 hub; 10+ yr lifecycle |
| **USB Hub** | 24.000 MHz Crystal (±30 ppm, 18 pF) | Abracon / NDK | SMD-3225 | 1 | 0.35 | 0.35 | Standard multi-source clock for `USB2514B` |
| **Auto-Reset** | `CP2102N-A02-GQFN28` USB-to-UART Bridge | Silicon Labs | QFN-28 | 1 | 1.85 | 1.85 | Active Tier-1 bridge for `UART0` + `DTR`/`RTS` unbrickable flashing |
| **Auto-Reset** | `MMBT3904` NPN Auto-Reset Transistors | onsemi / TI | SOT-23 | 2 | 0.08 | 0.16 | Standard Espressif `DTR`/`RTS` reset circuit; universal multi-source |
| **Power** | `TPS562201DDCR` 5V→3.3V 2A Synchronous Buck | Texas Instruments | SOT-23-6 | 1 | 0.75 | 0.75 | High-stock TI buck; simple external compensation |
| **Power** | 2.2–4.7 µH Shielded Power Inductor (≥2.5A Isat) | TDK / Bourns | SMD 4×4 mm | 1 | 0.45 | 0.45 | Standard shielded inductor paired with `TPS562201` |
| **Power** | `TPS2553DBVR` Current-Limited 5V Power Switch (UwU Port) | Texas Instruments | SOT-23-6 | 1 | 0.85 | 0.85 | Protects upstream host port on downstream UwU Stealth USB-C port (~500 mA ILIM) |
| **Power / Audio** | `TPS2553DBVR` Soft-Start Load Switch (Audio Bulk Cap) | Texas Instruments | SOT-23-6 | 1 | 0.85 | 0.85 | Isolates `MAX98357A` `470 µF` reservoir at plug-in to meet USB `≤10 µF` inrush spec; shared MPN |
| **ESD** | `USBLC6-2SC6` Dual-Line USB 2.0 ESD Protection | STMicroelectronics | SOT-23-6 | 2 | 0.35 | 0.70 | One per external USB-C port (host upstream + UwU Stealth downstream) |
| **Display Rails** | `LM27762DSSR` Bipolar Charge Pump + LDOs (`±3.6 V` `ELVDD`/`ELVSS`) | Texas Instruments | 12-WSON (3×2 mm) | 1 | 1.71 | 1.71 | Inductorless `5 V → ±3.6 V` (`±250 mA`); 25k+ DK / 39k+ LCSC ($1.39 @ qty 100) |
| **Display Rails** | `TPS7A2033PDBVR` Ultra-Low-Noise 3.3V LDO (`VCI` / `VDDIO`) | Texas Instruments | SOT-23-5 | 1 | 0.35 | 0.35 | Clean isolated 3.3 V rail; drop-in alternates `TLV75533PDBVR` / `LP5907MFX-3.3/NOPB` |
| **Audio Amp** | `MAX98357AETE+` I2S 3.2W Class-D Mono Amp | Analog Devices | TQFN-16 | 1 | 2.10 | 2.10 | Filterless I2S amp strapped to `6 dB` gain; modular sub-block on Single Motherboard |
| **Audio Amp** | `470 µF` 10V Low-ESR Polymer / Electrolytic Bulk Cap | Nichicon / Panasonic | SMD Radial | 1 | 0.35 | 0.35 | Local `MAX98357A` transient reservoir behind soft-start switch |
| **Audio Driver** | Dayton Audio `DMA45-4` 1.5" 4Ω Aluminum-Cone Full-Range Driver | Dayton Audio | 46×46 mm Flange | 1 | 8.98 | 8.98 | Parts Express `#295-580` ($8.98 qty 1; ~$6.50 @ 25+). Tier-1 DK/Mouser slim alt: PUI `AS03604MR-N50-R` ($8.98 qty 1 / $4.44 @ 1k) |
| **Acoustics** | Dayton Audio `DMA58-PR` 2" Passive Radiator *(compact fallback: `DMA45-PR`)* | Dayton Audio | 56×56 mm Flange | 1 | 7.79 | 7.79 | PE `#295-593` ($7.79 qty 1; `DMA45-PR` `#295-592` $6.49). Tier-1 DK/Mouser slim alt: PUI `APR050SO-R` ($4.68 qty 1) |
| **Ambient RGB** | `SK6812MINI-E` Reverse-Mount Addressable RGB LEDs (or `WS2812B-2020`) | Opsco / Worldsemi | SMD 3.2×2.8 mm | 6 | 0.07 | 0.42 | High-stock addressable RGB; 4–8 LEDs software-capped ≤150–200 mA |
| **Ambient RGB** | `SN74LV1T34DBVR` Single-Gate 3.3V→5V Level Shifter | Texas Instruments | SOT-23-5 | 1 | 0.18 | 0.18 | Tier-1 TI shifter for clean 5V data margin on ESP32-S3 RMT GPIO |
| **Display Panel** | `B024JMV-N50-6DP0` 2.41" 600×450 (4:3) `RM690B0` Bare AMOLED | BOE (Good Display `GDOJ024C45` / Panox) | Rigid Bare Glass | 1 | 24.00 | 24.00 | Non-touch bare panel (`$20–$28` @ qty 10–25; `$14–$20` @ qty 100); order +20% lot spares |
| **Display FPC** | `FH35C-45S-0.3SHW(50)` 45-Pin 0.3 mm ZIF Back-Flip Connector | Hirose Electric | SMT 0.9 mm H | 1 | 3.00 | 3.00 | DigiKey/Mouser stocked (~$2.80–$3.73 @ 1–25); 2nd source `Molex 502598-4591` |
| **Connectors** | USB-C 16-Pin Receptacles (USB 2.0, mid/top mount) | Amphenol / GCT / Würth | SMD/TH Hybrid | 2 | 0.75 | 1.50 | Host upstream + Hidden Coupling downstream to UwU Stealth |
| **Connectors** | 2-Pin Speaker Header (`JST-GH` or `JST-PH`) | JST | SMD | 1 | 0.30 | 0.30 | Clean removable harness to internal speaker driver |
| **Passives** | Consolidated `0603` Resistors & MLCC Capacitors (~55 pcs) | Yageo / Murata | 0603 | 1 lot | 1.50 | 1.50 | Includes `33 Ω` QSPI series resistors, `196k`/`200k`/`100k` `LM27762` FB dividers, `100nF`/`1µF`/`2.2µF`/`10µF` MLCCs |
| **PCB + PCBA** | 4-Layer ENIG FR-4 Single Motherboard + Turnkey SMT | PCBWay | Custom PCB | 1 | 9.50 | 9.50 | Amortized at 10–25 unit batch (~$6.50 @ qty 100); single-sided SMT preferred |
| **Enclosure** | Main Shell: CNC 6061 Aluminum, Bead-Blasted Matte-Black Anodized | PCBWay CNC | Custom CNC | 1 | 26.00 | 26.00 | Early prototypes use MJF PA12 black nylon (~$12–15/ea) |
| **Diffuser Rim** | Smoky-Translucent Polycarbonate Underglow Diffuser Ring | PCBWay CNC / SLA | Custom PC | 1 | 1.50 | 1.50 | Thin smoked PC rim/light-pipe matching UwU Stealth rear diffuser |
| **Weighted Base** | Weighted Base Plate: CNC C360 Brass or 304 Stainless Steel | PCBWay CNC | Custom CNC | 1 | 12.00 | 12.00 | Adds desk mass and rigidity; hides bottom fasteners under pad |
| **Desk Pad** | Custom Recessed Matte-Black Silicone Foot Pad w/ 3M Adhesive | PCBWay / Die-Cut | Custom | 1 | 2.00 | 2.00 | Flush-mounted into Weighted Base |
| **Hardware/Misc** | EPDM/Poron acoustic gaskets, O-ring seal, display VHB, M2.5/M3 SS screws | McMaster / PCBWay | Assorted | 1 lot | 3.50 | 3.50 | Airtight `150 cm³` chamber seal + silicone wire grommet + Dacron polyfill |

### Cost Summary: Small-Batch (Qty 10–25) vs. Volume Target (Qty 100)

| Category | Qty 10–25 Est. ($) | Qty 10–25 Share | Qty 100 Target ($) | Notes on Scale Delta |
|---|---:|---:|---:|---|
| Electronics, Connectors & Passives | 21.47 | 17.9% | ~17.50 | Volume IC breaks (`LM27762` $1.39, `TPS7A2033` ~$0.15, passives/connectors) |
| Display (`B024JMV-N50-6DP0` Panel + `FH35C` FPC) | 27.00 | 22.5% | ~19.50 | Bare panel `$20–$28` @ 10–25 (`$24` mid) → `$14–$20` @ 100 (`$17` mid); FPC `$3.00 → $2.50` |
| Acoustics (`DMA45-4` + `DMA58-PR`) | 16.77 | 14.0% | ~10.50 | List qty-1 PE `$16.77` (`~$12.00` @ 25+); PUI Tier-1 slim alt `$13.66` qty 1 / `~$9.50` @ 25+ |
| PCB Fabrication & Turnkey PCBA | 9.50 | 7.9% | ~6.50 | Stencil, tooling, and pick-and-place setup amortized over 100 pcs |
| CNC Aluminum Shell, Diffuser Rim, Weighted Base & Mechanics | 45.00 | 37.6% | ~36.00 | CNC fixturing/anodizing batch amortization (~20% reduction at 100 pcs) |
| **Total Estimated Unit BOM** | **$119.74** | **100.0%** | **~$90.00** | **Small-batch range ~$111–$125; hits ~$100 target cleanly at qty 50–100+** |

> **Prototype & Sourcing Notes:**
> - **Small-batch transparency:** The original `$101.41` placeholder assumed `$17.70` for display + rails and `$11.00` for acoustics. Verified small-batch (`qty 10–25`) pricing puts landed unit BOM at **~$115–$120** (or **~$115** using 25+ speaker pricing), converging to **~$90–$96** at **qty 100**.
> - **Early mechanical prototypes:** Use **MJF PA12 black nylon** (~$12–$15/shell) to validate the `150 cm³` Sealed Acoustic Chamber (`DMA45-4` + `DMA58-PR` vs. PUI `AS03604MR-N50-R` + `APR050SO-R`) and Hidden Coupling before locking CNC 6061 tooling.

---

## 2. Early Firmware Prototyping Hardware (Non-Production)

Used strictly during pre-PCB firmware, display, and protocol bring-up (`#9`):

| Item | Purpose | Est. Cost ($) |
|---|---|---:|
| Waveshare `ESP32-S3-Touch-AMOLED-2.41` (SKU `30563` bare / `30589` enclosed) | Early QSPI display, PSRAM animation, and Wire Protocol bring-up *(ignore onboard touch)* | ~50.00–65.00 |
| `MAX98357A` I2S Breakout + `DMA45-4` / `DMA58-PR` (or `T1-2025SC` benchmark) | Early I2S Foley playback, 85 Hz HPF DSP, and Sealed Acoustic Chamber tuning | ~22.00–28.00 |
| Wooting UwU Stealth | Mechanical fit, RGB underglow framing, and USB hub pass-through validation | (existing unit) |
