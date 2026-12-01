# Exact Component Datasheet Dimensions Audit (`OwO Terminal S1` + `OwO Pad`)

- **Date:** 2026-12-01
- **Scope:** 1:1 verified manufacturer mechanical dimensions for every display, electronic, connector, dock, switch, fastener, rear-firing speaker candidate, and optional tactile easter-egg component prior to Blender 1:1 assembly verification (`owo_full_assembly_1to1.blend`) and Fusion 360 freeze.
- **Machine-Readable Companion:** `/Volumes/Tabletop/.tmp/uwu-terminal/exact_part_dimensions.json`

---

## Executive Alert: 8 Critical Mechanical Surprises Found in Official Datasheets

| # | Severity | Part / Subsystem | Surprise Caught in Real Datasheet | Required Action Before CAD / PCBA Freeze |
|---:|:---:|---|---|---|
| **1** | **P0 (Wrong MPN!)** | **`Mill-Max 399-10-104-10-009000`** vs **`399-10-104-10-008000`** | **`-009000` is a RIGHT-ANGLE MALE PIN HEADER** (`MM #5011`, `4.00 mm` protruding pin), **NOT** a flat pogo target! The real flat-face target strip is **`399-10-104-10-008000`** (`MM #1940`, `Ø1.829 mm` flat gold face). | Lock **`399-10-104-10-008000`** everywhere; purge all `-009000` references. |
| **2** | **P0 (Z-Height + Ballast Short!)** | **`Mill-Max 829-22-004-20-001101`** + **`399-10-104-10-008000`** | **(A)** Both connectors put pin centerline at exactly **`0.100"` (`2.540 mm`)** above PCB top (`Z = 11.44 mm` Terminal / `10.94 mm` Pad — **NOT `14.80 mm`**, and `0.50 mm` mismatched between Terminal & Pad!).<br>**(B)** Both have **`~3.05–3.20 mm` TH tails** (`1.45–1.60 mm` protrusion **below** `1.60 mm` PCB bottom!). On Terminal (`Z_bot = 7.30`), `829` tails drop to **`Z = 5.70–5.85 mm`**, **SHORTING/COLLIDING into the `Z = 6.20 mm` internal brass ballast step!** | Either decouple `Z_pogo = 11.44 mm` (and raise Pad PCB `+0.50 mm` to `Z_top = 8.90 mm`) OR use vertical castellated FR-4 risers (`+3.36 / +3.86 mm`). **Mandatory:** Mill a local clearance pocket (`Z ≤ 4.5 mm`) in Terminal brass ballast under `J3` (or trim tails `≤ 0.8 mm`). |
| **3** | **HIGH (Speaker Height Clash)** | **`JST BM02B-GHS-TBT`** + **`GHR-02V-S`** | Unmated vertical `BM02B` header is `4.05 mm` tall, **BUT mated with `GHR-02V-S` plug it reaches `7.30 mm`** (+ `~2.5 mm` wire bend = **`~9.8 mm` → `Z = 18.7 mm`**) — **collides by `4.2 mm`** with any rear speaker (`Z_bot = 14.5 mm`)! | Use right-angle **`JST SM02B-GHS-TB`** (**`4.25 mm` mated height → `Z = 13.15 mm`**, `+1.35 mm` clear!) OR place vertical `BM02B` strictly forward under the `35°` ramp (`Y < 30 mm`). |
| **4** | **HIGH (Depth +2 mm)** | **`Same Sky CES-702817-34L200-67`** (`S1-Rear64`) | Part number says `17` (`17.0 mm` box), **but overall max depth is `19.0 mm`** (rear magnet/contour) + `1.0 mm` custom front face gasket = **`20.0 mm` installed**! No external screw tabs. | Model full **`70.0 × 28.0 × 19.0 mm` (+ `1.0 mm` gasket = `20.0 mm`)** in Blender. Fits `S1-Rear64` (`78×64×47 mm`) with `+3.52 mm` horiz (`+2.02 mm` norm.) slope margin and `+1.50 mm`/side X. |
| **5** | **HIGH (Flange Tabs)** | **`Same Sky CES-693118-34L200`** (`S1-Rear67`) | Official datasheet confirms **integrated flanged mounting screw holes + factory adhesive** within `69.6 × 31.0 × 17.9 mm` overall span (`+1.70 mm`/side inside `73.0 mm` cavity). | Import official Same Sky `.STEP` before CNC cut to verify exact flange ear outline and sound-port alignment to rear micro-dot grille. |
| **6** | **MEDIUM (Encoder Code Trap)** | **`Bourns PEC11R`** (Right-Flank Dial) | Bourns **`PEC11R-4xxx`** ("PC Pin Horizontal") has a **VERTICAL shaft**! For a **HORIZONTAL shaft parallel to PCB** (`7.0 mm` centerline above PCB), you MUST order **`PEC11R-1xxx`** (e.g., **`PEC11R-1215F-S0024`**). Also `Panasonic EVQWGD001` is **DISCONTINUED/OBSOLETE**. | Lock **`Bourns PEC11R-1215F-S0024`** (`Z_shaft = 8.90 + 7.00 = 15.90 mm`, `Ø14.0 × 5.5 mm` knurled brass dial spans `Z = 8.90..22.90 mm`, `+2.20 mm` clear of Diffuser Rim!). |
| **7** | **MEDIUM (Pad Stack Height)** | **`OwO Pad` XDA Keycap + `Kailh` + `SK6812MINI-E`** | **(A)** `Kailh CPG151101S11` protrudes **`1.85 mm`** below Pad PCB (`Z = 6.80 → 4.95 mm`), clearing brass pocket floor (`Z = 3.70 mm`) by **`+1.25 mm`** (PASS).<br>**(B)** Reverse-mount `SK6812MINI-E` (`1.78 mm` total = `0.58 mm` solder side + `1.20 mm` drop-through) sits **`0.40 mm` RECESSED** inside a `1.60 mm` PCB — **zero opposite-face protrusion!**<br>**(C)** Standard Cherry MX plate top (`Z = 13.40`) + seated XDA 1U cap (`15.2–15.6 mm` above plate) reaches **`Z = 28.6–29.0 mm`** (`+0.4–0.8 mm` above `28.2 mm` cited in `ADR-0010`). | Use exact `15.60 mm` above-plate XDA height (`Z_top = 29.0 mm`) in Blender 1:1 model and widen Pad key well slightly from `58.5 × 19.0 mm` → `59.0 × 19.6 mm` for `0.70 mm` per-side clearance around `18.2 mm` keycap skirts. |
| **8** | **MEDIUM (USB-C & Antenna)** | **`GCT USB4105-GF-A`** & **`ESP32-S3-WROOM-1`** | **(A)** `USB4105-GF-A` inner USB-IF opening is `8.34 × 2.56 mm`, outer shell `8.94 × 7.35 × 3.16–3.31 mm`, true centerline **`1.58–1.63 mm` (nom `1.60 mm`)** above PCB top, stake length `S = 0.95 mm` (**zero underside protrusion** on `1.60 mm` PCB).<br>**(B)** `ESP32-S3-WROOM-1` official antenna keepout zone is **`7.5 mm`** (shield `18.0 × 18.0 mm`), not `6.5–7.0 mm` — matches our `7.5 mm` U-notch & `9.5 mm` copper keepout. | Keep `Z_USBC = Z_PCB_TOP + 1.60 mm` (`10.50 mm` Term / `10.00 mm` Pad) and keep `ESP32` zero-copper keepout `≥ 7.5 mm` (`9.5 mm` locked). |

