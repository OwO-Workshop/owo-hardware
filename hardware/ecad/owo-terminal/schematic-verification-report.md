# OwO Terminal S1-Audio (V3) — Schematic Verification & BOM Report

- **Canonical Schematic:** [`OwO-Terminal-S1-Audio-V3.sch`](./OwO-Terminal-S1-Audio-V3.sch)
- **Fusion Cloud Target:** `OwO/OwO Terminal/OwO-Terminal-S1-Audio-V3`
- **Library Source:** `OwO-Custom-Parts` (`100%` project-dedicated custom library; `0` generic/community parts)
- **Governing Specs:** `ADR-0011` (`V3` Rear Audio & P0 Locks), `ADR-0012` (5-Pin Resistive `POGO_DOCK_ID`), `AGENTS.md` ECAD Rules 1–7, `firmware/components/owo_core/include/owo_pins.h`

## 1. Summary Metrics

- **Modular Sheets:** `4` (`POWER_USB_HUB_AND_DOCK_IO`, `ESP32_S3_MCU_AND_USB_UART_BRIDGE`, `AMOLED_DISPLAY_AND_POWER_RAILS`, `REAR_AUDIO_AND_AMBIENT_RGB`)
- **Placed Board Components (excl. schematic supply symbols):** `151`
- **Unique BOM SKUs:** `40` (`100%` from `OwO-Custom-Parts.lbr`)
- **Merged Electrical Nets:** `106` (`0` single-pin dangling nets)
- **Unswitched `USB_HOST_5V_VBUS` Capacitance:** **`9.20 µF` nominal** (`≤ 10.0 µF` USB 2.0 §7.2.4.1 PASS)

## 2. Unswitched `USB_HOST_5V_VBUS` Capacitance Audit (USB 2.0 §7.2.4.1)

| RefDes | Deviceset | Capacitance (µF) |
|---|---|---:|
| `C1` | `CAPACITOR_0603_100NF` | `0.10` |
| `C2` | `CAPACITOR_0603_4UF7` | `4.70` |
| `C3` | `CAPACITOR_0603_100NF` | `0.10` |
| `C20` | `CAPACITOR_0603_100NF` | `0.10` |
| `C24` | `CAPACITOR_0603_100NF` | `0.10` |
| `C34` | `CAPACITOR_0603_2UF2` | `2.20` |
| `C35` | `CAPACITOR_0603_100NF` | `0.10` |
| `C42` | `CAPACITOR_0603_1UF` | `1.00` |
| `C45` | `CAPACITOR_0603_100NF` | `0.10` |
| `C49` | `CAPACITOR_0603_100NF` | `0.10` |
| `C50` | `CAPACITOR_0603_100NF` | `0.10` |
| `C51` | `CAPACITOR_0603_100NF` | `0.10` |
| `C52` | `CAPACITOR_0603_100NF` | `0.10` |
| `C53` | `CAPACITOR_0603_100NF` | `0.10` |
| `C54` | `CAPACITOR_0603_100NF` | `0.10` |
| `C55` | `CAPACITOR_0603_100NF` | `0.10` |
| **TOTAL** | **`16` capacitors** | **`9.20 µF` (`≤ 10.00 µF` PASS)** |

## 3. ESP32-S3-WROOM-1-N16R8 GPIO Lock Table (`U1` vs `owo_pins.h` & `ADR-0012`)

