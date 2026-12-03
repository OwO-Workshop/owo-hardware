"""
OwO Terminal + OwO Pad — Buildable Finalist R2: "Slim Flatscreen Studio Pedestal Pro"
Blender 5.2.1 LTS Cycles (Apple Silicon METAL GPU) Hyper-Realistic Desktop Product Renderer

Exact 100%-Buildable Physical Specs (1 mm = 0.001 m):
  - Verified Display: 2.41" BOE B024JMV-N50-6DP0 (600x450 4:3, exact 48.96 x 36.72 mm
    active area inside flush 51.56 x 38.72 mm glossy dark optical cover glass).
  - OwO Terminal ("Slim Flatscreen Studio Pedestal Pro"):
      * Stepped Full-Bass Weighted Base: 78.0 W x 82.0 D mm
        - Front 16 mm dock nose at 20.0 mm height (1.0 mm CNC alignment lip,
          4-pin gold Mill-Max 829 pogo pins @ 2.54 mm pitch, 2x Ø6.0 mm N52 magnets)
        - Crisp chamfered step to 36.0 mm rear acoustic base height (~105-115 cm3
          net sealed volume fitting Dayton DMA45-4 26.1 mm + DMA45-PR on Single Motherboard)
        - Heavy 5.0 mm satin-brass Weighted Base plinth + 2.5 mm smoky PC Diffuser Rim
        - Realistic braided matte-black USB-C cable plugged into rear Host USB-C port
      * Sculpted Swept Aluminum Stand Spine: 22.0 W x 7.5 mm thick Space Black CNC flat bar
        (~39-41 mm static QSPI FPC channel inside, flush rear cover plate)
      * Razor-Thin Floating Flatscreen Head: 66.0 W x 48.0 H x 9.5 mm THIN (pure 3-axis CNC)
        - Tilted 16.0 deg upward, floating 12.0 mm above the 36.0 mm rear deck
        - Active AMOLED Z = 56.0..91.3 mm (best-in-class >+35 mm upright / >+16 mm slouched sightline)
  - Detachable OwO Pad: 75.0 W x 56.6 D x 20.0 H mm
      * 3.5 mm satin-brass plinth, 2.2 mm smoky PC RGB Diffuser Rim, CNC matte-black 6061 alu shell
      * 3x matte-black XDA PBT keycaps (19.05 mm pitch, 28.20 mm top rim, 27.66 mm dish center,
        subtle per-key cyan/white underglow)
      * Rear 4-pin gold Mill-Max target pads, 2x Ø6.0 mm N52 magnets, alignment groove,
        and standalone rear USB-C port (X = -24.0 mm, Z = 9.4 mm).

Coordinate system:
  +X = Right (viewer's right facing front of device)
  +Y = Rear (away from user)
  -Y = Front (toward user)
  +Z = Up (top of woven felt desk mat = Z = 0.0 mm)
"""

import json
import math
import os
import tempfile
from pathlib import Path
import struct
import sys
import zlib

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

MM = 0.001

REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
_OWO_ASSET_DIR = os.environ.get("OWO_ASSET_DIR", "").strip() or os.path.join(_OWO_TMP_ROOT, "assets")
RENDER_DIR = os.path.join(REPO_ROOT, "docs/buildable/r02-slim-pedestal-pro")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "buildable-r02")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")
AMOLED_TEX_PATH = os.path.join(TMP_DIR, "amoled_owo_r2_studio_pro_1200x900.png")
TELEMETRY_PATH = os.path.join(TMP_DIR, "telemetry_r02.json")

os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


# =============================================================================
# 1. High-Res Anti-Aliased Pure-#000000 AMOLED Texture (1200x900 -> 600x450 4:3)
# =============================================================================

