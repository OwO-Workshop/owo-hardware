# Concept B: "Cyberdeck Wedge" — Engineering & Mockup Notes

Low-slung CNC industrial cyberdeck wedge evolving Prototype 06 into the locked **OwO Terminal + detachable magnetic OwO Pad** architecture. Front dock height (`20.0 mm`) matches `OwO Pad` flush so the paired hardware forms a continuous desk ramp rising at an exact **`35.0°` display plane** to a deep `58.0 mm` acoustic rear cavity.

## Exact Outer Dimensions

| Assembly / Feature | Width (X) | Depth (Y) | Height (Z) | Notes |
| --- | --- | --- | --- | --- |
| **OwO Terminal ("Cyberdeck Wedge")** | `78.0 mm` | `86.0 mm` | `20.0 mm` front → `58.0 mm` rear | `35.0°` reclined display plane (`L = 66.25 mm` slope from `Y = 0.8` to `55.07 mm`), flat rear crown `Y = 55.07..86.0 mm` |
| Terminal Desk Gap (Silicone Foot) | `70.0 mm` | `78.0 mm` | `1.0 mm` (`Z = 0.0..1.0`) | Recessed matte-black silicone pad |
| Terminal Weighted Base (Satin Brass) | `78.0 mm` | `86.0 mm` | `4.5 mm` (`Z = 1.0..5.5`) | `1.0 mm` bottom / `0.55 mm` top CNC chamfers |
| Terminal Diffuser Rim (Smoky PC) | `76.8 mm` | `84.8 mm` | `2.5 mm` (`Z = 5.5..8.0`) | `0.6 mm` inset architectural reveal, addressable RGB |
| **OwO Pad (Shared Standard)** | `75.0 mm` | `56.6 mm` | `20.0 mm` body / `28.2 mm` keycap tops | `1.0 mm` silicone foot, `3.5 mm` brass base, `2.2 mm` PC diffuser rim, `13.3 mm` matte-black 6061 aluminum upper |
| OwO Pad Keycaps (3× XDA PBT) | `18.1 mm` | `18.1 mm` | `8.6 mm` (`Z_top = 28.2 mm`) | `19.05 mm` pitch (`X = -19.05, 0, +19.05 mm`), sculpted concave tops |
| **Combined Docked Footprint** | `78.0 mm` | `142.6 mm` | `58.0 mm` max | Zero external buttons/knobs on Terminal; bottom edge of AMOLED glass sits at `Z = 29.43 mm` (clears `28.2 mm` keycaps at all desk eye levels) |

## Display Geometry (2.41" 4:3 RM690B0 QSPI AMOLED)

- **Active area:** `48.96 × 36.72 mm` (`600×450`, landscape 4:3)
- **Flush cover glass:** `51.56 × 38.72 mm`, inset flush into a `0.65 mm` CNC pocket on the `35.0°` sloped top-front deck
- **Aluminum bezel margins on sloped deck:** `13.22 mm` left/right, `16.4 mm` lower chin, `11.1 mm` upper brow

## Honest Net Acoustic Chamber Volume Estimate

Because the `35.0°` ramp reaches `58.0 mm` at `Y = 55.1 mm` and holds full height to `Y = 86.0 mm`, the rear housing encloses a genuinely acoustic-capable cavity for a rear-firing **`Dayton Audio DMA45-4` + `DMA58-PR`** (or `DMA45-PR`) sealed passive-radiator system:

- **Gross internal cavity** (`73.0 mm` inner width after `2.5 mm` CNC side walls, `Z_floor = 6.0 mm` above brass base/diffuser shelf, `Y = 4.0..83.5 mm`):
  - Sloped front section (`Y = 4.0..55.3`, mean height `30.5 mm`): `~114.2 cm³`
  - Full-height rear section (`Y = 55.3..83.5`, height `49.5 mm`): `~101.9 cm³`
  - **Gross total:** **`~216.1 cm³`**
- **Component & bulkhead deductions (honest allowance):**
  - 2.41" AMOLED module + FPC + aluminum backing cradle: `-10.5 cm³`
  - Modular motherboard bay (`68 × 72 × 7.5 mm` lower PCB envelope: `USB2514B`, `ESP32-S3-WROOM-1`, `CP2102N`, `MAX98357A`, 2× rear USB-C): `-36.7 cm³`
  - Sealed acoustic isolation floor bulkhead separating PCB bay from upper chamber: `-8.0 cm³`
  - Front magnetic pogo dock hardware (2× Ø6×4 mm N52 magnets + pogo carrier PCB): `-4.5 cm³`
  - Local side-wall boss thickness behind `1.6 mm` deep flank tactical grooves: `-6.5 cm³`
  - `DMA45-4` driver basket + magnet displacement: `-18.5 cm³`
  - `DMA58-PR` passive radiator frame & excursion clearance: `-7.5 cm³`
  - M2.5 screw bosses, silicone acoustic perimeter gasket, & wiring harness: `-12.0 cm³`
