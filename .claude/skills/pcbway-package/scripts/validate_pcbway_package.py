#!/usr/bin/env python3
"""Validate an OwO Terminal PCBWay release package under hardware/releases/<rev>/pcbway/."""

from __future__ import annotations

import argparse
from collections.abc import Callable
import csv
import io
import math
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path

REQUIRED_GERBER_EXTS = {
    ".gtl", ".gl2", ".gl3", ".gbl",
    ".gts", ".gbs", ".gto", ".gbo", ".gtp",
}
GERBER_PLOT_EXTS = REQUIRED_GERBER_EXTS | {".gbp"}
OUTLINE_EXTS = {".gko", ".gm1"}
DRILL_EXTS = {".drl", ".txt", ".xln"}
GERBER_BBOX_TOL_MM = 0.50
GERBER_FS_RE = re.compile(r"%FS[LT][AI]X(\d)(\d)Y(\d)(\d)\*%")
GERBER_COORD_RE = re.compile(r"(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+)?(?:J-?\d+)?D0([123])\*")
GERBER_GRAPHICS_RE = re.compile(r"D0[13]\*|G36\*")
STEP_HEADER_PREFIX = "ISO-10303-21;"
PDF_TITLE_BLOCK_RE = re.compile(r"\b(?:DESCRIPTION|PROJECT|PART|DRAWING|OWO-[A-Z0-9-]+)\b", re.IGNORECASE)
PDF_MATERIAL_FINISH_RE = re.compile(
    r"\b(?:MATERIAL|FINISH|6061|C36000|POLYCARBONATE|GLASS|1018|PA12|ANODIZ\w*|BEAD|NICKEL|SILKSCREEN)\b",
    re.IGNORECASE,
)
PDF_DIM_NUM_RE = re.compile(r"(?<![A-Za-z0-9])\d+\.\d+(?![A-Za-z0-9])")
KAILH_HOTSWAP_FP_SUFFIX = "KAILH_CPG151101S11_MX_5PIN_HOTSWAP"
KAILH_HOTSWAP_CENTROID_LOCAL_X_MM = -0.635
KAILH_HOTSWAP_CENTROID_LOCAL_Y_MM = -3.81
CANONICAL_BOM_HEADERS = (
    "Line #",
    "Designator",
    "Qty",
    "Manufacturer",
    "MPN",
    "Description",
    "Package",
    "Type",
    "Supplier",
    "Supplier PN",
    "Remarks",
)
BOM_REQUIRED_COLS = {
    "line #": ("line #",),
    "designator": ("designator",),
    "qty": ("qty",),
    "manufacturer": ("manufacturer",),
    "mpn": ("mpn",),
    "description": ("description",),
    "package": ("package",),
    "type": ("type",),
    "supplier": ("supplier",),
    "supplier pn": ("supplier pn",),
    "remarks": ("remarks",),
}
SUPPLIER_PN_PLACEHOLDERS = {"dnp", "tbd", "n/a", "na", "none", "unknown", "todo", "-"}
LCSC_LIKE_TOKEN_RE = re.compile(r"^C\d+$", re.IGNORECASE)
SUPPLIER_PN_TOKEN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._()+-]{3,}$")
PCB_FEATURE_DESIGNATOR_RE = re.compile(r"^(?:TP|H|FID)\d+$", re.IGNORECASE)
CPL_REQUIRED_COLS = {
    "designator": ("designator", "refdes", "name"),
    "mid x": ("mid x", "x", "pos x", "center-x(mm)"),
    "mid y": ("mid y", "y", "pos y", "center-y(mm)"),
    "layer": ("layer", "side"),
    "rotation": ("rotation", "rot", "angle"),
}
CNC_DIRS = (
    "02-cnc-aluminum-shell",
    "03-cnc-weighted-base",
    "04-diffuser-rim",
)
POST_NEGATION_CLAUSE_RE = re.compile(
    r"\b(?:lead[\s-]*free[ \t]+)?(?:hasl|green(?:[ \t]+solder[\s-]*mask)?|matte[\s-]*black|enig[^\n,.;)]*)"
    r"[ \t]+(?:is[ \t]+)?(?:not[ \t]+(?:allowed|permitted|used|acceptable)|prohibited|disallowed|forbidden)\b",
    re.IGNORECASE,
)
LEADING_NEGATION_CLAUSE_RE = re.compile(
    r"\b(?:do[ \t]+not|don't|never|no|not|without|omit|avoid)\b[^,.;\n)]*",
    re.IGNORECASE,
)
SOLDER_MASK_LINE_RE = re.compile(r"\b(?:solder[\s-]*mask|soldermask|mask|lpi)\b", re.IGNORECASE)
MATTE_BLACK_MASK_RE = re.compile(r"\bmatte[\s-]+black\b", re.IGNORECASE)
ENIG_FINISH_RE = re.compile(r"\benig\b", re.IGNORECASE)
ENIG_TWO_MICROINCH_RE = re.compile(
    r"(?<![\d.])2(?:\.0+)?[ \t]*(?:u(?:\"|''|”|″|in\b)|[µμ](?:\"|''|”|″|in\b)|micro[\s-]*inch(?:es)?\b)",
    re.IGNORECASE,
)
DISALLOWED_HASL_RE = re.compile(r"\bhasl\b", re.IGNORECASE)
DISALLOWED_GREEN_MASK_RE = re.compile(r"\bgreen\b", re.IGNORECASE)


def _strip_negated_clauses(line: str) -> str:
    without_post = POST_NEGATION_CLAUSE_RE.sub(" ", line)
    return LEADING_NEGATION_CLAUSE_RE.sub(" ", without_post)


def validate_fab_notes_finish(fab_notes_text: str, source_name: str) -> list[str]:
    """Verify FAB-NOTES.txt locks Matte Black solder mask + ENIG 2U\" gold and rejects HASL/green."""
    has_matte_black_mask = False
    has_enig_two_microinch = False
    has_disallowed_green_mask = False
    has_disallowed_hasl = False

    for raw_line in fab_notes_text.splitlines():
        positive_line = _strip_negated_clauses(raw_line)
        is_mask_line = bool(SOLDER_MASK_LINE_RE.search(raw_line))

        if is_mask_line and DISALLOWED_GREEN_MASK_RE.search(positive_line):
            has_disallowed_green_mask = True
        if is_mask_line and MATTE_BLACK_MASK_RE.search(positive_line):
            has_matte_black_mask = True
        if DISALLOWED_HASL_RE.search(positive_line):
            has_disallowed_hasl = True
        if ENIG_FINISH_RE.search(positive_line) and ENIG_TWO_MICROINCH_RE.search(positive_line):
            has_enig_two_microinch = True

    finish_errors: list[str] = []
    if has_disallowed_green_mask:
        finish_errors.append(
            f"{source_name}: Green solder mask is disallowed; specify Matte Black LPI solder mask"
        )
    if not has_matte_black_mask:
        finish_errors.append(
            f"{source_name}: missing required 'Matte Black' LPI solder mask specification"
        )
    if has_disallowed_hasl:
        finish_errors.append(
            f"{source_name}: HASL surface finish is disallowed; specify ENIG 2U\" immersion gold"
        )
    if not has_enig_two_microinch:
        finish_errors.append(
            f"{source_name}: missing required 'ENIG 2U\"' (2 µin) immersion gold surface finish specification"
        )

    return finish_errors


def _decode_and_validate_fab_notes(raw_bytes: bytes, source_name: str, errors: list[str]) -> str | None:
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        errors.append(f"{source_name}: failed to decode UTF-8 ({exc})")
        return None
    errors.extend(validate_fab_notes_finish(text, source_name))
    return text


