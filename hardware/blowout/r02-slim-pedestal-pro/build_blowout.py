"""
OwO Terminal R2 ("Slim Flatscreen Studio Pedestal Pro") + Detachable OwO Pad
Step-by-Step Blender 5.2.1 LTS Blowout & Exploded Assembly Renderer

Museum-grade, Teenage-Engineering / iFixit-caliber 6-stage engineering sequence:
  01-full-blowout.png            — Full Hero Isometric Blowout (Terminal R2 + OwO Pad)
  02-step1-base-acoustics.png    — Step 1: 36 mm Weighted Base, Diffuser Rim & DMA45-4/PR Acoustics
  03-step2-motherboard-dock.png  — Step 2: Single Modular Motherboard & Magnetic Pogo Dock
  04-step3-spine-head-display.png— Step 3: Swept Spine Static FPC & 9.5 mm Floating Display Head
  05-step4-owo-pad-blowout.png   — Step 4: Detachable OwO Pad Exploded Assembly
  06-step5-final-dock.png        — Step 5: Final Assembled Pair + Magnetic Snap-Dock (20 mm gap)

Exact datasheet mm scale (1 mm = 0.001 m).
Cycles METAL GPU, 64 samples + OpenImageDenoise, AgX - Medium High Contrast, 1280x720 PNG.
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

MM = 0.001

REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
RENDER_DIR = os.path.join(REPO_ROOT, "docs/blowout/r02-slim-pedestal-pro")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blowout-r02")
AMOLED_TEX_PATH = os.path.join(TMP_DIR, "amoled_owo_r2_blowout_1200x900.png")
BLEND_PATH = os.path.join(TMP_DIR, "r02_blowout_scene.blend")

os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


# =============================================================================
# 1. Pure-#000000 2.41" BOE AMOLED Emissive Texture (1200x900 -> 600x450 4:3)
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
    W, H = 1200, 900
    buf = bytearray(W * H * 3)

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
                    r = core_rgb[0] * (1.0 - 0.55 * t * t) + halo_rgb[0] * (0.55 * t * t)
                    g = core_rgb[1] * (1.0 - 0.18 * t * t) + halo_rgb[1] * (0.18 * t * t)
                    b = core_rgb[2]
                    max_px(x, y, r, g, b)
                elif d <= radius * halo_scale:
                    t = (d - radius) / (radius * (halo_scale - 1.0))
                    falloff = ((1.0 - t) ** 2.6) * halo_gain
                    add_px(x, y, halo_rgb[0], halo_rgb[1], halo_rgb[2], falloff)

    def draw_glow_curve(pts, radius, core_rgb, halo_rgb, halo_scale=2.5, halo_gain=0.14):
        for i, (px, py) in enumerate(pts):
            if i % 2 == 0:
                draw_glow_disc(px, py, radius * 0.92, core_rgb, halo_rgb, halo_scale=halo_scale, halo_gain=halo_gain)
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

    # Corner brackets
    m, tlen, th = 56, 42, 4
    tick_col = (34, 152, 210)
    draw_rect(m, m, m + tlen, m + th, *tick_col)
    draw_rect(m, m, m + th, m + tlen, *tick_col)
    draw_rect(W - m - tlen, m, W - m, m + th, *tick_col)
    draw_rect(W - m - th, m, W - m, m + tlen, *tick_col)
    draw_rect(m, H - m - th, m + tlen, H - m, *tick_col)
    draw_rect(m, H - m - tlen, m + th, H - m, *tick_col)
    draw_rect(W - m - tlen, H - m - th, W - m, H - m, *tick_col)
    draw_rect(W - m - th, H - m - tlen, W - m, H - m, *tick_col)
    draw_glow_disc(m + 24, m + 24, 7.5, (220, 255, 255), (25, 215, 255), halo_scale=3.2, halo_gain=0.45)

    # Mascot (^ ◡ ^)
    core_eye = (238, 253, 255)
    halo_cyan = (20, 205, 255)
    halo_indigo = (46, 138, 255)

    def sample_happy_eye(cx, cy, rx, ry, steps=90):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            ang = math.pi * (0.10 + 0.80 * t)
            pts.append((cx - math.cos(ang) * rx, cy - math.sin(ang) * ry))
        return pts

    draw_glow_curve(sample_happy_eye(378, 392, 108, 96), 21.0, core_eye, halo_cyan, 2.7, 0.11)
    draw_glow_curve(sample_happy_eye(822, 392, 108, 96), 21.0, core_eye, halo_cyan, 2.7, 0.11)

    smile_pts = []
    for i in range(95):
        t = i / 94.0
        ang = math.pi * (0.12 + 0.76 * t)
        smile_pts.append((600 - math.cos(ang) * 92.0, 446 + math.sin(ang) * 76.0))
    draw_glow_curve(smile_pts, 16.5, (218, 248, 255), halo_cyan, 2.6, 0.11)

    for cheek_x in (238, 962):
        for off_x in (-16, 0, 16):
            draw_glow_disc(cheek_x + off_x, 458, 8.5, (115, 224, 255), halo_indigo, 3.0, 0.18)

    # Audio Foley bars
    bar_heights = [10, 18, 30, 44, 26, 56, 72, 42, 64, 34, 48, 22, 32, 16, 10]
    bar_w, bar_gap = 10, 18
    total_w = len(bar_heights) * bar_w + (len(bar_heights) - 1) * bar_gap
    bx0, by_mid = (W - total_w) // 2, 636
    for i, bh in enumerate(bar_heights):
        x0 = bx0 + i * (bar_w + bar_gap)
        if bh >= 40:
            draw_glow_disc(x0 + bar_w * 0.5, by_mid, bh * 0.35, (70, 200, 255), (20, 145, 255), 2.2, 0.14)
        c_mix = min(1.0, bh / 72.0)
        draw_rect(x0, by_mid - bh // 2, x0 + bar_w, by_mid + bh // 2, int(35 + 150 * c_mix), int(165 + 85 * c_mix), 255)

    draw_rect(180, 708, W - 180, 711, 24, 96, 142)

    label = "OwO R2 • STUDIO PRO"
    scale = 7
    char_w, char_gap = 5 * scale, 2 * scale
    tx = (W - (len(label) * char_w + (len(label) - 1) * char_gap)) // 2
    ty = 752
    for ch in label:
        if ch == "•":
            draw_glow_disc(tx + char_w * 0.5, ty + 3.5 * scale, 1.35 * scale, (170, 245, 255), (30, 195, 255), 2.2, 0.25)
            tx += char_w + char_gap
            continue
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for row_i, row_str in enumerate(glyph):
            for col_i, bit in enumerate(row_str):
                if bit == "1":
                    px = tx + col_i * scale
                    py = ty + row_i * scale
                    draw_rect(px, py, px + scale - 1, py + scale - 1, 202, 244, 255)
        tx += char_w + char_gap

    write_png_rgb(path, W, H, buf)


# =============================================================================
# 2. Scene Helpers & Museum-Grade Color-Coded Engineering Materials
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

    # 1. CNC Bead-Blasted Matte-Black 6061-T6 Anodized Aluminum (Authentic Space Black)
    m, nt, bsdf = new_mat("Alu_SpaceBlack_6061")
    set_bsdf(bsdf, "Base Color", (0.012, 0.014, 0.018, 1.0))
    set_bsdf(bsdf, "Metallic", 0.90)
    set_bsdf(bsdf, "Roughness", 0.30)
    set_bsdf(bsdf, "Specular IOR Level", 0.52)
    set_bsdf(bsdf, "Coat Weight", 0.05)
    set_bsdf(bsdf, "Coat Roughness", 0.34)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3200.0
    noise.inputs["Detail"].default_value = 5.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.015
    bump.inputs["Distance"].default_value = 0.00018
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu_black"] = m

    # 2. Dark Gunmetal Anodized Cover Plate / Rear Spine Plate / Switch Plate Accent
    m, nt, bsdf = new_mat("Alu_Gunmetal_Plate")
    set_bsdf(bsdf, "Base Color", (0.036, 0.042, 0.052, 1.0))
    set_bsdf(bsdf, "Metallic", 0.92)
    set_bsdf(bsdf, "Roughness", 0.28)
    mats["alu_gunmetal"] = m

    # 3. Raw Bead-Blasted CNC 6061 Aluminum Internal Acoustic Bulkhead (satin titanium-alu contrast!)
    m, nt, bsdf = new_mat("Alu_Raw_Bulkhead")
    set_bsdf(bsdf, "Base Color", (0.34, 0.37, 0.42, 1.0))
    set_bsdf(bsdf, "Metallic", 0.92)
    set_bsdf(bsdf, "Roughness", 0.30)
    mats["alu_raw"] = m

    # 4. Satin-Brushed C36000 Brass Weighted Base Plinth (rich warm machined champagne brass)
    m, nt, bsdf = new_mat("Brass_Satin_C36000")
    set_bsdf(bsdf, "Base Color", (0.64, 0.44, 0.16, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.23)
    set_bsdf(bsdf, "Anisotropic", 0.42)
    set_bsdf(bsdf, "Specular IOR Level", 0.65)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (14.0, 14.0, 420.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 26.0
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.018
    bump.inputs["Distance"].default_value = 0.00016
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["brass"] = m

    # 5. Smoky Translucent Polycarbonate Diffuser Rim (Outer Frosted Smoke + Cyan-Indigo Glow)
    m, nt, bsdf = new_mat("Diffuser_SmokyPC")
    set_bsdf(bsdf, "Base Color", (0.025, 0.095, 0.18, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.28)
    set_bsdf(bsdf, "IOR", 1.58)
    set_bsdf(bsdf, "Transmission Weight", 0.52)
    set_bsdf(bsdf, "Coat Weight", 0.45)
    set_bsdf(bsdf, "Coat Roughness", 0.08)
    set_bsdf(bsdf, "Emission Color", (0.05, 0.56, 1.0, 1.0))
    set_bsdf(bsdf, "Emission Strength", 1.45)
    mats["diffuser_pc"] = m

    # 6. Matte-Green 4-Layer FR-4 PCB Solder Mask (Rich Deep Engineering Emerald Green)
    m, nt, bsdf = new_mat("PCB_FR4_MatteGreen")
    set_bsdf(bsdf, "Base Color", (0.008, 0.092, 0.030, 1.0))
    set_bsdf(bsdf, "Metallic", 0.05)
    set_bsdf(bsdf, "Roughness", 0.34)
    set_bsdf(bsdf, "Specular IOR Level", 0.42)
    set_bsdf(bsdf, "Coat Weight", 0.14)
    set_bsdf(bsdf, "Coat Roughness", 0.26)
    mats["pcb_green"] = m

    # 7. Dark Matte-Black FR-4 Switch Plate (OwO Pad)
    m, nt, bsdf = new_mat("PCB_FR4_MatteBlackPlate")
    set_bsdf(bsdf, "Base Color", (0.015, 0.018, 0.022, 1.0))
    set_bsdf(bsdf, "Metallic", 0.06)
    set_bsdf(bsdf, "Roughness", 0.44)
    mats["fr4_plate"] = m

    # 8. Copper Trace Sheen on PCB (crisp emerald-gold trace lines)
    m, nt, bsdf = new_mat("PCB_Trace_GreenCopper")
    set_bsdf(bsdf, "Base Color", (0.028, 0.20, 0.072, 1.0))
    set_bsdf(bsdf, "Metallic", 0.42)
    set_bsdf(bsdf, "Roughness", 0.26)
    mats["pcb_trace"] = m

    # 9. White PCB Silkscreen Legend / Outlines
    m, nt, bsdf = new_mat("PCB_Silkscreen_White")
    set_bsdf(bsdf, "Base Color", (0.86, 0.88, 0.86, 1.0))
    set_bsdf(bsdf, "Roughness", 0.55)
    mats["silkscreen"] = m

    # 10. ENIG Hard Gold (Pads, Mill-Max 829 Pogo Pins, Target Pads, FPC Fingers, Kailh Clips)
    m, nt, bsdf = new_mat("Gold_ENIG_MillMax")
    set_bsdf(bsdf, "Base Color", (0.96, 0.75, 0.22, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.12)
    set_bsdf(bsdf, "Specular IOR Level", 0.72)
    mats["gold"] = m

    # 11. Brushed Silver RF Shield (ESP32-S3-WROOM-1-N16R8 Can)
    m, nt, bsdf = new_mat("ESP32_SilverRFCan")
    set_bsdf(bsdf, "Base Color", (0.78, 0.80, 0.83, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.20)
    set_bsdf(bsdf, "Anisotropic", 0.30)
    mats["rf_shield"] = m

    # 12. ESP32-S3 Dark Matte Substrate (antenna overhang)
    m, nt, bsdf = new_mat("ESP32_DarkSubstrate")
    set_bsdf(bsdf, "Base Color", (0.015, 0.017, 0.022, 1.0))
    set_bsdf(bsdf, "Roughness", 0.44)
    mats["esp_substrate"] = m

    # 13. IC Package Epoxy — Charcoal Logic/MCU (USB2514B, CP2102N, RP2040, GD25Q16)
    m, nt, bsdf = new_mat("IC_Epoxy_Logic")
    set_bsdf(bsdf, "Base Color", (0.024, 0.026, 0.032, 1.0))
    set_bsdf(bsdf, "Roughness", 0.38)
    set_bsdf(bsdf, "Specular IOR Level", 0.40)
    mats["ic_logic"] = m

    # 14. IC Package Epoxy — Subtle Indigo-Slate Power/Rails (TPS562201, LM27762, TPS2553, TPS7A2033, TPS2116)
    m, nt, bsdf = new_mat("IC_Epoxy_Power")
    set_bsdf(bsdf, "Base Color", (0.022, 0.034, 0.056, 1.0))
    set_bsdf(bsdf, "Roughness", 0.34)
    set_bsdf(bsdf, "Specular IOR Level", 0.46)
    mats["ic_power"] = m

    # 15. IC Package Epoxy — Subtle Crimson-Charcoal Audio/ESD (MAX98357A, USBLC6, DRV5032)
    m, nt, bsdf = new_mat("IC_Epoxy_AudioESD")
    set_bsdf(bsdf, "Base Color", (0.052, 0.024, 0.030, 1.0))
    set_bsdf(bsdf, "Roughness", 0.36)
    mats["ic_audio"] = m

    # 16. Shielded Ferrite Inductor Core (4x4 mm TPS562201)
    m, nt, bsdf = new_mat("Inductor_Ferrite")
    set_bsdf(bsdf, "Base Color", (0.065, 0.070, 0.080, 1.0))
    set_bsdf(bsdf, "Metallic", 0.25)
    set_bsdf(bsdf, "Roughness", 0.46)
    mats["ferrite"] = m

    # 17. 470 uF Electrolytic Polymer Cap (Aluminum Can + Teal Polarity Accent)
    m, nt, bsdf = new_mat("Cap_AluCan")
    set_bsdf(bsdf, "Base Color", (0.80, 0.83, 0.86, 1.0))
    set_bsdf(bsdf, "Metallic", 0.98)
    set_bsdf(bsdf, "Roughness", 0.16)
    mats["cap_alu"] = m

    m, nt, bsdf = new_mat("Cap_TealStripe")
    set_bsdf(bsdf, "Base Color", (0.03, 0.42, 0.56, 1.0))
    set_bsdf(bsdf, "Roughness", 0.32)
    mats["cap_teal"] = m

    # 18. 0603 MLCC Ceramic Tan & Resistor Dark
    m, nt, bsdf = new_mat("MLCC_CeramicTan")
    set_bsdf(bsdf, "Base Color", (0.56, 0.35, 0.14, 1.0))
    set_bsdf(bsdf, "Roughness", 0.32)
    mats["mlcc_tan"] = m

    # 19. SK6812MINI-E White Ceramic LED Housing + Glowing Cyan Lens
    m, nt, bsdf = new_mat("LED_WhiteCeramic")
    set_bsdf(bsdf, "Base Color", (0.86, 0.88, 0.90, 1.0))
    set_bsdf(bsdf, "Roughness", 0.34)
    mats["led_ceramic"] = m

    m, nt, bsdf = new_mat("LED_CyanEmit")
    set_bsdf(bsdf, "Base Color", (0.15, 0.82, 1.0, 1.0))
    set_bsdf(bsdf, "Emission Color", (0.12, 0.76, 1.0, 1.0))
    set_bsdf(bsdf, "Emission Strength", 8.0)
    mats["led_emit"] = m

    # 20. Kapton Polyimide Copper-Orange Static QSPI FPC Ribbon (Iconic Warm Amber-Copper!)
    m, nt, bsdf = new_mat("FPC_Kapton_CopperOrange")
    set_bsdf(bsdf, "Base Color", (0.82, 0.30, 0.035, 1.0))
    set_bsdf(bsdf, "Metallic", 0.38)
    set_bsdf(bsdf, "Roughness", 0.24)
    set_bsdf(bsdf, "Coat Weight", 0.45)
    set_bsdf(bsdf, "Coat Roughness", 0.14)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 90.0
    wave.inputs["Distortion"].default_value = 0.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.00012
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["fpc_orange"] = m

    # 21. Hirose ZIF Cream Nylon Body & Black Flip-Lock Latch
    m, nt, bsdf = new_mat("ZIF_CreamNylon")
    set_bsdf(bsdf, "Base Color", (0.80, 0.76, 0.66, 1.0))
    set_bsdf(bsdf, "Roughness", 0.38)
    mats["zif_cream"] = m

    # 22. Copper Voice Coil / Winding (Dayton Audio DMA45-4)
    m, nt, bsdf = new_mat("Copper_VoiceCoil")
    set_bsdf(bsdf, "Base Color", (0.88, 0.36, 0.14, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.18)
    mats["copper"] = m

    # 23. Spun Aluminum Speaker Cone (Dayton Audio DMA45-4 / DMA45-PR)
    m, nt, bsdf = new_mat("Speaker_SpunAluCone")
    set_bsdf(bsdf, "Base Color", (0.62, 0.65, 0.70, 1.0))
    set_bsdf(bsdf, "Metallic", 0.96)
    set_bsdf(bsdf, "Roughness", 0.22)
    set_bsdf(bsdf, "Anisotropic", 0.55)
    mats["speaker_cone"] = m

    # 24. Speaker Matte-Black Frame & Rubber Half-Roll Surround
    m, nt, bsdf = new_mat("Speaker_RubberSurround")
    set_bsdf(bsdf, "Base Color", (0.018, 0.019, 0.022, 1.0))
    set_bsdf(bsdf, "Roughness", 0.52)
    set_bsdf(bsdf, "Specular IOR Level", 0.36)
    mats["speaker_rubber"] = m

    # 25. EPDM Acoustic O-Ring & Gasket (Distinct Terracotta-Rust Silicone/EPDM Seal so it pops cleanly!)
    m, nt, bsdf = new_mat("EPDM_ORing_Seal")
    set_bsdf(bsdf, "Base Color", (0.58, 0.14, 0.09, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.44)
    set_bsdf(bsdf, "Specular IOR Level", 0.35)
    mats["epdm_oring"] = m

    # 26. Dark Poron Acoustic Foam / Speaker Flange Gasket
    m, nt, bsdf = new_mat("Poron_DarkFoam")
    set_bsdf(bsdf, "Base Color", (0.032, 0.036, 0.044, 1.0))
    set_bsdf(bsdf, "Roughness", 0.88)
    mats["poron_foam"] = m

    # 27. Matte-Black Silicone Anti-Slip Desk Foot Pad
    m, nt, bsdf = new_mat("Silicone_FootPad")
    set_bsdf(bsdf, "Base Color", (0.022, 0.025, 0.030, 1.0))
    set_bsdf(bsdf, "Roughness", 0.74)
    set_bsdf(bsdf, "Specular IOR Level", 0.24)
    mats["silicone"] = m

    # 28. Brushed Stainless Steel (USB-C Shells, M2.5 & M2 Torx Fasteners, QFN Leads)
    m, nt, bsdf = new_mat("Stainless_Steel")
    set_bsdf(bsdf, "Base Color", (0.74, 0.77, 0.81, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.20)
    set_bsdf(bsdf, "Specular IOR Level", 0.65)
    mats["stainless"] = m

    # 29. Black-Oxide Titanium M1.6 Micro-Torx Screws (Spine Cover & Display Backplate)
    m, nt, bsdf = new_mat("Screw_BlackOxide")
    set_bsdf(bsdf, "Base Color", (0.14, 0.16, 0.20, 1.0))
    set_bsdf(bsdf, "Metallic", 0.96)
    set_bsdf(bsdf, "Roughness", 0.22)
    mats["screw_dark"] = m

    # 30. Nickel-Plated N52 Neodymium Alignment Magnets
    m, nt, bsdf = new_mat("Nickel_N52_Magnet")
    set_bsdf(bsdf, "Base Color", (0.84, 0.86, 0.90, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    set_bsdf(bsdf, "Roughness", 0.12)
    set_bsdf(bsdf, "Specular IOR Level", 0.70)
    mats["nickel"] = m

    # 31. Matte Black LCP Insulator / Kailh Socket Housing
    m, nt, bsdf = new_mat("LCP_Black")
    set_bsdf(bsdf, "Base Color", (0.016, 0.018, 0.022, 1.0))
    set_bsdf(bsdf, "Roughness", 0.42)
    mats["lcp_black"] = m

    # 32. TTC Silent Bluish White V2 Switch Materials!
    # 32a. Translucent Icy Bluish-White Top Housing (unmistakable cool icy-blue nylon/PC!)
    m, nt, bsdf = new_mat("TTC_BluishWhite_Top")
    set_bsdf(bsdf, "Base Color", (0.48, 0.72, 0.94, 1.0))
    set_bsdf(bsdf, "Metallic", 0.0)
    set_bsdf(bsdf, "Roughness", 0.22)
    set_bsdf(bsdf, "IOR", 1.50)
    set_bsdf(bsdf, "Transmission Weight", 0.42)
    set_bsdf(bsdf, "Coat Weight", 0.30)
    set_bsdf(bsdf, "Coat Roughness", 0.12)
    mats["ttc_top"] = m

    # 32b. Signature Sky-Blue Cruciform Tactile Stem
    m, nt, bsdf = new_mat("TTC_SkyBlue_Stem")
    set_bsdf(bsdf, "Base Color", (0.06, 0.40, 0.88, 1.0))
    set_bsdf(bsdf, "Roughness", 0.28)
    set_bsdf(bsdf, "Specular IOR Level", 0.48)
    mats["ttc_stem"] = m

    # 32c. Milky Cream-White Nylon Bottom Housing
    m, nt, bsdf = new_mat("TTC_Cream_Bottom")
    set_bsdf(bsdf, "Base Color", (0.64, 0.67, 0.72, 1.0))
    set_bsdf(bsdf, "Roughness", 0.36)
    mats["ttc_bottom"] = m

    # 33. Matte-Black XDA PBT Keycaps (True Deep Velvety Stealth PBT)
    m, nt, bsdf = new_mat("Keycap_XDA_PBT")
    set_bsdf(bsdf, "Base Color", (0.008, 0.009, 0.011, 1.0))
    set_bsdf(bsdf, "Roughness", 0.58)
    set_bsdf(bsdf, "Specular IOR Level", 0.16)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2400.0
    noise.inputs["Detail"].default_value = 4.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.028
    bump.inputs["Distance"].default_value = 0.00020
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["keycap_pbt"] = m

    # 34. Flush Glossy Dark Optical Cover Glass (Ultra-Clean AR Thin Optical Glass — zero glare washout!)
    m, nt, bsdf = new_mat("CoverGlass_Optical_Exploded")
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    trans_n = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans_n.inputs["Color"].default_value = (0.94, 0.96, 0.99, 1.0)
    gloss_n = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss_n.inputs["Color"].default_value = (0.16, 0.28, 0.42, 1.0)
    gloss_n.inputs["Roughness"].default_value = 0.025
    lw_n = nt.nodes.new("ShaderNodeLayerWeight")
    lw_n.inputs["Blend"].default_value = 0.045
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw_n.outputs["Fresnel"], mix_sh.inputs["Fac"])
    nt.links.new(trans_n.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(gloss_n.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out_n.inputs["Surface"])
    mats["cover_glass_clear"] = m

    # Ceramic black frit border on cover glass (opaque glossy dark edge)
    m, nt, bsdf = new_mat("CoverGlass_BlackFrit")
    set_bsdf(bsdf, "Base Color", (0.004, 0.005, 0.008, 1.0))
    set_bsdf(bsdf, "Roughness", 0.05)
    set_bsdf(bsdf, "Coat Weight", 0.45)
    set_bsdf(bsdf, "Coat Roughness", 0.03)
    mats["cover_glass_frit"] = m

    # 35. 2.41" BOE B024JMV-N50-6DP0 Bare AMOLED Active Surface
    m, nt, bsdf = new_mat("AMOLED_Emissive")
    set_bsdf(bsdf, "Base Color", (0.0, 0.0, 0.0, 1.0))
    set_bsdf(bsdf, "Roughness", 0.05)
    set_bsdf(bsdf, "Specular IOR Level", 0.10)
    set_bsdf(bsdf, "Coat Weight", 0.15)
    set_bsdf(bsdf, "Coat Roughness", 0.03)
    set_bsdf(bsdf, "Emission Strength", 4.2)
    img = bpy.data.images.load(AMOLED_TEX_PATH, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = img
    tex_node.interpolation = "Linear"
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
    mats["amoled_screen"] = m

    # Bare AMOLED glass body (dark indigo-obsidian glass edge)
    m, nt, bsdf = new_mat("AMOLED_GlassBody")
    set_bsdf(bsdf, "Base Color", (0.008, 0.012, 0.020, 1.0))
    set_bsdf(bsdf, "Roughness", 0.10)
    set_bsdf(bsdf, "Metallic", 0.15)
    mats["amoled_body"] = m

    # 36. Acoustic Grille Mesh Void
    m, nt, bsdf = new_mat("Acoustic_Mesh")
    set_bsdf(bsdf, "Base Color", (0.003, 0.004, 0.005, 1.0))
    set_bsdf(bsdf, "Roughness", 0.94)
    mats["acoustic_mesh"] = m

    # 37. Technical Dark-Graphite Studio Floor (#14171D) with Faint Architectural Grid Lines!
    m, nt, bsdf = new_mat("Studio_Floor_Graphite_14171D")
    set_bsdf(bsdf, "Metallic", 0.02)
    set_bsdf(bsdf, "Roughness", 0.72)
    set_bsdf(bsdf, "Specular IOR Level", 0.18)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Procedural 20 mm fine architectural grid on X and Y
    def make_grid_mask(coord_socket, spacing_m, line_w_m):
        mod_n = nt.nodes.new("ShaderNodeMath")
        mod_n.operation = "FLOORED_MODULO"
        mod_n.inputs[1].default_value = spacing_m
        nt.links.new(coord_socket, mod_n.inputs[0])

        dist_low = nt.nodes.new("ShaderNodeMath")
        dist_low.operation = "LESS_THAN"
        dist_low.inputs[1].default_value = line_w_m
        nt.links.new(mod_n.outputs["Value"], dist_low.inputs[0])
        return dist_low.outputs["Value"]

    gx_minor = make_grid_mask(sep.outputs["X"], 0.020, 0.00032)
    gy_minor = make_grid_mask(sep.outputs["Y"], 0.020, 0.00032)
    g_minor = nt.nodes.new("ShaderNodeMath")
    g_minor.operation = "MAXIMUM"
    nt.links.new(gx_minor, g_minor.inputs[0])
    nt.links.new(gy_minor, g_minor.inputs[1])

    gx_major = make_grid_mask(sep.outputs["X"], 0.100, 0.00055)
    gy_major = make_grid_mask(sep.outputs["Y"], 0.100, 0.00055)
    g_major = nt.nodes.new("ShaderNodeMath")
    g_major.operation = "MAXIMUM"
    nt.links.new(gx_major, g_major.inputs[0])
    nt.links.new(gy_major, g_major.inputs[1])

    # Radial fade so grid stays crisp near device and fades gently into dark studio horizon
    vec_len = nt.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], vec_len.inputs[0])
    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.clamp = True
    fade.inputs["From Min"].default_value = 0.14
    fade.inputs["From Max"].default_value = 0.52
    fade.inputs["To Min"].default_value = 1.0
    fade.inputs["To Max"].default_value = 0.0
    nt.links.new(vec_len.outputs["Value"], fade.inputs["Value"])

    # Combine minor & major line intensity
    m_minor = nt.nodes.new("ShaderNodeMath")
    m_minor.operation = "MULTIPLY"
    m_minor.inputs[1].default_value = 0.38
    nt.links.new(g_minor.outputs["Value"], m_minor.inputs[0])

    g_comb = nt.nodes.new("ShaderNodeMath")
    g_comb.operation = "MAXIMUM"
    nt.links.new(m_minor.outputs["Value"], g_comb.inputs[0])
    nt.links.new(g_major.outputs["Value"], g_comb.inputs[1])

    g_faded = nt.nodes.new("ShaderNodeMath")
    g_faded.operation = "MULTIPLY"
    nt.links.new(g_comb.outputs["Value"], g_faded.inputs[0])
    nt.links.new(fade.outputs["Result"], g_faded.inputs[1])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (0.0065, 0.0080, 0.0115, 1.0)  # Deep crisp #14171D studio graphite
    mix_col.inputs["B"].default_value = (0.032, 0.044, 0.064, 1.0)     # Faint crisp drafting line
    nt.links.new(g_faded.outputs["Value"], mix_col.inputs["Factor"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    mats["studio_floor"] = m

    # 38. Explosion Guide Rods — Warm Satin Brass Dashed Axis & Cyan Dock/FPC Axis
    m, nt, bsdf = new_mat("Guide_Brass_Axis")
    set_bsdf(bsdf, "Base Color", (0.86, 0.62, 0.22, 1.0))
    set_bsdf(bsdf, "Metallic", 0.65)
    set_bsdf(bsdf, "Roughness", 0.28)
    set_bsdf(bsdf, "Emission Color", (0.88, 0.62, 0.22, 1.0))
    set_bsdf(bsdf, "Emission Strength", 1.15)
    mats["guide_brass"] = m

    m, nt, bsdf = new_mat("Guide_Cyan_Axis")
    set_bsdf(bsdf, "Base Color", (0.08, 0.72, 1.0, 1.0))
    set_bsdf(bsdf, "Emission Color", (0.08, 0.72, 1.0, 1.0))
    set_bsdf(bsdf, "Emission Strength", 2.2)
    mats["guide_cyan"] = m

    return mats


# =============================================================================
# 3. Clean BMesh & Precision Hardware Primitives (Zero use_auto_smooth!)
# =============================================================================

def finalize_mesh(obj, mat, bevel_width=0.0, bevel_segs=2, smooth=True, angle_deg=28.0):
    if mat is not None:
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            obj.data.materials[0] = mat
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    for m in list(obj.modifiers):
        if m.type in ("BEVEL", "WEIGHTED_NORMAL", "EDGE_SPLIT"):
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
    es.split_angle = math.radians(16.0)
    return obj


def bake_outer_bevel(obj, bevel_mm, segs=3, angle_deg=24.0):
    bpy.context.view_layer.update()
    for m in list(obj.modifiers):
        if m.type in ("BEVEL", "WEIGHTED_NORMAL", "EDGE_SPLIT"):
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
    es.split_angle = math.radians(16.0)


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


def make_empty(name, parent=None, loc_mm=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0)):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = tuple(c * MM for c in loc_mm)
    e.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if parent is not None:
        e.parent = parent
    return e


def make_rounded_rect_loop(w, d, r, segs=6):
    hw, hd = w * 0.5, d * 0.5
    r = min(r, hw * 0.94, hd * 0.94)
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
    bevel_mm=0.25,
    segs=6,
    angle_deg=26.0,
):
    bm = bmesh.new()
    cx, cy = center_xy
    layers = []
    if bot_inset > 0.0:
        layers.append((z0, w - 2 * bot_inset, d - 2 * bot_inset, max(0.35, r - bot_inset)))
        layers.append((z0 + bot_inset, w, d, r))
    else:
        layers.append((z0, w, d, r))
    if top_inset > 0.0:
        layers.append((z1 - top_inset, w, d, r))
        layers.append((z1, w - 2 * top_inset, d - 2 * top_inset, max(0.35, r - top_inset)))
    else:
        layers.append((z1, w, d, r))

    rings = []
    for lz, lw, ld, lr in layers:
        pts = make_rounded_rect_loop(lw, ld, lr, segs=segs)
        rings.append([bm.verts.new(((cx + x) * MM, (cy + y) * MM, lz * MM)) for (x, y) in pts])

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
    finalize_mesh(obj, mat, bevel_width=bevel_mm * MM, bevel_segs=2, angle_deg=angle_deg)
    return obj


def create_rounded_ring(name, w, d, wall_mm, z0, z1, r=4.0, center_xy=(0.0, 0.0), mat=None, parent=None, bevel_mm=0.14):
    """Create a true hollow rounded-rect perimeter ring (Diffuser Rim, O-Ring, Gasket)."""
    outer = create_rounded_slab(
        name, w, d, z0, z1, r=r, center_xy=center_xy, mat=mat, parent=parent, bevel_mm=0.0, segs=8
    )
    inner_cut = create_rounded_slab(
        f"{name}_InnerCut",
        w - 2.0 * wall_mm,
        d - 2.0 * wall_mm,
        z0 - 1.0,
        z1 + 1.0,
        r=max(0.6, r - wall_mm * 0.7),
        center_xy=center_xy,
        mat=None,
        parent=parent,
        bevel_mm=0.0,
        segs=8,
    )
    apply_boolean_cut(outer, inner_cut)
    finalize_mesh(outer, mat, bevel_width=bevel_mm * MM, bevel_segs=2)
    return outer


def create_box(name, size_mm, center_mm=(0, 0, 0), mat=None, parent=None, bevel_mm=0.0, segs=2, rot_deg=(0, 0, 0)):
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
    obj.location = tuple(c * MM for c in center_mm)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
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
    verts=28,
    mat=None,
    parent=None,
    bevel_mm=0.0,
    radius2_mm=None,
):
    bm = bmesh.new()
    r2 = radius_mm if radius2_mm is None else radius2_mm
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=verts,
        radius1=radius_mm * MM,
        radius2=r2 * MM,
        depth=depth_mm * MM,
    )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = tuple(c * MM for c in location_mm)
    obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    if parent is not None:
        obj.parent = parent
    finalize_mesh(obj, mat, bevel_width=bevel_mm * MM, bevel_segs=2)
    return obj


def create_stadium_extrusion_y(name, w_mm, h_mm, depth_y_mm, center_mm, mat=None, parent=None, segs=10, bevel_mm=0.0):
    bm = bmesh.new()
    r = h_mm * 0.5
    half_straight = max(0.0, w_mm * 0.5 - r)
    pts = []
    for i in range(segs + 1):
        a = -math.pi * 0.5 + math.pi * (i / segs)
        pts.append((half_straight + math.cos(a) * r, math.sin(a) * r))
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


def create_torx_screw(
    name,
    head_d_mm,
    head_h_mm,
    shaft_d_mm,
    shaft_l_mm,
    loc_mm,
    rot_deg=(0.0, 0.0, 0.0),
    countersunk=False,
    mat=None,
    parent=None,
):
    """Build a crisp miniature Torx fastener (countersunk or pan-head + shaft)."""
    root = make_empty(name, parent=parent, loc_mm=loc_mm, rot_deg=rot_deg)
    if countersunk:
        # Head flares downward (-Z) or upward (+Z); default shaft goes +Z, flat top at Z=0
        create_cylinder(
            f"{name}_Head",
            radius_mm=head_d_mm * 0.5,
            radius2_mm=shaft_d_mm * 0.5,
            depth_mm=head_h_mm,
            location_mm=(0.0, 0.0, head_h_mm * 0.5),
            verts=20,
            mat=mat,
            parent=root,
            bevel_mm=0.05,
        )
        create_cylinder(
            f"{name}_Shaft",
            radius_mm=shaft_d_mm * 0.5,
            depth_mm=shaft_l_mm,
            location_mm=(0.0, 0.0, head_h_mm + shaft_l_mm * 0.5),
            verts=16,
            mat=mat,
            parent=root,
            bevel_mm=0.04,
        )
    else:
        # Pan/socket head sitting at Z=0..head_h, shaft going -Z
        create_cylinder(
            f"{name}_Head",
            radius_mm=head_d_mm * 0.5,
            depth_mm=head_h_mm,
            location_mm=(0.0, 0.0, head_h_mm * 0.5),
            verts=20,
            mat=mat,
            parent=root,
            bevel_mm=0.10,
        )
        create_cylinder(
            f"{name}_Shaft",
            radius_mm=shaft_d_mm * 0.5,
            depth_mm=shaft_l_mm,
            location_mm=(0.0, 0.0, -shaft_l_mm * 0.5),
            verts=16,
            mat=mat,
            parent=root,
            bevel_mm=0.04,
        )
    return root


def build_usbc_smd_receptacle(prefix, center_mm, facing_sign_y, mats, parent):
    """Datasheet GCT USB4105-GF-A (8.94 W x 7.30 D x 3.26 H mm) stainless SMD USB-C receptacle."""
    cx, cy, cz = center_mm
    shell = create_stadium_extrusion_y(
        f"{prefix}_Shell", 8.94, 3.26, 7.30, (cx, cy, cz), mat=mats["stainless"], parent=parent, segs=10, bevel_mm=0.10
    )
    inner = create_stadium_extrusion_y(
        f"{prefix}_Inner", 8.20, 2.52, 6.20, (cx, cy + facing_sign_y * 1.0, cz), mat=None, parent=parent, segs=10
    )
    apply_boolean_cut(shell, inner)
    create_box(
        f"{prefix}_Tongue", (6.5, 4.4, 0.70), (cx, cy + facing_sign_y * 0.4, cz), mat=mats["lcp_black"], parent=parent
    )
    create_box(
        f"{prefix}_GoldPins", (5.8, 2.4, 0.80), (cx, cy + facing_sign_y * 0.9, cz), mat=mats["gold"], parent=parent
    )
    return shell


def build_ic_package(name, size_mm, center_mm, body_mat, lead_mat, parent, n_leads_x=0, n_leads_y=0, pin1_mat=None):
    """Build a datasheet QFN/SOT/SOP IC package with visible silver pads/leads and pin-1 dot."""
    sx, sy, sz = size_mm
    cx, cy, cz = center_mm
    body = create_box(name, (sx, sy, sz), (cx, cy, cz + sz * 0.5), mat=body_mat, parent=parent, bevel_mm=min(0.10, sz * 0.18))
    if pin1_mat is not None:
        r_dot = max(0.22, min(sx, sy) * 0.08)
        create_cylinder(
            f"{name}_Pin1",
            radius_mm=r_dot,
            depth_mm=0.08,
            location_mm=(cx - sx * 0.34, cy - sy * 0.34, cz + sz + 0.02),
            verts=14,
            mat=pin1_mat,
            parent=parent,
        )
    if n_leads_x > 0:
        span = sx * 0.76
        for i in range(n_leads_x):
            lx = cx - span * 0.5 + (span * i / max(1, n_leads_x - 1)) if n_leads_x > 1 else cx
            for sy_s in (-1.0, 1.0):
                create_box(
                    f"{name}_LeadX_{i}_{int(sy_s)}",
                    (max(0.22, span / max(n_leads_x * 2.1, 1)), 0.45, 0.24),
                    (lx, cy + sy_s * (sy * 0.5 + 0.14), cz + 0.12),
                    mat=lead_mat,
                    parent=parent,
                )
    if n_leads_y > 0:
        span = sy * 0.76
        for i in range(n_leads_y):
            ly = cy - span * 0.5 + (span * i / max(1, n_leads_y - 1)) if n_leads_y > 1 else cy
            for sx_s in (-1.0, 1.0):
                create_box(
                    f"{name}_LeadY_{i}_{int(sx_s)}",
                    (0.45, max(0.22, span / max(n_leads_y * 2.1, 1)), 0.24),
                    (cx + sx_s * (sx * 0.5 + 0.14), ly, cz + 0.12),
                    mat=lead_mat,
                    parent=parent,
                )
    return body


def build_sk6812_led(name, center_mm, mats, parent):
    """Datasheet SK6812MINI-E (3.2 x 2.8 x 1.1 mm) white ceramic housing + glowing cyan lens."""
    cx, cy, cz = center_mm
    create_box(f"{name}_Body", (3.2, 2.8, 1.05), (cx, cy, cz + 0.525), mat=mats["led_ceramic"], parent=parent, bevel_mm=0.08)
    create_cylinder(
        f"{name}_Lens", radius_mm=0.95, depth_mm=0.26, location_mm=(cx, cy, cz + 1.05), verts=20, mat=mats["led_emit"], parent=parent
    )


def build_0603_passive(name, center_mm, rot_z_deg, is_cap, mats, parent):
    """Datasheet 0603 SMD passive (1.6 x 0.8 x 0.65 mm) with bright solder endcaps."""
    root = make_empty(name, parent=parent, loc_mm=center_mm, rot_deg=(0.0, 0.0, rot_z_deg))
    body_mat = mats["mlcc_tan"] if is_cap else mats["lcp_black"]
    create_box(f"{name}_Core", (1.05, 0.82, 0.62), (0.0, 0.0, 0.31), mat=body_mat, parent=root)
    for sx_s in (-0.64, 0.64):
        create_box(f"{name}_Cap_{sx_s:+.1f}", (0.34, 0.85, 0.66), (sx_s, 0.0, 0.33), mat=mats["stainless"], parent=root)


def create_dashed_guide_rod(name, p0_mm, p1_mm, radius_mm, dash_mm, gap_mm, mat, parent):
    """Build a crisp architectural dashed guide rod from p0_mm to p1_mm."""
    p0 = Vector(p0_mm)
    p1 = Vector(p1_mm)
    vec = p1 - p0
    total_len = vec.length
    if total_len < 0.5:
        return None
    u = vec.normalized()
    quat = u.to_track_quat("Z", "Y")
    rot_eul = quat.to_euler()

    bm = bmesh.new()
    t = 0.0
    while t < total_len:
        t_end = min(total_len, t + dash_mm)
        seg_len = t_end - t
        if seg_len > 0.2:
            mid = p0 + u * ((t + t_end) * 0.5)
            mat_xf = Matrix.Translation(mid * MM) @ rot_eul.to_matrix().to_4x4()
            bmesh.ops.create_cone(
                bm,
                cap_ends=True,
                cap_tris=False,
                segments=12,
                radius1=radius_mm * MM,
                radius2=radius_mm * MM,
                depth=seg_len * MM,
                matrix=mat_xf,
            )
        t += dash_mm + gap_mm

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(mat)
    # Turn off shadow casting on guide lines so they never muddy shadows on parts
    obj.visible_shadow = False
    return obj


# =============================================================================
# 4. OwO Terminal R2 Internal & External Sub-Assemblies (Exact mm Scale)
# =============================================================================

def build_dayton_dma45_driver(prefix, mats, parent):
    """
    Dayton Audio DMA45-4 (46.0 x 46.0 x 26.1 mm):
      - Oriented along Z (cone facing +Z, motor pot extending down to Z = -22.0 mm)
      - Square 46x46 mm stamped matte-black flange w/ 4 corner mounting ears & foam gasket
      - Black half-roll rubber surround + spun anodized aluminum cone + copper voice coil former
      - Ferrite/neo motor pot & rear chrome backplate + 4x M2 stainless flange screws
    """
    root = make_empty(f"{prefix}_Root", parent=parent)

    # Black Poron mounting gasket under flange (Z = -1.2..0.0)
    create_rounded_ring(
        f"{prefix}_FoamGasket", 45.6, 45.6, 4.2, -1.2, 0.0, r=5.0, mat=mats["poron_foam"], parent=root, bevel_mm=0.06
    )

    # 46x46 mm square mounting flange (Z = 0.0..2.8)
    flange = create_rounded_slab(
        f"{prefix}_FrameFlange", 46.0, 46.0, 0.0, 2.8, r=5.2, mat=mats["alu_black"], parent=root, bevel_mm=0.22
    )
    hole = create_cylinder(f"{prefix}_FlangeHole", 19.2, 5.0, (0, 0, 1.4), verts=40, parent=root)
    apply_boolean_cut(flange, hole)

    # 4 corner mounting screw holes & M2 stainless screws seated slightly proud
    for sx in (-18.2, 18.2):
        for sy in (-18.2, 18.2):
            create_torx_screw(
                f"{prefix}_M2_{sx:+.0f}_{sy:+.0f}",
                head_d_mm=3.6,
                head_h_mm=1.2,
                shaft_d_mm=2.0,
                shaft_l_mm=4.5,
                loc_mm=(sx, sy, 2.9),
                mat=mats["stainless"],
                parent=root,
            )

    # Black rubber half-roll surround (torus ring around cone perimeter)
    bm_sur = bmesh.new()
    segs_maj, segs_min = 44, 14
    r_maj, r_min = 17.6, 2.4
    rings = []
    for i in range(segs_maj):
        a = 2.0 * math.pi * i / segs_maj
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j in range(segs_min):
            b = math.pi * (j / (segs_min - 1))  # Upper half roll 0..pi
            rad = r_maj + math.cos(b) * r_min
            z = 2.4 + math.sin(b) * r_min * 0.92
            ring.append(bm_sur.verts.new((ca * rad * MM, sa * rad * MM, z * MM)))
        rings.append(ring)
    for i in range(segs_maj):
        ni = (i + 1) % segs_maj
        for j in range(segs_min - 1):
            bm_sur.faces.new((rings[i][j], rings[ni][j], rings[ni][j + 1], rings[i][j + 1]))
    bmesh.ops.recalc_face_normals(bm_sur, faces=bm_sur.faces)
    smesh = bpy.data.meshes.new(f"{prefix}_Surround")
    bm_sur.to_mesh(smesh)
    bm_sur.free()
    sur_obj = bpy.data.objects.new(f"{prefix}_Surround", smesh)
    bpy.context.collection.objects.link(sur_obj)
    sur_obj.parent = root
    finalize_mesh(sur_obj, mats["speaker_rubber"], bevel_width=0.0, smooth=True)

    # Spun Aluminum Acoustic Cone (sloping down from R=15.4 @ Z=2.5 to R=6.2 @ Z=-6.5)
    bm_c = bmesh.new()
    c_segs = 44
    prof = [(15.4, 2.5), (12.2, -1.2), (8.8, -4.5), (6.2, -6.2), (3.8, -5.2), (0.0, -4.4)]
    c_rings = []
    for rad, pz in prof[:-1]:
        ring = []
        for i in range(c_segs):
            a = 2.0 * math.pi * i / c_segs
            ring.append(bm_c.verts.new((math.cos(a) * rad * MM, math.sin(a) * rad * MM, pz * MM)))
        c_rings.append(ring)
    center_v = bm_c.verts.new((0.0, 0.0, prof[-1][1] * MM))
    for ri in range(len(c_rings) - 1):
        for i in range(c_segs):
            ni = (i + 1) % c_segs
            bm_c.faces.new((c_rings[ri][i], c_rings[ri][ni], c_rings[ri + 1][ni], c_rings[ri + 1][i]))
    for i in range(c_segs):
        ni = (i + 1) % c_segs
        bm_c.faces.new((c_rings[-1][i], c_rings[-1][ni], center_v))
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    cmesh = bpy.data.meshes.new(f"{prefix}_AluCone")
    bm_c.to_mesh(cmesh)
    bm_c.free()
    cone_obj = bpy.data.objects.new(f"{prefix}_AluCone", cmesh)
    bpy.context.collection.objects.link(cone_obj)
    cone_obj.parent = root
    finalize_mesh(cone_obj, mats["speaker_cone"], bevel_width=0.0, smooth=True)

    # Open 4-spoke basket struts so the bright copper voice coil gleams clearly inside!
    for a_deg in (45, 135, 225, 315):
        a = math.radians(a_deg)
        mx, my = math.cos(a) * 14.2, math.sin(a) * 14.2
        create_box(
            f"{prefix}_BasketStrut_{a_deg}",
            (3.2, 3.2, 13.5),
            (mx, my, -6.5),
            mat=mats["alu_black"],
            parent=root,
            bevel_mm=0.2,
            rot_deg=(0, 0, a_deg),
        )

    # Visible Copper Voice Coil & Winding Former (Z = -13.0..-5.8 mm)
    create_cylinder(
        f"{prefix}_CopperVoiceCoil",
        radius_mm=9.4,
        depth_mm=7.4,
        location_mm=(0.0, 0.0, -9.5),
        verts=36,
        mat=mats["copper"],
        parent=root,
        bevel_mm=0.14,
    )

    # Neodymium / Shielded Motor Pot (Ø28.0 mm, bottom at Z = -23.3 mm -> total depth = 26.1 mm!)
    create_cylinder(
        f"{prefix}_MotorPot",
        radius_mm=14.0,
        depth_mm=10.5,
        location_mm=(0.0, 0.0, -17.8),
        verts=36,
        mat=mats["alu_gunmetal"],
        parent=root,
        bevel_mm=0.35,
    )
    create_cylinder(
        f"{prefix}_MotorBackplate",
        radius_mm=12.6,
        depth_mm=1.2,
        location_mm=(0.0, 0.0, -22.7),
        verts=36,
        mat=mats["stainless"],
        parent=root,
        bevel_mm=0.15,
    )

    # Gold solder terminal tabs
    for sx in (-4.5, 4.5):
        create_box(f"{prefix}_Term_{sx:+.1f}", (2.2, 5.2, 0.6), (sx, -16.8, -11.0), mat=mats["gold"], parent=root)

    return root


def build_dayton_dma45_pr(prefix, mats, parent):
    """
    Dayton Audio DMA45-PR (46.0 x 46.0 x 8.5 mm slim passive radiator):
      - Matching 46x46 mm square matte-black frame + foam gasket
      - Rubber half-roll surround + spun aluminum passive diaphragm
      - Rear machined brass mass-tuning disc visible on back!
    """
    root = make_empty(f"{prefix}_Root", parent=parent)

    create_rounded_ring(
        f"{prefix}_FoamGasket", 45.6, 45.6, 4.2, -1.0, 0.0, r=5.0, mat=mats["poron_foam"], parent=root, bevel_mm=0.06
    )
    flange = create_rounded_slab(
        f"{prefix}_Frame", 46.0, 46.0, 0.0, 2.6, r=5.2, mat=mats["alu_black"], parent=root, bevel_mm=0.22
    )
    hole = create_cylinder(f"{prefix}_Hole", 19.2, 5.0, (0, 0, 1.3), verts=40, parent=root)
    apply_boolean_cut(flange, hole)

    # Rubber surround ring
    create_cylinder(
        f"{prefix}_SurroundOuter", 19.2, 2.2, (0, 0, 2.2), verts=40, mat=mats["speaker_rubber"], parent=root, bevel_mm=0.6
    )
    # Spun aluminum passive diaphragm
    create_cylinder(
        f"{prefix}_Diaphragm", 15.6, 1.8, (0, 0, 1.9), verts=40, mat=mats["speaker_cone"], parent=root, bevel_mm=0.28
    )
    # Recessed center aluminum dustcap
    create_cylinder(
        f"{prefix}_CenterCap", 7.8, 0.8, (0, 0, 2.55), verts=32, mat=mats["alu_raw"], parent=root, bevel_mm=0.18
    )
    # Rear brass tuning mass disc
    create_cylinder(
        f"{prefix}_BrassMass", 11.5, 4.2, (0, 0, -2.1), verts=32, mat=mats["brass"], parent=root, bevel_mm=0.24
    )
    return root


def build_terminal_motherboard(mats, parent):
    """
    Single Modular Motherboard (70.0 W x 74.0 D x 1.6 mm matte-green 4-layer FR-4):
      Centered at X=0, Y=41.0 mm (spans Y = 4.0..78.0 mm), Z_local = 0.0..1.6 mm.
      Populated with ALL real datasheet-sized Tier-1 parts!
    """
    root = make_empty("Term_Motherboard_Root", parent=parent)
    Z_TOP = 1.6

    # 1. Green FR-4 PCB Substrate (70.0 x 74.0 x 1.6 mm, rounded R = 2.8 mm)
    create_rounded_slab(
        "PCB_Terminal_FR4",
        70.0,
        74.0,
        0.0,
        Z_TOP,
        r=2.8,
        center_xy=(0.0, 41.0),
        mat=mats["pcb_green"],
        parent=root,
        bevel_mm=0.12,
    )

    # 4 corner ENIG gold mounting rings
    for mx in (-30.5, 30.5):
        for my in (9.0, 73.0):
            create_cylinder(f"PCB_MntPad_{mx:+.0f}_{my:.0f}", 2.6, 0.12, (mx, my, Z_TOP + 0.04), verts=20, mat=mats["gold"], parent=root)
            create_cylinder(f"PCB_MntHole_{mx:+.0f}_{my:.0f}", 1.15, 0.18, (mx, my, Z_TOP + 0.05), verts=16, mat=mats["lcp_black"], parent=root)

    # Subtle copper bus traces & silkscreen modular sub-block divider borders
    trace_lines = [
        ((-12.0, 34.0), (14.0, 0.55)),
        ((4.0, 52.0), (18.0, 0.55)),
        ((14.0, 62.0), (0.60, 18.0)),
        ((-16.0, 65.0), (0.60, 12.0)),
        ((0.0, 32.0), (0.65, 44.0)),
        ((-22.0, 16.0), (22.0, 0.55)),
        ((18.0, 32.0), (0.55, 22.0)),
    ]
    for i, ((tx, ty), (tw, td)) in enumerate(trace_lines):
        create_box(f"PCB_Trace_{i}", (tw, td, 0.06), (tx, ty, Z_TOP + 0.03), mat=mats["pcb_trace"], parent=root)

    # Crisp white silkscreen sub-block borders (MCU / USB Hub / Power / Audio / Dock)
    silk_boxes = [
        ((-24.5, 36.0), (20.2, 27.6)),  # ESP32-S3 zone
        ((16.5, 49.0), (22.0, 22.0)),   # USB Hub / CP2102N zone
        ((0.0, 32.0), (20.0, 20.0)),    # Power & Display Rails zone
        ((22.5, 23.5), (17.0, 15.0)),   # Audio MAX98357A zone
    ]
    for idx, ((bx, by), (bw, bd)) in enumerate(silk_boxes):
        for dy in (-bd * 0.5, bd * 0.5):
            create_box(f"Silk_H_{idx}_{dy:+.1f}", (bw, 0.25, 0.05), (bx, by + dy, Z_TOP + 0.025), mat=mats["silkscreen"], parent=root)
        for dx in (-bw * 0.5, bw * 0.5):
            create_box(f"Silk_V_{idx}_{dx:+.1f}", (0.25, bd, 0.05), (bx + dx, by, Z_TOP + 0.025), mat=mats["silkscreen"], parent=root)

    # 2. ESP32-S3-WROOM-1-N16R8 (18.0 x 25.5 x 3.1 mm) on left wing, PCB antenna facing -X Diffuser Rim!
    # Rotate 90 deg so 25.5 mm length spans X=-34.5..-9.0? Better: along Y or X so antenna edge faces -X rim!
    # Width along X = 25.5 mm (X = -34.2..-8.7), Y = 36.0 (Y = 27.0..45.0): antenna tip at X = -34.2..-27.5 facing -X Diffuser Rim!
    esp_cx, esp_cy = -21.5, 36.0
    create_box("ESP32_Substrate", (25.5, 18.0, 0.80), (esp_cx, esp_cy, Z_TOP + 0.40), mat=mats["esp_substrate"], parent=root, bevel_mm=0.06)
    # Brushed silver RF Shield Can (18.0 x 16.0 x 2.3 mm on inner side, leaving 7.0 mm PCB antenna exposed at -X!)
    create_box(
        "ESP32_RF_Shield",
        (17.8, 15.8, 2.30),
        (esp_cx + 3.4, esp_cy, Z_TOP + 0.80 + 1.15),
        mat=mats["rf_shield"],
        parent=root,
        bevel_mm=0.22,
    )
    # Golden PCB meander antenna trace on exposed -X nose!
    for i, ax in enumerate((-32.8, -31.0, -29.2)):
        create_box(f"ESP32_AntV_{i}", (0.55, 11.5, 0.08), (ax, esp_cy, Z_TOP + 0.84), mat=mats["gold"], parent=root)
    create_box("ESP32_AntH1", (2.4, 0.55, 0.08), (-31.9, esp_cy + 5.5, Z_TOP + 0.84), mat=mats["gold"], parent=root)
    create_box("ESP32_AntH2", (2.4, 0.55, 0.08), (-30.1, esp_cy - 5.5, Z_TOP + 0.84), mat=mats["gold"], parent=root)
    # Castellated side pads
    for i in range(9):
        py = esp_cy - 7.2 + i * 1.8
        create_box(f"ESP32_PadR_{i}", (0.6, 0.7, 0.45), (esp_cx + 12.8, py, Z_TOP + 0.22), mat=mats["gold"], parent=root)

    # 3. Microchip USB2514B (6.0 x 6.0 x 0.9 mm QFN-36) + 24.000 MHz Crystal (3.2 x 2.5 mm)
    build_ic_package("IC_USB2514B", (6.0, 6.0, 0.95), (13.0, 52.0, Z_TOP), mats["ic_logic"], mats["stainless"], root, 9, 9, mats["silkscreen"])
    create_box("XTAL_24MHz_Body", (3.2, 2.5, 0.75), (20.5, 53.5, Z_TOP + 0.375), mat=mats["gold"], parent=root, bevel_mm=0.06)

    # 4. Silicon Labs CP2102N (4.0 x 4.0 x 0.85 mm QFN-28) + 2x MMBT3904 SOT-23
    build_ic_package("IC_CP2102N", (4.0, 4.0, 0.85), (22.5, 44.0, Z_TOP), mats["ic_logic"], mats["stainless"], root, 7, 7, mats["silkscreen"])
    build_ic_package("Q_MMBT3904_1", (2.9, 1.6, 1.0), (22.0, 38.2, Z_TOP), mats["ic_logic"], mats["stainless"], root, 2, 0)
    build_ic_package("Q_MMBT3904_2", (2.9, 1.6, 1.0), (26.0, 38.2, Z_TOP), mats["ic_logic"], mats["stainless"], root, 2, 0)

    # 5. ADI MAX98357A (3.0 x 3.0 x 0.8 mm TQFN-16) + 470 uF Cap (Ø6.3 x 5.8 mm) + JST-GH 2-Pin Speaker Header
    build_ic_package("IC_MAX98357A", (3.0, 3.0, 0.85), (19.0, 24.5, Z_TOP), mats["ic_audio"], mats["stainless"], root, 4, 4, mats["silkscreen"])
    # 470 uF SMD Radial Electrolytic/Polymer Cap
    create_box("Cap470_Base", (6.6, 6.6, 0.65), (27.2, 22.5, Z_TOP + 0.325), mat=mats["lcp_black"], parent=root, bevel_mm=0.08)
    create_cylinder("Cap470_Can", 3.15, 5.4, (27.2, 22.5, Z_TOP + 3.25), verts=28, mat=mats["cap_alu"], parent=root, bevel_mm=0.18)
    create_box("Cap470_Polarity", (5.4, 1.6, 0.14), (27.2, 24.3, Z_TOP + 5.95), mat=mats["cap_teal"], parent=root)
    # 2-Pin White JST-GH Speaker Header
    create_box("JST_Speaker_Body", (5.2, 3.6, 2.8), (15.5, 17.5, Z_TOP + 1.4), mat=mats["zif_cream"], parent=root, bevel_mm=0.10)
    for sx in (-0.8, 0.8):
        create_cylinder(f"JST_Pin_{sx:+.1f}", 0.25, 2.2, (15.5 + sx, 17.5, Z_TOP + 1.5), verts=12, mat=mats["gold"], parent=root)

    # 6. Power & Display Rails:
    #    - TI TPS562201 (SOT-23-6) + 4.0 x 4.0 x 2.0 mm Shielded Inductor
    #    - TI LM27762DSSR (3.0 x 2.0 mm WSON-12)
    #    - TI TPS7A2033 (SOT-23-5)
    #    - 2x TI TPS2553 (Port 1 + Port 4) + 3rd soft-start TPS2553
    #    - 3x ST USBLC6-2SC6 (Host + Port 1 + Port 4)
    #    - TI SN74LV1T34 (RGB level shifter)
    #    - TI DRV5032 (Hall dock presence sensor)
    build_ic_package("IC_TPS562201", (2.9, 1.6, 1.1), (-1.5, 23.0, Z_TOP), mats["ic_power"], mats["stainless"], root, 3, 0)
    create_box("L_Power_4x4", (4.0, 4.0, 2.1), (4.5, 23.0, Z_TOP + 1.05), mat=mats["ferrite"], parent=root, bevel_mm=0.18)
    create_box("L_Power_PadL", (0.55, 3.4, 2.15), (2.3, 23.0, Z_TOP + 1.05), mat=mats["stainless"], parent=root)
    create_box("L_Power_PadR", (0.55, 3.4, 2.15), (6.7, 23.0, Z_TOP + 1.05), mat=mats["stainless"], parent=root)

    build_ic_package("IC_LM27762DSSR", (3.0, 2.0, 0.85), (-2.0, 38.0, Z_TOP), mats["ic_power"], mats["stainless"], root, 6, 0, mats["silkscreen"])
    build_ic_package("IC_TPS7A2033", (2.9, 1.6, 1.05), (-2.0, 31.0, Z_TOP), mats["ic_power"], mats["stainless"], root, 3, 0)

    build_ic_package("IC_TPS2553_Port1", (2.9, 1.6, 1.1), (-15.5, 62.0, Z_TOP), mats["ic_power"], mats["stainless"], root, 3, 0)
    build_ic_package("IC_TPS2553_Port4", (2.9, 1.6, 1.1), (-11.5, 13.5, Z_TOP), mats["ic_power"], mats["stainless"], root, 3, 0)
    build_ic_package("IC_TPS2553_SoftStart", (2.9, 1.6, 1.1), (19.0, 31.0, Z_TOP), mats["ic_power"], mats["stainless"], root, 3, 0)

    build_ic_package("IC_USBLC6_Host", (2.9, 1.6, 1.0), (16.0, 66.5, Z_TOP), mats["ic_audio"], mats["stainless"], root, 3, 0)
    build_ic_package("IC_USBLC6_Port1", (2.9, 1.6, 1.0), (-16.0, 66.5, Z_TOP), mats["ic_audio"], mats["stainless"], root, 3, 0)
    build_ic_package("IC_USBLC6_Port4", (2.9, 1.6, 1.0), (-6.5, 10.5, Z_TOP), mats["ic_audio"], mats["stainless"], root, 3, 0)

    build_ic_package("IC_SN74LV1T34", (2.9, 1.6, 1.0), (-26.0, 15.0, Z_TOP), mats["ic_power"], mats["stainless"], root, 3, 0)
    build_ic_package("IC_DRV5032_Hall", (2.9, 1.4, 1.0), (9.5, 9.2, Z_TOP), mats["ic_audio"], mats["gold"], root, 2, 0)

    # 7. 6x SK6812MINI-E Addressable RGB LEDs around PCB perimeter (facing Diffuser Rim!)
    led_coords = [
        (-28.0, 7.2),
        (28.0, 7.2),
        (-32.2, 56.0),
        (32.2, 56.0),
        (-28.0, 73.5),
        (28.0, 73.5),
    ]
    for i, (lx, ly) in enumerate(led_coords, start=1):
        build_sk6812_led(f"Term_RGB_LED_{i}", (lx, ly, Z_TOP), mats, root)

    # 8. 2x Rear GCT USB4105 Stainless USB-C Receptacles (X = ±16.0 mm, Y = 74.8 mm, facing +Y)
    build_usbc_smd_receptacle("PCB_USBC_Host", (16.0, 74.8, Z_TOP + 1.63), +1.0, mats, root)
    build_usbc_smd_receptacle("PCB_USBC_HubPort1", (-16.0, 74.8, Z_TOP + 1.63), +1.0, mats, root)

    # 9. Rear-Center Hirose FH35C-45S / 20-pin Static Spine QSPI FPC ZIF Connector (X = 0, Y = 60.5 mm)
    create_box("ZIF_Spine_Body", (14.6, 4.0, 1.15), (0.0, 60.5, Z_TOP + 0.575), mat=mats["zif_cream"], parent=root, bevel_mm=0.08)
    create_box("ZIF_Spine_FlipLatch", (13.4, 1.6, 0.65), (0.0, 61.9, Z_TOP + 1.25), mat=mats["lcp_black"], parent=root, bevel_mm=0.06)
    for i in range(15):
        px = -6.0 + i * (12.0 / 14.0)
        create_box(f"ZIF_Pin_{i}", (0.28, 0.9, 0.20), (px, 58.3, Z_TOP + 0.10), mat=mats["gold"], parent=root)

    # 10. Front Mill-Max 829-22-004 4-Pin Right-Angle Spring Pogo Header (X = 0, Y = 5.2 mm)
    create_box("PCB_MillMax_Body", (12.2, 5.2, 3.2), (0.0, 5.2, Z_TOP + 1.6), mat=mats["lcp_black"], parent=root, bevel_mm=0.12)
    for i, px in enumerate((-3.81, -1.27, 1.27, 3.81), start=1):
        create_cylinder(f"PCB_PogoBarrel_{i}", 0.72, 2.2, (px, 2.0, Z_TOP + 1.6), (90, 0, 0), 20, mats["gold"], root, 0.06)
        create_cylinder(f"PCB_PogoPlunger_{i}", 0.44, 2.0, (px, 0.4, Z_TOP + 1.6), (90, 0, 0), 20, mats["gold"], root, 0.12)
        create_box(f"PCB_PogoTail_{i}", (0.75, 1.4, 0.45), (px, 8.2, Z_TOP + 0.22), mat=mats["gold"], parent=root)

    # 11. Flanking 2x Ø6x3 mm Nickel N52 Alignment Magnets at Front Dock Edge (X = ±22.0 mm, Y = 4.2 mm)
    for side, mx in (("L", -22.0), ("R", 22.0)):
        create_cylinder(
            f"PCB_DockMagnet_{side}",
            radius_mm=3.0,
            depth_mm=3.0,
            location_mm=(mx, 4.2, Z_TOP + 1.8),
            rotation_deg=(90.0, 0.0, 0.0),
            verts=28,
            mat=mats["nickel"],
            parent=root,
            bevel_mm=0.14,
        )

    # 12. Consolidated 0603 Passives (clean realistic clusters around power, USB, audio, display rails)
    passives = [
        ((-5.8, 22.5), 0, True), ((-5.8, 24.4), 0, True), ((0.8, 26.5), 90, False),
        ((-5.5, 37.5), 90, True), ((-5.5, 40.0), 90, True), ((2.0, 38.0), 90, True),
        ((1.8, 31.0), 0, True), ((4.2, 31.0), 0, True),
        ((9.0, 50.5), 90, True), ((9.0, 53.5), 90, False), ((17.5, 48.0), 0, False),
        ((16.5, 24.5), 90, True), ((22.2, 24.5), 90, True), ((22.2, 27.2), 0, False),
        ((-12.5, 65.5), 0, False), ((12.5, 65.5), 0, False),
        ((-3.0, 56.5), 90, False), ((-1.0, 56.5), 90, False), ((1.0, 56.5), 90, False), ((3.0, 56.5), 90, False),
        ((-9.5, 17.5), 0, True), ((6.5, 11.5), 0, False),
    ]
    for i, ((px, py), rz, is_cap) in enumerate(passives):
        build_0603_passive(f"Term_P0603_{i}", (px, py, Z_TOP), rz, is_cap, mats, root)

    return root


def create_stepped_base_alu_hollow(name, mats, parent):
    """
    Stepped CNC Matte-Black 6061 Aluminum Base Shell (78.0 W x 82.0 D mm):
      - 20.0 mm front dock nose (Y = 0..16 mm) -> 63.4 deg chamfered step (Y = 16..24 mm) -> 36.0 mm rear deck (Y = 24..82 mm)
      - Hollowed CNC interior cavity so exploded view shows real wall thickness!
      - Front 1.0 mm CNC alignment lip, pogo pocket, N52 magnet bores, dual rear USB-C ports, micro-perforated rear grille!
    """
    base_obj = create_rounded_slab(
        name, 78.0, 82.0, 8.5, 36.0, r=4.5, bot_inset=0.25, center_xy=(0.0, 41.0), mat=mats["alu_black"], parent=parent, bevel_mm=0.0, segs=8
    )

    # Cut front stepped terrace (20 mm front -> 63.4 deg step -> 36 mm rear)
    bm = bmesh.new()
    prof_yz = [(-3.0, 20.0), (16.0, 20.0), (24.0, 36.0), (24.0, 39.0), (-3.0, 39.0)]
    x_half = 44.0
    rl = [bm.verts.new((-x_half * MM, y * MM, z * MM)) for (y, z) in prof_yz]
    rr = [bm.verts.new((+x_half * MM, y * MM, z * MM)) for (y, z) in prof_yz]
    for i in range(len(prof_yz)):
        ni = (i + 1) % len(prof_yz)
        bm.faces.new((rl[i], rl[ni], rr[ni], rr[i]))
    bm.faces.new(list(reversed(rl)))
    bm.faces.new(rr)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cmesh = bpy.data.meshes.new("StepCut")
    bm.to_mesh(cmesh)
    bm.free()
    step_cutter = bpy.data.objects.new("StepCut", cmesh)
    bpy.context.collection.objects.link(step_cutter)
    step_cutter.parent = parent
    apply_boolean_cut(base_obj, step_cutter)

    # Bake crisp 0.55 mm CNC micro-chamfer on outer step edges BEFORE interior/port cutouts
    bake_outer_bevel(base_obj, bevel_mm=0.55, segs=3, angle_deg=24.0)

    # Hollow underside acoustic/PCB bay (leaves 2.4 mm walls & 2.0 mm top deck)
    rear_cav = create_rounded_slab(
        "RearCavityCut", 72.8, 56.0, 6.5, 33.8, r=3.0, center_xy=(0.0, 51.5), mat=None, parent=parent, bevel_mm=0.0, segs=6
    )
    apply_boolean_cut(base_obj, rear_cav)
    front_cav = create_rounded_slab(
        "FrontCavityCut", 72.8, 22.0, 6.5, 17.8, r=3.0, center_xy=(0.0, 14.0), mat=None, parent=parent, bevel_mm=0.0, segs=6
    )
    apply_boolean_cut(base_obj, front_cav)

    # Front pogo pocket & 2x N52 magnet cutouts
    pogo_cut = create_box("Base_PogoCut", (12.4, 3.8, 3.4), (0.0, 0.8, 15.6), parent=parent)
    apply_boolean_cut(base_obj, pogo_cut)
    for mx in (-22.0, 22.0):
        mcut = create_cylinder(f"Base_MagCut_{mx:+.0f}", 3.15, 3.4, (mx, 0.8, 15.6), (90, 0, 0), 28, parent=parent)
        apply_boolean_cut(base_obj, mcut)

    # Dual rear USB-C port stadium cutouts (X = ±16.0, Y = 82.0, Z = 13.5)
    for ux in (-16.0, 16.0):
        ucut = create_stadium_extrusion_y(f"Base_USBCCut_{ux:+.0f}", 9.45, 3.65, 6.0, (ux, 80.5, 13.5), parent=parent)
        apply_boolean_cut(base_obj, ucut)

    # Rear micro-perforated acoustic grille recess (56.0 x 10.5 mm at Z = 22.0..32.5)
    gcut = create_rounded_slab("Base_GrilleCut", 56.0, 2.2, 22.0, 32.5, r=1.8, center_xy=(0.0, 81.6), parent=parent, bevel_mm=0.0)
    apply_boolean_cut(base_obj, gcut)

    # Front 1.0 mm CNC alignment lip (part of base shell)
    create_box("Base_AlignLip_1mm", (31.0, 1.05, 1.30), (0.0, -0.50, 10.75), mat=mats["alu_black"], parent=parent, bevel_mm=0.22)

    # Rear micro-perforated acoustic grille plate with crisp machined slot/dot texture
    create_box("Base_GrilleBack", (55.4, 0.6, 10.0), (0.0, 80.7, 27.25), mat=mats["acoustic_mesh"], parent=parent)
    for gx in range(-24, 25, 4):
        for gz in (24.0, 27.25, 30.5):
            create_cylinder(
                f"GrillePerf_{gx}_{gz:.1f}", 0.72, 0.35, (float(gx), 81.15, gz), (90, 0, 0), 12, mats["alu_gunmetal"], parent
            )

    # Top deck spine mounting slot collar (Y = 58.9, Z = 36.0)
    create_rounded_slab(
        "Base_SpineCollar", 25.4, 11.2, 35.6, 36.6, r=2.0, top_inset=0.25, center_xy=(0.0, 58.9), mat=mats["alu_gunmetal"], parent=parent, bevel_mm=0.14
    )

    return base_obj


def build_swept_spine_parts(mats, spine_parent, fpc_parent, cover_parent):
    """
    Build the 3 exploded layers of the Swept CNC Aluminum Stand Spine:
      1. Spine bar (22.0 W x 7.5 mm thick, ~40.5 mm run) WITH real milled rear FPC channel (10.4 W x 2.6 D mm)!
      2. 39-41 mm Copper-Orange Static QSPI FPC Ribbon seated cleanly inside the milled channel w/ gold fingers!
      3. Flush anodized rear spine cover plate (11.6 x 30.0 x 1.0 mm) + 2x M1.6 Torx screws!
    Returns (p_bot, p_top, u_axis, n_thick) in mm for accurate normal-axis explosion!
    """
    p_bot = Vector((0.0, 59.5, 34.8))
    p_top = Vector((0.0, 45.8, 71.1))
    axis = p_top - p_bot
    length = axis.length
    mid = (p_bot + p_top) * 0.5
    u_axis = axis.normalized()
    n_thick = Vector((0.0, u_axis.z, -u_axis.y)).normalized()  # Rear-facing normal (+Y, +Z)
    x_right = Vector((1.0, 0.0, 0.0))

    hw, ht, hl = 22.0 * 0.5, 7.5 * 0.5, length * 0.5

    def make_oriented_box(name, cx_w, cy_t, cz_l, center_pt, mat, parent, bevel_mm=0.0):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            pos = center_pt + x_right * (v.co.x * cx_w) + n_thick * (v.co.y * cy_t) + u_axis * (v.co.z * cz_l)
            v.co = pos * MM
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.parent = parent
        finalize_mesh(obj, mat, bevel_width=bevel_mm * MM, bevel_segs=2)
        return obj

    # 1. Swept Spine Bar + Real Milled Rear FPC Channel
    spine = make_oriented_box("Terminal_SweptSpine", 22.0, 7.5, length, mid, mats["alu_black"], spine_parent, bevel_mm=0.0)
    bake_outer_bevel(spine, bevel_mm=0.58, segs=3, angle_deg=24.0)

    # Mill deep FPC channel groove along rear face (10.4 W x 3.2 D x 33.5 L mm)
    chan_cut = make_oriented_box(
        "Spine_FPCChannelCut", 10.4, 3.6, length - 4.0, mid + n_thick * (ht - 1.2), None, spine_parent
    )
    apply_boolean_cut(spine, chan_cut)

    # Step recess for flush rear cover plate (12.0 W x 1.2 D x 30.8 L mm)
    cov_cut = make_oriented_box(
        "Spine_CoverRecessCut", 12.0, 1.5, 30.8, mid + n_thick * (ht - 0.45), None, spine_parent
    )
    apply_boolean_cut(spine, cov_cut)

    # 2. Copper-Orange Static QSPI FPC Ribbon (~40 mm run w/ top & bottom bend tails + gold contact fingers!)
    # Build continuous curved ribbon mesh along spine channel with S-bend tails into Motherboard & Display Head
    fpc_w = 8.4
    fpc_t = 0.28
    # Waypoints in mm along centerline of ribbon:
    # Bottom ZIF tail -> enters base -> runs up spine channel -> bends into head rear ZIF
    fpc_pts = [
        p_bot + n_thick * 0.2 - u_axis * 4.5 + Vector((0, 2.2, 0)),
        p_bot + n_thick * 1.4 - u_axis * 1.5,
        p_bot + n_thick * 1.9 + u_axis * 3.0,
        mid + n_thick * 1.9,
        p_top + n_thick * 1.9 - u_axis * 3.0,
        p_top + n_thick * 0.8 + u_axis * 1.0,
        p_top - n_thick * 2.8 + u_axis * 2.2,
    ]
    # Subdivide smoothly via Catmull-Rom / quadratic sampling
    dense = []
    for i in range(len(fpc_pts) - 1):
        a, b = fpc_pts[i], fpc_pts[i + 1]
        for s in range(6):
            dense.append(a.lerp(b, s / 6.0))
    dense.append(fpc_pts[-1])

    bm_f = bmesh.new()
    rings = []
    for idx, pt in enumerate(dense):
        if idx == 0:
            tang = (dense[1] - dense[0]).normalized()
        elif idx == len(dense) - 1:
            tang = (dense[-1] - dense[-2]).normalized()
        else:
            tang = (dense[idx + 1] - dense[idx - 1]).normalized()
        norm = x_right.cross(tang).normalized()
        v0 = bm_f.verts.new((pt - x_right * (fpc_w * 0.5) - norm * (fpc_t * 0.5)) * MM)
        v1 = bm_f.verts.new((pt + x_right * (fpc_w * 0.5) - norm * (fpc_t * 0.5)) * MM)
        v2 = bm_f.verts.new((pt + x_right * (fpc_w * 0.5) + norm * (fpc_t * 0.5)) * MM)
        v3 = bm_f.verts.new((pt - x_right * (fpc_w * 0.5) + norm * (fpc_t * 0.5)) * MM)
        rings.append((v0, v1, v2, v3))

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            nk = (k + 1) % 4
            bm_f.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
    bm_f.faces.new(list(reversed(rings[0])))
    bm_f.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    fmesh = bpy.data.meshes.new("Static_QSPI_FPC_Ribbon")
    bm_f.to_mesh(fmesh)
    bm_f.free()
    fpc_obj = bpy.data.objects.new("Static_QSPI_FPC_Ribbon", fmesh)
    bpy.context.collection.objects.link(fpc_obj)
    fpc_obj.parent = fpc_parent
    finalize_mesh(fpc_obj, mats["fpc_orange"], bevel_width=0.0, smooth=True)

    # Gold ZIF contact fingers at both ends + polyimide stiffener strip
    make_oriented_box("FPC_GoldFingers_Bot", 8.2, 0.36, 3.0, fpc_pts[0] + u_axis * 1.2, mats["gold"], fpc_parent)
    make_oriented_box("FPC_GoldFingers_Top", 8.2, 0.36, 3.0, fpc_pts[-1] - n_thick * 0.2, mats["gold"], fpc_parent)
    make_oriented_box("FPC_Stiffener", 8.6, 0.42, 16.0, mid + n_thick * 2.15, mats["fpc_orange"], fpc_parent)

    # 3. Flush Anodized Rear Spine Cover Plate (11.6 x 30.0 x 1.0 mm) + 2x M1.6 Torx Screws!
    make_oriented_box("Terminal_SpineFPCCover", 11.6, 1.0, 30.0, mid + n_thick * (ht - 0.15), mats["alu_gunmetal"], cover_parent, bevel_mm=0.14)

    # 2x M1.6 Torx Screws oriented along n_thick (entering from rear face into spine)
    # Build screw rotation aligning local +Z along n_thick
    n_rot = n_thick.to_track_quat("Z", "X").to_euler()
    n_rot_deg = tuple(math.degrees(a) for a in n_rot)
    screw_objs = []
    for s_off in (-11.5, 11.5):
        sp = mid + u_axis * s_off + n_thick * (ht + 0.55)
        sc = create_torx_screw(
            f"Spine_M1p6_Torx_{s_off:+.0f}",
            head_d_mm=3.0,
            head_h_mm=0.95,
            shaft_d_mm=1.6,
            shaft_l_mm=3.6,
            loc_mm=(sp.x, sp.y, sp.z),
            rot_deg=n_rot_deg,
            countersunk=False,
            mat=mats["stainless"],
            parent=cover_parent,
        )
        screw_objs.append(sc)

    return p_bot, p_top, u_axis, n_thick, screw_objs


def build_display_head_layers(mats, head_root):
    """
    Build the 4 Razor-Thin 9.5 mm Floating Display Head Sub-Tiers in head_root local coords
    (tilted 16.0 deg upward around X; local -Y = front screen face, local +Y = rear):
      - Head_T10a_Backplate  : Thin CNC rear backplate (58.8 x 40.8 x 1.2 mm) + spine boss + 4x M1.6 screws
      - Head_T10b_Frame      : Pure 3-axis CNC 9.5 mm unibody frame (66.0 x 48.0 x 9.5 mm) w/ hollow window!
      - Head_T10c_AMOLED     : 2.41" BOE B024JMV-N50-6DP0 bare AMOLED (51.56 x 38.72 x 0.90 mm) + active glow
      - Head_T10d_CoverGlass : Flush glossy dark optical cover glass (63.0 x 45.0 x 0.75 mm) w/ dark AR frit!
    """
    HEAD_W, HEAD_H, HEAD_T = 66.0, 48.0, 9.5

    t_back = make_empty("Head_T10a_Backplate", parent=head_root)
    t_frame = make_empty("Head_T10b_Frame", parent=head_root)
    t_amoled = make_empty("Head_T10c_AMOLED", parent=head_root)
    t_glass = make_empty("Head_T10d_CoverGlass", parent=head_root)

    def create_vplate(name, w, h, y0, y1, r, mat, parent, bevel_mm=0.0, front_inset=0.0, back_inset=0.0):
        bm = bmesh.new()
        layers = []
        if front_inset > 0.0:
            layers.append((y0, w - 2 * front_inset, h - 2 * front_inset, max(0.4, r - front_inset)))
            layers.append((y0 + front_inset, w, h, r))
        else:
            layers.append((y0, w, h, r))
        if back_inset > 0.0:
            layers.append((y1 - back_inset, w, h, r))
            layers.append((y1, w - 2 * back_inset, h - 2 * back_inset, max(0.4, r - back_inset)))
        else:
            layers.append((y1, w, h, r))

        rings = []
        for ly, lw, lh, lr in layers:
            pts = make_rounded_rect_loop(lw, lh, lr, segs=8)
            rings.append([bm.verts.new((x * MM, ly * MM, z * MM)) for (x, z) in pts])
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
        obj.parent = parent
        finalize_mesh(obj, mat, bevel_width=bevel_mm * MM, bevel_segs=2)
        return obj

    # 1. Pure 3-Axis CNC 9.5 mm Ultra-Slim Anodized Display Frame (hollowed!)
    frame = create_vplate(
        "Display_Frame_9p5mm", HEAD_W, HEAD_H, -HEAD_T * 0.5, +HEAD_T * 0.5, 3.4, mats["alu_black"], t_frame,
        bevel_mm=0.0, front_inset=0.55, back_inset=0.65
    )
    bake_outer_bevel(frame, bevel_mm=0.30, segs=3, angle_deg=24.0)
    # Front glass pocket (63.2 x 45.2)
    gcut = create_vplate("Frame_GlassCut", 63.2, 45.2, -HEAD_T * 0.5 - 1.0, -HEAD_T * 0.5 + 1.0, 2.5, None, t_frame)
    apply_boolean_cut(frame, gcut)
    # Center AMOLED & electronics bay pocket (53.2 x 40.2 through-recess to rear backplate)
    acut = create_vplate("Frame_AMOLEDCut", 53.2, 40.2, -HEAD_T * 0.5 - 0.2, +HEAD_T * 0.5 + 0.5, 1.6, None, t_frame)
    apply_boolean_cut(frame, acut)
    # Rear backplate lip recess (59.2 x 41.2)
    bcut = create_vplate("Frame_BackCut", 59.2, 41.2, +HEAD_T * 0.5 - 1.4, +HEAD_T * 0.5 + 1.0, 2.0, None, t_frame)
    apply_boolean_cut(frame, bcut)

    # 2. Rear Aluminum Backplate (58.8 x 40.8 x 1.2 mm) + Spine Boss + 4x M1.6 Perimeter Torx Screws
    create_vplate(
        "Display_RearBackplate", 58.8, 40.8, +HEAD_T * 0.5 - 1.2, +HEAD_T * 0.5 + 0.05, 2.0, mats["alu_gunmetal"], t_back, bevel_mm=0.14
    )
    create_vplate(
        "Display_SpineBoss", 24.6, 14.6, +HEAD_T * 0.5 - 0.1, +HEAD_T * 0.5 + 1.4, 2.0, mats["alu_black"], t_back, bevel_mm=0.20
    )
    # Small FPC pass-through slot in rear boss
    create_box("Display_Backplate_FPCSlot", (10.0, 1.8, 2.2), (0.0, +HEAD_T * 0.5 + 0.65, -2.5), mat=mats["acoustic_mesh"], parent=t_back)
    for sx in (-25.0, 25.0):
        for sz in (-16.0, 16.0):
            create_torx_screw(
                f"Display_M1p6_{sx:+.0f}_{sz:+.0f}",
                head_d_mm=2.8,
                head_h_mm=0.8,
                shaft_d_mm=1.6,
                shaft_l_mm=3.2,
                loc_mm=(sx, +HEAD_T * 0.5 + 0.2, sz),
                rot_deg=(-90.0, 0.0, 0.0),
                mat=mats["stainless"],
                parent=t_back,
            )

    # 3. 2.41" BOE B024JMV-N50-6DP0 Bare AMOLED (51.56 x 38.72 x 0.90 mm)
    # Bare glass substrate
    create_vplate(
        "BOE_AMOLED_Substrate", 51.56, 38.72, -HEAD_T * 0.5 + 1.10, -HEAD_T * 0.5 + 2.00, 0.6, mats["amoled_body"], t_amoled, bevel_mm=0.06
    )
    # Driver IC chin COF copper strip at bottom edge of panel
    create_box("BOE_RM690B0_COF", (18.0, 0.35, 2.4), (0.0, -HEAD_T * 0.5 + 2.15, -17.5), mat=mats["fpc_orange"], parent=t_amoled)
    create_box("BOE_RM690B0_IC", (11.5, 0.45, 1.2), (0.0, -HEAD_T * 0.5 + 2.25, -17.5), mat=mats["rf_shield"], parent=t_amoled)
    # Short copper-orange FPC mating stub on rear of AMOLED
    create_box("BOE_FPC_Tail", (8.4, 0.25, 10.0), (0.0, -HEAD_T * 0.5 + 2.25, -13.0), mat=mats["fpc_orange"], parent=t_amoled)

    # Active 48.96 x 36.72 mm Emissive OLED Quad (front face of bare AMOLED)
    bm = bmesh.new()
    aw, ah = 48.96 * 0.5, 36.72 * 0.5
    fy = -HEAD_T * 0.5 + 1.07
    v0 = bm.verts.new((-aw * MM, fy * MM, -ah * MM))
    v1 = bm.verts.new((+aw * MM, fy * MM, -ah * MM))
    v2 = bm.verts.new((+aw * MM, fy * MM, +ah * MM))
    v3 = bm.verts.new((-aw * MM, fy * MM, +ah * MM))
    face = bm.faces.new((v0, v1, v2, v3))
    if face.normal.y > 0:
        face.normal_flip()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uv_coords = {v0: (0.0, 0.0), v1: (1.0, 0.0), v2: (1.0, 1.0), v3: (0.0, 1.0)}
    for loop in face.loops:
        loop[uv_layer].uv = uv_coords[loop.vert]
    smesh = bpy.data.meshes.new("BOE_AMOLED_ActiveQuad")
    bm.to_mesh(smesh)
    bm.free()
    amoled_quad = bpy.data.objects.new("BOE_AMOLED_ActiveQuad", smesh)
    bpy.context.collection.objects.link(amoled_quad)
    amoled_quad.parent = t_amoled
    amoled_quad.data.materials.append(mats["amoled_screen"])

    # 4. Flush Glossy Dark Optical Cover Glass (63.0 x 45.0 x 0.75 mm)
    # Black ceramic frit perimeter bezel + clear smoked AR optical window so glowing AMOLED shines right through!
    frit = create_vplate(
        "CoverGlass_FritBorder", 63.0, 45.0, -HEAD_T * 0.5 + 0.04, -HEAD_T * 0.5 + 0.78, 2.45, mats["cover_glass_frit"], t_glass, bevel_mm=0.06
    )
    win_cut = create_vplate("CoverGlass_WinCut", 49.4, 37.1, -HEAD_T * 0.5 - 0.5, -HEAD_T * 0.5 + 1.5, 0.4, None, t_glass)
    apply_boolean_cut(frit, win_cut)
    create_vplate(
        "CoverGlass_ClearWindow", 49.6, 37.3, -HEAD_T * 0.5 + 0.06, -HEAD_T * 0.5 + 0.76, 0.4, mats["cover_glass_clear"], t_glass, bevel_mm=0.02
    )

    return t_back, t_frame, t_amoled, t_glass


def build_owo_terminal_r2_modular(mats):
    """Build all independently explodable tiers of OwO Terminal R2."""
    term_root = make_empty("OwO_Terminal_R2_Root")
    W_BASE, D_BASE, R_BASE, Y_CENTER = 78.0, 82.0, 4.5, 41.0

    tiers = {}

    # T0: 4x M2.5 Countersunk Torx Base Screws
    t0 = make_empty("Term_T0_BaseScrews", parent=term_root)
    for sx in (-31.5, 31.5):
        for sy in (9.0, 73.0):
            create_torx_screw(
                f"Term_M2p5_Base_{sx:+.0f}_{sy:.0f}",
                head_d_mm=4.6,
                head_h_mm=1.5,
                shaft_d_mm=2.5,
                shaft_l_mm=6.5,
                loc_mm=(sx, sy, 1.0),
                countersunk=True,
                mat=mats["stainless"],
                parent=t0,
            )
    tiers["T0_screws"] = t0

    # T1: Recessed Matte-Black Silicone Anti-Slip Foot Pad (1.0 mm desk gap)
    t1 = make_empty("Term_T1_SiliconeFoot", parent=term_root)
    foot = create_rounded_slab(
        "Term_SiliconeFootPad", W_BASE - 5.4, D_BASE - 5.4, 0.0, 1.05, r=3.6, center_xy=(0.0, Y_CENTER), mat=mats["silicone"], parent=t1, bevel_mm=0.18
    )
    # Recessed inner waffle relief & 4 screw access notches
    fcut = create_rounded_slab(
        "Term_FootCenterCut", W_BASE - 22.0, D_BASE - 22.0, -0.5, 0.45, r=2.0, center_xy=(0.0, Y_CENTER), parent=t1, bevel_mm=0.0
    )
    apply_boolean_cut(foot, fcut)
    tiers["T1_foot"] = t1

    # T2: CNC 5.0 mm Chamfered Satin-Brass Weighted Base (C36000, pocketed 2.5 mm beneath DMA45-4!)
    t2 = make_empty("Term_T2_BrassBase", parent=term_root)
    brass = create_rounded_slab(
        "Term_BrassWeightedBase", W_BASE, D_BASE, 1.0, 6.0, r=R_BASE, top_inset=0.45, bot_inset=0.45,
        center_xy=(0.0, Y_CENTER), mat=mats["brass"], parent=t2, bevel_mm=0.0, segs=8
    )
    bake_outer_bevel(brass, bevel_mm=0.22, segs=3, angle_deg=24.0)
    # Real 2.5 mm deep CNC acoustic clearance pocket in rear bay (floor Z = 3.5 mm -> +4.4 mm vertical clearance for DMA45-4!)
    brass_pocket = create_rounded_slab(
        "Term_BrassAcousticPocket", 56.0, 49.0, 3.5, 7.5, r=3.2, center_xy=(0.0, 51.0), parent=t2, bevel_mm=0.0, segs=6
    )
    apply_boolean_cut(brass, brass_pocket)
    # Shallow front electronics clearance pocket (Z = 4.6..7.5)
    front_pock = create_rounded_slab(
        "Term_BrassFrontPocket", 62.0, 18.0, 4.6, 7.5, r=2.5, center_xy=(0.0, 14.5), parent=t2, bevel_mm=0.0, segs=6
    )
    apply_boolean_cut(brass, front_pock)
    # 4 corner brass PCB threaded standoffs rising cleanly from Z = 6.0..8.8 mm
    for sx in (-30.5, 30.5):
        for sy in (9.0, 73.0):
            create_cylinder(f"Term_Standoff_{sx:+.0f}_{sy:.0f}", 2.3, 2.8, (sx, sy, 7.4), verts=18, mat=mats["brass"], parent=t2, bevel_mm=0.10)
    tiers["T2_brass"] = t2

    # T3: Continuous 2.5 mm Smoky Translucent Polycarbonate Diffuser Rim (hollow perimeter ring!)
    t3 = make_empty("Term_T3_DiffuserRim", parent=term_root)
    create_rounded_ring(
        "Term_SmokyDiffuserRim", W_BASE - 0.6, D_BASE - 0.6, 3.4, 6.0, 8.5, r=R_BASE - 0.2,
        center_xy=(0.0, Y_CENTER), mat=mats["diffuser_pc"], parent=t3, bevel_mm=0.16
    )
    tiers["T3_diffuser"] = t3

    # T4: Single Modular Motherboard (seated at Z = 8.8 mm) + 4x M2 PCB Screws
    t4 = make_empty("Term_T4_Motherboard", parent=term_root, loc_mm=(0.0, 0.0, 8.8))
    build_terminal_motherboard(mats, t4)
    tiers["T4_pcb"] = t4

    t4_screws = make_empty("Term_T4_PCBScrews", parent=term_root, loc_mm=(0.0, 0.0, 10.5))
    for sx in (-30.5, 30.5):
        for sy in (9.0, 73.0):
            create_torx_screw(
                f"Term_M2_PCB_{sx:+.0f}_{sy:.0f}", 3.5, 1.1, 2.0, 4.0, (sx, sy, 0.0), mat=mats["stainless"], parent=t4_screws
            )
    tiers["T4_pcb_screws"] = t4_screws

    # T5: Sealed Acoustic Chamber Sub-Assembly (~108 cm³ in 36.0 mm rear deck)
    #   T5a: Raw CNC 6061 Acoustic Isolation Bulkhead (separates rear 36 mm sealed bay from front nose)
    t5a = make_empty("Term_T5a_Bulkhead", parent=term_root)
    bh = create_rounded_slab(
        "Term_AcousticBulkhead", 71.0, 53.0, 11.2, 13.8, r=3.0, center_xy=(0.0, 51.0), mat=mats["alu_raw"], parent=t5a, bevel_mm=0.16
    )
    # Circular acoustic aperture for DMA45-4 basket & motor pot dropping into pocketed brass bay!
    bh_hole = create_cylinder("Term_BulkheadHole", 20.5, 5.0, (0.0, 46.5, 12.5), verts=40, parent=t5a)
    apply_boolean_cut(bh, bh_hole)
    # Front vertical isolation wall rising across the 20->36 mm step transition
    create_box("Term_BulkheadFrontWall", (70.0, 2.4, 15.5), (0.0, 25.4, 21.0), mat=mats["alu_raw"], parent=t5a, bevel_mm=0.18)
    tiers["T5a_bulkhead"] = t5a

    #   T5b: Terracotta-Red/EPDM Perimeter O-Ring Acoustic Seal
    t5b = make_empty("Term_T5b_ORing", parent=term_root)
    create_rounded_ring(
        "Term_EPDM_ORing", 69.2, 51.2, 1.9, 13.8, 15.6, r=2.8, center_xy=(0.0, 51.0), mat=mats["epdm_oring"], parent=t5b, bevel_mm=0.65
    )
    tiers["T5b_oring"] = t5b

    #   T5c: Dayton Audio DMA45-4 (46 x 46 x 26.1 mm driver dropping cleanly into pocketed brass bay!)
    t5c = make_empty("Term_T5c_DMA45_Driver", parent=term_root, loc_mm=(0.0, 46.5, 29.0))
    build_dayton_dma45_driver("DMA45_4", mats, t5c)
    tiers["T5c_driver"] = t5c

    #   T5d: Dayton Audio DMA45-PR (46 x 46 mm rear-firing passive radiator angled 28 deg toward rear grille!)
    t5d = make_empty("Term_T5d_DMA45_PR", parent=term_root, loc_mm=(0.0, 68.5, 22.0), rot_deg=(-62.0, 0.0, 0.0))
    build_dayton_dma45_pr("DMA45_PR", mats, t5d)
    tiers["T5d_pr"] = t5d

    # T6: Stepped CNC Matte-Black 6061 Aluminum Base Shell (20 mm front -> 63.4 deg -> 36 mm rear)
    t6 = make_empty("Term_T6_SteppedShell", parent=term_root)
    create_stepped_base_alu_hollow("Term_SteppedBase_Alu", mats, t6)
    # Include assembled front dock trim (visible on assembled Shot 6!)
    t6_dock = make_empty("Term_T6_AssembledDockTrim", parent=t6)
    create_box("Shell_PogoCarrier", (12.2, 1.1, 3.2), (0.0, 0.50, 15.6), mat=mats["lcp_black"], parent=t6_dock, bevel_mm=0.08)
    for i, px in enumerate((-3.81, -1.27, 1.27, 3.81), start=1):
        create_cylinder(f"Shell_Barrel_{i}", 0.72, 0.80, (px, -0.10, 15.6), (90, 0, 0), 22, mats["gold"], t6_dock, 0.06)
        create_cylinder(f"Shell_Plunger_{i}", 0.45, 1.55, (px, -0.78, 15.6), (90, 0, 0), 22, mats["gold"], t6_dock, 0.12)
    for side, mx in (("L", -22.0), ("R", 22.0)):
        create_cylinder(f"Shell_Mag_{side}", 3.0, 1.1, (mx, 0.35, 15.6), (90, 0, 0), 28, mats["nickel"], t6_dock, 0.10)
    tiers["T6_shell"] = t6
    tiers["T6_dock_trim"] = t6_dock

    # T7, T8, T9: Swept Spine + Static Copper-Orange QSPI FPC + Flush Rear Cover Plate & 2x M1.6 Screws
    t7 = make_empty("Term_T7_SweptSpine", parent=term_root)
    t8 = make_empty("Term_T8_StaticFPC", parent=term_root)
    t9 = make_empty("Term_T9_SpineCover", parent=term_root)
    p_bot, p_top, u_axis, n_thick, spine_screws = build_swept_spine_parts(mats, t7, t8, t9)
    tiers["T7_spine"] = t7
    tiers["T8_fpc"] = t8
    tiers["T9_cover"] = t9
    tiers["spine_meta"] = (p_bot, p_top, u_axis, n_thick, spine_screws)

    # T10: Razor-Thin 9.5 mm Floating Display Head (tilted 16.0 deg upward, center Z = 72.38 mm)
    TILT_DEG = 16.0
    tilt_rad = math.radians(TILT_DEG)
    dz_half = (48.0 * 0.5) * math.cos(tilt_rad) + (9.5 * 0.5) * math.sin(tilt_rad)
    HEAD_Y, HEAD_Z = 41.0, 48.0 + dz_half

    t10_root = make_empty("Term_T10_DisplayHead_Root", parent=term_root, loc_mm=(0.0, HEAD_Y, HEAD_Z), rot_deg=(-TILT_DEG, 0.0, 0.0))
    t_back, t_frame, t_amoled, t_glass = build_display_head_layers(mats, t10_root)
    tiers["T10_head_root"] = t10_root
    tiers["T10a_backplate"] = t_back
    tiers["T10b_frame"] = t_frame
    tiers["T10c_amoled"] = t_amoled
    tiers["T10d_glass"] = t_glass
    tiers["head_base_loc"] = Vector((0.0, HEAD_Y, HEAD_Z))

    return term_root, tiers


# =============================================================================
# 5. Detachable OwO Pad Complete Internal Blowout Stackup (75.0 x 56.6 x 20.0 mm)
# =============================================================================

def create_xda_keycap(name, center_xy_mm, z_bot_mm, z_rim_mm, dish_depth_mm, mat, parent, has_homing_bar=False):
    bm = bmesh.new()
    cx, cy = center_xy_mm
    base_w, top_w, n_rings, segs_corner = 18.1, 13.4, 7, 6
    rings = []
    for ri in range(n_rings + 1):
        t = ri / n_rings
        ease = t ** 0.88
        w = base_w + (top_w - base_w) * ease
        r = 1.9 + 0.55 * ease
        z = z_bot_mm + (z_rim_mm - z_bot_mm) * t
        if ri == n_rings:
            w -= 0.45
            z = z_rim_mm
        pts = make_rounded_rect_loop(w, w, r, segs=segs_corner)
        rings.append([bm.verts.new(((cx + x) * MM, (cy + y) * MM, z * MM)) for (x, y) in pts])
    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    prev_ring = rings[-1]
    max_rad = (top_w - 0.45) * 0.5
    for frac in (0.78, 0.52, 0.26):
        w = (top_w - 0.45) * frac
        pts = make_rounded_rect_loop(w, w, max(0.35, 2.45 * frac), segs=segs_corner)
        ring = []
        for x, y in pts:
            d_norm = min(1.0, math.hypot(x, y) / max_rad)
            dz = dish_depth_mm * (1.0 - d_norm * d_norm)
            ring.append(bm.verts.new(((cx + x) * MM, (cy + y) * MM, (z_rim_mm - dz) * MM)))
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], ring[ni], ring[i]))
        prev_ring = ring
    center_v = bm.verts.new((cx * MM, cy * MM, (z_rim_mm - dish_depth_mm) * MM))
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
    finalize_mesh(obj, mat, bevel_width=0.0, smooth=True)
    if has_homing_bar:
        create_box(f"{name}_HomingBar", (3.6, 0.55, 0.28), (cx, cy - 4.0, z_rim_mm - 0.24), mat=mat, parent=parent, bevel_mm=0.08)
    return obj


def build_ttc_silent_bluish_white_switch(prefix, center_xy_mm, z_plate_mm, mats, parent):
    """
    Authentic TTC Silent Bluish White V2 Quiet Tactile 5-Pin MX Switch:
      - Milky cream-white bottom housing (13.9 x 13.9 x 5.0 mm below plate) + center post + 2 plastic pins + 2 gold leaf pins
      - Translucent icy bluish-white top housing (15.6 x 15.6 flange tapering to 10.6 x 10.6 top, 5.6 mm tall above plate)
      - Signature sky-blue cruciform (+) MX tactile stem rising 3.8 mm above top housing!
    """
    cx, cy = center_xy_mm
    root = make_empty(prefix, parent=parent, loc_mm=(cx, cy, z_plate_mm))

    # Bottom milky cream housing (below plate: Z = -5.0..0.0 mm)
    create_box(f"{prefix}_BotBody", (13.6, 13.6, 5.0), (0.0, 0.0, -2.5), mat=mats["ttc_bottom"], parent=root, bevel_mm=0.25)
    # 5-pin MX footprint underneath
    create_cylinder(f"{prefix}_CenterPost", 1.9, 3.2, (0.0, 0.0, -6.5), verts=18, mat=mats["ttc_bottom"], parent=root, bevel_mm=0.14)
    for px in (-5.08, 5.08):
        create_cylinder(f"{prefix}_GuidePin_{px:+.1f}", 0.80, 3.0, (px, 0.0, -6.4), verts=14, mat=mats["ttc_bottom"], parent=root, bevel_mm=0.08)
    create_box(f"{prefix}_GoldPin1", (0.85, 0.35, 3.3), (-3.81, 2.54, -6.5), mat=mats["gold"], parent=root)
    create_box(f"{prefix}_GoldPin2", (0.85, 0.35, 3.3), (2.54, 5.08, -6.5), mat=mats["gold"], parent=root)

    # Translucent icy bluish-white top housing (tapered pyramid Z = 0.0..5.5 mm)
    bm = bmesh.new()
    layers = [
        (0.0, 15.4, 15.4, 0.9),
        (1.0, 15.4, 15.4, 0.9),
        (1.2, 13.8, 13.8, 0.8),
        (5.5, 10.4, 10.4, 0.7),
    ]
    rings = []
    for lz, lw, ld, lr in layers:
        pts = make_rounded_rect_loop(lw, ld, lr, segs=4)
        rings.append([bm.verts.new((x * MM, y * MM, lz * MM)) for (x, y) in pts])
    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    tmesh = bpy.data.meshes.new(f"{prefix}_TopHousing")
    bm.to_mesh(tmesh)
    bm.free()
    top_obj = bpy.data.objects.new(f"{prefix}_TopHousing", tmesh)
    bpy.context.collection.objects.link(top_obj)
    top_obj.parent = root
    finalize_mesh(top_obj, mats["ttc_top"], bevel_width=0.14 * MM, bevel_segs=2)

    # Sky-Blue MX Cruciform (+) Stem + Dustproof Shroud Collar (Z = 5.5..9.3 mm)
    create_box(f"{prefix}_StemCollar", (5.8, 5.8, 1.2), (0.0, 0.0, 6.0), mat=mats["ttc_stem"], parent=root, bevel_mm=0.12)
    create_box(f"{prefix}_StemCrossX", (4.1, 1.25, 3.7), (0.0, 0.0, 7.35), mat=mats["ttc_stem"], parent=root, bevel_mm=0.08)
    create_box(f"{prefix}_StemCrossY", (1.25, 4.1, 3.7), (0.0, 0.0, 7.35), mat=mats["ttc_stem"], parent=root, bevel_mm=0.08)
    return root


def build_kailh_hotswap_socket(prefix, center_xy_mm, z_top_mm, mats, parent):
    """Kailh CPG151101S11 5-pin MX hot-swap socket (black bow-tie LCP body + bright gold contact clips)."""
    cx, cy = center_xy_mm
    root = make_empty(prefix, parent=parent, loc_mm=(cx, cy, z_top_mm))
    # Main bow-tie bridge across MX pin positions
    create_box(f"{prefix}_LCP_L", (5.2, 4.4, 1.85), (-3.5, 3.2, 0.92), mat=mats["lcp_black"], parent=root, bevel_mm=0.14)
    create_box(f"{prefix}_LCP_R", (5.2, 4.4, 1.85), (2.8, 4.8, 0.92), mat=mats["lcp_black"], parent=root, bevel_mm=0.14)
    create_box(f"{prefix}_LCP_Mid", (6.2, 2.4, 1.60), (-0.4, 4.0, 0.80), mat=mats["lcp_black"], parent=root, bevel_mm=0.10, rot_deg=(0, 0, 14.0))
    # Bright gold solder tabs flanking socket
    create_box(f"{prefix}_GoldL", (2.2, 2.4, 1.10), (-6.8, 3.2, 0.55), mat=mats["gold"], parent=root, bevel_mm=0.08)
    create_box(f"{prefix}_GoldR", (2.2, 2.4, 1.10), (6.1, 4.8, 0.55), mat=mats["gold"], parent=root, bevel_mm=0.08)
    # Center switch post hole pad
    create_cylinder(f"{prefix}_HoleRing", 2.2, 0.14, (0.0, 0.0, 0.06), verts=18, mat=mats["gold"], parent=root)
    create_cylinder(f"{prefix}_Hole", 1.85, 0.22, (0.0, 0.0, 0.08), verts=16, mat=mats["lcp_black"], parent=root)


def build_owo_pad_modular(mats):
    """Build all 9 independently explodable tiers of Detachable OwO Pad (75.0 x 56.6 x 20.0 mm)."""
    pad_root = make_empty("OwO_Pad_Root")
    W_PAD, D_PAD, R_PAD = 75.0, 56.6, 4.2
    KEY_Y = -2.0
    REAR_Y = D_PAD * 0.5  # +28.30 mm
    tiers = {}

    # P0: 4x M2 Stainless Torx Base Screws
    p0 = make_empty("Pad_T0_Screws", parent=pad_root)
    for sx in (-29.5, 29.5):
        for sy in (-21.0, 21.0):
            create_torx_screw(
                f"Pad_M2_Base_{sx:+.0f}_{sy:+.0f}", 3.8, 1.2, 2.0, 5.5, (sx, sy, 1.0),
                countersunk=True, mat=mats["stainless"], parent=p0
            )
    tiers["P0_screws"] = p0

    # P1: Recessed Matte-Black Silicone Foot Pad (1.0 mm)
    p1 = make_empty("Pad_T1_SiliconeFoot", parent=pad_root)
    create_rounded_slab("Pad_SiliconeFoot", W_PAD - 5.2, D_PAD - 5.2, 0.0, 1.05, r=3.4, mat=mats["silicone"], parent=p1, bevel_mm=0.18)
    tiers["P1_foot"] = p1

    # P2: 3.5 mm Chamfered Satin-Brass Weighted Base (pocketed interior!)
    p2 = make_empty("Pad_T2_BrassBase", parent=pad_root)
    pbrass = create_rounded_slab(
        "Pad_BrassPlinth", W_PAD, D_PAD, 1.0, 4.5, r=R_PAD, top_inset=0.35, bot_inset=0.40, mat=mats["brass"], parent=p2, bevel_mm=0.0, segs=8
    )
    bake_outer_bevel(pbrass, bevel_mm=0.18, segs=3, angle_deg=24.0)
    ppock = create_rounded_slab("Pad_BrassPocket", W_PAD - 11.0, D_PAD - 11.0, 2.7, 6.0, r=2.4, parent=p2, bevel_mm=0.0)
    apply_boolean_cut(pbrass, ppock)
    for sx in (-29.5, 29.5):
        for sy in (-21.0, 21.0):
            create_cylinder(f"Pad_Standoff_{sx:+.0f}_{sy:+.0f}", 2.0, 2.0, (sx, sy, 5.5), verts=16, mat=mats["brass"], parent=p2, bevel_mm=0.08)
    tiers["P2_brass"] = p2

    # P3: 2.2 mm Smoky Translucent PC Diffuser Rim (hollow perimeter ring!)
    p3 = make_empty("Pad_T3_DiffuserRim", parent=pad_root)
    create_rounded_ring("Pad_SmokyDiffuserRim", W_PAD - 0.6, D_PAD - 0.6, 3.0, 4.5, 6.7, r=R_PAD - 0.2, mat=mats["diffuser_pc"], parent=p3, bevel_mm=0.14)
    tiers["P3_diffuser"] = p3

    # P4: Matte-Green 4-Layer OwO Pad PCB (68.0 x 46.0 x 1.6 mm) with RP2040, TPS2116, TS3USB221A, Kailh sockets, USB-C, Pogo Targets & N52!
    p4 = make_empty("Pad_T4_PCB", parent=pad_root, loc_mm=(0.0, 0.0, 7.2))
    Z_P = 1.6
    create_rounded_slab("Pad_FR4_PCB", 68.0, 48.0, 0.0, Z_P, r=2.4, center_xy=(0.0, 1.5), mat=mats["pcb_green"], parent=p4, bevel_mm=0.10)
    # Silkscreen traces & gold mounting rings
    for sx in (-29.5, 29.5):
        for sy in (-18.5, 21.0):
            create_cylinder(f"Pad_MntPad_{sx:+.0f}_{sy:+.0f}", 2.2, 0.10, (sx, sy, Z_P + 0.04), verts=16, mat=mats["gold"], parent=p4)
    create_box("Pad_Trace_1", (48.0, 0.50, 0.06), (0.0, 11.5, Z_P + 0.03), mat=mats["pcb_trace"], parent=p4)
    create_box("Pad_Trace_2", (0.50, 24.0, 0.06), (-19.05, 6.0, Z_P + 0.03), mat=mats["pcb_trace"], parent=p4)
    create_box("Pad_Trace_3", (0.50, 24.0, 0.06), (19.05, 6.0, Z_P + 0.03), mat=mats["pcb_trace"], parent=p4)

    # 3x Kailh CPG151101S11 5-pin Hot-Swap Sockets (at X = -19.05, 0, +19.05, Y = KEY_Y)
    for idx, kx in enumerate((-19.05, 0.0, 19.05), start=1):
        build_kailh_hotswap_socket(f"Pad_Kailh_{idx}", (kx, KEY_Y), Z_P, mats, p4)
        # South-facing per-key SK6812MINI-E LED
        build_sk6812_led(f"Pad_KeyRGB_{idx}", (kx, KEY_Y - 5.2, Z_P), mats, p4)

    # 3x Perimeter Underglow SK6812MINI-E LEDs
    for idx, (lx, ly) in enumerate(((-28.0, -16.5), (0.0, -19.0), (28.0, -16.5)), start=1):
        build_sk6812_led(f"Pad_RimRGB_{idx}", (lx, ly, Z_P), mats, p4)

    # RP2040 QFN-56 (7.0 x 7.0 mm) + GD25Q16 SOP-8 + 12 MHz Crystal
    build_ic_package("Pad_RP2040", (7.0, 7.0, 0.90), (-2.0, 12.0, Z_P), mats["ic_logic"], mats["stainless"], p4, 14, 14, mats["silkscreen"])
    build_ic_package("Pad_GD25Q16", (4.9, 3.9, 1.25), (9.5, 13.0, Z_P), mats["ic_logic"], mats["stainless"], p4, 4, 0, mats["silkscreen"])
    create_box("Pad_XTAL_12MHz", (3.2, 2.5, 0.72), (-10.5, 12.5, Z_P + 0.36), mat=mats["gold"], parent=p4, bevel_mm=0.06)

    # TPS2116 Power Mux + TS3USB221A USB Mux + TPS7A2033 LDO + 2x USBLC6 + SN74LV1T34
    build_ic_package("Pad_TPS2116", (2.6, 2.0, 0.85), (-15.0, 18.0, Z_P), mats["ic_power"], mats["stainless"], p4, 4, 0)
    build_ic_package("Pad_TS3USB221A", (2.2, 1.6, 0.75), (-10.0, 18.5, Z_P), mats["ic_power"], mats["stainless"], p4, 4, 0)
    build_ic_package("Pad_TPS7A2033", (2.9, 1.6, 1.0), (16.5, 13.0, Z_P), mats["ic_power"], mats["stainless"], p4, 3, 0)
    build_ic_package("Pad_USBLC6_USBC", (2.9, 1.6, 0.95), (-22.0, 17.5, Z_P), mats["ic_audio"], mats["stainless"], p4, 3, 0)
    build_ic_package("Pad_USBLC6_Pogo", (2.9, 1.6, 0.95), (5.5, 19.5, Z_P), mats["ic_audio"], mats["stainless"], p4, 3, 0)
    build_ic_package("Pad_SN74LV1T34", (2.9, 1.6, 0.95), (15.5, -13.0, Z_P), mats["ic_power"], mats["stainless"], p4, 3, 0)

    # Standalone Rear GCT USB4105 USB-C Port (X = -24.0 mm, Y = 23.5 mm facing +Y)
    build_usbc_smd_receptacle("Pad_PCB_USBC", (-24.0, 23.2, Z_P + 1.63), +1.0, mats, p4)

    # Rear Mill-Max 4-Pin Gold Target Strip (X = ±1.27, ±3.81 mm, Y = 25.2 mm)
    create_box("Pad_PCB_TargetCarrier", (12.0, 2.4, 3.0), (0.0, 24.8, Z_P + 1.5), mat=mats["lcp_black"], parent=p4, bevel_mm=0.08)
    for i, px in enumerate((-3.81, -1.27, 1.27, 3.81), start=1):
        create_cylinder(f"Pad_PCB_GoldTarget_{i}", 0.82, 0.85, (px, 26.0, Z_P + 1.5), (90, 0, 0), 20, mats["gold"], p4, 0.06)

    # Flanking 2x Ø6x3 mm Nickel N52 Magnets on Rear Edge (X = ±22.0 mm — shift right magnet to +22.0, left to -13.0?
    # Wait: in R2 build_render.py, Pad N52 magnets are at X = ±22.0, Z = 15.6, and standalone USB-C is at X = -24.0, Z = 9.4 — they stack vertically cleanly!)
    for side, mx in (("L", -22.0), ("R", 22.0)):
        create_cylinder(
            f"Pad_PCB_N52_{side}", 3.0, 3.0, (mx, 25.0, Z_P + 4.8), (90, 0, 0), 28, mats["nickel"], p4, 0.12
        )

    # 0603 passives on Pad PCB
    for i, ((px, py), rz, ic) in enumerate([
        ((-6.5, 12.0), 90, True), ((3.2, 12.0), 90, True), ((13.5, 13.0), 0, True),
        ((-15.0, 14.5), 0, False), ((-18.5, 14.5), 0, False), ((11.0, 18.0), 0, True),
    ]):
        build_0603_passive(f"Pad_P0603_{i}", (px, py, Z_P), rz, ic, mats, p4)
    tiers["P4_pcb"] = p4

    # P5: 1.5 mm Dark FR-4 Switch Plate (59.4 x 21.2 mm) w/ 3x 14x14 mm Cutouts + Poron Plate Foam!
    p5 = make_empty("Pad_T5_Plate", parent=pad_root)
    plate = create_rounded_slab(
        "Pad_FR4_SwitchPlate", 59.4, 21.2, 14.2, 15.7, r=2.0, center_xy=(0.0, KEY_Y), mat=mats["fr4_plate"], parent=p5, bevel_mm=0.08
    )
    foam = create_rounded_slab(
        "Pad_PoronPlateFoam", 58.6, 20.4, 11.4, 14.1, r=1.8, center_xy=(0.0, KEY_Y), mat=mats["poron_foam"], parent=p5, bevel_mm=0.06
    )
    for idx, kx in enumerate((-19.05, 0.0, 19.05), start=1):
        c1 = create_box(f"PlateCut_{idx}", (14.0, 14.0, 4.0), (kx, KEY_Y, 15.0), parent=p5)
        apply_boolean_cut(plate, c1)
        c2 = create_box(f"FoamCut_{idx}", (14.0, 14.0, 5.0), (kx, KEY_Y, 12.8), parent=p5)
        apply_boolean_cut(foam, c2)
    tiers["P5_plate"] = p5

    # P6: 3x Translucent Bluish-White TTC Silent Bluish White V2 Switches!
    p6 = make_empty("Pad_T6_Switches", parent=pad_root)
    for idx, kx in enumerate((-19.05, 0.0, 19.05), start=1):
        build_ttc_silent_bluish_white_switch(f"Pad_TTC_Switch_{idx}", (kx, KEY_Y), 15.7, mats, p6)
    tiers["P6_switches"] = p6

    # P7: CNC Matte-Black 6061 Aluminum Top Shell (75.0 x 56.6 x 13.3 mm, hollowed!)
    p7 = make_empty("Pad_T7_AluShell", parent=pad_root)
    pshell = create_rounded_slab(
        "Pad_AluShell", W_PAD, D_PAD, 6.7, 20.0, r=R_PAD, top_inset=0.80, bot_inset=0.30, mat=mats["alu_black"], parent=p7, bevel_mm=0.0, segs=8
    )
    bake_outer_bevel(pshell, bevel_mm=0.22, segs=3, angle_deg=26.0)
    # Hollow underside
    pcav = create_rounded_slab("Pad_ShellCav", W_PAD - 5.2, D_PAD - 5.2, 5.5, 16.0, r=3.0, parent=p7, bevel_mm=0.0)
    apply_boolean_cut(pshell, pcav)
    # Recessed top switch well (59.8 x 21.6 mm)
    well_cut = create_rounded_slab("Pad_WellCut", 59.8, 21.6, 15.0, 22.5, r=2.2, center_xy=(0.0, KEY_Y), parent=p7, bevel_mm=0.0)
    apply_boolean_cut(pshell, well_cut)
    # Rear alignment groove, target pocket, 2x N52 magnet bores & standalone USB-C cutout
    apply_boolean_cut(pshell, create_box("Pad_GrooveCut", (31.6, 2.4, 1.65), (0.0, REAR_Y - 0.1, 10.75), parent=p7))
    apply_boolean_cut(pshell, create_box("Pad_TargetCut", (12.2, 2.4, 3.2), (0.0, REAR_Y - 0.3, 15.6), parent=p7))
    for mx in (-22.0, 22.0):
        apply_boolean_cut(pshell, create_cylinder(f"Pad_MagCut_{mx:+.0f}", 3.15, 2.6, (mx, REAR_Y - 0.4, 15.6), (90, 0, 0), 28, parent=p7))
    apply_boolean_cut(pshell, create_stadium_extrusion_y("Pad_USBCCut", 9.45, 3.65, 5.5, (-24.0, REAR_Y - 1.5, 9.4), parent=p7))
    # Keep planar CNC front/rear/top walls optically flat (zero boolean triangle pinch!) while keeping curved corners silky smooth
    for poly in pshell.data.polygons:
        if abs(poly.normal.y) > 0.992 or abs(poly.normal.z) > 0.992:
            poly.use_smooth = False

    # Rear flush trim (for assembled Shot 6!)
    p7_trim = make_empty("Pad_T7_AssembledTrim", parent=p7)
    create_box("PadTrim_LCP", (12.0, 0.9, 3.0), (0.0, REAR_Y - 0.42, 15.6), mat=mats["lcp_black"], parent=p7_trim)
    for i, px in enumerate((-3.81, -1.27, 1.27, 3.81), start=1):
        create_cylinder(f"PadTrim_Gold_{i}", 0.82, 0.50, (px, REAR_Y - 0.10, 15.6), (90, 0, 0), 22, mats["gold"], p7_trim, 0.06)
    for side, mx in (("L", -22.0), ("R", 22.0)):
        create_cylinder(f"PadTrim_Mag_{side}", 3.0, 1.0, (mx, REAR_Y - 0.40, 15.6), (90, 0, 0), 28, mats["nickel"], p7_trim, 0.10)
    tiers["P7_shell"] = p7
    tiers["P7_trim"] = p7_trim

    # P8: 3x Sculpted Matte-Black XDA PBT Keycaps (19.05 mm pitch, top rim Z = 28.20 mm)
    p8 = make_empty("Pad_T8_Keycaps", parent=pad_root)
    for idx, kx in enumerate((-19.05, 0.0, 19.05), start=1):
        create_xda_keycap(
            f"Pad_XDA_Keycap_{idx}", (kx, KEY_Y), 19.60, 28.20, 0.54, mats["keycap_pbt"], p8, has_homing_bar=(idx == 2)
        )
    tiers["P8_keycaps"] = p8

    return pad_root, tiers


# =============================================================================
# 6. Dark-Graphite Technical Studio Stage, Lighting & Cycles METAL Setup
# =============================================================================

def build_studio_stage(mats):
    # Infinite-feel matte dark-graphite technical floor (#14171D) with crisp procedural grid
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=1.8)
    mesh = bpy.data.meshes.new("Studio_TechnicalFloor")
    bm.to_mesh(mesh)
    bm.free()
    floor = bpy.data.objects.new("Studio_TechnicalFloor", mesh)
    bpy.context.collection.objects.link(floor)
    floor.location = (0.0, 0.0, 0.0)
    floor.data.materials.append(mats["studio_floor"])
    return floor


def build_studio_lighting():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Blowout_Studio_World")
    scene.world = world
    if not world.node_tree:
        world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    # Clean dark-graphite technical studio backdrop matching #14171D seamlessly
    bg.inputs["Color"].default_value = (0.0065, 0.0080, 0.0115, 1.0)
    bg.inputs["Strength"].default_value = 0.28

    def add_area(name, loc_mm, target_mm, energy, sx_mm, sy_mm, color, spread_deg=78.0):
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

    # Calibrated Teenage-Engineering / iFixit dark technical studio softbox rig (zero highlight clipping!)
    lights = {
        "key": add_area("Light_Key", (420, -280, 390), (0, 20, 80), 4.2, 340, 240, (1.0, 0.96, 0.91), 72.0),
        "fill": add_area("Light_Fill", (-420, -240, 240), (0, 10, 75), 2.1, 340, 240, (0.84, 0.91, 1.0), 80.0),
        "top": add_area("Light_TopOverhead", (0, 40, 520), (0, 20, 70), 2.2, 360, 280, (0.95, 0.98, 1.0), 76.0),
        "rim": add_area("Light_Rim", (-140, 430, 360), (0, 30, 90), 5.6, 380, 110, (0.92, 0.97, 1.0), 62.0),
        "kick": add_area("Light_BrassKick", (260, -210, 52), (0, 10, 28), 1.35, 220, 68, (1.0, 0.88, 0.72), 68.0),
    }
    return lights


def set_light(lobj, loc_mm, target_mm, energy):
    lobj.location = tuple(c * MM for c in loc_mm)
    direction = Vector(tuple(c * MM for c in target_mm)) - lobj.location
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    lobj.data.energy = energy


def configure_cycles_metal(samples=64):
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

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    for look_name in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Punchy"):
        try:
            scene.view_settings.look = look_name
            break
        except TypeError:
            continue
    scene.view_settings.exposure = -0.20


def setup_camera():
    cdata = bpy.data.cameras.new("Blowout_Camera")
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.004
    cdata.clip_end = 25.0
    cam = bpy.data.objects.new("Blowout_Camera", cdata)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def aim_camera(cam, loc_mm, target_mm, lens_mm=58.0, use_dof=False, fstop=8.0):
    cam.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    target = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens_mm
    cam.data.dof.use_dof = use_dof
    if use_dof:
        cam.data.dof.focus_distance = direction.length
        cam.data.dof.aperture_fstop = fstop


# =============================================================================
# 7. Hierarchy Visibility, Transform Reset & Guide Rod Staging per Shot
# =============================================================================

def set_tree_visible(obj, visible):
    obj.hide_render = not visible
    obj.hide_viewport = not visible
    for ch in obj.children:
        set_tree_visible(ch, visible)


def clear_guides(guide_root):
    for ch in list(guide_root.children):
        mesh = ch.data if ch.type == "MESH" else None
        bpy.data.objects.remove(ch, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def reset_all_transforms(term_root, term_tiers, pad_root, pad_tiers):
    term_root.location = (0.0, 0.0, 0.0)
    term_root.rotation_euler = (0.0, 0.0, 0.0)
    pad_root.location = (0.0, 0.0, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, 0.0)

    # Reset terminal sub-tiers to assembled positions
    for k in ("T0_screws", "T1_foot", "T2_brass", "T3_diffuser", "T5a_bulkhead", "T5b_oring", "T6_shell", "T7_spine", "T8_fpc", "T9_cover"):
        term_tiers[k].location = (0.0, 0.0, 0.0)
    term_tiers["T4_pcb"].location = (0.0, 0.0, 8.8 * MM)
    term_tiers["T4_pcb_screws"].location = (0.0, 0.0, 10.5 * MM)
    term_tiers["T5c_driver"].location = (0.0, 46.5 * MM, 29.0 * MM)
    term_tiers["T5d_pr"].location = (0.0, 68.5 * MM, 22.0 * MM)

    base_head = term_tiers["head_base_loc"]
    term_tiers["T10_head_root"].location = (base_head.x * MM, base_head.y * MM, base_head.z * MM)
    for k in ("T10a_backplate", "T10b_frame", "T10c_amoled", "T10d_glass"):
        term_tiers[k].location = (0.0, 0.0, 0.0)

    # Reset Pad sub-tiers to assembled positions
    for k in ("P0_screws", "P1_foot", "P2_brass", "P3_diffuser", "P5_plate", "P6_switches", "P7_shell", "P8_keycaps"):
        pad_tiers[k].location = (0.0, 0.0, 0.0)
    pad_tiers["P4_pcb"].location = (0.0, 0.0, 7.2 * MM)

    # Show everything by default
    set_tree_visible(term_root, True)
    set_tree_visible(pad_root, True)


# =============================================================================
# 8. Render All 6 Step-by-Step Studio Engineering Views
# =============================================================================

def render_all_blowout_views(term_root, term_tiers, pad_root, pad_tiers, mats, lights, cam, only_views=None):
    scene = bpy.context.scene
    guide_root = make_empty("Blowout_GuideRods_Root")

    base_lights = {k: (v.location.copy(), v.rotation_euler.copy(), v.data.energy) for k, v in lights.items()}

    def restore_lights():
        for k, (loc, rot, eng) in base_lights.items():
            lights[k].location = loc.copy()
            lights[k].rotation_euler = rot.copy()
            lights[k].data.energy = eng

    def want(vid):
        return (only_views is None) or (vid in only_views)

    p_bot, p_top, u_axis, n_thick, _ = term_tiers["spine_meta"]
    head_base = term_tiers["head_base_loc"]

    # -------------------------------------------------------------------------
    # SHOT 1: 01-full-blowout.png — Full Hero Isometric Blowout (Terminal + Pad)
    # -------------------------------------------------------------------------
    if want("01"):
        restore_lights()
        reset_all_transforms(term_root, term_tiers, pad_root, pad_tiers)
        clear_guides(guide_root)

        # Position Terminal on right-rear & OwO Pad cleanly on front-left (zero overlap!)
        tx, ty = 34.0, 26.0
        px, py = -64.0, -28.0
        term_root.location = (tx * MM, ty * MM, 0.0)
        pad_root.location = (px * MM, py * MM, 0.0)

        set_tree_visible(term_tiers["T6_dock_trim"], False)
        set_tree_visible(pad_tiers["P7_trim"], False)

        # Terminal vertical stackup (tight, balanced, zero overlapping tiers, generous frame headroom!)
        term_tiers["T0_screws"].location.z = 2.0 * MM
        term_tiers["T1_foot"].location.z = 11.0 * MM
        term_tiers["T2_brass"].location.z = 20.0 * MM
        term_tiers["T3_diffuser"].location.z = 32.0 * MM
        term_tiers["T4_pcb"].location.z = 47.0 * MM
        term_tiers["T4_pcb_screws"].location.z = 57.0 * MM
        term_tiers["T5a_bulkhead"].location.z = 65.0 * MM
        term_tiers["T5b_oring"].location.z = 73.0 * MM
        term_tiers["T5c_driver"].location = (0.0, 46.5 * MM, 100.0 * MM)
        term_tiers["T5d_pr"].location = (0.0, 86.0 * MM, 104.0 * MM)
        term_tiers["T6_shell"].location.z = 112.0 * MM
        # Swept Spine + Static FPC + Cover Plate
        spine_dz = 132.0
        term_tiers["T7_spine"].location.z = spine_dz * MM
        fpc_off = n_thick * 12.0 + Vector((0, 0, spine_dz))
        term_tiers["T8_fpc"].location = (fpc_off.x * MM, fpc_off.y * MM, fpc_off.z * MM)
        cov_off = n_thick * 24.0 + Vector((0, 0, spine_dz))
        term_tiers["T9_cover"].location = (cov_off.x * MM, cov_off.y * MM, cov_off.z * MM)
        # 9.5 mm Floating Display Head (exploded cleanly along its 16 deg normal!)
        head_dz = 144.0
        term_tiers["T10_head_root"].location = (head_base.x * MM, head_base.y * MM, (head_base.z + head_dz) * MM)
        term_tiers["T10a_backplate"].location.y = +12.0 * MM
        term_tiers["T10c_amoled"].location.y = -13.0 * MM
        term_tiers["T10d_glass"].location.y = -25.0 * MM

        # OwO Pad vertical stackup (clean tiered alignment!)
        pad_tiers["P0_screws"].location.z = 2.0 * MM
        pad_tiers["P1_foot"].location.z = 11.0 * MM
        pad_tiers["P2_brass"].location.z = 20.0 * MM
        pad_tiers["P3_diffuser"].location.z = 33.0 * MM
        pad_tiers["P4_pcb"].location.z = 48.0 * MM
        pad_tiers["P5_plate"].location.z = 62.0 * MM
        pad_tiers["P6_switches"].location.z = 83.0 * MM
        pad_tiers["P7_shell"].location.z = 104.0 * MM
        pad_tiers["P8_keycaps"].location.z = 128.0 * MM

        # Architectural dashed guide rods
        for cx in (-31.5, 31.5):
            for cy in (9.0, 73.0):
                create_dashed_guide_rod(
                    f"G01_TermV_{cx:+.0f}_{cy:.0f}", (tx + cx, ty + cy, 3.0), (tx + cx, ty + cy, 122.0),
                    0.34, 3.2, 2.8, mats["guide_brass"], guide_root
                )
        sp_mid = (p_bot + p_top) * 0.5 + Vector((tx, ty, spine_dz))
        create_dashed_guide_rod(
            "G01_SpineFPC", sp_mid + n_thick * 3.0, sp_mid + n_thick * 30.0,
            0.38, 2.4, 2.2, mats["guide_cyan"], guide_root
        )
        h_world = Vector((tx, ty + head_base.y, head_base.z + head_dz))
        h_fwd = Vector((0.0, -math.cos(math.radians(16.0)), math.sin(math.radians(16.0))))
        create_dashed_guide_rod(
            "G01_HeadAxis", h_world - h_fwd * 15.0, h_world + h_fwd * 29.0,
            0.38, 2.6, 2.2, mats["guide_cyan"], guide_root
        )
        for cx in (-29.5, 29.5):
            for cy in (-21.0, 21.0):
                create_dashed_guide_rod(
                    f"G01_PadV_{cx:+.0f}_{cy:+.0f}", (px + cx, py + cy, 3.0), (px + cx, py + cy, 122.0),
                    0.32, 3.0, 2.6, mats["guide_brass"], guide_root
                )
        create_dashed_guide_rod(
            "G01_PadCenter", (px, py - 2.0, 50.0), (px, py - 2.0, 155.0),
            0.34, 2.8, 2.4, mats["guide_cyan"], guide_root
        )

        # Calibrated dark studio lighting (zero floor blowout, rich matte-black & emerald PCB!)
        set_light(lights["key"], (480, -340, 420), (-10, 15, 118), 5.2)
        set_light(lights["fill"], (-480, -280, 270), (-15, 0, 105), 2.8)
        set_light(lights["top"], (0, 60, 620), (-10, 25, 120), 2.4)
        set_light(lights["rim"], (-120, 480, 410), (15, 45, 135), 6.2)
        set_light(lights["kick"], (290, -260, 65), (-10, 0, 40), 1.65)

        aim_camera(cam, loc_mm=(405, -445, 275), target_mm=(-10, 16, 116), lens_mm=44.0, use_dof=False)
        scene.render.filepath = os.path.join(RENDER_DIR, "01-full-blowout.png")
        bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # SHOT 2: 02-step1-base-acoustics.png — Step 1: 36 mm Weighted Base, Diffuser Rim & DMA45-4/PR
    # -------------------------------------------------------------------------
    if want("02"):
        restore_lights()
        reset_all_transforms(term_root, term_tiers, pad_root, pad_tiers)
        clear_guides(guide_root)

        set_tree_visible(pad_root, False)
        for k in ("T4_pcb", "T4_pcb_screws", "T6_dock_trim", "T7_spine", "T8_fpc", "T9_cover", "T10_head_root"):
            set_tree_visible(term_tiers[k], False)

        term_tiers["T0_screws"].location.z = 2.0 * MM
        term_tiers["T1_foot"].location.z = 11.0 * MM
        term_tiers["T2_brass"].location.z = 21.0 * MM
        term_tiers["T3_diffuser"].location.z = 34.0 * MM
        term_tiers["T5a_bulkhead"].location.z = 43.0 * MM
        term_tiers["T5b_oring"].location.z = 51.0 * MM
        term_tiers["T5c_driver"].location = (0.0, 46.5 * MM, 91.0 * MM)
        term_tiers["T5d_pr"].location = (0.0, 92.0 * MM, 89.0 * MM)
        term_tiers["T6_shell"].location.z = 110.0 * MM

        for cx in (-31.5, 31.5):
            for cy in (9.0, 73.0):
                create_dashed_guide_rod(
                    f"G02_V_{cx:+.0f}_{cy:.0f}", (cx, cy, 3.0), (cx, cy, 118.0),
                    0.32, 3.0, 2.5, mats["guide_brass"], guide_root
                )
        create_dashed_guide_rod("G02_DriverAxis", (0.0, 46.5, 25.0), (0.0, 46.5, 124.0), 0.36, 2.8, 2.4, mats["guide_cyan"], guide_root)
        create_dashed_guide_rod("G02_PRAxis", (0.0, 68.5, 89.0), (0.0, 100.0, 89.0), 0.36, 2.5, 2.2, mats["guide_cyan"], guide_root)

        set_light(lights["key"], (340, -180, 310), (0, 50, 74), 4.6)
        set_light(lights["fill"], (-320, 140, 210), (0, 52, 70), 2.6)
        set_light(lights["top"], (0, 50, 450), (0, 50, 72), 2.2)
        set_light(lights["rim"], (120, 380, 240), (0, 62, 82), 5.4)
        set_light(lights["kick"], (240, -120, 46), (0, 46, 30), 1.55)

        aim_camera(cam, loc_mm=(308, -172, 224), target_mm=(0, 52, 74), lens_mm=46.0, use_dof=False)
        scene.render.filepath = os.path.join(RENDER_DIR, "02-step1-base-acoustics.png")
        bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # SHOT 3: 03-step2-motherboard-dock.png — Step 2: Single Modular Motherboard & Magnetic Pogo Dock
    # -------------------------------------------------------------------------
    if want("03"):
        restore_lights()
        reset_all_transforms(term_root, term_tiers, pad_root, pad_tiers)
        clear_guides(guide_root)

        set_tree_visible(pad_root, False)
        for k in ("T0_screws", "T5a_bulkhead", "T5b_oring", "T5c_driver", "T5d_pr", "T6_shell", "T7_spine", "T8_fpc", "T9_cover", "T10_head_root"):
            set_tree_visible(term_tiers[k], False)

        term_tiers["T1_foot"].location.z = 0.0
        term_tiers["T2_brass"].location.z = 0.0
        term_tiers["T3_diffuser"].location.z = 11.0 * MM
        term_tiers["T4_pcb"].location.z = 28.0 * MM
        term_tiers["T4_pcb_screws"].location.z = 42.0 * MM

        for cx in (-30.5, 30.5):
            for cy in (9.0, 73.0):
                create_dashed_guide_rod(
                    f"G03_V_{cx:+.0f}_{cy:.0f}", (cx, cy, 7.5), (cx, cy, 44.0),
                    0.26, 2.2, 1.8, mats["guide_brass"], guide_root
                )
        for mx in (-22.0, 0.0, 22.0):
            create_dashed_guide_rod(
                f"G03_Dock_{mx:+.0f}", (mx, 2.5, 31.4), (mx, -12.0, 31.4),
                0.28, 2.0, 1.6, mats["guide_cyan"], guide_root
            )

        # Macro PCB studio lighting: rich deep emerald FR-4, gleaming gold pads, dark graphite floor, crisp IC packages!
        set_light(lights["key"], (250, -175, 260), (0, 41, 28), 2.55)
        set_light(lights["fill"], (-245, -110, 200), (-8, 40, 28), 1.45)
        set_light(lights["top"], (0, 38, 360), (0, 41, 28), 1.05)
        set_light(lights["rim"], (40, 280, 195), (0, 44, 28), 3.10)
        set_light(lights["kick"], (165, -140, 42), (0, 32, 10), 1.15)

        aim_camera(cam, loc_mm=(136, -96, 160), target_mm=(0, 40, 22), lens_mm=56.0, use_dof=False)
        scene.render.filepath = os.path.join(RENDER_DIR, "03-step2-motherboard-dock.png")
        bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # SHOT 4: 04-step3-spine-head-display.png — Step 3: Swept Spine Static FPC & 9.5 mm Floating Display Head
    # -------------------------------------------------------------------------
    if want("04"):
        restore_lights()
        reset_all_transforms(term_root, term_tiers, pad_root, pad_tiers)
        clear_guides(guide_root)

        set_tree_visible(pad_root, False)
        for k in ("T0_screws", "T4_pcb", "T4_pcb_screws", "T5a_bulkhead", "T5b_oring", "T5c_driver", "T5d_pr"):
            set_tree_visible(term_tiers[k], False)

        # Base seated solidly at Z = 0..36 mm; Spine lifted +12 mm, FPC +17 mm rear, Cover +32 mm rear!
        spine_dz = 12.0
        term_tiers["T7_spine"].location.z = spine_dz * MM
        fpc_off = n_thick * 17.0 + Vector((0, 0, spine_dz))
        term_tiers["T8_fpc"].location = (fpc_off.x * MM, fpc_off.y * MM, fpc_off.z * MM)
        cov_off = n_thick * 32.0 + Vector((0, 0, spine_dz))
        term_tiers["T9_cover"].location = (cov_off.x * MM, cov_off.y * MM, cov_off.z * MM)

        # Display Head lifted +24 mm Z so spine + FPC + cover sit cleanly unobstructed beneath/behind!
        head_dz = 24.0
        term_tiers["T10_head_root"].location = (head_base.x * MM, head_base.y * MM, (head_base.z + head_dz) * MM)
        term_tiers["T10a_backplate"].location.y = +11.0 * MM
        term_tiers["T10c_amoled"].location.y = -15.0 * MM
        term_tiers["T10d_glass"].location.y = -30.0 * MM

        for sx in (-8.0, 8.0):
            create_dashed_guide_rod(
                f"G04_SpineSeat_{sx:+.0f}", (sx, 58.9, 36.6), (sx, 58.9, 48.5),
                0.28, 2.0, 1.8, mats["guide_brass"], guide_root
            )
        sp_mid = (p_bot + p_top) * 0.5 + Vector((0.0, 0.0, spine_dz))
        create_dashed_guide_rod(
            "G04_FPCNormal", sp_mid + n_thick * 2.5, sp_mid + n_thick * 37.0,
            0.32, 2.2, 2.0, mats["guide_cyan"], guide_root
        )
        for s_off in (-11.5, 11.5):
            sp_sc = sp_mid + u_axis * s_off
            create_dashed_guide_rod(
                f"G04_SpineScrew_{s_off:+.0f}", sp_sc + n_thick * 3.5, sp_sc + n_thick * 36.5,
                0.24, 2.0, 1.8, mats["guide_brass"], guide_root
            )
        h_world = Vector((0.0, head_base.y, head_base.z + head_dz))
        h_fwd = Vector((0.0, -math.cos(math.radians(16.0)), math.sin(math.radians(16.0))))
        h_up = Vector((0.0, math.sin(math.radians(16.0)), math.cos(math.radians(16.0))))
        create_dashed_guide_rod(
            "G04_HeadCenter", h_world - h_fwd * 14.0, h_world + h_fwd * 34.0,
            0.32, 2.2, 2.0, mats["guide_cyan"], guide_root
        )
        for sx in (-25.0, 25.0):
            for sz in (-16.0, 16.0):
                pt = h_world + Vector((sx, 0, 0)) + h_up * sz
                create_dashed_guide_rod(
                    f"G04_HeadCorner_{sx:+.0f}_{sz:+.0f}", pt - h_fwd * 14.0, pt + h_fwd * 32.0,
                    0.22, 2.2, 2.0, mats["guide_brass"], guide_root
                )

        # Calibrated side-3/4 studio lighting: warm key illuminates orange FPC & spine groove cleanly, zero glare on AMOLED!
        set_light(lights["key"], (340, -160, 270), (0, 42, 70), 4.4)
        set_light(lights["fill"], (290, 240, 195), (0, 68, 66), 4.0)
        set_light(lights["top"], (40, 110, 420), (0, 52, 82), 1.8)
        set_light(lights["rim"], (-240, 280, 250), (0, 48, 72), 4.8)
        set_light(lights["kick"], (230, -90, 34), (0, 38, 12), 1.45)

        # Full stepped base + brass plinth + spine + copper FPC + cover plate + 9.5 mm head + AMOLED + glass ALL fit with generous margin!
        aim_camera(cam, loc_mm=(326, -74, 140), target_mm=(0, 44, 59), lens_mm=48.0, use_dof=False)
        scene.render.filepath = os.path.join(RENDER_DIR, "04-step3-spine-head-display.png")
        bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # SHOT 5: 05-step4-owo-pad-blowout.png — Step 4: Detachable OwO Pad Exploded Assembly
    # -------------------------------------------------------------------------
    if want("05"):
        restore_lights()
        reset_all_transforms(term_root, term_tiers, pad_root, pad_tiers)
        clear_guides(guide_root)

        set_tree_visible(term_root, False)
        set_tree_visible(pad_tiers["P7_trim"], False)

        # Clean 9-layer vertical stackup with generous switch stem visibility and ZERO cropping!
        pad_tiers["P0_screws"].location.z = 2.0 * MM
        pad_tiers["P1_foot"].location.z = 10.0 * MM
        pad_tiers["P2_brass"].location.z = 19.0 * MM
        pad_tiers["P3_diffuser"].location.z = 31.0 * MM
        pad_tiers["P4_pcb"].location.z = 45.0 * MM
        pad_tiers["P5_plate"].location.z = 59.0 * MM
        pad_tiers["P6_switches"].location.z = 78.0 * MM
        pad_tiers["P7_shell"].location.z = 105.0 * MM
        pad_tiers["P8_keycaps"].location.z = 127.0 * MM

        for cx in (-29.5, 29.5):
            for cy in (-21.0, 21.0):
                create_dashed_guide_rod(
                    f"G05_Corner_{cx:+.0f}_{cy:+.0f}", (cx, cy, 3.0), (cx, cy, 121.0),
                    0.28, 2.8, 2.4, mats["guide_brass"], guide_root
                )
        for kx in (-19.05, 0.0, 19.05):
            create_dashed_guide_rod(
                f"G05_KeyAxis_{kx:+.1f}", (kx, -2.0, 48.0), (kx, -2.0, 151.0),
                0.26, 2.4, 2.2, mats["guide_cyan"], guide_root
            )

        # Crisp dark studio lighting: icy bluish-white switches + sky-blue stems + deep emerald RP2040 PCB + stealth matte-black XDA caps!
        set_light(lights["key"], (-320, 250, 310), (0, 0, 76), 4.0)
        set_light(lights["fill"], (290, 190, 230), (0, 0, 74), 2.4)
        set_light(lights["top"], (0, 20, 430), (0, 0, 80), 1.6)
        set_light(lights["rim"], (80, -340, 270), (0, -4, 84), 4.8)
        set_light(lights["kick"], (-195, 185, 38), (0, 0, 26), 1.40)

        aim_camera(cam, loc_mm=(-258, 304, 214), target_mm=(0, 0, 78), lens_mm=46.0, use_dof=False)
        scene.render.filepath = os.path.join(RENDER_DIR, "05-step4-owo-pad-blowout.png")
        bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # SHOT 6: 06-step5-final-dock.png — Step 5: Final Assembled Pair + Magnetic Snap-Dock (20 mm gap)
    # -------------------------------------------------------------------------
    if want("06"):
        restore_lights()
        reset_all_transforms(term_root, term_tiers, pad_root, pad_tiers)
        clear_guides(guide_root)

        for k in ("T0_screws", "T4_pcb", "T4_pcb_screws", "T5a_bulkhead", "T5b_oring", "T5c_driver", "T5d_pr"):
            set_tree_visible(term_tiers[k], False)
        for k in ("P0_screws", "P4_pcb", "P5_plate"):
            set_tree_visible(pad_tiers[k], False)

        set_tree_visible(term_tiers["T6_dock_trim"], True)
        set_tree_visible(pad_tiers["P7_trim"], True)

        # Terminal at Y = 0..82 mm; OwO Pad aligned exactly 20.0 mm in front (Pad rear face Y = -20.0 mm!)
        pad_root.location = (0.0, -48.3 * MM, 0.0)

        # Twin sleek cyan magnetic alignment guide lines across the 20.0 mm dock gap (X = ±22.0, Z = 15.6 mm)!
        for side, mx in (("L", -22.0), ("R", 22.0)):
            create_dashed_guide_rod(
                f"G06_MagAlign_{side}", (mx, -20.2, 15.6), (mx, 0.2, 15.6),
                0.34, 2.4, 1.8, mats["guide_cyan"], guide_root
            )
            for gy in (-14.5, -10.0, -5.5):
                r_obj = create_cylinder(
                    f"G06_MagTick_{side}_{gy:.0f}", 0.85, 0.22, (mx, gy, 15.6), (90, 0, 0), 20, mats["guide_cyan"], guide_root
                )
                r_obj.visible_shadow = False
        create_dashed_guide_rod(
            "G06_PogoAxis", (0.0, -20.0, 15.6), (0.0, -1.2, 15.6),
            0.28, 1.8, 1.6, mats["guide_brass"], guide_root
        )

        # Museum-grade product lighting: strictly OFF the 16 deg AMOLED mirror angle so OLED ^ ◡ ^ pops pure #000000 & vivid cyan!
        set_light(lights["key"], (440, 85, 250), (0, 8, 42), 4.6)
        set_light(lights["fill"], (-390, -130, 185), (0, -10, 36), 2.4)
        set_light(lights["top"], (0, 340, 380), (0, 35, 50), 0.7)
        set_light(lights["rim"], (-90, 390, 300), (0, 32, 60), 6.0)
        set_light(lights["kick"], (-230, -190, 34), (0, -14, 10), 1.65)

        aim_camera(cam, loc_mm=(-278, -225, 148), target_mm=(0, 6, 44), lens_mm=50.0, use_dof=True, fstop=8.0)
        scene.render.filepath = os.path.join(RENDER_DIR, "06-step5-final-dock.png")
        bpy.ops.render.render(write_still=True)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only = None
    samples = 64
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
    build_studio_stage(mats)
    term_root, term_tiers = build_owo_terminal_r2_modular(mats)
    pad_root, pad_tiers = build_owo_pad_modular(mats)
    lights = build_studio_lighting()
    configure_cycles_metal(samples=samples)
    cam = setup_camera()

    # Save reproducible Blender 5.2.1 scene to TMP_DIR before rendering
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    render_all_blowout_views(term_root, term_tiers, pad_root, pad_tiers, mats, lights, cam, only_views=only_views)
    print("R2 Step-by-Step Blowout renders complete:", RENDER_DIR)


if __name__ == "__main__":
    main()
