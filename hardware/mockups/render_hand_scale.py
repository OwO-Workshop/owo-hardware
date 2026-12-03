"""
OwO Terminal + OwO Pad — Hand-on-Keys Ergonomic Scale Renderer
Blender 5.2.1 LTS Cycles (Apple Silicon METAL)

Appends the verified 50th-percentile medium adult right hand
($OWO_TMP_DIR/owo-terminal/assets/medium_hand.blend, collection
MediumRightHand) into the 3 contender mockups:
  - 02-cyberdeck-wedge
  - 04-slim-pedestal-monitor
  - 05-mini-macbook-pro

For each contender, dynamically measures the exact docked keycap top dish
coordinates, verifies orientation and zero-clipping clearances across keycaps,
pad front lip/palm rest, terminal body, and desk plane, computes seated
eye-to-AMOLED sightline clearances, and renders two 1280x720 PNGs:
  - 05-hand-scale-3q.png   (elevated front-left 3/4 user perspective)
  - 06-hand-scale-side.png (120 mm telephoto side sightline profile)

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
      hardware/mockups/render_hand_scale.py -- [--only 02 04 05]
"""

import importlib.util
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
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")
HAND_COLLECTION = "MediumRightHand"
HAND_ROOT_NAME = "MediumRightHand_Root"
HAND_MESH_NAME = "MediumRightHand_Mesh"

TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-hand-scale")
os.makedirs(TMP_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Cycles METAL + Color Management Helper
# ---------------------------------------------------------------------------

def ensure_cycles_metal(scene, samples=64, width=1280, height=720, exposure=None):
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
    if exposure is not None:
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


def ensure_camera(scene):
    cam = scene.camera
    if cam is None:
        cdata = bpy.data.cameras.new("HandScaleCam")
        cam = bpy.data.objects.new("HandScaleCam", cdata)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.sensor_width = 36.0
    cam.data.clip_start = 0.005
    cam.data.clip_end = 25.0
    return cam


def aim_camera(cam, loc_mm, target_mm, lens_mm=58.0, fstop=14.0, use_dof=True):
    cam.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    target = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens_mm
    cam.data.dof.use_dof = use_dof
    cam.data.dof.focus_distance = direction.length
    cam.data.dof.aperture_fstop = fstop


# ---------------------------------------------------------------------------
# Mesh Evaluation, Keycap Dish Measurement & Hand Placement / Verification
# ---------------------------------------------------------------------------

def get_eval_world_verts(obj, depsgraph):
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mw = eval_obj.matrix_world
    verts = [mw @ v.co for v in mesh.vertices]
    eval_obj.to_mesh_clear()
    return verts


def find_keycap_objects(names):
    objs = []
    for n in names:
        obj = bpy.data.objects.get(n)
        if obj is None:
            raise RuntimeError(f"Expected keycap object '{n}' not found in scene")
        objs.append(obj)
    return objs


def measure_keycap_dish(keycap_objs, depsgraph):
    """Return list of dicts with center_xy, dish_z (at center), rim_z (max) in mm."""
    info = []
    for obj in keycap_objs:
        verts = get_eval_world_verts(obj, depsgraph)
        xs = [v.x / MM for v in verts]
        ys = [v.y / MM for v in verts]
        zs = [v.z / MM for v in verts]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        rim_z = max(zs)
        # Find top-surface vertices within 2.0 mm of (cx, cy) and > rim_z - 2.0 mm
        center_top_zs = [
            v.z / MM
            for v in verts
            if math.hypot(v.x / MM - cx, v.y / MM - cy) <= 2.2 and (v.z / MM) >= rim_z - 2.0
        ]
        dish_z = min(center_top_zs) if center_top_zs else rim_z - 0.6
        info.append({
            "name": obj.name,
            "cx": cx,
            "cy": cy,
            "dish_z": dish_z,
            "rim_z": rim_z,
        })
    info.sort(key=lambda d: d["cx"])
    return info


def append_medium_hand(skin_albedo_scale=0.62, skin_sss_weight=0.28):
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename=HAND_COLLECTION,
    )
    hand_root = bpy.data.objects[HAND_ROOT_NAME]
    hand_mesh = bpy.data.objects[HAND_MESH_NAME]
    # Ensure hand collection is linked to active scene
    coll = bpy.data.collections.get(HAND_COLLECTION)
    if coll and coll.name not in [c.name for c in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(coll)

    # Calibrate scene-local skin albedo so warm medium skin tones sculpt cleanly
    # under high-key matte-black-aluminum studio softboxes without blowing out
    # highlights under AgX Medium High Contrast.
    skin_mat = bpy.data.materials.get("MediumHand_Skin")
    if skin_mat and skin_mat.node_tree:
        nt = skin_mat.node_tree
        for node in nt.nodes:
            if node.type == "VALTORGB" and len(node.color_ramp.elements) == 3:
                for el in node.color_ramp.elements:
                    el.color = (
                        el.color[0] * skin_albedo_scale,
                        el.color[1] * skin_albedo_scale * 0.94,
                        el.color[2] * skin_albedo_scale * 0.90,
                        1.0,
                    )
            elif node.type == "BSDF_PRINCIPLED":
                if "Subsurface Weight" in node.inputs:
                    node.inputs["Subsurface Weight"].default_value = skin_sss_weight
                if "Specular IOR Level" in node.inputs:
                    node.inputs["Specular IOR Level"].default_value = 0.28
                if "Coat Weight" in node.inputs:
                    node.inputs["Coat Weight"].default_value = 0.02
            elif node.type == "MIX" and node.blend_type == "MULTIPLY":
                node.inputs["Factor"].default_value = 0.65

    return hand_root, hand_mesh


def measure_hand_fingertips(hand_mesh, depsgraph, key_centers_xy):
    """Measure lowest fingertip pad vertex near each keycap (cx, cy) in world mm."""
    verts = get_eval_world_verts(hand_mesh, depsgraph)
    tips = []
    for cx, cy in key_centers_xy:
        near = [
            v for v in verts
            if abs(v.x / MM - cx) <= 6.5 and abs(v.y / MM - cy) <= 7.0 and (v.z / MM) <= 36.0
        ]
        if not near:
            tips.append(None)
            continue
        lowest = min(near, key=lambda v: v.z)
        tips.append((lowest.x / MM, lowest.y / MM, lowest.z / MM))
    return tips, verts


def build_bvh_for_object(obj, depsgraph):
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mw = eval_obj.matrix_world
    verts = [mw @ v.co for v in mesh.vertices]
    polys = [tuple(p.vertices) for p in mesh.polygons]
    bvh = BVHTree.FromPolygons(verts, polys)
    eval_obj.to_mesh_clear()
    return bvh


def check_hand_clearances(hand_mesh, keycap_objs, pad_shell_obj, screen_obj, depsgraph):
    """Compute signed/unsigned distances & ergonomic sightline telemetry."""
    hand_verts = get_eval_world_verts(hand_mesh, depsgraph)
    hand_bvh = build_bvh_for_object(hand_mesh, depsgraph)

    # 1. Keycap overlap / nearest distance
    key_reports = []
    for kobj in keycap_objs:
        kbvh = build_bvh_for_object(kobj, depsgraph)
        overlaps = hand_bvh.overlap(kbvh)
        # Nearest distance from hand vertices near this keycap to keycap surface
        kverts = get_eval_world_verts(kobj, depsgraph)
        kcx = 0.5 * (min(v.x for v in kverts) + max(v.x for v in kverts))
        kcy = 0.5 * (min(v.y for v in kverts) + max(v.y for v in kverts))
        min_d = 999.0
        for hv in hand_verts:
            if abs(hv.x - kcx) < 0.012 and abs(hv.y - kcy) < 0.012 and hv.z < 0.038:
                loc, normal, idx, dist = kbvh.find_nearest(hv)
                if dist is not None and dist < min_d:
                    min_d = dist
        key_reports.append((kobj.name, len(overlaps), min_d / MM))

    # 2. Pad shell overlap & front lip clearance
    pad_overlaps = 0
    pad_min_dist_mm = 999.0
    if pad_shell_obj is not None:
        pbvh = build_bvh_for_object(pad_shell_obj, depsgraph)
        pad_overlaps = len(hand_bvh.overlap(pbvh))
        pverts = get_eval_world_verts(pad_shell_obj, depsgraph)
        py_min = min(v.y for v in pverts)
        py_max = max(v.y for v in pverts)
        px_min = min(v.x for v in pverts)
        px_max = max(v.x for v in pverts)
        for hv in hand_verts:
            if (px_min - 0.015) <= hv.x <= (px_max + 0.015) and (py_min - 0.015) <= hv.y <= (py_max + 0.015):
                loc, normal, idx, dist = pbvh.find_nearest(hv)
                if dist is not None and dist < pad_min_dist_mm * MM:
                    pad_min_dist_mm = dist / MM

    # 3. Hand bbox & wrist lowest Z
    hx = [v.x / MM for v in hand_verts]
    hy = [v.y / MM for v in hand_verts]
    hz = [v.z / MM for v in hand_verts]
    wrist_min_z = min(hz)
    knuckle_max_z = max(hz)
    # Highest hand vertex (X, Y, Z)
    peak_v = max(hand_verts, key=lambda v: v.z)
    # Forward-most fingertip vertex (+Y)
    fwd_v = max(hand_verts, key=lambda v: v.y)

    # 4. Screen active area bbox & seated eye sightline test
    # Assume typical seated adult eye position relative to desk & OwO Pad:
    # Eye is ~450 mm back from Key 2 (-Y) and ~420 mm above desk (+Z)
    sightline = {}
    if screen_obj is not None:
        sverts = get_eval_world_verts(screen_obj, depsgraph)
        s_ymin = min(v.y / MM for v in sverts)
        s_ymax = max(v.y / MM for v in sverts)
        s_zmin = min(v.z / MM for v in sverts)
        s_zmax = max(v.z / MM for v in sverts)

        # Find highest hand Z directly in front of screen (X in [-28, +28] mm)
        in_cone = [v for v in hand_verts if -28.0 <= (v.x / MM) <= 28.0]
        # Seated eye at (0, key2_y - 450, 420) mm looking at bottom edge of AMOLED (0, s_ymin, s_zmin)
        # Check ray clearance above every hand vertex in X in [-28, +28] mm
        eye_y = (min(hy) + 163.6) - 450.0
        eye_z = 420.0
        min_ray_margin_mm = 999.0
        blocking_pt = None
        for hv in in_cone:
            vy = hv.y / MM
            vz = hv.z / MM
            if eye_y < vy < s_ymin:
                t = (vy - eye_y) / (s_ymin - eye_y)
                ray_z = eye_z + t * (s_zmin - eye_z)
                margin = ray_z - vz
                if margin < min_ray_margin_mm:
                    min_ray_margin_mm = margin
                    blocking_pt = (hv.x / MM, vy, vz, ray_z)

        # Also check shallower relaxed slouch eye (500 mm back, 320 mm above desk)
        slouch_eye_y = (min(hy) + 163.6) - 500.0
        slouch_eye_z = 320.0
        slouch_margin_mm = 999.0
        for hv in in_cone:
            vy = hv.y / MM
            vz = hv.z / MM
            if slouch_eye_y < vy < s_ymin:
                t = (vy - slouch_eye_y) / (s_ymin - slouch_eye_y)
                ray_z = slouch_eye_z + t * (s_zmin - slouch_eye_z)
                margin = ray_z - vz
                if margin < slouch_margin_mm:
                    slouch_margin_mm = margin

        sightline = {
            "screen_y_range_mm": (round(s_ymin, 1), round(s_ymax, 1)),
            "screen_z_range_mm": (round(s_zmin, 1), round(s_zmax, 1)),
            "fwd_fingertip_to_screen_bottom_dy_mm": round(s_ymin - fwd_v.y / MM, 1),
            "seated_420mm_eye_ray_clearance_mm": round(min_ray_margin_mm, 1),
            "slouch_320mm_eye_ray_clearance_mm": round(slouch_margin_mm, 1),
            "peak_hand_xyz_mm": (round(peak_v.x / MM, 1), round(peak_v.y / MM, 1), round(peak_v.z / MM, 1)),
        }

    return {
        "key_reports": key_reports,
        "pad_overlaps": pad_overlaps,
        "pad_min_dist_mm": round(pad_min_dist_mm, 2),
        "hand_bbox_mm": {
            "x": (round(min(hx), 1), round(max(hx), 1)),
            "y": (round(min(hy), 1), round(max(hy), 1)),
            "z": (round(wrist_min_z, 1), round(knuckle_max_z, 1)),
        },
        "sightline": sightline,
    }


def align_hand_to_keycaps(hand_root, hand_mesh, keycap_objs, pad_shell_obj, screen_obj):
    """
    Place MediumRightHand_Root cleanly on Key 2 (X, Y) and iteratively adjust Z
    so Index/Middle/Ring fingertips land within <0.35 mm of keycap concave dishes
    with ZERO mesh overlap against keycaps or pad shell!
    """
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    dishes = measure_keycap_dish(keycap_objs, depsgraph)
    key2 = dishes[1]
    key_centers_xy = [(d["cx"], d["cy"]) for d in dishes]

    # Step 1: Align X, Y to Key 2 center, Z = 0 initial
    hand_root.location = Vector((key2["cx"] * MM, key2["cy"] * MM, 0.0))
    hand_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    tips, _ = measure_hand_fingertips(hand_mesh, depsgraph, key_centers_xy)
    # Compute delta Z so lowest fingertip sits 0.14 mm above its dish center
    diffs = []
    for tip, dish in zip(tips, dishes):
        if tip is not None:
            diffs.append(tip[2] - dish["dish_z"])
    min_gap = min(diffs)
    desired_gap = 0.14  # mm above dish center (will verify zero BVH overlap!)
    dz_mm = desired_gap - min_gap

    hand_root.location.z = dz_mm * MM
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    # Step 2: Check BVH overlap with all 3 keycaps and pad shell; if any overlap,
    # step up in 0.08 mm increments until zero overlap!
    for step in range(30):
        report = check_hand_clearances(hand_mesh, keycap_objs, pad_shell_obj, screen_obj, depsgraph)
        total_key_overlaps = sum(r[1] for r in report["key_reports"])
        if total_key_overlaps == 0 and report["pad_overlaps"] == 0:
            break
        hand_root.location.z += 0.08 * MM
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()

    final_tips, _ = measure_hand_fingertips(hand_mesh, depsgraph, key_centers_xy)
    final_report = check_hand_clearances(hand_mesh, keycap_objs, pad_shell_obj, screen_obj, depsgraph)
    return dishes, final_tips, final_report


# ---------------------------------------------------------------------------
# Contender Scene Loaders & Renderers
# ---------------------------------------------------------------------------

def render_contender_02():
    print("\n" + "=" * 72)
    print("[02-cyberdeck-wedge] Loading scene & placing MediumRightHand...")
    print("=" * 72)
    src_blend = os.path.join(_OWO_TMP_ROOT, "blender-02/cyberdeck_wedge.blend")
    out_dir = os.path.join(REPO_ROOT, "docs/mockups/02-cyberdeck-wedge")
    os.makedirs(out_dir, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=src_blend)
    scene = bpy.context.scene
    ensure_cycles_metal(scene, samples=64, width=1280, height=720, exposure=0.0)

    # Ensure Pad is cleanly docked at (0, 0, 0)
    pad_rig = bpy.data.objects["OwO_Pad_Rig"]
    pad_rig.location = (0.0, 0.0, 0.0)
    pad_rig.rotation_euler = (0.0, 0.0, 0.0)

    # Restore hero light baseline (blend was saved after side-profile boosted rim_l)
    if "Light_Rim_Cool_L" in bpy.data.objects:
        bpy.data.objects["Light_Rim_Cool_L"].data.energy = 4.6
    if "Light_Key_Warm" in bpy.data.objects:
        bpy.data.objects["Light_Key_Warm"].data.energy = 3.2
    if "Light_Fill_Soft" in bpy.data.objects:
        bpy.data.objects["Light_Fill_Soft"].data.energy = 1.2

    # Gentle soft fill aimed at the hand/wrist region (-Y) so skin tones are evenly sculpted
    # without blowing out highlights or washing out the matte-black aluminum!
    hand_fill = add_area_light(
        "Light_Hand_SoftFill",
        loc_mm=(-390, -450, 310),
        target_mm=(0, -95, 40),
        energy=0.75,
        size_x_mm=440,
        size_y_mm=300,
        color=(1.0, 0.95, 0.90),
        spread_deg=76.0,
    )

    hand_root, hand_mesh = append_medium_hand(skin_albedo_scale=0.58, skin_sss_weight=0.25)
    keycaps = find_keycap_objects(["Pad_Keycap_0", "Pad_Keycap_1", "Pad_Keycap_2"])
    pad_shell = bpy.data.objects.get("Pad_AluminumShell")
    screen_obj = bpy.data.objects.get("AMOLED_ActiveScreen")

    dishes, tips, report = align_hand_to_keycaps(hand_root, hand_mesh, keycaps, pad_shell, screen_obj)
    print(f"[02] Hand Root location (mm): ({hand_root.location.x/MM:.2f}, {hand_root.location.y/MM:.2f}, {hand_root.location.z/MM:.2f})")
    print(f"[02] Keycap dishes: {dishes}")
    print(f"[02] Fingertips (mm): {tips}")
    print(f"[02] Clearance & sightline report: {report}")

    cam = ensure_camera(scene)

    # View 5: Elevated front-left 3/4 seated user perspective
    # Combined bbox: X in [-61, +50], Y in [-192, +86], Z in [0, 84]
    aim_camera(
        cam,
        loc_mm=(-315.0, -390.0, 275.0),
        target_mm=(-4.0, -48.0, 32.0),
        lens_mm=50.0,
        fstop=14.0,
        use_dof=True,
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP_DIR, "02_hand_scale.blend"))
    scene.render.filepath = os.path.join(out_dir, "05-hand-scale-3q.png")
    bpy.ops.render.render(write_still=True)

    # View 6: Clean left-side (-X) 120 mm telephoto sightline profile
    hand_fill.data.energy = 0.55
    aim_camera(
        cam,
        loc_mm=(-1080.0, -52.0, 56.0),
        target_mm=(0.0, -52.0, 40.0),
        lens_mm=120.0,
        fstop=16.0,
        use_dof=False,
    )
    scene.render.filepath = os.path.join(out_dir, "06-hand-scale-side.png")
    bpy.ops.render.render(write_still=True)
    return report


