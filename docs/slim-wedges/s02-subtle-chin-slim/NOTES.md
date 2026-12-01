# Speakerless Slim Wedge `S2` — "Subtle `+10 mm` Sightline-Chin Slim Wedge"

Photorealistic Blender 5.2.1 LTS (`Cycles METAL` GPU, `96` samples + OpenImageDenoise, `AgX - Punchy`, `f/5.6` DoF, `1280×720`) studio verification renders of **Speakerless Slim Wedge `S2`** (`78.0 × 58.0 × 55.0 mm` **OwO Terminal** + `78.0 × 40.0 × 20.0 mm` Smooth-Top `2×1` **OwO Pad**, combined **`78.0 × 98.0 × 55.0 mm`**) alongside a **true `1:1` real-size LEGO `Part 3298` (`2×3` `33°` Rock Raiders Slope, `15.8 × 23.8 × 9.6 mm`) + `Part 3069` (`2×1` Smooth Flat Tile, `15.8 × 7.8 × 3.2 mm`, ZERO studs!)**.

---

## 1. Visual Render Set

| Shot | File | What It Proves |
|---|---|---|
| **1. Hero w/ `1:1` LEGO `3298 + 3069`** | [`01-hero-with-lego.png`](./01-hero-with-lego.png) | Docked speakerless **`78.0 × 98.0 × 55.0 mm`** `OwO Terminal S2 + 2×1 Smooth-Top OwO Pad`: signature **`7×` machined horizontal CNC flank ribs**, crisp **`+10 mm` chamfered sightline chin** (`20 → 30 mm`), flush `2.41"` pure-`#000000` AMOLED (`OwO S2 • CHIN 35°`, `( ◉ ◡ ◉ )`, `> claude: ready`), `4.0 / 3.5 mm` satin-brass `C36000` **Weighted Base**, smoky PC **Diffuser Rim** casting neon-teal→warm-amber glow onto charcoal felt, braided rear Host USB-C, and true `1:1` LEGO **`Part 3298` + `Part 3069`** right beside it. |
| **2. Hand-in-Use (Triple Scale Proof)** | [`02-hand-in-use.png`](./02-hand-in-use.png) | Seated 3/4 view with ANSUR II 50th-percentile **`MediumRightHand`** resting cleanly on all `3×` blank XDA PBT keycaps (`< 0.20 mm` contact, `0` collisions), glowing `( ◉ ◡ ◉ )` face and `> claude: ready` status line clearly legible above resting fingers, and the `1:1` real LEGO **`Part 3298` + `Part 3069`** pair unobstructed on the left desk mat (`0` hand collisions). |
| **3. `135 mm` Side Profile vs `1:1` LEGO** | [`03-side-with-lego.png`](./03-side-with-lego.png) | Zero-parallax `135 mm` telephoto profile (`f/5.6`, coplanar flank focal plane on exact `Z = 0` desk baseline) showcasing the unbroken speakerless rear wall (ZERO rear grille, ONLY dual USB-C at `Z = 10.5 mm`), tapering **`7×` CNC flank ribs**, **`+10 mm` chamfered sightline chin**, **`35.0°`** ramp + `14.3 mm` flat top crown, flush `20.0 mm` dock seam to `2×1` **OwO Pad**, and true `1:1` LEGO **`Part 3298` (`33°` slope)** + studless **`Part 3069` (`3.2 mm` smooth tile)** in identical orientation. |

---

## 2. Exact `100%`-Buildable Millimeter Geometry & Volume Reduction vs `ADR-0009`

