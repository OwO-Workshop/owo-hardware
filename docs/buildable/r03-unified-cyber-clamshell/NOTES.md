# Buildable Finalist `R3` — Remediated Unified Cyberdeck Clamshell (`32.3 mm` Closed · Real `2.41"` AMOLED)

- **Feasibility Baseline:** [`docs/feasibility/v06-thinkpad-cyber-clamshell/FEASIBILITY.md`](../../feasibility/v06-thinkpad-cyber-clamshell/FEASIBILITY.md) (`#15` **PASS** remediated unified single-motherboard geometry)
- **Render Pipeline:** [`hardware/buildable/r03-unified-cyber-clamshell/build_render.py`](../../../hardware/buildable/r03-unified-cyber-clamshell/build_render.py) (Blender 5.2.1 LTS, Cycles `METAL` GPU, `96` samples + OpenImageDenoise, `AgX - Punchy`, realistic `f/5.6` DoF, `1280×720` PNG)
- **PCBWay / Engineering Verdict:** **`6.0 / 10`** *(Viable Niche Pocket Clamshell — trades detachable `OwO Pad` & desktop bass for unmatched `32.3 mm` flat-folding cyberdeck portability)*

---

## Photorealistic Desktop Product Renders

### 1. Hero Desk Shot — Open `110°` (`2.41"` `RM690B0` AMOLED + Twin Satin-Brass Hinge Pods + Braided Host USB-C)

![OwO R3 Remediated Unified Cyberdeck Clamshell — Hero Desk Shot Open 110°](./01-hero-desk.png)

### 2. Seated Ergonomic Perspective — `MediumRightHand` (`< 0.15 mm` Fingertip Fit, `0` Collisions)

![OwO R3 Remediated Unified Cyberdeck Clamshell — Adult Hand In Use](./02-hand-in-use.png)

### 3. Folded Flat Shut (`32.3 mm` Monolith — Standby Emerald-Cyan Diffuser Rim Halo)

![OwO R3 Remediated Unified Cyberdeck Clamshell — Folded Flat Closed 32.3 mm](./03-folded-closed.png)

---

## 1. Exact 100%-Buildable Physical Specifications (`#15` PASS Geometry)

Every millimeter rendered above matches the verified collision-free `#15` single-motherboard remediation — **no fictional `2.8"` AMOLED** and **no physically impossible `Y = 0` detachable Pad split**:

| Parameter | Exact Build Spec | Engineering Notes |
|---|---|---|
| **Closed Envelope (`W × D × H`)** | **`78.0 × 57.0 × 32.30 mm`** | `25.10 mm` unified unibody base + `0.20 mm` corner silicone lid bumpers + `7.00 mm` chamfered lid = **`32.30 mm`** exact (`+2.50 mm` over stock `v06` mockup to eliminate the `-1.40 mm` MX keycap-to-lid collision) |
| **Open Envelope (`110°`)** | **`78.0 × 74.4 × 77.0 mm`** | `Y ∈ [-26.5, +47.9] mm`, `Z ∈ [0.0, 77.0] mm`; `20°` ergonomic recline past vertical |
| **Unified Single-Unibody Base** | **`78.0 × 57.0 × 25.10 mm`** | Continuous 1-piece CNC 6061 matte-black anodized aluminum shell (`Z = 6.7 → 25.1 mm`, zero `Y = 0` split seam), `2.2 mm` smoky polycarbonate RGB Diffuser Rim (`Z = 4.5 → 6.7 mm`), heavy `3.5 mm` chamfered C360 satin-brass Weighted Base (`Z = 1.0 → 4.5 mm`), and `4×` recessed `1.0 mm` silicone feet |
| **Built-In 3-Key MX Deck** | `59.6 × 20.4 mm` recessed well (`19.05 mm` pitch) | `3×` 5-pin **`Kailh CPG151101S11`** hot-swap sockets wired directly to `ESP32-S3` on the single motherboard; blank stealth sculpted `7.40 mm` DSA/XDA PBT keycaps sit at **`Z_rim = 24.20 mm`** (`Z_dish = 23.85 mm`), recessed `0.90 mm` below the `25.10 mm` deck rim → **`+1.10 mm` safe air clearance** beneath the closed cover glass (`Z = 25.30 mm`) |
| **Signature Hinge Hardware** | **Twin `Ø9.8 mm` Satin-Brass Pods + `Ø9.0 mm` Center Clutch** | Turned C360 satin-brass corner pods (`12.2 mm` axial width each) house **`2× Southco ST-4A-8S-33`** (`0.16 N·m` combined torque, `+5.2 mm` axial margin); dark anodized `Ø9.0 mm` (`Ø7.4 mm` bore) hollow center clutch conceals a `20-pin` 1-layer RA-Cu dynamic FPC (`R = 3.5 mm` C-loop, `25k–100k+` cycles) |
| **Verified Active Display** | **`2.41"` BOE `B024JMV-N50-6DP0`** (`RM690B0` QSPI AMOLED) | Exact **`48.96 × 36.72 mm`** active area (`600×450`, 4:3, bare glass `51.56 × 38.72 × 0.90 mm`) mounted behind an edge-to-edge **`70.0 × 45.0 mm`** AR-coated glossy jet-black optical cover glass inside the `78.0 × 52.0 × 7.0 mm` chamfered CNC lid (`+0.35 mm` internal Z clearance above `FH12-20S` lid interposer) |
| **Rear I/O & Peripheral Compat** | **`2×` Rear `GCT USB4105` USB-C** (`X = ±20.0 mm`) | Host USB-C (`X = -20.0 mm`, braided matte-black cable) + **Hub Port 1 downstream USB-C (`X = +20.0 mm`)** preserving full backwards compatibility with an external **Wooting UwU Stealth** or any USB-C peripheral via `USB2514B` |

