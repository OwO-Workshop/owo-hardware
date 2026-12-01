---
status: superseded by ADR-0009
---

# Cyberdeck Wedge Industrial Design (`02-cyberdeck-wedge`)

The project locks **Concept B — Cyberdeck Wedge (`02-cyberdeck-wedge`)** as the v1 industrial design for **OwO Terminal**, paired with the matching `75.0 × 56.6 × 20.0 mm` magnetic snap-on **OwO Pad**. Its low-slung `78.0 × 86.0 × 58.0 mm` silhouette pairs an iconic angled "LEGO Rock Raiders wedge" profile with a natural `35.0°` upward screen viewing angle, zero external buttons, straightforward 3-axis CNC manufacturability (with a single `35.0°` indexed display pocket), zero pedestal-neck QSPI flex routing risk, and a `20.0 mm` front dock wall that continues flush into **OwO Pad**'s `20.0 mm` body for a unified `78.0 × 142.6 × 58.0 mm` docked footprint.

## Locked Mechanical & Acoustic Envelope

- **OwO Terminal outer envelope:** `78.0 mm` (W) × `86.0 mm` (D) × `20.0 mm` front → `58.0 mm` rear (H), rising along a `35.0°` reclined display slope (`66.25 mm` run from `Y = 0.8` to `55.07 mm`) to a flat `58.0 mm` rear crown (`Y = 55.07–86.0 mm`).
- **Flush AMOLED plane:** `2.41"` `600×450` `RM690B0` QSPI AMOLED (`51.56 × 38.72 mm` cover glass, `48.96 × 36.72 mm` active area) inset flush into a `0.65 mm` CNC pocket on the `35.0°` sloped deck; bottom glass edge sits at `Z = 29.43 mm` to clear **OwO Pad**'s `28.2 mm` XDA keycaps at desk eye levels.
- **Shell, flank ribs, Weighted Base & Diffuser Rim:** Bead-blasted matte-black anodized 6061-T6 aluminum upper housing with precision-milled horizontal CNC flank ribs (`2.0 mm` tall × `1.6 mm` deep stadium slots on `4.7 mm` pitch, `≥ 2.0 mm` minimum backing wall), a `4.5 mm` chamfered satin-brass **Weighted Base** (`C36000`, `1.0 mm` bottom / `0.55 mm` top chamfers) over a recessed `1.0 mm` matte-black silicone desk foot, and a `2.5 mm` smoky polycarbonate **Diffuser Rim** (`76.8 × 84.8 mm`, `0.6 mm` inset architectural reveal).
- **Zero external controls:** No physical buttons, switches, or knobs on the exterior; internal **Recovery Pads** (`GND`/`EN`/`GPIO0`) remain bench-only.
- **Sealed Acoustic Chamber:** Rear full-height cavity provides `~112 cm³` (`110–115 cm³` / `0.112 L`) net sealed acoustic volume after motherboard bay, AMOLED cradle, bulkhead, and driver/PR deductions—landing squarely in the `0.10–0.15 L` sweet spot for a rear-firing Dayton Audio `DMA45-4` + `DMA58-PR` (or compact `DMA45-PR`) behind a 16-slot CNC rear grille.
- **Magnetic Pogo Dock & Rear I/O:** Front `1.0 mm` recessed alignment step (`73.4 × 10.6 mm`) and `Z = 14.8 mm` docking centerline (`4×` gold `Mill-Max` pogo pins at `2.54 mm` pitch flanked by opposing `Ø6.0 mm` N52 magnets at `X = ±22.0 mm`) mate flush to **OwO Pad** (`75.0 × 56.6 × 20.0 mm`, `28.2 mm` keycap tops) for a `78.0 × 142.6 × 58.0 mm` combined docked footprint; **OwO Terminal** rear wall places `2×` recessed USB-C ports (Host Upstream + Hub Port 1 Downstream) at `X = ±14.0 mm, Z = 12.6 mm`.

## Considered Options

- **Concept A — Faceted Stealth Twin (`01-faceted-stealth-twin`):** Rejected because its upright `72.0 mm` monolith posture (`10.0°` backward tilt) yields a less natural desk viewing angle than the `35.0°` cyberdeck wedge ramp, even though its vertical volume (`~155–165 cm³` net acoustic chamber) and baseline 3-axis CNC simplicity were favorable.
- **Concept C — Pedestal Tilt-Head Mini CRT (`03-pedestal-mini-crt`):** Rejected due to signal-integrity and EMI risk from routing an `~85 mm` (`~75–90 mm`) high-speed QSPI AMOLED flex harness (`40–80 MHz`) plus speaker leads up the `26 × 18 mm` machined neck, alongside `+$18–$28/unit` higher prototype CNC cost from its 5-part tapered CRT bustle, separate neck column, `6.5 mm` brass plinth, and O-ring rear backplate.

## Consequences

- **Enclosure CAD (`#8`) & Mockup Reference:** Autodesk Fusion 360 enclosure CAD locks onto the `02-cyberdeck-wedge` dimensional envelope and datum coordinates documented in [`docs/mockups/02-cyberdeck-wedge/NOTES.md`](../mockups/02-cyberdeck-wedge/NOTES.md) and [`hardware/mockups/02-cyberdeck-wedge/build_mockup.py`](../../hardware/mockups/02-cyberdeck-wedge/build_mockup.py).
- **Single Motherboard (`#7`):** Horizontal lower PCB bay (`~68 × 72 × 7.5 mm` envelope) sits cleanly beneath the sealed acoustic isolation bulkhead with direct connections to the `Z = 14.8 mm` front **Magnetic Pogo Dock**, `Z = 12.6 mm` rear USB-C ports, and short local `RM690B0` QSPI FPC—eliminating any neck harness.
- **Acoustic Tuning Validation:** Enclosure CAD (`#8`) and MJF PA12 prototypes must verify rear-wall fitment of `DMA58-PR` vs. `DMA45-PR` alongside the `DMA45-4` driver on the `58.0 mm` rear wall at the `~112 cm³` (`0.112 L`) net chamber volume.
- **Industrial Design Exploration (`#2`):** Closed with Concept B (`02-cyberdeck-wedge`) selected; spec Section 5 (`docs/SPEC.md`) updated accordingly.
