#!/usr/bin/env python3
"""Batched one-shot headless Blender 5.2 LTS CAD verification, render, and export runner.

Reads a schema-validated JSON job manifest passed after `-- <job.json>` and executes all
requested stages in ONE headless Blender process (zero eval/exec, zero network):
  1. CAD ingestion (build123d .glb/.obj/.stl/.step + KiCad pcb .glb with PBR materials)
     plus optional dimensional datum-drift checks
  2. Triangulated BVHTree.FromPolygons all-pairs collision & clearance matrix (with
     intentional-touch allowlist) + synthetic 12.5 x 7.0 x 18.0 mm USB-C overmold plug sweep
  3. bmesh watertight/manifold audit, inward-normal BVHTree raycast wall-thickness check
     (>= 0.80 mm FDM / >= 1.35 mm CNC), and > 45 deg downward overhang area (mm^2)
  4. Cycles Metal GPU + OpenImageDenoise (OIDN) macro QC PNG renders (with optional
     BLENDER_EEVEE preview engine and automatic CPU fallback on non-Metal hosts)
  5. OwO Studio .glb + components_manifest.json and mm-scaled STL handoff (1000.0x)

Writes the deterministic JSON report atomically (0o600 + fsync + os.replace) to `report_path`.
"""

from __future__ import annotations

import json
import math
import os
import secrets
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

_COMMON_DIR = Path(__file__).resolve().parent
_BLENDER_DIR = _COMMON_DIR.parent
if str(_BLENDER_DIR) not in sys.path:
    sys.path.insert(0, str(_BLENDER_DIR))

from common.cad_import_bridge import (  # noqa: E402
    CANONICAL_FORWARD_AXIS,
    CANONICAL_UP_AXIS,
    MM,
    import_mesh_file,
)

SCHEMA_VERSION = "1.0.0"
"""Supported JSON job manifest and report schema version."""

MM_PER_M = 1000.0
"""Meters-to-millimeters conversion factor."""

DEFAULT_FDM_MIN_WALL_MM = 0.80
"""Default minimum wall thickness threshold in millimeters for FDM/MJF printing."""

DEFAULT_CNC_MIN_WALL_MM = 1.35
"""Default minimum wall thickness threshold in millimeters for CNC 6061 aluminum."""

DEFAULT_OVERHANG_ANGLE_DEG = 45.0
"""Default unsupported downward overhang angle from vertical in degrees."""

DEFAULT_BED_CONTACT_TOLERANCE_MM = 0.05
"""Height above a mesh's minimum Z treated as resting on the build plate rather than overhanging."""

DEFAULT_USBC_PLUG_WIDTH_MM = 12.5
"""ADR-0011 synthetic USB-C overmold plug width in millimeters."""

DEFAULT_USBC_PLUG_HEIGHT_MM = 7.0
"""ADR-0011 synthetic USB-C overmold plug height in millimeters."""

DEFAULT_USBC_PLUG_LENGTH_MM = 18.0
"""ADR-0011 synthetic USB-C overmold plug sweep length in millimeters."""

DEFAULT_STL_EXPORT_SCALE = 1000.0
"""Default global_scale converting Blender meters to millimeters on STL export."""

WALL_RAY_OFFSET_M = 1e-6
"""1-micron inward raycast offset preventing self-intersection on the originating triangle."""

OPPOSING_NORMAL_DOT_MAX = -0.25
"""Maximum dot product between launch and hit face normals to accept as an opposing wall hit."""

ALLOWED_TOP_LEVEL_KEYS = frozenset(
    {
        "schema_version",
        "report_path",
        "inputs",
        "datum_checks",
        "collision_matrix",
        "usbc_port_sweeps",
        "mesh_audits",
        "renders",
        "glb_export",
        "stl_exports",
    }
)
"""Allowlisted top-level JSON manifest keys; unknown keys fail validation closed."""

ALLOWED_RENDER_ENGINES = frozenset({"CYCLES", "BLENDER_EEVEE"})
"""Permitted Blender 5.2 render engine identifiers."""

STUDIO_COLLECTION_NAME = "Headless_QC_Studio"
"""Temporary collection name holding studio lights and cameras excluded from CAD exports."""

PNG_MAGIC_HEADER = b"\x89PNG\r\n\x1a\n"
"""Required 8-byte PNG signature verified after headless render writes."""


class JobValidationError(ValueError):
    """Raised when a headless runner JSON job manifest fails strict schema validation."""


