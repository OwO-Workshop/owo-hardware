"""Combined Docked System Builder: OwO Terminal S1-Audio (V3) + 2x1 OwO Pad (78.0 x 107.0 x 50.0 mm).

Assembles both units in the shared ADR-0011 world coordinate frame:
  - Desk plane: Z = 0.00 mm
  - Flush magnetic dock seam: Y = 0.00 mm (Pad Y in [-40.0, 0.0], Terminal Y in [0.0, +67.0])
  - Laser-level coplanar Diffuser Rim: Z = 4.50..6.70 mm (0.00 mm nominal step)
  - Co-leveled PCBs: Z = 7.30..8.90 mm on both halves
  - Direct-solder pogo interface: Z_pogo = 11.44 mm on both halves

Dynamically imports `hardware/blender/terminal-v3/` if present and compatible at runtime,
falling back seamlessly to the built-in component-granular ADR-0011 Terminal V3 assembly
so `#33` builds, tests, and renders cleanly independent of `#32` merge order.
"""

import importlib
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

THIS_DIR = Path(__file__).resolve().parent
PAD_DIR = THIS_DIR.parent / "owo-pad"
TERMINAL_V3_DIR = THIS_DIR.parent / "terminal-v3"
if str(PAD_DIR) not in sys.path:
    sys.path.insert(0, str(PAD_DIR))

from blowout_pad import (
    apply_pad_assembled,
    apply_pad_full_blowout,
    set_nominal_offset_mm,
    set_object_visible,
)
from build_owo_pad import build_owo_pad_scene, export_scene_glb
from fusion_import_bridge import apply_fusion_overrides
from pad_datums import (
    BODY_WIDTH_MM,
    CNC_CHAMFER_MM,
    CORNER_RADIUS_MM,
    DIFFUSER_INSET_MM,
    MAGNET_DIAM_MM,
    MAGNET_SKIN_MM,
    MAGNET_THICK_MM,
    MAGNET_X_MM,
    MAGNET_Z_MM,
    MM,
    MultiMaterialMeshBuilder,
    POGO_PIN_XS_MM,
    TERM_CENTER_Y_MM,
    TERM_DEPTH_MM,
    TERM_FRONT_WALL_H_MM,
    TERM_HEIGHT_MM,
    TERM_PCB_CENTER_Y_MM,
    TERM_PCB_D_MM,
    TERM_PCB_W_MM,
    TERM_RAMP_NORMAL,
    TERM_RAMP_TANGENT,
    TERM_SLOPE_LEN_MM,
    TERM_SLOPE_RAD,
    TERM_SLOPE_RUN_MM,
    TERM_USBC_XS_MM,
    TERM_USBC_Z_MM,
    Z_BRASS_BOT_MM,
    Z_BRASS_TOP_MM,
    Z_DESK_MM,
    Z_DIFFUSER_BOT_MM,
    Z_DIFFUSER_TOP_MM,
    Z_FOOT_RECESS_TOP_MM,
    Z_PCB_BOT_MM,
    Z_PCB_TOP_MM,
    Z_POGO_CENTER_MM,
    apply_boolean,
    create_studio_materials,
    finalize_cad_shading,
    get_or_create_collection,
    make_chamfered_slab,
    make_cutter_box,
    make_cutter_cylinder,
    make_extruded_yz_profile,
    make_stadium_prism,
    register_component,
)

# 2.41" BOE B024JMV-N50-6DP0 centered on Terminal V3 35.0 deg ramp (slope length 52.30 mm)
GLASS_W_MM = 51.56
GLASS_H_MM = 38.72
ACTIVE_W_MM = 48.96
ACTIVE_H_MM = 36.72
DISP_S_CENTER_MM = TERM_SLOPE_LEN_MM * 0.5
DISP_CENTER_Y_MM = DISP_S_CENTER_MM * math.cos(TERM_SLOPE_RAD)
DISP_CENTER_Z_MM = TERM_FRONT_WALL_H_MM + DISP_S_CENTER_MM * math.sin(TERM_SLOPE_RAD)


