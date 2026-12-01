# `OwO Terminal S1` (`78.0 × 58.0 × 47.0 mm`) — Factory-Sealed Pre-Enclosed Micro-Speaker Research

**Status:** Complete — Engineering Feasibility & Sourcing Report (Feeds `ADR-0010` Review / Optional `S1` Audio Evaluation)  
**Target:** Evaluate whether an off-the-shelf, factory-sealed, Tier-1 stocked pre-enclosed micro-speaker module can drop into `OwO Terminal S1`'s upper-rear void with **zero increase to `78.0 × 58.0 × 47.0 mm`**, **zero DIY bulkhead/O-ring/polyfill sealing**, and **warm, non-tinny MacBook/Steam-Deck-caliber Foley**.

---

## Executive Verdict (`RULE-012` Honest Engineering Pushback)

> **Bottom line: Physics and Tier-1 catalog reality prevent achieving ALL FOUR goals simultaneously inside an unchanged `78.0 × 58.0 × 47.0 mm` `S1` shell.**
>
> 1. **Geometry constraint (`35.0°` trapezoid, not a `72 × 28 × 29 mm` rectangle):** Although `S1`'s upper-rear void above the `70 × 48 mm` motherboard (`Z = 14.5..44.5 mm`) totals `~78.9 cm³` (`~55 cm³` behind `Y ≥ 18 mm`), the `35.0°` inner AMOLED backing wall cuts diagonally to `Y = 40.8 mm` at the ceiling (`Z = 44.5 mm`), leaving only **`14.7 mm`** of horizontal depth at the top (`17.5 mm` at `Z = 42.5 mm`). With `≥ 2.0 mm` margin on all axes (+ `1.0 mm` rear gasket), the largest upright rear-firing rectangular box is **`69.0 × 18.8 × 24.0 mm`** (`31.1 cm³`) or **`69.0 × 13.0 × 28.0 mm`** (`25.2 cm³`).
> 2. **Acoustic physics & Tier-1 catalog wall:** Every Tier-1 DigiKey/Mouser pre-enclosed speaker small enough to clear `S1` with `≥ 2.0 mm` on all axes (`Same Sky CES-271911-158PM`, `PUI ASE03008MR-LW150-R`, `Same Sky CES-302611-158PM-67`) has **`F0 = 750–900 Hz`** — thin and tinny (alarm/chime timbre). Conversely, the only off-the-shelf passive-radiator pre-enclosed modules delivering true `<150 Hz` MacBook/Steam-Deck warmth (`Tang Band T1-1925S` `85×29×14.1 mm`, `T1-2025SC` `Ø42×37 mm`) are **physically impossible** inside `78 × 58 × 47 mm` (`+12 mm` too wide or `+12 mm` too tall) and single-sourced at Parts Express (`$26–$30`).

### Three Actionable Engineering Paths

| Path | Outer Envelope (`W×D×H`) | Recommended MPN | Exact Size (`mm`) | `F0` / Impedance | Honest Foley Verdict | BOM Delta *(Qty 10–25 / 100)* |
|---|---|---|---|---|---|---:|
| **Path A — Keep Locked `ADR-0010` Speakerless** *(Recommended if warm Foley is mandatory & size is locked)* | **`78.0 × 58.0 × 47.0`** *(0 change)* | None (host PC/Mac audio) | — | — | Zero tinny compromise; `9.5/10` CNC, `~6–8 min` build | **`$0.00`** (`$103.67` / `$79.60`) |
| **Path B — #1 Zero-Bulk Drop-In (`S1` Unchanged)** | **`78.0 × 58.0 × 47.0`** *(0 change)* | **`PUI Audio ASE06008MR-LW150-R`** *(DK `668-1434-ND`, Mouser `665-ASE06008MRLW150R`)* | `60.0 × 30.0 × 10.3` *(tight `1.0–1.5 mm` Z margin)* | `500–550 Hz` (`400 Hz–20 kHz`), `8 Ω`, `3 W` | **Crisp UI clicks, soft chimes & notification pips** (`≫` piezo), **NOT** warm bassy Foley | **`+$9.50` / `+$6.70`** (`$113.17` / `$86.30`) |
| **Path B2 — Strict `≥2 mm` Margin Backup (`S1` Unchanged)** | **`78.0 × 58.0 × 47.0`** *(0 change)* | **`Same Sky CES-271911-158PM`** *(DK & Mouser stocked)* | `27.1 × 19.2 × 12.95` *(huge `≥3.6 mm` all-axis margin)* | `750 Hz` (`750 Hz–5 kHz`), `8 Ω`, `1.5 W` | **Chime/click alert only** — noticeably thin/tinny below `700 Hz` | **`+$8.50` / `+$5.90`** (`$112.17` / `$85.50`) |
| **Path C — True Warm Tier-1 Pre-Enclosed (`S1-Audio` Variant)** | `78.0 × 67.0 × 50.0` *(`+9 mm D / +3 mm H`)* | **`Same Sky CES-693118-34L200`** *(Mouser `179-CES69311834L200`, 718 in stock)* | `69.6 × 31.0 × 17.9` *(requires `+9 mm D / +3 mm H`)* | **`300 Hz`**, `4 Ω`, `3 W` (PU + Paper cone) | **Genuine warm, non-tinny desktop UI/voice/Foley** (full octave lower than Path B) | **`+$8.62` / `+$6.00`** (`$112.29` / `$85.60`) |

