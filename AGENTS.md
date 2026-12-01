# OwO (OwO Terminal & OwO Pad)

## Agent skills

### Issue tracker

GitHub Issues via `gh` CLI (`constdecimalserrno/owo-terminal`). See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context (`GLOSSARY.md` + `docs/adr/` at repo root). See `docs/agents/domain.md`.

## Ticket runbook

- **Deploy:** GitHub Pages for `host/web/` (`merge deploys: no`; manual/CI workflow TBD). No production deploy for hardware or firmware.
- **Deploy window & freeze:** none
- **Shared code:** `docs/PROTOCOL.md`, `hardware/BOM.md`, `docs/SPEC.md`
- **Expected outages:** none
- **Step 13 human review:** default

## Subagent execution policy

- **Charter (main chat):** Strictly for planning, design decisions, creating/updating tickets, and orchestrating subagents — never do implementation, prototyping, or research directly.
- **Unit of work:** Every unit of work must be executed by a subagent.
- **Prototypes:** Each prototype must have its own dedicated subagent (`1 prototype = 1 subagent`).
- **Research:** Each research topic or question must have its own dedicated subagent (`1 research track = 1 subagent`).

## Project context

**OwO** is an open-source desktop AI companion hardware family—**OwO Terminal S1-Audio (`V3`)** (rear-firing audio visual AI companion desktop terminal in the locked `78.0 × 67.0 × 50.0 mm` Pure `02` Slim Cyberdeck Wedge form factor per `ADR-0011`) and **OwO Pad** (matching CNC matte-black detachable `2×1` smooth-top 3-key hot-swap mechanical companion keypad, `78.0 × 40.0 × 20.0 mm`)—that snaps together into a compact `78.0 × 107.0 × 50.0 mm` desktop computer with a coplanar `Z = 4.5–6.7 mm` RGB light bar while preserving 100% backwards-compatibility with a **Wooting UwU Stealth** or any USB-C peripheral via the Terminal's rear Hub Port 1 USB-C. Built to gift-grade industrial quality and kept clean enough for open-source builders or partners to adopt and productize.

### Non-negotiable constraints

