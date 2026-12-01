"""Headless Cycles Metal GPU studio renderer for 2x1 OwO Pad & Docked System (#33).

Renders 5 crisp engineering views to `docs/blender/owo-pad/`:
  1. 01-pad-assembled-hero.png      - Assembled 2x1 OwO Pad front-left 3/4 hero
  2. 02-pad-full-blowout.png        - Full mechanical + PCB component blowout
  3. 03-pad-pcb-ic-blowout.png      - Macro 72.0 x 34.5 mm PCB IC-level blowout
  4. 04-docked-system-assembled.png - Docked Terminal V3 + OwO Pad (78x107x50 mm)
  5. 05-docked-system-blowout.png   - Full docked system blowout w/ coplanar plinth guides

Also exports component manifest JSON & GLB assets when `--export-assets` is passed.
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

THIS_DIR = Path(__file__).resolve().parent
DOCKED_DIR = THIS_DIR.parent / "docked"
REPO_ROOT = THIS_DIR.parents[2]
for _p in (str(THIS_DIR), str(DOCKED_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from blowout_pad import (
    apply_pad_assembled,
    apply_pad_full_blowout,
    apply_pad_pcb_ic_blowout,
    set_object_visible,
)
from build_docked_system import (
    apply_docked_assembled,
    apply_docked_system_blowout,
    build_docked_system_scene,
)
from build_owo_pad import export_component_manifest, export_scene_glb
from pad_datums import (
    MAGNET_X_MM,
    MAGNET_Z_MM,
    MM,
    PAD_CENTER_Y_MM,
    PAD_KEY_XS_MM,
    PAD_SCREW_XY_MM,
    PAD_Y_KEYS_MM,
    Z_POGO_CENTER_MM,
    get_or_create_collection,
    link_object_to_collection,
)


def _build_studio_floor(mats, studio_coll):
    bm = bmesh.new()
    s = 2.6
    v0 = bm.verts.new((-s, -s, 0.0))
    v1 = bm.verts.new((+s, -s, 0.0))
    v2 = bm.verts.new((+s, +s, 0.0))
    v3 = bm.verts.new((-s, +s, 0.0))
    bm.faces.new((v0, v1, v2, v3))
    mesh = bpy.data.meshes.new("Studio_Floor_Grid_Plane")
    bm.to_mesh(mesh)
    bm.free()
    floor = bpy.data.objects.new("Studio_Floor_Grid_Plane", mesh)
    floor.data.materials.append(mats["studio_floor"])
    return link_object_to_collection(floor, studio_coll)


def _add_area_light(name, loc_mm, target_mm, energy, sx_mm, sy_mm, color, spread_deg, studio_coll):
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.energy = energy
    ldata.size = sx_mm * MM
    ldata.size_y = sy_mm * MM
    ldata.color = color
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)
    lobj = bpy.data.objects.new(name, ldata)
    link_object_to_collection(lobj, studio_coll)
    lobj.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    direction = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM)) - lobj.location
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


def _setup_studio_lighting(scene, studio_coll):
    world = bpy.data.worlds.new("OwO_Pad_Studio_World")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.005, 0.006, 0.009, 1.0)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (0.016, 0.020, 0.028, 1.0)
    bg.inputs["Strength"].default_value = 0.26
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    _add_area_light("Studio_Key_FrontLeft", (-460.0, -290.0, 340.0), (0.0, 0.0, 48.0), 2.55, 480.0, 340.0, (0.93, 0.96, 1.00), 78.0, studio_coll)
    _add_area_light("Studio_Canopy_Overhead", (-340.0, 120.0, 620.0), (0.0, 0.0, 48.0), 0.50, 560.0, 440.0, (0.98, 0.98, 1.00), 85.0, studio_coll)
    _add_area_light("Studio_Rim_WarmRight", (540.0, 85.0, 125.0), (0.0, 10.0, 45.0), 1.45, 320.0, 200.0, (1.00, 0.80, 0.56), 56.0, studio_coll)
    _add_area_light("Studio_Fill_FrontRight", (340.0, -370.0, 130.0), (0.0, -10.0, 42.0), 1.15, 380.0, 220.0, (0.92, 0.96, 1.00), 88.0, studio_coll)
    _add_area_light("Studio_Rim_BackLeft", (-420.0, 340.0, 200.0), (0.0, -10.0, 55.0), 1.25, 340.0, 220.0, (0.92, 0.96, 1.00), 68.0, studio_coll)


def _configure_cycles_metal(scene, samples=48, width=1280, height=720, exposure=-0.15):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 8.0

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    metal_ok = False
    for dev in prefs.devices:
        if dev.type == "METAL":
            dev.use = True
            metal_ok = True
        else:
            dev.use = False
    scene.cycles.device = "GPU" if metal_ok else "CPU"
    print(f"[Cycles] Device={scene.cycles.device} (METAL={metal_ok}), samples={samples}, {width}x{height}")

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Punchy"):
        try:
            scene.view_settings.look = look
            break
        except TypeError:
            continue
    scene.view_settings.exposure = exposure


def _create_camera(scene, studio_coll):
    cdata = bpy.data.cameras.new("OwO_Studio_Camera")
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.005
    cdata.clip_end = 25.0
    cam = bpy.data.objects.new("OwO_Studio_Camera", cdata)
    link_object_to_collection(cam, studio_coll)
    scene.camera = cam
    return cam


def _aim_camera(cam, loc_mm, target_mm, lens_mm=58.0):
    cam.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    target = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens_mm


def _clear_collection(coll):
    for obj in list(coll.objects):
        mesh = obj.data if obj.type == "MESH" else None
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def _add_dashed_guide(name, p0_mm, p1_mm, diam_mm, dash_mm, gap_mm, mat, guide_coll):
    v0, v1 = Vector(p0_mm), Vector(p1_mm)
    delta = v1 - v0
    total_len = delta.length
    if total_len < 1.0:
        return
    u = delta / total_len
    rot_m = Vector((0.0, 0.0, 1.0)).rotation_difference(u).to_matrix().to_4x4()

    bm = bmesh.new()
    dist = 0.0
    step = dash_mm + gap_mm
    while dist < total_len:
        seg = min(dash_mm, total_len - dist)
        if seg < 0.4:
            break
        mid = v0 + u * (dist + seg * 0.5)
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=8,
            radius1=diam_mm * 0.5 * MM, radius2=diam_mm * 0.5 * MM, depth=seg * MM,
        )
        bmesh.ops.transform(bm, matrix=Matrix.Translation(mid * MM) @ rot_m, verts=ret["verts"])
        dist += step

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    link_object_to_collection(obj, guide_coll)


def _set_terminal_visible(docked, visible):
    for obj in docked["terminal"]["objects"].values():
        set_object_visible(obj, visible)


def _parse_cli_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {
        "samples": 48,
        "width": 1280,
        "height": 720,
        "out_dir": str(REPO_ROOT / "docs" / "blender" / "owo-pad"),
        "only": None,
        "export_assets": True,
        "fusion_dir": None,
    }
    i = 0
    while i < len(argv):
        if argv[i] == "--samples" and i + 1 < len(argv):
            opts["samples"] = int(argv[i + 1])
            i += 2
        elif argv[i] == "--out-dir" and i + 1 < len(argv):
            opts["out_dir"] = argv[i + 1]
            i += 2
        elif argv[i] == "--only" and i + 1 < len(argv):
            opts["only"] = set(argv[i + 1].split(","))
            i += 2
        elif argv[i] == "--fusion-dir" and i + 1 < len(argv):
            opts["fusion_dir"] = argv[i + 1]
            i += 2
        elif argv[i] == "--no-export-assets":
            opts["export_assets"] = False
            i += 1
        else:
            i += 1
    return opts


def main():
    opts = _parse_cli_args()
    out_dir = Path(opts["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    docked = build_docked_system_scene(fusion_exports_dir=opts["fusion_dir"])
    mats = docked["materials"]

    # Export manifest + clean component-level .glb files in assembled state first
    apply_docked_assembled(docked)
    if opts["export_assets"]:
        manifest_path = out_dir / "component_manifest.json"
        manifest = export_component_manifest(docked["pad"], manifest_path)
        print(f"[Manifest] {manifest['total_component_count']} OwO Pad components -> {manifest_path}")

        pad_glb = REPO_ROOT / "hardware" / "blender" / "owo-pad" / "exports" / "owo_pad_components.glb"
        export_scene_glb(docked["pad"]["objects"].values(), pad_glb)
        print(f"[GLB] OwO Pad -> {pad_glb}")

        docked_glb = REPO_ROOT / "hardware" / "blender" / "docked" / "exports" / "owo_docked_system_components.glb"
        all_docked = list(docked["pad"]["objects"].values()) + list(docked["terminal"]["objects"].values())
        export_scene_glb(all_docked, docked_glb)
        print(f"[GLB] Docked System -> {docked_glb}")

    studio_coll = get_or_create_collection("Studio_Environment")
    guide_coll = get_or_create_collection("Explosion_Guide_Rods", studio_coll)
    floor_obj = _build_studio_floor(mats, studio_coll)
    _setup_studio_lighting(scene, studio_coll)
    _configure_cycles_metal(scene, samples=opts["samples"], width=opts["width"], height=opts["height"])
    cam = _create_camera(scene, studio_coll)

    only = opts["only"]

    # 1. Pad Assembled Hero
    if only is None or "1" in only:
        _clear_collection(guide_coll)
        apply_pad_assembled(docked["pad"], base_shift_xyz_mm=(0.0, -PAD_CENTER_Y_MM, 0.0))
        _set_terminal_visible(docked, False)
        docked["pad"]["objects"]["OwO_Pad_Diffuser_Rim_Polycarbonate"].data.materials[0] = mats["diffuser_glow"]
        floor_obj.location.z = 0.0
        _aim_camera(cam, (-145.0, -118.0, 96.0), (0.0, 0.0, 14.0), lens_mm=62.0)
        scene.render.filepath = str(out_dir / "01-pad-assembled-hero.png")
        print(f"[Render 1/5] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # 2. Pad Full Mechanical + PCB Blowout
    if only is None or "2" in only:
        _clear_collection(guide_coll)
        apply_pad_full_blowout(docked["pad"], base_shift_xyz_mm=(0.0, -PAD_CENTER_Y_MM, 0.0))
        _set_terminal_visible(docked, False)
        docked["pad"]["objects"]["OwO_Pad_Diffuser_Rim_Polycarbonate"].data.materials[0] = mats["diffuser"]
        floor_obj.location.z = -18.0 * MM
        for tag, sx, sy in PAD_SCREW_XY_MM:
            _add_dashed_guide(f"Guide_PadScrew_{tag}", (sx, sy - PAD_CENTER_Y_MM, -13.0), (sx, sy - PAD_CENTER_Y_MM, 174.0), 0.40, 3.6, 3.2, mats["guide_brass"], guide_coll)
        for idx, kx in enumerate(PAD_KEY_XS_MM):
            _add_dashed_guide(f"Guide_PadKey_{idx}", (kx, PAD_Y_KEYS_MM - PAD_CENTER_Y_MM, 50.0), (kx, PAD_Y_KEYS_MM - PAD_CENTER_Y_MM, 210.0), 0.36, 3.0, 2.8, mats["guide_cyan"], guide_coll)
        _aim_camera(cam, (-430.0, 360.0, 325.0), (0.0, 6.0, 102.0), lens_mm=46.0)
        scene.render.filepath = str(out_dir / "02-pad-full-blowout.png")
        print(f"[Render 2/5] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # 3. Pad PCB IC-Level Macro Blowout
    if only is None or "3" in only:
        _clear_collection(guide_coll)
        apply_pad_pcb_ic_blowout(docked["pad"], base_shift_xyz_mm=(0.0, -PAD_CENTER_Y_MM, 0.0))
        _set_terminal_visible(docked, False)
        floor_obj.location.z = -18.0 * MM
        for idx, kx in enumerate(PAD_KEY_XS_MM):
            _add_dashed_guide(f"Guide_Kailh_{idx}", (kx, PAD_Y_KEYS_MM + 3.8 - PAD_CENTER_Y_MM, -8.5), (kx, PAD_Y_KEYS_MM + 3.8 - PAD_CENTER_Y_MM, 7.5), 0.28, 1.8, 1.6, mats["guide_brass"], guide_coll)
        for x_ic, y_ic, tag in ((+12.5, -7.8, "RP2040"), (+24.2, -7.8, "Flash"), (-11.5, -8.5, "TPS2116"), (-17.5, -8.5, "TS3USB")):
            _add_dashed_guide(f"Guide_IC_{tag}", (x_ic, y_ic - PAD_CENTER_Y_MM, 9.0), (x_ic, y_ic - PAD_CENTER_Y_MM, 23.5), 0.24, 1.6, 1.5, mats["guide_cyan"], guide_coll)
        _aim_camera(cam, (-126.0, 122.0, 56.0), (0.0, 2.0, 8.0), lens_mm=62.0)
        scene.render.filepath = str(out_dir / "03-pad-pcb-ic-blowout.png")
        print(f"[Render 3/5] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # 4. Combined Docked System Assembled (78.0 x 107.0 x 50.0 mm, coplanar Z = 4.5-6.7 mm RGB bar!)
    if only is None or "4" in only:
        _clear_collection(guide_coll)
        apply_docked_assembled(docked)
        docked["pad"]["objects"]["OwO_Pad_Diffuser_Rim_Polycarbonate"].data.materials[0] = mats["diffuser_glow"]
        docked["terminal"]["diffuser"].data.materials[0] = mats["diffuser_glow"]
        floor_obj.location.z = 0.0
        _aim_camera(cam, (-235.0, -162.0, 118.0), (0.0, 12.0, 22.0), lens_mm=56.0)
        scene.render.filepath = str(out_dir / "04-docked-system-assembled.png")
        print(f"[Render 4/5] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # 5. Combined Docked System Full Blowout
    if only is None or "5" in only:
        _clear_collection(guide_coll)
        pad_gap = 72.0
        apply_docked_system_blowout(docked, pad_forward_gap_mm=pad_gap)
        docked["pad"]["objects"]["OwO_Pad_Diffuser_Rim_Polycarbonate"].data.materials[0] = mats["diffuser"]
        docked["terminal"]["diffuser"].data.materials[0] = mats["diffuser"]
        floor_obj.location.z = -18.0 * MM
        for mx, tag in ((-MAGNET_X_MM, "L"), (+MAGNET_X_MM, "R")):
            _add_dashed_guide(f"Guide_DockMag_{tag}", (mx, -pad_gap + 14.0, 180.0), (mx, -12.0, 132.0), 0.46, 3.2, 2.8, mats["guide_cyan"], guide_coll)
        _add_dashed_guide("Guide_DockPogo", (0.0, -pad_gap + 12.0, Z_POGO_CENTER_MM + 86.0), (0.0, -12.0, Z_POGO_CENTER_MM + 64.0), 0.42, 2.8, 2.6, mats["guide_brass"], guide_coll)
        _aim_camera(cam, (-515.0, -430.0, 345.0), (0.0, -24.0, 96.0), lens_mm=53.0)
        scene.render.filepath = str(out_dir / "05-docked-system-blowout.png")
        print(f"[Render 5/5] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    print("[Done] OwO Pad & Docked System render pass complete.")


if __name__ == "__main__":
    main()
