#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
UNINSTALL_SCRIPT="${SCRIPT_DIR}/uninstall.sh"

FAILURES=0

pass() {
  printf 'PASS: %s\n' "$1"
}

fail() {
  printf 'FAIL: %s\n' "$1" >&2
  FAILURES=$((FAILURES + 1))
}

assert_exists() {
  if [ -e "$1" ] || [ -L "$1" ]; then
    return 0
  fi
  fail "expected path to exist: $1"
}

assert_not_exists() {
  if [ ! -e "$1" ] && [ ! -L "$1" ]; then
    return 0
  fi
  fail "expected path to be removed: $1"
}

assert_contains() {
  local haystack="$1"
  local needle="$2"
  local label="$3"
  case "$haystack" in
    *"$needle"*) return 0 ;;
    *) fail "${label}: expected output to contain '${needle}'" ;;
  esac
}

TEST_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/owo-uninstall-test.XXXXXX")"
cleanup() {
  rm -rf -- "$TEST_ROOT"
}
trap cleanup EXIT INT TERM

# 1. Script exists, is executable, and passes Bash syntax check
if [ ! -x "$UNINSTALL_SCRIPT" ]; then
  fail "scripts/uninstall.sh must exist and be executable"
  exit 1
fi
if bash -n "$UNINSTALL_SCRIPT"; then
  pass "bash -n syntax check"
else
  fail "bash -n syntax check"
fi

# 2. --help succeeds and unknown flags fail closed
if help_out="$("$UNINSTALL_SCRIPT" --help 2>&1)"; then
  assert_contains "$help_out" "--purge-data" "--help output"
  assert_contains "$help_out" "--dry-run" "--help output"
  assert_contains "$help_out" "--yes" "--help output"
  pass "--help flag"
else
  fail "--help exited non-zero"
fi

if "$UNINSTALL_SCRIPT" --unknown-flag >/dev/null 2>&1; then
  fail "unknown flag must fail closed"
else
  pass "unknown flag fails closed"
fi

# 3. Non-interactive run without --yes or --dry-run must fail closed
FAKE_HOME_GUARD="${TEST_ROOT}/home-guard"
mkdir -p -- "$FAKE_HOME_GUARD"
if HOME="$FAKE_HOME_GUARD" "$UNINSTALL_SCRIPT" </dev/null >/dev/null 2>&1; then
  fail "non-interactive run without --yes must fail closed"
else
  pass "non-interactive guard without --yes"
fi

# 4. --dry-run and --purge-data --dry-run do not modify filesystem
FAKE_HOME_DRY="${TEST_ROOT}/home with spaces"
mkdir -p -- \
  "$FAKE_HOME_DRY/Library/LaunchAgents" \
  "$FAKE_HOME_DRY/Library/Application Support/owo/hardware" \
  "$FAKE_HOME_DRY/Library/Caches/owo/hardware" \
  "$FAKE_HOME_DRY/.config/owo" \
  "$FAKE_HOME_DRY/.local/bin"
: > "$FAKE_HOME_DRY/Library/LaunchAgents/dev.constdecimalserrno.owo-hw-broker.plist"
: > "$FAKE_HOME_DRY/Library/Application Support/owo/hardware/control.sock"
: > "$FAKE_HOME_DRY/Library/Application Support/owo/hardware/broker.sock"
: > "$FAKE_HOME_DRY/Library/Application Support/owo/hardware/vault.owoe"
: > "$FAKE_HOME_DRY/.config/owo/hardware.toml"
: > "$FAKE_HOME_DRY/.local/bin/owo-terminal-mcp"

dry_out="$(HOME="${FAKE_HOME_DRY}///" "$UNINSTALL_SCRIPT" --dry-run 2>&1)"
assert_contains "$dry_out" "[dry-run]" "tier-1 dry-run"
assert_exists "$FAKE_HOME_DRY/Library/LaunchAgents/dev.constdecimalserrno.owo-hw-broker.plist"
assert_exists "$FAKE_HOME_DRY/Library/Application Support/owo/hardware/control.sock"
assert_exists "$FAKE_HOME_DRY/Library/Application Support/owo/hardware/broker.sock"
assert_exists "$FAKE_HOME_DRY/.config/owo/hardware.toml"
assert_exists "$FAKE_HOME_DRY/.local/bin/owo-terminal-mcp"
pass "tier-1 --dry-run (with spaces + trailing slashes) leaves system untouched"

