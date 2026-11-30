# OwO Terminal + OwO Pad — Blender 3D Finalist Mockups

Three millimeter-accurate **Blender 5.2.1 LTS Cycles (Apple Silicon Metal GPU)** industrial-design finalists built directly against the locked **OwO Terminal + detachable magnetic OwO Pad** specification (`2.41"` `600×450` `RM690B0` 4:3 QSPI AMOLED, zero external buttons, `USB2514B` 4-port USB 2.0 hub, bead-blasted matte-black anodized 6061-T6 aluminum + satin-brass Weighted Base + smoky polycarbonate addressable RGB Diffuser Rim, and shared `75.0 × 56.6 × 20.0 mm` `OwO Pad` with `3×` XDA PBT keycaps and 4-pin `Mill-Max` magnetic pogo dock).

Each finalist is generated deterministically from parametric Python CAD-mockup scripts in [`../../hardware/mockups/`](../../hardware/mockups/) with zero cross-view geometric drift across four matched camera angles (`1280×720` PNG).

---

## Side-by-Side Engineering Comparison

| Finalist | Dimensions (`W × D × H`) | Screen Tilt | Combined Docked Footprint (`w/ OwO Pad`) | Net Sealed Acoustic Volume (`vs 150 cm³ target`) | Single-PCB Feasibility | PCBWay CNC Ease / Cost Delta |
|---|---|---:|---:|---|---|---|
| **A · [Faceted Stealth Twin](./01-faceted-stealth-twin/NOTES.md)**<br>(`01-faceted-stealth-twin`) | **Terminal:** `75.0 × 74.0 × 72.0 mm`<br>**Pad:** `75.0 × 56.6 × 20.0 mm` (`28.2` caps) | `10.0°` backward | `75.0 × 130.6 × 72.0 mm`<br>(flush zero-gap butt joint) | **`~168 cm³` (`155–165 cm³` usable)**<br>**Clears `150 cm³` target** (`+15 cm³` margin; `Ø50 mm` hex rear grille) | **High (Native)** — horizontal lower motherboard (`Z ≈ 9.5–18.5 mm`) directly serves rear USB-C, front `Z = 13.5 mm` pogo dock & short AMOLED FPC | **Baseline (Lowest cost / easiest)** — 3-axis bottom pocket + `42.5°` chamfers + one `10°` bezel setup + `Ø1.44 mm` rear drill array (`L/D ≈ 1.25`) |
| **B · [Cyberdeck Wedge](./02-cyberdeck-wedge/NOTES.md)**<br>(`02-cyberdeck-wedge`) | **Terminal:** `78.0 × 86.0 × 20.0 → 58.0 mm`<br>**Pad:** `75.0 × 56.6 × 20.0 mm` (`28.2` caps) | `35.0°` reclined ramp | `78.0 × 142.6 × 58.0 mm`<br>(continuous `35°` desk ramp) | **`~112 cm³` (`110–115 cm³`)**<br>(`~38 cm³` below `150 cm³` target; sits inside `0.10–0.15 L` `DMA45-4` + PR sweet spot; 16-slot rear grille) | **High (Native)** — single lower PCB (`68 × 72 × 7.5 mm`) fits flat under sealed bulkhead with direct `Z = 14.8 mm` pogo & `Z = 12.6 mm` rear USB-C | **Moderate (`+$8–$15/unit` est. vs A)** — `-Z` pocket + `±X` `1.6 mm` tactical side ribs + `±Y` rear slots/step + `35°` indexed display pocket |
| **C · [Pedestal Tilt-Head Mini CRT](./03-pedestal-mini-crt/NOTES.md)**<br>(`03-pedestal-mini-crt`) | **Terminal:** `78.0 × 72.0 × 93.8 mm` (`20 mm` base + `18 mm` neck + `78×64×58 mm` head)<br>**Pad:** `75.0 × 56.6 × 20.0 mm` (`28.2` caps) | `12.0°` upward | `78.0 max (75.0 base) × 128.85 × 93.8 mm`<br>(`0.25 mm` parting seam) | **`~128 cm³`**<br>(`125–150 cm³` band behind CRT bulkhead; circular micro-perforated rear O-ring backplate) | **Constrained (Neck Harness)** — `~64 × 58 mm` pedestal PCB requires an `~75–90 mm` shielded QSPI display FPC (`40–80 MHz` EMI check) + sealed 2-wire speaker lead through `14 × 8 mm` neck channel | **Highest (`+$18–$28/unit` proto vs A)** — 5 primary parts including 3+2 / 5-axis tapered CRT bustle, separate neck column, `6.5 mm` brass base & O-ring rear plate |

---

## 01 · Faceted Stealth Twin (`01-faceted-stealth-twin`)

