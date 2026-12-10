"""Deterministic scene layout & explosion controller for OwO Terminal S1-Audio (V3).

Supports four clean modes without modifying underlying mesh geometry:
  - assembled:       1:1 ADR-0011 78.0 x 67.0 x 50.0 mm closed assembly
  - cutaway:         Assembled datums with translucent X-ray aluminum top shell
  - full_blowout:    Explodes every enclosure, plinth, display, rear-audio, dock-magnet,
                     fastener, AND every single PCB IC/connector/LED/passive with zero overlaps
  - pcb_ic_blowout:  Isolates the 70.0 x 48.0 mm motherboard and floats every board-level
                     component cleanly upward/downward off the bare PCB with zero overlaps
"""

from mathutils import Vector

from datums import COLLECTION_NAMES, MM, RAMP_NORMAL

VALID_MODES = ("assembled", "cutaway", "full_blowout", "pcb_ic_blowout")

PCB_GROUP_COLLECTIONS = {
    "Motherboard_PCB",
    "Motherboard_ICs_And_Silicon",
    "Motherboard_Connectors",
    "Motherboard_LEDs_And_Passives",
}

KNOWN_COLLECTIONS = set(COLLECTION_NAMES)
BASE_ORIGIN_PROP = "owo_assembled_location_m"

# Shared explosion datums (consumed by render_views.py guide rods and manifest export)
FULL_BLOWOUT_SHELL_DZ_MM = 108.0
FULL_BLOWOUT_PCB_DZ_MM = 44.0
FULL_BLOWOUT_DISPLAY_MAX_NORMAL_MM = 131.0
CONNECTOR_EXPLODE_DZ_MM = 18.0


def capture_assembled_origins(registry):
    """Record each component's assembled world origin once as an ID property."""
    for obj in registry.values():
        if BASE_ORIGIN_PROP not in obj:
            obj[BASE_ORIGIN_PROP] = [float(obj.location.x), float(obj.location.y), float(obj.location.z)]


def get_assembled_location_m(obj):
    """Return the recorded assembled world location (meters) of obj."""
    raw = obj.get(BASE_ORIGIN_PROP)
    if raw is not None:
        return Vector((float(raw[0]), float(raw[1]), float(raw[2])))
    return obj.location.copy()


def _set_offset_mm(obj, delta_mm):
    base = get_assembled_location_m(obj)
    obj.location = base + Vector((delta_mm[0] * MM, delta_mm[1] * MM, delta_mm[2] * MM))


def _set_visible(obj, visible):
    obj.hide_viewport = not visible
    obj.hide_render = not visible


def _collection_name_of(obj):
    for coll in obj.users_collection:
        if coll.name in KNOWN_COLLECTIONS:
            return coll.name
    return obj.users_collection[0].name if obj.users_collection else ""


def _board_component_blowout_delta_mm(name, coll_name, pcb_z_offset_mm, full_mode=False):
    """Compute collision-free explosion offset (mm) for a board-level component."""
    if coll_name == "Motherboard_PCB":
        return (0.0, 0.0, pcb_z_offset_mm)

    if name.startswith("SK6812MINI_E_") or name in (
        "OwO_Terminal_V3_PCB_D1",
        "OwO_Terminal_V3_PCB_D2",
        "OwO_Terminal_V3_PCB_D3",
        "OwO_Terminal_V3_PCB_D4",
        "OwO_Terminal_V3_PCB_D5",
        "OwO_Terminal_V3_PCB_D6",
    ):
        return (0.0, 0.0, pcb_z_offset_mm - (10.0 if full_mode else 12.0))

    if coll_name == "Motherboard_LEDs_And_Passives":
        return (0.0, 0.0, pcb_z_offset_mm + (9.0 if full_mode else 10.0))

    if coll_name == "Motherboard_Connectors":
        if name in ("Mill_Max_829_Spring_Pogo_Header", "OwO_Terminal_V3_PCB_J3"):
            return (0.0, -5.0, pcb_z_offset_mm + CONNECTOR_EXPLODE_DZ_MM)
        if name.startswith("GCT_USB4105_") or name in ("OwO_Terminal_V3_PCB_J1", "OwO_Terminal_V3_PCB_J2"):
            return (0.0, +4.0, pcb_z_offset_mm + CONNECTOR_EXPLODE_DZ_MM)
        if name in ("JST_SM02B_GHS_Speaker_Header", "OwO_Terminal_V3_PCB_J5"):
            return (+2.0, 0.0, pcb_z_offset_mm + CONNECTOR_EXPLODE_DZ_MM)
        return (0.0, 0.0, pcb_z_offset_mm + CONNECTOR_EXPLODE_DZ_MM)

    if name in ("ESP32_S3_WROOM_1_N16R8_Module", "OwO_Terminal_V3_PCB_U1"):
        return (0.0, 0.0, pcb_z_offset_mm + (29.0 if full_mode else 28.0))
    return (0.0, 0.0, pcb_z_offset_mm + (28.0 if full_mode else 26.0))