---

## 2. Honest Trade-Offs (Screen-to-Lid Ratio, Acoustics, Detachability)

### A. Real `2.41"` Screen-to-Lid Honesty (`44.3%` Active / `77.7%` Cover Glass)
- The earlier `v06` concept mockup drew a **`2.8"` 4:3 bare color AMOLED (`56.9 × 42.7 mm`, `59.9%` screen-to-lid)** — **which does not exist** as an off-the-shelf catalog part (`#12`/`#15`). The closest larger 4:3 AMOLED (`2.69"` `GDOJ0269C01`) is MIPI-DSI-only (breaking `ADR-0001` and adding `+$20–$35` for `ESP32-P4` + micro-coax) AND physically breaches the `52 mm` lid's rear hinge notch by `-2.45 mm`.
- **R3 locks the verified `2.41"` `BOE B024JMV-N50-6DP0` (`48.96 × 36.72 mm`, `17.98 cm²`)**:
  - **True Active-Area-to-Lid Ratio:** `17.98 / 40.56 cm²` = **`44.3%`** (vs. `59.9%` on the non-existent `2.8"` mockup).
  - **Active-to-Cover-Glass Ratio:** `17.98 / 31.50 cm²` = **`57.1%`**, leaving **`10.52 mm`** left/right and **`4.14 mm`** top/bottom glossy jet-black borders inside the `70.0 × 45.0 mm` AR cover glass (plus `4.0 mm` left/right and `1.5 mm` top CNC aluminum bezel).
  - **Why it still looks premium in real life:** Because `RM690B0` is a true self-emissive AMOLED (`#000000` unlit pixels), the jet-black UI canvas melts seamlessly into the laminated glossy jet-black optical glass — matching MacBook / Apple Watch visual craft without hiding the true `2.41"` pixel bounds.

### B. Acoustic Chamber Honesty (`~14–16 cm³` Micro-Racetrack vs. `150 cm³` Spec)
- **`Dayton DMA45-4` (`46 × 46 × 26.1 mm`) and `150 cm³` sealed bass are physically impossible** inside a `78 × 57 × 25.1 mm` unified clamshell base occupied by 3 full-height 5-pin MX hot-swap switches, `ESP32-S3`, `USB2514B`, `CP2102N`, dual USB-C ports, and the `3.5 mm` brass base.
- Reclaiming the eliminated `Y = 0` split frees a dedicated sealed right-rear acoustic bay of **`~14–16 cm³` net volume**, fitting a **`28 × 14 × 7.5 mm` high-excursion neodymium racetrack micro-speaker** (`MAX98357A` I2S) coupled to a **`22 × 10 mm` mini passive radiator**, venting through the dual 5-slot CNC side flank vents and 5 rear bass slots.
- **Honest sound profile:** Crisp, clear **MacBook / Switch-class Foley** (`f3 ≈ 260–320 Hz`) — great for tactile UI clicks, chimes, and companion chirps, but **~10× smaller** than `SPEC.md`'s `150 cm³` desktop bass target (zero warm `100–180 Hz` body).

### C. Unified Motherboard vs. Detachable `OwO Pad` (`ADR-0007`)
- **`R3` intentionally sacrifices the snap-off `OwO Pad`** because a `26.5 + 30.5 mm` split inside `57 mm` depth failed 4 independent hard 3D CAD collisions in `#15`.
- **Compensation:** All 3 hot-swap MX switches remain directly built into the unibody deck, AND the rear **Hub Port 1 USB-C** remains fully active (`TPS2553` + `USBLC6-2SC6`) so any user can still plug in a **Wooting UwU Stealth** or standalone keypad whenever desired.

