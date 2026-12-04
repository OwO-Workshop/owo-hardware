#!/usr/bin/env python3
"""Blender 5.2.1 LTS Real-CAD Studio Renderer & Three.js GLB Exporter for Unified Docked System (#31/#108).

Consumes ONLY the real build123d + KiCad 10 `.obj` exports from `hardware/mcad/assembly/exports/`
(read-only verification/rendering consumer per ADR-0014) and produces:
  1. 8 studio & close-up Cycles Metal GPU renders under `hardware/mcad/assembly/renders/`:
       - 01-docked-hero-front34.png
       - 02-docked-rear-grille-io.png
       - 03-docked-xray-cutaway.png
       - 04-docked-exploded-blowout.png
       - 05-docked-side-profile-datum.png
       - 06-usbc-cables-rear-clearance.png
       - 07-pad-usbc-cable-clearance.png
       - 08-pogo-and-magnet-dock-cutaway.png
  2. Compact, named-node real-CAD `hardware/mcad/assembly/OwO-Docked-System-Assembly.glb` (<= 4 MB,
     standard uncompressed glTF 2.0 buffers including toggleable `USBC_Cable_*` nodes).

Run headlessly:
  /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
      --python-exit-code 1 --python hardware/mcad/assembly/render_docked_assembly.py
"""

from __future__ import annotations

import json
import math
import os
import pathlib
import struct
import sys
import tempfile
import zlib

import bpy
from mathutils import Matrix, Vector

ASSEMBLY_DIR = pathlib.Path(__file__).resolve().parent
EXPORTS_DIR = ASSEMBLY_DIR / "exports"
RENDERS_DIR = ASSEMBLY_DIR / "renders"
SIGNOFF_PATH = ASSEMBLY_DIR / "assembly-signoff.json"
GLB_OUT_PATH = ASSEMBLY_DIR / "OwO-Docked-System-Assembly.glb"

MM = 0.001
MAX_GLB_BYTES = 4 * 1024 * 1024


def _load_component_order() -> tuple[str, ...]:
    """Load canonical component ordering from assembly-signoff.json (RULE-027 single source)."""
    if not SIGNOFF_PATH.is_file():
        raise FileNotFoundError(f"Run build_docked_assembly.py first; missing {SIGNOFF_PATH}")
    data = json.loads(SIGNOFF_PATH.read_text(encoding="utf-8"))
    return tuple(comp["name"] for comp in data["components"])


def _resolve_temp_root() -> pathlib.Path:
    """Resolve writable temp root honoring OWO_TMP_DIR / TMPDIR / system temp (zero hardcoded host paths)."""
    for var in ("OWO_BLENDER_TMPDIR", "OWO_TMP_DIR", "TMPDIR"):
        raw = os.environ.get(var, "").strip()
        if raw:
            root = pathlib.Path(raw)
            root.mkdir(parents=True, exist_ok=True)
            return root
    return pathlib.Path(tempfile.gettempdir())

# Clean non-overlapping exploded blowout offsets (dx, dy, dz) in mm.
BLOWOUT_OFFSETS_MM: dict[str, tuple[float, float, float]] = {
    "OwO_Terminal_V3_Silicone_Desk_Foot": (0.0, 0.0, 0.0),
    "OwO_Terminal_V3_Weighted_Base_Brass": (0.0, 0.0, 14.0),
    "OwO_Terminal_V3_Diffuser_Rim_Polycarbonate": (0.0, 0.0, 30.0),
    "OwO_Terminal_V3_Main_PCB_FR4_ENIG": (0.0, 0.0, 48.0),
    "OwO_Terminal_V3_Steel_Magnet_Keeper": (0.0, -14.0, 68.0),
    "OwO_Terminal_V3_Dock_Magnet_Left_N52": (0.0, -24.0, 68.0),
    "OwO_Terminal_V3_Dock_Magnet_Right_N52": (0.0, -24.0, 68.0),
    "OwO_Terminal_V3_Speaker_CES693118": (0.0, 22.0, 74.0),
    "OwO_Terminal_V3_Speaker_Poron_Gasket": (0.0, 34.0, 74.0),
    "OwO_Terminal_V3_Aluminum_Top_Shell": (0.0, 0.0, 102.0),
    "OwO_Terminal_V3_AMOLED_Poron_Cushion": (0.0, -14.0, 120.0),
    "OwO_Terminal_V3_AMOLED_Panel_Module": (0.0, -20.0, 128.0),
    "OwO_Terminal_V3_AMOLED_Cover_Glass": (0.0, -26.0, 136.0),
    "OwO_Pad_Silicone_Desk_Foot": (0.0, -48.0, 0.0),
    "OwO_Pad_Weighted_Base_Brass": (0.0, -48.0, 14.0),
    "OwO_Pad_Diffuser_Rim_Polycarbonate": (0.0, -48.0, 30.0),
    "OwO_Pad_Main_PCB_FR4_ENIG": (0.0, -48.0, 48.0),
    "OwO_Pad_FR4_Switch_Plate": (0.0, -48.0, 68.0),
    "OwO_Pad_Steel_Magnet_Keeper": (0.0, -36.0, 82.0),
    "OwO_Pad_Dock_Magnet_Left_N52": (0.0, -26.0, 82.0),
    "OwO_Pad_Dock_Magnet_Right_N52": (0.0, -26.0, 82.0),
    "OwO_Pad_Aluminum_Top_Shell": (0.0, -48.0, 96.0),
    "OwO_Pad_Cherry_MX2A_Switches": (0.0, -48.0, 122.0),
    "OwO_Pad_XDA_PBT_Keycaps": (0.0, -48.0, 146.0),
}

