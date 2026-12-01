# OwO Pad — Fusion Electronics (`.fsch`) Schematic, Pinout & Vial-QMK Hardware Blueprint

**Document:** Manufacturing Prep `03 / 10`  
**Target Assembly:** **`OwO Pad`** (`2×1` Smooth-Top Detachable 3-Key Hot-Swap Mechanical Companion Keypad — Locked `ADR-0010`)  
**Mechanical Envelope:** `78.0 × 40.0 × 20.0 mm` CNC 6061-T6 aluminum shell (`28.2 mm` to XDA PBT keycap rim) + `3.5 mm` satin-brass skirt (`Z = 1.0–4.5 mm`) + coplanar `2.2 mm` smoky polycarbonate Diffuser Rim (`Z = 4.5–6.7 mm`)  
**PCB Envelope:** **`72.0 × 34.5 × 1.6 mm`**, 4-Layer FR-4 (`TG150`), ENIG finish, mounted at **`Z = 6.80–8.40 mm`** (`1.5 mm` FR-4 switch plate at `Z = 11.90–13.40 mm`, rear-cleared at `Y = -11.0 mm`)  
**Status:** Ready for Autodesk Fusion Electronics (`.fsch` / `.fbrd`) Schematic Capture & `vial-qmk` Firmware Build  
**Primary References:** [`ADR-0010`](../adr/0010-speakerless-s1-pure-02-slim-wedge.md) · [`ADR-0006`](../adr/0006-addressable-rgb-underglow.md) · [`docs/SPEC.md`](../SPEC.md) · [`docs/research/owo-pad-architecture.md`](../research/owo-pad-architecture.md) · [`hardware/BOM.md`](../../hardware/BOM.md)

---

## 0. Executive Architectural Lock & Delta Summary

| Parameter | Locked Design Value | Engineering Basis / Verification |
|---|---|---|
| **PCB Form Factor** | `72.0 × 34.5 × 1.6 mm`, 4-Layer ENIG, `Z = 6.80–8.40 mm` | Fits inside `78.0 × 40.0 mm` CNC shell (`2.5 mm` walls) with `13.0 mm` open rear bay (`Y = -11.0..0.0 mm`) |
| **Dual-Input Power & USB Mux** | `TI TPS2116DRLR` (`SOT-583`) + `TI TS3USB221ARSER` (`UQFN-10`) *(alt: `onsemi FSUSB42MUX` `MSOP-10`)* | USB-C priority (`VIN1`, `4.30 V` threshold via `330 kΩ / 100 kΩ`), Pogo fallback (`VIN2`), true Reverse-Current Blocking (RCB), `<10 mV` drop |
| **ESD Protection** | `2× ST USBLC6-2SC6` (`SOT-23-6`, shared MPN w/ Terminal) | Separate `VBUS` pin per port (`VBUS_USBC`, `VBUS_POGO`) upstream of `TPS2116` — zero cross-feed, IEC 61000-4-2 ±15 kV air |
| **3.3 V Regulation** | `TI TPS7A2033PDBVR` (`SOT-23-5`, shared MPN w/ Terminal) | `300 mA` ultra-low-noise LDO; Pad 3.3 V load `≤ 40 mA` (`68 mW`, `+14.4 °C` rise); `EN` tied directly to `5V_SYS` |
| **MCU & QSPI Flash** | `Raspberry Pi RP2040` (`SC0914`, `QFN-56`) + `GigaDevice GD25Q16ETIGR` (`SOP-8`, 2 MB Active) | Active silicon (avoids EOL `W25Q16JV`); 2nd source `Winbond W25Q128JVSIQ`; `12.000 MHz` crystal (`ABM8G`) + `1 kΩ` `XOUT` damping |
| **Switches** | `3× Kailh CPG151101S11` 5-pin MX hot-swap sockets (`19.05 mm` pitch, `Y_keys = -22.5 mm`) | **Direct-pin (`DIRECT_PINS`)** to `GP2`/`GP3`/`GP4` — **zero `1N4148` matrix diodes required**, zero ghosting |
| **Addressable RGB Chain** | **`7× SK6812MINI-E`** (`3×` south-facing per-key on `BOTTOM` shining `+Z` + `4×` coplanar perimeter underglow on `TOP` shining `-Z`) via `TI SN74LV1T34DBVR` | Within `ADR-0006`'s `4–8` LED envelope; `4×` underglow eliminates dark corners on the `76.8 × 38.8 mm` Diffuser Rim; capped **`≤ 150 mA`** (`RGB_MATRIX_MAXIMUM_BRIGHTNESS = 90`). *Flagged BOM delta: `6 → 7` pcs (`+$0.07/unit`).* |
| **External Controls** | **Zero external buttons** (3 MX switches only) | Buttonless UF2 via QMK Bootmagic (hold Key 1 on plug-in) + Vial `QK_BOOT` + internal bench pads (`TP_BOOTSEL`, `TP_RUN`, `TP_GND`, `SWCLK`, `SWDIO`) |

---

## 1. Complete 2-Sheet Fusion Electronics (`.fsch`) Schematic Architecture

### 1.1 Global Net Naming & Power Rail Dictionary

Use these exact net names across Sheet 1 and Sheet 2 in Fusion Electronics so ERC, differential-pair classes, and firmware pin macros stay 1:1 synchronized:

| Net Name | Rail / Signal Type | Voltage / Impedance | Source → Destination |
|---|---|---|---|
| `GND` | Power Ground Plane | `0 V` | Common return (`J1`, `J2`, `U1 EP`, `U2–U8`, `SW1–SW3`, `LED1–LED7`) |
| `VBUS_USBC` | Raw USB-C 5V Input | `5.0 V` (`0 V` unplugged) | `J1` (`A4/A9/B4/B9`) → `U5.5` → `U3.3` (`VIN1`) & `U3.5` (`MODE`) & `R3` |
| `VBUS_POGO` | Raw Pogo Dock 5V Input | `5.0 V` (`0 V` undocked) | `J2.4` → `U6.5` → `U3.6` (`VIN2`) |
| `5V_SYS` | Muxed Main 5V Rail | `4.75–5.25 V` | `U3.2/7` (`VOUT`) → `U7.1/3` (`IN/EN`), `U8.5` (`VCC`), `LED1–LED7` (`VDD`) |
| `3V3_SYS` | Regulated 3.3V Logic Rail | `3.30 V ±1%` | `U7.5` (`OUT`) → `U1` (`IOVDD`/`VREG_VIN`/`USB_VDD`/`ADC_AVDD`), `U2.8`, `U4.10`, pull-ups |
| `1V1_DVDD` | RP2040 Internal Core Rail | `1.10 V` (internal LDO) | `U1.45` (`VREG_VOUT`) → `U1.23` & `U1.50` (`DVDD`) — **never short to `3V3_SYS`** |
| `USBC_DP` / `USBC_DM` | Diff Pair (`90 Ω ±10%`) | `USB 2.0 FS` | `J1` (`A6/B6`, `A7/B7`) → `U5` → `U4.3/4` (`2D+`/`2D-`) |
| `POGO_DP` / `POGO_DM` | Diff Pair (`90 Ω ±10%`) | `USB 2.0 FS` | `J2.3/2` → `U6` → `U4.1/2` (`1D+`/`1D-`) |
| `MCU_USB_DP` / `MCU_USB_DM` | Diff Pair (`90 Ω ±10%`) | `USB 2.0 FS` | `U4.8/7` (`D+`/`D-`) → `R7/R8` (`27.4 Ω`) → `U1.47/46` (`USB_DP`/`USB_DM`) |
| `USB_SRC_DET` | Mux Status / Handoff IRQ | `0 V` (Pogo) / `3.3 V` (USB-C) | `U3.8` (`ST`) + `R5` (`10 kΩ → 3V3_SYS`) → `U4.9` (`S`) & `R6` (`1 kΩ`) → `U1.41` (`GPIO29`) |
| `QSPI_SS_N`, `QSPI_SCLK`, `QSPI_SD[0..3]` | High-Speed QSPI Bus | `3.3 V` (`≤ 66 MHz`) | `U1.51–56` ↔ `U2.1–3,5–7` (`< 12 mm` matched traces) |
| `KEY1_L`, `KEY2_M`, `KEY3_R` | Direct-Pin MX Inputs | `3.3 V` int. pull-up, active-LOW | `SW1` → `U1.4` (`GP2`), `SW2` → `U1.5` (`GP3`), `SW3` → `U1.6` (`GP4`) |
| `RGB_DATA_3V3` | PIO RGB Output (3.3V) | `3.3 V` `800 kHz` NRZ | `U1.27` (`GP16`) + `R14` (`10 kΩ → GND`) → `U8.2` (`A`) |
| `RGB_DATA_5V` | Level-Shifted RGB Drive | `5.0 V` `800 kHz` NRZ | `U8.4` (`Y`) → `R15` (`220 Ω`) → `LED1.4` (`DIN`) → … → `LED7.2` (`NC`) |

---

### 1.2 Sheet 1 — Dual-Input Power & USB Handoff

#### Sheet 1 Functional Block Diagram