def _is_number(value) -> bool:
    """Return True if value is a finite int or float (excluding bool)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _validate_vec3(value, field_name: str) -> tuple[float, float, float]:
    """Validate and convert a JSON 3-element numeric vector into a float 3-tuple."""
    if not isinstance(value, list) or len(value) != 3 or not all(_is_number(v) for v in value):
        raise JobValidationError(f"{field_name} must be a 3-element array of finite numbers")
    return (float(value[0]), float(value[1]), float(value[2]))


def _validate_non_empty_str(value, field_name: str) -> str:
    """Validate that value is a non-empty string without NUL bytes."""
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise JobValidationError(f"{field_name} must be a non-empty string without NUL bytes")
    return value


def validate_job_spec(spec) -> dict:
    """Validate a decoded JSON job manifest fail-closed before touching Blender state."""
    if not isinstance(spec, dict):
        raise JobValidationError("Job manifest root must be a JSON object")

    unknown = set(spec.keys()) - ALLOWED_TOP_LEVEL_KEYS
    if unknown:
        raise JobValidationError(f"Unknown top-level job manifest keys: {sorted(unknown)}")

    if spec.get("schema_version") != SCHEMA_VERSION:
        raise JobValidationError(
            f"Unsupported schema_version {spec.get('schema_version')!r}; expected {SCHEMA_VERSION!r}"
        )

    _validate_non_empty_str(spec.get("report_path"), "report_path")

    inputs = spec.get("inputs")
    if not isinstance(inputs, list) or len(inputs) == 0:
        raise JobValidationError("inputs must be a non-empty list of CAD input specifications")

    seen_names: set[str] = set()
    for idx, entry in enumerate(inputs):
        if not isinstance(entry, dict):
            raise JobValidationError(f"inputs[{idx}] must be a JSON object")
        name = _validate_non_empty_str(entry.get("name"), f"inputs[{idx}].name")
        if name in seen_names:
            raise JobValidationError(f"Duplicate CAD input name: {name!r}")
        seen_names.add(name)
        _validate_non_empty_str(entry.get("path"), f"inputs[{idx}].path")
        if "unit_scale" in entry and entry["unit_scale"] is not None:
            if not _is_number(entry["unit_scale"]) or entry["unit_scale"] <= 0.0:
                raise JobValidationError(f"inputs[{idx}].unit_scale must be a positive number")
        if "location_mm" in entry and entry["location_mm"] is not None:
            _validate_vec3(entry["location_mm"], f"inputs[{idx}].location_mm")
        if "rotation_deg" in entry and entry["rotation_deg"] is not None:
            _validate_vec3(entry["rotation_deg"], f"inputs[{idx}].rotation_deg")
        if "step_converter_cmd" in entry and entry["step_converter_cmd"] is not None:
            cmd = entry["step_converter_cmd"]
            if not isinstance(cmd, list) or not cmd or not all(isinstance(c, str) and c for c in cmd):
                raise JobValidationError(f"inputs[{idx}].step_converter_cmd must be a non-empty string list")

    for idx, check in enumerate(spec.get("datum_checks") or []):
        if not isinstance(check, dict):
            raise JobValidationError(f"datum_checks[{idx}] must be a JSON object")
        _validate_non_empty_str(check.get("name"), f"datum_checks[{idx}].name")
        tol = check.get("tolerance_mm", 0.05)
        if not _is_number(tol) or tol < 0.0:
            raise JobValidationError(f"datum_checks[{idx}].tolerance_mm must be >= 0")
        for key in ("expected_min_mm", "expected_max_mm", "expected_size_mm", "expected_center_mm"):
            if key in check and check[key] is not None:
                _validate_vec3(check[key], f"datum_checks[{idx}].{key}")

    for idx, sweep in enumerate(spec.get("usbc_port_sweeps") or []):
        if not isinstance(sweep, dict):
            raise JobValidationError(f"usbc_port_sweeps[{idx}] must be a JSON object")
        _validate_non_empty_str(sweep.get("name"), f"usbc_port_sweeps[{idx}].name")
        _validate_vec3(sweep.get("origin_mm"), f"usbc_port_sweeps[{idx}].origin_mm")
        axis = _validate_vec3(sweep.get("axis"), f"usbc_port_sweeps[{idx}].axis")
        if Vector(axis).length < 1e-6:
            raise JobValidationError(f"usbc_port_sweeps[{idx}].axis must be non-zero")
        for dim_key, default_val in (
            ("width_mm", DEFAULT_USBC_PLUG_WIDTH_MM),
            ("height_mm", DEFAULT_USBC_PLUG_HEIGHT_MM),
            ("length_mm", DEFAULT_USBC_PLUG_LENGTH_MM),
        ):
            dim_val = sweep.get(dim_key, default_val)
            if not _is_number(dim_val) or dim_val <= 0.0:
                raise JobValidationError(f"usbc_port_sweeps[{idx}].{dim_key} must be positive")

    for idx, render in enumerate(spec.get("renders") or []):
        if not isinstance(render, dict):
            raise JobValidationError(f"renders[{idx}] must be a JSON object")
        _validate_non_empty_str(render.get("name"), f"renders[{idx}].name")
        _validate_non_empty_str(render.get("output_path"), f"renders[{idx}].output_path")
        _validate_vec3(render.get("camera_location_mm"), f"renders[{idx}].camera_location_mm")
        _validate_vec3(render.get("camera_target_mm"), f"renders[{idx}].camera_target_mm")
        engine = render.get("engine", "CYCLES")
        if engine not in ALLOWED_RENDER_ENGINES:
            raise JobValidationError(
                f"renders[{idx}].engine must be one of {sorted(ALLOWED_RENDER_ENGINES)}"
            )
        for int_key, default_val in (("width", 640), ("height", 480), ("samples", 32)):
            val = render.get(int_key, default_val)
            if not isinstance(val, int) or isinstance(val, bool) or val <= 0:
                raise JobValidationError(f"renders[{idx}].{int_key} must be a positive integer")

    glb_export = spec.get("glb_export")
    if glb_export is not None:
        if not isinstance(glb_export, dict):
            raise JobValidationError("glb_export must be a JSON object")
        _validate_non_empty_str(glb_export.get("output_path"), "glb_export.output_path")
        if glb_export.get("manifest_path") is not None:
            _validate_non_empty_str(glb_export["manifest_path"], "glb_export.manifest_path")

    for idx, stl_spec in enumerate(spec.get("stl_exports") or []):
        if not isinstance(stl_spec, dict):
            raise JobValidationError(f"stl_exports[{idx}] must be a JSON object")
        _validate_non_empty_str(stl_spec.get("name"), f"stl_exports[{idx}].name")
        _validate_non_empty_str(stl_spec.get("output_path"), f"stl_exports[{idx}].output_path")
        scale = stl_spec.get("global_scale", DEFAULT_STL_EXPORT_SCALE)
        if not _is_number(scale) or scale <= 0.0:
            raise JobValidationError(f"stl_exports[{idx}].global_scale must be positive")

    return spec


def _atomic_write_json(path: Path, payload: dict, private_mode: bool = False) -> None:
    """Write deterministic JSON atomically via temp file + fsync + os.replace."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(payload, indent=2, sort_keys=False) + "\n").encode("utf-8")
    tmp_path = target.parent / f".{target.name}.{secrets.token_hex(8)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    mode = 0o600 if private_mode else 0o644
    fd = os.open(str(tmp_path), flags, mode)
    try:
        if private_mode:
            os.fchmod(fd, 0o600)
        view = memoryview(encoded)
        written = 0
        while written < len(view):
            written += os.write(fd, view[written:])
        os.fsync(fd)
    except BaseException:
        os.close(fd)
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    os.close(fd)
    os.replace(str(tmp_path), str(target))


