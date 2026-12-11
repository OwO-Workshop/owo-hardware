# OwO Family Consolidated Passive BOM Specification (`AGENTS.md` ECAD Rule 7)

Single consolidated resistor, capacitor, and inductor feeder specification shared across BOTH **OwO Terminal `S1-Audio (V3)`** (`70.0 × 48.0 mm`) and **`2×1` OwO Pad** (`72.0 × 34.5 mm`).

## Consolidation Summary (`#303` Wave 1 Reel Cut)

- **Consolidated `0603` Resistors:** **11 unique SKUs** (`61` Terminal / `17` Pad; `8` shared across both boards; `#303` eliminated `33 Ω` [`R33–R39` → shared `27.4 Ω`], `300 kΩ` [Pad `R3/R4` → shared `100 kΩ / 33.0 kΩ`], and `49.9 kΩ` [Terminal `R30` → `33.0 kΩ`, `R23` → `56.0 kΩ`]; prior passes eliminated `330 Ω`, `22.1 kΩ`, `44.2 kΩ`, `47.5 kΩ`, and `196 kΩ`).
- **Consolidated Capacitors:** **8 unique SKUs** (`53` Terminal / `38` Pad: `6× 0603` + `1× 0805` `22 µF 10V X5R` + `1× 3528-21` `150 µF 6.3V` polymer tantalum `KEMET T520B157M006ATE070` on `C21`/`C46` per `#193`/`#303`; `#303` eliminated `2.2 µF 16V 0603` family-wide [Pad `C7` & Terminal `C34`/`C45` → shared `1.0 µF 25V X7R`], eliminated `10 µF` off OwO Pad [Pad `C1`/`C3` → `1.0 µF` fixing `> 10 µF` unswitched VBUS; Pad `C26` → shared `22 µF 0805`], and upgraded Terminal `C37` `LM27762 CCP` from `4.7 µF` → shared `10 µF` for `≥ 3.8 µF` effective under `-5 V` DC bias).
- **Consolidated Power Inductor:** **1 unique SKU** (`TDK Corporation` `SPM4020T-3R3M-LR`, `3.3 µH`, `Isat = 5.0 A typ`, `Itemp = 3.5 A typ`, 2nd-source `Bourns SRP4020TA-3R3M`).
- **Total Passive R/C/L Feeder Reels (Entire Hardware Family):** **20 unique SKUs** (`19` Terminal [`11R / 7C / 1L`] + `12` Pad [`8R / 4C / 0L`] = **`20` family SKUs**, down from `24` — **4 family reels eliminated, 5 board-level reel cuts**; `114` R+C Terminal + `55` R+C Pad + `1` inductor).

## 1. Consolidated `0603` Resistors (`11` Unique SKUs)

