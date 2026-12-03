"""
OwO Terminal + OwO Pad — Mini 3-Key MacBook Pro Variation v01:
"Razor-Bezel 2.41\" True-Width Clamshell" (mbp-variants/v01-ultraslim-bezel-241)

Blender 5.2.1 LTS Cycles (Apple Silicon METAL) procedural CAD-grade mockup generator.

Key engineering highlights:
  - Verified 2.41" 600x450 (4:3) RM690B0 AMOLED (exact 48.96 x 36.72 mm active area)
  - Ultra-compact 60.0 x 45.5 x 6.5 mm CNC Space Black razor-bezel aluminum lid
      * 66.3% active-to-outer-lid area (73.5% inside aluminum rim / 75.9% inside gasket)
      * 3.60 mm top bezel, 5.18 mm chin, 5.52 mm L/R total border (incl. 1.2 mm CNC alu rim)
  - 75.0 mm wide x 88.0 mm deep combined base (OwO Pad 40.0 mm + OwO Terminal 48.0 mm)
      * Deep recessed flush MX key well (58.0 x 20.4 mm, floor Z = 13.5 mm, XDA tops Z = 22.30 mm)
      * Lid folds 100% FLAT SHUT (0 deg) over the 3 keys -> 29.0 mm monolithic closed height
      * Flush 60.0 x 40.0 mm rear acoustic crown (Z = 29.0 mm) -> 22.7 mm internal Z clearance

Outputs (1280x720 PNG, 64 samples + denoising, AgX - Medium High Contrast):
  1. docs/mockups/mbp-variants/v01-ultraslim-bezel-241/01-open-docked.png
  2. docs/mockups/mbp-variants/v01-ultraslim-bezel-241/02-folded-closed.png
  3. docs/mockups/mbp-variants/v01-ultraslim-bezel-241/03-hand-scale.png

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
# Paths (Exclusive Output & Scratch Paths)
# ---------------------------------------------------------------------------
REPO_ROOT = str(Path(__file__).resolve().parents[4])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
_OWO_ASSET_DIR = os.environ.get("OWO_ASSET_DIR", "").strip() or os.path.join(_OWO_TMP_ROOT, "assets")
OUT_DIR = os.path.join(REPO_ROOT, "docs/mockups/mbp-variants/v01-ultraslim-bezel-241")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-mbp-v01")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Shared Millimeter Dimensions — Variation v01 (True Folding Clamshell)
# ---------------------------------------------------------------------------
W_SHARED = 75.0           # Shared unibody width (Pad + Terminal lower chassis)

# OwO Pad (front detachable keyboard deck: Y in [-40.0, 0.0])
PAD_D = 40.0
PAD_H = 22.50             # Deck top plane; flush with closed lid elastomer gasket
PAD_R_FRONT = 5.5
PAD_R_REAR = 1.0

# OwO Terminal rear unibody base (Y in [0.0, +48.0])
TERM_D = 48.0
TERM_H_BASE = 22.50       # Continuous lower unibody chassis height (matches Pad at Y = 0)
TERM_H_CROWN = 29.00      # Flush rear acoustic spine height (matches 22.5 + 6.5 closed lid!)
TERM_R_FRONT = 1.0
TERM_R_REAR = 5.5

# Shared vertical stack (100% coplanar across magnetic dock seam at Y = 0)
Z_FEET_TOP = 0.80         # 0.8 mm desk shadow gap via circular MacBook silicone feet
Z_BRASS_TOP = 3.80        # 3.0 mm visible satin C360 brass Weighted Base plinth
Z_DIFF_TOP = 5.80         # 2.0 mm smoky translucent PC RGB Diffuser Rim

# Deep recessed flush MX keyboard well & XDA keycaps on OwO Pad
WELL_W = 58.0             # Clears 3x 18.1 mm XDA caps (56.2 mm) + cleanly under 60.0 mm lid
WELL_D = 20.4             # Y in [-30.8, -10.4] -> 9.2 mm front lip, 10.4 mm rear USB-C/pogo bay
WELL_FLOOR_Z = 13.50      # 9.0 mm deep recessed well (switch plate top)
WELL_Y_CENTER = -20.60
KEY_PITCH = 19.05
KEY_Z_BASE = 14.10        # Keycap skirt 0.6 mm above floor -> glowing cyan/white halo peeks out!
KEY_H = 8.20              # Keycap outer rim at Z = 22.30 mm (0.20 mm flush BELOW 22.50 mm deck!)
KEY_DISH_Z = 21.85        # Spherical center dish Z (0.65 mm clearance below closed lid glass)

# Magnetic Pogo Dock & Pad Rear I/O (at Y = 0.0 seam)
POGO_Z = 12.60
POGO_PITCH = 2.54
MAG_X = 15.5
MAG_DIA = 6.0
PAD_USBC_X = -26.5

# Ultra-Compact Razor-Bezel Folding Lid (60.0 W x 45.5 H x 6.5 mm THICK)
LID_W = 60.00
LID_H = 45.50
LID_THICK = 6.50
LID_OPEN_DEG = 110.0      # 110 deg open -> 20 deg reclined back from vertical

# Center-spine hinge kinematics (verified zero collision 0 deg -> 115 deg!):
# Local lid coords relative to pivot (0, 0, 0):
#   x_l in [-30.0, +30.0]
#   y_l in [-2.0, +43.5]  (total 45.5 mm; bottom edge at -2.0, top/front edge at +43.5)
#   z_l in [-3.25, +3.25] (total 6.50 mm; back alu at -3.25, front gasket plane at +3.25)
# Pivot in world coordinates: (0.0, +3.50, 25.75) mm
#   At 0 deg CLOSED (Rx = 180 deg):
#     front edge (y_l=+43.5) -> Y = 3.50 - 43.50 = -40.00 mm (100% flush w/ Pad front!)
#     rear edge  (y_l=-2.0)  -> Y = 3.50 + 2.00  = +5.50 mm
#     gasket     (z_l=+3.25) -> Z = 25.75 - 3.25 = 22.50 mm (100% flush on Pad deck!)
#     lid back   (z_l=-3.25) -> Z = 25.75 + 3.25 = 29.00 mm (100% flush w/ rear crown!)
#   At 110 deg OPEN (Rx = 70 deg):
#     rear-bottom corner (-2.0, -3.25) -> Y = +5.87 mm, Z = +22.76 mm (clears deck & rear crown!)
#     top edge (+43.5, 0)              -> Y = +18.38 mm, Z = +66.63 mm
PIVOT_Y = 3.50
PIVOT_Z = 25.75
LID_Y_MIN_LOCAL = -2.00
LID_Y_MAX_LOCAL = LID_H + LID_Y_MIN_LOCAL  # +43.50 mm
LID_Z_BACK = -LID_THICK * 0.5              # -3.25 mm
LID_Z_FRONT = +LID_THICK * 0.5             # +3.25 mm

# Rear Acoustic Crown on OwO Terminal (60.0 W x 40.0 D, Y in [+8.0, +48.0], Z in [22.5, 29.0])
CROWN_W = 60.00
CROWN_Y0 = 8.00           # Leaves clean 2.50 mm closed hinge clutch shadow gap (+5.50 -> +8.00)
CROWN_Y1 = TERM_D         # +48.00 mm

# Exact verified 2.41" 4:3 RM690B0 AMOLED Active Area (48.96 x 36.72 mm)
AMOLED_W = 48.96
AMOLED_H = 36.72
# Top bezel = 3.60 mm (from y_l_max = +43.50), bottom chin = 5.18 mm (from y_l_min = -2.00)
AMOLED_Y_TOP_LOCAL = LID_Y_MAX_LOCAL - 3.60                 # +39.90 mm
AMOLED_Y_BOT_LOCAL = AMOLED_Y_TOP_LOCAL - AMOLED_H          # +3.18 mm (5.18 mm above -2.00)
AMOLED_Y_CENTER_LOCAL = 0.5 * (AMOLED_Y_TOP_LOCAL + AMOLED_Y_BOT_LOCAL)  # +21.54 mm


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & High-Contrast 1200x900 AMOLED UI Texture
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
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10001", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "v": ["00000", "00000", "10001", "10001", "10001", "01010", "00100"],
    "w": ["00000", "00000", "10001", "10001", "10101", "10101", "01010"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    '"': ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    "•": ["00000", "00000", "01110", "01110", "01110", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def generate_amoled_texture(path: str) -> str:
    """Generate crisp 1200x900 (2x Retina of 600x450) OwO v01 AMOLED UI."""
    W, H = 1200, 900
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
        n = 150
        for i in range(n + 1):
            t = math.radians(a0_deg + (a1_deg - a0_deg) * (i / n))
            px = cx + rx * math.cos(t)
            py = cy + ry * math.sin(t)
            if glow_color is not None and i % 4 == 0:
                add_glow(px, py, thickness * 2.5, thickness * 2.5, glow_color, 0.028)
            add_circle(px, py, thickness, color, feather=1.8)

    def text_width(text, scale, spacing=1.3):
        return (len(text) * (5 + spacing) - spacing) * scale

    def draw_text(text, x0, y0, scale, color, spacing=1.3):
        cursor_x = x0
        for ch in text:
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            for row_i, row in enumerate(glyph):
                for col_i, bit in enumerate(row):
                    if bit == "1":
                        px0 = int(cursor_x + col_i * scale)
                        py0 = int(y0 + row_i * scale)
                        px1 = int(px0 + scale)
                        py1 = int(py0 + scale)
                        img[max(0, py0):min(H, py1), max(0, px0):min(W, px1)] = color
            cursor_x += (5 + spacing) * scale

    # 1. Pure #000000 OLED canvas with subtle cyan central aura
    add_glow(600, 415, 420, 235, (0.04, 0.24, 0.34), 0.36)

    # 2. Subtle hairline outer OLED edge frame (shows true 48.96 x 36.72 active boundary!)
    add_rounded_rect(
        4, 4, W - 5, H - 5, 16.0,
        color=(0.0, 0.0, 0.0),
        border_w=1.8,
        border_color=(0.07, 0.14, 0.20),
    )

    # 3. Top macOS-inspired minimal menu bar (y = 0..88)
    img[0:88, :] = (0.026, 0.036, 0.052)
    img[87:90, :] = (0.10, 0.17, 0.24)

    # macOS traffic light dots
    add_circle(58, 44, 13.5, (0.96, 0.34, 0.30), feather=1.5)
    add_circle(102, 44, 13.5, (0.96, 0.73, 0.20), feather=1.5)
    add_circle(146, 44, 13.5, (0.20, 0.80, 0.35), feather=1.5)

    # Top-right live status dot + "OwO OS"
    add_circle(926, 44, 8.0, (0.25, 0.98, 0.66), feather=1.5)
    add_glow(926, 44, 24, 24, (0.15, 0.88, 0.56), 0.45)
    draw_text("OwO OS", 958, 25, 5.4, (0.80, 0.95, 1.00), spacing=1.2)

    # 4. Expressive Glowing OwO Face: ( ^ ◡ ^ ) — scaled bold for razor-bezel presence!
    face_cy = 408
    cyan_bright = (0.74, 0.97, 1.00)
    white_core = (0.96, 0.99, 1.00)
    cyan_glow = (0.18, 0.82, 1.00)

    # Outer parentheses "(" and ")"
    draw_arc(245, face_cy, 70, 148, 122, 238, 16.0, cyan_bright, cyan_glow)
    draw_arc(955, face_cy, 70, 148, -58, 58, 16.0, cyan_bright, cyan_glow)

    # Happy curved eyes "^" and "^"
    draw_arc(415, face_cy + 16, 66, 64, 200, 340, 17.5, white_core, cyan_glow)
    draw_arc(785, face_cy + 16, 66, 64, 200, 340, 17.5, white_core, cyan_glow)

    # Cute glowing smile "◡"
    draw_arc(600, face_cy + 22, 70, 60, 22, 158, 16.5, cyan_bright, cyan_glow)

    # Soft cyan cheek blushes
    add_glow(325, face_cy + 90, 46, 26, (0.34, 0.76, 1.00), 0.52)
    add_glow(875, face_cy + 90, 46, 26, (0.34, 0.76, 1.00), 0.52)
    add_circle(325, face_cy + 90, 12.0, (0.48, 0.88, 1.00), feather=2.5, alpha=0.88)
    add_circle(875, face_cy + 90, 12.0, (0.48, 0.88, 1.00), feather=2.5, alpha=0.88)

    # 5. Crisp Bottom Status Pill: OwO v01 • 2.41" RAZOR
    add_rounded_rect(
        48, 692, 1152, 836, 24.0,
        color=(0.026, 0.048, 0.074),
        border_w=2.8,
        border_color=(0.18, 0.46, 0.62),
    )

    label = 'OwO v01 • 2.41" RAZOR'
    scale = 7.4
    spacing = 1.4
    tw = text_width(label, scale, spacing)
    x_start = (W - tw) * 0.5
    y_start = 764 - (7 * scale) * 0.5

    # Draw segments with subtle cyan accent on the bullet & "RAZOR"
    p1 = "OwO v01 "
    p2 = "•"
    p3 = ' 2.41" '
    p4 = "RAZOR"
    cx = x_start
    draw_text(p1, cx, y_start, scale, (0.93, 0.98, 1.00), spacing=spacing)
    cx += len(p1) * (5 + spacing) * scale
    draw_text(p2, cx, y_start, scale, (0.30, 0.92, 1.00), spacing=spacing)
    cx += len(p2) * (5 + spacing) * scale
    draw_text(p3, cx, y_start, scale, (0.93, 0.98, 1.00), spacing=spacing)
    cx += len(p3) * (5 + spacing) * scale
    draw_text(p4, cx, y_start, scale, (0.46, 0.94, 1.00), spacing=spacing)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def generate_lid_emblem_texture(path: str) -> str:
    """Subtle high-res 'OwO' dark gloss-on-matte debossed emblem for the outer Space Black lid."""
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

    mask = np.maximum(mask, ring(320, 256, 76, 52))
    mask = np.maximum(mask, ring(704, 256, 76, 52))
    w_segs = [
        (434, 224, 466, 314),
        (466, 314, 512, 246),
        (512, 246, 558, 314),
        (558, 314, 590, 224),
    ]
    for x0, y0, x1, y1 in w_segs:
        mask = np.maximum(mask, segment(x0, y0, x1, y1, 12.5))

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    v = np.clip(mask * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 0] = v
    rgba[:, :, 1] = v
    rgba[:, :, 2] = v
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


# ---------------------------------------------------------------------------
# Scene Reset & Cycles METAL Configuration (Blender 5.2 LTS)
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

    # Moody dark studio world with subtle vertical horizon gradient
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
    ramp.color_ramp.elements[0].color = (0.024, 0.029, 0.039, 1.0)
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
def build_materials(amoled_png: str, emblem_png: str) -> dict:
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
    bsdf.inputs["Specular IOR Level"].default_value = 0.52
    bsdf.inputs["Coat Weight"].default_value = 0.06
    bsdf.inputs["Coat Roughness"].default_value = 0.24
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1800.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.6
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.032
    bump.inputs["Distance"].default_value = 0.00005
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu"] = m

    # 2. Outer Lid Back w/ Subtle Glossy Dark 'OwO' Debossed Emblem (visible when closed!)
    m, nt, bsdf, _ = new_mat("SpaceBlack_LidBack")
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.58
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
    mix_col.inputs[7].default_value = (0.048, 0.054, 0.066, 1.0)
    nt.links.new(tex_img.outputs["Color"], mix_col.inputs[0])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.28
    mr.inputs["To Max"].default_value = 0.04
    nt.links.new(tex_img.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    mc = nt.nodes.new("ShaderNodeMapRange")
    mc.inputs["To Min"].default_value = 0.06
    mc.inputs["To Max"].default_value = 0.80
    nt.links.new(tex_img.outputs["Color"], mc.inputs["Value"])
    nt.links.new(mc.outputs["Result"], bsdf.inputs["Coat Weight"])

    bump_e = nt.nodes.new("ShaderNodeBump")
    bump_e.invert = True
    bump_e.inputs["Strength"].default_value = 0.14
    bump_e.inputs["Distance"].default_value = 0.00014
    nt.links.new(tex_img.outputs["Color"], bump_e.inputs["Height"])
    nt.links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])
    mats["lid_back"] = m

    # 3. Jet-Black Recessed Key Well / Hinge Barrel (ultra-matte MacBook clutch)
    m, nt, bsdf, _ = new_mat("JetBlack_Clutch")
    bsdf.inputs["Base Color"].default_value = (0.011, 0.012, 0.016, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Specular IOR Level"].default_value = 0.45
    mats["clutch"] = m

    # 4. Satin C360 Brass Weighted Base Plinth
    m, nt, bsdf, _ = new_mat("SatinBrass_Base")
    bsdf.inputs["Base Color"].default_value = (0.56, 0.41, 0.18, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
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

    # 5. Smoky Translucent Polycarbonate RGB Diffuser Rim
    m, nt, bsdf, _ = new_mat("SmokyPC_Diffuser")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.09, 0.12, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["IOR"].default_value = 1.58
    bsdf.inputs["Transmission Weight"].default_value = 0.42
    bsdf.inputs["Emission Color"].default_value = (0.24, 0.85, 1.00, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.85
    mats["diffuser"] = m
    mats["diffuser_bsdf"] = bsdf

    # 6. Matte-Black PBT Keycaps (XDA profile — deep stealth non-metallic PBT grain)
    m, nt, bsdf, _ = new_mat("MatteBlack_PBT")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.009, 0.012, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.56
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2800.0
    ns.inputs["Detail"].default_value = 8.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.070
    bm.inputs["Distance"].default_value = 0.00006
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["pbt"] = m

    # 7. Per-Key Backlit Glow Ring (crisp icy white-cyan MacBook key backlight)
    m, nt, bsdf, _ = new_mat("Key_Backlight")
    bsdf.inputs["Base Color"].default_value = (0.75, 0.94, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = (0.50, 0.92, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 6.2
    mats["key_glow"] = m
    mats["key_glow_bsdf"] = bsdf

    # 8. Matte-Black Silicone Feet & Display Gasket
    m, nt, bsdf, _ = new_mat("Silicone_Black")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.009, 0.011, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Specular IOR Level"].default_value = 0.16
    mats["silicone"] = m

    # 9. Anti-Reflective Obsidian Black Cover Glass (multi-layer AR nano-coating, zero glare!)
    m, nt, bsdf, _ = new_mat("Display_BlackGlass")
    bsdf.inputs["Base Color"].default_value = (0.001, 0.0015, 0.002, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["IOR"].default_value = 1.45
    bsdf.inputs["Specular IOR Level"].default_value = 0.07
    bsdf.inputs["Coat Weight"].default_value = 0.08
    bsdf.inputs["Coat Roughness"].default_value = 0.06
    mats["black_glass"] = m

    # 10. Emissive 600x450 AMOLED Display Surface (pure black AR-coated OLED + crisp bright UI)
    m, nt, bsdf, _ = new_mat("AMOLED_Screen")
    bsdf.inputs["Base Color"].default_value = (0.0004, 0.0004, 0.0008, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Specular IOR Level"].default_value = 0.06
    bsdf.inputs["Coat Weight"].default_value = 0.06
    bsdf.inputs["Coat Roughness"].default_value = 0.06
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(amoled_png)
    tex.image = img
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.5
    mats["amoled"] = m
    mats["amoled_bsdf"] = bsdf

    # 11. Gold-Plated Mill-Max Pogo Pins & Target Pads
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
    bsdf.inputs["Base Color"].default_value = (0.58, 0.60, 0.63, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.24
    mats["steel"] = m

    # 14. Acoustic Grille Interior Dark Mesh / Micro-Drilled Hole Interior
    m, nt, bsdf, _ = new_mat("Acoustic_Dark")
    bsdf.inputs["Base Color"].default_value = (0.004, 0.005, 0.007, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.08
    mats["acoustic_dark"] = m

    # 15. Matte Dark Graphite Desk Plane (#121418)
    m, nt, bsdf, _ = new_mat("Desk_Graphite")
    bsdf.inputs["Base Color"].default_value = (0.006, 0.007, 0.009, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 320.0
    ns.inputs["Detail"].default_value = 6.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.018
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
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    r_fl: float,
    r_fr: float,
    r_rr: float,
    r_rl: float,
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
        r0 = rings[ri]
        r1 = rings[ri + 1]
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
    v0 = []
    v1 = []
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


def build_usbc_port(name: str, center_mm: Vector, facing_sign: float, mats: dict, parent):
    cx, cy, cz = center_mm.x, center_mm.y, center_mm.z
    bm = bmesh.new()
    w, h, d = 8.4, 2.75, 4.5
    r = h * 0.48
    outer_pts = rounded_rect_2d(-w / 2, w / 2, -h / 2, h / 2, r, r, r, r, seg=6)
    wi, hi = w - 0.55, h - 0.55
    ri = hi * 0.48
    inner_pts = rounded_rect_2d(-wi / 2, wi / 2, -hi / 2, hi / 2, ri, ri, ri, ri, seg=6)

    y_front = cy - facing_sign * 0.35
    y_back = cy - facing_sign * (0.35 + d)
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
    bmesh.ops.scale(bm_t, vec=(mm(6.4), mm(3.6), mm(0.65)), verts=bm_t.verts)
    bmesh.ops.translate(bm_t, vec=(mm(cx), mm(cy - facing_sign * 2.4), mm(cz)), verts=bm_t.verts)
    create_mesh_obj(f"{name}_Tongue", bm_t, mats["clutch"], parent=parent, smooth_angle_deg=30.0)

    bm_g = bmesh.new()
    bmesh.ops.create_cube(bm_g, size=1.0)
    bmesh.ops.scale(bm_g, vec=(mm(5.4), mm(1.2), mm(0.72)), verts=bm_g.verts)
    bmesh.ops.translate(bm_g, vec=(mm(cx), mm(cy - facing_sign * 1.3), mm(cz)), verts=bm_g.verts)
    create_mesh_obj(f"{name}_Pins", bm_g, mats["gold"], parent=parent, smooth_angle_deg=30.0)


def build_macbook_feet(prefix: str, positions_xy: list, mats: dict, parent):
    for idx, (fx, fy) in enumerate(positions_xy):
        build_cylinder(f"{prefix}_Foot_{idx}", (fx, fy, 0.42), 3.8, 0.84, "Z", mats["silicone"], parent, segs=28)
        build_cylinder(f"{prefix}_FootRing_{idx}", (fx, fy, 0.78), 4.15, 0.40, "Z", mats["clutch"], parent, segs=28)


def build_xda_keycap(name: str, cx_mm: float, cy_mm: float, z_base_mm: float, mats: dict, parent, homing: bool = False):
    """
    Flush-recessed XDA PBT keycap (18.1 x 18.1 mm base, 8.2 mm tall -> rim Z = 22.30 mm,
    spherical dish center Z = 21.85 mm, 0.20 mm flush below the 22.50 mm deck top!).
    """
    bm = bmesh.new()
    stations = [
        (9.05, 1.4, 0.00),
        (9.00, 1.45, 0.42),
        (8.48, 1.65, 3.00),
        (7.72, 1.95, 6.00),
        (7.22, 2.20, 7.65),
        (6.88, 2.30, 8.12),
        (6.38, 2.15, 8.20),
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

    dish_rings = [
        (4.3, 1.5, 7.98),
        (2.0, 0.7, 7.82),
    ]
    prev_ring = rings[-1]
    for hs, cr, dz in dish_rings:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rv = [bm.verts.new((mm(cx_mm + x), mm(cy_mm + y), mm(z_base_mm + dz))) for x, y in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], rv[ni], rv[i]))
        prev_ring = rv

    # Center dish vertex at z_base + 7.75 = 14.10 + 7.75 = 21.85 mm
    v_center = bm.verts.new((mm(cx_mm), mm(cy_mm), mm(z_base_mm + 7.75)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], v_center))

    create_mesh_obj(name, bm, mats["pbt"], parent=parent, smooth_angle_deg=48.0)

    if homing:
        bm_h = bmesh.new()
        bmesh.ops.create_cube(bm_h, size=1.0)
        bmesh.ops.scale(bm_h, vec=(mm(4.2), mm(0.55), mm(0.28)), verts=bm_h.verts)
        bmesh.ops.translate(bm_h, vec=(mm(cx_mm), mm(cy_mm - 3.6), mm(z_base_mm + 7.92)), verts=bm_h.verts)
        create_mesh_obj(f"{name}_Homing", bm_h, mats["pbt"], parent=parent, smooth_angle_deg=30.0)


# ---------------------------------------------------------------------------
# Assembly 1: OwO Pad (Front Detachable Flush-Well 3-Key Deck, 75 x 40 x 22.5)
# ---------------------------------------------------------------------------
def build_owo_pad(mats: dict):
    pad_root = bpy.data.objects.new("OwO_Pad_Root", None)
    bpy.context.collection.objects.link(pad_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = -PAD_D, 0.0

    # 1. Circular MacBook silicone feet (Z = 0.0 -> 0.8 mm)
    build_macbook_feet(
        "Pad",
        [(-27.5, -31.5), (27.5, -31.5), (-27.5, -8.5), (27.5, -8.5)],
        mats,
        pad_root,
    )

    # 2. Satin-Brass Weighted Base (Z = 0.8 -> 3.8 mm)
    brass_rings = [
        (x0 + 2.6, x1 - 2.6, y0 + 2.6, y1 - 1.0, 3.8, 3.8, 0.8, 0.8, Z_FEET_TOP),
        (x0 + 1.6, x1 - 1.6, y0 + 1.6, y1 - 0.6, 4.4, 4.4, 0.9, 0.9, 1.35),
        (x0 + 0.8, x1 - 0.8, y0 + 0.8, y1 - 0.3, 5.0, 5.0, 0.95, 0.95, 2.30),
        (x0 + 0.50, x1 - 0.50, y0 + 0.50, y1 - 0.18, 5.20, 5.20, 1.0, 1.0, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("Pad_WeightedBase", brass_rings, mats["brass"], parent=pad_root, seg=10)

    # 3. Smoky Translucent PC RGB Diffuser Rim (Z = 3.8 -> 5.8 mm)
    diff_rings = [
        (x0 + 0.48, x1 - 0.48, y0 + 0.48, y1 - 0.22, 5.20, 5.20, 1.0, 1.0, Z_BRASS_TOP - 0.02),
        (x0 + 0.40, x1 - 0.40, y0 + 0.40, y1 - 0.18, 5.25, 5.25, 1.0, 1.0, Z_BRASS_TOP + 0.30),
        (x0 + 0.40, x1 - 0.40, y0 + 0.40, y1 - 0.18, 5.25, 5.25, 1.0, 1.0, Z_DIFF_TOP - 0.30),
        (x0 + 0.48, x1 - 0.48, y0 + 0.48, y1 - 0.22, 5.20, 5.20, 1.0, 1.0, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("Pad_DiffuserRim", diff_rings, mats["diffuser"], parent=pad_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Top Shell (Z = 5.8 -> 22.5 mm)
    shell_rings = [
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.14, 5.20, 5.20, 1.0, 1.0, Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.05, PAD_R_FRONT, PAD_R_FRONT, PAD_R_REAR, PAD_R_REAR, Z_DIFF_TOP + 0.55),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.05, PAD_R_FRONT, PAD_R_FRONT, PAD_R_REAR, PAD_R_REAR, PAD_H - 0.60),
        (x0 + 0.50, x1 - 0.50, y0 + 0.50, y1 - 0.35, 5.05, 5.05, 0.85, 0.85, PAD_H),
    ]
    pad_shell = build_lofted_rounded_slab("Pad_AluShell", shell_rings, mats["alu"], parent=pad_root, seg=10, smooth_angle_deg=None)

    # Boolean cutouts on Pad CNC shell:
    # (a) Deep recessed flush MX key well (58.0 x 20.4 x 9.0 mm deep, chamfered top lip)
    well_cut = build_lofted_rounded_slab(
        "Cutter_Well",
        [
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 2.0, 2.0, 2.0, 2.0, WELL_FLOOR_Z),
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 2.0, 2.0, 2.0, 2.0, PAD_H - 0.55),
            (-WELL_W / 2 - 0.50, WELL_W / 2 + 0.50, WELL_Y_CENTER - WELL_D / 2 - 0.60, WELL_Y_CENTER + WELL_D / 2 + 0.50, 2.4, 2.4, 2.4, 2.4, PAD_H + 0.30),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(pad_shell, well_cut)

    # (b) Iconic MacBook Pro front center thumb-scoop notch (Y = -40.0, Z = 20.6..22.8 mm)
    scoop = make_stadium_prism("Cutter_ThumbScoop", 18.0, 3.6, 5.6, axis="Y")
    scoop.location = (0.0, mm(y0 + 0.7), mm(PAD_H - 0.15))
    apply_boolean_diff(pad_shell, scoop)

    # (c) Rear standalone USB-C cutout at X = -26.5 mm, Y = 0.0, Z = 12.6 mm
    usbc_cut = make_stadium_prism("Cutter_PadUSBC", 9.2, 3.4, 7.0, axis="Y")
    usbc_cut.location = (mm(PAD_USBC_X), mm(y1 - 1.5), mm(POGO_Z))
    apply_boolean_diff(pad_shell, usbc_cut)

    # (d) Rear pogo insulator pocket
    pogo_cut = make_stadium_prism("Cutter_PadPogo", 13.4, 4.8, 3.5, axis="Y")
    pogo_cut.location = (0.0, mm(y1 - 0.8), mm(POGO_Z))
    apply_boolean_diff(pad_shell, pogo_cut)

    # (e) Flanking N52 magnet counterbores at X = ±15.5 mm
    for sgn, tag in ((-1, "L"), (1, "R")):
        mc = build_cylinder(f"Cutter_PadMag_{tag}", (sgn * MAG_X, y1 - 0.8, POGO_Z), MAG_DIA / 2 + 0.15, 3.0, "Y", None, None, segs=28)
        apply_boolean_diff(pad_shell, mc)

    es_pad = pad_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_pad.split_angle = math.radians(34.0)
    es_pad.use_edge_angle = True

    # 5. Jet-Black Matte Switch Plate Floor inside recessed well (Z = 13.45 -> 13.62 mm)
    build_lofted_rounded_slab(
        "Pad_WellFloor",
        [
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.9, 1.9, 1.9, 1.9, WELL_FLOOR_Z - 0.05),
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.9, 1.9, 1.9, 1.9, WELL_FLOOR_Z + 0.12),
        ],
        mats["clutch"],
        parent=pad_root,
        seg=8,
    )

    # 6. 3x Flush-Recessed Matte-Black XDA PBT Keycaps + Switch Housings + Per-Key Underglow
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        # Switch base collar
        bm_sw = bmesh.new()
        bmesh.ops.create_cube(bm_sw, size=1.0)
        bmesh.ops.scale(bm_sw, vec=(mm(13.8), mm(13.8), mm(1.5)), verts=bm_sw.verts)
        bmesh.ops.translate(bm_sw, vec=(mm(kx), mm(WELL_Y_CENTER), mm(WELL_FLOOR_Z + 0.80)), verts=bm_sw.verts)
        create_mesh_obj(f"Pad_Switch_{idx}", bm_sw, mats["clutch"], parent=pad_root, smooth_angle_deg=30.0)

        # Crisp per-key white/cyan backlight halo peeking cleanly around each keycap inside the deep well
        glow_rings = [
            (kx - 9.20, kx + 9.20, WELL_Y_CENTER - 9.20, WELL_Y_CENTER + 9.20, 1.6, 1.6, 1.6, 1.6, WELL_FLOOR_Z + 0.14),
            (kx - 9.20, kx + 9.20, WELL_Y_CENTER - 9.20, WELL_Y_CENTER + 9.20, 1.6, 1.6, 1.6, 1.6, WELL_FLOOR_Z + 1.40),
        ]
        build_lofted_rounded_slab(f"Pad_KeyGlow_{idx}", glow_rings, mats["key_glow"], parent=pad_root, seg=6)

        # Subtle upper diffuser halo collar tucked inside the key gap (Z = 18.0 -> 18.8 mm) so cyan/white
        # backlight reads crisply around the flush-recessed matte-black XDA keycaps!
        bm_gl = bmesh.new()
        outer_g = rounded_rect_2d(kx - 9.15, kx + 9.15, WELL_Y_CENTER - 9.15, WELL_Y_CENTER + 9.15, 1.7, 1.7, 1.7, 1.7, seg=6)
        inner_g = rounded_rect_2d(kx - 7.80, kx + 7.80, WELL_Y_CENTER - 7.80, WELL_Y_CENTER + 7.80, 1.5, 1.5, 1.5, 1.5, seg=6)
        ng = len(outer_g)
        ob = [bm_gl.verts.new((mm(x), mm(y), mm(17.9))) for x, y in outer_g]
        ot = [bm_gl.verts.new((mm(x), mm(y), mm(18.6))) for x, y in outer_g]
        ib = [bm_gl.verts.new((mm(x), mm(y), mm(17.9))) for x, y in inner_g]
        it = [bm_gl.verts.new((mm(x), mm(y), mm(18.6))) for x, y in inner_g]
        for i in range(ng):
            ni = (i + 1) % ng
            bm_gl.faces.new((ob[i], ob[ni], ot[ni], ot[i]))
            bm_gl.faces.new((it[i], it[ni], ib[ni], ib[i]))
            bm_gl.faces.new((ot[i], ot[ni], it[ni], it[i]))
            bm_gl.faces.new((ib[i], ib[ni], ob[ni], ob[i]))
        create_mesh_obj(f"Pad_KeyHalo_{idx}", bm_gl, mats["key_glow"], parent=pad_root, smooth_angle_deg=40.0)

        # Flush XDA keycap (rim Z = 22.30 mm, dish Z = 21.85 mm)
        build_xda_keycap(f"Pad_Keycap_{idx}", kx, WELL_Y_CENTER, KEY_Z_BASE, mats, pad_root, homing=(idx == 1))

    # 7. Rear Mating Hardware on OwO Pad (Y = 0.0 face)
    pogo_ins = make_stadium_prism("Pad_PogoInsulator", 13.0, 4.4, 1.6, axis="Y")
    pogo_ins.location = (0.0, mm(y1 - 0.85), mm(POGO_Z))
    pogo_ins.data.materials.append(mats["clutch"])
    pogo_ins.parent = pad_root

    for pi in range(4):
        px = (pi - 1.5) * POGO_PITCH
        build_cylinder(f"Pad_TargetPad_{pi}", (px, y1 - 0.12, POGO_Z), 0.85, 0.35, "Y", mats["gold"], pad_root, segs=24)

    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"Pad_Magnet_{tag}", (sgn * MAG_X, y1 - 0.45, POGO_Z), MAG_DIA / 2.0, 0.90, "Y", mats["nickel"], pad_root, segs=32)

    build_usbc_port("Pad_USBC", Vector((PAD_USBC_X, y1, POGO_Z)), facing_sign=+1.0, mats=mats, parent=pad_root)

    return pad_root


# ---------------------------------------------------------------------------
# Assembly 2: OwO Terminal (Rear Base + Flush Acoustic Crown + Folding Razor Lid)
# ---------------------------------------------------------------------------
def build_owo_terminal(mats: dict):
    term_root = bpy.data.objects.new("OwO_Terminal_Root", None)
    bpy.context.collection.objects.link(term_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = 0.0, TERM_D

    # 1. Circular MacBook silicone feet (Z = 0.0 -> 0.8 mm)
    build_macbook_feet(
        "Term",
        [(-27.5, 9.0), (27.5, 9.0), (-27.5, 39.0), (27.5, 39.0)],
        mats,
        term_root,
    )

    # 2. Satin-Brass Weighted Base (100% coplanar with Pad at Y = 0!)
    brass_rings = [
        (x0 + 2.6, x1 - 2.6, y0 + 1.0, y1 - 2.6, 0.8, 0.8, 3.8, 3.8, Z_FEET_TOP),
        (x0 + 1.6, x1 - 1.6, y0 + 0.6, y1 - 1.6, 0.9, 0.9, 4.4, 4.4, 1.35),
        (x0 + 0.8, x1 - 0.8, y0 + 0.3, y1 - 0.8, 0.95, 0.95, 5.0, 5.0, 2.30),
        (x0 + 0.50, x1 - 0.50, y0 + 0.18, y1 - 0.50, 1.0, 1.0, 5.20, 5.20, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("Term_WeightedBase", brass_rings, mats["brass"], parent=term_root, seg=10)

    # 3. Smoky Translucent PC RGB Diffuser Rim (Z = 3.8 -> 5.8 mm, 100% coplanar!)
    diff_rings = [
        (x0 + 0.48, x1 - 0.48, y0 + 0.22, y1 - 0.48, 1.0, 1.0, 5.20, 5.20, Z_BRASS_TOP - 0.02),
        (x0 + 0.40, x1 - 0.40, y0 + 0.18, y1 - 0.40, 1.0, 1.0, 5.25, 5.25, Z_BRASS_TOP + 0.30),
        (x0 + 0.40, x1 - 0.40, y0 + 0.18, y1 - 0.40, 1.0, 1.0, 5.25, 5.25, Z_DIFF_TOP - 0.30),
        (x0 + 0.48, x1 - 0.48, y0 + 0.22, y1 - 0.48, 1.0, 1.0, 5.20, 5.20, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("Term_DiffuserRim", diff_rings, mats["diffuser"], parent=term_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Lower Unibody Chassis (75 x 48 x 22.5 mm)
    base_rings = [
        (x0 + 0.42, x1 - 0.42, y0 + 0.14, y1 - 0.42, 1.0, 1.0, 5.20, 5.20, Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.05, y1 - 0.00, TERM_R_FRONT, TERM_R_FRONT, TERM_R_REAR, TERM_R_REAR, Z_DIFF_TOP + 0.55),
        (x0 + 0.00, x1 - 0.00, y0 + 0.05, y1 - 0.00, TERM_R_FRONT, TERM_R_FRONT, TERM_R_REAR, TERM_R_REAR, TERM_H_BASE - 0.60),
        (x0 + 0.50, x1 - 0.50, y0 + 0.35, y1 - 0.50, 0.85, 0.85, 5.05, 5.05, TERM_H_BASE),
    ]
    term_shell = build_lofted_rounded_slab("Term_AluLower", base_rings, mats["alu"], parent=term_root, seg=10, smooth_angle_deg=None)

    # Boolean cutouts on Terminal lower chassis:
    # (a) Subtle hinge clutch relief channel at front-center (Y in [1.2, 7.8], X in [-27.5, +27.5])
    clutch_cut = build_lofted_rounded_slab(
        "Cutter_HingeClutch",
        [
            (-27.5, 27.5, 1.2, 7.8, 1.2, 1.2, 1.2, 1.2, 20.6),
            (-27.5, 27.5, 1.2, 7.8, 1.2, 1.2, 1.2, 1.2, 23.2),
        ],
        None,
        parent=None,
        seg=6,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(term_shell, clutch_cut)

    # (b) Front pogo header pocket & N52 magnet counterbores
    fpogo_cut = make_stadium_prism("Cutter_TermPogo", 13.4, 4.8, 3.5, axis="Y")
    fpogo_cut.location = (0.0, mm(0.8), mm(POGO_Z))
    apply_boolean_diff(term_shell, fpogo_cut)
    for sgn, tag in ((-1, "L"), (1, "R")):
        mc = build_cylinder(f"Cutter_TermMag_{tag}", (sgn * MAG_X, 0.8, POGO_Z), MAG_DIA / 2 + 0.15, 3.0, "Y", None, None, segs=28)
        apply_boolean_diff(term_shell, mc)

    # (c) 2x Recessed Rear USB-C Ports (X = ±21.5, Y = 48.0, Z = 12.6)
    for sgn, tag in ((-1, "Host"), (1, "HubP1")):
        uc = make_stadium_prism(f"Cutter_RearUSBC_{tag}", 9.2, 3.4, 7.0, axis="Y")
        uc.location = (mm(sgn * 21.5), mm(y1 - 1.5), mm(POGO_Z))
        apply_boolean_diff(term_shell, uc)

    # (d) Rear Passive-Radiator Acoustic Grille (6 stadium slots at center rear wall)
    for si in range(6):
        sz = 9.0 + si * 1.55
        slot = make_stadium_prism(f"Cutter_RearSlot_{si}", 23.0, 0.85, 5.5, axis="Y")
        slot.location = (0.0, mm(y1 - 1.2), mm(sz))
        apply_boolean_diff(term_shell, slot)

    es_term = term_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_term.split_angle = math.radians(34.0)
    es_term.use_edge_angle = True

    # 5. Flush Rear Acoustic Crown (60.0 W x 40.0 D, Y in [+8.0, +48.0], Z = 22.45 -> 29.00 mm!)
    # Matches the exact 60.0 mm width and 29.00 mm height of the folded-shut lid!
    cx0, cx1 = -CROWN_W / 2.0, +CROWN_W / 2.0
    crown_rings = [
        (cx0 - 0.25, cx1 + 0.25, CROWN_Y0 - 0.10, CROWN_Y1 - 0.45, 1.8, 1.8, 4.2, 4.2, TERM_H_BASE - 0.10),
        (cx0 + 0.00, cx1 - 0.00, CROWN_Y0 + 0.00, CROWN_Y1 - 0.05, 1.8, 1.8, 4.2, 4.2, TERM_H_BASE + 0.35),
        (cx0 + 0.00, cx1 - 0.00, CROWN_Y0 + 0.00, CROWN_Y1 - 0.05, 1.8, 1.8, 4.2, 4.2, TERM_H_CROWN - 0.55),
        (cx0 + 0.50, cx1 - 0.50, CROWN_Y0 + 0.45, CROWN_Y1 - 0.55, 1.5, 1.5, 3.8, 3.8, TERM_H_CROWN),
    ]
    build_lofted_rounded_slab("Term_AcousticCrown", crown_rings, mats["alu"], parent=term_root, seg=10, smooth_angle_deg=35.0)

    # Dark acoustic backing plate behind rear slots
    bm_ab = bmesh.new()
    bmesh.ops.create_cube(bm_ab, size=1.0)
    bmesh.ops.scale(bm_ab, vec=(mm(26.0), mm(1.2), mm(11.0)), verts=bm_ab.verts)
    bmesh.ops.translate(bm_ab, vec=(0.0, mm(y1 - 2.6), mm(13.0)), verts=bm_ab.verts)
    create_mesh_obj("Term_RearAcousticBack", bm_ab, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=30.0)

    # 6. Precision Micro-Drilled Top-Firing Speaker Rails on the 7.5 mm Left/Right Terraces!
    # Uncovered in BOTH Open and Folded-Closed states! (X in [±31.8 .. ±35.6], Y in [10.0 .. 41.0])
    bm_holes = bmesh.new()
    for side in (-1, 1):
        cols = 3
        rows = 19
        dx = 1.45
        dy = 1.55
        x_base = 32.1 if side > 0 else -35.0
        y_base = 11.0
        for r in range(rows):
            for c in range(cols):
                hx = x_base + c * dx
                hy = y_base + r * dy
                res = bmesh.ops.create_cone(
                    bm_holes,
                    cap_ends=True,
                    cap_tris=False,
                    segments=10,
                    radius1=mm(0.36),
                    radius2=mm(0.36),
                    depth=mm(0.14),
                )
                bmesh.ops.translate(bm_holes, vec=(mm(hx), mm(hy), mm(TERM_H_BASE - 0.03)), verts=res["verts"])
    create_mesh_obj("Term_WingSpeakerGrilles", bm_holes, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=35.0)

    # 7. Front Magnetic Pogo Dock Hardware + 2x Rear USB-C Ports
    fp_ins = make_stadium_prism("Term_PogoInsulator", 13.0, 4.4, 1.8, axis="Y")
    fp_ins.location = (0.0, mm(0.75), mm(POGO_Z))
    fp_ins.data.materials.append(mats["clutch"])
    fp_ins.parent = term_root

    for pi in range(4):
        px = (pi - 1.5) * POGO_PITCH
        build_cylinder(f"Term_PogoBarrel_{pi}", (px, -0.35, POGO_Z), 0.52, 1.0, "Y", mats["gold"], term_root, segs=20)
        build_cylinder(f"Term_PogoPin_{pi}", (px, -1.05, POGO_Z), 0.36, 0.95, "Y", mats["gold"], term_root, segs=20)

    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"Term_Magnet_{tag}", (sgn * MAG_X, 0.45, POGO_Z), MAG_DIA / 2.0, 0.90, "Y", mats["nickel"], term_root, segs=32)

    build_usbc_port("Term_USBC_Host", Vector((-21.5, y1, POGO_Z)), facing_sign=+1.0, mats=mats, parent=term_root)
    build_usbc_port("Term_USBC_HubP1", Vector((+21.5, y1, POGO_Z)), facing_sign=+1.0, mats=mats, parent=term_root)

    # 8. Articulating Matte-Black Torque Hinge Barrel (46.0 W x Ø5.2 mm nestled in clutch channel)
    build_cylinder("Term_HingeBarrel", (0.0, PIVOT_Y + 0.9, 23.6), 2.55, 46.0, "X", mats["clutch"], term_root, segs=36)
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"Term_HingeCap_{tag}", (sgn * 23.2, PIVOT_Y + 0.9, 23.6), 2.35, 0.45, "X", mats["alu"], term_root, segs=28)

    # 9. Ultra-Compact Razor-Bezel Folding Display Lid (60.0 W x 45.5 H x 6.5 mm THICK)
    lid_root = bpy.data.objects.new("Term_Lid_Root", None)
    bpy.context.collection.objects.link(lid_root)
    lid_root.parent = term_root
    lid_root.location = Vector((0.0, mm(PIVOT_Y), mm(PIVOT_Z)))

    # (a) CNC Space Black Aluminum Lid Unibody Shell (Z_local in [-3.25, +3.05] mm)
    # Recessed 0.20 mm behind front gasket plane (+3.25) so elastomer rim meets Pad cleanly at 0 deg!
    lx0, lx1 = -LID_W / 2.0, +LID_W / 2.0
    ly0, ly1 = LID_Y_MIN_LOCAL, LID_Y_MAX_LOCAL
    lid_rings = [
        (lx0 + 0.50, lx1 - 0.50, ly0 + 0.45, ly1 - 0.50, 1.5, 1.5, 4.0, 4.0, LID_Z_BACK),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, 1.8, 1.8, 4.5, 4.5, LID_Z_BACK + 0.55),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, 1.8, 1.8, 4.5, 4.5, LID_Z_FRONT - 0.55),
        (lx0 + 0.35, lx1 - 0.35, ly0 + 0.35, ly1 - 0.35, 1.6, 1.6, 4.2, 4.2, LID_Z_FRONT - 0.16),
    ]
    build_lofted_rounded_slab("Term_Lid_AluShell", lid_rings, mats["alu"], parent=lid_root, seg=10, smooth_angle_deg=35.0)

    # (b) Subtle Glossy-on-Matte Debossed 'OwO' Emblem on Outer Lid Back (Z_local = -3.265 mm)
    bm_em = bmesh.new()
    ew, eh = 19.0, 9.5
    ey_c = 0.5 * (ly0 + ly1)
    v_bl = bm_em.verts.new((mm(-ew / 2), mm(ey_c + eh / 2), mm(LID_Z_BACK - 0.015)))
    v_br = bm_em.verts.new((mm(+ew / 2), mm(ey_c + eh / 2), mm(LID_Z_BACK - 0.015)))
    v_tr = bm_em.verts.new((mm(+ew / 2), mm(ey_c - eh / 2), mm(LID_Z_BACK - 0.015)))
    v_tl = bm_em.verts.new((mm(-ew / 2), mm(ey_c - eh / 2), mm(LID_Z_BACK - 0.015)))
    f_em = bm_em.faces.new((v_bl, v_br, v_tr, v_tl))
    uv_layer = bm_em.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_em.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv_co
    create_mesh_obj("Term_Lid_BackEmblem", bm_em, mats["lid_back"], parent=lid_root, smooth_angle_deg=None)

    # (c) TRUE HOLLOW Perimeter Elastomer Display Gasket Ring (Z_local = +2.85 -> +3.25 mm)
    # Open center window (57.2 x 42.7 mm) so Cover Glass & AMOLED are 100% unobstructed,
    # while the outer 0.45 mm elastomer lip contacts the aluminum deck cleanly when folded shut!
    bm_gask = bmesh.new()
    g_out = rounded_rect_2d(lx0 + 0.90, lx1 - 0.90, ly0 + 0.90, ly1 - 0.90, 1.35, 1.35, 3.65, 3.65, seg=10)
    g_in = rounded_rect_2d(lx0 + 1.40, lx1 - 1.40, ly0 + 1.40, ly1 - 1.40, 1.10, 1.10, 3.20, 3.20, seg=10)
    ng = len(g_out)
    z_g0 = LID_Z_FRONT - 0.35
    z_g1 = LID_Z_FRONT
    gob = [bm_gask.verts.new((mm(x), mm(y), mm(z_g0))) for x, y in g_out]
    got = [bm_gask.verts.new((mm(x), mm(y), mm(z_g1))) for x, y in g_out]
    gib = [bm_gask.verts.new((mm(x), mm(y), mm(z_g0))) for x, y in g_in]
    git = [bm_gask.verts.new((mm(x), mm(y), mm(z_g1))) for x, y in g_in]
    for i in range(ng):
        ni = (i + 1) % ng
        bm_gask.faces.new((gob[i], gob[ni], got[ni], got[i]))
        bm_gask.faces.new((git[i], git[ni], gib[ni], gib[i]))
        bm_gask.faces.new((got[i], got[ni], git[ni], git[i]))
        bm_gask.faces.new((gib[i], gib[ni], gob[ni], gob[i]))
    create_mesh_obj("Term_Lid_Gasket", bm_gask, mats["silicone"], parent=lid_root, smooth_angle_deg=35.0)

    # (d) Edge-to-Edge AR-Coated Black Cover Glass (57.2 x 42.7 mm, recessed 0.10 mm inside gasket!)
    glass_rings = [
        (lx0 + 1.38, lx1 - 1.38, ly0 + 1.38, ly1 - 1.38, 1.1, 1.1, 3.2, 3.2, LID_Z_FRONT - 0.34),
        (lx0 + 1.38, lx1 - 1.38, ly0 + 1.38, ly1 - 1.38, 1.1, 1.1, 3.2, 3.2, LID_Z_FRONT - 0.14),
        (lx0 + 1.52, lx1 - 1.52, ly0 + 1.52, ly1 - 1.52, 1.0, 1.0, 3.05, 3.05, LID_Z_FRONT - 0.10),
    ]
    build_lofted_rounded_slab("Term_Lid_CoverGlass", glass_rings, mats["black_glass"], parent=lid_root, seg=10)

    # (e) Exact 48.96 x 36.72 mm 2.41" 4:3 Emissive AMOLED Active Area (flush at Z_local = +3.175 mm)
    bm_sc = bmesh.new()
    aw, ah = AMOLED_W, AMOLED_H
    z_sc = LID_Z_FRONT - 0.075
    v0 = bm_sc.verts.new((mm(-aw / 2), mm(AMOLED_Y_CENTER_LOCAL - ah / 2), mm(z_sc)))
    v1 = bm_sc.verts.new((mm(+aw / 2), mm(AMOLED_Y_CENTER_LOCAL - ah / 2), mm(z_sc)))
    v2 = bm_sc.verts.new((mm(+aw / 2), mm(AMOLED_Y_CENTER_LOCAL + ah / 2), mm(z_sc)))
    v3 = bm_sc.verts.new((mm(-aw / 2), mm(AMOLED_Y_CENTER_LOCAL + ah / 2), mm(z_sc)))
    f_sc = bm_sc.faces.new((v0, v1, v2, v3))
    uv_sc = bm_sc.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_sc.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_sc].uv = uv_co
    create_mesh_obj("Term_AMOLED_Active", bm_sc, mats["amoled"], parent=lid_root, smooth_angle_deg=None)

    return term_root, lid_root


def set_lid_angle(lid_root, open_deg: float):
    """
    Set folding clamshell lid angle:
      open_deg =   0.0 -> 100% FLAT SHUT (Rx = 180 deg)
      open_deg = 110.0 -> 110 deg OPEN / 20 deg reclined (Rx = 70 deg)
    """
    lid_root.rotation_euler = Euler((math.radians(180.0 - open_deg), 0.0, 0.0), "XYZ")


# ---------------------------------------------------------------------------
# Studio Desk, Softbox Lighting Rig & Camera Helper
# ---------------------------------------------------------------------------
def build_studio_environment(mats: dict):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=mm(2200.0))
    create_mesh_obj("Studio_Desk", bm, mats["desk"], parent=None, smooth_angle_deg=None)

    lights = {}

    def add_area_light(name, loc_mm, target_mm, size_x_mm, size_y_mm, energy, color, spread_deg=80.0):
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

    # 1. High-Left Grazing Key Softbox (carves Space Black bevels w/ ZERO screen glare!)
    add_area_light("Key_FrontLeft", (-380, -90, 320), (0, 2, 24), 260, 170, 1.45, (0.96, 0.98, 1.00), spread_deg=68.0)

    # 2. Rear-Right Fill Softbox (clean silhouette fill, positioned behind glass specular cone)
    add_area_light("Fill_Right", (370, 95, 270), (0, 6, 24), 280, 170, 0.85, (0.88, 0.94, 1.00), spread_deg=78.0)

    # 3. Overhead-Rear Strip Rim Light (traces the 6.5 mm lid bevel, hinge clutch, & rear crown!)
    add_area_light("Rim_TopRear", (0, 240, 290), (0, 16, 44), 340, 48, 2.35, (0.95, 0.98, 1.00), spread_deg=52.0)

    # 4. Low Warm Brass Accent Light (front-left low grazing — wakes up satin C360 brass plinth
    #    while staying 100% OUTSIDE the mirror reflection cone of the 20 deg reclined AMOLED glass!)
    add_area_light("Accent_BrassLow", (-130, -250, 18), (0, -22, 2), 200, 26, 0.50, (1.00, 0.87, 0.68), spread_deg=44.0)

    # 5. Overhead Sculpting Softbox (placed slightly behind screen plane for zero glass glare)
    add_area_light("Top_Sculpt", (-120, 45, 360), (0, -8, 26), 240, 160, 0.0, (0.97, 0.96, 0.98), spread_deg=64.0)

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
# Hand Asset Append & Evaluated-Mesh Collision / Fingertip Gap Audit
# ---------------------------------------------------------------------------
def append_and_verify_hand():
    """
    Append verified MediumRightHand from medium_hand.blend, align to our flush
    recessed 3-key well (Key 2 at (0, -20.6, dish Z = 21.85 mm)), and audit
    Subsurf-evaluated mesh vertices for fingertip gaps (<0.3 mm) & 0 collisions.
    """
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename="MediumRightHand",
    )
    hand_root = bpy.data.objects["MediumRightHand_Root"]

    # Measured Middle fingertip in MediumRightHand at origin is Z = 27.73 mm (Index 27.80, Ring 27.74).
    # Our keycap spherical dish center is Z = 21.85 mm.
    # Start with exact Z offset placing Middle fingertip at Z = 21.95 mm (+0.10 mm clean kiss!).
    z_offset_mm = (KEY_DISH_Z + 0.10) - 27.73  # -5.78 mm
    hand_root.location = (0.0, mm(WELL_Y_CENTER), mm(z_offset_mm))
    hand_root.rotation_euler = (0.0, 0.0, 0.0)

    # Evaluate depsgraph and audit every vertex of MediumRightHand_Mesh!
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    hand_obj = bpy.data.objects["MediumRightHand_Mesh"]
    eval_obj = hand_obj.evaluated_get(depsgraph)
    eval_mesh = eval_obj.to_mesh()
    mw = eval_obj.matrix_world

    verts_mm = [Vector((mw @ v.co) * 1000.0) for v in eval_mesh.vertices]
    eval_obj.to_mesh_clear()

    min_z_all = min(v.z for v in verts_mm)
    desk_hits = sum(1 for v in verts_mm if v.z < 0.0)

    # Check fingertip minimum Z within 4.5 mm cylinder of each key center
    key_centers = [(-KEY_PITCH, WELL_Y_CENTER), (0.0, WELL_Y_CENTER), (+KEY_PITCH, WELL_Y_CENTER)]
    tip_names = ["Index (Key 1)", "Middle (Key 2)", "Ring (Key 3)"]
    print("\n=== MEDIUM RIGHT HAND COLLISION & CONTACT AUDIT ===")
    print(f"Hand root offset: (0.00, {WELL_Y_CENTER:.2f}, {z_offset_mm:.2f}) mm")
    print(f"Lowest hand vertex above desk: Z = {min_z_all:.2f} mm (desk hits Z<0: {desk_hits})")

    for name, (kx, ky) in zip(tip_names, key_centers):
        local_z = [v.z for v in verts_mm if math.hypot(v.x - kx, v.y - ky) <= 4.5]
        tip_z = min(local_z) if local_z else 999.0
        gap = tip_z - KEY_DISH_Z
        print(f"  {name}: tip_z = {tip_z:.2f} mm | dish_z = {KEY_DISH_Z:.2f} mm | gap = {gap:+.2f} mm")

    # Check Pad outer aluminum shell collision (outside the 58.0 x 20.4 mm key well, Z < 22.50 mm)
    pad_body_hits = []
    for v in verts_mm:
        in_pad_xy = (-W_SHARED / 2 <= v.x <= W_SHARED / 2) and (-PAD_D <= v.y <= 0.0)
        in_well_xy = (-WELL_W / 2 - 0.5 <= v.x <= WELL_W / 2 + 0.5) and (
            WELL_Y_CENTER - WELL_D / 2 - 0.6 <= v.y <= WELL_Y_CENTER + WELL_D / 2 + 0.5
        )
        if in_pad_xy and (not in_well_xy) and v.z < PAD_H:
            pad_body_hits.append(v)

    # Check Terminal lower/crown collision
    term_hits = [
        v for v in verts_mm
        if (-W_SHARED / 2 <= v.x <= W_SHARED / 2) and (0.0 <= v.y <= TERM_D) and v.z < TERM_H_BASE
    ]

    # Check minimum clearance over front lip (Y in [-40.0, -31.4], X in [-37.5, +37.5])
    front_lip_verts = [
        v.z for v in verts_mm
        if (-W_SHARED / 2 <= v.x <= W_SHARED / 2) and (-PAD_D <= v.y <= WELL_Y_CENTER - WELL_D / 2 - 0.6)
    ]
    front_lip_min_z = min(front_lip_verts) if front_lip_verts else 999.0

    print(f"Front lip min Z (deck Z={PAD_H:.2f}): {front_lip_min_z:.2f} mm (clearance {front_lip_min_z - PAD_H:+.2f} mm)")
    print(f"Pad body collisions: {len(pad_body_hits)} | Terminal body collisions: {len(term_hits)}")
    if pad_body_hits:
        worst = min(pad_body_hits, key=lambda v: v.z)
        print(f"  WARNING worst pad hit: ({worst.x:.2f}, {worst.y:.2f}, {worst.z:.2f}) mm")
    print("===================================================\n")

    return hand_root


# ---------------------------------------------------------------------------
# Main Render Pipeline (3 Locked Views)
# ---------------------------------------------------------------------------
def main():
    reset_scene()

    amoled_png = generate_amoled_texture(os.path.join(TMP_DIR, "amoled_ui_v01.png"))
    emblem_png = generate_lid_emblem_texture(os.path.join(TMP_DIR, "lid_emblem_v01.png"))
    mats = build_materials(amoled_png, emblem_png)

    pad_root = build_owo_pad(mats)
    term_root, lid_root = build_owo_terminal(mats)
    lights = build_studio_environment(mats)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    blend_path = os.path.join(TMP_DIR, "v01_ultraslim_bezel_241.blend")

    # ------------------------------------------------------------------
    # VIEW 1: 01-open-docked.png (Hero 3/4 Open @ 110 deg / 20 deg reclined)
    # ------------------------------------------------------------------
    set_lid_angle(lid_root, LID_OPEN_DEG)
    scene.view_settings.exposure = 0.0
    mats["amoled_bsdf"].inputs["Emission Strength"].default_value = 3.6
    mats["diffuser_bsdf"].inputs["Emission Color"].default_value = (0.24, 0.85, 1.00, 1.0)
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 1.95
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 7.2

    lights["Key_FrontLeft"].data.energy = 1.45
    lights["Fill_Right"].data.energy = 0.85
    lights["Rim_TopRear"].data.energy = 2.50
    lights["Accent_BrassLow"].data.energy = 0.56
    lights["Top_Sculpt"].data.energy = 0.30

    setup_camera(
        cam_obj,
        loc_mm=(-188.0, -252.0, 154.0),
        target_mm=(0.0, -2.0, 29.0),
        lens_mm=68.0,
        fstop=18.0,
    )
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    scene.render.filepath = os.path.join(OUT_DIR, "01-open-docked.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 2: 02-folded-closed.png (FOLDED SHUT @ 0 deg, 29.0 mm monolith!)
    # ------------------------------------------------------------------
    set_lid_angle(lid_root, 0.0)
    scene.view_settings.exposure = 0.0
    mats["amoled_bsdf"].inputs["Emission Strength"].default_value = 0.0
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 0.0
    mats["diffuser_bsdf"].inputs["Emission Color"].default_value = (0.14, 0.72, 1.00, 1.0)
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 1.08

    lights["Key_FrontLeft"].data.energy = 1.35
    lights["Fill_Right"].data.energy = 0.95
    lights["Rim_TopRear"].data.energy = 2.65
    lights["Accent_BrassLow"].data.energy = 0.62
    lights["Top_Sculpt"].data.energy = 0.92

    setup_camera(
        cam_obj,
        loc_mm=(-174.0, -238.0, 120.0),
        target_mm=(0.0, 2.0, 14.5),
        lens_mm=70.0,
        fstop=18.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "02-folded-closed.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 3: 03-hand-scale.png (Elevated 3/4 w/ MediumRightHand on the 3 keys)
    # ------------------------------------------------------------------
    set_lid_angle(lid_root, LID_OPEN_DEG)
    scene.view_settings.exposure = -0.25
    mats["amoled_bsdf"].inputs["Emission Strength"].default_value = 4.2
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 7.6
    mats["diffuser_bsdf"].inputs["Emission Color"].default_value = (0.24, 0.85, 1.00, 1.0)
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 2.15

    append_and_verify_hand()

    lights["Key_FrontLeft"].data.energy = 1.25
    lights["Fill_Right"].data.energy = 0.78
    lights["Rim_TopRear"].data.energy = 2.35
    lights["Accent_BrassLow"].data.energy = 0.50
    lights["Top_Sculpt"].data.energy = 0.35

    # Higher left-3/4 elevated ergonomic angle: 100% unobstructed AMOLED + crisp fingertip-to-key contact!
    setup_camera(
        cam_obj,
        loc_mm=(-308.0, -236.0, 272.0),
        target_mm=(-2.0, -24.0, 28.0),
        lens_mm=62.0,
        fstop=16.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "03-hand-scale.png")
    bpy.ops.render.render(write_still=True)

    print("ALL 3 v01 RENDERS COMPLETE:", OUT_DIR)


if __name__ == "__main__":
    main()
