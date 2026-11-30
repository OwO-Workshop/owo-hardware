# Concept A — "Faceted Stealth Twin" (`01-faceted-stealth-twin`)

Evolution of Prototype 03 into the locked **OwO Terminal + Magnetic Snap-On OwO Pad** hardware specification. Both devices share an identical `75.0 mm` width, `R11` rear corner geometry, `42.5°` faceted top shoulder chamfers, satin-brass Weighted Base plinths, and continuous smoky polycarbonate addressable RGB Diffuser Rims.

## Exact Outer Dimensions

| Assembly | Width (X) | Depth (Y) | Height (Z) | Corner Radii | Top Chamfer | Desk Gap |
|---|---:|---:|---:|---|---|---:|
| **OwO Terminal** | `75.0 mm` | `74.0 mm` | `72.0 mm` | `R6.0 mm` front / `R11.0 mm` rear | `42.5°` (`4.50 mm` V × `4.91 mm` H) | `1.0 mm` |
| **OwO Pad** | `75.0 mm` | `56.6 mm` | `20.0 mm` body (`28.2 mm` XDA caps) | `R13.0 mm` front / `R11.0 mm` rear | `42.5°` (`2.95 mm` V × `3.22 mm` H) | `1.0 mm` |
| **Docked Pair (Total)** | `75.0 mm` | `130.6 mm` | `72.0 mm` | Flush zero-gap butt joint at `Y = 0.0 mm` | Matching `42.5°` shoulders | `1.0 mm` |

### Key Datum Coordinates (`Z = 0` at desk, `Y = 0` at mating plane)

- **OwO Terminal Vertical Stack:**
  - Recessed silicone foot pad: `Z = 0.0–1.5 mm` (`1.0 mm` perimeter shadow gap)
  - Chamfered satin-brass Weighted Base plinth: `Z = 1.0–6.0 mm` (`5.0 mm` thick)
  - Smoky polycarbonate Diffuser Rim: `Z = 6.0–8.5 mm` (`2.5 mm` high, continuous wrap)
  - Bead-blasted matte-black anodized 6061-T6 aluminum shell: `Z = 8.5–72.0 mm`
  - Vertical dock wall: `Z = 8.5–20.0 mm` (`0°` vertical for flush zero-gap Pad mating)
  - Ergonomic tilted display face: `Z = 20.0–72.0 mm` (`10.0°` backward tilt, `9.17 mm` top setback)
- **OwO Pad Vertical Stack:**
  - Recessed silicone foot pad: `Z = 0.0–1.4 mm` (`1.0 mm` perimeter shadow gap)
  - Chamfered satin-brass Weighted Base plinth: `Z = 1.0–4.5 mm` (`3.5 mm` thick)
  - Smoky polycarbonate Diffuser Rim: `Z = 4.5–6.7 mm` (`2.2 mm` high)
  - Bead-blasted matte-black anodized 6061-T6 aluminum shell: `Z = 6.7–20.0 mm`
  - 3× matte-black XDA PBT keycaps (`18.1 × 18.1 × 8.6 mm`, `19.05 mm` pitch at `X = -19.05, 0, +19.05 mm`, `Y = -27.0 mm`): top rim `Z = 28.2 mm`
- **2.41" 4:3 Landscape AMOLED (`RM690B0`):**
  - Cover glass: `51.56 × 38.72 mm` (`R2.1 mm` corners), recessed `1.35 mm` behind a `45°` machined aluminum bezel
  - Active area: `48.96 × 36.72 mm` (`600×450` px), centered on the `10°` face (`Z ≈ 27.7–63.9 mm`, clearing the `28.2 mm` keycap plane cleanly)
- **Rear I/O & Acoustic Array (`Y = +74.0 mm`):**
  - 2× recessed USB-C ports at `Z = 12.2 mm`: Upstream Host PC (`X = -13.0 mm`) and Hub Port 1 Downstream for Wooting UwU Stealth (`X = +13.0 mm`)
  - CNC micro-perforated circular acoustic grille: `Ø50.0 mm` pattern centered at `(X = 0, Z = 42.0 mm)` (`Ø1.44 mm` chamfered through-holes on `2.45 mm` hexagonal pitch)

## Estimated Net Acoustic Volume Budget (`OwO Terminal`)

| Volume Component | Estimate | Notes |
|---|---:|---|
| Gross outer enclosure (`Z = 1.0–72.0 mm`, minus corners & `42.5°` chamfers) | `~356 cm³` | `75.0 × 74.0 × 71.0 mm` tapered monolith |
| Less brass Weighted Base (`5.0 mm`) & PC Diffuser Rim (`2.5 mm`) | `−41 cm³` | Lower structural/optical plinth stack |
| Less 6061 aluminum shell walls (`2.5 mm` walls/roof, `3.0 mm` front bezel) | `−60 cm³` | Leaves `~255 cm³` gross internal cavity |
| Less Single Motherboard + USB-C / Hub / ESP32-S3 / MAX98357A + dock PCB | `−42 cm³` | Horizontal lower bay (`Z ≈ 9.5–18.5 mm`) |
| Less `2.41"` AMOLED module, glass recess, and flex clearance | `−12 cm³` | Front tilted bezel pocket |
| Less sealed internal acoustic bulkhead & silicone gasket ribs | `−11 cm³` | Airtight isolation from lower electronics bay |
| Less `DMA45-4` driver + `DMA58-PR` passive radiator displacement | `−22 cm³` | Magnet motor, basket, and rear PR frame |
| **Estimated Net Sealed Acoustic Chamber Volume** | **`~168 cm³` (`155–165 cm³` usable)** | Comfortably clears the **`150 cm³` target** with `~15 cm³` routing/damping margin |

