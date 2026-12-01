# OwO Studio — GitHub Pages Web Configurator (`@owo-terminal/web`)

Zero-install static browser configurator for **OwO Terminal S1-Audio (`V3`)** and **OwO Pad**, hosted on GitHub Pages (never served from either device per `ADR-0004`).

## Features

- **Real-Time 60 FPS 3D Digital Twin (Three.js):** Live interactive model of the locked `78.0 × 107.0 × 50.0 mm` docked `OwO Terminal S1-Audio (V3)` + `2×1` `OwO Pad` pair (`35.0°` live AMOLED canvas texture, coplanar `Z = 4.5–6.7 mm` glowing polycarbonate Diffuser Rim, rear CNC micro-dot grille with Foley acoustic wave ripples, clickable `3×` XDA PBT keycaps with `3.6 mm` travel depression, magnetic dock/undock animation, orbit controls + 5 camera presets).
- **Offline Preview Mode:** Immediately interactive in any WebGL browser without USB-C attached, driven by the real COBS+CRC16 Wire Protocol v1 codec against `VirtualOwoTerminal`.
- **OwO Terminal (Chromium WebSerial):** Avatar States & subtitles, Status Cards, Foley `.wav` clip upload/audition/mute (`300 Hz` HPF), Ambient RGB studio (`≤ 200 mA` hardware ceiling), optional write-only Wi-Fi config, `esptool-js` CP2102N Port 3 firmware flasher, and **1-Click Factory Wipe** (`system.factory_wipe` with `FACTORY_WIPE` guard).
- **OwO Pad (Vial WebHID):** Live keymaps across 4 layers (matching `firmware/owo-pad` defaults), macros, key press preview, EEPROM reset, and canonical `VialRGB` (`0x40..0x44`) coplanar RGB sync capped at brightness `≤ 85` (`≤ 148.2 mA` budget).

## Local Development & Static Build

Requires Node.js `>= 22.12.0`.

```bash
cd host
npm ci
npm run dev --workspace=@owo-terminal/web
npm run build --workspace=@owo-terminal/web
```

## GitHub Pages Workflow Activation

A SHA-pinned GitHub Actions workflow (`merge deploys: no` — builds/tests on PR and `main`, deploys strictly on manual `workflow_dispatch`) is staged at `host/web/github-pages.workflow.yml`. Enable it in GitHub Actions with `workflow` OAuth scope:

```bash
mkdir -p .github/workflows && git mv host/web/github-pages.workflow.yml .github/workflows/pages.yml
```
