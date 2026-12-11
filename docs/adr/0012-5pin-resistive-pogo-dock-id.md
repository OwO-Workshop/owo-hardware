---
status: accepted
supersedes:
  - 0011-v3-rear-audio-s1-and-p0-hardware-locks (Port 4 4-pin Magnetic Pogo Dock & DRV5032FADBZR Hall-effect dock-presence circuit only; all V3 envelope, audio, display, RF, and other P0 locks remain active)
---

# 5-Pin Resistive `POGO_DOCK_ID` Magnetic Pogo Dock (`ADR-0012`)

The project upgrades the front **Magnetic Pogo Dock** between **OwO Terminal `S1-Audio (V3)`** and **OwO Pad** from a 4-pin pogo + omnipolar Hall-effect switch (`TI DRV5032FADBZR` + `Ø4.0 × 2.0 mm` N52 trigger magnet + 3rd `MMBT3904LT1G` polarity inverter) to a **5-pin resistive `POGO_DOCK_ID` architecture** using **`Mill-Max 829-22-005-20-001101`** (Terminal) mating onto **`Mill-Max 399-10-105-10-008000`** (OwO Pad) at the co-lowered **`Z_pogo = 10.17 mm`** contact centerline (`8.90 mm` PCB top + `1.27 mm` `.050"` Mill-Max plunger/target centerline; **`11.44 mm`** is the top of the `2.54 mm` insulator body).

This decision supersedes only the 4-pin pogo / Hall-sensor dock-presence subsystem of [`ADR-0011`](./0011-v3-rear-audio-s1-and-p0-hardware-locks.md). Every other `ADR-0011` lock—including the `78.0 × 67.0 × 50.0 mm` Terminal envelope, `78.0 × 40.0 × 20.0 mm` Pad envelope, coplanar `Z = 4.5–6.7 mm` RGB Diffuser Rim, `Z = 7.30–8.90 mm` PCB datum, `Z_pogo = 10.17 mm` contact centerline (`11.44 mm` insulator top), `Ø8.0 × 3.0 mm` captive N52 alignment magnets with `1.00 mm` bolted `1018` steel keepers, and rear-firing `Same Sky CES-693118-34L200` audio—remains unchanged.

---

## 1. Context & Problem Statement

Under `ADR-0011`, front pogo power safety relied on a dedicated `Ø4.0 × 2.0 mm` N52 trigger magnet in `OwO Pad` (`X = +28.0 mm, Z = 12.0 mm`) actuating an omnipolar `TI DRV5032FADBZR` Hall-effect switch on the Terminal PCB, inverted by a 3rd `onsemi MMBT3904LT1G` into Port 4's active-HIGH `TI TPS2553DBVR` `EN` pin. That design carried four practical liabilities:

1. **False-trigger vulnerability from magnetic desk hardware:** The **Wooting UwU Stealth**—which this Terminal explicitly supports—is a Hall-effect magnetic keypad with permanent magnets inside every key, and stray desk magnets or magnetic accessories can trip an omnipolar `DRV5032FADBZR` and energize exposed front `5V` pogo pins when no `OwO Pad` is present.
2. **Self-bias & mechanical alignment sensitivity:** The Terminal's own captive `Ø8.0 × 3.0 mm` N52 dock magnets (`X = ±16.50 mm, Z = 14.80 mm`) required careful offset placement (`X = +28.0 mm`) and a third trigger magnet + CNC pocket + epoxy step on `OwO Pad` to guarantee SNR.
3. **Extra active silicon & inverter glue:** Required one dedicated `DRV5032FADBZR` IC SKU, a 3rd `MMBT3904LT1G` inverter stage (to fix the active-LOW Hall ↔ active-HIGH `TPS2553` polarity mismatch), and extra PCB routing/BOM items.
4. **No accessory identification path:** A binary Hall switch cannot distinguish `OwO Pad` from future `v2` dockable modules (`OwO Arm` or alternate keypads).

---

## 2. Locked 5-Pin Mechanical & Pinout Specification

Both mating connectors remain direct-solder right-angle through-hole at **`Z_pogo = 10.17 mm`** contact centerline (`8.90 mm` PCB top + `1.27 mm` `.050"` plunger/target centerline; **`11.44 mm`** insulator top) on the co-leveled **`Z = 7.30–8.90 mm`** PCBs (zero riser mini-PCBs):

