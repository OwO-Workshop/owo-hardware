# CNC Machining & MJF Prototype Specs (`build123d` → PCBWay)

Reference for `02-cnc-aluminum-shell/`, `03-cnc-weighted-base/`, `04-diffuser-rim/`, and `05-mjf-prototype/` authored in **`build123d`** (`ADR-0014`, `OpenCASCADE OCP` + `cairosvg` 2D PDFs) and locked to **`ADR-0011` / `ADR-0012` (`OwO Terminal S1-Audio V3` `78.0 × 67.0 × 50.0 mm` + `2×1` `OwO Pad` `78.0 × 40.0 × 20.0 mm`)** — zero DIY sealed acoustic chamber, zero shell O-rings, zero rotary dial, and zero tally LEDs.

## 1. 3D CAD Export Rules

| Folder / Process | Part | File Format | `build123d` Export Rules |
|---|---|---|---|
| `02-cnc-aluminum-shell/` (CNC) | **OwO Terminal `V3`** (`78.0×67.0×50.0`) & **`OwO Pad`** (`78.0×40.0×20.0`) Upper Shells (`6061-T6` Al) | `.step` (AP214 or AP242) | Export **one solid body per file** (`export_step(part, path)`). Model tap-drill minor diameter for internal threads; call threads out on the automated 2D PDF. Batch both shells in **one identical anodize lot**. |
| `03-cnc-weighted-base/` (CNC) | **Weighted Bases** (`C36000` Brass, `3.5 mm` exterior skirt `Z = 1.0–4.5 mm`) | `.step` (AP214 or AP242) | Single solid body per unit (`export_step`). Include `1.0 mm` recessed silicone foot pocket (`Z = 0.0–1.0 mm`), hidden counterbores, AND mandatory Terminal internal relief pockets (**`-X` `14.4 × 28.0 mm` RF relief `Z ≤ 3.50 mm`** + **front `Mill-Max 829` tail pocket `Z ≤ 4.20 mm`**) and Pad `Z = 3.70 mm` pocket floor. |
| `04-diffuser-rim/` (CNC / SLA) | **Coplanar Diffuser Rims** (`PC`, `Z = 4.5–6.7 mm`, `0.60 mm` inset) | `.step` (AP214 or AP242) | Single solid body per unit (`76.8×65.8×2.2 mm` Terminal; `76.8×38.8×2.2 mm` Pad) matching laser-level `0.00 mm` nominal (`±0.079 / ±0.097 mm` RSS) coplanar light-bar stack. |
| `05-mjf-prototype/` (MJF 3D Print) | Early Proto Shells (`HP PA12`) | `.3mf` (preferred, embeds mm) + `.stl` (binary fallback) | Export via `export_stl` / `Mesher().write(*.3mf)` with mesh chord deviation `≤0.01 mm`. Add **`+0.15–0.20 mm`** mating clearance over CNC nominal (MJF accuracy `±0.2%` or `±0.3 mm` floor). Size bosses for `M2`/`M2.5` brass heat-set inserts instead of printed threads. |

## 2. Mandatory 2D Engineering Drawing Checklist (`.pdf`)

Generate an automated vector 2D `.pdf` via **`build123d` orthographic SVG projection + `cairosvg`** (optionally inspected in FreeCAD) for **every CNC part** (`02`, `03`, `04`) plus the laser-cut `1.00 mm` Ni-plated `1018` steel L-flange magnet keepers. Every drawing must include:

