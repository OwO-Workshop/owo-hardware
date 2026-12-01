"""Automated headless Blender verification suite for OwO Pad & Docked System (#33).

Run inside Blender 5.2.1 LTS:
    /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \\
        --python hardware/blender/owo-pad/test_owo_pad_and_docked_scene.py
"""

import json
import os
import re
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Vector

THIS_DIR = Path(__file__).resolve().parent
DOCKED_DIR = THIS_DIR.parent / "docked"
for _p in (str(THIS_DIR), str(DOCKED_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

MM_PER_M = 1000.0
DEFAULT_BLENDER_NAME_RE = re.compile(r"^(Cube|Cylinder|Sphere|Plane|Cone|Empty|Mesh)(\.\d+)?$")

REQUIRED_PAD_COLLECTIONS = [
    "OwO_Pad",
    "Keycaps_And_Switches",
    "Enclosure_And_Plate",
    "Dock_Magnet_Assembly",
    "Plinth_And_Light_Bar",
    "Fasteners",
    "Pad_PCB",
    "Pad_ICs_And_Silicon",
    "Pad_Connectors_And_Sockets",
    "Pad_LEDs_And_Passives",
]

REQUIRED_PAD_MECHANICAL_OBJECTS = [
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
]

REQUIRED_PAD_PCB_OBJECTS = [
    "OwO_Pad_Main_PCB_FR4_ENIG",
    "RP2040_Microcontroller",
    "GigaDevice_GD25Q16ESIGR_QSPI_Flash",
    "TPS2116DRLR_Dual_Power_Mux",
    "TS3USB221ARSER_USB_Data_Mux",
    "TPS7A2033PDBVR_System_3V3_LDO",
    "USBLC6_2SC6_USBC_ESD_Protection",
    "USBLC6_2SC6_Pogo_ESD_Protection",
    "SN74LV1T34DBVR_RGB_Level_Shifter",
    "Kailh_CPG151101S11_HotSwap_Socket_01",
    "Kailh_CPG151101S11_HotSwap_Socket_02",
    "Kailh_CPG151101S11_HotSwap_Socket_03",
    "GCT_USB4105_Standalone_USBC_Receptacle",
    "Mill_Max_399_Flat_Pogo_Target_Header",
    "Abracon_12MHz_RP2040_Crystal",
    "SK6812MINI_E_PerKey_LED_01",
    "SK6812MINI_E_PerKey_LED_02",
    "SK6812MINI_E_PerKey_LED_03",
    "SK6812MINI_E_Underglow_LED_01",
    "SK6812MINI_E_Underglow_LED_02",
    "SK6812MINI_E_Underglow_LED_03",
    "SK6812MINI_E_Underglow_LED_04",
]


def world_bbox_mm(obj):
    """Return (min_xyz_mm, max_xyz_mm) in world coordinates."""
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [v.x * MM_PER_M for v in corners]
    ys = [v.y * MM_PER_M for v in corners]
    zs = [v.z * MM_PER_M for v in corners]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def combined_bbox_mm(objs):
    """Return combined world (min_xyz_mm, max_xyz_mm) across mesh objects."""
    mins_x, mins_y, mins_z = [], [], []
    maxs_x, maxs_y, maxs_z = [], [], []
    for obj in objs:
        if obj.type != "MESH" or obj.hide_viewport:
            continue
        bmin, bmax = world_bbox_mm(obj)
        mins_x.append(bmin[0])
        mins_y.append(bmin[1])
        mins_z.append(bmin[2])
        maxs_x.append(bmax[0])
        maxs_y.append(bmax[1])
        maxs_z.append(bmax[2])
    return (min(mins_x), min(mins_y), min(mins_z)), (max(maxs_x), max(maxs_y), max(maxs_z))


def bboxes_overlap(a_min, a_max, b_min, b_max, margin_mm=0.05):
    """Return True if two AABBs overlap by more than margin_mm on all 3 axes."""
    return (
        min(a_max[0], b_max[0]) - max(a_min[0], b_min[0]) > margin_mm
        and min(a_max[1], b_max[1]) - max(a_min[1], b_min[1]) > margin_mm
        and min(a_max[2], b_max[2]) - max(a_min[2], b_min[2]) > margin_mm
    )


def find_overlapping_pairs(objs, margin_mm=0.05):
    """Return list of (name_a, name_b) pairs whose visible world AABBs overlap."""
    visible = [o for o in objs if o.type == "MESH" and not o.hide_viewport]
    boxes = [(o.name, *world_bbox_mm(o)) for o in visible]
    overlaps = []
    for i in range(len(boxes)):
        name_a, min_a, max_a = boxes[i]
        for j in range(i + 1, len(boxes)):
            name_b, min_b, max_b = boxes[j]
            if bboxes_overlap(min_a, max_a, min_b, max_b, margin_mm=margin_mm):
                overlaps.append((name_a, name_b))
    return overlaps


def assert_close(actual, expected, tol, label):
    if abs(actual - expected) > tol:
        raise AssertionError(
            f"{label}: expected {expected:.3f} +/- {tol:.3f} mm, got {actual:.3f} mm"
        )


def test_pad_named_components_and_dimensions():
    from build_owo_pad import build_owo_pad_scene, export_component_manifest

    bpy.ops.wm.read_factory_settings(use_empty=True)
    pad_scene = build_owo_pad_scene()
    bpy.context.view_layer.update()

    # 1. Clean collection hierarchy
    for coll_name in REQUIRED_PAD_COLLECTIONS:
        if coll_name not in bpy.data.collections:
            raise AssertionError(f"Missing required collection: {coll_name}")

    # 2. Every required mechanical + PCB component exists as an individual mesh
    all_required = REQUIRED_PAD_MECHANICAL_OBJECTS + REQUIRED_PAD_PCB_OBJECTS
    for obj_name in all_required:
        obj = bpy.data.objects.get(obj_name)
        if obj is None:
            raise AssertionError(f"Missing required component object: {obj_name}")
        if obj.type != "MESH":
            raise AssertionError(f"Component {obj_name} must be MESH, got {obj.type}")
        if len(obj.data.vertices) < 8:
            raise AssertionError(f"Component {obj_name} has degenerate mesh ({len(obj.data.vertices)} verts)")

    # 3. Zero default unnamed Blender meshes (Cube.001, etc.)
    bad_names = [o.name for o in bpy.data.objects if DEFAULT_BLENDER_NAME_RE.match(o.name)]
    if bad_names:
        raise AssertionError(f"Found unnamed default Blender objects: {bad_names}")

    # 4. Individual 0603/0805 passive arrays present (>= 18 distinct passive objects)
    passive_objs = [
        o for o in bpy.data.collections["Pad_LEDs_And_Passives"].objects
        if o.type == "MESH" and ("Cap_" in o.name or "Resistor_" in o.name)
    ]
    if len(passive_objs) < 18:
        raise AssertionError(f"Expected >= 18 individual 0603/0805 passive objects, got {len(passive_objs)}")

    # 5. Exact Pad shell envelope: 78.0 x 40.0 x 20.0 mm (Z from 0.0 desk to 20.0 shell top)
    shell = bpy.data.objects["OwO_Pad_Aluminum_Top_Shell"]
    s_min, s_max = world_bbox_mm(shell)
    assert_close(s_max[0] - s_min[0], 78.0, 0.10, "Pad shell width X")
    assert_close(s_max[1] - s_min[1], 40.0, 0.10, "Pad shell depth Y")
    assert_close(s_min[1], -40.0, 0.10, "Pad shell Y min")
    assert_close(s_max[1], 0.0, 0.10, "Pad shell Y max")
    assert_close(s_min[2], 6.70, 0.05, "Pad shell Z min")
    assert_close(s_max[2], 20.00, 0.05, "Pad shell Z max")

    # 6. Desk foot + Brass base + Coplanar Diffuser Rim Z-stack
    foot_min, foot_max = world_bbox_mm(bpy.data.objects["OwO_Pad_Silicone_Desk_Foot"])
    assert_close(foot_min[2], 0.00, 0.02, "Pad silicone foot Z min")

    brass_min, brass_max = world_bbox_mm(bpy.data.objects["OwO_Pad_Weighted_Base_Brass"])
    assert_close(brass_min[2], 1.00, 0.05, "Pad brass skirt Z min")
    assert_close(brass_max[0] - brass_min[0], 78.0, 0.10, "Pad brass width X")
    assert_close(brass_max[1] - brass_min[1], 40.0, 0.10, "Pad brass depth Y")

    diff_min, diff_max = world_bbox_mm(bpy.data.objects["OwO_Pad_Diffuser_Rim_Polycarbonate"])
    assert_close(diff_min[2], 4.50, 0.02, "Pad Diffuser Rim Z min")
    assert_close(diff_max[2], 6.70, 0.02, "Pad Diffuser Rim Z max")

    # 7. XDA PBT keycaps top height strictly in 28.6..29.0 mm at Y_keys = -22.5 mm
    for kc_name, exp_x in (("Keycap_Left", -19.05), ("Keycap_Center", 0.0), ("Keycap_Right", 19.05)):
        k_min, k_max = world_bbox_mm(bpy.data.objects[kc_name])
        cx = 0.5 * (k_min[0] + k_max[0])
        cy = 0.5 * (k_min[1] + k_max[1])
        assert_close(cx, exp_x, 0.10, f"{kc_name} X center")
        assert_close(cy, -22.50, 0.10, f"{kc_name} Y center")
        if not (28.60 <= k_max[2] <= 29.00):
            raise AssertionError(f"{kc_name} Z top {k_max[2]:.3f} mm outside locked [28.60, 29.00] mm")

    # 8. Co-leveled Pad PCB Z = 7.30..8.90 mm (72.0 x 34.5 mm)
    pcb_min, pcb_max = world_bbox_mm(bpy.data.objects["OwO_Pad_Main_PCB_FR4_ENIG"])
    assert_close(pcb_max[0] - pcb_min[0], 72.0, 0.10, "Pad PCB width X")
    assert_close(pcb_max[1] - pcb_min[1], 34.5, 0.10, "Pad PCB depth Y")
    assert_close(pcb_min[2], 7.30, 0.02, "Pad PCB Z min")
    assert_close(pcb_max[2], 8.90, 0.02, "Pad PCB Z max")

    # 9. Standalone rear USB-C at X = -27.5 mm, Z = 10.0 mm
    usbc_obj = bpy.data.objects["GCT_USB4105_Standalone_USBC_Receptacle"]
    assert_close(usbc_obj.location.x * MM_PER_M, -27.50, 0.05, "Pad USB-C X")
    assert_close(usbc_obj.location.z * MM_PER_M, 10.00, 0.05, "Pad USB-C Z")

    # 10. Mill-Max 399 pogo target header at Z_pogo = 11.44 mm
    pogo_obj = bpy.data.objects["Mill_Max_399_Flat_Pogo_Target_Header"]
    assert_close(pogo_obj.location.x * MM_PER_M, 0.00, 0.05, "Pad Pogo X")
    assert_close(pogo_obj.location.z * MM_PER_M, 11.44, 0.05, "Pad Pogo Z")

    # 11. 7x Dual-side SK6812MINI-E (3 bottom +Z per-key + 4 top -Z underglow)
    per_key_leds = [bpy.data.objects[f"SK6812MINI_E_PerKey_LED_0{i}"] for i in (1, 2, 3)]
    underglow_leds = [bpy.data.objects[f"SK6812MINI_E_Underglow_LED_0{i}"] for i in (1, 2, 3, 4)]
    for led in per_key_leds:
        if led.get("mount_side") != "BOTTOM" or led.get("emit_direction") != "+Z":
            raise AssertionError(f"{led.name} must be BOTTOM / +Z, got {led.get('mount_side')}/{led.get('emit_direction')}")
    for led in underglow_leds:
        if led.get("mount_side") != "TOP" or led.get("emit_direction") != "-Z":
            raise AssertionError(f"{led.name} must be TOP / -Z, got {led.get('mount_side')}/{led.get('emit_direction')}")

    # 12. Manifest export verifies every component
    scratch_root = Path("/Volumes/Tabletop/.tmp/owo-terminal/33-blender-pad-docked")
    scratch_root.mkdir(parents=True, exist_ok=True)
    manifest_path = scratch_root / "test_pad_manifest.json"
    manifest = export_component_manifest(pad_scene, manifest_path)
    if manifest["total_component_count"] < len(all_required) + 18:
        raise AssertionError(f"Manifest component count too low: {manifest['total_component_count']}")
    loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
    if loaded["total_component_count"] != manifest["total_component_count"]:
        raise AssertionError("Manifest JSON round-trip mismatch")
    manifest_path.unlink(missing_ok=True)
    print(f"[PASS] test_pad_named_components_and_dimensions ({manifest['total_component_count']} components)")


def test_pad_blowouts_zero_overlap():
    from blowout_pad import apply_pad_assembled, apply_pad_full_blowout, apply_pad_pcb_ic_blowout
    from build_owo_pad import build_owo_pad_scene

    bpy.ops.wm.read_factory_settings(use_empty=True)
    pad_scene = build_owo_pad_scene()
    all_objs = list(pad_scene["objects"].values())

    # Full Pad blowout (mechanical + PCB components)
    apply_pad_full_blowout(pad_scene)
    bpy.context.view_layer.update()
    overlaps_full = find_overlapping_pairs(all_objs, margin_mm=0.05)
    if overlaps_full:
        raise AssertionError(f"Pad full blowout has overlapping AABBs ({len(overlaps_full)}): {overlaps_full[:8]}")

    # Focused Pad PCB IC-level blowout
    apply_pad_pcb_ic_blowout(pad_scene)
    bpy.context.view_layer.update()
    overlaps_pcb = find_overlapping_pairs(all_objs, margin_mm=0.05)
    if overlaps_pcb:
        raise AssertionError(f"Pad PCB IC blowout has overlapping AABBs ({len(overlaps_pcb)}): {overlaps_pcb[:8]}")

    # Reset back to assembled restores exact shell Z = 6.70..20.00
    apply_pad_assembled(pad_scene)
    bpy.context.view_layer.update()
    s_min, s_max = world_bbox_mm(bpy.data.objects["OwO_Pad_Aluminum_Top_Shell"])
    assert_close(s_min[2], 6.70, 0.02, "Reset Pad shell Z min")
    assert_close(s_max[2], 20.00, 0.02, "Reset Pad shell Z max")
    print("[PASS] test_pad_blowouts_zero_overlap (0 overlaps in full & PCB IC blowout)")


def test_docked_system_envelope_coplanar_and_blowout():
    from build_docked_system import (
        apply_docked_assembled,
        apply_docked_system_blowout,
        build_docked_system_scene,
    )

    bpy.ops.wm.read_factory_settings(use_empty=True)
    docked = build_docked_system_scene()
    apply_docked_assembled(docked)
    bpy.context.view_layer.update()

    # Overall exterior footprint across Terminal + Pad shells/bases: 78.0 x 107.0 x 50.0 mm
    exterior_objs = [
        docked["pad"]["objects"]["OwO_Pad_Aluminum_Top_Shell"],
        docked["pad"]["objects"]["OwO_Pad_Weighted_Base_Brass"],
        docked["pad"]["objects"]["OwO_Pad_Silicone_Desk_Foot"],
        docked["terminal"]["shell"],
        docked["terminal"]["brass"],
        docked["terminal"]["foot"],
    ]
    d_min, d_max = combined_bbox_mm(exterior_objs)
    assert_close(d_max[0] - d_min[0], 78.0, 0.15, "Docked system width X")
    assert_close(d_max[1] - d_min[1], 107.0, 0.15, "Docked system depth Y")
    assert_close(d_min[1], -40.0, 0.15, "Docked system Y min (Pad front)")
    assert_close(d_max[1], 67.0, 0.15, "Docked system Y max (Terminal rear)")
    assert_close(d_min[2], 0.0, 0.05, "Docked system Z min (desk)")
    assert_close(d_max[2], 50.0, 0.15, "Docked system Z max (Terminal crown)")

    # Laser-level 0.00 mm coplanar Diffuser Rim Z-step
    pad_dmin, pad_dmax = world_bbox_mm(docked["pad"]["objects"]["OwO_Pad_Diffuser_Rim_Polycarbonate"])
    term_dmin, term_dmax = world_bbox_mm(docked["terminal"]["diffuser"])
    assert_close(pad_dmin[2] - term_dmin[2], 0.00, 0.02, "Coplanar Diffuser Rim Z_min step")
    assert_close(pad_dmax[2] - term_dmax[2], 0.00, 0.02, "Coplanar Diffuser Rim Z_max step")
    assert_close(term_dmin[2], 4.50, 0.02, "Terminal Diffuser Rim Z min")
    assert_close(term_dmax[2], 6.70, 0.02, "Terminal Diffuser Rim Z max")

    # Aligned Z_pogo = 11.44 mm across both units
    pad_pogo_z = docked["pad"]["objects"]["Mill_Max_399_Flat_Pogo_Target_Header"].location.z * MM_PER_M
    term_pogo_z = docked["terminal"]["pogo_z_mm"]
    assert_close(pad_pogo_z - term_pogo_z, 0.00, 0.02, "Docked Z_pogo alignment")

    # Docked System blowout cleanly separates ALL objects with zero overlaps
    apply_docked_system_blowout(docked)
    bpy.context.view_layer.update()
    all_docked_objs = list(docked["pad"]["objects"].values()) + list(docked["terminal"]["objects"].values())
    overlaps = find_overlapping_pairs(all_docked_objs, margin_mm=0.05)
    if overlaps:
        raise AssertionError(f"Docked system blowout has overlapping AABBs ({len(overlaps)}): {overlaps[:8]}")

    print("[PASS] test_docked_system_envelope_coplanar_and_blowout (78x107x50 mm, 0.00 mm step, 0 overlaps)")


def test_fusion_obj_override_bridge():
    from build_owo_pad import build_owo_pad_scene
    from fusion_import_bridge import apply_fusion_overrides

    bpy.ops.wm.read_factory_settings(use_empty=True)
    pad_scene = build_owo_pad_scene()
    target_name = "RP2040_Microcontroller"
    target_obj = bpy.data.objects[target_name]
    orig_vert_count = len(target_obj.data.vertices)
    orig_loc = target_obj.location.copy()

    # Write a real miniature Fusion-style .obj fixture (12-vertex octagonal prism in mm)
    scratch_root = Path("/Volumes/Tabletop/.tmp/owo-terminal/33-blender-pad-docked")
    scratch_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(scratch_root), prefix="fusion_bridge_test_") as tmp_dir:
        obj_path = Path(tmp_dir) / f"{target_name}.obj"
        obj_path.write_text(
            "\n".join([
                "# Fusion 360 test export (millimeters, Z-up)",
                "o RP2040_FusionBody",
                "v -3.5 -3.5 0.0",
                "v  3.5 -3.5 0.0",
                "v  3.5  3.5 0.0",
                "v -3.5  3.5 0.0",
                "v -3.5 -3.5 0.85",
                "v  3.5 -3.5 0.85",
                "v  3.5  3.5 0.85",
                "v -3.5  3.5 0.85",
                "f 1 4 3 2",
                "f 5 6 7 8",
                "f 1 2 6 5",
                "f 2 3 7 6",
                "f 3 4 8 7",
                "f 4 1 5 8",
            ]) + "\n",
            encoding="utf-8",
        )

        replaced = apply_fusion_overrides(
            pad_scene["objects"],
            exports_dir=Path(tmp_dir),
            source_unit_scale=0.001,
        )
        if target_name not in replaced:
            raise AssertionError(f"Expected {target_name} in replaced list, got {replaced}")

        updated_obj = bpy.data.objects[target_name]
        if len(updated_obj.data.vertices) != 8:
            raise AssertionError(
                f"Expected imported 8-vert Fusion .obj mesh (was {orig_vert_count}), got {len(updated_obj.data.vertices)}"
            )
        if (updated_obj.location - orig_loc).length > 1e-6:
            raise AssertionError("Fusion override altered object world location unexpectedly")
        if len(updated_obj.data.materials) == 0:
            raise AssertionError("Fusion override lost calibrated PBR material binding")
        if updated_obj.get("geometry_source") != "fusion_override":
            raise AssertionError("Fusion override missing geometry_source='fusion_override' metadata")

    print("[PASS] test_fusion_obj_override_bridge (real .obj replaced mesh & preserved name/material/transform)")


def test_glb_component_exports():
    from build_docked_system import apply_docked_assembled, build_docked_system_scene
    from build_owo_pad import export_scene_glb

    bpy.ops.wm.read_factory_settings(use_empty=True)
    docked = build_docked_system_scene()
    apply_docked_assembled(docked)

    scratch_root = Path("/Volumes/Tabletop/.tmp/owo-terminal/33-blender-pad-docked")
    scratch_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(scratch_root), prefix="glb_export_test_") as tmp_dir:
        pad_glb = Path(tmp_dir) / "pad.glb"
        docked_glb = Path(tmp_dir) / "docked.glb"
        export_scene_glb(docked["pad"]["objects"].values(), pad_glb)
        all_objs = list(docked["pad"]["objects"].values()) + list(docked["terminal"]["objects"].values())
        export_scene_glb(all_objs, docked_glb)

        for path, min_bytes in ((pad_glb, 10_000), (docked_glb, 20_000)):
            if not path.is_file():
                raise AssertionError(f"Expected GLB export missing: {path}")
            data = path.read_bytes()
            if len(data) < min_bytes:
                raise AssertionError(f"GLB export {path.name} unexpectedly small: {len(data)} bytes")
            if data[:4] != b"glTF":
                raise AssertionError(f"GLB export {path.name} missing glTF magic header")
    print("[PASS] test_glb_component_exports (valid binary glTF for Pad & Docked System)")


def main():
    tests = [
        test_pad_named_components_and_dimensions,
        test_pad_blowouts_zero_overlap,
        test_docked_system_envelope_coplanar_and_blowout,
        test_fusion_obj_override_bridge,
        test_glb_component_exports,
    ]
    for fn in tests:
        fn()
    print(f"ALL {len(tests)} BLENDER VERIFICATION TESTS PASSED!")


if __name__ == "__main__":
    main()
