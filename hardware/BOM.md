# OwO Terminal & OwO Pad — v1 Bill of Materials

Target **OwO Terminal** unit BOM: **~$100 USD** per complete terminal at volume (**~$95–$99 @ qty 100**), with small-batch gift-run landed cost (**qty 10–25**, excluding **OwO Pad** or a paired **Wooting UwU Stealth**) estimated at **~$122–$128 USD** following verified `#4` (AMOLED), `#5` (Acoustics), `ADR-0007` (Hub Port 4 front **Magnetic Pogo Dock**), and [`docs/research/owo-pad-architecture.md`](../docs/research/owo-pad-architecture.md) additions. Complete **OwO Pad** unit BOM adds **~$44.00** (`qty 10–25`) / **~$30.41** (`qty 100`).

All electronic components adhere to the **Tier-1 BOM Policy**: minimal unique parts, standard packages (`0603` passives, `SOIC`/`QFN`/`SOT-23` ICs), and Tier-1 vendors (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `ST`, `Hirose`, `Mill-Max`) stockable by PCBWay and open-source builders 3+ years out. Hub Port 4 adds `TI DRV5032` (`0 V` when undocked Hall switch) while reusing `TI TPS2553DBVR` and `ST USBLC6-2SC6`.

## 1. OwO Terminal Production Unit BOM (Single Motherboard + Enclosure)

