"""Metal Cycles studio lighting, explosion guide rods, and 5-view renderer."""

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

from blowout_layout import (
    FULL_BLOWOUT_DISPLAY_MAX_NORMAL_MM,
    FULL_BLOWOUT_SHELL_DZ_MM,
    apply_scene_mode,
    get_assembled_location_m,
)
from datums import (
    DISPLAY_CENTER_Y_MM,
    DISPLAY_CENTER_Z_MM,
    MM,
    PCB_SCREW_COORDS_XY_MM,
    PCB_Z_TOP_MM,
    RAMP_NORMAL,
    RAMP_TANGENT,
)

STUDIO_COLLECTION_NAME = "Studio_Environment"
GUIDES_COLLECTION_NAME = "Studio_Guides"

FLOOR_Z_MM_BY_MODE = {
    "assembled": 0.0,
    "cutaway": 0.0,
    "full_blowout": -34.0,
    "pcb_ic_blowout": -18.0,
}


def _get_or_create_collection(name):
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    return coll


def _purge_collection_objects(coll):
    for obj in list(coll.objects):
        data = obj.data
        obj_type = obj.type
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is None or data.users != 0:
            continue
        if obj_type == "MESH":
            bpy.data.meshes.remove(data)
        elif obj_type == "LIGHT":
            bpy.data.lights.remove(data)
        elif obj_type == "CAMERA":
            bpy.data.cameras.remove(data)


def clear_guides():
    """Delete all temporary explosion guide rod objects."""
    coll = bpy.data.collections.get(GUIDES_COLLECTION_NAME)
    if coll is None:
        return
    _purge_collection_objects(coll)


def _add_dashed_guide(name, start_mm, end_mm, diameter_mm, dash_mm, gap_mm, mat, coll):
    if dash_mm <= 0.0 or gap_mm < 0.0:
        raise ValueError(f"Invalid dashed guide parameters: dash_mm={dash_mm}, gap_mm={gap_mm}")
    p0 = Vector(start_mm)
    p1 = Vector(end_mm)
    delta = p1 - p0
    total_len = delta.length
    if total_len < 1e-4:
        return
    direction = delta.normalized()
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(direction)
    rot_euler = quat.to_euler("XYZ")

    bm = bmesh.new()
    try:
        step = dash_mm + gap_mm
        cursor = 0.0
        while cursor < total_len:
            seg_len = min(dash_mm, total_len - cursor)
            mid = p0 + direction * (cursor + seg_len * 0.5)
            ret = bmesh.ops.create_cone(
                bm,
                cap_ends=True,
                cap_tris=False,
                segments=8,
                radius1=diameter_mm * 0.5 * MM,
                radius2=diameter_mm * 0.5 * MM,
                depth=seg_len * MM,
            )
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=rot_euler.to_matrix(), verts=ret["verts"])
            bmesh.ops.translate(bm, vec=(mid.x * MM, mid.y * MM, mid.z * MM), verts=ret["verts"])
            cursor += step
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
    finally:
        bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    coll.objects.link(obj)


def setup_studio_environment(scene, mats):
    """Idempotently build dark-graphite CAD grid floor, softbox rig, and camera."""
    studio_coll = _get_or_create_collection(STUDIO_COLLECTION_NAME)
    _get_or_create_collection(GUIDES_COLLECTION_NAME)
    _purge_collection_objects(studio_coll)

    # Dark graphite CAD grid studio floor
    bm = bmesh.new()
    try:
        span = 2.4
        bm.faces.new(
            (
                bm.verts.new((-span, -span, 0.0)),
                bm.verts.new((+span, -span, 0.0)),
                bm.verts.new((+span, +span, 0.0)),
                bm.verts.new((-span, +span, 0.0)),
            )
        )
        floor_mesh = bpy.data.meshes.new("StudioFloor_Plane")
        bm.to_mesh(floor_mesh)
    finally:
        bm.free()
    floor_obj = bpy.data.objects.new("StudioFloor_Plane", floor_mesh)
    floor_obj.data.materials.append(mats["studio_floor"])
    studio_coll.objects.link(floor_obj)

    # World subtle gradient (Blender 5.2 node-based worlds enabled by default)
    existing_world = bpy.data.worlds.get("TerminalV3_StudioWorld")
    if existing_world is not None:
        world = existing_world
    else:
        world = bpy.data.worlds.new("TerminalV3_StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.006, 0.007, 0.011, 1.0)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (0.016, 0.020, 0.028, 1.0)
    bg.inputs["Strength"].default_value = 0.28
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    def add_area(name, loc_mm, target_mm, energy, sx_mm, sy_mm, color, spread_deg=80.0):
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.energy = energy
        ldata.size = sx_mm * MM
        ldata.size_y = sy_mm * MM
        ldata.color = color
        if hasattr(ldata, "spread"):
            ldata.spread = math.radians(spread_deg)
        lobj = bpy.data.objects.new(name, ldata)
        studio_coll.objects.link(lobj)
        lobj.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
        direction = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM)) - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lobj

    add_area("Key_FrontLeft", (-460.0, -290.0, 340.0), (0.0, 32.0, 48.0), 2.8, 480.0, 340.0, (0.94, 0.97, 1.00), 78.0)
    add_area("Top_SoftCanopy", (-320.0, 120.0, 620.0), (0.0, 32.0, 48.0), 0.65, 560.0, 440.0, (0.98, 0.98, 1.00), 88.0)
    add_area("Rim_WarmRight", (540.0, 95.0, 130.0), (0.0, 34.0, 44.0), 1.65, 320.0, 220.0, (1.00, 0.80, 0.56), 56.0)
    add_area("Fill_FrontRight", (320.0, -340.0, 130.0), (0.0, 28.0, 40.0), 1.15, 360.0, 220.0, (0.92, 0.96, 1.00), 86.0)
    add_area("Rim_BackLeft", (-400.0, 380.0, 210.0), (0.0, 34.0, 52.0), 1.45, 340.0, 240.0, (0.90, 0.96, 1.00), 70.0)

    cam_data = bpy.data.cameras.new("StudioCamera")
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.003
    cam_data.clip_end = 25.0
    cam_obj = bpy.data.objects.new("StudioCamera", cam_data)
    studio_coll.objects.link(cam_obj)
    scene.camera = cam_obj
    return floor_obj, cam_obj


