"""
OwO Terminal + OwO Pad — Mini 3-Key MacBook Pro Variation v08:
"Elevated Twin-Barrel Hinge Studio (3.2\" 4:3 Pro)"

Blender 5.2 LTS Cycles (Apple Silicon METAL) procedural CAD-grade mockup generator.

Outputs (1280x720 PNG, 56 samples + denoising, AgX - Medium High Contrast):
  1. docs/mockups/mbp-variants/v08-tablet-hinge-2in1-studio/01-open-docked.png
  2. docs/mockups/mbp-variants/v08-tablet-hinge-2in1-studio/02-folded-closed.png
  3. docs/mockups/mbp-variants/v08-tablet-hinge-2in1-studio/03-hand-scale.png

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
OUT_DIR = os.path.join(REPO_ROOT, "docs/mockups/mbp-variants/v08-tablet-hinge-2in1-studio")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-mbp-v08")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Master Millimeter Dimensions (84.0 x 58.0 mm Studio Clamshell Footprint)
# ---------------------------------------------------------------------------
W_SHARED = 84.0            # Shared unibody width (Pad + Terminal + Lid)
PAD_D = 28.0               # Front magnetic detachable OwO Pad: Y in [-28.0, 0.0]
TERM_D = 30.0              # Rear OwO Terminal base: Y in [0.0, +30.0] -> total 58.0 mm!

PAD_H = 20.0               # Front OwO Pad deck height
TERM_H_FRONT = 20.0        # Flush height at magnetic dock seam Y = 0
TERM_H_REAR = 24.0         # Rear acoustic & hinge deck height

PAD_R_FRONT = 5.5
PAD_R_REAR = 1.0
TERM_R_FRONT = 1.0
TERM_R_REAR = 5.5

# Shared vertical base stack (continuous horizon across Pad & Terminal)
Z_FEET_TOP = 1.0           # 1.0 mm desk gap via circular MacBook silicone feet
Z_BRASS_TOP = 4.5          # 3.5 mm visible satin-brass Weighted Base plinth
Z_DIFF_TOP = 6.8           # 2.3 mm smoky polycarbonate cyan/violet RGB Diffuser Rim

# Keyboard well & proud standard MX XDA keycaps on OwO Pad
WELL_W = 59.4              # Leaves crisp 12.3 mm Space Black CNC side shoulders
WELL_D = 20.2              # Y in [-24.1, -3.9] -> 3.9 mm front & rear walls
WELL_Y_CENTER = -14.0      # Exact Key 2 center Y
KEY_PITCH = 19.05
KEY_BASE_Z = 19.60         # XDA keycap (8.60 mm tall) -> top rim Z = 28.20 mm, dish Z = 27.66 mm

# Magnetic Pogo Dock & Pad Rear I/O (at Y = 0.0 seam)
POGO_Z = 12.4
POGO_PITCH = 2.54
MAG_X = 16.5
MAG_DIA = 6.0
PAD_USBC_X = -30.5

# Twin-Barrel Elevated Gooseneck Hinge (Exact 2-Pivot Rigid Kinematics!)
# Pivot A (Lower Barrel, fixed in Terminal rear corners):
HINGE_ARM_X = 35.2         # Left & Right arms at X = ±35.2 mm
PIVOT_A_Y = 24.5
PIVOT_A_Z = 21.5
PIVOT_A_DIA = 6.8
PIVOT_B_DIA = 6.2
ARM_LEN = 13.21            # Exact center-to-center rigid arm length |B - A|
ARM_BOW_MM = 3.2           # Sleek aft C-gooseneck bow (clears lid in closed AND stays inside Y<=30 open!)

# Pose angles (world X rotation of arm & local X rotation of lid relative to arm):
#   OPEN (112° open = 22° recline -> world lid angle = 68.0°):
#     arm_deg = 92.0° -> Pivot B = (24.04, 34.70)
#     lid bottom-front = (21.35, 37.40) -> +13.4 mm above 24 mm deck (+10.8 mm rear bottom)
#   CLOSED (0° flat horizontal -> world lid angle = 180.0°):
#     arm_deg = 58.0° -> Pivot B = (31.50, 32.70)
#     lid glass underside = Z 29.20 (+1.0 mm above 28.20 mm XDA keycaps), top = Z 36.20, Y in [-28, +30]
OPEN_ARM_DEG = 92.0
OPEN_LID_WORLD_DEG = 68.0      # 112° open angle (22° recline)
CLOSED_ARM_DEG = 58.0
CLOSED_LID_WORLD_DEG = 180.0   # 0° flat folded closed

# Razor-Bezel CNC Display Lid (84.0 W x 58.0 H x 7.0 mm THIN)
LID_W = 84.0
LID_H = 58.0
LID_THICK = 7.0
LID_PIVOT_U_OFFSET = 1.5       # Lid bottom edge starts at u = +1.5 mm past Pivot B

# Commanding 3.2" 4:3 Pure-Black OLED Active Area (65.0 x 48.8 mm = 3,172 mm^2, +76.4% vs 2.41")
OLED_W = 65.0
OLED_H = 48.8
OLED_U_CENTER = LID_PIVOT_U_OFFSET + LID_H * 0.5  # Centered on 58.0 mm lid (4.6 mm top/bottom bezels)


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & Crisp Procedural 1600x1200 3.2" 4:3 OLED UI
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
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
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
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "c": ["00000", "00000", "01110", "10000", "10000", "10001", "01110"],
    "d": ["00001", "00001", "01101", "10011", "10001", "10001", "01111"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
    "g": ["00000", "01111", "10001", "10001", "01111", "00001", "01110"],
    "h": ["10000", "10000", "10110", "11001", "10001", "10001", "10001"],
    "i": ["00100", "00000", "01100", "00100", "00100", "00100", "01110"],
    "l": ["01100", "00100", "00100", "00100", "00100", "00100", "01110"],
    "n": ["00000", "00000", "10110", "11001", "10001", "10001", "10001"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    "p": ["00000", "11110", "10001", "10001", "11110", "10000", "10000"],
    "r": ["00000", "00000", "10110", "11001", "10000", "10000", "10000"],
    "s": ["00000", "00000", "01111", "10000", "01110", "00001", "11110"],
    "t": ["00100", "00100", "11110", "00100", "00100", "00101", "00010"],
    "u": ["00000", "00000", "10001", "10001", "10001", "10011", "01101"],
    "w": ["00000", "00000", "10001", "10001", "10101", "10101", "01010"],
    "x": ["00000", "00000", "10001", "01010", "00100", "01010", "10001"],
    "y": ["00000", "00000", "10001", "10001", "01111", "00001", "01110"],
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
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    '"': ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "%": ["11001", "11010", "00100", "00100", "01011", "10011", "00000"],
    "*": ["00000", "00000", "01110", "01110", "01110", "00000", "00000"],  # bullet dot
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def generate_oled_texture(path: str) -> str:
    """Generate a crisp 1600x1200 (4:3) dark-mode OwO Studio OLED UI."""
    W, H = 1600, 1200
    img = np.zeros((H, W, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def add_circle(cx, cy, r, color, feather=2.2, alpha=1.0):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        mask = np.clip((r + feather - d) / (2.0 * feather), 0.0, 1.0) * alpha
        for ch in range(3):
            img[:, :, ch] = img[:, :, ch] * (1.0 - mask) + color[ch] * mask

    def add_glow(cx, cy, rx, ry, color, strength):
        d2 = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        g = np.exp(-d2 * 1.7) * strength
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
                add_glow(px, py, thickness * 2.5, thickness * 2.5, glow_color, 0.022)
            add_circle(px, py, thickness, color, feather=2.0)

    def draw_text(text, x0, y0, scale, color, spacing=1.2):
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

    # 1. Pure #000000 OLED canvas with dual cyan + violet ambient studio aura behind OwO mascot
    add_glow(640, 520, 480, 280, (0.04, 0.22, 0.34), 0.34)
    add_glow(980, 540, 440, 260, (0.16, 0.07, 0.34), 0.28)

    # 2. Top macOS-inspired Studio Menu Bar (y = 0..108)
    img[0:108, :] = (0.028, 0.036, 0.056)
    img[106:110, :] = (0.12, 0.20, 0.30)

    # Traffic lights
    add_circle(68, 54, 16.0, (0.95, 0.34, 0.31), feather=1.8)
    add_circle(122, 54, 16.0, (0.96, 0.72, 0.20), feather=1.8)
    add_circle(176, 54, 16.0, (0.20, 0.80, 0.36), feather=1.8)

    # Live status dot + "OwO STUDIO * 3.2" 4:3"
    add_circle(496, 54, 10.0, (0.25, 0.96, 0.68), feather=1.8)
    add_glow(496, 54, 28, 28, (0.15, 0.88, 0.60), 0.48)
    draw_text('OwO STUDIO * 3.2" 4:3', 536, 32, 6.4, (0.82, 0.95, 1.00), spacing=1.3)

    # 3. Commanding Glowing OwO Mascot Face:  ( ^ ◡ ^ )
    face_cy = 510
    cyan_bright = (0.72, 0.96, 1.00)
    white_core = (0.95, 0.99, 1.00)
    cyan_glow = (0.18, 0.80, 1.00)
    violet_glow = (0.52, 0.32, 1.00)

    # Outer parentheses "(" and ")"
    draw_arc(375, face_cy, 84, 174, 122, 238, 18.5, cyan_bright, cyan_glow)
    draw_arc(1225, face_cy, 84, 174, -58, 58, 18.5, (0.82, 0.80, 1.00), violet_glow)

    # Happy curved eyes "^" and "^"
    draw_arc(580, face_cy + 18, 78, 74, 200, 340, 20.5, white_core, cyan_glow)
    draw_arc(1020, face_cy + 18, 78, 74, 200, 340, 20.5, white_core, violet_glow)

    # Cute glowing smile "◡"
    draw_arc(800, face_cy + 26, 82, 72, 22, 158, 19.0, cyan_bright, cyan_glow)

    # Soft cyan-violet cheek blushes
    add_glow(472, face_cy + 104, 56, 32, (0.30, 0.78, 1.00), 0.55)
    add_glow(1128, face_cy + 104, 56, 32, (0.58, 0.40, 1.00), 0.55)
    add_circle(472, face_cy + 104, 14.5, (0.45, 0.88, 1.00), feather=3.0, alpha=0.88)
    add_circle(1128, face_cy + 104, 14.5, (0.68, 0.54, 1.00), feather=3.0, alpha=0.88)

    # 4. Telemetry Strip above Terminal Pill
    add_rounded_rect(
        76, 818, 1524, 902, 18.0,
        color=(0.024, 0.036, 0.058),
        border_w=2.4,
        border_color=(0.22, 0.28, 0.48),
    )
    draw_text("ELEVATED +12MM", 112, 842, 5.0, (0.45, 0.90, 1.00), spacing=1.2)
    draw_text("65X48.8MM OLED", 636, 842, 5.0, (0.78, 0.72, 1.00), spacing=1.2)
    draw_text("+76% AREA", 1188, 842, 5.0, (0.42, 0.95, 0.78), spacing=1.2)

    # 5. Crisp Terminal Status Pill at Bottom: "> claude: shipping..."
    add_rounded_rect(
        76, 932, 1524, 1114, 28.0,
        color=(0.028, 0.048, 0.076),
        border_w=3.2,
        border_color=(0.20, 0.52, 0.70),
    )
    draw_text(">", 122, 994, 8.2, (0.30, 0.92, 1.00), spacing=1.3)
    draw_text("claude: shipping...", 196, 994, 8.2, (0.92, 0.98, 1.00), spacing=1.6)
    # Glowing terminal block cursor
    img[988:1060, 1340:1382] = (0.38, 0.94, 1.00)
    add_glow(1361, 1024, 42, 42, (0.22, 0.86, 1.00), 0.58)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def generate_lid_emblem_texture(path: str) -> str:
    """Generate a subtle minimal high-res 'OwO' emblem mask for the Space Black top lid."""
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

    # Geometric crisp "O w O" minimal emblem (dark gloss deboss on bead-blasted Space Black)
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
    scene.cycles.samples = 56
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
    ramp.color_ramp.elements[0].color = (0.024, 0.029, 0.040, 1.0)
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
    bsdf.inputs["Base Color"].default_value = (0.024, 0.027, 0.035, 1.0)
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

    # 2. Lid Back Space Black Aluminum w/ Subtle Glossy Dark 'OwO' Debossed Emblem
    # Matches SpaceBlack_Alu identically outside the emblem (including bead-blast micro-grain!)
    m, nt, bsdf, _ = new_mat("SpaceBlack_LidBack")
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.54
    tex_img = nt.nodes.new("ShaderNodeTexImage")
    img_emb = bpy.data.images.load(emblem_png)
    img_emb.colorspace_settings.name = "Non-Color"
    tex_img.image = img_emb
    tex_img.extension = "CLIP"
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex_img.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (0.024, 0.027, 0.035, 1.0)
    mix_col.inputs[7].default_value = (0.115, 0.128, 0.150, 1.0)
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

    # Chain bead-blast bump + emblem deboss bump so boundary of emblem quad is 100% invisible!
    tc_e = nt.nodes.new("ShaderNodeTexCoord")
    ns_e = nt.nodes.new("ShaderNodeTexNoise")
    ns_e.inputs["Scale"].default_value = 1800.0
    ns_e.inputs["Detail"].default_value = 8.0
    ns_e.inputs["Roughness"].default_value = 0.6
    bump_grain = nt.nodes.new("ShaderNodeBump")
    bump_grain.inputs["Strength"].default_value = 0.032
    bump_grain.inputs["Distance"].default_value = 0.00005
    nt.links.new(tc_e.outputs["Object"], ns_e.inputs["Vector"])
    nt.links.new(ns_e.outputs["Fac"], bump_grain.inputs["Height"])

    bump_e = nt.nodes.new("ShaderNodeBump")
    bump_e.invert = True
    bump_e.inputs["Strength"].default_value = 0.42
    bump_e.inputs["Distance"].default_value = 0.00030
    nt.links.new(tex_img.outputs["Color"], bump_e.inputs["Height"])
    nt.links.new(bump_grain.outputs["Normal"], bump_e.inputs["Normal"])
    nt.links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])
    mats["lid_back"] = m

    # 3. Jet-Black Recessed Well / Hinge Yoke / FPC Conduit
    m, nt, bsdf, _ = new_mat("JetBlack_Clutch")
    bsdf.inputs["Base Color"].default_value = (0.011, 0.012, 0.016, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Specular IOR Level"].default_value = 0.46
    mats["clutch"] = m

    # 4. Satin C360 Brass Weighted Base & Hinge Barrels
    m, nt, bsdf, _ = new_mat("SatinBrass_Base")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.42, 0.19, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Specular IOR Level"].default_value = 0.56
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (40.0, 600.0, 600.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 6.0
    ns.inputs["Detail"].default_value = 6.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.022
    bm.inputs["Distance"].default_value = 0.00004
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["brass"] = m

    # 5. Smoky Translucent Polycarbonate RGB Diffuser Rim (Cyan -> Violet smooth studio aura)
    m, nt, bsdf, _ = new_mat("SmokyPC_Diffuser")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.07, 0.12, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["IOR"].default_value = 1.58
    bsdf.inputs["Transmission Weight"].default_value = 0.42

    tc_g = nt.nodes.new("ShaderNodeTexCoord")
    sep_g = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr_g = nt.nodes.new("ShaderNodeMapRange")
    mr_g.inputs["From Min"].default_value = -0.042
    mr_g.inputs["From Max"].default_value = +0.042
    mr_g.inputs["To Min"].default_value = 0.0
    mr_g.inputs["To Max"].default_value = 1.0
    ramp_g = nt.nodes.new("ShaderNodeValToRGB")
    ramp_g.color_ramp.elements[0].position = 0.10
    ramp_g.color_ramp.elements[0].color = (0.16, 0.84, 1.00, 1.0)  # Cyan
    e_mid = ramp_g.color_ramp.elements.new(0.55)
    e_mid.color = (0.28, 0.56, 1.00, 1.0)                         # Ice-Blue bridge
    ramp_g.color_ramp.elements[2].position = 0.92
    ramp_g.color_ramp.elements[2].color = (0.58, 0.26, 1.00, 1.0)  # Electric Violet
    nt.links.new(tc_g.outputs["Object"], sep_g.inputs["Vector"])
    nt.links.new(sep_g.outputs["X"], mr_g.inputs["Value"])
    nt.links.new(mr_g.outputs["Result"], ramp_g.inputs["Fac"])
    nt.links.new(ramp_g.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2.0
    mats["diffuser"] = m
    mats["diffuser_bsdf"] = bsdf

    # 6. Matte-Black PBT Keycaps (XDA profile)
    m, nt, bsdf, _ = new_mat("MatteBlack_PBT")
    bsdf.inputs["Base Color"].default_value = (0.0055, 0.0065, 0.0085, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.62
    bsdf.inputs["Specular IOR Level"].default_value = 0.16
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2800.0
    ns.inputs["Detail"].default_value = 8.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.075
    bm.inputs["Distance"].default_value = 0.00006
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["pbt"] = m

    # 7. Per-Key Backlit Glow Ring
    m, nt, bsdf, _ = new_mat("Key_Backlight")
    bsdf.inputs["Base Color"].default_value = (0.75, 0.94, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = (0.48, 0.88, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 5.4
    mats["key_glow"] = m
    mats["key_glow_bsdf"] = bsdf

    # 8. Matte-Black Silicone Feet & Display Gasket
    m, nt, bsdf, _ = new_mat("Silicone_Black")
    bsdf.inputs["Base Color"].default_value = (0.010, 0.011, 0.013, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.74
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
    mats["silicone"] = m

    # 9. Glossy Black Edge-to-Edge Cover Glass (low-glare obsidian glass)
    m, nt, bsdf, _ = new_mat("Display_BlackGlass")
    bsdf.inputs["Base Color"].default_value = (0.002, 0.003, 0.004, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.48
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    bsdf.inputs["Coat Weight"].default_value = 0.38
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    mats["black_glass"] = m

    # 10. Emissive 3.2" 4:3 OLED Display Surface (anti-reflective AR coated obsidian glass)
    m, nt, bsdf, _ = new_mat("OLED_Screen")
    bsdf.inputs["Base Color"].default_value = (0.001, 0.001, 0.002, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Specular IOR Level"].default_value = 0.08
    bsdf.inputs["Coat Weight"].default_value = 0.12
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(oled_png)
    tex.image = img
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.3
    mats["oled"] = m
    mats["oled_bsdf"] = bsdf

    # 11. Gold-Plated Mill-Max Pogo Pins & Target Pads
    m, nt, bsdf, _ = new_mat("MillMax_Gold")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.72, 0.24, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.16
    mats["gold"] = m

    # 12. Stainless Steel USB-C Shroud
    m, nt, bsdf, _ = new_mat("USBC_Steel")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.60, 0.63, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.24
    mats["steel"] = m

    # 13. Acoustic Grille Dark Interior
    m, nt, bsdf, _ = new_mat("Acoustic_Dark")
    bsdf.inputs["Base Color"].default_value = (0.004, 0.005, 0.007, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.10
    mats["acoustic_dark"] = m

    # 14. Matte Dark Graphite Desk Plane
    m, nt, bsdf, _ = new_mat("Desk_Graphite")
    bsdf.inputs["Base Color"].default_value = (0.0055, 0.0065, 0.0085, 1.0)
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
    for spec in rings_spec:
        x0, x1, y0, y1, rfl, rfr, rrr, rrl, z_spec = spec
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
        build_cylinder(f"{prefix}_Foot_{idx}", (fx, fy, 0.52), 3.8, 1.04, "Z", mats["silicone"], parent, segs=28)
        build_cylinder(f"{prefix}_FootRing_{idx}", (fx, fy, 0.95), 4.15, 0.5, "Z", mats["clutch"], parent, segs=28)


def build_xda_keycap(name, cx_mm, cy_mm, z_base_mm, mats, parent, homing=False):
    """Authentic sculpted XDA PBT keycap (18.1 x 18.1 mm base, 8.60 mm rim -> Z = 28.20 mm, dish Z = 27.66 mm)."""
    bm = bmesh.new()
    stations = [
        (9.05, 1.40, 0.00),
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

    # Center dish vertex at z_base + 8.06 = 27.66 mm (exact match for MediumRightHand fingertips!)
    v_center = bm.verts.new((mm(cx_mm), mm(cy_mm), mm(z_base_mm + 8.06)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], v_center))

    create_mesh_obj(name, bm, mats["pbt"], parent=parent, smooth_angle_deg=48.0)

    if homing:
        bm_h = bmesh.new()
        bmesh.ops.create_cube(bm_h, size=1.0)
        bmesh.ops.scale(bm_h, vec=(mm(4.2), mm(0.55), mm(0.26)), verts=bm_h.verts)
        bmesh.ops.translate(bm_h, vec=(mm(cx_mm), mm(cy_mm - 3.6), mm(z_base_mm + 8.24)), verts=bm_h.verts)
        create_mesh_obj(f"{name}_Homing", bm_h, mats["pbt"], parent=parent, smooth_angle_deg=30.0)


# ---------------------------------------------------------------------------
# Assembly 1: Front Detachable OwO Pad (84.0 W x 28.0 D x 20.0 H mm)
# ---------------------------------------------------------------------------
def build_owo_pad(mats: dict):
    pad_root = bpy.data.objects.new("OwO_Pad_Root", None)
    bpy.context.collection.objects.link(pad_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = -PAD_D, 0.0

    # 1. Circular MacBook silicone feet
    build_macbook_feet(
        "Pad",
        [(-31.5, -20.5), (31.5, -20.5), (-31.5, -7.5), (31.5, -7.5)],
        mats,
        pad_root,
    )

    # 2. Satin-Brass Weighted Base plinth (Z = 1.0 -> 4.5 mm)
    brass_rings = [
        (x0 + 2.8, x1 - 2.8, y0 + 2.6, y1 - 1.0, 3.8, 3.8, 0.8, 0.8, 1.00),
        (x0 + 1.8, x1 - 1.8, y0 + 1.6, y1 - 0.6, 4.4, 4.4, 0.9, 0.9, 1.55),
        (x0 + 0.9, x1 - 0.9, y0 + 0.8, y1 - 0.3, 5.0, 5.0, 0.95, 0.95, 2.65),
        (x0 + 0.55, x1 - 0.55, y0 + 0.5, y1 - 0.2, 5.2, 5.2, 1.0, 1.0, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("Pad_WeightedBase", brass_rings, mats["brass"], parent=pad_root, seg=10)

    # 3. Smoky Translucent Polycarbonate RGB Diffuser Rim (Z = 4.5 -> 6.8 mm)
    diff_rings = [
        (x0 + 0.50, x1 - 0.50, y0 + 0.48, y1 - 0.22, 5.2, 5.2, 1.0, 1.0, Z_BRASS_TOP - 0.02),
        (x0 + 0.40, x1 - 0.40, y0 + 0.38, y1 - 0.18, 5.28, 5.28, 1.0, 1.0, Z_BRASS_TOP + 0.35),
        (x0 + 0.40, x1 - 0.40, y0 + 0.38, y1 - 0.18, 5.28, 5.28, 1.0, 1.0, Z_DIFF_TOP - 0.35),
        (x0 + 0.50, x1 - 0.50, y0 + 0.48, y1 - 0.22, 5.2, 5.2, 1.0, 1.0, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("Pad_DiffuserRim", diff_rings, mats["diffuser"], parent=pad_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Top Shell (Z = 6.8 -> 20.0 mm)
    shell_rings = [
        (x0 + 0.45, x1 - 0.45, y0 + 0.45, y1 - 0.18, 5.2, 5.2, 1.0, 1.0, Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.12, PAD_R_FRONT, PAD_R_FRONT, PAD_R_REAR, PAD_R_REAR, Z_DIFF_TOP + 0.55),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.12, PAD_R_FRONT, PAD_R_FRONT, PAD_R_REAR, PAD_R_REAR, PAD_H - 0.65),
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.45, 5.05, 5.05, 0.85, 0.85, PAD_H),
    ]
    pad_shell = build_lofted_rounded_slab("Pad_AluShell", shell_rings, mats["alu"], parent=pad_root, seg=10, smooth_angle_deg=None)

    # (a) Recessed keyboard well (59.4 x 20.2 x 1.5 mm deep)
    well_cut = build_lofted_rounded_slab(
        "Cutter_Well",
        [
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 2.0, 2.0, 2.0, 2.0, 18.50),
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 2.0, 2.0, 2.0, 2.0, 19.65),
            (-WELL_W / 2 - 0.35, WELL_W / 2 + 0.35, WELL_Y_CENTER - WELL_D / 2 - 0.35, WELL_Y_CENTER + WELL_D / 2 + 0.35, 2.3, 2.3, 2.3, 2.3, 20.20),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(pad_shell, well_cut)

    # (b) Iconic MacBook Pro front center thumb-scoop notch
    scoop = make_stadium_prism("Cutter_ThumbScoop", 18.0, 3.2, 4.4, axis="Y")
    scoop.location = (0.0, mm(y0 + 0.45), mm(19.95))
    apply_boolean_diff(pad_shell, scoop)

    es_pad = pad_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_pad.split_angle = math.radians(34.0)
    es_pad.use_edge_angle = True

    # 5. Jet-Black Keyboard Well Floor Liner
    build_lofted_rounded_slab(
        "Pad_WellFloor",
        [
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.9, 1.9, 1.9, 1.9, 18.45),
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.9, 1.9, 1.9, 1.9, 18.62),
        ],
        mats["clutch"],
        parent=pad_root,
        seg=8,
    )

    # 6. 3x Matte-Black XDA PBT Keycaps + Switch Collars + Crisp Per-Key Backlight Halo
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        bm_sw = bmesh.new()
        bmesh.ops.create_cube(bm_sw, size=1.0)
        bmesh.ops.scale(bm_sw, vec=(mm(13.8), mm(13.8), mm(1.8)), verts=bm_sw.verts)
        bmesh.ops.translate(bm_sw, vec=(mm(kx), mm(WELL_Y_CENTER), mm(19.50)), verts=bm_sw.verts)
        create_mesh_obj(f"Pad_Switch_{idx}", bm_sw, mats["clutch"], parent=pad_root, smooth_angle_deg=30.0)

        glow_rings = [
            (kx - 8.45, kx + 8.45, WELL_Y_CENTER - 8.45, WELL_Y_CENTER + 8.45, 1.4, 1.4, 1.4, 1.4, 18.64),
            (kx - 8.45, kx + 8.45, WELL_Y_CENTER - 8.45, WELL_Y_CENTER + 8.45, 1.4, 1.4, 1.4, 1.4, 19.22),
        ]
        build_lofted_rounded_slab(f"Pad_KeyGlow_{idx}", glow_rings, mats["key_glow"], parent=pad_root, seg=6)

        build_xda_keycap(f"Pad_Keycap_{idx}", kx, WELL_Y_CENTER, KEY_BASE_Z, mats, pad_root, homing=(idx == 1))

    return pad_root


# ---------------------------------------------------------------------------
# Assembly 2: Rear OwO Terminal Base + Twin-Barrel Elevated Gooseneck Hinge + 3.2" Lid
# ---------------------------------------------------------------------------
def term_top_z(x: float, y: float) -> float:
    """Smooth CNC S-ramp from Z = 20.0 mm at dock seam up to Z = 24.0 mm rear deck."""
    if y <= 2.5:
        return TERM_H_FRONT
    if y >= 11.5:
        return TERM_H_REAR
    t = (y - 2.5) / 9.0
    s = 0.5 * (1.0 - math.cos(math.pi * t))
    return TERM_H_FRONT + (TERM_H_REAR - TERM_H_FRONT) * s


def build_gooseneck_arm(name: str, x_center: float, mats: dict, parent):
    """
    Build one sculpted CNC C-gooseneck arm in Hinge_Arm_Root local coordinates:
      Pivot A at local (x_center, 0, 0), Pivot B at local (x_center, ARM_LEN, 0).
      Curves cleanly toward -Z_arm (aft) by ARM_BOW_MM so it clears the lid closed AND
      sweeps cleanly inside the rear footprint when open!
    """
    bm = bmesh.new()
    n_steps = 20
    half_w = 2.65        # 5.3 mm wide machined Space Black arm
    half_t = 1.80        # 3.6 mm thick in curve plane (chamfered octagon section!)
    cham = 0.48

    # Chamfered octagonal cross-section in (u_x, v_z) plane
    profile = [
        (-half_w + cham, -half_t),
        (+half_w - cham, -half_t),
        (+half_w, -half_t + cham),
        (+half_w, +half_t - cham),
        (+half_w - cham, +half_t),
        (-half_w + cham, +half_t),
        (-half_w, +half_t - cham),
        (-half_w, -half_t + cham),
    ]

    rings = []
    for i in range(n_steps + 1):
        u = i / n_steps
        s = u * ARM_LEN
        # Smooth sinusoidal aft bow
        z_c = -ARM_BOW_MM * math.sin(math.pi * u)
        dz_ds = -ARM_BOW_MM * (math.pi / ARM_LEN) * math.cos(math.pi * u)
        # Tangent & normal in (Y_arm, Z_arm) plane
        tang = Vector((1.0, dz_ds)).normalized()
        norm = Vector((-tang.y, tang.x))  # Points toward +Z_arm

        # Slight graceful taper toward middle & muscular bosses at ends
        t_scale = 1.0 + 0.16 * (1.0 - math.sin(math.pi * u))
        ring_v = []
        for px, pz in profile:
            py_loc = s + norm.x * (pz * t_scale)
            pz_loc = z_c + norm.y * (pz * t_scale)
            ring_v.append(bm.verts.new((mm(x_center + px), mm(py_loc), mm(pz_loc))))
        rings.append(ring_v)

    np_len = len(profile)
    for ri in range(n_steps):
        r0, r1 = rings[ri], rings[ri + 1]
        for k in range(np_len):
            nk = (k + 1) % np_len
            bm.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    create_mesh_obj(name, bm, mats["alu"], parent=parent, smooth_angle_deg=35.0)

    # Sleek satin-brass outer accent trim bar along the gooseneck spine!
    bm_b = bmesh.new()
    rings_b = []
    out_sign = 1.0 if x_center > 0 else -1.0
    for i in range(2, n_steps - 1):
        u = i / n_steps
        s = u * ARM_LEN
        z_c = -ARM_BOW_MM * math.sin(math.pi * u)
        dz_ds = -ARM_BOW_MM * (math.pi / ARM_LEN) * math.cos(math.pi * u)
        tang = Vector((1.0, dz_ds)).normalized()
        norm = Vector((-tang.y, tang.x))
        sec = [
            (out_sign * (half_w - 0.15), -0.62),
            (out_sign * (half_w + 0.18), -0.45),
            (out_sign * (half_w + 0.18), +0.45),
            (out_sign * (half_w - 0.15), +0.62),
        ]
        if out_sign < 0:
            sec = list(reversed(sec))
        rv = []
        for px, pz in sec:
            rv.append(bm_b.verts.new((mm(x_center + px), mm(s + norm.x * pz), mm(z_c + norm.y * pz))))
        rings_b.append(rv)
    for ri in range(len(rings_b) - 1):
        r0, r1 = rings_b[ri], rings_b[ri + 1]
        for k in range(4):
            nk = (k + 1) % 4
            bm_b.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
    bm_b.faces.new(list(reversed(rings_b[0])))
    bm_b.faces.new(rings_b[-1])
    create_mesh_obj(f"{name}_BrassInlay", bm_b, mats["brass"], parent=parent, smooth_angle_deg=35.0)

    # Lower Barrel (Pivot A) — precision brushed satin-brass cylinder + Space Black end cap
    build_cylinder(f"{name}_BarrelA_Brass", (x_center, 0.0, 0.0), PIVOT_A_DIA / 2.0, 8.2, "X", mats["brass"], parent, segs=36)
    build_cylinder(f"{name}_BarrelA_CapOut", (x_center + out_sign * 4.2, 0.0, 0.0), PIVOT_A_DIA / 2.0 - 0.45, 0.4, "X", mats["alu"], parent, segs=32)
    build_cylinder(f"{name}_BarrelA_PinOut", (x_center + out_sign * 4.42, 0.0, 0.0), 1.35, 0.16, "X", mats["brass"], parent, segs=24)

    # Upper Barrel (Pivot B) — precision brushed satin-brass cylinder + Space Black end cap
    build_cylinder(f"{name}_BarrelB_Brass", (x_center, ARM_LEN, 0.0), PIVOT_B_DIA / 2.0, 8.0, "X", mats["brass"], parent, segs=36)
    build_cylinder(f"{name}_BarrelB_CapOut", (x_center + out_sign * 4.1, ARM_LEN, 0.0), PIVOT_B_DIA / 2.0 - 0.42, 0.4, "X", mats["alu"], parent, segs=32)
    build_cylinder(f"{name}_BarrelB_PinOut", (x_center + out_sign * 4.32, ARM_LEN, 0.0), 1.20, 0.16, "X", mats["brass"], parent, segs=24)

    # Subtle matte-black dynamic FPC micro-conduit tucked neatly on inner face of Left arm!
    if x_center < 0:
        bm_fpc = bmesh.new()
        rings_f = []
        for i in range(n_steps + 1):
            u = i / n_steps
            s = u * ARM_LEN
            z_c = -ARM_BOW_MM * math.sin(math.pi * u)
            dz_ds = -ARM_BOW_MM * (math.pi / ARM_LEN) * math.cos(math.pi * u)
            tang = Vector((1.0, dz_ds)).normalized()
            norm = Vector((-tang.y, tang.x))
            fx0 = x_center + half_w + 0.05
            fx1 = x_center + half_w + 0.65
            sec = [(fx0, -1.1), (fx1, -1.1), (fx1, +1.1), (fx0, +1.1)]
            rv = [bm_fpc.verts.new((mm(px), mm(s + norm.x * pz), mm(z_c + norm.y * pz))) for px, pz in sec]
            rings_f.append(rv)
        for ri in range(n_steps):
            r0, r1 = rings_f[ri], rings_f[ri + 1]
            for k in range(4):
                nk = (k + 1) % 4
                bm_fpc.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
        bm_fpc.faces.new(list(reversed(rings_f[0])))
        bm_fpc.faces.new(rings_f[-1])
        create_mesh_obj(f"{name}_FPC_Conduit", bm_fpc, mats["clutch"], parent=parent, smooth_angle_deg=35.0)


def build_owo_terminal(mats: dict):
    term_root = bpy.data.objects.new("OwO_Terminal_Root", None)
    bpy.context.collection.objects.link(term_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = 0.0, TERM_D

    # 1. Circular MacBook silicone feet
    build_macbook_feet(
        "Term",
        [(-31.5, 7.5), (31.5, 7.5), (-31.5, 22.0), (31.5, 22.0)],
        mats,
        term_root,
    )

    # 2. Satin-Brass Weighted Base plinth (exact flush horizon Z = 1.0 -> 4.5 mm)
    brass_rings = [
        (x0 + 2.8, x1 - 2.8, y0 + 1.0, y1 - 2.6, 0.8, 0.8, 3.8, 3.8, 1.00),
        (x0 + 1.8, x1 - 1.8, y0 + 0.6, y1 - 1.6, 0.9, 0.9, 4.4, 4.4, 1.55),
        (x0 + 0.9, x1 - 0.9, y0 + 0.3, y1 - 0.8, 0.95, 0.95, 5.0, 5.0, 2.65),
        (x0 + 0.55, x1 - 0.55, y0 + 0.2, y1 - 0.5, 1.0, 1.0, 5.2, 5.2, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("Term_WeightedBase", brass_rings, mats["brass"], parent=term_root, seg=10)

    # 3. Smoky Translucent Polycarbonate RGB Diffuser Rim (Z = 4.5 -> 6.8 mm)
    diff_rings = [
        (x0 + 0.50, x1 - 0.50, y0 + 0.22, y1 - 0.48, 1.0, 1.0, 5.2, 5.2, Z_BRASS_TOP - 0.02),
        (x0 + 0.40, x1 - 0.40, y0 + 0.18, y1 - 0.38, 1.0, 1.0, 5.28, 5.28, Z_BRASS_TOP + 0.35),
        (x0 + 0.40, x1 - 0.40, y0 + 0.18, y1 - 0.38, 1.0, 1.0, 5.28, 5.28, Z_DIFF_TOP - 0.35),
        (x0 + 0.50, x1 - 0.50, y0 + 0.22, y1 - 0.48, 1.0, 1.0, 5.2, 5.2, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("Term_DiffuserRim", diff_rings, mats["diffuser"], parent=term_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Rear Unibody Base Shell (sculpted 20 -> 24 mm ramp)
    bm = bmesh.new()

    def sampled_rect_2d(xa, xb, ya, yb, rfl, rfr, rrr, rrl, seg_c=8, seg_y=14):
        pts = []
        for i in range(seg_c + 1):
            a = math.pi + 0.5 * math.pi * (i / seg_c)
            pts.append((xa + rfl + rfl * math.cos(a), ya + rfl + rfl * math.sin(a)))
        for i in range(seg_c + 1):
            a = 1.5 * math.pi + 0.5 * math.pi * (i / seg_c)
            pts.append((xb - rfr + rfr * math.cos(a), ya + rfr + rfr * math.sin(a)))
        y_start, y_end = ya + rfr, yb - rrr
        for k in range(1, seg_y):
            pts.append((xb, y_start + (y_end - y_start) * (k / seg_y)))
        for i in range(seg_c + 1):
            a = 0.0 + 0.5 * math.pi * (i / seg_c)
            pts.append((xb - rrr + rrr * math.cos(a), yb - rrr + rrr * math.sin(a)))
        for i in range(seg_c + 1):
            a = 0.5 * math.pi + 0.5 * math.pi * (i / seg_c)
            pts.append((xa + rrl + rrl * math.cos(a), yb - rrl + rrl * math.sin(a)))
        y_start_l, y_end_l = yb - rrl, ya + rfl
        for k in range(1, seg_y):
            pts.append((xa, y_start_l + (y_end_l - y_start_l) * (k / seg_y)))
        return pts

    ring_defs = [
        (x0 + 0.45, x1 - 0.45, y0 + 0.18, y1 - 0.45, 1.0, 1.0, 5.2, 5.2, lambda x, y: Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.12, y1 - 0.00, TERM_R_FRONT, TERM_R_FRONT, TERM_R_REAR, TERM_R_REAR, lambda x, y: Z_DIFF_TOP + 0.55),
        (x0 + 0.00, x1 - 0.00, y0 + 0.12, y1 - 0.00, TERM_R_FRONT, TERM_R_FRONT, TERM_R_REAR, TERM_R_REAR, lambda x, y: term_top_z(x, y) - 0.65),
        (x0 + 0.55, x1 - 0.55, y0 + 0.45, y1 - 0.55, 0.85, 0.85, 5.05, 5.05, lambda x, y: term_top_z(x, y)),
    ]
    rings = []
    for xa, xb, ya, yb, rfl, rfr, rrr, rrl, zfn in ring_defs:
        p2 = sampled_rect_2d(xa, xb, ya, yb, rfl, rfr, rrr, rrl, seg_c=8, seg_y=14)
        rings.append([bm.verts.new((mm(px), mm(py), mm(zfn(px, py)))) for px, py in p2])

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))

    # Clean quad-strip top cap across the Y-ramp
    # seg_c=8 (9 pts/corner), seg_y=14 (13 interior pts/side):
    #   FL: 0..8, FR: 9..17, Right: 18..30, RR: 31..39, RL: 40..48, Left: 49..61
    top_ring = rings[-1]
    bm.faces.new(top_ring[0:18])
    bm.faces.new(top_ring[31:49])
    right_chain = [top_ring[17]] + list(top_ring[18:31]) + [top_ring[31]]
    left_chain = [top_ring[0]] + list(reversed(top_ring[49:62])) + [top_ring[48]]
    for k in range(len(right_chain) - 1):
        bm.faces.new((left_chain[k], right_chain[k], right_chain[k + 1], left_chain[k + 1]))

    term_shell = create_mesh_obj("Term_AluShell", bm, mats["alu"], parent=term_root, smooth_angle_deg=None)

    # Boolean cutouts on Terminal rear base shell:
    # (a) Left & Right Corner Twin-Barrel Hinge Bays (X in [±30.6, ±39.8], Y in [19.8, 31.2], Z in [17.4, 25.5])
    for sgn, tag in ((-1, "L"), (1, "R")):
        xa = sgn * HINGE_ARM_X - 4.6
        xb = sgn * HINGE_ARM_X + 4.6
        bay_cut = build_lofted_rounded_slab(
            f"Cutter_HingeBay_{tag}",
            [
                (xa, xb, 19.6, 31.5, 1.4, 1.4, 0.5, 0.5, 17.4),
                (xa, xb, 19.6, 31.5, 1.4, 1.4, 0.5, 0.5, 25.5),
            ],
            None,
            parent=None,
            seg=6,
            smooth_angle_deg=None,
        )
        apply_boolean_diff(term_shell, bay_cut)

    # (b) 2x Recessed Rear USB-C Port Cutouts (Host + Hub Port 1, X = ±21.0, Y = 30.0, Z = 12.6)
    for sgn, tag in ((-1, "Host"), (1, "HubP1")):
        uc = make_stadium_prism(f"Cutter_RearUSBC_{tag}", 9.2, 3.4, 6.5, axis="Y")
        uc.location = (mm(sgn * 21.0), mm(y1 - 1.5), mm(12.6))
        apply_boolean_diff(term_shell, uc)

    # (c) Central Rear Passive-Radiator Acoustic Grille Slots (6 slots)
    for si in range(6):
        sz = 9.4 + si * 1.55
        slot = make_stadium_prism(f"Cutter_RearSlot_{si}", 22.0, 0.85, 5.0, axis="Y")
        slot.location = (0.0, mm(y1 - 1.2), mm(sz))
        apply_boolean_diff(term_shell, slot)

    es_term = term_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_term.split_angle = math.radians(34.0)
    es_term.use_edge_angle = True

    # Dark acoustic backing plate behind rear slots
    bm_ab = bmesh.new()
    bmesh.ops.create_cube(bm_ab, size=1.0)
    bmesh.ops.scale(bm_ab, vec=(mm(24.0), mm(1.2), mm(11.0)), verts=bm_ab.verts)
    bmesh.ops.translate(bm_ab, vec=(0.0, mm(y1 - 2.6), mm(13.4)), verts=bm_ab.verts)
    create_mesh_obj("Term_RearAcousticBack", bm_ab, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=30.0)

    # 2x Recessed Rear USB-C Ports
    build_usbc_port("Term_USBC_Host", Vector((-21.0, y1, 12.6)), facing_sign=+1.0, mats=mats, parent=term_root)
    build_usbc_port("Term_USBC_HubP1", Vector((+21.0, y1, 12.6)), facing_sign=+1.0, mats=mats, parent=term_root)

    # 5. Dual Precision Micro-Drilled Top-Firing Speaker Grilles on 24 mm Deck
    # Flanking the center deck (clearly visible through the +12 mm floating air gap!)
    bm_holes = bmesh.new()
    for side in (-1, 1):
        x_start = 10.5 if side > 0 else -27.5
        cols = 11
        rows = 8
        dx = 1.62
        dy = 1.62
        y_start = 13.5
        for r in range(rows):
            for c in range(cols):
                hx = x_start + c * dx + (0.45 if (r % 2 == 1) else 0.0) * side
                if abs(hx) > 28.4 or abs(hx) < 9.6:
                    continue
                hy = y_start + r * dy
                res = bmesh.ops.create_cone(
                    bm_holes,
                    cap_ends=True,
                    cap_tris=False,
                    segments=12,
                    radius1=mm(0.38),
                    radius2=mm(0.38),
                    depth=mm(0.14),
                )
                bmesh.ops.translate(bm_holes, vec=(mm(hx), mm(hy), mm(TERM_H_REAR - 0.03)), verts=res["verts"])
    create_mesh_obj("Term_TopSpeakerGrilles", bm_holes, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=35.0)

    # Subtle satin-brass micro-accent badge strip centered between the two top speaker grilles
    bm_pl = bmesh.new()
    bmesh.ops.create_cube(bm_pl, size=1.0)
    bmesh.ops.scale(bm_pl, vec=(mm(12.0), mm(1.6), mm(0.18)), verts=bm_pl.verts)
    bmesh.ops.translate(bm_pl, vec=(0.0, mm(20.0), mm(TERM_H_REAR + 0.02)), verts=bm_pl.verts)
    create_mesh_obj("Term_DeckBrassAccent", bm_pl, mats["brass"], parent=term_root, smooth_angle_deg=30.0)

    # 6. Twin-Barrel Elevated Gooseneck Hinge Assembly (Exact 2-Pivot Kinematic Rig!)
    hinge_arm_root = bpy.data.objects.new("Hinge_Arm_Root", None)
    bpy.context.collection.objects.link(hinge_arm_root)
    hinge_arm_root.parent = term_root
    hinge_arm_root.location = (0.0, mm(PIVOT_A_Y), mm(PIVOT_A_Z))

    build_gooseneck_arm("Hinge_Arm_L", -HINGE_ARM_X, mats, hinge_arm_root)
    build_gooseneck_arm("Hinge_Arm_R", +HINGE_ARM_X, mats, hinge_arm_root)

    # 7. Razor-Bezel CNC Aluminum Display Lid (84.0 W x 58.0 H x 7.0 mm THIN)
    # Parented to Hinge_Arm_Root at Pivot B = local (0, ARM_LEN, 0)!
    lid_root = bpy.data.objects.new("Term_Lid_Root", None)
    bpy.context.collection.objects.link(lid_root)
    lid_root.parent = hinge_arm_root
    lid_root.location = (0.0, mm(ARM_LEN), 0.0)

    # In lid_root local coordinates:
    #   +X = right
    #   +Y = up along lid height: lid bottom at u = +LID_PIVOT_U_OFFSET (1.5), lid top at +59.5 mm
    #   +Z = front glass normal: aluminum back at -3.5 mm, cover glass front at +3.5 mm
    lx0, lx1 = -LID_W / 2.0, +LID_W / 2.0
    ly0, ly1 = LID_PIVOT_U_OFFSET, LID_PIVOT_U_OFFSET + LID_H
    lz_back, lz_front = -LID_THICK / 2.0, +LID_THICK / 2.0

    # (a) Machined CNC Space Black Lid Shell
    lid_rings = [
        (lx0 + 0.55, lx1 - 0.55, ly0 + 0.55, ly1 - 0.55, 4.0, 4.0, 4.5, 4.5, lz_back),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, 4.5, 4.5, 5.0, 5.0, lz_back + 0.55),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, 4.5, 4.5, 5.0, 5.0, lz_front - 0.45),
        (lx0 + 0.38, lx1 - 0.38, ly0 + 0.38, ly1 - 0.38, 4.15, 4.15, 4.65, 4.65, lz_front),
    ]
    build_lofted_rounded_slab("Term_Lid_AluShell", lid_rings, mats["alu"], parent=lid_root, seg=10, smooth_angle_deg=35.0)

    # (b) Twin Machined Lid Hinge Bridge Knuckles (connecting lid bottom spine cleanly onto Pivot B!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        kx = sgn * HINGE_ARM_X
        # Twin flanking clamping ears hugging each gooseneck arm's Pivot B brass barrel
        for ear_off, etag in ((-3.5, "In"), (+3.5, "Out")):
            bm_e = bmesh.new()
            bmesh.ops.create_cube(bm_e, size=1.0)
            bmesh.ops.scale(bm_e, vec=(mm(1.65), mm(4.2), mm(5.6)), verts=bm_e.verts)
            bmesh.ops.translate(bm_e, vec=(mm(kx + ear_off), mm(0.95), 0.0), verts=bm_e.verts)
            create_mesh_obj(f"Lid_Knuckle_{tag}_{etag}", bm_e, mats["alu"], parent=lid_root, smooth_angle_deg=32.0)

    # (c) Subtle Debossed 'OwO' Emblem on Lid Back (oriented upright when folded closed!)
    bm_em = bmesh.new()
    ew, eh = 24.0, 12.0
    ey_c = LID_PIVOT_U_OFFSET + LID_H * 0.50
    # Oriented so normal points -Z_lid (+Z world when folded closed!) and reads "O w O" upright from front!
    # 0.003 mm offset prevents z-fighting with zero visible edge step!
    v_bl = bm_em.verts.new((mm(-ew / 2), mm(ey_c + eh / 2), mm(lz_back - 0.003)))
    v_br = bm_em.verts.new((mm(+ew / 2), mm(ey_c + eh / 2), mm(lz_back - 0.003)))
    v_tr = bm_em.verts.new((mm(+ew / 2), mm(ey_c - eh / 2), mm(lz_back - 0.003)))
    v_tl = bm_em.verts.new((mm(-ew / 2), mm(ey_c - eh / 2), mm(lz_back - 0.003)))
    f_em = bm_em.faces.new((v_bl, v_br, v_tr, v_tl))
    uv_layer = bm_em.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_em.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv_co
    create_mesh_obj("Term_Lid_BackEmblem", bm_em, mats["lid_back"], parent=lid_root, smooth_angle_deg=None)

    # (d) Ultra-Thin Matte-Black Elastomer Display Gasket Ring
    gask_rings = [
        (lx0 + 1.05, lx1 - 1.05, ly0 + 1.05, ly1 - 1.05, 3.6, 3.6, 4.0, 4.0, lz_front - 0.12),
        (lx0 + 1.05, lx1 - 1.05, ly0 + 1.05, ly1 - 1.05, 3.6, 3.6, 4.0, 4.0, lz_front + 0.14),
    ]
    build_lofted_rounded_slab("Term_Lid_Gasket", gask_rings, mats["silicone"], parent=lid_root, seg=10)

    # (e) Edge-to-Edge Flush Glossy Black Cover Glass (80.6 x 54.6 mm!)
    glass_rings = [
        (lx0 + 1.65, lx1 - 1.65, ly0 + 1.65, ly1 - 1.65, 3.1, 3.1, 3.5, 3.5, lz_front + 0.02),
        (lx0 + 1.65, lx1 - 1.65, ly0 + 1.65, ly1 - 1.65, 3.1, 3.1, 3.5, 3.5, lz_front + 0.22),
        (lx0 + 1.85, lx1 - 1.85, ly0 + 1.85, ly1 - 1.85, 2.95, 2.95, 3.35, 3.35, lz_front + 0.27),
    ]
    build_lofted_rounded_slab("Term_Lid_CoverGlass", glass_rings, mats["black_glass"], parent=lid_root, seg=10)

    # (f) Commanding 3.2" 4:3 Emissive Pure-Black OLED Active Area (65.0 x 48.8 mm)
    bm_sc = bmesh.new()
    aw, ah = OLED_W, OLED_H
    v0 = bm_sc.verts.new((mm(-aw / 2), mm(OLED_U_CENTER - ah / 2), mm(lz_front + 0.295)))
    v1 = bm_sc.verts.new((mm(+aw / 2), mm(OLED_U_CENTER - ah / 2), mm(lz_front + 0.295)))
    v2 = bm_sc.verts.new((mm(+aw / 2), mm(OLED_U_CENTER + ah / 2), mm(lz_front + 0.295)))
    v3 = bm_sc.verts.new((mm(-aw / 2), mm(OLED_U_CENTER + ah / 2), mm(lz_front + 0.295)))
    f_sc = bm_sc.faces.new((v0, v1, v2, v3))
    uv_sc = bm_sc.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_sc.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_sc].uv = uv_co
    create_mesh_obj("Term_OLED_Active", bm_sc, mats["oled"], parent=lid_root, smooth_angle_deg=None)

    return term_root, hinge_arm_root, lid_root


def set_hinge_pose(hinge_arm_root, lid_root, open_mode: bool):
    """Set exact rigid 2-pivot twin-barrel hinge angles for Open (112°) or Folded Closed (0°)."""
    if open_mode:
        arm_deg = OPEN_ARM_DEG
        lid_local_deg = OPEN_LID_WORLD_DEG - arm_deg
    else:
        arm_deg = CLOSED_ARM_DEG
        lid_local_deg = CLOSED_LID_WORLD_DEG - arm_deg
    hinge_arm_root.rotation_euler = Euler((math.radians(arm_deg), 0.0, 0.0), "XYZ")
    lid_root.rotation_euler = Euler((math.radians(lid_local_deg), 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# Append & Verify MediumRightHand Asset
# ---------------------------------------------------------------------------
def append_medium_hand():
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename="MediumRightHand",
    )
    hand_root = bpy.data.objects["MediumRightHand_Root"]
    # Exact Key 2 center at (0.0, WELL_Y_CENTER, 0.0)!
    hand_root.location = (0.0, mm(WELL_Y_CENTER), 0.0)
    hand_root.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    # Collect all objects in MediumRightHand hierarchy
    hand_objs = []
    def collect(o):
        hand_objs.append(o)
        for ch in o.children:
            collect(ch)
    collect(hand_root)
    return hand_root, hand_objs


def verify_hand_contact_and_clearances():
    """Programmatically verify evaluated hand fingertip contacts & zero collisions."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    hand_mesh_obj = bpy.data.objects["MediumRightHand_Mesh"]
    eval_obj = hand_mesh_obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mat_w = eval_obj.matrix_world

    verts_mm = np.array([(mat_w @ v.co) * 1000.0 for v in mesh.vertices])
    eval_obj.to_mesh_clear()

    # Fingertip targets (Key 1/2/3 concave dish centers at Z = 27.66 mm, Y = WELL_Y_CENTER)
    targets = [
        ("Index (Key 1)", np.array([-KEY_PITCH, WELL_Y_CENTER, KEY_BASE_Z + 8.06])),
        ("Middle (Key 2)", np.array([0.0, WELL_Y_CENTER, KEY_BASE_Z + 8.06])),
        ("Ring (Key 3)", np.array([+KEY_PITCH, WELL_Y_CENTER, KEY_BASE_Z + 8.06])),
    ]
    print("=== HAND ERGONOMIC VERIFICATION (mm) ===")
    print(f"Hand BBox X: [{verts_mm[:,0].min():.2f}, {verts_mm[:,0].max():.2f}]")
    print(f"Hand BBox Y: [{verts_mm[:,1].min():.2f}, {verts_mm[:,1].max():.2f}]")
    print(f"Hand BBox Z: [{verts_mm[:,2].min():.2f}, {verts_mm[:,2].max():.2f}]")
    for label, tgt in targets:
        dists = np.linalg.norm(verts_mm - tgt, axis=1)
        idx = int(np.argmin(dists))
        v_near = verts_mm[idx]
        print(f"  {label}: nearest=({v_near[0]:.2f}, {v_near[1]:.2f}, {v_near[2]:.2f}), dist={dists[idx]:.3f} mm, dZ={v_near[2]-tgt[2]:+.3f} mm")

    # Check collisions with Pad body (X in [-42, 42], Y in [-28, 0], Z in [0, 20])
    pad_hit = verts_mm[
        (verts_mm[:, 0] > -W_SHARED / 2.0) & (verts_mm[:, 0] < W_SHARED / 2.0) &
        (verts_mm[:, 1] > -PAD_D) & (verts_mm[:, 1] < 0.0) &
        (verts_mm[:, 2] < PAD_H)
    ]
    desk_hit = verts_mm[verts_mm[:, 2] < 0.0]
    print(f"  Pad body collisions: {len(pad_hit)}, Desk collisions: {len(desk_hit)}")
    print("========================================")