STANDALONE_PAD_CABLE_NAME = "USBC_Cable_Pad_Standalone_J1"


def _configure_cycles_metal(samples: int = 64, width: int = 1920, height: int = 1080) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8

    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        any_metal = False
        for dev in prefs.devices:
            if dev.type == "METAL":
                dev.use = True
                any_metal = True
        scene.cycles.device = "GPU" if any_metal else "CPU"
    except (AttributeError, KeyError, RuntimeError, TypeError) as exc:
        print(f"[WARN] Cycles Metal GPU unavailable ({exc}); falling back to CPU.", file=sys.stderr)
        scene.cycles.device = "CPU"

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except (TypeError, ValueError) as exc:
        print(f"[WARN] AgX look preset unavailable ({exc}); using default AgX look.", file=sys.stderr)
    scene.view_settings.exposure = -0.35


def _make_pbr_material(
    name: str,
    base_color: tuple[float, float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.4,
    emission_color: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
    transmission: float = 0.0,
    alpha: float = 1.0,
    coat_weight: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        raise RuntimeError(f"Material '{name}' missing Principled BSDF node")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if emission_color is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emission_color
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def _generate_owo_amoled_face_png(out_path: pathlib.Path, w: int = 600, h: int = 450) -> None:
    """Generate a crisp 600x450 OwO companion OLED screen face PNG using stdlib zlib."""
    pixels = bytearray(w * h * 4)
    # Pure OLED black background with subtle cyan border glow.
    for y in range(h):
        for x in range(w):
            idx = (y * w + x) * 4
            pixels[idx] = 2
            pixels[idx + 1] = 4
            pixels[idx + 2] = 8
            pixels[idx + 3] = 255

    def _fill_circle(cx: float, cy: float, r: float, rgba: tuple[int, int, int, int]) -> None:
        r2 = r * r
        x0 = max(0, int(cx - r - 2))
        x1 = min(w - 1, int(cx + r + 2))
        y0 = max(0, int(cy - r - 2))
        y1 = min(h - 1, int(cy + r + 2))
        for yy in range(y0, y1 + 1):
            dy = yy - cy
            for xx in range(x0, x1 + 1):
                dx = xx - cx
                d2 = dx * dx + dy * dy
                if d2 <= r2:
                    idx = (yy * w + xx) * 4
                    pixels[idx : idx + 4] = bytes(rgba)

    def _fill_ring(cx: float, cy: float, r_out: float, r_in: float, rgba: tuple[int, int, int, int]) -> None:
        ro2 = r_out * r_out
        ri2 = r_in * r_in
        x0 = max(0, int(cx - r_out - 2))
        x1 = min(w - 1, int(cx + r_out + 2))
        y0 = max(0, int(cy - r_out - 2))
        y1 = min(h - 1, int(cy + r_out + 2))
        for yy in range(y0, y1 + 1):
            dy = yy - cy
            for xx in range(x0, x1 + 1):
                dx = xx - cx
                d2 = dx * dx + dy * dy
                if ri2 <= d2 <= ro2:
                    idx = (yy * w + xx) * 4
                    pixels[idx : idx + 4] = bytes(rgba)

    def _fill_rect(x0: int, y0: int, x1: int, y1: int, rgba: tuple[int, int, int, int]) -> None:
        for yy in range(max(0, y0), min(h, y1)):
            for xx in range(max(0, x0), min(w, x1)):
                idx = (yy * w + xx) * 4
                pixels[idx : idx + 4] = bytes(rgba)

    cyan = (90, 235, 255, 255)
    soft_cyan = (28, 120, 155, 255)
    gold = (235, 195, 105, 255)
    white = (235, 250, 255, 255)

    # Subtle status bar frame at top & bottom.
    _fill_rect(28, 28, w - 28, 32, soft_cyan)
    _fill_rect(28, h - 42, 230, h - 32, cyan)
    _fill_rect(240, h - 42, w - 28, h - 32, (22, 42, 54, 255))

    # Expressive glowing OwO eyes (O  w  O).
    for ex in (165.0, 435.0):
        _fill_ring(ex, 210.0, 68.0, 42.0, cyan)
        _fill_circle(ex - 16.0, 188.0, 11.0, white)

    # Center "w" mouth arcs.
    for cx in (272.0, 328.0):
        for deg in range(15, 166):
            rad = math.radians(deg)
            px = cx + 28.0 * math.cos(rad)
            py = 236.0 + 28.0 * math.sin(rad)
            _fill_circle(px, py, 7.5, gold)

    # Cheek blushes.
    for bx in (95.0, 505.0):
        _fill_rect(int(bx - 18), 278, int(bx + 18), 287, (190, 95, 130, 255))

    # Encode RGBA PNG via stdlib zlib.
    raw_rows = bytearray()
    stride = w * 4
    for y in range(h):
        raw_rows.append(0)
        raw_rows.extend(pixels[y * stride : (y + 1) * stride])

    def _chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw_rows), level=6))
        + _chunk(b"IEND", b"")
    )
    out_path.write_bytes(png_bytes)


