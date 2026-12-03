# PCB Routing Best Practices & ECAD Craft Guide (`OwO Terminal V3` & `OwO Pad`)

- **Scope:** Authoritative schematic, custom-library, placement, and 4-layer PCB layout craft reference for both **`ADR-0011` (`V3`)** boards (plus the `OwO Pad` `1.5 mm` FR-4 switch plate) inside the unified Autodesk Fusion project **`OwO`** (`Libraries/`, `OwO Terminal/`, `OwO Pad/`, `System Assembly/`) — all locked to **Black & Gold finish** (**Matte Black LPI solder mask + ENIG `2U"` (`2 µin`) immersion gold + White silkscreen**, with optional DRC-safe exposed-ENIG gold branding accents):
  1. **`OwO Terminal S1-Audio (V3)` Single Motherboard:** `70.0 × 48.0 × 1.6 mm`, 4-layer **Matte Black LPI + ENIG `2U"` (`2 µin`) + White silkscreen**, single-sided Top SMT (`Z = 7.30–8.90 mm`), KiCad 10 custom DRC [`hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.kicad_dru`](../../hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.kicad_dru).
  2. **`OwO Pad` Hot-Swap Keypad PCB & Switch Plate:** `72.0 × 34.5 × 1.6 mm`, 4-layer **Matte Black LPI + ENIG `2U"` (`2 µin`) + White silkscreen**, double-sided SMT (`Z = 7.30–8.90 mm`, co-leveled with Terminal for direct-solder **`Z_pogo = 10.17 mm`** contact centerline / `11.44 mm` insulator top), paired with a matching **`1.5 mm` Matte Black LPI + ENIG `2U"` FR-4 switch plate**.
- **Companion Specs:** [`AGENTS.md`](../../AGENTS.md), [`docs/adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md`](../adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md), [`docs/adr/0012-5pin-resistive-pogo-dock-id.md`](../adr/0012-5pin-resistive-pogo-dock-id.md), [`docs/SPEC.md`](../SPEC.md), [`hardware/BOM.md`](../../hardware/BOM.md), and [`docs/mfg-prep/04-pcb-stackup-and-pcba-dfm.md`](../mfg-prep/04-pcb-stackup-and-pcba-dfm.md) *(note: `04-pcb-stackup-and-pcba-dfm.md` retains the locked `1 × 7628` stackup, impedance, and DFM numbers, while `ADR-0011` + `ADR-0012` supersede its speakerless/Hall delta by adding `MAX98357AETE+T` + 3rd `TPS2553DBVR` + `2× 22 µF` + `JST SM02B-GHS-TB`, moving `CP2102N` to `4×4 mm` `QFN-24`, switching to 5-pin direct-solder `Z_pogo = 10.17 mm` (`11.44 mm` insulator top) resistive `POGO_DOCK_ID` with zero Hall sensor, shifting Pad USB-C to `X = -27.5 mm`, and adding the 7th Pad `SK6812MINI-E`)*.
- **Unblocks:** Custom parts library build (`#23`), `OwO Terminal V3` ECAD (`#7`), and `OwO Pad` ECAD (`#11`).

> **Why PCB layout is more craft than formula:** Auto-routers and minimum-DRC checks only prove that copper does not short—they do not control electromagnetic return currents, switching hot-loops, crosstalk, RF detuning, or solder yield. Roughly **80% of layout quality is won or lost during component placement and plane planning** before the first signal trace is drawn.

---

## 1. The Seven Mandatory `OwO` ECAD Guiding Rules

Every schematic sheet, custom part, and `.fbrd` layout in `OwO` MUST enforce all seven rules below without exception:

1. **Local bulk + high-frequency decoupling at every power entry:**
   - Place a **`1 µF` to `10 µF` ceramic capacitor** immediately beside every power entry / supply pin on ICs and IOs, paired with a **`100 nF` high-frequency bypass capacitor** wherever the component datasheet specifies (e.g., `ESP32-S3`, `USB2514B`, `CP2102N`, `RP2040`, `MAX98357A`, `LM27762`, `TPS562201`, `TPS7A2033`, `TPS2553`, `TPS2116`, `TS3USB221A`, `SN74LV1T34`, `SK6812MINI-E`).
   - **Mandatory USB-IF §7.2.4.1 / `ADR-0011` `≤ 10 µF` Unswitched VBUS Budget:** The USB 2.0 Specification (§7.2.4.1) caps total unswitched upstream VBUS capacitance at **`≤ 10 µF`** (`≤ 50 µC` hot-plug inrush charge) so plugging in a device never droops the host rail. On **OwO Terminal**, raw unswitched `USB_HOST_5V_VBUS` stays at **`9.1 µF` nominal**. All larger local bulk capacitors (`MAX98357A` `2× 22 µF 10 V 0805`, rear Hub Port 1 downstream `5V`, front Magnetic Pogo Dock Port 4 `5V`, `3V3_SYSTEM`, and `±3.6 V` AMOLED rails) MUST live strictly **downstream** of `TPS2553DBVR` soft-start load switches, the `TPS562201DDCR` buck, or the `TPS7A2033PDBVR` / `LM27762DSSR` regulators.
2. **Straight, clean signal routing:**
   - Route signals in **straight, deliberate, clean lines**. Minimize unnecessary bends, jogs, doglegs, and gratuitous meandering.
   - Align parallel bus lanes cleanly (`DISPLAY_QSPI_*`, `AUDIO_I2S_*`, `FLASH_QSPI_*`, `USB2_*`) with uniform spacing and exit angles so any reviewer can visually trace signal flow at a glance.
3. **Zero `90°` right-angle bends (anywhere):**
   - Strictly **NO `90°` right-angle corners** on **ANY** PCB trace—applying equally to high-speed signals, low-speed GPIOs, and power traces.
   - Use **`45°` miters/bends** (or smooth arcs) exclusively. Never create acute (`< 90°`) copper crevices or unchamfered `90°` T-junctions that form acid traps during etching or impedance discontinuities at high frequency.
