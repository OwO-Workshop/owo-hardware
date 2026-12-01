"""Blowout & assembly state controllers for 2x1 OwO Pad (assembled, full blowout, PCB IC blowout)."""

import bpy
from mathutils import Vector

from pad_datums import MM

# Component groupings by explosion role
MECHANICAL_ONLY_NAMES = {
    "OwO_Pad_Aluminum_Top_Shell",
    "OwO_Pad_FR4_Switch_Plate",
    "OwO_Pad_Poron_Plate_Foam",
    "Keycap_Left",
    "Keycap_Center",
    "Keycap_Right",
    "Cherry_MX2A_G1NW_Switch_01",
    "Cherry_MX2A_G1NW_Switch_02",
    "Cherry_MX2A_G1NW_Switch_03",
    "OwO_Pad_Diffuser_Rim_Polycarbonate",
    "OwO_Pad_Weighted_Base_Brass",
    "OwO_Pad_Silicone_Desk_Foot",
    "Dock_Alignment_Magnet_Left_N52",
    "Dock_Alignment_Magnet_Right_N52",
    "Dock_Hall_Trigger_Magnet_N52",
    "Dock_Steel_Flux_Keeper_Plate_1018",
    "Base_Torx_Screw_M2_Front_Left",
    "Base_Torx_Screw_M2_Front_Right",
    "Base_Torx_Screw_M2_Rear_Left",
    "Base_Torx_Screw_M2_Rear_Right",
    "Keeper_Torx_Screw_M2_Left",
    "Keeper_Torx_Screw_M2_Right",
}

ACTIVE_IC_AND_CRYSTAL_NAMES = {
    "RP2040_Microcontroller",
    "GigaDevice_GD25Q16ESIGR_QSPI_Flash",
    "TPS2116DRLR_Dual_Power_Mux",
    "TS3USB221ARSER_USB_Data_Mux",
    "TPS7A2033PDBVR_System_3V3_LDO",
    "USBLC6_2SC6_USBC_ESD_Protection",
    "USBLC6_2SC6_Pogo_ESD_Protection",
    "SN74LV1T34DBVR_RGB_Level_Shifter",
    "Abracon_12MHz_RP2040_Crystal",
}

REAR_CONNECTOR_NAMES = {
    "GCT_USB4105_Standalone_USBC_Receptacle",
    "Mill_Max_399_Flat_Pogo_Target_Header",
}


def set_object_visible(obj, visible):
    """Toggle both viewport and render visibility on one Blender object."""
    obj.hide_viewport = not visible
    obj.hide_render = not visible


def set_nominal_offset_mm(obj, offset_xyz_mm, base_shift_xyz_mm=(0.0, 0.0, 0.0)):
    """Position `obj` at its stored nominal_location_mm + offset_xyz_mm + base_shift_xyz_mm."""
    nom = obj.get("nominal_location_mm")
    if nom is None:
        raise ValueError(f"Object {obj.name} missing 'nominal_location_mm' custom property")
    obj.location = Vector((
        (nom[0] + offset_xyz_mm[0] + base_shift_xyz_mm[0]) * MM,
        (nom[1] + offset_xyz_mm[1] + base_shift_xyz_mm[1]) * MM,
        (nom[2] + offset_xyz_mm[2] + base_shift_xyz_mm[2]) * MM,
    ))


def apply_pad_assembled(pad_scene, base_shift_xyz_mm=(0.0, 0.0, 0.0)):
    """Reset every OwO Pad component to exact 0.00 mm assembled ADR-0011 coordinates."""
    for obj in pad_scene["objects"].values():
        set_object_visible(obj, True)
        set_nominal_offset_mm(obj, (0.0, 0.0, 0.0), base_shift_xyz_mm=base_shift_xyz_mm)
    bpy.context.view_layer.update()


