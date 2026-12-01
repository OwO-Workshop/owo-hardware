#!/usr/bin/env python3
"""Main orchestrator & CLI for the OwO Terminal S1-Audio (V3) Blender build system.

Builds every ADR-0011 + ADR-0012 (78.0 x 67.0 x 50.0 mm, 5-pin pogo dock) mechanical,
acoustic, optical, plinth, fastener, PCB, IC, connector, LED, crystal, and passive part
as its own individual verbose plain-English named Blender mesh object under collection
OwO_Terminal_V3, with laser-marked schematic reference designators embossed onto every
populated PCB component.

Supports:
  - Optional Fusion 360 mesh override import (.glb/.usdz/.obj/.stl/.step) via FusionImportBridge
  - Deterministic layout modes (assembled, cutaway, full_blowout, pcb_ic_blowout)
  - Component BOM & 3D-inspector manifest output (components_manifest.json + component_manifest.md)
  - Clean component-level .glb export for Three.js / Master Artifact inspection
  - Headless Metal Cycles rendering of all 5 showcase views
"""

import argparse
import json
import sys
from pathlib import Path

import bpy

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from blowout_layout import VALID_MODES, apply_scene_mode, get_component_blowout_offsets_mm
from components_mechanical import build_mechanical_components
from components_pcb_ics import build_pcb_and_ic_components
from datums import (
    COLLECTION_NAMES,
    MM,
    PCB_DEPTH_MM,
    PCB_THICKNESS_MM,
    PCB_WIDTH_MM,
    ROOT_COLLECTION_NAME,
    TERMINAL_DEPTH_MM,
    TERMINAL_HEIGHT_MM,
    TERMINAL_WIDTH_MM,
)
from fusion_import_bridge import DEFAULT_FUSION_EXPORT_SUBPATH, FusionImportBridge
from materials_and_primitives import create_material_library


def _create_collection_hierarchy():
    root = bpy.data.collections.new(ROOT_COLLECTION_NAME)
    bpy.context.scene.collection.children.link(root)
    collections = {}
    for coll_name in COLLECTION_NAMES:
        sub = bpy.data.collections.new(coll_name)
        root.children.link(sub)
        collections[coll_name] = sub
    return root, collections


def build_terminal_v3_scene(
    fusion_export_dir=None,
    step_converter_cmd=None,
    mode="assembled",
    require_export_dir=False,
):
    """Build the complete OwO Terminal S1-Audio (V3) scene in the current Blender context."""
    if mode not in VALID_MODES:
        raise ValueError(f"Unsupported mode '{mode}'. Expected one of {VALID_MODES}")

    bridge = FusionImportBridge(
        export_dir=fusion_export_dir,
        step_converter_cmd=step_converter_cmd,
        require_export_dir=require_export_dir,
    )
    mats = create_material_library()
    root_coll, collections = _create_collection_hierarchy()

    registry = {}
    manifest_entries = []
    build_mechanical_components(collections, mats, bridge, registry, manifest_entries)
    build_pcb_and_ic_components(collections, mats, bridge, registry, manifest_entries)

    apply_scene_mode(registry, mode=mode, mats=mats)
    bpy.context.view_layer.update()

    for entry in manifest_entries:
        obj_name = entry["object_name"]
        entry.update(get_component_blowout_offsets_mm(obj_name, registry[obj_name]))

    fusion_count = sum(1 for item in manifest_entries if item["geometry_source"] == "fusion_import")
    procedural_count = len(manifest_entries) - fusion_count

    manifest = {
        "schema_version": "2.0.0",
        "model": "OwO Terminal S1-Audio (V3)",
        "adr": "ADR-0011 + ADR-0012",
        "envelope_mm": [TERMINAL_WIDTH_MM, TERMINAL_DEPTH_MM, TERMINAL_HEIGHT_MM],
        "pcb_mm": [PCB_WIDTH_MM, PCB_DEPTH_MM, PCB_THICKNESS_MM],
        "root_collection": ROOT_COLLECTION_NAME,
        "collections": list(COLLECTION_NAMES),
        "component_count": len(manifest_entries),
        "fusion_override_count": fusion_count,
        "procedural_count": procedural_count,
        "components": manifest_entries,
    }
    return {
        "root_collection": root_coll,
        "collections": collections,
        "materials": mats,
        "registry": registry,
        "bridge": bridge,
        "manifest": manifest,
    }