4. **Strict three-stage PCB routing order:**
   - **Stage 1 — Power planes, return paths & local decoupling FIRST:** Establish the unbroken `L2` `GND` reference plane, `L3` power distribution zones (`+5V`, `+3V3_SYSTEM`, `+3V6_DISPLAY_ELVDD`, `-3V6_DISPLAY_ELVSS`, `+5V_AUDIO_AMPLIFIER`) + `GND` fill, local `1–10 µF` + `100 nF` decoupling loops, and low-inductance `GND` return vias BEFORE routing any signals.
   - **Stage 2 — High-frequency & sensitive signals SECOND:** Route `90 Ω` USB 2.0 differential pairs, `24 MHz` / `12 MHz` crystal loops, `40–80 MHz` `RM690B0` QSPI display and `RP2040` QSPI flash buses, `TPS562201` / `LM27762` switching hot-loops, and `MAX98357A` I2S + Class-D speaker output traces while planes and direct straight corridors are completely unobstructed.
   - **Stage 3 — External / low-speed IOs & GPIOs LAST:** Route low-speed control, status, and peripheral signals (`POGO_DOCK_ID_ADC` resistive dock detect & `POGO_DOCK_POWER_ENABLE`, `TPS2553` enables/overcurrent faults, `SK6812MINI-E` RGB data, `Kailh` MX switch matrix, `CP2102N` UART0/auto-reset, and bench recovery test pads) last around the locked power and high-speed arteries.
5. **Verbose, plain-English naming everywhere (`RULE-029`):**
   - Name schematics, sheets, sub-blocks, nets, custom library symbols/devices, test points, and silkscreen labels verbosely so any reader immediately sees what each signal or block does.
   - Ban cryptic abbreviations (`AMP_EN`, `PDET`, `OCS1`, `LCD_CLK`, `P4_SW`). Keep short forms **only** for universal standards (`USB`, `GND`, `I2S`, `QSPI`, `UART`, `3V3`, `5V`, `ADC`, `ID`) or exact official IC pin names on the symbol body.
   - **Examples:**

     | Avoid (Cryptic) | Use Instead (Verbose Plain-English) |
     |---|---|
     | `AMP_EN` | `AUDIO_AMPLIFIER_ENABLE` |
     | `AMP_PWR_EN` | `AUDIO_POWER_SWITCH_ENABLE` |
     | `PDET` / `DOCK_EN` | `POGO_DOCK_ID_ADC` / `POGO_DOCK_POWER_ENABLE` |
     | `OCS1` / `OCS4` | `USB_DOWNSTREAM_PORT1_OVERCURRENT_N` / `POGO_DOCK_PORT4_OVERCURRENT_N` |
     | `LCD_CLK` / `LCD_D0` | `DISPLAY_QSPI_CLOCK` / `DISPLAY_QSPI_DATA0` |
     | `ELVDD` / `ELVSS` | `DISPLAY_POSITIVE_3V6_ELVDD` / `DISPLAY_NEGATIVE_3V6_ELVSS` |
     | `SPK_P` / `SPK_N` | `AUDIO_SPEAKER_OUTPUT_POSITIVE` / `AUDIO_SPEAKER_OUTPUT_NEGATIVE` |
     | `RGB_DIN` | `AMBIENT_RGB_DATA_5V` |
     | `TP_IO0` | `TEST_POINT_ESP32_BOOT_GPIO0` |

6. **Project-dedicated custom parts library (`OwO-Custom-Parts.flbr`):**
   - Maintain **one** project-owned Fusion Electronics library **`OwO-Custom-Parts.flbr`** inside the unified Fusion project **`OwO`** (`OwO/Libraries/`, committed under `hardware/ecad/libraries/`).
   - Every part used in `OwO Terminal/` and `OwO Pad/` MUST live in `OwO-Custom-Parts.flbr` and be verified pin-for-pin against the official manufacturer datasheet (schematic symbol, land pattern, solder paste aperture, courtyard, and 3D STEP model).
   - **Forbidden:** Generic off-the-shelf or community library parts (`GPLIB_*`, generic EAGLE libraries, EasyEDA/SnapEDA unverified community footprints). The **only** permitted external imports are official packages supplied directly by the component manufacturer (TI, Microchip, Espressif, Analog Devices, Hirose, GCT, Mill-Max, Same Sky, ST, TDK, Cherry) and still verified pin-for-pin before promotion into `OwO-Custom-Parts.flbr`.
7. **Datasheet reference schematics + aggressive passive BOM consolidation (R/C/L):**
   - **Reference schematics first:** Always start every sub-block from the IC's official datasheet reference schematic (including recommended decoupling, bootstrap, charge-pump, termination, pull-up, and reset networks alongside Rule 1's `1–10 µF` power-entry decoupling).
   - **Minimize unique BOM SKUs & PCBA feeder reels:** Across BOTH **OwO Terminal** and **OwO Pad**, aggressively consolidate resistor, capacitor, and inductor values to the smallest possible set of shared Tier-1 parts. Snap non-critical pull-ups, pull-downs, RC timers, LED/damping resistors, and bypass/bulk capacitors to shared standard values already on the BOM (for example, if the board already carries `10 kΩ` or `4.0 kΩ` and a non-critical bias calls for `4.1 kΩ`, reuse the shared BOM value instead of introducing a new feeder reel).
   - **Exact set-points only where the datasheet requires them:** Only introduce a dedicated `1%` value where an IC datasheet requires a precision threshold or ratio—such as `USB-C CC 5.1 kΩ`, `USB2514B RBIAS 12.0 kΩ 1%`, `TPS562201` / `LM27762` / `TPS2116` feedback dividers, `CP2102N` `VBUS` divider, `TPS2553` `R_ILIM`, or exact crystal load caps (`27 pF C0G` for Terminal `24 MHz` `ABM8-24.000MHZ-B2-T` `CL = 18 pF`; `15 pF C0G` for Pad `12 MHz` `ABM8-272-T3` `CL = 10 pF`)—and even there, select standard E24/E96 ratios that reuse existing BOM resistor values whenever the resulting voltage or current limit remains well inside spec. (Examples already locked across OwO: `100 nF 0603` X7R universal HF bypass; `1 µF` / `4.7 µF` / `10 µF` shared MLCC ladder; `10 kΩ 0603` universal pull-up/pull-down including `ADR-0012` `POGO_DOCK_ID`; `3× TPS2553DBVR`, `5× USBLC6-2SC6`, `2× MMBT3904LT1G`, `3× GCT USB4105-GF-A`, and `2× TPS7A2033PDBVR` shared across both boards.)

