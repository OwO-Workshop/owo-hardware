# OwO Helper (`host/helper-macos/`)

Optional, zero-network Apple Silicon (`arm64-apple-macos15`) macOS menu-bar companion for **OwO Pad**, **Wooting UwU**, or any macro keypad.

**OwO Studio** (`host/web/`) and the on-demand **`owo ui hardware`** local WebView remain the hardware configurators ([`ADR-0004`](../../docs/adr/0004-github-pages-webserial-and-mini-mcp.md), [`.owo-spec/CHARTER.md`](../../.owo-spec/CHARTER.md)). Under the locked **Unified Local-WebView UI Architecture** and **Pillar 5 MCP Parity**, **OwO Helper** stays a lean, headless Apple Silicon (`arm64`) global-hotkey daemon & monochrome menu-bar status item (zero expanded SwiftUI settings UI) handling only what a browser sandbox cannot ([`ADR-0013`](../../docs/adr/0013-owo-helper-macos-companion.md)): OS-level global hotkeys (`F13` Hop, `F16`–`F18` Macros), **OwO Mux**-first focus hopping, and local user-configured script macros. All future hardware, **OwO Pad**, **Wooting UwU**, and macro configuration unifies into the shared **`owo ui hardware`** local WebView (`.owo-spec/ui-kit/` + `.owo-spec/themes/`) and **`owo_hardware_*` MCP** (`owo-hw-broker`, with `prompt-user` Micro-Approval Cards for trust-boundary actions).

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

Select **Action -> Focus Next Attention (OwO Mux)** in **Configure keys…**, or bind any **OwO Pad** key (`KC_F13`, `KC_F16`–`KC_F18`) in **OwO Studio** (`#pad`).

### Opt-In Generic `AXUIElement` Stage-Docker (`dock-window`)

**OwO Helper** includes a headless CLI subcommand for **Docked External App Sessions** so **OwO Mux** stays 100% Accessibility-TCC-free:

```bash
"~/Applications/OwO Helper.app/Contents/MacOS/OwOHelper" dock-window \
  --pid <pid> \
  --session-id <id> \
  [--mux-socket <path>]
```

- Dispatches early before the menu-bar single-instance guard, `SMAppService` login-item check, or Carbon hotkey startup (zero menu-bar icon, safe to run alongside the menu-bar helper).
- Requires macOS Accessibility permission (`AXIsProcessTrusted()`, fail-closed) and verifies `control.sock` is a non-symlink `0600` `AF_UNIX` socket owned by the current UID in a `0700` directory.
- Subscribes to **OwO Mux**'s zero-polling `ctl/watch_stage` NDJSON stream (using `kqueue` for socket reads, `EVFILT_PROC` `NOTE_EXIT` on `--pid`, and `SIGTERM`/`SIGINT`) and positions any non-plugin macOS desktop app window (e.g., KiCad, Blender, OrcaSlicer) via `AXUIElement` (`AXPosition`, `AXSize`, `AXRaise` / hide).
- **Native macOS Full Screen fallback:** When **OwO Mux** reports `native_fullscreen: true` (or the target window reports `AXFullScreen: true`), `dock-window` suppresses `AXPosition`/`AXSize` mutations, logs a single one-shot fallback notice instead of fighting macOS Spaces, and resumes normal positioning automatically when exiting native Full Screen.
- **Hard safety invariants:** Zero synthetic input (`CGEvent`), zero Screen Recording, zero network calls, clean exit on `watch-stage` EOF, target PID exit, or `SIGTERM`/`SIGINT`.

Default macros (`actions.json`):
1. `F16` — `examples/new-agent-session.sh` (honors `$AGENT_CMD` or auto-detects `claude`, `codex`, `agy`, `opencode`, `goose`, `aider` -> `$SHELL`; opens in **OwO Mux** via `owo-mux ctl sessions create --cwd "$FOLDER" --program "$AGENT_CMD"` when live, else iTerm2 / Ghostty / Terminal)
2. `F17` — types `yes` (never presses Return)
3. `F18` — types `no` (never presses Return)

## Keypad Profiles & Configurable Hotkeys

- **Setup Step 2 Keypad Profiles** (persisted in `UserDefaults` and reflected in the Configure Keys window):
  1. **OwO Pad (3-key)** *(default)* — links straight to **OwO Studio** (`#pad`) for the 1-click **Talk / Hop / Confirm** Vial preset, documents hold-layer macros (`Hold Hop + Left = F16`, `Hold Hop + Right = F17`, `Hold Confirm + Left = F18`), and verifies Talk, Hop, and Confirm live.
  2. **Wooting UwU (6-key)** — shows the Wootility share code, onboard slot 1 instructions, and a 6-key visual reference.
  3. **Custom Keypad / Keyboard** — lists all 6 keycodes, runs live verification, and lets you remap Hop + Macro 1–3 inline.
- **Optional `~/.config/owo/hotkeys.json`:** Override the default `F13` + `F16`–`F18` bindings with any unique combination of `F1`–`F20` without touching your plain-array `~/.config/owo/actions.json`:
  ```json
  {
    "hop": "F13",
    "macros": ["F16", "F17", "F18"]
  }
  ```
  Saving from Setup or Configure Keys writes `~/.config/owo/hotkeys.json` atomically at mode `0600` and re-registers Carbon hotkeys immediately. When the file is absent, OwO Helper defaults cleanly to `F13` + `F16`–`F18`.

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
- **Unified UI & Pillar 5 MCP boundary:** `OwO Helper` stays a tiny headless `arm64` global-hotkey daemon (zero expanded SwiftUI settings windows). Ongoing OwO Terminal, OwO Pad, Wooting UwU, and macro configuration unifies in the shared **`owo ui hardware`** WebView (inside `OwO Mux` over `owo-ui://` -> `0600` `AF_UNIX` or standalone loopback browser, with static web `OwO Studio` as public demo / non-Mac recovery fallback) and **`owo_hardware_*` MCP** for 100% Agent-User Action Parity (`~/.config/owo/hardware.toml` `[helper]` migrating legacy `~/.config/owo/actions.json`).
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
│   ├── main.swift          # Early dock-window dispatch, Carbon hotkeys, local control.sock IPC, AppleScript fallback
│   ├── menubar.swift       # 18x18 pt monochrome OwO template icon & Configure Keys window
│   ├── setup.swift         # Guided first-run setup wizard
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
