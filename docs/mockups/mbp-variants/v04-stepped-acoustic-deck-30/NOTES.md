# Mini 3-Key MacBook Pro — Variation `v04`: Stepped Acoustic-Spine Clamshell (`3.0"` Screen + Full `100 cm³` Bass)

## Concept Summary

Variation `v04` solves **all four** desktop-companion goals simultaneously with zero mechanical compromise:

1. **Larger `3.0"` 16:10 Edge-to-Edge AMOLED (`64.6 × 40.4 mm` active):** Housed in a slim `78.0 × 49.0 × 6.5 mm` Space Black CNC aluminum lid (`68.3%` screen-to-lid area ratio, `74.9 × 43.4 mm` flush black cover glass).
2. **True Flat-Folding Clamshell Over Proud Full-Height MX Keycaps (`28.2 mm`):** No recessed-key cramp and no low-profile switch compromises. The `30.0 mm` stepped rear acoustic deck places the folding lid's closed underside at `Z = 30.0 mm`, giving **`1.8 mm` clean air clearance** above standard `28.2 mm` XDA PBT keycaps while resting on two flush-corner matte-black elastomer landing bumpers (`36.5 mm` total closed height, zero key depression).
3. **Full `~100 cm³` Net Sealed Acoustic Chamber:** The `78.0 × 80.0 × 30.0 mm` Space Black stepped acoustic spine accommodates a real **`Dayton Audio DMA45-4`** (`26.1 mm` mounting depth) + **`DMA45-PR`** passive radiator for punchy Foley bass.
4. **Magnetic Detachable `OwO Pad`:** Front `78.0 × 45.0 × 20.0 mm` 3-key hot-swap keypad snaps cleanly onto Hub Port 4's front 4-pin magnetic pogo dock (`Y = 0.0 mm`) with an unbroken satin-brass Weighted Base (`Z = 1.0 → 4.4 mm`) and smoky polycarbonate RGB Diffuser Rim (`Z = 4.4 → 6.6 mm`).

---

## Exact Dimensions (Open vs. Closed)

| Parameter | Measurement | Notes |
|---|---|---|
| **Shared Unibody Width** | **`78.0 mm`** | Flush across `OwO Pad`, `OwO Terminal`, and display lid |
| **`OwO Pad` (Front Detachable Deck)** | **`78.0 × 45.0 × 20.0 mm`** | `Y ∈ [-45.0, 0.0]`; proud XDA keycap rim `Z = 28.20 mm` (dish `27.66 mm`); front corner elastomer bumpers `Z = 30.00 mm` |
| **`OwO Terminal` (Stepped Acoustic Spine)** | **`78.0 × 80.0 × 30.0 mm`** | `Y ∈ [0.0, +80.0]`; steps from `20.0 mm` flush dock seam up to `30.0 mm` flat Space Black acoustic deck w/ micro-perforated top grille |
| **Docked Footprint** | **`78.0 × 125.0 mm`** | Only `+3.0 mm` wider and `+6.4 mm` deeper than baseline `05-mini-macbook-pro` (`75.0 × 118.6 mm`) |
| **Display Lid** | **`78.0 × 49.0 × 6.5 mm`** | CNC 6061 Space Black aluminum; cylindrical `R3.25 mm` bottom knuckle centered at `(Y = +0.75, Z = 33.25 mm)` |
| **Open Envelope (`110°` / `20°` recline)** | **`78.0 × 125.0 × 76.2 mm`** | Unobstructed screen view right above resting fingers (`16.8 mm` fingertip-to-spine clearance) |
| **Folded Closed Envelope (`0°` flat)** | **`78.0 × 125.0 × 36.5 mm`** | `30.0 mm` deck + `6.5 mm` lid; **`1.8 mm` air gap** over proud `28.2 mm` MX XDA keycaps; subtle side peek of keys & RGB rim |

---

## Display & Screen-to-Lid Ratio

