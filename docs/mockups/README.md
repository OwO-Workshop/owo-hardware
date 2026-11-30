# OwO Terminal + OwO Pad — Blender 3D Mockups & Ergonomic Scale Study

Millimeter-accurate **Blender 5.2.1 LTS Cycles (Apple Silicon Metal GPU)** industrial-design mockups, clean-room **Wooting UwU Stealth** 1:1 reference model, and **50th-percentile medium adult right hand** ergonomic sightline renders built directly against the locked **OwO Terminal + detachable magnetic OwO Pad** specification (`2.41"` `600×450` `RM690B0` 4:3 QSPI AMOLED, zero external buttons, `USB2514B` 4-port USB 2.0 hub, bead-blasted matte-black anodized 6061-T6 aluminum + satin-brass Weighted Base + smoky polycarbonate addressable RGB Diffuser Rim, and shared `75.0 × 56.6 × 20.0 mm` `OwO Pad` with `3×` XDA PBT keycaps and 4-pin `Mill-Max` magnetic pogo dock).

Every concept and benchmark shot is generated deterministically from parametric Python scripts in [`../../hardware/mockups/`](../../hardware/mockups/) with zero cross-view geometric drift (`1280×720` PNG; `1600×900` for the 1:1 lineup).

> **New — Folding Mini 3-Key MacBook Pro Variations (`v01`–`v08`):** See [`./mbp-variants/README.md`](./mbp-variants/README.md) for 8 flat-folding clamshell evolutions of Concept E (`05-mini-macbook-pro`) with 24 Metal Cycles renders (`Open Docked`, `Folded Closed`, and `Hand-on-Keys Scale`).

---

## 1:1 Desk Lineup & Wooting UwU Stealth Hand Benchmark

- **Comparison lineup script:** [`../../hardware/mockups/render_comparison_lineup.py`](../../hardware/mockups/render_comparison_lineup.py)
- **Hand-on-keys ergonomic script:** [`../../hardware/mockups/render_hand_scale.py`](../../hardware/mockups/render_hand_scale.py)

### True 1:1 Millimeter-Scale Desk Lineup (`30 mm` spacing, front faces aligned at `Y = −56.6 mm`)

Left → right: **00 · Wooting UwU Stealth** (1:1 clean-room ref) · **02 · Cyberdeck Wedge** · **04 · Slim Pedestal Monitor** · **05 · Mini MacBook Pro** (all docked flush at `Z = 0.0 mm`).

![True 1:1 Side-by-Side Desk Lineup — UwU Stealth, Cyberdeck Wedge, Slim Pedestal Monitor, Mini MacBook Pro](./comparison/02-lineup-1to1-scale.png)

### Wooting UwU Stealth + Medium Adult Right Hand Baseline (`0` overlap, `0.12–0.21 mm` fingertip contact)

Apples-to-apples hand-scale baseline pairing the clean-room 1:1 **Wooting UwU Stealth** with the ANSUR II 50th-percentile medium adult right hand (`187.4 mm` length, `86.2 mm` palm breadth) at the exact elevated 3/4 camera angle used in `05-hand-scale-3q.png` across contenders `02`, `04`, and `05`.

![Wooting UwU Stealth with Medium Adult Right Hand Baseline](./comparison/01-uwu-stealth-with-hand.png)

---

## Engineering, Acoustic & Seated-Sightline Comparison Matrix

Seated sightline ray clearances are measured directly from the evaluated Blender 5.2 meshes (`render_hand_scale.py`) from a seated user's eye to the bottom active edge of the `2.41"` `RM690B0` AMOLED over the highest hand/knuckle vertex in the display sightline cone (`X ∈ [−28, +28] mm`):
- **Upright seated eye:** `450 mm` back from Key 2, `420 mm` above desk.
- **Relaxed / slouched seated eye:** `500 mm` back from Key 2, `320 mm` above desk.

