# OwO Hardware Configurator — `owo ui hardware` & Static Web Fallback (`@owo-workshop/web`)

Primary local WebView hardware configurator (`owo ui hardware` — `terminal` and `pad` routes, backed by `owo-hw-broker` + `owod` on Apple Silicon macOS) plus zero-install static web public interactive demo and non-Mac browser recovery fallback (`host/web/`) for **OwO Terminal S1-Audio (`V3`)** and **OwO Pad**, hosted on GitHub Pages (never served from either device per `ADR-0004`). Global macOS hotkeys and macro routing live in standalone [`OwO-Workshop/owo-macros`](https://github.com/OwO-Workshop/owo-macros) (`owo ui macros`).

## One-CLI Entrypoints & Pillar 5 Approvals

On Apple Silicon macOS, hardware operations run through [`OwO Control`](https://github.com/OwO-Workshop/owo-control) (`owo-hw-broker` + `owod`):

- **CLI (`owo hardware <action>`):** Schema-driven actions resolved via `owod` (`abilities.get` -> `command.invoke`), including `owo hardware get-terminal-status`, `owo hardware set-avatar-state`, `owo hardware set-ambient-rgb`, `owo hardware play-foley`, `owo hardware show-status-card`, and `owo hardware clear-card`.
- **UI (`owo ui hardware`):** Launches the self-contained `dist-owo-ui-hardware` bundle (`terminal` / `pad` routes) over `/api/svc/hardware/*`.
- **MCP (`owo mcp --service hardware` / `owo mcp --profile hardware`):** Exposes hardware actions to any stdio MCP agent without a separate Node.js MCP server.
- **Pillar 5 Micro-Approval Cards & `RULE-036`:** Privileged operations — `espflash`, `system_factory_wipe`, and Vial EEPROM writes (`vial_set_keymap`, `vial_set_macro_buffer`, `vial_reset_eeprom`) — fail closed behind `prompt-user` Micro-Approval Cards (`owo ui approve`).

The static GitHub Pages build (`host/web/`) is strictly the **public interactive demo** and **non-Mac browser recovery fallback** (WebSerial + Vial WebHID).

## Features

- **Real-Time 60 FPS 3D Digital Twin (Three.js):** Live interactive model of the locked `78.0 × 107.0 × 50.0 mm` docked `OwO Terminal S1-Audio (V3)` + `2×1` `OwO Pad` pair (`35.0°` live AMOLED canvas texture, coplanar `Z = 4.5–6.7 mm` glowing polycarbonate Diffuser Rim, rear CNC micro-dot grille with Foley acoustic wave ripples, clickable `3×` XDA PBT keycaps with `3.6 mm` travel depression, magnetic dock/undock animation, orbit controls + 5 camera presets).
- **Offline Preview Mode:** Immediately interactive in any WebGL browser without USB-C attached, driven by the real COBS+CRC16 Wire Protocol v1 codec against `VirtualOwoTerminal`.
- **Shared OwO Line Themes (`.owo-spec/themes/`):** Consumes `.owo-spec/themes/themes.css` and `.owo-spec/themes/themes.json` directly for all 9 OwO Line presets (default `owo_brass`), with a compact header switcher setting `data-owo-theme` and validated `?theme=<preset>` URL parameter support for `owo ui hardware` integration.
- **Zero-Network & Self-Hosted Security Posture:** Enforces a strict `<meta http-equiv="Content-Security-Policy">` (`connect-src 'none'`, `font-src 'self'`, `script-src 'self'`, `style-src 'self'`), bundles subsetted OFL-1.1 webfonts (`sub-SpaceGrotesk-700.woff2` + `sub-JetBrainsMono-400.woff2`, `< 30 kB` combined) under `public/fonts/` with license notices, and flashes firmware strictly from user-selected local `.bin` images with zero runtime outbound network calls.
- **OwO Terminal (Chromium WebSerial):** Avatar States & subtitles, Status Cards, Foley `.wav` clip upload/audition/mute (`300 Hz` HPF), Ambient RGB studio (`≤ 200 mA` hardware ceiling), optional write-only Wi-Fi config, air-gapped `esptool-js` CP2102N Port 3 local `.bin` firmware flasher, and **1-Click Factory Wipe** (`system.factory_wipe` with `FACTORY_WIPE` guard).
- **OwO Pad (Vial WebHID):** Live keymaps across 4 layers (matching `firmware/owo-pad` defaults), macros, key press preview, EEPROM reset, and canonical `VialRGB` (`0x40..0x44`) coplanar RGB sync capped at brightness `≤ 85` (`≤ 148.2 mA` budget).

## Local Development & Static Build

Requires Node.js `>= 22.12.0`.

```bash
cd host
npm ci
npm run dev --workspace=@owo-workshop/web
npm run build --workspace=@owo-workshop/web
```

## GitHub Pages Deployment

The SHA-pinned GitHub Actions workflow lives at [`.github/workflows/deploy-pages.yml`](../../.github/workflows/deploy-pages.yml) (`merge deploys: no` — deploys strictly on manual `workflow_dispatch` after CI passes).
