# Locked `ADR-0009` LEGO `2×2` Cyberdeck Wedge Pro & `2×1` `OwO Pad` — Step-by-Step Hardware Assembly Guide

**Revision:** Locked `ADR-0009` v1 Production Design (`80.0 × 80.0 × 76.0 mm` `2×2` Terminal + `80.0 × 40.0 × 20.0 mm` `2×1` Pad → exact `2×3` `80.0 × 120.0 mm` docked monolith; `PCBWay 3-Axis CNC DFM 9.2 / 10`; `~160–168 cm³` Sealed Acoustic Chamber)  
**Estimated Hand Assembly Time:** **`~12–15 min / unit`** (complete `OwO Terminal` + `OwO Pad` gift pair)  
**Total Unique Mechanical Parts / Sub-Assemblies:** **`29` unique parts** (`49` total hand-assembled physical pieces)  
**Skill Level:** Beginner-friendly zero-solder modular gift kit — **zero soldering required** (both 4-layer ENIG PCBs arrive PCBWay turnkey SMT-populated; only `JST-PH`, `FH35C-45S` ZIF, 5-pin hot-swap MX switches, gaskets/foams, and Torx fasteners are assembled by hand).

---

## Visual Blowout Index (`Blender 5.2.1 LTS`, Cycles `METAL` GPU, `AgX - Medium High Contrast`)

1. **[`01-full-blowout.png`](./01-full-blowout.png)** — **Full Hero Isometric Blowout:** Complete studless `2×2` (`80 × 80 × 76 mm`) **OwO Terminal** and `2×1` (`80 × 40 × 20 mm`) **OwO Pad** exploded vertically in cleanly separated zero-overlap tiers with dashed brass fastener rods and cyan display/switch alignment guides.
2. **[`02-step1-base-acoustics.png`](./02-step1-base-acoustics.png)** — **Step 1: Weighted Base, Diffuser Rim & `~160–168 cm³` Acoustic Assembly:** Recessed `72 × 72 mm` silicone foot, `4× M2.5` Torx countersunk screws, `5.0 mm` `C36000` satin-brass Weighted Base, hollow `2.5 mm` smoky PC Diffuser Rim (`78.8 × 78.8 mm`, `0.6 mm` inset), `2.0 mm` isolation bulkhead (`Z = 14.5..16.5 mm`) + EPDM O-ring + wire grommet, `Dayton Audio DMA58-PR` (`56 × 56 mm`, `Y = 18.5..74.5 mm`), and rear-firing `Dayton Audio DMA45-4` (`46 × 46 × 26.1 mm`, `Z = 47.0 mm`).
3. **[`03-step2-motherboard-dock.png`](./03-step2-motherboard-dock.png)** — **Step 2: `72.0 × 72.0 mm` Single Modular Motherboard & Keyed Magnetic Pogo Dock:** Elevated close-up of the 4-layer emerald FR-4 motherboard (`ESP32-S3-WROOM-1-N16R8` with gold meander antenna aligned to `-X` Diffuser Rim, `USB2514B` + `24 MHz` xtal, `CP2102N` + `2× MMBT3904`, `MAX98357A` + `470 µF` cap + `JST-PH`, `LM27762`, `TPS562201` + `4×4` inductor, `3× TPS2553`, `TPS7A2033`, `3× USBLC6`, `SN74LV1T34`, `TI DRV5032` Hall sensor directly behind left `X = -16.5 mm` magnet, `6× SK6812MINI-E`, `2×` rear `GCT USB4105` at `X = ±14.0 mm, Z = 12.6 mm`, `Hirose FH35C-45S` ZIF, front `Mill-Max 829` spring pogo header at `X = 0, Z = 14.8 mm`, and keyed `2× Ø6×3 mm` N52 magnets at `X = ±16.5 mm`).
4. **[`04-step3-shell-display.png`](./04-step3-shell-display.png)** — **Step 3: Pure `45.0°` Studless LEGO CNC Shell & `2.41"` AMOLED Lamination:** Monolithic bead-blasted matte-black 6061-T6 aluminum `2×2` `45.0°` slope shell (`20 mm` front skirt, pure unbroken `45.0°` slope, `24 mm` flat top crown, `0.50 mm` LEGO chamfers, `R1.2 mm` vertical corners — zero studs, zero flank ribs) lowering onto the chassis, while the `2.41"` BOE `B024JMV-N50-6DP0` bare AMOLED (`51.56 × 38.72 × 0.90 mm`) + gold-copper static FPC tail, VHB perimeter gasket, and flush dark optical cover glass laminate into `Y = [24.38, 51.76], Z = [44.38, 71.76]`.
5. **[`05-step4-owo-pad-blowout.png`](./05-step4-owo-pad-blowout.png)** — **Step 4: Exact `2×1` (`80 × 40 × 20 mm`) `OwO Pad` Zero-Overlap Rear-Bay Blowout:** Rear-left 3/4 exploded view proving zero XY/Z overlaps across the `13.0 mm` rear bay on the `74.0 × 34.5 mm` PCB: standalone rear `GCT USB4105` USB-C (`X = -26.0, Z = 10.0 mm`), keyed `2× Ø6×3 mm` N52 magnets (`X = ±16.5, Z = 14.8 mm`), flush gold `Mill-Max 399` 4-pin targets (`X = 0, Z = 14.8 mm`), `RP2040` (`X = +12, Y = -10`), `GD25Q16ETIGR` (`X = +24`), `12 MHz` xtal (`X = +4.5`), `TPS2116` + `TS3USB221A` + `2× USBLC6` (left-rear bay), `TPS7A2033` + `SN74LV1T34` (right wing), and `3×` underside `Kailh CPG151101S11` hot-swap sockets (`Y_keys = -22.5 mm`), topped by rear-cleared `1.5 mm` matte-black FR-4 plate + Poron foam, `3× TTC Silent Bluish White V2` switches, studless `2×1` CNC aluminum shell, and `3×` sculpted blank matte-black XDA PBT keycaps (`Z = 28.2 mm`).
6. **[`06-step5-final-dock.png`](./06-step5-final-dock.png)** — **Step 5: Final Assembled `2×2` Terminal & `2×1` Pad Magnetic Snap-Dock:** Finished `80 × 80 × 76 mm` Terminal and `80 × 40 × 20 mm` Pad hovering `20 mm` apart along twin cyan magnetic alignment guides (`X = ±16.5 mm`), ready to snap flush into the exact `2×3` (`80 × 120 mm`) monolith with zero desk cables.