1. **Title Block:** Part Number, Revision (`<rev>`), Material Grade, Surface Finish, Units (`mm`), Projection (`Third-Angle` / `First-Angle`), General Tolerance (**ISO 2768-m** for metals; **ISO 2768-c** for polycarbonate).
2. **Boxed Critical Tolerances (Explicit ±):**
   - **Path B Two-Tier Stepped `2.41"` AMOLED CNC Pocket (`35.0°` ramp):** Glass shelf depth **`0.83 ± 0.03 mm`** (paired with `0.45 mm` Poron backing → **`±0.052 mm` RSS flushness**), perimeter glass aperture **`±0.05 mm`**.
   - **Coplanar Plinth & Light-Bar Datum (`Z = 0.0–6.7 mm`):** `3.50 mm` brass skirt (`Z = 1.0–4.5 mm`) and `2.20 mm` smoky PC Diffuser Rim (`Z = 4.5–6.7 mm`) thickness tolerances held to **`±0.05 mm`** (guarantees `±0.079 / ±0.097 mm` RSS step across docked pair).
   - **Captive Bottom-Loaded `-Z` Magnet U-Channels (`X = ±16.50 mm, Z = 14.80 mm`, BOTH shells):** Front blind aluminum wall thickness **`0.50 ± 0.05 mm`** (climb-milled finish pass, zero chatter/dimpling); channel width **`8.16 +0.05/−0.00 mm`** (accepts metric `Ø8.0 × 3.0 mm` N52); channel depth **`3.12 ± 0.05 mm`** to bolted `1.00 mm` `1018` steel L-flange keeper seat.
   - **Co-Lowered Direct-Solder 5-Pin Pogo Alignment (`Z_pogo = 10.17 mm` contact centerline / `11.44 mm` insulator top, `ADR-0012`):** PCB standoff Z-datum (`Z = 7.30 mm` bottom / `8.90 mm` top on BOTH Terminal and Pad) and front/rear pogo slot position held to **`±0.05 mm`** (`0.00 mm` nominal Z mismatch between 5-pin `Mill-Max 829-22-005-20-001101` and `399-10-105-10-008000`).
   - **Rear Micro-Dot Speaker Grille (`OwO Terminal V3` rear wall `Y = +67.0 mm`):** Grille zone **`X ∈ [-24.0, +24.0] mm`, `Z ∈ [18.5, 38.5] mm`**, **`Ø1.50 ± 0.05 mm`** through-holes on **`2.20 mm` staggered hex pitch**, centered cleanly above dual rear USB-C ports (`X = ±14.0 mm, Z = 10.5 mm`), with local interior rear wall pocketed to **`1.50 ± 0.10 mm` web thickness** and flat perimeter seat for the **`1.0 mm` die-cut Poron/EPDM gasket** of `Same Sky CES-693118-34L200`.
   - **USB-C Port Cutouts & Pad Aluminum Web:** Terminal dual rear USB-C (`X = ±14.0 mm, Z = 10.5 mm`, **`±0.05 mm`**); `OwO Pad` shifted rear USB-C (**`X = -27.50 mm, Z = 10.0 mm`**, **`±0.05 mm`**, maintaining **`≥ 2.05 mm`** / `+2.12 mm` solid 6061 aluminum web next to left `Ø8` magnet channel).
   - **OwO Pad Key Well (`Y_keys = -22.50 mm`):** `59.0 × 19.6 mm` CNC key well opening (`±0.05 mm`).
   - **Weighted Base Internal Relief Pockets & Foot Recess:** Terminal **`-X` `14.4 × 28.0 mm` brass RF relief pocket (`Z ≤ 3.50 mm`)**, Terminal **front `Mill-Max 829` tail-relief pocket (`Z ≤ 4.20 mm`)**, Pad **`Z = 3.70 mm`** cavity floor, and flush `1.0 mm` silicone foot-pad pocket depth: **`±0.10 mm`**.
3. **Tapped Thread Callouts (`M2` / `M2.5`):**
   - Standardize on `M2` (PCB standoffs, `2× M2×4` vertical `-Z` steel keeper bosses, Pad base) and `M2.5` (Terminal Weighted Base) — e.g., `M2×0.4-6H ↧5.0 / ⌀1.60 ↧7.0`, `M2.5×0.45-6H ↧6.0 / ⌀2.05 ↧8.0`.
   - State explicitly: **"Mask/plug tapped holes prior to anodizing OR chase threads post-anodize to accept standard metric gauge."**
