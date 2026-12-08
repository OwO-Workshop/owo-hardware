# OwO Family Consolidated Passive BOM Specification (`AGENTS.md` ECAD Rule 7)

Single consolidated resistor, capacitor, and inductor feeder specification shared across BOTH **OwO Terminal `S1-Audio (V3)`** (`70.0 × 48.0 mm`) and **`2×1` OwO Pad** (`72.0 × 34.5 mm`).

## Consolidation Summary

- **Consolidated `0603` Resistors:** **14 unique SKUs** (`61` Terminal / `17` Pad; `6` shared across both boards; eliminated `330 Ω`, `22.1 kΩ`, `44.2 kΩ`, `47.5 kΩ`, and `196 kΩ` one-off reels; `300 kΩ` `RC0603FR-07300KL` used for Pad `TPS2116 PR1` `4.00 V` UVLO divider per `#102`).
- **Consolidated Capacitors:** **9 unique SKUs** (`53` Terminal / `38` Pad: `7× 0603` + `1× 0805` `22 µF 10V X5R` + `1× 3528-21` `150 µF 10V` polymer tantalum `C21`/`C46` per `#193`; `5` shared across both boards + exact `27 pF` Terminal `24 MHz` & `15 pF` Pad `12 MHz` crystal load caps per datasheet audit).
- **Consolidated Power Inductor:** **1 unique SKU** (`TDK Corporation` `SPM4020T-3R3M-LR`, `3.3 µH`, `Isat = 5.0 A typ`, `Itemp = 3.5 A typ`, 2nd-source `Bourns SRP4020TA-3R3M`).
- **Total Passive R/C/L Feeder Reels (Entire Hardware Family):** **24 unique SKUs** (`114` R+C Terminal + `55` R+C Pad + `1` inductor).

## 1. Consolidated `0603` Resistors (`14` Unique SKUs)

