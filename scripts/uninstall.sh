#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=0
PURGE_DATA=0
ASSUME_YES=0
HOME_CLEAN=""

BUNDLE_ID="dev.constdecimalserrno.owo-hw-broker"
KEYCHAIN_SERVICES=(
  "dev.constdecimalserrno.owo-hw-broker"
  "dev.constdecimalserrno.owo-hardware"
)
EXACT_PROCESS_NAMES=(
  "owo-hw-broker"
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
  local raw_home="${HOME:-}"
  if [ -z "$raw_home" ]; then
    log_err "HOME is unset or empty."
    return 1
  fi
  case "$raw_home" in
    /*) ;;
    *)
      log_err "HOME must be an absolute path: $raw_home"
      return 1
      ;;
  esac
  case "$raw_home" in
    *$'\n'*)
      log_err "Refusing HOME containing newline characters."
      return 1
      ;;
  esac
  if LC_ALL=C grep -q '[[:cntrl:]]' <<< "$raw_home"; then
    log_err "Refusing HOME containing control characters."
    return 1
  fi

  local stripped="$raw_home"
  while [ "${stripped%/}" != "$stripped" ]; do
    stripped="${stripped%/}"
  done
  if [ -z "$stripped" ] || [ "$stripped" = "/" ]; then
    log_err "Refusing to operate with root HOME: $raw_home"
    return 1
  fi
  case "/$stripped/" in
    */../*)
      log_err "Refusing HOME with parent traversal component: $raw_home"
      return 1
      ;;
  esac
  if [ ! -d "$stripped" ]; then
    log_err "HOME directory does not exist: $stripped"
    return 1
  fi
  HOME_CLEAN="$stripped"
}

validate_path_under_home() {
  local target="$1"

  if [ -z "$target" ] || [ "$target" = "/" ] || [ "$target" = "$HOME_CLEAN" ]; then
    log_err "Refusing unsafe target path: $target"
    return 1
  fi
  case "$target" in
    "${HOME_CLEAN}/"*) ;;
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

  local ancestor="${target%/*}"
  while [ "$ancestor" != "$HOME_CLEAN" ] && [ -n "$ancestor" ] && [ "$ancestor" != "/" ]; do
    if [ -L "$ancestor" ]; then
      log_err "Refusing symlinked parent directory: $ancestor (for target $target)"
      return 1
    fi
    ancestor="${ancestor%/*}"
  done
}

safe_remove_file() {
  local target="$1"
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
  local target="$1"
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
  local plist="$1"
  validate_path_under_home "$plist"

  if [ ! -e "$plist" ] && [ ! -L "$plist" ]; then
    if [ "$DRY_RUN" -eq 1 ]; then
      log_info "[dry-run] LaunchAgent not present (skip): $plist"
    fi
    return 0
  fi

  # Never pass a symlinked plist to launchctl bootout.
  if [ -L "$plist" ]; then
    safe_remove_file "$plist"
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
  rm -f -- "$plist"
  log_info "Removed file: $plist"
}

stop_exact_process() {
  local proc="$1"
  local uid
  uid="$(id -u)"

  if [ "$DRY_RUN" -eq 1 ]; then
    log_info "[dry-run] stop process if running: $proc"
    return 0
  fi
  if command -v pgrep >/dev/null 2>&1 && command -v pkill >/dev/null 2>&1; then
    if pgrep -u "$uid" -x -- "$proc" >/dev/null 2>&1; then
      if pkill -TERM -u "$uid" -x -- "$proc" >/dev/null 2>&1; then
        log_info "Stopped process: $proc"
      fi
    fi
  fi
}

stop_node_mcp_process() {
  local pattern='node.*owo-terminal-mcp'
  local uid
  uid="$(id -u)"

  if [ "$DRY_RUN" -eq 1 ]; then
    log_info "[dry-run] stop process if running: owo-terminal-mcp"
    return 0
  fi
  if command -v pgrep >/dev/null 2>&1 && command -v pkill >/dev/null 2>&1; then
    if pgrep -u "$uid" -f -- "$pattern" >/dev/null 2>&1; then
      if pkill -TERM -u "$uid" -f -- "$pattern" >/dev/null 2>&1; then
        log_info "Stopped process: owo-terminal-mcp"
      fi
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
    if npm uninstall -g -- @owo-workshop/mcp >/dev/null 2>&1; then
      log_info "Uninstalled global npm package: @owo-workshop/mcp"
    fi
  fi
}

delete_keychain_service() {
  local service="$1"
  if [ "$DRY_RUN" -eq 1 ]; then
    log_info "[dry-run] Keychain crypto-shred: security delete-generic-password -s $service"
    return 0
  fi

  if ! command -v security >/dev/null 2>&1; then
    return 0
  fi

  local attempt=0
  local rc=0
  while [ "$attempt" -lt 32 ]; do
    set +e
    security delete-generic-password -s "$service" >/dev/null 2>&1
    rc=$?
    set -e
    if [ "$rc" -eq 0 ]; then
      attempt=$((attempt + 1))
      continue
    fi
    # 44 = errSecItemNotFound on macOS security(1).
    if [ "$rc" -eq 44 ]; then
      break
    fi
    log_err "Keychain crypto-shred failed for service '$service' (security exit $rc); aborting before data deletion."
    return 1
  done

  if [ "$attempt" -eq 32 ]; then
    log_err "Keychain crypto-shred hit safety limit (32 items) for service '$service'; aborting before data deletion."
    return 1
  fi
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
    if tccutil reset All "$BUNDLE_ID" >/dev/null 2>&1; then
      log_info "Reset TCC grants for: $BUNDLE_ID"
    fi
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
  local reply=""
  read -r reply || reply=""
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

  local app_support_dir="${HOME_CLEAN}/Library/Application Support/owo/hardware"
  local config_file="${HOME_CLEAN}/.config/owo/hardware.toml"
  local proc=""
  local service=""

  # Tier-1: Stop daemons/processes, unload LaunchAgents, remove binaries, packages, sockets & caches.
  unload_launch_agent "${HOME_CLEAN}/Library/LaunchAgents/dev.constdecimalserrno.owo-hw-broker.plist"
  unload_launch_agent "${HOME_CLEAN}/Library/LaunchAgents/dev.constdecimalserrno.owo-hardware.plist"

  for proc in "${EXACT_PROCESS_NAMES[@]}"; do
    stop_exact_process "$proc"
  done
  stop_node_mcp_process

  uninstall_global_npm_mcp
  safe_remove_dir "${HOME_CLEAN}/.local/lib/node_modules/@owo-workshop/mcp"
  safe_remove_dir "${HOME_CLEAN}/.local/share/owo/hardware/node_modules/@owo-workshop/mcp"

  safe_remove_file "${HOME_CLEAN}/.local/bin/owo-terminal-mcp"
  safe_remove_file "${HOME_CLEAN}/.local/bin/cad-mcp"
  safe_remove_file "${HOME_CLEAN}/.local/bin/owo-hw-broker"
  safe_remove_file "${HOME_CLEAN}/.cargo/bin/cad-mcp"
  safe_remove_file "${HOME_CLEAN}/.cargo/bin/owo-hw-broker"

  if [ -L "$app_support_dir" ]; then
    if [ "$DRY_RUN" -eq 1 ]; then
      log_info "[dry-run] skipping runtime socket inside symlinked directory: ${app_support_dir}/broker.sock"
    else
      log_info "Skipping runtime socket inside symlinked directory: ${app_support_dir}/broker.sock"
    fi
  else
    safe_remove_file "${app_support_dir}/broker.sock"
  fi
  safe_remove_dir "${HOME_CLEAN}/Library/Caches/owo/hardware"
  safe_remove_dir "${HOME_CLEAN}/Library/Caches/dev.constdecimalserrno.owo-hw-broker"

  if [ "$PURGE_DATA" -eq 1 ]; then
    # Tier-2 Crypto-Shred order (policies/security.md §2):
    # 1. Delete macOS Keychain keys FIRST (fail closed on non-44 errors).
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
