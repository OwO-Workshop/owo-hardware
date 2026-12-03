"""
OwO Terminal + OwO Pad — Mini 3-Key MacBook Pro Variation v04:
"Stepped Acoustic-Spine Clamshell (3.0" Screen + Full 100 cm³ Bass)"

Blender 5.2 LTS Cycles (Apple Silicon METAL) procedural CAD-grade mockup generator.

Key Architectural Highlights (ALL 4 simultaneous wins):
  1. Bigger 3.0" 16:10 edge-to-edge AMOLED (64.6 x 40.4 mm active inside 78.0 x 49.0 x 6.5 mm lid; 68.3% screen-to-lid)
  2. True folding clamshell lid that closes dead-flat over PROUD full-height standard MX XDA keycaps (28.2 mm)
     with 1.8 mm air clearance (36.5 mm total closed height) and lands on subtle front corner elastomer bumpers
  3. Full ~100 cm³ net sealed acoustic chamber inside the 78.0 x 80.0 x 30.0 mm stepped Space Black acoustic spine,
     fitting a real Dayton Audio DMA45-4 (26.1 mm depth) + DMA45-PR passive radiator
  4. Magnetic detachable OwO Pad (78.0 x 45.0 x 20.0 mm) with continuous satin-brass base & smoky PC RGB Diffuser Rim

Outputs (1280x720 PNG, 64 samples + denoising, AgX Medium High Contrast):
  1. docs/mockups/mbp-variants/v04-stepped-acoustic-deck-30/01-open-docked.png
  2. docs/mockups/mbp-variants/v04-stepped-acoustic-deck-30/02-folded-closed.png
  3. docs/mockups/mbp-variants/v04-stepped-acoustic-deck-30/03-hand-scale.png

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
# Exclusive Output & Temp Paths
# ---------------------------------------------------------------------------
REPO_ROOT = str(Path(__file__).resolve().parents[4])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
_OWO_ASSET_DIR = os.environ.get("OWO_ASSET_DIR", "").strip() or os.path.join(_OWO_TMP_ROOT, "assets")
OUT_DIR = os.path.join(REPO_ROOT, "docs/mockups/mbp-variants/v04-stepped-acoustic-deck-30")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-mbp-v04")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Shared Millimeter Dimensions (Verified Zero-Interference Kinematics)
# ---------------------------------------------------------------------------
W_SHARED = 78.0            # Unified Space Black unibody width (Pad + Terminal + Lid)

# OwO Pad (front detachable keypad: Y in [-45.0, 0.0])
PAD_D = 45.0
PAD_H = 20.0
PAD_R_FRONT = 6.0
PAD_R_REAR = 1.0

# OwO Terminal rear stepped acoustic spine (Y in [0.0, +80.0])
TERM_D = 80.0
TERM_H_SEAM = 20.0         # Flush docking seam height at Y = 0.0
TERM_H_SPINE = 30.0        # Full 30.0 mm stepped Space Black acoustic deck
TERM_R_FRONT = 1.0
TERM_R_REAR = 6.0

# Continuous vertical horizon across Pad & Terminal
Z_FEET_TOP = 1.0           # 1.0 mm circular MacBook silicone feet
Z_BRASS_TOP = 4.4          # 3.4 mm visible satin-brass Weighted Base plinth
Z_DIFF_TOP = 6.6           # 2.2 mm smoky polycarbonate RGB Diffuser Rim

# Keyboard well & PROUD standard full-height MX XDA keycaps (28.2 mm rim, 27.66 mm dish!)
WELL_W = 59.0
WELL_D = 21.0
WELL_Y_CENTER = -22.0      # Leaves 12.95 mm front margin & 12.95 mm rear margin
KEY_PITCH = 19.05
KEY_BASE_Z = 19.60         # XDA keycap height 8.60 mm -> rim at Z = 28.20 mm, dish at Z = 27.66 mm!
KEY_H = 8.60

# Subtle flush-corner matte-black elastomer landing bumpers on OwO Pad (supports closed lid at Z = 30.0 mm)
# Flush with outer front corners (zero inset turret shelf, zero metallic glare, >1.3 mm hand clearance!)
BUMPER_X0_OUT = W_SHARED / 2.0        # 39.0 mm (dead flush with outer side wall)
BUMPER_W = 4.6                        # Sleek 4.6 mm wall-hugging width (X in [±34.4, ±39.0])
BUMPER_Y0_OUT = -PAD_D                # -45.0 mm (dead flush with outer front wall)
BUMPER_D = 4.8                        # 4.8 mm front corner wrap (Y in [-45.0, -40.2], 9.15 mm clear of keys!)
BUMPER_TOP_Z = 30.0                   # Exact contact with closed lid underside (1.8 mm above 28.2 mm keycaps!)

# Magnetic Pogo Dock & Pad Rear I/O (at Y = 0.0 seam)
POGO_Z = 12.2
POGO_PITCH = 2.54
MAG_X = 15.5
MAG_DIA = 6.0
PAD_USBC_X = -27.5

# Folding Clamshell Hinge & Slim 6.5 mm Lid (78.0 x 49.0 x 6.5 mm)
# Cylindrical R3.25 mm bottom knuckle centered on true kinematic pivot (Y = +0.75, Z = 33.25):
#   - Closed (0°):   Y in [-45.0, +4.0], Z in [30.0, 36.5] (dead-flush front, 1.8 mm over 28.2 mm keys!)
#   - Open (110°):   20° recline back from vertical, top at Z = 76.2 mm, zero collision with 30.0 mm spine!
LID_W = 78.0
LID_H = 49.0
LID_THICK = 6.5
LID_KNUCKLE_R = LID_THICK * 0.5          # 3.25 mm
HINGE_Y = 0.75                           # Closed front = 0.75 - 45.75 = -45.00 mm (exact Pad flush!)
HINGE_Z = TERM_H_SPINE + LID_KNUCKLE_R   # 33.25 mm (tangent to Z = 30.0 mm acoustic spine!)
HINGE_CLUTCH_W = 46.0

LID_OPEN_DEG = 110.0                     # 110° open angle (20° recline from vertical)

# 3.0" 16:10 Edge-to-Edge AMOLED active area (64.6 x 40.4 mm -> 3.00" diagonal, 68.3% screen-to-lid)
AMOLED_W = 64.6
AMOLED_H = 40.4
# Local lid u coordinate spans [-3.25, +45.75] (total 49.0 mm).
# Place active area with sleek 3.4 mm top bezel and 5.2 mm lower chin (for FPC bend):
# Top = 45.75 - 3.4 = 42.35; Center = 42.35 - 20.2 = 22.15; Bottom = 1.95 (5.2 mm above -3.25 bottom!)
AMOLED_U_CENTER = 22.15


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & 1280x800 (16:10) Crisp AMOLED UI Generator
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
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "01010", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "c": ["00000", "00000", "01110", "10000", "10000", "10001", "01110"],
    "m": ["00000", "00000", "11010", "10101", "10101", "10101", "10001"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    "v": ["00000", "00000", "10001", "10001", "10001", "01010", "00100"],
    "w": ["00000", "00000", "10001", "10001", "10101", "10101", "01010"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "3": ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "10001", "01110"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    '"': ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "•": ["00000", "00000", "00100", "01110", "00100", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def generate_amoled_texture(path: str) -> str:
    """Generate crisp 1280x800 (16:10) dark-mode AMOLED UI: 'OwO v04 • 3.0\" BASS' + OwO face + EQ waveform."""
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
        hx = max(0.0, (x1 - x0) * 0.5 - r)
        hy = max(0.0, (y1 - y0) * 0.5 - r)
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
                add_glow(px, py, thickness * 2.4, thickness * 2.4, glow_color, 0.026)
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
            cursor_x += (5 + spacing) * scale

    # 1. Pure #000000 OLED canvas with subtle cyan/aqua ambient aura behind face & EQ
    add_glow(640, 345, 420, 185, (0.04, 0.22, 0.30), 0.34)
    add_glow(640, 668, 460, 110, (0.04, 0.18, 0.28), 0.28)

    # 2. Top macOS-inspired status bar (y = 0..84)
    img[0:84, :] = (0.030, 0.042, 0.060)
    img[83:86, :] = (0.12, 0.22, 0.30)

    # Traffic lights on left
    add_circle(52, 42, 12.0, (0.94, 0.34, 0.31), feather=1.5)
    add_circle(92, 42, 12.0, (0.95, 0.72, 0.20), feather=1.5)
    add_circle(132, 42, 12.0, (0.20, 0.78, 0.34), feather=1.5)

    # Header badge: live dot + 'OwO v04 • 3.0" BASS'
    add_circle(486, 42, 8.0, (0.24, 0.98, 0.70), feather=1.5)
    add_glow(486, 42, 24, 24, (0.14, 0.90, 0.62), 0.45)
    draw_text('OwO v04 • 3.0" BASS', 518, 22, 5.8, (0.86, 0.97, 1.00), spacing=1.35)

    # 3. Expressive Glowing OwO Face: ( ^ ◡ ^ ) — centered cleanly in wide 16:10 canvas
    face_cy = 342
    cyan_bright = (0.72, 0.96, 1.00)
    white_core = (0.95, 0.99, 1.00)
    cyan_glow = (0.18, 0.78, 1.00)

    # Outer cheeks "(" and ")"
    draw_arc(305, face_cy, 62, 124, 122, 238, 14.0, cyan_bright, cyan_glow)
    draw_arc(975, face_cy, 62, 124, -58, 58, 14.0, cyan_bright, cyan_glow)

    # Happy curved eyes "^" and "^"
    draw_arc(462, face_cy + 14, 58, 54, 200, 340, 15.5, white_core, cyan_glow)
    draw_arc(818, face_cy + 14, 58, 54, 200, 340, 15.5, white_core, cyan_glow)

    # Smiling "◡" mouth
    draw_arc(640, face_cy + 18, 64, 52, 22, 158, 14.5, cyan_bright, cyan_glow)

    # Subtle glowing cheek accents
    add_glow(380, face_cy + 74, 44, 24, (0.32, 0.74, 1.00), 0.52)
    add_glow(900, face_cy + 74, 44, 24, (0.32, 0.74, 1.00), 0.52)
    add_circle(380, face_cy + 74, 10.5, (0.45, 0.88, 1.00), feather=2.4, alpha=0.88)
    add_circle(900, face_cy + 74, 10.5, (0.45, 0.88, 1.00), feather=2.4, alpha=0.88)

    # 4. Crisp Studio Bass EQ Waveform Deck at Bottom (y = 556..748)
    add_rounded_rect(
        54, 556, 1226, 748, 22.0,
        color=(0.025, 0.044, 0.068),
        border_w=2.6,
        border_color=(0.18, 0.44, 0.60),
    )

    # Subtle EQ baseline & studio dB grid line
    img[651:654, 96:1184] = (0.08, 0.20, 0.28)

    # 31-band symmetric punchy bass EQ waveform bars (sub-bass heavy peak curve!)
    bar_heights = [
        0.22, 0.36, 0.58, 0.86, 0.98, 0.92, 0.74, 0.62,
        0.50, 0.68, 0.84, 0.76, 0.58, 0.44, 0.52, 0.66,
        0.54, 0.42, 0.58, 0.78, 0.88, 0.72, 0.54, 0.64,
        0.78, 0.94, 0.84, 0.60, 0.42, 0.28, 0.18,
    ]
    n_bars = len(bar_heights)
    eq_x0, eq_x1 = 104.0, 944.0
    pitch = (eq_x1 - eq_x0) / n_bars
    bar_w = pitch * 0.60
    eq_cy = 652.0
    max_half_h = 68.0

    for bi, amp in enumerate(bar_heights):
        bx0 = eq_x0 + bi * pitch
        bx1 = bx0 + bar_w
        hh = max(7.0, amp * max_half_h)
        # Color gradient: deep electric cyan -> bright mint -> warm brass-gold peak on sub-bass!
        if amp > 0.85:
            col = (0.98, 0.82, 0.40)
            gcol = (0.90, 0.68, 0.25)
        elif amp > 0.62:
            col = (0.34, 0.98, 0.86)
            gcol = (0.18, 0.85, 0.75)
        else:
            col = (0.28, 0.82, 1.00)
            gcol = (0.15, 0.65, 0.95)
        add_rounded_rect(bx0, eq_cy - hh, bx1, eq_cy + hh, bar_w * 0.45, col)
        if amp > 0.72:
            add_glow((bx0 + bx1) * 0.5, eq_cy, 18.0, hh * 1.15, gcol, 0.20)

    # Right-side acoustic telemetry pill inside bottom bar: "100cm" & "DMA45"
    img[584:720, 964:967] = (0.14, 0.34, 0.46)
    draw_text("DMA45", 992, 602, 5.2, (0.96, 0.84, 0.48), spacing=1.3)
    draw_text("100cm3", 992, 666, 4.6, (0.64, 0.94, 1.00), spacing=1.2)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def generate_lid_emblem_texture(path: str) -> str:
    """Generate a subtle minimal high-res 'OwO' emblem mask for the Space Black aluminum lid back."""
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

    # Moody dark studio world with subtle horizon gradient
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
    ramp.color_ramp.elements[0].color = (0.025, 0.030, 0.040, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.006, 0.008, 0.013, 1.0)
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

    # 1. Space Black CNC Bead-Blasted Anodized 6061 Aluminum
    m, nt, bsdf, _ = new_mat("SpaceBlack_Alu")
    bsdf.inputs["Base Color"].default_value = (0.028, 0.031, 0.039, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Specular IOR Level"].default_value = 0.54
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

    # 2. Rear Lid Space Black Aluminum w/ Subtle Glossy Dark 'OwO' Debossed Emblem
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
    mix_col.inputs[6].default_value = (0.028, 0.031, 0.039, 1.0)
    mix_col.inputs[7].default_value = (0.068, 0.078, 0.095, 1.0)
    nt.links.new(tex_img.outputs["Color"], mix_col.inputs[0])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.28
    mr.inputs["To Max"].default_value = 0.05
    nt.links.new(tex_img.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    mc = nt.nodes.new("ShaderNodeMapRange")
    mc.inputs["To Min"].default_value = 0.06
    mc.inputs["To Max"].default_value = 0.80
    nt.links.new(tex_img.outputs["Color"], mc.inputs["Value"])
    nt.links.new(mc.outputs["Result"], bsdf.inputs["Coat Weight"])

    bump_e = nt.nodes.new("ShaderNodeBump")
    bump_e.invert = True
    bump_e.inputs["Strength"].default_value = 0.28
    bump_e.inputs["Distance"].default_value = 0.00022
    nt.links.new(tex_img.outputs["Color"], bump_e.inputs["Height"])
    nt.links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])
    mats["lid_back"] = m

    # 3. Jet-Black Clutch / Keyboard Well / Hinge Barrel
    m, nt, bsdf, _ = new_mat("JetBlack_Clutch")
    bsdf.inputs["Base Color"].default_value = (0.014, 0.016, 0.020, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.48
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Specular IOR Level"].default_value = 0.45
    mats["clutch"] = m

    # 4. Satin C360 Brass Weighted Base Plinth
    m, nt, bsdf, _ = new_mat("SatinBrass_Base")
    bsdf.inputs["Base Color"].default_value = (0.54, 0.40, 0.18, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.95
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
    bsdf.inputs["Emission Color"].default_value = (0.24, 0.84, 1.00, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.95
    mats["diffuser"] = m

    # 6. Matte-Black PBT Keycaps (XDA profile)
    m, nt, bsdf, _ = new_mat("MatteBlack_PBT")
    bsdf.inputs["Base Color"].default_value = (0.011, 0.012, 0.016, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.56
    bsdf.inputs["Specular IOR Level"].default_value = 0.24
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2600.0
    ns.inputs["Detail"].default_value = 8.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.065
    bm.inputs["Distance"].default_value = 0.00006
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["pbt"] = m

    # 7. Per-Key Backlit Glow Ring
    m, nt, bsdf, _ = new_mat("Key_Backlight")
    bsdf.inputs["Base Color"].default_value = (0.75, 0.94, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = (0.56, 0.92, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 6.2
    mats["key_glow"] = m

    # 8. Matte-Black Elastomer / Silicone (Feet, Display Gasket, Corner Landing Bumpers)
    m, nt, bsdf, _ = new_mat("Silicone_Black")
    bsdf.inputs["Base Color"].default_value = (0.014, 0.015, 0.018, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.72
    bsdf.inputs["Specular IOR Level"].default_value = 0.24
    mats["silicone"] = m

    # 9. Glossy Black Edge-to-Edge Cover Glass
    m, nt, bsdf, _ = new_mat("Display_BlackGlass")
    bsdf.inputs["Base Color"].default_value = (0.002, 0.003, 0.004, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.48
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    bsdf.inputs["Coat Weight"].default_value = 0.40
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    mats["black_glass"] = m

    # 10. Emissive 3.0" 16:10 AMOLED Surface
    m, nt, bsdf, _ = new_mat("AMOLED_Screen")
    bsdf.inputs["Base Color"].default_value = (0.001, 0.001, 0.002, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Specular IOR Level"].default_value = 0.16
    bsdf.inputs["Coat Weight"].default_value = 0.28
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(amoled_png)
    tex.image = img
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.2
    mats["amoled"] = m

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

    # 14. Acoustic Grille Interior Dark Mesh
    m, nt, bsdf, _ = new_mat("Acoustic_Dark")
    bsdf.inputs["Base Color"].default_value = (0.004, 0.005, 0.007, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.08
    mats["acoustic_dark"] = m

    # 15. Matte Dark Graphite Desk Plane
    m, nt, bsdf, _ = new_mat("Desk_Graphite")
    bsdf.inputs["Base Color"].default_value = (0.006, 0.007, 0.0095, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.66
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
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
def rounded_rect_2d(x0, x1, y0, y1, r_fl, r_fr, r_rr, r_rl, seg=8):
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


def create_mesh_obj(name, bm, mat, parent=None, smooth_angle_deg=35.0):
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


def build_lofted_rounded_slab(name, rings_spec, mat, parent=None, seg=8, smooth_angle_deg=42.0):
    bm = bmesh.new()
    rings = []
    for x0, x1, y0, y1, rfl, rfr, rrr, rrl, z_spec in rings_spec:
        pts2d = rounded_rect_2d(x0, x1, y0, y1, rfl, rfr, rrr, rrl, seg=seg)
        rv = []
        for x, y in pts2d:
            z = z_spec(x, y) if callable(z_spec) else z_spec
            rv.append(bm.verts.new((mm(x), mm(y), mm(z))))
        rings.append(rv)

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


def make_stadium_prism(name, w_mm, h_mm, depth_mm, axis="Y"):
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


def build_cylinder(name, center_mm, radius_mm, length_mm, axis, mat, parent, segs=32):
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


def build_usbc_port(name, center_mm, facing_sign, mats, parent):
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


def build_macbook_feet(prefix, positions_xy, mats, parent):
    for idx, (fx, fy) in enumerate(positions_xy):
        build_cylinder(f"{prefix}_Foot_{idx}", (fx, fy, 0.52), 4.0, 1.04, "Z", mats["silicone"], parent, segs=28)
        build_cylinder(f"{prefix}_FootRing_{idx}", (fx, fy, 0.95), 4.35, 0.5, "Z", mats["clutch"], parent, segs=28)


def build_xda_keycap(name, cx_mm, cy_mm, z_base_mm, mats, parent, homing=False):
    """
    Authentic sculpted XDA PBT keycap (18.1 x 18.1 mm base, 8.60 mm tall):
    With z_base_mm = 19.60 mm -> outer rim top at Z = 28.20 mm, spherical dish center at Z = 27.66 mm
    (matching MediumRightHand fingertip contact height 27.66 mm!).
    """
    bm = bmesh.new()
    stations = [
        (9.05, 1.4, 0.00),
        (9.00, 1.45, 0.45),
        (8.45, 1.65, 3.20),
        (7.70, 1.95, 6.40),
        (7.20, 2.20, 8.05),
        (6.85, 2.30, 8.52),
        (6.35, 2.15, 8.60),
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

    # Spherical dish top (depressed 0.54 mm to 27.66 mm exact)
    dish_rings = [
        (4.3, 1.5, 8.34),
        (2.0, 0.7, 8.12),
    ]
    prev_ring = rings[-1]
    for hs, cr, dz in dish_rings:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rv = [bm.verts.new((mm(cx_mm + x), mm(cy_mm + y), mm(z_base_mm + dz))) for x, y in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], rv[ni], rv[i]))
        prev_ring = rv

    v_center = bm.verts.new((mm(cx_mm), mm(cy_mm), mm(z_base_mm + 8.06)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], v_center))

    create_mesh_obj(name, bm, mats["pbt"], parent=parent, smooth_angle_deg=48.0)

    if homing:
        bm_h = bmesh.new()
        bmesh.ops.create_cube(bm_h, size=1.0)
        bmesh.ops.scale(bm_h, vec=(mm(4.2), mm(0.55), mm(0.28)), verts=bm_h.verts)
        bmesh.ops.translate(bm_h, vec=(mm(cx_mm), mm(cy_mm - 3.6), mm(z_base_mm + 8.26)), verts=bm_h.verts)
        create_mesh_obj(f"{name}_Homing", bm_h, mats["pbt"], parent=parent, smooth_angle_deg=30.0)


# ---------------------------------------------------------------------------
# Assembly 1: OwO Pad (Front Detachable Keyboard Deck — 78 x 45 x 20 mm)
# ---------------------------------------------------------------------------
def build_owo_pad(mats: dict):
    pad_root = bpy.data.objects.new("OwO_Pad_Root", None)
    bpy.context.collection.objects.link(pad_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = -PAD_D, 0.0

    # 1. Circular MacBook silicone feet (Z = 0.0 -> 1.0)
    build_macbook_feet(
        "Pad",
        [(-28.0, -36.5), (28.0, -36.5), (-28.0, -8.5), (28.0, -8.5)],
        mats,
        pad_root,
    )

    # 2. Satin-Brass Weighted Base (Z = 1.0 -> 4.4)
    brass_rings = [
        (x0 + 2.8, x1 - 2.8, y0 + 2.8, y1 - 1.2, 4.2, 4.2, 0.8, 0.8, Z_FEET_TOP),
        (x0 + 1.8, x1 - 1.8, y0 + 1.8, y1 - 0.7, 4.8, 4.8, 0.9, 0.9, 1.55),
        (x0 + 0.9, x1 - 0.9, y0 + 0.9, y1 - 0.35, 5.4, 5.4, 0.95, 0.95, 2.65),
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.2, 5.65, 5.65, 1.0, 1.0, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("Pad_WeightedBase", brass_rings, mats["brass"], parent=pad_root, seg=10)

    # 3. Smoky PC RGB Diffuser Rim (Z = 4.4 -> 6.6)
    diff_rings = [
        (x0 + 0.50, x1 - 0.50, y0 + 0.50, y1 - 0.25, 5.65, 5.65, 1.0, 1.0, Z_BRASS_TOP - 0.02),
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.20, 5.72, 5.72, 1.0, 1.0, Z_BRASS_TOP + 0.35),
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.20, 5.72, 5.72, 1.0, 1.0, Z_DIFF_TOP - 0.35),
        (x0 + 0.50, x1 - 0.50, y0 + 0.50, y1 - 0.25, 5.65, 5.65, 1.0, 1.0, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("Pad_DiffuserRim", diff_rings, mats["diffuser"], parent=pad_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Top Shell (Z = 6.6 -> 20.0)
    shell_rings = [
        (x0 + 0.45, x1 - 0.45, y0 + 0.45, y1 - 0.15, 5.65, 5.65, 1.0, 1.0, Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.05, PAD_R_FRONT, PAD_R_FRONT, PAD_R_REAR, PAD_R_REAR, Z_DIFF_TOP + 0.55),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.05, PAD_R_FRONT, PAD_R_FRONT, PAD_R_REAR, PAD_R_REAR, PAD_H - 0.60),
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.45, 5.55, 5.55, 0.85, 0.85, PAD_H),
    ]
    pad_shell = build_lofted_rounded_slab("Pad_AluShell", shell_rings, mats["alu"], parent=pad_root, seg=10, smooth_angle_deg=None)

    # (a) Crisp recessed keyboard well (floor at Z = 18.8 mm so proud 28.2 mm XDA caps breathe!)
    well_cut = build_lofted_rounded_slab(
        "Cutter_Well",
        [
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 2.2, 2.2, 2.2, 2.2, 18.80),
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 2.2, 2.2, 2.2, 2.2, 19.65),
            (-WELL_W / 2 - 0.35, WELL_W / 2 + 0.35, WELL_Y_CENTER - WELL_D / 2 - 0.35, WELL_Y_CENTER + WELL_D / 2 + 0.35, 2.5, 2.5, 2.5, 2.5, 20.20),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(pad_shell, well_cut)

    # (b) Iconic MacBook Pro front-center thumb-scoop notch at Y = -45.0 mm
    scoop = make_stadium_prism("Cutter_ThumbScoop", 18.0, 3.4, 5.0, axis="Y")
    scoop.location = (0.0, mm(y0 + 0.6), mm(19.95))
    apply_boolean_diff(pad_shell, scoop)

    # (c) Rear standalone USB-C cutout + pogo pocket + N52 magnet counterbores at Y = 0.0
    usbc_cut = make_stadium_prism("Cutter_PadUSBC", 9.2, 3.4, 7.0, axis="Y")
    usbc_cut.location = (mm(PAD_USBC_X), mm(y1 - 1.5), mm(POGO_Z))
    apply_boolean_diff(pad_shell, usbc_cut)

    pogo_cut = make_stadium_prism("Cutter_PadPogo", 13.4, 4.8, 3.5, axis="Y")
    pogo_cut.location = (0.0, mm(y1 - 0.8), mm(POGO_Z))
    apply_boolean_diff(pad_shell, pogo_cut)

    for sgn, tag in ((-1, "L"), (1, "R")):
        mc = build_cylinder(f"Cutter_PadMag_{tag}", (sgn * MAG_X, y1 - 0.8, POGO_Z), MAG_DIA / 2 + 0.15, 3.0, "Y", None, None, segs=28)
        apply_boolean_diff(pad_shell, mc)

    es_pad = pad_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_pad.split_angle = math.radians(34.0)
    es_pad.use_edge_angle = True

    # 5. Jet-Black Keyboard Well Floor Liner
    build_lofted_rounded_slab(
        "Pad_WellFloor",
        [
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 2.1, 2.1, 2.1, 2.1, 18.75),
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 2.1, 2.1, 2.1, 2.1, 18.92),
        ],
        mats["clutch"],
        parent=pad_root,
        seg=8,
    )

    # 6. 3x Proud Standard Full-Height MX XDA Keycaps (top rim Z = 28.20 mm!) + Backlight Glow
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        bm_sw = bmesh.new()
        bmesh.ops.create_cube(bm_sw, size=1.0)
        bmesh.ops.scale(bm_sw, vec=(mm(13.8), mm(13.8), mm(1.8)), verts=bm_sw.verts)
        bmesh.ops.translate(bm_sw, vec=(mm(kx), mm(WELL_Y_CENTER), mm(19.65)), verts=bm_sw.verts)
        create_mesh_obj(f"Pad_Switch_{idx}", bm_sw, mats["clutch"], parent=pad_root, smooth_angle_deg=30.0)

        glow_rings = [
            (kx - 8.45, kx + 8.45, WELL_Y_CENTER - 8.45, WELL_Y_CENTER + 8.45, 1.4, 1.4, 1.4, 1.4, 18.94),
            (kx - 8.45, kx + 8.45, WELL_Y_CENTER - 8.45, WELL_Y_CENTER + 8.45, 1.4, 1.4, 1.4, 1.4, 19.48),
        ]
        build_lofted_rounded_slab(f"Pad_KeyGlow_{idx}", glow_rings, mats["key_glow"], parent=pad_root, seg=6)

        build_xda_keycap(f"Pad_Keycap_{idx}", kx, WELL_Y_CENTER, KEY_BASE_Z, mats, pad_root, homing=(idx == 1))

    # 7. Subtle Flush-Corner Matte-Black Elastomer Landing Bumpers (Z = 19.6 -> 30.0 mm)
    # Wall-hugging stealth elastomer corner cushions cleanly inset onto the outer front corners:
    # radii strictly <= 0.45 * min(W, D) for guaranteed clean non-self-intersecting manifold geometry!
    for sgn, tag in ((-1, "L"), (1, "R")):
        if sgn < 0:
            bx0, bx1 = -BUMPER_X0_OUT + 0.45, -BUMPER_X0_OUT + BUMPER_W + 0.20
            r_fl, r_fr, r_rr, r_rl = 1.95, 1.00, 1.00, 1.00
        else:
            bx0, bx1 = BUMPER_X0_OUT - BUMPER_W - 0.20, BUMPER_X0_OUT - 0.45
            r_fl, r_fr, r_rr, r_rl = 1.00, 1.95, 1.00, 1.00
        by0, by1 = BUMPER_Y0_OUT + 0.45, BUMPER_Y0_OUT + BUMPER_D + 0.15
        bump_rings = [
            (bx0 + 0.00, bx1 - 0.00, by0 + 0.00, by1 - 0.00, r_fl,        r_fr,        r_rr, r_rl, PAD_H - 0.35),
            (bx0 + 0.05, bx1 - 0.05, by0 + 0.05, by1 - 0.05, r_fl - 0.05, r_fr - 0.05, 0.95, 0.95, PAD_H + 0.50),
            (bx0 + 0.25, bx1 - 0.25, by0 + 0.25, by1 - 0.25, r_fl - 0.25, r_fr - 0.25, 0.85, 0.85, BUMPER_TOP_Z - 0.45),
            (bx0 + 0.50, bx1 - 0.50, by0 + 0.50, by1 - 0.50, r_fl - 0.45, r_fr - 0.45, 0.70, 0.70, BUMPER_TOP_Z),
        ]
        build_lofted_rounded_slab(f"Pad_CornerBumper_{tag}", bump_rings, mats["silicone"], parent=pad_root, seg=8)

    # 8. Rear Mating Hardware on OwO Pad (Y = 0.0 mm face)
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
# Assembly 2: OwO Terminal (Stepped 30 mm Acoustic Spine + Folding 6.5 mm Lid)
# ---------------------------------------------------------------------------
def build_owo_terminal(mats: dict):
    term_root = bpy.data.objects.new("OwO_Terminal_Root", None)
    bpy.context.collection.objects.link(term_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = 0.0, TERM_D

    # 1. Circular MacBook silicone feet (Z = 0.0 -> 1.0 mm)
    build_macbook_feet(
        "Term",
        [(-28.0, 11.0), (28.0, 11.0), (-28.0, 69.0), (28.0, 69.0)],
        mats,
        term_root,
    )

    # 2. Satin-Brass Weighted Base (exact continuous alignment with Pad: Z = 1.0 -> 4.4 mm)
    brass_rings = [
        (x0 + 2.8, x1 - 2.8, y0 + 1.2, y1 - 2.8, 0.8, 0.8, 4.2, 4.2, Z_FEET_TOP),
        (x0 + 1.8, x1 - 1.8, y0 + 0.7, y1 - 1.8, 0.9, 0.9, 4.8, 4.8, 1.55),
        (x0 + 0.9, x1 - 0.9, y0 + 0.35, y1 - 0.9, 0.95, 0.95, 5.4, 5.4, 2.65),
        (x0 + 0.55, x1 - 0.55, y0 + 0.2, y1 - 0.55, 1.0, 1.0, 5.65, 5.65, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("Term_WeightedBase", brass_rings, mats["brass"], parent=term_root, seg=10)

    # 3. Smoky Translucent Polycarbonate RGB Diffuser Rim (Z = 4.4 -> 6.6 mm)
    diff_rings = [
        (x0 + 0.50, x1 - 0.50, y0 + 0.25, y1 - 0.50, 1.0, 1.0, 5.65, 5.65, Z_BRASS_TOP - 0.02),
        (x0 + 0.42, x1 - 0.42, y0 + 0.20, y1 - 0.42, 1.0, 1.0, 5.72, 5.72, Z_BRASS_TOP + 0.35),
        (x0 + 0.42, x1 - 0.42, y0 + 0.20, y1 - 0.42, 1.0, 1.0, 5.72, 5.72, Z_DIFF_TOP - 0.35),
        (x0 + 0.50, x1 - 0.50, y0 + 0.25, y1 - 0.50, 1.0, 1.0, 5.65, 5.65, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("Term_DiffuserRim", diff_rings, mats["diffuser"], parent=term_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Stepped 30.0 mm Acoustic Spine Shell!
    # Clean architectural PowerBook / Teenage Engineering deck:
    #   - Lower dock zone (Z = 6.6 -> 20.0): flush at Y = 0.0 with OwO Pad (R1.0 front corners)
    #   - Crisp subtle 0.8 mm setback chamfer at Z = 20.0, then clean vertical/slight-chamfered rise to Z = 30.0!
    #   - Top acoustic deck (Z = 30.0 mm): flat crisp 0.7 mm machined top bevel, R6.0 rear corners, R2.2 front spine corners.
    spine_rings = [
        (x0 + 0.45, x1 - 0.45, y0 + 0.15, y1 - 0.45, 1.0, 1.0, 5.65, 5.65, Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.05, y1 - 0.00, TERM_R_FRONT, TERM_R_FRONT, TERM_R_REAR, TERM_R_REAR, Z_DIFF_TOP + 0.55),
        (x0 + 0.00, x1 - 0.00, y0 + 0.05, y1 - 0.00, TERM_R_FRONT, TERM_R_FRONT, TERM_R_REAR, TERM_R_REAR, TERM_H_SEAM - 0.25),
        # Crisp architectural setback crease at Z = 20.0 mm (reads unmistakably as a stepped audio spine!)
        (x0 + 0.00, x1 - 0.00, y0 + 0.65, y1 - 0.00, 1.35, 1.35, TERM_R_REAR, TERM_R_REAR, TERM_H_SEAM + 0.45),
        (x0 + 0.00, x1 - 0.00, y0 + 0.65, y1 - 0.00, 1.35, 1.35, TERM_R_REAR, TERM_R_REAR, TERM_H_SPINE - 0.75),
        (x0 + 0.65, x1 - 0.65, y0 + 1.30, y1 - 0.65, 1.15, 1.15, 5.45, 5.45, TERM_H_SPINE),
    ]
    term_shell = build_lofted_rounded_slab("Term_AluShell", spine_rings, mats["alu"], parent=term_root, seg=10, smooth_angle_deg=None)

    # Boolean cutouts on Terminal rear acoustic spine:
    # (a) Front pogo header & magnet counterbores at Y = 0.0, Z = 12.2
    fpogo_cut = make_stadium_prism("Cutter_TermPogo", 13.4, 4.8, 3.5, axis="Y")
    fpogo_cut.location = (0.0, mm(0.8), mm(POGO_Z))
    apply_boolean_diff(term_shell, fpogo_cut)

    for sgn, tag in ((-1, "L"), (1, "R")):
        mc = build_cylinder(f"Cutter_TermMag_{tag}", (sgn * MAG_X, 0.8, POGO_Z), MAG_DIA / 2 + 0.15, 3.0, "Y", None, None, segs=28)
        apply_boolean_diff(term_shell, mc)

    # (b) 2x Recessed Rear USB-C Ports (Host Upstream + Hub Port 1 Downstream, X = ±22.5, Z = 13.0)
    for sgn, tag in ((-1, "Host"), (1, "HubP1")):
        uc = make_stadium_prism(f"Cutter_RearUSBC_{tag}", 9.2, 3.4, 7.0, axis="Y")
        uc.location = (mm(sgn * 22.5), mm(y1 - 1.5), mm(13.0))
        apply_boolean_diff(term_shell, uc)

    # (c) Rear Passive-Radiator / Acoustic Relief Stadium Slots (9 CNC slots centered at rear wall)
    for si in range(9):
        sz = 10.0 + si * 1.75
        slot = make_stadium_prism(f"Cutter_RearSlot_{si}", 26.0, 0.90, 5.5, axis="Y")
        slot.location = (0.0, mm(y1 - 1.2), mm(sz))
        apply_boolean_diff(term_shell, slot)

    es_term = term_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_term.split_angle = math.radians(34.0)
    es_term.use_edge_angle = True

    # Dark acoustic backing plate behind rear slots
    bm_ab = bmesh.new()
    bmesh.ops.create_cube(bm_ab, size=1.0)
    bmesh.ops.scale(bm_ab, vec=(mm(29.0), mm(1.2), mm(18.0)), verts=bm_ab.verts)
    bmesh.ops.translate(bm_ab, vec=(0.0, mm(y1 - 2.6), mm(17.0)), verts=bm_ab.verts)
    create_mesh_obj("Term_RearAcousticBack", bm_ab, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=30.0)

    # 5. Front Magnetic Pogo Dock Hardware (Y = 0.0 mm seam — hidden when docked, real CAD detail)
    fp_ins = make_stadium_prism("Term_PogoInsulator", 13.0, 4.4, 1.8, axis="Y")
    fp_ins.location = (0.0, mm(0.75), mm(POGO_Z))
    fp_ins.data.materials.append(mats["clutch"])
    fp_ins.parent = term_root

    for pi in range(4):
        px = (pi - 1.5) * POGO_PITCH
        build_cylinder(f"Term_PogoBarrel_{pi}", (px, -0.25, POGO_Z), 0.50, 0.8, "Y", mats["gold"], term_root, segs=18)

    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"Term_Magnet_{tag}", (sgn * MAG_X, 0.45, POGO_Z), MAG_DIA / 2.0, 0.90, "Y", mats["nickel"], term_root, segs=32)

    # Rear USB-C Ports
    build_usbc_port("Term_USBC_Host", Vector((-22.5, y1, 13.0)), facing_sign=+1.0, mats=mats, parent=term_root)
    build_usbc_port("Term_USBC_HubP1", Vector((+22.5, y1, 13.0)), facing_sign=+1.0, mats=mats, parent=term_root)

    # 6. Signature Stepped Acoustic Deck Micro-Perforated Top-Firing Speaker Grille!
    # Teenage Engineering x MacBook Pro precision staggered micro-drilled array on the Z = 30.0 mm deck
    # Positioned behind the hinge (Y in [16.5, 67.5], X in [-29.0, +29.0]) — prominently visible in BOTH open & closed views!
    bm_holes = bmesh.new()
    # Concentric-clipped rounded-rectangle precision array (46 x 46 mm acoustic projection zone + flanking aesthetic holes)
    gx_min, gx_max = -29.0, 29.0
    gy_min, gy_max = 17.5, 67.5
    dx, dy = 1.95, 1.72
    row_idx = 0
    hy = gy_min
    while hy <= gy_max + 1e-6:
        x_off = (dx * 0.5) if (row_idx % 2 == 1) else 0.0
        hx = gx_min + x_off
        while hx <= gx_max + 1e-6:
            # Rounded-corner clip (R = 8.0 mm) for refined studio audio deck silhouette
            cx_lim = gx_max - 8.0
            cy_mid = (gy_min + gy_max) * 0.5
            cy_lim = (gy_max - gy_min) * 0.5 - 8.0
            qx = max(abs(hx) - cx_lim, 0.0)
            qy = max(abs(hy - cy_mid) - cy_lim, 0.0)
            if math.hypot(qx, qy) <= 8.0:
                res = bmesh.ops.create_cone(
                    bm_holes,
                    cap_ends=True,
                    cap_tris=False,
                    segments=12,
                    radius1=mm(0.46),
                    radius2=mm(0.46),
                    depth=mm(0.16),
                )
                bmesh.ops.translate(bm_holes, vec=(mm(hx), mm(hy), mm(TERM_H_SPINE - 0.02)), verts=res["verts"])
            hx += dx
        hy += dy
        row_idx += 1
    create_mesh_obj("Term_AcousticSpineGrille", bm_holes, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=35.0)

    # Subtle machined accent groove framing the micro-perforated grille (0.35 mm hairline dark anodized reveal)
    # Gives an unmistakable Teenage Engineering / Leica acoustic deck polish under grazing light!
    bm_frame = bmesh.new()
    outer_f = rounded_rect_2d(-31.8, 31.8, 14.8, 70.2, 10.2, 10.2, 10.2, 10.2, seg=10)
    inner_f = rounded_rect_2d(-31.1, 31.1, 15.5, 69.5, 9.6, 9.6, 9.6, 9.6, seg=10)
    nf = len(outer_f)
    vo = [bm_frame.verts.new((mm(x), mm(y), mm(TERM_H_SPINE + 0.025))) for x, y in outer_f]
    vi = [bm_frame.verts.new((mm(x), mm(y), mm(TERM_H_SPINE + 0.025))) for x, y in inner_f]
    for i in range(nf):
        ni = (i + 1) % nf
        bm_frame.faces.new((vo[i], vo[ni], vi[ni], vi[i]))
    create_mesh_obj("Term_GrilleHairline", bm_frame, mats["clutch"], parent=term_root, smooth_angle_deg=35.0)

    # 7. Precision Clamshell Hinge Clutch Saddle & Cylindrical Barrel at (Y = +0.75, Z = 33.25)
    # Fixed dark anodized central clutch yoke rising cleanly from the Z = 30.0 mm front shoulder
    saddle_rings = [
        (-HINGE_CLUTCH_W / 2 - 0.4, HINGE_CLUTCH_W / 2 + 0.4, 0.85, 5.20, 0.9, 0.9, 1.2, 1.2, TERM_H_SPINE - 0.25),
        (-HINGE_CLUTCH_W / 2,       HINGE_CLUTCH_W / 2,       0.85, 4.90, 0.8, 0.8, 1.0, 1.0, TERM_H_SPINE + 1.40),
        (-HINGE_CLUTCH_W / 2,       HINGE_CLUTCH_W / 2,       0.60, 4.10, 0.7, 0.7, 0.8, 0.8, HINGE_Z),
    ]
    build_lofted_rounded_slab("Term_HingeSaddle", saddle_rings, mats["clutch"], parent=term_root, seg=6)

    # Cylindrical jet-black hinge clutch barrel centered on exact kinematic pivot (Y = HINGE_Y, Z = HINGE_Z)
    build_cylinder("Term_HingeBarrel", (0.0, HINGE_Y, HINGE_Z), LID_KNUCKLE_R - 0.05, HINGE_CLUTCH_W, "X", mats["clutch"], term_root, segs=40)
    # Precision satin-machined end-rings between central barrel & lid cheeks
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(
            f"Term_HingeRing_{tag}",
            (sgn * (HINGE_CLUTCH_W / 2.0 + 0.25), HINGE_Y, HINGE_Z),
            LID_KNUCKLE_R - 0.20,
            0.40,
            "X",
            mats["steel"],
            term_root,
            segs=32,
        )

    # 8. Slim 6.5 mm CNC Aluminum Folding Display Lid (78.0 W x 49.0 H x 6.5 mm THIN!)
    # Local lid coordinate frame centered right on hinge pivot (0, HINGE_Y, HINGE_Z):
    #   +X_local = right (X in [-39.0, +39.0])
    #   +Y_local = along lid height u in [-3.25, +45.75] (49.0 mm exact!)
    #   +Z_local = front glass normal w in [-3.25, +3.25] (+3.25 = front glass face, -3.25 = rear alu back)
    # Rotation around X by alpha = (180° - open_angle_deg):
    #   - open_angle_deg = 0° (CLOSED): alpha = 180° -> +Y_local -> -Y (front), +Z_local -> -Z (glass down at Z=30.0!)
    #   - open_angle_deg = 110° (OPEN): alpha = 70°  -> +Y_local -> (0, +cos70, +sin70) (20° recline), +Z_local -> (0, -sin70, +cos70)
    lid_root = bpy.data.objects.new("Term_Lid_Root", None)
    bpy.context.collection.objects.link(lid_root)
    lid_root.parent = term_root
    lid_root.location = Vector((0.0, mm(HINGE_Y), mm(HINGE_Z)))

    lx0, lx1 = -LID_W / 2.0, +LID_W / 2.0
    u_bot, u_top = -LID_KNUCKLE_R, LID_H - LID_KNUCKLE_R   # -3.25 -> +45.75 (49.0 mm exact!)
    w_back, w_front = -LID_KNUCKLE_R, +LID_KNUCKLE_R       # -3.25 -> +3.25 (6.5 mm exact!)

    # (a) CNC Space Black Aluminum Lid Unibody Shell with sleek 6.5 mm bevels
    lid_rings = [
        (lx0 + 0.55, lx1 - 0.55, u_bot + 0.55, u_top - 0.55, 2.2, 2.2, 4.6, 4.6, w_back),
        (lx0 + 0.00, lx1 - 0.00, u_bot + 0.00, u_top - 0.00, 2.6, 2.6, 5.2, 5.2, w_back + 0.55),
        (lx0 + 0.00, lx1 - 0.00, u_bot + 0.00, u_top - 0.00, 2.6, 2.6, 5.2, 5.2, w_front - 0.50),
        (lx0 + 0.40, lx1 - 0.40, u_bot + 0.40, u_top - 0.40, 2.2, 2.2, 4.8, 4.8, w_front),
    ]
    lid_shell = build_lofted_rounded_slab("Term_Lid_AluShell", lid_rings, mats["alu"], parent=lid_root, seg=10, smooth_angle_deg=None)

    # Clean MacBook-style clutch cutout in the bottom center of the lid so lid cheeks wrap the central hinge barrel!
    clutch_notch = build_lofted_rounded_slab(
        "Cutter_LidClutchNotch",
        [
            (-HINGE_CLUTCH_W / 2 - 0.55, HINGE_CLUTCH_W / 2 + 0.55, u_bot - 1.0, 2.2, 0.5, 0.5, 1.0, 1.0, w_back - 1.0),
            (-HINGE_CLUTCH_W / 2 - 0.55, HINGE_CLUTCH_W / 2 + 0.55, u_bot - 1.0, 2.2, 0.5, 0.5, 1.0, 1.0, w_front + 1.0),
        ],
        None,
        parent=None,
        seg=6,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(lid_shell, clutch_notch)

    es_lid = lid_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_lid.split_angle = math.radians(34.0)
    es_lid.use_edge_angle = True

    # (b) Subtle Rear Lid Debossed 'OwO' Emblem Plane flush on outer back (w = -3.265 mm, facing -Z_local)
    bm_em = bmesh.new()
    ew, eh = 19.0, 9.5
    eu_c = 22.0
    # Oriented upright when viewed from front-3/4 closed (top of lid = u_top = front of desk!)
    # Wait: when CLOSED (alpha = 180°), +Y_local points -Y (toward viewer), -Z_local points +Z (up)!
    # Looking from front-left (-Y toward +Y): viewer's left is -X, viewer's right is +X, viewer's top is +Y (u_bot!), viewer's bottom is -Y (u_top!).
    # So for upright reading when CLOSED (like modern MacBook lid viewed from front, or upright when OPEN viewed from behind):
    # Wait: on a real MacBook Pro, the Apple logo is upright when OPEN (viewed from behind) — upside down when closed facing user,
    # OR for our desktop companion hero closed render, "OwO" is horizontally symmetric AND vertically nearly symmetric except 'w'!
    # Let's orient 'OwO' upright when OPEN from behind (+X = left, -X = right, +u = top) — classic MacBook Pro orientation!
    # Wait: in 02-folded-closed.png (viewed from front-left), if 'OwO' is upright when viewed from front-left (reading left-to-right -X -> +X, top toward hinge u_bot),
    # it will read cleanly as "OwO" instead of "OMO"! Let's orient it so it reads crisp "OwO" in 02-folded-closed.png!
    # From front (-Y looking toward +Y): left = -X, right = +X, bottom = u_top (-Y), top = u_bot (+Y)!
    v_bl = bm_em.verts.new((mm(-ew / 2), mm(eu_c + eh / 2), mm(w_back - 0.015)))
    v_br = bm_em.verts.new((mm(+ew / 2), mm(eu_c + eh / 2), mm(w_back - 0.015)))
    v_tr = bm_em.verts.new((mm(+ew / 2), mm(eu_c - eh / 2), mm(w_back - 0.015)))
    v_tl = bm_em.verts.new((mm(-ew / 2), mm(eu_c - eh / 2), mm(w_back - 0.015)))
    f_em = bm_em.faces.new((v_bl, v_br, v_tr, v_tl))
    uv_layer = bm_em.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_em.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv_co
    create_mesh_obj("Term_Lid_BackEmblem", bm_em, mats["lid_back"], parent=lid_root, smooth_angle_deg=None)

    # (c) Ultra-thin Matte-Black Elastomer Display Gasket Ring (flush around glass bezel)
    gask_rings = [
        (lx0 + 1.05, lx1 - 1.05, 0.45, u_top - 1.05, 1.6, 1.6, 4.2, 4.2, w_front - 0.12),
        (lx0 + 1.05, lx1 - 1.05, 0.45, u_top - 1.05, 1.6, 1.6, 4.2, 4.2, w_front + 0.14),
    ]
    build_lofted_rounded_slab("Term_Lid_Gasket", gask_rings, mats["silicone"], parent=lid_root, seg=10)

    # (d) Edge-to-Edge Flush Glossy Black Display Cover Glass (74.9 x 43.4 mm)
    glass_rings = [
        (lx0 + 1.55, lx1 - 1.55, 0.85, u_top - 1.50, 1.4, 1.4, 3.7, 3.7, w_front + 0.00),
        (lx0 + 1.55, lx1 - 1.55, 0.85, u_top - 1.50, 1.4, 1.4, 3.7, 3.7, w_front + 0.22),
        (lx0 + 1.75, lx1 - 1.75, 1.05, u_top - 1.70, 1.3, 1.3, 3.5, 3.5, w_front + 0.26),
    ]
    build_lofted_rounded_slab("Term_Lid_CoverGlass", glass_rings, mats["black_glass"], parent=lid_root, seg=10)

    # (e) Exact 64.6 x 40.4 mm 3.0" 16:10 Emissive AMOLED Active Area!
    bm_sc = bmesh.new()
    aw, ah = AMOLED_W, AMOLED_H
    v0 = bm_sc.verts.new((mm(-aw / 2), mm(AMOLED_U_CENTER - ah / 2), mm(w_front + 0.29)))
    v1 = bm_sc.verts.new((mm(+aw / 2), mm(AMOLED_U_CENTER - ah / 2), mm(w_front + 0.29)))
    v2 = bm_sc.verts.new((mm(+aw / 2), mm(AMOLED_U_CENTER + ah / 2), mm(w_front + 0.29)))
    v3 = bm_sc.verts.new((mm(-aw / 2), mm(AMOLED_U_CENTER + ah / 2), mm(w_front + 0.29)))
    f_sc = bm_sc.faces.new((v0, v1, v2, v3))
    uv_sc = bm_sc.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_sc.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_sc].uv = uv_co
    amoled_obj = create_mesh_obj("Term_AMOLED_Active", bm_sc, mats["amoled"], parent=lid_root, smooth_angle_deg=None)

    return term_root, lid_root, amoled_obj


def set_lid_angle(lid_root, open_angle_deg: float):
    """
    Set true kinematic clamshell lid opening angle:
      - 0.0°   = FOLDED SHUT flat horizontally over proud 28.2 mm XDA keycaps (Z_bottom = 30.0, Z_top = 36.5)
      - 110.0° = OPEN desktop companion angle (20° ergonomic recline back from vertical)
    """
    alpha_rad = math.radians(180.0 - open_angle_deg)
    lid_root.rotation_euler = Euler((alpha_rad, 0.0, 0.0), "XYZ")


# ---------------------------------------------------------------------------
# Hand Scale Asset Loader & Exact Collision / Contact Verifier
# ---------------------------------------------------------------------------
def load_and_verify_hand(well_y_center_mm: float):
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename="MediumRightHand",
    )
    hand_root = bpy.data.objects["MediumRightHand_Root"]
    hand_root.location = (0.0, mm(well_y_center_mm), 0.0)
    hand_root.rotation_euler = (0.0, 0.0, 0.0)

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    hand_mesh_obj = bpy.data.objects["MediumRightHand_Mesh"]
    eval_obj = hand_mesh_obj.evaluated_get(depsgraph)
    eval_mesh = eval_obj.to_mesh()
    mw = eval_obj.matrix_world

    world_pts = [mw @ v.co for v in eval_mesh.vertices]
    eval_obj.to_mesh_clear()

    # Verify fingertip contact to 3 keycap dish centers (X = ±19.05/0, Y = well_y_center, Z = 27.66 mm)
    key_targets = [
        ("Index (Key 1)", Vector((mm(-KEY_PITCH), mm(well_y_center_mm), mm(27.66)))),
        ("Middle (Key 2)", Vector((0.0, mm(well_y_center_mm), mm(27.66)))),
        ("Ring (Key 3)", Vector((mm(+KEY_PITCH), mm(well_y_center_mm), mm(27.66)))),
    ]
    print("\n=== HAND CONTACT & COLLISION VERIFICATION (v04) ===")
    for label, tgt in key_targets:
        # Closest vertex within 4 mm XY radius of key center
        near = [p for p in world_pts if math.hypot(p.x - tgt.x, p.y - tgt.y) < mm(4.0)]
        min_z_p = min(near, key=lambda p: p.z)
        err_mm = (min_z_p - tgt).length * 1000.0
        dz_mm = (min_z_p.z - tgt.z) * 1000.0
        print(f"  {label}: lowest_pad=({min_z_p.x*1000:.2f}, {min_z_p.y*1000:.2f}, {min_z_p.z*1000:.2f}) mm | dz={dz_mm:+.2f} mm | 3D_err={err_mm:.2f} mm")

    # Collision checks (in mm)
    desk_hits = sum(1 for p in world_pts if p.z < 0.0)
    pad_body_hits = sum(
        1 for p in world_pts
        if abs(p.x) <= mm(W_SHARED / 2.0) and mm(-PAD_D) <= p.y <= 0.0 and p.z < mm(PAD_H)
    )
    spine_hits = sum(
        1 for p in world_pts
        if abs(p.x) <= mm(W_SHARED / 2.0) and p.y >= 0.0 and p.z <= mm(TERM_H_SPINE)
    )
    # Front corner bumper bounding boxes
    bumper_hits = 0
    min_bumper_dist_mm = 999.0
    for sgn in (-1, 1):
        if sgn < 0:
            bx0, bx1 = mm(-BUMPER_X0_OUT), mm(-BUMPER_X0_OUT + BUMPER_W)
        else:
            bx0, bx1 = mm(BUMPER_X0_OUT - BUMPER_W), mm(BUMPER_X0_OUT)
        by0 = mm(BUMPER_Y0_OUT)
        by1 = mm(BUMPER_Y0_OUT + BUMPER_D)
        for p in world_pts:
            if bx0 <= p.x <= bx1 and by0 <= p.y <= by1 and p.z <= mm(BUMPER_TOP_Z):
                bumper_hits += 1
            dx = max(bx0 - p.x, 0.0, p.x - bx1)
            dy = max(by0 - p.y, 0.0, p.y - by1)
            dz = max(0.0, p.z - mm(BUMPER_TOP_Z))
            d_mm = math.sqrt(dx * dx + dy * dy + dz * dz) * 1000.0
            if d_mm < min_bumper_dist_mm:
                min_bumper_dist_mm = d_mm

    max_y_mm = max(p.y for p in world_pts) * 1000.0
    min_z_mm = min(p.z for p in world_pts) * 1000.0
    print(f"  Hand Y_max={max_y_mm:.2f} mm (spine starts at Y=0.0 -> {0.0 - max_y_mm:.2f} mm clear)")
    print(f"  Hand Z_min={min_z_mm:.2f} mm | Desk hits={desk_hits} | Pad hits={pad_body_hits} | Spine hits={spine_hits}")
    print(f"  Corner bumper hits={bumper_hits} | min clearance to corner bumpers={min_bumper_dist_mm:.2f} mm")
    print("===================================================\n")

    return hand_root


def set_hand_visible(hand_root, visible: bool):
    hand_root.hide_render = not visible
    hand_root.hide_viewport = not visible
    for child in hand_root.children_recursive:
        child.hide_render = not visible
        child.hide_viewport = not visible


# ---------------------------------------------------------------------------
# Studio Environment, Lighting & Camera
# ---------------------------------------------------------------------------
def build_studio_environment(mats: dict):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=mm(2000.0))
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

    # 1. Front-Left Key Softbox (clean grazing specular on Space Black chamfers, zero glare on 20° glass!)
    add_area_light("Key_FrontLeft", (-360, -110, 320), (0, 8, 28), 280, 180, 1.50, (0.96, 0.98, 1.00), spread_deg=74.0)

    # 2. Right Fill Softbox (sculpts right bevels & stepped acoustic deck)
    add_area_light("Fill_Right", (360, 70, 260), (0, 10, 26), 300, 180, 0.85, (0.86, 0.93, 1.00), spread_deg=82.0)

    # 3. Overhead-Rear Strip Rim Light (highlights 6.5 mm lid bevel, hinge clutch, & micro-perforated top grille!)
    add_area_light("Rim_TopRear", (0, 240, 295), (0, 34, 42), 360, 58, 2.50, (0.95, 0.98, 1.00), spread_deg=58.0)

    # 4. Low Warm Brass-Accent Rim (wakes up Satin-Brass Weighted Base & peeks under closed lid!)
    add_area_light("Accent_BrassLow", (190, -230, 38), (0, -10, 8), 240, 44, 0.44, (1.00, 0.87, 0.68), spread_deg=68.0)

    # 5. Low Side-Peek Fill (activated specifically for 02-folded-closed.png so proud XDA keycaps & 1.8 mm gap read clearly!)
    add_area_light("SidePeek_Low", (-240, -90, 36), (0, -22, 24), 160, 40, 0.0, (0.92, 0.96, 1.00), spread_deg=60.0)

    # 6. Warm Hand Fill (angled high-left away from 20° AMOLED glass specular cone — ZERO glare & natural skin tones!)
    add_area_light("Hand_WarmKey", (-340, -140, 310), (10, -55, 38), 240, 180, 0.0, (1.00, 0.93, 0.87), spread_deg=68.0)

    return lights


def setup_camera(cam_obj, loc_mm, target_mm, lens_mm=65.0, fstop=16.0):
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

    amoled_png = generate_amoled_texture(os.path.join(TMP_DIR, "amoled_v04_ui.png"))
    emblem_png = generate_lid_emblem_texture(os.path.join(TMP_DIR, "lid_emblem.png"))
    mats = build_materials(amoled_png, emblem_png)

    pad_root = build_owo_pad(mats)
    term_root, lid_root, amoled_obj = build_owo_terminal(mats)
    lights = build_studio_environment(mats)

    hand_root = load_and_verify_hand(WELL_Y_CENTER)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    blend_path = os.path.join(TMP_DIR, "v04_stepped_acoustic_deck_30.blend")

    # ------------------------------------------------------------------
    # VIEW 1: 01-open-docked.png (Hero 3/4 Open at 110°)
    # Shows 3.0" 16:10 AMOLED, 30 mm stepped acoustic spine w/ grille,
    # proud 28.2 mm MX XDA keycaps, brass base & smoky RGB Diffuser Rim!
    # ------------------------------------------------------------------
    set_lid_angle(lid_root, LID_OPEN_DEG)
    set_hand_visible(hand_root, False)
    amoled_obj.hide_render = False
    mats["amoled"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.2
    mats["key_glow"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6.2

    lights["Key_FrontLeft"].data.energy = 1.55
    lights["Fill_Right"].data.energy = 0.88
    lights["Rim_TopRear"].data.energy = 2.65
    lights["Accent_BrassLow"].data.energy = 0.48
    lights["SidePeek_Low"].data.energy = 0.0
    lights["Hand_WarmKey"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(-236.0, -285.0, 178.0),
        target_mm=(0.0, 14.0, 34.0),
        lens_mm=64.0,
        fstop=18.0,
    )
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    scene.render.filepath = os.path.join(OUT_DIR, "01-open-docked.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 2: 02-folded-closed.png (FOLDED SHUT 3/4 View — 36.5 mm total height!)
    # Shows slim 6.5 mm lid folded flat horizontally over proud 28.2 mm MX keycaps
    # with 1.8 mm clearance, front corner elastomer bumper contact, side peek of keys & RGB rim,
    # and the 30 mm rear stepped acoustic deck w/ micro-perforated grille!
    # ------------------------------------------------------------------
    set_lid_angle(lid_root, 0.0)
    set_hand_visible(hand_root, False)
    # Turn AMOLED emission off when lid is folded shut (realistic sleep!)
    mats["amoled"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    # Gentle standby keycap glow makes the proud keycaps & 1.8 mm air gap pop cleanly in the side peek!
    mats["key_glow"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 7.5

    lights["Key_FrontLeft"].data.energy = 1.65
    lights["Fill_Right"].data.energy = 0.92
    lights["Rim_TopRear"].data.energy = 2.85
    lights["Accent_BrassLow"].data.energy = 0.56
    lights["SidePeek_Low"].data.energy = 0.62
    lights["Hand_WarmKey"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(-262.0, -172.0, 88.0),
        target_mm=(0.0, 14.0, 20.0),
        lens_mm=68.0,
        fstop=20.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "02-folded-closed.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 3: 03-hand-scale.png (Elevated 3/4 View w/ MediumRightHand)
    # Index/Middle/Ring fingertips resting cleanly (<0.3 mm, 0 collisions) on proud 28.2 mm XDA keys!
    # ------------------------------------------------------------------
    set_lid_angle(lid_root, LID_OPEN_DEG)
    set_hand_visible(hand_root, True)
    mats["amoled"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.2
    mats["key_glow"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6.2

    lights["Key_FrontLeft"].data.energy = 1.15
    lights["Fill_Right"].data.energy = 0.28
    lights["Rim_TopRear"].data.energy = 2.40
    lights["Accent_BrassLow"].data.energy = 0.36
    lights["SidePeek_Low"].data.energy = 0.0
    lights["Hand_WarmKey"].data.energy = 0.42

    setup_camera(
        cam_obj,
        loc_mm=(-315.0, -310.0, 270.0),
        target_mm=(-2.0, -28.0, 34.0),
        lens_mm=54.0,
        fstop=18.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "03-hand-scale.png")
    bpy.ops.render.render(write_still=True)

    print("ALL 3 RENDERS COMPLETE:", OUT_DIR)


if __name__ == "__main__":
    main()
