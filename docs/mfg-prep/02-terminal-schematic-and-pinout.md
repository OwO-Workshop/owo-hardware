# OwO Terminal S1 — Schematic, Pinout & Full Netlist Blueprint (Fusion Electronics `.fsch`)

- **Target Hardware:** `OwO Terminal S1` (Speakerless Pure `02` Slim Cyberdeck Wedge, `78.0 × 58.0 × 47.0 mm`, `70.0 × 48.0 mm` 4-Layer ENIG Single Motherboard)
- **Governing Specs:** [`ADR-0010`](../adr/0010-speakerless-s1-pure-02-slim-wedge.md), [`docs/SPEC.md`](../SPEC.md) (v2.0), [`hardware/BOM.md`](../../hardware/BOM.md), [`docs/research/rm690b0-amoled.md`](../research/rm690b0-amoled.md), [`docs/research/owo-pad-architecture.md`](../research/owo-pad-architecture.md)
- **Target ECAD:** Autodesk Fusion Electronics (`hardware/terminal/owo-terminal-s1.fsch`)
- **Speakerless Mandate (`ADR-0010`):** **ZERO audio hardware on this board.** `MAX98357A`, `470 µF` reservoir cap, audio soft-start `TPS2553`, and `JST-GH` speaker header are **strictly omitted**.

---

## 1. Architectural Overview & Inter-Sheet Netlist Boundary

Per [`ADR-0001`](../adr/0001-tier1-single-motherboard-bom.md) and [`docs/SPEC.md`](../SPEC.md), the `OwO Terminal S1` Single Motherboard is partitioned into **4 strictly decoupled Fusion Electronics schematic sheets** connected only by named global power rails and explicit inter-sheet net ports:

```mermaid
flowchart LR
    S1["Sheet 1: USB-C Upstream & 4-Port Hub<br/>(USB2514B + Port 1 USB-C + Port 4 Pogo + DRV5032)"]
    S2["Sheet 2: Power & ESD Architecture<br/>(TPS562201 3.3V + 2x TPS2553 + 3x USBLC6-2SC6)"]
    S3["Sheet 3: MCU & Unbrickable Auto-Reset<br/>(ESP32-S3-N16R8 + CP2102N + Recovery Pads)"]
    S4["Sheet 4: Display Sub-Block & Ambient RGB<br/>(FH35C-45S + LM27762 + TPS7A2033 + 6x SK6812MINI-E)"]

    S1 <-->|"5V_VBUS_RAW, USB_UP_D+/-<br/>P1_D+/-, P4_D+/-, PRTPWR1/4, OCS_N1/4, DOCK_DET_N"| S2
    S1 <-->|"USB_ESP_DP/DN (Port 2)<br/>USB_CP_DP/DN (Port 3), DOCK_DET_N"| S3
    S2 -->|"5V_VBUS, 3V3_SYS, GND"| S1
    S2 -->|"3V3_SYS, 5V_VBUS, GND"| S3
    S2 -->|"5V_VBUS, GND"| S4
    S3 -->|"SPI2 QSPI (6), DISP_RST, DISP_TE<br/>DISP_VDD_EN, DISP_EL_EN, RGB_DATA"| S4
```

### Inter-Sheet Global Nets & Interface Contract

| Net Name | Source Sheet | Destination Sheet(s) | Domain / Class | Notes |
|---|---|---|---|---|
| `5V_VBUS` | Sheet 1 (`J1` Host USB-C) | Sheets 1, 2, 3, 4 | Power (`5.0 V`, `≤1.5 A`) | Protected by `U201` (`USBLC6-2SC6`); unswitched capacitance strictly `≤ 10 µF` (`8.9 µF` nominal) |
| `VBUS_P1` | Sheet 2 (`U204` `TPS2553`) | Sheet 1 (`J2` Rear USB-C) | Power (`5.0 V`, `500 mA` lim) | Soft-started, ESD protected (`U202`) |
| `VBUS_P4` | Sheet 2 (`U205` `TPS2553`) | Sheet 1 (`J3` Front Pogo) | Power (`5.0 V`, `500 mA` lim) | `0 V` whenever `OwO Pad` is undocked; ESD protected (`U203`) |
| `3V3_SYS` | Sheet 2 (`U200` `TPS562201`) | Sheets 1, 2, 3 | Power (`3.30 V`, `2.0 A` cap) | Feeds `USB2514B`, `ESP32-S3`, `CP2102N`, `DRV5032`, pull-ups |
| `GND` | Global | All Sheets | Ground | Solid L2/L3 reference planes; shield pads via `1 MΩ \|\| 4.7 nF` or direct stitch (see Sheet 1) |
| `USB_UP_DP` / `USB_UP_DN` | Sheet 1 (`J1`) | Sheet 2 (`U201`) → Sheet 1 (`U100`) | `90 Ω` Diff Pair | Upstream Host USB 2.0 (480 Mbps HS) |
| `USB_P1_DP` / `USB_P1_DN` | Sheet 1 (`U100` Port 1) | Sheet 2 (`U202`) → Sheet 1 (`J2`) | `90 Ω` Diff Pair | Rear Downstream USB-C (Wooting UwU Stealth / peripherals) |
| `USB_ESP_DP` / `USB_ESP_DN` | Sheet 1 (`U100` Port 2) | Sheet 3 (`U300` `GPIO20/19`) | `90 Ω` Diff Pair | Internal ESP32-S3 Native USB CDC / WebSerial / JTAG |
| `USB_CP_DP` / `USB_CP_DN` | Sheet 1 (`U100` Port 3) | Sheet 3 (`U301` `CP2102N`) | `90 Ω` Diff Pair | Internal Unbrickable UART0 Auto-Reset Bridge |
| `USB_P4_DP` / `USB_P4_DN` | Sheet 1 (`U100` Port 4) | Sheet 2 (`U203`) → Sheet 1 (`J3`) | `90 Ω` Diff Pair | Front 4-Pin Magnetic Pogo Dock (`OwO Pad`) |
| `PRTPWR1`, `OCS_N1` | Sheet 1 (`U100`) | Sheet 2 (`U204`) | `3.3 V` Control | Port 1 power enable & active-low over-current fault |
| `PRTPWR4`, `OCS_N4` | Sheet 1 (`U100`) | Sheet 2 (`U205`) | `3.3 V` Control | Port 4 power enable (gated by `DRV5032`) & over-current fault |
| `DOCK_DET_N` | Sheet 1 (`U101` `DRV5032`) | Sheets 2 (`Q200`), 3 (`GPIO5`) | `3.3 V` Digital | Active-LOW when `OwO Pad` is magnetically docked |
| `DISP_CS`, `DISP_CLK`, `DISP_D[0:3]` | Sheet 3 (`GPIO10,12,11,13,14,9`) | Sheet 4 (`J400` via `33 Ω`) | `50 Ω` QSPI (40–80 MHz) | Native `SPI2` (`FSPI`) IO MUX pins |
| `DISP_RST`, `DISP_TE` | Sheet 3 (`GPIO8`, `GPIO21`) | Sheet 4 (`J400`) | `3.3 V` Display Ctrl | Reset (`33 Ω` series) + VSYNC Tearing Effect input |
| `DISP_VDD_EN`, `DISP_EL_EN` | Sheet 3 (`GPIO17`, `GPIO18`) | Sheet 4 (`U401`, `U400`) | `3.3 V` Power Seq | Both `10 kΩ` pulled down; enforces RM690B0 Sec 8.4 sequence |
| `RGB_DATA` | Sheet 3 (`GPIO4`) | Sheet 4 (`U402` `SN74LV1T34`) | `3.3 V` RMT 800 kHz | `10 kΩ` pull-down prevents boot-time flicker |

---

## 2. Modular 4-Sheet Schematic Blueprint

### Sheet 1 — USB-C Upstream, 4-Port Hub (`USB2514B`), Port 1 Rear USB-C & Port 4 Front Magnetic Pogo Dock

#### 1.1 Major Components (Sheet 1)

