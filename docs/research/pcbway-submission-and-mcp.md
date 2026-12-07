# PCBWay MCP, API & Manufacturing Submission Spec Research (`owo-terminal`)

Research baseline for exporting turnkey manufacturing packages from **Autodesk Fusion 360 + Fusion Electronics** to **PCBWay** covering: 4-layer **Single Motherboard** (PCB + PCBA), CNC `6061-T6` aluminum shell, CNC **Weighted Base** (`C36000` brass / `304` SS), **Diffuser Rim** (smoky translucent PC), and MJF `PA12` early prototypes.

For the executable packaging workflow derived from this research, see [`.claude/skills/pcbway-package/SKILL.md`](../../.claude/skills/pcbway-package/SKILL.md).

---

## 1. PCBWay MCP Servers, APIs & CAD Plugins

### 1.1 MCP Server Availability

| Project | Type | Repo / Package | Capabilities | Auth & Limitations |
|---|---|---|---|---|
| **Official PCBWay MCP** | — | **None** | N/A | PCBWay does not publish an official MCP server. |
| **`pcbway-mcp-server`** | Community (Open Source) | GitHub: `https://github.com/singlebarrellabs/pcbway-mcp-server`<br>npm: `pcbway-mcp-server` (`npx pcbway-mcp-server`) | Wraps PCBWay Partner API (`https://api-partner.pcbway.com`) into **16 MCP tools**: PCB instant quote (`pcbway_quote`), SMT assembly pricing, freight/shipping estimate, place/confirm/cancel/track order, package payment/cancel, account balance/coupons/points, and country/state/city lookups. | Requires `PCBWAY_API_KEY` from PCBWay partner support (not self-serve). Covers **PCB/SMT parametric quotes & orders only** — no CNC/3D printing endpoints; binary Gerber/BOM/STEP uploads still belong on the web portal (or partner-tier upload workflow). |

### 1.2 PCBWay Partner Web API

- **Base URL:** `https://api-partner.pcbway.com`
- **Known Endpoints:** `POST api/Pcb/PcbQuotation`, `POST api/Pcb/GetFreightByOrder`, `POST api/Pcb/PlaceOrder`, plus order status/tracking and package endpoints.
- **Access Model:** **Not public self-serve.** Requires manual partner/BD onboarding through PCBWay support to obtain a static API key (`PCBWAY_API_KEY`).
- **Scope Limit:** PCB + PCBA quoting/ordering only. No public API for CNC machining instant quoting or MJF 3D printing uploads.

### 1.3 Official & Community CAD Plugins

| CAD Suite | Official PCBWay Plugin? | Details / Repo URL |
|---|---|---|
| **KiCad** | **Yes** (Official, in KiCad PCM) | `https://github.com/pcbway/PCBWay-Plug-in-for-Kicad` — one-click export of Gerbers, IPC netlist, BOM, and PnP directly into PCBWay cart. |
| **FreeCAD** | **Yes** (Official) | `https://github.com/pcbway/PCBWay-Plug-in-for-FreeCAD` — pushes 3D parts to PCBWay CNC/3D quote. |
| **Autodesk Fusion 360 / Fusion Electronics** | **No** | No official PCBWay add-in. Use native Fusion Electronics **CAM Processor** + **Quick Export** and Fusion 360 **STEP / PDF Drawing** exports. Community helpers: `https://github.com/opiopan/PCBModelHelper` (ECAD-MCAD 3D modeling) and `https://github.com/RoodsBurger/eagle-pcb-studio`. |
| **Autodesk EAGLE** | **No** (Design rules + ULPs only) | Official PCBWay DRC rules: `https://github.com/pcbway/PCBWay-Design-Rules` (`.dru` files). Official PCBWay guides use EAGLE's CAM Processor (`example_4_layer.cam`, `excellon.cam`) plus `eagle_bom.ulp` and `eagle_smt.ulp`. |

**Takeaway for `owo-terminal`:** Do **not** depend on a PCBWay MCP or Fusion plugin for production release packaging. Automate clean, deterministic local export validation and ZIP bundling (via `.claude/skills/pcbway-package/`) for zero-EQ manual upload to PCBWay's web portals, and treat `singlebarrellabs/pcbway-mcp-server` as optional if/when a PCBWay Partner API key is approved.

---

