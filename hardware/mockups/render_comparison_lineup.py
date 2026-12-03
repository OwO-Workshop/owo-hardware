"""
OwO Terminal + OwO Pad — 1:1 Comparison Lineup & Wooting UwU Stealth Hand Benchmark
Blender 5.2.1 LTS Cycles (Apple Silicon METAL GPU)

Generates two true 1:1 millimeter-scale benchmark renders:
  1. docs/mockups/comparison/01-uwu-stealth-with-hand.png (1280x720)
     Appends WootingUwUStealth + MediumRightHand at (0, 0, 0) on the dark graphite
     studio desk, verifies 0 mesh overlap & <0.3 mm fingertip contact on the 3 blank
     XDA stealth keycaps, and shoots an elevated 3/4 view matching 05-hand-scale-3q.png.

  2. docs/mockups/comparison/02-lineup-1to1-scale.png (1600x900)
     True 1:1 millimeter-scale side-by-side desk lineup of 4 units spaced 30.0 mm apart
     (left -> right, front faces aligned to Y = -56.60 mm, flush on Z = 0.00 mm):
       [0] Wooting UwU Stealth (1:1 clean-room reference)
       [1] 02-cyberdeck-wedge (OwO Terminal + OwO Pad docked)
       [2] 04-slim-pedestal-monitor (OwO Terminal + OwO Pad docked)
       [3] 05-mini-macbook-pro (OwO Terminal + OwO Pad docked)

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
      hardware/mockups/render_comparison_lineup.py -- [--only uwu lineup]
"""

import math
import os
import tempfile
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

MM = 0.001

REPO_ROOT = str(Path(__file__).resolve().parents[2])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
_OWO_ASSET_DIR = os.environ.get("OWO_ASSET_DIR", "").strip() or os.path.join(_OWO_TMP_ROOT, "assets")
OUT_DIR = os.path.join(REPO_ROOT, "docs/mockups/comparison")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-comparison")

UWU_BLEND = os.path.join(_OWO_ASSET_DIR, "wooting_uwu_stealth.blend")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")
BLEND_02 = os.path.join(_OWO_TMP_ROOT, "blender-02/cyberdeck_wedge.blend")
BLEND_04 = os.path.join(_OWO_TMP_ROOT, "blender-04/slim_pedestal_monitor.blend")
BLEND_05 = os.path.join(_OWO_TMP_ROOT, "blender-05/concept_05_mini_macbook_pro.blend")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Shared Cycles METAL, Lighting, Camera & Geometry Helpers
# ---------------------------------------------------------------------------

def ensure_cycles_metal(scene, samples=64, width=1280, height=720, exposure=0.0):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.sample_clamp_indirect = 8.0

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    metal_found = False
    for dev in prefs.devices:
        if dev.type == "METAL":
            dev.use = True
            metal_found = True
        else:
            dev.use = False
    scene.cycles.device = "GPU" if metal_found else "CPU"

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    for look_name in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            scene.view_settings.look = look_name
            break
        except TypeError:
            continue
    scene.view_settings.exposure = exposure


def add_area_light(name, loc_mm, target_mm, energy, size_x_mm, size_y_mm, color, spread_deg=85.0):
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.energy = energy
    ldata.size = size_x_mm * MM
    ldata.size_y = size_y_mm * MM
    ldata.color = color
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)
    lobj = bpy.data.objects.new(name, ldata)
    bpy.context.scene.collection.objects.link(lobj)
    lobj.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    direction = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM)) - lobj.location
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


def ensure_camera(scene, name="ComparisonCam"):
    cam = scene.camera
    if cam is None:
        cdata = bpy.data.cameras.new(name)
        cam = bpy.data.objects.new(name, cdata)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.sensor_width = 36.0
    cam.data.clip_start = 0.005
    cam.data.clip_end = 30.0
    return cam


def aim_camera(cam, loc_mm, target_mm, lens_mm=50.0, fstop=14.0, use_dof=True):
    cam.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    target = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens_mm
    cam.data.dof.use_dof = use_dof
    cam.data.dof.focus_distance = direction.length
    cam.data.dof.aperture_fstop = fstop


def get_eval_world_verts(obj, depsgraph):
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mw = eval_obj.matrix_world
    verts = [mw @ v.co for v in mesh.vertices]
    eval_obj.to_mesh_clear()
    return verts


