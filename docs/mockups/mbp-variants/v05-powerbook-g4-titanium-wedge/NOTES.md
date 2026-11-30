# OwO Mini 3-Key MacBook Pro — Variation `v05`: "PowerBook / Air Tapered Wedge Clamshell (3.1\" Wide)"

Industrial design study fusing **MacBook Air tapered-wedge minimalism** with **PowerBook G4 Titanium exposed cylindrical hinge DNA** in bead-blasted Space Black 6061 anodized aluminum, accented by a **brushed satin-brass rear hinge barrel**, matching satin-brass Weighted Base, and smoky cyan-to-warm-amber polycarbonate RGB Diffuser Rim.

![Open Docked 3/4 View](01-open-docked.png)
![Folded Closed 3/4 View](02-folded-closed.png)
![Medium Right Hand Ergonomic Scale](03-hand-scale.png)

---

## 1. Exact Dimensions (Open & Folded Closed)

| Parameter | Value | Notes |
|---|---|---|
| **Shared Unibody Width** | **82.0 mm** | Continuous across OwO Pad, OwO Terminal base, and CNC lid |
| **Desk Footprint Depth** | **57.9 mm** | `Y ∈ [-26.03, +31.90] mm` (base shell `56.8 mm` + exposed brass hinge spine) |
| **Detachable OwO Pad Depth** | **27.5 mm** | Front tapered half (`Y ∈ [-26.03, +1.50] mm`); 3-key recessed well + magnetic pogo seam |
| **OwO Terminal Rear Base Depth** | **29.3 mm** | Rear acoustic/IO/hinge half (`Y ∈ [+1.50, +30.80] mm`) |
| **Base Taper Height** | **23.0 mm → 16.0 mm** | Linear `7.74°` tapered wedge (`51.53 mm` horizontal run = exact `52.0 mm` lid hypotenuse) |
| **CNC Display Lid** | **82.0 × 52.0 × 5.5 mm** | Ultra-thin `5.5 mm` Space Black 6061 lid; debossed glossy `OwO` top emblem |
| **Open Bounding Envelope (`110°`)** | **82.0 W × 74.5 D × 71.9 H mm** | `110°` viewing angle (`20°` recline from vertical); top-rear lid corner at `Z = 71.86 mm` |
| **Folded-Closed Thickness** | **28.5 mm rear → 21.5 mm front** | Exact `28.45 mm → 21.45 mm` flush closure parallel to `7.74°` deck (`+0.80 mm` keycap air gap) |
| **Brushed Brass Hinge Barrel** | **Ø7.6 × 64.0 mm** | Center `(Y = +28.1, Z = +23.5 mm)`; peeks cleanly across rear spine when folded shut |
| **Under-Stack (Aligned Continuous)** | `0.85 mm` feet + `2.15 mm` brass + `1.90 mm` diffuser | Continuous `4.90 mm` plinth horizon across Pad and Terminal |

---

## 2. Display Geometry & Honest 3.1" Panel Sourcing Note

| Metric | Value |
|---|---|
| **Display Format** | **3.10" 16:10 AMOLED** (`78.75 mm` diagonal) |
| **Active Area** | **66.8 × 41.7 mm** (`2,785.6 mm²`) |
| **Lid Face Area** | **82.0 × 52.0 mm** (`4,264.0 mm²`) |
| **Screen-to-Lid Ratio** | **65.3%** (`65.33%` active-to-lid; cover glass `78.8 × 48.8 mm` = `90.2%`) |
| **Bezels** | `7.6 mm` left/right · `4.65 mm` top · `5.65 mm` bottom (`5.15 mm` mean vertical; `+0.5 mm` upward offset clears the Ø7.6 mm brass hinge) |

> **Honest Sourcing & Drive-Interface Reality Check:**
> Unlike the baseline **2.41" 4:3 `RM690B0` QSPI AMOLED** (`48.96 × 36.72 mm`, readily stocked on AliExpress/Waveshare/LCSC and natively driven by `ESP32-S3` Octal/Quad SPI), a **3.1" 16:10 (`66.8 × 41.7 mm`) AMOLED** is **not** a common off-the-shelf hobbyist QSPI catalog module:
> 1. **Panel availability:** Stock 3.0"–3.1" OLED panels are typically **16:9 (`640×360` / `800×480` IPS)** or **nearly-square/4:3**; true `16:10` AMOLED glass at `3.1"` is usually smartphone-subdisplay surplus (intermittent supply, 1–2 yr lifecycle risk) or requires custom-cut/MOQ (≥1k pcs) sourcing from Visionox/Everdisplay/BOE.
> 2. **Interface constraint:** Most `≥3.0"` high-DPI AMOLEDs use **MIPI-DSI (2-lane)** rather than QSPI. Driving MIPI-DSI cleanly would either require a **QSPI→MIPI bridge IC** (e.g., `SSD2828` / `RA8876`, adding BOM cost & board area in the compact `29.3 mm` rear base) or stepping up to an **ESP32-P4** (native MIPI-DSI, breaking the v1 `ESP32-S3` single-MCU baseline).
> 3. **Fallback path:** If `v05`'s `82 × 52 mm` ultra-thin tapered wedge form factor is chosen for v1 tooling, dropping in a stocked **2.8"–3.0" QSPI AMOLED** (or keeping the `2.41"` `RM690B0` with slightly wider vintage PowerBook bezels) eliminates sourcing risk immediately.

