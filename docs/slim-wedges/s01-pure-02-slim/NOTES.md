# Speakerless Slim Wedge `S1` — "Pure `02` Slim Cyberdeck Wedge" *(Locked `ADR-0010`)*

> **Locked v1 industrial design (`ADR-0010`) — ultra-sleek speakerless revival of `02-cyberdeck-wedge`** (`78.0 × 58.0 × 47.0 mm` Terminal + `78.0 × 40.0 × 20.0 mm` `2×1` Smooth-Top `OwO Pad` = **`78.0 × 98.0 × 47.0 mm`** docked, under `10 cm` deep!) with an **exact coplanar `Z = 0.0–6.7 mm` lower plinth stack (`0.00 mm` vertical step across the dock seam)** forming one unbroken laser-level `Z = 4.5–6.7 mm` RGB light bar around the entire docked pair. Dropping the `Dayton DMA45-4` speaker, `DMA58-PR` passive radiator, isolation bulkhead, and `160 cm³` sealed chamber cuts Terminal BOM by **`~$24/unit` (`~$104` small-batch / `~$80` @ qty 100)**, cuts assembly time to **`~6–8 min`**, and raises PCBWay 3-axis CNC manufacturability to **`9.5 / 10`**.

---

## 1. Exact Locked Millimeter Dimensions & Volume Reduction vs `ADR-0009`

| Assembly / Feature | `S1` Pure `02` Slim *(Locked `ADR-0010`)* | `ADR-0009` Baseline *(With Acoustics)* | Delta vs `ADR-0009` |
|---|---:|---:|---:|
| **`OwO Terminal` Outer Envelope (`W × D × H`)** | **`78.0 × 58.0 × 47.0 mm`** | `80.0 × 80.0 × 76.0 mm` | `−2.0 W / −22.0 D / −29.0 H mm` |
| **Terminal Bounding-Box Volume** | **`212.63 cm³`** | `486.40 cm³` | **`−56.3%`** |
| **Terminal Exact Solid Wedge Volume** | **`172.02 cm³`** | `360.96 cm³` | **`−52.3%`** |
| **Terminal Net Internal Cavity Volume** | **`~115 cm³`** *(single open bay)* | `~295 cm³` *(PCB + `168 cm³` chamber)* | **`−61.0%`** |
| **Front Dock Wall Height (`Y = 0.0 mm`)** | **`20.0 mm`** *(flush w/ `OwO Pad`)* | `20.0 mm` | `0.0 mm` *(100% dock-compatible)* |
| **Display Ramp Angle & Slope Length** | **`35.0°`** (`38.56 mm` run, `47.07 mm` slope) | `45.0°` (`56.00 mm` run, `79.20 mm` slope) | `−10.0°` sleek low-slung cyberdeck pitch |
| **Smooth Flat Top Crown Plateau** | **`19.44 mm`** (`Y = 38.56..58.0`, `Z = 47.0`) | `24.00 mm` (`Y = 56.0..80.0`, `Z = 76.0`) | Crisp smooth LEGO-tile top crown |
| **CNC Flank Styling (`±X`)** | **`6×` precision-milled horizontal ribs** (`Z = 13.5..38.8 mm`) | Flat monolithic flanks | Revives iconic `02-cyberdeck-wedge` DNA |
| **Coplanar Plinth Stack (Terminal & Pad)** | **`1.0` foot / `3.5` brass / `2.2` Diffuser Rim (`Z = 0.0..6.7 mm`, `0.00 mm` step!)** | `1.0 / 5.0 / 2.5 mm` (`Z = 0..8.5 mm`) | **Unbroken laser-level `Z = 4.5–6.7 mm` RGB light bar across docked pair** |
| **Rear Wall (`Y = +58.0 mm`)** | **Unbroken CNC wall + `2×` USB-C** (`X = ±14, Z = 10.5 mm`) | Dual USB-C + `Ø48 mm` speaker grille | **ZERO speaker holes / ZERO grille** |
| **`OwO Pad` (`2×1` Smooth-Top Brick/Tile)** | **`78.0 × 40.0 × 20.0 mm`** (`28.2 mm` XDA caps) | `80.0 × 40.0 × 20.0 mm` (`28.2 mm` caps) | Exact `78.0 mm` flush width match (`1.95:1`) |
| **Combined Docked Footprint (`Terminal + Pad`)** | **`78.0 × 98.0 × 47.0 mm`** | `80.0 × 120.0 × 76.0 mm` | **`−22.0 mm` depth, −29.0 mm height (<10 cm deep!)** |
| **1:1 Real LEGO Scale Pair Beside It** | **`Part 3039` (`15.8×15.8×9.6 mm`, `45°` short slope, `7.8 mm` plateau + 2 studs) + `Part 3069` (`15.8×7.8×3.2 mm` smooth tile, 0 studs)** | `Part 3039` (`45°`) + `Part 3004` (`2×1` brick) | Exact 1:1 millimeter visual scale anchor (`0.2 mm` LEGO seam) |

---

## 2. Verified `2.41"` BOE `B024JMV-N50-6DP0` AMOLED & Internal PCB Clearance Proof