def _create_materials(face_png_path: pathlib.Path) -> dict[str, bpy.types.Material]:
    mats = {
        "al_matte_black": _make_pbr_material(
            "Mat_6061_Matte_Black_Anodize", (0.026, 0.028, 0.033, 1.0), metallic=0.84, roughness=0.35
        ),
        "al_xray": _make_pbr_material(
            "Mat_6061_XRay_Cutaway",
            (0.28, 0.34, 0.42, 1.0),
            metallic=0.10,
            roughness=0.15,
            alpha=0.14,
        ),
        "brass_satin": _make_pbr_material(
            "Mat_C36000_Satin_Brass", (0.788, 0.620, 0.310, 1.0), metallic=0.95, roughness=0.25
        ),
        "diffuser_glow": _make_pbr_material(
            "Mat_Smoky_PC_Diffuser_RGB",
            (0.06, 0.12, 0.16, 1.0),
            metallic=0.0,
            roughness=0.36,
            emission_color=(0.18, 0.82, 1.0, 1.0),
            emission_strength=2.8,
            transmission=0.22,
        ),
        "steel_nickel": _make_pbr_material(
            "Mat_1018_Steel_Nickel", (0.64, 0.67, 0.72, 1.0), metallic=0.94, roughness=0.22
        ),
        "magnet_n52": _make_pbr_material(
            "Mat_N52_Magnet_NiCuNi", (0.80, 0.83, 0.88, 1.0), metallic=0.97, roughness=0.14
        ),
        "silicone": _make_pbr_material(
            "Mat_50A_Matte_Silicone", (0.015, 0.016, 0.018, 1.0), metallic=0.0, roughness=0.84
        ),
        "pcb_black": _make_pbr_material(
            "Mat_PCB_Matte_Black_LPI", (0.012, 0.014, 0.018, 1.0), metallic=0.04, roughness=0.38
        ),
        "pcb_gold": _make_pbr_material(
            "Mat_PCB_ENIG_2U_Gold", (0.94, 0.72, 0.22, 1.0), metallic=0.98, roughness=0.18
        ),
        "pcb_shield": _make_pbr_material(
            "Mat_PCB_Stainless_Shield", (0.68, 0.72, 0.77, 1.0), metallic=0.94, roughness=0.24
        ),
        "pcb_ic": _make_pbr_material(
            "Mat_PCB_IC_Epoxy", (0.042, 0.046, 0.054, 1.0), metallic=0.0, roughness=0.36
        ),
        "speaker_abs": _make_pbr_material(
            "Mat_Speaker_ABS_Sealed", (0.038, 0.042, 0.050, 1.0), metallic=0.0, roughness=0.48
        ),
        "poron": _make_pbr_material(
            "Mat_Poron_Gasket", (0.075, 0.082, 0.095, 1.0), metallic=0.0, roughness=0.90
        ),
        "mx_switch": _make_pbr_material(
            "Mat_Cherry_MX2A_Clear",
            (0.68, 0.52, 0.38, 1.0),
            metallic=0.0,
            roughness=0.24,
            transmission=0.45,
            alpha=0.72,
        ),
        "pbt_keycap": _make_pbr_material(
            "Mat_XDA_PBT_Matte_Black", (0.022, 0.024, 0.028, 1.0), metallic=0.0, roughness=0.56
        ),
        "usbc_plug_metal": _make_pbr_material(
            "Mat_USBC_Plug_Stainless", (0.76, 0.78, 0.82, 1.0), metallic=0.96, roughness=0.20
        ),
        "usbc_overmold": _make_pbr_material(
            "Mat_USBC_Overmold_Graphite", (0.055, 0.062, 0.075, 1.0), metallic=0.25, roughness=0.40
        ),
        "usbc_braid": _make_pbr_material(
            "Mat_USBC_Braided_Jacket", (0.085, 0.095, 0.115, 1.0), metallic=0.0, roughness=0.78
        ),
        "usbc_gold_collar": _make_pbr_material(
            "Mat_USBC_Gold_Collar", (0.86, 0.66, 0.24, 1.0), metallic=0.95, roughness=0.22
        ),
    }

    # Emissive textured AMOLED display material (OCA-bonded glossy AR cover glass finish).
    amoled_mat = bpy.data.materials.new(name="Mat_AMOLED_OwO_Face")
    if amoled_mat.node_tree is None:
        amoled_mat.use_nodes = True
    nt = amoled_mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        raise RuntimeError("Mat_AMOLED_OwO_Face missing Principled BSDF node")
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(face_png_path))
    img.pack()
    tex_node.image = img
    bsdf.inputs["Base Color"].default_value = (0.004, 0.005, 0.008, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.06
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.9
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.03
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.2
    mats["amoled_face"] = amoled_mat
    return mats


def _assign_pcb_black_and_gold_slots(obj: bpy.types.Object, mats: dict[str, bpy.types.Material], is_terminal: bool) -> None:
    """Assign Black & Gold LPI/ENIG/Shield/IC material slots to real KiCad 10 PCB mesh polygons."""
    mesh = obj.data
    mesh.materials.clear()
    mesh.materials.append(mats["pcb_black"])   # 0: FR-4 Matte Black LPI
    mesh.materials.append(mats["pcb_gold"])    # 1: ENIG 2U" Gold pogo/pins/pads
    mesh.materials.append(mats["pcb_shield"])  # 2: Stainless USB-C shells & ESP32 RF shield
    mesh.materials.append(mats["pcb_ic"])      # 3: Dark IC epoxy & connectors

    verts = mesh.vertices
    for poly in mesh.polygons:
        cx = sum(verts[vi].co.x for vi in poly.vertices) / len(poly.vertices) * 1000.0
        cy = sum(verts[vi].co.y for vi in poly.vertices) / len(poly.vertices) * 1000.0
        cz = sum(verts[vi].co.z for vi in poly.vertices) / len(poly.vertices) * 1000.0

        # Bare FR-4 board dielectric slab (Z in [7.28, 8.85 mm]).
        if 7.28 <= cz <= 8.86:
            poly.material_index = 0
            continue

        # 5-pin Mill-Max 829/399 pogo zone -> ENIG gold pins & contacts!
        if abs(cx) <= 6.5 and -3.2 <= cy <= 6.6 and cz >= 9.0:
            poly.material_index = 1 if (cy <= 2.3 or cz <= 10.8) else 3
            continue

        if is_terminal:
            # Dual rear USB-C stainless shells at X = +/-14.0, Y >= 44.0 and ESP32 RF shield can.
            if (abs(abs(cx) - 14.0) <= 5.0 and cy >= 44.5) or (-24.5 <= cx <= -6.0 and 18.0 <= cy <= 35.0 and cz >= 9.6):
                poly.material_index = 2
            elif cz <= 7.28 or (8.86 < cz <= 9.55):
                poly.material_index = 1
            else:
                poly.material_index = 3
        else:
            # Pad rear USB-C shell at X = -27.5, Y >= -10.0.
            if -32.5 <= cx <= -22.5 and cy >= -10.0:
                poly.material_index = 2
            elif 8.86 < cz <= 9.55:
                poly.material_index = 1
            else:
                poly.material_index = 3


def _assign_usbc_cable_slots(
    obj: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
    y_overmold_front_mm: float,
    overmold_len_mm: float = 22.0,
) -> None:
    """Assign stainless tongue, graphite overmold, gold accent collar & braided jacket materials."""
    mesh = obj.data
    mesh.materials.clear()
    mesh.materials.append(mats["usbc_plug_metal"])   # 0: 8.25x2.40x6.65 mm metal tongue
    mesh.materials.append(mats["usbc_overmold"])     # 1: 13.0x7.5x22.0 mm overmold body
    mesh.materials.append(mats["usbc_gold_collar"])  # 2: subtle gold collar ring
    mesh.materials.append(mats["usbc_braid"])        # 3: strain relief boot & Ø4.5 braided tail

    verts = mesh.vertices
    y_overmold_rear = y_overmold_front_mm + overmold_len_mm
    for poly in mesh.polygons:
        cy = sum(verts[vi].co.y for vi in poly.vertices) / len(poly.vertices) * 1000.0
        if cy <= y_overmold_front_mm + 0.05:
            poly.material_index = 0
        elif cy <= y_overmold_rear - 2.2:
            poly.material_index = 1
        elif cy <= y_overmold_rear + 0.05:
            poly.material_index = 2
        else:
            poly.material_index = 3


def _uv_map_amoled_surface(obj: bpy.types.Object, mats: dict[str, bpy.types.Material], is_cover_glass: bool) -> None:
    """Project planar UVs onto the 35.0 deg AMOLED ramp front face & bind emissive face to front-facing polys."""
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data

    ramp_rad = math.radians(35.0)
    ramp_sin = math.sin(ramp_rad)
    ramp_cos = math.cos(ramp_rad)
    ramp_normal = Vector((0.0, -ramp_sin, ramp_cos))
    s_center = (30.0 / ramp_sin) * 0.5
    origin = Vector((0.0, s_center * ramp_cos * MM, (20.0 + s_center * ramp_sin) * MM))
    u_axis = Vector((1.0, 0.0, 0.0))
    v_axis = Vector((0.0, ramp_cos, ramp_sin))
    w_m = 49.0 * MM
    h_m = 36.8 * MM

    if is_cover_glass:
        mesh.materials.clear()
        mesh.materials.append(mats["pcb_black"])    # 0: dark anodized/bezel edge of cover glass
        mesh.materials.append(mats["amoled_face"])  # 1: OCA-bonded glowing AMOLED face through AR glass

    for poly in mesh.polygons:
        is_front = poly.normal.dot(ramp_normal) > 0.85
        if is_cover_glass:
            poly.material_index = 1 if is_front else 0
        for loop_idx in poly.loop_indices:
            co = mesh.vertices[mesh.loops[loop_idx].vertex_index].co
            rel = co - origin
            u = 0.5 + rel.dot(u_axis) / w_m
            v = 0.5 + rel.dot(v_axis) / h_m
            uv_layer[loop_idx].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))


