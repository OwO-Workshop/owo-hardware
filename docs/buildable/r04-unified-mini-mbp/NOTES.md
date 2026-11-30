# Buildable Finalist `R4` — Remediated Unified Mini MacBook Pro `2.41"` (`r04-unified-mini-mbp`)

- **Baseline Audit:** [`docs/feasibility/v01-ultraslim-bezel-241/FEASIBILITY.md`](../../feasibility/v01-ultraslim-bezel-241/FEASIBILITY.md) (`#13` Remediated Unified **`PASS`** geometry — `47` BVH-audited 1:1 components, `0` overlaps)
- **Panel & Hinge Primary Research:** [`docs/research/clamshell-panels-and-hinges.md`](../../research/clamshell-panels-and-hinges.md) (`#12`)
- **Blender 5.2.1 Render Script:** [`hardware/buildable/r04-unified-mini-mbp/build_render.py`](../../../hardware/buildable/r04-unified-mini-mbp/build_render.py) (Cycles `METAL` GPU, `96` samples + OpenImageDenoise, `AgX - Punchy`, `f/5.6` DOF, `1280×720` PNG)

---

## 1. Realistic Desktop Product Renders (`1280×720` Cycles Metal)

### Hero Desk Shot — Open at `110°` (`01-hero-desk.png`)
![R4 Hero Desk Open 110 deg](01-hero-desk.png)

### Seated Perspective — Medium Adult Right Hand in Use (`02-hand-in-use.png`)
![R4 Hand in Use](02-hand-in-use.png)

### Folded Flat Shut — `31.5 mm` Space Black Monolith (`03-folded-closed.png`)
![R4 Folded Flat Closed 31.5 mm](03-folded-closed.png)

---

## 2. Verified 100%-Buildable Physical Specifications (`#13` Remediated `PASS`)

| Parameter | Verified Buildable Value | Notes & Physical Basis |
|---|---|---|
| **Architecture** | **Unified Single-Unibody** | Single L-notched 4-layer ENIG Motherboard (`4,015.5 mm²`, `49.3%` courtyard density); **zero detachable Pad seam** (`40+48 mm` detachable split failed at `116.9%` PCB overflow + `0.50 mm` hinge wall blowout) |
| **Closed Footprint & Height** | **`75.0 W × 88.0 D × 31.5 H mm`** | Raised **`+2.50 mm`** from early `29.0 mm` mockup (`22.5 → 25.0 mm` front keyboard deck) so real 5-pin `Kailh CPG151101S11` hot-swap MX switches + XDA caps fold 100% flat shut |
| **Display Panel (`#12` Verified)** | **`2.41"` BOE `B024JMV-N50-6DP0`** (`RM690B0` QSPI AMOLED, `600×450` 4:3) | Exact **`48.96 × 36.72 mm`** active area (`51.56 × 38.72 × 0.90 mm` bare glass) — the ONLY active Tier-1 bare AMOLED natively drivable by `ESP32-S3-WROOM-1-N16R8` over QSPI |
| **Razor-Bezel Lid & Screen-to-Lid** | **`60.0 W × 45.5 H × 6.5 mm`** (`66.3%` outer / `73.5%` inside alu rim) | `3.60 mm` top bezel, `5.18 mm` chin, `5.52 mm` L/R border incl. `1.2 mm` CNC aluminum rim; trimmed `38 × 11 × 0.8 mm` Lid Interposer PCB (`FH35C-45S` + `1.0 mm` `FH34SRJ-20S` ZIF → `+2.45 mm` lid backplate) |
| **Front Keyboard Deck & Keys** | **`25.0 mm`** deck, `58.0 × 20.4 mm` well (`12.75 mm` switch plate) | `3×` 5-pin `Kailh CPG151101S11` hot-swap MX switches + blank matte-black XDA PBT keycaps (`24.70 mm` top rim = **`+0.30 mm`** clear under closed `6.5 mm` lid; `3.75 mm` real press travel; `24.25 mm` dish) + icy-cyan/white per-key backlighting + front thumb scoop |
| **Rear Acoustic Crown & Speaker** | **`60.0 × 40.0 mm`** crown flush to `31.5 mm`, **`PUI AS03604MR-N50-R`** (`Ø36 × 18 mm`) | Right-rear sealed chamber **`~22 cm³` net** behind micro-drilled top speaker dots; `APR050SO-R` passive radiator deleted (no room) |
| **Hinges & Dynamic FPC** | **`2× Southco ST-4A-8S-33`** + **`32 mm` hollow center clutch** | Shifted concealed axis **`(Y = +5.25, Z = 25.75 mm)`** (`+1.0 mm` roof margin inside `31.5 mm` crown); `10.5 mm`-wide 20-pin **1-layer RA-Cu dynamic FPC** (`R = 3.0 mm` C-loop, `15k–30k` cycles) |
| **Base Stack & Lighting** | `0.8 mm` silicone feet + **`3.0 mm` C360 brass** + **`2.2 mm` smoky PC Diffuser Rim** | Continuous perimeter plinth & addressable RGB halo (`6× SK6812MINI-E` + `SN74LV1T34`, capped `≤150–200 mA`), uninterrupted `ESP32-S3` RF keep-out facing left Diffuser Rim |
| **Rear I/O** | **Left-rear twin USB-C** (`X = −28.0 mm` Host, `X = −15.5 mm` Hub Port 1, `Z = 9.4 mm`) | Pushed to left-rear wing to clear the `Ø36 mm` speaker; Hub Port 1 preserves full USB-C compatibility for an external **Wooting UwU Stealth** or peripheral |
| **Hand Scale Audit (`MediumRightHand`)** | Index `+0.19 mm`, Middle `+0.12 mm`, Ring `+0.13 mm` (`<0.25 mm`) | `0` chassis collisions (`+0.95 mm` front lip clearance), `0` desk collisions (`min Z = 2.66 mm` above felt mat) |

