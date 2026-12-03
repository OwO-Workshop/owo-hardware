# OwO v1 — Manufacturing Readiness Review (MRR) Gate, Risk Register & Phased GitHub Ticket Roadmap

- **Document:** `docs/mfg-prep/10-mrr-gate-and-ticket-roadmap.md`
- **Status:** Active MRR Gate & Roadmap (Toolchain updated to 100% FOSS `build123d` + KiCad 10 + Blender 5.2.1 LTS per [`ADR-0014`](../adr/0014-foss-build123d-kicad-blender-hardware-toolchain.md))
- **Locked Baseline:** [`ADR-0011`](../adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md) (`OwO Terminal S1-Audio V3` `78.0 × 67.0 × 50.0 mm` + `2×1` `OwO Pad` `78.0 × 40.0 × 20.0 mm` + Coplanar `Z = 4.5–6.7 mm` RGB Light Bar), [`ADR-0012`](../adr/0012-5pin-resistive-pogo-dock-id.md) (5-pin resistive `POGO_DOCK_ID`), [`ADR-0014`](../adr/0014-foss-build123d-kicad-blender-hardware-toolchain.md) (100% FOSS hardware toolchain), [`docs/SPEC.md`](../SPEC.md) (v2.2), [`hardware/BOM.md`](../../hardware/BOM.md)
- **Parent Map:** GitHub Issue `#1` (`Wayfinder Map: OwO v1 (OwO Terminal + OwO Pad)`)
- **Existing Active Issues Aligned:** `#71` (FOSS Toolchain Bootstrap — supersedes `#6` Fusion MCP), `#7` (Terminal PCB), `#8` (Terminal CNC Enclosure), `#9` (Terminal Firmware), `#10` (Universal MCP & `OwO Studio`), `#11` (`OwO Pad` Full Stack)

---

## 1. End-to-End Phased Gate Plan (Today → MRR → Gift Batch)

```mermaid
flowchart LR
    G1["Gate 1: FOSS Toolchain & Bench Pre-Work\n(#71 build123d + KiCad 10 + Blender\n+ Physical Sample Kit)"]
    G2A["Gate 2A: ECAD\n(#7 Terminal 70x48 PCB\n#11 Pad 72x34.5 PCB)"]
    G2B["Gate 2B: MCAD\n(#8 Terminal S1 CNC\n#11 Pad 2x1 CNC + 2D PDFs)"]
    G2C["Gate 2C: Firmware & Host\n(#9 Waveshare Bring-Up\n#10 Web Config + Mini MCP)"]
    G3["Gate 3: MRR Sign-Off\n(You + ME Friend Audit\n+ validate_pcbway_package.py GREEN)"]
    G4["Gate 4: EVT Prototype Spin\n(5x Rev A PCBA + 2x MJF PA12\n+ 2x SLA Rim + 1x Brass Base\n~$250-$350 Total)"]
    G5["Gate 5: DVT / Gift Batch\n(Rev B ECO + 10-15x CNC 6061\nSame-Bath Anodize + 2h Build)"]

    G1 --> G2A
    G1 --> G2B
    G1 --> G2C
    G2A --> G3
    G2B --> G3
    G3 --> G4
    G2C --> G4
    G4 --> G5
```

> **Critical Path Rule:** Gate 2C (`#9` Firmware + `#10` Web Configurator / Universal MCP) starts **immediately** once the Waveshare 2.41" dev board arrives in Gate 1—zero dependency on CAD/ECAD or PCB fabrication. Gate 4 EVT **never** buys CNC 6061 aluminum shells until Rev A PCBA + MJF PA12 nylon dry-fit + bench bring-up pass 100%, protecting ~$1,500+ of CNC tooling/machining budget.

---

### Gate 1 — Toolchain & Bench Pre-Work (Target: Days 1–7)

**Objective:** Bootstrap the 100% FOSS hardware toolchain (`#71` / `ADR-0014`: `build123d` + `cairosvg` via `uv`, KiCad 10 + `kicad-cli`, Blender 5.2.1 LTS, optional FreeCAD), retire Autodesk Fusion 360 / EAGLE completely, and put **real physical critical-tolerance parts in hand** before freezing a single CNC pocket or FPC footprint.

#### 1.1 Toolchain & Repo Alignment
1. **Complete `#71` (`ADR-0014`):** Bootstrap `hardware/pyproject.toml` + `hardware/uv.lock` (`build123d`, `cairosvg`, `pytest`), install KiCad 10 (`brew install --cask kicad`) and optional FreeCAD (`brew install --cask freecad`), verify `kicad-cli --version` and `build123d` on `arm64`, and update repo docs/skills/`cad_import_bridge.py` with zero Fusion/EAGLE MCP dependencies.
2. **Pre-Gate Packaging Skill Hygiene:** Keep `.claude/skills/pcbway-package/` synced to `ADR-0011` / `ADR-0012` / `ADR-0014` (`KiCad 10` `kicad-cli` + `build123d` + Black & Gold ENIG `2U"` PCB finish + `Same Sky CES-693118` rear audio + 5-pin resistive `POGO_DOCK_ID`).

#### 1.2 Mandatory Gate 1 Physical Bench Pre-Order Kit (~$165–$215)
**Never freeze CNC bezel pockets, magnet wall thicknesses, or 0.3 mm FPC footprints from web tables alone.** Order these immediately:

| Item | Exact SKU / Source | Qty | Est. ($) | Physical Verification Purpose |
|---|---|---:|---:|---|
| Waveshare 2.41" AMOLED Dev Board | `ESP32-S3-Touch-AMOLED-2.41` (SKU `30563` bare or `30589`) | 1 | 55–65 | Immediate `#9`/`#10` firmware, 60 FPS QSPI DMA, RGB, and Wire Protocol bring-up |
| Bare 2.41" `RM690B0` AMOLED Panel | `BOE B024JMV-N50-6DP0` / `Good Display GDOJ024C45` (non-touch) | 2 | 50–65 | Caliper-verify glass `51.56 × 38.72 mm`, `0.90 mm` thickness, **asymmetrical COF chin offset**, and FPC tail length/exit offset |
| 45-Pin 0.3 mm ZIF Connector | `Hirose FH35C-45S-0.3SHW(50)` (DigiKey/Mouser) | 2 | 8 | Physically mate bare panel FPC tail into connector to verify Pin-1 / contact-side orientation before PCB routing |
| Magnetic Pogo Pair | `Mill-Max 829-22-004-20-001101` + `399-10-104-10-008000` (DigiKey) | 2 sets | 18 | Verify board-edge overhang, plunger compression stroke, and mated gap against `1.0 mm` CNC alignment lip |
| N52 Magnets + Steel Backplates | `Ø6.0 × 3.0 mm` N52 discs (K&J/McMaster) + `0.5 mm` 1018/430 steel shims | 10 + 10 | 12 | Measure pull force (`1.5–2.2 kgf` target) through `0.45–0.50 mm` aluminum shim and empirically test `DRV5032` trigger distance |
| Stock Switches, Sockets & Caps | `TTC Silent Bluish White V2` (10×) + `Kailh CPG151101S11` (5×) + 1U matte-black XDA PBT caps | 1 lot | 18 | Confirm `28.2 mm` installed keycap height, `1.5 mm` FR4 plate clip snap, and south-facing RGB clear-top glow |
| Hall Sensor Eval Sample | `TI DRV5032` (`DRV5032FA` / `FB` / `DU`, SOT-23-3) | 3 | 3 | Verify exact output polarity (active-LOW vs active-HIGH) and release hysteresis through aluminum + steel shim |

**Gate 1 Exit Criteria:**
- `#71` closed with verified `build123d` (`uv`), `KiCad 10` (`kicad-cli`), `Blender 5.2.1 LTS`, and `ADR-0014` landed on `main`.
- Caliper audit recorded for every Gate 1 sample part (glass chin offset, FPC exit/orientation, pogo stroke, magnet pull).
- `pcbway-package` references synced to `ADR-0011` / `ADR-0012` / `ADR-0014`.

---

### Gate 2 — Parallel Software, ECAD & MCAD Design (Target: Weeks 2–4)

Three independent tracks execute concurrently with clean interface contracts:

| Track | Scope & Mapped Issues | Key Technical Deliverables |
|---|---|---|
| **2A — ECAD** | `#7` (`OwO Terminal` `70.0 × 48.0 mm` Single Motherboard)<br>`#11` (`OwO Pad` `72.0 × 34.5 mm` PCB + `1.5 mm` FR4 switch plate) | 4-layer Black & Gold FR-4 ENIG KiCad 10 (`.kicad_pro`/`.kicad_sch`/`.kicad_pcb`), modular sub-block sheets, `kicad-cli` 3D `.step` with accurate max-Z envelope, Gerbers/BOM/CPL/Assembly PDFs/`FAB-NOTES.txt`. |
| **2B — MCAD** | `#8` (`OwO Terminal V3` `78.0 × 67.0 × 50.0 mm`)<br>`#11` (`OwO Pad` `78.0 × 40.0 × 20.0 mm`) | Parametric `build123d` Python builders exporting single-body `.step` solids, `0.50 mm` captive blind magnet pockets + bolted `1018` steel L-flange keepers, coplanar `Z = 4.5–6.7 mm` Diffuser Rims, `3.5 mm` exterior brass skirt + Terminal internal ballast, 6× automated `cairosvg` CNC 2D PDF drawings, MJF `+0.15–0.20 mm` clearance `.3mf`/`.stl` meshes. |
| **2C — Firmware & Host** | `#9` (`OwO Terminal` ESP-IDF firmware + `OwO Pad` QMK/Vial firmware)<br>`#10` (Universal MCP + `OwO Studio` Web Configurator) | `docs/PROTOCOL.md` (framed COBS Wire Protocol + optional `telemetry.state`), `RM690B0` 40 MHz dirty-rect 60 FPS TE-synced driver, RMT RGB (`≤200 mA` cap), Factory Wipe, `vial-qmk` Pad build w/ `50 ms` `USB_SRC_DET` soft re-enum, GitHub Pages WebSerial + `esptool-js` + self-hosted `vial-web` + embedded Three.js Real-Time 3D Digital Twin, and universal stdio MCP. |

**Gate 2 Exit Criteria:**
- Both `.kicad_pcb` layouts pass headless `kicad-cli` ERC/DRC (`0` errors) and export clean 3D `.step` models into `build123d` / Blender verification.
- Both `build123d` CNC assemblies pass OpenCASCADE + Blender BVH interference checks (`0` collisions) with complete automated 2D drawings.
- `#9` + `#10` demo runs end-to-end on the Waveshare 2.41" dev board (avatar states, status cards, RGB cap, Factory Wipe, MCP live tool calls).

---

### Gate 3 — Manufacturing Readiness Review (MRR) — Sign-Off Checklist (You + ME Friend)

**Hard Rule:** Zero PCBWay orders are placed until **every box below is marked PASS** (or an explicit engineering waiver is logged in `FAB-NOTES.txt` / drawing notes).

#### 3A. ECAD Sign-Off Checklist (Both Boards: Terminal `#7` & Pad `#11`)
- [ ] **ERC Clean:** `0` errors in headless `kicad-cli sch erc --exit-code-violations`; all `NC` pins on `FH35C` (`TE1`, `SWIRE`, `D2–D7`, MIPI `D0P/N`, `CLKP/N`, `MTP`) explicitly flagged; zero floating `EN`/`RESET` inputs.
- [ ] **PCBWay 4-Layer DRC Clean:** `0` errors in headless `kicad-cli pcb drc --exit-code-violations` against locked PCBWay 4-layer `.kicad_dru`; `1.6 mm` FR-4 TG150+, `ENIG (2U" gold)`, matte-black soldermask, white silkscreen, `F.Cu` (Signal/USB) / `In1.Cu` (Solid unbroken GND) / `In2.Cu` (Power) / `B.Cu` (Signal/GND).
- [ ] **`90 Ω ±10%` USB 2.0 Differential Pairs:** Length-matched (`< 0.5 mm` intra-pair skew) on L1 over unbroken L2 GND with zero plane splits underneath:
  - Terminal: Upstream USB-C → `USB2514B` → Port 1 rear USB-C, Port 2 `ESP32-S3` (`GPIO19/20`), Port 3 `CP2102N`, Port 4 `Mill-Max 829` (`D-/D+`).
  - Pad: Rear USB-C & `Mill-Max 399` → `TS3USB221ARSER` → `RP2040` (`27 Ω` series resistors).