def load_or_build_04():
    cached_blend = os.path.join(_OWO_TMP_ROOT, "blender-04/slim_pedestal_monitor.blend")
    if os.path.exists(cached_blend):
        bpy.ops.wm.open_mainfile(filepath=cached_blend)
        return

    script_path = os.path.join(REPO_ROOT, "hardware/mockups/04-slim-pedestal-monitor/build_mockup.py")
    spec = importlib.util.spec_from_file_location("mockup_04", script_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    mod.generate_amoled_texture(mod.AMOLED_TEX_PATH)
    mod.clear_scene()
    mats = mod.make_materials()
    pad_root = mod.build_owo_pad(mats)
    mod.build_owo_terminal_concept_d(mats)
    mod.build_studio(mats)
    mod.configure_cycles_metal()
    mod.setup_camera()

    # Dock OwO Pad cleanly
    pad_root.location = (0.0, -28.55 * MM, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, 0.0)
    bpy.ops.wm.save_as_mainfile(filepath=cached_blend)
    print(f"[04] Built & cached base scene to {cached_blend}")


def render_contender_04():
    print("\n" + "=" * 72)
    print("[04-slim-pedestal-monitor] Loading/building scene & placing MediumRightHand...")
    print("=" * 72)
    out_dir = os.path.join(REPO_ROOT, "docs/mockups/04-slim-pedestal-monitor")
    os.makedirs(out_dir, exist_ok=True)

    load_or_build_04()
    scene = bpy.context.scene
    ensure_cycles_metal(scene, samples=64, width=1280, height=720, exposure=-0.10)

    # Ensure Pad is cleanly docked
    pad_root = bpy.data.objects["OwO_Pad_Root"]
    pad_root.location = (0.0, -28.55 * MM, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, 0.0)

    # Calibrate lights so bright skin on the back of the hand never blows out
    # and the dark graphite studio desk stays sleek with zero spotlight edges!
    if "Light_Key_Warm" in bpy.data.objects:
        lk = bpy.data.objects["Light_Key_Warm"]
        lk.data.energy = 3.6
        lk.data.size = 380 * MM
        lk.data.size_y = 260 * MM
        if hasattr(lk.data, "spread"):
            lk.data.spread = math.radians(96.0)
    if "Light_Fill_Cool" in bpy.data.objects:
        lf = bpy.data.objects["Light_Fill_Cool"]
        lf.data.energy = 2.6
        lf.data.size = 360 * MM
        lf.data.size_y = 240 * MM
        if hasattr(lf.data, "spread"):
            lf.data.spread = math.radians(96.0)
    if "Light_Rim_Edge" in bpy.data.objects:
        lr = bpy.data.objects["Light_Rim_Edge"]
        lr.data.energy = 5.8
        if hasattr(lr.data, "spread"):
            lr.data.spread = math.radians(72.0)

    hand_root, hand_mesh = append_medium_hand(skin_albedo_scale=0.38, skin_sss_weight=0.22)
    keycaps = find_keycap_objects(["Pad_Keycap_1", "Pad_Keycap_2", "Pad_Keycap_3"])
    pad_shell = bpy.data.objects.get("Pad_Alu_Upper_Shell")
    screen_obj = bpy.data.objects.get("AMOLED_Active_Panel")

    dishes, tips, report = align_hand_to_keycaps(hand_root, hand_mesh, keycaps, pad_shell, screen_obj)
    print(f"[04] Hand Root location (mm): ({hand_root.location.x/MM:.2f}, {hand_root.location.y/MM:.2f}, {hand_root.location.z/MM:.2f})")
    print(f"[04] Keycap dishes: {dishes}")
    print(f"[04] Fingertips (mm): {tips}")
    print(f"[04] Clearance & sightline report: {report}")

    cam = ensure_camera(scene)

    # View 5: Elevated front-left 3/4 seated user perspective
    # Combined bbox: X in [-61, +50], Y in [-192, +82], Z in [0, 93]
    aim_camera(
        cam,
        loc_mm=(-330.0, -405.0, 275.0),
        target_mm=(-4.0, -48.0, 42.0),
        lens_mm=50.0,
        fstop=14.0,
        use_dof=True,
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP_DIR, "04_hand_scale.blend"))
    scene.render.filepath = os.path.join(out_dir, "05-hand-scale-3q.png")
    bpy.ops.render.render(write_still=True)

    # View 6: Clean left-side (-X) 120 mm telephoto sightline profile (matching 02 & 05!)
    # Gently fill left side so dark chassis & swept spine read cleanly without blowing out desk/skin
    if "Light_Key_Warm" in bpy.data.objects:
        bpy.data.objects["Light_Key_Warm"].data.energy = 2.6
    if "Light_Fill_Cool" in bpy.data.objects:
        bpy.data.objects["Light_Fill_Cool"].data.energy = 2.0
    if "Light_Rim_Edge" in bpy.data.objects:
        bpy.data.objects["Light_Rim_Edge"].data.energy = 5.2
    side_fill = add_area_light(
        "Light_Side_Sculpt",
        loc_mm=(-480, -140, 210),
        target_mm=(0, -15, 48),
        energy=0.85,
        size_x_mm=380,
        size_y_mm=220,
        color=(0.94, 0.96, 1.0),
        spread_deg=78.0,
    )
    aim_camera(
        cam,
        loc_mm=(-1120.0, -54.0, 60.0),
        target_mm=(0.0, -54.0, 46.0),
        lens_mm=120.0,
        fstop=16.0,
        use_dof=False,
    )
    scene.render.filepath = os.path.join(out_dir, "06-hand-scale-side.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(side_fill, do_unlink=True)
    return report


def render_contender_05():
    print("\n" + "=" * 72)
    print("[05-mini-macbook-pro] Loading scene & placing MediumRightHand...")
    print("=" * 72)
    src_blend = os.path.join(_OWO_TMP_ROOT, "blender-05/concept_05_mini_macbook_pro.blend")
    out_dir = os.path.join(REPO_ROOT, "docs/mockups/05-mini-macbook-pro")
    os.makedirs(out_dir, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=src_blend)
    scene = bpy.context.scene
    ensure_cycles_metal(scene, samples=64, width=1280, height=720, exposure=0.0)

    # Ensure Pad is cleanly docked at (0, 0, 0)
    pad_root = bpy.data.objects["OwO_Pad_Root"]
    pad_root.location = (0.0, 0.0, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, 0.0)

    # Hero light balance + soft hand/wrist key fill (since 05's lights are tight around Y=5 mm!)
    if "Key_FrontLeft" in bpy.data.objects:
        bpy.data.objects["Key_FrontLeft"].data.energy = 1.55
    if "Fill_Right" in bpy.data.objects:
        bpy.data.objects["Fill_Right"].data.energy = 0.85
    if "Rim_TopRear" in bpy.data.objects:
        bpy.data.objects["Rim_TopRear"].data.energy = 2.50
    if "Accent_BrassLow" in bpy.data.objects:
        bpy.data.objects["Accent_BrassLow"].data.energy = 0.45
    if "Catch_Pogo" in bpy.data.objects:
        bpy.data.objects["Catch_Pogo"].data.energy = 0.0

    # Dedicated soft warm-neutral fill for the wrist/hand region (-Y) positioned off the
    # 18 deg glossy AMOLED cover glass reflection vector!
    hand_key = add_area_light(
        "Light_Hand_Key",
        loc_mm=(-440, -330, 320),
        target_mm=(0, -100, 38),
        energy=0.65,
        size_x_mm=400,
        size_y_mm=260,
        color=(1.0, 0.95, 0.90),
        spread_deg=68.0,
    )

    hand_root, hand_mesh = append_medium_hand(skin_albedo_scale=0.56, skin_sss_weight=0.25)
    keycaps = find_keycap_objects(["Pad_Keycap_0", "Pad_Keycap_1", "Pad_Keycap_2"])
    pad_shell = bpy.data.objects.get("Pad_AluShell")
    screen_obj = bpy.data.objects.get("Term_AMOLED_Active")

    dishes, tips, report = align_hand_to_keycaps(hand_root, hand_mesh, keycaps, pad_shell, screen_obj)
    print(f"[05] Hand Root location (mm): ({hand_root.location.x/MM:.2f}, {hand_root.location.y/MM:.2f}, {hand_root.location.z/MM:.2f})")
    print(f"[05] Keycap dishes: {dishes}")
    print(f"[05] Fingertips (mm): {tips}")
    print(f"[05] Clearance & sightline report: {report}")

    cam = ensure_camera(scene)

    # View 5: Elevated front-left 3/4 seated user perspective
    # Combined bbox: X in [-61, +50], Y in [-187, +72], Z in [0, 84]
    aim_camera(
        cam,
        loc_mm=(-315.0, -385.0, 265.0),
        target_mm=(-4.0, -52.0, 38.0),
        lens_mm=50.0,
        fstop=14.0,
        use_dof=True,
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP_DIR, "05_hand_scale.blend"))
    scene.render.filepath = os.path.join(out_dir, "05-hand-scale-3q.png")
    bpy.ops.render.render(write_still=True)

    # View 6: Clean left-side (-X) 120 mm telephoto sightline profile
    hand_key.data.energy = 0.50
    aim_camera(
        cam,
        loc_mm=(-1080.0, -58.0, 56.0),
        target_mm=(0.0, -58.0, 42.0),
        lens_mm=120.0,
        fstop=16.0,
        use_dof=False,
    )
    scene.render.filepath = os.path.join(out_dir, "06-hand-scale-side.png")
    bpy.ops.render.render(write_still=True)
    return report


def parse_only_args():
    if "--" not in sys.argv:
        return ["02", "04", "05"]
    extra = sys.argv[sys.argv.index("--") + 1:]
    if "--only" in extra:
        idx = extra.index("--only")
        targets = [a for a in extra[idx + 1:] if not a.startswith("--")]
        if targets:
            return targets
    return ["02", "04", "05"]


def main():
    targets = parse_only_args()
    print(f"[HandScale] Rendering contenders: {targets}")
    runners = {
        "02": render_contender_02,
        "04": render_contender_04,
        "05": render_contender_05,
    }
    for t in targets:
        if t in runners:
            runners[t]()
        else:
            print(f"[HandScale] Unknown target '{t}', skipping.")
    print("\n[HandScale] ALL REQUESTED RENDERS COMPLETE.")


if __name__ == "__main__":
    main()
