# OwO Terminal S1-Audio (V3) — CNC Enclosure MCAD Verification Report (`#8`)

> **GATE 1 #22 HOLD: Do NOT release CNC aluminum tooling until #22 confirms bare AMOLED glass/COF chin, CES-693118, and Ø8×3 mm magnet pull calipers**

- **Hardware Revision:** `Rev A` (Datasheet-Locked Preliminary CNC Build)
- **Locked Specs:** `ADR-0011` (`78.0 × 67.0 × 50.0 mm` V3 Rear Audio + Coplanar Plinth), `ADR-0012` (5-Pin Resistive `POGO_DOCK_ID` at `Z_pogo = 10.17 mm` CL / `11.44 mm` insulator top), `#7` Routed PCB (`H1..H4`, `J1..J5`, `-X` RF keepout), `#11` OwO Pad Dock Interface.
- **Canonical Coordinate Frame:** `X = 0` bilateral centerplane (`Datum C`), `Y = 0` front dock wall (`Datum B`, `+Y` rearward), `Z = 0` desk plane (`Datum A = Z = 6.70 mm` Shell/Diffuser seam).

## 1. Locked Geometry & Interface Parity

| Interface / Feature | Locked Specification | Modeled Value | Status |
|---|---|---:|:---:|
| **Outer V3 Envelope** | `78.0 × 67.0 × 50.0 mm`, `20.0 mm` front wall, `35.0°` ramp | `78.00 × 67.00 × 50.00 mm` (`42.84 mm` run / `24.16 mm` crown) | **PASS** |
| **Coplanar Plinth Stack** | `1.0` foot → `3.5` brass (`1.0–4.5`) → `2.2` PC (`4.5–6.7`) | Exact `Z = 0.00 / 1.00 / 4.50 / 6.70 mm` (`76.8×65.8` rim) | **PASS** |
| **Front 5-Pin Pogo Cutout** | `13.80 mm` W (`X ∈ [-6.90, +6.90]`), `Z ∈ [8.70, 11.70]` | Centered on `Z_pogo = 10.17 mm` CL (`11.44 mm` insulator top) | **PASS** |
| **Front Alignment Recess** | `48.00 × 9.60 × 1.00 mm` (`0.05 mm` relief vs `#11` tongue) | Notched at `X ∈ [-7.20, +7.20]` down to `Z = 8.70 mm` (zero pogo clip) | **PASS** |
| **Captive Blind Magnets** | `2× Ø8.0×3.0 mm` N52 at `X = ±16.50, Z = 14.80 mm` | `8.16 × 3.12 mm` `-Z` U-channels behind `0.50 mm` skin (`0` Hall pocket) | **PASS** |
| **Steel L-Flange Keeper** | `1.00 mm` Ni-plated `1018`, `46.0 × 9.2 mm` + `4.5 mm` flange | `16.60 × 6.20 mm` 5-pin notch, `2× M2.0×4` from `-Z` at `Y=7.45` (`+0.08 mm` clear of vertical plate) | **PASS** |
| **Path B AMOLED Pocket** | `0.83 ± 0.03 mm` glass shelf + `2.10 mm` cradle + `0.45 mm` Poron | `54.16×41.32` T1 / `51.96×39.12` T2 / `18.5×4.8` FPC slot (`1.30 mm` floor) | **PASS** |
| **Rear Micro-Dot Grille** | `X ∈ [-24, +24], Z ∈ [18.5, 38.5]`, `Ø1.50` hex `2.20 mm` | `215` holes through `1.50 mm` open rear web (`0.70 mm` ligament) | **PASS** |
| **`#7` PCB Mounting Parity** | `4× M2.5` at `H1..H4` World `(±30.50, 10.00/50.00 mm)` | Wall-tied bosses (`H3/H4` capped `Z=14.20` below speaker!) + `H1/H2` `Ø2.60` shoulders + `2× Ø2.0` rear dowels | **PASS** |
| **Dual Rear USB-C Reach** | `X = ±14.00, Z = 10.50 mm`, `#7` mouth at `Y = 54.00 mm` | `14.20 × 7.00 mm` shell portals + integral Brass Base rear cable saddle | **PASS** |
| **Brass Relief Pockets** | `-X` RF `14.4×28.0` (`Z ≤ 3.50`) + `829` tail (`Z ≤ 4.20`) | `+3.80 mm` RF air gap & `+1.47 mm` `829` tail clearance (`Z = 5.67 mm`) | **PASS** |
| **Gate 1 `#22` Test Coupon** | `50.0 × 20.0 × 22.0 mm` front dock slice | `OWO-V3-COUPON-001` `.step` + `.stl` (`1:1` recess/pogo/magnet skin) | **PASS** |

## 2. Rear Speaker (`Same Sky CES-693118-34L200`) Clearances