- [ ] **`ESP32-S3-WROOM-1-N16R8` Pin & Antenna Audit:**
  - `GPIO26–37` (specifically **`GPIO35–37` Octal PSRAM**!) 100% unused/NC.
  - Strapping pins (`GPIO0`, `3`, `45`, `46`) have zero conflicting external pulls (`GPIO0` only touched by `CP2102N` auto-reset + bench `DNP` pad).
  - QSPI AMOLED mapped to native `SPI2` IO MUX (`GPIO9–14`) with `33 Ω` `0603` series resistors near MCU; `GPIO8` (`RST`, `10 kΩ` pull-up), `GPIO21` (`TE`), `GPIO17` (`DISP_VDD_EN`, `10 kΩ` pull-down), `GPIO18` (`DISP_EL_EN`, `10 kΩ` pull-down).
  - All-layer copper keepout under/around `ESP32-S3` PCB antenna facing `-X` Diffuser Rim window.
- [ ] **`Hirose FH35C-45S-0.3SHW(50)` Pin-1 / Mirror / Contact Audit (CRITICAL):**
  - Pin 1 (`GND`) through Pin 45 (`GND`) double-checked **against physical Gate 1 bare `B024JMV-N50-6DP0` FPC dry-fit** in the exact 3D fold direction from the `35.0°` display ramp!
  - `IM1` (Pin 31) tied to `OLED_VDD3V3` (`10 kΩ`), `IM0` (Pin 32) tied to `GND` (`2'b10` = Quad-SPI).
  - `LM27762DSSR` feedback dividers verified: `R_P1=200 kΩ / R_P2=100 kΩ` (`+3.60 V`), `R_N1=196 kΩ / R_N2=100 kΩ` (`−3.61 V`), thermal pad stitched with 4× `0.3 mm` vias + 50–70% window-pane paste.
  - `0.10 mm` (4 mil) electropolished stencil + gang-open/compliant solder-mask web specified in `FAB-NOTES.txt`.
- [ ] **`Microchip USB2514B` Strap & Peripheral Audit:**
  - `CFG_SEL[1:0] = 00` (default internal config, no external EEPROM), `RBIAS = 12.0 kΩ 1%`, `24.000 MHz` crystal with matched load caps, `RESET_N` RC delay (`10 kΩ` + `1 µF`).
  - `VBUS_DET` resistor divider (`100 kΩ / 100 kΩ` from 5V VBUS), unused `OCS_N2/3` pulled high (`10 kΩ` to `3.3V`), Port 1 & Port 4 `TPS2553DBVR` `R_ILIM = 49.9 kΩ` (`~500 mA` limit).
- [ ] **`CP2102N` Auto-Reset & USB-C Compliance Audit:**
  - Dual `MMBT3904` (`DTR`/`RTS` → `EN`/`GPIO0`) verified against Espressif reference schematic (`10 kΩ` base resistors, `1 µF` on `EN` for clean POR/auto-boot).
  - `CP2102N` `VBUS` pin fed through `22.1 kΩ / 47.5 kΩ` divider (prevents unpowered back-drive damage per Silicon Labs datasheet).
  - Separate `5.1 kΩ` pulldowns on `CC1` and `CC2` on **every** USB-C receptacle (never one shared resistor); `USBLC6-2SC6` placed directly behind connectors before traces branch.
- [ ] **`TI DRV5032` Dock-Safety Polarity Audit:**
  - Confirmed exact `DRV5032` variant output polarity (`active-LOW` vs `active-HIGH`) matches Port 4 `TPS2553` (active-HIGH `EN`) or `TPS2552` (active-LOW `EN`) / inverter gate so front pogo pins measure **`0.00 V` when undocked** and **`+5.0 V` only when `OwO Pad` is seated**.
- [ ] **`OwO Pad` Dual-Source & RP2040 Audit:**
  - `TPS2116DRLR` (`VIN1` = USB-C, `VIN2` = Pogo, `MODE = VIN1`, `PR1 = 330 kΩ / 100 kΩ` → `4.30 V`, `VOUT` hold-up `22–47 µF` MLCC) + `ST` (`10 kΩ` pull-up to `3.3V`) → `TS3USB221ARSER` `S` + `RP2040` `USB_SRC_DET`.
  - Active QSPI flash `GD25Q16ETIGR` (NOT EOL `W25Q16JV`); `RP2040` `12.000 MHz` crystal + `1 kΩ` series damping; internal `BOOTSEL` + `GND` bench pads marked `DNP`.
- [ ] **Gerber & Assembly Hygiene:** Visually inspected flat Gerber ZIPs in **PCBWay Online Gerber Viewer** (`SK6812MINI-E` reverse-mount cutouts + USB-C shield slots on `.GKO`; zero silkscreen over pads; Pin-1 markers + `DNP` cross-hatching on `Assembly-Top/Bottom.pdf`).

#### 3B. MCAD Sign-Off Checklist (You + ME Friend `.step` / FreeCAD Review)
- [ ] **Zero Collisions:** OpenCASCADE (`build123d`) + Blender 5.2.1 LTS BVH (`cad_import_bridge.py`) **Interference Analysis = `0` hits** on full docked assembly (`Terminal V3` + `OwO Pad` + `kicad-cli` 3D PCBs + `FH35C` + `B024JMV` + 5-pin `Mill-Max 829/399` + magnets + fasteners + switches + XDA keycaps).
- [ ] **ME Friend `.step` DFM Audit (FreeCAD / Any STEP Viewer):**
  - Wall thickness `≥ 2.5 mm` nominal (`≥ 1.5 mm` local reliefs), standard 3-axis endmill corner radii (`R ≥ 1.5–2.0 mm`, `L/D ≤ 4`), zero blind undercuts, clean `35.0°` sine-plate setup for AMOLED pocket (`52.16 × 39.32 × 0.65 mm`), `6×` flank ribs (`1.15 × 1.65 mm`, `L/D < 1.2`).
  - Terminal PCB SMT max height `Z ≤ 11.5 mm` vs. lowest AMOLED backing wall `Z = 20.56 mm` → confirmed **`+9.06 mm`** clearance + gentle `≥ 1.0–1.5 mm` static FPC bend radius.
- [ ] **Captive Magnet Pockets & Steel Backing Plates:**
  - Internal blind pockets at `X = ±16.5 mm, Z = 14.8 mm` (`Ø6.15 mm` bore) maintain **`0.45–0.50 mm` (`±0.05 mm`)** unbroken front aluminum wall (ME friend confirms chatter-free machining floor thickness) + `0.5 mm` 1018/430 magnetic steel backing plate behind each N52 disc.
  - `1.0 mm` CNC front alignment lip (`Z = 9.5–19.3 mm`) carries 100% of typing shear so `Mill-Max 829` spring plungers experience axial compression only.