def _full_blowout_offset_for(name):
    """Return deterministic (dx, dy, dz) mm explosion offset for every OwO Pad component."""
    if name.startswith("Base_Torx_Screw_M2_"):
        return (0.0, 0.0, -14.0)
    if name == "OwO_Pad_Silicone_Desk_Foot":
        return (0.0, 0.0, 0.0)
    if name == "OwO_Pad_Weighted_Base_Brass":
        return (0.0, 0.0, 12.0)
    if name == "OwO_Pad_Diffuser_Rim_Polycarbonate":
        return (0.0, 0.0, 28.0)
    if name.startswith("Kailh_CPG151101S11_HotSwap_Socket_"):
        return (0.0, 0.0, 42.0)
    if name.startswith("SK6812MINI_E_PerKey_LED_"):
        return (0.0, 0.0, 48.0)
    if name == "OwO_Pad_Main_PCB_FR4_ENIG":
        return (0.0, 0.0, 56.0)
    if name.startswith("SK6812MINI_E_Underglow_LED_"):
        return (0.0, 0.0, 62.0)
    if "Cap_" in name or name.startswith("Resistor_"):
        return (0.0, 0.0, 68.0)
    if name in ACTIVE_IC_AND_CRYSTAL_NAMES:
        return (0.0, 0.0, 76.0)
    if name in REAR_CONNECTOR_NAMES:
        return (0.0, 14.0, 86.0)
    if name == "OwO_Pad_Poron_Plate_Foam":
        return (0.0, 0.0, 102.0)
    if name == "OwO_Pad_FR4_Switch_Plate":
        return (0.0, 0.0, 116.0)
    if name.startswith("Cherry_MX2A_G1NW_Switch_"):
        return (0.0, 0.0, 136.0)
    if name == "OwO_Pad_Aluminum_Top_Shell":
        return (0.0, 0.0, 166.0)
    if name in ("Dock_Alignment_Magnet_Left_N52", "Dock_Alignment_Magnet_Right_N52", "Dock_Hall_Trigger_Magnet_N52"):
        return (0.0, 16.0, 166.0)
    if name == "Dock_Steel_Flux_Keeper_Plate_1018":
        return (0.0, 28.0, 166.0)
    if name.startswith("Keeper_Torx_Screw_M2_"):
        return (0.0, 28.0, 158.0)
    if name.startswith("Keycap_"):
        return (0.0, 0.0, 188.0)
    raise KeyError(f"No full-blowout offset configured for Pad component: {name}")


def apply_pad_full_blowout(pad_scene, base_shift_xyz_mm=(0.0, 0.0, 0.0)):
    """Explode every OwO Pad mechanical and PCB component cleanly with zero overlapping AABBs."""
    for name, obj in pad_scene["objects"].items():
        set_object_visible(obj, True)
        set_nominal_offset_mm(obj, _full_blowout_offset_for(name), base_shift_xyz_mm=base_shift_xyz_mm)
    bpy.context.view_layer.update()


def _pcb_ic_blowout_offset_for(name):
    """Return deterministic (dx, dy, dz) mm explosion offset for focused PCB IC-level blowout."""
    if name.startswith("Kailh_CPG151101S11_HotSwap_Socket_"):
        return (0.0, 0.0, -14.0)
    if name.startswith("SK6812MINI_E_PerKey_LED_"):
        return (0.0, 0.0, -5.5)
    if name == "OwO_Pad_Main_PCB_FR4_ENIG":
        return (0.0, 0.0, 0.0)
    if name.startswith("SK6812MINI_E_Underglow_LED_"):
        return (0.0, 0.0, 5.0)
    if "Cap_" in name or name.startswith("Resistor_"):
        return (0.0, 0.0, 9.5)
    if name in ACTIVE_IC_AND_CRYSTAL_NAMES:
        return (0.0, 0.0, 15.0)
    if name in REAR_CONNECTOR_NAMES:
        return (0.0, 10.0, 18.0)
    return (0.0, 0.0, 0.0)


def apply_pad_pcb_ic_blowout(pad_scene, base_shift_xyz_mm=(0.0, 0.0, 0.0)):
    """Hide mechanical enclosure parts and explode every PCB IC, socket, LED, connector & passive."""
    for name, obj in pad_scene["objects"].items():
        if name in MECHANICAL_ONLY_NAMES:
            set_object_visible(obj, False)
            set_nominal_offset_mm(obj, (0.0, 0.0, 0.0), base_shift_xyz_mm=base_shift_xyz_mm)
        else:
            set_object_visible(obj, True)
            set_nominal_offset_mm(obj, _pcb_ic_blowout_offset_for(name), base_shift_xyz_mm=base_shift_xyz_mm)
    bpy.context.view_layer.update()
