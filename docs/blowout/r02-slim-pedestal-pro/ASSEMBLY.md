# OwO Terminal `R2` ("Slim Flatscreen Studio Pedestal Pro") + Detachable `OwO Pad` — Step-by-Step Assembly & Blowout Guide

Complete gift-grade build and assembly manual for **`R2` — Slim Flatscreen Studio Pedestal Pro** (`78.0 × 82.0 mm` stepped `20 → 36 mm` full-bass base, swept CNC stand spine, razor-thin `9.5 mm` 3-axis CNC floating flatscreen) paired with the snap-on **`OwO Pad`** (`75.0 × 56.6 × 20.0 mm`).

- **Estimated Bench Assembly Time:** **`~15–18 min / complete docked system`** (`~11–13 min` `OwO Terminal R2` + `~4–5 min` `OwO Pad`)
- **Total Unique Mechanical Part Count:** **`26` unique mechanical & fastener SKUs** (`22` unique CNC/brass/PC/silicone/gasket/magnet/keycap parts + `4` unique Torx fastener SKUs = **`48` mechanical pieces** total, plus `7` pre-assembled plug-in electronic/acoustic/display/switch modules)
- **Required Hand Tools:** `T6` Torx driver (`M2`), `T8` Torx driver (`M2.5`), `T4` / `T5` micro-Torx driver (`M1.6`), plastic ESD spudger (for `Hirose FH35C` ZIF flip-lock), and isopropyl alcohol wipe (before cover glass seating). Zero soldering required during final assembly (100% turnkey PCBA + `JST-GH` + `Hirose` ZIF + `Kailh` hot-swap).
- **Reproducible Blender 5.2.1 LTS Blowout Script:** [`hardware/blowout/r02-slim-pedestal-pro/build_blowout.py`](../../../hardware/blowout/r02-slim-pedestal-pro/build_blowout.py)

---

## Visual Overview — Full Hero Exploded Blowout

![Full Hero Isometric Blowout — OwO Terminal R2 & Detachable OwO Pad](./01-full-blowout.png)

---

## Visual Part-Color Key (Matches All 6 Studio Renders)

| Visual Finish / Color in Renders | Physical Material / Subsystem | Representative Parts |
| --- | --- | --- |
| **Matte Space Black Anodized** | Bead-blasted 6061-T6 3-axis CNC aluminum | Stepped `36 mm` Base Shell, Swept Spine, `9.5 mm` Display Frame, `OwO Pad` Shell |
| **Dark Gunmetal Anodized** | Secondary CNC aluminum trim / service covers | Rear Spine FPC Cover Plate, Display Rear Backplate, Spine Entry Collar |
| **Raw Bead-Blasted Silver Alu** | Internal CNC structural divider | Sealed Acoustic Chamber Isolation Bulkhead |
| **Warm Satin Champagne Brass** | CNC C36000 machined brass plinths | Terminal `5.0 mm` Pocketed Weighted Base, `OwO Pad` `3.5 mm` Weighted Base, `DMA45-PR` tuning mass |
| **Smoky Translucent Cyan-Indigo** | Frosted polycarbonate + `SK6812MINI-E` glow | Terminal `2.5 mm` Diffuser Rim, `OwO Pad` `2.2 mm` Diffuser Rim |
| **Rich Matte Emerald Green** | 4-Layer ENIG FR-4 PCB solder mask | Single Modular Motherboard (`70 × 74 mm`), `OwO Pad` `RP2040` PCB (`68 × 48 mm`) |
| **Vivid Kapton Copper-Orange** | Static 2-layer polyimide QSPI flex | `39–41 mm` Static Spine QSPI FPC Ribbon, `RM690B0` COF display tail |
| **Terracotta-Red Elastomer** | Molded acoustic perimeter seal | Sealed Chamber EPDM O-Ring (`~108 cm³` airtight chamber seal) |
| **Spun Silver Cone + Copper Coil** | Acoustic transducer assemblies | `Dayton Audio DMA45-4` (`46×46×26.1 mm`) + `DMA45-PR` Passive Radiator |
| **Brushed Silver Shield + Gold Meander** | RF module & ENIG interconnects | `ESP32-S3-WROOM-1-N16R8` shield/antenna, `Mill-Max 829` pogo pins & targets, `Kailh` tabs |
| **Charcoal / Indigo / Crimson Epoxy** | Color-coded Tier-1 SMD ICs | Logic (`USB2514B`/`CP2102N`/`RP2040`), Power (`TPS562201`/`LM27762`/`TPS2553`/`TPS2116`), Audio/ESD (`MAX98357A`/`USBLC6`/`DRV5032`) |
| **Translucent Icy Bluish-White + Sky-Blue `+`** | Stock quiet tactile MX switches | `3× TTC Silent Bluish White V2` 5-pin hot-swap switches |
| **Bright Mirror Nickel Discs** | Opposite-pole keyed dock magnets | `4× Ø6.0 × 3.0 mm` N52 Neodymium magnets (`2×` Terminal, `2×` Pad) |
| **Dashed Brass / Cyan Guide Rods** | Assembly axis indicators (diagram only) | Brass = vertical/fastener axes; Cyan = FPC, acoustic, key-column & magnetic dock axes |

