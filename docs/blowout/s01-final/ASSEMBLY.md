# Locked `ADR-0010` Speakerless `S1` Pure `02` Slim Cyberdeck Wedge & `2×1` `OwO Pad` — Step-by-Step Hardware Assembly Guide

**Revision:** Locked `ADR-0010` v1 Production Design (`78.0 × 58.0 × 47.0 mm` Speakerless `S1` Terminal + `78.0 × 40.0 × 20.0 mm` `2×1` Smooth-Top `OwO Pad` → ultra-compact `78.0 × 98.0 × 47.0 mm` docked monolith; **Coplanar `Z = 4.5–6.7 mm` RGB Light Bar**; `PCBWay 3-Axis CNC DFM 9.5 / 10`)  
**Estimated Hand Assembly Time:** **`~6–8 min / unit`** (complete `OwO Terminal S1` + `OwO Pad` gift pair)  
**Total Unique Mechanical Parts / Sub-Assemblies:** **`21` unique parts** (`37` total hand-assembled physical pieces — **zero speaker, zero passive radiator, zero acoustic bulkhead, zero EPDM O-ring, zero rear grille**)  
**Skill Level:** Beginner-friendly zero-solder modular gift kit — **zero soldering required** (both 4-layer ENIG PCBs arrive PCBWay turnkey SMT-populated; only `FH35C-45S` ZIF, 5-pin hot-swap MX switches, display VHB/glass, Poron foam, and Torx fasteners are assembled by hand).

---

## Visual Blowout Index (`Blender 5.2.1 LTS`, Cycles `METAL` GPU, `64` samples + OIDN, `AgX - Medium High Contrast`)

1. **[`01-full-blowout.png`](./01-full-blowout.png)** — **Full Hero Isometric Blowout:** Complete speakerless `S1` (`78 × 58 × 47 mm`) **OwO Terminal** and `2×1` smooth-top (`78 × 40 × 20 mm`) **OwO Pad** exploded side-by-side in cleanly separated zero-overlap tiers — illustrating how remarkably minimal and PCBWay-friendly the speakerless architecture is.
2. **[`02-step1-base-motherboard.png`](./02-step1-base-motherboard.png)** — **Step 1: Weighted Base, Coplanar Diffuser Rim & Speakerless Single Motherboard:** `4× M2.5` Torx CSK screws, recessed `70 × 50 mm` silicone foot, CNC satin-brass `C36000` Weighted Base (`3.5 mm` coplanar exterior skirt `Z = 1.0..4.5 mm` + stepped internal brass ballast rising to `Z = 6.2 mm`), coplanar `2.2 mm` smoky PC Diffuser Rim (`76.8 × 56.8 mm`, `Z = 4.5..6.7 mm`), and populated `70.0 × 48.0 mm` 4-layer emerald FR-4 motherboard with core speakerless Tier-1 silicon (`ESP32-S3-WROOM-1-N16R8` antenna facing Diffuser Rim, `USB2514B`, `CP2102N`, `LM27762DSSR`, `TPS562201` + `4×4 mm` inductor, `2× TPS2553`, `TPS7A2033`, `3× USBLC6-2SC6`, `SN74LV1T34`, `TI DRV5032` Hall sensor behind `X = -16.5 mm` magnet, `6× SK6812MINI-E`, `2×` rear `GCT USB4105` at `X = ±14.0 mm, Z = 10.5 mm`, `Hirose FH35C-45S` ZIF, front `Mill-Max 829` spring pogo header at `X = 0, Z = 14.8 mm`, and keyed `2× Ø6×3 mm` N52 magnets at `X = ±16.5 mm`).
3. **[`03-step2-shell-display.png`](./03-step2-shell-display.png)** — **Step 2: `S1` CNC Shell (`35.0°` + `6×` Flank Ribs) & `2.41"` AMOLED Lamination:** Monolithic bead-blasted matte-black 6061-T6 aluminum `S1` shell (`20 mm` front dock wall, continuous `35.0°` ramp, `19.44 mm` flat top crown, `6×` precision-milled horizontal flank ribs, clean unbroken rear wall with ONLY `2×` USB-C cutouts) lowering cleanly over the assembled base and speakerless motherboard, while the `2.41"` BOE `B024JMV-N50-6DP0` bare AMOLED (`51.56 × 38.72 × 0.90 mm`) + short copper static 45-pin FPC tail, black VHB perimeter gasket, and flush pure-`#000000` optical cover glass laminate into the `35.0°` CNC pocket.
4. **[`04-step3-owo-pad-blowout.png`](./04-step3-owo-pad-blowout.png)** — **Step 3: Detachable `2×1` Smooth-Top `OwO Pad` Full Blowout:** Rear-left 3/4 exploded view from `4× M2` Torx screws, silicone foot, coplanar `3.5 mm` satin-brass base (`Z = 1.0..4.5 mm`), and coplanar `2.2 mm` smoky PC Diffuser Rim (`76.8 × 38.8 mm`, `Z = 4.5..6.7 mm`) through the `72.0 × 34.5 mm` 4-layer `RP2040` / `GD25Q16E` / `TPS2116` / `TS3USB221A` / `3× Kailh` hot-swap PCB (standalone rear USB-C at `X = -26.0 mm`, flush gold `Mill-Max 399` targets at `X = 0`, keyed N52 magnets at `X = ±16.5 mm`), rear-cleared `1.5 mm` matte-black FR-4 switch plate + Poron plate foam, `3×` translucent bluish-white `TTC Silent Bluish White V2` switches, smooth-top CNC matte-black aluminum shell (`78 × 40 × 20 mm`), and `3×` matte-black XDA PBT keycaps (`Z = 28.20 mm`).
5. **[`05-step4-final-dock.png`](./05-step4-final-dock.png)** — **Step 4: Final Magnetic Snap-Dock (Unbroken Coplanar RGB Light Bar!):** Completed `S1` Terminal and `2×1` `OwO Pad` hovering `18 mm` apart along twin cyan magnetic alignment guides (`X = ±16.5 mm`), showcasing the laser-level **`Z = 4.5–6.7 mm`** continuous teal→amber Diffuser Rim and coplanar `3.5 mm` satin-brass plinth snapping flush into a single zero-cable `78 × 98 × 47 mm` monolith.

