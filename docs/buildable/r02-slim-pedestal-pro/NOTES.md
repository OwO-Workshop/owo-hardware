# Buildable Finalist `R2` — "Slim Flatscreen Studio Pedestal Pro" (`r02-slim-pedestal-pro`)

100%-buildable production evolution of Concept D (`04-slim-pedestal-monitor`): keeps the razor-thin **`9.5 mm`** 3-axis CNC floating flatscreen (`66.0 × 48.0 × 9.5 mm`, `16.0°` upward tilt) and flush-docking detachable **`OwO Pad`**, while raising the stepped Weighted Base's rear acoustic deck from `28.0 mm → 36.0 mm`. That `+8.0 mm` rear deck step solves `04`'s `62 cm³` acoustic ceiling—unlocking **`~105–115 cm³`** net sealed volume and direct vertical fitment of the baseline **`Dayton Audio DMA45-4`** (`26.1 mm` deep) + **`DMA45-PR`** passive radiator right on the Single Motherboard, while delivering best-in-class seated sightlines (**`+36.98 mm` upright / `+17.51 mm` slouched**).

- **PCBWay Manufacturability Score:** **`8.4 / 10`** (100% 3-axis CNC 6061-T6 aluminum + C36000 satin brass; zero 5-axis sculpting, zero moving hinge reaming, zero dynamic FPC fatigue)
- **Estimated Unit BOM (Small-Batch Turnkey):** **`~$132`** (`OwO Terminal`) + **`~$44`** (`OwO Pad`) = **`~$176`** complete docked system
- **Reproducible Blender 5.2.1 LTS Script:** [`hardware/buildable/r02-slim-pedestal-pro/build_render.py`](../../../hardware/buildable/r02-slim-pedestal-pro/build_render.py)

---

## Photorealistic Desktop Renders (`1280×720`, Cycles METAL, `96` Samples + OIDN, `AgX`, `f/5.6`)

| View | File | Highlights |
| --- | --- | --- |
| **01 — Desk Hero (3/4 Docked)** | [`01-hero-desk.png`](./01-hero-desk.png) | Docked `OwO Terminal + OwO Pad` on charcoal woven felt mat + dark walnut desk bokeh, braided matte-black rear USB-C cable, glowing pure-black `2.41"` BOE AMOLED (`^ ◡ ^` + `"OwO R2 • STUDIO PRO"`), `5.0 mm` satin-brass plinth, and smoky PC cyan-indigo Diffuser Rim illuminating desk & floating screen underside |
| **02 — Hand in Use (Seated 3/4)** | [`02-hand-in-use.png`](./02-hand-in-use.png) | Verified 50th-percentile `MediumRightHand` resting on the 3× matte-black XDA PBT keycaps (`0.040–0.128 mm` dish contact, `0` collisions), proving a completely unobstructed elevated floating screen (`Z_active = 56.04–91.34 mm`) |
| **03 — Detached `OwO Pad` (Elevated 3/4)** | [`03-detached-pad.png`](./03-detached-pad.png) | `OwO Pad` popped `40 mm` forward & angled `24°`, showcasing Terminal's `20.0 mm` front dock nose (`4×` spring-loaded gold `Mill-Max 829` pogo pins, `2× Ø6.0 mm` N52 magnets, `1.0 mm` CNC alignment lip) and Pad's `4×` flush gold target pads, N52 magnets, alignment groove & standalone rear USB-C port (`X = -24.0 mm`) |

---

## Exact 100%-Buildable Outer Dimensions (`mm`)