- **Locked v1 Industrial Design (`ADR-0011` — `S1-Audio V3` + `2×1` Pad):** **OwO Terminal S1-Audio (`V3`)** is **`78.0 × 67.0 × 50.0 mm`** (`20.0 mm` vertical front dock wall, continuous unbroken `35.0°` AMOLED ramp, `24.16 mm` flat smooth top crown, `6×` machined horizontal CNC flank ribs, **`2×` recessed rear `GCT USB4105-GF-A` USB-C ports at `X = ±14.0 mm, Z = 10.5 mm`**, and a sleek **rear CNC micro-dot speaker grille** at `X ∈ [-24, +24], Z ∈ [18.5, 38.5]` with `Ø1.5 mm` hex pitch `2.2 mm` and `1.5 mm` local rear web thickness). **OwO Pad** is **`78.0 × 40.0 × 20.0 mm`** (`28.6–29.0 mm` to XDA PBT keycaps, `Y_keys = -22.5 mm`, `59.0 × 19.6 mm` CNC key well, `72.0 × 34.5 mm` PCB at **`Z = 7.30–8.90 mm`** matching Terminal PCB Z-datum, rear USB-C at **`X = -27.5 mm, Z = 10.0 mm`** for `≥ 2.05 mm` aluminum web). Combined docked footprint is **`78.0 × 107.0 × 50.0 mm`**.
- **Mandatory Coplanar Plinth & RGB Light Bar (`ADR-0006` / `ADR-0011`):** Both **OwO Terminal** and **OwO Pad** lock the exact same exterior plinth stack from the desk (`Z = 0.0 mm`): `1.0 mm` recessed silicone desk gap (`Z = 0.0–1.0 mm`) → `3.5 mm` exterior satin-brass `C36000` skirt (`Z = 1.0–4.5 mm`; extra Terminal brass ballast sits strictly inside the internal base cavity with relief pockets for `Mill-Max 829` tails `Z ≤ 4.20 mm` and `-X` ESP32-S3 RF `Z ≤ 3.5 mm`) → **`2.2 mm` coplanar smoky polycarbonate Diffuser Rim (`Z = 4.5–6.7 mm`, `±0.079 / ±0.097 mm` RSS step)** forming one laser-level unbroken light bar across the docked pair.
- **Rear-Firing Factory-Sealed Audio (`ADR-0011` `V3` — ZERO DIY Acoustic Chamber):** Drop-in factory-sealed **`Same Sky CES-693118-34L200`** (`69.6 × 31.0 × 17.9 mm`, `4 Ω`, `3 W/4 W`, `F0 = 300 Hz`, PU + Paper cone, `1.0 mm` die-cut Poron/EPDM perimeter gasket against rear micro-dot grille — zero DIY chamber, zero O-rings, zero polyfill) driven by **`Analog Devices MAX98357AETE+T`** (`0 Ω` `R_GAIN` → `6 dB` = `1.61 W` `0%` clip, `300 Hz` 2nd-order firmware HPF) gated behind a **3rd shared-MPN `TI TPS2553DBVR` soft-start switch** feeding **`2× 22 µF 10 V 0805` X5R MLCCs** (zero tall electrolytic cans, `≤ 10 µF` USB VBUS hot-plug compliant) + right-angle **`JST SM02B-GHS-TB`** (`4.25 mm` mated H → `Z = 13.15 mm`).
- **Power & USB (OwO Terminal):** PC/Mac USB-C powered only (no wall supply). Internal 4-port USB 2.0 hub (`USB2514B-AEZC` / active industrial `USB2514BI-AEZG`, strapped `CFG_SEL[1:0] = 00`, `NON_REM[1:0] = 00`, `10 kΩ` pull-ups on all 4 `OCS_N`) serves all four ports: Port 1 rear downstream USB-C (`GCT USB4105-GF-A`, `TPS2553DBVR` + `USBLC6-2SC6`, compatible with Wooting UwU Stealth or any USB-C peripheral), Port 2 `ESP32-S3-WROOM-1-N16R8` native USB (`GPIO35–37` strictly `NC`), Port 3 `CP2102N-A02-GQFN24R` UART0 + DTR/RTS auto-reset (with `VBUS` divider `33.0 kΩ / 49.9 kΩ` and `VREGIN = VDD = 3V3_SYS`, `9.1 µF` nom unswitched VBUS), and Port 4 front 4-pin **Magnetic Pogo Dock** (`5V`, `D-`, `D+`, `GND`, co-lowered `Mill-Max 829-22-004-20-001101` at **`Z_pogo = 11.44 mm`**, captive blind `Ø8.0 × 3.0 mm` N52 magnets at `X = ±16.50, Z = 14.80 mm` behind `0.50 ± 0.05 mm` Al skin + `1.00 mm` Ni-plated `1018` steel bolted L-flange keeper + `3M DP420` Black, dedicated Pad `Ø4.0 × 2.0 mm` trigger at `X = +28.0, Z = 12.0 mm` → `TI DRV5032FADBZR` + 3rd shared `onsemi MMBT3904LT1G` inverter gating `TPS2553DBVR` + `USBLC6-2SC6`).
- **OwO Pad (Companion Keypad):** Matching CNC bead-blasted matte-black anodized aluminum shell + Weighted Base + coplanar `Z = 4.5–6.7 mm` RGB Diffuser Rim. Dual-mode connectivity (`RP2040` + `GigaDevice GD25Q16ESIGR` 208-mil SOP-8 matching 2nd-source `Winbond W25Q128JVSIQ` + Vial WebHID, `TPS2116DRLR` + `TS3USB221ARSER`): snap-on docked mode via rear 4-pin `Mill-Max 399-10-104-10-008000` flat gold targets at **`Z_pogo = 11.44 mm`** mating to Terminal Hub Port 4, AND standalone detached mode via its own rear `GCT USB4105-GF-A` USB-C port (`X = -27.5 mm, Z = 10.0 mm`). Uses 3× 5-pin MX hot-swap sockets (`Kailh CPG151101S11`) with Tier-1 stocked **`Cherry MX2A-G1NW`** baseline switches (100% hot-swap compatible with `TTC Silent Bluish White V2` for custom builds), matte-black XDA PBT keycaps, and `7×` dual-side `SK6812MINI-E` (`3` bottom `+Z` per-key + `4` top `-Z` underglow, capped `≤148.2 mA`).
- **Zero external controls (OwO Terminal):** No physical buttons, no rotary dial, no tally LEDs, no touchscreen on the Terminal (`ADR-0002` pure sculptural shell). Fully programmable and factory-wipeable over USB-C; internal PCB recovery pads (`GND`/`EN`/`GPIO0`) are bench-only.
- **Single modular motherboard & Tier-1 BOM:** One OwO Terminal PCB (`70.0 × 48.0 mm`, 4-layer ENIG `2U"`, `Z = 7.30–8.90 mm`) organized into decoupled sub-blocks (USB Hub/IO, MCU + `-X` `9.5 × 23.0 mm` antenna keepout, Display + rails, Rear Audio, Ambient RGB). Standard packages (`0603`, `SOIC`/`QFN`/`SOT-23`) and high-stock Tier-1 vendors (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `Same Sky`, `ST`, `Hirose`, `Mill-Max`, `GCT`, `TDK`, `Cherry`) sourceable 3+ years out (`TDK SPM4020T-3R3M-LR` `3.3 µH` buck inductor).
- **Display (`ADR-0011`):** `2.41"` 600×450 (4:3) `BOE B024JMV-N50-6DP0` `RM690B0` QSPI AMOLED (Tier-1 Mouser 2nd-source **`American Bright LED AB-J240-A800R`**, Path B two-tier stepped CNC pocket `0.83 ± 0.03 mm` + `0.45 mm` Poron → `±0.052 mm` RSS flushness, `TI LM27762DSSR` + `TPS7A2033PDBVR` + `Hirose FH35C-45S-0.3SHW(50)` w/ `0.10 mm` stencil, touch unconnected).
- **Addressable RGB underglow:** Terminal uses `6× SK6812MINI-E` (`≤150–200 mA` cap) and Pad uses `7×` dual-side `SK6812MINI-E` (`≤148.2 mA` cap), each driven via a `TI SN74LV1T34DBVR` 3.3V→5V level shifter and diffused through the coplanar `Z = 4.5–6.7 mm` smoky polycarbonate **Diffuser Rim** harmonizing across OwO Terminal, OwO Pad, and Wooting UwU Stealth.
- **Web Configurator & Mini MCP:** Wooting-style no-install Web Configurator hosted on GitHub Pages for both OwO Terminal (WebSerial: avatars, status cards, Foley clips, RGB, flashing, Factory Wipe) and OwO Pad (Vial WebHID keymaps, macros, RGB sync — never host a web server or captive portal on either device). Mini MCP server installs via a single Claude command pointing at a GitHub URL.
- **Toolchain & licenses:** Autodesk Fusion 360 + Fusion Electronics (`groundplane-studio/fusion-electronics-mcp`, `AutodeskFusion360/FusionMCPSample`) targeting PCBWay (CNC bead-blasted matte-black anodized aluminum + CNC brass/stainless weighted base; MJF PA12 for early prototypes). All ECAD/MCAD lives in one unified Fusion project named **`OwO`** (`Libraries/`, `OwO Terminal/`, `OwO Pad/`, `System Assembly/`). Commit native `.fsch`/`.fbrd`/`.f3d` alongside `.step` and PCBWay Gerber/BOM/CPL. Hardware: `CERN-OHL-P-2.0`; software/firmware: `MIT`.

