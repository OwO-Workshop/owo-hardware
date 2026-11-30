# 3D IC & Connector Feasibility Cutaway — `v07` Low-Profile Choc SlimBook `3.0"` (`21.6 mm` Closed)

- **GitHub Issue:** `#16` (parent: Wayfinder Map `#1`)
- **Evaluated Concept:** [`docs/mockups/mbp-variants/v07-low-profile-choc-slimbook/NOTES.md`](../../mockups/mbp-variants/v07-low-profile-choc-slimbook/NOTES.md) — `78.0 × 52.2 × 21.6 mm` closed (`14.8 mm` base deck + `6.0 mm` lid, `Ø6.0 mm` clutch barrel, `3.0" 16:10` display)
- **Baseline References:** [`docs/research/clamshell-panels-and-hinges.md`](../../research/clamshell-panels-and-hinges.md) (`#12`), [`docs/research/foley-acoustics.md`](../../research/foley-acoustics.md) (`#5`), [`docs/research/owo-pad-architecture.md`](../../research/owo-pad-architecture.md), [`hardware/BOM.md`](../../../hardware/BOM.md)
- **3D CAD Verification Script:** [`hardware/feasibility/v07-low-profile-choc-slimbook/build_cutaway.py`](../../../hardware/feasibility/v07-low-profile-choc-slimbook/build_cutaway.py) (Blender 5.2.1 LTS Cycles Metal GPU, 1:1 millimeter datasheet geometry)

---

## Executive Verdict

| Architecture Variant | Mechanical Packaging | Display & Hinge Reality | Foley Acoustics (`ADR-0003`) | Final Verdict | PCBWay Score |
|---|---|---|---|---|---:|
| **`v07` Unified Unibody** *(Single `73×47 mm` PCB, no pogo dock, Choc V1)* | **`TIGHT` (PCB) / `FAIL` (Hinge & FPC)** | **`FAIL`** *(no active `3.0"` AMOLED; `ST-4A` bursts `−3.5 mm`; FPC pinched `−0.6 to −3.6 mm`)* | **`FAIL`** *(`~8–11 cm³` laptop micro-speaker only; `f3 ≈ 450–550 Hz`, tinny)* | **`FAIL` as-drawn** *(rescuable only by growing to `~25 mm` closed + `2.41"` AMOLED + accepting tinny audio)* | **`3.8 / 10`** |
| **`v07` Detachable `OwO Pad`** *(`26.0 mm` front Pad + `26.2 mm` rear Terminal split)* | **`HARD FAIL` (`5` collisions)** | **`FAIL`** *(same display/hinge/FPC blockers)* | **`FAIL`** *(`0–5 cm³` net; speaker collides with WROOM/USB-C)* | **`HARD FAIL / IMPOSSIBLE`** *(rear PCB `156%` overpacked; front Pad USB-C & `RP2040` smash into Choc switches)* | **`1.8 / 10`** |

> **Bottom Line:** `v07`'s `21.6 mm` MacBook-Air silhouette looks sleek as an exterior render, but **1:1 millimeter datasheet CAD proves Detachable `v07` is physically impossible** and **Unified `v07` fails four independent non-negotiable engineering constraints** (non-existent `3.0"` bare AMOLED, `Ø6.0 mm` hinge/FPC fatigue pinch, `10.6 mm` cavity rejecting every real Foley driver, and `14.8 mm` deck rejecting standard 5-pin MX switches).

---

## 3D X-Ray & Exploded Cutaway Renders (`1280×720`, 1:1 Datasheet Scale)

### 1. Side-by-Side X-Ray Internals: Unified (Left) vs. Detachable `OwO Pad` (Right)
![v07 X-Ray Internals Cutaway](./01-xray-internals.png)