| Metric | Value |
|---|---|
| **Active Area (`3.00"` 16:10)** | **`64.6 × 40.4 mm`** (`76.19 mm` diagonal, `2,609.8 mm²`) |
| **Lid Frontal Area** | `78.0 × 49.0 mm` (`3,822.0 mm²` nominal; `~3,795 mm²` net of outer radii) |
| **Screen-to-Lid Area Ratio** | **`68.3%`** (`68.8%` net of lid corner radii) |
| **Cover Glass Footprint** | `74.9 × 43.4 mm` flush obsidian black cover glass (`3.4 mm` top bezel, `5.2 mm` bottom FPC chin, `6.7 mm` total side border) |

### Panel Sourcing Notes (`3.0"` 16:10 Class)
- Moving up from the locked v1 `2.41"` 4:3 `BOE B024JMV-N50-6DP0` (`RM690B0` QSPI, `48.96 × 36.72 mm`) to a **`3.0"` 16:10** active area (`~64.6 × 40.4 mm`) targets high-density `2.95"–3.0"` `640×400` / `800×480` / `854×480` rigid AMOLED modules (e.g., **Everdisplay / Visionox / BOE** bare smartphone/handheld sub-display panels sold via Panox/Good Display).
- **Interface trade-off:** Most off-the-shelf `3.0"` bare AMOLEDs use **2-lane MIPI-DSI** rather than QSPI. Driving one natively requires either (a) selecting a rarer `RM690B0`/`CO5300` QSPI-capable `3.0"` AMOLED variant on `ESP32-S3`, (b) adding an `SSD2828` RGB→MIPI bridge (adds BOM complexity), or (c) moving the MCU block to **`ESP32-P4`** (native 2-lane MIPI-DSI) while keeping the `78 × 49 × 6.5 mm` lid envelope identical.

---

## Honest Acoustic Volume & `Dayton DMA45-4` + `DMA45-PR` Fit Check

### Net Sealed Chamber Volume (`78.0 × 80.0 × 30.0 mm` Rear Deck)
| Volume Item | Calculation | Volume (`cm³`) |
|---|---|---:|
| Gross interior cavity (`2.5 mm` side/rear CNC walls, `2.0 mm` front/top, `2.5 mm` brass base, `1.0 mm` feet) | `73.0 × 75.5 × 24.5 mm` | `135.0` |
| Dedicated sealed main chamber (`Y = 16.5 → 77.5 mm`, behind front pogo/PCB bulkhead) | `73.0 × 61.0 × 25.0 mm` | `111.3` |
| Sealed upper acoustic plenum over low-profile front electronics bay (`Z = 16.5 → 28.0 mm`) | `73.0 × 14.0 × 11.5 mm` | `+11.7` |
| **Gross Sealed Acoustic Chamber** | | **`123.0`** |
| Less `Dayton Audio DMA45-4` basket + neodymium motor displacement | Measured spec | `-14.5` |
| Less `Dayton Audio DMA45-PR` frame + suspension displacement | Measured spec | `-5.2` |
| Less internal M2.5 screw bosses, EPDM perimeter gasket, wire grommet & fillets | Conservative DFM | `-3.7` |
| **Honest Net Physical Acoustic Volume** | | **`99.6 cm³`** |
| **Effective Isothermal Volume (50% loose Dacron polyfill, ~15% compliance gain)** | | **`~114.5 cm³`** |
| *(Conservative fallback: strict vertical bulkhead w/o upper plenum)* | `111.3 - 23.4` | *`87.9 cm³` physical (`~101.1 cm³` effective)* |

### Physical `Dayton DMA45-4` (`26.1 mm` Depth) + `DMA45-PR` Packaging Verification
- **Vertical Fit (`Z = 30.0 mm` vs. `31–32 mm` Production DFM):**
  - `Dayton DMA45-4` requires **`26.1 mm`** rear mounting depth behind its `46 × 46 mm` square flange (`Ø38.6 mm` cutout, `Ø28 mm` motor).
  - Top-firing flush-recessed `0.8 mm` beneath the `Z = 30.0 mm` micro-perforated acoustic skin places the bottom of the magnet at `Z = 3.1 mm`. With `1.0 mm` silicone feet (`Z = 0.0 → 1.0 mm`) and a locally pocketed `1.6 mm` C360 brass floor under the magnet (`Z = 1.0 → 2.6 mm`), **`+0.5 mm`** remains for a Poron isolation pad.
  - **DFM recommendation:** In CNC production tooling, raising the rear acoustic spine by `+1.0 to +2.0 mm` (`31.0–32.0 mm` deck, `37.5–38.5 mm` closed) adds generous `1.5–2.5 mm` magnet-to-brass assembly tolerance and increases net physical volume to **`105–112 cm³`** with zero change to the `OwO Pad` or lid geometry.
