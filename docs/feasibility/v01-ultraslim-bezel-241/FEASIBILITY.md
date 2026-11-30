# 3D IC & Connector Feasibility Study — `v01-ultraslim-bezel-241` ("Razor-Bezel 2.41\" Clamshell")

- **Issue:** `#13` (feeds Wayfinder Map `#1`)
- **Envelope Audited:** `75.0 × 88.0 × 29.0 mm` closed (`60.0 × 45.5 × 6.5 mm` razor-bezel lid; `22.5 mm` front deck; `60.0 × 40.0 × 29.0 mm` rear acoustic crown)
- **CAD & Audit Script:** [`hardware/feasibility/v01-ultraslim-bezel-241/build_cutaway.py`](../../../hardware/feasibility/v01-ultraslim-bezel-241/build_cutaway.py) (Blender 5.2.1 LTS Cycles Metal GPU + `mathutils.bvhtree.BVHTree` 47-mesh programmatic overlap check)
- **Baseline References:** [`docs/research/clamshell-panels-and-hinges.md`](../../research/clamshell-panels-and-hinges.md), [`docs/mockups/mbp-variants/v01-ultraslim-bezel-241/NOTES.md`](../../mockups/mbp-variants/v01-ultraslim-bezel-241/NOTES.md), [`hardware/BOM.md`](../../../hardware/BOM.md)

---

## 1. Hard Engineering Verdict

| Architecture inside `v01` (`75.0 × 88.0 × 29.0 mm`) | Exact `v01` Shell Verdict | Remediated Verdict | Minimum Shell Delta to `PASS` |
|---|---|---|---|
| **Unified Unibody** *(Single Motherboard + integrated 3× MX keys, no pogo split)* | **`TIGHT` / Conditional `FAIL`** *(fails MX Z-height by `−2.20 mm` un-pocketed / `−0.45 mm` pocketed; fails `ST-4A` hinge at mockup pivot by `+1.50 mm` roof overshoot)* | **`PASS` (`TIGHT` acoustics & lid wall)** | Raise base **`+2.50 mm`** (`22.5 → 25.0 mm` deck, **`31.5 mm`** closed), shift `Southco ST-4A` axis to `(Y=+5.25, Z=23.25 mm)`, trim Lid Interposer `44×10 → 38×11 mm`, drop `APR050SO-R` PR (`~22 cm³` sealed `PUI AS03604MR-N50-R` only) |
| **Detachable `OwO Pad`** *(`40.0 mm` Pad + `48.0 mm` Terminal w/ `Mill-Max 829/399`, `4×` N52, `RP2040`, `TPS2116`, `TS3USB221A`, 3rd USB-C)* | **`FAIL` (`IMPOSSIBLE`)** | **`FAIL`** *(cannot close, cannot fit Terminal PCB + speaker, blows out front hinge wall)* | Must grow to **`75.0 × 108.0 × 31.5 mm`** (`+6 mm` Pad `40→46 mm`, `+14 mm` Terminal `48→62 mm`, `+2.5 mm` base `22.5→25.0 mm`) — destroying `v01`'s compact footprint |

**Bottom Line:** `v01`'s industrial design **only works as a Unified Unibody** (abandoning detachable `OwO Pad` and `Wooting UwU` dock compatibility inside the clamshell) **AND only after raising the closed thickness from `29.0 → 31.5 mm` (`+2.5 mm`) and accepting tiny `~22 cm³` sealed-box audio** (~85% below our `150 cm³` spec target). As a **PCBWay qty 10–25 gift run**, it scores **`5.6 / 10`** (Unified remediated) / **`2.1 / 10`** (Detachable) vs. **`8.8 / 10`** for **Cyberdeck Wedge (`02`)** and **`8.2 / 10`** for **Slim Pedestal (`04`)**.

---

## 2. 1:1 Datasheet 3D X-Ray & Exploded Assembly Renders

| X-Ray Translucent Shell Cutaway (`01-xray-internals.png`) | 5-Layer Exploded Stackup (`02-exploded-stackup.png`) |
|---|---|
| ![v01 X-Ray Internals](01-xray-internals.png) | ![v01 Exploded Stackup](02-exploded-stackup.png) |

