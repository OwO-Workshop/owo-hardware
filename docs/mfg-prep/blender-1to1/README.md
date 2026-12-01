# OwO 1:1 Datasheet-Exact Blender Master Assembly — 4 Rear-Speaker Variants & Tactile Toggle

> **100% millimeter-exact Blender 5.2.1 LTS mechanical verification** dynamically driven from verified manufacturer datasheets (`docs/research/exact-component-dimensions.md` + `/Volumes/Tabletop/.tmp/uwu-terminal/exact_part_dimensions.json`). Every single IC, connector, magnet, steel keeper, switch, keycap, AMOLED panel, curved FPC, rear-firing speaker, rotary encoder, and press-fit light pipe is modeled at 1:1 scale and verified collision-free via evaluated `mathutils.bvhtree.BVHTree` sweeps (`0` overlaps across all 4 variants + tactile toggle).

- **Clean Semantic Master `.blend` (World Origin `(0, 0, 0)`, Packed Textures):** `/Volumes/Tabletop/.tmp/uwu-terminal/owo_full_assembly_1to1.blend`
- **Full BVH + Analytical Clearance Report:** [clearance_audit.md](clearance_audit.md)
- **Exact Datasheet Dimensions Reference:** [exact-component-dimensions.md](../../research/exact-component-dimensions.md)

---

## 1. The 4 Evaluated OwO Terminal S1 Variants (All Sharing Identical Coplanar Plinth & `OwO Pad`)

All 4 variants preserve the exact **`78.0 mm`** width, **`20.0 mm`** vertical front dock wall, continuous **`35.0°`** AMOLED ramp (`BOE B024JMV-N50-6DP0`), **`6×`** precision-milled horizontal CNC flank ribs, **`2×`** recessed rear `GCT USB4105-GF-A` ports (`X = ±14.0, Z = 10.50 mm`), and laser-level coplanar lower plinth (`1.0 mm` recessed silicone foot → `3.5 mm` `C36000` satin-brass skirt → `2.2 mm` smoky frosted PC Diffuser Rim at `Z = 4.50–6.70 mm`, **`0.00 mm` step** across the docked `OwO Pad` seam).

| Variant | Outer Envelope (`W × D × H`) | Growth vs Locked `S1` | Rear Wall & Speaker Module | Key Clearances (BVH Verified, `0` Overlaps) | Best Fit |
|---|---|---|---|---|---|
| **0 · `S1 Speakerless`** *(Locked `ADR-0010`)* | **`78.0 × 58.0 × 47.0 mm`** | `Baseline` | Unbroken solid 6061-T6 rear wall · Zero audio hardware | `+9.56 mm` PCB→OLED · Empty upper-rear bay | Purest silent minimal cyberdeck (`9.5/10` CNC, `~$104` BOM) |
| **1 · `S1 Rear-Chime`** | **`78.0 × 58.0 × 47.0 mm`** | **`+0 D / +0 H`** | `PUI Audio ASE06008MR-LW150-R` (`60×30×10.3` + `1.0` gasket, `525 Hz`, `8 Ω`) behind `48×20 mm` `Ø1.5` hex micro-dot grille | Slope `+3.60 mm` norm · Ceil **`+1.00 mm`** *(tight vs ±0.5 ABS tol)* · X `+6.50 mm`/side · USB-C `+1.10 mm` · R/A JST `+0.35 mm` | Zero external growth chime/alert audio |
| **2 · `S1-Rear64`** | **`78.0 × 64.0 × 47.0 mm`** | **`+6 mm D / +0 H`** | `Same Sky CES-702817-34L200-67` (`70×28×19.0` max + `1.0` gasket, `380 Hz`, `4 Ω`, IP67) behind `56×19 mm` hex micro-dot grille | Slope `+2.87 mm` norm · Ceil `+2.00 mm` · X `+1.50 mm`/side · USB-C `+2.10 mm` · R/A JST `+1.35 mm` | **Sweet spot for full-bodied voice/Foley with zero height gain** |
| **3 · `S1-Rear67`** | **`78.0 × 67.0 × 50.0 mm`** | **`+9 mm D / +3 mm H`** | `Same Sky CES-693118-34L200` (`69.6×31×17.9` flanged + `1.0` gasket, `300 Hz`, `4 Ω`) behind `56×22 mm` hex micro-dot grille | Slope `+2.77 mm` norm · Ceil `+2.00 mm` · X `+1.70 mm`/side · USB-C `+2.10 mm` · R/A JST `+1.35 mm` | Warmest `300 Hz` response *(verify flange `.STEP` pre-CNC)* |

---

## 2. Optional Tactile Easter-Egg Toggle (Zero 2nd PCB, 100% Single-Board Fit)

Modeled at 1:1 datasheet dimensions on `S1-Rear64` (and geometrically compatible with ALL 4 variants):