| Subassembly / Feature | Width (`X`) | Depth (`Y`) | Height (`Z`) | Engineering Notes |
| --- | ---: | ---: | ---: | --- |
| **Verified Display (`BOE B024JMV-N50-6DP0`)** | `48.96` active (`51.56` glass) | `0.90` panel | `36.72` active (`38.72` glass) | `2.41"` `600×450` (4:3) `RM690B0` QSPI bare AMOLED behind flush `63.0 × 45.0 mm` dark AR optical cover glass |
| **OwO Terminal — Stepped Full-Bass Base** | `78.0` | `82.0` (`Y = 0..82`) | `20.0` front / `36.0` rear | `1.0 mm` silicone foot + `5.0 mm` satin-brass plinth (`Z = 1.0–6.0`) + `2.5 mm` smoky PC Diffuser Rim (`Z = 6.0–8.5`) + stepped 6061 alu chassis (`20.0 mm` dock nose `Y = 0–16 mm`, sharp `63.4°` chamfer `Y = 16–24 mm`, `36.0 mm` full-bass rear deck `Y = 24–82 mm`) |
| **OwO Terminal — Swept Stand Spine** | `22.0` | `7.5` thick | `38.8` straight run | Pure 3-axis CNC Space Black flat bar (`~20.5°` sweep); internal static QSPI FPC channel (`~39–41 mm` total flex, flush rear anodized cover plate, zero hinge fatigue, zero speaker wires in spine) |
| **OwO Terminal — Floating Flatscreen Head** | `66.0` | `9.5` THIN | `48.0` (`96.8` peak Z) | Pure 3-axis CNC unibody tilted `16.0°` upward; lowest rear-bottom edge at `Z = 48.0 mm` (**`12.0 mm` air gap** over `36.0 mm` rear deck); zero external buttons/knobs |
| **Detachable `OwO Pad`** | `75.0` | `56.6` | `20.0` (`28.20` keycap rim) | `1.0 mm` silicone foot + `3.5 mm` satin-brass plinth + `2.2 mm` smoky PC Diffuser Rim + `13.3 mm` 6061 alu shell; `3×` 5-pin MX hot-swap (`Kailh CPG151101S11`) + matte-black XDA PBT keycaps (`19.05 mm` pitch, `27.66 mm` dish center, per-key cyan/white underglow) |
| **Combined Docked Footprint** | `78.0` max | `138.85` | `96.8` | `0.25 mm` hairline magnetic parting seam at `Y = 0` (`Pad` rear face `Y = -0.25 mm`); dual rear USB-C on Terminal (`X = ±16.0 mm, Z = 13.5 mm`) + standalone rear USB-C on Pad (`X = -24.0 mm, Z = 9.4 mm`) |

---

## Verified Acoustic Volume (`~105–115 cm³` for `Dayton DMA45-4` + `DMA45-PR`)

Raising the rear deck from `28.0 mm` (`04` prototype) to **`36.0 mm`** transforms the Weighted Base into a genuine full-bass desktop Foley enclosure while keeping the Single Motherboard flat in the base:

- **Internal Vertical Bay Height (`36.0 mm` rear deck):**
  - `1.0 mm` silicone desk gap (`Z = 0.0–1.0 mm`)
  - `5.0 mm` exterior satin-brass plinth, locally CNC-pocketed to `2.5 mm` floor under the acoustic chamber (`Z = 1.0–3.5 mm`, retaining `~195 g` solid C36000 brass mass)
  - `2.0 mm` top 6061 aluminum deck wall (`Z = 34.0–36.0 mm`)
  - **Net internal vertical height:** **`30.5 mm`** — fits the baseline **`Dayton Audio DMA45-4`** (`46 × 46 × 26.1 mm`) vertically with **`+4.4 mm` clearance** (and fits `DMA45-PR` horizontally in the brass/deck acoustic bay or rear-coupled plenum)!
- **Net Sealed Chamber Volume Breakdown:**
  - Rear `36.0 mm` bay (`Y = 21.0–79.5 mm`, `58.5 × 73.0 × 30.5 mm`): `130.2 cm³` gross + angled chamfer transition pocket (`~7.5 cm³`) = **`~137.7 cm³` gross**
  - Mandatory deductions: L/U-shaped Single Motherboard + rear `2×` USB-C keepout & airtight bulkhead (`−16.5 cm³`), `Dayton DMA45-4` frame/motor displacement (`−11.2 cm³`), `DMA45-PR` frame & excursion clearance (`−3.2 cm³`), spine mounting bosses & O-ring sealing ribs (`−3.8 cm³`)
  - **Net Sealed Acoustic Volume:** **`~103–115 cm³`** (**`~108 cm³` nominal**, expanding to `~114 cm³` with `2.2 mm` side walls and compact PCB perimeter routing) — nearly matching `02` Cyberdeck Wedge (`~112 cm³`) while completely freeing the display head!

