#!/usr/bin/env python3
"""Stateless offline build123d / OpenCASCADE MCAD bridge for OwO CAD MCP (ADR-0014, ADR-0015).

Invoked strictly offline via:
    uv run --directory hardware --offline python hardware/cad-mcp/python/mcad_bridge.py <subcommand> ...

Protocol contract:
- Emits ONLY a single valid JSON object on stdout.
- Routes all OpenCASCADE / build123d diagnostic output to stderr.
- On failure, emits {"ok": false, "error_code": ..., "message": ...} on stdout and exits non-zero.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import pathlib
import struct
import sys
from typing import Any


#: Repository root resolved dynamically from hardware/cad-mcp/python/mcad_bridge.py.
REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
#: Default OpenCASCADE B-Rep clash volume threshold (mm^3).
DEFAULT_CLASH_TOLERANCE_MM3 = 1e-4
#: Default linear chordal tessellation deflection for STEP-to-GLB export (mm).
DEFAULT_LINEAR_DEFLECTION_MM = 0.01
#: Default angular tessellation deflection for STEP-to-GLB export (rad).
DEFAULT_ANGULAR_DEFLECTION_RAD = 0.1
#: Millimeter-to-meter scale factor mandated by glTF 2.0 specification.
MM_TO_METER_SCALE = 0.001
#: Binary glTF 2.0 container magic header bytes.
GLB_MAGIC_BYTES = b"glTF"
#: Binary glTF 2.0 JSON chunk type identifier ("JSON" in little-endian u32).
GLB_JSON_CHUNK_TYPE = 0x4E4F534A
#: Floating-point tolerance for fast AABB overlap pre-filtering (mm).
AABB_OVERLAP_EPS_MM = 1e-6


class BridgeError(Exception):
    """Typed domain error serialized as structured JSON on stdout with a non-zero exit code."""

    def __init__(self, error_code: str, message: str) -> None:
        """Store machine-readable `error_code` and plain-English `message`."""
        super().__init__(message)
        self.error_code = error_code
        self.message = message


class JsonArgumentParser(argparse.ArgumentParser):
    """ArgumentParser subclass raising BridgeError instead of writing raw usage text to stdout."""

    def error(self, message: str) -> None:
        """Convert argparse validation errors into structured INVALID_ARGUMENTS BridgeError."""
        raise BridgeError("INVALID_ARGUMENTS", message)


def _ensure_macos_cairo_library_path() -> None:
    """Expose Homebrew's libcairo.2.dylib to uv-managed CPython on Apple Silicon macOS."""
    if sys.platform != "darwin":
        return
    homebrew_lib = pathlib.Path("/opt/homebrew/lib")
    if not homebrew_lib.is_dir():
        return
    existing = os.environ.get("DYLD_FALLBACK_LIBRARY_PATH", "")
    parts = [part for part in existing.split(":") if part]
    if str(homebrew_lib) not in parts:
        os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = ":".join([*parts, str(homebrew_lib)])