### Schematic & PCB Layout Guiding Rules

Every schematic, custom part, and 4-layer PCB layout (`OwO Terminal` & `OwO Pad`) MUST follow these seven mandatory rules (full craft guide & primary-source citations in `docs/research/pcb-routing-best-practices.md`):

1. **Local bulk + high-frequency decoupling:** Place a **`1 µF`–`10 µF` capacitor** right next to every IC and IO power entry pin (alongside **`100 nF`** high-frequency bypass where the datasheet specifies), routing power *through* the capacitor pad into the pin with short, low-inductance `GND` vias. Keep Terminal unswitched upstream `VBUS` strictly **`≤ 10 µF`** (`9.1 µF` nominal, USB 2.0 §7.2.4.1 / `ADR-0011`)—place larger downstream bulk caps (`MAX98357A` `2× 22 µF`, downstream USB-C/Pogo rails, `3V3`/`±3.6 V`) strictly behind `TPS2553DBVR` soft-start switches, the buck, or LDOs.
2. **Straight, clean signal routing:** Route signals in straight, deliberate lines—minimize bends, jogs, and gratuitous meandering, and align parallel buses (`DISPLAY_QSPI_*`, `AUDIO_I2S_*`, `FLASH_QSPI_*`, `USB2_*`) cleanly.
3. **Zero `90°` right-angle bends:** Strictly **no `90°` corners** on ANY PCB trace (both signal and power). Use `45°` miters/bends (or smooth arcs) only, with zero acute (`< 90°`) acid traps or unchamfered `90°` T-junctions.
4. **Strict 3-stage routing order:**
   - **Stage 1 — Power planes, return paths & decoupling first:** Lock the unbroken `L2` `GND` reference plane, `L3` power zones (`+5V`, `+3V3_SYSTEM`, `±3.6 V` display, `+5V` audio) + `GND` fill, local `1–10 µF` + `100 nF` decoupling, and return vias BEFORE routing any signals.
   - **Stage 2 — High-frequency & sensitive signals second:** Route `90 Ω` USB 2.0 differential pairs (`0.24/0.15 mm` on L1, zero ESD stubs), `24 MHz`/`12 MHz` crystal loops, `40–80 MHz` `RM690B0` & `RP2040` QSPI buses, `TPS562201`/`LM27762` switching hot-loops, and `MAX98357A` I2S + Class-D speaker traces while straight L1 corridors and `L2 GND` are unobstructed.
   - **Stage 3 — External / low-speed IOs & GPIOs last:** Route `DRV5032` Hall detect, `TPS2553` enables/faults, `SK6812MINI-E` RGB data, MX switch matrix, `CP2102N` UART0/auto-reset, and bench recovery pads last around the locked power and high-speed arteries.
