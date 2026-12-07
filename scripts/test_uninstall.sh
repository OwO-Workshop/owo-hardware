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
  return 1
}

assert_not_exists() {
  if [ ! -e "$1" ] && [ ! -L "$1" ]; then
    return 0
  fi
  fail "expected path to be removed: $1"
  return 1
}

assert_contains() {
  haystack="$1"
  needle="$2"
  label="$3"
  case "$haystack" in
    *"$needle"*) return 0 ;;
    *)
      fail "${label}: expected output to contain '${needle}'"
      return 1
      ;;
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
FAKE_HOME_DRY="${TEST_ROOT}/home-dry"
mkdir -p -- \
  "$FAKE_HOME_DRY/Library/LaunchAgents" \
  "$FAKE_HOME_DRY/Library/Application Support/owo/hardware" \
  "$FAKE_HOME_DRY/Library/Caches/owo/hardware" \
  "$FAKE_HOME_DRY/.config/owo" \
  "$FAKE_HOME_DRY/.local/bin"
: > "$FAKE_HOME_DRY/Library/LaunchAgents/dev.constdecimalserrno.owo-hw-broker.plist"
: > "$FAKE_HOME_DRY/Library/Application Support/owo/hardware/broker.sock"
: > "$FAKE_HOME_DRY/Library/Application Support/owo/hardware/vault.owoe"
: > "$FAKE_HOME_DRY/.config/owo/hardware.toml"
: > "$FAKE_HOME_DRY/.local/bin/cad-mcp"

dry_out="$(HOME="$FAKE_HOME_DRY" "$UNINSTALL_SCRIPT" --dry-run 2>&1)"
assert_contains "$dry_out" "[dry-run]" "tier-1 dry-run"
assert_exists "$FAKE_HOME_DRY/Library/LaunchAgents/dev.constdecimalserrno.owo-hw-broker.plist"
assert_exists "$FAKE_HOME_DRY/Library/Application Support/owo/hardware/broker.sock"
assert_exists "$FAKE_HOME_DRY/.config/owo/hardware.toml"
assert_exists "$FAKE_HOME_DRY/.local/bin/cad-mcp"
pass "tier-1 --dry-run leaves system untouched"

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
# Return 44 (errSecItemNotFound) after first delete to test bounded loop
count_file="${TEST_ROOT}/sec-count"
count=0
if [ -f "\$count_file" ]; then
  count="\$(cat "\$count_file")"
fi
count=\$((count + 1))
printf '%s' "\$count" > "\$count_file"
if [ "\$count" -le 1 ]; then
  exit 0
fi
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
if [ "\$1" = "list" ]; then
  exit 0
fi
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
: > "$FAKE_HOME_T1/Library/Application Support/owo/hardware/broker.sock"
printf 'keep-me\n' > "$FAKE_HOME_T1/Library/Application Support/owo/hardware/vault.owoe"
printf 'schema_version = 1\n' > "$FAKE_HOME_T1/.config/owo/hardware.toml"
: > "$FAKE_HOME_T1/.local/bin/cad-mcp"
: > "$FAKE_HOME_T1/.local/bin/owo-terminal-mcp"
: > "$FAKE_HOME_T1/.cargo/bin/cad-mcp"
: > "$FAKE_HOME_T1/.local/lib/node_modules/@owo-workshop/mcp/index.js"

: > "$MOCK_LOG"
HOME="$FAKE_HOME_T1" PATH="${MOCK_BIN}:${PATH}" "$UNINSTALL_SCRIPT" --yes >/dev/null

assert_not_exists "$FAKE_HOME_T1/Library/LaunchAgents/dev.constdecimalserrno.owo-hw-broker.plist"
assert_not_exists "$FAKE_HOME_T1/Library/Application Support/owo/hardware/broker.sock"
assert_not_exists "$FAKE_HOME_T1/Library/Caches/owo/hardware"
assert_not_exists "$FAKE_HOME_T1/Library/Caches/dev.constdecimalserrno.owo-hw-broker"
assert_not_exists "$FAKE_HOME_T1/.local/bin/cad-mcp"
assert_not_exists "$FAKE_HOME_T1/.local/bin/owo-terminal-mcp"
assert_not_exists "$FAKE_HOME_T1/.cargo/bin/cad-mcp"
assert_not_exists "$FAKE_HOME_T1/.local/lib/node_modules/@owo-workshop/mcp"
# Tier-1 MUST preserve user data & config
assert_exists "$FAKE_HOME_T1/Library/Application Support/owo/hardware/vault.owoe"
assert_exists "$FAKE_HOME_T1/.config/owo/hardware.toml"
if grep -q '^security ' "$MOCK_LOG" || grep -q '^tccutil ' "$MOCK_LOG"; then
  fail "tier-1 must not call security or tccutil"