| Symbol (`OwO-Custom-Parts.kicad_sym`) | Value / Spec | Manufacturer & MPN | Canonical Supplier P/N | Term Qty | Pad Qty | Consolidation Rationale & Circuit Usage |
|---|---|---|---|---:|---:|---|
| `RESISTOR_0603_0R` | `0 Ω Jumper 1/10W 0603` | `Yageo` `RC0603JR-070RL` | `LCSC C95177` *(DK `311-0.0GRCT-ND`)* | 4 | 2 | SHARED (`#194`): Terminal MAX98357A R_GAIN (`R53`, 6 dB) + EVT rail-isolation jumpers (`R59` 3V3, `R60` DISP_3V3, `R61` AUDIO_5V); Pad EVT jumpers (`R16` 3V3, `R17` RGB_5V). |
| `RESISTOR_0603_27R4` | `27.4 Ω ±1% 1/10W 0603` | `Yageo` `RC0603FR-0727R4L` | `LCSC C22926` *(DK `311-27.4HRCT-ND`; alt UNI-ROYAL `0603WAF2749T5E`)* | 7 | 2 | SHARED (`#303`, eliminates `33 Ω` reel): Terminal AMOLED RM690B0 QSPI/RST series damping (`R33–R39`) + Pad RP2040 USB_DP/USB_DM series termination (`R7–R8`). |
| `RESISTOR_0603_220R` | `220 Ω ±1% 1/10W 0603` | `Yageo` `RC0603FR-07220RL` | `LCSC C107696` *(DK `311-220HRCT-ND`)* | 1 | 1 | SHARED: SN74LV1T34 → first SK6812MINI-E DIN series damping on both boards. |
| `RESISTOR_0603_1K0` | `1.00 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-071KL` | `LCSC C22548` *(DK `311-1.00KHRCT-ND`)* | 4 | 3 | SHARED: Terminal CP2102N UART0 TX/RX isolation; Pad RP2040 XOUT damping, BOOTSEL tap, USB_SRC_DET series. |
| `RESISTOR_0603_5K1` | `5.10 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-075K1L` | `LCSC C105580` *(DK `311-5.10KHRCT-ND`)* | 2 | 2 | SHARED: Mandatory independent USB-C CC1/CC2 Rd sink pulldowns (Terminal Host J1 + Pad J1). |
| `RESISTOR_0603_10K` | `10.0 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-0710KL` | `LCSC C98220` *(DK `311-10.0KHRCT-ND`)* | 22 | 5 | SHARED (`ADR-0012`): Terminal `POGO_DOCK_ID` 10k PU + Pad 10k PD, USB2514B OCS_N1-4 & RESET_N, TPS562201 R2, 2× MMBT3904 auto-reset, ESP32 EN/IO0, CP2102N RSTb, MAX98357A/Audio EN PD, Display enables/RESX/IM1, RGB PD, Pad RUN/CS#/ST PU. |
| `RESISTOR_0603_12K` | `12.0 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-0712KL` | `LCSC C114659` *(DK `311-12.0KHRCT-ND`)* | 1 | 0 | Terminal: Mandatory USB2514B Pin 35 RBIAS ±1% precision transceiver bias resistor. |
| `RESISTOR_0603_33K` | `33.0 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-0733KL` | `LCSC C126359` *(DK `311-33.0KHRCT-ND`)* | 4 | 1 | SHARED (`#303`, eliminates `49.9 kΩ` & `300 kΩ`): Terminal TPS562201 `R4` (`3.302 V`), Port-1 `R19` & Audio `R49` TPS2553 `R_ILIM` (`716 mA min`), CP2102N VBUS divider top `R30` (`33k/100k` → `3.76 V` nom); Pad TPS2116 PR1 bottom `R4` (`100k/33k` → `4.03 V` nom / `4.42 V` WC `< 4.50 V`). |
| `RESISTOR_0603_56K` | `56.0 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-0756KL` | `LCSC C114630` *(DK `311-56.0KHRCT-ND`)* | 3 | 0 | Terminal (`#303`): Port 1 Rear Downstream USB-C CC1/CC2 Rp pull-ups (`R20`/`R21`, 500 mA DFP) + U6 Port-4 Pogo TPS2553 `R_ILIM` (`R23`, `~463 mA typ`, eliminates `49.9 kΩ`). |
| `RESISTOR_0603_100K` | `100 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-07100KL` | `LCSC C14675` *(DK `311-100KHRCT-ND`)* | 11 | 1 | SHARED: Terminal USB2514B straps/VBUS_DET, TPS562201 EN, CP2102N VBUS divider bottom `R31`, LM27762 FB; Pad TPS2116 PR1 top `R3` (`100k/33k`, `#303`). |
| `RESISTOR_0603_200K` | `200 kΩ ±1% 1/10W 0603` | `Yageo` `RC0603FR-07200KL` | `LCSC C105574` *(DK `311-200KHRCT-ND`)* | 2 | 0 | Terminal: LM27762 FB+ (`+3.60 V`) + consolidated FB- (`-3.66 V`). |

## 2. Consolidated Capacitors (`8` Unique SKUs)