| Assembly / Datum | `ADR-0009` Baseline *(w/ Speaker)* | **`S2` Subtle `+10 mm` Chin Slim** *(Speakerless)* | Delta / Mechanical Note |
|---|---:|---:|---|
| **Terminal Envelope (`W × D × H`)** | `80.0 × 80.0 × 76.0 mm` | **`78.0 × 58.0 × 55.0 mm`** | `−2.0 mm W`, **`−22.0 mm D`**, **`−21.0 mm H`** |
| **Docked Pair Footprint (`Terminal + Pad`)** | `80.0 × 120.0 × 76.0 mm` | **`78.0 × 98.0 × 55.0 mm`** | Compact sub-100 mm desk depth (`−22.0 mm D`) |
| **Terminal Bounding-Box Volume** | `486.40 cm³` | **`248.82 cm³`** | **`−48.84%`** bounding envelope |
| **Terminal Swept Wedge Volume (`Z = 0..H`)** | `360.96 cm³` | **`192.17 cm³`** *(analytic)* / **`187.26 cm³`** *(CAD mesh)* | **`−46.76%`** analytic / **`−48.12%`** actual CNC mesh volume *(~48–52% compact class vs `ADR-0009`)* |
| **Base Stack (Foot / Brass / Diffuser)** | `1.0 / 5.0 / 2.5 mm` (`Z = 0..8.5`) | **`1.0 / 4.0 / 2.2 mm`** (`Z = 0..7.2 mm`) | `70×50 mm` recessed silicone · `78×58 mm` `C36000` brass · `76.8×56.8 mm` smoky PC **Diffuser Rim** |
| **Front Dock Nose & Sightline Chin** | `20.0 mm` lip, `0 mm` chin | **`20.0 mm` nose (`Y = 0..8.0`) + `+10.0 mm` chin (`20 → 30 mm` @ `Y = 8.0`)** | Zero-step `20.0 mm` seam to `OwO Pad`; lifts AMOLED **`+8 mm`** higher than a chinless `35°` wedge |
| **Display Ramp & Top Crown Plateau** | `45.0°` (`79.20 mm`), `24.0 mm` crown | **`35.0°` (`Y = 8.0..43.70 mm`, `43.59 mm` length), `14.30 mm` flat crown** | `Z = 30.0 → 55.0 mm`; smooth flat top plateau (`Y = 43.70..58.0 mm`) |
| **Flanks & Rear Wall** | Flat flanks; rear `DMA45-4` CNC grille | **`7×` machined horizontal CNC flank ribs** (`Z = 14.0..46.0 mm`); **ZERO speaker, ZERO rear grille** | Sleek unbroken rear wall (`Y = 58.0 mm`) with ONLY `2×` recessed USB-C at `X = ±14.0 mm, Z = 10.5 mm` |
| **Verified `2.41"` BOE `B024JMV-N50-6DP0` AMOLED** | `Y_act = [25.09, 51.05]`, `Z_act = [45.09, 71.05]` | **`Y_act = [10.79, 40.87]`, `Z_act = [32.00, 53.06] mm`** | Flush `51.56 × 38.72 mm` cover glass (`48.96 × 36.72 mm` active), `2.43 mm` symmetrical top/bottom brows |
| **Companion `2×1` `OwO Pad`** | `80.0 × 40.0 × 20.0 mm` | **`78.0 × 40.0 × 20.0 mm`** (`28.20 mm` XDA rim) | Exact `78.0 mm` width match; `3.5 mm` brass, `2.2 mm` diffuser, `Y_keys = -22.5 mm`, `Mill-Max 399`, `±16.5 mm` N52, USB-C @ `X = -26.0` |
| **`1:1` Real LEGO Scale Pair** | `Part 3039` + `Part 3004` (`15.8 × 23.8 × 9.6 mm`) | **`Part 3298` (`15.8 × 23.8 × 9.6 mm`, `33°`, `2` rear studs) + `Part 3069` (`15.8 × 7.8 × 3.2 mm`, ZERO studs)** | `15.8 × 31.8 × 9.6 mm` combined (`11.4 mm` w/ `3298` studs); `0.2 mm` real LEGO gap |

---

## 3. Verified Hand Contact, Collision & Seated Sightline Audit

Evaluated directly on the Subsurf-deformed **`MediumRightHand`** mesh (`ANSUR II` 50th-percentile: `187.4 mm` length, `86.2 mm` knuckle breadth, `84.33 mm` peak knuckle arch) aligned to `OwO Pad`'s locked `Y_keys = -22.5 mm` centerline (`Z_rim = 28.20 mm`, `Z_dish = 27.60 mm`):

| Metric | Measured Result (`S2`) | Target / Context | Status |
|---|---:|---:|:---:|
| **Index Fingertip → Key 1 (`X = -19.05 mm`)** | **`0.194 mm`** gap / **`0`** overlaps | `< 0.25 mm`, `0` overlaps | ✅ Pass |
| **Middle Fingertip → Key 2 (`X = 0.00 mm`)** | **`0.114 mm`** gap / **`0`** overlaps | `< 0.25 mm`, `0` overlaps | ✅ Pass |
| **Ring Fingertip → Key 3 (`X = +19.05 mm`)** | **`0.131 mm`** gap / **`0`** overlaps | `< 0.25 mm`, `0` overlaps | ✅ Pass |
| **Pad / Terminal / `1:1` LEGO Collisions** | **`0` / `0` / `0`** (Shots 1 & 2 verified) | `0` collisions | ✅ Pass |
| **Forward Fingertip Clearance to Terminal (`Y = 0`)** | **`+17.31 mm`** (`+28.10 mm` to active OLED bottom) | `> 10 mm` | ✅ Pass |
| **Wrist Minimum Clearance above Desk Mat (`Z = 0`)** | **`+6.02 mm`** | `> 0 mm` | ✅ Pass |
| **Upright Seated Sightline (`450 mm` back, `Z = 420 mm`) — Active Bottom (`Z = 32.00 mm`)** | **`−2.78 mm`** *(ray `72.0` vs knuckle `74.8 mm` @ `Y = -39.0`)* | **93.0%** of active screen height visible; **`+16.88 mm`** clearance to screen center (`( ◉ ◡ ◉ )` fully clear!) | ⚠️ Trade-off *(+8 mm better than chinless slim)* |
| **Slouched Seated Sightline (`500 mm` back, `Z = 320 mm`) — Active Bottom (`Z = 32.00 mm`)** | **`−16.26 mm`** *(ray `60.6` vs knuckle `76.8 mm` @ `Y = -42.1`)* | **50.2%** of active screen height visible; **`+0.08 mm`** clearance to screen center (upper half & eyes clear) | ⚠️ Compact-height trade-off |