purge_dry_out="$(HOME="$FAKE_HOME_DRY" "$UNINSTALL_SCRIPT" --purge-data --dry-run 2>&1)"
assert_contains "$purge_dry_out" "Keychain" "tier-2 dry-run mentions Keychain"
assert_contains "$purge_dry_out" "hardware.toml" "tier-2 dry-run mentions hardware.toml"
assert_contains "$purge_dry_out" "tccutil" "tier-2 dry-run mentions tccutil"
assert_exists "$FAKE_HOME_DRY/Library/Application Support/owo/hardware/vault.owoe"
assert_exists "$FAKE_HOME_DRY/.config/owo/hardware.toml"
pass "tier-2 --purge-data --dry-run leaves system untouched"

# Create mock bin dir to capture exact external command calls & ordering
MOCK_BIN="${TEST_ROOT}/mock-bin"
MOCK_LOG="${TEST_ROOT}/mock-calls.log"
mkdir -p -- "$MOCK_BIN"

cat > "${MOCK_BIN}/launchctl" <<EOF
#!/usr/bin/env bash
printf 'launchctl %s\n' "\$*" >> "${MOCK_LOG}"
exit 0
EOF
cat > "${MOCK_BIN}/security" <<EOF
#!/usr/bin/env bash
printf 'security %s\n' "\$*" >> "${MOCK_LOG}"
exit 44
EOF
cat > "${MOCK_BIN}/tccutil" <<EOF
#!/usr/bin/env bash
printf 'tccutil %s\n' "\$*" >> "${MOCK_LOG}"
exit 0
EOF
cat > "${MOCK_BIN}/npm" <<EOF
#!/usr/bin/env bash
printf 'npm %s\n' "\$*" >> "${MOCK_LOG}"
exit 0
EOF
cat > "${MOCK_BIN}/pgrep" <<EOF
#!/usr/bin/env bash
exit 1
EOF
chmod +x "${MOCK_BIN}/launchctl" "${MOCK_BIN}/security" "${MOCK_BIN}/tccutil" "${MOCK_BIN}/npm" "${MOCK_BIN}/pgrep"

# 5. Tier-1 removal (--yes): removes binaries, LaunchAgents, socket, caches; preserves config & user data
FAKE_HOME_T1="${TEST_ROOT}/home-t1"
mkdir -p -- \
  "$FAKE_HOME_T1/Library/LaunchAgents" \
  "$FAKE_HOME_T1/Library/Application Support/owo/hardware" \
  "$FAKE_HOME_T1/Library/Caches/owo/hardware" \
  "$FAKE_HOME_T1/Library/Caches/dev.constdecimalserrno.owo-hw-broker" \
  "$FAKE_HOME_T1/.config/owo" \
  "$FAKE_HOME_T1/.local/bin" \
  "$FAKE_HOME_T1/.cargo/bin" \
  "$FAKE_HOME_T1/.local/lib/node_modules/@owo-workshop/mcp"
: > "$FAKE_HOME_T1/Library/LaunchAgents/dev.constdecimalserrno.owo-hw-broker.plist"
: > "$FAKE_HOME_T1/Library/Application Support/owo/hardware/control.sock"
: > "$FAKE_HOME_T1/Library/Application Support/owo/hardware/broker.sock"
printf 'keep-me\n' > "$FAKE_HOME_T1/Library/Application Support/owo/hardware/vault.owoe"
printf 'schema_version = 1\n' > "$FAKE_HOME_T1/.config/owo/hardware.toml"
: > "$FAKE_HOME_T1/.local/bin/cad-mcp"
: > "$FAKE_HOME_T1/.local/bin/owo-terminal-mcp"
: > "$FAKE_HOME_T1/.local/bin/owo-hw-broker"
: > "$FAKE_HOME_T1/.cargo/bin/cad-mcp"
: > "$FAKE_HOME_T1/.cargo/bin/owo-hw-broker"
: > "$FAKE_HOME_T1/.local/lib/node_modules/@owo-workshop/mcp/index.js"