| Symbol (`OwO-Custom-Parts.kicad_sym`) | Value / Spec | Manufacturer & MPN | Canonical Supplier P/N | Term Qty | Pad Qty | Consolidation Rationale & Circuit Usage |
|---|---|---|---|---:|---:|---|
| `CAPACITOR_0603_15PF` | `15 pF 50V C0G/NP0 ±5% 0603` | `Murata` `GRM1885C1H150JA01D` | `LCSC C71651` *(DK `490-1407-1-ND`)* | 0 | 2 | Pad: Crystal load caps for RP2040 official Abracon `ABM8-272-T3` (`12 MHz`, `CL=10 pF`, `ESR<=50 Ω`). |
| `CAPACITOR_0603_27PF` | `27 pF 50V C0G/NP0 ±5% 0603` | `Murata` `GRM1885C1H270JA01D` | `LCSC C85976` *(DK `490-1413-1-ND`)* | 2 | 0 | Terminal: Crystal load caps for USB2514B Abracon `ABM8-24.000MHZ-B2-T` (`24 MHz`, `CL=18 pF`). |
| `CAPACITOR_0603_100NF` | `100 nF 25V X7R ±10% 0603` | `Murata` `GRM188R71E104KA01D` | `LCSC C77050` *(DK `490-1524-1-ND`)* | 31 | 25 | SHARED: Universal IC HF decoupling, 13× `SK6812MINI-E`, TPS562201 VBST, 5× `USBLC6-2SC6`, MAX98357A VDD, FPC rails. |
| `CAPACITOR_0603_1UF` | `1.0 µF 25V X7R ±10% 0603` | `Murata` `GRM188R71E105KA12D` | `LCSC C86020` *(DK `490-5307-1-ND`)* | 6 | 9 | SHARED (`#303`, eliminates `2.2 µF` reel & Pad `10 µF` reel): Terminal USB2514B RESET_N, ESP32 EN, LM27762 `C_FLY`/`VIN` (`C34`), TPS7A2033 IN (`C42`), Audio TPS2553 IN (`C45`); Pad `C1`/`C3` VBUS (`1.1 µF <= 10 µF` USB-IF), `C7` TPS7A2033 OUT, RP2040 VREG_VIN/VOUT, Flash VCC. |
| `CAPACITOR_0603_4UF7` | `4.7 µF 10V X5R ±10% 0603` | `Murata` `GRM188R61A475KE15D` | `LCSC C71633` *(DK `490-10477-1-ND`)* | 3 | 0 | Terminal: TPS562201 VIN (`C2`, keeps unswitched `USB_HOST_5V_VBUS` at `8.70 µF <= 10 µF`), USB2514B (`C13`), CP2102N (`C32`). |
| `CAPACITOR_0603_10UF` | `10 µF 10V X5R ±20% 0603` | `Murata` `GRM188R61A106ME69D` | `LCSC C90053` *(DK `490-10475-1-ND`)* | 6 | 0 | Terminal only (`#303`, eliminated off Pad): ESP32 3V3 (`C25`), `VBUS_P4` (`C29`), LM27762 `CCP` (`C37`, `>= 3.8 µF` eff at `-5 V`), OLED `ELVDD`/`ELVSS`/`VDD3V3` (`C38`/`C40`/`C43`). |
| `CAPACITOR_0805_22UF` | `22 µF 10V X5R ±20% 0805` | `Murata` `GRM21BR61A226ME51L` | `LCSC C77074` *(DK `490-10511-1-ND`)* | 3 | 2 | SHARED (`ADR-0011`/`#193`/`#303`): Terminal MAX98357A HF decoupling (`C47`) + 2× TPS562201 `3V3_SYS` bulk (`C5`/`C6`); Pad `TPS2116` `5V_SYS` holdup (`C5`) + `SYSTEM_3V3` bulk (`C26`). |
| `CAPACITOR_3528_150UF_POLYMER` | `150 µF 6.3V ±20% 70 mΩ Polymer Tantalum 3528-21` | `KEMET` `T520B157M006ATE070` | `DigiKey 399-4732-1-ND` *(Mouser `80-T520B157M006ATE070`; LCSC alt `T520B157M006ATE035` `C212682`)* | 2 | 0 | Terminal (`#193`/`#303`): Port 1 VBUS bulk `C21` (`>= 120 µF` USB 2.0 §7.2.4.1) + Audio 5V bulk `C46` (`0%` DC-bias derating at `5 V`). |

## 3. Power Inductor (`1` Unique SKU)

| Symbol (`OwO-Custom-Parts.kicad_sym`) | Spec | Manufacturer & MPN | Canonical Supplier P/N | Term Qty | Pad Qty | Notes |
|---|---|---|---|---:|---:|---|
| `TDK_SPM4020T_3R3M_POWER_INDUCTOR` | `TDK SPM4020T-3R3M-LR 3.3 µH Shielded Metal-Composite Power Inductor (Isat=5.0 A typ, Itemp=3.5 A typ, 4.4x4.1x2.0 mm)` | `TDK Corporation` `SPM4020T-3R3M-LR` | `LCSC C494329` *(DK `445-174476-1-ND` / Mouser `810-SPM4020T-3R3M-LR`)* | 1 | 0 | Unified dual-source pad (`1.65 mm` TDK gap / `5.20 mm` Bourns outer); 2nd-source `Bourns SRP4020TA-3R3M` (`2.2 mm` max H); keep `≥15 mm` from front N52 magnets. |

