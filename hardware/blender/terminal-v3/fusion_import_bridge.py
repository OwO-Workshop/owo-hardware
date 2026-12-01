"""Fusion-to-Blender CAD import & per-component mesh substitution bridge.

Follows docs/mfg-prep/08-blender-cad-verification-bridge.md:
- Looks up an optional exported Fusion 360 mesh matching the exact component name
  inside a configurable export directory (default: hardware/mcad/exports/terminal-v3/).
- Supports native Blender 5.2 importers (.glb/.gltf, .usd/.usdz, .obj, .stl) plus
  .step/.stp via an optional converter command (e.g., cascadio/trimesh step_to_glb.py).
- Preserves glTF/USD world transforms, relocates origin-centered CAD parts to their
  expected datum coordinates, cleans up temporary directories & orphan datablocks,
  and logs "fusion_import" vs "procedural" provenance for every BOM component.
"""

import os
import subprocess
import tempfile
from pathlib import Path

import bpy

from datums import MM
from materials_and_primitives import finalize_cad_shading, join_mesh_objects, recenter_object_origin

SUPPORTED_EXTENSIONS = (".glb", ".gltf", ".usdz", ".usd", ".obj", ".stl", ".step", ".stp")
DEFAULT_FUSION_EXPORT_SUBPATH = Path("hardware/mcad/exports/terminal-v3")
TABLETOP_TEMP_ROOT = Path("/Volumes/Tabletop/.tmp/owo-terminal/32-blender-terminal-v3")
STEP_CONVERSION_TIMEOUT_SECONDS = 120
ORIGIN_XY_TOLERANCE_M = 0.001  # 1.0 mm: distinguishes local-origin part exports from world-placed assemblies
ORIGIN_Z_TOLERANCE_M = 0.005   # 5.0 mm: allows bottom-anchored Z=0..h CAD parts to relocate cleanly


class FusionImportError(RuntimeError):
    """Raised when a matching Fusion export file exists but fails to import cleanly."""


def resolve_temp_dir():
    """Return a writable temporary directory, preferring /Volumes/Tabletop/.tmp on this Mac mini."""
    override = os.environ.get("OWO_BLENDER_TMPDIR", "").strip()
    if override:
        target = Path(override)
        target.mkdir(parents=True, exist_ok=True)
        return target
    if Path("/Volumes/Tabletop").is_dir():
        TABLETOP_TEMP_ROOT.mkdir(parents=True, exist_ok=True)
        return TABLETOP_TEMP_ROOT
    fallback = Path(tempfile.gettempdir()) / "owo-terminal-v3"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


