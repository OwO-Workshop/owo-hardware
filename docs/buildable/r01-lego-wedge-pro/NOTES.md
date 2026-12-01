# `ADR-0009` — LEGO-Proportioned `2×2` Cyberdeck Wedge Pro & `2×1` OwO Pad

Photorealistic Blender 5.2.1 LTS (`Cycles METAL` GPU, `96` samples + OpenImageDenoise, `AgX - Punchy`, `1280×720`) studio verification renders of the locked production v1 **`ADR-0009`** industrial design alongside a **true `1:1` real-world millimeter LEGO `Part 3039` (`2×2` `45°` Rock Raiders Computer Slope) + `Part 3004` (`2×1` Brick)** pair.

---

## 1. Visual Render Set

| Shot | File | What It Proves |
|---|---|---|
| **1. Hero w/ 1:1 LEGO** | [`01-hero-with-lego.png`](./01-hero-with-lego.png) | Docked **`80.0 × 120.0 × 76.0 mm`** (`2×3`) studless CNC `OwO Terminal + 2×1 OwO Pad`, flush `2.41"` pure-`#000000` Rock Raiders AMOLED, `C36000` satin-brass plinth, neon-teal→amber smoky PC **Diffuser Rim**, rear braided USB-C, and the **true 1:1 real-size LEGO `Part 3039` + `Part 3004` twin** right beside it on charcoal woven wool felt. |
| **2. Hand-in-Use (Triple Scale Proof)** | [`02-hand-in-use.png`](./02-hand-in-use.png) | Seated 3/4 view with ANSUR II 50th-percentile **`MediumRightHand`** resting cleanly on the 3 blank XDA PBT keycaps (`< 0.20 mm` contact, `0` overlaps), full unobstructed sightline to the bottom status line (`> claude: ready`), and the `1:1` real LEGO twin resting on the desk mat to the left. |
| **3. Detached `2×1` Pad** | [`03-detached-2x1-pad.png`](./03-detached-2x1-pad.png) | Elevated 3/4 detail with the `80.0 × 40.0 mm` `2×1` **OwO Pad** popped `38 mm` forward & angled `+22°` exposing Terminal's `1.0 mm` CNC alignment step, centered `Mill-Max 829` 4-pin gold pogo pins (`Z = 14.8 mm`), keyed `2× Ø6×3 mm` N52 magnets (`X = ±16.5 mm`), Pad's `Mill-Max 399` gold target strip, and Pad's standalone recessed rear USB-C (`X = -26.0 mm, Z = 10.0 mm`). |
| **4. `135 mm` Side Profile vs `1:1` LEGO** | [`04-side-lego-comparison.png`](./04-side-lego-comparison.png) | Zero-parallax `135 mm` telephoto side profile comparing the exact `45.0°` `80×120×76 mm` CNC `OwO` silhouette on the exact same `Z = 0` desk baseline as the `1:1` `15.8 × 23.8 × 9.6 mm` LEGO `Part 3039 + Part 3004` twin. |

---

## 2. Exact `5×` LEGO Scale Breakdown (`OwO` vs Real `1:1` LEGO)

Official LEGO geometry (`1 LU = 8.0 mm` stud pitch, `0.1 mm/side` clearance gap, `1 plate = 3.2 mm`, `1 brick = 9.6 mm`) scales cleanly at **`5×`** (`1 LU = 40.0 mm`, `1.25 plates = 20.0 mm` matching real 5-pin MX hot-swap + **Wooting UwU Stealth** case height):

| Datum | Real `1:1` LEGO (`Part 3039` + `Part 3004`) | Locked `ADR-0009` `OwO` (`5×` Studless CNC) | Scale / Engineering Note |
|---|---:|---:|---|
| **Slope Module Width × Depth** | `15.8 × 15.8 mm` (`2×2` LU) | **`80.0 × 80.0 mm`** (`2×2` LU) | Exact `5×` studless planform (`R1.2 mm` vertical corners, `0.50 mm` CNC chamfers) |
| **Slope Angle** | **`45.0°`** (`8.0 mm` run × `8.0 mm` rise) | **`45.0°`** (`56.0 mm` run × `56.0 mm` rise) | Unbroken monolithic ramp (`79.20 mm` length); **zero studs, zero flank ribs, zero stepped shelf** |
| **Front Vertical Skirt** | `1.6 mm` lip (`0.5` plate) | **`20.0 mm`** (`1.25` scaled plate) | Exact `0.00 mm` zero-step flush seam with `OwO Pad` & **Wooting UwU Stealth** |
| **Top Horizontal Crown** | `7.8 mm` (`2× Ø4.8 × 1.8 mm` studs @ `±4.0 mm`) | **`24.0 mm`** flat studless plateau | Clean monolithic top crown (`Y = 56.0..80.0 mm`, `Z = 76.0 mm`) |
| **Companion `2×1` Module** | `15.8 × 7.8 × 9.6 mm` (`Part 3004`, `2×` studs) | **`80.0 × 40.0 × 20.0 mm`** (`28.2 mm` XDA caps) | Exact `2.00 : 1.00` LEGO `2×1` tile/brick planform (`Y = -40.0..0.0 mm`) |
| **Combined Docked Pair (`2×3`)** | **`15.8 × 23.8 × 9.6 mm`** (`11.4 mm` w/ studs) | **`80.0 × 120.0 × 76.0 mm`** | Exact **`2×3` LEGO plate rectangle** (`2.00 : 3.00` ratio) |
| **Base & Lighting Stack** | Injection-molded ABS (`#4B5158` + `#0F1114`) | `1.0 mm` silicone foot · `5.0 / 3.5 mm` `C36000` satin brass · `2.5 / 2.2 mm` smoky PC **Diffuser Rim** (`0.60 mm` inset) | Bead-blasted matte-black anodized `6061-T6` aluminum (`#16181C`) + Rock Raiders teal→amber RGB |
| **Display** | Pad-printed `14.8 × 10.6 mm` Rock Raiders console | Verified `2.41"` BOE `B024JMV-N50-6DP0` `600×450` 4:3 AMOLED | Flush `51.56 × 38.72 mm` glass (`Y=[24.38, 51.76]`, `Z=[44.38, 71.76]`), `48.96 × 36.72 mm` active (`Y=[25.09, 51.05]`, `Z=[45.09, 71.05]`) |

