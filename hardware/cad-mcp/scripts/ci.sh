#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
REPO_ROOT="$(cd "$WORKSPACE_DIR/../.." && pwd)"

echo "==> Running ADR-0002 privacy leak gate"
LEAK_PATTERN='(/Users/[a-zA-Z0-9_-]+|/Volumes/[a-zA-Z0-9_-]+|100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.[0-9]+\.[0-9]+|BEGIN .* PRIVATE KEY|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|sk-ant-[A-Za-z0-9]{10,}|sk-proj-[A-Za-z0-9]{10,})'
leak_rc=0
git -C "$REPO_ROOT" grep --untracked -nE "$LEAK_PATTERN" -- \
  'hardware/cad-mcp' \
  'docs/adr/0015-owo-cad-mcp-rust-architecture.md' \
  ':!hardware/cad-mcp/scripts/ci.sh' || leak_rc=$?
if [ "$leak_rc" -eq 0 ]; then
  echo "ERROR: ADR-0002 privacy leak detected!" >&2
  exit 1
elif [ "$leak_rc" -ne 1 ]; then
  echo "ERROR: ADR-0002 privacy leak gate failed to execute (git grep exit $leak_rc)" >&2
  exit "$leak_rc"
fi

cd "$WORKSPACE_DIR"

echo "==> Running cargo fmt --all -- --check"
cargo fmt --all -- --check

echo "==> Running cargo clippy --workspace --all-targets --locked -- -D warnings"
cargo clippy --workspace --all-targets --locked -- -D warnings

echo "==> Running cargo test --workspace --locked"
cargo test --workspace --locked

echo "==> Running cargo deny --locked check bans licenses sources"
if ! command -v cargo-deny >/dev/null 2>&1; then
  echo "ERROR: cargo-deny is required to enforce ADR-0015 zero-network and license policies." >&2
  echo "Install via: cargo install --locked cargo-deny  (or: brew install cargo-deny)" >&2
  exit 1
fi
cargo deny --locked check bans licenses sources

echo "==> All hardware/cad-mcp CI checks passed"
