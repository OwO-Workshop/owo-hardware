"""Automated headless Blender verification suite for OwO Pad & Docked System (#33, ADR-0011 + ADR-0012).

Run inside Blender 5.2.1 LTS:
    /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \\
        --python-exit-code 1 --python hardware/blender/owo-pad/test_owo_pad_and_docked_scene.py
"""

import json
import re
import sys
import tempfile
from pathlib import Path
from unittest import mock

import bpy
from mathutils import Vector

THIS_DIR = Path(__file__).resolve().parent
DOCKED_DIR = THIS_DIR.parent / "docked"
for _p in (str(THIS_DIR), str(DOCKED_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from pad_datums import get_owo_temp_dir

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

REQUIRED_PCB_DESIGNATORS = (
    {"PCB1", "J1", "J2", "Y1"}
    | {f"U{i}" for i in range(1, 9)}
    | {f"SW{i}" for i in range(1, 4)}
    | {f"LED{i}" for i in range(1, 8)}
    | {f"R{i}" for i in range(1, 15)}
    | {f"C{i}" for i in range(1, 24)}
)


def world_bbox_mm(obj):
    """Return (min_xyz_mm, max_xyz_mm) in world coordinates (caller updates view_layer once)."""
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [v.x * MM_PER_M for v in corners]
    ys = [v.y * MM_PER_M for v in corners]
    zs = [v.z * MM_PER_M for v in corners]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def combined_bbox_mm(objs):
    """Return combined world (min_xyz_mm, max_xyz_mm) across visible mesh objects."""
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
    bpy.context.view_layer.update()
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
        raise AssertionError(f"{label}: expected {expected:.3f} +/- {tol:.3f} mm, got {actual:.3f} mm")


def test_pad_named_components_and_dimensions():
    from build_owo_pad import build_owo_pad_scene

    bpy.ops.wm.read_factory_settings(use_empty=True)
    pad_scene = build_owo_pad_scene()
    bpy.context.view_layer.update()

    for coll_name in REQUIRED_PAD_COLLECTIONS:
        if coll_name not in bpy.data.collections:
            raise AssertionError(f"Missing required collection: {coll_name}")

    # ADR-0012: Hall trigger magnet MUST be removed
    if "Dock_Hall_Trigger_Magnet_N52" in bpy.data.objects:
        raise AssertionError("ADR-0012 violation: Dock_Hall_Trigger_Magnet_N52 must be removed")

    all_required = REQUIRED_PAD_MECHANICAL_OBJECTS + REQUIRED_PAD_PCB_OBJECTS
    for obj_name in all_required:
        obj = bpy.data.objects.get(obj_name)
        if obj is None or obj.type != "MESH" or len(obj.data.vertices) < 8:
            raise AssertionError(f"Missing or invalid required component object: {obj_name}")

    bad_names = [o.name for o in bpy.data.objects if DEFAULT_BLENDER_NAME_RE.match(o.name)]
    if bad_names:
        raise AssertionError(f"Found unnamed default Blender objects: {bad_names}")

    # ADR-0012 5-pin Mill-Max 399-10-105-10-008000 verification
    pogo_obj = bpy.data.objects["Mill_Max_399_Flat_Pogo_Target_Header"]
    if pogo_obj.get("bom_mpn") != "399-10-105-10-008000" or pogo_obj.get("pin_count") != 5:
        raise AssertionError(f"Expected 5-pin 399-10-105-10-008000, got {pogo_obj.get('bom_mpn')} / {pogo_obj.get('pin_count')}")
    pogo_min, pogo_max = world_bbox_mm(pogo_obj)
    assert_close(pogo_max[0] - pogo_min[0], 12.70, 0.15, "5-pin Mill-Max 399 width X")
    assert_close(pogo_obj.location.z * MM_PER_M, 11.44, 0.05, "Pad Pogo Z_pogo")

    # Exact Pad shell envelope: 78.0 x 40.0 x 20.0 mm
    s_min, s_max = world_bbox_mm(bpy.data.objects["OwO_Pad_Aluminum_Top_Shell"])
    assert_close(s_max[0] - s_min[0], 78.0, 0.10, "Pad shell width X")
    assert_close(s_max[1] - s_min[1], 40.0, 0.10, "Pad shell depth Y")
    assert_close(s_min[1], -40.0, 0.10, "Pad shell Y min")
    assert_close(s_max[1], 0.0, 0.10, "Pad shell Y max")
    assert_close(s_min[2], 6.70, 0.05, "Pad shell Z min")
    assert_close(s_max[2], 20.00, 0.05, "Pad shell Z max")

    # Coplanar plinth Z-stack
    foot_min, _ = world_bbox_mm(bpy.data.objects["OwO_Pad_Silicone_Desk_Foot"])
    assert_close(foot_min[2], 0.00, 0.02, "Pad silicone foot Z min")
    brass_min, brass_max = world_bbox_mm(bpy.data.objects["OwO_Pad_Weighted_Base_Brass"])
    assert_close(brass_min[2], 1.00, 0.05, "Pad brass skirt Z min")
    assert_close(brass_max[0] - brass_min[0], 78.0, 0.10, "Pad brass width X")
    diff_min, diff_max = world_bbox_mm(bpy.data.objects["OwO_Pad_Diffuser_Rim_Polycarbonate"])
    assert_close(diff_min[2], 4.50, 0.02, "Pad Diffuser Rim Z min")
    assert_close(diff_max[2], 6.70, 0.02, "Pad Diffuser Rim Z max")

    # XDA PBT keycaps top height in [28.60, 29.00] mm at Y_keys = -22.5 mm
    for kc_name, exp_x in (("Keycap_Left", -19.05), ("Keycap_Center", 0.0), ("Keycap_Right", 19.05)):
        k_min, k_max = world_bbox_mm(bpy.data.objects[kc_name])
        assert_close(0.5 * (k_min[0] + k_max[0]), exp_x, 0.10, f"{kc_name} X center")
        assert_close(0.5 * (k_min[1] + k_max[1]), -22.50, 0.10, f"{kc_name} Y center")
        if not (28.60 <= k_max[2] <= 29.00):
            raise AssertionError(f"{kc_name} Z top {k_max[2]:.3f} mm outside [28.60, 29.00] mm")

    # Co-leveled Pad PCB Z = 7.30..8.90 mm (72.0 x 34.5 mm)
    pcb_min, pcb_max = world_bbox_mm(bpy.data.objects["OwO_Pad_Main_PCB_FR4_ENIG"])
    assert_close(pcb_max[0] - pcb_min[0], 72.0, 0.10, "Pad PCB width X")
    assert_close(pcb_max[1] - pcb_min[1], 34.5, 0.10, "Pad PCB depth Y")
    assert_close(pcb_min[2], 7.30, 0.02, "Pad PCB Z min")
    assert_close(pcb_max[2], 8.90, 0.02, "Pad PCB Z max")

    # Standalone rear USB-C at X = -27.5 mm, Z = 10.0 mm
    usbc_obj = bpy.data.objects["GCT_USB4105_Standalone_USBC_Receptacle"]
    u_min, u_max = world_bbox_mm(usbc_obj)
    assert_close(0.5 * (u_min[0] + u_max[0]), -27.50, 0.10, "Pad USB-C bbox X center")
    assert_close(usbc_obj.location.z * MM_PER_M, 10.00, 0.05, "Pad USB-C Z centerline")
    assert_close(u_max[0] - u_min[0], 8.94, 0.15, "Pad USB-C shield width")

    # 7x Dual-side SK6812MINI-E (3 bottom +Z per-key + 4 top -Z underglow)
    for idx in (1, 2, 3):
        led = bpy.data.objects[f"SK6812MINI_E_PerKey_LED_0{idx}"]
        if led.get("mount_side") != "BOTTOM" or led.get("emit_direction") != "+Z":
            raise AssertionError(f"{led.name} mount/emit mismatch")
    for idx in (1, 2, 3, 4):
        led = bpy.data.objects[f"SK6812MINI_E_Underglow_LED_0{idx}"]
        if led.get("mount_side") != "TOP" or led.get("emit_direction") != "-Z":
            raise AssertionError(f"{led.name} mount/emit mismatch")

    print(f"[PASS] test_pad_named_components_and_dimensions ({len(pad_scene['objects'])} components)")


def test_pcb_reference_designators_and_inspector_manifest():
    from build_owo_pad import build_owo_pad_scene, export_component_manifest

    bpy.ops.wm.read_factory_settings(use_empty=True)
    pad_scene = build_owo_pad_scene()

    pcb_collections = {
        "Pad_PCB",
        "Pad_ICs_And_Silicon",
        "Pad_Connectors_And_Sockets",
        "Pad_LEDs_And_Passives",
    }
    seen_designators = {}
    for name, obj in pad_scene["objects"].items():
        coll_name = obj.users_collection[0].name
        desig = obj.get("designator", "")
        if not desig:
            raise AssertionError(f"Component '{name}' missing reference designator")
        if desig in seen_designators:
            raise AssertionError(f"Duplicate reference designator '{desig}' on {name} and {seen_designators[desig]}")
        seen_designators[desig] = name

        # Every populated PCB component (except bare PCB1) must have visibly laser-marked designator geometry
        if coll_name in pcb_collections and desig != "PCB1":
            mat_names = {m.name for m in obj.data.materials if m is not None}
            has_mark = "PCB_White_Silkscreen" in mat_names or (desig == "Y1" and "IC_Black_Epoxy" in mat_names)
            if not has_mark:
                raise AssertionError(f"PCB component '{name}' ({desig}) missing laser-marked designator material")

    missing_desigs = REQUIRED_PCB_DESIGNATORS - set(seen_designators.keys())
    if missing_desigs:
        raise AssertionError(f"Missing required PCB schematic designators: {sorted(missing_desigs)}")

    with tempfile.TemporaryDirectory(dir=str(get_owo_temp_dir("test_runs")), prefix="manifest_") as tmp_dir:
        mpath = Path(tmp_dir) / "components_manifest.json"
        manifest = export_component_manifest(pad_scene, mpath)
        loaded = json.loads(mpath.read_text(encoding="utf-8"))
        required_keys = {"object_name", "designator", "verbose_name", "mpn", "value_or_spec", "subsystem", "category"}
        for item in loaded["components"]:
            missing = required_keys - set(item.keys())
            if missing:
                raise AssertionError(f"Manifest entry {item.get('object_name')} missing keys: {missing}")
        manifest_desigs = {item["designator"] for item in loaded["components"]}
        if not REQUIRED_PCB_DESIGNATORS <= manifest_desigs:
            raise AssertionError("Manifest missing one or more required PCB designators")
        if loaded["pogo_pin_count"] != 5:
            raise AssertionError(f"Expected manifest pogo_pin_count=5, got {loaded['pogo_pin_count']}")

    print(f"[PASS] test_pcb_reference_designators_and_inspector_manifest ({len(REQUIRED_PCB_DESIGNATORS)} unique PCB designators verified)")


def test_pad_assembled_zero_collisions():
    from blowout_pad import apply_pad_assembled
    from build_owo_pad import build_owo_pad_scene

    bpy.ops.wm.read_factory_settings(use_empty=True)
    pad_scene = build_owo_pad_scene()
    apply_pad_assembled(pad_scene)
    bpy.context.view_layer.update()

    # 1. All PCB-mounted components + Poron foam + steel keeper + keeper screws must have ZERO mutual AABB collisions
    pcb_and_internal = [
        obj for obj in pad_scene["objects"].values()
        if obj.get("bom_category") in {
            "active_ic",
            "crystal",
            "rear_connector",
            "hotswap_socket",
            "rgb_led_perkey",
            "rgb_led_underglow",
            "passive_capacitor",
            "passive_capacitor_bottom",
            "passive_resistor",
            "acoustic_foam",
            "steel_flux_keeper",
            "keeper_fastener",
        }
    ]
    overlaps = find_overlapping_pairs(pcb_and_internal, margin_mm=0.05)
    # Allow only intentional screw-in-keeper-hole clamping pairs
    unintended = [
        pair for pair in overlaps
        if not (
            "Dock_Steel_Flux_Keeper_Plate_1018" in pair
            and any(n.startswith("Keeper_Torx_Screw_M2_") for n in pair)
        )
    ]
    if unintended:
        raise AssertionError(f"Assembled OwO Pad internal collisions ({len(unintended)}): {unintended[:10]}")

    # 2. PCB sits cleanly inside shell rear cavity wall (Y_pcb_max <= -2.00 mm)
    pcb_min, pcb_max = world_bbox_mm(pad_scene["objects"]["OwO_Pad_Main_PCB_FR4_ENIG"])
    if pcb_max[1] > -2.00:
        raise AssertionError(f"Pad PCB Y_max={pcb_max[1]:.3f} penetrates rear shell cavity wall Y=-2.00")

    # 3. Steel keeper & keeper screws clear PCB top (Z >= 8.90 mm) and shell roof (Z <= 18.90 mm)
    keeper_min, keeper_max = world_bbox_mm(pad_scene["objects"]["Dock_Steel_Flux_Keeper_Plate_1018"])
    if keeper_min[2] < 8.95 or keeper_max[2] > 18.90:
        raise AssertionError(f"Steel keeper Z range [{keeper_min[2]:.2f}, {keeper_max[2]:.2f}] out of pocket bounds")
    for kname in ("Keeper_Torx_Screw_M2_Left", "Keeper_Torx_Screw_M2_Right"):
        ks_min, _ = world_bbox_mm(pad_scene["objects"][kname])
        if ks_min[2] <= 8.90:
            raise AssertionError(f"{kname} head Z_min={ks_min[2]:.2f} penetrates PCB top Z=8.90")

    # 4. Base Torx screws clear silicone desk foot (Z_min >= 1.45 mm) and reach PCB (Z_max >= 7.30 mm)
    for tag in ("Front_Left", "Front_Right", "Rear_Left", "Rear_Right"):
        sc_min, sc_max = world_bbox_mm(pad_scene["objects"][f"Base_Torx_Screw_M2_{tag}"])
        if sc_min[2] < 1.45 or sc_max[2] < 7.30:
            raise AssertionError(f"Base_Torx_Screw_M2_{tag} Z=[{sc_min[2]:.2f}, {sc_max[2]:.2f}] fails foot/PCB check")

    print(f"[PASS] test_pad_assembled_zero_collisions ({len(pcb_and_internal)} internal parts collision-free)")


def test_pad_blowouts_zero_overlap():
    from blowout_pad import apply_pad_assembled, apply_pad_full_blowout, apply_pad_pcb_ic_blowout
    from build_owo_pad import build_owo_pad_scene

    bpy.ops.wm.read_factory_settings(use_empty=True)
    pad_scene = build_owo_pad_scene()
    all_objs = list(pad_scene["objects"].values())

    apply_pad_full_blowout(pad_scene)
    overlaps_full = find_overlapping_pairs(all_objs, margin_mm=0.05)
    if overlaps_full:
        raise AssertionError(f"Pad full blowout has overlapping AABBs ({len(overlaps_full)}): {overlaps_full[:8]}")

    apply_pad_pcb_ic_blowout(pad_scene)
    overlaps_pcb = find_overlapping_pairs(all_objs, margin_mm=0.05)
    if overlaps_pcb:
        raise AssertionError(f"Pad PCB IC blowout has overlapping AABBs ({len(overlaps_pcb)}): {overlaps_pcb[:8]}")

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

    pad_dmin, pad_dmax = world_bbox_mm(docked["pad"]["objects"]["OwO_Pad_Diffuser_Rim_Polycarbonate"])
    term_dmin, term_dmax = world_bbox_mm(docked["terminal"]["diffuser"])
    assert_close(pad_dmin[2] - term_dmin[2], 0.00, 0.02, "Coplanar Diffuser Rim Z_min step")
    assert_close(pad_dmax[2] - term_dmax[2], 0.00, 0.02, "Coplanar Diffuser Rim Z_max step")

    # Verify real world-space 5-pin pogo Z alignment and zero collision across Y = 0.00
    pad_pogo = docked["pad"]["objects"]["Mill_Max_399_Flat_Pogo_Target_Header"]
    term_pogo = docked["terminal"]["pogo_header"]
    assert_close(pad_pogo.location.z * MM_PER_M - term_pogo.location.z * MM_PER_M, 0.00, 0.02, "Real Z_pogo alignment")
    p399_min, p399_max = world_bbox_mm(pad_pogo)
    p829_min, p829_max = world_bbox_mm(term_pogo)
    if bboxes_overlap(p399_min, p399_max, p829_min, p829_max, margin_mm=0.05):
        raise AssertionError(f"Terminal 829 Y_min={p829_min[1]:.2f} collides into Pad 399 Y_max={p399_max[1]:.2f}")

    # Verify Terminal V3 rear USB-C receptacles sit near Y = 67.0 rear wall (not stale S1 Y = 53.9)
    host_usbc = docked["terminal"]["objects"]["OwO_Terminal_V3_Host_USBC_Receptacle"]
    _, h_max = world_bbox_mm(host_usbc)
    if h_max[1] < 64.0:
        raise AssertionError(f"Terminal V3 Host USB-C Y_max={h_max[1]:.2f} too far from Y=67.0 rear wall")

    # Verify Matte Black + ENIG materials across Pad PCB, Pad FR-4 switch plate, and Terminal PCB (0 emerald)
    pad_pcb = docked["pad"]["objects"]["OwO_Pad_Main_PCB_FR4_ENIG"]
    term_pcbs = [o for o in docked["terminal"]["objects"].values() if o.get("bom_category") == "pcb_bare"]
    if not term_pcbs:
        raise AssertionError("Terminal scene missing pcb_bare object")
    for label, pcb_obj in (("OwO Pad PCB", pad_pcb), ("OwO Terminal V3 PCB", term_pcbs[0])):
        mat_names = [m.name for m in pcb_obj.data.materials if m is not None]
        if "PCB_MatteBlack_ENIG" not in mat_names:
            raise AssertionError(f"{label} expected material 'PCB_MatteBlack_ENIG', got {mat_names}")
    plate_mats = [m.name for m in docked["pad"]["objects"]["OwO_Pad_FR4_Switch_Plate"].data.materials if m is not None]
    if "FR4_Switch_Plate_MatteBlack" not in plate_mats:
        raise AssertionError(f"OwO Pad switch plate expected 'FR4_Switch_Plate_MatteBlack', got {plate_mats}")
    emerald = [m.name for m in bpy.data.materials if "emerald" in m.name.lower()]
    if emerald:
        raise AssertionError(f"Found disallowed emerald PCB material(s) in scene: {emerald}")

    apply_docked_system_blowout(docked)
    all_docked_objs = list(docked["pad"]["objects"].values()) + list(docked["terminal"]["objects"].values())
    overlaps = find_overlapping_pairs(all_docked_objs, margin_mm=0.05)
    if overlaps:
        raise AssertionError(f"Docked system blowout has overlapping AABBs ({len(overlaps)}): {overlaps[:8]}")

    print(f"[PASS] test_docked_system_envelope_coplanar_and_blowout (78x107x50 mm, 0.00 mm step, {len(all_docked_objs)} parts, 0 overlaps)")


def test_fusion_obj_override_bridge():
    from build_owo_pad import build_owo_pad_scene
    from fusion_import_bridge import apply_fusion_overrides

    bpy.ops.wm.read_factory_settings(use_empty=True)
    pad_scene = build_owo_pad_scene()
    target_name = "RP2040_Microcontroller"
    target_obj = bpy.data.objects[target_name]
    orig_loc = target_obj.location.copy()

    with tempfile.TemporaryDirectory(dir=str(get_owo_temp_dir("test_runs")), prefix="fusion_bridge_") as tmp_dir:
        tmp = Path(tmp_dir)
        # 1. Multi-body .obj test (proves multi-body join() does not crash with ReferenceError!)
        multi_obj = tmp / f"{target_name}.obj"
        multi_obj.write_text(
            "\n".join([
                "# Multi-body Fusion 360 export (mm, Z-up)",
                "o Body_Base",
                "v -3.5 -3.5 0.0", "v 3.5 -3.5 0.0", "v 3.5 3.5 0.0", "v -3.5 3.5 0.0",
                "v -3.5 -3.5 0.5", "v 3.5 -3.5 0.5", "v 3.5 3.5 0.5", "v -3.5 3.5 0.5",
                "f 1 4 3 2", "f 5 6 7 8", "f 1 2 6 5", "f 2 3 7 6", "f 3 4 8 7", "f 4 1 5 8",
                "o Body_Cap",
                "v -2.5 -2.5 0.5", "v 2.5 -2.5 0.5", "v 2.5 2.5 0.5", "v -2.5 2.5 0.5",
                "v -2.5 -2.5 0.85", "v 2.5 -2.5 0.85", "v 2.5 2.5 0.85", "v -2.5 2.5 0.85",
                "f 9 12 11 10", "f 13 14 15 16", "f 9 10 14 13", "f 10 11 15 14", "f 11 12 16 15", "f 12 9 13 16",
            ]) + "\n",
            encoding="utf-8",
        )
        replaced = apply_fusion_overrides(pad_scene["objects"], exports_dir=tmp, source_unit_scale=0.001)
        if target_name not in replaced:
            raise AssertionError(f"Expected {target_name} in replaced list, got {replaced}")

        updated = bpy.data.objects[target_name]
        if len(updated.data.vertices) != 16:
            raise AssertionError(f"Expected 16 joined verts from 2-body .obj, got {len(updated.data.vertices)}")
        if (updated.location - orig_loc).length > 1e-6:
            raise AssertionError("Local-origin Fusion override unexpectedly altered object location")
        if len(updated.data.materials) == 0 or updated.get("geometry_source") != "fusion_override":
            raise AssertionError("Fusion override lost material or geometry_source metadata")

        # 2. World-space export mode zeros object location so world-space Fusion exports never double-translate
        multi_obj.unlink()
        ws_obj = tmp / "PAD_Shell_6061.obj"  # Also verifies mfg-prep/08 §3.1 alias resolution!
        ws_obj.write_text(
            "o Shell\nv -39 -40 6.7\nv 39 -40 6.7\nv 39 0 6.7\nv -39 0 6.7\n"
            "v -39 -40 20\nv 39 -40 20\nv 39 0 20\nv -39 0 20\n"
            "f 1 4 3 2\nf 5 6 7 8\nf 1 2 6 5\nf 2 3 7 6\nf 3 4 8 7\nf 4 1 5 8\n",
            encoding="utf-8",
        )
        replaced_ws = apply_fusion_overrides(
            pad_scene["objects"], exports_dir=tmp, source_unit_scale=0.001, world_space_export=True,
        )
        if "OwO_Pad_Aluminum_Top_Shell" not in replaced_ws:
            raise AssertionError("Alias PAD_Shell_6061.obj did not match OwO_Pad_Aluminum_Top_Shell")
        shell = bpy.data.objects["OwO_Pad_Aluminum_Top_Shell"]
        bpy.context.view_layer.update()
        s_min, s_max = world_bbox_mm(shell)
        assert_close(s_max[0] - s_min[0], 78.0, 0.05, "World-space Fusion shell width")
        assert_close(s_min[1], -40.0, 0.05, "World-space Fusion shell Y min (no double-translation)")

        # 3. Negative test: .step override without `uv` must raise RuntimeError loudly (RULE-025)
        ws_obj.unlink()
        (tmp / f"{target_name}.step").write_text("ISO-10303-21;\nEND-ISO-10303-21;\n", encoding="utf-8")
        with mock.patch("fusion_import_bridge.shutil.which", return_value=None):
            try:
                apply_fusion_overrides(pad_scene["objects"], exports_dir=tmp)
            except RuntimeError as exc:
                if "uv" not in str(exc):
                    raise AssertionError(f"Expected helpful 'uv' error message, got: {exc}")
            else:
                raise AssertionError("Expected RuntimeError when .step override present without uv")

    print("[PASS] test_fusion_obj_override_bridge (multi-body .obj, §3.1 alias world-space, missing-uv error)")


def test_glb_and_manifest_exports():
    from build_docked_system import apply_docked_assembled, build_docked_system_scene
    from build_owo_pad import export_components_manifest, export_scene_glb

    bpy.ops.wm.read_factory_settings(use_empty=True)
    docked = build_docked_system_scene()
    apply_docked_assembled(docked)
    all_docked = {**docked["pad"]["objects"], **docked["terminal"]["objects"]}

    with tempfile.TemporaryDirectory(dir=str(get_owo_temp_dir("test_runs")), prefix="glb_export_") as tmp_dir:
        tmp = Path(tmp_dir)
        pad_glb = tmp / "owo_pad_components.glb"
        docked_glb = tmp / "owo_docked_system_components.glb"
        docked_manifest = tmp / "components_manifest.json"
        export_scene_glb(docked["pad"]["objects"].values(), pad_glb)
        export_scene_glb(all_docked.values(), docked_glb)
        export_components_manifest(all_docked, docked_manifest, assembly_name="OwO Docked System")

        for path, min_bytes in ((pad_glb, 15_000), (docked_glb, 25_000)):
            data = path.read_bytes()
            if len(data) < min_bytes or data[:4] != b"glTF":
                raise AssertionError(f"Invalid GLB export {path.name} ({len(data)} bytes)")
        loaded = json.loads(docked_manifest.read_text(encoding="utf-8"))
        if loaded["total_component_count"] != len(all_docked):
            raise AssertionError("Docked manifest count mismatch")

    print(f"[PASS] test_glb_and_manifest_exports (valid GLBs & {len(all_docked)}-part docked manifest)")


def main():
    tests = [
        test_pad_named_components_and_dimensions,
        test_pcb_reference_designators_and_inspector_manifest,
        test_pad_assembled_zero_collisions,
        test_pad_blowouts_zero_overlap,
        test_docked_system_envelope_coplanar_and_blowout,
        test_fusion_obj_override_bridge,
        test_glb_and_manifest_exports,
    ]
    for fn in tests:
        fn()
    print(f"ALL {len(tests)} BLENDER VERIFICATION TESTS PASSED!")


if __name__ == "__main__":
    main()
