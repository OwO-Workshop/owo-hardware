# Research: Clamshell Bare AMOLED Panels (2.41"–3.5"), Miniature Friction Hinges & Dynamic Folding FPC Durability

- **Issue:** `#12` (sub-issue of Wayfinder Map `#1`; informs millimeter-accurate 3D internal packaging cutaways for Mini 3-Key MacBook Pro clamshell concepts)
- **Date:** 2026-11-30
- **Baseline References:** `docs/research/rm690b0-amoled.md` (`#4`), `hardware/BOM.md`, `docs/SPEC.md`

---

## Executive Decisions

1. **Display Panel Reality (`2.41"` vs. `2.8"`–`3.5"`):**
   - **ONLY active-production bare AMOLED ≥ 2.4" drivable by `ESP32-S3-WROOM-1-N16R8` over QSPI today:** our already-verified **`2.41"` BOE `B024JMV-N50-6DP0` (`Raydium RM690B0`, `600×450` 4:3, `51.56 × 38.72 × 0.90 mm`, `$20–$28` @ qty 10–25)**. There are **zero** active-production bare AMOLED panels in the `2.8"–3.5"` range with QSPI.
   - **ONLY real active-production bare AMOLED upgrade above `2.41"` compatible with Espressif silicon:** **`2.69"` Good Display `GDOJ0269C01` (`Raydium RM69700`, `800×600` 4:3, `56.60 × 47.25 × 0.505 mm`, `~$35–$55` bare RFQ)** — **MIPI-DSI 2-lane ONLY** (no QSPI), which **forces an MCU architecture change to `ESP32-P4` (2-lane MIPI-DSI max) + `ESP32-C6`** (if Wi-Fi/BLE is kept) plus a `1.8 V` I/O rail and `+4.6 V` `ELVDD` PMIC.
   - **`2.8"`, `3.0"`, `3.1"`, and `3.5"` honest verdict:** Do **not** exist as active-production, Tier-1-sourceable bare AMOLEDs for Espressif MCUs. Active `2.8"`, `3.1"`, and `3.5"` color displays are **IPS TFT LCDs** (backlight stack ~2.3–3.0 mm thick, grey blacks); `2.95"` (`EDO295FM01`) and `3.5"` (`1440×1600`) VR AMOLEDs require **4-lane MIPI-DSI** (impossible even on `ESP32-P4`, which caps at 2 lanes); `3.0"`/`3.1"`/`3.47"` Samsung `AMS*` mobile panels are discontinued surplus stock.
2. **#1 Off-the-Shelf Miniature Friction Hinge (for `75–88 mm` wide, `35–65 g` CNC Aluminum Lid on `~220 g` Weighted Base):**
   - **Primary Production Pick:** **Pair (L + R) of `Southco ST-4A-8S-33`** (`0.08 N·m` each → **`0.16 N·m` total**; `Ø4.0 ± 0.01 mm` shaft/barrel, `~9.5 × 9.5 mm` pocket boss envelope, `~5.5–7.0 mm` axial housing length, press-in concealed zinc/steel body, 20,000 cycles, `~$9.62` qty 1 / `~$6–$8` est. @ qty 25 via Bisco/DB Roberts).
   - **One-Finger-Lift Tuning Option:** **Pair of `Southco ST-4A-3S-33`** (`2 × 0.034 = 0.068 N·m` total — identical `J-ST-4A` footprint, holds `3.5–4.5×` static lid gravity while staying near the `~0.065 N·m` tip-over threshold of a `220 g` base).
   - **Single-Active + Dummy-Pivot Alternates:** `Southco ST-5A-10S-33` (`0.113 N·m`, `Ø5.5 mm` shaft, `7.40 mm` housing depth) or `Reell TI-C5M-0.15-02` (`0.15 N·m`, `5.0 mm` profile, 30,000 cycles) on one side + free-spinning dowel pivot on the other.
   - **Fast MJF / Prototype Screw-Mount Pick (Misumi Stocked):** **Pair of `Sugatsune HG-MF08-BL`** (`2 × 0.078 = 0.156 N·m`, `25 × 20 × 2.0 mm` open / `6.0 mm` closed, `4 × M2` CSK holes, `$3–$6/ea`).
3. **Dynamic Folding FPC Ribbon & 40 MHz QSPI Reality:**
   - **NEVER fold the stock `B024JMV-N50-6DP0` bare-glass FPC across the hinge.** It is a static 2-layer ED-copper tail (`0.3 mm` pitch, 45-pin) bonded directly to fragile glass ACF; repeated flexing will fracture traces or peel the glass bond in `<50–200` cycles.
   - **Mandatory Solution:** Mount a tiny passive **Lid Interposer PCB** (`~44 × 10 × 0.8 mm`) inside the lid chin holding `Hirose FH35C-45S-0.3SHW(50)` + local decoupling caps, reducing the hinge crossing from 45 pins to a **20-pin, `0.5 mm` pitch (`10.5 mm` wide) GSG dynamic ribbon** routed through a **`45–55 mm` wide hollow center clutch channel** between the L/R friction hinges.
   - **Bend Radius Floor vs. Target:** Use a **1-layer Rolled-Annealed (RA) `12 µm` (`1/3 oz`) adhesiveless polyimide FPC** (`~0.055 mm` total thickness, copper strictly on the neutral axis) with **`R ≥ 2.5 mm` hard minimum** (for 5,000–20,000+ cycles; **never** crush to `R = 1.5 mm` on standard 2-layer FPC) and **`R = 4.0–5.0 mm` target** (`~8.5–10.5 mm` inner clutch loop) to also accept off-the-shelf **`Molex Premo-Flex 15166`** (`0.12 mm` extra-flexible FFC, rated up to 5M cycles at `R = 5 mm`) for zero-NRE prototyping. Enforce **GSG (`GND-SIG-GND`) pinout** + **`33 Ω` series resistors** at the `ESP32-S3` + `≤ 60 mm` total ribbon length for clean `40 MHz` QSPI EMI/SI.

---

## 1. Bare AMOLED / OLED Panel Trade Study (`2.41"` to `3.5"`)

### 1.1 Master Comparison Table (Verified Real-World Panels)

All dimensions are normalized to **landscape orientation** (`W × H`) for clamshell lid packaging. Active status reflects 2024–2026 catalog & fab reality across Good Display, BuyDisplay, DisplayModule, Panox, Waveshare, Panelook, and primary fabs (BOE, EverDisplay/EDO, Visionox, Samsung).

| Diagonal | Exact Part Number(s) | Tech & Status | Resolution & Aspect | Active Area (Landscape, mm) | Glass Outline (Landscape, mm) | Bare Thickness (mm) | Driver IC | Interface | Power Rails | Est. Price (Qty 10–25) | `ESP32-S3` QSPI? | `ESP32-P4` 2-Lane MIPI? |
|---|---|---|---|---|---|---|---|---|---|---:|---|---|
| **2.41"** *(Baseline)* | BOE **`B024JMV-N50-6DP0`** (Good Display `GDOJ024C45`, Densitron `DMA024QZHXNT0-1A`, DisplayModule `DMKTO0240R4CA`) | Rigid LTPS **AMOLED** — **Active** | `600 × 450` (`4:3`, 311 PPI) | `48.96 × 36.72` | `51.56 × 38.72` | `0.90` typ | Raydium **`RM690B0`** | **QSPI** (also 1L MIPI / 8b MCU) | `VDDIO/VCI`: `3.3 V`; `ELVDD/ELVSS`: **`±3.60 V`** (`≤72.4 mA`) | **$20–$28** (`$14–$20` @ 100) | **YES (Verified)** | Yes |
| **2.69"** | Good Display **`GDOJ0269C01`** / `-T01` (DisplayModule `DMKDO0270SVCA`) | Rigid LTPS **AMOLED** — **Active** | `800 × 600` (`4:3` PenTile RGB, 372 PPI) | `54.60 × 40.95` | `56.60 × 47.25` | `0.505` (bare cell) | Raydium **`RM69700`** | **MIPI-DSI 2-lane ONLY** *(no QSPI)* | `VDDIO`: `1.8 V`; `VCI`: `2.8–3.3 V`; `ELVDD`: `+4.6–6.0 V`; `ELVSS`: `−2.5 to −4.5 V` | **$35–$55** bare RFQ (`$99` qty-1 eval) | **NO** | **YES** *(requires P4 + 1.8V + PMIC)* |
| **2.8"** | *None as bare color AMOLED* *(BuyDisplay `2.8"` is `256×64` `SSD1322` mono PMOLED; Waveshare/TailorPixels `2.8"` `480×640` are IPS TFT)* | **No active bare color AMOLED** | N/A *(TFT: `480×640` / `240×320`)* | *(TFT ref: `57.6 × 43.2`)* | *(TFT ref: `~67 × 45`)* | *(TFT: `~2.3–2.8` w/ BL)* | *(TFT: `ST7701` / `ST7789`)* | *(TFT: RGB / SPI / MIPI)* | *(TFT: `3.3 V` + LED BL)* | *(TFT: `$8–$15`)* | **NO AMOLED** *(TFT only)* | **NO AMOLED** *(TFT only)* |
| **2.95"** | EverDisplay **`EDO295FM01`** (OSD `OSD030A3735-81`) | Rigid VR **AMOLED** — Active niche (HMD) | `1080 × 1200` (`9:10`, 547 PPI, 90 Hz) | `55.68 × 50.11` | `62.58 × 52.91` | `0.65` | Raydium **`RM67295`** | **MIPI-DSI 4-lane** | `1.8 V` I/O, `2.8–3.3 V` VCI, high-current `ELVDD/ELVSS` | **$40–$80** | **NO** | **NO** *(P4 is 2-lane max!)* |
| **3.0"** | Legacy Samsung `AMS300FW01` *(surplus)* | **Discontinued / Surplus** mobile AMOLED | `400 × 240` (WQVGA `5:3`) | `~65 × 39` | `~70 × 44` | `~1.1` | Legacy Samsung COG | RGB / SPI / legacy MIPI | `1.8/2.8 V` + `ELVDD/ELVSS` | Surplus only (`$15–$30`) | **Reject** *(EOL, 2.8× fewer px)* | **Reject** *(EOL)* |
| **3.1"** | Legacy Samsung `AMS309PW01` (`720×720`), `AMS310FN13` / `AMFN888` (`480×800`) *(BuyDisplay `3.12"` is `256×64` `SSD1362` mono PMOLED)* | **Discontinued / Surplus** mobile AMOLED *(active `3.1"` color = IPS TFT)* | `720 × 720` (`1:1`) or `800 × 480` (`5:3`) | `~55.6 × 55.6` / `~67 × 40` | Broker-dependent | `~1.0–1.3` | `TL2796` / Samsung S6E | Parallel RGB / MIPI | `1.8/2.8 V` + `ELVDD/ELVSS` | Broker surplus only | **NO** *(EOL)* | **NO** *(EOL / no 3-yr supply)* |
| **3.2"** | Eurotech / Youritech **`ET032NV01`** / **`ET032NV01-OT`** | Rigid **AMOLED** — Limited industrial | `640 × 360` (`16:9` nHD, 229 PPI) | `70.08 × 39.42` | **`77.70 × 42.50`** *(wider than 75 mm!)* | `~1.1–1.3` | Built-in COG MIPI | **MIPI-DSI** *(listed 4-lane on Panelook; confirm 1/2L on RFQ)* | `1.8 V` I/O, `2.8–3.3 V` VCI, `ELVDD/ELVSS` | **$25–$55** | **NO** | **Risky** *(verify lanes; fewer px than 2.41")* |
| **3.47" / 3.5"** | Legacy Samsung `AMS347FF01` (`360×640`), `AMS345PG02` / `AMS353FD09` (`480×800`); VR `3.5"` (`1440×1600`) | **Obsolete surplus** (`AMS*`) or **VR HMD 4-lane** *(active `3.5"` embedded = IPS TFT)* | `640 × 360` (`16:9`) or `1440 × 1600` (VR) | `76.80 × 43.05` (`AMS347FF01`) | **`85.25 × 48.05`** (`AMS347FF01`, forces `≥91 mm` lid!) | `1.32` (`AMS347FF01`) | Legacy Samsung COG / VR MIPI | MIPI-DSI (`AMS347`: MIPI; VR: **4-lane MIPI**) | `1.8/2.8–3.3 V` + `ELVDD/ELVSS` | **$15–$40** surplus / `$60+` VR | **NO** | **NO** *(EOL or 4-lane VR)* |

### 1.2 Honest Architectural Verdict on Panel Scaling

1. **Why `2.41"` is the Hard Ceiling for `ESP32-S3` QSPI AMOLEDs:**
   - Modern QSPI-capable AMOLED driver ICs with integrated GRAM (`SH8601`, `CO5300`, `ICNA3311`, `RM67162`, `RM690B0`) are engineered for wearables (`1.2"–2.16"`) and compact handheld instruments (`2.41"` `RM690B0`). Above `2.41"`, AMOLED glass cuts jump straight to mobile/VR/automotive driver ICs (`RM69700`, `RM67295`, Novatek/Samsung DDIs) that **drop QSPI entirely** in favor of MIPI-DSI (`2-lane` or `4-lane`).
   - Across Good Display, BuyDisplay, DisplayModule, Waveshare, LilyGo, and Panox, **`2.41"` `B024JMV-N50-6DP0` (`600×450`) is the largest actively produced bare AMOLED that works natively on `ESP32-S3-WROOM-1-N16R8` QSPI** — and it also fits inside the exact **`75 mm` width of `OwO Pad`** with comfortable `~11.7 mm` structural side margins (or a slim `~62–66 mm` lid if bezel-minimized).