---

## Visual Part-Color Key (Matches All 5 Renders)

| Visual Color / Finish | Material / Component |
|---|---|
| **Bead-Blasted Matte Black (`#16181C`)** | CNC 6061-T6 anodized aluminum shells (`S1` Terminal w/ `6×` flank ribs & `2×1` smooth-top Pad), sculpted 1U XDA PBT keycaps |
| **Satin Champagne Brass** | Coplanar CNC `C36000` Weighted Bases (`3.5 mm` exterior skirt on BOTH units + stepped internal ballast inside Terminal) |
| **Smoky Translucent Cyan → Amber Rim** | Coplanar `2.2 mm` machined smoky polycarbonate Diffuser Rims (`Z = 4.5..6.7 mm`, `0.60 mm` inset) lit by `SK6812MINI-E` LEDs |
| **Emerald Matte Green + Gold ENIG Pads** | 4-layer FR-4 PCBAs (`70.0 × 48.0 mm` Speakerless Terminal Motherboard & `72.0 × 34.5 mm` `OwO Pad` Hot-Swap PCB) |
| **Brushed Silver Metal** | `ESP32-S3-WROOM-1-N16R8` RF shield can, `24 MHz` / `12 MHz` crystals, `GCT USB4105` USB-C receptacles, SS 304 Torx screws |
| **Bright Mirror Nickel** | Shared `Ø6.0 × 3.0 mm` N52 neodymium dock magnets (`X = ±16.5 mm`, `2×` Terminal + `2×` Pad) |
| **Gleaming Gold** | `Mill-Max 829` spring pogo pins, `Mill-Max 399` flush target pads, `ESP32` meander PCB antenna, `FH35C` ZIF contacts, MX switch pins, ENIG bench recovery pads |
| **Warm Amber-Copper** | BOE `B024JMV-N50-6DP0` short static 45-pin Kapton FPC flex tail (`~18 mm` direct fold into `FH35C` ZIF) |
| **Charcoal Ferrite / Epoxy Black** | `4 × 4 mm` buck inductor, Tier-1 QFN/WSON/SOT-23 ICs (`USB2514B`, `CP2102N`, `RP2040`, `LM27762`, `TPS562201`, `TPS2553`, `DRV5032`), `Kailh` hot-swap sockets |
| **Satin-Black Elastomer / Foam** | Recessed silicone desk feet (`Z = 0.0..1.0 mm`), `3.5 mm` Poron plate foam, `0.30 mm` black display perimeter VHB gasket |
| **Cream-Beige LCP Plastic** | `Hirose FH35C-45S-0.3SHW(50)` 45-pin `0.3 mm` pitch ZIF display connector |
| **Crystal-Clear Top + Pastel Bluish-White Stem** | `TTC Silent Bluish White V2` quiet tactile 5-pin MX hot-swap switches |
| **Dashed Brass / Cyan Guide Rods** | Assembly explosion axes (`Brass` = Torx fastener/stack axes & pogo centerline; `Cyan` = `X = ±16.5 mm` keyed magnets, `35.0°` AMOLED normal & MX switch axes) |