---

## Visual Part-Color Key (Matches All 6 Renders)

| Visual Color / Finish | Material / Component |
|---|---|
| **Bead-Blasted Matte Black (`#16181C`)** | CNC 6061-T6 anodized aluminum studless LEGO shells (`2×2` Terminal & `2×1` Pad), sculpted 1U XDA PBT keycaps |
| **Satin Champagne Brass** | CNC `C36000` Weighted Bases (`5.0 mm` Terminal / `3.5 mm` Pad), `DMA58-PR` center tuned mass weight |
| **Smoky Translucent Cyan → Amber Rim** | Machined smoky polycarbonate Diffuser Rims (`2.5 mm` Terminal / `2.2 mm` Pad, `0.60 mm` inset) lit by `SK6812MINI-E` LEDs |
| **Emerald Matte Green + Gold ENIG Pads** | 4-layer FR-4 PCBAs (`72.0 × 72.0 mm` Terminal Single Motherboard & `74.0 × 34.5 mm` `OwO Pad` Hot-Swap PCB) |
| **Brushed Silver Metal** | `ESP32-S3-WROOM-1-N16R8` RF shield can, `24 MHz` / `12 MHz` crystals, `470 µF` polymer cap can, `GCT USB4105` USB-C shells, SS 304 Torx screws |
| **Bright Mirror Nickel** | `Ø6.0 × 3.0 mm` N52 neodymium dock magnets (`X = ±16.5 mm`, `2×` Terminal + `2×` Pad), `DMA45-4` neodymium motor pot |
| **Gleaming Gold** | `Mill-Max 829` spring pogo pins, `Mill-Max 399` flush target pads, `ESP32` meander PCB antenna, `FH35C` ZIF contacts, MX switch pins, ENIG recovery pads |
| **Warm Amber-Copper / Metallic Copper** | BOE `B024JMV-N50-6DP0` static 45-pin Kapton FPC flex tail (`~34 mm` drop), `DMA45-4` voice coil & center dust cap |
| **Slate-Gray Machined Metal** | Sealed Acoustic Isolation Bulkhead (`Z = 14.5..16.5 mm`), `4 × 4 mm` shielded ferrite buck inductor |
| **Satin-Black Elastomer / Foam** | EPDM perimeter O-ring face seal, `DMA45-4` & `DMA58-PR` flange gaskets, silicone wire grommet, recessed silicone desk feet, Poron bottom & plate foams |
| **Cream-Beige LCP Plastic** | `Hirose FH35C-45S` 45-pin ZIF housing, `2-pin JST-PH` speaker header |
| **Crystal-Clear Top + Pastel Bluish-White Stem** | `TTC Silent Bluish White V2` quiet tactile 5-pin MX hot-swap switches |
| **Dashed Brass / Cyan Guide Rods** | Assembly explosion axes (`Brass` = Torx fastener/stack axes & pogo centerline; `Cyan` = `X = ±16.5 mm` keyed magnets, `45.0°` AMOLED normal, PR & MX switch axes) |