- [ ] **Coplanar `Z = 4.5–6.7 mm` Tolerance Stackup Analysis:**
  - Verify RSS & worst-case Z-chain across both units: `1.0 mm` recessed silicone gap (`±0.10`) → `3.5 mm` satin-brass skirt (`±0.05`) → `2.2 mm` smoky PC Diffuser Rim (`±0.05`, `0.60 mm` inset) → anodized 6061 shell datum (`Z = 6.70 ±0.05 mm`). Docked step mismatch must stay `≤ 0.15 mm` RSS.
  - Confirm Terminal internal brass ballast stays strictly inside the base cavity (`> Z = 4.5 mm`) with `≥ 1.5 mm` clearance under PCB bottom features.
- [ ] **USB-C Recess & Overmold Boot Clearance:** Rear USB-C pockets (`X = ±14.0 mm, Z = 10.5 mm` Terminal; `X = -26.0 mm, Z = 10.0 mm` Pad) provide `≥ 13.0 × 7.5 mm` outer boot counterbore, `≤ 1.2 mm` wall setback to receptacle tongue face, and `+2.0 mm` solid aluminum bridge above `Z = 6.7 mm` Diffuser Rim.
- [ ] **6× 2D Engineering Drawings (`.pdf`) Complete:** Terminal Shell, Terminal Weighted Base, Terminal Diffuser Rim, Pad Shell, Pad Weighted Base, Pad Diffuser Rim — each with ISO 2768-m (metal) / ISO 2768-c (PC), boxed `±0.05 mm` critical dimensions, explicit `M2`/`M2.5`/`M3` tapped thread callouts (`"Mask/plug prior to anodize OR chase post-anodize"`), `#120–#150` glass-bead blast + Type II matte-black anodize, `C36000` brass matte clear lacquer, internal anodize rack points, and `CLASS-A COSMETIC` callouts.
- [ ] **Phase C Blender `.step` Visual Check:** Frozen `build123d` + `kicad-cli` `.step` solids imported into Blender Cycles via `cad_import_bridge.py` confirm visual parity with locked renders before cutting metal.

#### 3C. Packaging Sign-Off (`validate_pcbway_package.py`)
- [ ] Both `hardware/releases/v1-revA-terminal/pcbway/` and `hardware/releases/v1-revA-pad/pcbway/` pass:
  ```bash
  python3 .claude/skills/pcbway-package/scripts/validate_pcbway_package.py hardware/releases/v1-revA-terminal/pcbway
  python3 .claude/skills/pcbway-package/scripts/validate_pcbway_package.py hardware/releases/v1-revA-pad/pcbway
  ```
  with exit code **`0` (`GREEN`)** across `01-pcb-pcba/` through `05-mjf-prototype/`.
- [ ] PCBWay quote summary reviewed by human against `$103.67` (Terminal) / `$44.00` (Pad) qty 10–25 targets; explicit human approval logged prior to checkout.

---

### Gate 4 — EVT Prototype Spin (Low-Risk Validation BEFORE CNC Aluminum!) (Target: Weeks 5–7)

**Objective:** Validate **100% of electrical, firmware, RF, magnetic, and mechanical interfaces** for **`~$250–$350` total** before committing `~$1,500+` to CNC 6061 aluminum production shells.

#### 4.1 EVT Order Manifest (~$250–$350 Total)
| Deliverable | Spec | Qty | Est. Cost ($) |
|---|---|---:|---:|
| **PCBWay PCBA Rev A (Terminal + Pad)** | 4-layer ENIG `2U"`, `0.10 mm` stencil, turnkey SMT + `1.5 mm` FR4 switch plates | `5×` each | `~$150–$200` |
| **MJF PA12 Dyed-Black Shells** | `05-mjf-prototype/` (`+0.15–0.20 mm` clearance + heat-set insert bosses) for Terminal & Pad | `2×` each | `~$30–$45` |
| **SLA Smoked-Grey Diffuser Rims** | Translucent resin dyed smoky grey (`Z = 4.5–6.7 mm`) for Terminal & Pad | `2×` each | `~$15–$25` |
| **CNC `C36000` Satin-Brass Base Test** | Single test pair w/ matte clear lacquer (validates heft, finish, foot recess) | `1×` set | `~$45–$65` |
| **Fasteners, VHB, Poron & Shipping** | M2/M2.5 SS Torx, brass heat-set inserts, 3M VHB, Poron foam | 1 lot | `~$20–$25` |
| **Total EVT Spin** | | | **`~$260–$360`** |

