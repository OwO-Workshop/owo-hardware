"""Combined Docked System Builder: OwO Terminal S1-Audio (V3) + 2x1 OwO Pad (78.0 x 107.0 x 50.0 mm).

Assembles both units in the shared ADR-0011 / ADR-0012 world coordinate frame:
  - Desk plane: Z = 0.00 mm
  - Flush magnetic dock seam: Y = 0.00 mm (Pad Y in [-40.0, 0.0], Terminal Y in [0.0, +67.0])
  - Laser-level coplanar Diffuser Rim: Z = 4.50..6.70 mm (0.00 mm nominal step)
  - Co-leveled PCBs: Z = 7.30..8.90 mm on both halves
  - ADR-0012 5-pin direct-solder pogo interface: Z_pogo = 11.44 mm on both halves

Dynamically imports `hardware/blender/terminal-v3/` if present and compatible at runtime,
rolling back safely to the built-in component-granular Terminal V3 assembly on mismatch
so `#33` builds, tests, and renders cleanly independent of `#32` merge order.
"""

import argparse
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
from build_owo_pad import (
    build_owo_pad_scene,
    export_components_manifest,
    export_scene_glb,
)
from cad_import_bridge import apply_cad_overrides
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
    PAD_DEPTH_MM,
    POGO_PIN_COUNT,
    POGO_PIN_XS_MM,
    TERM_CENTER_Y_MM,
    TERM_DEPTH_MM,
    TERM_FRONT_WALL_H_MM,
    TERM_HEIGHT_MM,
    TERM_PCB_CENTER_Y_MM,
    TERM_PCB_D_MM,
    TERM_PCB_W_MM,
    TERM_RAMP_NORMAL,
    TERM_SLOPE_LEN_MM,
    TERM_SLOPE_RAD,
    TERM_SLOPE_RUN_MM,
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


def _rollback_objects(before_objs, before_colls):
    """Remove any partial Blender objects/collections created by an aborted builder."""
    for obj in list(bpy.data.objects):
        if obj not in before_objs:
            mesh = obj.data if obj.type == "MESH" else None
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh is not None and mesh.users == 0:
                bpy.data.meshes.remove(mesh)
    for coll in list(bpy.data.collections):
        if coll not in before_colls:
            bpy.data.collections.remove(coll)