def _import_all_real_cad_objs(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Object]:
    coll = bpy.data.collections.new("OwO_Docked_Real_CAD_System")
    bpy.context.scene.collection.children.link(coll)

    mat_map = {
        "OwO_Terminal_V3_Aluminum_Top_Shell": "al_matte_black",
        "OwO_Terminal_V3_Weighted_Base_Brass": "brass_satin",
        "OwO_Terminal_V3_Diffuser_Rim_Polycarbonate": "diffuser_glow",
        "OwO_Terminal_V3_Steel_Magnet_Keeper": "steel_nickel",
        "OwO_Terminal_V3_Silicone_Desk_Foot": "silicone",
        "OwO_Terminal_V3_Speaker_CES693118": "speaker_abs",
        "OwO_Terminal_V3_Speaker_Poron_Gasket": "poron",
        "OwO_Terminal_V3_AMOLED_Cover_Glass": "pcb_black",
        "OwO_Terminal_V3_AMOLED_Panel_Module": "amoled_face",
        "OwO_Terminal_V3_AMOLED_Poron_Cushion": "poron",
        "OwO_Terminal_V3_Dock_Magnet_Left_N52": "magnet_n52",
        "OwO_Terminal_V3_Dock_Magnet_Right_N52": "magnet_n52",
        "OwO_Pad_Aluminum_Top_Shell": "al_matte_black",
        "OwO_Pad_Weighted_Base_Brass": "brass_satin",
        "OwO_Pad_Diffuser_Rim_Polycarbonate": "diffuser_glow",
        "OwO_Pad_Steel_Magnet_Keeper": "steel_nickel",
        "OwO_Pad_Silicone_Desk_Foot": "silicone",
        "OwO_Pad_FR4_Switch_Plate": "pcb_black",
        "OwO_Pad_Dock_Magnet_Left_N52": "magnet_n52",
        "OwO_Pad_Dock_Magnet_Right_N52": "magnet_n52",
        "OwO_Pad_Cherry_MX2A_Switches": "mx_switch",
        "OwO_Pad_XDA_PBT_Keycaps": "pbt_keycap",
    }

    signoff_data = json.loads(SIGNOFF_PATH.read_text(encoding="utf-8"))
    usbc_ports = signoff_data["usbc_cable_clearance"]["ports"]
    cable_overmold_datums = {
        "USBC_Cable_Terminal_Host_J1": (
            float(usbc_ports["terminal_host_j1"]["seated_overmold_front_y_mm"]),
            float(usbc_ports["terminal_host_j1"]["profiles"]["chunky_braided"]["overmold_mm"][2]),
        ),
        "USBC_Cable_Terminal_Hub1_J2": (
            float(usbc_ports["terminal_hub1_j2"]["seated_overmold_front_y_mm"]),
            float(usbc_ports["terminal_hub1_j2"]["profiles"]["chunky_braided"]["overmold_mm"][2]),
        ),
        STANDALONE_PAD_CABLE_NAME: (
            float(usbc_ports["pad_standalone_j1"]["seated_overmold_front_y_mm"]),
            float(usbc_ports["pad_standalone_j1"]["profiles"]["chunky_braided"]["overmold_mm"][2]),
        ),
    }

    objects: dict[str, bpy.types.Object] = {}
    import_names = [*_load_component_order(), STANDALONE_PAD_CABLE_NAME]
    for name in import_names:
        obj_path = EXPORTS_DIR / f"{name}.obj"
        if not obj_path.is_file():
            raise FileNotFoundError(f"Missing real-CAD OBJ export: {obj_path}")
        before = set(bpy.data.objects.keys())
        res = bpy.ops.wm.obj_import(
            filepath=str(obj_path),
            forward_axis="Y",
            up_axis="Z",
            global_scale=MM,
        )
        if res != {"FINISHED"}:
            raise RuntimeError(f"OBJ import failed for {obj_path}: {res}")
        created = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before and bpy.data.objects[k].type == "MESH"]
        if not created:
            raise RuntimeError(f"No mesh imported from {obj_path}")
        primary = created[0]
        if len(created) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            for m in created:
                m.select_set(True)
            bpy.context.view_layer.objects.active = primary
            bpy.ops.object.join()

        for c in list(primary.users_collection):
            c.objects.unlink(primary)
        coll.objects.link(primary)
        primary.name = name
        primary.data.name = name

        # Bake world scale (mm -> m) directly into mesh vertices so coordinates are exact world meters.
        bpy.context.view_layer.update()
        if primary.matrix_world != Matrix.Identity(4):
            primary.data.transform(primary.matrix_world)
            primary.matrix_world = Matrix.Identity(4)

        # Apply material bindings.
        if name == "OwO_Terminal_V3_Main_PCB_FR4_ENIG":
            _assign_pcb_black_and_gold_slots(primary, mats, is_terminal=True)
        elif name == "OwO_Pad_Main_PCB_FR4_ENIG":
            _assign_pcb_black_and_gold_slots(primary, mats, is_terminal=False)
        elif name in cable_overmold_datums:
            y_front_mm, om_len_mm = cable_overmold_datums[name]
            _assign_usbc_cable_slots(primary, mats, y_overmold_front_mm=y_front_mm, overmold_len_mm=om_len_mm)
        else:
            primary.data.materials.clear()
            primary.data.materials.append(mats[mat_map[name]])

        if name == "OwO_Terminal_V3_AMOLED_Cover_Glass":
            _uv_map_amoled_surface(primary, mats, is_cover_glass=True)
        elif name == "OwO_Terminal_V3_AMOLED_Panel_Module":
            _uv_map_amoled_surface(primary, mats, is_cover_glass=False)

        # Clean sharp CAD shading.
        for poly in primary.data.polygons:
            poly.use_smooth = False

        objects[name] = primary

    bpy.context.view_layer.update()
    return objects


