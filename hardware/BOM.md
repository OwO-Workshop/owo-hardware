# OwO Terminal & OwO Pad — v1 Locked Bill of Materials (`ADR-0010`)

Target **OwO Terminal `S1`** (speakerless `78.0 × 58.0 × 47.0 mm` Pure `02` Slim Cyberdeck Wedge) unit BOM: **`$103.67` (`~$104` USD)** at small-batch gift-run quantities (**qty 10–25**), scaling down to **`~$79.60` (`~$80` USD)** at **qty 100** — a **`~$24.57/unit`** small-batch savings vs. `ADR-0009` (`$128.24`) achieved by dropping all speaker/Foley audio hardware (`MAX98357A`, `Dayton DMA45-4`, `DMA58-PR`, `470 µF` cap, audio soft-start `TPS2553`, `JST-GH`, acoustic bulkhead, EPDM O-ring/gaskets/polyfill) per [`ADR-0010`](../docs/adr/0010-speakerless-s1-pure-02-slim-wedge.md). Complete matching **`2×1` Smooth-Top `OwO Pad`** (`78.0 × 40.0 × 20.0 mm`) unit BOM holds at **`$44.00`** (`qty 10–25`) / **`$30.41`** (`qty 100`).

All electronic components adhere to the **Tier-1 BOM Policy**: minimal unique parts, standard packages (`0603` passives, `SOIC`/`QFN`/`SOT-23` ICs), and Tier-1 vendors (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `ST`, `Hirose`, `Mill-Max`) stockable by PCBWay and open-source builders 3+ years out. Hub Port 4 adds `TI DRV5032` (`0 V` when undocked Hall switch) while reusing `TI TPS2553DBVR` and `ST USBLC6-2SC6`.

