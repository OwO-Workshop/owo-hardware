# OwO — OwO Terminal & OwO Pad

Open-source visual AI companion desktop hardware family consisting of **OwO Terminal** (ultra-slim speakerless `S1` Pure `02` Cyberdeck Wedge AMOLED AI companion, `78.0 × 58.0 × 47.0 mm`) and **OwO Pad** (matching CNC matte-black detachable `2×1` smooth-top 3-key hot-swap mechanical companion keypad, `78.0 × 40.0 × 20.0 mm`). **OwO Pad** snaps flush onto the front of **OwO Terminal** via a zero-cable magnetic USB pogo dock to form a compact **`78.0 × 98.0 × 47.0 mm`** desktop unit with a continuous coplanar **`Z = 4.5–6.7 mm` RGB light bar**—or detaches anywhere on the desk over its own rear USB-C port—while **OwO Terminal**'s rear Hub Port 1 USB-C remains 100% backwards-compatible with a **Wooting UwU Stealth** or any standard USB-C peripheral.

Engineered to gift-grade industrial quality per [`ADR-0010`](docs/adr/0010-speakerless-s1-pure-02-slim-wedge.md)—CNC bead-blasted matte-black anodized 6061 aluminum (`6×` machined flank ribs, `35.0°` display ramp, unbroken rear wall), `3.5 mm` satin-brass weighted base skirts (with internal Terminal ballast), coplanar `2.2 mm` smoky polycarbonate RGB diffuser rims (`Z = 4.5–6.7 mm`), a crisp `2.41"` 4:3 AMOLED, and 5-pin MX hot-swap quiet tactile switches (`TTC Silent Bluish White V2` + matte-black XDA PBT keycaps).

## Architecture at a glance

```text
Host PC/Mac (USB-C, power + data)
 └─ OwO Terminal S1 (78×58×47 mm, speakerless) — Microchip USB2514B (4-port USB 2.0 Hub)
     ├─ Port 1 → Rear USB-C → Wooting UwU Stealth / any USB-C peripheral (TI TPS2553 + ST USBLC6-2SC6)
     ├─ Port 2 → ESP32-S3-WROOM-1-N16R8 Native USB (CDC / WebSerial / JTAG)
     ├─ Port 3 → Silicon Labs CP2102N → UART0 + DTR/RTS Auto-Reset (unbrickable flash/wipe)
     └─ Port 4 → Front 4-pin Magnetic Pogo Dock (5V, D-, D+, GND; TI TPS2553 + ST USBLC6-2SC6 + DRV5032)
                  └─ OwO Pad (78×40×20 mm; snap-on zero-cable dock or detached via rear USB-C)
                      ├─ RP2040 + Vial WebHID + TI TPS2116 / TS3USB221A zero-backfeed mux
                      ├─ 3× 5-pin MX hot-swap sockets (Kailh CPG151101S11) + TTC Silent Bluish White V2
                      └─ Matching CNC matte-black shell + 3.5 mm Brass Skirt + Coplanar Z = 4.5–6.7 mm RGB Rim

ESP32-S3-WROOM-1-N16R8 (16 MB Flash / 8 MB PSRAM)
 ├─ QSPI → 2.41" 600×450 (4:3) BOE B024JMV-N50-6DP0 RM690B0 AMOLED (311 PPI, touch unconnected)
 └─ RMT  → TI SN74LV1T34 (3.3V→5V) → 6× SK6812MINI-E Ambient RGB (≤150–200 mA cap, Z = 4.5–6.7 mm Rim)
```

- **Locked speakerless `S1` slim cyberdeck (`ADR-0010`):** `78.0 × 58.0 × 47.0 mm` Terminal + `78.0 × 40.0 × 20.0 mm` `OwO Pad` = **`78.0 × 98.0 × 47.0 mm`** docked (under 10 cm deep), **`~$104`** small-batch / **`~$80`** qty-100 Terminal BOM, **`9.5 / 10`** PCBWay 3-axis CNC score, and **`~6–8 min/unit`** zero-solder assembly.
- **Zero external controls (OwO Terminal):** No buttons, no touchscreen, no wall power brick. Plug into USB-C and go; completely programmable and factory-wipeable over USB.
- **Snap-on or standalone OwO Pad:** Snaps magnetically onto OwO Terminal's front Hub Port 4 with zero cables and a laser-level coplanar `Z = 4.5–6.7 mm` RGB light bar, detaches to run standalone via its rear USB-C port, and uses 5-pin MX hot-swap sockets (`Kailh CPG151101S11`) with `TTC Silent Bluish White V2` switches.
- **Single modular motherboard:** One `70.0 × 48.0 mm` OwO Terminal PCB with decoupled schematic/layout sub-blocks and Tier-1, 3+ year longevity parts (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `ST`, `Hirose`, `Mill-Max`) fabricated via PCBWay.
- **No-install Web Configurator:** Wooting-style static web app on GitHub Pages to configure **OwO Terminal** (WebSerial: avatars, status cards, Ambient RGB, optional Wi-Fi, firmware flashing, 1-click Factory Wipe) and **OwO Pad** (Vial WebHID keymaps, macros, RGB sync)—never an on-device web server.
- **Mini MCP server:** Open USB serial protocol plus a lightweight MCP server installable via a one-line Claude command with a GitHub URL so AI sessions can drive avatar states, status cards, and Ambient RGB directly.

## Repository layout

```text
owo-terminal/
├── hardware/       # Fusion Electronics (.fsch/.fbrd), Fusion 360 (.f3d/.step), PCBWay Gerber/BOM/CPL, BOM.md
├── firmware/       # ESP32-S3 OwO Terminal firmware & RP2040 OwO Pad Vial-QMK firmware
├── host/           # Mini MCP server, host CLI/libraries, GitHub Pages Web Configurator
├── docs/           # SPEC.md (v2.0 Locked), architecture decision records (adr/), research notes, agent docs
├── GLOSSARY.md     # Canonical domain terminology
├── LICENSE-HARDWARE
└── LICENSE-SOFTWARE
```

## Documentation

- [Locked Hardware Technical Specification (v2.0)](docs/SPEC.md)
- [ADR-0010: Speakerless S1 Pure 02 Slim Wedge & 2×1 OwO Pad](docs/adr/0010-speakerless-s1-pure-02-slim-wedge.md)
- [Bill of Materials](hardware/BOM.md)
- [Glossary](GLOSSARY.md)
- [Architecture Decision Records](docs/adr/)

## Licenses

- **Hardware** (`hardware/`): [CERN Open Hardware Licence Version 2 - Permissive (`CERN-OHL-P-2.0`)](LICENSE-HARDWARE)
- **Software & Firmware** (`firmware/`, `host/`, scripts, docs): [MIT License](LICENSE-SOFTWARE)
