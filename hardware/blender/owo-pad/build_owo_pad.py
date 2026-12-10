"""Top-level 2x1 OwO Pad Blender scene builder, Inspector manifest generator & GLB exporter.

Usage (headless Blender 5.2.1 LTS):
    /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \\
        --python-exit-code 1 --python hardware/blender/owo-pad/build_owo_pad.py -- \\
        --manifest hardware/blender/owo-pad/exports/components_manifest.json \\
        --export-glb hardware/blender/owo-pad/exports/owo_pad_components.glb
"""

import argparse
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
from cad_import_bridge import apply_cad_overrides
from pad_datums import (
    BODY_WIDTH_MM,
    MM,
    PAD_DEPTH_MM,
    PAD_HEIGHT_MM,
    PAD_KEYCAP_BASE_Z_MM,
    PAD_KEYCAP_HEIGHT_MM,
    PAD_USBC_X_MM,
    PAD_USBC_Z_MM,
    POGO_PIN_COUNT,
    Z_DIFFUSER_BOT_MM,
    Z_DIFFUSER_TOP_MM,
    Z_PCB_BOT_MM,
    Z_PCB_TOP_MM,
    Z_POGO_CENTER_MM,
    create_studio_materials,
    get_or_create_collection,
)


def build_owo_pad_scene(
    mats=None,
    parent_collection=None,
    cad_exports_dir=None,
    max_texture_width_px=896,
):
    """Build the complete 2x1 OwO Pad with 100% individual named components."""
    if mats is None:
        mats = create_studio_materials()

    pad_root_coll = get_or_create_collection("OwO_Pad", parent_collection)
    registry = {}

    build_pad_mechanical_components(pad_root_coll, mats, registry)
    build_pad_pcb_components(
        pad_root_coll,
        mats,
        registry,
        max_texture_width_px=max_texture_width_px,
    )

    cad_replaced = []
    if cad_exports_dir is not None:
        cad_replaced = apply_cad_overrides(registry, exports_dir=cad_exports_dir)

    bpy.context.view_layer.update()
    return {
        "root_collection": pad_root_coll,
        "materials": mats,
        "objects": registry,
        "cad_replaced": cad_replaced,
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


def export_components_manifest(objects_dict, out_path, assembly_name="OwO Pad (2x1)", envelope_mm=None):
    """Write deterministic JSON manifest for 3D Inspector (`inspector-3d.html`) & BOM audit."""
    bpy.context.view_layer.update()
    components = []
    collection_counts = {}
    unique_mpns = set()

    for name in sorted(objects_dict.keys()):
        obj = objects_dict[name]
        coll_name = obj.users_collection[0].name if obj.users_collection else "Unassigned"
        collection_counts[coll_name] = collection_counts.get(coll_name, 0) + 1
        mpn = str(obj.get("bom_mpn", "UNKNOWN"))
        unique_mpns.add(mpn)
        entry = {
            "object_name": name,
            "designator": str(obj.get("designator", "")),
            "verbose_name": str(obj.get("verbose_name", name.replace("_", " "))),
            "mpn": mpn,
            "bom_mpn": mpn,
            "value_or_spec": str(obj.get("value_or_spec", "")),
            "subsystem": str(obj.get("subsystem", assembly_name)),
            "category": str(obj.get("bom_category", "unknown")),
            "collection": coll_name,
            "geometry_source": str(obj.get("geometry_source", "procedural_adr0012")),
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
        "schema": "owo-components-manifest-v2",
        "assembly": assembly_name,
        "adr": "ADR-0011 + ADR-0012",
        "envelope_mm": envelope_mm or [BODY_WIDTH_MM, PAD_DEPTH_MM, PAD_HEIGHT_MM],
        "keycap_top_z_mm": round(PAD_KEYCAP_BASE_Z_MM + PAD_KEYCAP_HEIGHT_MM, 2),
        "pcb_z_range_mm": [Z_PCB_BOT_MM, Z_PCB_TOP_MM],
        "diffuser_rim_z_range_mm": [Z_DIFFUSER_BOT_MM, Z_DIFFUSER_TOP_MM],
        "pogo_z_mm": Z_POGO_CENTER_MM,
        "pogo_pin_count": POGO_PIN_COUNT,
        "rear_usbc_xz_mm": [PAD_USBC_X_MM, PAD_USBC_Z_MM],
        "total_component_count": len(components),
        "unique_bom_mpn_count": len(unique_mpns),
        "collection_counts": collection_counts,
        "components": components,
    }
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def export_component_manifest(pad_scene, out_path):
    """Convenience wrapper exporting the OwO Pad components manifest."""
    return export_components_manifest(pad_scene["objects"], out_path)


def export_scene_glb(objects_to_export, glb_path):
    """Export the specified component mesh objects cleanly to a binary glTF (.glb) file."""
    target = Path(glb_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    saved_vis = {}
    bpy.ops.object.select_all(action="DESELECT")
    try:
        for obj in objects_to_export:
            if obj.type == "MESH":
                saved_vis[obj.name] = obj.hide_viewport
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
    finally:
        for obj in objects_to_export:
            if obj.name in saved_vis:
                obj.hide_viewport = saved_vis[obj.name]
    return target


def _parse_cli_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build 2x1 OwO Pad Blender scene & export manifest/GLB.")
    parser.add_argument("--manifest", default=None, help="Output path for components_manifest.json")
    parser.add_argument("--export-glb", default=None, help="Output path for binary glTF (.glb)")
    parser.add_argument(
        "--cad-dir",
        dest="cad_dir",
        default=None,
        help="Optional build123d / KiCad export directory",
    )
    return parser.parse_args(argv)


def main():
    args = _parse_cli_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    pad_scene = build_owo_pad_scene(cad_exports_dir=args.cad_dir)
    if args.manifest:
        manifest = export_component_manifest(pad_scene, args.manifest)
        print(f"[Manifest] Wrote {manifest['total_component_count']} components -> {args.manifest}")
    if args.export_glb:
        export_scene_glb(pad_scene["objects"].values(), args.export_glb)
        print(f"[GLB] Exported OwO Pad -> {args.export_glb}")


if __name__ == "__main__":
    main()