def _try_import_external_terminal_v3(mats, parent_collection):
    """Attempt dynamic runtime import of sibling `hardware/blender/terminal-v3/` if available."""
    if not TERMINAL_V3_DIR.is_dir():
        return None
    if str(TERMINAL_V3_DIR) not in sys.path:
        sys.path.insert(0, str(TERMINAL_V3_DIR))
    try:
        mod = importlib.import_module("build_terminal_v3")
        builder = getattr(mod, "build_terminal_v3_scene", None)
        if builder is None:
            return None
        result = builder(mats=mats, parent_collection=parent_collection)
        if isinstance(result, dict) and {"shell", "diffuser", "brass", "foot", "objects"} <= set(result.keys()):
            result.setdefault("pogo_z_mm", Z_POGO_CENTER_MM)
            result["source"] = "terminal_v3_module"
            return result
    except Exception:
        return None
    return None


def _build_terminal_v3_shell(mats):
    """Build 78.0 x 67.0 x 50.0 mm OwO Terminal S1-Audio (V3) CNC 6061-T6 aluminum shell."""
    w, d, h = BODY_WIDTH_MM, TERM_DEPTH_MM, TERM_HEIGHT_MM
    shell = make_chamfered_slab(
        "OwO_Terminal_V3_Aluminum_Top_Shell",
        width_mm=w,
        depth_mm=d,
        z0_mm=Z_DIFFUSER_TOP_MM,
        z1_mm=h,
        radius_mm=CORNER_RADIUS_MM,
        chamfer_bot_mm=0.35,
        chamfer_top_mm=CNC_CHAMFER_MM,
        center_y_mm=TERM_CENTER_Y_MM,
        mat=mats["al_black"],
    )

    # Continuous 35.0 deg AMOLED ramp profile (20.0 mm vertical front dock wall -> 50.0 mm flat crown)
    ch_s = 0.40
    yz_profile = [
        (-2.0, Z_DIFFUSER_TOP_MM - 0.5),
        (d + 2.0, Z_DIFFUSER_TOP_MM - 0.5),
        (d + 2.0, h + 1.0),
        (TERM_SLOPE_RUN_MM + ch_s, h),
        (TERM_SLOPE_RUN_MM - ch_s * math.cos(TERM_SLOPE_RAD), h - ch_s * math.sin(TERM_SLOPE_RAD)),
        (ch_s * math.cos(TERM_SLOPE_RAD), TERM_FRONT_WALL_H_MM + ch_s * math.sin(TERM_SLOPE_RAD)),
        (0.0, TERM_FRONT_WALL_H_MM - 0.30),
        (-2.0, TERM_FRONT_WALL_H_MM - 0.30),
    ]
    apply_boolean(
        shell,
        make_extruded_yz_profile("Term_V3_Profile_Intersect", yz_profile, -(w * 0.5 + 2.0), +(w * 0.5 + 2.0)),
        "INTERSECT",
    )

    # Hollow 3-axis CNC internal cavity (2.50 mm walls, 2.50 mm roof)
    yz_cav = [
        (2.5, Z_DIFFUSER_TOP_MM - 1.5),
        (d - 2.5, Z_DIFFUSER_TOP_MM - 1.5),
        (d - 2.5, h - 2.5),
        (TERM_SLOPE_RUN_MM + 1.8, h - 2.5),
        (2.5, 17.6),
    ]
    apply_boolean(
        shell,
        make_extruded_yz_profile("Term_V3_Inner_Cavity_Cut", yz_cav, -(w * 0.5 - 2.5), +(w * 0.5 - 2.5)),
        "DIFFERENCE",
    )

    # 6x precision-milled horizontal CNC flank ribs on both ±X flanks
    rib_zs = (13.5, 18.8, 23.8, 28.8, 33.8, 38.8)
    y_back = d - 5.0
    for idx, rz in enumerate(rib_zs):
        y_front = 5.5 if rz <= 19.2 else ((rz + 0.9) - TERM_FRONT_WALL_H_MM) / math.tan(TERM_SLOPE_RAD) + 4.6
        rib_len = y_back - y_front
        if rib_len < 12.0:
            continue
        rib_cy = 0.5 * (y_front + y_back)
        for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
            apply_boolean(
                shell,
                make_stadium_prism(
                    f"Term_V3_Rib_{tag}_{idx}",
                    width_mm=rib_len,
                    height_mm=1.65,
                    depth_mm=2.30,
                    axis="X",
                    loc_xyz_mm=(side_sign * (w * 0.5), rib_cy, rz),
                    bevel_mm=0.14,
                ),
                "DIFFERENCE",
            )

    # Front pogo window at co-lowered Z_pogo = 11.44 mm
    apply_boolean(
        shell,
        make_cutter_box("Term_V3_Pogo_Window", (14.6, 6.0, 4.6), (0.0, 1.5, Z_POGO_CENTER_MM)),
        "DIFFERENCE",
    )

    # Rear dual USB-C cutouts at X = ±14.0 mm, Z = 10.50 mm
    for sx, tag in ((-14.0, "Host"), (+14.0, "Hub1")):
        apply_boolean(
            shell,
            make_stadium_prism(f"Term_V3_RearUSBC_{tag}", 9.6, 3.8, 6.0, "Y", (sx, d - 1.5, TERM_USBC_Z_MM)),
            "DIFFERENCE",
        )

    # Rear micro-dot speaker grille recess (X in [-24, +24], Z in [18.5, 38.5], 1.5 mm local web)
    apply_boolean(
        shell,
        make_cutter_box("Term_V3_Rear_Grille_Pocket", (48.0, 1.4, 20.0), (0.0, d - 0.4, 28.5), bevel_mm=0.30),
        "DIFFERENCE",
    )

    # Path B AMOLED display pocket on 35.0 deg ramp
    disp_rot = Euler((TERM_SLOPE_RAD, 0.0, 0.0), "XYZ")
    pocket_c = Vector((0.0, DISP_CENTER_Y_MM, DISP_CENTER_Z_MM)) - TERM_RAMP_NORMAL * 0.20
    apply_boolean(
        shell,
        make_cutter_box(
            "Term_V3_AMOLED_Pocket",
            (GLASS_W_MM + 0.60, GLASS_H_MM + 0.60, 1.60),
            (pocket_c.x, pocket_c.y, pocket_c.z),
            rot_euler=disp_rot,
            bevel_mm=0.14,
        ),
        "DIFFERENCE",
    )
    finalize_cad_shading(shell, 24.0)
    return shell


