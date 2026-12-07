#!/usr/bin/env bash
# Reproducible RP2040 Vial-QMK (.uf2) build script for OwO Pad.
# Stages keyboards/owo_pad into a pinned vial-kb/vial-qmk tree, automatically
# providing info.json compatibility when targeting legacy vial-qmk checkouts
# that do not support keyboard.json.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PAD_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
KB_SRC_DIR="$PAD_ROOT/keyboards/owo_pad"
CORE_DIR="$PAD_ROOT/core"

VIAL_QMK_REPO="${VIAL_QMK_REPO:-https://github.com/vial-kb/vial-qmk.git}"
VIAL_QMK_COMMIT="${VIAL_QMK_COMMIT:-dd43959ae5c08d8a28d38a1acf7b04e86b14a344}"
VIAL_QMK_DIR="${VIAL_QMK_DIR:-}"
OUTPUT_PATH="$PAD_ROOT/build_vial/owo_pad_vial.uf2"
JSON_FORMAT="auto"

usage() {
    cat <<'EOF'
Usage: build_vial_qmk.sh [options]

Options:
  --vial-qmk-dir <dir>        Existing vial-qmk checkout (otherwise shallow-cloned)
  --output <path>             Destination .uf2 path (default: firmware/owo-pad/build_vial/owo_pad_vial.uf2)
  --format auto|keyboard|info Keyboard metadata filename in staged tree (default: auto)
  -h, --help                  Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --vial-qmk-dir)
            [[ $# -ge 2 ]] || { echo "ERROR: --vial-qmk-dir requires an argument" >&2; exit 2; }
            VIAL_QMK_DIR="$2"
            shift 2
            ;;
        --output)
            [[ $# -ge 2 ]] || { echo "ERROR: --output requires an argument" >&2; exit 2; }
            OUTPUT_PATH="$2"
            shift 2
            ;;
        --format)
            [[ $# -ge 2 ]] || { echo "ERROR: --format requires an argument" >&2; exit 2; }
            JSON_FORMAT="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: unknown argument: $1" >&2
            usage >&2
            exit 2
            ;;
    esac
done

case "$JSON_FORMAT" in
    auto|keyboard|info) ;;
    *)
        echo "ERROR: --format must be auto, keyboard, or info (got '$JSON_FORMAT')" >&2
        exit 2
        ;;
esac

for required_cmd in git make arm-none-eabi-gcc python3; do
    if ! command -v "$required_cmd" >/dev/null 2>&1; then
        echo "ERROR: required command '$required_cmd' not found on PATH" >&2
        exit 1
    fi
done

# Validate OwO Pad QMK/Vial JSON, headers, and build graph before compiling.
python3 "$PAD_ROOT/tests/validate_qmk_vial_json.py"

WORK_ROOT=""
cleanup() {
    if [[ -n "$WORK_ROOT" && -d "$WORK_ROOT" ]]; then
        rm -rf "$WORK_ROOT"
    fi
}
trap cleanup EXIT

if [[ -z "$VIAL_QMK_DIR" ]]; then
    WORK_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/owo-pad-vial-qmk.XXXXXX")"
    VIAL_QMK_DIR="$WORK_ROOT/vial-qmk"
    echo "Cloning vial-qmk at pinned commit $VIAL_QMK_COMMIT..."
    git init -q "$VIAL_QMK_DIR"
    git -C "$VIAL_QMK_DIR" remote add origin "$VIAL_QMK_REPO"
    git -C "$VIAL_QMK_DIR" fetch --depth 1 origin "$VIAL_QMK_COMMIT"
    git -C "$VIAL_QMK_DIR" checkout -q FETCH_HEAD
    echo "Initializing required RP2040 submodules..."
    git -C "$VIAL_QMK_DIR" submodule update --init --depth 1 -- \
        lib/chibios \
        lib/chibios-contrib \
        lib/pico-sdk \
        lib/printf \
        lib/usbhost \
        lib/fnv || git -C "$VIAL_QMK_DIR" submodule update --init --depth 1
fi

if [[ ! -f "$VIAL_QMK_DIR/Makefile" ]]; then
    echo "ERROR: '$VIAL_QMK_DIR' does not look like a vial-qmk checkout" >&2
    exit 1
fi

STAGED_KB_DIR="$VIAL_QMK_DIR/keyboards/owo_pad"
rm -rf "$STAGED_KB_DIR"
mkdir -p "$STAGED_KB_DIR"
cp -R "$KB_SRC_DIR/." "$STAGED_KB_DIR/"

USE_LEGACY_INFO_JSON=0
if [[ "$JSON_FORMAT" == "info" ]]; then
    USE_LEGACY_INFO_JSON=1
elif [[ "$JSON_FORMAT" == "auto" ]]; then
    if [[ ! -f "$VIAL_QMK_DIR/lib/python/qmk/info.py" ]] || \
       ! grep -q "keyboard\.json" "$VIAL_QMK_DIR/lib/python/qmk/info.py"; then
        USE_LEGACY_INFO_JSON=1
    fi
fi

if [[ "$USE_LEGACY_INFO_JSON" -eq 1 ]]; then
    echo "Staging legacy vial-qmk compatibility: keyboard.json -> info.json"
    mv "$STAGED_KB_DIR/keyboard.json" "$STAGED_KB_DIR/info.json"
else
    rm -f "$STAGED_KB_DIR/info.json"
fi

echo "Building owo_pad:vial (RP2040 UF2)..."
make -C "$VIAL_QMK_DIR" \
    -j"$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 2)" \
    OWO_PAD_CORE_DIR="$CORE_DIR" \
    owo_pad:vial

BUILT_UF2="$VIAL_QMK_DIR/owo_pad_vial.uf2"
if [[ ! -s "$BUILT_UF2" ]]; then
    BUILT_UF2="$VIAL_QMK_DIR/.build/owo_pad_vial.uf2"
fi
if [[ ! -s "$BUILT_UF2" ]]; then
    echo "ERROR: expected UF2 artifact not found after build" >&2
    exit 1
fi

# Verify UF2 first magic word (0x0A324655 = "UF2\n").
python3 - "$BUILT_UF2" <<'PY'
import sys
from pathlib import Path
data = Path(sys.argv[1]).read_bytes()
if len(data) < 512 or len(data) % 512 != 0:
    raise SystemExit(f"ERROR: invalid UF2 size {len(data)} bytes")
if data[:4] != b"UF2\n":
    raise SystemExit(f"ERROR: invalid UF2 magic header {data[:4]!r}")
print(f"Verified UF2 artifact: {len(data)} bytes ({len(data) // 512} blocks)")
PY

mkdir -p "$(dirname "$OUTPUT_PATH")"
cp "$BUILT_UF2" "$OUTPUT_PATH"
echo "OwO Pad RP2040 Vial firmware written to: $OUTPUT_PATH"
