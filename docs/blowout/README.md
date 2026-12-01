# OwO Step-by-Step Hardware Blowouts (`ADR-0010` `S1` & Historical `R1`/`R2`)

> **🏆 Locked Winner (`ADR-0010`, `#21`):** **[`S1` Speakerless Pure `02` Slim Cyberdeck Wedge + `2×1` Smooth-Top `OwO Pad`](./s01-final/)** (`78.0 × 58.0 × 47.0 mm` `35.0°` Terminal + `78.0 × 40.0 × 20.0 mm` Pad → **`78.0 × 98.0 × 47.0 mm`** docked · **coplanar `Z = 4.5–6.7 mm` RGB Light Bar (`0.00 mm` step)** · `~6–8 min/unit` zero-solder assembly · **`21` unique parts / `37` pcs** · `$103.67` Terminal / `$44.00` Pad @ qty 10–25 · `9.5 / 10` PCBWay 3-axis CNC · complete 5-stage blowout & [`ASSEMBLY.md`](./s01-final/ASSEMBLY.md) · [`ADR-0010`](../adr/0010-speakerless-s1-pure-02-slim-wedge.md)).  
> *(Supersedes the historical acoustic [`ADR-0009` `R1` LEGO `2×2` Wedge Pro](./r01-lego-wedge-pro/ASSEMBLY.md) blowout kept below for reference.)*

Complete 6-stage exploded-view Blender 5.2.1 LTS (`Cycles METAL` GPU, `64` samples + OpenImageDenoise, `AgX - Medium High Contrast`) assembly guides for the two top-ranked detachable production finalists: **`R1` Cyberdeck Wedge Pro** (`#17`) and **`R2` Slim Flatscreen Studio Pedestal Pro** (`#18`).

Both architectures use **zero soldering during final assembly** (all SMT parts arrive PCBWay turnkey-populated; hand assembly uses only Torx fasteners, `JST-PH`/`JST-GH`, `Hirose FH35C` ZIF, hot-swap MX sockets, and EPDM/Poron seals) and pair with the identical zero-cable magnetic-pogo **`OwO Pad`** (`RP2040` + `TPS2116` + `TS3USB221A` + `3× TTC Silent Bluish White V2`).

---

## Side-by-Side Build Comparison (`R1` vs. `R2`)

| Metric | `R1` — [Cyberdeck Wedge Pro](./r01-cyberdeck-wedge-pro/ASSEMBLY.md) (`#17`) | `R2` — [Slim Flatscreen Studio Pedestal Pro](./r02-slim-pedestal-pro/ASSEMBLY.md) (`#18`) |
|---|---|---|
| **Assembly Time / Unit** | **`~12–15 min / unit`** (complete Terminal + Pad pair) | **`~15–18 min / unit`** (`~11–13 min` Terminal + `~4–5 min` Pad) |
| **Part Count** | **`28` unique parts** (`48` total physical pieces) | **`26` unique mechanical/fastener SKUs** (`48` pcs) + **`7` plug-in electronic/acoustic/display modules** |
| **Soldering Required** | **Zero** (100% turnkey PCBA + ZIF + `JST-PH` + hot-swap) | **Zero** (100% turnkey PCBA + ZIF + `JST-GH` + hot-swap) |
| **Sealed Acoustic Chamber** | **`~142 cm³`** (`~142.2 cm³`) · `Dayton DMA45-4` + `DMA58-PR` | **`~108 cm³`** (`~105–115 cm³`) · `Dayton DMA45-4` + `DMA45-PR` (via `2.5 mm` milled brass pocket) |
| **Display & FPC Routing** | `2.41"` `BOE B024JMV-N50-6DP0` (`RM690B0`) at `32.0°` ramp (`+16.0 mm` sightline ledge) · **Single-cavity direct `<25 mm` `FH35C` static FPC** | `2.41"` `BOE B024JMV-N50-6DP0` (`RM690B0`) in **`9.5 mm` 3-axis floating head** (`16.0°`) · **Swept spine `40 mm` (`39–41 mm`) static FPC + flush `2× M1.6` cover plate** |
| **Fastener SKUs** | `3` Torx SKUs (`M2.5×8`, `M2.5×5`, `M2.0×6`) | `4` Torx SKUs (`M2.5×8`, `M2.0×4`, `M2.0×6`, `6× M1.6×3.5` spine & display backplate) |
| **Seated Sightline** | `+18.59 mm` upright / `+1.06 mm` slouched *(clears knuckles)* | **`+36.98 mm` upright / `+17.51 mm` slouched** *(best-in-class unobstructed floating AMOLED)* |
| **PCBWay DFM Score** | **`9.0 / 10`** *(single upper shell, simplest cavity)* | **`8.4 / 10`** *(100% 3-axis CNC parts, zero dynamic hinges)* |
| **Estimated Cost (Qty 10–25)** | **`~$172`** (`~$128` Terminal + `~$44` Pad) | **`~$176`** (`~$132` Terminal + `~$44` Pad) |
| **Full Assembly Manual** | [`r01-cyberdeck-wedge-pro/ASSEMBLY.md`](./r01-cyberdeck-wedge-pro/ASSEMBLY.md) | [`r02-slim-pedestal-pro/ASSEMBLY.md`](./r02-slim-pedestal-pro/ASSEMBLY.md) |
| **Blender 5.2.1 LTS Script** | [`hardware/blowout/r01-cyberdeck-wedge-pro/build_blowout.py`](../../hardware/blowout/r01-cyberdeck-wedge-pro/build_blowout.py) | [`hardware/blowout/r02-slim-pedestal-pro/build_blowout.py`](../../hardware/blowout/r02-slim-pedestal-pro/build_blowout.py) |

