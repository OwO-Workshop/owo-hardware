# OwO — OwO Terminal & OwO Pad

Open-source visual & audio AI companion desktop hardware family consisting of **OwO Terminal S1-Audio (`V3`)** (`78.0 × 67.0 × 50.0 mm` Pure `02` Slim Cyberdeck Wedge with `2.41"` AMOLED and rear-firing factory-sealed `300 Hz` micro-speaker) and **OwO Pad** (matching CNC matte-black detachable `2×1` smooth-top 3-key hot-swap mechanical companion keypad, `78.0 × 40.0 × 20.0 mm`). **OwO Pad** snaps flush onto the front of **OwO Terminal** via a zero-cable magnetic USB pogo dock to form a compact **`78.0 × 107.0 × 50.0 mm`** desktop unit with a continuous coplanar **`Z = 4.5–6.7 mm` RGB light bar**—or detaches anywhere on the desk over its own rear USB-C port—while **OwO Terminal**'s rear Hub Port 1 USB-C remains 100% backwards-compatible with a **Wooting UwU Stealth** or any standard USB-C peripheral.

Engineered to gift-grade industrial quality per [`ADR-0011`](docs/adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md) and [`ADR-0012`](docs/adr/0012-5pin-resistive-pogo-dock-id.md)—CNC bead-blasted matte-black anodized 6061 aluminum (`6×` machined flank ribs, unbroken `35.0°` display ramp, sleek rear CNC micro-dot speaker grille, zero external buttons/dial/tally LEDs), `3.5 mm` satin-brass weighted base skirts (with internal Terminal ballast), coplanar `2.2 mm` smoky polycarbonate RGB diffuser rims (`Z = 4.5–6.7 mm`), a crisp `2.41"` 4:3 AMOLED, factory-sealed `Same Sky CES-693118-34L200` rear audio (`300 Hz`), and 5-pin MX hot-swap switches (`Cherry MX2A-G1NA` Tier-1 baseline, 100% hot-swap compatible with `TTC Silent Bluish White V2`, plus matte-black XDA PBT keycaps).

## Architecture at a glance

```text
Host PC/Mac (USB-C, power + data)
 └─ OwO Terminal S1-Audio V3 (78×67×50 mm) — Microchip USB2514B-AEZC (4-port USB 2.0 Hub)
     ├─ Port 1 → Rear USB-C (GCT USB4105) → Wooting UwU Stealth / USB-C peripheral (TPS2553DBVR + USBLC6-2SC6)
     ├─ Port 2 → ESP32-S3-WROOM-1-N16R8 Native USB (CDC / WebSerial / JTAG)
     ├─ Port 3 → Silicon Labs CP2102N-A02-GQFN24R → UART0 + DTR/RTS Auto-Reset (unbrickable flash/wipe)
     └─ Port 4 → Front 5-pin Magnetic Pogo Dock (Z_pogo=10.17 mm, Mill-Max 829-22-005; TPS2553DBVR + USBLC6-2SC6 + resistive POGO_DOCK_ID ADC)
                  └─ OwO Pad (78×40×20 mm; snap-on zero-cable dock w/ 10 kΩ ID→GND or detached via rear USB-C at X=-27.5 mm)
                      ├─ RP2040 + GD25Q16ESIGR (208-mil) + Vial WebHID + TI TPS2116DRLR / TS3USB221ARSER mux
                      ├─ 3× 5-pin MX hot-swap (Kailh CPG151101S11) + Cherry MX2A-G1NA (TTC Silent BW V2 compatible)
                      └─ Matching CNC matte-black shell + 3.5 mm Brass Skirt + Coplanar Z = 4.5–6.7 mm RGB (7× SK6812MINI-E)

ESP32-S3-WROOM-1-N16R8 (16 MB Flash / 8 MB Octal PSRAM; GPIO35–37 NC)
 ├─ QSPI → 2.41" 600×450 (4:3) BOE B024JMV-N50-6DP0 / AB-J240-A800R RM690B0 AMOLED (311 PPI, touch unconnected)
 ├─ I2S  → ADI MAX98357AETE+T (6 dB, 3rd TPS2553DBVR soft-start, 2× 22 µF MLCC, JST SM02B-GHS-TB)
 │          └─ Same Sky CES-693118-34L200 (69.6×31×17.9 mm, 4 Ω, 300 Hz) + 1.0 mm Poron gasket → Rear micro-dot grille
 └─ RMT  → TI SN74LV1T34DBVR (3.3V→5V) → 6× SK6812MINI-E Ambient RGB (≤150–200 mA cap, Z = 4.5–6.7 mm Rim)
```

