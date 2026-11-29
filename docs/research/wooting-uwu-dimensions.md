# Wooting UwU Stealth — Clean-Room Dimensional Reference

Reference dimensions extracted from Wooting's official STEP assemblies (`WootingKb/wooting-design`, `wooting-uwu/UwU.stp` and `wooting-uwu/UwU_brass_case.stp`, commit `c20cf46`, 2026-01-19). All values are in **millimeters (mm)** relative to the desk surface (`Y = 0` here = bottom of the silicone base pad; note that in the source CAD datum, the desk sits at `Y = -8.000 mm`).

> **Clean-Room Modeling Rule (`CERN-OHL-S` v2):**
> `WootingKb/wooting-design` is licensed under **CERN Open Hardware Licence Version 2 — Strongly Reciprocal (`CERN-OHL-S` v2)**. Do **not** import, fork, or derive CAD geometry from `UwU.stp` or `UwU_brass_case.stp` into distributed `uwu-terminal` Fusion 360 files, as incorporating `Covered Source` triggers share-alike obligations under §3.2–3.3. Use these extracted dimensions solely as a clean-room mechanical fit specification for an original enclosure and hidden coupling interface.

---

## 1. Overall Envelope & Datum

| Metric | Value (mm) | Notes |
|---|---:|---|
| **Width (X)** | **75.000** | Symmetric about centerline (`X = -37.500` to `+37.500`) |
| **Depth (Z)** | **56.600** | Rear seam edge `Z = -26.800` to front edge `Z = +29.800` |
| **Case Height (desk to top deck)** | **20.000** | Top flat bezel sits `20.000 mm` above desk; bottom case clears desk by `1.000 mm` (`07_SILICONE-PAD` is `2.000 mm` thick, recessed `1.000 mm` into bottom case) |
| **Total Height (desk to keycap top)** | **28.203** | Includes XDA 1U keycaps (`18.14 × 18.14 × 8.58 mm`, skirts `0.38 mm` below top deck) |
| **Typing / PCB Angle** | **0.00°** | Top deck, PCB, silicone pad, and keycaps are all horizontal relative to desk |
| **Brass Bottom Case Footprint** | **75.000 × 56.600 × 10.500** | Identical outer footprint and `1.00 mm` silicone pad recess (`UwU_brass_case.stp`) |

---

## 2. USB-C Port Coordinates & Coupling Envelope

The USB-C receptacle (`TYPE-C-YS`, mid-mounted on `1.62 mm` PCB) is centered on the **rear face (`-Z`)**:

| Feature | X (Width) | Height Above Desk | Z (Depth from Centerline) | Notes |
|---|---:|---:|---:|---|
| **Port / Tongue Center** | `0.000` | **7.480** | — | Centered horizontally; PCB top is at `8.000 mm` above desk |
| **USB-C Metal Shell** | `[-4.470, +4.470]` (`8.940`) | `5.900` to `9.060` (`3.160`) | Front face at `-25.250` | **1.55 mm** recessed behind rear seam edge (`-26.800`), **~1.42 mm** behind local rear wall (`~ -26.670`) |
| **Case Cutout Inner Bore** | `[-4.620, +4.620]` (`9.240`) | `5.750` to `9.210` (`3.460`) | `-24.850` (stock) / `-25.040` (brass) | Corner radii: `R = 1.40 mm` (top) / `R = 1.43 mm` (bottom); wall thickness ~`1.82 mm` (stock) |
| **Case Outer Chamfered Mouth** | `[-5.410, +5.410]` (`10.820`) | `4.950` to `9.991` (`5.041`) | Rear wall `~ -26.670` | ~19° flare around port opening (brass case uses `0.30 mm` chamfer) |

### Hidden Coupling Tolerance Recommendations
- **Stepped plug collar clearance:** The USB-C receptacle metal shell sits `1.42–1.55 mm` deep inside a `9.240 × 3.460 mm` cutout bore (`R = 1.40 / 1.43 mm` corners). Any plug collar/nose entering that bore must be stepped down to `≤ 9.00 × 3.25 mm` (`R ≥ 1.45 mm` corners), while any wider overmold shoulder (`≤ 10.50 × 4.75 mm`) must sit at or outside the `10.820 × 5.041 mm` chamfered mouth.
- **Engagement & rear-wall standoff:** The mating USB-C plug must project past the `~1.42–1.55 mm` recess so the metal plug seats fully into the receptacle (`Z = -25.250 mm` shell face). Account for the `2.00°` inward rear-wall draft when designing a flush-mating dock pocket.
- **Compliance / float:** Allow `±0.25 mm` X/Y float (elastomer/spring-mounted coupler or slotted PCB mount) and capture the `75.000 mm` case flanks with alignment guides so key-press forces do not stress the USB-C receptacle.