| Symbol Pin | Assigned Net | Notes |
|---|---|---|
| `GPIO0_BOOT_MODE_STRAPPING` | `ESP32_BOOT_MODE_GPIO0` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO1_SPARE` | `POGO_DOCK_POWER_ENABLE` | ADR-0012 Port 4 TPS2553 EN (10k PD, high-Z at reset) |
| `GPIO4_AMBIENT_RGB_DATA` | `AMBIENT_RGB_DATA_3V3` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO5_POGO_DOCK_ID_ADC_SENSE` | `POGO_DOCK_ID_ADC` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO6_AUDIO_I2S_BCLK` | `AUDIO_I2S_BIT_CLOCK` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO7_AUDIO_I2S_LRCLK` | `AUDIO_I2S_WORD_SELECT_LRCLK` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO8_DISPLAY_RESET_N` | `DISPLAY_RESET_ACTIVE_LOW_N` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO9_DISPLAY_QSPI_DATA3` | `DISPLAY_QSPI_DATA3` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO10_DISPLAY_QSPI_CHIP_SELECT_N` | `DISPLAY_QSPI_CHIP_SELECT_N` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO11_DISPLAY_QSPI_DATA0` | `DISPLAY_QSPI_DATA0` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO12_DISPLAY_QSPI_CLOCK` | `DISPLAY_QSPI_CLOCK` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO13_DISPLAY_QSPI_DATA1` | `DISPLAY_QSPI_DATA1` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO14_DISPLAY_QSPI_DATA2` | `DISPLAY_QSPI_DATA2` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO15_AUDIO_I2S_DIN` | `AUDIO_I2S_SERIAL_DATA_IN` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO16_AUDIO_AMP_SD_MODE` | `AUDIO_AMPLIFIER_SD_MODE` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO17_DISPLAY_VDD_ENABLE` | `DISPLAY_VDD_POWER_ENABLE` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO18_DISPLAY_EL_ENABLE` | `DISPLAY_EL_BIPOLAR_ENABLE` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO19_NATIVE_USB_D_NEGATIVE` | `USB_PORT2_ESP32_NATIVE_D_NEGATIVE` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO20_NATIVE_USB_D_POSITIVE` | `USB_PORT2_ESP32_NATIVE_D_POSITIVE` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO21_DISPLAY_TEARING_EFFECT` | `DISPLAY_TEARING_EFFECT_VSYNC` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO38_AUDIO_POWER_ENABLE` | `AUDIO_POWER_ENABLE` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO43_UART0_TRANSMIT_TXD0` | `ESP32_UART0_TX_MCU` | Locked to owo_pins.h / OwO-Custom-Parts |
| `GPIO44_UART0_RECEIVE_RXD0` | `ESP32_UART0_RX_MCU` | Locked to owo_pins.h / OwO-Custom-Parts |
| `DO_NOT_CONNECT_OCTAL_PSRAM_IO35..37` | **`NC` (unconnected)** | Strictly unconnected Octal PSRAM lock |
| `GPIO3 / GPIO45 / GPIO46` | **`NC` (unconnected)** | Strapping pins kept floating |

## 4. `ADR-0012` 5-Pin Resistive `POGO_DOCK_ID` Safety Truth Table

| Physical State | Pin 5 Resistance to `GND` | `POGO_DOCK_ID_ADC` (`GPIO5`) | `POGO_DOCK_POWER_ENABLE` (`GPIO1`) | Front `5V` (`J3.1`) |
|---|---|---:|---|---|
| Reset / Bootloader | Any | Ignored | `LOW` (`R22 = 10 kΩ` PD) | **`0.00 V` OFF** |
| Undocked (Open) | `∞` | `3.30 V` (`> 2.8 V`) | `LOW` | **`0.00 V` OFF** |
| Short / Paperclip / Bezel | `~0 Ω` | `0.00 V` (`< 0.5 V`) | `LOW` (Rejected) | **`0.00 V` OFF** |
| Valid `OwO Pad` Docked | `10.0 kΩ` ±1% | `1.65 V` (`1.35–1.95 V`) | `HIGH` | **`+5.00 V` ON (`U6` `TPS2553`)** |

## 5. Consolidated Bill of Materials (`OwO-Custom-Parts`)

