# OwO Terminal S1-Audio (V3) — CNC Enclosure MCAD Verification Report (`#73`)

> **GATE 1 #22 HOLD: Do NOT release CNC aluminum tooling until #22 confirms bare AMOLED glass/COF chin, CES-693118, and Ø8×3 mm magnet pull calipers**

- **Hardware Revision:** `Rev A` (Datasheet-Locked Preliminary CNC Build — FOSS `build123d` / OpenCASCADE)
- **Locked Specs:** `ADR-0011` (`78.0 × 67.0 × 50.0 mm` V3 Rear Audio + Coplanar Plinth), `ADR-0012` (5-Pin Resistive `POGO_DOCK_ID` at `Z_pogo = 10.17 mm` CL / `11.44 mm` insulator top), `#7` Routed PCB (`H1..H4`, `J1..J5`, `-X` RF keepout), `#11` / `#29` OwO Pad Dock Interface.
- **Canonical Coordinate Frame:** `X = 0` bilateral centerplane (`Datum C`), `Y = 0` front dock wall (`Datum B`, `+Y` rearward), `Z = 0` desk plane (`Datum A = Z = 6.70 mm` Shell/Diffuser seam).

## 1. Locked Geometry & Interface Parity

| Interface / Feature | Locked Specification | Modeled Value | Status |
|---|---|---:|:---:|
| **Outer V3 Envelope** | `78.0 × 67.0 × 50.0 mm`, `20.0 mm` front wall, `35.0°` ramp | `78.00 × 67.00 × 50.00 mm` (`42.84 mm` run / `24.16 mm` crown) | **PASS** |
| **Coplanar Plinth Stack** | `1.0` foot → `3.5` brass (`1.0–4.5`) → `2.2` PC (`4.5–6.7`) | Exact `Z = 0.00 / 1.00 / 4.50 / 6.70 mm` (`0.50 mm` brass centering lip -> `0.15 mm/side` CTE slip) | **PASS** |
| **Front 5-Pin Pogo Cutout** | `13.80 mm` W (`X ∈ [-6.90, +6.90]`), `Z ∈ [6.70, 11.95]`, `R0.60` | `Z_pogo = 10.17 mm` CL (`11.44 mm` insulator top, `+0.51 mm` nom / `+0.17 mm` WC); `J3` PTH `Y = +9.730 mm` (`0.000 mm` match to `#11`) | **PASS** |
| **Front Alignment Recess** | `48.00 × 9.60 × 1.00 mm` (`0.05 mm` relief vs `#11` tongue) | `R2.00` top corners, notched at `X ∈ [-7.20, +7.20]` down to `Z = 8.70 mm` (zero pogo clip) | **PASS** |
| **Captive Blind Magnets** | `2× Ø8.0×3.0 mm` N52 at `X = ±16.50, Z = 14.80 mm` | `8.16 × 3.12 mm` `-Z` U-channels (`R0.80` + front X-dogbone relief) behind `0.50 mm` skin (`0` Hall pocket, `0.0000 mm³` flush clash) | **PASS** |
| **Steel L-Flange Keeper** | `1.00 mm` Ni-plated `1018`, `45.0 × 7.9 mm` + `7.5 mm` flange | Shared `OWO-MAG-001` (`R1.0` bend), `16.60 × 3.90 mm` (`R0.50`) notch, `2× M2.0` at `(±16.50, 9.37)` | **PASS** |
| **Path B AMOLED Pocket** | `0.83 ± 0.03 mm` glass shelf + `2.00 mm` cradle + `1.00 mm` Rogers PORON 4701-30 | `54.16×41.32` T1 (`R0.80`) / `51.96×39.12` T2 (`R0.80`) / `6.0×24.0` `+X` short-edge FPC (`X=+22.0, S=0.0, R1.50`, `1.40 mm` floor; Poron `X ≤ +18.0 mm`) | **PASS** |
| **Rear Micro-Dot Grille** | `X ∈ [-24, +24], Z ∈ [18.5, 38.5]`, `Ø1.50` hex `2.20 mm` | `200` holes through `1.50 mm` open rear web (`0.70 mm` ligament) | **PASS** |
| **`#7` PCB Mounting & Zero Undercuts** | `4× M2.5` at `H1..H4` World `(±30.50, 8.68/48.68 mm)` | Corner-webbed `H1/H2` shell columns (`Z ≥ 9.10 mm`, `R2.00` ties) + Brass Base tapped `H3/H4` + beveled `R3.00` rear-corner `M1.4` columns (`≥ 1.00 mm` wall, `2.50×D`) + `2× ISO 2338 Ø2.00 m6 x 6.0 mm hardened steel` press-fit front dowels + `2×` solid `1.40 mm` brass PCB datum pads | **PASS** |
| **Dual Rear USB-C Reach** | `X = ±14.00`, `GCT USB4105` true `Z = 10.63 mm` | Bottom-open Al arches (`0` foil sliver) + split open-top Brass U-cradles (`0` foil roof, `0` Setup 3, open `D5` LED path) | **PASS** |
| **Brass Relief Pockets** | `-X` RF `14.4×28.0` (`Z ≤ 3.50`) + `829` tail (`Z ≤ 4.20`) | `+3.80 mm` RF air gap & `+1.47 mm` `829` tail clearance; ballast lowered to `Z = 5.20 mm` (`+1.15 mm` clear of `USB4105` stakes) | **PASS** |
| **Thermal TIM Gap Pad (`#184`)** | `25.0 × 15.0 × 2.50 mm` (`3.0 W/m·K`, `Henkel Bergquist TGP3000ULM-0.100-02-0816`) | Centered `(+14.0, 30.0)` on `Z = 5.20..7.30 mm` (`16.0%` nom); clears RF `+21.75`, pogo `+7.50`, standoffs `+9.27`, `B.Cu` pads `+3.07 mm` | **PASS** |
| **Gate 1 `#22` Test Coupon** | `54.0 × 22.0 × 22.0 mm` front dock slice | `OWO-V3-COUPON-001` `.step` (`MANIFOLD_SOLID_BREP`) + `.stl` + `.pdf`; `49.0 mm` bay fits `45.0 mm` keeper (`0` collisions) | **PASS** |

