"""KiCad 10 100%-BOM-parity PCB and 3D component importer for 2x1 OwO Pad (#273).

Replaces the legacy procedural PCB slab and hand-coded IC/passive boxes with:
  - The real KiCad 10 `OwO-Pad-2x1.kicad_pcb` substrate textured with baked
    Black & Gold PBR maps (Matte Black LPI + ENIG 2U" + White Silkscreen)
  - All 79/79 populated KiCad 10 RefDes 3D STEP/GLB components (`OwO_Pad_PCB_{RefDes}`)
    enriched with canonical BOM/schematic metadata for 1:1 Hardware Viewer cross-probing.
"""

from __future__ import annotations

import sys
from pathlib import Path

from pad_datums import (
    get_or_create_collection,
    register_component,
)

COMMON_DIR = Path(__file__).resolve().parent.parent / "common"
if str(COMMON_DIR) not in sys.path:
    sys.path.insert(0, str(COMMON_DIR))

from kicad_pcb_import import import_kicad_board_and_components


def build_pad_pcb_components(pad_root_coll, mats, registry, max_texture_width_px=1280):
    """Import textured KiCad 10 OwO Pad PCB + all 79 populated RefDes 3D components."""
    colls = {
        "Pad_PCB": get_or_create_collection("Pad_PCB", pad_root_coll),
        "Pad_ICs_And_Silicon": get_or_create_collection("Pad_ICs_And_Silicon", pad_root_coll),
        "Pad_Connectors_And_Sockets": get_or_create_collection("Pad_Connectors_And_Sockets", pad_root_coll),
        "Pad_LEDs_And_Passives": get_or_create_collection("Pad_LEDs_And_Passives", pad_root_coll),
    }

    imported = import_kicad_board_and_components(
        board_key="pad",
        substrate_object_name="OwO_Pad_Main_PCB_FR4_ENIG",
        edge_mat=mats["pcb_black"],
        max_texture_width_px=max_texture_width_px,
    )

    substrate = imported["substrate"]
    register_component(
        substrate,
        registry,
        colls["Pad_PCB"],
        "OWO-PAD-PCB-001",
        "pcb_bare",
        designator="PCB1",
        verbose_name="OwO Pad 4-Layer Matte Black ENIG Main PCB",
        value_or_spec='72.0 x 34.5 x 1.60 mm FR-4 Matte Black LPI + ENIG 2U" + White Silk (Z = 7.30-8.90 mm)',
        subsystem="OwO Pad PCB",
        extra_props={"mount_side": "BOTH", "geometry_source": "kicad_glb"},
    )

    for comp in imported["components"]:
        extra = {
            "mount_side": comp["mount_side"],
            "geometry_source": "kicad_glb",
        }
        if comp["category"] == "rgb_led_perkey":
            extra["emit_direction"] = "+Z"
        elif comp["category"] == "rgb_led_underglow":
            extra["emit_direction"] = "-Z"

        register_component(
            comp["object"],
            registry,
            colls[comp["collection"]],
            comp["mpn"],
            comp["category"],
            designator=comp["refdes"],
            verbose_name=comp["verbose_name"],
            value_or_spec=comp["value_or_spec"],
            subsystem=comp["subsystem"],
            extra_props=extra,
        )