def write_manifest_files(manifest, docs_out_dir, exports_out_dir=None):
    """Write machine-readable components_manifest.json and Markdown component table."""
    docs_path = Path(docs_out_dir)
    docs_path.mkdir(parents=True, exist_ok=True)

    payload = json.dumps(manifest, indent=2) + "\n"
    docs_json_path = docs_path / "components_manifest.json"
    docs_json_path.write_text(payload, encoding="utf-8")

    exports_json_path = None
    if exports_out_dir is not None:
        exp_path = Path(exports_out_dir)
        exp_path.mkdir(parents=True, exist_ok=True)
        exports_json_path = exp_path / "components_manifest.json"
        if exports_json_path.resolve() != docs_json_path.resolve():
            exports_json_path.write_text(payload, encoding="utf-8")

    lines = [
        "# OwO Terminal S1-Audio (V3) — Component Manifest",
        "",
        f"- **ADR:** `{manifest['adr']}` (`{manifest['envelope_mm'][0]:.1f} × {manifest['envelope_mm'][1]:.1f} × {manifest['envelope_mm'][2]:.1f} mm`)",
        f"- **Total Individual Named Objects:** `{manifest['component_count']}` (`{manifest['fusion_override_count']}` Fusion imports, `{manifest['procedural_count']}` datasheet-exact procedural)",
        "",
        "| # | RefDes | Blender Object Name | Verbose Name | BOM MPN | Value / Spec | Subsystem | Category | Source | Polygons |",
        "|---:|---|---|---|---|---|---|---|---|---:|",
    ]
    for idx, comp in enumerate(manifest["components"], start=1):
        lines.append(
            f"| {idx} | `{comp['designator']}` | `{comp['object_name']}` | {comp['verbose_name']} "
            f"| `{comp['mpn']}` | {comp['value_or_spec']} | {comp['subsystem']} "
            f"| `{comp['category']}` | `{comp['geometry_source']}` | {comp['polygon_count']} |"
        )
    md_path = docs_path / "component_manifest.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return docs_json_path, md_path, exports_json_path


def export_glb(filepath, root_collection_name=ROOT_COLLECTION_NAME):
    """Export visible OwO_Terminal_V3 mesh objects to a clean binary .glb."""
    out_path = Path(filepath)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    root = bpy.data.collections.get(root_collection_name)
    if root is None:
        raise RuntimeError(f"Root collection {root_collection_name} not found for .glb export")

    bpy.ops.object.select_all(action="DESELECT")

    selected_count = 0

    def select_recursive(coll):
        nonlocal selected_count
        for obj in coll.objects:
            if obj.type == "MESH" and not obj.hide_viewport:
                obj.select_set(True)
                selected_count += 1
        for child in coll.children:
            select_recursive(child)

    select_recursive(root)
    if selected_count == 0:
        raise RuntimeError(f"No visible mesh objects found in {root_collection_name} for .glb export")

    result = bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
    )
    if result != {"FINISHED"}:
        raise RuntimeError(f"glTF export failed for {out_path} with result {result}")
    return out_path


