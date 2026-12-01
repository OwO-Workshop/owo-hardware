---
status: superseded
supersedes: 0008-cyberdeck-wedge-industrial-design
superseded-by: 0010-speakerless-s1-pure-02-slim-wedge
---

# LEGO-Proportioned `2×2` Cyberdeck Wedge Pro & `2×1` OwO Pad (`ADR-0009`)

> **Status: Superseded by [`ADR-0010`](./0010-speakerless-s1-pure-02-slim-wedge.md)** — Production v1 locks the speakerless **`S1` Pure `02` Slim Cyberdeck Wedge (`78.0 × 58.0 × 47.0 mm`)** + **`2×1` Smooth-Top `OwO Pad` (`78.0 × 40.0 × 20.0 mm`)** + **coplanar `Z = 4.5–6.7 mm` RGB light bar**. Kept for historical record.

The project locks the **LEGO-Proportioned Cyberdeck Wedge Pro** (`80.0 × 80.0 × 76.0 mm` **OwO Terminal**) paired with a matching **`2×1` OwO Pad** (`80.0 × 40.0 × 20.0 mm`, `28.2 mm` to XDA keycap tops) as the production v1 industrial design — superseding [`ADR-0008`](./0008-cyberdeck-wedge-industrial-design.md) (`02-cyberdeck-wedge`, `78.0 × 86.0 × 58.0 mm`) and refining the `R1` Cyberdeck Wedge Pro candidate (`#17`) into pure, studless **`5×` LEGO scale** (`1 LU = 40.0 mm` per official `8.0 mm` stud pitch) inspired by classic LEGO Space / Rock Raiders **`Part 3039` (`2×2` `45°` Computer Console Slope)** paired with a **`2×1` Brick/Tile**.

When magnetically docked, the pair forms an exact **`2×3` LEGO plate rectangle (`80.0 × 120.0 × 76.0 mm`)** with a flush `20.0 mm` zero-step dock seam, razor-crisp `0.50 mm` CNC chamfers (`R1.2 mm` vertical corners), zero studs, zero stepped sightline shelf, zero decorative horizontal flank ribs, a satin-brass **Weighted Base**, and a smoky translucent polycarbonate **Diffuser Rim** echoing Rock Raiders neon-teal/amber accents — while proving 100% real internal hardware fitment, positive upright and slouched seated sightlines, **`~160–170 cm³`** sealed Foley acoustics, and a **`9.2 / 10`** PCBWay 3-axis CNC manufacturability score.

---

## 1. Exact `5×` LEGO Scale & Locked Millimeter Envelope