## 2. Rear Speaker (`Same Sky CES-693118-34L200`) Clearances

| Clearance Check | Calculated Margin | Minimum Floor | Status |
|---|---:|---:|:---:|
| Normal to inner `35.0°` AMOLED ramp (`3.40 mm` wall) | `+2.65 mm` (`+4.61 mm` H) | `≥ +2.00 mm` | **PASS** |
| Below CNC inner ceiling (`Z = 47.50 mm`) | `+1.55 mm` | `≥ +1.50 mm` | **PASS** |
| Left/Right inner side walls (`±36.50 mm`) | `+1.70 mm / side` | `≥ +1.50 mm` | **PASS** |
| Rear corner M1.4 columns (`X_in = ±35.99 mm`, `70.10 mm` WC) | `+0.94 mm / side` (`+1.19 mm` nom) | `≥ +0.50 mm` | **PASS** |
| `+X` axial `30 AWG` wire-exit relief channel (`X = +37.60 mm`, `70.10 mm` WC) | `+2.55 mm` (`1.40 mm` Al wall) | `≥ +2.50 mm` | **PASS** |
| Forward `-Y` ceiling retention ribs (`Y = 44.75..46.35 mm`, `18.40 mm` WC) | `+0.75 mm` (`4×` Brass Z-datum at `Z = 14.95 mm`) | `≥ +0.25 mm` | **PASS** |
| Above rear USB-C arches (`Z = 14.55 mm`) | `+0.40 mm` | `≥ +0.40 mm` | **PASS** |
| Above mated right-angle `JST SM02B-GHS-TB` (`Z = 13.15 mm`) | `+1.80 mm` | `≥ +1.25 mm` | **PASS** |

## 3. Critical 1D/2D Tolerance Stackups

