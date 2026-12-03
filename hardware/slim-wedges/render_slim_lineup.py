"""
OwO Terminal — Speakerless Slim Wedges (S1–S4) 1:1 Bulk Comparison Lineup Renderer
Blender 5.2.1 LTS Cycles (Apple Silicon METAL GPU, 80 spp + OIDN, AgX - Punchy, 1600x900)

Lines up 6 hardware assemblies left -> right at EXACT 1:1 millimeter scale on one
woven charcoal wool-felt desk mat (Y_front = -40.0 mm aligned across all 6 units,
24.0 mm inter-unit spacing, flush on Z = 0.0 mm):
  1. 1:1 Real LEGO Part 3039 + Part 2412b  (15.8 x 23.8 x  9.6 mm)
  2. ADR-0009 Speaker Wedge Reference      (80.0 x 120.0 x 76.0 mm)
  3. S1 Pure 02 Slim (35 deg + 6x ribs)    (78.0 x  98.0 x 47.0 mm)
  4. S2 Subtle Chin Slim (35 deg + chin)   (78.0 x  98.0 x 55.0 mm)
  5. S3 Ultra-Compact 33 deg Razor Prism   (80.0 x  92.0 x 43.0 mm)
  6. S4 Exact 5.00x LEGO 3039 + 2412b      (80.0 x 120.0 x 48.0 mm)

Output:
  docs/slim-wedges/comparison/01-bulk-comparison-lineup.png
Packed .blend:
  $OWO_TMP_DIR/owo-terminal/slim-lineup/slim_bulk_comparison_lineup.blend

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender --background \
    --python hardware/slim-wedges/render_slim_lineup.py -- --samples 80
"""

import math
import os
import tempfile
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Vector

MM = 0.001

REPO_ROOT = str(Path(__file__).resolve().parents[2])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
OUT_DIR = os.path.join(REPO_ROOT, "docs/slim-wedges/comparison")
OUT_PNG = os.path.join(OUT_DIR, "01-bulk-comparison-lineup.png")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "slim-lineup")

BLEND_ADR0009 = os.path.join(_OWO_TMP_ROOT, "buildable-r01-lego/r01_lego_wedge_pro.blend")
BLEND_S1 = os.path.join(_OWO_TMP_ROOT, "slim-s01/s01_slim.blend")
BLEND_S2 = os.path.join(_OWO_TMP_ROOT, "slim-s02/s02_slim.blend")
BLEND_S3 = os.path.join(_OWO_TMP_ROOT, "slim-s03/s03_slim.blend")
BLEND_S4 = os.path.join(_OWO_TMP_ROOT, "slim-s04/s04_slim.blend")

GAP_MM = 24.0
FRONT_Y_MM = -40.0


def parse_args():
    samples = 80
    argv = sys.argv
    if "--" in argv:
        extra = argv[argv.index("--") + 1:]
        for i, tok in enumerate(extra):
            if tok == "--samples" and i + 1 < len(extra):
                samples = int(extra[i + 1])
    return samples


def ensure_cycles_metal(scene, samples=80, width=1600, height=900, exposure=0.05):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.012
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
    for look_name in ("AgX - Punchy", "Punchy", "AgX - Medium High Contrast"):
        try:
            scene.view_settings.look = look_name
            break
        except TypeError:
            continue
    scene.view_settings.exposure = exposure


def get_subtree(root_obj):
    out = [root_obj]
    for ch in root_obj.children:
        out.extend(get_subtree(ch))
    return out


def remove_subtree(root_obj):
    if root_obj is None:
        return
    for obj in reversed(get_subtree(root_obj)):
        if obj.name in bpy.data.objects:
            bpy.data.objects.remove(obj, do_unlink=True)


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
    if not xs:
        raise RuntimeError("No mesh vertices found for bounding box computation")
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


def ensure_slot_parent(slot_name, root_objs):
    slot = bpy.data.objects.new(slot_name, None)
    bpy.context.scene.collection.objects.link(slot)
    slot.location = (0.0, 0.0, 0.0)
    slot.rotation_euler = (0.0, 0.0, 0.0)
    for r in root_objs:
        r.parent = slot
    return slot