## 1. OwO Terminal `S1` Production Unit BOM (Speakerless `78×58×47 mm` — Single Motherboard + Enclosure)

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
| **ESD** | `USBLC6-2SC6` Dual-Line USB 2.0 ESD Protection | STMicroelectronics | SOT-23-6 | 3 | 0.35 | 1.05 | Host upstream USB-C + Port 1 rear USB-C + Port 4 front Magnetic Pogo Dock; shared MPN |
| **Display Rails** | `LM27762DSSR` Bipolar Charge Pump + LDOs (`±3.6 V` `ELVDD`/`ELVSS`) | Texas Instruments | 12-WSON (3×2 mm) | 1 | 1.71 | 1.71 | Inductorless `5 V → ±3.6 V` (`±250 mA`); 25k+ DK / 39k+ LCSC ($1.39 @ qty 100) |
| **Display Rails** | `TPS7A2033PDBVR` Ultra-Low-Noise 3.3V LDO (`VCI` / `VDDIO`) | Texas Instruments | SOT-23-5 | 1 | 0.35 | 0.35 | Clean isolated 3.3 V rail; drop-in alternates `TLV75533PDBVR` / `LP5907MFX-3.3/NOPB` |
| **Ambient RGB** | `SK6812MINI-E` Reverse-Mount Addressable RGB LEDs (or `WS2812B-2020`) | Opsco / Worldsemi | SMD 3.2×2.8 mm | 6 | 0.07 | 0.42 | High-stock addressable RGB aligned to coplanar `Z = 4.5–6.7 mm` Diffuser Rim; capped ≤150–200 mA |
| **Ambient RGB** | `SN74LV1T34DBVR` Single-Gate 3.3V→5V Level Shifter | Texas Instruments | SOT-23-5 | 1 | 0.18 | 0.18 | Tier-1 TI shifter for clean 5V data margin on ESP32-S3 RMT GPIO |
| **Display Panel** | `B024JMV-N50-6DP0` 2.41" 600×450 (4:3) `RM690B0` Bare AMOLED | BOE (Good Display `GDOJ024C45` / Panox) | Rigid Bare Glass | 1 | 24.00 | 24.00 | Non-touch bare panel (`$20–$28` @ qty 10–25; `$14–$20` @ qty 100); order +20% lot spares |
| **Display FPC** | `FH35C-45S-0.3SHW(50)` 45-Pin 0.3 mm ZIF Back-Flip Connector | Hirose Electric | SMT 0.9 mm H | 1 | 3.00 | 3.00 | DigiKey/Mouser stocked (~$2.80–$3.73 @ 1–25); 2nd source `Molex 502598-4591` |
| **Connectors** | USB-C 16-Pin Receptacles (USB 2.0, mid/top mount) | Amphenol / GCT / Würth | SMD/TH Hybrid | 2 | 0.75 | 1.50 | Host upstream (`X = -14`) + Port 1 rear downstream (`X = +14`, `Z = 10.5 mm`) |
| **Connectors** | Front 4-Pin Magnetic Pogo Dock (`829-22-004-20-001101` 2.54 mm R/A Spring Header) | Mill-Max | 4-Pin R/A Pogo | 1 | 6.20 | 6.20 | Hub Port 4 zero-cable front snap-on dock for `OwO Pad` (`~$4.70` @ qty 100); DigiKey/Mouser Tier-1 |
| **Dock Safety** | `DRV5032` (`DRV5032FA` / `DRV5032DU`) Hall-Effect Dock-Presence Switch | Texas Instruments | SOT-23-3 | 1 | 0.35 | 0.35 | Gates Port 4 `TPS2553` `EN` so front pogo pins sit at `0 V` whenever `OwO Pad` is undocked (`~$0.25` @ qty 100) |
| **Dock Magnets** | N52 Neodymium Alignment Magnets (`Ø6×3 mm`, opposite-pole keyed pair) | K&J / McMaster | Ø6×3 mm Disc | 1 pair | 0.75 | 0.75 | Terminal-side magnetic keying (`X = ±16.5 mm`, `N` Left / `S` Right) + `1.0 mm` CNC lip (`~$0.45`/pair @ qty 100) |
| **Passives** | Consolidated `0603` Resistors & MLCC Capacitors (~50 pcs) | Yageo / Murata | 0603 | 1 lot | 1.50 | 1.50 | Includes `33 Ω` QSPI series resistors, `196k`/`200k`/`100k` `LM27762` FB dividers, `100nF`/`1µF`/`2.2µF`/`10µF` MLCCs |
| **PCB + PCBA** | 4-Layer ENIG FR-4 Single Motherboard (`70.0 × 48.0 mm`) + Turnkey SMT | PCBWay | Custom PCB | 1 | 9.50 | 9.50 | Amortized at 10–25 unit batch (`~$6.00` @ qty 100); single-sided SMT preferred |
| **Enclosure** | Main Shell (`S1` `78×58×47 mm`): CNC 6061 Aluminum, Bead-Blasted Matte-Black Anodized | PCBWay CNC | Custom CNC | 1 | 24.50 | 24.50 | `−52.3%` solid vol., single open cavity, `6×` flank ribs, unbroken rear wall; early proto: MJF PA12 (`~$9–12/ea`) |
| **Diffuser Rim** | Coplanar Smoky-Translucent Polycarbonate Diffuser Rim (`Z = 4.5–6.7 mm`, `76.8×56.8 mm`) | PCBWay CNC / SLA | Custom PC | 1 | 1.50 | 1.50 | `2.2 mm` high, `0.60 mm` inset; strictly coplanar with `OwO Pad` |
| **Weighted Base** | Weighted Base (`3.5 mm` Exterior Skirt + Internal Ballast): CNC `C36000` Satin Brass | PCBWay CNC | Custom CNC | 1 | 11.30 | 11.30 | `Z = 1.0–4.5 mm` exterior skirt + thicker internal brass ballast inside base cavity |
| **Desk Pad** | Custom Recessed Matte-Black Silicone Foot Pad w/ 3M Adhesive (`1.0 mm` gap) | PCBWay / Die-Cut | Custom | 1 | 2.00 | 2.00 | Flush-mounted into Weighted Base; hides bottom Torx fasteners |
| **Hardware/Misc** | Display 3M VHB tape, brass PCB standoffs, M2.5/M3 SS Torx screws | McMaster / PCBWay | Assorted | 1 lot | 1.50 | 1.50 | Zero acoustic gaskets, O-rings, grommets, or polyfill (`~6–8 min/unit` zero-solder build) |

### Cost Summary: OwO Terminal `S1` Small-Batch (Qty 10–25) vs. Volume Target (Qty 100)