def _ensure_fallback_material(obj, color_rgb=(0.14, 0.16, 0.20)):
    """Attach a neutral matte PBR material when an imported mesh carries zero material slots."""
    if len(obj.data.materials) > 0:
        return
    mat = bpy.data.materials.new(f"{obj.name}_DefaultMat")
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*color_rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.42
        bsdf.inputs["Metallic"].default_value = 0.20
    obj.data.materials.append(mat)


def _world_bbox_mm(obj) -> dict:
    """Compute world-space axis-aligned bounding box in millimeters for obj."""
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    xs = [pt.x * MM_PER_M for pt in corners]
    ys = [pt.y * MM_PER_M for pt in corners]
    zs = [pt.z * MM_PER_M for pt in corners]
    min_mm = [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)]
    max_mm = [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)]
    size_mm = [
        round(max_mm[0] - min_mm[0], 4),
        round(max_mm[1] - min_mm[1], 4),
        round(max_mm[2] - min_mm[2], 4),
    ]
    center_mm = [
        round(0.5 * (min_mm[0] + max_mm[0]), 4),
        round(0.5 * (min_mm[1] + max_mm[1]), 4),
        round(0.5 * (min_mm[2] + max_mm[2]), 4),
    ]
    return {
        "min_mm": min_mm,
        "max_mm": max_mm,
        "size_mm": size_mm,
        "center_mm": center_mm,
    }


def _extract_world_triangulated_mesh(obj, depsgraph):
    """Return (world_verts, triangles, tri_centroids, bvh_tree) for an evaluated mesh object."""
    eval_obj = obj.evaluated_get(depsgraph)
    eval_mesh = eval_obj.to_mesh()
    try:
        eval_mesh.calc_loop_triangles()
        mat = obj.matrix_world.copy()
        verts = [mat @ v.co for v in eval_mesh.vertices]
        tris = [tuple(lt.vertices) for lt in eval_mesh.loop_triangles]
        centroids = [
            (verts[a] + verts[b] + verts[c]) * (1.0 / 3.0)
            for (a, b, c) in tris
        ]
        bvh = BVHTree.FromPolygons(verts, tris, all_triangles=True)
        return {
            "verts": verts,
            "tris": tris,
            "centroids": centroids,
            "bvh": bvh,
        }
    finally:
        eval_obj.to_mesh_clear()


def _min_bvh_distance_mm(mesh_a: dict, mesh_b: dict) -> float:
    """Compute exact minimum separation distance in millimeters between two non-overlapping BVH meshes."""
    bvh_a = mesh_a["bvh"]
    bvh_b = mesh_b["bvh"]
    best_m = float("inf")

    for pt in mesh_a["verts"]:
        _loc, _norm, _idx, dist = bvh_b.find_nearest(pt)
        if dist is not None and dist < best_m:
            best_m = dist
    for pt in mesh_a["centroids"]:
        _loc, _norm, _idx, dist = bvh_b.find_nearest(pt)
        if dist is not None and dist < best_m:
            best_m = dist
    for pt in mesh_b["verts"]:
        _loc, _norm, _idx, dist = bvh_a.find_nearest(pt)
        if dist is not None and dist < best_m:
            best_m = dist
    for pt in mesh_b["centroids"]:
        _loc, _norm, _idx, dist = bvh_a.find_nearest(pt)
        if dist is not None and dist < best_m:
            best_m = dist

    return round(best_m * MM_PER_M, 4) if math.isfinite(best_m) else 0.0


