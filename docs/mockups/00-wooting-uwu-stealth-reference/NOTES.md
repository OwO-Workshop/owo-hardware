# 00 — Wooting UwU RGB Stealth Edition (1:1 Clean-Room Reference Benchmark)

Photorealistic **1:1 dimensional and visual reference model** of the **Wooting UwU RGB Stealth Edition**, modeled strictly from scratch in **Blender 5.2.1 LTS** (`Cycles METAL GPU`, `64` samples + OpenImageDenoise, `AgX - Medium High Contrast`) to serve as a physical/visual comparison benchmark alongside **OwO Terminal** and **OwO Pad** industrial design mockups.

> **Clean-Room & License Compliance (`CERN-OHL-P-2.0`):**
> This Blender asset and script are a **100% clean-room visual reference reconstruction** authored from scratch in parametric Python (`bmesh`) using only extracted dimensional measurements (`docs/research/wooting-uwu-dimensions.md`) and public visual/material specifications. **Zero STEP solids** from Wooting's `CERN-OHL-S` v2 CAD repository (`UwU.stp` / `UwU_brass_case.stp`) were imported, converted, or derived. The `owo-terminal` repository remains cleanly `CERN-OHL-P-2.0` / `Apache-2.0`.

---

## Reusable Blender Asset & Coordinate Contract

- **Asset file:** `/Volumes/Tabletop/.tmp/uwu-terminal/assets/wooting_uwu_stealth.blend`
- **Reproducible build script:** `hardware/mockups/00-wooting-uwu-stealth-reference/build_mockup.py`
- **Collection to append:** `WootingUwUStealth` (39 objects parented to `UwU_Root` at `(0, 0, 0)`; studio stage/lights/camera are isolated in `Studio_Stage` so appending `WootingUwUStealth` pulls zero stage clutter).
- **100% procedural shaders:** All materials use `Object`-space texture coordinates and zero external image dependencies, so `WootingUwUStealth` can be freely translated or rotated in downstream mockup scenes.

### Verified Coordinate Convention & Dimensional Audit

| Axis / Feature | Spec Target | Built Model (`UwU Audit`) | Notes |
|---|---:|---:|---|
| **Scale** | `1 mm = 0.001 m` | `1 mm = 0.001 m` | Matches `medium_hand.blend` & OwO mockups |
| **Width (`X`)** | `75.000 mm` (`±37.500`) | `74.983 mm` (`±37.491`) | Symmetric; `0.009 mm` parting-seam micro-bevel delta |
| **Depth (`Y`)** | `56.600 mm` (`-29.800..+26.800`) | `56.583 mm` (`-29.791..+26.791`) | Front `-Y` (user / silicone buttons), Rear `+Y` (diffuser / USB-C) |
| **Case Height (`Z`)** | `1.000..20.000 mm` | `1.000..20.000 mm` | Exact `1.000 mm` desk clearance via `2.000 mm` recessed silicone base pad (`Z = 0..2 mm`) |
| **Total Height (`Z`)** | `0.000..28.203 mm` | `0.000..28.203 mm` | Exact XDA 1U keycap top height (`8.580 mm` tall, `0.38 mm` skirt overhang into key well) |
| **Parting Seam** | `Z = 11.200 mm` | `Z = 11.200 mm` | `2.00°` inward wall draft both above and below seam |
| **Corner Radii** | `R11.0 mm` rear / `R13.0 mm` front | `R11.0 mm` / `R13.0 mm` | Asymmetric planform corners + smooth `R0.50 mm` shoulder/deck fillets |
| **Bevels & Slopes** | `42.5°` shoulders, `17.34°` front, `30.9°` rear | Exact matched | Belly chamfers: `38.7°` front (`Z = 1.11..4.74`), `32.1°` rear (`Z = 1.08..2.94`) |
| **Key Well & Keys** | `58.50 × 20.40 mm`, floor `Z = 13.05 mm` | Exact matched | 3× blank XDA 1U PBT keycaps at `X = -19.05, 0.00, +19.05 mm`, `Y = 0.00 mm` |
| **Front Menu Strip** | `X = ±18.95`, `Y = -23.25..-17.35` | Exact matched | 3× blank, unlit stealth-grey silicone capsules at `X = -12, 0, +12 mm`, `Y = -20.30 mm` |
| **Rear PC Diffuser** | `Y = +13.80..+26.80 mm` (`03_PC-PLATE`) | Exact matched | Hollowed `~2.1 mm` smoky frosted PC shell spanning full `75 mm` width & `30.9°` rear slope |
| **Wooting "W" Emblem** | `13.00 × 8.05 mm`, `0.35 mm` deboss | Exact matched | Centered `X = 0, Y = +14.80..+22.85 mm`, monochrome molded relief (zero paint fill) |
| **Rear USB-C Port** | Center `X = 0, Z = 7.48 mm` | Exact matched | `10.82 × 5.04 mm` chamfered mouth → `9.24 × 3.46 mm` inner bore; `8.94 × 3.16 mm` stainless shell recessed `1.55 mm` (`Y = +25.25 mm`) with central black tongue & gold pins |

