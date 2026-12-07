# OwO Terminal Universal MCP Server (`@owo-workshop/mcp`)

Lightweight, Apache-2.0-licensed Model Context Protocol (MCP) stdio server bridging any MCP-compatible AI coding agent to **OwO Terminal S1-Audio (`V3`)** over the open USB CDC-ACM **Wire Protocol v1** (`docs/PROTOCOL.md`).

Zero telemetry, zero cloud accounts, and zero agent lock-in — the server speaks standard JSON-RPC 2.0 over stdio and discovers **OwO Terminal** locally over USB serial.

## Build Once Locally

Requires Node.js `>= 22.12.0`. Clone the repository and build the standalone CLI bundle explicitly:

```bash
git clone https://github.com/OwO-Workshop/owo-hardware.git
npm --prefix owo-hardware/host ci
npm --prefix owo-hardware/host run build --workspace=@owo-workshop/mcp
```

This produces `owo-hardware/host/mcp/dist/cli.js` (executable stdio entrypoint). Replace `/path/to/owo-hardware` below with your checkout path.

## Client Setup (8 MCP Clients)

### 1. Claude Code

```bash
claude mcp add owo-terminal -- node /path/to/owo-hardware/host/mcp/dist/cli.js
```

### 2. Antigravity (`agy`)

Add to `~/.gemini/antigravity/mcp_config.json`:

```json
{
  "mcpServers": {
    "owo-terminal": {
      "command": "node",
      "args": ["/path/to/owo-hardware/host/mcp/dist/cli.js"]
    }
  }
}
```

### 3. OpenAI Codex CLI

Add to `~/.codex/config.toml`:

```toml
[mcp_servers.owo-terminal]
command = "node"
args = ["/path/to/owo-hardware/host/mcp/dist/cli.js"]
```

### 4. OpenCode

Add to `opencode.json` (project root or `~/.config/opencode/opencode.json`):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "owo-terminal": {
      "type": "local",
      "command": ["node", "/path/to/owo-hardware/host/mcp/dist/cli.js"],
      "enabled": true
    }
  }
}
```

### 5. Cursor

Add to `.cursor/mcp.json` (project) or `~/.cursor/mcp.json` (global):

```json
{
  "mcpServers": {
    "owo-terminal": {
      "command": "node",
      "args": ["/path/to/owo-hardware/host/mcp/dist/cli.js"]
    }
  }
}
```

### 6. Windsurf

Add to `~/.codeium/windsurf/mcp_config.json`:

```json
{
  "mcpServers": {
    "owo-terminal": {
      "command": "node",
      "args": ["/path/to/owo-hardware/host/mcp/dist/cli.js"]
    }
  }
}
```

### 7. Zed

Add to `~/.config/zed/settings.json`:

```json
{
  "context_servers": {
    "owo-terminal": {
      "command": {
        "path": "node",
        "args": ["/path/to/owo-hardware/host/mcp/dist/cli.js"]
      }
    }
  }
}
```

### 8. Goose

Add to `~/.config/goose/config.yaml`:

```yaml
extensions:
  owo-terminal:
    name: OwO Terminal
    type: stdio
    cmd: node
    args:
      - /path/to/owo-hardware/host/mcp/dist/cli.js
    enabled: true
```

### Any Other Stdio MCP Client

Point any MCP client at the local stdio command `node` with argument `/path/to/owo-hardware/host/mcp/dist/cli.js`. No API keys, OAuth tokens, or outbound network access are needed.

## Locked v1 `S1-Audio (V3)` Tools

| Tool | Wire Command | Description |
|---|---|---|
| `set_avatar_state(state, subtitle?, foley?)` | `avatar.set` | Switch Avatar State (`idle`, `thinking`, `working`, `happy`, `alert`, `sleeping`) with optional subtitle (`≤ 64` B) and paired Foley Clip |
| `play_foley(clip_id, volume?)` | `foley.play` | Play built-in (`click_confirm`, `chime_soft`, `pulse_think`, `ding_happy`, `tone_alert`, `whoosh_sleep`) or uploaded `.wav` clip through the `300 Hz` HPF speaker |
| `set_ambient_rgb(mode, color?, brightness?)` | `rgb.set` | Control the `6× SK6812MINI-E` coplanar Diffuser Rim (`follow_avatar`, `breathe`, `pulse`, `solid`, `pad_sync`, `uwu_match`, `off`, hardware-capped `≤ 200 mA`) |
| `show_status_card(title, lines, progress?, accent?)` | `card.show` | Display structured Status Card overlay on the `600×450` AMOLED |
| `clear_card()` | `card.clear` | Dismiss active Status Card and restore active Avatar State |
| `get_terminal_status()` | `device.info` | Read firmware version, `S1-Audio V3` hardware telemetry, audio volume/mute/rail, RGB mA budget, and OwO Pad dock status |

## Configuration & Environment Variables

Optional configuration is loaded from `~/.config/owo/hardware.toml` (mode `0600`, validated against `.owo-spec/schemas/v1/hardware.schema.json`). Environment variables override values from `hardware.toml`:

| Variable | Default | Purpose |
|---|---|---|
| `OWO_SERIAL_PORT` | *(auto-discover)* | Override USB serial port path (e.g. `/dev/cu.usbmodem1101` or `COM5`). When unset, auto-discovery strictly probes Espressif native USB CDC (`VID 0x303A`, skipping CP2102N Port 3 `0x10C4` so auto-reset is never triggered) and verifies the `{"cmd":"hello"}` Wire Protocol v1 handshake. |
| `OWO_RESPONSE_TIMEOUT_MS` | `1500` | Command response timeout in milliseconds (`100..10000`). |

## Unplugged Behavior

If **OwO Terminal** is unplugged, the MCP server stays alive and every tool call returns a structured JSON error (`connected: false`, `error_code: "DEVICE_NOT_CONNECTED"`) instead of crashing. Plugging the device back in resumes automatically on the next tool call.

## Development

Requires Node.js `>= 22.12.0`.

```bash
cd host
npm ci
npm run ci
```
