# Mini 3-Key MacBook Pro Variation `v02` — "Edge-to-Edge 3.0\" 16:10 Mini MacBook Pro"

True miniature 14" MacBook Pro screen-to-body ratio right at the `75.0 mm` UwU-class width (`78 mm` envelope), scaling the display up to a **3.0" 16:10 widescreen OLED (`64.6 × 40.4 mm` active area)** inside a **`75.0 × 49.0 × 6.5 mm`** razor-bezel Space Black CNC aluminum lid that folds **100% flush and flat** over a recessed 3-key detachable `OwO Pad` unibody.

## Visual Renders (Blender 5.2.1 LTS • Cycles METAL • AgX Medium High Contrast)

| View | File | Highlights |
|---|---|---|
| **1. Open Docked (110°)** | [`01-open-docked.png`](01-open-docked.png) | Hero 3/4 open at `110°`, huge pure-black `3.0" 16:10` OLED (`64.6 × 40.4 mm`), macOS menu bar + software micro-notch illusion, glowing cyan/white `OwO` face + side terminal widget + `"OwO v02 • 3.0\" 16:10"`, recessed flush 3-key MX well, micro-drilled top speaker grilles, smoky RGB Diffuser Rim, satin-brass Weighted Base. |
| **2. Folded Closed (0°)** | [`02-folded-closed.png`](02-folded-closed.png) | 100% flush shut `75.0 × 49.0 × 28.2 mm` Space Black monolith, seamless debossed glossy-on-matte `OwO` emblem on top lid, front MacBook thumb scoop, twin left-rear flank USB-C ports peeking cleanly, standby smoky cyan RGB Diffuser Rim glow. |
| **3. Hand Scale (50th-pct)** | [`03-hand-scale.png`](03-hand-scale.png) | Elevated 3/4 with verified 50th-percentile medium adult right hand (`MediumRightHand`), Index/Middle/Ring fingertips kissing the 3 recessed MX keycaps (`+0.17 / +0.07 / +0.09 mm` gap, `0` desk/chassis collisions). |

---

## Exact Dimensions & Screen-to-Lid Metrics

| Dimension / Metric | `v02` Edge-to-Edge 3.0" 16:10 | Concept E Baseline (`2.41"` 4:3) | Delta |
|---|---:|---:|---|
| **Shared unibody width (`X`)** | **`75.0 mm`** | `75.0 mm` | Same UwU-class width |
| **Closed footprint (`W × D`)** | **`75.0 × 49.0 mm`** (`1.53:1`) | `75.0 × 118.6 mm` (non-folding) | `-69.6 mm` depth (pocketable!) |
| **Closed height (`Z`, 0° shut)** | **`28.2 mm`** (`21.5` base + `0.18` gasket + `6.5` lid) | N/A (fixed `108°`) | 100% flush clamshell |
| **Open envelope (`110°`, `W × D × H`)** | **`75.0 × 61.6 × 64.8 mm`** | `75.0 × 118.6 × 75.0 mm` | Lower, tighter desk footprint |
| **Lid dimensions (`W × H × T`)** | **`75.0 × 49.0 × 6.5 mm`** | `75.0 × 54.0 × 7.5 mm` | `-1.0 mm` thinner, `-5.0 mm` shorter |
| **Active display area** | **`64.6 × 40.4 mm`** (`76.19 mm` / `3.00"` diag, `16:10`) | `48.96 × 36.72 mm` (`2.41"`, `4:3`) | **`+45.2%` active area** |
| **Bezels (L/R × T/B)** | **`5.2 mm` sides × `4.3 mm` top/bottom** | `13.0 mm` sides × `8.6 mm` T/B | Razor-bezel MacBook look |
| **Screen-to-lid area ratio** | **`71.02%`** (`2609.8 / 3675.0 mm²`) | `44.39%` (`1797.8 / 4050.0 mm²`) | **`+26.6 pp`** |
| **OwO Pad (front detachable deck)** | **`75.0 × 24.5 × 21.5 mm`** | `75.0 × 56.6 × 20.0 mm` | Flush key well (`-0.25 mm` rim clearance) |
| **OwO Terminal (rear hub/acoustic deck)** | **`75.0 × 24.5 × 21.5 mm`** | `75.0 × 62.0 × 24.0 mm` | Compact rear hub + folding clutch |

### Vertical Stack Breakdown (`Z` from desk plane)
- **Silicone feet:** `0.0 -> 1.0 mm` (`1.0 mm`)
- **Satin C360 Brass Weighted Base:** `1.0 -> 4.3 mm` (`3.3 mm` visible plinth; stepped internal recess to `Z = 3.2 mm` under the hot-swap sockets)
- **Smoky Polycarbonate RGB Diffuser Rim:** `4.3 -> 6.5 mm` (`2.2 mm`, continuous across Pad & Terminal)
- **Space Black CNC 6061 Aluminum Unibody:** `6.5 -> 21.5 mm` (`15.0 mm` wall height)
- **Recessed Flush MX Key Well (`OwO Pad`):** `58.8 × 19.6 mm`, floor at `Z = 13.8 mm` (`7.7 mm` recessed). Houses 3× Kailh `CPG151101S11` 5-pin hot-swap sockets (`Z = 3.5..5.35`), `1.6 mm` FR4 PCB (`5.35..6.95`), low-profile/standard MX switches, and sculpted `7.25 mm` DSA/XDA MX-stem PBT keycaps (`Z = 14.0..21.25 mm`, concave finger dish at `Z = 20.85 mm` — **`0.25 mm` below the `21.5 mm` aluminum deck** so the flat cover glass clears all 3 keycaps cleanly when folded shut).
- **Closed Lid Stack (`0°`):** `0.18 mm` elastomer gasket + `6.50 mm` CNC aluminum lid = **`28.18 mm` (`~28.2 mm`)** total closed height.

---

## Honest Engineering Trade-Offs & Verification Notes

### 1. Display Sourcing & Interface Verification (Beyond `RM690B0`)
- **Baseline constraint vs. `v02` exploration:** The v1 `docs/SPEC.md` baseline specifies the `2.41"` `600×450` (4:3) **`RM690B0` QSPI AMOLED**, which interfaces cleanly over 4-lane QSPI directly from the `ESP32-S3-WROOM-1-N16R8`.
- **What `v02` requires if pursued:** A true **`3.0"` `16:10` widescreen (`64.6 × 40.4 mm`)** panel is **NOT** a drop-in `RM690B0` part. Moving to a `3.0"` `16:10` AMOLED or high-contrast IPS panel requires new panel sourcing and interface verification:
  - Most commodity `3.0"` widescreen (`480×800` / `640×400` / `854×480`) panels use **MIPI-DSI (2-lane)** or **16/18-bit RGB parallel** rather than QSPI.
  - `ESP32-S3` lacks native MIPI-DSI hardware (unlike `ESP32-P4`), so driving a MIPI-DSI `3.0"` panel would require either a **QSPI-capable `3.0"` AMOLED/IPS** (must verify active supply & 3+ year Tier-1 longevity), an **SPI/RGB-to-DSI bridge IC** (adds BOM cost and PCB area), or migrating the MCU to **`ESP32-P4` + co-processor** if MIPI-DSI is mandatory.
  - The subtle **micro-notch** at top center is a **100% software OLED bezel illusion** rendered inside the active `16:10` canvas — zero custom notched glass tooling or physical camera module needed.