---

## Bench Tools & Consumables

- **T8 Torx precision driver** (`M2.5` Terminal base & motherboard fasteners; `0.25–0.30 N·m`)
- **T6 Torx precision driver** (`M2.0` `OwO Pad` base fasteners; `0.18–0.22 N·m`)
- **ESD-safe angled tweezers** (for seating the `FH35C-45S` 45-pin FPC tail)
- **99% IPA + lint-free microfiber cloth** (clean CNC `35.0°` display pocket & optical cover glass before lamination)
- **Magnetic polarity checker or spare N52 reference magnet** (verify opposite-pole keying on `X = ±16.5 mm` magnets)

---

## Fastener & Unique Part Manifest (`21` Unique Parts / `37` Total Pieces)

### A. Exact Fastener, Magnet & Adhesive List

| # | Part Description | Qty | Spec / Size | Location | Target Torque / Note |
|---:|---|---:|---|---|---|
| 9 | Terminal Base CSK Screws | 4 | `M2.5 × 8 mm` SS 304, T8 Torx CSK | Terminal Brass Base → `S1` Shell (`X = ±30.5, Y = 10/50 mm`) | `0.30 N·m` (X-pattern, concealed under silicone foot) |
| 10 | Terminal Motherboard Screws | 4 | `M2.5 × 4 mm` SS 304, T8 Pan-Head | Motherboard → Brass Base corner standoffs | `0.22 N·m` (snug on ENIG mounting rings) |
| 21 | `OwO Pad` Base CSK Screws | 4 | `M2.0 × 6 mm` SS 304, T6 Torx CSK | Pad Brass Base → Pad Shell (`X = ±33.0, Y = -33.2/-13.0 mm`) | `0.20 N·m` (X-pattern, concealed under silicone foot) |
| 11 | Shared N52 Alignment Magnets | 4 | `Ø6.0 × 3.0 mm` Nickel N52 | 2× Terminal Front + 2× Pad Rear (`X = ±16.5, Z = 14.8 mm`) | **Keyed polarity:** Terminal `N`-Left / `S`-Right; Pad `S`-Left / `N`-Right |
| 7 | Display Perimeter VHB Gasket | 1 | `0.30 mm` die-cut black VHB | `35.0°` CNC display pocket (`52.16 × 39.32 mm`) | Peel liner only after 5-second USB-C OLED dry-test |

### B. Complete 1-to-1 Parts Tally (`21` Unique / `37` Physical Pieces)