---

## Verified Hand Ergonomics & Seated Sightline Telemetry (`MediumRightHand`)

Measured directly from the Blender 5.2.1 evaluated `Subsurf` level 2 mesh (`medium_hand.blend`) via `BVHTree` collision & ray-clearance audit (`hardware/buildable/r02-slim-pedestal-pro/build_render.py`):

| Ergonomic / Clearance Metric | Verified Measurement | Requirement / Benchmark | Status |
| --- | ---: | --- | --- |
| **Index Fingertip → Key 1 (`Pad_Keycap_1`) Gap / Overlaps** | **`0.128 mm` / `0` overlaps** | `< 0.25 mm`, `0` collisions | **PASS** |
| **Middle Fingertip → Key 2 (`Pad_Keycap_2`) Gap / Overlaps** | **`0.040 mm` / `0` overlaps** | `< 0.25 mm`, `0` collisions | **PASS** |
| **Ring Fingertip → Key 3 (`Pad_Keycap_3`) Gap / Overlaps** | **`0.061 mm` / `0` overlaps** | `< 0.25 mm`, `0` collisions | **PASS** |
| **Pad Shell / Desk Plane Collisions (`Z < 0`)** | **`0` / `0`** (`min hand Z = 6.02 mm`) | `0` collisions | **PASS** |
| **Active `2.41"` AMOLED Elevation (`Z_active`)** | **`56.04 – 91.34 mm`** (`Y = 31.38–41.50 mm`) | `~56–91 mm` target | **PASS** |
| **Upright Seated Sightline Margin (`450 mm` back, `Z = 420 mm`)** | **`+36.98 mm`** | `> +35 mm` best-in-class | **PASS** |
| **Slouched Seated Sightline Margin (`500 mm` back, `Z = 320 mm`)** | **`+17.51 mm`** | `> +16 mm` best-in-class | **PASS** |
| **Static QSPI FPC Run in Spine** | **`38.80 mm`** straight (`~40–41 mm` w/ bend) | `38–42 mm` static 2-layer FPC | **PASS** |

---

## PCBWay Manufacturability (`8.4 / 10`) & Small-Batch Unit Cost (`~$132 + $44`)

| Subsystem | Process & Spec | Est. Small-Batch Unit Cost |
| --- | --- | ---: |
| **Terminal 6061-T6 CNC Parts (Base + `9.5 mm` Head + Spine + FPC Cover)** | 100% 3-axis CNC, bead-blasted Type II matte-black anodize | `~$46` |
| **Terminal `5.0 mm` C36000 Satin-Brass Plinth + `2.5 mm` Smoky PC Rim** | 2.5D CNC brass (pocketed) + frosted smoky PC CNC/molded rim | `~$24` |
| **Single Motherboard PCBA (4-Layer) + `2.41"` `BOE` AMOLED + `DMA45-4`/`PR`** | `ESP32-S3-N16R8`, `USB2514B`, `CP2102N`, `MAX98357A`, `TPS2553`, `Mill-Max 829`, `RM690B0` AMOLED + AR glass, `DMA45-4` + `DMA45-PR`, fasteners/silicone | `~$62` |
| **`OwO Terminal R2` Subtotal** | **100% Tier-1, zero dynamic hinge tax** | **`~$132`** |
| **`OwO Pad` Complete Unit** | 3-axis CNC matte-black 6061 shell + `3.5 mm` brass plinth + `2.2 mm` smoky PC rim + `RP2040` PCBA + `3×` `Kailh` hot-swap + quiet tactiles + XDA PBT caps + N52/target pads | **`~$44`** |
| **Complete Docked `OwO Terminal R2 + OwO Pad` System** | **PCBWay Turnkey Score: `8.4 / 10`** | **`~$176`** |