| Qty | Deviceset | Manufacturer | MPN | RefDes |
|---:|---|---|---|---|
| 1 | `ABRACON_ABM8_24MHZ_CRYSTAL` | `Abracon LLC` | `ABM8-24.000MHZ-B2-T` | `Y1` |
| 1 | `ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER` | `Analog Devices` | `MAX98357AETE+T` | `U13` |
| 3 | `BENCH_RECOVERY_TEST_PAD_DNP` | `PCB Feature` | `DNP_ENIG_TEST_PAD_1P6MM` | `TP1, TP2, TP3` |
| 32 | `CAPACITOR_0603_100NF` | `Murata` | `GRM188R71E104KA01D` | `C1, C14, C15, C16, C17, C18, C19, C20, C22, C23, C24, C26, C27, C28, C3, C30, C33, C35, C39, C4, C41, C44, C45, C48, C49, C50, C51, C52, C53, C54, C55, C7` |
| 5 | `CAPACITOR_0603_10UF` | `Murata` | `GRM188R61A106ME69D` | `C25, C29, C38, C40, C43` |
| 7 | `CAPACITOR_0603_1UF` | `Murata` | `GRM188R71E105KA12D` | `C10, C11, C12, C31, C32, C36, C42` |
| 2 | `CAPACITOR_0603_27PF` | `Murata` | `GRM1885C1H270JA01D` | `C8, C9` |
| 2 | `CAPACITOR_0603_2UF2` | `Murata` | `GRM188R71C225KE15D` | `C34, C37` |
| 2 | `CAPACITOR_0603_4UF7` | `Murata` | `GRM188R61A475KA73D` | `C13, C2` |
| 5 | `CAPACITOR_0805_22UF` | `Murata` | `GRM21BR61A226ME51L` | `C21, C46, C47, C5, C6` |
| 1 | `ESP32_S3_WROOM_1_N16R8_MCU` | `Espressif Systems` | `ESP32-S3-WROOM-1-N16R8` | `U1` |
| 2 | `GCT_USB4105_USB_C_RECEPTACLE` | `GCT (Global Connector Technology)` | `USB4105-GF-A` | `J1, J2` |
| 1 | `HIROSE_FH35C_45PIN_DISPLAY_ZIF` | `Hirose Electric` | `FH35C-45S-0.3SHW(50)` | `J4` |
| 1 | `JST_SM02B_GHS_TB_SPEAKER_HEADER` | `JST Sales America` | `SM02B-GHS-TB` | `J5` |
| 1 | `MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB` | `Microchip Technology` | `USB2514B-AEZC` | `U2` |
| 1 | `MILL_MAX_829_5PIN_SPRING_POGO_HEADER` | `Mill-Max Manufacturing Corp.` | `829-22-005-20-001101` | `J3` |
| 4 | `MOUNTING_HOLE_M2_5_NPTH` | `PCB Feature` | `NPTH_MOUNTING_HOLE_M2_5` | `H1, H2, H3, H4` |
| 2 | `ONSEMI_MMBT3904_NPN_TRANSISTOR` | `onsemi` | `MMBT3904LT1G` | `Q1, Q2` |
| 6 | `OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED` | `Opsco Optoelectronics` | `SK6812MINI-E` | `D1, D2, D3, D4, D5, D6` |
| 5 | `OPTICAL_FIDUCIAL_MARK_1MM` | `PCB Feature` | `OPTICAL_FIDUCIAL_1P0MM` | `FID1, FID2, FID3, FID4, FID5` |
| 1 | `RESISTOR_0603_0R` | `Yageo` | `RC0603JR-070RL` | `R53` |
| 10 | `RESISTOR_0603_100K` | `Yageo` | `RC0603FR-07100KL` | `R10, R11, R12, R13, R18, R3, R42, R44, R6, R7` |
| 21 | `RESISTOR_0603_10K` | `Yageo` | `RC0603FR-0710KL` | `R14, R15, R16, R17, R22, R24, R25, R26, R27, R32, R40, R45, R46, R47, R48, R5, R50, R51, R52, R54, R8` |
| 1 | `RESISTOR_0603_12K` | `Yageo` | `RC0603FR-0712KL` | `R9` |
| 2 | `RESISTOR_0603_1K0` | `Yageo` | `RC0603FR-071KL` | `R28, R29` |
| 2 | `RESISTOR_0603_200K` | `Yageo` | `RC0603FR-07200KL` | `R41, R43` |
| 1 | `RESISTOR_0603_220R` | `Yageo` | `RC0603FR-07220RL` | `R55` |
| 2 | `RESISTOR_0603_33K` | `Yageo` | `RC0603FR-0733KL` | `R30, R4` |
| 7 | `RESISTOR_0603_33R` | `Yageo` | `RC0603FR-0733RL` | `R33, R34, R35, R36, R37, R38, R39` |
| 4 | `RESISTOR_0603_49K9` | `Yageo` | `RC0603FR-0749K9L` | `R19, R23, R31, R49` |
| 2 | `RESISTOR_0603_56K` | `Yageo` | `RC0603FR-0756KL` | `R20, R21` |
| 2 | `RESISTOR_0603_5K1` | `Yageo` | `RC0603FR-075K1L` | `R1, R2` |
| 1 | `SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE` | `Silicon Labs` | `CP2102N-A02-GQFN24R` | `U3` |
| 3 | `ST_USBLC6_2SC6_USB2_ESD_PROTECTION` | `STMicroelectronics` | `USBLC6-2SC6` | `U10, U11, U12` |
| 1 | `TDK_SPM4020T_3R3M_POWER_INDUCTOR` | `TDK Corporation` | `SPM4020T-3R3M-LR` | `L1` |
| 1 | `TI_LM27762_BIPOLAR_AMOLED_PMIC` | `Texas Instruments` | `LM27762DSSR` | `U7` |
| 1 | `TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER` | `Texas Instruments` | `SN74LV1T34DBVR` | `U9` |
| 3 | `TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH` | `Texas Instruments` | `TPS2553DBVR` | `U14, U5, U6` |
| 1 | `TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR` | `Texas Instruments` | `TPS562201DDCR` | `U4` |
| 1 | `TI_TPS7A2033_LOW_NOISE_3V3_LDO` | `Texas Instruments` | `TPS7A2033PDBVR` | `U8` |