### 2. Acoustic Chamber Volume (`~8.5 cm³` Compact Trade-Off)
- Shrinking `OwO Terminal`'s rear deck depth from `62.0 mm` (Concept E) down to **`24.5 mm`** (`75.0 × 24.5 × 21.5 mm`) so the `49.0 mm` lid folds **100% flush** gives a total internal Terminal cavity of `~19.8 cm³` (`70.0 × 19.5 × 14.5 mm`).
- After reserving space for the `ESP32-S3-WROOM-1` (`25.5 × 18.0 mm`, rotated lengthwise along `X`), `USB2514B`, `CP2102N`, `MAX98357A`, twin left-rear USB-C receptacles, and front pogo dock header, the remaining sealed **acoustic chamber volume is `~8.5 cm³`**.
- **Driver consequence:** A circular `30–40 mm` high-excursion woofer will **not** fit inside a `19.5 mm` internal Y-depth. Instead, `v02` requires a **compact high-excursion laptop racetrack micro-speaker (`28 × 14 mm` or `24 × 15 mm`, e.g., Knowles/PUI Audio) paired with a matching `28 × 14 mm` mini passive radiator** venting through the rear stadium slots and top micro-drilled grilles. Bass extension will be noticeably lighter than a deeper `~35–45 cm³` chamber (`62 mm` non-folding base).

### 3. Real Folding Hinge & Dynamic FPC Flex Routing
- Unlike Concept E's rigid fixed-angle `108°` bridge stalk (zero moving flex), `v02` uses a **real `0°–110°` friction-torque clamshell hinge** (`Ø6.4 × 50.0 mm` black-anodized clutch barrel centered at `Y = +22.0 mm, Z = 20.1 mm`, pivot at `Y = +23.2 mm, Z = 21.68 mm`).
- **Dynamic flex cable requirement:** Display power + high-speed data (QSPI or MIPI-DSI) must route through a **rolled-annealed copper (RA-Cu) polyimide dynamic FPC** looped cleanly inside the hollow `Ø6.4 mm` clutch barrel (`≥1.5 mm` bend radius, rated `≥20,000` open/close cycles, with EMI shielding tape over differential pairs).
- **Port placement synergy:** Placing the twin recessed USB-C ports (Host Upstream + Hub Port 1 Downstream) on the **left-rear flank** (`X = -37.5 mm`, `Y = +6.2 mm` and `+16.4 mm`, `10.2 mm` pitch — authentic 14" MacBook Pro left-flank Thunderbolt layout) keeps the entire `+Y` rear spine unobstructed for the full-width folding hinge clutch and rear passive-radiator acoustic slots. Note that a rear-docked Wooting UwU cable exits from the left-rear flank rather than dead-center rear.

### 4. Hand-Scale Verification (`03-hand-scale.png`)
Evaluated directly on the Subsurf level-2 deformed `MediumRightHand_Mesh` (50th-percentile ANSUR II adult right hand):
- **Index fingertip (Key 1):** `min Z = 21.02 mm` → **`+0.17 mm`** gap to `20.85 mm` keycap dish
- **Middle fingertip (Key 2):** `min Z = 20.92 mm` → **`+0.07 mm`** gap to `20.85 mm` keycap dish
- **Ring fingertip (Key 3):** `min Z = 20.94 mm` → **`+0.09 mm`** gap to `20.85 mm` keycap dish
- **Lowest wrist point:** `Z = 5.68 mm` (`0` desk collisions)
- **Front aluminum lip clearance (`Z = 21.50 mm`):** `min Z = 23.05 mm` (`+1.55 mm` air gap)
- **Total collisions:** `0` desk, `0` Pad rim, `0` Terminal/lid collisions.

---

## Reproducibility
Regenerate all 3 Cycles METAL renders (1280×720, 64 samples + denoising, AgX Medium High Contrast):
```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --python hardware/mockups/mbp-variants/v02-edge-to-edge-30-widescreen/build_mockup.py
```
