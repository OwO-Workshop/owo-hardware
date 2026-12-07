#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=0
PURGE_DATA=0
ASSUME_YES=0

BUNDLE_ID="dev.constdecimalserrno.owo-hw-broker"
KEYCHAIN_SERVICES=(
  "dev.constdecimalserrno.owo-hw-broker"
  "dev.constdecimalserrno.owo-hardware"
)
PROCESS_NAMES=(
  "owo-hw-broker"
  "owo-terminal-mcp"
  "cad-mcp"
)

usage() {
  cat <<'EOF'
Usage: scripts/uninstall.sh [OPTIONS]

Cleanly uninstall OwO Hardware (OwO Terminal & OwO Pad host footprint).

Options:
  --purge-data   Tier-2 Crypto-Shred: delete macOS Keychain keys FIRST, then
                 remove ~/Library/Application Support/owo/hardware/ and
                 ~/.config/owo/hardware.toml, then reset TCC grants.
  --dry-run      Print every action and path without modifying the system.
  --yes, -y      Skip interactive confirmation (for owo uninstall delegation).
  --help, -h     Show this help message.
EOF
}

log_info() {
  printf '%s\n' "$1"
}

log_err() {
  printf 'error: %s\n' "$1" >&2
}

validate_home() {
  if [ -z "${HOME:-}" ]; then
    log_err "HOME is unset or empty."
    return 1
  fi
  case "$HOME" in
    /*) ;;
    *)
      log_err "HOME must be an absolute path: $HOME"
      return 1
      ;;
  esac
  if [ "$HOME" = "/" ]; then
    log_err "Refusing to operate with HOME=/."
    return 1
  fi
  case "/$HOME/" in
    */../*)
      log_err "Refusing HOME with parent traversal component: $HOME"
      return 1
      ;;
  esac
  if LC_ALL=C grep -q '[[:cntrl:]]' <<< "$HOME"; then
    log_err "Refusing HOME containing control characters."
    return 1
  fi
  if [ ! -d "$HOME" ]; then
    log_err "HOME directory does not exist: $HOME"
    return 1
  fi
}

validate_path_under_home() {
  target="$1"
  home_clean="${HOME%/}"

  if [ -z "$target" ] || [ "$target" = "/" ] || [ "$target" = "$home_clean" ]; then
    log_err "Refusing unsafe target path: $target"
    return 1
  fi
  case "$target" in
    "${home_clean}/"*) ;;
    *)
      log_err "Refusing target outside HOME: $target"
      return 1
      ;;
  esac
  case "/$target/" in
    */../*)
      log_err "Refusing target with parent traversal component: $target"
      return 1
      ;;
  esac

  # Reject any symlinked ancestor strictly between HOME and target.
  ancestor="${target%/*}"
  while [ "$ancestor" != "$home_clean" ] && [ -n "$ancestor" ] && [ "$ancestor" != "/" ]; do
    if [ -L "$ancestor" ]; then
      log_err "Refusing symlinked parent directory: $ancestor (for target $target)"
      return 1
    fi
    ancestor="${ancestor%/*}"
  done
}

safe_remove_file() {
  target="$1"
  validate_path_under_home "$target"

  if [ -L "$target" ]; then
    if [ "$DRY_RUN" -eq 1 ]; then
      log_info "[dry-run] remove symlink: $target"
    else
      rm -f -- "$target"
      log_info "Removed symlink: $target"
    fi
    return 0
  fi

  if [ -e "$target" ]; then
    if [ -d "$target" ]; then
      log_err "Expected file but found directory: $target"
      return 1
    fi
    if [ "$DRY_RUN" -eq 1 ]; then
      log_info "[dry-run] remove file: $target"
    else
      rm -f -- "$target"
      log_info "Removed file: $target"
    fi
  elif [ "$DRY_RUN" -eq 1 ]; then
    log_info "[dry-run] file not present (skip): $target"
  fi
}

safe_remove_dir() {
  target="$1"
  validate_path_under_home "$target"

  if [ -L "$target" ]; then
    if [ "$DRY_RUN" -eq 1 ]; then
      log_info "[dry-run] unlink symlink (will not recurse): $target"
    else
      rm -f -- "$target"
      log_info "Unlinked symlink (did not recurse): $target"
    fi
    return 0
  fi

  if [ -d "$target" ]; then
    if [ "$DRY_RUN" -eq 1 ]; then
      log_info "[dry-run] remove directory: $target"
    else
      rm -rf -- "$target"
      log_info "Removed directory: $target"
    fi
  elif [ -e "$target" ]; then
    if [ "$DRY_RUN" -eq 1 ]; then
      log_info "[dry-run] remove file: $target"
    else
      rm -f -- "$target"
      log_info "Removed file: $target"
    fi
  elif [ "$DRY_RUN" -eq 1 ]; then
    log_info "[dry-run] directory not present (skip): $target"
  fi
}

unload_launch_agent() {
  plist="$1"
  validate_path_under_home "$plist"

  if [ ! -e "$plist" ] && [ ! -L "$plist" ]; then
    if [ "$DRY_RUN" -eq 1 ]; then
      log_info "[dry-run] LaunchAgent not present (skip): $plist"
    fi
    return 0
  fi

  if [ "$DRY_RUN" -eq 1 ]; then
    log_info "[dry-run] launchctl bootout gui/$(id -u) $plist"
    log_info "[dry-run] remove file: $plist"
    return 0
  fi

  if command -v launchctl >/dev/null 2>&1; then
    launchctl bootout "gui/$(id -u)" "$plist" >/dev/null 2>&1 || true
  fi
  safe_remove_file "$plist"
}

stop_process() {
  proc="$1"
  if [ "$DRY_RUN" -eq 1 ]; then
    log_info "[dry-run] stop process if running: $proc"
    return 0
  fi
  if command -v pgrep >/dev/null 2>&1 && command -v pkill >/dev/null 2>&1; then
    if pgrep -x -- "$proc" >/dev/null 2>&1; then
      pkill -TERM -x -- "$proc" >/dev/null 2>&1 || true
      log_info "Stopped process: $proc"
    fi
  fi
}

uninstall_global_npm_mcp() {
  if ! command -v npm >/dev/null 2>&1; then
    if [ "$DRY_RUN" -eq 1 ]; then
      log_info "[dry-run] npm not found; skipping global @owo-workshop/mcp check"
    fi
    return 0
  fi

  if [ "$DRY_RUN" -eq 1 ]; then
    log_info "[dry-run] npm uninstall -g @owo-workshop/mcp (if installed)"
    return 0
  fi

  if npm list -g --depth=0 @owo-workshop/mcp >/dev/null 2>&1; then
    npm uninstall -g -- @owo-workshop/mcp >/dev/null 2>&1 || true
    log_info "Uninstalled global npm package: @owo-workshop/mcp"
  fi
}

delete_keychain_service() {
  service="$1"
  if [ "$DRY_RUN" -eq 1 ]; then
    log_info "[dry-run] Keychain crypto-shred: security delete-generic-password -s $service"
    return 0
  fi

  if ! command -v security >/dev/null 2>&1; then
    return 0
  fi

  # Bound iterations so a misbehaving keychain wrapper cannot loop forever.
  attempt=0
  while [ "$attempt" -lt 32 ]; do
    if ! security delete-generic-password -s "$service" >/dev/null 2>&1; then
      break
    fi
    attempt=$((attempt + 1))
  done
  if [ "$attempt" -gt 0 ]; then
    log_info "Deleted Keychain item(s) for service: $service"
  fi
}

reset_tcc_grants() {
  if [ "$DRY_RUN" -eq 1 ]; then
    log_info "[dry-run] tccutil reset All $BUNDLE_ID"
    return 0
  fi
  if command -v tccutil >/dev/null 2>&1; then
    tccutil reset All "$BUNDLE_ID" >/dev/null 2>&1 || true
    log_info "Reset TCC grants for: $BUNDLE_ID"
  fi
}

confirm_or_abort() {
  if [ "$DRY_RUN" -eq 1 ] || [ "$ASSUME_YES" -eq 1 ]; then
    return 0
  fi
  if [ ! -t 0 ]; then
    log_err "Refusing non-interactive uninstall without --yes (or use --dry-run)."
    exit 1
  fi
  if [ "$PURGE_DATA" -eq 1 ]; then
    printf 'This will remove OwO Hardware AND purge Keychain keys, user data, and config. Proceed? [y/N] '
  else
    printf 'This will remove OwO Hardware binaries, LaunchAgents, and runtime caches (keeping config & data). Proceed? [y/N] '
  fi
  read -r reply
  case "$reply" in
    y|Y|yes|YES) return 0 ;;
    *)
      log_info "Aborted."
      exit 0
      ;;
  esac
}

parse_args() {
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --dry-run)
        DRY_RUN=1
        ;;
      --purge-data)
        PURGE_DATA=1
        ;;
      --yes|-y)
        ASSUME_YES=1
        ;;
      --help|-h)
        usage
        exit 0
        ;;
      *)
        log_err "Unknown option: $1"
        usage >&2
        exit 2
        ;;
    esac
    shift
  done
}

main() {
  parse_args "$@"
  validate_home
  confirm_or_abort

  home_clean="${HOME%/}"
  app_support_dir="${home_clean}/Library/Application Support/owo/hardware"
  config_file="${home_clean}/.config/owo/hardware.toml"

  # Tier-1: Stop daemons/processes, unload LaunchAgents, remove binaries, packages, sockets & caches.
  unload_launch_agent "${home_clean}/Library/LaunchAgents/dev.constdecimalserrno.owo-hw-broker.plist"
  unload_launch_agent "${home_clean}/Library/LaunchAgents/dev.constdecimalserrno.owo-hardware.plist"

  for proc in "${PROCESS_NAMES[@]}"; do
    stop_process "$proc"
  done

  uninstall_global_npm_mcp
  safe_remove_dir "${home_clean}/.local/lib/node_modules/@owo-workshop/mcp"
  safe_remove_dir "${home_clean}/.local/share/owo/hardware/node_modules/@owo-workshop/mcp"

  safe_remove_file "${home_clean}/.local/bin/owo-terminal-mcp"
  safe_remove_file "${home_clean}/.local/bin/cad-mcp"
  safe_remove_file "${home_clean}/.local/bin/owo-hw-broker"
  safe_remove_file "${home_clean}/.cargo/bin/cad-mcp"
  safe_remove_file "${home_clean}/.cargo/bin/owo-hw-broker"

  if [ -L "$app_support_dir" ]; then
    log_info "Skipping runtime socket inside symlinked directory: ${app_support_dir}/broker.sock"
  else
    safe_remove_file "${app_support_dir}/broker.sock"
  fi
  safe_remove_dir "${home_clean}/Library/Caches/owo/hardware"
  safe_remove_dir "${home_clean}/Library/Caches/dev.constdecimalserrno.owo-hw-broker"

  if [ "$PURGE_DATA" -eq 1 ]; then
    # Tier-2 Crypto-Shred order (policies/security.md §2):
    # 1. Delete macOS Keychain keys FIRST.
    for service in "${KEYCHAIN_SERVICES[@]}"; do
      delete_keychain_service "$service"
    done

    # 2. Remove user data directory and config overlay SECOND.
    safe_remove_dir "$app_support_dir"
    safe_remove_file "$config_file"

    # 3. Reset TCC grants THIRD.
    reset_tcc_grants
  elif [ "$DRY_RUN" -eq 1 ]; then
    log_info "[dry-run] Tier-1 preserves user data ($app_support_dir) and config ($config_file)"
  fi
}

main "$@"
