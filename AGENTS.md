# UWU-terminal

## Agent skills

### Issue tracker

GitHub Issues via `gh` CLI (`constdecimalserrno/uwu-terminal`). See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context (`GLOSSARY.md` + `docs/adr/` at repo root). See `docs/agents/domain.md`.

## Subagent execution policy

- **Charter (main chat):** Strictly for planning, design decisions, creating/updating tickets, and orchestrating subagents — never do implementation, prototyping, or research directly.
- **Unit of work:** Every unit of work must be executed by a subagent.
- **Prototypes:** Each prototype must have its own dedicated subagent (`1 prototype = 1 subagent`).
- **Research:** Each research topic or question must have its own dedicated subagent (`1 research track = 1 subagent`).

## Project context

UWU-terminal is an open-source visual and audio AI companion desktop terminal that docks directly with a Wooting UwU Stealth (3-key Hall-effect keypad) to form a single tiny desktop computer. Built to gift-grade industrial quality and kept clean enough for Wooting to adopt or productize.

### Non-negotiable constraints

- **Power & USB:** PC/Mac USB-C powered only (no wall supply). Internal 4-port USB 2.0 hub (`USB2514B`) serves the UwU Stealth (`TPS2553` + `USBLC6-2SC6`), `ESP32-S3-WROOM-1-N16R8` native USB, and `CP2102N` UART0 + DTR/RTS auto-reset.
- **Zero external controls:** No physical buttons, no touchscreen. Fully programmable and factory-wipeable over USB-C; internal PCB recovery pads (`GND`/`EN`/`GPIO0`) are bench-only.
- **Single modular motherboard & Tier-1 BOM:** One PCB organized into decoupled sub-blocks (USB Hub/IO, MCU, Display + rails, Audio I2S) so future revs can swap display or amp cleanly. Standard packages (`0603`, `SOIC`/`QFN`/`SOT-23`) and high-stock Tier-1 vendors (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `ST`) sourceable 3+ years out.
- **Display & acoustics:** `2.41"` 600×450 (4:3) `RM690B0` QSPI AMOLED (touch unconnected) + `MAX98357A` I2S amp driving a 30–40 mm high-excursion speaker in a sealed acoustic chamber with a mini passive radiator.
- **Addressable RGB underglow:** 4–8 addressable RGB LEDs (baseline: 6× `SK6812MINI-E` or `WS2812B-2020`) driven off one `ESP32-S3` RMT GPIO via a `TI SN74LV1T34` 3.3V→5V level shifter, software current-capped ≤150–200 mA, and diffused through a smoky polycarbonate **Diffuser Rim** matching the UwU Stealth.
- **Web Configurator & Mini MCP:** Wooting-style no-install WebSerial configurator hosted on GitHub Pages (never host a web server or captive portal on the ESP32). Mini MCP server installs via a single Claude command pointing at a GitHub URL.
- **Toolchain & licenses:** Autodesk Fusion 360 + Fusion Electronics (`groundplane-studio/fusion-electronics-mcp`, `AutodeskFusion360/FusionMCPSample`) targeting PCBWay (CNC bead-blasted matte-black anodized aluminum + CNC brass/stainless weighted base; MJF PA12 for early prototypes). Commit native `.fsch`/`.fbrd`/`.f3d` alongside `.step` and PCBWay Gerber/BOM/CPL. Hardware: `CERN-OHL-P-2.0`; software/firmware: `MIT`.

### Pointers

- Full v1 hardware, enclosure, acoustic, firmware, protocol, WebSerial, and MCP requirements: `docs/SPEC.md`.
- Part selection, packages, longevity, and ~$100 unit cost budget: `hardware/BOM.md`.
- PCBWay turnkey packaging workflow (Gerbers/BOM/CPL, CNC/MJF bundles, validation, optional Partner API quote): `.claude/skills/pcbway-package/SKILL.md`.
- Architectural trade-offs and rejected options: `docs/adr/`.
- Canonical project terminology: `GLOSSARY.md`.