**Visual Color Key (100% Datasheet 1:1 Dimensions, `47` BVH-Audited Meshes, `0` Unintended Overlaps in Remediated Unified Layout):**
- **Smoked Translucent Grey:** CNC 6061-T6 aluminum outer shell (`75.0 × 88.0 × 29.0 mm`) + `60.0 × 45.5 × 6.5 mm` razor-bezel lid
- **Matte Emerald Green FR-4:** L-notched `1.6 mm` Unified Single Motherboard (`4,015.5 mm²`) + trimmed `38 × 11 × 0.8 mm` Lid Interposer PCB
- **Brushed Silver + Vivid Red Volume:** `ESP32-S3-WROOM-1-N16R8` (`18.0 × 25.5 × 3.1 mm`) + `18 × 7 mm` RF antenna keep-out facing left smoky PC Diffuser Rim
- **Cobalt Blue / Teal / Violet / Crimson / Slate ICs:** `USB2514B` (`6×6`, blue) + `24 MHz` xtal, `CP2102N` (`4×4`, teal) + `2× MMBT3904`, `MAX98357A` (`3×3`, violet) + blue/silver `470 µF` (`Ø6.3×5.8 mm`), `LM27762` + `TPS562201` (`4×4×2 mm` inductor) + `2× TPS2553` + `TPS7A2033` (crimson), `3× USBLC6-2SC6` + `SN74LV1T34` (slate)
- **Brushed Steel / Ivory / Copper-Orange:** `2× GCT USB4105` USB-C (`8.94×7.30×3.26 mm`, left-rear wing), `Hirose FH35C-45S` + `2× Hirose FH12-20S` 20-pin ZIFs (ivory), `10.5 mm` 20-pin dynamic RA-Cu FPC `C-loop` (`R = 3.0 mm`, copper-orange)
- **Gold + Polished Steel:** `2× Southco ST-4A-8S-33` friction hinges (`9.5 × 9.5 × 7.0 mm` zinc/gold bosses + `Ø4.0 mm` steel shafts)
- **Cyan Cross Stems + Amber Underside Sockets:** `3×` Cherry/TTC MX switches (`14×14 mm`, `15.2 mm` PCB-to-stem-top) in `1.5 mm` black FR-4 plate + `3× Kailh CPG151101S11` (`12.0 × 9.5 × 1.85 mm`, amber) sitting over a local `1.5 mm` pocket milled into the satin C360 brass Weighted Base
- **Dark Anodized + Copper Magnet + Translucent Cyan Bulkhead:** `PUI Audio AS03604MR-N50-R` (`Ø36.0 × 18.0 mm`) in the right-rear acoustic crown

---

## 3. Programmatic 3D BVH Collision & Clearance Matrix

Verified via Blender 5.2.1 `mathutils.bvhtree.BVHTree` (`47` evaluated component meshes → **`0` unexpected overlaps** after trimming Lid Interposer `44→38 mm` and shifting `ST-4A` pivot; JSON log at `/Volumes/Tabletop/.tmp/uwu-terminal/feasibility-v01/bvh_audit.json`).

