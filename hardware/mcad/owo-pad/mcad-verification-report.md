# OwO Pad `2×1` Rev A — MCAD Verification Report (`#11`)

> **WARNING — GATE 1 #22 HOLD: Do NOT release CNC aluminum tooling until #22 confirms Cherry MX2A-G1NB + Kailh CPG151101S11 + XDA stack height, 399-10-105 Z_pogo, and Ø8×3 mm magnet pull calipers.**

- **Locked Envelope (`ADR-0011`):** `78.00 × 40.00 × 20.00 mm` (`28.80 mm` nominal to XDA PBT keycap tops, inside `28.60–29.00 mm`)
- **Coplanar Plinth (`Z = 0.00–6.70 mm`):** `1.00 mm` silicone gap → `3.50 mm` C36000 brass skirt → `2.20 mm` smoky PC Diffuser Rim (`76.80 × 38.80 mm`, `0.00 mm` nominal step vs `#8`)
- **ECAD Lock (`#29`):** Cross-checked against `hardware/ecad/owo-pad/OwO-Pad-2x1.brd` (`101` elements) & `OwO-Pad-Switch-Plate-1p5mm.brd` (`0.000 mm` mounting-hole & `0.000 mm` switch-center error)

## 1. Key Engineering Reconciliations Against Merged `#29` PCB & `#8` Terminal V3

1. **Rear USB-C Z-Datum (`Z = 10.63 mm` vs legacy `10.00 mm`):** On the co-leveled `Z = 7.30–8.90 mm` PCB (`ADR-0011`), `GCT USB4105-GF-A` (`gct-usb4105-gf-a.pdf` p. 1, `1.85 Min` exposed metal tongue) spans `Z = 8.90–12.21 mm` with centerline `1.73 mm` above PCB top → **`Z = 10.63 mm`**. Both the `9.60 × 4.20 mm` inner slot and `13.20 mm × Z=6.70..14.55 mm` (`R2.40`, `0.45 mm` deep) bottom-open arch cut cleanly from `Y = +1.45 mm` (clearing both USB-IF R2.3 max and `13.0 × 7.5 mm` chunky braided plugs with `+0.30 mm` axial margin while preserving **`+2.63 mm`** inner web across the `1.45 mm` solid inner wall).
2. **Stepped Captive Magnet U-Channels + Integral Diffuser Magnet-Stop Risers:** Both `Ø8.0 × 3.0 mm` N52 channels cap the lower `-Z` entry (`Z < 10.30 mm`) at `Y <= -0.50 mm` (preserving a 100% solid `Y = 0.00 mm` rear Class-A wall below the tongue) and step forward to `Y = +0.45 mm` behind the `0.50 mm` solid tongue skin above `Z = 10.30 mm` (2-stage L-path magnet insertion). Two integral vertical risers on `OWO-PAD-DIF-001` (`7.96 mm` wide, `Y ∈ [-1.80, -0.60]`, `Z = 6.70..10.70 mm`) seal the lower entry slot and provide true 6-DOF `-Z` capture while clearing the `#29` PCB rear edge (`Y = -2.00 mm`) by `+0.20 mm`.
3. **`1018` Steel L-Flange Keeper w/ True `R1.0` Bend (`45.00 × 7.90 mm`, `Z = 11.30–19.20 mm`):** Bolted from `-Z` into `2× Ø4.00 mm` CNC bosses at `(±16.50, -7.42 mm)` (`+0.75 mm` clear of the `R1.0` inner bend, `+2.75 mm` behind the magnet insertion lane). Using `2× M2.0 × 4 mm` low-profile screws (`≤ 1.10 mm` head) clears `RP2040` (`Z = 9.80 mm`) by `+0.40 mm`, `U5/U6/U7` (`10.35 mm`) by `+0.95 mm`, and `J1` by `+0.53 mm` → **0 collisions across all 88 `#29` parts**.
4. **Alignment Tongue `R2.00 mm` Corners & `#8` Bench Coupon Parity:** Filleting the `47.80 × 9.40 × 0.95 mm` male tongue to `R2.00 mm` guarantees `+0.141 mm` radial clearance inside `#8`'s `R2.00 mm` recess, and `OWO-PAD-COUPON-001` shares `Z = 6.70–28.70 mm` directly with `OWO-V3-COUPON-001`.

## 2. Tolerance Stackup Summary

