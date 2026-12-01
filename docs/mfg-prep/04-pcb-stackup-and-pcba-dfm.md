# Mfg Prep 04 — 4-Layer PCB Stackup, Impedance, RF Keepout & PCBWay PCBA DFM Blueprint

- **Scope:** Production-ready Fusion Electronics (`.fbrd`) layout, controlled-impedance, RF keepout, and PCBWay turnkey PCBA DFM specification for BOTH v1 boards locked under [`ADR-0010`](../adr/0010-speakerless-s1-pure-02-slim-wedge.md) (Speakerless `S1` + `2×1` `OwO Pad`):
  1. **`OwO Terminal S1` Single Motherboard:** `70.0 × 48.0 × 1.6 mm` (4-layer ENIG, strictly single-sided Top SMT).
  2. **`OwO Pad` Hot-Swap Keypad PCB:** `72.0 × 34.5 × 1.6 mm` (4-layer ENIG, double-sided SMT for underside Kailh sockets + per-key RGB).
- **Upstream References:** [`docs/adr/0010-speakerless-s1-pure-02-slim-wedge.md`](../adr/0010-speakerless-s1-pure-02-slim-wedge.md), [`docs/SPEC.md`](../SPEC.md), [`docs/research/rm690b0-amoled.md`](../research/rm690b0-amoled.md), [`docs/research/owo-pad-architecture.md`](../research/owo-pad-architecture.md), [`docs/research/pcbway-submission-and-mcp.md`](../research/pcbway-submission-and-mcp.md), [`.claude/skills/pcbway-package/references/pcb-pcba-schemas.md`](../../.claude/skills/pcbway-package/references/pcb-pcba-schemas.md), and [`hardware/blowout/s01-final/build_blowout.py`](../../hardware/blowout/s01-final/build_blowout.py).
- **Unblocks:** Fusion Electronics `.fbrd` layout (`#7` Terminal PCB, `#11` Pad PCB), Fusion 360 enclosure CAD interlocks (`#8`), and zero-EQ PCBWay turnkey release bundles (`hardware/releases/<rev>/pcbway/`).

---

## 1. Shared PCBWay Standard 4-Layer `1.6 mm` ENIG Stackup & Controlled Impedance

Both **`OwO Terminal S1`** and **`OwO Pad`** lock the **exact same PCBWay standard 4-layer `1.6 mm` FR-4 TG150+ ENIG stackup** so both boards share identical impedance rules, Fusion Electronics `.dru` presets, solder-mask/stencil specs, and fab-house manufacturing capability.

### 1.1 Locked Layer Stackup (`1-ply 7628` PCBWay Standard Pool — Zero Custom-Stackup Surcharge)

| Layer | Role (Both Boards) | Material / Base Spec | Nominal Finished Thickness | Dielectric Constant ($E_r / D_k$) | Fusion Electronics Layer / Gerber Ext |
|---|---|---|---:|---:|---|
| **Top Mask** | Matte Black LPI Solder Mask | LPI Epoxy (Matte Black) | `0.020 mm` (`0.8 mil`) | `3.5` | `29 tStop` → `.GTS` |
| **L1 (Top)** | **Primary Signal + High-Speed (`USB 2.0`, `QSPI`) + Top Components** | `0.5 oz` base plated to **`1.0 oz` Cu** + ENIG (`2 µin` Au / `120 µin` Ni) | `0.035 mm` (`1.4 mil`) | — | `1 Top` → `.GTL` |
| **Prepreg 1** | **Primary Controlled-Impedance Dielectric** | **PCBWay Std `1 × 7628` (RC ~46%)** | **`0.188–0.196 mm`** (`7.4–7.7 mil`) | **`4.60–4.74`** *(use `4.6` @ 1 GHz)* | — |
| **L2 (Inner 1)** | **Solid Unbroken `GND` Reference Plane** *(zero splits under USB/QSPI!)* | `1.0 oz` (or `0.5 oz` std inner) Cu | `0.035 mm` (`0.0175 mm` if `0.5 oz`) | — | `2 Route2` → `.GL2` |
| **Core** | Structural FR-4 Core (TG150+) | FR-4 Core | `~1.03–1.08 mm` (`40.5–42.5 mil`) | `4.60` | — |
| **L3 (Inner 2)** | **`3V3` / `5V_VBUS` Power Plane Zones + Low-Speed Control** (`EN`, `RST`, `TE`, `RGB_DATA`, `UART0`, `HALL`) | `1.0 oz` (or `0.5 oz` std inner) Cu | `0.035 mm` (`0.0175 mm` if `0.5 oz`) | — | `15 Route15` → `.GL3` |
| **Prepreg 2** | Symmetric Lower Dielectric | **PCBWay Std `1 × 7628` (RC ~46%)** | **`0.188–0.196 mm`** (`7.4–7.7 mil`) | **`4.60–4.74`** | — |
| **L4 (Bottom)** | **Secondary Signal + Stitched `GND` Pour + DNP Recovery Pads** *(+ `OwO Pad` Kailh sockets & per-key LEDs)* | `0.5 oz` base plated to **`1.0 oz` Cu** + ENIG | `0.035 mm` (`1.4 mil`) | — | `16 Bottom` → `.GBL` |
| **Bot Mask** | Matte Black LPI Solder Mask | LPI Epoxy (Matte Black) | `0.020 mm` (`0.8 mil`) | `3.5` | `30 bStop` → `.GBS` |
| **Total Stack** | **Finished Board Thickness** | **IPC-A-600 Class 2** | **`1.60 mm ±10%`** (`~1.56–1.61 mm`) | — | Profile `20 Dim + 46 Mill` → `.GKO` |

> **Stackup Engineering Notes:**
> 1. **Why `7628` is locked over `2116`/`3313`:** `1 × 7628` (`h ≈ 0.19 mm`) is PCBWay's default zero-surcharge 4-layer `1.6 mm` build. Its thicker outer dielectric keeps `90 Ω` USB 2.0 differential traces robust (`0.22–0.26 mm` wide — far above etching limits) and reduces copper-etch sensitivity compared to ultra-thin `3313` (`0.10 mm`).
> 2. **Inner copper weight:** Specifying **`0.5 oz` inner copper** (PCBWay default for 4L 1.6 mm) vs **`1.0 oz` inner copper** changes `7628` pressed height by only `~0.007 mm` (`0.188` vs `0.195 mm`, `<1.5 Ω` impedance shift) while keeping cost lowest. Both boards stay below `1.0 A` total system current, so `0.5 oz` inner planes easily carry `3V3`/`5V` and `GND` with `<10 mV` IR drop (`1.0 oz` inner optional for heavier thermal spreading).
> 3. **Unbroken L2 `GND` rule:** **Never** route signal traces on L2 except zero-length via anti-pads, and **never** split L2 under any USB 2.0 diff pair, QSPI trace, or crystal. The **only** L2 copper void permitted on the entire Terminal board is the `ESP32-S3-WROOM-1` RF antenna keepout (`Section 2`).

### 1.2 PCBWay Prepreg Trade-Off & Controlled Impedance Table (`L1` Coated Microstrip Over `L2 GND`)

Calculated for coated microstrip (`t = 0.035 mm` / `1 oz` outer Cu, `0.020 mm` LPI matte-black mask $E_r = 3.5$, IPC-2141 / Polar Si9000 etch-compensated target range):

| PCBWay Prepreg Option | Pressed Dielectric Height $h$ | $E_r$ | **`90 Ω ±10%` USB 2.0 Diff Pair (`W` / `S`)** | **`50 Ω ±10%` QSPI Single-Ended (`W`)** | Cost / Routing Trade-Off |
|---|---:|---:|---|---|---|
| **`1 × 7628` *(LOCKED BASELINE)*** | **`0.188–0.196 mm`** (`7.4–7.7 mil`) | `4.60` | **`W = 0.24 mm` (`9.45 mil`) / `S = 0.15 mm` (`5.91 mil`)** *(PCBWay CAM tuning band: `W = 0.22–0.26 mm`, `S = 0.15 mm`)* | **`W = 0.31 mm` (`12.2 mil`)** *(or `0.20 mm` short fanout into `FH35C` w/ `33 Ω` series damping)* | **Zero custom-stackup fee**; best etch yield; fits comfortably between `0.5 mm` QFN and `0.4 mm` RP2040 fanout pads. |
| **`1 × 2116` *(Impedance-Control Alt)*** | `0.115 mm` (`4.5 mil`) | `4.40` | `W = 0.17 mm` (`6.7 mil`) / `S = 0.15 mm` (`5.9 mil`) | `W = 0.19 mm` (`7.5 mil`) | Useful if PCBWay CAM selects `2116` for tighter high-density routing; requires selecting `Custom Stackup` / `Impedance Control`. |
| **`1 × 3313` *(Ultra-Thin Alt)*** | `0.100 mm` (`3.9 mil`) | `4.20` | `W = 0.155 mm` (`6.1 mil`) / `S = 0.15 mm` (`5.9 mil`) | `W = 0.165 mm` (`6.5 mil`) | Tighter etch tolerance; unnecessary for USB 2.0 HS / 40 MHz QSPI. |