## 2. PCBWay PCB + PCBA Submission Specs (Fusion Electronics / EAGLE)

Applies to the **OwO Terminal Single Motherboard** (4-layer FR-4, 1.6 mm, ENIG, matte-black soldermask, 90 Ω USB 2.0 diff pairs, Tier-1 BOM with `0603` passives + `FH35C-45S-0.3SHW(50)` 0.3 mm pitch FPC + QFN/WSON ICs).

### 2.1 Gerber & Excellon Drill Specification

- **Format:** **Gerber RS-274X** (embedded apertures; strongly preferred by PCBWay over Gerber X2 to avoid parser/EQ hiccups).
- **Polarity:** **Positive image** on all layers — ensure **"Negative image" is UNCHECKED** in Fusion/EAGLE CAM Processor (especially solder mask).
- **Origin:** Set board origin `(0,0)` cleanly at the **bottom-left corner** of the board outline so Gerbers, Drills, and Pick-and-Place share identical coordinates.
- **Required Layer Files (single flat `.zip` archive):**

| Layer | 2-Layer | 4-Layer (`owo-terminal`) | PCBWay Standard Extension | Fusion Electronics Source Layers |
|---|:---:|:---:|---|---|
| Top Copper (L1 — Signal/USB) | Yes | Yes | `.GTL` | `1 Top`, `17 Pads`, `18 Vias` |
| Inner Layer 2 (L2 — Solid GND) | — | Yes | `.GL2` | `2 Route2`, `17 Pads`, `18 Vias` |
| Inner Layer 3 (L3 — Power/Signal) | — | Yes | `.GL3` | `15 Route15`, `17 Pads`, `18 Vias` |
| Bottom Copper (L4 — Signal/GND) | Yes | Yes | `.GBL` | `16 Bottom`, `17 Pads`, `18 Vias` |
| Top Solder Mask | Yes | Yes | `.GTS` | `29 tStop` |
| Bottom Solder Mask | Yes | Yes | `.GBS` | `30 bStop` |
| Top Silkscreen | Yes | Yes | `.GTO` | `21 tPlace`, `25 tNames` |
| Bottom Silkscreen | Yes | Yes | `.GBO` | `22 bPlace`, `26 bNames` |
| Top Solder Paste (SMT Stencil) | Yes | Yes | `.GTP` | `31 tCream` |
| Bottom Solder Paste | Optional | If bottom SMT | `.GBP` | `32 bCream` *(omit if strictly single-sided SMT)* |
| Board Outline & Cutouts | Yes | Yes | `.GKO` (or `.GM1`) | `20 Dimension` **+** `46 Milling` *(mandatory for USB-C shield slots and reverse-mount `SK6812MINI-E` cutouts)* |
| Plated Drill (PTH) | Yes | Yes | `.DRL` / `.TXT` / `.XLN` | `44 Drills` (Excellon 2:4 or 2:5 / metric 3:3, leading zero suppression) |
| Non-Plated Drill (NPTH) | If present | Yes | `*-NPTH.DRL` / `.TXT` | `45 Holes` *(keep copper-free to avoid PTH/NPTH EQs)* |

- **Fusion Electronics Export Workflow:**
  1. Load PCBWay `.dru` constraints (`PCBWay-Design-Rules`) and run **DRC** (zero errors).
  2. Open `Manufacturing` → **CAM Processor** → Load `example_4_layer.cam` (verify `.GL2`/`.GL3`, RS-274X, positive mask, `20 Dimension` + `46 Milling` in Profile, separate Excellon PTH/NPTH drill).
  3. Alternatively use `Manufacturing` → **Export Gerber, NC Drill, Assembly and Drawing Outputs** for a unified bundle, then verify filenames match PCBWay extensions.
  4. **Mandatory Pre-Flight Check:** Upload the Gerber `.zip` to **PCBWay Online Gerber Viewer** before submitting to confirm outline, slots, drill alignment, and silkscreen readability.

### 2.2 Bill of Materials (BOM) Specification

- **Accepted Formats:** `.xlsx` (preferred) or `.csv`. **Never submit `.pdf` BOMs.**
- **Required & Recommended Columns (Turnkey PCBA):**