| Deviceset (`OwO-Custom-Parts.flbr`) | Value / Spec | Manufacturer & MPN | Supplier P/N | Term Qty | Pad Qty | Consolidation Rationale & Circuit Usage |
|---|---|---|---|---:|---:|---|
| `RESISTOR_0603_0R` | `0 Ω Jumper 1/10W 0603` | `Yageo` `RC0603JR-070RL` | `311-0.0GRCT-ND / C95177` | 4 | 2 | SHARED (#194): Terminal MAX98357A R_GAIN (R53, 6 dB) + EVT rail-isolation jumpers (R59 3V3, R60 DISP_3V3, R61 AUDIO_5V); Pad EVT rail-isolation jumpers (R16 3V3, R17 RGB_5V). |
| `RESISTOR_0603_27R4` | `27.4 Ω ±1% 1/10W 0603` | `Yageo` `RC0603FR-0727R4L` | `311-27.4HRCT-ND / C22926` | 0 | 2 | Pad: RP2040 USB_DP/USB_DM series termination (Raspberry Pi HDG mandatory). |
| `RESISTOR_0603_33R` | `33.0 Ω ±1% 1/10W 0603` | `Yageo` `RC0603FR-0733RL` | `311-33.0HRCT-ND / C108661` | 7 | 0 | Terminal: AMOLED RM690B0 QSPI CLK/CS/D0-D3/RST series damping within 5 mm of ESP32-S3. |
| `RESISTOR_0603_220R` | `220 Ω ±1% 1/10W 0603` | `Yageo` `RC0603FR-07220RL` | `311-220HRCT-ND / C107696` | 1 | 1 | SHARED: SN74LV1T34 -> first SK6812MINI-E DIN series damping on both boards. |
| `RESISTOR_0603_1K0` | `1.00 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-071KL` | `311-1.00KHRCT-ND / C22548` | 4 | 3 | SHARED: Terminal CP2102N UART0 TX/RX isolation (eliminates 330 Ω SKU); Pad RP2040 XOUT damping, BOOTSEL tap, USB_SRC_DET series. |
| `RESISTOR_0603_5K1` | `5.10 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-075K1L` | `311-5.10KHRCT-ND / C105580` | 2 | 2 | SHARED: Mandatory independent USB-C CC1/CC2 Rd sink pulldowns (Terminal Host J1 + Pad J1). |
| `RESISTOR_0603_10K` | `10.0 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-0710KL` | `311-10.0KHRCT-ND / C98220` | 22 | 5 | SHARED (ADR-0012): Terminal POGO_DOCK_ID 10k pull-up + Pad POGO_DOCK_ID 10k pull-down (0 new SKUs!), USB2514B OCS_N1-4 & RESET_N, TPS562201 R2, 2x MMBT3904 auto-reset, ESP32 EN/IO0, CP2102N RSTb, MAX98357A/Audio EN PD, Display enables/RESX/IM1, RGB PD, Pad RUN/CS#/ST PU. |
| `RESISTOR_0603_12K` | `12.0 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-0712KL` | `311-12.0KHRCT-ND / C114659` | 1 | 0 | Terminal: Mandatory USB2514B Pin 35 RBIAS ±1% precision transceiver bias resistor. |
| `RESISTOR_0603_33K` | `33.0 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-0733KL` | `311-33.0KHRCT-ND / C126359` | 3 | 0 | Terminal: TPS562201 R4 (3.302 V exact) + U5 Port-1 R19 & U14 Audio R49 TPS2553DBVR R_ILIM (716 mA min / 787 mA typ per #193). |
| `RESISTOR_0603_49K9` | `49.9 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-0749K9L` | `311-49.9KHRCT-ND / C114624` | 2 | 0 | Terminal: U6 Port-4 Pogo R23 TPS2553DBVR R_ILIM (475 mA min / 520 mA typ) + CP2102N VBUS divider top leg R30 (49.9 kΩ / 100 kΩ -> 3.34 V nom). |
| `RESISTOR_0603_56K` | `56.0 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-0756KL` | `311-56.0KHRCT-ND / C114630` | 2 | 0 | Terminal: Port 1 Rear Downstream USB-C CC1/CC2 Rp pull-ups to switched VBUS_P1 (Default 500 mA USB-C DFP spec). |
| `RESISTOR_0603_100K` | `100 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-07100KL` | `311-100KHRCT-ND / C14675` | 11 | 1 | SHARED: Terminal USB2514B CFG_SEL/NON_REM/VBUS_DET, TPS562201 EN, TPS2553 P1 EN PD, CP2102N VBUS divider bottom leg R31 (49.9 kΩ / 100 kΩ -> 3.34 V nom), LM27762 FB+/FB- bottom; Pad TPS2116 PR1 bottom. |
| `RESISTOR_0603_200K` | `200 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-07200KL` | `311-200KHRCT-ND / C105574` | 2 | 0 | Terminal: LM27762 FB+ (+3.60 V) + consolidated FB- (-3.66 V, eliminates one-off 196 kΩ SKU inside AMOLED spec). |
| `RESISTOR_0603_300K` | `300 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-07300KL` | `311-300KHRCT-ND / C114667` | 0 | 1 | Pad: TPS2116 PR1 top divider with 100 kΩ (4.00 V nom / 4.41 V max USB-C switchover < 4.50 V USB droop min per #102; omit C9 on PR1 — never place 100 nF on PR1). |
| `RESISTOR_0603_330K` | `330 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-07330KL` | `311-330KHRCT-ND / C114618` | 0 | 0 | Legacy library spare (superseded on Pad R3 by `RESISTOR_0603_300K` per #102). |

## 2. Consolidated Capacitors (`9` Unique SKUs)

| Deviceset (`OwO-Custom-Parts.flbr`) | Value / Spec | Manufacturer & MPN | Supplier P/N | Term Qty | Pad Qty | Consolidation Rationale & Circuit Usage |
|---|---|---|---|---:|---:|---|
| `CAPACITOR_0603_15PF` | `15 pF 50V C0G/NP0 ±5% 0603` | `Murata` `GRM1885C1H150JA01D` | `490-1407-1-ND / C71651` | 0 | 2 | Pad: Crystal load caps for RP2040 official Abracon ABM8-272-T3 (12 MHz, CL=10 pF, ESR<=50 Ω; C1=C2=2*10-5=15 pF per RP2040 p.211). |
| `CAPACITOR_0603_27PF` | `27 pF 50V C0G/NP0 ±5% 0603` | `Murata` `GRM1885C1H270JA01D` | `490-1413-1-ND / 81-GRM1885C1H270JA01D / C85976` | 2 | 0 | Terminal: Crystal load caps for USB2514B Abracon ABM8-24.000MHZ-B2-T (24 MHz, CL=18 pF; C1=C2=2*18-8.5≈27 pF per DS00001692E p.44 Fig 7-2). |
| `CAPACITOR_0603_100NF` | `100 nF 25V X7R ±10% 0603` | `Murata` `GRM188R71E104KA01D` | `490-1524-1-ND / 81-GRM188R71E104KA01D / C77050` | 32 | 25 | SHARED: Universal IC HF decoupling, 13x SK6812MINI-E, TPS562201 VBST, 5x USBLC6-2SC6, MAX98357A VDD, FPC rails. |
| `CAPACITOR_0603_1UF` | `1.0 µF 25V X7R ±10% 0603` | `Murata` `GRM188R71E105KA12D` | `490-5307-1-ND / C86020` | 4 | 6 | SHARED: Terminal USB2514B CRFILT/PLLFILT/RESET_N, ESP32 EN, CP2102N, LM27762 C_FLY, TPS7A2033 IN; Pad RP2040 VREG_VIN/VOUT, TPS7A2033 IN, Flash VCC. |
| `CAPACITOR_0603_2UF2` | `2.2 µF 16V X7R ±10% 0603` | `Murata` `GRM188Z71C225KE43D` | `490-GRM188Z71C225KE43DCT-ND / 81-GRM188Z71C225KE43D / C576485` | 1 | 1 | SHARED: Terminal LM27762 VIN & CP negative reservoir; Pad TPS7A2033 3.3V output. |
| `CAPACITOR_0603_4UF7` | `4.7 µF 10V X5R ±10% 0603` | `Murata` `GRM188R61A475KE15D` | `490-10477-1-ND / 81-GRM188R61A475KE15D / C71633` | 4 | 0 | Terminal: TPS562201 VIN (keeps unswitched 5V_VBUS strictly 9.2 uF <= 10 uF USB 2.0 spec) + USB2514B VDD33 bulk. |
| `CAPACITOR_0603_10UF` | `10 µF 10V X5R ±20% 0603` | `Murata` `GRM188R61A106ME69D` | `490-10475-1-ND / C90053` | 5 | 3 | SHARED: Terminal ESP32 3V3, VBUS_P4, OLED ELVDD/ELVSS/VDD3V3; Pad TPS2116 VIN1/VIN2 (<=10 uF inrush) & 3V3_SYS bulk. |
| `CAPACITOR_0805_22UF` | `22 µF 10V X5R ±20% 0805` | `Murata` `GRM21BR61A226ME51L` | `490-10511-1-ND / C77074` | 3 | 1 | SHARED (ADR-0011/#193): Terminal MAX98357A HF decoupling C47 + 2x TPS562201 3V3_SYS bulk; Pad 1x TPS2116 5V_SYS switchover holdup. |
| `CAPACITOR_TANTALUM_3528_150UF` | `150 µF 10V ±20% 70 mΩ Polymer Tantalum 3528-21` | `KEMET` `T520B157M010ATE070` | `399-T520B157M010ATE070CT-ND / 80-T520B157M010ATE070` | 2 | 0 | Terminal (#193): Port 1 VBUS bulk C21 (>= 120 µF USB 2.0 §7.2.4.1) + Audio 5V bulk C46 (0% DC-bias derating at 5 V; DigiKey/Mouser enforced). |

## 3. Power Inductor (`1` Unique SKU)

| Deviceset (`OwO-Custom-Parts.flbr`) | Spec | Manufacturer & MPN | Supplier P/N | Term Qty | Pad Qty | Notes |
|---|---|---|---|---:|---:|---|
| `TDK_SPM4020T_3R3M_POWER_INDUCTOR` | `TDK SPM4020T-3R3M-LR 3.3 µH Shielded Metal-Composite Power Inductor (Isat=5.0 A typ, Itemp=3.5 A typ, 4.4x4.1x2.0 mm; dual-source pads for Bourns SRP4020TA-3R3M 2.2 mm H).` | `TDK Corporation` `SPM4020T-3R3M-LR` | `445-174476-1-ND / 810-SPM4020T-3R3M-LR / C494329` | 1 | 0 | Unified dual-source pad (`1.65 mm` TDK gap / `5.20 mm` Bourns outer); 2nd-source `Bourns SRP4020TA-3R3M` (`2.2 mm` max H); keep `≥15 mm` from front N52 magnets. |

## 4. `ADR-0012` 5-Pin Resistive `POGO_DOCK_ID` & Datasheet Audit Deltas

- Switched Magnetic Pogo Dock from 4-pin + `TI DRV5032FADBZR` Hall sensor to **5-pin `Mill-Max 829-22-005-20-001101` / `399-10-105-10-008000`** (`5V`, `USB_D_MINUS`, `USB_D_PLUS`, `GND`, `POGO_DOCK_ID`). **Datasheet Audit Height Correction:** Actual plunger/target centerline is **`Z_pogo = 10.17 mm`** (`1.27 mm` above `Z = 8.90 mm` PCB top; `11.44 mm` is the top of the `2.54 mm` insulator body).
- **`TI DRV5032FADBZR` removed** from BOM and library (`-1` active silicon SKU); **`onsemi MMBT3904LT1G`** drops from **`3× → 2×`** (ESP32-S3 auto-reset pair only).
- `POGO_DOCK_ID` `10 kΩ / 10 kΩ` resistive ADC window detect reuses existing **`RESISTOR_0603_10K`** (`RC0603FR-0710KL`) — **`0` new passive SKUs** added.
- **Crystal Load Cap & RP2040 XOSC Fix:** Replaced erroneous shared `18 pF` load cap with **`27 pF`** (`GRM1885C1H270JA01D`) for Terminal `24 MHz` `ABM8-24.000MHZ-B2-T` (`CL = 18 pF`) and switched OwO Pad `12 MHz` crystal to official RP2040 **`Abracon ABM8-272-T3`** (`CL = 10 pF`, `ESR ≤ 50 Ω`) paired with **`15 pF`** (`GRM1885C1H150JA01D`) + `1.0 kΩ` `XOUT` damping.
- **OwO Pad Switch Baseline (`Cherry MX2A-G1NB`):** Locked transparent-housing `Cherry MX2A-G1NB` (5-pin PCB-mount RGB, seated in the `1.5 mm` FR-4 switch plate + 5-pin Kailh sockets w/ `2× Ø1.70 mm` guide holes) or `TTC Silent Bluish White V2`; `MX2A-G1NW` has an opaque black housing (`RGB: no`) that blocks south-facing per-key `SK6812MINI-E` light.
- **Downstream `#29` Guard (`TPS2116 PR1`):** Do **NOT** place `C9` (`100 nF`) on `TPS2116` `PR1` (keep `PR1` purely resistive `330 kΩ / 100 kΩ` per `owo-pad-architecture.md`).

## 5. USB 2.0 `≤ 10 µF` Unswitched VBUS Capacitance Lock (`Rule 1`)

- OwO Terminal unswitched `USB_HOST_5V_VBUS` sums strictly to **`9.2 µF` nominal** (`≤ 10.0 µF` USB 2.0 §7.2.4.1 max): `4.7 µF + 100 nF` (`TPS562201` VIN) + `2.2 µF + 100 nF` (`LM27762` VIN) + `1.0 µF` (`TPS7A2033` IN) + `3× 100 nF` (`TPS2553` Port 1, Port 4, Audio inputs) + `100 nF` (`USBLC6` host ESD) + `6× 100 nF` (`SK6812MINI-E` LEDs) + `100 nF` (`SN74LV1T34`) = `7.9 µF + 13× 0.1 µF = 9.2 µF`.
- All `22 µF 0805` audio (`2×` `MAX98357A`), `VBUS_P1` (`1×`), `3V3_SYS` (`2×`), and `VBUS_P4` (`10 µF`) bulk capacitors sit strictly downstream of `TPS2553DBVR` soft-start load switches or the `TPS562201DDCR` buck.