---

## 3. Corner Radii, Chamfers & Surface Geometry

- **Asymmetric Planform Corner Radii:**
  - **Rear corners** (`X = ±26.50, Z = -15.80`): **`R = 11.00 mm`** outer (`R = 10.50 mm` inner parting-seam lip).
  - **Front corners** (`X = ±24.50, Z = +16.80`): **`R = 13.00 mm`** outer (`R = 12.50 mm` inner parting-seam lip).
- **Wall Draft & Bevels:**
  - **Outer lower wall draft:** **`2.00°`** inward draft on side, front, and rear walls.
  - **Side upper bevel chamfers:** **`42.5°`** along left/right shoulders (`15.26` to `19.87 mm` above desk).
  - **Front palm/button bezel slope:** **`17.34°`** (`Z = +13.87` to `+29.34`, dropping from `19.98` to `15.14 mm` above desk).
  - **Rear PC diffuser slope:** **`30.9°`** (`Z = -26.60` to `-23.95`, rising from `15.33` to `19.76 mm` above desk).
  - **Bottom belly chamfers:** **`32.1°`** rear (`1.08` to `2.94 mm` above desk); **`38.7°`** front (`1.11` to `4.74 mm` above desk).
- **Edge Fillets & Seam:** `R = 0.50 mm` along top-deck/bevel and front/rear slope breaks; `R = 0.30 mm` along key-well lip and bottom perimeter; horizontal parting seam sits at **`11.20 mm`** above desk (`Y = 3.20..5.05 mm` in CAD datum).

---

## 4. Keys, Front Controls & RGB Diffuser Zones

- **Main Keycaps (3× XDA 1U):** Centered at `Z = 0.000 mm`, **`19.05 mm` (1U) pitch** (`X = -19.050, 0.000, +19.050 mm`), inside a unified key well (`58.50 × 20.40 mm`, floor `13.05 mm` above desk).
- **Front Silicone Buttons (3×):** Along the `17.34°` front slope (`X = -18.95` to `+18.95 mm`, `Z = +17.35` to `+23.25 mm`, `17.43` to `19.41 mm` above desk), actuated at `X = -12.0, 0.0, +12.0 mm`. No side buttons or lanyard hole exist in the CAD.
- **Rear RGB Light Bar / Diffuser Zone:**
  - The UwU uses a **rear-upper translucent polycarbonate shell** (`03_PC-PLATE`, `Z = -26.80` to `-13.80 mm`, spanning the full `75.00 mm` width and top/rear `30.9°` slope) rather than a bottom-skirt underglow.
  - Internal 4-LED light pipe (`69.00 × 11.50 × 6.50 mm`, `X = ±34.50`, `Z = -23.80` to `-15.50`, `10.45` to `14.50 mm` above desk) projects **upward and rearward** via 4 prism pockets (`X ≈ ±24.47, ±8.77 mm`).
  - **Docking implication:** Keep the terminal's rear dock wall below the `11.20 mm` parting seam (or step/recess behind `Z = -26.80 mm` with a matte-black light-reflecting shelf) so the `30.9°` rear diffuser slope and upper rear deck (`Z = -26.80` to `-13.80`) remain visually unobstructed and bounce RGB glow cleanly.
- **Rear Top Emblem:** Debossed Wooting "W" badge (`13.00 × 8.05 mm`, `0.35 mm` deep) centered on the rear PC deck (`Z = -22.85` to `-14.80`).
- **Underside Geometry:** Flat `07_SILICONE-PAD` provides `1.000 mm` bottom-case clearance above desk; rear underside label recess (`34.0 × 9.0 × 0.25 mm`) sits flush/recessed under the bottom case.

---

## Primary Sources

- Official CAD: [`WootingKb/wooting-design/wooting-uwu/`](https://github.com/WootingKb/wooting-design/tree/c20cf46/wooting-uwu) (`UwU.stp`, `UwU_brass_case.stp`, `LICENSE.md` — `CERN-OHL-S` v2).