| Column Header | Required | Rules / `owo-terminal` Notes |
|---|:---:|---|
| `Line #` | Yes | Sequential integer (`1, 2, 3...`). |
| `Designator` | Yes | Comma-separated (`R1, R2, R5`). Must match silkscreen and Centroid CSV character-for-character. |
| `Qty` | Yes | Exact count of designators on that line. |
| `Manufacturer` | Yes (Turnkey) | Tier-1 vendor (`Espressif`, `Microchip`, `Texas Instruments`, `Silicon Labs`, `Analog Devices`, `STMicroelectronics`, `Hirose`, `Yageo`, `Murata`). |
| `MPN` | Yes (Turnkey) | Exact Manufacturer Part Number (e.g., `ESP32-S3-WROOM-1-N16R8`, `USB2514B-AEZC`, `LM27762DSSR`, `FH35C-45S-0.3SHW(50)`). |
| `Description` | Yes | For passives, explicitly include **Value + Tolerance + Voltage + Dielectric** (e.g., `100nF 10% 16V X7R 0603`). |
| `Package` | Yes | Standard footprint (`0603`, `QFN-36`, `QFN-28`, `TQFN-16`, `12-WSON`, `SOT-23-6`, `SMD-3225`). |
| `Type` | Yes | `SMT`, `THT`, or `Hybrid` (e.g., USB-C 16-pin receptacles with TH shield tabs = `Hybrid` or `SMT` with TH note). |
| `Supplier` / `Supplier PN` | Recommended | DigiKey / Mouser / LCSC SKU to eliminate quoting ambiguity and speed turnkey sourcing. |
| `Remarks` | Recommended | Mark unpopulated items **`DNP`** / **`Do Not Populate`** (e.g., internal `GND`/`EN`/`GPIO0` **Recovery Pads** or optional debug headers). List approved drop-in alternates (e.g., `Alt: TLV75533PDBVR`, `Alt: Bourns SRP4020TA-3R3M`) and explicitly flag **"No substitutions without approval"** on Tier-1 silicon. |

- **EAGLE Legacy ULP:** `eagle_bom.ulp` (schematic editor, `Values` + `CSV` + `,`). In Fusion Electronics, export BOM CSV and normalize headers to the table above.

### 2.3 Centroid / Pick-and-Place (CPL) Specification

- **Accepted Formats:** `.csv` (preferred) or `.xlsx`.
- **Required Columns & Conventions:**

| Column | Format / Convention |
|---|---|
| `Designator` | Exact match to BOM and silkscreen (e.g., `U1`, `R12`, `D1`). Omit THT-only parts. |
| `Mid X` | Component geometric center X in **mm** (recommended) relative to board origin `(0,0)`. |
| `Mid Y` | Component geometric center Y in **mm** relative to board origin `(0,0)`. |
| `Layer` | `Top` or `Bottom`. |
| `Rotation` | Degrees `0`–`360` CCW relative to library zero-orientation. |

- **Fusion Electronics Export Workflow:**
  1. `MANUFACTURING` → **CAM Processor** → `Assembly` → **Pick and Place**.
  2. Set **Output Type** = **`CSV`** (replaces legacy EAGLE `mountsmd.ulp` `.mnt`/`.mnb`).
  3. Check **Include Headers**.
  4. Export Top (and Bottom if applicable); if double-sided, merge into a single `*_CPL.csv` with explicit `Layer` column (`Top`/`Bottom`).
  5. Open in a text editor / spreadsheet and verify column headers (`Designator,Mid X,Mid Y,Layer,Rotation`), mm units, and zero NaN/blank rows.

### 2.4 Assembly Drawing & Fab Notes (`FAB-NOTES.txt`)

Include both inside the PCBA submission package to eliminate PCBWay Engineering Queries (EQs):

1. **Assembly Drawings (`*_Assembly-Top.pdf`, `*_Assembly-Bottom.pdf`):**
   - Vector PDF showing board outline, courtyard outlines, legible Reference Designators (including parts where silkscreen was omitted for density), and **explicit polarity / Pin-1 markers**:
     - Pin-1 dots/chamfers on `USB2514B` (QFN-36), `CP2102N` (QFN-28), `MAX98357A` (TQFN-16), `LM27762` (12-WSON), `TPS562201`, `TPS2553` (×2), `USBLC6-2SC6` (×2), `SN74LV1T34`, and `FH35C-45S-0.3SHW(50)` (Pin 1 vs Pin 45).
     - Cathode/Pin-1 chamfer on all 6× `SK6812MINI-E` (plus explicit **reverse-mount / bottom-emitting orientation** callout).
     - Positive terminal on `470 µF` bulk capacitor.
     - Explicit `DNP` shading/labels for bench-only `GND`/`EN`/`GPIO0` **Recovery Pads**.
