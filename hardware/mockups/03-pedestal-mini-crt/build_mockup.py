"""
OwO Terminal + OwO Pad — Concept C: "Pedestal Tilt-Head Mini CRT"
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
RENDER_DIR = os.path.join(REPO_ROOT, "docs/mockups/03-pedestal-mini-crt")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-03")
AMOLED_TEX_PATH = os.path.join(TMP_DIR, "amoled_owo_crt_600x450.png")

os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


# =============================================================================
# 1. Procedural 600x450 Emissive AMOLED Pixel-Art Texture (pure Python PNG)
# =============================================================================

FONT_5X7 = {
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "w": ["00000", "00000", "10001", "10101", "10101", "10101", "01010"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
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
    """Generate crisp 600x450 pure-#000000 AMOLED OwO CRT buddy face texture."""
    W, H = 600, 450
    buf = bytearray(W * H * 3)  # Pure #000000 OLED background

    def add_px(x, y, r, g, b, alpha=1.0):
        if 0 <= x < W and 0 <= y < H:
            idx = (y * W + x) * 3
            buf[idx] = min(255, int(buf[idx] + r * alpha))
            buf[idx + 1] = min(255, int(buf[idx + 1] + g * alpha))
            buf[idx + 2] = min(255, int(buf[idx + 2] + b * alpha))

    def set_px(x, y, r, g, b):
        if 0 <= x < W and 0 <= y < H:
            idx = (y * W + x) * 3
            buf[idx] = min(255, int(r))
            buf[idx + 1] = min(255, int(g))
            buf[idx + 2] = min(255, int(b))

    def draw_block(bx, by, scale, r, g, b, glow=False):
        if glow:
            pad = scale + 2
            for dy in range(-pad, scale + pad):
                for dx in range(-pad, scale + pad):
                    dist = math.hypot(dx - scale * 0.5, dy - scale * 0.5) / (scale * 1.55)
                    if dist < 1.0:
                        falloff = (1.0 - dist) ** 2 * 0.30
                        add_px(bx + dx, by + dy, r * 0.35, g * 0.65, min(255, b * 1.15), falloff)
        for dy in range(scale):
            for dx in range(scale):
                set_px(bx + dx, by + dy, r, g, b)

    # 1. Subtle retro CRT corner brackets (deep saturated electric indigo-blue)
    margin = 26
    blen = 34
    thick = 4
    cr, cg, cb = 36, 118, 255
    for i in range(blen):
        for t in range(thick):
            set_px(margin + i, margin + t, cr, cg, cb)
            set_px(margin + t, margin + i, cr, cg, cb)
            set_px(W - 1 - margin - i, margin + t, cr, cg, cb)
            set_px(W - 1 - margin - t, margin + i, cr, cg, cb)
            set_px(margin + i, H - 1 - margin - t, cr, cg, cb)
            set_px(margin + t, H - 1 - margin - i, cr, cg, cb)
            set_px(W - 1 - margin - i, H - 1 - margin - t, cr, cg, cb)
            set_px(W - 1 - margin - t, H - 1 - margin - i, cr, cg, cb)

    # Subtle top telemetry bar
    for x in range(220, 380):
        if x % 10 < 6:
            for t in range(2):
                set_px(x, 36 + t, 30, 95, 225)

    # 2. Pixel-art expressive OwO CRT buddy face: ( ◕ ◡ ◕ )
    # Deeply saturated cyan + indigo so AgX preserves rich color at Emission Strength = 3.2
    P = 7
    cx, cy = 300, 174

    def draw_pixel_circle(center_x, center_y, radius_px, col_core, col_edge):
        gx0 = int((center_x - radius_px - P) // P) * P
        gx1 = int((center_x + radius_px + P) // P) * P
        gy0 = int((center_y - radius_px - P) // P) * P
        gy1 = int((center_y + radius_px + P) // P) * P
        for gy in range(gy0, gy1 + 1, P):
            for gx in range(gx0, gx1 + 1, P):
                px_c = gx + P * 0.5
                py_c = gy + P * 0.5
                d = math.hypot(px_c - center_x, py_c - center_y)
                if d <= radius_px:
                    t = d / radius_px
                    r = col_core[0] * (1 - t * 0.5) + col_edge[0] * (t * 0.5)
                    g = col_core[1] * (1 - t * 0.5) + col_edge[1] * (t * 0.5)
                    b = col_core[2] * (1 - t * 0.5) + col_edge[2] * (t * 0.5)
                    draw_block(gx, gy, P - 1, r, g, b, glow=True)

    # Outer parenthetical face brackets: (   ) in rich electric indigo
    for side in (-1, 1):
        for deg in range(-44, 45, 5):
            rad = math.radians(deg)
            bx = cx + side * (164 + math.cos(rad) * 26)
            by = cy + math.sin(rad) * 86
            gx = int(bx // P) * P
            gy = int(by // P) * P
            draw_block(gx, gy, P - 1, 78, 92, 255, glow=True)
            draw_block(gx + side * P, gy, P - 1, 52, 68, 220, glow=False)

    # Glowing eyes: ◕  ◕ (rich saturated cyan)
    eye_dx = 90
    eye_y = cy - 8
    for side in (-1, 1):
        ex = cx + side * eye_dx
        draw_pixel_circle(ex, eye_y, 34, (24, 232, 255), (12, 132, 255))
        # Dark expressive inner crescent for cute ◕ look
        pupil_x = ex - side * 6
        pupil_y = eye_y + 8
        for gy in range(int(eye_y - 38), int(eye_y + 38), P):
            for gx in range(int(ex - 38), int(ex + 38), P):
                d_in = math.hypot(gx + P * 0.5 - pupil_x, gy + P * 0.5 - pupil_y)
                if d_in < 14.5:
                    for dy in range(P):
                        for dx in range(P):
                            set_px(gx + dx, gy + dy, 2, 14, 34)
        # Bright specular catchlight pixels (upper-left of each eye)
        for ox, oy in ((-13, -15), (-6, -15), (-13, -8)):
            gx = int((ex + ox) // P) * P
            gy = int((eye_y + oy) // P) * P
            draw_block(gx, gy, P - 1, 215, 255, 255, glow=True)
        # Small secondary lower-right glint
        gx2 = int((ex + 11) // P) * P
        gy2 = int((eye_y + 11) // P) * P
        draw_block(gx2, gy2, P - 1, 130, 244, 255, glow=False)

    # Soft electric-violet pixel blush bars under eyes
    for side in (-1, 1):
        blush_x = cx + side * 124
        blush_y = cy + 36
        for k in (-1, 0, 1):
            gx = int((blush_x + k * (P + 3)) // P) * P
            gy = int(blush_y // P) * P
            draw_block(gx, gy, P - 1, 108, 76, 255, glow=True)

    # Cute smiling mouth: ◡ (vivid cyan curve)
    mouth_y = cy + 28
    for deg in range(15, 166, 6):
        rad = math.radians(deg)
        mx = cx + math.cos(rad) * 35
        my = mouth_y + math.sin(rad) * 26
        gx = int(mx // P) * P
        gy = int(my // P) * P
        draw_block(gx, gy, P - 1, 36, 236, 255, glow=True)
        draw_block(gx, gy + P, P - 1, 18, 175, 255, glow=False)

    # 3. Speech / audio waveform equalizer indicator (17 symmetric bars, cyan->indigo)
    wave_y = 324
    heights = [8, 14, 22, 16, 30, 42, 28, 50, 58, 50, 28, 42, 30, 16, 22, 14, 8]
    bar_w = 8
    bar_gap = 16
    total_w = (len(heights) - 1) * bar_gap + bar_w
    start_x = (W - total_w) // 2
    for idx, bh in enumerate(heights):
        bx = start_x + idx * bar_gap
        dist_center = abs(idx - len(heights) // 2) / (len(heights) * 0.5)
        r = int(18 + 76 * dist_center)
        g = int(226 - 130 * dist_center)
        b = 255
        half_h = bh // 2
        for y in range(wave_y - half_h, wave_y + half_h, 5):
            for dy in range(4):
                for dx in range(bar_w):
                    set_px(bx + dx, y + dy, r, g, b)
            for dy in range(-2, 6):
                for dx in range(-2, bar_w + 2):
                    add_px(bx + dx, y + dy, r * 0.2, g * 0.3, b * 0.45, 0.22)

    # 4. Crisp status line: "OwO CRT • IDLE"
    text = "OwO CRT • IDLE"
    scale = 4
    char_adv = 6 * scale
    text_w = len(text) * char_adv - scale
    tx0 = (W - text_w) // 2 + 6
    ty0 = 384

    # Small glowing cyan live-indicator dot left of text
    dot_cx, dot_cy = tx0 - 24, ty0 + 14
    for dy in range(-7, 8):
        for dx in range(-7, 8):
            d = math.hypot(dx, dy)
            if d <= 4.8:
                set_px(dot_cx + dx, dot_cy + dy, 45, 245, 255)
            elif d <= 7.8:
                add_px(dot_cx + dx, dot_cy + dy, 20, 175, 255, (1.0 - d / 7.8) * 0.6)

    for ci, ch in enumerate(text):
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        gx_base = tx0 + ci * char_adv
        if ci < 7:
            col = (48, 232, 255)
        elif ch == "•":
            col = (98, 108, 255)
        else:
            col = (42, 185, 255)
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
                        glow=False,
                    )

    # 5. Subtle CRT scanline cadence on lit pixels only (keeps #000000 pure black)
    for y in range(0, H, 3):
        row_start = y * W * 3
        for i in range(row_start, row_start + W * 3):
            buf[i] = int(buf[i] * 0.85)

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
    if not m.use_nodes:
        m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]


def make_materials():
    mats = {}

    # 1. Bead-blasted Matte-Black Anodized 6061 Aluminum (deep obsidian black, silky metallic chamfer sheen)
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

    # 2. Dark Recessed Anodized Aluminum (switch deck, port interiors, recessed collars)
    m, nt, bsdf = new_mat("Anodized_Dark_Cavity")
    set_bsdf(bsdf, "Base Color", (0.006, 0.007, 0.009, 1.0))
    set_bsdf(bsdf, "Metallic", 0.65)
    set_bsdf(bsdf, "Roughness", 0.52)
    set_bsdf(bsdf, "Specular IOR Level", 0.32)
    mats["alu_cavity"] = m

    # 3. Satin Chamfered Brass Weighted Base (warm brushed architectural CNC brass)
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

    # 4. Smoky Polycarbonate Diffuser Rim (vivid cyan-to-indigo addressable RGB glow, no AgX white blowout)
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
    ramp.color_ramp.elements[0].color = (0.008, 0.48, 1.0, 1.0)  # Deep Cyan
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.16, 0.12, 1.0, 1.0)   # Rich Indigo
    nt.links.new(tex_coord.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    set_bsdf(bsdf, "Emission Strength", 2.8)
    mats["diffuser_rgb"] = m

    # 5. Subtle Per-Key RGB Glow (cyan-indigo glow halo beneath XDA keycaps)
    m, nt, bsdf = new_mat("PerKey_RGB_Glow")
    set_bsdf(bsdf, "Base Color", (0.01, 0.08, 0.16, 1.0))
    set_bsdf(bsdf, "Roughness", 0.35)
    set_bsdf(bsdf, "Emission Color", (0.02, 0.52, 1.0, 1.0))
    set_bsdf(bsdf, "Emission Strength", 5.2)
    mats["perkey_rgb"] = m

    # 6. Matte-Black XDA PBT Keycaps (deep stealth charcoal polymer, fine matte grain)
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

    # 7. Matte-Black Silicone Desk Foot Pad
    m, nt, bsdf = new_mat("Silicone_Foot")
    set_bsdf(bsdf, "Base Color", (0.008, 0.009, 0.010, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.88)
    set_bsdf(bsdf, "Specular IOR Level", 0.20)
    mats["silicone"] = m

    # 8. Gold Mill-Max Pogo Pins & Flush Target Pads
    m, nt, bsdf = new_mat("Gold_MillMax")
    set_bsdf(bsdf, "Base Color", (0.96, 0.74, 0.20, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.14)
    set_bsdf(bsdf, "Specular IOR Level", 0.7)
    mats["gold"] = m

    # 9. Nickel-Plated N52 Neodymium Magnets
    m, nt, bsdf = new_mat("Nickel_N52")
    set_bsdf(bsdf, "Base Color", (0.76, 0.79, 0.83, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.16)
    set_bsdf(bsdf, "Specular IOR Level", 0.65)
    mats["nickel"] = m

    # 10. Brushed Stainless USB-C Shell
    m, nt, bsdf = new_mat("Stainless_USBC")
    set_bsdf(bsdf, "Base Color", (0.58, 0.61, 0.65, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.26)
    set_bsdf(bsdf, "Specular IOR Level", 0.6)
    mats["stainless"] = m

    # 11. Matte Black LCP Insulator Housing (pogo block & USB-C tongue)
    m, nt, bsdf = new_mat("Black_LCP")
    set_bsdf(bsdf, "Base Color", (0.012, 0.013, 0.016, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.45)
    set_bsdf(bsdf, "Specular IOR Level", 0.35)
    mats["lcp_black"] = m

    # 12. Anti-Reflective Glossy Black AMOLED Cover Glass Border
    m, nt, bsdf = new_mat("AMOLED_Cover_Glass")
    set_bsdf(bsdf, "Base Color", (0.002, 0.0025, 0.0035, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.04)
    set_bsdf(bsdf, "Specular IOR Level", 0.22)
    set_bsdf(bsdf, "Coat Weight", 0.32)
    set_bsdf(bsdf, "Coat Roughness", 0.025)
    mats["cover_glass"] = m

    # 13. Emissive 2.41" 600x450 AMOLED Display Active Surface (AR-coated, zero washout, Emission 3.2)
    m, nt, bsdf = new_mat("AMOLED_Emissive")
    set_bsdf(bsdf, "Base Color", (0.0, 0.0, 0.0, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.04)
    set_bsdf(bsdf, "Specular IOR Level", 0.18)
    set_bsdf(bsdf, "Coat Weight", 0.25)
    set_bsdf(bsdf, "Coat Roughness", 0.03)
    set_bsdf(bsdf, "Emission Strength", 3.2)

    img = bpy.data.images.load(AMOLED_TEX_PATH, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = img
    tex_node.interpolation = "Closest"
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
    mats["amoled_screen"] = m

    # 14. Deep Matte-Black Acoustic Perforation Void (behind CNC speaker/PR grille)
    m, nt, bsdf = new_mat("Acoustic_Void")
    set_bsdf(bsdf, "Base Color", (0.001, 0.001, 0.0015, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.95)
    set_bsdf(bsdf, "Specular IOR Level", 0.02)
    mats["acoustic_mesh"] = m

    # 15. Black-Oxide Fastener Hardware (rear Torx M2 screws)
    m, nt, bsdf = new_mat("Black_Oxide_Screw")
    set_bsdf(bsdf, "Base Color", (0.045, 0.048, 0.054, 1.0))
    set_bsdf(bsdf, "Metallic", 0.92)
    set_bsdf(bsdf, "Roughness", 0.28)
    mats["screw"] = m

    # 16. Clean Matte Dark Graphite Studio Desk Plane (#121418)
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
# 3. Clean BMesh Builders & True Boolean CNC Cutouts
# =============================================================================

def finalize_mesh(obj, mat, bevel_width=0.0, bevel_segs=3, smooth=True):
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
        bev.angle_limit = math.radians(28.0)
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
    # Move Boolean before Bevel/WeightedNormal so cut edges get clean micro-chamfers too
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
    finalize_mesh(obj, mat, bevel_width=bevel_mm * MM, bevel_segs=3)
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


def make_stadium_prism(name, x, z, w, h, y0, y1, mat=None, parent=None, bev=0.0):
    r = h * 0.49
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
    with a brushed stainless USB-C shell, dark interior cavity, black tongue & gold pins!
    """
    x, y, z = loc_mm
    s = facing_sign_y  # +1: rear wall facing +Y (recess goes inward along -Y)

    # 1. Cut true 3.6 mm deep pocket into aluminum wall
    cutter = make_stadium_prism(
        f"{name}_Cutter",
        x=x,
        z=z,
        w=10.0,
        h=4.2,
        y0=y - s * 3.6,
        y1=y + s * 0.6,
    )
    apply_boolean_cut(target_shell_obj, cutter)

    # 2. Hollow brushed stainless USB-C outer collar recessed 0.45 mm inside the pocket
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

    # 3. Dark interior backplate inside USB-C bore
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

    # 4. Centered matte-black USB-C tongue + subtle gold contact strip recessed inside bore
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

    # 1. Recessed matte-black silicone foot pad (Z = 0.0 to 1.0 mm, 1.0 mm desk gap)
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

    # Recessed dark anodized switch well bezel on top surface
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
        # Subtle cyan-indigo per-key LED halo peeking out cleanly around each keycap skirt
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
            z_base=19.6,  # 19.6 + 8.6 = 28.2 mm above desk!
            mats=mats,
            parent=pad_root,
        )

    # 6. Rear mating face of OwO Pad (local Y = +28.3 mm, facing +Y)
    rear_y = D * 0.5
    dock_z = 15.6

    # Recessed LCP flush target-pad insulator block
    create_box(
        "Pad_Pogo_Target_Block",
        size_mm=(13.6, 0.32, 4.2),
        location_mm=(0.0, rear_y - 0.02, dock_z),
        mat=mats["lcp_black"],
        parent=pad_root,
        bevel_mm=0.08,
    )
    # 4x centered flush gold Mill-Max target pads (2.54 mm pitch)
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

    # 2x flanking Ø6.0 mm N52 magnet seats at X = ±22.0 mm, Z = 15.6 mm (flush)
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

    # TRUE recessed standalone rear USB-C port at X = -24.0 mm, Z = 9.4 mm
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
# 5. Build OwO Terminal — Concept C ("Pedestal Tilt-Head Mini CRT")
# =============================================================================

def build_crt_head_shell(mats, parent):
    """
    Sculpted Mini CRT Display Head:
      78.0 mm W x 58.0 mm H x 64.0 mm D
    Local coordinates:
      Front bezel plane: y = -32.0 mm (faces -Y)
      Rear acoustic bustle plane: y = +32.0 mm (faces +Y)
    """
    bm = bmesh.new()

    stations = [
        (-32.0, 72.0, 52.0, 4.5, 0.0),
        (-30.0, 77.2, 57.2, 5.2, 0.0),
        (-26.0, 78.0, 58.0, 5.5, 0.0),
        (-10.0, 78.0, 58.0, 5.5, 0.0),
        (-6.0,  75.0, 55.6, 5.8, 0.4),
        (8.0,   68.8, 51.6, 6.2, 1.2),
        (22.0,  62.8, 47.8, 6.4, 1.8),
        (30.2,  59.2, 45.4, 6.0, 2.0),
        (32.0,  55.6, 42.0, 5.2, 2.0),
    ]

    segs = 8
    rings = []
    for y_mm, w_mm, h_mm, r_mm, z_off in stations:
        pts = make_rounded_rect_loop(w_mm, h_mm, r_mm, segs=segs)
        ring = [
            bm.verts.new((px * MM, y_mm * MM, (pz + z_off) * MM))
            for (px, pz) in pts
        ]
        rings.append(ring)

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r1[i], r1[ni], r0[ni]))

    # Deep chamfered CRT bezel recess framing 2.41" AMOLED
    bezel_steps = [
        (-32.0, 61.2, 48.2, 4.2),
        (-31.2, 59.0, 46.2, 3.8),
        (-28.4, 52.8, 40.0, 2.5),
        (-27.4, 51.8, 39.0, 2.0),
    ]
    prev_ring = rings[0]
    for y_mm, w_mm, h_mm, r_mm in bezel_steps:
        pts = make_rounded_rect_loop(w_mm, h_mm, r_mm, segs=segs)
        b_ring = [bm.verts.new((px * MM, y_mm * MM, pz * MM)) for (px, pz) in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], b_ring[ni], b_ring[i]))
        prev_ring = b_ring

    bm.faces.new(prev_ring)
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("CRT_Head_Shell")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("CRT_Head_Shell", mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    finalize_mesh(obj, mats["alu_black"], bevel_width=0.35 * MM, bevel_segs=3)

    # Classic subtle CRT bezel-to-bustle shadow parting seam
    bm_g = bmesh.new()
    pts_g = make_rounded_rect_loop(76.6, 56.8, 5.5, segs=8)
    r_f = [bm_g.verts.new((px * MM, -8.3 * MM, (pz + 0.15) * MM)) for (px, pz) in pts_g]
    r_b = [bm_g.verts.new((px * MM, -7.5 * MM, (pz + 0.15) * MM)) for (px, pz) in pts_g]
    for i in range(len(pts_g)):
        ni = (i + 1) % len(pts_g)
        bm_g.faces.new((r_f[i], r_b[i], r_b[ni], r_f[ni]))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    mg = bpy.data.meshes.new("CRT_Seam_Accent")
    bm_g.to_mesh(mg)
    bm_g.free()
    og = bpy.data.objects.new("CRT_Seam_Accent", mg)
    bpy.context.collection.objects.link(og)
    og.parent = parent
    finalize_mesh(og, mats["alu_cavity"], bevel_width=0.0, smooth=True)

    # 2.41" AMOLED Cover Glass (51.56 x 38.72 mm)
    bm_cg = bmesh.new()
    pts_cg = make_rounded_rect_loop(51.56, 38.72, 1.8, segs=6)
    cg_f = [bm_cg.verts.new((px * MM, -27.85 * MM, pz * MM)) for (px, pz) in pts_cg]
    cg_b = [bm_cg.verts.new((px * MM, -27.35 * MM, pz * MM)) for (px, pz) in pts_cg]
    nc = len(pts_cg)
    for i in range(nc):
        ni = (i + 1) % nc
        bm_cg.faces.new((cg_f[i], cg_b[i], cg_b[ni], cg_f[ni]))
    bm_cg.faces.new(cg_f)
    bm_cg.faces.new(list(reversed(cg_b)))
    bmesh.ops.recalc_face_normals(bm_cg, faces=bm_cg.faces)
    mcg = bpy.data.meshes.new("AMOLED_Cover_Glass")
    bm_cg.to_mesh(mcg)
    bm_cg.free()
    ocg = bpy.data.objects.new("AMOLED_Cover_Glass", mcg)
    bpy.context.collection.objects.link(ocg)
    ocg.parent = parent
    finalize_mesh(ocg, mats["cover_glass"], bevel_width=0.08 * MM, bevel_segs=2)

    # Active 2.41" 4:3 AMOLED Emissive Panel (48.96 x 36.72 mm)
    aw, ah = 48.96 * 0.5 * MM, 36.72 * 0.5 * MM
    y_scr = -27.92 * MM
    bm_s = bmesh.new()
    v0 = bm_s.verts.new((-aw, y_scr, -ah))
    v1 = bm_s.verts.new((+aw, y_scr, -ah))
    v2 = bm_s.verts.new((+aw, y_scr, +ah))
    v3 = bm_s.verts.new((-aw, y_scr, +ah))
    face = bm_s.faces.new((v0, v1, v2, v3))
    uv_layer = bm_s.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv
    ms = bpy.data.meshes.new("AMOLED_Active_Panel")
    bm_s.to_mesh(ms)
    bm_s.free()
    oscr = bpy.data.objects.new("AMOLED_Active_Panel", ms)
    bpy.context.collection.objects.link(oscr)
    oscr.parent = parent
    oscr.data.materials.append(mats["amoled_screen"])

    # Rear Circular CNC Micro-Perforated Speaker / PR Grille (rear face y = +32.0, z = +2.0)
    gz = 2.0
    gy = 32.0

    # Crisp machined circular outer bevel ring (Ø36.8 mm)
    create_cylinder(
        "CRT_Rear_Grille_OuterRing",
        radius_mm=18.4,
        depth_mm=0.35,
        location_mm=(0.0, gy - 0.02, gz),
        rotation_deg=(90, 0, 0),
        verts=64,
        mat=mats["alu_cavity"],
        parent=parent,
        bevel_mm=0.14,
    )
    # Recessed anodized perforated speaker face plate (Ø35.0 mm)
    create_cylinder(
        "CRT_Rear_Grille_Plate",
        radius_mm=17.5,
        depth_mm=0.30,
        location_mm=(0.0, gy + 0.06, gz),
        rotation_deg=(90, 0, 0),
        verts=64,
        mat=mats["alu_black"],
        parent=parent,
        bevel_mm=0.10,
    )

    # Crisp deep-black concentric CNC micro-perforation holes (Ø1.5 mm)
    bm_holes = bmesh.new()
    hole_positions = [(0.0, 0.0)]
    ring_specs = [
        (3.2, 6),
        (6.4, 12),
        (9.6, 18),
        (12.8, 24),
        (15.6, 30),
    ]
    for rad, count in ring_specs:
        for k in range(count):
            ang = 2.0 * math.pi * k / count
            hole_positions.append((math.cos(ang) * rad, math.sin(ang) * rad))

    for hx, hz in hole_positions:
        ret = bmesh.ops.create_cone(
            bm_holes,
            cap_ends=True,
            cap_tris=False,
            segments=14,
            radius1=0.76 * MM,
            radius2=0.76 * MM,
            depth=0.22 * MM,
        )
        rot_m = Matrix.Rotation(math.radians(90.0), 4, "X")
        trans_m = Matrix.Translation((hx * MM, (gy + 0.16) * MM, (gz + hz) * MM))
        bmesh.ops.transform(bm_holes, matrix=trans_m @ rot_m, verts=ret["verts"])

    m_holes = bpy.data.meshes.new("CRT_Rear_Grille_Holes")
    bm_holes.to_mesh(m_holes)
    bm_holes.free()
    o_holes = bpy.data.objects.new("CRT_Rear_Grille_Holes", m_holes)
    bpy.context.collection.objects.link(o_holes)
    o_holes.parent = parent
    o_holes.data.materials.append(mats["acoustic_mesh"])

    # 4x subtle recessed black-oxide M2 Torx fasteners in corners of rear acoustic backplate
    for sx in (-21.0, 21.0):
        for sz in (-13.5, 17.5):
            create_cylinder(
                f"CRT_Rear_ScrewOuter_{sx}_{sz}",
                radius_mm=1.45,
                depth_mm=0.18,
                location_mm=(sx, gy + 0.02, sz),
                rotation_deg=(90, 0, 0),
                verts=20,
                mat=mats["screw"],
                parent=parent,
                bevel_mm=0.05,
            )
            create_cylinder(
                f"CRT_Rear_ScrewDrive_{sx}_{sz}",
                radius_mm=0.65,
                depth_mm=0.12,
                location_mm=(sx, gy + 0.08, sz),
                rotation_deg=(90, 0, 0),
                verts=6,
                mat=mats["acoustic_mesh"],
                parent=parent,
                bevel_mm=0.0,
            )

    return obj


def build_owo_terminal_concept_c(mats):
    term_root = bpy.data.objects.new("OwO_Terminal_Root", None)
    bpy.context.collection.objects.link(term_root)

    W = 75.0
    D = 72.0
    yc = D * 0.5  # +36.0 mm

    # --- A. WEIGHTED PEDESTAL BASE (75.0 x 72.0 x 20.0 mm) ---

    # 1. Recessed matte-black silicone desk foot pad (Z = 0.0 to 1.0 mm, 1.0 mm desk gap)
    create_rounded_slab(
        "Term_Silicone_Foot",
        w=67.0,
        d=64.0,
        z0=0.0,
        z1=1.05,
        r=2.0,
        center_xy=(0.0, yc),
        mat=mats["silicone"],
        parent=term_root,
        bevel_mm=0.15,
    )

    # 2. Ultra-heavy 6.5 mm exposed satin-brass chamfered Weighted Base plinth (Z = 1.0 to 7.5 mm)
    create_rounded_slab(
        "Term_Brass_Plinth",
        w=W,
        d=D,
        z0=1.0,
        z1=7.5,
        r=2.6,
        bot_inset=1.1,
        top_inset=0.25,
        center_xy=(0.0, yc),
        mat=mats["brass"],
        parent=term_root,
        bevel_mm=0.25,
    )

    # 3. Continuous 2.5 mm smoky polycarbonate Diffuser Rim (Z = 7.5 to 10.0 mm)
    create_rounded_slab(
        "Term_Diffuser_Rim",
        w=W - 0.35,
        d=D - 0.35,
        z0=7.48,
        z1=10.02,
        r=2.5,
        center_xy=(0.0, yc),
        mat=mats["diffuser_rgb"],
        parent=term_root,
        bevel_mm=0.18,
    )

    # 4. Bead-blasted matte-black anodized aluminum upper skirt (Z = 10.0 to 20.0 mm)
    term_skirt = create_rounded_slab(
        "Term_Alu_Skirt",
        w=W,
        d=D,
        z0=10.0,
        z1=20.0,
        r=2.6,
        bot_inset=0.2,
        top_inset=1.1,
        center_xy=(0.0, yc),
        mat=mats["alu_black"],
        parent=term_root,
        bevel_mm=0.30,
    )

    # --- B. FRONT MAGNETIC POGO DOCK (at Y = 0.0 mm, facing -Y) ---
    dock_z = 15.6

    # 1.0 mm precision CNC alignment step ledge (centered X in [-15.5, +15.5], clear of Pad USB-C)
    create_box(
        "Term_Dock_Align_Step",
        size_mm=(31.0, 1.0, 1.3),
        location_mm=(0.0, -0.45, 10.75),
        mat=mats["alu_black"],
        parent=term_root,
        bevel_mm=0.20,
    )

    # Dark LCP pogo header housing block (flush)
    create_box(
        "Term_Pogo_Block",
        size_mm=(13.6, 0.38, 4.2),
        location_mm=(0.0, -0.05, dock_z),
        mat=mats["lcp_black"],
        parent=term_root,
        bevel_mm=0.10,
    )

    # 4x gold Mill-Max spring-loaded pogo pins (2.54 mm pitch)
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

    # 2x flanking Ø6.0 mm N52 magnet seats at X = ±22.0 mm, Z = 15.6 mm (flush)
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

    # --- C. REAR I/O FACE (Y = +72.0 mm, 2x TRUE Recessed USB-C Ports) ---
    create_recessed_usbc_port(
        "Term_Rear_USBC_Host",
        target_shell_obj=term_skirt,
        loc_mm=(-15.0, D, 15.0),
        facing_sign_y=+1,
        mats=mats,
        parent=term_root,
    )
    create_recessed_usbc_port(
        "Term_Rear_USBC_Hub1",
        target_shell_obj=term_skirt,
        loc_mm=(+15.0, D, 15.0),
        facing_sign_y=+1,
        mats=mats,
        parent=term_root,
    )

    # --- D. MACHINED CANTILEVERED NECK / STEM (26 mm W x 18 mm D, 18 mm clear gap) ---
    neck_y = 53.0
    create_rounded_slab(
        "Term_Neck_BaseCollar",
        w=30.0,
        d=22.0,
        z0=19.8,
        z1=21.2,
        r=3.2,
        top_inset=0.6,
        center_xy=(0.0, neck_y),
        mat=mats["alu_black"],
        parent=term_root,
        bevel_mm=0.25,
    )
    create_rounded_slab(
        "Term_Neck_Column",
        w=26.0,
        d=18.0,
        z0=20.8,
        z1=43.5,
        r=3.0,
        center_xy=(0.0, neck_y),
        mat=mats["alu_black"],
        parent=term_root,
        bevel_mm=0.45,
    )

    # --- E. SCULPTED MINI CRT DISPLAY HEAD (78 x 58 x 64 mm, tilted 12 deg upward) ---
    head_pivot = bpy.data.objects.new("CRT_Head_Pivot", None)
    bpy.context.collection.objects.link(head_pivot)
    head_pivot.parent = term_root
    # Crisp 18 mm floating gap under front overhang; total assembly height ~93.8 mm (~92-94 mm)
    head_pivot.location = (0.0, 39.0 * MM, 60.2 * MM)
    head_pivot.rotation_euler = (math.radians(-12.0), 0.0, 0.0)

    build_crt_head_shell(mats, head_pivot)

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
    if not world.use_nodes:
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

    # 1. Warm Key Softbox positioned cleanly to the RIGHT-SIDE (off AMOLED reflection axis!)
    #    Sculpts matte-black CNC chamfers, XDA keycap dishes & warm satin-brass plinth with ZERO screen glare!
    key = add_area_light(
        "Light_Key_Warm",
        loc_mm=(390, -40, 290),
        target_mm=(0, 12, 36),
        energy=12.0,
        size_x=220,
        size_y=160,
        color=(1.0, 0.93, 0.85),
    )

    # 2. Cool Studio Fill Softbox (left-side-elevated, off screen glare vector, reveals left contours)
    fill = add_area_light(
        "Light_Fill_Cool",
        loc_mm=(-360, -90, 210),
        target_mm=(0, 8, 30),
        energy=6.0,
        size_x=260,
        size_y=170,
        color=(0.82, 0.90, 1.0),
    )

    # 3. Crisp Rear-Top Rim Strip (carves cantilevered CRT head silhouette, neck shadow gap & top chamfers!)
    rim = add_area_light(
        "Light_Rim_Edge",
        loc_mm=(-120, 340, 270),
        target_mm=(0, 32, 46),
        energy=15.0,
        size_x=340,
        size_y=85,
        color=(0.94, 0.97, 1.0),
    )

    # 4. Low Grazing Brass Accent Strip (highlights the thick 6.5 mm satin-brass Weighted Base plinth!)
    brass_kick = add_area_light(
        "Light_Brass_Kick",
        loc_mm=(260, -160, 36),
        target_mm=(0, 10, 6),
        energy=2.2,
        size_x=180,
        size_y=36,
        color=(1.0, 0.90, 0.76),
    )

    return {"key": key, "fill": fill, "rim": rim, "brass_kick": brass_kick}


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


# =============================================================================
# 7. Render All 4 Locked Studio Views (Generous Framing & Tack-Sharp Detail)
# =============================================================================

def render_views(pad_root, lights, cam):
    scene = bpy.context.scene
    docked_pad_y = -28.55 * MM

    # --- VIEW 1: 01-hero-docked.png (Classic 3/4 Hero Product Shot, Zero Clipping, Zero Screen Glare) ---
    pad_root.location = (0.0, docked_pad_y, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, 0.0)
    aim_camera(
        cam,
        loc_mm=(252, -372, 188),
        target_mm=(0, 6, 39),
        lens_mm=65.0,
        fstop=14.0,
    )
    scene.render.filepath = os.path.join(RENDER_DIR, "01-hero-docked.png")
    bpy.ops.render.render(write_still=True)

    # --- VIEW 2: 02-detached-pogo.png ---
    # OwO Pad slid 35.0 mm forward (-Y) and rotated 12° around Z exposing:
    # - Terminal front magnetic dock (4 gold pogo pins + 2x Ø6 mm N52 magnets + 1.0 mm step)
    # - Pad rear mating face (4 flush gold target pads + 2x Ø6 mm N52 magnets + recessed USB-C at X=-24 mm)
    pad_root.location = (0.0, docked_pad_y - 35.0 * MM, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, math.radians(12.0))

    # Move Key Light rearward for View 2 to eliminate side-angle glare on the AMOLED glass,
    # and aim cool fill softly into the 35 mm dock gap so pogo pins & Pad USB-C gleam cleanly!
    orig_key_loc = lights["key"].location.copy()
    orig_key_rot = lights["key"].rotation_euler.copy()
    orig_key_e = lights["key"].data.energy
    orig_fill_e = lights["fill"].data.energy
    orig_fill_loc = lights["fill"].location.copy()
    orig_fill_rot = lights["fill"].rotation_euler.copy()

    lights["key"].location = (350 * MM, 140 * MM, 260 * MM)
    lights["key"].rotation_euler = (
        Vector((0, 0, 32 * MM)) - lights["key"].location
    ).to_track_quat("-Z", "Y").to_euler()
    lights["key"].data.energy = 10.5

    lights["fill"].location = (-310 * MM, -40 * MM, 130 * MM)
    lights["fill"].rotation_euler = (
        Vector((0, -16 * MM, 18 * MM)) - lights["fill"].location
    ).to_track_quat("-Z", "Y").to_euler()
    lights["fill"].data.energy = 12.0

    aim_camera(
        cam,
        loc_mm=(-365, -56, 154),
        target_mm=(-2, -10, 40),
        lens_mm=62.0,
        fstop=16.0,
    )
    scene.render.filepath = os.path.join(RENDER_DIR, "02-detached-pogo.png")
    bpy.ops.render.render(write_still=True)

    lights["key"].location = orig_key_loc
    lights["key"].rotation_euler = orig_key_rot
    lights["key"].data.energy = orig_key_e
    lights["fill"].location = orig_fill_loc
    lights["fill"].rotation_euler = orig_fill_rot
    lights["fill"].data.energy = orig_fill_e

    # --- VIEW 3: 03-rear-io-acoustics.png ---
    # Rear 3/4 view showcasing CRT rear bustle, crisp micro-perforated circular speaker/PR grille,
    # cantilevered CNC neck, BOTH recessed rear USB-C ports, and thick satin-brass plinth!
    pad_root.location = (0.0, docked_pad_y, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, 0.0)

    orig_rim_loc = lights["rim"].location.copy()
    orig_rim_rot = lights["rim"].rotation_euler.copy()
    orig_bk_loc = lights["brass_kick"].location.copy()
    orig_bk_rot = lights["brass_kick"].rotation_euler.copy()

    lights["key"].location = (-320 * MM, 340 * MM, 195 * MM)
    lights["key"].rotation_euler = (
        Vector((0, 42 * MM, 36 * MM)) - lights["key"].location
    ).to_track_quat("-Z", "Y").to_euler()
    lights["key"].data.energy = 9.5

    lights["fill"].location = (300 * MM, 230 * MM, 140 * MM)
    lights["fill"].rotation_euler = (
        Vector((0, 38 * MM, 34 * MM)) - lights["fill"].location
    ).to_track_quat("-Z", "Y").to_euler()
    lights["fill"].data.energy = 7.5

    lights["rim"].location = (220 * MM, -260 * MM, 210 * MM)
    lights["rim"].rotation_euler = (
        Vector((0, 20 * MM, 40 * MM)) - lights["rim"].location
    ).to_track_quat("-Z", "Y").to_euler()
    lights["brass_kick"].location = (-220 * MM, 240 * MM, 34 * MM)
    lights["brass_kick"].rotation_euler = (
        Vector((0, 55 * MM, 8 * MM)) - lights["brass_kick"].location
    ).to_track_quat("-Z", "Y").to_euler()

    aim_camera(
        cam,
        loc_mm=(-218, 365, 165),
        target_mm=(0, 28, 43),
        lens_mm=65.0,
        fstop=14.0,
    )
    scene.render.filepath = os.path.join(RENDER_DIR, "03-rear-io-acoustics.png")
    bpy.ops.render.render(write_still=True)

    # Restore lights for View 4
    lights["key"].location = orig_key_loc
    lights["key"].rotation_euler = orig_key_rot
    lights["key"].data.energy = orig_key_e
    lights["fill"].location = orig_fill_loc
    lights["fill"].rotation_euler = orig_fill_rot
    lights["fill"].data.energy = orig_fill_e
    lights["rim"].location = orig_rim_loc
    lights["rim"].rotation_euler = orig_rim_rot
    lights["brass_kick"].location = orig_bk_loc
    lights["brass_kick"].rotation_euler = orig_bk_rot

    # --- VIEW 4: 04-side-profile.png (135 mm Telephoto Architectural Side Silhouette) ---
    # Highlights the iconic 12° tilted Mini CRT head floating cleanly above the heavy satin-brass pedestal!
    aim_camera(
        cam,
        loc_mm=(840, 8, 62),
        target_mm=(0, 8, 45),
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
    build_owo_terminal_concept_c(mats)
    lights = build_studio(mats)
    configure_cycles_metal()
    cam = setup_camera()
    render_views(pad_root, lights, cam)
    print("Concept C (Pedestal Tilt-Head Mini CRT) renders complete:", RENDER_DIR)


if __name__ == "__main__":
    main()
