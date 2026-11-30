# 3D IC & Connector Feasibility Audit — `v05 · PowerBook / Air Tapered Wedge Clamshell (3.1")`

- **GitHub Issue:** `#14` (Wayfinder Map `#1` · Cross-checked against `#12` `docs/research/clamshell-panels-and-hinges.md`)
- **Evaluated Geometry:** `docs/mockups/mbp-variants/v05-powerbook-g4-titanium-wedge/NOTES.md` (`82.0 × 57.9 mm` footprint, `16.0 → 23.0 mm` `7.74°` tapered base, `82.0 × 52.0 × 5.5 mm` lid, `Ø7.6 × 64.0 mm` exposed brass hinge barrel)
- **Blender 5.2.1 LTS Cutaway Script:** [`hardware/feasibility/v05-powerbook-g4-titanium-wedge/build_cutaway.py`](../../../hardware/feasibility/v05-powerbook-g4-titanium-wedge/build_cutaway.py)

---

## Executive Verdict

| Architecture | As-Drawn `v05` Verdict | Hard Physical Blockers | PCBWay Score | Summary |
|---|---|---:|---:|---|
| **1. Unified Single-Motherboard** | **`FAIL`** *(as-drawn)*<br>`PASS w/ compromises` if rescaled to `v05-R2` | **4** | **`3.4 / 10`** *(as-drawn)*<br>`5.8 / 10` *(`v05-R2`)* | XY IC layout fits cleanly once dock hardware is removed, **but** full-height MX + `Kailh` sockets still bust **`−3.14 mm`** straight through the `16.0 mm` floor, `3.1"` AMOLED does not exist, `5.5 mm` lid fails interposer Z-stackup (`−0.65 mm`), and `Ø7.6 mm` barrel fails `Southco ST-4A` (`−1.90 mm`). |
| **2. Detachable `OwO Pad`** | **`HARD FAIL` (`IMPOSSIBLE`)** | **7** | **`1.7 / 10`** | Geometrically impossible at `82 × 57.9 mm`. Adds 3 fatal split-chassis collisions on top of the 4 above: `ESP32-S3` clashes **`−5.50 mm`** with rear USB-C + magnets in the `25.3 mm` rear bay, Pad's 3rd USB-C plunges **`−3.55 mm`** straight into the center MX switch, and rear acoustic space drops to `<4 cm³`. |

![v05 1:1 Isometric 3/4 X-Ray Cutaway & Red Collision Zones](01-xray-internals.png)

![v05 Exploded Z-Stackup & Exact Layer Thickness Audit](02-exploded-stackup.png)

---

## 1. Critical Reality Checks (Unfiltered Physical Findings)

### Blocker #1 — Tapered Front Wedge (`16.0 mm`) vs. Full-Height MX Switch + `Kailh CPG151101S11` Socket (`HARD FAIL`)

Evaluating the exact vertical stackup at the recessed key centerline (`Y = −12.35 mm`, where the `7.74°` tapered deck sits at **`Z = 17.86 mm`**) and the front edge of the keycap (`Y = −21.35 mm`, **`Z = 16.64 mm`**):