*Glowing **RED** volumes and wireframe cages mark verified 1:1 millimeter collisions and dynamic bend violations: Left (Unified) shows `Southco ST-4A` bursting `−3.5 mm` out of the `6.0 mm` lid/barrel, `Ø6.0 mm` barrel pinching the 20-pin dynamic FPC below `R = 2.5 mm`, `CPG135001S30` Choc sockets clipping `−0.50 mm` into un-pocketed `3.0 mm` brass, and the non-existent `3.0"` panel outline over real `2.41"` glass. Right (Detachable) additionally proves **`ESP32-S3-WROOM-1` (`25.5×18.0 mm`)** colliding `−12.5 mm` across front `Mill-Max` pogo & rear ZIF, **`OwO Pad` USB-C** smashing `−4.25 mm` into the Left Choc switch, **`RP2040` (`7×7 mm`)** clipping `−3.1 mm` into the center switch/wall, and **N52 magnets** clipping the switch well.*

### 2. Exploded Vertical Z-Stackup & 1:1 Scale Impossibility Proofs (5-Pin MX & Foley Speakers)
![v07 Exploded Z-Stackup](./02-exploded-stackup.png)

*Left: Full vertical exploded assembly of `v07`'s `21.6 mm` closed stack showing the forced `1.0 mm` brass pocket under Choc V1 sockets, pinched `Ø6.0 mm` clutch, `0.8 mm` lid interposer ZIF interference, and verified `2.41"` `RM690B0` glass inside the red dashed `3.0"` phantom outline. Front-Right: **5-Pin MX + XDA keycap (`21.45 mm`)** visibly towering `+8.65 mm` above `v07`'s `14.8 mm` deck and smashing **`−8.10 mm` straight through the closed `6.0 mm` lid**. Rear-Right: **`Dayton DMA45-4` (`26.1 mm`, `−15.5 mm`)** and **`PUI AS03604MR` (`18.0 mm`, `−7.4 mm`)** overflowing `v07`'s `10.6 mm` internal height next to the tiny `28×14×4.5 mm` blue laptop micro-speaker.*

---

## 1. Complete Millimeter Clearance & Collision Matrix

### 1.1 Base Z-Stackup (`14.80 mm` Deck = `0.8` Feet + `2.2` Brass + `1.6` Diffuser + `10.2` Alu → `10.60 mm` Internal Cavity)

Working downward from `v07`'s keycap rim (`Z = 14.95 mm`, `+0.40 mm` under closed lid glass at `Z = 15.35 mm`):

| Subsystem / Component | Datasheet Dimensions (`mm`) | Exact Z Span (`mm`) | Available Envelope (`mm`) | Margin (`mm`) | Unified | Detachable | Engineering Note |
|---|---|---|---|---:|---|---|---|
| **Standard 5-Pin MX (`CPG151101S11` + `TTC` + XDA)** *(Spec Baseline)* | `15.6×15.6×11.6` sw + `8.6` XDA + `1.6` PCB + `1.85` sock | `Z = 2.00 .. 23.45` | `Z = 2.00 .. 15.35` (closed glass) | **`−8.10`** | **`FAIL`** | **`FAIL`** | Smashes straight through closed `6.0 mm` lid; breaks `AGENTS.md` / `SPEC.md` 5-pin MX rule. |
| **Kailh Choc V2 (`PG1353` + `CPG135301S30`)** | `15.0×15.0×6.2` sw + `3.8` cap + `1.6` PCB + `1.85` sock | `Z = 1.00 .. 14.95` | `Z = 3.00 .. 15.35` (un-pocketed brass) | **`−2.00`** | **`FAIL`** | **`FAIL`** | Pierces `2.2 mm` brass base completely; unusable in `14.8 mm` deck. |
| **Kailh Choc V1 (`PG1350` + `CPG135001S30` + MBK Cap)** — *Un-pocketed Brass* | `15.0×15.0×5.0` sw + `3.0` cap + `1.6` PCB + `1.85` sock | `Z = 2.50 .. 14.95` *(PCB `4.35..5.95`)* | `Z = 3.00 .. 15.35` | **`−0.50`** *(bottom)* | **`FAIL`** | **`FAIL`** | Bottom sockets clip `−0.50 mm` into solid `3.0 mm` brass floor (shorts without pocket!). |
| **Kailh Choc V1 (`PG1350` + `CPG135001S30`)** — *With `1.0 mm` Brass Pocket + `0.3 mm` Kapton* | Same (`1.2 mm` brass floor left) | `Z = 2.50 .. 14.95` | `Z = 2.30 .. 15.35` | **`+0.20`** *(bot)* / **`+0.40`** *(lid)* | **`TIGHT`** | **`TIGHT`** | Only switch stack that fits; razor-thin tolerances (`0.20 mm` bottom, `0.40 mm` glass gap), locks out 5-pin MX. |
| **`ESP32-S3-WROOM-1-N16R8`** (Z height on Choc PCB) | `18.0 × 25.5 × 3.10` | `Z = 5.95 .. 9.05` | `Z = 5.95 .. 13.60` (alu ceiling) | **`+4.55`** *(Z only)* | **`PASS`** *(Z)* | **`PASS`** *(Z)* | Clears ceiling cleanly in Z; **fails catastrophically in X/Y on Detachable** (see §1.3). |
| **`2× GCT USB4105-GF-A` Rear USB-C** | `8.94 × 7.30 × 3.26` | `Z = 5.95 .. 9.21` *(center `7.58`)* | `Z = 4.60 .. 13.60` | **`+1.35`** *(above diff)* | **`PASS`** *(shifted)* | **`PASS`** *(rear)* | Must lower mockup's `Z = 9.3 → 7.58 mm` to sit directly on Choc PCB without riser daughterboard. |
| **`470 µF 10 V` SMD Electrolytic Cap** *(BOM Baseline)* | `Ø6.3 × 7.70` | `Z = 5.95 .. 13.65` | `Z = 5.95 .. 13.60` | **`−0.05`** | **`FAIL`** | **`FAIL`** | Hits top aluminum ceiling; must swap to `2× 220 µF` low-profile `7343` polymer (`3.1 mm` H). |
| **`USB2514B`, `CP2102N`, `MAX98357A`, `LM27762`, `TPS562201`, `TPS2553`, `USBLC6`** | `0.8–2.0 mm` max (w/ `4×4×2.0 mm` inductor) | `Z = 5.95 .. 7.95` | `Z = 5.95 .. 13.60` | **`+5.65`** *(Z)* | **`PASS`** | **`FAIL`** *(X/Y)* | Plenty of Z clearance on Unified PCB; no X/Y real estate on Detachable. |