def _build_synthetic_plug_bvh(sweep_spec: dict) -> tuple[dict, dict]:
    """Construct a triangulated BVHTree box for a USB-C overmold plug sweep."""
    origin_mm = Vector(sweep_spec["origin_mm"])
    axis = Vector(sweep_spec["axis"]).normalized()
    up_hint = Vector(sweep_spec.get("up_axis", [0.0, 0.0, 1.0])).normalized()
    if abs(axis.dot(up_hint)) > 0.999:
        up_hint = Vector((0.0, 1.0, 0.0)) if abs(axis.y) < 0.9 else Vector((1.0, 0.0, 0.0))

    side_u = axis.cross(up_hint).normalized()
    side_v = side_u.cross(axis).normalized()

    half_w = float(sweep_spec.get("width_mm", DEFAULT_USBC_PLUG_WIDTH_MM)) * 0.5 * MM
    half_h = float(sweep_spec.get("height_mm", DEFAULT_USBC_PLUG_HEIGHT_MM)) * 0.5 * MM
    length_m = float(sweep_spec.get("length_mm", DEFAULT_USBC_PLUG_LENGTH_MM)) * MM
    origin_m = origin_mm * MM

    verts = [
        origin_m + side_u * (-half_w) + side_v * (-half_h),
        origin_m + side_u * (+half_w) + side_v * (-half_h),
        origin_m + side_u * (+half_w) + side_v * (+half_h),
        origin_m + side_u * (-half_w) + side_v * (+half_h),
        origin_m + side_u * (-half_w) + side_v * (-half_h) + axis * length_m,
        origin_m + side_u * (+half_w) + side_v * (-half_h) + axis * length_m,
        origin_m + side_u * (+half_w) + side_v * (+half_h) + axis * length_m,
        origin_m + side_u * (-half_w) + side_v * (+half_h) + axis * length_m,
    ]
    tris = [
        (0, 3, 2), (0, 2, 1),
        (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4),
        (1, 2, 6), (1, 6, 5),
        (2, 3, 7), (2, 7, 6),
        (3, 0, 4), (3, 4, 7),
    ]
    centroids = [(verts[a] + verts[b] + verts[c]) * (1.0 / 3.0) for (a, b, c) in tris]
    bvh = BVHTree.FromPolygons(verts, tris, all_triangles=True)

    xs = [pt.x * MM_PER_M for pt in verts]
    ys = [pt.y * MM_PER_M for pt in verts]
    zs = [pt.z * MM_PER_M for pt in verts]
    bbox_mm = {
        "min_mm": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
        "max_mm": [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
        "size_mm": [
            round(max(xs) - min(xs), 4),
            round(max(ys) - min(ys), 4),
            round(max(zs) - min(zs), 4),
        ],
        "center_mm": [
            round(0.5 * (min(xs) + max(xs)), 4),
            round(0.5 * (min(ys) + max(ys)), 4),
            round(0.5 * (min(zs) + max(zs)), 4),
        ],
    }
    return {"verts": verts, "tris": tris, "centroids": centroids, "bvh": bvh}, bbox_mm


def _run_datum_checks(imported_by_name: dict, checks: list[dict]) -> list[dict]:
    """Evaluate configured dimensional datum checks against imported part bounding boxes."""
    results = []
    for check in checks:
        name = check["name"]
        if name not in imported_by_name:
            results.append(
                {
                    "name": name,
                    "passed": False,
                    "max_drift_mm": None,
                    "error": f"Part {name!r} was not imported",
                }
            )
            continue
        bbox = imported_by_name[name]["bbox_mm"]
        tol = float(check.get("tolerance_mm", 0.05))
        drifts = []
        for field_key, bbox_key in (
            ("expected_min_mm", "min_mm"),
            ("expected_max_mm", "max_mm"),
            ("expected_size_mm", "size_mm"),
            ("expected_center_mm", "center_mm"),
        ):
            expected = check.get(field_key)
            if expected is not None:
                actual = bbox[bbox_key]
                drifts.extend(abs(actual[i] - float(expected[i])) for i in range(3))
        max_drift = round(max(drifts), 4) if drifts else 0.0
        results.append(
            {
                "name": name,
                "passed": max_drift <= tol + 1e-6,
                "tolerance_mm": tol,
                "max_drift_mm": max_drift,
                "actual_bbox_mm": bbox,
            }
        )
    return results


def _run_collision_matrix(bvh_map: dict, matrix_cfg: dict) -> dict:
    """Compute all-pairs triangulated BVHTree overlap and exact minimum clearances."""
    allowlist = {
        frozenset((str(pair[0]), str(pair[1])))
        for pair in (matrix_cfg.get("intentional_touch_allowlist") or [])
        if isinstance(pair, list) and len(pair) == 2
    }
    names = sorted(bvh_map.keys())
    pairs = []
    collision_count = 0
    allowed_touch_count = 0

    for idx_a in range(len(names)):
        name_a = names[idx_a]
        mesh_a = bvh_map[name_a]
        for idx_b in range(idx_a + 1, len(names)):
            name_b = names[idx_b]
            mesh_b = bvh_map[name_b]
            overlap_pairs = mesh_a["bvh"].overlap(mesh_b["bvh"])
            overlap_count = len(overlap_pairs)
            is_allowlisted = frozenset((name_a, name_b)) in allowlist
            if overlap_count > 0:
                min_clearance_mm = 0.0
                if is_allowlisted:
                    colliding = False
                    allowed_touch = True
                    allowed_touch_count += 1
                else:
                    colliding = True
                    allowed_touch = False
                    collision_count += 1
            else:
                colliding = False
                allowed_touch = False
                min_clearance_mm = _min_bvh_distance_mm(mesh_a, mesh_b)

            pairs.append(
                {
                    "part_a": name_a,
                    "part_b": name_b,
                    "colliding": colliding,
                    "allowed_touch": allowed_touch,
                    "overlap_triangle_pairs": overlap_count,
                    "min_clearance_mm": min_clearance_mm,
                }
            )

    return {
        "passed": collision_count == 0,
        "total_pairs": len(pairs),
        "collision_count": collision_count,
        "allowed_touch_count": allowed_touch_count,
        "pairs": pairs,
    }


def _run_usbc_sweeps(bvh_map: dict, sweeps: list[dict]) -> list[dict]:
    """Run synthetic 12.5 x 7.0 x 18.0 mm USB-C plug clearance sweeps against scene meshes."""
    results = []
    for sweep in sweeps:
        plug_mesh, plug_bbox = _build_synthetic_plug_bvh(sweep)
        ignored = set(sweep.get("ignore_parts") or [])
        obstructed_by = []
        min_clearance_mm = float("inf")

        for part_name in sorted(bvh_map.keys()):
            if part_name in ignored:
                continue
            part_mesh = bvh_map[part_name]
            if plug_mesh["bvh"].overlap(part_mesh["bvh"]):
                obstructed_by.append(part_name)
                min_clearance_mm = 0.0
            elif min_clearance_mm > 0.0:
                dist = _min_bvh_distance_mm(plug_mesh, part_mesh)
                if dist < min_clearance_mm:
                    min_clearance_mm = dist

        results.append(
            {
                "name": sweep["name"],
                "passed": len(obstructed_by) == 0,
                "obstructed_by": obstructed_by,
                "min_clearance_mm": (
                    round(min_clearance_mm, 4) if math.isfinite(min_clearance_mm) else None
                ),
                "plug_bbox_mm": plug_bbox,
            }
        )
    return results


def _audit_single_mesh(
    name: str,
    obj,
    depsgraph,
    fdm_min_wall_mm: float,
    cnc_min_wall_mm: float,
    overhang_angle_deg: float,
    bed_contact_tol_mm: float,
) -> dict:
    """Audit one mesh for bmesh manifoldness, signed volume, wall thickness, and overhangs."""
    eval_obj = obj.evaluated_get(depsgraph)
    eval_mesh = eval_obj.to_mesh()
    bm = bmesh.new()
    try:
        bm.from_mesh(eval_mesh)
        bmesh.ops.transform(bm, matrix=obj.matrix_world, verts=bm.verts)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        bm.normal_update()

        non_manifold_edges = sum(1 for e in bm.edges if not e.is_manifold)
        boundary_edges = sum(1 for e in bm.edges if e.is_boundary)
        non_manifold_verts = sum(1 for v in bm.verts if not v.is_manifold)
        non_contiguous_edges = sum(1 for e in bm.edges if not e.is_contiguous)
        signed_volume_mm3 = bm.calc_volume(signed=True) * (MM_PER_M**3)
        is_watertight = (
            len(bm.faces) > 0
            and non_manifold_edges == 0
            and non_manifold_verts == 0
            and non_contiguous_edges == 0
            and signed_volume_mm3 > 0.0
        )

        # Downward overhang area (> overhang_angle_deg from vertical, strictly above build plate).
        min_z_m = min((v.co.z for v in bm.verts), default=0.0)
        bed_z_cutoff_m = min_z_m + bed_contact_tol_mm * MM
        overhang_normal_z_max = -math.sin(math.radians(overhang_angle_deg)) - 1e-6
        overhang_area_m2 = 0.0
        for face in bm.faces:
            if face.normal.z < overhang_normal_z_max:
                centroid = face.calc_center_median()
                if centroid.z > bed_z_cutoff_m:
                    overhang_area_m2 += face.calc_area()
        overhang_area_mm2 = overhang_area_m2 * (MM_PER_M**2)

        # Triangulate and run inward-normal BVHTree raycasts for local wall thickness.
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        bm.normal_update()

        verts = [v.co.copy() for v in bm.verts]
        tris = [tuple(v.index for v in f.verts) for f in bm.faces if len(f.verts) == 3]
        bvh = BVHTree.FromPolygons(verts, tris, all_triangles=True)

        min_wall_mm: float | None = None
        for tri_idx, (ia, ib, ic) in enumerate(tris):
            va, vb, vc = verts[ia], verts[ib], verts[ic]
            edge1 = vb - va
            edge2 = vc - va
            cross = edge1.cross(edge2)
            if cross.length < 1e-12:
                continue
            normal = cross.normalized()
            centroid = (va + vb + vc) * (1.0 / 3.0)
            ray_origin = centroid - normal * WALL_RAY_OFFSET_M
            ray_dir = -normal
            hit_loc, hit_normal, hit_idx, hit_dist = bvh.ray_cast(ray_origin, ray_dir)
            if hit_loc is None or hit_idx == tri_idx or hit_normal is None:
                continue
            if hit_normal.dot(normal) > OPPOSING_NORMAL_DOT_MAX:
                continue
            thickness_mm = (hit_dist + WALL_RAY_OFFSET_M) * MM_PER_M
            if thickness_mm <= 1e-3:
                continue
            if min_wall_mm is None or thickness_mm < min_wall_mm:
                min_wall_mm = thickness_mm

        passes_fdm = min_wall_mm is not None and min_wall_mm >= fdm_min_wall_mm - 1e-4
        passes_cnc = min_wall_mm is not None and min_wall_mm >= cnc_min_wall_mm - 1e-4
        return {
            "name": name,
            "is_watertight": is_watertight,
            "non_manifold_edges": non_manifold_edges,
            "boundary_edges": boundary_edges,
            "non_manifold_verts": non_manifold_verts,
            "non_contiguous_edges": non_contiguous_edges,
            "signed_volume_mm3": round(signed_volume_mm3, 4),
            "min_wall_thickness_mm": round(min_wall_mm, 4) if min_wall_mm is not None else None,
            "fdm_min_wall_mm": fdm_min_wall_mm,
            "cnc_min_wall_mm": cnc_min_wall_mm,
            "passes_fdm_wall_thickness": passes_fdm,
            "passes_cnc_wall_thickness": passes_cnc,
            "overhang_angle_deg": overhang_angle_deg,
            "overhang_area_mm2": round(overhang_area_mm2, 4),
        }
    finally:
        bm.free()
        eval_obj.to_mesh_clear()


def _configure_render_engine(scene, engine: str, samples: int, width: int, height: int, use_denoising: bool, exposure: float):
    """Configure Cycles Metal+OIDN (with CPU fallback) or BLENDER_EEVEE on scene."""
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = exposure

    if engine == "BLENDER_EEVEE":
        scene.render.engine = "BLENDER_EEVEE"
        return "BLENDER_EEVEE", "GPU", "NONE"

    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = use_denoising
    denoiser_used = "NONE"
    if use_denoising and hasattr(scene.cycles, "denoiser"):
        try:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
            denoiser_used = "OPENIMAGEDENOISE"
        except TypeError:
            denoiser_used = str(getattr(scene.cycles, "denoiser", "DEFAULT"))

    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3

    metal_ok = False
    cycles_addon = bpy.context.preferences.addons.get("cycles")
    if cycles_addon is not None:
        prefs = cycles_addon.preferences
        try:
            prefs.compute_device_type = "METAL"
            prefs.get_devices()
            for dev in prefs.devices:
                if dev.type == "METAL":
                    dev.use = True
                    metal_ok = True
                else:
                    dev.use = False
        except (TypeError, RuntimeError):
            metal_ok = False

    compute_device = "GPU" if metal_ok else "CPU"
    scene.cycles.device = compute_device
    return "CYCLES", compute_device, denoiser_used


def _setup_qc_studio(scene, target_mm: tuple[float, float, float]):
    """Create a neutral studio world and 3-point area light rig inside STUDIO_COLLECTION_NAME."""
    coll = bpy.data.collections.get(STUDIO_COLLECTION_NAME)
    if coll is None:
        coll = bpy.data.collections.new(STUDIO_COLLECTION_NAME)
        scene.collection.children.link(coll)
    for obj in list(coll.objects):
        data = obj.data
        obj_type = obj.type
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            if obj_type == "LIGHT":
                bpy.data.lights.remove(data)
            elif obj_type == "CAMERA":
                bpy.data.cameras.remove(data)

    world = bpy.data.worlds.get("Headless_QC_World") or bpy.data.worlds.new("Headless_QC_World")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.04, 0.045, 0.055, 1.0)
    bg.inputs["Strength"].default_value = 0.65
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    target_vec = Vector(target_mm) * MM
    lights_cfg = (
        ("QC_Key_Light", (-220.0, -180.0, 240.0), 12.0, 260.0),
        ("QC_Fill_Light", (240.0, -140.0, 140.0), 6.0, 280.0),
        ("QC_Rim_Light", (0.0, 260.0, 180.0), 8.0, 240.0),
    )
    for light_name, offset_mm, energy, size_mm in lights_cfg:
        light_data = bpy.data.lights.new(light_name, type="AREA")
        light_data.energy = energy
        light_data.size = size_mm * MM
        light_obj = bpy.data.objects.new(light_name, light_data)
        coll.objects.link(light_obj)
        light_obj.location = target_vec + Vector(offset_mm) * MM
        direction = target_vec - light_obj.location
        light_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return coll


