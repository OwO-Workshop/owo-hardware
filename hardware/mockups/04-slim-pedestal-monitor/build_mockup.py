"""
OwO Terminal + OwO Pad — Concept D: "Slim Flatscreen Studio Pedestal"
Blender 5.2.1 LTS Cycles METAL Photorealistic Studio Mockup Generator

Units: 1 mm = 0.001 m (Blender meters).
Coordinate system:
  +X = Right (viewer's right facing front of device)
  +Y = Rear (away from user)
  -Y = Front (toward user)
  +Z = Up (desk surface at Z = 0.0)
"""

import math
import os
import tempfile
from pathlib import Path
import struct
import zlib

import bmesh
import bpy
from mathutils import Matrix, Vector

MM = 0.001

REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
RENDER_DIR = os.path.join(REPO_ROOT, "docs/mockups/04-slim-pedestal-monitor")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-04")
AMOLED_TEX_PATH = os.path.join(TMP_DIR, "amoled_owo_studio_600x450.png")

os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


# =============================================================================
# 1. Procedural 600x450 Emissive AMOLED Texture ("^ ◡ ^" + "OwO STUDIO • READY")
# =============================================================================

FONT_5X7 = {
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "w": ["00000", "00000", "10001", "10101", "10101", "10101", "01010"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "•": ["00000", "00000", "00100", "01110", "00100", "00000", "00000"],
}


def write_png_rgb(path, width, height, buf):
    def chunk(tag, data):
        return (
            struct.pack("!I", len(data))
            + tag
            + data
            + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        start = y * stride
        raw.extend(buf[start : start + stride])

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(png)


def generate_amoled_texture(path):
    """
    Generate crisp 600x450 pure-#000000 AMOLED OwO Studio Companion face:
      - Glowing cyan/white happy companion eyes & smile: ^ ◡ ^
      - Sleek minimalist studio audio waveform
      - Crisp status line: "OwO STUDIO • READY"
    """
    W, H = 600, 450
    buf = bytearray(W * H * 3)  # Pure #000000 true OLED black

    def add_px(x, y, r, g, b, alpha=1.0):
        ix, iy = int(x), int(y)
        if 0 <= ix < W and 0 <= iy < H:
            idx = (iy * W + ix) * 3
            buf[idx] = min(255, int(buf[idx] + r * alpha))
            buf[idx + 1] = min(255, int(buf[idx + 1] + g * alpha))
            buf[idx + 2] = min(255, int(buf[idx + 2] + b * alpha))

    def set_px(x, y, r, g, b):
        ix, iy = int(x), int(y)
        if 0 <= ix < W and 0 <= iy < H:
            idx = (iy * W + ix) * 3
            buf[idx] = min(255, int(r))
            buf[idx + 1] = min(255, int(g))
            buf[idx + 2] = min(255, int(b))

    def draw_soft_disc(cx, cy, radius, core_rgb, halo_rgb, halo_scale=2.4):
        r_max = int(math.ceil(radius * halo_scale))
        x0 = max(0, int(cx) - r_max)
        x1 = min(W - 1, int(cx) + r_max)
        y0 = max(0, int(cy) - r_max)
        y1 = min(H - 1, int(cy) + r_max)
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                d = math.hypot(x - cx, dy)
                if d <= radius:
                    # Bright cyan-white center transitioning smoothly to saturated cyan
                    t = d / max(radius, 1e-5)
                    r = core_rgb[0] * (1.0 - 0.35 * t) + halo_rgb[0] * (0.35 * t)
                    g = core_rgb[1] * (1.0 - 0.15 * t) + halo_rgb[1] * (0.15 * t)
                    b = core_rgb[2]
                    idx = (y * W + x) * 3
                    buf[idx] = max(buf[idx], min(255, int(r)))
                    buf[idx + 1] = max(buf[idx + 1], min(255, int(g)))
                    buf[idx + 2] = max(buf[idx + 2], min(255, int(b)))
                elif d <= radius * halo_scale:
                    t = (d - radius) / (radius * (halo_scale - 1.0))
                    falloff = ((1.0 - t) ** 2.4) * 0.36
                    add_px(x, y, halo_rgb[0], halo_rgb[1], halo_rgb[2], falloff)

    def draw_block(bx, by, scale, r, g, b):
        for dy in range(scale):
            for dx in range(scale):
                set_px(bx + dx, by + dy, r, g, b)

    # 1. Ultra-refined studio hairline corner ticks (minimalist Pro Display aesthetic)
    margin = 28
    tlen = 22
    thick = 2
    tr, tg, tb = 42, 118, 245
    for i in range(tlen):
        for t in range(thick):
            set_px(margin + i, margin + t, tr, tg, tb)
            set_px(margin + t, margin + i, tr, tg, tb)
            set_px(W - 1 - margin - i, margin + t, tr, tg, tb)
            set_px(W - 1 - margin - t, margin + i, tr, tg, tb)
            set_px(margin + i, H - 1 - margin - t, tr, tg, tb)
            set_px(margin + t, H - 1 - margin - i, tr, tg, tb)
            set_px(W - 1 - margin - i, H - 1 - margin - t, tr, tg, tb)
            set_px(W - 1 - margin - t, H - 1 - margin - i, tr, tg, tb)

    # Subtle top centered studio telemetry hairline
    for x in range(252, 348):
        if x % 8 < 5:
            set_px(x, 34, 34, 110, 235)
            set_px(x, 35, 34, 110, 235)

    # 2. Glowing Cyan/White OwO Companion Face: ^ ◡ ^
    cx = 300.0
    eye_dx = 104.0
    eye_base_y = 186.0
    eye_arch_w = 48.0
    eye_arch_h = 44.0

    # Smooth vector-grade glowing happy eyes (^  ^)
    for side in (-1, 1):
        ex = cx + side * eye_dx
        steps = 80
        for i in range(steps + 1):
            u = -1.0 + 2.0 * (i / steps)  # -1..+1
            px = ex + u * eye_arch_w
            # Rounded architectural chevron/arch: crisp peak with soft organic curve
            py = eye_base_y - eye_arch_h * (1.0 - (abs(u) ** 1.65))
            # Taper slightly at tips for refined studio typography feel
            rad = 8.2 - 1.6 * (u * u)
            draw_soft_disc(px, py, rad, (205, 250, 255), (28, 198, 255), halo_scale=2.3)

    # Subtle soft electric-indigo cheek blush pills beneath eyes
    for side in (-1, 1):
        bx = cx + side * 142.0
        by = 216.0
        for dx_off in (-8.0, 0.0, 8.0):
            draw_soft_disc(bx + dx_off, by, 4.0, (118, 102, 255), (72, 62, 240), halo_scale=2.2)

    # Glowing smiling mouth: ◡ (clean crisp U-arc in luminous cyan-white)
    mouth_y = 198.0
    mouth_rx = 34.0
    mouth_ry = 26.0
    for deg_i in range(14, 167, 2):
        rad = math.radians(deg_i)
        mx = cx + math.cos(rad) * mouth_rx
        my = mouth_y + math.sin(rad) * mouth_ry
        u = abs(deg_i - 90.0) / 76.0
        r_stroke = 7.4 - 1.4 * (u * u)
        draw_soft_disc(mx, my, r_stroke, (190, 248, 255), (24, 190, 255), halo_scale=2.3)

    # 3. Sleek Minimalist Audio Waveform (21 crisp vertical pill bars, cyan-white -> indigo)
    wave_y = 312
    heights = [
        6, 10, 16, 12, 22, 34, 24, 44, 54, 40, 60, 40, 54, 44, 24, 34, 22, 12, 16, 10, 6
    ]
    bar_w = 6
    bar_gap = 14
    total_w = (len(heights) - 1) * bar_gap + bar_w
    start_x = (W - total_w) // 2
    mid_idx = len(heights) // 2
    for idx, bh in enumerate(heights):
        bx = start_x + idx * bar_gap
        dist = abs(idx - mid_idx) / max(mid_idx, 1)
        r = int(140 * (1.0 - dist) + 88 * dist)
        g = int(244 * (1.0 - dist) + 108 * dist)
        b = 255
        half_h = bh // 2
        # Soft halo around each vertical pill
        for y in range(wave_y - half_h - 4, wave_y + half_h + 5):
            for x in range(bx - 3, bx + bar_w + 3):
                dx = max(0, bx - x, x - (bx + bar_w - 1))
                dy = max(0, (wave_y - half_h) - y, y - (wave_y + half_h))
                d = math.hypot(dx, dy)
                if d == 0:
                    set_px(x, y, r, g, b)
                elif d <= 4.5:
                    falloff = ((1.0 - d / 4.5) ** 2.0) * 0.25
                    add_px(x, y, r * 0.4, g * 0.75, 255, falloff)

    # 4. Crisp Status Line: "OwO STUDIO • READY"
    text = "OwO STUDIO • READY"
    scale = 4
    char_adv = 6 * scale
    text_w = len(text) * char_adv - scale
    tx0 = (W - text_w) // 2 + 8
    ty0 = 382

    # Crisp glowing cyan status dot left of text
    dot_cx, dot_cy = tx0 - 22, ty0 + 14
    draw_soft_disc(dot_cx, dot_cy, 5.0, (195, 252, 255), (26, 200, 255), halo_scale=2.4)

    for ci, ch in enumerate(text):
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        gx_base = tx0 + ci * char_adv
        if ci < 10:  # "OwO STUDIO"
            col = (145, 240, 255)
        elif ch == "•":
            col = (108, 118, 255)
        else:  # "READY"
            col = (68, 210, 255)
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    draw_block(
                        gx_base + col_i * scale,
                        ty0 + row_i * scale,
                        scale - 1,
                        col[0],
                        col[1],
                        col[2],
                    )

    write_png_rgb(path, W, H, buf)


# =============================================================================
# 2. Scene Reset & Material Library (Blender 5.2 Principled BSDF)
# =============================================================================

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_bsdf(bsdf, name, value):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def new_mat(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]


def make_materials():
    mats = {}

    # 1. Bead-blasted Matte-Black Anodized 6061 Aluminum (deep obsidian black, silky CNC chamfer sheen)
    m, nt, bsdf = new_mat("Anodized_Black_Alu")
    set_bsdf(bsdf, "Base Color", (0.017, 0.019, 0.023, 1.0))
    set_bsdf(bsdf, "Metallic", 0.86)
    set_bsdf(bsdf, "Roughness", 0.37)
    set_bsdf(bsdf, "Specular IOR Level", 0.45)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 950.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.032
    bump.inputs["Distance"].default_value = 0.0002
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu_black"] = m

    # 2. Slightly Contrasted Satin-Black Anodized Cover Plate (spine rear FPC channel cover)
    m, nt, bsdf = new_mat("Anodized_Black_Cover")
    set_bsdf(bsdf, "Base Color", (0.022, 0.025, 0.030, 1.0))
    set_bsdf(bsdf, "Metallic", 0.88)
    set_bsdf(bsdf, "Roughness", 0.33)
    set_bsdf(bsdf, "Specular IOR Level", 0.48)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1100.0
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.00018
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu_cover"] = m

    # 3. Dark Recessed Anodized Aluminum (switch deck, seams, port interiors)
    m, nt, bsdf = new_mat("Anodized_Dark_Cavity")
    set_bsdf(bsdf, "Base Color", (0.005, 0.006, 0.008, 1.0))
    set_bsdf(bsdf, "Metallic", 0.62)
    set_bsdf(bsdf, "Roughness", 0.54)
    set_bsdf(bsdf, "Specular IOR Level", 0.30)
    mats["alu_cavity"] = m

    # 4. Satin Chamfered Brass Weighted Base (warm brushed architectural CNC brass)
    m, nt, bsdf = new_mat("Satin_Brass")
    set_bsdf(bsdf, "Base Color", (0.76, 0.57, 0.24, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.24)
    set_bsdf(bsdf, "Specular IOR Level", 0.6)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 20.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 280.0
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.024
    bump.inputs["Distance"].default_value = 0.00015
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["brass"] = m

    # 5. Smoky Polycarbonate Diffuser Rim (vivid cyan-to-indigo addressable RGB glow)
    m, nt, bsdf = new_mat("Diffuser_Rim_RGB")
    set_bsdf(bsdf, "Base Color", (0.02, 0.06, 0.12, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.26)
    set_bsdf(bsdf, "Specular IOR Level", 0.55)
    set_bsdf(bsdf, "Coat Weight", 0.45)
    set_bsdf(bsdf, "Transmission Weight", 0.30)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = -0.042
    map_r.inputs["From Max"].default_value = 0.042
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.008, 0.50, 1.0, 1.0)  # Deep Cyan
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.16, 0.13, 1.0, 1.0)   # Rich Indigo
    nt.links.new(tex_coord.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    set_bsdf(bsdf, "Emission Strength", 2.9)
    mats["diffuser_rgb"] = m

    # 6. Subtle Per-Key RGB Glow (cyan-indigo glow halo beneath XDA keycaps)
    m, nt, bsdf = new_mat("PerKey_RGB_Glow")
    set_bsdf(bsdf, "Base Color", (0.01, 0.08, 0.16, 1.0))
    set_bsdf(bsdf, "Roughness", 0.35)
    set_bsdf(bsdf, "Emission Color", (0.02, 0.52, 1.0, 1.0))
    set_bsdf(bsdf, "Emission Strength", 5.2)
    mats["perkey_rgb"] = m

    # 7. Matte-Black XDA PBT Keycaps
    m, nt, bsdf = new_mat("PBT_Keycap_Matte")
    set_bsdf(bsdf, "Base Color", (0.014, 0.015, 0.018, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.58)
    set_bsdf(bsdf, "Specular IOR Level", 0.30)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 720.0
    noise.inputs["Detail"].default_value = 8.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.042
    bump.inputs["Distance"].default_value = 0.00022
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["pbt_keycap"] = m

    # 8. Matte-Black Silicone Desk Foot Pad
    m, nt, bsdf = new_mat("Silicone_Foot")
    set_bsdf(bsdf, "Base Color", (0.008, 0.009, 0.010, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.88)
    set_bsdf(bsdf, "Specular IOR Level", 0.20)
    mats["silicone"] = m

    # 9. Gold Mill-Max Pogo Pins & Flush Target Pads
    m, nt, bsdf = new_mat("Gold_MillMax")
    set_bsdf(bsdf, "Base Color", (0.96, 0.74, 0.20, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.14)
    set_bsdf(bsdf, "Specular IOR Level", 0.7)
    mats["gold"] = m

    # 10. Nickel-Plated N52 Neodymium Magnets
    m, nt, bsdf = new_mat("Nickel_N52")
    set_bsdf(bsdf, "Base Color", (0.76, 0.79, 0.83, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.16)
    set_bsdf(bsdf, "Specular IOR Level", 0.65)
    mats["nickel"] = m

    # 11. Brushed Stainless USB-C Shell
    m, nt, bsdf = new_mat("Stainless_USBC")
    set_bsdf(bsdf, "Base Color", (0.58, 0.61, 0.65, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.26)
    set_bsdf(bsdf, "Specular IOR Level", 0.6)
    mats["stainless"] = m

    # 12. Matte Black LCP Insulator Housing
    m, nt, bsdf = new_mat("Black_LCP")
    set_bsdf(bsdf, "Base Color", (0.012, 0.013, 0.016, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.45)
    set_bsdf(bsdf, "Specular IOR Level", 0.35)
    mats["lcp_black"] = m

    # 13. Edge-to-Edge Flush Glossy Dark Optical Cover Glass (Pro Display XDR style AR glass)
    m, nt, bsdf = new_mat("Optical_Cover_Glass")
    set_bsdf(bsdf, "Base Color", (0.0015, 0.002, 0.0028, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.03)
    set_bsdf(bsdf, "Specular IOR Level", 0.24)
    set_bsdf(bsdf, "Coat Weight", 0.38)
    set_bsdf(bsdf, "Coat Roughness", 0.02)
    mats["cover_glass"] = m

    # 14. Emissive 2.41" 600x450 AMOLED Display Active Surface (AR-coated, Emission Strength = 3.2)
    m, nt, bsdf = new_mat("AMOLED_Emissive")
    set_bsdf(bsdf, "Base Color", (0.0, 0.0, 0.0, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.035)
    set_bsdf(bsdf, "Specular IOR Level", 0.16)
    set_bsdf(bsdf, "Coat Weight", 0.22)
    set_bsdf(bsdf, "Coat Roughness", 0.025)
    set_bsdf(bsdf, "Emission Strength", 3.2)

    img = bpy.data.images.load(AMOLED_TEX_PATH, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = img
    tex_node.interpolation = "Linear"
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
    mats["amoled_screen"] = m

    # 15. Deep Matte-Black Acoustic Perforation Void
    m, nt, bsdf = new_mat("Acoustic_Void")
    set_bsdf(bsdf, "Base Color", (0.001, 0.001, 0.0015, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.95)
    set_bsdf(bsdf, "Specular IOR Level", 0.02)
    mats["acoustic_mesh"] = m

    # 16. Black-Oxide Fastener Hardware (recessed Torx M1.6/M2 micro-screws)
    m, nt, bsdf = new_mat("Black_Oxide_Screw")
    set_bsdf(bsdf, "Base Color", (0.045, 0.048, 0.054, 1.0))
    set_bsdf(bsdf, "Metallic", 0.92)
    set_bsdf(bsdf, "Roughness", 0.28)
    mats["screw"] = m

    # 17. Clean Matte Dark Graphite Studio Desk Plane (#121418)
    m, nt, bsdf = new_mat("Desk_Graphite")
    set_bsdf(bsdf, "Base Color", (0.0045, 0.0052, 0.0068, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.72)
    set_bsdf(bsdf, "Specular IOR Level", 0.16)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 340.0
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.015
    bump.inputs["Distance"].default_value = 0.00025
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["desk"] = m

    return mats


# =============================================================================
# 3. Clean BMesh Builders & Exact Boolean CNC Cutouts
# =============================================================================

def finalize_mesh(obj, mat, bevel_width=0.0, bevel_segs=3, smooth=True, angle_deg=26.0):
    if mat is not None:
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            obj.data.materials[0] = mat
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if bevel_width > 0.0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_width
        bev.segments = bevel_segs
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(angle_deg)
        bev.use_clamp_overlap = True
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    return obj


def apply_boolean_cut(target_obj, cutter_obj):
    """Apply an exact Boolean DIFFERENCE cutout and remove the temporary cutter."""
    bpy.context.view_layer.update()
    mod = target_obj.modifiers.new("BoolCut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    while target_obj.modifiers[0].name != mod.name:
        bpy.ops.object.modifier_move_up(modifier=mod.name)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    mesh = cutter_obj.data
    bpy.data.objects.remove(cutter_obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def make_rounded_rect_loop(w, d, r, segs=6):
    hw, hd = w * 0.5, d * 0.5
    r = min(r, hw * 0.95, hd * 0.95)
    pts = []
    corners = [
        (hw - r, hd - r, 0.0, math.pi * 0.5),
        (-hw + r, hd - r, math.pi * 0.5, math.pi),
        (-hw + r, -hd + r, math.pi, math.pi * 1.5),
        (hw - r, -hd + r, math.pi * 1.5, math.pi * 2.0),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def create_rounded_slab(
    name,
    w,
    d,
    z0,
    z1,
    r=2.5,
    top_inset=0.0,
    bot_inset=0.0,
    center_xy=(0.0, 0.0),
    mat=None,
    parent=None,
    bevel_mm=0.35,
    segs=6,
    angle_deg=26.0,
):
    bm = bmesh.new()
    cx, cy = center_xy

    layers = []
    if bot_inset > 0.0:
        layers.append((z0, w - 2 * bot_inset, d - 2 * bot_inset, max(0.4, r - bot_inset)))
        layers.append((z0 + bot_inset, w, d, r))
    else:
        layers.append((z0, w, d, r))

    if top_inset > 0.0:
        layers.append((z1 - top_inset, w, d, r))
        layers.append((z1, w - 2 * top_inset, d - 2 * top_inset, max(0.4, r - top_inset)))
    else:
        layers.append((z1, w, d, r))

    rings = []
    for lz, lw, ld, lr in layers:
        pts = make_rounded_rect_loop(lw, ld, lr, segs=segs)
        ring = [bm.verts.new(((cx + x) * MM, (cy + y) * MM, lz * MM)) for (x, y) in pts]
        rings.append(ring)

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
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
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    finalize_mesh(obj, mat, bevel_width=bevel_mm * MM, bevel_segs=3, angle_deg=angle_deg)
    return obj


def create_cylinder(
    name,
    radius_mm,
    depth_mm,
    location_mm=(0, 0, 0),
    rotation_deg=(0, 0, 0),
    verts=32,
    mat=None,
    parent=None,
    bevel_mm=0.0,
):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=verts,
        radius1=radius_mm * MM,
        radius2=radius_mm * MM,
        depth=depth_mm * MM,
    )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (location_mm[0] * MM, location_mm[1] * MM, location_mm[2] * MM)
    obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    if parent is not None:
        obj.parent = parent
    finalize_mesh(obj, mat, bevel_width=bevel_mm * MM, bevel_segs=2)
    return obj


def create_box(
    name,
    size_mm,
    location_mm=(0, 0, 0),
    rotation_deg=(0, 0, 0),
    mat=None,
    parent=None,
    bevel_mm=0.2,
):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_mm
    for v in bm.verts:
        v.co.x *= sx * MM
        v.co.y *= sy * MM
        v.co.z *= sz * MM
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (location_mm[0] * MM, location_mm[1] * MM, location_mm[2] * MM)
    obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    if parent is not None:
        obj.parent = parent
    finalize_mesh(obj, mat, bevel_width=bevel_mm * MM, bevel_segs=2)
    return obj


def make_stadium_prism(name, x, z, w, h, y0, y1, r_override=None, mat=None, parent=None, bev=0.0):
    r = r_override if r_override is not None else h * 0.49
    bm = bmesh.new()
    pts = make_rounded_rect_loop(w, h, r, segs=8)
    ring_0 = [bm.verts.new(((x + px) * MM, y0 * MM, (z + pz) * MM)) for (px, pz) in pts]
    ring_1 = [bm.verts.new(((x + px) * MM, y1 * MM, (z + pz) * MM)) for (px, pz) in pts]
    n = len(pts)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((ring_0[i], ring_0[ni], ring_1[ni], ring_1[i]))
    bm.faces.new(ring_0)
    bm.faces.new(list(reversed(ring_1)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    if mat is not None:
        finalize_mesh(o, mat, bevel_width=bev * MM, bevel_segs=2)
    return o


def create_recessed_usbc_port(name, target_shell_obj, loc_mm, facing_sign_y, mats, parent):
    """
    Cut a REAL recessed CNC stadium pocket into target_shell_obj and populate it
    with a brushed stainless USB-C shell, dark interior cavity, black tongue & gold contacts.
    """
    x, y, z = loc_mm
    s = facing_sign_y  # +1: rear wall facing +Y (recess goes inward along -Y)

    cutter = make_stadium_prism(
        f"{name}_Cutter",
        x=x,
        z=z,
        w=10.0,
        h=4.2,
        y0=y - s * 3.6,
        y1=y + s * 0.8,
    )
    apply_boolean_cut(target_shell_obj, cutter)

    shell_outer = make_stadium_prism(
        f"{name}_Shell",
        x=x,
        z=z,
        w=8.94,
        h=3.26,
        y0=y - s * 3.4,
        y1=y - s * 0.42,
        mat=mats["stainless"],
        parent=parent,
        bev=0.10,
    )
    shell_bore = make_stadium_prism(
        f"{name}_ShellBore",
        x=x,
        z=z,
        w=8.14,
        h=2.46,
        y0=y - s * 3.2,
        y1=y + s * 0.2,
    )
    apply_boolean_cut(shell_outer, shell_bore)

    make_stadium_prism(
        f"{name}_Back",
        x=x,
        z=z,
        w=8.2,
        h=2.5,
        y0=y - s * 3.45,
        y1=y - s * 3.10,
        mat=mats["alu_cavity"],
        parent=parent,
        bev=0.0,
    )

    create_box(
        f"{name}_Tongue",
        size_mm=(6.5, 2.2, 0.72),
        location_mm=(x, y - s * 1.85, z),
        mat=mats["lcp_black"],
        parent=parent,
        bevel_mm=0.06,
    )
    create_box(
        f"{name}_Contacts",
        size_mm=(5.5, 1.4, 0.80),
        location_mm=(x, y - s * 1.45, z),
        mat=mats["gold"],
        parent=parent,
        bevel_mm=0.02,
    )


def create_xda_keycap(name, center_x, center_y, z_base, mats, parent):
    """
    Sculpted matte-black XDA PBT keycap:
    18.1 x 18.1 mm base, 8.6 mm tall (top height 28.2 mm above desk),
    softly tapered walls + spherical concave top dish.
    """
    bm = bmesh.new()
    h = 8.6
    profile = [
        (0.0, 18.1, 1.4),
        (1.0, 17.8, 1.5),
        (4.5, 16.4, 2.0),
        (7.4, 15.0, 2.5),
        (8.35, 14.45, 2.7),
        (8.6, 13.7, 2.6),
    ]
    rings = []
    segs = 6
    for dz, w, r in profile:
        pts = make_rounded_rect_loop(w, w, r, segs=segs)
        ring = [
            bm.verts.new(((center_x + x) * MM, (center_y + y) * MM, (z_base + dz) * MM))
            for (x, y) in pts
        ]
        rings.append(ring)

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    dish_rings = [(0.74, -0.28), (0.45, -0.62), (0.20, -0.82)]
    prev_ring = rings[-1]
    base_pts = make_rounded_rect_loop(13.7, 13.7, 2.6, segs=segs)
    for scale, dip in dish_rings:
        d_ring = [
            bm.verts.new(
                (
                    (center_x + x * scale) * MM,
                    (center_y + y * scale) * MM,
                    (z_base + h + dip) * MM,
                )
            )
            for (x, y) in base_pts
        ]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], d_ring[ni], d_ring[i]))
        prev_ring = d_ring

    center_v = bm.verts.new((center_x * MM, center_y * MM, (z_base + h - 0.90) * MM))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], center_v))

    bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    finalize_mesh(obj, mats["pbt_keycap"], bevel_width=0.0, smooth=True)
    return obj


# =============================================================================
# 4. Build Shared OwO Pad (75.0 x 56.6 x 20.0 mm, keycap top 28.2 mm)
# =============================================================================

def build_owo_pad(mats):
    pad_root = bpy.data.objects.new("OwO_Pad_Root", None)
    bpy.context.collection.objects.link(pad_root)

    W, D = 75.0, 56.6

    # 1. Recessed matte-black silicone foot pad (Z = 0.0 to 1.0 mm)
    create_rounded_slab(
        "Pad_Silicone_Foot",
        w=67.0,
        d=48.6,
        z0=0.0,
        z1=1.05,
        r=2.0,
        mat=mats["silicone"],
        parent=pad_root,
        bevel_mm=0.15,
    )

    # 2. 3.5 mm chamfered satin-brass Weighted Base plinth (Z = 1.0 to 4.5 mm)
    create_rounded_slab(
        "Pad_Brass_Base",
        w=W,
        d=D,
        z0=1.0,
        z1=4.5,
        r=2.6,
        bot_inset=0.85,
        top_inset=0.2,
        mat=mats["brass"],
        parent=pad_root,
        bevel_mm=0.22,
    )

    # 3. 2.2 mm smoky polycarbonate Diffuser Rim (Z = 4.5 to 6.7 mm)
    create_rounded_slab(
        "Pad_Diffuser_Rim",
        w=W - 0.35,
        d=D - 0.35,
        z0=4.48,
        z1=6.72,
        r=2.5,
        mat=mats["diffuser_rgb"],
        parent=pad_root,
        bevel_mm=0.18,
    )

    # 4. Bead-blasted matte-black anodized 6061 aluminum upper shell (Z = 6.7 to 20.0 mm)
    pad_shell = create_rounded_slab(
        "Pad_Alu_Upper_Shell",
        w=W,
        d=D,
        z0=6.7,
        z1=20.0,
        r=2.6,
        bot_inset=0.2,
        top_inset=1.1,
        mat=mats["alu_black"],
        parent=pad_root,
        bevel_mm=0.30,
    )

    # Recessed dark anodized switch well bezel
    create_rounded_slab(
        "Pad_Switch_Well",
        w=62.5,
        d=24.8,
        z0=19.2,
        z1=20.06,
        r=2.2,
        mat=mats["alu_cavity"],
        parent=pad_root,
        bevel_mm=0.18,
    )

    # 5. 3x Matte-Black XDA PBT Keycaps (19.05 mm pitch, top at Z = 28.2 mm) + subtle per-key glow
    for idx, kx in enumerate((-19.05, 0.0, 19.05)):
        create_rounded_slab(
            f"Pad_KeyGlow_{idx+1}",
            w=18.2,
            d=18.2,
            z0=19.80,
            z1=20.28,
            r=1.9,
            center_xy=(kx, 0.0),
            mat=mats["perkey_rgb"],
            parent=pad_root,
            bevel_mm=0.06,
        )
        create_xda_keycap(
            f"Pad_Keycap_{idx+1}",
            center_x=kx,
            center_y=0.0,
            z_base=19.6,  # 19.6 + 8.6 = 28.2 mm
            mats=mats,
            parent=pad_root,
        )

    # 6. Rear mating face of OwO Pad (local Y = +28.3 mm, facing +Y)
    rear_y = D * 0.5
    dock_z = 15.6

    create_box(
        "Pad_Pogo_Target_Block",
        size_mm=(13.6, 0.32, 4.2),
        location_mm=(0.0, rear_y - 0.02, dock_z),
        mat=mats["lcp_black"],
        parent=pad_root,
        bevel_mm=0.08,
    )
    for i, px in enumerate((-3.81, -1.27, 1.27, 3.81)):
        create_cylinder(
            f"Pad_Gold_Target_{i+1}",
            radius_mm=0.95,
            depth_mm=0.22,
            location_mm=(px, rear_y + 0.08, dock_z),
            rotation_deg=(90, 0, 0),
            verts=24,
            mat=mats["gold"],
            parent=pad_root,
            bevel_mm=0.05,
        )

    for side_name, mx in (("L", -22.0), ("R", 22.0)):
        create_cylinder(
            f"Pad_MagSeat_{side_name}",
            radius_mm=3.30,
            depth_mm=0.18,
            location_mm=(mx, rear_y - 0.02, dock_z),
            rotation_deg=(90, 0, 0),
            verts=32,
            mat=mats["alu_cavity"],
            parent=pad_root,
            bevel_mm=0.05,
        )
        create_cylinder(
            f"Pad_Magnet_{side_name}",
            radius_mm=3.0,
            depth_mm=0.20,
            location_mm=(mx, rear_y + 0.04, dock_z),
            rotation_deg=(90, 0, 0),
            verts=32,
            mat=mats["nickel"],
            parent=pad_root,
            bevel_mm=0.06,
        )

    # Recessed standalone rear USB-C port at X = -24.0 mm, Z = 9.4 mm
    create_recessed_usbc_port(
        "Pad_Rear_USBC",
        target_shell_obj=pad_shell,
        loc_mm=(-24.0, rear_y, 9.4),
        facing_sign_y=+1,
        mats=mats,
        parent=pad_root,
    )

    return pad_root


# =============================================================================
# 5. Build OwO Terminal — Concept D ("Slim Flatscreen Studio Pedestal")
# =============================================================================

def make_step_cutter_prism(name):
    """
    Exact non-coplanar wedge cutter removing the upper front nose above Z = 20.0 mm
    for Y = 0..16.0 mm and carving a crisp 58 deg chamfered step rising to Z = 28.0 mm at Y = 21.0 mm.
    """
    bm = bmesh.new()
    # Slope dY/dZ = 5.0 / 8.0 = 0.625 -> at Z = 34.0, Y = 21.0 + 6.0 * 0.625 = 24.75
    poly_yz = [
        (-8.0, 20.0),
        (16.0, 20.0),
        (24.75, 34.0),
        (-8.0, 34.0),
    ]
    x0, x1 = -48.0 * MM, 48.0 * MM
    ring_l = [bm.verts.new((x0, y * MM, z * MM)) for (y, z) in poly_yz]
    ring_r = [bm.verts.new((x1, y * MM, z * MM)) for (y, z) in poly_yz]
    n = len(poly_yz)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((ring_l[i], ring_l[ni], ring_r[ni], ring_r[i]))
    bm.faces.new(list(reversed(ring_l)))
    bm.faces.new(ring_r)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def build_slim_flatscreen_head(mats, parent):
    """
    Ultra-Slim CNC Flatscreen Display Head (Apple Pro Display XDR / Studio aesthetic):
      68.0 mm (W) x 50.0 mm (H) x 9.5 mm (THIN!)
      Local coordinates:
        X in [-34.0, +34.0]
        Y in [-4.75, +4.75]   (-Y = front screen, +Y = flat rear aluminum backplate)
        Z in [-25.0, +25.0]
    """
    W, H, D = 68.0, 50.0, 9.5
    hd = D * 0.5  # 4.75 mm
    r_outer = 3.2
    cham = 0.80  # Crisp 0.8 mm CNC micro-chamfer on front & rear perimeters

    bm = bmesh.new()
    segs = 8

    # Lofted stations along Y from front (-4.75) to rear (+4.75)
    stations = [
        (-hd,        W - 2 * cham, H - 2 * cham, r_outer - cham * 0.75),
        (-hd + cham, W,            H,            r_outer),
        (+hd - cham, W,            H,            r_outer),
        (+hd,        W - 2 * cham, H - 2 * cham, r_outer - cham * 0.75),
    ]
    rings = []
    for y_mm, w_mm, h_mm, r_mm in stations:
        pts = make_rounded_rect_loop(w_mm, h_mm, r_mm, segs=segs)
        ring = [bm.verts.new((px * MM, y_mm * MM, pz * MM)) for (px, pz) in pts]
        rings.append(ring)

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r1[i], r1[ni], r0[ni]))

    # Shallow precision CNC glass recess on front face (64.8 x 46.8 mm, 0.35 mm flush lip)
    glass_w, glass_h, glass_r = 64.8, 46.8, 2.3
    pts_g = make_rounded_rect_loop(glass_w, glass_h, glass_r, segs=segs)
    g_rim = [bm.verts.new((px * MM, -hd * MM, pz * MM)) for (px, pz) in pts_g]
    g_bed = [bm.verts.new((px * MM, (-hd + 0.45) * MM, pz * MM)) for (px, pz) in pts_g]
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((rings[0][i], rings[0][ni], g_rim[ni], g_rim[i]))
        bm.faces.new((g_rim[i], g_rim[ni], g_bed[ni], g_bed[i]))
    bm.faces.new(g_bed)

    # Pure flat 3-axis CNC rear aluminum backplate
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("Slim_Display_Unibody")
    bm.to_mesh(mesh)
    bm.free()
    body = bpy.data.objects.new("Slim_Display_Unibody", mesh)
    bpy.context.collection.objects.link(body)
    body.parent = parent
    finalize_mesh(body, mats["alu_black"], bevel_width=0.14 * MM, bevel_segs=2, angle_deg=24.0)

    # Ultra-subtle perimeter CNC hairline parting seam on the flat rear backplate (100% 3-axis CNC)
    # Inset 3.4 mm from outer rear edge (61.2 x 43.2 mm flush anodized rear plate reveal)
    bm_s = bmesh.new()
    pts_out = make_rounded_rect_loop(61.6, 43.6, 2.3, segs=8)
    pts_in = make_rounded_rect_loop(60.9, 42.9, 2.0, segs=8)
    y_seam = (hd + 0.03) * MM
    r_out = [bm_s.verts.new((px * MM, y_seam, pz * MM)) for (px, pz) in pts_out]
    r_in = [bm_s.verts.new((px * MM, y_seam, pz * MM)) for (px, pz) in pts_in]
    ns = len(pts_out)
    for i in range(ns):
        ni = (i + 1) % ns
        bm_s.faces.new((r_out[i], r_in[i], r_in[ni], r_out[ni]))
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    ms = bpy.data.meshes.new("Slim_Display_Rear_Seam")
    bm_s.to_mesh(ms)
    bm_s.free()
    oseam = bpy.data.objects.new("Slim_Display_Rear_Seam", ms)
    bpy.context.collection.objects.link(oseam)
    oseam.parent = parent
    oseam.data.materials.append(mats["alu_cavity"])

    # Edge-to-edge flush glossy dark optical cover glass (64.6 x 46.6 mm sitting flush in the 1.6 mm anodized rim)
    bm_cg = bmesh.new()
    pts_cg = make_rounded_rect_loop(64.6, 46.6, 2.2, segs=8)
    cg_f = [bm_cg.verts.new((px * MM, (-hd + 0.06) * MM, pz * MM)) for (px, pz) in pts_cg]
    cg_b = [bm_cg.verts.new((px * MM, (-hd + 0.42) * MM, pz * MM)) for (px, pz) in pts_cg]
    nc = len(pts_cg)
    for i in range(nc):
        ni = (i + 1) % nc
        bm_cg.faces.new((cg_f[i], cg_b[i], cg_b[ni], cg_f[ni]))
    bm_cg.faces.new(cg_f)
    bm_cg.faces.new(list(reversed(cg_b)))
    bmesh.ops.recalc_face_normals(bm_cg, faces=bm_cg.faces)
    mcg = bpy.data.meshes.new("Slim_Display_OpticalGlass")
    bm_cg.to_mesh(mcg)
    bm_cg.free()
    ocg = bpy.data.objects.new("Slim_Display_OpticalGlass", mcg)
    bpy.context.collection.objects.link(ocg)
    ocg.parent = parent
    finalize_mesh(ocg, mats["cover_glass"], bevel_width=0.06 * MM, bevel_segs=2)

    # Exact 51.56 x 38.72 mm RM690B0 AMOLED inner optical frame hairline (ultra-subtle reflection seam)
    bm_mg = bmesh.new()
    pts_mg = make_rounded_rect_loop(51.56, 38.72, 1.4, segs=6)
    mg_f = [bm_mg.verts.new((px * MM, (-hd + 0.03) * MM, pz * MM)) for (px, pz) in pts_mg]
    mg_b = [bm_mg.verts.new((px * MM, (-hd + 0.09) * MM, pz * MM)) for (px, pz) in pts_mg]
    nm = len(pts_mg)
    for i in range(nm):
        ni = (i + 1) % nm
        bm_mg.faces.new((mg_f[i], mg_b[i], mg_b[ni], mg_f[ni]))
    bm_mg.faces.new(mg_f)
    bm_mg.faces.new(list(reversed(mg_b)))
    bmesh.ops.recalc_face_normals(bm_mg, faces=bm_mg.faces)
    mmg = bpy.data.meshes.new("Slim_Display_AMOLED_Glass")
    bm_mg.to_mesh(mmg)
    bm_mg.free()
    omg = bpy.data.objects.new("Slim_Display_AMOLED_Glass", mmg)
    bpy.context.collection.objects.link(omg)
    omg.parent = parent
    finalize_mesh(omg, mats["cover_glass"], bevel_width=0.03 * MM, bevel_segs=1)

    # Exact 48.96 x 36.72 mm Active 2.41" 4:3 AMOLED Emissive Panel (600x450, Emission 3.2)
    aw, ah = 48.96 * 0.5 * MM, 36.72 * 0.5 * MM
    y_scr = (-hd + 0.01) * MM
    bm_act = bmesh.new()
    v0 = bm_act.verts.new((-aw, y_scr, -ah))
    v1 = bm_act.verts.new((+aw, y_scr, -ah))
    v2 = bm_act.verts.new((+aw, y_scr, +ah))
    v3 = bm_act.verts.new((-aw, y_scr, +ah))
    face = bm_act.faces.new((v0, v1, v2, v3))
    uv_layer = bm_act.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv
    mact = bpy.data.meshes.new("AMOLED_Active_Panel")
    bm_act.to_mesh(mact)
    bm_act.free()
    oact = bpy.data.objects.new("AMOLED_Active_Panel", mact)
    bpy.context.collection.objects.link(oact)
    oact.parent = parent
    oact.data.materials.append(mats["amoled_screen"])

    # Clean low-profile rear CNC spine mounting yoke pad (centered at z = -3.4 mm on rear face)
    boss_z = -3.4
    # Dark anodized shadow reveal ring around the yoke boss
    make_stadium_prism(
        "Slim_Display_SpineBoss_Reveal",
        x=0.0,
        z=boss_z,
        w=25.6,
        h=17.4,
        y0=hd - 0.1,
        y1=hd + 0.35,
        r_override=2.4,
        mat=mats["alu_cavity"],
        parent=parent,
        bev=0.05,
    )
    # Chamfered CNC mounting pad seamlessly anchoring the 22.0 x 7.5 mm aluminum stand spine
    bm_b = bmesh.new()
    pts_b0 = make_rounded_rect_loop(25.0, 16.8, 2.2, segs=6)
    pts_b1 = make_rounded_rect_loop(23.4, 15.2, 1.8, segs=6)
    rb0 = [bm_b.verts.new((px * MM, (hd + 0.10) * MM, (boss_z + pz) * MM)) for (px, pz) in pts_b0]
    rb1 = [bm_b.verts.new((px * MM, (hd + 2.15) * MM, (boss_z + pz) * MM)) for (px, pz) in pts_b1]
    nb = len(pts_b0)
    for i in range(nb):
        ni = (i + 1) % nb
        bm_b.faces.new((rb0[i], rb1[i], rb1[ni], rb0[ni]))
    bm_b.faces.new(rb0)
    bm_b.faces.new(list(reversed(rb1)))
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    mb = bpy.data.meshes.new("Slim_Display_SpineBoss")
    bm_b.to_mesh(mb)
    bm_b.free()
    ob = bpy.data.objects.new("Slim_Display_SpineBoss", mb)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    finalize_mesh(ob, mats["alu_black"], bevel_width=0.28 * MM, bevel_segs=2)

    return body


def build_swept_stand_spine(mats, parent):
    """
    Sculpted Minimalist Aluminum Stand Spine:
      22.0 mm (W) x 7.5 mm (thick) chamfered matte-black anodized aluminum flat-bar spine
      sweeping cleanly back (~21.5 deg cant) from center-back of the ultra-slim screen
      down into the rear of the 28.0 mm weighted pedestal base.
      Includes a subtle flush anodized rear cable-channel cover plate concealing the
      short ~38-42 mm QSPI FPC routing channel!
    """
    # Centerline endpoints in world/Terminal (Y, Z) mm:
    # Base anchor inside 28.0 mm deck collar: (Y = 59.5, Z = 27.0)
    # Upper anchor seated solidly inside rear display mounting boss: (Y = 45.4, Z = 63.6)
    p0 = Vector((0.0, 59.5, 27.0))
    p1 = Vector((0.0, 45.4, 63.6))
    vec = p1 - p0
    length = vec.length  # ~38.0 mm
    t_dir = vec.normalized()  # Up & forward along spine axis
    # Normal perpendicular to spine in YZ plane pointing rearward (+Y, +Z)
    n_dir = Vector((0.0, t_dir.z, -t_dir.y)).normalized()

    # 1. Main 22.0 mm W x 7.5 mm thick chamfered CNC flat-bar spine
    spine_w, spine_t, spine_r = 22.0, 7.5, 1.45
    pts = make_rounded_rect_loop(spine_w, spine_t, spine_r, segs=6)

    bm = bmesh.new()
    rings = []
    # 4 longitudinal stations so top & bottom seat cleanly with crisp subtle architectural taper
    stations = [
        (0.0,    1.04, 1.06),
        (2.8,    1.00, 1.00),
        (length - 2.5, 1.00, 1.00),
        (length, 1.02, 1.04),
    ]
    for s_mm, sx, sn in stations:
        c = p0 + t_dir * s_mm
        ring = []
        for (px, pn) in pts:
            pos = c + Vector((px * sx, 0.0, 0.0)) + n_dir * (pn * sn)
            ring.append(bm.verts.new(pos * MM))
        rings.append(ring)

    nv = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(nv):
            ni = (i + 1) % nv
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("Term_Stand_Spine")
    bm.to_mesh(mesh)
    bm.free()
    spine_obj = bpy.data.objects.new("Term_Stand_Spine", mesh)
    bpy.context.collection.objects.link(spine_obj)
    spine_obj.parent = parent
    finalize_mesh(spine_obj, mats["alu_black"], bevel_width=0.35 * MM, bevel_segs=3)

    # 2. Flush Rear Cable-Channel Cover Plate (concealing the internal ~38-42 mm QSPI FPC slot)
    #    Positioned on the rear (+n_dir) face of the spine with a crisp 0.35 mm dark hairline reveal
    s_start, s_end = 4.2, length - 5.2
    cov_len = s_end - s_start
    s_mid = 0.5 * (s_start + s_end)
    n_face = spine_t * 0.5  # +3.75 mm

    def add_spine_rear_plate(name, w_mm, l_mm, n0_mm, n1_mm, r_mm, mat, bev_mm):
        bm_p = bmesh.new()
        loop = make_rounded_rect_loop(w_mm, l_mm, r_mm, segs=5)
        c_mid = p0 + t_dir * s_mid
        r0_v = [
            bm_p.verts.new((c_mid + Vector((px, 0.0, 0.0)) + t_dir * ps + n_dir * n0_mm) * MM)
            for (px, ps) in loop
        ]
        r1_v = [
            bm_p.verts.new((c_mid + Vector((px, 0.0, 0.0)) + t_dir * ps + n_dir * n1_mm) * MM)
            for (px, ps) in loop
        ]
        nl = len(loop)
        for i in range(nl):
            ni = (i + 1) % nl
            bm_p.faces.new((r0_v[i], r0_v[ni], r1_v[ni], r1_v[i]))
        bm_p.faces.new(list(reversed(r0_v)))
        bm_p.faces.new(r1_v)
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
        mp = bpy.data.meshes.new(name)
        bm_p.to_mesh(mp)
        bm_p.free()
        op = bpy.data.objects.new(name, mp)
        bpy.context.collection.objects.link(op)
        op.parent = parent
        finalize_mesh(op, mat, bevel_width=bev_mm * MM, bevel_segs=2)
        return op

    # Dark anodized hairline seam frame around rear FPC channel cover
    add_spine_rear_plate(
        "Term_Spine_ChannelSeam",
        w_mm=12.6,
        l_mm=cov_len + 0.8,
        n0_mm=n_face - 0.15,
        n1_mm=n_face + 0.08,
        r_mm=1.35,
        mat=mats["alu_cavity"],
        bev_mm=0.04,
    )
    # Flush anodized aluminum cover plate
    add_spine_rear_plate(
        "Term_Spine_ChannelCover",
        w_mm=11.8,
        l_mm=cov_len,
        n0_mm=n_face - 0.05,
        n1_mm=n_face + 0.22,
        r_mm=1.15,
        mat=mats["alu_cover"],
        bev_mm=0.08,
    )

    # 2x subtle recessed black-oxide Torx M1.6 micro-fasteners holding the FPC cover plate
    tilt_deg = math.degrees(math.atan2(n_dir.z, n_dir.y))
    for idx, s_screw in enumerate((s_start + 3.0, s_end - 3.0)):
        sc_pos = p0 + t_dir * s_screw + n_dir * (n_face + 0.22)
        create_cylinder(
            f"Term_Spine_ScrewHead_{idx+1}",
            radius_mm=1.15,
            depth_mm=0.18,
            location_mm=(sc_pos.x, sc_pos.y, sc_pos.z),
            rotation_deg=(90.0 + tilt_deg, 0.0, 0.0),
            verts=20,
            mat=mats["screw"],
            parent=parent,
            bevel_mm=0.04,
        )
        sc_drv = p0 + t_dir * s_screw + n_dir * (n_face + 0.28)
        create_cylinder(
            f"Term_Spine_ScrewDrive_{idx+1}",
            radius_mm=0.52,
            depth_mm=0.12,
            location_mm=(sc_drv.x, sc_drv.y, sc_drv.z),
            rotation_deg=(90.0 + tilt_deg, 0.0, 0.0),
            verts=6,
            mat=mats["acoustic_mesh"],
            parent=parent,
            bevel_mm=0.0,
        )

    # 3. Machined base collar where swept spine enters the 28.0 mm weighted pedestal deck
    create_rounded_slab(
        "Term_Spine_BaseCollar_Seam",
        w=26.6,
        d=12.8,
        z0=27.85,
        z1=28.25,
        r=2.3,
        center_xy=(0.0, 59.1),
        mat=mats["alu_cavity"],
        parent=parent,
        bevel_mm=0.08,
    )
    create_rounded_slab(
        "Term_Spine_BaseCollar",
        w=25.6,
        d=11.8,
        z0=27.95,
        z1=29.25,
        r=2.1,
        top_inset=0.55,
        center_xy=(0.0, 59.1),
        mat=mats["alu_black"],
        parent=parent,
        bevel_mm=0.22,
    )

    return spine_obj


def build_owo_terminal_concept_d(mats):
    term_root = bpy.data.objects.new("OwO_Terminal_Root", None)
    bpy.context.collection.objects.link(term_root)

    W = 78.0
    D = 82.0
    yc = D * 0.5  # +41.0 mm

    # --- A. STEPPED WEIGHTED ACOUSTIC PEDESTAL BASE (78.0 W x 82.0 D, 20.0 -> 28.0 mm) ---

    # 1. Recessed matte-black silicone desk foot pad (Z = 0.0 to 1.0 mm, 1.0 mm desk gap)
    create_rounded_slab(
        "Term_Silicone_Foot",
        w=70.0,
        d=74.0,
        z0=0.0,
        z1=1.05,
        r=2.2,
        center_xy=(0.0, yc),
        mat=mats["silicone"],
        parent=term_root,
        bevel_mm=0.15,
    )

    # 2. Heavy 5.0 mm exposed chamfered satin-brass Weighted Base plinth (Z = 1.0 to 6.0 mm)
    create_rounded_slab(
        "Term_Brass_Plinth",
        w=W,
        d=D,
        z0=1.0,
        z1=6.0,
        r=2.8,
        bot_inset=1.0,
        top_inset=0.25,
        center_xy=(0.0, yc),
        mat=mats["brass"],
        parent=term_root,
        bevel_mm=0.24,
    )

    # 3. Continuous 2.5 mm smoky translucent polycarbonate Diffuser Rim (Z = 6.0 to 8.5 mm)
    create_rounded_slab(
        "Term_Diffuser_Rim",
        w=W - 0.35,
        d=D - 0.35,
        z0=5.98,
        z1=8.52,
        r=2.7,
        center_xy=(0.0, yc),
        mat=mats["diffuser_rgb"],
        parent=term_root,
        bevel_mm=0.18,
    )

    # 4. Monolithic Stepped Bead-Blasted Matte-Black 6061 Aluminum Chassis
    #    Full slab Z = 8.5..28.0 mm, cleanly carved via exact Boolean into:
    #    - Front 16.0 mm dock nose at EXACT 20.0 mm height (matching OwO Pad)
    #    - Crisp 58 deg chamfered step rising from Y = 16.0 (Z = 20.0) to Y = 21.0 (Z = 28.0)
    #    - Rear 61.0 mm weighted acoustic deck at 28.0 mm height
    term_chassis = create_rounded_slab(
        "Term_Alu_Stepped_Chassis",
        w=W,
        d=D,
        z0=8.5,
        z1=28.0,
        r=2.8,
        bot_inset=0.2,
        top_inset=0.0,
        center_xy=(0.0, yc),
        mat=mats["alu_black"],
        parent=term_root,
        bevel_mm=0.58,
        segs=7,
        angle_deg=24.0,
    )
    step_cutter = make_step_cutter_prism("Term_Step_Cutter")
    apply_boolean_cut(term_chassis, step_cutter)

    # --- B. FRONT MAGNETIC POGO DOCK (at Y = 0.0 mm on 20.0 mm front nose, facing -Y) ---
    dock_z = 15.6

    # 1.0 mm CNC alignment step ledge (centered X in [-15.5, +15.5], clear of Pad USB-C)
    create_box(
        "Term_Dock_Align_Step",
        size_mm=(31.0, 1.0, 1.3),
        location_mm=(0.0, -0.45, 10.75),
        mat=mats["alu_black"],
        parent=term_root,
        bevel_mm=0.20,
    )

    # Dark LCP pogo header block
    create_box(
        "Term_Pogo_Block",
        size_mm=(13.6, 0.38, 4.2),
        location_mm=(0.0, -0.05, dock_z),
        mat=mats["lcp_black"],
        parent=term_root,
        bevel_mm=0.10,
    )

    # 4x centered gold spring-loaded Mill-Max pogo pins (2.54 mm pitch)
    for i, px in enumerate((-3.81, -1.27, 1.27, 3.81)):
        create_cylinder(
            f"Term_Pogo_Barrel_{i+1}",
            radius_mm=0.72,
            depth_mm=0.70,
            location_mm=(px, -0.40, dock_z),
            rotation_deg=(90, 0, 0),
            verts=20,
            mat=mats["gold"],
            parent=term_root,
            bevel_mm=0.06,
        )
        create_cylinder(
            f"Term_Pogo_Plunger_{i+1}",
            radius_mm=0.45,
            depth_mm=1.25,
            location_mm=(px, -0.92, dock_z),
            rotation_deg=(90, 0, 0),
            verts=20,
            mat=mats["gold"],
            parent=term_root,
            bevel_mm=0.16,
        )

    # 2x flanking Ø6.0 mm N52 magnet seats at X = ±22.0 mm, Z = 15.6 mm
    for side_name, mx in (("L", -22.0), ("R", 22.0)):
        create_cylinder(
            f"Term_MagSeat_{side_name}",
            radius_mm=3.30,
            depth_mm=0.18,
            location_mm=(mx, 0.02, dock_z),
            rotation_deg=(90, 0, 0),
            verts=32,
            mat=mats["alu_cavity"],
            parent=term_root,
            bevel_mm=0.05,
        )
        create_cylinder(
            f"Term_Magnet_{side_name}",
            radius_mm=3.0,
            depth_mm=0.20,
            location_mm=(mx, -0.04, dock_z),
            rotation_deg=(90, 0, 0),
            verts=32,
            mat=mats["nickel"],
            parent=term_root,
            bevel_mm=0.06,
        )

    # --- C. REAR VERTICAL WALL OF BASE (Y = +82.0 mm, Z = 8.5..28.0 mm) ---

    # 1. 2x TRUE Recessed Stainless USB-C Ports (Upstream Host PC + Hub Port 1 Downstream)
    create_recessed_usbc_port(
        "Term_Rear_USBC_Host",
        target_shell_obj=term_chassis,
        loc_mm=(-16.0, D, 12.6),
        facing_sign_y=+1,
        mats=mats,
        parent=term_root,
    )
    create_recessed_usbc_port(
        "Term_Rear_USBC_Hub1",
        target_shell_obj=term_chassis,
        loc_mm=(+16.0, D, 12.6),
        facing_sign_y=+1,
        mats=mats,
        parent=term_root,
    )

    # 2. Precision-Milled Rear CNC Micro-Perforated Acoustic Grille (Z = 17.5..25.3 mm, W = 58.0 mm)
    grille_z = 21.4
    # Subtle dark anodized recessed bezel frame (58.0 x 7.8 mm)
    make_stadium_prism(
        "Term_Rear_Grille_Bezel",
        x=0.0,
        z=grille_z,
        w=58.0,
        h=7.8,
        y0=D - 0.15,
        y1=D + 0.10,
        r_override=2.2,
        mat=mats["alu_cavity"],
        parent=term_root,
        bev=0.10,
    )
    # Recessed anodized perforated speaker face plate (56.6 x 6.6 mm)
    make_stadium_prism(
        "Term_Rear_Grille_Plate",
        x=0.0,
        z=grille_z,
        w=56.6,
        h=6.6,
        y0=D - 0.05,
        y1=D + 0.16,
        r_override=1.8,
        mat=mats["alu_black"],
        parent=term_root,
        bev=0.08,
    )
    # Staggered 3-row precision CNC micro-perforation hole matrix (Ø1.25 mm holes on 2.25 mm pitch)
    bm_holes = bmesh.new()
    row_offsets = [(-1.85, 24, 0.0), (0.0, 23, 1.125), (+1.85, 24, 0.0)]
    pitch_x = 2.25
    for dz, count, x_shift in row_offsets:
        span = (count - 1) * pitch_x
        x_start = -span * 0.5 + x_shift
        for k in range(count):
            hx = x_start + k * pitch_x
            if abs(hx) > 26.2:
                continue
            ret = bmesh.ops.create_cone(
                bm_holes,
                cap_ends=True,
                cap_tris=False,
                segments=14,
                radius1=0.63 * MM,
                radius2=0.63 * MM,
                depth=0.22 * MM,
            )
            rot_m = Matrix.Rotation(math.radians(90.0), 4, "X")
            trans_m = Matrix.Translation((hx * MM, (D + 0.19) * MM, (grille_z + dz) * MM))
            bmesh.ops.transform(bm_holes, matrix=trans_m @ rot_m, verts=ret["verts"])

    m_holes = bpy.data.meshes.new("Term_Rear_Grille_Holes")
    bm_holes.to_mesh(m_holes)
    bm_holes.free()
    o_holes = bpy.data.objects.new("Term_Rear_Grille_Holes", m_holes)
    bpy.context.collection.objects.link(o_holes)
    o_holes.parent = term_root
    o_holes.data.materials.append(mats["acoustic_mesh"])

    # --- D. SCULPTED SWEPT-BACK ALUMINUM STAND SPINE (22.0 W x 7.5 mm thick) ---
    build_swept_stand_spine(mats, term_root)

    # --- E. ULTRA-SLIM CNC FLATSCREEN DISPLAY HEAD (68.0 x 50.0 x 9.5 mm, tilted 16 deg upward) ---
    # Exact trigonometry:
    #   Bottom-rear corner local (y = +4.75, z = -25.0) rotated -16 deg around +X:
    #   dZ = +4.75 * (-sin 16) - 25.0 * cos 16 = -25.341 mm
    #   With Z_c = 67.35 mm -> Z_min = 42.01 mm = EXACT 14.0 mm clear air gap above 28.0 mm deck!
    #   Top-front corner: Z_max = 67.35 + 25.341 = 92.69 mm total height!
    #   Bottom-front corner: Z_bf = 67.35 - 22.72 = 44.63 mm (16.4 mm clear above 28.2 mm keycaps!)
    display_pivot = bpy.data.objects.new("Slim_Display_Pivot", None)
    bpy.context.collection.objects.link(display_pivot)
    display_pivot.parent = term_root
    display_pivot.location = (0.0, 42.0 * MM, 67.35 * MM)
    display_pivot.rotation_euler = (math.radians(-16.0), 0.0, 0.0)

    build_slim_flatscreen_head(mats, display_pivot)

    return term_root


# =============================================================================
# 6. Studio Environment, Glare-Free 3-Point Softbox Lighting & Cycles METAL
# =============================================================================

def build_studio(mats):
    bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0.0, 0.0, 0.0))
    desk = bpy.context.active_object
    desk.name = "Studio_Desk"
    desk.data.materials.append(mats["desk"])

    world = bpy.data.worlds.new("Studio_World")
    bpy.context.scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    bg.inputs["Color"].default_value = (0.010, 0.012, 0.018, 1.0)
    bg.inputs["Strength"].default_value = 0.45

    def add_area_light(name, loc_mm, target_mm, energy, size_x, size_y, color):
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.energy = energy
        ldata.shape = "RECTANGLE"
        ldata.size = size_x * MM
        ldata.size_y = size_y * MM
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = tuple(c * MM for c in loc_mm)
        direction = Vector(tuple(c * MM for c in target_mm)) - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lobj

    # 1. Warm Key Softbox positioned cleanly to the RIGHT-SIDE (off 16 deg AMOLED reflection vector)
    key = add_area_light(
        "Light_Key_Warm",
        loc_mm=(390, -25, 275),
        target_mm=(0, 16, 42),
        energy=11.5,
        size_x=220,
        size_y=160,
        color=(1.0, 0.93, 0.85),
    )

    # 2. Cool Studio Fill Softbox (left-side elevated, sculpts matte-black chamfers & swept spine)
    fill = add_area_light(
        "Light_Fill_Cool",
        loc_mm=(-360, -85, 205),
        target_mm=(0, 12, 36),
        energy=6.0,
        size_x=260,
        size_y=170,
        color=(0.82, 0.90, 1.0),
    )

    # 3. Razor-Sharp Rear-Top Rim Strip (elevated so it carves the 9.5 mm display edge without washing out the 28 mm deck)
    rim = add_area_light(
        "Light_Rim_Edge",
        loc_mm=(-140, 365, 340),
        target_mm=(0, 38, 56),
        energy=14.0,
        size_x=320,
        size_y=75,
        color=(0.94, 0.97, 1.0),
    )

    # 4. Low Grazing Brass Accent Strip (highlights the 5.0 mm satin-brass Weighted Base plinth!)
    brass_kick = add_area_light(
        "Light_Brass_Kick",
        loc_mm=(260, -160, 34),
        target_mm=(0, 14, 6),
        energy=2.3,
        size_x=180,
        size_y=36,
        color=(1.0, 0.90, 0.76),
    )

    # 5. Subtle Cyan-Indigo Ambient Underside Bounce (simulates Diffuser Rim softly kissing the floating screen!)
    under_glow = add_area_light(
        "Light_Diffuser_Bounce",
        loc_mm=(0, 34, 29),
        target_mm=(0, 42, 66),
        energy=0.055,
        size_x=64,
        size_y=42,
        color=(0.14, 0.62, 1.0),
    )

    return {
        "key": key,
        "fill": fill,
        "rim": rim,
        "brass_kick": brass_kick,
        "under_glow": under_glow,
    }


def configure_cycles_metal():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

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
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = -0.10


def setup_camera():
    cdata = bpy.data.cameras.new("Studio_Camera")
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.005
    cdata.clip_end = 20.0
    cam = bpy.data.objects.new("Studio_Camera", cdata)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def aim_camera(cam, loc_mm, target_mm, lens_mm=65.0, fstop=14.0):
    cam.location = tuple(c * MM for c in loc_mm)
    target = Vector(tuple(c * MM for c in target_mm))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens_mm
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = direction.length
    cam.data.dof.aperture_fstop = fstop


def set_light(lobj, loc_mm, target_mm, energy):
    lobj.location = tuple(c * MM for c in loc_mm)
    direction = Vector(tuple(c * MM for c in target_mm)) - lobj.location
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    lobj.data.energy = energy


# =============================================================================
# 7. Render All 4 Locked Studio Views
# =============================================================================

def render_views(pad_root, lights, cam):
    scene = bpy.context.scene
    docked_pad_y = -28.55 * MM

    # Save baseline light transforms
    base_lights = {
        k: (v.location.copy(), v.rotation_euler.copy(), v.data.energy)
        for k, v in lights.items()
    }

    def restore_lights():
        for k, (loc, rot, eng) in base_lights.items():
            lights[k].location = loc.copy()
            lights[k].rotation_euler = rot.copy()
            lights[k].data.energy = eng

    # --- VIEW 1: 01-hero-docked.png ---
    # 3/4 Hero Studio Shot: Docked OwO Pad + stepped 20->28 mm base + floating 9.5 mm flatscreen
    pad_root.location = (0.0, docked_pad_y, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, 0.0)
    aim_camera(
        cam,
        loc_mm=(258, -378, 190),
        target_mm=(0, 10, 42),
        lens_mm=65.0,
        fstop=14.0,
    )
    scene.render.filepath = os.path.join(RENDER_DIR, "01-hero-docked.png")
    bpy.ops.render.render(write_still=True)

    # --- VIEW 2: 02-detached-pogo.png ---
    # OwO Pad slid 35.0 mm forward (-Y) & rotated 12 deg exposing pogo dock, N52 magnets,
    # 1.0 mm alignment step, Pad gold target pads & recessed Pad rear USB-C, plus razor-thin screen edge!
    pad_root.location = (0.0, docked_pad_y - 35.0 * MM, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, math.radians(12.0))

    # Keep brass_kick & key strictly off the 16 deg glossy screen reflection vector to left-side camera!
    set_light(lights["key"], (340, 195, 290), (0, 10, 36), 9.5)
    set_light(lights["fill"], (-320, -45, 130), (0, -14, 18), 11.5)
    set_light(lights["brass_kick"], (-220, -240, 30), (0, -25, 6), 2.2)

    aim_camera(
        cam,
        loc_mm=(-372, -52, 156),
        target_mm=(-2, -6, 42),
        lens_mm=62.0,
        fstop=16.0,
    )
    scene.render.filepath = os.path.join(RENDER_DIR, "02-detached-pogo.png")
    bpy.ops.render.render(write_still=True)

    # --- VIEW 3: 03-rear-io-acoustics.png ---
    # Rear 3/4 view: Ultra-clean flat machined aluminum display back + sculpted swept stand spine
    # with flush FPC cover plate + rear base 2x USB-C + CNC micro-perforated acoustic grille!
    restore_lights()
    pad_root.location = (0.0, docked_pad_y, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, 0.0)

    # Carefully angled rear lights so the flat aluminum display back & 28 mm deck read as velvety
    # satin obsidian metal with crisp specular chamfer highlights (zero hot specular blowout!)
    set_light(lights["key"], (-350, 290, 165), (0, 52, 40), 8.2)
    set_light(lights["fill"], (340, 270, 140), (0, 48, 34), 6.5)
    set_light(lights["rim"], (350, -175, 320), (0, 35, 56), 11.0)
    set_light(lights["brass_kick"], (-230, 255, 32), (0, 68, 8), 2.6)

    aim_camera(
        cam,
        loc_mm=(-225, 378, 166),
        target_mm=(0, 34, 44),
        lens_mm=65.0,
        fstop=14.0,
    )
    scene.render.filepath = os.path.join(RENDER_DIR, "03-rear-io-acoustics.png")
    bpy.ops.render.render(write_still=True)

    # --- VIEW 4: 04-side-profile.png ---
    # 135 mm telephoto architectural side silhouette dramatically showcasing the razor-thin 9.5 mm
    # floating flatscreen (16 deg tilt, 14.0 mm air gap), swept 7.5 mm aluminum spine,
    # stepped 20 -> 28 mm weighted acoustic base, and flush-docked OwO Pad!
    restore_lights()
    set_light(lights["rim"], (60, 340, 290), (0, 40, 56), 17.5)
    set_light(lights["key"], (380, -140, 250), (0, 16, 44), 10.5)
    set_light(lights["fill"], (380, 220, 150), (0, 44, 44), 6.0)

    aim_camera(
        cam,
        loc_mm=(860, 14, 58),
        target_mm=(0, 14, 45),
        lens_mm=135.0,
        fstop=16.0,
    )
    scene.render.filepath = os.path.join(RENDER_DIR, "04-side-profile.png")
    bpy.ops.render.render(write_still=True)


def main():
    generate_amoled_texture(AMOLED_TEX_PATH)
    clear_scene()
    mats = make_materials()
    pad_root = build_owo_pad(mats)
    build_owo_terminal_concept_d(mats)
    lights = build_studio(mats)
    configure_cycles_metal()
    cam = setup_camera()
    render_views(pad_root, lights, cam)
    print("Concept D (Slim Flatscreen Studio Pedestal) renders complete:", RENDER_DIR)


if __name__ == "__main__":
    main()