: > "$MOCK_LOG"
HOME="$FAKE_HOME_T1" PATH="${MOCK_BIN}:${PATH}" "$UNINSTALL_SCRIPT" --yes >/dev/null

assert_not_exists "$FAKE_HOME_T1/Library/LaunchAgents/dev.constdecimalserrno.owo-hw-broker.plist"
assert_not_exists "$FAKE_HOME_T1/Library/Application Support/owo/hardware/control.sock"
assert_not_exists "$FAKE_HOME_T1/Library/Application Support/owo/hardware/broker.sock"
assert_not_exists "$FAKE_HOME_T1/Library/Caches/owo/hardware"
assert_not_exists "$FAKE_HOME_T1/Library/Caches/dev.constdecimalserrno.owo-hw-broker"
assert_exists "$FAKE_HOME_T1/.local/bin/cad-mcp"
assert_not_exists "$FAKE_HOME_T1/.local/bin/owo-terminal-mcp"
assert_not_exists "$FAKE_HOME_T1/.local/bin/owo-hw-broker"
assert_exists "$FAKE_HOME_T1/.cargo/bin/cad-mcp"
assert_not_exists "$FAKE_HOME_T1/.cargo/bin/owo-hw-broker"
assert_not_exists "$FAKE_HOME_T1/.local/lib/node_modules/@owo-workshop/mcp"
assert_exists "$FAKE_HOME_T1/Library/Application Support/owo/hardware/vault.owoe"
assert_exists "$FAKE_HOME_T1/.config/owo/hardware.toml"
if grep -q '^security ' "$MOCK_LOG" || grep -q '^tccutil ' "$MOCK_LOG"; then
  fail "tier-1 must not call security or tccutil"
else
  pass "tier-1 removes runtime footprint and preserves user data/config"
fi

# 6. Tier-2 removal (--purge-data --yes): strict Crypto-Shred order (Keychain -> Data/Config -> TCC)
FAKE_HOME_T2="${TEST_ROOT}/home-t2"
mkdir -p -- \
  "$FAKE_HOME_T2/Library/Application Support/owo/hardware" \
  "$FAKE_HOME_T2/.config/owo"
printf 'secret-vault\n' > "$FAKE_HOME_T2/Library/Application Support/owo/hardware/vault.owoe"
printf 'schema_version = 1\n' > "$FAKE_HOME_T2/.config/owo/hardware.toml"

: > "$MOCK_LOG"
cat > "${MOCK_BIN}/security" <<EOF
#!/usr/bin/env bash
if [ -f "${FAKE_HOME_T2}/Library/Application Support/owo/hardware/vault.owoe" ]; then
  printf 'security-before-data %s\n' "\$*" >> "${MOCK_LOG}"
else
  printf 'security-AFTER-data-BUG %s\n' "\$*" >> "${MOCK_LOG}"
fi
exit 44
EOF
cat > "${MOCK_BIN}/tccutil" <<EOF
#!/usr/bin/env bash
if [ ! -e "${FAKE_HOME_T2}/Library/Application Support/owo/hardware" ] && [ ! -e "${FAKE_HOME_T2}/.config/owo/hardware.toml" ]; then
  printf 'tccutil-after-data %s\n' "\$*" >> "${MOCK_LOG}"
else
  printf 'tccutil-BEFORE-data-BUG %s\n' "\$*" >> "${MOCK_LOG}"
fi
exit 0
EOF
chmod +x "${MOCK_BIN}/security" "${MOCK_BIN}/tccutil"

HOME="$FAKE_HOME_T2" PATH="${MOCK_BIN}:${PATH}" "$UNINSTALL_SCRIPT" --purge-data --yes >/dev/null

assert_not_exists "$FAKE_HOME_T2/Library/Application Support/owo/hardware"
assert_not_exists "$FAKE_HOME_T2/.config/owo/hardware.toml"