| Subsystem | Datasheet Requirement | Available inside `v01` | Exact Margin (`mm` / `%`) | Status | Brutal Finding & Required Fix |
|---|---|---|---:|---|---|
| **1. Lid `6.50 mm` Z-Stackup** | `0.10` gasket recess + `0.70` AR glass + `0.15` OCA + `0.90` `B024JMV` AMOLED + `0.30` Poron + `0.80` Interposer PCB + `2.00` `FH12-20S` + `0.10` Kapton = **`5.05 mm`** | `6.50 mm` outer lid | **`+1.45 mm`** CNC back wall *(improves to **`+2.45 mm`** w/ `1.0 mm` `FH34SRJ-20S` ZIF)* | **`TIGHT`** | `1.45 mm` floor over a `57.6 × 43.1 mm` pocket risks 3-axis CNC oil-canning/chatter & anodize bow. Must step lid back wall to `2.3 mm` nominal w/ a small `16 × 10 mm` local sub-pocket under `FH12-20S` (or swap to `1.0 mm` `FH34SRJ-20S`). |
| **2. Lid Interposer XY vs. Hinges** | `clamshell-panels-and-hinges.md` baseline `44.0 × 10.0 mm` Interposer (`X ∈ [−22, +22]`) | `32.0 mm` clear between L/R `ST-4A` bosses (`X ∈ [−21.5, +21.5]`) | **`−0.50 mm/side`** *(17 BVH tri hits each!)* → **`+2.50 mm/side`** trimmed to **`38 × 11 mm`** | **`TIGHT`** *(BVH catch!)* | Narrow `60.0 mm` lid forces shrinking Interposer from `44 × 10` → **`38 × 11 mm`** and stacking `FH35C-45S` (`Y_l=10.6`) above `FH12-20S` (`Y_l=5.4`, `+0.65 mm` gap). |
| **3. `2× Southco ST-4A-8S-33` Hinges** | `9.5 × 9.5 × 7.0 mm` press-in housing boss + `Ø4.0 ± 0.01 mm` steel shaft (`2 × 0.08 = 0.16 N·m`) | Mockup pivot `(Y=3.50, Z=25.75)` vs. Remediated `(Y=5.25, Z=23.25)` | Mockup: **`−1.50 mm` roof / `−1.25 mm` Pad** (`FAIL`). Remediated: **`+1.00 mm` roof**, **`+1.25 mm`** lid knuckle wall | **`FAIL` (mockup)** / **`TIGHT` (remediated)** | Mockup's decorative `Ø5.2 mm` barrel hid a massive collision: real `ST-4A` pokes `+1.5 mm` through the `29 mm` roof! Shifting axis to `(Y=5.25, Z=23.25)` clears roof by `1.0 mm`, but leaves only `1.25 mm` lid radial wall around the `Ø4.0 mm` shaft (needs steel D-flat insert or `7.0 mm` lid ear) AND only **`0.50 mm`** front wall to `Y=0` (impossible in Detachable mode!). |
| **4. Dynamic `20-pin` FPC `C-Loop`** | `10.5 mm`-wide 1-layer RA Cu (`0.055 mm`), `R ≥ 2.5 mm` hard floor (`R ≥ 4.0 mm` for `Molex Premo-Flex 15166`), `L ≤ 60 mm` | `32.0 mm` hollow center clutch (`X ∈ [−16, +16]`), `Ø7.0 mm` loop cavity | Width: **`+21.5 mm`**. Radius: **`R = 3.00 mm`** (`+0.50 mm` over RA floor; **`−1.00 mm`** short of `Premo-Flex`). Length: **`41.5 mm`** (`+18.5 mm`) | **`TIGHT`** | Passes 1-layer PCBWay RA-Cu custom dynamic FPC (`15k–30k` cycles), but **blocks zero-NRE `Molex Premo-Flex 15166` prototyping**. |
| **5. MX Switch-to-Base Z Stackup** | `0.80` feet + `3.00` brass + `0.50` foam + `1.85` `Kailh CPG151101S11` + `1.60` PCB + `15.20` Cherry/TTC MX (PCB→stem) + `1.75` XDA roof = **`24.70 mm`** | `22.50 mm` Pad deck (`0°` flat closed lid plane) | Un-pocketed brass: **`−2.20 mm` COLLISION**. Pocketed `1.5 mm` brass: **`−0.45 mm` COLLISION** | **`FAIL`** | **Biggest mechanical catch of `#13`!** `v01` mockup had `WELL_FLOOR_Z = 13.50 mm` with `0.60 mm` skirt gap (physically un-pressable!). Real `3.5–4.0 mm` MX travel + Kailh hot-swap sockets **cannot close flat under `22.50 mm`**. Requires raising base **`+2.50 mm` (`22.5 → 25.0 mm`, `31.5 mm` closed)** — which also fixes rear USB-C clearance (`0.20 mm → 2.70 mm` above Diffuser Rim!). |
| **6. Speaker & Passive Radiator** | `DMA45-4` (`46×46×26.1` + `6.5` clear = `32.6 mm` Z); `PUI AS03604MR-N50-R` (`Ø36×18.0` + `3.0` = `21.0 mm` Z); `APR050SO-R` (`50×37×3.35` + `4.0` travel) | Right-rear crown `23.20 mm` internal Z (`3.8→27.0`), `36.0 mm` internal Y (`10.0→46.0`) | `DMA45-4`: **`−9.40 mm`**. `APR050SO-R`: **`−1.00 mm` Y / `−2.15 mm` Z**. `AS03604`: **`+2.20 mm` Z**, `+2.94 mm` to hinge, `+1.10 mm` to FPC, **`+0.50 mm`** to rear wall | **`FAIL` (`DMA45` & `APR050`)** / **`TIGHT` (`AS03604` sealed)** | `DMA45-4` is impossible. `PUI AS03604MR-N50-R` fits vertically ONLY by pushing BOTH rear USB-C ports to the left-rear wing (`X = −28.0, −15.5 mm`) and deleting `APR050SO-R`. Resulting net sealed chamber is **`~22 cm³`** (`f3 ≈ 260–310 Hz` — thin/laptop-like vs. `112–150 cm³` spec!). |
| **7. `ESP32-S3` RF Antenna Keep-Out** | `18.0 × 25.5 × 3.1 mm` + `18 × 7 mm` non-metallic keep-out facing PC Diffuser Rim | Unified: `X ∈ [−33.65, −8.0]`, `Y ∈ [−11.5, +6.5]` (`+2.10 mm` to Switch 1, `+9.40 mm` Z to left hinge) | Unified: **`PASS`** (`+0.0` overlap, aligned to `Z=3.8–5.8` PC rim). Detachable `48 mm` Term: **BLOCKED** | **`PASS` (Unified)** / **`FAIL` (Detachable)** | Unified motherboard gives `ESP32-S3` clean unobstructed radiation through the left smoky PC Diffuser Rim with a milled PCB slot; Detachable `48 mm` Terminal has no clear perimeter slot left around speaker + USB-C + pogo dock. |
| **8. PCB Courtyard Area Utilization** | Unified: `1,980 mm²` courtyards. Detachable Term: `1,728 mm²` (`≥2,450 mm²` needed @ 70% DFM). Detachable Pad: `380 mm²` | Unified PCB: **`4,015.5 mm²`**. Detachable `48 mm` Term: **`1,478.2 mm²`** fragmented. Detachable `40 mm` Pad: **`1,532 mm²`** | Unified: **`49.3%`** (`PASS`). Detachable Term: **`116.9%` OVERFLOW (`FAIL`)**. Detachable Pad: **`24.8%`** (`PASS` XY, `FAIL` Z) | **`PASS` (Unified)** / **`FAIL` (Detachable)** | Splitting `v01` into `40 + 48 mm` wastes `~4.4 mm` in dual parting walls + `11.4 mm` mated `Mill-Max 829/399` pogo depth + `4× Ø6×3 mm` N52 magnet pockets, starving the `48 mm` Terminal below `100%` component footprint area! |