def _run_renders(renders: list[dict]) -> list[dict]:
    """Render all configured macro QC PNG plates in the active Blender scene."""
    if not renders:
        return []
    scene = bpy.context.scene
    results = []
    for spec in renders:
        target_mm = tuple(float(c) for c in spec["camera_target_mm"])
        loc_mm = tuple(float(c) for c in spec["camera_location_mm"])
        studio_coll = _setup_qc_studio(scene, target_mm)

        cam_data = bpy.data.cameras.new(f"QC_Cam_{spec['name']}")
        cam_data.lens = float(spec.get("lens_mm", 50.0))
        cam_data.clip_start = 0.001
        cam_data.clip_end = 100.0
        cam_obj = bpy.data.objects.new(f"QC_Cam_{spec['name']}", cam_data)
        studio_coll.objects.link(cam_obj)
        cam_obj.location = Vector(loc_mm) * MM
        direction = (Vector(target_mm) * MM) - cam_obj.location
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.camera = cam_obj

        engine_used, compute_device, denoiser_used = _configure_render_engine(
            scene=scene,
            engine=spec.get("engine", "CYCLES"),
            samples=int(spec.get("samples", 32)),
            width=int(spec.get("width", 640)),
            height=int(spec.get("height", 480)),
            use_denoising=bool(spec.get("use_denoising", True)),
            exposure=float(spec.get("exposure", 0.0)),
        )

        out_path = Path(spec["output_path"])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_png = out_path.parent / f".{out_path.stem}.{secrets.token_hex(6)}.png"
        scene.render.filepath = str(tmp_png)
        try:
            bpy.ops.render.render(write_still=True)
            if not tmp_png.is_file():
                raise RuntimeError(f"Blender render produced no PNG output at {tmp_png}")
            header = tmp_png.read_bytes()[:8]
            if header != PNG_MAGIC_HEADER:
                raise RuntimeError(f"Render output {tmp_png} is not a valid PNG")
            os.replace(str(tmp_png), str(out_path))
        except BaseException:
            tmp_png.unlink(missing_ok=True)
            raise

        results.append(
            {
                "name": spec["name"],
                "output_path": str(out_path),
                "width": int(spec.get("width", 640)),
                "height": int(spec.get("height", 480)),
                "samples": int(spec.get("samples", 32)),
                "engine_used": engine_used,
                "compute_device_used": compute_device,
                "denoiser_used": denoiser_used,
                "file_size_bytes": out_path.stat().st_size,
            }
        )
    return results


