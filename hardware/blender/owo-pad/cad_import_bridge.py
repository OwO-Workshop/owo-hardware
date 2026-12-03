"""CAD (`build123d` / KiCad 10) -> Blender (.obj / .stl / .glb / .step) verification import bridge.

Implements the read-only override hook specified in:
    docs/mfg-prep/08-blender-cad-verification-bridge.md (ADR-0014)

When build123d or KiCad 10 exports exist under `hardware/mcad/exports/` (or a custom directory),
any file named `<ComponentName>.glb`, `<ComponentName>.obj`, `<ComponentName>.stl`,
or `<ComponentName>.step` (plus `PAD_*`/`TERM_*` aliases from mfg-prep/08 §3.1)
replaces the procedural mesh of `<ComponentName>` in-place while preserving:
  - exact verbose plain-English object name
  - collection hierarchy & transform (local-origin or world-space mode)
  - calibrated Cycles Metal PBR material bindings
"""

import shutil
import subprocess
from pathlib import Path

import bpy
from mathutils import Matrix

from pad_datums import finalize_cad_shading, get_owo_temp_dir

DEFAULT_EXPORTS_DIR = Path(__file__).resolve().parents[2] / "mcad" / "exports"
SUPPORTED_EXTENSIONS = (".glb", ".gltf", ".obj", ".stl")
STEP_CONVERSION_TIMEOUT_SECONDS = 120

# Optional CAD naming aliases from docs/mfg-prep/08-blender-cad-verification-bridge.md §3.1
CAD_COMPONENT_ALIASES = {
    "OwO_Pad_Aluminum_Top_Shell": ("PAD_Shell_6061",),
    "OwO_Pad_Weighted_Base_Brass": ("PAD_BrassBase_C360",),
    "OwO_Pad_Diffuser_Rim_Polycarbonate": ("PAD_Diffuser_PC",),
    "OwO_Pad_Silicone_Desk_Foot": ("PAD_Foot_Silicone",),
    "OwO_Pad_Main_PCB_FR4_ENIG": ("PAD_PCB_Main",),
    "OwO_Pad_FR4_Switch_Plate": ("PAD_Plate_FR4",),
    "OwO_Pad_Poron_Plate_Foam": ("PAD_Foam_Poron",),
    "Mill_Max_399_Flat_Pogo_Target_Header": ("PAD_Target_399",),
    "OwO_Terminal_V3_Aluminum_Top_Shell": ("TERM_Shell_6061",),
    "OwO_Terminal_V3_Weighted_Base_Brass": ("TERM_BrassBase_C360",),
    "OwO_Terminal_V3_Diffuser_Rim_Polycarbonate": ("TERM_Diffuser_PC",),
    "OwO_Terminal_V3_Silicone_Desk_Foot": ("TERM_Foot_Silicone",),
    "OwO_Terminal_V3_Main_PCB_FR4_ENIG": ("TERM_PCB_Main",),
}


def _import_mesh_objects(filepath):
    """Import a single CAD mesh file into Blender and return newly created objects."""
    before = set(bpy.data.objects)
    ext = filepath.suffix.lower()

    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(filepath))
    elif ext == ".obj":
        if hasattr(bpy.ops.wm, "obj_import"):
            bpy.ops.wm.obj_import(filepath=str(filepath), forward_axis="Y", up_axis="Z")
        else:
            raise RuntimeError("Blender native wm.obj_import operator unavailable")
    elif ext == ".stl":
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=str(filepath))
        else:
            raise RuntimeError("Blender native wm.stl_import operator unavailable")
    else:
        raise ValueError(f"Unsupported CAD import format: {ext}")

    return [o for o in bpy.data.objects if o not in before]


def _convert_step_to_glb(step_path, scratch_dir):
    """Convert a .step file to .glb via `uv run --with cascadio --with trimesh`."""
    uv_bin = shutil.which("uv")
    if not uv_bin:
        raise RuntimeError(
            f"Cannot import STEP override '{step_path.name}': 'uv' not found on PATH for cascadio STEP->GLB conversion"
        )
    scratch_dir.mkdir(parents=True, exist_ok=True)
    glb_out = scratch_dir / f"{step_path.stem}.glb"
    inline_script = (
        "import sys, trimesh; "
        "scene = trimesh.load(sys.argv[1], file_type='step', force='scene', tol_linear=0.01, tol_angular=0.1); "
        "scene.apply_scale(0.001); "
        "scene.export(sys.argv[2])"
    )
    try:
        proc = subprocess.run(
            [uv_bin, "run", "--with", "cascadio", "--with", "trimesh", "python", "-c", inline_script, str(step_path), str(glb_out)],
            capture_output=True,
            text=True,
            check=False,
            timeout=STEP_CONVERSION_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"STEP -> GLB conversion failed for {step_path.name}: {exc}") from exc
    if proc.returncode != 0 or not glb_out.exists():
        raise RuntimeError(f"STEP -> GLB conversion failed for {step_path.name}: {proc.stderr.strip()}")
    return glb_out