def _try_import_external_terminal_v3(mats, parent_collection):
    """Attempt safe dynamic import of sibling `hardware/blender/terminal-v3/` with rollback on failure."""
    if not TERMINAL_V3_DIR.is_dir():
        return None
    before_objs = set(bpy.data.objects)
    before_colls = set(bpy.data.collections)
    added_path = str(TERMINAL_V3_DIR) not in sys.path
    if added_path:
        sys.path.append(str(TERMINAL_V3_DIR))
    try:
        mod = importlib.import_module("build_terminal_v3")
        builder = getattr(mod, "build_terminal_v3_scene", None)
        if builder is None:
            return None
        result = builder(mats=mats, parent_collection=parent_collection)
        required = {"shell", "diffuser", "brass", "foot", "objects"}
        valid = (
            isinstance(result, dict)
            and required <= set(result.keys())
            and isinstance(result["objects"], dict)
            and all(o.get("nominal_location_mm") is not None for o in result["objects"].values())
        )
        if not valid:
            print("[Docked] Sibling terminal-v3 returned incompatible schema; falling back cleanly.")
            _rollback_objects(before_objs, before_colls)
            return None
        result.setdefault("pogo_header", None)
        return result
    except (ImportError, AttributeError, KeyError, RuntimeError, TypeError, ValueError) as exc:
        print(f"[Docked] Sibling terminal-v3 unavailable ({exc}); using standalone V3 assembly.")
        _rollback_objects(before_objs, before_colls)
        return None
    finally:
        if added_path and str(TERMINAL_V3_DIR) in sys.path:
            sys.path.remove(str(TERMINAL_V3_DIR))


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

    # Front ADR-0012 5-pin pogo window at Z_pogo = 11.44 mm (17.2 mm wide clears 5-pin 829)
    apply_boolean(
        shell,
        make_cutter_box("Term_V3_Pogo_Window", (17.2, 6.0, 4.6), (0.0, 1.5, Z_POGO_CENTER_MM)),
        "DIFFERENCE",
    )
    # Front captive blind magnet U-channels behind 0.50 mm solid Al skin
    for tag, mx in (("Left", -MAGNET_X_MM), ("Right", +MAGNET_X_MM)):
        apply_boolean(
            shell,
            make_cutter_box(
                f"Term_V3_Magnet_Channel_{tag}",
                (8.16, 3.12, 12.22),
                (mx, MAGNET_SKIN_MM + 3.12 * 0.5, 6.70 + 12.22 * 0.5),
            ),
            "DIFFERENCE",
        )

    # Rear dual USB-C cutouts at X = ±14.0 mm, Z = 10.50 mm
    for sx, tag in ((-14.0, "Host"), (+14.0, "Hub1")):
        apply_boolean(
            shell,
            make_stadium_prism(f"Term_V3_RearUSBC_{tag}", 9.6, 3.8, 6.0, "Y", (sx, d - 1.5, TERM_USBC_Z_MM)),
            "DIFFERENCE",
        )

    # Rear micro-dot speaker grille recess (X in [-24, +24], Z in [18.5, 38.5], exact 1.50 mm rear web)
    apply_boolean(
        shell,
        make_cutter_box("Term_V3_Rear_Grille_Pocket", (48.0, 1.00, 20.0), (0.0, d - 0.50, 28.5), bevel_mm=0.25),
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

    ret = bmesh.ops.create_cube(bm, size=1.0)
    g_verts = ret["verts"]
    bmesh.ops.scale(bm, vec=(GLASS_W_MM * MM, GLASS_H_MM * MM, 0.55 * MM), verts=g_verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, -0.275 * MM), verts=g_verts)
    for face in bm.faces:
        face.material_index = 0

    hw, hh = ACTIVE_W_MM * 0.5 * MM, ACTIVE_H_MM * 0.5 * MM
    v0 = bm.verts.new((-hw, -hh, 0.03 * MM))
    v1 = bm.verts.new((+hw, -hh, 0.03 * MM))
    v2 = bm.verts.new((+hw, +hh, 0.03 * MM))
    v3 = bm.verts.new((-hw, +hh, 0.03 * MM))
    active_face = bm.faces.new((v0, v1, v2, v3))
    active_face.material_index = 1
    for lp, uv in zip(active_face.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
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
    """Build component-granular ADR-0011 / ADR-0012 OwO Terminal S1-Audio (V3) (78.0 x 67.0 x 50.0 mm)."""
    term_root = get_or_create_collection("OwO_Terminal_V3", parent_collection)
    coll_enclosure = get_or_create_collection("Terminal_V3_Enclosure_And_Audio", term_root)
    coll_plinth = get_or_create_collection("Terminal_V3_Plinth_And_Light_Bar", term_root)
    coll_pcb = get_or_create_collection("Terminal_V3_Motherboard", term_root)
    registry = {}

    # 1. Coplanar Plinth Stack (Z = 0.0..6.70 mm — exact 0.00 mm step with OwO Pad)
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
    register_component(
        foot, registry, coll_plinth, "OWO-V3-FOOT-001", "silicone_foot",
        designator="MECH-TERM-FOOT", verbose_name="OwO Terminal V3 Recessed Silicone Desk Foot",
        value_or_spec="70.0 x 59.0 x 1.45 mm 50A Silicone (1.00 mm desk gap)", subsystem="OwO Terminal V3 Plinth",
    )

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
        make_chamfered_slab("Term_V3_Brass_FootRecess", 70.4, 59.4, 0.4, 1.50, 1.2, center_y_mm=TERM_CENTER_Y_MM),
        "DIFFERENCE",
    )
    ballast = make_chamfered_slab(
        "Term_V3_Brass_Ballast_Union", 68.8, 55.8, 4.1, 6.2, 1.2, chamfer_top_mm=0.30, center_y_mm=TERM_CENTER_Y_MM,
    )
    apply_boolean(brass, ballast, "UNION")
    # -X ESP32 RF relief pocket strictly inside 71.4 mm diffuser opening (X in [-35.2, -20.8], Z <= 3.5 mm)
    apply_boolean(brass, make_cutter_box("Term_V3_RF_Relief", (14.4, 28.0, 4.0), (-28.0, 28.0, 5.5)), "DIFFERENCE")
    # 5-pin Mill-Max 829 tail relief pocket (Z <= 4.20 mm)
    apply_boolean(brass, make_cutter_box("Term_V3_Pogo_Relief", (17.0, 10.0, 3.0), (0.0, 7.5, 5.7)), "DIFFERENCE")
    finalize_cad_shading(brass, 26.0)
    register_component(
        brass, registry, coll_plinth, "OWO-V3-BAS-001", "weighted_base",
        designator="MECH-TERM-BAS", verbose_name="OwO Terminal V3 CNC Satin-Brass Weighted Base",
        value_or_spec="78.0 x 67.0 mm (Z = 1.00-4.50 skirt + ballast w/ RF & pogo pockets)",
        subsystem="OwO Terminal V3 Plinth",
    )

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
        make_chamfered_slab("Term_V3_Diff_Cut", 71.4, 60.4, 3.5, 8.0, 1.0, center_y_mm=TERM_CENTER_Y_MM),
        "DIFFERENCE",
    )
    finalize_cad_shading(diffuser, 26.0)
    register_component(
        diffuser, registry, coll_plinth, "OWO-V3-DIF-001", "diffuser_rim",
        designator="MECH-TERM-DIF", verbose_name="OwO Terminal V3 Coplanar Smoky PC Diffuser Rim",
        value_or_spec="76.8 x 65.8 x 2.20 mm (Z = 4.50-6.70 mm, 0.00 mm step)",
        subsystem="OwO Terminal V3 Plinth",
    )

    # 2. Shell, 2.41" AMOLED Module, Rear Same Sky CES-693118 Speaker & Captive N52 Magnets
    shell = _build_terminal_v3_shell(mats)
    register_component(
        shell, registry, coll_enclosure, "OWO-V3-SHL-001", "cnc_enclosure",
        designator="MECH-TERM-SHL", verbose_name="OwO Terminal S1-Audio V3 CNC 6061-T6 Shell",
        value_or_spec="78.0 x 67.0 x 50.0 mm (35 deg ramp, 6x flank ribs, rear micro-dot grille)",
        subsystem="OwO Terminal V3 Enclosure",
    )

    amoled = _build_terminal_v3_amoled_module(mats)
    register_component(
        amoled, registry, coll_enclosure, "BOE-B024JMV-N50-6DP0", "display_module",
        designator="DISP1", verbose_name="2.41-Inch 600x450 RM690B0 QSPI AMOLED Module",
        value_or_spec="51.56 x 38.72 mm Path B Flush Cover Glass + Active OLED",
        subsystem="OwO Terminal V3 Display",
    )

    spk_builder = MultiMaterialMeshBuilder("OwO_Terminal_V3_Speaker_CES693118")
    spk_builder.add_box((69.6, 17.9, 31.0), (0.0, 0.0, 0.0), bevel_mm=0.80, mat=mats["speaker_abs"])
    spk_builder.add_box((50.0, 1.0, 21.0), (0.0, 9.45, 0.0), bevel_mm=0.15, mat=mats["poron"])
    speaker = spk_builder.build(loc_xyz_mm=(0.0, 54.55, 30.00), split_angle_deg=28.0)
    register_component(
        speaker, registry, coll_enclosure, "CES-693118-34L200", "rear_speaker",
        designator="SPK1", verbose_name="Same Sky Factory-Sealed Rear-Firing Speaker",
        value_or_spec="69.6 x 31.0 x 17.9 mm 4 Ohm 3W F0 = 300 Hz + 1.0 mm Poron Gasket",
        subsystem="OwO Terminal V3 Audio",
    )

    for tag, mx, pol in (("Left", -MAGNET_X_MM, "North"), ("Right", +MAGNET_X_MM, "South")):
        mag_builder = MultiMaterialMeshBuilder(f"OwO_Terminal_V3_Dock_Magnet_{tag}_N52")
        mag_builder.add_cylinder(MAGNET_DIAM_MM, MAGNET_THICK_MM, "Y", (0.0, 0.0, 0.0), segs=32, bevel_mm=0.14, mat=mats["nickel"])
        mag = mag_builder.build(loc_xyz_mm=(mx, MAGNET_SKIN_MM + MAGNET_THICK_MM * 0.5, MAGNET_Z_MM), split_angle_deg=34.0)
        register_component(
            mag, registry, coll_enclosure, "METRIC-N52-D8X3", "dock_magnet",
            designator=f"MAG-TERM-{tag[0]}", verbose_name=f"OwO Terminal V3 Captive N52 Magnet ({tag})",
            value_or_spec=f"Dia 8.0 x 3.0 mm N52 Ni-Cu-Ni ({pol} pole)", subsystem="OwO Terminal V3 Dock",
        )

    # 3. Co-leveled 70.0 x 48.0 mm Motherboard (Z = 7.30..8.90 mm) + ESP32-S3 + 5-Pin Mill-Max 829 + Rear USB-C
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
        mat=mats["pcb_black"],
    )
    register_component(
        pcb, registry, coll_pcb, "OWO-V3-PCB-001", "pcb_bare",
        designator="PCB-TERM", verbose_name="OwO Terminal V3 4-Layer Matte Black ENIG Motherboard",
        value_or_spec="70.0 x 48.0 x 1.60 mm FR-4 Matte Black LPI + ENIG 2U\" + White Silk (Z = 7.30-8.90 mm)", subsystem="OwO Terminal V3 PCB",
    )

    esp_builder = MultiMaterialMeshBuilder("OwO_Terminal_V3_ESP32_S3_Module")
    esp_builder.add_box((25.5, 18.0, 0.80), (0.0, 0.0, 0.40), bevel_mm=0.08, mat=mats["ic_epoxy"])
    esp_builder.add_box((18.0, 17.6, 2.30), (+3.6, 0.0, 0.80 + 1.15), bevel_mm=0.22, mat=mats["rf_shield"])
    for k in range(4):
        esp_builder.add_box((5.2, 1.4, 0.08), (-9.0, -5.0 + k * 3.3, 0.84), mat=mats["gold"])
    esp = esp_builder.build(loc_xyz_mm=(-21.8, 28.0, Z_PCB_TOP_MM), split_angle_deg=26.0)
    register_component(
        esp, registry, coll_pcb, "ESP32-S3-WROOM-1-N16R8", "mcu_module",
        designator="U-TERM-1", verbose_name="Espressif ESP32-S3-WROOM-1-N16R8 MCU Module",
        value_or_spec="16 MB Flash / 8 MB Octal PSRAM (-X Antenna Keepout)", subsystem="OwO Terminal V3 PCB",
    )

    # ADR-0012 5-Pin Mill-Max 829-22-005-20-001101: recessed behind Y = 0.00, TH tails inside PCB (Y = 7.00 mm)
    pogo_builder = MultiMaterialMeshBuilder("OwO_Terminal_V3_Mill_Max_829_Pogo_Header")
    pogo_builder.add_box((12.70, 4.40, 4.19), (0.0, 0.0, 0.0), bevel_mm=0.14, mat=mats["insulator"])
    tail_bot_local = (Z_PCB_TOP_MM - 3.05) - Z_POGO_CENTER_MM
    for px in POGO_PIN_XS_MM:
        pogo_builder.add_cylinder(1.38, 2.20, "Y", (px, -2.50, 0.0), segs=16, mat=mats["gold"])
        pogo_builder.add_cylinder(0.95, 1.40, "Y", (px, -3.90, 0.0), segs=16, bevel_mm=0.25, mat=mats["gold"])
        pogo_builder.add_cylinder(0.65, abs(tail_bot_local), "Z", (px, +2.00, tail_bot_local * 0.5), segs=12, mat=mats["gold"])
    # Anchored at Y = 5.00 -> plunger tips end at Y = 5.00 - 4.60 = +0.40 mm (recessed!), tails at Y = +7.00 mm inside PCB!
    pogo_829 = pogo_builder.build(loc_xyz_mm=(0.0, 5.00, Z_POGO_CENTER_MM), split_angle_deg=28.0)
    register_component(
        pogo_829, registry, coll_pcb, "829-22-005-20-001101", "front_pogo_connector",
        designator="J-TERM-POGO", verbose_name="Mill-Max 829 5-Pin Spring Pogo Dock Header",
        value_or_spec="5-Pin 2.54 mm Pitch R/A Spring Header (Z_pogo = 11.44 mm)", subsystem="OwO Terminal V3 PCB",
        extra_props={"pin_count": POGO_PIN_COUNT},
    )

    # Rear dual GCT USB4105-GF-A aligned flush behind V3 Y = 67.0 mm rear wall (Y_center = 61.50 mm)
    for sx, name, desig, vname in (
        (-14.0, "OwO_Terminal_V3_Host_USBC_Receptacle", "J-TERM-HOST", "Terminal Host Upstream USB-C Receptacle"),
        (+14.0, "OwO_Terminal_V3_Hub_Port1_USBC_Receptacle", "J-TERM-HUB1", "Terminal Hub Port 1 Downstream USB-C Receptacle"),
    ):
        usbc_builder = MultiMaterialMeshBuilder(name)
        usbc_builder.add_box((8.94, 7.35, 3.16), (0.0, 0.0, 0.0), bevel_mm=0.35, mat=mats["steel"])
        usbc_builder.add_box((6.60, 5.20, 0.72), (0.0, 0.50, 0.0), mat=mats["insulator"])
        usbc_obj = usbc_builder.build(loc_xyz_mm=(sx, 61.50, TERM_USBC_Z_MM), split_angle_deg=28.0)
        register_component(
            usbc_obj, registry, coll_pcb, "USB4105-GF-A", "rear_usbc_connector",
            designator=desig, verbose_name=vname,
            value_or_spec=f"16-Pin USB 2.0 Type-C (X = {sx:+.1f} mm, Z = 10.5 mm)", subsystem="OwO Terminal V3 PCB",
        )

    return {
        "root_collection": term_root,
        "shell": shell,
        "diffuser": diffuser,
        "brass": brass,
        "foot": foot,
        "pogo_header": pogo_829,
        "objects": registry,
    }