def _select_parts(objects_by_name: dict, requested_parts) -> list:
    """Select requested mesh objects (or all imported parts) for export."""
    target_names = list(requested_parts) if requested_parts else sorted(objects_by_name.keys())
    bpy.ops.object.select_all(action="DESELECT")
    selected = []
    for name in target_names:
        if name not in objects_by_name:
            raise JobValidationError(f"Export references unknown imported part: {name!r}")
        obj = objects_by_name[name]
        obj.select_set(True)
        selected.append(obj)
    if selected:
        bpy.context.view_layer.objects.active = selected[0]
    return selected


def _run_glb_export(objects_by_name: dict, imported_by_name: dict, glb_cfg: dict) -> dict:
    """Export OwO Studio binary .glb (Y-up, modifiers applied, materials exported) and optional manifest."""
    selected = _select_parts(objects_by_name, glb_cfg.get("parts"))
    out_path = Path(glb_cfg["output_path"])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_glb = out_path.parent / f".{out_path.stem}.{secrets.token_hex(6)}.glb"
    try:
        res = bpy.ops.export_scene.gltf(
            filepath=str(tmp_glb),
            export_format="GLB",
            use_selection=True,
            export_yup=True,
            export_apply=True,
            export_materials="EXPORT",
        )
        if res != {"FINISHED"} or not tmp_glb.is_file():
            raise RuntimeError(f"GLB export failed for {out_path}: {res}")
        os.replace(str(tmp_glb), str(out_path))
    except BaseException:
        tmp_glb.unlink(missing_ok=True)
        raise

    manifest_path_str = glb_cfg.get("manifest_path")
    if manifest_path_str:
        manifest_payload = {
            "schema_version": SCHEMA_VERSION,
            "assembly": glb_cfg.get("assembly_name", "OwO Hardware Assembly"),
            "component_count": len(selected),
            "components": [
                {
                    "object_name": obj.name,
                    **imported_by_name[obj.name],
                }
                for obj in selected
            ],
        }
        _atomic_write_json(Path(manifest_path_str), manifest_payload, private_mode=False)

    return {
        "output_path": str(out_path),
        "manifest_path": manifest_path_str,
        "component_count": len(selected),
        "file_size_bytes": out_path.stat().st_size,
    }