2. **Fabrication Notes (`FAB-NOTES.txt` + fab drawing layer/PDF):**
   - **Layer Count & Stackup:** 4-layer FR-4 (TG150+), **1.6 mm** ±10% finished thickness; L1 (Top Signal) / L2 (Solid GND) / L3 (Power/Signal) / L4 (Bottom Signal/GND); 1 oz outer copper, 0.5 oz or 1 oz inner copper.
   - **Impedance Control:** **90 Ω ±10% differential** on L1 USB 2.0 `D+`/`D-` pairs (Upstream USB-C → `USB2514B` → UwU port / `ESP32-S3` / `CP2102N`) referenced to continuous L2 GND plane. Typical PCBWay 1.6 mm 4-layer L1–L2 prepreg (~0.185–0.21 mm, `Dk ≈ 4.4–4.7`, 1 oz Cu) puts 90 Ω diff pairs near **0.20–0.22 mm width / 0.10–0.15 mm gap** — verify in PCBWay's Impedance Calculator (`https://www.pcbway.com/pcb_prototype/impedance_calculator.html`) and authorize PCBWay CAM to adjust trace width/gap slightly per batch prepreg stackup.
   - **Surface Finish:** **ENIG** (2U" gold) — **do NOT use Lead-Free HASL**; ENIG coplanarity is mandatory for the 0.3 mm pitch 45-pin `FH35C` FPC connector, `LM27762` WSON, and QFN thermal pads.
   - **Solder Mask & Silkscreen:** **Matte Black** solder mask, **White** silkscreen.
   - **Order Number Placement:** Request *"Remove order number"* (or *"Place PCBWay order number on Bottom silkscreen away from ESP32-S3 antenna keepout"*).
   - **Compliance:** Lead-free RoHS, IPC-A-600 Class 2 (PCB), IPC-A-610 Class 2 (PCBA), 100% electrical flying-probe test.

---

## 3. PCBWay CNC Machining & 3D Printing Specs (Fusion 360)

### 3.1 3D CAD File Formats

| Process | `owo-terminal` Parts | Preferred 3D Format | Fusion 360 Export Notes |
|---|---|---|---|
| **CNC Machining** | Main Shell (`6061-T6` Al), **Weighted Base** (`C36000` Brass or `304` SS), **Diffuser Rim** (`PC`) | **`.step` / `.stp` (AP214 or AP242)** *(PCBWay also accepts `.x_t`, `.iges`, `.sldprt`)* | Export **one solid body per `.step` file** (`Right-click component > Export > STEP`). Never upload a multi-body assembly into a single CNC line item. Model cosmetic chamfers/fillets; model **tap-drill minor diameter** for internal threads (do NOT rely solely on modeled 3D helical threads — call threads out on the 2D PDF). |
| **MJF 3D Printing** | Early structural/acoustic prototypes (`HP PA12`) | **`.3mf`** (preferred — embeds mm units) or **`.stl`** (binary, high refinement) *(PCBWay also accepts `.step`)* | Set mesh deviation ≤0.01 mm. Design mating clearances **+0.15–0.20 mm** over CNC nominal to account for MJF accuracy (**±0.2% or ±0.3 mm floor**). Size bosses for brass heat-set inserts (`M2.5`/`M3`) instead of printed threads. |

### 3.2 2D Engineering Drawings (`.pdf` from Fusion 360 Drawing Workspace)

PCBWay does not require a 2D PDF for loose ISO 2768-m parts, **but a 2D PDF is MANDATORY for every `owo-terminal` CNC part** because our enclosure relies on tapped holes, tight acoustic/display fits, anodize masking, and cosmetic surfaces.

**Every CNC 2D PDF must include:**
1. **Title Block:** Part Number, Revision (`v1.0`), Material Grade, Surface Finish, Units (`mm`), Projection (`Third-Angle` / `First-Angle`), General Tolerance (**ISO 2768-m** for metals; **ISO 2768-c** for plastics; PCBWay precision capability down to **±0.01 mm** where explicitly boxed).
2. **Critical Tight Tolerances (Boxed / Explicit ±):**
   - AMOLED `2.41"` glass bezel opening & VHB recess depth (±0.05 mm).
   - **Hidden Coupling** recessed USB-C pocket geometry & **UwU Stealth** alignment datum (±0.05 mm).
   - **Sealed Acoustic Chamber (`150 cm³`)** O-ring / EPDM gasket groove width, depth, and mating flange flatness (±0.05 mm, flatness `0.05 mm`).
   - Speaker (`DMA45-4`) & passive radiator (`DMA58-PR`) mounting flange seats and screw-hole pattern true position.
   - **Weighted Base** alignment step & recessed silicone foot-pad pocket depth (±0.10 mm).
3. **Tapped Threads:** Call out nominal size, pitch, class, thread depth, and tap-drill depth explicitly (e.g., `4× M2.5×0.45-6H ↧6.0 / ⌀2.05 ↧8.0`, `4× M3×0.5-6H ↧8.0`). Specify whether threads are **masked/plugged during anodizing** or chased post-anodize.
4. **Cosmetic & Racking Callouts:**
   - Label exterior faces **`CLASS-A COSMETIC: NO TOOL MARKS, UNIFORM FINISH`**.
   - **Anodizing Rack Marks:** Explicitly designate **approved racking points** (e.g., internal tapped holes or hidden interior faces) so PCBWay does not leave visible contact marks on exterior walls.
5. **Masking Callouts:** Hatch and label any faces requiring masking prior to bead-blasting/anodizing (e.g., bare-metal EMI ground contact bosses, tight slip/press-fit alignment bores, or precision O-ring sealing glands requiring machined `Ra ≤ 1.6 µm` smoothness).

### 3.3 Part-by-Part Material & Finish Callouts (PCBWay Vocabulary)

| Part | Material | PCBWay Surface Finish Callout | Manufacturing Notes |
|---|---|---|---|
| **Main Shell (Production)** | Aluminum `6061-T6` | **Bead Blast (`#120`–`#150` glass bead) + Matte Black Anodize (Type II)** | Type II film adds `5–20 µm` (minimal dimensional shift). Avoid Type III Hard Anodize (`20–25 µm/side` build-up) unless wear resistance overrides color match — Type II matte black matches the Wooting **UwU Stealth** finish best. |
| **Weighted Base** | `C36000` Brass **or** `304` Stainless Steel | - **304 SS:** Bead Blast `#120` + Clear Passivation (or Fine Brushed / Black Oxide / PVD Black)<br>- **C360 Brass:** Bead Blast `#120` + Matte Clear Lacquer / PVD Black *(raw brass oxidizes/fingerprints)* | Specify recessed pocket on underside for flush matte-black silicone foot pad (3M adhesive); keep fastener counterbores hidden underneath the pad. |
| **Diffuser Rim** | Polycarbonate (`PC`) | **Option A (Production):** CNC Clear PC left **as-machined matte/frosted** + smoky-grey translucent tint/dye *(or CNC Smoked-Grey PC stock — confirm via PCBWay quote note)*<br>**Option B (Low-Qty / Proto):** SLA Translucent Resin dyed smoky grey, or Vacuum-Cast tinted PU | PCBWay notes CNC-machined polycarbonate naturally finishes **matte & translucent** without vapor polishing — ideal for diffusing 6× `SK6812MINI-E` LEDs evenly with zero hotspots. |
| **Early Proto Shell** | `HP PA12` Nylon (MJF) | **MJF PA12 — Dyed Black** *(optional: **Vapor Smoothed + Dyed Black** for airtight acoustic chamber testing)* | Raw MJF PA12 is dark grey and slightly porous; dyeing black gives visual match, and vapor smoothing (or internal epoxy/coat) ensures an airtight `150 cm³` chamber during acoustic tests. |

---

## 4. Turnkey Folder & ZIP Layout (`owo-terminal`)

PCBWay quotes **PCB + PCBA**, **CNC Machining**, and **3D Printing** in separate upload portals (which then combine into one cart/order). Structure every release tag (`hardware/releases/<rev>/pcbway/`) identically so uploading a full turnkey kit is drag-and-drop and zero-error:

```text
hardware/releases/<rev>/pcbway/
├── 01-pcb-pcba/                           # Upload to: PCBWay PCB + PCB Assembly Quote
│   ├── uwu-mobo-<rev>-gerbers.zip         # Flat ZIP: .GTL .GL2 .GL3 .GBL .GTS .GBS .GTO .GBO .GTP .GKO + PTH/NPTH .DRL/.TXT + FAB-NOTES.txt
│   ├── uwu-mobo-<rev>-BOM.xlsx            # Turnkey BOM (Line#, Designator, Qty, Mfr, MPN, Desc, Pkg, Type, Supplier PN, Remarks/DNP)
│   ├── uwu-mobo-<rev>-CPL.csv             # Pick-and-Place (Designator, Mid X, Mid Y, Layer, Rotation; mm; origin bottom-left)
│   ├── uwu-mobo-<rev>-Assembly-Top.pdf    # Pin-1, polarity, DNP, reverse-mount LED callouts
│   ├── uwu-mobo-<rev>-Assembly-Bottom.pdf # Include if any bottom-side parts or recovery pad legend
│   └── FAB-NOTES.txt                      # 4L FR-4 1.6mm, ENIG, Matte Black, 90Ω USB diff impedance, IPC Class 2
├── 02-cnc-aluminum-shell/                 # Upload to: PCBWay CNC Machining (Line Item 1)
│   ├── uwu-shell-main-<rev>.step          # Single solid body, AP214/AP242
│   └── uwu-shell-main-<rev>-drawing.pdf   # 6061-T6, #120/#150 bead blast + Matte Black Type II anodize, threads, tolerances, rack/mask callouts
├── 03-cnc-weighted-base/                  # Upload to: PCBWay CNC Machining (Line Item 2)
│   ├── uwu-base-weighted-<rev>.step       # Single solid body, AP214/AP242
│   └── uwu-base-weighted-<rev>-drawing.pdf # C36000 Brass or 304 SS, finish, foot-pad recess, counterbores, flatness
├── 04-diffuser-rim/                       # Upload to: PCBWay CNC Machining (Line Item 3) or 3D Printing SLA
│   ├── uwu-diffuser-rim-<rev>.step        # Single solid body, AP214/AP242
│   └── uwu-diffuser-rim-<rev>-drawing.pdf # Frosted/smoky translucent PC, light-pipe mating tolerances, gasket land
└── 05-mjf-prototype/                      # Upload to: PCBWay 3D Printing (MJF — Early Prototyping Only)
    ├── uwu-shell-proto-mjf-<rev>.3mf      # HP PA12, Dyed Black (+ optional vapor smoothing), heat-set insert bosses
    └── uwu-shell-proto-mjf-<rev>.stl      # Binary STL fallback (0.01 mm chord deviation)
```

*(Note: Never zip the entire top-level directory into one archive for PCBWay's quote form — only `uwu-mobo-<rev>-gerbers.zip` should be zipped; BOM, CPL, PDFs, `.step`, and `.3mf`/`.stl` upload directly to their respective fields.)*

---

## 5. Dual-Discovery Project Skill Path (Antigravity + Claude Code)

Verified against Antigravity's built-in `agy-customizations` docs (`SKILL.md`, `docs/skills.md`, `docs/json_configs.md`) and Claude Code's official skill discovery rules:

- **Antigravity native discovery:** `.agents/skills/<skill-name>/SKILL.md` (also `.agent/`, `_agents/`, `_agent/`) **and** explicit path manifests at `.agents/skills.json`.
- **Claude Code native discovery:** `.claude/skills/<skill-name>/SKILL.md` (traverses symlinks cleanly).

### Adopted Repo Layout (Zero-Symlink Cross-Platform)

- Store project skills canonically at **`.claude/skills/<skill-name>/SKILL.md`** (e.g., `.claude/skills/pcbway-package/SKILL.md`, with `references/` and `scripts/`).
- Commit **`.agents/skills.json`** at repo root:
  ```json
  {
    "entries": [
      { "path": ".claude/skills" }
    ]
  }
  ```
- **Result:** Claude Code discovers `.claude/skills/*/SKILL.md` natively; Antigravity discovers `.agents/skills.json` at repo root and loads `.claude/skills/` natively — zero symlinks (Windows/macOS/Linux safe) and zero file duplication.