| # | Sub-Assembly / Part | Qty | Key `ADR-0010` Spec |
|---:|---|---:|---|
| 1 | Terminal Recessed Silicone Foot Pad | 1 | `70.0 × 50.0 × 1.45 mm` (`0.45 mm` recess → `1.0 mm` desk gap) |
| 2 | Terminal CNC Satin-Brass Weighted Base | 1 | `78.0 × 58.0 mm`, `3.5 mm` coplanar exterior skirt (`Z = 1.0..4.5`) + stepped internal ballast (`Z = 6.2`) |
| 3 | Terminal Coplanar Smoky PC Diffuser Rim | 1 | `76.8 × 56.8 × 2.2 mm`, `0.60 mm` inset (`Z = 4.5..6.7 mm`) |
| 4 | Terminal Speakerless Single Motherboard PCBA | 1 | `70.0 × 48.0 × 1.6 mm` (`Z = 7.3..8.9 mm`), 4-layer emerald ENIG, turnkey SMT |
| 5 | Terminal `S1` `35.0°` CNC Aluminum Upper Shell | 1 | `78.0 × 58.0 × 47.0 mm`, matte-black 6061-T6, `6×` flank ribs, unbroken rear wall w/ `2×` USB-C |
| 6 | `2.41"` BOE `B024JMV-N50-6DP0` Bare AMOLED | 1 | `51.56 × 38.72 × 0.90 mm`, `600×450` 4:3 + short static 45-pin Kapton FPC |
| 7 | Display Perimeter VHB Mounting Gasket | 1 | `0.30 mm` die-cut black VHB frame |
| 8 | Flush Pure-`#000000` Optical Cover Glass | 1 | `51.56 × 38.72 × 0.50 mm` centered on `35.0°` ramp (`4.18 mm` top/bot margin) |
| 9 | `M2.5 × 8 mm` SS 304 Torx CSK Screws | 4 | T8 Terminal base-to-shell fasteners |
| 10 | `M2.5 × 4 mm` SS 304 Torx Pan-Head Screws | 4 | T8 Terminal motherboard-to-brass-standoff fasteners |
| 11 | Shared `Ø6.0 × 3.0 mm` Nickel N52 Magnets | 4 | `2×` Terminal (`X = ±16.5`) + `2×` Pad (`X = ±16.5`), opposite-pole keyed |
| 12 | `OwO Pad` Recessed Silicone Foot Pad | 1 | `70.0 × 32.0 × 1.45 mm` (`0.45 mm` recess → `1.0 mm` desk gap) |
| 13 | `OwO Pad` CNC Satin-Brass Weighted Base | 1 | `78.0 × 40.0 × 3.5 mm`, coplanar `Z = 1.0..4.5 mm`, milled `Z = 3.7 mm` pocket |
| 14 | `OwO Pad` Coplanar Smoky PC Diffuser Rim | 1 | `76.8 × 38.8 × 2.2 mm`, `0.60 mm` inset (`Z = 4.5..6.7 mm`) |
| 15 | `OwO Pad` 4-Layer `RP2040` Hot-Swap PCBA | 1 | `72.0 × 34.5 × 1.6 mm` (`Z = 6.80..8.40 mm`), turnkey SMT + `3× Kailh` sockets |
| 16 | `OwO Pad` Poron Plate Acoustic Foam | 1 | `64.0 × 20.0 × 3.5 mm` die-cut Poron (`Z = 8.50..11.80 mm`) |
| 17 | `OwO Pad` `1.5 mm` Matte-Black FR-4 Switch Plate | 1 | `71.6 × 24.4 × 1.5 mm` (`Z = 11.90..13.40 mm`, rear-cleared at `Y = -11.0 mm`) |
| 18 | `TTC Silent Bluish White V2` 5-Pin MX Switches | 3 | Quiet tactile, clear PC top + pastel bluish-white stem (`Y_keys = -22.5 mm`) |
| 19 | `OwO Pad` Smooth-Top `2×1` CNC Upper Shell | 1 | `78.0 × 40.0 × 20.0 mm`, bead-blasted matte-black 6061-T6 (`58.5 × 19.0 mm` key well) |
| 20 | Sculpted Blank Matte-Black 1U XDA PBT Keycaps | 3 | `18.1 × 18.1 × 8.58 mm`, rim top `Z = 28.20 mm` |
| 21 | `M2.0 × 6 mm` SS 304 Torx CSK Screws | 4 | T6 `OwO Pad` base-to-shell fasteners |

*(Totals: `21` unique parts; `15 × 1 + 4 + 4 + 4 + 3 + 3 + 4 = 37` physical pieces — **8 fewer unique parts and 12 fewer pieces** than acoustic builds!)*

---

## Step-by-Step Zero-Solder Build Instructions (`~6–8 min / unit`)

### Step 1 — Weighted Base, Coplanar Diffuser Rim & Speakerless Motherboard (`~1.5 min`)
*Reference: [`02-step1-base-motherboard.png`](./02-step1-base-motherboard.png)*