---

## 1. Display & FPC Interface

| Component | Exact MPN | Overall `L × W × H` (`mm`) | Key Sub-Dimensions & Offsets (`mm`) | Primary Source |
|---|---|---|---|---|
| **2.41" Bare AMOLED Panel** | `BOE B024JMV-N50-6DP0` *(dist: `GDOJ024C45`, `DMKTO0240R4CA`, `DMA024QZHXNT0-1A`)* | **`51.56 × 38.72 × 0.90`** *(±0.10 T, landscape)* | Active area: **`48.96 × 36.72`** (`311 PPI`). Margins: `~1.00` top/bot/left, `~1.60` COG/FPC chin. FPC tail: `~18.0 W × ~22.0 L` (`0.30` stiffener, min bend `R ≥ 0.60`, target `R ≥ 1.50`). Optional cover glass `0.55` + `3M VHB` `0.25` + `Poron` backing `0.45`. | BOE / DisplayModule / Good Display / Densitron |
| **45-Pin Display ZIF** | `Hirose FH35C-45S-0.3SHW(50)` | **`15.10 × 4.20 × 0.90`** *(closed; `3.35` D open)* | `0.30` staggered pitch (`0.60` intra-row); seated nominal height `0.88–0.90` (back-flip actuator stays low-profile); pad span `13.80 × 3.60`; keep `4.0` front/rear tweezer clearance. | Hirose `FH35C` Datasheet |