FONT_5X7 = {
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "w": ["00000", "00000", "10001", "10101", "10101", "10101", "01010"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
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
    Generate crisp 1200x900 (2x supersampled 600x450 4:3) pure-#000000 AMOLED artwork:
      - Adorable glowing cyan/white OwO companion mascot (^ ◡ ^) with soft OLED bloom
      - Minimalist Pro Display hairline corner brackets & subtle live audio bars
      - Crisp studio footer: "OwO R2 • STUDIO PRO"
    """
    W, H = 1200, 900
    buf = bytearray(W * H * 3)  # Pure #000000 true OLED black

    def add_px(x, y, r, g, b, alpha=1.0):
        ix, iy = int(x), int(y)
        if 0 <= ix < W and 0 <= iy < H:
            idx = (iy * W + ix) * 3
            buf[idx] = min(255, int(buf[idx] + r * alpha))
            buf[idx + 1] = min(255, int(buf[idx + 1] + g * alpha))
            buf[idx + 2] = min(255, int(buf[idx + 2] + b * alpha))

    def max_px(x, y, r, g, b):
        ix, iy = int(x), int(y)
        if 0 <= ix < W and 0 <= iy < H:
            idx = (iy * W + ix) * 3
            if r > buf[idx]:
                buf[idx] = min(255, int(r))
            if g > buf[idx + 1]:
                buf[idx + 1] = min(255, int(g))
            if b > buf[idx + 2]:
                buf[idx + 2] = min(255, int(b))

    def draw_rect(x0, y0, x1, y1, r, g, b):
        for y in range(max(0, int(y0)), min(H, int(y1))):
            row = y * W * 3
            for x in range(max(0, int(x0)), min(W, int(x1))):
                idx = row + x * 3
                buf[idx] = max(buf[idx], r)
                buf[idx + 1] = max(buf[idx + 1], g)
                buf[idx + 2] = max(buf[idx + 2], b)

    def draw_glow_disc(cx, cy, radius, core_rgb, halo_rgb, halo_scale=2.6, halo_gain=0.32):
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
                    t = d / max(radius, 1e-5)
                    # Bright crisp white-cyan core softening cleanly to saturated cyan edge
                    r = core_rgb[0] * (1.0 - 0.55 * t * t) + halo_rgb[0] * (0.55 * t * t)
                    g = core_rgb[1] * (1.0 - 0.18 * t * t) + halo_rgb[1] * (0.18 * t * t)
                    b = core_rgb[2]
                    max_px(x, y, r, g, b)
                elif d <= radius * halo_scale:
                    t = (d - radius) / (radius * (halo_scale - 1.0))
                    falloff = ((1.0 - t) ** 2.6) * halo_gain
                    add_px(x, y, halo_rgb[0], halo_rgb[1], halo_rgb[2], falloff)

    def draw_glow_curve(pts, radius, core_rgb, halo_rgb, halo_scale=2.5, halo_gain=0.14):
        # First pass: soft cyan bloom along curve
        for i, (px, py) in enumerate(pts):
            if i % 2 == 0:
                draw_glow_disc(px, py, radius * 0.92, core_rgb, halo_rgb, halo_scale=halo_scale, halo_gain=halo_gain)
        # Second pass: razor-crisp white-cyan solid core
        for px, py in pts:
            r_int = int(math.ceil(radius + 1.5))
            x0, x1 = max(0, int(px) - r_int), min(W - 1, int(px) + r_int)
            y0, y1 = max(0, int(py) - r_int), min(H - 1, int(py) + r_int)
            for y in range(y0, y1 + 1):
                dy = y - py
                for x in range(x0, x1 + 1):
                    d = math.hypot(x - px, dy)
                    if d <= radius:
                        t = d / max(radius, 1e-5)
                        r = core_rgb[0] * (1.0 - 0.50 * t * t) + halo_rgb[0] * (0.50 * t * t)
                        g = core_rgb[1] * (1.0 - 0.12 * t * t) + halo_rgb[1] * (0.12 * t * t)
                        b = core_rgb[2]
                        max_px(x, y, r, g, b)
                    elif d <= radius + 1.4:
                        aa = max(0.0, 1.0 - (d - radius) / 1.4)
                        max_px(x, y, halo_rgb[0] * aa, halo_rgb[1] * aa, halo_rgb[2] * aa)

    # 1. Refined Teenage-Engineering / Apple Pro hairline corner brackets
    m = 56
    tlen = 42
    th = 4
    tick_col = (28, 128, 178)
    # Top-left
    draw_rect(m, m, m + tlen, m + th, *tick_col)
    draw_rect(m, m, m + th, m + tlen, *tick_col)
    # Top-right
    draw_rect(W - m - tlen, m, W - m, m + th, *tick_col)
    draw_rect(W - m - th, m, W - m, m + tlen, *tick_col)
    # Bottom-left
    draw_rect(m, H - m - th, m + tlen, H - m, *tick_col)
    draw_rect(m, H - m - tlen, m + th, H - m, *tick_col)
    # Bottom-right
    draw_rect(W - m - tlen, H - m - th, W - m, H - m, *tick_col)
    draw_rect(W - m - th, H - m - tlen, W - m, H - m, *tick_col)

    # Subtle live status indicator dot (top-left inside corner bracket)
    draw_glow_disc(m + 24, m + 24, 7.0, (220, 255, 255), (25, 215, 255), halo_scale=3.2, halo_gain=0.45)

    # 2. Iconic Glowing OwO Companion Mascot (^ ◡ ^)
    core_eye = (235, 252, 255)
    halo_cyan = (20, 200, 255)
    halo_indigo = (42, 130, 255)

    # Left happy arched eye (smooth rounded inverted-U / ^ arc)
    def sample_happy_eye(cx, cy, rx, ry, steps=90):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            ang = math.pi * (0.10 + 0.80 * t)
            x = cx - math.cos(ang) * rx
            y = cy - math.sin(ang) * ry
            pts.append((x, y))
        return pts

    left_eye_pts = sample_happy_eye(378, 392, 108, 96)
    right_eye_pts = sample_happy_eye(822, 392, 108, 96)
    draw_glow_curve(left_eye_pts, radius=21.0, core_rgb=core_eye, halo_rgb=halo_cyan, halo_scale=2.7, halo_gain=0.11)
    draw_glow_curve(right_eye_pts, radius=21.0, core_rgb=core_eye, halo_rgb=halo_cyan, halo_scale=2.7, halo_gain=0.11)

    # Cute cat-like OwO smile (◡) centered cleanly between/below eyes
    smile_pts = []
    for i in range(95):
        t = i / 94.0
        ang = math.pi * (0.12 + 0.76 * t)
        x = 600 - math.cos(ang) * 92.0
        y = 446 + math.sin(ang) * 76.0
        smile_pts.append((x, y))
    draw_glow_curve(smile_pts, radius=16.5, core_rgb=(215, 248, 255), halo_rgb=halo_cyan, halo_scale=2.6, halo_gain=0.11)

    # Delicate soft cyan-indigo cheek accents flanking the eyes
    for cheek_x in (238, 962):
        for off_x in (-16, 0, 16):
            draw_glow_disc(
                cheek_x + off_x,
                458,
                8.5,
                (110, 220, 255),
                halo_indigo,
                halo_scale=3.0,
                halo_gain=0.18,
            )

    # 3. Minimalist Studio Audio Foley Waveform Strip
    bar_heights = [10, 18, 30, 44, 26, 56, 72, 42, 64, 34, 48, 22, 32, 16, 10]
    bar_w = 10
    bar_gap = 18
    total_w = len(bar_heights) * bar_w + (len(bar_heights) - 1) * bar_gap
    bx0 = (W - total_w) // 2
    by_mid = 636
    for i, bh in enumerate(bar_heights):
        x0 = bx0 + i * (bar_w + bar_gap)
        y0 = by_mid - bh // 2
        y1 = by_mid + bh // 2
        # Soft glow behind central peaks
        if bh >= 40:
            draw_glow_disc(x0 + bar_w * 0.5, by_mid, bh * 0.35, (70, 200, 255), (20, 145, 255), halo_scale=2.2, halo_gain=0.14)
        # Crisp bar fill
        c_mix = min(1.0, bh / 72.0)
        br = int(35 + 150 * c_mix)
        bg = int(165 + 85 * c_mix)
        bb = 255
        draw_rect(x0, y0, x0 + bar_w, y1, br, bg, bb)

    # Subtle hairline separator above label
    draw_rect(180, 708, W - 180, 711, 22, 86, 128)

    # 4. Crisp Studio Label: "OwO R2 • STUDIO PRO"
    label = "OwO R2 • STUDIO PRO"
    scale = 7
    char_w = 5 * scale
    char_gap = 2 * scale
    total_text_w = len(label) * char_w + (len(label) - 1) * char_gap
    tx = (W - total_text_w) // 2
    ty = 752

    for ch in label:
        if ch == "•":
            draw_glow_disc(
                tx + char_w * 0.5,
                ty + 3.5 * scale,
                1.35 * scale,
                (170, 245, 255),
                (30, 195, 255),
                halo_scale=2.2,
                halo_gain=0.25,
            )
            tx += char_w + char_gap
            continue
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        r, g, b = (198, 242, 255)
        for row_i, row_str in enumerate(glyph):
            for col_i, bit in enumerate(row_str):
                if bit == "1":
                    px = tx + col_i * scale
                    py = ty + row_i * scale
                    draw_rect(px, py, px + scale - 1, py + scale - 1, r, g, b)
        tx += char_w + char_gap

    write_png_rgb(path, W, H, buf)


# =============================================================================
# 2. Scene Cleanup & Hyper-Realistic Cycles Materials (Blender 5.2)
# =============================================================================

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_bsdf(bsdf, name, val):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = val


def new_mat(name):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    return m, nt, bsdf


def make_materials():
    mats = {}

    # 1. CNC Bead-Blasted Matte-Black 6061-T6 Anodized Aluminum (True Space Black)
    m, nt, bsdf = new_mat("Alu_SpaceBlack_6061")
    set_bsdf(bsdf, "Base Color", (0.011, 0.012, 0.015, 1.0))
    set_bsdf(bsdf, "Metallic", 0.92)
    set_bsdf(bsdf, "Roughness", 0.30)
    set_bsdf(bsdf, "Specular IOR Level", 0.52)
    set_bsdf(bsdf, "Coat Weight", 0.05)
    set_bsdf(bsdf, "Coat Roughness", 0.34)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3400.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.016
    bump.inputs["Distance"].default_value = 0.00018
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.25
    ramp.inputs["From Max"].default_value = 0.75
    ramp.inputs["To Min"].default_value = 0.26
    ramp.inputs["To Max"].default_value = 0.34
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu_black"] = m

    # 2. Dark Anodized Switch Plate / Inner Recess Aluminum
    m, nt, bsdf = new_mat("Alu_DarkPlate")
    set_bsdf(bsdf, "Base Color", (0.007, 0.008, 0.010, 1.0))
    set_bsdf(bsdf, "Metallic", 0.90)
    set_bsdf(bsdf, "Roughness", 0.36)
    mats["alu_plate"] = m

    # 3. Satin-Brushed C36000 Brass Weighted Base Plinth (rich warm machined champagne brass)
    m, nt, bsdf = new_mat("Brass_Satin_C36000")
    set_bsdf(bsdf, "Base Color", (0.64, 0.44, 0.16, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.22)
    set_bsdf(bsdf, "Anisotropic", 0.40)
    set_bsdf(bsdf, "Specular IOR Level", 0.65)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (12.0, 12.0, 460.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 28.0
    noise.inputs["Detail"].default_value = 8.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.020
    bump.inputs["Distance"].default_value = 0.00018
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.30
    rmap.inputs["From Max"].default_value = 0.70
    rmap.inputs["To Min"].default_value = 0.18
    rmap.inputs["To Max"].default_value = 0.26
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["brass"] = m

    # 4. Smoky Polycarbonate Diffuser Rim (Outer Translucent Dark-Smoke Frosted PC w/ Cyan-Indigo Glow)
    m, nt, bsdf = new_mat("Diffuser_SmokyPC_Outer")
    set_bsdf(bsdf, "Base Color", (0.025, 0.065, 0.11, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.28)
    set_bsdf(bsdf, "IOR", 1.58)
    set_bsdf(bsdf, "Transmission Weight", 0.55)
    set_bsdf(bsdf, "Coat Weight", 0.50)
    set_bsdf(bsdf, "Coat Roughness", 0.07)
    set_bsdf(bsdf, "Emission Color", (0.06, 0.52, 1.0, 1.0))
    set_bsdf(bsdf, "Emission Strength", 1.45)
    mats["diffuser_outer"] = m

    # 5. Internal Cyan-Indigo Addressable RGB LED Core (inside Diffuser Rim)
    m, nt, bsdf = new_mat("Diffuser_LED_Core")
    set_bsdf(bsdf, "Base Color", (0.04, 0.42, 0.90, 1.0))
    set_bsdf(bsdf, "Emission Color", (0.08, 0.62, 1.0, 1.0))
    set_bsdf(bsdf, "Emission Strength", 9.5)
    mats["diffuser_core"] = m

    # 6. Per-Key Subtle Cyan-White Underglow Strip (under XDA PBT Keycaps)
    m, nt, bsdf = new_mat("Key_Underglow_LED")
    set_bsdf(bsdf, "Base Color", (0.28, 0.80, 1.0, 1.0))
    set_bsdf(bsdf, "Emission Color", (0.34, 0.88, 1.0, 1.0))
    set_bsdf(bsdf, "Emission Strength", 11.5)
    mats["key_led"] = m

    # 7. Matte-Black XDA PBT Keycaps (deep stealth tactile PBT)
    m, nt, bsdf = new_mat("Keycap_XDA_PBT")
    set_bsdf(bsdf, "Base Color", (0.011, 0.012, 0.014, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.48)
    set_bsdf(bsdf, "Specular IOR Level", 0.34)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2400.0
    noise.inputs["Detail"].default_value = 5.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.028
    bump.inputs["Distance"].default_value = 0.00022
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["keycap_pbt"] = m

    # 8. Silicone Desk Foot Ring (dark matte elastomer)
    m, nt, bsdf = new_mat("Silicone_Foot")
    set_bsdf(bsdf, "Base Color", (0.012, 0.013, 0.015, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.78)
    set_bsdf(bsdf, "Specular IOR Level", 0.22)
    mats["silicone"] = m

    # 9. Hard 24k Gold Mill-Max 829 Pogo Pins & Target Pads
    m, nt, bsdf = new_mat("Gold_MillMax_829")
    set_bsdf(bsdf, "Base Color", (0.96, 0.75, 0.24, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.11)
    set_bsdf(bsdf, "Specular IOR Level", 0.72)
    mats["gold"] = m

    # 10. Nickel-Plated N52 Neodymium Magnets
    m, nt, bsdf = new_mat("Nickel_N52_Magnet")
    set_bsdf(bsdf, "Base Color", (0.76, 0.78, 0.82, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.16)
    set_bsdf(bsdf, "Specular IOR Level", 0.65)
    mats["nickel"] = m

    # 11. Brushed Stainless USB-C Receptacle Shell
    m, nt, bsdf = new_mat("Stainless_USBC")
    set_bsdf(bsdf, "Base Color", (0.60, 0.63, 0.67, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.25)
    set_bsdf(bsdf, "Specular IOR Level", 0.60)
    mats["stainless"] = m

    # 12. Matte Black LCP Insulator / Switch Housing
    m, nt, bsdf = new_mat("Black_LCP")
    set_bsdf(bsdf, "Base Color", (0.011, 0.012, 0.014, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.44)
    set_bsdf(bsdf, "Specular IOR Level", 0.34)
    mats["lcp_black"] = m

    # 13. Edge-to-Edge Flush Glossy Dark Optical Cover Glass (AR-coated, crisp dark glass)
    m, nt, bsdf = new_mat("Optical_Cover_Glass")
    set_bsdf(bsdf, "Base Color", (0.0012, 0.0016, 0.0024, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.025)
    set_bsdf(bsdf, "Specular IOR Level", 0.22)
    set_bsdf(bsdf, "Coat Weight", 0.42)
    set_bsdf(bsdf, "Coat Roughness", 0.018)
    mats["cover_glass"] = m

    # 14. Emissive 2.41" 600x450 BOE AMOLED Active Surface (Pure #000000 black + vivid cyan/white)
    m, nt, bsdf = new_mat("AMOLED_Emissive")
    set_bsdf(bsdf, "Base Color", (0.0, 0.0, 0.0, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.03)
    set_bsdf(bsdf, "Specular IOR Level", 0.14)
    set_bsdf(bsdf, "Coat Weight", 0.24)
    set_bsdf(bsdf, "Coat Roughness", 0.022)
    set_bsdf(bsdf, "Emission Strength", 3.6)

    img = bpy.data.images.load(AMOLED_TEX_PATH, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = img
    tex_node.interpolation = "Linear"
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
    mats["amoled_screen"] = m

    # 15. Deep Matte-Black Acoustic Mesh Void
    m, nt, bsdf = new_mat("Acoustic_Mesh_Void")
    set_bsdf(bsdf, "Base Color", (0.001, 0.001, 0.0012, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.96)
    set_bsdf(bsdf, "Specular IOR Level", 0.02)
    mats["acoustic_mesh"] = m

    # 16. Black-Oxide Micro-Torx Fasteners
    m, nt, bsdf = new_mat("Black_Oxide_Screw")
    set_bsdf(bsdf, "Base Color", (0.042, 0.045, 0.052, 1.0))
    set_bsdf(bsdf, "Metallic", 0.92)
    set_bsdf(bsdf, "Roughness", 0.28)
    mats["screw"] = m

    # 17. Braided Matte-Black Woven Nylon USB-C Cable
    m, nt, bsdf = new_mat("Cable_Braided_Nylon")
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.66)
    set_bsdf(bsdf, "Specular IOR Level", 0.24)
    set_bsdf(bsdf, "Sheen Weight", 0.08)
    set_bsdf(bsdf, "Sheen Roughness", 0.55)
    set_bsdf(bsdf, "Sheen Tint", (0.04, 0.045, 0.055, 1.0))

    tc = nt.nodes.new("ShaderNodeTexCoord")
    map1 = nt.nodes.new("ShaderNodeMapping")
    map1.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(42.0))
    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type = "BANDS"
    w1.bands_direction = "DIAGONAL"
    w1.inputs["Scale"].default_value = 210.0
    w1.inputs["Distortion"].default_value = 0.5

    map2 = nt.nodes.new("ShaderNodeMapping")
    map2.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-42.0))
    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.wave_type = "BANDS"
    w2.bands_direction = "DIAGONAL"
    w2.inputs["Scale"].default_value = 210.0
    w2.inputs["Distortion"].default_value = 0.5

    mix_w = nt.nodes.new("ShaderNodeMix")
    mix_w.data_type = "FLOAT"
    mix_w.inputs["Factor"].default_value = 0.5

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.20
    cr.color_ramp.elements[0].color = (0.005, 0.0055, 0.0065, 1.0)
    cr.color_ramp.elements[1].position = 0.80
    cr.color_ramp.elements[1].color = (0.017, 0.019, 0.022, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.00050

    nt.links.new(tc.outputs["Object"], map1.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], map2.inputs["Vector"])
    nt.links.new(map1.outputs["Vector"], w1.inputs["Vector"])
    nt.links.new(map2.outputs["Vector"], w2.inputs["Vector"])
    nt.links.new(w1.outputs["Fac"], mix_w.inputs["A"])
    nt.links.new(w2.outputs["Fac"], mix_w.inputs["B"])
    nt.links.new(mix_w.outputs["Result"], cr.inputs["Fac"])
    nt.links.new(mix_w.outputs["Result"], bump.inputs["Height"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["cable_braid"] = m

    # 18. Matte TPE Strain Relief Collar
    m, nt, bsdf = new_mat("Cable_TPE_Matte")
    set_bsdf(bsdf, "Base Color", (0.009, 0.010, 0.012, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.68)
    set_bsdf(bsdf, "Specular IOR Level", 0.20)
    mats["cable_tpe"] = m

    # 19. Dark Charcoal Woven Wool-Felt Desk Mat (authentic Grovemade/Apple dark charcoal felt!)
    m, nt, bsdf = new_mat("DeskMat_Charcoal_Felt")
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.92)
    set_bsdf(bsdf, "Specular IOR Level", 0.08)
    set_bsdf(bsdf, "Sheen Weight", 0.14)
    set_bsdf(bsdf, "Sheen Roughness", 0.65)
    set_bsdf(bsdf, "Sheen Tint", (0.032, 0.035, 0.042, 1.0))

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Heather charcoal wool mottling
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 95.0
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.78
    # Fine wool-felt fiber grain (clearly visible in close-up macro/product focus!)
    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 780.0
    n_micro.inputs["Detail"].default_value = 12.0
    n_micro.inputs["Roughness"].default_value = 0.82
    # Subtle woven warp/weft structure
    wx = nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type = "BANDS"
    wx.bands_direction = "X"
    wx.inputs["Scale"].default_value = 95.0
    wx.inputs["Distortion"].default_value = 4.2
    wy = nt.nodes.new("ShaderNodeTexWave")
    wy.wave_type = "BANDS"
    wy.bands_direction = "Y"
    wy.inputs["Scale"].default_value = 95.0
    wy.inputs["Distortion"].default_value = 4.2

    mix_weave = nt.nodes.new("ShaderNodeMix")
    mix_weave.data_type = "FLOAT"
    mix_weave.inputs["Factor"].default_value = 0.5
    mix_felt = nt.nodes.new("ShaderNodeMix")
    mix_felt.data_type = "FLOAT"
    mix_felt.inputs["Factor"].default_value = 0.62

    mix_col_fac = nt.nodes.new("ShaderNodeMix")
    mix_col_fac.data_type = "FLOAT"
    mix_col_fac.inputs["Factor"].default_value = 0.48

    cr_felt = nt.nodes.new("ShaderNodeValToRGB")
    cr_felt.color_ramp.elements[0].position = 0.25
    cr_felt.color_ramp.elements[0].color = (0.011, 0.012, 0.015, 1.0)
    cr_felt.color_ramp.elements[1].position = 0.78
    cr_felt.color_ramp.elements[1].color = (0.032, 0.034, 0.040, 1.0)

    bump_felt = nt.nodes.new("ShaderNodeBump")
    bump_felt.inputs["Strength"].default_value = 0.28
    bump_felt.inputs["Distance"].default_value = 0.00075

    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], wx.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], wy.inputs["Vector"])
    nt.links.new(wx.outputs["Fac"], mix_weave.inputs["A"])
    nt.links.new(wy.outputs["Fac"], mix_weave.inputs["B"])
    nt.links.new(mix_weave.outputs["Result"], mix_felt.inputs["A"])
    nt.links.new(n_micro.outputs["Fac"], mix_felt.inputs["B"])
    nt.links.new(n_macro.outputs["Fac"], mix_col_fac.inputs["A"])
    nt.links.new(n_micro.outputs["Fac"], mix_col_fac.inputs["B"])
    nt.links.new(mix_col_fac.outputs["Result"], cr_felt.inputs["Fac"])
    nt.links.new(cr_felt.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(mix_felt.outputs["Result"], bump_felt.inputs["Height"])
    nt.links.new(bump_felt.outputs["Normal"], bsdf.inputs["Normal"])
    mats["desk_felt"] = m

    # 20. Dark American Walnut Wood Desktop (rich oiled espresso-walnut in soft background bokeh)
    m, nt, bsdf = new_mat("Desk_Dark_Walnut")
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.32)
    set_bsdf(bsdf, "Specular IOR Level", 0.38)
    set_bsdf(bsdf, "Coat Weight", 0.26)
    set_bsdf(bsdf, "Coat Roughness", 0.24)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.6, 13.5, 4.0)
    w_grain = nt.nodes.new("ShaderNodeTexWave")
    w_grain.wave_type = "BANDS"
    w_grain.bands_direction = "Y"
    w_grain.wave_profile = "SIN"
    w_grain.inputs["Scale"].default_value = 4.4
    w_grain.inputs["Distortion"].default_value = 6.5
    w_grain.inputs["Detail"].default_value = 7.0
    w_grain.inputs["Detail Scale"].default_value = 2.4

    n_pore = nt.nodes.new("ShaderNodeTexNoise")
    n_pore.inputs["Scale"].default_value = 220.0
    n_pore.inputs["Detail"].default_value = 8.0

    cr_wood = nt.nodes.new("ShaderNodeValToRGB")
    cr_wood.color_ramp.elements[0].position = 0.20
    cr_wood.color_ramp.elements[0].color = (0.016, 0.008, 0.004, 1.0)
    e_mid = cr_wood.color_ramp.elements.new(0.55)
    e_mid.color = (0.044, 0.021, 0.010, 1.0)
    cr_wood.color_ramp.elements[2].position = 0.88
    cr_wood.color_ramp.elements[2].color = (0.072, 0.036, 0.017, 1.0)

    bump_w = nt.nodes.new("ShaderNodeBump")
    bump_w.inputs["Strength"].default_value = 0.05
    bump_w.inputs["Distance"].default_value = 0.00035

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], w_grain.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n_pore.inputs["Vector"])
    nt.links.new(w_grain.outputs["Fac"], cr_wood.inputs["Fac"])
    nt.links.new(cr_wood.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(n_pore.outputs["Fac"], bump_w.inputs["Height"])
    nt.links.new(bump_w.outputs["Normal"], bsdf.inputs["Normal"])
    mats["desk_walnut"] = m

    # 21. Warm Dark Architectural Studio Wall Backdrop
    m, nt, bsdf = new_mat("Studio_Wall_Backdrop")
    set_bsdf(bsdf, "Base Color", (0.008, 0.009, 0.012, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.94)
    set_bsdf(bsdf, "Specular IOR Level", 0.04)
    mats["studio_wall"] = m

    return mats


# =============================================================================
# 3. Clean BMesh & CNC Feature Builders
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
    # Remove prior Bevel/WeightedNormal modifiers to prevent stacking
    for m in list(obj.modifiers):
        if m.type in ("BEVEL", "WEIGHTED_NORMAL"):
            obj.modifiers.remove(m)
    if bevel_width > 0.0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_width
        bev.segments = bevel_segs
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(angle_deg)
        bev.use_clamp_overlap = True
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    wn.weight = 100
    es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.use_edge_angle = True
    es.split_angle = math.radians(28.0)
    return obj


def bake_outer_bevel(obj, bevel_mm, segs=3, angle_deg=24.0):
    """Apply outer CNC bevel into the mesh BEFORE boolean cutouts so flat pocket walls never pinch."""
    bpy.context.view_layer.update()
    for m in list(obj.modifiers):
        if m.type in ("BEVEL", "WEIGHTED_NORMAL"):
            obj.modifiers.remove(m)
    bev = obj.modifiers.new("OuterBevel", "BEVEL")
    bev.width = bevel_mm * MM
    bev.segments = segs
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(angle_deg)
    bev.use_clamp_overlap = True
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=bev.name)
    for p in obj.data.polygons:
        p.use_smooth = True
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    wn.weight = 100
    es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.use_edge_angle = True
    es.split_angle = math.radians(28.0)


def apply_boolean_cut(target_obj, cutter_obj):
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


def create_box(name, size_mm, center_mm=(0, 0, 0), mat=None, parent=None, bevel_mm=0.0, segs=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_mm
    cx, cy, cz = center_mm
    for v in bm.verts:
        v.co.x = (v.co.x * sx + cx) * MM
        v.co.y = (v.co.y * sy + cy) * MM
        v.co.z = (v.co.z * sz + cz) * MM
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    finalize_mesh(obj, mat, bevel_width=bevel_mm * MM, bevel_segs=segs)
    return obj


def create_cylinder(
    name,
    radius_mm,
    depth_mm,
    location_mm=(0, 0, 0),
    rotation_deg=(0, 0, 0),
    verts=36,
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


def create_stadium_extrusion_y(name, w_mm, h_mm, depth_y_mm, center_mm, mat=None, parent=None, segs=12, bevel_mm=0.0):
    """Create a horizontal stadium (pill-shaped) extrusion along Y (for USB-C cutouts & shells)."""
    bm = bmesh.new()
    r = h_mm * 0.5
    half_straight = max(0.0, w_mm * 0.5 - r)
    pts = []
    # Right semicircle
    for i in range(segs + 1):
        a = -math.pi * 0.5 + math.pi * (i / segs)
        pts.append((half_straight + math.cos(a) * r, math.sin(a) * r))
    # Left semicircle
    for i in range(segs + 1):
        a = math.pi * 0.5 + math.pi * (i / segs)
        pts.append((-half_straight + math.cos(a) * r, math.sin(a) * r))

    cx, cy, cz = center_mm
    y0, y1 = cy - depth_y_mm * 0.5, cy + depth_y_mm * 0.5
    ring0 = [bm.verts.new(((cx + x) * MM, y0 * MM, (cz + z) * MM)) for (x, z) in pts]
    ring1 = [bm.verts.new(((cx + x) * MM, y1 * MM, (cz + z) * MM)) for (x, z) in pts]
    n = len(pts)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((ring0[i], ring0[ni], ring1[ni], ring1[i]))
    bm.faces.new(list(reversed(ring0)))
    bm.faces.new(ring1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    finalize_mesh(obj, mat, bevel_width=bevel_mm * MM, bevel_segs=2)
    return obj


def build_usbc_port(prefix, center_mm, facing_sign_y, host_shell, mats, parent):
    """
    Build a realistic recessed CNC USB-C port on a +Y or -Y aluminum face:
      - Boolean stadium chamfered cutout in host_shell
      - Brushed stainless outer USB-C receptacle shell (8.94 x 3.16 mm)
      - Dark interior cavity + center LCP tongue + gold contact pins
    """
    cx, cy, cz = center_mm
    # Cutout cavity in host shell
    cutter = create_stadium_extrusion_y(
        f"{prefix}_Cutter",
        w_mm=9.45,
        h_mm=3.65,
        depth_y_mm=7.5,
        center_mm=(cx, cy - facing_sign_y * 2.4, cz),
        mat=None,
        parent=parent,
    )
    apply_boolean_cut(host_shell, cutter)

    # Stainless outer shell ring (hollowed via boolean)
    shell = create_stadium_extrusion_y(
        f"{prefix}_StainlessShell",
        w_mm=8.94,
        h_mm=3.16,
        depth_y_mm=5.2,
        center_mm=(cx, cy - facing_sign_y * 2.8, cz),
        mat=mats["stainless"],
        parent=parent,
        bevel_mm=0.10,
    )
    inner_cut = create_stadium_extrusion_y(
        f"{prefix}_ShellInnerCut",
        w_mm=8.24,
        h_mm=2.46,
        depth_y_mm=6.2,
        center_mm=(cx, cy - facing_sign_y * 2.5, cz),
        mat=None,
        parent=parent,
    )
    apply_boolean_cut(shell, inner_cut)

    # Dark cavity backstop
    create_stadium_extrusion_y(
        f"{prefix}_BackVoid",
        w_mm=8.20,
        h_mm=2.42,
        depth_y_mm=0.6,
        center_mm=(cx, cy - facing_sign_y * 5.0, cz),
        mat=mats["acoustic_mesh"],
        parent=parent,
    )

    # Center black LCP tongue + micro gold contact stripe
    create_box(
        f"{prefix}_Tongue",
        size_mm=(6.6, 3.8, 0.72),
        center_mm=(cx, cy - facing_sign_y * 3.1, cz),
        mat=mats["lcp_black"],
        parent=parent,
        bevel_mm=0.06,
    )
    create_box(
        f"{prefix}_GoldContacts",
        size_mm=(5.8, 2.2, 0.80),
        center_mm=(cx, cy - facing_sign_y * 2.6, cz),
        mat=mats["gold"],
        parent=parent,
    )


# =============================================================================
# 4. Detachable OwO Pad (75.0 W x 56.6 D x 20.0 H mm, 28.2 mm XDA Top)
# =============================================================================

def create_xda_keycap(name, center_xy_mm, z_bot_mm, z_rim_mm, dish_depth_mm, mat, parent, has_homing_bar=False):
    """
    Build a high-precision sculpted matte-black XDA PBT keycap:
      - Base: 18.1 x 18.1 mm rounded square (R = 2.0 mm) at z_bot_mm
      - Smooth tapered walls rising to 13.4 x 13.4 mm rounded top rim at z_rim_mm (28.20 mm)
      - Smooth spherical concave top dish dipping exactly to z_rim_mm - dish_depth_mm (27.66 mm)
        at center so MediumRightHand fingertips kiss within <0.25 mm with zero penetration!
    """
    bm = bmesh.new()
    cx, cy = center_xy_mm
    base_w = 18.1
    top_w = 13.4
    n_rings = 7
    segs_corner = 6

    # Side wall profile from base to top rim (slight ergonomic pillow curve)
    rings = []
    for ri in range(n_rings + 1):
        t = ri / n_rings
        # Smooth ease-out taper
        ease = t ** 0.88
        w = base_w + (top_w - base_w) * ease
        r = 1.9 + 0.55 * ease
        z = z_bot_mm + (z_rim_mm - z_bot_mm) * t
        if ri == n_rings:
            # Slight lip rounding inset
            w -= 0.45
            z = z_rim_mm
        pts = make_rounded_rect_loop(w, w, r, segs=segs_corner)
        ring = [bm.verts.new(((cx + x) * MM, (cy + y) * MM, z * MM)) for (x, y) in pts]
        rings.append(ring)

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    # Concentric concave spherical dish rings inside top rim -> exact dish center at z_rim - dish_depth
    dish_radii = [0.78, 0.52, 0.26]
    prev_ring = rings[-1]
    max_rad = (top_w - 0.45) * 0.5
    for frac in dish_radii:
        w = (top_w - 0.45) * frac
        r = max(0.35, 2.45 * frac)
        pts = make_rounded_rect_loop(w, w, r, segs=segs_corner)
        ring = []
        for x, y in pts:
            d_norm = min(1.0, math.hypot(x, y) / max_rad)
            # Smooth quadratic dish: 0 at rim, dish_depth at center
            dz = dish_depth_mm * (1.0 - d_norm * d_norm)
            ring.append(bm.verts.new(((cx + x) * MM, (cy + y) * MM, (z_rim_mm - dz) * MM)))
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], ring[ni], ring[i]))
        prev_ring = ring

    # Center vertex of spherical dish
    center_v = bm.verts.new((cx * MM, cy * MM, (z_rim_mm - dish_depth_mm) * MM))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], center_v))

    # Bottom cap
    bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    finalize_mesh(obj, mat, bevel_width=0.0, smooth=True)

    if has_homing_bar:
        # Subtle molded tactile homing bar near front edge of center key dish (out of fingertip center)
        create_box(
            f"{name}_HomingBar",
            size_mm=(3.6, 0.55, 0.28),
            center_mm=(cx, cy - 4.0, z_rim_mm - 0.24),
            mat=mat,
            parent=parent,
            bevel_mm=0.08,
        )

    return obj


def build_owo_pad(mats):
    """
    Build the detachable OwO Pad (75.0 W x 56.6 D x 20.0 H mm) in local coordinates
    centered at (0, 0) in XY so rear face is at Y_local = +28.30 mm, front at -28.30 mm.
    """
    pad_root = bpy.data.objects.new("OwO_Pad_Root", None)
    bpy.context.collection.objects.link(pad_root)

    W_PAD = 75.0
    D_PAD = 56.6
    R_PAD = 4.2
    KEY_Y = -2.0  # Key row center in Pad local Y

    # 1. Silicone desk foot ring (Z = 0.0..1.0 mm)
    create_rounded_slab(
        "Pad_SiliconeFoot",
        W_PAD - 5.2,
        D_PAD - 5.2,
        0.0,
        1.05,
        r=3.4,
        mat=mats["silicone"],
        parent=pad_root,
        bevel_mm=0.18,
    )

    # 2. Satin-Brass Weighted Base Plinth (3.5 mm: Z = 1.0..4.5 mm)
    create_rounded_slab(
        "Pad_BrassPlinth",
        W_PAD,
        D_PAD,
        1.0,
        4.5,
        r=R_PAD,
        top_inset=0.35,
        bot_inset=0.40,
        mat=mats["brass"],
        parent=pad_root,
        bevel_mm=0.16,
    )

    # 3. Smoky Polycarbonate RGB Diffuser Rim (2.2 mm: Z = 4.5..6.7 mm)
    create_rounded_slab(
        "Pad_DiffuserCore",
        W_PAD - 2.6,
        D_PAD - 2.6,
        4.75,
        6.45,
        r=R_PAD - 1.0,
        mat=mats["diffuser_core"],
        parent=pad_root,
        bevel_mm=0.10,
    )
    create_rounded_slab(
        "Pad_DiffuserOuter",
        W_PAD - 0.6,
        D_PAD - 0.6,
        4.48,
        6.72,
        r=R_PAD - 0.25,
        mat=mats["diffuser_outer"],
        parent=pad_root,
        bevel_mm=0.14,
    )

    # 4. CNC Bead-Blasted Matte-Black 6061 Aluminum Shell (13.3 mm: Z = 6.7..20.0 mm)
    pad_shell = create_rounded_slab(
        "Pad_AluShell",
        W_PAD,
        D_PAD,
        6.7,
        20.0,
        r=R_PAD,
        top_inset=0.80,
        bot_inset=0.30,
        mat=mats["alu_black"],
        parent=pad_root,
        bevel_mm=0.0,
    )
    bake_outer_bevel(pad_shell, bevel_mm=0.22, segs=3, angle_deg=26.0)

    # Cut recessed top switch well (59.8 x 21.6 mm, depth 4.6 mm)
    well_cutter = create_rounded_slab(
        "Pad_SwitchWellCutter",
        59.8,
        21.6,
        15.4,
        22.5,
        r=2.2,
        center_xy=(0.0, KEY_Y),
        mat=None,
        parent=pad_root,
        bevel_mm=0.0,
    )
    apply_boolean_cut(pad_shell, well_cutter)

    # Dark anodized switch plate inside well
    create_rounded_slab(
        "Pad_SwitchPlate",
        59.4,
        21.2,
        15.2,
        16.4,
        r=2.0,
        center_xy=(0.0, KEY_Y),
        mat=mats["alu_plate"],
        parent=pad_root,
        bevel_mm=0.08,
    )

    # 5. 3x MX Switches + Subtle Per-Key Cyan-White Underglow + XDA PBT Keycaps
    # Exact 19.05 mm pitch, top rim 28.20 mm, spherical dish center 27.66 mm
    keycap_objs = []
    for idx, kx in enumerate((-19.05, 0.0, 19.05), start=1):
        # Switch upper housing
        create_box(
            f"Pad_MXSwitch_{idx}",
            size_mm=(14.0, 14.0, 4.4),
            center_mm=(kx, KEY_Y, 18.4),
            mat=mats["lcp_black"],
            parent=pad_root,
            bevel_mm=0.18,
        )
        # Subtle per-key cyan-white LED diffuser ring tucked around switch skirt
        create_box(
            f"Pad_KeyLED_{idx}",
            size_mm=(14.8, 14.8, 0.85),
            center_mm=(kx, KEY_Y, 16.95),
            mat=mats["key_led"],
            parent=pad_root,
            bevel_mm=0.14,
        )
        # Matte-black XDA PBT Keycap (base Z = 19.6 mm, rim Z = 28.20 mm, dish center Z = 27.66 mm)
        kc = create_xda_keycap(
            f"Pad_Keycap_{idx}",
            center_xy_mm=(kx, KEY_Y),
            z_bot_mm=19.60,
            z_rim_mm=28.20,
            dish_depth_mm=0.54,
            mat=mats["keycap_pbt"],
            parent=pad_root,
            has_homing_bar=(idx == 2),
        )
        keycap_objs.append(kc)

    # 6. Rear Dock Face Features (Y_local = +28.30 mm)
    REAR_Y = D_PAD * 0.5  # +28.30 mm

    # Recessed alignment groove receiving Terminal's 1.0 mm CNC alignment lip
    groove_cut = create_box(
        "Pad_AlignGrooveCut",
        size_mm=(31.6, 2.4, 1.65),
        center_mm=(0.0, REAR_Y - 0.1, 10.75),
        mat=None,
        parent=pad_root,
    )
    apply_boolean_cut(pad_shell, groove_cut)

    # Flush LCP carrier bezel + 4x Gold Mill-Max target pads (2.54 mm pitch, Z = 15.6 mm)
    pogo_cut = create_box(
        "Pad_TargetBezelCut",
        size_mm=(12.2, 1.4, 3.2),
        center_mm=(0.0, REAR_Y - 0.15, 15.6),
        mat=None,
        parent=pad_root,
    )
    apply_boolean_cut(pad_shell, pogo_cut)
    create_box(
        "Pad_TargetLCPCarrier",
        size_mm=(12.0, 0.9, 3.0),
        center_mm=(0.0, REAR_Y - 0.42, 15.6),
        mat=mats["lcp_black"],
        parent=pad_root,
        bevel_mm=0.08,
    )
    for i, px in enumerate((-3.81, -1.27, 1.27, 3.81), start=1):
        create_cylinder(
            f"Pad_GoldTargetPad_{i}",
            radius_mm=0.82,
            depth_mm=0.50,
            location_mm=(px, REAR_Y - 0.12, 15.6),
            rotation_deg=(90.0, 0.0, 0.0),
            verts=32,
            mat=mats["gold"],
            parent=pad_root,
            bevel_mm=0.06,
        )

    # 2x Flush Nickel N52 Magnets (X = ±22.0 mm, Z = 15.6 mm)
    for side, mx in (("L", -22.0), ("R", 22.0)):
        mag_cut = create_cylinder(
            f"Pad_MagCut_{side}",
            radius_mm=3.20,
            depth_mm=1.6,
            location_mm=(mx, REAR_Y - 0.25, 15.6),
            rotation_deg=(90.0, 0.0, 0.0),
            verts=36,
            mat=None,
            parent=pad_root,
        )
        apply_boolean_cut(pad_shell, mag_cut)
        create_cylinder(
            f"Pad_N52Magnet_{side}",
            radius_mm=3.00,
            depth_mm=1.0,
            location_mm=(mx, REAR_Y - 0.42, 15.6),
            rotation_deg=(90.0, 0.0, 0.0),
            verts=36,
            mat=mats["nickel"],
            parent=pad_root,
            bevel_mm=0.10,
        )

    # Standalone Rear USB-C Port (X = -24.0 mm, Z = 9.4 mm, clears alignment lip cleanly!)
    build_usbc_port(
        "Pad_USBC",
        center_mm=(-24.0, REAR_Y, 9.4),
        facing_sign_y=+1.0,
        host_shell=pad_shell,
        mats=mats,
        parent=pad_root,
    )

    return pad_root, pad_shell, keycap_objs


# =============================================================================
# 5. OwO Terminal R2: "Slim Flatscreen Studio Pedestal Pro"
# =============================================================================

def create_stepped_base_alu(name, mat, parent):
    """
    Build the 3-axis CNC Stepped Full-Bass Aluminum Upper Chassis:
      - Footprint: 78.0 W x 82.0 D mm (Y in [0.0, +82.0]), corner radius R = 4.5 mm
      - Base start Z = 8.5 mm (sits cleanly atop 2.5 mm smoky PC Diffuser Rim)
      - Front 16.0 mm dock nose (Y = 0.0..16.0 mm): exact 20.0 mm top height (flushes w/ OwO Pad)
      - Sharp chamfered riser (Y = 16.0..24.0 mm): climbs cleanly 20.0 -> 36.0 mm (63.4 deg)
      - Rear Full-Bass acoustic deck (Y = 24.0..82.0 mm): exact 36.0 mm top height!
    Built via exact boolean intersection of a clean Y-Z stepped profile extrusion with
    the 78.0 x 82.0 mm rounded footprint so all 4 vertical corners have flawless R = 4.5 mm fillets!
    """
    # Step 1: Full-height rounded footprint slab (78.0 x 82.0 mm, Z = 8.5..36.0 mm)
    base_obj = create_rounded_slab(
        name,
        78.0,
        82.0,
        8.5,
        36.0,
        r=4.5,
        top_inset=0.0,
        bot_inset=0.28,
        center_xy=(0.0, 41.0),
        mat=mat,
        parent=parent,
        bevel_mm=0.0,
        segs=8,
    )

    # Step 2: Cut the front stepped terrace out of the top-front corner (Y = -2..24, Z = 20..38)
    # Profile in (Y, Z): (-2, 20.0) -> (16.0, 20.0) -> (24.0, 36.0) -> (24.0, 38.5) -> (-2, 38.5)
    bm = bmesh.new()
    prof_yz = [
        (-3.0, 20.0),
        (16.0, 20.0),
        (24.0, 36.0),
        (24.0, 39.0),
        (-3.0, 39.0),
    ]
    x_half = 44.0  # Wider than 78/2 = 39.0 mm
    r_left = [bm.verts.new((-x_half * MM, y * MM, z * MM)) for (y, z) in prof_yz]
    r_right = [bm.verts.new((+x_half * MM, y * MM, z * MM)) for (y, z) in prof_yz]
    n = len(prof_yz)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((r_left[i], r_left[ni], r_right[ni], r_right[i]))
    bm.faces.new(list(reversed(r_left)))
    bm.faces.new(r_right)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    cmesh = bpy.data.meshes.new("BaseStepCutter")
    bm.to_mesh(cmesh)
    bm.free()
    cutter = bpy.data.objects.new("BaseStepCutter", cmesh)
    bpy.context.collection.objects.link(cutter)
    cutter.parent = parent

    apply_boolean_cut(base_obj, cutter)
    # Bake crisp architectural 0.55 mm CNC micro-chamfer across all top & step edges BEFORE front/rear pocket cuts!
    bake_outer_bevel(base_obj, bevel_mm=0.55, segs=3, angle_deg=24.0)
    return base_obj


def build_swept_spine(mats, parent):
    """
    Build the 22.0 W x 7.5 mm thick chamfered CNC Space Black flat-bar stand spine:
      - Sweeps gracefully from the 36.0 mm rear deck (Y = 59.5 mm, Z = 35.2 mm)
        upward-forward at ~20.5 deg into the rear center of the floating 9.5 mm display head
        (Y = 45.6 mm, Z = 72.8 mm).
      - Straight-shot internal static QSPI FPC run: ~40.1 mm (38-42 mm spec).
      - Flush anodized rear FPC channel cover plate + 2x recessed M1.6 black-oxide Torx screws.
    """
    p_bot = Vector((0.0, 59.5, 34.8))
    p_top = Vector((0.0, 45.8, 71.1))
    axis = p_top - p_bot
    length = axis.length  # ~40.46 mm
    mid = (p_bot + p_top) * 0.5
    # Normal pointing backward-upward along spine thickness (7.5 mm)
    u_axis = axis.normalized()
    n_thick = Vector((0.0, u_axis.z, -u_axis.y)).normalized()  # (+Y, +Z) rear-facing normal
    x_right = Vector((1.0, 0.0, 0.0))

    # Build oriented box mesh cleanly in local spine basis
    hw = 22.0 * 0.5
    ht = 7.5 * 0.5
    hl = length * 0.5

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        pos = mid + x_right * (v.co.x * 2.0 * hw) + n_thick * (v.co.y * 2.0 * ht) + u_axis * (v.co.z * 2.0 * hl)
        v.co = pos * MM
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Terminal_SweptSpine")
    bm.to_mesh(mesh)
    bm.free()
    spine = bpy.data.objects.new("Terminal_SweptSpine", mesh)
    bpy.context.collection.objects.link(spine)
    spine.parent = parent
    finalize_mesh(spine, mats["alu_black"], bevel_width=0.60 * MM, bevel_segs=3, smooth=True)

    # Flush machined rear FPC channel cover plate (11.6 x 30.0 mm) sitting subtly on rear face
    bm2 = bmesh.new()
    bmesh.ops.create_cube(bm2, size=1.0)
    cov_hw, cov_ht, cov_hl = 11.6 * 0.5, 0.35, 29.0 * 0.5
    cov_center = mid + n_thick * (ht + 0.08)
    for v in bm2.verts:
        pos = cov_center + x_right * (v.co.x * 2.0 * cov_hw) + n_thick * (v.co.y * 2.0 * cov_ht) + u_axis * (v.co.z * 2.0 * cov_hl)
        v.co = pos * MM
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    cmesh = bpy.data.meshes.new("Terminal_SpineFPCCover")
    bm2.to_mesh(cmesh)
    bm2.free()
    cover = bpy.data.objects.new("Terminal_SpineFPCCover", cmesh)
    bpy.context.collection.objects.link(cover)
    cover.parent = parent
    finalize_mesh(cover, mats["alu_plate"], bevel_width=0.12 * MM, bevel_segs=2, smooth=True)

    # Subtle machined base entry collar on top of 36.0 mm rear deck
    create_rounded_slab(
        "Terminal_SpineDeckCollar",
        25.4,
        11.2,
        35.6,
        36.55,
        r=2.0,
        top_inset=0.25,
        center_xy=(0.0, 58.9),
        mat=mats["alu_plate"],
        parent=parent,
        bevel_mm=0.14,
    )

    return spine, length


def build_floating_flatscreen(mats, parent):
    """
    Build the Razor-Thin Floating Flatscreen Head (66.0 W x 48.0 H x 9.5 mm THIN — pure 3-axis CNC!):
      - Tilted 16.0 deg upward around X axis
      - Center at (0.0, 41.0, 72.38) mm:
          * Lowest point (rear-bottom edge) at exact Z = 48.00 mm (12.0 mm air gap over 36.0 mm deck!)
          * Active 2.41" BOE B024JMV-N50-6DP0 AMOLED (48.96 x 36.72 mm) spans Z = 56.0..91.3 mm!
          * Flush edge-to-edge glossy dark optical cover glass (63.2 x 45.2 mm) inside crisp
            1.4 mm chamfered Space Black CNC aluminum perimeter rim, framing the laminated
            51.56 x 38.72 mm optical glass stack & 48.96 x 36.72 mm glowing AMOLED!
      - Zero buttons, zero knobs, pure flat 3-axis CNC rear backplate with hairline service seam.
    """
    TILT_DEG = 16.0
    tilt_rad = math.radians(TILT_DEG)

    # Exact center Z so rear-bottom edge sits at Z = 36.0 + 12.0 = 48.00 mm
    HEAD_W = 66.0
    HEAD_H = 48.0
    HEAD_T = 9.5
    dz_half = (HEAD_H * 0.5) * math.cos(tilt_rad) + (HEAD_T * 0.5) * math.sin(tilt_rad)  # 24.379 mm
    HEAD_Y = 41.0
    HEAD_Z = 48.0 + dz_half  # 72.379 mm

    head_root = bpy.data.objects.new("Terminal_DisplayHead_Root", None)
    bpy.context.collection.objects.link(head_root)
    head_root.parent = parent
    head_root.location = (0.0, HEAD_Y * MM, HEAD_Z * MM)
    # Local +Y = toward rear, Local -Y = front screen face, Local +Z = up along screen
    # Right-hand rule around +X: rotating -16 deg tilts local -Y normal UPWARD by 16 deg!
    head_root.rotation_euler = (-tilt_rad, 0.0, 0.0)

    # 1. Pure 3-Axis CNC Unibody Display Shell (66.0 W x 48.0 H x 9.5 mm)
    # Build in head_root local coords: X in [-33,+33], Z in [-24,+24], Y in [-4.75,+4.75]
    def create_vertical_rounded_plate(name, w, h, y0, y1, r, mat, bevel_mm=0.0, front_inset=0.0, back_inset=0.0):
        bm = bmesh.new()
        layers = []
        if front_inset > 0.0:
            layers.append((y0, w - 2 * front_inset, h - 2 * front_inset, max(0.5, r - front_inset)))
            layers.append((y0 + front_inset, w, h, r))
        else:
            layers.append((y0, w, h, r))
        if back_inset > 0.0:
            layers.append((y1 - back_inset, w, h, r))
            layers.append((y1, w - 2 * back_inset, h - 2 * back_inset, max(0.5, r - back_inset)))
        else:
            layers.append((y1, w, h, r))

        rings = []
        for ly, lw, lh, lr in layers:
            pts = make_rounded_rect_loop(lw, lh, lr, segs=8)
            ring = [bm.verts.new((x * MM, ly * MM, z * MM)) for (x, z) in pts]
            rings.append(ring)

        n = len(rings[0])
        for ri in range(len(rings) - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            for i in range(n):
                ni = (i + 1) % n
                bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
        bm.faces.new(rings[0])
        bm.faces.new(list(reversed(rings[-1])))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.parent = head_root
        finalize_mesh(obj, mat, bevel_width=bevel_mm * MM, bevel_segs=3, smooth=True, angle_deg=24.0)
        return obj

    head_shell = create_vertical_rounded_plate(
        "Display_AluShell_9p5mm",
        HEAD_W,
        HEAD_H,
        -HEAD_T * 0.5,
        +HEAD_T * 0.5,
        r=3.4,
        mat=mats["alu_black"],
        bevel_mm=0.32,
        front_inset=0.55,
        back_inset=0.65,
    )

    # Subtle front optical glass recess pocket (63.2 x 45.2 mm)
    glass_cut = create_vertical_rounded_plate(
        "Display_GlassPocketCut",
        63.2,
        45.2,
        -HEAD_T * 0.5 - 1.0,
        -HEAD_T * 0.5 + 0.85,
        r=2.5,
        mat=None,
    )
    apply_boolean_cut(head_shell, glass_cut)

    # 2. Flush Edge-to-Edge Glossy Dark Optical Cover Glass (63.0 x 45.0 mm, flush to front bezel!)
    create_vertical_rounded_plate(
        "Display_OpticalCoverGlass",
        63.0,
        45.0,
        -HEAD_T * 0.5 + 0.04,
        -HEAD_T * 0.5 + 0.80,
        r=2.45,
        mat=mats["cover_glass"],
        bevel_mm=0.06,
    )

    # Subtle BOE B024JMV-N50-6DP0 module glass optical frame datum (51.56 x 38.72 mm, hairline sheen step)
    create_vertical_rounded_plate(
        "Display_BOE_ModuleGlass_51p56x38p72",
        51.56,
        38.72,
        -HEAD_T * 0.5 + 0.02,
        -HEAD_T * 0.5 + 0.25,
        r=0.8,
        mat=mats["cover_glass"],
        bevel_mm=0.03,
    )

    # 3. Exact 2.41" 4:3 Active AMOLED Emitter Quad (48.96 x 36.72 mm, flush beneath AR cover glass)
    bm = bmesh.new()
    aw, ah = 48.96 * 0.5, 36.72 * 0.5
    fy = -HEAD_T * 0.5 + 0.005  # Razor flush in front of dark glass
    # Vertices facing -Y (front of device), UV upright: bottom-left (0,0) -> top-right (1,1)
    v0 = bm.verts.new((-aw * MM, fy * MM, -ah * MM))
    v1 = bm.verts.new((+aw * MM, fy * MM, -ah * MM))
    v2 = bm.verts.new((+aw * MM, fy * MM, +ah * MM))
    v3 = bm.verts.new((-aw * MM, fy * MM, +ah * MM))
    face = bm.faces.new((v0, v1, v2, v3))
    # Verify normal points toward -Y (front)
    if face.normal.y > 0:
        face.normal_flip()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uv_coords = {v0: (0.0, 0.0), v1: (1.0, 0.0), v2: (1.0, 1.0), v3: (0.0, 1.0)}
    for loop in face.loops:
        loop[uv_layer].uv = uv_coords[loop.vert]

    smesh = bpy.data.meshes.new("Display_AMOLED_Active_2p41")
    bm.to_mesh(smesh)
    bm.free()
    amoled_obj = bpy.data.objects.new("Display_AMOLED_Active_2p41", smesh)
    bpy.context.collection.objects.link(amoled_obj)
    amoled_obj.parent = head_root
    amoled_obj.data.materials.append(mats["amoled_screen"])

    # 4. Subtle Hairline Rear Service Backplate Seam (59.0 x 41.0 mm, pure flat 3-axis CNC back)
    create_vertical_rounded_plate(
        "Display_RearBackplateInset",
        58.8,
        40.8,
        +HEAD_T * 0.5 - 0.12,
        +HEAD_T * 0.5 + 0.04,
        r=2.0,
        mat=mats["alu_black"],
        bevel_mm=0.08,
    )

    # Rear spine mounting boss cleanly joining the 22 x 7.5 mm swept spine
    create_vertical_rounded_plate(
        "Display_SpineBoss",
        24.6,
        14.6,
        +HEAD_T * 0.5 - 0.3,
        +HEAD_T * 0.5 + 1.4,
        r=2.0,
        mat=mats["alu_plate"],
        bevel_mm=0.22,
    )

    return head_root, amoled_obj


def build_braided_usbc_cable(mats, parent):
    """
    Build a realistic braided matte-black USB-C cable plugged into the rear Host USB-C port
    (X = +16.0 mm, Y = +82.0 mm, Z = 13.5 mm), sweeping smoothly down onto the felt desk mat
    and trailing off the rear edge into out-of-focus bokeh!
    """
    PORT_X = 16.0
    PORT_Y = 82.0
    PORT_Z = 13.5

    # 1. Machined Space Black Anodized Aluminum USB-C Plug Housing (11.4 W x 6.2 H x 15.8 L mm)
    create_stadium_extrusion_y(
        "Cable_USBC_AluBoot",
        w_mm=11.4,
        h_mm=6.2,
        depth_y_mm=15.8,
        center_mm=(PORT_X, PORT_Y + 8.1, PORT_Z),
        mat=mats["alu_black"],
        parent=parent,
        segs=14,
        bevel_mm=0.35,
    )
    # Subtle stainless collar sliver peeking right at the receptacle seam
    create_stadium_extrusion_y(
        "Cable_USBC_MetalCollar",
        w_mm=8.4,
        h_mm=2.7,
        depth_y_mm=1.2,
        center_mm=(PORT_X, PORT_Y + 0.2, PORT_Z),
        mat=mats["stainless"],
        parent=parent,
        segs=10,
    )

    # 2. Ribbed Flexible Matte TPE Strain-Relief Boot (Y = 98.0..107.0 mm)
    create_cylinder(
        "Cable_StrainRelief_Core",
        radius_mm=2.65,
        depth_mm=9.2,
        location_mm=(PORT_X, PORT_Y + 20.2, PORT_Z),
        rotation_deg=(90.0, 0.0, 0.0),
        verts=28,
        mat=mats["cable_tpe"],
        parent=parent,
        bevel_mm=0.18,
    )
    for i, dy in enumerate((17.0, 19.2, 21.4, 23.6)):
        r = 3.05 - i * 0.14
        create_cylinder(
            f"Cable_StrainRib_{i}",
            radius_mm=r,
            depth_mm=1.0,
            location_mm=(PORT_X, PORT_Y + dy, PORT_Z),
            rotation_deg=(90.0, 0.0, 0.0),
            verts=28,
            mat=mats["cable_tpe"],
            parent=parent,
            bevel_mm=0.14,
        )

    # 3. Smoothly Sweeping Braided Matte-Black Cable (Ø4.2 mm, R = 2.1 mm resting on Z = 0 felt mat!)
    # Control points in mm: exits strain relief straight along +Y, drops gently onto Z = 2.15 mm felt mat,
    # curves naturally toward right-rear and exits off the felt mat onto the walnut desk!
    curve_data = bpy.data.curves.new("Cable_Braided_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 36
    curve_data.bevel_depth = 2.10 * MM  # Ø4.2 mm realistic braided USB-C cable
    curve_data.bevel_resolution = 10
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new("BEZIER")
    # Waypoints: (co_mm, handle_left_mm, handle_right_mm)
    pts = [
        ((PORT_X, PORT_Y + 24.0, PORT_Z), (PORT_X, PORT_Y + 14.0, PORT_Z), (PORT_X, PORT_Y + 38.0, PORT_Z)),
        ((PORT_X + 6.0, PORT_Y + 56.0, 3.8), (PORT_X + 1.0, PORT_Y + 42.0, 9.2), (PORT_X + 14.0, PORT_Y + 72.0, 2.15)),
        ((PORT_X + 42.0, PORT_Y + 92.0, 2.15), (PORT_X + 24.0, PORT_Y + 80.0, 2.15), (PORT_X + 66.0, PORT_Y + 106.0, 2.15)),
        ((PORT_X + 110.0, PORT_Y + 132.0, 2.15), (PORT_X + 86.0, PORT_Y + 118.0, 2.15), (PORT_X + 142.0, PORT_Y + 150.0, 2.15)),
        ((PORT_X + 195.0, PORT_Y + 195.0, -1.4), (PORT_X + 165.0, PORT_Y + 170.0, 1.8), (PORT_X + 240.0, PORT_Y + 235.0, -1.4)),
        ((PORT_X + 310.0, PORT_Y + 310.0, -1.4), (PORT_X + 270.0, PORT_Y + 265.0, -1.4), (PORT_X + 350.0, PORT_Y + 360.0, -1.4)),
    ]
    spline.bezier_points.add(len(pts) - 1)
    for bp, (co, hl, hr) in zip(spline.bezier_points, pts):
        bp.co = tuple(c * MM for c in co)
        bp.handle_left = tuple(c * MM for c in hl)
        bp.handle_right = tuple(c * MM for c in hr)
        bp.handle_left_type = "FREE"
        bp.handle_right_type = "FREE"

    cable_obj = bpy.data.objects.new("Cable_Braided_USBC", curve_data)
    bpy.context.collection.objects.link(cable_obj)
    cable_obj.parent = parent
    cable_obj.data.materials.append(mats["cable_braid"])
    return cable_obj


def build_owo_terminal_r2(mats):
    """Build OwO Terminal R2 ("Slim Flatscreen Studio Pedestal Pro")."""
    term_root = bpy.data.objects.new("OwO_Terminal_R2_Root", None)
    bpy.context.collection.objects.link(term_root)

    W_BASE = 78.0
    D_BASE = 82.0
    R_BASE = 4.5
    Y_CENTER = 41.0  # Y in [0.0, +82.0]

    # 1. Recessed Matte Silicone Desk Foot Ring (Z = 0.0..1.0 mm)
    create_rounded_slab(
        "Terminal_SiliconeFoot",
        W_BASE - 5.4,
        D_BASE - 5.4,
        0.0,
        1.05,
        r=3.6,
        center_xy=(0.0, Y_CENTER),
        mat=mats["silicone"],
        parent=term_root,
        bevel_mm=0.20,
    )

    # 2. Heavy 5.0 mm Satin-Brass Weighted Base Plinth (Z = 1.0..6.0 mm)
    create_rounded_slab(
        "Terminal_BrassPlinth_5mm",
        W_BASE,
        D_BASE,
        1.0,
        6.0,
        r=R_BASE,
        top_inset=0.45,
        bot_inset=0.50,
        center_xy=(0.0, Y_CENTER),
        mat=mats["brass"],
        parent=term_root,
        bevel_mm=0.18,
    )

    # 3. 2.5 mm Smoky Polycarbonate RGB Diffuser Rim (Z = 6.0..8.5 mm)
    create_rounded_slab(
        "Terminal_DiffuserCore",
        W_BASE - 2.8,
        D_BASE - 2.8,
        6.28,
        8.22,
        r=R_BASE - 1.1,
        center_xy=(0.0, Y_CENTER),
        mat=mats["diffuser_core"],
        parent=term_root,
        bevel_mm=0.10,
    )
    create_rounded_slab(
        "Terminal_DiffuserOuter",
        W_BASE - 0.6,
        D_BASE - 0.6,
        5.98,
        8.52,
        r=R_BASE - 0.25,
        center_xy=(0.0, Y_CENTER),
        mat=mats["diffuser_outer"],
        parent=term_root,
        bevel_mm=0.15,
    )

    # 4. Stepped Full-Bass CNC Matte-Black 6061 Aluminum Upper Chassis (20.0 mm front -> 36.0 mm rear!)
    base_alu = create_stepped_base_alu("Terminal_SteppedBase_Alu", mats["alu_black"], term_root)

    # 5. Front Magnetic Pogo Dock (Y = 0.0 mm, on the 20.0 mm front dock nose)
    # 1.0 mm CNC alignment lip (31.0 W x 1.0 D x 1.3 H mm at Z = 10.75 mm)
    create_box(
        "Terminal_AlignLip_1mm",
        size_mm=(31.0, 1.05, 1.30),
        center_mm=(0.0, -0.50, 10.75),
        mat=mats["alu_black"],
        parent=term_root,
        bevel_mm=0.22,
    )

    # Recessed LCP pogo carrier block (12.4 x 3.4 mm at Z = 15.6 mm)
    pogo_cut = create_box(
        "Terminal_PogoBezelCut",
        size_mm=(12.4, 1.8, 3.4),
        center_mm=(0.0, 0.2, 15.6),
        mat=None,
        parent=term_root,
    )
    apply_boolean_cut(base_alu, pogo_cut)
    create_box(
        "Terminal_PogoLCPCarrier",
        size_mm=(12.2, 1.1, 3.2),
        center_mm=(0.0, 0.50, 15.6),
        mat=mats["lcp_black"],
        parent=term_root,
        bevel_mm=0.10,
    )

    # 4x Spring-Loaded Gold Mill-Max 829 Pogo Pins (2.54 mm pitch, X = ±1.27, ±3.81 mm, Z = 15.6 mm)
    pogo_plungers = []
    for i, px in enumerate((-3.81, -1.27, 1.27, 3.81), start=1):
        # Fixed gold flange barrel
        create_cylinder(
            f"Terminal_MillMaxBarrel_{i}",
            radius_mm=0.72,
            depth_mm=0.80,
            location_mm=(px, -0.10, 15.6),
            rotation_deg=(90.0, 0.0, 0.0),
            verts=28,
            mat=mats["gold"],
            parent=term_root,
            bevel_mm=0.06,
        )
        # Spring-loaded gold plunger (can extend 1.3 mm when detached, retract when docked!)
        plunger = create_cylinder(
            f"Terminal_MillMaxPlunger_{i}",
            radius_mm=0.45,
            depth_mm=1.60,
            location_mm=(px, -0.80, 15.6),
            rotation_deg=(90.0, 0.0, 0.0),
            verts=28,
            mat=mats["gold"],
            parent=term_root,
            bevel_mm=0.14,
        )
        pogo_plungers.append(plunger)

    # 2x Flush Ø6.0 mm N52 Neodymium Magnets (X = ±22.0 mm, Z = 15.6 mm)
    for side, mx in (("L", -22.0), ("R", 22.0)):
        mcut = create_cylinder(
            f"Terminal_MagCut_{side}",
            radius_mm=3.20,
            depth_mm=1.6,
            location_mm=(mx, 0.25, 15.6),
            rotation_deg=(90.0, 0.0, 0.0),
            verts=36,
            mat=None,
            parent=term_root,
        )
        apply_boolean_cut(base_alu, mcut)
        create_cylinder(
            f"Terminal_N52Magnet_{side}",
            radius_mm=3.00,
            depth_mm=1.0,
            location_mm=(mx, 0.42, 15.6),
            rotation_deg=(90.0, 0.0, 0.0),
            verts=36,
            mat=mats["nickel"],
            parent=term_root,
            bevel_mm=0.10,
        )

    # 6. Rear I/O (2x USB-C at Y = +82.0 mm, X = ±16.0 mm, Z = 13.5 mm) & Rear Acoustic Grille
    build_usbc_port(
        "Terminal_USBC_Host",
        center_mm=(+16.0, 82.0, 13.5),
        facing_sign_y=+1.0,
        host_shell=base_alu,
        mats=mats,
        parent=term_root,
    )
    build_usbc_port(
        "Terminal_USBC_HubPort1",
        center_mm=(-16.0, 82.0, 13.5),
        facing_sign_y=+1.0,
        host_shell=base_alu,
        mats=mats,
        parent=term_root,
    )

    # Rear micro-perforated acoustic grille visual panel (56.0 x 10.5 mm at Z = 22.0..32.5 mm)
    grille_cut = create_rounded_slab(
        "Terminal_RearGrilleCut",
        56.0,
        2.0,
        22.0,
        32.5,
        r=1.8,
        center_xy=(0.0, 81.8),
        mat=None,
        parent=term_root,
    )
    apply_boolean_cut(base_alu, grille_cut)
    create_box(
        "Terminal_RearGrilleMesh",
        size_mm=(55.6, 0.6, 10.1),
        center_mm=(0.0, 81.1, 27.25),
        mat=mats["acoustic_mesh"],
        parent=term_root,
    )

    # 7. Swept Aluminum Stand Spine (22.0 W x 7.5 mm thick)
    spine, spine_len = build_swept_spine(mats, term_root)

    # 8. Razor-Thin 9.5 mm Floating Flatscreen Head (66.0 W x 48.0 H x 9.5 mm)
    head_root, amoled_obj = build_floating_flatscreen(mats, term_root)

    # 9. Realistic Braided Matte-Black USB-C Cable plugged into Rear Host Port
    cable_obj = build_braided_usbc_cable(mats, term_root)

    return term_root, amoled_obj, pogo_plungers, spine_len


# =============================================================================
# 6. Realistic Desk Environment (Charcoal Felt Mat + Dark Walnut Wood Desk)
# =============================================================================

def build_desk_environment(mats):
    # 1. Dark Charcoal Woven Felt Desk Mat (top surface at EXACT Z = 0.000 m!)
    # 640 W x 380 D x 3.5 mm thick, positioned so rear edge (Y = +165 mm) reveals walnut wood behind!
    create_rounded_slab(
        "Env_CharcoalFeltDeskMat",
        640.0,
        380.0,
        -3.5,
        0.0,
        r=18.0,
        top_inset=0.85,
        bot_inset=0.45,
        center_xy=(0.0, -25.0),
        mat=mats["desk_felt"],
        bevel_mm=0.55,
        segs=10,
    )

    # 2. Dark American Walnut Wood Desktop beneath the felt mat (Z = -31.5..-3.5 mm)
    # Rear wood edge terminates cleanly at Y = +360 mm so soft studio background bokeh peeks beyond!
    create_rounded_slab(
        "Env_DarkWalnutDesk",
        1600.0,
        920.0,
        -31.5,
        -3.5,
        r=8.0,
        top_inset=1.2,
        center_xy=(0.0, -100.0),
        mat=mats["desk_walnut"],
        bevel_mm=0.80,
        segs=6,
    )

    # 3. Architectural Matte Dark Studio Background Wall (soft depth separation behind desk)
    create_box(
        "Env_StudioBackdropWall",
        size_mm=(2600.0, 20.0, 1400.0),
        center_mm=(0.0, 620.0, 420.0),
        mat=mats["studio_wall"],
    )


# =============================================================================
# 7. Verified Medium Adult Right Hand Append & Strict Clearance / Sightline Audit
# =============================================================================

def append_medium_hand():
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename="MediumRightHand",
    )
    hand_root = bpy.data.objects["MediumRightHand_Root"]
    hand_mesh = bpy.data.objects["MediumRightHand_Mesh"]
    coll = bpy.data.collections.get("MediumRightHand")
    if coll and coll.name not in [c.name for c in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(coll)

    # Calibrate warm realistic skin tone under studio softboxes & AgX Punchy/Medium High Contrast
    skin_mat = bpy.data.materials.get("MediumHand_Skin")
    if skin_mat and skin_mat.node_tree:
        nt = skin_mat.node_tree
        for node in nt.nodes:
            if node.type == "VALTORGB" and len(node.color_ramp.elements) == 3:
                for el in node.color_ramp.elements:
                    el.color = (
                        el.color[0] * 0.78,
                        el.color[1] * 0.72,
                        el.color[2] * 0.68,
                        1.0,
                    )
            elif node.type == "BSDF_PRINCIPLED":
                set_bsdf(node, "Subsurface Weight", 0.26)
                set_bsdf(node, "Specular IOR Level", 0.28)
                set_bsdf(node, "Coat Weight", 0.02)
            elif node.type == "MIX" and node.blend_type == "MULTIPLY":
                node.inputs["Factor"].default_value = 0.62

    return hand_root, hand_mesh


def get_eval_world_verts(obj, depsgraph):
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mw = eval_obj.matrix_world
    verts = [mw @ v.co for v in mesh.vertices]
    eval_obj.to_mesh_clear()
    return verts


def build_bvh(obj, depsgraph):
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mw = eval_obj.matrix_world
    verts = [mw @ v.co for v in mesh.vertices]
    polys = [tuple(p.vertices) for p in mesh.polygons]
    bvh = BVHTree.FromPolygons(verts, polys)
    eval_obj.to_mesh_clear()
    return bvh


def set_hand_visible(hand_root, visible):
    coll = bpy.data.collections.get("MediumRightHand")
    if coll:
        coll.hide_render = not visible
        coll.hide_viewport = not visible
    for obj in bpy.data.objects:
        if obj.name.startswith("MediumRightHand"):
            obj.hide_render = not visible
            obj.hide_viewport = not visible


def verify_hand_and_sightlines(hand_root, hand_mesh, keycap_objs, pad_shell, amoled_obj):
    """
    Dynamically measure docked keycap dishes, align MediumRightHand fingertips to <0.25 mm
    with ZERO BVH collisions, and compute exact upright (420 mm) & slouched (320 mm)
    seated eye-to-AMOLED sightline margins!
    """
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    # Measure Key 2 exact world center & dish height
    key_info = []
    for kobj in keycap_objs:
        verts = get_eval_world_verts(kobj, depsgraph)
        xs = [v.x / MM for v in verts]
        ys = [v.y / MM for v in verts]
        zs = [v.z / MM for v in verts]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        rim_z = max(zs)
        center_zs = [
            v.z / MM
            for v in verts
            if math.hypot(v.x / MM - cx, v.y / MM - cy) <= 2.2 and (v.z / MM) >= rim_z - 2.0
        ]
        dish_z = min(center_zs) if center_zs else rim_z - 0.54
        key_info.append({"name": kobj.name, "cx": cx, "cy": cy, "rim_z": rim_z, "dish_z": dish_z})
    key_info.sort(key=lambda d: d["cx"])
    k2 = key_info[1]

    # Place hand directly over Key 2 center; adjust Z slightly only if needed for exact 0.10 mm kiss
    hand_root.location = (k2["cx"] * MM, k2["cy"] * MM, 0.0)
    hand_root.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    hand_bvh = build_bvh(hand_mesh, depsgraph)
    hand_verts = get_eval_world_verts(hand_mesh, depsgraph)

    # Check if any overlap occurs; nudge up in 0.05 mm steps only if needed
    def count_key_overlaps(hbvh):
        total = 0
        for kobj in keycap_objs:
            total += len(hbvh.overlap(build_bvh(kobj, depsgraph)))
        return total

    nudge_mm = 0.0
    while count_key_overlaps(hand_bvh) > 0 and nudge_mm < 1.5:
        nudge_mm += 0.05
        hand_root.location.z = nudge_mm * MM
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        hand_bvh = build_bvh(hand_mesh, depsgraph)
        hand_verts = get_eval_world_verts(hand_mesh, depsgraph)

    # Measure per-keycap distance & overlap
    key_telemetry = []
    for ki, kobj in zip(key_info, keycap_objs):
        kbvh = build_bvh(kobj, depsgraph)
        overlaps = len(hand_bvh.overlap(kbvh))
        min_d = 999.0
        for hv in hand_verts:
            if abs(hv.x / MM - ki["cx"]) < 10.0 and abs(hv.y / MM - ki["cy"]) < 10.0 and hv.z / MM < 36.0:
                _, _, _, dist = kbvh.find_nearest(hv)
                if dist is not None and dist / MM < min_d:
                    min_d = dist / MM
        key_telemetry.append({
            "key": ki["name"],
            "center_xy_mm": [round(ki["cx"], 2), round(ki["cy"], 2)],
            "rim_z_mm": round(ki["rim_z"], 2),
            "dish_z_mm": round(ki["dish_z"], 2),
            "bvh_overlaps": overlaps,
            "fingertip_gap_mm": round(min_d, 3),
        })

    # Pad shell & desk plane collision checks
    pad_bvh = build_bvh(pad_shell, depsgraph)
    pad_overlaps = len(hand_bvh.overlap(pad_bvh))
    min_hand_z_mm = min(v.z / MM for v in hand_verts)
    max_hand_z_mm = max(v.z / MM for v in hand_verts)
    desk_collisions = sum(1 for v in hand_verts if v.z < 0.0)

    # Exact Active AMOLED world bounding box & Seated Eye Sightline Margins
    sverts = get_eval_world_verts(amoled_obj, depsgraph)
    s_ymin = min(v.y / MM for v in sverts)
    s_ymax = max(v.y / MM for v in sverts)
    s_zmin = min(v.z / MM for v in sverts)
    s_zmax = max(v.z / MM for v in sverts)

    # Canonical seated eye sightline rays (same formula across project benchmarks):
    # Upright eye: 450 mm back from Key 2, Z = 420 mm
    # Slouched eye: 500 mm back from Key 2, Z = 320 mm
    in_cone = [v for v in hand_verts if -28.0 <= (v.x / MM) <= 28.0]

    def calc_sightline_margin(eye_back_mm, eye_z_mm):
        eye_y = k2["cy"] - eye_back_mm
        min_margin = 999.0
        for hv in in_cone:
            vy = hv.y / MM
            vz = hv.z / MM
            if eye_y < vy < s_ymin:
                t = (vy - eye_y) / (s_ymin - eye_y)
                ray_z = eye_z_mm + t * (s_zmin - eye_z_mm)
                margin = ray_z - vz
                if margin < min_margin:
                    min_margin = margin
        return round(min_margin, 2)

    upright_margin = calc_sightline_margin(450.0, 420.0)
    slouched_margin = calc_sightline_margin(500.0, 320.0)

    telemetry = {
        "hand_nudge_z_mm": round(nudge_mm, 3),
        "hand_min_z_mm": round(min_hand_z_mm, 2),
        "hand_max_z_mm": round(max_hand_z_mm, 2),
        "pad_shell_overlaps": pad_overlaps,
        "desk_collisions": desk_collisions,
        "key_contacts": key_telemetry,
        "amoled_y_range_mm": [round(s_ymin, 2), round(s_ymax, 2)],
        "amoled_z_range_mm": [round(s_zmin, 2), round(s_zmax, 2)],
        "upright_420mm_sightline_margin_mm": upright_margin,
        "slouched_320mm_sightline_margin_mm": slouched_margin,
    }
    return telemetry


# =============================================================================
# 8. Apple / Teenage-Engineering Studio Lighting & Cycles METAL Setup
# =============================================================================

def build_studio_lighting():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Studio_World")
    scene.world = world
    if not world.node_tree:
        world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    bg.inputs["Color"].default_value = (0.010, 0.013, 0.018, 1.0)
    bg.inputs["Strength"].default_value = 0.24

    def add_area_light(name, loc_mm, target_mm, energy, sx_mm, sy_mm, color, spread_deg=85.0):
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.energy = energy
        ldata.size = sx_mm * MM
        ldata.size_y = sy_mm * MM
        ldata.color = color
        if hasattr(ldata, "spread"):
            ldata.spread = math.radians(spread_deg)
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = tuple(c * MM for c in loc_mm)
        direction = Vector(tuple(c * MM for c in target_mm)) - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lobj

    # 1. Warm-Neutral Natural Studio Key Softbox (right-side, strictly OFF 16 deg OLED reflection!)
    key = add_area_light(
        "Light_Key_Natural",
        loc_mm=(420, -35, 290),
        target_mm=(0, 14, 46),
        energy=4.4,
        sx_mm=250,
        sy_mm=170,
        color=(1.0, 0.95, 0.89),
        spread_deg=72.0,
    )

    # 2. Cool Sculpting Side Fill Card (left side, defines matte-black CNC chamfers & charcoal felt)
    fill = add_area_light(
        "Light_Fill_Cool",
        loc_mm=(-380, -85, 215),
        target_mm=(0, 10, 38),
        energy=1.85,
        sx_mm=270,
        sy_mm=180,
        color=(0.82, 0.90, 1.0),
        spread_deg=82.0,
    )

    # 3. Crisp Overhead-Rear Rim Strip (carves the 9.5 mm display aluminum edge, swept spine & cable)
    rim = add_area_light(
        "Light_Rim_Razor",
        loc_mm=(-110, 385, 360),
        target_mm=(0, 40, 62),
        energy=6.8,
        sx_mm=330,
        sy_mm=58,
        color=(0.94, 0.98, 1.0),
        spread_deg=60.0,
    )

    # 4. Low Grazing Brass Accent Kicker (makes the 5.0 mm & 3.5 mm satin-brass plinths gleam!)
    brass_kick = add_area_light(
        "Light_Brass_Kick",
        loc_mm=(255, -165, 34),
        target_mm=(0, 12, 6),
        energy=1.25,
        sx_mm=190,
        sy_mm=32,
        color=(1.0, 0.89, 0.72),
        spread_deg=68.0,
    )

    # 5. Cyan-Indigo Ambient Underside Bounce (casts Diffuser Rim glow onto floating 9.5 mm screen underside!)
    under_glow = add_area_light(
        "Light_Diffuser_UndersideBounce",
        loc_mm=(0, 36, 37.2),
        target_mm=(0, 41, 74),
        energy=0.16,
        sx_mm=60,
        sy_mm=36,
        color=(0.10, 0.62, 1.0),
        spread_deg=105.0,
    )

    # 6. Desk Halo Cyan Accent (crisp cyan-indigo underglow pool around Terminal & Pad on charcoal felt mat!)
    desk_glow = add_area_light(
        "Light_Diffuser_DeskSpill",
        loc_mm=(0, 12, 7.0),
        target_mm=(0, 12, 0),
        energy=0.36,
        sx_mm=80,
        sy_mm=132,
        color=(0.08, 0.58, 1.0),
        spread_deg=155.0,
    )

    # 7. Subtle Background Walnut Separation Light (warm natural desk bokeh behind dark felt mat)
    bg_walnut = add_area_light(
        "Light_Walnut_Separation",
        loc_mm=(240, 310, 210),
        target_mm=(70, 235, -4),
        energy=2.2,
        sx_mm=260,
        sy_mm=110,
        color=(1.0, 0.90, 0.78),
        spread_deg=85.0,
    )

    return {
        "key": key,
        "fill": fill,
        "rim": rim,
        "brass_kick": brass_kick,
        "under_glow": under_glow,
        "desk_glow": desk_glow,
        "bg_walnut": bg_walnut,
    }


def set_light(lobj, loc_mm, target_mm, energy):
    lobj.location = tuple(c * MM for c in loc_mm)
    direction = Vector(tuple(c * MM for c in target_mm)) - lobj.location
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    lobj.data.energy = energy


def configure_cycles_metal(samples=96):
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

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    for look_name in ("AgX - Punchy", "AgX - Medium High Contrast", "Punchy", "Medium High Contrast"):
        try:
            scene.view_settings.look = look_name
            break
        except TypeError:
            continue
    scene.view_settings.exposure = -0.15


def setup_camera():
    cdata = bpy.data.cameras.new("Product_Camera")
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.005
    cdata.clip_end = 25.0
    cam = bpy.data.objects.new("Product_Camera", cdata)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def aim_camera(cam, loc_mm, target_mm, focus_mm=None, lens_mm=65.0, fstop=5.6):
    cam.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    target = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens_mm
    cam.data.dof.use_dof = True
    if focus_mm is not None:
        focus_pt = Vector((focus_mm[0] * MM, focus_mm[1] * MM, focus_mm[2] * MM))
        cam.data.dof.focus_distance = (focus_pt - cam.location).length
    else:
        cam.data.dof.focus_distance = direction.length
    cam.data.dof.aperture_fstop = fstop
    cam.data.dof.aperture_blades = 7


# =============================================================================
# 9. Render All 3 Photorealistic Desktop Shots
# =============================================================================

def render_all_views(pad_root, pogo_plungers, hand_root, lights, cam, only_views=None):
    scene = bpy.context.scene
    docked_pad_y = -28.55 * MM  # 0.25 mm crisp hairline magnetic parting seam at Y = 0

    base_lights = {
        k: (v.location.copy(), v.rotation_euler.copy(), v.data.energy)
        for k, v in lights.items()
    }

    def restore_lights():
        for k, (loc, rot, eng) in base_lights.items():
            lights[k].location = loc.copy()
            lights[k].rotation_euler = rot.copy()
            lights[k].data.energy = eng

    def set_pogo_extended(extended):
        y_mm = -0.82 if extended else -0.02
        for p in pogo_plungers:
            p.location.y = y_mm * MM

    def want(view_id):
        return (only_views is None) or (view_id in only_views)

    # -------------------------------------------------------------------------
    # SHOT 1: 01-hero-desk.png — Dramatic Photoreal 3/4 Desk Hero Shot
    # -------------------------------------------------------------------------
    if want("01"):
        restore_lights()
        set_hand_visible(hand_root, False)
        set_pogo_extended(False)
        pad_root.location = (0.0, docked_pad_y, 0.0)
        pad_root.rotation_euler = (0.0, 0.0, 0.0)

        aim_camera(
            cam,
            loc_mm=(238, -328, 166),
            target_mm=(12, 18, 45),
            focus_mm=(0, 32, 60),
            lens_mm=64.0,
            fstop=5.6,
        )
        scene.render.filepath = os.path.join(RENDER_DIR, "01-hero-desk.png")
        bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # SHOT 2: 02-hand-in-use.png — Realistic Seated-Perspective 3/4 Hand-in-Use
    # -------------------------------------------------------------------------
    if want("02"):
        restore_lights()
        set_hand_visible(hand_root, True)
        set_pogo_extended(False)
        pad_root.location = (0.0, docked_pad_y, 0.0)
        pad_root.rotation_euler = (0.0, 0.0, 0.0)

        # Balanced seated-angle studio lighting: warm key wraps naturally across knuckles & brass,
        # strictly off the 16 deg OLED mirror vector toward the front-left seated camera!
        set_light(lights["key"], (390, -135, 295), (0, -10, 48), 3.9)
        set_light(lights["fill"], (-370, -115, 235), (-10, -24, 40), 2.1)
        set_light(lights["rim"], (80, 385, 355), (0, 34, 66), 6.2)
        set_light(lights["brass_kick"], (-245, -185, 38), (0, -2, 8), 1.15)

        aim_camera(
            cam,
            loc_mm=(-268, -380, 236),
            target_mm=(-4, -18, 46),
            focus_mm=(0, -8, 48),
            lens_mm=58.0,
            fstop=5.6,
        )
        scene.render.filepath = os.path.join(RENDER_DIR, "02-hand-in-use.png")
        bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # SHOT 3: 03-detached-pad.png — Elevated 3/4 Detached OwO Pad Showcase
    # -------------------------------------------------------------------------
    if want("03"):
        restore_lights()
        set_hand_visible(hand_root, False)
        set_pogo_extended(True)
        # Pop OwO Pad ~40 mm forward along -Y, slightly offset & angled +24 deg so BOTH:
        #   - Terminal front dock (4 protruding gold Mill-Max 829 pogo pins, 2x Ø6 N52 magnets, 1.0 mm CNC lip)
        #   - Pad rear face (4 gold target pads, N52 magnets, alignment groove & standalone rear USB-C at X = -24)
        # are unmistakably crisp and unobstructed, with generous headroom above the floating 9.5 mm screen!
        pad_root.location = (10.0 * MM, docked_pad_y - 40.0 * MM, 0.0)
        pad_root.rotation_euler = (0.0, 0.0, math.radians(24.0))

        # Sculpt gold pogo pins, N52 magnets, CNC lip & Pad standalone USB-C port with clean raking light
        # while keeping every softbox cleanly OFF the 16 deg AMOLED mirror reflection vector!
        set_light(lights["key"], (330, 175, 295), (0, 10, 40), 3.6)
        set_light(lights["fill"], (-345, -95, 155), (0, -24, 16), 3.8)
        set_light(lights["rim"], (-80, 365, 355), (0, 38, 62), 6.4)
        set_light(lights["brass_kick"], (-230, -250, 32), (0, -34, 8), 1.35)

        aim_camera(
            cam,
            loc_mm=(-332, -112, 184),
            target_mm=(-4, -12, 46),
            focus_mm=(-2, -16, 22),
            lens_mm=54.0,
            fstop=5.6,
        )
        scene.render.filepath = os.path.join(RENDER_DIR, "03-detached-pad.png")
        bpy.ops.render.render(write_still=True)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only = None
    samples = 96
    i = 0
    while i < len(argv):
        if argv[i] == "--only":
            only = set()
            i += 1
            while i < len(argv) and not argv[i].startswith("--"):
                only.add(argv[i])
                i += 1
        elif argv[i] == "--samples" and i + 1 < len(argv):
            samples = int(argv[i + 1])
            i += 2
        else:
            i += 1
    return only, samples


def main():
    only_views, samples = parse_args()
    generate_amoled_texture(AMOLED_TEX_PATH)
    clear_scene()
    mats = make_materials()
    build_desk_environment(mats)
    pad_root, pad_shell, keycap_objs = build_owo_pad(mats)
    term_root, amoled_obj, pogo_plungers, spine_len = build_owo_terminal_r2(mats)

    # Dock Pad first to verify exact MediumRightHand contact & sightline telemetry
    pad_root.location = (0.0, -28.55 * MM, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, 0.0)
    hand_root, hand_mesh = append_medium_hand()
    telemetry = verify_hand_and_sightlines(hand_root, hand_mesh, keycap_objs, pad_shell, amoled_obj)
    telemetry["spine_fpc_run_mm"] = round(spine_len, 2)

    with open(TELEMETRY_PATH, "w") as f:
        json.dump(telemetry, f, indent=2)
    print("=== R2 TELEMETRY ===")
    print(json.dumps(telemetry, indent=2))

    lights = build_studio_lighting()
    configure_cycles_metal(samples=samples)
    cam = setup_camera()
    render_all_views(pad_root, pogo_plungers, hand_root, lights, cam, only_views=only_views)
    print("R2 Slim Flatscreen Studio Pedestal Pro renders complete:", RENDER_DIR)


if __name__ == "__main__":
    main()