---

## Exact Fastener & Mechanical Bill of Materials

### Fasteners (`4` Unique Torx SKUs — `22` Screws Total)

| SKU | Fastener Spec | Finish | Driver | Qty | Assembly Location |
| --- | --- | --- | --- | ---: | --- |
| `F1` | `M2.5 × 8.0 mm` Countersunk Torx | Stainless Steel | `T8` | `4` | Terminal `5.0 mm` Brass Weighted Base → Stepped CNC Base Shell |
| `F2` | `M2.0 × 4.0 mm` Pan-Head Torx | Stainless Steel | `T6` | `8` | `4×` Single Motherboard → Brass Standoffs; `4×` `DMA45-4` flange → Bulkhead |
| `F3` | `M2.0 × 6.0 mm` Countersunk Torx | Stainless Steel | `T6` | `4` | `OwO Pad` `3.5 mm` Brass Weighted Base → Pad CNC Top Shell |
| `F4` | `M1.6 × 3.5 mm` Micro-Torx | Stainless / Black-Oxide | `T4` / `T5` | `6` | `2×` Flush Rear Spine Cover Plate; `4×` Display Rear Backplate |

### Unique Mechanical Parts (`22` Unique Structural Parts + `4` Fastener SKUs = **`26` Unique Mechanical SKUs**)