---

## 2. Terminal Motherboard Silicon, Connectors & Optional Audio (`70.0 × 48.0 × 1.60 mm`, `Z = 7.30–8.90 mm`)

| Component | Exact MPN | Package | Overall `L × W × H` (`mm`) | Critical Mechanical / Clearance Notes | Primary Source |
|---|---|---|---|---|---|
| **MCU Module** | `ESP32-S3-WROOM-1-N16R8` | SMD Module | **`25.50 × 18.00 × 3.10`** *(±0.15)* | Shield box `18.0 × 18.0`; PCB antenna zone **`7.50 × 18.00`**; `1.27` pitch; `3.9 × 3.9` 9-pad GND matrix. Top `Z = 12.00 mm`. | Espressif Datasheet |
| **4-Port USB Hub** | `USB2514B-AEZC` | `SQFN-36` (`M2`) | **`6.00 × 6.00 × 0.90`** *(0.80–1.00)* | `0.50` pitch; `3.70 × 3.70` EPAD. Active commercial MPN (alt `USB2514BI-AEZG`). | Microchip Datasheet |
| **USB-UART Bridge (Rec.)** | `CP2102N-A02-GQFN24R` | `QFN-24` | **`4.00 × 4.00 × 0.75`** *(0.70–0.80)* | `0.50` pitch; `2.60 × 2.60` EPAD. Compact T&R variant (saves 36% area). | Silicon Labs Datasheet |
| **USB-UART Bridge (Alt)** | `CP2102N-A02-GQFN28R` | `QFN-28` | **`5.00 × 5.00 × 0.75`** *(max 0.80)* | `0.50` pitch; `3.35 × 3.35` EPAD. Reserve `5.8 × 5.8` courtyard if locked. | Silicon Labs Datasheet |
| **AMOLED Bipolar PMIC** | `LM27762DSSR` | `WSON-12` (`DSS`) | **`3.00 × 2.00 × 0.75`** *(max 0.80)* | `0.50` pitch; `1.60 × 1.50` EPAD. | TI `LM27762` Datasheet |
| **3.3V Sync Buck** | `TPS562201DDCR` | `SOT-23-6` (`DDC`) | **`2.90 × 1.60 × 1.00`** *(2.80 span, max 1.10)* | `0.95` pitch. Alt `TPS562208DDCR` identical package. | TI `TPS562201` Datasheet |
| **Power Inductor** | `TDK SPM4020T-3R3M-LR` | Shielded SMD | **`4.40 × 4.10 × 2.00`** *(±0.20 XY)* | Top `Z = 10.90 mm`. Keep `≥ 15 mm` from front N52 magnets. | TDK `SPM4020-LR` Spec |
| **3.3V LDO (Shared)** | `TPS7A2033PDBVR` | `SOT-23-5` (`DBV`) | **`2.90 × 1.60 × 1.15`** *(2.80 span, max 1.45)* | `0.95` pitch; JEDEC `MO-178`. | TI `TPS7A20` Datasheet |
| **5V Load Switch** | `TPS2553DBVR` / `TPS2552DBVR` | `SOT-23-6` (`DBV`) | **`2.90 × 1.60 × 1.15`** *(2.80 span, max 1.45)* | `0.95` pitch. `2553` = Active-High `EN`; `2552` = Active-Low `EN#`. | TI `TPS2552/53` Datasheet |
| **RGB Level Shifter (Shared)** | `SN74LV1T34DBVR` | `SOT-23-5` (`DBV`) | **`2.90 × 1.60 × 1.15`** *(2.80 span, max 1.45)* | `0.95` pitch. | TI `SN74LV1T34` Datasheet |
| **Hall Dock Sensor** | `DRV5032AJDBZR` | `SOT-23-3` (`DBZ`) | **`2.90 × 1.30 × 1.00`** *(2.50 span, max 1.12)* | `0.95` pitch; senses `B_z` perpendicular to PCB. Place at `X = +28.0, Y = 3.5 mm`. | TI `SLIS162` Datasheet |
| **USB ESD Array (Shared)** | `USBLC6-2SC6` | `SOT-23-6L` | **`2.90 × 1.60 × 1.10`** *(2.80 span, max 1.45)* | `0.95` pitch; straight-through diff routing. | ST Datasheet |
| **NPN Transistor** | `MMBT3904LT1G` | `SOT-23-3` (`Case 318`) | **`2.90 × 1.30 × 1.00`** *(2.50 span, max 1.12)* | `0.95` pitch. | onsemi Datasheet |
| **USB-C Receptacle (Shared)** | **`GCT USB4105-GF-A`** | 16-pin Top-Mt SMT+PiH | **`8.94 × 7.35 × 3.16–3.31`** | **Centerline above PCB: `1.60 mm` (`1.58–1.63`)**; inner opening `8.34 × 2.56`; stake `S = 0.95 mm` (**`0.00 mm` underside protrusion** on `1.6 mm` PCB); typ plug overmold `12.5 × 7.0 mm`; CNC cutout `9.60 × 3.80 mm`. | GCT Drawing & USB-IF |
| **Crystals (Shared pkg)** | `ABM8-24.000MHZ-B2-T` / `12.000MHZ` | `SMD-3225` | **`3.20 × 2.50 × 0.80`** | 4-pad ceramic, `18 pF CL` unified across Terminal & Pad. | Abracon `ABM8` Datasheet |
| **Addressable RGB (Shared)** | **`Opsco SK6812MINI-E`** | Reverse-Mt `3228` | **`3.20 × 2.80 × 1.78`** *(5.88 lead span)* | `0.58` above solder face + **`1.20` drop-through** into **`3.40 × 3.00 mm`** (`R0.5`) PCB cutout → **`0.40 mm` recessed** inside `1.60 mm` PCB (**zero opposite-side protrusion!**). | Opsco Datasheet Rev 02 |
| **Optional Class-D Amp** | `MAX98357AETE+` | `TQFN-16` | **`3.00 × 3.00 × 0.75`** | `0.50` pitch; `1.70 × 1.70` EPAD. | Analog Devices Datasheet |
| **Optional Speaker Header (Vert)** | `JST BM02B-GHS-TBT` + `GHR-02V-S` | `1.25 mm` Top-Entry | **`5.75 × 4.25 × 4.05`** *(`7.30` mated!)* | **WATCH OUT:** `7.30 mm` mated + `~2.5 mm` wire bend (`Z = 18.7 mm`) hits rear speaker (`Z_bot = 14.5 mm`) unless placed forward (`Y < 30 mm`). | JST `GH` Datasheet |
| **Optional Speaker Header (R/A)** | **`JST SM02B-GHS-TB`** + `GHR-02V-S` | `1.25 mm` Side-Entry | **`5.75 × 4.50 × 4.25`** *(`7.30` D mated, **`4.25` H mated**)* | **Recommended under/near speaker:** Mated top `Z = 13.15 mm` (`+1.35 mm` below `Z_bot = 14.50 mm`). | JST `GH` Datasheet |

