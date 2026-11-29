# UWU-terminal

Open-source visual and audio AI companion desktop terminal designed to dock seamlessly with the **Wooting UwU Stealth** (3-key Hall-effect keypad), turning the pair into a tiny standalone desktop computer.

Engineered to gift-grade industrial quality—CNC bead-blasted matte-black anodized aluminum, weighted metal base, 2.41" 4:3 AMOLED, and sealed passive-radiator Foley acoustics—and structured cleanly enough for open-source builders or Wooting to adopt and productize.

## Architecture at a glance

```text
Host PC/Mac (USB-C, power + data)
 └─ Microchip USB2514B (4-port USB 2.0 Hub)
     ├─ Port 1 → Recessed USB-C → Wooting UwU Stealth (TI TPS2553 + ST USBLC6-2SC6)
     ├─ Port 2 → ESP32-S3-WROOM-1-N16R8 Native USB (CDC / WebSerial / JTAG)
     └─ Port 3 → Silicon Labs CP2102N → UART0 + DTR/RTS Auto-Reset (unbrickable flash/wipe)

ESP32-S3-WROOM-1-N16R8 (16 MB Flash / 8 MB PSRAM)
 ├─ QSPI → 2.41" 600×450 (4:3) RM690B0 AMOLED (311 PPI, touch unconnected)
 └─ I2S  → Analog Devices MAX98357A (3.2W @ 4Ω) → 30–40 mm driver + mini passive radiator
```

- **Zero external controls:** No buttons, no touchscreen, no wall power brick. Plug into USB-C and go; completely programmable and factory-wipeable over USB.
- **Single modular motherboard:** One PCB with decoupled schematic/layout sub-blocks and Tier-1, 3+ year longevity parts (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `ST`) fabricated via PCBWay.
- **No-install Web Configurator:** Wooting-style static web app on GitHub Pages using WebSerial to customize avatars, Foley audio, optional Wi-Fi, flash firmware, and trigger a 1-click Factory Wipe—no ESP32-hosted web server.
- **Mini MCP server:** Open USB serial protocol plus a lightweight MCP server installable via a one-line Claude command with a GitHub URL so AI sessions can drive avatar states, status cards, and Foley sound effects directly.

## Repository layout

```text
uwu-terminal/
├── hardware/       # Fusion Electronics (.fsch/.fbrd), Fusion 360 (.f3d/.step), PCBWay Gerber/BOM/CPL, BOM.md
├── firmware/       # ESP32-S3 firmware (QSPI AMOLED, I2S Foley audio, USB serial protocol, Factory Wipe)
├── host/           # Mini MCP server, host CLI/libraries, GitHub Pages WebSerial Configurator
├── docs/           # SPEC.md, architecture decision records (adr/), agent docs
├── GLOSSARY.md     # Canonical domain terminology
├── LICENSE-HARDWARE
└── LICENSE-SOFTWARE
```

## Documentation

- [v1 Technical Specification](docs/SPEC.md)
- [Initial Bill of Materials](hardware/BOM.md)
- [Glossary](GLOSSARY.md)
- [Architecture Decision Records](docs/adr/)

## Licenses

- **Hardware** (`hardware/`): [CERN Open Hardware Licence Version 2 - Permissive (`CERN-OHL-P-2.0`)](LICENSE-HARDWARE)
- **Software & Firmware** (`firmware/`, `host/`, scripts, docs): [MIT License](LICENSE-SOFTWARE)