def _run_stl_exports(objects_by_name: dict, stl_specs: list[dict]) -> list[dict]:
    """Export mm-scaled STL handoff meshes via wm.stl_export(global_scale=1000.0)."""
    results = []
    for spec in stl_specs:
        selected = _select_parts(objects_by_name, spec.get("parts"))
        out_path = Path(spec["output_path"])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        scale = float(spec.get("global_scale", DEFAULT_STL_EXPORT_SCALE))
        ascii_fmt = bool(spec.get("ascii_format", False))
        tmp_stl = out_path.parent / f".{out_path.stem}.{secrets.token_hex(6)}.stl"
        try:
            res = bpy.ops.wm.stl_export(
                filepath=str(tmp_stl),
                export_selected_objects=True,
                global_scale=scale,
                forward_axis=CANONICAL_FORWARD_AXIS,
                up_axis=CANONICAL_UP_AXIS,
                apply_modifiers=True,
                ascii_format=ascii_fmt,
            )
            if res != {"FINISHED"} or not tmp_stl.is_file():
                raise RuntimeError(f"STL export failed for {out_path}: {res}")
            os.replace(str(tmp_stl), str(out_path))
        except BaseException:
            tmp_stl.unlink(missing_ok=True)
            raise

        results.append(
            {
                "name": spec["name"],
                "output_path": str(out_path),
                "parts": [obj.name for obj in selected],
                "global_scale": scale,
                "file_size_bytes": out_path.stat().st_size,
            }
        )
    return results