2. **If You Insist on Larger Than `2.41"` AND True AMOLED (`2.69"` `GDOJ0269C01`):**
   - **`2.69"` `GDOJ0269C01` (`800×600`, `56.60 × 47.25 × 0.505 mm`)** is the **only** clean, active-production 4:3 AMOLED step up that fits inside a `75–88 mm` clamshell lid (`+11.5%` linear width, `+24%` active screen area, `+78%` pixel count over `2.41"`).
   - **System Penalty:** Because `RM69700` is **2-lane MIPI-DSI only**, adopting `2.69"` breaks our locked `ESP32-S3-WROOM-1-N16R8` Single Motherboard (`ADR-0001`):
     - Must switch primary MCU to **`ESP32-P4`** (confirmed **2-lane MIPI-DSI @ up to 1.5 Gbps/lane**, driving up to `1280×800 @ 60 Hz` per Espressif datasheet), plus **`ESP32-C6`** if wireless is retained (adds second module + SPI/SDIO host link; unnecessary if USB-only).
     - Must add a `1.8 V` LDO for `VDDIO`, switch OLED pixel rails from `LM27762` (`±3.6 V`) to a `+4.6 V` boost/invert PMIC (`TI TPS65631W` or `TI TPS65130RGER`), and route controlled-impedance `100 Ω` MIPI differential pairs across the hinge (forcing a micro-coax harness or shielded controlled-impedance flex — see Section 3).
     - Adds `+$20–$35/unit` in panel + MCU + hinge-cable BOM at qty 10–25.
