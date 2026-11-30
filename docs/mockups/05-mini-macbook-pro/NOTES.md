# Concept E — "Mini 3-Key MacBook Pro" Industrial Design Notes

**Concept:** Miniature Space Black CNC anodized aluminum unibody 3-key MacBook Pro where **`OwO Pad`** forms the detachable magnetic keyboard deck and **`OwO Terminal`** forms the flush-mating rear acoustic/USB-hub base + sculpted black anodized clamshell hinge + razor-thin **`7.5 mm`** open laptop display lid.

**Script:** [`hardware/mockups/05-mini-macbook-pro/build_mockup.py`](../../../hardware/mockups/05-mini-macbook-pro/build_mockup.py)  
**Renders (`1280×720`, Cycles Metal, 64 spp + denoised, AgX Medium High Contrast):**
- [`01-hero-docked.png`](./01-hero-docked.png) — Docked front-left 3/4 hero view (continuous Space Black unibody)
- [`02-detached-pogo.png`](./02-detached-pogo.png) — `OwO Pad` slid `35 mm` forward and rotated `12°` revealing the 4-pin gold `Mill-Max` pogo dock, `Ø6 mm` N52 magnets, `1.0 mm` CNC alignment lip, and `OwO Pad` standalone rear USB-C
- [`03-rear-io-acoustics.png`](./03-rear-io-acoustics.png) — Flat Space Black lid back w/ subtle glossy-debossed `OwO` emblem, hinge clutch recess, 2× rear USB-C ports, and 7-slot passive-radiator grille
- [`04-side-profile.png`](./04-side-profile.png) — `135 mm` telephoto elevation showing the iconic `108°` open laptop silhouette

---

## 1. Exact Outer Dimensions

| Assembly | Width (`X`) | Depth (`Y`) | Height (`Z`) | Key Notes |
|---|---:|---:|---:|---|
| **`OwO Pad`** *(Front Detachable Keyboard Deck)* | **`75.0 mm`** | **`56.6 mm`** (`Y = -56.6 → 0.0`) | **`20.0 mm`** deck (`27.8 mm` XDA keycap tops) | `R6.0 mm` front plan corners, `R1.0 mm` rear mating corners, `1.0 mm` desk gap via 4× `Ø8.0 mm` circular silicone feet, `3.5 mm` satin C360 brass Weighted Base reveal, `2.2 mm` smoky PC Diffuser Rim, `59.0 × 21.0 × 1.5 mm` recessed keyboard well, `18.0 × 3.6 mm` front thumb-scoop notch |
| **`OwO Terminal` Rear Base** | **`75.0 mm`** | **`62.0 mm`** (`Y = 0.0 → +62.0`) | **`20.0 mm`** front seam → **`24.0 mm`** rear deck | Cosine-eased `14.0 mm` CNC ramp (`Y = 4.0 → 18.0`) rises `4.0 mm` cleanly behind a flush `20.0 mm` dock seam; visible brass plinth (`Z = 1.0–4.5 mm`, `4.5 mm` internal ballast) and Diffuser Rim (`Z = 4.5–6.7 mm`) stay 100% coplanar across the seam |
| **Clamshell Hinge Barrel** | **`52.0 mm`** | **`Ø9.0 mm`** (`Y_c = 54.5`) | `Z_c = 23.0 mm` | Nestled in a `54.0 × 12.6 mm` CNC clutch pocket (`1.0 mm` side shadow reveals); rigidly fixed at `108°` |
| **Display Lid** | **`75.0 mm`** | **`7.5 mm` thin** | **`54.0 mm`** along lid (`108°` open / `18°` reclined) | `R5.0 mm` top corners; flush `71.6 × 50.6 mm` glossy black cover glass + `0.5 mm` silicone perimeter gasket framing exact **`48.96 × 36.72 mm`** 2.41" 4:3 `RM690B0` AMOLED (`Z_bottom = 32.7 mm`, clearing `27.8 mm` keycap tops by **`4.9 mm`**) |
| **Combined Docked Footprint** | **`75.0 mm`** | **`118.6 mm`** desk base (`133.9 mm` w/ lid overhang) | **`74.9 mm`** overall | Reads as ONE continuous `75.0 mm`-wide Space Black unibody laptop; zero external buttons or knobs on Terminal |

