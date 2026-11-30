# Mini 3-Key MacBook Pro Variation `v01` — "Razor-Bezel 2.41" True-Width Clamshell"

**Variation Goal:** Keep our **exact verified `2.41" 600×450 (4:3) RM690B0` AMOLED** (`48.96 × 36.72 mm` active) while solving the two user critiques of `05-mini-macbook-pro`:
1. **Make the `2.41"` screen look dramatically larger and bezel-less** by shrinking the lid from `75.0 × 54.0 mm` down to an ultra-compact **`60.0 × 45.5 × 6.5 mm`** razor-bezel aluminum lid and pulling the hinge `50 mm` closer to the user (eliminating dead deck space).
2. **Fold 100% flat shut (`0°`) when done** over a deep recessed flush MX key well into a continuous **`29.0 mm`** Space Black monolith with a front thumb-scoop notch and standby breathing Diffuser Rim.

**Script:** [`hardware/mockups/mbp-variants/v01-ultraslim-bezel-241/build_mockup.py`](../../../../hardware/mockups/mbp-variants/v01-ultraslim-bezel-241/build_mockup.py)  
**Renders (`1280×720`, Blender 5.2.1 LTS Cycles Metal, 64 spp + denoised, AgX Medium High Contrast):**
- [`01-open-docked.png`](./01-open-docked.png) — Hero 3/4 view open at `110°` (`20°` reclined), razor-bezel `2.41"` AMOLED (`( ^ ◡ ^ )` + macOS dots + `"OwO v01 • 2.41\" RAZOR"`), 3 flush-recessed XDA matte-black keys w/ cyan/white underglow, satin C360 brass Weighted Base, smoky PC Diffuser Rim.
- [`02-folded-closed.png`](./02-folded-closed.png) — **Folded shut (`0°`)** 3/4 view showing the `6.5 mm` lid closed flat onto the `22.5 mm` base (`29.0 mm` total height), flush alignment with the `60.0 × 40.0 mm` rear acoustic crown, front thumb-scoop notch, debossed glossy-on-matte `OwO` emblem, and calm standby glow through the Diffuser Rim.
- [`03-hand-scale.png`](./03-hand-scale.png) — Elevated 3/4 ergonomic scale view with verified 50th-percentile `MediumRightHand` resting Index/Middle/Ring fingertips cleanly on the 3 flush-recessed XDA keys (`+0.10–0.17 mm` gap, `0` collisions) with a 100% unobstructed sightline to the AMOLED.

---

## 1. Exact Open & Closed Dimensions

| Assembly / State | Width (`X`) | Depth (`Y`) | Height (`Z`) | Engineering Notes |
|---|---:|---:|---:|---|
| **`OwO Pad`** *(Front Detachable Deck)* | **`75.0 mm`** | **`40.0 mm`** (`Y = -40.0 → 0.0`) | **`22.5 mm`** deck (`22.30 mm` XDA rims; `21.85 mm` dish) | `R5.5 mm` front corners, `R1.0 mm` dock seam; `0.8 mm` silicone feet + `3.0 mm` satin-brass plinth (`Z = 0.8–3.8`) + `2.0 mm` smoky PC Diffuser Rim (`Z = 3.8–5.8`); deep `58.0 × 20.4 × 9.0 mm` flush MX key well (`Z_floor = 13.5 mm`); `18.0 × 3.6 mm` front thumb-scoop notch; rear standalone USB-C (`X = -26.5 mm`), 4-pin pogo targets (`X = 0`), N52 magnets (`X = ±15.5 mm`) |
| **`OwO Terminal`** *(Rear Unibody Base + Crown)* | **`75.0 mm`** lower (`60.0 mm` upper crown) | **`48.0 mm`** (`Y = 0.0 → +48.0`) | **`22.5 mm`** wings / **`29.0 mm`** rear crown | Coplanar brass/Diffuser Rim across `Y = 0` dock seam; `7.5 mm` left/right side terraces (`Z = 22.5 mm`) carry exposed micro-drilled top speaker rails (uncovered open & closed); `60.0 × 40.0 mm` rear acoustic crown (`Y = +8.0 → +48.0`) sits flush at `Z = 29.0 mm`; 2× rear USB-C (`X = ±21.5 mm`) + 6-slot rear passive radiator grille |
| **Razor-Bezel Folding Lid** | **`60.0 mm`** | **`6.5 mm` thick** | **`45.5 mm`** along lid (`0°` closed → `110°` open) | Center-spine pivot at `(0, +3.50, 25.75) mm`; `R4.5 mm` top corners, `R1.8 mm` hinge corners; hollow `0.5 mm` perimeter silicone gasket contacts the `22.5 mm` Pad rim when closed so the AR cover glass (`0.10 mm` recessed) never touches the keys (`0.35 mm` rim clearance / `0.80 mm` dish clearance) |
| **Combined Footprint — FOLDED CLOSED (`0°`)** | **`75.0 mm`** | **`88.0 mm`** (`-40.0 → +48.0`) | **`29.0 mm`** (`22.5 + 6.5`) | Lid front edge aligns 100% flush with `OwO Pad` front (`Y = -40.0 mm`); `2.5 mm` black hinge clutch shadow reveal (`Y = +5.5 → +8.0 mm`) separates closed lid from flush `29.0 mm` rear acoustic crown; **30.6 mm shorter** front-to-back than `05-mini-macbook-pro` (`118.6 mm`) |
| **Combined Footprint — OPEN (`110°` / `20°` reclined)** | **`75.0 mm`** | **`88.0 mm`** desk base (lid top at `Y = +18.4 mm`, zero rear overhang!) | **`68.2 mm`** overall | AMOLED bottom active edge sits at **`Z = 29.8 mm`** (`+7.5 mm` above flush keycaps), with zero rear overhang behind `Y = +48.0 mm` so the Terminal sits flush against a monitor stand or desk wall |