---

## 1. Exact Available Geometry Envelope inside `OwO Terminal S1` (`78.0 × 58.0 × 47.0 mm`)

Derived directly from locked `ADR-0010` datums (`docs/adr/0010-speakerless-s1-pure-02-slim-wedge.md`) and the verified CNC cavity coordinates in `hardware/blowout/s01-final/build_blowout.py` (`L84–L113`, `L1478–L1556`):

### 1.1 Internal Cavity Coordinate Bounds (Conservative `2.5 mm` Walls)

- **Outer shell (`X × Y × Z`):** `78.0 × 58.0 × 47.0 mm` (`X ∈ [-39.0, +39.0]`, `Y ∈ [0.0, 58.0]`, `Z ∈ [0.0, 47.0]`).
- **Interior width (`X`):** `73.0 mm` (`X ∈ [-36.5, +36.5] mm`; `73.2 mm` in `build_blowout.py` with `2.4 mm` flanks and `1.25 mm` solid behind the `6×` external `1.15 mm` CNC flank ribs — ribs do not protrude inward). With `≥ 2.0 mm` side clearance → **`W_max = 69.0 mm`**.
- **Interior rear wall (`Y_rear_in`):** **`Y = 55.5 mm`** (`58.0 − 2.5 mm`). A rear-firing speaker bonded via a `1.0 mm` compressed Poron/EPDM acoustic gasket places its front face at `Y = 54.5 mm`.
- **Interior ceiling (`Z_top_in`):** **`Z = 44.5 mm`** (`47.0 − 2.5 mm`). With `≥ 2.0 mm` ceiling margin → **`Z_max = 42.5 mm`**.
- **Safe floor above motherboard & USB-C (`Z_bot`):**
  - `70.0 × 48.0 × 1.6 mm` Single Motherboard sits at `Z = 7.3..8.9 mm`.
  - Tallest SMT (`ESP32-S3-WROOM-1-N16R8`, `3.1 mm` shield) reaches `Z = 12.0 mm`.
  - `2×` rear `GCT USB4105` USB-C receptacles centered at `X = ±14.0 mm, Z = 10.5 mm` reach `Z = 12.13 mm` (housing top) and `Z = 12.40 mm` (CNC rear cutout top).
  - Conservative safe floor (`≥ 2.1 mm` above USB-C cutout, `≥ 2.5 mm` above `ESP32-S3`): **`Z_bot = 14.5 mm`** (total vertical bay height **`30.0 mm`**, `Z = 14.5..44.5 mm`).
- **Front diagonal boundary — Inner `35.0°` AMOLED backing wall:**
  - Outer ramp: `Z_outer(Y) = 20.0 + Y · tan(35.0°)` from `(Y = 0, Z = 20.0)` to `(Y = 38.56, Z = 47.0)`.
  - Cover glass (`0.50 mm`) + VHB (`0.30 mm`) + bare BOE AMOLED (`0.90 mm`) + solid CNC aluminum pocket backing (`~1.65 mm`) = **`3.35 mm` normal stack** (matching `build_blowout.py` `yz_cavity` segment from `(2.4, 17.6)` to `(40.36, 44.5)`):
  $$Y_{\text{slope,inner}}(Z) = \frac{Z - 20.0 + 3.35 / \cos(35.0^\circ)}{\tan(35.0^\circ)} = \frac{Z - 15.91}{0.7002}$$

