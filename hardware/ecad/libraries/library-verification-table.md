# OwO-Custom-Parts Pinout & Footprint Verification Matrix (`ADR-0011` + `ADR-0012`)

- **Library File (Fusion Cloud):** `OwO/Libraries/OwO-Custom-Parts` (`OwO-Custom-Parts.flbr`)
- **Version-Controlled Canonical XML:** [`hardware/ecad/libraries/OwO-Custom-Parts.lbr`](./OwO-Custom-Parts.lbr)
- **Automated Integrity Suite:** [`hardware/ecad/libraries/test_library_integrity.py`](./test_library_integrity.py)
- **Policy:** 100% custom-authored and pin-for-pin verified against primary manufacturer datasheets (zero generic/community library parts).

## Critical Rev-A Datasheet Bugs Caught & Locked (Initial Authoring + 27-Subagent Audit)

1. **`ESP32-S3-WROOM-1-N16R8` (`esp32-s3-wroom-1.pdf` v1.8 Fig 10-1/11-1):** Shifted all 28 side pads `+0.45 mm` to `Y = +5.26..-11.25` (`7.49 + 16.51 + 1.50 = 25.50 mm` exact), moved `41/42/43` antenna restrict to `Y = [+6.75, +12.75]` (`1.04 mm` clear of Pad 1/40 `+5.71`), moved Pin-1 dot to `(-10.10, +5.95)`, labeled V3 audio GPIOs (`GPIO6/7/15/16/38`) per `owo_pins.h`.
2. **`Microchip USB2514B-AEZC` (`microchip-usb2514b.pdf` `DS00001692E` pp. 9, 11, 48–49):** Locked `Pin 30 = USBDM_UP` (`D−`), `Pin 31 = USBDP_UP` (`D+`), and moved perimeter pads inward to `±2.75 mm`, `0.28 × 0.90 mm` (`GD/GE = 4.60 mm` exact).
3. **`Silicon Labs CP2102N-A02-GQFN24R` (`silabs-cp2102n.pdf` Rev 1.5 pp. 29–30, 39–40):** Un-swapped `Pin 15 = SUSPENDb` (active-low) and `Pin 17 = SUSPEND` (active-high), updated land pattern to `0.30 × 0.85 mm` + `2.55 × 2.55 mm` EPAD w/ `2×2` `0.90 mm` `tCream` on `1.20 mm` pitch, removed bogus LCSC `C135541`.
4. **`Analog Devices MAX98357AETE+T` (`adi-max98357a.pdf` Outline `21-0136 T1633-4` pp. 35/37):** Shrunk EPAD `1.70 → 1.10 × 1.10 mm` with `4× 0.42 × 0.42 mm` `tCream` strictly inside `±0.55 mm` (`58.3%`, zero paste overhang).
5. **`TI TPS2553DBVR` (`ti-tps2553.pdf` `SLVS841G` p. 4 `DBV` SOT-23-6):** Locked `1=IN, 2=GND, 3=EN, 4=FAULT_N, 5=ILIM, 6=OUT` and `R_ILIM = 49.9 kΩ`.
6. **`TI TPS7A2033PDBVR` (`SBVS338H` p. 57 `DBV0005A`):** Moved `SOT23_5_0P95MM_PITCH` pads to `X = ±1.30 mm` (`2.60 mm` pitch, `1.10 × 0.60 mm`), widened courtyard to `±2.10 × ±1.70 mm`, cited primary `SBVS338H`.
7. **`Hirose FH35C-45S-0.3SHW(50)` (`hirose-fh35c.pdf` pp. 3–4, 12):** Locked `2.150 mm` inner copper gap (`+1.400` odd FRONT/FPC-entry, `-1.475` even REAR/actuator), `2.400 mm` outer-aligned inner paste gap, and hold-down tabs `46/47` `0.40 × 0.95 mm @ (±7.30, +1.125)` w/ `0.30 × 0.70 mm` outer-aligned paste. Flagged `PENDING_PHYSICAL_DRY_FIT_CONFIRMATION_ISSUE_#22`.
8. **`GCT USB4105-GF-A` (`gct-usb4105-gf-a.pdf` Rev B4 Sheet 1/2):** Locked 12 SMD pads @ `Y = +4.755`, rear `SHIELD_3/4` @ `Y = +4.18`, `2× Ø0.65 mm` NPTH @ `(±2.89, +3.68)`, vertical `rot="R90"` PTH shield pads (`1.00 × 2.00` front / `1.05 × 2.10` rear), zero degenerate milling wires, `PCB_EDGE` @ `Y = -2.60`, height `3.31 mm`, plus 4-layer `L3` pour pullback note (`≥0.50 mm` from slots).
9. **`Mill-Max 829-22-005-20-001101` & `399-10-105-10-008000` (`ADR-0012`):** Added `2× Ø1.50 mm` NPTH alignment holes @ `(±5.08, -3.76)` & `Ø0.90 mm` PTH on `829`, tightened `399` PTH to `Ø0.68 mm`, drew opposing `-Y` plunger (`-10.54 mm`) and `+Y` flat target (`+5.588 mm`) asymmetric bodies + Layer 21 orientation arrows for 1-to-1 `R0` mating, corrected actual plunger/target centerline height `Z_pogo = 10.17 mm` (`1.27 mm` above `Z = 8.90 mm` PCB top; `11.44 mm` is insulator top).
10. **`Opsco SK6812MINI-E` (`opsco-sk6812mini-e.pdf` Rev 02 p. 4):** Un-mirrored Layer 1 Top solder-side footprint to **CW** (`1=VDD TR, 2=DOUT BR, 3=GND BL chamfer, 4=DIN TL`), enlarged cutout to `3.60 × 3.20 mm (R0.40)` with exact `0.30 mm` copper-to-milling DRC clearance.
11. **`Abracon ABM8` Crystals & Load Caps:** Replaced erroneous `18 pF` load cap with `27 pF` (`24 MHz` Terminal) and switched Pad `12 MHz` to official RP2040 `ABM8-272-T3` (`10 pF CL`, `≤50 Ω ESR`, alt `ABM8-12.000MHZ-10-R50-D1X-T`) + `15 pF` caps; Pin-1 dot moved to `(-2.20, -1.65)`.
12. **`TDK SPM4020T-3R3M-LR` (`tdk-spm4020-lr.pdf` p. 3 + Bourns p. 1):** Unified dual-source pads `1.775 × 2.40 mm @ ±1.7125 mm` (`1.65 mm` TDK inner gap, `5.20 mm` Bourns outer span).
13. **`Kailh CPG151101S11` + `Cherry MX2A-G1NB` (`kailh-cpg151101s11.pdf` p. 1/9):** Moved SMD pads to **`layer="16"`** (Bottom copper) at exact `(-7.36, +2.54)` & `(+6.09, +5.08)` (`13.45 mm` pitch, `0.775 mm` hole clearance) with `Ø3.00 mm` boss holes + `bPlace`/`bNames` silkscreen so unmirrored `R0` placement has ZERO chirality flip; `#29` CPL must export `Layer=Bottom` with `(-0.635, +3.81 mm)` centroid offset.
14. **`GigaDevice GD25Q16ESIGR` (`gigadevice-gd25q16e.pdf` Rev 1.3):** Updated LCSC `C726386 → C2922792`, widened `SOP8_208MIL_WIDE_1P27MM_PITCH` courtyard to `±4.65 mm`.