| Concept / Reference | Dimensions (`W × D × H`) & Screen Tilt | Combined Docked Footprint (`w/ OwO Pad`) | Seated Sightline Clearance (`Upright 420 mm` / `Slouched 320 mm`) | Net Sealed Acoustic Volume (`vs 150 cm³ target`) | Single-PCB & Display Routing | PCBWay CNC Ease / Cost Delta |
|---|---|---|---:|---|---|---|
| **00 · [Wooting UwU Stealth Ref](./00-wooting-uwu-stealth-reference/NOTES.md)**<br>(`00-wooting-uwu-stealth-reference`) | **Pad:** `75.0 × 56.6 × 20.0 mm`<br>(`28.2 mm` blank XDA caps) · *No screen* | `75.0 × 56.6 × 28.2 mm`<br>(standalone keypad baseline) | N/A — 1:1 hand-on-keys size & RGB diffuser reference (`0.12–0.21 mm` tip contact) | N/A (reference keypad only; 7-LED RGB system) | N/A (`CERN-OHL-P-2.0` clean-room model, zero STEP imports) | Reference hardware (`1.0 mm` silicone desk gap, `42.5°` shoulders) |
| **01 · [Faceted Stealth Twin](./01-faceted-stealth-twin/NOTES.md)**<br>(`01-faceted-stealth-twin`) | **Terminal:** `75.0 × 74.0 × 72.0 mm` (`10.0°` tilt)<br>**Pad:** `75.0 × 56.6 × 20.0 mm` | `75.0 × 130.6 × 72.0 mm`<br>(flush zero-gap butt joint) | Not hand-rendered (upright `72 mm` monolith; high screen elevation clears knuckles) | **`~155–165 cm³` usable** (`~168 cm³` gross)<br>**Clears `150 cm³` target** (`+15 cm³` margin; `Ø50 mm` hex rear grille) | **High (Native)** — horizontal lower motherboard (`Z ≈ 9.5–18.5 mm`) serves rear USB-C, `Z = 13.5 mm` pogo & short AMOLED FPC | **Baseline (Lowest cost / easiest)** — 3-axis bottom pocket + `42.5°` chamfers + one `10°` bezel setup |
| **02 · [Cyberdeck Wedge](./02-cyberdeck-wedge/NOTES.md)**<br>(`02-cyberdeck-wedge`) | **Terminal:** `78.0 × 86.0 × 20.0 → 58.0 mm` (`35.0°` ramp)<br>**Pad:** `75.0 × 56.6 × 20.0 mm` | `78.0 × 142.6 × 58.0 mm`<br>(continuous `35°` desk ramp) | **`+2.8 mm` upright** / **`−13.0 mm` slouched**<br>⚠️ **Knuckle eclipse warning when slouched** (bottom glass at `Z = 29.4 mm`) | **`~112 cm³` (`110–115 cm³`)**<br>Native **`DMA45-4` + `DMA58-PR`/`DMA45-PR`** sweet spot (`0.10–0.15 L`; 16-slot rear grille) | **High (Native)** — single lower PCB (`68 × 72 × 7.5 mm`) under sealed bulkhead; direct `Z = 14.8 mm` pogo & `<25 mm` FPC | **Moderate (`+$8–$15/unit` vs 01)** — 1-piece upper shell w/ `1.6 mm` tactical ribs + `35°` indexed display pocket |
| **03 · [Pedestal Mini CRT](./03-pedestal-mini-crt/NOTES.md)**<br>(`03-pedestal-mini-crt`) | **Terminal:** `78.0 × 72.0 × 93.8 mm` (`12.0°` upward)<br>**Pad:** `75.0 × 56.6 × 20.0 mm` | `78.0 × 128.85 × 93.8 mm`<br>(`0.25 mm` parting seam) | Not hand-rendered (elevated CRT head clears hand easily, similar to `04`) | **`~128 cm³`** (`125–150 cm³` band behind tapered CRT bustle; O-ring rear plate) | **Constrained (Neck Harness)** — `~75–90 mm` shielded QSPI FPC (`40–80 MHz` EMI risk) + sealed 2-wire speaker lead in neck | **Highest (`+$18–$28/unit` vs 01)** — 5 primary parts incl. 3+2/5-axis tapered CRT bustle & `6.5 mm` brass base |
| **04 · [Slim Pedestal Monitor](./04-slim-pedestal-monitor/NOTES.md)**<br>(`04-slim-pedestal-monitor`) | **Terminal:** `78.0 × 82.0 × 92.7 mm` (`9.5 mm` floating head, `16.0°` tilt)<br>**Pad:** `75.0 × 56.6 × 20.0 mm` | `78.0 × 138.85 × 92.7 mm`<br>(`14.0 mm` air gap above `28 mm` deck) | **`+32.4 mm` upright** / **`+13.1 mm` slouched**<br>✅ **Best ergonomic sightline** (active AMOLED bottom `Z = 51.0 mm`, zero hand eclipse) | **`~62 cm³`** at `28 mm` base (`AS03604MR-N50-R` + horizontal `APR050SO-R`); **upgradeable to `~105 cm³` + native `DMA45-4` if rear deck raised `28 → 36 mm`** | **High (Native Base PCB)** — audio stays in base; openable spine channel routes short **`~38–42 mm`** QSPI FPC only (zero blind threading) | **Moderate (`+$10–$16/unit` vs 01)** — 100% 3-axis CNC (pure flat `9.5 mm` head + swept spine + stepped base, no 5-axis bustle) |
| **05 · [Mini MacBook Pro](./05-mini-macbook-pro/NOTES.md)**<br>(`05-mini-macbook-pro`) | **Terminal:** `75.0 × 62.0 × 20 → 24 mm` base + `7.5 mm` lid (`108°` open / `18°` tilt)<br>**Pad:** `75.0 × 56.6 × 20.0 mm` | `75.0 × 118.6 mm` desk (`133.9 mm` w/ lid) × `74.9 mm` | **`+28.4 mm` upright** / **`+5.3 mm` slouched**<br>✅ **Clear seated sightline** in both upright & slouched postures (`Z_bottom = 32.7 mm`) | **`~24–30 cm³`** (`~5×` below `150 cm³` target; slim PUI driver + horizontal PR; `f3 ≈ 260–320 Hz`; `~48–58 cm³` if raised to `72 × 27 mm`) | **High (Fixed `108°` Bridge)** — single base PCB + short **`~28 mm`** static QSPI FPC through rigid hinge bridge (zero flex fatigue) | **Moderate-High (`+$14–$18/unit` vs 02)** — `+2` CNC parts (`7.5 mm` thin lid + hinge barrel) + micro-drilled top speaker arrays |