| Stackup Metric | Computed Value | Spec Limit | Status |
|---|---:|---:|---|
| Coplanar Plinth Step @ `Z = 4.50 mm` (Rel RSS) | `±0.185 mm` | `≤ ±0.280 mm` | **PASS** |
| Coplanar Plinth Step @ `Z = 6.70 mm` (Rel RSS) | `±0.198 mm` | `≤ ±0.280 mm` | **PASS** |
| 5-Pin Pogo Axial Compression (Nom / WC Range) | `0.699 mm` (`[0.26, 1.14]`) | `[0.25, 1.25 mm]` | **PASS** |
| 5-Pin Pogo Radial Misalignment (2D `3σ` RSS / `X` WC / `Z` 10-term WC, controlled `1.60 ± 0.10 mm` FR-4 + `OWO-JIG-POGO-EVT`) | `±0.313` / `±0.341` / `±0.782 mm` | `≤ ±0.381 mm` RSS | **PASS** |
| Captive N52 Net Pull After `2.94 N` Pogo (Nom / WC) | `1.39 / 1.03 kgf` | `≥ 1.00 kgf` WC | **PASS** |
| Keycap Bottom-Out Clearance to FR-4 Plate | `+2.10 mm` | `≥ +1.50 mm` | **PASS** |

## 3. Merged `#29` ECAD 88-Component 3D Clearance Audit

- **Elements Audited:** `101` (`0` 3D AABB collisions; status: **PASS**)
- **Max Mounting Hole Error (`H1..H4` PCB + Switch Plate):** `0.0000 mm`
- **Max Switch Center Error (`SW1..SW3`):** `0.0000 mm`
- **`J1` USB-C World X / `J2` Pogo Target Face Y:** `-29.00 mm` / `-0.112 mm`
- **Underglow LEDs (`D4..D7`) Inside Diffuser Optical Window:** `4 / 4`
- **Closest Bottom Cap (`C5`) to Diffuser Inner Rear Wall:** `+1.05 mm`

## 4. 3-Axis CNC DFM Metrics

- **Overall DFM Audit Status:** **PASS**
- **USB-C to Left Magnet Inner Web:** `+2.63 mm` (`≥ 2.05 mm` lock)
- **Diffuser Rim Thermal Expansion Radial Slip (`X` / `Y`):** `+0.15 / +0.15 mm/side` (`≥ 0.12 mm/side`)
- **Kailh Socket / `Mill-Max 399` Tail Clearance to Brass Floor (`Z = 3.70 mm`):** `+1.75 mm` / `+2.00 mm`
- **Tongue `R2.00` Corner Radial Clearance vs `#8` Recess:** `+0.141 mm`
- **Keeper Boss to `R1.0` Bend / Magnet Insertion Lane:** `+0.75 mm` / `+2.75 mm`
- **H1–H4 `M2.0 × 12 mm` CSK Thread Engagement / Blind Tip Clearance / WC PCB Clearance:** `4.49 mm` (`≥ 3.50 mm`) / `2.91 mm` (`≥ 1.00 mm`) / `+0.04 mm` (zero FR-4/Diffuser Rim Z-overconstraint, zero rigid spacers)

## 5. Headless OpenCASCADE (`build123d`) B-Rep & 2D Drawing Sign-Off

- **CAD Engine (`ADR-0014`):** `build123d 0.13.0 (OpenCASCADE OCP)`
- **B-Rep Interference Check (`.intersect()`):** `0` interferences across all 4 assembled OwO Pad solids + magnet insertion sweep
- **Assembled STEP:** `OwO-Pad-2x1-Enclosure-ASM.step`

| Part Number | Component | Volume (`cm³`) | Est. Mass (`g`) | STEP Export | 2D Drawing PDF |
|---|---|---:|---:|---|---|
| `OWO-PAD-SHL-001` | `OwO_Pad_Shell_6061T6` | `10.010` | `27.0` | `pcbway/02-cnc-aluminum-shell/OWO-PAD-SHL-001.step` | `pcbway/02-cnc-aluminum-shell/OWO-PAD-SHL-001.pdf` |
| `OWO-PAD-BAS-001` | `OwO_Pad_Weighted_Base_C36000` | `7.606` | `64.6` | `pcbway/03-cnc-weighted-base/OWO-PAD-BAS-001.step` | `pcbway/03-cnc-weighted-base/OWO-PAD-BAS-001.pdf` |
| `OWO-PAD-DIF-001` | `OwO_Pad_Diffuser_Rim_SmokyPC` | `1.373` | `1.6` | `pcbway/04-diffuser-rim/OWO-PAD-DIF-001.step` | `pcbway/04-diffuser-rim/OWO-PAD-DIF-001.pdf` |
| `OWO-MAG-001` | `OwO_Pad_Magnet_Keeper_1018Steel` | `0.450` | `3.5` | `pcbway/05-steel-keeper/OWO-MAG-001.step` | `pcbway/05-steel-keeper/OWO-MAG-001.pdf` |
| `OWO-PAD-COUPON-001` | `OwO_Pad_Dock_Test_Coupon` | `15.926` | `16.1` | `pcbway/06-dock-test-coupon/OWO-PAD-COUPON-001.step` | `pcbway/06-dock-test-coupon/OWO-PAD-COUPON-001.pdf` |