```mermaid
flowchart LR
    subgraph USBC_IN["Rear Standalone USB-C (X = -26.0, Z = 10.0 mm)"]
        J1["J1: GCT USB4105-GF-A<br/>16-Pin USB 2.0 Receptacle<br/>R1/R2: 2x 5.1k CC1/CC2"]
        U5["U5: ST USBLC6-2SC6<br/>Pin 5 = VBUS_USBC"]
        J1 --> U5
    end

    subgraph POGO_IN["Rear 4-Pin Magnetic Pogo Target (X = 0.0, Z = 14.8 mm*)"]
        J2["J2: Mill-Max 399 Target<br/>1:GND 2:D- 3:D+ 4:+5V"]
        U6["U6: ST USBLC6-2SC6<br/>Pin 5 = VBUS_POGO"]
        J2 --> U6
    end

    subgraph PMUX["Priority Power Mux (Zero Back-Feed)"]
        U3["U3: TI TPS2116DRLR (SOT-583)<br/>VIN1 = VBUS_USBC (Priority)<br/>VIN2 = VBUS_POGO (Fallback)<br/>MODE = VIN1<br/>PR1 = 330k / 100k (4.30V)"]
    end

    subgraph DMUX["USB 2.0 1:2 Data Mux"]
        U4["U4: TI TS3USB221ARSER (UQFN-10)<br/>VCC = 3V3_SYS | OE# = GND<br/>1D+/- = Pogo | 2D+/- = USB-C"]
    end

    subgraph REG["3.3V Ultra-Low-Noise LDO"]
        U7["U7: TI TPS7A2033PDBVR<br/>IN = 5V_SYS | EN = 5V_SYS<br/>OUT = 3V3_SYS (300 mA)"]
    end

    U5 -->|"VBUS_USBC<br/>(C1 10uF + C2 100nF)"| U3
    U6 -->|"VBUS_POGO<br/>(C3 10uF + C4 100nF)"| U3
    U5 -->|"USBC_DP / DM<br/>(2D+ / 2D-)"| U4
    U6 -->|"POGO_DP / DM<br/>(1D+ / 1D-)"| U4

    U3 -->|"5V_SYS<br/>(C5 22uF + C6 100nF)"| U7
    U3 -->|"5V_SYS -> Sheet 2<br/>(RGB + Level Shifter)"| S2_PWR["Sheet 2: 5V_SYS"]
    U7 -->|"3V3_SYS<br/>(C7 2.2uF + C8 100nF)"| S2_3V3["Sheet 2: 3V3_SYS"]

    U3 -->|"ST (Pin 8, OD)<br/>R5 10k -> 3V3_SYS"| ST_NODE(("USB_SRC_DET"))
    ST_NODE -->|"S (Pin 9)"| U4
    ST_NODE -->|"R6 1k -> GP29"| S2_IRQ["Sheet 2: RP2040 GP29"]
    U4 -->|"MCU_USB_DP / DM<br/>-> R7/R8 27.4R"| S2_USB["Sheet 2: RP2040 USB"]
```

#### Sheet 1 Pin-Level Netlist & Component Specification

1. **`J1` — Standalone Rear USB-C Receptacle (`GCT USB4105-GF-A`, 16-Pin USB 2.0 Top-Mount, `X = -26.0 mm, Z_center = 10.0 mm`):**
   - `A1, A12, B1, B12, S1–S4 (SHELL)` → `GND` (solid tie to Layer 2 GND plane via multiple perimeter vias).
   - `A4, A9, B4, B9` → `VBUS_USBC`.
   - `A5 (CC1)` → `R1` (`5.1 kΩ`, `0603`, `1%`) → `GND`.
   - `B5 (CC2)` → `R2` (`5.1 kΩ`, `0603`, `1%`) → `GND` *(strictly two independent resistors for USB-C E-marker cable compliance)*.
   - `A6 (Dp1)` shorted directly to `B6 (Dp2)` (`< 1.5 mm` stub) → `USBC_DP`.
   - `A7 (Dn1)` shorted directly to `B7 (Dn2)` (`< 1.5 mm` stub) → `USBC_DM`.
   - `A8 (SBU1)`, `B8 (SBU2)` → `NC`.

2. **`U5` — USB-C ESD Array (`ST USBLC6-2SC6`, `SOT-23-6`, flow-through `< 3 mm` from `J1`):**
   - `Pin 1 (I/O1)` & `Pin 6 (I/O1)` → `USBC_DP` (straight flow-through routing).
   - `Pin 2 (GND)` → `GND` (direct via to Layer 2 GND plane).
   - `Pin 3 (I/O2)` & `Pin 4 (I/O2)` → `USBC_DM` (straight flow-through routing).
   - `Pin 5 (VBUS)` → **`VBUS_USBC`** *(never `5V_SYS` — preserves strict RCB isolation)* + `C2` (`100 nF`, `0603`, `16 V` X7R) to `GND`.