> **Key Ergonomic vs. Acoustic Takeaway:**
> - **Best Sightline + Pure 3-Axis CNC:** **`04-slim-pedestal-monitor`** clears a medium adult hand by **`+32.4 mm` upright / `+13.1 mm` slouched** with zero neck speaker wiring. Its `28 mm` base yields `~62 cm³`, but raising the rear deck `+8 mm` (`28 → 36 mm`) immediately unlocks **`~105 cm³` + native `Dayton DMA45-4`** without losing the floating flatscreen silhouette.
> - **Best Native Acoustics in Compact Footprint:** **`02-cyberdeck-wedge`** delivers **`~112 cm³`** natively for `DMA45-4` + `DMA58-PR`/`DMA45-PR` with a 1-piece aluminum upper shell, **at the cost of a `−13.0 mm` knuckle eclipse warning when slouched** (when your hand rests on `OwO Pad` in a relaxed posture, the bottom strip of the `35°` reclined screen dips behind your index/middle knuckles).
> - **Most Iconic Unibody Silhouette (Tightest Acoustics):** **`05-mini-macbook-pro`** achieves **`+28.4 mm` upright / `+5.3 mm` slouched** clearance and a continuous `75 mm` Space Black unibody, but its `24 mm` rear deck caps net acoustic volume at **`~24–30 cm³`** (bright MacBook-style Foley clicks, lean sub-200 Hz warmth).

---

## 00 · Wooting UwU RGB Stealth Edition (`00-wooting-uwu-stealth-reference`)

100% clean-room 1:1 dimensional and visual reference model (`CERN-OHL-P-2.0` — zero Wooting `CERN-OHL-S` STEP geometry imported) built from extracted dimensions (`75.0 × 56.6 × 20.0 mm` case, `28.2 mm` blank XDA PBT caps, `1.0 mm` silicone desk gap, `42.5°` shoulders, `17.34°` front slope with 3 blank stealth-grey silicone menu pills, `30.9°` smoky frosted PC rear diffuser with debossed monochrome "W", recessed rear USB-C at `Z = 7.48 mm`, and exact 7-LED magenta→violet→cyan RGB system).

- Engineering notes & dimensional audit: [`./00-wooting-uwu-stealth-reference/NOTES.md`](./00-wooting-uwu-stealth-reference/NOTES.md)
- Blender generator script: [`../../hardware/mockups/00-wooting-uwu-stealth-reference/build_mockup.py`](../../hardware/mockups/00-wooting-uwu-stealth-reference/build_mockup.py)

![00 Wooting UwU Stealth — Front 3/4 Hero](./00-wooting-uwu-stealth-reference/01-front-hero.png)
![00 Wooting UwU Stealth — Rear Diffuser & USB-C](./00-wooting-uwu-stealth-reference/02-rear-diffuser-usbc.png)
![00 Wooting UwU Stealth — Side Profile](./00-wooting-uwu-stealth-reference/03-side-profile.png)
![00 Wooting UwU Stealth — Top-Down Plan](./00-wooting-uwu-stealth-reference/04-top-down.png)

---

## 01 · Faceted Stealth Twin (`01-faceted-stealth-twin`)