---

## Materials & 7-LED RGB System

- **Top & Bottom ABS Shells (`UwU_Matte_ABS`):** Fine matte-textured dark charcoal/black ABS (`#16171A`, `Metallic = 0.04`, `Roughness = 0.48`, procedural micro-grain bump).
- **XDA 1U Keycaps (`UwU_XDA_PBT_Keycap`):** Completely blank, non-shine-through matte dark charcoal/stealth grey-black PBT (`#1D1E22`, `Roughness = 0.58`), pole-free `C^∞` superellipse loft with softly dished spherical concave top and hollow `1.35 mm` underside skirt.
- **Switches & Plate:** Translucent frosted PC switch plate (`Z = 13.05 mm`) + 3× Lekker switch housings (cool dark-gray nylon bottom, cloudy translucent PC top, subtle yellow MX stem).
- **Front Menu Strip (`UwU_Stealth_Silicone_Buttons`):** Matte stealth-grey silicone (`#26282D`, `Roughness = 0.62`), completely blank and unlit.
- **Rear Smoky Diffuser (`UwU_Smoky_PC_Diffuser`):** Frosted dark-tinted translucent polycarbonate (`#1A1D24`, `Transmission Weight = 0.55`, `Roughness = 0.36`, `IOR = 1.586`) housing an internal 4-LED polycarbonate light pipe (`X = ±24.47, ±8.77 mm`).
- **Exact 7-LED RGB System:**
  1. **3× South-Facing Per-Key LEDs** (`X = -19.05, 0.00, +19.05 mm`, `Y = -5.6 mm`) casting crisp magenta → violet → cyan perimeter halos around the opaque blank XDA skirts inside the key well.
  2. **4× Rear Light-Pipe LEDs** (`X = -24.47, -8.77, +8.77, +24.47 mm`) diffusing a smooth Wooting-style magenta → violet → cobalt → cyan gradient upward through the smoky rear deck around the debossed "W" and rearward out the `30.9°` slope onto the desk.

---

## Studio Verification Renders (`1280×720` PNG)

1. **`01-front-hero.png`** — Front 3/4 studio hero (`75 mm` lens): blank stealth XDA caps, spherical concave dish shading, 3 front blank stealth-grey silicone pills on the `17.34°` slope, `42.5°` shoulder chamfers, crisp `11.20 mm` parting seam, per-key halos, and smoky rear RGB glow.
2. **`02-rear-diffuser-usbc.png`** — Rear 3/4 studio view (`75 mm` lens): frosted smoky PC diffuser deck (`03_PC-PLATE`), monochrome debossed Wooting "W" emblem, 4-LED magenta-to-cyan gradient desk spill, and centered chamfered USB-C port at `Z = 7.48 mm` with recessed stainless steel shell + tongue + gold pins.
3. **`03-side-profile.png`** — Architectural telephoto side profile (`135 mm` lens): exact `20.0 mm` case / `28.2 mm` keycap height, `17.34°` front slope, `30.9°` smoky rear slope, `38.7°`/`32.1°` belly chamfers, `11.20 mm` parting seam, and `1.00 mm` floating silicone base clearance above desk.
4. **`04-top-down.png`** — Orthographic top-down plan shot: `75.0 × 56.6 mm` envelope, `R11`/`R13` asymmetric corners, `19.05 mm` keycap pitch, unified key well, 3 front silicone pills, `Y = +13.80 mm` ABS/PC seam, and centered debossed monochrome Wooting "W" emblem.