---

## 4. Detachable `OwO Pad` (`40 mm` + `48 mm`) Deep-Dive Math

Why Detachable `OwO Pad` is a hard **`FAIL`** inside `v01`'s `75.0 × 88.0 × 29.0 mm` envelope:

1. **Terminal Floor Area Overflow (`116.9%`):** Inside the `70.6 × 43.6 mm` (`3,078.2 mm²`) Terminal cavity, the `Ø36.0 mm` `PUI AS03604MR-N50-R` + `2.0 mm` sealed bulkhead walls consume `40 × 40 mm` (`1,600 mm²` — no PCB can sit underneath because internal Z is `23.2 mm` vs `21.0 mm` driver+excursion). The remaining **`1,478.2 mm²`** is split into narrow strips that physically cannot fit **`1,728.0 mm²`** of mandatory Terminal IC/connector courtyards (`ESP32-S3` + RF keepout `585 mm²`, `2× USB4105` `170 mm²`, `FH12-20S` `126 mm²`, `USB2514B` `121 mm²`, `CP2102N` `81 mm²`, `MAX98357A` + `470 µF` + `JST` `110 mm²`, `Mill-Max 829` `105 mm²`, power/ESD/LEDs `430 mm²` — needing `≥ 2,450 mm²` for 4-layer routing).
2. **`0.50 mm` Hinge Wall Blowout at `Y = 0` Seam:** Even with `Southco ST-4A-8S-33` shifted back to `Y = +5.25 mm`, the front of its `9.5 × 9.5 mm` press-in housing pocket reaches `Y = +0.50 mm` — leaving a **`0.50 mm`** anodized aluminum wall at the Pad docking face that cannot survive CNC milling or press-fit reaming.
3. **`40.0 mm` Pad Rear Bay Jam:** Behind the `20.4 mm` key well (`Y ∈ [−30.8, −10.4]`), only `8.4 mm` of internal depth remains behind the `2.0 mm` rear wall. `GCT USB4105` (`7.30 mm` body + `1.5 mm` solder pads = `8.80 mm`) and `Mill-Max 399` + `2× Ø6×3 mm` N52 magnets jam flush against the Switch 1 well wall, and lowering the Pad PCB to `Z = 4.4–6.0 mm` drops both the 3rd USB-C and `Mill-Max 399` misaligned below the `12.6 mm` mockup dock centerline (and only `0.2 mm` above the `5.8 mm` Diffuser Rim).
4. **Minimum Viable Detachable Clamshell Envelope:** Growing Pad `40 → 46 mm` (`+6 mm`), Terminal `48 → 62 mm` (`+14 mm`), and base height `22.5 → 25.0 mm` (`+2.5 mm`) yields **`75.0 × 108.0 × 31.5 mm`** — reclaiming `+988 mm²` of Terminal PCB area (`70%` density), a `+3.0 mm` front hinge wall, and `+2.05 mm` MX keycap lid clearance.