## Active Silicon, Connectors, Hot-Swap Sockets, Crystals & Inductor (`25` Devices)

| Deviceset Name | Board(s) | Primary MPN | Package | Primary Datasheet | Verification Gate |
|---|---|---|---|---|---|
| `ESP32_S3_WROOM_1_N16R8_MCU` | OwO Terminal V3 | `ESP32-S3-WROOM-1-N16R8` | `ESP32_S3_WROOM_1_MODULE_41PIN` | `hardware/datasheets/esp32-s3-wroom-1.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB` | OwO Terminal V3 | `USB2514B-AEZC-TR` | `QFN36_6X6MM_0P50MM_EPAD3P7` | `hardware/datasheets/microchip-usb2514b.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE` | OwO Terminal V3 | `CP2102N-A02-GQFN24R` | `QFN24_4X4MM_0P50MM_EPAD2P55` | `hardware/datasheets/silabs-cp2102n.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER` | OwO Terminal V3 | `MAX98357AETE+T` | `TQFN16_3X3MM_0P50MM_EPAD1P1` | `hardware/datasheets/adi-max98357a.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `TI_LM27762_BIPOLAR_AMOLED_PMIC` | OwO Terminal V3 | `LM27762DSSR` | `WSON12_DSS0012B_2X3MM_EPAD` | `hardware/datasheets/ti-lm27762.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR` | OwO Terminal V3 | `TPS562201DDCR` | `SOT23_6_0P95MM_PITCH` | `hardware/datasheets/ti-tps562201.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH` | OwO Terminal V3 (x3) | `TPS2553DBVR` | `SOT23_6_0P95MM_PITCH` | `hardware/datasheets/ti-tps2553.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `ST_USBLC6_2SC6_USB2_ESD_PROTECTION` | SHARED (Terminal x3, Pad x2) | `USBLC6-2SC6` | `SOT23_6_0P95MM_PITCH` | `hardware/datasheets/st-usblc6-2.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `TI_TPS7A2033_LOW_NOISE_3V3_LDO` | SHARED (Terminal x1, Pad x1) | `TPS7A2033PDBVR` | `SOT23_5_0P95MM_PITCH` | `https://www.ti.com/lit/ds/symlink/tps7a20.pdf (SBVS338H Rev. H; 2nd-src: hardware/datasheets/ti-tlv755p-alt.pdf)` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER` | SHARED (Terminal x1, Pad x1) | `SN74LV1T34DBVR` | `SOT23_5_0P95MM_PITCH` | `hardware/datasheets/ti-sn74lv1t34.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `ONSEMI_MMBT3904_NPN_TRANSISTOR` | OwO Terminal V3 (x2, ADR-0012 auto-reset only) | `MMBT3904LT1G` | `SOT23_3_0P95MM_PITCH` | `hardware/datasheets/onsemi-mmbt3904lt1g.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED` | SHARED (Terminal x6, Pad x7) | `SK6812MINI-E` | `SK6812MINI_E_REVERSE_MOUNT_CUTOUT` | `hardware/datasheets/opsco-sk6812mini-e.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `RASPBERRY_PI_RP2040_MICROCONTROLLER` | OwO Pad 2x1 | `SC0914(7)` | `QFN56_7X7MM_0P40MM_RP2040_GANG_MASK` | `hardware/datasheets/raspberry-pi-rp2040.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH` | OwO Pad 2x1 | `W25Q16JVSSIQ TR` | `SOP8_208MIL_WIDE_1P27MM_PITCH` | `hardware/datasheets/gigadevice-gd25q16e.pdf` (capacity-matched 2 MB 2nd-src `GD25Q16ESIGR`; Winbond W25Q-JV pinout family) | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `TI_TPS2116_PRIORITY_POWER_MULTIPLEXER` | OwO Pad 2x1 | `TPS2116DRLR` | `SOT583_DRL0008A_NO_EPAD` | `hardware/datasheets/ti-tps2116.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `TI_TS3USB221A_USB2_DATA_MULTIPLEXER` | OwO Pad 2x1 | `TS3USB221ARSER` | `UQFN10_RSE0010A_GANG_MASK` | `hardware/datasheets/ti-ts3usb221a.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `HIROSE_FH35C_45PIN_DISPLAY_ZIF` | OwO Terminal V3 | `FH35C-45S-0.3SHW(50)` | `HIROSE_FH35C_45PIN_0P3MM_STAGGERED` | `hardware/datasheets/hirose-fh35c.pdf` | `PENDING_PHYSICAL_DRY_FIT_CONFIRMATION_ISSUE_#22` |
| `GCT_USB4105_USB_C_RECEPTACLE` | SHARED (Terminal x2, Pad x1) | `USB4105-GF-A` | `GCT_USB4105_GF_A_USBC_16PIN` | `hardware/datasheets/gct-usb4105-gf-a.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `MILL_MAX_829_5PIN_SPRING_POGO_HEADER` | OwO Terminal V3 | `829-22-005-20-001101` | `MILL_MAX_829_5PIN_RA_POGO_THT` | `hardware/datasheets/mill-max-829-22-005-20-001101.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `MILL_MAX_399_5PIN_FLAT_POGO_TARGET` | OwO Pad 2x1 | `399-10-105-10-008000` | `MILL_MAX_399_5PIN_RA_TARGET_THT` | `hardware/datasheets/mill-max-399-10-105-10-008000.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `JST_SM02B_GHS_TB_SPEAKER_HEADER` | OwO Terminal V3 | `SM02B-GHS-TB(LF)(SN)` | `JST_SM02B_GHS_TB_RA_2PIN` | `hardware/datasheets/jst-gh-series.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `KAILH_CPG151101S11_MX_HOTSWAP_SOCKET` | OwO Pad 2x1 (x3) | `CPG151101S11` | `KAILH_CPG151101S11_MX_5PIN_HOTSWAP` | `hardware/datasheets/kailh-cpg151101s11.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `ABRACON_ABM8_24MHZ_CRYSTAL` | OwO Terminal V3 | `ABM8-24.000MHZ-B2-T` | `CRYSTAL_SMD_3225_4PAD_ABM8` | `hardware/datasheets/abracon-abm8.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `ABRACON_ABM8_12MHZ_CRYSTAL` | OwO Pad 2x1 | `ABM8-272-T3` | `CRYSTAL_SMD_3225_4PAD_ABM8` | `hardware/datasheets/abracon-abm8.pdf` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `TDK_SPM4020T_3R3M_POWER_INDUCTOR` | OwO Terminal V3 | `SPM4020T-3R3M-LR` | `INDUCTOR_SMD_4441_SPM4020T` | `hardware/datasheets/tdk-spm4020-lr.pdf (2nd-src: hardware/datasheets/bourns-srp4020ta-3r3m-alt.pdf)` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `LITTELFUSE_SMF5_0A_5V_VBUS_TVS` | SHARED (Terminal x1, Pad x2) | `SMF5.0A` | `DIODE_SOD123FL_SMF` | `Littelfuse SMF Series Datasheet (SOD-123FL, 5.0 V V_RWM, 200 W 10/1000 us)` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |
| `NEXPERIA_PESD5V0S1BA_ESD_DIODE` | SHARED (Terminal x1, Pad x1) | `PESD5V0S1BA,115` | `DIODE_SOD323_SC76` | `Nexperia PESDXS1BX_SER Datasheet (SOD-323, 5.0 V V_RWM, I_RM <= 1 uA, +/-30 kV IEC 61000-4-2)` | `VERIFIED_AGAINST_PRIMARY_DATASHEET` |

