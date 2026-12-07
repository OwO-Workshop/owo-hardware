#!/usr/bin/env python3
"""Validate an OwO Terminal PCBWay release package under hardware/releases/<rev>/pcbway/."""

from __future__ import annotations

import argparse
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
OUTLINE_EXTS = {".gko", ".gm1"}
DRILL_EXTS = {".drl", ".txt", ".xln"}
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
    zips = sorted(pcb_dir.glob("*.zip"))
    if len(zips) != 1:
        errors.append(f"{pcb_dir.name}: expected 1 Gerber .zip, found {len(zips)}")
    else:
        gerber_zip = zips[0]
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
                        if not is_dnp and mount_type not in {"tht", "dnp", "mechanical", "fiducial"}:
                            bom_smt_designators.update(desigs)

    cpl_designators: set[str] = set()
    cpl_parsed: dict[str, tuple[float, float, float]] = {}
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
                        if len(parsed_nums) == 3 and desig:
                            cpl_parsed[desig] = (parsed_nums["mid x"], parsed_nums["mid y"], parsed_nums["rotation"])

                        layer = cell(col_map["layer"]).lower()
                        if layer not in {"top", "bottom"}:
                            errors.append(f"{cpl_path.name} row {row_num}: Layer '{cell(col_map['layer'])}' must be Top or Bottom")

    if (bom_smt_designators or bom_all_designators) and cpl_designators:
        missing_in_cpl = sorted(bom_smt_designators - cpl_designators)
        extra_in_cpl = sorted(cpl_designators - bom_smt_designators)
        if missing_in_cpl:
            errors.append(f"BOM/CPL mismatch: SMT/Hybrid designators missing from CPL: {missing_in_cpl}")
        if extra_in_cpl:
            errors.append(
                f"BOM/CPL mismatch: CPL contains DNP/THT/non-SMT or unknown designators: {extra_in_cpl}"
            )

    if cpl_parsed:
        _check_cpl_geometry_against_pcb(pcb_dir, cpl_parsed, errors)


USB4105_BODY_CENTROID_LOCAL_Y_MM = -1.075


def _check_cpl_geometry_against_pcb(
    pcb_dir: Path,
    cpl_parsed: dict[str, tuple[float, float, float]],
    errors: list[str],
) -> None:
    """Verify USB4105 body-centroid offset and SOT-23-3 IPC-7351B rotation against sibling .kicad_pcb."""
    pkg_root = pcb_dir.resolve().parent
    if pkg_root.name != "pcbway-kicad10":
        return
    pcb_files = sorted(pkg_root.parent.glob("*.kicad_pcb"))
    if len(pcb_files) != 1:
        return
    try:
        pcb_text = pcb_files[0].read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"{pcb_files[0].name}: failed to read PCB for CPL geometry check ({exc})")
        return

    for match in re.finditer(r'\t\(footprint "([^"]+)"(.*?)\n\t\)', pcb_text, re.S):
        fp_name, body = match.group(1), match.group(2)
        if not (fp_name.endswith("GCT_USB4105_GF_A_USBC_16PIN") or fp_name.endswith("SOT23_3_0P95MM_PITCH")):
            continue
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', body)
        at_m = re.search(r"\n\t\t\(at ([^)]+)\)", body)
        if not ref_m or not at_m:
            continue
        ref = ref_m.group(1).strip()
        if ref not in cpl_parsed:
            continue
        if re.search(r'\n\t\t\(layer "B\.Cu"\)', body):
            errors.append(f"CPL geometry check for {ref} ({fp_name}): B.Cu placement is not supported")
            continue
        at_parts = at_m.group(1).split()
        try:
            px, py = float(at_parts[0]), float(at_parts[1])
            prot = float(at_parts[2]) if len(at_parts) >= 3 else 0.0
        except (IndexError, ValueError) as exc:
            errors.append(f"{pcb_files[0].name}: malformed (at ...) for {ref} ({exc})")
            continue
        cx, cy, crot = cpl_parsed[ref]

        if fp_name.endswith("GCT_USB4105_GF_A_USBC_16PIN"):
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
        elif fp_name.endswith("SOT23_3_0P95MM_PITCH"):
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
            rot_diff = abs(((crot - prot) + 180.0) % 360.0 - 180.0)
            if rot_diff > 0.5:
                errors.append(
                    f"CPL rotation mismatch for {ref} (SOT23_3_0P95MM_PITCH): "
                    f"got {crot:.1f} deg, expected IPC-7351B {prot % 360.0:.1f} deg"
                )


def check_stale_root_bom_cpl(root: Path, errors: list[str]) -> None:
    """Reject stale top-level BOM/CPL files sitting alongside pcbway-kicad10/."""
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


def check_cnc_dir(folder: Path, errors: list[str]) -> None:
    if not folder.is_dir():
        errors.append(f"Missing CNC directory: {folder}")
        return
    steps = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in {".step", ".stp"}]
    pdfs = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"]
    if not steps:
        errors.append(f"{folder.name}: missing .step/.stp 3D model")
    if not pdfs:
        errors.append(f"{folder.name}: missing 2D engineering drawing .pdf")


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

        if not args.mjf_only:
            check_stale_root_bom_cpl(root, errors)
            check_pcb_pcba(root / "01-pcb-pcba", errors, warnings, supplier_pn_registry)

        if not args.pcb_only and not args.mjf_only:
            for dirname in CNC_DIRS:
                check_cnc_dir(root / dirname, errors)
            mjf_dir = root / "05-mjf-prototype"
            if mjf_dir.exists():
                check_mjf_dir(mjf_dir, errors)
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