| RefDes | Part / MPN | Package | Role |
|---|---|---|---|
| `J1` | `GCT USB4105-GF-A` (16-pin USB 2.0 Type-C Receptacle) | SMD/TH Hybrid | **Host Upstream USB-C** (Rear wall, `X = -14.0 mm, Z = 10.5 mm`) |
| `J2` | `GCT USB4105-GF-A` (16-pin USB 2.0 Type-C Receptacle) | SMD/TH Hybrid | **Hub Port 1 Downstream USB-C** (Rear wall, `X = +14.0 mm, Z = 10.5 mm`) |
| `J3` | `Mill-Max 829-22-004-20-001101` (4-Pos, 2.54 mm R/A Spring Pogo) | 4-Pin R/A TH/SMT | **Hub Port 4 Front Magnetic Pogo Dock** (Front wall, `X = 0.0 mm, Z = 14.8 mm`) |
| `U100` | `Microchip USB2514B-AEZC` | QFN-36 (`6×6 mm`) | **4-Port High-Speed USB 2.0 Hub Controller** |
| `Y100` | `24.000 MHz` Crystal (`±30 ppm`, `C_L = 18 pF`, e.g., `Abracon ABM8-24.000MHZ-B2-T`) | SMD-3225 | Hub reference clock |
| `U101` | `TI DRV5032DUDBZR` *(alt: `DRV5032FADBZR` — see Trap #4)* | SOT-23-3 | **Hall-Effect Dock Presence Sensor** (unipolar South-pole, push-pull, 20 Hz, `1.65–5.5 V`) |

#### 1.2 Upstream Host USB-C (`J1`) & Downstream Port 1 USB-C (`J2`) Pin Connections

- **`J1` (Upstream Host USB-C — UFP Sink):**
  - `A4, A9, B4, B9` (`VBUS`) → `5V_VBUS` (route directly through `U201` `USBLC6-2SC6` Pin 5 before branching)
  - `A1, A12, B1, B12` (`GND`) + `SHIELD[1:4]` → `GND` (direct low-inductance chassis stitch to L2/L3 GND plane)
  - `A6, B6` (`DP1/DP2` shorted at connector pads) → `USB_UP_DP_RAW` → `U201` (`USBLC6-2SC6` Pin 1→6) → `USB_UP_DP` → `U100` Pin 30 (`USBDP_UP`)
  - `A7, B7` (`DN1/DN2` shorted at connector pads) → `USB_UP_DN_RAW` → `U201` (`USBLC6-2SC6` Pin 3→4) → `USB_UP_DN` → `U100` Pin 31 (`USBDM_UP`)
  - `A5` (`CC1`) → **`R101 = 5.1 kΩ` (1%, 0603)** → `GND`
  - `B5` (`CC2`) → **`R102 = 5.1 kΩ` (1%, 0603)** → `GND` *(NEVER tie `CC1` & `CC2` together; independent `5.1 kΩ` `Rd` resistors are mandatory for e-marked USB-C cables!)*
  - `A8, B8` (`SBU1/SBU2`) → `NC`

- **`J2` (Downstream Port 1 Rear USB-C — DFP Source for `Wooting UwU Stealth` / Peripherals):**
  - `A4, A9, B4, B9` (`VBUS`) → `VBUS_P1` (from `U204` `TPS2553` Pin 1, routed past `U202` `USBLC6-2SC6` Pin 5)
  - `A1, A12, B1, B12` (`GND`) + `SHIELD[1:4]` → `GND`
  - `A6, B6` (`DP1/DP2` shorted at connector pads) ← `U202` (`USBLC6-2SC6` Pin 6←1) ← `USB_P1_DP` ← `U100` Pin 2 (`USBDP_DN1`)
  - `A7, B7` (`DN1/DN2` shorted at connector pads) ← `U202` (`USBLC6-2SC6` Pin 4←3) ← `USB_P1_DN` ← `U100` Pin 1 (`USBDM_DN1`)
  - `A5` (`CC1`) → **`R103 = 56 kΩ` (1%, 0603)** → **`VBUS_P1`**
  - `B5` (`CC2`) → **`R104 = 56 kΩ` (1%, 0603)** → **`VBUS_P1`**
    - *Why **`56 kΩ`** (NOT `22 kΩ`) pulled to switched **`VBUS_P1`**?* Per USB Type-C Spec Table 4-24, `56 kΩ` to `5 V` advertises **Default USB Power (`500 mA`)**, matching `U204`'s `500 mA` `ILIM`. Pulling to `22 kΩ` (`1.5 A`) on a `500 mA`-limited port would invite USB-C sinks to draw `1.5 A` and trip `TPS2553` shutdown! Pulling to switched `VBUS_P1` guarantees `0 V` on `CC1/CC2` whenever Port 1 is disabled or faulted.
  - `A8, B8` (`SBU1/SBU2`) → `NC`

- **`J3` (Front 4-Pin Magnetic Pogo Dock — Hub Port 4, Left → Right viewing Terminal Front Face):**
  - Pin 1: `GND` (thick ground return pour)
  - Pin 2: `USB_P4_DN_EXT` ← `U203` (`USBLC6-2SC6` Pin 4←3) ← `USB_P4_DN` ← `U100` Pin 8 (`USBDM_DN4`)
  - Pin 3: `USB_P4_DP_EXT` ← `U203` (`USBLC6-2SC6` Pin 6←1) ← `USB_P4_DP` ← `U100` Pin 9 (`USBDP_DN4`)
  - Pin 4: `VBUS_P4` ← `U205` (`TPS2553` Pin 1, routed past `U203` `USBLC6-2SC6` Pin 5)

- **`U101` (`TI DRV5032DUDBZR`, SOT-23-3 — Hall-Effect Dock Presence Sensor):**
  - Pin 1 (`VCC`) → `3V3_SYS` + `C109 = 100 nF` (`0603`) to `GND`
  - Pin 2 (`OUT`, push-pull active-LOW) → `DOCK_DET_N` (routes to Sheet 2 `Q200` base inverter AND Sheet 3 `ESP32-S3 GPIO5`)
  - Pin 3 (`GND`) → `GND`

#### 1.3 Complete `Microchip USB2514B-AEZC` (QFN-36) Pin-by-Pin Netlist & Strap Configuration

| Pin | `USB2514B` Name | Net / Connection | External Component / Strap Purpose |
|---:|---|---|---|
| **1** | `USBDM_DN1` | `USB_P1_DN` | Port 1 (`D-`) → `U202` → Rear USB-C `J2` |
| **2** | `USBDP_DN1` | `USB_P1_DP` | Port 1 (`D+`) → `U202` → Rear USB-C `J2` |
| **3** | `USBDM_DN2` | `USB_ESP_DN` | Port 2 (`D-`) → `ESP32-S3 GPIO19` (Sheet 3) |
| **4** | `USBDP_DN2` | `USB_ESP_DP` | Port 2 (`D+`) → `ESP32-S3 GPIO20` (Sheet 3) |
| **5** | `VDDA33` | `3V3_SYS` | `C101 = 100 nF` (`0603`) close to pin |
| **6** | `USBDM_DN3` | `USB_CP_DN` | Port 3 (`D-`) → `CP2102N` Pin 5 (Sheet 3) |
| **7** | `USBDP_DN3` | `USB_CP_DP` | Port 3 (`D+`) → `CP2102N` Pin 4 (Sheet 3) |
| **8** | `USBDM_DN4` | `USB_P4_DN` | Port 4 (`D-`) → `U203` → Front Pogo `J3` Pin 2 |
| **9** | `USBDP_DN4` | `USB_P4_DP` | Port 4 (`D+`) → `U203` → Front Pogo `J3` Pin 3 |
| **10** | `VDDA33` | `3V3_SYS` | `C102 = 100 nF` (`0603`) close to pin |
| **11** | `TEST` | **`GND`** | **MUST tie directly to `GND`** (never float or pull high!) |
| **12** | `PRTPWR1` | `PRTPWR1` | Active-HIGH enable → Sheet 2 `U204` (`TPS2553` Pin 4) |
| **13** | `OCS_N1` | `OCS_N1` | Active-LOW ← `U204` `FAULT#` (Pin 2) + **`R110 = 10 kΩ`** pull-up to `3V3_SYS` |
| **14** | `CRFILT` | `HUB_CRFILT` | **`C107 = 1.0 µF`** (`0603`, low-ESR X7R/X5R, `<0.1 Ω` ESR) to `GND` |
| **15** | `VDD33` | `3V3_SYS` | `C103 = 100 nF` + `C100 = 4.7 µF` (`0603`) bulk bypass |
| **16** | `PRTPWR2` | `NC` | Internal Port 2 (`ESP32-S3` powered by `3V3_SYS`); leave open |
| **17** | `OCS_N2` | `HUB_OCS2` | **`R111 = 10 kΩ`** pull-up to `3V3_SYS` *(prevents false over-current fault on unused OCS!)* |
| **18** | `PRTPWR3` | `NC` | Internal Port 3 (`CP2102N` powered by `3V3_SYS`); leave open |
| **19** | `OCS_N3` | `HUB_OCS3` | **`R112 = 10 kΩ`** pull-up to `3V3_SYS` *(prevents false over-current fault on unused OCS!)* |
| **20** | `PRTPWR4` | `PRTPWR4` | Active-HIGH enable → Sheet 2 `R207` (`10 kΩ`) → `U205` `EN` (gated by `Q200`/`DRV5032`) |
| **21** | `OCS_N4` | `OCS_N4` | Active-LOW ← `U205` `FAULT#` (Pin 2) + **`R113 = 10 kΩ`** pull-up to `3V3_SYS` |
| **22** | `SDA / NON_REM1` | `HUB_NON_REM1` | **`R105 = 100 kΩ`** pull-down to `GND` → `NON_REM1 = 0` *(see Trap #2)* |
| **23** | `VDD33` | `3V3_SYS` | `C104 = 100 nF` (`0603`) close to pin |
| **24** | `SCL / CFG_SEL0` | `HUB_CFG_SEL0` | **`R106 = 100 kΩ`** pull-down to `GND` → `CFG_SEL0 = 0` |
| **25** | `HS_IND / CFG_SEL1` | `HUB_CFG_SEL1` | **`R107 = 100 kΩ`** pull-down to `GND` → `CFG_SEL1 = 0` (`CFG_SEL[1:0] = 00`: Internal Default, Self-Powered descriptor, Individual Power + Individual OCS) |
| **26** | `RESET_N` | `HUB_RESET_N` | RC POR delay: **`R114 = 10 kΩ`** to `3V3_SYS` + **`C110 = 1.0 µF`** to `GND` (`τ = 10 ms`, satisfies `≥1 µs` post-`VDD33` hold) |
| **27** | `VBUS_DET` | `HUB_VBUS_DET` | **2:1 Voltage Divider from `5V_VBUS`:** **`R115 = 100 kΩ`** (`5V_VBUS` → Pin 27) + **`R116 = 100 kΩ`** (Pin 27 → `GND`) → **`2.50 V`** nominal (`VIH_min = 2.0 V`, `Vmax = 3.6 V`) |
| **28** | `NON_REM0 / SUSP_IND` | `HUB_NON_REM0` | **`R108 = 100 kΩ`** pull-down to `GND` → `NON_REM0 = 0` (`NON_REM[1:0] = 00`, all ports removable; avoids marking external Port 1 non-removable) |
| **29** | `VDDA33` | `3V3_SYS` | `C105 = 100 nF` (`0603`) close to pin |
| **30** | `USBDP_UP` | `USB_UP_DP` | Upstream `D+` ← `U201` ← Host USB-C `J1` |
| **31** | `USBDM_UP` | `USB_UP_DN` | Upstream `D-` ← `U201` ← Host USB-C `J1` |
| **32** | `XTALOUT` | `HUB_XTAL_OUT` | `Y100` (`24.000 MHz`, `18 pF`) + **`C111 = 27 pF`** (`C0G/NP0`, 5%, `0603`) to `GND` |
| **33** | `XTALIN` | `HUB_XTAL_IN` | `Y100` (`24.000 MHz`, `18 pF`) + **`C112 = 27 pF`** (`C0G/NP0`, 5%, `0603`) to `GND` *(Math: `2 × (18 pF − 4.5 pF stray) = 27 pF`)* |
| **34** | `PLLFILT` | `HUB_PLLFILT` | **`C108 = 1.0 µF`** (`0603`, low-ESR X7R/X5R, `<0.1 Ω` ESR) to `GND` |
| **35** | `RBIAS` | `HUB_RBIAS` | **`R109 = 12.0 kΩ` (`±1%`, `0603`)** directly to `GND` (precision USB transceiver bias) |
| **36** | `VDDA33` | `3V3_SYS` | `C106 = 100 nF` (`0603`) close to pin |
| **EP** | `VSS / Thermal Pad` | `GND` | Solid solder to GND pad + `4× 0.30 mm` thermal/return vias to L2 GND plane |

---

### Sheet 2 — Power Architecture (`TPS562201`, `2× TPS2553`, `3× USBLC6-2SC6`) & Dock Gating

#### 2.1 Major Components (Sheet 2)

| RefDes | Part / MPN | Package | Role |
|---|---|---|---|
| `U200` | `TI TPS562201DDCR` | SOT-23-6 | **5V → `3.30 V` (`2.0 A`) Synchronous Buck Regulator** (`3V3_SYS`) |
| `L200` | `2.2 µH` Shielded Power Inductor (`I_sat ≥ 2.5 A`, `DCR ≤ 50 mΩ`, e.g., `Bourns SRN4018-2R2M` / `TDK SPM4020T-2R2M-LR`) | SMD `4×4 mm` | Buck inductor for `U200` |
| `U201` | `ST USBLC6-2SC6` | SOT-23-6 | **Host Upstream USB-C (`J1`) ESD Protection** |
| `U202` | `ST USBLC6-2SC6` | SOT-23-6 | **Port 1 Rear USB-C (`J2`) ESD Protection** |
| `U203` | `ST USBLC6-2SC6` | SOT-23-6 | **Port 4 Front Pogo Dock (`J3`) ESD Protection** |
| `U204` | `TI TPS2553DBVR` | SOT-23-6 | **Port 1 Current-Limited 5V Switch** (`506 mA` nom, Active-HIGH `EN`) |
| `U205` | `TI TPS2553DBVR` | SOT-23-6 | **Port 4 Current-Limited 5V Switch** (`506 mA` nom, Active-HIGH `EN`) |
| `Q200` | `MMBT3904` (NPN Transistor — **shared MPN w/ Sheet 3**) | SOT-23 | **Dock-Presence Polarity Inverter** (`DRV5032` active-LOW → `U205` active-HIGH `EN`) |

*(Note: Zero 3rd `TPS2553` and zero `470 µF` bulk cap — speaker/audio chain completely dropped per `ADR-0010`!)*

#### 2.2 `TI TPS562201DDCR` (`U200`) 5V → `3.30 V` Buck Schematic Values

- **Pinout & Nets (SOT-23-6):**
  - Pin 1 (`GND`): `GND` (short wide pour to `C200`/`C201`/`C203`/`C204` return)
  - Pin 2 (`SW`): `BUCK_SW` → `L200` (`2.2 µH`) → `3V3_SYS`
  - Pin 3 (`VIN`): `5V_VBUS` + **`C200 = 4.7 µF`** (`0603`, 10V X5R) + **`C201 = 100 nF`** (`0603`, 16V X7R)
  - Pin 4 (`VFB`, `V_REF = 0.768 V`):
    - **`R200 = 33.0 kΩ` (`1%`, `0603`)** from `3V3_SYS` to `VFB` *(alt TI datasheet Table 8-1: `33.2 kΩ` → `3.318 V`)*
    - **`R201 = 10.0 kΩ` (`1%`, `0603`)** from `VFB` to `GND`
    - **Exact Output Voltage:** `V_OUT = 0.768 V × (1 + 33.0 / 10.0) = 3.302 V` (`+0.07%` nominal!)
  - Pin 5 (`EN`): `R202 = 100 kΩ` (`0603`) pull-up to `5V_VBUS` (always enabled on host plug-in; internal `~1 ms` soft-start)
  - Pin 6 (`VBST`): **`C202 = 100 nF`** (`0603`, 16V X7R) between `VBST` (Pin 6) and `SW` (Pin 2)
- **Output Capacitance (`3V3_SYS`, soft-started — isolated from USB inrush):**
  - **`C203 = 22 µF`** (`0805` or `0603`, 10V X5R) + **`C204 = 22 µF`** (`0805` or `0603`, 10V X5R) + **`C205 = 100 nF`** (`0603`) → guarantees `≥ 25 µF` effective capacitance after DC bias derating for stable D-CAP2 loop control and clean `ESP32-S3` Wi-Fi burst transient response.

#### 2.3 `2× TI TPS2553DBVR` (`U204` Port 1 & `U205` Port 4) Current-Limited Switches

- **`ILIM` Resistor Calculation (`TI SLVS841`):**
  - `I_OS_nom = K_ILIM / R_ILIM = 22.35 A·kΩ / R_ILIM`
  - **Locked Consolidated Value (`R203`, `R204`):** **`44.2 kΩ` (`1%`, `0603`)** on both `U204` and `U205`:
    - `I_OS_nom = 22.35 / 44.2 = 506 mA` (`I_OS_min ≈ 465 mA`, `I_OS_max ≈ 550 mA`).
    - Safely passes full `OwO Pad` (`≤185 mA`) and `Wooting UwU Stealth` (`≤400 mA`) with zero nuisance trips while clamping dead shorts to `≤550 mA`.
    - *(Optional tuning: `39.2 kΩ` raises `I_OS_min` to `520 mA` if a strict 500 mA Port 1 load is ever tested; `49.9 kΩ` lowers `I_OS_max` to `490 mA` for strict sub-500 mA capping.)*

- **`U204` (`TPS2553DBVR`, Port 1 Rear USB-C):**
  - Pin 6 (`IN`): `5V_VBUS` + `C206 = 100 nF` (`0603`)
  - Pin 5 (`GND`): `GND`
  - Pin 4 (`EN`, Active-HIGH): `PRTPWR1` (from `USB2514B` Pin 12) + `R205 = 100 kΩ` pull-down to `GND` (ensures OFF during hub POR)
  - Pin 3 (`ILIM`): **`R203 = 44.2 kΩ`** (`1%`, `0603`) to `GND`
  - Pin 2 (`FAULT#`, Open-Drain): `OCS_N1` (to `USB2514B` Pin 13; `10 kΩ` pull-up on Sheet 1)
  - Pin 1 (`OUT`): `VBUS_P1` + **`C207 = 22 µF`** (`0805`, 10V X5R — USB downstream hot-plug holdup, soft-started by `U204`) + **`C208 = 100 nF`** (`0603`)

- **`U205` (`TPS2553DBVR`, Port 4 Front Magnetic Pogo Dock) + `Q200` Polarity Inverter:**
  - Pin 6 (`IN`): `5V_VBUS` + `C209 = 100 nF` (`0603`)
  - Pin 5 (`GND`): `GND`
  - Pin 4 (`EN`, Active-HIGH): `P4_SW_EN` — driven by the **`PRTPWR4 AND !DOCK_DET_N`** hardware gate:
    - **`R207 = 10 kΩ`** (`0603`) from `PRTPWR4` (`USB2514B` Pin 20) → `P4_SW_EN`
    - **`Q200` (`MMBT3904`):** Collector → `P4_SW_EN`, Emitter → `GND`, Base ← **`R206 = 10 kΩ`** ← `DOCK_DET_N` (`DRV5032` Pin 2)
    - **`R208 = 0 Ω` (`0603`, DNP — Rev A Bench Override Jumper):** Parallel across `PRTPWR4` → `P4_SW_EN` *(depopulate `Q200` / populate `R208` ONLY for bench testing without a Pad magnet!)*
    - **Verified Truth Table:**
      - **Undocked (`DOCK_DET_N = HIGH 3.3V`):** `Q200` ON → `P4_SW_EN ≈ 0.1 V (LOW)` → **`VBUS_P4 = 0.0 V`** (front pogo pins 100% dead!)
      - **Docked (`DOCK_DET_N = LOW 0V`) + `PRTPWR4 = HIGH`:** `Q200` OFF → `P4_SW_EN = 3.3 V (HIGH)` → **`VBUS_P4 = +5.0 V` soft-starts cleanly!**
      - **Docked + USB Suspend (`PRTPWR4 = LOW`):** `P4_SW_EN = 0 V` → **`VBUS_P4 = 0.0 V`**
  - Pin 3 (`ILIM`): **`R204 = 44.2 kΩ`** (`1%`, `0603`) to `GND`
  - Pin 2 (`FAULT#`, Open-Drain): `OCS_N4` (to `USB2514B` Pin 21; `10 kΩ` pull-up on Sheet 1)
  - Pin 1 (`OUT`): `VBUS_P4` + **`C210 = 10 µF`** (`0603`, 10V X5R, soft-started) + **`C211 = 100 nF`** (`0603`)

#### 2.4 `3× ST USBLC6-2SC6` (`U201`, `U202`, `U203`) Flow-Through ESD Pinout

Place each `USBLC6-2SC6` (`SOT-23-6`) **immediately behind its connector** (`< 3 mm`) so `D+`/`D-` route straight through without stubs:

| Pin | `USBLC6-2SC6` Function | `U201` (Host `J1`) | `U202` (Port 1 `J2`) | `U203` (Pogo `J3`) |
|---:|---|---|---|---|
| **1** | `I/O 1` (Connector Side) | `USB_UP_DP_RAW` | `USB_P1_DP_EXT` | `USB_P4_DP_EXT` |
| **2** | `GND` | `GND` (direct via) | `GND` (direct via) | `GND` (direct via) |
| **3** | `I/O 2` (Connector Side) | `USB_UP_DN_RAW` | `USB_P1_DN_EXT` | `USB_P4_DN_EXT` |
| **4** | `I/O 2` (Hub Side) | `USB_UP_DN` | `USB_P1_DN` | `USB_P4_DN` |
| **5** | `VBUS` | `5V_VBUS` + `C212 = 100 nF` | `VBUS_P1` + `C213 = 100 nF` | `VBUS_P4` + `C214 = 100 nF` |
| **6** | `I/O 1` (Hub Side) | `USB_UP_DP` | `USB_P1_DP` | `USB_P4_DP` |

#### 2.5 USB 2.0 Inrush Capacitance Compliance Audit (`≤ 10.0 µF` Unswitched `5V_VBUS`)

Per USB 2.0 Spec §7.2.4.1, total unswitched capacitance seen directly on `5V_VBUS` at cable insertion MUST stay **`≤ 10.0 µF`** (`≤ 50 µC` inrush charge):

| Sheet | Component / Rail Node | Nominal Cap on Unswitched `5V_VBUS` | Notes |
|---|---|---:|---|
| Sheet 2 | `U200` (`TPS562201`) `VIN` (`C200` + `C201`) | `4.7 µF + 0.1 µF = 4.8 µF` | Buck `C_OUT` (`44 µF`) is behind soft-start |
| Sheet 2 | `U201` (`USBLC6`) + `U204`/`U205` (`TPS2553` `IN`) (`C212, C206, C209`) | `3 × 0.1 µF = 0.3 µF` | `VBUS_P1` (`22 µF`) & `VBUS_P4` (`10 µF`) are behind `TPS2553` soft-start |
| Sheet 3 | `U301` (`CP2102N`) powered from **`3V3_SYS`** (Regulator Bypass) | **`0.0 µF`** | Saves `1–4.7 µF` off `5V_VBUS`; `VBUS` Pin 8 sees only `22.1k/47.5k` resistive divider |
| Sheet 4 | `U400` (`LM27762`) `VIN` (`C400` + `C401`) | `2.2 µF + 0.1 µF = 2.3 µF` | Disabled at plug-in (`DISP_EL_EN = LOW`); `ELVDD/ELVSS` caps isolated |
| Sheet 4 | `U401` (`TPS7A2033`) `IN` (`C406`) | `1.0 µF` | Disabled at plug-in (`DISP_VDD_EN = LOW`); `OLED_VDD3V3` cap isolated |
| Sheet 4 | `U402` (`SN74LV1T34`) + `6× SK6812MINI-E` (`C409`–`C415`) | `7 × 0.1 µF = 0.7 µF` | Local HF decoupling per LED |
| **TOTAL** | **All Unswitched Capacitance on `5V_VBUS`** | **`9.1 µF` nominal (`~6.4 µF` effective @ 5V DC bias)** | **PASS — Strictly `≤ 10.0 µF` USB 2.0 compliant!** |

*(If `C200` is kept `4.7 µF` `0603` X5R 10V, effective DC-biased capacitance is `~3.1 µF`, keeping total effective `5V_VBUS` capacitance around `~6.4 µF` — rock-solid on every MacBook, Windows laptop, and powered/unpowered USB hub.)*

---

### Sheet 3 — MCU (`ESP32-S3-WROOM-1-N16R8`), Unbrickable Auto-Reset (`CP2102N`) & Internal Recovery Pads

#### 3.1 Major Components (Sheet 3)

| RefDes | Part / MPN | Package | Role |
|---|---|---|---|
| `U300` | `Espressif ESP32-S3-WROOM-1-N16R8` | 41-Pad SMD Module | **Main MCU** (16 MB Quad Flash, **8 MB Octal PSRAM**, PCB Antenna) |
| `U301` | `Silicon Labs CP2102N-A02-GQFN28` | QFN-28 (`5×5 mm`) | **Unbrickable USB-to-UART0 Auto-Reset Bridge** (Hub Port 3) |
| `Q300`, `Q301` | `2× MMBT3904` NPN Transistors | SOT-23 | **Espressif `DTR`/`RTS` Auto-Reset Pair** (`Q300 = EN`, `Q301 = GPIO0`) |
| `TP300`–`TP302` | `3× 1.5 mm` Unpopulated ENIG Test Pads | SMT Pad | **Internal Bench Recovery Pads (`GND`, `EN`, `GPIO0`)** — zero external buttons! |

#### 3.2 Complete 41-Pin `ESP32-S3-WROOM-1-N16R8` Allocation & Strapping Audit

**Total GPIOs Used: `17` of `36` module-exposed GPIO pads** (`13` clean spare GPIOs free; `3` Octal PSRAM forbidden; `3` unused strapping).

| Mod Pin | Module Name | Assigned Net | Dir | Sheet / Target | Strapping / Silicon Safety Audit |
|---:|---|---|---|---|---|
| **1** | `GND` | `GND` | P | Ground | Direct tie to L2 GND plane |
| **2** | `3V3` | `3V3_SYS` | P | Sheet 2 | **`C300 = 10 µF`** + **`C301 = 100 nF`** (`0603`) right at Pin 2 |
| **3** | `EN` | `ESP_EN` | I | `Q300` + `TP301` | **`R300 = 10 kΩ`** pull-up to `3V3_SYS` + **`C302 = 1.0 µF`** to `GND` (`τ = 10 ms` — mandatory for reliable `esptool-js` auto-reset!) |
| **4** | `IO4` | **`RGB_DATA`** | O | Sheet 4 `U402` | Clean RMT GPIO; `10 kΩ` pull-down on Sheet 4 prevents boot flicker |
| **5** | `IO5` | **`DOCK_DET_N`** | I | Sheet 1 `U101` | Active-LOW `OwO Pad` magnetic dock presence telemetry |
| **6** | `IO6` | `NC` *(Spare)* | — | — | Clean spare GPIO |
| **7** | `IO7` | `NC` *(Spare)* | — | — | Clean spare GPIO |
| **8** | `IO15` | `NC` *(Spare)* | — | — | Clean spare GPIO |
| **9** | `IO16` | `NC` *(Spare)* | — | — | Clean spare GPIO |
| **10** | `IO17` | **`DISP_VDD_EN`** | O | Sheet 4 `U401` | **`10 kΩ` pull-down** on Sheet 4 (AMOLED `VCI`/`VDDIO` LDO enable) |
| **11** | `IO18` | **`DISP_EL_EN`** | O | Sheet 4 `U400` | **`10 kΩ` pull-down** on Sheet 4 (AMOLED `±3.6 V` `LM27762` enable) |
| **12** | `IO8` | **`DISP_RST`** | O | Sheet 4 `J400` | Via **`33 Ω`** series R (`R406`); active-LOW AMOLED hardware reset |
| **13** | `IO19` | **`USB_ESP_DN`** | I/O | Sheet 1 `U100` P2 | Native USB 2.0 `D-` (`90 Ω` diff pair; CDC / WebSerial / USB-JTAG) |
| **14** | `IO20` | **`USB_ESP_DP`** | I/O | Sheet 1 `U100` P2 | Native USB 2.0 `D+` (`90 Ω` diff pair) |
| **15** | `IO3` | **`NC` (STRAPPING)** | — | — | **JTAG Source Strapping Pin** — LEAVE UNCONNECTED (default USB-JTAG) |
| **16** | `IO46` | **`NC` (STRAPPING)** | — | — | **Boot/ROM Print Strapping Pin** (internal PD = `0`) — MUST LEAVE UNCONNECTED |
| **17** | `IO9` | **`DISP_D3`** | I/O | Sheet 4 `J400` | **Native `SPI2` (`FSPIHD`) IO MUX** via `33 Ω` (`R405`) |
| **18** | `IO10` | **`DISP_CS`** | O | Sheet 4 `J400` | **Native `SPI2` (`FSPICS0`) IO MUX** via `33 Ω` (`R400`) |
| **19** | `IO11` | **`DISP_D0`** | I/O | Sheet 4 `J400` | **Native `SPI2` (`FSPID`) IO MUX** via `33 Ω` (`R402`) |
| **20** | `IO12` | **`DISP_CLK`** | O | Sheet 4 `J400` | **Native `SPI2` (`FSPICLK`) IO MUX** via `33 Ω` (`R401`) |
| **21** | `IO13` | **`DISP_D1`** | I/O | Sheet 4 `J400` | **Native `SPI2` (`FSPIQ`) IO MUX** via `33 Ω` (`R403`) |
| **22** | `IO14` | **`DISP_D2`** | I/O | Sheet 4 `J400` | **Native `SPI2` (`FSPIWP`) IO MUX** via `33 Ω` (`R404`) |
| **23** | `IO21` | **`DISP_TE`** | I | Sheet 4 `J400` | AMOLED Tearing Effect (VSYNC) input |
| **24** | `IO47` | `NC` *(Spare)* | — | — | Clean spare GPIO (`3.3 V` on `N16R8`) |
| **25** | `IO48` | `NC` *(Spare)* | — | — | Clean spare GPIO (`3.3 V` on `N16R8`) |
| **26** | `IO45` | **`NC` (STRAPPING)** | — | — | **`VDD_SPI` Voltage Strapping Pin** (internal PD = `0` → **`3.3 V` Flash/PSRAM**). **NEVER pull high** or module won't boot! |
| **27** | `IO0` | **`ESP_BOOT0`** | I/O | `Q301` + `TP302` | **Boot Mode Strapping Pin** (`R301 = 10 kΩ` pull-up to `3V3_SYS`). `HIGH` = SPI Boot, `LOW` = Serial Download |
| **28** | `IO35` | **`DO NOT USE (NC)`** | — | **FORBIDDEN** | **Internally tied to Octal PSRAM `SPIIO6` on `N16R8`! Mark `No-ERC`!** |
| **29** | `IO36` | **`DO NOT USE (NC)`** | — | **FORBIDDEN** | **Internally tied to Octal PSRAM `SPIIO7` on `N16R8`! Mark `No-ERC`!** |
| **30** | `IO37` | **`DO NOT USE (NC)`** | — | **FORBIDDEN** | **Internally tied to Octal PSRAM `SPIDQS` on `N16R8`! Mark `No-ERC`!** |
| **31** | `IO38` | `NC` *(Spare)* | — | — | Clean spare GPIO |
| **32–35** | `IO39–42` | `NC` *(Spare/JTAG)* | — | — | Hardware JTAG (`MTCK/MTDO/MTDI/MTMS`); unused since USB-JTAG is on Port 2 |
| **36** | `RXD0 (IO44)` | **`UART0_RXD`** | I | `U301` Pin 26 (`TXD`) | Via **`R304 = 330 Ω`** (`0603`) series damping/isolation |
| **37** | `TXD0 (IO43)` | **`UART0_TXD`** | O | `U301` Pin 25 (`RXD`) | Via **`R305 = 330 Ω`** (`0603`) series damping/isolation |
| **38** | `IO2` | `NC` *(Spare)* | — | — | Clean spare GPIO |
| **39** | `IO1` | `NC` *(Spare)* | — | — | Clean spare GPIO |
| **40** | `GND` | `GND` | P | Ground | Direct tie to L2 GND plane |
| **41** | `EPAD` | `GND` | P | Ground | `9-via` (`3×3`, `0.30 mm` drill) thermal/RF stitch to L2/L3 GND |

*(Internal SoC pins **`GPIO26–GPIO34`** are not brought out on `WROOM-1` — they are permanently consumed inside the module by the 16 MB Quad Flash and 8 MB Octal PSRAM.)*

#### 3.3 `Silicon Labs CP2102N-A02-GQFN28` (`U301`) & Dual-`MMBT3904` Auto-Reset Wiring

- **Power Mode (External `3.3 V` Regulator Bypass — Silicon Labs Datasheet Fig 2.2):**
  - Pin 6 (`VDD`) + Pin 7 (`VREGIN`) **tied together to `3V3_SYS`** with **`C303 = 1.0 µF`** + **`C304 = 100 nF`** (`0603`) to `GND`.
  - *Why External `3.3 V` mode beats `5 V` bus-powered mode here:* (1) Removes `1–4.7 µF` from unswitched `5V_VBUS` (aiding USB `≤10 µF` inrush compliance); (2) Locks `CP2102N` I/O supply to `ESP32-S3`'s exact `3V3_SYS` rail so neither IC can back-power the other during ramp-up; (3) Eliminates internal LDO dissipation.
- **MANDATORY `VBUS` Pin Voltage Divider (Silicon Labs Rev 1.4+ Errata — Zero Exception!):**
  - Pin 8 (`VBUS`) ← **`R306 = 22.1 kΩ` (`1%`, `0603`)** from `5V_VBUS` + **`R307 = 47.5 kΩ` (`1%`, `0603`)** from Pin 8 to `GND`.
  - **Voltage Check:** `5.0 V × 47.5 / (22.1 + 47.5) = 3.41 V` (`3.24–3.58 V` across `4.75–5.25 V` VBUS; strictly within `VBUS ≤ VIO + 2.5 V` and `VIH ≥ 0.7 × VDD = 2.31 V`, and safe when `3V3_SYS` is off!).
- **Remaining `CP2102N` QFN-28 Pins:**
  - Pin 3 (`GND`) + `EP` (Thermal Pad): `GND` (`4×` stitched vias)
  - Pin 4 (`D+`): `USB_CP_DP` ← `USB2514B` Port 3 (`USBDP_DN3`, Pin 7)
  - Pin 5 (`D-`): `USB_CP_DN` ← `USB2514B` Port 3 (`USBDM_DN3`, Pin 6)
  - Pin 9 (`~RSTb`): **`R308 = 10 kΩ`** (`0603`) pull-up to `3V3_SYS` (never float!)
  - Pin 24 (`~RTS`): `CP_RTS_N` → Auto-reset network
  - Pin 25 (`RXD`): ← `R305` (`330 Ω`) ← `ESP32-S3` `UART0_TXD` (`GPIO43`)
  - Pin 26 (`TXD`): → `R304` (`330 Ω`) → `ESP32-S3` `UART0_RXD` (`GPIO44`)
  - Pin 28 (`~DTR`): `CP_DTR_N` → Auto-reset network
  - Pins `1, 2, 10–23, 27` (`~DCD, RI, NC, ~SUSPENDb, SUSPEND, CHREN, CHR1, CHR0, GPIO.0–6, ~CTS, ~DSR`): **`NC`** (leave unconnected; mark `No-ERC` on unused outputs).
- **Dual-`MMBT3904` Unbrickable Auto-Reset Circuit:**
  - `Q300` (`MMBT3904`): Base ← **`R302 = 10 kΩ`** ← `CP_RTS_N`; Emitter → `CP_DTR_N`; Collector → `ESP_EN` (`U300` Pin 3).
  - `Q301` (`MMBT3904`): Base ← **`R303 = 10 kΩ`** ← `CP_DTR_N`; Emitter → `CP_RTS_N`; Collector → `ESP_BOOT0` (`U300` Pin 27).
- **Internal Bench Recovery Pads (`TP300`–`TP302`, Bottom/Top Exposed ENIG, `2.54 mm` pitch, Unpopulated):**
  - `TP300` = `GND`, `TP301` = `ESP_EN`, `TP302` = `ESP_BOOT0`.

---

### Sheet 4 — Display Sub-Block (`RM690B0` 2.41" AMOLED + Bipolar Rails) & Coplanar Ambient RGB

#### 4.1 Major Components (Sheet 4)

| RefDes | Part / MPN | Package | Role |
|---|---|---|---|
| `J400` | `Hirose FH35C-45S-0.3SHW(50)` *(2nd source: `Molex 502598-4591` — lock one footprint!)* | 45-Pin `0.3 mm` ZIF FPC | **2.41" `BOE B024JMV-N50-6DP0` `RM690B0` AMOLED FPC Connector** |
| `U400` | `TI LM27762DSSR` | 12-WSON (`3×2 mm`) | **Inductorless Bipolar Charge Pump + LDOs (`ELVDD = +3.60 V`, `ELVSS = −3.61 V`)** |
| `U401` | `TI TPS7A2033PDBVR` *(drop-in: `TLV75533PDBVR`)* | SOT-23-5 | **Clean Isolated `3.30 V` LDO (`OLED_VDD3V3` → `VCI` + `VDDIO`)** |
| `U402` | `TI SN74LV1T34DBVR` | SOT-23-5 | **3.3 V → 5.0 V Single-Gate RGB Data Level Shifter** |
| `LED400`–`LED405` | `6× Opsco SK6812MINI-E` (Reverse-Mount Addressable RGB) | SMD `3.2×2.8 mm` | **Coplanar `Z = 4.5–6.7 mm` Diffuser Rim Ambient RGB** (capped `≤180 mA` in FW) |

#### 4.2 Display Power Sub-Circuit (`U400` `LM27762DSSR` & `U401` `TPS7A2033PDBVR`)

- **`U400` (`TI LM27762DSSR`, 12-WSON — `ELVDD = +3.60 V`, `ELVSS = −3.61 V`):**
  - Pin 1 (`PGOOD`): `GND` (tie to `GND` per TI datasheet when unused!)
  - Pin 2 (`FB+`, `V_REF+ = +1.20 V`):
    - **`R407 = 200 kΩ` (`1%`, `0603`)** from `OLED_ELVDD` to `FB+`
    - **`R408 = 100 kΩ` (`1%`, `0603`)** from `FB+` to `GND` *(bottom R `≥50 kΩ` per TI datasheet)*
    - **Exact Output:** `+1.20 V × (1 + 200 / 100) = +3.600 V`
  - Pin 3 (`VIN`): `5V_VBUS` + **`C400 = 2.2 µF`** (`0603`, 10V X5R) + **`C401 = 100 nF`** (`0603`)
  - Pin 4 (`GND`) + Thermal Pad: `GND` (`4× 0.30 mm` vias; `ΔT ≈ +12.6 °C` @ max 72.4 mA white screen)
  - Pin 5 (`CP`): **`C403 = 2.2 µF`** (`0603`, 10V X7R) to `GND` (charge-pump negative reservoir)
  - Pin 6 (`OUT-`): **`OLED_ELVSS` (`−3.61 V`)** + **`C405 = 10 µF`** (`0603`, 10V X5R) + `100 nF` at `J400` Pins 3–4
  - Pin 7 (`FB-`, `V_REF- = −1.22 V`):
    - **`R409 = 196 kΩ` (`1%`, `0603`)** from `OLED_ELVSS` to `FB-`
    - **`R410 = 100 kΩ` (`1%`, `0603`)** from `FB-` to `GND`
    - **Exact Output:** `−1.22 V × (1 + 196 / 100) = −3.611 V` *(BOM-consolidation alt: `200 kΩ / 100 kΩ` → `−3.66 V`, still in spec)*
  - Pin 8 (`EN-`) & Pin 12 (`EN+`): **Tied together to `DISP_EL_EN`** (`ESP32-S3 GPIO18`) + **`R411 = 10 kΩ`** pull-down to `GND` (engages active discharge to `0 V` when LOW!)
  - Pin 9 (`C1-`) & Pin 10 (`C1+`): **`C402 = 1.0 µF`** (`0603`, 10V X7R) flying capacitor directly between Pins 9 and 10
  - Pin 11 (`OUT+`): **`OLED_ELVDD` (`+3.60 V`)** + **`C404 = 10 µF`** (`0603`, 10V X5R) + `100 nF` at `J400` Pins 6–7

- **`U401` (`TI TPS7A2033PDBVR`, SOT-23-5 — Clean `OLED_VDD3V3 = +3.30 V`):**
  - Pin 1 (`IN`): `5V_VBUS` + **`C406 = 1.0 µF`** (`0603`, 10V X5R)
  - Pin 2 (`GND`): `GND`
  - Pin 3 (`EN`): **`DISP_VDD_EN`** (`ESP32-S3 GPIO17`) + **`R412 = 10 kΩ`** pull-down to `GND`
  - Pin 4 (`NC`): `NC`
  - Pin 5 (`OUT`): **`OLED_VDD3V3` (`+3.30 V`)** + **`C407 = 10 µF`** (`0603`, 10V X5R) + **`C408 = 100 nF`** (`0603`) at `J400` Pins 9 & 11

#### 4.3 Complete 45-Pin `Hirose FH35C-45S-0.3SHW(50)` (`J400`) Pinout & QSPI Termination

Place `33 Ω` (`0603`, 1%) series damping resistors `R400–R406` close to `ESP32-S3` (Sheet 3/4 boundary) to suppress QSPI ringing at 40–80 MHz:

| `J400` Pin(s) | Panel Signal | Net Connection | Notes |
|---:|---|---|---|
| 1, 2, 5, 8, 10, 12, 17, 30, 33, 34, 37, 38, 41, 42, 44, 45, 46–47 (Tabs) | `GND` | `GND` | Solid L2 ground plane stitch |
| 3, 4 | `ELVSS` | `OLED_ELVSS` (`−3.61 V`) | Local `100 nF` (`C416`) at pins |
| 6, 7 | `ELVDD` | `OLED_ELVDD` (`+3.60 V`) | Local `100 nF` (`C417`) at pins |
| 9 | `VCI` | `OLED_VDD3V3` (`+3.30 V`) | Clean analog/charge-pump rail |
| 11 | `VDDIO` | `OLED_VDD3V3` (`+3.30 V`) | Matches `ESP32-S3` `3.3 V` I/O — zero level shifters |
| 13 | `TE1` | `NC` | Unused secondary TE |
| 14 | `SWIRE` | `TP400` (`NC` test pad) | Leave open per RM690B0 §4.4 |
| 15 | `TE` | **`DISP_TE`** → `ESP32-S3 GPIO21` | VSYNC frame sync (`DCS 0x35`) |
| 16 | `RESX` | `DISP_RST_FPC` ← **`R406 = 33 Ω`** ← `DISP_RST` (`GPIO8`) | **`R413 = 10 kΩ`** pull-up to **`OLED_VDD3V3`** *(never `3V3_SYS`, prevents back-power when display off!)* |
| 18 | `SDI_RDX` | `DISP_D0_FPC` ← **`R402 = 33 Ω`** ← `DISP_D0` (`GPIO11` `FSPID`) | QSPI Lane 0 |
| 19 | `DCX` | `DISP_D1_FPC` ← **`R403 = 33 Ω`** ← `DISP_D1` (`GPIO13` `FSPIQ`) | QSPI Lane 1 |
| 20 | `SCL` | `DISP_CLK_FPC` ← **`R401 = 33 Ω`** ← `DISP_CLK` (`GPIO12` `FSPICLK`) | QSPI Clock (`40 MHz` spec / `80 MHz` IO MUX) |
| 21 | `CSX` | `DISP_CS_FPC` ← **`R400 = 33 Ω`** ← `DISP_CS` (`GPIO10` `FSPICS0`) | QSPI Chip Select |
| 22 | `D0` | `DISP_D2_FPC` ← **`R404 = 33 Ω`** ← `DISP_D2` (`GPIO14` `FSPIWP`) | QSPI Lane 2 |
| 23 | `D1` | `DISP_D3_FPC` ← **`R405 = 33 Ω`** ← `DISP_D3` (`GPIO9` `FSPIHD`) | QSPI Lane 3 |
| 24–29 | `D2`–`D7` | `NC` | Unused parallel bus |
| 31 | `IM1` | **`R414 = 10 kΩ`** → **`OLED_VDD3V3`** | `IM[1:0] = 2'b10` locks **QUAD-SPI** |
| 32 | `IM0` | **`GND`** | `IM[1:0] = 2'b10` locks **QUAD-SPI** |
| 35, 36, 39, 40 | `D0P/N`, `CLKP/N` | `NC` | Unused MIPI DSI lanes |
| 43 | `MTP` | `NC` | Factory OTP pin; leave open |

#### 4.4 Coplanar Ambient RGB Sub-Circuit (`U402` + `6× SK6812MINI-E`)

- **`U402` (`TI SN74LV1T34DBVR`, SOT-23-5 — `3.3 V → 5.0 V` Single-Gate Buffer):**
  - Pin 1 (`NC`): `NC`
  - Pin 2 (`A`): `RGB_DATA` (`ESP32-S3 GPIO4`) + **`R415 = 10 kΩ`** pull-down to `GND` (prevents boot flicker!)
  - Pin 3 (`GND`): `GND`
  - Pin 4 (`Y`): → **`R416 = 220 Ω`** (`0603` series damping) → `RGB_DIN_5V` → `LED400` `DIN`
  - Pin 5 (`VCC`): `5V_VBUS` + **`C409 = 100 nF`** (`0603`) to `GND`
- **`LED400`–`LED405` (`6× SK6812MINI-E`, Reverse-Mount Perimeter Ring aligned to `Z = 4.5–6.7 mm` Diffuser Rim):**
  - Daisy-chain: `RGB_DIN_5V` → `LED400(DIN→DOUT)` → `LED401` → `LED402` → `LED403` → `LED404` → `LED405(DIN)` (`LED405 DOUT = NC`).
  - Power: `VDD` → `5V_VBUS`, `VSS` → `GND`, with **one dedicated `100 nF` (`0603`) bypass capacitor (`C410`–`C415`) within `2 mm` of every LED**.
  - Firmware enforces a hard global current cap **`≤ 180 mA`** (spec `≤150–200 mA`).

---

## 3. Critical Electrical Audit Checklist (Zero-Rev-A-Bodge Traps!)

Every item below is a **verified real-world Rev-A silicon killer** caught and closed before schematic capture:

| # | Trap / Failure Mode | Root Cause | Locked Design Mitigation (Verify in ERC & Review) |
|---:|---|---|---|
| **1** | **`ESP32-S3-N16R8` Octal PSRAM Crash (`GPIO35–37`)** | Module pads 28 (`IO35`), 29 (`IO36`), 30 (`IO37`) exist physically on `WROOM-1`, but on `-R8` (`N16R8`) they are internally wired to Octal PSRAM (`SPIIO6/7`, `SPIDQS`). Any trace or pull resistor breaks PSRAM boot! | Strictly **`NC` (`No-ERC`)** on Pins 28, 29, 30. Zero traces routed into/through these pads. Also confirm `GPIO45` (Pin 26) stays floating (`0` → `3.3 V` `VDD_SPI`), `GPIO46` (Pin 16) floating (`0`), `GPIO3` (Pin 15) floating. |
| **2** | **`USB2514B` Bus-Powered `100 mA` OS Rejection + `NON_REM` Prefix Trap** | (a) Strapping `CFG_SEL[1:0] = 10` (bus-powered) makes macOS/Windows reject any downstream device requesting `>100 mA` (kills `Wooting UwU Stealth`, `ESP32-S3`, and `OwO Pad`!). (b) `NON_REM[1:0]` only marks sequential prefixes (`P1`, `P1..2`, `P1..3`), never `P2+P3` alone. | Strap **`CFG_SEL[1:0] = 00`** (`100 kΩ` PD on Pins 24 & 25 → Self-Powered descriptor, `500 mA/port` allowed, Individual Power + Individual OCS) and **`NON_REM[1:0] = 00`** (`100 kΩ` PD on Pins 22 & 28 → all ports cleanly removable). Hardware safety is enforced by `2× TPS2553` (`506 mA`) + speakerless power budget. |
| **3** | **`USB2514B` Floating `OCS_N` / `TEST` / `CRFILT`/`PLLFILT`** | (a) Unpulled `OCS_N2/3` can noise-trigger over-current shutdown on internal ESP32/CP2102N ports. (b) Floating `TEST` (Pin 11) enters factory test mode. (c) Missing `1.0 µF` low-ESR caps on `CRFILT` (Pin 14) / `PLLFILT` (Pin 34) breaks HS PLL lock. | External **`10 kΩ` pull-ups** to `3V3_SYS` on ALL four `OCS_N[1:4]` pins (13, 17, 19, 21). Tie **`TEST` (Pin 11) directly to `GND`**. Place **`1.0 µF` low-ESR MLCCs** right at `CRFILT` (Pin 14) and `PLLFILT` (Pin 34). **`RBIAS` (Pin 35) = `12.0 kΩ 1%`**. **`VBUS_DET` (Pin 27) = `100 kΩ / 100 kΩ`** divider from `5V_VBUS`. |
| **4** | **`DRV5032` → `TPS2553` Polarity Inversion + Self-Magnet Latch Trap** | (a) **ALL `DRV5032` variants (`FA`/`DU`/`FC`) drive `OUT = LOW` when magnetized**, while `TPS2553` `EN` is **Active-HIGH** — direct wiring would keep front pogo live at `5 V` undocked and turn `OwO Pad` OFF when docked! (b) Terminal's own `Ø6×3 mm` N52 alignment magnets at `X = ±16.5 mm` will permanently latch a nearby omnipolar Hall sensor! | (a) Insert shared-MPN **`Q200` (`MMBT3904`) inverter** gating `PRTPWR4` → `U205 EN` (`PORT4_EN = PRTPWR4 AND !DOCK_DET_N`) + DNP `0 Ω` override `R208`. (b) Use unipolar **`DRV5032DUDBZR`** placed at the Terminal's `X = 0` / offset null zone (verified `B_Z < 0.8 mT` from Terminal's own `±16.5 mm` magnets) triggered by a dedicated small Pad magnet (or verified FEA polarity reversal — gate in Enclosure/PCB mechanical co-design!). |
| **5** | **`CP2102N` `VBUS` Pin Damage & Auto-Reset Timing Failure** | (a) Direct `5 V` into `CP2102N` Pin 8 (`VBUS`) violates Silicon Labs Rev 1.4+ abs-max rating (`VIO + 2.5 V`), destroying chips on hot-plug. (b) `0.1 µF` on `ESP_EN` fails `esptool-js` WebSerial auto-reset on macOS due to USB `DTR`/`RTS` skew. | Mandatory **`22.1 kΩ` / `47.5 kΩ` (`1%`) divider** on `CP2102N` Pin 8 (`3.41 V`). Power `CP2102N` `VREGIN = VDD = 3V3_SYS` (external 3.3 V mode). Pull `~RSTb` (Pin 9) up via `10 kΩ`. Use **`10 kΩ` + `1.0 µF`** (`τ = 10 ms`) on `ESP_EN` (Pin 3). |
| **6** | **USB-C `CC` Resistors & `≤10 µF` Inrush Compliance** | (a) Sharing one `5.1 kΩ` across `CC1+CC2` breaks e-marked cables. (b) Using `22 kΩ` `Rp` on `500 mA`-limited Port 1 trips `TPS2553`. (c) `>10 µF` unswitched on `5V_VBUS` trips host ports. | Separate `5.1 kΩ` `Rd` on `J1` `CC1`/`CC2`; separate **`56 kΩ` `Rp` to `VBUS_P1`** on `J2` `CC1`/`CC2`. Total unswitched `5V_VBUS` capacitance audited to **`9.1 µF` nominal (`~6.4 µF` effective)** — strictly `≤10 µF` compliant. |
| **7** | **Display Back-Powering via `RESX` / `IM1` Pull-Ups** | Pulling AMOLED `RESX` or `IM1` to always-on `3V3_SYS` back-powers `RM690B0` ESD diodes while `DISP_VDD_EN = LOW`. | Tie `R413` (`RESX` pull-up) and `R414` (`IM1` strap) strictly to switched **`OLED_VDD3V3`** (NEVER `3V3_SYS`). |

### Speakerless `5V` USB-C Power Budget Summary (`ADR-0010`)

*(Zero `MAX98357A`, zero `470 µF` cap, zero audio spikes — massive USB headroom!)*

| Subsystem / Load | Typical Active (`mA` @ `5V_VBUS`) | Peak / Worst-Case (`mA` @ `5V_VBUS`) | Supply Path & Control |
|---|---:|---:|---|
| `USB2514B` (4 ports HS) + `CP2102N` + `DRV5032` | `~40 mA` | `~75 mA` | `3V3_SYS` via `TPS562201` (η ≈ 90%) |
| `ESP32-S3-N16R8` (240 MHz QSPI 60 FPS; Wi-Fi OFF typ / TX peak) | `~85 mA` | `~255 mA` *(Wi-Fi TX burst)* | `3V3_SYS` via `TPS562201` (η ≈ 90%) |
| `2.41"` `RM690B0` AMOLED (`VCI/VDDIO` + `LM27762 ±3.6 V`) | `~60 mA` *(30% APL dark UI)* | `~165 mA` *(100% full white)* | Direct `5V_VBUS` (`TPS7A2033` + `LM27762`) |
| `Ambient RGB` (`6× SK6812MINI-E` + `SN74LV1T34`) | `~80 mA` *(breathe)* | **`180 mA`** *(hard FW cap)* | Direct `5V_VBUS` (SW capped `≤150–200 mA`) |
| **Subtotal: `OwO Terminal S1` Standalone** | **`~265 mA`** | **`~480 mA`** *(Wi-Fi off)* / **`~675 mA`** *(Wi-Fi TX)* | Runs even on a `500 mA` USB 2.0 port w/ Wi-Fi off! |
| **+ Docked `OwO Pad` (Port 4, `RP2040` + 6× RGB capped `≤150 mA`)** | `~140 mA` | `~185 mA` | `U205` `TPS2553` (`506 mA` lim) |
| **Combined Total (`Terminal S1` + `OwO Pad`)** | **`~405 mA`** | **`~665 mA`** *(Wi-Fi off)* / **`~860 mA`** *(all maxed)* | **Fits `900 mA` USB 3.0 & leaves `640 mA` (`43%`) margin on `1.5 A` USB-C!** |
| **Alternative: + `Wooting UwU Stealth` (Port 1)** | `~200 mA` | `~400 mA` | `U204` `TPS2553` (`506 mA` lim) |
| **Combined Total (`Terminal S1` + `UwU Stealth`)** | **`~465 mA`** | **`~880 mA`** *(Wi-Fi off)* / **`~1,075 mA`** *(all maxed)* | **Leaves `425 mA` (`28%`) margin inside `1.5 A` USB-C!** |

---

## 4. Consolidated Passive Value Table (`0603` Tier-1 BOM Policy)

Minimize unique reels for PCBWay turnkey SMT:
- **Resistors (`0603`, `1%`, `1/10W`, Yageo `RC0603FR-07...`):**
  - `33 Ω` (×7: `R400–R406` QSPI + `DISP_RST`)
  - `220 Ω` (×1: `R416` RGB data damping)
  - `330 Ω` (×2: `R304–R305` UART0 TX/RX isolation)
  - `5.1 kΩ` (×2: `R101–R102` upstream USB-C `CC1`/`CC2`)
  - `10.0 kΩ` (×15: `OCS_N1–4`, `HUB_RESET_N`, `TPS562201 R2`, `P4_EN`/`Q200`, `ESP_EN`/`BOOT0`, `CP2102N ~RSTb`, `Q300/Q301` bases, `DISP_VDD_EN`/`EL_EN`/`RESX`/`IM1`, `RGB_DATA` PD)
  - `12.0 kΩ` (×1: `R109` `USB2514B RBIAS` — **1% mandatory**)
  - `22.1 kΩ` (×1: `R306` `CP2102N VBUS` top)
  - `33.0 kΩ` (×1: `R200` `TPS562201` FB top → `3.302 V`)
  - `44.2 kΩ` (×2: `R203–R204` `2× TPS2553 ILIM` → `506 mA`)
  - `47.5 kΩ` (×1: `R307` `CP2102N VBUS` bottom)
  - `56.0 kΩ` (×2: `R103–R104` Port 1 USB-C `Rp` `CC1`/`CC2`)
  - `100 kΩ` (×10: `USB2514B` `CFG_SEL[1:0]`/`NON_REM[1:0]`/`VBUS_DET` ×2, `U200 EN`, `U204 EN` PD, `LM27762 FB+/FB-` bottom ×2)
  - `196 kΩ` (×1: `R409` `LM27762 FB-` top → `−3.611 V`)
  - `200 kΩ` (×1: `R407` `LM27762 FB+` top → `+3.600 V`)
  - `0 Ω` (×1 DNP: `R208` Rev A dock override)
- **Capacitors (Murata/Samsung MLCC, `0603` except `22 µF` `0805`):**
  - `27 pF` `C0G/NP0 5% 50V` `0603` (×2: `Y100` `24 MHz` load caps)
  - `100 nF` `X7R 16V` `0603` (~26 pcs: every IC `VDD`, `VBST`, `USBLC6`, `6× SK6812MINI-E`, FPC pins)
  - `1.0 µF` `X7R 10V` `0603` (×7: `CRFILT`, `PLLFILT`, `HUB_RESET_N`, `ESP_EN`, `CP2102N`, `LM27762 C_FLY`, `TPS7A2033 IN`)
  - `2.2 µF` `X7R 10V` `0603` (×2: `LM27762 VIN`, `LM27762 CP`)
  - `4.7 µF` `X5R 10V` `0603` (×2: `TPS562201 VIN`, `USB2514B VDD33` bulk)
  - `10 µF` `X5R 10V` `0603` (×5: `ESP32-S3 3V3`, `VBUS_P4`, `OLED_ELVDD`, `OLED_ELVSS`, `OLED_VDD3V3`)
  - `22 µF` `X5R 10V` `0805` (×3: `TPS562201` `3V3_SYS` ×2, `VBUS_P1` ×1)

---

## 5. Fusion Electronics Sheet-by-Sheet Execution Sub-Tickets & ERC Review Gate

Execute schematic capture in `hardware/terminal/owo-terminal-s1.fsch` as **5 atomic sub-tickets** (using `groundplane-studio/fusion-electronics-mcp` + Tier-1 managed libraries) before starting PCB layout (`owo-terminal-s1.fbrd`):

### Sub-Ticket Breakdown

1. **`SCH-01` — Managed Library Verification & Pin-Swap Lock:**
   - Verify exact Fusion Electronics symbol + 3D STEP + footprint pin numbering against primary datasheets for: `ESP32-S3-WROOM-1-N16R8` (41-pad), `USB2514B-AEZC` (QFN-36), `CP2102N-A02-GQFN28` (QFN-28), `LM27762DSSR` (12-WSON), `TPS562201DDCR` (SOT-23-6), `TPS2553DBVR` (SOT-23-6), `TPS7A2033PDBVR` (SOT-23-5), `SN74LV1T34DBVR` (SOT-23-5), `USBLC6-2SC6` (SOT-23-6), `DRV5032DUDBZR` (SOT-23-3), `FH35C-45S-0.3SHW(50)` (45-pin `0.3 mm`), `GCT USB4105-GF-A`, `Mill-Max 829-22-004-20-001101`, `SK6812MINI-E`.
   - Attach `MPN`, `MANUFACTURER`, `LCSC`/`DIGIKEY` attributes to every device for automated PCBWay BOM export.
2. **`SCH-02` — Capture Sheet 1 (USB-C, `USB2514B`, Port 1 & Port 4 Pogo + `DRV5032`):**
   - Draw `J1`, `J2`, `J3`, `U100`, `Y100`, `U101`, all straps (`CFG_SEL[1:0]=00`, `NON_REM[1:0]=00`, `OCS_N[1:4]` `10 kΩ` PU, `TEST=GND`, `RBIAS=12.0 kΩ`, `VBUS_DET` `100k/100k`, `CRFILT/PLLFILT=1.0 µF`), `5.1 kΩ` `Rd`, `56 kΩ` `Rp`, and `90 Ω` differential pair net classes (`USB_UP_*`, `USB_P1_*`, `USB_ESP_*`, `USB_CP_*`, `USB_P4_*`).
3. **`SCH-03` — Capture Sheet 2 (Power Architecture & ESD):**
   - Draw `U200` (`TPS562201` + `33.0k/10.0k` + `2.2 µH` + `4.7 µF` in / `44 µF` out), `U204`/`U205` (`TPS2553` + `44.2 kΩ` `ILIM`), `Q200` (`MMBT3904` dock inverter + DNP `R208`), and `U201`–`U203` (`USBLC6-2SC6`).
4. **`SCH-04` — Capture Sheet 3 (`ESP32-S3-N16R8`, `CP2102N` & Recovery Pads):**
   - Draw `U300` with explicit `No-ERC` flags on `GPIO35–37`, `GPIO3`, `GPIO45`, `GPIO46`, and spares; draw `U301` (`VREGIN=VDD=3V3_SYS`, `22.1k/47.5k` `VBUS` divider, `10 kΩ` `~RSTb`, `330 Ω` UART series R), `Q300/Q301` auto-reset, `10 kΩ + 1.0 µF` on `ESP_EN`, and `TP300–TP302` Recovery Pads.
5. **`SCH-05` — Capture Sheet 4 (Display Sub-Block & Coplanar Ambient RGB) + ERC Gate:**
   - Draw `U400` (`LM27762`, `200k/100k` & `196k/100k`, `PGOOD=GND`), `U401` (`TPS7A2033`), `J400` (`FH35C-45S` w/ `33 Ω` series R, `IM1=OLED_VDD3V3`, `IM0=GND`, `RESX` PU to `OLED_VDD3V3`), `U402` (`SN74LV1T34` w/ `10 kΩ` PD & `220 Ω` out), and `LED400–LED405` (`6× SK6812MINI-E` w/ `6× 100 nF`).

### Mandatory ERC & Pre-Layout Sign-Off Gate (All Must Be `PASS` Before `.fbrd` Routing)

- [ ] **Zero ERC Errors** in Fusion Electronics (zero unconnected power pins, zero shorted outputs, zero single-pin nets; all intentional `NC` pins explicitly approved/marked).
- [ ] **Netlist Cross-Check — Zero Audio Remnants:** Confirm `MAX98357A`, `470 µF`, 3rd `TPS2553`, and `JST-GH` do NOT appear anywhere in BOM or netlist (`ADR-0010`).
- [ ] **`N16R8` Pin Audit:** Confirm `ESP32-S3` Pins `28, 29, 30` (`GPIO35–37`) and `15, 16, 26` (`GPIO3, 46, 45`) have **zero** attached nets.
- [ ] **`USB2514B` Strap & Power Audit:** Confirm `TEST` (Pin 11) = `GND`, `RBIAS` (Pin 35) = `12.0 kΩ 1%`, `CRFILT`/`PLLFILT` = `1.0 µF`, `OCS_N[1:4]` all have `10 kΩ` PU, `CFG_SEL[1:0] = 00`, `NON_REM[1:0] = 00`, `VBUS_DET` = `100k/100k`.
- [ ] **`DRV5032` → `TPS2553` Polarity & Magnet Audit:** Confirm `Q200` inverter sits between `DOCK_DET_N` and `U205 EN` (with DNP `R208`), and verify `U101` XY coordinates against Terminal's `±16.5 mm` N52 magnets in MCAD before PCB freeze.
- [ ] **`CP2102N` Errata Audit:** Confirm `22.1 kΩ / 47.5 kΩ` divider on Pin 8 (`VBUS`), `VREGIN = VDD = 3V3_SYS`, `10 kΩ` PU on `~RSTb`, `1.0 µF` on `ESP_EN`, and `TXD ↔ RXD` cross-over (`U301 Pin 26 → U300 Pin 36`; `U301 Pin 25 ← U300 Pin 37`).
- [ ] **USB Compliance Audit:** Confirm `5.1 kΩ` independent `Rd` on `J1`, `56 kΩ` independent `Rp` to `VBUS_P1` on `J2`, `44.2 kΩ` `ILIM` on `U204`/`U205`, and total unswitched `5V_VBUS` capacitance **`≤ 10.0 µF`** (`9.1 µF` nominal / `~6.4 µF` effective).
- [ ] **FPC Pin-1 & Mirror Check:** Verify `J400` (`FH35C-45S-0.3SHW(50)`) top/bottom contact orientation against the exact ordered `BOE B024JMV-N50-6DP0` vendor FPC mechanical drawing before freezing layout.
- [ ] **PDF Schematic & Netlist Export:** Commit `hardware/terminal/owo-terminal-s1.fsch` + rendered multi-sheet PDF schematic + exported CSV BOM for peer review before placing a single trace in `.fbrd`.