### 1.2 Hinges, Dynamic FPC & `6.0 mm` Lid Stackup (`#12` Cross-Check)

| Component / Subsystem | Datasheet / IPC-2223 Requirement | `v07` Envelope (`6.0 mm` Lid / `Ø6.0 mm` Barrel) | Exact Margin (`mm`) | Verdict | Engineering Finding |
|---|---|---|---:|---|---|
| **`Southco ST-4A-8S-33`** *(Pair L+R, `#1` Production Hinge)* | `Ø4.0 ± 0.01 mm` shaft; **`9.5 × 9.5 mm`** boss (`J-ST-4A`), `~6.5 mm` axial | `6.0 mm` lid, `Ø6.0 mm` barrel (`Y = 23.0, Z = 15.6`), rear wall `Y = 26.2` | **`−3.50`** *(lid Z)* / **`−1.55`** *(rear Y)* | **`FAIL`** | Boss bursts straight out of `6.0 mm` lid & `Ø6.0 mm` barrel AND breaks through `Y = 26.2 mm` rear wall. Press-fitting `Ø4.0 mm` shaft into `6.0 mm` lid leaves `1.0 mm` alu wall (cracks under `0.08 N·m`). |
| **`Reell TI-C5M-0.15-02`** *(1× Active L + Dowel Pin R)* | **`5.0 mm`** profile, `10.0–14.1 mm` body depth (`30k` cycles) | Base `10.2 mm` alu wall, `Y_pivot = 23.0 → Y_wall = 26.2` | **`−1.90`** *(rear wall Y)* / **`+0.50`** *(lid fin)* | **`TIGHT / COND`** | Only hinge that approaches a `6.0 mm` lid, **but** still clips the `2.0 mm` rear wall unless `Y_pivot` moves forward `2 mm` (or base stretches `+2 mm`) + requires outboard `±32 mm` mounting and custom CNC fin pocket. |
| **Dynamic 20-Pin FPC Loop** (`1L RA Cu 0.055 mm`, `10.5 mm` W) | **Hard floor: `R ≥ 2.5 mm` (`Ø5.0 mm` loop)**; **Target: `R = 4.0 mm` (`Ø8.0 mm` loop)** for `Molex 15166` | `Ø6.0 mm` outer barrel − `2×0.8 mm` wall = **`Ø4.4 mm` inner bore** (`R_max = 2.2 mm`) | **`−0.60`** *(vs floor)* / **`−3.60`** *(vs target)* | **`FAIL`** | Violates IPC-2223 fatigue floor (`R < 2.5 mm`); completely blocks off-the-shelf `Molex Premo-Flex 15166` (`R ≥ 4–5 mm`). Requires `Ø8.5–9.5 mm` barrel (`+3 mm` closed height). |
| **Lid Interposer PCB + `FH12-20S` ZIF** (`44 × 9.5 × 0.8 mm`) | `1.2` alu + `0.8` PCB + `2.0` ZIF + `0.3` Poron + `0.9` AMOLED + `0.8` glass = **`6.00 mm`** | `6.00 mm` lid − `0.76 mm` gasket recess = `5.24 mm` clear Z | **`−0.76`** *(Z)* / **`−4.20`** *(if below glass)* | **`FAIL`** | Zero stack tolerance behind glass; moving interposer strictly below `38.72 mm` `2.41"` glass needs `53.2 mm` lid height (`> 49.0 mm` lid). |
| **Display Panel (`3.0" 16:10` Spec vs. Market Reality)** | **`3.0"` active Tier-1 bare AMOLED DOES NOT EXIST** *(legacy `AMS300FW01` is EOL WQVGA)* | `78.0 × 49.0 × 6.0 mm` lid | N/A *(part nonexistent)* | **`FAIL`** | Must either (a) downgrade to verified `2.41"` `RM690B0` (`51.56×38.72 mm`, drops screen-to-lid `68.3% → 47.0%`), (b) `2.69"` `RM69700` MIPI-DSI (`47.25 mm` tall collides `−5.25 mm` in `49 mm` lid + forces `ESP32-P4+C6` + micro-coax!), or (c) `2.8"–3.0"` IPS TFT (`2.6 mm` thick → **`−1.70 mm` Z collision** in `6.0 mm` lid + kills true blacks). |

