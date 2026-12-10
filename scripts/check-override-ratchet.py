#!/usr/bin/env python3
"""ADR-0017 Native-First De-Bloat Gate & Override Ratchet Checker."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

LEGACY_BLENDER_DIRS = (
    "hardware/blowout",
    "hardware/slim-wedges",
    "hardware/buildable",
    "hardware/mockups",
    "hardware/feasibility",
)

MCAD_GOD_FILES = (
    "hardware/mcad/owo-pad/build_pad_mcad.py",
    "hardware/mcad/owo-terminal/build_terminal_mcad.py",
)

SILENT_DROP_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "host/web/src/pad-hid-transport.ts",
        re.compile(r"dispatchPromise\.catch\(\s*\(\)\s*=>\s*\{\s*\}\s*\)"),
    ),
    (
        "host/web/src/serial-adapter.ts",
        re.compile(r"writeQueue\s*=\s*nextWrite\.catch\(\s*\(\)\s*=>\s*undefined\s*\)"),
    ),
    (
        "host/protocol/src/cobs-crc.ts",
        re.compile(r"Silently ignores consecutive 0x00 flush bytes"),
    ),
    (
        "firmware/main/app_main.c",
        re.compile(
            r"if\s*\(\s*!owo_board_pins_validate\(&active_pins\)\s*\)\s*\{\s*ESP_LOGE\([^;]+;\s*return;\s*\}",
            re.DOTALL,
        ),
    ),
)


def count_file_lines(path: pathlib.Path) -> int:
    if not path.is_file():
        return 0
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        return sum(1 for _ in handle)


def measure_metrics(repo_root: pathlib.Path) -> dict[str, int]:
    legacy_blender_py_loc = 0
    for rel_dir in LEGACY_BLENDER_DIRS:
        dir_path = repo_root / rel_dir
        if not dir_path.is_dir():
            continue
        for py_file in dir_path.rglob("*.py"):
            if py_file.is_file():
                legacy_blender_py_loc += count_file_lines(py_file)

    mcad_god_files_loc = sum(
        count_file_lines(repo_root / rel_file) for rel_file in MCAD_GOD_FILES
    )

    ts_as_unknown_as_src = 0
    host_dir = repo_root / "host"
    if host_dir.is_dir():
        for ts_file in host_dir.rglob("*.ts"):
            if not ts_file.is_file():
                continue
            rel_parts = ts_file.relative_to(host_dir).parts
            if "node_modules" in rel_parts or "dist" in rel_parts:
                continue
            if "src" not in rel_parts:
                continue
            text = ts_file.read_text(encoding="utf-8", errors="replace")
            ts_as_unknown_as_src += text.count("as unknown as")

    silent_drop_sites = 0
    for rel_file, pattern in SILENT_DROP_PATTERNS:
        target = repo_root / rel_file
        if not target.is_file():
            continue
        text = target.read_text(encoding="utf-8", errors="replace")
        if pattern.search(text):
            silent_drop_sites += 1

    return {
        "legacy_blender_py_loc": legacy_blender_py_loc,
        "mcad_god_files_loc": mcad_god_files_loc,
        "ts_as_unknown_as_src": ts_as_unknown_as_src,
        "silent_drop_sites": silent_drop_sites,
    }


def evaluate_ratchet(
    repo_root: pathlib.Path, ceiling_path: pathlib.Path
) -> tuple[bool, list[str], dict[str, int], dict[str, int]]:
    payload = json.loads(ceiling_path.read_text(encoding="utf-8"))
    ceilings: dict[str, int] = payload["ceilings"]
    actuals = measure_metrics(repo_root)

    lines: list[str] = []
    passed = True
    for key, ceiling in ceilings.items():
        if key not in actuals:
            passed = False
            lines.append(f"FAIL  {key}: unknown metric (ceiling={ceiling})")
            continue
        actual = actuals[key]
        if actual > ceiling:
            passed = False
            lines.append(
                f"FAIL  {key}: actual={actual} > ceiling={ceiling} (+{actual - ceiling})"
            )
        elif actual < ceiling:
            lines.append(
                f"OK    {key}: actual={actual} <= ceiling={ceiling} (ratchet available: -{ceiling - actual})"
            )
        else:
            lines.append(f"OK    {key}: actual={actual} == ceiling={ceiling}")

    missing_ceilings = sorted(set(actuals) - set(ceilings))
    for key in missing_ceilings:
        passed = False
        lines.append(f"FAIL  {key}: metric missing from {ceiling_path}")

    return passed, lines, actuals, ceilings


def main(argv: list[str] | None = None) -> int:
    default_root = pathlib.Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Verify ADR-0017 override ratchet ceilings.")
    parser.add_argument(
        "--root",
        type=pathlib.Path,
        default=default_root,
        help="Repository root directory.",
    )
    parser.add_argument(
        "--ceiling",
        type=pathlib.Path,
        default=None,
        help="Path to override-ceiling.json.",
    )
    args = parser.parse_args(argv)
    repo_root = args.root.resolve()
    ceiling_path = (
        args.ceiling.resolve()
        if args.ceiling is not None
        else repo_root / "scripts" / "override-ceiling.json"
    )

    passed, lines, _, _ = evaluate_ratchet(repo_root, ceiling_path)
    for line in lines:
        print(line)
    if not passed:
        print("ADR-0017 override ratchet gate FAILED.", file=sys.stderr)
        return 1
    print("ADR-0017 override ratchet gate passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