- **Planar Stagger Fit (Zero Internal Interference):**
  - **Top-firing `DMA45-4`** centered at `(X = -13.5, Y = +37.0 mm)` + **bottom-firing `DMA45-PR`** (`46 × 46 mm` flange, `12.5 mm` depth, vented through the `1.0–1.5 mm` underside silicone foot gap) centered at `(X = +13.5, Y = +57.5 mm)` achieves **`33.9 mm`** center-to-center spacing — cleanly clearing the combined `14.0 mm` (`DMA45-4` motor radius) + `19.3 mm` (`DMA45-PR` cutout radius) = `33.3 mm` envelope (`+0.6 mm` physical air gap).
  - Rear wall (`Y = +80.0 mm`) keeps 2× recessed USB-C ports (`X = ±22.5 mm`) flanking 9 central CNC acoustic relief slots (which can alternatively back a slim rear-firing racetrack passive radiator).

---

## Folding Hinge & Dynamic FPC Notes

- **Kinematic Pivot:** Cylindrical `R3.25 mm` lid hinge knuckle centered at `(Y = +0.75 mm, Z = 33.25 mm)` inside a `46.0 mm` wide jet-black anodized central clutch barrel. Because the pivot lies on the exact mid-plane of the `6.5 mm` lid, the knuckle sweeps smoothly from `0°` (closed flat at `Z = 30.0 → 36.5 mm`) to `110°` (open `20°` recline) without ever dipping below `Z = 30.0 mm` — zero rear-deck interference at any angle.
- **Torque & One-Finger Opening:** Dual compact `Ø4.5 mm` friction torque hinges (`~0.18–0.24 N·m` combined torque, hard stops at `0°` and `110°`) allow smooth one-hand lid lifting against the high-mass C360 brass Weighted Base (`>350 g` docked).
- **Dynamic Display FPC:** A single high-flex rolled-annealed (RA) copper polyimide FPC (`100k+` cycle dynamic rating, `R ≥ 1.8 mm` loop) routes straight through the hollow `46.0 mm` central clutch barrel into the front electronics bay (~`15 mm` total run length — minimizing QSPI/MIPI EMI).

---

## Hand-Scale & Collision Verification (`03-hand-scale.png`)

Evaluated directly against the subdivided `MediumRightHand` 50th-percentile adult right-hand asset (`medium_hand.blend`) positioned over Key 2 at `(0.0, -22.0, 0.0) mm`:

- **Index (Key 1):** `dz = +0.14 mm` above concave XDA dish (`Z = 27.66 mm`)
- **Middle (Key 2):** `dz = +0.07 mm` above concave XDA dish (`Z = 27.66 mm`)
- **Ring (Key 3):** `dz = +0.08 mm` above concave XDA dish (`Z = 27.66 mm`)
- **Clearances & Collisions:** **`0` desk hits**, **`0` Pad body hits**, **`0` acoustic-spine hits** (`+16.81 mm` open clearance to `Y = 0.0` spine), **`0` corner bumper hits** (`+1.49 mm` minimum clearance).

---

## Renders

1. `01-open-docked.png` — Hero 3/4 view open at `110°` (`3.0"` 16:10 AMOLED, `30.0 mm` stepped Space Black acoustic spine w/ micro-perforated grille, proud `28.2 mm` XDA keycaps, satin-brass base, smoky RGB Diffuser Rim).
2. `02-folded-closed.png` — Folded shut 3/4 view (`36.5 mm` total closed height, `1.8 mm` air gap clearing proud MX keycaps, flush-corner elastomer bumper contact, side peek of keys & RGB rim).
3. `03-hand-scale.png` — Elevated 3/4 ergonomic scale view with `MediumRightHand` fingertips resting cleanly on the proud `28.2 mm` XDA keycaps.
