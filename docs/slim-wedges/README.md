# Speakerless Slim Wedges (`S1`–`S4`) — Compact Evolution of `ADR-0009`

> **🏆 Locked Winner (`ADR-0010`, `#21`):** **[`S1` Pure `02` Slim Cyberdeck Wedge + `2×1` Smooth-Top `OwO Pad`](./s01-pure-02-slim/)** (`78.0 × 58.0 × 47.0 mm` Terminal + `78.0 × 40.0 × 20.0 mm` Pad = **`78.0 × 98.0 × 47.0 mm`** docked · `−52.3%` solid / `−61.0%` cavity · **coplanar `Z = 4.5–6.7 mm` RGB light bar (`0.00 mm` step)** · `$103.67` Terminal / `$44.00` Pad @ qty 10–25 · `9.5 / 10` PCBWay 3-axis CNC · `~6–8 min/unit` zero-solder · [`S1 NOTES.md`](./s01-pure-02-slim/NOTES.md) · [Final 5-Stage Blowout (`s01-final`)](../blowout/s01-final/ASSEMBLY.md) · [`ADR-0010`](../adr/0010-speakerless-s1-pure-02-slim-wedge.md)).

![1:1 Bulk Comparison Lineup — 1:1 Real LEGO Part 3039 + Part 2412b, ADR-0009 Speaker Wedge, and Speakerless Slim Wedges S1–S4](./comparison/01-bulk-comparison-lineup.png)

> **Why Speakerless Slim Wedges?** Removing the `Dayton Audio DMA45-4` driver, `DMA58-PR` passive radiator, `MAX98357A` I2S amp, airtight internal isolation bulkhead, and `~160 cm³` sealed acoustic chamber slashes OwO Terminal height by **`−21` to `−33 mm`** (`−27.6%` to `−43.4%`), cuts true solid wedge volume by **`−32.6%` to `−59.5%`** (and up to **`−72.9%` upper bulk**), trims small-batch unit BOM by **`~$23–$33/unit`** (hitting **`~$95–$99`** even at qty 10–25!), drops zero-solder assembly time to **`~6–8 min/unit`**, and pushes PCBWay 3-axis CNC manufacturability up to **`9.5–9.6 / 10`**.

---

## Mandatory Coplanar RGB Light-Bar Rule (`ADR-0006` & `docs/SPEC.md` Locked)

Every production revision going forward — whether acoustic (`ADR-0009`) or speakerless slim (`S1`–`S4`) — enforces one unified exterior plinth datum from the desk (`Z = 0.0 mm`) across **BOTH `OwO Terminal` and `OwO Pad`**:

| Plinth Layer | Locked Z-Band | Thickness | Engineering Rule |
|---|---:|---:|---|
| **Recessed Silicone Desk Foot** | `Z = 0.0–1.0 mm` | `1.0 mm` | Flush matte-black silicone pad hiding bottom Torx fasteners on both halves |
| **Exterior Satin-Brass Skirt (`Weighted Base`)** | `Z = 1.0–4.5 mm` | `3.5 mm` | Identical `3.5 mm` visible `C36000` brass skirt on both halves — **any extra Terminal ballast sits strictly inside the milled internal base pocket** (`> Z = 4.5 mm`), never raising the exterior seam |
| **Smoky Polycarbonate `Diffuser Rim`** | **`Z = 4.5–6.7 mm`** | **`2.2 mm`** | **Strictly coplanar at `Z = 4.5–6.7 mm` on BOTH `OwO Terminal` and `OwO Pad`** (`0.6 mm` inset reveal) so the magnetically docked pair forms **one continuous, unbroken laser-level LED light bar**! |

*(Note: Individual `S1`–`S4` exploration renders below reflect their initial prototype stacks — `4.0/3.5 mm` brass on `S1`–`S3` and `3.5/2.5 mm` on `S4` — and prompted locking this mandatory coplanar `Z = 4.5–6.7 mm` rule in [`docs/adr/0006-addressable-rgb-underglow.md`](../adr/0006-addressable-rgb-underglow.md) and [`docs/SPEC.md`](../SPEC.md) before Fusion 360 production CAD.)*