## Additional Library Entries

- **Consolidated Passive R/C Devices:** `23` (`14` `0603` resistors + `9` capacitors including `150 uF` polymer tantalum — see [`passive-bom-consolidation.md`](./passive-bom-consolidation.md)).
- **Mechanical, Bench Recovery & Optical Features:** `6` (`BENCH_RECOVERY_TEST_PAD_DNP`, `MOUNTING_HOLE_M2_5_NPTH`, `MOUNTING_HOLE_M2_5_PTH_GND`, `MOUNTING_HOLE_M2_0_NPTH`, `MOUNTING_HOLE_M2_0_PTH_GND`, `OPTICAL_FIDUCIAL_MARK_1MM`) — NPTH holes include copper-pour barriers; PTH `GND` holes expose an ENIG annular ring for single-point CNC aluminum shell ESD grounding (`#192`).
- **Verbose Power & Ground Supply Symbols:** `13` (`SUPPLY_GROUND_GND`, `SUPPLY_USB_HOST_5V_VBUS`, `SUPPLY_SYSTEM_3V3`, `SUPPLY_SYSTEM_5V`, `SUPPLY_AUDIO_AMPLIFIER_5V`, `SUPPLY_DISPLAY_LOGIC_3V3`, `SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD`, `SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS`, `SUPPLY_USB_PORT1_5V_VBUS`, `SUPPLY_POGO_DOCK_PORT4_5V_VBUS`, `SUPPLY_PAD_USBC_5V_VBUS`, `SUPPLY_PAD_POGO_5V_VBUS`, `SUPPLY_RP2040_CORE_1V1_DVDD`).
- **Grand Total Devicesets in `OwO-Custom-Parts.kicad_sym`:** **`69`** *(including `150 µF` polymer tantalum from `#193`, plus `SMF5.0A`, `PESD5V0S1BA,115`, and M2.5/M2.0 PTH `GND` chassis bosses from `#192`)*.

