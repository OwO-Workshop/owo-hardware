# Folding Mini 3-Key MacBook Pro — 8 Design Variations (`v01`–`v08`)

Eight parametric **Blender 5.2.1 LTS Cycles (Apple Silicon Metal GPU)** design explorations (`1280×720` PNG) evolving **Concept E (`05-mini-macbook-pro`)** into a genuinely **flat-folding (`0°` closed ↔ `110°–112°` open)** Space Black 6061 aluminum clamshell with a detachable magnetic **`OwO Pad`** (`3×` hot-swap keys), satin C360 brass **Weighted Base**, and continuous smoky polycarbonate **Diffuser Rim**.

- **Back to main mockups lineup & 1:1 benchmarks:** [`../README.md`](../README.md)
- **Baseline fixed-`108°` Concept E (`05-mini-macbook-pro`):** [`../05-mini-macbook-pro/NOTES.md`](../05-mini-macbook-pro/NOTES.md)
- **Verified `2.41"` `RM690B0` AMOLED spec (`docs/SPEC.md`):** [`../../SPEC.md`](../../SPEC.md)

---

## Side-by-Side Comparison Matrix (`v01`–`v08`)

| # | Name | Display & Aspect | Screen-to-Lid % | Closed (`W × D × H mm`) | Switch Style | Net Acoustic cm³ | Panel Sourcing Status |
|---|---|---|---|---|---|---:|---|
| **v01** | [**Razor-Bezel 2.41" Clamshell**](./v01-ultraslim-bezel-241/NOTES.md) | `2.41"` `4:3` (`48.96 × 36.72 mm`) | **`66.3%`** (`73.5%` rim) | `75.0 × 88.0 × 29.0 mm` | Full 5-pin MX (recessed flush XDA) | `~26–31 cm³` | **Verified RM690B0** |
| **v02** | [**Edge-to-Edge 3.0" 16:10**](./v02-edge-to-edge-30-widescreen/NOTES.md) | `3.0"` `16:10` (`64.6 × 40.4 mm`) | **`71.02%`** | `75.0 × 49.0 × 28.2 mm` | Low-prof/std MX (recessed `7.25 mm` cap) | `~8.5 cm³` | Needs panel verification |
| **v03** | [**3.5" 3:2 Studio Pro**](./v03-35-full-deck-pro/NOTES.md) | `3.5"` `3:2` (`73.5 × 49.0 mm`) | **`70.56%`** | `88.0 × 58.0 × 32.65 mm` | Full-travel MX (stepped recessed XDA) | `~22–25 cm³` | Needs panel verification |
| **v04** | [**Stepped Acoustic-Spine Clamshell**](./v04-stepped-acoustic-deck-30/NOTES.md) | `3.0"` `16:10` (`64.6 × 40.4 mm`) | **`68.3%`** | `78.0 × 125.0 × 36.5 mm` | Proud full-height 5-pin MX XDA (`28.2 mm`) | **`~99.6 cm³`** | Needs panel verification |
| **v05** | [**PowerBook / Air Tapered Wedge**](./v05-powerbook-g4-titanium-wedge/NOTES.md) | `3.1"` `16:10` (`66.8 × 41.7 mm`) | **`65.3%`** | `82.0 × 57.9 × 21.5→28.5 mm` | Recessed low-prof MX (`5.8 mm` cap) | `~14.8 cm³` | Needs panel verification |
| **v06** | [**Stealth Cyberdeck Clamshell**](./v06-thinkpad-cyber-clamshell/NOTES.md) | `2.8"` `4:3` (`56.9 × 42.7 mm`) | **`59.9%`** | `78.0 × 57.0 × 29.8 mm` | 5-pin MX (short `7.6 mm` DSA/XDA) | `~13.8 cm³` | Needs panel verification |
| **v07** | [**Low-Profile Choc SlimBook**](./v07-low-profile-choc-slimbook/NOTES.md) | `3.0"` `16:10` (`64.6 × 40.4 mm`) | **`68.3%`** | `78.0 × 52.2 × 21.6 mm` | Low-profile Kailh Choc / Gateron LP | `~7–11 cm³` | Needs panel verification |
| **v08** | [**Elevated Twin-Barrel Studio**](./v08-tablet-hinge-2in1-studio/NOTES.md) | `3.2"` `4:3` (`65.0 × 48.8 mm`) | **`65.1%`** | `84.0 × 62.6 × 36.2 mm` | Full-height proud 5-pin MX XDA (`28.2 mm`) | `~16–18 cm³` | Needs panel verification |

> **Engineering Highlights:**
> - **Zero Display Risk (`v01`):** Keeps the exact BOM-verified `2.41"` `600×450` `RM690B0` QSPI AMOLED on `ESP32-S3` while boosting screen-to-lid ratio from `44.4%` (`05-mini-macbook-pro`) to **`66.3%`** (`73.5%` inside rim) and clearing the `Ø36 × 18 mm` `PUI AS03604MR-N50-R` inside its `29.0 mm` rear acoustic crown.
> - **Full `~100 cm³` `Dayton DMA45-4` Bass + Proud MX (`v04`):** Only folding variant that keeps full-height proud `28.2 mm` XDA caps AND delivers **`~99.6 cm³`** (`~114.5 cm³` w/ polyfill) net sealed acoustic volume.
> - **True Pocket-Laptop Proportions (`v02`, `v07`):** `v07` hits **`21.6 mm`** closed height by adopting low-profile Choc switches (`~7–11 cm³` micro-speaker), while `v02` keeps `75.0 × 49.0 × 28.2 mm` with the highest **`71.02%`** screen-to-lid ratio.

---

## v01 · Razor-Bezel 2.41" True-Width Clamshell (`v01-ultraslim-bezel-241`)

Keeps the **verified `2.41"` `600×450` `RM690B0` QSPI AMOLED** (`48.96 × 36.72 mm`) while shrinking the lid to `60.0 × 45.5 × 6.5 mm` (`66.3%` screen-to-lid), pulling the hinge `50 mm` forward, and folding `0°` flat (`75.0 × 88.0 × 29.0 mm`) flush with a `60.0 × 40.0 mm` rear acoustic crown (`~26–31 cm³` net, `22.7 mm` internal Z).

- Engineering notes & collision audit: [`./v01-ultraslim-bezel-241/NOTES.md`](./v01-ultraslim-bezel-241/NOTES.md)
- Blender generator script: [`../../../hardware/mockups/mbp-variants/v01-ultraslim-bezel-241/build_mockup.py`](../../../hardware/mockups/mbp-variants/v01-ultraslim-bezel-241/build_mockup.py)

![v01 Razor-Bezel 2.41" — Open Docked](./v01-ultraslim-bezel-241/01-open-docked.png)
![v01 Razor-Bezel 2.41" — Folded Closed](./v01-ultraslim-bezel-241/02-folded-closed.png)
![v01 Razor-Bezel 2.41" — Hand Scale](./v01-ultraslim-bezel-241/03-hand-scale.png)

---

## v02 · Edge-to-Edge 3.0" 16:10 Mini MacBook Pro (`v02-edge-to-edge-30-widescreen`)

Scales the display to a **`3.0"` `16:10` widescreen (`64.6 × 40.4 mm`)** inside a `75.0 × 49.0 × 6.5 mm` lid (**`71.02%`** screen-to-lid ratio, software micro-notch) that folds `100%` flush to `75.0 × 49.0 × 28.2 mm` over recessed `7.25 mm` DSA/XDA MX keycaps, placing twin USB-C ports on the left-rear flank (`~8.5 cm³` racetrack micro-speaker bay). *Needs panel verification (MIPI-DSI → QSPI bridge or `ESP32-P4`).*

- Engineering notes & collision audit: [`./v02-edge-to-edge-30-widescreen/NOTES.md`](./v02-edge-to-edge-30-widescreen/NOTES.md)
- Blender generator script: [`../../../hardware/mockups/mbp-variants/v02-edge-to-edge-30-widescreen/build_mockup.py`](../../../hardware/mockups/mbp-variants/v02-edge-to-edge-30-widescreen/build_mockup.py)

![v02 Edge-to-Edge 3.0" 16:10 — Open Docked](./v02-edge-to-edge-30-widescreen/01-open-docked.png)
![v02 Edge-to-Edge 3.0" 16:10 — Folded Closed](./v02-edge-to-edge-30-widescreen/02-folded-closed.png)
![v02 Edge-to-Edge 3.0" 16:10 — Hand Scale](./v02-edge-to-edge-30-widescreen/03-hand-scale.png)

---

## v03 · 3.5" 3:2 Studio Pro (`v03-35-full-deck-pro`)

Widens the Space Black CNC unibody to `88.0 × 58.0 × 32.65 mm` closed with iconic **250-hole micro-drilled top-firing flank speaker grilles** (`~22–25 cm³` dual-flank acoustic volume), a commanding **`3.5"` `3:2` display (`73.5 × 49.0 mm`, `70.56%` screen-to-lid)** in a `7.0 mm` lid, and a stepped recessed full-travel MX well (`0.85 mm` closed glass clearance). *Needs panel verification (IPS TFT vs. MIPI-DSI AMOLED).*

- Engineering notes & collision audit: [`./v03-35-full-deck-pro/NOTES.md`](./v03-35-full-deck-pro/NOTES.md)
- Blender generator script: [`../../../hardware/mockups/mbp-variants/v03-35-full-deck-pro/build_mockup.py`](../../../hardware/mockups/mbp-variants/v03-35-full-deck-pro/build_mockup.py)

![v03 3.5" 3:2 Studio Pro — Open Docked](./v03-35-full-deck-pro/01-open-docked.png)
![v03 3.5" 3:2 Studio Pro — Folded Closed](./v03-35-full-deck-pro/02-folded-closed.png)
![v03 3.5" 3:2 Studio Pro — Hand Scale](./v03-35-full-deck-pro/03-hand-scale.png)

---

## v04 · Stepped Acoustic-Spine Clamshell (`v04-stepped-acoustic-deck-30`)

Solves proud full-height MX keys + true `~100 cm³` bass together: a `78.0 × 80.0 × 30.0 mm` stepped Space Black acoustic spine houses a real **`Dayton DMA45-4` + `DMA45-PR`** (**`~99.6 cm³`** net sealed volume) while floating the `78.0 × 49.0 × 6.5 mm` **`3.0"` `16:10` lid (`68.3%`)** flat at `36.5 mm` closed with **`1.8 mm` clean air gap** above proud `28.2 mm` XDA keycaps. *Needs panel verification.*

- Engineering notes & collision audit: [`./v04-stepped-acoustic-deck-30/NOTES.md`](./v04-stepped-acoustic-deck-30/NOTES.md)
- Blender generator script: [`../../../hardware/mockups/mbp-variants/v04-stepped-acoustic-deck-30/build_mockup.py`](../../../hardware/mockups/mbp-variants/v04-stepped-acoustic-deck-30/build_mockup.py)

![v04 Stepped Acoustic-Spine — Open Docked](./v04-stepped-acoustic-deck-30/01-open-docked.png)
![v04 Stepped Acoustic-Spine — Folded Closed](./v04-stepped-acoustic-deck-30/02-folded-closed.png)
![v04 Stepped Acoustic-Spine — Hand Scale](./v04-stepped-acoustic-deck-30/03-hand-scale.png)

---

## v05 · PowerBook / Air Tapered Wedge Clamshell (`v05-powerbook-g4-titanium-wedge`)

Fuses a `7.74°` MacBook Air tapered wedge (`82.0 × 57.9 mm`, `21.5 → 28.5 mm` closed) with an exposed **`Ø7.6 × 64.0 mm` brushed satin-brass PowerBook G4 hinge barrel** and a `5.5 mm` ultra-thin lid holding a **`3.1"` `16:10` screen (`66.8 × 41.7 mm`, `65.3%`)** over recessed `5.8 mm` low-profile MX caps (`~14.8 cm³` tapered acoustic bay). *Needs panel verification.*

- Engineering notes & collision audit: [`./v05-powerbook-g4-titanium-wedge/NOTES.md`](./v05-powerbook-g4-titanium-wedge/NOTES.md)
- Blender generator script: [`../../../hardware/mockups/mbp-variants/v05-powerbook-g4-titanium-wedge/build_mockup.py`](../../../hardware/mockups/mbp-variants/v05-powerbook-g4-titanium-wedge/build_mockup.py)

![v05 PowerBook Wedge — Open Docked](./v05-powerbook-g4-titanium-wedge/01-open-docked.png)
![v05 PowerBook Wedge — Folded Closed](./v05-powerbook-g4-titanium-wedge/02-folded-closed.png)
![v05 PowerBook Wedge — Hand Scale](./v05-powerbook-g4-titanium-wedge/03-hand-scale.png)

---

## v06 · Stealth Cyberdeck Clamshell (`v06-thinkpad-cyber-clamshell`)

ThinkPad / cyberdeck chamfered matte-black `78.0 × 57.0 × 29.8 mm` brick with **exposed twin `Ø9.2 mm` satin-brass hinge pods**, CNC flank acoustic vents (`~13.8 cm³` sealed chamber), recessed `7.6 mm` DSA/XDA MX keys, and a tall retro-square **`2.8"` `4:3` display (`56.9 × 42.7 mm`, `59.9%`)**. *Needs panel verification (`2.8"` 4:3 panels are predominantly IPS TFT).*

- Engineering notes & collision audit: [`./v06-thinkpad-cyber-clamshell/NOTES.md`](./v06-thinkpad-cyber-clamshell/NOTES.md)
- Blender generator script: [`../../../hardware/mockups/mbp-variants/v06-thinkpad-cyber-clamshell/build_mockup.py`](../../../hardware/mockups/mbp-variants/v06-thinkpad-cyber-clamshell/build_mockup.py)

![v06 Stealth Cyberdeck — Open Docked](./v06-thinkpad-cyber-clamshell/01-open-docked.png)
![v06 Stealth Cyberdeck — Folded Closed](./v06-thinkpad-cyber-clamshell/02-folded-closed.png)
![v06 Stealth Cyberdeck — Hand Scale](./v06-thinkpad-cyber-clamshell/03-hand-scale.png)

---

## v07 · Ultra-Thin Low-Profile Choc SlimBook (`v07-low-profile-choc-slimbook`)

Breaks the tall MX height limit by adopting **hot-swap low-profile Kailh Choc / Gateron LP switches** inside a `14.8 mm` deck, folding shut with a `6.0 mm` **`3.0"` `16:10` lid (`68.3%`)** to an ultra-pocketable **`78.0 × 52.2 × 21.6 mm`** (`1.49:1` true laptop ratio) with a `~7–11 cm³` ultrabook micro-speaker bay. *Needs panel verification + `SPEC.md` 5-pin MX exception.*

- Engineering notes & collision audit: [`./v07-low-profile-choc-slimbook/NOTES.md`](./v07-low-profile-choc-slimbook/NOTES.md)
- Blender generator script: [`../../../hardware/mockups/mbp-variants/v07-low-profile-choc-slimbook/build_mockup.py`](../../../hardware/mockups/mbp-variants/v07-low-profile-choc-slimbook/build_mockup.py)

![v07 Low-Profile Choc SlimBook — Open Docked](./v07-low-profile-choc-slimbook/01-open-docked.png)
![v07 Low-Profile Choc SlimBook — Folded Closed](./v07-low-profile-choc-slimbook/02-folded-closed.png)
![v07 Low-Profile Choc SlimBook — Hand Scale](./v07-low-profile-choc-slimbook/03-hand-scale.png)

---

## v08 · Elevated Twin-Barrel Hinge Studio (`v08-tablet-hinge-2in1-studio`)

Uses **twin rear CNC Space Black + brushed satin-brass C-gooseneck hinge arms** (`13.21 mm` 2-pivot linkage) to float a **`3.2"` `4:3` display (`65.0 × 48.8 mm`, `65.1%`)** `+12.1 mm` above the `24.0 mm` rear deck when open (`112°`) for zero knuckle occlusion, while folding flat (`84.0 × 62.6 × 36.2 mm`) with `+1.0 mm` clearance over proud `28.2 mm` XDA MX keys (`~16–18 cm³` sealed chamber). *Needs panel verification.*

- Engineering notes & collision audit: [`./v08-tablet-hinge-2in1-studio/NOTES.md`](./v08-tablet-hinge-2in1-studio/NOTES.md)
- Blender generator script: [`../../../hardware/mockups/mbp-variants/v08-tablet-hinge-2in1-studio/build_mockup.py`](../../../hardware/mockups/mbp-variants/v08-tablet-hinge-2in1-studio/build_mockup.py)

![v08 Elevated Twin-Barrel Studio — Open Docked](./v08-tablet-hinge-2in1-studio/01-open-docked.png)
![v08 Elevated Twin-Barrel Studio — Folded Closed](./v08-tablet-hinge-2in1-studio/02-folded-closed.png)
![v08 Elevated Twin-Barrel Studio — Hand Scale](./v08-tablet-hinge-2in1-studio/03-hand-scale.png)