## CNC Machining Notes (PCBWay)

- **Main Housing (`6061-T6`, bead-blasted 180-grit + Type II matte-black anodize):**
  - Bottom-up deep pocket milling removes the internal electronics + acoustic chamber cavity cleanly from the base datum (3-axis primary setup).
  - The `42.5°` top shoulder chamfers are machined with a standard `90°`/`85°` chamfer mill or 3D ball-nose pass, unifying Terminal and Pad visual edges.
  - The `10.0°` front display face + `1.35 mm` recessed bezel requires one angled fixture setup (or 5-axis indexing), keeping tolerances tight around the `51.56 × 38.72 mm` cover glass.
  - The rear `Ø50 mm` hexagonal micro-perforation array (`Ø1.44 mm` holes through `1.8 mm` local wall thickness, `L/D ≈ 1.25`) is well within standard PCBWay CNC drill limits; stepping the rear wall down to `1.8 mm` inside the `Ø51 mm` bay prevents deep-hole drill deflection and keeps acoustic transparency high.
- **Weighted Base Plinths (`C36000` free-machining brass, satin clear-passivated):**
  - Pure 2.5D/3-axis plate profiles (`5.0 mm` Terminal, `3.5 mm` Pad) with simple `45°` perimeter bevels, internal M2.5 counterbored mounting bosses, and a `1.0 mm` underside silicone foot recess.
- **Diffuser Rims (Smoky translucent polycarbonate):**
  - Thin CNC-milled (vapor-polished outer face, frosted inner face) or urethane-cast smoky PC rings sandwiched between the brass plinth and aluminum upper shell with recessed LED light-guide channels.

## Magnetic Pogo Dock & Standalone Mode Architecture

- **Mating Datum (`Z = 13.5 mm`, `Y = 0.0 mm`):**
  - **4-pin `Mill-Max` spring-loaded pogo pins** (`5V`, `D-`, `D+`, `GND`, `2.54 mm` pitch at `X = -3.81, -1.27, +1.27, +3.81 mm`) mounted in a recessed dark PEEK insulator on `OwO Terminal`, mating to 4× flush gold target contact pads on `OwO Pad`'s rear face.
  - **2× flanking flush nickel-plated `Ø6.0 mm` N52 magnets** at `X = ±22.0 mm, Z = 13.5 mm` provide positive snap-in alignment and ~`10–12 N` combined holding force without straining the pogo pins.
  - **`1.0 mm` precision alignment lip** (`X ∈ [-24.8, +24.8]`, `Z = 8.5–9.8 mm`) protruding from `OwO Terminal`'s lower front dock wall slots into a matching `1.05 mm` machined relief step on `OwO Pad`, absorbing all vertical/lateral shear during aggressive keypresses.
- **Dual-Mode Connectivity on `OwO Pad`:**
  - Placing `OwO Pad`'s recessed standalone USB-C receptacle on the **left rear flank** (`X = -37.5 mm`, `Y = -18.0 mm`, `Z = 11.8 mm`) avoids mechanical conflict with the `X = ±22.0 mm` rear N52 magnets and `1.0 mm` alignment step while remaining clean, unobtrusive when docked, and immediately accessible when detached.

## Renders

1. [`01-hero-docked.png`](./01-hero-docked.png) — 3/4 front hero (flush zero-gap magnetic dock, active 4:3 AMOLED, RGB desk glow)
2. [`02-detached-pogo.png`](./02-detached-pogo.png) — Elevated 3/4 detached view (`OwO Pad` pulled `35 mm` forward & rotated `12°` showing 4-pin gold pogo pins, `Ø6 mm` N52 magnets, `1.0 mm` alignment step, and standalone left-flank USB-C port)
3. [`03-rear-io-acoustics.png`](./03-rear-io-acoustics.png) — Rear 3/4 view (Upstream + Hub Port 1 USB-C ports, `Ø50 mm` CNC circular micro-perforated acoustic grille, `5.0 mm` brass plinth, smoky RGB Diffuser Rim)
4. [`04-side-profile.png`](./04-side-profile.png) — `135 mm` telephoto architectural side profile (`72.0 mm` height, `10°` screen tilt, `5.0 mm` vs `3.5 mm` brass plinth alignment, `28.2 mm` XDA keycap proportion)