| Layer (Top → Bottom at Key Centerline `Y = −12.35 mm`) | Exact Spec (mm) | Cumulative Z (mm) | Notes |
|---|---:|---:|---|
| Deck rim Z height at `Y = −12.35 mm` | — | **`+17.86`** | Linear `7.74°` taper (`16.0 → 23.0 mm`) |
| Required top recess below deck rim (flush closed lid) | `−0.65` | `+17.21` | Leaves `+0.80 mm` lid-to-keycap air gap when folded |
| Standard MX switch (`11.60 mm` stem) + `5.8 mm` low-profile cap (`+1.80 mm` crown) | `−13.40` | `+3.81` | **PCB top surface** (note: standard `9.1 mm` XDA cap adds `+3.30 mm` → `Z = +0.51 mm`!) |
| 4-Layer FR-4 Keypad PCB | `−1.60` | `+2.21` | **PCB bottom surface** (already inside the `2.15 mm` brass base!) |
| `Kailh CPG151101S11` 5-pin hot-swap socket body | `−1.85` | **`+0.36`** | **Socket bottom sits BELOW the `0.85 mm` silicone feet top!** |
| Mandatory Kapton/Poron insulation gap over conductive C360 brass | `−0.50` | **`−0.14`** | Live hot-swap clips short directly into brass without this gap |
| Minimum safe Z floor (`0.85 mm` feet + `2.15 mm` `v05` brass) | — | **`+3.00`** *(+3.50 w/ gap)* | With standard OwO Pad `3.50 mm` brass + `1.00 mm` feet: **`+5.00 mm`** |
| **Net Vertical Margin (at Key Center `Y = −12.35 mm`)** | — | **`−3.14 mm` FAIL** | **`−4.64 mm` FAIL** against standard `3.5 mm` brass base! |
| **Net Vertical Z at Front Socket Edge (`7.74°` tilt, `Y = −21.35 mm`)** | `−1.21` | **`−0.85 mm` (BELOW DESK!)** | Front edge of socket physically punches **below `Z = 0.00 mm` desk plane**! |