---

## 3. Magnetic Pogo Dock & Fasteners

| Component | Exact MPN | Dimensions (`mm`) | Centerline / Stroke / Protrusion (`mm`) | Primary Source |
|---|---|---|---|---|
| **Terminal 4-Pin R/A Pogo** | **`Mill-Max 829-22-004-20-001101`** *(Pin `0929`)* | Insulator: **`10.16 W × 4.191 H`** (`0.165"`); Reach: **`8.636`** (`0.340"`) uncomp. | **Centerline above PCB: `2.540 mm` (`0.100"`)**; pitch `2.540`; mid-stroke `0.699` (`7.938` reach, `60 gf`/pin = `2.35 N` total); max stroke `1.397` (`7.239` reach); plunger `Ø1.07`; **TH tail `~3.05 mm` → protrudes `~1.45 mm` below `1.6 mm` PCB** (relieve brass ballast!). | Mill-Max `829` Datasheet |
| **Pad 4-Pin R/A Target** | **`Mill-Max 399-10-104-10-008000`** *(Pin `1940` — **NOT `-009000`!**)* | Insulator: **`10.16 W × 2.54 D × 2.794 H`** (`0.110"`) | **Centerline above PCB: `2.540 mm` (`0.100"`)**; pitch `2.540`; flat gold target face **`Ø1.829 mm` (`0.072"`)**; **TH tail `3.200 mm` (`0.126"`) → protrudes `1.60 mm` below `1.6 mm` PCB** (`Z = 5.20 mm` vs brass floor `3.70 mm` = `+1.50 mm` clear). | Mill-Max `399` Datasheet |
| **Dock Magnets (×4)** | Metric `Ø8.0 × 3.0 mm` N52 | **`Ø8.00 × 3.00`** *(±0.05)* | Placed at `X = ±16.50, Z = 14.80 mm` in `8.16 × 3.12 mm` captive U-channel behind `0.50 mm` solid Al skin. | Metric N52 Spec |
| **Hall Trigger Magnet (×1)** | Metric `Ø4.0 × 2.0 mm` N52 | **`Ø4.00 × 2.00`** *(±0.05)* | Pad rear-right bay at `X = +28.00, Z = 12.00 mm` behind `0.50 mm` Al skin. | Metric N52 Spec |
| **Steel Flux Keeper (×2)** | `1018` Steel + Ni L-Bracket | **`46.00 W × 9.20 H × 1.00 T`** + `4.50` bottom flange | Central `14.0 × 6.2 mm` pogo notch; `2× Ø2.20` vertical screw holes at `X = ±21.5 mm`. | `mfg-prep/01` |
| **Terminal Base Screws (×4)** | `M2.5 × 8` **ISO 14581** Torx `T8` Flat | `Ø2.50 × 8.00` | Head `dk = 4.40–4.70` (theor. `5.50`), head height **`k = 1.50 max`**, `90°` CSK. | ISO 14581 |
| **Pad Base Screws (×4)** | `M2.0 × 6` **ISO 14581** Torx `T6` Flat | `Ø2.00 × 6.00` | Head `dk = 3.50–3.80` (theor. `4.40`), head height **`k = 1.20 max`**, `90°` CSK. | ISO 14581 |
| **Keeper Screws (×4)** | `M2.0 × 4` **ISO 14580** Torx `T6` Cheese | `Ø2.00 × 4.00` | Head `dk = 3.62–3.80`, head height **`k = 1.41–1.55`**. | ISO 14580 |