def append_unit_from_blend(blend_path, slot_name, keep_roots, drop_substrs=()):
    """
    Append ONLY the specified root empties + their descendants from `blend_path`,
    resolving any unpacked relative image paths against `blend_path`'s directory.
    """
    blend_dir = os.path.dirname(os.path.abspath(blend_path))
    existing_objs = set(bpy.data.objects)
    existing_imgs = set(bpy.data.images)

    # First load all objects from the blend that are NOT studio/env/hand/camera/light/lego
    skip_exact = {
        "BG_WalnutAccent",
        "Desk_Environment",
        "DeskMat_Felt",
        "Desk_WalnutSurface",
        "Desk_FarMonitorRiser",
        "Desk_BackWall",
        "Desk_SideStudioSweep",
        "S3_Desk_Environment",
        "Fill_RightCard",
        "Flank_RibGrazingKicker",
        "Dock_DetailGlint",
        "Key_WindowSoftbox",
        "ProductCam",
        "Rim_WarmDeskEdge",
        "SideProfile_RimKicker",
        "SideProfile_StudioBackdrop",
        "Top_EdgeStrip",
        "MediumRightHand_Root",
        "MediumRightHand_Rig",
        "MediumRightHand_Mesh",
    }
    skip_prefixes = (
        "LEGO_",
        "S3_LEGO_",
        "Braided_USBC_Cable",
        "Cable_",
        "S01_Braided_",
        "S01_Cable_",
        "S2_Braided_",
        "S2_Cable_",
        "S3_Braided_",
        "S3_Cable_",
        "S3_Desk",
        "Desk_",
        "DeskMat_",
        "MediumRightHand",
    )

    with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
        chosen = []
        for name in data_from.objects:
            if name in skip_exact:
                continue
            if any(name.startswith(p) for p in skip_prefixes):
                continue
            if any(sub in name for sub in drop_substrs):
                continue
            chosen.append(name)
        data_to.objects = chosen

    imported = [o for o in bpy.data.objects if o not in existing_objs]
    for o in imported:
        if o.name not in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.link(o)

    # Keep only the requested root subtrees; prune any stray objects
    matched_roots = []
    for o in imported:
        base_name = o.name.split(".")[0]
        if o.parent is None and base_name in keep_roots:
            matched_roots.append(o)

    if len(matched_roots) != len(keep_roots):
        found_names = [o.name for o in imported if o.parent is None]
        raise RuntimeError(
            f"[{slot_name}] Expected roots {keep_roots}, matched {[r.name for r in matched_roots]} "
            f"(all imported top-level: {found_names})"
        )

    keep_set = set()
    for r in matched_roots:
        for obj in get_subtree(r):
            keep_set.add(obj)

    for o in list(imported):
        if o not in keep_set or any(sub in o.name for sub in drop_substrs):
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)

    kept_objs = [o for o in keep_set if o.name in bpy.data.objects]
    for o in kept_objs:
        o.hide_viewport = False
        o.hide_render = False

    # Resolve & reload any newly imported images (critical for ADR-0009 unpacked textures!)
    new_imgs = [im for im in bpy.data.images if im not in existing_imgs]
    for im in new_imgs:
        if im.packed_file is not None:
            continue
        raw_fp = im.filepath
        if raw_fp.startswith("//"):
            candidate = os.path.join(blend_dir, raw_fp[2:])
        elif raw_fp:
            candidate = raw_fp
        else:
            candidate = os.path.join(blend_dir, im.name.split(".")[0])
        if os.path.exists(candidate):
            im.filepath = candidate
            im.reload()
            try:
                im.pack()
            except Exception:
                pass
            print(f"[{slot_name}] Resolved & packed image: {im.name} <- {candidate}")

    slot = ensure_slot_parent(slot_name, matched_roots)
    return slot, kept_objs


