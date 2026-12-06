---
status: accepted
supersedes: 0013-owo-helper-macos-companion
---

# Headless OwO Helper & Unified Configuration via `owo ui hardware` (`ADR-0016`)

> **Historical note (`OwO-Workshop/owo-hardware#120`):** Following this decision, **OwO Helper** was rebranded to **OwO Macros** (`OwO Macros.app`, `brew install --cask owo-macros`, configured via `owo ui macros`) and split out of `host/helper-macos/` into its own standalone repository at [`OwO-Workshop/owo-macros`](https://github.com/OwO-Workshop/owo-macros). This ADR is preserved as historical record of the headless daemon architecture.

**OwO Helper** (`host/helper-macos/`) is a strictly **headless** Apple Silicon (`arm64-apple-macos15`) `LSUIElement` background daemon with **zero menu-bar status item** and **zero native settings or setup windows**. All configuration, hotkey/macro editing, and macOS permission onboarding live in **`owo ui hardware`**, backed by `owo-control`'s single UI transport and OwO Helper's local `0600` `AF_UNIX` Service RPC.

This decision supersedes [`ADR-0013`](./0013-owo-helper-macos-companion.md) and aligns `OwO-Workshop/owo-hardware` with the locked headless OwO Line specification (`OwO-Workshop/owo-spec#12`).

---

## Context & Problem Statement

[`ADR-0013`](./0013-owo-helper-macos-companion.md) absorbed `3-key-claude` into `host/helper-macos/` as an optional macOS daemon while keeping a monochrome menu-bar status item (`NSStatusItem`), a native **Configure Keys** window, and a native **Setup** wizard (`menubar.swift`, `setup.swift`).

On 2026-12-04, `OwO-Workshop/owo-spec#12` locked the entire OwO Line to a **headless** architecture:

- `OwO Mux.app` is the single app window (keeping its standard macOS app menu bar).
- `OwO Speak`'s dictation pill is the single runtime overlay (never settings).
- **No product ships a native settings window, menu-bar status item/menu, or product-private UI transport.**
- Every product's settings, inspector, and approval UI opens through one trusted path: **`owo ui <surface>[/<path>]`**.

Keeping a menu-bar status item and native settings/setup windows in `OwO Helper` contradicts the OwO Line charter, duplicates hotkey/macro configuration across SwiftUI/AppKit and `owo ui hardware`, and creates a second configuration surface outside `owo-control` and `owo mcp`.

---

## Decision

1. **Strictly Headless `LSUIElement` Daemon (Zero Menu Bar, Zero Native Windows):**
   - `OwO Helper` (`OwO Helper.app`, Bundle ID `dev.constdecimalserrno.owo-helper`, `arm64-apple-macos15`) runs as a headless `LSUIElement` background agent with **no `NSStatusItem`**, **no menu-bar menu**, and **no native `NSWindow` settings or setup UI** (code removal tracked in `#118`).
   - It remains strictly optional and owns only OS-level capabilities that a browser sandbox cannot perform:
     - System-wide Carbon global hotkeys (`F13` Hop, `F16`–`F18` Macros, overridable via `~/.config/owo/hotkeys.json`).
     - **OwO Mux**-first focus hopping (`~/Library/Application Support/owo-mux/control.sock`, `<= 500 ms` timeout) with deterministic iTerm2 / Ghostty AppleEvents fallback.
     - Local user-configured `type`, `run`, `script`, and `mux.focus_next_attention` macros in `~/.config/owo/actions.json`.
     - The opt-in headless `dock-window` `AXUIElement` stage-docker CLI subcommand.
   - Talk (`Right Ctrl`) and Confirm (`Return`) continue to work directly over USB HID with zero helper installed.

2. **Single Configuration Path (`owo ui hardware`) & Daemon Launch Lifecycle:**
   - **Unified Hardware Studio (`owo ui hardware`):** All OwO Terminal, OwO Pad, Wooting UwU, and OwO Helper configuration (hotkeys, macros, keypad profiles, permission onboarding) opens exclusively through `owo ui hardware` (served by `owo-control`). When `OwO Mux` is running, the surface opens as a persisted **Mux webview session** over `owo-ui://` (`0600` `AF_UNIX`, 0 TCP ports); otherwise it opens in a hardened loopback browser tab (`127.0.0.1` + 32-hex `X-OwO-Token` + `ui_guard.rs`). Static web **`OwO Studio` (`host/web/`)** remains the public interactive demo and non-Mac Chromium WebSerial/WebHID recovery fallback (`ADR-0004`).
   - **No product-private UI transports:** OwO Helper never hosts an HTTP server, custom URL-scheme write-back, or local `file://` configuration UI.
   - **First launch and relaunch:** On first launch, and whenever the user relaunches an already-running `OwO Helper.app` (e.g., from Finder or Spotlight), Helper opens onboarding/settings by invoking:
     ```bash
     owo ui hardware/setup --detach
     ```
     Login-item autostart (`SMAppService`) opens nothing.
   - **`owo` absent behavior:** If `owo` is not installed or not found on `PATH`, Helper posts a macOS notification containing the install command:
     ```bash
     brew install OwO-Workshop/tap/owo
     ```
     There is **no** fallback window, native UI, or alternate transport.

3. **Permission Onboarding via `0600` `AF_UNIX` Service RPC (`#116`):**
   - Per the `owo-spec` Permission Request Contract, macOS TCC prompts (**Accessibility** and **Automation**) are raised **only by the `OwO Helper` process itself** — never by `owo-control`, `OwO Mux`, or a web page.
   - `OwO Helper` exposes a `0600` `AF_UNIX` Service RPC socket under `~/Library/Application Support/owo/helper/` with same-UID peer verification and bounded request sizes, registered for `owo-control` discovery (`#116`).
   - `owo ui hardware` reaches Helper strictly through `owo-control`'s `/api/svc/<service>/<tool>` proxy under the same token, `ui_guard.rs`, and `mcp-policy.toml` rules as every other OwO service.
   - Required RPC surface:
     - **Status:** Accessibility trusted state, per-target Automation status, and loaded hotkey count + validation errors.
     - **`permissions.request_accessibility`:** Raises the macOS Accessibility TCC prompt in-process from `OwO Helper`.
     - **`permissions.ask_automation {bundle_id}`:** Triggers the Automation TCC prompt for the requested target app from `OwO Helper`.
     - **`settings.open_pane {pane}`:** Opens the matching macOS System Settings privacy pane.
     - **`config.reload`:** Reloads `~/.config/owo/hotkeys.json` and `~/.config/owo/actions.json` and re-registers Carbon hotkeys.

4. **Invariants Carried Forward from `ADR-0013`:**
   - Canonical identity (`OwO Helper.app`, `dev.constdecimalserrno.owo-helper`, Carbon HotKey signature `"owo!"` / `0x6F77_6F21`, log prefix `owo-helper:`).
   - Non-destructive first-launch migration from `~/.config/uwu/actions.json` to `~/.config/owo/actions.json` and retirement of legacy `dev.constdecimalserrno.uwu` instances.
   - **Zero-Network Core:** Local `AF_UNIX` IPC, Carbon HotKeys, AppleEvents, and user-configured local scripts only.
   - **Apple Silicon Only (`arm64-apple-macos15`):** Compiled with `-O -whole-module-optimization` (no `x86_64` slice).
   - **Fail-Closed Safety:** Pure functional core (`src/core.swift`) unit-tested in CI (`macos-15`), zero force unwraps on untrusted input/JSON/IPC, atomic `0700`/`0600` config permissions, and symlink / `..` path-traversal refusal.

---

## Consequences

- `OwO Helper` shrinks to a pure headless `LSUIElement` hotkey/stage-docker daemon with zero AppKit windows or menu-bar chrome, matching the rest of the headless OwO Line.
- Users have one consistent configuration and onboarding surface (`owo ui hardware`, opening in `OwO Mux` when running or a hardened loopback tab otherwise) with full Pillar 5 MCP parity (`owo_hardware_*`).
- macOS TCC grants remain correctly attributed to `OwO Helper.app`'s code signature because prompts are raised in-process via the `0600` `AF_UNIX` Service RPC (`#116`).
- Follow-up implementation work is cleanly sequenced: `#116` adds the `0600` `AF_UNIX` Service RPC, `#117` wires the Hardware Studio bundle, and `#118` removes `menubar.swift` / `setup.swift` and implements the `owo ui hardware/setup --detach` relaunch + missing-`owo` notification flow.