def _setup_studio_stage_and_lights() -> bpy.types.Object:
    studio_coll = bpy.data.collections.new("Studio_Environment")
    bpy.context.scene.collection.children.link(studio_coll)

    # Dark architectural desk surface at Z = 0.000 m so Z = 0.00-1.00 mm silicone gap casts crisp shadow.
    bpy.ops.mesh.primitive_plane_add(size=2.4, location=(0.0, 0.015, -0.0001))
    desk = bpy.context.active_object
    desk.name = "Studio_Desk_Plane"
    desk_mat = _make_pbr_material("Mat_Studio_Desk", (0.028, 0.032, 0.040, 1.0), metallic=0.08, roughness=0.38)
    desk.data.materials.append(desk_mat)
    for c in list(desk.users_collection):
        c.objects.unlink(desk)
    studio_coll.objects.link(desk)

    # Soft neutral studio world background.
    world = bpy.data.worlds.new("OwO_Studio_World")
    bpy.context.scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is None:
        raise RuntimeError("OwO_Studio_World missing Background node")
    bg.inputs["Color"].default_value = (0.035, 0.040, 0.050, 1.0)
    bg.inputs["Strength"].default_value = 0.45

    # 3-point calibrated studio softboxes (balanced for matte-black aluminum + satin brass contrast).
    def _add_area_light(name: str, loc: tuple[float, float, float], target: tuple[float, float, float], energy: float, size: float, color: tuple[float, float, float]) -> None:
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        studio_coll.objects.link(lobj)
        lobj.location = loc
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    _add_area_light("Key_Softbox_Warm", (-0.32, -0.28, 0.36), (0.0, 0.015, 0.022), 4.2, 0.32, (1.0, 0.96, 0.90))
    _add_area_light("Fill_Softbox_Cool", (0.34, -0.24, 0.26), (0.0, 0.015, 0.020), 2.4, 0.36, (0.86, 0.93, 1.0))
    _add_area_light("Rim_Softbox_Rear", (0.10, 0.38, 0.30), (0.0, 0.015, 0.025), 3.6, 0.32, (0.94, 0.97, 1.0))
    _add_area_light("Side_Profile_Fill", (-0.42, 0.02, 0.14), (0.0, 0.015, 0.022), 2.8, 0.30, (0.92, 0.95, 1.0))
    _add_area_light("Top_Strip_Highlight", (0.0, 0.02, 0.46), (0.0, 0.015, 0.025), 1.6, 0.26, (1.0, 1.0, 1.0))

    cam_data = bpy.data.cameras.new("Studio_Camera")
    cam_obj = bpy.data.objects.new("Studio_Camera", cam_data)
    studio_coll.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    return cam_obj