### Mechanical Seam & Magnet Spacing Sanity Check
- On `OwO Pad`'s rear face (`Y = 0.0 mm`), placing a `9.2 mm`-wide USB-C cutout at `X = -24.0 mm` alongside a `Ø6.0 mm` magnet at `X = -22.0 mm` collides geometrically (`[-28.6, -19.4]` overlaps `[-25.0, -19.0]`).
- This CAD layout resolves the interference cleanly by placing the symmetric `Ø6.0 mm` N52 magnet pair at **`X = ±15.5 mm, Z = 12.2 mm`** (`31.0 mm` yaw lever arm) and the standalone `OwO Pad` USB-C port at **`X = -26.5 mm, Z = 12.2 mm`**, leaving a solid **`3.4 mm` 6061 aluminum web** between the magnet counterbore and the USB-C shroud.

---

## 2. Fixed-Open `108°` Hinge vs. Moving Hinge (Reliability & FPC Routing Tradeoff)

| Factor | **Fixed-Open `108°` Solid Bridge (Locked for Concept E)** | True Articulating Clamshell Friction Hinge |
|---|---|---|
| **Display FPC (`45-pin` `0.3 mm` `RM690B0` QSPI)** | **Zero flex fatigue.** The rigid `44 × 5.6 mm` internal bridge stalk routes the stock `0.3 mm`-pitch `FH35C-45S-0.3SHW(50)` FPC through a short **`~28 mm` static bend** (`R ≥ 3.0 mm`) straight from the motherboard to the lid backplane. | **High failure risk + custom flex required.** Standard bare BOE `B024JMV-N50-6DP0` FPC tails are ~20–30 mm rigid-stiffened polyimide not rated for 10,000+ dynamic hinge cycles; requires a custom rolled-copper dynamic extension FPC + dual ZIF couplers (+`$6–$10`/unit) and coaxial routing inside a hollow torque hinge. |
| **Torque Clutch & BOM Cost** | **`$0` clutch mechanism.** Machined integral clutch boss + bead-blasted anodized barrel cosmetic sleeve (`+$1.50`). Zero wobble, zero sag over years. | Custom miniature dual-axis friction torque hinge sized for a `75 mm` lid adds **`+$8–$14`/unit** (or off-the-shelf laptop hinges that exceed the `7.5 mm` lid thickness). |
| **Cable / Desk Ergonomics** | Always ready as a desktop AI companion at the ideal `108°` (`18°` reclined) seated eye angle; zero accidental screen collapse when docking/undocking `OwO Pad` magnetically. | Lets the user fold the display shut for backpack transport—useful only if treated as a travel gadget rather than a permanent desktop companion. |
| **Verdict** | **Strongly recommended if Concept E is selected.** Preserves 100% of the iconic miniature MacBook Pro silhouette while keeping the `RM690B0` display BOM and assembly reliability identical to a solid-body enclosure. | Reject for v1; only revisit if portability/pocketability becomes a primary product requirement. |

---

## 3. Honest Acoustic Chamber Volume Inside the Rear Unibody Deck

This is the **single biggest engineering tradeoff** of Concept E compared to Concept B (Cyberdeck Wedge, `~112 cm³`) and the `150 cm³` target in `docs/research/foley-acoustics.md`:

- **Rear Base External Envelope (`75.0 × 62.0 × 24.0 mm` minus front ramp):** `≈ 108.5 cm³` gross external volume.
- **Gross Internal Cavity** (after `2.5 mm` side/end walls → `70.0 × 57.0 mm` plan; bottom `1.0 mm` feet + `4.5 mm` brass Weighted Base + `1.5 mm` aluminum top wall = `7.0 mm` vertical stack → `17.0 mm` max Z clearance in rear zone, `~16.0 mm` effective average): **`≈ 63.8 cm³` gross internal volume**.
- **Mandatory Internal Displacements:**
  - **Single Motherboard (`USB2514B` + `ESP32-S3` + `CP2102N` + `MAX98357A` + 2× rear USB-C + front `Mill-Max 829` + N52 magnets + acoustic bulkhead):** `~22–26 cm³`
  - **Slim Active Driver (`PUI Audio AS03604MR-N50-R`, `Ø36.0 × 18.0 mm` deep):** displaces `~12–14 cm³` — **CRITICAL Z-FIT FLAG:** `18.0 mm` driver depth exceeds the `17.0 mm` nominal cavity by `1.0 mm`! Fitting it requires either **(a)** milling a `2.0–2.5 mm` local relief pocket into the `4.5 mm` brass Weighted Base directly under the magnet, **(b)** stepping down to PUI's `16.5 mm`-deep `AS03204MS-3-R` (`32.7 × 31.7 × 16.5 mm`, 8,000+ DigiKey stock), or **(c)** thickening the rear deck from `24.0 mm` to `26.5 mm`.
  - **Passive Radiator (`PUI APR050SO-R`, `50.0 × 37.0 × 3.35 mm` oval):** displaces `~3 cm³` — **CRITICAL GEOMETRY FLAG:** `37.0 mm` oval height **cannot** mount vertically behind a `24.0 mm` tall rear wall! To use `APR050SO-R` in Concept E, it must mount **horizontally** firing downward into a recessed brass acoustic slot or upward under the rear top deck (leaving the 7-slot rear grille as a coupled acoustic port/vent), OR swap to a smaller micro-PR (`~35 × 15 mm`) on the rear wall.