| Clearance Check | Calculated Margin | Minimum Floor | Status |
|---|---:|---:|:---:|
| Normal to inner `35.0°` AMOLED ramp (`3.40 mm` wall) | `+2.44 mm` (`+4.25 mm` H) | `≥ +2.00 mm` | **PASS** |
| Below CNC inner ceiling (`Z = 47.50 mm`) | `+2.00 mm` | `≥ +1.50 mm` | **PASS** |
| Left/Right inner side walls (`±36.50 mm`) | `+1.70 mm / side` | `≥ +1.50 mm` | **PASS** |
| Above rear USB-C overmold portals (`Z = 14.00 mm`) | `+0.50 mm` | `≥ +0.40 mm` | **PASS** |
| Above mated right-angle `JST SM02B-GHS-TB` (`Z = 13.15 mm`) | `+1.35 mm` | `≥ +1.25 mm` | **PASS** |

## 3. Critical 1D/2D Tolerance Stackups

| Stackup | Nominal | `3σ` RSS | Worst-Case | Requirement | Status |
|---|---:|---:|---:|---|:---:|
| Coplanar Light Bar (`Z = 4.50 mm` step) | `0.00 mm` | `±0.079 mm` | `±0.220 mm` | `≤ ±0.12 mm` RSS | **PASS** |
| Coplanar Light Bar (`Z = 6.70 mm` step) | `0.00 mm` | `±0.097 mm` | `±0.300 mm` | `≤ ±0.12 mm` RSS | **PASS** |
| Path B AMOLED Glass Flushness | `-0.030 mm` | `±0.051 mm` | `[-0.130, +0.070] mm` | `≤ ±0.10 mm` RSS | **PASS** |
| 5-Pin Pogo Radial Alignment (`X`/`Z`) | `0.00 mm` | `±0.139 mm` | `±0.310 mm` | `≤ ±0.381 mm` WC | **PASS** |
| 5-Pin Pogo Axial Stroke (`Y`, `829` → `399`) | `0.690 mm` *(flush `0.440`)* | `[0.545, 0.835] mm` | `[0.340, 1.040] mm` | Inside `[0.25, 1.25]` RSS | **PASS** |

## 4. 3-Axis CNC DFM Audit (`0` Undercuts)

| DFM Rule | Result | Status |
|---|---|:---:|
| `flank_rib_remaining_wall` | Remaining side wall behind 6x ribs = 1.35 mm (min 1.35 mm) | **PASS** |
| `amoled_tier2_remaining_floor` | Solid 6061 floor under Tier-2 AMOLED cradle = 1.30 mm (min 1.20 mm) | **PASS** |
| `magnet_channel_roof` | Solid 6061 roof over blind magnet U-channels = 1.12 mm (min 1.00 mm) | **PASS** |
| `magnet_channel_endmill_ld` | Magnet U-channel Ø4.0 mm endmill L/D = 3.04 (max 4.00) | **PASS** |
| `flank_rib_endmill_ld` | Flank rib Ø1.5 mm endmill L/D = 0.77 (max 2.00) | **PASS** |
| `pogo_to_magnet_web` | Solid 6061 web between pogo recess notch & magnet channel = 5.22 mm (min 3.70 mm) | **PASS** |
| `cavity_internal_fillets` | Internal cavity corner radius = R2.00 mm (min R2.00 mm) | **PASS** |
| `rear_web_zero_undercut` | Rear local web 1.50 mm open to Z=6.70 mm (0 undercuts) | **PASS** |
| `keeper_vertical_bolting_zero_undercut` | 1018 steel L-keeper bolted vertically from -Z at Y=7.45 mm (0 undercuts) | **PASS** |
| `adr0012_zero_hall_pocket` | Zero Ø4x2 mm Hall trigger magnet pocket (ADR-0012 5-pin resistive POGO_DOCK_ID) | **PASS** |
| `brass_usbc_saddle_clearances` | Brass rear USB-C saddle Y=[54.30, 63.40], Z_top=14.10 clears PCB, Diffuser & Speaker | **PASS** |

## 5. Estimated Mechanical Mass Budget & Live Fusion Handoff

- **Custom Mechanical Parts (4-part assembled Terminal):** `OWO-V3-SHL-001` `~85.9 g` (`6061-T6`) + `OWO-V3-BAS-001` `~249.6 g` (`C36000` brass) + `OWO-V3-DIF-001` `~1.9 g` (`PC`) + `OWO-V3-MAG-001` `~4.4 g` (`1018` steel) = **`~341.8 g`** (`~415–435 g` fully populated with PCB, AMOLED, `CES-693118`, magnets, and silicone foot!).
- **Phase A (Offline Parametric Spec, Fusion B-Rep Script, TDD, CNC Fab Pack):** **COMPLETE (100% GREEN)**.
- **Phase B (Live Autodesk Fusion 360 B-Rep Execution):** Pending live Autodesk Fusion handoff from driver once `#7` closes Fusion.
