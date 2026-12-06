# OwO Helper (`host/helper-macos/`)

Optional, zero-network Apple Silicon (`arm64-apple-macos15`) headless macOS global-hotkey daemon for **OwO Pad**, **Wooting UwU**, or any macro keypad.

**OwO Studio** (`host/web/`) and the shared on-demand **`owo ui hardware`** surface own all hardware, keypad, and macro configuration ([`ADR-0004`](../../docs/adr/0004-github-pages-webserial-and-mini-mcp.md), [`.owo-spec/CHARTER.md`](../../.owo-spec/CHARTER.md)). Per [`ADR-0016`](../../docs/adr/0016-headless-owo-helper-and-owo-ui-hardware.md) (superseding [`ADR-0013`](../../docs/adr/0013-owo-helper-macos-companion.md)), **OwO Helper** is a strictly headless `LSUIElement` daemon with no native settings or setup windows, handling only what a browser sandbox cannot: OS-level global hotkeys (`F13` Hop, `F16`–`F18` Macros), **OwO Mux**-first focus hopping, local user-configured script macros, and opt-in `dock-window` stage docking. First launch and relaunch open **`owo ui hardware/setup --detach`** (if `owo` is absent, Helper posts a macOS notification with `brew install OwO-Workshop/tap/owo` and no fallback UI). Accessibility and Automation TCC prompts are raised in-process by Helper on request from `owo ui hardware` over its `0600` `AF_UNIX` Service RPC (`#116`), with **`owo_hardware_*` MCP** providing Pillar 5 Agent-User Action Parity (`prompt-user` Micro-Approval Cards for trust-boundary actions).

## What It Does

| Hotkey | Default Role | Behavior |
|---|---|---|
| `Right Ctrl` | **Talk** | Handled on the keypad directly (pairs with OwO Speak, Wispr Flow, or macOS Dictation — no helper required) |
| `F13` | **Hop** | Probes **OwO Mux** (`~/Library/Application Support/owo-mux/control.sock`, `<= 500 ms`) first (`next-attention` for yellow `needs_attention` or red `error` sessions -> `cycle next`), falling back cleanly to iTerm2 and Ghostty |
| `Return` | **Confirm** | Plain Return directly from the keypad (no helper required) |
| `F16` / `F17` / `F18` | **Macro 1 / 2 / 3** | Executes `~/.config/owo/actions.json` entries: `{"type": "..."}`, `{"run": "..."}`, `{"script": "..."}`, or built-in `{"action": "mux.focus_next_attention"}` |

### Built-In `mux.focus_next_attention` Action

Any Macro key (`F16`–`F18`) can be bound to jump directly to the next yellow (`needs_attention`) or red (`error`) session in **OwO Mux** (including Docked External App Sessions) over `control.sock` (`<= 500 ms`):

```json
[
  {"action": "mux.focus_next_attention"},
  {"type": "yes"},
  {"type": "no"}
]
```

Configure **Focus Next Attention (OwO Mux)** in **`owo ui hardware`**, or bind any **OwO Pad** key (`KC_F13`, `KC_F16`–`KC_F18`) in **`owo ui hardware`** / **OwO Studio** (`#pad`).

### Opt-In Generic `AXUIElement` Stage-Docker (`dock-window`)

**OwO Helper** includes a headless CLI subcommand for **Docked External App Sessions** so **OwO Mux** stays 100% Accessibility-TCC-free:

```bash
"~/Applications/OwO Helper.app/Contents/MacOS/OwOHelper" dock-window \
  --pid <pid> \
  --session-id <id> \
  [--mux-socket <path>]
```

- Dispatches early before the single-instance guard, `SMAppService` login-item check, or Carbon hotkey startup (safe to run alongside the headless daemon).
- Requires macOS Accessibility permission (`AXIsProcessTrusted()`, fail-closed) and verifies `control.sock` is a non-symlink `0600` `AF_UNIX` socket owned by the current UID in a `0700` directory.
- Subscribes to **OwO Mux**'s zero-polling `ctl/watch_stage` NDJSON stream (using `kqueue` for socket reads, `EVFILT_PROC` `NOTE_EXIT` on `--pid`, and `SIGTERM`/`SIGINT`) and positions any non-plugin macOS desktop app window (e.g., KiCad, Blender, OrcaSlicer) via `AXUIElement` (`AXPosition`, `AXSize`, `AXRaise` / hide).
- **Native macOS Full Screen fallback:** When **OwO Mux** reports `native_fullscreen: true` (or the target window reports `AXFullScreen: true`), `dock-window` suppresses `AXPosition`/`AXSize` mutations, logs a single one-shot fallback notice instead of fighting macOS Spaces, and resumes normal positioning automatically when exiting native Full Screen.
- **Hard safety invariants:** Zero synthetic input (`CGEvent`), zero Screen Recording, zero network calls, clean exit on `watch-stage` EOF, target PID exit, or `SIGTERM`/`SIGINT`.

Default macros (`actions.json`):
1. `F16` — `examples/new-agent-session.sh` (honors `$AGENT_CMD` or auto-detects `claude`, `codex`, `agy`, `opencode`, `goose`, `aider` -> `$SHELL`; opens in **OwO Mux** via `owo-mux ctl sessions create --cwd "$FOLDER" --program "$AGENT_CMD"` when live, else iTerm2 / Ghostty / Terminal)
2. `F17` — types `yes` (never presses Return)
3. `F18` — types `no` (never presses Return)

## Keypad Profiles & Configurable Hotkeys