| Side | Verified Orderable MPN | Geometry & Mounting | Pinout (Pin 1 → Pin 5) |
|---|---|---|---|
| **OwO Terminal** *(Front Dock, `Y = 0.0 mm`)* | **`Mill-Max 829-22-005-20-001101`** | 5-pin R/A THT spring-loaded pogo header, `2.54 mm` pitch, **`12.70 mm` width**, centered at `X = 0.0 mm` (`X = [-5.08, -2.54, 0.00, +2.54, +5.08] mm`), **`Z_pogo = 10.17 mm`** contact centerline (`11.44 mm` insulator top); requires **`2× Ø1.45 mm` min (`Ø1.50 mm` nom) NPTH alignment holes** (`X = ±5.08 mm`, `3.76 mm` forward of PTH row for the `0.99 mm` square pegs) + `Ø0.84 mm` min (`Ø0.90 mm` nom) PTH drills | `1: 5V`, `2: GND`, `3: D-`, `4: D+`, `5: POGO_DOCK_ID` *(reordered per `#192` so `GND` physically separates `5V` from `D-/D+`)* |
| **OwO Pad** *(Rear Dock, `Y = 0.0 mm`)* | **`Mill-Max 399-10-105-10-008000`** | 5-pin R/A THT flat gold target strip (`MM #1940` flat target face — **never** `-009000` male pins), `2.54 mm` pitch, **`12.70 mm` width**, centered at `X = 0.0 mm`, **`Z_pogo = 10.17 mm`** contact centerline (`11.44 mm` insulator top); `Ø0.66 mm` mounting holes | `1: 5V`, `2: GND`, `3: D-`, `4: D+`, `5: POGO_DOCK_ID` *(1:1 World-X polarity match)* |

- **Magnet clearance & holding force:** Expanding the pogo strip from `10.16 mm` (4-pin) to **`12.70 mm`** (5-pin, `±6.35 mm` body edge) still leaves **`≥ 3.7 mm`** of solid 6061-T6 aluminum web before the captive `Ø8.0 × 3.0 mm` N52 magnet pockets at `X = ±16.50 mm` (`12.50 mm` inner magnet edge). Total 5-pin pogo push-back rises modestly from `~2.35 N` to `~2.94 N` (`~0.30 kgf`), keeping net nominal magnetic retention at **`~1.39 kgf`** (`> 1.0 kgf` worst-case).
- **Mandatory N/S magnet polarity keying (anti-reversal closed flux loop):** Both `Ø8.0 × 3.0 mm` N52 pairs MUST be bonded (`3M DP420` Black) with anti-symmetric bilateral polarity so flux closes through the shared `OWO-MAG-001` `1018` steel keeper and reversed docking is physically repelled:
  - **OwO Terminal (`OWO-V3-SHL-001`, front dock face `Y = 0`):** Left (`X = -16.50 mm`) = **NORTH (`N`)** facing `-Y` (outward toward Pad); Right (`X = +16.50 mm`) = **SOUTH (`S`)** facing `-Y` (outward toward Pad).
  - **OwO Pad (`OWO-PAD-SHL-001`, mating rear dock face `Y = 0`):** Left (`X = -16.50 mm`) = **SOUTH (`S`)** facing `+Y` (attracting Terminal Left `N`); Right (`X = +16.50 mm`) = **NORTH (`N`)** facing `+Y` (attracting Terminal Right `S`).
  - Always verify pole orientation against a Gaussmeter or master reference magnet before epoxy cure.
- **Brass tail-relief pockets:** Existing brass ballast relief pockets (`Z ≤ 4.20 mm` on Terminal under `Mill-Max 829`; `Z = 3.70 mm` on Pad under `Mill-Max 399`) widen by `+2.54 mm` in `X` (`±1.27 mm`/side) to clear the 5th pin tail cleanly. Per official Mill-Max datasheets, `829` tails extend `4.50 mm` (`.177"`) below the `Z = 10.17 mm` plunger centerline (`3.23 mm` below PCB top → **tail tip `Z = 5.67 mm`**, clearing the `Z ≤ 4.20 mm` Terminal brass pocket by **`+1.47 mm`**), and `399` tails extend `3.20 mm` (`.126"`) below PCB top (**tail tip `Z = 5.70 mm`**, clearing the `Z = 3.70 mm` Pad brass pocket by **`+2.00 mm`**).

---

## 3. Resistive `POGO_DOCK_ID` Detection Circuit (Zero New Passive SKUs)

The entire dock-presence and foreign-object rejection circuit uses **only existing shared BOM passives** (`10.0 kΩ` `0603` ±1% `R01` and `100 nF` `0603` `C01` — **0 new BOM SKUs**):