---

## 2. Unified Fusion Project Structure (`OwO`)

Keep ECAD and MCAD synchronized inside one unified Autodesk Fusion project named **`OwO`** using verbose folder names:

```text
OwO/                          (Autodesk Fusion Project Root)
├── Libraries/                → OwO-Custom-Parts.flbr (single source of truth; mirrored in hardware/ecad/libraries/)
├── OwO Terminal/             → OwO Terminal S1-Audio (V3) schematic, 4L PCB (.fsch/.fbrd), CNC shell/base/diffuser (.f3d)
├── OwO Pad/                  → OwO Pad 2×1 schematic, 4L PCB (.fsch/.fbrd), FR-4 plate, CNC shell/base/diffuser (.f3d)
└── System Assembly/          → Full docked OwO Terminal + OwO Pad master assembly (.f3d)
```

---

## 3. Component Placement — 80% of Routing Craft

Before routing a single wire, iterate placement until the ratsnest is untangled and every functional block sits in its own quiet territory (Rick Hartley & Phil Salmony functional-zoning method):

### 3.1 Signal-Flow Placement Rule
Always place interface chains in strict linear physical order from board edge inward so signals travel in straight lines without doubling back:

```text
External Connector (USB4105 / Mill-Max)
  ──► ESD Protection (USBLC6-2SC6, straight-through pads — ZERO stubs!)
    ──► Power Switch / Mux (TPS2553DBVR / TPS2116DRLR / TS3USB221ARSER)
      ──► Controller IC (USB2514B / ESP32-S3 / CP2102N / RP2040)
```

### 3.2 Functional Zoning — `OwO Terminal S1-Audio (V3)` (`70.0 × 48.0 mm`)
- **Rear-Top Zone (`Y_pcb ≈ 34–48 mm`):** `J1` Host USB-C (`X_pcb = 21.0`) and `J2` Downstream Port 1 USB-C (`X_pcb = 49.0`) flanked immediately by their `USBLC6-2SC6` diodes and `5.1 kΩ` / `56 kΩ` CC resistors, feeding the centered **`USB2514B-AEZC`** hub + `24 MHz` crystal + **`CP2102N-A02-GQFN24R`** (`4.0 × 4.0 mm` QFN-24) and Port 1 **`TPS2553DBVR`**.
- **Left-Mid RF & Compute Zone (`-X`):** **`ESP32-S3-WROOM-1-N16R8`** oriented with its PCB meander antenna facing the `-X` edge into the mandatory **`9.5 × 23.0 mm` zero-copper RF keepout (`L1–L4`)** (`X_pcb = 0.00..9.50, Y_pcb = 10.50..33.50`, recommended `7.5 × 19.0 mm` FR-4 U-notch) directly over the brass ballast RF relief pocket (`Z ≤ 3.5 mm`) and `Z = 4.5–6.7 mm` polycarbonate Diffuser Rim. Place a **`2.0 mm`-pitch `GND` stitching via fence** along the shield-side boundary (`X_pcb = 9.80 mm`) to form a crisp RF counterpoise. Keep the two `-X` `SK6812MINI-E` LEDs `≥ 4.5 mm` clear of the RF keepout (`Y_pcb = 6.0` & `38.5`).
- **Center Display Zone:** **`Hirose FH35C-45S-0.3SHW(50)`** ZIF centered under the `35.0°` AMOLED FPC drop with `≥ 4.0 mm` tall-component keepout around the back-flip actuator; **`LM27762DSSR`** (`±3.6 V`) and **`TPS7A2033PDBVR`** (`3.3 V`) immediately adjacent (`< 8 mm` display rail runs).
- **Right Power & Rear-Audio Zone (`+X`):** **`TPS562201DDCR`** + **`TDK SPM4020T-3R3M-LR`** (`3.3 µH` shielded inductor, kept **`≥ 15 mm` from the front `Ø8×3 mm` N52 dock magnets** to avoid core saturation) and the **Rear Audio sub-block** (**3rd `TPS2553DBVR`** soft-start → **`2× 22 µF 0805` + `100 nF`** → **`MAX98357AETE+T`** → right-angle **`JST SM02B-GHS-TB`**, `Z = 13.15 mm`, keeping speaker wire exit cleanly clear of the rear `CES-693118-34L200` enclosure `+1.35 mm` above).
- **Front Dock Zone (`Y_pcb = 0–10 mm`):** Direct-solder 5-pin **`Mill-Max 829-22-005-20-001101`** (**`Z_pogo = 10.17 mm`** contact centerline / `11.44 mm` insulator top on `Z = 7.30–8.90 mm` PCB, zero riser PCB; mandatory **`2× Ø1.45 mm` min / `Ø1.50 mm` nom NPTH alignment holes** `3.76 mm` forward of Pins 1 & 5 + `Ø0.84 mm` min PTH drills; tail tip `Z = 5.67 mm` clearing `Z ≤ 4.20 mm` brass pocket by `+1.47 mm`) centered at `X_pcb = 35.0 mm` (`1: 5V`, `2: D-`, `3: D+`, `4: GND`, `5: POGO_DOCK_ID`) flanked by Port 4 `USBLC6-2SC6`, `TPS2553DBVR`, and the `ADR-0012` shared `10 kΩ` pull-up + `10 kΩ / 100 nF` RC filter into `POGO_DOCK_ID_ADC` (zero Hall sensor, zero 3rd `MMBT3904LT1G`).

