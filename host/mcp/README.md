# OwO Terminal Mini-MCP Server (`@owo-terminal/mcp`)

Lightweight, Apache-2.0-licensed Model Context Protocol (MCP) stdio server connecting Claude (and any MCP-compatible AI agent) to **OwO Terminal S1-Audio (`V3`)** over the open USB CDC-ACM **Wire Protocol v1** (`docs/PROTOCOL.md`).

## 1-Line Claude Install

### Zero-clone 1-line install from GitHub (`constdecimalserrno/owo-terminal`)

```bash
claude mcp add owo-terminal -- sh -c 'd="${XDG_CACHE_HOME:-$HOME/.cache}/owo-terminal-mcp"; if [ ! -d "$d/.git" ]; then git clone --depth 1 --filter=blob:none --sparse https://github.com/constdecimalserrno/owo-terminal.git "$d" >&2 && git -C "$d" sparse-checkout set host >&2 && npm --prefix "$d/host" ci --silent >&2 && npm --prefix "$d/host" run build --workspace=@owo-terminal/mcp --silent >&2; fi; exec node "$d/host/mcp/dist/cli.js"'
```

### From a local checkout (after `npm --prefix host ci && npm --prefix host run build`)

```bash
claude mcp add owo-terminal -- node /path/to/owo-terminal/host/mcp/dist/cli.js
```

### Via workspace bin runner

```bash
claude mcp add owo-terminal -- npx --prefix /path/to/owo-terminal/host owo-terminal-mcp
```

## Locked v1 `S1-Audio (V3)` Tools

| Tool | Wire Command | Description |
|---|---|---|
| `set_avatar_state(state, subtitle?, foley?)` | `avatar.set` | Switch Avatar State (`idle`, `thinking`, `working`, `happy`, `alert`, `sleeping`) with optional subtitle (`≤ 64` B) and paired Foley Clip |
| `play_foley(clip_id, volume?)` | `foley.play` | Play built-in (`click_confirm`, `chime_soft`, `pulse_think`, `ding_happy`, `tone_alert`, `whoosh_sleep`) or uploaded `.wav` clip through the `300 Hz` HPF speaker |
| `set_ambient_rgb(mode, color?, brightness?)` | `rgb.set` | Control the `6× SK6812MINI-E` coplanar Diffuser Rim (`follow_avatar`, `breathe`, `pulse`, `solid`, `pad_sync`, `uwu_match`, `off`, hardware-capped `≤ 200 mA`) |
| `show_status_card(title, lines, progress?, accent?)` | `card.show` | Display structured Status Card overlay on the `600×450` AMOLED |
| `clear_card()` | `card.clear` | Dismiss active Status Card and restore active Avatar State |
| `get_terminal_status()` | `device.info` | Read firmware version, `S1-Audio V3` hardware telemetry, audio volume/mute/rail, RGB mA budget, and OwO Pad dock status |

## Environment Variables

| Variable | Default | Purpose |
|---|---|---|
| `OWO_SERIAL_PORT` | *(auto-discover)* | Override USB serial port path (e.g. `/dev/cu.usbmodem1101` or `COM5`). When unset, auto-discovery strictly probes Espressif native USB CDC (`VID 0x303A`, skipping CP2102N Port 3 `0x10C4` so auto-reset is never triggered) and verifies the `{"cmd":"hello"}` Wire Protocol v1 handshake. |
| `OWO_RESPONSE_TIMEOUT_MS` | `1500` | Command response timeout in milliseconds (`100..30000`). |

## Unplugged Behavior

If **OwO Terminal** is unplugged, the MCP server stays alive and every tool call returns a structured JSON error (`connected: false`, `error_code: "DEVICE_NOT_CONNECTED"`) instead of crashing. Plugging the device back in resumes automatically on the next tool call.

## Development

Requires Node.js `>= 22.12.0`.

```bash
cd host
npm ci
npm run ci
```
