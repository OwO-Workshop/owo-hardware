"""Fusion 360 -> Blender (.obj / .stl / .glb / .step) CAD verification import bridge.

Implements the read-only override hook specified in:
    docs/mfg-prep/08-blender-cad-verification-bridge.md

When Fusion 360 exports exist under `hardware/mcad/exports/` (or a custom directory),
any file named `<ComponentName>.glb`, `<ComponentName>.obj`, or `<ComponentName>.stl`
(or `<ComponentName>.step` converted to `.glb` via an optional external converter)
replaces the procedural mesh of `<ComponentName>` in-place while preserving:
  - exact verbose plain-English object name
  - collection hierarchy & parent transform
  - calibrated Cycles Metal PBR material bindings
"""

import shutil
import subprocess
from pathlib import Path

import bpy
from mathutils import Matrix

from pad_datums import finalize_cad_shading

DEFAULT_EXPORTS_DIR = Path(__file__).resolve().parents[2] / "mcad" / "exports"
SUPPORTED_EXTENSIONS = (".glb", ".gltf", ".obj", ".stl")


def _import_mesh_objects(filepath):
    """Import a single CAD mesh file into Blender and return newly created mesh objects."""
    before = set(bpy.data.objects)
    ext = filepath.suffix.lower()

    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(filepath))
    elif ext == ".obj":
        if hasattr(bpy.ops.wm, "obj_import"):
            bpy.ops.wm.obj_import(
                filepath=str(filepath),
                forward_axis="Y",
                up_axis="Z",
            )
        else:
            raise RuntimeError("Blender native wm.obj_import operator unavailable")
    elif ext == ".stl":
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(filepath))
        else:
            raise RuntimeError("Blender native wm.stl_import operator unavailable")
    else:
        raise ValueError(f"Unsupported Fusion CAD import format: {ext}")

    created = [o for o in bpy.data.objects if o not in before]
    return created


def _convert_step_to_glb_if_available(step_path, scratch_dir):
    """Convert a .step file to .glb via `uv run --with cascadio --with trimesh` when available."""
    uv_bin = shutil.which("uv")
    if not uv_bin:
        return None
    scratch_dir.mkdir(parents=True, exist_ok=True)
    glb_out = scratch_dir / f"{step_path.stem}.glb"
    inline_script = (
        "import sys, trimesh; "
        "scene = trimesh.load(sys.argv[1], file_type='step', force='scene', tol_linear=0.01, tol_angular=0.1); "
        "scene.apply_scale(0.001); "
        "scene.export(sys.argv[2])"
    )
    proc = subprocess.run(
        [uv_bin, "run", "--with", "cascadio", "--with", "trimesh", "python", "-c", inline_script, str(step_path), str(glb_out)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not glb_out.exists():
        raise RuntimeError(
            f"STEP -> GLB conversion failed for {step_path.name}: {proc.stderr.strip()}"
        )
    return glb_out


def _find_override_file(component_name, exports_dir, scratch_dir):
    """Locate the highest-priority Fusion export matching `component_name`."""
    for ext in SUPPORTED_EXTENSIONS:
        candidate = exports_dir / f"{component_name}{ext}"
        if candidate.is_file():
            return candidate
    step_candidate = exports_dir / f"{component_name}.step"
    if step_candidate.is_file():
        return _convert_step_to_glb_if_available(step_candidate, scratch_dir)
    return None


def replace_object_mesh_from_file(target_obj, filepath, source_unit_scale=0.001):
    """Swap `target_obj.data` in-place with mesh geometry imported from `filepath`.

    Preserves `target_obj.name`, collections, world transform, and existing material slots.
    """
    existing_materials = list(target_obj.data.materials)
    created = _import_mesh_objects(filepath)
    imported_meshes = [o for o in created if o.type == "MESH"]
    if not imported_meshes:
        for obj in created:
            bpy.data.objects.remove(obj, do_unlink=True)
        raise RuntimeError(f"Fusion export {filepath} contained zero mesh bodies")

    # Use first mesh body (or join if multi-body export)
    primary = imported_meshes[0]
    if len(imported_meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for m_obj in imported_meshes:
            m_obj.select_set(True)
        bpy.context.view_layer.objects.active = primary
        bpy.ops.object.join()

    new_mesh = primary.data.copy()
    new_mesh.name = f"{target_obj.name}_FusionMesh"

    # Bake imported local transform + optional mm -> m unit scale directly into mesh vertices
    scale_needed = source_unit_scale if filepath.suffix.lower() in (".obj", ".stl") else 1.0
    bake_mat = Matrix.Scale(scale_needed, 4) @ primary.matrix_world
    if bake_mat != Matrix.Identity(4):
        new_mesh.transform(bake_mat)

    # Preserve calibrated PBR material binding from the procedural component
    new_mesh.materials.clear()
    for mat in existing_materials:
        new_mesh.materials.append(mat)

    old_mesh = target_obj.data
    target_obj.data = new_mesh
    finalize_cad_shading(target_obj, 26.0)
    target_obj["geometry_source"] = "fusion_override"
    target_obj["fusion_override_file"] = str(filepath)

    # Clean up all temporary imported objects/meshes
    for obj in created:
        if obj.name in bpy.data.objects:
            mesh_data = obj.data if obj.type == "MESH" else None
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh_data is not None and mesh_data.users == 0:
                bpy.data.meshes.remove(mesh_data)
    if old_mesh is not None and old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)


def apply_fusion_overrides(
    component_registry,
    exports_dir=None,
    source_unit_scale=0.001,
    scratch_dir=None,
):
    """Scan `exports_dir` and apply any matching Fusion CAD mesh overrides in-place.

    Returns a list of component names whose procedural mesh was replaced.
    """
    target_dir = Path(exports_dir) if exports_dir is not None else DEFAULT_EXPORTS_DIR
    if not target_dir.is_dir():
        return []

    tmp_dir = (
        Path(scratch_dir)
        if scratch_dir is not None
        else Path("/Volumes/Tabletop/.tmp/owo-terminal/33-blender-pad-docked/step_cache")
    )
    replaced = []
    for comp_name, comp_obj in component_registry.items():
        if comp_obj.type != "MESH":
            continue
        override_path = _find_override_file(comp_name, target_dir, tmp_dir)
        if override_path is None:
            continue
        replace_object_mesh_from_file(comp_obj, override_path, source_unit_scale=source_unit_scale)
        replaced.append(comp_name)
    return replaced