else
  pass "tier-1 removes runtime footprint and preserves user data/config"
fi

# 6. Tier-2 removal (--purge-data --yes): Crypto-Shred order (Keychain -> Data/Config -> TCC)
FAKE_HOME_T2="${TEST_ROOT}/home-t2"
mkdir -p -- \
  "$FAKE_HOME_T2/Library/Application Support/owo/hardware" \
  "$FAKE_HOME_T2/.config/owo"
printf 'secret-vault\n' > "$FAKE_HOME_T2/Library/Application Support/owo/hardware/vault.owoe"
printf 'schema_version = 1\n' > "$FAKE_HOME_T2/.config/owo/hardware.toml"

rm -f -- "${TEST_ROOT}/sec-count"
: > "$MOCK_LOG"

# Verify vault still exists when security runs by wrapping security to check
cat > "${MOCK_BIN}/security" <<EOF
#!/usr/bin/env bash
if [ -f "${FAKE_HOME_T2}/Library/Application Support/owo/hardware/vault.owoe" ]; then
  printf 'security-before-data %s\n' "\$*" >> "${MOCK_LOG}"
else
  printf 'security-AFTER-data-BUG %s\n' "\$*" >> "${MOCK_LOG}"
fi
exit 44
EOF
chmod +x "${MOCK_BIN}/security"

HOME="$FAKE_HOME_T2" PATH="${MOCK_BIN}:${PATH}" "$UNINSTALL_SCRIPT" --purge-data --yes >/dev/null

assert_not_exists "$FAKE_HOME_T2/Library/Application Support/owo/hardware"
assert_not_exists "$FAKE_HOME_T2/.config/owo/hardware.toml"

log_contents="$(cat "$MOCK_LOG")"
assert_contains "$log_contents" "security-before-data delete-generic-password -s dev.constdecimalserrno.owo-hw-broker" "tier-2 keychain first"
assert_contains "$log_contents" "tccutil reset All dev.constdecimalserrno.owo-hw-broker" "tier-2 tccutil last"
if grep -q 'security-AFTER-data-BUG' "$MOCK_LOG"; then
  fail "tier-2 violated crypto-shred order: data deleted before Keychain"
else
  pass "tier-2 crypto-shred order verified (Keychain -> Data/Config -> TCC)"
fi

# 7. Symlink & path safety: symlinked ancestor dir must fail closed and never delete target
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

# 8. Symlink at target directory itself must unlink only the symlink, not recurse into target
FAKE_HOME_SYMTARGET="${TEST_ROOT}/home-symtarget"
INNOCENT_VAULT="${TEST_ROOT}/innocent-vault"
mkdir -p -- "$FAKE_HOME_SYMTARGET/Library/Application Support/owo" "$INNOCENT_VAULT"
printf 'precious\n' > "${INNOCENT_VAULT}/keep.txt"
ln -s -- "$INNOCENT_VAULT" "$FAKE_HOME_SYMTARGET/Library/Application Support/owo/hardware"

HOME="$FAKE_HOME_SYMTARGET" PATH="${MOCK_BIN}:${PATH}" "$UNINSTALL_SCRIPT" --purge-data --yes >/dev/null
assert_not_exists "$FAKE_HOME_SYMTARGET/Library/Application Support/owo/hardware"
assert_exists "${INNOCENT_VAULT}/keep.txt"
pass "symlink target unlinked without recursing into symlink destination"

# 9. Invalid HOME (traversal or root) fails closed
if HOME="/" "$UNINSTALL_SCRIPT" --dry-run >/dev/null 2>&1; then
  fail "HOME=/ must fail closed"
else
  pass "HOME=/ fails closed"
fi

if HOME="${TEST_ROOT}/../bad" "$UNINSTALL_SCRIPT" --dry-run >/dev/null 2>&1; then
  fail "HOME with .. traversal must fail closed"
else
  pass "HOME with .. traversal fails closed"
fi

if [ "$FAILURES" -ne 0 ]; then
  printf '%d test(s) failed.\n' "$FAILURES" >&2
  exit 1
fi

printf 'All uninstall.sh tests passed.\n'