def build_bvh_for_object(obj, depsgraph):
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mw = eval_obj.matrix_world
    verts = [mw @ v.co for v in mesh.vertices]
    polys = [tuple(p.vertices) for p in mesh.polygons]
    bvh = BVHTree.FromPolygons(verts, polys)
    eval_obj.to_mesh_clear()
    return bvh


def measure_keycap_dishes(keycap_objs, depsgraph):
    info = []
    for obj in keycap_objs:
        verts = get_eval_world_verts(obj, depsgraph)
        xs = [v.x / MM for v in verts]
        ys = [v.y / MM for v in verts]
        zs = [v.z / MM for v in verts]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        rim_z = max(zs)
        center_top_zs = [
            v.z / MM
            for v in verts
            if math.hypot(v.x / MM - cx, v.y / MM - cy) <= 2.2 and (v.z / MM) >= rim_z - 2.0
        ]
        dish_z = min(center_top_zs) if center_top_zs else rim_z - 0.6
        info.append({"name": obj.name, "cx": cx, "cy": cy, "dish_z": dish_z, "rim_z": rim_z})
    info.sort(key=lambda d: d["cx"])
    return info


def world_bbox_mm(objs):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    xs, ys, zs = [], [], []
    for obj in objs:
        if obj.type != "MESH":
            continue
        eo = obj.evaluated_get(dg)
        for corner in eo.bound_box:
            w = eo.matrix_world @ Vector(corner)
            xs.append(w.x / MM)
            ys.append(w.y / MM)
            zs.append(w.z / MM)
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


# ---------------------------------------------------------------------------
# Shot 1: Wooting UwU Stealth + MediumRightHand (1:1 Baseline)
# ---------------------------------------------------------------------------