### 1.3 Unified vs. Detachable X/Y Planar Packing Proof (`Y ∈ [-26.0, +26.2]`)

| Subsystem / Component | Unified Single-PCB (`73.0 × 47.0 mm` Unbroken, `28.0 mm` Rear Y) | Detachable Split (`Pad 26.0 mm` + `Terminal 26.2 mm` → `22.2 mm` Internal Y) | Detachable Collision Delta |
|---|---|---|---:|
| **`ESP32-S3-WROOM-1-N16R8` (`25.5 × 18.0 mm`)** | **`PASS` (`+1.60 mm` to Choc, `+2.40 mm` to USB-C)** — fits horizontally at `X = -14.5, Y = +5.2` | **`HARD FAIL`** — Vertical (`25.5 > 22.2 mm`) bursts walls (`−3.3 mm`); Horizontal at center has only **`5.5 mm`** clear Y between front `Mill-Max 829` pogo (`Y = +8.5`) & rear ZIF (`Y = +14.0`) → smashes **`−12.50 mm`**! Shifted right smashes **`−4.60 mm`** into rear USB-C! | **`−12.50 mm`** *(center)* / **`−4.60 mm`** *(side)* |
| **Rear Terminal PCB Area Budget** | **`TIGHT` (`2,044 mm²` rear zone vs `~1,850 mm²` needed → `91%` dense)** | **`HARD FAIL`** — `1,643 mm²` gross − `1,149 mm²` keepouts (USB-C, hinges, ZIF, pogo, magnets, micro-speaker) = `494 mm²` left for `1,410 mm²` of WROOM + Hub + Bridge + Amp + PMIC = **`156%` overpacked (`−917 mm²` deficit)** | **`−917 mm²`** *(56% overflow)* |
| **Detachable `OwO Pad` Standalone USB-C (`X = -26.8 mm`)** | *Eliminated* (uses Terminal USB-C) | **`HARD FAIL`** — `7.3 mm` receptacle extends to `Y = -9.3 mm`, `X ∈ [-31.3, -22.3]`, smashing directly into Left Choc V1 switch (`X ∈ [-26.55, -11.55], Y ∈ [-20.1, -5.1]`)! | **`−4.25 mm` X × `−4.20 mm` Y** |
| **Detachable `OwO Pad` `RP2040` (`7×7 mm`) + `GD25Q16E` (`5×6 mm`)** | *Eliminated* (`ESP32-S3` reads 3 switches directly) | **`HARD FAIL`** — `15.0 mm` Choc switches leave only `3.1 mm` rear (`Y = -5.1..-2.0`) & `3.9 mm` front (`Y = -24.0..-20.1`) strips — cannot fit `7.0 mm` `RP2040` anywhere without colliding! | **`−3.10 mm`** |
| **Detachable `OwO Pad` N52 Magnets (`±15.5 mm`, `Ø5×3 mm`)** | *Eliminated* | **`HARD FAIL`** — Magnet + `1.5 mm` pocket wall extends to `Y = -5.3 mm`, clipping rear wall of Left/Right Choc switch housings (`Y = -5.1 mm`)! | **`−0.20 to −1.50 mm`** |