### 3.3 Functional Zoning — `OwO Pad` (`72.0 × 34.5 mm`, Double-Sided SMT)
- **Rear Electronics Bay (`Y_pcb = 27.0–34.5 mm`, L1 Top — strictly clear of the `Y_pcb = 25.50 mm` switch plate rear edge by `≥ 1.5 mm`):** Standalone rear `GCT USB4105-GF-A` shifted to **`X_w = -27.5 mm, Z = 10.0 mm`** (`≥ 2.05 mm` aluminum web to left magnet channel), direct-solder 5-pin **`Mill-Max 399-10-105-10-008000`** (`MM #1940` flat gold targets, **`Z_pogo = 10.17 mm`** contact centerline / `11.44 mm` insulator top, `Ø0.66 mm` PTH drills, tail tip `Z = 5.70 mm` clearing Pad `Z = 3.70 mm` brass pocket by `+2.00 mm`, Pin 5 `POGO_DOCK_ID` `10 kΩ` to `GND`) centered at `X_w = 0.0 mm`, `2× USBLC6-2SC6`, `TS3USB221ARSER`, `TPS2116DRLR`, **`12 MHz` `Abracon ABM8-272-T3`** crystal (`15 pF C0G` load caps), **`RP2040`**, and **`GD25Q16ESIGR`** (`208-mil` SOP-8 matching 2nd-source `W25Q128JVSIQ`).
- **Key-Well & Dual-Side RGB Zone (`Y_pcb = 0–25.5 mm`):** `3× Kailh CPG151101S11` hot-swap sockets + `3×` south-facing up-firing `SK6812MINI-E` on **L4 Bottom**; `4×` corner down-firing `SK6812MINI-E` underglow LEDs on **L1 Top** aligned to the coplanar `Z = 4.5–6.7 mm` Diffuser Rim. Right wing (`TPS7A2033PDBVR` + `SN74LV1T34DBVR`) stays `< 1.5 mm` tall to clear the switch plate.

---

## 4. Stage 1 Craft — 4-Layer Stackup, Return Currents & Decoupling Geometry

### 4.1 Locked PCBWay `1 × 7628` 4-Layer Stackup (`1.60 mm` Matte Black LPI + ENIG `2U"` + White Silkscreen)
Both boards share the zero-surcharge PCBWay standard `1 × 7628` (`h ≈ 0.19 mm`, `Er ≈ 4.6`, `1 oz` outer / `0.5 oz` inner Cu) stackup defined in `docs/mfg-prep/04-pcb-stackup-and-pcba-dfm.md` and the per-board KiCad 10 `.kicad_dru` rule files:

| Layer | Role | Hard Craft Rule |
|---|---|---|
| **L1 (Top)** | Primary components + ALL high-speed signals (`USB2`, `QSPI`, `XTAL`, `I2S`) + tight switching loops | Tightly coupled (`0.19 mm`) directly over `L2 GND`. Keep high-speed signals on L1; avoid unnecessary vias. |
| **L2 (Inner 1)** | **Solid, Unbroken `GND` Reference Plane** | **ZERO signal traces, ZERO splits, ZERO slots** under USB, QSPI, crystals, or switching regulators. Only copper void allowed on Terminal is the `-X` `ESP32-S3` RF keepout. |
| **L3 (Inner 2)** | **Power Distribution Zones (`5V`, `3V3`, `±3.6V`, `5V_AUDIO`) + Stitched `GND` Fill** | Keep power polygons broad (`≥ 0.30 mm` isolation) and pour `GND` in all unused areas (stitched to L2/L4) so L4 traces also see a continuous reference plane! |
| **L4 (Bottom)** | Secondary low-speed signals + stitched `GND` pour + DNP recovery pads *(+ Pad Kailh sockets & per-key LEDs)* | Never route high-speed traces across an L3 power-zone split; if a high-speed trace must touch L4, stay over L3 `GND` fill with adjacent stitching vias. |

### 4.2 Return-Current Physics (Rick Hartley & Eric Bogatin)
- At digital edge rates (`USB 2.0` 480 Mbps `~500 ps` rise, `QSPI` 40–80 MHz, `RP2040`/`ESP32-S3` GPIO edges), return current does **not** follow the shortest DC resistance path—it follows the **path of least inductance**, flowing directly beneath the signal trace in the adjacent reference plane (`L2 GND`).
- **Never cross a plane split:** Crossing a gap forces return current to detour around the slot, multiplying loop area and turning the trace into a slot radiator.
- **Stitch every layer transition:** Whenever any high-speed or clock trace transitions layers (`L1 ↔ L4`), place **at least `1×` (single-ended) or `2×` symmetric (differential) `GND` stitching vias within `0.8 mm`** of the signal via(s) so image currents transfer seamlessly between reference planes (TI SPRAAR7).

### 4.3 Low-Inductance Decoupling Geometry (`1–10 µF` + `100 nF`)
Eric Bogatin treats decoupling strictly as a **loop-inductance (`ESL`) problem**: every millimeter of thin trace between IC pin, capacitor pad, and plane via adds `~0.8–1.0 nH` of inductance that starves nanosecond transient edges.

1. **Order of proximity:** Place the smallest-value high-frequency bypass cap (`100 nF 0603`) **closest to the IC power pin**, with the mandatory **`1 µF`–`10 µF` local bulk capacitor** immediately alongside at the power entry point.
2. **Route power *through* the capacitor pad, never off a T-stub:** Run the `L3` power via → capacitor pad → short wide `L1` trace → IC power pin so transient current draws directly from the capacitor plates first.
3. **Short, fat dogbones—never shared skinny vias:** Give each decoupling capacitor's `GND` pad its own direct, short, wide (`≥ 0.30 mm`) fanout into a `0.30 / 0.60 mm` via straight down to `L2 GND` (dual vias for `≥ 500 mA` power pins and switching-regulator caps). Never daisy-chain multiple decoupling grounds through a single long thin trace.
4. **Enforce the USB-IF `≤ 10 µF` VBUS budget on OwO Terminal:**
   - Unswitched `USB_HOST_5V_VBUS` carries `9.1 µF` nominal (`USB4105` → `USB2514B` `VBUS_DET`, `TPS562201` input, `TPS2553` inputs, `LM27762` input).
   - Bulk capacitors `≥ 10 µF` (`MAX98357A` `2× 22 µF`, Port 1 & Port 4 downstream `5V` output caps, `3V3_SYSTEM` `22 µF` output caps) sit **after** `TPS2553DBVR` soft-start switches or `TPS562201DDCR` soft-start buck so upstream hot-plug inrush stays strictly `≤ 50 µC`.

---