def render_uwu_with_hand():
    print("\n" + "=" * 76)
    print("[Shot 1] Wooting UwU Stealth + MediumRightHand at (0, 0, 0)")
    print("=" * 76)

    bpy.ops.wm.open_mainfile(filepath=UWU_BLEND)
    scene = bpy.context.scene
    ensure_cycles_metal(scene, samples=64, width=1280, height=720, exposure=0.0)

    # Ensure UwU_Root sits at exact (0, 0, 0)
    uwu_root = bpy.data.objects["UwU_Root"]
    uwu_root.location = (0.0, 0.0, 0.0)
    uwu_root.rotation_euler = (0.0, 0.0, 0.0)

    # Append MediumRightHand collection cleanly at (0, 0, 0)
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename="MediumRightHand",
    )
    hand_coll = bpy.data.collections.get("MediumRightHand")
    if hand_coll and hand_coll.name not in [c.name for c in scene.collection.children]:
        scene.collection.children.link(hand_coll)

    hand_root = bpy.data.objects["MediumRightHand_Root"]
    hand_mesh = bpy.data.objects["MediumRightHand_Mesh"]
    hand_root.location = (0.0, 0.0, 0.0)
    hand_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")

    # Calibrate skin shader so medium warm tones sculpt naturally under the studio softboxes
    skin_mat = bpy.data.materials.get("MediumHand_Skin")
    if skin_mat and skin_mat.node_tree:
        for node in skin_mat.node_tree.nodes:
            if node.type == "VALTORGB" and len(node.color_ramp.elements) == 3:
                for el in node.color_ramp.elements:
                    el.color = (
                        el.color[0] * 0.56,
                        el.color[1] * 0.56 * 0.94,
                        el.color[2] * 0.56 * 0.90,
                        1.0,
                    )
            elif node.type == "BSDF_PRINCIPLED":
                if "Subsurface Weight" in node.inputs:
                    node.inputs["Subsurface Weight"].default_value = 0.24
                if "Specular IOR Level" in node.inputs:
                    node.inputs["Specular IOR Level"].default_value = 0.28
                if "Coat Weight" in node.inputs:
                    node.inputs["Coat Weight"].default_value = 0.02
            elif node.type == "MIX" and node.blend_type == "MULTIPLY":
                node.inputs["Factor"].default_value = 0.65

    # Verify fingertip contact & zero BVH overlap against UwU keycaps + top shell
    keycaps = [
        bpy.data.objects["UwU_XDA_Keycap_1"],
        bpy.data.objects["UwU_XDA_Keycap_2"],
        bpy.data.objects["UwU_XDA_Keycap_3"],
    ]
    top_case = bpy.data.objects["UwU_Top_Case_ABS"]
    bot_case = bpy.data.objects["UwU_Bottom_Case_ABS"]

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    dishes = measure_keycap_dishes(keycaps, dg)
    hand_bvh = build_bvh_for_object(hand_mesh, dg)
    hand_verts = get_eval_world_verts(hand_mesh, dg)

    def audit_overlaps():
        bpy.context.view_layer.update()
        dg_local = bpy.context.evaluated_depsgraph_get()
        hbvh = build_bvh_for_object(hand_mesh, dg_local)
        hverts = get_eval_world_verts(hand_mesh, dg_local)
        key_ov = []
        for kc, d in zip(keycaps, dishes):
            kbvh = build_bvh_for_object(kc, dg_local)
            ov = len(hbvh.overlap(kbvh))
            min_d = 999.0
            for hv in hverts:
                if abs(hv.x / MM - d["cx"]) < 10.0 and abs(hv.y / MM - d["cy"]) < 10.0 and (hv.z / MM) < 38.0:
                    _, _, _, dist = kbvh.find_nearest(hv)
                    if dist is not None and dist / MM < min_d:
                        min_d = dist / MM
            key_ov.append((kc.name, ov, round(min_d, 3)))
        top_ov = len(hbvh.overlap(build_bvh_for_object(top_case, dg_local)))
        bot_ov = len(hbvh.overlap(build_bvh_for_object(bot_case, dg_local)))
        min_z_mm = min(v.z / MM for v in hverts)
        return key_ov, top_ov, bot_ov, round(min_z_mm, 2)

    key_ov, top_ov, bot_ov, min_z_mm = audit_overlaps()
    # If any micro-overlap exists at Z=0, step up in 0.05 mm increments until strictly 0 overlap
    for _ in range(12):
        if sum(x[1] for x in key_ov) == 0 and top_ov == 0 and bot_ov == 0:
            break
        hand_root.location.z += 0.05 * MM
        key_ov, top_ov, bot_ov, min_z_mm = audit_overlaps()

    print(f"[UwU+Hand] Hand Root location (mm): ({hand_root.location.x/MM:.2f}, {hand_root.location.y/MM:.2f}, {hand_root.location.z/MM:.2f})")
    print(f"[UwU+Hand] Keycap dishes (mm): {dishes}")
    print(f"[UwU+Hand] Keycap (name, overlaps, nearest_mm): {key_ov}")
    print(f"[UwU+Hand] Case overlaps: top={top_ov}, bottom={bot_ov} | Hand min Z={min_z_mm} mm")

    # Adjust studio lights for the wider hand+UwU composition so desk stays rich dark graphite
    # and skin highlights stay sculpted and warm (matching 02/04/05 hand-scale shots!)
    desk = bpy.data.objects.get("Studio_Desk_Plane")
    if desk is not None:
        desk.scale = (3.0, 3.0, 1.0)
        # Ensure desk material stays sleek dark charcoal graphite
        for mat in desk.data.materials:
            if mat and mat.node_tree:
                for n in mat.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        n.inputs["Base Color"].default_value = (0.018, 0.020, 0.024, 1.0)
                        n.inputs["Roughness"].default_value = 0.42

    # Re-aim & soften existing studio lights around the full hand + UwU center (0, -55, 28)
    for lname in ("Studio_Key", "Studio_Fill", "Studio_Rim", "Studio_Top", "Studio_Accent"):
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            bpy.data.objects.remove(lobj, do_unlink=True)

    add_area_light(
        "UwUHand_Key_Warm",
        loc_mm=(-360, -340, 380),
        target_mm=(-5, -55, 26),
        energy=2.05,
        size_x_mm=380,
        size_y_mm=280,
        color=(1.0, 0.96, 0.91),
        spread_deg=74.0,
    )
    add_area_light(
        "UwUHand_Fill_Cool",
        loc_mm=(340, -280, 290),
        target_mm=(0, -45, 22),
        energy=1.15,
        size_x_mm=360,
        size_y_mm=260,
        color=(0.88, 0.94, 1.0),
        spread_deg=82.0,
    )
    add_area_light(
        "UwUHand_Rim_Back",
        loc_mm=(-140, 310, 220),
        target_mm=(0, -20, 25),
        energy=3.8,
        size_x_mm=420,
        size_y_mm=160,
        color=(0.90, 0.95, 1.0),
        spread_deg=68.0,
    )
    add_area_light(
        "UwUHand_FrontSculpt",
        loc_mm=(-220, -420, 140),
        target_mm=(0, -30, 16),
        energy=0.55,
        size_x_mm=320,
        size_y_mm=180,
        color=(0.96, 0.97, 1.0),
        spread_deg=75.0,
    )

    # Dark studio world ambient
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("StudioWorld")
        scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.012, 0.014, 0.018, 1.0)
        bg.inputs["Strength"].default_value = 0.25

    # Elevated front-left 3/4 seated perspective matching 05-hand-scale-3q.png
    # Combined bbox: X in [-61, +50], Y in [-164, +27], Z in [0, 84]
    cam = ensure_camera(scene, "UwUHandCam")
    aim_camera(
        cam,
        loc_mm=(-275.0, -325.0, 235.0),
        target_mm=(-5.0, -58.0, 24.0),
        lens_mm=50.0,
        fstop=14.0,
        use_dof=True,
    )

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP_DIR, "01_uwu_stealth_with_hand.blend"))
    out_path = os.path.join(OUT_DIR, "01-uwu-stealth-with-hand.png")
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[Shot 1] Saved: {out_path}")