### 1.2 Cross-Sectional Depth vs. Height Table (`Z_bot = 14.5 mm`, `Y_rear_in = 55.5 mm`)

| Speaker Height `H` (`mm`) | `Z` Span (`mm`) | `Z` Ceiling Margin (`mm`) | Inner Slope `Y_slope(Z_top)` (`mm`) | Gross Depth `D_gross` (`mm`) | Usable `D_max` *(1 mm rear gasket + 2 mm normal slope margin)* | Max Rear-Firing Box `W × D × H` (`mm`, `cm³`) |
|---:|---|---:|---:|---:|---:|---|
| `14.0` | `14.5 .. 28.5` | `+16.0` | `17.98` | `37.52` | **`33.03`** | `69.0 × 33.0 × 14.0` (`31.9 cm³`) |
| `16.0` | `14.5 .. 30.5` | `+14.0` | `20.84` | `34.66` | **`30.18`** | `69.0 × 30.2 × 16.0` (`33.3 cm³`) |
| `18.0` | `14.5 .. 32.5` | `+12.0` | `23.69` | `31.81` | **`27.32`** | `69.0 × 27.3 × 18.0` (`33.9 cm³`) *(peak vol.)* |
| `20.0` | `14.5 .. 34.5` | `+10.0` | `26.55` | `28.95` | **`24.46`** | `69.0 × 24.5 × 20.0` (`33.8 cm³`) |
| `22.0` | `14.5 .. 36.5` | `+8.0` | `29.41` | `26.09` | **`21.61`** | `69.0 × 21.6 × 22.0` (`32.8 cm³`) |
| `24.0` | `14.5 .. 38.5` | `+6.0` | `32.26` | `23.24` | **`18.75`** | `69.0 × 18.8 × 24.0` (`31.1 cm³`) |
| `26.0` | `14.5 .. 40.5` | `+4.0` | `35.12` | `20.38` | **`15.90`** | `69.0 × 15.9 × 26.0` (`28.5 cm³`) |
| `28.0` | `14.5 .. 42.5` | `+2.0` | `37.98` | `17.52` | **`13.04`** | `69.0 × 13.0 × 28.0` (`25.2 cm³`) |
| `30.0` | `14.5 .. 44.5` | `0.0` | `40.83` | `14.67` | **`10.18`** | `69.0 × 10.2 × 30.0` (`21.1 cm³`) |

**Key Mechanical Takeaways:**
- Total unoccupied trapezoidal cavity above `Z = 14.5 mm` is **`78.9 cm³`**, so visually it looks spacious — **but a rectangular rear-firing speaker's top-front corner hits the `35.0°` AMOLED backing wall far earlier than a naive bounding box assumes.**
- **Every `30–33 mm` tall × `15–19 mm` deep bar speaker (`CES-693118`, `CES-702817`, `CES-703315`, `CES-603318`) collides with the `35.0°` inner slope or top ceiling** when mounted upright rear-firing inside `78 × 58 × 47 mm`.
- **Flat or `35°`-tilted mounts do not rescue `70 × 31 × 18 mm` bar speakers either:** laid flat (`69.6 W × 31.0 D × 17.9 H`), `CES-693118` still touches the slope (`−0.05 mm`) and fires up into the solid aluminum top crown rather than out the rear wall; tilted `35°` parallel to the AMOLED backing, the distance from the inner slope to the rear-top corner `(55.5, 44.5)` is only **`8.41 mm`**, making a `17.9 mm` thick tilted box geometrically impossible.

---

## 2. Verified Factory-Sealed Pre-Enclosed Micro-Speaker Comparison

All SPL values are normalized to **`1 W / 1 m`** (`SPL_1W1m = SPL_spec − 10·log10(P_test) + 20·log10(d_test / 1.0)`) for honest apples-to-apples comparison.