def _parse_cli_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    repo_root = SCRIPT_DIR.parent.parent.parent
    parser = argparse.ArgumentParser(description="Build & render OwO Terminal S1-Audio V3 in Blender")
    parser.add_argument("--mode", choices=VALID_MODES, default="assembled")
    parser.add_argument(
        "--fusion-dir",
        default=None,
        help="Optional Fusion 360 per-component export folder (.glb/.usdz/.obj/.stl/.step)",
    )
    parser.add_argument(
        "--step-converter",
        nargs="+",
        default=None,
        help="Optional command prefix for converting .step/.stp files to .glb (e.g. python3 step_to_glb.py)",
    )
    parser.add_argument(
        "--docs-out-dir",
        default=str(repo_root / "docs/blender/terminal-v3"),
        help="Output directory for PNG renders and component manifests",
    )
    parser.add_argument(
        "--exports-manifest-dir",
        default="",
        help="Output directory for exports/components_manifest.json (defaults to --export-glb parent if set)",
    )
    parser.add_argument(
        "--export-glb",
        default="",
        help="Optional output path for component-level .glb export (honors --mode)",
    )
    parser.add_argument(
        "--save-blend",
        default="",
        help="Optional output path for .blend file",
    )
    parser.add_argument("--render", action="store_true", help="Render all 5 Metal Cycles plates")
    parser.add_argument("--samples", type=int, default=48, help="Cycles samples per render")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    args = parser.parse_args(argv)

    if args.samples <= 0 or args.width <= 0 or args.height <= 0:
        parser.error("--samples, --width, and --height must all be positive integers")

    args.require_export_dir = False
    if args.fusion_dir is not None:
        if not Path(args.fusion_dir).is_dir():
            parser.error(f"--fusion-dir does not exist: {args.fusion_dir}")
        args.require_export_dir = True
    else:
        default_dir = repo_root / DEFAULT_FUSION_EXPORT_SUBPATH
        args.fusion_dir = str(default_dir) if default_dir.is_dir() else None

    return args


def main():
    args = _parse_cli_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = build_terminal_v3_scene(
        fusion_export_dir=args.fusion_dir,
        step_converter_cmd=args.step_converter,
        mode=args.mode,
        require_export_dir=args.require_export_dir,
    )

    exports_manifest_dir = args.exports_manifest_dir or (
        str(Path(args.export_glb).parent) if args.export_glb else None
    )
    docs_json_path, md_path, exports_json_path = write_manifest_files(
        result["manifest"],
        args.docs_out_dir,
        exports_out_dir=exports_manifest_dir,
    )
    print(
        f"[Terminal V3] Built {result['manifest']['component_count']} individual components "
        f"(fusion={result['manifest']['fusion_override_count']}, procedural={result['manifest']['procedural_count']})"
    )
    print(f"[Terminal V3] Manifests -> {docs_json_path}, {md_path}")
    if exports_json_path is not None:
        print(f"[Terminal V3] Inspector Manifest -> {exports_json_path}")

    if args.export_glb:
        apply_scene_mode(result["registry"], mode=args.mode, mats=result["materials"])
        bpy.context.view_layer.update()
        glb_path = export_glb(args.export_glb)
        print(f"[Terminal V3] Exported GLB ({args.mode}) -> {glb_path} ({glb_path.stat().st_size} bytes)")

    if args.render:
        from render_views import render_showcase_plates

        rendered = render_showcase_plates(
            bpy.context.scene,
            result["registry"],
            result["materials"],
            args.docs_out_dir,
            samples=args.samples,
            width=args.width,
            height=args.height,
        )
        for img_path in rendered:
            print(f"[Terminal V3] Rendered -> {img_path}")

    if args.save_blend:
        apply_scene_mode(result["registry"], mode=args.mode, mats=result["materials"])
        floor_obj = bpy.data.objects.get("StudioFloor_Plane")
        if floor_obj is not None:
            from render_views import FLOOR_Z_MM_BY_MODE

            floor_obj.location.z = FLOOR_Z_MM_BY_MODE[args.mode] * MM
        bpy.context.view_layer.update()
        blend_path = Path(args.save_blend)
        blend_path.parent.mkdir(parents=True, exist_ok=True)
        save_res = bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        if save_res != {"FINISHED"}:
            raise RuntimeError(f"Failed saving .blend to {blend_path}: {save_res}")
        print(f"[Terminal V3] Saved .blend -> {blend_path}")


if __name__ == "__main__":
    main()