3. **Why `2.8"`, `3.0"`, `3.1"`, and `3.5"` Clamshell Concepts Cannot Use Bare AMOLED:**
   - Any `2.8"`–`3.5"` clamshell concept that stays on Tier-1 active components **must either:**
     - **Stay at `2.41"` AMOLED (`ESP32-S3` QSPI)** and use a `75 mm` (`OwO Pad`-matched) or `80 mm` wide MacBook-style frame with a clean matte-black glass bezel (like a real MacBook display assembly — a `68 × 50 mm` black glass cover window over the `48.96 × 36.72 mm` active area looks crisp and intentional when the OLED black matches the bezel!), **OR**
     - **Step to `2.69"` AMOLED (`ESP32-P4` 2-lane MIPI-DSI)** inside a `75–82 mm` lid, **OR**
     - **Abandon AMOLED for an IPS TFT LCD** (`2.8"` `480×640` `ST7701` or `3.5"` `320×480`/`480×640` IPS), which violates our true-black AMOLED spec (`ADR-0003`) and adds `~1.8–2.2 mm` of lid thickness for the LED backlight stack.

---

## 2. Miniature Friction Hinges: Physics Math & Real Tier-1 Part Numbers

### 2.1 Exact Clamshell Torque & Tip-Over Physics (`75–88 mm` Lid, `35–65 g` Lid, `~220 g` Base)