| Candidate & Verified MPN | Dimensions `W×H×D` (`mm`) | Passive Rad. | Imp. (`Ω`) | `F0` / Usable (`Hz`) | SPL (`1W/1m` norm.) | Rated / Max (`W`) | Distributor Stock & Qty 10–25 Price | Mounting & Termination | Fits `S1` (`78×58×47`)? |
|---|---|---|---:|---|---:|---:|---|---|---|
| **1. PUI Audio `ASE06008MR-LW150-R`** | **`60.0 × 30.0 × 10.3`** | No *(ABS sealed)* | `8` | **`500–550 Hz`** *(400–20k)* | **`77.0 dBA`** *(83 dBA @ 1W/0.5m)* | `3.0 / 4.0` | **DK `668-1434-ND` (263)** & **Mouser `665-ASE06008MRLW150R` (864)**; `~$4.80–$5.50` (`$7.10–$7.35` @ 1) | Pocket/VHB + `1.0 mm` rear Poron gasket; `150 mm` 26 AWG leads *(crimp JST-GH)* | **YES (Tight Z)** — `@ Z=13.5..43.5`: `+6.5` X, `+2.75` slope norm., `+1.0` top, `+1.1` USB-C |
| **2. Same Sky `CES-693118-34L200`** | `69.6 × 31.0 × 17.9` | No *(ABS+PC tuned box)* | **`4`** | **`300 Hz`** *(300–13k)* | **`77.0 dB`** *(83 dB @ 1W/0.5m)* | `3.0 / 4.0` | **Mouser `179-CES69311834L200` (718)**; **`$4.01` @ 10 / `$3.63` @ 25** (`$5.18` @ 1) | Panel/gasket mount; `200 mm` leads; PU + Paper/PET cone | **NO** — `−1.0 mm` Z ceiling, `−5.66 mm` horiz (`−3.25 mm` norm.) slope collision *(needs `78×67×50`)* |
| **3. Same Sky `CES-702817-34L200-67`** | `70.0 × 28.0 × 19.0` *(17 mm body)* | No *(ABS+PC, IP67)* | **`4`** | `380 Hz` *(380–14k)* | `75.0 dB` *(81 dB @ 1W/0.5m)* | `3.0 / 5.0` | **Mouser `179-CE70281734L20067` (718)**; `~$4.10` (`$5.21` @ 1) | Panel/gasket mount; `200 mm` leads; IP67 front | **NO** — `−2.47 mm` horiz (`−1.42 mm` norm.) slope collision @ `Z=14.5..42.5` (`+1.5 mm` X) |
| **4. Same Sky `CES-403015-24PM-67`** | `40.0 × 30.0 × 15.0` | No *(ABS, IP67)* | **`4`** | `1,000 Hz` *(200–20k)* | `85.0 dBA` *(108 dBA @ 2W/0.1m)* | `2.0 / 3.0` | **DK `2223-CES-403015-24PM-67-ND` (276)**; **`$6.71` @ 10 / `$6.06` @ 25** (`$8.73` @ 1) | Panel mount / gasket; leads; IP67 front | **Marginal (`+0.1 mm` slope)** @ `Z=13.5..43.5` AND `1,000 Hz` `F0` (shrill/alarm-voiced) |
| **5. Same Sky `CES-271911-158PM`** | **`27.1 × 19.2 × 12.95`** | No *(ABS sealed)* | `8` | `750 Hz` *(750–5k)* | `73.2 dB` *(95 dB @ 1.5W/0.1m)* | `1.5 / 1.7` | **DK & Mouser stocked**; `~$4.20` @ 10–25 | Factory adhesive pad + Molex `51021-0200` `1.25 mm` 2-pin plug | **YES (`≥3.6 mm` ALL axes)** — `+22.9` X, `+8.0` slope norm., `+9.3` top, `+3.6` USB-C *(but `750 Hz` tinny)* |
| **6. PUI Audio `ASE04508MR-LW150-R`** | `44.7 × 35.6 × 20.0` | No *(ABS sealed)* | `8` | `420 Hz` *(420–12k)* | `76.0 dBA` *(82 dBA @ 1W/0.5m)* | `3.0 / 5.0` | **DK `668-1433-ND` (3,639)**; **`$8.90` @ 10 / `$8.05` @ 25** | Adhesive/pocket; `150 mm` leads | **NO** — `35.6 mm` H exceeds `30.0 mm` bay by `−5.6 mm` (and collides by `−6.6 mm` even flat) |
| **7. PUI Audio `ASE02808MR-LW150-R`** | `43.2 × 31.0 × 14.8` | No *(ABS sealed)* | `8` | `550 Hz` *(450–16k)* | `76.0 dB` *(82 dB @ 1W/0.5m)* | `2.0 / 3.0` | **DK `668-1431-ND` (1,937)**; `~$6.50` (`$8.54` @ 1) | Adhesive/pocket; `150 mm` leads | **NO** — `−1.0 mm` Z ceiling & `−2.56 mm` horiz slope collision @ `Z=14.5..45.5` |
| **8. Tang Band `T1-1925S` / `T1-2025SC`** | `85.0×29.0×14.1` / `Ø42×37` | **YES** *(built-in PR)* | `8` / `4` | **`150 Hz` / `95 Hz`** | `76.0` / `78.0 dB` | `1.0` / `2.0` | Parts Express only (`$29.99` / `$26.28`); intermittent stock | Flanges / adhesive; bare leads | **NO (Impossible)** — `T1-1925S` `+12 mm` wider than cavity; `T1-2025SC` `+12 mm` taller than bay |