---

## 5. PCBWay CNC / PCBA / Gift-Assembly Manufacturability Scorecard (`/10`)

Benchmarked against our two leading non-folding `OwO Terminal + OwO Pad` architectures at **small-batch gift volume (`qty 10–25`)**:

| Manufacturability & Cost Criterion | **`v01` Unified Clamshell** *(Remediated `31.5 mm`)* | **`v01` Detachable Clamshell** *(`40+48×29 mm`)* | **Slim Pedestal (`04`)** *+ `OwO Pad`* | **Cyberdeck Wedge (`02`)** *+ `OwO Pad`* |
|---|---|---|---|---|
| **CNC Machining Complexity (PCBWay 6061-T6 + C360 Brass)** | **5 / 10** — 4 CNC metal parts (Lid, Unified Shell, Brass Base w/ Kailh pocket, clutch cover); thin `1.45–2.3 mm` lid pocket risks chatter/anodize bow; 4-side setups + rear/wing acoustic micro-drilling | **2 / 10** — 6 CNC metal parts + impossible `0.50 mm` front hinge ligament at `Y=0` dock seam + `1.5 mm` brass pocket | **8 / 10** — 100% **3-axis CNC** (pure flat `9.5 mm` head + spine + stepped base + Pad), zero thin-lid warpage, zero compound curves | **9 / 10** — Single monolithic 6061 upper shell (3+2 indexed `35°` display face) + simple 3-axis brass plate + Pad |
| **Hinge Press-Fit & Tolerance Risk** | **4 / 10** — `2× Southco ST-4A-8S-33` require `Ø4.00 ± 0.01 mm` H7/p6 bores; Type II anodize buildup (`±15–25 µm`) forces **post-anodize masking or reaming**, plus `1.25 mm` lid knuckle wall needs steel D-flat insert | **2 / 10** — Same reaming risk PLUS `0.50 mm` base wall blowout + magnetic dock shear pulling against lid hinge | **10 / 10** — Zero moving hinges! Static bolted spine (`M2` SS screws) | **10 / 10** — Zero moving hinges! Monolithic one-piece chassis |
| **PCBA, FPC & Yield Risk** | **5 / 10** — **2 PCBs** (4L Mainboard + 2L `38×11 mm` Lid Interposer) + **custom 1-layer RA-Cu dynamic FPC** (`$45–$80` NRE, `R=3.0 mm`, blocks `Premo-Flex`) + `0.3 mm` pitch `FH35C-45S` + `2× FH12-20S` | **2 / 10** — **3 PCBs** (overflowing `116.9%` double-sided dense Terminal PCB + Pad PCB + Lid Interposer) + custom dynamic FPC | **8.5 / 10** — Single Terminal PCB + standard `OwO Pad` PCB + short `40 mm` **static** straight-shot FPC in openable spine channel | **9.5 / 10** — Single Terminal PCB + standard `OwO Pad` PCB + direct `<25 mm` internal **static** FPC (highest yield!) |
| **Acoustic Performance vs. Spec (`150 cm³`)** | **3.5 / 10** — **`~22 cm³`** sealed `PUI AS03604MR-N50-R` only (no PR, `f3 ≈ 260–310 Hz`, thin laptop timbre) | **2 / 10** — `<18 cm³` starved cavity, no PR | **7 / 10** — **`~62 cm³`** (`AS03604` + horizontal `APR050SO-R`; scales to `105 cm³` + `DMA45-4` at `+8 mm` base) | **9.5 / 10** — **`~112 cm³`** native `Dayton DMA45-4` + `DMA58-PR` (`f6 ≈ 86–95 Hz` warm desktop Foley!) |
| **Manual Gift-Assembly Time (`min/unit`)** | **~38–50 min/unit** *(post-anodize ream/press `ST-4A` hinges, thread dynamic FPC through hollow clutch, seat `0.3 mm` `FH35C` & `2× FH12`, bond glass+OCA+AMOLED+Poron, seal acoustic bulkhead, fit switches/caps)* | **~60+ min/unit** *(if even buildable after resizing)* | **~20–26 min/unit** *(drop-in flat display + openable spine FPC cover + bolted base + snap-on Pad)* | **~14–18 min/unit** *(single drop-in PCB, bolted speaker+PR gaskets, static FPC, 4 bottom screws under silicone foot)* |
| **Est. Landed Unit BOM (`qty 10–25`, incl. 3-key input)** | **`~$158–$174`** *(Terminal+keys unified `$125` + `2× ST-4A` `$16` + Lid CNC/glass/Interposer/RA-FPC `+$25` − saved Pad CNC/RP2040/pogo)* | **`~$206–$228`** *(Terminal `$128` + Pad `$44` + `2× ST-4A` `$16` + Lid CNC/Interposer/RA-FPC `+$26` + dual-side PCBA)* | **`~$178–$186`** *(Terminal `$128` + `+$12` spine/head CNC + `OwO Pad` `$44`)* | **`~$172–$180`** *(Terminal `$128` + `+$8` 3+2 CNC + `OwO Pad` `$44`)* |
| **Overall PCBWay & Gift-Build Score** | **`5.6 / 10`** *(exact `29.0 mm` unmodified: **`3.5 / 10`**)* | **`2.1 / 10`** *(DO NOT BUILD in `40+48×29 mm`)* | **`8.2 / 10`** | **`8.8 / 10`** *(Production #1 Benchmark)* |

---

## 6. Actionable Recommendation for `#1` Wayfinder Decision

1. **Reject Detachable `OwO Pad` on `v01`** — `40 + 48 × 29 mm` is mathematically impossible for detachable electronics + speaker + friction hinges.
2. **If choosing a Clamshell (`v01`) for emotional/pocket-laptop wow-factor:** Commit to **Unified Unibody ONLY**, raise closed height **`29.0 → 31.5 mm` (`+2.5 mm` base deck)** so real `Kailh CPG151101S11` hot-swap MX switches fold flat shut, move the `Southco ST-4A-8S-33` hinge axis to `(Y=+5.25, Z=23.25 mm)`, shrink the Lid Interposer to `38 × 11 mm` with `1.0 mm` `FH34SRJ-20S` ZIF (`2.45 mm` lid backplate), and accept `~22 cm³` sealed `PUI AS03604MR-N50-R` acoustics + `~45 min/unit` gift assembly.
3. **If prioritizing Tier-1 Acoustics, Zero Hinge Risk, Detachable `OwO Pad` / `Wooting UwU` Compatibility, and Clean PCBWay Gift-Run Execution:** **Cyberdeck Wedge (`02`, `8.8 / 10`)** and **Slim Pedestal (`04`, `8.2 / 10`)** dominate `v01` across CNC yield, acoustic volume (`3–5×` larger), assembly speed (`2.5–3×` faster), and zero dynamic-FPC/reaming failure modes.