| Category | Qty 10–25 Est. ($) | Qty 10–25 Share | Qty 100 Target ($) | Notes on Scale Delta |
|---|---:|---:|---:|---|
| Electronics, Connectors & Passives | 26.37 | 25.4% | ~21.20 | Audio IC/cap/switch/header removed (`−$3.60` @ 10–25); keeps full 4-port Hub + Port 4 Pogo Dock (`$8.50` / `~$6.20`) |
| Display (`B024JMV-N50-6DP0` Panel + `FH35C` FPC) | 27.00 | 26.0% | ~19.50 | Bare panel `$20–$28` @ 10–25 (`$24` mid) → `$14–$20` @ 100 (`$17` mid); FPC `$3.00 → $2.50` |
| PCB Fabrication & Turnkey PCBA (`70×48 mm`) | 9.50 | 9.2% | ~6.00 | Compact `70×48 mm` 4-layer ENIG board; stencil & pick-and-place amortized over 100 pcs |
| CNC Aluminum Shell, Diffuser Rim, Weighted Base & Mechanics | 40.80 | 39.4% | ~32.90 | Compact `78×58×47 mm` billet, zero acoustic bulkhead/O-ring/gaskets, `9.5 / 10` CNC score |
| **Total Estimated Unit BOM (`OwO Terminal S1`)** | **$103.67** | **100.0%** | **~$79.60** | **`~$24.57/unit` cheaper than `ADR-0009` (`$128.24`); hits ~$104 small-batch / ~$80 @ qty 100!** |

> **Prototype & Sourcing Notes:**
> - **Speakerless savings vs. `ADR-0009`:** Dropping `Dayton DMA45-4` + `DMA58-PR` (`−$16.77`), `MAX98357A` + `470 µF` + audio `TPS2553` + `JST-GH` (`−$3.60`), EPDM/Poron airtight gaskets/O-ring/polyfill (`−$2.00`), and shrinking the CNC billet + brass base to `78×58×47 mm` (`−$2.20`) cuts small-batch Terminal BOM by **`~$24.57/unit`** (`$128.24 → $103.67` @ qty 10–25; `~$96.10 → ~$79.60` @ qty 100).
> - **Early mechanical prototypes:** Use **MJF PA12 black nylon** (`~$9–$12/shell`) to validate `S1` AMOLED pocket fitment, coplanar `Z = 4.5–6.7 mm` **Diffuser Rim** light distribution, front **Magnetic Pogo Dock** alignment, and rear Port 1 **Hidden Coupling** before locking CNC 6061 tooling.

---

## 2. OwO Pad Companion Keypad BOM (Locked `2×1` Smooth-Top `78.0 × 40.0 × 20.0 mm` — `ADR-0010`)