## 5. Stage 2 Craft — High-Speed Interfaces, Clocks, Switching & Class-D Audio

Route ALL Stage 2 nets before touching any Stage 3 GPIO so they claim the shortest, straightest, L1-only corridors over unbroken `L2 GND`.

### 5.1 Controlled-Impedance `90 Ω` USB 2.0 Differential Pairs
*(Sources: TI SPRAAR7, Microchip AN15.17 & AN26.2, TI TS3USB221A Datasheet, Raspberry Pi "Hardware design with RP2040", Espressif ESP32-S3 HDG)*

- **Locked `1 × 7628` L1 Geometry:** **`W = 0.24 mm`, `S = 0.15 mm`** (`90 Ω ±7%` native; PCBWay CAM authorized `0.20–0.27 mm` for paid impedance control). Maintain **`≥ 0.50 mm` (`≥ 3× S`) clearance** from adjacent pours and other traces to avoid pulling differential impedance down.
- **Zero Stubs (`USBLC6-2SC6` Straight-Through):** Route `D+` and `D-` directly **through** the `USBLC6-2SC6` flow-through pads (never branch off a T-stub to ESD diodes or test points!).
- **Straight Lines, Symmetry & Zero `90°` Bends:** Keep pairs short (`< 45 mm` on both boards), parallel, and routed strictly on **L1** over unbroken `L2 GND`. Use symmetric `45°` bends only; match intra-pair length **`≤ 0.50 mm`** (`~3 ps`, far tighter than USB 2.0 HS `3.8 mm`), placing small smooth length-tuning bumps right at the source of any mismatch (e.g., asymmetric connector exit).
- **IC-Specific USB Rules:**
  - **`USB2514B-AEZC` (Terminal):** Place `12.0 kΩ 1%` `RBIAS` resistor immediately adjacent to the `RBIAS` pin (`< 2 mm`), tied straight to quiet local `GND`, far away from switching/clock traces (Microchip AN15.17). Route all 5 pairs (Upstream + Ports 1–4) as clean stars on L1.
  - **`CP2102N-A02-GQFN24R` (Terminal):** Mandatory `VBUS` voltage divider (`33.0 kΩ / 49.9 kΩ` or Silicon Labs `22.1 kΩ / 47.5 kΩ`) on `VBUS` sense pin (`VREGIN = VDD = 3V3_SYSTEM`, `4.7 µF + 100 nF` right at `VDD`/`VREGIN`) to prevent absolute-maximum pin damage when `3V3` is off (Silicon Labs CP2102N Datasheet & AN976).
  - **`RP2040` + `TS3USB221ARSER` (Pad):** Place **`27 Ω` (`27.4 Ω 1%`) series termination resistors** immediately at `RP2040` `USB_DP`/`USB_DM` pins (`< 3 mm`). Keep `TS3USB221ARSER` `VCC` bypass cap tight to `VCC` but **never over or adjacent to `D+/D-` traces** (TI TS3USB221A Datasheet). Avoid vias on `D+/D-`; if a via is ever forced, add `2×` symmetric `GND` stitching vias within `0.8 mm` and verify enlarged plane anti-pad clearance.

### 5.2 Crystal Oscillator Loops (`24.000 MHz` `USB2514B` & `12.000 MHz` `RP2040`)
*(Sources: Microchip DS00001692E p. 44 / AN15.17 / AN26.2, Raspberry Pi RP2040 Datasheet p. 211 Table 258 & RP2040 HDG)*

- Place the `ABM8` SMD-3225 crystal, its exact C0G load capacitors (**`27 pF C0G`** for Terminal's `24.000 MHz` `ABM8-24.000MHZ-B2-T` with `CL = 18 pF` per Microchip `DS00001692E` p. 44 — NOT `18 pF`; **`15 pF C0G`** + `1 kΩ` XOUT series damping resistor for Pad's Raspberry Pi-recommended `12.000 MHz` **`ABM8-272-T3`** with `CL = 10 pF`, `50 Ω` max ESR per `RP2040` DS p. 211 Table 258, replacing `ABM8-12.000MHZ-B2-T` `120 Ω` ESR / `18 pF` CL), immediately next to the IC crystal pins (`< 6.0 mm` total trace length, matched within `0.5 mm`).
- Keep traces straight, symmetric, `0.20 mm` wide, and surrounded on L1 by a **`GND` guard ring** stitched to unbroken `L2 GND`.
- **Keepout underneath:** Route **ZERO** power traces, high-speed buses, or switching signals beneath the crystal footprint on `L3`/`L4`.

### 5.3 High-Speed QSPI Buses (`RM690B0` AMOLED on Terminal & `GD25Q16ESIGR` XIP Flash on Pad)
*(Sources: Espressif ESP32-S3 HDG, Raspberry Pi RP2040 HDG, `docs/mfg-prep/04-pcb-stackup-and-pcba-dfm.md`)*

- **Terminal `RM690B0` Display QSPI (`40–80 MHz`, `50 Ω` SE):**
  - Route `DISPLAY_QSPI_CLOCK`, `DISPLAY_QSPI_CHIP_SELECT_N`, and `DISPLAY_QSPI_DATA0..3` on L1 over unbroken `L2 GND` (`0.31 mm` `50 Ω` trunk; neck down to `0.15 mm` strictly within `2.0 mm` of `Hirose FH35C-45S-0.3SHW(50)` pins).
  - Place **`33 Ω` (`0603`) series source-termination resistors within `5.0 mm` of the `ESP32-S3` pins** on `CLK`, `CS`, `D0–D3`, and `RESET` to tame fast edge overshoot and EMI.
  - Keep bus length **`≤ 35 mm`**, length-match `D0–D3` & `CS` within **`±2.0 mm`** of `DISPLAY_QSPI_CLOCK`, and maintain **`≥ 0.30 mm`** lane spacing (**`≥ 0.50 mm`** or a stitched `GND` guard trace isolating `DISPLAY_QSPI_CLOCK` from data lines).