def _aim_camera(
    cam_obj: bpy.types.Object,
    loc_mm: tuple[float, float, float],
    target_mm: tuple[float, float, float],
    lens_mm: float = 65.0,
    ortho_scale_mm: float | None = None,
) -> None:
    loc = Vector(loc_mm) * MM
    target = Vector(target_mm) * MM
    cam_obj.location = loc
    cam_obj.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
    if ortho_scale_mm is not None:
        cam_obj.data.type = "ORTHO"
        cam_obj.data.ortho_scale = ortho_scale_mm * MM
    else:
        cam_obj.data.type = "PERSP"
        cam_obj.data.lens = lens_mm
    cam_obj.data.clip_start = 0.005
    cam_obj.data.clip_end = 10.0


def _set_offsets(objects: dict[str, bpy.types.Object], offsets_mm: dict[str, tuple[float, float, float]] | None) -> None:
    for name, obj in objects.items():
        if offsets_mm is None:
            obj.location = (0.0, 0.0, 0.0)
        else:
            dx, dy, dz = offsets_mm.get(name, (0.0, 0.0, 0.0))
            obj.location = (dx * MM, dy * MM, dz * MM)
    bpy.context.view_layer.update()


def _set_visibility(objects: dict[str, bpy.types.Object], hidden_names: set[str]) -> None:
    for name, obj in objects.items():
        hide = name in hidden_names
        obj.hide_render = hide
        obj.hide_viewport = hide
    bpy.context.view_layer.update()