def _try_set_dynamic_enum(struct_instance, prop_name, value):
    """Assign a Blender dynamic RNA enum value; return True on success, False if unsupported."""
    try:
        setattr(struct_instance, prop_name, value)
        return True
    except (TypeError, ValueError):
        return False


def configure_cycles_metal(scene, samples=48, width=1280, height=720, exposure=-0.10):
    """Configure Blender 5.2 Cycles Metal GPU (or CPU fallback) with OpenImageDenoise and AgX."""
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.use_denoising = True

    if not _try_set_dynamic_enum(scene.cycles, "denoiser", "OPENIMAGEDENOISE"):
        print(
            "[Terminal V3] OPENIMAGEDENOISE unavailable on host; keeping default denoiser.",
            file=sys.stderr,
        )

    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 8.0

    metal_ok = False
    cycles_addon = bpy.context.preferences.addons.get("cycles")
    if cycles_addon is not None:
        prefs = cycles_addon.preferences
        if _try_set_dynamic_enum(prefs, "compute_device_type", "METAL"):
            prefs.get_devices()
            for dev in prefs.devices:
                if dev.type == "METAL":
                    dev.use = True
                    metal_ok = True
                else:
                    dev.use = False
        else:
            print(
                "[Terminal V3] Metal compute backend unavailable on host; falling back to CPU.",
                file=sys.stderr,
            )
    else:
        print("[Terminal V3] Cycles addon preferences unavailable; using CPU.", file=sys.stderr)
    scene.cycles.device = "GPU" if metal_ok else "CPU"

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    if not _try_set_dynamic_enum(scene.view_settings, "view_transform", "AgX"):
        print(
            "[Terminal V3] AgX view transform unavailable on host; keeping default.",
            file=sys.stderr,
        )

    for preferred_look in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Punchy"):
        if _try_set_dynamic_enum(scene.view_settings, "look", preferred_look):
            break
    scene.view_settings.exposure = exposure


def aim_camera(cam, loc_mm, target_mm, lens_mm=56.0):
    """Aim studio camera at target_mm from loc_mm."""
    cam.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    target = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens_mm


def _render_to_file(scene, filepath):
    scene.render.filepath = str(filepath)
    result = bpy.ops.render.render(write_still=True)
    if result != {"FINISHED"}:
        raise RuntimeError(f"Cycles render failed for {filepath} with result {result}")
    return str(filepath)