| Subsystem | Part / Description | Manufacturer | Package | Qty | Est. Unit ($) *(Qty 10–25)* | Est. Ext. ($) *(Qty 10–25)* | Sourcing & Longevity Notes |
|---|---|---|---|---:|---:|---:|---|
| **MCU** | `ESP32-S3-WROOM-1-N16R8` (16 MB Flash, 8 MB PSRAM, Wi-Fi/BLE) | Espressif | SMD Module | 1 | 4.50 | 4.50 | 12-yr Espressif longevity guarantee; high stock at DigiKey/Mouser/LCSC/PCBWay |
| **USB Hub** | `USB2514B-AEZC` 4-port USB 2.0 Hub Controller | Microchip | QFN-36 | 1 | 2.60 | 2.60 | Industry-standard Tier-1 USB 2.0 hub; 10+ yr lifecycle; all 4 ports active |
| **USB Hub** | 24.000 MHz Crystal (±30 ppm, 18 pF) | Abracon / NDK | SMD-3225 | 1 | 0.35 | 0.35 | Standard multi-source clock for `USB2514B` |
| **Auto-Reset** | `CP2102N-A02-GQFN28` USB-to-UART Bridge | Silicon Labs | QFN-28 | 1 | 1.85 | 1.85 | Active Tier-1 bridge for `UART0` + `DTR`/`RTS` unbrickable flashing (Port 3) |
| **Auto-Reset** | `MMBT3904` NPN Auto-Reset Transistors | onsemi / TI | SOT-23 | 2 | 0.08 | 0.16 | Standard Espressif `DTR`/`RTS` reset circuit; universal multi-source |
| **Power** | `TPS562201DDCR` 5V→3.3V 2A Synchronous Buck | Texas Instruments | SOT-23-6 | 1 | 0.75 | 0.75 | High-stock TI buck; simple external compensation |
| **Power** | 2.2–4.7 µH Shielded Power Inductor (≥2.5A Isat) | TDK / Bourns | SMD 4×4 mm | 1 | 0.45 | 0.45 | Standard shielded inductor paired with `TPS562201` |
| **Power** | `TPS2553DBVR` Current-Limited 5V Power Switch (Port 1 Rear USB-C) | Texas Instruments | SOT-23-6 | 1 | 0.85 | 0.85 | Protects host on rear USB-C port (Wooting UwU Stealth / USB-C peripheral, ~500 mA ILIM) |
| **Power** | `TPS2553DBVR` Current-Limited 5V Power Switch (Port 4 Front Magnetic Pogo Dock) | Texas Instruments | SOT-23-6 | 1 | 0.85 | 0.85 | Protects host on front 4-pin `OwO Pad` pogo dock (~500 mA ILIM); shared MPN — zero new unique silicon |
| **Power / Audio** | `TPS2553DBVR` Soft-Start Load Switch (Audio Bulk Cap) | Texas Instruments | SOT-23-6 | 1 | 0.85 | 0.85 | Isolates `MAX98357A` `470 µF` reservoir at plug-in to meet USB `≤10 µF` inrush spec; shared MPN |
| **ESD** | `USBLC6-2SC6` Dual-Line USB 2.0 ESD Protection | STMicroelectronics | SOT-23-6 | 3 | 0.35 | 1.05 | Host upstream USB-C + Port 1 rear USB-C + Port 4 front Magnetic Pogo Dock; shared MPN |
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
| **Connectors** | USB-C 16-Pin Receptacles (USB 2.0, mid/top mount) | Amphenol / GCT / Würth | SMD/TH Hybrid | 2 | 0.75 | 1.50 | Host upstream + Port 1 rear downstream (Wooting UwU Stealth / USB-C peripheral) |
| **Connectors** | Front 4-Pin Magnetic Pogo Dock (`829-22-004-20-001101` 2.54 mm R/A Spring Header) | Mill-Max | 4-Pin R/A Pogo | 1 | 6.20 | 6.20 | Hub Port 4 zero-cable front snap-on dock for `OwO Pad` (`~$4.70` @ qty 100); DigiKey/Mouser Tier-1 |
| **Dock Safety** | `DRV5032` (`DRV5032FA` / `DRV5032DU`) Hall-Effect Dock-Presence Switch | Texas Instruments | SOT-23-3 | 1 | 0.35 | 0.35 | Gates Port 4 `TPS2553` `EN` so front pogo pins sit at `0 V` whenever `OwO Pad` is undocked (`~$0.25` @ qty 100) |
| **Dock Magnets** | N52 Neodymium Alignment Magnets (`Ø6×3 mm`, opposite-pole keyed pair) | K&J / McMaster | Ø6×3 mm Disc | 1 pair | 0.75 | 0.75 | Terminal-side magnetic keying (`N` Left / `S` Right) + `1.0 mm` CNC lip (`~$0.45`/pair @ qty 100) |
| **Connectors** | 2-Pin Speaker Header (`JST-GH` or `JST-PH`) | JST | SMD | 1 | 0.30 | 0.30 | Clean removable harness to internal speaker driver |
| **Passives** | Consolidated `0603` Resistors & MLCC Capacitors (~60 pcs) | Yageo / Murata | 0603 | 1 lot | 1.50 | 1.50 | Includes `33 Ω` QSPI series resistors, `196k`/`200k`/`100k` `LM27762` FB dividers, `100nF`/`1µF`/`2.2µF`/`10µF` MLCCs |
| **PCB + PCBA** | 4-Layer ENIG FR-4 Single Motherboard + Turnkey SMT | PCBWay | Custom PCB | 1 | 9.50 | 9.50 | Amortized at 10–25 unit batch (~$6.50 @ qty 100); single-sided SMT preferred |
| **Enclosure** | Main Shell: CNC 6061 Aluminum, Bead-Blasted Matte-Black Anodized | PCBWay CNC | Custom CNC | 1 | 26.00 | 26.00 | Early prototypes use MJF PA12 black nylon (~$12–15/ea) |
| **Diffuser Rim** | Smoky-Translucent Polycarbonate Underglow Diffuser Ring | PCBWay CNC / SLA | Custom PC | 1 | 1.50 | 1.50 | Thin smoked PC rim/light-pipe harmonizing with `OwO Pad` & `UwU Stealth` |
| **Weighted Base** | Weighted Base Plate: CNC C360 Brass or 304 Stainless Steel | PCBWay CNC | Custom CNC | 1 | 12.00 | 12.00 | Adds desk mass and rigidity; hides bottom fasteners under pad |
| **Desk Pad** | Custom Recessed Matte-Black Silicone Foot Pad w/ 3M Adhesive | PCBWay / Die-Cut | Custom | 1 | 2.00 | 2.00 | Flush-mounted into Weighted Base |
| **Hardware/Misc** | EPDM/Poron acoustic gaskets, O-ring seal, display VHB, M2.5/M3 SS screws | McMaster / PCBWay | Assorted | 1 lot | 3.50 | 3.50 | Airtight `150 cm³` chamber seal + silicone wire grommet + Dacron polyfill |

### Cost Summary: OwO Terminal Small-Batch (Qty 10–25) vs. Volume Target (Qty 100)