- **Locked `S1-Audio (V3)` cyberdeck (`ADR-0011` + `ADR-0012`):** `78.0 × 67.0 × 50.0 mm` Terminal + `78.0 × 40.0 × 20.0 mm` `OwO Pad` = **`78.0 × 107.0 × 50.0 mm`** docked, **`$113.43`** Terminal / **`$44.36`** Pad (**`$157.79`** pair) @ qty 10–25 and **`$86.50`** / **`$30.72`** (**`$117.22`** pair) @ qty 100, with drop-in factory-sealed `300 Hz` rear audio (zero DIY acoustic chamber, zero O-rings, zero tall electrolytic cans).
- **Zero external controls (OwO Terminal):** No buttons, no rotary dial, no tally LEDs, no touchscreen, no wall power brick. Plug into USB-C and go; completely programmable and factory-wipeable over USB.
- **Snap-on or standalone OwO Pad:** Snaps magnetically onto OwO Terminal's front Hub Port 4 (**5-pin** `Mill-Max 829-22-005` / `399-10-105` at `Z_pogo = 10.17 mm` contact centerline, resistive `10 kΩ` `POGO_DOCK_ID` ADC window `1.35–1.95 V` with zero Hall sensor, captive blind `Ø8×3 mm` N52 + bolted `1018` steel keeper, zero pop-out) with a laser-level coplanar `Z = 4.5–6.7 mm` RGB light bar, detaches to run standalone via its rear USB-C port (`X = -27.5 mm`), and uses 5-pin MX hot-swap sockets (`Kailh CPG151101S11`).
- **Single modular motherboard & Black & Gold PCBs:** One `70.0 × 48.0 mm` OwO Terminal PCB (`Z = 7.30–8.90 mm`) with decoupled schematic/layout sub-blocks and Tier-1, 3+ year longevity parts (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `Same Sky`, `ST`, `Hirose`, `Mill-Max`, `GCT`, `TDK`, `Cherry`) fabricated via PCBWay — all OwO FR-4 boards (Terminal V3 Single Motherboard, OwO Pad 4-layer PCB, and OwO Pad `1.5 mm` FR-4 switch plate) lock **Matte Black LPI solder mask + ENIG `2U"` immersion gold + White silkscreen** (with optional DRC-safe exposed-ENIG gold branding accents).
- **No-install Web Configurator (`OwO Studio`):** Wooting-style zero-network static web app ([`host/web/`](host/web/README.md)) on GitHub Pages with strict CSP (`connect-src 'none'`), self-hosted OFL-1.1 webfonts (`< 30 kB`), and zero third-party CDNs to configure **OwO Terminal** (WebSerial: avatars, status cards, Foley clips, Ambient RGB, optional Wi-Fi, local `.bin` firmware flashing, 1-click Factory Wipe) and **OwO Pad** (Vial WebHID keymaps, macros, RGB sync)—never an on-device web server.
- **Optional macOS Companion (`OwO Helper`):** Lightweight, zero-network Apple Silicon (`arm64-apple-macos15`) menu-bar app in [`host/helper-macos/`](host/helper-macos/README.md) ([`ADR-0013`](docs/adr/0013-owo-helper-macos-companion.md)) for OS-level global hotkeys (`F13` **OwO Mux**-first Hop with iTerm2/Ghostty fallback, `F16`–`F18` agent-agnostic script macros in `~/.config/owo/actions.json`)—strictly optional, never replacing the Web Configurator.
- **Universal MCP Server (`@owo-workshop/mcp`):** Open USB serial protocol plus an agent-agnostic stdio MCP server ([`host/mcp/`](host/mcp/README.md)) for **Claude Code**, **Antigravity (`agy`)**, **OpenAI Codex CLI**, **OpenCode**, **Cursor**, **Windsurf**, **Zed**, **Goose**, or any MCP client so AI sessions can drive avatar states, status cards, Foley clips, and Ambient RGB directly with zero vendor lock-in.

