# 3D IC & Connector Feasibility Audit — `v06` Stealth Cyberdeck Clamshell (`78.0 × 57.0 × 29.8 mm`)

- **Issue:** `#15` (sub-issue of Wayfinder Map `#1`)
- **Reference Design:** [`docs/mockups/mbp-variants/v06-thinkpad-cyber-clamshell/NOTES.md`](../../mockups/mbp-variants/v06-thinkpad-cyber-clamshell/NOTES.md) (`78.0 × 57.0 × 29.8 mm` closed: `22.6 mm` base + `7.0 mm` chamfered lid + `0.20 mm` bumper gap)
- **Primary Sourcing & Hinge Baseline:** [`docs/research/clamshell-panels-and-hinges.md`](../../research/clamshell-panels-and-hinges.md) (`#12`), [`hardware/BOM.md`](../../../hardware/BOM.md), [`docs/research/owo-pad-architecture.md`](../../research/owo-pad-architecture.md)
- **3D CAD Verification Script:** [`hardware/feasibility/v06-thinkpad-cyber-clamshell/build_cutaway.py`](../../../hardware/feasibility/v06-thinkpad-cyber-clamshell/build_cutaway.py) (Blender 5.2.1 LTS, 1:1 SI millimeter geometry, Cycles Metal GPU)

---

## 1. Executive Verdicts (Unified vs. Detachable)

