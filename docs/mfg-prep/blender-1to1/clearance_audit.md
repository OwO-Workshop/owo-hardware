# OwO 1:1 Datasheet-Exact 3D Collision & Clearance Audit

- **Source Dimensions:** `/Volumes/Tabletop/.tmp/uwu-terminal/exact_part_dimensions.json` (100% dynamically loaded)
- **Master 3D Assembly:** `/Volumes/Tabletop/.tmp/uwu-terminal/owo_full_assembly_1to1.blend`
- **Method:** Evaluated Blender 5.2 `mathutils.bvhtree.BVHTree` mesh-to-mesh overlap + minimum-distance verification alongside exact analytical plane equations.

## 1. Rear-Firing Speaker Candidates (Variants 1–3) — Exact Clearances

| Variant & Speaker | Inner 35° Slope (Normal / Horiz) | Inner Ceiling (`H−2.5`) | Inner Flanks (`±36.5` X/side) | Rear USB-C Cutout (`Z=12.40`) | Mated `JST SM02B` (`Z=13.15`) | BVH Shell Overlaps | Verdict |
|---|---:|---:|---:|---:|---:|---:|:---:|
| **Variant 1: S1 Rear-Chime**<br>`ASE06008MR-LW150-R` | `+3.60 mm` norm (`+6.28 mm` H) | `+1.00 mm` | `+6.50 mm` | `+1.10 mm` | `+0.35 mm` (BVH `0.35 mm`) | `0` (min `1.00 mm`) | **PASS (Tight ±0.5 tol)** |
| **Variant 2: S1-Rear64**<br>`CES-702817-34L200-67` | `+2.87 mm` norm (`+5.01 mm` H) | `+2.00 mm` | `+1.50 mm` | `+2.10 mm` | `+1.35 mm` (BVH `1.35 mm`) | `0` (min `1.00 mm`) | **PASS ✅** |
| **Variant 3: S1-Rear67**<br>`CES-693118-34L200` | `+2.77 mm` norm (`+4.82 mm` H) | `+2.00 mm` | `+1.70 mm` | `+2.10 mm` | `+1.35 mm` (BVH `1.36 mm`) | `0` (min `1.00 mm`) | **PASS ✅** |

## 2. Optional Tactile Easter Eggs (`Bourns PEC11R-1215F-S0024` + `3×` Micro Tally Pipes)

| Feature / Check | Exact Coordinates (mm) | Analytical Clearance | BVH Overlaps / Min Gap | Verdict |
|---|---|---:|---:|:---:|
| **Encoder Body → Inner `35°` Slope** | `Y=20.0` (`Y_front=13.75`), `Z_top=22.30` | **`+3.50 mm` norm.** (`+4.28 mm` Z) | `0` overlaps (`2.50 mm` shell) | **PASS ✅** |
| **Knurled Brass Dial (`Ø14×5.5`) → Diffuser Rim (`Z=6.70`)** | `Z_shaft=15.90`, `Z_dial=[8.90, 22.90]` | **`+2.20 mm`** | `0` overlaps (`2.20 mm`) | **PASS ✅** |
| **Encoder Body → Nearest Rear Speaker (`CES-702817`)** | `Y_enc_rear=26.25` vs `Y_spk_front=41.50` | **`+15.25 mm`** | `0` overlaps (`17.02 mm`) | **PASS ✅** |
| **3× Tally Light Pipes (`Ø1.5 mm` straight vertical)** | `X=+31.0`, `Y=(28.8, 32.0, 35.2)`, `Z_exit=[40.17, 42.41, 44.65]` | **`+1.80 mm` behind encoder / `+5.55 mm` ahead of speaker / `+11.0 mm` above XDA keycaps** | Straight vertical to PCB `Z=8.90`, zero 2nd PCB | **PASS ✅** |

## 3. Core Pogo Dock, Brass Relief Pockets & OwO Pad Stack Checks

| Check | Exact Stack Math (mm) | Analytical Clearance | BVH Result | Verdict |
|---|---|---:|---:|:---:|
| **Co-Lowered Pogo Z Match (`829` vs `399`)** | Term `8.90 + 2.54 = 11.44` vs Pad `8.90 + 2.54 = 11.44` | **`0.00 mm` mismatch** | Flush direct-solder, zero riser PCBs | **PASS ✅** |
| **`Mill-Max 829` Tails → Terminal Brass Pocket** | Tail `Z=5.85` vs local relief floor `Z=4.20` | **`+1.65 mm`** | `0` overlaps (`1.65 mm`) | **PASS ✅** |
| **`Mill-Max 399` Tails → Pad Brass Pocket** | Tail `Z=5.70` vs Pad brass floor `Z=3.70` | **`+2.00 mm`** | Clears `1.0 mm` Poron case foam | **PASS ✅** |
| **`Kailh CPG151101S11` → Pad Brass Pocket** | Socket `Z=5.45` vs Pad brass floor `Z=3.70` | **`+1.75 mm`** | `0` overlaps (`1.75 mm`) | **PASS ✅** |
| **`ESP32-S3` Antenna → `-X` Brass RF Relief Pocket** | PCB bot `Z=7.30` vs RF floor `Z=3.50` | **`+3.80 mm`** air gap | `7.5 mm` zero-copper FR-4 keepout | **PASS ✅** |
| **Pad Rear USB-C (`X=-27.50`) → Left `Ø8` Magnet Channel** | Cutout edge `-22.70` vs channel edge `-20.58` | **`+2.12 mm`** solid 6061 web | `≥ 2.05 mm` CNC minimum met | **PASS ✅** |