---

## 2. Display Panel Status, Bezel Widths & Screen-to-Lid Ratio

- **Display Panel Status:** **Verified `2.41" RM690B0`** (`BOE B024JMV-N50-6DP0` / `GDOJ024C45`, `600×450` 4:3 QSPI bare AMOLED, ~311 PPI, touch unconnected — exact BOM panel in `hardware/BOM.md`).
- **Active Area:** **`48.96 × 36.72 mm`** (`1,797.81 mm²`).
- **Bare Glass Module Clearance:** BOE bare glass outline (`~52.2 × 40.5 mm`) fits cleanly inside the `60.0 × 45.5 mm` lid's internal CNC pocket (`57.6 × 43.1 mm` with `1.2 mm` walls → `2.7 mm` L/R and `1.3 mm` T/B clearance).

| Metric | `05-mini-macbook-pro` (Baseline) | **`v01` Razor-Bezel Clamshell** | Improvement |
|---|---:|---:|---|
| Outer Lid Size | `75.0 × 54.0 × 7.5 mm` (`4,050 mm²`) | **`60.0 × 45.5 × 6.5 mm`** (`2,711 mm²` net w/ radii) | **-33% lid area**, `1.0 mm` thinner |
| **Active-to-Outer-Lid %** | `44.4%` | **`66.3%`** (`65.9%` bounding box) | **+49% relative increase** |
| **Active-to-Glass Window %** *(inside CNC rim / gasket)* | `49.6%` (`71.6 × 50.6 mm` glass) | **`73.5%`** inside alu rim (`57.4 × 42.9 mm`) / **`75.9%`** inside gasket (`56.6 × 42.1 mm`) | **Matches modern razor-bezel laptop glass ratios** |
| **Top Bezel** *(total / black glass)* | `7.64 mm` / `5.99 mm` | **`3.60 mm` total** (`1.2` alu + `0.4` gasket + **`2.00 mm` glass**) | **-53% thinner top bezel** |
| **Bottom Chin** *(total / black glass)* | `9.64 mm` / `7.99 mm` | **`5.18 mm` total** (`1.2` alu + `0.4` gasket + **`3.58 mm` glass**) | **-46% shorter chin** (retains COF/FPC bend space) |
| **Left / Right Bezel** *(total / black glass)* | `13.02 mm` / `11.37 mm` | **`5.52 mm` total** (`1.2` alu + `0.4` gasket + **`3.92 mm` glass**) | **-58% narrower side bezels** |

---

## 3. Acoustic Chamber Volume (`cm³`) — Honest Estimate

- **Rear `OwO Terminal` External Envelope (`Y = 0.0 → +48.0 mm`):**
  - Lower unibody (`75.0 × 48.0 × 21.7 mm` above `0.8 mm` feet): `78.1 cm³`
  - Flush central acoustic crown (`60.0 × 40.0 × 6.5 mm`): `+15.6 cm³`
  - Gross external envelope: **`~93.7 cm³`**