---

## Bench Tools & Consumables

- **T8 Torx precision driver** (`M2.5` Terminal base & internal fasteners; `0.25–0.35 N·m` torque driver recommended)
- **T6 Torx precision driver** (`M2.0` `OwO Pad` base fasteners; `0.18–0.22 N·m`)
- **ESD-safe angled tweezers** (for seating the `FH35C-45S` 45-pin FPC tail & `JST-PH` speaker plug)
- **99% IPA + lint-free microfiber cloth** (prep CNC `45.0°` display pocket & optical cover glass before lamination)
- **Small silicone squeegee / clean gloved thumb** (bubble-free VHB & optical cover glass seating)
- **Magnetic polarity checker or spare N52 reference magnet** (verify opposite-pole keying before pressing `X = ±16.5 mm` magnets)

---

## Complete Fastener & Unique Mechanical Part Manifest (`29` Unique Parts / `49` Total Pieces)

### A. Fasteners, Magnets & Acoustic Seals

| # | Part Description | Qty | Spec / Size | Location | Target Torque / Note |
|---:|---|---:|---|---|---|
| 16 | Shared N52 Alignment Magnets | 4 | `Ø6.0 × 3.0 mm` Nickel N52 | 2× Terminal Front + 2× Pad Rear (`X = ±16.5, Z = 14.8 mm`) | **Keyed polarity:** Terminal `N`-Left / `S`-Right; Pad `S`-Left / `N`-Right |
| 17 | Base Countersunk Screws (Terminal) | 4 | `M2.5 × 8 mm` SS 304, T8 Torx | Terminal Brass Base → Upper Shell (`X = ±32, Y = 8/72 mm`) | `0.30 N·m` (X-pattern, concealed under silicone foot) |
| 18 | Internal PCB & Bulkhead Screws | 8 | `M2.5 × 5 mm` SS 304, Pan-Head T8 | 4× Motherboard + 4× Isolation Bulkhead | `0.25 N·m` (even EPDM O-ring compression) |
| 29 | Base Countersunk Screws (`OwO Pad`) | 4 | `M2.0 × 6 mm` SS 304, T6 Torx | Pad Brass Base → Upper Shell (`X = ±34, Y = -33.2/-13.0 mm`) | `0.20 N·m` (X-pattern, concealed under silicone foot) |
| 6 | EPDM Perimeter O-Ring Face Seal | 1 | `Ø1.65 mm` cord, Shore 70A EPDM | Bulkhead top sealing groove (`Z = 16.5 mm`) | Seat dry & twist-free; verify 100% perimeter seal |
| 7 | Silicone Wire Pass-Through Grommet | 1 | `Ø5.4 mm` OD / `Ø2.0 mm` ID | Bulkhead `JST-PH` lead cutout (`X = +24.5, Y = 30.0`) | Optional dab of neutral-cure RTV silicone for 100% airtightness |
| 14 | Display Perimeter VHB Mounting Gasket | 1 | `0.30 mm` 3M `4905`/black VHB | CNC `45.0°` pocket (`52.16 × 39.32 × 0.65 mm`) | Peel liner only after 5-second USB-C OLED dry-test |