def _build_terminal_v3_amoled_module(mats):
    """Build flush 2.41-inch AMOLED cover glass + active 600x450 OwO screen on 35.0 deg ramp."""
    disp_rot = Euler((TERM_SLOPE_RAD, 0.0, 0.0), "XYZ")
    center = Vector((0.0, DISP_CENTER_Y_MM, DISP_CENTER_Z_MM))

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Slot 0: Optical cover glass bezel slab
    ret = bmesh.ops.create_cube(bm, size=1.0)
    g_verts = ret["verts"]
    bmesh.ops.scale(bm, vec=(GLASS_W_MM * MM, GLASS_H_MM * MM, 0.55 * MM), verts=g_verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, -0.275 * MM), verts=g_verts)
    for f in bm.faces:
        f.material_index = 0

    # Slot 1: Active 600x450 emissive OLED quad sitting +0.03 mm proud of glass face
    hw, hh = ACTIVE_W_MM * 0.5 * MM, ACTIVE_H_MM * 0.5 * MM
    v0 = bm.verts.new((-hw, -hh, 0.03 * MM))
    v1 = bm.verts.new((+hw, -hh, 0.03 * MM))
    v2 = bm.verts.new((+hw, +hh, 0.03 * MM))
    v3 = bm.verts.new((-hw, +hh, 0.03 * MM))
    af = bm.faces.new((v0, v1, v2, v3))
    af.material_index = 1
    for lp, uv in zip(af.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        lp[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("OwO_Terminal_V3_AMOLED_Display_Module")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mats["glass"])
    mesh.materials.append(mats["amoled"])

    obj = bpy.data.objects.new("OwO_Terminal_V3_AMOLED_Display_Module", mesh)
    obj.location = (center.x * MM, center.y * MM, center.z * MM)
    obj.rotation_euler = disp_rot
    finalize_cad_shading(obj, 28.0)
    return obj


def _build_standalone_terminal_v3(mats, parent_collection):
    """Build component-granular ADR-0011 OwO Terminal S1-Audio (V3) (78.0 x 67.0 x 50.0 mm)."""
    term_root = get_or_create_collection("OwO_Terminal_V3", parent_collection)
    coll_enclosure = get_or_create_collection("Terminal_V3_Enclosure_And_Audio", term_root)
    coll_plinth = get_or_create_collection("Terminal_V3_Plinth_And_Light_Bar", term_root)
    coll_pcb = get_or_create_collection("Terminal_V3_Motherboard", term_root)
    registry = {}

    # 1. Coplanar Plinth Stack (Z = 0.0..6.70 mm — exact 0.00 mm step with OwO Pad!)
    foot = make_chamfered_slab(
        "OwO_Terminal_V3_Silicone_Desk_Foot",
        width_mm=70.0,
        depth_mm=59.0,
        z0_mm=Z_DESK_MM,
        z1_mm=Z_FOOT_RECESS_TOP_MM,
        radius_mm=1.2,
        chamfer_bot_mm=0.20,
        center_y_mm=TERM_CENTER_Y_MM,
        mat=mats["silicone"],
    )
    register_component(foot, registry, coll_plinth, "OWO-V3-FOOT-001", "silicone_foot")

    brass = make_chamfered_slab(
        "OwO_Terminal_V3_Weighted_Base_Brass",
        width_mm=BODY_WIDTH_MM,
        depth_mm=TERM_DEPTH_MM,
        z0_mm=Z_BRASS_BOT_MM,
        z1_mm=Z_BRASS_TOP_MM,
        radius_mm=CORNER_RADIUS_MM,
        chamfer_bot_mm=0.68,
        chamfer_top_mm=0.40,
        center_y_mm=TERM_CENTER_Y_MM,
        mat=mats["brass"],
    )
    apply_boolean(
        brass,
        make_chamfered_slab(
            "Term_V3_Brass_FootRecess", 70.4, 59.4, 0.4, 1.50, 1.2, center_y_mm=TERM_CENTER_Y_MM,
        ),
        "DIFFERENCE",
    )
    # Stepped internal brass ballast rising strictly inside diffuser opening (Z = 4.2..6.2 mm)
    ballast = make_chamfered_slab(
        "Term_V3_Brass_Ballast_Union", 68.8, 55.8, 4.1, 6.2, 1.2, chamfer_top_mm=0.30, center_y_mm=TERM_CENTER_Y_MM,
    )
    apply_boolean(brass, ballast, "UNION")
    # -X ESP32 RF relief pocket (Z <= 3.5 mm) + Mill-Max 829 tail pocket (Z <= 4.2 mm)
    apply_boolean(brass, make_cutter_box("Term_V3_RF_Relief", (14.4, 28.0, 4.0), (-30.0, 28.0, 5.5)), "DIFFERENCE")
    apply_boolean(brass, make_cutter_box("Term_V3_Pogo_Relief", (15.0, 10.0, 3.0), (0.0, 7.0, 5.7)), "DIFFERENCE")
    finalize_cad_shading(brass, 26.0)
    register_component(brass, registry, coll_plinth, "OWO-V3-BAS-001", "weighted_base")

    diffuser = make_chamfered_slab(
        "OwO_Terminal_V3_Diffuser_Rim_Polycarbonate",
        width_mm=BODY_WIDTH_MM - 2.0 * DIFFUSER_INSET_MM,
        depth_mm=TERM_DEPTH_MM - 2.0 * DIFFUSER_INSET_MM,
        z0_mm=Z_DIFFUSER_BOT_MM,
        z1_mm=Z_DIFFUSER_TOP_MM,
        radius_mm=CORNER_RADIUS_MM - 0.50,
        chamfer_bot_mm=0.16,
        chamfer_top_mm=0.16,
        center_y_mm=TERM_CENTER_Y_MM,
        mat=mats["diffuser"],
    )
    apply_boolean(
        diffuser,
        make_chamfered_slab(
            "Term_V3_Diff_Cut", 71.4, 60.4, 3.5, 8.0, 1.0, center_y_mm=TERM_CENTER_Y_MM,
        ),
        "DIFFERENCE",
    )
    finalize_cad_shading(diffuser, 26.0)
    register_component(diffuser, registry, coll_plinth, "OWO-V3-DIF-001", "diffuser_rim")

    # 2. Shell, 2.41" AMOLED Module, Rear Same Sky CES-693118 Speaker & Captive N52 Magnets
    shell = _build_terminal_v3_shell(mats)
    register_component(shell, registry, coll_enclosure, "OWO-V3-SHL-001", "cnc_enclosure")

    amoled = _build_terminal_v3_amoled_module(mats)
    register_component(amoled, registry, coll_enclosure, "BOE-B024JMV-N50-6DP0", "display_module")

    mb_spk = MultiMaterialMeshBuilder("OwO_Terminal_V3_Speaker_CES693118")
    mb_spk.add_box((69.6, 17.9, 31.0), (0.0, 0.0, 0.0), bevel_mm=0.80, mat=mats["speaker_abs"])
    mb_spk.add_box((50.0, 1.0, 21.0), (0.0, 9.45, 0.0), bevel_mm=0.15, mat=mats["poron"])
    spk = mb_spk.build(loc_xyz_mm=(0.0, 54.55, 30.00), split_angle_deg=28.0)
    register_component(spk, registry, coll_enclosure, "CES-693118-34L200", "rear_speaker")

    for tag, mx in (("Left", -MAGNET_X_MM), ("Right", +MAGNET_X_MM)):
        mb_mag = MultiMaterialMeshBuilder(f"OwO_Terminal_V3_Dock_Magnet_{tag}_N52")
        mb_mag.add_cylinder(MAGNET_DIAM_MM, MAGNET_THICK_MM, "Y", (0.0, 0.0, 0.0), segs=32, bevel_mm=0.14, mat=mats["nickel"])
        mag = mb_mag.build(loc_xyz_mm=(mx, MAGNET_SKIN_MM + MAGNET_THICK_MM * 0.5, MAGNET_Z_MM), split_angle_deg=34.0)
        register_component(mag, registry, coll_enclosure, "METRIC-N52-D8X3", "dock_magnet")

    # 3. Co-leveled 70.0 x 48.0 mm Motherboard (Z = 7.30..8.90 mm) + ESP32-S3 + Mill-Max 829 + Rear USB-C
    pcb = make_chamfered_slab(
        "OwO_Terminal_V3_Main_PCB_FR4_ENIG",
        width_mm=TERM_PCB_W_MM,
        depth_mm=TERM_PCB_D_MM,
        z0_mm=Z_PCB_BOT_MM,
        z1_mm=Z_PCB_TOP_MM,
        radius_mm=1.4,
        chamfer_bot_mm=0.08,
        chamfer_top_mm=0.08,
        center_y_mm=TERM_PCB_CENTER_Y_MM,
        mat=mats["pcb_green"],
    )
    register_component(pcb, registry, coll_pcb, "OWO-V3-PCB-001", "pcb_bare")

    mb_esp = MultiMaterialMeshBuilder("OwO_Terminal_V3_ESP32_S3_Module")
    mb_esp.add_box((25.5, 18.0, 0.80), (0.0, 0.0, 0.40), bevel_mm=0.08, mat=mats["ic_epoxy"])
    mb_esp.add_box((18.0, 17.6, 2.30), (+3.6, 0.0, 0.80 + 1.15), bevel_mm=0.22, mat=mats["rf_shield"])
    for k in range(4):
        mb_esp.add_box((5.2, 1.4, 0.08), (-9.0, -5.0 + k * 3.3, 0.84), mat=mats["gold"])
    esp = mb_esp.build(loc_xyz_mm=(-21.8, 28.0, Z_PCB_TOP_MM), split_angle_deg=26.0)
    register_component(esp, registry, coll_pcb, "ESP32-S3-WROOM-1-N16R8", "mcu_module")

    mb_pogo = MultiMaterialMeshBuilder("OwO_Terminal_V3_Mill_Max_829_Pogo_Header")
    mb_pogo.add_box((10.16, 4.40, 4.19), (0.0, 2.20, 0.0), bevel_mm=0.14, mat=mats["insulator"])
    tail_bot_local = (Z_PCB_TOP_MM - 3.05) - Z_POGO_CENTER_MM
    for px in POGO_PIN_XS_MM:
        mb_pogo.add_cylinder(1.38, 2.40, "Y", (px, -0.50, 0.0), segs=16, mat=mats["gold"])
        mb_pogo.add_cylinder(0.95, 1.50, "Y", (px, -1.60, 0.0), segs=16, bevel_mm=0.25, mat=mats["gold"])
        mb_pogo.add_cylinder(0.65, abs(tail_bot_local), "Z", (px, 2.40, tail_bot_local * 0.5), segs=12, mat=mats["gold"])
    pogo_829 = mb_pogo.build(loc_xyz_mm=(0.0, 1.80, Z_POGO_CENTER_MM), split_angle_deg=28.0)
    register_component(pogo_829, registry, coll_pcb, "829-22-004-20-001101", "connector")

    for sx, name in ((-14.0, "OwO_Terminal_V3_Host_USBC_Receptacle"), (+14.0, "OwO_Terminal_V3_Hub_Port1_USBC_Receptacle")):
        mb_u = MultiMaterialMeshBuilder(name)
        mb_u.add_box((8.94, 7.35, 3.16), (0.0, 0.0, 0.0), bevel_mm=0.35, mat=mats["steel"])
        mb_u.add_box((6.60, 5.20, 0.72), (0.0, 0.50, 0.0), mat=mats["insulator"])
        u_obj = mb_u.build(loc_xyz_mm=(sx, 53.90, TERM_USBC_Z_MM), split_angle_deg=28.0)
        register_component(u_obj, registry, coll_pcb, "USB4105-GF-A", "connector")

    return {
        "root_collection": term_root,
        "shell": shell,
        "diffuser": diffuser,
        "brass": brass,
        "foot": foot,
        "pogo_z_mm": Z_POGO_CENTER_MM,
        "objects": registry,
        "source": "standalone_v3_fallback",
    }


def build_docked_system_scene(mats=None, fusion_exports_dir=None):
    """Build the complete docked OwO Terminal S1-Audio (V3) + 2x1 OwO Pad scene (78 x 107 x 50 mm)."""
    if mats is None:
        mats = create_studio_materials()

    system_coll = get_or_create_collection("OwO_Docked_System")
    pad_scene = build_owo_pad_scene(
        mats=mats,
        parent_collection=system_coll,
        fusion_exports_dir=fusion_exports_dir,
    )
    terminal_scene = _try_import_external_terminal_v3(mats, system_coll)
    if terminal_scene is None:
        terminal_scene = _build_standalone_terminal_v3(mats, system_coll)

    if fusion_exports_dir is not None:
        apply_fusion_overrides(terminal_scene["objects"], exports_dir=fusion_exports_dir)

    bpy.context.view_layer.update()
    return {
        "root_collection": system_coll,
        "materials": mats,
        "pad": pad_scene,
        "terminal": terminal_scene,
    }


def apply_docked_assembled(docked_scene):
    """Seat OwO Pad flush at Y = 0.0 against OwO Terminal V3 (78.0 x 107.0 x 50.0 mm)."""
    apply_pad_assembled(docked_scene["pad"])
    for obj in docked_scene["terminal"]["objects"].values():
        set_object_visible(obj, True)
        set_nominal_offset_mm(obj, (0.0, 0.0, 0.0))
    bpy.context.view_layer.update()


def _terminal_blowout_offset_for(name):
    """Return non-overlapping (dx, dy, dz) mm explosion offsets for Terminal V3 components."""
    if name == "OwO_Terminal_V3_Silicone_Desk_Foot":
        return (0.0, 0.0, 0.0)
    if name == "OwO_Terminal_V3_Weighted_Base_Brass":
        return (0.0, 0.0, 14.0)
    if name == "OwO_Terminal_V3_Diffuser_Rim_Polycarbonate":
        return (0.0, 0.0, 32.0)
    if name == "OwO_Terminal_V3_Main_PCB_FR4_ENIG":
        return (0.0, 0.0, 50.0)
    if name == "OwO_Terminal_V3_ESP32_S3_Module":
        return (0.0, 0.0, 62.0)
    if name == "OwO_Terminal_V3_Mill_Max_829_Pogo_Header":
        return (0.0, -14.0, 64.0)
    if name in ("OwO_Terminal_V3_Host_USBC_Receptacle", "OwO_Terminal_V3_Hub_Port1_USBC_Receptacle"):
        return (0.0, 14.0, 64.0)
    if name == "OwO_Terminal_V3_Speaker_CES693118":
        return (0.0, 28.0, 88.0)
    if name == "OwO_Terminal_V3_Aluminum_Top_Shell":
        return (0.0, 0.0, 118.0)
    if name.startswith("OwO_Terminal_V3_Dock_Magnet_"):
        return (0.0, -14.0, 118.0)
    if name == "OwO_Terminal_V3_AMOLED_Display_Module":
        v = Vector((0.0, 0.0, 118.0)) + TERM_RAMP_NORMAL * 58.0
        return (v.x, v.y, v.z)
    return (0.0, 0.0, 0.0)


def apply_docked_system_blowout(docked_scene, pad_forward_gap_mm=72.0):
    """Explode BOTH Terminal V3 and OwO Pad side-by-side along the Y dock axis with zero AABB overlaps."""
    apply_pad_full_blowout(docked_scene["pad"], base_shift_xyz_mm=(0.0, -pad_forward_gap_mm, 0.0))
    for name, obj in docked_scene["terminal"]["objects"].items():
        set_object_visible(obj, True)
        set_nominal_offset_mm(obj, _terminal_blowout_offset_for(name))
    bpy.context.view_layer.update()


def _parse_cli_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {"export_glb": None, "fusion_dir": None}
    i = 0
    while i < len(argv):
        if argv[i] == "--export-glb" and i + 1 < len(argv):
            opts["export_glb"] = argv[i + 1]
            i += 2
        elif argv[i] == "--fusion-dir" and i + 1 < len(argv):
            opts["fusion_dir"] = argv[i + 1]
            i += 2
        else:
            i += 1
    return opts


def main():
    opts = _parse_cli_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    docked = build_docked_system_scene(fusion_exports_dir=opts["fusion_dir"])
    apply_docked_assembled(docked)
    if opts["export_glb"]:
        all_objs = list(docked["pad"]["objects"].values()) + list(docked["terminal"]["objects"].values())
        export_scene_glb(all_objs, opts["export_glb"])
        print(f"[GLB] Exported Docked System ({len(all_objs)} components) -> {opts['export_glb']}")


if __name__ == "__main__":
    main()