### Catalog Audit Notes (Verified Dead Ends)
- **PUI Audio `ASE03608MR-LW150-R` / `ASE04008MR-LW150-R`:** Do **not** exist in PUI Audio's catalog (`AS03608` / `AS04008` are bare raw chassis drivers, not enclosed). PUI's real DigiKey `ASE` enclosed line is `ASE02008` (`668-1430-ND`, `1,400 Hz`), `ASE02808` (`668-1431-ND`, `43.2×31×14.8 mm`, `550 Hz`), `ASE03008` (`668-1432-ND`, `30×25×6 mm`, `800 Hz`), `ASE04508` (`668-1433-ND`, `44.7×35.6×20 mm`, `420 Hz`), and `ASE06008` (`668-1434-ND`, `60×30×10.3 mm`, `500–550 Hz`).
- **Same Sky `CMS` vs. `CES`:** `CMS-` is Same Sky's bare raw micro-speaker series; **`CES-`** is the factory-enclosed series. All Same Sky `CES-` modules narrower than `68 mm` have `F0 ≥ 750 Hz` (`CES-603318-24PM` is `800 Hz`; `CES-302611-158PM-67` is `900 Hz`; `CES-352577` is `1,200 Hz`; `CES-434313` is `1,400 Hz`). Sub-`400 Hz` `CES-` units only begin at `70 mm` length (`CES-693118-34L200`, `CES-702817-34L200-67`, `CES-703315-28L200`) or deep cubes (`CES-5234-44-L200` `52×52×34 mm`, `345 Hz`; `CES-454525-33L200` `45×45×25 mm`, `350 Hz`).
- **Tang Band `T1-1941S`:** Does not exist. Every real `T1-` passive-radiator module (`T1-1925S`, `T1-1931S`, `T1-1828S`, `T1-1942S`, `T1-1942SB`, `T1-2025SC`) violates `S1`'s `73 mm W × 30 mm H` internal limit.
- **Knowles / Soberton / Visaton / DB Unlimited:** Knowles makes milliwatt IEM balanced armatures & MEMS mics (zero 1–3 W enclosed speakers); Visaton sells bare chassis drivers only below `70 mm`; Soberton sells raw drivers + 3D-print enclosure guides; DB Unlimited's `SW`/`Agile` enclosed micro-boxes (`SW221408-1`) sit at `F0 ≥ 1,000–1,400 Hz`.

---

## 3. Production Recommendations & Rear Micro-Perforated Grille Integration

### 3.1 Decision Hierarchy

1. **Primary Architectural Recommendation (If "Warm, Non-Tinny Foley" Is Required & `78×58×47 mm` Is Locked):** **Keep `ADR-0010` Speakerless.** Do not spend `+$9.50/unit` and add a rear grille just to ship `550–750 Hz` chime-only audio that undermines gift-grade expectations next to desktop speakers/MacBook Pro speakers.
2. **#1 Zero-Envelope-Change Drop-In (`78.0 × 58.0 × 47.0 mm`):** **`PUI Audio ASE06008MR-LW150-R`** (`60.0 × 30.0 × 10.3 mm`, `8 Ω`, `3 W`, `F0 = 500–550 Hz`, dual-stocked DigiKey + Mouser).
   - **Exact placement inside `S1`:** Centered at `X = 0` (`X ∈ [-30.0, +30.0]`, `+6.50 mm` clearance each flank), `Z = 13.5..43.5 mm` (`+1.10 mm` above rear USB-C cutouts, `+1.50 mm` above `ESP32-S3`, `+1.00 mm` below top CNC ceiling), rear-firing through a `1.0 mm` compressed die-cut Poron/EPDM perimeter gasket (`Y ∈ [44.2, 54.5] mm`, clearing the `35.0°` inner slope by **`+4.80 mm` horizontal / `+2.75 mm` normal**).
   - **Retention:** Two tiny integral CNC aluminum alignment ribs/lips on the rear inner wall + `0.3 mm` 3M VHB / `1.0 mm` Poron perimeter gasket (zero screws, zero epoxy, zero airtight enclosure sealing).
   - **Sound design guidance (critical!):** Design `OwO` audio cues strictly as **high-clarity mechanical ticks, glassy chimes, and subtle UI pips (`450 Hz – 10 kHz`)** with a **400 Hz 2nd-order Butterworth HPF** in ESP32-S3 firmware. Never play sub-350 Hz bass thumps (they only waste current and distort the Mylar diaphragm).