def _export_compact_real_cad_glb(
    objects: dict[str, bpy.types.Object],
    out_path: pathlib.Path,
    exclude_names: set[str] | None = None,
) -> int:
    """Export named-node real-CAD GLB (<= 4 MB) without Draco so stock Three.js viewers load it cleanly."""
    excluded = exclude_names or set()
    export_objs = {k: v for k, v in objects.items() if k not in excluded}

    # Decimate heavy PCB / grille meshes lightly only if needed to fit <= 4 MB raw GLB budget.
    def _do_export() -> int:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in export_objs.values():
            obj.select_set(True)
        res = bpy.ops.export_scene.gltf(
            filepath=str(out_path),
            export_format="GLB",
            use_selection=True,
            export_apply=True,
            export_materials="EXPORT",
            export_draco_mesh_compression_enable=False,
        )
        if res != {"FINISHED"}:
            raise RuntimeError(f"GLB export failed for {out_path}: {res}")
        return out_path.stat().st_size

    size = _do_export()
    print(f"[GLB] Initial real-CAD GLB size: {size / (1024 * 1024):.2f} MB")

    if size > MAX_GLB_BYTES:
        # Progressively apply clean planar/collapse decimation on highest-poly parts first.
        for ratio in (0.45, 0.30, 0.20, 0.14):
            for obj in export_objs.values():
                poly_count = len(obj.data.polygons)
                if poly_count < 1500:
                    continue
                mod = obj.modifiers.get("GLB_Decimate")
                if mod is None:
                    mod = obj.modifiers.new(name="GLB_Decimate", type="DECIMATE")
                mod.decimate_type = "COLLAPSE"
                mod.ratio = ratio
            bpy.context.view_layer.update()
            size = _do_export()
            print(f"[GLB] Decimated (ratio={ratio:.2f}) real-CAD GLB size: {size / (1024 * 1024):.2f} MB")
            if size <= MAX_GLB_BYTES:
                break

    if size > MAX_GLB_BYTES:
        raise RuntimeError(f"Real-CAD GLB size {size} bytes still exceeds {MAX_GLB_BYTES} byte limit")
    return size


def _render_to_file(out_path: pathlib.Path) -> None:
    bpy.context.scene.render.filepath = str(out_path)
    res = bpy.ops.render.render(write_still=True)
    if res != {"FINISHED"} or not out_path.is_file():
        raise RuntimeError(f"Blender render failed for {out_path}: {res}")


