#!/usr/bin/env python3
"""Main orchestrator & CLI for the OwO Terminal S1-Audio (V3) Blender build system.

Builds every ADR-0011 (78.0 x 67.0 x 50.0 mm) mechanical, acoustic, optical, plinth,
fastener, PCB, IC, connector, LED, crystal, and passive part as its own individual
verbose plain-English named Blender mesh object under collection OwO_Terminal_V3.

Supports:
  - Optional Fusion 360 mesh override import (.glb/.obj/.stl/.step) via FusionImportBridge
  - Deterministic layout modes (assembled, cutaway, full_blowout, pcb_ic_blowout)
  - Component BOM manifest output (JSON + Markdown)
  - Clean component-level .glb export for Three.js / Master Artifact inspection
  - Headless Metal Cycles rendering of all 4 showcase views
"""

import argparse
import json
import os
import sys
from pathlib import Path

import bpy

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from blowout_layout import VALID_MODES, apply_scene_mode
from components_mechanical import build_mechanical_components
from components_pcb_ics import build_pcb_and_ic_components
from datums import (
    COLLECTION_NAMES,
    PCB_DEPTH_MM,
    PCB_WIDTH_MM,
    ROOT_COLLECTION_NAME,
    TERMINAL_DEPTH_MM,
    TERMINAL_HEIGHT_MM,
    TERMINAL_WIDTH_MM,
)
from fusion_import_bridge import DEFAULT_FUSION_EXPORT_SUBPATH, FusionImportBridge
from materials_and_primitives import create_material_library, generate_amoled_texture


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
    texture_dir=None,
):
    """Build the complete OwO Terminal S1-Audio (V3) scene in the current Blender context."""
    tmp_root = Path(
        texture_dir
        or os.environ.get("TMPDIR", "/Volumes/Tabletop/.tmp/owo-terminal/32-blender-terminal-v3")
    )
    tmp_root.mkdir(parents=True, exist_ok=True)
    tex_path = str(tmp_root / "amoled_terminal_v3_600x450.png")
    generate_amoled_texture(tex_path)

    mats = create_material_library(tex_path)
    root_coll, collections = _create_collection_hierarchy()
    bridge = FusionImportBridge(
        export_dir=fusion_export_dir,
        step_converter_cmd=step_converter_cmd,
    )

    registry = {}
    manifest_entries = []
    build_mechanical_components(collections, mats, bridge, registry, manifest_entries)
    build_pcb_and_ic_components(collections, mats, bridge, registry, manifest_entries)

    apply_scene_mode(registry, mode=mode, mats=mats)
    bpy.context.view_layer.update()

    fusion_count = sum(1 for item in manifest_entries if item["geometry_source"] == "fusion_import")
    procedural_count = len(manifest_entries) - fusion_count

    manifest = {
        "schema_version": "1.0.0",
        "model": "OwO Terminal S1-Audio (V3)",
        "adr": "ADR-0011",
        "envelope_mm": [TERMINAL_WIDTH_MM, TERMINAL_DEPTH_MM, TERMINAL_HEIGHT_MM],
        "pcb_mm": [PCB_WIDTH_MM, PCB_DEPTH_MM, 1.6],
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


def write_manifest_files(manifest, out_dir):
    """Write machine-readable JSON and human-readable Markdown component manifests."""
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    json_path = out_path / "component_manifest.json"
    json_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# OwO Terminal S1-Audio (V3) — Component Manifest",
        "",
        f"- **ADR:** `{manifest['adr']}` (`{manifest['envelope_mm'][0]:.1f} × {manifest['envelope_mm'][1]:.1f} × {manifest['envelope_mm'][2]:.1f} mm`)",
        f"- **Total Individual Named Objects:** `{manifest['component_count']}` (`{manifest['fusion_override_count']}` Fusion imports, `{manifest['procedural_count']}` datasheet-exact procedural)",
        "",
        "| # | Blender Object Name | Collection | BOM MPN | Category | Source | Polygons |",
        "|---:|---|---|---|---|---|---:|",
    ]
    for idx, comp in enumerate(manifest["components"], start=1):
        lines.append(
            f"| {idx} | `{comp['name']}` | `{comp['collection']}` | `{comp['mpn']}` | `{comp['category']}` | `{comp['geometry_source']}` | {comp['polygon_count']} |"
        )
    md_path = out_path / "component_manifest.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, md_path


def export_glb(filepath, root_collection_name=ROOT_COLLECTION_NAME):
    """Export only the OwO_Terminal_V3 component hierarchy to a clean binary .glb."""
    out_path = Path(filepath)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    root = bpy.data.collections.get(root_collection_name)
    if root is None:
        raise RuntimeError(f"Root collection {root_collection_name} not found for .glb export")

    bpy.ops.object.select_all(action="DESELECT")

    def select_recursive(coll):
        for obj in coll.objects:
            if obj.type == "MESH":
                obj.hide_viewport = False
                obj.select_set(True)
        for child in coll.children:
            select_recursive(child)

    select_recursive(root)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
    )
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
        default=str(repo_root / DEFAULT_FUSION_EXPORT_SUBPATH),
        help="Optional Fusion 360 per-component export folder (.glb/.obj/.stl/.step)",
    )
    parser.add_argument(
        "--docs-out-dir",
        default=str(repo_root / "docs/blender/terminal-v3"),
        help="Output directory for PNG renders and component manifests",
    )
    parser.add_argument(
        "--export-glb",
        default="",
        help="Optional output path for component-level .glb export",
    )
    parser.add_argument(
        "--save-blend",
        default="",
        help="Optional output path for .blend file",
    )
    parser.add_argument("--render", action="store_true", help="Render all 4 Metal Cycles plates")
    parser.add_argument("--samples", type=int, default=48, help="Cycles samples per render")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    return parser.parse_args(argv)


def main():
    args = _parse_cli_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = build_terminal_v3_scene(fusion_export_dir=args.fusion_dir, mode=args.mode)

    json_path, md_path = write_manifest_files(result["manifest"], args.docs_out_dir)
    print(
        f"[Terminal V3] Built {result['manifest']['component_count']} individual components "
        f"(fusion={result['manifest']['fusion_override_count']}, procedural={result['manifest']['procedural_count']})"
    )
    print(f"[Terminal V3] Manifests -> {json_path}, {md_path}")

    if args.export_glb:
        apply_scene_mode(result["registry"], mode="assembled", mats=result["materials"])
        bpy.context.view_layer.update()
        glb_path = export_glb(args.export_glb)
        print(f"[Terminal V3] Exported GLB -> {glb_path} ({glb_path.stat().st_size} bytes)")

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
        bpy.context.view_layer.update()
        blend_path = Path(args.save_blend)
        blend_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"[Terminal V3] Saved .blend -> {blend_path}")


if __name__ == "__main__":
    main()
