# 3D IC, Connector & PCBWay Feasibility Studies (`#12`–`#16`)

- **Parent Epic:** Wayfinder Map `#1` (`constdecimalserrno/owo-terminal`)
- **Primary Panel, Hinge & FPC Research (`#12`):** [`docs/research/clamshell-panels-and-hinges.md`](../research/clamshell-panels-and-hinges.md)
- **Audited Clamshell Shortlist (`#13`–`#16`):** [`v01`](./v01-ultraslim-bezel-241/FEASIBILITY.md) · [`v05`](./v05-powerbook-g4-titanium-wedge/FEASIBILITY.md) · [`v06`](./v06-thinkpad-cyber-clamshell/FEASIBILITY.md) · [`v07`](./v07-low-profile-choc-slimbook/FEASIBILITY.md)
- **Non-Folding Production Benchmarks:** [`02` Cyberdeck Wedge](../mockups/02-cyberdeck-wedge/NOTES.md) (`ADR-0008`) · [`04` Slim Pedestal Monitor](../mockups/04-slim-pedestal-monitor/NOTES.md)

---

## Executive Verdict

All four shortlisted folding Mini 3-Key MacBook Pro concepts (`v01`, `v05`, `v06`, `v07`) were rebuilt at **1:1 millimeter datasheet scale** in **Blender 5.2.1 LTS (Cycles Metal GPU)** with every real IC, connector, switch socket, speaker driver, hinge housing, and dynamic FPC bend loop modeled and cross-checked against [`#12` (`clamshell-panels-and-hinges.md`)](../research/clamshell-panels-and-hinges.md):

1. **`2.41"` `RM690B0` is the ONLY Active `ESP32-S3` QSPI Bare AMOLED:** Per `#12`, **zero** active Tier-1 bare color AMOLEDs exist in the `2.8"–3.5"` range. BOE **`B024JMV-N50-6DP0` (`2.41"`, `600×450`, `51.56 × 38.72 × 0.90 mm`)** is the largest actively produced bare AMOLED drivable natively by `ESP32-S3-WROOM-1-N16R8` over QSPI. (`2.69"` `GDOJ0269C01` `RM69700` is 2-lane MIPI-DSI ONLY—forcing an `ESP32-P4 + ESP32-C6` redesign, `1.8 V` LDO, `+4.6 V` PMIC, and `$15–$25` micro-coax harness; active `2.8"–3.5"` color panels are IPS TFT LCDs or EOL mobile surplus.)
2. **Detachable `OwO Pad` Clamshells = 4 / 4 `HARD FAIL` (`IMPOSSIBLE`):** Splitting any compact `52–88 mm` deep clamshell into a detachable front `OwO Pad` + rear `OwO Terminal` produces 4 to 7 simultaneous hard physical collisions: `ESP32-S3` collides `−1.5 to −12.5 mm` into rear `GCT USB4105` ports and front `Mill-Max 829` / N52 magnets; the Pad's standalone 3rd `USB4105` and `RP2040` smash directly into the mechanical switches; Terminal PCB courtyard density overflows to **`116.9%–156%`**; and acoustic volume collapses to **`<4–18 cm³`**.
3. **Mandatory Clamshell Interconnect & Hinge Reaming Tax (`#12`):** Folding the stock 45-pin ED-copper ACF glass tail across a hinge fractures it in `<50–200` cycles. Every viable clamshell requires a **Lid Interposer PCB** (`38–44 × 10–11 × 0.8 mm`) + `Hirose FH35C-45S` + `20-pin 0.5 mm` GSG **1-layer Rolled-Annealed (RA) `12 µm` Cu dynamic FPC** (`R ≥ 2.5 mm` floor; `R ≥ 4.0 mm` for zero-NRE `Molex Premo-Flex 15166`) routed through a hollow center clutch flanked by **`2× Southco ST-4A-8S-33`** (`9.5 × 9.5 × 7.0 mm` bosses, `Ø4.0 ± 0.01 mm` H7/p6 press-fit shafts requiring post-anodize masking or precision reaming).
4. **PCBWay Manufacturability Reality (`v06 6.0` / `v01 5.6` vs. `02 Wedge 8.8–9.2` / `04 Pedestal 8.2–8.4`):** Even after remediating base height (`+2.5 mm`) and shrinking to the `2.41"` AMOLED, the best Unified clamshells (`v06` at **`6.0 / 10`**, `v01` at **`5.6 / 10`**) surrender detachable `OwO Pad` (`ADR-0007`), drop to tiny **`~12–22 cm³`** laptop-class acoustics (`~85–92%` below `150 cm³` Foley spec), and require `2–3×` more assembly time and CNC parts than **`02` Cyberdeck Wedge** and **`04` Slim Pedestal**.