def render_showcase_plates(scene, registry, mats, out_dir, samples=48, width=1280, height=720):
    """Render all 5 OwO Terminal V3 plates (hero, cutaway, full blowout, PCB IC blowout, rear grille)."""
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    floor_obj, cam_obj = setup_studio_environment(scene, mats)
    guides_coll = _get_or_create_collection(GUIDES_COLLECTION_NAME)
    configure_cycles_metal(scene, samples=samples, width=width, height=height)

    rendered = []

    # 1. Assembled Hero 3/4 (front-left showcasing 35 deg AMOLED, 6x flank ribs, coplanar light bar)
    clear_guides()
    apply_scene_mode(registry, mode="assembled", mats=mats)
    floor_obj.location.z = FLOOR_Z_MM_BY_MODE["assembled"] * MM
    bpy.context.view_layer.update()
    aim_camera(cam_obj, loc_mm=(-195.0, -155.0, 130.0), target_mm=(0.0, 32.0, 23.0), lens_mm=60.0)
    rendered.append(_render_to_file(scene, out_path / "01_assembled_hero.png"))

    # 2. Translucent X-Ray Cutaway (reveals CES-693118 rear speaker, FPC, magnets, and populated PCB)
    clear_guides()
    apply_scene_mode(registry, mode="cutaway", mats=mats)
    floor_obj.location.z = FLOOR_Z_MM_BY_MODE["cutaway"] * MM
    bpy.context.view_layer.update()
    aim_camera(cam_obj, loc_mm=(-198.0, -130.0, 136.0), target_mm=(0.0, 34.0, 24.0), lens_mm=58.0)
    rendered.append(_render_to_file(scene, out_path / "02_xray_cutaway.png"))

    # 3. Full Chassis + Rear Audio + Display + PCB IC-Level Blowout
    clear_guides()
    apply_scene_mode(registry, mode="full_blowout", mats=mats)
    floor_obj.location.z = FLOOR_Z_MM_BY_MODE["full_blowout"] * MM
    for idx, (sx, sy) in enumerate(PCB_SCREW_COORDS_XY_MM):
        _add_dashed_guide(
            f"Guide_ScrewAxis_{idx}",
            (sx, sy, -26.0),
            (sx, sy, FULL_BLOWOUT_SHELL_DZ_MM + 10.0),
            0.38,
            3.6,
            3.2,
            mats["guide_brass"],
            guides_coll,
        )
    disp_base = Vector((0.0, DISPLAY_CENTER_Y_MM, DISPLAY_CENTER_Z_MM + FULL_BLOWOUT_SHELL_DZ_MM))
    for idx, (dx, ds) in enumerate(((-22.0, -16.0), (+22.0, -16.0), (-22.0, +16.0), (+22.0, +16.0))):
        p_start = disp_base + Vector((dx, 0.0, 0.0)) + RAMP_TANGENT * ds
        _add_dashed_guide(
            f"Guide_DisplayAxis_{idx}",
            p_start,
            p_start + RAMP_NORMAL * FULL_BLOWOUT_DISPLAY_MAX_NORMAL_MM,
            0.36,
            2.8,
            2.6,
            mats["guide_cyan"],
            guides_coll,
        )
    bpy.context.view_layer.update()
    aim_camera(cam_obj, loc_mm=(-545.0, -415.0, 345.0), target_mm=(0.0, 22.0, 114.0), lens_mm=40.0)
    rendered.append(_render_to_file(scene, out_path / "03_full_chassis_and_ic_blowout.png"))

    # 4. Dedicated Close-Up PCB IC-Level Blowout (every IC, connector, LED & passive lifted off 70x48 mm PCB)
    clear_guides()
    apply_scene_mode(registry, mode="pcb_ic_blowout", mats=mats)
    floor_obj.location.z = FLOOR_Z_MM_BY_MODE["pcb_ic_blowout"] * MM
    for key_ic in (
        "ESP32_S3_WROOM_1_N16R8_Module",
        "USB2514BI_AEZG_Four_Port_USB_Hub",
        "CP2102N_A02_GQFN24R_USB_UART_Bridge",
        "MAX98357AETE_Class_D_Audio_Amplifier",
        "LM27762DSSR_Display_Dual_Supply_PMIC",
        "Hirose_FH35C_45Pin_Display_ZIF_Connector",
        "GCT_USB4105_Upstream_USBC_Receptacle",
        "GCT_USB4105_Downstream_Port1_USBC_Receptacle",
        "Mill_Max_829_Spring_Pogo_Header",
        "JST_SM02B_GHS_Speaker_Header",
    ):
        obj = registry[key_ic]
        base = get_assembled_location_m(obj)
        bx_mm = base.x / MM
        by_mm = base.y / MM
        x_mm = obj.location.x / MM
        y_mm = obj.location.y / MM
        z_mm = obj.location.z / MM
        _add_dashed_guide(
            f"Guide_IC_{key_ic}",
            (bx_mm, by_mm, PCB_Z_TOP_MM + 0.05),
            (x_mm, y_mm, z_mm - 1.2),
            0.22,
            1.8,
            1.8,
            mats["guide_cyan"],
            guides_coll,
        )
    bpy.context.view_layer.update()
    aim_camera(cam_obj, loc_mm=(-134.0, -86.0, 114.0), target_mm=(0.0, 31.0, 20.0), lens_mm=54.0)
    rendered.append(_render_to_file(scene, out_path / "04_pcb_ic_level_blowout.png"))

    # 5. Rear 3/4 View (CNC micro-dot speaker grille + 2x recessed GCT USB4105 rear USB-C ports)
    clear_guides()
    apply_scene_mode(registry, mode="assembled", mats=mats)
    floor_obj.location.z = FLOOR_Z_MM_BY_MODE["assembled"] * MM
    bpy.context.view_layer.update()
    aim_camera(cam_obj, loc_mm=(165.0, 215.0, 112.0), target_mm=(0.0, 40.0, 24.0), lens_mm=62.0)
    rendered.append(_render_to_file(scene, out_path / "05_rear_grille_and_usbc.png"))

    clear_guides()
    apply_scene_mode(registry, mode="assembled", mats=mats)
    floor_obj.location.z = FLOOR_Z_MM_BY_MODE["assembled"] * MM
    return rendered
