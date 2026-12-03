"""
OwO Terminal + OwO Pad — Mini MacBook Pro Variation v07:
"Ultra-Thin Low-Profile Pocket MacBook (3.0" 16:10 OLED, 21.6 mm Closed!)"
Blender 5.2 LTS Cycles (Apple Silicon METAL) procedural CAD-grade mockup generator.

Outputs (1280x720 PNG, 64 samples + denoising, AgX Medium High Contrast):
  1. docs/mockups/mbp-variants/v07-low-profile-choc-slimbook/01-open-docked.png
  2. docs/mockups/mbp-variants/v07-low-profile-choc-slimbook/02-folded-closed.png
  3. docs/mockups/mbp-variants/v07-low-profile-choc-slimbook/03-hand-scale.png

Scale: 1 mm = 0.001 m (SI meters in Blender).
"""

import math
import os
import tempfile
from pathlib import Path
import struct
import zlib
import bpy
import bmesh
from mathutils import Matrix, Vector, Euler
import numpy as np

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
REPO_ROOT = str(Path(__file__).resolve().parents[4])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
_OWO_ASSET_DIR = os.environ.get("OWO_ASSET_DIR", "").strip() or os.path.join(_OWO_TMP_ROOT, "assets")
OUT_DIR = os.path.join(
    REPO_ROOT, "docs/mockups/mbp-variants/v07-low-profile-choc-slimbook"
)
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-mbp-v07")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Exact Millimeter Dimensions — Ultra-Thin Low-Profile Pocket MacBook (v07)
# ---------------------------------------------------------------------------
# Shared unibody width matching the 78.0 mm 3.0" 16:10 display lid
W_SHARED = 78.0

# OwO Pad (front detachable low-profile Choc / Gateron LP keyboard deck: Y in [-26.0, 0.0])
PAD_D = 26.0
PAD_R_FRONT = 5.0
PAD_R_REAR = 0.8

# OwO Terminal rear unibody base (Y in [0.0, +26.2])
# Total closed footprint: 78.0 x 52.2 mm (1.49:1 true MacBook Pro/Air planform!)
TERM_D = 26.2
TERM_R_FRONT = 0.8
TERM_R_REAR = 5.0

# Unified ultra-thin MacBook Air vertical stack (coplanar across Pad & Terminal!)
Z_FEET_TOP = 0.8          # 0.8 mm desk gap via 4x circular low-profile silicone feet
Z_BRASS_TOP = 3.0         # 2.2 mm visible satin C360 brass Weighted Base belly reveal
Z_DIFF_TOP = 4.6          # 1.6 mm smoky polycarbonate RGB Diffuser Rim
DECK_H = 14.8             # 14.8 mm top deck height (14.0 mm chassis slab above feet!)

# Low-profile Kailh Choc / Gateron LP keyboard well & sculpted PBT keycaps
WELL_W = 60.2
WELL_D = 19.4
WELL_DEPTH = 2.3          # Recessed well floor at Z = 12.5 mm
WELL_Y_CENTER = -12.6     # Leaves 3.7 mm front lip w/ thumb scoop, 2.9 mm rear dock wall
KEY_PITCH = 19.05         # Standard 19.05 mm pitch (Choc V2 / Gateron LP / MX-spaced Choc)
KEY_BASE = 17.6           # Ultra-slim chiclet/Choc sculpted PBT footprint
KEY_Z_BASE = 11.95        # Skirt tucked cleanly into recessed well
KEY_H = 3.00              # Top rim at Z = 14.95 mm (0.15 mm proud); dish center Z = 14.70 mm!
KEY_DISH_Z = 14.70

# Flush Magnetic 4-Pin Pogo Dock & Pad Rear Standalone USB-C (at Y = 0.0 seam)
POGO_Z = 9.7              # Centered in 4.6..14.8 mm CNC aluminum wall (2.1 mm clearance above/below!)
POGO_PITCH = 2.54
MAG_X = 15.5              # Symmetric ±15.5 mm N52 alignment magnets
MAG_DIA = 5.0             # Ø5.0 mm x 2.0 mm N52 magnets (2.6 mm aluminum walls above/below!)
PAD_USBC_X = -26.8        # Clear of left magnet (-15.5 ± 2.5) with solid 4.2 mm web

# Articulating Clamshell Hinge & Razor-Thin 6.0 mm Display Lid
HINGE_W = 54.0
HINGE_DIA = 6.0
HINGE_Y = 23.0            # Pivot Y: 23.0 - 49.0 = -26.0 mm -> exact flush front edge when closed!
HINGE_Z = 15.60           # Closed lid glass = 15.35 mm (+0.40 mm air gap over 14.95 mm keycaps!)

LID_W = 78.0              # 78.0 x 49.0 x 6.0 mm razor-thin Space Black CNC lid
LID_H = 49.0
LID_THICK = 6.0           # Closed total height = 15.60 + 6.00 = 21.60 mm!
LID_OPEN_DEG = 110.0      # 110° open viewing angle -> 20° reclined from vertical (alpha = 70°)

# 3.0" 16:10 Edge-to-Edge Pure-Black OLED Active Area (64.6 x 40.4 mm)
OLED_W = 64.6
OLED_H = 40.4
OLED_H_CENTER = 25.0      # 4.8 mm bottom chin, 3.8 mm top bezel on 49.0 mm lid!


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & Crisp Procedural 1280x800 (16:10) OLED UI Generator
# ---------------------------------------------------------------------------
def write_png_rgba(path: str, img_rgba: np.ndarray) -> None:
    """Write uint8 (H, W, 4) array to PNG using only stdlib zlib + struct."""
    h, w, c = img_rgba.shape
    assert c == 4
    raw_rows = b"".join(b"\x00" + img_rgba[y].tobytes() for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw_rows, level=6))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(png)


