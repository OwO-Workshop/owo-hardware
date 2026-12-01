"""Fusion-to-Blender CAD import & per-component mesh substitution bridge.

Follows docs/mfg-prep/08-blender-cad-verification-bridge.md:
- Looks up an optional exported Fusion 360 mesh matching the exact component name
  inside a configurable export directory (default: hardware/mcad/exports/terminal-v3/).
- Supports native Blender 5.2 importers (.obj, .stl, .glb/.gltf) plus .step via an
  optional converter hook (e.g., cascadio/trimesh step_to_glb.py).
- Falls back cleanly to datasheet-exact procedural geometry when no export file exists,
  recording provenance ("fusion_import" vs "procedural") for the component manifest.
"""

import os
import subprocess
import tempfile
from pathlib import Path

import bpy

from datums import MM
from materials_and_primitives import finalize_cad_shading, recenter_object_origin

SUPPORTED_EXTENSIONS = (".glb", ".gltf", ".obj", ".stl", ".step", ".stp")
DEFAULT_FUSION_EXPORT_SUBPATH = Path("hardware/mcad/exports/terminal-v3")


class FusionImportError(RuntimeError):
    """Raised when a matching Fusion export file exists but fails to import cleanly."""


class FusionImportBridge:
    """Resolves optional per-component Fusion 360 mesh overrides before procedural fallback."""

    def __init__(self, export_dir=None, step_converter_cmd=None, assume_mm_for_obj_stl=True):
        self.export_dir = Path(export_dir) if export_dir is not None else None
        self.step_converter_cmd = step_converter_cmd
        self.assume_mm_for_obj_stl = assume_mm_for_obj_stl
        self.import_log = []

    def find_override_file(self, component_name):
        """Return matching override Path for component_name, or None if absent."""
        if self.export_dir is None or not self.export_dir.is_dir():
            return None
        for ext in SUPPORTED_EXTENSIONS:
            candidate = self.export_dir / f"{component_name}{ext}"
            if candidate.is_file():
                return candidate
        return None

    def try_import_component(
        self,
        component_name,
        target_collection,
        fallback_material=None,
        expected_location_mm=None,
    ):
        """Import a Fusion mesh override if present; return (obj, metadata) or (None, None)."""
        override_path = self.find_override_file(component_name)
        if override_path is None:
            return None, None

        imported_obj = self._import_mesh_file(override_path, component_name)
        if imported_obj is None:
            raise FusionImportError(f"No mesh object produced when importing {override_path}")

        # Move imported object strictly into target_collection
        for existing_coll in list(imported_obj.users_collection):
            existing_coll.objects.unlink(imported_obj)
        target_collection.objects.link(imported_obj)

        if len(imported_obj.data.materials) == 0 and fallback_material is not None:
            imported_obj.data.materials.append(fallback_material)

        finalize_cad_shading(imported_obj, 28.0)
        recenter_object_origin(imported_obj)

        if expected_location_mm is not None and imported_obj.location.length < 1e-6:
            imported_obj.location = (
                expected_location_mm[0] * MM,
                expected_location_mm[1] * MM,
                expected_location_mm[2] * MM,
            )

        meta = {
            "geometry_source": "fusion_import",
            "source_file": str(override_path),
            "polygon_count": len(imported_obj.data.polygons),
        }
        self.import_log.append({"name": component_name, **meta})
        return imported_obj, meta

    def _import_mesh_file(self, filepath, component_name):
        ext = filepath.suffix.lower()
        before_names = set(bpy.data.objects.keys())

        if ext in (".step", ".stp"):
            glb_path = self._convert_step_to_glb(filepath)
            bpy.ops.import_scene.gltf(filepath=str(glb_path))
        elif ext in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=str(filepath))
        elif ext == ".obj":
            bpy.ops.wm.obj_import(
                filepath=str(filepath),
                forward_axis="Y",
                up_axis="Z",
                global_scale=MM if self.assume_mm_for_obj_stl else 1.0,
            )
        elif ext == ".stl":
            bpy.ops.wm.stl_import(
                filepath=str(filepath),
                global_scale=MM if self.assume_mm_for_obj_stl else 1.0,
            )
        else:
            raise FusionImportError(f"Unsupported Fusion override extension: {ext}")

        new_objects = [
            bpy.data.objects[name]
            for name in bpy.data.objects.keys()
            if name not in before_names
        ]
        mesh_objects = [obj for obj in new_objects if obj.type == "MESH"]
        non_mesh_objects = [obj for obj in new_objects if obj.type != "MESH"]

        if not mesh_objects:
            for obj in non_mesh_objects:
                bpy.data.objects.remove(obj, do_unlink=True)
            return None

        # If a single STEP/GLB export contains multiple sub-meshes for this one component,
        # join them into one atomic component mesh object cleanly.
        primary = mesh_objects[0]
        if len(mesh_objects) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            for obj in mesh_objects:
                obj.select_set(True)
            bpy.context.view_layer.objects.active = primary
            bpy.ops.object.join()

        for obj in non_mesh_objects:
            bpy.data.objects.remove(obj, do_unlink=True)

        primary.parent = None
        primary.name = component_name
        primary.data.name = component_name
        return primary

    def _convert_step_to_glb(self, step_path):
        if not self.step_converter_cmd:
            raise FusionImportError(
                f"Cannot import {step_path}: no step_converter_cmd configured "
                "(pass a cascadio step_to_glb converter or export .glb/.obj from Fusion)."
            )
        tmp_root = os.environ.get("TMPDIR", "/Volumes/Tabletop/.tmp/owo-terminal/32-blender-terminal-v3")
        os.makedirs(tmp_root, exist_ok=True)
        tmp_dir = Path(tempfile.mkdtemp(prefix="step_import_", dir=tmp_root))
        out_glb = tmp_dir / f"{step_path.stem}.glb"
        cmd = [*self.step_converter_cmd, str(step_path), str(out_glb)]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not out_glb.is_file():
            raise FusionImportError(
                f"STEP conversion failed ({proc.returncode}): {proc.stderr.strip()}"
            )
        return out_glb