- **Keypad Profiles** (configured via **`owo ui hardware`**, e.g. `owo ui hardware/setup`):
  1. **OwO Pad (3-key)** *(default)* — pairs with **`owo ui hardware`** / **OwO Studio** (`#pad`) for the 1-click **Talk / Hop / Confirm** Vial preset and hold-layer macros (`Hold Hop + Left = F16`, `Hold Hop + Right = F17`, `Hold Confirm + Left = F18`).
  2. **Wooting UwU (6-key)** — provides the Wootility share code, onboard slot 1 instructions, and a 6-key visual reference.
  3. **Custom Keypad / Keyboard** — lists all 6 keycodes and lets you remap Hop + Macro 1–3.
- **Optional `~/.config/owo/hotkeys.json`:** Override the default `F13` + `F16`–`F18` bindings with any unique combination of `F1`–`F20` without touching your plain-array `~/.config/owo/actions.json`:
  ```json
  {
    "hop": "F13",
    "macros": ["F16", "F17", "F18"]
  }
  ```
  Saving from **`owo ui hardware`** writes `~/.config/owo/hotkeys.json` atomically at mode `0600` and triggers Helper's `config.reload` Service RPC (`#116`) to re-register Carbon hotkeys immediately. When the file is absent, OwO Helper defaults cleanly to `F13` + `F16`–`F18`.

## Requirements

- Apple Silicon Mac (`M1`–`M4+`, `arm64-apple-macos15`) running macOS 15 or newer
- Apple Command Line Tools (`xcode-select --install`) for building from source

## Build, Test, Install & Package

Run from the repository root (or inside `host/helper-macos/`):

```bash
# Run pure Swift unit tests (core.swift + tests.swift)
./host/helper-macos/install.sh test

# Build OwO Helper.app without installing
./host/helper-macos/install.sh build

# Build and install into ~/Applications/OwO Helper.app (starts at login)
./host/helper-macos/install.sh

# Build Apple Silicon OwOHelper.dmg without installing
./host/helper-macos/install.sh dmg

# Uninstall app bundles and login item (keeps ~/.config/owo/)
./host/helper-macos/install.sh uninstall
```

## Automatic Migration from Legacy `3-key Claude` / `UwU Helper`

- **On first launch:** If `~/.config/owo/actions.json` does not exist and `~/.config/uwu/actions.json` exists, OwO Helper copies it non-destructively to `~/.config/owo/actions.json` (`0600`), rewrites unmodified legacy `examples/new-claude-session.sh` references to `examples/new-agent-session.sh`, copies custom `~/.config/uwu/scripts/` if present, and leaves `~/.config/uwu/` intact.
- **Process & install retirement:** Running `./host/helper-macos/install.sh` retires legacy `3-key Claude.app` and `UwU Helper.app` (`dev.constdecimalserrno.uwu`), and OwO Helper terminates any running legacy `dev.constdecimalserrno.uwu` instance on startup so hotkeys do not collide.

## Security & Architecture

- **Zero-network core:** Makes zero outbound or inbound network calls. Communicates strictly over local `AF_UNIX` IPC (`control.sock`), Carbon `HIToolbox` hotkeys, AppleEvents, and user-configured local scripts.
- **Headless Daemon & Unified UI Boundary (`ADR-0016`):** `OwO Helper` is a strictly headless `LSUIElement` `arm64` global-hotkey daemon with no native settings/setup windows and no product-private UI transport. All OwO Terminal, OwO Pad, Wooting UwU, and macro configuration lives in **`owo ui hardware`** (opening as an `OwO Mux` webview session over `owo-ui://` -> `0600` `AF_UNIX` when Mux is running, or a hardened loopback browser tab otherwise, with static web `OwO Studio` as public demo / non-Mac recovery fallback) and **`owo_hardware_*` MCP** for Pillar 5 Agent-User Action Parity. TCC permission prompts (Accessibility, Automation) are raised in-process by Helper via its `0600` `AF_UNIX` Service RPC (`#116`).
- **Fail-closed permissions:** `~/.config/owo/` is created `0700`, `actions.json` is written atomically at `0600`, symlinks and `..` script path traversal are rejected, and `control.sock` is verified via `lstat` as a non-symlink `0600` Unix socket owned by the current UID before connecting.
- **Pure functional core:** `src/core.swift` has zero disk/socket/AppKit I/O and is unit-tested by `tests/tests.swift` on every PR (`macos-15` CI).
- **Logging:** View diagnostics with:
  ```bash
  /usr/bin/log stream --style compact --predicate 'eventMessage BEGINSWITH "owo-helper:"'
  ```

## Layout

```text
host/helper-macos/
├── Info.plist              # Bundle ID dev.constdecimalserrno.owo-helper, OwOHelper, macOS 15+
├── actions.json            # Default Macro 1-3 actions
├── install.sh              # Build, test, install, uninstall, dmg, release (arm64 only)
├── src/
│   ├── core.swift          # Pure Hop/Macro decision engine, stage-docker planner, JSON-RPC parsers, migration rewriter
│   ├── stage_docker.swift  # Opt-in generic AXUIElement Stage-Docker (`dock-window`, zero-polling kqueue + watch-stage)
│   ├── main.swift          # Early dock-window dispatch, Carbon hotkeys, local control.sock IPC, AppleScript fallback, relaunch -> owo ui hardware/setup --detach
│   └── icon.swift          # Procedural #101113 + #C8A86B OwO squircle .icns & .dmg background generator
├── examples/
│   ├── new-agent-session.sh
│   ├── scratch-agent.sh
│   ├── new-agent-session.applescript
│   └── open-project.sh
└── tests/
    └── tests.swift         # Pure core unit test suite
```

## License

Apache License 2.0 — see root [`LICENSE`](../../LICENSE).