```text
OwO Terminal (Single Motherboard)                  5-Pin Pogo      OwO Pad
───────────────────────────────────────────────    ──────────      ──────────────────
+3V3_SYSTEM ──[10.0 kΩ]──┬──[10.0 kΩ]──┬──▶ ESP32-S3 ADC GPIO      Pin 5 (POGO_DOCK_ID)
                         │             │   (POGO_DOCK_ID_ADC)           │
                         │          [100 nF]                         [10.0 kΩ]
                         │             │                                │
                         │            GND                              GND
                         └───────────────────────── Pin 5 ──────────────┘

ESP32-S3 GPIO ──┬──▶ Port 4 TI TPS2553DBVR EN (Active-HIGH)
(POGO_DOCK_     │
 POWER_ENABLE) [10.0 kΩ] (Hardware pull-down: guarantees 0.00 V during boot/reset)
                │
               GND
```

### Circuit Details
- **OwO Pad:** Ties Pin 5 (`POGO_DOCK_ID`) to `GND` through a single shared **`10.0 kΩ` `0603` ±1%** resistor (`R13`), clamped at `J2.5` by a dedicated low-leakage **`Nexperia PESD5V0S1BA`** (`SOD-323`, `I_RM ≤ 1 µA`, `±30 kV` IEC 61000-4-2, `D10`) ESD diode (`#192`). Zero active silicon, zero magnets, zero Pad firmware dependency.
- **OwO Terminal:** Pulls Pin 5 (`POGO_DOCK_ID`) up to **`+3V3_SYSTEM`** via a shared **`10.0 kΩ` `0603` ±1%** resistor (`R24`), clamped at `J3.5` by **`Nexperia PESD5V0S1BA`** (`D8`, `I_RM ≤ 1 µA` → `< 5 mV` max ADC shift), feeding an **`ESP32-S3` ADC-capable GPIO** (`POGO_DOCK_ID_ADC`) through a **`10.0 kΩ` `0603`** series protection resistor (`R25`) and **`100 nF` `0603`** RC filter capacitor (`C24`) to `GND` (`τ = 1 ms` debounce + ESD current limiting).
- **EVT Safety Protection (`#192`):** Pinout is locked to **`1: 5V, 2: GND, 3: D-, 4: D+, 5: POGO_DOCK_ID`** so `GND` physically separates `5V` from `D-` during oblique magnetic docking. Unswitched `5 V` VBUS rails are clamped against hot-plug inductive ringing by dedicated **`Littelfuse SMF5.0A`** (`SOD-123FL`, `200 W`, `V_RWM = 5.0 V`) unidirectional TVS diodes (`D7` adjacent to Terminal `J1`; `D8` adjacent to Pad `J1` and `D9` adjacent to Pad `J2.1`). Single-point CNC aluminum shell ESD grounding is provided via exposed-ENIG PTH `GND` mounting bosses (**Terminal `H4`** M2.5 at `+X` rear-right away from `-X` ESP32-S3 RF keepout; **Pad `H3`** M2.0 adjacent to rear USB-C `J1`), while the remaining 3 mounting holes on each board stay NPTH isolated.
- **Boot/reset fail-safe:** `ESP32-S3` GPIO **`POGO_DOCK_POWER_ENABLE`** drives Port 4's `TI TPS2553DBVR` `EN` pin with a **`10.0 kΩ` `0603` pull-down** to `GND`, holding front pogo `5V` strictly at **`0.00 V`** throughout power-on, brownout, reset, and bootloader modes.

### Firmware 3-State ADC Window Discriminator

| Physical Condition | Pin 5 Resistance to `GND` | Nominal `POGO_DOCK_ID_ADC` | Firmware Window | `POGO_DOCK_POWER_ENABLE` & Front `5V` |
|---|---|---:|---|---|
| **Undocked (open circuit)** | `∞` (open) | `3.30 V` | **`> 2.8 V`** | **`LOW` (`0.00 V`)** — Safe off |
| **Dead short / paperclip / Wooting bezel** | `~0 Ω` | `0.00 V` | **`< 0.5 V`** | **`LOW` (`0.00 V`) — REJECTED** |
| **Valid `OwO Pad` docked** | `10.0 kΩ` ±1% | **`~1.65 V`** | **`1.35–1.95 V`** *(debounced)* | **`HIGH` (`+5.0 V` ON)** via `TPS2553DBVR` |

When firmware detects a debounced transition into or out of the `1.35–1.95 V` window, it toggles `POGO_DOCK_POWER_ENABLE` and emits a `telemetry.state` dock/undock event to the Web Configurator's 3D Digital Twin.