4. **Functional Masking & Anodize Batch Callouts:**
   - Cross-hatch and label surfaces requiring masking or flatness:
     - Interior rear speaker gasket perimeter seating land (`Same Sky CES-693118-34L200` `1.0 mm` Poron frame; deburred, flat `≤ 0.08 mm`).
     - Bare-metal EMI ground contact bosses (if present) and tight alignment steps (`1.0 mm` dock lip).
   - Add mandatory lot note on both aluminum shell drawings: **"Anodize OwO Terminal V3 (`OWO-V3-SHL`) and OwO Pad (`OWO-PAD-SHL`) in the exact same Type II tank batch for zero shade delta across the docked seam."**
5. **Cosmetic & Anodizing Rack-Mark Callouts:**
   - Label all visible exterior walls **`CLASS-A COSMETIC: NO TOOL MARKS, UNIFORM FINISH`** (`6×` CNC flank ribs, `35.0°` ramp, flat crown, rear micro-dot grille).
   - Explicitly mark **approved anodizing rack points** on hidden interior faces or internal tapped holes so contact marks never land on exterior walls.

## 3. PCBWay Material & Surface Finish Vocabulary

Use these exact callouts in the 2D drawing title block and PCBWay portal quote notes:

| Part | Material | PCBWay Surface Finish Callout | Manufacturing Notes |
|---|---|---|---|
| **Main Shells (`Terminal V3` & `OwO Pad`)** | Aluminum `6061-T6` | **Bead Blast (`#120`–`#150` glass bead) + Matte Black Anodize (Type II)** | Type II film adds `5–20 µm` (minimal dimensional shift on `0.50 mm` blind magnet skins and `0.83 mm` AMOLED shelf) and best matches the matte-black **UwU Stealth**. Batch both shells together. |
| **Weighted Bases (`Terminal V3` & `OwO Pad`)** | `C36000` Brass *(alt: `304` SS)* | **C36000 Brass:** Bead Blast `#120` + **Matte Clear Lacquer** *(or PVD Black)*<br>**304 SS:** Bead Blast `#120` + Clear Passivation | Raw brass oxidizes and fingerprints; always specify matte clear lacquer or PVD. Verify `-X` RF relief (`Z ≤ 3.50`) and `829` tail pocket (`Z ≤ 4.20`) before machining. |
| **Diffuser Rims (`Terminal V3` & `OwO Pad`)** | Polycarbonate (`PC`) | **Production (CNC):** Clear PC left **as-machined matte/frosted** + smoky-grey translucent tint/dye *(or CNC Smoked-Grey PC stock)*<br>**Low-Qty / Proto:** SLA Translucent Resin dyed smoky grey | As-machined frosted PC naturally diffuses the `6×` Terminal / `7×` Pad `SK6812MINI-E` **Ambient RGB** LEDs with zero hotspots (omit vapor polishing). |
| **Magnet Flux Keepers (`×2`, 1/unit)** | `1018` Cold-Rolled Steel *(alt: `430` Ferritic SS; NEVER `304`/`316`!)* | **`1.00 mm` Laser-Cut + 90° L-Flange Bend + Electroless Nickel (`5–10 µm`)** | Bolted vertically from `-Z` via `2× M2×4` screws; gives `+25–32%` forward pull boost and mechanically locks `Ø8.0 × 3.0 mm` N52 magnets against pop-out. |
| **Early Proto Shells (`EVT`)** | `HP PA12` Nylon (MJF) | **MJF PA12 — Dyed Black** *(no vapor smoothing needed — speaker is factory-sealed!)* | Raw MJF PA12 is dark grey; black dye validates aesthetics, Path B AMOLED shelf, rear `CES-693118` fit, captive magnets, and co-lowered `Z_pogo = 11.44 mm` alignment before CNC spend. |