def _find_override_file(component_name, exports_dir, scratch_dir):
    """Locate the highest-priority CAD export matching `component_name` or its §3.1 alias."""
    stems = (component_name,) + CAD_COMPONENT_ALIASES.get(component_name, ())
    for stem in stems:
        for ext in SUPPORTED_EXTENSIONS:
            candidate = exports_dir / f"{stem}{ext}"
            if candidate.is_file():
                return candidate
    for stem in stems:
        step_candidate = exports_dir / f"{stem}.step"
        if step_candidate.is_file():
            return _convert_step_to_glb(step_candidate, scratch_dir)
    return None


def replace_object_mesh_from_file(
    target_obj,
    filepath,
    source_unit_scale=0.001,
    world_space_export=False,
):
    """Swap `target_obj.data` in-place with mesh geometry imported from `filepath`.

    Args:
        target_obj: Existing Blender MESH object to update.
        filepath: Path to `.glb`, `.gltf`, `.obj`, or `.stl` file.
        source_unit_scale: Scale applied to unitless `.obj`/`.stl` files (default `0.001` for mm -> m).
        world_space_export: Set True if the CAD export vertices are already in world-assembly
            coordinates (zeros `target_obj.location` / `rotation_euler` to avoid double-transform).
    """
    existing_materials = list(target_obj.data.materials)
    created = _import_mesh_objects(filepath)
    created_names = [o.name for o in created]
    imported_meshes = [o for o in created if o.type == "MESH"]
    pre_join_meshes = [o.data for o in imported_meshes[1:]]

    try:
        if not imported_meshes:
            raise RuntimeError(f"CAD export {filepath} contained zero mesh bodies")

        primary = imported_meshes[0]
        if len(imported_meshes) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            for mesh_obj in imported_meshes:
                mesh_obj.select_set(True)
            bpy.context.view_layer.objects.active = primary
            bpy.ops.object.join()

        bpy.context.view_layer.update()
        new_mesh = primary.data.copy()
        new_mesh.name = f"{target_obj.name}_CadMesh"

        scale_needed = source_unit_scale if filepath.suffix.lower() in (".obj", ".stl") else 1.0
        bake_mat = Matrix.Scale(scale_needed, 4) @ primary.matrix_world
        if bake_mat != Matrix.Identity(4):
            new_mesh.transform(bake_mat)

        # Preserve calibrated PBR material binding & clamp polygon material indices cleanly
        new_mesh.materials.clear()
        for mat in existing_materials:
            new_mesh.materials.append(mat)
        max_slot = max(0, len(new_mesh.materials) - 1)
        for poly in new_mesh.polygons:
            if poly.material_index > max_slot:
                poly.material_index = 0

        old_mesh = target_obj.data
        target_obj.data = new_mesh
        if world_space_export:
            target_obj.location = (0.0, 0.0, 0.0)
            target_obj.rotation_euler = (0.0, 0.0, 0.0)
            target_obj["nominal_location_mm"] = [0.0, 0.0, 0.0]

        finalize_cad_shading(target_obj, 26.0)
        target_obj["geometry_source"] = "cad_override"
        target_obj["cad_override_file"] = str(filepath)

        if old_mesh is not None and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
    finally:
        # Clean up by object name (safe even after bpy.ops.object.join() removes joined sources!)
        for obj_name in created_names:
            obj = bpy.data.objects.get(obj_name)
            if obj is not None:
                mesh_data = obj.data if obj.type == "MESH" else None
                bpy.data.objects.remove(obj, do_unlink=True)
                if mesh_data is not None and mesh_data.users == 0:
                    bpy.data.meshes.remove(mesh_data)
        for stale_mesh in pre_join_meshes:
            if stale_mesh.name in bpy.data.meshes and stale_mesh.users == 0:
                bpy.data.meshes.remove(stale_mesh)


def apply_cad_overrides(
    component_registry,
    exports_dir=None,
    source_unit_scale=0.001,
    scratch_dir=None,
    world_space_export=False,
):
    """Scan `exports_dir` and apply any matching CAD mesh overrides in-place."""
    target_dir = Path(exports_dir) if exports_dir is not None else DEFAULT_EXPORTS_DIR
    if not target_dir.is_dir():
        return []

    cache_dir = Path(scratch_dir) if scratch_dir is not None else get_owo_temp_dir("step_cache")
    replaced = []
    for comp_name, comp_obj in component_registry.items():
        if comp_obj.type != "MESH":
            continue
        override_path = _find_override_file(comp_name, target_dir, cache_dir)
        if override_path is None:
            continue
        replace_object_mesh_from_file(
            comp_obj,
            override_path,
            source_unit_scale=source_unit_scale,
            world_space_export=world_space_export,
        )
        replaced.append(comp_name)
    return replaced