---

## 4. OwO Pad Components (`72.0 × 34.5 × 1.60 mm`, `Z = 6.80–8.40 mm`)

| Component | Exact MPN | Package | Overall `L × W × H` (`mm`) | Critical Mechanical / Stack Notes | Primary Source |
|---|---|---|---|---|---|
| **MCU** | `Raspberry Pi RP2040` (`SC0914(7)`) | `QFN-56` | **`7.00 × 7.00 × 0.85`** *(max 0.90)* | `0.40` pitch; `3.10 × 3.10` EPAD. Rear bay `Y_pcb = 28.0 mm`. | Raspberry Pi Datasheet |
| **QSPI Flash** | `GigaDevice GD25Q16ESIGR` | `SOP-8` (208-mil) | **`5.28 × 5.28 × 2.00–2.16`** *(7.90 lead span)* | Tallest Pad IC (`Z = 10.56 mm`); drop-in compatible w/ `W25Q128JVSIQ`. | GigaDevice Datasheet |
| **Priority Power Mux** | `TI TPS2116DRLR` | `SOT-583` (`DRL`) | **`2.10 × 1.60 × 0.60 max`** | `0.50` pitch; **NO exposed thermal pad!** | TI `TPS2116` Datasheet |
| **USB 2.0 Data Mux** | `TI TS3USB221ARSER` | `UQFN-10` (`RSE`) | **`2.00 × 1.50 × 0.55`** *(max 0.60)* | `0.40` pitch; no EPAD. | TI `TS3USB221A` Datasheet |
| **MX Hot-Swap Socket (×3)** | **`Kailh CPG151101S11`** | SMD Bottom-Mt | **`9.55 × 4.65 × 1.85`** *(14.95 pad span; 1.80 nom)* | Protrudes **`1.85 mm` below PCB bottom** (`Z = 6.80 → 4.95 mm`), leaving **`+1.25 mm`** above brass pocket floor (`Z = 3.70 mm`). Pins at `(-3.81, +2.54)` & `(+2.54, +5.08)` mm from switch center. | Kailh `KH-PS1607-10` |
| **MX Switch (×3)** | `TTC Silent Bluish White V2` | 5-Pin MX | **`15.60 × 15.60`** housing; `14.00 × 14.00` plate cut | `19.05` pitch (`Y_keys = -22.50`); `1.50` FR-4 plate at `Z = 11.90..13.40` (`5.00` plate-top-to-PCB-top); housing top `Z = 20.00` (`+6.60` above plate); stem tip `Z = 23.60` (`+10.20` above plate); pins `3.30` below PCB top (`1.70` below PCB bot, inside Kailh socket); `3.50` travel. | Cherry MX / TTC Spec |
| **1U Keycap (×3)** | Matte-Black XDA PBT 1U | XDA Uniform | **`18.20 × 18.20` base**, `13.50 × 13.50` top, **`9.10` H** | Seated top **`15.60 mm` above plate top** (`Z = 29.0 mm`, vs `28.2 mm` in `ADR-0010`); skirt at `Z = 19.9 mm` (`16.4 mm` bottom-out). | XDA Profile Spec |