---

## 3. PCBWay Manufacturability (`6.0 / 10`) & Unified BOM Estimate (`~$155–$175`)

| Cost / Manufacturing Category (Qty 10–25 Gift Run) | Unified `R3` Estimate | Savings vs. Detachable Clamshell | Notes |
|---|---:|---:|---|
| **CNC Metal Parts (`6` parts, PCBWay 3-axis + lathe)** | `$68 – $78` | **Saves `~$18–$22`** *(eliminates split Pad alu shell, split brass base, magnet bores & pogo pocket ops)* | Unibody alu base, chamfered alu lid, `3.5 mm` brass Weighted Base, `2×` turned `Ø9.8 mm` brass pods (H7 reamed for `Southco ST-4A`), `Ø9.0 mm` hollow clutch |
| **PCBA (`2` rigid PCBs + `1` dynamic RA-Cu FPC)** | `$36 – $42` | **Saves `~$14–$18`** *(eliminates entire `OwO Pad` PCB, `RP2040`, `GD25Q16E`, `TPS2116`, `TS3USB221A`, 3rd USB-C & `Mill-Max 829/399` pogo + N52 magnets)* | Single `72 × 51 mm` 4L ENIG motherboard (`ESP32-S3`, `USB2514B`, `CP2102N`, `MAX98357A`, `TPS562201`, `LM27762`, `6× SK6812MINI-E`, `3× Kailh` sockets) + `44 × 10 mm` Lid Interposer + `20-pin` 1L RA-Cu dynamic FPC |
| **Display + Optical Cover Glass (`2.41"` `RM690B0`)** | `$22 – $26` | `$0` *(avoids `+$20–$35` MIPI `ESP32-P4`/coax trap)* | `BOE B024JMV-N50-6DP0` + custom silkscreened `70 × 45 × 0.6 mm` AR black cover glass |
| **Hinges, Acoustics, Diffuser & MX Switches** | `$29 – $29` | `$0` | `2× Southco ST-4A-8S-33` (`~$12`), `28 × 14 mm` racetrack driver + PR, frosted smoky PC Diffuser Rim, `3×` quiet tactile MX switches + blank PBT DSA caps, silicone feet/bumpers |
| **TOTAL UNIT BUILD COST (Qty 10–25)** | **`~$155 – $175`** | **`~$32 – $40` cheaper & actually buildable!** | Higher than non-folding `02` Wedge (`~$110–$125`, `9.1/10`) due to CNC lid + brass hinge pods + dynamic FPC + AR glass |

- **PCBWay Score Breakdown (`6.0 / 10`, from `#15`):** CNC Ease `6.0/10` · PCBA/FPC Reliability `6.5/10` · Acoustics `3.5/10` · Gift-Run Assembly `6.0/10` · Spec Compliance `6.5/10` · Industrial Wow-Factor `9.5/10`.

---

## 4. Quantitative Ergonomic Audit (`MediumRightHand`)

Verified programmatically in `build_render.py` directly against the Subsurf-level-2 rigged 50th-percentile adult right hand (`medium_hand.blend`, shifted `Y = -13.2 mm`, `Z = -3.81 mm` to match `KEY_DISH_Z = 23.85 mm`):

| Contact / Clearance Metric | Measured Value | Target | Status |
|---|---:|---:|---|
| **Index fingertip → Key 1 dish (`Z = 23.85 mm`)** | `min Z = 23.99 mm` (**`+0.14 mm`**) | `< 0.25 mm` | **PASS** |
| **Middle fingertip → Key 2 dish (`Z = 23.85 mm`)** | `min Z = 23.92 mm` (**`+0.07 mm`**) | `< 0.25 mm` | **PASS** |
| **Ring fingertip → Key 3 dish (`Z = 23.85 mm`)** | `min Z = 23.93 mm` (**`+0.08 mm`**) | `< 0.25 mm` | **PASS** |
| **Lowest wrist surface vs. desk mat (`Z = 0.0 mm`)** | `min Z = +2.21 mm` (`0` collisions) | `≥ 0.0 mm` | **PASS** |
| **Base rim & keycap vertex penetrations** | `base_rim = 0`, `keycap_pen = 0` | `0` | **PASS** |

---

## Reproducibility

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --python-exit-code 1 --python hardware/buildable/r03-unified-cyber-clamshell/build_render.py
```