def polish_amoled_materials():
    """Ensure every OLED active screen across all 5 units renders pure #000000 vibrant emissive."""
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        if "ActiveScreen" not in obj.name:
            continue
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes or not mat.node_tree:
                continue
            nt = mat.node_tree
            tex_img = None
            for node in nt.nodes:
                if node.type == "TEX_IMAGE" and node.image is not None:
                    tex_img = node.image
                    try:
                        node.image.colorspace_settings.name = "sRGB"
                    except Exception:
                        pass
                elif node.type == "BSDF_PRINCIPLED":
                    node.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
                    node.inputs["Roughness"].default_value = 0.04
                    if "Specular IOR Level" in node.inputs:
                        node.inputs["Specular IOR Level"].default_value = 0.03
                    if "Coat Weight" in node.inputs:
                        node.inputs["Coat Weight"].default_value = 0.0
                    if "Emission Strength" in node.inputs:
                        node.inputs["Emission Strength"].default_value = 2.65
            print(f"[OLED] Verified {obj.name} -> mat={mat.name}, img={tex_img.name if tex_img else None}, size={tuple(tex_img.size) if tex_img else None}")

    # Anti-reflective coated optical cover glass (deep black ink, crisp micro-bezel edge, zero white glare)
    for obj in bpy.data.objects:
        if obj.type != "MESH" or "CoverGlass" not in obj.name:
            continue
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes or not mat.node_tree:
                continue
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    node.inputs["Base Color"].default_value = (0.002, 0.0025, 0.003, 1.0)
                    node.inputs["Roughness"].default_value = 0.03
                    if "Specular IOR Level" in node.inputs:
                        node.inputs["Specular IOR Level"].default_value = 0.06
                    if "Coat Weight" in node.inputs:
                        node.inputs["Coat Weight"].default_value = 0.04


def add_area_light(name, loc_mm, target_mm, energy, size_x_mm, size_y_mm, color, spread_deg=82.0):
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


def aim_camera(cam, loc_mm, target_mm, lens_mm=50.0, fstop=11.0, use_dof=True):
    cam.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    target = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_width = 36.0
    cam.data.lens = lens_mm
    cam.data.clip_start = 0.005
    cam.data.clip_end = 30.0
    cam.data.dof.use_dof = use_dof
    cam.data.dof.focus_distance = direction.length
    cam.data.dof.aperture_fstop = fstop