- **Pad `GD25Q16ESIGR` (`208-mil` SOP-8) QSPI XIP Flash:**
  - Place `GD25Q16ESIGR` directly beside `RP2040` QSPI pins (`< 12 mm` straight parallel traces on L1 over `L2 GND`), keeping `QSPI_SCLK` and `QSPI_SD0–3` tight and length-matched (`±1.5 mm`), with `1 µF + 100 nF` right at flash `VCC`.

### 5.4 Switching Regulator & Charge-Pump Hot Loops (`TPS562201DDCR` & `LM27762DSSR`)
*(Sources: TI TPS562201 Datasheet & EVM, TI LM27762 Datasheet & EVM)*

- **`TI TPS562201DDCR` (`5 V → 3.3 V` Buck) + `TDK SPM4020T-3R3M-LR` (`3.3 µH`):**
  - **Input Hot Loop First:** Place the input ceramic capacitors immediately across `VIN` and `GND` pins on L1 (minimal loop area, multiple `GND` vias directly at cap ground pad).
  - **Compact `SW` Node:** Make the `SW` copper shape connecting `TPS562201` `SW`, `C_BST`, and the `SPM4020T` inductor pad **wide enough for `2 A` current but minimal in total surface area**—a bloated `SW` pour is a high-$dv/dt$ E-field antenna.
  - **Quiet Feedback (`VFB`):** Place the feedback resistor divider right next to `VFB`, routing the `VFB` trace short, narrow, and physically away from `SW` and the inductor, with a clean Kelvin connection to output capacitor `GND`.
  - **No Switching Currents Under IC:** Keep `L2 GND` unbroken directly beneath the buck and inductor.
- **`TI LM27762DSSR` (`±3.6 V` Bipolar AMOLED PMIC):**
  - Place the flying capacitor (`CFLY`, `1 µF`) directly across `C1+`/`C1-` and the charge-pump output capacitor (`CCP`, `2.2 µF`) + `CIN`/`COUT+`/`COUT-` (`1–4.7 µF` MLCCs) tightly clustered around the `3×2 mm` `12-WSON` package (`< 3.0 mm` loops) with wide, short traces so `2 MHz` charge-transfer pulses never trip startup current limits.
  - Tie the exposed `1.60 × 1.50 mm` thermal pad to `L2 GND` with a **`2 × 2` array of `0.30 mm` tented vias** and `55–60%` windowpane stencil paste.

### 5.5 Rear-Firing Class-D Audio (`MAX98357AETE+T` + 3rd `TPS2553DBVR` + `JST SM02B-GHS-TB`)
*(Sources: Analog Devices MAX98357A/B Datasheet, TI TPS2553 Datasheet, `ADR-0011`)*

- **Soft-Start Power Entry & Bulk Capacitance:** Place the **3rd `TPS2553DBVR`** soft-start switch directly upstream of `MAX98357AETE+T`, with its `ILIM` resistor `< 2 mm` from the `ILIM` pin and `100 nF` on `IN`. Immediately on the switched `AUDIO_AMPLIFIER_5V` rail right beside `MAX98357A` `VDD` pins, place **`2× 22 µF 10 V 0805` X5R MLCCs + `100 nF 0603`** with direct low-inductance `GND` vias to `L2` (maximizes PSRR and peak `367 mA` sine-burst headroom without touching the unswitched USB VBUS capacitance budget!).
- **Differential Class-D Speaker Output (`OUTP`/`OUTN`):** Route `AUDIO_SPEAKER_OUTPUT_POSITIVE` and `AUDIO_SPEAKER_OUTPUT_NEGATIVE` as a **short, wide (`≥ 0.50 mm`), tightly coupled differential pair** straight from `MAX98357A` to right-angle **`JST SM02B-GHS-TB`** (`4 Ω` load; minimizes `I²R` loss and cancels `~300 kHz` Class-D spread-spectrum EMI loop area).
- **Digital I2S Lines (`BCLK`, `LRCLK`, `DIN`):** Route straight and clean on L1 over unbroken `L2 GND`, keeping I2S lines physically separated (`≥ 1.0 mm`) from the Class-D speaker output pair and the `TPS562201` `SW` node. Tie `MAX98357A` `TQFN-16` exposed pad to `L2 GND` via `2 × 2` tented thermal vias (`55–60%` windowpane paste).

---

## 6. Stage 3 Craft — Low-Speed IOs, Visual Craftsmanship & DFM

Once Stages 1 and 2 are locked and verified:

1. **Route Stage 3 low-speed signals cleanly around Stage 1/2 arteries:**
   - **5-Pin Resistive `POGO_DOCK_ID` Safety Chain (Terminal & Pad, `ADR-0012`):** OwO Pad ties Pin 5 (`POGO_DOCK_ID`) to `GND` via `10 kΩ 0603`; Terminal pulls Pin 5 up to `+3V3_SYSTEM` via `10 kΩ` → `10 kΩ / 100 nF` RC filter into `ESP32-S3` `POGO_DOCK_ID_ADC`, driving `POGO_DOCK_POWER_ENABLE` (w/ `10 kΩ` hardware pull-down) into Port 4 `TPS2553DBVR` `EN` only inside the `1.35–1.95 V` window. Keep the analog `POGO_DOCK_ID_ADC` trace clear of switching nodes (`TPS562201` `SW`, `LM27762`).
   - **`TPS2553DBVR` Controls (×3 on Terminal):** Keep every `R_ILIM` resistor immediately adjacent to its `ILIM` pin (`< 2 mm`, TI TPS2553 datasheet) and `10 kΩ` pull-ups on all four `USB2514B` `OCS_N` lines cleanly routed.
   - **Addressable RGB Chains (`6×` Terminal / `7×` Pad `SK6812MINI-E`):** `SN74LV1T34DBVR` (`1 µF` + `100 nF` at `5V` `VCC`) → `220 Ω` series resistor right at output (`10 kΩ` pull-down at `3.3 V` input) → straight `0.20 mm` daisy-chain to each LED (`100 nF` right next to every LED's `VDD`/`GND` pins). Maintain `≥ 0.50 mm` clearance from `USB2_DIFF_90` pairs and `≥ 4.5 mm` from the `ESP32-S3` RF keepout.
   - **OwO Pad `3×` MX Switch Matrix & Bench Test Pads:** Route switch GPIOs (`L1`/`L4`) clear of `RP2040` `12 MHz` crystal, QSPI flash, and USB pairs. Place DNP bench recovery pads (`Ø1.60 mm` ENIG: Terminal `GND`, `ESP32_ENABLE`, `ESP32_BOOT_GPIO0`; Pad `RP2040_BOOTSEL`, `GND`) on an unobstructed accessible region with crisp verbose silkscreen labels.
2. **Routing Craft & Manufacturing Hygiene:**
   - **Zero `90°` bends and zero acid traps:** Every trace turn (signal and power) uses `45°` miters or arcs; never enter a pad or tee off a trunk at an acute `< 90°` angle.
   - **Teardrops:** Enable smooth teardrops on via-to-trace and fine-pitch pad entries (`0.30 mm` drill vias, `FH35C`, `RP2040`, `TS3USB221A`) to strengthen annular rings against drill wander.
   - **Edge & Cutout Clearances:** Keep copper **`≥ 0.40 mm`** from board outline (`≥ 0.30 mm` minimum / `≥ 0.50 mm` preferred around `3.60 × 3.20 mm` `R0.40` `SK6812MINI-E` `46 Milling` cutouts and all `M2.5`/`M2.0`/Kailh NPTH drills).
   - **Copper Balance:** Pour stitched `GND` across unused areas on L1, L3, and L4 (leaving the Terminal `-X` RF keepout 100% void on L1–L4) to balance copper density top-to-bottom and prevent warp/bow during lead-free reflow.
   - **Silkscreen & Black & Gold Visual Craft:** **White silkscreen** over **Matte Black LPI solder mask** (`≥ 0.127 mm` / `5 mil` minimum matte-black dam) + **ENIG `2U"` immersion gold** (optional DRC-safe exposed-ENIG gold branding accents allowed outside high-speed/RF zones); `0.15 mm` minimum line width, `0.80 mm` minimum height, clipped `≥ 0.15 mm` off all exposed solder pads (`tStop`/`bStop`), unambiguous Pin-1 dots/chevrons outside every IC body (visible *after* assembly!), clear polarity `+` marks on connectors, and verbose labels on all test points and connectors. Never place silkscreen or PCBWay order numbers inside the `ESP32-S3` RF keepout.

---

## 7. Custom Parts Library (`OwO-Custom-Parts.flbr`) Pin-for-Pin Verification Gate

Every component added to **`OwO/Libraries/OwO-Custom-Parts.flbr`** (committed to `hardware/ecad/libraries/`) MUST pass this 5-point audit against its official datasheet in `hardware/datasheets/` before being placed on any schematic:

1. **Official Origin Only:** Built from scratch from the official manufacturer PDF—or imported directly from the official IC/connector manufacturer's CAD download—never copied from `GPLIB_*`, generic EAGLE libraries, or community repositories.
2. **Pin-for-Pin & Variant Audit:** Verify exact orderable MPN package dimensions and pinout against `ADR-0011` traps:
   - `CP2102N-A02-GQFN24R` is **`4.0 × 4.0 mm` `QFN-24`** (NOT `5×5 mm` QFN-28).
   - `TPS2116DRLR` (`SOT-583`, `1.6 × 2.1 mm`) has **NO exposed bottom thermal pad**—do NOT add one!
   - `GD25Q16ESIGR` is **`208-mil` SOP-8** (matching 2nd-source `Winbond W25Q128JVSIQ`, NOT narrow `150-mil` `ETIGR`).
   - `Mill-Max 399-10-105-10-008000` is the **5-pin flat gold target strip** (`MM #1940`, `Ø0.66 mm` PTH drills), NOT `-009000` male pins; mates face-to-face at **`Z_pogo = 10.17 mm`** contact centerline (`11.44 mm` insulator top) with Terminal `Mill-Max 829-22-005-20-001101` (which requires **`2× Ø1.45 mm` min / `Ø1.50 mm` nom NPTH alignment holes** `3.76 mm` forward of Pins 1 & 5 + `Ø0.84 mm` min PTH drills); lock pin order (`1: 5V`, `2: D-`, `3: D+`, `4: GND`, `5: POGO_DOCK_ID`) 1:1 in World-X across the face-to-face interface.
   - `ESP32-S3-WROOM-1-N16R8`: explicitly mark `GPIO35–37` as `DO_NOT_CONNECT_OCTAL_PSRAM`.
3. **Solder Mask & Paste DFM (`0.10 mm` Stencil, Matte-Black ENIG):**
   - `Hirose FH35C-45S-0.3SHW(50)`: NSMD pads (`0.30 × 0.80 mm` front/FPC-entry odd row / `0.30 × 0.65 mm` rear/actuator even row, `2.15 mm` inner copper gap), outer-edge-aligned `0.23 × 0.65 / 0.55 mm` paste apertures (`2.40 mm` inner paste gap, `0.10 mm` stencil), and `0.40 × 0.95 mm` hold-down tabs on the odd-row (`+Y`) side (`0.30 × 0.70 mm` paste).
   - `0.40 mm`-pitch `RP2040` & `TS3USB221ARSER`: **gang-opened solder mask window** per pin row (matte-black LPI minimum dam is `0.127 mm`) + `0.18 mm` paste width.
   - All QFN/WSON/TQFN exposed thermal pads (`USB2514B`, `CP2102N`, `LM27762`, `MAX98357A`, `RP2040`, `ESP32-S3`): **`55–60%` windowpane solder paste** split cleanly around `0.30 mm` tented thermal vias.
   - `GCT USB4105-GF-A`: `4×` vertical plated shield slots drawn on `46 Milling` (`0.60 × 1.40 mm` front at `Y = 0` / `0.60 × 1.70 mm` rear at `Y = +4.18 mm`) with `1.00 × 1.80 / 2.10 mm` vertical copper pads (`rot="R90"`), `2× Ø0.65 mm` NPTH at `(±2.89, +3.68 mm)`, and `12×` SMD pads centered at `Y = +4.755 mm`.
   - `SK6812MINI-E`: `3.60 × 3.20 mm` (`R0.40` corners) non-plated cutout on `46 Milling` with **CLOCKWISE** solder-side pads on L1 (`1=VDD` TR, `2=DOUT` BR, `3=GND` chamfer BL, `4=DIN` TL) and `≥ 0.30 mm` copper-to-milling clearance.
4. **Verbose Naming:** Device, symbol, and pin labels follow Rule 5 (plain English, no cryptic shorthand).
5. **3D STEP Model Attached & Aligned:** Attach the verified manufacturer 3D STEP model aligned to the exact PCB datum so `OwO/System Assembly/` catches mechanical collisions automatically.

---

## 8. Pre-Freeze Layout Review & DFM Sign-Off Checklist

Run this sign-off before releasing any `.fbrd` to PCBWay (`#7`, `#11`):

- [ ] **Rule 1 (Decoupling & VBUS):** Every IC and IO power entry has a local `1–10 µF` bulk cap (+ `100 nF` HF bypass) directly at the pin; Terminal unswitched `USB_HOST_5V_VBUS` stays **`≤ 10 µF`** (`9.1 µF` nominal), with audio `2× 22 µF` and downstream port caps strictly behind `TPS2553DBVR` / buck / LDO stages.
- [ ] **Rule 2 & 3 (Straight Lines & Zero `90°`):** Visual sweep of L1–L4 confirms straight, aligned buses, **zero `90°` bends** on all signal and power traces, and zero acute `< 90°` acid traps.
- [ ] **Rule 4 (3-Stage Integrity):** `L2 GND` is 100% solid and unbroken under every USB pair, QSPI bus, crystal, switcher, and I2S line (only void is Terminal `-X` RF keepout); every high-speed layer change has adjacent `GND` stitching vias (`≤ 0.8 mm`).
- [ ] **Rule 5 (Verbose Naming):** Zero cryptic net, sheet, symbol, or test-point names; silkscreen labels are human-readable and clipped `≥ 0.15 mm` off all pads.
- [ ] **Rule 6 (Custom Library):** 100% of components originate from `OwO/Libraries/OwO-Custom-Parts.flbr` (zero generic/community library parts), verified pin-for-pin against official datasheets with 3D STEP models attached.
- [ ] **Rule 7 (Datasheet Schematics & Passive BOM Consolidation):** Every IC sub-block matches its official datasheet reference schematic, and all R/C/L values across OwO Terminal and OwO Pad are consolidated to the minimum unique BOM SKUs / PCBA feeder reels (unique `1%` values strictly justified by datasheet set-points).
- [ ] **Impedance & High-Speed:** All `USB2_DIFF_90` pairs routed `0.24 / 0.15 mm` on L1 (`≥ 0.50 mm` pour clearance, `≤ 0.50 mm` skew, `USBLC6` straight-through zero stubs); `33 Ω` QSPI resistors within `5 mm` of `ESP32-S3`; `27 Ω` USB resistors within `3 mm` of `RP2040`; crystals `< 6 mm` with L1 `GND` guard ring and clear L3/L4 beneath.
- [ ] **Switching, Audio & RF:** `TPS562201` `SW` node compact & `SPM4020T` `≥ 15 mm` from N52 magnets; `LM27762` `CFLY`/`CCP` loops `< 3 mm`; `MAX98357A` `OUTP`/`OUTN` wide differential pair to `SM02B-GHS-TB`; Terminal `-X` `9.5 × 23.0 mm` L1–L4 RF keepout 100% copper-free with shield-edge via fence.
- [ ] **DRC & Gerber Verification:** Zero ERC errors, zero DRC errors against the board's KiCad 10 `.kicad_dru` rules (`kicad-cli pcb drc`), global (`3×`) + local (`2×` on `FH35C`, `USB2514B`, `RP2040`) fiducials present, and exported RS-274X Gerbers inspected in PCBWay's online viewer.

---

## 9. Primary-Source References

1. **Espressif Systems** — *ESP32-S3 Hardware Design Guidelines* (4-layer stackup, decoupling, RF 50 Ω & antenna keepout, USB 90 Ω diff pair, SPI/PSRAM layout): `https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/`
2. **Microchip Technology** — *AN15.17: PCB Layout Guide for USB2514* & *AN26.2: Implementation Guidelines for USB Hubs* (`90 Ω` diff pairs, `24 MHz` crystal guard ring, `RBIAS` isolation, ePAD thermal vias, `VDD33`/`VDDA33` decoupling).
3. **Texas Instruments** — *SPRAAR7: High-Speed Interface Layout Guidelines* (zero-stub USB routing, intra-pair length matching, `≤ 15 mil` via stubs, symmetric `GND` stitching vias at layer transitions).
4. **Texas Instruments** — *TPS562201*, *LM27762*, *TS3USB221A*, *TPS2116*, and *TPS2553* Datasheets & EVM Layout Sections (`SW` node area vs. current, `VFB` Kelvin grounding, `CFLY`/`CCP` tight loops, `R_ILIM` proximity, keeping bypass caps off `D+/D-`).
5. **Analog Devices** — *MAX98357A/MAX98357B Datasheet* (`0.1 µF + 10 µF` / bulk decoupling at `VDD`, wide differential `OUTP`/`OUTN` speaker traces, I2S routing isolation over solid `GND`).
6. **Silicon Labs** — *CP2102N Datasheet* & *AN976: Porting Guide* (mandatory `VBUS` voltage divider, `4.7 µF + 0.1 µF` decoupling on `VDD`/`VREGIN`, USB ESD placement).
7. **Raspberry Pi Ltd.** — *Hardware design with RP2040* (4-layer `Sig/GND/PWR/Sig` stackup, per-pin `100 nF` + `1 µF` `VREG_VIN`/`DVDD` caps, `12 MHz` crystal, tight QSPI flash, `27 Ω` series USB termination resistors).
8. **USB Implementers Forum (USB-IF)** — *USB 2.0 Specification, Section 7.2.4.1 (Inrush Current Limiting)* (`1.0 µF` min / `10 µF` max unswitched `VBUS` capacitance, `≤ 50 µC` hot-plug charge limit).
9. **Rick Hartley & Eric Bogatin** — High-speed 4-layer stackup & return-current principles (continuous adjacent reference planes, path of least inductance directly under traces, ESL loop-area decoupling model, zero split-ground traps).