- **Gross Internal Cavity:**
  - Lower bay (`70.6 × 43.6 mm` inside `2.2 mm` walls × `16.2 mm` Z above `4.0 mm` internal brass Weighted Base & `1.5 mm` roof): `49.9 cm³`
  - Upper crown cavity (`55.6 × 36.0 × 6.5 mm`, lifting internal Z under the crown to **`22.7 mm`**!): `+13.0 cm³`
  - Total gross internal volume: **`~62.9 cm³`**
- **Internal Displacements:**
  - Single Motherboard (`USB2514B` + `ESP32-S3` + `CP2102N` + `MAX98357A` + 2× rear USB-C + front `Mill-Max 829` + N52 magnets + acoustic bulkhead): `~19–22 cm³`
  - Slim active driver (`PUI Audio AS03604MR-N50-R`, `Ø36.0 × 18.0 mm` deep) + passive radiator (`PUI APR050SO-R` mounted horizontally under the `29.0 mm` crown or compact `35 × 18 mm` rear PR): `~13–15 cm³`
  - **Key Z-Fit Win over `05-mini-macbook-pro`:** Because the central acoustic crown provides **`22.7 mm` of internal Z clearance**, the `18.0 mm`-deep `PUI AS03604MR-N50-R` fits cleanly with **`4.7 mm` to spare** — eliminating the `1.0 mm` Z interference that forced local brass milling in `05-mini-macbook-pro`.
- **Honest Net Sealed Acoustic Volume (`Vb`):** **`~26–31 cm³` (`0.026–0.031 L`)**
  - Clean, articulate MacBook-like Foley clarity (`f3 ≈ 250–300 Hz`), though still ~5× smaller than the `150 cm³` warm bass chamber of Concept B (`02-cyberdeck-wedge`).

---

## 4. Folding Hinge & `RM690B0` Dynamic FPC Flex Note

Making the lid genuinely fold from **`0°` (shut) → `110°` (open)** introduces a real mechanical and BOM delta versus the fixed-open bridge in `05-mini-macbook-pro`:
- **Dynamic FPC Routing (`45-pin` `0.3 mm` QSPI):** The bare `BOE B024JMV-N50-6DP0` rigid-stiffened polyimide tail (`~20–30 mm`) is **not** rated for repeated `110°` hinge articulation. Production units require a **custom rolled-annealed (RA) copper 2-layer polyimide dynamic extension FPC** (`0.08–0.10 mm` total thickness, no adhesive stiffener in the bend zone, `R_bend ≥ 2.5 mm` wrapped 180° inside the `Ø5.2 mm` hollow clutch channel) mated via a tiny internal ZIF coupler board inside the lid (`+$6–$10`/unit at qty 100; qualified for `≥20,000` fold cycles).
- **Torque Hinge Mechanism:** Requires a miniature dual-shaft friction torque hinge (`0.12–0.18 N·m` holding torque so the `~42 g` CNC lid holds rock-solid at `110°` with zero droop and opens smoothly one-handed against the brass Weighted Base) tucked inside the `46.0 × Ø5.2 mm` clutch bay (`+$7–$12`/unit).
- **Sleep/Wake Hall Sensor (Zero External Buttons Preserved):** Adding a single `TI DRV5032` (`$0.35`, shared MPN with Hub Port 4 dock detection!) under the `OwO Terminal` front lip paired with a tiny `Ø2×1 mm` lid magnet auto-sleeps the AMOLED + shifts the Diffuser Rim into standby breathing mode the instant the lid closes—maintaining **100% zero external buttons**.

---

## 5. `MediumRightHand` Ergonomics & Evaluated-Mesh Collision Audit

Verified directly against the Subsurf-evaluated `MediumRightHand_Mesh` (`medium_hand.blend`, 50th-percentile ANSUR II adult right hand) aligned to Key 2 at `(0.0, -20.60, -5.78) mm`:
- **Index fingertip → Key 1 dish (`Z = 21.85 mm`):** `Z = 22.02 mm` (**`+0.17 mm` gap**)
- **Middle fingertip → Key 2 dish (`Z = 21.85 mm`):** `Z = 21.95 mm` (**`+0.10 mm` gap**)
- **Ring fingertip → Key 3 dish (`Z = 21.85 mm`):** `Z = 21.96 mm` (**`+0.11 mm` gap**)
- **Lowest wrist surface above desk (`Z = 0.0 mm`):** `Z = +0.24 mm` (**`0` desk collisions**)
- **Front keypad lip clearance (`Z = 22.50 mm`):** `min Z = 23.53 mm` (**`+1.03 mm` clearance**)
- **Enclosure collisions:** **`0` `OwO Pad` body collisions, `0` `OwO Terminal` collisions**