| Stackup | Nominal | `3σ` RSS | Worst-Case | Requirement | Status |
|---|---:|---:|---:|---|:---:|
| Coplanar Light Bar (`Z = 4.50 mm` step, COTS silicone) | `0.00 mm` | `±0.185 mm` | `±0.420 mm` | `≤ ±0.28 mm` RSS | **PASS** |
| Coplanar Light Bar (`Z = 6.70 mm` step, COTS + ISO 2768-c PC) | `0.00 mm` | `±0.198 mm` | `±0.520 mm` | `≤ ±0.28 mm` RSS | **PASS** |
| Path B AMOLED Glass Flushness | `-0.030 mm` | `±0.051 mm` | `[-0.130, +0.070] mm` | `≤ ±0.10 mm` RSS | **PASS** |
| Path B Tier-2 Rear Gap (Note 7) | `0.640 mm` (`36.0%` Poron) | `[19.7%, 52.3%]` Poron | `≥ 0.385 mm` (WC-min `10.5%` > `0%`) | `> 0.30 mm` / `0% < C < 50%` | **PASS** |
| Rear Speaker Preload (`2.00 mm` Poron + `T1.0 mm` EVA) | `+0.75 mm` (`25.0%`) | — | `[+0.05, +1.45] mm` (`1.7%–48.3%`) | `> 0%` / `< 50%` | **PASS** |
| 5-Pin Pogo Radial Alignment (`X` / `Z`, controlled `1.60 ± 0.10 mm` FR-4 + `OWO-JIG-POGO-EVT`) | `0.00 mm` | `±0.313 mm` (`X ±0.147` / `Z ±0.276`) | `X ±0.341` / `Z ±0.782 mm` | `≤ ±0.381 mm` `3σ` RSS | **PASS** |
| 5-Pin Pogo Axial Stroke (`Y`, `829` → `#11` `399`, real Mill-Max + EVT jig) | `0.699 mm` | `[0.488, 0.910] mm` | `[0.260, 1.138] mm` | Inside `[0.25, 1.25]` WC & `< 1.397` | **PASS** |
| Brass Base Thermal TIM Pad (`2.50 mm` across `2.10 mm` gap) | `16.0%` (`2.10 mm` gap) | `[5.7%, 26.3%]` (incl. `±10%` pad) | `[12.8%, 19.2%]` gap-WC (`[3.1%, 26.6%]` full-WC) | `10–30%` nom/gap-WC; `> 0%` & `≤ 30%` full-WC | **PASS** |

## 4. 5-Axis / 3-Axis CNC & Sheet-Metal DFM Audit (`0` Undercuts)