#### Step 1: Static Lid Holding Torque ($T_{\text{gravity}}$)
For a CNC 6061 aluminum lid (`75–88 mm` W × `56–64 mm` H × `5.0–6.0 mm` T) housing the `2.41"` AMOLED glass (`~8 g`), optional cover lens (`~6 g`), passive interposer PCB (`~3 g`), and hollowed CNC shell (`~25–45 g`), total lid mass is **$m_{\text{lid}} = 35\text{–}65\text{ g}$** (`~50 g` nominal) with center of gravity at **$r_{\text{CG}} \approx 26\text{–}30\text{ mm}$** (`0.028 m` nominal) from the hinge axis:

$$T_{\text{gravity}} = m_{\text{lid}} \cdot g \cdot r_{\text{CG}} \cdot \cos\theta$$

| Lid Mass ($m_{\text{lid}}$) | CG Distance ($r_{\text{CG}}$) | Worst-Case Static Torque ($\theta = 0^\circ$) | In `kgf·cm` | In `in·lbf` |
|---:|---:|---:|---:|---:|
| `35 g` (slim 75 mm MJF/thin CNC) | `26 mm` | **`0.0089 N·m`** | `0.091` | `0.079` |
| `50 g` (nominal 75 mm CNC Al) | `28 mm` | **`0.0137 N·m`** | `0.140` | `0.121` |
| `65 g` (wide 88 mm CNC Al + lens) | `30 mm` | **`0.0191 N·m`** | `0.195` | `0.169` |

#### Step 2: Keystroke Shock & Wear Margin (Lower Bound)
Unlike a passive photo frame, the **Mini 3-Key MacBook Pro** has **3 mechanical MX switches integrated into the base**! Pressing/bottoming-out mechanical keys transmits `3–4 g` impulse accelerations into the lid:
- Dynamic impulse torque (`50 g` lid @ `3.5 g`): $3.5 \times 0.0137 \approx \mathbf{0.048\text{ N}\cdot\text{m}}$.
- Accounting for `−20%` end-of-life friction wear (Southco/Reell 20,000–30,000 cycle tolerance) + `1.3×` safety factor:
  - **Minimum Total Hinge Torque (zero screen wobble while typing):** **`≥ 0.075–0.085 N·m`** (and **`≥ 0.10 N·m`** for crisp MacBook-like damping).

#### Step 3: Base Tip-Over & One-Finger Opening Ceiling (Upper Bound)
With a CNC brass/stainless **Weighted Base** (`m_base ≈ 220 g = 0.220 kg`) and base CG located **$x_{\text{base}} \approx 30\text{ mm}$** forward of the rear hinge pivot edge:

$$M_{\text{restore,base}} = m_{\text{base}} \cdot g \cdot x_{\text{base}} = 0.220 \times 9.81 \times 0.030 = \mathbf{0.0647\text{ N}\cdot\text{m}}$$

- **True one-finger opening (without holding the base down)** requires $T_{\text{total}} \le M_{\text{restore,base}} \approx \mathbf{0.065\text{ N}\cdot\text{m}}$ (on a `220 g` base) — OR increasing the brass Weighted Base to **`~350–400 g`** (feasible via a `75 × 60 × 9.5 mm` C360 brass slab = `~360 g` minus pockets!) to one-finger-open **`0.10–0.12 N·m`**!
- **Crisp, authoritative MacBook-like feel** (stays rock-solid during mechanical keystrokes, smooth thumb-assisted opening without feeling stiff):
  - **Target Total Friction Torque:** **`0.10–0.18 N·m`** (`1.0–1.8 kgf·cm` / `0.9–1.6 in·lbf`).
  - **Hard Upper Ceiling:** Avoid exceeding **`0.22–0.25 N·m`** total — above `0.25 N·m`, lifting a `58 mm` lid demands `>4.3 N` (`>440 gf`) at the front lip, which feels harsh and violently lifts a `220 g` base off the desk.

> **Critical Dual-Hinge Packaging Trap:** If you place **two** hinges (Left + Right) to leave the center clear for the FPC ribbon, **total torque = 2 × single-hinge torque**. Pairing two `0.15 N·m` hinges yields **`0.30 N·m`** (too stiff!). Either:
> 1. Use **two `0.034–0.08 N·m` hinges** (`2 × Southco ST-4A-8S-33 = 0.16 N·m`, or `2 × ST-4A-3S-33 = 0.068 N·m`), **OR**
> 2. Use **one `0.11–0.15 N·m` active friction hinge** (Left) + **one free-spinning precision dowel pivot** (Right, `Ø4–5 mm` stainless pin in a PTFE/Delrin bushing) to hit `0.11–0.15 N·m` total with zero over-constraint!

---

### 2.2 Verified Off-the-Shelf Miniature Friction Hinges (Exact Dimensions for 3D CAD)

