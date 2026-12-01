---
status: superseded
superseded-by: 0011-v3-rear-audio-s1-and-p0-hardware-locks
supersedes:
  - 0009-lego-wedge-pro-and-2x1-owo-pad
  - 0003-241-amoled-and-sealed-foley-acoustics (audio/Foley scope only)
---

# Speakerless `S1` Pure `02` Slim Cyberdeck Wedge & `2×1` OwO Pad (`ADR-0010`)

> **Status: Superseded by [`ADR-0011`](./0011-v3-rear-audio-s1-and-p0-hardware-locks.md)** — Production v1 locks **`OwO Terminal S1-Audio (V3)`** (`78.0 × 67.0 × 50.0 mm`, rear-firing factory-sealed `Same Sky CES-693118-34L200` + `MAX98357AETE+T`, zero external buttons/dial/tally LEDs) plus all verified P0 datasheet, mechanical, RF, and Tier-1 sourcing fixes while retaining the `2×1` `OwO Pad` and coplanar `Z = 4.5–6.7 mm` RGB light bar.

The project locks **`S1` — Pure `02` Slim Cyberdeck Wedge (Speakerless)** (`78.0 × 58.0 × 47.0 mm` **OwO Terminal**) paired with a matching **`2×1` Smooth-Top `OwO Pad`** (`78.0 × 40.0 × 20.0 mm`, `28.2 mm` to XDA PBT keycap tops) and a **mandatory coplanar RGB light bar (`Z = 4.5–6.7 mm` on BOTH units)** as the final production v1 hardware form factor.

This decision supersedes [`ADR-0009`](./0009-lego-wedge-pro-and-2x1-owo-pad.md) (`80×80×76 mm` acoustic wedge) and partially supersedes [`ADR-0003`](./0003-241-amoled-and-sealed-foley-acoustics.md) (keeping the `2.41"` `600×450` `RM690B0` QSPI AMOLED **Active**, while **dropping speaker & Foley audio completely for v1**).

Dropping the internal acoustic chamber and audio chain cuts Terminal solid volume by **`−52.3%`** (`−61.0%` internal cavity), brings the docked desktop footprint under `10 cm` deep (**`78.0 × 98.0 × 47.0 mm`**), saves **`~$24.57/unit`** in small-batch BOM (**`$103.67`** @ qty 10–25 → **`~$79.60`** @ qty 100), raises PCBWay 3-axis CNC manufacturability to **`9.5 / 10`**, cuts zero-solder assembly time to **`~6–8 min/unit`**, and opens massive 5V USB-C power headroom.

---

## 1. Speaker & Foley Audio Dropped for v1

All onboard audio hardware, acoustic sealing, and Foley software scope are removed from v1 (deferred as optional v2+ modular exploration):

- **Removed PCB silicon & passives:** `Analog Devices MAX98357AETE+` I2S Class-D amp, `470 µF` bulk reservoir capacitor, dedicated audio soft-start `TI TPS2553DBVR` (leaving `2× TPS2553DBVR` for Port 1 + Port 4), and 2-pin `JST-GH/PH` speaker header.
- **Removed acoustic transducers & chamber mechanics:** `Dayton Audio DMA45-4` full-range driver, `Dayton Audio DMA58-PR` passive radiator, internal `2.0 mm` sealed acoustic bulkhead, EPDM O-ring seal, elastomeric gaskets, silicone wire grommet, Dacron polyfill, and rear CNC acoustic grille.
- **Removed v1 firmware / host scope:** ESP32-S3 I2S DMA audio engine, 85 Hz HPF DSP, `.wav` **Foley Clip** storage/playback (`foley.play`), master volume config, Web Configurator Foley upload/audition controls, and Mini MCP `play_foley` tool.

---

## 2. Exact Locked Dimensions & Coplanar Plinth Datum

Both halves enforce one identical exterior lower plinth stackup from the desk (`Z = 0.0 mm`) per [`ADR-0006`](./0006-addressable-rgb-underglow.md) so the docked pair reads as **one continuous, unbroken, laser-level LED light bar**:

| Assembly / Feature | Width (`X`) | Depth (`Y`) | Height (`Z`) | Mechanical & Industrial Design Datum |
|---|---:|---:|---:|---|
| **Coplanar Plinth Stack (BOTH Units)** | `78.0 mm` (`76.8` PC) | `58.0` / `40.0 mm` | `Z = 0.0–6.7 mm` | `1.0 mm` recessed silicone gap (`Z = 0.0–1.0`) → **`3.5 mm` exterior satin-brass `C36000` skirt (`Z = 1.0–4.5`)** *(extra Terminal ballast strictly inside internal base cavity)* → **`2.2 mm` coplanar smoky PC Diffuser Rim (`Z = 4.5–6.7`, `0.60 mm` inset)** |
| **`OwO Terminal S1`** *(Pure `02` Slim Wedge)* | **`78.0 mm`** | **`58.0 mm`** | **`47.0 mm`** | Bead-blasted matte-black anodized 6061-T6 aluminum; `172.02 cm³` solid (**`−52.3%`** vs `ADR-0009`), `~115 cm³` open single cavity (**`−61.0%`**); zero external buttons |
| Terminal Front Dock Wall (`Y = 0.0 mm`) | `78.0 mm` | Vertical face | **`20.0 mm`** (`Z = 0.0–20.0`) | Flush `0.00 mm` step into `OwO Pad` & `Wooting UwU Stealth`; front `Mill-Max 829` (`X = 0`) + keyed N52 magnets (`X = ±16.5 mm`, `N`-L / `S`-R) + `DRV5032` at `Z = 14.8 mm` |
| Terminal Unbroken `35.0°` Display Ramp | `78.0 mm` | **`38.56 mm` run** (`Y = 0.0–38.56`) | **`20.0 → 47.0 mm`** (`47.07 mm` slope) | Continuous `35.0°` ramp housing flush `2.41"` `BOE B024JMV-N50-6DP0` AMOLED in `52.16 × 39.32 × 0.65 mm` pocket (`4.18 mm` top/bottom margins, `13.22 mm` side cheeks; `Y_active = [4.22, 34.30]`, `Z_active = [23.00, 44.06]`) |
| Terminal Top Crown & Flank Styling | `78.0 mm` | **`19.44 mm`** (`Y = 38.56–58.0`) | **`47.0 mm`** flat | Smooth flat top crown; **`6×` precision-milled horizontal CNC flank ribs** (`Z = 13.5–38.8 mm`, `1.15 × 1.65 mm`) on `±X` flanks |
| Terminal Rear Wall (`Y = +58.0 mm`) | `78.0 mm` | Vertical face | `47.0 mm` | **Unbroken sleek matte-black CNC rear wall** with **ONLY `2×` recessed USB-C ports at `X = ±14.0 mm, Z = 10.5 mm`** (Host Upstream `-14`, Hub Port 1 Downstream `+14`; `+2.0 mm` solid alu above `Z = 6.7` Diffuser Rim) |
| **`OwO Pad`** *(`2×1` Smooth-Top)* | **`78.0 mm`** | **`40.0 mm`** | **`20.0 mm`** / **`28.2 mm`** caps | Smooth flat anodized top deck around `3×` 5-pin Kailh `CPG151101S11` hot-swap MX switches (`TTC Silent Bluish White V2` + matte-black XDA PBT caps at `Y_keys = -22.5 mm`, `9.75 mm` side cheeks, `8.0 mm` front rim, `13.0 mm` rear bay); standalone rear USB-C at `X = -26.0 mm, Z = 10.0 mm`; `Mill-Max 399` & keyed `±16.5 mm` N52 magnets (`S`-L / `N`-R) at `Z = 14.8 mm` |
| **Combined Docked Footprint** | **`78.0 mm`** | **`98.0 mm`** | **`47.0 mm`** max | **Under `10 cm` deep** (`78 × 98 × 47 mm`), flush `0.00 mm` width/height/RGB continuation |

### LEGO Scale Homage Reference

Visual scale anchors for photoreal renders and desk photography use real `1:1` classic LEGO elements — **`Part 3039`** (`2×2` `45°` short slope) paired with **`Part 3069`** (`2×1` smooth flat tile, zero studs) / **`Part 2412b`** — alongside `Part 3298` (`33°` slope).

---

## 3. Verified Core Silicon & Zero-Overlap Packaging

### 3.1 `OwO Terminal S1` (`70.0 × 48.0 mm` Single Motherboard)

- **Kept Tier-1 Silicon:** `Espressif ESP32-S3-WROOM-1-N16R8`, `Microchip USB2514B` (Port 1 rear USB-C for `Wooting UwU Stealth`/peripherals, Port 2 ESP32 native USB, Port 3 `Silicon Labs CP2102N` unbrickable auto-reset, Port 4 front Magnetic Pogo Dock), `TI LM27762DSSR` + `TI TPS7A2033PDBVR` + `Hirose FH35C-45S-0.3SHW(50)` + `2.41"` `BOE B024JMV-N50-6DP0` `RM690B0` AMOLED, `TI TPS562201DDCR`, `2× TI TPS2553DBVR`, `3× ST USBLC6-2SC6`, `TI SN74LV1T34DBVR` + `6× SK6812MINI-E`, and `TI DRV5032` Hall-effect dock-presence switch.
- **Zero-overlap fitment:** `70.0 × 48.0 mm` 4-layer ENIG **Single Motherboard** fits inside the `73.0 × 53.0 mm` open CNC interior (`2.5 mm` walls) with conservative max SMT height `Z ≤ 11.5 mm` vs. lowest AMOLED backing wall `Z = 20.56 mm` → **`+9.06 mm` vertical clearance** (`>+8 mm` guaranteed, clean static FPC drop, no internal bulkhead).