log_contents="$(cat "$MOCK_LOG")"
assert_contains "$log_contents" "security-before-data delete-generic-password -s dev.constdecimalserrno.owo-hw-broker" "tier-2 broker keychain first"
assert_contains "$log_contents" "security-before-data delete-generic-password -s dev.constdecimalserrno.owo-hardware" "tier-2 hardware keychain first"
assert_contains "$log_contents" "tccutil-after-data reset All dev.constdecimalserrno.owo-hw-broker" "tier-2 tccutil after data deletion"
if grep -qE 'security-AFTER-data-BUG|tccutil-BEFORE-data-BUG' "$MOCK_LOG"; then
  fail "tier-2 violated crypto-shred order"
else
  pass "tier-2 crypto-shred order verified (Keychain -> Data/Config -> TCC)"
fi

# 7. Tier-2 fails closed if Keychain returns non-44 error (does NOT delete vault)
FAKE_HOME_KCFAIL="${TEST_ROOT}/home-kcfail"
mkdir -p -- "$FAKE_HOME_KCFAIL/Library/Application Support/owo/hardware"
printf 'keep-on-kc-error\n' > "$FAKE_HOME_KCFAIL/Library/Application Support/owo/hardware/vault.owoe"

cat > "${MOCK_BIN}/security" <<EOF
#!/usr/bin/env bash
exit 36
EOF
chmod +x "${MOCK_BIN}/security"

if HOME="$FAKE_HOME_KCFAIL" PATH="${MOCK_BIN}:${PATH}" "$UNINSTALL_SCRIPT" --purge-data --yes >/dev/null 2>&1; then
  fail "tier-2 must fail closed on non-44 Keychain error"
else
  assert_exists "$FAKE_HOME_KCFAIL/Library/Application Support/owo/hardware/vault.owoe"
  pass "tier-2 fails closed on Keychain error without deleting vault"
fi

# Restore mock security to return 44 (errSecItemNotFound)
cat > "${MOCK_BIN}/security" <<EOF
#!/usr/bin/env bash
exit 44
EOF
chmod +x "${MOCK_BIN}/security"

# 8. Symlink & path safety: symlinked ancestor dir must fail closed and never delete target
FAKE_HOME_SYM="${TEST_ROOT}/home-sym"
INNOCENT_DIR="${TEST_ROOT}/innocent-target"
mkdir -p -- "$FAKE_HOME_SYM/.config" "$INNOCENT_DIR"
printf 'do-not-delete\n' > "${INNOCENT_DIR}/hardware.toml"
ln -s -- "$INNOCENT_DIR" "$FAKE_HOME_SYM/.config/owo"

if HOME="$FAKE_HOME_SYM" PATH="${MOCK_BIN}:${PATH}" "$UNINSTALL_SCRIPT" --purge-data --yes >/dev/null 2>&1; then
  fail "symlinked parent directory ~/.config/owo must fail closed"
else
  assert_exists "${INNOCENT_DIR}/hardware.toml"
  pass "symlinked parent directory rejected fail-closed without touching target"
fi

# 9. Symlink at target directory itself must unlink only the symlink, not recurse into target
FAKE_HOME_SYMTARGET="${TEST_ROOT}/home-symtarget"
INNOCENT_VAULT="${TEST_ROOT}/innocent-vault"
mkdir -p -- "$FAKE_HOME_SYMTARGET/Library/Application Support/owo" "$INNOCENT_VAULT"
printf 'precious\n' > "${INNOCENT_VAULT}/keep.txt"
ln -s -- "$INNOCENT_VAULT" "$FAKE_HOME_SYMTARGET/Library/Application Support/owo/hardware"

HOME="$FAKE_HOME_SYMTARGET" PATH="${MOCK_BIN}:${PATH}" "$UNINSTALL_SCRIPT" --purge-data --yes >/dev/null
assert_not_exists "$FAKE_HOME_SYMTARGET/Library/Application Support/owo/hardware"
assert_exists "${INNOCENT_VAULT}/keep.txt"
pass "symlink target unlinked without recursing into symlink destination"