| # | Subassembly | Unique Mechanical Part | Qty |
| ---: | --- | --- | ---: |
| 1 | Terminal Base | Recessed Matte-Black Silicone Anti-Slip Foot Pad (`72.6 × 76.6 × 1.0 mm`) | 1 |
| 2 | Terminal Base | CNC `5.0 mm` C36000 Satin-Brass Weighted Base (`2.5 mm` milled acoustic pocket) | 1 |
| 3 | Terminal Base | Continuous `2.5 mm` Smoky Polycarbonate Diffuser Rim | 1 |
| 4 | Terminal Acoustics | Raw CNC 6061 Aluminum Acoustic Isolation Bulkhead | 1 |
| 5 | Terminal Acoustics | Molded EPDM Acoustic Chamber Perimeter O-Ring | 1 |
| 6 | Terminal Acoustics | Die-Cut Poron Acoustic Gasket — `DMA45-4` Flange (`45.6 × 45.6 × 1.2 mm`) | 1 |
| 7 | Terminal Acoustics | Die-Cut Poron Acoustic Gasket — `DMA45-PR` Flange (`45.6 × 45.6 × 1.0 mm`) | 1 |
| 8 | Terminal Shell | CNC 6061 Matte-Black Stepped Base Shell (`20 → 36 mm` deck, `1.0 mm` lip, rear grille) | 1 |
| 9 | Terminal Spine | Machined Spine Base Entry Collar (`25.4 × 11.2 mm`) | 1 |
| 10 | Terminal Spine | CNC 6061 Matte-Black Swept Stand Spine (`22.0 × 7.5 mm`, milled FPC channel) | 1 |
| 11 | Terminal Spine | Flush Anodized Rear Spine FPC Cover Plate (`11.6 × 30.0 × 1.0 mm`) | 1 |
| 12 | Display Head | CNC 6061 Matte-Black `9.5 mm` Ultra-Slim Floating Display Frame (`66.0 × 48.0 mm`) | 1 |
| 13 | Display Head | CNC Anodized Display Rear Backplate w/ Spine Boss (`58.8 × 40.8 × 1.2 mm`) | 1 |
| 14 | Display Head | Flush Edge-to-Edge AR Glossy Dark Optical Cover Glass (`63.0 × 45.0 × 0.75 mm`) | 1 |
| 15 | Magnetic Dock (Shared) | Nickel-Plated N52 Neodymium Disc Magnet (`Ø6.0 × 3.0 mm`, opposite-pole keyed) | 4 |
| 16 | `OwO Pad` Base | Recessed Matte-Black Silicone Anti-Slip Foot Pad (`69.8 × 51.4 × 1.0 mm`) | 1 |
| 17 | `OwO Pad` Base | CNC `3.5 mm` C36000 Satin-Brass Weighted Base (pocketed interior) | 1 |
| 18 | `OwO Pad` Base | Continuous `2.2 mm` Smoky Polycarbonate Diffuser Rim | 1 |
| 19 | `OwO Pad` Internals | `1.5 mm` Matte-Black FR-4 Switch Plate (`59.4 × 21.2 mm`, `3×` MX cutouts) | 1 |
| 20 | `OwO Pad` Internals | Die-Cut Poron Plate Acoustic Foam (`58.6 × 20.4 × 2.7 mm`) | 1 |
| 21 | `OwO Pad` Shell | CNC 6061 Matte-Black Pad Top Shell (`75.0 × 56.6 × 13.3 mm`, rear dock groove) | 1 |
| 22 | `OwO Pad` Keycaps | Sculpted Matte-Black `1U` XDA PBT Keycaps (`2×` standard + `1×` center homing bar) | 3 |

*(Plus `7` plug-in electro-acoustic/display modules: `OwO Terminal` Single Modular Motherboard PCBA, `Dayton Audio DMA45-4`, `Dayton Audio DMA45-PR`, `40 mm` Static QSPI FPC Ribbon, `2.41"` `BOE B024JMV-N50-6DP0` Bare AMOLED, `OwO Pad` `RP2040` PCBA, and `3× TTC Silent Bluish White V2` switches.)*

---

## Step 1 — `36 mm` Weighted Base, Diffuser Rim & `DMA45-4` / `DMA45-PR` Acoustics (`~4 min`)

![Step 1: 36 mm Weighted Base, Diffuser Rim & DMA45-4/DMA45-PR Acoustics](./02-step1-base-acoustics.png)

1. **Inspect the CNC-pocketed `5.0 mm` satin-brass Weighted Base:** Verify the `2.5 mm`-deep rear acoustic pocket (`Z_floor = 3.5 mm`) is clean of machining chips—this pocket unlocks the full `30.5 mm` vertical bay height (`+4.4 mm` clearance for the `26.1 mm`-deep `Dayton Audio DMA45-4`).
2. **Seat the Diffuser Rim:** Drop the continuous `2.5 mm` smoky polycarbonate Diffuser Rim cleanly onto the perimeter step lip of the brass plinth.
3. **Prepare the Sealed Acoustic Chamber (`~108 cm³`):**
   - Seat the molded **EPDM perimeter O-ring** into the machined sealing groove of the raw CNC **Acoustic Isolation Bulkhead**.
   - Place the Poron foam gasket under the **`Dayton Audio DMA45-4`** flange and fasten with `4× M2 × 4 mm` (`F2`) screws in a diagonal star pattern until snug (do not crush gasket beyond `~25%` compression).
   - Seat the **`Dayton Audio DMA45-PR`** passive radiator with its Poron gasket into the rear-angled acoustic bay facing the rear micro-perforated grille.