### B. Complete 1-to-1 Numbered Parts Tally (`29` Unique / `49` Physical Pieces)

| # | Sub-Assembly / Part | Qty | Key `ADR-0009` Spec |
|---:|---|---:|---|
| 1 | Terminal Recessed Silicone Foot Pad | 1 | `72.0 × 72.0 × 1.0 mm`, matte-black Shore 60A |
| 2 | Terminal CNC Satin-Brass Weighted Base | 1 | `80.0 × 80.0 × 5.0 mm`, `C36000` brass, `R1.2` corners, `0.8/0.5` chamfers |
| 3 | Terminal Smoky PC Diffuser Rim | 1 | `78.8 × 78.8 × 2.5 mm`, `0.60 mm` inset (`Z = 6.0..8.5 mm`) |
| 4 | Terminal Single Modular Motherboard PCBA | 1 | `72.0 × 72.0 × 1.6 mm`, 4-layer emerald ENIG, turnkey SMT |
| 5 | Terminal Acoustic Isolation Bulkhead Plate | 1 | `73.6 × 68.0 × 2.0 mm` (`Z = 14.5..16.5 mm`), `Ø45 mm` PR cutout |
| 6 | Terminal EPDM Perimeter O-Ring Face Seal | 1 | `Ø1.65 mm` cord sealing `~160–168 cm³` chamber |
| 7 | Terminal Silicone Speaker-Wire Grommet | 1 | Airtight pass-through for `JST-PH` speaker lead |
| 8 | `Dayton Audio DMA45-4` Driver + EPDM Gasket | 1 | `46.0 × 46.0 × 26.1 mm`, rear-firing centered at `Z = 47.0 mm` |
| 9 | `Dayton Audio DMA58-PR` Passive Radiator + Gasket | 1 | `56.0 × 56.0 mm`, centered at `Y = 46.5 mm` (`Y = 18.5..74.5 mm`) |
| 10 | 2-Wire Twisted `JST-PH` Speaker Lead Harness | 1 | Red/black silicone twisted pair w/ 2-pin `JST-PH` plug |
| 11 | Terminal Studless `2×2` `45.0°` CNC Upper Shell | 1 | `80.0 × 80.0 × 76.0 mm`, bead-blasted matte-black 6061-T6 (`9.2/10` DFM) |
| 12 | Rear Acoustic Mesh Scrim | 1 | Matte-black woven acoustic cloth inside 20-slot rear grille |
| 13 | `2.41"` BOE `B024JMV-N50-6DP0` Bare AMOLED | 1 | `51.56 × 38.72 × 0.90 mm`, `600×450` 4:3 + static 45-pin Kapton FPC |
| 14 | Display Perimeter VHB Mounting Gasket | 1 | `0.30 mm` die-cut black VHB frame |
| 15 | Flush Dark Optical Cover Glass | 1 | `51.56 × 38.72 × 0.52 mm` (`Y = [24.38, 51.76], Z = [44.38, 71.76]`) |
| 16 | Shared `Ø6.0 × 3.0 mm` Nickel N52 Magnets | 4 | `2×` Terminal (`X = ±16.5`) + `2×` Pad (`X = ±16.5`), opposite-pole keyed |
| 17 | `M2.5 × 8 mm` SS 304 Torx Countersunk Screws | 4 | T8 Terminal base-to-shell fasteners |
| 18 | `M2.5 × 5 mm` SS 304 Torx Pan-Head Screws | 8 | T8 internal Motherboard (`4×`) & Bulkhead (`4×`) fasteners |
| 19 | `OwO Pad` Recessed Silicone Foot Pad | 1 | `72.0 × 32.0 × 1.5 mm` (recessed `0.5 mm` → `1.0 mm` desk gap) |
| 20 | `OwO Pad` CNC Satin-Brass Weighted Base | 1 | `80.0 × 40.0 × 3.5 mm`, `C36000` brass, `Z = 3.7 mm` milled interior pocket |
| 21 | `OwO Pad` Smoky PC Diffuser Rim | 1 | `78.8 × 38.8 × 2.2 mm`, `0.60 mm` inset (`Z = 4.5..6.7 mm`) |
| 22 | `OwO Pad` 4-Layer Hot-Swap PCBA | 1 | `74.0 × 34.5 × 1.6 mm` (`Z = 6.80..8.40 mm`), turnkey SMT + `3× Kailh` |
| 23 | `OwO Pad` Poron Bottom Acoustic Foam | 1 | `1.25 mm` die-cut Poron (`Z = 3.70..4.95 mm`, beneath `Kailh` sockets) |
| 24 | `OwO Pad` Poron Plate Acoustic Foam | 1 | `3.50 mm` die-cut Poron (`Z = 8.40..11.90 mm`, cleared for `13 mm` rear bay) |
| 25 | `OwO Pad` `1.5 mm` Matte-Black FR-4 Switch Plate | 1 | `73.6 × 24.4 × 1.5 mm` (`Z = 11.90..13.40 mm`, rear-cleared at `Y = -11.0`) |
| 26 | `TTC Silent Bluish White V2` 5-Pin MX Switches | 3 | Quiet tactile, clear PC top + pastel bluish-white stem (`Y_keys = -22.5 mm`) |
| 27 | `OwO Pad` Studless `2×1` CNC Upper Shell | 1 | `80.0 × 40.0 × 20.0 mm`, bead-blasted matte-black 6061-T6 (`R1.2`, `0.50` chamfers) |
| 28 | Sculpted Blank Matte-Black 1U XDA PBT Keycaps | 3 | `18.1 × 18.1 × 8.58 mm`, rim top `Z = 28.20 mm` |
| 29 | `M2.0 × 6 mm` SS 304 Torx Countersunk Screws | 4 | T6 `OwO Pad` base-to-shell fasteners |

