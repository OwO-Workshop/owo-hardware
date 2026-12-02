---
status: accepted
supersedes:
  - 0010-speakerless-s1-pure-02-slim-wedge
  - 0003-241-amoled-and-sealed-foley-acoustics (DIY sealed acoustic chamber & passive radiator scope; keeps 2.41" RM690B0 AMOLED active and restores v1 Foley audio via factory-sealed rear-firing micro-speaker)
---

# `OwO Terminal S1-Audio (V3)` (`78.0 × 67.0 × 50.0 mm`, Rear-Firing `CES-693118`) & Verified P0 Hardware Locks (`ADR-0011`)

The project locks **`OwO Terminal S1-Audio (V3)`** (**`78.0 × 67.0 × 50.0 mm`**, rear-firing factory-sealed **`Same Sky CES-693118-34L200`** `300 Hz` speaker, zero external buttons, zero rotary dial, zero tally LEDs) paired with the matching **`2×1` Smooth-Top `OwO Pad`** (**`78.0 × 40.0 × 20.0 mm`**, `28.6–29.0 mm` to XDA PBT keycaps, PCB co-leveled at `Z = 7.30–8.90 mm`) and a **mandatory coplanar RGB light bar (`Z = 4.5–6.7 mm`, `0.00 mm` step across both units)** as the final production **`v1`** hardware specification — along with all verified P0 datasheet, mechanical, RF, electrical, and Tier-1 sourcing locks discovered during pre-manufacturing verification (`docs/mfg-prep/` & `hardware/datasheets/`).

This decision supersedes [`ADR-0010`](./0010-speakerless-s1-pure-02-slim-wedge.md) (`78.0 × 58.0 × 47.0 mm` speakerless `S1`) and supersedes the DIY acoustic chamber / passive radiator mechanics of [`ADR-0003`](./0003-241-amoled-and-sealed-foley-acoustics.md) (keeping the `2.41"` `600×450` `RM690B0` QSPI AMOLED **Active**, while restoring genuine warm `300 Hz` Foley audio via a drop-in, factory-sealed, Tier-1 stocked pre-enclosed micro-speaker module — zero DIY acoustic bulkhead, zero O-rings, zero Dacron polyfill, zero tall `470 µF` electrolytic capacitor).

Growing `OwO Terminal` by only `+9.0 mm` depth and `+3.0 mm` height (`78.0 × 58.0 × 47.0 mm` → **`78.0 × 67.0 × 50.0 mm`**; docked pair **`78.0 × 107.0 × 50.0 mm`**) preserves the pure `ADR-0002` sculptural wedge silhouette, `20.0 mm` front dock wall, continuous `35.0°` AMOLED ramp, `6×` machined horizontal CNC flank ribs, coplanar `Z = 4.5–6.7 mm` RGB light bar, and `~7–9 min/unit` zero-solder assembly (`+30–45 sec` speaker peel-and-click), while adding only **`+$8.62/unit`** (`$112.29` @ qty 10–25 / **`$85.60`** @ qty 100; Complete Pair **`$156.36`** / **`$116.08`**).

---

## 1. Exact Locked `V3` Industrial Design Envelope & Coplanar Plinth Datum

Both halves enforce one identical exterior plinth stack from the desk (`Z = 0.0 mm`) per [`ADR-0006`](./0006-addressable-rgb-underglow.md) (`±0.079 mm` / `±0.097 mm` RSS step tolerance across the docked seam) so the docked pair reads as **one continuous, unbroken, laser-level LED light bar**:

| Assembly / Feature | Width (`X`) | Depth (`Y`) | Height (`Z`) | Locked Mechanical & Industrial Design Datum |
|---|---:|---:|---:|---|
| **Coplanar Plinth Stack (BOTH Units)** | `78.0 mm` (`76.8` PC) | `67.0` / `40.0 mm` | `Z = 0.0–6.7 mm` | `1.0 mm` recessed silicone desk gap (`Z = 0.0–1.0`) → **`3.5 mm` exterior satin-brass `C36000` skirt (`Z = 1.0–4.5`)** *(extra Terminal ballast strictly inside internal base cavity)* → **`2.2 mm` coplanar smoky PC Diffuser Rim (`Z = 4.5–6.7`, `0.60 mm` inset, `0.00 mm` nominal / `±0.079–0.097 mm` RSS step)** |
| **`OwO Terminal S1-Audio (V3)`** | **`78.0 mm`** | **`67.0 mm`** | **`50.0 mm`** | Bead-blasted matte-black Type II anodized `6061-T6` aluminum; **`70.0 × 48.0 mm`** 4L **Matte Black LPI + ENIG `2U"` + White silkscreen** PCB (`Z = 7.30–8.90 mm`); **ZERO external buttons, ZERO rotary dial, ZERO tally LEDs, ZERO touchscreen** (`ADR-0002` pure sculptural shell intact) |
| Terminal Front Dock Wall (`Y = 0.0 mm`) | `78.0 mm` | Vertical face | **`20.0 mm`** (`Z = 0.0–20.0`) | Flush `0.00 mm` step into `OwO Pad` & `Wooting UwU Stealth`; `Mill-Max 829` co-lowered at **`Z_pogo = 11.44 mm`**; captive blind `Ø8.0 × 3.0 mm` N52 magnets at `X = ±16.50 mm, Z = 14.80 mm` behind `0.50 ± 0.05 mm` solid Al skin |
| Terminal Continuous `35.0°` Display Ramp | `78.0 mm` | **`42.84 mm` run** (`Y = 0.0–42.84`) | **`20.0 → 50.0 mm`** (`52.30 mm` slope) | Continuous unbroken `35.0°` ramp; **Path B two-tier stepped CNC AMOLED pocket** (`0.83 ± 0.03 mm` glass shelf + `0.45 mm` Poron backing → `±0.052 mm` RSS flushness) housing `2.41"` `600×450` `RM690B0` AMOLED |
| Terminal Top Crown & Flank Styling | `78.0 mm` | **`24.16 mm`** (`Y = 42.84–67.0`) | **`50.0 mm`** flat | Smooth flat top crown; **`6×` machined horizontal CNC flank ribs** on `±X` flanks |
| Terminal Rear Wall (`Y = +67.0 mm`) | `78.0 mm` | Vertical face | `50.0 mm` | **`2×` recessed `GCT USB4105-GF-A` USB-C ports at `X = ±14.0 mm, Z = 10.5 mm`** (Host Upstream `-14`, Hub Port 1 Downstream `+14`) + **sleek rear CNC micro-dot speaker grille** (`X ∈ [-24, +24]`, `Z ∈ [18.5, 38.5]`, `Ø1.5 mm` staggered hex pitch `2.2 mm`, local **`1.5 mm`** rear web thickness) centered above the USB-C ports |
| **`OwO Pad`** *(`2×1` Smooth-Top)* | **`78.0 mm`** | **`40.0 mm`** | **`20.0 mm`** / **`28.6–29.0 mm`** caps | Smooth flat anodized top deck; `59.0 × 19.6 mm` CNC key well at `Y_keys = -22.5 mm` (`19.05 mm` pitch); **`72.0 × 34.5 mm`** 4L **Matte Black LPI + ENIG `2U"` + White silkscreen** PCB at **`Z = 7.30–8.90 mm`** (matching Terminal PCB Z-datum) + **`1.5 mm` Matte Black LPI + ENIG `2U"` FR-4 switch plate**; standalone rear USB-C shifted to **`X = -27.5 mm, Z = 10.0 mm`** (`≥ 2.05 mm` / `+2.12 mm` solid aluminum web next to left magnet channel); `Mill-Max 399-10-104-10-008000` flat targets at **`Z_pogo = 11.44 mm`** |
| **Combined Docked Footprint** | **`78.0 mm`** | **`107.0 mm`** | **`50.0 mm`** max | Flush `0.00 mm` width, `20.0 mm` dock height, and coplanar `Z = 4.5–6.7 mm` RGB light bar |

---

## 2. Locked Rear-Firing Factory-Sealed Audio Subsystem (`V3`)

Replaces `ADR-0003`/`ADR-0009`'s bulky DIY sealed acoustic chamber (`Dayton DMA45-4` + `DMA58-PR` + bulkhead + O-ring + polyfill + `470 µF` electrolytic can) with a drop-in, factory-sealed Tier-1 pre-enclosed micro-speaker module verified collision-free via 1:1 Blender BVH sweep (`docs/mfg-prep/blender-1to1/clearance_audit.md`):

- **Transducer:** **`Same Sky CES-693118-34L200`** (`69.6 × 31.0 × 17.9 mm`, `4 Ω`, `3 W` rated / `4 W` max, **`F0 = 300 Hz`**, PU + Paper cone, `83 dB @ 1 W / 0.5 m`; Mouser `179-CES69311834L200`, `718` in stock, `$3.63–$4.01`; verified PDF in [`hardware/datasheets/same-sky-ces-693118-34l200.pdf`](../../hardware/datasheets/same-sky-ces-693118-34l200.pdf)).
- **Mounting & Acoustic Seal:** Seated against the inner rear wall (`Y = +64.5 mm`) via a single **`1.0 mm` die-cut Poron/EPDM perimeter gasket** aligned to the rear micro-dot grille (`X ∈ [-24, +24], Z ∈ [18.5, 38.5]`, `Ø1.5 mm` hex pitch `2.2 mm`, `1.5 mm` local web thickness). Zero DIY acoustic chamber, zero shell O-rings, zero polyfill, `+30–45 sec` zero-solder assembly.
- **Verified BVH Clearances (`0` overlaps):** `+2.77 mm` normal to inner `35.0°` AMOLED slope (`+4.82 mm` horiz.), `+2.00 mm` below CNC ceiling, `+1.70 mm`/side on `±X`, `+2.10 mm` above rear USB-C cutouts (`Z = 12.40 mm`), and `+1.35 mm` above mated right-angle speaker header (`Z = 13.15 mm`).
- **Amplifier & Gain Lock:** **`Analog Devices MAX98357AETE+T`** (Tape & Reel — NOT non-stock tray suffix `+`; `28,800+` DigiKey/Mouser stock; `3.0 × 3.0 mm` TQFN-16; PDF in [`hardware/datasheets/adi-max98357a.pdf`](../../hardware/datasheets/adi-max98357a.pdf)). Strapped with **`0 Ω` `R_GAIN` → `VDD` (`6 dB` gain)** delivering **`1.61 W` (`0%` clipping)** into `4 Ω` → **`85.1 dB @ 0.5 m`**, paired with a mandatory **`300 Hz` 2nd-order HPF** in ESP32-S3 firmware.
- **USB `≤ 10 µF` Compliant Power & Connector:** `MAX98357A` `VDD` is gated behind a **3rd shared-MPN `TI TPS2553DBVR` soft-start load switch** (enabled by ESP32-S3 GPIO post-enumeration) feeding **`2× 22 µF 10 V 0805` X5R MLCCs** (`+ 100 nF 0603`) — keeping unswitched USB hot-plug VBUS capacitance strictly `≤ 10 µF` (`9.1 µF` nominal) while completely eliminating the legacy tall `470 µF` electrolytic can. Speaker terminates to right-angle **`JST SM02B-GHS-TB`** (`4.25 mm` mated height → `Z = 13.15 mm`, mated with `JST GHR-02V-S` plug).

---

## 3. Verified P0 Hardware, Mechanical, RF & Tier-1 Sourcing Locks

Every P0 electrical, mechanical, tolerance, RF, and distributor-stock trap caught during the pre-manufacturing audit (`docs/mfg-prep/` & `hardware/datasheets/README.md`) is locked into the `v1` baseline:

1. **Co-Lowered Direct-Solder Magnetic Pogo Dock (`Z_pogo = 11.44 mm`, `0.00 mm` Z mismatch, zero riser mini-PCBs):**
   - Raising `OwO Pad` PCB `+0.50 mm` to **`Z = 7.30–8.90 mm`** matches `OwO Terminal`'s `Z = 7.30–8.90 mm` PCB datum, aligning Terminal **`Mill-Max 829-22-004-20-001101`** directly onto Pad **`Mill-Max 399-10-104-10-008000`** (`MM #1940` flat gold target face — **strictly replacing the erroneous `-009000` male pin header**!) at **`Z_pogo = 11.44 mm`** with zero riser mini-PCBs.
   - Local brass ballast tail-relief pocket under `Mill-Max 829` on Terminal (`Z ≤ 4.20 mm`) guarantees **`+1.65 mm`** clearance below `829` TH tails (`Z = 5.85 mm`); Pad brass pocket (`Z = 3.70 mm`) clears `399` tails (`+2.00 mm`) and `Kailh CPG151101S11` sockets (`+1.75 mm`).
2. **Zero-Pop-Out Captive Magnet Retention & High-SNR Hall Safety Fix:**
   - **`4×` metric `Ø8.0 × 3.0 mm` N52** magnets at `X = ±16.50 mm, Z = 14.80 mm` seated inside **bottom-loaded (`-Z`) blind CNC U-channels** behind a **`0.50 ± 0.05 mm` solid 6061-T6 aluminum skin** + **`1.00 mm` Ni-plated `1018` steel bolted L-flange keeper** (`2× M2×4` from `-Z`) + **`3M Scotch-Weld DP420` Black** toughened epoxy. Delivers **`~1.45 kgf` net nominal holding force** after `2.35 N` pogo push-back (`>1.0 kgf` worst-case) and is **physically impossible to pull out forward**.
   - **Hall Polarity & Self-Bias Fix:** Dedicated **`Ø4.0 × 2.0 mm` N52** trigger magnet in `OwO Pad` (`X = +28.0 mm, Z = 12.0 mm`) mating to **`TI DRV5032FADBZR`** (`34,600+` DigiKey stock, replacing 0-stock `DRV5032AJDBZR`) on Terminal PCB (`X = +28.0 mm, Y = 3.5 mm`) achieves **`>30:1` SNR** (`<0.6 mT` undocked vs `18–32 mT` docked). Adding a **3rd shared `onsemi MMBT3904LT1G` inverter** (zero new SKUs; alt: pin-compatible active-LOW `TI TPS2552DBVR`) fixes the active-LOW `DRV5032` ↔ active-HIGH `TPS2553` polarity bug so front pogo pins stay strictly `0.00 V` whenever undocked.
3. **USB Hub, UART Auto-Reset & `≤ 10 µF` VBUS Compliance:**
   - **`Microchip USB2514B-AEZC`** (2nd source: active industrial `USB2514BI-AEZG`; **never** discontinued commercial `USB2514B-AEZG`) strapped **`CFG_SEL[1:0] = 00`** (avoids macOS `100 mA` bus-powered rejection!), **`NON_REM[1:0] = 00`**, and **`10 kΩ` pull-ups on all 4 `OCS_N`** pins.
   - **`Silicon Labs CP2102N-A02-GQFN24R`** (`4×4 mm` QFN-24 Tape & Reel) with mandatory **`VBUS` divider (`33.0 kΩ / 49.9 kΩ` or `22.1 kΩ / 47.5 kΩ`)** and **`VREGIN = VDD = 3V3_SYS`**, keeping unswitched VBUS hot-plug capacitance at **`9.1 µF` nominal (`≤ 10 µF` USB 2.0 spec)**.
4. **ESP32-S3 PSRAM & `-X` Brass RF Window:**
   - **`ESP32-S3-WROOM-1-N16R8`**: **`GPIO35–37` strictly `NC`** (reserved for Octal PSRAM).
   - **`-X` `9.5 × 23.0 mm` 4-layer PCB antenna keepout** paired with a **`14.4 × 28.0 mm` brass ballast RF relief pocket (`Z ≤ 3.5 mm`, `+3.80 mm` air gap)** aiming the meander antenna cleanly through the `Z = 4.5–6.7 mm` smoky polycarbonate **Diffuser Rim**.
5. **Display Panel 2nd Source, Flush Pocket & Fine-Pitch FPC:**
   - `2.41"` `600×450` `RM690B0` QSPI AMOLED: **`BOE B024JMV-N50-6DP0`** with Tier-1 Mouser-stocked 2nd-source **`American Bright LED AB-J240-A800R`** (`~20+` Mouser stock with datasheet).
   - **Path B two-tier stepped CNC pocket** (`0.83 ± 0.03 mm` glass shelf + `0.45 mm` Poron backing → **`±0.052 mm` RSS flushness**) + **`Hirose FH35C-45S-0.3SHW(50)`** (`0.10 mm` electropolished stencil, mandatory **Black & Gold PCB finish**: **Matte Black LPI solder mask + ENIG `2U"` immersion gold + White silkscreen**, with optional DRC-safe exposed-ENIG gold branding accents, locked across Terminal PCB, Pad PCB, and Pad `1.5 mm` FR-4 switch plate).
6. **OwO Pad Silicon, Dual-Side RGB, Unified USB-C & Tier-1 Switch Baseline:**
   - **`GigaDevice GD25Q16ESIGR` (208-mil SOP-8)** replacing narrow 150-mil `ETIGR` so **`Winbond W25Q128JVSIQ`** (`49k–122k+` DigiKey stock) is a 100% footprint-identical 2nd source.
   - **`7×` dual-side `Opsco SK6812MINI-E`** (`3×` bottom-mounted shining `+Z` per-key + `4×` top-mounted shining `-Z` coplanar perimeter underglow, software current-capped **`≤ 148.2 mA`**).
   - **`Cherry MX2A-G1NW`** (5-pin PCB-mount tactile, Tier-1 DigiKey/Mouser stocked with official mechanical drawing PDF) locked as the Tier-1 production baseline switch; the `3× Kailh CPG151101S11` 5-pin hot-swap sockets remain **100% drop-in compatible with `TTC Silent Bluish White V2`** (or any 3/5-pin MX switch) for custom/personal builds.
   - **`GCT USB4105-GF-A`** unified across **all 3 USB-C ports** (`2×` Terminal + `1×` Pad), and **`TDK SPM4020T-3R3M-LR`** (`3.3 µH`, `3.5–5.0 A` Isat; 2nd source `Bourns SRP4020TA-3R3M`) locked for `TPS562201DDCR`.

---

## 4. Unit Economics (`V3` Locked BOM)

| Configuration | Qty 10–25 Est. ($) | Qty 100 Target ($) | Key Delta vs. `ADR-0010` |
|---|---:|---:|---|
| **`OwO Terminal S1-Audio (V3)`** (`78.0 × 67.0 × 50.0 mm`) | **`$112.29`** | **`$85.60`** | `+$8.62` / `+$6.00` (`CES-693118` + `MAX98357AETE+T` + 3rd `TPS2553` + `JST-GH` + `2× 22 µF` + gasket + CNC grille/billet) |
| **`2×1` `OwO Pad`** (`78.0 × 40.0 × 20.0 mm`) | **`$44.07`** | **`$30.48`** | `+$0.07` / `+$0.07` (7th `SK6812MINI-E` for 4-corner coplanar underglow + `Ø4×2` Hall trigger) |
| **Complete Docked Pair (`Terminal V3` + `OwO Pad`)** | **`$156.36`** | **`$116.08`** | **`~$16/unit` cheaper than `ADR-0009`** while shipping warm `300 Hz` audio & zero DIY chamber! |

---

## 5. Considered Options & Future `v2` Roadmap

- **Keep `ADR-0010` Speakerless (`78×58×47 mm`, `$103.67`):** Rejected once `V3` proved that a `+9 mm D / +3 mm H` envelope unlocks genuine warm `300 Hz` factory-sealed audio (`Same Sky CES-693118-34L200`) for only `+$8.62` and `+30–45 sec` zero-solder assembly with zero DIY acoustic chamber risk.
- **`V1` (`S1` Unchanged + `PUI ASE06008MR-LW150-R`, `525 Hz`) & `V2` (`78×64×47 mm` + `Same Sky CES-702817`, `380 Hz`):** `V1` had tight `+1.0 mm` Z tolerance and thinner `525 Hz` chime-only response; `V3` (`300 Hz`, PU + Paper cone, `+2.0 mm` ceiling, `+2.1 mm` USB-C, `+1.35 mm` JST clearance, `718` Mouser stock) delivers the warmest, cleanest, zero-compromise desktop voice for just `+3 mm` over `V2`.
- **Optional Tactile Easter Eggs (Right-Flank Knurled Brass Rotary Dial + `3×` Micro Status Tally LEDs):** Explicitly **declined for `v1`** to preserve `ADR-0002`'s pure, buttonless sculptural shell.
- **Future `v2` Roadmap — Articulated `OwO Arm`:** Deferred cleanly to **`v2`** so `v1` ships in **`6–8 weeks`**. `v2` will explore a sleek **`igus ReBeL`-style `3–4 DOF` inline-actuator desktop cobot arm** using **`Dynamixel XL330-M288-T`** smart servos while reusing the exact same **`2.41"` `RM690B0` AMOLED** display head and **`OwO Pad` Magnetic Pogo Dock** ecosystem.

---

## 6. Consequences

- **Supersedes `ADR-0010`** and supersedes the DIY sealed acoustic chamber / passive radiator portion of **`ADR-0003`** (restoring v1 Foley audio via factory-sealed rear-firing `CES-693118-34L200` + `MAX98357AETE+T` with `300 Hz` firmware HPF).
- **`docs/SPEC.md` (`v2.1`), `hardware/BOM.md`, `AGENTS.md`, `GLOSSARY.md`, `README.md`, and `.claude/skills/pcbway-package/references/`** are locked to `ADR-0011` (`V3`) and all verified P0 fixes.
- **Downstream engineering tickets (`#7` Terminal PCB, `#8` Terminal CNC CAD, `#9` Firmware, `#10` Mini MCP & Web Configurator, `#11` `OwO Pad`)** execute against `OwO Terminal S1-Audio (V3)` (`78.0 × 67.0 × 50.0 mm`) + `OwO Pad` (`78.0 × 40.0 × 20.0 mm`, `Z_pcb = 7.30–8.90 mm`, `Z_pogo = 11.44 mm`) targeting a `6–8 week` v1 hardware ship.