1. **Prep Weighted Base & Coplanar Diffuser Rim:** Place the `78.0 × 58.0 mm` satin-brass **Weighted Base** stepped-ballast side up on an ESD mat (keep the `70 × 50 mm` silicone foot off until Step 2 closes the shell). Drop the hollow `76.8 × 56.8 × 2.2 mm` smoky polycarbonate **Diffuser Rim** cleanly around the stepped internal brass ballast onto the laser-level `Z = 4.5 mm` reveal ledge.
2. **Verify `X = ±16.5 mm` Keyed N52 Magnet Polarity (CRITICAL):** Before mounting the board, confirm both front `Ø6.0 × 3.0 mm` nickel N52 magnets at `X = ±16.5 mm, Z = 14.8 mm`:
   - **Terminal Left (`X = -16.5 mm`):** **North (`N`)** facing outward (`-Y`), directly ahead of the **`TI DRV5032`** Hall-effect dock sensor.
   - **Terminal Right (`X = +16.5 mm`):** **South (`S`)** facing outward (`-Y`).
3. **Mount the `70.0 × 48.0 mm` Speakerless Motherboard (`Z = 7.3..8.9 mm`):**
   - Seat the emerald 4-layer ENIG PCB onto the 4 brass corner standoffs (`X = ±30.5, Y = 10 / 50 mm`). Confirm the **`ESP32-S3-WROOM-1-N16R8`** gold meander antenna faces the `-X` Diffuser Rim, both rear **`GCT USB4105`** receptacles sit square at `X = ±14.0 mm, Z = 10.5 mm`, and all 4 gold plungers of the front **`Mill-Max 829`** spring pogo header move smoothly.
   - Drive `4× M2.5 × 4 mm` T8 pan-head screws (`0.22 N·m`) — done! No acoustic bulkhead, no speaker leads, no O-rings to fuss with.

---

### Step 2 — `S1` CNC Shell (`35.0°` + Flank Ribs) & `2.41"` AMOLED Lamination (`~2.0 min`)
*Reference: [`03-step2-shell-display.png`](./03-step2-shell-display.png)*

1. **Lower `S1` CNC Upper Shell & Fasten Base:**
   - Guide the monolithic `78.0 × 58.0 × 47.0 mm` matte-black 6061-T6 aluminum shell straight down over the motherboard and Diffuser Rim until it seats flush at `Z = 6.7 mm`. Confirm the clean unbroken rear wall aligns cleanly around the `2×` stainless USB-C ports and the front `Mill-Max 829` pogo + magnets clear the `1.0 mm` CNC dock step.
   - Flip onto a microfiber cloth, drive `4× M2.5 × 8 mm` T8 Torx CSK screws in an X-pattern (`0.30 N·m`), and press the recessed `70 × 50 mm` silicone foot flush into the brass base pocket.
2. **Seat Short Static FPC & 5-Second OLED Dry-Test:**
   - Wipe the `35.0°` CNC display pocket (`52.16 × 39.32 mm`) with 99% IPA.
   - Feed the short `~18 mm` copper-gold static 45-pin Kapton FPC of the **`2.41"` BOE `B024JMV-N50-6DP0`** bare AMOLED straight through the pocket slot into **`Hirose FH35C-45S`** with ESD tweezers and gently click the black latch shut.
   - Plug USB-C into the rear **Host** port (`X = -14.0 mm`) for 5 seconds: verify crisp pure-`#000000` `OwO S1 · SLIM 35°` OLED pixels and cyan→amber Diffuser Rim glow, then unplug.
3. **Laminate VHB Gasket & Flush Optical Cover Glass:**
   - Lay the `0.30 mm` black perimeter **VHB gasket** cleanly around the pocket step, seat the bare AMOLED squarely, and roll the **`51.56 × 38.72 mm` optical cover glass** flush into the `35.0°` bezel. Apply uniform finger pressure for 15 seconds.

---

### Step 3 — Detachable `2×1` Smooth-Top `OwO Pad` Assembly (`~2.5 min`)
*Reference: [`04-step3-owo-pad-blowout.png`](./04-step3-owo-pad-blowout.png)*