4. **Dry-check the `36 mm` Stepped Base Shell:** Confirm the bulkhead front wall seals cleanly against the `20 mm → 36 mm` (`63.4°`) step transition and that the `DMA45-4` motor pot clears the brass floor cleanly. *(Do not install the `4× M2.5` base screws or peel the silicone foot liner yet—finish Steps 2 & 3 first!)*

---

## Step 2 — Single Modular Motherboard & Front Magnetic Pogo Dock (`~3 min`)

![Step 2: Single Modular Motherboard & Magnetic Pogo Dock](./03-step2-motherboard-dock.png)

1. **Verify Keyed Magnet Polarity (CRITICAL):** Press the `2× Ø6.0 × 3.0 mm` N52 magnets into the front dock pockets using the locked keying convention (**`N` Left / `S` Right** on Terminal; opposite **`S` Left / `N` Right** on `OwO Pad`) so docking self-centers and rejects inverted attachment.
2. **Seat the Single Modular Motherboard (`70 × 74 × 1.6 mm`):**
   - Lower the green 4-layer PCBA onto the `4×` brass corner standoffs with the `ESP32-S3-WROOM-1-N16R8` gold meander antenna facing the `-X` smoky PC Diffuser Rim (never shielded by aluminum) and the `2× GCT USB4105` rear USB-C ports aligned toward `+Y`.
   - Confirm the front `Mill-Max 829-22-004` 4-pin spring pogo header and `TI DRV5032` Hall dock sensor sit flush at the `Y = 0` dock face.
   - Fasten the `4× M2 × 4 mm` (`F2`) corner screws lightly in an `X` pattern.
3. **Connect the Speaker Harness:** Plug the `Dayton Audio DMA45-4` 2-pin **`JST-GH`** harness cleanly into the audio amp header beside `MAX98357A` and the `470 µF` bulk capacitor, routing the twisted lead through the silicone bulkhead grommet so the `~108 cm³` chamber stays 100% airtight.

---

## Step 3 — Swept Spine Static FPC & `9.5 mm` Floating Display Head (`~5 min`)

![Step 3: Swept Spine Static FPC & 9.5 mm Floating Display Head](./04-step3-spine-head-display.png)

1. **Mount the Swept Stand Spine (`22.0 × 7.5 mm`):** Seat the machined base entry collar onto the `36.0 mm` rear deck and bolt the swept CNC spine securely from inside the base deck before closing the bottom brass plinth.
2. **Route the `39–41 mm` Copper-Orange Static QSPI FPC Ribbon (Spine FPC Tips):**
   - **Tip 1 — Open ZIF Latch Gently:** Flip up the black back-flip actuator on the rear-center **`Hirose FH35C-45S`** ZIF connector using a plastic ESD spudger—never metal tweezers.
   - **Tip 2 — Zero Sharp Creases:** Insert the bottom gold contact fingers straight into the Motherboard ZIF until the stiffener alignment line is flush, close the flip-lock smoothly, then lay the Kapton ribbon flat up the milled `10.4 × 2.6 mm` rear spine channel. Maintain a gentle `≥ 2.5 mm` bend radius at both ends; because the spine is static (`0` hinge motion), the FPC experiences zero dynamic flex fatigue once closed!
   - **Tip 3 — Lock the Flush Cover Plate:** Seat the flush anodized rear spine cover plate into the spine recess and fasten the **`2× M1.6 × 3.5 mm` (`F4`)** Torx screws (`0.08–0.12 N·m` finger-tight).
3. **Assemble the `9.5 mm` Razor-Thin Floating Display Head (`66.0 × 48.0 × 9.5 mm`):**
   - Feed the top gold FPC fingers through the rear spine boss slot and mate cleanly into the **`2.41"` `BOE B024JMV-N50-6DP0` bare AMOLED** panel connector.
   - Seat the `51.56 × 38.72 × 0.90 mm` bare AMOLED gently inside the pure 3-axis CNC `9.5 mm` unibody frame.
   - Wipe the interior pocket dust-free, peel the optical VHB liner, and press the **flush `63.0 × 45.0 × 0.75 mm` glossy dark AR optical cover glass** evenly into the front bezel lip.
   - Close the thin anodized rear backplate with **`4× M1.6 × 3.5 mm` (`F4`)** Torx screws.
