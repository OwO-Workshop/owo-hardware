---
name: pcbway-package
description: Package an OwO Terminal or OwO Pad hardware revision for PCBWay turnkey fabrication (4-layer Black & Gold PCB/PCBA, CNC 6061 aluminum shell, Weighted Base, Diffuser Rim, or MJF PA12 prototype). Use when exporting KiCad 10 (kicad-cli) / build123d manufacturing outputs per ADR-0014, validating a hardware/releases/<rev>/pcbway/ bundle, or quoting PCB/PCBA via the PCBWay Partner API.
---

Produce a deterministic, **zero-EQ** PCBWay release bundle at `hardware/releases/<rev>/pcbway/` from **KiCad 10** (`kicad-cli`) and **`build123d`** (`OpenCASCADE OCP` + `cairosvg` 2D CNC PDFs) per `ADR-0014`.

## Release layout

Keep `01`–`05` unzipped at the release root — PCBWay quotes PCB/PCBA, CNC, and 3D printing on separate portal tabs. Zip only the Gerber/drill archive inside `01-pcb-pcba/`.

```text
hardware/releases/<rev>/pcbway/
├── 01-pcb-pcba/
│   ├── uwu-mobo-<rev>-gerbers.zip        # Flat ZIP: RS-274X layers + Excellon .drl/.txt + FAB-NOTES.txt
│   ├── uwu-mobo-<rev>-BOM.xlsx           # .xlsx (preferred) or .csv
│   ├── uwu-mobo-<rev>-CPL.csv            # Pick-and-Place (mm, bottom-left origin)
│   ├── uwu-mobo-<rev>-Assembly-Top.pdf   # Pin-1, polarity, DNP, reverse-mount LEDs
│   ├── uwu-mobo-<rev>-Assembly-Bottom.pdf
│   └── FAB-NOTES.txt                     # Identical to copy inside Gerber ZIP
├── 02-cnc-aluminum-shell/
│   ├── uwu-shell-main-<rev>.step         # Single solid body, AP214/AP242
│   └── uwu-shell-main-<rev>-drawing.pdf  # Tolerances, M2/M2.5/M3 threads, bead-blast + anodize, masking
├── 03-cnc-weighted-base/
│   ├── uwu-base-weighted-<rev>.step      # Single solid body, AP214/AP242
│   └── uwu-base-weighted-<rev>-drawing.pdf
├── 04-diffuser-rim/
│   ├── uwu-diffuser-rim-<rev>.step       # Single solid body, AP214/AP242
│   └── uwu-diffuser-rim-<rev>-drawing.pdf
└── 05-mjf-prototype/                     # Pre-CNC fit and acoustic tests
    ├── uwu-shell-proto-mjf-<rev>.3mf     # Preferred (embeds mm units)
    └── uwu-shell-proto-mjf-<rev>.stl     # Binary fallback
```

## Workflow

### 1. Clear pre-flight gates

Verify every in-scope gate in **KiCad 10 (`kicad-cli`)** and **`build123d`** before exporting:

- **ERC, DRC & stackup:** Zero ERC errors (`kicad-cli sch erc --exit-code-violations`) and zero DRC errors (`kicad-cli pcb drc --exit-code-violations`) against the locked PCBWay 4-layer `.kicad_dru` rules; 4-layer FR-4, `1.6 mm` thickness, `90 Ω ±10%` USB 2.0 diff pairs on L1 over continuous L2 GND.
- **Black & Gold PCB finish & fine-pitch FPC:** Lock **Matte Black LPI solder mask (`≥0.127 mm` / `5 mil` minimum dam) + ENIG `2U"` immersion gold + White silkscreen** (lead-free RoHS, with optional DRC-safe exposed-ENIG gold branding accents) across **OwO Terminal V3 PCB**, **OwO Pad 4-layer PCB**, and **OwO Pad `1.5 mm` FR-4 switch plate** (never HASL, never green solder mask); verify `0.3 mm` pitch `Hirose FH35C-45S-0.3SHW(50)` solder-mask web/gang-open clearance and reduced `.GTP` stencil paste apertures, plus window-pane paste on QFN/WSON thermal pads.
- **BOM hygiene:** Cross-check every MPN against `hardware/BOM.md` Tier-1 vendors and live DigiKey/LCSC stock; mark bench-only `Recovery Pads` (`GND`/`EN`/`GPIO0`) and unpopulated parts **`DNP`**; confirm Pin-1 dots and reverse-mount `SK6812MINI-E` polarity for the Assembly PDF.
- **CNC & MJF drawings (when mechanical parts are in scope):** Confirm one solid body per `.step`; verify `2D .pdf` callouts for Poron/EPDM rear speaker perimeter gasket and EMI masking (zero O-rings per `ADR-0011`), `M2`/`M2.5` tapped threads (depth + mask/chase), `#120`–`#150` bead-blast + Type II matte-black anodize with internal racking points, and `HP PA12` dyed-black on `05-mjf-prototype/`.