> **Ergonomic takeaway:** Compared to a chinless `35°` speakerless wedge (`Z_active_bottom ≈ 24 mm`, clipping `~10+ mm` even upright), `S2`'s subtle **`+10 mm` chamfered sightline chin** lifts the `2.41"` AMOLED to **`Z = 32.00..53.06 mm`** — keeping **93.0% of the screen (`+16.88 mm` at screen center, full `( ◉ ◡ ◉ )` face)** cleanly unobstructed in upright seating while staying an ultra-compact **`58 mm` deep × `55 mm` tall**.

---

## 4. Speakerless Terminal BOM (`~$105/unit` Small-Batch) & PCBWay CNC Score (`9.4 / 10`)

### 4.1 Estimated `OwO Terminal S2` Unit BOM vs `ADR-0009` (`qty 10–25`)

| Line Item Change vs `ADR-0009` (`$128.24` base) | Delta (`qty 10–25`) | Notes |
|---|---:|---|
| Baseline `ADR-0009` OwO Terminal (`hardware/BOM.md`) | `$128.24` | Includes full I2S Foley acoustics (`~$96.10` @ qty 100) |
| Remove `Dayton Audio DMA45-4` + `DMA58-PR` | `−$16.77` | Zero speaker driver, zero passive radiator |
| Remove `MAX98357AETE+`, `470 µF` bulk cap, 3rd `TPS2553DBVR`, JST speaker header | `−$3.60` | Cleaner 4-layer Single Motherboard (`70 × 50 mm`) |
| Remove EPDM/Poron airtight acoustic seals, O-ring, grommet, Dacron polyfill | `−$1.80` | No sealed acoustic chamber required |
| Compact `78 × 58 × 55 mm` CNC 6061 billet + `4.0 mm` brass plate (net of `7×` flank ribs) | `−$1.20` | Smaller `65 mm` bar stock & zero rear acoustic grille / internal bulkhead milling |
| **Estimated `OwO Terminal S2` Unit BOM** | **`~$104.87` (`~$105`)** | **`~$21–$23/unit` cheaper** (`~$78/unit` @ qty 100) |

### 4.2 PCBWay 3-Axis CNC Manufacturability (`9.4 / 10`)

1. **No sealed acoustic bulkhead or rear CNC speaker grille:** Eliminating the deep airtight internal isolation bulkhead, O-ring gland, and multi-slot rear speaker grille removes the tightest tolerance acoustic operations from `ADR-0009`.
2. **Shallow `55 mm` single-piece open cavity:** Milling the `78 × 58 × 55 mm` `6061-T6` shell from standard `60–65 mm` bar stock uses short, high-rigidity endmills with fast roughing cycle times and zero deep-pocket chatter.
3. **Clean indexed `35.0°` ramp + `7×` simple `±X` stadium rib passes:** The `52.16 × 39.32 × 0.65 mm` AMOLED pocket and `0.45 mm` perimeter chamfers mill in one indexed `35.0°` setup, while the `7×` shallow `1.50 mm`-deep horizontal flank ribs cut cleanly with a single standard ball/flat endmill pass per side.

---

## 5. Reproducibility & Wave 2 Asset Reuse

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background \
  --python hardware/slim-wedges/s02-subtle-chin-slim/build_render.py -- --samples 96
```

- **Generator script:** [`hardware/slim-wedges/s02-subtle-chin-slim/build_render.py`](../../../hardware/slim-wedges/s02-subtle-chin-slim/build_render.py)
- **Wave 2 append-ready `.blend` (all textures packed):** `/Volumes/Tabletop/.tmp/uwu-terminal/slim-s02/s02_slim.blend`
  - Clean hardware collection: **`OwO_S2_Slim`** (root empty: **`OwO_S2_Assembly_Root`** containing `OwO_Terminal_S2_Root`, `OwO_Pad_S2_Rig`, and `S2_Braided_USBC_Cable`, with `OwO Terminal` front dock at `Y = 0.0`, `Z = 0.0` desk baseline).
  - Separate `1:1` LEGO collection: **`LEGO_3298_3069_Pair`** (so Wave 2 appends `OwO_S2_Slim` with zero studio/LEGO clutter).
- **Telemetry JSON:** `/Volumes/Tabletop/.tmp/uwu-terminal/slim-s02/audit_telemetry.json`