def main():
    samples = parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)

    # Start from S4's packed studio blend (gives us the woven charcoal felt mat, walnut desk,
    # S4 Terminal + Pad, AND the exact 1:1 Real LEGO Part 3039 + Part 2412b!).
    bpy.ops.wm.open_mainfile(filepath=BLEND_S4)
    scene = bpy.context.scene

    # Clean out hand, braided cable, old lights, and side-profile backdrop from base S4 blend
    for name in (
        "MediumRightHand_Root",
        "Braided_USBC_Cable",
        "SideProfile_StudioBackdrop",
        "Key_WindowSoftbox",
        "Rim_WarmDeskEdge",
        "Fill_RightCard",
        "Top_EdgeStrip",
        "BG_WalnutAccent",
        "SideProfile_RimKicker",
    ):
        remove_subtree(bpy.data.objects.get(name))

    # Remove any leftover stray lights
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    # Widen & extend the woven charcoal wool-felt desk mat cleanly past bottom frame edge,
    # keeping rich dark oiled American walnut visible in warm bokeh behind the rear edge!
    felt = bpy.data.objects.get("DeskMat_Felt")
    if felt is not None:
        felt.hide_viewport = False
        felt.hide_render = False
        felt.location = (0.0, -75.0 * MM, 0.0)
        felt.scale = (1.65, 1.48, 1.0)  # ~1420 x 590 mm felt mat: Y ~ [-370, +220] mm!

    walnut = bpy.data.objects.get("Desk_WalnutSurface")
    if walnut is not None:
        walnut.hide_viewport = False
        walnut.hide_render = False
        walnut.scale = (1.65, 1.45, 1.0)

    riser = bpy.data.objects.get("Desk_FarMonitorRiser")
    if riser is not None:
        riser.hide_viewport = False
        riser.hide_render = False
        riser.location = (80.0 * MM, 520.0 * MM, 22.0 * MM)
        riser.scale = (1.45, 1.0, 1.0)

    for bg_name in ("Desk_BackWall", "Desk_SideStudioSweep"):
        bg_obj = bpy.data.objects.get(bg_name)
        if bg_obj is not None:
            bg_obj.hide_viewport = False
            bg_obj.hide_render = False
            if bg_name == "Desk_SideStudioSweep":
                bg_obj.location = (1100.0 * MM, 60.0 * MM, 420.0 * MM)

    # Slot 1: 1:1 Real LEGO Part 3039 + Part 2412b (already in S4 blend!)
    lego_root = bpy.data.objects["LEGO_1to1_3039_2412b_Root"]
    lego_root.location = (0.0, 0.0, 0.0)
    lego_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    lego_objs = get_subtree(lego_root)
    for o in lego_objs:
        o.hide_viewport = False
        o.hide_render = False
    slot_lego = ensure_slot_parent("Slot_01_LEGO_1to1", [lego_root])

    # Slot 6: S4 Exact 5x 3039 + 2412b (already in S4 blend!)
    s4_roots = [bpy.data.objects["OwO_Terminal_S4_Root"], bpy.data.objects["OwO_Pad_S4_Rig"]]
    s4_objs = []
    for r in s4_roots:
        r.location = (0.0, 0.0, 0.0)
        r.rotation_euler = (0.0, 0.0, 0.0)
        for o in get_subtree(r):
            o.hide_viewport = False
            o.hide_render = False
            s4_objs.append(o)
    slot_s4 = ensure_slot_parent("Slot_06_S4_Exact5x", s4_roots)

    # Slot 2: ADR-0009 Speaker Wedge Reference (80 x 120 x 76 mm)
    slot_adr, adr_objs = append_unit_from_blend(
        BLEND_ADR0009,
        "Slot_02_ADR0009_Speaker",
        keep_roots=["OwO_Terminal_ADR0009_Root", "OwO_Pad_2x1_Rig"],
    )

    # Slot 3: S1 Pure 02 Slim (78 x 98 x 47 mm)
    slot_s1, s1_objs = append_unit_from_blend(
        BLEND_S1,
        "Slot_03_S1_Pure02Slim",
        keep_roots=["OwO_Terminal_S01_Root", "OwO_Pad_S01_Rig"],
    )

    # Slot 4: S2 Subtle Chin Slim (78 x 98 x 55 mm)
    slot_s2, s2_objs = append_unit_from_blend(
        BLEND_S2,
        "Slot_04_S2_SubtleChin",
        keep_roots=["OwO_S2_Assembly_Root"],
        drop_substrs=("Cable", "Plug", "Strain"),
    )

    # Slot 5: S3 Ultra-Compact 33 deg (80 x 92 x 43 mm)
    slot_s3, s3_objs = append_unit_from_blend(
        BLEND_S3,
        "Slot_05_S3_UltraCompact33",
        keep_roots=["S3_Terminal_Root", "S3_Pad_2x1_Root"],
    )

    # Measure natural bboxes and arrange all 6 slots left -> right with EXACT 24.0 mm spacing,
    # Y_front = -40.0 mm aligned, and Z_min = 0.0 mm flush on the felt desk mat!
    slots = [
        ("1:1 LEGO 3039+2412b", slot_lego, lego_objs),
        ("ADR-0009 Speaker (80x120x76)", slot_adr, adr_objs),
        ("S1 Pure 02 Slim (78x98x47)", slot_s1, s1_objs),
        ("S2 Subtle Chin (78x98x55)", slot_s2, s2_objs),
        ("S3 Ultra-Compact 33 (80x92x43)", slot_s3, s3_objs),
        ("S4 Exact 5x 3039+2412b (80x120x48)", slot_s4, s4_objs),
    ]

    measured = []
    for label, slot, objs in slots:
        bx, by, bz = world_bbox_mm(objs)
        measured.append((label, slot, objs, bx, by, bz))

    widths = [bx[1] - bx[0] for (_, _, _, bx, _, _) in measured]
    total_w = sum(widths) + GAP_MM * (len(measured) - 1)
    cursor_x = -total_w * 0.5

    print("\n" + "=" * 86)
    print(f"1:1 BULK COMPARISON LINEUP LAYOUT (total width = {total_w:.2f} mm, gap = {GAP_MM:.1f} mm)")
    print("=" * 86)
    for label, slot, objs, bx, by, bz in measured:
        w = bx[1] - bx[0]
        target_x_min = cursor_x
        dx = target_x_min - bx[0]
        dy = FRONT_Y_MM - by[0]
        dz = 0.0 - bz[0]
        slot.location = (dx * MM, dy * MM, dz * MM)
        cursor_x += w + GAP_MM

        nbx, nby, nbz = world_bbox_mm(objs)
        print(
            f"  {label:35s} | X=[{nbx[0]:7.2f}, {nbx[1]:7.2f}] ({nbx[1]-nbx[0]:5.1f}W) "
            f"| Y=[{nby[0]:6.2f}, {nby[1]:6.2f}] ({nby[1]-nby[0]:5.1f}D) "
            f"| Z=[{nbz[0]:5.2f}, {nbz[1]:5.2f}] ({nbz[1]-nbz[0]:4.1f}H)"
        )
    print("=" * 86)

    polish_amoled_materials()

    # Studio Lighting calibrated for rich matte-black 6061 anodized aluminum, warm satin-brass
    # plinths, glowing RGB underglows, and ZERO white softbox reflection on 33–45° AMOLED glass!
    add_area_light(
        "Lineup_Key_LeftSide",
        loc_mm=(-580.0, -240.0, 390.0),
        target_mm=(-40.0, 10.0, 26.0),
        energy=6.8,
        size_x_mm=540.0,
        size_y_mm=280.0,
        color=(1.0, 0.96, 0.90),
        spread_deg=72.0,
    )
    add_area_light(
        "Lineup_Fill_Right",
        loc_mm=(580.0, -280.0, 320.0),
        target_mm=(60.0, 10.0, 24.0),
        energy=2.8,
        size_x_mm=500.0,
        size_y_mm=260.0,
        color=(0.86, 0.93, 1.0),
        spread_deg=80.0,
    )
    # Subtle rear rim light (calibrated so anodized matte-black top crowns stay rich charcoal, not white!)
    add_area_light(
        "Lineup_Rim_BackLow",
        loc_mm=(-60.0, 560.0, 260.0),
        target_mm=(0.0, 20.0, 28.0),
        energy=3.0,
        size_x_mm=840.0,
        size_y_mm=140.0,
        color=(0.94, 0.97, 1.0),
        spread_deg=62.0,
    )
    # Soft grazing left accent for 1:1 LEGO Part 3039+2412b studs & S1/S2 CNC flank ribs
    add_area_light(
        "Lineup_Left_FlankGrazing",
        loc_mm=(-560.0, -320.0, 130.0),
        target_mm=(-140.0, -10.0, 20.0),
        energy=1.65,
        size_x_mm=260.0,
        size_y_mm=140.0,
        color=(1.0, 0.94, 0.86),
        spread_deg=65.0,
    )
    # Warm background desk accent to give depth behind the dark charcoal felt mat
    add_area_light(
        "Lineup_BG_WalnutWarm",
        loc_mm=(160.0, 460.0, 175.0),
        target_mm=(80.0, 280.0, 0.0),
        energy=3.8,
        size_x_mm=620.0,
        size_y_mm=200.0,
        color=(1.0, 0.82, 0.62),
        spread_deg=82.0,
    )

    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("LineupStudioWorld")
        scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.010, 0.012, 0.015, 1.0)
        bg.inputs["Strength"].default_value = 0.22

    # Framing camera: heroic low-elevation front-left 3/4 view with clean margins on both 1:1 LEGO & S4
    cam = scene.camera
    if cam is None:
        cdata = bpy.data.cameras.new("LineupCam")
        cam = bpy.data.objects.new("LineupCam", cdata)
        scene.collection.objects.link(cam)
        scene.camera = cam
    aim_camera(
        cam,
        loc_mm=(-175.0, -760.0, 238.0),
        target_mm=(-4.0, 12.0, 26.0),
        lens_mm=47.0,
        fstop=11.0,
        use_dof=True,
    )

    ensure_cycles_metal(scene, samples=samples, width=1600, height=900, exposure=0.0)

    blend_out = os.path.join(TMP_DIR, "slim_bulk_comparison_lineup.blend")
    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print(f"[Lineup] Saved packed .blend: {blend_out}")

    scene.render.filepath = OUT_PNG
    bpy.ops.render.render(write_still=True)
    print(f"[Lineup] Rendered 1:1 Bulk Comparison PNG: {OUT_PNG}")


if __name__ == "__main__":
    main()