| Architecture Evaluated | Stock `78.0 × 57.0 × 29.8 mm` Verdict | Revised-to-Pass Verdict | Summary of Physical Reality |
|---|---|---|---|
| **Unified Single-Motherboard `v06`**<br>*(continuous `72 × 51 mm` PCB, no `Y = 0` split, ESP32-S3 reads 3 MX switches directly)* | **TIGHT / FAIL (-1.40 mm Z)** *(stock `22.6 mm` base clashes full-height MX + DSA into closed lid)* | **PASS** *(with 3 minimal tweaks: `2.41"` AMOLED, `+2.5 mm` base Z → `25.1 mm` / `32.3 mm` closed, brass pods `Ø9.2 → Ø9.8 mm` + clutch `Ø7.4 → Ø9.0 mm`)* | **Best hinge architecture of any clamshell variant.** Twin exposed satin-brass pods fit `2× Southco ST-4A-8S-33` cleanly (`+5.2 mm` axial margin), leaving a `51.2 mm` hollow center clutch for a `20-pin` 1-layer RA copper GSG dynamic FPC (`R = 3.5 mm`). All Tier-1 ICs fit with `≥ +2.7 mm` clearance. **Caveat:** net sealed acoustic chamber is only **`~12–16 cm³`** (laptop micro-speaker class, `~10×` below `SPEC.md`'s `150 cm³` target). |
| **Detachable `OwO Pad` Split `v06`**<br>*(`26.5 mm` front Pad + `30.5 mm` rear Terminal at `Y = 0.0 mm`)* | **FAIL (IMPOSSIBLE)** | **FAIL** *(requires stretching total depth `+22–28 mm` to `~80–85 mm`, destroying the `v06` clamshell proportions)* | **4 simultaneous hard physical collisions verified in 3D CAD:** (1) `ESP32-S3` collides `−1.50 to −7.00 mm` into rear Host USB-C & front `Mill-Max 829` pogo / N52 magnets inside the `26.5 mm` internal Terminal Y-bay; (2) Pad rear USB-C overlaps Key 1 MX switch/socket by `3.82 × 1.90 mm`; (3) Pad N52 magnet bores punch `−0.50 mm` through the `Y = −3.0 mm` key well wall while `RP2040` (`11 × 11 mm` w/ fanout) overflows the `9.5 mm` wings; (4) `Ø28 mm` speaker breaches the `26.5 mm` rear cavity (`−1.50 mm`), collapsing net acoustic volume to **`~3.5–4.5 cm³`**. |

---

## 2. 1:1 Millimeter 3D X-Ray & Exploded Packaging Renders

### Isometric 3/4 Translucent X-Ray Cutaway (Left: Unified `v06` · Right: Detachable Split Collision Audit)

![v06 3D X-Ray Internals — Unified Single-PCB vs Detachable Split Red Collisions](./01-xray-internals.png)

### Exploded Datasheet Assembly Stackup (Unified `v06` — Feet to Chamfered CNC Lid)

![v06 Exploded Assembly Stackup — All Mechanical, PCB, Hinge, and Display Layers](./02-exploded-stackup.png)

---

## 3. Honest Display Verdict (`2.8"` vs. `2.69"` vs. `2.41"`) Inside the `7.0 mm` Lid

Cross-checking `v06`'s `78.0 × 52.0 × 7.0 mm` lid (clear internal pocket after `2.0 mm` top wall and `Y_local = −5.2 mm` rear brass-pod hinge notch = **`74.0 × 44.8 × 5.1 mm`**) against verified active Tier-1 display sourcing (`#12`):

| Candidate Panel | Real Glass Outline (`W × H × T`, mm) | Active Area (`mm`) | Lid Pocket Fit (`74.0 × 44.8 mm` clear) | `7.0 mm` Lid Z-Stack (`incl. Interposer + ZIF`) | MCU & Hinge Cable Impact | Honest Verdict |
|---|---|---|---|---|---|---|
| **`2.8"` Bare Color AMOLED** *(drawn in `v06` mockup)* | **Does Not Exist** *(only `2.8"` color panels are IPS TFT LCD `~67 × 45 × 2.5 mm`)* | *(`57.6 × 43.2` IPS TFT ref)* | TFT height `45.0 mm` vs `44.8 mm` (`−0.2 mm` tight) | **`6.70 mm` / `7.00 mm`** (barely clears; backlight glow destroys true OLED blacks) | Violates `ADR-0003` true-black AMOLED; adds LED backlight boost driver | **FAIL / REJECT** *(zero active Tier-1 bare color AMOLEDs exist at `2.8"`)* |
| **`2.69"` Good Display `GDOJ0269C01`** *(`RM69700`, `800×600` 4:3 AMOLED)* | **`56.60 × 47.25 × 0.505`** | `54.60 × 40.95` (`+24%` area vs `2.41"`) | **X:** `+17.40 mm` PASS<br>**Y:** **`−2.45 mm` FAIL** *(glass breaches `Y = −5.2` hinge notch!)* | **`6.25 mm` / `7.00 mm`** (`+0.75 mm` PASS) | **MIPI-DSI 2-lane ONLY!** Breaks `ADR-0001`: forces **`ESP32-P4` + `ESP32-C6`**, `1.8 V` LDO, `+4.6 V` `TPS65631W` PMIC, and **`$15–$25` micro-coax harness** (`+$20–$35/unit`) | **FAIL in stock `52 mm` lid** *(requires `+3.5 mm` deeper lid/base + full P4/coax redesign)* |
| **`2.41"` BOE `B024JMV-N50-6DP0`** *(`RM690B0`, `600×450` 4:3 AMOLED — Locked Baseline)* | **`51.56 × 38.72 × 0.90`** | `48.96 × 36.72` | **X:** `+22.44 mm` PASS<br>**Y:** **`+6.08 mm` PASS** *(clean chin above hinge notch!)* | **`6.65 mm` / `7.00 mm`** (`+0.35 mm` PASS w/ `1.90 mm` CNC alu roof!) | **Native `ESP32-S3-WROOM-1-N16R8` QSPI!** Uses passive `44 × 10 × 0.8 mm` Lid Interposer + cheap `$2` 1L RA copper dynamic FPC | **PASS (ONLY Viable Tier-1 AMOLED Pick)** |

### Exact `7.00 mm` Lid Z-Stack Verification (`2.41"` `B024JMV-N50-6DP0` + Lid Interposer)
1. `0.60 mm` Anti-Reflective Black Cover Glass (`Z_local = −2.40 → −1.80`)
2. `0.15 mm` OCA / Perimeter VHB (`−1.80 → −1.65`)
3. `0.90 mm` `B024JMV-N50-6DP0` AMOLED bare glass (`−1.65 → −0.75`)
4. `0.30 mm` Poron cushion pad (`−0.75 → −0.45`)
5. `0.80 mm` Lid Interposer PCB (`44.0 × 10.0 × 0.80 mm`, ENIG FR-4, `−0.45 → +0.35`)
6. `2.00 mm` `Hirose FH12-20S-0.5SH(55)` 20-pin ZIF (`+0.35 → +2.35`; `FH35C-45S` is only `0.90 mm` tall → `+1.25`)
7. `0.35 mm` Kapton / internal air clearance (`+2.35 → +2.70`)
8. `1.90 mm` CNC 6061 Aluminum lid back wall (`+2.70 → +4.60`; remains `1.42 mm` solid under the `0.48 mm` top armor groove)
- **Total = `7.00 mm` exact (`+0.35 mm` clearance above tallest ZIF) — `PASS`.**

---

## 4. Exact Millimeter Clearance & Collision Matrix (Unified vs. Detachable)

All values below are verified programmatically from true 1:1 datasheet geometry in `build_cutaway.py`:

| Subsystem / Component | Datasheet Envelope (`W × D × H`, mm) | Unified Single-PCB `v06` (`74 × 53 mm` cavity) | Detachable Split `v06` (`26.5 + 30.5 mm`) | Unified Verdict | Detachable Verdict |
|---|---|---|---|---|---|
| **5-Pin MX Switch + `Kailh CPG151101S11` + DSA Cap Z-Stack** | Kailh `1.85` below + PCB `1.60` + MX `15.20` (`5.0` plate + `6.6` housing + `3.6` stem) + DSA roof `2.20` = **`20.85 mm` active Z** | With `1.0` feet + `2.0` pocketed brass + `0.35` insulator: **`Z_cap_top = 24.20 mm`** vs closed lid glass `22.80 mm` → **`−1.40 mm` clash!** *(Fixed cleanly by `+2.5 mm` base Z → `25.1 mm` / `+1.10 mm` gap)* | Identical **`−1.40 mm` Z-clash** into closed lid glass | **TIGHT → PASS** *(w/ `+2.5 mm` base Z)* | **FAIL** *(stock `22.6 mm`)* |
| **Twin Satin-Brass Hinge Pods + `2× Southco ST-4A-8S-33`** | `Ø4.0 mm` shaft, `9.5 × 9.5 × 7.0 mm` boss/housing (`0.16 N·m` combined) | Pod axial width `12.20 mm` vs `7.00 mm` housing = **`+5.20 mm` margin**. Bump pod OD `Ø9.2 → Ø9.8 mm` (`+0.6 mm`) to meet full `9.5 mm` `J-ST-4A` boss spec. | Same mechanical fit on rear corners (`+5.20 mm` axial) | **PASS** *(Signature Win)* | **PASS** |
| **Hollow Center Clutch + `20-pin` Dynamic GSG FPC** | `10.5 mm` wide × `0.055 mm` 1L RA Cu FPC; `R ≥ 2.5 mm` floor / `3.5–4.0 mm` target | Clear span **`51.20 mm`** (`+40.70 mm` lateral margin!). Enlarge clutch OD `Ø7.4 → Ø9.0 mm` (`Ø7.4 mm` bore) for **`R = 3.5 mm` C-loop** (`25k–100k+` cycles). | Span OK (`51.20 mm`), but base `FH12-20S` (`Y ∈ [20.5, 26.1]`) crowds rear bay | **PASS** | **TIGHT** |
| **`ESP32-S3-WROOM-1-N16R8`** | `18.0 × 25.5 × 3.1 mm` (+ `7.5 mm` PCB antenna keepout) | Horizontal in left-rear bay (`X ∈ [−35.25, −9.75]`, `Y ∈ [+0.5, +18.5]`): **`+2.70 mm`** to Host USB-C, **`+5.90 mm`** to Key 1 switch. Antenna faces `-X` smoky PC diffuser reveal. | Available Y between N52 magnet pocket (`Y = 5.5`) and Host USB-C (`Y = 22.0`) is `16.50 mm` vs `18.00 mm` → **`−1.50 mm` HARD COLLISION** *(or `−6.0 to −7.0 mm` vertical!)* | **PASS** *(RF note: diffuser slot helps)* | **FAIL (RED #1)** |
| **`USB2514B` + `CP2102N` + `TPS562201` + `LM27762` + `MAX98357A` + `470 µF` + ESD/Load Switches** | `USB2514B` `6×6`, `CP2102N` `4×4`, `MAX98357A` `3×3`, `LM27762` `3×2`, `470 µF` `Ø6.3×5.8`, `4×4` ind., `2× TPS2553`, `2× USBLC6`, `SN74LV1T34` | All sit cleanly in center-rear strip (`X ∈ [−9.5, +12.5]`, `Y ∈ [0.0, 26.0]`) with `≥ 1.5 mm` courtyard spacing & short `90 Ω` USB routing. | Squeezed into `10.5 mm` strip between `Mill-Max 829` (`Y = 9.0`) and `FH12-20S` (`Y = 19.5`); no clean routing room for `470 µF` bulk cap + `3× TPS2553` + `3× USBLC6` + `DRV5032`. | **PASS** | **FAIL / TIGHT** |
| **`2×` Rear `GCT USB4105` USB-C + `6× SK6812MINI-E`** | `8.94 × 7.30 × 3.26 mm` (`8.5 mm` w/ pads); LEDs `3.2 × 2.8 mm` | Rear ports at `X = ±20.0`, `Y ∈ [21.2, 28.5]`, `Z = 6.8 → 10.06 mm` *(align shell cutout from `12.6 → 8.43 mm` to avoid daughterboard!)*. `6×` reverse-mount LEDs shine straight into Diffuser Rim. | Rear Host USB-C collides with `ESP32-S3`; Hub P1 USB-C collides with rear speaker zone. | **PASS** *(lower cutout Z)* | **FAIL** |
| **Detachable Pad `USB4105` + `Mill-Max 829/399` + `4× Ø6×3` N52 Magnets + `RP2040`/`GD25Q16E`/`TPS2116`/`TS3USB221A`** | Pad USB-C `8.94×7.30`, `RP2040` `7×7` (`11×11` w/ fanout), `GD25Q16E` `5×6`, `Mill-Max 829` `10.6×6.5`, N52 `Ø6×3` | **N/A (Eliminated in Unified!)** — saves `~$18/unit` BOM & reclaims `+14 mm` internal Y depth. | (a) Pad USB-C at `X = −27.5` overlaps Key 1 MX switch by **`3.82 × 1.90 mm`** (**RED #2**); (b) N52 magnet bores (`Y ∈ [−3.5, −0.5]`) punch **`−0.50 mm`** through `Y = −3.0` key well wall (**RED #3**); (c) `RP2040` (`11 × 11 mm` w/ fanout) overflows the `9.5 mm` side wings. | **N/A (Eliminated)** | **FAIL (RED #2 & #3)** |
| **Speaker Driver, Passive Radiator & Sealed Acoustic Chamber** | Spec target: `DMA45-4` (`46×46×26.1`) + `DMA58-PR` (`150 cm³`). Clamshell reality: `28×14×7.5 mm` racetrack + `22×10 mm` PR. | Fits **`28 × 14 × 7.5 mm` micro-speaker + `22 × 10 mm` PR** in right-rear sealed bay (`~12–16 cm³` net). **`DMA45-4` & `AS03604MR` (`Ø36×18`) are IMPOSSIBLE.** Laptop/MacBook timbre (`f3 ≈ 260–320 Hz`). | Claimed `Ø28 mm` round driver exceeds `26.5 mm` internal Terminal Y by **`−1.50 mm`** (**RED #4**). Real net acoustic chamber collapses to **`~3.5–4.5 cm³`** (`37×` below `150 cm³` spec — tinny smartphone-class audio). | **TIGHT** *(laptop-grade only; 10× below spec)* | **FAIL (RED #4)** |

---

## 5. Brutal PCBWay CNC / PCBA / Gift-Assembly Manufacturability Scorecard (`/10`)

Benchmarked directly against **`02 · Cyberdeck Wedge`** (`docs/mockups/02-cyberdeck-wedge/NOTES.md`, `~112 cm³`, native `DMA45-4` + `DMA58-PR`, 1-piece alu upper) and **`04 · Slim Pedestal Monitor`** (`docs/mockups/04-slim-pedestal-monitor/NOTES.md`, pure 3-axis CNC, best seated sightline, `~62–105 cm³`):

| Evaluation Criterion (Weight) | `v06` Stealth Cyberdeck Clamshell *(Unified Revised)* | `v06` Stealth Cyberdeck Clamshell *(Detachable Stock)* | Benchmark: `02` Cyberdeck Wedge *(w/ Detachable `OwO Pad`)* | Benchmark: `04` Slim Pedestal Monitor *(w/ Detachable `OwO Pad`)* |
|---|---:|---:|---:|---:|
| **1. PCBWay 3-Axis CNC Ease & Fixture Count** *(20%)* | **6.0 / 10** — 6+ metal parts (base shell, lid shell, `2×` turned satin-brass hinge pods, `2×` brass yokes, weighted brass base, hollow clutch barrel); press-fit `±0.01 mm` H7 reaming required for `Southco ST-4A`. | **3.5 / 10** — 9+ metal parts (`+2` split shells, `+1` split brass base, impossible thin walls around magnet/well seam). | **8.5 / 10** — 1-piece alu upper shell (`-Z` pocket + `35°` indexed display setup) + flat brass base + standard `OwO Pad`. | **8.0 / 10** — 100% pure 3-axis CNC across flat head, swept spine, stepped base, and `OwO Pad` (zero 5-axis, zero press-fit hinges). |
| **2. PCBA & Display Interconnect Reliability** *(20%)* | **6.5 / 10** — Requires **2 rigid PCBs** (Single Motherboard + `44×10 mm` Lid Interposer) + **1 custom 1-layer RA copper dynamic FPC** (`20-pin`) + `2× FH12-20S` + `1× FH35C-45S`; dynamic flex adds wear failure mode. | **2.0 / 10** — 3 PCBs + dynamic FPC + physically impossible PCB layout collisions on both Pad and Terminal boards. | **9.5 / 10** — 1 flat motherboard (`68×72 mm`), `<25 mm` static OEM FPC direct to panel (zero interposer, zero moving flex). | **8.5 / 10** — 1 flat base motherboard + short `~40 mm` **static** straight-shot FPC inside openable spine (zero flex fatigue). |
| **3. Acoustic Performance vs. `150 cm³` Foley Spec** *(20%)* | **3.5 / 10** — `~12–16 cm³` sealed micro-chamber (`28×14 mm` racetrack driver); crisp clicks/chimes (`f3 ~280 Hz`), zero warm 100–200 Hz body. | **1.5 / 10** — `~3.5–4.5 cm³` residual pocket; tinny smartphone earpiece sound. | **9.5 / 10** — `~112 cm³` native sealed chamber fitting full `Dayton DMA45-4` + `DMA58-PR`/`DMA45-PR` (`f3 ~140 Hz`, `f6 ~90 Hz`). | **7.5 / 10** — `~62 cm³` (`PUI AS03604MR` + `APR050SO-R`), trivially expandable to `~105 cm³` + `DMA45-4` via `+8 mm` rear deck. |
| **4. Gift-Run Assembly & Tolerance Stack (Qty 10–25)** *(15%)* | **6.0 / 10** — Precision press-fitting `Southco ST-4A`, routing dynamic FPC `C-loop` through clutch without kinking, shimming lid bumper gap, and gluing AR glass over `2.41"` AMOLED. | **1.0 / 10** — Unbuildable as dimensioned; zero tolerance margin at `Y = 0` seam & key well. | **9.0 / 10** — Straightforward vertical stack assembly, generous clearances, proven magnetic `OwO Pad` docking. | **8.5 / 10** — Openable spine cover eliminates blind FPC threading; clean bolted assembly. |
| **5. `OwO` Spec Compliance (Detachable Pad / UwU Compat / Tier-1 BOM)** *(15%)* | **6.5 / 10** — Keeps Tier-1 BOM, `ESP32-S3`, `2.41"` AMOLED, rear Hub Port 1 USB-C (Wooting UwU compatible), and 5-pin MX hot-swap (w/ `+2.5 mm` Z), **but sacrifices detachable `OwO Pad` (`ADR-0007`)** & adds `~$16–$20` hinge/FPC BOM. | **2.0 / 10** — Keeps detachable intent on paper, fails physical reality and `2.8"` AMOLED sourcing (`ADR-0003`). | **9.5 / 10** — 100% compliant with `ADR-0001`–`0008` (single caveat: `−13 mm` slouched sightline knuckle warning). | **9.5 / 10** — 100% compliant with `ADR-0001`–`0007` + best seated sightline (`+32.4 / +13.1 mm`). |
| **6. Industrial Wow-Factor & Clamshell Portability** *(10%)* | **9.5 / 10** — Unmatched ThinkPad/cyberdeck pocketability (`78 × 57 × 32.3 mm` closed w/ brass pods); gleaming tactile jewelry feel. | **9.0 / 10** — Same silhouette on paper (if physics allowed). | **8.5 / 10** — Iconic chunky desktop cyberdeck silhouette, non-folding. | **9.0 / 10** — Crisp Apple Pro Display XDR desktop elegance, non-folding. |
| **WEIGHTED PCBWAY / ENGINEERING SCORE** | **`6.0 / 10`** *(Unified Revised — Viable Niche Variant)* | **`2.7 / 10`** *(Detachable Stock — Hard Reject)* | **`9.1 / 10`** *(Production Benchmark #1 — Acoustics & Simplicity)* | **`8.4 / 10`** *(Production Benchmark #2 — Sightline & 3-Axis CNC)* |

---

## 6. Actionable Engineering Recommendation for Wayfinder Map `#1`

1. **Do NOT build `v06` with a detachable `26.5 + 30.5 mm` `OwO Pad` split** — it fails 4 independent hard 3D collisions and cannot physically house `ESP32-S3`, `USB2514B`, USB-C, pogo/magnets, `RP2040`, and a speaker inside `57 mm` split depth.
2. **If a folding cyberdeck clamshell advances as a v1/v2 sibling product, lock the `v06` Unified Single-Motherboard revision:**
   - **Display:** Drop the non-existent `2.8"` bare AMOLED and lock verified **`2.41"` BOE `B024JMV-N50-6DP0` (`RM690B0` QSPI)** inside a clean dark-tinted AR glass bezel on the `78 × 52 × 7.0 mm` lid (keeps `ESP32-S3` + `$2` 1L RA dynamic FPC; avoids `+$20–$35` `ESP32-P4` + micro-coax explosion).
   - **Base Height (`+2.5 mm` mandatory):** Raise base from `22.6 → 25.1 mm` (`29.8 → 32.3 mm` closed) so real 5-pin MX hot-swap (`Kailh CPG151101S11` + `TTC Silent Bluish White V2` + `7.4 mm` DSA caps at `Z = 24.20 mm`) clears the closed cover glass by **`+1.10 mm`**.
   - **Hinge & Clutch Polish:** Bump exposed twin satin-brass pods from `Ø9.2 → Ø9.8 mm` for full `Southco ST-4A-8S-33` (`J-ST-4A`) press-fit retention (`0.16 N·m`), and widen the hollow center clutch from `Ø7.4 → Ø9.0 mm` (`Ø7.4 mm` inner bore) for a stress-free `R = 3.5 mm` dynamic FPC `C-loop`.
   - **Acoustics Honesty:** Accept laptop-grade micro-speaker Foley (`~12–16 cm³`, `28 × 14 mm` racetrack driver) as the physical tax of a `32 mm` pocket clamshell — or choose **`02 · Cyberdeck Wedge` (`9.1/10`)** / **`04 · Slim Pedestal` (`8.4/10`)** if true `100–150 cm³` Foley bass and detachable `OwO Pad` (`ADR-0007`) remain non-negotiable for v1.