# 9b. Symlinked app_support_dir skips control.sock and broker.sock removal in Tier-1
FAKE_HOME_SYMSOCK="${TEST_ROOT}/home-symsock"
INNOCENT_SOCK_DIR="${TEST_ROOT}/innocent-sock-dir"
mkdir -p -- "$FAKE_HOME_SYMSOCK/Library/Application Support/owo" "$INNOCENT_SOCK_DIR"
: > "${INNOCENT_SOCK_DIR}/control.sock"
: > "${INNOCENT_SOCK_DIR}/broker.sock"
ln -s -- "$INNOCENT_SOCK_DIR" "$FAKE_HOME_SYMSOCK/Library/Application Support/owo/hardware"

sym_sock_out="$(HOME="$FAKE_HOME_SYMSOCK" PATH="${MOCK_BIN}:${PATH}" "$UNINSTALL_SCRIPT" --yes 2>&1)"
assert_exists "${INNOCENT_SOCK_DIR}/control.sock"
assert_exists "${INNOCENT_SOCK_DIR}/broker.sock"
assert_contains "$sym_sock_out" "control.sock" "symlinked app_support_dir skips control.sock"
assert_contains "$sym_sock_out" "broker.sock" "symlinked app_support_dir skips broker.sock"
pass "symlinked app_support_dir skips both control.sock and broker.sock"

# 10. Symlinked LaunchAgent plist must be unlinked without passing to launchctl bootout
FAKE_HOME_SYMPLIST="${TEST_ROOT}/home-symplist"
INNOCENT_PLIST="${TEST_ROOT}/innocent.plist"
mkdir -p -- "$FAKE_HOME_SYMPLIST/Library/LaunchAgents"
printf '<plist/>\n' > "$INNOCENT_PLIST"
ln -s -- "$INNOCENT_PLIST" "$FAKE_HOME_SYMPLIST/Library/LaunchAgents/dev.constdecimalserrno.owo-hw-broker.plist"

: > "$MOCK_LOG"
HOME="$FAKE_HOME_SYMPLIST" PATH="${MOCK_BIN}:${PATH}" "$UNINSTALL_SCRIPT" --yes >/dev/null
assert_not_exists "$FAKE_HOME_SYMPLIST/Library/LaunchAgents/dev.constdecimalserrno.owo-hw-broker.plist"
assert_exists "$INNOCENT_PLIST"
if grep -q '^launchctl ' "$MOCK_LOG"; then
  fail "symlinked plist must not be passed to launchctl"
else
  pass "symlinked LaunchAgent plist unlinked without invoking launchctl"
fi

# 11. Invalid HOME (root, double-slash root, traversal, embedded newline) fails closed
if HOME="/" "$UNINSTALL_SCRIPT" --dry-run >/dev/null 2>&1; then
  fail "HOME=/ must fail closed"
else
  pass "HOME=/ fails closed"
fi

if HOME="//" "$UNINSTALL_SCRIPT" --dry-run >/dev/null 2>&1; then
  fail "HOME=// must fail closed"
else
  pass "HOME=// fails closed"
fi

if HOME="${TEST_ROOT}/../bad" "$UNINSTALL_SCRIPT" --dry-run >/dev/null 2>&1; then
  fail "HOME with .. traversal must fail closed"
else
  pass "HOME with .. traversal fails closed"
fi

if HOME=$'/tmp/a\n/tmp/b' "$UNINSTALL_SCRIPT" --dry-run >/dev/null 2>&1; then
  fail "HOME with embedded newline must fail closed"
else
  pass "HOME with embedded newline fails closed"
fi

# 12. Idempotency on an already-clean HOME
FAKE_HOME_CLEAN="${TEST_ROOT}/home-clean"
mkdir -p -- "$FAKE_HOME_CLEAN"
HOME="$FAKE_HOME_CLEAN" PATH="${MOCK_BIN}:${PATH}" "$UNINSTALL_SCRIPT" --purge-data --yes >/dev/null
pass "idempotent on already-clean HOME"

if [ "$FAILURES" -ne 0 ]; then
  printf '%d test(s) failed.\n' "$FAILURES" >&2
  exit 1
fi

printf 'All uninstall.sh tests passed.\n'