class FusionImportBridge:
    """Resolves optional per-component Fusion 360 mesh overrides before procedural fallback."""

    def __init__(
        self,
        export_dir=None,
        step_converter_cmd=None,
        assume_mm_for_obj_stl=True,
        require_export_dir=False,
    ):
        if export_dir is not None:
            resolved = Path(export_dir)
            if require_export_dir and not resolved.is_dir():
                raise FileNotFoundError(
                    f"Specified Fusion export directory does not exist: {resolved}"
                )
            self.export_dir = resolved
        else:
            self.export_dir = None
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

    def register_component(
        self,
        name,
        collection,
        bom_mpn,
        category,
        fallback_material,
        builder_fn,
        registry,
        manifest_entries,
        expected_location_mm=None,
        designator="",
        verbose_name="",
        value_or_spec="",
        subsystem="",
    ):
        """Try Fusion override first; otherwise run procedural builder and record manifest entry."""
        imported_obj, import_meta = self.try_import_component(
            component_name=name,
            target_collection=collection,
            fallback_material=fallback_material,
            expected_location_mm=expected_location_mm,
        )
        if imported_obj is not None:
            obj = imported_obj
            source_meta = import_meta
        else:
            obj = builder_fn()
            source_meta = {
                "geometry_source": "procedural",
                "source_file": None,
                "polygon_count": len(obj.data.polygons),
            }

        registry[name] = obj
        manifest_entries.append(
            {
                "object_name": name,
                "name": name,
                "designator": designator,
                "verbose_name": verbose_name or name.replace("_", " "),
                "mpn": bom_mpn,
                "value_or_spec": value_or_spec,
                "subsystem": subsystem or collection.name.replace("_", " "),
                "collection": collection.name,
                "category": category,
                **source_meta,
            }
        )
        return obj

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

        for existing_coll in list(imported_obj.users_collection):
            existing_coll.objects.unlink(imported_obj)
        target_collection.objects.link(imported_obj)

        if len(imported_obj.data.materials) == 0 and fallback_material is not None:
            imported_obj.data.materials.append(fallback_material)

        finalize_cad_shading(imported_obj, 28.0)
        recenter_object_origin(imported_obj)

        # Relocate local-origin CAD exports (centered in XY, bottom- or center-anchored in Z)
        # to their expected assembly datum while leaving world-positioned Fusion exports untouched.
        if expected_location_mm is not None and (
            abs(imported_obj.location.x) < ORIGIN_XY_TOLERANCE_M
            and abs(imported_obj.location.y) < ORIGIN_XY_TOLERANCE_M
            and abs(imported_obj.location.z) < ORIGIN_Z_TOLERANCE_M
        ):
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
            self._import_step_via_converter(filepath)
        elif ext in (".glb", ".gltf"):
            result = bpy.ops.import_scene.gltf(filepath=str(filepath))
            if result != {"FINISHED"}:
                raise FusionImportError(f"glTF import failed for {filepath}: {result}")
        elif ext in (".usd", ".usdz"):
            result = bpy.ops.wm.usd_import(filepath=str(filepath))
            if result != {"FINISHED"}:
                raise FusionImportError(f"USD import failed for {filepath}: {result}")
        elif ext == ".obj":
            result = bpy.ops.wm.obj_import(
                filepath=str(filepath),
                forward_axis="NEGATIVE_Y",
                up_axis="Z",
                global_scale=MM if self.assume_mm_for_obj_stl else 1.0,
            )
            if result != {"FINISHED"}:
                raise FusionImportError(f"OBJ import failed for {filepath}: {result}")
        elif ext == ".stl":
            result = bpy.ops.wm.stl_import(
                filepath=str(filepath),
                global_scale=MM if self.assume_mm_for_obj_stl else 1.0,
            )
            if result != {"FINISHED"}:
                raise FusionImportError(f"STL import failed for {filepath}: {result}")
        else:
            raise FusionImportError(f"Unsupported Fusion override extension: {ext}")

        bpy.context.view_layer.update()
        new_objects = [
            bpy.data.objects[obj_name]
            for obj_name in bpy.data.objects.keys()
            if obj_name not in before_names
        ]
        mesh_objects = [obj for obj in new_objects if obj.type == "MESH"]
        non_mesh_objects = [obj for obj in new_objects if obj.type != "MESH"]

        if not mesh_objects:
            self._remove_non_mesh_objects(non_mesh_objects)
            return None

        # Detach from glTF/USD parent empties BEFORE removing parents so world transforms survive
        for obj in mesh_objects:
            world_matrix = obj.matrix_world.copy()
            obj.parent = None
            obj.matrix_world = world_matrix

        primary = mesh_objects[0]
        if len(mesh_objects) > 1:
            join_mesh_objects(primary, mesh_objects[1:])

        self._remove_non_mesh_objects(non_mesh_objects)
        primary.name = component_name
        primary.data.name = component_name
        return primary

    def _remove_non_mesh_objects(self, non_mesh_objects):
        orphan_data = []
        for obj in non_mesh_objects:
            if obj.data is not None:
                orphan_data.append((obj.type, obj.data))
            bpy.data.objects.remove(obj, do_unlink=True)
        for obj_type, datablock in orphan_data:
            if datablock.users != 0:
                continue
            if obj_type == "LIGHT":
                bpy.data.lights.remove(datablock)
            elif obj_type == "CAMERA":
                bpy.data.cameras.remove(datablock)

    def _import_step_via_converter(self, step_path):
        if not self.step_converter_cmd:
            raise FusionImportError(
                f"Cannot import {step_path}: no --step-converter command configured "
                "(pass a cascadio step_to_glb converter or export .glb/.usd/.obj from Fusion)."
            )
        tmp_root = resolve_temp_dir()
        with tempfile.TemporaryDirectory(prefix="step_import_", dir=tmp_root) as tmp_dir:
            out_glb = Path(tmp_dir) / f"{step_path.stem}.glb"
            cmd = [*self.step_converter_cmd, str(step_path), str(out_glb)]
            try:
                proc = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=STEP_CONVERSION_TIMEOUT_SECONDS,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                raise FusionImportError(f"STEP conversion failed for {step_path}: {exc}") from exc

            if proc.returncode != 0 or not out_glb.is_file():
                raise FusionImportError(
                    f"STEP conversion failed ({proc.returncode}): {proc.stderr.strip()}"
                )
            result = bpy.ops.import_scene.gltf(filepath=str(out_glb))
            if result != {"FINISHED"}:
                raise FusionImportError(f"Converted GLB import failed for {step_path}: {result}")