## 4. `ADR-0012` 5-Pin Resistive `POGO_DOCK_ID` & `#303` Audit Deltas

- Switched Magnetic Pogo Dock from 4-pin + `TI DRV5032FADBZR` Hall sensor to **5-pin `Mill-Max 829-22-005-20-001101` / `399-10-105-10-008000`** (`5V`, `GND`, `USB_D_MINUS`, `USB_D_PLUS`, `POGO_DOCK_ID`, `Z_pogo = 10.17 mm` contact centerline / `11.44 mm` insulator top).
- **`#303` Passive & Capacitance Fixes:**
  - Eliminated `2.2 µF 16V 0603` (`GRM188Z71C225KE43D`), `33 Ω` (`RC0603FR-0733RL`), `300 kΩ` (`RC0603FR-07300KL`), and `49.9 kΩ` (`RC0603FR-0749K9L`) family-wide (`-4` family reels), plus eliminated `10 µF` off OwO Pad (`-5` board-level reels).
  - Upgraded Terminal `C37` (`LM27762 CCP`) from `4.7 µF` → `10 µF` (`GRM188R61A106ME69D`) for `≥ 3.8 µF` effective capacitance under `-5 V` DC bias.
  - Fixed Pad unswitched VBUS `> 10 µF` violation by swapping `C1`/`C3` to `1.0 µF 25V X7R` (`1.10 µF` nominal per input rail `≤ 10.0 µF` USB-IF).
  - Replaced non-existent `T520B157M010ATE070` with stocked **`KEMET T520B157M006ATE070`** (`150 µF 6.3V` B-case, `70 mΩ`, `DigiKey 399-4732-1-ND`; LCSC 35 mΩ alt `T520B157M006ATE035` / `C212682`).
  - **Downstream Guard (`TPS2116 PR1`):** Do **NOT** place `C9` (`100 nF`) on `TPS2116` `PR1` (keep `PR1` purely resistive `100 kΩ / 33.0 kΩ` → `4.03 V` nom / `4.42 V` WC `< 4.50 V` USB droop min).

## 5. USB 2.0 `≤ 10 µF` Unswitched VBUS Capacitance Lock (`Rule 1`)

- **OwO Terminal** unswitched `USB_HOST_5V_VBUS` sums strictly to **`8.70 µF` nominal** (`9.57 µF` max at `+10%` `≤ 10.0 µF` USB 2.0 §7.2.4.1 max): `4.7 µF` (`C2` TPS562201 VIN) + `1.0 µF` (`C34` LM27762 VIN) + `1.0 µF` (`C42` TPS7A2033 IN) + `1.0 µF` (`C45` Audio TPS2553 IN) + `10× 100 nF` (`C1, C3, C20, C24, C50–C55`) = **`8.70 µF`**.
- **OwO Pad** unswitched `PAD_USBC_5V_VBUS` (`C1 = 1.0 µF` + `C2 = 100 nF`) and `PAD_POGO_5V_VBUS` (`C3 = 1.0 µF` + `C4 = 100 nF`) each sum strictly to **`1.10 µF` nominal** (`≤ 10.0 µF` USB-IF compliant).
- All `22 µF 0805` and `150 µF` polymer bulk capacitors sit strictly downstream of `TPS2553DBVR` / `TPS2116DRLR` soft-start switches or the `TPS562201DDCR` buck / `TPS7A2033PDBVR` LDO.

## 6. Retired Library Spares (Zero Active Board Usage after `#303`)

Retained in `OwO-Custom-Parts.kicad_sym` for backward reference with `0` active usage on either board:
- `RESISTOR_0603_33R` (superseded by shared `RESISTOR_0603_27R4` on Terminal `R33–R39`)
- `RESISTOR_0603_49K9` (superseded by shared `RESISTOR_0603_33K` on Terminal `R30` and `RESISTOR_0603_56K` on `R23`)
- `RESISTOR_0603_300K` (`RC0603FR-07300KL`) & `RESISTOR_0603_330K` (`RC0603FR-07330KL`) (superseded by shared `RESISTOR_0603_100K` / `RESISTOR_0603_33K` on Pad `R3`/`R4`)
- `CAPACITOR_0603_2UF2` (superseded by shared `CAPACITOR_0603_1UF` on Pad `C7` and Terminal `C34`/`C45`)