| Category | Qty 10–25 Est. ($) | Qty 10–25 Share | Qty 100 Target ($) | Notes on Scale Delta |
|---|---:|---:|---:|---|
| Electronics, Connectors & Passives | 29.97 | 23.4% | ~23.60 | Includes Port 4 `TPS2553` + `USBLC6-2SC6` + `Mill-Max 829` + `DRV5032` + N52 magnets (`$8.50` @ 10–25 / `~$6.20` @ 100) |
| Display (`B024JMV-N50-6DP0` Panel + `FH35C` FPC) | 27.00 | 21.0% | ~19.50 | Bare panel `$20–$28` @ 10–25 (`$24` mid) → `$14–$20` @ 100 (`$17` mid); FPC `$3.00 → $2.50` |
| Acoustics (`DMA45-4` + `DMA58-PR`) | 16.77 | 13.1% | ~10.50 | List qty-1 PE `$16.77` (`~$12.00` @ 25+); PUI Tier-1 slim alt `$13.66` qty 1 / `~$9.50` @ 25+ |
| PCB Fabrication & Turnkey PCBA | 9.50 | 7.4% | ~6.50 | Stencil, tooling, and pick-and-place setup amortized over 100 pcs |
| CNC Aluminum Shell, Diffuser Rim, Weighted Base & Mechanics | 45.00 | 35.1% | ~36.00 | CNC fixturing/anodizing batch amortization (~20% reduction at 100 pcs) |
| **Total Estimated Unit BOM (OwO Terminal)** | **$128.24** | **100.0%** | **~$96.10** | **Small-batch range ~$122–$128; stays under ~$100 target at qty 50–100+** |

> **Prototype & Sourcing Notes:**
> - **Small-batch transparency:** Adding Hub Port 4's front **Magnetic Pogo Dock** (`+$0.85` `TPS2553DBVR`, `+$0.35` `USBLC6-2SC6`, `~$6.20` `Mill-Max 829-22-004-20-001101`, `+$0.35` `TI DRV5032` Hall switch, `+$0.75` 2× N52 `Ø6×3 mm` magnets = `+$8.50` @ qty 10–25 / `~$6.20` @ qty 100) brings verified small-batch (`qty 10–25`) **OwO Terminal** landed BOM to **~$128.24** (**~$122** using 25+ speaker breaks), converging to **~$96** at **qty 100**.
> - **Early mechanical prototypes:** Use **MJF PA12 black nylon** (~$12–$15/shell) to validate the `150 cm³` **Sealed Acoustic Chamber** (`DMA45-4` + `DMA58-PR` vs. PUI `AS03604MR-N50-R` + `APR050SO-R`), front **Magnetic Pogo Dock** alignment, and rear Port 1 **Hidden Coupling** before locking CNC 6061 tooling.

---

## 2. OwO Pad Companion Keypad BOM (Locked Architecture — `docs/research/owo-pad-architecture.md`)

`OwO Pad` (`~75 × 48 × 24 mm`) pairs a `Raspberry Pi RP2040` running native **QMK + Vial WebHID** with a `TI TPS2116DRLR` priority power mux + `TI TS3USB221ARSER` USB 2.0 mux (zero back-feed between rear 4-pin pogo targets and standalone rear USB-C), 3× `Kailh CPG151101S11` 5-pin hot-swap sockets, and `TTC Silent Bluish White V2` stock switches inside a matching bead-blasted matte-black CNC 6061 aluminum enclosure + Weighted Base + smoky PC Diffuser Rim.