---

## 5. Rear-Firing Factory-Sealed Speaker Candidates (All 3 Audited)

| Candidate & Target Shell | Exact MPN | Body `L × W × T` (`mm`) | Installed Depth w/ Gasket (`mm`) | Mounting Tabs / Ears | Acoustic Port & Wire Exit | Verified Fit Margin in Target Shell |
|---|---|---|---|---|---|---|
| **1. `S1` Unchanged** (`78×58×47`) | **`PUI Audio ASE06008MR-LW150-R`** (`500–550 Hz`, `8 Ω`, `3 W`) | **`60.0 × 30.0 × 10.3`** *(±0.5 ABS tol)* | **`11.3`** *(+1.0 Poron gasket)* | **NONE** (clean ABS block; no factory gasket) | Front/top-face centered acoustic opening; `150 mm` `26 AWG` leads exit end wall. | Fits `@ Z=13.5..43.5`: `+6.5` X/side, `+2.75` slope norm., **`+1.0` ceiling (tight vs ±0.5 tol!)**, `+1.1` USB-C. |
| **2. `S1-Rear64`** (`78×64×47`, `+6 mm D`) | **`Same Sky CES-702817-34L200-67`** (`380 Hz`, `4 Ω`, `3 W`, IP67) | **`70.0 × 28.0 × 17.0` body / `19.0` max depth** | **`20.0`** *(19.0 + 1.0 custom gasket)* | **NONE** (clean rectangular ABS+PC; IP67 front face, no factory foam gasket) | IP67 front radiating face; `200 mm` `30 AWG` leads exit rear/side wall. | Fits `@ Z=14.5..42.5` (`Y_rear_in = 61.5`): `+1.50` X/side, `+2.00` ceiling, `+2.10` USB-C, **`+3.52` horiz (`+2.02` norm.) slope!** |
| **3. `S1-Rear67`** (`78×67×50`, `+9 D / +3 H`) | **`Same Sky CES-693118-34L200`** (`300 Hz`, `4 Ω`, `3 W`) | **`69.6 × 31.0 × 17.9`** | **`18.9`** *(17.9 + 1.0 gasket)* | **YES — Integrated flanged mounting screw holes + factory adhesive** *(verify exact ear geometry via Same Sky `.STEP`!)* | Front radiating aperture; `200 mm` `30 AWG` leads exit rear/side wall. | Fits `@ Z=14.5..45.5`: `+1.70` X/side, `+2.00` ceiling, `+2.10` USB-C, `+2.00` slope norm. |