*(Totals: `29` unique parts; `23 × 1 + 4 + 4 + 8 + 3 + 3 + 4 = 49` physical pieces.)*

---

## Step-by-Step Build Instructions (`~12–15 min / unit`)

### Step 1 — Terminal Weighted Base, Diffuser Rim & `~160–168 cm³` Acoustic Sub-Assembly (`~3.0 min`)
*Reference: [`02-step1-base-acoustics.png`](./02-step1-base-acoustics.png)*

1. **Prep the `2×2` Weighted Base:** Place the `80.0 × 80.0 × 5.0 mm` `C36000` satin-brass **Weighted Base** pocket-side up on an ESD mat. Leave the recessed `72 × 72 mm` silicone foot off until Step 3 closes the shell so the `4× M2.5` countersinks stay open.
2. **Seat the Diffuser Rim:** Drop the hollow `78.8 × 78.8 × 2.5 mm` smoky polycarbonate **Diffuser Rim** cleanly onto the `0.60 mm` top reveal shelf of the brass base (`Z = 6.0..8.5 mm`).
3. **Prepare the `2.0 mm` Isolation Bulkhead & EPDM Seals (`Z = 14.5..16.5 mm`):**
   - Press the black **EPDM perimeter O-ring** dry and twist-free into the bulkhead's top perimeter groove.
   - Press the **silicone wire grommet** into the pass-through bore at `(+24.5, 30.0)` directly above the motherboard's `JST-PH` speaker header.