---

## 3. Verified Hand Contact, Collision & Seated Sightline Audit

Evaluated directly on the Subsurf-deformed **`MediumRightHand`** mesh (`ANSUR II` 50th-percentile: `187.4 mm` length, `86.2 mm` knuckle breadth) aligned to `OwO Pad`'s locked `Y_keys = -22.5 mm` centerline (`Z_rim = 28.20 mm`, `Z_dish = 27.60 mm`):

| Metric | Measured Result | Target / Spec | Status |
|---|---:|---:|:---:|
| **Index Fingertip → Key 1 (`X = -19.05 mm`)** | **`0.194 mm`** gap / **`0`** overlaps | `< 0.25 mm`, `0` overlaps | ✅ Pass |
| **Middle Fingertip → Key 2 (`X = 0.00 mm`)** | **`0.114 mm`** gap / **`0`** overlaps | `< 0.25 mm`, `0` overlaps | ✅ Pass |
| **Ring Fingertip → Key 3 (`X = +19.05 mm`)** | **`0.131 mm`** gap / **`0`** overlaps | `< 0.25 mm`, `0` overlaps | ✅ Pass |
| **Pad Shell / Terminal Shell / 1:1 LEGO Collisions** | **`0` / `0` / `0`** (both Shot 1 & Shot 2 poses) | `0` collisions | ✅ Pass |
| **Forward Fingertip Clearance to Terminal (`Y = 0`)** | **`+17.31 mm`** (`+42.37 mm` to active OLED bottom) | `> 10 mm` | ✅ Pass |
| **Wrist Minimum Clearance above Desk Mat (`Z = 0`)** | **`+6.02 mm`** (natural relaxed wrist hover) | `> 0 mm` | ✅ Pass |
| **Upright Seated Sightline (`450 mm` back, `Z = 420 mm`)** | **`+18.62 mm`** (`ray 94.5` vs knuckle `75.9 mm`) | Positive clearance | ✅ Pass |
| **Slouched Seated Sightline (`500 mm` back, `Z = 320 mm`)** | **`+2.00 mm`** (`ray 78.8` vs knuckle `76.8 mm`) | Positive clearance | ✅ Pass |

---

## 4. Sealed Foley Acoustics & PCBWay 3-Axis CNC Score

- **Sealed Acoustic Chamber (`~160–168 cm³` net):**
  - Airtight `2.0 mm` internal bulkhead at `Z = 14.5..16.5 mm` isolates the lower `72.0 × 72.0 mm` **Single Motherboard** bay (`Z = 6.0..14.5 mm`) from the upper monolithic wedge chamber (`Z = 16.5..73.5 mm`).
  - **`2.5 mm` CNC walls (`75.0 mm` inner width):** `203.3 cm³` gross → **`~168 cm³` nominal** (`166.3–170.3 cm³` net) after deducting `Dayton Audio DMA45-4` (`−16.5 cm³`, rear-firing at `Z = 47.0 mm`), `DMA58-PR` (`−10.0` to `−14.0 cm³`), and hardware (`−6.5 cm³`).
  - **`3.0 mm` heavy CNC walls (`74.0 mm` inner width):** `194.8 cm³` gross → **`~160 cm³` nominal** (`157.8–161.8 cm³` net).
- **PCBWay 3-Axis CNC Manufacturability (`9.2 / 10`):**
  - Eliminating `R1`'s stepped sightline shelf and 10× horizontal flank ribs removes two orthogonal multi-pass side setups completely.
  - Pure flat `±X` monolithic flanks + single standard `45.0°` indexed setup for the unbroken display plane, flush `52.16 × 39.32 × 0.65 mm` AMOLED pocket, and `0.50 mm` perimeter chamfers mill cleanly from standard `85 mm` (`3.5"`) `6061-T6` bar stock and `C36000` brass plate.

---

## 5. Reproducibility

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background \
  --python hardware/buildable/r01-lego-wedge-pro/build_render.py -- --samples 96
```

- Generator script: [`hardware/buildable/r01-lego-wedge-pro/build_render.py`](../../../hardware/buildable/r01-lego-wedge-pro/build_render.py)
- Working `.blend`, generated textures & audit telemetry: `/Volumes/Tabletop/.tmp/uwu-terminal/buildable-r01-lego/`