- **Panel dimensions:** `51.56 × 38.72 mm` cover glass / `48.96 × 36.72 mm` (`600×450`, 4:3) active OLED, flush-mounted in a `52.16 × 39.32 × 0.65 mm` CNC pocket on the **`35.0°`** ramp.
- **Exact slope centering (`47.07 mm` total ramp length):**
  - Top & bottom glass bezel margins along slope: **`4.18 mm` top / `4.18 mm` bottom** (`~4.2 mm` symmetrical)
  - Side cheeks: **`13.22 mm`** symmetrical left/right (`14.52 mm` to active OLED edge)
  - Cover glass world bounds: **`Y_glass = [3.42, 35.14] mm`**, **`Z_glass = [22.40, 44.60] mm`**
  - Active OLED world bounds (measured in Blender depsgraph): **`Y_active = [4.22, 34.30] mm`**, **`Z_active = [23.00, 44.06] mm`**
- **Zero-overlap Single Motherboard fitment (`70.0 × 48.0 mm` PCB) & Coplanar Plinth:**
  - Exterior lower plinth stack is locked identically on both `OwO Terminal S1` and `OwO Pad` (`ADR-0010`): `1.0 mm` recessed silicone foot (`Z = 0.0–1.0 mm`) → `3.5 mm` satin-brass `C36000` skirt (`Z = 1.0–4.5 mm`; extra Terminal brass ballast sits strictly inside the internal base cavity) → `2.2 mm` smoky polycarbonate Diffuser Rim (`Z = 4.5–6.7 mm`, `76.8 × 56.8 mm` Terminal / `76.8 × 38.8 mm` Pad) → bead-blasted matte-black `6061-T6` aluminum shell (`Z = 6.7–47.0 mm` Terminal / `Z = 6.7–20.0 mm` Pad).
  - Interior CNC cavity (`2.5 mm` walls): `73.0 × 53.0 mm` (`+1.5 mm` X / `+2.5 mm` Y perimeter clearance around the `70 × 48 mm` 4-layer ENIG Single Motherboard).
  - Motherboard + tallest SMT component (`ESP32-S3-WROOM-1` `3.2 mm` shield on `1.6 mm` PCB mounted on `1.2 mm` brass standoffs above `Z = 4.5 mm` brass base / `Z = 5.0 mm` internal ballast step): **`Z = 4.5..11.0 mm`** (`≤11.5 mm` max conservative envelope with `0.5 mm` internal brass ballast step).
  - Lowest point of the `35.0°` AMOLED recess pocket (including `2.25 mm` normal stack for bare glass + adhesive + solid CNC aluminum backing wall):
    - `Z_pocket_min = 22.40 − 2.25 × cos(35.0°) = 20.56 mm` at `Y = 4.71 mm`.
  - **Minimum vertical clearance (Motherboard top → AMOLED pocket lowest backing point):** **`20.56 − 11.00 = +9.56 mm`** (**`>+9.0 mm` guaranteed**, zero overlaps, ample slack for a short static `Hirose FH35C` FPC drop — no airtight isolation bulkhead needed!).
  - **Front Magnetic Pogo Dock (`Y = 0.0 mm`, `Z = 14.8 mm`):** `Mill-Max 829` 4-pin spring header (`X = 0`), keyed `2× Ø6×3 mm` N52 magnets (`X = ±16.5 mm`), and `TI DRV5032` Hall-effect switch fit identically to `ADR-0009` with `0` collisions against the `70 × 48 mm` motherboard.

---

## 3. Honest Seated Sightline & Hand Collision Audit (`MediumRightHand` ANSUR II)

Measured directly on the evaluated Blender 5.2 Subsurf Level-2 `MediumRightHand` mesh aligned to `Y_keys = -22.5 mm` (`KEY_TOP_Z = 28.20 mm` rim / `27.60 mm` concave dish):

| Metric | Measured Result | Honest Assessment |
|---|---:|---|
| **Fingertip gaps (Key 1 / Key 2 / Key 3)** | **`0.194 / 0.114 / 0.131 mm`** (`<0.25 mm`) | `0` keycap collisions ✅ |
| **Pad / Terminal / LEGO / Desk collisions** | **`0 / 0 / 0 / 0`** (`wrist_min_z = 6.02 mm`) | Completely collision-free ✅ |
| **Forward fingertip clearance to Terminal (`Y = 0`)** | **`+17.31 mm`** (`+21.53 mm` to active OLED bottom) | Zero knuckle/finger contact w/ ramp ✅ |
| **Upright seated sightline (`450 mm` back, `Z = 420 mm`)** | **`−15.76 mm`** *(ray `Z = 59.0` vs knuckle `74.8 mm` @ `Y = -39.0`)* | **Bottom `38.5%` of active OLED occluded** when right hand rests on docked `2×1` Pad; OwO eyes & header (`Z = 31..44 mm`) remain visible ⚠️ |
| **Slouched seated sightline (`500 mm` back, `Z = 320 mm`)** | **`−27.71 mm`** *(ray `Z = 49.1` vs knuckle `76.8 mm` @ `Y = -42.1`)* | **Bottom `83.7%` of active OLED occluded** while hand stays parked on docked `2×1` Pad ⚠️ |