1. **Keyed N52 Magnets & Coplanar Base Stack:**
   - Verify Pad rear magnet polarity (**opposite** to Terminal) at `X = ±16.5 mm, Z = 14.8 mm`: **Pad Left (`X = -16.5 mm`) = South (`S`)**, **Pad Right (`X = +16.5 mm`) = North (`N`)** facing `+Y`.
   - Stack the `78.0 × 40.0 × 3.5 mm` satin-brass base (`Z = 1.0..4.5 mm`) and hollow `76.8 × 38.8 × 2.2 mm` coplanar smoky PC Diffuser Rim (`Z = 4.5..6.7 mm`).
2. **Seat `72.0 × 34.5 mm` Hot-Swap PCBA & Switch Sandwich:**
   - Lower the emerald `RP2040` Hot-Swap PCBA (`Z = 6.80..8.40 mm`) onto the 4 corner bosses, verifying clear rear-bay alignment for standalone **`GCT USB4105`** (`X = -26.0, Z = 10.0 mm`), centered **`Mill-Max 399`** gold targets (`X = 0, Z = 14.8 mm`), and `X = ±16.5 mm` N52 magnets.
   - Lay the die-cut `3.5 mm` **Poron plate foam** and rear-cleared `1.5 mm` **matte-black FR-4 switch plate** (`Z = 11.90..13.40 mm`) over the 3 switch positions (`Y_keys = -22.5 mm`).
3. **Snap `3× TTC Silent Bluish White V2` Switches:**
   - **Hot-Swap Support Rule:** Support each underside **`Kailh CPG151101S11`** socket from below with a finger while pressing each switch straight down (LED slot south-facing over each `SK6812MINI-E`).
4. **Close Smooth-Top `2×1` CNC Shell & Cap Keys:**
   - Lower the `78.0 × 40.0 × 20.0 mm` matte-black 6061-T6 upper shell over the switches and rear connectors, torque `4× M2.0 × 6 mm` T6 Torx CSK screws (`0.20 N·m`) in an X-pattern, press the recessed `70 × 32 mm` silicone foot flush, and seat the **`3×` matte-black 1U XDA PBT keycaps** (`Z = 28.20 mm`).

---

### Step 4 — Undocked Safety Check & Coplanar Magnetic Snap-Dock (`~1.0 min`)
*Reference: [`05-step4-final-dock.png`](./05-step4-final-dock.png)*

1. **Undocked `0.00 V` Pogo Safety Check:** Power **OwO Terminal `S1`** via a single USB-C cable in the rear **Host** port (`X = -14.0 mm`). Confirm `0.00 V` across Terminal's front `Mill-Max 829` `5V`/`GND` pins while `OwO Pad` is >30 mm away (`TI DRV5032` + `TPS2553` keep the dock cold until mated).
2. **Standalone Detached `OwO Pad` Check:** Plug USB-C briefly into `OwO Pad`'s standalone rear port (`X = -26.0, Z = 10.0 mm`), verify QMK/Vial WebHID keys + RGB, then unplug.
3. **Zero-Cable Magnetic Snap-Dock (`78 × 98 × 47 mm` Monolith):** Slide `OwO Pad` within `~18 mm` of Terminal's flush `20.0 mm` front skirt along the twin keyed N52 axes (`X = ±16.5 mm`). Let the magnets snap the Pad smoothly into the `1.0 mm` CNC alignment step:
   - The **`Z = 1.0–4.5 mm` satin-brass plinth** and **`Z = 4.5–6.7 mm` smoky PC RGB Light Bar** align laser-level across the entire docked pair with a `0.00 mm` step!
   - `DRV5032` enables Hub Port 4 `5V` in `<5 ms`, `OwO Pad` enumerates automatically with zero extra cables, and synchronized teal→amber RGB sweeps seamlessly around the entire monolith.

---

## Reproducibility

- **Blowout Renderer Script:** [`hardware/blowout/s01-final/build_blowout.py`](../../../hardware/blowout/s01-final/build_blowout.py)
- **Command (`Blender 5.2.1 LTS`, Cycles `METAL` GPU, `64` samples + OpenImageDenoise, `AgX - Medium High Contrast`, `1280×720`):**
  ```
  /Applications/Blender.app/Contents/MacOS/Blender --background --python hardware/blowout/s01-final/build_blowout.py -- --samples 64
  ```
- **Temp Artifacts:** `/Volumes/Tabletop/.tmp/uwu-terminal/blowout-s01-final/` (`amoled_s01_1200x900.png`, `adr0010_s01_final_blowout.blend`).