| Rank | Manufacturer & Exact MPN | Style & Materials | Nominal Torque (Per Hinge) | Recommended Config & Total Torque | Barrel / Shaft OD (mm) | Axial Length & Body Footprint (mm) | Cycle Life & Max Radial Load | Sourcing & Est. Price | Best Use Case |
|---|---|---|---|---|---|---|---|---|---|
| **#1 (Production Winner)** | **Southco `ST-4A-8S-33`** *(low-torque alt: **`ST-4A-3S-33`**)* | Concealed press-in embedded barrel; zinc alloy housing + steel shaft (natural) | **`0.08 N·m`** (`0.82 kgf·cm` / `0.75 in·lbf`) *(alt `-3S`: **`0.034 N·m`**)* | **Pair (L + R):** **`0.16 N·m`** *(or `0.068 N·m` w/ `-3S` for 1-finger lift)* | **`Ø4.0 ± 0.01 mm`** shaft/press-in bore | Housing length **`~5.5–7.0 mm`**; structural mounting envelope **`9.5 × 9.5 mm`** (Trade Drawing **`J-ST-4A`**) | **20,000 cycles** (`±20%`); `200 N` (`45 lbf`) radial | Southco distributors: **Bisco Industries**, DB Roberts, Hardware Specialty, Monroe Eng.; **`~$9.62` qty 1** (`~$6–$8` @ 25; `$3.41` @ vol) | **Final CNC 6061 Aluminum Clamshell** — hidden zero-screw MacBook aesthetic; two end hinges leave **`45–55 mm`** center clear for FPC! |
| **#2 (Single-Active Alt)** | **Southco `ST-5A-10S-33`** *(stronger alt: **`ST-5A-16S-33`**)* | Concealed press-in embedded; zinc alloy housing, steel shaft, Al adapter | **`0.113 N·m`** (`1.15 kgf·cm` / `1.00 in·lbf`) *(alt `-16S`: **`0.181 N·m`**)* | **1× Active (L) + 1× Free Pivot Pin (R):** **`0.113 N·m`** *(or `0.181 N·m`)* | **`Ø5.5 ± 0.01 mm`** shaft | Max housing pocket depth **`7.40 mm`**; max adapter depth **`4.15 mm`**; axial length **`~6.8–7.4 mm`** (Trade Drawing **`J-ST-5A`**) | **20,000 cycles** (`±20%`); `223 N` (`50 lbf`) radial | Southco distributors: **DB Roberts**, Zoro, Hardware Specialty, Marek; **`~$10–$12` qty 1** | **Single-hinge-torque CNC build** — cuts hinge BOM in half (`1` friction unit + `$0.50` dowel pin) and prevents dual-axis binding! |
| **#3 (30k-Cycle Slim Insert)** | **Reell `TI-C5M-0.15-02`** *(single-fin)* / **`TI-C5M-0.15-01`** *(knurled shaft)* | Concealed embedded `ReellTorq®` clip; zinc housing, hardened steel clip, PM shaft | **`0.15 N·m`** (`1.53 kgf·cm`, `±30%`) | **1× Active (L) + 1× Free Pivot Pin (R):** **`0.15 N·m`** | **`5.0 mm`** nominal housing profile | Compact body envelope **`~10.0–14.1 mm`** depending on `-01` knurled vs `-02` fin; **`360°`** continuous | **30,000 cycles** | Reell direct / authorized motion distributors (**Actronic Solutions**, **TDS Precision Products**); quote (`~$6–$12` est.) | **Ultra-slim `5 mm` lid/spine profile** needing 30k-cycle `ReellTorq®` smoothness. |
| **#4 (Prototype / Misumi Pick)** | **Sugatsune LAMP `HG-MF08-BL`** *(alt: **`HG-MF15-BL`**)* | Flat screw-mount leaf hinge; matte-black POM resin body + `SUS303` SS shaft | **`0.078 N·m`** (`0.8 kgf·cm`, `±25%`) *(alt `MF15`: **`0.147 N·m`**)* | **Pair (L + R) `HG-MF08-BL`:** **`0.156 N·m`** *(or 1× `MF15`: `0.147 N·m`)* | Concealed SS shaft inside **`6.0 mm`** closed knuckle height | `HG-MF08`: **`25.0 mm (W) × 20.0 mm (H) × 2.0 mm (t)`** open; `4 × Ø2.4 / Ø4.2 mm` CSK (`M2`/`#2` screws); `190°` range | Standard LAMP free-stop duty | **Misumi USA / Global** (`HG-MF08-BL`, `HG-MF15-BL`), Sugatsune distributors; **`$3.00–$6.00/ea`** | **Early MJF PA12 & bench prototypes** — zero press-fit reaming tolerances, instant Misumi stock, low cost! |

### 2.3 Rejected Hinges (Do NOT Model in 3D CAD!)

- **Southco `ST-7A` (`ST-7A-30SA/SB-33`):** Minimum symmetric torque is **`0.34 N·m`** (asymmetric min `0.27 N·m`), body block `15 × 31.7 mm` with `4 × M3` holes — **2×–4× too stiff** and consumes too much rear width.
- **Southco `E6-10` (`E6-10-208-50`):** Minimum torque **`0.90 N·m`**, `50.8 × 50.8 mm` cabinet leaf — **6×–10× too stiff** and physically wider than half the chassis.
- **Reell `TI-120` / `TI-140`:** `TI-120` minimum torque is **`0.25 N·m`** inside a **`9 × 18 × 29.2 mm`** nylon block (`TI-140` starts at `1.4 N·m`, `19 g`) — both too large and too stiff for a `75 mm` mini clamshell.
- **Sugatsune `HG-ITS25` / `HG-TB7` / `HG-TA20`:** `HG-ITS25` is `2.5 N·m`, `44 × 56 × 15.5 mm`, **`50 g`**; `HG-TB7` is `0.7 N·m`, **`30 g`** — a single hinge weighs nearly as much as the entire lid.
- **Generic OEM / TIH / Sinostar Stacked-Washer Laptop Barrel Hinges (`Ø4–5 mm × 15–25 mm`):** Mechanically viable at `0.10–0.20 N·m` for mass-produced laptops (`>1,000` units with custom stamped L-brackets), but **unsuitable for an open-source hardware BOM** because exact bracket CAD and repeatable torque lots have no guaranteed off-the-shelf Tier-1 distributor SKU.