3. **#2 Strict `≥ 2.0 mm` All-Axis Backup (Zero-Change `S1`):** **`Same Sky CES-271911-158PM`** (`27.1 × 19.2 × 12.95 mm`, `8 Ω`, `1.5 W`, `F0 = 750 Hz`, Molex `1.25 mm` 2-pin plug, factory adhesive pad) — effortless mechanical clearance (`+3.6 mm` bottom, `+9.3 mm` top, `+8.0 mm` normal to slope, `+22.9 mm` sides), strictly for soft alert chimes/clicks (`700 Hz` HPF).
4. **#1 Non-Tinny Tier-1 Pre-Enclosed Option (Only If Willing to Grow `S1` to `78.0 × 67.0 × 50.0 mm`):** **`Same Sky CES-693118-34L200`** (`69.6 × 31.0 × 17.9 mm`, `4 Ω`, `3 W`, **`F0 = 300 Hz`**, PU + Paper cone, Mouser `179-CES69311834L200` 718 in stock, `$3.63–$4.01`). Adding `+9.0 mm` depth and `+3.0 mm` height preserves `S1`'s `35.0°` ramp, `78 mm` width, `20 mm` front dock wall, and coplanar plinth while giving **`+2.1 mm` USB-C, `+2.0 mm` ceiling, and `+2.0 mm` normal slope margins** (and `1.7 mm`/side X) — unlocking a full octave deeper, genuinely warm desktop Foley voice.

### 3.2 Sleek Rear CNC Micro-Perforated Dot Grille (Top Crown & `35.0°` Ramp 100% Untouched)

- **Location on rear wall (`Y = +58.0 mm`):** Strictly centered above the `2×` rear USB-C ports (`X = ±14.0 mm, Z = 10.5 mm`): grille zone **`X ∈ [-24.0, +24.0] mm`, `Z ∈ [18.5, 38.5] mm`** (`48 × 20 mm` minimalist dot matrix aligned visually over the two USB-C ports, leaving `+6.1 mm` solid aluminum bridge above the USB-C cutouts and `+8.5 mm` solid top margin).
- **Acoustic transparency geometry:** `Ø1.5 mm` micro-drilled holes on a `2.2 mm` staggered hex pitch (`~42%` open area); locally pocket the inside rear wall behind the grille from `2.5 mm` down to **`1.5 mm` web thickness** (`L/D = 1.0`, zero Helmholtz whistling or high-frequency comb filtering).
- **Front-to-back acoustic isolation:** A single **`1.0 mm` closed-cell Poron/EPDM perimeter frame gasket** around the speaker face seals the acoustic radiation cleanly to the rear grille without needing any sealed housing bulkhead or O-rings on the main CNC shell.

---

## 4. Electrical, USB 5V Power & BOM Delta (`MAX98357A` on `70.0 × 48.0 mm` `S1` PCB)

### 4.1 PCB Footprint & Verified `MAX98357A` `GAIN_SLOT` Configuration

The `70.0 × 48.0 mm` `S1` Single Motherboard easily accommodates the ultra-compact I2S audio sub-block in `~12 × 10 mm` of board area (zero interference with `USB2514B`, `CP2102N`, `ESP32-S3`, or `LM27762`):
- **`Analog Devices MAX98357AETE+`:** `3.0 × 3.0 mm` TQFN-16 (`0.75 mm` tall), filterless Class-D I2S amp (`3` GPIOs: `BCLK`, `LRCLK`, `DIN` + `SD_MODE` mute GPIO; `0.6 µA` shutdown).
- **Speaker Header:** `JST BM02B-GHS-TBT` 2-pin `1.25 mm` pitch SMT vertical/right-angle `JST-GH` (`5.5 × 4.3 mm`, `4.25 mm` tall — well below `Z = 13.5 mm`).

