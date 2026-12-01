# OwO Terminal S1-Audio (V3) — Component Manifest

- **ADR:** `ADR-0011 + ADR-0012` (`78.0 × 67.0 × 50.0 mm`)
- **Total Individual Named Objects:** `78` (`0` Fusion imports, `78` datasheet-exact procedural)

| # | RefDes | Blender Object Name | Verbose Name | BOM MPN | Value / Spec | Subsystem | Category | Source | Polygons |
|---:|---|---|---|---|---|---|---|---|---:|
| 1 | `MECH1` | `CNC_Aluminum_Top_Shell` | CNC 6061-T6 Aluminum Top Shell | `OWO-V3-SHL-6061` | 78.0x67.0x50.0 mm, 35 deg ramp, 6x ribs, rear hex grille | Enclosure | `enclosure` | `procedural` | 3226 |
| 2 | `DISP1` | `BOE_B024JMV_AMOLED_Cover_Glass` | Path B Optical AMOLED Cover Glass | `OWO-V3-GLASS-055` | 53.56x40.72x0.55 mm optical cover glass + 600x450 active face | Display | `display` | `procedural` | 27 |
| 3 | `DISP2` | `AMOLED_VHB_Perimeter_Gasket` | 3M 9495LE Perimeter VHB Display Gasket | `3M-9495LE` | 53.56x40.72x0.25 mm perimeter frame | Display | `display` | `procedural` | 12 |
| 4 | `DISP3` | `BOE_B024JMV_AMOLED_Panel_Module` | 2.41 in BOE RM690B0 Bare AMOLED Panel | `B024JMV-N50-6DP0` | 51.56x38.72x0.90 mm rigid QSPI AMOLED (2nd src AB-J240-A800R) | Display | `display` | `procedural` | 32 |
| 5 | `DISP4` | `AMOLED_Poron_Backing_Cushion` | Path B Poron Display Backing Cushion | `ROGERS-PORON-045` | 50.96x38.12x0.45 mm compressible Poron pad | Display | `display` | `procedural` | 30 |
| 6 | `DISP5` | `AMOLED_45Pin_FPC_Flex_Tail` | 45-Pin Static Copper Kapton FPC Tail | `B024JMV-FPC-45P` | 0.3 mm pitch 45-pin static display FPC ribbon | Display | `display` | `procedural` | 58 |
| 7 | `SPK1` | `Same_Sky_CES_693118_Rear_Speaker_Module` | Same Sky CES-693118 Rear-Firing Speaker | `CES-693118-34L200` | 69.6x31.0x17.9 mm 4 Ohm 3W 300 Hz factory-sealed box | Rear Audio | `rear_audio` | `procedural` | 80 |
| 8 | `GSK1` | `Speaker_Poron_EPDM_Perimeter_Gasket` | Rear Speaker Poron/EPDM Acoustic Gasket | `OWO-V3-SPK-GSK-10` | 1.0 mm closed-cell die-cut perimeter seal | Rear Audio | `rear_audio` | `procedural` | 36 |
| 9 | `W1` | `Speaker_JST_GH_Wire_Harness` | Speaker 2-Pin JST-GH Wire Harness | `GHR-02V-S` | 30 AWG twisted pair + 2-pin JST-GH mating plug | Rear Audio | `rear_audio` | `procedural` | 74 |
| 10 | `MAG1` | `Dock_N52_Magnet_Left` | Captive Dock N52 Magnet (Left, North) | `METRIC-N52-D8X3` | Dia 8.0x3.0 mm N52 disc at X=-16.50, Z=14.80 mm | Magnetic Dock | `dock_magnet` | `procedural` | 162 |
| 11 | `MAG2` | `Dock_N52_Magnet_Right` | Captive Dock N52 Magnet (Right, South) | `METRIC-N52-D8X3` | Dia 8.0x3.0 mm N52 disc at X=+16.50, Z=14.80 mm | Magnetic Dock | `dock_magnet` | `procedural` | 162 |
| 12 | `MECH2` | `Dock_1018_Steel_Bolted_L_Flange_Keeper` | 1018 Steel Bolted L-Flange Flux Keeper | `OWO-MAG-KEEPER-1018` | 46.0x8.75x1.00 mm Ni-plated 1018 steel w/ 5-pin pogo notch | Magnetic Dock | `dock_magnet` | `procedural` | 71 |
| 13 | `MECH3` | `Smoky_Polycarbonate_Diffuser_Rim` | Coplanar Smoky Polycarbonate Diffuser Rim | `OWO-V3-DIF-PC` | 76.8x65.8x2.20 mm coplanar Z=4.5-6.7 mm light bar | Plinth & RGB | `plinth` | `procedural` | 148 |
| 14 | `MECH4` | `CNC_Brass_Weighted_Base` | CNC C36000 Satin-Brass Weighted Base | `OWO-V3-BAS-C360` | 78.0x67.0 mm Z=1.0-4.5 skirt + internal ballast & RF/pogo pockets | Plinth & RGB | `plinth` | `procedural` | 396 |
| 15 | `MECH5` | `Recessed_Silicone_Desk_Foot_Pad` | Recessed Matte-Black Silicone Desk Pad | `OWO-V3-FOOT-SIL` | 70.0x59.0x1.45 mm 50A Shore silicone (1.0 mm desk gap) | Plinth & RGB | `plinth` | `procedural` | 74 |
| 16 | `SCR1` | `Base_Torx_Screw_Front_Left` | Base Torx CSK Screw (Front Left) | `ISO-14581-M2.5x8-A2` | M2.5x8 mm ISO 14581 Torx T8 SS | Fasteners | `fastener` | `procedural` | 78 |
| 17 | `SCR2` | `Base_Torx_Screw_Front_Right` | Base Torx CSK Screw (Front Right) | `ISO-14581-M2.5x8-A2` | M2.5x8 mm ISO 14581 Torx T8 SS | Fasteners | `fastener` | `procedural` | 78 |
| 18 | `SCR3` | `Base_Torx_Screw_Rear_Left` | Base Torx CSK Screw (Rear Left) | `ISO-14581-M2.5x8-A2` | M2.5x8 mm ISO 14581 Torx T8 SS | Fasteners | `fastener` | `procedural` | 78 |
| 19 | `SCR4` | `Base_Torx_Screw_Rear_Right` | Base Torx CSK Screw (Rear Right) | `ISO-14581-M2.5x8-A2` | M2.5x8 mm ISO 14581 Torx T8 SS | Fasteners | `fastener` | `procedural` | 78 |
| 20 | `SCR5` | `Keeper_Torx_Screw_Left` | Magnet Keeper Torx Screw (Left) | `ISO-14580-M2x4-A2` | M2.0x4 mm ISO 14580 Torx T6 SS | Fasteners | `fastener` | `procedural` | 118 |
| 21 | `SCR6` | `Keeper_Torx_Screw_Right` | Magnet Keeper Torx Screw (Right) | `ISO-14580-M2x4-A2` | M2.0x4 mm ISO 14580 Torx T6 SS | Fasteners | `fastener` | `procedural` | 118 |
| 22 | `PCB1` | `Terminal_Motherboard_Four_Layer_PCB` | OwO Terminal V3 4-Layer ENIG Motherboard PCB | `OWO-V3-PCB-4L-ENIG` | 70.0x48.0x1.60 mm 4-Layer FR-4 ENIG 2U (Z=7.30-8.90 mm) | Motherboard PCB | `pcb_bare` | `procedural` | 306 |
| 23 | `U1` | `ESP32_S3_WROOM_1_N16R8_Module` | ESP32-S3-WROOM-1-N16R8 Main MCU Module | `ESP32-S3-WROOM-1-N16R8` | 16 MB Quad Flash, 8 MB Octal PSRAM, Wi-Fi/BLE, PCB Antenna | MCU | `active_ic` | `procedural` | 118 |
| 24 | `U2` | `USB2514BI_AEZG_Four_Port_USB_Hub` | Microchip 4-Port High-Speed USB 2.0 Hub | `USB2514B-AEZC (2nd src USB2514BI-AEZG)` | 4-Port HS USB 2.0 Hub QFN-36 | USB Hub & IO | `active_ic` | `procedural` | 92 |
| 25 | `U3` | `CP2102N_A02_GQFN24R_USB_UART_Bridge` | Silicon Labs USB-to-UART0 Auto-Reset Bridge | `CP2102N-A02-GQFN24R` | USB-UART Bridge QFN-24 (4x4 mm) | USB Hub & IO | `active_ic` | `procedural` | 86 |
| 26 | `U4` | `MAX98357AETE_Class_D_Audio_Amplifier` | Analog Devices I2S Class-D Audio Amplifier | `MAX98357AETE+T` | 3.2 W Filterless Class-D TQFN-16 (6 dB gain) | Rear Audio | `active_ic` | `procedural` | 80 |
| 27 | `U5` | `LM27762DSSR_Display_Dual_Supply_PMIC` | TI Bipolar AMOLED Charge-Pump PMIC | `LM27762DSSR` | ELVDD +3.60V / ELVSS -3.61V 12-WSON | Display Rails | `active_ic` | `procedural` | 92 |
| 28 | `U6` | `TPS562201DDCR_Buck_Converter` | TI 5V-to-3.3V 2A Synchronous Buck Regulator | `TPS562201DDCR` | 3.30V 2.0A Sync Buck SOT-23-6 | Power & ESD | `active_ic` | `procedural` | 92 |
| 29 | `U7` | `TPS2553DBVR_Port1_Power_Switch` | TI Port 1 Rear USB-C Current-Limit Switch | `TPS2553DBVR` | 506 mA Current-Limited 5V Switch SOT-23-6 | Power & ESD | `active_ic` | `procedural` | 74 |
| 30 | `U8` | `TPS2553DBVR_Port4_Pogo_Power_Switch` | TI Port 4 Magnetic Pogo Current-Limit Switch | `TPS2553DBVR` | 506 mA Current-Limited 5V Switch SOT-23-6 | Power & ESD | `active_ic` | `procedural` | 92 |
| 31 | `U9` | `TPS2553DBVR_Audio_SoftStart_Switch` | TI Audio Rail Soft-Start Load Switch | `TPS2553DBVR` | 500 mA Soft-Start 5V Switch SOT-23-6 | Rear Audio | `active_ic` | `procedural` | 92 |
| 32 | `U10` | `USBLC6_2SC6_Upstream_ESD` | ST Upstream Host USB-C ESD Protection Array | `USBLC6-2SC6` | Dual-Line USB 2.0 ESD SOT-23-6 | Power & ESD | `active_ic` | `procedural` | 104 |
| 33 | `U11` | `USBLC6_2SC6_Port1_ESD` | ST Port 1 Downstream USB-C ESD Array | `USBLC6-2SC6` | Dual-Line USB 2.0 ESD SOT-23-6 | Power & ESD | `active_ic` | `procedural` | 98 |
| 34 | `U12` | `USBLC6_2SC6_Pogo_ESD` | ST Port 4 Magnetic Pogo Dock ESD Array | `USBLC6-2SC6` | Dual-Line USB 2.0 ESD SOT-23-6 | Power & ESD | `active_ic` | `procedural` | 110 |
| 35 | `U13` | `TPS7A2033PDBVR_Display_3V3_LDO` | TI Ultra-Low-Noise Display 3.3V LDO | `TPS7A2033PDBVR` | 3.30V VCI/VDDIO Isolated LDO SOT-23-5 | Display Rails | `active_ic` | `procedural` | 104 |
| 36 | `U14` | `SN74LV1T34DBVR_RGB_Level_Shifter` | TI 3.3V-to-5V RGB Data Level Shifter | `SN74LV1T34DBVR` | Single-Gate 3.3V->5V Buffer SOT-23-5 | Ambient RGB | `active_ic` | `procedural` | 98 |
| 37 | `Q1` | `MMBT3904LT1G_AutoReset_EN` | onsemi Auto-Reset EN NPN Transistor | `MMBT3904LT1G` | NPN Transistor SOT-23-3 (CP2102N RTS->EN) | MCU | `active_ic` | `procedural` | 92 |
| 38 | `Q2` | `MMBT3904LT1G_AutoReset_GPIO0` | onsemi Auto-Reset GPIO0 NPN Transistor | `MMBT3904LT1G` | NPN Transistor SOT-23-3 (CP2102N DTR->IO0) | MCU | `active_ic` | `procedural` | 104 |
| 39 | `L1` | `TDK_SPM4020T_3R3M_Buck_Inductor` | TDK 3.3 uH Shielded Buck Power Inductor | `SPM4020T-3R3M-LR` | 3.3 uH 3.5-5.0 A Isat SMD 4.4x4.1x2.0 mm | Power & ESD | `power_inductor` | `procedural` | 62 |
| 40 | `Y1` | `Abracon_24MHz_USB_Hub_Crystal` | Abracon 24.000 MHz USB Hub Crystal | `ABM8-24.000MHZ-B2-T` | 24.000 MHz +/-20 ppm 18 pF SMD-3225 | USB Hub & IO | `timing_crystal` | `procedural` | 68 |
| 41 | `J1` | `GCT_USB4105_Upstream_USBC_Receptacle` | Host Upstream USB-C Receptacle | `USB4105-GF-A` | 16-Pin USB 2.0 Type-C (X=-14.0, Z=10.5 mm) | USB Hub & IO | `connector` | `procedural` | 204 |
| 42 | `J2` | `GCT_USB4105_Downstream_Port1_USBC_Receptacle` | Hub Port 1 Downstream USB-C Receptacle | `USB4105-GF-A` | 16-Pin USB 2.0 Type-C (X=+14.0, Z=10.5 mm) | USB Hub & IO | `connector` | `procedural` | 216 |
| 43 | `J3` | `Mill_Max_829_Spring_Pogo_Header` | Mill-Max 5-Pin Magnetic Dock Spring Pogo Header | `829-22-005-20-001101` | 5-Pin 2.54 mm R/A Spring Pogo (5V,D-,D+,GND,ID; Z=11.44 mm) | Magnetic Dock | `connector` | `procedural` | 454 |
| 44 | `J4` | `Hirose_FH35C_45Pin_Display_ZIF_Connector` | Hirose 45-Pin AMOLED FPC ZIF Connector | `FH35C-45S-0.3SHW(50)` | 45-Pos 0.3 mm Pitch Back-Flip ZIF (0.90 mm H) | Display | `connector` | `procedural` | 80 |
| 45 | `J5` | `JST_SM02B_GHS_Speaker_Header` | JST-GH 2-Pin Right-Angle Speaker Header | `SM02B-GHS-TB` | 2-Pin 1.25 mm Pitch R/A Header (4.25 mm mated H) | Rear Audio | `connector` | `procedural` | 104 |
| 46 | `LED1` | `SK6812MINI_E_Underglow_LED_01` | Ambient RGB Underglow LED 1 (Front-Left Cyan) | `SK6812MINI-E` | Reverse-Mount 3228 Addressable RGB LED | Ambient RGB | `rgb_led` | `procedural` | 134 |
| 47 | `LED2` | `SK6812MINI_E_Underglow_LED_02` | Ambient RGB Underglow LED 2 (Rear-Left Cyan) | `SK6812MINI-E` | Reverse-Mount 3228 Addressable RGB LED | Ambient RGB | `rgb_led` | `procedural` | 146 |
| 48 | `LED3` | `SK6812MINI_E_Underglow_LED_03` | Ambient RGB Underglow LED 3 (Back-Left Cyan) | `SK6812MINI-E` | Reverse-Mount 3228 Addressable RGB LED | Ambient RGB | `rgb_led` | `procedural` | 140 |
| 49 | `LED4` | `SK6812MINI_E_Underglow_LED_04` | Ambient RGB Underglow LED 4 (Front-Right Amber) | `SK6812MINI-E` | Reverse-Mount 3228 Addressable RGB LED | Ambient RGB | `rgb_led` | `procedural` | 134 |
| 50 | `LED5` | `SK6812MINI_E_Underglow_LED_05` | Ambient RGB Underglow LED 5 (Mid-Right Amber) | `SK6812MINI-E` | Reverse-Mount 3228 Addressable RGB LED | Ambient RGB | `rgb_led` | `procedural` | 146 |
| 51 | `LED6` | `SK6812MINI_E_Underglow_LED_06` | Ambient RGB Underglow LED 6 (Back-Right Amber) | `SK6812MINI-E` | Reverse-Mount 3228 Addressable RGB LED | Ambient RGB | `rgb_led` | `procedural` | 146 |
| 52 | `C1` | `Audio_Bulk_Capacitor_22uF_0805_01` | Audio Amp Bulk Capacitor 1 | `GRM21BR61A226ME44L` | 22 uF 10V X5R 0805 | Rear Audio | `passive_capacitor` | `procedural` | 114 |
| 53 | `C2` | `Audio_Bulk_Capacitor_22uF_0805_02` | Audio Amp Bulk Capacitor 2 | `GRM21BR61A226ME44L` | 22 uF 10V X5R 0805 | Rear Audio | `passive_capacitor` | `procedural` | 126 |
| 54 | `C3` | `Buck_Output_Bulk_Capacitor_22uF_0805_01` | 3.3V Buck Output Bulk Capacitor 1 | `GRM21BR61A226ME44L` | 22 uF 10V X5R 0805 | Power & ESD | `passive_capacitor` | `procedural` | 120 |
| 55 | `C4` | `Buck_Output_Bulk_Capacitor_22uF_0805_02` | 3.3V Buck Output Bulk Capacitor 2 | `GRM21BR61A226ME44L` | 22 uF 10V X5R 0805 | Power & ESD | `passive_capacitor` | `procedural` | 114 |
| 56 | `C5` | `Port1_Switch_Output_Capacitor_22uF_0805` | Port 1 USB-C VBUS Holdup Capacitor | `GRM21BR61A226ME44L` | 22 uF 10V X5R 0805 | Power & ESD | `passive_capacitor` | `procedural` | 126 |
| 57 | `C6` | `ESP32_Power_Decoupling_Capacitor_10uF_0603` | ESP32-S3 3.3V Bulk Decoupling Capacitor | `GRM188R61A106ME69D` | 10 uF 10V X5R 0603 | MCU | `passive_capacitor` | `procedural` | 126 |
| 58 | `C7` | `ESP32_HighFreq_Bypass_Capacitor_100nF_0603` | ESP32-S3 3.3V High-Freq Bypass Capacitor | `GRM188R71C104KA01D` | 100 nF 16V X7R 0603 | MCU | `passive_capacitor` | `procedural` | 108 |
| 59 | `C8` | `USB_Hub_Core_Bulk_Capacitor_4p7uF_0603` | USB2514B VDD33 Core Bulk Capacitor | `GRM188R61A475KE15D` | 4.7 uF 10V X5R 0603 | USB Hub & IO | `passive_capacitor` | `procedural` | 126 |
| 60 | `C9` | `USB_Hub_PLLFILT_Capacitor_1uF_0603` | USB2514B PLLFILT Low-ESR Capacitor | `GRM188R71A105KA61D` | 1.0 uF 10V X7R 0603 | USB Hub & IO | `passive_capacitor` | `procedural` | 126 |
| 61 | `C10` | `USB_Hub_CRFILT_Capacitor_1uF_0603` | USB2514B CRFILT Low-ESR Capacitor | `GRM188R71A105KA61D` | 1.0 uF 10V X7R 0603 | USB Hub & IO | `passive_capacitor` | `procedural` | 138 |
| 62 | `C11` | `CP2102N_Power_Decoupling_Capacitor_1uF_0603` | CP2102N 3.3V Decoupling Capacitor | `GRM188R71A105KA61D` | 1.0 uF 10V X7R 0603 | USB Hub & IO | `passive_capacitor` | `procedural` | 132 |
| 63 | `C12` | `LM27762_Flying_Capacitor_1uF_0603` | LM27762 Charge-Pump Flying Capacitor | `GRM188R71A105KA61D` | 1.0 uF 10V X7R 0603 | Display Rails | `passive_capacitor` | `procedural` | 144 |
| 64 | `C13` | `LM27762_ELVDD_Output_Capacitor_10uF_0603` | AMOLED ELVDD (+3.6V) Output Capacitor | `GRM188R61A106ME69D` | 10 uF 10V X5R 0603 | Display Rails | `passive_capacitor` | `procedural` | 138 |
| 65 | `C14` | `LM27762_ELVSS_Output_Capacitor_10uF_0603` | AMOLED ELVSS (-3.6V) Output Capacitor | `GRM188R61A106ME69D` | 10 uF 10V X5R 0603 | Display Rails | `passive_capacitor` | `procedural` | 132 |
| 66 | `C15` | `Buck_Input_Decoupling_Capacitor_4p7uF_0603` | TPS562201 VBUS Input Capacitor | `GRM188R61A475KE15D` | 4.7 uF 10V X5R 0603 | Power & ESD | `passive_capacitor` | `procedural` | 144 |
| 67 | `C16` | `Display_LDO_Output_Capacitor_10uF_0603` | Display 3.3V LDO Output Capacitor | `GRM188R61A106ME69D` | 10 uF 10V X5R 0603 | Display Rails | `passive_capacitor` | `procedural` | 144 |
| 68 | `C17` | `Audio_Amp_HighFreq_Bypass_Capacitor_100nF_0603` | MAX98357A High-Freq Bypass Capacitor | `GRM188R71C104KA01D` | 100 nF 16V X7R 0603 | Rear Audio | `passive_capacitor` | `procedural` | 126 |
| 69 | `C18` | `Port4_Switch_Output_Capacitor_10uF_0603` | Port 4 Pogo Dock VBUS Output Capacitor | `GRM188R61A106ME69D` | 10 uF 10V X5R 0603 | Power & ESD | `passive_capacitor` | `procedural` | 144 |
| 70 | `C19` | `RGB_Shifter_Decoupling_Capacitor_100nF_0603` | RGB Level Shifter Bypass Capacitor | `GRM188R71C104KA01D` | 100 nF 16V X7R 0603 | Ambient RGB | `passive_capacitor` | `procedural` | 144 |
| 71 | `R1` | `USB_Hub_RBIAS_Precision_Resistor_12k_0603` | USB2514B RBIAS Precision Resistor | `RC0603FR-0712KL` | 12.0 kOhm 1% 0603 | USB Hub & IO | `passive_resistor` | `procedural` | 126 |
| 72 | `R2` | `CP2102N_VBUS_Divider_Resistor_Top_0603` | CP2102N VBUS Divider Top Resistor | `RC0603FR-0733KL` | 33.0 kOhm 1% 0603 | USB Hub & IO | `passive_resistor` | `procedural` | 138 |
| 73 | `R3` | `CP2102N_VBUS_Divider_Resistor_Bottom_0603` | CP2102N VBUS Divider Bottom Resistor | `RC0603FR-0749K9L` | 49.9 kOhm 1% 0603 | USB Hub & IO | `passive_resistor` | `procedural` | 132 |
| 74 | `R4` | `POGO_DOCK_ID_Pullup_Resistor_10k_0603` | 5-Pin POGO_DOCK_ID Pull-Up Resistor | `RC0603FR-0710KL` | 10.0 kOhm 1% 0603 | Magnetic Dock | `passive_resistor` | `procedural` | 126 |
| 75 | `R5` | `Upstream_USBC_CC1_Resistor_5k1_0603` | Host USB-C CC1 Sink Rd Resistor | `RC0603FR-075K1L` | 5.1 kOhm 1% 0603 | USB Hub & IO | `passive_resistor` | `procedural` | 138 |
| 76 | `R6` | `Upstream_USBC_CC2_Resistor_5k1_0603` | Host USB-C CC2 Sink Rd Resistor | `RC0603FR-075K1L` | 5.1 kOhm 1% 0603 | USB Hub & IO | `passive_resistor` | `procedural` | 138 |
| 77 | `R7` | `Port1_USBC_CC1_Resistor_56k_0603` | Port 1 USB-C CC1 Source Rp Resistor | `RC0603FR-0756KL` | 56.0 kOhm 1% 0603 | USB Hub & IO | `passive_resistor` | `procedural` | 120 |
| 78 | `R8` | `Port1_USBC_CC2_Resistor_56k_0603` | Port 1 USB-C CC2 Source Rp Resistor | `RC0603FR-0756KL` | 56.0 kOhm 1% 0603 | USB Hub & IO | `passive_resistor` | `procedural` | 138 |