#### 4.2 Mandatory EVT Bench Bring-Up & Verification Matrix (12 Tests)
1. **Power-Rail Smoke Test:** Current-limited bench 5V supply (`300 mA` limit): verify `3.3V` buck = `3.30 V ±2%`, `TPS7A2033` = `3.30 V`, `LM27762` = `+3.60 V / −3.61 V` under `DISP_EL_EN` sequencing (active discharge to `<0.1 V` in `<85 ms`).
2. **4-Port USB Hub Enumeration:** Connect single host USB-C on macOS & Windows; confirm `USB2514B` enumerates Port 1 (`Wooting UwU Stealth` pass-through), Port 2 (`ESP32-S3` CDC/JTAG), Port 3 (`CP2102N` UART0), and Port 4 (`OwO Pad` HID) simultaneously.
3. **Unbrickable Auto-Reset Recovery:** Flash intentionally broken firmware that disables native USB; recover 100% via GitHub Pages `esptool-js` over `CP2102N` Port 3 with zero physical button presses.
4. **Bare AMOLED Bring-Up & Thermal Soak:** Mate Gate 1 bare `B024JMV-N50-6DP0` into Rev A `FH35C` (verify Pin-1 continuity first!); run 60 FPS dirty-rect TE-synced animations + 30 min full-white burn-in (`LM27762` `ΔT < +20 °C`).
5. **Ambient RGB Current Cap & Diffusion:** Command 100% white across 6× `SK6812MINI-E`; verify firmware hard-clamps draw to `≤150–200 mA` and smoked SLA diffuser eliminates LED hotspots.
6. **`DRV5032` Zero-Live-Pin & Short-Circuit Test:** Measure `0.00 V` on front `Mill-Max 829` pins when undocked; snap `OwO Pad` on and confirm clean `5.0 V` ramp; intentionally short `5V`–`GND` on bench fixture to verify `TPS2553` limits at `~500 mA` without browning out Terminal or host.
7. **`OwO Pad` Hot-Handoff & Brownout Scope Test:** Probe `5V_SYS` and `3.3V` on oscilloscope while plugging/unplugging standalone USB-C on a docked Pad at full RGB load; verify `0 V` back-feed onto exposed pogo pads, zero `RP2040` BOR resets, and clean `50 ms` Vial WebHID re-enumeration.
8. **Mechanical Fit, Magnet Pull & Keystroke Shear:** Assemble into MJF PA12 shells + CNC brass base; verify `1.5–2.2 kgf` snap force, zero Pad rocking under firm keypresses, instant magnetic repulsion if reversed, and laser-level coplanar `Z = 4.5–6.7 mm` light bar.
9. **USB-C Cable Boot Clearance Matrix:** Test 5 distinct physical cables (Apple USB-C, Anker braided, thick USB4 boot, Wooting coiled cable, generic cable) on all 3 USB-C ports (Terminal upstream/downstream + Pad rear).
10. **Simulated-Metal RF Attenuation Test:** Measure `ESP32-S3` Wi-Fi RSSI at 5 m in open MJF shell vs. wrapped in conductive aluminum foil leaving only the `-X` polycarbonate Diffuser Rim window exposed (pass target: `≥ −75 dBm` usable link).
11. **Peak Host USB 5V Power Budget:** Measure total host USB-C draw with Terminal white AMOLED + max capped RGB + docked `OwO Pad` max capped RGB (pass target: `< 900 mA` sustained / `< 1.0 A` peak).
12. **End-to-End UX Acceptance:** Run GitHub Pages Web Configurator (WebSerial Terminal + Vial WebHID Pad + coplanar RGB sync + Factory Wipe) and 1-line Claude Mini-MCP tool suite against Rev A hardware.

**Gate 4 Exit Criteria:** All 12 tests PASS, every Rev A bodge/errata logged into a Rev B ECO list, and zero unresolved electrical or mechanical issues remain.

---

### Gate 5 — DVT / Gift Production Order & Assembly (Target: Weeks 8–11)

1. **Rev A → Rev B ECO Freeze:** Apply EVT errata to KiCad 10 (`.kicad_sch`/`.kicad_pcb`), `build123d` `.py` scripts, and 2D `.pdf` drawings; re-run `kicad-cli` ERC/DRC, BVH Interference Analysis, and `validate_pcbway_package.py` (`GREEN`).
2. **Production Order Sizing (10–15 Unit Gift Batch):**
   - **PCBA Rev B:** Order `15×` Terminal + `15×` Pad PCBA (includes 2–3 spares for yield/bench units).
   - **Bare AMOLED Panels:** Order **`+20%` spares** (`18–20×` `B024JMV-N50-6DP0`) from **one single fab lot** to guarantee uniform color temperature and brightness across all gifts.
   - **CNC Parts (PCBWay):** Order `15×` Terminal Shells + `15×` Pad Shells (`6061-T6` `#120–#150` bead-blast + Type II matte-black anodize — **explicitly mandate SAME DYE BATH / SAME LOT** so docked halves match seamlessly!), `15×` paired `C36000` satin-brass Weighted Bases (matte clear lacquer), and `15×` paired CNC smoked frosted polycarbonate Diffuser Rims.
3. **Incoming QC (IQC) & Final Assembly (~2 Hours Total for 10–15 Gifts):**
   - Pre-flash & smoke-test all Rev B boards on bench fixture before mechanical assembly.
   - Use 3D-printed **foolproof magnetic polarity jig** to seat & bond all N52 magnets + steel backing shims.
   - Execute `~6–8 min/unit` zero-solder assembly (`docs/blowout/s01-final/`): seat AMOLED with die-cut 3M VHB + Poron backing → snap FPC → mount PCB → seat Diffuser Rim → torque Weighted Base Torx screws → bond flush `1.0 mm` silicone desk pad → run 1-click Factory Wipe & final visual/dock check (`15 units × 8 min ≈ 2.0 hours`).

---

## 2. Top 8 Manufacturing Risks & Hard Mitigations