---

## 3. Tapered Acoustic Cavity & Thermal/PCB Volume

- **Rear Terminal internal envelope:** `78.0 mm` (W) × `25.3 mm` (D) × `15.0 mm` mean clear internal height (tapering from `13.4 mm` at the dock seam to `16.6 mm` under the `23.0 mm` rear deck, above the `4.9 mm` brass+diffuser base) = **`29.6 cm³` gross rear volume**.
- **Acoustic vs. electronics split:**
  - **Sealed tapered acoustic chamber:** **`~14.8 cm³`** (housing a `30 mm` high-excursion driver firing through the dual top micro-drilled grilles + rear-vented passive radiator behind the 5 CNC stadium slots). This is smaller than the non-tapered `05-mini-macbook-pro` rear chamber (`~28–32 cm³`), so sub-180 Hz extension trades slightly for the ultra-compact `57.9 mm` clamshell footprint, while still delivering clean desk-presence vocal/Foley clarity.
  - **Motherboard & I/O bay:** **`~14.8 cm³`** housing `ESP32-S3-WROOM-1-N16R8`, `USB2514B`, `CP2102N`, `MAX98357A`, and dual recessed rear USB-C ports (`X = ±24.0 mm`).

---

## 4. Hinge, FPC Routing & Recessed MX Keycap Engineering Notes

- **True folding hinge & FPC flex life:**
  - A working `0° ↔ 110°` clamshell hinge inside a **`Ø7.6 mm` brushed satin-brass barrel** requires a **hollow torque-hinge core** (`2× Ø4.0 mm` Reell/Southco friction cartridges at the outer ends `X = ±26 mm`) leaving a **`36 mm` central wireway** for a **single-layer 180° coiled polyimide FPC** (`0.10–0.12 mm` RA copper, `≥2.0 mm` bend radius, rated `>30,000` cycles).
  - **Lid stiffness (`5.5 mm` CNC wall budget):** `0.7 mm` cover glass + `1.2 mm` AMOLED module + `0.3 mm` PSA + `0.8 mm` steel stiffener + `2.5 mm` CNC 6061 aluminum back shell = `5.5 mm` total. Very rigid at `82 mm` span, though zero room remains for lid-mounted electronics (all active silicon stays in the rear base).
- **Recessed MX key well vs. flush closure:**
  - To fold the `5.5 mm` lid dead flush (`28.5 → 21.5 mm`) over the `16.0 → 19.8 mm` tapered `OwO Pad` without keycap interference, the 3 keys sit inside a **`6.75 mm` deep tilted well** (`7.74°` parallel to the deck) using **low-profile MX-stem PBT keycaps (`5.8 mm` tall)** recessed `0.65 mm` below the deck rim (`+0.80 mm` lid glass clearance).
  - **Stackup trade-off:** Standard full-height `Kailh CPG151101S11` 5-pin MX hot-swap sockets + standard MX switches (`11.6 mm` pin-to-stem-top) are tight inside a `16.0 mm` front edge; manufacturing this exact `16.0 mm` front taper requires **milling 2.5 mm socket relief pockets into the brass Weighted Base** AND pairing with low-profile MX-compatible keycaps (e.g., XVX / Keychron LSA), OR bumping the front wedge height by `+2.5 mm` (`18.5 mm` front → `25.5 mm` rear) to accommodate full-height XDA caps with zero brass pocket milling.

---

## 5. Ergonomic Hand Verification (`MediumRightHand`)

Evaluated numerically on the Subdivision-Surface-deformed `MediumRightHand_Mesh` (50th-percentile ANSUR II medium adult right hand) in `build_mockup.py`:

- **Key 1 (Index):** dish `(-19.05, -12.29, 16.73) mm` → fingertip `dz = +0.22 mm` (`< 0.3 mm`, zero clipping)
- **Key 2 (Middle):** dish `(0.00, -12.29, 16.73) mm` → fingertip `dz = +0.12 mm` (`< 0.3 mm`, zero clipping)
- **Key 3 (Ring):** dish `(+19.05, -12.29, 16.73) mm` → fingertip `dz = +0.15 mm` (`< 0.3 mm`, zero clipping)
- **Desk clearance:** lowest wrist vertex at **`Z = +2.96 mm`** (**`0`** desk collisions)
- **Chassis clearance:** minimum hand clearance over solid aluminum deck rim **`+2.72 mm`** (**`0`** deck/shell collisions; thumb clears `-41.0 mm` left edge cleanly)