---

## 4. Eliminated Components & Unit Economics Delta

### Eliminated Components
- **`TI DRV5032FADBZR`** (`SOT-23-3` Hall-effect switch on Terminal) — **REMOVED** (`-1` active IC SKU).
- **`Ø4.0 × 2.0 mm` N52 trigger magnet** (+ dedicated CNC blind pocket & epoxy operation at `X = +28.0 mm, Z = 12.0 mm` on OwO Pad) — **REMOVED**.
- **3rd `onsemi MMBT3904LT1G` NPN inverter** on Terminal — **REMOVED** (`MMBT3904LT1G` qty drops **`3× → 2×`**, retained solely for `CP2102N` `DTR`/`RTS` auto-reset).

### Updated Locked Unit BOM Totals

| Configuration | `ADR-0011` *(Qty 10–25 / 100)* | **`ADR-0012`** *(Qty 10–25 / 100)* | Net Delta | Primary Drivers |
|---|---:|---:|---:|---|
| **`OwO Terminal S1-Audio (V3)`** | `$112.29` / `$85.60` | **`$113.43` / `$86.50`** | `+$1.14` / `+$0.90` | `829-22-005` (`+$1.55`/`+$1.18`) − `DRV5032FADBZR` (`-$0.35`/`-$0.25`) − 3rd `MMBT3904LT1G` (`-$0.06`/`-$0.03`) |
| **`2×1` `OwO Pad`** | `$44.07` / `$30.48` | **`$44.36` / `$30.72`** | `+$0.29` / `+$0.24` | `399-10-105` (`+$0.44`/`+$0.34`) − `Ø4×2` N52 trigger magnet (`-$0.15`/`-$0.10`) *(plus simpler CNC shell)* |
| **Complete Docked Pair** | `$156.36` / `$116.08` | **`$157.79` / `$117.22`** | **`+$1.43` / `+$1.14`** | Zero new passive SKUs; `-1` active IC SKU; `-1` magnet & CNC pocket |

---

## 5. Considered Options

- **Keep 4-pin pogo + `DRV5032FADBZR` Hall sensor (`ADR-0011`):** Rejected because omnipolar Hall sensing can false-trigger from stray magnets or a Wooting UwU Stealth's magnetic Hall-effect switches, requires a dedicated `Ø4×2 mm` Pad trigger magnet + CNC pocket, adds an extra IC SKU + NPN inverter, and cannot identify future dockable accessories.
- **Simple digital pull-down detect pin (no ADC window):** Rejected because a paperclip, keyring, or conductive metal bezel shorting Pin 5 to `GND` would mimic a docked Pad and energize `5V` on the exposed front pogo pins. The `10 kΩ / 10 kΩ` mid-rail divider (`1.35–1.95 V` ADC window) actively rejects dead shorts (`< 0.5 V`).
- **1-Wire / I2C EEPROM ID chip on OwO Pad:** Rejected as unnecessary active silicon and cost when a single `10 kΩ 0603` resistor already delivers deterministic foreign-object rejection and multi-band resistive accessory ID for `v2`.

---

## 6. Consequences

- **Immediate procurement impact (`#22` Gate 1 bench samples):** Order 5-pin **`Mill-Max 829-22-005-20-001101`** and **`Mill-Max 399-10-105-10-008000`**; do **not** order `TI DRV5032FADBZR` or `Ø4.0 × 2.0 mm` trigger magnets.
- **ECAD (`#23`, `#7`, `#29`, `#27`) & MCAD (`#8`, `#11`, `#31`):** Use 5-pin `12.70 mm` wide `829-22-005` / `399-10-105` footprints and `+2.54 mm` wider pogo cutouts/brass relief pockets; remove `DRV5032FADBZR`, the 3rd `MMBT3904LT1G`, and the Pad `Ø4×2 mm` trigger magnet pocket.
- **Firmware (`#9`) & Protocol:** Sample `POGO_DOCK_ID_ADC` with the 3-state window (`> 2.8 V` open = OFF, `< 0.5 V` short = REJECTED, `1.35–1.95 V` = valid Pad → `POGO_DOCK_POWER_ENABLE = HIGH`), reporting dock/undock state via `telemetry.state`.
- **Future `v2` extensibility:** Additional resistor values on Pin 5 (`e.g., 3.3 kΩ`, `33 kΩ`) reserve distinct ADC windows to auto-identify future `v2` dockable modules (`OwO Arm`, rotary modules, alternate keypads) without changing the 5-pin mechanical interface.