FONT_5X7 = {
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "3": ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "w": ["00000", "00000", "10001", "10001", "10101", "10101", "01010"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    '"': ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    "•": ["00000", "00000", "00100", "01110", "00100", "00000", "00000"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def generate_oled_texture(path: str) -> str:
    """Generate a crisp 1280x800 (16:10) pure-black OLED UI for OwO SLIM 3.0" LP."""
    W, H = 1280, 800
    img = np.zeros((H, W, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def add_circle(cx, cy, r, color, feather=2.0, alpha=1.0):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        mask = np.clip((r + feather - d) / (2.0 * feather), 0.0, 1.0) * alpha
        for ch in range(3):
            img[:, :, ch] = img[:, :, ch] * (1.0 - mask) + color[ch] * mask

    def add_glow(cx, cy, rx, ry, color, strength):
        d2 = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        g = np.exp(-d2 * 1.8) * strength
        for ch in range(3):
            img[:, :, ch] = np.clip(img[:, :, ch] + color[ch] * g, 0.0, 1.0)

    def add_rounded_rect(x0, y0, x1, y1, r, color, border_w=0.0, border_color=None):
        cx = (x0 + x1) * 0.5
        cy = (y0 + y1) * 0.5
        hx = (x1 - x0) * 0.5 - r
        hy = (y1 - y0) * 0.5 - r
        qx = np.maximum(np.abs(xx - cx) - hx, 0.0)
        qy = np.maximum(np.abs(yy - cy) - hy, 0.0)
        sdf = np.sqrt(qx * qx + qy * qy) - r
        fill = np.clip((1.0 - sdf) * 0.5, 0.0, 1.0)
        for ch in range(3):
            img[:, :, ch] = img[:, :, ch] * (1.0 - fill) + color[ch] * fill
        if border_w > 0.0 and border_color is not None:
            ring = np.clip((border_w - np.abs(sdf)) * 0.6, 0.0, 1.0)
            for ch in range(3):
                img[:, :, ch] = img[:, :, ch] * (1.0 - ring) + border_color[ch] * ring

    def draw_arc(cx, cy, rx, ry, a0_deg, a1_deg, thickness, color, glow_color=None):
        n = 140
        for i in range(n + 1):
            t = math.radians(a0_deg + (a1_deg - a0_deg) * (i / n))
            px = cx + rx * math.cos(t)
            py = cy + ry * math.sin(t)
            if glow_color is not None and i % 4 == 0:
                add_glow(px, py, thickness * 2.3, thickness * 2.3, glow_color, 0.025)
            add_circle(px, py, thickness, color, feather=1.8)

    def draw_text(text, x0, y0, scale, color, spacing=1.3):
        cursor_x = x0
        for ch in text:
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            for row_i, row in enumerate(glyph):
                for col_i, bit in enumerate(row):
                    if bit == "1":
                        px0 = int(round(cursor_x + col_i * scale))
                        py0 = int(round(y0 + row_i * scale))
                        px1 = int(round(px0 + scale))
                        py1 = int(round(py0 + scale))
                        img[max(0, py0):min(H, py1), max(0, px0):min(W, px1)] = color
            w_adv = 3.2 if ch in (".", '"', " ") else 5.0
            cursor_x += (w_adv + spacing) * scale

    def text_width(text, scale, spacing=1.3):
        total = 0.0
        for ch in text:
            w_adv = 3.2 if ch in (".", '"', " ") else 5.0
            total += (w_adv + spacing) * scale
        return total - spacing * scale

    # 1. Pure #000000 OLED canvas w/ subtle icy-cyan atmospheric glow behind OwO face
    add_glow(640, 368, 410, 185, (0.04, 0.22, 0.30), 0.32)

    # 2. Top macOS-inspired minimal menu bar (y = 0..76)
    img[0:76, :] = (0.032, 0.042, 0.060)
    img[75:78, :] = (0.10, 0.17, 0.23)

    # Traffic lights
    add_circle(50, 38, 12.0, (0.94, 0.34, 0.31), feather=1.5)
    add_circle(90, 38, 12.0, (0.95, 0.72, 0.20), feather=1.5)
    add_circle(130, 38, 12.0, (0.20, 0.78, 0.34), feather=1.5)

    # Top-right "OwO OS" + emerald live dot
    add_circle(995, 38, 7.5, (0.25, 0.96, 0.65), feather=1.5)
    add_glow(995, 38, 22, 22, (0.15, 0.85, 0.55), 0.45)
    draw_text("OwO OS", 1024, 21, 5.0, (0.78, 0.94, 1.00), spacing=1.3)

    # 3. Expressive Glowing OwO Face: ( ^ ◡ ^ ) centered in 16:10 widescreen canvas
    face_cy = 358
    cyan_bright = (0.72, 0.96, 1.00)
    white_core = (0.95, 0.99, 1.00)
    cyan_glow = (0.18, 0.80, 1.00)

    # Outer parentheses "(" and ")"
    draw_arc(280, face_cy, 62, 124, 122, 238, 13.5, cyan_bright, cyan_glow)
    draw_arc(1000, face_cy, 62, 124, -58, 58, 13.5, cyan_bright, cyan_glow)

    # Happy curved eyes "^" and "^"
    draw_arc(452, face_cy + 12, 62, 56, 200, 340, 15.0, white_core, cyan_glow)
    draw_arc(828, face_cy + 12, 62, 56, 200, 340, 15.0, white_core, cyan_glow)

    # Cute glowing smile "◡"
    draw_arc(640, face_cy + 18, 64, 54, 22, 158, 14.2, cyan_bright, cyan_glow)

    # Soft cyan cheek blushes
    add_glow(364, face_cy + 74, 42, 22, (0.35, 0.72, 1.00), 0.48)
    add_glow(916, face_cy + 74, 42, 22, (0.35, 0.72, 1.00), 0.48)
    add_circle(364, face_cy + 74, 10.5, (0.46, 0.88, 1.00), feather=2.5, alpha=0.85)
    add_circle(916, face_cy + 74, 10.5, (0.46, 0.88, 1.00), feather=2.5, alpha=0.85)

    # 4. Crisp Status Pill at Bottom: 'OwO SLIM • 3.0" LP'
    add_rounded_rect(
        72, 620, 1208, 742, 22.0,
        color=(0.028, 0.048, 0.076),
        border_w=2.6,
        border_color=(0.18, 0.46, 0.62),
    )

    label = 'OwO SLIM • 3.0" LP'
    scale = 7.4
    tw = text_width(label, scale, spacing=1.4)
    start_x = (W - tw) * 0.5
    draw_text(label, start_x, 656, scale, (0.90, 0.98, 1.00), spacing=1.4)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def generate_lid_emblem_texture(path: str) -> str:
    """Generate a subtle minimal high-res 'OwO' emblem mask for the Space Black lid."""
    W, H = 1024, 512
    mask = np.zeros((H, W), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def ring(cx, cy, r_out, r_in):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        outer = np.clip((r_out + 1.5 - d) / 3.0, 0.0, 1.0)
        inner = np.clip((d - (r_in - 1.5)) / 3.0, 0.0, 1.0)
        return outer * inner

    def segment(x0, y0, x1, y1, rad):
        dx, dy = x1 - x0, y1 - y0
        l2 = dx * dx + dy * dy + 1e-6
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / l2, 0.0, 1.0)
        px = x0 + t * dx
        py = y0 + t * dy
        d = np.sqrt((xx - px) ** 2 + (yy - py) ** 2)
        return np.clip((rad + 1.5 - d) / 3.0, 0.0, 1.0)

    # Geometric crisp "O w O" minimal debossed emblem (PNG row 0 = top -> V=1)
    mask = np.maximum(mask, ring(306, 256, 82, 55))
    mask = np.maximum(mask, ring(718, 256, 82, 55))
    w_segs = [
        (428, 218, 464, 322),
        (464, 322, 512, 244),
        (512, 244, 560, 322),
        (560, 322, 596, 218),
    ]
    for x0, y0, x1, y1 in w_segs:
        mask = np.maximum(mask, segment(x0, y0, x1, y1, 13.5))

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    v = np.clip(mask * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 0] = v
    rgba[:, :, 1] = v
    rgba[:, :, 2] = v
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


# ---------------------------------------------------------------------------
# Scene Reset & Cycles METAL Configuration
# ---------------------------------------------------------------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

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
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 4

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    for look_name in ("AgX - Medium High Contrast", "Medium High Contrast", "None"):
        try:
            scene.view_settings.look = look_name
            break
        except TypeError:
            continue
    scene.view_settings.exposure = 0.0

    # Moody studio dark horizon world so razor-thin Space Black edges catch clean rim highlights
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_c = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.024, 0.029, 0.038, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.006, 0.008, 0.012, 1.0)
    nt.links.new(tex_c.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.48
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Materials (Blender 5.2 Principled BSDF)
# ---------------------------------------------------------------------------
def build_materials(oled_png: str, emblem_png: str) -> dict:
    mats = {}

    def new_mat(name):
        m = bpy.data.materials.new(name)
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m, nt, bsdf, out

    # 1. Space Black CNC Bead-Blasted Anodized 6061 Aluminum (#16181C)
    m, nt, bsdf, _ = new_mat("SpaceBlack_Alu")
    bsdf.inputs["Base Color"].default_value = (0.025, 0.028, 0.035, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Specular IOR Level"].default_value = 0.54
    bsdf.inputs["Coat Weight"].default_value = 0.06
    bsdf.inputs["Coat Roughness"].default_value = 0.22
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 1800.0
    ns.inputs["Detail"].default_value = 8.0
    ns.inputs["Roughness"].default_value = 0.6
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.032
    bm.inputs["Distance"].default_value = 0.00005
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu"] = m

    # 2. Space Black Lid Top w/ Crisp Glossy-Debossed 'OwO' Emblem
    m, nt, bsdf, _ = new_mat("SpaceBlack_LidBack")
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.60
    tex_img = nt.nodes.new("ShaderNodeTexImage")
    img_emb = bpy.data.images.load(emblem_png)
    img_emb.colorspace_settings.name = "Non-Color"
    tex_img.image = img_emb
    tex_img.extension = "CLIP"
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex_img.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (0.025, 0.028, 0.035, 1.0)
    mix_col.inputs[7].default_value = (0.072, 0.082, 0.100, 1.0)
    nt.links.new(tex_img.outputs["Color"], mix_col.inputs[0])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.28
    mr.inputs["To Max"].default_value = 0.05
    nt.links.new(tex_img.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    mc = nt.nodes.new("ShaderNodeMapRange")
    mc.inputs["To Min"].default_value = 0.06
    mc.inputs["To Max"].default_value = 0.85
    nt.links.new(tex_img.outputs["Color"], mc.inputs["Value"])
    nt.links.new(mc.outputs["Result"], bsdf.inputs["Coat Weight"])

    bump_e = nt.nodes.new("ShaderNodeBump")
    bump_e.invert = True
    bump_e.inputs["Strength"].default_value = 0.35
    bump_e.inputs["Distance"].default_value = 0.00024
    nt.links.new(tex_img.outputs["Color"], bump_e.inputs["Height"])
    nt.links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])
    mats["lid_back"] = m

    # 3. Jet-Black Recessed Keyboard Well / Hinge Barrel
    m, nt, bsdf, _ = new_mat("JetBlack_Clutch")
    bsdf.inputs["Base Color"].default_value = (0.011, 0.012, 0.016, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.42
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Specular IOR Level"].default_value = 0.45
    mats["clutch"] = m

    # 4. Satin C360 Brass Weighted Base Plinth
    m, nt, bsdf, _ = new_mat("SatinBrass_Base")
    bsdf.inputs["Base Color"].default_value = (0.54, 0.40, 0.18, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.95
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["Specular IOR Level"].default_value = 0.56
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (40.0, 600.0, 600.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 6.0
    ns.inputs["Detail"].default_value = 6.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.025
    bm.inputs["Distance"].default_value = 0.00004
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["brass"] = m

    # 5. Smoky Translucent Polycarbonate RGB Diffuser Rim (active cyan glow)
    m, nt, bsdf, _ = new_mat("SmokyPC_Diffuser")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.09, 0.13, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["IOR"].default_value = 1.58
    bsdf.inputs["Transmission Weight"].default_value = 0.44
    bsdf.inputs["Emission Color"].default_value = (0.24, 0.85, 1.00, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 2.0
    mats["diffuser"] = m

    # 6. Matte-Black Low-Profile Sculpted Choc PBT Keycaps (rich stealth obsidian matte)
    m, nt, bsdf, _ = new_mat("MatteBlack_PBT")
    bsdf.inputs["Base Color"].default_value = (0.0028, 0.0032, 0.0042, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Specular IOR Level"].default_value = 0.11
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2800.0
    ns.inputs["Detail"].default_value = 8.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.075
    bm.inputs["Distance"].default_value = 0.00005
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["pbt"] = m

    # 7. Crisp Per-Key Backlight Halo Ring
    m, nt, bsdf, _ = new_mat("Key_Backlight")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.95, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Emission Color"].default_value = (0.60, 0.93, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 6.2
    mats["key_glow"] = m

    # 8. Matte-Black Silicone Feet & Elastomer Display Gasket
    m, nt, bsdf, _ = new_mat("Silicone_Black")
    bsdf.inputs["Base Color"].default_value = (0.009, 0.010, 0.012, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.74
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
    mats["silicone"] = m

    # 9. Glossy Black Edge-to-Edge Cover Glass
    m, nt, bsdf, _ = new_mat("Display_BlackGlass")
    bsdf.inputs["Base Color"].default_value = (0.002, 0.003, 0.004, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.48
    bsdf.inputs["Specular IOR Level"].default_value = 0.24
    bsdf.inputs["Coat Weight"].default_value = 0.42
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    mats["black_glass"] = m

    # 10. Emissive 3.0" 16:10 Pure-Black OLED Display Surface (Apple-grade AR anti-reflective coating)
    m, nt, bsdf, _ = new_mat("OLED_Screen")
    bsdf.inputs["Base Color"].default_value = (0.001, 0.001, 0.002, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Specular IOR Level"].default_value = 0.06
    bsdf.inputs["Coat Weight"].default_value = 0.07
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(oled_png)
    tex.image = img
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.4
    mats["oled"] = m

    # 11. Gold-Plated Mill-Max Pogo Pins & USB-C Contacts
    m, nt, bsdf, _ = new_mat("MillMax_Gold")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.72, 0.24, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.16
    mats["gold"] = m

    # 12. Brushed Nickel-Plated N52 Alignment Magnets
    m, nt, bsdf, _ = new_mat("N52_Nickel")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.78, 0.81, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.20
    mats["nickel"] = m

    # 13. Stainless Steel USB-C Shroud
    m, nt, bsdf, _ = new_mat("USBC_Steel")
    bsdf.inputs["Base Color"].default_value = (0.60, 0.62, 0.66, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.22
    mats["steel"] = m

    # 14. Acoustic Grille Interior Dark Mesh
    m, nt, bsdf, _ = new_mat("Acoustic_Dark")
    bsdf.inputs["Base Color"].default_value = (0.005, 0.006, 0.008, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.10
    mats["acoustic_dark"] = m

    # 15. Matte Dark Graphite Desk Plane
    m, nt, bsdf, _ = new_mat("Desk_Graphite")
    bsdf.inputs["Base Color"].default_value = (0.0055, 0.0065, 0.0085, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.64
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 320.0
    ns.inputs["Detail"].default_value = 6.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.02
    bm.inputs["Distance"].default_value = 0.0001
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["desk"] = m

    return mats


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------
def rounded_rect_2d(
    x0: float, x1: float, y0: float, y1: float,
    r_fl: float, r_fr: float, r_rr: float, r_rl: float,
    seg: int = 8,
):
    pts = []
    corners = [
        (x0 + r_fl, y0 + r_fl, r_fl, math.pi, 1.5 * math.pi),
        (x1 - r_fr, y0 + r_fr, r_fr, 1.5 * math.pi, 2.0 * math.pi),
        (x1 - r_rr, y1 - r_rr, r_rr, 0.0, 0.5 * math.pi),
        (x0 + r_rl, y1 - r_rl, r_rl, 0.5 * math.pi, math.pi),
    ]
    for cx, cy, r, a0, a1 in corners:
        r_use = max(0.05, r)
        for i in range(seg + 1):
            a = a0 + (a1 - a0) * (i / seg)
            pts.append((cx + r_use * math.cos(a), cy + r_use * math.sin(a)))
    return pts


def create_mesh_obj(name: str, bm: bmesh.types.BMesh, mat, parent=None, smooth_angle_deg: float = 35.0):
    mesh = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent

    if smooth_angle_deg is not None:
        mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
        mod.split_angle = math.radians(smooth_angle_deg)
        mod.use_edge_angle = True
    return obj


def build_lofted_rounded_slab(
    name: str,
    rings_spec: list,
    mat,
    parent=None,
    seg: int = 8,
    smooth_angle_deg: float = 40.0,
):
    bm = bmesh.new()
    rings = []
    for spec in rings_spec:
        x0, x1, y0, y1, rfl, rfr, rrr, rrl, z_spec = spec
        pts2d = rounded_rect_2d(x0, x1, y0, y1, rfl, rfr, rrr, rrl, seg=seg)
        ring_verts = []
        for x, y in pts2d:
            z = z_spec(x, y) if callable(z_spec) else z_spec
            ring_verts.append(bm.verts.new((mm(x), mm(y), mm(z))))
        rings.append(ring_verts)

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=smooth_angle_deg)


def apply_boolean_diff(target_obj, cutter_obj):
    mod = target_obj.modifiers.new(name="BoolDiff", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)


def make_stadium_prism(name: str, w_mm: float, h_mm: float, depth_mm: float, axis="Y"):
    bm = bmesh.new()
    r = min(w_mm, h_mm) * 0.49
    pts = rounded_rect_2d(-w_mm / 2, w_mm / 2, -h_mm / 2, h_mm / 2, r, r, r, r, seg=6)
    v0, v1 = [], []
    for u, v in pts:
        if axis == "Y":
            v0.append(bm.verts.new((mm(u), mm(-depth_mm / 2), mm(v))))
            v1.append(bm.verts.new((mm(u), mm(+depth_mm / 2), mm(v))))
        else:
            v0.append(bm.verts.new((mm(u), mm(v), mm(-depth_mm / 2))))
            v1.append(bm.verts.new((mm(u), mm(v), mm(+depth_mm / 2))))
    n = len(pts)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((v0[i], v0[ni], v1[ni], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, None, parent=None, smooth_angle_deg=None)


def build_usbc_port(name: str, center_mm: Vector, facing_sign: float, mats: dict, parent):
    cx, cy, cz = center_mm.x, center_mm.y, center_mm.z
    bm = bmesh.new()
    w, h, d = 8.4, 2.75, 4.5
    r = h * 0.48
    outer_pts = rounded_rect_2d(-w / 2, w / 2, -h / 2, h / 2, r, r, r, r, seg=6)
    wi, hi = w - 0.55, h - 0.55
    ri = hi * 0.48
    inner_pts = rounded_rect_2d(-wi / 2, wi / 2, -hi / 2, hi / 2, ri, ri, ri, ri, seg=6)

    y_front = cy - facing_sign * 0.30
    y_back = cy - facing_sign * (0.30 + d)
    n = len(outer_pts)

    of = [bm.verts.new((mm(cx + u), mm(y_front), mm(cz + v))) for u, v in outer_pts]
    ob = [bm.verts.new((mm(cx + u), mm(y_back), mm(cz + v))) for u, v in outer_pts]
    inf = [bm.verts.new((mm(cx + u), mm(y_front), mm(cz + v))) for u, v in inner_pts]
    inb = [bm.verts.new((mm(cx + u), mm(y_back), mm(cz + v))) for u, v in inner_pts]

    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((of[i], of[ni], ob[ni], ob[i]))
        bm.faces.new((inf[i], inb[i], inb[ni], inf[ni]))
        bm.faces.new((of[i], inf[i], inf[ni], of[ni]))
    bm.faces.new(inb)
    create_mesh_obj(f"{name}_Shroud", bm, mats["steel"], parent=parent, smooth_angle_deg=40.0)

    bm_t = bmesh.new()
    bmesh.ops.create_cube(bm_t, size=1.0)
    bmesh.ops.scale(bm_t, vec=(mm(6.4), mm(3.6), mm(0.62)), verts=bm_t.verts)
    bmesh.ops.translate(bm_t, vec=(mm(cx), mm(cy - facing_sign * 2.3), mm(cz)), verts=bm_t.verts)
    create_mesh_obj(f"{name}_Tongue", bm_t, mats["clutch"], parent=parent, smooth_angle_deg=30.0)

    bm_g = bmesh.new()
    bmesh.ops.create_cube(bm_g, size=1.0)
    bmesh.ops.scale(bm_g, vec=(mm(5.4), mm(1.2), mm(0.70)), verts=bm_g.verts)
    bmesh.ops.translate(bm_g, vec=(mm(cx), mm(cy - facing_sign * 1.2), mm(cz)), verts=bm_g.verts)
    create_mesh_obj(f"{name}_Pins", bm_g, mats["gold"], parent=parent, smooth_angle_deg=30.0)


def build_cylinder(name: str, center_mm, radius_mm, length_mm, axis, mat, parent, segs=32):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=mm(radius_mm),
        radius2=mm(radius_mm),
        depth=mm(length_mm),
    )
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(mm(center_mm[0]), mm(center_mm[1]), mm(center_mm[2])), verts=bm.verts)
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=35.0 if mat is not None else None)


def build_macbook_feet(prefix: str, positions_xy: list, mats: dict, parent):
    """Build low-profile circular MacBook Air silicone feet (Z = 0.0 -> 0.8 mm)."""
    for idx, (fx, fy) in enumerate(positions_xy):
        build_cylinder(f"{prefix}_Foot_{idx}", (fx, fy, 0.42), 3.6, 0.84, "Z", mats["silicone"], parent, segs=28)
        build_cylinder(f"{prefix}_FootRing_{idx}", (fx, fy, 0.78), 3.95, 0.42, "Z", mats["clutch"], parent, segs=28)


def build_low_profile_choc_keycap(
    name: str, cx_mm: float, cy_mm: float, z_base_mm: float, mats: dict, parent, homing: bool = False
):
    """
    Build an ultra-slim sculpted low-profile Kailh Choc / Gateron LP PBT keycap
    (17.6 x 17.6 mm base, 3.00 mm tall -> top rim at Z = 14.95 mm, gentle dish at Z = 14.70 mm).
    Clean chiclet/Choc MacBook Pro keyboard aesthetic.
    """
    bm = bmesh.new()
    # Profile stations: (half_size_mm, corner_r_mm, z_offset_mm)
    stations = [
        (8.80, 1.35, 0.00),
        (8.76, 1.38, 0.40),
        (8.52, 1.48, 1.45),
        (8.22, 1.62, 2.45),
        (7.92, 1.72, 2.86),
        (7.60, 1.72, 3.00),
    ]
    seg = 6
    rings = []
    for hs, cr, dz in stations:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rv = [bm.verts.new((mm(cx_mm + x), mm(cy_mm + y), mm(z_base_mm + dz))) for x, y in pts]
        rings.append(rv)

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    bm.faces.new(list(reversed(rings[0])))

    # Shallow ergonomic finger dish (rim at +3.00 mm -> center at +2.75 mm -> Z = 14.70 mm)
    dish_rings = [
        (5.4, 1.35, 2.88),
        (2.6, 0.70, 2.78),
    ]
    prev_ring = rings[-1]
    for hs, cr, dz in dish_rings:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rv = [bm.verts.new((mm(cx_mm + x), mm(cy_mm + y), mm(z_base_mm + dz))) for x, y in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], rv[ni], rv[i]))
        prev_ring = rv

    v_center = bm.verts.new((mm(cx_mm), mm(cy_mm), mm(z_base_mm + 2.75)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], v_center))

    create_mesh_obj(name, bm, mats["pbt"], parent=parent, smooth_angle_deg=44.0)

    if homing:
        bm_h = bmesh.new()
        bmesh.ops.create_cube(bm_h, size=1.0)
        bmesh.ops.scale(bm_h, vec=(mm(4.4), mm(0.50), mm(0.24)), verts=bm_h.verts)
        bmesh.ops.translate(bm_h, vec=(mm(cx_mm), mm(cy_mm - 4.4), mm(z_base_mm + 2.94)), verts=bm_h.verts)
        create_mesh_obj(f"{name}_Homing", bm_h, mats["pbt"], parent=parent, smooth_angle_deg=30.0)


# ---------------------------------------------------------------------------
# Build Complete Ultra-Thin Pocket MacBook Assembly (returns root, pad, term, lid)
# ---------------------------------------------------------------------------
def build_slimbook_unit(prefix: str, mats: dict):
    unit_root = bpy.data.objects.new(f"{prefix}_Root", None)
    bpy.context.collection.objects.link(unit_root)

    # ---- ASSEMBLY 1: OwO Pad (Front Low-Profile Choc Keyboard Deck) ----
    pad_root = bpy.data.objects.new(f"{prefix}_Pad_Root", None)
    bpy.context.collection.objects.link(pad_root)
    pad_root.parent = unit_root

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    py0, py1 = -PAD_D, 0.0

    # 1. Low-profile circular silicone feet (Z = 0.0 -> 0.8 mm)
    build_macbook_feet(
        f"{prefix}_Pad",
        [(-28.5, -19.5), (28.5, -19.5), (-28.5, -6.5), (28.5, -6.5)],
        mats,
        pad_root,
    )

    # 2. Satin C360 Brass Weighted Base belly reveal (Z = 0.8 -> 3.0 mm)
    pad_brass = [
        (x0 + 2.4, x1 - 2.4, py0 + 2.4, py1 - 0.8, 3.4, 3.4, 0.6, 0.6, Z_FEET_TOP),
        (x0 + 1.4, x1 - 1.4, py0 + 1.4, py1 - 0.5, 4.0, 4.0, 0.7, 0.7, 1.35),
        (x0 + 0.7, x1 - 0.7, py0 + 0.7, py1 - 0.25, 4.5, 4.5, 0.75, 0.75, 2.15),
        (x0 + 0.45, x1 - 0.45, py0 + 0.45, py1 - 0.15, 4.7, 4.7, 0.8, 0.8, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab(f"{prefix}_Pad_BrassBase", pad_brass, mats["brass"], parent=pad_root, seg=10)

    # 3. Smoky Translucent Polycarbonate RGB Diffuser Rim (Z = 3.0 -> 4.6 mm)
    pad_diff = [
        (x0 + 0.42, x1 - 0.42, py0 + 0.42, py1 - 0.18, 4.7, 4.7, 0.8, 0.8, Z_BRASS_TOP - 0.02),
        (x0 + 0.34, x1 - 0.34, py0 + 0.34, py1 - 0.14, 4.76, 4.76, 0.8, 0.8, Z_BRASS_TOP + 0.25),
        (x0 + 0.34, x1 - 0.34, py0 + 0.34, py1 - 0.14, 4.76, 4.76, 0.8, 0.8, Z_DIFF_TOP - 0.25),
        (x0 + 0.42, x1 - 0.42, py0 + 0.42, py1 - 0.18, 4.7, 4.7, 0.8, 0.8, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab(f"{prefix}_Pad_Diffuser", pad_diff, mats["diffuser"], parent=pad_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Top Shell (Z = 4.6 -> 14.8 mm)
    pad_shell_rings = [
        (x0 + 0.38, x1 - 0.38, py0 + 0.38, py1 - 0.12, 4.7, 4.7, 0.8, 0.8, Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, py0 + 0.00, py1 - 0.05, PAD_R_FRONT, PAD_R_FRONT, PAD_R_REAR, PAD_R_REAR, Z_DIFF_TOP + 0.50),
        (x0 + 0.00, x1 - 0.00, py0 + 0.00, py1 - 0.05, PAD_R_FRONT, PAD_R_FRONT, PAD_R_REAR, PAD_R_REAR, DECK_H - 0.55),
        (x0 + 0.48, x1 - 0.48, py0 + 0.48, py1 - 0.35, 4.6, 4.6, 0.7, 0.7, DECK_H),
    ]
    pad_shell = build_lofted_rounded_slab(
        f"{prefix}_Pad_AluShell", pad_shell_rings, mats["alu"], parent=pad_root, seg=10, smooth_angle_deg=None
    )

    # (a) Recessed keyboard well (60.2 x 19.4 x 2.3 mm deep -> floor Z = 12.5 mm)
    well_cut = build_lofted_rounded_slab(
        f"{prefix}_Cutter_Well",
        [
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 1.8, 1.8, 1.8, 1.8, DECK_H - WELL_DEPTH),
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 1.8, 1.8, 1.8, 1.8, DECK_H - 0.30),
            (-WELL_W / 2 - 0.30, WELL_W / 2 + 0.30, WELL_Y_CENTER - WELL_D / 2 - 0.30, WELL_Y_CENTER + WELL_D / 2 + 0.30, 2.0, 2.0, 2.0, 2.0, DECK_H + 0.25),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(pad_shell, well_cut)

    # (b) Iconic crisp MacBook Pro front center thumb-scoop notch at Y = -26.0 mm
    scoop = make_stadium_prism(f"{prefix}_Cutter_ThumbScoop", 19.0, 3.0, 4.6, axis="Y")
    scoop.location = (0.0, mm(py0 + 0.5), mm(DECK_H - 0.05))
    apply_boolean_diff(pad_shell, scoop)

    # (c) Rear standalone USB-C cutout on Pad (X = -26.8 mm, Z = 9.7 mm)
    pad_uc = make_stadium_prism(f"{prefix}_Cutter_PadUSBC", 9.2, 3.4, 6.0, axis="Y")
    pad_uc.location = (mm(PAD_USBC_X), mm(py1 - 1.2), mm(POGO_Z))
    apply_boolean_diff(pad_shell, pad_uc)

    # (d) Rear pogo pocket + flanking N52 magnet counterbores
    pogo_cut = make_stadium_prism(f"{prefix}_Cutter_PadPogo", 13.0, 4.2, 2.5, axis="Y")
    pogo_cut.location = (0.0, mm(py1 - 0.6), mm(POGO_Z))
    apply_boolean_diff(pad_shell, pogo_cut)
    for sgn, tag in ((-1, "L"), (1, "R")):
        mc = build_cylinder(f"{prefix}_Cutter_PadMag_{tag}", (sgn * MAG_X, py1 - 0.6, POGO_Z), MAG_DIA / 2 + 0.12, 2.4, "Y", None, None, segs=24)
        apply_boolean_diff(pad_shell, mc)

    es_pad = pad_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_pad.split_angle = math.radians(34.0)
    es_pad.use_edge_angle = True

    # 5. Jet-Black Keyboard Well Floor Liner
    build_lofted_rounded_slab(
        f"{prefix}_Pad_WellFloor",
        [
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.7, 1.7, 1.7, 1.7, DECK_H - WELL_DEPTH - 0.05),
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.7, 1.7, 1.7, 1.7, DECK_H - WELL_DEPTH + 0.12),
        ],
        mats["clutch"],
        parent=pad_root,
        seg=8,
    )

    # 6. 3x Low-Profile Kailh Choc / Gateron LP Sculpted PBT Keycaps + Per-Key Backlight Ring
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        # Crisp per-key icy white-cyan backlight halo peeking tightly around each low-profile cap
        glow_rings = [
            (kx - 8.70, kx + 8.70, WELL_Y_CENTER - 8.70, WELL_Y_CENTER + 8.70, 1.4, 1.4, 1.4, 1.4, DECK_H - WELL_DEPTH + 0.12),
            (kx - 8.70, kx + 8.70, WELL_Y_CENTER - 8.70, WELL_Y_CENTER + 8.70, 1.4, 1.4, 1.4, 1.4, DECK_H - WELL_DEPTH + 0.62),
        ]
        build_lofted_rounded_slab(f"{prefix}_Pad_KeyGlow_{idx}", glow_rings, mats["key_glow"], parent=pad_root, seg=6)

        build_low_profile_choc_keycap(
            f"{prefix}_Pad_Keycap_{idx}", kx, WELL_Y_CENTER, KEY_Z_BASE, mats, pad_root, homing=(idx == 1)
        )

    # 7. Pad Rear Mating Hardware (pogo targets + magnets + standalone USB-C)
    pogo_ins = make_stadium_prism(f"{prefix}_Pad_PogoIns", 12.6, 3.8, 1.4, axis="Y")
    pogo_ins.location = (0.0, mm(py1 - 0.70), mm(POGO_Z))
    pogo_ins.data.materials.append(mats["clutch"])
    pogo_ins.parent = pad_root
    for pi in range(4):
        px = (pi - 1.5) * POGO_PITCH
        build_cylinder(f"{prefix}_Pad_Target_{pi}", (px, py1 - 0.10, POGO_Z), 0.75, 0.30, "Y", mats["gold"], pad_root, segs=20)
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"{prefix}_Pad_Mag_{tag}", (sgn * MAG_X, py1 - 0.38, POGO_Z), MAG_DIA / 2, 0.80, "Y", mats["nickel"], pad_root, segs=28)
    build_usbc_port(f"{prefix}_Pad_USBC", Vector((PAD_USBC_X, py1, POGO_Z)), facing_sign=+1.0, mats=mats, parent=pad_root)

    # ---- ASSEMBLY 2: OwO Terminal Rear Base + Hinge + 6.0 mm Lid ----
    term_root = bpy.data.objects.new(f"{prefix}_Term_Root", None)
    bpy.context.collection.objects.link(term_root)
    term_root.parent = unit_root

    ty0, ty1 = 0.0, TERM_D

    # 1. Circular silicone feet
    build_macbook_feet(
        f"{prefix}_Term",
        [(-28.5, 6.8), (28.5, 6.8), (-28.5, 19.6), (28.5, 19.6)],
        mats,
        term_root,
    )

    # 2. Satin C360 Brass Weighted Base belly reveal (100% coplanar across dock seam!)
    term_brass = [
        (x0 + 2.4, x1 - 2.4, ty0 + 0.8, ty1 - 2.4, 0.6, 0.6, 3.4, 3.4, Z_FEET_TOP),
        (x0 + 1.4, x1 - 1.4, ty0 + 0.5, ty1 - 1.4, 0.7, 0.7, 4.0, 4.0, 1.35),
        (x0 + 0.7, x1 - 0.7, ty0 + 0.25, ty1 - 0.7, 0.75, 0.75, 4.5, 4.5, 2.15),
        (x0 + 0.45, x1 - 0.45, ty0 + 0.15, ty1 - 0.45, 0.8, 0.8, 4.7, 4.7, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab(f"{prefix}_Term_BrassBase", term_brass, mats["brass"], parent=term_root, seg=10)

    # 3. Smoky Polycarbonate RGB Diffuser Rim (100% coplanar across dock seam!)
    term_diff = [
        (x0 + 0.42, x1 - 0.42, ty0 + 0.18, ty1 - 0.42, 0.8, 0.8, 4.7, 4.7, Z_BRASS_TOP - 0.02),
        (x0 + 0.34, x1 - 0.34, ty0 + 0.14, ty1 - 0.34, 0.8, 0.8, 4.76, 4.76, Z_BRASS_TOP + 0.25),
        (x0 + 0.34, x1 - 0.34, ty0 + 0.14, ty1 - 0.34, 0.8, 0.8, 4.76, 4.76, Z_DIFF_TOP - 0.25),
        (x0 + 0.42, x1 - 0.42, ty0 + 0.18, ty1 - 0.42, 0.8, 0.8, 4.7, 4.7, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab(f"{prefix}_Term_Diffuser", term_diff, mats["diffuser"], parent=term_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Rear Unibody Base Shell (Z = 4.6 -> 14.8 mm)
    # Note: clean 1.6 mm rear-top bevel allows the 6.0 mm lid to rotate 0°..120° with ZERO collision!
    term_shell_rings = [
        (x0 + 0.38, x1 - 0.38, ty0 + 0.12, ty1 - 0.38, 0.8, 0.8, 4.7, 4.7, Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, ty0 + 0.05, ty1 - 0.00, TERM_R_FRONT, TERM_R_FRONT, TERM_R_REAR, TERM_R_REAR, Z_DIFF_TOP + 0.50),
        (x0 + 0.00, x1 - 0.00, ty0 + 0.05, ty1 - 0.00, TERM_R_FRONT, TERM_R_FRONT, TERM_R_REAR, TERM_R_REAR, DECK_H - 1.35),
        (x0 + 0.48, x1 - 0.48, ty0 + 0.35, ty1 - 1.45, 0.7, 0.7, 4.1, 4.1, DECK_H),
    ]
    term_shell = build_lofted_rounded_slab(
        f"{prefix}_Term_AluShell", term_shell_rings, mats["alu"], parent=term_root, seg=10, smooth_angle_deg=None
    )

    # (a) Sculpted MacBook hinge clutch pocket at rear top (56.0 W, Y in [20.4, 27.0], Z = 10.6..16.0)
    clutch_cut = build_lofted_rounded_slab(
        f"{prefix}_Cutter_Clutch",
        [
            (-28.0, 28.0, 20.4, 27.2, 1.4, 1.4, 0.4, 0.4, 10.8),
            (-28.0, 28.0, 20.4, 27.2, 1.4, 1.4, 0.4, 0.4, 16.0),
        ],
        None,
        parent=None,
        seg=6,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(term_shell, clutch_cut)

    # (b) Front pogo header + magnet pockets
    fpogo_cut = make_stadium_prism(f"{prefix}_Cutter_TermPogo", 13.0, 4.2, 2.5, axis="Y")
    fpogo_cut.location = (0.0, mm(0.6), mm(POGO_Z))
    apply_boolean_diff(term_shell, fpogo_cut)
    for sgn, tag in ((-1, "L"), (1, "R")):
        mc = build_cylinder(f"{prefix}_Cutter_TermMag_{tag}", (sgn * MAG_X, 0.6, POGO_Z), MAG_DIA / 2 + 0.12, 2.4, "Y", None, None, segs=24)
        apply_boolean_diff(term_shell, mc)

    # (c) 2x Twin Recessed Rear USB-C Ports (Upstream Host + Hub Port 1, X = ±21.5 mm, Z = 9.3 mm)
    REAR_USBC_Z = 9.3
    for sgn, tag in ((-1, "Host"), (1, "HubP1")):
        uc = make_stadium_prism(f"{prefix}_Cutter_RearUSBC_{tag}", 9.2, 3.4, 6.5, axis="Y")
        uc.location = (mm(sgn * 21.5), mm(ty1 - 1.4), mm(REAR_USBC_Z))
        apply_boolean_diff(term_shell, uc)

    # (d) Compact Central Rear Acoustic Micro-Slot Vent (4 crisp horizontal stadium slots)
    for si in range(4):
        sz = 7.45 + si * 1.15
        slot = make_stadium_prism(f"{prefix}_Cutter_RearSlot_{si}", 21.0, 0.68, 4.8, axis="Y")
        slot.location = (0.0, mm(ty1 - 1.1), mm(sz))
        apply_boolean_diff(term_shell, slot)

    es_term = term_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_term.split_angle = math.radians(34.0)
    es_term.use_edge_angle = True

    # Dark acoustic backing plate behind rear slots
    bm_ab = bmesh.new()
    bmesh.ops.create_cube(bm_ab, size=1.0)
    bmesh.ops.scale(bm_ab, vec=(mm(23.0), mm(1.0), mm(5.8)), verts=bm_ab.verts)
    bmesh.ops.translate(bm_ab, vec=(0.0, mm(ty1 - 2.2), mm(9.2)), verts=bm_ab.verts)
    create_mesh_obj(f"{prefix}_Term_RearAcousticBack", bm_ab, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=30.0)

    # 5. Twin Rear USB-C Receptacles (stainless shrouds + tongues + gold pins)
    build_usbc_port(f"{prefix}_Term_USBC_Host", Vector((-21.5, ty1, REAR_USBC_Z)), facing_sign=+1.0, mats=mats, parent=term_root)
    build_usbc_port(f"{prefix}_Term_USBC_HubP1", Vector((+21.5, ty1, REAR_USBC_Z)), facing_sign=+1.0, mats=mats, parent=term_root)

    # 6. Dual Precision Micro-Drilled Top-Firing Laptop Micro-Speaker Grilles (flanking rear deck)
    bm_holes = bmesh.new()
    for side in (-1, 1):
        x_start = 24.5 if side > 0 else -33.5
        cols = 6
        rows = 9
        dx = 1.50
        dy = 1.50
        y_start = 4.6
        for r in range(rows):
            for c in range(cols):
                hx = x_start + c * dx + (0.40 if (r % 2 == 1) else 0.0) * side
                if abs(hx) > 35.0:
                    continue
                hy = y_start + r * dy
                res = bmesh.ops.create_cone(
                    bm_holes,
                    cap_ends=True,
                    cap_tris=False,
                    segments=10,
                    radius1=mm(0.36),
                    radius2=mm(0.36),
                    depth=mm(0.14),
                )
                bmesh.ops.translate(bm_holes, vec=(mm(hx), mm(hy), mm(DECK_H - 0.03)), verts=res["verts"])
    create_mesh_obj(f"{prefix}_Term_TopSpeakerGrilles", bm_holes, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=35.0)

    # 7. Sculpted Black Anodized MacBook Clamshell Hinge Barrel (54.0 W x Ø6.0 mm)
    build_cylinder(f"{prefix}_Term_HingeBarrel", (0.0, HINGE_Y + 0.5, 13.7), HINGE_DIA / 2.0, HINGE_W, "X", mats["clutch"], term_root, segs=36)
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"{prefix}_Term_HingeCap_{tag}", (sgn * (HINGE_W / 2.0 + 0.14), HINGE_Y + 0.5, 13.7), HINGE_DIA / 2.0 - 0.30, 0.30, "X", mats["alu"], term_root, segs=28)

    # 8. Razor-Thin 6.0 mm Articulating CNC Aluminum Display Lid (78.0 x 49.0 x 6.0 mm!)
    # Local frame at (0, HINGE_Y, HINGE_Z):
    #   +X = right
    #   +Y_local = hinge (0.0) -> top edge (49.0 mm)
    #   +Z_local = glass front normal (0.0 = alu rim, -6.0 = outer alu lid back)
    #   Rotation around X:
    #     CLOSED (0°):  Rx(180°) -> +Y_local maps to -Y_world (reaches Y=-26.0!), -Z_local maps to +Z_world (Z=21.60 mm!)
    #     OPEN (110°):  Rx(70°)  -> reclined 20° back from vertical!
    lid_root = bpy.data.objects.new(f"{prefix}_Lid_Root", None)
    bpy.context.collection.objects.link(lid_root)
    lid_root.parent = term_root
    lid_root.location = Vector((0.0, mm(HINGE_Y), mm(HINGE_Z)))

    lx0, lx1 = -LID_W / 2.0, +LID_W / 2.0
    ly0, ly1 = 0.0, LID_H
    lid_rings = [
        (lx0 + 0.50, lx1 - 0.50, ly0 + 0.65, ly1 - 0.50, 2.2, 2.2, 4.6, 4.6, -LID_THICK),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, 2.5, 2.5, 5.0, 5.0, -LID_THICK + 0.55),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, 2.5, 2.5, 5.0, 5.0, -0.40),
        (lx0 + 0.35, lx1 - 0.35, ly0 + 0.35, ly1 - 0.35, 2.2, 2.2, 4.7, 4.7, 0.00),
    ]
    build_lofted_rounded_slab(f"{prefix}_Lid_AluShell", lid_rings, mats["alu"], parent=lid_root, seg=10, smooth_angle_deg=35.0)

    # Debossed glossy 'OwO' emblem flush on outer Space Black lid surface (Z_local = -6.015 mm)
    # Oriented so when FOLDED CLOSED (Rx(180°), viewed from front -Y), 'OwO' reads upright left-to-right!
    # Check transform under Rx(180°):
    #   (x, y, z) -> (x, -y, -z)
    #   So viewer looking from front (-Y) sees:
    #     left = -X, right = +X
    #     bottom of text (toward viewer/-Y) = larger y_local (+y)
    #     top of text (away from viewer/+Y) = smaller y_local (-y)
    #   Normal points -Z_local (which maps to +Z_world UP when closed!)
    bm_em = bmesh.new()
    ew, eh = 24.0, 12.0
    ey_c = 24.5
    v_bl = bm_em.verts.new((mm(-ew / 2), mm(ey_c + eh / 2), mm(-LID_THICK - 0.014)))
    v_br = bm_em.verts.new((mm(+ew / 2), mm(ey_c + eh / 2), mm(-LID_THICK - 0.014)))
    v_tr = bm_em.verts.new((mm(+ew / 2), mm(ey_c - eh / 2), mm(-LID_THICK - 0.014)))
    v_tl = bm_em.verts.new((mm(-ew / 2), mm(ey_c - eh / 2), mm(-LID_THICK - 0.014)))
    # Winding order so normal points -Z_local: (br - bl) x (tl - bl) = (+X) x (-Y) = -Z!
    f_em = bm_em.faces.new((v_bl, v_br, v_tr, v_tl))
    uv_layer = bm_em.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_em.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv_co
    create_mesh_obj(f"{prefix}_Lid_BackEmblem", bm_em, mats["lid_back"], parent=lid_root, smooth_angle_deg=None)

    # Hollow Matte-Black Elastomer Perimeter Display Gasket Ring (Z_local = -0.05..+0.76 mm)
    # Must be a HOLLOW perimeter ring around the cover glass so the OLED screen is 100% exposed!
    bm_gk = bmesh.new()
    gk_out = rounded_rect_2d(lx0 + 0.78, lx1 - 0.78, ly0 + 0.78, ly1 - 0.78, 1.9, 1.9, 4.3, 4.3, seg=10)
    gk_in = rounded_rect_2d(lx0 + 1.50, lx1 - 1.50, ly0 + 1.50, ly1 - 1.50, 1.45, 1.45, 3.65, 3.65, seg=10)
    n_gk = len(gk_out)
    z_gk0, z_gk1 = mm(-0.05), mm(+0.76)
    vo0 = [bm_gk.verts.new((mm(x), mm(y), z_gk0)) for x, y in gk_out]
    vo1 = [bm_gk.verts.new((mm(x), mm(y), z_gk1)) for x, y in gk_out]
    vi0 = [bm_gk.verts.new((mm(x), mm(y), z_gk0)) for x, y in gk_in]
    vi1 = [bm_gk.verts.new((mm(x), mm(y), z_gk1)) for x, y in gk_in]
    for i in range(n_gk):
        ni = (i + 1) % n_gk
        bm_gk.faces.new((vo0[i], vo0[ni], vo1[ni], vo1[i]))  # outer wall
        bm_gk.faces.new((vi0[ni], vi0[i], vi1[i], vi1[ni]))  # inner wall
        bm_gk.faces.new((vo1[i], vo1[ni], vi1[ni], vi1[i]))  # front gasket lip
        bm_gk.faces.new((vi0[i], vi0[ni], vo0[ni], vo0[i]))  # back face
    create_mesh_obj(f"{prefix}_Lid_Gasket", bm_gk, mats["silicone"], parent=lid_root, smooth_angle_deg=38.0)

    # Edge-to-edge glossy black display cover glass (75.0 x 46.0 mm, Z_local = 0.02..+0.25 mm -> 0.40 mm air gap over keys when closed!)
    glass_rings = [
        (lx0 + 1.52, lx1 - 1.52, ly0 + 1.52, ly1 - 1.52, 1.45, 1.45, 3.62, 3.62, 0.02),
        (lx0 + 1.52, lx1 - 1.52, ly0 + 1.52, ly1 - 1.52, 1.45, 1.45, 3.62, 3.62, 0.22),
        (lx0 + 1.70, lx1 - 1.70, ly0 + 1.70, ly1 - 1.70, 1.35, 1.35, 3.45, 3.45, 0.25),
    ]
    build_lofted_rounded_slab(f"{prefix}_Lid_CoverGlass", glass_rings, mats["black_glass"], parent=lid_root, seg=10)

    # Exact 64.6 x 40.4 mm (3.0" 16:10) Emissive Pure-Black OLED Active Area (flush proud of cover glass)
    bm_sc = bmesh.new()
    aw, ah = OLED_W, OLED_H
    v0 = bm_sc.verts.new((mm(-aw / 2), mm(OLED_H_CENTER - ah / 2), mm(0.285)))
    v1 = bm_sc.verts.new((mm(+aw / 2), mm(OLED_H_CENTER - ah / 2), mm(0.285)))
    v2 = bm_sc.verts.new((mm(+aw / 2), mm(OLED_H_CENTER + ah / 2), mm(0.285)))
    v3 = bm_sc.verts.new((mm(-aw / 2), mm(OLED_H_CENTER + ah / 2), mm(0.285)))
    f_sc = bm_sc.faces.new((v0, v1, v2, v3))
    uv_sc = bm_sc.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_sc.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_sc].uv = uv_co
    create_mesh_obj(f"{prefix}_OLED_Active", bm_sc, mats["oled"], parent=lid_root, smooth_angle_deg=None)

    return unit_root, pad_root, term_root, lid_root


def set_lid_angle(lid_root, open_deg: float):
    """Set lid hinge angle: 0° = folded flat shut (Rx 180°), 110° = open (Rx 70°)."""
    alpha_rad = math.radians(180.0 - open_deg)
    lid_root.rotation_euler = Euler((alpha_rad, 0.0, 0.0), "XYZ")


def set_hierarchy_visible(root_obj, visible: bool):
    root_obj.hide_render = not visible
    root_obj.hide_viewport = not visible
    for ch in root_obj.children_recursive:
        ch.hide_render = not visible
        ch.hide_viewport = not visible


# ---------------------------------------------------------------------------
# MediumRightHand Low-Profile Ergonomic Posing + Subsurf IK & Collision Check
# ---------------------------------------------------------------------------
def eval_mesh_world_verts(mesh_obj, use_subsurf=True):
    sub = mesh_obj.modifiers.get("Subdivision")
    prev_vp = sub.show_viewport if sub else False
    if sub:
        sub.show_viewport = use_subsurf
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = mesh_obj.evaluated_get(depsgraph)
    eval_mesh = eval_obj.to_mesh()
    mw = eval_obj.matrix_world
    pts = [mw @ v.co for v in eval_mesh.vertices]
    eval_obj.to_mesh_clear()
    if sub:
        sub.show_viewport = prev_vp
    return pts


def get_fingertip_pad_contact(arm, mesh_obj, finger, use_subsurf=True):
    all_pts = eval_mesh_world_verts(mesh_obj, use_subsurf=use_subsurf)
    tip_bone = f"{finger}-finger-tip"
    dist_bone = f"{finger}-finger-phalanx-distal"
    p_tip = arm.matrix_world @ arm.pose.bones[tip_bone].head
    p_dist = arm.matrix_world @ arm.pose.bones[dist_bone].head
    p_mid = p_tip * 0.72 + p_dist * 0.28
    pts = [p for p in all_pts if (p - p_mid).length < 0.0145]
    if len(pts) < 6:
        pts = [p for p in all_pts if (p - p_tip).length < 0.018]
    pts_sorted = sorted(pts, key=lambda p: p.z)
    n_pad = max(6, int(len(pts_sorted) * 0.08))
    pad_pts = pts_sorted[:n_pad]
    pad_center = sum(pad_pts, Vector((0, 0, 0))) / len(pad_pts)
    return Vector((pad_center.x, pad_center.y, pts_sorted[0].z))


def append_and_pose_hand_for_low_profile():
    """
    Append verified MediumRightHand asset and smoothly lower/pitch posture +
    refine Index/Middle/Ring IK on the Subsurf-evaluated mesh so fingertips
    kiss the low-profile keycap dishes at Z = 14.70 mm (< 0.3 mm gap) with
    zero desk collisions (min Z >= 0.0 mm) and zero shell clipping!
    """
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename="MediumRightHand",
    )
    hand_root = bpy.data.objects["MediumRightHand_Root"]
    arm = bpy.data.objects["MediumRightHand_Rig"]
    mesh_obj = bpy.data.objects["MediumRightHand_Mesh"]

    # Pitch hand slightly nose-down (-5.5° around X) so wrist stays comfortably
    # above the desk mat (min Z > 8 mm) while fingertips hover cleanly at Z ~ 14.85 mm!
    hand_root.rotation_euler = Euler((math.radians(-5.5), 0.0, 0.0), "XYZ")
    hand_root.location = Vector((0.0, mm(WELL_Y_CENTER), mm(-11.8)))
    bpy.context.view_layer.update()

    # Exact 3-DOF numerical IK on Index/Middle/Ring so lowest subdivided pad kisses Z = 14.88 mm
    # (0.18 mm above dish center 14.70 mm, zero keycap penetration, <0.25 mm error!)
    target_z = KEY_DISH_Z + 0.18
    targets = {
        "index": Vector((mm(-KEY_PITCH), mm(WELL_Y_CENTER), mm(target_z))),
        "middle": Vector((0.0, mm(WELL_Y_CENTER), mm(target_z))),
        "ring": Vector((mm(+KEY_PITCH), mm(WELL_Y_CENTER), mm(target_z))),
    }

    for finger, target in targets.items():
        pb_mcp = arm.pose.bones[f"{finger}-finger-phalanx-proximal"]
        pb_pip = arm.pose.bones[f"{finger}-finger-phalanx-intermediate"]
        pb_dip = arm.pose.bones[f"{finger}-finger-phalanx-distal"]

        mf = -math.degrees(pb_mcp.rotation_euler.x)
        sp = math.degrees(pb_mcp.rotation_euler.y)
        mr = math.degrees(pb_mcp.rotation_euler.z)
        pf = -math.degrees(pb_pip.rotation_euler.x)
        df = -math.degrees(pb_dip.rotation_euler.x)
        dip_ratio = (df / pf) if abs(pf) > 1.0 else 0.55
        params = [mf, pf, sp]

        def apply_p(p, use_sub=False):
            pb_mcp.rotation_euler = Euler(
                (math.radians(-p[0]), math.radians(p[2]), math.radians(mr)), "XYZ"
            )
            pb_pip.rotation_euler = Euler((math.radians(-p[1]), 0.0, 0.0), "XYZ")
            pb_dip.rotation_euler = Euler((math.radians(-p[1] * dip_ratio), 0.0, 0.0), "XYZ")
            return get_fingertip_pad_contact(arm, mesh_obj, finger, use_subsurf=use_sub)

        # Stage 1: fast coarse solve (subsurf off), Stage 2: exact subsurf polish
        for use_sub, iters in ((False, 14), (True, 14)):
            for _ in range(iters):
                cur = apply_p(params, use_sub=use_sub)
                err = target - cur
                if err.length < 0.00006:
                    break
                J = np.zeros((3, 3))
                eps = 0.35
                for j in range(3):
                    p2 = list(params)
                    p2[j] += eps
                    c2 = apply_p(p2, use_sub=use_sub)
                    d = (c2 - cur) / eps
                    J[:, j] = [d.x, d.y, d.z]
                A = J.T @ J + 1e-6 * np.eye(3)
                b = J.T @ np.array([err.x, err.y, err.z])
                dp = np.clip(np.linalg.solve(A, b), -5.0, 5.0)
                params[0] = max(-25.0, min(70.0, params[0] + float(dp[0])))
                params[1] = max(5.0, min(90.0, params[1] + float(dp[1])))
                params[2] = max(-24.0, min(24.0, params[2] + float(dp[2])))
            apply_p(params, use_sub=use_sub)

    # Exact Subsurf Verification & Collision Audit!
    all_pts = eval_mesh_world_verts(mesh_obj, use_subsurf=True)
    min_z_mm = min(p.z for p in all_pts) * 1000.0
    max_z_mm = max(p.z for p in all_pts) * 1000.0

    # Check if any hand vertex penetrates Pad/Terminal CNC shell (excluding keycap well interior)
    shell_hits = 0
    for p in all_pts:
        px, py, pz = p.x * 1000.0, p.y * 1000.0, p.z * 1000.0
        if -W_SHARED / 2.0 + 0.5 <= px <= W_SHARED / 2.0 - 0.5 and -PAD_D + 0.5 <= py <= TERM_D - 0.5:
            in_well = (-WELL_W / 2.0 <= px <= WELL_W / 2.0) and (WELL_Y_CENTER - WELL_D / 2.0 <= py <= WELL_Y_CENTER + WELL_D / 2.0)
            if not in_well and pz < DECK_H - 0.05:
                shell_hits += 1
            elif in_well and pz < KEY_DISH_Z - 0.25:
                shell_hits += 1

    print("=== HAND POSE VERIFICATION (Subsurf Level 2) ===")
    print(f"  Global hand Z range: min_Z = {min_z_mm:.2f} mm (desk=0.0), max_Z = {max_z_mm:.2f} mm")
    print(f"  Desk collisions (Z < 0): {sum(1 for p in all_pts if p.z < 0.0)}")
    print(f"  Shell/keycap penetrations: {shell_hits}")
    for finger, target in targets.items():
        c = get_fingertip_pad_contact(arm, mesh_obj, finger, use_subsurf=True)
        err_mm = (c - target).length * 1000.0
        gap_z = c.z * 1000.0 - KEY_DISH_Z
        print(
            f"  {finger.capitalize():6s}: pad=({c.x*1000:+.2f}, {c.y*1000:+.2f}, {c.z*1000:.2f}) mm | "
            f"err={err_mm:.2f} mm | z_gap={gap_z:+.2f} mm"
        )

    return hand_root


# ---------------------------------------------------------------------------
# Studio Desk, Softbox Lighting Rig & Camera Utility
# ---------------------------------------------------------------------------
def build_studio_environment(mats: dict):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=mm(1800.0))
    create_mesh_obj("Studio_Desk", bm, mats["desk"], parent=None, smooth_angle_deg=None)

    lights = {}

    def add_area_light(name, loc_mm, target_mm, size_x_mm, size_y_mm, energy, color, spread_deg=82.0):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = mm(size_x_mm)
        ldata.size_y = mm(size_y_mm)
        ldata.energy = energy
        ldata.color = color
        if hasattr(ldata, "spread"):
            ldata.spread = math.radians(spread_deg)
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = Vector((mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2])))
        direction = Vector((mm(target_mm[0]), mm(target_mm[1]), mm(target_mm[2]))) - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        lights[name] = lobj
        return lobj

    # 1. Front-Left Key Softbox (high grazing left -> zero specular glare on 110° OLED glass!)
    add_area_light("Key_FrontLeft", (-340, -110, 290), (0, 2, 24), 280, 180, 1.45, (0.97, 0.98, 1.00), spread_deg=72.0)

    # 2. Right Fill Softbox (angled from rear-right high -> clean bezel definition, zero glass reflection)
    add_area_light("Fill_Right", (340, 65, 250), (0, 2, 22), 300, 180, 0.82, (0.88, 0.94, 1.00), spread_deg=82.0)

    # 3. Crisp Overhead-Rear Strip Rim Light (traces 6.0 mm razor-thin Space Black lid bevel!)
    add_area_light("Rim_TopRear", (0, 210, 260), (0, 16, 40), 340, 48, 2.30, (0.96, 0.98, 1.00), spread_deg=55.0)

    # 4. Low Warm Brass-Accent Rim (catches satin C360 brass underside reveal!)
    add_area_light("Accent_BrassLow", (180, -210, 34), (0, -6, 3), 240, 40, 0.45, (1.00, 0.87, 0.68), spread_deg=65.0)

    # 5. Overhead Closed-Lid Catchlight (specifically illuminates debossed 'OwO' emblem & rear USB-C in 02-folded-closed!)
    add_area_light("Key_ClosedTop", (-120, 140, 240), (14, 6, 16), 300, 160, 0.0, (0.95, 0.98, 1.00), spread_deg=68.0)

    # 6. Warm Soft Hand Fill (natural skin subsurface warmth for 03-hand-scale!)
    add_area_light("Fill_Hand", (180, -260, 210), (0, -35, 25), 260, 180, 0.0, (1.00, 0.95, 0.90), spread_deg=78.0)

    return lights


def setup_camera(cam_obj, loc_mm, target_mm, lens_mm=68.0, fstop=16.0):
    cam_obj.location = Vector((mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2])))
    target = Vector((mm(target_mm[0]), mm(target_mm[1]), mm(target_mm[2])))
    direction = target - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens_mm
    cam_obj.data.sensor_width = 36.0
    cam_obj.data.clip_start = mm(2.0)
    cam_obj.data.clip_end = mm(5000.0)
    cam_obj.data.dof.use_dof = True
    cam_obj.data.dof.focus_distance = direction.length
    cam_obj.data.dof.aperture_fstop = fstop


# ---------------------------------------------------------------------------
# Main Render Pipeline (3 Locked Studio Views)
# ---------------------------------------------------------------------------
def main():
    reset_scene()

    oled_png = generate_oled_texture(os.path.join(TMP_DIR, "oled_ui_v07.png"))
    emblem_png = generate_lid_emblem_texture(os.path.join(TMP_DIR, "lid_emblem_v07.png"))
    mats = build_materials(oled_png, emblem_png)

    # Primary hero unit
    hero_root, hero_pad, hero_term, hero_lid = build_slimbook_unit("Hero", mats)
    # Companion unit used ONLY in 02-folded-closed.png (turned rear-3/4 to reveal BOTH twin rear USB-C ports!)
    rear_root, _, _, rear_lid = build_slimbook_unit("RearBuddy", mats)
    set_lid_angle(rear_lid, 0.0)
    rear_root.location = Vector((mm(70.0), mm(40.0), 0.0))
    rear_root.rotation_euler = Euler((0.0, 0.0, math.radians(156.0)), "XYZ")
    set_hierarchy_visible(rear_root, False)

    lights = build_studio_environment(mats)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    blend_path = os.path.join(TMP_DIR, "mbp_v07_low_profile_choc_slimbook.blend")

    # Helper to tune diffuser glow (active vs subtle standby glow when folded shut)
    diff_bsdf = mats["diffuser"].node_tree.nodes["Principled BSDF"]
    key_bsdf = mats["key_glow"].node_tree.nodes["Principled BSDF"]

    # ------------------------------------------------------------------
    # VIEW 1: 01-open-docked.png — Hero 3/4 Open @ 110°
    # ------------------------------------------------------------------
    set_lid_angle(hero_lid, LID_OPEN_DEG)
    set_hierarchy_visible(rear_root, False)
    diff_bsdf.inputs["Emission Strength"].default_value = 2.0
    key_bsdf.inputs["Emission Strength"].default_value = 6.2

    lights["Key_FrontLeft"].data.energy = 1.45
    lights["Fill_Right"].data.energy = 0.80
    lights["Rim_TopRear"].data.energy = 2.40
    lights["Accent_BrassLow"].data.energy = 0.62
    lights["Key_ClosedTop"].data.energy = 0.0
    lights["Fill_Hand"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(-168.0, -242.0, 114.0),
        target_mm=(0.0, 6.0, 27.5),
        lens_mm=70.0,
        fstop=18.0,
    )
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    scene.render.filepath = os.path.join(OUT_DIR, "01-open-docked.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 2: 02-folded-closed.png — FOLDED SHUT (~21.6 mm total height!)
    # Foreground unit (front-left 3/4): thumb scoop, debossed 'OwO' lid emblem,
    # 21.6 mm ultra-thin profile, satin-brass base reveal, standby RGB glow.
    # Companion unit (rear-right 3/4): BOTH twin rear USB-C ports, hinge barrel, vent slots.
    # ------------------------------------------------------------------
    set_lid_angle(hero_lid, 0.0)
    set_hierarchy_visible(rear_root, True)
    diff_bsdf.inputs["Emission Strength"].default_value = 1.55
    key_bsdf.inputs["Emission Strength"].default_value = 0.0

    hero_root.location = Vector((mm(-32.0), mm(-14.0), 0.0))
    hero_root.rotation_euler = Euler((0.0, 0.0, math.radians(12.0)), "XYZ")

    lights["Key_FrontLeft"].data.energy = 1.35
    lights["Fill_Right"].data.energy = 0.78
    lights["Rim_TopRear"].data.energy = 2.15
    lights["Accent_BrassLow"].data.energy = 0.60
    lights["Key_ClosedTop"].data.energy = 1.25
    lights["Fill_Hand"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(-185.0, -278.0, 122.0),
        target_mm=(16.0, 10.0, 11.0),
        lens_mm=70.0,
        fstop=18.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "02-folded-closed.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 3: 03-hand-scale.png — Elevated 3/4 Ergonomic Hand Scale View
    # ------------------------------------------------------------------
    hero_root.location = Vector((0.0, 0.0, 0.0))
    hero_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    set_lid_angle(hero_lid, LID_OPEN_DEG)
    set_hierarchy_visible(rear_root, False)
    diff_bsdf.inputs["Emission Strength"].default_value = 2.0
    key_bsdf.inputs["Emission Strength"].default_value = 6.2

    hand_root = append_and_pose_hand_for_low_profile()

    lights["Key_FrontLeft"].data.energy = 1.05
    lights["Fill_Right"].data.energy = 0.58
    lights["Rim_TopRear"].data.energy = 2.00
    lights["Accent_BrassLow"].data.energy = 0.36
    lights["Key_ClosedTop"].data.energy = 0.0
    lights["Fill_Hand"].data.energy = 0.22

    setup_camera(
        cam_obj,
        loc_mm=(-255.0, -245.0, 238.0),
        target_mm=(-8.0, -16.0, 24.0),
        lens_mm=56.0,
        fstop=16.0,
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP_DIR, "mbp_v07_with_hand.blend"))
    scene.render.filepath = os.path.join(OUT_DIR, "03-hand-scale.png")
    bpy.ops.render.render(write_still=True)

    print("ALL 3 RENDERS COMPLETE:", OUT_DIR)


if __name__ == "__main__":
    main()
