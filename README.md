# OwO Hardware — OwO Terminal & OwO Pad

<p>
  <img src=".owo-spec/assets/product-icons/svg/owo-terminal.svg" alt="OwO Terminal" width="56" height="56" />
  <img src=".owo-spec/assets/product-icons/svg/owo-pad.svg" alt="OwO Pad" width="56" height="56" />
</p>

[![100% FOSS Toolchain](https://img.shields.io/badge/100%25_FOSS_CAD/ECAD-build123d_+_KiCad_10_+_Blender_5.2.1-56D364?style=flat-square&labelColor=17191D)](docs/adr/0014-foss-build123d-kicad-blender-hardware-toolchain.md)
[![Host & MCUs](https://img.shields.io/badge/Apple_Silicon_Host-ESP32--S3_%C2%B7_RP2040-C8A86B?style=flat-square&labelColor=17191D)](.owo-spec/CHARTER.md)
[![Zero-Network Core](https://img.shields.io/badge/Zero--Network-Core-39C5CF?style=flat-square&labelColor=17191D)](.owo-spec/policies/security.md)
[![Licenses](https://img.shields.io/badge/License-Apache--2.0_+_CERN--OHL--P--2.0-7C5CFF?style=flat-square&labelColor=17191D)](LICENSE)

Open-source CNC aluminum and satin-brass desk companion (**OwO Terminal** `S1-Audio V3`), snap-on 3-key hot-swap mechanical keypad (**OwO Pad**), and `owo ui hardware` configurator (with zero-install static web demo/recovery fallback in `host/web/`) - Layer 2 of **[The OwO Line](https://constdecimalserrno.dev/owo/)**. For optional macOS global hotkeys (`F13` Hop + `F16`–`F18` Macros), pair with the standalone **[OwO Macros](https://github.com/OwO-Workshop/owo-macros)** companion (`OwO Macros.app`, `owo ui macros`).

> Works with any CLI or MCP coding agent - Claude Code, Codex, Antigravity, OpenCode, Goose, Cursor, Aider, or your own scripts. Free and open source forever, zero telemetry, zero vendor lock-in.

**100% FOSS local Apple Silicon CAD/ECAD (`ADR-0014`):** Every enclosure, 4-layer `90 Ω` PCB, docked interference check, 2D CNC drawing, and 3D Digital Twin asset is built locally on Apple Silicon using **`build123d`** + **`KiCad 10` (`kicad-cli`)** + **`Blender 5.2.1 LTS`** — zero Autodesk Fusion 360, zero EAGLE, and zero cloud URNs. Host companion software targets **Apple Silicon M-series Macs (`aarch64-apple-darwin`)** with a **Zero-Network Core** (strict CSP `connect-src 'none'`, self-hosted OFL-1.1 fonts `< 30 kB`, no cloud accounts, no on-device HTTP server or Wi-Fi captive portal), while onboard hardware MCUs run open firmware on **`ESP32-S3`** (`OwO Terminal`) and **`RP2040`** / QMK-Vial (`OwO Pad`).

## The OwO Line

Every tool in **[The OwO Line](https://constdecimalserrno.dev/owo/)** works standalone with zero lock-in and shares one visual language, charter, and security contract.

| Layer | Product(s) | Repository | What it does |
|---|---|---|---|
| **Common Hub** | **OwO Spec** | [`OwO-Workshop/owo-spec`](https://github.com/OwO-Workshop/owo-spec) | Master charter, security & Apple Silicon policies, product design docs, JSON Schemas (`schemas/v1/`), Brand Kit, tokens |
| **Layer 0** | **OwO Harness & OwO Monitor** | [`OwO-Workshop/owo-harness`](https://github.com/OwO-Workshop/owo-harness) | Agent-agnostic rules, skills, guides, status line, browser control panel, and native Apple Silicon Rust TUI keep-awake dashboard |
| **Layer 1 (Control)** | **OwO Control**, `owo` CLI/TUI & `owo mcp` | [`OwO-Workshop/owo-control`](https://github.com/OwO-Workshop/owo-control) | Control plane & `owo ui <product>` launcher, `owo-config-core`, standalone zero-network `owo mcp` router, `owo-hw-broker`, 3-zone verified installer |
| **Layer 1 (Cockpit)** | **OwO Mux & OwO Buddy** | [`OwO-Workshop/owo-mux`](https://github.com/OwO-Workshop/owo-mux) | Native Apple Silicon Rust/GPUI Metal multiplexer for parallel local & remote SSH agent sessions with clean-room 2-color pixel companions |
| **Layer 1 (Voice)** | **OwO Speak** | [`OwO-Workshop/owo-speak`](https://github.com/OwO-Workshop/owo-speak) | Native Apple Silicon zero-network local dictation and encrypted `.owoe` raw meeting transcription |
| **Layer 2 (Hardware)** | **OwO Terminal & OwO Pad** *(this repo)* | **[`OwO-Workshop/owo-hardware`](https://github.com/OwO-Workshop/owo-hardware)** | **100% FOSS (`build123d` + `KiCad 10` + `Blender 5.2.1 LTS`) CNC aluminum/brass AMOLED/audio companion (`ESP32-S3`), snap-on 3-key hot-swap keypad (`RP2040`/QMK), and `owo ui hardware` + static web configurator fallback** |
| **Layer 2 (Dev)** | **OwO Macros** | [`OwO-Workshop/owo-macros`](https://github.com/OwO-Workshop/owo-macros) | Optional headless Apple Silicon macOS global-hotkey & macro daemon (`OwO Macros.app`, `brew install --cask owo-macros`, configured via `owo ui macros`) for `OwO Pad` `F13` Hop + `F16`–`F18` Macros |
| **Layer 2 (Maker)** | **OwO Maker** | [`OwO-Workshop/owo-maker`](https://github.com/OwO-Workshop/owo-maker) | Local-only `ADR-0014` `build123d` MCAD, `KiCad 10` ECAD, `Blender` & offline PCBWay/DFM daemon (`libexec/owo-maker`, `owo maker ...`, `owo ui maker`, `owo_maker_*` MCP) |
| **Layer 2 (Maker)** | **OwO Print** | [`OwO-Workshop/owo-print`](https://github.com/OwO-Workshop/owo-print) | Lean standalone LAN-only 3D printer control & headless slicing daemon (`libexec/owo-printd`, `owo print ...`, `owo ui print`, `owo_print_*` MCP) |

## Works with Any Agent

OwO Terminal exposes an open COBS + CRC-16 USB CDC Wire Protocol v1 (`host/protocol/`) managed on macOS by `owo-hw-broker` + `owod` through the One-CLI surface:
- **CLI (`owo hardware <action>`):** Schema-driven commands resolved via `owod` (`abilities.get` -> `command.invoke`), including `owo hardware get-terminal-status`, `owo hardware set-avatar-state`, `owo hardware set-ambient-rgb`, `owo hardware play-foley`, `owo hardware show-status-card`, and `owo hardware clear-card`.
- **UI (`owo ui hardware`):** Local WebView configurator (`terminal` and `pad` routes) backed by `owo-hw-broker`, with `host/web/` as the public interactive demo and non-Mac browser recovery fallback.
- **MCP (`owo mcp --service hardware` / `owo mcp --profile hardware`):** Agent-agnostic stdio MCP routing through [`OwO Control`](https://github.com/OwO-Workshop/owo-control).
- **Default-Open Policy & Opt-In Approvals (`RULE-036`):** `hardware` defaults to `allow` (full agent-user parity including `espflash`, `system_factory_wipe`, and Vial EEPROM writes: `vial_set_keymap`, `vial_set_macro_buffer`, `vial_reset_eeprom`) unless explicitly restricted via `prompt-user` (Micro-Approval Cards in `owo ui approve`) or `deny` in `~/.config/owo/mcp-policy.toml`.

OwO Pad sends standard USB HID keys (`Right Ctrl` Talk, `F13` Hop, `Return` Confirm, `F16`–`F18` Macros) that optionally pair with standalone **[OwO Macros](https://github.com/OwO-Workshop/owo-macros)** (`OwO Macros.app`). Agent configs are optional examples — never hard lock-in.

| Agent | OwO Terminal (AMOLED / Audio / RGB) | OwO Pad & OwO Macros (Talk / Hop / Confirm / Macros) |
|---|---|---|
| **Claude Code** | `owo mcp --service hardware` (or `--profile hardware`) | Works directly via USB HID + [`OwO Macros`](https://github.com/OwO-Workshop/owo-macros) (`OwO Mux` or iTerm2/Ghostty) |
| **Codex** | `owo mcp --service hardware` (`config.toml` example) | Works directly via USB HID + `OwO Macros` |
| **Antigravity (`agy`)** | `owo mcp --service hardware` | Works directly via USB HID + `OwO Macros` |
| **OpenCode** | `owo mcp --service hardware` | Works directly via USB HID + `OwO Macros` |
| **Goose** | `owo mcp --service hardware` | Works directly via USB HID + `OwO Macros` |
| **Cursor** | `owo mcp --service hardware` | Works directly via USB HID + `OwO Macros` |
| **Aider** | `owo hardware <action>` CLI / Wire Protocol v1 shell scripts | Works directly via USB HID + `OwO Macros` |
| **Any CLI / MCP / Shell** | `owo hardware <action>`, `owo mcp --service hardware`, or Wire Protocol v1 (`VID 0x303A`) | Pure USB HID keypad (`RP2040` QMK/Vial) + `~/.config/owo/macros.toml` scripts via `OwO Macros` |

## Industrial Design & Hardware Overview

**OwO Terminal S1-Audio (`V3`)** (`78.0 × 67.0 × 50.0 mm` Pure `02` Slim Cyberdeck Wedge with `2.41"` AMOLED and rear-firing factory-sealed `300 Hz` micro-speaker) and **OwO Pad** (matching CNC matte-black detachable `2×1` smooth-top 3-key hot-swap mechanical companion keypad, `78.0 × 40.0 × 20.0 mm`) snap flush together via a zero-cable magnetic USB pogo dock into a **`78.0 × 107.0 × 50.0 mm`** desktop monolith with a continuous coplanar **`Z = 4.5–6.7 mm` RGB light bar** - or **OwO Pad** detaches anywhere on the desk over its own rear USB-C port - while **OwO Terminal**'s rear Hub Port 1 USB-C remains 100% backwards-compatible with a **Wooting UwU Stealth** or any standard USB-C peripheral.

Engineered to gift-grade industrial quality per [`ADR-0011`](docs/adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md) and [`ADR-0012`](docs/adr/0012-5pin-resistive-pogo-dock-id.md): CNC bead-blasted matte-black anodized 6061 aluminum (`6×` machined flank ribs, unbroken `35.0°` display ramp, rear CNC micro-dot speaker grille, zero external buttons/dial/tally LEDs), `3.5 mm` satin-brass weighted base skirts (with internal Terminal ballast), coplanar `2.2 mm` smoky polycarbonate RGB diffuser rims (`Z = 4.5–6.7 mm`), a crisp `2.41"` 4:3 AMOLED, factory-sealed `Same Sky CES-693118-34L200` rear audio (`300 Hz`), and 5-pin MX hot-swap switches (`Cherry MX2A-G1NB` Tier-1 baseline, 100% hot-swap compatible with `TTC Silent Bluish White V2`, plus matte-black XDA PBT keycaps).

## Architecture at a Glance

```text
Host Apple Silicon Mac (USB-C, power + data)
 └─ OwO Terminal S1-Audio V3 (78×67×50 mm) — Microchip USB2514B-AEZC (4-port USB 2.0 Hub)
     ├─ Port 1 → Rear USB-C (GCT USB4105) → Wooting UwU Stealth / USB-C peripheral (TPS2553DBVR + USBLC6-2SC6)
     ├─ Port 2 → ESP32-S3-WROOM-1-N16R8 Native USB (CDC / WebSerial / JTAG)
     ├─ Port 3 → Silicon Labs CP2102N-A02-GQFN24R → UART0 + DTR/RTS Auto-Reset (unbrickable flash/wipe)
     └─ Port 4 → Front 5-pin Magnetic Pogo Dock (Z_pogo=10.17 mm, Mill-Max 829-22-005; TPS2553DBVR + USBLC6-2SC6 + resistive POGO_DOCK_ID ADC)
                  └─ OwO Pad (78×40×20 mm; snap-on zero-cable dock w/ 10 kΩ ID→GND or detached via rear USB-C at X=-27.5 mm)
                      ├─ RP2040 + GD25Q16ESIGR (208-mil) + Vial WebHID + TI TPS2116DRLR / TS3USB221ARSER mux
                      ├─ 3× 5-pin MX hot-swap (Kailh CPG151101S11) + Cherry MX2A-G1NB (TTC Silent BW V2 compatible)
                      └─ Matching CNC matte-black shell + 3.5 mm Brass Skirt + Coplanar Z = 4.5–6.7 mm RGB (7× SK6812MINI-E)

ESP32-S3-WROOM-1-N16R8 (16 MB Flash / 8 MB Octal PSRAM; GPIO35–37 NC)
 ├─ QSPI → 2.41" 600×450 (4:3) BOE B024JMV-N50-6DP0 / AB-J240-A800R RM690B0 AMOLED (311 PPI, touch unconnected)
 ├─ I2S  → ADI MAX98357AETE+T (6 dB, 3rd TPS2553DBVR soft-start, 2× 22 µF MLCC, JST SM02B-GHS-TB)
 │          └─ Same Sky CES-693118-34L200 (69.6×31×17.9 mm, 4 Ω, 300 Hz) + 1.0 mm Poron gasket → Rear micro-dot grille
 └─ RMT  → TI SN74LV1T34DBVR (3.3V→5V) → 6× SK6812MINI-E Ambient RGB (≤150–200 mA cap, Z = 4.5–6.7 mm Rim)
```

- **Locked `S1-Audio (V3)` cyberdeck (`ADR-0011` + `ADR-0012`):** `78.0 × 67.0 × 50.0 mm` Terminal + `78.0 × 40.0 × 20.0 mm` **OwO Pad** = **`78.0 × 107.0 × 50.0 mm`** docked, **`$113.43`** Terminal / **`$44.36`** Pad (**`$157.79`** pair) @ qty 10–25 and **`$86.50`** / **`$30.72`** (**`$117.22`** pair) @ qty 100, with drop-in factory-sealed `300 Hz` rear audio (zero DIY acoustic chamber, zero O-rings, zero tall electrolytic cans).
- **100% FOSS CAD/ECAD (`ADR-0014`):** Parametric `build123d` Python B-Rep enclosures with automated `±0.001 mm` STEP regression tests, OCCT `.intersect() == 0` docked assembly interference verification, headless `KiCad 10` (`kicad-cli`) ERC/DRC/Gerbers/3D STEP export, and `Blender 5.2.1 LTS` studio renders & `.glb` Digital Twin assets.
- **Zero external controls (OwO Terminal):** No buttons, no rotary dial, no tally LEDs, no touchscreen, no wall power brick. Plug into USB-C and go; completely programmable and factory-wipeable over USB.
- **Snap-on or standalone OwO Pad:** Snaps magnetically onto OwO Terminal's front Hub Port 4 (**5-pin** `Mill-Max 829-22-005` / `399-10-105` at `Z_pogo = 10.17 mm` contact centerline, resistive `10 kΩ` `POGO_DOCK_ID` ADC window `1.35–1.95 V` with zero Hall sensor, captive blind `Ø8×3 mm` N52 + bolted `1018` steel keeper, zero pop-out) with a laser-level coplanar `Z = 4.5–6.7 mm` RGB light bar, detaches to run standalone via its rear USB-C port (`X = -27.5 mm`), and uses 5-pin MX hot-swap sockets (`Kailh CPG151101S11`).
- **Single modular motherboard & Black & Gold PCBs:** One `70.0 × 48.0 mm` OwO Terminal PCB (`Z = 7.30–8.90 mm`) with decoupled schematic/layout sub-blocks and Tier-1, 3+ year longevity parts (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `Same Sky`, `ST`, `Hirose`, `Mill-Max`, `GCT`, `TDK`, `Cherry`) fabricated via PCBWay — all OwO FR-4 boards (Terminal V3 Single Motherboard, OwO Pad 4-layer PCB, and OwO Pad `1.5 mm` FR-4 switch plate) lock **Matte Black LPI solder mask + ENIG `2U"` immersion gold + White silkscreen**.
- **Hardware Configurator (`owo ui hardware` + Static Web Fallback):** Primary local WebView configuration runs on demand via `owo ui hardware` (served by [`OwO Control`](https://github.com/OwO-Workshop/owo-control) and backed by `owo-hw-broker`), paired with a zero-network static web app ([`host/web/`](host/web/README.md)) on GitHub Pages with strict CSP (`connect-src 'none'`), self-hosted OFL-1.1 webfonts (`< 30 kB`), and zero third-party CDNs as the public interactive demo and non-Mac recovery fallback for **OwO Terminal** (WebSerial: avatars, status cards, Foley clips, Ambient RGB, optional Wi-Fi, local `.bin` firmware flashing, 1-click Factory Wipe) and **OwO Pad** (Vial WebHID keymaps, macros, RGB sync) - never an on-device web server.
- **Optional Standalone macOS Companion ([`OwO Macros`](https://github.com/OwO-Workshop/owo-macros)):** Standalone Apple Silicon (`arm64-apple-macos15`) headless `LSUIElement` daemon (`OwO Macros.app`, installable via `brew install --cask owo-macros`, configured via `owo ui macros`) for OS-level global hotkeys (`F13` **OwO Mux**-first Hop with iTerm2/Ghostty fallback, `F16`–`F18` agent-agnostic macros in `~/.config/owo/macros.toml`) — strictly optional, never replacing the configurator.
- **One-CLI Hardware Control & MCP ([`OwO Control`](https://github.com/OwO-Workshop/owo-control)) + External Build Tools ([`OwO Maker`](https://github.com/OwO-Workshop/owo-maker) + [`OwO Print`](https://github.com/OwO-Workshop/owo-print)):** Open USB serial protocol paired with `owo-hw-broker` + `owod` for `owo hardware <action>`, `owo ui hardware` (`terminal` / `pad`), and zero-network stdio MCP (`owo mcp --service hardware` / `owo mcp --profile hardware`) defaulting to `allow` (full agent-user parity including `espflash`, `system_factory_wipe`, and Vial EEPROM writes) unless explicitly restricted via `prompt-user` (Micro-Approval Cards in `owo ui approve`) or `deny` in `~/.config/owo/mcp-policy.toml`. Generic offline ECAD/MCAD/Blender/PCBWay compilation and verification (`ADR-0014` / `ADR-0015`) live in standalone [`OwO-Workshop/owo-maker`](https://github.com/OwO-Workshop/owo-maker), paired with [`OwO-Workshop/owo-print`](https://github.com/OwO-Workshop/owo-print) for local 3D printing and prototyping.

## Repository Layout

```text
owo-hardware/
├── .owo-spec/      # Read-only synced mirror of OwO-Workshop/owo-spec (verified by check-owo-spec.yml)
├── hardware/       # 100% FOSS CAD/ECAD: build123d (.py/.step/2D PDFs), KiCad 10 (.kicad_sch/.kicad_pcb), Blender 5.2.1 LTS, PCBWay packs, BOM.md, datasheets/
├── firmware/       # ESP32-S3 OwO Terminal firmware & RP2040 OwO Pad Vial-QMK firmware
├── host/           # Wire Protocol lib, owo ui hardware bundle, and static Web Configurator fallback
├── scripts/        # Local uninstall & verification scripts (`uninstall.sh`, `test_uninstall.sh`)
├── share/          # Drop-in component manifest (`share/owo/components/hardware.json`)
├── docs/           # SPEC.md (v2.2 Locked), architecture decision records (adr/), mfg-prep/, research notes, agent docs
├── GLOSSARY.md     # Canonical domain terminology
├── CONTRIBUTING.md # No-CLA (Inbound = Outbound) contribution guide
├── SECURITY.md     # Vulnerability reporting & threat scope
├── TRADEMARK.md    # Model Trademark Guidelines & non-affiliation policy
├── LICENSE         # Apache-2.0 (software, firmware, host tooling, docs)
└── LICENSE-HARDWARE # Full CERN-OHL-P-2.0 (hardware schematics, PCBs, CAD, BOMs)
```

## Documentation

- [Product Design Document: OwO Hardware (`.owo-spec/products/owo-hardware.md`)](.owo-spec/products/owo-hardware.md)
- [Locked Hardware Technical Specification (v2.2)](docs/SPEC.md)
- [ADR-0011: OwO Terminal S1-Audio (V3) & Verified P0 Hardware Locks](docs/adr/0011-v3-rear-audio-s1-and-p0-hardware-locks.md)
- [ADR-0012: 5-Pin Resistive `POGO_DOCK_ID` Magnetic Pogo Dock](docs/adr/0012-5pin-resistive-pogo-dock-id.md)
- [ADR-0013: Optional macOS Companion App (`OwO Helper`) Reconciled with ADR-0004 (Superseded by ADR-0016)](docs/adr/0013-owo-helper-macos-companion.md)
- [ADR-0014: 100% FOSS Hardware Toolchain (`build123d` + KiCad 10 + Blender 5.2.1 LTS)](docs/adr/0014-foss-build123d-kicad-blender-hardware-toolchain.md)
- [ADR-0015: OwO CAD MCP Zero-GUI Local Rust 2024 Architecture (extracted to `OwO-Workshop/owo-maker`)](docs/adr/0015-owo-cad-mcp-rust-architecture.md)
- [ADR-0016: Headless OwO Helper & Unified Configuration via `owo ui hardware` (split to `OwO-Workshop/owo-macros`)](docs/adr/0016-headless-owo-helper-and-owo-ui-hardware.md)
- [OwO Macros (`OwO-Workshop/owo-macros`) — Optional macOS Companion](https://github.com/OwO-Workshop/owo-macros)
- [Hardware Configurator (`owo ui hardware` & `host/web/` fallback)](host/web/README.md)
- [OwO Control (`OwO-Workshop/owo-control`) — One-CLI (`owo hardware`, `owo ui hardware`, `owo mcp --service hardware`), `owod`, & `owo-hw-broker`](https://github.com/OwO-Workshop/owo-control)
- [OwO Maker (`OwO-Workshop/owo-maker`) — External Local FOSS CAD/ECAD/Blender/DFM Toolchain & MCP](https://github.com/OwO-Workshop/owo-maker)
- [OwO Print (`OwO-Workshop/owo-print`) — External Local 3D Printing & Prototyping Companion](https://github.com/OwO-Workshop/owo-print)
- [OwO Pad `pid.codes` USB PID Registration](docs/pid-codes-registration.md)
- [Bill of Materials](hardware/BOM.md)
- [Verified Component Datasheets](hardware/datasheets/README.md)
- [Glossary](GLOSSARY.md)
- [Architecture Decision Records](docs/adr/)

## Licenses, Governance & Non-Affiliation

- **Software & Firmware** (`firmware/`, `host/`, scripts, docs): [Apache License 2.0 (`Apache-2.0`)](LICENSE)
- **Hardware** (`hardware/`): [CERN Open Hardware Licence Version 2 - Permissive (`CERN-OHL-P-2.0`)](LICENSE-HARDWARE)
- **OwO Pad QMK/Vial `.uf2` Binaries:** Compiled binaries link against upstream `GPL-2.0-or-later` QMK/Vial firmware; see [`firmware/owo-pad/NOTICE-GPLv2.md`](firmware/owo-pad/NOTICE-GPLv2.md) for GPL compliance and Corresponding Source instructions.
- **Governance:** [Master Charter](.owo-spec/CHARTER.md) · [Contributing (No CLA - Inbound = Outbound)](CONTRIBUTING.md) · [Security Policy](SECURITY.md) · [Trademark Policy](TRADEMARK.md)
- **Non-Affiliation:** **The OwO Line** (`OwO Terminal`, `OwO Pad`, `OwO Macros`, `OwO Control`, `OwO Mux`, `OwO Speak`, `OwO Maker`, `OwO Print`, `OwO Harness`, `OwO Monitor`) is an independent open-source project by [`constdecimalserrno`](https://constdecimalserrno.dev/owo/) (`@const_errno`). It is **not affiliated with, endorsed by, or sponsored by OWO / OWO Game (Boreal Technology S.L.)**, maker of wearable haptic gaming vests. `Claude` (Anthropic), `Codex` (OpenAI), `Antigravity` (Google), `Cursor`, `Wooting` / `UwU`, and other third-party names are trademarks of their respective owners and are used strictly for nominative compatibility.
