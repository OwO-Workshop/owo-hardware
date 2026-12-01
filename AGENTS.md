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

**OwO** is an open-source desktop AI companion hardware family—**OwO Terminal** (speakerless visual AI companion desktop terminal in the locked `S1` Pure `02` Slim Cyberdeck Wedge `78.0 × 58.0 × 47.0 mm` form factor per `ADR-0010`) and **OwO Pad** (matching CNC matte-black detachable `2×1` smooth-top 3-key hot-swap mechanical companion keypad, `78.0 × 40.0 × 20.0 mm`)—that snaps together into a compact `78.0 × 98.0 × 47.0 mm` desktop computer with a coplanar `Z = 4.5–6.7 mm` RGB light bar while preserving 100% backwards-compatibility with a **Wooting UwU Stealth** or any USB-C peripheral via the Terminal's rear Hub Port 1 USB-C. Built to gift-grade industrial quality and kept clean enough for open-source builders or partners to adopt and productize.

### Non-negotiable constraints

- **Locked v1 Industrial Design (`ADR-0010` — Speakerless `S1` + `2×1` Pad):** **OwO Terminal** is **`78.0 × 58.0 × 47.0 mm`** (`20.0 mm` front dock wall, continuous unbroken `35.0°` display ramp, `19.44 mm` flat smooth top crown, `6×` machined horizontal CNC flank ribs, unbroken rear wall with ONLY `2×` recessed USB-C ports at `X = ±14.0 mm, Z = 10.5 mm`). **OwO Pad** is **`78.0 × 40.0 × 20.0 mm`** (`28.2 mm` to XDA PBT keycaps, `Y_keys = -22.5 mm`). Combined docked footprint is **`78.0 × 98.0 × 47.0 mm`**. Speaker, passive radiator, and Foley audio are **dropped for v1**.
- **Mandatory Coplanar Plinth & RGB Light Bar (`ADR-0006` / `ADR-0010`):** Both **OwO Terminal** and **OwO Pad** lock the exact same exterior plinth stack from the desk (`Z = 0.0 mm`): `1.0 mm` recessed silicone desk gap (`Z = 0.0–1.0 mm`) → `3.5 mm` exterior satin-brass `C36000` skirt (`Z = 1.0–4.5 mm`; extra Terminal brass ballast sits strictly inside the internal base cavity) → **`2.2 mm` coplanar smoky polycarbonate Diffuser Rim (`Z = 4.5–6.7 mm`)** forming one laser-level unbroken light bar across the docked pair.
- **Power & USB (OwO Terminal):** PC/Mac USB-C powered only (no wall supply). Internal 4-port USB 2.0 hub (`USB2514B`) serves all four ports: Port 1 rear downstream USB-C (`TPS2553` + `USBLC6-2SC6`, compatible with Wooting UwU Stealth or any USB-C peripheral with a clean underside pass-through groove if used), Port 2 `ESP32-S3-WROOM-1-N16R8` native USB, Port 3 `CP2102N` UART0 + DTR/RTS auto-reset, and Port 4 front 4-pin **Magnetic Pogo Dock** (`5V`, `D-`, `D+`, `GND`, `Mill-Max 829`, keyed `±16.5 mm` N52 magnets, `TI DRV5032` Hall switch, protected by shared `TPS2553` + `USBLC6-2SC6`, zero new unique silicon) for zero-cable flush docking of **OwO Pad**.
- **OwO Pad (Companion Keypad):** Matching CNC bead-blasted matte-black anodized aluminum shell + Weighted Base + coplanar `Z = 4.5–6.7 mm` RGB Diffuser Rim. Dual-mode connectivity (`RP2040` + Vial WebHID, `TPS2116` + `TS3USB221A`): snap-on docked mode via rear 4-pin `Mill-Max 399` magnetic pogo contacts mating to OwO Terminal Hub Port 4, AND standalone detached mode via its own rear USB-C port (`X = -26.0 mm, Z = 10.0 mm`). Uses 3× 5-pin MX hot-swap sockets (`Kailh CPG151101S11`) shipping stock with `TTC Silent Bluish White V2` quiet tactile switches and matte-black XDA PBT keycaps.
- **Zero external controls (OwO Terminal):** No physical buttons, no touchscreen on the Terminal. Fully programmable and factory-wipeable over USB-C; internal PCB recovery pads (`GND`/`EN`/`GPIO0`) are bench-only.
- **Single modular motherboard & Tier-1 BOM:** One OwO Terminal PCB (`70.0 × 48.0 mm`, 4-layer ENIG) organized into decoupled sub-blocks (USB Hub/IO, MCU, Display + rails, Ambient RGB) so future revs can swap display or add optional v2 subsystems cleanly. Standard packages (`0603`, `SOIC`/`QFN`/`SOT-23`) and high-stock Tier-1 vendors (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `ST`, `Hirose`, `Mill-Max`) sourceable 3+ years out.
- **Display (Speakerless v1):** `2.41"` 600×450 (4:3) `BOE B024JMV-N50-6DP0` `RM690B0` QSPI AMOLED (`TI LM27762DSSR` + `TPS7A2033` + `Hirose FH35C-45S`, touch unconnected). No speaker, no I2S amp, and no Foley audio in v1.
- **Addressable RGB underglow:** 4–8 addressable RGB LEDs (baseline: 6× `SK6812MINI-E` or `WS2812B-2020`) driven off one `ESP32-S3` RMT GPIO via a `TI SN74LV1T34` 3.3V→5V level shifter, software current-capped ≤150–200 mA, and diffused through the coplanar `Z = 4.5–6.7 mm` smoky polycarbonate **Diffuser Rim** harmonizing across OwO Terminal, OwO Pad, and Wooting UwU Stealth.
- **Web Configurator & Mini MCP:** Wooting-style no-install Web Configurator hosted on GitHub Pages for both OwO Terminal (WebSerial: avatars, status cards, RGB, flashing, Factory Wipe) and OwO Pad (Vial WebHID keymaps, macros, RGB sync — never host a web server or captive portal on either device). Mini MCP server installs via a single Claude command pointing at a GitHub URL.
- **Toolchain & licenses:** Autodesk Fusion 360 + Fusion Electronics (`groundplane-studio/fusion-electronics-mcp`, `AutodeskFusion360/FusionMCPSample`) targeting PCBWay (CNC bead-blasted matte-black anodized aluminum + CNC brass/stainless weighted base; MJF PA12 for early prototypes). Commit native `.fsch`/`.fbrd`/`.f3d` alongside `.step` and PCBWay Gerber/BOM/CPL. Hardware: `CERN-OHL-P-2.0`; software/firmware: `MIT`.

### Pointers

- Full locked v2.0 hardware, enclosure, firmware, protocol, WebSerial, and MCP requirements: `docs/SPEC.md`.
- Part selection, packages, longevity, and speakerless `~$104` small-batch / `~$80` qty-100 unit cost budget: `hardware/BOM.md`.
- PCBWay turnkey packaging workflow (Gerbers/BOM/CPL, CNC/MJF bundles, validation, optional Partner API quote): `.claude/skills/pcbway-package/SKILL.md`.
- Architectural trade-offs and locked ADRs (`ADR-0010` active hardware form factor): `docs/adr/`.
- Canonical project terminology: `GLOSSARY.md`.