### 2.4 Mechanical Envelope Rule for 3D Packaging Subagents

When modeling the rear hinge spine in Fusion 360 / Blender cutaways for a **`75–88 mm`** wide Mini MacBook Pro clamshell:
- **DO NOT model a single solid rod spanning the full width** (you would block the display FPC!).
- **Model a Split-Clutch Architecture (authentic MacBook Pro topology):**
  - **Left & Right Friction Bosses:** Place two **`Southco ST-4A-8S-33`** pockets (or **1× `ST-5A-10S-33` Left + 1× `Ø4–5 mm` stainless dowel pin Right**) inside `Ø7.5–9.5 mm` CNC hinge knuckles occupying **`10–12 mm`** on each outer end (or inset `4–6 mm` from corners).
  - **Hollow Center Cable Bridge (`45–55 mm` clear span):** Between the L/R hinges, machine/cap a matte-black anodized aluminum or Delrin **central clutch shroud (`Ø8.5–10.0 mm` outer contour)** enclosing a **`~7.0–8.5 mm` internal hollow cavity** where the `10.5 mm` wide 20-pin dynamic FPC rolls freely without pinching or rubbing any moving metal shaft!
  - **Hard Mechanical Travel Stop (`110°–115°`):** Because `ST-4A`, `ST-5A`, and `TI-C5M` are `360°` continuous-rotation friction elements, the CNC aluminum base rear lip and lid bottom bevel **must incorporate an integral mechanical hard stop at `110°–115°` open** (with a thin `0.5 mm` Poron/silicone bumper pad to prevent anodized aluminum-on-aluminum marring and protect the FPC from over-extension!).
  - **Closed-Lid Magnetic Detent:** Embed 2× miniature **`Ø3 × 1.5 mm` N52 magnets** (front lip of lid & front deck of base, flush under thin aluminum wall or recessed rubber feet) for that crisp MacBook "snap shut" feel without relying on hinge spring-back.

---

## 3. Dynamic Folding FPC Ribbon & 40 MHz QSPI Signal-Integrity / Fatigue Reality

### 3.1 Why the Stock `B024JMV-N50-6DP0` Panel FPC CANNOT Cross the Hinge

1. **Wrong Copper Metallurgy & Layer Count:** The bare glass FPC tail on `B024JMV-N50-6DP0` (`GDOJ024C45`) is a fine-pitch (`0.3 mm` staggered, 45-pin), 2-layer, **static flex-to-install** circuit built with **Electrodeposited (ED) copper** (vertical columnar grain structure that work-hardens and cracks under cyclic bending). Its `R ≥ 0.6 mm` minimum bend spec applies to a **single permanent assembly bend**, never repeated `0° ↔ 110°` cycling.
2. **Tail Geometry & ACF Glass Peel Hazard:** The OEM tail is short (`~15–22 mm` exit) and bonded directly to the `0.90 mm` glass chin via Anisotropic Conductive Film (ACF). Any cyclic tension or torsional shear transmitted into the ACF bond permanently delaminates pixel columns/rows on a `$24` panel.

### 3.2 Mandatory Clamshell Display Interconnect Architecture: Lid Interposer PCB + 20-Pin Dynamic Bridge

To hit **5,000–25,000+ open/close cycles** with zero display failures and clean `40 MHz` QSPI:

1. **Lid Interposer Mini-PCB (`~44 × 10 × 0.8 mm`, 2-layer ENIG FR-4):**
   - Sits rigidly bonded inside the lower lid chin directly behind the AMOLED glass (backed by `0.3 mm` Poron pad).
   - Hosts **`Hirose FH35C-45S-0.3SHW(50)`** (`0.9 mm` mated height) so the panel's stock 45-pin FPC folds **once statically** (`R ≥ 1.0 mm`) and never moves again.
   - Hosts local **`10 µF` + `100 nF` `0603` decoupling caps** on `ELVDD`, `ELVSS`, and `OLED_VDD3V3`, plus `IM1 = 3V3` / `IM0 = GND` QSPI strap resistors and `10 kΩ` `RESX` pull-up.
   - Hosts a **`20-pin, 0.5 mm pitch` ZIF connector** (`Hirose FH12-20S-0.5SH(55)` or `Molex 52745-2097`, `2.0 mm` mated height, DigiKey/Mouser Tier-1 stocked) facing downward toward the hollow center hinge clutch.
2. **20-Pin GSG Bridge Pinout (`10.5 mm` total ribbon width):**
   Compressing 45 bare-glass pins down to **20 active conductors** keeps the hinge ribbon narrow (`10.5 mm`) while alternating **Ground-Signal-Ground (GSG)** on every high-speed `40 MHz` line:

| Pin(s) | Signal | Role |
|---:|---|---|
| 1 | `OLED_ELVDD` (`+3.60 V`) | Positive OLED anode (`≤ 72.4 mA` max vs. `500 mA/pin` ZIF/FFC rating = ~7× margin) |
| 2 | `GND` | Power return + isolation |
| 3 | `OLED_ELVSS` (`−3.61 V`) | Negative OLED cathode (`≤ 72.4 mA` max; ~7× margin) |
| 4 | `GND` | Power return + isolation |
| 5 | `OLED_VDD3V3` (`+3.30 V`) | `VCI` + `VDDIO` (`≤ 20 mA`) |
| 6 | `GND` | GSG shield left of `CLK` |
| 7 | `DISP_CLK` (`40 MHz`) | QSPI Clock (`GPIO12` / `FSPICLK`) — flanked by `GND` on pins 6 & 8 |
| 8 | `GND` | GSG shield between `CLK` and `D0` |
| 9 | `DISP_D0` (`FSPID`) | QSPI Data 0 (`GPIO11`) |
| 10 | `GND` | GSG shield |
| 11 | `DISP_D1` (`FSPIQ`) | QSPI Data 1 (`GPIO13`) |
| 12 | `GND` | GSG shield |
| 13 | `DISP_D2` (`FSPIWP`) | QSPI Data 2 (`GPIO14`) |
| 14 | `GND` | GSG shield |
| 15 | `DISP_D3` (`FSPIHD`) | QSPI Data 3 (`GPIO9`) |
| 16 | `GND` | GSG shield |
| 17 | `DISP_CS` (`FSPICS0`) | QSPI Chip Select (`GPIO10`, active low) |
| 18 | `GND` | GSG shield |
| 19 | `DISP_RST` | Active-low hardware reset (`GPIO8`, DC / low-speed) |
| 20 | `DISP_TE` | `60 Hz` VSYNC tearing-effect pulse (`GPIO21`) |

### 3.3 Fatigue Physics & Exact Bend Radius Rules (`R ≥ 1.5–2.0 mm` Reality Check)

**Push-back on `R = 1.5–2.0 mm`:** Under **IPC-2223** dynamic flex design standards, cyclic copper fatigue is governed by outer-fiber bending strain:

$$\varepsilon_{\text{Cu}} \approx \frac{y_{\text{Cu}}}{R}$$

where $y_{\text{Cu}}$ is the distance from the mechanical **neutral axis** to the farthest copper surface.
- In a **2-layer FPC (`t ≈ 0.13 mm`)** or standard **`0.27 mm` FFC (`Molex 15266` / `15020`)**, copper sits far off the neutral axis ($y \approx 0.05\text{–}0.065\text{ mm}$). Bending to `R = 1.5–2.0 mm` produces **`2.5%–4.3%` strain** — fracturing copper traces in **a few hundred cycles**.
- In a **symmetric 1-layer Rolled-Annealed (RA) copper adhesiveless FPC** (`12.5 µm` base PI + `12 µm` `1/3 oz` RA Cu + `12.5 µm` coverlay PI, total thickness **`t ≈ 0.050–0.055 mm`** — standard PCBWay dynamic flex build):
  - The single `12 µm` RA copper layer sits **directly on the neutral axis**, so $y_{\text{Cu}} = t_{\text{Cu}}/2 = \mathbf{0.006\text{ mm}}$ (`6 µm`).
  - At **`R = 2.0 mm`**: $\varepsilon_{\text{Cu}} = 0.006 / 2.0 = 0.30\%$ (borderline safe for ~5,000–10,000 cycles, but tight for polyimide coverlay delamination).
  - At **`R = 2.5–3.0 mm`** (`50×` total thickness): $\varepsilon_{\text{Cu}} = 0.20\text{–}0.24\%$ → comfortably clears **`10,000–25,000+` cycles** (`0° ↔ 110°` hinge arc).
  - At **`R = 4.0–5.0 mm`** (`80×–100×` total thickness, full **IPC-2223 1-layer dynamic spec**): $\varepsilon_{\text{Cu}} \le 0.15\%$ → **`100,000+` cycles**, AND unlocks drop-in use of off-the-shelf **`Molex Premo-Flex 15166`**!

### 3.4 Dynamic Interconnect Options Comparison