Evolution of Prototype 03 into a matched `75.0 mm`-wide stealth pair sharing `R11.0 mm` rear corners, `42.5°` top shoulder chamfers, satin-brass Weighted Base plinths (`5.0 mm` Terminal / `3.5 mm` Pad), and continuous smoky polycarbonate Diffuser Rims. Its upright `72.0 mm` monolith geometry yields the largest net sealed acoustic chamber (`~155–165 cm³` usable, clearing the `150 cm³` target) while keeping a single lower motherboard with zero neck-harness compromises.

- Engineering notes & datum coordinates: [`./01-faceted-stealth-twin/NOTES.md`](./01-faceted-stealth-twin/NOTES.md)
- Blender generator script: [`../../hardware/mockups/01-faceted-stealth-twin/build_mockup.py`](../../hardware/mockups/01-faceted-stealth-twin/build_mockup.py)

![01 Faceted Stealth Twin — Hero Docked](./01-faceted-stealth-twin/01-hero-docked.png)
![01 Faceted Stealth Twin — Detached Pogo Dock](./01-faceted-stealth-twin/02-detached-pogo.png)
![01 Faceted Stealth Twin — Rear I/O & Acoustics](./01-faceted-stealth-twin/03-rear-io-acoustics.png)
![01 Faceted Stealth Twin — Side Profile](./01-faceted-stealth-twin/04-side-profile.png)

---

## 02 · Cyberdeck Wedge (`02-cyberdeck-wedge`)

Evolution of Prototype 06 into a low-slung `78.0 × 86.0 mm` cyberdeck wedge rising flush from the `20.0 mm` `OwO Pad` height along an exact `35.0°` reclined display slope to a `58.0 mm` rear acoustic crown, framed by CNC-milled `1.6 mm` side tactical ribs and a `4.5 mm` satin-brass Weighted Base. Keeping the motherboard horizontal beneath an isolation floor leaves **`~112 cm³` (`0.112 L`)** of sealed rear speaker/passive-radiator volume behind a 16-slot CNC rear grille; hand-scale sightline testing confirms **`+2.8 mm` upright** clearance and flags a **`−13.0 mm` slouched knuckle eclipse** along the bottom strip of the screen when resting fingers on `OwO Pad`.

- Engineering notes & datum coordinates: [`./02-cyberdeck-wedge/NOTES.md`](./02-cyberdeck-wedge/NOTES.md)
- Blender generator script: [`../../hardware/mockups/02-cyberdeck-wedge/build_mockup.py`](../../hardware/mockups/02-cyberdeck-wedge/build_mockup.py)

![02 Cyberdeck Wedge — Hero Docked](./02-cyberdeck-wedge/01-hero-docked.png)
![02 Cyberdeck Wedge — Detached Pogo Dock](./02-cyberdeck-wedge/02-detached-pogo.png)
![02 Cyberdeck Wedge — Rear I/O & Acoustics](./02-cyberdeck-wedge/03-rear-io-acoustics.png)
![02 Cyberdeck Wedge — Side Profile](./02-cyberdeck-wedge/04-side-profile.png)
![02 Cyberdeck Wedge — Hand-on-Keys 3/4 Scale](./02-cyberdeck-wedge/05-hand-scale-3q.png)
![02 Cyberdeck Wedge — Hand-on-Keys Side Sightline](./02-cyberdeck-wedge/06-hand-scale-side.png)

---

## 03 · Pedestal Tilt-Head Mini CRT (`03-pedestal-mini-crt`)

Evolution of Prototype 05 cantilevering a sculpted `12.0°` upward-tilted matte-black CRT head (`78.0 × 64.0 × 58.0 mm` tapering to `59.2 × 45.4 mm`) `18.0 mm` above an ultra-heavy `6.5 mm` satin-brass pedestal (`~265 g` raw brass plinth) that flush-docks with `OwO Pad` at `20.0 mm`. The tapered rear CRT bustle delivers `~128 cm³` of isolated acoustic volume behind a circular micro-perforated O-ring backplate, at the cost of higher 5-part CNC complexity and routing an impedance-controlled `~75–90 mm` QSPI AMOLED FPC plus sealed 2-wire speaker lead up the `26 × 18 mm` machined neck.

- Engineering notes & datum coordinates: [`./03-pedestal-mini-crt/NOTES.md`](./03-pedestal-mini-crt/NOTES.md)
- Blender generator script: [`../../hardware/mockups/03-pedestal-mini-crt/build_mockup.py`](../../hardware/mockups/03-pedestal-mini-crt/build_mockup.py)