> **Honest Ergonomic Trade-Off:** Shrinking `OwO Terminal` from `76.0 mm` (`ADR-0009`) down to an ultra-sleek **`47.0 mm`** (`−29.0 mm` height) lowers the active OLED bottom from `Z = 45.09 mm` to `Z = 23.00 mm`. Because an adult hand's middle knuckles rise to `Z ≈ 75–84 mm`, **resting your hand permanently on the magnetically docked `2×1` Pad clips the lower `38.5%` (upright) to `83.7%` (slouched) of the screen**. In real desktop use, `S1` shines brightest when either:
> 1. You **tap the 3 keys momentarily** (hand isn't parked over the keys during reading/monitoring — 100% unobstructed view!), OR
> 2. You **detach `OwO Pad` via standalone USB-C** (or place it beside your mouse/keyboard) and let `S1` sit right under your monitor bezel where a `76 mm` wedge would block the monitor chin!

---

## 4. Speakerless Cost Reduction (`~$104` Small-Batch BOM) & `9.5 / 10` PCBWay Score

Dropping the entire Foley audio chain from `hardware/BOM.md` (`$128.24` @ qty 10–25 / `~$96.10` @ qty 100):

| Removed / Reduced Line Item | Qty 10–25 Savings | Qty 100 Savings | Notes |
|---|---:|---:|---|
| `Dayton Audio DMA45-4` + `DMA58-PR` | `−$16.77` | `−$10.50` | Speaker & passive radiator eliminated |
| `MAX98357A` I2S Amp + `470 µF` cap + audio `TPS2553` + JST-GH | `−$3.60` | `−$2.40` | Clean PCB, lower BOM part count & inrush |
| EPDM/Poron airtight gaskets, O-ring, grommet, Dacron polyfill | `−$2.00` | `−$1.30` | Zero airtight chamber sealing required |
| Smaller `78×58×47 mm` CNC billet + `3.5 mm` coplanar brass base (vs `80×80×76`) | `−$2.20` | `−$1.80` | Less stock & shorter roughing cycles *(partially offset by `6×` side rib pass)* |
| **Net Speakerless `S1` Terminal BOM** | **`~$103.67` (~`$104`)** | **`~$80.10` (~`$80`)** | **`~$24.60/unit` cheaper @ small batch (`~$21–25` band)!** |

- **Assembly time:** **`~6–8 min / unit`** (down from `~15–18 min` — no speaker soldering, no silicone wire grommet potting, no passive radiator gasket torqueing, no airtight acoustic leak test!).
- **PCBWay 3-Axis CNC Manufacturability (`9.5 / 10`):**
  - Open single-cavity underside pocket milled straight in 1 bottom setup (no internal isolation bulkhead, no rear `Ø48 mm` speaker bay/slotted acoustic grille!).
  - Clean `35.0°` sine-plate setup machines the continuous ramp + flush `52.16 × 39.32 × 0.65 mm` AMOLED pocket.
  - Shallow `1.15 mm` × `1.65 mm` horizontal `6×` flank ribs mill rapidly with a standard `Ø1.5 mm` endmill (`L/D < 1.2`, zero chatter, zero deep-pocket risk).

---

## 5. Rendered Photorealistic Views (`1280×720`, Cycles METAL, `96` Samples + OIDN)

1. **`01-hero-with-lego.png`** — Dramatic 3/4 desk hero on woven charcoal wool-felt + dark walnut bokeh showing docked `78×98×47 mm` `S1` + `2×1` smooth-top `OwO Pad`, `6×` CNC flank ribs, coplanar `Z = 1.0–4.5 mm` satin-brass plinth, unbroken laser-level `Z = 4.5–6.7 mm` neon-teal→warm-amber Diffuser Rim light bar across the dock seam, braided matte-black rear USB-C, and true `1:1` real-size LEGO `Part 3039` (`2×2` `45°` Rock Raiders short slope, `15.8×15.8×9.6 mm`) + `Part 3069` (`2×1` glossy black smooth tile, `15.8×7.8×3.2 mm`, zero studs!).
2. **`02-hand-in-use.png`** — Seated 3/4 view with `MediumRightHand` aligned to `<0.20 mm` across all 3 XDA keycaps (`0` collisions) beside the `1:1` LEGO `3039 + 3069` pair on the open desk mat, visually demonstrating exact hand scale, coplanar plinth/RGB alignment, and realistic seated sightline.
3. **`03-side-with-lego.png`** — `135 mm` telephoto side profile proving **0.00 mm vertical step** on both the `Z = 1.0–4.5 mm` satin-brass skirt and the `Z = 4.5–6.7 mm` smoky PC RGB light bar across `OwO Terminal S1` (`47.0 mm` tall, `35.0°` ramp, `6×` flank ribs) and `2×1` smooth-top `OwO Pad`, directly beside the `1:1` LEGO `Part 3039` (`45°` short slope, `9.6 mm` + `1.8 mm` studs) + `Part 3069` (`3.2 mm` smooth tile) on the exact same `Z = 0` desk baseline.