## 6. Live Autodesk Fusion Electronics Verification & Export Sign-Off

- **Fusion Cloud Design:** `OwO/OwO Terminal/OwO-Terminal-S1-Audio-V3` (`v2`, saved & closed cleanly; `0` modified documents).
  - Project (`.fprj`): `urn:adsk.wipprod:dm.lineage:6ZOki17sS4G1x0UMPV0klQ`
  - Schematic (`.fsch`): `urn:adsk.wipprod:dm.lineage:_MOJNbJuQUqPNZ58SNCXKw`
  - Linked Board (`.fbrd`): `urn:adsk.wipprod:dm.lineage:FMNuCUaITJyM1yGM40f3Zg`
  - Library Link (`OwO/Libraries/OwO-Custom-Parts`, `v1`): `urn:adsk.wipprod:fs.file:vf.BPbd_W_QQyeWmBQBh2PsoQ` (`100%` of `375` schematic instances — `151` board components + `224` supply symbols).
- **Live Fusion `run_erc`:** **`0` ERC errors** (`0` 200-series errors; `0` overlap/short/dangling/close-wire warnings). `99` expected benign `code 104` warnings (`POWER pin <verbose_name> connected to <rail>`), caused strictly by `AGENTS.md` ECAD Rule 5 verbose power pin names (e.g., `POWER_INPUT_5V_VIN` -> `USB_HOST_5V_VBUS`, `GROUND_A1_B12` -> `GND`). Unused `CP2102N` (`U3`) modem inputs (`CTS`, `DSR`, `DCD`, internally weakly pulled up per datasheet Table 4.1) carry explicit Fusion `unconnectMarks`.
- **Live Fusion `review_schematic`:** **`0` errors**, `5` intentional `unconnected_pin` warnings (`D6.DOUT` tail of RGB chain, `U1` 10 spare/strapping GPIOs, `U14.OVERCURRENT_FAULT_N`, `U2` `PRTPWR2/3/4` where Port 4 is `GPIO1`-gated per `ADR-0012`, `U3` 10 unused modem/GPIO pins), `2` info (`missing_jlc_code` — PCBWay Tier-1 Mouser/DigiKey BOM; `stray_wire` on Fusion's internal `NOT-CONNECTED-PINS` marker net).
- **1:1 Netlist & Board Parity:** Fusion-exported `.sch` and linked `.brd` match canonical `OwO-Terminal-S1-Audio-V3.sch` 100% (`151` board elements, `106` merged signals/nets).
- **Local Committed Fusion Outputs:**
  - [`OwO-Terminal-S1-Audio-V3.fsch`](./OwO-Terminal-S1-Audio-V3.fsch), [`OwO-Terminal-S1-Audio-V3.fbrd`](./OwO-Terminal-S1-Audio-V3.fbrd), [`OwO-Terminal-S1-Audio-V3.fprj`](./OwO-Terminal-S1-Audio-V3.fprj) — native Fusion v2 document archives pulled from Fusion's local synchronized cache (`DataFile.download` rejects native Fusion formats by API design).
  - [`OwO-Terminal-S1-Audio-V3.brd`](./OwO-Terminal-S1-Audio-V3.brd), [`OwO-Terminal-S1-Audio-V3.pdf`](./OwO-Terminal-S1-Audio-V3.pdf) (`4` landscape sheets), [`OwO-Terminal-S1-Audio-V3-bom.csv`](./OwO-Terminal-S1-Audio-V3-bom.csv) — exported via Fusion `exportManager` / live `adsk.electron`.
  - Note: `OwO/Libraries/OwO-Custom-Parts` native `.flbr` archive is confirmed present in Fusion's local cache (`33,257` bytes) for follow-up export outside `#23` scope.

## 7. Open Manufacturing Dry-Fit Gate & Logged Decisions

- **`Hirose FH35C-45S-0.3SHW(50)` (`J4`):** Physical Pin-1 orientation against bare `BOE B024JMV-N50-6DP0` / `American Bright AB-J240-A800R` AMOLED FPC remains gated by `#22` physical sample dry-fit prior to `#7` PCBWay Gerber freeze.
- **Logged `RULE-011` Call (`GPIO1`):** `ADR-0012` `POGO_DOCK_POWER_ENABLE` is assigned to clean non-strapping, non-PSRAM, non-JTAG `ESP32-S3` `GPIO1` (`GPIO1_SPARE`, high-Z at reset, `R22 = 10 kΩ` pull-down). Updating `firmware/components/owo_core/include/owo_pins.h` for `ADR-0012` is logged as a follow-up finding outside `#23`.
