---
status: accepted
---

# GitHub Pages WebSerial Configurator and One-Line Mini MCP

Configuration, asset management, firmware updates, and **Factory Wipe** live in a static **Web Configurator** hosted on GitHub Pages over WebSerial—never in an ESP32-hosted web server or captive portal—while AI integration ships as a lightweight **Mini MCP** server installable via a single Claude command pointing at a GitHub URL over the open USB **Wire Protocol**. This mirrors Wooting's zero-install browser workflow and keeps ESP32 firmware lean, deterministic, and offline-first.

## Considered Options

- **ESP32-hosted captive portal / embedded HTTP UI:** Rejected because on-device Wi-Fi AP onboarding is flaky, burns Flash/RAM and engineering time, forces Wi-Fi credentials onto a USB-tethered desk device, and feels dated next to Wooting's WebHID/WebSerial UX.
- **Native desktop configurator app (Electron / Swift / Win32):** Rejected due to cross-platform signing, installer friction, and update overhead for gift recipients.

## Consequences

- Firmware stays focused on 60 FPS QSPI AMOLED rendering, low-latency I2S Foley playback, and a clean serial Wire Protocol; Wi-Fi remains optional and disabled by default.
- Web Configurator requires a WebSerial-capable Chromium browser for configuration and flashing, while normal runtime control via the Wire Protocol and Mini MCP works from any OS/terminal over standard USB serial.
- Re-gifting or troubleshooting is a one-click browser action (Factory Wipe + optional stock reflash over the `CP2102N` auto-reset port).