4. **Mount `DMA58-PR` Passive Radiator & Rear-Firing `DMA45-4` Active Driver:**
   - Center the `56.0 × 56.0 mm` **`Dayton Audio DMA58-PR`** (with closed-cell EPDM flange gasket) over the `Ø45 mm` bulkhead opening at `Y = 46.5 mm` (`Y ∈ [18.5, 74.5] mm`); torque its 4 corner screws evenly in an X-pattern (`0.22 N·m`).
   - Seat the `46.0 × 46.0 × 26.1 mm` **`Dayton Audio DMA45-4`** active driver's EPDM flange gasket cleanly for rear-firing orientation at `Z = 47.0 mm` (flange `Z = 24.0..70.0 mm`, `+3.5 mm` clear of inner roof and `+3.5 mm` clear of `DMA58-PR` full `7.0 mm` `Xmech`), and route its twisted red/black `JST-PH` harness down through the silicone bulkhead grommet.
   - **Airtight Acoustic Check:** Gently push the `DMA45-4` cone ~1 mm inward — the `DMA58-PR` diaphragm should visibly bulge outward and hold briefly before relaxing. Any audible hiss means re-seat an EPDM gasket now.

---

### Step 2 — `72.0 × 72.0 mm` Single Modular Motherboard & Keyed Magnetic Pogo Dock (`~2.5 min`)
*Reference: [`03-step2-motherboard-dock.png`](./03-step2-motherboard-dock.png)*

1. **Verify `X = ±16.5 mm` Keyed N52 Magnet Polarity (CRITICAL):** Before lowering the motherboard, verify both front `Ø6.0 × 3.0 mm` nickel N52 magnets at `X = ±16.5 mm, Z = 14.8 mm`:
   - **Terminal Left (`X = -16.5 mm`):** **North (`N`)** facing outward (`-Y`), aligned directly in front of the **`TI DRV5032`** Hall-effect dock-presence switch!
   - **Terminal Right (`X = +16.5 mm`):** **South (`S`)** facing outward (`-Y`).
2. **Seat the `72.0 × 72.0 mm` Single Modular Motherboard:** Lower the emerald 4-layer ENIG PCB (`Z = 9.0..10.6 mm`) onto the 4 brass corner bosses (`X = ±32.0, Y = 8.0 / 72.0 mm`):
   - Confirm **`ESP32-S3-WROOM-1-N16R8`**'s gold meander PCB antenna aligns unobstructed toward the `-X` smoky PC **Diffuser Rim**.
   - Confirm both rear **`GCT USB4105`** stainless USB-C receptacles (`Host` at `X = -14.0`, `Hub Port 1` at `X = +14.0`, `Z = 12.6 mm`) sit square along `Y = 80.0 mm`.
   - Confirm all 4 gold plungers of the front **`Mill-Max 829-22-004`** spring pogo header (`X = 0.0, Z = 14.8 mm`) compress smoothly without binding.
3. **Fasten & Mate Speaker Harness:**
   - Drive `4× M2.5 × 5 mm` T8 pan-head screws into the brass bosses (`0.25 N·m`).
   - Plug the 2-wire **`JST-PH`** speaker lead firmly into the cream header beside `MAX98357A` and the `470 µF` polymer cap, then seat the Step 1 isolation bulkhead over the motherboard and torque `4× M2.5 × 5 mm` screws evenly (`0.25 N·m`).

---

### Step 3 — Pure `45.0°` Studless LEGO CNC Shell & `2.41"` AMOLED Lamination (`~3.5 min`)
*Reference: [`04-step3-shell-display.png`](./04-step3-shell-display.png)*

1. **Verify Rear Scrim & Lower the Studless `2×2` CNC Shell:**
   - Confirm the matte-black acoustic mesh scrim is adhered flat inside the 20-slot rear CNC grille (`Z = 30..64 mm`) of the `80.0 × 80.0 × 76.0 mm` bead-blasted 6061-T6 aluminum shell.
   - Guide the monolithic studless `45.0°` shell straight down over the `DMA45-4` driver, EPDM O-ring, Diffuser Rim, and rear USB-C receptacles. Confirm the front `Mill-Max 829` pogo pins and `X = ±16.5 mm` magnets clear the `1.0 mm` front CNC dock step (`75.0 × 9.8 mm`) freely.
