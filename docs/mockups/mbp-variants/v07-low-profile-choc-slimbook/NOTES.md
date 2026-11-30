# Mini MacBook Pro Variation `v07` — "Ultra-Thin Low-Profile Pocket MacBook (3.0\" Screen, 21.6 mm Closed)"

**Concept:** Solves the "thick mechanical laptop" problem by switching the detachable **`OwO Pad`** from tall full-height 5-pin MX switches (`~27.8 mm` keycap height) to **hot-swap low-profile Kailh Choc / Gateron Low-Profile quiet tactile switches** tucked into a `2.3 mm` recessed keyboard well (`14.8 mm` deck, `14.95 mm` keycap rim, `14.70 mm` finger dish). Paired with a razor-thin **`6.0 mm`** CNC Space Black aluminum display lid housing a **`3.0" 16:10` edge-to-edge OLED**, the entire docked Space Black Mini MacBook Pro folds shut to an ultra-sleek, MacBook-Air-proportioned **`78.0 × 52.2 × 21.6 mm`** pocket footprint (`1.49:1` golden laptop planform, nearly identical to a 1:4 scale 14" MacBook Pro).

- **Generator Script:** [`hardware/mockups/mbp-variants/v07-low-profile-choc-slimbook/build_mockup.py`](../../../../hardware/mockups/mbp-variants/v07-low-profile-choc-slimbook/build_mockup.py)
- **Renders (`1280×720` PNG, Blender 5.2.1 LTS Cycles Metal GPU, 64 spp + denoised, AgX Medium High Contrast):**
  1. [`01-open-docked.png`](./01-open-docked.png) — Hero front-left 3/4 view open at `110°` (`20°` reclined), glowing `3.0" 16:10` pure-black OLED (`( ^ ◡ ^ )`, minimal macOS menu bar, `OwO SLIM • 3.0" LP`), ultra-slim low-profile matte-black PBT keycaps with crisp per-key backlight halos, dual micro-drilled top speaker grilles, thin satin-brass belly reveal, and smoky cyan RGB Diffuser Rim.
  2. [`02-folded-closed.png`](./02-folded-closed.png) — **Folded shut (`21.6 mm` total height)** twin-unit studio view showcasing the front thumb scoop, debossed glossy `OwO` top lid emblem, continuous dock seam, satin-brass plinth, standby RGB glow, and rear companion revealing the twin recessed USB-C ports, 4-slot rear acoustic micro-vent, and black anodized hinge barrel.
  3. [`03-hand-scale.png`](./03-hand-scale.png) — Elevated 3/4 ergonomic view with verified 50th-percentile medium adult right hand (`MediumRightHand`) resting Index, Middle, and Ring fingertips cleanly on the 3 low-profile keycaps (`0` desk collisions, `0` shell/keycap penetrations).

---

## 1. Exact Open & Closed Dimensions

| Assembly / Metric | Width (`X`) | Depth (`Y`) | Height (`Z`) | Key Details |
|---|---:|---:|---:|---|
| **`OwO Pad`** *(Front Low-Profile Keyboard Deck)* | **`78.0 mm`** | **`26.0 mm`** (`Y = -26.0 → 0.0`) | **`14.8 mm`** deck (`14.0 mm` chassis above `0.8 mm` feet; `14.95 mm` keycap rim / `14.70 mm` dish) | `R5.0 mm` front corners, `R0.8 mm` rear seam corners, `0.8 mm` silicone feet, `2.2 mm` satin C360 brass belly (`Z = 0.8–3.0 mm`), `1.6 mm` smoky PC RGB Diffuser Rim (`Z = 3.0–4.6 mm`), `60.2 × 19.4 × 2.3 mm` recessed keyboard well, `19.0 × 3.0 mm` front thumb scoop, standalone rear USB-C at `X = -26.8 mm` |
| **`OwO Terminal` Rear Base** | **`78.0 mm`** | **`26.2 mm`** (`Y = 0.0 → +26.2`) | **`14.8 mm`** deck (`14.0 mm` chassis above `0.8 mm` feet) | 100% coplanar brass plinth + RGB Diffuser Rim across dock seam; front 4-pin gold `Mill-Max` pogo dock + `Ø5.0 × 2.0 mm` N52 magnets (`X = ±15.5 mm, Z = 9.7 mm`); twin rear USB-C ports (`X = ±21.5 mm, Z = 9.3 mm`); central 4-slot rear vent; dual micro-drilled top speaker grilles |
| **Clamshell Hinge Barrel** | **`54.0 mm`** | **`Ø6.0 mm`** (`Y_pivot = +23.0 mm`) | `Z_pivot = 15.60 mm` | Nestled in a `56.0 mm` CNC clutch bay with `1.6 mm` rear-top clearance bevel so the `6.0 mm` lid articulates cleanly from `0°` (closed) to `120°` open with zero chassis interference |
| **Razor-Thin Display Lid** | **`78.0 mm`** | **`6.0 mm` thin** | **`49.0 mm`** along lid | Hollow `0.76 mm` matte-black elastomer perimeter gasket seals flush onto the `14.8 mm` deck perimeter when closed while holding cover glass at `Z = 15.35 mm` (**`+0.40 mm` safe air gap** above the `14.95 mm` keycap tops) |
| **Combined — FOLDED CLOSED (`0°`)** | **`78.0 mm`** | **`52.2 mm`** | **`21.6 mm`** (`20.8 mm` body ex. feet) | Lid front edge (`23.0 − 49.0 = -26.0 mm`) aligns flush to `0.0 mm` with `OwO Pad` front edge; true pocket-MacBook `1.49:1` footprint |
| **Combined — OPEN (`110°`)** | **`78.0 mm`** | **`52.2 mm`** desk base (`71.4 mm` w/ `20°` lid overhang) | **`61.6 mm`** overall | OLED active bottom sits at `Z = 20.1 mm` (**`+5.15 mm` clear** above `14.95 mm` keycaps); completely unobstructed seated viewing angle |

### Display Geometry & Screen-to-Lid Ratio

| Metric | Value | Notes |
|---|---|---|
| **Active OLED Dimensions** | **`64.6 × 40.4 mm`** | Diagonal **`76.2 mm` (`3.00"`)**, aspect ratio **`1.599:1` (`16:10`)** |
| **Active Area** | **`2,609.8 mm²`** (`26.1 cm²`) | **+45% larger display area** than baseline `2.41"` `4:3` `RM690B0` (`1,797.8 mm²`) |
| **Outer Lid Face Area** | **`3,822.0 mm²`** (`78.0 × 49.0 mm` rect; `~3,795 mm²` w/ corner radii) | **`68.3%` screen-to-lid ratio** (`68.8%` corner-adjusted) |
| **Cover Glass Area** | **`3,438.4 mm²`** (`75.0 × 46.0 mm` w/ fillets) | **`75.9%` active-to-glass ratio** (`6.7 mm` L/R total border incl. alu rim, `3.8 mm` top bezel, `4.8 mm` bottom chin) |

### Hand-Scale Ergonomic Verification (`MediumRightHand`, Subsurf Level 2)
- **Wrist / global desk clearance:** `min Z = 8.86 mm` above desk plane (`Z = 0.0 mm`) — **0 desk collisions**, **0 shell/keycap penetrations**.
- **Fingertip contact accuracy** (targeting keycap dish centers at `Y = -12.60 mm, Z = 14.70 mm`, rim `14.95 mm`):
  - **Index (Key 1):** `(-18.97, -12.65, 14.89) mm` (`err = 0.10 mm`, `+0.19 mm` above dish center)
  - **Middle (Key 2):** `(-0.00, -12.43, 14.77) mm` (`err = 0.20 mm`, `+0.07 mm` above dish center)
  - **Ring (Key 3):** `(+19.03, -12.49, 14.79) mm` (`err = 0.14 mm`, `+0.09 mm` above dish center)

---

## 2. Honest Tradeoff: Low-Profile Hot-Swap Sockets vs. Standard 5-Pin MX Ecosystem

Dropping closed thickness from `~34–38 mm` (with tall MX keycaps) down to **`21.6 mm`** is **only physically possible** by abandoning full-height MX switches. That creates a real product tradeoff against the current `AGENTS.md` / `docs/SPEC.md` constraint (`Kailh CPG151101S11` 5-pin MX hot-swap sockets):

| Dimension | **v07 Low-Profile (`Kailh Choc V1/V2` or `Gateron LP 2.0 KS-33`)** | **Baseline Full-Height 5-Pin MX (`Kailh CPG151101S11`)** |
|---|---|---|
| **Vertical Stack (`PCB + Socket + Switch + Cap`)** | **`~10.2–11.5 mm`** total (Choc V1: `5.0 mm` body + `3.0 mm` slim PBT cap + `1.2 mm` PCB + `1.8 mm` socket; Gateron LP KS-33: `~12.2 mm` total) | **`~19.5–21.5 mm`** total (`11.6 mm` switch + `8.6 mm` XDA cap + `1.6 mm` PCB + `1.8 mm` socket) — **`~8.5–10 mm` taller** |
| **Switch Ecosystem & Modding** | **Smaller, fragmented ecosystem.** Choc V1 (Sunset Tactile, Ambients Silent), Choc V2 (MX-cross stem, rare), and Gateron LP 2.0 (KS-33 Banana/Aloe/Chocolate) each have **incompatible PCB footprints & hot-swap sockets** (`PG1350` vs `PG1353` vs `KS-33`). Pick ONE standard permanently at PCB layout. | **Universal 5-pin MX ecosystem:** 1,000+ quiet tactile switches (Boba U4, Durock Shrimp, Zealios, Gateron Baby Kangaroo, WS Silent Tactile) and 100% compatibility with user-owned MX keycap sets. |
| **Keycap Availability** | **Limited.** Choc V1 needs Choc-stem caps (MBK, MCC, LDSA); Choc V2 and Gateron LP 2.0 accept MX-cross stems but still need ultra-low-profile caps (`≤ 4.5 mm`) or the `6.0 mm` lid won't close flat! | **Ubiquitous.** Any MX keycap set (XDA, DSA, Cherry, MT3) works out of the box. |
| **Key Feel & Travel** | Crisp, snappy MacBook-meets-mechanical feel (`2.8–3.0 mm` travel, low wobble); **Kailh Choc V1 Sunset** or **Gateron LP 2.0 (KS-33) Chocolate/Banana** give genuinely satisfying quiet tactility. | Deeper `3.6–4.0 mm` travel and richer thock acoustics. |
| **Recommendation if `v07` is chosen** | Use **Kailh Choc V1 (`CPG135001S30` hot-swap sockets)** spaced at **`19.05 mm` MX pitch** (shipping stock with Kailh Choc Ambient/Sunset quiet tactile + custom matte-black sculpted PBT low-profile caps) to hit the true `14.8 mm` deck / `21.6 mm` closed height cleanly. Requires explicitly updating the `AGENTS.md` / `SPEC.md` 5-pin MX constraint. | Keep 5-pin MX if builder switch/keycap universality outweighs pocket-thin foldability. |

---

## 3. Honest Tradeoff: Thin-Deck Laptop Micro-Speaker Acoustic Volume & PCB Packing

Compressing the rear **`OwO Terminal`** base down to **`78.0 × 26.2 × 14.8 mm`** (matching the `52.2 mm` folded pocket planform) introduces two hard physical constraints:

1. **Acoustic Chamber Volume (`Vb`) — Laptop Micro-Speaker Class (`~7–11 cm³`):**
   - Gross external volume of the rear base (`78.0 × 26.2 × 14.8 mm`): **`~30.2 cm³`**.
   - Gross internal cavity (after `2.0 mm` CNC perimeter walls → `74.0 × 22.2 mm` plan, and `0.8 mm` feet + `2.2 mm` brass + `1.2 mm` top aluminum wall = `4.2 mm` vertical stack → `10.6 mm` max internal Z): **`~17.4 cm³` total internal volume**.
   - After reserving `~6–9 cm³` for the high-density motherboard, dual rear USB-C receptacles (`7.5 mm` deep), front 4-pin pogo header + N52 magnets, and hinge clutch boss, the **honest net sealed acoustic volume is `~7–11 cm³`** — roughly **15× smaller than the `150 cm³` baseline target** in `docs/research/foley-acoustics.md` and **~3× smaller than Concept E (`~26 cm³`)**.
   - **Driver swap required:** Neither the `Ø36 × 18 mm` `PUI AS03604MR-N50-R` nor the `50 × 37 mm` `APR050SO-R` passive radiator can physically fit inside a `10.6 mm`-tall, `22.2 mm`-deep cavity. `v07` must use a **smartphone / ultrabook micro-speaker box** (e.g., `PUI AS02008MR-7-R` `20 × 14 × 4.5 mm` or `Knowles / AAC` `28 × 12 × 4.5 mm` integrated sealed micro-speaker module, `1–2 W` driven by `MAX98357A`).
   - **Acoustic consequence:** High-frequency clarity (`f3 ≈ 420–550 Hz`) will sound clean and crisp for UI clicks, chimes, and voice cues (comparable to a smartphone or ultrathin laptop), with **no low-mid chest warmth below ~350 Hz**.
2. **Motherboard Packing Pressure (`74.0 × 22.2 mm` internal plan):**
   - A standard `ESP32-S3-WROOM-1-N16R8` module (`18.0 × 25.5 mm`) rotated sideways leaves only `4.2 mm` total Y margin across the `22.2 mm` cavity — colliding with the `7.5 mm`-deep rear USB-C ports unless stacked or shifted laterally clear of the USB-C ports (`X ∈ [-14, +14]` between the `X = ±21.5 mm` USB-C ports has `~26 mm` width, so a sideways `25.5 × 18.0 mm` WROOM fits ONLY with zero room behind the front pogo header!).
   - **Practical DFM path:** Either **(a)** switch to the smaller **`ESP32-S3-MINI-1-N8`** (`15.4 × 20.5 mm`, 100% Espressif Tier-1) or bare `ESP32-S3` QFN-56 (`7 × 7 mm`) on a 4-layer HDI board, OR **(b)** stretch the rear base + lid depth by `+8 mm` (`60 mm` closed depth, `78 × 56 × 6 mm` lid) to give comfortable clearance for full `WROOM-1` + `USB2514B` + `CP2102N` + `~18–22 cm³` acoustic box.

---

## 4. Display Sourcing Note (`3.0" 16:10` Edge-to-Edge OLED & Dynamic Hinge FPC)

- **Panel Availability vs. `2.41"` `RM690B0` Baseline:**
  - True off-the-shelf **`3.0" 16:10` (`64.6 × 40.4 mm`) bare QSPI AMOLED panels** are **rare in open catalog distribution** compared to the widely available `2.41"` `600×450` `RM690B0` (`BOE B024JMV-N50-6DP0`) or `2.83"`–`3.1"` AMOLEDs used in handheld retro consoles (e.g., `3.0"` `640×480` / `720×480` or `3.1"` `720×720` / `800×480` Visionox/BOE/EDO AMOLEDs, most of which use **2-lane MIPI-DSI** rather than QSPI).
  - Driving a **MIPI-DSI** `3.0" 16:10` OLED (`~640×400` or `800×500`) from an `ESP32-S3` requires either an **SSD2828 / Solomon QSPI-to-MIPI bridge IC** (adds BOM cost + PCB area) or stepping up to **`ESP32-P4`** (native 2-lane MIPI-DSI, higher cost/new silicon). Conversely, sticking to `ESP32-S3` QSPI favors either a **`2.8"`–`3.0"` high-contrast IPS/OLED QSPI module** or a **semi-custom QSPI AMOLED run** (higher MOQ, typically 1k–3k pcs).
- **Dynamic Folding Hinge FPC Reliability:**
  - Unlike Concept E's fixed-open `108°` bridge, folding **`v07`** flat to `21.6 mm` requires a **true articulating dual-axis friction torque hinge** (`~+$8–$14/unit` custom CNC/MIM miniature clutch) AND a **rolled-annealed dynamic flex cable (RA copper FPC)** rated for 20,000+ hinge cycles (`~+$5–$8/unit` + ZIF interconnect board inside the `6.0 mm` lid) rather than flexing the bare display's rigid polyimide tail directly.