`OwO Pad` (`78.0 × 40.0 × 20.0 mm`, `28.2 mm` to XDA PBT keycaps) pairs a `Raspberry Pi RP2040` running native **QMK + Vial WebHID** with a `TI TPS2116DRLR` priority power mux + `TI TS3USB221ARSER` USB 2.0 mux (zero back-feed between rear 4-pin `Mill-Max 399` pogo targets and standalone rear USB-C at `X = -26.0 mm, Z = 10.0 mm`), 3× `Kailh CPG151101S11` 5-pin hot-swap sockets, and `TTC Silent Bluish White V2` stock switches inside a matching bead-blasted matte-black CNC 6061 aluminum enclosure + `3.5 mm` satin-brass Weighted Base skirt + coplanar `Z = 4.5–6.7 mm` smoky PC Diffuser Rim.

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
| **RGB LEDs** | `SK6812MINI-E` Reverse-Mount Addressable RGB | Opsco | 3.2×2.8 mm | 6 | 0.42 | 0.30 | Shared MPN (3 south-facing per-key + 3 coplanar `Z = 4.5–6.7 mm` Diffuser Rim underglow; `≤120–150 mA` cap) |
| **Hot-Swap** | `CPG151101S11` 5-Pin MX Hot-Swap Sockets | Kailh | SMD | 3 | 0.15 | 0.09 | 10k+ LCSC (`~$0.025`/ea); accepts 3-pin or 5-pin MX switches |
| **USB-C Port** | `USB4105-GF-A` 16-Pin USB 2.0 Receptacle | GCT | SMD/TH | 1 | 0.75 | 0.55 | Standalone detached mode (`X = -26.0 mm, Z = 10.0 mm`); 40k–80k+ DK |
| **Dock (Pad Side)** | `Mill-Max 399-10-104-10-008000` Target + 2× N52 `Ø6×3 mm` | Mill-Max / K&J | 2.54 mm / Disc | 1 set | 2.50 | 1.80 | Opposite-pole keyed (`X = ±16.5 mm`, `S` Left / `N` Right); drops to `~$0.90` w/ ENIG PCB target pads |
| **Passives** | Consolidated `0603` R/C (~30 pcs: 5.1k, 27Ω, 10k, 330k/100k, MLCCs) | Yageo / Murata | 0603 | 1 lot | 0.85 | 0.55 | Shared values w/ `OwO Terminal` |
| **PCB + Plate + PCBA** | 4-Layer ENIG PCB (`72.0 × 34.5 mm`) + SMT + 1.5 mm FR4 Switch Plate | PCBWay | Custom | 1 set | 5.50 | 3.20 | Single-sided SMT (sockets + LEDs on bottom) |
| **Stock Switches** | `TTC Silent Bluish White V2` Quiet Tactile MX | TTC | 3/5-Pin MX | 3 | 2.10 | 1.65 | Runner-up alt: `Gazzew Boba U4 62g RGB Clear Top` (`~$1.95` / `$1.50`) |
| **Keycaps** | 1U Thick Matte-Black XDA PBT Keycaps (Blank or Subtle Legend) | OEM / KBDfans | XDA PBT | 3 | 1.80 | 1.05 | `28.2 mm` assembled cap rim; matches matte-black anodized shell |
| **CNC Top Shell** | CNC 6061 Aluminum (`78.0 × 40.0 × 20.0 mm`), Bead-Blasted Matte-Black Anodized | PCBWay CNC | Custom CNC | 1 | 14.50 | 10.50 | Smooth flat top deck; early proto: MJF PA12 (`~$6–$8`) |
| **Weighted Base** | CNC `C36000` Satin-Brass Base Plate (`3.5 mm` Exterior Skirt, `Z = 1.0–4.5 mm`) | PCBWay CNC | Custom CNC | 1 | 7.50 | 5.50 | Low-CG desk heft; `Z = 3.7 mm` milled interior pocket |
| **Diffuser Rim** | Coplanar Smoky-Translucent Polycarbonate Rim (`Z = 4.5–6.7 mm`, `76.8×38.8 mm`) | PCBWay CNC / SLA | Custom PC | 1 | 1.20 | 0.80 | Laser-level coplanar match w/ `OwO Terminal S1` Diffuser Rim |
| **Foams & Misc** | Poron plate/case foam, `1.0 mm` recessed silicone foot pad, M2 SS screws | McMaster / Die-Cut | Assorted | 1 lot | 2.00 | 1.35 | Kills hollow ping; hides bottom fasteners |
| **Total Estimated Unit BOM (`OwO Pad`)** | | | | | **$44.00** | **$30.41** | **Range: ~$40–$48 (qty 10–25) / ~$28–$34 (qty 100)** |

### Combined Docked Bundle (`OwO Terminal S1` + `2×1` `OwO Pad`)

| Configuration | Qty 10–25 Est. ($) | Qty 100 Target ($) |
|---|---:|---:|
| **`OwO Terminal S1`** (standalone / for Wooting UwU Stealth) | **$103.67** | **~$79.60** |
| **`2×1` `OwO Pad`** (standalone or snap-on companion) | **$44.00** | **$30.41** |
| **Complete Docked Pair (`Terminal S1` + `OwO Pad`)** | **$147.67** | **~$110.01** |

---

## 3. Early Firmware Prototyping Hardware (Non-Production)

Used strictly during pre-PCB firmware, display, RGB, and protocol bring-up (`#9`):

| Item | Purpose | Est. Cost ($) |
|---|---|---:|
| Waveshare `ESP32-S3-Touch-AMOLED-2.41` (SKU `30563` bare / `30589` enclosed) | Early QSPI display, PSRAM 60 FPS animation, Ambient RGB, and Wire Protocol bring-up *(ignore onboard touch)* | ~50.00–65.00 |
| Wooting UwU Stealth | Backwards-compatibility mechanical fit, coplanar RGB underglow framing, and Hub Port 1 USB-C pass-through validation | (existing unit) |