def main() -> int:
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _configure_cycles_metal(samples=64, width=1920, height=1080)

    with tempfile.TemporaryDirectory(prefix="owo_amoled_face_", dir=_resolve_temp_root()) as tmp_dir:
        tmp_face_png = pathlib.Path(tmp_dir) / "owo_face_600x450.png"
        _generate_owo_amoled_face_png(tmp_face_png)
        mats = _create_materials(tmp_face_png)

    objects = _import_all_real_cad_objs(mats)
    cam_obj = _setup_studio_stage_and_lights()

    all_cables = {
        "USBC_Cable_Terminal_Host_J1",
        "USBC_Cable_Terminal_Hub1_J2",
        STANDALONE_PAD_CABLE_NAME,
    }
    terminal_parts = {k for k in objects if k.startswith("OwO_Terminal_V3_")}

    # 1. Hero Front 3/4 Docked Monolith (78 x 107 x 50 mm, clean sculptural view).
    _set_offsets(objects, None)
    _set_visibility(objects, all_cables)
    _aim_camera(cam_obj, (-182.0, -196.0, 132.0), (0.0, 12.0, 22.0), lens_mm=62.0)
    _render_to_file(RENDERS_DIR / "01-docked-hero-front34.png")

    # 2. Rear 3/4 CNC Micro-Dot Speaker Grille + Dual Terminal USB-C + Pad Rear USB-C.
    _aim_camera(cam_obj, (-176.0, 224.0, 114.0), (0.0, 16.0, 22.0), lens_mm=62.0)
    _render_to_file(RENDERS_DIR / "02-docked-rear-grille-io.png")

    # 3. X-Ray Cutaway revealing BOTH real KiCad 10 Black & Gold PCBs, 5-pin pogo mate, magnets, speaker, AMOLED.
    objects["OwO_Terminal_V3_Aluminum_Top_Shell"].data.materials[0] = mats["al_xray"]
    objects["OwO_Pad_Aluminum_Top_Shell"].data.materials[0] = mats["al_xray"]
    _aim_camera(cam_obj, (-186.0, -148.0, 118.0), (0.0, 12.0, 22.0), lens_mm=60.0)
    _render_to_file(RENDERS_DIR / "03-docked-xray-cutaway.png")

    # Restore opaque bead-blasted matte-black shells.
    objects["OwO_Terminal_V3_Aluminum_Top_Shell"].data.materials[0] = mats["al_matte_black"]
    objects["OwO_Pad_Aluminum_Top_Shell"].data.materials[0] = mats["al_matte_black"]

    # 4. Exploded Full-System Blowout (all 24 real-CAD hardware sub-assemblies floating cleanly).
    _set_offsets(objects, BLOWOUT_OFFSETS_MM)
    _aim_camera(cam_obj, (-365.0, -350.0, 290.0), (0.0, -6.0, 74.0), lens_mm=54.0)
    _render_to_file(RENDERS_DIR / "04-docked-exploded-blowout.png")

    # 5. Side Orthographic Profile Datum Proof (0.00 mm coplanar Diffuser Rim Z=4.5-6.7 & Brass Z=1.0-4.5).
    _set_offsets(objects, None)
    _aim_camera(cam_obj, (-260.0, 13.5, 24.0), (0.0, 13.5, 24.0), ortho_scale_mm=138.0)
    _render_to_file(RENDERS_DIR / "05-docked-side-profile-datum.png")

    # 6. Close-Up #108 Proof Shot 1: Terminal Rear USB-C J1 & J2 Seated Chunky Braided Cables + Cutaway.
    # Ghost the aluminum shell & hide the rear speaker above Z=14.95 so both seated GCT USB4105 plugs,
    # Z=6.55 satin-brass cradles, and 14.60x7.85 mm arches are crystal-clear with zero occlusion.
    _set_offsets(objects, None)
    _set_visibility(
        objects,
        {
            STANDALONE_PAD_CABLE_NAME,
            "OwO_Terminal_V3_Speaker_CES693118",
            "OwO_Terminal_V3_Speaker_Poron_Gasket",
        },
    )
    objects["OwO_Terminal_V3_Aluminum_Top_Shell"].data.materials[0] = mats["al_xray"]
    _aim_camera(cam_obj, (-74.0, 148.0, 56.0), (0.0, 61.0, 11.0), lens_mm=65.0)
    _render_to_file(RENDERS_DIR / "06-usbc-cables-rear-clearance.png")
    objects["OwO_Terminal_V3_Aluminum_Top_Shell"].data.materials[0] = mats["al_matte_black"]

    # 7. Close-Up #108 Proof Shot 2: Detached OwO Pad Standalone Rear USB-C Seated Braided Cable + Bezel Clearance.
    _set_offsets(objects, None)
    _set_visibility(
        objects,
        terminal_parts | {"USBC_Cable_Terminal_Host_J1", "USBC_Cable_Terminal_Hub1_J2"},
    )
    _aim_camera(cam_obj, (-66.0, 86.0, 44.0), (-16.0, -4.0, 11.5), lens_mm=68.0)
    _render_to_file(RENDERS_DIR / "07-pad-usbc-cable-clearance.png")

    # 8. Close-Up #108 Proof Shot 3: Dock Seam Cutaway (5-Pin Mill-Max 829<->399 Mid-Stroke + Ø8x3 N52 Magnets Flush
    #    Against 0.50 mm Al Skin + Swept X-Dogbone Corner Relief + 1018 Steel Keepers).
    _set_offsets(objects, None)
    _set_visibility(
        objects,
        all_cables
        | {
            "OwO_Terminal_V3_AMOLED_Cover_Glass",
            "OwO_Terminal_V3_AMOLED_Panel_Module",
            "OwO_Terminal_V3_AMOLED_Poron_Cushion",
            "OwO_Terminal_V3_Speaker_CES693118",
            "OwO_Terminal_V3_Speaker_Poron_Gasket",
            "OwO_Pad_XDA_PBT_Keycaps",
            "OwO_Pad_Cherry_MX2A_Switches",
            "OwO_Pad_FR4_Switch_Plate",
        },
    )
    objects["OwO_Terminal_V3_Aluminum_Top_Shell"].data.materials[0] = mats["al_xray"]
    objects["OwO_Pad_Aluminum_Top_Shell"].data.materials[0] = mats["al_xray"]
    _aim_camera(cam_obj, (-48.0, -52.0, 54.0), (0.0, 1.0, 11.5), lens_mm=60.0)
    _render_to_file(RENDERS_DIR / "08-pogo-and-magnet-dock-cutaway.png")

    # Restore opaque state & visibility for GLB export (all 24 hardware parts + 2 toggleable docked USB-C cables).
    objects["OwO_Terminal_V3_Aluminum_Top_Shell"].data.materials[0] = mats["al_matte_black"]
    objects["OwO_Pad_Aluminum_Top_Shell"].data.materials[0] = mats["al_matte_black"]
    _set_visibility(objects, {STANDALONE_PAD_CABLE_NAME})

    glb_bytes = _export_compact_real_cad_glb(
        objects, GLB_OUT_PATH, exclude_names={STANDALONE_PAD_CABLE_NAME}
    )
    print(f"[OK] Rendered 8 studio/close-up PNGs & exported {GLB_OUT_PATH.name} ({glb_bytes / (1024 * 1024):.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
