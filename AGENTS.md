# OwO (OwO Terminal & OwO Pad)

## Agent skills

### Issue tracker

GitHub Issues via `gh` CLI (`constdecimalserrno/owo-terminal`). See `docs/agents/issue-tracker.md`.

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

**OwO** is an open-source desktop AI companion hardware family—**OwO Terminal** (visual and audio AI companion desktop terminal) and **OwO Pad** (matching CNC matte-black detachable 3-key hot-swap mechanical companion keypad)—that snaps together into a single tiny desktop computer while preserving 100% backwards-compatibility with a **Wooting UwU Stealth** or any USB-C peripheral via the Terminal's rear Hub Port 1 USB-C. Built to gift-grade industrial quality and kept clean enough for open-source builders or partners to adopt and productize.

### Non-negotiable constraints

- **Power & USB (OwO Terminal):** PC/Mac USB-C powered only (no wall supply). Internal 4-port USB 2.0 hub (`USB2514B`) serves all four ports: Port 1 rear downstream USB-C (`TPS2553` + `USBLC6-2SC6`, compatible with Wooting UwU Stealth or any USB-C peripheral with a clean underside pass-through groove if used), Port 2 `ESP32-S3-WROOM-1-N16R8` native USB, Port 3 `CP2102N` UART0 + DTR/RTS auto-reset, and Port 4 front 4-pin **Magnetic Pogo Dock** (`5V`, `D-`, `D+`, `GND`, protected by shared `TPS2553` + `USBLC6-2SC6`, zero new unique silicon) for zero-cable flush docking of **OwO Pad**.
- **OwO Pad (Companion Keypad):** Matching CNC bead-blasted matte-black anodized aluminum shell + Weighted Base + addressable RGB Diffuser Rim. Dual-mode connectivity: snap-on docked mode via rear 4-pin magnetic pogo contacts mating to OwO Terminal Hub Port 4, AND standalone detached mode via its own rear USB-C port. Uses 3× 5-pin MX hot-swap sockets (`Kailh CPG151101S11`) shipping stock with a high-quality quiet tactile switch.
- **Zero external controls (OwO Terminal):** No physical buttons, no touchscreen on the Terminal. Fully programmable and factory-wipeable over USB-C; internal PCB recovery pads (`GND`/`EN`/`GPIO0`) are bench-only.
- **Single modular motherboard & Tier-1 BOM:** One OwO Terminal PCB organized into decoupled sub-blocks (USB Hub/IO, MCU, Display + rails, Audio I2S, Ambient RGB) so future revs can swap display or amp cleanly. Standard packages (`0603`, `SOIC`/`QFN`/`SOT-23`) and high-stock Tier-1 vendors (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `ST`) sourceable 3+ years out.
- **Display & acoustics:** `2.41"` 600×450 (4:3) `RM690B0` QSPI AMOLED (touch unconnected) + `MAX98357A` I2S amp driving a 30–40 mm high-excursion speaker in a sealed acoustic chamber with a mini passive radiator.
- **Addressable RGB underglow:** 4–8 addressable RGB LEDs (baseline: 6× `SK6812MINI-E` or `WS2812B-2020`) driven off one `ESP32-S3` RMT GPIO via a `TI SN74LV1T34` 3.3V→5V level shifter, software current-capped ≤150–200 mA, and diffused through a smoky polycarbonate **Diffuser Rim** harmonizing across OwO Terminal, OwO Pad, and Wooting UwU Stealth.
- **Web Configurator & Mini MCP:** Wooting-style no-install Web Configurator hosted on GitHub Pages for both OwO Terminal (WebSerial: avatars, Foley, RGB, flashing, Factory Wipe) and OwO Pad (keymaps, macros, RGB sync — never host a web server or captive portal on either device). Mini MCP server installs via a single Claude command pointing at a GitHub URL.
- **Toolchain & licenses:** Autodesk Fusion 360 + Fusion Electronics (`groundplane-studio/fusion-electronics-mcp`, `AutodeskFusion360/FusionMCPSample`) targeting PCBWay (CNC bead-blasted matte-black anodized aluminum + CNC brass/stainless weighted base; MJF PA12 for early prototypes). Commit native `.fsch`/`.fbrd`/`.f3d` alongside `.step` and PCBWay Gerber/BOM/CPL. Hardware: `CERN-OHL-P-2.0`; software/firmware: `MIT`.

### Pointers

- Full v1 hardware, enclosure, acoustic, firmware, protocol, WebSerial, and MCP requirements: `docs/SPEC.md`.
- Part selection, packages, longevity, and ~$100 unit cost budget: `hardware/BOM.md`.
- PCBWay turnkey packaging workflow (Gerbers/BOM/CPL, CNC/MJF bundles, validation, optional Partner API quote): `.claude/skills/pcbway-package/SKILL.md`.
- Architectural trade-offs and rejected options: `docs/adr/`.
- Canonical project terminology: `GLOSSARY.md`.
