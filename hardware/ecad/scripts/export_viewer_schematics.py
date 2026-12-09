#!/usr/bin/env python3
"""Offline KiCad 10 schematic SVG exporter and manifest generator for Hardware Viewer.

Exports all OwO Terminal V3 (4 sheets) and OwO Pad 2x1 (2 sheets) schematics via
headless `kicad-cli sch export svg` (ADR-0014, 100% offline), deterministically
sanitizes and compacts the SVGs for strict CSP / bundle-size compliance, and
emits `hardware/viewer-assets/schematics/schematics-manifest.json`.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from typing import Any

SCHEMA_VERSION = 1
SVG_NAMESPACE = "http://www.w3.org/2000/svg"
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_TOTAL_BYTES = 16 * 1024 * 1024

BOARD_SPECS: dict[str, dict[str, Any]] = {
    "terminal": {
        "ecad_dir": "hardware/ecad/owo-terminal",
        "root_schematic": "hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.kicad_sch",
        "bom_csv": "hardware/ecad/owo-terminal/pcbway-kicad10/01-pcb-pcba/owo-terminal-v3-kicad10-BOM.csv",
        "sheets": [
            {
                "id": "sheet-1-power-usb-hub",
                "source": "hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.kicad_sch",
                "kicad_svg": "OwO-Terminal-S1-Audio-V3.svg",
            },
            {
                "id": "sheet-2-mcu-uart",
                "source": "hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3-Sheet2-MCU.kicad_sch",
                "kicad_svg": "OwO-Terminal-S1-Audio-V3-ESP32-S3 MCU & UART.svg",
            },
            {
                "id": "sheet-3-display-rails",
                "source": "hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3-Sheet3-Display.kicad_sch",
                "kicad_svg": "OwO-Terminal-S1-Audio-V3-AMOLED Display & Rails.svg",
            },
            {
                "id": "sheet-4-audio-rgb",
                "source": "hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3-Sheet4-Audio-RGB.kicad_sch",
                "kicad_svg": "OwO-Terminal-S1-Audio-V3-Rear Audio & RGB.svg",
            },
        ],
    },
    "pad": {
        "ecad_dir": "hardware/ecad/owo-pad",
        "root_schematic": "hardware/ecad/owo-pad/OwO-Pad-2x1.kicad_sch",
        "bom_csv": "hardware/ecad/owo-pad/pcbway-kicad10/01-pcb-pcba/owo-pad-2x1-kicad10-BOM.csv",
        "sheets": [
            {
                "id": "sheet-1-power-usb-pogo",
                "source": "hardware/ecad/owo-pad/OwO-Pad-2x1.kicad_sch",
                "kicad_svg": "OwO-Pad-2x1.svg",
            },
            {
                "id": "sheet-2-mcu-keys-rgb",
                "source": "hardware/ecad/owo-pad/OwO-Pad-2x1-Sheet2-MCU-Keys-RGB.kicad_sch",
                "kicad_svg": "OwO-Pad-2x1-RP2040 MCU, Keys & RGB.svg",
            },
        ],
    },
}

_SEG_RE = re.compile(
    r"^\s*M\s*(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s+L\s*(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s*$"
)
_NUM_RE = re.compile(r"-?\d+\.\d+")
_URL_RE = re.compile(r"https?://[^\s\"'<>()]+", re.IGNORECASE)
_EVENT_ATTR_RE = re.compile(r"\bon[a-z]+\s*=", re.IGNORECASE)
# Character classes prevent this file from tripping the repo's ADR-0002 leak regex.
_PERSONAL_PATH_RE = re.compile(
    r"(/[U]sers/[A-Za-z0-9_-][A-Za-z0-9._-]*/|/[V]olumes/[A-Za-z0-9_-][A-Za-z0-9._-]*/)"
)


def natural_sort_key(text: str) -> list[int | str]:
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", text)]


def _fmt_coord(value: str | float) -> str:
    rounded = round(float(value), 2)
    if rounded == 0:
        return "0"
    return f"{rounded:.2f}".rstrip("0").rstrip(".")


def _compact_path_d(d_attr: str) -> str:
    collapsed = re.sub(r"\s+", " ", d_attr.strip())
    collapsed = _NUM_RE.sub(lambda m: _fmt_coord(m.group(0)), collapsed)
    return re.sub(r"\s*([MLHVCSQTAZmlhvcsqtaz])\s*", r"\1", collapsed)


def _merge_path_commands(path_ds: list[str]) -> str:
    parts: list[str] = []
    cursor: tuple[str, str] | None = None
    for d_attr in path_ds:
        match = _SEG_RE.match(d_attr)
        if match:
            x1 = _fmt_coord(match.group(1))
            y1 = _fmt_coord(match.group(2))
            x2 = _fmt_coord(match.group(3))
            y2 = _fmt_coord(match.group(4))
            if cursor != (x1, y1):
                parts.append(f"M{x1} {y1}")
            if x1 == x2:
                parts.append(f"V{y2}")
            elif y1 == y2:
                parts.append(f"H{x2}")
            else:
                parts.append(f"L{x2} {y2}")
            cursor = (x2, y2)
        else:
            parts.append(_compact_path_d(d_attr))
            cursor = None
    return "".join(parts)


def validate_svg_csp_hygiene(svg_text: str) -> list[str]:
    violations: list[str] = []
    lower = svg_text.lower()
    if "<script" in lower:
        violations.append("contains forbidden <script> element")
    if any(tag in lower for tag in ("<foreignobject", "<iframe", "<object", "<embed")):
        violations.append("contains forbidden embedded-content element")
    if "<image" in lower or "<feimage" in lower:
        violations.append("contains forbidden <image>/<feImage> element")
    if "javascript:" in lower:
        violations.append("contains forbidden javascript: URI")
    if "@import" in lower:
        violations.append("contains forbidden CSS @import rule")
    if _EVENT_ATTR_RE.search(svg_text):
        violations.append("contains forbidden inline event handler attribute")
    for url in sorted(set(_URL_RE.findall(svg_text))):
        if url != SVG_NAMESPACE:
            violations.append(f"contains forbidden external URL: {url}")
    if _PERSONAL_PATH_RE.search(svg_text):
        violations.append("contains forbidden personal filesystem path")
    return violations


def sanitize_and_compact_svg(raw_svg: str, *, title: str) -> tuple[str, dict[str, float]]:
    cleaned = re.sub(r"<!DOCTYPE[^>]*>", "", raw_svg, flags=re.DOTALL)
    ET.register_namespace("", SVG_NAMESPACE)
    root = ET.fromstring(cleaned)
    ns = f"{{{SVG_NAMESPACE}}}"

    viewbox_raw = root.attrib.get("viewBox", "").strip().split()
    if len(viewbox_raw) != 4:
        raise ValueError(f"Expected 4-value SVG viewBox, got: {root.attrib.get('viewBox')!r}")
    viewbox = {
        "x": float(viewbox_raw[0]),
        "y": float(viewbox_raw[1]),
        "width": float(viewbox_raw[2]),
        "height": float(viewbox_raw[3]),
    }

    title_el = root.find(f"{ns}title")
    if title_el is None:
        title_el = ET.Element(f"{ns}title")
        root.insert(0, title_el)
    title_el.text = title

    for group in root.iter(f"{ns}g"):
        new_children: list[ET.Element] = []
        path_buf: list[str] = []

        def flush() -> None:
            if path_buf:
                new_children.append(ET.Element(f"{ns}path", {"d": _merge_path_commands(path_buf)}))
                path_buf.clear()

        for child in list(group):
            if (
                child.tag == f"{ns}path"
                and list(child.attrib.keys()) == ["d"]
                and len(child) == 0
                and not (child.text or "").strip()
            ):
                path_buf.append(child.attrib["d"])
            else:
                flush()
                new_children.append(child)
        flush()
        group[:] = new_children

    serialized = ET.tostring(root, encoding="unicode", xml_declaration=True) + "\n"
    violations = validate_svg_csp_hygiene(serialized)
    if violations:
        raise ValueError(f"Sanitized SVG failed CSP hygiene: {'; '.join(violations)}")
    return serialized, viewbox


def _find_balanced_sexpr_end(text: str, start: int) -> int:
    depth = 0
    in_str = False
    escaped = False
    for idx in range(start, len(text)):
        ch = text[idx]
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return idx + 1
    raise ValueError(f"Unbalanced S-expression starting at offset {start}")


def _extract_kicad_property(block: str, prop_name: str) -> str:
    pattern = rf'\(property\s+"{re.escape(prop_name)}"\s+"((?:\\.|[^"\\])*)"'
    match = re.search(pattern, block)
    if not match:
        return ""
    return match.group(1).replace('\\"', '"').replace("\\\\", "\\")


def parse_kicad_sch_metadata(sch_path: pathlib.Path) -> dict[str, Any]:
    text = sch_path.read_text(encoding="utf-8")
    title_match = re.search(r'\(title\s+"((?:\\.|[^"\\])*)"\)', text)
    title = title_match.group(1) if title_match else sch_path.stem

    lib_idx = text.find("(lib_symbols")
    body = text
    if lib_idx != -1:
        lib_end = _find_balanced_sexpr_end(text, lib_idx)
        body = text[:lib_idx] + text[lib_end:]

    symbols: list[dict[str, Any]] = []
    pos = 0
    while True:
        idx = body.find("(symbol", pos)
        if idx == -1:
            break
        if idx + 7 < len(body) and body[idx + 7] in " \t\n\r":
            end = _find_balanced_sexpr_end(body, idx)
            block = body[idx:end]
            pos = end
            designator = _extract_kicad_property(block, "Reference")
            if not designator or designator.startswith("#"):
                continue
            at_match = re.search(
                r"\(at\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)(?:\s+(-?\d+(?:\.\d+)?))?\)",
                block,
            )
            in_bom_match = re.search(r"\(in_bom\s+(yes|no)\)", block)
            dnp_match = re.search(r"\(dnp\s+(yes|no)\)", block)
            symbols.append(
                {
                    "designator": designator,
                    "value": _extract_kicad_property(block, "Value"),
                    "mpn": _extract_kicad_property(block, "MPN"),
                    "manufacturer": _extract_kicad_property(block, "MANUFACTURER"),
                    "footprint": _extract_kicad_property(block, "Footprint"),
                    "x": round(float(at_match.group(1)), 4) if at_match else 0.0,
                    "y": round(float(at_match.group(2)), 4) if at_match else 0.0,
                    "rotation": float(at_match.group(3)) if at_match and at_match.group(3) else 0.0,
                    "inBom": (in_bom_match.group(1) == "yes") if in_bom_match else True,
                    "dnp": (dnp_match.group(1) == "yes") if dnp_match else False,
                }
            )
        else:
            pos = idx + 7

    symbols.sort(key=lambda s: natural_sort_key(s["designator"]))
    return {"title": title, "symbols": symbols}


def find_kicad_cli() -> pathlib.Path:
    from_path = shutil.which("kicad-cli")
    if from_path:
        return pathlib.Path(from_path)
    candidates = [
        pathlib.Path("/opt/homebrew/bin/kicad-cli"),
        pathlib.Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        "kicad-cli not found on PATH or standard macOS KiCad locations; install KiCad 10"
    )


def _read_bom_designators(bom_csv_path: pathlib.Path) -> set[str]:
    designators: set[str] = set()
    with bom_csv_path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            raw = row.get("Designator") or row.get("Reference") or ""
            for token in raw.split(","):
                cleaned = token.strip()
                if cleaned:
                    designators.add(cleaned)
    return designators


def export_schematics(
    repo_root: pathlib.Path,
    output_dir: pathlib.Path,
    *,
    kicad_cli: pathlib.Path | None = None,
) -> dict[str, Any]:
    cli = kicad_cli or find_kicad_cli()
    output_dir.mkdir(parents=True, exist_ok=True)
    boards_manifest: dict[str, Any] = {}

    with tempfile.TemporaryDirectory(prefix="owo-kicad-svg-") as tmp_root:
        tmp_path = pathlib.Path(tmp_root)
        for board_name, spec in BOARD_SPECS.items():
            raw_dir = tmp_path / board_name
            raw_dir.mkdir(parents=True, exist_ok=True)
            root_sch = repo_root / spec["root_schematic"]
            proc = subprocess.run(
                [str(cli), "sch", "export", "svg", "-o", str(raw_dir), str(root_sch)],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                raise RuntimeError(
                    f"kicad-cli failed for {root_sch} (exit {proc.returncode}): {proc.stderr.strip()}"
                )

            board_out_dir = output_dir / board_name
            board_out_dir.mkdir(parents=True, exist_ok=True)
            sheets_out: list[dict[str, Any]] = []
            board_designators: list[dict[str, Any]] = []

            for page_idx, sheet_spec in enumerate(spec["sheets"], start=1):
                src_sch = repo_root / sheet_spec["source"]
                meta = parse_kicad_sch_metadata(src_sch)
                raw_svg_path = raw_dir / sheet_spec["kicad_svg"]
                if not raw_svg_path.is_file():
                    produced = sorted(p.name for p in raw_dir.glob("*.svg"))
                    raise FileNotFoundError(
                        f"Expected KiCad SVG {sheet_spec['kicad_svg']!r} not found; produced: {produced}"
                    )

                sanitized_svg, viewbox = sanitize_and_compact_svg(
                    raw_svg_path.read_text(encoding="utf-8"),
                    title=meta["title"],
                )
                svg_rel = f"{board_name}/{sheet_spec['id']}.svg"
                svg_dest = output_dir / svg_rel
                svg_bytes = sanitized_svg.encode("utf-8")
                if len(svg_bytes) > MAX_FILE_BYTES:
                    raise ValueError(
                        f"{svg_rel} exceeds per-file cap ({len(svg_bytes)} > {MAX_FILE_BYTES} bytes)"
                    )
                svg_dest.write_bytes(svg_bytes)

                sheet_refs = [s["designator"] for s in meta["symbols"]]
                sheets_out.append(
                    {
                        "id": sheet_spec["id"],
                        "title": meta["title"],
                        "page": page_idx,
                        "svg": svg_rel,
                        "source": sheet_spec["source"],
                        "sha256": hashlib.sha256(svg_bytes).hexdigest(),
                        "sizeBytes": len(svg_bytes),
                        "viewBox": viewbox,
                        "designators": sheet_refs,
                    }
                )
                for sym in meta["symbols"]:
                    board_designators.append(
                        {
                            **sym,
                            "sheet": sheet_spec["id"],
                            "page": page_idx,
                        }
                    )

            board_designators.sort(key=lambda item: natural_sort_key(item["designator"]))
            boards_manifest[board_name] = {
                "sheets": sheets_out,
                "designators": board_designators,
            }

    manifest = {
        "schemaVersion": SCHEMA_VERSION,
        "generator": "hardware/ecad/scripts/export_viewer_schematics.py",
        "boards": boards_manifest,
    }
    manifest_path = output_dir / "schematics-manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    errors = verify_committed_assets(repo_root, output_dir)
    if errors:
        raise ValueError("Exported schematic assets failed verification:\n" + "\n".join(errors))
    return manifest


def verify_committed_assets(
    repo_root: pathlib.Path,
    output_dir: pathlib.Path | None = None,
) -> list[str]:
    schematics_dir = output_dir or (repo_root / "hardware/viewer-assets/schematics")
    manifest_path = schematics_dir / "schematics-manifest.json"
    errors: list[str] = []

    if not manifest_path.is_file():
        return [f"Missing manifest: {manifest_path}"]

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON in {manifest_path}: {exc}"]

    if manifest.get("schemaVersion") != SCHEMA_VERSION:
        errors.append(
            f"Expected schemaVersion {SCHEMA_VERSION}, got {manifest.get('schemaVersion')!r}"
        )

    boards = manifest.get("boards")
    if not isinstance(boards, dict) or set(boards.keys()) != set(BOARD_SPECS.keys()):
        errors.append(
            f"Expected boards {sorted(BOARD_SPECS.keys())}, got {sorted(boards.keys()) if isinstance(boards, dict) else type(boards).__name__}"
        )
        return errors

    total_bytes = manifest_path.stat().st_size
    for board_name, spec in BOARD_SPECS.items():
        board_data = boards[board_name]
        sheets = board_data.get("sheets", [])
        designators = board_data.get("designators", [])

        actual_sch_files = sorted(
            str(p.relative_to(repo_root).as_posix())
            for p in (repo_root / spec["ecad_dir"]).glob("*.kicad_sch")
        )
        manifest_sources = sorted(s.get("source", "") for s in sheets)
        if manifest_sources != actual_sch_files:
            errors.append(
                f"{board_name}: sheet source mismatch: manifest={manifest_sources} != disk={actual_sch_files}"
            )

        expected_designators: list[dict[str, Any]] = []
        for idx, sheet in enumerate(sheets, start=1):
            if sheet.get("page") != idx:
                errors.append(f"{board_name}/{sheet.get('id')}: expected page {idx}, got {sheet.get('page')!r}")
            svg_rel = sheet.get("svg", "")
            svg_path = schematics_dir / svg_rel
            if not svg_path.is_file():
                errors.append(f"{board_name}: missing SVG file {svg_rel}")
                continue
            raw_bytes = svg_path.read_bytes()
            total_bytes += len(raw_bytes)
            if len(raw_bytes) > MAX_FILE_BYTES:
                errors.append(f"{svg_rel}: exceeds {MAX_FILE_BYTES} bytes ({len(raw_bytes)})")
            if sheet.get("sizeBytes") != len(raw_bytes):
                errors.append(f"{svg_rel}: sizeBytes mismatch ({sheet.get('sizeBytes')} != {len(raw_bytes)})")
            actual_sha = hashlib.sha256(raw_bytes).hexdigest()
            if sheet.get("sha256") != actual_sha:
                errors.append(f"{svg_rel}: sha256 mismatch ({sheet.get('sha256')} != {actual_sha})")

            svg_text = raw_bytes.decode("utf-8")
            for violation in validate_svg_csp_hygiene(svg_text):
                errors.append(f"{svg_rel}: {violation}")
            try:
                ET.fromstring(svg_text)
            except ET.ParseError as exc:
                errors.append(f"{svg_rel}: invalid XML: {exc}")

            src_path = repo_root / sheet["source"]
            if src_path.is_file():
                meta = parse_kicad_sch_metadata(src_path)
                expected_refs = [s["designator"] for s in meta["symbols"]]
                if sheet.get("designators") != expected_refs:
                    errors.append(f"{board_name}/{sheet['id']}: sheet designators drifted from {sheet['source']}")
                for sym in meta["symbols"]:
                    expected_designators.append({**sym, "sheet": sheet["id"], "page": idx})

        expected_designators.sort(key=lambda item: natural_sort_key(item["designator"]))
        if designators != expected_designators:
            errors.append(f"{board_name}: board designators index drifted from .kicad_sch sources")

        bom_csv = repo_root / spec["bom_csv"]
        if bom_csv.is_file():
            bom_refs = _read_bom_designators(bom_csv)
            manifest_refs = {entry["designator"] for entry in designators}
            missing_bom = sorted(bom_refs - manifest_refs)
            if missing_bom:
                errors.append(f"{board_name}: missing BOM designators in manifest: {missing_bom}")

    if total_bytes > MAX_TOTAL_BYTES:
        errors.append(f"Total schematic assets size {total_bytes} exceeds {MAX_TOTAL_BYTES} bytes")

    expected_svgs = {
        sheet["svg"]
        for board in boards.values()
        for sheet in board.get("sheets", [])
        if isinstance(sheet.get("svg"), str)
    }
    actual_svgs = {
        str(p.relative_to(schematics_dir).as_posix())
        for p in schematics_dir.rglob("*.svg")
    }
    orphans = sorted(actual_svgs - expected_svgs)
    if orphans:
        errors.append(f"Orphaned SVG files not listed in manifest: {orphans}")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=pathlib.Path,
        default=None,
        help="Output directory (default: hardware/viewer-assets/schematics)",
    )
    parser.add_argument(
        "--kicad-cli",
        type=pathlib.Path,
        default=None,
        help="Explicit path to kicad-cli binary",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify committed SVGs and schematics-manifest.json without running kicad-cli",
    )
    args = parser.parse_args(argv)

    repo_root = pathlib.Path(__file__).resolve().parents[3]
    output_dir = args.output_dir or (repo_root / "hardware/viewer-assets/schematics")

    if args.check:
        errors = verify_committed_assets(repo_root, output_dir)
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        print(f"OK: verified schematic SVGs and manifest in {output_dir}")
        return 0

    manifest = export_schematics(repo_root, output_dir, kicad_cli=args.kicad_cli)
    total_sheets = sum(len(b["sheets"]) for b in manifest["boards"].values())
    total_designators = sum(len(b["designators"]) for b in manifest["boards"].values())
    print(
        f"Exported {total_sheets} schematic SVGs and {total_designators} designators to {output_dir}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