### 3.2 `OwO Pad` (`72.0 × 34.5 mm` 4-Layer ENIG PCB)

- **Kept Tier-1 Silicon:** `Raspberry Pi RP2040` + `GigaDevice GD25Q16ETIGR` (QMK + Vial WebHID), `TI TPS2116DRLR` + `TI TS3USB221ARSER` + `2× ST USBLC6-2SC6`, `TI TPS7A2033PDBVR`, `TI SN74LV1T34DBVR` + `6× SK6812MINI-E`, `3× Kailh CPG151101S11` 5-pin MX hot-swap sockets (`TTC Silent Bluish White V2`), `GCT USB4105-GF-A` (`X = -26.0 mm, Z = 10.0 mm`, `+6.53 mm` clear of left inner wall), `Mill-Max 399-10-104-10-008000` (`X = 0, Z = 14.8 mm`), and keyed `±16.5 mm` N52 magnets (`Z = 14.8 mm`).

---

## 4. Manufacturability, Cost & Ergonomic Trade-Offs

- **BOM Savings (`~$24.57/unit` small-batch):** `OwO Terminal` drops from `$128.24` (`ADR-0009`) → **`$103.67`** (`~$104`) @ qty 10–25 and `~$96.10` → **`~$79.60`** (`~$80`) @ qty 100. `OwO Pad` holds at **`$44.00`** @ qty 10–25 / **`$30.41`** @ qty 100.
- **PCBWay 3-Axis CNC (`9.5 / 10`) & Assembly (`~6–8 min/unit`):** Single open underside cavity (zero bulkhead, zero rear acoustic grille), clean `35.0°` sine-plate ramp/AMOLED pocket setup, and shallow `6×` flank ribs (`1.15 × 1.65 mm`, `L/D < 1.2`). Zero-solder assembly drops from `~15–18 min` to **`~6–8 min/unit`**.
- **Honest Sightline Trade-Off:** Lowering Terminal height from `76.0 mm` to `47.0 mm` (`Z_active = 23.00–44.06 mm`) means resting a hand continuously on a docked `2×1` Pad clips the lower portion of the display (`−15.8 mm` upright / `−27.7 mm` slouched to active bottom). In real desktop use, `S1` excels when users tap keys momentarily (100% unobstructed while monitoring) or detach `OwO Pad` over standalone USB-C so the `47 mm` Terminal tucks effortlessly beneath any monitor bezel.

---

## 5. Considered Options

- **Keep `ADR-0009` Acoustic Wedge (`80×80×76 mm`, `~$128` small-batch):** Rejected by user because the `~160 cm³` speaker chamber doubles solid bulk (`360.96` vs `172.02 cm³`), pushes height to `76 mm` (blocking monitor chins), adds `~$24.57/unit` BOM + airtight gasket/leak-test assembly overhead, and is unnecessary when desktop PCs already have dedicated audio.
- **`S2` (`+10 mm` Sightline Chin, `78×58×55 mm`), `S3` (`33°` Smooth Razor, `80×52×43 mm`), `S4` (`5×` `3039+2412b`, `80×80×48 mm`):** Evaluated side-by-side in `docs/slim-wedges/README.md` (`#20`). **`S1`** won decisively for combining the cleanest `<10 cm` docked footprint (`78×98×47 mm`), iconic `02-cyberdeck-wedge` `6×` CNC flank ribs, native 5-pin MX `OwO Pad` height (`20.0 mm`), and `9.5 / 10` PCBWay CNC score.

---

## 6. Consequences

- **Supersedes `ADR-0009` and the audio/Foley section of `ADR-0003`.**
- **`docs/SPEC.md` (v2.0), `hardware/BOM.md`, `AGENTS.md`, `README.md`, and `GLOSSARY.md`** are locked to speakerless `S1` + `2×1` `OwO Pad` + coplanar `Z = 4.5–6.7 mm` RGB.
- **Final `S1` Photoreal Renders (with coplanar `Z = 4.5–6.7 mm` RGB + `1:1` LEGO `3039`) & Speakerless 5-Stage Blowout** are tracked in a dedicated Wayfinder prototype ticket under Map `#1`.
- **Downstream engineering tickets (`#7` PCB, `#8` Enclosure CAD, `#9` Firmware, `#10` Mini MCP & Web Configurator, `#11` `OwO Pad`)** drop all v1 audio/Foley scope and lock `S1` dimensions (`78×58×47 mm` Terminal, `78×40×20 mm` Pad, `70×48 mm` / `72×34.5 mm` PCBs, coplanar `Z = 4.5–6.7 mm` RGB).