Verified `MAX98357A` datasheet gain law (`Output_dBV = Input_dBFS + 2.1 dB + Gain_dB`, `VDD = 5.0 V`):

| `GAIN_SLOT` Strap | Gain | `0 dBFS` `Vrms` | Power into `4 Ω` *(5V `I_sine`)* | Power into `8 Ω` *(5V `I_sine`)* | Recommended Pairing & Desktop SPL @ `0.5 m` |
|---|---:|---:|---:|---:|---|
| `100 kΩ` → `VDD` | **`3 dB`** | `1.80 Vrms` | `0.81 W` (`184 mA`) | `0.41 W` (`88 mA`) | `CES-271911-158PM` (`8 Ω`, `1.5 W`) → `75.3 dB @ 0.5 m` *(~40 mA Foley bursts)* |
| `0 Ω` → `VDD` | **`6 dB`** | `2.54 Vrms` | **`1.61 W`** (`367 mA`, `0%` clip) | `0.81 W` (`175 mA`) | **`CES-693118-34L200`** (`4 Ω`, `3 W`) → **`85.1 dB @ 0.5 m`** *(~90–180 mA bursts)* |
| Floating (DNP) | **`9 dB`** | `3.59 Vrms` *(clips ~`3.16 V` @ 1% THD)* | `2.50 W` @ 1% THD (`567 mA`) | **`1.25–1.40 W`** @ 1% THD (`280 mA`) | **`PUI ASE06008MR-LW150-R`** (`8 Ω`, `3 W`) → **`84.2 dBA @ 0.5 m`** *(~70–150 mA bursts)* |

- **PCB trick:** Place a single `0603` resistor footprint (`R_GAIN`) from `GAIN_SLOT` to `VDD`: populate **`DNP` (`9 dB`)** for `8 Ω` `ASE06008MR-LW150-R`, **`0 Ω` (`6 dB`)** for `4 Ω` `CES-693118-34L200`, or **`100 kΩ` (`3 dB`)** for `1–1.5 W` micro-boxes.

### 4.2 Bulk Capacitance & USB `≤ 10 µF` Hot-Plug Inrush Discipline

- **Why you CANNOT put `22–47 µF` directly on raw VBUS:** USB 2.0 (`§7.2.4.1`) / USB-C limits un-managed VBUS plug-in capacitance to **`≤ 10 µF`**. The existing `S1` motherboard already uses `~4.7–10 µF` across `TPS562201`, `USB2514B`, and `RGB` — hanging another `22–47 µF` ceramic bank directly on VBUS risks host over-current trips on strict MacBook/laptop Thunderbolt ports.
- **Why you DO NOT need the old tall `470 µF` electrolytic can:** Unlike the `ADR-0009` `85 Hz` `DMA45-4` woofer drawing `~600–700 mA` low-frequency pulses, a `300–550 Hz` high-passed pre-enclosed micro-speaker draws only **`~70–180 mA` typical Foley bursts (`≤ 280–367 mA` sine peak)**. Across a `0.35 Ω` USB-C cable, a `350 mA` burst causes only `0.12 V` DC sag (`5.0 → 4.88 V`, completely transparent to the `3.3 V` buck). The local cap only needs to absorb the `300 kHz` Class-D switching ripple (`0.8 A pk × 1.7 µs / 28 µF ≈ 49 mV`!).
- **Clean Tier-1 Solution (Zero New Unique Silicon + Zero Tall Cans):**
  - Gate `MAX98357A` `VDD` behind a **3rd shared-MPN `TI TPS2553DBVR`** (`SOT-23-6`, `ILIM ≈ 500 mA`, controlled slew-rate soft-start enabled by `ESP32-S3` GPIO after USB enumeration) — *or a `$0.18` `DMP2045U` P-FET + `100 kΩ / 100 nF` RC soft-start* if minimizing cost — feeding **`2× 22 µF 10 V X5R 0805` MLCCs (`~28 µF` effective @ 5V DC bias) + `100 nF 0603`**.
  - Result: **`≤ 10 µF` hot-plug VBUS compliance**, `< 50 mV` Class-D rail ripple, **`≤ 1.4 mm` SMT height**, and worst-case full-system 5V draw stays **`≤ 1.0–1.15 A`** (ample margin inside `1.5 A` USB-C and `~0.55–0.70 A` typical inside `900 mA` USB 3.0).

### 4.3 BOM & Assembly Time Delta vs. Speakerless `S1` (`$103.67` @ 10–25 / `$79.60` @ 100)