- **Honest Net Sealed Acoustic Chamber (`Vb`):** **`~24–30 cm³` (`0.024–0.030 L`)** in the `75 × 62 × 24 mm` envelope — **~5× smaller than the `150 cm³` target** and **~4× smaller than Concept B (`~112 cm³`)**.
  - **Acoustic consequence:** With `~26 cm³` net `Vb`, even with a slim PUI driver + micro-PR, low-mid roll-off rises from `f6 ≈ 86–115 Hz` up to **`f3 ≈ 260–320 Hz`**. Foley clicks/chimes will sound crisp and clean (similar to a real MacBook Pro's micro-speaker array—bright, articulate, zero rattle), but will **lack the warm 100–200 Hz wooden/synth chest resonance** of the `150 cm³` sealed chamber.
  - **Mitigation if chosen:** Extending the rear deck to `75 × 72 × 27 mm` and splitting the PCB into a compact front/left strip recovers `~48–58 cm³` net `Vb` (`f3 ≈ 190–220 Hz`) while preserving the thin `7.5 mm` display lid.

---

## 4. CNC 3-Axis Machinability (PCBWay 6061-T6 Aluminum)

| Part | Setups Required | Machinability & Cost Notes |
|---|---|---|
| **`OwO Pad` Top Shell** | **3 setups** (top/well, bottom pocket, rear USB-C/pogo/magnet side ops; front thumb scoop via ball-endmill from top/front) | Identical to baseline `OwO Pad` (`~$14.50` @ qty 10–25). All internal corners `R ≥ 2.0 mm` for standard `Ø3–4 mm` endmills. |
| **`OwO Terminal` Rear Base** | **4 setups** (top deck + `14 mm` S-ramp w/ ball-endmill + clutch pocket; bottom PCB/acoustic cavity; front pogo/magnet/lip face; rear 2× USB-C + 7-slot grille) | Moderate CNC complexity. The two **top micro-drilled speaker arrays** (`~180 × Ø0.76 mm` holes) should be **CNC spot-drilled + micro-drilled** through a `1.0 mm` thinned acoustic roof pocket (deep `Ø0.75 mm` drilling >`2×D` breaks bits — keep wall thickness `≤ 1.2 mm` under the grille!). |
| **`7.5 mm` Display Lid** | **2 setups** (front `5.2 mm`-deep AMOLED + glass pocket w/ `0.65 mm` bezel lip; rear perimeter bevel + optional laser-etched or `0.15 mm` CNC-engraved `OwO` mark) | **Very clean 3-axis part** (`~+$11–$14` extra CNC part vs a single-piece wedge housing). Requires careful fixturing/vacuum chucking so the `1.6 mm` aluminum rear wall doesn't bow during pocketing; bead-blast + Type II Space Black anodize hides subtle toolmarks cleanly. |
| **Fixed Hinge Barrel + Bridge** | **2 setups** (turned/milled `Ø9 mm` anodized sleeve + bolted internal CNC bridge bracket joining base to lid with 4× M2 countersunk screws hidden inside the lid pocket) | Clean modular assembly—lets builders assemble the base, thread the `RM690B0` FPC through the bridge, bolt the lid, and drop in the bare AMOLED + cover glass last with VHB tape. |
| **Estimated Enclosure Delta vs. Concept B** | **+2 CNC parts** (lid + hinge sleeve/bridge) | Adds **`~$14–$18`/unit** at qty 10–25 (`~$9–$12` @ qty 100) over a single-piece wedge shell, largely because of the extra `7.5 mm` lid setup + micro-drilled top grilles. |