*Done when:* Every in-scope gate above passes with zero open blockers, and any deliberate exception is logged in `FAB-NOTES.txt` or the part's 2D drawing.

### 2. Export PCB & PCBA (`01-pcb-pcba/`)

Read [`references/pcb-pcba-schemas.md`](references/pcb-pcba-schemas.md) for the RS-274X/Excellon layer table, KiCad 10 (`kicad-cli`) export commands & Jobset settings, BOM/CPL schemas, `FH35C` stencil rules, Pin-1 Assembly PDF checklist, and `FAB-NOTES.txt` template.

- Export positive-polarity RS-274X Gerbers + Excellon PTH/NPTH drills (`.drl` or `.txt`) with origin `(0,0)` at bottom-left, bundle them **flat** (no subfolders) with `FAB-NOTES.txt` (explicitly specifying Matte Black LPI solder mask, ENIG `2U"` immersion gold, and White silkscreen) into `uwu-mobo-<rev>-gerbers.zip`, and verify outline, USB-C shield slots, `SK6812MINI-E` cutouts, drills, and silkscreen in PCBWay's Online Gerber Viewer.
- Export normalized BOM (`.xlsx`/`.csv`), CPL (`.csv`, mm, matching bottom-left origin, omitting THT-only and `DNP` rows), vector Assembly/Polarity PDF(s), and standalone `FAB-NOTES.txt`.

*Done when:* All `01-pcb-pcba/` deliverables exist, match schemas in [`references/pcb-pcba-schemas.md`](references/pcb-pcba-schemas.md), and render cleanly in the Gerber viewer.

### 3. Export CNC & MJF deliverables (`02`–`05`)

Read [`references/cnc-mjf-specs.md`](references/cnc-mjf-specs.md) for `build123d` single-body STEP AP214/AP242 rules, automated `cairosvg` 2D PDF tolerance/thread/masking/racking callouts, and PCBWay material/finish vocabulary.

- Populate each in-scope folder (`02-cnc-aluminum-shell/`, `03-cnc-weighted-base/`, `04-diffuser-rim/`) with one solid `.step` and its paired 2D `.pdf` drawing.
- For pre-CNC EVT fit checks (`ADR-0011` rear-firing factory-sealed audio — zero DIY acoustic chamber), populate `05-mjf-prototype/` with `.3mf` (and binary `.stl` fallback) sized with `+0.15–0.20 mm` MJF clearance and heat-set insert bosses.

*Done when:* Every in-scope mechanical folder contains a valid 3D model and (for CNC parts) a matching 2D `.pdf` with material, finish, threads, masking, and critical tolerances boxed.

### 4. Run the validation gate

Run the release validator from repo root (add `--pcb-only` or `--mjf-only` for partial prototype spins):

```bash
python3 .claude/skills/pcbway-package/scripts/validate_pcbway_package.py hardware/releases/<rev>/pcbway
```

The script fails **red** on missing 4-layer Gerber/outline/drill files, nested paths or corrupt ZIPs, top-level ZIP bundles, zero-byte files, `FAB-NOTES.txt` missing Matte Black solder mask / ENIG `2U"` immersion gold or requesting HASL/green, empty required BOM columns, Qty/designator count mismatches, BOM↔CPL SMT designator mismatches, or missing CNC 2D PDFs. Fix every error and re-run until **green**.

*Done when:* Validator exits `0` (`GREEN`) with zero errors and every file in `hardware/releases/<rev>/pcbway/` is accounted for.

### 5. Optional Partner API quote (PCB/PCBA only)

Skip this step if `PCBWAY_API_KEY` is unavailable or only CNC/MJF parts are quoted.

- When `singlebarrellabs/pcbway-mcp-server` is configured with `PCBWAY_API_KEY` (loaded via a scoped script from the operator credential store or operator env; keep key values out of logs and output), run parametric PCB/PCBA and freight quotes (`pcbway_quote`, freight lookup) for the validated `01-pcb-pcba/` board specs. See `docs/research/pcbway-submission-and-mcp.md` for full MCP/API limits.
- **Scope limit:** The Partner API handles PCB/PCBA parametric quotes and orders only — upload the Gerber ZIP, BOM, CPL, PDFs, and all CNC/MJF deliverables through PCBWay's web portals.
- **Order guardrail:** Report the quote breakdown and stop for explicit human sign-off before invoking any order-placement or payment endpoint.

*Done when:* Quote summary (unit price, tooling/stencil, freight, lead time) is reported or manual web-portal upload steps are confirmed, with zero unauthorized orders placed.
