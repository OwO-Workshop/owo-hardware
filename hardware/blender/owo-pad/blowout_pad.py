"""Category-driven blowout & assembly controllers for 2x1 OwO Pad (assembled, full blowout, PCB IC blowout)."""

import bpy
from mathutils import Vector

from pad_datums import MM

# Deterministic (dx, dy, dz) mm offsets keyed directly by `obj["bom_category"]`
FULL_BLOWOUT_OFFSETS_MM = {
    "base_fastener": (0.0, 0.0, -14.0),
    "silicone_foot": (0.0, 0.0, 0.0),
    "weighted_base": (0.0, 0.0, 12.0),
    "diffuser_rim": (0.0, 0.0, 28.0),
    "hotswap_socket": (0.0, 0.0, 42.0),
    "passive_capacitor_bottom": (0.0, 0.0, 46.5),
    "passive_resistor_bottom": (0.0, 0.0, 46.5),
    "esd_diode_bottom": (0.0, 0.0, 46.5),
    "rgb_led_perkey": (0.0, 0.0, 50.0),
    "pcb_bare": (0.0, 0.0, 58.0),
    "rgb_led_underglow": (0.0, 0.0, 64.0),
    "passive_capacitor": (0.0, 0.0, 70.0),
    "passive_resistor": (0.0, 0.0, 70.0),
    "active_ic": (0.0, 0.0, 78.0),
    "crystal": (0.0, 0.0, 78.0),
    "rear_connector": (0.0, 14.0, 88.0),
    "acoustic_foam": (0.0, 0.0, 104.0),
    "switch_plate": (0.0, 0.0, 118.0),
    "mechanical_switch": (0.0, 0.0, 138.0),
    "cnc_enclosure": (0.0, 0.0, 168.0),
    "dock_magnet": (0.0, 16.0, 168.0),
    "steel_flux_keeper": (0.0, 28.0, 168.0),
    "keeper_fastener": (0.0, 28.0, 160.0),
    "keycap": (0.0, 0.0, 190.0),
}

PCB_IC_BLOWOUT_OFFSETS_MM = {
    "hotswap_socket": (0.0, 0.0, -14.0),
    "passive_capacitor_bottom": (0.0, 0.0, -9.5),
    "passive_resistor_bottom": (0.0, 0.0, -9.5),
    "esd_diode_bottom": (0.0, 0.0, -9.5),
    "rgb_led_perkey": (0.0, 0.0, -5.5),
    "pcb_bare": (0.0, 0.0, 0.0),
    "rgb_led_underglow": (0.0, 0.0, 5.0),
    "passive_capacitor": (0.0, 0.0, 9.5),
    "passive_resistor": (0.0, 0.0, 9.5),
    "active_ic": (0.0, 0.0, 15.0),
    "crystal": (0.0, 0.0, 15.0),
    "rear_connector": (0.0, 10.0, 18.0),
}


def set_object_visible(obj, visible):
    """Toggle both viewport and render visibility on one Blender object."""
    obj.hide_viewport = not visible
    obj.hide_render = not visible


def set_nominal_offset_mm(obj, offset_xyz_mm, base_shift_xyz_mm=(0.0, 0.0, 0.0)):
    """Position `obj` at its stored nominal_location_mm + offset_xyz_mm + base_shift_xyz_mm."""
    nominal = obj.get("nominal_location_mm")
    if nominal is None:
        raise ValueError(f"Object '{obj.name}' missing 'nominal_location_mm' custom property")
    obj.location = Vector((
        (nominal[0] + offset_xyz_mm[0] + base_shift_xyz_mm[0]) * MM,
        (nominal[1] + offset_xyz_mm[1] + base_shift_xyz_mm[1]) * MM,
        (nominal[2] + offset_xyz_mm[2] + base_shift_xyz_mm[2]) * MM,
    ))


def apply_pad_assembled(pad_scene, base_shift_xyz_mm=(0.0, 0.0, 0.0)):
    """Reset every OwO Pad component to exact 0.00 mm assembled coordinates."""
    for obj in pad_scene["objects"].values():
        set_object_visible(obj, True)
        set_nominal_offset_mm(obj, (0.0, 0.0, 0.0), base_shift_xyz_mm=base_shift_xyz_mm)
    bpy.context.view_layer.update()


def apply_pad_full_blowout(pad_scene, base_shift_xyz_mm=(0.0, 0.0, 0.0)):
    """Explode every OwO Pad mechanical and PCB component cleanly with zero overlapping AABBs."""
    for name, obj in pad_scene["objects"].items():
        category = str(obj.get("bom_category", ""))
        if category not in FULL_BLOWOUT_OFFSETS_MM:
            raise KeyError(f"No full-blowout offset configured for Pad component '{name}' (category='{category}')")
        set_object_visible(obj, True)
        set_nominal_offset_mm(obj, FULL_BLOWOUT_OFFSETS_MM[category], base_shift_xyz_mm=base_shift_xyz_mm)
    bpy.context.view_layer.update()


def apply_pad_pcb_ic_blowout(pad_scene, base_shift_xyz_mm=(0.0, 0.0, 0.0)):
    """Hide mechanical enclosure parts and explode every PCB IC, socket, LED, connector & passive."""
    for name, obj in pad_scene["objects"].items():
        category = str(obj.get("bom_category", ""))
        if category in PCB_IC_BLOWOUT_OFFSETS_MM:
            set_object_visible(obj, True)
            set_nominal_offset_mm(obj, PCB_IC_BLOWOUT_OFFSETS_MM[category], base_shift_xyz_mm=base_shift_xyz_mm)
        elif category in FULL_BLOWOUT_OFFSETS_MM:
            set_object_visible(obj, False)
            set_nominal_offset_mm(obj, (0.0, 0.0, 0.0), base_shift_xyz_mm=base_shift_xyz_mm)
        else:
            raise KeyError(f"Unknown Pad component category '{category}' on '{name}'")
    bpy.context.view_layer.update()