## Gate 5 — Live Fusion Cloud Sync & 3D STEP Package Gate

- **2D ECAD XML (`OwO-Custom-Parts.lbr`):** Canonical version-controlled EAGLE 9.6.2 / Fusion Electronics XML uploaded to Autodesk Fusion Cloud project `OwO/Libraries/OwO-Custom-Parts` and verified live via `fusion-electronics` MCP (`open_library` + `get_library_deviceset`).
- **3D STEP Models (`<packages3d>`):** Canonical `.lbr` carries 2D symbols, footprints, paste/mask/milling geometry, and BOM metadata (`0` inline `<packages3d>` URNs because Fusion Cloud stores 3D packages as cloud-linked URN assets). Attach parametric/vendor 3D STEP models in Fusion Cloud via `attach_3d_model` during board integration (`#23` / `#29`) prior to final MCAD `push_3d` interference sign-off.
- **Downstream PCB Layout Notes (`#23` / `#29`):**
  - `ESP32-S3-WROOM-1-N16R8`: Add explicit `L2`/`L3` internal polygon cutouts matching the Layer 48 `9.5 × 23.0 mm` outline (`41/42/43` only restrict `L1`/`L4`).
  - `GCT USB4105-GF-A`: Pull back non-`GND` `L3` pours `≥0.50 mm` from the 4 plated `46 Milling` shield slots.
  - `Kailh CPG151101S11`: Export `#29` PCBA CPL with `Layer=Bottom` and `(-0.635, +3.81 mm)` nozzle centroid offset from MX stem origin.
  - Matte-black LPI solder mask: Include gang-opened `tStop` (`RP2040`, `TS3USB221A`) and `0.10 mm` stencil (`FH35C`) callouts in `FAB-NOTES.txt`.