> **Zero-EQ PCBWay Order Rule:** Route all USB 2.0 differential pairs in Fusion Electronics using the locked **`7628` rule: `W = 0.24 mm`, `S = 0.15 mm` (`9.45 / 5.91 mil`)**. Check **"Impedance Control: Yes"** on PCBWay for production runs (and include the CAM adjustment authorization in `FAB-NOTES.txt`: *"PCBWay CAM may adjust L1 90 Ω USB diff width within 0.20–0.27 mm per production prepreg Polar Si9000 model"*). For early `qty 5` bring-up spins without paid TDR coupons, routing at `0.24 / 0.15 mm` on PCBWay's standard `7628` 4-layer stackup lands natively within **`90 Ω ±7%`** (well inside USB 2.0's `±15%` spec!).

### 1.3 Signal-Specific Routing Rules (Fusion Electronics Net Classes)

| Net Class | Nets Covered (Both Boards) | Target $Z$ | `W` / `S` (`7628` L1) | Length Match / Max Length | Via & Return-Path Rules |
|---|---|---|---|---|---|
| **`USB2_DIFF_90`** | **Terminal (5 pairs):** Host USB-C ↔ `USB2514B`, `USB2514B` Port 1 ↔ Rear USB-C, Port 2 ↔ `ESP32-S3` (`GPIO19/20`), Port 3 ↔ `CP2102N`, Port 4 ↔ `Mill-Max 829` Pogo.<br>**Pad (3 pairs):** `USB4105` ↔ `TS3USB221A`, `Mill-Max 399` ↔ `TS3USB221A`, `TS3USB221A` ↔ `RP2040` (`27 Ω` series). | **`90 Ω ±10%`** diff | **`0.24 mm` / `0.15 mm`** *(keep `≥0.50 mm` clearance to adjacent copper/pours = `≥3× S`)* | Intra-pair skew **`≤ 0.50 mm`** (`~3 ps`, USB 2.0 HS allows `≤ 3.8 mm`); keep all pairs **as short as practical (`< 45 mm`)**. | **Stay on L1 over unbroken L2 `GND`** whenever possible. Zero stubs (`USBLC6-2SC6` routed **straight through** pads, never T-stubbed!). If a layer change is unavoidable, place **2× symmetric `GND` stitching vias** within `0.8 mm` of the signal via pair. |
| **`QSPI_DISP_50`** | **Terminal (`ESP32-S3` `SPI2` IO MUX → `FH35C`):** `DISP_CLK` (`GPIO12`), `DISP_CS` (`GPIO10`), `DISP_D0` (`GPIO11`), `DISP_D1` (`GPIO13`), `DISP_D2` (`GPIO14`), `DISP_D3` (`GPIO9`). | **`50 Ω ±10%`** SE | **`0.31 mm`** trunk *(neck down to `0.15 mm` strictly inside `2.0 mm` of `FH35C` pins)*; spacing **`≥ 0.30 mm`** (`≥2× W_neck`) between lanes. | Match `D0–D3` and `CS` within **`±2.0 mm`** of `DISP_CLK`; total bus length **`≤ 35 mm`** (cleanly supports `40 MHz` in-spec and `80 MHz` headroom). | Place **`33 Ω` (`0603`) series damping resistors** within **`5.0 mm` of `ESP32-S3` pins** on `CLK`, `CS`, `D0–D3`, and `DISP_RST`. Keep L2 `GND` solid underneath; add `GND` guard trace or `≥0.50 mm` gap between `DISP_CLK` and `DISP_D0–D3`. |
| **`XTAL_CLK`** | Terminal `24.000 MHz` (`USB2514B`); Pad `12.000 MHz` (`RP2040`). | Low-C | `0.20 mm`, shortest symmetric paths (`< 6.0 mm`). | Match `XI`/`XO` within `0.5 mm`. | Place crystal + load caps on L1 right next to IC pins; surround on L1 with `GND` guard ring stitched to L2 `GND`; keep **NO power/high-speed traces** under crystal on L3/L4. |
| **`PWR_5V_3V3`** | `5V_VBUS`, `VBUS_P1`, `VBUS_P4`, `5V_SYS`, `3V3`, `OLED_VDD3V3`, `OLED_ELVDD` (`+3.6 V`), `OLED_ELVSS` (`-3.61 V`). | Low-Z | **`≥ 0.50 mm`** (`20 mil`) minimum for `5V`/`3V3` branches; **`≥ 0.40 mm`** for `ELVDD`/`ELVSS` (`72.4 mA` max); polygon pours on L3 (`≥ 0.30 mm` isolation). | Keep `TPS562201` SW node polygon **tiny & tight**; `LM27762` `C_FLY` (`1 µF`) & `C_CP` (`2.2 µF`) loops `< 3.0 mm`. | Dual `0.30 mm` drill vias (`0.60 mm` pad) per `≥ 500 mA` power transition; `100 nF` decoupling caps within `2.0 mm` of every IC power pin. |
| **`RGB_DATA`** | `ESP32-S3` RMT → `SN74LV1T34` → `6× SK6812MINI-E`; `RP2040` PIO → `SN74LV1T34` → `6× SK6812MINI-E`. | — | `0.20 mm` (`8 mil`). | Place `220 Ω` series resistor directly at `SN74LV1T34` output + `10 kΩ` pull-down at input. | Keep away from `ESP32` RF keepout and `USB2_DIFF_90` pairs (`≥ 0.50 mm` spacing). |

### 1.4 Fusion Electronics Global DRC Ruleset (Locked PCBWay Safe Floor)