Evolution of Prototype 03 into a matched `75.0 mm`-wide stealth pair sharing `R11.0 mm` rear corners, `42.5°` top shoulder chamfers, satin-brass Weighted Base plinths (`5.0 mm` Terminal / `3.5 mm` Pad), and continuous smoky polycarbonate Diffuser Rims. Its upright `72.0 mm` monolith geometry yields the largest net sealed acoustic chamber (`~155–165 cm³` usable, clearing the `150 cm³` target) while keeping a single lower motherboard with zero neck-harness compromises; `OwO Pad` places its standalone USB-C port on the left rear flank (`X = -37.5, Y = -18.0, Z = 11.8 mm`) to clear the rear N52 magnets cleanly.

- Engineering notes & datum coordinates: [`./01-faceted-stealth-twin/NOTES.md`](./01-faceted-stealth-twin/NOTES.md)
- Blender generator script: [`../../hardware/mockups/01-faceted-stealth-twin/build_mockup.py`](../../hardware/mockups/01-faceted-stealth-twin/build_mockup.py)

![01 Faceted Stealth Twin — Hero Docked](./01-faceted-stealth-twin/01-hero-docked.png)
![01 Faceted Stealth Twin — Detached Pogo Dock](./01-faceted-stealth-twin/02-detached-pogo.png)
![01 Faceted Stealth Twin — Rear I/O & Acoustics](./01-faceted-stealth-twin/03-rear-io-acoustics.png)
![01 Faceted Stealth Twin — Side Profile](./01-faceted-stealth-twin/04-side-profile.png)

---

## 02 · Cyberdeck Wedge (`02-cyberdeck-wedge`)

Evolution of Prototype 06 into a low-slung `78.0 × 86.0 mm` cyberdeck wedge rising flush from the `20.0 mm` `OwO Pad` height along an exact `35.0°` reclined display slope to a `58.0 mm` rear acoustic crown, framed by CNC-milled `1.6 mm` side tactical ribs and a `4.5 mm` satin-brass Weighted Base. Keeping the motherboard horizontal beneath an isolation floor leaves `~112 cm³` (`0.112 L`) of sealed rear speaker/passive-radiator volume behind a 16-slot CNC rear grille, while `OwO Pad` tucks its standalone USB-C port on the rear wall (`X = -24.0, Z = 9.2 mm`) cleanly beneath the left N52 magnet.

- Engineering notes & datum coordinates: [`./02-cyberdeck-wedge/NOTES.md`](./02-cyberdeck-wedge/NOTES.md)
- Blender generator script: [`../../hardware/mockups/02-cyberdeck-wedge/build_mockup.py`](../../hardware/mockups/02-cyberdeck-wedge/build_mockup.py)

![02 Cyberdeck Wedge — Hero Docked](./02-cyberdeck-wedge/01-hero-docked.png)
![02 Cyberdeck Wedge — Detached Pogo Dock](./02-cyberdeck-wedge/02-detached-pogo.png)
![02 Cyberdeck Wedge — Rear I/O & Acoustics](./02-cyberdeck-wedge/03-rear-io-acoustics.png)
![02 Cyberdeck Wedge — Side Profile](./02-cyberdeck-wedge/04-side-profile.png)

---

## 03 · Pedestal Tilt-Head Mini CRT (`03-pedestal-mini-crt`)

Evolution of Prototype 05 cantilevering a sculpted `12.0°` upward-tilted matte-black CRT head (`78.0 × 64.0 × 58.0 mm` tapering to `59.2 × 45.4 mm`) `18.0 mm` above an ultra-heavy `6.5 mm` satin-brass pedestal (`~265 g` raw brass plinth) that flush-docks with `OwO Pad` at `20.0 mm`. The tapered rear CRT bustle delivers `~128 cm³` of isolated acoustic volume behind a circular micro-perforated O-ring backplate, at the cost of higher 5-part CNC complexity and routing an impedance-controlled `~75–90 mm` QSPI AMOLED FPC plus sealed 2-wire speaker lead from the single pedestal motherboard up the `26 × 18 mm` machined neck.

- Engineering notes & datum coordinates: [`./03-pedestal-mini-crt/NOTES.md`](./03-pedestal-mini-crt/NOTES.md)
- Blender generator script: [`../../hardware/mockups/03-pedestal-mini-crt/build_mockup.py`](../../hardware/mockups/03-pedestal-mini-crt/build_mockup.py)

![03 Pedestal Mini CRT — Hero Docked](./03-pedestal-mini-crt/01-hero-docked.png)
![03 Pedestal Mini CRT — Detached Pogo Dock](./03-pedestal-mini-crt/02-detached-pogo.png)
![03 Pedestal Mini CRT — Rear I/O & Acoustics](./03-pedestal-mini-crt/03-rear-io-acoustics.png)
![03 Pedestal Mini CRT — Side Profile](./03-pedestal-mini-crt/04-side-profile.png)