---

## Master Unified vs. Detachable & PCBWay Manufacturability Scorecard

| Architecture / Variant | Issue | Display Reality (`#12`) | Unified Verdict | Detachable `OwO Pad` Verdict | Hinge & Dynamic FPC (`#12`) | Net Acoustic Volume | PCBWay Score (`/10`) |
|---|---|---|---|---|---|---|---:|
| **`02` Cyberdeck Wedge** *(Benchmark #1 · `ADR-0008`)* | `#2` | **`2.41"` `RM690B0`** *(Verified QSPI)* | N/A *(built for Detachable)* | **`PASS`** *(`78 × 142.6 × 58 mm` docked; full `OwO Pad` + `UwU` compat)* | **None** *(`<25 mm` static OEM FPC; zero reaming)* | **`~112 cm³`** *(`Dayton DMA45-4` + `DMA58-PR`)* | **`8.8–9.2 / 10`** |
| **`04` Slim Flatscreen Pedestal** *(Benchmark #2)* | `#2` | **`2.41"` `RM690B0`** *(Verified QSPI)* | N/A *(built for Detachable)* | **`PASS`** *(pure 3-axis CNC; best seated sightline)* | **None** *(`~40 mm` static FPC in openable spine)* | **`~62 → 105 cm³`** *(`AS03604MR` / `DMA45-4`)* | **`8.2–8.4 / 10`** |
| **`v06` Stealth Cyberdeck Clamshell** | [`#15`](./v06-thinkpad-cyber-clamshell/FEASIBILITY.md) | `2.8"` nonexistent → **use `2.41"` `RM690B0`** | **`TIGHT → PASS`** *(w/ `+2.5 mm` base → `32.3 mm`, `Ø9.8` pods)* | **`FAIL` (`IMPOSSIBLE`)** *(4 hard collisions; `~3.5–4.5 cm³` audio)* | **`PASS`** *(`2× ST-4A` in `Ø9.8 mm` brass pods; `R=3.5 mm` RA-FPC)* | **`~12–16 cm³`** *(`28×14` racetrack + `22×10` PR)* | **`6.0 / 10`** *(Unified)* / **`2.7 / 10`** *(Detach)* |
| **`v01` Razor-Bezel `2.41"` Clamshell** | [`#13`](./v01-ultraslim-bezel-241/FEASIBILITY.md) | **`2.41"` `RM690B0`** *(Verified QSPI)* | **`TIGHT → PASS`** *(w/ `+2.5 mm` base → `31.5 mm`, `38×11` interposer)* | **`FAIL` (`IMPOSSIBLE`)** *(`116.9%` PCB overflow; `0.50 mm` wall blowout)* | **`TIGHT`** *(`ST-4A` shifted `(5.25, 23.25)`; `R=3.0 mm` blocks `15166`)* | **`~22 cm³`** *(`PUI AS03604MR` sealed, no PR)* | **`5.6 / 10`** *(Unified)* / **`2.1 / 10`** *(Detach)* |
| **`v05` PowerBook / Air Tapered Wedge** | [`#14`](./v05-powerbook-g4-titanium-wedge/FEASIBILITY.md) | `3.1"` nonexistent → `2.41"` (`42.2%` lid) | **`FAIL` (`3.4/10`)** *(4 blockers; `5.8/10` as thickened `v05-R2`)* | **`HARD FAIL` (`IMPOSSIBLE`)** *(7 collisions; Pad USB-C hits MX switch)* | **`FAIL`** *(`Ø7.6` barrel hits `ST-4A` `−1.9 mm`; `5.5 mm` lid clash)* | **`~10–14 cm³`** *(Unified)* / **`<4 cm³`** *(Detach)* | **`3.4 / 10`** *(As-drawn)* / **`1.7 / 10`** *(Detach)* |
| **`v07` Low-Profile Choc SlimBook** | [`#16`](./v07-low-profile-choc-slimbook/FEASIBILITY.md) | `3.0"` nonexistent → `2.41"` (`47.0%` lid) | **`FAIL`** *(breaks 5-pin MX; `ST-4A` `−3.5 mm`; `R=2.2 mm` FPC pinch)* | **`HARD FAIL` (`IMPOSSIBLE`)** *(5 collisions; `156%` PCB overpack)* | **`FAIL`** *(`Ø6.0` barrel pinches FPC; `6.0 mm` lid fails interposer Z)* | **`~8–11 cm³`** *(Unified)* / **`0–5 cm³`** *(Detach)* | **`3.8 / 10`** *(Unified)* / **`1.8 / 10`** *(Detach)* |

---

## Variant-by-Variant 3D Cutaway Audits

### `v01` — Razor-Bezel `2.41"` Clamshell (`#13`)

- **Full Audit:** [`docs/feasibility/v01-ultraslim-bezel-241/FEASIBILITY.md`](./v01-ultraslim-bezel-241/FEASIBILITY.md)
- **Blender 5.2.1 CAD & BVH Audit Script:** [`hardware/feasibility/v01-ultraslim-bezel-241/build_cutaway.py`](../../hardware/feasibility/v01-ultraslim-bezel-241/build_cutaway.py)
- **Key Findings:** Only variant built natively around the verified **`2.41"` `RM690B0` QSPI AMOLED**, and the only clamshell that fits **`PUI AS03604MR-N50-R` (`Ø36 × 18 mm`)** inside its rear acoustic crown (`~22 cm³` sealed after deleting `APR050SO-R`). However, real `Kailh CPG151101S11` + MX switches collide `−0.45 to −2.20 mm` under the `22.5 mm` closed deck, `Southco ST-4A` pokes `+1.50 mm` through the mockup roof, and the `44 × 10 mm` interposer hits the hinge bosses (`47` BVH-audited meshes fix this cleanly once base grows **`+2.50 mm` to `31.5 mm` closed** and interposer trims to `38 × 11 mm`). Detachable `40 + 48 mm` fails at `116.9%` PCB overflow and `0.50 mm` front hinge wall blowout. **PCBWay Score:** **`5.6 / 10`** (Unified Remediated) / **`2.1 / 10`** (Detachable).

| X-Ray Internals (`01-xray-internals.png`) | Exploded Z-Stackup (`02-exploded-stackup.png`) |
|---|---|
| ![v01 X-Ray Internals](./v01-ultraslim-bezel-241/01-xray-internals.png) | ![v01 Exploded Stackup](./v01-ultraslim-bezel-241/02-exploded-stackup.png) |

---

### `v05` — PowerBook / Air Tapered Wedge Clamshell (`#14`)

- **Full Audit:** [`docs/feasibility/v05-powerbook-g4-titanium-wedge/FEASIBILITY.md`](./v05-powerbook-g4-titanium-wedge/FEASIBILITY.md)
- **Blender 5.2.1 CAD Script:** [`hardware/feasibility/v05-powerbook-g4-titanium-wedge/build_cutaway.py`](../../hardware/feasibility/v05-powerbook-g4-titanium-wedge/build_cutaway.py)
- **Key Findings:** As-drawn `v05` (`82 × 57.9 mm`, `16 → 23 mm` taper, `5.5 mm` lid, `Ø7.6 mm` barrel) hits **4 hard blockers in Unified (`3.4 / 10`)** and **7 in Detachable (`1.7 / 10`)**: full-height MX + `Kailh` sockets punch **`−3.14 mm`** straight through the `2.15 mm` brass floor (`−0.85 mm` below the desk at the front edge, debunking `2.5 mm` brass pocket milling); `3.1"` AMOLED does not exist (`2.41"` shrinks active/lid ratio from `65.3% → 42.2%`); the `5.5 mm` lid fails interposer Z-stackup by `−0.65 mm` with severe CNC chatter; and `Ø7.6 mm` barrel rejects `Southco ST-4A` (`−1.90 mm`). Detachable adds a `−5.50 mm` `ESP32-S3` vs. USB-C/magnet clash and `−3.55 mm` Pad USB-C collision into the center MX switch. **PCBWay Score:** **`3.4 / 10`** (`5.8 / 10` as thickened `v05-R2`) / **`1.7 / 10`** (Detachable).

| X-Ray Internals (`01-xray-internals.png`) | Exploded Z-Stackup (`02-exploded-stackup.png`) |
|---|---|
| ![v05 X-Ray Internals](./v05-powerbook-g4-titanium-wedge/01-xray-internals.png) | ![v05 Exploded Stackup](./v05-powerbook-g4-titanium-wedge/02-exploded-stackup.png) |

---

### `v06` — Stealth Cyberdeck Clamshell (`#15`)

- **Full Audit:** [`docs/feasibility/v06-thinkpad-cyber-clamshell/FEASIBILITY.md`](./v06-thinkpad-cyber-clamshell/FEASIBILITY.md)
- **Blender 5.2.1 CAD Script:** [`hardware/feasibility/v06-thinkpad-cyber-clamshell/build_cutaway.py`](../../hardware/feasibility/v06-thinkpad-cyber-clamshell/build_cutaway.py)
- **Key Findings:** **Highest-scoring folding architecture (`6.0 / 10` Unified Revised)** with the best hinge packaging of any clamshell: twin exposed satin-brass pods (`Ø9.2 → Ø9.8 mm`) accept `2× Southco ST-4A-8S-33` with `+5.20 mm` axial margin and leave a `51.2 mm` hollow center clutch (`Ø7.4 → Ø9.0 mm` for `R = 3.5 mm` RA-Cu FPC). Raising base height `+2.5 mm` (`22.6 → 25.1 mm`, `32.3 mm` closed) clears real 5-pin MX + DSA caps (`+1.10 mm` gap), and the `7.0 mm` lid clears the **`2.41"` `RM690B0`** + interposer (`+0.35 mm` Z) once the non-existent `2.8"` AMOLED is dropped. Trades `~12–16 cm³` laptop micro-speaker acoustics (`28×14 mm` racetrack + `22×10 mm` PR). Detachable `26.5 + 30.5 mm` fails 4 simultaneous collisions (`−1.5 to −7.0 mm` `ESP32-S3`, Pad USB-C vs. Key 1, N52 magnet wall punch-through, `~3.5–4.5 cm³` audio). **PCBWay Score:** **`6.0 / 10`** (Unified Revised) / **`2.7 / 10`** (Detachable).

| X-Ray Internals (`01-xray-internals.png`) | Exploded Z-Stackup (`02-exploded-stackup.png`) |
|---|---|
| ![v06 X-Ray Internals](./v06-thinkpad-cyber-clamshell/01-xray-internals.png) | ![v06 Exploded Stackup](./v06-thinkpad-cyber-clamshell/02-exploded-stackup.png) |

---

### `v07` — Low-Profile Choc SlimBook (`#16`)

- **Full Audit:** [`docs/feasibility/v07-low-profile-choc-slimbook/FEASIBILITY.md`](./v07-low-profile-choc-slimbook/FEASIBILITY.md)
- **Blender 5.2.1 CAD Script:** [`hardware/feasibility/v07-low-profile-choc-slimbook/build_cutaway.py`](../../hardware/feasibility/v07-low-profile-choc-slimbook/build_cutaway.py)
- **Key Findings:** Proves the `21.6 mm` closed ultra-thin silhouette (`14.8 mm` deck + `6.0 mm` lid, `Ø6.0 mm` barrel) is **unbuildable as-drawn** in both Unified (`3.8 / 10`) and Detachable (`1.8 / 10`). Standard 5-pin MX + XDA smashes `−8.10 mm` through the closed lid (forcing Kailh Choc V1 with a razor-thin `+0.20 mm` pocketed brass floor); `Southco ST-4A` bursts `−3.50 mm` out of the `6.0 mm` lid and `−1.55 mm` out the rear wall; the `Ø4.4 mm` inner bore pinches the 20-pin dynamic FPC to `R = 2.2 mm` (below the `R = 2.5 mm` IPC-2223 RA floor); the `6.0 mm` lid fails interposer Z (`−0.76 mm`); `470 µF` cap hits the ceiling (`−0.05 mm`); and `3.0"` AMOLED does not exist. Detachable `26.0 + 26.2 mm` overflows Terminal PCB area by **`156%` (`−917 mm²`)** and smashes `ESP32-S3`, `USB4105`, `RP2040`, and N52 magnets into the Choc switches. **PCBWay Score:** **`3.8 / 10`** (Unified) / **`1.8 / 10`** (Detachable).

| X-Ray Internals (`01-xray-internals.png`) | Exploded Z-Stackup (`02-exploded-stackup.png`) |
|---|---|
| ![v07 X-Ray Internals](./v07-low-profile-choc-slimbook/01-xray-internals.png) | ![v07 Exploded Stackup](./v07-low-profile-choc-slimbook/02-exploded-stackup.png) |