def _normalize_fab_notes(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def norm_header(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def split_designators(raw: str) -> list[str]:
    return [tok.strip() for tok in re.split(r"[,;\s]+", raw.strip()) if tok.strip()]


def parse_supplier_pn_tokens(raw: str) -> tuple[list[str], list[str]]:
    """Split and validate a Supplier PN field into individual distributor SKU tokens."""
    stripped = raw.strip()
    if not stripped:
        return [], ["empty 'supplier pn'"]

    # Reject placeholder values like "N/A" before splitting on "/".
    if stripped.lower() in SUPPLIER_PN_PLACEHOLDERS:
        return [], [f"malformed Supplier PN placeholder '{stripped}'"]

    parts = [part.strip() for part in re.split(r"\s*/\s*|\s*;\s*", stripped)]
    if any(not part for part in parts):
        return [], [f"malformed Supplier PN '{stripped}' (empty segment around delimiter)"]

    tokens: list[str] = []
    token_errors: list[str] = []
    for tok in parts:
        if tok.lower() in SUPPLIER_PN_PLACEHOLDERS:
            token_errors.append(f"malformed Supplier PN token '{tok}'")
            continue
        if LCSC_LIKE_TOKEN_RE.match(tok) and len(tok) < 5:
            token_errors.append(f"malformed LCSC Supplier PN token '{tok}'")
            continue
        if not SUPPLIER_PN_TOKEN_RE.match(tok):
            token_errors.append(f"malformed Supplier PN token '{tok}'")
            continue
        tokens.append(tok)
    return tokens, token_errors


def decode_csv_bytes(raw_bytes: bytes) -> tuple[str, str | None]:
    """Decode CSV bytes as UTF-8 (with optional BOM), falling back to Windows-1252.

    Returns ``(decoded_text, fallback_encoding)``, where ``fallback_encoding`` is
    ``None`` for valid UTF-8 and ``"cp1252"`` when Windows-1252 fallback was used.
    Raises ``ValueError`` for UTF-16/UTF-32 BOMs, NUL-containing binary data, or
    byte sequences invalid in both UTF-8 and Windows-1252.
    """
    if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise ValueError("UTF-16/UTF-32 BOM detected; re-export CSV as UTF-8")
    if b"\x00" in raw_bytes:
        raise ValueError("CSV contains NUL bytes (binary file)")
    try:
        return raw_bytes.decode("utf-8-sig"), None
    except UnicodeDecodeError as utf8_exc:
        try:
            return raw_bytes.decode("cp1252"), "cp1252"
        except UnicodeDecodeError as cp1252_exc:
            raise ValueError(
                f"failed to decode as UTF-8 ({utf8_exc}) or cp1252 ({cp1252_exc})"
            ) from cp1252_exc


def read_csv_rows(path: Path, warnings: list[str]) -> tuple[list[str], list[list[str]]]:
    """Read and parse a BOM or CPL CSV file into ``(header_row, data_rows)``.

    Appends a warning to ``warnings`` only after CSV parsing succeeds using the
    Windows-1252 fallback encoding. Raises ``OSError``, ``ValueError``, or
    ``csv.Error`` on read, decode, or CSV syntax failures.
    """
    text, fallback_encoding = decode_csv_bytes(path.read_bytes())
    rows = list(csv.reader(io.StringIO(text, newline="")))
    if fallback_encoding is not None:
        warnings.append(
            f"{path.name}: non-UTF-8 CSV decoded as {fallback_encoding}; re-export as UTF-8 recommended"
        )
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        return [], []
    return rows[0], rows[1:]


def read_xlsx_rows(path: Path) -> tuple[list[str], list[list[str]]]:
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path, "r") as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall("s:si", ns):
                shared.append("".join(t.text or "" for t in si.findall(".//s:t", ns)))
        sheet_names = sorted(
            n for n in zf.namelist()
            if re.match(r"xl/worksheets/sheet\d+\.xml$", n)
        )
        if not sheet_names:
            return [], []
        sheet = ET.fromstring(zf.read(sheet_names[0]))
        grid: list[list[str]] = []
        for row_el in sheet.findall(".//s:sheetData/s:row", ns):
            cells: dict[int, str] = {}
            for c in row_el.findall("s:c", ns):
                ref = c.attrib.get("r", "")
                col_letters = re.match(r"[A-Z]+", ref)
                if not col_letters:
                    continue
                col_idx = 0
                for ch in col_letters.group(0):
                    col_idx = col_idx * 26 + (ord(ch) - ord("A") + 1)
                ctype = c.attrib.get("t")
                val = ""
                if ctype == "inlineStr":
                    val = "".join(t.text or "" for t in c.findall(".//s:t", ns))
                else:
                    v_el = c.find("s:v", ns)
                    if v_el is not None and v_el.text is not None:
                        val = shared[int(v_el.text)] if ctype == "s" else v_el.text
                cells[col_idx - 1] = val
            if cells:
                width = max(cells) + 1
                row_vals = [cells.get(i, "") for i in range(width)]
                if any(v.strip() for v in row_vals):
                    grid.append(row_vals)
        if not grid:
            return [], []
        return grid[0], grid[1:]


def map_columns(headers: list[str], spec: dict[str, tuple[str, ...]]) -> tuple[dict[str, int], list[str]]:
    normed = {norm_header(h): idx for idx, h in enumerate(headers)}
    found: dict[str, int] = {}
    missing: list[str] = []
    for canonical, aliases in spec.items():
        idx = next((normed[a] for a in aliases if a in normed), None)
        if idx is None:
            missing.append(canonical)
        else:
            found[canonical] = idx
    return found, missing


def _parse_gerber_bbox(text: str) -> tuple[float, float, float, float] | None:
    """Return (min_x, min_y, max_x, max_y) in mm for a Gerber file, or None if no coords exist."""
    fs_match = GERBER_FS_RE.search(text)
    if not fs_match:
        return None
    scale_x = 10 ** int(fs_match.group(2))
    scale_y = 10 ** int(fs_match.group(4))
    unit_scale = 25.4 if "%MOIN*%" in text else 1.0
    xs: list[float] = []
    ys: list[float] = []
    cur_x: float | None = None
    cur_y: float | None = None
    for m in GERBER_COORD_RE.finditer(text):
        if m.group(1) is not None:
            cur_x = (int(m.group(1)) / scale_x) * unit_scale
        if m.group(2) is not None:
            cur_y = (int(m.group(2)) / scale_y) * unit_scale
        if cur_x is not None and (m.group(1) is not None or m.group(2) is not None):
            xs.append(cur_x)
        if cur_y is not None and (m.group(1) is not None or m.group(2) is not None):
            ys.append(cur_y)
    if not xs or not ys:
        return None
    return (min(xs), min(ys), max(xs), max(ys))


def _gerber_has_graphics(text: str) -> bool:
    """Return True if a Gerber file contains actual draw, flash, or region-fill commands."""
    return bool(GERBER_GRAPHICS_RE.search(text))


def check_gerber_bboxes(
    gerber_texts: dict[str, str],
    zip_name: str,
    errors: list[str],
    tol_mm: float = GERBER_BBOX_TOL_MM,
) -> None:
    """Verify every plotted Gerber layer stays within the board outline (.GKO/.GM1) bbox."""
    outline_entries = [
        (name, txt) for name, txt in sorted(gerber_texts.items())
        if Path(name).suffix.lower() in OUTLINE_EXTS
    ]
    if not outline_entries:
        return
    outline_name, outline_text = outline_entries[0]
    outline_bbox = _parse_gerber_bbox(outline_text)
    if outline_bbox is None:
        errors.append(f"{zip_name}: board outline '{outline_name}' has no parseable coordinate geometry")
        return
    omin_x, omin_y, omax_x, omax_y = outline_bbox
    for name, txt in sorted(gerber_texts.items()):
        ext = Path(name).suffix.lower()
        if ext not in GERBER_PLOT_EXTS:
            continue
        bbox = _parse_gerber_bbox(txt)
        if bbox is None:
            continue
        lmin_x, lmin_y, lmax_x, lmax_y = bbox
        if (
            lmin_x < omin_x - tol_mm
            or lmax_x > omax_x + tol_mm
            or lmin_y < omin_y - tol_mm
            or lmax_y > omax_y + tol_mm
        ):
            errors.append(
                f"{zip_name}: layer '{name}' bbox X=[{lmin_x:.2f}, {lmax_x:.2f}] Y=[{lmin_y:.2f}, {lmax_y:.2f}] mm "
                f"exceeds board outline '{outline_name}' bbox X=[{omin_x:.2f}, {omax_x:.2f}] "
                f"Y=[{omin_y:.2f}, {omax_y:.2f}] mm by > {tol_mm:.2f} mm (check for A4 border or stray primitives)"
            )


def _find_sibling_kicad_pcb(pcb_dir: Path) -> Path | None:
    pkg_root = pcb_dir.resolve().parent
    if pkg_root.name != "pcbway-kicad10":
        return None
    pcb_files = sorted(pkg_root.parent.glob("*.kicad_pcb"))
    return pcb_files[0] if len(pcb_files) == 1 else None


def _parse_kicad_pcb_footprints(pcb_text: str) -> dict[str, dict[str, object]]:
    """Extract footprint reference, position, rotation, layer, DNP flag, and SMD pads from .kicad_pcb."""
    fps: dict[str, dict[str, object]] = {}
    for match in re.finditer(r'\t\(footprint "([^"]+)"(.*?)\n\t\)', pcb_text, re.S):
        fp_name, body = match.group(1), match.group(2)
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', body)
        at_m = re.search(r"\n\t\t\(at ([^)]+)\)", body)
        if not ref_m or not at_m:
            continue
        ref = ref_m.group(1).strip()
        at_parts = at_m.group(1).split()
        try:
            px, py = float(at_parts[0]), float(at_parts[1])
            prot = float(at_parts[2]) if len(at_parts) >= 3 else 0.0
        except (IndexError, ValueError):
            continue
        lay_m = re.search(r'\n\t\t\(layer "([^"]+)"\)', body)
        layer = "Bottom" if (lay_m and lay_m.group(1) == "B.Cu") else "Top"
        is_dnp = bool(re.search(r"\n\t\t\(attr\b[^)]*\bdnp\b", body))
        smd_pads = [
            (float(pm.group(1)), float(pm.group(2)))
            for pm in re.finditer(r'\(pad "[^"]*" smd [^()]*?\(at ([-0-9.]+) ([-0-9.]+)', body)
        ]
        fps[ref] = {
            "fp_name": fp_name,
            "x": px,
            "y": py,
            "rot": prot,
            "layer": layer,
            "dnp": is_dnp,
            "smd_pads": smd_pads,
            "body": body,
        }
    return fps


def check_smt_sides_paste_and_fiducials(
    pcb_dir: Path,
    gerber_texts: dict[str, str],
    zip_name: str,
    bottom_smt_count: int,
    errors: list[str],
    pcb_fps: dict[str, dict[str, object]] | None = None,
) -> None:
    """Enforce single-sided vs dual-side .GBP paste presence and >=3 bottom fiducials on dual-side SMT."""
    if not gerber_texts:
        return
    gbp_entries = [(n, t) for n, t in gerber_texts.items() if Path(n).suffix.lower() == ".gbp"]
    has_nonempty_gbp = any(_gerber_has_graphics(txt) for _, txt in gbp_entries)

    if bottom_smt_count == 0:
        if has_nonempty_gbp:
            errors.append(
                f"{zip_name}: single-sided SMT board (0 Bottom placements in CPL) must not include "
                f"a non-empty bottom solder paste (.GBP) layer"
            )
    else:
        if not has_nonempty_gbp:
            errors.append(
                f"{zip_name}: dual-side SMT board ({bottom_smt_count} Bottom placements in CPL) "
                f"requires a non-empty bottom solder paste (.GBP) layer"
            )
        if pcb_fps is not None:
            bottom_fids = sorted(
                ref for ref, fp in pcb_fps.items()
                if ref.upper().startswith("FID") and fp["layer"] == "Bottom"
            )
            if len(bottom_fids) < 3:
                errors.append(
                    f"{pcb_dir.name}: dual-side SMT board ({bottom_smt_count} Bottom placements) "
                    f"requires >= 3 bottom-side fiducials (FID* on B.Cu), found {len(bottom_fids)} ({bottom_fids})"
                )


def check_pcb_pcba(
    pcb_dir: Path,
    errors: list[str],
    warnings: list[str],
    supplier_pn_registry: dict[str, tuple[str, str]] | None = None,
) -> None:
    if not pcb_dir.is_dir():
        errors.append(f"Missing directory: {pcb_dir}")
        return
    if supplier_pn_registry is None:
        supplier_pn_registry = {}

    bundled_fab_notes_texts: list[tuple[str, str]] = []
    gerber_texts: dict[str, str] = {}
    gerber_zip_name = ""
    zips = sorted(pcb_dir.glob("*.zip"))
    if len(zips) != 1:
        errors.append(f"{pcb_dir.name}: expected 1 Gerber .zip, found {len(zips)}")
    else:
        gerber_zip = zips[0]
        gerber_zip_name = gerber_zip.name
        try:
            with zipfile.ZipFile(gerber_zip, "r") as zf:
                bad = zf.testzip()
                if bad is not None:
                    errors.append(f"{gerber_zip.name}: corrupt ZIP entry '{bad}'")
                infos = [i for i in zf.infolist() if not i.is_dir()]
                names = [i.filename for i in infos]
                nested = [n for n in names if "/" in n or "\\" in n]
                if nested:
                    errors.append(f"{gerber_zip.name}: must be flat (no subdirectories); found {nested[:3]}")
                empty_entries = [i.filename for i in infos if i.file_size == 0]
                if empty_entries:
                    errors.append(f"{gerber_zip.name}: zero-byte entries {empty_entries}")

                exts = {Path(n).suffix.lower() for n in names}
                missing_layers = sorted(REQUIRED_GERBER_EXTS - exts)
                if missing_layers:
                    errors.append(f"{gerber_zip.name}: missing Gerber layers {missing_layers}")
                if not (exts & OUTLINE_EXTS):
                    errors.append(f"{gerber_zip.name}: missing board outline (.GKO or .GM1)")
                drill_files = [
                    n for n in names
                    if Path(n).suffix.lower() in DRILL_EXTS
                    and Path(n).name.lower() not in {"fab-notes.txt", "readme_fab.txt"}
                ]
                if not drill_files:
                    errors.append(f"{gerber_zip.name}: missing Excellon drill file (.DRL/.TXT/.XLN)")
                for name in names:
                    if Path(name).suffix.lower() in (GERBER_PLOT_EXTS | OUTLINE_EXTS):
                        try:
                            gerber_texts[name] = zf.read(name).decode("utf-8", errors="replace")
                        except (zipfile.BadZipFile, OSError, zlib.error, RuntimeError) as exc:
                            errors.append(f"{gerber_zip.name}:{name}: failed to extract ({exc})")
                check_gerber_bboxes(gerber_texts, gerber_zip.name, errors)
                fab_notes_entries = [n for n in names if Path(n).name.lower() == "fab-notes.txt"]
                if not fab_notes_entries:
                    warnings.append(f"{gerber_zip.name}: FAB-NOTES.txt not bundled inside Gerber ZIP")
                else:
                    if len(fab_notes_entries) > 1:
                        errors.append(f"{gerber_zip.name}: duplicate FAB-NOTES.txt entries {fab_notes_entries}")
                    for entry in fab_notes_entries:
                        entry_label = f"{gerber_zip.name}:{entry}"
                        try:
                            raw_entry = zf.read(entry)
                        except (zipfile.BadZipFile, OSError, zlib.error, RuntimeError) as exc:
                            errors.append(f"{entry_label}: failed to extract ({exc})")
                            continue
                        decoded = _decode_and_validate_fab_notes(raw_entry, entry_label, errors)
                        if decoded is not None:
                            bundled_fab_notes_texts.append((entry_label, decoded))
        except (zipfile.BadZipFile, OSError, zlib.error, RuntimeError) as exc:
            errors.append(f"{gerber_zip.name}: invalid ZIP archive ({exc})")

    fab_notes_path = pcb_dir / "FAB-NOTES.txt"
    standalone_fab_notes_text: str | None = None
    if not fab_notes_path.is_file():
        errors.append(f"{pcb_dir.name}: missing FAB-NOTES.txt")
    else:
        try:
            raw_standalone = fab_notes_path.read_bytes()
        except OSError as exc:
            errors.append(f"{pcb_dir.name}/FAB-NOTES.txt: failed to read ({exc})")
        else:
            standalone_fab_notes_text = _decode_and_validate_fab_notes(
                raw_standalone,
                f"{pcb_dir.name}/FAB-NOTES.txt",
                errors,
            )

    if standalone_fab_notes_text is not None:
        normalized_standalone = _normalize_fab_notes(standalone_fab_notes_text)
        for entry_label, bundled_text in bundled_fab_notes_texts:
            if _normalize_fab_notes(bundled_text) != normalized_standalone:
                errors.append(
                    f"FAB-NOTES.txt mismatch: {pcb_dir.name}/FAB-NOTES.txt differs from {entry_label}"
                )

    if not list(pcb_dir.glob("*.pdf")):
        errors.append(f"{pcb_dir.name}: missing Assembly/Polarity .pdf")

    bom_files = sorted(
        p for p in pcb_dir.iterdir()
        if p.is_file() and p.suffix.lower() in {".csv", ".xlsx"} and "bom" in p.stem.lower()
    )
    cpl_files = sorted(
        p for p in pcb_dir.iterdir()
        if p.is_file() and p.suffix.lower() == ".csv"
        and any(k in p.stem.lower() for k in ("cpl", "pnp", "centroid", "pick"))
    )

    bom_smt_designators: set[str] = set()
    bom_all_designators: set[str] = set()
    bom_populated_designators: set[str] = set()
    bom_dnp_designators: set[str] = set()

    if len(bom_files) != 1:
        errors.append(f"{pcb_dir.name}: expected 1 BOM (.xlsx/.csv with 'BOM' in name), found {len(bom_files)}")
    else:
        bom_path = bom_files[0]
        try:
            headers, rows = (
                read_xlsx_rows(bom_path)
                if bom_path.suffix.lower() == ".xlsx"
                else read_csv_rows(bom_path, warnings)
            )
        except (
            OSError,
            EOFError,
            ValueError,
            csv.Error,
            zipfile.BadZipFile,
            zipfile.LargeZipFile,
            zlib.error,
            RuntimeError,
            ET.ParseError,
            IndexError,
        ) as exc:
            errors.append(f"{bom_path.name}: failed to parse BOM ({exc})")
        else:
            if not rows:
                errors.append(f"{bom_path.name}: BOM has no data rows")
            else:
                trimmed_headers = [h.strip() for h in headers]
                if trimmed_headers != list(CANONICAL_BOM_HEADERS):
                    errors.append(
                        f"{bom_path.name}: non-canonical BOM header {trimmed_headers}; "
                        f"expected {list(CANONICAL_BOM_HEADERS)}"
                    )
                col_map, missing_cols = map_columns(headers, BOM_REQUIRED_COLS)
                if missing_cols:
                    errors.append(f"{bom_path.name}: missing required BOM columns {missing_cols}")
                else:
                    remarks_idx = col_map["remarks"]
                    for row_num, row in enumerate(rows, start=2):
                        def cell(idx: int) -> str:
                            return row[idx].strip() if idx < len(row) else ""

                        remarks = cell(remarks_idx).lower()
                        mount_type = cell(col_map["type"]).lower()
                        manufacturer = cell(col_map["manufacturer"]).lower()
                        is_dnp = (
                            bool(re.search(r"(?<!non-)\bdnp\b|\bdo not populate\b", remarks))
                            or mount_type == "dnp"
                        )
                        is_unpopulated = is_dnp or mount_type in {"mechanical", "fiducial"}
                        for col_name, idx in col_map.items():
                            if col_name == "remarks":
                                continue
                            if is_unpopulated and col_name in {"supplier", "supplier pn"}:
                                continue
                            if not cell(idx):
                                errors.append(f"{bom_path.name} row {row_num}: empty '{col_name}'")

                        desigs = split_designators(cell(col_map["designator"]))
                        is_pcb_feature = manufacturer == "pcb feature" or any(
                            PCB_FEATURE_DESIGNATOR_RE.match(d) for d in desigs
                        )
                        if is_pcb_feature:
                            errors.append(
                                f"{bom_path.name} row {row_num}: non-component PCB feature "
                                f"({cell(col_map['designator'])}) must be omitted from PCBWay BOM"
                            )

                        qty_raw = cell(col_map["qty"])
                        try:
                            qty_float = float(qty_raw)
                            if not math.isfinite(qty_float) or not qty_float.is_integer():
                                raise ValueError("non-integer Qty")
                            qty_val = int(qty_float)
                            if is_dnp:
                                if qty_val != 0:
                                    errors.append(
                                        f"{bom_path.name} row {row_num}: DNP row ({desigs}) must have Qty=0, got Qty={qty_val}"
                                    )
                                if mount_type != "dnp":
                                    errors.append(
                                        f"{bom_path.name} row {row_num}: DNP row ({desigs}) must have Type=DNP, got Type='{cell(col_map['type'])}'"
                                    )
                            elif qty_val != len(desigs):
                                errors.append(
                                    f"{bom_path.name} row {row_num}: Qty={qty_val} does not match {len(desigs)} designators ({desigs})"
                                )
                        except (ValueError, OverflowError):
                            errors.append(f"{bom_path.name} row {row_num}: non-numeric Qty '{qty_raw}'")

                        if not is_unpopulated:
                            mpn = cell(col_map["mpn"])
                            supplier_pn_raw = cell(col_map["supplier pn"])
                            if supplier_pn_raw:
                                tokens, tok_errors = parse_supplier_pn_tokens(supplier_pn_raw)
                                for tok_err in tok_errors:
                                    errors.append(f"{bom_path.name} row {row_num}: {tok_err}")
                                row_label = f"{bom_path.name} row {row_num}"
                                for tok in tokens:
                                    tok_key = tok.upper()
                                    prev = supplier_pn_registry.get(tok_key)
                                    if prev is None:
                                        supplier_pn_registry[tok_key] = (mpn, row_label)
                                    elif prev[0] != mpn:
                                        errors.append(
                                            f"Duplicate Supplier PN '{tok}' mapped to distinct MPNs: "
                                            f"'{prev[0]}' ({prev[1]}) vs '{mpn}' ({row_label})"
                                        )

                        bom_all_designators.update(desigs)
                        if is_dnp:
                            bom_dnp_designators.update(desigs)
                        elif mount_type not in {"mechanical", "fiducial"}:
                            bom_populated_designators.update(desigs)
                        if not is_dnp and mount_type not in {"tht", "dnp", "mechanical", "fiducial"}:
                            bom_smt_designators.update(desigs)

    cpl_designators: set[str] = set()
    cpl_parsed: dict[str, tuple[float, float, float, str]] = {}
    bottom_smt_count = 0
    if len(cpl_files) != 1:
        errors.append(f"{pcb_dir.name}: expected 1 CPL .csv (with 'CPL'/'PnP'/'Centroid' in name), found {len(cpl_files)}")
    else:
        cpl_path = cpl_files[0]
        try:
            headers, rows = read_csv_rows(cpl_path, warnings)
        except (OSError, ValueError, csv.Error) as exc:
            errors.append(f"{cpl_path.name}: failed to parse CPL ({exc})")
        else:
            if not rows:
                errors.append(f"{cpl_path.name}: CPL has no data rows")
            else:
                col_map, missing_cols = map_columns(headers, CPL_REQUIRED_COLS)
                if missing_cols:
                    errors.append(f"{cpl_path.name}: missing required CPL columns {missing_cols}")
                else:
                    for row_num, row in enumerate(rows, start=2):
                        def cell(idx: int) -> str:
                            return row[idx].strip() if idx < len(row) else ""

                        for col_name, idx in col_map.items():
                            if not cell(idx):
                                errors.append(f"{cpl_path.name} row {row_num}: empty '{col_name}'")
                        desig = cell(col_map["designator"])
                        if desig in cpl_designators:
                            errors.append(f"{cpl_path.name} row {row_num}: duplicate designator '{desig}'")
                        cpl_designators.add(desig)

                        parsed_nums: dict[str, float] = {}
                        for num_col in ("mid x", "mid y", "rotation"):
                            val = re.sub(r"(mm|mil|deg|°)$", "", cell(col_map[num_col]).lower()).strip()
                            try:
                                parsed_nums[num_col] = float(val)
                            except ValueError:
                                errors.append(f"{cpl_path.name} row {row_num}: non-numeric {num_col} '{cell(col_map[num_col])}'")
                        layer = cell(col_map["layer"]).lower()
                        if layer not in {"top", "bottom"}:
                            errors.append(f"{cpl_path.name} row {row_num}: Layer '{cell(col_map['layer'])}' must be Top or Bottom")
                        else:
                            if layer == "bottom":
                                bottom_smt_count += 1
                            if len(parsed_nums) == 3 and desig:
                                cpl_parsed[desig] = (
                                    parsed_nums["mid x"],
                                    parsed_nums["mid y"],
                                    parsed_nums["rotation"],
                                    "Bottom" if layer == "bottom" else "Top",
                                )

    if (bom_smt_designators or bom_all_designators) and cpl_designators:
        missing_in_cpl = sorted(bom_smt_designators - cpl_designators)
        extra_in_cpl = sorted(cpl_designators - bom_smt_designators)
        if missing_in_cpl:
            errors.append(f"BOM/CPL mismatch: SMT/Hybrid designators missing from CPL: {missing_in_cpl}")
        if extra_in_cpl:
            errors.append(
                f"BOM/CPL mismatch: CPL contains DNP/THT/non-SMT or unknown designators: {extra_in_cpl}"
            )

    pcb_fps: dict[str, dict[str, object]] | None = None
    pcb_file = _find_sibling_kicad_pcb(pcb_dir)
    if pcb_file is not None:
        try:
            pcb_fps = _parse_kicad_pcb_footprints(pcb_file.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"{pcb_file.name}: failed to read PCB for parity check ({exc})")

    if cpl_designators:
        check_smt_sides_paste_and_fiducials(
            pcb_dir, gerber_texts, gerber_zip_name, bottom_smt_count, errors, pcb_fps=pcb_fps
        )

    if pcb_fps is not None:
        _check_bom_cpl_against_pcb(
            pcb_file.name, pcb_fps, bom_populated_designators, bom_dnp_designators, cpl_parsed, errors
        )

    pkg_root = pcb_dir.resolve().parent
    if pkg_root.name == "pcbway-kicad10":
        board_dir = pkg_root.parent
        if (board_dir / "switch-plate").is_dir():
            check_switch_plate(board_dir, standalone_fab_notes_text or "", errors)
        check_dru_and_u13_epad_hygiene(board_dir, errors)


USB4105_BODY_CENTROID_LOCAL_Y_MM = -1.075


def _check_bom_cpl_against_pcb(
    pcb_name: str,
    pcb_fps: dict[str, dict[str, object]],
    bom_populated: set[str],
    bom_dnp: set[str],
    cpl_parsed: dict[str, tuple[float, float, float, str]],
    errors: list[str],
) -> None:
    """Cross-check BOM populated/DNP sets and CPL X/Y/rotation/layer against authoritative .kicad_pcb."""
    pcb_populated = {
        ref for ref, fp in pcb_fps.items()
        if not fp["dnp"] and not PCB_FEATURE_DESIGNATOR_RE.match(ref)
    }
    pcb_dnp = {
        ref for ref, fp in pcb_fps.items()
        if fp["dnp"] and not PCB_FEATURE_DESIGNATOR_RE.match(ref)
    }
    if bom_populated or bom_dnp:
        missing_in_bom = sorted(pcb_populated - bom_populated)
        extra_in_bom = sorted(bom_populated - pcb_populated)
        if missing_in_bom:
            errors.append(f"{pcb_name}: PCB populated designators missing from BOM: {missing_in_bom}")
        if extra_in_bom:
            errors.append(f"{pcb_name}: BOM populated designators missing/DNP in PCB: {extra_in_bom}")
        bad_dnp = sorted(bom_dnp - pcb_dnp)
        if bad_dnp:
            errors.append(f"{pcb_name}: BOM DNP designators not marked DNP in PCB: {bad_dnp}")

    for ref, (cx, cy, crot, clay) in sorted(cpl_parsed.items()):
        fp = pcb_fps.get(ref)
        if fp is None:
            errors.append(f"{pcb_name}: CPL designator '{ref}' not found in .kicad_pcb")
            continue
        if fp["dnp"]:
            errors.append(f"{pcb_name}: CPL designator '{ref}' is marked DNP in .kicad_pcb")
            continue
        fp_name = str(fp["fp_name"])
        px = float(fp["x"])
        py = float(fp["y"])
        prot = float(fp["rot"])
        play = str(fp["layer"])
        body = str(fp["body"])

        if fp_name.endswith(KAILH_HOTSWAP_FP_SUFFIX):
            if clay != "Bottom":
                errors.append(
                    f"{pcb_name}: CPL layer mismatch for {ref} ({KAILH_HOTSWAP_FP_SUFFIX}): "
                    f"must be Bottom for B.Cu hot-swap socket, got {clay}"
                )
        elif clay != play:
            errors.append(f"{pcb_name}: CPL layer mismatch for {ref}: got {clay}, PCB has {play}")

        if fp_name.endswith("GCT_USB4105_GF_A_USBC_16PIN"):
            if play == "Bottom":
                errors.append(f"CPL geometry check for {ref} ({fp_name}): B.Cu placement is not supported")
                continue
            rad = math.radians(prot)
            dx = USB4105_BODY_CENTROID_LOCAL_Y_MM * math.sin(rad)
            dy = USB4105_BODY_CENTROID_LOCAL_Y_MM * math.cos(rad)
            exp_x = px + dx
            exp_y = -(py + dy)
            if abs(cx - exp_x) > 0.02 or abs(cy - exp_y) > 0.02:
                errors.append(
                    f"CPL centroid mismatch for {ref} (GCT_USB4105_GF_A_USBC_16PIN): "
                    f"got ({cx:.3f}, {cy:.3f}) mm, expected body centroid ({exp_x:.3f}, {exp_y:.3f}) mm"
                )
        elif fp_name.endswith(KAILH_HOTSWAP_FP_SUFFIX):
            smd_pads = fp["smd_pads"]
            if smd_pads:
                mx = sum(p[0] for p in smd_pads) / len(smd_pads)
                my = sum(p[1] for p in smd_pads) / len(smd_pads)
            else:
                mx = KAILH_HOTSWAP_CENTROID_LOCAL_X_MM
                my = KAILH_HOTSWAP_CENTROID_LOCAL_Y_MM
            rad = math.radians(prot)
            rx = mx * math.cos(rad) + my * math.sin(rad)
            ry = -mx * math.sin(rad) + my * math.cos(rad)
            exp_x = px + rx
            exp_y = -(py + ry)
            if abs(cx - exp_x) > 0.05 or abs(cy - exp_y) > 0.05:
                errors.append(
                    f"{pcb_name}: CPL position mismatch for {ref} ({fp_name}): "
                    f"got ({cx:.3f}, {cy:.3f}) mm, expected ({exp_x:.3f}, {exp_y:.3f}) mm"
                )
        else:
            exp_x, exp_y = px, -py
            if abs(cx - exp_x) > 0.05 or abs(cy - exp_y) > 0.05:
                errors.append(
                    f"{pcb_name}: CPL position mismatch for {ref}: "
                    f"got ({cx:.3f}, {cy:.3f}) mm, expected ({exp_x:.3f}, {exp_y:.3f}) mm"
                )

        if fp_name.endswith("SOT23_3_0P95MM_PITCH"):
            pads = {
                pm.group(1): (float(pm.group(2)), float(pm.group(3)))
                for pm in re.finditer(
                    r'\(pad "([123])"[^()]*?\(at ([-0-9.]+) ([-0-9.]+)', body
                )
            }
            if len(pads) != 3:
                errors.append(
                    f"Footprint {ref} (SOT23_3_0P95MM_PITCH) expected 3 pads (1/2/3), parsed {sorted(pads)}"
                )
            else:
                ipc_ok = (
                    abs(pads["1"][0] - (-0.975)) <= 0.05
                    and abs(pads["1"][1] - (-0.95)) <= 0.05
                    and abs(pads["2"][0] - (-0.975)) <= 0.05
                    and abs(pads["2"][1] - 0.95) <= 0.05
                    and abs(pads["3"][0] - 0.975) <= 0.05
                    and abs(pads["3"][1]) <= 0.05
                )
                if not ipc_ok:
                    errors.append(
                        f"Footprint {ref} (SOT23_3_0P95MM_PITCH) pads do not match IPC-7351B zero orientation: {pads}"
                    )

        exp_rot = (180.0 - prot) % 360.0 if play == "Bottom" else prot % 360.0
        rot_diff = abs(((crot - exp_rot) + 180.0) % 360.0 - 180.0)
        if rot_diff > 1.0:
            errors.append(
                f"CPL rotation mismatch for {ref} ({fp_name}): "
                f"got {crot:.1f} deg, expected {exp_rot:.1f} deg"
            )


def check_stale_root_bom_cpl(root: Path, errors: list[str]) -> None:
    """Reject stale top-level or legacy pcbway/ BOM/CPL files sitting alongside pcbway-kicad10/."""
    resolved = root.resolve()
    if resolved.name != "pcbway-kicad10":
        return
    board_dir = resolved.parent
    if not board_dir.is_dir():
        return
    for candidate in sorted(board_dir.iterdir()):
        if not candidate.is_file():
            continue
        suffix = candidate.suffix.lower()
        stem = candidate.stem.lower()
        is_stale_bom = suffix in {".csv", ".xlsx"} and "bom" in stem
        is_stale_cpl = suffix == ".csv" and any(k in stem for k in ("cpl", "pnp", "centroid", "pick"))
        if is_stale_bom or is_stale_cpl:
            errors.append(
                f"Stale root BOM/CPL file found alongside {resolved.name}: {candidate.name} "
                f"(single source of truth is {resolved.name}/01-pcb-pcba/)"
            )
    legacy_pcb_dir = board_dir / "pcbway" / "01-pcb-pcba"
    if legacy_pcb_dir.is_dir():
        for candidate in sorted(legacy_pcb_dir.iterdir()):
            if not candidate.is_file():
                continue
            suffix = candidate.suffix.lower()
            stem = candidate.stem.lower()
            if (suffix in {".csv", ".xlsx"} and "bom" in stem) or (
                suffix == ".csv" and any(k in stem for k in ("cpl", "pnp", "centroid", "pick"))
            ):
                errors.append(
                    f"Legacy BOM/CPL file shadows {resolved.name}: pcbway/01-pcb-pcba/{candidate.name}"
                )


def check_switch_plate(board_dir: Path, parent_fab_notes: str, errors: list[str]) -> None:
    """Validate companion 1.5 mm FR-4 switch-plate Gerber archive, dogbone arcs, finish, and pointers."""
    plate_dir = board_dir / "switch-plate"
    if not plate_dir.is_dir():
        return
    if (plate_dir / "gerbers").exists():
        errors.append(
            f"{board_dir.name}: obsolete switch-plate/gerbers/ directory exists; "
            f"active path is switch-plate/gerbers-kicad10/"
        )
    if "switch-plate/gerbers/" in parent_fab_notes:
        errors.append(
            f"{board_dir.name}/FAB-NOTES.txt: obsolete pointer to 'switch-plate/gerbers/'; "
            f"must reference 'switch-plate/gerbers-kicad10/'"
        )
    gerber_dir = plate_dir / "gerbers-kicad10"
    if not gerber_dir.is_dir():
        errors.append(f"{board_dir.name}: missing switch-plate/gerbers-kicad10/ directory")
        return
    zips = sorted(gerber_dir.glob("*.zip"))
    if len(zips) != 1:
        errors.append(f"{board_dir.name}/switch-plate/gerbers-kicad10: expected 1 Gerber .zip, found {len(zips)}")
        return
    sp_zip = zips[0]
    try:
        with zipfile.ZipFile(sp_zip, "r") as zf:
            names = [i.filename for i in zf.infolist() if not i.is_dir()]
            sp_gerbers: dict[str, str] = {}
            for name in names:
                if Path(name).suffix.lower() in (GERBER_PLOT_EXTS | OUTLINE_EXTS):
                    sp_gerbers[name] = zf.read(name).decode("utf-8", errors="replace")
            outline_entries = [(n, t) for n, t in sp_gerbers.items() if Path(n).suffix.lower() in OUTLINE_EXTS]
            if not outline_entries:
                errors.append(f"{sp_zip.name}: missing switch-plate outline (.GKO/.GM1)")
            else:
                check_gerber_bboxes(sp_gerbers, sp_zip.name, errors)
                gko_name, gko_text = outline_entries[0]
                arc_count = len(re.findall(r"I-?\d+J-?\d+D01\*", gko_text))
                if arc_count < 12:
                    errors.append(
                        f"{sp_zip.name}:{gko_name}: expected >= 12 MX cutout corner dogbone arcs (I..J..D01*), "
                        f"found {arc_count}"
                    )
            fab_entries = [n for n in names if Path(n).name.lower() == "fab-notes.txt"]
            if not fab_entries:
                errors.append(f"{sp_zip.name}: missing bundled FAB-NOTES.txt")
            else:
                sp_fab_txt = zf.read(fab_entries[0]).decode("utf-8", errors="replace")
                if "matte black" not in sp_fab_txt.lower():
                    errors.append(f"{sp_zip.name}:{fab_entries[0]}: missing Matte Black LPI solder mask spec")
                if "lead-free hasl" not in sp_fab_txt.lower() and "enig" not in sp_fab_txt.lower():
                    errors.append(f"{sp_zip.name}:{fab_entries[0]}: missing Lead-Free HASL surface finish spec")
    except (zipfile.BadZipFile, OSError, zlib.error, RuntimeError) as exc:
        errors.append(f"{sp_zip.name}: invalid switch-plate Gerber ZIP ({exc})")

    readme_fab = plate_dir / "README-FAB-NOTES.txt"
    if readme_fab.is_file():
        try:
            readme_txt = readme_fab.read_text(encoding="utf-8")
        except OSError as exc:
            errors.append(f"{board_dir.name}/switch-plate/README-FAB-NOTES.txt: failed to read ({exc})")
        else:
            if "matte black" not in readme_txt.lower():
                errors.append(f"{board_dir.name}/switch-plate/README-FAB-NOTES.txt: missing Matte Black LPI solder mask spec")
            if "lead-free hasl" not in readme_txt.lower():
                errors.append(f"{board_dir.name}/switch-plate/README-FAB-NOTES.txt: expected Lead-Free HASL surface finish for zero-copper switch plate (#303)")


def check_dru_and_u13_epad_hygiene(board_dir: Path, errors: list[str]) -> None:
    """Validate .kicad_dru no-VIPPO rule hygiene (no blanket waivers) and U13 EPAD zero-via compliance."""
    dru_files = sorted(board_dir.glob("*.kicad_dru"))
    if len(dru_files) == 1:
        dru_path = dru_files[0]
        try:
            dru_text = dru_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"{dru_path.name}: failed to read .kicad_dru ({exc})")
        else:
            rule_m = re.search(r'\(rule\s+"PCBWay_No_Unfilled_Via_In_Pad"(.*?)\n\)', dru_text, re.S)
            if not rule_m:
                errors.append(f"{dru_path.name}: missing required 'PCBWay_No_Unfilled_Via_In_Pad' DRC rule")
            else:
                rule_body = rule_m.group(1)
                if re.search(r"\(severity\s+ignore\)", rule_body, re.IGNORECASE):
                    errors.append(
                        f"{dru_path.name}: 'PCBWay_No_Unfilled_Via_In_Pad' must not use blanket '(severity ignore)' waiver"
                    )
                if re.search(r"MemberOfFootprint\s*\(\s*['\"]U13['\"]\s*\)", rule_body, re.IGNORECASE):
                    errors.append(
                        f"{dru_path.name}: U13 (MAX98357A) must not have a via-in-pad DRC exemption "
                        f"(U13 EPAD uses offset external GND vias)"
                    )
                for fp_m in re.finditer(r"MemberOfFootprint\s*\(\s*['\"]([^'\"]+)['\"]\s*\)", rule_body, re.IGNORECASE):
                    tail = rule_body[fp_m.end(): fp_m.end() + 60]
                    if not re.search(r"Pad_Number\s*==\s*['\"][^'\"]+['\"]", tail):
                        errors.append(
                            f"{dru_path.name}: blanket footprint exemption for '{fp_m.group(1)}' in "
                            f"PCBWay_No_Unfilled_Via_In_Pad must be narrowed to a specific Pad_Number"
                        )

    pcb_files = sorted(board_dir.glob("*.kicad_pcb"))
    if len(pcb_files) == 1:
        pcb_path = pcb_files[0]
        try:
            pcb_text = pcb_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"{pcb_path.name}: failed to read .kicad_pcb for U13 EPAD check ({exc})")
            return
        fps = _parse_kicad_pcb_footprints(pcb_text)
        u13 = fps.get("U13")
        if u13 is not None:
            ux, uy = float(u13["x"]), float(u13["y"])
            for vm in re.finditer(r"\(via\s+\(at\s+([-0-9.]+)\s+([-0-9.]+)\)", pcb_text):
                vx, vy = float(vm.group(1)), float(vm.group(2))
                if abs(vx - ux) <= 0.60 and abs(vy - uy) <= 0.60:
                    errors.append(
                        f"{pcb_path.name}: U13 EPAD via-in-pad violation at ({vx:.3f}, {vy:.3f}) "
                        f"inside U13 ({ux:.3f}, {uy:.3f}) exposed pad"
                    )


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract visible text strings from uncompressed and Flate-compressed PDF content streams."""
    data = pdf_path.read_bytes()
    chunks: list[bytes] = [data]
    for m in re.finditer(rb"stream\r?\n", data):
        start = m.end()
        end = data.find(b"endstream", start)
        if end == -1:
            continue
        raw = data[start:end]
        try:
            chunks.append(zlib.decompressobj().decompress(raw))
        except zlib.error:
            chunks.append(raw)

    texts: list[str] = []
    for chunk in chunks:
        s = chunk.decode("latin1", errors="ignore")
        for t in re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", s):
            texts.append(t)
        for arr in re.findall(r"\[(.*?)\]\s*TJ", s, re.S):
            parts = re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", arr)
            if parts:
                texts.append(" ".join(parts))
    return " ".join(texts)


def check_engineering_pdf(pdf_path: Path, folder_name: str, errors: list[str]) -> None:
    """Verify a 2D engineering .pdf contains title-block metadata, material/finish callouts, and numeric dimensions."""
    try:
        raw = pdf_path.read_bytes()
    except OSError as exc:
        errors.append(f"{folder_name}/{pdf_path.name}: failed to read PDF ({exc})")
        return
    if not raw.startswith(b"%PDF-"):
        errors.append(f"{folder_name}/{pdf_path.name}: invalid PDF header")
        return
    text = extract_pdf_text(pdf_path)
    if not text.strip():
        errors.append(
            f"{folder_name}/{pdf_path.name}: 2D engineering PDF has no extractable text/annotations "
            f"(blank or unlabeled drawing)"
        )
        return
    if not PDF_TITLE_BLOCK_RE.search(text):
        errors.append(f"{folder_name}/{pdf_path.name}: 2D PDF missing title-block metadata (DESCRIPTION/PROJECT/OWO-*)")
    if not PDF_MATERIAL_FINISH_RE.search(text):
        errors.append(f"{folder_name}/{pdf_path.name}: 2D PDF missing material/finish callout")
    dim_values = set(PDF_DIM_NUM_RE.findall(text))
    if len(dim_values) < 3:
        errors.append(
            f"{folder_name}/{pdf_path.name}: 2D PDF missing numeric dimension labels "
            f"(found {len(dim_values)}, require >= 3)"
        )


COUPON_MJF_STL_RE = re.compile(r"^.+?-coupon-.+-mjf\.stl$", re.IGNORECASE)


def check_cnc_dir(folder: Path, errors: list[str]) -> None:
    if not folder.is_dir():
        errors.append(f"Missing CNC directory: {folder}")
        return
    allow_coupon_mjf = folder.name == "06-dock-test-coupon"
    mjf_stls = [
        p.name
        for p in sorted(folder.iterdir())
        if p.is_file()
        and p.name.lower().endswith("-mjf.stl")
        and not (allow_coupon_mjf and COUPON_MJF_STL_RE.match(p.name))
    ]
    if mjf_stls:
        errors.append(
            f"{folder.name}: MJF STL files {mjf_stls} are disallowed inside CNC directory (move to 05-mjf-prototype/)"
        )
    steps = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in {".step", ".stp"}]
    pdfs = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
    if not steps:
        errors.append(f"{folder.name}: missing .step/.stp 3D model")
    if not pdfs:
        errors.append(f"{folder.name}: missing 2D engineering drawing .pdf")
    for pdf in pdfs:
        check_engineering_pdf(pdf, folder.name, errors)


def check_cover_glass_dir(folder: Path, errors: list[str]) -> None:
    """Validate Terminal cover-glass fabrication deliverables (07-cover-glass/)."""
    if not folder.is_dir():
        errors.append(f"Missing cover-glass directory: {folder}")
        return
    steps = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in {".step", ".stp"}]
    dxfs = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".dxf"]
    pdfs = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
    if not steps:
        errors.append(f"{folder.name}: missing cover-glass .step/.stp 3D model")
    if not dxfs:
        errors.append(f"{folder.name}: missing cover-glass CAD outline/mask .dxf")
    if not pdfs:
        errors.append(f"{folder.name}: missing cover-glass 2D engineering drawing .pdf")
    for pdf in pdfs:
        check_engineering_pdf(pdf, folder.name, errors)

    notes_chunks: list[str] = []
    notes_file = folder / "DRAWING-NOTES.txt"
    if notes_file.is_file():
        try:
            notes_chunks.append(notes_file.read_text(encoding="utf-8", errors="replace"))
        except OSError as exc:
            errors.append(f"{folder.name}/DRAWING-NOTES.txt: failed to read ({exc})")
    for pdf in pdfs:
        try:
            notes_chunks.append(extract_pdf_text(pdf))
        except OSError as exc:
            errors.append(f"{folder.name}/{pdf.name}: failed to extract PDF text ({exc})")
    combined = "\n".join(notes_chunks).lower()
    if not ("black" in combined and ("mask" in combined or "bezel" in combined)):
        errors.append(f"{folder.name}: missing black bezel/mask callout in DRAWING-NOTES.txt or 2D PDF")
    if not ("silkscreen" in combined or "ceramic" in combined):
        errors.append(f"{folder.name}: missing silkscreen/ceramic ink callout in DRAWING-NOTES.txt or 2D PDF")


def _parse_mjf_keeper_boss_y(mjf_dir: Path) -> float | None:
    """Extract MJF steel-keeper boss Y coordinate (mm) from 05-mjf-prototype/PRINT-NOTES.txt if present."""
    notes_path = mjf_dir / "PRINT-NOTES.txt"
    if not notes_path.is_file():
        return None
    try:
        text = notes_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    m = re.search(r"keeper[^\n]*Y\s*=\s*([-+]?\d+(?:\.\d+)?)\s*mm", text, re.IGNORECASE)
    return float(m.group(1)) if m else None


def _compute_step_brep_intersection_mm3(
    step_a: Path,
    step_b: Path,
    mjf_keeper_boss_y: float | None = None,
) -> float | None:
    """Compute exact OpenCASCADE B-Rep intersection volume (mm^3) if OCP is installed, else None."""
    try:
        from OCP.Bnd import Bnd_Box
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
        from OCP.BRepBndLib import BRepBndLib
        from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        from OCP.IFSelect import IFSelect_RetDone
        from OCP.STEPControl import STEPControl_Reader
        from OCP.gp import gp_Trsf, gp_Vec
    except ImportError:
        return None

    def _load(path: Path):
        reader = STEPControl_Reader()
        if reader.ReadFile(str(path)) != IFSelect_RetDone:
            raise ValueError(f"OpenCASCADE failed to read STEP file: {path.name}")
        reader.TransferRoots()
        return reader.OneShape()

    shape_a = _load(step_a)
    shape_b = _load(step_b)
    if mjf_keeper_boss_y is not None:
        # Align CNC-datum keeper STEP to the MJF keeper boss Y datum (4.75 mm from keeper OML bend face).
        bbox = Bnd_Box()
        BRepBndLib.Add_s(shape_b, bbox)
        ymin, ymax = bbox.CornerMin().Y(), bbox.CornerMax().Y()
        cnc_bolt_y = (ymin + 4.75) if mjf_keeper_boss_y >= 0.0 else (ymax - 4.75)
        dy = mjf_keeper_boss_y - cnc_bolt_y
        if abs(dy) > 1e-6:
            trsf = gp_Trsf()
            trsf.SetTranslation(gp_Vec(0.0, dy, 0.0))
            shape_b = BRepBuilderAPI_Transform(shape_b, trsf, True).Shape()
    common = BRepAlgoAPI_Common(shape_a, shape_b)
    common.Build()
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(common.Shape(), props)
    return max(0.0, float(props.Mass()))


def check_mjf_keeper_interference(
    mjf_dir: Path,
    keeper_dir: Path,
    errors: list[str],
    warnings: list[str],
    intersect_fn: Callable[[Path, Path], float | None] | None = None,
    require_brep: bool = False,
) -> None:
    """Verify zero B-Rep interference between 05-mjf-prototype/ and 05-steel-keeper/ STEP parts."""
    if not mjf_dir.is_dir() or not keeper_dir.is_dir():
        return
    mjf_steps = sorted(p for p in mjf_dir.iterdir() if p.is_file() and p.suffix.lower() in {".step", ".stp"})
    keeper_steps = sorted(p for p in keeper_dir.iterdir() if p.is_file() and p.suffix.lower() in {".step", ".stp"})
    if not mjf_steps:
        errors.append(f"{mjf_dir.name}: missing .step/.stp for MJF-vs-keeper B-Rep interference check")
        return
    if not keeper_steps:
        errors.append(f"{keeper_dir.name}: missing .step/.stp for MJF-vs-keeper B-Rep interference check")
        return
    for step_file in mjf_steps + keeper_steps:
        try:
            header = step_file.read_text(encoding="utf-8", errors="ignore")[:64]
        except OSError as exc:
            errors.append(f"{step_file.parent.name}/{step_file.name}: failed to read STEP ({exc})")
            return
        if STEP_HEADER_PREFIX not in header:
            errors.append(f"{step_file.parent.name}/{step_file.name}: invalid STEP header (missing {STEP_HEADER_PREFIX})")
            return

    mjf_boss_y = _parse_mjf_keeper_boss_y(mjf_dir)
    checker = (
        (lambda a, b: _compute_step_brep_intersection_mm3(a, b, mjf_keeper_boss_y=mjf_boss_y))
        if intersect_fn is None
        else intersect_fn
    )
    for mjf_step in mjf_steps:
        for keeper_step in keeper_steps:
            try:
                vol_mm3 = checker(mjf_step, keeper_step)
            except Exception as exc:
                errors.append(
                    f"MJF-vs-keeper B-Rep check failed for {mjf_step.name} vs {keeper_step.name}: {exc}"
                )
                continue
            if vol_mm3 is None:
                msg = (
                    f"MJF-vs-keeper B-Rep interference check skipped ({mjf_step.name} vs {keeper_step.name}): "
                    f"OpenCASCADE (OCP) not installed in current Python environment"
                )
                if require_brep:
                    errors.append(msg)
                else:
                    warnings.append(msg)
                return
            if vol_mm3 > 1e-4:
                errors.append(
                    f"MJF-vs-keeper B-Rep interference detected between {mjf_step.name} and {keeper_step.name}: "
                    f"overlap volume = {vol_mm3:.4f} mm^3 (> 0.0001 mm^3)"
                )


def check_mjf_dir(folder: Path, errors: list[str]) -> None:
    if not folder.is_dir():
        errors.append(f"Missing MJF directory: {folder}")
        return
    meshes = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in {".3mf", ".stl"}]
    if not meshes:
        errors.append(f"{folder.name}: missing .3mf or .stl mesh")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate one or more OwO PCBWay release directories.")
    parser.add_argument(
        "release_dir",
        nargs="+",
        type=Path,
        help="Path(s) to PCBWay release directory (passing multiple enables cross-board Supplier PN duplicate checks)",
    )
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--pcb-only", action="store_true", help="Validate only 01-pcb-pcba/")
    scope.add_argument("--mjf-only", action="store_true", help="Validate only 05-mjf-prototype/")
    scope.add_argument("--mcad-only", action="store_true", help="Validate only CNC, cover glass, MJF, and steel keeper")
    parser.add_argument(
        "--require-brep",
        action="store_true",
        help="Fail instead of warning if OpenCASCADE (OCP) is unavailable for MJF-vs-keeper B-Rep check",
    )
    args = parser.parse_args()

    roots: list[Path] = args.release_dir
    errors: list[str] = []
    warnings: list[str] = []
    supplier_pn_registry: dict[str, tuple[str, str]] = {}

    for root in roots:
        if not root.is_dir():
            print(f"FAIL: release directory does not exist: {root}", file=sys.stderr)
            return 1

        top_zips = [p.name for p in root.glob("*.zip")]
        if top_zips:
            errors.append(
                f"Top-level ZIPs found ({top_zips}); only the Gerber archive inside 01-pcb-pcba/ should be zipped"
            )

        for path in sorted(root.rglob("*")):
            if path.is_file() and path.stat().st_size == 0:
                errors.append(f"Zero-byte file: {path.relative_to(root)}")

        if not args.mjf_only and not args.mcad_only:
            check_stale_root_bom_cpl(root, errors)
            check_pcb_pcba(root / "01-pcb-pcba", errors, warnings, supplier_pn_registry)

        if not args.pcb_only and not args.mjf_only:
            for dirname in CNC_DIRS:
                check_cnc_dir(root / dirname, errors)
            cover_glass_dir = root / "07-cover-glass"
            if cover_glass_dir.exists() or "terminal" in str(root.resolve()).lower():
                check_cover_glass_dir(cover_glass_dir, errors)
            mjf_dir = root / "05-mjf-prototype"
            if mjf_dir.exists():
                check_mjf_dir(mjf_dir, errors)
            keeper_dir = root / "05-steel-keeper"
            if mjf_dir.exists() and keeper_dir.exists():
                check_mjf_keeper_interference(
                    mjf_dir, keeper_dir, errors, warnings, require_brep=args.require_brep
                )
        elif args.mjf_only:
            check_mjf_dir(root / "05-mjf-prototype", errors)

    label = ", ".join(str(r) for r in roots)
    for w in warnings:
        print(f"WARN: {w}")
    if errors:
        for e in errors:
            print(f"FAIL: {e}", file=sys.stderr)
        print(f"\nRED: {len(errors)} validation error(s) in {label}", file=sys.stderr)
        return 1

    print(f"GREEN: PCBWay package validated ({label})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