> **Direct debunk of `v05/NOTES.md` §4 ("milling 2.5 mm socket relief pockets into the brass Weighted Base"):**
> `v05`'s satin C360 brass Weighted Base is only **`2.15 mm` thick** (`Z ∈ [0.85, 3.00] mm`). Milling a `2.50 mm` relief pocket into a `2.15 mm` plate cuts a **`−0.35 mm` through-hole clean out the bottom of the brass**, dumping the bare Kailh hot-swap clips directly onto the desk surface!
>
> **Only two legal fixes exist:**
> 1. Raise the front tapered wedge by **`+4.0 mm`** (`16.0 → 20.0 mm` front, `23.0 → 27.0 mm` rear — eliminating the ultra-thin MacBook Air wedge look), **OR**
> 2. Drop standard MX (`Kailh CPG151101S11` / `TTC Silent Bluish White V2`) for **Kailh Choc V1 (`PG1350`)** low-profile switches (`~8.0 mm` PCB-top-to-cap-top → saves `5.4 mm`, passes at `+2.26 mm` margin, but violates the project's locked 5-pin MX hot-swap spec).

---

### Blocker #2 — Display Panel Honesty: `3.1"` Bare AMOLED DOES NOT EXIST (`HARD FAIL`)

Verified in [`docs/research/clamshell-panels-and-hinges.md`](../../research/clamshell-panels-and-hinges.md) §1:

| Candidate Panel | Active Area / Glass Outline (mm) | Thickness | Drive Interface | Status in `v05` (`82 × 52 × 5.5 mm` Lid) |
|---|---|---|---|---|
| **Claimed `3.1"` `16:10` AMOLED** | `66.8 × 41.7` / `~70 × 46` | `~1.0 mm` | N/A | **`DOES NOT EXIST`** — Zero active Tier-1 bare AMOLEDs in `2.8"–3.5"` range; legacy Samsung `AMS309`/`AMS310` are EOL broker surplus. |
| **Real `2.41"` BOE `B024JMV-N50-6DP0` (`RM690B0`)** | `48.96 × 36.72` / `51.56 × 38.72` | `0.90 mm` | **`ESP32-S3` QSPI** | **ONLY viable AMOLED** — Physically fits lid XY, but drops active-to-lid ratio from **`65.3% → 42.2%`** with massive **`16.5 mm` L/R bezels** (shown live in `01-xray-internals.png` inside the amber phantom `3.1"` frame). |
| **Real `2.69"` Good Display `GDOJ0269C01` (`RM69700`)** | `54.60 × 40.95` / **`56.60 × 47.25`** | `0.505 mm` | **2-Lane MIPI-DSI ONLY** | **`FAIL` (2×)** — `47.25 mm` glass height exceeds `46.0 mm` clear lid pocket above hinge (`−1.25 mm` collision) **AND** forces `ESP32-P4 + ESP32-C6` + `1.8 V` LDO + `+4.6 V` PMIC + micro-coax harness (`R ≥ 4.5–6.0 mm` impossible inside `Ø7.6 mm` barrel). |
| **Active `3.1"` IPS TFT LCD** | `~66 × 41` / `~72 × 46` | **`~2.50 mm`** | RGB / MIPI | **`FAIL` (2×)** — Violates true-black AMOLED spec (`ADR-0003`) **AND** explodes the `5.5 mm` lid interposer stack to **`7.75 mm`** (`−2.25 mm` hard breach). |

---

### Blocker #3 — `5.5 mm` Ultra-Thin Lid vs. Mandatory Lid Interposer PCB + PCBWay CNC Chatter (`FAIL`)

Per `#12` §3.1, the stock 45-pin ED-copper tail on `B024JMV-N50-6DP0` **cannot** cross a moving hinge (fractures in `<50–200` cycles + ACF glass peel). A passive **Lid Interposer PCB (`44 × 10 × 0.80 mm`)** carrying `Hirose FH35C-45S-0.3SHW(50)` (`0.90 mm`) + `Hirose FH12-20S-0.5SH(55)` (`2.00 mm`) is **mandatory**. Because clear vertical chin height below the `38.72 mm` glass is only `7.28 mm` (after `2.0 mm` top rim and `4.0 mm` bottom hinge knuckle), the `10.0 mm` interposer + static FPC fold **must overlap behind the lower AMOLED glass**:

- **Exact Interposer Chin Z-Stackup (`2.41"` AMOLED):**
  `0.70 mm` cover glass + `0.25 mm` OCA/VHB + `0.90 mm` AMOLED + `0.30 mm` Poron + `0.80 mm` Interposer PCB + `2.00 mm` `FH12-20S` ZIF + `1.20 mm` min CNC 6061 rear wall = **`6.15 mm` > `5.50 mm` lid** → **`−0.65 mm` HARD COLLISION** (highlighted in red on `01-xray-internals.png` & `02-exploded-stackup.png`).
- **PCBWay CNC Thin-Wall Chatter Risk:** Even if `FH12-20S` (`2.00 mm`) is swapped to an ultra-low `1.00 mm` ZIF (`Hirose FH34SRJ-20S`, `5.15 mm` stack → `+0.35 mm` razor-thin margin), machining a `78 × 48 mm` unsupported pocket down to a **`1.0–1.2 mm`** floor in 6061-T6 aluminum triggers end-mill chatter, oil-canning warp, and bead-blast witness marks unless PCBWay uses custom vacuum fixtures (`+$15–$25/unit` surcharge + elevated scrap rate). Safe CNC lid thickness is **`≥ 6.8–7.0 mm`** (`1.8–2.0 mm` rear floor).

---

### Blocker #4 — `Ø7.6 mm` Brass Hinge Barrel vs. `Southco ST-4A-8S-33` & `20-Pin` Dynamic FPC (`FAIL`)

- **`Southco ST-4A-8S-33` Boss Collision:** Trade Drawing `J-ST-4A` requires a **`9.5 × 9.5 mm` (`× 7.0 mm` axial)** structural mounting envelope around the `Ø4.0 ± 0.01 mm` shaft. Inside `v05`'s `Ø7.6 mm` barrel (`−1.90 mm` deficit) and `9.0 mm` outer aluminum hinge ears (`(82 − 64)/2 = 9.0 mm`, `−0.50 mm` deficit), the `ST-4A` housing physically breaches the outer contour (RED CLASH #4).
- **Dynamic 20-Pin FPC Bend Radius:** With `1.0 mm` brass wall thickness per side, the `Ø7.6 mm` barrel yields a **`Ø5.60 mm` internal bore (`R_max = 2.80 mm`)**:
  - Off-the-shelf **`Molex Premo-Flex 15166`** (`R ≥ 4.0–5.0 mm`): **`FAIL` (`−1.20 mm` radius / `−2.40 mm` bore deficit)**.
  - Custom PCBWay **1-layer `12 µm` RA copper PI FPC** (`R ≥ 2.50 mm` hard floor): **`TIGHT / MARGINAL` (`+0.30 mm` radial clearance**, zero slack-loop tolerance, high chafe risk on brass bore edge).
- **Fix:** Grow the hinge barrel to **`Ø9.5–10.0 mm`** (`Ø7.5–8.0 mm` bore → `R = 3.75–4.0 mm` loop + clean `ST-4A` pocket retention).

---

### Detachable-Only Blockers (#5, #6, #7) — Why Detachable `OwO Pad` is Geometrically Impossible on `v05`

1. **Blocker #5 — Rear `29.3 mm` Terminal Bay (`25.30 mm` clear interior depth) vs. `ESP32-S3` + Rear USB-C + Front Pogo/Magnets (`−5.50 mm` HARD COLLISION):**
   - `ESP32-S3-WROOM-1-N16R8` (`25.5 × 18.0 × 3.1 mm`) cannot even fit vertically along `Y` (`25.5 > 25.30 mm` = `−0.20 mm` before any connectors or antenna keepout!).
   - Rotated horizontally (`25.5 mm` along `X`, `18.0 mm` along `Y`), only `7.30 mm` of `Y` remains — colliding directly with the `2× GCT USB4105` rear USB-C ports (`7.30 mm` body + `1.50 mm` SMD heel = `8.80 mm` → **`−1.50 mm` clash**), the `Mill-Max 829` pogo header (`7.50 mm` → **`−0.20 mm` clash**), and the front `Ø6×3 mm` N52 magnets (`4.0 mm` intrusion → **`−5.50 mm` combined Y clash** at `X = +24 mm`, RED CLASH #2A).
   - Furthermore, the full Terminal silicon + connectors require **`~1,750–1,950 mm²`** of PCB courtyard vs. **`1,973 mm²`** total interior floorplan (`78.0 × 25.3 mm`) — leaving **zero RF antenna window** (solid aluminum/brass Faraday cage) and **zero room for any meaningful speaker**.
2. **Blocker #6 — Front `27.5 mm` Detachable `OwO Pad` vs. Standalone 3rd `GCT USB4105` USB-C (`−3.55 mm` HARD COLLISION):**
   - The rear edge of the recessed key well sits at `Y = −2.25 mm`, leaving only **`3.75 mm`** between the key well and the `Y = +1.50 mm` dock seam.
   - A `7.30 mm` deep `GCT USB4105` USB-C receptacle on the Pad's rear face plunges to `Y = −5.80 mm` — **`−3.55 mm` straight through the center MX switch housing** (RED CLASH #2B)!
   - Moving the USB-C port to the left/right side wings (`|X| ∈ [29.8, 39.0]` = `9.20 mm` wide) still fails because `GCT USB4105` (`8.94 mm` shell + `1.6 mm` TH shield legs = `10.5 mm` courtyard) exceeds `9.20 mm` by **`−1.30 mm`**, while `RP2040` (`7×7 mm`), `GD25Q16E` (`5×6 mm`), `TPS2116`, `TS3USB221A`, and `2× USBLC6` fight for the remaining `216 mm²` slivers.
   - Even the Pad-side `Ø6×3.0 mm` N52 magnets (`3.0 mm` deep + `0.75 mm` front wall = `3.75 mm`) leave **`0.00 mm` aluminum wall** behind them into the key well!
3. **Blocker #7 — Acoustic Bay Collapse (`Dayton DMA45-4` & `30 mm` Driver Both Impossible):**
   - `Dayton DMA45-4` (`46.0 × 46.0 × 26.1 mm`): **`−20.70 mm` Y clash & `−11.10 mm` Z clash** (`IMPOSSIBLE`).
   - `PUI AS03604MR-N50-R` (`Ø36 × 14.5 mm`): **`−10.70 mm` Y clash** (`IMPOSSIBLE`).
   - `NOTES.md`'s claimed `30 mm` driver (`Ø30 × 12 mm`): **`−4.70 mm` Y clash** inside `25.3 mm` rear bay (`IMPOSSIBLE`).
   - Only a slim **`28 × 14 × 4.5 mm` laptop racetrack speaker** (`PUI AS02808MR-N50-R` / `CUI CMS-281445`) physically fits — yielding `~10–14 cm³` in **Unified** (tiny bright laptop squeaker, zero passive radiator, `~11×` below `150 cm³` spec) and `<4 cm³` unusable scrap volume in **Detachable**.

---

## 2. Complete Component-by-Component Clearance Matrix (`1:1` Datasheet Audit)

| Subsystem / Component | Exact Datasheet Envelope (mm) | Unified `v05` Margin & Verdict | Detachable `v05` Margin & Verdict |
|---|---|---|---|
| **3× MX Switches + `Kailh CPG151101S11` + `5.8 mm` Caps** | `59.6 × 20.2 × 17.35` *(incl. 1.6 PCB + 0.5 gap)* | **`−3.14 mm` Z (`FAIL`)**<br>*(`−4.64 mm` vs 3.5 mm brass; front `Z = −0.85 mm`)* | **`−3.14 mm` Z (`FAIL`)**<br>*(Identical floor breakthrough)* |
| **Display Panel (`3.1"` Claim vs `2.41"` `RM690B0`)** | Claim: N/A · Real `2.41"`: `51.56 × 38.72 × 0.90` | **`FAIL` (3.1" nonexistent)** / **`TIGHT` (`2.41"` = 42% lid)** | **`FAIL` (3.1" nonexistent)** / **`TIGHT` (`2.41"` = 42% lid)** |
| **`2.69"` `GDOJ0269C01` Alt (`ESP32-P4+C6` MIPI)** | `56.60 × 47.25 × 0.505` + P4+C6 + coax | **`−1.25 mm` lid H (`FAIL`)** + coax impossible | **`−1.25 mm` lid H (`FAIL`)** + zero PCB room |
| **Lid Interposer PCB + `FH35C-45S` + `FH12-20S`** | `44 × 10 × 0.8` + `0.9` / `2.0` ZIF (`6.15 mm` total) | **`−0.65 mm` Z (`FAIL`)** inside `5.50 mm` lid | **`−0.65 mm` Z (`FAIL`)** inside `5.50 mm` lid |
| **`2× Southco ST-4A-8S-33` Friction Hinges** | `9.5 × 9.5 × 7.0` boss, `Ø4.0` shaft | **`−1.90 mm` barrel / `−0.50 mm` ear (`FAIL`)** | **`−1.90 mm` barrel / `−0.50 mm` ear (`FAIL`)** |
| **`20-Pin` Dynamic FPC (`C-Loop` in `Ø5.6 mm` Bore)** | `10.5 W × 0.055 T`, `R ≥ 2.5` (1L) / `≥ 4.0` (`15166`) | **`+0.30 mm` 1L (`TIGHT`)** / **`−1.20 mm` R `15166` (`FAIL`)** | **`+0.30 mm` 1L (`TIGHT`)** / **`−1.20 mm` R `15166` (`FAIL`)** |
| **`ESP32-S3-WROOM-1-N16R8` (+ RF Keepout)** | `25.5 × 18.0 × 3.1` (+ `6.5 mm` PCB ant) | **`+4.5 mm` XY (`PASS`*)**<br>*(*metal cage blocks RF unless PC slot added)* | **`−5.50 mm` Y (`FAIL`)**<br>*(Clashes rear USB-C + front magnet in `25.3 mm` bay)* |
| **`USB2514B` + `24 MHz` + `CP2102N` + `2× MMBT3904`** | `6×6` + `3.2×2.5` + `4×4` + `2× SOT-23` | **`PASS`** (fits rear `29.8 × 78 mm` Unified bay) | **`TIGHT`** (requires dense double-sided SMT) |
| **`TPS562201` + `4×4 L` + `LM27762` + `TPS7A2033`** | `SOT-23-6` + `4×4×2` + `3×2` + `SOT-23-5` | **`PASS`** | **`TIGHT`** (tight clearances around ZIF/pogo) |
| **`3× TPS2553` + `3× USBLC6` + `DRV5032`** | `SOT-23-6` / `SOT-23-3` | **`PASS`** *(only `2×` needed in Unified)* | **`TIGHT`** |
| **`2× GCT USB4105` Rear USB-C Ports** | `8.94 × 7.30 × 3.26` (`8.8 mm` w/ heel) | **`PASS`** at `X = ±24.0 mm` | **`FAIL`** (Right port collides `−1.5 to −5.5 mm` w/ `ESP32-S3`) |
| **`MAX98357A` + `470 µF` Cap + Speaker** | `3×3` + `Ø8×6.5` + `28×14×4.5` racetrack | **`TIGHT` (`~10–14 cm³`)**<br>*(`DMA45-4` & `30 mm` `FAIL`; zero PR)* | **`FAIL` (`<4 cm³`)**<br>*(`DMA45-4` `−20.7 mm`, `30 mm` `−4.7 mm`)* |
| **`6× SK6812MINI-E` + `SN74LV1T34` + Diffuser** | `3.2 × 2.8 × 1.4` + `1.90 mm` PC rim | **`PASS`** (perimeter rim) | **`TIGHT`** (interrupted by dock seam & MX sockets) |
| **Detachable Delta: `Mill-Max 829/399` + `4× Ø6×3` N52** | `10.2 × 7.5` pogo + `Ø6×3.0` magnets | *N/A (omitted)* | **`FAIL`** (`0.00 mm` rear key-well wall behind Pad magnets!) |
| **Detachable Delta: `RP2040` + `GD25Q16E` + `TPS2116` + `TS3USB221A`** | `7×7` + `5×6` + `2.1×1.6` + `2×1.5` | *N/A (omitted)* | **`TIGHT / FAIL`** (squeezed into `9.2 mm` side wings) |
| **Detachable Delta: Pad 3rd `GCT USB4105` USB-C** | `8.94 × 7.30 × 3.26` | *N/A (omitted)* | **`−3.55 mm` Y (`FAIL`)** *(plunges into center MX switch!)* |

---

## 3. PCBWay CNC / PCBA / Gift-Assembly Scorecard (`/10`) Benchmarked vs. `02` & `04`

Benchmarked directly against [`02 · Cyberdeck Wedge`](../../mockups/02-cyberdeck-wedge/NOTES.md) and [`04 · Slim Pedestal Monitor`](../../mockups/04-slim-pedestal-monitor/NOTES.md) at gift-batch scale (**qty 10–25**):

| Rubric Dimension (Weight) | `02 · Cyberdeck Wedge` | `04 · Slim Pedestal Monitor` | `v05 · Unified (As-Drawn)` | `v05 · Detachable (As-Drawn)` |
|---|---:|---:|---:|---:|
| **1. 3-Axis CNC Ease & Wall Stability (`2.0`)** | `1.7` *(1-pc upper shell, rigid walls, `35°` pocket)* | `1.6` *(100% 3-axis flat `9.5 mm` head + spine)* | `0.8` *(`7.74°` taper + `5.5 mm` chatter lid + deep-bored brass barrel)* | `0.5` *(above + `0 mm` magnet wall + matched split tapers)* |
| **2. Display Sourcing & Interconnect (`2.0`)** | `2.0` *(stocked `2.41"` `RM690B0`, `<25 mm` static FPC)* | `1.8` *(stocked `2.41"` `RM690B0`, `~40 mm` static FPC)* | `0.4` *(`3.1"` nonexistent; `2.41"` wastes lid; dynamic FPC + interposer)* | `0.4` *(identical panel & lid interposer failure)* |
| **3. PCB / PCBA Simplicity & Yield (`2.0`)** | `1.9` *(1× single-sided 4L board, `68×72 mm`)* | `1.8` *(1× single-sided 4L board in base)* | `0.9` *(2× rigid PCBs + custom 1L RA flex; MX floor clash)* | `0.3` *(3× rigid PCBs + custom flex + double-sided dense SMT + clashes)* |
| **4. Acoustic & Thermal Packaging (`2.0`)** | `1.8` *(`~112 cm³`, native `DMA45-4` + `DMA58-PR`)* | `1.4` *(`~62 cm³`; `~105 cm³` if `36 mm` base)* | `0.5` *(`~10–14 cm³` laptop racetrack only; zero PR; 10× below spec)* | `0.1` *(`<4 cm³` unusable; `DMA45`/30mm impossible)* |
| **5. Gift-Grade Assembly & Reliability (`2.0`)** | `1.8` *(zero hinges, solid monolith, rapid build)* | `1.7` *(zero hinges, openable spine channel)* | `0.8` *(`±0.01 mm` hinge reaming + dynamic FPC loop threading)* | `0.4` *(all above + pogo/magnet stackup + USB-C clash)* |
| **TOTAL SCORE (`/10`)** | **`9.2 / 10`** | **`8.3 / 10`** | **`3.4 / 10`** *(`5.8 / 10` as `v05-R2`)* | **`1.7 / 10`** *(IMPOSSIBLE)* |
| **Est. Landed Cost Delta vs. `02` (Qty 10–25)** | Baseline (`~$125` Term) | `+$10–$16` (`~$138` Term) | **`+$38–$55`** *(extra CNC lid/barrel + hinges + interposer + 1L flex + fixture scrap)* | **`+$75–$105`** *(+Pad CNC/brass/PCBA/pogo — and still physically unbuildable!)* |

---

## 4. Minimum Rescue Spec (`v05-R2 Unified`) — If You Keep the Tapered Wedge Silhouette

To turn `v05` from `FAIL (3.4/10)` into a **physically buildable `PASS (5.8/10)`** without abandoning its PowerBook/Air aesthetic:

1. **Lock to Unified Single-Motherboard** (abandon Detachable `OwO Pad` on `v05` — making it detachable requires stretching footprint depth `+18 mm` to `~76 mm`, turning it into a chunky mini-laptop).
2. **Resolve Front MX Floor Breakthrough:** Either **bump base taper `+4.0 mm`** (`20.0 mm` front → `27.0 mm` rear, keeping full-height MX + `Kailh CPG151101S11` + `2.5 mm` brass base) **OR** switch to **Kailh Choc V1 (`PG1350`)** low-profile hot-swap switches (preserving `16.0 → 23.0 mm` taper, sacrificing standard MX keycap/switch compatibility).
3. **Thicken Lid `5.5 → 6.8 mm`** (eliminates the `−0.65 mm` Lid Interposer + `FH12-20S` collision and gives PCBWay a chatter-free `1.85 mm` 6061 pocket floor).
4. **Enlarge Exposed Brass Barrel `Ø7.6 → Ø9.5–10.0 mm`** (accepts `2× Southco ST-4A-8S-33` `9.5×9.5 mm` bosses cleanly AND opens a `Ø7.6–8.0 mm` hollow wireway for `R = 3.8–4.0 mm` `Molex Premo-Flex 15166` or 1L RA dynamic FPC).
5. **Accept `2.41"` `RM690B0` AMOLED** (shrink lid width from `82 → 74–76 mm` to restore proportional bezels from `16.5 mm` down to `~11 mm`) and accept **laptop-grade `28×14 mm` Foley audio (`~12 cm³`)** instead of `DMA45-4` bass warmth.