---

## `R1` — Cyberdeck Wedge Pro (`#17`, 6 Stages)

> **Full Guide:** [`r01-cyberdeck-wedge-pro/ASSEMBLY.md`](./r01-cyberdeck-wedge-pro/ASSEMBLY.md) · **Blender Script:** [`build_blowout.py`](../../hardware/blowout/r01-cyberdeck-wedge-pro/build_blowout.py)

### Step 0 — Full Hero Isometric Blowout (`R1`)
![R1 Step 0 — Full Hero Isometric Blowout](./r01-cyberdeck-wedge-pro/01-full-blowout.png)

### Step 1 — Terminal Weighted Base, Diffuser Rim & Acoustic Sub-Assembly (`R1`)
`5.0 mm` C36000 brass Weighted Base, `2.5 mm` smoky PC Diffuser Rim, acoustic isolation bulkhead + EPDM perimeter O-ring + wire grommet, `Dayton DMA58-PR` passive radiator, and `Dayton DMA45-4` active driver (`~142.2 cm³` net sealed volume).
![R1 Step 1 — Base, Diffuser Rim & Acoustics](./r01-cyberdeck-wedge-pro/02-step1-base-acoustics.png)

### Step 2 — Single Modular Motherboard & Front Magnetic Pogo Dock (`R1`)
Matte-green 4-layer ENIG FR-4 Single Motherboard (`ESP32-S3-WROOM-1-N16R8`, `USB2514B`, `CP2102N`, `MAX98357A` + `470 µF` cap, `Hirose FH35C-45S` ZIF, `6× SK6812MINI-E`, rear dual `GCT USB4105`, front `Mill-Max 829` spring pogo header, `TI DRV5032` Hall sensor, and keyed `2× Ø6×3 mm` N52 magnets).
![R1 Step 2 — Single Motherboard & Magnetic Pogo Dock](./r01-cyberdeck-wedge-pro/03-step2-motherboard-dock.png)

### Step 3 — CNC Matte-Black Shell Closure & `2.41"` AMOLED Lamination (`R1`)
Bead-blasted matte-black 6061-T6 Cyberdeck Wedge shell (`32.0°` ramp, `+16.0 mm` Raised Sightline Ledge, 20-slot rear acoustic grille + scrim) lowering onto the chassis with `<25 mm` direct static `FH35C` FPC drop, perimeter VHB gasket, and flush optical cover glass.
![R1 Step 3 — CNC Shell & 2.41-inch AMOLED Lamination](./r01-cyberdeck-wedge-pro/04-step3-shell-display.png)

### Step 4 — Detachable `OwO Pad` Exploded Assembly (`R1`)
Silicone foot, `3.5 mm` C360 brass base, `2.2 mm` smoky PC diffuser rim, `RP2040`/`TPS2116`/`TS3USB221A` 4-layer hot-swap PCB (`3× Kailh CPG151101S11`, rear standalone `GCT USB4105`, gold `Mill-Max 399` target strip, opposite-keyed N52 magnets), Poron foam, `1.5 mm` FR-4 plate, `3× TTC Silent Bluish White V2` switches, CNC 6061 housing, and XDA PBT keycaps.
![R1 Step 4 — Detachable OwO Pad Blowout](./r01-cyberdeck-wedge-pro/05-step4-owo-pad-blowout.png)