# ---------------------------------------------------------------------------
# Studio Desk, Softbox Lighting Rig & Camera Utility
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

    # 1. Front-Left High Grazing Key Softbox (zero specular glare on 22° OLED cover glass!)
    add_area_light("Key_FrontLeft", (-360, -100, 320), (0, 6, 36), 280, 180, 1.50, (0.96, 0.98, 1.00), spread_deg=72.0)

    # 2. Rear-Right Fill Softbox (sculpts Space Black unibody & brushed-brass gooseneck hinge!)
    add_area_light("Fill_Right", (340, 80, 260), (0, 8, 30), 300, 180, 0.88, (0.88, 0.94, 1.00), spread_deg=80.0)

    # 3. Overhead-Rear Strip Rim Light (traces the razor-thin 7.0 mm lid & twin-barrel floating air gap!)
    add_area_light("Rim_TopRear", (0, 240, 310), (0, 22, 54), 360, 56, 2.50, (0.95, 0.98, 1.00), spread_deg=55.0)

    # 4. Low Warm Brass-Accent Catchlight (wakes up satin-brass Weighted Base & twin hinge barrels!)
    add_area_light("Accent_BrassLow", (210, -210, 44), (0, 0, 12), 240, 50, 0.55, (1.00, 0.88, 0.68), spread_deg=65.0)

    # 5. Off-axis Sculpting Fill for 02-folded-closed.png (positioned in +X/+Y outside camera mirror cone so Space Black lid stays deep & dark!)
    add_area_light("Top_ClosedKey", (280, 220, 240), (0, 2, 36), 240, 140, 0.0, (0.94, 0.97, 1.00), spread_deg=65.0)

    # 6. Warm Hand Fill (gentle sculpting fill for 03-hand-scale.png without blowing out skin highlights)
    add_area_light("Hand_WarmKey", (-260, -320, 210), (0, -55, 38), 260, 180, 0.0, (1.00, 0.92, 0.85), spread_deg=74.0)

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

    oled_png = generate_oled_texture(os.path.join(TMP_DIR, "oled_ui_3p2.png"))
    emblem_png = generate_lid_emblem_texture(os.path.join(TMP_DIR, "lid_emblem.png"))
    mats = build_materials(oled_png, emblem_png)

    build_owo_pad(mats)
    term_root, hinge_arm_root, lid_root = build_owo_terminal(mats)
    lights = build_studio_environment(mats)
    hand_root, hand_objs = append_medium_hand()

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    scene = bpy.context.scene

    def set_hand_visible(vis: bool):
        for o in hand_objs:
            o.hide_viewport = not vis
            o.hide_render = not vis

    # Verify hand clearances in open mode right away
    set_hinge_pose(hinge_arm_root, lid_root, open_mode=True)
    verify_hand_contact_and_clearances()

    # ------------------------------------------------------------------
    # VIEW 1: 01-open-docked.png
    # Hero 3/4 view open at 112°, showing elevated +12 mm floating 3.2" 4:3 OLED,
    # sculpted twin-barrel brushed-brass/Space-Black gooseneck hinge arms,
    # 3 MX keys, satin-brass Weighted Base, and smoky cyan/violet RGB Diffuser Rim!
    # ------------------------------------------------------------------
    set_hand_visible(False)
    set_hinge_pose(hinge_arm_root, lid_root, open_mode=True)
    mats["oled_bsdf"].inputs["Emission Strength"].default_value = 3.2
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 2.15
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 5.4

    lights["Key_FrontLeft"].data.energy = 1.55
    lights["Fill_Right"].data.energy = 0.92
    lights["Rim_TopRear"].data.energy = 2.60
    lights["Accent_BrassLow"].data.energy = 0.60
    lights["Top_ClosedKey"].data.energy = 0.0
    lights["Hand_WarmKey"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(-256.0, -288.0, 166.0),
        target_mm=(0.0, 6.0, 44.0),
        lens_mm=65.0,
        fstop=18.0,
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP_DIR, "mbp_v08_studio.blend"))
    scene.render.filepath = os.path.join(OUT_DIR, "01-open-docked.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 2: 02-folded-closed.png
    # FOLDED SHUT 3/4 view showing twin-barrel hinge folded cleanly flat over 3-key deck,
    # sleek matte-black top lid w/ subtle debossed OwO emblem, brass hinge accents,
    # Weighted Base, and subtle standby RGB glow!
    # ------------------------------------------------------------------
    set_hand_visible(False)
    set_hinge_pose(hinge_arm_root, lid_root, open_mode=False)
    mats["oled_bsdf"].inputs["Emission Strength"].default_value = 0.0
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 1.05  # Standby RGB glow
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 0.0

    lights["Key_FrontLeft"].data.energy = 1.10
    lights["Fill_Right"].data.energy = 0.85
    lights["Rim_TopRear"].data.energy = 1.15
    lights["Accent_BrassLow"].data.energy = 0.90
    lights["Top_ClosedKey"].data.energy = 0.80  # Off-axis rear-right fill: deep Space Black lid + crisp debossed OwO!
    lights["Hand_WarmKey"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(220.0, -195.0, 124.0),
        target_mm=(0.0, 2.0, 19.0),
        lens_mm=66.0,
        fstop=18.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "02-folded-closed.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 3: 03-hand-scale.png
    # Elevated 3/4 ergonomic view with MediumRightHand resting on the 3 keys —
    # showcasing the massive elevated 3.2" 4:3 screen towering cleanly above the hand!
    # ------------------------------------------------------------------
    set_hinge_pose(hinge_arm_root, lid_root, open_mode=True)
    set_hand_visible(True)
    mats["oled_bsdf"].inputs["Emission Strength"].default_value = 3.3
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 2.05
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 5.4

    lights["Key_FrontLeft"].data.energy = 1.05
    lights["Fill_Right"].data.energy = 0.82
    lights["Rim_TopRear"].data.energy = 2.40
    lights["Accent_BrassLow"].data.energy = 0.55
    lights["Top_ClosedKey"].data.energy = 0.0
    lights["Hand_WarmKey"].data.energy = 0.38

    setup_camera(
        cam_obj,
        loc_mm=(-318.0, -372.0, 268.0),
        target_mm=(-10.0, -34.0, 44.0),
        lens_mm=60.0,
        fstop=20.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "03-hand-scale.png")
    bpy.ops.render.render(write_still=True)

    print("ALL 3 V08 RENDERS COMPLETE:", OUT_DIR)


if __name__ == "__main__":
    main()