def build_docked_system_scene(mats=None, cad_exports_dir=None):
    """Build the complete docked OwO Terminal S1-Audio (V3) + 2x1 OwO Pad scene (78 x 107 x 50 mm)."""
    if mats is None:
        mats = create_studio_materials()

    system_coll = get_or_create_collection("OwO_Docked_System")
    pad_scene = build_owo_pad_scene(
        mats=mats,
        parent_collection=system_coll,
        cad_exports_dir=cad_exports_dir,
    )
    terminal_scene = _try_import_external_terminal_v3(mats, system_coll)
    if terminal_scene is None:
        terminal_scene = _build_standalone_terminal_v3(mats, system_coll)

    if cad_exports_dir is not None:
        apply_cad_overrides(terminal_scene["objects"], exports_dir=cad_exports_dir)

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


# Category-driven blowout offsets for Terminal V3 (works for both fallback & external #32 modules!)
TERMINAL_BLOWOUT_CATEGORY_OFFSETS_MM = {
    "silicone_foot": (0.0, 0.0, 0.0),
    "weighted_base": (0.0, 0.0, 14.0),
    "diffuser_rim": (0.0, 0.0, 32.0),
    "pcb_bare": (0.0, 0.0, 50.0),
    "mcu_module": (0.0, 0.0, 62.0),
    "active_ic": (0.0, 0.0, 62.0),
    "front_pogo_connector": (0.0, -14.0, 64.0),
    "rear_usbc_connector": (0.0, 14.0, 64.0),
    "rear_speaker": (0.0, 28.0, 88.0),
    "cnc_enclosure": (0.0, 0.0, 118.0),
    "dock_magnet": (0.0, -14.0, 118.0),
}