---

## Side-by-Side Engineering Matrix (`ADR-0009` vs. `S1`–`S4`)

All four speakerless slim wedges retain the verified **`2.41"` `BOE B024JMV-N50-6DP0` (`RM690B0`) 600×450 QSPI AMOLED**, **`ESP32-S3-WROOM-1-N16R8`**, **`USB2514B` 4-port USB hub**, **`CP2102N` unbrickable auto-reset**, **front 4-pin Magnetic Pogo Dock**, **rear Hub Port 1 USB-C (`Wooting UwU Stealth` compatible)**, and **zero external buttons**.

| Variant | Terminal / Docked (`W×D×H mm`) | Terminal Solid Vol. vs `ADR-0009` | Terminal BOM (`Qty 10–25` / `Qty 100`) | PCBWay CNC Score | Seated Sightline *(Upright / Slouched, Active Bot. & Ctr.)* | `OwO Pad` Height & Switch Note | Coplanar `Z = 4.5–6.7 mm` RGB Light-Bar Note |
|---|---|---|---|---:|---|---|---|
| **`ADR-0009` Speaker** *(Ref)* | `80×80×76` / `80×120×76` (`45°`) | `360.96 cm³` *(Baseline `0%`)* | `$128.24` / `~$96.10` | `9.2 / 10` | **`+18.6 / +2.0 mm`** ✅ *(100% clear parked)* | `20.0 mm` (`28.2` XDA) · **Native 5-pin MX** | Production CAD moves Terminal brass step internal → **`Z = 4.5–6.7 mm`** coplanar bar |
| **[`S1` Pure `02` Slim](#s1--pure-02-slim-cyberdeck-wedge)** | `78×58×47` / **`78×98×47`** (`35°`, `6×` ribs) | `172.02 cm³` (**`−52.3%`** solid / `−56.3%` bbox) | **`~$104`** / **`~$80`** | **`9.5 / 10`** | `−15.8 / −27.7 mm` bot. *(eyes clear upright; 100% clear unparked/detached)* | `20.0 mm` (`28.2` XDA) · **Native 5-pin MX** (`78 mm` match) | Production CAD standardizes `3.5 mm` brass skirt + **`Z = 4.5–6.7 mm`** coplanar bar |
| **[`S2` Subtle Chin Slim](#s2--subtle-10-mm-sightline-chin-slim-wedge)** | `78×58×55` / **`78×98×55`** (`35°` + `+10` chin, `7×` ribs) | `187.26 cm³` (**`−48.1%`** mesh / `−48.8%` bbox) | **`~$105`** / **`~$78`** | **`9.4 / 10`** | **`−2.8 / −16.3 mm`** bot. · **`+16.9 mm`** upright ctr. *(93% upright visible — best slim sightline!)* | `20.0 mm` (`28.2` XDA) · **Native 5-pin MX** (`78 mm` match) | Production CAD standardizes `3.5 mm` brass skirt + **`Z = 4.5–6.7 mm`** coplanar bar |
| **[`S3` Ultra-Compact `33°`](#s3--ultra-compact-razor-33-smooth-top-lego-wedge)** | `80×52×43` / **`80×92×43`** (`33°` razor prism) | `146.30 cm³` (**`−59.5%`** solid / `−63.2%` bbox / **`−72.9%` upper**) | **`~$95`** / **`~$73`** *(under `$100` small-batch!)* | **`9.6 / 10`** | `−18.6 / −30.1 mm` bot. · `+1.7 mm` upright ctr. *(ideal for taps / detached Pad)* | `20.0 mm` (`28.2` XDA) · **Native 5-pin MX** (`80 mm` `ADR-0009` Pad) | Production CAD standardizes `3.5 mm` brass skirt + **`Z = 4.5–6.7 mm`** coplanar bar |
| **[`S4` Exact `5×` `3039+2412b`](#s4--exact-500-lego-part-3039--part-2412b-slim-wedge)** | `80×80×48` / **`80×120×48`** (`45°`, `8 mm` toe) | `243.20 cm³` (**`−32.6%`** Term. / `−30.7%` pair) | **`~$99`** / **`~$76`** *(under `$100` small-batch!)* | **`9.6 / 10`** | `−10.7 / −23.7 mm` bot. · **`+10.2 mm`** upright ctr. *(OwO face cleanly clear upright)* | **`16.0 mm`** (`22.2` LP/DSA) · **Choc / Gateron LP** *(optional `19.5 mm` Pad for 5-pin MX)* | Production CAD locks `3.5 mm` skirt + **`Z = 4.5–6.7 mm`** coplanar bar *(leaves `1.3 mm` alu front toe lip up to `Z = 8.0`!)* |

---

## 1:1 Bulk Comparison Lineup Script

Generated in Blender 5.2.1 LTS (`Cycles METAL` GPU, `80` spp + OpenImageDenoise, `AgX - Punchy`, `1600×900`) lining up all 6 units left → right on one charcoal wool-felt desk mat (`Y_front = −40.0 mm`, `24.0 mm` spacing, `Z = 0.0 mm`):
- Lineup generator script: [`hardware/slim-wedges/render_slim_lineup.py`](../../hardware/slim-wedges/render_slim_lineup.py)
- Render output: [`comparison/01-bulk-comparison-lineup.png`](./comparison/01-bulk-comparison-lineup.png)

---

## Per-Variant Galleries & Engineering Audits

### `S1` — Pure `02` Slim Cyberdeck Wedge *(🏆 Locked `ADR-0010` Winner)*

**Envelope:** `78.0 × 58.0 × 47.0 mm` Terminal + `78.0 × 40.0 × 20.0 mm` `OwO Pad` = **`78.0 × 98.0 × 47.0 mm`** (`−52.3%` solid volume vs. `ADR-0009`) · **`35.0°`** ramp · **`6×` CNC flank ribs** · **Coplanar `Z = 4.5–6.7 mm` RGB (`0.00 mm` step)** · **`$103.67` small-batch BOM** · **`9.5 / 10` PCBWay CNC** · Native 5-pin MX `OwO Pad` · [5-Stage Final Blowout (`s01-final`)](../blowout/s01-final/ASSEMBLY.md).

- Detailed Engineering Audit: [`s01-pure-02-slim/NOTES.md`](./s01-pure-02-slim/NOTES.md)
- Blender CAD & Render Script: [`hardware/slim-wedges/s01-pure-02-slim/build_render.py`](../../hardware/slim-wedges/s01-pure-02-slim/build_render.py)

| Hero w/ 1:1 LEGO `3039 + 3069` | Hand-in-Use (ANSUR II) | `135 mm` Side Profile (`0.00 mm` RGB Step) |
|---|---|---|
| ![S1 Hero w/ 1:1 LEGO](./s01-pure-02-slim/01-hero-with-lego.png) | ![S1 Hand in Use](./s01-pure-02-slim/02-hand-in-use.png) | ![S1 Side Profile vs LEGO](./s01-pure-02-slim/03-side-with-lego.png) |

---

### `S2` — Subtle `+10 mm` Sightline-Chin Slim Wedge

**Envelope:** `78.0 × 58.0 × 55.0 mm` Terminal + `78.0 × 40.0 × 20.0 mm` `OwO Pad` = **`78.0 × 98.0 × 55.0 mm`** (`−48.1%` mesh volume vs. `ADR-0009`) · **`35.0°` + `+10 mm` chamfered sightline chin** · **`7×` CNC flank ribs** · **Best slim parked-hand sightline (`93.0%` upright visible, `+16.9 mm` center)** · **`~$105` small-batch BOM** · **`9.4 / 10` PCBWay CNC** · Native 5-pin MX `OwO Pad`.

- Detailed Engineering Audit: [`s02-subtle-chin-slim/NOTES.md`](./s02-subtle-chin-slim/NOTES.md)
- Blender CAD & Render Script: [`hardware/slim-wedges/s02-subtle-chin-slim/build_render.py`](../../hardware/slim-wedges/s02-subtle-chin-slim/build_render.py)

| Hero w/ 1:1 LEGO `3298 + 3069` | Hand-in-Use (ANSUR II) | `135 mm` Side Profile vs. 1:1 LEGO |
|---|---|---|
| ![S2 Hero w/ 1:1 LEGO](./s02-subtle-chin-slim/01-hero-with-lego.png) | ![S2 Hand in Use](./s02-subtle-chin-slim/02-hand-in-use.png) | ![S2 Side Profile vs LEGO](./s02-subtle-chin-slim/03-side-with-lego.png) |

---

### `S3` — Ultra-Compact Razor `33°` Smooth-Top LEGO Wedge

**Envelope:** `80.0 × 52.0 × 43.0 mm` Terminal + `80.0 × 40.0 × 20.0 mm` `OwO Pad` = **`80.0 × 92.0 × 43.0 mm`** (**`−59.5%`** solid volume / **`−72.9%`** upper bulk vs. `ADR-0009`) · Pure **`33.0°`** LEGO `Part 3298` slope · Flat monolithic flanks · **Lowest BOM (`~$95` small-batch / `~$73` @ qty 100)** · **`9.6 / 10` PCBWay CNC** · Native 5-pin MX `OwO Pad` (100% `ADR-0009` Pad compatible).

- Detailed Engineering Audit: [`s03-ultra-compact-33/NOTES.md`](./s03-ultra-compact-33/NOTES.md)
- Blender CAD & Render Script: [`hardware/slim-wedges/s03-ultra-compact-33/build_render.py`](../../hardware/slim-wedges/s03-ultra-compact-33/build_render.py)

| Hero w/ 1:1 LEGO `3298 + 3069` | Hand-in-Use (ANSUR II) | `135 mm` Side Profile vs. 1:1 LEGO |
|---|---|---|
| ![S3 Hero w/ 1:1 LEGO](./s03-ultra-compact-33/01-hero-with-lego.png) | ![S3 Hand in Use](./s03-ultra-compact-33/02-hand-in-use.png) | ![S3 Side Profile vs LEGO](./s03-ultra-compact-33/03-side-with-lego.png) |

---

### `S4` — Exact `5.00×` LEGO `Part 3039 + Part 2412b` Slim Wedge

**Envelope:** `80.0 × 80.0 × 48.0 mm` Terminal + `80.0 × 40.0 × 16.0 mm` `OwO Pad` = **`80.0 × 120.0 × 48.0 mm`** (**Exact `5.000×` user-screenshot `Part 3039 + Part 2412b`**, `−32.6%` Terminal solid volume vs. `ADR-0009`) · **`45.0°`** slope + `8.0 mm` toe + `40.0 mm` smooth plateau · **`~$99` small-batch BOM** · **`9.6 / 10` PCBWay CNC** · `16.0 mm` low-profile hot-swap `OwO Pad` (`Kailh Choc` / `Gateron LP`, with optional `19.5–20.0 mm` 5-pin MX Pad compatibility).

- Detailed Engineering Audit: [`s04-exact-lego-3039-2412/NOTES.md`](./s04-exact-lego-3039-2412/NOTES.md)
- Blender CAD & Render Script: [`hardware/slim-wedges/s04-exact-lego-3039-2412/build_render.py`](../../hardware/slim-wedges/s04-exact-lego-3039-2412/build_render.py)

| Hero w/ 1:1 LEGO `3039 + 2412b` | Hand-in-Use (ANSUR II) | `135 mm` Side Profile vs. 1:1 LEGO |
|---|---|---|
| ![S4 Hero w/ 1:1 LEGO](./s04-exact-lego-3039-2412/01-hero-with-lego.png) | ![S4 Hand in Use](./s04-exact-lego-3039-2412/02-hand-in-use.png) | ![S4 Side Profile vs LEGO](./s04-exact-lego-3039-2412/03-side-with-lego.png) |