2. **Torque Base Fasteners & Apply Silicone Foot:**
   - Flip onto a soft microfiber pad and drive `4× M2.5 × 8 mm` T8 Torx countersunk screws in a balanced **X-pattern** (`0.30 N·m`) to compress the EPDM O-ring uniformly around the `~160–168 cm³` acoustic chamber.
   - Peel the liner and press the recessed `72.0 × 72.0 mm` matte-black silicone foot flush into the brass base, hiding all four screws.
3. **Route Static FPC & 5-Second OLED Power-On Dry-Test:**
   - Wipe the `45.0°` CNC display pocket (`52.16 × 39.32 × 0.65 mm`, `6.00 mm` top brow / `34.48 mm` lower chin) with 99% IPA.
   - Feed the gold-copper static 45-pin Kapton FPC tail of the **`2.41"` BOE `B024JMV-N50-6DP0`** bare AMOLED straight down through the pocket slot (`~34 mm` static drop) and seat fully into **`Hirose FH35C-45S-0.3SHW(50)`** using ESD tweezers; close the black back-flip latch gently until it clicks.
   - Plug USB-C into the rear **Host** port for 5 seconds: verify crisp `600×450` pure-black OLED output (`OwO 2x2 · WEDGE PRO · 168cc`) and cyan→amber Diffuser Rim glow, then unplug.
4. **Laminate VHB Gasket & Flush Optical Cover Glass:**
   - Apply the `0.30 mm` black perimeter **VHB gasket** around the pocket ledge.
   - Seat the bare AMOLED squarely, then align and roll the **`51.56 × 38.72 mm` dark optical cover glass** flush into `Y = [24.38, 51.76], Z = [44.38, 71.76]` (zero proud lip, crisp `0.30 mm` hairline reveal). Hold even finger pressure for 15 seconds.

---

### Step 4 — Exact `2×1` (`80.0 × 40.0 × 20.0 mm`) `OwO Pad` Assembly (`~3.5 min`)
*Reference: [`05-step4-owo-pad-blowout.png`](./05-step4-owo-pad-blowout.png)*

1. **Keyed N52 Magnets & `2×1` Base Stack:**
   - Verify Pad rear magnet polarity (**opposite** to Terminal) at `X = ±16.5 mm, Z = 14.8 mm`: **Pad Left (`X = -16.5 mm`) = South (`S`)**, **Pad Right (`X = +16.5 mm`) = North (`N`)** facing `+Y`.
   - Stack the `80.0 × 40.0 × 3.5 mm` `C36000` satin-brass **Weighted Base** (with `Z = 3.70 mm` milled center pocket + `1.25 mm` Poron bottom foam) and the hollow `78.8 × 38.8 × 2.2 mm` smoky PC **Diffuser Rim**.
2. **Seat the `74.0 × 34.5 mm` Zero-Overlap PCB & Rear-Cleared Switch Sandwich:**
   - Lower the emerald `1.6 mm` **`RP2040` Hot-Swap PCBA** (`Z = 6.80..8.40 mm`) onto the 4 brass bosses. Visually verify clean separation across the `13.0 mm` rear bay (`Y ∈ [-13.0, 0.0] mm`): standalone **`GCT USB4105`** USB-C (`X = -26.0, Z = 10.0 mm`), left-rear `TPS2116` + `TS3USB221A` + `2× USBLC6`, centered flush **`Mill-Max 399`** gold targets (`X = 0.0, Z = 14.8 mm`), `X = ±16.5 mm` N52 magnets, and right-rear `RP2040` (`X = +12, Y = -10`) + `12 MHz` xtal + `GD25Q16ETIGR` (`X = +24`).
   - Lay the die-cut **`3.50 mm` Poron plate foam** and rear-cleared **`1.5 mm` matte-black FR-4 switch plate** (`Z = 11.90..13.40 mm`, ending cleanly at `Y = -11.0 mm` so rear-bay hardware has zero interference) over the 3 switch positions (`Y_keys = -22.5 mm`).