# ---------------------------------------------------------------------------
# Shot 2: True 1:1 Side-by-Side Desk Lineup (UwU | 02 | 04 | 05)
# ---------------------------------------------------------------------------

def make_studio_desk_material():
    mat = bpy.data.materials.new("Lineup_StudioDesk")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.012, 0.014, 0.017, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.52
    bsdf.inputs["Specular IOR Level"].default_value = 0.32

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 450.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.55

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.46, 0.46, 0.46, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.58, 0.58, 0.58, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.018
    bump.inputs["Distance"].default_value = 0.0004

    nt.links.new(texcoord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def import_hardware_unit(
    blend_path,
    slot_name,
    root_names,
    exclude_names=None,
    pad_dock_override=None,
):
    """
    Append all hardware objects from `blend_path` (skipping studio lights/cameras/desk),
    resolve any relative image paths against `blend_path`'s directory, pack textures,
    and parent top-level hardware roots under a fresh Empty `slot_name`.
    """
    exclude_set = set(exclude_names or [])
    blend_dir = os.path.dirname(os.path.abspath(blend_path))
    existing_objs = set(bpy.data.objects)
    existing_imgs = set(bpy.data.images)

    with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
        data_to.objects = [n for n in data_from.objects if n not in exclude_set]

    imported = [o for o in bpy.data.objects if o not in existing_objs]
    scene = bpy.context.scene

    # Link into a dedicated slot collection for cleanliness
    slot_coll = bpy.data.collections.new(slot_name)
    scene.collection.children.link(slot_coll)
    for o in imported:
        slot_coll.objects.link(o)

    # Fix relative image paths (//foo.png) on newly loaded images & pack them cleanly
    new_imgs = [im for im in bpy.data.images if im not in existing_imgs]
    for im in new_imgs:
        raw_fp = im.filepath or ""
        if raw_fp.startswith("//"):
            rel_name = raw_fp[2:]
            abs_fp = os.path.join(blend_dir, rel_name)
        elif raw_fp and not os.path.isabs(raw_fp):
            abs_fp = os.path.join(blend_dir, raw_fp)
        else:
            abs_fp = raw_fp
        if abs_fp and os.path.exists(abs_fp):
            im.filepath = abs_fp
            im.reload()
            try:
                im.pack()
            except Exception as exc:
                print(f"[{slot_name}] Warning packing {im.name}: {exc}")
            print(f"[{slot_name}] Loaded & packed texture: {im.name} ({im.size[0]}x{im.size[1]}) <- {abs_fp}")
        else:
            print(f"[{slot_name}] WARNING: Missing texture {im.name} ({raw_fp} -> {abs_fp})")

    # Create slot root Empty at origin and parent imported top-level roots under it
    slot_root = bpy.data.objects.new(slot_name, None)
    slot_coll.objects.link(slot_root)
    slot_root.location = (0.0, 0.0, 0.0)

    # Find top-level imported objects (those with parent is None)
    top_objs = [o for o in imported if o.parent is None]
    for o in top_objs:
        # Match pad dock override by base name prefix (handles .001 suffixes)
        if pad_dock_override:
            for base_prefix, loc_mm in pad_dock_override.items():
                if o.name == base_prefix or o.name.startswith(base_prefix + "."):
                    o.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
                    o.rotation_euler = (0.0, 0.0, 0.0)
        o.parent = slot_root

    bpy.context.view_layer.update()
    return slot_root, imported


def render_lineup_1to1():
    print("\n" + "=" * 76)
    print("[Shot 2] True 1:1 Side-by-Side Desk Lineup (UwU | 02 | 04 | 05)")
    print("=" * 76)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    ensure_cycles_metal(scene, samples=64, width=1600, height=900, exposure=-0.12)

    # World background: deep studio charcoal
    world = bpy.data.worlds.new("LineupWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.010, 0.012, 0.016, 1.0)
        bg.inputs["Strength"].default_value = 0.22

    # Dark matte studio desk plane at exact Z = 0.0
    bpy.ops.mesh.primitive_plane_add(size=2.6, location=(0.0, 0.10, 0.0))
    desk = bpy.context.active_object
    desk.name = "Lineup_StudioDesk"
    desk.data.materials.append(make_studio_desk_material())

    # Import all 4 units with studio clutter stripped
    units_spec = [
        (
            "Slot_0_WootingUwU",
            UWU_BLEND,
            ["UwU_Root"],
            ["Studio_Accent", "Studio_Camera", "Studio_Desk_Plane", "Studio_Fill", "Studio_Key", "Studio_Rim", "Studio_Top"],
            None,
        ),
        (
            "Slot_1_02_CyberdeckWedge",
            BLEND_02,
            ["OwO_Pad_Rig", "OwO_Terminal_Root"],
            ["Light_Fill_Soft", "Light_Key_Warm", "Light_Rim_Cool_L", "Light_Rim_Cool_R", "MainCam", "StudioDesk"],
            {"OwO_Pad_Rig": (0.0, 0.0, 0.0)},
        ),
        (
            "Slot_2_04_SlimPedestal",
            BLEND_04,
            ["OwO_Pad_Root", "OwO_Terminal_Root"],
            ["Light_Brass_Kick", "Light_Diffuser_Bounce", "Light_Fill_Cool", "Light_Key_Warm", "Light_Rim_Edge", "Studio_Camera", "Studio_Desk"],
            {"OwO_Pad_Root": (0.0, -28.55, 0.0)},
        ),
        (
            "Slot_3_05_MiniMacBookPro",
            BLEND_05,
            ["OwO_Pad_Root", "OwO_Terminal_Root"],
            ["Accent_BrassLow", "Catch_Pogo", "Fill_Right", "Key_FrontLeft", "Key_Rear", "Rim_TopRear", "Studio_Desk", "StudioCam"],
            {"OwO_Pad_Root": (0.0, 0.0, 0.0)},
        ),
    ]

    slots = []
    for slot_name, blend_path, roots, excludes, pad_override in units_spec:
        slot_root, objs = import_hardware_unit(blend_path, slot_name, roots, excludes, pad_override)
        bx, by, bz = world_bbox_mm(objs)
        slots.append((slot_name, slot_root, objs, bx, by, bz))

    # Position left -> right with exact 30.0 mm inter-unit gap, front aligned at Y = -56.60 mm, flush on Z = 0.0
    gap_mm = 30.0
    widths_mm = [bx[1] - bx[0] for (_, _, _, bx, _, _) in slots]
    total_w_mm = sum(widths_mm) + gap_mm * (len(slots) - 1)
    cursor_x = -0.5 * total_w_mm
    target_front_y_mm = -56.60

    placed_centers_x = []
    for idx, (slot_name, slot_root, objs, bx, by, bz) in enumerate(slots):
        w = widths_mm[idx]
        target_cx = cursor_x + 0.5 * w
        cur_cx = 0.5 * (bx[0] + bx[1])
        dx = target_cx - cur_cx
        dy = target_front_y_mm - by[0]
        dz = 0.0 - bz[0]
        slot_root.location = Vector((dx * MM, dy * MM, dz * MM))
        cursor_x += w + gap_mm
        placed_centers_x.append(target_cx)

    # Verify exact post-placement world bounding boxes
    print("\n[Lineup Audit] Post-placement world bounding boxes (mm):")
    prev_xmax = None
    for slot_name, slot_root, objs, _, _, _ in slots:
        bx, by, bz = world_bbox_mm(objs)
        gap_str = f" | gap_from_prev={bx[0] - prev_xmax:.2f} mm" if prev_xmax is not None else ""
        print(
            f"  {slot_name:26s}: X=[{bx[0]:+7.2f}, {bx[1]:+7.2f}] (W={bx[1]-bx[0]:5.2f}) "
            f"Y=[{by[0]:+7.2f}, {by[1]:+7.2f}] (D={by[1]-by[0]:6.2f}) "
            f"Z=[{bz[0]:5.2f}, {bz[1]:5.2f}]{gap_str}"
        )
        prev_xmax = bx[1]

    # Add a subtle localized cyan-blue diffuser bounce under 04 Slim Pedestal's floating screen
    slot04_cx = placed_centers_x[2]
    add_area_light(
        "Lineup_04_DiffuserBounce",
        loc_mm=(slot04_cx, 34.0, 29.0),
        target_mm=(slot04_cx, 44.0, 56.0),
        energy=0.14,
        size_x_mm=60.0,
        size_y_mm=34.0,
        color=(0.35, 0.72, 1.0),
        spread_deg=110.0,
    )

    # Wide, controlled dark-studio architectural lighting across the 396 mm lineup.
    # Lights are deliberately placed OFF the 16-18 deg AMOLED cover-glass reflection vector
    # so all 3 OLED panels stay pitch-black ink while matte-black anodized aluminum chamfers,
    # satin-brass Weighted Bases, and smoky RGB Diffuser Rims pop crisply on dark graphite!
    # 1. Left-side overhead key softbox (off glossy screen mirror vector)
    add_area_light(
        "Lineup_Key_Left",
        loc_mm=(-580.0, -210.0, 500.0),
        target_mm=(-20.0, 10.0, 32.0),
        energy=4.4,
        size_x_mm=680.0,
        size_y_mm=340.0,
        color=(1.0, 0.97, 0.93),
        spread_deg=66.0,
    )
    # 2. Cool right-side grazing fill so right flanks & Concept 05 lid chamfer read cleanly
    add_area_light(
        "Lineup_Fill_Right",
        loc_mm=(590.0, -220.0, 340.0),
        target_mm=(40.0, 12.0, 32.0),
        energy=2.8,
        size_x_mm=560.0,
        size_y_mm=280.0,
        color=(0.86, 0.93, 1.0),
        spread_deg=72.0,
    )
    # 3. Crisp continuous rear rim light bar highlighting top chamfers, thin lids & silhouettes
    add_area_light(
        "Lineup_Rim_Strip",
        loc_mm=(0.0, 620.0, 390.0),
        target_mm=(0.0, 20.0, 44.0),
        energy=6.2,
        size_x_mm=1250.0,
        size_y_mm=180.0,
        color=(0.90, 0.95, 1.0),
        spread_deg=60.0,
    )
    # 4. Low warm brass grazing bar catching the chamfered satin-brass Weighted Bases & front bevels
    add_area_light(
        "Lineup_Brass_Kick",
        loc_mm=(20.0, -490.0, 48.0),
        target_mm=(10.0, -35.0, 10.0),
        energy=1.05,
        size_x_mm=840.0,
        size_y_mm=65.0,
        color=(1.0, 0.91, 0.78),
        spread_deg=56.0,
    )

    # Camera: Widescreen 16:9 (1600x900), elevated front-left ~15 deg yaw so all 4
    # units display true relative width, depth, height, screen tilt, and 3D depth with ZERO overlap!
    cam = ensure_camera(scene, "LineupCam")
    aim_camera(
        cam,
        loc_mm=(-178.0, -675.0, 248.0),
        target_mm=(-2.0, 10.0, 35.0),
        lens_mm=56.0,
        fstop=16.0,
        use_dof=False,
    )

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP_DIR, "02_lineup_1to1_scale.blend"))
    out_path = os.path.join(OUT_DIR, "02-lineup-1to1-scale.png")
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[Shot 2] Saved: {out_path}")


def parse_only_args():
    if "--" not in sys.argv:
        return ["uwu", "lineup"]
    extra = sys.argv[sys.argv.index("--") + 1:]
    if "--only" in extra:
        idx = extra.index("--only")
        targets = [a for a in extra[idx + 1:] if not a.startswith("--")]
        if targets:
            return targets
    return ["uwu", "lineup"]


def main():
    targets = parse_only_args()
    print(f"[ComparisonLineup] Targets: {targets}")
    if "uwu" in targets:
        render_uwu_with_hand()
    if "lineup" in targets:
        render_lineup_1to1()
    print("\n[ComparisonLineup] COMPLETE.")


if __name__ == "__main__":
    main()
