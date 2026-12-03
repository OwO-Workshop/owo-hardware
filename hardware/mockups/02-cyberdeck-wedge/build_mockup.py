"""
OwO Terminal + OwO Pad — Concept B: "Cyberdeck Wedge"
Blender 5.2.1 LTS procedural CAD-accurate studio mockup & 4-view renderer.

Scale: 1 mm = 0.001 m (Blender meters).
Coordinate convention:
  - Desk plane: Z = 0.0
  - X: Left (-X) to Right (+X), centered at X = 0
  - Y: Front (-Y, toward user) to Back (+Y, away from user)
  - Docking seam plane: Y = 0.0
    - OwO Terminal occupies Y in [0.0, +86.0] mm, X in [-39.0, +39.0] mm
    - OwO Pad (docked) occupies Y in [-56.6, 0.0] mm, X in [-37.5, +37.5] mm

Outputs:
  - docs/mockups/02-cyberdeck-wedge/01-hero-docked.png
  - docs/mockups/02-cyberdeck-wedge/02-detached-pogo.png
  - docs/mockups/02-cyberdeck-wedge/03-rear-io-acoustics.png
  - docs/mockups/02-cyberdeck-wedge/04-side-profile.png
"""

import math
import os
import tempfile
from pathlib import Path
import struct
import zlib

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

MM = 0.001

REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
OUT_DIR = os.path.join(REPO_ROOT, "docs/mockups/02-cyberdeck-wedge")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-02")


# ---------------------------------------------------------------------------
# 1. Programmatic 600x450 Emissive AMOLED Texture (pure Python PNG)
# ---------------------------------------------------------------------------

FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "w": ["00000", "00000", "10001", "10101", "10101", "11011", "10001"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    "*": ["00000", "00000", "01110", "01110", "01110", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def write_png(filepath, width, height, pixels_rgb):
    """Write an 8-bit RGB PNG from a flat bytearray of length width*height*3."""
    def png_chunk(chunk_type, data):
        chunk = chunk_type + data
        crc = zlib.crc32(chunk) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk + struct.pack(">I", crc)

    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw.extend(pixels_rgb[y * stride:(y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", ihdr)
    png += png_chunk(b"IDAT", zlib.compress(bytes(raw), level=6))
    png += png_chunk(b"IEND", b"")

    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "wb") as f:
        f.write(png)


def generate_amoled_texture(filepath):
    """Generate crisp 600x450 pure-#000000 cyberdeck OwO AMOLED screen PNG."""
    W, H = 600, 450
    buf = bytearray(W * H * 3)  # pure #000000 OLED black

    TEAL = (0, 245, 212)
    TEAL_DIM = (10, 96, 90)
    TEAL_MID = (0, 182, 165)
    WHITE = (242, 255, 254)
    MAGENTA = (255, 42, 138)
    MAGENTA_DIM = (118, 18, 68)

    def fill_rect(x0, y0, x1, y1, col):
        x0 = max(0, int(x0))
        y0 = max(0, int(y0))
        x1 = min(W, int(x1))
        y1 = min(H, int(y1))
        for yy in range(y0, y1):
            row_off = yy * W * 3
            for xx in range(x0, x1):
                i = row_off + xx * 3
                buf[i] = col[0]
                buf[i + 1] = col[1]
                buf[i + 2] = col[2]

    def draw_text(text, x, y, scale, col, spacing=1):
        cx = x
        for ch in text:
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        fill_rect(
                            cx + gx * scale,
                            y + gy * scale,
                            cx + (gx + 1) * scale,
                            y + (gy + 1) * scale,
                            col,
                        )
            cx += (5 + spacing) * scale

    def draw_pixel_circle(cx, cy, r_outer, r_inner, step, col):
        for gy in range(-r_outer - step, r_outer + step + 1, step):
            for gx in range(-r_outer - step, r_outer + step + 1, step):
                d = math.hypot(gx, gy)
                if r_inner <= d <= r_outer:
                    fill_rect(cx + gx, cy + gy, cx + gx + step - 1, cy + gy + step - 1, col)

    # Outer cyberdeck corner brackets
    fill_rect(18, 18, 52, 22, TEAL_DIM)
    fill_rect(18, 18, 22, 52, TEAL_DIM)
    fill_rect(W - 52, 18, W - 18, 22, TEAL_DIM)
    fill_rect(W - 22, 18, W - 18, 52, TEAL_DIM)
    fill_rect(18, H - 22, 52, H - 18, TEAL_DIM)
    fill_rect(18, H - 52, 22, H - 18, TEAL_DIM)
    fill_rect(W - 52, H - 22, W - 18, H - 18, TEAL_DIM)
    fill_rect(W - 22, H - 52, W - 18, H - 18, TEAL_DIM)

    # Top status bar
    fill_rect(34, 34, 48, 48, TEAL)
    draw_text("SYS:ONLINE", 60, 31, 3, TEAL_MID)
    draw_text("USB-DOCK", 422, 31, 3, WHITE)
    fill_rect(384, 44, 390, 52, TEAL)
    fill_rect(394, 38, 400, 52, TEAL)
    fill_rect(404, 31, 410, 52, TEAL)
    fill_rect(28, 66, W - 28, 69, TEAL_DIM)

    # Centerpiece: Pixel-art OwO Cyberdeck Mascot Face  ◉ ◡ ◉
    px = 6
    eye_y = 192
    left_eye_x = 176
    right_eye_x = 424

    for ex in (left_eye_x, right_eye_x):
        draw_pixel_circle(ex, eye_y, 50, 34, px, TEAL)
        draw_pixel_circle(ex, eye_y, 21, 0, px, WHITE)
        fill_rect(ex - 26, eye_y - 26, ex - 14, eye_y - 14, WHITE)
        fill_rect(ex - 64, eye_y - 3, ex - 54, eye_y + 3, TEAL_DIM)
        fill_rect(ex + 54, eye_y - 3, ex + 64, eye_y + 3, TEAL_DIM)

    # Cyber-magenta pixel blush dashes
    for bx in (96, 462):
        for i in range(3):
            ox = bx + i * 14
            fill_rect(ox, 252, ox + 8, 258, MAGENTA)
            fill_rect(ox - 4, 260, ox + 4, 266, MAGENTA_DIM)

    # Crisp pixel-art '◡' smile
    smile_cx = 300
    smile_cy = 212
    for ang_deg in range(20, 161, 4):
        ang = math.radians(ang_deg)
        sx = int(round((smile_cx + 46 * math.cos(ang)) / px)) * px
        sy = int(round((smile_cy + 34 * math.sin(ang)) / px)) * px
        fill_rect(sx, sy, sx + px + 2, sy + px + 2, TEAL)
        if 45 <= ang_deg <= 135:
            fill_rect(sx + 1, sy + 1, sx + px - 1, sy + px - 1, WHITE)

    # Side telemetry ticks
    for i in range(6):
        ty = 124 + i * 24
        bar_w = 18 if i in (1, 3, 4) else 10
        fill_rect(34, ty, 34 + bar_w, ty + 8, TEAL_DIM if i % 2 == 0 else TEAL_MID)
        fill_rect(W - 34 - bar_w, ty, W - 34, ty + 8, TEAL_DIM if i % 2 == 0 else TEAL_MID)

    # Bottom Telemetry Section
    fill_rect(28, 300, W - 28, 303, TEAL_DIM)

    bars = [
        ("AI", 0.82, TEAL, 314),
        ("SPK", 0.64, TEAL_MID, 340),
        ("RGB", 0.90, MAGENTA, 366),
    ]
    for label, frac, col, by in bars:
        draw_text(label, 36, by, 2, TEAL_MID)
        segs = 18
        lit = int(round(segs * frac))
        for s in range(segs):
            sx = 104 + s * 13
            if s < lit:
                c = MAGENTA if (label == "AI" and s >= 14) else col
            else:
                c = (12, 34, 34)
            fill_rect(sx, by + 1, sx + 9, by + 14, c)

    # Audio visualizer spectrum bars
    spec_heights = [22, 42, 60, 36, 54, 64, 48, 30, 46, 26]
    for i, sh in enumerate(spec_heights):
        sx = 374 + i * 19
        base_y = 380
        for seg_y in range(0, sh, 8):
            c = MAGENTA if seg_y >= 48 else (WHITE if seg_y >= 36 else TEAL)
            fill_rect(sx, base_y - seg_y - 6, sx + 13, base_y - seg_y, c)

    # Bottom Monospace Readout: "OwO-DECK • READY"
    readout = "OwO-DECK * READY"
    scale = 4
    text_w = len(readout) * 6 * scale - scale
    tx = (W - text_w) // 2
    ty = 398
    draw_text("OwO-DECK", tx, ty, scale, WHITE)
    draw_text("*", tx + 9 * 6 * scale, ty, scale, MAGENTA)
    draw_text("READY", tx + 11 * 6 * scale, ty, scale, TEAL)

    write_png(filepath, W, H, buf)
    return filepath


# ---------------------------------------------------------------------------
# 2. Scene, Cycles METAL & Color Management Setup
# ---------------------------------------------------------------------------

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def setup_cycles_metal(scene, samples=64, width=1280, height=720):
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
    metal_enabled = False
    for dev in prefs.devices:
        if dev.type == "METAL":
            dev.use = True
            metal_enabled = True
        else:
            dev.use = False
    scene.cycles.device = "GPU" if metal_enabled else "CPU"
    print(f"[Cycles] device={scene.cycles.device}, metal_enabled={metal_enabled}")

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # AgX + Medium High Contrast
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.look = "Medium High Contrast"
        except Exception:
            pass
    scene.view_settings.exposure = 0.0

    # Deep dark studio environment so specular highlights & RGB glow pop dramatically
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.008, 0.010, 0.014, 1.0)
        bg.inputs["Strength"].default_value = 0.22


# ---------------------------------------------------------------------------
# 3. Physically Plausible Blender 5.2 PBR Materials (Moody Matte-Black CNC)
# ---------------------------------------------------------------------------

def make_principled(name, base_color, metallic=0.0, roughness=0.4,
                    specular=0.5, coat=0.0, coat_rough=0.05,
                    transmission=0.0, ior=1.45, emission_col=None,
                    emission_str=0.0, bump_scale=None, bump_str=0.02):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission_col is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission_col, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_str

    if bump_scale is not None:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.65
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.00018
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_rgb_gradient_mat(name, emission_strength, translucent=False):
    """Electric-teal to cyber-magenta gradient driven by world X/Y diagonal."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = -0.042
    map_r.inputs["From Max"].default_value = 0.042
    map_r.inputs["To Min"].default_value = 0.0
    map_r.inputs["To Max"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    elems[0].position = 0.14
    elems[0].color = (0.0, 0.96, 0.84, 1.0)     # electric teal #00F5D4
    elems[1].position = 0.86
    elems[1].color = (1.0, 0.08, 0.46, 1.0)     # cyber magenta #FF1475
    mid = ramp.color_ramp.elements.new(0.55)
    mid.color = (0.12, 0.45, 0.96, 1.0)         # electric cobalt transition

    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])

    if translucent:
        bsdf.inputs["Base Color"].default_value = (0.04, 0.05, 0.07, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.28
        bsdf.inputs["IOR"].default_value = 1.58
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.55
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.45
            bsdf.inputs["Coat Roughness"].default_value = 0.08
    else:
        bsdf.inputs["Base Color"].default_value = (0.01, 0.01, 0.01, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.4

    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_amoled_material(tex_path):
    mat = bpy.data.materials.new("AMOLED_Active")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(tex_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.interpolation = "Closest"

    bsdf.inputs["Base Color"].default_value = (0.001, 0.001, 0.002, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.035
    bsdf.inputs["IOR"].default_value = 1.52
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.50
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
        bsdf.inputs["Coat Roughness"].default_value = 0.02

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.2
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_materials(tex_path):
    # Bead-blasted matte-black anodized 6061 aluminum (velvety stealth black, no glossy coat)
    al_black = make_principled(
        "Aluminum_MatteBlack",
        base_color=(0.015, 0.017, 0.021),
        metallic=0.72,
        roughness=0.47,
        specular=0.42,
        coat=0.0,
        coat_rough=0.35,
        bump_scale=2400.0,
        bump_str=0.032,
    )
    al_recess = make_principled(
        "Aluminum_Recess",
        base_color=(0.010, 0.011, 0.013),
        metallic=0.68,
        roughness=0.48,
        bump_scale=1800.0,
        bump_str=0.022,
    )
    # Heavy satin-brushed brass Weighted Base plinth
    brass = make_principled(
        "Brass_Satin",
        base_color=(0.74, 0.51, 0.19),
        metallic=1.0,
        roughness=0.26,
        specular=0.58,
        coat=0.10,
        coat_rough=0.20,
        bump_scale=1100.0,
        bump_str=0.014,
    )
    diffuser = make_rgb_gradient_mat("Polycarb_DiffuserRim", emission_strength=4.2, translucent=True)
    led_core = make_rgb_gradient_mat("RGB_LED_Core", emission_strength=18.0, translucent=False)
    key_rgb = make_rgb_gradient_mat("RGB_PerKey", emission_strength=7.5, translucent=False)

    silicone = make_principled(
        "Silicone_Foot",
        base_color=(0.008, 0.009, 0.010),
        metallic=0.0,
        roughness=0.90,
        specular=0.20,
    )
    pbt = make_principled(
        "PBT_Keycap_MatteBlack",
        base_color=(0.0085, 0.0095, 0.0115),
        metallic=0.0,
        roughness=0.64,
        specular=0.30,
        bump_scale=1800.0,
        bump_str=0.036,
    )
    glass = make_principled(
        "AMOLED_CoverGlass",
        base_color=(0.003, 0.003, 0.005),
        metallic=0.0,
        roughness=0.025,
        specular=0.62,
        coat=1.0,
        coat_rough=0.015,
        ior=1.52,
    )
    amoled = make_amoled_material(tex_path)
    gold = make_principled(
        "Gold_MillMax",
        base_color=(0.96, 0.72, 0.19),
        metallic=1.0,
        roughness=0.16,
    )
    nickel = make_principled(
        "Nickel_N52",
        base_color=(0.72, 0.75, 0.80),
        metallic=1.0,
        roughness=0.22,
        bump_scale=1400.0,
        bump_str=0.010,
    )
    steel = make_principled(
        "Steel_USBC",
        base_color=(0.64, 0.67, 0.72),
        metallic=1.0,
        roughness=0.24,
    )
    insulator = make_principled(
        "PEEK_Insulator",
        base_color=(0.010, 0.011, 0.013),
        metallic=0.0,
        roughness=0.62,
    )
    acoustic_mesh = make_principled(
        "Acoustic_Mesh",
        base_color=(0.005, 0.006, 0.007),
        metallic=0.0,
        roughness=0.94,
        bump_scale=2800.0,
        bump_str=0.10,
    )
    speaker_cone = make_principled(
        "Speaker_DMA45",
        base_color=(0.045, 0.050, 0.060),
        metallic=0.88,
        roughness=0.32,
    )
    # Matte dark graphite desk plane (#121418 sRGB -> ~(0.006, 0.007, 0.009) linear)
    desk = make_principled(
        "Desk_Graphite",
        base_color=(0.0065, 0.0075, 0.0100),
        metallic=0.0,
        roughness=0.56,
        specular=0.35,
        bump_scale=480.0,
        bump_str=0.007,
    )

    return {
        "al_black": al_black,
        "al_recess": al_recess,
        "brass": brass,
        "diffuser": diffuser,
        "led_core": led_core,
        "key_rgb": key_rgb,
        "silicone": silicone,
        "pbt": pbt,
        "glass": glass,
        "amoled": amoled,
        "gold": gold,
        "nickel": nickel,
        "steel": steel,
        "insulator": insulator,
        "acoustic_mesh": acoustic_mesh,
        "speaker_cone": speaker_cone,
        "desk": desk,
    }


# ---------------------------------------------------------------------------
# 4. CAD Geometry Helpers (BMesh in millimeters)
# ---------------------------------------------------------------------------

def link_obj(obj, parent=None):
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def finalize_cad_shading(obj, split_angle_deg=28.0):
    """
    Guarantee razor-sharp CNC planar surfaces and silky-smooth fillets/cylinders
    in Blender 5.2 (without removed use_auto_smooth) by adding an EDGE_SPLIT
    modifier AFTER all Booleans! Zero smooth-shading normal pillows on flat walls.
    """
    mesh = obj.data
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.update()
    # Remove any old edge split modifier
    for m in list(obj.modifiers):
        if m.type == "EDGE_SPLIT":
            obj.modifiers.remove(m)
    mod = obj.modifiers.new(name="CAD_EdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(split_angle_deg)
    mod.use_edge_sharp = True


def add_rounded_rect_loop(width, depth, radius, segments=8):
    """Return 2D (x, y) counter-clockwise points for a rounded rectangle centered at (0, 0)."""
    hw = width * 0.5
    hd = depth * 0.5
    r = min(radius, hw * 0.95, hd * 0.95)
    corners = [
        (hw - r, hd - r, 0.0, math.pi * 0.5),
        (-hw + r, hd - r, math.pi * 0.5, math.pi),
        (-hw + r, -hd + r, math.pi, math.pi * 1.5),
        (hw - r, -hd + r, math.pi * 1.5, math.pi * 2.0),
    ]
    pts = []
    for cx, cy, a0, a1 in corners:
        for i in range(segments + 1):
            a = a0 + (a1 - a0) * (i / segments)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def make_chamfered_slab(name, width, depth, z0, z1, radius=3.0,
                        chamfer_bot=0.0, chamfer_top=0.0,
                        center_x=0.0, center_y=0.0, mat=None, parent=None):
    """Build a watertight rounded-rectangle CNC slab from z0 to z1 with optional top/bottom chamfers."""
    bm = bmesh.new()
    slices = []
    if chamfer_bot > 0.0:
        slices.append((z0, -chamfer_bot))
        slices.append((z0 + chamfer_bot, 0.0))
    else:
        slices.append((z0, 0.0))

    if chamfer_top > 0.0:
        slices.append((z1 - chamfer_top, 0.0))
        slices.append((z1, -chamfer_top))
    else:
        slices.append((z1, 0.0))

    rings = []
    for z, inset in slices:
        pts = add_rounded_rect_loop(width + 2.0 * inset, depth + 2.0 * inset,
                                    max(0.4, radius + inset), segments=8)
        ring = [bm.verts.new(((center_x + x) * MM, (center_y + y) * MM, z * MM)) for (x, y) in pts]
        rings.append(ring)

    n = len(rings[0])
    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat:
        obj.data.materials.append(mat)
    finalize_cad_shading(obj, 28.0)
    return link_obj(obj, parent)


def make_box(name, size_xyz, loc_xyz, rot_euler=(0.0, 0.0, 0.0),
             bevel=0.0, bevel_segs=2, mat=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz
    for v in bm.verts:
        v.co.x *= sx * MM
        v.co.y *= sy * MM
        v.co.z *= sz * MM
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm, geom=bm.edges[:], offset=bevel * MM,
            segments=bevel_segs, affect="EDGES", clamp_overlap=True,
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
    obj.rotation_euler = rot_euler
    if mat:
        obj.data.materials.append(mat)
    finalize_cad_shading(obj, 30.0)
    return link_obj(obj, parent)


def make_stadium_prism(name, width, height, depth, axis="Y", loc_xyz=(0, 0, 0),
                       bevel=0.0, mat=None, parent=None):
    """Stadium (pill-shaped) extrusion for USB-C cutouts, shells, and acoustic grille slots."""
    bm = bmesh.new()
    r = height * 0.5
    straight = max(0.05, width - height)
    hs = straight * 0.5
    segs = 10
    pts = []
    for i in range(segs + 1):
        a = -math.pi * 0.5 + math.pi * (i / segs)
        pts.append((hs + r * math.cos(a), r * math.sin(a)))
    for i in range(segs + 1):
        a = math.pi * 0.5 + math.pi * (i / segs)
        pts.append((-hs + r * math.cos(a), r * math.sin(a)))

    hd = depth * 0.5
    ring0 = []
    ring1 = []
    for u, v in pts:
        if axis == "Y":
            ring0.append(bm.verts.new((u * MM, -hd * MM, v * MM)))
            ring1.append(bm.verts.new((u * MM, +hd * MM, v * MM)))
        elif axis == "X":
            ring0.append(bm.verts.new((-hd * MM, u * MM, v * MM)))
            ring1.append(bm.verts.new((+hd * MM, u * MM, v * MM)))
        else:
            ring0.append(bm.verts.new((u * MM, v * MM, -hd * MM)))
            ring1.append(bm.verts.new((u * MM, v * MM, +hd * MM)))

    n = len(pts)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((ring0[i], ring0[ni], ring1[ni], ring1[i]))
    bm.faces.new(list(reversed(ring0)))
    bm.faces.new(ring1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel * MM,
                        segments=1, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
    if mat:
        obj.data.materials.append(mat)
    finalize_cad_shading(obj, 30.0)
    return link_obj(obj, parent)


def make_cylinder(name, diameter, length, axis="Y", loc_xyz=(0, 0, 0),
                  segments=36, bevel=0.0, mat=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=diameter * 0.5 * MM,
        radius2=diameter * 0.5 * MM,
        depth=length * MM,
    )
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.8]
        if cap_edges:
            bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel * MM,
                            segments=2, affect="EDGES", clamp_overlap=True)
    if axis == "Y":
        bmesh.ops.rotate(bm, verts=bm.verts[:], cent=(0, 0, 0),
                         matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"))
    elif axis == "X":
        bmesh.ops.rotate(bm, verts=bm.verts[:], cent=(0, 0, 0),
                         matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
    if mat:
        obj.data.materials.append(mat)
    finalize_cad_shading(obj, 32.0)
    return link_obj(obj, parent)


def apply_boolean_diff(target_obj, cutter_obj, solver="EXACT"):
    # Temporarily remove edge-split before boolean, then caller re-applies once all cuts finish
    for m in list(target_obj.modifiers):
        if m.type == "EDGE_SPLIT":
            target_obj.modifiers.remove(m)
    mod = target_obj.modifiers.new(name=f"Bool_{cutter_obj.name}", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter_obj
    try:
        mod.solver = solver
    except Exception:
        pass
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)


def add_usbc_port_assembly(prefix, x_mm, y_face_mm, z_mm, facing_sign,
                           body_to_cut, mats, parent=None):
    """Cut a recessed chamfered USB-C port and place steel shell + matte tongue."""
    cut_depth = 5.0
    cutter = make_stadium_prism(
        f"{prefix}_Cut", width=9.6, height=3.8, depth=cut_depth,
        axis="Y",
        loc_xyz=(x_mm, y_face_mm - facing_sign * (cut_depth * 0.5 - 1.2), z_mm),
    )
    apply_boolean_diff(body_to_cut, cutter)

    shell_depth = 3.2
    shell_y = y_face_mm - facing_sign * (shell_depth * 0.5 + 0.35)
    shell = make_stadium_prism(
        f"{prefix}_Shell", width=8.94, height=3.26, depth=shell_depth,
        axis="Y", loc_xyz=(x_mm, shell_y, z_mm), bevel=0.10,
        mat=mats["steel"], parent=parent,
    )
    inner_cav = make_stadium_prism(
        f"{prefix}_InnerCut", width=8.1, height=2.45, depth=shell_depth + 1.0,
        axis="Y", loc_xyz=(x_mm, shell_y + facing_sign * 0.3, z_mm),
    )
    apply_boolean_diff(shell, inner_cav)
    finalize_cad_shading(shell, 30.0)

    make_box(
        f"{prefix}_Back", (8.2, 0.6, 2.5),
        (x_mm, y_face_mm - facing_sign * 3.3, z_mm),
        mat=mats["insulator"], parent=parent,
    )
    make_box(
        f"{prefix}_Tongue", (6.7, 2.6, 0.72),
        (x_mm, y_face_mm - facing_sign * 1.9, z_mm),
        bevel=0.06, mat=mats["insulator"], parent=parent,
    )
    make_box(
        f"{prefix}_Contacts", (5.6, 1.8, 0.78),
        (x_mm, y_face_mm - facing_sign * 1.7, z_mm),
        mat=mats["gold"], parent=parent,
    )


# ---------------------------------------------------------------------------
# 5. Build OwO Terminal — Concept B: "Cyberdeck Wedge"
# ---------------------------------------------------------------------------

def build_cyberdeck_wedge_shell(name, width, depth, z_base, z_front, z_rear,
                                slope_deg, corner_r=2.5, chamfer=1.1, mat=None, parent=None):
    """
    Build the exact CNC Cyberdeck Wedge upper aluminum housing:
      - Width: 78.0 mm (X in [-39, +39])
      - Depth: 86.0 mm (Y in [0, +86])
      - Base starts at z_base = 8.0 mm
      - Front dock wall height: z_front = 20.0 mm at Y = 0.0
      - Rises along an EXACT 35.0 deg reclined display plane from (Y=0.8, Z=20.0)
        to (Y_knee = 55.07, Z=58.0), then flat cyberdeck rear crown to (Y=86.0, Z=58.0).
    """
    bm = bmesh.new()
    hw = width * 0.5
    slope_rad = math.radians(slope_deg)
    y_slope_start = 0.8
    y_knee = y_slope_start + (z_rear - z_front) / math.tan(slope_rad)

    profile_yz = [
        (0.0, z_base),
        (depth, z_base),
        (depth, z_rear),
        (y_knee, z_rear),
        (y_slope_start, z_front),
        (0.0, z_front),
    ]

    left_verts = [bm.verts.new((-hw * MM, y * MM, z * MM)) for (y, z) in profile_yz]
    right_verts = [bm.verts.new((+hw * MM, y * MM, z * MM)) for (y, z) in profile_yz]

    n = len(profile_yz)
    bm.faces.new(list(reversed(left_verts)))
    bm.faces.new(right_verts)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((left_verts[i], left_verts[ni], right_verts[ni], right_verts[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Round 4 main vertical edges
    vert_edges = [
        e for e in bm.edges
        if abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-6
        and abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6
    ]
    bmesh.ops.bevel(
        bm, geom=vert_edges, offset=corner_r * MM,
        segments=6, affect="EDGES", clamp_overlap=True,
    )

    # Crisp CNC 45-degree industrial chamfer on upper perimeter edges
    bm.edges.ensure_lookup_table()
    chamfer_edges = [
        e for e in bm.edges
        if len(e.link_faces) == 2
        and e.calc_face_angle(0.0) > math.radians(22.0)
        and 0.5 * (e.verts[0].co.z + e.verts[1].co.z) > (z_base + 0.5) * MM
    ]
    bmesh.ops.bevel(
        bm, geom=chamfer_edges, offset=chamfer * MM,
        segments=2, affect="EDGES", clamp_overlap=True,
    )

    # Subtle bottom lip bevel over the diffuser channel
    bm.edges.ensure_lookup_table()
    bot_edges = [
        e for e in bm.edges
        if len(e.link_faces) == 2
        and e.calc_face_angle(0.0) > math.radians(40.0)
        and 0.5 * (e.verts[0].co.z + e.verts[1].co.z) <= (z_base + 0.5) * MM
    ]
    if bot_edges:
        bmesh.ops.bevel(
            bm, geom=bot_edges, offset=0.35 * MM,
            segments=1, affect="EDGES", clamp_overlap=True,
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    if mat:
        obj.data.materials.append(mat)
    return link_obj(obj, parent), y_slope_start, y_knee


def build_owo_terminal(mats):
    root = bpy.data.objects.new("OwO_Terminal_Root", None)
    link_obj(root)

    W = 78.0
    D = 86.0
    CY = D * 0.5  # 43.0 mm
    SLOPE_DEG = 35.0
    SLOPE_RAD = math.radians(SLOPE_DEG)

    # 1. Recessed matte-black silicone foot pad (Z = 0.0 to 1.0 mm)
    make_chamfered_slab(
        "Term_SiliconeFoot", width=W - 8.0, depth=D - 8.0,
        z0=0.0, z1=1.1, radius=2.5, chamfer_bot=0.25,
        center_y=CY, mat=mats["silicone"], parent=root,
    )

    # 2. Heavy 4.5 mm chamfered satin-brass Weighted Base (Z = 1.0 to 5.5 mm)
    make_chamfered_slab(
        "Term_BrassBase", width=W, depth=D,
        z0=1.0, z1=5.5, radius=2.8, chamfer_bot=1.0, chamfer_top=0.55,
        center_y=CY, mat=mats["brass"], parent=root,
    )

    # 3. Sharp 2.5 mm smoky polycarbonate Diffuser Rim (Z = 5.5 to 8.0 mm)
    make_chamfered_slab(
        "Term_DiffuserRim", width=W - 1.2, depth=D - 1.2,
        z0=5.45, z1=8.05, radius=2.5, chamfer_bot=0.2, chamfer_top=0.2,
        center_y=CY, mat=mats["diffuser"], parent=root,
    )
    make_chamfered_slab(
        "Term_RGB_Core", width=W - 3.6, depth=D - 3.6,
        z0=5.85, z1=7.65, radius=2.0,
        center_y=CY, mat=mats["led_core"], parent=root,
    )

    # 4. Main CNC 6061 Aluminum Cyberdeck Wedge Shell
    shell, y_slope_start, y_knee = build_cyberdeck_wedge_shell(
        "Term_AluminumShell",
        width=W, depth=D, z_base=8.0, z_front=20.0, z_rear=58.0,
        slope_deg=SLOPE_DEG, corner_r=2.8, chamfer=1.15,
        mat=mats["al_black"], parent=root,
    )

    # 5. Precision-milled horizontal tactical ribs/grooves on left & right flanks
    rib_z_levels = [14.5, 19.2, 23.9, 28.6, 33.3, 38.0, 42.7, 47.4]
    rib_h = 2.0
    rib_depth = 1.6
    y_back_lim = D - 5.8
    for idx, rz in enumerate(rib_z_levels):
        z_top_req = rz + 6.2
        if z_top_req <= 20.0:
            y_front_lim = 6.2
        else:
            y_front_lim = y_slope_start + (z_top_req - 20.0) / math.tan(SLOPE_RAD) + 4.0
        rib_len = y_back_lim - y_front_lim
        if rib_len < 12.0:
            continue
        rib_cy = 0.5 * (y_front_lim + y_back_lim)
        for side_sign, side_tag in ((-1.0, "L"), (+1.0, "R")):
            cutter = make_stadium_prism(
                f"RibCut_{side_tag}_{idx}",
                width=rib_len, height=rib_h, depth=rib_depth * 2.0,
                axis="X",
                loc_xyz=(side_sign * (W * 0.5), rib_cy, rz),
                bevel=0.18,
            )
            apply_boolean_diff(shell, cutter)

    # 6. Front 20 mm Dock Wall: 1.0 mm CNC alignment step + 4-pin gold pogo + 2x Ø6 mm N52 magnets
    dock_pocket_cut = make_box(
        "Dock_AlignStepCut",
        size_xyz=(73.4, 2.0, 10.6),
        loc_xyz=(0.0, 0.0, 13.6),
        bevel=0.25, bevel_segs=1,
    )
    apply_boolean_diff(shell, dock_pocket_cut)

    pogo_z = 14.8
    make_box(
        "Dock_PogoCarrier",
        size_xyz=(14.4, 1.4, 4.4),
        loc_xyz=(0.0, 1.15, pogo_z),
        bevel=0.2, mat=mats["insulator"], parent=root,
    )
    for i, px in enumerate((-3.81, -1.27, +1.27, +3.81)):
        make_cylinder(
            f"Dock_PogoBarrel_{i}", diameter=1.35, length=1.6, axis="Y",
            loc_xyz=(px, 0.45, pogo_z), bevel=0.1,
            mat=mats["gold"], parent=root,
        )
        make_cylinder(
            f"Dock_PogoTip_{i}", diameter=0.86, length=1.45, axis="Y",
            loc_xyz=(px, -0.40, pogo_z), bevel=0.28,
            mat=mats["gold"], parent=root,
        )

    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        mx = side_sign * 22.0
        mag_cut = make_cylinder(
            f"Dock_MagCut_{tag}", diameter=6.35, length=3.0, axis="Y",
            loc_xyz=(mx, 1.6, pogo_z),
        )
        apply_boolean_diff(shell, mag_cut)
        make_cylinder(
            f"Dock_Magnet_{tag}", diameter=6.0, length=2.4, axis="Y",
            loc_xyz=(mx, 2.05, pogo_z), bevel=0.2,
            mat=mats["nickel"], parent=root,
        )

    # 7. Rear 58 mm Vertical Wall: 2x recessed USB-C ports + DEEP CNC slotted acoustic grille
    add_usbc_port_assembly(
        "Term_USBC_Host", x_mm=-14.0, y_face_mm=D, z_mm=12.6,
        facing_sign=+1.0, body_to_cut=shell, mats=mats, parent=root,
    )
    add_usbc_port_assembly(
        "Term_USBC_Hub1", x_mm=+14.0, y_face_mm=D, z_mm=12.6,
        facing_sign=+1.0, body_to_cut=shell, mats=mats, parent=root,
    )

    # Deep acoustic cavity cut 7.0 mm into rear wall so slots reveal real depth & acoustic mesh!
    bay_cut = make_box(
        "Rear_AcousticBayCut",
        size_xyz=(58.0, 8.0, 29.0),
        loc_xyz=(0.0, D - 2.6, 36.2),
        bevel=0.45, bevel_segs=1,
    )
    apply_boolean_diff(shell, bay_cut)

    # CNC slotted acoustic grille plate recessed 0.8 mm from rear wall (Y = 83.6..85.2)
    grille_plate = make_box(
        "Rear_AcousticGrillePlate",
        size_xyz=(57.4, 1.6, 28.4),
        loc_xyz=(0.0, D - 1.6, 36.2),
        bevel=0.12, mat=mats["al_black"], parent=root,
    )
    slot_rows = 8
    z_start = 24.4
    z_step = 3.35
    for r in range(slot_rows):
        sz = z_start + r * z_step
        for col_x in (-13.6, +13.6):
            slot_cut = make_stadium_prism(
                f"SlotCut_{r}_{col_x}",
                width=23.4, height=1.95, depth=4.0, axis="Y",
                loc_xyz=(col_x, D - 1.6, sz),
            )
            apply_boolean_diff(grille_plate, slot_cut)
    finalize_cad_shading(grille_plate, 28.0)

    # Dark acoustic woven scrim directly behind the slots + subtle DMA45-4 / DMA58-PR behind scrim
    make_box(
        "Rear_AcousticMesh",
        size_xyz=(56.4, 0.5, 27.8),
        loc_xyz=(0.0, D - 3.6, 36.2),
        mat=mats["acoustic_mesh"], parent=root,
    )
    make_cylinder(
        "Rear_SpeakerCone", diameter=24.0, length=1.2, axis="Y",
        loc_xyz=(-13.5, D - 4.6, 36.2), mat=mats["speaker_cone"], parent=root,
    )
    make_stadium_prism(
        "Rear_PassiveRadiator", width=24.0, height=18.0, depth=1.2, axis="Y",
        loc_xyz=(+13.5, D - 4.6, 36.2), mat=mats["speaker_cone"], parent=root,
    )

    # 8. Flush 2.41" 4:3 Landscape AMOLED Display on exact 35.0 deg sloped deck
    s_center = 35.8
    disp_y = y_slope_start + s_center * math.cos(SLOPE_RAD)
    disp_z = 20.0 + s_center * math.sin(SLOPE_RAD)
    n_vec = Vector((0.0, -math.sin(SLOPE_RAD), math.cos(SLOPE_RAD)))
    disp_rot = Euler((SLOPE_RAD, 0.0, 0.0), "XYZ")

    glass_w, glass_h = 51.56, 38.72
    active_w, active_h = 48.96, 36.72

    pocket_center = Vector((0.0, disp_y, disp_z)) - n_vec * 0.12
    glass_pocket_cut = make_box(
        "AMOLED_PocketCut",
        size_xyz=(glass_w + 0.65, glass_h + 0.65, 1.6),
        loc_xyz=(pocket_center.x, pocket_center.y, pocket_center.z),
        rot_euler=disp_rot,
        bevel=0.16, bevel_segs=1,
    )
    apply_boolean_diff(shell, glass_pocket_cut)

    # Finalize crisp flat/chamfer CAD shading on main aluminum shell AFTER all Booleans!
    finalize_cad_shading(shell, 26.0)

    # Flush glossy dark cover glass
    glass_pos = Vector((0.0, disp_y, disp_z)) - n_vec * 0.25
    make_box(
        "AMOLED_CoverGlass",
        size_xyz=(glass_w, glass_h, 0.60),
        loc_xyz=(glass_pos.x, glass_pos.y, glass_pos.z),
        rot_euler=disp_rot,
        bevel=0.10, bevel_segs=2,
        mat=mats["glass"], parent=root,
    )

    # Emissive 48.96 x 36.72 mm active AMOLED quad
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw_a = active_w * 0.5 * MM
    hh_a = active_h * 0.5 * MM
    v0 = bm.verts.new((-hw_a, -hh_a, 0.0))
    v1 = bm.verts.new((+hw_a, -hh_a, 0.0))
    v2 = bm.verts.new((+hw_a, +hh_a, 0.0))
    v3 = bm.verts.new((-hw_a, +hh_a, 0.0))
    face = bm.faces.new((v0, v1, v2, v3))
    for loop, uv in zip(face.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new("AMOLED_ActiveScreen")
    bm.to_mesh(mesh)
    bm.free()
    screen_obj = bpy.data.objects.new("AMOLED_ActiveScreen", mesh)
    screen_pos = Vector((0.0, disp_y, disp_z)) + n_vec * 0.09
    screen_obj.location = (screen_pos.x * MM, screen_pos.y * MM, screen_pos.z * MM)
    screen_obj.rotation_euler = disp_rot
    screen_obj.data.materials.append(mats["amoled"])
    link_obj(screen_obj, root)

    return root


# ---------------------------------------------------------------------------
# 6. Build Shared OwO Pad (75.0 x 56.6 x 20.0 mm — Exact Standard!)
# ---------------------------------------------------------------------------

def make_xda_keycap(name, loc_xyz, mat, parent):
    """True sculpted XDA PBT keycap: 18.1 x 18.1 x 8.6 mm with smooth concave dish."""
    bm = bmesh.new()
    base_w = 18.1
    top_w = 14.4
    h = 8.6

    levels = [
        (0.0, base_w, 1.5),
        (1.4, 17.8, 1.6),
        (4.8, 16.5, 1.9),
        (7.5, 15.1, 2.2),
        (h, top_w, 2.4),
    ]
    rings = []
    for lz, lw, lr in levels:
        pts = add_rounded_rect_loop(lw, lw, lr, segments=6)
        ring = [bm.verts.new((x * MM, y * MM, lz * MM)) for (x, y) in pts]
        rings.append(ring)

    n = len(rings[0])
    for r_i in range(len(rings) - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))

    dish_steps = [
        (0.86, -0.18),
        (0.65, -0.45),
        (0.40, -0.65),
        (0.18, -0.74),
    ]
    prev_ring = rings[-1]
    for scale_f, z_dip in dish_steps:
        pts = add_rounded_rect_loop(top_w * scale_f, top_w * scale_f, 2.4 * scale_f, segments=6)
        cur_ring = [bm.verts.new((x * MM, y * MM, (h + z_dip) * MM)) for (x, y) in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], cur_ring[ni], cur_ring[i]))
        prev_ring = cur_ring

    center_v = bm.verts.new((0.0, 0.0, (h - 0.78) * MM))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], center_v))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
    obj.data.materials.append(mat)
    finalize_cad_shading(obj, 52.0)
    return link_obj(obj, parent)


def build_owo_pad(mats):
    rig = bpy.data.objects.new("OwO_Pad_Rig", None)
    link_obj(rig)

    W = 75.0
    D = 56.6
    CY = -D * 0.5  # -28.3 mm (rear mating face at Y = 0.0)

    # 1. Recessed 1.0 mm silicone foot pad
    make_chamfered_slab(
        "Pad_SiliconeFoot", width=W - 7.0, depth=D - 7.0,
        z0=0.0, z1=1.1, radius=2.5, chamfer_bot=0.25,
        center_y=CY, mat=mats["silicone"], parent=rig,
    )

    # 2. 3.5 mm chamfered satin-brass Weighted Base plinth
    make_chamfered_slab(
        "Pad_BrassBase", width=W, depth=D,
        z0=1.0, z1=4.5, radius=2.8, chamfer_bot=0.85, chamfer_top=0.45,
        center_y=CY, mat=mats["brass"], parent=rig,
    )

    # 3. 2.2 mm smoky polycarbonate Diffuser Rim
    make_chamfered_slab(
        "Pad_DiffuserRim", width=W - 1.1, depth=D - 1.1,
        z0=4.45, z1=6.75, radius=2.5, chamfer_bot=0.18, chamfer_top=0.18,
        center_y=CY, mat=mats["diffuser"], parent=rig,
    )
    make_chamfered_slab(
        "Pad_RGB_Core", width=W - 3.6, depth=D - 3.6,
        z0=4.80, z1=6.40, radius=2.0,
        center_y=CY, mat=mats["led_core"], parent=rig,
    )

    # 4. Matte-black anodized 6061 aluminum upper shell (Z = 6.7 to 20.0 mm)
    pad_shell = make_chamfered_slab(
        "Pad_AluminumShell", width=W, depth=D,
        z0=6.7, z1=20.0, radius=2.8, chamfer_bot=0.35, chamfer_top=0.95,
        center_y=CY, mat=mats["al_black"], parent=rig,
    )

    # Recessed 3-key switch well
    well_cut = make_box(
        "Pad_KeyWellCut",
        size_xyz=(58.8, 20.6, 3.0),
        loc_xyz=(0.0, CY, 20.1),
        bevel=0.45, bevel_segs=2,
    )
    apply_boolean_diff(pad_shell, well_cut)

    make_box(
        "Pad_SwitchPlate",
        size_xyz=(58.2, 20.0, 0.8),
        loc_xyz=(0.0, CY, 18.3),
        mat=mats["al_recess"], parent=rig,
    )
    key_base_z = 28.2 - 8.6  # 19.6 mm -> top height exactly 28.2 mm above desk
    for i, kx in enumerate((-19.05, 0.0, +19.05)):
        make_box(
            f"Pad_KeyRGB_{i}",
            size_xyz=(15.4, 15.4, 1.0),
            loc_xyz=(kx, CY, 19.05),
            bevel=0.2, mat=mats["key_rgb"], parent=rig,
        )
        make_xda_keycap(
            f"Pad_Keycap_{i}",
            loc_xyz=(kx, CY, key_base_z),
            mat=mats["pbt"], parent=rig,
        )

    # 5. Rear mating face of OwO Pad (Y = 0.0 local)
    pogo_z = 14.8
    target_cut = make_box(
        "Pad_TargetStripCut",
        size_xyz=(13.6, 1.4, 3.8),
        loc_xyz=(0.0, -0.3, pogo_z),
    )
    apply_boolean_diff(pad_shell, target_cut)
    make_box(
        "Pad_TargetStrip",
        size_xyz=(13.4, 1.2, 3.6),
        loc_xyz=(0.0, -0.62, pogo_z),
        mat=mats["insulator"], parent=rig,
    )
    for i, px in enumerate((-3.81, -1.27, +1.27, +3.81)):
        make_cylinder(
            f"Pad_TargetPad_{i}", diameter=1.7, length=0.6, axis="Y",
            loc_xyz=(px, -0.22, pogo_z), bevel=0.06,
            mat=mats["gold"], parent=rig,
        )

    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        mx = side_sign * 22.0
        mag_cut = make_cylinder(
            f"Pad_MagCut_{tag}", diameter=6.35, length=2.6, axis="Y",
            loc_xyz=(mx, -0.9, pogo_z),
        )
        apply_boolean_diff(pad_shell, mag_cut)
        make_cylinder(
            f"Pad_Magnet_{tag}", diameter=6.0, length=2.2, axis="Y",
            loc_xyz=(mx, -1.15, pogo_z), bevel=0.18,
            mat=mats["nickel"], parent=rig,
        )

    # Standalone rear USB-C port at X = -24.0 mm, Z = 9.2 mm
    add_usbc_port_assembly(
        "Pad_USBC_Standalone", x_mm=-24.0, y_face_mm=0.0, z_mm=9.2,
        facing_sign=+1.0, body_to_cut=pad_shell, mats=mats, parent=rig,
    )

    # Finalize crisp flat/chamfer CAD shading on Pad aluminum shell AFTER all Booleans!
    finalize_cad_shading(pad_shell, 26.0)

    return rig


# ---------------------------------------------------------------------------
# 7. Matte Dark Graphite Desk & Calibrated 3-Point Softbox Studio Lighting
# ---------------------------------------------------------------------------

def build_studio_desk(mats):
    """Clean matte dark graphite desk plane (#121418) with smooth far studio cyclorama."""
    bm = bmesh.new()
    w = 2.0
    y_front = -1.0
    y_back = 0.85
    v0 = bm.verts.new((-w, y_front, 0.0))
    v1 = bm.verts.new((+w, y_front, 0.0))
    v2 = bm.verts.new((+w, y_back, 0.0))
    v3 = bm.verts.new((-w, y_back, 0.0))
    bm.faces.new((v0, v1, v2, v3))

    prev_l, prev_r = v3, v2
    r_curve = 0.55
    for i in range(1, 13):
        a = (math.pi * 0.5) * (i / 12.0)
        cy = y_back + r_curve * math.sin(a)
        cz = r_curve * (1.0 - math.cos(a))
        vl = bm.verts.new((-w, cy, cz))
        vr = bm.verts.new((+w, cy, cz))
        bm.faces.new((prev_l, prev_r, vr, vl))
        prev_l, prev_r = vl, vr
    vl_top = bm.verts.new((-w, y_back + r_curve, 1.6))
    vr_top = bm.verts.new((+w, y_back + r_curve, 1.6))
    bm.faces.new((prev_l, prev_r, vr_top, vl_top))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("StudioDesk")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("StudioDesk", mesh)
    obj.data.materials.append(mats["desk"])
    finalize_cad_shading(obj, 65.0)
    return link_obj(obj)


def add_area_light(name, loc_m, target_m, energy, size_x, size_y, color):
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.energy = energy
    ldata.size = size_x
    ldata.size_y = size_y
    ldata.color = color
    try:
        ldata.spread = math.radians(88.0)
    except Exception:
        pass
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = loc_m
    direction = Vector(target_m) - Vector(loc_m)
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return link_obj(lobj)


def setup_studio_lights():
    # Calibrated moody stealth-product studio lights (properly scaled for 0.6 m distance!)
    # 1. Warm Key Softbox (front-left-top) — models brass plinth, keycaps & front chamfers
    key = add_area_light(
        "Light_Key_Warm",
        loc_m=(-0.52, -0.50, 0.46),
        target_m=(0.0, 0.01, 0.024),
        energy=4.2, size_x=0.42, size_y=0.30,
        color=(1.0, 0.92, 0.82),
    )
    # 2. Cool Rim Edge Softbox (back-right, lower grazing angle so top flat deck stays matte black!)
    rim_r = add_area_light(
        "Light_Rim_Cool_R",
        loc_m=(0.56, 0.42, 0.22),
        target_m=(0.0, 0.02, 0.028),
        energy=5.2, size_x=0.34, size_y=0.14,
        color=(0.76, 0.89, 1.0),
    )
    # 3. Cool Left Flank Grazing Strip — catches every precision-milled side CNC rib!
    rim_l = add_area_light(
        "Light_Rim_Cool_L",
        loc_m=(-0.48, 0.24, 0.26),
        target_m=(-0.039, 0.045, 0.030),
        energy=4.6, size_x=0.30, size_y=0.09,
        color=(0.82, 0.93, 1.0),
    )
    # 4. Subtle Overhead Strip — gently separates dark anodized aluminum from #121418 desk
    fill = add_area_light(
        "Light_Fill_Soft",
        loc_m=(0.18, -0.45, 0.36),
        target_m=(0.0, 0.0, 0.020),
        energy=1.5, size_x=0.45, size_y=0.25,
        color=(0.92, 0.95, 1.0),
    )
    return {"key": key, "rim_r": rim_r, "rim_l": rim_l, "fill": fill}


def create_camera(scene, name="MainCam"):
    cdata = bpy.data.cameras.new(name)
    cdata.clip_start = 0.005
    cdata.clip_end = 25.0
    cobj = bpy.data.objects.new(name, cdata)
    link_obj(cobj)
    scene.camera = cobj
    return cobj


def aim_camera(cam, loc_mm, target_mm, lens_mm=60.0, fstop=11.0, use_dof=True):
    cam.location = (loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM)
    target = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens_mm
    cam.data.dof.use_dof = use_dof
    cam.data.dof.focus_distance = direction.length
    cam.data.dof.aperture_fstop = fstop


# ---------------------------------------------------------------------------
# 8. Render All 4 Locked Studio Views
# ---------------------------------------------------------------------------

def render_view(scene, filename):
    out_path = os.path.join(OUT_DIR, filename)
    scene.render.filepath = out_path
    print(f"[Render] -> {out_path}")
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)

    tex_path = os.path.join(TMP_DIR, "amoled_screen_600x450.png")
    generate_amoled_texture(tex_path)
    print(f"[Texture] Generated {tex_path}")

    scene = reset_scene()
    setup_cycles_metal(scene, samples=64, width=1280, height=720)
    mats = create_materials(tex_path)

    build_studio_desk(mats)
    build_owo_terminal(mats)
    pad_rig = build_owo_pad(mats)
    lights = setup_studio_lights()
    cam = create_camera(scene)

    # ------------------------------------------------------------------
    # View 1: 01-hero-docked.png — Full docked Cyberdeck Wedge studio hero
    # ------------------------------------------------------------------
    pad_rig.location = (0.0, 0.0, 0.0)
    pad_rig.rotation_euler = (0.0, 0.0, 0.0)
    aim_camera(
        cam,
        loc_mm=(-202.0, -238.0, 148.0),
        target_mm=(0.0, 12.0, 24.0),
        lens_mm=58.0,
        fstop=11.0,
        use_dof=True,
    )
    render_view(scene, "01-hero-docked.png")

    # ------------------------------------------------------------------
    # View 2: 02-detached-pogo.png — Pad slid 35 mm forward & rotated 12°
    # Crisp full-depth view exposing pogo pins, magnets, target pads & USB-C
    # ------------------------------------------------------------------
    pad_rig.location = (0.0, -35.0 * MM, 0.0)
    pad_rig.rotation_euler = (0.0, 0.0, math.radians(12.0))

    dock_fill = add_area_light(
        "Light_DockGap",
        loc_m=(-0.28, -0.02, 0.14),
        target_m=(0.0, -0.015, 0.014),
        energy=1.6, size_x=0.16, size_y=0.08,
        color=(1.0, 0.96, 0.90),
    )
    aim_camera(
        cam,
        loc_mm=(-258.0, -28.0, 142.0),
        target_mm=(-2.0, -8.0, 20.0),
        lens_mm=54.0,
        fstop=16.0,
        use_dof=True,
    )
    render_view(scene, "02-detached-pogo.png")
    bpy.data.objects.remove(dock_fill, do_unlink=True)

    # ------------------------------------------------------------------
    # View 3: 03-rear-io-acoustics.png — Rear 58 mm wall: 2x USB-C & grille
    # ------------------------------------------------------------------
    pad_rig.location = (0.0, 0.0, 0.0)
    pad_rig.rotation_euler = (0.0, 0.0, 0.0)

    # Temporarily dim overhead front-left key during rear shot so top roof doesn't glare
    orig_key_e = lights["key"].data.energy
    lights["key"].data.energy = 1.6
    rear_key = add_area_light(
        "Light_Rear_Key",
        loc_m=(-0.44, 0.60, 0.26),
        target_m=(0.0, 0.086, 0.028),
        energy=4.6, size_x=0.36, size_y=0.18,
        color=(1.0, 0.94, 0.86),
    )
    rear_rim = add_area_light(
        "Light_Rear_Rim",
        loc_m=(0.46, 0.42, 0.14),
        target_m=(0.03, 0.06, 0.025),
        energy=2.4, size_x=0.26, size_y=0.10,
        color=(0.80, 0.92, 1.0),
    )
    aim_camera(
        cam,
        loc_mm=(168.0, 276.0, 118.0),
        target_mm=(-4.0, 46.0, 26.0),
        lens_mm=58.0,
        fstop=14.0,
        use_dof=True,
    )
    render_view(scene, "03-rear-io-acoustics.png")
    bpy.data.objects.remove(rear_key, do_unlink=True)
    bpy.data.objects.remove(rear_rim, do_unlink=True)
    lights["key"].data.energy = orig_key_e

    # ------------------------------------------------------------------
    # View 4: 04-side-profile.png — 135 mm telephoto showing 35° continuous ramp
    # ------------------------------------------------------------------
    pad_rig.location = (0.0, 0.0, 0.0)
    pad_rig.rotation_euler = (0.0, 0.0, 0.0)

    lights["rim_l"].data.energy = 6.2
    aim_camera(
        cam,
        loc_mm=(-820.0, 14.7, 36.0),
        target_mm=(0.0, 14.7, 27.5),
        lens_mm=135.0,
        fstop=16.0,
        use_dof=False,
    )
    render_view(scene, "04-side-profile.png")

    blend_path = os.path.join(TMP_DIR, "cyberdeck_wedge.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[Done] Saved scene to {blend_path}")


if __name__ == "__main__":
    main()
