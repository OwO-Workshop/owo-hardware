---
status: accepted
---

# GitHub Pages WebSerial Configurator and Universal Mini MCP

Configuration, asset management, air-gapped local firmware flashing, and **Factory Wipe** live in a static **Web Configurator** (`host/web/`, **OwO Studio**) hosted on GitHub Pages over WebSerial (for **OwO Terminal**) and Vial WebHID (for **OwO Pad**)—never in an on-device web server or captive portal, with a strict zero-network CSP and self-hosted OFL-1.1 webfonts—while AI integration ships as an agent-agnostic **Mini MCP** stdio server (`@owo-workshop/mcp`) over the open USB **Wire Protocol** for any MCP client (Claude Code, Antigravity, Codex CLI, OpenCode, Cursor, Windsurf, Zed, Goose, and plain stdio callers). This mirrors Wooting's zero-install browser workflow and keeps firmware lean, deterministic, and offline-first.

## Real-Time 3D Digital Twin Configurator

The GitHub Pages **Web Configurator** embeds an interactive **Three.js 3D Digital Twin** of the active OwO hardware (`OwO Terminal S1` + `OwO Pad`, extensible to future modular OwO Hub bodies) directly inside the live configuration workspace with **60 FPS bidirectional mimic**:

- **Config → Twin & Hardware:** Live RGB Diffuser Rim color/mode edits, AMOLED avatar/status-card previews, brightness adjustments, and Pad keymap tests update both the connected hardware (WebSerial / Vial WebHID) and the 3D model simultaneously.
- **Hardware → Twin (Live State Telemetry):** Physical `OwO Pad` key presses depress the corresponding 3D XDA keycap (`3.6 mm`), magnetic dock/undock (`DRV5032` Hall event) [Superseded by ADR-0012: 5-pin resistive POGO_DOCK_ID ADC] animates `OwO Pad` snapping/detaching in 3D, optional rotary dial turns spin the 3D dial, and articulated Hub bodies (`OwO Luxo`, `Clockwork OwO`, `Mini R.O.B.`, etc.) mirror live joint angles, capacitive petting zones, IMU tilt, and ToF gaze vectors in real time over lightweight Wire Protocol `telemetry.state` frames (`20–30 Hz` when configurator is connected, `0` overhead when disconnected).
- **Offline Preview Mode:** Visitors on GitHub Pages can orbit and preview live configurations on the 3D Digital Twin even before plugging in USB-C.

## Considered Options

- **ESP32-hosted captive portal / embedded HTTP UI:** Rejected because on-device Wi-Fi AP onboarding is flaky, burns Flash/RAM and engineering time, forces Wi-Fi credentials onto a USB-tethered desk device, and feels dated next to Wooting's WebHID/WebSerial UX.
- **Native desktop configurator app (Electron / Swift / Win32):** Rejected due to cross-platform signing, installer friction, and update overhead for gift recipients.

## Consequences

- Firmware stays focused on 60 FPS QSPI AMOLED rendering, low-latency I2S Foley playback, and a clean serial Wire Protocol; Wi-Fi remains optional and disabled by default.
- Web Configurator requires a WebSerial/WebHID-capable Chromium browser for live hardware configuration and flashing, while its embedded **Three.js 3D Digital Twin** works in **Offline Preview Mode** in any modern WebGL browser without USB-C connected, and normal runtime control via the Wire Protocol and Mini MCP works from any OS/terminal over standard USB serial.
- Optional configurator-subscribed `telemetry.state` frames (`20–30 Hz` when connected, `0` overhead when disconnected) drive the 60 FPS real-time 3D Digital Twin without bloating firmware or adding idle bus traffic.
- Re-gifting or troubleshooting is a one-click browser action (Factory Wipe + optional stock reflash over the `CP2102N` auto-reset port).