| # | Risk & Subsystem | Sev. | Likelihood | Failure Mode / Root Cause | Hard Design & Process Mitigation | Verification Gate |
|---|---|---:|---:|---|---|---|
| **R1** | **`FH35C-45S-0.3SHW(50)` Pin-Order Mirror & Top/Bottom Contact Trap** *(Terminal Display)* | **CRIT** | High | `FH35C` is a 0.3 mm staggered dual-row ZIF connector (`1,3..45` / `2,4..44`). Even though dual-contact mates gold fingers up or down, mirroring the FPC fold reverses **Pin 1 ↔ Pin 45**, swapping `ELVDD`/`ELVSS` (`±3.6 V`) with `GND` and instantly destroying the bare AMOLED or `LM27762`. Tight 0.3 mm pitch also risks HASL coplanarity bridges. | 1) Physically dry-fit bare Gate 1 `B024JMV` FPC into real `FH35C` in exact `35.0°` ramp fold orientation before routing.<br>2) Lock `ENIG (2U")` + `0.10 mm` electropolished stencil + gang-open/compliant mask dam in `FAB-NOTES.txt`.<br>3) Explicit Pin-1 & Pin-45 silkscreen + Assembly PDF.<br>4) Pin-1 continuity check on EVT before enabling `LM27762`. | Gate 1 dry-fit + Gate 3 ECAD MRR + Gate 4 Test #4 |
| **R2** | **`ESP32-S3` Wi-Fi/BLE Attenuation Inside CNC 6061 Aluminum** *(Terminal RF)* | **HIGH** | High | Solid `6061-T6` aluminum acts as a Faraday cage, attenuating the onboard PCB meander antenna by `−20 to −35 dB` and breaking optional Wi-Fi even though radio is off by default. | 1) Position `ESP32-S3-WROOM-1` antenna flush at `-X` PCB edge directly aligned with the `2.2 mm` non-conductive smoky PC **Diffuser Rim** (`Z = 4.5–6.7 mm`).<br>2) Enforce full 4-layer copper keepout (`≥15 mm` clear) + `≥4 mm` internal aluminum relief above antenna.<br>3) Run conductive foil-wrap RSSI test in Gate 4 EVT (`≥ −75 dBm` @ 5 m). | Gate 3 ECAD/MCAD MRR + Gate 4 Test #10 |
| **R3** | **N52 Magnet Polarity Mismatch, Thin-Wall Breakthrough & `DRV5032` Logic Inversion** *(Magnetic Pogo Dock)* | **HIGH** | Med-High | 1) Gluing one N52 disc flipped causes Terminal & Pad to repel or invert.<br>2) `0.45 mm` blind aluminum pocket wall can oil-can or break through during CNC milling.<br>3) `DRV5032FA` outputs active-LOW on magnet detect while `TPS2553` `EN` is active-HIGH (inverted logic leaves dock permanently OFF when docked and LIVE when undocked!). | 1) Use a 3D-printed **foolproof polarity assembly jig** with fixed master magnets so reversed discs physically reject.<br>2) ME-verify `0.50 mm` (`±0.05 mm`) pocket floor + `0.5 mm` 1018/430 steel backing disc.<br>3) Lock exact `DRV5032` + `TPS2552`/`TPS2553` (or inverter) active logic truth table in Gate 3; verify `0.00 V` undocked / `5.0 V` docked on EVT. | Gate 1 bench test + Gate 3 MRR + Gate 4 Tests #6 & #8 |
| **R4** | **`USB2514B` Strap Misconfig & `CP2102N` Unpowered `VBUS` Latch-Up** *(Terminal USB Hub/UART)* | **HIGH** | Medium | Mis-strapped `CFG_SEL[1:0]` puts `USB2514B` into dead EEPROM-wait mode; floating `OCS_N` trips permanent overcurrent shutdown; missing `VBUS_DET` divider blocks enumeration; feeding raw `5 V` directly to `CP2102N` `VBUS` exceeds `VDD + 2.5 V` when unpowered, risking chip damage/latch-up. | 1) Lock `CFG_SEL[1:0] = 00` (internal defaults), `RBIAS = 12.0 kΩ 1%`, `100 kΩ/100 kΩ` `VBUS_DET` divider, `10 kΩ` pull-ups on unused `OCS_N2/3`, `RESET_N` RC delay.<br>2) Mandatory `22.1 kΩ / 47.5 kΩ` divider on `CP2102N` `VBUS` pin.<br>3) Separate `5.1 kΩ` pulldowns on both `CC1` & `CC2`. | Gate 3 ECAD MRR + Gate 4 Tests #2 & #3 |
| **R5** | **Bare `2.41"` `B024JMV-N50-6DP0` Lead Time, Lot Color Drift & Glass Stress** *(Supply Chain / Display)* | **HIGH** | Medium | Bare wearable AMOLED glass has `1–3 wk` Shenzhen lead times, subtle white-point shifts across fab lots, vendor-specific COF chin offsets, and cracks easily if hard-bottomed against CNC aluminum. | 1) Order `2×` Gate 1 calibration panels immediately to lock CNC bezel pocket to real calipers.<br>2) Buy full DVT gift batch + **`+20%` spares** (`18–20` pcs) from **one single fab lot**.<br>3) Seat strictly on `0.2–0.3 mm` die-cut 3M VHB perimeter tape + compressible Poron backing pad. | Gate 1 caliper audit + Gate 5 IQC |
| **R6** | **Type II Anodize Thread-Fit Binding & Terminal/Pad Color Mismatch** *(CNC Finish)* | **MED-HIGH** | High | Type II anodizing adds `5–20 µm` per wall (`10–40 µm` on pitch diameter), seizing `M2`/`M2.5` stainless Torx screws. Anodizing Terminal and Pad shells in separate dye tanks produces mismatched matte-black undertones at the `0.00 mm` docked seam. | 1) Mandatory 2D PDF callout: *"Mask/plug all M2/M2.5/M3 tapped holes prior to anodize OR chase post-anodize to 6H gauge."*<br>2) Specify **same-tank / same-lot anodizing** for paired Terminal + Pad shells in PCBWay CNC notes.<br>3) Specify `#120–#150` bead-blast, internal rack points, and matte clear lacquer on `C36000` brass bases. | Gate 3 MCAD 2D PDF check + Gate 5 IQC |
| **R7** | **USB-C Plug Boot Overmold Recess Interference** *(Terminal & Pad CNC Rear Wall)* | **MED-HIGH** | Medium | Thick USB-C cable overmolds (`11.5–12.5 × 6.0–6.5 mm`) hit recessed `2.5 mm` aluminum walls at `X = ±14.0 mm, Z = 10.5 mm` (Terminal) or `X = -26.0 mm, Z = 10.0 mm` (Pad) before the plug latches, causing intermittent power/data drops. | 1) Machine stepped outer relief counterbore (`≥ 13.0 × 7.5 mm`, `R2.5 mm`) keeping receptacle tongue face `≤ 0.8–1.2 mm` behind relief floor.<br>2) Preserve `+2.0 mm` solid aluminum bridge above `Z = 6.7 mm` Diffuser Rim.<br>3) Verify 5 physical cables (incl. thick braided & Wooting coiled) in Gate 4 EVT. | Gate 3 MCAD MRR + Gate 4 Test #9 |
| **R8** | **`OwO Pad` `TPS2116` Handoff Brownout & USB Re-Enumeration Hang** *(Pad Dual-Source Power/USB)* | **MED-HIGH** | Medium | Switching `VIN1` (USB-C) ↔ `VIN2` (Pogo) under `150 mA` RGB load or pogo contact bounce can droop `5V_SYS`/`3.3V` below `RP2040` BOR, or switch `TS3USB221A` data lines without signaling a USB disconnect so host fails to re-enumerate HID. | 1) Keep `VIN1`/`VIN2` caps `≤ 10 µF` (USB inrush compliant) and place `22–47 µF` low-ESR MLCC hold-up on `TPS2116` `VOUT` + `10 µF` on `3.3V` LDO out.<br>2) Lock `PR1 = 330 kΩ / 100 kΩ` (`4.30 V`).<br>3) Wire `ST` → `RP2040` `USB_SRC_DET` for `50 ms` soft `D+` pull-up toggle.<br>4) Oscilloscope-verify hot-handoff droop in Gate 4 EVT. | Gate 3 ECAD MRR + Gate 4 Test #7 |

---

## 3. Recommended Concrete GitHub Sub-Ticket Breakdown

### 3.1 Existing Open Issues — Scope Sync Before Filing Sub-Tickets
Existing Wayfinder Map `#1` has 6 open parent/execution tickets (`#6`–`#11`). Before fanning out subagents, update the stale pre-`ADR-0010` bodies on `#7`–`#11` (removing `MAX98357A`, Foley audio, and acoustic O-ring/chamber scope) and keep `#6` as-is:

| Existing Issue | Current Status & Labels | Required Pre-Execution Update |
|---|---|---|
| `#6` Fusion 360 & Fusion Electronics MCP Setup | `CLOSED / SUPERSEDED` | **Superseded by `#71` (`ADR-0014`)** — 100% FOSS `build123d` + KiCad 10 + Blender 5.2.1 LTS toolchain; Autodesk Fusion 360 / EAGLE permanently retired. |
| `#7` Terminal Single Motherboard Schematic & PCB | `OPEN` (`needs-triage`, `wayfinder:task`) | Strip `MAX98357A`/speaker header; lock `ADR-0010` `70.0 × 48.0 mm`, Port 4 `Mill-Max 829` + `DRV5032`, `6× SK6812MINI-E`. Promote to parent tracking issue for `T-03`, `T-04`. |
| `#8` Terminal CNC Enclosure + Weighted Base | `OPEN` (`needs-triage`, `wayfinder:task`) | Strip acoustic chamber/O-ring/grille; lock `S1` `78.0 × 58.0 × 47.0 mm`, `6×` flank ribs, coplanar `Z = 4.5–6.7 mm` Diffuser Rim, captive magnet pockets. Promote to parent tracking issue for `T-05`. |
| `#9` Terminal Firmware & Wire Protocol | `OPEN` (`needs-triage`, `wayfinder:task`) | Strip `MAX98357A`/Foley audio from title & body; lock speakerless `RM690B0` 60 FPS dirty-rect QSPI + RMT RGB (`≤200 mA`) + Wire Protocol + Factory Wipe. Promote to parent for `T-07`, `T-08`. |
| `#10` 1-Line Claude Mini-MCP & Web Configurator | `OPEN` (`needs-triage`, `wayfinder:task`) | Strip Foley controls; add embedded Three.js **Real-Time 3D Digital Twin** (bidirectional mimic + Offline Preview Mode), self-hosted `vial-web` tab for `OwO Pad`, and `esptool-js` over `CP2102N`. Promote to parent for `T-10`, `T-11`. |
| `#11` `OwO Pad` Detachable 3-Key Keypad | `OPEN` (`needs-triage`, `wayfinder:task`) | Update from `ADR-0007` to locked `ADR-0010` `78.0 × 40.0 × 20.0 mm` (`2×1` smooth-top), `72.0 × 34.5 mm` PCB, coplanar `Z = 4.5–6.7 mm` Diffuser Rim. Promote to parent for `T-06`, `T-09`. |

---

### 3.2 Proposed Sub-Ticket Execution Plan (15 Concrete Sub-Tickets Across Gates 1–5)

All labels strictly follow [`docs/agents/triage-labels.md`](../agents/triage-labels.md) (`ready-for-agent` / `ready-for-human`) plus `wayfinder:task`. **Total: 15 new execution sub-tickets** (`10` agent-owned, `5` human/ME-friend-owned) cleanly linked as sub-issues of `#1` / `#6`–`#11`:

| ID | Gate | Proposed GitHub Title | Parent | Labels | Blocked By | Owner | Done When |
|---|---|---|---|---|---|---|---|
| **T-01** | G1 | `[Task] Sync #7-#11 & pcbway-package references to locked speakerless ADR-0010` | `#1` | `ready-for-agent`, `wayfinder:task` | — | **Agent** | `#7`–`#11` bodies and `.claude/skills/pcbway-package/references/*.md` have zero legacy audio/O-ring text. |
| **T-02** | G1 | `[Task] Order Gate 1 physical bench sample kit & record caliper/FPC/magnet audit` | `#1` | `ready-for-human`, `wayfinder:task` | — | **Human** | Waveshare dev board, 2× bare `B024JMV`, `FH35C`, `Mill-Max 829/399`, N52+shims, `DRV5032`, TTC switches measured & logged; `FH35C` Pin-1 orientation physically confirmed. |
| **T-03** | G2A | `[Task] Design OwO Terminal V3 schematic in KiCad 10 (70x48mm, ADR-0011 + ADR-0012)` | `#7` | `ready-for-agent`, `wayfinder:task` | `#71`, `T-01`, `T-02` | **Agent** | Modular `.kicad_sch` (`USB2514B`, `ESP32-S3`, `CP2102N` w/ `VBUS` divider, `LM27762`+`TPS7A2033`+`FH35C`, `MAX98357A` rear audio, 5-pin resistive `POGO_DOCK_ID`, `SN74LV1T34`+6× `SK6812MINI-E`) passes `0` `kicad-cli` ERC errors. |
| **T-04** | G2A | `[Task] Route OwO Terminal V3 4-layer Black & Gold ENIG PCB (70x48mm) in KiCad 10 & export Rev A pack` | `#7` | `ready-for-agent`, `wayfinder:task` | `T-03` | **Agent** | `.kicad_pcb` passes PCBWay `.kicad_dru` `0` `kicad-cli` DRC errors, `90 Ω` diff pairs on `F.Cu`/`In1.Cu`, `GPIO35–37` clear, `-X` antenna keepout, `01-pcb-pcba/` passes `validate_pcbway_package.py --pcb-only`. |
| **T-05** | G2B | `[Task] Model OwO Terminal V3 CNC shell, Weighted Base & Diffuser Rim in build123d + 2D PDFs` | `#8` | `ready-for-agent`, `wayfinder:task` | `#71`, `T-01`, `T-02`, `T-04` | **Agent** | Parametric `78×67×50 mm` `build123d` `.py` (`0.50 mm` captive magnet pockets + bolted `1018` steel keeper, rear micro-dot speaker grille, `Z = 4.5–6.7 mm` Diffuser Rim, USB-C boot reliefs), `0` interference, 3× `.step` + 3× `cairosvg` 2D `.pdf` + MJF `.3mf`. |
| **T-06** | G2A/B | `[Task] Design OwO Pad 2x1 4-layer KiCad 10 PCB (72x34.5mm), FR4 switch plate & build123d CNC enclosure + 2D PDFs` | `#11` | `ready-for-agent`, `wayfinder:task` | `#71`, `T-01`, `T-02`, `T-05` | **Agent** | `RP2040`+`GD25Q16ESIGR`+`TPS2116`+`TS3USB221A` `.kicad_sch`/`.kicad_pcb` (`0` `kicad-cli` ERC/DRC), `1.5 mm` Black & Gold FR4 plate, `78×40×20 mm` `build123d` CNC mated flush to Terminal `V3` (`0` interference, coplanar `Z = 4.5–6.7 mm`), full `01`–`05` pack. |
| **T-07** | G2C | `[Task] Finalize docs/PROTOCOL.md & bring up ESP32-S3 RM690B0 60 FPS QSPI + RGB firmware on Waveshare` | `#9` | `ready-for-agent`, `wayfinder:task` | `T-01`, `T-02` | **Agent** | `docs/PROTOCOL.md` locked (COBS framing); ESP-IDF firmware hits 60 FPS dirty-rect TE-synced avatars on Waveshare `2.41"`, clamps RMT RGB `≤200 mA`, passes unit tests. |
| **T-08** | G2C | `[Task] Implement Wire Protocol CDC handler, LittleFS asset store & 1-click Factory Wipe` | `#9` | `ready-for-agent`, `wayfinder:task` | `T-07` | **Agent** | All v1 commands (`device.info`, `avatar.set`, `anim.play`, `card.show/clear`, `frame.push`, `rgb.set`, `asset.*`, `config.*`, `system.factory_wipe`) verified on Waveshare board. |
| **T-09** | G2C | `[Task] Build OwO Pad QMK + Vial WebHID firmware with 50ms USB_SRC_DET hot-handoff & RGB cap` | `#11` | `ready-for-agent`, `wayfinder:task` | `T-06` | **Agent** | `vial-qmk` keyboard definition compiles cleanly (`RP2040`, 3-key matrix, 6× `SK6812MINI-E` capped `≤120–150 mA`, `USB_SRC_DET` `50 ms` soft re-enum hook, `QK_BOOT` entry). |
| **T-10** | G2C | `[Task] Build 1-line installable Claude Mini-MCP server for OwO Terminal` | `#10` | `ready-for-agent`, `wayfinder:task` | `T-08` | **Agent** | `claude mcp add` one-liner installs cleanly from GitHub URL; auto-discovers USB CDC; exposes all 5 v1 tools (`set_avatar_state`, `set_ambient_rgb`, `show_status_card`, `clear_card`, `get_terminal_status`) w/ graceful unplugged fallback. |
| **T-11** | G2C | `[Task] Build GitHub Pages Web Configurator (3D Digital Twin + WebSerial Terminal + esptool-js + Vial WebHID)` | `#10` | `ready-for-agent`, `wayfinder:task` | `T-08`, `T-09` | **Agent** | Static app in `host/web/` deployed to GitHub Pages with embedded **Three.js Real-Time 3D Digital Twin** (60 FPS bidirectional mimic of `OwO Terminal S1` + `OwO Pad`, extensible to modular OwO Hub bodies: Config → Twin & Hardware for live RGB Diffuser Rim, AMOLED avatar/status-card face, brightness, and keymap tests; Hardware → Twin via `telemetry.state` @ `20–30 Hz` / Vial WebHID depressing 3D XDA keycaps `3.6 mm`, animating `DRV5032` magnetic dock/undock, rotary dial spin, and Hub body joint/touch/IMU/ToF telemetry; plus Offline Preview Mode without USB-C); `esptool-js` release flashing over `CP2102N`, Factory Wipe, and self-hosted Vial WebHID keymap tab verified. |
| **T-12** | G3 | `[Task] Execute Gate 3 MRR Audit (KiCad 10 ECAD + ME Friend .step/FreeCAD Review + Blender BVH + Validator GREEN)` | `#1` | `ready-for-human`, `wayfinder:task` | `T-04`, `T-05`, `T-06` | **Human + ME Friend** | Every Gate 3A/3B/3C checkbox signed off; Blender `cad_import_bridge.py` `.step` visual check passes; `validate_pcbway_package.py` exits `0` (`GREEN`) on both Terminal and Pad Rev A bundles. |
| **T-13** | G4 | `[Task] Order & execute Gate 4 EVT Prototype Spin (5x Rev A PCBA + MJF PA12 + SLA Rim + 1x Brass Base)` | `#1` | `ready-for-human`, `wayfinder:task` | `T-12`, `T-08`, `T-09` | **Human** | EVT hardware received (`~$250–$350`); all 12 EVT bench/RF/handoff/fit tests completed and logged with Rev A errata list. |
| **T-14** | G5 | `[Task] Apply Rev A EVT Errata to Rev B KiCad 10 / build123d Sources & pass final DVT PCBWay validation` | `#1` | `ready-for-agent`, `wayfinder:task` | `T-13` | **Agent** | All EVT findings resolved in `.kicad_sch`/`.kicad_pcb`/`build123d` `.py`/2D PDFs; `hardware/releases/v1-revB-{terminal,pad}/pcbway/` pass `validate_pcbway_package.py` `GREEN`; same-bath anodize + `+20%` single-lot AMOLED PO ready. |
| **T-15** | G5 | `[Task] Place Gate 5 DVT Gift Batch Order (10-15 units) & run ~2h final assembly + burn-in QC` | `#1` | `ready-for-human`, `wayfinder:task` | `T-14`, `T-10`, `T-11` | **Human** | Rev B PCBA, CNC 6061 same-bath shells, satin-brass bases, smoked PC rims, and single-lot AMOLEDs delivered; 10–15 units assembled w/ polarity jig, factory-wiped, and QA-verified. |

---

### 3.3 Charter One-Command Filing Blueprint (Run ONLY After User Sign-Off)

Once the user approves this roadmap, Charter can save a short script in `$OWO_TMP_DIR/file_mrr_tickets.sh` (per `RULE-050`) to update `#7`–`#11`, file `T-01`–`T-15` under `#1` (and respective parent issues `#7`–`#11`), and wire native GitHub `blocked_by` edges per `docs/agents/issue-tracker.md` in a single pass:

```bash
# Step 1 (after user sign-off): Update #7-#11 to speakerless ADR-0010 & file T-01..T-15
gh issue create --title "[Task] ..." --label "ready-for-agent,wayfinder:task" --body "Part of #<parent>..."
# Step 2: Wire native GitHub blocked_by dependencies using numeric database IDs
gh api --method POST repos/constdecimalserrno/owo-terminal/issues/<child>/dependencies/blocked_by -F issue_id=<blocker-db-id>
```

*(Per execution instructions, **zero** GitHub issues have been created or modified yet.)*