1. **Right-Flank Knurled `C36000` Satin-Brass Rotary Dial + Push Switch:**
   - **Exact Tier-1 MPN:** `Bourns PEC11R-1215F-S0024` (code `1` = horizontal shaft parallel to PCB at `7.0 mm` centerline → **`Z_shaft = 15.90 mm`**; `24` detents, SPST push switch).
   - Mounted directly on the horizontal Terminal PCB (`Z_top = 8.90 mm`) at `+X` edge, `Y = 20.00 mm` — clears inner `35°` slope by **`+3.50 mm` normal** and clears the nearest rear speaker (`CES-702817`) by **`+15.25 mm`**.
   - Custom CNC 36-tooth knurled `C36000` brass dial (`Ø14.0 × 5.5 mm`, `Z = 8.90–22.90 mm`) sits inside a recessed `+X` flank pocket, protruding **`+3.50 mm`** proud and clearing the `Z = 6.70 mm` Diffuser Rim by **`+2.20 mm`**.
2. **`3×` Tamagotchi Micro Status Tally LEDs (`3× WS2812B-2020` + Straight Vertical `Ø1.5 mm` Frosted PMMA Light Pipes):**
   - Placed along the upper-right `35.0°` bezel cheek at **`X = +31.0 mm, Y = 28.8 / 32.0 / 35.2 mm`** (`Z_exit = 40.17 / 42.41 / 44.65 mm`) — **`+11.0 mm` ABOVE the docked `OwO Pad` XDA keycaps** so all 3 glowing retro PVM pips (teal / amber / coral) remain 100% unobstructed from seated eye angles!
   - Routes via **3 straight vertical `Ø1.5 mm` press-fit frosted PMMA rods** (with black silicone optical baffle sleeves) straight down to `3× WS2812B-2020` LEDs on the main Terminal PCB (`Z = 8.90 mm`, chained onto the existing 5V RMT bus — **zero extra GPIOs, zero 2nd PCB!**).

---

## 3. Datasheet P0 Fixes Verified in 3D

- **Co-Lowered Direct-Solder Pogo Match (`0.00 mm` Z mismatch):** Raising `OwO Pad` PCB `+0.50 mm` to `Z = 7.30–8.90 mm` aligns **`Mill-Max 829-22-004-20-001101`** and **`Mill-Max 399-10-104-10-008000`** (`MM #1940` flat gold targets, replacing the wrong `-009000` male pin header) dead-level at **`Z_pogo = 11.44 mm`** with zero riser mini-PCBs.
- **Brass Ballast Relief Pockets (`0` overlaps):** Local Terminal brass pocket (`Z = 4.20 mm`) clears `Mill-Max 829` tails (`Z = 5.85 mm`) by **`+1.65 mm`**; `-X` RF pocket (`Z = 3.50 mm`) gives **`+3.80 mm`** air gap under the `7.5 mm` `ESP32-S3` meander antenna; `OwO Pad` brass floor (`Z = 3.70 mm`) clears `Kailh CPG151101S11` underside sockets (`Z = 5.45 mm`) by **`+1.75 mm`** and `Mill-Max 399` tails (`Z = 5.70 mm`) by **`+2.00 mm`**.
- **Captive Magnet Retention & Pad USB-C Web:** `4× Ø8.0 × 3.0 mm` N52 magnets at `X = ±16.50, Z = 14.80 mm` sit behind `0.50 mm` blind 6061 skins clamped by `1.00 mm` Ni-plated `1018` steel bolted L-keepers (`2× M2×4`), while shifting Pad rear USB-C to **`X = -27.50 mm`** leaves a **`+2.12 mm`** solid 6061 aluminum web next to the left magnet channel.

---

## 4. Rendered 1:1 Studio Plates (`docs/mfg-prep/blender-1to1/`)

1. **`01_lineup_front34_4variants.png`** — All 4 docked variants (`V0–V3`) side-by-side Front 3/4 beside 1:1 LEGO `Part 3039 + 3069`.
2. **`02_lineup_side_profile_4variants.png`** — True orthographic side elevation comparing `+0 mm` vs `+6 mm D` vs `+9 mm D / +3 mm H` silhouettes + coplanar light bar.
3. **`03_lineup_rear34_grilles.png`** — Rear 3/4 lineup contrasting solid unbroken `V0` rear wall vs. `Ø1.5 mm` hex-pitch CNC micro-dot grilles (`V1–V3`) above dual USB-C.
4. **`04_xray_cutaways_all4.png`** — 2×2 translucent-shell X-Ray cutaway composite proving every internal IC, AMOLED+FPC, captive magnet, steel keeper, and rear speaker box with exact mm clearances.
5. **`05_tactile_easter_eggs_toggle.png`** — Side-by-side `Pure ADR-0002` vs. `+ Knurled Brass Dial + 3× Tamagotchi Micro Tally LEDs` with translucent X-Ray single-PCB proof inset.
6. **`06_pcb_topdown_populated_both.png`** — 1:1 orthographic top-down populated render of both `70.0 × 48.0 mm` Terminal and `72.0 × 34.5 mm` Pad matte-black ENIG motherboards with component callouts.