| Option | Exact Spec / Part Number | Thickness / OD | Required Dynamic $R_{\min}$ | Cycle Life | 40 MHz QSPI SI & EMI | Est. Cost (Qty 10–25) | Verdict |
|---|---|---|---|---|---|---:|---|
| **Option 1 (Production #1):** Custom **1-Layer RA Copper Dynamic FPC** | PCBWay 1-layer adhesiveless PI (`12.5 µm` PI + `12 µm` 1/3 oz **RA Cu** + `12.5 µm` coverlay = `~0.055 mm`), `20-pin 0.5 mm` pitch (`10.5 mm` wide), `0.30 mm` PI stiffener only at ZIF tabs, **GSG pinout** | **`0.055 mm`** | **Hard floor: `R ≥ 2.5 mm`** (`5.0 mm` loop ID); **Target: `R = 3.5–5.0 mm`** (`7–10 mm` loop ID) | **10,000–100,000+ cycles** | Clean `40 MHz` QSPI w/ GSG coplanar shielding + `33 Ω` series resistors + `≤ 60 mm` length | **`~$1.50–$3.00/ea`** + `2 × $0.80` ZIF | **RECOMMENDED FOR PRODUCTION** — thinnest hinge profile, lowest cost, 100% open-source Gerber reproducible. |
| **Option 2 (Zero-NRE Proto #1):** **`Molex Premo-Flex 15166`** Extra-Flexible FFC | **`Molex 15166-0213`** (`51 mm` L) or **`15166-0215`** (`76 mm` L), 20-ckt, `0.5 mm` pitch, `0.035 mm` Sn-plated flat Cu, `0.12 mm` thick | **`0.12 mm`** | **`R ≥ 4.0–5.0 mm`** *(Molex dynamic loop test = `R = 5.0 mm`)* | **Up to 5,000,000 cycles** (at `R ≥ 5 mm`) | Same GSG pinout + `33 Ω` series damping; slightly stiffer than 1L PI FPC; **do NOT substitute `15266`/`15020` (`0.27 mm` thick)** | **`~$1.20–$2.50/ea`** stocked DigiKey/Mouser | **RECOMMENDED FOR BENCH / MJF PROTOTYPES** — zero custom FPC lead time if clutch cavity allows `R ≥ 4.0–5.0 mm`. |
| **Option 3 (MIPI-DSI Only):** **Micro-Coax Harness** (`I-PEX CABLINE-VS` / `Hirose DF36`) | 20-ckt bundled **`AWG 42`** (`0.35 mm` OD) or **`AWG 44`** (`0.30 mm` OD) individual `50 Ω` coax | `~2.2–2.8 mm` bundle OD | **`15×–20×` individual coax OD** = **`R ≥ 4.5–6.0 mm`** (or pure axial torsion) | **50,000+ cycles** | Gold-standard `50 Ω` shielded coax; near-zero EMI; supports GHz MIPI-DSI | **`$12–$25/ea` + `$300–$800` NRE** | **Overkill for `ESP32-S3` QSPI**; **mandatory ONLY** if migrating to `ESP32-P4` + `2.69"` MIPI-DSI (`>500 Mbps/lane`). |

### 3.5 Mandatory Layout & Mechanical Routing Checklist (FPC + 40 MHz QSPI)

1. **Perpendicular traces only** across the dynamic bend zone — zero diagonal traces, zero 90° corners, zero vias/pads/stiffeners within `≥ 2.0 mm` of the moving bend zone (leave **`≥ 5.0 mm` straight strain-relief span** exiting both ZIF connectors before the bend begins).
2. **No solid ground plane in the bend zone** (1-layer coplanar **GSG** keeps copper strictly on the neutral axis; never make a 2-layer dynamic bridge for QSPI).
3. **`33 Ω` `0603` series termination resistors** directly adjacent to `ESP32-S3` native `SPI2` IO MUX pins (`GPIO 9–14`) to tame `40 MHz` edge rates (`~2–3 ns`) and suppress radiated EMI along the `50–60 mm` unshielded bridge.
4. **Total bridge length `≤ 55–65 mm`:** Place the base-side `20-pin 0.5 mm` ZIF connector right along the rear edge of the Single Motherboard behind the center clutch, and route the ribbon in an unpinched **`C-loop` or `180°–270°` slack service arc** (`R ≥ 3.0–4.5 mm`) inside the hollow `Ø8.5–10.0 mm` center clutch shroud so the ribbon glides without tension as the lid rotates `0° ↔ 110°`.

---

## 4. Primary Sources

- **2.41" `RM690B0` AMOLED Baseline:** `docs/research/rm690b0-amoled.md` (BOE `B024JMV-N50-6DP0`, Good Display `GDOJ024C45`, Densitron `DMA024QZHXNT0-1A`, Raydium `RM690B0 DataSheet_V0.2.pdf`, LilyGo `T4-S3-240719.pdf`).
- **2.69" `RM69700` AMOLED:** Good Display `GDOJ0269C01` / `GDOJ0269C01-T01` (`e-paper-display.com` / `good-display.com`), DisplayModule `DMKDO0270SVCA`, Raydium `RM69700` 2-lane MIPI-DSI specification.
- **2.8"–3.5" AMOLED vs. IPS TFT Market Audit:** BuyDisplay (`buydisplay.com`), Good Display (`good-display.com`), Panox Display (`panoxdisplay.com`), Waveshare (`waveshare.com`), Panelook (`EDO295FM01`, `ET032NV01`, `AMS347FF01`, `AMS309PW01`).
- **ESP32-P4 MIPI-DSI Limit:** Espressif `ESP32-P4` Datasheet / Hardware Design Guidelines (`2-lane` MIPI D-PHY v1.1 max, `1.5 Gbps/lane`, up to `1280×800 @ 60 Hz`).
- **Southco Embedded Constant-Torque Hinges:** Southco `ST-4A` (`ST-4A-8S-33`, `ST-4A-3S-33`, Trade Drawing `J-ST-4A`), `ST-5A` (`ST-5A-10S-33`, `ST-5A-16S-33`, Trade Drawing `J-ST-5A`), `ST-7A`, `E6-10` datasheets & Bisco Industries / DB Roberts / Marek distributor specifications.
- **Reell Miniature Torque Inserts:** Reell `TI-C5M` (`TI-C5M-0.15-02`, `TI-C5M-0.15-01`), `TI-120`, `TI-140` datasheets (`reell.com`, Actronic Solutions, TDS Precision Products).
- **Sugatsune Mini Torque Hinges:** Sugatsune LAMP `HG-MF08-BL`, `HG-MF15-BL`, `HG-ITS25`, `HG-TB7` (`sugatsune.com`, Misumi USA `misumi-ec.com`).
- **Dynamic Flex & Interconnects:** IPC-2223 dynamic flex bend radius guidelines, PCBWay flexible PCB RA copper design rules (`pcbway.com`), Molex `Premo-Flex 15166` / `15266` / `15020` specifications (`molex.com`), I-PEX `CABLINE` / Hirose `DF36` AWG 42/44 micro-coax bend-radius guidelines (`i-pex.com`).