| Added Line Item | Path B: Zero-Change `S1` + `PUI ASE06008MR-LW150-R` *(Qty 10–25 / 100)* | Path C: `S1-Audio` (`78×67×50`) + `Same Sky CES-693118-34L200` *(Qty 10–25 / 100)* |
|---|---:|---:|
| `Analog Devices MAX98357AETE+` (`3×3` TQFN-16) | `$1.75` / `$1.30` | `$1.75` / `$1.30` |
| Shared-MPN `TI TPS2553DBVR` soft-start switch *(or `DMP2045U` `−$0.67`)* | `$0.85` / `$0.55` | `$0.85` / `$0.55` |
| `JST-GH` 2-pin SMT header + crimped plug + `2× 22 µF` MLCC + `0603` R/C | `$0.65` / `$0.38` | `$0.65` / `$0.38` |
| Factory-sealed pre-enclosed micro-speaker module | `$5.20` / `$3.70` | `$3.82` / `$2.80` |
| `1.0 mm` die-cut Poron/EPDM perimeter gasket + VHB | `$0.45` / `$0.27` | `$0.45` / `$0.27` |
| CNC rear micro-dot grille op *(+ billet delta on Path C)* | `$0.60` / `$0.50` | `$1.10` / `$0.70` |
| **Total BOM Delta vs. Speakerless `S1`** | **`+$9.50` / `+$6.70`** | **`+$8.62` / `+$6.00`** |
| **New `OwO Terminal` Unit BOM** | **`$113.17` / `$86.30`** | **`$112.29` / `$85.60`** |
| **Hand Assembly Delta (zero-solder!)** | **`+30–45 sec / unit`** *(peel gasket, press into rear pocket, click 2-pin JST-GH)* | **`+30–45 sec / unit`** |

---

## 5. Sources & Verified Distributor References

- **PUI Audio `ASE06008MR-LW150-R`:** DigiKey `668-1434-ND` (263 in stock), Mouser `665-ASE06008MRLW150R` (864 in stock), PUI Audio datasheet (`60.0×30.0×10.3 mm`, `8 Ω`, `3 W/4 W`, `F0 500–550 Hz`, `83 dBA @ 1W/0.5m`).
- **Same Sky `CES-693118-34L200`:** Mouser `179-CES69311834L200` (718 in stock, `$4.01 @ 10` / `$3.63 @ 25`), Same Sky datasheet (`69.6×31.0×17.9 mm`, `4 Ω`, `3 W/4 W`, `F0 300 Hz`, `83 dB @ 1W/0.5m`).
- **Same Sky `CES-702817-34L200-67`:** Mouser `179-CE70281734L20067` (718 in stock), Same Sky datasheet (`70.0×28.0×19.0 mm`, IP67, `4 Ω`, `3 W/5 W`, `F0 380 Hz`, `81 dB @ 1W/0.5m`).
- **Same Sky `CES-403015-24PM-67`:** DigiKey `2223-CES-403015-24PM-67-ND` (276 in stock, `$6.71 @ 10` / `$6.06 @ 25`), Same Sky datasheet (`40×30×15 mm`, IP67, `4 Ω`, `2 W/3 W`, `F0 1,000 Hz`, `108 dBA @ 2W/0.1m`).
- **Same Sky `CES-271911-158PM`:** DigiKey & Mouser stocked, Same Sky datasheet (`27.1×19.2×12.95 mm`, `8 Ω`, `1.5 W`, `F0 750 Hz`, `95 dB @ 1.5W/0.1m`, Molex `51021-0200`).
- **PUI Audio `ASE04508MR-LW150-R` / `ASE02808MR-LW150-R` / `ASE03008MR-LW150-R`:** DigiKey `668-1433-ND` (3,639), `668-1431-ND` (1,937), `668-1432-ND`.
- **Tang Band `T1-1925S` / `T1-2025SC`:** Parts Express datasheets (`85×29×14.1 mm` `150 Hz`; `Ø42×37 mm` `95 Hz`).
- **Analog Devices `MAX98357A`:** Official datasheet (`GAIN_SLOT` table, `Output dBV = Input dBFS + 2.1 + Gain`, `3×3 mm` TQFN-16).
- **Local `S1` CAD/Spec Ground Truth:** `docs/adr/0010-speakerless-s1-pure-02-slim-wedge.md`, `hardware/blowout/s01-final/build_blowout.py`.