Configure these values in Fusion Electronics **Design Rules (`.dru`)** before routing (comfortably above PCBWay's `3.5 mil` extreme floor to guarantee **zero standard-pool surcharge** and high yield):

- **Minimum Trace Width:** `0.15 mm` (`6 mil`) general signal (`0.127 mm` / `5 mil` allowed strictly for `FH35C` / `RP2040` / `TS3USB221A` pad escape necks).
- **Minimum Trace-to-Trace / Pad Clearance:** `0.15 mm` (`6 mil`) general (`0.127 mm` / `5 mil` allowed strictly inside `0.40 mm` pitch `RP2040` / `TS3USB221A` courtyards).
- **Minimum Via Drill / Pad:** **`0.30 mm` drill / `0.60 mm` outer pad** (`0.15 mm` annular ring — zero PCBWay micro-via surcharge! Never drop below `0.20 mm` drill / `0.45 mm` pad).
- **Copper-to-Board-Outline / Milled-Slot Clearance:** **`0.40 mm`** (`0.50 mm` recommended along routed perimeter and `SK6812MINI-E` cutouts; **`0.30 mm`** minimum for edge-castellated or USB-C TH shield slots).
- **NPTH Drill-to-Copper Clearance:** **`≥ 0.50 mm`** around all `M2.5`/`M2.0` NPTH mounting holes, Kailh `Ø3.0`/`Ø4.0`/`Ø1.7 mm` MX holes, and alignment holes.
- **Solder Mask Expansion (`tStop` / `bStop`):** `0.05 mm` (`2 mil`) per side standard; `0.00 mm`–`0.035 mm` on `0.40 mm` pitch `RP2040`/`TS3USB221A` and `0.30 mm` staggered `FH35C` (see Section 3.1).
- **Silkscreen Minimum Width / Height:** `0.15 mm` line width / `0.80 mm` text height; clip all silkscreen `≥ 0.15 mm` clear of exposed solder pads (`tStop`/`bStop`).

---

## 2. RF Antenna Keepout Inside Matte-Black CNC 6061 Aluminum (`ESP32-S3-WROOM-1-N16R8`)

### 2.1 The Enclosure Physics Problem (and How `S1` Solves It)

`ESP32-S3-WROOM-1-N16R8` (`25.5 × 18.0 × 3.1 mm`) integrates a `2.4 GHz` PCB meander antenna occupying the outer **`7.0 × 18.0 mm`** nose of the module. Espressif's Hardware Design Guidelines specify `≥ 15 mm` open-air clearance from metal — **which a monolithic `78 × 58 × 47 mm` CNC `6061-T6` aluminum shell + `C36000` brass base physically cannot offer in all directions.**

However, **`OwO Terminal S1` has a built-in natural RF aperture**: the continuous, non-conductive **`2.2 mm` high smoky polycarbonate Diffuser Rim (`Z = 4.5–6.7 mm`)** wrapping the entire `268 mm` perimeter between the upper `6061-T6` aluminum shell (`Z ≥ 6.7 mm`) and the lower `C36000` brass skirt (`Z ≤ 4.5 mm`). At `2.45 GHz`, a half-wavelength in polycarbonate ($\varepsilon_r \approx 2.9$) is **`λ_g / 2 ≈ 36 mm`** — meaning the `-X` span of the Diffuser Rim between the front/rear `M2.5` fasteners (`Y = 10.0 mm` to `Y = 50.0 mm` → **`40.0 mm` clear dielectric span!**) naturally acts as a **resonant circumferential slot aperture** — **provided we eliminate two Faraday-cage traps!**

### 2.2 Critical Faraday-Cage Traps Caught & Locked Mitigations (PCB `#7` + CAD `#8`)

In the initial visual CAD (`build_blowout.py`), the motherboard sits at `Z = 7.30–8.90 mm` with the antenna tip at `X_world = -34.55 mm` (`Z_ant = 9.75 mm`). Two metal features sit dangerously close to the antenna and **MUST** be relieved in production CAD `#8` and PCB `#7`:

1. **Trap 1 — Stepped Internal Brass Ballast Directly Under the Antenna:**
   - *Problem:* `T_BrassBallastStep` (`X_world ∈ [-34.4, +34.4]`, top `Z = 6.20 mm`) sits only **`1.10 mm` below the PCB bottom** (`Z = 7.30 mm`) directly beneath the `18 × 7 mm` antenna, completely shorting the antenna's near-field and blocking radiation down into the `Z = 4.5–6.7 mm` polycarbonate Diffuser Rim.
   - *Locked Mitigation (CAD `#8` Brass Base):* Mill an **RF Relief Pocket** in the stepped internal brass ballast on the `-X` side spanning **`X_world = -34.4 to -20.0 mm` (`14.4 mm` wide)** × **`Y_world = 14.0 to 42.0 mm` (`28.0 mm` long)** down to the base floor **`Z = 3.50 mm`** (keeping `2.05 mm` solid brass above the `Z = 1.45 mm` silicone foot recess).
   - *Result:* Creates **`≥ 5.40 mm` vertical air clearance** beneath the PCB antenna (`Z = 3.50 → 8.90 mm`) and opens an **unobstructed direct line-of-sight window** straight out through the `-X` `Z = 4.5–6.7 mm` smoky polycarbonate Diffuser Rim! (Mass loss is only `~1.09 cm³ ≈ 9.2 g` of brass — negligible on a `~160 g` brass base.)

2. **Trap 2 — `-X` CNC Aluminum Inner Wall Proximity (`2.05 mm` Default Gap):**
   - *Problem:* The standard `2.4 mm` shell wall places solid grounded aluminum at `X_world = -36.6 mm`, just **`2.05 mm`** laterally from the antenna tip (`X_world = -34.55 mm`) at the exact elevation of the antenna (`Z = 9.75 mm`).
   - *Locked Mitigation (PCB `#7` + CAD `#8` Shell):*
     - **Shift `ESP32-S3-WROOM-1` slightly inward by `+1.50 mm` in `+X`** (or keep antenna overhang flush with a `1.5 mm` local PCB notch): place module center at **`X_world = -20.30 mm, Y_world = 28.00 mm`** (`X_pcb = 14.70 mm, Y_pcb = 22.00 mm`), putting the antenna tip at **`X_world = -33.05 mm`** (`X_pcb = 1.95 mm`) and the shield edge at `X_world = -26.05 mm` (`X_pcb = 8.95 mm`).
     - **Local Internal `-X` Shell Relief Pocket (CAD `#8`):** Locally step the `-X` inner aluminum wall over `Y_world = 14.0–42.0 mm`, `Z = 6.7–14.5 mm` (below the lowest `Z = 13.5 mm` exterior CNC flank rib, which only cuts `1.15 mm` deep!) to `1.5 mm` wall thickness (`X_inner = -37.5 mm`, clear of ribs!).
     - *Result:* Lateral antenna-to-aluminum clearance increases from `2.05 mm` → **`4.45 mm`** (more than **2×** improvement!) while keeping the antenna centered right above the `Z = 4.5–6.7 mm` polycarbonate slot window!
     - **Slot Continuity Rule (CAD `#8`):** Do **NOT** place any metallic alignment pins, EMI gaskets, or screws along the `-X` Diffuser Rim between `Y_world = 10.0 mm` and `Y_world = 50.0 mm`. Keep the `4× M2.5` screws strictly at the 4 corners (`Y = 10 / 50 mm`) so the `40.0 mm` `-X` polycarbonate rim stays an unbroken `λ_g / 2` dielectric slot.

### 2.3 Exact PCB RF Keepout Rules (`OwO Terminal S1` `.fbrd`)

| Parameter | Locked Specification (PCB Coords, Origin = Bottom-Left) | Verification Check |
|---|---|---|
| **Module Center (`ESP32-S3-WROOM-1-N16R8`)** | **`X_pcb = 14.70 mm, Y_pcb = 22.00 mm`** (`X_world = -20.30, Y_world = +28.00`), rotated `180°` (antenna facing `-X`) | Shield occupies `X_pcb = 8.95..27.45`, `Y_pcb = 13.00..31.00`. |
| **Module Antenna Footprint (`7.0 × 18.0 mm`)** | `X_pcb = 1.95..8.95 mm`, `Y_pcb = 13.00..31.00 mm` | Flush with `-X` RF keepout zone. |
| **Mandatory Zero-Copper Keepout (L1, L2, L3, L4)** | **`X_pcb = 0.00..9.50 mm`**, **`Y_pcb = 10.50..33.50 mm`** (`9.5 × 23.0 mm` total) | **ZERO copper traces, ZERO ground/power pours, ZERO vias, ZERO test pads, ZERO silkscreen/order numbers on ALL 4 layers!** |
| **Optional PCB FR-4 Cutout Under Antenna** | Recommended: route a **`7.5 × 19.0 mm` U-notch** (`X_pcb = 0.00..7.50`, `Y_pcb = 12.50..31.50`) on `20 Dimension` / `46 Milling` so the `7.0 × 18.0 mm` PCB antenna overhangs pure air (`ε_r = 1.0`) right over the brass relief & Diffuser Rim! | Eliminates `1.6 mm` FR-4 dielectric detuning (`ε_r = 4.6`) beneath the meander trace and leaves `≥12.5 mm` solid FR-4 to the front/rear mounting corners. |
| **Adjacent `-X` Perimeter `SK6812MINI-E` LEDs** | Shift the two `-X` LEDs out of the antenna's lateral keepout: **`(-32.2, 12.0)`** (`X_pcb = 2.8, Y_pcb = 6.0`) and **`(-32.2, 44.5)`** (`X_pcb = 2.8, Y_pcb = 38.5`) | Guarantees **`≥ 4.5 mm`** clearance from LED copper/body to the `Y_pcb = 10.5..33.5` antenna keepout edge. |
| **Ground Return Stitching Along Shield Edge** | Place a fence of `0.30 mm` `GND` stitching vias (`2.0 mm` pitch) immediately along the **shield-side boundary** (`X_pcb = 9.80 mm`, `Y_pcb = 12.0..32.0 mm`) tying `ESP32` GND pads to L2 `GND`. | Defines a sharp, low-inductance RF counterpoise right behind the antenna feedpoint. |

```text
  CROSS-SECTION AT Y_world = 28.0 mm (Looking +Y toward Rear Wall)

    -X Outer Alu (X=-39.0)
     │ 1.5mm relieved wall (Z=6.7..14.5)
     │  ┌──────────────────────────────────────────────────────┐ Z=47.0 / 35° Ramp
     │  │         6061-T6 Matte-Black CNC Shell                │
     │  │  <-- 4.45 mm -->                                     │
     │  │  (Air)   [ESP32 Ant] [=== ESP32 RF Shield ===]       │ Z=9.75 (Ant)
     │  │          (U-Notch)   ══════════════════════════════  │ Z=7.30..8.90 PCB
     ├──┤          ↑ ≥5.40 mm vertical clearance               │
     │PC│  ◄═══════╪═══ Direct RF Slot Path (Z=4.5..6.7 mm)    │
     ├──┤          ↓     (Brass Relief: X=-34.4..-20.0)        │
     │  │  ┌───────┴─────────┐  ┌──────────────────────────┐   │ Z=4.50..6.20 Ballast
     │  └──┤ Brass Floor 3.5 ├──┤ Stepped Brass Ballast    │   │ Z=1.00..4.50 Skirt
     └─────┴─────────────────┴──┴──────────────────────────┘   │ Z=0.00..1.00 Silicone
         Diffuser Rim (2.2 mm Smoky PC, 40 mm clear span)
```

### 2.4 Honest RF Link Budget & Validation Gate

- **Expected Attenuation:** With the U-notch overhang + brass relief pocket + `4.45 mm` shell relief + `40 × 2.2 mm` PC Diffuser Rim slot window, expect **`−6 to −12 dB`** radiated loss compared to an open-air dev board. Because **USB-C is primary** and Wi-Fi/BLE is optional desk-range connectivity (`1–10 m` to AP, typical open-air RSSI `-35 to -55 dBm` → `-45 to -67 dBm` enclosed vs `-85 dBm` minimum usable), link margin remains **`+18 to +40 dB`**.
- **Prototype Bring-Up Gate:** Measure Wi-Fi RSSI and `iperf`/ping packet loss at `5 m` (non-line-of-sight) on **CNC Proto #1** comparing bare PCB vs fully assembled shell+base.
- **Zero-Redesign v2 Escape Hatch:** `ESP32-S3-WROOM-1U-N16R8` (identical footprint, `u.FL` connector instead of PCB antenna) is a **100% pin-compatible drop-in** on the exact same PCB — an adhesive `2.4 GHz` FPC antenna can adhere directly inside the polycarbonate Diffuser Rim if a future Wi-Fi-first variant ever demands `0 dB` metal loss.

---

## 3. Fine-Pitch & PCBA Yield DFM Rules (PCBWay Zero-EQ Checklist)

### 3.1 `Hirose FH35C-45S-0.3SHW(50)` (`0.3 mm` Staggered Pitch Display ZIF)

Because `FH35C-45S-0.3SHW(50)` alternates odd and even pins across two staggered rows (**`0.30 mm` effective pitch, `0.60 mm` intra-row pitch**), its manufacturability on matte-black ENIG is dramatically cleaner than a linear `0.30 mm` pitch connector — **if you follow Hirose's exact land & stencil drawing**:

| DFM Parameter | Locked Specification | Why (Zero-EQ Rationale) |
|---|---|---|
| **Surface Finish** | **ENIG (`2 µin` Au / `120 µin` Ni) — MANDATORY.** Never substitute HASL. | HASL tin domes (`25–50 µm` variance) cause open leads and bridges across 45 staggered `0.30 mm` pads. |
| **Copper Land Pattern (NSMD)** | **Front/Short Row:** `0.30 × 0.65 mm`; **Rear/Long Row:** `0.30 × 0.80 mm`; **`0.60 mm` intra-row pitch** → **`0.30 mm` copper-to-copper gap** between adjacent pads in the same row! | Non-Solder-Mask-Defined (NSMD) maximizes copper adhesion and etching accuracy. |
| **Solder Mask Bridge vs Gang Opening** | **Keep individual `0.05 mm` mask expansion** (`0.20 mm` matte-black mask web between same-row pads — exceeds PCBWay's `0.127 mm` / `5 mil` matte-black dam floor!). Authorize PCBWay CAM in `FAB-NOTES.txt` to gang-open only if a specific local web drops `< 0.127 mm`. | Preserves matte-black solder-mask dams between all 22/23 adjacent same-row leads, virtually eliminating reflow solder bridges. |
| **Stencil Thickness & Apertures (`.GTP`)** | **`0.10 mm` (`4 mil`) electropolished laser-cut stainless stencil.** Reduced Hirose apertures: **`0.23 × 0.55 mm`** (short pads) and **`0.23 × 0.65 mm`** (long pads) — **`~65%` area, `0.035 mm` inset per side** with `0.05 mm` corner radii. | Matches Hirose official metal-mask spec (`Area Ratio ≈ 0.81 > 0.66` IPC-7525 minimum for clean paste release without bridging!). |
| **Mechanical Retention Tabs (`Pins 46, 47`)** | Tie both metal retention tabs to `L1`/`L2` `GND` with `2× 0.30 mm` vias each; `1:1` stencil paste. | Anchors connector body against ZIF back-flip latch actuation torque during hand assembly. |
| **Component Courtyard / Actuator Clearance** | Keep **zero tall components (`> 1.5 mm`) within `4.0 mm`** of the rear back-flip latch edge and front FPC entry slot (`52°` entry clearance). | Allows ESD tweezers to seat the `18 mm` Kapton FPC tail and flip the actuator cleanly during Step 2 hand assembly. |

### 3.2 QFN, WSON, UQFN & SOT-583 Package DFM Matrix (Thermal Vias & Paste Windowpaning)

> **Critical CAD/BOM Verification Catches Locked Here:**
> 1. **`Silicon Labs CP2102N-A02-GQFN28`** is a **`5.0 × 5.0 mm` QFN-28** (`0.50 mm` pitch), **NOT** `4.0 × 4.0 mm` (which is the QFN-24 variant mocked in `build_blowout.py`). Reserve a full **`5.8 × 5.8 mm`** courtyard in `.fbrd`.
> 2. **`TI TPS2116DRLR` (`SOT-583` / TI `DRL0008A`)** is an 8-pin perimeter-leaded **`1.6 × 2.1 mm`** package with **NO exposed bottom thermal pad**! Do **not** add a fake center thermal pad under `TPS2116DRLR`; dissipate heat via wide L1 copper pours on `VOUT` (Pins 2 & 7 tied), `VIN1` (Pin 3), `VIN2` (Pin 6), and `GND` (Pin 1) with stitched vias outside the package body.

| Device & Board | Package & Body | Pitch | Exposed Thermal Pad (`GND`) | Thermal Via Array (Tent/Plug) | Stencil Paste Reduction (`.GTP`) | Matte-Black Mask Dam Note |
|---|---|---:|---|---|---|---|
| **`TI LM27762DSSR`** *(Terminal)* | `12-WSON` (`3.0 × 2.0 mm`) | `0.50 mm` | **`1.60 × 1.50 mm`** *(Tie to `GND`)* | **`2 × 2` (`4×`)** `0.30 mm` drill / `0.55 mm` pad, **tented on L4** (or IPC-4761 Type VII via-in-pad filled if budget allows; tented bottom + windowpane paste between vias prevents wicking at standard cost) | **`2 × 2` windowpane**, **`55–60%`** total area (`~0.60 × 0.55 mm` per pane, centered away from via drills) | `0.25 mm` pad gap → `0.15 mm` mask dam OK. |
| **`Microchip USB2514B-AEZC`** *(Terminal)* | `36-SQFN` (`6.0 × 6.0 mm`) | `0.50 mm` | **`3.70 × 3.70 mm`** *(Tie to `GND`)* | **`3 × 3` (`9×`)** `0.30 mm` drill / `0.55 mm` pad on `1.10 mm` pitch, tented on L4 | **`3 × 3` windowpane**, **`55–60%`** total area (`~0.95 × 0.95 mm` per pane) | `0.25 mm` pad gap → `0.15 mm` mask dam OK. |
| **`Silicon Labs CP2102N-A02-GQFN28`** *(Terminal)* | `28-QFN` (**`5.0 × 5.0 mm`**) | `0.50 mm` | **`3.35 × 3.35 mm`** *(Tie to `GND`)* | **`3 × 3` (`9×`)** `0.30 mm` drill / `0.55 mm` pad on `1.00 mm` pitch, tented on L4 | **`2 × 2` or `3 × 3` windowpane**, **`55–65%`** total area | `0.25 mm` pad gap → `0.15 mm` mask dam OK. |
| **`Raspberry Pi RP2040`** *(Pad)* | `QFN-56` (`7.0 × 7.0 mm`) | **`0.40 mm`** | **`3.10 × 3.10 mm`** *(Pin 57 `GND` — mandatory!)* | **`3 × 3` (`9×`)** `0.30 mm` drill / `0.55 mm` pad on `0.95 mm` pitch, tented on opposite layer | **`2 × 2` windowpane**, **`55–60%`** total area (`1.15 × 1.15 mm` per pane) | `0.20 mm` pad width → `0.20 mm` copper gap → `0.10 mm` web (**below `0.127 mm` matte-black dam limit!**). Use **gang-opened mask perimeter** (`tStop` continuous around each 14-pin side) + `0.10 mm` stencil w/ `0.18 mm` paste width to avoid peeling matte-black slivers! |
| **`TI TS3USB221ARSER`** *(Pad)* | `UQFN-10` (`2.0 × 1.5 mm`) | **`0.40 mm`** | *None* | *None* (`GND` via adjacent to Pin 5) | `85–90%` lead aperture width (`0.18 mm`) on `0.10 mm` stencil | **`0.40 mm` pitch:** Gang-open mask per side on matte black (`Alt: onsemi FSUSB42MUX` `MSOP-10` `0.50 mm` gull-wing if hand-rework priority). |
| **`TI TPS2116DRLR`** *(Pad)* | `SOT-583` (`1.6 × 2.1 mm`) | `0.50 mm` | ***None*** *(leaded DRL0008A!)* | **`2×` `0.30 mm` vias adjacent** to `VOUT` (Pins 2&7) & `GND` (Pin 1) pours — **NOT under body** | `90–100%` standard lead paste (`0.25 mm` pad / `0.22 mm` aperture) | `0.25 mm` gap → `0.15 mm` mask dam OK. |
| **`ESP32-S3-WROOM-1-N16R8`** *(Terminal)* | SMD Module (`25.5 × 18.0 mm`) | `1.27 mm` | **`9-pad (3×3) `GND` matrix`** (`Pin 41`, `3.9 × 3.9 mm` overall) | `1×` `0.30 mm` tented via per sub-pad (9 vias total) | **`60%` paste coverage** across the 9 sub-pads to prevent module tilt/float during reflow | `0.57 mm` gap → wide mask dams OK. |

### 3.3 Fiducials, Matte-Black Solder Mask, Cutouts & MSL Handling

1. **Fiducial Marks (Mandatory for `0.30 mm` `FH35C` & `0.40 mm` `RP2040` Optical Alignment):**
   - **Global Board Fiducials (`3×` per board, Top + Bottom if double-sided):** `Ø1.00 mm` bare ENIG copper circle inside a **`Ø2.00 mm` solder-mask opening (`tStop`/`bStop`)** and `Ø3.00 mm` silkscreen/copper keepout. Place in an **asymmetric L-pattern** (never symmetric!) `≥ 3.5 mm` from board edges (e.g., Terminal `(8.5, 4.0)`, `(61.5, 4.0)`, `(8.5, 44.0)`; Pad `(8.0, 4.0)`, `(64.0, 4.0)`, `(8.0, 30.5)`).
   - **Local Fine-Pitch Fiducials (`2×` diagonal per IC):** Place `2×` `Ø1.00 mm` / `Ø2.00 mm` local fiducials diagonally across:
     - **`Hirose FH35C-45S-0.3SHW(50)`** (Terminal)
     - **`Microchip USB2514B-AEZC`** (Terminal)
     - **`Raspberry Pi RP2040`** (Pad)
   - **Panel Rail Fiducials (`3×` asymmetric L-pattern)** on the `5.0 mm` breakaway tooling rails + `4× Ø3.00 mm` NPTH panel tooling holes (`5.0 mm` from rail corners).
2. **Matte-Black Solder Mask Rules (PCBWay Advanced LPI Limits):**
   - Matte-black LPI requires **`≥ 0.127 mm` (`5 mil`)** minimum solder-mask bridge (dam) vs `0.10 mm` (`4 mil`) for green.
   - Any pitch `< 0.50 mm` (`RP2040` `0.40 mm`, `TS3USB221A` `0.40 mm`) MUST intentionally use **gang-opened solder mask windows** along the pin rows instead of letting PCBWay strip fragile slivers during CAM — eliminating a guaranteed EQ!
   - All `0.50 mm` pitch ICs (`USB2514B`, `CP2102N`, `LM27762`, `TPS2116`, `USB4105`) and `0.60 mm` intra-row `FH35C` maintain `≥ 0.15 mm` matte-black dams cleanly.
3. **Reverse-Mount `SK6812MINI-E` Cutouts & `GCT USB4105` Slots (`46 Milling` Layer):**
   - Each reverse-mount `SK6812MINI-E` (`3.2 × 2.8 mm` body) requires a **`3.40 × 3.00 mm` non-plated milled cutout** (`R0.50 mm` inner corner radii so PCBWay's `Ø0.8–1.0 mm` router bit mills it in one pass without an EQ) drawn on Fusion Electronics **`46 Milling`** and merged into `.GKO`!
   - Each `GCT USB4105-GF-A` has **`4×` plated through-hole (PTH) shield slots** (`0.60 × 1.80 mm` / `0.60 × 2.00 mm` per GCT drawing). Draw the slot outline on `46 Milling` AND keep full copper pads on L1–L4 so PCBWay plates the shield slots cleanly (note *"Plated slots on USB-C receptacles — see GKO & PTH drill"* in `FAB-NOTES.txt`).
   - **MSL 3 Baking Warning (`FAB-NOTES.txt`):** Both `SK6812MINI-E` and `ESP32-S3-WROOM-1-N16R8` are **moisture-sensitive (`MSL 3–4`)** — explicitly instruct PCBWay PCBA to bake reels (`125 °C` / `60 °C` per vendor spec) if opened `> 24 h` before reflow to prevent LED package delamination/popcorning!

### 3.4 SMT Side Strategy & Panelization Strategy (PCBWay Turnkey PCBA)

| Attribute | `OwO Terminal S1` (`70.0 × 48.0 mm`) | `OwO Pad` (`72.0 × 34.5 mm`) |
|---|---|---|
| **SMT Assembly Sides** | **100% Single-Sided Top SMT (L1 only)** — `.GTP` stencil only; L4 holds `GND` pour, thermal via tenting, and `3×` DNP ENIG bench recovery pads (`GND`/`EN`/`GPIO0`). | **Double-Sided SMT (L1 + L4)** — **Top (L1):** `USB4105`, `RP2040`, `GD25Q16E`, `12 MHz` xtal, `TPS2116`, `TS3USB221A`, `TPS7A2033`, `2× USBLC6`, `SN74LV1T34`, `3×` reverse-mount down-firing rim LEDs; **Bottom (L4):** `3× Kailh CPG151101S11` hot-swap sockets, `3×` reverse-mount up-firing per-key LEDs, DNP `BOOTSEL`/`GND` pads. Export BOTH `.GTP` & `.GBP` + `Assembly-Top/Bottom.pdf`. |
| **Why Bare Single Boards Fail Conveyor Minimum** | `48.0 mm < 50.0 mm` PCBWay conveyor minimum + overhanging `USB4105` rear shells + `SK6812MINI-E` LEDs `2.8 mm` from `±X` edges. | `34.5 mm < 50.0 mm` PCBWay conveyor minimum + overhanging `USB4105` rear shell + front LEDs `2.5 mm` from edge. |
| **Mixed Panel Allowed?** | **NO — Order as 2 Separate PCBWay PCBA Line Items!** Mixing single-sided Terminal + double-sided Pad in one panel triggers PCBWay's multi-design panel surcharge and forces a double-sided stencil across the Terminal unnecessarily. | Separate PCBWay PCBA line item sharing the identical 4L `1.6 mm` ENIG stackup & Tier-1 BOM reels (`TPS7A2033`, `USBLC6`, `SN74LV1T34`, `SK6812MINI-E`, `USB4105`, `0603` passives). |
| **Locked Panelization Method** | **Tab-Routed (`2.0 mm` Route Gap + Mouse-Bites) inside `5.0 mm` Perimeter Tooling Rails.** *(Do NOT use V-score on `±X`/`+Y` edges — V-score cannot cut `R1.4 mm` rounded corners, risks shearing overhanging `USB4105` shells, and would encroach on the `-X` `ESP32` U-notch!)* | **Tab-Routed (`2.0 mm` Route Gap + Mouse-Bites) inside `5.0 mm` Perimeter Tooling Rails.** *(Protects `R1.2 mm` rounded corners and overhanging `USB4105` at `X = -26.0`.)* |
| **Recommended Array Size** | **Proto (qty 5–10):** `1 × 2` (`80.0 × 108.0 mm` panel incl. `5.0 mm` rails).<br>**Batch (qty 25–100):** `2 × 2` (`152.0 × 108.0 mm` panel). | **Proto (qty 5–10):** `1 × 2` (`82.0 × 81.0 mm` panel incl. `5.0 mm` rails).<br>**Batch (qty 25–100):** `2 × 3` (`156.0 × 117.5 mm` panel). |
| **Mouse-Bite Tab Geometry** | **`2.5 mm` wide breakaway tabs**, **`4× Ø0.55 mm` NPTH drill holes @ `0.85 mm` pitch** inset **`0.20 mm` inside the board outline** so snapped fiberglass burrs sit recessed and never bind inside the CNC aluminum cavity! Place tabs ONLY on copper-free straight edges away from `USB4105` and the `ESP32` antenna U-notch. | Same **`2.5 mm` tab / `4× Ø0.55 mm` @ `0.85 mm` pitch** inset `0.20 mm` inside outline, placed away from `USB4105` (`X = -26.0`) and `Mill-Max 399` (`X = 0.0`). |

### 3.5 Speakerless `ADR-0010` Update to `FAB-NOTES.txt` (Zero-EQ Delta)

When generating `FAB-NOTES.txt` from `.claude/skills/pcbway-package/references/pcb-pcba-schemas.md`, apply these exact `ADR-0010` corrections before uploading:
- **Remove legacy audio references:** Delete `MAX98357A` (TQFN-16) and `470 µF` bulk capacitor from BOM, CPL, and `Assembly-Top.pdf` callouts.
- **Explicit stackup & impedance block:** Specify `4L FR-4 TG150+ 1.6 mm ±10%`, `PCBWay Std 1×7628 Prepreg`, `1 oz outer / 0.5 oz inner`, `ENIG 2U"`, `Matte Black Mask / White Silk`, `90 Ω ±10% USB 2.0 diff (W=0.24 mm / S=0.15 mm on L1→L2 GND, CAM adjust authorized)`, `50 Ω ±10% QSPI (L1→L2 GND)`.
- **Explicit stencil & MSL block:** Specify **`0.10 mm` (`4 mil`) electropolished laser stencil**, `55–60%` windowpane paste on QFN/WSON thermal pads, **gang mask opening on `0.40 mm` pitch `RP2040`/`TS3USB221A`**, **bake MSL-3 `SK6812MINI-E` & `ESP32-S3-WROOM-1` prior to reflow**, and **keep PCBWay order number strictly off the `ESP32` RF keepout** (prefer *"Remove order number"*).

---

## 4. Board Outlines, Connector Coordinate Lock Maps & Mechanical Keepouts

### 4.1 Unified Coordinate Convention (MCAD World ↔ Fusion Electronics `.fbrd`)

- **MCAD World Frame `(X_w, Y_w, Z_w)`** (`ADR-0010` & `build_blowout.py`):
  - `X_w = 0.0 mm`: Centerline of both docked enclosures (`+X` = Right, `-X` = Left facing the screen).
  - `Y_w = 0.0 mm`: Vertical magnetic dock seam between Terminal (`Y_w ∈ [0, +58]`) and `OwO Pad` (`Y_w ∈ [-40, 0]`).
  - `Z_w = 0.0 mm`: Desk surface (`Z_w = 4.5–6.7 mm` = Coplanar smoky PC Diffuser Rim on BOTH units).
- **Fusion Electronics `.fbrd` Frame `(X_pcb, Y_pcb)`:**
  - Board origin `(0.00, 0.00)` sits at the **bottom-left corner** of each board's bounding box (looking down at **L1 Top**, `+Y_pcb` pointing toward the rear wall `+Y_w`) so Gerbers, Excellon Drills, and Pick-and-Place (`CPL.csv`) contain strictly positive millimeter coordinates.

---

### 4.2 Board A — `OwO Terminal S1` Single Motherboard (`70.0 × 48.0 mm`)

- **Transform:** **`X_pcb = X_w + 35.00 mm`** (`[0.00, 70.00]`), **`Y_pcb = Y_w − 6.00 mm`** (`[0.00, 48.00]`).
- **Outline & Z-Datum:** `70.00 × 48.00 × 1.60 mm`, corner radius **`R = 1.40 mm`** (plus optional `-X` antenna U-notch `X_pcb = 0.00..7.50, Y_pcb = 12.50..31.50`).
- **Elevation & Clearance:** **`Z_PCB_BOT = 7.30 mm`**, **`Z_PCB_TOP = 8.90 mm`** (seated on `4× Ø5.2 mm` brass base standoffs). Tallest Top SMT component is `ESP32-S3-WROOM-1` (`3.15 mm` → `Z = 12.05 mm`) and `Mill-Max 829` pogo riser (`Z_center = 14.80 mm` at front edge); lowest `35.0°` AMOLED pocket backing wall is **`Z = 20.56 mm`** (`Y_w = 4.71`) → **`≥ +8.5 mm` vertical clearance** above all silicon!

#### Terminal `S1` Locked Coordinate Table (Every Mechanically Constrained Feature)

| Feature / Part (MPN) | World `(X_w, Y_w)` mm | **PCB `(X_pcb, Y_pcb)` mm** | World `Z` Datum (mm) | Footprint / Mechanical Keepout Rule |
|---|---|---|---|---|
| **Board Outline (`20 Dimension`)** | `X ∈ [-35, +35]`<br>`Y ∈ [+6, +54]` | **`(0.00, 0.00)` → `(70.00, 48.00)`** | `Z = 7.30–8.90` | `R1.40 mm` 4 corners; `≥1.5 mm` X / `≥2.5 mm` Y air gap inside `73.2 × 53.2 mm` CNC cavity. |
| **Mounting Hole `MH1` (Front-Left)** | `(-30.50, +10.00)` | **`(4.50, 4.00)`** | Standoff `Z = 7.30` | `Ø2.70 mm` NPTH (M2.5 clearance), `Ø4.50 mm` ENIG ring (`GND` optional via 0 Ω or direct chassis), **`Ø5.60 mm` component/trace keepout**. |
| **Mounting Hole `MH2` (Front-Right)** | `(+30.50, +10.00)` | **`(65.50, 4.00)`** | Standoff `Z = 7.30` | Same (`Ø2.70 mm` drill / `Ø5.60 mm` keepout). |
| **Mounting Hole `MH3` (Rear-Left)** | `(-30.50, +50.00)` | **`(4.50, 44.00)`** | Standoff `Z = 7.30` | Same (`Ø2.70 mm` drill / `Ø5.60 mm` keepout). |
| **Mounting Hole `MH4` (Rear-Right)** | `(+30.50, +50.00)` | **`(65.50, 44.00)`** | Standoff `Z = 7.30` | Same (`Ø2.70 mm` drill / `Ø5.60 mm` keepout). |
| **Rear Host USB-C (`J1`: `GCT USB4105-GF-A`)** | `(-14.00, +53.90)` *(rear lip @ `Y_w ≈ 55.6`)* | **`X_pcb = 21.00`**, rear edge **`Y_pcb = 48.00`** | **`Z_center = 10.50`** (`8.90 + 1.58 = 10.48`) | Top-mount L1; `4×` PTH shield slots (`46 Milling`); `5.1 kΩ` CC1/CC2 + `USBLC6-2SC6` immediately in front (`Y_pcb ≈ 42.0`). |
| **Rear Hub Port 1 USB-C (`J2`: `GCT USB4105-GF-A`)** | `(+14.00, +53.90)` | **`X_pcb = 49.00`**, rear edge **`Y_pcb = 48.00`** | **`Z_center = 10.50`** (`8.90 + 1.58 = 10.48`) | Top-mount L1; `4×` PTH shield slots; `USBLC6-2SC6` (`Y_pcb ≈ 42.0`) + `TPS2553DBVR` (`X_pcb ≈ 56.5, Y_pcb ≈ 39.8`). |
| **Front Magnetic Pogo Dock (`J3`: `Mill-Max 829-22-004-20-001101` via Riser)** | `(0.00, +8.50)` *(PTH row inset `2.5 mm` from front PCB edge)* | **`X_pcb = 35.00, Y_pcb = 2.50`**<br>Pins (`2.54 mm` pitch):<br>• P1 `GND`: **`(31.19, 2.50)`**<br>• P2 `D-`: **`(33.73, 2.50)`**<br>• P3 `D+`: **`(36.27, 2.50)`**<br>• P4 `+5V`: **`(38.81, 2.50)`** | **`Z_pogo = 14.80`** (**`ΔZ = +5.90 mm`** above `Z_PCB_TOP = 8.90`!) | **CRITICAL Z-RISER LOCK:** Standard `Mill-Max 829` R/A plunger height is `2.54 mm`, not `5.90 mm`. Mount `Mill-Max 829` on a tiny `14.0 × 6.0 mm` vertical 4-pin riser/carrier board (or extended-tail header + `3.36 mm` LCP spacer) soldered into these `4× Ø1.00 mm` PTH holes (`Ø1.80 mm` pads) so plungers exit dead-center at `Z = 14.80 mm, Y_w = 0.0 mm`. Keep `X_pcb = 27.0..43.0, Y_pcb = 0.0..5.5` clear of other parts. |
| **Hall Dock Sensor (`U_HALL`: `TI DRV5032FA/DU`)** | `(-16.50, +9.20)` | **`(18.50, 3.20)`** | `Z = 8.90–9.90` | Centered directly behind left N52 magnet (`X_w = -16.50`, `N`-facing `-Y` on Terminal / `S`-facing `+Y` on Pad) to detect Pad docking cleanly through `6061` aluminum (non-magnetic!). |
| **N52 Magnet Clearance Keepouts (Enclosure-Mounted)** | `(±16.50, +2.00)` *(in CNC front wall)* | Front wall projection `X_pcb = 18.50 & 51.50` (`Y_w = 0.5..3.5`) | `Z = 14.80` (`Ø6.0 × 3.0`) | Magnets sit `2.5 mm` ahead of PCB front edge (`Y_w = 6.0`) and `2.9 mm` above PCB top — zero PCB collision; keep ferromagnetic inductors (`4×4 mm` buck inductor) `≥ 15 mm` away (`X_pcb = 57.5, Y_pcb = 27.5` ✅). |
| **`ESP32-S3-WROOM-1-N16R8` (`U1`) + RF Keepout** | `(-20.30, +28.00)` *(shifted `+1.5 mm` for `4.45 mm` wall gap)* | **`(14.70, 22.00)`**<br>**RF Keepout (L1–L4):** **`X_pcb = 0.00..9.50`**, **`Y_pcb = 10.50..33.50`** | `Z = 8.90–12.05` | Antenna faces `-X` Diffuser Rim (`U-notch X_pcb = 0..7.5, Y_pcb = 12.5..31.5`). Zero copper on L1–L4 inside keepout. |
| **Display ZIF (`J4`: `Hirose FH35C-45S-0.3SHW(50)`)** | `(+0.80, +21.80)` | **`(35.80, 15.80)`** | `Z = 8.90–9.90` | Centered under `35.0°` AMOLED static `18 mm` FPC drop; `4.0 mm` front/rear latch & FPC clearance; `2×` local fiducials diagonal. |
| **USB Hub (`U2`: `USB2514B-AEZC`) + `24 MHz` Xtal** | `(0.00, +43.20)` / `(+6.30, +43.20)` | **`(35.00, 37.20)`** / **`(41.30, 37.20)`** | `Z = 8.90–9.80` | Central star hub between `J1` (`-14`), `J2` (`+14`), `CP2102N` (`-14`), `ESP32` (`-20`), and `J3` Pogo (`0`); `2×` local fiducials. |
| **USB-UART (`U3`: `CP2102N-A02-GQFN28`, `5×5 mm`)** | `(-14.00, +43.00)` | **`(21.00, 37.00)`** | `Z = 8.90–9.75` | Reserve full `5.8 × 5.8 mm` courtyard (`5×5 mm` QFN-28!) + `2× MMBT3904` nearby (`X_pcb ≈ 13.5, Y_pcb ≈ 36–39`). |
| **Display Bipolar PMIC (`U4`: `TI LM27762DSSR`)** | `(-2.50, +31.50)` | **`(32.50, 25.50)`** | `Z = 8.90–9.70` | Right behind `FH35C` (`J4`) for `< 8 mm` `ELVDD`/`ELVSS` traces. |
| **Buck + Inductor (`TPS562201` + `4×4 mm` L) & `TPS7A2033`** | `(+15.5/+22.5, +33.5)` & `(+15.5, +25.0)` | **`(50.5/57.5, 27.5)`** & **`(50.5, 19.0)`** | `Z = 8.90–11.00` | Right power zone cleanly isolated from USB diff pairs and RF antenna. |
| **`6×` Perimeter RGB (`D1–D6`: `SK6812MINI-E`)** | `(-32.2, 12.0)`, `(-32.2, 44.5)`, `(-22.5, 51.2)`, `(+32.2, 16.0)`, `(+32.2, 30.0)`, `(+32.2, 44.0)` | **`(2.8, 6.0)`**, **`(2.8, 38.5)`**, **`(12.5, 45.2)`**, **`(67.2, 10.0)`**, **`(67.2, 24.0)`**, **`(67.2, 38.0)`** | Reverse-mount L1 → emits **down** (`Z < 7.3`) into `Z = 4.5–6.7` PC Diffuser Rim | Each requires `3.40 × 3.00 mm` `46 Milling` cutout (`R0.5` corners). `-X` LEDs shifted clear of `Y_pcb = 10.5..33.5` RF keepout! |
| **Bench Recovery Pads (`TP_GND`, `TP_EN`, `TP_IO0`)** | `(+15.0 / +19.0 / +23.0, +15.0)` | **`(50.0 / 54.0 / 58.0, 9.0)`** | **L4 Bottom** (or L1 Top) `Z = 7.30` | `Ø1.60 mm` bare ENIG pads, **`DNP`**, clearly labeled in silkscreen (`GND`, `EN`, `IO0`); zero external buttons. |

#### Terminal `S1` PCB Floorplan Map (`70.0 × 48.0 mm`, Top View L1, Origin `(0,0)` Bottom-Left)

```text
  Y_pcb=48.0 (REAR WALL: Y_w=+54.0) ───────[J1 HOST USB-C]───────────[J2 PORT1 USB-C]─────────
  ┌────────────────────────────────────────── X=21.0 ─────────────────── X=49.0 ─────────────┐
  │ (o)MH3   [D3 RGB]       [USBLC6]                  [USB2514B]      [USBLC6]       (o)MH4  │ 44.0
  │ 4.5,44   12.5,45.2       21,42                    35.0,37.2        49,42         65.5,44 │
  │ [D2 RGB]                [CP2102N]                 [24MHz]       [TPS2553_P1]    [D6 RGB] │ 38.0
  │ 2.8,38.5                 21,37 (5x5)              41.3,37.2      56.5,39.8      67.2,38  │
  │ ───────────┬────────────────────────── HUB / IO SUB-BLOCK ────────────────────────────── │
  │ ░░░░░░░░░░░│ Y=33.5                                                                      │
  │ ░░ RF    ░░│           ┌──────────────┐       [LM27762]     [TPS562201] [4x4 L]          │ 27.5
  │ ░░ ZERO  ░░│ [ESP32-S3 │   RF SHIELD  │]      32.5,25.5      50.5,27.5  57.5,27.5        │
  │ ░░ COPPER░░│  U-NOTCH] │   14.7,22.0  │  ──── QSPI 50Ω ──── [TPS7A2033]         [D5 RGB] │ 22.0
  │ ░░ L1-L4 ░░│           └──────────────┘        (33Ω)         50.5,19.0  [LV1T34] 67.2,24 │
  │ ░░░░░░░░░░░│ Y=10.5                  [=== FH35C-45S ZIF ===]            59.0,17.5        │ 15.8
  │ ───────────┘                              35.8, 15.8                                     │
  │ [D1 RGB]                               [USBLC6]  [TPS2553_P4]   [TP: GND EN IO0] [D4 RGB]│  9.0
  │ 2.8,6.0                                 29.5,7.5   40.5,7.5      50/54/58, 9.0   67.2,10 │
  │ (o)MH1          [DRV5032]        [P1:GND P2:D- P3:D+ P4:+5V]                     (o)MH2  │  4.0
  │ 4.5,4.0         18.5,3.2            Mill-Max 829 Riser (35.0,2.5)                65.5,4  │
  └─────────────────────────────────────────── X=35.0 ───────────────────────────────────────┘
  X_pcb=0.0 (Y_pcb=0.0, FRONT DOCK WALL: Y_w=+6.0)                                   X_pcb=70.0
```

---

### 4.3 Board B — `OwO Pad` Hot-Swap Keypad PCB (`72.0 × 34.5 mm`)

- **Transform:** **`X_pcb = X_w + 36.00 mm`** (`[0.00, 72.00]`), **`Y_pcb = Y_w + 36.50 mm`** (`[0.00, 34.50]`).
- **Outline & Z-Datum:** `72.00 × 34.50 × 1.60 mm`, corner radius **`R = 1.20 mm`**.
- **Vertical Stackup Lock:**
  - `Z = 3.70 mm`: Milled floor of `C36000` brass base pocket (**`3.10 mm` underside clearance** below PCB bottom for `1.85 mm` Kailh `CPG151101S11` sockets + `1.60 mm` reverse-mount per-key LEDs!).
  - **`Z = 6.80–8.40 mm`:** `OwO Pad` 4-layer ENIG PCB (`1.60 mm`).
  - `Z = 8.50–11.80 mm`: `3.5 mm` compressed Poron plate acoustic foam (front key-well region `Y_pcb = 4.0..24.0 mm` only — clear of the `13.0 mm` rear electronics bay!).
  - `Z = 11.90–13.40 mm`: Rear-cleared `1.5 mm` matte-black FR-4 switch plate (`71.6 × 24.4 mm`, `Y_w = -35.4..-11.0 mm` → `Y_pcb = 1.10..25.50 mm`).
  - `Z = 13.40–17.80 mm`: Interior shell ceiling above rear bay (`+9.40 mm` vertical clearance above `Z_PCB_TOP = 8.40 mm` for `USB4105`, `RP2040`, and `Mill-Max 399` target riser).

#### `OwO Pad` Locked Coordinate Table (Every Mechanically Constrained Feature)

| Feature / Part (MPN) | World `(X_w, Y_w)` mm | **PCB `(X_pcb, Y_pcb)` mm** | World `Z` Datum / Side | Footprint / Mechanical Keepout Rule |
|---|---|---|---|---|
| **Board Outline (`20 Dimension`)** | `X ∈ [-36, +36]`<br>`Y ∈ [-36.5, -2.0]` | **`(0.00, 0.00)` → `(72.00, 34.50)`** | `Z = 6.80–8.40` | `R1.20 mm` 4 corners; `≥1.0 mm` X / `≥0.75 mm` Y air gap inside `74.0 × 36.0 mm` CNC cavity. |
| **Mounting Hole `PMH1` (Front-Left)** | `(-33.00, -33.20)` | **`(3.00, 3.30)`** | `M2.0` Brass Boss `Z = 6.80` | `Ø2.30 mm` NPTH (M2.0 clearance), `Ø4.20 mm` boss land, **`Ø4.80 mm` component/trace keepout**. |
| **Mounting Hole `PMH2` (Front-Right)** | `(+33.00, -33.20)` | **`(69.00, 3.30)`** | `M2.0` Brass Boss `Z = 6.80` | Same (`Ø2.30 mm` drill / `Ø4.80 mm` keepout). |
| **Mounting Hole `PMH3` (Rear-Left)** | `(-33.00, -13.00)` | **`(3.00, 23.50)`** | `M2.0` Brass Boss `Z = 6.80` | Same (`Ø2.30 mm` drill / `Ø4.80 mm` keepout). |
| **Mounting Hole `PMH4` (Rear-Right)** | `(+33.00, -13.00)` | **`(69.00, 23.50)`** | `M2.0` Brass Boss `Z = 6.80` | Same (`Ø2.30 mm` drill / `Ø4.80 mm` keepout). |
| **Standalone Rear USB-C (`J1`: `GCT USB4105-GF-A`)** | `(-26.00, -4.15)` *(rear lip @ `Y_w ≈ -2.0`)* | **`X_pcb = 10.00`**, rear edge **`Y_pcb = 34.50`** | **L1 Top**, **`Z_center = 10.00`** (`8.40 + 1.58 = 9.98`) | `+6.53 mm` clear of left inner CNC wall (`X_w = -37.0`); `4×` PTH shield slots (`46 Milling`); `5.1 kΩ` CC1/CC2 + `USBLC6-2SC6` immediately in front (`X_pcb = 10.0, Y_pcb = 25.7`). |
| **Rear Pogo Target Strip (`J2`: `Mill-Max 399-10-104-10-008000` via Riser)** | `(0.00, -4.50)` *(PTH row inset `2.5 mm` from rear edge)* | **`X_pcb = 36.00, Y_pcb = 32.00`**<br>Pins (`2.54 mm` pitch, **same world-X order as Terminal!**):<br>• P1 `GND`: **`(32.19, 32.00)`**<br>• P2 `D-`: **`(34.73, 32.00)`**<br>• P3 `D+`: **`(37.27, 32.00)`**<br>• P4 `+5V`: **`(39.81, 32.00)`** | **L1 Top**, **`Z_pogo = 14.80`** (**`ΔZ = +6.40 mm`** above `Z_PCB_TOP = 8.40`!) | **CRITICAL Z-RISER & POLARITY LOCK:** Mount `Mill-Max 399` flush target strip on a `11.0 × 6.4 mm` vertical 4-pin carrier riser soldered into these `4× Ø1.00 mm` PTH holes so gold pads sit flush at `Y_w = -0.10 mm, Z = 14.80 mm`. World-X order (`GND` at `-3.81` → `+5V` at `+3.81`) matches Terminal 1:1 with zero cross-over! |
| **N52 Magnet Clearance Keepouts (Enclosure-Mounted)** | `(±16.50, -2.00)` *(in Pad CNC rear wall)* | Rear projection `X_pcb = 19.50 & 52.50` (`Y_pcb = 34.5`) | `Z = 14.80` (`Ø6.0 × 3.0`) | Keep tall components `> 4.5 mm` clear of `X_pcb ∈ [15.5..23.5]` and `[48.5..56.5]` along `Y_pcb = 31.5..34.5`. |
| **Switch `SW1` (Left, `Kailh CPG151101S11`)** | `(-19.05, -22.50)` | **`(16.95, 14.00)`** | **L4 Bottom** socket / **L1 Top** switch | Standard 5-pin MX south-facing LED pattern (all drills NPTH!):<br>• Stem center: `Ø4.00 mm` @ `(X_sw, 14.00)`<br>• Stabilizer legs: `2× Ø1.70 mm` @ `(X_sw ± 5.08, 14.00)`<br>• Kailh socket bosses: `Ø3.00 mm` @ `(X_sw - 3.81, 16.54)` & `(X_sw + 2.54, 19.08)` |
| **Switch `SW2` (Center, `Kailh CPG151101S11`)** | `(0.00, -22.50)` | **`(36.00, 14.00)`** | **L4 Bottom** socket / **L1 Top** switch | Exact `19.05 mm` pitch (`0.750"`), identical 5-pin MX + Kailh drill offsets. |
| **Switch `SW3` (Right, `Kailh CPG151101S11`)** | `(+19.05, -22.50)` | **`(55.05, 14.00)`** | **L4 Bottom** socket / **L1 Top** switch | Exact `19.05 mm` pitch (`0.750"`), identical 5-pin MX + Kailh drill offsets. |
| **`3×` Per-Key South-Facing RGB (`D1–D3`: `SK6812MINI-E`)** | `(-19.05 / 0.00 / +19.05, -27.55)` | **`(16.95 / 36.00 / 55.05, 8.95)`** | **L4 Bottom** reverse-mount → emits **UP** through cutout into clear switch top! | `3.40 × 3.00 mm` `46 Milling` cutout (`R0.5` corners) centered `5.05 mm` south (`-Y`) of each MX stem hole (`Y_pcb = 8.95`). Zero Cherry/XDA interference. |
| **`3×` Front Underglow RGB (`D4–D6`: `SK6812MINI-E`)** | `(-26.00 / 0.00 / +26.00, -34.00)` | **`(10.00 / 36.00 / 62.00, 2.50)`** | **L1 Top** reverse-mount → emits **DOWN** through cutout into `Z = 4.5–6.7` PC Diffuser Rim! | `3.40 × 3.00 mm` `46 Milling` cutout (`R0.5` corners) along front rim; verify `≥ 0.80 mm` FR-4 web to `Y_pcb = 0.0` board edge (`2.50 - 1.50 = 1.00 mm` web ✅). |
| **Rear-Bay Silicon (`U1` `RP2040`, `U2` `GD25Q16E`, `Y1` `12 MHz`)** | `(+12.0, -10.0)`, `(+24.0, -10.5)`, `(+4.5, -10.5)` | **`(48.0, 26.5)`**, **`(60.0, 26.0)`**, **`(40.5, 26.0)`** | **L1 Top** (`Z = 8.40–9.85`) | Strictly inside the `13.0 mm` rear bay (`Y_pcb > 24.0`), completely clear of Poron foam & `1.5 mm` FR-4 switch plate (`Y_pcb ≤ 25.5`, keep tall `SOP-8` clear of plate rear edge at `Y_pcb = 25.5` by shifting rear-bay silicon to **`Y_pcb = 27.5–28.5 mm`** in `.fbrd`!). |
| **Dual-Mode Handoff (`TPS2116DRLR` + `TS3USB221ARSER` + `2× USBLC6`)** | `(-10.2/-15.5, -10.2)` & `(-26.0/-4.5, -10.8/-9.8)` | **`(25.8/20.5, 27.5)`** & **`(10.0/31.5, 27.5)`** | **L1 Top** (`Z = 8.40–9.40`) | Shift cleanly into **`Y_pcb = 27.0–29.5 mm`** so the `Y_pcb = 25.50 mm` switch plate rear edge clears ALL rear-bay ICs with **`≥ 1.5 mm` horizontal margin**! |
| **Right Wing (`TPS7A2033` + `SN74LV1T34`)** | `(+32.0, -19.5 / -25.0)` | **`(68.0, 17.0 / 11.5)`** | **L1 Top** (`Z = 8.40–9.40`) | Keep below `1.5 mm` height (`SOT-23-5` = `1.10 mm` ✅), clearing switch plate underside (`Z = 11.90` → `+2.40 mm` air gap) and Poron foam (`X_w ∈ [-32, +32]`). |
| **Bench Recovery Pads (`TP_BOOT`, `TP_GND`)** | `(+24.0 / +28.0, -16.0)` | **`(60.0 / 64.0, 20.5)`** | **L4 Bottom**, `DNP` | `Ø1.60 mm` ENIG pads (`BOOTSEL` via `1 kΩ` to `QSPI_SS#` + `GND`) for bench UF2 recovery; zero external buttons. |

#### `OwO Pad` PCB Floorplan Map (`72.0 × 34.5 mm`, Top View L1, Origin `(0,0)` Bottom-Left)

```text
  Y_pcb=34.5 (REAR DOCK WALL: Y_w=-2.0) ──[J1 USB-C]────────────[J2 MILL-MAX 399 RISER]──────
  ┌──────────────────────────────────────── X=10.0 ───────────────────── X=36.0 ─────────────┐
  │                 [USBLC6_C] [TS3USB221] [TPS2116] [USBLC6_P] [12MHz] [RP2040] [GD25Q16E]  │ 28.0
  │                  10.0,27.5  20.5,27.5  25.8,27.5  31.5,27.5  40.5    48.0,28  60.0,28    │
  │ ══════════════════════════ SWITCH PLATE REAR EDGE (Y_pcb=25.50) ════════════════════════ │
  │ (o)PMH3                                                                         (o)PMH4  │ 23.5
  │ 3.0,23.5                                                                        69.0,23.5│
  │                  ┌─────────┐        ┌─────────┐        ┌─────────┐             [TPS7A20] │ 17.0
  │                  │  SW1    │ 19.05  │  SW2    │ 19.05  │  SW3    │              68.0,17  │
  │                  │ (16.95, │◄──────►│ (36.00, │◄──────►│ (55.05, │                       │ 14.0
  │                  │  14.00) │        │  14.00) │        │  14.00) │             [LV1T34]  │ 11.5
  │                  └─────────┘        └─────────┘        └─────────┘              68.0,11.5│
  │                   [D1 KEY]           [D2 KEY]           [D3 KEY]     (L4 Bot: Kailh +    │  8.95
  │                   16.95,8.95         36.00,8.95         55.05,8.95    D1-D3 up-firing)   │
  │ (o)PMH1   [D4 RIM]                   [D5 RIM]                    [D6 RIM]       (o)PMH2  │  3.30
  │ 3.0,3.3   10.0,2.5                   36.0,2.5                    62.0,2.5       69.0,3.3 │
  └──────────────────────────────────────────────────────────────────────────────────────────┘
  X_pcb=0.0 (Y_pcb=0.0, FRONT USER EDGE: Y_w=-36.5)                                  X_pcb=72.0
```

> **Companion PCBWay Fab Item — `OwO Pad` Switch Plate (`71.6 × 24.4 × 1.5 mm` FR-4):** Order on PCBWay as a standard **2-layer `1.5 mm` FR-4 matte-black solder-mask plate** (zero active traces; optional decorative ENIG ring around `4× Ø2.30 mm` M2 holes at PCB-aligned `X_plate = 2.80 & 68.80 mm`, `Y_plate = 2.20 & 22.40 mm`; `3×` precision-routed **`14.00 × 14.00 mm`** MX switch cutouts with **`R0.50 mm` max internal corner relief** on `46 Milling` at `X_plate = 16.75, 35.80, 54.85 mm`, `Y_plate = 12.90 mm`). Adding the plate to the PCBWay PCB order costs `~$5–$10` total for 5–10 pcs.

---

## 5. Pre-Export Verification Gate (Run Before Every PCBWay Upload)

1. **Stackup & Impedance:** Confirm Fusion Electronics Layer Stack Manager matches `1 × 7628` (`0.19 mm`, $E_r = 4.6$), all `USB2_DIFF_90` traces are `0.24 / 0.15 mm` on L1 over unbroken L2 `GND` (zero ESD stubs!), and all `QSPI_DISP_50` lines have `33 Ω` series resistors within `5 mm` of `ESP32-S3`.
2. **RF Interlock:** Verify zero copper on L1–L4 in `X_pcb = 0.00..9.50, Y_pcb = 10.50..33.50`, `-X` LEDs shifted clear (`Y_pcb = 6.0 & 38.5`), and CAD `#8` includes the `-X` brass ballast RF relief (`Z ≤ 3.5 mm`) + `-X` inner shell relief (`4.45 mm` gap).
3. **Fine-Pitch & Package Audit:** Confirm `FH35C` uses `0.10 mm` stencil reduced apertures (`0.23 × 0.55 / 0.65 mm`), `CP2102N` uses `5×5 mm` QFN-28, `TPS2116DRLR` has **no** center thermal pad, `RP2040`/`TS3USB221A` use gang mask openings on matte black, and all QFN/WSON thermal pads use `55–60%` windowpane paste.
4. **Coordinate & Riser Audit:** Confirm Terminal `Mill-Max 829` (`ΔZ = +5.90 mm`) and Pad `Mill-Max 399` (`ΔZ = +6.40 mm`) risers align world-X pin-for-pin (`-3.81 GND`, `-1.27 D-`, `+1.27 D+`, `+3.81 +5V`), and Pad rear-bay ICs sit at `Y_pcb = 27.0–29.5 mm` clear of the `Y_pcb = 25.50 mm` switch plate rear edge.
5. **Gerber / CPL / Panelization Sanity:** Inspect flat RS-274X ZIPs in **PCBWay Online Gerber Viewer** (verify positive mask polarity, `46 Milling` cutouts in `.GKO`, `Ø0.55 mm` recessed mouse-bites inside `5.0 mm` tooling rails, `3×` panel + `3×` global + `2×` local fiducials, and zero legacy `MAX98357A`/`470 µF` artifacts).