3. **`J2` — Rear 4-Pin Magnetic Pogo Target Interface (`Mill-Max 399-10-104-10-008000` / Interposer Header, `2.54 mm` pitch, `X = 0.0 mm`):**
   - **Pinout Looking Into Pad Rear Face (matches Terminal Front `Mill-Max 829` Left → Right mirror):**
     - `Pin 1` → `GND` *(outer edge, thick ground pour; Pad `-X` side when viewing from Pad rear, mates with Terminal Pin 1 `GND` on Terminal `+X`? **WAIT — verify spatial mirror!**)*
     - **CRITICAL MIRROR PROOF (World Coordinate Frame, `ADR-0010`):**
       - Terminal Front Face looks toward **`-Y`** (`OwO Terminal` occupies `Y = 0..+58 mm`; Left = `-X`, Right = `+X` when looking at the desk setup from the user's seated position facing `+Y`).
       - Terminal Front `Mill-Max 829` Pinout along **`X`** (Left `-X` → Right `+X`, per `docs/research/owo-pad-architecture.md` §1.2):
         - `X = -3.81 mm` (**Pin 1**): `GND`
         - `X = -1.27 mm` (**Pin 2**): `D-`
         - `X = +1.27 mm` (**Pin 3**): `D+`
         - `X = +3.81 mm` (**Pin 4**): `+5V` (`VBUS_P4`)
       - Because **OwO Pad** (`Y = -40..0 mm`) sits directly in front of Terminal with its rear face (`Y = 0 mm`) touching Terminal's front face (`Y = 0 mm`), both share the **exact same world `X` axis** (`-X` Left, `+X` Right):
         - **`J2` Pad World `X = -3.81 mm`:** `GND`
         - **`J2` Pad World `X = -1.27 mm`:** `POGO_DM` (`D-`)
         - **`J2` Pad World `X = +1.27 mm`:** `POGO_DP` (`D+`)
         - **`J2` Pad World `X = +3.81 mm`:** `VBUS_POGO` (`+5V`)
       - **Important Silkscreen & Footprint Check:** Looking at the Pad's rear face from behind (`+Y` looking `-Y`), `X = +3.81 mm` (`+5V`) is on the viewer's LEFT and `X = -3.81 mm` (`GND`) is on the viewer's RIGHT! Always place `J2` on the Pad `.fbrd` using **world `X` coordinates** (`GND` at `X = -3.81 mm`, `+5V` at `X = +3.81 mm`) so Pin 1 mates 1:1 with Terminal Pin 1! *(See Trap #1 in §3 for the `Z = 8.40 mm → Z = 14.8 mm` vertical interposer geometry.)*

4. **`U6` — Pogo Dock ESD Array (`ST USBLC6-2SC6`, `SOT-23-6`, flow-through `< 3 mm` from `J2`):**
   - `Pin 1 (I/O1)` & `Pin 6 (I/O1)` → `POGO_DP`.
   - `Pin 2 (GND)` → `GND`.
   - `Pin 3 (I/O2)` & `Pin 4 (I/O2)` → `POGO_DM`.
   - `Pin 5 (VBUS)` → **`VBUS_POGO`** *(never `5V_SYS`)* + `C4` (`100 nF`, `0603`, `16 V` X7R) to `GND`.

5. **`U3` — Priority Power Multiplexer (`TI TPS2116DRLR`, `SOT-583`, 8-Pin, `2.5 A`, `40 mΩ`, True RCB):**

| Pin | Name | Connected Net | Design Rule & Passives |
|---:|---|---|---|
| **1** | `GND` | `GND` | Direct via to Layer 2 GND plane |
| **2** | `VOUT` | `5V_SYS` | Tie directly to Pin 7 on PCB; bypass with **`C5 = 22 µF`** (`0805` `10 V` X5R) + `C6 = 100 nF` (`0603` X7R) for switchover holdup |
| **3** | `VIN1` | `VBUS_USBC` | Priority input; bypass with **`C1 = 10 µF`** (`0603` `10 V` X5R, stays strictly `≤ 10 µF` USB 2.0 inrush spec) + `C2 = 100 nF` |
| **4** | `PR1` | `PR1_DIV` | Center of `R3 = 330 kΩ` (`1%`, `0603`, to `VBUS_USBC`) and `R4 = 100 kΩ` (`1%`, `0603`, to `GND`) + `C9 = 1 nF` (`0603` C0G/X7R to `GND`, `τ ≈ 77 µs` bounce filter) |
| **5** | `MODE` | `VBUS_USBC` | Tied directly to `VIN1` (`VBUS_USBC`) → locks Priority Mode with zero shutdown hazard |
| **6** | `VIN2` | `VBUS_POGO` | Fallback input; bypass with **`C3 = 10 µF`** (`0603` `10 V` X5R) + `C4 = 100 nF` |
| **7** | `VOUT` | `5V_SYS` | Internally shorted to Pin 2; copper pour bridge Pins 2 & 7 |
| **8** | `ST` | `USB_SRC_DET` | Open-drain status output; pulled up via **`R5 = 10 kΩ`** (`0603`) strictly to **`3V3_SYS`** (NEVER `5V_SYS`!) |

- **`PR1` Priority Threshold & Tolerance Calculation:**
  - `TPS2116` internal comparator reference: $V_{\text{REF}} = 1.00\text{ V}$ typ ($0.96\text{ V}$ min, $1.04\text{ V}$ max).
  - Divider ratio: $k = \frac{R_4}{R_3 + R_4} = \frac{100\text{ k}\Omega}{330\text{ k}\Omega + 100\text{ k}\Omega} = 0.23256$.
  - Nominal switchover threshold: $V_{\text{SW,typ}} = \frac{1.00\text{ V}}{0.23256} = \mathbf{4.30\text{ V}}$.
  - Worst-case threshold (combining $\pm 4\%$ $V_{\text{REF}}$ + $\pm 1\%$ resistors): **$4.05\text{ V} \le V_{\text{SW}} \le 4.56\text{ V}$** — cleanly below USB 2.0 minimum `VBUS` (`4.75 V`) and cleanly above `TPS7A2033` dropout (`3.45 V`).
  - Divider quiescent draw on `VBUS_USBC`: $5.0\text{ V} / 430\text{ k}\Omega = 11.6\ \mu\text{A}$ (negligible).
- **`VOUT` Holdup Calculation During Live Switchover:**
  - During `TPS2116` break-before-make switchover ($t_{\text{SW}} \approx 50\text{–}100\ \mu\text{s}$) at max `OwO Pad` load ($I_{\text{load}} = 190\text{ mA}$: `40 mA` MCU + `150 mA` RGB cap), with $C_5 = 22\ \mu\text{F}$ (`0805` `10 V` X5R, $\ge 15\ \mu\text{F}$ effective at `5 V` DC bias):
    $$\Delta V_{\text{droop}} = \frac{0.19\text{ A} \times 100\ \mu\text{s}}{15\ \mu\text{F}} \approx 1.27\text{ V} \implies V_{\text{OUT,min}} \approx 5.00 - 1.27 = \mathbf{3.73\text{ V}} > 3.45\text{ V}\ (\text{LDO dropout})$$
  - Result: **`3V3_SYS` stays 100% glitch-free** (`RP2040` never browns out during live USB-C plug/unplug while docked!).

6. **`U4` — USB 2.0 1:2 Data Multiplexer (`TI TS3USB221ARSER`, `UQFN-10`, `2.0 × 1.5 mm`, `1.1 GHz` BW, `R_ON ≈ 6 Ω`):**
   *(Gull-wing alternate for manual inspection/rework: `onsemi FSUSB42MUX`, `MSOP-10`, identical truth table — pin mapping differs, do not mix footprints.)*

| Pin | Name | Connected Net | Functional Role |
|---:|---|---|---|
| **1** | `1D+` | `POGO_DP` | Selected when `S = LOW` (`0 V` → Pogo Dock active) |
| **2** | `1D-` | `POGO_DM` | Selected when `S = LOW` (`0 V` → Pogo Dock active) |
| **3** | `2D+` | `USBC_DP` | Selected when `S = HIGH` (`3.3 V` → Rear USB-C active) |
| **4** | `2D-` | `USBC_DM` | Selected when `S = HIGH` (`3.3 V` → Rear USB-C active) |
| **5** | `GND` | `GND` | Direct via to Layer 2 GND plane |
| **6** | `OE#` | `GND` | Active-low output enable; tied to `GND` (`I_OFF` powered-off isolation guarantees Hi-Z when `3V3_SYS = 0 V`) |
| **7** | `D-` | `MCU_USB_DM` | Common USB `D-` → `R8` (`27.4 Ω`) → `RP2040` Pin 46 |
| **8** | `D+` | `MCU_USB_DP` | Common USB `D+` → `R7` (`27.4 Ω`) → `RP2040` Pin 47 |
| **9** | `S` | `USB_SRC_DET` | Driven directly by `TPS2116` `ST` (`10 kΩ` pull-up to `3V3_SYS`; `V_IH ≥ 1.3 V`) |
| **10** | `VCC` | `3V3_SYS` | Bypass with `C10 = 100 nF` (`0603` X7R) within `2 mm` of Pin 10 |

7. **`U7` — System 3.3 V LDO (`TI TPS7A2033PDBVR`, `SOT-23-5`, `300 mA`, Ultra-Low-Noise, Shared MPN w/ Terminal):**
   - `Pin 1 (IN)` → `5V_SYS` + `C11 = 1 µF` (`0603` `10 V` X5R) within `2 mm`.
   - `Pin 2 (GND)` → `GND`.
   - `Pin 3 (EN)` → **`5V_SYS`** *(CRITICAL: `TPS7A20` has an internal `500 kΩ` pull-down on `EN`; MUST tie to `IN`, never leave floating!)*.
   - `Pin 4 (NC)` → `NC`.
   - `Pin 5 (OUT)` → `3V3_SYS` + `C7 = 2.2 µF` (`0603` `10 V` X5R) + `C8 = 100 nF` (`0603` X7R).
   - Thermal check: Max 3.3 V load `≈ 40 mA` → $P_D = (5.0 - 3.3) \times 0.04 = 68\text{ mW}$ → $\Delta T = 0.068 \times 212\ ^\circ\text{C/W} = \mathbf{+14.4\ ^\circ\text{C}}$.

#### Zero Back-Feed Proof Across All 4 Plug/Dock Transitions

| # | Physical State / Transition | `VIN1` (USB-C) | `VIN2` (Pogo) | `MODE` / `PR1` | `TPS2116` `VOUT` | `ST` (`USB_SRC_DET`) | `TS3USB221A` Active Path | Exposed / Inactive Port Voltage & Back-Feed Proof |
|---:|---|---:|---:|---|---|---|---|---|
| **1** | **Docked Only** *(Snap onto Terminal; USB-C unplugged)* | `0.00 V` | `5.00 V` *(DRV5032 enables Port 4)* | `0 V` / `0 V` *(Auto-fallback)* | **`VIN2` (`~4.99 V`)** | **LOW (`0.0 V`)** | `1D+/1D-` (**Pogo** → RP2040); `2D±` Hi-Z | **Unplugged USB-C `VBUS` = `0.00 V`** (`TPS2116` RCB `< 2 µA`; `U5.5` isolated on `VBUS_USBC`; `U4` `2D±` Hi-Z `< 1 µA`). 100% USB-C Sink compliant. |
| **2** | **Standalone USB-C Only** *(Detached from Terminal)* | `5.00 V` | `0.00 V` | `5.0 V` / `1.16 V > 1.0 V` *(Priority)* | **`VIN1` (`~4.99 V`)** | **HIGH (`3.3 V`)** | `2D+/2D-` (**USB-C** → RP2040); `1D±` Hi-Z | **Exposed Rear Pogo `+5V` = `0.00 V`** (`TPS2116` RCB blocks `VOUT → VIN2`; `U6.5` isolated on `VBUS_POGO`; `U4` `1D±` Hi-Z). Paperclip/touch safe! |
| **3** | **Hot-Plug USB-C While Docked** *(Docked → Both Connected)* | `0 → 5.0 V` *(crosses `4.30 V`)* | `5.00 V` *(steady)* | `MODE ≥ 1.6 V`, `PR1 > 1.0 V` | **BBM `VIN2 → VIN1`** *(`C5 = 22 µF` holds `>3.7 V`)* | **Rising (`0 → 3.3 V`)** | `1D±` → **`2D±` (USB-C)**; Pogo `D±` Hi-Z | **Zero Terminal ↔ PC `VBUS` cross-feed** (TPS2116 break-before-make + RCB on `VIN2`). Terminal Hub Port 4 sees SE0 detach; RP2040 `GP29` rising edge runs **50 ms soft USB reconnect** on USB-C host. |
| **4** | **Hot-Unplug USB-C While Docked** *(Both → Docked Only)* | `5.0 → 0 V` *(drops `< 4.30 V`)* | `5.00 V` *(steady)* | `PR1 < 1.0 V` → `0 V` | **BBM `VIN1 → VIN2`** *(`C5 = 22 µF` holds `>3.7 V`)* | **Falling (`3.3 → 0 V`)** | `2D±` → **`1D±` (Pogo)**; USB-C `D±` Hi-Z | **Zero back-feed onto unplugging USB-C cable** (`TPS2116` RCB engages before `VIN2` closes). RP2040 `GP29` falling edge runs **50 ms soft USB reconnect** so Terminal Hub Port 4 cleanly re-enumerates Pad. *(Symmetric case: undocking while USB-C plugged keeps `VIN1`/`ST=HIGH` untouched with zero glitch.)* |

---

### 1.3 Sheet 2 — `RP2040` Core, Active QSPI Flash, Direct-Pin MX Hot-Swap, `7× SK6812MINI-E` RGB & Bench Recovery Pads

#### Sheet 2 Functional Block Diagram

```mermaid
flowchart TB
    subgraph CORE["U1: Raspberry Pi RP2040 (SC0914, QFN-56)"]
        MCU["RP2040 Dual Cortex-M0+ @ 133 MHz<br/>EP (Pin 57) = 3x3 Thermal Via GND<br/>TESTEN (19) = GND | VREG_VOUT (45) -> 1V1_DVDD (23,50)"]
    end

    subgraph FLASH["U2: Active QSPI NOR Flash"]
        FL["GD25Q16ETIGR (SOP-8, 2 MB)<br/>QSPI_SD0..3, SCLK, SS_N<br/>R10 10k PU -> 3V3_SYS<br/>R11 1k -> TP_BOOTSEL"]
    end

    subgraph CLK["Y1: 12.000 MHz Clock"]
        XTAL["Abracon ABM8G (3.2x2.5 mm, 18pF)<br/>R9 1k XOUT damping<br/>C23/C24: 2x 27pF C0G"]
    end

    subgraph KEYS["3x Direct-Pin 5-Pin MX Hot-Swap (NO DIODES!)"]
        SW1["SW1 (Left, X=-19.05)<br/>Kailh CPG151101S11<br/>GP2 <-> GND"]
        SW2["SW2 (Mid, X=0.00)<br/>Kailh CPG151101S11<br/>GP3 <-> GND"]
        SW3["SW3 (Right, X=+19.05)<br/>Kailh CPG151101S11<br/>GP4 <-> GND"]
    end

    subgraph RGB["7x SK6812MINI-E Addressable RGB (<=150 mA SW Cap)"]
        U8["U8: TI SN74LV1T34DBVR<br/>VCC=5V_SYS | R14 10k PD on A<br/>R15 220R series on Y"]
        PK["LED1..LED3 (Per-Key)<br/>BOTTOM rev-mount -> shines +Z<br/>South-facing under SW1..SW3"]
        UG["LED4..LED7 (Underglow)<br/>TOP rev-mount -> shines -Z<br/>Coplanar Z=4.5-6.7mm Diffuser"]
        U8 --> PK --> UG
    end

    subgraph BENCH["Internal Bench Recovery & SWD Pads (Zero Ext. Buttons)"]
        TP["TP_BOOTSEL (via R11 1k)<br/>TP_RUN (R12 10k PU + C25 100nF)<br/>TP_SWCLK | TP_SWDIO | TP_GND"]
    end

    S1_USB["Sheet 1: MCU_USB_DP/DM"] -->|"R7/R8 27.4R"| MCU
    S1_DET["Sheet 1: USB_SRC_DET"] -->|"R6 1k -> GP29"| MCU
    MCU <-->|"QSPI (<12 mm)"| FL
    XTAL <-->|"XIN / XOUT"| MCU
    SW1 --> MCU
    SW2 --> MCU
    SW3 --> MCU
    MCU -->|"GP16 (PIO0)"| U8
    MCU <--> TP
```

#### Complete `RP2040` (`SC0914`, `QFN-56`) Pin Allocation Table

Every single pin of `U1` (`1–56` + `EP 57`) is explicitly assigned below for direct Fusion Electronics symbol wiring:

| Pin | RP2040 Name | OwO Pad Net | Direction / Type | Notes & Required Passives |
|---:|---|---|---|---|
| **1** | `IOVDD` | `3V3_SYS` | Power | `C12 = 100 nF` (`0603` X7R) within `2 mm` |
| **2** | `GPIO0` | `NC` | Unused | Leave unconnected (internal pull-down at reset) |
| **3** | `GPIO1` | `NC` | Unused | Leave unconnected |
| **4** | `GPIO2` | **`KEY1_L`** | Input (Int. Pull-Up) | Direct-pin `SW1` (Left MX switch, `X = -19.05 mm`) to `GND` |
| **5** | `GPIO3` | **`KEY2_M`** | Input (Int. Pull-Up) | Direct-pin `SW2` (Center MX switch, `X = 0.00 mm`) to `GND` |
| **6** | `GPIO4` | **`KEY3_R`** | Input (Int. Pull-Up) | Direct-pin `SW3` (Right MX switch, `X = +19.05 mm`) to `GND` |
| **7–9** | `GPIO5`–`GPIO7` | `NC` | Unused | Leave unconnected |
| **10** | `IOVDD` | `3V3_SYS` | Power | `C13 = 100 nF` (`0603` X7R) within `2 mm` |
| **11–18** | `GPIO8`–`GPIO15` | `NC` | Unused | Leave unconnected |
| **19** | `TESTEN` | **`GND`** | Control | **CRITICAL:** Tie solidly to `GND` (floating/high bricks boot) |
| **20** | `XIN` | `XTAL_IN` | Analog Clock | `Y1` (`12.000 MHz` `ABM8G`) Pin 1 + `C23 = 27 pF` (`0603` C0G) to `GND` |
| **21** | `XOUT` | `XTAL_OUT_MCU` | Analog Clock | **`R9 = 1.0 kΩ`** (`0603`) → `XTAL_OUT` → `Y1` Pin 3 + `C24 = 27 pF` C0G to `GND` |
| **22** | `IOVDD` | `3V3_SYS` | Power | `C14 = 100 nF` (`0603` X7R) within `2 mm` |
| **23** | `DVDD` | **`1V1_DVDD`** | Core Power (`1.1 V`) | `C18 = 100 nF` (`0603` X7R) within `2 mm` — from `VREG_VOUT` |
| **24** | `SWCLK` | `SWCLK` | Debug | Internal bench test pad `TP_SWCLK` (`Ø1.2 mm` ENIG pad) |
| **25** | `SWDIO` | `SWDIO` | Debug | Internal bench test pad `TP_SWDIO` (`Ø1.2 mm` ENIG pad) |
| **26** | `RUN` | `MCU_RUN_N` | Active-Low Reset | `R12 = 10 kΩ` pull-up to `3V3_SYS` + `C25 = 100 nF` to `GND` + `TP_RUN` |
| **27** | `GPIO16` | **`RGB_DATA_3V3`** | PIO Output (`800 kHz`) | `R14 = 10 kΩ` pull-down to `GND` → `U8.2` (`SN74LV1T34` `A`) |
| **28–32** | `GPIO17`–`GPIO21` | `NC` | Unused | Leave unconnected |
| **33** | `IOVDD` | `3V3_SYS` | Power | `C15 = 100 nF` (`0603` X7R) within `2 mm` |
| **34–40** | `GPIO22`–`GPIO28` | `NC` | Unused | Leave unconnected |
| **41** | `GPIO29_ADC3` | **`USB_SRC_DET_MCU`** | Input / Edge Sense | Via `R6 = 1.0 kΩ` from `USB_SRC_DET` (`TPS2116 ST`); `HIGH`=USB-C, `LOW`=Pogo |
| **42** | `IOVDD` | `3V3_SYS` | Power | `C16 = 100 nF` (`0603` X7R) within `2 mm` |
| **43** | `ADC_AVDD` | **`3V3_SYS`** | Analog Power | **MUST tie to `3V3_SYS`** (never float) + `C20 = 100 nF` |
| **44** | `VREG_VIN` | `3V3_SYS` | Int. LDO Input | **`C21 = 1.0 µF`** (`0603` `10 V` X5R) directly at Pin 44 |
| **45** | `VREG_VOUT` | **`1V1_DVDD`** | Int. LDO Out (`1.1 V`) | **`C22 = 1.0 µF`** (`0603` `10 V` X5R, low ESR) directly at Pin 45 → Pins 23, 50 |
| **46** | `USB_DM` | `RP_USB_DM` | USB FS Data− | **`R8 = 27.4 Ω`** (`0603`, `1%`) directly at Pin 46 → `MCU_USB_DM` (`U4.7`) |
| **47** | `USB_DP` | `RP_USB_DP` | USB FS Data+ | **`R7 = 27.4 Ω`** (`0603`, `1%`) directly at Pin 47 → `MCU_USB_DP` (`U4.8`) |
| **48** | `USB_VDD` | **`3V3_SYS`** | USB PHY Power | Dedicated `C17 = 100 nF` (`0603` X7R) directly at Pin 48 |
| **49** | `IOVDD` | `3V3_SYS` | Power | Share `C17` or dedicated `100 nF` + `C26 = 10 µF` (`0603`) `3V3_SYS` bulk |
| **50** | `DVDD` | **`1V1_DVDD`** | Core Power (`1.1 V`) | `C19 = 100 nF` (`0603` X7R) directly at Pin 50 |
| **51** | `QSPI_SD3` | `QSPI_SD3` | QSPI I/O 3 | → `U2.7` (`HOLD#/IO3`) |
| **52** | `QSPI_SCLK` | `QSPI_SCLK` | QSPI Clock | → `U2.6` (`SCLK`) |
| **53** | `QSPI_SD0` | `QSPI_SD0` | QSPI I/O 0 | → `U2.5` (`SI/IO0`) |
| **54** | `QSPI_SD2` | `QSPI_SD2` | QSPI I/O 2 | → `U2.3` (`WP#/IO2`) |
| **55** | `QSPI_SD1` | `QSPI_SD1` | QSPI I/O 1 | → `U2.2` (`SO/IO1`) |
| **56** | `QSPI_SS_N` | `QSPI_SS_N` | QSPI CS# / BOOTSEL | → `U2.1` (`CS#`) + **`R10 = 10 kΩ`** pull-up to `3V3_SYS` + **`R11 = 1.0 kΩ`** → `TP_BOOTSEL` |
| **57 (EP)** | `GND` | **`GND`** | **Sole MCU Ground** | **CRITICAL:** `3×3` array of `9×` `0.30 mm` drill / `0.60 mm` pad tented vias to Layer 2 GND |

#### Active QSPI Flash (`U2`: `GigaDevice GD25Q16ETIGR`, `SOP-8 150-mil`, 16 Mbit / 2 MB)

| Pin | Flash Name | Net | Note |
|---:|---|---|---|
| **1** | `CS#` | `QSPI_SS_N` | `R10 = 10 kΩ` pull-up to `3V3_SYS`; `R11 = 1.0 kΩ` series tap to `TP_BOOTSEL` |
| **2** | `SO (IO1)` | `QSPI_SD1` | Direct to `RP2040` Pin 55 |
| **3** | `WP# (IO2)` | `QSPI_SD2` | Direct to `RP2040` Pin 54 |
| **4** | `GND` | `GND` | Direct via to Layer 2 GND |
| **5** | `SI (IO0)` | `QSPI_SD0` | Direct to `RP2040` Pin 53 |
| **6** | `SCLK` | `QSPI_SCLK` | Direct to `RP2040` Pin 52 |
| **7** | `HOLD# (IO3)` | `QSPI_SD3` | Direct to `RP2040` Pin 51 |
| **8** | `VCC` | `3V3_SYS` | `C27 = 100 nF` (`0603` X7R) within `2 mm` of Pin 8 |

*(2nd-source drop-in footprint note: `Winbond W25Q128JVSIQ` uses `SOIC-8 208-mil` wide body whereas `GD25Q16ETIGR` is `SOP-8 150-mil` narrow body. Use a **dual-width elongated SOIC-8 land pattern** (`pad span 3.8 mm – 7.4 mm`) in Fusion Electronics so EITHER `150-mil` `GD25Q16ETIGR` OR `208-mil` `W25Q128JVSIQ` drops directly onto Rev A with zero PCB spin!)*

#### `12.000 MHz` Crystal Oscillator (`Y1`: `Abracon ABM8G-12.000MHZ-18-D2Y-T`, `SMD-3225`, 4-Pad)

- `Pin 1` (`XTAL1`) → `XTAL_IN` (`RP2040` Pin 20) + `C23 = 27 pF` (`0603` C0G/NP0, `5%`) to `GND`.
- `Pin 3` (`XTAL2`) → `XTAL_OUT` → `R9 = 1.0 kΩ` (`0603`) → `RP2040` Pin 21 (`XOUT`) + `C24 = 27 pF` (`0603` C0G/NP0, `5%`) to `GND`.
- `Pin 2, Pin 4` (`GND/LID`) → `GND`.
- Load cap verification: $C_L = 18\text{ pF}$, $C_{\text{stray}} \approx 4.5\text{ pF}$ → $C_{23} = C_{24} = 2(C_L - C_{\text{stray}}) = 2(18 - 4.5) = \mathbf{27\text{ pF}}$ C0G. *(If substituting a `12 pF` crystal such as `ABM8W-12.000MHZ-12-D1X-T`, change `C23`/`C24` to `15 pF` C0G.)*

#### `3×` Direct-Pin MX Hot-Swap Sockets (`SW1`–`SW3`: `Kailh CPG151101S11`, `BOTTOM` Mount)

- **Zero diodes needed:** Each socket bridges one dedicated `RP2040` GPIO directly to `GND` (internal RP2040 pull-ups enabled in QMK `DIRECT_PINS`).
- **Locked Mechanical Switch Coordinates (`ADR-0010`, `19.05 mm` standard 1U pitch, `Y_keys = -22.50 mm` from dock plane `Y = 0`):**
  - `SW1` (Left Key): `X = -19.05 mm`, `Y = -22.50 mm` → Pin 1 = `KEY1_L` (`GP2`), Pin 2 = `GND`.
  - `SW2` (Center Key): `X = 0.00 mm`, `Y = -22.50 mm` → Pin 1 = `KEY2_M` (`GP3`), Pin 2 = `GND`.
  - `SW3` (Right Key): `X = +19.05 mm`, `Y = -22.50 mm` → Pin 1 = `KEY3_R` (`GP4`), Pin 2 = `GND`.
- **Orientation:** **South-facing** MX footprint (LED cutout window on `-Y` / front side of switch center stem `Ø4.0 mm` hole) so Cherry/XDA/OEM keycaps have zero stem interference and `LED1–LED3` shine straight through the clear PC top of `TTC Silent Bluish White V2`.
- **5-Pin Support:** Include both `Ø1.70 mm` NPTH PCB-mount stabilizing pin holes alongside the `Ø4.00 mm` center stem hole and `2× Ø3.05 mm` Kailh socket boss holes.

#### Level Shifter (`U8`) & `7× SK6812MINI-E` Coplanar RGB Chain

- **`U8` (`TI SN74LV1T34DBVR`, `SOT-23-5`):**
  - `Pin 1 (NC)` → `NC`
  - `Pin 2 (A)` → `RGB_DATA_3V3` (`RP2040` `GP16`) + **`R14 = 10 kΩ`** (`0603`) pull-down to `GND` (eliminates white flash while `GP16` is Hi-Z during reset/UF2)
  - `Pin 3 (GND)` → `GND`
  - `Pin 4 (Y)` → **`R15 = 220 Ω`** (`0603`) series damping → `RGB_DATA_5V` (`LED1.4` `DIN`)
  - `Pin 5 (VCC)` → `5V_SYS` + `C28 = 100 nF` (`0603` X7R) within `2 mm`
- **`LED1`–`LED7` (`Opsco SK6812MINI-E`, Reverse-Mount `3.2 × 2.8 mm`, `Pin 1 = VDD [chamfer]`, `Pin 2 = DOUT`, `Pin 3 = GND`, `Pin 4 = DIN`):**
  - Each LED gets a dedicated **`100 nF` (`0603` X7R)** bypass cap (`C29–C35`) across `VDD` (`5V_SYS`) and `GND` within `2 mm` of Pin 1.
  - **CRITICAL EMISSION DIRECTION LOCK (TOP vs. BOTTOM Mount):**
    - `SK6812MINI-E` shines **through a `3.2 × 2.8 mm` PCB cutout toward the OPPOSITE face** of the board from its solder pads!
    - **`LED1`–`LED3` (Per-Key, Chain Indices `0, 1, 2`):** Soldered on **`BOTTOM`** → shine **UPWARD (`+Z`)** through south-facing MX switch cutouts (`X = -19.05 / 0.00 / +19.05 mm`, `Y = -27.55 mm` [5.05 mm south of switch center]).
    - **`LED4`–`LED7` (Coplanar Perimeter Underglow, Chain Indices `3, 4, 5, 6`):** Soldered on **`TOP`** → shine **DOWNWARD (`-Z`)** through perimeter PCB cutouts straight onto the top edge (`Z = 6.7 mm`) of the coplanar `Z = 4.5–6.7 mm` smoky polycarbonate **Diffuser Rim**!
    - **Locked Underglow Cutout Positions (4-Corner Balanced Perimeter Halo, clear of corner M2 standoffs at `X = ±33.0, Y = -33.2 / -13.0 mm`):**
      - `LED4` (Idx 3 — Front-Right Underglow): `X = +20.0 mm`, `Y = -34.2 mm` (near front Diffuser Rim edge)
      - `LED5` (Idx 4 — Front-Left Underglow): `X = -20.0 mm`, `Y = -34.2 mm` (near front Diffuser Rim edge)
      - `LED6` (Idx 5 — Left-Flank Underglow): `X = -32.8 mm`, `Y = -23.0 mm` (feeds `-X` coplanar light-bar continuation)
      - `LED7` (Idx 6 — Right-Flank Underglow): `X = +32.8 mm`, `Y = -23.0 mm` (feeds `+X` coplanar light-bar continuation; `Pin 2 DOUT` left `NC`)
    - *(Daisy-chain order `U8 → LED1 (Key L) → LED2 (Key M) → LED3 (Key R) → LED4 (UG Front-R) → LED5 (UG Front-L) → LED6 (UG Left) → LED7 (UG Right)` minimizes trace length and avoids crossing `90 Ω` USB pairs.)*

#### Internal Bench Recovery & SWD Pads (Zero External Buttons)

Place a clean 5-pad linear `2.0 mm` pitch ENIG test-pad row (`Ø1.2 mm` exposed gold pads, unpopulated) in the open rear bay on `BOTTOM` (accessible by removing the brass Weighted Base — zero holes in CNC shell):
- `TP1`: `TP_GND` (`GND`)
- `TP2`: `TP_BOOTSEL` (via `R11 = 1.0 kΩ` to `QSPI_SS_N` — tweezers-short `TP1`+`TP2` during power-up/reset for forced ROM UF2)
- `TP3`: `TP_RUN` (`MCU_RUN_N` — tweezers-tap to `TP1` for hardware reset)
- `TP4`: `TP_SWCLK` (`RP2040` Pin 24 — Picoprobe SWD bring-up)
- `TP5`: `TP_SWDIO` (`RP2040` Pin 25 — Picoprobe SWD bring-up)

---

### 1.4 Consolidated Schematic BOM (`RefDes`-Level for Fusion Electronics & PCBWay Turnkey)

| RefDes | Qty | Value / Description | Locked MPN (Tier-1 Active) | Package | Side | Sheet |
|---|---:|---|---|---|---|---|
| `U1` | 1 | Dual Cortex-M0+ MCU, 133 MHz | `Raspberry Pi RP2040` (`SC0914`) | `QFN-56` (`7×7 mm`) | `TOP` | 2 |
| `U2` | 1 | 16 Mbit (2 MB) QSPI NOR Flash | `GigaDevice GD25Q16ETIGR` *(2nd: `W25Q128JVSIQ`)* | `SOP-8` *(dual land)* | `TOP` | 2 |
| `U3` | 1 | 2.5 A Priority Power Mux w/ RCB | `TI TPS2116DRLR` | `SOT-583` (`8-pin`) | `TOP` | 1 |
| `U4` | 1 | 1.1 GHz USB 2.0 1:2 Data Mux | `TI TS3USB221ARSER` *(alt: `FSUSB42MUX`)* | `UQFN-10` | `TOP` | 1 |
| `U5, U6` | 2 | Dual-Line USB 2.0 ESD Protection | `ST USBLC6-2SC6` *(shared w/ Terminal)* | `SOT-23-6` | `TOP` | 1 |
| `U7` | 1 | 3.3 V 300 mA Ultra-Low-Noise LDO | `TI TPS7A2033PDBVR` *(shared w/ Terminal)* | `SOT-23-5` | `TOP` | 1 |
| `U8` | 1 | Single-Gate 3.3V→5V Level Shifter | `TI SN74LV1T34DBVR` *(shared w/ Terminal)* | `SOT-23-5` | `TOP` | 2 |
| `Y1` | 1 | `12.000 MHz` Crystal (`±20 ppm`, `18 pF`) | `Abracon ABM8G-12.000MHZ-18-D2Y-T` | `SMD-3225` | `TOP` | 2 |
| `J1` | 1 | 16-Pin USB 2.0 Type-C Receptacle | `GCT USB4105-GF-A` *(shared w/ Terminal)* | `SMD/TH` | `TOP` | 1 |
| `J2` | 1 | 4-Pin `2.54 mm` Pogo Target Interface | `Mill-Max 399-10-104-10-008000` *(or interposer, §3 Trap #1)* | `2.54 mm` 4-Pin | `TOP` | 1 |
| `SW1–SW3` | 3 | 5-Pin MX Hot-Swap Switch Sockets | `Kailh CPG151101S11` | `MX Hot-Swap SMD` | `BOTTOM` | 2 |
| `LED1–LED3` | 3 | Per-Key Reverse-Mount RGB LEDs (shines `+Z`) | `Opsco SK6812MINI-E` *(shared w/ Terminal)* | `3.2×2.8 mm` cutout | `BOTTOM` | 2 |
| `LED4–LED7` | 4 | Underglow Reverse-Mount RGB LEDs (shines `-Z`) | `Opsco SK6812MINI-E` *(shared w/ Terminal)* | `3.2×2.8 mm` cutout | `TOP` | 2 |
| `R1, R2` | 2 | `5.1 kΩ` `1%` (USB-C `CC1`/`CC2`) | Yageo `RC0603FR-075K1L` | `0603` | `TOP` | 1 |
| `R3` | 1 | `330 kΩ` `1%` (`TPS2116 PR1` top) | Yageo `RC0603FR-07330KL` | `0603` | `TOP` | 1 |
| `R4` | 1 | `100 kΩ` `1%` (`TPS2116 PR1` bottom) | Yageo `RC0603FR-07100KL` | `0603` | `TOP` | 1 |
| `R5, R10, R12, R14` | 4 | `10 kΩ` `1%` (`ST` PU, `CS#` PU, `RUN` PU, `RGB` PD) | Yageo `RC0603FR-0710KL` | `0603` | `TOP` | 1, 2 |
| `R6, R9, R11` | 3 | `1.0 kΩ` `1%` (`ST` series, `XOUT` damp, `BOOTSEL`) | Yageo `RC0603FR-071KL` | `0603` | `TOP` | 1, 2 |
| `R7, R8` | 2 | `27.4 Ω` `1%` (`RP2040` USB `DP`/`DM` series) | Yageo `RC0603FR-0727R4L` | `0603` | `TOP` | 2 |
| `R15` | 1 | `220 Ω` `1%` (`RGB_DATA_5V` series damping) | Yageo `RC0603FR-07220RL` | `0603` | `TOP` | 2 |
| `C1, C3, C26` | 3 | `10 µF` `10 V` `X5R` (`VIN1`, `VIN2`, `3V3_SYS` bulk) | Murata `GRM188R61A106ME69D` | `0603` | `TOP` | 1, 2 |
| `C5` | 1 | `22 µF` `10 V` `X5R` (`5V_SYS` switchover holdup) | Murata `GRM21BR61A226ME51L` | `0805` | `TOP` | 1 |
| `C7` | 1 | `2.2 µF` `10 V` `X5R` (`TPS7A2033` `OUT`) | Murata `GRM188R61A225KE34D` | `0603` | `TOP` | 1 |
| `C11, C21, C22` | 3 | `1.0 µF` `10 V` `X5R` (`LDO IN`, `VREG_VIN/VOUT`) | Murata `GRM188R61A105KA61D` | `0603` | `TOP` | 1, 2 |
| `C2,C4,C6,C8,C10,C12–C20,C25,C27–C35` | 24 | `100 nF` `16 V` `X7R` (IC & per-LED decoupling) | Murata `GRM188R71C104KA01D` | `0603` | `21 TOP / 3 BOT` | 1, 2 |
| `C9` | 1 | `1.0 nF` `50 V` `C0G/X7R` (`PR1` bounce filter) | Murata `GRM1885C1H102JA01D` | `0603` | `TOP` | 1 |
| `C23, C24` | 2 | `27 pF` `50 V` `C0G` (`12 MHz` crystal load caps) | Murata `GRM1885C1H270JA01D` | `0603` | `TOP` | 2 |
| `TP1–TP5` | 5 | `Ø1.2 mm` ENIG Bench Test Pads (unpopulated) | PCB Feature (`GND`, `BOOTSEL`, `RUN`, `SWCLK`, `SWDIO`) | Pad | `BOTTOM` | 2 |

*(Total unique electrical MPNs: **24**; 9 shared directly with `OwO Terminal S1`! Zero `1N4148` diodes, zero external switches.)*

---

### 1.5 PCB Stackup & Spatial Floorplan (`72.0 × 34.5 × 1.6 mm`, 4-Layer ENIG)

- **PCBWay 4-Layer `JLC04161H-7628` / Standard `1.6 mm` Impedance Stackup:**
  - **L1 (`TOP`):** Active silicon (`U1–U8`, `Y1`, `J1`, `J2`), `90 Ω` differential USB pairs (`~0.24 mm` W / `0.15 mm` S over `0.20 mm` prepreg to L2), QSPI bus, `4×` reverse-mount underglow LEDs (`LED4–LED7`, shining `-Z`).
  - **L2 (`IN1`):** **Unbroken solid `GND` reference plane** (zero splits under `USB`, `QSPI`, or `12 MHz` crystal!).
  - **L3 (`IN2`):** Split power pours (`5V_SYS` thick pour to LEDs + `3V3_SYS` island + local `GND` fill).
  - **L4 (`BOTTOM`):** `3× Kailh CPG151101S11` sockets (`1.85 mm` max height → `+1.25 mm` clear of `Z = 3.7 mm` milled brass Weighted Base cavity), `3×` south-facing per-key `SK6812MINI-E` (`LED1–LED3`, shining `+Z`) + `C29–C31`, `TP1–TP5` bench pads, and `KEY1–KEY3` traces.
- **Spatial Separation (`ADR-0010` Coordinates):**
  - **Rear Bay (`Y = -11.0..0.0 mm`, clear of `1.5 mm` FR-4 switch plate & Poron foam, `+9.6 mm` vertical headroom up to CNC top deck):** Houses `J1` (`X = -26.0 mm`), `U5`, `U3`, `U4`, `U7`, `J2` (`X = 0.0 mm`), `U6`, `U1` (`RP2040` centered around `X = +12 mm, Y = -6.5 mm` with Side 4 facing `-X` directly toward `U4`), `U2` (`GD25Q16E`), `Y1`, and `U8`.
  - **Key Well (`Y = -34.5..-11.0 mm`):** Clean keepout on `TOP` under the `3.5 mm` Poron foam (`Z = 8.50–11.80 mm`) — only switch holes, `LED1–LED3` cutouts, and `4×` perimeter underglow `LED4–LED7` (placed strictly outside the `64.0 × 20.0 mm` Poron footprint!).
  - **Mounting Holes:** `4×` `Ø2.2 mm` NPTH / `Ø4.2 mm` grounded pad rings at `X = ±33.0 mm`, `Y = -33.2 mm / -13.0 mm` (matching `M2.0 × 6 mm` Torx CSK bosses in `ASSEMBLY.md`).

---

## 2. Vial-QMK & Zero-Install Web Configurator Architecture

### 2.1 `vial-qmk` Keyboard Definition (`firmware/owo-pad/` → `keyboards/owo/pad/`)

#### `rules.mk`
```makefile
MCU = RP2040
BOOTLOADER = rp2040

# Direct-pin matrix (3 switches directly to GND — zero 1N4148 diodes)
# Defined via DIRECT_PINS in config.h / keyboard.json

# Vial + VIA dynamic keymap, macros, combos, tap-dance & RGB over WebHID
VIA_ENABLE = yes
VIAL_ENABLE = yes
VIALRGB_ENABLE = yes
DYNAMIC_KEYMAP_ENABLE = yes
EEPROM_ENABLE = yes
BOOTMAGIC_ENABLE = yes

# Hardware PIO WS2812 / SK6812 driver (jitter-free, zero CPU bit-bang)
RGB_MATRIX_ENABLE = yes
RGB_MATRIX_DRIVER = ws2812
WS2812_DRIVER = vendor

# Optional media/system keys + N-key rollover
EXTRAKEY_ENABLE = yes
NKRO_ENABLE = yes
```

#### `config.h`
```c
#pragma once

/* --- Hardware Direct-Pin Mapping (Zero Matrix Diodes) --- */
#define MATRIX_ROWS 1
#define MATRIX_COLS 3
#define DIRECT_PINS { { GP2, GP3, GP4 } }
#define DEBOUNCE 5

/* --- Zero-External-Button Bootloader Entry (Hold Key 1 on Plug/Dock) --- */
#define BOOTMAGIC_ROW 0
#define BOOTMAGIC_COLUMN 0
#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET
#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET_TIMEOUT 250U

/* --- Active GigaDevice GD25Q16ETIGR QSPI Flash Boot2 ---
 * Validate default W25Q080 / GD25Q64CS boot2 on Rev A cold-boot stress test.
 * Uncomment fallback below if any cold-boot XIP instability appears across lots:
 */
// #define RP2040_FLASH_GD25Q64CS
// #define RP2040_FLASH_GENERIC_03H

/* --- Dual-Source USB Handoff Sense (TPS2116 ST -> GP29) --- */
#define OWO_USB_SRC_DET_PIN GP29
#define OWO_USB_HANDOFF_DEBOUNCE_MS 20
#define OWO_USB_HANDOFF_DISCONNECT_MS 50
#define OWO_USB_HANDOFF_COOLDOWN_MS 500

/* --- 7x SK6812MINI-E RGB Matrix (3 Per-Key + 4 Coplanar Underglow) --- */
#define WS2812_DI_PIN GP16
#define RGB_MATRIX_LED_COUNT 7
/* Hard <= 150 mA software current cap:
 * 7 LEDs * 60 mA full white = 420 mA -> 90/255 (35.3%) = 148.2 mA max <= 150 mA!
 */
#define RGB_MATRIX_MAXIMUM_BRIGHTNESS 90
#define RGB_MATRIX_DEFAULT_VAL 70
#define RGB_MATRIX_SLEEP /* Auto-off during USB suspend (< 2.5 mA spec) */
#define RGB_MATRIX_FRAMEBUFFER_EFFECTS
#define RGB_MATRIX_KEYPRESSES

/* Core curated VialRGB effects (matching OwO Terminal Ambient RGB modes) */
#define ENABLE_RGB_MATRIX_SOLID_COLOR
#define ENABLE_RGB_MATRIX_BREATHING
#define ENABLE_RGB_MATRIX_GRADIENT_LEFT_RIGHT
#define ENABLE_RGB_MATRIX_CYCLE_LEFT_RIGHT
#define ENABLE_RGB_MATRIX_SOLID_REACTIVE_SIMPLE
#define ENABLE_RGB_MATRIX_SOLID_REACTIVE_MULTIWIDE

/* --- Vial WebHID Security & Identity --- */
#define VIAL_KEYBOARD_UID {0x4F, 0x77, 0x4F, 0x50, 0x61, 0x64, 0x30, 0x31}
/* Hold Key 1 (Left) + Key 3 (Right) to unlock Vial security actions */
#define VIAL_UNLOCK_COMBO_ROWS { 0, 0 }
#define VIAL_UNLOCK_COMBO_COLS { 0, 2 }
#define DYNAMIC_KEYMAP_LAYER_COUNT 4
#define DYNAMIC_KEYMAP_MACRO_COUNT 16
```

#### `pad.c` — `7× SK6812MINI-E` Physical LED Map (`g_led_config`) & `50 ms` Soft USB Re-Enumeration Hook

```c
#include "quantum.h"
#include "hal.h"
#include "ch.h"

/* 7x SK6812MINI-E physical mapping:
 * Indices 0..2: Per-Key south-facing (LED_FLAG_KEYLIGHT)
 * Indices 3..6: Coplanar Z=4.5-6.7 mm Diffuser Rim (LED_FLAG_UNDERGLOW)
 */
led_config_t g_led_config = {
    {
        /* Matrix (1x3) -> Per-Key LED indices */
        { 0, 1, 2 }
    },
    {
        /* Physical (X: 0..224, Y: 0..64) normalized coordinates */
        {  56, 32 }, /* LED1 (Idx 0): Key 1 Left  (X = -19.05 mm) */
        { 112, 32 }, /* LED2 (Idx 1): Key 2 Mid   (X =   0.00 mm) */
        { 168, 32 }, /* LED3 (Idx 2): Key 3 Right (X = +19.05 mm) */
        { 174, 60 }, /* LED4 (Idx 3): Underglow Front-Right       */
        {  50, 60 }, /* LED5 (Idx 4): Underglow Front-Left        */
        {   4, 34 }, /* LED6 (Idx 5): Underglow Left Flank        */
        { 220, 34 }, /* LED7 (Idx 6): Underglow Right Flank       */
    },
    {
        LED_FLAG_KEYLIGHT,  LED_FLAG_KEYLIGHT,  LED_FLAG_KEYLIGHT,
        LED_FLAG_UNDERGLOW, LED_FLAG_UNDERGLOW, LED_FLAG_UNDERGLOW, LED_FLAG_UNDERGLOW
    }
};

/* --- Seamless Dual-Source Handoff (TPS2116 ST on GP29) ---
 * Hardware switches power (TPS2116) & D+/D- (TS3USB221A) in <100 us without
 * browning out RP2040. Firmware debounces ST edge (20 ms) and pulses the
 * internal USB D+ pull-up OFF for 50 ms so the newly active host (standalone
 * USB-C or Terminal Hub Port 4) cleanly re-enumerates OwO Pad.
 */
static bool     last_stable_src    = false;
static bool     pending_src        = false;
static bool     debounce_active    = false;
static uint32_t edge_detected_ms   = 0;
static uint32_t last_handoff_ms    = 0;

void keyboard_post_init_kb(void) {
    setPinInput(OWO_USB_SRC_DET_PIN); /* External 10k PU to 3V3_SYS on TPS2116 ST */
    last_stable_src = readPin(OWO_USB_SRC_DET_PIN);
    pending_src     = last_stable_src;
    keyboard_post_init_user();
}

void housekeeping_task_kb(void) {
    const uint32_t now = timer_read32();
    const bool current_src = readPin(OWO_USB_SRC_DET_PIN);

    if (current_src != pending_src) {
        pending_src      = current_src;
        debounce_active  = true;
        edge_detected_ms = now;
    }

    if (debounce_active &&
        timer_elapsed32(edge_detected_ms) >= OWO_USB_HANDOFF_DEBOUNCE_MS) {
        debounce_active = false;
        if (pending_src != last_stable_src &&
            timer_elapsed32(last_handoff_ms) >= OWO_USB_HANDOFF_COOLDOWN_MS) {
            last_stable_src = pending_src;
            last_handoff_ms = now;

            /* Soft USB disconnect -> 50 ms SE0 -> clean re-enumeration */
            usbDisconnectBus(&USBD1);
            wait_ms(OWO_USB_HANDOFF_DISCONNECT_MS);
            usbConnectBus(&USBD1);
        }
    }

    housekeeping_task_user();
}
```

#### `keymaps/vial/vial.json` (3-Key Vial WebHID Definition)
```json
{
  "name": "OwO Pad",
  "vendorId": "0x1209",
  "productId": "0x0002",
  "lighting": "vialrgb",
  "matrix": { "rows": 1, "cols": 3 },
  "layouts": {
    "keymap": [
      [ "0,0", "0,1", "0,2" ]
    ]
  }
}
```
*(Reserve official unique open-source `pid.codes` PIDs under `VID 0x1209` before production release — distinct PIDs for `OwO Terminal` CDC/JTAG vs. `OwO Pad` Vial HID.)*

---

### 2.2 Zero-Install GitHub Pages Web Configurator (`host/web/`) — Terminal + Pad Integration

`host/web/` ships as a single static HTTPS Single-Page Application on **GitHub Pages** (zero installer, zero driver, zero on-device web server):

```mermaid
flowchart LR
    WEB["GitHub Pages SPA (host/web/)<br/>Chromium WebSerial + WebHID"]
    WEB -->|"Tab 1: WebSerial API<br/>(Port 2 CDC / Port 3 CP2102N)"| TERM["OwO Terminal S1<br/>Avatars · Status Cards · RGB · esptool-js"]
    WEB -->|"Tab 2: Vial WebHID API<br/>(UsagePage 0xFF60 / Usage 0x61)"| PAD["OwO Pad (RP2040)<br/>3-Key Keymap · 4 Layers · Macros · VialRGB"]
    WEB -.->|"One-Click Coplanar RGB Sync<br/>(Matched HSV + Gradient)"| SYNC["Coplanar Z=4.5–6.7 mm Light Bar<br/>(Terminal + Pad Unified Glow)"]
    SYNC -.-> TERM
    SYNC -.-> PAD
```

- **Unified Browser Tab Strategy:**
  1. **Native `OwO Pad` Tab inside `host/web/`:** Uses the browser **WebHID API** (`navigator.hid.requestDevice({ filters: [{ usagePage: 0xFF60, usage: 0x61 }] })`) speaking standard 32-byte VIA/Vial raw HID reports for instant 3-key visual remapping, 4 layers, macros, key-press live monitor, VialRGB brightness/mode presets, and `Jump to UF2 Bootloader` — styled identically to the `OwO Terminal` tab.
  2. **One-Click Coplanar Light-Bar Sync:** Reads the active `OwO Terminal` **Ambient RGB** state (hue, saturation, brightness, mode — e.g., neon-teal → warm-amber) over WebSerial and pushes the synchronized VialRGB mode/HSV values to `OwO Pad` over WebHID so both halves' `Z = 4.5–6.7 mm` Diffuser Rims match identically in both docked and detached setups.
  3. **Power-User Full Vial Web Embed:** Self-host the static MIT/GPL-compatible `vial-kb/vial-web` bundle under `host/web/vial/` (accessible via an **"Advanced Vial Editor (Tap Dance / Combos)"** drawer/sub-route) so users never even leave the project's GitHub Pages domain — while remaining 100% compatible with upstream `https://vial.rocks` out of the box.

---

## 3. Electrical, Mechanical & Firmware Trap Audit

Every potential Rev A board-killer verified against primary datasheets and locked `ADR-0010` coordinates:

| ID | Severity | Trap / Failure Mode | Root Cause & Quantitative Proof | Locked Mitigation in This Blueprint |
|---|---|---|---|---|
| **T1** | **CRITICAL (CAD/PCB Sync)** | **`Mill-Max 399` Z-Height Mismatch (`Z = 14.8 mm` vs. PCB Top `Z = 8.40 mm`)** | Pad PCB top copper sits at `Z = 8.40 mm` (`ADR-0010`). Standard R/A `Mill-Max 399-10-104-10-008000` has centerline `~2.54 mm` above PCB → `Z = 10.94 mm` (**`3.86 mm` too low** for locked `Z = 14.8 mm` dock plane; `6.40 mm` total offset from PCB top!). | **Decision gate before `.fbrd` lock:** **(A — Recommended)** Use a tiny `14 × 9 mm` vertical ENIG pogo-target interposer PCB soldered perpendicularly into `J2` carrying `Mill-Max 399` vertical targets (or `30 µin` hard-gold pads) at exact `Z = 14.8 mm`; OR **(B)** Co-lower Terminal + Pad pogo centerline in MCAD to **`Z = 11.2 mm`** so both `Mill-Max 829` (`Z_PCB=8.9 → 11.44 mm`) and `Mill-Max 399` (`Z_PCB=8.4 → 10.94 mm`) mount directly through-hole with zero daughterboard. |
| **T2** | **CRITICAL** | **`SK6812MINI-E` Reverse-Mount Emission Direction (`+Z` vs. `-Z`)** | `SK6812MINI-E` emits **through its PCB cutout toward the opposite side** from its solder pads. Mounting underglow LEDs on `BOTTOM` shines upward into the opaque aluminum shell instead of downward into the `Z = 4.5–6.7 mm` Diffuser Rim! | **Lock dual-side emission:** `LED1–LED3` (per-key) soldered on **`BOTTOM`** → shine **`+Z`** into MX switches; `LED4–LED7` (underglow) soldered on **`TOP`** (outside Poron foam perimeter) → shine **`-Z`** straight into the `Z = 4.5–6.7 mm` Diffuser Rim. Preserves 1 single LED MPN across both units. |
| **T3** | **CRITICAL** | **`TPS2116` Accidental Shutdown (`MODE = LOW, PR1 = HIGH`) & Switchover Brownout** | Per TI `TPS2116` Table 7-1, `MODE ≤ 0.35 V` while `PR1` is HIGH forces `VOUT = Hi-Z` (shutdown). Also, `10 µF` alone on `VOUT` can droop into LDO dropout during `100 µs` switchover at `190 mA` load. | Tie `MODE` (Pin 5) strictly to `VIN1` (`VBUS_USBC`) and derive `PR1` strictly from `VIN1` via `330 kΩ / 100 kΩ` (`PR1 = 0 V` whenever `MODE = 0 V` → shutdown impossible). Populate **`C5 = 22 µF` (`0805` `10 V` X5R)** on `5V_SYS` (`V_min ≈ 3.73 V > 3.45 V`). Keep `VIN1`/`VIN2` caps `≤ 10 µF` (USB 2.0 inrush spec). |
| **T4** | **CRITICAL** | **`TPS2116 ST` Over-Voltage into `RP2040` & `TS3USB221A` `1D`/`2D` Polarity Swap** | `RP2040` GPIOs are **NOT 5V-tolerant** (`abs max IOVDD + 0.5 V`). Swapping `1D±` and `2D±` on `TS3USB221A` routes USB data to the *unplugged* port in both modes! | Pull `ST` (Pin 8) up via `R5 = 10 kΩ` strictly to **`3V3_SYS`** (NEVER `5V_SYS`), plus `R6 = 1 kΩ` to `GP29`. Lock `1D±` (Pins 1–2) = **Pogo** (`S = LOW`) and `2D±` (Pins 3–4) = **USB-C** (`S = HIGH`). |
| **T5** | **HIGH** | **`USBLC6-2SC6` Cross-Feed via Shared `VBUS` Pin** | Tying both `USBLC6-2SC6` Pin 5s to `5V_SYS` bypasses upstream VBUS ESD clamping and creates parasitic coupling across inputs. | Strictly separate `U5.5 = VBUS_USBC` and `U6.5 = VBUS_POGO` upstream of `TPS2116`. |
| **T6** | **HIGH** | **Pogo Mirror Reversal (`X = -3.81 mm` vs. `+3.81 mm`)** | Looking at Terminal front face (`-Y`) vs. Pad rear face (`+Y`) reverses left/right visually and easily swaps `+5V` and `GND` (dead short on first dock!). | Lock by **world `X` coordinate** on both PCBs: `X = -3.81 mm = GND`, `-1.27 mm = D-`, `+1.27 mm = D+`, `+3.81 mm = +5V`. Backed mechanically by opposite-pole keyed N52 magnets (`X = ±16.5 mm`, Pad `S`-Left / `N`-Right). |
| **T7** | **HIGH** | **`TPS7A2033PDBVR` Floating `EN` Pin** | `TPS7A20` has an internal `500 kΩ` pull-down on `EN` (Pin 3); leaving it floating leaves `3V3_SYS = 0 V` dead. | Tie `U7.3 (EN)` directly to `U7.1 (IN = 5V_SYS)`. |
| **T8** | **HIGH** | **Classic `RP2040` Bring-Up Killers (`TESTEN`, `EP`, `ADC_AVDD`, `XOUT`, `USB R_ON`)** | Floating `TESTEN` or `ADC_AVDD`, omitting `EP` GND vias (RP2040's **only** ground!), omitting `1 kΩ` `XOUT` damping, or mismatching USB impedance causes dead boards or flaky USB enumeration. | Tie `TESTEN(19) = GND`; `3×3` `0.30 mm` vias on `EP(57)`; tie `ADC_AVDD(43) = 3V3_SYS` + `100 nF`; `R9 = 1 kΩ` on `XOUT`; `R7/R8 = 27.4 Ω` (`1%`) close to Pins 46/47 *(note: `TS3USB221A` adds `~6 Ω` `R_ON` → total `~51 Ω`; if USB FS eye test shows slight rise-time rounding, `22 Ω` is the drop-in `0603` tuning swap)*. |
| **T9** | **MEDIUM** | **`GD25Q16ETIGR` QSPI `boot2` & `150-mil` vs `208-mil` Footprint** | GigaDevice `GD25Q16E` (active replacement for EOL `W25Q16JV`) can exhibit cold-boot sensitivity under Winbond `W25Q080` Quad-Enable timings; 2nd-source `W25Q128JVSIQ` is wider (`208-mil` vs `150-mil`). | Use dual-width elongated `SOP-8`/`SOIC-8` land pattern for `U2`; stress-test 50× cold-boots in Rev A bring-up with `#define RP2040_FLASH_GENERIC_03H` ready as 1-line safe fallback. |
| **T10** | **MEDIUM** | **BOM LED Count Delta (`6×` in `BOM.md`/`SPEC.md` vs. `7×` Here)** | `hardware/BOM.md` and `docs/SPEC.md` list `6× SK6812MINI-E` (`3` per-key + `3` underglow), whereas `4×` symmetrical perimeter underglow (`7×` total) eliminates the dark corner on the 4-sided `76.8 × 38.8 mm` Diffuser Rim (`ADR-0006` allows `4–8` LEDs). | Schematic locks **`7× SK6812MINI-E`** (`+$0.07/unit` → `$44.07` small-batch), capped at `RGB_MATRIX_MAXIMUM_BRIGHTNESS = 90` (`≤ 148.2 mA ≤ 150 mA`). Sync `hardware/BOM.md` & `docs/SPEC.md` in BOM reconciliation ticket. |
| **T11** | **MEDIUM** | **`USB4105` Shared CC Resistor & `SN74LV1T34` Boot Flash** | Sharing one `5.1 kΩ` across `CC1`/`CC2` fails E-marked USB-C cables; floating `SN74LV1T34` `A` during RP2040 reset blasts random white light on `LED1–LED7`. | Use two independent `5.1 kΩ` (`1%`) resistors (`R1`, `R2`); tie `R14 = 10 kΩ` pull-down on `RGB_DATA_3V3` + `R15 = 220 Ω` series damping on `RGB_DATA_5V`. |

---

## 4. Actionable Sub-Ticket Breakdown (Ready for Filing Under `#11`)

Execute in strict sequence once **Trap T1** (`Z = 14.8 mm` vertical interposer vs. co-lowering `Z_pogo` to `11.2 mm`) is signed off with Mechanical CAD:

1. **`PAD-1` — Fusion Electronics Schematic Capture (`hardware/owo-pad/owo-pad.fsch`):**
   - Create 2-sheet schematic (`Sheet 1: Power & USB Handoff`, `Sheet 2: RP2040 Core, Direct-Pin MX & 7× RGB`) matching §1.1–§1.4 verbatim, with dual-width `SOP-8/SOIC-8` flash symbol, `2× USBLC6-2SC6` split `VBUS` nets, and zero ERC errors/warnings.
2. **`PAD-2` — Fusion Electronics 4-Layer PCB Layout & DFM (`hardware/owo-pad/owo-pad.fbrd`):**
   - Route `72.0 × 34.5 × 1.6 mm` 4-layer ENIG PCB (`L2` solid GND, `90 Ω` USB diff pairs, `< 12 mm` QSPI, `3×3` RP2040 `EP` thermal vias, `LED1–LED3` `BOTTOM` south-facing + `LED4–LED7` `TOP` perimeter cutouts outside Poron zone, `J1` at `X = -26.0 mm`, `J2` world-`X` verified at `X = 0.0 mm`, `4× M2` holes). Generate PCBWay Gerbers, drill, BOM CSV, and CPL via `/pcbway-package`.
3. **`PAD-3` — `vial-qmk` Firmware Target & Bench Bring-Up (`firmware/owo-pad/`):**
   - Implement `keyboards/owo/pad/` (`DIRECT_PINS { { GP2, GP3, GP4 } }`, `WS2812_DRIVER = vendor`, `7`-LED `g_led_config` w/ `RGB_MATRIX_MAXIMUM_BRIGHTNESS = 90`, `BOOTMAGIC` Key 1 UF2, and `GP29` `50 ms` soft USB re-enumeration hook).
   - Bench verification gate on Rev A PCBA: (a) `0.00 V` exposed-pin back-feed test across all 4 transitions, (b) scope capture of `5V_SYS`/`3V3_SYS` during live USB-C hot-plug/unplug while docked (zero brownout), (c) `≤ 150 mA` full-white RGB current measurement, (d) 50× cold-boot test on `GD25Q16ETIGR` (`boot2` validation).
4. **`PAD-4` — GitHub Pages Vial WebHID Tab & Coplanar RGB Sync (`host/web/`):**
   - Add native Vial WebHID `OwO Pad` tab alongside `OwO Terminal` WebSerial tab (live 3-key tester, 4-layer keymap/macro editor, one-click coplanar `Z = 4.5–6.7 mm` RGB light-bar sync, and self-hosted `vial-web` advanced route).
5. **`PAD-5` — BOM & Spec Reconciliation (`hardware/BOM.md`, `docs/SPEC.md`):**
   - Sync `6× → 7× SK6812MINI-E` (`+$0.07/unit`), lock `J2` pogo target Z-interposer decision (`T1`), and record final `pid.codes` USB PIDs once assigned.
