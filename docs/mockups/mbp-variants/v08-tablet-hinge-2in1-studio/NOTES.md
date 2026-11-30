# Mini 3-Key MacBook Pro — Variation `v08`: Elevated Twin-Barrel Hinge Studio (3.2" 4:3 Pro)

> **Folder:** `docs/mockups/mbp-variants/v08-tablet-hinge-2in1-studio/`  
> **Generator:** [`hardware/mockups/mbp-variants/v08-tablet-hinge-2in1-studio/build_mockup.py`](../../../../hardware/mockups/mbp-variants/v08-tablet-hinge-2in1-studio/build_mockup.py)  
> **Renderer:** Blender 5.2.1 LTS · Cycles (`METAL` GPU) · 56 samples + denoising · `AgX - Medium High Contrast` · `1280×720` PNG

## Design Summary

Variation `v08` turns the Mini 3-Key MacBook Pro concept into a **true folding studio clamshell** combining a commanding **`3.2" 4:3` display (`65.0 × 48.8 mm`, +76.4% active area vs. 2.41")** with **2× CNC Space Black + brushed satin-brass twin-barrel C-gooseneck offset hinge arms** at the rear corners:

- **Open (`112°` / `22°` recline):** Lifts the razor-thin `84.0 × 58.0 × 7.0 mm` display lid **`+12.1 mm` nominally above the rear deck** (`+13.4 mm` front edge / `+10.8 mm` rear edge), eliminating knuckle occlusion in relaxed typing postures while exposing the dual micro-drilled top-firing speaker grilles through a clean floating air gap.
- **Folded Closed (`0°`):** The exact same rigid `13.21 mm` twin-barrel gooseneck arms pivot downward (`92° → 58°`) so the lid closes **flat and flush** over the proud standard `28.2 mm` MX XDA keycaps (`+1.0 mm` air gap above keycap tops), leaving a subtle architectural side reveal of the 3 matte-black keycaps tucked above the continuous satin-brass Weighted Base and smoky cyan-to-violet RGB Diffuser Rim.
- **Modular Core Preserved:** Retains the magnetic detachable **OwO Pad** (front `28.0 mm` deck, 3× MX hot-swap XDA keys, rear pogo targets + standalone USB-C) docked seamlessly to the **OwO Terminal** rear unibody (`30.0 mm` deep, Single Motherboard, 2× rear USB-C ports, top + rear acoustic apertures).

---

## Exact Dimensions & Geometry

| Metric | Value | Notes |
|---|---|---|
| **Shared Unibody Footprint (Docked)** | **`84.0 × 58.0 mm`** | `OwO Pad` front `84.0 × 28.0 mm` + `OwO Terminal` rear `84.0 × 30.0 mm` |
| **Base Deck Height** | **`20.0 mm` front / `24.0 mm` rear** | `1.0 mm` silicone feet + `3.5 mm` satin-brass plinth + `2.3 mm` RGB Diffuser Rim + CNC 6061 top shell (smooth S-ramp `Y = 2.5..11.5 mm`) |
| **MX XDA Keycaps (3×, `19.05 mm` pitch)** | **`Z = 28.20 mm` rim / `27.66 mm` dish** | Standard full-height proud MX switches & XDA PBT caps in `59.4 × 20.2 × 1.5 mm` recessed well |
| **Display Lid Dimensions** | **`84.0 × 58.0 × 7.0 mm`** | Razor-thin CNC Space Black aluminum unibody + `80.6 × 54.6 mm` flush obsidian cover glass (`1.7 mm` outer rim) |
| **Active Display Area (`3.2" 4:3`)** | **`65.0 × 48.8 mm` (`3,172.0 mm²`)** | **`+76.4%`** area vs. `2.41"` `RM690B0` (`48.96 × 36.72 mm` = `1,797.8 mm²`); `4.6 mm` top/bottom & `9.5 mm` side bezels |
| **Screen-to-Lid Area Ratio** | **`65.1%`** | Up from `44.4%` on baseline `05-mini-macbook-pro` (`75 × 54 mm` lid) |
| **Open Envelope (`112°`)** | **`84.0 W × 71.1 D × 91.2 H mm`** | Lid bottom-front `Z = 37.4 mm` (`+13.4 mm` over `24 mm` deck), bottom-rear `Z = 34.8 mm` (`+10.8 mm` clear air gap); active screen `Z = 41.7..86.9 mm` |
| **Folded Closed Envelope (`0°`)** | **`84.0 W × 62.6 D × 36.2 H mm`** | Main chassis `84.0 × 58.0 × 36.2 mm` (`+4.6 mm` rear twin-barrel gooseneck spine); `1.0 mm` clearance above `28.2 mm` keycaps |
| **Hand Scale Verification (`MediumRightHand`)** | **`dZ = +0.08..+0.14 mm`**, **`0` collisions** | Index `+0.140 mm`, Middle `+0.083 mm`, Ring `+0.089 mm` above `27.66 mm` dishes; `0` Pad/desk collisions; full `3.2"` screen completely clear of knuckles |

---

## Honest 3.2" 4:3 Display Sourcing Note

While the `3.2" 4:3` (`65.0 × 48.8 mm`) active area delivers a dramatic `+76.4%` visual upgrade while keeping our signature `4:3` terminal geometry, **a true pure-black `3.2" 4:3` QSPI AMOLED panel is NOT a standard off-the-shelf Tier-1 commodity SKU** (unlike the `2.41"` `600×450` `RM690B0` QSPI AMOLED specified in `docs/SPEC.md`). Realistic paths to build `v08` include:

1. **Off-the-shelf `3.2"` `4:3` IPS TFT-LCD (`640×480` VGA or `320×240` QVGA):** Widely sourceable 3+ years out from industrial LCD vendors (~$14–$24 unit cost) and drivable from `ESP32-S3` via 16-bit RGB parallel or SPI/MCU interface. Tradeoff: requires a `~1.5 mm` LED backlight stack (still fits cleanly inside the `7.0 mm` lid) and lacks infinite `#000000` OLED contrast (mitigated with optically bonded dark-tinted AR cover glass).
2. **Nearest off-the-shelf true AMOLED alternative (`3.5"`–`3.7"` handheld OLED):** Requires stepping up the host SoC to **`ESP32-P4` (native 2-lane MIPI-DSI)** or adding an `SSD2828` RGB-to-MIPI bridge, and nudging the lid to `~90 × 64 mm`.
3. **Fallback drop-in (`2.41"` `RM690B0` AMOLED):** Drop-in compatible with the exact same `v08` twin-barrel gooseneck chassis and `ESP32-S3` QSPI motherboard, though screen-to-lid drops from `65.1%` to `36.9%` unless the lid shrinks to `75 × 52 mm`.

---

## Acoustic Chamber Budget (`cm³`)

- **Terminal Rear Cavity (`84.0 × 30.0 × 24.0 mm` outer):** Subtracting `2.0 mm` CNC sidewalls, `1.0 mm` feet, `3.5 mm` satin-brass Weighted Base, `2.3 mm` RGB Diffuser Rim, and `2.0 mm` top deck leaves `~78 × 24 × 15.2 mm ≈ 28.5 cm³` gross interior volume.
- **Usable Sealed Acoustic Volume:** Accounting for the Single Motherboard (`~6.5 cm³` with `USB2514B`, `ESP32-S3-WROOM-1-N16R8`, `CP2102N`, `MAX98357A`, and dual USB-C jacks) plus the two corner hinge bays (`~3.5 cm³`), the sealed acoustic chamber nets **`~16–18 cm³`**.
- **Driver & Tradeoff:** Accommodates a high-excursion **`28–30 mm` round** or **`36 × 20 mm` racetrack micro-woofer** paired with a matching rear passive radiator venting through the 6 rear CNC slots and dual top-firing micro-drilled grilles. Compared to the deeper `62 mm` non-folding base in `05-mini-macbook-pro` (`~35–42 cm³`), `v08` trades roughly half an octave of low-end bass extension (`f0 ~ 240–280 Hz` vs. `~170 Hz`) in exchange for a compact, flush `58 mm` folding footprint.

---

## Elevated Twin-Barrel Hinge Mechanism & Dynamic FPC Routing Tradeoffs

### Kinematics (Exact 2-Pivot Rigid Linkage)
- **Lower Barrel (Pivot A):** `Ø 6.8 mm` brushed satin-brass torque barrel mounted in recessed rear corner bays (`X = ±35.2 mm`, `Y = 24.5 mm`, `Z = 21.5 mm`).
- **Gooseneck Arm:** `2×` rigid CNC Space Black 6061 aluminum C-gooseneck links (`13.21 mm` pivot-to-pivot, `3.2 mm` aft bow, `5.3 × 3.6 mm` chamfered cross-section with satin-brass outer spine inlay).
- **Upper Barrel (Pivot B):** `Ø 6.2 mm` brushed satin-brass torque barrel clamped by twin CNC ears on the lid's bottom spine (`u = -1.5 mm`, centered in the `7.0 mm` lid thickness — keeping the front cover glass 100% uninterrupted).
- **Motion:** Both poses share identical rigid geometry: `θ_arm = 58°` / `α_lid = 180°` (closed flat, `Z_glass = 29.2 mm`) sweeps smoothly to `θ_arm = 92°` / `α_lid = 68°` (open `112°`, `Z_lid_bottom = 34.8..37.4 mm`).

### Engineering Tradeoffs
- **Dynamic Display Interconnect (FPC vs. Micro-Coax):** Unlike fixed-angle concepts (`05-mini-macbook-pro`, zero moving flex), a folding dual-pivot hinge requires flexing across **two** `34°–146°` rotary joints:
  - *Option A (Preferred for QSPI/RGB):* Custom 2-layer **Rolled-Annealed (RA) Copper Polyimide FPC** (`0.11 mm` thick, coverlay-only bend zones, `≥4 mm` bend radius, service loops inside the left gooseneck conduit channel) rated for `~20k–50k` fold cycles.
  - *Option B (High-EMI / MIPI-DSI):* Ultra-fine **40 AWG micro-coaxial harness** routed through a hollow `Ø 2.4 mm` bore in the left brass barrels (`100k+` cycles, superior EMI shielding, higher BOM/assembly cost `+$8–$14`).
- **Torque Clutch Tuning & Balance:** Dual friction hinges must hold the elevated `~55–65 g` CNC lid rock-steady at `112°` without wobble when tapping the keys, while remaining smooth to open. The satin-brass Weighted Base (`~150–180 g` combined across Terminal + Pad) keeps the center of mass well forward of Pivot A (`Y = 24.5 mm`), preventing tip-back even at `112°` open.
- **CNC Complexity:** Requires 5-axis or multi-setup 3-axis machining for the twin rear corner bays, two curved C-gooseneck arms, and twin lid knuckle ears (`+$18–$28` small-batch CNC delta vs. a single-piece fixed stand).

---

## Render Verification

1. **[`01-open-docked.png`](./01-open-docked.png)** — Hero 3/4 view open at `112°`: floating `+12 mm` `3.2" 4:3` pure-black OLED (`"OwO STUDIO • 3.2\" 4:3"`, OwO mascot, terminal readout), sculpted brushed-brass/Space-Black twin-barrel gooseneck arms, dual micro-drilled speaker grilles, 3 backlit MX XDA keys, satin-brass Weighted Base, and smoky cyan-to-violet RGB Diffuser Rim.
2. **[`02-folded-closed.png`](./02-folded-closed.png)** — Folded shut (`0°`) 3/4 view: Space Black lid closed flat over the 3-key deck (`36.2 mm` closed height), subtle debossed glossy `OwO` top emblem, gleaming brushed-brass rear twin-barrel gooseneck hinge, subtle side keycap reveal, and soft standby cyan/violet RGB glow.
3. **[`03-hand-scale.png`](./03-hand-scale.png)** — Elevated 3/4 ergonomic hand-scale view with `MediumRightHand` resting Index/Middle/Ring fingertips cleanly on all 3 MX XDA keys (`dZ = +0.08..+0.14 mm`, `0` collisions), demonstrating zero knuckle occlusion as the elevated `3.2" 4:3` display towers cleanly above the resting hand.