---

## 6. Optional Tactile Easter Eggs (User Addendum — Verified Tier-1 Parts)

### A. Right-Flank Knurled Brass Rotary Encoder + Push Switch (`OwO Terminal S1` Main PCB)
- **Selected Tier-1 MPN:** **`Bourns PEC11R-1215F-S0024`** *(DigiKey/Mouser heavily stocked; replaces obsolete/discontinued `Panasonic EVQWGD001`)*
  - **CRITICAL ORIENTATION CHECK:** Terminal code **`1`** (`PEC11R-1...`) = **horizontal shaft parallel to PCB** with **`7.0 mm` (`7.1 ± 0.3 mm`) centerline above PCB**! Do **NOT** order `PEC11R-4...` (which puts the shaft vertical).
  - **Verified Body Dimensions:** `12.50 mm` (W along Y) × `12.00 mm` (D along X) × `13.40 mm` (H above PCB) · `M7 × 0.75` bushing (`5.0 mm` long) · `Ø6.0 mm` metal flatted D-shaft (`15.0 mm` length from mounting face, trim or seat custom knob deep) · `24` detents / `24 PPR` · SPST push switch (`0.5 mm` travel).
  - **1:1 S1 Integration Envelope:** Mounted directly on the horizontal Terminal PCB (`Z_top = 8.90 mm`) at `+X` right edge (`Y_world = 20.0–26.0 mm`, completely forward of any rear speaker):
    - Shaft centerline = **`Z = 15.90 mm`** (`8.90 + 7.00`).
    - Encoder body top = **`Z = 22.30 mm`** (`+7.6 mm` clear below the `35.0°` inner slope at `Y = 20 mm`!).
    - Custom CNC knurled `C36000` satin-brass dial: **`Ø14.0 mm × 5.5 mm`** thick (`Z = 8.90..22.90 mm`, clearing the `Z = 6.70 mm` Diffuser Rim seam by **`+2.20 mm`**), protruding `3.5 mm` proud of the `+X` right flank (`X = +39.0 → +42.5 mm`).

### B. 3× Tamagotchi Micro Status Tally LEDs + Press-Fit Light Pipes
- **Upward-Facing Micro RGB Emitters (×3 on Terminal PCB):** **`Worldsemi WS2812B-2020`** (`2.00 × 2.00 × 0.84 mm` on `3.50 mm` pitch, `Z = 8.90..9.74 mm`) — OR reuse upward-facing `SK6812MINI-E` — chained directly onto the existing `ESP32-S3` 5V RMT RGB data line (**zero extra GPIOs**).
- **Press-Fit Rigid Light Pipes (×3):**
  - **COTS Tier-1 Option:** **`Bivar PLPC2-250`** (`6.35 mm` L; also `PLPC2-100` `2.5 mm` / `PLPC2-5MM` `5.0 mm`, DigiKey/Mouser stocked) — flush round lens **`Ø2.30 mm`**, barrel `Ø2.00 mm`, press-fit into `Ø1.98 mm` (`0.078"`) CNC hole with `0.20 mm × 60°` countersink.
  - **Ultra-Micro Aesthetic Option:** 3× **`Ø1.50 mm`** (or `Ø1.20 mm`) frosted PMMA optical rods press-fit into `Ø1.48 mm` CNC holes on `3.50 mm` pitch with black silicone light-baffle sleeves preventing cross-talk between adjacent tally pips.