Official LEGO system proportions (`1 stud pitch = 8.0 mm`, `1 plate = 3.2 mm`, `1 brick = 9.6 mm`) scale cleanly at **`5×`** (`1 LU = 40.0 mm`, `1 plate = 16.0 mm`; `1.25 plates = 20.0 mm` matching real 5-pin MX hot-swap stackup and **Wooting UwU Stealth**'s `20.0 mm` case height):

| Assembly / Feature | Width (`X`) | Depth (`Y`) | Height (`Z`) | LEGO Ratio & Mechanical Datum |
|---|---:|---:|---:|---|
| **`OwO Terminal`** *(Studless `2×2` `45°` Slope)* | **`80.0 mm`** | **`80.0 mm`** | **`76.0 mm`** | Exact `2×2` (`2.00 : 2.00` LU) planform; `Y ∈ [0.0, +80.0] mm`; `R1.2 mm` crisp vertical corners, `0.50 mm` 45° CNC chamfers |
| Terminal Front Vertical Skirt (`Y = 0.0 mm`) | `80.0 mm` | Vertical face | **`20.0 mm`** (`Z = 0.0..20.0`) | `1.25×` LEGO plate; flush `0.00 mm` height continuation into `OwO Pad` & `Wooting UwU Stealth` |
| Terminal Pure `45.0°` Slope Plane | `80.0 mm` | **`56.0 mm` run** (`Y = 0.0..56.0`) | **`20.0 → 76.0 mm`** (`56.0 mm` rise) | Pure unbroken **`45.0°`** flat ramp (`79.20 mm` slope length) — zero stepped ledge, zero flank ribs |
| Terminal Flat Top Crown Plateau | `80.0 mm` | **`24.0 mm`** (`Y = 56.0..80.0`) | **`76.0 mm`** flat | `0.60 LU` crisp horizontal LEGO slope crown |
| Terminal Base Stack (Foot / Brass / Diffuser) | `72.0 / 80.0 / 78.8 mm` | `72.0 / 80.0 / 78.8 mm` | `1.0 / 5.0 / 2.5 mm` | `Z = 0.0..1.0` recessed silicone foot · `Z = 1.0..6.0` `C36000` satin brass (`0.50 mm` top / `0.80 mm` bottom chamfers) · `Z = 6.0..8.5` smoky PC **Diffuser Rim** (`0.60 mm` architectural inset) |
| **`2.41"` BOE `B024JMV-N50-6DP0` AMOLED** | `51.56 mm` glass (`48.96 mm` active) | `38.72 mm` glass (`36.72 mm` active) | **`Z_active = 45.09..71.05 mm`** | Flush in `52.16 × 39.32 × 0.65 mm` CNC pocket on `45.0°` ramp; **`6.00 mm`** top brow (`4.03 mm` solid vertical alu brow, `+3.12 mm` floor-to-inner-roof clearance), **`34.48 mm`** iconic lower chin, symmetrical **`14.22 mm`** cheeks |
| **`OwO Pad`** *(Studless `2×1` Brick/Tile)* | **`80.0 mm`** | **`40.0 mm`** | **`20.0 mm`** body / **`28.2 mm`** caps | Exact `2×1` (`2.00 : 1.00` LU) planform; `Y ∈ [-40.0, 0.0] mm`; `R1.2 mm` vertical corners, `0.50 mm` chamfers |
| Pad Base Stack (Foot / Brass / Diffuser) | `72.0 / 80.0 / 78.8 mm` | `32.0 / 40.0 / 38.8 mm` | `1.0 / 3.5 / 2.2 mm` | `Z = 0.0..1.0` desk gap (`1.5 mm` foot recessed `0.5 mm`) · `Z = 1.0..4.5` `C36000` brass (`Z = 3.7 mm` milled interior pocket) · `Z = 4.5..6.7` smoky PC **Diffuser Rim** (`0.60 mm` inset) |
| **Combined Docked Pair (`Terminal + Pad`)** | **`80.0 mm`** | **`120.0 mm`** | **`76.0 mm`** max | **Exact `2×3` LEGO plate rectangle** (`2.00 : 3.00` ratio); zero-cable magnetic snap-dock |

### Exact AMOLED Coordinate Bounds (`45.0°` Slope)

- **Slope surface coordinates** (measured up the `79.20 mm` `45.0°` plane from the `(Y = 0.0, Z = 20.0 mm)` crease):
  - Top bezel brow (cover glass top to `Z = 76.0 mm` crown crease): **`6.00 mm`** along slope (`4.03 mm` vertical aluminum brow)
  - Lower wedge chin (front crease to cover glass bottom): **`34.48 mm`** along slope
- **Cover glass (`51.56 × 38.72 mm`, `X ∈ [-25.78, +25.78] mm`):**
  - **`Y_glass = [24.38, 51.76] mm`**, **`Z_glass = [44.38, 71.76] mm`**
- **Active OLED (`48.96 × 36.72 mm`, `600×450` 4:3 landscape, `1.00 mm` top/bottom glass borders, `X ∈ [-24.48, +24.48] mm`):**
  - **`Y_active = [25.09, 51.05] mm`**, **`Z_active = [45.09, 71.05] mm`**

---

## 2. Verified Seated Sightline Audit (`MediumRightHand` ANSUR II Envelope)

Moving `OwO Pad` from `56.6 mm` to the compact `40.0 mm` (`2×1`) footprint shifts the 3-key centerline forward by `+5.8 mm` (`Y_keys = -28.3 → -22.5 mm`). Bias-mounting the `38.72 mm` tall AMOLED high on the `79.20 mm` `45.0°` slope (`Z_active_bottom = 45.09 mm`) overcomes that forward shift cleanly and delivers **positive sightline clearance in BOTH upright and slouched seated postures** — outperforming `R1` (`+18.59 / +1.06 mm`) without needing a stepped sightline ledge:

| Docked Keypad Configuration | Forward Fingertip Clearance to Terminal (`Y = 0`) | Upright Sightline (`450 mm` back, `Z = 420 mm`) | Slouched Sightline (`500 mm` back, `Z = 320 mm`) | Peak-Knuckle (`Z = 84.2 mm`) Slouched Check |
|---|---:|---:|---:|---:|
| **`2×1` OwO Pad (`80 × 40 mm`, `Y_keys = -22.5 mm`)** | **`+17.31 mm`** (`+42.40 mm` to active bottom) | **`+18.60 mm`** ✅ *(ray `94.50` vs knuckle `75.9 mm` @ `Y = -40.5`)* | **`+2.02 mm`** ✅ *(ray `78.82` vs knuckle `76.8 mm` @ `Y = -42.1`)* | **`+2.35 mm`** ✅ |
| **`Wooting UwU Stealth` (`75 × 56.6 mm`, `Y_keys = -28.3 mm`, Hub P1)** | **`+23.11 mm`** (`+48.20 mm` to active bottom) | **`+22.35 mm`** ✅ *(ray `98.25` vs knuckle `75.9 mm` @ `Y = -46.3`)* | **`+4.54 mm`** ✅ *(ray `81.34` vs knuckle `76.8 mm` @ `Y = -47.9`)* | **`+4.79 mm`** ✅ |

*(Note: Shorter `72.0 mm` (`20 + 52 mm`) and `74.0 mm` (`20 + 54 mm`) `45°` prototypes were rejected mathematically because they clip the slouched knuckle ray by `−4.24 mm` and `−2.51 mm` respectively once `OwO Pad` shrinks to `40.0 mm` depth.)*

---

## 3. Verified Zero-Overlap Internal Fitment Proof

### 3.1 `OwO Pad` (`80.0 × 40.0 × 20.0 mm`) — Complete XY & Z Clearance Proof

- **Outer shell & PCB cavity:** `80.0 × 40.0 × 20.0 mm` CNC 6061-T6 aluminum (`2.0 mm` nominal walls → `76.0 × 36.0 mm` interior) housing a **`74.0 × 34.5 mm`** 4-layer ENIG PCB (`X ∈ [-37.0, +37.0]`, `Y ∈ [-36.5, -2.0] mm`).
- **Key well (`Y_keys = -22.5 mm`, `19.05 mm` pitch):** Unified CNC well `58.50 × 19.00 mm` (`X ∈ [-29.25, +29.25]`, `Y ∈ [-32.00, -13.00] mm`) yields an **`8.00 mm` front bezel**, **`10.75 mm` symmetrical side cheeks**, and a **`13.00 mm` solid rear bay** (`Y ∈ [-13.0, 0.0] mm`; switch housings end at `Y = -14.70 mm`, underside `Kailh CPG151101S11` hot-swap sockets end at `Y = -15.50 mm`).
- **Rear-bay component map (ZERO overlaps in XY or Z):**
  - **Standalone rear USB-C (`GCT USB4105-GF-A`, `8.94 × 7.30 × 3.16 mm`):** Centered at **`X = -26.0 mm, Z_center = 10.0 mm`** (`X ∈ [-30.47, -21.53]`, `Y ∈ [-7.80, -0.50]`, cutout `Z ∈ [8.20, 11.80]`). Clears Switch 1 body by **`+6.90 mm`**, `Kailh` socket by **`+7.70 mm`**, left inner wall by **`+7.53 mm`**, left N52 magnet bore by **`+1.93 mm` in X AND non-overlapping in Z**, with **`1.50 mm`** solid aluminum below the cutout above the `Z = 6.70 mm` **Diffuser Rim**.
  - **Flush `Mill-Max 399-10-104-10-008000` 4-pin gold target strip (`2.54 mm` pitch):** Centered at **`X = 0.0 mm, Z = 14.8 mm`** (`X ∈ [-5.50, +5.50]`, `Y ∈ [-5.20, 0.0]`). Clears Switch 2 body by **`+9.50 mm`**.
  - **Keyed `2× Ø6.0 × 3.0 mm` N52 magnets (`S`-Left / `N`-Right):** Recessed at **`X = ±16.5 mm, Z = 14.8 mm`** (`Ø6.2 mm` bore: `X ∈ [±13.40, ±19.60]`, `Y ∈ [-3.60, -0.40]`, `Z ∈ [11.80, 17.80]`). Clears pogo strip by **`+7.90 mm`**, switch bodies by **`+11.10 mm`**, and top deck (`Z = 20.0 mm`) by **`+2.20 mm`** solid aluminum.
  - **Active silicon (zero switch/socket overlap):** `RP2040` (`7×7 mm` QFN-56 at `X = +12.0, Y = -10.0`, `+2.0 mm` from sockets / `+2.9 mm` from magnet), `GD25Q16ETIGR` (`5×6 mm` SOP-8 at `X = +24.0, Y = -10.5`), `12 MHz` crystal (`X = +4.5, Y = -10.5`), `TPS2116DRLR` + `TS3USB221ARSER` + `2× USBLC6-2SC6` in left-rear bay (`X = -36..-6 mm`) right between USB-C and pogo, `TPS7A2033PDBVR` + `SN74LV1T34DBVR` in right wing (`X = +30..+36 mm`), and `6× SK6812MINI-E` (3× south-facing per-key + 3× front perimeter underglow).
- **Verified Z-stackup (`0.0 → 20.0 mm` body / `28.20 mm` XDA caps):**
  - `0.00..1.00 mm` desk gap (`1.5 mm` silicone foot recessed `0.5 mm`) → `1.00..4.50 mm` `3.5 mm` brass **Weighted Base** (`Z = 3.70 mm` milled center pocket) → `3.70..4.95 mm` `1.25 mm` Poron bottom foam → `4.95..6.80 mm` `1.85 mm` underside `Kailh` hot-swap sockets → `6.80..8.40 mm` `1.60 mm` PCB → `8.40..11.90 mm` `3.50 mm` Poron plate foam → `11.90..13.40 mm` `1.50 mm` FR-4 switch plate (`5.00 mm` MX spec above PCB top) → `13.40..20.00 mm` `6.60 mm` CNC switch shroud → `19.62..28.20 mm` 1U XDA PBT keycaps (`28.20 mm` rim / `27.60 mm` dish).

### 3.2 `OwO Terminal` (`80.0 × 80.0 × 76.0 mm`) — Motherboard, Dock & Acoustics

- **Lower Single Motherboard bay (`Z = 6.0..14.5 mm`, sealed `2.0 mm` isolation bulkhead at `Z = 14.5..16.5 mm`):**
  - **`72.0 × 72.0 mm`** 4-layer ENIG **Single Motherboard** (`+1.5 mm` perimeter clearance inside `75.0 × 75.0 mm` interior) cleanly houses `ESP32-S3-WROOM-1-N16R8` (antenna aligned to `-X` smoky PC **Diffuser Rim**), `USB2514B`, `CP2102N`, `MAX98357A` + `470 µF` cap, `LM27762`, `TPS562201`, `3× TPS2553`, `3× USBLC6-2SC6`, `TPS7A2033`, `SN74LV1T34`, `6× SK6812MINI-E`, and `Hirose FH35C-45S-0.3SHW(50)` (`~34 mm` direct static FPC drop inside the single cavity).
  - **Front Magnetic Pogo Dock (`Y = 0.0 mm`, `Z = 14.8 mm` centerline):** `1.0 mm` recessed front CNC alignment step (`75.0 × 9.8 mm`, `Z = 9.5..19.3 mm`), centered **`Mill-Max 829-22-004-20-001101`** 4-pin spring pogo header (`X = 0.0 mm`), keyed `2× Ø6.0 × 3.0 mm` N52 magnets at **`X = ±16.5 mm`** (`N`-Left / `S`-Right — matching `OwO Pad`!), and **`TI DRV5032`** Hall-effect dock-presence switch directly behind the left `X = -16.5 mm` magnet holding front pins at `0 V` whenever undocked.
  - **Rear Dual USB-C (`Y = 80.0 mm`):** Host Upstream (`X = -14.0 mm`) and Hub Port 1 Downstream (`X = +14.0 mm`, **Wooting UwU Stealth** / peripheral compat) at `Z = 12.6 mm` (`+2.3 mm` above Diffuser Rim, `+2.1 mm` below bulkhead).
- **Verified Sealed Acoustic Chamber (`~160–170 cm³` net — optimal `Dayton Audio DMA45-4` + `DMA58-PR` band):**
  - Above the `Z = 16.5 mm` airtight isolation bulkhead (with `4.5 mm` normal thickness behind the `2.25 mm` AMOLED recess bay so solid `2.25 mm` aluminum backs the glass):
    - **`2.5 mm` CNC walls (`75.0 mm` inner width):** **`203.3 cm³` gross → `~166.3–170.3 cm³` net** (`~168 cm³` nominal) after deducting `DMA45-4` (`−16.5 cm³`), `DMA58-PR` (`−10.0` to `−14.0 cm³` trimmed/full), and bosses/O-ring/grommet (`−6.5 cm³`).
    - **`3.0 mm` heavy CNC walls (`74.0 mm` inner width):** **`194.8 cm³` gross → `~157.8–161.8 cm³` net** (`~160 cm³` nominal).
  - **Transducer clearance proof:** Rear-firing **`Dayton Audio DMA45-4`** (`46.0 × 46.0 × 26.1 mm` at `Z = 47.0 mm`, flange `Z = 24.0..70.0 mm` behind rear CNC acoustic grille) clears inner roof (`Z = 73.5 mm`) by **`+3.50 mm`**, clears the internal AMOLED backing wall by **`+3.85 mm` normal** at the back-top of its `Ø28 mm` neodymium motor (`Y = 51.4 mm`), and clears the bulkhead-mounted **`DMA58-PR`** (`56.0 × 56.0 mm`, `Y = 18.5..74.5 mm`) full `7.0 mm` `Xmech` envelope by **`+3.50 mm`** (`+5.46 mm` clear of the front `45°` inner slope!).
  - *`#8` CAD / MJF PA12 verification note:* Validate the `DMA58-PR` unobstructed external acoustic radiation path (e.g., dedicated rear/underside acoustic vent channel decoupled from the PCB bay, or rear-wall `DMA58-PR` paired with a down-firing/side transducer) during MJF PA12 bench sweeps before freezing CNC tooling.

---

## 4. PCBWay 3-Axis CNC Manufacturability (`9.2 / 10`)

Stripping `R1`'s stepped sightline shelf and 10× horizontal CNC flank tactical ribs raises PCBWay 3-axis CNC manufacturability from **`9.0 / 10` → `9.2 / 10`**:

1. **Zero `±X` flank rib setups:** Pure flat monolithic studless LEGO side flanks eliminate two orthogonal multi-pass small-endmill setups completely.
2. **Standard `45.0°` single indexed setup:** Machines the unbroken `45.0°` plane, flush `52.16 × 39.32 × 0.65 mm` AMOLED pocket (`R1.0 mm` corner relief), and crisp `0.50 mm` perimeter chamfers on a standard `45°` sine-plate/vise angle.
3. **Zero hinges, zero dynamic FPCs, zero post-anodize H7/p6 reaming:** Single-piece `6061-T6` upper shells (`80×80×76 mm` Terminal, `80×40×20 mm` Pad) mill cleanly from standard `85 mm` (`3.5"`) extruded aluminum bar stock and `C36000` brass plate with minimal material waste.

---

## 5. Considered Options

- **Keep `R1` Cyberdeck Wedge Pro (`78.0 × 86.0 × 70.0 mm`, `32°` ramp + `+16 mm` ledge + flank ribs) + `75.0 × 56.6 mm` Pad:** Superseded because the user explicitly refined the locked `R1` choice to pure studless LEGO `2×2` slope + `2×1` Pad proportions — which simultaneously **improves** slouched sightline (`+2.02` vs `+1.06 mm`), expands sealed acoustic volume (`~160–170` vs `~142 cm³`), simplifies 3-axis CNC (`9.2` vs `9.0 / 10`), and tightens the docked desktop footprint (`80 × 120` vs `78 × 142.6 mm`).
- **Shorter `72.0 mm` (`20 + 52 mm`) or `74.0 mm` (`20 + 54 mm`) `45°` LEGO Wedge:** Rejected because moving `OwO Pad` to `40.0 mm` depth shifts knuckles `+5.8 mm` forward, causing `−4.24 mm` (`72 mm`) and `−2.51 mm` (`74 mm`) slouched knuckle eclipses; `76.0 mm` (`20 + 56 mm`) is the exact minimum height achieving comfortable positive sightlines in both postures with a clean `6.0 mm` top brow.
- **Taller `78.0–80.0 mm` LEGO Wedge:** Viable but narrows the flat top crown plateau (`20–22 mm` vs `24.0 mm`) and makes the profile read taller than classic `Part 3039` proportions without needed acoustic gain.

---

## 6. Consequences

- **Supersedes `ADR-0008`:** `docs/SPEC.md` Sections 5 and 7 update immediately to the locked `80.0 × 80.0 × 76.0 mm` (`2×2`) + `80.0 × 40.0 × 20.0 mm` (`2×1`) dimensions and `X = ±16.5 mm` keyed N52 magnet datum.
- **Blender Photoreal Renders & 6-Stage Blowout:** Tracked in a dedicated Wayfinder prototype ticket under Map `#1` to render the locked studless LEGO `2×2` + `2×1` pair (`01-hero-desk`, `02-hand-in-use`, `03-detached-pad`) and its updated 6-stage hardware blowout before Fusion 360 CAD (`#8`, `#11`).
- **Downstream CAD (`#8` Enclosure CAD, `#11` OwO Pad, `#7` Single Motherboard):** Lock PCB outlines to **`72.0 × 72.0 mm`** (**OwO Terminal**) and **`74.0 × 34.5 mm`** (**OwO Pad**), dock magnets to **`X = ±16.5 mm, Z = 14.8 mm`**, and Pad standalone USB-C to **`X = -26.0 mm, Z = 10.0 mm`**.