| DFM Rule | Result | Status |
|---|---|:---:|
| `flank_rib_remaining_wall` | Remaining side wall behind 6x ribs = 1.35 mm (min 1.35 mm) | **PASS** |
| `amoled_tier2_remaining_floor` | Solid 6061 floor under Tier-2 AMOLED cradle = 1.40 mm (min 1.20 mm) | **PASS** |
| `amoled_path_b_flushness` | Path B glass flushness = -0.030 +/- 0.051 mm RSS (target <= 0.000 nom, <= +/-0.100 mm RSS) | **PASS** |
| `amoled_note7_rear_gap` | Tier-2 rear gap WC = 0.385 mm (1.00 mm body) / 0.315 mm (1.10 mm folded FPC) > 0.30 mm Note 7 | **PASS** |
| `amoled_poron_compression` | 1.00 mm Poron compression = 36.0% nom, [19.7%, 52.3%] RSS (WC min 10.5% > 0% zero rattle; opt 0.125 mm OCA Note 7 RSS min 0.350 mm > 0.30 mm; Poron stops at X=+18.0 mm clear of +X FPC) | **PASS** |
| `display_cof_bend_relief` | +X COF 180-deg bend relief pocket extends to X=+27.10 mm across 24.0 mm FPC span (+0.32 mm beyond 1.00 mm max COF fold) | **PASS** |
| `magnet_channel_roof` | Solid 6061 roof over blind magnet U-channels = 1.12 mm (min 1.00 mm) | **PASS** |
| `magnet_channel_endmill_ld` | Magnet U-channel Ø1.60 mm finish endmill L/D = 7.61 (max 8.50 long-reach carbide) | **PASS** |
| `flank_rib_endmill_ld` | Flank rib Ø1.5 mm endmill L/D = 0.77 (max 2.00) | **PASS** |
| `pogo_to_magnet_web` | Solid 6061 web between pogo recess notch & magnet X-dogbone = 4.46 mm (min 3.70 mm) | **PASS** |
| `magnet_channel_dogbone_flush_relief` | Blind magnet channel R0.80 + X-dogbone +/-4.04 mm clears Ø8.0 N52 flush | **PASS** |
| `cavity_internal_fillets` | Internal cavity corners = R3.00 mm rear / R2.50 mm front | **PASS** |
| `cavity_corner_endmill_ld` | Cavity corner endmill L/D = 6.80:1 rear (Ø6.0 mm, max 7.0:1) / 2.69:1 front (Ø5.0 mm) | **PASS** |
| `h1_h2_bosses_full_height_zero_undercut` | H1/H2 bosses sloped-trimmed 2.60 mm inside outer ramp (min ceiling overlap +0.50 mm at Y=4.62, +4.59 mm above drill, 0 undercuts) | **PASS** |
| `h1_h2_boss_z_stop_and_front_web` | H1/H2 bosses webbed solid to Y=4.62 mm front wall (0 blind slot, R2.00 tie L/D=4.65:1) & Z-stop 9.10 mm (+0.20 mm over nominal PCB top) | **PASS** |
| `keeper_bosses_full_height_zero_undercut` | M2.0 keeper bosses sloped-trimmed 2.60 mm inside outer ramp (+0.60 mm below Tier-2 AMOLED, +0.98 mm overlap, 0 undercuts) | **PASS** |
| `rear_corner_columns_zero_undercut` | Beveled + R3.00 rear corner M1.4 columns (screw +/-36.60, 64.60, tap minor wall 1.045 mm / major crest 0.895 mm, outer 1.85 mm) clear 70.10 mm WC speaker by +0.53 mm (+0.75 mm nom) | **PASS** |
| `rear_corner_m14_wall_and_tap_depth` | M1.4x7 rear corner: Shell tap 3.50 mm (2.50xD <= 2.5xD, engagement 2.75 mm / +0.75 mm anti-bottoming margin, minor wall 1.045 mm >= 1.00 / major crest 0.895 mm), Brass CBORE Ø2.80x1.45 (straight 1.00 / R1.80 corner 1.074 / foot 1.077 mm >= 1.00, web 2.05 mm) | **PASS** |
| `brass_base_pcb_datum_pad_thickness` | Brass Base PCB front datum pads = 3.00x1.40x4.10 mm (thickness >= 1.20 mm, full aspect 2.93:1 <= 3.0:1) | **PASS** |
| `brass_base_pressfit_dowel_bore` | Press-fit ISO 2338 Ø2.00 m6 x 6.0 mm hardened steel in Ø2.00x2.00 mm blind brass bore (floor 1.50 mm >= 1.00, outer wall 1.75 mm >= 1.00) | **PASS** |
| `dowel_shell_engagement_serviceability` | COTS ISO 2338 Ø2.00 m6 x 6.0 mm hardened steel engages 1.80 mm into Top Shell (Z_top=8.50 mm <= 8.90, bore depth 3.00 mm, +1.20 mm bottoming clearance) | **PASS** |
| `diffuser_pc_min_wall_and_z_stops` | OWO-V3-DIF-001 min PC walls >= 1.00 mm (dowel outer 1.125 mm w/ inner U-relief, rear M1.4 1.000 mm, Z-stop flank 1.050 mm) + 2.12 +/-0.05 mm (max 2.17 <= min brass Z-stop 2.17 mm, zero clamp bind) | **PASS** |
| `display_fpc_slot_rigid_block_and_poron_clearance` | AMOLED FPC slot 6.00x24.00 mm (R1.50 -> 21.00 mm flat S-span >= 20.50 mm for 19.23 mm rigid block; +0.98 mm X / +7.56 mm S Tier-2 cradle lip; Poron X_max=18.00 <= +18.00 mm; H2 +2.70X/+2.06Y, Keeper +0.50X/+2.17Y) | **PASS** |
| `speaker_wire_exit_relief_wall` | +X vertical wire-exit channel (X=37.60, Y=52.0..61.2, Z<=34.7) gives +2.55 mm WC bend clearance & 1.40 mm Al wall (>=1.35 mm, 0 undercuts) | **PASS** |
| `speaker_wire_channel_endmill_ld` | +X wire-exit channel Ø5.0 mm endmill L/D = 5.60:1 (depth 28.0 mm, max 6.0:1); flat Y=[54.5, 58.7] covers Y=55.5 mm lead exit | **PASS** |
| `pogo_cutout_z_stackup_clearance` | Front 5-pin pogo bottom-open arch Z=6.70..11.95 mm (+0.51 mm over 11.44 mm nom / +0.17 mm WC; unobstructed -Z shell assembly) | **PASS** |
| `rear_grille_ligament_floor` | CNC rear micro-dot grille Ø1.50 mm @ 2.35 mm hex pitch -> 0.85 mm ligament (>= 0.80 mm PCBWay CNC/MJF floor) | **PASS** |
| `front_dock_and_internal_corner_radii` | Zero sharp R0.00 corners: recess bottom R2.00 / notch R0.50, pogo R0.60, H1/H2 tie R2.00, ribs R0.50 | **PASS** |
| `speaker_mechanical_retention` | 4x Brass Z-datum ledges at Z=14.95 mm + 2x Shell ceiling ribs (+0.75 mm rigid WC gap) + 2.00 mm Poron preload pads -> +0.75 mm nom / +0.05 mm WC-min (25.0% nom / 48.3% WC-max < 50%) | **PASS** |
| `rear_web_zero_undercut` | Rear local web 1.50 mm open to Z=6.70 mm (0 undercuts) | **PASS** |
| `keeper_sheet_metal_bend_and_edge_dfm` | Keeper boss-to-bend +0.75 mm (>=0.50), hole-to-bend 1.65 mm (>=1.50), hole-to-edge 1.65 mm (>=1.50) | **PASS** |
| `rear_usbc_no_foil_walls` | Open-top brass USB-C cradles (wall=1.70, floor=2.05 mm) & bottom-open Al arches (0 foil walls) | **PASS** |
| `coupon_clears_production_keeper` | Dock Test Coupon rear bay 49.00 mm clears 45.00 mm steel keeper by +2.00 mm/side | **PASS** |
| `adr0012_zero_hall_pocket` | Zero Ø4x2 mm Hall trigger magnet pocket (ADR-0012 5-pin resistive POGO_DOCK_ID) | **PASS** |
| `brass_base_thermal_tim_pad` | 25.0x15.0x2.50 mm 3.0 W/m·K TIM pad at (+14.0, 30.0): 16.0% nom / [12.8%, 19.2%] gap-WC (full-WC [3.1%, 26.6%] <= 30%); RF +21.75, pogo +7.50, standoffs +9.27, B.Cu pads +3.07 mm | **PASS** |