def run_job(spec: dict) -> dict:
    """Execute a validated headless Blender verification/render/export job and write its report."""
    validate_job_spec(spec)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    cad_coll = bpy.data.collections.new("Imported_CAD_Assembly")
    bpy.context.scene.collection.children.link(cad_coll)

    objects_by_name: dict = {}
    imported_by_name: dict = {}
    imported_parts: list[dict] = []

    for item in spec["inputs"]:
        name = item["name"]
        obj = import_mesh_file(
            item["path"],
            component_name=name,
            source_unit_scale=float(item.get("unit_scale", MM)),
            forward_axis=item.get("forward_axis", CANONICAL_FORWARD_AXIS),
            up_axis=item.get("up_axis", CANONICAL_UP_AXIS),
            step_converter_cmd=item.get("step_converter_cmd"),
            target_collection=cad_coll,
        )
        if obj is None:
            raise RuntimeError(f"Imported CAD file {item['path']} produced zero mesh objects")

        if item.get("location_mm") is not None:
            loc = item["location_mm"]
            obj.location = (float(loc[0]) * MM, float(loc[1]) * MM, float(loc[2]) * MM)
        if item.get("rotation_deg") is not None:
            rot = item["rotation_deg"]
            obj.rotation_euler = Euler(
                (math.radians(float(rot[0])), math.radians(float(rot[1])), math.radians(float(rot[2]))),
                "XYZ",
            )
        if not item.get("preserve_materials", True):
            obj.data.materials.clear()
        fallback_rgb = tuple(float(c) for c in item.get("fallback_color_rgb", [0.14, 0.16, 0.20]))
        _ensure_fallback_material(obj, fallback_rgb)
        objects_by_name[name] = obj

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    bvh_map: dict = {}

    for item in spec["inputs"]:
        name = item["name"]
        obj = objects_by_name[name]
        bvh_entry = _extract_world_triangulated_mesh(obj, depsgraph)
        bvh_map[name] = bvh_entry
        bbox_mm = _world_bbox_mm(obj)
        part_meta = {
            "name": name,
            "role": item.get("role", "part"),
            "source_file": str(item["path"]),
            "vertex_count": len(bvh_entry["verts"]),
            "polygon_count": len(obj.data.polygons),
            "triangle_count": len(bvh_entry["tris"]),
            "materials": [mat.name for mat in obj.data.materials if mat is not None],
            "bbox_mm": bbox_mm,
        }
        imported_by_name[name] = part_meta
        imported_parts.append(part_meta)

    datum_checks = _run_datum_checks(imported_by_name, spec.get("datum_checks") or [])

    collision_cfg = spec.get("collision_matrix")
    collision_matrix = None
    if isinstance(collision_cfg, dict) and collision_cfg.get("enabled", False):
        collision_matrix = _run_collision_matrix(bvh_map, collision_cfg)

    usbc_sweeps = _run_usbc_sweeps(bvh_map, spec.get("usbc_port_sweeps") or [])

    mesh_audits = []
    audit_cfg = spec.get("mesh_audits")
    if isinstance(audit_cfg, dict) and audit_cfg.get("enabled", False):
        target_parts = audit_cfg.get("parts") or sorted(objects_by_name.keys())
        fdm_min = float(audit_cfg.get("fdm_min_wall_mm", DEFAULT_FDM_MIN_WALL_MM))
        cnc_min = float(audit_cfg.get("cnc_min_wall_mm", DEFAULT_CNC_MIN_WALL_MM))
        overhang_deg = float(audit_cfg.get("overhang_angle_deg", DEFAULT_OVERHANG_ANGLE_DEG))
        bed_tol_mm = float(audit_cfg.get("bed_contact_tolerance_mm", DEFAULT_BED_CONTACT_TOLERANCE_MM))
        for part_name in target_parts:
            if part_name not in objects_by_name:
                raise JobValidationError(f"mesh_audits references unknown part: {part_name!r}")
            mesh_audits.append(
                _audit_single_mesh(
                    name=part_name,
                    obj=objects_by_name[part_name],
                    depsgraph=depsgraph,
                    fdm_min_wall_mm=fdm_min,
                    cnc_min_wall_mm=cnc_min,
                    overhang_angle_deg=overhang_deg,
                    bed_contact_tol_mm=bed_tol_mm,
                )
            )

    renders = _run_renders(spec.get("renders") or [])

    glb_export = None
    if spec.get("glb_export") is not None:
        glb_export = _run_glb_export(objects_by_name, imported_by_name, spec["glb_export"])

    stl_exports = _run_stl_exports(objects_by_name, spec.get("stl_exports") or [])

    require_watertight = bool(
        isinstance(audit_cfg, dict) and audit_cfg.get("require_watertight", True)
    )
    passed = (
        all(check["passed"] for check in datum_checks)
        and (collision_matrix is None or collision_matrix["passed"])
        and all(sweep["passed"] for sweep in usbc_sweeps)
        and (not require_watertight or all(audit["is_watertight"] for audit in mesh_audits))
    )

    report = {
        "schema_version": SCHEMA_VERSION,
        "blender_version": list(bpy.app.version),
        "blender_version_string": bpy.app.version_string,
        "passed": passed,
        "imported_parts": imported_parts,
        "datum_checks": datum_checks,
        "collision_matrix": collision_matrix,
        "usbc_sweeps": usbc_sweeps,
        "mesh_audits": mesh_audits,
        "renders": renders,
        "glb_export": glb_export,
        "stl_exports": stl_exports,
    }
    _atomic_write_json(Path(spec["report_path"]), report, private_mode=True)
    return report


def run_job_from_file(job_path: Path | str) -> dict:
    """Load, validate, and execute a JSON job manifest from disk."""
    path = Path(job_path)
    if not path.is_file():
        raise JobValidationError(f"Job manifest file not found: {path}")
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise JobValidationError(f"Failed to parse JSON job manifest {path}: {exc}") from exc
    return run_job(spec)


def _extract_cli_job_path(argv: list[str]) -> Path:
    """Extract the single job manifest path passed after `--` on Blender's CLI."""
    if "--" not in argv:
        raise JobValidationError("Missing `-- <job.json>` argument after Blender flags")
    tail = argv[argv.index("--") + 1 :]
    if len(tail) != 1:
        raise JobValidationError(f"Expected exactly 1 job manifest path after `--`, got {len(tail)}")
    return Path(tail[0])


def main() -> int:
    """CLI entrypoint for headless Blender execution (`-- <job.json>`)."""
    try:
        job_path = _extract_cli_job_path(sys.argv)
        run_job_from_file(job_path)
        return 0
    except Exception as exc:
        print(f"[headless_runner] ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