---

## 3. Honest Engineering Tradeoffs & Cost Reality

| Criterion | `R4` Unified Mini MBP `2.41"` | Production Benchmark Comparison (`02` Cyberdeck Wedge / `04` Slim Pedestal) |
|---|---|---|
| **Acoustic Honesty (`~22 cm³` vs `150 cm³` spec)** | **Thin / laptop-class timbre (`f3 ≈ 260–310 Hz`)** — `PUI Audio AS03604MR-N50-R` sealed in `~22 cm³` with **no passive radiator** is **`~85%` below** our `150 cm³` warm desktop Foley target | **`02` Wedge:** `~112 cm³` (`Dayton DMA45-4` + `DMA58-PR`, `f6 ≈ 86–95 Hz`); **`04` Pedestal:** `~62 → 105 cm³` (`3–5×` larger acoustic volume) |
| **Detachable `OwO Pad` (`ADR-0007`)** | **Surrendered** — 3 hot-swap MX keys are permanently built into the unified chassis (external `Wooting UwU Stealth` still plugs into left-rear Hub Port 1 USB-C via cable) | Both `02` Wedge and `04` Pedestal preserve full snap-on magnetic `OwO Pad` docking + standalone detached Pad mode |
| **Hinge Reaming & Dynamic FPC Risk** | **High** — `2× Southco ST-4A-8S-33` require `Ø4.00 ± 0.01 mm` H7/p6 bores (post-anodize masking or precision reaming) + `1.25 mm` lid knuckle wall needs steel D-flat insert; `R = 3.0 mm` FPC blocks zero-NRE `Molex Premo-Flex 15166` (requires custom 1-layer RA-Cu FPC `$45–$80` NRE) | **Zero** — non-folding static FPC (`<25–40 mm`), zero hinges, zero post-anodize reaming |
| **Manual Gift-Assembly Time** | **`~38–50 min / unit`** (hinge ream/press, thread RA-Cu FPC through `32 mm` clutch, `0.3 mm` `FH35C` & `2×` ZIFs, glass/OCA/AMOLED/Poron stack, sealed speaker bulkhead) | **`~14–18 min / unit`** (`02` Wedge) / **`~20–26 min / unit`** (`04` Pedestal) |
| **Estimated Landed Unified BOM (`qty 10–25`)** | **`~$158–$174 / unit`** (Unified mainboard + 3 MX keys `~$125` + `2× Southco ST-4A` `$16` + CNC lid/glass/Interposer/RA-Cu FPC `+$25` − saved standalone Pad CNC/`RP2040`/pogo) | **`~$172–$180`** (`02` Wedge + detachable `OwO Pad`) / **`~$178–$186`** (`04` Pedestal + `OwO Pad`) |
| **PCBWay Manufacturability Score** | **`5.6 / 10`** (Unified Remediated `31.5 mm`; unmodified `29.0 mm` was `3.5 / 10`, detachable was `2.1 / 10`) | **`8.8 / 10`** (`02` Cyberdeck Wedge) / **`8.2 / 10`** (`04` Slim Pedestal) |

**Verdict:** `R4` proves that a **genuinely buildable, collision-free, folding Space Black Mini 3-Key MacBook Pro** around the real `2.41"` `RM690B0` AMOLED (`66.3%` razor-bezel ratio) looks extraordinary on a real desk — both open at `110°` and folded flat shut at `31.5 mm`. Choose `R4` **only** if the emotional clamshell pocket-laptop silhouette outweighs surrendering detachable `OwO Pad`, accepting `~22 cm³` laptop-grade acoustics (`PUI Ø36 mm`, no PR), and absorbing `5.6 / 10` PCBWay hinge-reaming + custom RA-Cu FPC assembly overhead.