5. **Verbose, plain-English naming everywhere (`RULE-029`):** Name schematics, sheets, sub-blocks, nets, library symbols/devices, test points, and silkscreen labels verbosely (e.g., `AUDIO_AMPLIFIER_ENABLE`, `POGO_DOCK_HALL_DETECT_N`, `USB_DOWNSTREAM_PORT1_OVERCURRENT_N`, `DISPLAY_QSPI_CLOCK`—never cryptic shorthand like `AMP_EN`, `HDET`, `OCS1`, `LCD_CLK`). Keep short forms only for universal standards (`USB`, `GND`, `I2S`, `QSPI`, `UART`, `3V3`, `5V`) or official IC pin names.
6. **Project-dedicated custom parts library (`OwO-Custom-Parts.flbr`):** Keep ALL parts for both boards in one project-owned library **`OwO-Custom-Parts.flbr`** (`OwO/Libraries/` in Fusion, committed under `hardware/ecad/libraries/`), custom-built and verified pin-for-pin against official datasheets (symbol, land pattern, paste, 3D STEP). **Do NOT use generic off-the-shelf or community library parts** (`GPLIB_*`, generic EAGLE, EasyEDA community footprints) unless provided directly by the official part manufacturer and verified pin-for-pin.
7. **Datasheet reference schematics + aggressive passive BOM consolidation (R/C/L):** Always start from each IC's official datasheet reference schematic (including recommended decoupling and support networks alongside Rule 1). Across BOTH **OwO Terminal** and **OwO Pad**, consolidate resistor, capacitor, and inductor values to the **minimum possible number of unique BOM SKUs / PCBA feeder reels**—snap non-critical pull-ups, pull-downs, RC timers, LED resistors, and bulk/bypass caps to shared standard values (e.g., reuse an existing `10 kΩ` or `4.0 kΩ` instead of adding a one-off `4.1 kΩ`). Only add a unique `1%` value where a datasheet mandates an exact set-point (`USB-C CC 5.1 kΩ`, `USB2514B RBIAS 12.0 kΩ 1%`, `TPS562201` / `LM27762` / `TPS2116` feedback dividers, `TPS2553` `R_ILIM`), picking standard E24/E96 ratios that reuse existing BOM values whenever the resulting voltage or current stays within spec.

### Pointers

- Full locked v2.1 hardware, enclosure, audio, firmware, protocol, WebSerial, and MCP requirements: `docs/SPEC.md`.
- Part selection, verified MPNs, and `V3` unit cost budget (`$112.29` Terminal / `$44.07` Pad = `$156.36` pair @ qty 10–25; `$85.60` / `$30.48` = `$116.08` @ qty 100): `hardware/BOM.md`.
- Schematic, custom-library, and 4-layer PCB routing craft guide (`OwO Terminal V3` & `OwO Pad`): `docs/research/pcb-routing-best-practices.md`.
- PCBWay turnkey packaging workflow (Gerbers/BOM/CPL, CNC/MJF bundles, validation, optional Partner API quote): `.claude/skills/pcbway-package/SKILL.md`.
- Architectural trade-offs and locked ADRs (`ADR-0011` active v1 hardware form factor & P0 locks): `docs/adr/`.
- Canonical project terminology: `GLOSSARY.md`.