## 5. Mechanical Mass Budget (OpenCASCADE build123d B-Rep Measured) & FOSS B-Rep Sign-Off

- **4-Part Assembled Mechanical Mass:** `OWO-V3-SHL-001` `84.54 g` (`6061-T6`) + `OWO-V3-BAS-001` `160.03 g` (`C36000` brass) + `OWO-V3-DIF-001` `2.33 g` (`PC`) + `OWO-MAG-001` `3.54 g` (`1018` steel) = **`250.44 g`** (`~355–375 g` fully populated with PCB, AMOLED, `CES-693118`, magnets, and silicone foot).
- **Parametric Spec, CNC DFM, TDD & CNC Fab Pack:** **COMPLETE (100% GREEN)**.
- **OpenCASCADE `build123d` B-Rep Verification (`v0.13.0`):** **COMPLETE (`0` Interferences)**
  - Locked Design Parameters (`terminal_mcad_spec.py`): `31`
  - Exact B-Rep `.intersect()` collisions: **`0`** (4-part Terminal) / **`0`** (Coupon + Keeper)
  - Exported FOSS CAD & CNC artifacts (`MANIFOLD_SOLID_BREP` STEP, 2D CNC PDF drawings, STL, millimeter OBJ, SHA-256 verified): `31` files (zero Autodesk cloud URNs or `.f3d` archives)
  - **Note for `#31` Blender Bridge:** `build123d` `.obj` meshes export directly in **millimeters** (`+Y` rearward, `+Z` up).
  - `OWO-V3-SHL-001` (`6061-T6 Aluminum (Bead Blast #120 + Type II Matte Black Anodize)`): bbox `78.00 × 67.00 × 43.30 mm`, vol `31.310 cm³`, mass **`84.54 g`**
  - `OWO-V3-BAS-001` (`C36000 Free-Machining Brass (Bead Blast #120 + Matte Clear Lacquer)`): bbox `78.00 × 67.00 × 13.95 mm`, vol `18.849 cm³`, mass **`160.03 g`**
  - `OWO-V3-DIF-001` (`Smoky-Grey Translucent Polycarbonate (#220 Matte Bead Frost, NO gloss polish)`): bbox `76.80 × 65.80 × 2.12 mm`, vol `1.944 cm³`, mass **`2.33 g`**
  - `OWO-MAG-001` (`AISI 1018 Cold-Rolled Steel (1.00 mm Laser + R1.0 90 deg Bend + 5-10 um Electroless Ni)`): bbox `45.00 × 7.50 × 7.90 mm`, vol `0.450 cm³`, mass **`3.54 g`**
  - `OWO-V3-COUPON-001` (`HP PA12 (MJF) or PLA/PETG (Gate 1 #22 ~$10 bench pull/pogo coupon)`): bbox `54.00 × 22.00 × 22.00 mm`, vol `13.428 cm³`, mass **`13.56 g`**
