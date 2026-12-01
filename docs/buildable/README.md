# OwO Buildable Finalists (`R1`–`R4`) — 100%-Real Hardware Production Candidates

> **🏆 Locked Winner (`ADR-0009`, `#19`):** **[`R1` LEGO-Proportioned `2×2` Cyberdeck Wedge Pro + `2×1` OwO Pad](./r01-lego-wedge-pro/)** (`80.0 × 80.0 × 76.0 mm` `45.0°` Terminal + `80.0 × 40.0 × 20.0 mm` Pad → exact `2×3` `80.0 × 120.0 mm` docked monolith · `9.2 / 10` PCBWay 3-axis CNC · `~160–168 cm³` `DMA45-4` + `DMA58-PR` · `+18.62 / +2.00 mm` sightline · `4×` 96-spp photoreal `1:1` LEGO comparison renders in [`./r01-lego-wedge-pro/NOTES.md`](./r01-lego-wedge-pro/NOTES.md) · [`ADR-0009`](../adr/0009-lego-wedge-pro-and-2x1-owo-pad.md)).

All four finalists below are **100% physically buildable, collision-free production candidates** built strictly around the verified **`2.41"` BOE `B024JMV-N50-6DP0` (`RM690B0` QSPI AMOLED, `48.96 × 36.72 mm` active, `600×450` 4:3)**, **`ESP32-S3-WROOM-1-N16R8`**, **`USB2514B`**, **`CP2102N`**, **`MAX98357A`**, and **3× 5-pin `Kailh CPG151101S11` MX hot-swap sockets**. Every render is a verified `1280×720` `Blender 5.2.1 LTS` Cycles `METAL` GPU (`96` samples + OpenImageDenoise) output with `0` BVH hand or internal collisions.

---

## Final Decision Matrix (`R1`–`R4`)

| ID | Name | Architecture (Detachable vs Folding) | Dimensions (mm) | Verified `2.41"` AMOLED | Seated Sightline (Upright / Slouched) | Net Acoustic `cm³` & Driver | PCBWay Score | Complete Gift Cost (Qty 10–25) |
|---|---|---|---|---|---|---|---|---|
| **`R1`** | **[Cyberdeck Wedge Pro](./r01-cyberdeck-wedge-pro/NOTES.md)** | **Detachable** (`OwO Pad` magnetic pogo dock + Hub P1 `UwU` compat) | Terminal `78.0 × 86.0 × 20.0 → 36.0 → 70.0` · Pad `75.0 × 56.6 × 20.0` (`28.2` caps) · Docked `78.0 × 142.6 × 70.0` | `BOE B024JMV-N50-6DP0` (`RM690B0`, `32.0°` ramp, `0.65 mm` CNC pocket, `<25 mm` static FPC) | **`+18.59 mm` / `+1.06 mm`** *(+16 mm ledge fixes `02` slouched eclipse)* | **`~142.2 cm³`** (`0.142 L`) · `Dayton DMA45-4` + `DMA58-PR` | **`9.0 / 10`** | **`~$172`** *(`~$128` Term + `~$44` Pad)* |
| **`R2`** | **[Slim Flatscreen Studio Pedestal Pro](./r02-slim-pedestal-pro/NOTES.md)** | **Detachable** (`OwO Pad` magnetic pogo dock + Hub P1 `UwU` compat) | Terminal `78.0 × 82.0 × 96.8` (`9.5 mm` head, `36.0 mm` rear deck) · Pad `75.0 × 56.6 × 20.0` · Docked `78.0 × 138.85 × 96.8` | `BOE B024JMV-N50-6DP0` (`RM690B0`, `16.0°` floating head, `63 × 45 mm` AR glass, `38.8 mm` static FPC) | **`+36.98 mm` / `+17.51 mm`** *(best-in-class)* | **`~105–115 cm³`** (`~108 cm³` nom.) · `Dayton DMA45-4` + `DMA45-PR` | **`8.4 / 10`** | **`~$176`** *(`~$132` Term + `~$44` Pad)* |
| **`R3`** | **[Remediated Unified Cyberdeck Clamshell](./r03-unified-cyber-clamshell/NOTES.md)** | **Folding (Unified Unibody)** *(built-in 3× MX deck; `UwU` via Hub P1)* | Closed `78.0 × 57.0 × 32.30` (`25.1` base + `7.0` lid) · Open (`110°`) `78.0 × 74.4 × 77.0` | `BOE B024JMV-N50-6DP0` (`RM690B0`, `44.3%` active / `77.7%` `70×45` AR glass, `R=3.5` 1L RA-Cu FPC) | **Clear at `110°`** *(20° recline; `0` hand collisions, `+0.07–0.14 mm` key gap)* | **`~14–16 cm³`** · `28×14×7.5 mm` racetrack + `22×10 mm` PR | **`6.0 / 10`** | **`~$155–$175`** |
| **`R4`** | **[Remediated Unified Mini MacBook Pro `2.41"`](./r04-unified-mini-mbp/NOTES.md)** | **Folding (Unified Unibody)** *(built-in 3× MX deck; `UwU` via Hub P1)* | Closed `75.0 × 88.0 × 31.5` (`25.0` deck, `31.5` crown, `6.5` lid) · Open (`110°`) | `BOE B024JMV-N50-6DP0` (`RM690B0`, `66.3%` outer lid / `73.5%` inside alu rim, `R=3.0` 1L RA-Cu FPC) | **Clear at `110°`** *(`0` hand collisions, `+0.12–0.19 mm` key gap)* | **`~22 cm³`** · `PUI AS03604MR-N50-R` (`Ø36×18 mm`, no PR) | **`5.6 / 10`** | **`~$158–$174`** |