| Subsystem | Part / Description | Manufacturer | Package | Qty | Est. Ext. ($) *(Qty 10–25)* | Est. Ext. ($) *(Qty 100)* | Sourcing & Longevity Notes |
|---|---|---|---|---:|---:|---:|---|
| **MCU** | `RP2040` (`SC0914`) Dual Cortex-M0+ | Raspberry Pi | QFN-56 | 1 | 0.85 | 0.70 | 50k–83k+ LCSC / 10k+ DK; native Vial-QMK + UF2 ROM bootloader |
| **Flash** | `GD25Q16ETIGR` 16 Mbit (2 MB) QSPI NOR Flash | GigaDevice | SOP-8 | 1 | 0.75 | 0.50 | Active; 2nd source `Winbond W25Q128JVSIQ` |
| **Clock** | 12.000 MHz Crystal (±30 ppm, 12–18 pF) | Abracon / NDK | SMD-3225 | 1 | 0.30 | 0.20 | Standard multi-source clock for `RP2040` |
| **Power Mux** | `TPS2116DRLR` 2.5 A Priority Power Mux w/ RCB | Texas Instruments | SOT-583 | 1 | 0.95 | 0.55 | USB-C priority (`VIN1`), Pogo fallback (`VIN2`), zero back-feed; 32k+ DK / 55k+ LCSC |
| **USB Data Mux** | `TS3USB221ARSER` 1.1 GHz USB 2.0 1:2 Switch | Texas Instruments | UQFN-10 | 1 | 0.65 | 0.30 | Driven by `TPS2116` `ST`; 15k+ DK / 97k+ LCSC *(gull-wing alt: `FSUSB42MUX`)* |
| **3.3V LDO** | `TPS7A2033PDBVR` Ultra-Low-Noise 3.3V LDO | Texas Instruments | SOT-23-5 | 1 | 0.35 | 0.20 | Shared MPN w/ `OwO Terminal` |
| **ESD** | `USBLC6-2SC6` Dual-Line USB 2.0 ESD Protection | STMicroelectronics | SOT-23-6 | 2 | 0.70 | 0.50 | Shared MPN (rear USB-C + rear 4-pin pogo target strip) |
| **RGB Shifter** | `SN74LV1T34DBVR` 3.3V→5V Level Shifter | Texas Instruments | SOT-23-5 | 1 | 0.18 | 0.12 | Shared MPN w/ `OwO Terminal` |
| **RGB LEDs** | `SK6812MINI-E` Reverse-Mount Addressable RGB | Opsco | 3.2×2.8 mm | 6 | 0.42 | 0.30 | Shared MPN (3 south-facing per-key + 3 Diffuser Rim underglow; `≤120–150 mA` cap) |
| **Hot-Swap** | `CPG151101S11` 5-Pin MX Hot-Swap Sockets | Kailh | SMD | 3 | 0.15 | 0.09 | 10k+ LCSC (`~$0.025`/ea); accepts 3-pin or 5-pin MX switches |
| **USB-C Port** | `USB4105-GF-A` 16-Pin USB 2.0 Receptacle | GCT | SMD/TH | 1 | 0.75 | 0.55 | Standalone detached mode; 40k–80k+ DK |
| **Dock (Pad Side)** | `Mill-Max 399-10-104-10-008000` Target + 2× N52 `Ø6×3 mm` | Mill-Max / K&J | 2.54 mm / Disc | 1 set | 2.50 | 1.80 | Opposite-pole keyed (`S` Left / `N` Right); drops to `~$0.90` w/ ENIG PCB target pads |
| **Passives** | Consolidated `0603` R/C (~30 pcs: 5.1k, 27Ω, 10k, 330k/100k, MLCCs) | Yageo / Murata | 0603 | 1 lot | 0.85 | 0.55 | Shared values w/ `OwO Terminal` |
| **PCB + Plate + PCBA** | 4-Layer ENIG PCB (~70×38 mm) + SMT + 1.5 mm FR4 Switch Plate | PCBWay | Custom | 1 set | 5.50 | 3.20 | Single-sided SMT (sockets + LEDs on bottom) |
| **Stock Switches** | `TTC Silent Bluish White V2` Quiet Tactile MX | TTC | 3/5-Pin MX | 3 | 2.10 | 1.65 | Runner-up alt: `Gazzew Boba U4 62g RGB Clear Top` (`~$1.95` / `$1.50`) |
| **Keycaps** | 1U Thick Matte-Black PBT Keycaps (Blank or Subtle Legend) | OEM / KBDfans | Cherry/OEM | 3 | 1.80 | 1.05 | Matches matte-black anodized shell |
| **CNC Top Shell** | CNC 6061 Aluminum, Bead-Blasted Matte-Black Anodized | PCBWay CNC | Custom CNC | 1 | 14.50 | 10.50 | Early proto: MJF PA12 (`~$6–$8`) |
| **Weighted Base** | CNC C360 Brass or 304 Stainless Base Plate | PCBWay CNC | Custom CNC | 1 | 7.50 | 5.50 | Low-CG desk heft |
| **Diffuser Rim** | Smoky-Translucent Polycarbonate Underglow Rim | PCBWay CNC / SLA | Custom PC | 1 | 1.20 | 0.80 | Matches `OwO Terminal` Diffuser Rim |
| **Foams & Misc** | Poron plate/case foam, recessed silicone foot pad, M2 SS screws | McMaster / Die-Cut | Assorted | 1 lot | 2.00 | 1.35 | Kills hollow ping; hides bottom fasteners |
| **Total Estimated Unit BOM (`OwO Pad`)** | | | | | **$44.00** | **$30.41** | **Range: ~$40–$48 (qty 10–25) / ~$28–$34 (qty 100)** |

---

## 3. Early Firmware Prototyping Hardware (Non-Production)

Used strictly during pre-PCB firmware, display, and protocol bring-up (`#9`):

| Item | Purpose | Est. Cost ($) |
|---|---|---:|
| Waveshare `ESP32-S3-Touch-AMOLED-2.41` (SKU `30563` bare / `30589` enclosed) | Early QSPI display, PSRAM animation, and Wire Protocol bring-up *(ignore onboard touch)* | ~50.00–65.00 |
| `MAX98357A` I2S Breakout + `DMA45-4` / `DMA58-PR` (or `T1-2025SC` benchmark) | Early I2S Foley playback, 85 Hz HPF DSP, and Sealed Acoustic Chamber tuning | ~22.00–28.00 |
| Wooting UwU Stealth | Backwards-compatibility mechanical fit, RGB underglow framing, and Hub Port 1 USB-C pass-through validation | (existing unit) |