3. **Install `3× TTC Silent Bluish White V2` Hot-Swap Switches:**
   - **Hot-Swap Support Rule:** Support each **underside `Kailh CPG151101S11` hot-swap socket** from underneath with a finger before pressing the switch straight down — zero risk of lifted pads.
   - Verify straight gold pins, orient LED condenser south-facing over each `SK6812MINI-E`, and snap all three switches cleanly through the FR-4 plate into the `Kailh` sockets (`19.05 mm` pitch).
4. **Close Studless `2×1` CNC Shell & Cap Keys:**
   - Lower the `80.0 × 40.0 × 20.0 mm` bead-blasted matte-black 6061-T6 upper shell (`58.50 × 19.00 mm` key well, `8.0 mm` front bezel, `10.75 mm` cheeks, `13.0 mm` solid rear bay) squarely over the switches and rear connectors.
   - Drive `4× M2.0 × 6 mm` T6 Torx countersunk screws (`0.20 N·m`) from below in an X-pattern, then press the recessed `72.0 × 32.0 × 1.5 mm` silicone foot flush into the `0.5 mm` brass base pocket.
   - Press the **`3×` sculpted blank matte-black 1U XDA PBT keycaps** (`Z = 28.20 mm` rim top) firmly onto the pastel bluish-white MX cross stems.

---

### Step 5 — Undocked Safety Check & Exact `2×3` Magnetic Snap-Dock (`~1.5 min`)
*Reference: [`06-step5-final-dock.png`](./06-step5-final-dock.png)*

1. **Undocked `0.00 V` Pogo Safety Verification:** Power **OwO Terminal** via a single USB-C cable into the rear **Host** port (`X = -14.0 mm`). Measure across Terminal's front `Mill-Max 829` `5V` and `GND` pins with `OwO Pad` >30 mm away — **`TI DRV5032` + `TPS2553` must hold front pogo pins at `0.00 V`**.
2. **Standalone Detached `OwO Pad` Check:** Plug USB-C briefly into `OwO Pad`'s rear standalone port (`X = -26.0, Z = 10.0 mm`). Confirm QMK/Vial WebHID enumeration, all 3 quiet tactile keys, and per-key/rim RGB response, then unplug.
3. **Zero-Cable Magnetic Snap-Dock (`2×2` + `2×1` → Exact `2×3` `80 × 120 mm` Monolith):** Slide `OwO Pad` within `~20 mm` of Terminal's flush `20.0 mm` vertical front skirt along the twin keyed N52 magnet axes (`X = ±16.5 mm`). Let the magnets draw the Pad smoothly into the `1.0 mm` CNC alignment step until it clicks flush with a `0.00 mm` height step:
   - `DRV5032` senses the Pad's `S`-pole left magnet and enables Hub Port 4 `5V` in `<5 ms`.
   - `OwO Pad` auto-enumerates on Hub Port 4 over `Mill-Max 829/399` with zero extra desk cables.
   - Synchronized cyan→amber RGB sweeps seamlessly across both smoky PC Diffuser Rims, and the `2.41"` AMOLED displays `P04 DOCKED · READY`.
4. **Optional Web Configurator Bench Sweep:** Open the GitHub Pages **OwO Web Configurator** in Chrome/Edge (WebSerial + WebHID) and run a `DMA45-4` Foley acoustic sweep (`85 Hz` HPF active) to verify crisp bass excursion with zero buzz or air leaks.

---

## Reproducibility

- **Blowout Renderer Script:** [`hardware/blowout/r01-lego-wedge-pro/build_blowout.py`](../../../hardware/blowout/r01-lego-wedge-pro/build_blowout.py)
- **Command (`Blender 5.2.1 LTS`, Cycles `METAL` GPU, `64` samples + OpenImageDenoise, `AgX - Medium High Contrast`, `1280×720`):**
  ```bash
  /Applications/Blender.app/Contents/MacOS/Blender --background --python hardware/blowout/r01-lego-wedge-pro/build_blowout.py -- --samples 64
  ```
- **Temp Artifacts:** `/Volumes/Tabletop/.tmp/uwu-terminal/blowout-r01-lego/` (`amoled_adr0009_1200x900.png`, `adr0009_lego_blowout.blend`).
