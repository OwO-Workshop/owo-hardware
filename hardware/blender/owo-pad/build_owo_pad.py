"""Top-level 2x1 OwO Pad Blender scene builder, BOM manifest generator & GLB exporter.

Usage (headless Blender 5.2.1 LTS):
    /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \\
        --python hardware/blender/owo-pad/build_owo_pad.py -- \\
        --manifest docs/blender/owo-pad/component_manifest.json \\
        --export-glb hardware/blender/owo-pad/exports/owo_pad_components.glb
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from components_pad_mechanical import build_pad_mechanical_components
from components_pad_pcb_ics import build_pad_pcb_components
from fusion_import_bridge import apply_fusion_overrides
from pad_datums import (
    MM,
    create_studio_materials,
    get_or_create_collection,
)


def build_owo_pad_scene(
    mats=None,
    parent_collection=None,
    fusion_exports_dir=None,
):
    """Build the complete 2x1 OwO Pad with 100% individual named components.

    Returns a dictionary containing root collection, materials, ordered object
    registry, and any applied Fusion CAD overrides.
    """
    if mats is None:
        mats = create_studio_materials()

    pad_root_coll = get_or_create_collection("OwO_Pad", parent_collection)
    registry = {}

    build_pad_mechanical_components(pad_root_coll, mats, registry)
    build_pad_pcb_components(pad_root_coll, mats, registry)

    fusion_replaced = []
    if fusion_exports_dir is not None:
        fusion_replaced = apply_fusion_overrides(registry, exports_dir=fusion_exports_dir)

    bpy.context.view_layer.update()
    return {
        "root_collection": pad_root_coll,
        "materials": mats,
        "objects": registry,
        "fusion_replaced": fusion_replaced,
    }


def _object_world_bbox_mm(obj):
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [round(v.x / MM, 3) for v in corners]
    ys = [round(v.y / MM, 3) for v in corners]
    zs = [round(v.z / MM, 3) for v in corners]
    return {
        "min_mm": [min(xs), min(ys), min(zs)],
        "max_mm": [max(xs), max(ys), max(zs)],
        "size_mm": [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3), round(max(zs) - min(zs), 3)],
    }


def export_component_manifest(pad_scene, out_path):
    """Write a deterministic JSON manifest listing every individual Pad component, SKU & bbox."""
    bpy.context.view_layer.update()
    components = []
    collection_counts = {}
    unique_mpns = set()

    for name in sorted(pad_scene["objects"].keys()):
        obj = pad_scene["objects"][name]
        coll_name = obj.users_collection[0].name if obj.users_collection else "Unassigned"
        collection_counts[coll_name] = collection_counts.get(coll_name, 0) + 1
        mpn = str(obj.get("bom_mpn", "UNKNOWN"))
        unique_mpns.add(mpn)
        entry = {
            "object_name": name,
            "collection": coll_name,
            "bom_mpn": mpn,
            "bom_category": str(obj.get("bom_category", "unknown")),
            "geometry_source": str(obj.get("geometry_source", "procedural_adr0011")),
            "vertex_count": len(obj.data.vertices),
            "material_slots": [m.name for m in obj.data.materials if m is not None],
            "bbox": _object_world_bbox_mm(obj),
        }
        if "mount_side" in obj:
            entry["mount_side"] = str(obj["mount_side"])
        if "emit_direction" in obj:
            entry["emit_direction"] = str(obj["emit_direction"])
        components.append(entry)

    manifest = {
        "schema": "owo-pad-component-manifest-v1",
        "adr": "ADR-0011",
        "envelope_mm": [78.0, 40.0, 20.0],
        "keycap_top_z_mm": 28.80,
        "pcb_z_range_mm": [7.30, 8.90],
        "diffuser_rim_z_range_mm": [4.50, 6.70],
        "pogo_z_mm": 11.44,
        "rear_usbc_xz_mm": [-27.50, 10.00],
        "total_component_count": len(components),
        "unique_bom_mpn_count": len(unique_mpns),
        "collection_counts": collection_counts,
        "components": components,
    }
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def export_scene_glb(objects_to_export, glb_path):
    """Export the specified component mesh objects cleanly to a binary glTF (.glb) file."""
    target = Path(glb_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects_to_export:
        if obj.type == "MESH":
            obj.hide_viewport = False
            obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(target),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
        export_yup=True,
    )
    return target


def _parse_cli_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {"manifest": None, "export_glb": None, "fusion_dir": None}
    i = 0
    while i < len(argv):
        if argv[i] == "--manifest" and i + 1 < len(argv):
            opts["manifest"] = argv[i + 1]
            i += 2
        elif argv[i] == "--export-glb" and i + 1 < len(argv):
            opts["export_glb"] = argv[i + 1]
            i += 2
        elif argv[i] == "--fusion-dir" and i + 1 < len(argv):
            opts["fusion_dir"] = argv[i + 1]
            i += 2
        else:
            i += 1
    return opts


def main():
    opts = _parse_cli_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    pad_scene = build_owo_pad_scene(fusion_exports_dir=opts["fusion_dir"])
    if opts["manifest"]:
        manifest = export_component_manifest(pad_scene, opts["manifest"])
        print(f"[Manifest] Wrote {manifest['total_component_count']} components -> {opts['manifest']}")
    if opts["export_glb"]:
        export_scene_glb(pad_scene["objects"].values(), opts["export_glb"])
        print(f"[GLB] Exported OwO Pad -> {opts['export_glb']}")


if __name__ == "__main__":
    main()