## Repository layout

```text
owo-terminal/
├── hardware/       # 100% FOSS CAD/ECAD: build123d (.py/.step/2D PDFs), KiCad 10 (.kicad_sch/.kicad_pcb), Blender 5.2.1 LTS, PCBWay packs, BOM.md, datasheets/
├── firmware/       # ESP32-S3 OwO Terminal firmware & RP2040 OwO Pad Vial-QMK firmware
├── host/           # Mini MCP server, Wire Protocol lib, GitHub Pages Web Configurator (OwO Studio), macOS companion (OwO Helper)
├── docs/           # SPEC.md (v2.2 Locked), architecture decision records (adr/), mfg-prep/, research notes, agent docs
├── GLOSSARY.md     # Canonical domain terminology
├── CONTRIBUTING.md # No-CLA (Inbound = Outbound) contribution guide
├── SECURITY.md     # Vulnerability reporting & threat scope
├── TRADEMARK.md    # Model Trademark Guidelines & non-affiliation policy
├── LICENSE         # Apache-2.0 (software, firmware, host tooling, docs)
└── LICENSE-HARDWARE # Full CERN-OHL-P-2.0 (hardware schematics, PCBs, CAD, BOMs)
```

## Documentation

- [Locked Hardware Technical Specification (v2.2)](docs/SPEC.md)
- [ADR-0011: OwO Terminal S1-Audio (V3) & Verified P0 Hardware Locks](docs/adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md)
- [ADR-0012: 5-Pin Resistive `POGO_DOCK_ID` Magnetic Pogo Dock](docs/adr/0012-5pin-resistive-pogo-dock-id.md)
- [ADR-0013: Optional macOS Companion App (`OwO Helper`) Reconciled with ADR-0004](docs/adr/0013-owo-helper-macos-companion.md)
- [ADR-0014: 100% FOSS Hardware Toolchain (`build123d` + KiCad 10 + Blender 5.2.1 LTS)](docs/adr/0014-foss-build123d-kicad-blender-hardware-toolchain.md)
- [OwO Helper (`host/helper-macos/`)](host/helper-macos/README.md)
- [OwO Studio Web Configurator (`host/web/`)](host/web/README.md)
- [Universal MCP Server (`@owo-workshop/mcp`)](host/mcp/README.md)
- [OwO Pad `pid.codes` USB PID Registration](docs/pid-codes-registration.md)
- [Bill of Materials](hardware/BOM.md)
- [Verified Component Datasheets](hardware/datasheets/README.md)
- [Glossary](GLOSSARY.md)
- [Architecture Decision Records](docs/adr/)

## Licenses & Governance

- **Software & Firmware** (`firmware/`, `host/`, scripts, docs): [Apache License 2.0 (`Apache-2.0`)](LICENSE)
- **Hardware** (`hardware/`): [CERN Open Hardware Licence Version 2 - Permissive (`CERN-OHL-P-2.0`)](LICENSE-HARDWARE)
- **OwO Pad QMK/Vial `.uf2` Binaries**: Compiled binaries link against upstream `GPL-2.0-or-later` QMK/Vial firmware; see [`firmware/owo-pad/NOTICE-GPLv2.md`](firmware/owo-pad/NOTICE-GPLv2.md) for GPL compliance and Corresponding Source instructions.
- **Governance:** [Contributing (No CLA — Inbound = Outbound)](CONTRIBUTING.md) · [Security Policy](SECURITY.md) · [Trademark Policy](TRADEMARK.md)