def _full_blowout_mechanical_delta_mm(name):
    """Compute generous, zero-overlap explosion offsets (mm) for mechanical/acoustic tiers."""
    shell_dz = FULL_BLOWOUT_SHELL_DZ_MM
    shell_vec = Vector((0.0, 0.0, shell_dz))

    table = {
        "Base_Torx_Screw_Front_Left": (0.0, 0.0, -28.0),
        "Base_Torx_Screw_Front_Right": (0.0, 0.0, -28.0),
        "Base_Torx_Screw_Rear_Left": (0.0, 0.0, -28.0),
        "Base_Torx_Screw_Rear_Right": (0.0, 0.0, -28.0),
        "Recessed_Silicone_Desk_Foot_Pad": (0.0, 0.0, -13.0),
        "CNC_Brass_Weighted_Base": (0.0, 0.0, 0.0),
        "Smoky_Polycarbonate_Diffuser_Rim": (0.0, 0.0, 18.0),
        "CNC_Aluminum_Top_Shell": (0.0, 0.0, shell_dz),
        "Dock_N52_Magnet_Left": (0.0, -22.0, shell_dz),
        "Dock_N52_Magnet_Right": (0.0, -22.0, shell_dz),
        "Dock_1018_Steel_Bolted_L_Flange_Keeper": (0.0, -38.0, shell_dz),
        "Keeper_Torx_Screw_Left": (0.0, -38.0, shell_dz - 14.0),
        "Keeper_Torx_Screw_Right": (0.0, -38.0, shell_dz - 14.0),
        "Speaker_JST_GH_Wire_Harness": (0.0, +24.0, shell_dz - 10.0),
        "Same_Sky_CES_693118_Rear_Speaker_Module": (0.0, +46.0, shell_dz),
        "Speaker_Poron_EPDM_Perimeter_Gasket": (0.0, +72.0, shell_dz),
        "AMOLED_45Pin_FPC_Flex_Tail": (0.0, 0.0, 80.0),
    }
    if name in table:
        return table[name]

    ramp_offsets = {
        "AMOLED_Poron_Backing_Cushion": 38.0,
        "BOE_B024JMV_AMOLED_Panel_Module": 69.0,
        "AMOLED_VHB_Perimeter_Gasket": 100.0,
        "BOE_B024JMV_AMOLED_Cover_Glass": FULL_BLOWOUT_DISPLAY_MAX_NORMAL_MM,
    }
    if name in ramp_offsets:
        offset = shell_vec + RAMP_NORMAL * ramp_offsets[name]
        return (offset.x, offset.y, offset.z)

    raise KeyError(f"No full_blowout offset registered for mechanical component: {name}")


def get_component_blowout_offsets_mm(name, obj):
    """Return dict of exact [dx, dy, dz] mm offsets for full_blowout and pcb_ic_blowout."""
    coll_name = _collection_name_of(obj)
    is_pcb_group = coll_name in PCB_GROUP_COLLECTIONS
    if is_pcb_group:
        full_delta = _board_component_blowout_delta_mm(
            name, coll_name, pcb_z_offset_mm=FULL_BLOWOUT_PCB_DZ_MM, full_mode=True
        )
        pcb_delta = _board_component_blowout_delta_mm(
            name, coll_name, pcb_z_offset_mm=0.0, full_mode=False
        )
    else:
        full_delta = _full_blowout_mechanical_delta_mm(name)
        pcb_delta = None
    return {
        "full_blowout_offset_mm": [round(val, 3) for val in full_delta],
        "pcb_ic_blowout_offset_mm": [round(val, 3) for val in pcb_delta] if pcb_delta is not None else None,
    }


def apply_scene_mode(registry, mode="assembled", mats=None):
    """Apply assembled, cutaway, full_blowout, or pcb_ic_blowout mode deterministically."""
    if mode not in VALID_MODES:
        raise ValueError(f"Unsupported mode '{mode}'. Expected one of {VALID_MODES}")

    capture_assembled_origins(registry)

    if mats is not None:
        shell_obj = registry.get("CNC_Aluminum_Top_Shell")
        if shell_obj is not None and shell_obj.data.materials:
            shell_obj.data.materials[0] = mats["al_xray"] if mode == "cutaway" else mats["al_black"]
        diff_obj = registry.get("Smoky_Polycarbonate_Diffuser_Rim")
        if diff_obj is not None and diff_obj.data.materials:
            diff_obj.data.materials[0] = mats["diffuser_glow"] if mode in ("assembled", "cutaway") else mats["diffuser"]

    for name, obj in registry.items():
        coll_name = _collection_name_of(obj)
        is_pcb_group = coll_name in PCB_GROUP_COLLECTIONS

        if mode in ("assembled", "cutaway"):
            _set_visible(obj, True)
            _set_offset_mm(obj, (0.0, 0.0, 0.0))
        elif mode == "full_blowout":
            _set_visible(obj, True)
            if is_pcb_group:
                delta = _board_component_blowout_delta_mm(
                    name, coll_name, pcb_z_offset_mm=FULL_BLOWOUT_PCB_DZ_MM, full_mode=True
                )
            else:
                delta = _full_blowout_mechanical_delta_mm(name)
            _set_offset_mm(obj, delta)
        elif mode == "pcb_ic_blowout":
            _set_visible(obj, is_pcb_group)
            if is_pcb_group:
                delta = _board_component_blowout_delta_mm(name, coll_name, pcb_z_offset_mm=0.0, full_mode=False)
                _set_offset_mm(obj, delta)
            else:
                _set_offset_mm(obj, (0.0, 0.0, 0.0))