![03 Pedestal Mini CRT — Hero Docked](./03-pedestal-mini-crt/01-hero-docked.png)
![03 Pedestal Mini CRT — Detached Pogo Dock](./03-pedestal-mini-crt/02-detached-pogo.png)
![03 Pedestal Mini CRT — Rear I/O & Acoustics](./03-pedestal-mini-crt/03-rear-io-acoustics.png)
![03 Pedestal Mini CRT — Side Profile](./03-pedestal-mini-crt/04-side-profile.png)

---

## 04 · Slim Pedestal Monitor (`04-slim-pedestal-monitor`)

Apple Pro Display XDR–inspired evolution of the Pedestal concept: a razor-thin **`9.5 mm`** pure 3-axis CNC aluminum flatscreen tilted `16.0°` upward, floating `14.0 mm` above a stepped `20.0 → 28.0 mm` weighted satin-brass acoustic base (`78.0 × 82.0 mm`, `92.7 mm` total height) on a `21.1°` swept aluminum spine with a removable rear FPC channel cover (`~38–42 mm` QSPI flex run only — zero audio wiring in the neck). Hand-scale testing confirms the **best seated sightline of all contenders (`+32.4 mm` upright / `+13.1 mm` slouched)**; net sealed acoustic volume is **`~62 cm³`** at the `28 mm` base height (`AS03604MR-N50-R` + horizontal `APR050SO-R`) and rises to **`~105 cm³` + native `DMA45-4`** if the rear deck is thickened `+8 mm` to `36 mm`.

- Engineering notes & datum coordinates: [`./04-slim-pedestal-monitor/NOTES.md`](./04-slim-pedestal-monitor/NOTES.md)
- Blender generator script: [`../../hardware/mockups/04-slim-pedestal-monitor/build_mockup.py`](../../hardware/mockups/04-slim-pedestal-monitor/build_mockup.py)

![04 Slim Pedestal Monitor — Hero Docked](./04-slim-pedestal-monitor/01-hero-docked.png)
![04 Slim Pedestal Monitor — Detached Pogo Dock](./04-slim-pedestal-monitor/02-detached-pogo.png)
![04 Slim Pedestal Monitor — Rear I/O & Acoustics](./04-slim-pedestal-monitor/03-rear-io-acoustics.png)
![04 Slim Pedestal Monitor — Side Profile](./04-slim-pedestal-monitor/04-side-profile.png)
![04 Slim Pedestal Monitor — Hand-on-Keys 3/4 Scale](./04-slim-pedestal-monitor/05-hand-scale-3q.png)
![04 Slim Pedestal Monitor — Hand-on-Keys Side Sightline](./04-slim-pedestal-monitor/06-hand-scale-side.png)

---

## 05 · Mini 3-Key MacBook Pro (`05-mini-macbook-pro`)

Miniature Space Black CNC anodized aluminum unibody 3-key MacBook Pro (`75.0 mm` uniform width) where `OwO Pad` forms the detachable magnetic keyboard deck (with front thumb-scoop notch) and `OwO Terminal` forms the flush-mating `20 → 24 mm` rear acoustic/USB-hub deck, fixed-open `108°` (`18°` reclined) anodized hinge barrel (`~28 mm` static QSPI FPC bridge, zero flex fatigue), and **`7.5 mm`** thin display lid (`74.9 mm` overall height). Hand-scale testing confirms **clear seated sightline (`+28.4 mm` upright / `+5.3 mm` slouched)**, while its compact `24 mm` rear deck limits net sealed acoustic volume to **`~24–30 cm³`** (bright, articulate micro-speaker Foley; `~48–58 cm³` if rear deck is stretched to `72 × 27 mm`).

- Engineering notes & datum coordinates: [`./05-mini-macbook-pro/NOTES.md`](./05-mini-macbook-pro/NOTES.md)
- Blender generator script: [`../../hardware/mockups/05-mini-macbook-pro/build_mockup.py`](../../hardware/mockups/05-mini-macbook-pro/build_mockup.py)

![05 Mini MacBook Pro — Hero Docked](./05-mini-macbook-pro/01-hero-docked.png)
![05 Mini MacBook Pro — Detached Pogo Dock](./05-mini-macbook-pro/02-detached-pogo.png)
![05 Mini MacBook Pro — Rear I/O & Acoustics](./05-mini-macbook-pro/03-rear-io-acoustics.png)
![05 Mini MacBook Pro — Side Profile](./05-mini-macbook-pro/04-side-profile.png)
![05 Mini MacBook Pro — Hand-on-Keys 3/4 Scale](./05-mini-macbook-pro/05-hand-scale-3q.png)
![05 Mini MacBook Pro — Hand-on-Keys Side Sightline](./05-mini-macbook-pro/06-hand-scale-side.png)
