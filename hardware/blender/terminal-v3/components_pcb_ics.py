"""KiCad 10 100%-BOM-parity PCB and 3D component importer for OwO Terminal S1-Audio (V3) (#273).

Replaces the legacy procedural PCB slab and hand-coded IC/passive boxes with:
  - The real KiCad 10 `OwO-Terminal-S1-Audio-V3.kicad_pcb` substrate textured with
    baked Black & Gold PBR maps (Matte Black LPI + ENIG 2U" + White Silkscreen)
  - All 145/145 populated KiCad 10 RefDes 3D STEP/GLB components (`OwO_Terminal_V3_PCB_{RefDes}`)
    enriched with canonical BOM/schematic metadata for 1:1 Hardware Viewer cross-probing.
"""

from __future__ import annotations

import sys
from pathlib import Path

from mathutils import Vector

from datums import MM

COMMON_DIR = Path(__file__).resolve().parent.parent / "common"
if str(COMMON_DIR) not in sys.path:
    sys.path.insert(0, str(COMMON_DIR))

from kicad_pcb_import import import_kicad_board_and_components


def _world_bbox_mm(obj):
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [round(v.x / MM, 3) for v in corners]
    ys = [round(v.y / MM, 3) for v in corners]
    zs = [round(v.z / MM, 3) for v in corners]
    return {
        "min_mm": [min(xs), min(ys), min(zs)],
        "max_mm": [max(xs), max(ys), max(zs)],
        "size_mm": [
            round(max(xs) - min(xs), 3),
            round(max(ys) - min(ys), 3),
            round(max(zs) - min(zs), 3),
        ],
    }


def _link_exclusively(obj, target_coll):
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    target_coll.objects.link(obj)


def build_pcb_and_ic_components(
    collections,
    mats,
    bridge,
    registry,
    manifest_entries,
    max_texture_width_px=896,
):
    """Import textured KiCad 10 Terminal V3 PCB + all 145 populated RefDes 3D components."""
    del bridge  # KiCad 10 GLB is the canonical ECAD source of truth (ADR-0014 / #273).

    imported = import_kicad_board_and_components(
        board_key="terminal",
        substrate_object_name="Terminal_Motherboard_Four_Layer_PCB",
        edge_mat=mats["pcb_black"],
        max_texture_width_px=max_texture_width_px,
    )

    substrate = imported["substrate"]
    pcb_coll = collections["Motherboard_PCB"]
    _link_exclusively(substrate, pcb_coll)
    registry[substrate.name] = substrate
    manifest_entries.append(
        {
            "object_name": substrate.name,
            "name": substrate.name,
            "designator": "PCB1",
            "verbose_name": "OwO Terminal S1-Audio V3 4-Layer Matte Black ENIG Motherboard",
            "mpn": "OWO-V3-PCB-4L-ENIG",
            "value_or_spec": '70.0x48.0x1.60 mm FR-4 Matte Black LPI + ENIG 2U" + White Silk',
            "subsystem": "OwO Terminal V3 PCB",
            "collection": pcb_coll.name,
            "category": "pcb_bare",
            "mount_side": "BOTH",
            "geometry_source": "kicad_glb",
            "source_file": "hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.kicad_pcb",
            "polygon_count": len(substrate.data.polygons),
            "bbox": _world_bbox_mm(substrate),
        }
    )

    for comp in imported["components"]:
        obj = comp["object"]
        coll = collections[comp["collection"]]
        _link_exclusively(obj, coll)
        registry[comp["object_name"]] = obj
        manifest_entries.append(
            {
                "object_name": comp["object_name"],
                "name": comp["object_name"],
                "designator": comp["refdes"],
                "verbose_name": comp["verbose_name"],
                "mpn": comp["mpn"],
                "value_or_spec": comp["value_or_spec"],
                "subsystem": comp["subsystem"],
                "collection": coll.name,
                "category": comp["category"],
                "mount_side": comp["mount_side"],
                "geometry_source": "kicad_glb",
                "source_file": "hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.kicad_pcb",
                "polygon_count": len(obj.data.polygons),
                "bbox": _world_bbox_mm(obj),
            }
        )