def _terminal_blowout_offset_for(obj):
    """Return non-overlapping (dx, dy, dz) mm explosion offset for any Terminal V3 object."""
    category = str(obj.get("bom_category", ""))
    if category == "display_module":
        vec = Vector((0.0, 0.0, 118.0)) + TERM_RAMP_NORMAL * 58.0
        return (vec.x, vec.y, vec.z)
    if category in TERMINAL_BLOWOUT_CATEGORY_OFFSETS_MM:
        return TERMINAL_BLOWOUT_CATEGORY_OFFSETS_MM[category]
    return (0.0, 0.0, 74.0)


def apply_docked_system_blowout(docked_scene, pad_forward_gap_mm=72.0):
    """Explode BOTH Terminal V3 and OwO Pad side-by-side along the Y dock axis with zero AABB overlaps."""
    apply_pad_full_blowout(docked_scene["pad"], base_shift_xyz_mm=(0.0, -pad_forward_gap_mm, 0.0))
    for obj in docked_scene["terminal"]["objects"].values():
        set_object_visible(obj, True)
        set_nominal_offset_mm(obj, _terminal_blowout_offset_for(obj))
    bpy.context.view_layer.update()


def _parse_cli_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build combined docked OwO Terminal V3 + OwO Pad scene.")
    parser.add_argument("--export-glb", default=None, help="Output path for docked system .glb")
    parser.add_argument("--manifest", default=None, help="Output path for docked components_manifest.json")
    parser.add_argument(
        "--cad-dir",
        "--fusion-dir",
        dest="cad_dir",
        default=None,
        help="Optional build123d / KiCad export directory",
    )
    return parser.parse_args(argv)


def main():
    args = _parse_cli_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    docked = build_docked_system_scene(cad_exports_dir=args.cad_dir)
    apply_docked_assembled(docked)
    all_objects = {**docked["pad"]["objects"], **docked["terminal"]["objects"]}
    if args.manifest:
        manifest = export_components_manifest(
            all_objects,
            args.manifest,
            assembly_name="OwO Docked System (Terminal S1-Audio V3 + 2x1 OwO Pad)",
            envelope_mm=[BODY_WIDTH_MM, PAD_DEPTH_MM + TERM_DEPTH_MM, TERM_HEIGHT_MM],
        )
        print(f"[Manifest] Exported {manifest['total_component_count']} docked components -> {args.manifest}")
    if args.export_glb:
        export_scene_glb(all_objects.values(), args.export_glb)
        print(f"[GLB] Exported Docked System ({len(all_objects)} components) -> {args.export_glb}")


if __name__ == "__main__":
    main()
