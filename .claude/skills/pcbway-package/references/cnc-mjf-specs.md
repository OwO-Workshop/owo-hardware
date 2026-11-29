# CNC Machining & MJF Prototype Specs (Fusion 360 → PCBWay)

Reference for `02-cnc-aluminum-shell/`, `03-cnc-weighted-base/`, `04-diffuser-rim/`, and `05-mjf-prototype/`.

## 1. 3D CAD Export Rules

| Folder / Process | Part | File Format | Fusion 360 Export Rules |
|---|---|---|---|
| `02-cnc-aluminum-shell/` (CNC) | Main Shell (`6061-T6` Al) | `.step` (AP214 or AP242) | Export **one solid body per file** (`Right-click component > Export > STEP`). Model tap-drill minor diameter for internal threads; call threads out on 2D PDF. |
| `03-cnc-weighted-base/` (CNC) | **Weighted Base** (`C36000` Brass or `304` SS) | `.step` (AP214 or AP242) | Single solid body. Include recessed desk foot-pad pocket and hidden counterbores underneath the silicone pad. |
| `04-diffuser-rim/` (CNC / SLA) | **Diffuser Rim** (`PC`) | `.step` (AP214 or AP242) | Single solid body matching **UwU Stealth** rear diffuser geometry and underglow light-pipe seat. |
| `05-mjf-prototype/` (MJF 3D Print) | Early Proto Shell (`HP PA12`) | `.3mf` (preferred, embeds mm) + `.stl` (binary fallback) | Mesh chord deviation `≤0.01 mm`. Add **+0.15–0.20 mm** mating clearance over CNC nominal (MJF accuracy ±0.2% or ±0.3 mm floor). Size bosses for `M2.5`/`M3` brass heat-set inserts instead of printed threads. |

## 2. Mandatory 2D Engineering Drawing Checklist (`.pdf`)

Export a 2D `.pdf` from the Fusion 360 Drawing workspace for **every CNC part** (`02`, `03`, `04`). Every drawing must include:

1. **Title Block:** Part Number, Revision (`<rev>`), Material Grade, Surface Finish, Units (`mm`), Projection (`Third-Angle` / `First-Angle`), General Tolerance (**ISO 2768-m** for metals; **ISO 2768-c** for polycarbonate).
2. **Boxed Critical Tolerances (Explicit ±):**
   - `2.41"` AMOLED glass bezel opening & VHB recess depth: **±0.05 mm**.
   - **Hidden Coupling** recessed USB-C pocket geometry & **UwU Stealth** alignment datum: **±0.05 mm**.
   - **Sealed Acoustic Chamber (`150 cm³`)** O-ring / EPDM gasket groove width, depth, and mating flange flatness: **±0.05 mm**, flatness **0.05 mm**.
   - Speaker (`DMA45-4` or PUI alt) & passive radiator (`DMA58-PR` / `DMA45-PR`) flange seats and mounting hole true position.
   - **Weighted Base** alignment step & flush silicone foot-pad pocket depth: **±0.10 mm**.
3. **Tapped Thread Callouts (`M2` / `M2.5` / `M3`):**
   - Specify nominal size, pitch, tolerance class, thread depth, and tap-drill minor diameter/depth explicitly — e.g., `4× M2×0.4-6H ↧5.0 / ⌀1.60 ↧7.0`, `4× M2.5×0.45-6H ↧6.0 / ⌀2.05 ↧8.0`, `4× M3×0.5-6H ↧8.0 / ⌀2.50 ↧10.0`.
   - State explicitly: **"Mask/plug tapped holes prior to anodizing OR chase threads post-anodize to accept standard metric gauge."**
4. **O-Ring / Gasket & Functional Masking Callouts:**
   - Cross-hatch and label surfaces masked before bead-blasting/anodizing:
     - Precision O-ring / EPDM sealing glands requiring machined `Ra ≤ 1.6 µm` smoothness.
     - Bare-metal EMI ground contact bosses (if present).
     - Tight slip/press-fit alignment bores or datum pins.
5. **Cosmetic & Anodizing Rack-Mark Callouts:**
   - Label all visible exterior walls **`CLASS-A COSMETIC: NO TOOL MARKS, UNIFORM FINISH`**.
   - Explicitly mark **approved anodizing rack points** on hidden interior faces or internal tapped holes so contact marks never land on exterior walls.

## 3. PCBWay Material & Surface Finish Vocabulary

Use these exact callouts in the 2D drawing title block and PCBWay portal quote notes:

| Part | Material | PCBWay Surface Finish Callout | Manufacturing Notes |
|---|---|---|---|
| **Main Shell (Production)** | Aluminum `6061-T6` | **Bead Blast (`#120`–`#150` glass bead) + Matte Black Anodize (Type II)** | Type II film adds `5–20 µm` (minimal dimensional shift) and best matches the matte-black **UwU Stealth**. Avoid Type III hard anodize unless wear overrides color match. |
| **Weighted Base** | `C36000` Brass **or** `304` Stainless Steel | **304 SS:** Bead Blast `#120` + Clear Passivation (or Fine Brushed / Black Oxide / PVD Black)<br>**C36000 Brass:** Bead Blast `#120` + Matte Clear Lacquer or PVD Black | Raw brass oxidizes and fingerprints; always specify clear coat or PVD. Hide base fastener counterbores under the flush matte-black silicone foot pad. |
| **Diffuser Rim** | Polycarbonate (`PC`) | **Production (CNC):** Clear PC left **as-machined matte/frosted** + smoky-grey translucent tint/dye *(or CNC Smoked-Grey PC stock — confirm in quote notes)*<br>**Low-Qty / Proto:** SLA Translucent Resin dyed smoky grey | As-machined frosted PC naturally diffuses the 6× `SK6812MINI-E` **Ambient RGB** LEDs with zero hotspots (omit vapor polishing). |
| **Early Proto Shell** | `HP PA12` Nylon (MJF) | **MJF PA12 — Dyed Black** *(add **Vapor Smoothed + Dyed Black** for airtight `150 cm³` acoustic chamber tests)* | Raw MJF PA12 is dark grey and slightly porous; dyeing matches aesthetic, vapor smoothing (or internal sealant) guarantees airtight acoustic sealing. |