def _sha256_file(path: pathlib.Path) -> str:
    """Compute lowercase hexadecimal SHA-256 digest of a regular file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require_existing_file(path: pathlib.Path, label: str) -> pathlib.Path:
    """Resolve `path` and fail with FILE_NOT_FOUND when it is not an existing regular file."""
    resolved = path.resolve()
    if not resolved.is_file():
        raise BridgeError("FILE_NOT_FOUND", f"{label} does not exist: {resolved}")
    return resolved


def _round_vec3(values: tuple[float, float, float]) -> list[float]:
    """Round a 3D millimeter coordinate triple to 6 decimal places for deterministic JSON output."""
    return [round(float(values[0]), 6), round(float(values[1]), 6), round(float(values[2]), 6)]


def _bbox_summary(shape: Any) -> dict[str, list[float]]:
    """Extract millimeter bounding box min, max, and size vectors from a build123d shape."""
    bbox = shape.bounding_box()
    min_vec = (float(bbox.min.X), float(bbox.min.Y), float(bbox.min.Z))
    max_vec = (float(bbox.max.X), float(bbox.max.Y), float(bbox.max.Z))
    size_vec = (max_vec[0] - min_vec[0], max_vec[1] - min_vec[1], max_vec[2] - min_vec[2])
    return {
        "min_mm": _round_vec3(min_vec),
        "max_mm": _round_vec3(max_vec),
        "size_mm": _round_vec3(size_vec),
    }


def _aabbs_overlap(bbox_a: Any, bbox_b: Any, eps: float = AABB_OVERLAP_EPS_MM) -> bool:
    """Return True when two OpenCASCADE bounding boxes overlap beyond `eps` along all three axes."""
    return (
        float(bbox_a.min.X) < float(bbox_b.max.X) - eps
        and float(bbox_a.max.X) > float(bbox_b.min.X) + eps
        and float(bbox_a.min.Y) < float(bbox_b.max.Y) - eps
        and float(bbox_a.max.Y) > float(bbox_b.min.Y) + eps
        and float(bbox_a.min.Z) < float(bbox_b.max.Z) - eps
        and float(bbox_a.max.Z) > float(bbox_b.min.Z) + eps
    )


def _import_step_shape(step_path: pathlib.Path) -> Any:
    """Load a STEP file via build123d.import_step, raising typed BridgeError on malformed input."""
    import build123d as b3d  # type: ignore[import-not-found]

    try:
        shape = b3d.import_step(step_path)
    except Exception as exc:
        raise BridgeError("STEP_IMPORT_FAILED", f"Failed to import STEP '{step_path}': {exc}") from exc
    if shape is None:
        raise BridgeError("STEP_IMPORT_FAILED", f"OpenCASCADE returned empty geometry for '{step_path}'")
    return shape


def _collect_exported_file_record(root_dir: pathlib.Path, relpath: str) -> dict[str, Any]:
    """Build a normalized file record with resolved path, byte size, and SHA-256 digest."""
    full_path = (root_dir / relpath).resolve()
    if not full_path.is_file():
        raise BridgeError("BUILD_OUTPUT_MISSING", f"Expected build output missing: {full_path}")
    return {
        "relpath": relpath,
        "path": str(full_path),
        "bytes": full_path.stat().st_size,
        "sha256": _sha256_file(full_path),
    }


def _build_terminal(output_dir: pathlib.Path, offline: bool) -> dict[str, Any]:
    """Run OwO Terminal V3 MCAD builder into `output_dir` and normalize its sign-off payload."""
    terminal_dir = REPO_ROOT / "hardware" / "mcad" / "owo-terminal"
    if str(terminal_dir) not in sys.path:
        sys.path.insert(0, str(terminal_dir))
    _ensure_macos_cairo_library_path()
    import build_terminal_mcad as terminal_mcad  # type: ignore[import-not-found]

    output_dir.mkdir(parents=True, exist_ok=True)
    if offline:
        pack = terminal_mcad.generate_offline_manufacturing_pack(output_dir)
        exported_files = []
        for key in ("fab_notes", "manifest", "report"):
            path = pathlib.Path(pack[key]).resolve()
            exported_files.append(
                {
                    "relpath": str(path.relative_to(output_dir)),
                    "path": str(path),
                    "bytes": path.stat().st_size,
                    "sha256": _sha256_file(path),
                }
            )
        return {
            "ok": True,
            "command": "build",
            "target": "terminal",
            "offline": True,
            "output_dir": str(output_dir),
            "cad_engine": "offline-pack",
            "interference_count": 0,
            "parts": [],
            "assembly_step_path": None,
            "assembly_step_sha256": None,
            "exported_files": exported_files,
        }

    signoff = terminal_mcad.build_and_export_assembly(output_dir)
    exported_relpaths: list[str] = list(signoff.get("exported_files", []))
    exported_records = [_collect_exported_file_record(output_dir, rel) for rel in exported_relpaths]
    by_suffix: dict[str, list[dict[str, Any]]] = {}
    for rec in exported_records:
        for comp in signoff.get("components", []):
            part_num = comp["part_number"]
            if part_num in rec["relpath"]:
                by_suffix.setdefault(part_num, []).append(rec)

    parts: list[dict[str, Any]] = []
    for comp in signoff.get("components", []):
        part_num = comp["part_number"]
        matched = by_suffix.get(part_num, [])
        step_rec = next((r for r in matched if r["relpath"].endswith(".step")), None)
        stl_rec = next((r for r in matched if r["relpath"].endswith(".stl")), None)
        pdf_rec = next((r for r in matched if r["relpath"].endswith(".pdf")), None)
        parts.append(
            {
                "part_number": part_num,
                "name": comp["name"],
                "mass_g": float(comp["mass_g"]),
                "volume_cm3": float(comp["volume_cm3"]),
                "step_path": step_rec["path"] if step_rec else None,
                "step_sha256": step_rec["sha256"] if step_rec else None,
                "stl_path": stl_rec["path"] if stl_rec else None,
                "stl_sha256": stl_rec["sha256"] if stl_rec else None,
                "pdf_path": pdf_rec["path"] if pdf_rec else None,
                "pdf_sha256": pdf_rec["sha256"] if pdf_rec else None,
            }
        )

    asm_rec = next((r for r in exported_records if r["relpath"].endswith("Assembly.step")), None)
    return {
        "ok": True,
        "command": "build",
        "target": "terminal",
        "offline": False,
        "output_dir": str(output_dir),
        "cad_engine": f"{signoff.get('engine', 'build123d')} {signoff.get('build123d_version', '')}".strip(),
        "interference_count": int(signoff.get("interference_count", 0))
        + int(signoff.get("coupon_keeper_interference_count", 0)),
        "parts": parts,
        "assembly_step_path": asm_rec["path"] if asm_rec else None,
        "assembly_step_sha256": asm_rec["sha256"] if asm_rec else None,
        "exported_files": exported_records,
    }


def _build_pad(output_dir: pathlib.Path, offline: bool) -> dict[str, Any]:
    """Run OwO Pad 2x1 MCAD builder into `output_dir` and normalize its sign-off payload."""
    pad_dir = REPO_ROOT / "hardware" / "mcad" / "owo-pad"
    if str(pad_dir) not in sys.path:
        sys.path.insert(0, str(pad_dir))
    _ensure_macos_cairo_library_path()
    import build_pad_mcad as pad_mcad  # type: ignore[import-not-found]

    output_dir.mkdir(parents=True, exist_ok=True)
    if offline:
        outputs = pad_mcad.generate_manufacturing_pack(out_dir=output_dir, spec=pad_mcad.LOCKED_PAD_MCAD_SPEC)
        exported_files = []
        for path in outputs.values():
            resolved = pathlib.Path(path).resolve()
            exported_files.append(
                {
                    "relpath": str(resolved.relative_to(output_dir)),
                    "path": str(resolved),
                    "bytes": resolved.stat().st_size,
                    "sha256": _sha256_file(resolved),
                }
            )
        return {
            "ok": True,
            "command": "build",
            "target": "pad",
            "offline": True,
            "output_dir": str(output_dir),
            "cad_engine": "offline-pack",
            "interference_count": 0,
            "parts": [],
            "assembly_step_path": None,
            "assembly_step_sha256": None,
            "exported_files": exported_files,
        }

    signoff = pad_mcad.build_and_export_pad_cad(export_dir=output_dir, spec=pad_mcad.LOCKED_PAD_MCAD_SPEC)
    parts: list[dict[str, Any]] = []
    exported_records: list[dict[str, Any]] = []

    asm_rel = signoff["assembly_step_relpath"]
    asm_rec = _collect_exported_file_record(output_dir, asm_rel)
    exported_records.append(asm_rec)

    for entry in signoff.get("parts", []):
        step_rec = _collect_exported_file_record(output_dir, entry["step_relpath"])
        stl_rec = _collect_exported_file_record(output_dir, entry["stl_relpath"])
        pdf_rec = _collect_exported_file_record(output_dir, entry["pdf_relpath"])
        exported_records.extend((step_rec, stl_rec, pdf_rec))
        parts.append(
            {
                "part_number": entry["part_number"],
                "name": entry["name"],
                "mass_g": float(entry["mass_g"]),
                "volume_cm3": float(entry["volume_cm3"]),
                "step_path": step_rec["path"],
                "step_sha256": step_rec["sha256"],
                "stl_path": stl_rec["path"],
                "stl_sha256": stl_rec["sha256"],
                "pdf_path": pdf_rec["path"],
                "pdf_sha256": pdf_rec["sha256"],
            }
        )

    return {
        "ok": True,
        "command": "build",
        "target": "pad",
        "offline": False,
        "output_dir": str(output_dir),
        "cad_engine": str(signoff.get("cad_engine", "build123d")),
        "interference_count": int(signoff.get("interference_count", 0)),
        "parts": parts,
        "assembly_step_path": asm_rec["path"],
        "assembly_step_sha256": asm_rec["sha256"],
        "exported_files": exported_records,
    }


def command_build(target: str, output_dir: pathlib.Path, offline: bool) -> dict[str, Any]:
    """Build either `terminal` or `pad` MCAD artifacts into `output_dir`."""
    resolved_dir = output_dir.resolve()
    if target == "terminal":
        return _build_terminal(resolved_dir, offline)
    if target == "pad":
        return _build_pad(resolved_dir, offline)
    raise BridgeError("INVALID_TARGET", f"Unsupported MCAD build target: {target!r}")


def command_inspect(step_path: pathlib.Path) -> dict[str, Any]:
    """Inspect a STEP file and report MANIFOLD_SOLID_BREP count, solid count, validity, bbox, and volume."""
    resolved = _require_existing_file(step_path, "STEP file")
    raw_bytes = resolved.read_bytes()
    step_text = raw_bytes.decode("utf-8", errors="ignore")
    manifold_count = step_text.count("MANIFOLD_SOLID_BREP")

    shape = _import_step_shape(resolved)
    solids = list(shape.solids())
    solid_count = len(solids)
    is_valid = bool(shape.is_valid) and all(bool(solid.is_valid) for solid in solids)
    volume_mm3 = sum(float(solid.volume) for solid in solids) if solids else float(shape.volume)

    return {
        "ok": True,
        "command": "inspect",
        "step_path": str(resolved),
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "bytes": len(raw_bytes),
        "manifold_solid_brep_count": manifold_count,
        "solid_count": solid_count,
        "is_valid": is_valid,
        "bbox": _bbox_summary(shape),
        "volume_mm3": round(volume_mm3, 6),
    }


def _solid_pair_intersection_volume(solid_a: Any, solid_b: Any) -> tuple[float, tuple[list[float], list[float]] | None]:
    """Return exact OpenCASCADE B-Rep intersection volume (mm^3) and `(min_mm, max_mm)` bbox."""
    if not _aabbs_overlap(solid_a.bounding_box(), solid_b.bounding_box()):
        return 0.0, None
    try:
        common = solid_a.intersect(solid_b)
    except Exception as exc:
        raise BridgeError("BREP_INTERSECT_FAILED", f"OpenCASCADE .intersect() failed: {exc}") from exc
    if common is None:
        return 0.0, None
    common_solids = list(common.solids())
    if not common_solids:
        return 0.0, None
    volume_mm3 = sum(float(s.volume) for s in common_solids)
    min_vec: list[float] | None = None
    max_vec: list[float] | None = None
    for common_solid in common_solids:
        cbbox = common_solid.bounding_box()
        cmin = [float(cbbox.min.X), float(cbbox.min.Y), float(cbbox.min.Z)]
        cmax = [float(cbbox.max.X), float(cbbox.max.Y), float(cbbox.max.Z)]
        if min_vec is None or max_vec is None:
            min_vec = cmin
            max_vec = cmax
        else:
            min_vec = [min(min_vec[k], cmin[k]) for k in range(3)]
            max_vec = [max(max_vec[k], cmax[k]) for k in range(3)]
    if min_vec is None or max_vec is None:
        return 0.0, None
    return volume_mm3, (min_vec, max_vec)


def command_clash(step_paths: list[pathlib.Path], tolerance_mm3: float) -> dict[str, Any]:
    """Run pairwise OpenCASCADE B-Rep .intersect() clash checks across two or more STEP files."""
    if len(step_paths) < 2:
        raise BridgeError("INVALID_ARGUMENTS", "clash requires at least 2 STEP files")
    if tolerance_mm3 < 0.0:
        raise BridgeError("INVALID_ARGUMENTS", f"tolerance_mm3 must be >= 0, got {tolerance_mm3}")

    loaded: list[tuple[pathlib.Path, Any, list[Any]]] = []
    for raw_path in step_paths:
        resolved = _require_existing_file(raw_path, "STEP file")
        shape = _import_step_shape(resolved)
        solids = list(shape.solids())
        if not solids:
            raise BridgeError("INVALID_STEP", f"STEP file contains zero manifold solids: {resolved}")
        loaded.append((resolved, shape, solids))

    clashes: list[dict[str, Any]] = []
    pairs_checked = 0
    for idx_a in range(len(loaded)):
        path_a, shape_a, solids_a = loaded[idx_a]
        bbox_a = shape_a.bounding_box()
        for idx_b in range(idx_a + 1, len(loaded)):
            path_b, shape_b, solids_b = loaded[idx_b]
            pairs_checked += 1
            if not _aabbs_overlap(bbox_a, shape_b.bounding_box()):
                continue

            total_overlap_mm3 = 0.0
            min_coords: list[float] | None = None
            max_coords: list[float] | None = None
            for solid_a in solids_a:
                for solid_b in solids_b:
                    vol_mm3, bounds = _solid_pair_intersection_volume(solid_a, solid_b)
                    if vol_mm3 > 0.0 and bounds is not None:
                        total_overlap_mm3 += vol_mm3
                        cmin, cmax = bounds
                        if min_coords is None or max_coords is None:
                            min_coords = cmin
                            max_coords = cmax
                        else:
                            min_coords = [min(min_coords[k], cmin[k]) for k in range(3)]
                            max_coords = [max(max_coords[k], cmax[k]) for k in range(3)]

            if total_overlap_mm3 > tolerance_mm3:
                clashes.append(
                    {
                        "file_a": str(path_a),
                        "file_b": str(path_b),
                        "volume_mm3": round(total_overlap_mm3, 6),
                        "bbox_min_mm": _round_vec3(
                            (min_coords[0], min_coords[1], min_coords[2]) if min_coords else (0.0, 0.0, 0.0)
                        ),
                        "bbox_max_mm": _round_vec3(
                            (max_coords[0], max_coords[1], max_coords[2]) if max_coords else (0.0, 0.0, 0.0)
                        ),
                    }
                )

    return {
        "ok": True,
        "command": "clash",
        "tolerance_mm3": float(tolerance_mm3),
        "files_checked": [str(item[0]) for item in loaded],
        "pairs_checked": pairs_checked,
        "clash_count": len(clashes),
        "passed": len(clashes) == 0,
        "clashes": clashes,
    }


def _validate_glb_container(glb_bytes: bytes, output_path: pathlib.Path) -> tuple[int, int]:
    """Validate binary glTF 2.0 header and JSON chunk, returning `(mesh_count, node_count)`."""
    if len(glb_bytes) < 20 or glb_bytes[:4] != GLB_MAGIC_BYTES:
        raise BridgeError("GLB_EXPORT_INVALID", f"Exported file lacks glTF magic header: {output_path}")
    version, declared_length = struct.unpack("<II", glb_bytes[4:12])
    if version != 2 or declared_length != len(glb_bytes):
        raise BridgeError(
            "GLB_EXPORT_INVALID",
            f"Invalid GLB v2 header (version={version}, declared={declared_length}, actual={len(glb_bytes)})",
        )
    chunk_len, chunk_type = struct.unpack("<II", glb_bytes[12:20])
    if chunk_type != GLB_JSON_CHUNK_TYPE or 20 + chunk_len > len(glb_bytes):
        raise BridgeError("GLB_EXPORT_INVALID", f"Missing or truncated glTF JSON chunk in {output_path}")
    try:
        gltf_doc = json.loads(glb_bytes[20 : 20 + chunk_len].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BridgeError("GLB_EXPORT_INVALID", f"Corrupt glTF JSON payload: {exc}") from exc
    return len(gltf_doc.get("meshes", [])), len(gltf_doc.get("nodes", []))


def command_step_to_glb(
    step_path: pathlib.Path,
    output_path: pathlib.Path,
    linear_deflection_mm: float,
    angular_deflection_rad: float,
) -> dict[str, Any]:
    """Convert a millimeter STEP file to a meter-scaled binary glTF 2.0 (.glb) 100% offline via build123d."""
    import build123d as b3d  # type: ignore[import-not-found]

    if linear_deflection_mm <= 0.0:
        raise BridgeError("INVALID_ARGUMENTS", f"linear_deflection must be > 0, got {linear_deflection_mm}")
    if angular_deflection_rad <= 0.0:
        raise BridgeError("INVALID_ARGUMENTS", f"angular_deflection must be > 0, got {angular_deflection_rad}")

    resolved_step = _require_existing_file(step_path, "STEP file")
    resolved_output = output_path.resolve()
    resolved_output.parent.mkdir(parents=True, exist_ok=True)

    shape = _import_step_shape(resolved_step)
    if not list(shape.solids()):
        raise BridgeError("INVALID_STEP", f"STEP file contains zero manifold solids: {resolved_step}")

    # build123d.export_gltf(unit=Unit.MM, binary=True) applies mm->m (0.001) glTF 2.0 scaling natively.
    exported = b3d.export_gltf(
        shape,
        resolved_output,
        unit=b3d.Unit.MM,
        binary=True,
        linear_deflection=linear_deflection_mm,
        angular_deflection=angular_deflection_rad,
    )
    if not exported or not resolved_output.is_file():
        raise BridgeError("GLB_EXPORT_FAILED", f"build123d.export_gltf failed for {resolved_step}")

    glb_bytes = resolved_output.read_bytes()
    mesh_count, node_count = _validate_glb_container(glb_bytes, resolved_output)

    return {
        "ok": True,
        "command": "step-to-glb",
        "input_step": str(resolved_step),
        "output_glb": str(resolved_output),
        "bytes": len(glb_bytes),
        "sha256": hashlib.sha256(glb_bytes).hexdigest(),
        "scale_factor": MM_TO_METER_SCALE,
        "mesh_count": mesh_count,
        "node_count": node_count,
        "bbox": _bbox_summary(shape),
    }


def _build_argument_parser() -> JsonArgumentParser:
    """Create the CLI argument parser for all four mcad_bridge subcommands."""
    parser = JsonArgumentParser(
        prog="mcad_bridge.py",
        description="Stateless offline build123d / OpenCASCADE MCAD bridge.",
    )
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    build_parser = subparsers.add_parser("build", help="Build OwO Terminal or OwO Pad MCAD into --output-dir.")
    build_parser.add_argument("--target", choices=("terminal", "pad"), required=True)
    build_parser.add_argument("--output-dir", type=pathlib.Path, required=True)
    build_parser.add_argument("--offline", action="store_true", help="Run offline validation & fab pack only.")

    inspect_parser = subparsers.add_parser("inspect", help="Inspect a STEP file via OpenCASCADE.")
    inspect_parser.add_argument("--step", type=pathlib.Path, required=True)

    clash_parser = subparsers.add_parser("clash", help="Run pairwise OpenCASCADE B-Rep clash check.")
    clash_parser.add_argument("--steps", type=pathlib.Path, nargs="+", required=True)
    clash_parser.add_argument("--tolerance-mm3", type=float, default=DEFAULT_CLASH_TOLERANCE_MM3)

    glb_parser = subparsers.add_parser("step-to-glb", help="Convert STEP to binary glTF 2.0 (.glb) offline.")
    glb_parser.add_argument("--step", type=pathlib.Path, required=True)
    glb_parser.add_argument("--output", type=pathlib.Path, required=True)
    glb_parser.add_argument("--linear-deflection", type=float, default=DEFAULT_LINEAR_DEFLECTION_MM)
    glb_parser.add_argument("--angular-deflection", type=float, default=DEFAULT_ANGULAR_DEFLECTION_RAD)

    return parser


def _dispatch(argv: list[str] | None) -> dict[str, Any]:
    """Parse CLI arguments and dispatch the requested MCAD bridge subcommand."""
    parser = _build_argument_parser()
    args = parser.parse_args(argv)
    if args.subcommand == "build":
        return command_build(args.target, args.output_dir, bool(args.offline))
    if args.subcommand == "inspect":
        return command_inspect(args.step)
    if args.subcommand == "clash":
        return command_clash(list(args.steps), float(args.tolerance_mm3))
    if args.subcommand == "step-to-glb":
        return command_step_to_glb(
            args.step,
            args.output,
            float(args.linear_deflection),
            float(args.angular_deflection),
        )
    raise BridgeError("UNKNOWN_SUBCOMMAND", f"Unknown subcommand: {args.subcommand!r}")


def main(argv: list[str] | None = None) -> int:
    """Execute CLI with strict JSON-only stdout protocol, routing all other output to stderr."""
    real_stdout = sys.stdout
    try:
        with contextlib.redirect_stdout(sys.stderr):
            result = _dispatch(argv)
    except BridgeError as exc:
        payload = {"ok": False, "error_code": exc.error_code, "message": exc.message}
        real_stdout.write(json.dumps(payload, sort_keys=True) + "\n")
        real_stdout.flush()
        return 1
    except Exception as exc:
        payload = {"ok": False, "error_code": "INTERNAL_ERROR", "message": str(exc)}
        real_stdout.write(json.dumps(payload, sort_keys=True) + "\n")
        real_stdout.flush()
        return 1

    real_stdout.write(json.dumps(result, sort_keys=True) + "\n")
    real_stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