4. **Close the Terminal Weighted Base:** Invert the Terminal onto a soft silicone mat, tighten all **`4× M2.5 × 8.0 mm` (`F1`)** Torx countersunk screws flush into the brass plinth, and press the recessed **matte-black silicone anti-slip foot pad** into the bottom recess to hide all base fasteners.

---

## Step 4 — Detachable `OwO Pad` Exploded Assembly (`~4–5 min`)

![Step 4: Detachable OwO Pad Exploded Assembly](./05-step4-owo-pad-blowout.png)

1. **Stack the Base & Diffuser:** Place the `2.2 mm` smoky polycarbonate Diffuser Rim atop the pocketed `3.5 mm` satin-brass Weighted Base.
2. **Seat the `OwO Pad` `RP2040` PCB (`68 × 48 × 1.6 mm`):** Align the rear standalone `GCT USB4105` USB-C receptacle (`X = -24.0 mm`), rear `Mill-Max` 4-pin gold target strip (`X = ±1.27, ±3.81 mm`), and opposite-pole keyed `2× Ø6.0 × 3.0 mm` N52 magnets (**`S` Left / `N` Right**).
3. **Assemble Plate, Foam & `TTC Silent Bluish White V2` Switches:**
   - Lay the die-cut Poron plate foam over the PCB and align the `1.5 mm` matte-black FR-4 switch plate (`3× 14 × 14 mm` cutouts).
   - **Support the `Kailh CPG151101S11` hot-swap sockets from beneath** on a flat ESD mat while pressing all **`3× TTC Silent Bluish White V2`** 5-pin switches straight down until their clips click into the FR-4 plate and their gold pins seat fully.
4. **Close the CNC Top Shell & Press XDA Keycaps:**
   - Drop the bead-blasted matte-black 6061 aluminum top shell cleanly over the switch plate and Diffuser Rim.
   - Fasten the **`4× M2.0 × 6.0 mm` (`F3`)** stainless countersunk Torx screws from underneath through the brass base, then press the recessed silicone anti-slip foot pad into place.
   - Press the **`3×` sculpted matte-black XDA PBT keycaps** firmly onto the sky-blue `+` cruciform stems (place the tactile homing-bar cap on the center key!).

---

## Step 5 — Final Assembled Pair, Power-On & Magnetic Snap-Dock (`~1 min`)

![Step 5: Final Assembled Pair + Magnetic Snap-Dock](./06-step5-final-dock.png)

1. **Bench Power-On Verification:** Plug a braided USB-C host cable into the rear Host USB-C port (`X = +16.0 mm`) on `OwO Terminal R2`. Confirm:
   - Pure-black `2.41"` `BOE` AMOLED boots immediately displaying the crisp cyan `^ ◡ ^` companion avatar (`OwO R2 • STUDIO PRO`).
   - Continuous smoky PC Diffuser Rim glows smoothly in cyan-indigo (`≤ 150–200 mA` cap).
   - Front `Mill-Max 829` pogo pins read **`0.0 V`** when undocked (verified safe by `TI DRV5032` Hall-effect gate!).
2. **Zero-Cable Magnetic Snap-Dock:** Slide the completed `OwO Pad` smoothly toward the Terminal's `20.0 mm` front dock nose along the twin magnetic alignment axes:
   - At `~15–20 mm`, the keyed N52 magnet pairs pull the Pad straight onto the `1.0 mm` CNC alignment lip with a crisp tactile click (`0.25 mm` hairline parting seam).
   - `TI DRV5032` detects the Pad's magnet field, enables Hub Port 4's `TI TPS2553` power switch, and the `OwO Pad` immediately enumerates over USB 2.0 via the 4-pin gold pogo pins while syncing its Diffuser Rim & per-key cyan-white underglow!
3. **Standalone Mode Check:** Pull `OwO Pad` forward (`~40 mm`) to detach; plug a USB-C cable into its rear standalone USB-C port (`X = -24.0 mm`) to verify `TI TPS2116` + `TS3USB221A` priority handoff with zero back-feed.
