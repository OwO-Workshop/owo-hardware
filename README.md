# OwO — OwO Terminal & OwO Pad

Open-source visual and audio AI companion desktop system consisting of **OwO Terminal** (desktop AMOLED + Foley audio AI companion) and **OwO Pad** (matching CNC matte-black detachable 3-key hot-swap mechanical companion keypad). **OwO Pad** snaps flush onto the front of **OwO Terminal** via a zero-cable magnetic USB pogo dock—or detaches anywhere on the desk over its own rear USB-C port—while **OwO Terminal**'s rear Hub Port 1 USB-C remains 100% backwards-compatible with a **Wooting UwU Stealth** or any standard USB-C peripheral.

Engineered to gift-grade industrial quality—CNC bead-blasted matte-black anodized aluminum, weighted metal bases, smoky polycarbonate RGB diffuser rims, a 2.41" 4:3 AMOLED, sealed passive-radiator Foley acoustics, and 5-pin MX hot-swap quiet tactile switches.

## Architecture at a glance

```text
Host PC/Mac (USB-C, power + data)
 └─ OwO Terminal — Microchip USB2514B (4-port USB 2.0 Hub)
     ├─ Port 1 → Rear USB-C → Wooting UwU Stealth / any USB-C peripheral (TI TPS2553 + ST USBLC6-2SC6)
     ├─ Port 2 → ESP32-S3-WROOM-1-N16R8 Native USB (CDC / WebSerial / JTAG)
     ├─ Port 3 → Silicon Labs CP2102N → UART0 + DTR/RTS Auto-Reset (unbrickable flash/wipe)
     └─ Port 4 → Front 4-pin Magnetic Pogo Dock (5V, D-, D+, GND; TI TPS2553 + ST USBLC6-2SC6)
                  └─ OwO Pad (snap-on zero-cable dock; also works detached via its own rear USB-C)
                      ├─ 3× 5-pin MX hot-swap sockets (Kailh CPG151101S11) + quiet tactile switches
                      └─ Matching CNC matte-black shell + Weighted Base + RGB Diffuser Rim

ESP32-S3-WROOM-1-N16R8 (16 MB Flash / 8 MB PSRAM)
 ├─ QSPI → 2.41" 600×450 (4:3) RM690B0 AMOLED (311 PPI, touch unconnected)
 ├─ I2S  → Analog Devices MAX98357A (3.2W @ 4Ω) → 30–40 mm driver + mini passive radiator
 └─ RMT  → TI SN74LV1T34 (3.3V→5V) → 6× SK6812MINI-E Ambient RGB (≤150–200 mA cap, Diffuser Rim)
```

- **Zero external controls (OwO Terminal):** No buttons, no touchscreen, no wall power brick. Plug into USB-C and go; completely programmable and factory-wipeable over USB.
- **Snap-on or standalone OwO Pad:** Snaps magnetically onto OwO Terminal's front Hub Port 4 with zero cables, detaches to run standalone via its rear USB-C port, and uses 5-pin MX hot-swap sockets (`Kailh CPG151101S11`) with quiet tactile stock switches.
- **Single modular motherboard:** One OwO Terminal PCB with decoupled schematic/layout sub-blocks and Tier-1, 3+ year longevity parts (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `ST`) fabricated via PCBWay.
- **No-install Web Configurator:** Wooting-style static web app on GitHub Pages to configure **OwO Terminal** (WebSerial: avatars, Foley audio, Ambient RGB, optional Wi-Fi, firmware flashing, 1-click Factory Wipe) and **OwO Pad** (keymaps, macros, RGB sync)—never an on-device web server.
- **Mini MCP server:** Open USB serial protocol plus a lightweight MCP server installable via a one-line Claude command with a GitHub URL so AI sessions can drive avatar states, status cards, Ambient RGB, and Foley sound effects directly.

## Repository layout

```text
owo-terminal/
├── hardware/       # Fusion Electronics (.fsch/.fbrd), Fusion 360 (.f3d/.step), PCBWay Gerber/BOM/CPL, BOM.md
├── firmware/       # ESP32-S3 OwO Terminal firmware & OwO Pad keypad firmware
├── host/           # Mini MCP server, host CLI/libraries, GitHub Pages Web Configurator
├── docs/           # SPEC.md, architecture decision records (adr/), research notes, agent docs
├── GLOSSARY.md     # Canonical domain terminology
├── LICENSE-HARDWARE
└── LICENSE-SOFTWARE
```

## Documentation

- [v1 Technical Specification](docs/SPEC.md)
- [Bill of Materials](hardware/BOM.md)
- [Glossary](GLOSSARY.md)
- [Architecture Decision Records](docs/adr/)

## Licenses

- **Hardware** (`hardware/`): [CERN Open Hardware Licence Version 2 - Permissive (`CERN-OHL-P-2.0`)](LICENSE-HARDWARE)
- **Software & Firmware** (`firmware/`, `host/`, scripts, docs): [MIT License](LICENSE-SOFTWARE)
