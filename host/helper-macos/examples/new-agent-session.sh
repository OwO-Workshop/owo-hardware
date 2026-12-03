#!/usr/bin/env bash
# Starts your coding agent in a new terminal session (OwO Mux first, then iTerm2, Ghostty, or Terminal).
# Macro key 1 runs this script out of the box.
#
# Customize via environment variables or by editing the defaults below:
#   AGENT_CMD  — CLI agent command (auto-detects claude/codex/agy/opencode/goose/aider -> $SHELL)
#   TERMINAL   — "owo-mux", "iterm2", "ghostty", "terminal", or "" for automatic detection
set -euo pipefail

FOLDER="$HOME"
TERMINAL="${TERMINAL:-}"
OWO_MUX_SOCK="$HOME/Library/Application Support/owo-mux/control.sock"

if [ -n "${1:-}" ]; then
    FOLDER="$1"
fi

# Extend PATH so launchd-launched scripts can find Homebrew, Cargo, and user-local CLIs.
SEARCH_PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$HOME/.cargo/bin"

find_bin() {
    local name="$1"
    PATH="$SEARCH_PATH" command -v "$name" 2>/dev/null || true
}

resolve_agent_cmd() {
    if [ -n "${AGENT_CMD:-}" ]; then
        printf '%s' "$AGENT_CMD"
        return 0
    fi
    local candidate
    for candidate in claude codex agy opencode goose aider; do
        if [ -n "$(find_bin "$candidate")" ]; then
            printf '%s' "$candidate"
            return 0
        fi
    done
    printf '%s' "${SHELL:-/bin/zsh}"
}

find_owo_mux_bin() {
    local bin
    bin="$(find_bin owo-mux)"
    if [ -n "$bin" ]; then
        printf '%s' "$bin"
        return 0
    fi
    local app_bin
    for app_bin in \
        "/Applications/OwO Mux.app/Contents/MacOS/owo-mux" \
        "$HOME/Applications/OwO Mux.app/Contents/MacOS/owo-mux"; do
        if [ -x "$app_bin" ]; then
            printf '%s' "$app_bin"
            return 0
        fi
    done
    return 1
}

is_live_owo_mux_socket() {
    [ -S "$OWO_MUX_SOCK" ] && [ ! -L "$OWO_MUX_SOCK" ] && [ -O "$OWO_MUX_SOCK" ]
}

has_app() {
    [ -d "/Applications/$1.app" ] || [ -d "$HOME/Applications/$1.app" ]
}

AGENT="$(resolve_agent_cmd)"
case "$AGENT" in
    *$'\n'*|*$'\r'*)
        printf 'owo-helper: invalid control character in AGENT_CMD\n' >&2
        exit 1
        ;;
esac

if [ -z "$TERMINAL" ] || [ "$TERMINAL" = "owo-mux" ]; then
    if is_live_owo_mux_socket; then
        OWO_MUX_BIN="$(find_owo_mux_bin || true)"
        if [ -n "$OWO_MUX_BIN" ]; then
            if "$OWO_MUX_BIN" ctl sessions create --cwd "$FOLDER" --program "$AGENT" >/dev/null 2>&1; then
                exit 0
            fi
        fi
    fi
    if [ "$TERMINAL" = "owo-mux" ]; then
        printf 'owo-helper: owo-mux is not running or owo-mux binary was not found\n' >&2
        exit 1
    fi
fi

if [ -z "$TERMINAL" ]; then
    if has_app iTerm; then
        TERMINAL="iterm2"
    elif has_app Ghostty; then
        TERMINAL="ghostty"
    else
        TERMINAL="terminal"
    fi
fi

# Pass folder and agent as AppleScript argv parameters so spaces or quotes never cause injection.
case "$TERMINAL" in
iterm2)
    osascript - "$FOLDER" "$AGENT" <<'EOF'
on run {dir, agentCmd}
    set cmd to "cd " & quoted form of dir & " && " & quoted form of agentCmd
    tell application id "com.googlecode.iterm2"
        tell current session of (create window with default profile) to write text cmd
        activate
    end tell
end run
EOF
    ;;
ghostty)
    osascript - "$FOLDER" "$AGENT" <<'EOF'
on run {dir, agentCmd}
    tell application id "com.mitchellh.ghostty"
        set cfg to new surface configuration
        set initial working directory of cfg to dir
        set initial input of cfg to (quoted form of agentCmd) & linefeed
        new window with configuration cfg
        activate
    end tell
end run
EOF
    ;;
*)
    osascript - "$FOLDER" "$AGENT" <<'EOF'
on run {dir, agentCmd}
    tell application id "com.apple.Terminal"
        do script "cd " & quoted form of dir & " && " & quoted form of agentCmd
        activate
    end tell
end run
EOF
    ;;
esac