### Step 5 — Final Assembled Pair & Magnetic Snap-Dock (`R1`)
Finished `OwO Terminal R1` and `OwO Pad` aligned `20 mm` apart along twin cyan magnetic dock axes (`DRV5032` `0 V` undocked gate → `<5 ms` Hub Port 4 enumeration on snap).
![R1 Step 5 — Final Assembled Pair & Magnetic Snap-Dock](./r01-cyberdeck-wedge-pro/06-step5-final-dock.png)

---

## `R2` — Slim Flatscreen Studio Pedestal Pro (`#18`, 6 Stages)

> **Full Guide:** [`r02-slim-pedestal-pro/ASSEMBLY.md`](./r02-slim-pedestal-pro/ASSEMBLY.md) · **Blender Script:** [`build_blowout.py`](../../hardware/blowout/r02-slim-pedestal-pro/build_blowout.py)

### Step 0 — Full Hero Isometric Blowout (`R2`)
![R2 Step 0 — Full Hero Isometric Blowout](./r02-slim-pedestal-pro/01-full-blowout.png)

### Step 1 — `36 mm` Weighted Base, Diffuser Rim & `DMA45-4` / `DMA45-PR` Acoustics (`R2`)
CNC-pocketed `5.0 mm` C36000 brass Weighted Base (`2.5 mm` milled floor pocket giving `30.5 mm` vertical clearance), `2.5 mm` smoky PC Diffuser Rim, raw CNC acoustic isolation bulkhead + EPDM O-ring, and `Dayton DMA45-4` + `DMA45-PR` sealing `~108 cm³`.
![R2 Step 1 — 36 mm Weighted Base, Diffuser Rim & Acoustics](./r02-slim-pedestal-pro/02-step1-base-acoustics.png)

### Step 2 — Single Modular Motherboard & Front Magnetic Pogo Dock (`R2`)
Single Modular Motherboard (`70 × 74 mm`) seated on `4×` brass standoffs with `ESP32-S3-WROOM-1-N16R8` antenna facing the `-X` smoky PC rim, `JST-GH` speaker lead through the bulkhead grommet, front `Mill-Max 829` pogo header, `TI DRV5032`, and keyed `N`-Left / `S`-Right N52 magnets.
![R2 Step 2 — Single Motherboard & Magnetic Pogo Dock](./r02-slim-pedestal-pro/03-step2-motherboard-dock.png)

### Step 3 — Swept Spine Static FPC & `9.5 mm` Floating Display Head (`R2`)
Stepped `20 → 36 mm` CNC base shell, swept stand spine (`22.0 × 7.5 mm`) carrying the `40 mm` (`39–41 mm`) copper-orange static QSPI FPC ribbon sealed by a flush anodized cover plate (`2× M1.6 × 3.5 mm` Torx), and the razor-thin `9.5 mm` 3-axis CNC floating display head (`2.41"` `BOE` AMOLED, `63 × 45 mm` glossy dark AR glass, `4× M1.6` rear backplate).
![R2 Step 3 — Swept Spine Static FPC & 9.5 mm Floating Display Head](./r02-slim-pedestal-pro/04-step3-spine-head-display.png)

### Step 4 — Detachable `OwO Pad` Exploded Assembly (`R2`)
Identical zero-solder `OwO Pad` exploded stackup (`3.5 mm` brass base, `2.2 mm` diffuser rim, `RP2040` hot-swap PCBA with `S`-Left / `N`-Right N52 magnets, Poron foam, `1.5 mm` FR-4 plate, `3× TTC Silent Bluish White V2` switches, CNC 6061 top shell, and sculpted XDA PBT keycaps).
![R2 Step 4 — Detachable OwO Pad Exploded Assembly](./r02-slim-pedestal-pro/05-step4-owo-pad-blowout.png)

### Step 5 — Final Assembled Pair & Magnetic Snap-Dock (`R2`)
Completed `OwO Terminal R2` (`+36.98 mm` / `+17.51 mm` unobstructed floating display) and `OwO Pad` poised along the twin magnetic alignment axes ready for zero-cable `DRV5032`-gated pogo docking.
![R2 Step 5 — Final Assembled Pair & Magnetic Snap-Dock](./r02-slim-pedestal-pro/06-step5-final-dock.png)

---

## Reproducibility

```bash
# Render all 6 R1 blowout views (Blender 5.2.1 LTS Cycles METAL GPU)
/Applications/Blender.app/Contents/MacOS/Blender --background --python hardware/blowout/r01-cyberdeck-wedge-pro/build_blowout.py -- --samples 64

# Render all 6 R2 blowout views (Blender 5.2.1 LTS Cycles METAL GPU)
/Applications/Blender.app/Contents/MacOS/Blender --background --python hardware/blowout/r02-slim-pedestal-pro/build_blowout.py -- --samples 64
```