---

## `R1` — Cyberdeck Wedge Pro (`r01-cyberdeck-wedge-pro`)

- **Specs & Telemetry:** [`./r01-cyberdeck-wedge-pro/NOTES.md`](./r01-cyberdeck-wedge-pro/NOTES.md)
- **Blender 5.2.1 CAD Script:** [`../../hardware/buildable/r01-cyberdeck-wedge-pro/build_render.py`](../../hardware/buildable/r01-cyberdeck-wedge-pro/build_render.py)
- **Why it wins:** Highest PCBWay manufacturability (**`9.0 / 10`**), largest sealed Foley bass chamber (**`~142.2 cm³`** for `Dayton Audio DMA45-4` + `DMA58-PR`), full zero-cable detachable **`OwO Pad`**, and `+16.0 mm` Raised Sightline Ledge fixing `02-cyberdeck-wedge`'s slouched knuckle eclipse (`+18.59 mm` upright / `+1.06 mm` slouched).

![R1 Hero Desk](./r01-cyberdeck-wedge-pro/01-hero-desk.png)
![R1 Hand in Use](./r01-cyberdeck-wedge-pro/02-hand-in-use.png)
![R1 Detached Pad](./r01-cyberdeck-wedge-pro/03-detached-pad.png)

---

## `R2` — Slim Flatscreen Studio Pedestal Pro (`r02-slim-pedestal-pro`)

- **Specs & Telemetry:** [`./r02-slim-pedestal-pro/NOTES.md`](./r02-slim-pedestal-pro/NOTES.md)
- **Blender 5.2.1 CAD Script:** [`../../hardware/buildable/r02-slim-pedestal-pro/build_render.py`](../../hardware/buildable/r02-slim-pedestal-pro/build_render.py)
- **Why it wins:** Best-in-class seated sightlines (**`+36.98 mm` upright / `+17.51 mm` slouched**), iconic `9.5 mm` thin `16.0°` floating flatscreen on a pure 3-axis CNC swept spine (`8.4 / 10` PCBWay), full detachable **`OwO Pad`**, and stepped `36.0 mm` rear acoustic deck unlocking **`~105–115 cm³`** (`Dayton Audio DMA45-4` + `DMA45-PR`).

![R2 Hero Desk](./r02-slim-pedestal-pro/01-hero-desk.png)
![R2 Hand in Use](./r02-slim-pedestal-pro/02-hand-in-use.png)
![R2 Detached Pad](./r02-slim-pedestal-pro/03-detached-pad.png)

---

## `R3` — Remediated Unified Cyberdeck Clamshell (`r03-unified-cyber-clamshell`)

- **Specs & Telemetry:** [`./r03-unified-cyber-clamshell/NOTES.md`](./r03-unified-cyber-clamshell/NOTES.md)
- **Blender 5.2.1 CAD Script:** [`../../hardware/buildable/r03-unified-cyber-clamshell/build_render.py`](../../hardware/buildable/r03-unified-cyber-clamshell/build_render.py)
- **Why it wins:** Best folding hinge architecture (**`6.0 / 10`** PCBWay) with twin `Ø9.8 mm` turned satin-brass hinge pods (`2× Southco ST-4A-8S-33`), concealed `Ø9.0 mm` clutch (`R = 3.5 mm` 1L RA-Cu dynamic FPC), and flat `32.30 mm` pocket-clamshell closure over full 5-pin MX hot-swap switches — trading detachable `OwO Pad` and desktop bass (`~14–16 cm³`).

![R3 Hero Desk](./r03-unified-cyber-clamshell/01-hero-desk.png)
![R3 Hand in Use](./r03-unified-cyber-clamshell/02-hand-in-use.png)
![R3 Folded Closed](./r03-unified-cyber-clamshell/03-folded-closed.png)

---

## `R4` — Remediated Unified Mini MacBook Pro `2.41"` (`r04-unified-mini-mbp`)

- **Specs & Telemetry:** [`./r04-unified-mini-mbp/NOTES.md`](./r04-unified-mini-mbp/NOTES.md)
- **Blender 5.2.1 CAD Script:** [`../../hardware/buildable/r04-unified-mini-mbp/build_render.py`](../../hardware/buildable/r04-unified-mini-mbp/build_render.py)
- **Why it wins:** Iconic `75.0 × 88.0 × 31.5 mm` Space Black Mini MacBook Pro silhouette with **`66.3%`** razor-bezel `2.41"` `RM690B0` AMOLED (`73.5%` inside alu rim), real `3.75 mm` travel 5-pin MX switches, and `~22 cm³` `PUI AS03604MR-N50-R` rear crown — trading detachable `OwO Pad`, deep bass, and `5.6 / 10` PCBWay hinge-reaming / custom `R = 3.0 mm` RA-Cu FPC complexity.

![R4 Hero Desk](./r04-unified-mini-mbp/01-hero-desk.png)
![R4 Hand in Use](./r04-unified-mini-mbp/02-hand-in-use.png)
![R4 Folded Closed](./r04-unified-mini-mbp/03-folded-closed.png)
