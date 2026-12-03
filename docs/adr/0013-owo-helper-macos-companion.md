---
status: accepted
---

# Optional macOS Companion App (OwO Helper) Reconciled with ADR-0004 (`ADR-0013`)

**OwO Studio** (`host/web/`) remains the sole zero-install WebSerial/WebHID hardware configurator per [`ADR-0004`](./0004-github-pages-webserial-and-mini-mcp.md). **OwO Helper** (`host/helper-macos/`, absorbed from `constdecimalserrno/3-key-claude`) is an **optional** native Apple Silicon (`arm64-apple-macos15`) macOS menu-bar companion dedicated strictly to OS-level capabilities a browser sandbox cannot perform: global hotkeys, **OwO Mux**-first / terminal focus hopping, and local user-configured script macros.

---

## Context & Problem Statement

`ADR-0004` rejected a native desktop **hardware configurator** app so firmware stays lean and hardware setup stays a zero-install Chromium WebSerial/WebHID workflow in **OwO Studio**.

At the same time, turning **OwO Pad** (or a **Wooting UwU**) into a one-hand agent remote ("talk, hop, confirm" + 3 macro keys) requires macOS OS-level hooks that a browser tab cannot hold:

1. **System-wide global hotkeys (`F13` Hop, `F16`–`F18` Macros)** that fire while any application has focus (`Carbon.HIToolbox` `RegisterEventHotKey`).
2. **OwO Mux-first session hopping** over the local `0600` Unix domain socket (`~/Library/Application Support/owo-mux/control.sock`) with deterministic fallback to iTerm2 and Ghostty via AppleEvents.
3. **Local script, shell command, and Accessibility text-typing macros** configured in `~/.config/owo/actions.json`.

Keeping these capabilities in a separate legacy repository (`constdecimalserrno/3-key-claude`) split branding (`3-key Claude` / `dev.constdecimalserrno.uwu` / `~/.config/uwu/`), lagged behind `OwO Mux` integration, and coupled default macros to a single coding agent.

---

## Decision

1. **Hard Boundary with `ADR-0004`:**
   - **OwO Studio (`host/web/`)** exclusively owns hardware configuration: OwO Terminal avatars, Status Cards, Foley clips, Ambient RGB, firmware flashing, 1-click Factory Wipe, OwO Pad Vial WebHID keymaps/layers/macros/RGB sync, and the 3D Digital Twin.
   - **OwO Helper (`host/helper-macos/`)** never talks USB CDC/WebSerial/WebHID to OwO hardware and never replaces OwO Studio. It is strictly optional: Talk (`Right Ctrl`) and Confirm (`Return`) work out of the box without installing OwO Helper.
2. **Canonical Identity & Non-Destructive Upgrade:**
   - App bundle: `OwO Helper.app` (`OwOHelper`), Bundle ID `dev.constdecimalserrno.owo-helper`, Carbon HotKey signature `"owo!"` (`0x6F77_6F21`), log prefix `owo-helper:`.
   - Config folder: `~/.config/owo/` (`0700`) and `~/.config/owo/actions.json` (`0600`). On first launch, if `~/.config/owo/actions.json` is absent and `~/.config/uwu/actions.json` exists, OwO Helper copies it non-destructively (rewriting unmodified `examples/new-claude-session.sh` -> `examples/new-agent-session.sh`) and retires any running legacy `dev.constdecimalserrno.uwu` process.
3. **OwO Mux-First Hop & Agent-Agnostic Macros:**
   - On `F13` Hop, OwO Helper probes `~/Library/Application Support/owo-mux/control.sock` non-blockingly (`<= 500 ms` total timeout, verifying a non-symlink `0600` Unix socket owned by the current UID) and dispatches `focus_next_attention` when any session needs attention or `cycle_session` (`direction: "next"`) otherwise. When OwO Mux is absent or has no sessions, Hop falls back cleanly to iTerm2 / Ghostty AppleScript.
   - `examples/new-agent-session.sh` honors `$AGENT_CMD` (auto-detecting `claude`, `codex`, `agy`, `opencode`, `goose`, `aider` -> `$SHELL`) and invokes `owo-mux ctl sessions create --cwd "$FOLDER" --program "$AGENT_CMD"` first when `control.sock` is live.
4. **Core Pillar Enforcement:**
   - **Zero-Network Core:** Local `AF_UNIX` IPC, Carbon HotKeys, AppleEvents, and user-configured local scripts only. Zero telemetry, zero update pings, zero external dependencies.
   - **Apple Silicon Only (`arm64-apple-macos15`):** Compiled natively with `-O -whole-module-optimization` for `arm64-apple-macos15.0` (no Intel `x86_64` slice or universal `lipo` archive).
   - **Fail-Closed Safety:** Pure functional core (`src/core.swift`) unit-tested in CI (`macos-15`), zero force unwraps on untrusted input/paths/JSON, `0700`/`0600` atomic config writes, symlink and `..` path-traversal refusal.

---

## Legacy Repository Archival Plan (Queued Post-`TERM-04`)

`constdecimalserrno/3-key-claude` remains untouched until `TERM-04` (OwO Pad `F13` keymap + Setup wizard keypad profiles) merges. Once `TERM-04` lands, replace `constdecimalserrno/3-key-claude/README.md` with the prepared redirect notice below and archive the repository on GitHub:

```markdown
# Archived: Moved to OwO Helper (`OwO-Workshop/owo-hardware`)

`3-key-claude` has been absorbed into **The OwO Line** as **OwO Helper**:

- **New home:** https://github.com/OwO-Workshop/owo-hardware/tree/main/host/helper-macos
- **What changed:** Rebranded to `OwO Helper.app` (`dev.constdecimalserrno.owo-helper`), Apple Silicon (`arm64-apple-macos15`), **OwO Mux**-first Hop (`control.sock`) with iTerm2/Ghostty fallback, agent-agnostic macros (`examples/new-agent-session.sh`), and automatic non-destructive migration from `~/.config/uwu/` to `~/.config/owo/`.
- **Upgrading:** Run `./host/helper-macos/install.sh` from `OwO-Workshop/owo-hardware`; it automatically retires legacy `3-key Claude.app` / `UwU Helper.app` installs and migrates your existing `~/.config/uwu/actions.json`.
```

---

## Consequences

- Users who only want hardware configuration use **OwO Studio** in Chromium with zero install (`ADR-0004` intact).
- macOS Apple Silicon users who want one-hand Hop + Macro keys install **OwO Helper** directly from `host/helper-macos/` with zero network calls and automatic migration from legacy `3-key Claude`.
- Both `OwO Pad` and `Wooting UwU` share one clean, Apache-2.0, agent-agnostic macOS helper tested in CI on `macos-15`.