### 1.4 Acoustics Reality Audit (`10.60 mm` Internal Cavity vs. `docs/research/foley-acoustics.md`)

| Acoustic Driver / Radiator | Dimensions (`mm`) | Fits `v07` (`10.6 mm` Z, `22–27 mm` Y)? | Margin (`mm`) | Net `Vb` & Audio Reality |
|---|---|---|---:|---|
| **`Dayton Audio DMA45-4`** *(v1 #1 Baseline)* | `46.0 × 46.0 × 26.1` | **`FAIL` (IMPOSSIBLE)** | **`−15.50`** *(Z)* | `2.5×` taller than cavity; physically impossible. |
| **`Dayton Audio DMA58-PR`** *(v1 #1 PR)* | `56.0 × 56.0 × 24.0` *(trimmed)* | **`FAIL` (IMPOSSIBLE)** | **`−13.40`** *(Z)* | Physically impossible in any orientation. |
| **`PUI Audio AS03604MR-N50-R`** *(v1 #2 Slim Alt)* | `Ø36.0 × 18.0` | **`FAIL` (IMPOSSIBLE)** | **`−7.40`** *(Z)* | `1.7×` taller than cavity; physically impossible. |
| **`PUI Audio APR050SO-R`** *(Slim Oval PR)* | `50.0 × 37.0 × 3.35` | **`FAIL` (IMPOSSIBLE)** | **`−9.90` to `−14.80`** *(Y)* | Fits in Z, but `37 mm` minor axis exceeds both Detachable (`22.2 mm`) & Unified rear (`27.1 mm`) Y depth. |
| **Laptop Racetrack Micro-Speaker (`28 × 14 × 4.5 mm`)** *(e.g. `PUI AS02008MR-7-R` / `AAC`)* | `28.0 × 14.0 × 4.5` | **`TIGHT` (Unified)** / **`FAIL` (Detachable)** | **`+1.60`** *(Z Unified)* | **Unified `Vb ≈ 8–11 cm³`** (`14×` below `150 cm³` spec, `10×` below Cyberdeck Wedge `112 cm³`). **`f3 ≈ 450–550 Hz` — thin, smartphone-grade tinny audio with zero low-mid Foley punch!** |

---

## 2. PCBWay CNC / PCBA / Gift-Assembly Manufacturability Scorecard (`/10`)

Benchmarked directly against our two proven non-clamshell architectures — **Cyberdeck Wedge (`02-cyberdeck-wedge`)** and **Slim Pedestal (`04-slim-pedestal-monitor`)** — for a 10–25 unit gift-grade turnkey PCBWay run:

| Scoring Axis (Weight) | **Cyberdeck Wedge (`02`)** | **Slim Pedestal (`04`)** | **`v07` Unified** | **`v07` Detachable** | Why `v07` Gets Penalized |
|---|---:|---:|---:|---:|---|
| **1. CNC 6061 & Brass Machinability** *(25%)* | **8.5** | **8.0** | **4.0** | **2.5** | `1.0–1.2 mm` thin lid & pocketed brass floors warp/chatter on 3-axis mills; `±0.01 mm` H7 hinge bore reaming in anodized alu; 6+ setups & +2 extra CNC parts (lid + clutch). |
| **2. PCB & Turnkey PCBA Complexity** *(25%)* | **9.0** | **8.5** | **4.5** | **1.5** | Unified needs **3 custom boards** (dense double-sided 4L motherboard + `0.8 mm` lid interposer + custom 1L RA-copper dynamic FPC). Detachable needs **4 boards + impossible 6L HDI**. |
| **3. Tier-1 Sourcing & 3-Yr BOM Health** *(20%)* | **9.0** | **9.0** | **2.5** | **2.0** | `3.0"` active bare AMOLED **does not exist**; Choc V1 fragments switch/keycap supply; `Reell TI-C5M` is quote-only; micro-speaker fails Foley spec. |
| **4. Gift-Run Hand Assembly & Reliability** *(20%)* | **9.0** | **8.0** | **3.5** | **1.5** | Blind hinge-clutch FPC threading, press-fit torque calibration, `0.20 mm` socket insulator margin, `0.40 mm` closed glass-to-keycap rub risk, cyclic flex fatigue. |
| **5. Small-Batch Landed Cost (`Qty 10–25`)** *(10%)* | **8.5** *(`~$128` T / `~$172` w/ Pad)* | **7.5** *(`~$140` T / `~$184` w/ Pad)* | **4.5** *(`~$165–$195`)* | **1.5** *(`~$225–$260+` if stretched)* | Extra CNC lid/clutch (`+$28–$38`), precision torque hinges (`+$16–$20`), custom RA FPC + interposer (`+$15`), double-sided PCBA (`+$10`). |
| **OVERALL PCBWAY SCORE (`/10`)** | **`8.8 / 10`** | **`8.2 / 10`** | **`3.8 / 10`** | **`1.8 / 10`** | **Benchmark leader remains `02-cyberdeck-wedge` (`8.8`) & `04-slim-pedestal-monitor` (`8.2`).** |

---

## 3. What It Would Take to Make a Clamshell SlimBook Actually Buildable (`v07-RevB` Minimum Envelope)

If the user still loves the **pocket MacBook clamshell** silhouette enough to accept **laptop-grade audio** and **Choc V1 low-profile switches** (waiving `ADR-0003` Foley bass & `AGENTS.md` 5-pin MX), the minimum honest physics envelope for a buildable **Unified** SlimBook is:
1. **Drop Detachable `OwO Pad` completely** (making a `26 mm`-deep detachable keypad + `26 mm`-deep terminal is geometrically impossible without growing total closed depth to `≥ 78–82 mm`, which destroys the `1.49:1` MacBook proportion).
2. **Adopt Verified `2.41"` `BOE B024JMV-N50-6DP0` (`RM690B0` QSPI AMOLED)** behind an edge-to-edge black optical glass lens (shrink lid width `78 → 66–70 mm` or embrace wider MacBook-style black borders).
3. **Thicken Closed Height from `21.6 mm → ~25.5–26.5 mm`:**
   - Base deck: `14.8 → 16.5 mm` (`+1.7 mm` eliminates forced brass pocket under Choc V1 sockets, clears standard bulk caps, and bumps net acoustic cavity to `~14–16 cm³`).
   - Hinge clutch barrel: `Ø6.0 → Ø9.5 mm` (fits real **`Southco ST-4A-8S-33`** `9.5×9.5 mm` bosses AND a `Ø7.5–8.0 mm` hollow center bore for `R = 3.5–4.0 mm` dynamic FPC / `Molex Premo-Flex 15166`).
   - Display lid: `6.0 → 7.8 mm` (gives `1.5 mm` rigid CNC backplate + clean `0.8 mm` lid interposer PCB + `FH12-20S` ZIF + `1.0 mm` keycap air gap).
4. **Honest Trade-Off Warning:** Even `v07-RevB` (`~26 mm` closed, Unified) **still cannot house `DMA45-4` or `PUI AS03604MR`** and will sound noticeably thinner than **`02-cyberdeck-wedge` (`112 cm³`, `8.8/10`)** or **`04-slim-pedestal-monitor` (`62–105 cm³`, `8.2/10`)**.