- **Estimated Net Sealed Acoustic Volume:** **`~112 cm³` (`110–115 cm³` / `0.112 L`)**
  - Lands right in the `0.10–0.15 L` sweet spot recommended for `DMA45-4` + passive radiator tuning without sacrificing desktop compactness.

## CNC Machining & PCBWay DFM Notes

- **3+2 / 5-axis CNC 6061-T6 aluminum shell** (bead-blasted, Type II matte-black anodized):
  - Main bottom cavity pockets cleanly from `-Z` (single primary setup) with internal `R2.0 mm` corner fillets.
  - Front `1.0 mm` alignment step, 2× `Ø6.35 mm` magnet counterbores, rear `2× USB-C` cutouts, and rear `16-slot` stadium acoustic grille (`1.95 mm` slot width → standard `Ø1.5 mm` endmill) machine cleanly on orthogonal `±Y` setups.
  - Side horizontal tactical ribs (`2.0 mm` tall × `1.6 mm` deep stadium slots, `4.7 mm` pitch, parallel `35°` stepped lead-in) machine cleanly from `±X` with a `Ø1.5–2.0 mm` ball/flat endmill; minimum internal wall behind groove floor remains `≥ 2.0 mm`.
  - Sloped `35.0°` display pocket (`52.2 × 39.4 × 0.65 mm`) requires one indexed `35°` setup (or 5-axis indexing) + sharp `R1.0 mm` internal glass corner relief.
- **Weighted Base (`C36000` free-machining brass, satin bead-blasted/brushed, clear coat or raw patina):** simple 3-axis perimeter plate with `4.5 mm` Terminal / `3.5 mm` Pad thickness, `1.0 mm` / `0.85 mm` chamfers, and counterbored M2.5 bottom fasteners hidden under the `1.0 mm` adhesive silicone foot pad.
- **Diffuser Rim (smoky translucent polycarbonate):** CNC-machined frosted PC ring (or 2-part injection/SLA-clear-smoky prototype) capturing 6× `SK6812MINI-E` LEDs inside the `2.5 mm` / `2.2 mm` perimeter reveal.

## Magnetic Pogo Dock & Mechanical Clearances

- **Docking centerline:** `Z = 14.8 mm` (4-pin gold spring-loaded `Mill-Max` pogo pins on Terminal at `2.54 mm` pitch `X = ±1.27, ±3.81 mm` mating to flush `Ø1.7 mm` gold target pads on OwO Pad; flanked by opposing `Ø6.0 mm` N52 magnets at `X = ±22.0 mm`).
- **Alignment step:** `1.0 mm` recessed front CNC step on Terminal (`73.4 × 10.6 mm`) self-centers OwO Pad in X/Z against lateral shear so pogo pins experience zero side-load.
- **OwO Pad standalone USB-C clearance:** Placed on Pad rear wall at `X = -24.0 mm, Z = 9.2 mm` (`Z = 7.5..10.9 mm`), leaving a solid `1.3 mm` vertical aluminum bridge below the `Ø6.0 mm` magnet (`Z = 11.8..17.8 mm`) — zero interference while keeping both ports/magnets on the rear face.
- **Terminal rear I/O:** 2× recessed USB-C ports at `X = ±14.0 mm, Z = 12.6 mm` (Host Upstream + Hub Port 1 Downstream for Wooting UwU Stealth) cleanly clear of both the `Z = 8.0 mm` diffuser rim below and the `Z = 22.0..50.0 mm` acoustic grille above.

## Renders

- [01-hero-docked.png](01-hero-docked.png) — Docked 3/4 hero showing continuous `35°` cyberdeck ramp, active 2.41" AMOLED, 3× XDA keycaps, side CNC tactical ribs, brass base, and teal/magenta desk glow.
- [02-detached-pogo.png](02-detached-pogo.png) — `OwO Pad` slid `35 mm` forward & rotated `12°`, exposing Terminal's `1.0 mm` alignment step, 4 gold `Mill-Max` pogo pins, flanking N52 magnets, and Pad's rear target pads, magnets, and standalone USB-C port.
- [03-rear-io-acoustics.png](03-rear-io-acoustics.png) — Rear `58 mm` vertical wall with dual recessed USB-C ports and 16-slot CNC acoustic grille.
- [04-side-profile.png](04-side-profile.png) — `135 mm` telephoto elevation confirming the continuous `20 mm → 58 mm` (`35.0°`) ramp, `1.0 mm` desk gap, brass/diffuser alignment, and keycap-to-screen clearance.
