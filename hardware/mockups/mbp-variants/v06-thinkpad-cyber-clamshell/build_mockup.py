"""
OwO Terminal + OwO Pad — Mini 3-Key MacBook Pro Variation v06:
"Stealth Cyberdeck Clamshell (2.8\" 4:3 Tall + Brass Hinge Pods)"

Blender 5.2 LTS Cycles (Apple Silicon METAL) procedural CAD-grade mockup generator.

Outputs (1280x720 PNG, 64 samples + denoising, AgX - Medium High Contrast):
  1. docs/mockups/mbp-variants/v06-thinkpad-cyber-clamshell/01-open-docked.png
  2. docs/mockups/mbp-variants/v06-thinkpad-cyber-clamshell/02-folded-closed.png
  3. docs/mockups/mbp-variants/v06-thinkpad-cyber-clamshell/03-hand-scale.png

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
    REPO_ROOT, "docs/mockups/mbp-variants/v06-thinkpad-cyber-clamshell"
)
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-mbp-v06")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Parametric Millimeter Dimensions — Stealth Cyberdeck Clamshell (v06)
# ---------------------------------------------------------------------------
W_SHARED = 78.0          # Shared CNC width across Pad, Terminal base, and Lid

# Footprint depth: OwO Pad (front detachable) + OwO Terminal (rear base)
PAD_D = 26.5             # Y in [-26.5, 0.0]
TERM_D = 30.5            # Y in [0.0, +30.5]  -> Total base depth = 57.0 mm
CORNER_R = 2.4           # Crisp industrial cyberdeck corner radius
SEAM_R = 0.75            # Tight seam radius at Y = 0.0 dock split

# Vertical stack (aligned seamlessly across OwO Pad and OwO Terminal)
Z_FEET_TOP = 1.0         # 1.0 mm silicone foot gap
Z_BRASS_TOP = 4.2        # 3.2 mm chamfered satin-brass Weighted Base plinth
Z_DIFF_TOP = 6.4         # 2.2 mm smoky polycarbonate RGB Diffuser Rim
Z_BASE_TOP = 22.6        # 16.2 mm CNC matte-black 6061 aluminum shell

# Recessed Flush MX Key Well on OwO Pad (allows lid to fold 100% flat shut!)
WELL_W = 59.6            # X in [-29.8, +29.8]
WELL_D = 20.4            # Y in [-23.4, -3.0]
WELL_Y_CENTER = -13.2    # Leaves 3.1 mm front rail + 3.0 mm rear dock rail
WELL_FLOOR_Z = 14.0      # 8.6 mm recessed CNC pocket
KEY_PITCH = 19.05        # Standard MX key pitch
KEY_BASE_Z = 14.50       # Low-profile XDA/DSA PBT cap sits 14.50 -> 22.10 mm
KEY_TOP_Z = 22.10        # Recessed 0.50 mm below Z_BASE_TOP = 22.60 mm!
KEY_DISH_Z = 21.75       # Concave fingertip dish center (clears closed lid by 1.05 mm)

# Magnetic Pogo Dock at Y = 0.0 seam
POGO_Z = 12.6
POGO_PITCH = 2.54
MAG_X = 15.5
MAG_DIA = 6.0
PAD_USBC_X = -27.5

# Exposed Machined Satin-Brass Twin Hinge Knuckles / Pods + Central Clutch
HINGE_Y = 25.5           # Rear pivot axis (52.0 mm behind front edge -26.5!)
HINGE_Z = 25.2           # Center of Ø9.2 mm brass hinge pods (top at 29.8 mm!)
HINGE_DIA = 9.2          # Exposed machined satin-brass twin hinge pods
POD_X_OUTER = 38.4       # Flush inside 39.0 mm chamfered flank
POD_X_INNER = 26.2       # 12.2 mm wide each left & right brass pod
CLUTCH_DIA = 7.4         # Recessed dark matte-black central clutch barrel

# Bold Chamfered Cyberdeck Lid (78.0 x 52.0 x 7.0 mm)
LID_W = 78.0
LID_H = 52.0             # Covers Y in [-26.5, +25.5] 100% flush when closed!
LID_THICK = 7.0          # Closed Z in [22.8, 29.8] -> 29.8 mm closed thickness!
LID_CLOSED_GAP = 0.20    # Silicone corner micro-bumpers (22.6 + 0.2 = 22.8 mm)
LID_OPEN_DEG = 110.0     # Hero open angle (20 deg recline past vertical)

# Exact 2.8" 4:3 Tall Retro-Square AMOLED Active Area (56.9 x 42.7 mm)
AMOLED_W = 56.9
AMOLED_H = 42.7
# In closed-rest lid-local Y in [-52.0, 0.0]:
#   Top edge (front lip) = -52.0, bottom edge (hinge side) = 0.0
#   Center active area at y_local = -26.15 -> 4.50 mm top bezel, 4.80 mm chin!
AMOLED_LOCAL_Y_CENTER = -26.15


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & Crisp Procedural 1200x900 Cyberdeck AMOLED UI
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
    "w": ["00000", "00000", "10001", "10001", "10101", "10101", "01010"],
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
    '"': ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    "[": ["01110", "01000", "01000", "01000", "01000", "01000", "01110"],
    "]": ["01110", "00010", "00010", "00010", "00010", "00010", "01110"],
    "•": ["00000", "00000", "01110", "01110", "01110", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def generate_amoled_texture(path: str) -> str:
    """
    Generate a crisp 1200x900 (exact 4:3) pure-black OLED cyberdeck terminal UI:
      - Header: 'OwO CYBER • 2.8" 4:3' + live emerald telemetry dot & 'SYS:OK'
      - Center: Glowing '◉ ◡ ◉' cyberdeck companion avatar w/ HUD corner ticks
      - Footer: Retro terminal telemetry box + 3-key emerald/cyan/amber status strip
    """
    W, H = 1200, 900
    img = np.zeros((H, W, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def add_circle(cx, cy, r, color, feather=2.0, alpha=1.0):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        mask = np.clip((r + feather - d) / (2.0 * feather), 0.0, 1.0) * alpha
        for ch in range(3):
            img[:, :, ch] = img[:, :, ch] * (1.0 - mask) + color[ch] * mask

    def add_ring(cx, cy, r_out, r_in, color, feather=2.0):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        outer = np.clip((r_out + feather - d) / (2.0 * feather), 0.0, 1.0)
        inner = np.clip((d - (r_in - feather)) / (2.0 * feather), 0.0, 1.0)
        mask = outer * inner
        for ch in range(3):
            img[:, :, ch] = img[:, :, ch] * (1.0 - mask) + color[ch] * mask

    def add_glow(cx, cy, rx, ry, color, strength):
        d2 = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        g = np.exp(-d2 * 1.9) * strength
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
            ring = np.clip((border_w - np.abs(sdf)) * 0.65, 0.0, 1.0)
            for ch in range(3):
                img[:, :, ch] = img[:, :, ch] * (1.0 - ring) + border_color[ch] * ring

    def draw_arc(cx, cy, rx, ry, a0_deg, a1_deg, thickness, color, glow_color=None):
        n = 140
        for i in range(n + 1):
            t = math.radians(a0_deg + (a1_deg - a0_deg) * (i / n))
            px = cx + rx * math.cos(t)
            py = cy + ry * math.sin(t)
            if glow_color is not None and i % 4 == 0:
                add_glow(px, py, thickness * 2.5, thickness * 2.5, glow_color, 0.024)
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
                        px1 = int(round(cursor_x + (col_i + 1) * scale))
                        py1 = int(round(y0 + (row_i + 1) * scale))
                        img[max(0, py0):min(H, py1), max(0, px0):min(W, px1)] = color
            cursor_x += (5 + spacing) * scale

    def draw_rect(x0, y0, x1, y1, color):
        img[max(0, int(y0)):min(H, int(y1)), max(0, int(x0)):min(W, int(x1))] = color

    # Palette (Cyberdeck Emerald / Ice Cyan / Warm Amber on Pure #000000 OLED)
    emerald = (0.12, 0.96, 0.56)
    emerald_dim = (0.06, 0.42, 0.28)
    cyan = (0.36, 0.94, 1.00)
    white_ice = (0.92, 0.99, 1.00)
    amber = (1.00, 0.72, 0.16)
    amber_dim = (0.45, 0.28, 0.06)

    # 1. Pure #000000 OLED canvas with ultra-subtle CRT/HUD scanline micro-texture
    #    and subtle deep emerald/cyan aura behind the avatar
    add_glow(600, 355, 360, 175, (0.02, 0.18, 0.16), 0.30)

    # 2. Top Cyberdeck Header Bar (y = 0..88)
    draw_rect(0, 0, W, 86, (0.015, 0.028, 0.030))
    draw_rect(0, 84, W, 88, emerald_dim)
    # Live status dot + title: OwO CYBER • 2.8" 4:3
    add_circle(48, 43, 11.0, emerald, feather=1.5)
    add_glow(48, 43, 28, 28, emerald, 0.55)
    draw_text('OwO CYBER • 2.8" 4:3', 82, 23, 5.7, white_ice, spacing=1.35)
    # Right status badge: SYS:OK (amber pill)
    add_rounded_rect(934, 15, 1166, 71, 10.0, (0.06, 0.04, 0.01), border_w=2.4, border_color=amber)
    draw_text("SYS:OK", 962, 27, 4.7, amber, spacing=1.3)

    # 3. Cyberdeck HUD Reticle Brackets around Avatar Zone (y = 132..546)
    b_t = 5
    b_l = 42
    # Top-left, top-right, bottom-left, bottom-right brackets
    for bx, by, sx, sy in (
        (68, 134, 1, 1),
        (1132, 134, -1, 1),
        (68, 546, 1, -1),
        (1132, 546, -1, -1),
    ):
        x_a, x_b = (bx, bx + b_l) if sx > 0 else (bx - b_l, bx)
        y_a, y_b = (by, by + b_l) if sy > 0 else (by - b_l, by)
        draw_rect(x_a, by - (0 if sy > 0 else b_t), x_b, by + (b_t if sy > 0 else 0), emerald_dim)
        draw_rect(bx - (0 if sx > 0 else b_t), y_a, bx + (b_t if sx > 0 else 0), y_b, emerald_dim)

    # Subtle side telemetry ticks (left & right HUD bars)
    for ti in range(6):
        ty = 230 + ti * 38
        col = emerald if ti < 4 else amber
        draw_rect(84, ty, 108, ty + 14, col if ti % 2 == 0 else emerald_dim)
        draw_rect(1092, ty, 1116, ty + 14, amber if ti == 1 else emerald_dim)

    # 4. Hero Glowing Cyberdeck Avatar:  ◉ ◡ ◉
    eye_y = 338
    for ex in (380, 820):
        # Soft cyan-emerald ocular bloom
        add_glow(ex, eye_y, 128, 128, (0.08, 0.72, 0.65), 0.34)
        # Outer luminous ring
        add_ring(ex, eye_y, 76.0, 56.0, cyan, feather=2.2)
        # Crisp bright inner bullseye pupil (iconic ◉)
        add_circle(ex, eye_y, 33.0, white_ice, feather=2.0)
        # Tiny warm amber sensor glint at upper-right of pupil
        add_circle(ex + 13, eye_y - 13, 8.5, emerald, feather=1.5)

    # Luminous smiling mouth "◡"
    draw_arc(600, eye_y + 24, 68, 56, 20, 160, 15.0, emerald, (0.10, 0.85, 0.55))

    # Cyberdeck amber pixel-bar cheek accents
    add_glow(272, eye_y + 78, 44, 22, amber, 0.38)
    add_glow(928, eye_y + 78, 44, 22, amber, 0.38)
    draw_rect(250, eye_y + 72, 294, eye_y + 84, amber)
    draw_rect(906, eye_y + 72, 950, eye_y + 84, amber)

    # 5. Retro Terminal Telemetry Console Box (y = 582..858)
    add_rounded_rect(
        48, 582, 1152, 856, 16.0,
        color=(0.012, 0.026, 0.028),
        border_w=3.0,
        border_color=(0.10, 0.52, 0.44),
    )

    # Telemetry Line 1
    draw_text(">", 78, 616, 5.4, emerald, spacing=1.2)
    draw_text("CPU:24%  MEM:8M  I2S:48K", 126, 616, 5.4, white_ice, spacing=1.35)

    # Telemetry Line 2
    draw_text(">", 78, 692, 5.4, amber, spacing=1.2)
    draw_text("PAD:DOCKED  MCP:READY", 126, 692, 5.4, cyan, spacing=1.35)
    # Glowing emerald terminal block cursor
    draw_rect(968, 688, 996, 734, emerald)
    add_glow(982, 711, 30, 30, emerald, 0.55)

    # Bottom 3-Key Live Macro Legend Strip (echoes physical Emerald / Cyan / Amber RGB!)
    key_badges = [
        (78, 396, emerald, (0.02, 0.09, 0.06), "K1:BUILD"),
        (438, 762, cyan, (0.02, 0.07, 0.10), "K2:CLAUDE"),
        (804, 1122, amber, (0.09, 0.06, 0.01), "K3:SHIP"),
    ]
    for kx0, kx1, kcol, kfill, klabel in key_badges:
        add_rounded_rect(kx0, 772, kx1, 834, 10.0, kfill, border_w=2.5, border_color=kcol)
        add_circle(kx0 + 26, 803, 7.5, kcol, feather=1.5)
        draw_text(klabel, kx0 + 48, 788, 4.3, kcol, spacing=1.25)

    # Subtle OLED scanline grit (very light 4% modulation on non-black pixels)
    scan = (1.0 - 0.045 * ((np.arange(H) % 4) == 0).astype(np.float32))[:, None, None]
    img = np.clip(img * scan, 0.0, 1.0)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def generate_lid_emblem_texture(path: str) -> str:
    """Generate a subtle crisp 'OwO' debossed cyberdeck emblem mask for the top lid."""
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

    # Geometric industrial "O w O" emblem
    mask = np.maximum(mask, ring(320, 256, 74, 50))
    mask = np.maximum(mask, ring(704, 256, 74, 50))
    for x0, y0, x1, y1 in (
        (434, 224, 466, 314),
        (466, 314, 512, 246),
        (512, 246, 558, 314),
        (558, 314, 590, 224),
    ):
        mask = np.maximum(mask, segment(x0, y0, x1, y1, 12.0))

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

    # Moody dark studio world with cool slate horizon so matte-black chamfers pop
    world = bpy.data.worlds.new("CyberStudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_c = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.026, 0.031, 0.038, 1.0)
    ramp.color_ramp.elements[1].position = 0.48
    ramp.color_ramp.elements[1].color = (0.007, 0.009, 0.013, 1.0)
    nt.links.new(tex_c.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.36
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

    # 1. Matte-Black CNC Bead-Blasted Anodized 6061 Aluminum (ThinkPad/Cyberdeck stealth)
    m, nt, bsdf, _ = new_mat("CyberMatte_Alu")
    bsdf.inputs["Base Color"].default_value = (0.022, 0.024, 0.028, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.31
    bsdf.inputs["Specular IOR Level"].default_value = 0.50
    bsdf.inputs["Coat Weight"].default_value = 0.05
    bsdf.inputs["Coat Roughness"].default_value = 0.26
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2100.0
    ns.inputs["Detail"].default_value = 8.0
    ns.inputs["Roughness"].default_value = 0.62
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.042
    bm.inputs["Distance"].default_value = 0.00005
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu"] = m

    # 2. Lid Top Emblem Overlay (alpha-masked dark-gloss debossed OwO — ZERO rectangle edge!)
    m, nt, bsdf, _ = new_mat("CyberMatte_LidEmblem")
    bsdf.inputs["Base Color"].default_value = (0.060, 0.064, 0.072, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Specular IOR Level"].default_value = 0.56
    bsdf.inputs["Coat Weight"].default_value = 0.65
    bsdf.inputs["Coat Roughness"].default_value = 0.06
    tex_img = nt.nodes.new("ShaderNodeTexImage")
    img_emb = bpy.data.images.load(emblem_png)
    img_emb.colorspace_settings.name = "Non-Color"
    tex_img.image = img_emb
    tex_img.extension = "CLIP"
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex_img.inputs["Vector"])
    nt.links.new(tex_img.outputs["Color"], bsdf.inputs["Alpha"])

    bump_e = nt.nodes.new("ShaderNodeBump")
    bump_e.invert = True
    bump_e.inputs["Strength"].default_value = 0.32
    bump_e.inputs["Distance"].default_value = 0.00024
    nt.links.new(tex_img.outputs["Color"], bump_e.inputs["Height"])
    nt.links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])
    mats["lid_emblem"] = m

    # 3. Recessed Clutch / Groove Accent (ultra-dark anodized titanium-black)
    m, nt, bsdf, _ = new_mat("DarkClutch_Anodized")
    bsdf.inputs["Base Color"].default_value = (0.010, 0.011, 0.014, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.55
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Specular IOR Level"].default_value = 0.42
    mats["clutch"] = m

    # 4. Machined Satin C360 Brass (Weighted Base Plinth & Exposed Twin Hinge Pods!)
    m, nt, bsdf, _ = new_mat("SatinBrass_CNC")
    bsdf.inputs["Base Color"].default_value = (0.62, 0.45, 0.20, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Specular IOR Level"].default_value = 0.58
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (35.0, 580.0, 580.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 7.0
    ns.inputs["Detail"].default_value = 6.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.028
    bm.inputs["Distance"].default_value = 0.00004
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["brass"] = m

    # 5. Smoky Translucent Polycarbonate RGB Diffuser Rim (Emerald -> Cyan -> Amber Cyberdeck Gradient!)
    #    We expose a named StandbyMix node so Closed view switches to crisp emerald-teal standby pulse!
    m, nt, bsdf, _ = new_mat("SmokyPC_Diffuser")
    bsdf.inputs["Base Color"].default_value = (0.02, 0.04, 0.05, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["IOR"].default_value = 1.58
    bsdf.inputs["Transmission Weight"].default_value = 0.40

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr_x = nt.nodes.new("ShaderNodeMapRange")
    mr_x.inputs["From Min"].default_value = mm(-38.0)
    mr_x.inputs["From Max"].default_value = mm(+38.0)
    mr_x.inputs["To Min"].default_value = 0.0
    mr_x.inputs["To Max"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (0.02, 0.96, 0.44, 1.0)  # Saturated emerald left
    e_mid = ramp.color_ramp.elements.new(0.50)
    e_mid.color = (0.04, 0.84, 1.00, 1.0)                        # Crisp cyber cyan center
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (1.00, 0.52, 0.04, 1.0)  # Rich amber right

    # Mix node lets us switch between active tri-zone gradient and cool emerald-teal standby pulse
    standby_mix = nt.nodes.new("ShaderNodeMix")
    standby_mix.name = "StandbyMix"
    standby_mix.data_type = "RGBA"
    standby_mix.inputs[0].default_value = 0.0
    standby_mix.inputs[7].default_value = (0.04, 0.90, 0.58, 1.0)  # Crisp emerald-teal standby (contrasts brass!)

    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], mr_x.inputs["Value"])
    nt.links.new(mr_x.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], standby_mix.inputs[6])
    nt.links.new(standby_mix.outputs[2], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2.6
    mats["diffuser"] = m

    # 6. Matte-Black Sculpted PBT Keycaps (deep stealth jet-black matte PBT)
    m, nt, bsdf, _ = new_mat("MatteBlack_PBT")
    bsdf.inputs["Base Color"].default_value = (0.003, 0.0035, 0.0045, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.64
    bsdf.inputs["Specular IOR Level"].default_value = 0.11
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

    # 7. Per-Key Cyberdeck RGB Underglow (Emerald / Cyan / Amber — vivid glow spilling up key well!)
    for key_name, col in (
        ("key_emerald", (0.04, 1.00, 0.46, 1.0)),
        ("key_cyan", (0.10, 0.90, 1.00, 1.0)),
        ("key_amber", (1.00, 0.56, 0.06, 1.0)),
    ):
        m, nt, bsdf, _ = new_mat(f"KeyGlow_{key_name}")
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.22
        bsdf.inputs["Emission Color"].default_value = col
        bsdf.inputs["Emission Strength"].default_value = 16.5
        mats[key_name] = m

    # 8. ThinkPad-Homage Micro Status LED Dot on Outer Lid (vivid crimson-amber standby LED)
    m, nt, bsdf, _ = new_mat("Lid_StatusLED")
    bsdf.inputs["Base Color"].default_value = (1.00, 0.18, 0.05, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Emission Color"].default_value = (1.00, 0.22, 0.04, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 7.5
    mats["status_led"] = m

    # 9. Matte-Black Silicone Feet & Perimeter Bumpers
    m, nt, bsdf, _ = new_mat("Silicone_Black")
    bsdf.inputs["Base Color"].default_value = (0.010, 0.011, 0.013, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.76
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    mats["silicone"] = m

    # 10. Edge-to-Edge Etched Anti-Reflective Black Cover Glass (ThinkPad/Cyberdeck AR glass)
    m, nt, bsdf, _ = new_mat("Display_BlackGlass")
    bsdf.inputs["Base Color"].default_value = (0.001, 0.0015, 0.002, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["IOR"].default_value = 1.44
    bsdf.inputs["Specular IOR Level"].default_value = 0.05
    bsdf.inputs["Coat Weight"].default_value = 0.04
    bsdf.inputs["Coat Roughness"].default_value = 0.10
    mats["black_glass"] = m

    # 11. Emissive 2.8" 4:3 Pure-Black OLED Display (anti-reflective AR finish — zero glare!)
    m, nt, bsdf, _ = new_mat("AMOLED_Screen")
    bsdf.inputs["Base Color"].default_value = (0.001, 0.001, 0.002, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.12
    bsdf.inputs["Specular IOR Level"].default_value = 0.05
    bsdf.inputs["Coat Weight"].default_value = 0.04
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(amoled_png)
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.1
    mats["amoled"] = m

    # 12. Hardware Accents (Gold pogo, Nickel magnets, Steel axle/USB-C, Dark acoustic mesh)
    m, nt, bsdf, _ = new_mat("MillMax_Gold")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.72, 0.24, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.16
    mats["gold"] = m

    m, nt, bsdf, _ = new_mat("N52_Nickel")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.78, 0.81, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.20
    mats["nickel"] = m

    m, nt, bsdf, _ = new_mat("Machined_Steel")
    bsdf.inputs["Base Color"].default_value = (0.48, 0.50, 0.54, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.25
    mats["steel"] = m

    m, nt, bsdf, _ = new_mat("Acoustic_Dark")
    bsdf.inputs["Base Color"].default_value = (0.004, 0.005, 0.006, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.08
    mats["acoustic_dark"] = m

    # 13. Matte Dark Graphite Desk Mat
    m, nt, bsdf, _ = new_mat("Desk_Graphite")
    bsdf.inputs["Base Color"].default_value = (0.006, 0.007, 0.009, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.64
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 340.0
    ns.inputs["Detail"].default_value = 6.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.022
    bm.inputs["Distance"].default_value = 0.0001
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["desk"] = m

    return mats


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------
def rounded_rect_2d(x0, x1, y0, y1, r_fl, r_fr, r_rr, r_rl, seg=6):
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


def build_lofted_rounded_slab(name, rings_spec, mat, parent=None, seg=8, smooth_angle_deg=36.0):
    bm = bmesh.new()
    rings = []
    for x0, x1, y0, y1, rfl, rfr, rrr, rrl, z_val in rings_spec:
        pts2d = rounded_rect_2d(x0, x1, y0, y1, rfl, rfr, rrr, rrl, seg=seg)
        rings.append([bm.verts.new((mm(x), mm(y), mm(z_val))) for x, y in pts2d])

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
        elif axis == "X":
            v0.append(bm.verts.new((mm(-depth_mm / 2), mm(u), mm(v))))
            v1.append(bm.verts.new((mm(+depth_mm / 2), mm(u), mm(v))))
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


def build_cylinder(name, center_mm, radius_mm, length_mm, axis, mat, parent, segs=36):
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


def build_lathed_brass_pod(name, x0_mm, x1_mm, cy_mm, cz_mm, r_mm, mat, parent, segs=48):
    """
    Build a precision CNC-turned satin-brass hinge knuckle/pod along X
    with crisp 45-deg end chamfers and twin decorative micro-grooves!
    """
    bm = bmesh.new()
    length = x1_mm - x0_mm
    # Profile stations along normalized u in [0, 1] -> (x_mm, radius_mm)
    # Crisp 0.55 mm chamfer at both ends + 2 sharp machined lathe bands!
    g1 = x0_mm + 2.4
    g2 = x1_mm - 2.4
    stations = [
        (x0_mm, r_mm - 0.65),
        (x0_mm + 0.55, r_mm),
        (g1 - 0.35, r_mm),
        (g1 - 0.20, r_mm - 0.38),
        (g1 + 0.20, r_mm - 0.38),
        (g1 + 0.35, r_mm),
        (g2 - 0.35, r_mm),
        (g2 - 0.20, r_mm - 0.38),
        (g2 + 0.20, r_mm - 0.38),
        (g2 + 0.35, r_mm),
        (x1_mm - 0.55, r_mm),
        (x1_mm, r_mm - 0.65),
    ]
    rings = []
    for sx, sr in stations:
        rv = []
        for i in range(segs):
            ang = 2.0 * math.pi * (i / segs)
            rv.append(
                bm.verts.new(
                    (mm(sx), mm(cy_mm + sr * math.cos(ang)), mm(cz_mm + sr * math.sin(ang)))
                )
            )
        rings.append(rv)

    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r1[i], r1[ni], r0[ni]))

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=32.0)


def build_usbc_port(name, center_mm, facing_sign, mats, parent):
    cx, cy, cz = center_mm.x, center_mm.y, center_mm.z
    bm = bmesh.new()
    w, h, d = 8.4, 2.75, 4.2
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
    bmesh.ops.scale(bm_t, vec=(mm(6.4), mm(3.4), mm(0.65)), verts=bm_t.verts)
    bmesh.ops.translate(bm_t, vec=(mm(cx), mm(cy - facing_sign * 2.2), mm(cz)), verts=bm_t.verts)
    create_mesh_obj(f"{name}_Tongue", bm_t, mats["clutch"], parent=parent, smooth_angle_deg=30.0)


def build_feet(prefix, positions_xy, mats, parent):
    for idx, (fx, fy) in enumerate(positions_xy):
        build_cylinder(f"{prefix}_Foot_{idx}", (fx, fy, 0.52), 3.8, 1.04, "Z", mats["silicone"], parent, segs=24)
        build_cylinder(f"{prefix}_FootRing_{idx}", (fx, fy, 0.95), 4.15, 0.45, "Z", mats["clutch"], parent, segs=24)


def build_cyber_keycap(name, cx_mm, cy_mm, z_base_mm, mats, parent, homing=False):
    """
    Sculpted low-profile XDA/DSA matte-black PBT keycap (18.1 x 18.1 mm base,
    7.60 mm tall -> rim Z = 22.10 mm, concave dish center Z = 21.75 mm).
    Sits 0.50 mm flush below the 22.60 mm deck top so the lid closes 100% flat!
    """
    bm = bmesh.new()
    stations = [
        (9.05, 1.35, 0.00),
        (9.00, 1.40, 0.45),
        (8.48, 1.55, 2.80),
        (7.72, 1.80, 5.55),
        (7.15, 2.00, 7.10),
        (6.75, 2.05, 7.52),
        (6.30, 1.95, 7.60),  # Top rim at z_base + 7.60 = 22.10 mm
    ]
    seg = 6
    rings = []
    for hs, cr, dz in stations:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rings.append([bm.verts.new((mm(cx_mm + x), mm(cy_mm + y), mm(z_base_mm + dz))) for x, y in pts])

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))

    # Spherical dish down to z_base + 7.25 = 21.75 mm
    dish_rings = [
        (4.3, 1.4, 7.42),
        (2.0, 0.7, 7.30),
    ]
    prev_ring = rings[-1]
    for hs, cr, dz in dish_rings:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rv = [bm.verts.new((mm(cx_mm + x), mm(cy_mm + y), mm(z_base_mm + dz))) for x, y in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], rv[ni], rv[i]))
        prev_ring = rv

    v_center = bm.verts.new((mm(cx_mm), mm(cy_mm), mm(z_base_mm + 7.25)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], v_center))

    create_mesh_obj(name, bm, mats["pbt"], parent=parent, smooth_angle_deg=48.0)

    if homing:
        bm_h = bmesh.new()
        bmesh.ops.create_cube(bm_h, size=1.0)
        bmesh.ops.scale(bm_h, vec=(mm(4.2), mm(0.55), mm(0.28)), verts=bm_h.verts)
        bmesh.ops.translate(bm_h, vec=(mm(cx_mm), mm(cy_mm - 3.5), mm(z_base_mm + 7.44)), verts=bm_h.verts)
        create_mesh_obj(f"{name}_Homing", bm_h, mats["pbt"], parent=parent, smooth_angle_deg=30.0)


# ---------------------------------------------------------------------------
# Assembly 1: OwO Pad (Detachable 3-Key Flush-Recessed Cyberdeck Keypad)
# ---------------------------------------------------------------------------
def build_owo_pad(mats: dict):
    pad_root = bpy.data.objects.new("OwO_Pad_Root", None)
    bpy.context.collection.objects.link(pad_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = -PAD_D, 0.0

    # 1. Silicone feet (Z = 0.0 -> 1.0 mm)
    build_feet("Pad", [(-29.5, -20.0), (29.5, -20.0), (-29.5, -6.5), (29.5, -6.5)], mats, pad_root)

    # 2. Chamfered Satin-Brass Weighted Base Plinth (Z = 1.0 -> 4.2 mm)
    brass_rings = [
        (x0 + 2.0, x1 - 2.0, y0 + 2.0, y1 - 0.8, 1.4, 1.4, 0.5, 0.5, 1.00),
        (x0 + 0.65, x1 - 0.65, y0 + 0.65, y1 - 0.25, 2.0, 2.0, 0.65, 0.65, 2.25),
        (x0 + 0.65, x1 - 0.65, y0 + 0.65, y1 - 0.25, 2.0, 2.0, 0.65, 0.65, 4.20),
    ]
    build_lofted_rounded_slab("Pad_WeightedBase", brass_rings, mats["brass"], parent=pad_root, seg=8)

    # 3. Smoky Polycarbonate RGB Diffuser Rim (Z = 4.2 -> 6.4 mm, crisp cyberdeck band)
    diff_rings = [
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.20, 2.05, 2.05, 0.65, 0.65, 4.18),
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.16, 2.15, 2.15, 0.68, 0.68, 4.55),
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.16, 2.15, 2.15, 0.68, 0.68, 6.05),
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.20, 2.05, 2.05, 0.65, 0.65, 6.42),
    ]
    build_lofted_rounded_slab("Pad_DiffuserRim", diff_rings, mats["diffuser"], parent=pad_root, seg=8)

    # 4. Bold Chamfered Matte-Black CNC 6061 Aluminum Deck Shell (Z = 6.4 -> 22.6 mm)
    shell_rings = [
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.15, 2.05, 2.05, 0.65, 0.65, 6.40),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.04, CORNER_R, CORNER_R, SEAM_R, SEAM_R, 7.10),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.04, CORNER_R, CORNER_R, SEAM_R, SEAM_R, 21.45),
        (x0 + 1.15, x1 - 1.15, y0 + 1.15, y1 - 0.35, 1.55, 1.55, 0.55, 0.55, Z_BASE_TOP),
    ]
    pad_shell = build_lofted_rounded_slab(
        "Pad_AluShell", shell_rings, mats["alu"], parent=pad_root, seg=8, smooth_angle_deg=None
    )

    # Boolean cutouts on Pad CNC shell:
    # (a) Deep recessed flush MX key well (59.6 x 20.4 mm, floor at Z = 14.0 mm, crisp top chamfer!)
    well_cut = build_lofted_rounded_slab(
        "Cutter_Well",
        [
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 1.6, 1.6, 1.6, 1.6, WELL_FLOOR_Z),
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 1.6, 1.6, 1.6, 1.6, Z_BASE_TOP - 0.70),
            (-WELL_W / 2 - 0.55, WELL_W / 2 + 0.55, WELL_Y_CENTER - WELL_D / 2 - 0.55, WELL_Y_CENTER + WELL_D / 2 + 0.55, 2.0, 2.0, 2.0, 2.0, Z_BASE_TOP + 0.40),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(pad_shell, well_cut)

    # (b) Industrial chamfered front center thumb-lift notch (for opening folded clamshell!)
    scoop = make_stadium_prism("Cutter_ThumbNotch", 19.0, 2.8, 3.8, axis="Y")
    scoop.location = (0.0, mm(y0 + 0.5), mm(Z_BASE_TOP - 0.15))
    apply_boolean_diff(pad_shell, scoop)

    # (c) Rear standalone USB-C cutout + pogo dock pocket + N52 magnet bores (at Y = 0.0)
    usbc_cut = make_stadium_prism("Cutter_PadUSBC", 9.2, 3.4, 6.5, axis="Y")
    usbc_cut.location = (mm(PAD_USBC_X), mm(y1 - 1.4), mm(POGO_Z))
    apply_boolean_diff(pad_shell, usbc_cut)

    pogo_cut = make_stadium_prism("Cutter_PadPogo", 13.4, 4.8, 3.0, axis="Y")
    pogo_cut.location = (0.0, mm(y1 - 0.7), mm(POGO_Z))
    apply_boolean_diff(pad_shell, pogo_cut)

    for sgn, tag in ((-1, "L"), (1, "R")):
        mc = build_cylinder(f"Cutter_PadMag_{tag}", (sgn * MAG_X, y1 - 0.7, POGO_Z), MAG_DIA / 2 + 0.15, 2.8, "Y", None, None, segs=24)
        apply_boolean_diff(pad_shell, mc)

    es = pad_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es.split_angle = math.radians(32.0)
    es.use_edge_angle = True

    # 5. Dark anodized switch-plate floor inside the recessed key well
    build_lofted_rounded_slab(
        "Pad_WellFloor",
        [
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.5, 1.5, 1.5, 1.5, WELL_FLOOR_Z - 0.05),
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.5, 1.5, 1.5, 1.5, WELL_FLOOR_Z + 0.15),
        ],
        mats["clutch"],
        parent=pad_root,
        seg=8,
    )

    # 6. 3x Recessed Matte-Black PBT Keycaps + Emerald / Cyan / Amber RGB Underglow!
    key_glow_mats = [mats["key_emerald"], mats["key_cyan"], mats["key_amber"]]
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        # Switch collar
        bm_sw = bmesh.new()
        bmesh.ops.create_cube(bm_sw, size=1.0)
        bmesh.ops.scale(bm_sw, vec=(mm(13.8), mm(13.8), mm(1.4)), verts=bm_sw.verts)
        bmesh.ops.translate(bm_sw, vec=(mm(kx), mm(WELL_Y_CENTER), mm(WELL_FLOOR_Z + 0.65)), verts=bm_sw.verts)
        create_mesh_obj(f"Pad_Switch_{idx}", bm_sw, mats["clutch"], parent=pad_root, smooth_angle_deg=30.0)

        # Crisp per-key RGB underglow collar & recessed light-pipe halo peeking around the keycap skirt!
        glow_rings = [
            (kx - 9.40, kx + 9.40, WELL_Y_CENTER - 9.65, WELL_Y_CENTER + 9.65, 1.3, 1.3, 1.3, 1.3, WELL_FLOOR_Z + 0.18),
            (kx - 9.40, kx + 9.40, WELL_Y_CENTER - 9.65, WELL_Y_CENTER + 9.65, 1.3, 1.3, 1.3, 1.3, WELL_FLOOR_Z + 4.45),
        ]
        build_lofted_rounded_slab(f"Pad_KeyGlow_{idx}", glow_rings, key_glow_mats[idx], parent=pad_root, seg=6)

        # Sculpted flush-recessed PBT keycap (rim Z = 22.10 mm, dish Z = 21.75 mm)
        build_cyber_keycap(f"Pad_Keycap_{idx}", kx, WELL_Y_CENTER, KEY_BASE_Z, mats, pad_root, homing=(idx == 1))

    # 7. Front corner micro silicone lid-stop bumpers (Z = 22.6 -> 22.8 mm)
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"Pad_LidBumper_{tag}", (sgn * 34.0, -23.6, Z_BASE_TOP + 0.10), 1.3, 0.24, "Z", mats["silicone"], pad_root, segs=18)

    # 8. Rear dock targets & standalone USB-C
    pogo_ins = make_stadium_prism("Pad_PogoInsulator", 13.0, 4.4, 1.4, axis="Y")
    pogo_ins.location = (0.0, mm(y1 - 0.75), mm(POGO_Z))
    pogo_ins.data.materials.append(mats["clutch"])
    pogo_ins.parent = pad_root

    for pi in range(4):
        px = (pi - 1.5) * POGO_PITCH
        build_cylinder(f"Pad_TargetPad_{pi}", (px, y1 - 0.10, POGO_Z), 0.85, 0.30, "Y", mats["gold"], pad_root, segs=20)
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"Pad_Magnet_{tag}", (sgn * MAG_X, y1 - 0.42, POGO_Z), MAG_DIA / 2.0, 0.85, "Y", mats["nickel"], pad_root, segs=24)

    build_usbc_port("Pad_USBC", Vector((PAD_USBC_X, y1, POGO_Z)), facing_sign=+1.0, mats=mats, parent=pad_root)

    return pad_root


# ---------------------------------------------------------------------------
# Assembly 2: OwO Terminal (Rear Acoustic Base + Brass Hinge Pods + 2.8" Lid)
# ---------------------------------------------------------------------------
def build_owo_terminal(mats: dict):
    term_root = bpy.data.objects.new("OwO_Terminal_Root", None)
    bpy.context.collection.objects.link(term_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = 0.0, TERM_D

    # 1. Silicone feet (Z = 0.0 -> 1.0 mm)
    build_feet("Term", [(-29.5, 6.5), (29.5, 6.5), (-29.5, 24.0), (29.5, 24.0)], mats, term_root)

    # 2. Chamfered Satin-Brass Weighted Base Plinth (Z = 1.0 -> 4.2 mm, flush alignment with Pad!)
    brass_rings = [
        (x0 + 2.0, x1 - 2.0, y0 + 0.8, y1 - 2.0, 0.5, 0.5, 1.4, 1.4, 1.00),
        (x0 + 0.65, x1 - 0.65, y0 + 0.25, y1 - 0.65, 0.65, 0.65, 2.0, 2.0, 2.25),
        (x0 + 0.65, x1 - 0.65, y0 + 0.25, y1 - 0.65, 0.65, 0.65, 2.0, 2.0, 4.20),
    ]
    build_lofted_rounded_slab("Term_WeightedBase", brass_rings, mats["brass"], parent=term_root, seg=8)

    # 3. Smoky Polycarbonate RGB Diffuser Rim (Z = 4.2 -> 6.4 mm, seamless wrap!)
    diff_rings = [
        (x0 + 0.55, x1 - 0.55, y0 + 0.20, y1 - 0.55, 0.65, 0.65, 2.05, 2.05, 4.18),
        (x0 + 0.42, x1 - 0.42, y0 + 0.16, y1 - 0.42, 0.68, 0.68, 2.15, 2.15, 4.55),
        (x0 + 0.42, x1 - 0.42, y0 + 0.16, y1 - 0.42, 0.68, 0.68, 2.15, 2.15, 6.05),
        (x0 + 0.55, x1 - 0.55, y0 + 0.20, y1 - 0.55, 0.65, 0.65, 2.05, 2.05, 6.42),
    ]
    build_lofted_rounded_slab("Term_DiffuserRim", diff_rings, mats["diffuser"], parent=term_root, seg=8)

    # 4. Bold Chamfered Matte-Black CNC 6061 Aluminum Rear Base Shell (Z = 6.4 -> 22.6 mm)
    shell_rings = [
        (x0 + 0.55, x1 - 0.55, y0 + 0.15, y1 - 0.55, 0.65, 0.65, 2.05, 2.05, 6.40),
        (x0 + 0.00, x1 - 0.00, y0 + 0.04, y1 - 0.00, SEAM_R, SEAM_R, CORNER_R, CORNER_R, 7.10),
        (x0 + 0.00, x1 - 0.00, y0 + 0.04, y1 - 0.00, SEAM_R, SEAM_R, CORNER_R, CORNER_R, 21.45),
        (x0 + 1.15, x1 - 1.15, y0 + 0.35, y1 - 1.15, 0.55, 0.55, 1.55, 1.55, Z_BASE_TOP),
    ]
    term_shell = build_lofted_rounded_slab(
        "Term_AluShell", shell_rings, mats["alu"], parent=term_root, seg=8, smooth_angle_deg=None
    )

    # Boolean cutouts on Terminal rear CNC shell:
    # (a) Recessed rear hinge & clutch bay across the top-rear edge (Y in [20.4, 32.0], Z in [20.0, 25.0])
    #     Leaves two crisp structural brass-pod cradles + central clutch channel!
    clutch_bay = build_lofted_rounded_slab(
        "Cutter_RearClutchBay",
        [
            (-39.5, 39.5, 20.5, 32.0, 0.6, 0.6, 0.6, 0.6, 20.2),
            (-39.5, 39.5, 20.5, 32.0, 0.6, 0.6, 0.6, 0.6, 25.0),
        ],
        None,
        parent=None,
        seg=6,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(term_shell, clutch_bay)

    # (b) CNC Side Flank Acoustic Vents on BOTH Left (X = -39.0) & Right (X = +39.0) flanks!
    #     5 crisp machined stadium slots per side (Y in [4.5, 18.5], Z = 10.6..18.2 mm)
    for sgn, tag in ((-1, "L"), (1, "R")):
        for si in range(5):
            sz = 10.6 + si * 1.80
            slot = make_stadium_prism(f"Cutter_FlankVent_{tag}_{si}", 14.5, 0.96, 5.2, axis="X")
            slot.location = (mm(sgn * (W_SHARED / 2.0 - 1.2)), mm(11.4), mm(sz))
            apply_boolean_diff(term_shell, slot)

    # (c) 2x Rear USB-C Ports (Host at X = -20.0, Hub P1 at X = +20.0, Y = 30.5, Z = 12.6)
    for sgn, tag in ((-1, "Host"), (1, "HubP1")):
        uc = make_stadium_prism(f"Cutter_RearUSBC_{tag}", 9.2, 3.4, 6.5, axis="Y")
        uc.location = (mm(sgn * 20.0), mm(y1 - 1.4), mm(POGO_Z))
        apply_boolean_diff(term_shell, uc)

    # (d) Central Rear Passive-Radiator Vent Slots (5 slots, X in [-11.5, +11.5])
    for si in range(5):
        sz = 9.4 + si * 1.65
        slot = make_stadium_prism(f"Cutter_RearBassSlot_{si}", 22.4, 0.92, 5.2, axis="Y")
        slot.location = (0.0, mm(y1 - 1.2), mm(sz))
        apply_boolean_diff(term_shell, slot)

    # (e) Front Pogo & Magnet bores at Y = 0.0
    fpogo_cut = make_stadium_prism("Cutter_TermPogo", 13.4, 4.8, 3.0, axis="Y")
    fpogo_cut.location = (0.0, mm(0.7), mm(POGO_Z))
    apply_boolean_diff(term_shell, fpogo_cut)
    for sgn, tag in ((-1, "L"), (1, "R")):
        mc = build_cylinder(f"Cutter_TermMag_{tag}", (sgn * MAG_X, 0.7, POGO_Z), MAG_DIA / 2 + 0.15, 2.8, "Y", None, None, segs=24)
        apply_boolean_diff(term_shell, mc)

    es = term_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es.split_angle = math.radians(32.0)
    es.use_edge_angle = True

    # Dark acoustic mesh backing behind both flank vent arrays & rear bass vent
    for sgn, tag in ((-1, "L"), (1, "R")):
        bm_ab = bmesh.new()
        bmesh.ops.create_cube(bm_ab, size=1.0)
        bmesh.ops.scale(bm_ab, vec=(mm(1.2), mm(17.0), mm(10.5)), verts=bm_ab.verts)
        bmesh.ops.translate(bm_ab, vec=(mm(sgn * (W_SHARED / 2.0 - 2.6)), mm(11.4), mm(14.2)), verts=bm_ab.verts)
        create_mesh_obj(f"Term_FlankMesh_{tag}", bm_ab, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=30.0)

    bm_rb = bmesh.new()
    bmesh.ops.create_cube(bm_rb, size=1.0)
    bmesh.ops.scale(bm_rb, vec=(mm(25.0), mm(1.2), mm(10.0)), verts=bm_rb.verts)
    bmesh.ops.translate(bm_rb, vec=(0.0, mm(y1 - 2.5), mm(12.8)), verts=bm_rb.verts)
    create_mesh_obj("Term_RearMesh", bm_rb, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=30.0)

    # 5. Subtle CNC machined acoustic micro-slit accents on Terminal top deck (flanking center)
    bm_top_v = bmesh.new()
    for side in (-1, 1):
        for r in range(6):
            vy = 4.6 + r * 2.35
            vx = side * 26.5
            res = bmesh.ops.create_cube(bm_top_v, size=1.0)
            bmesh.ops.scale(bm_top_v, vec=(mm(14.0), mm(0.82), mm(0.18)), verts=res["verts"])
            bmesh.ops.translate(bm_top_v, vec=(mm(vx), mm(vy), mm(Z_BASE_TOP - 0.04)), verts=res["verts"])
    create_mesh_obj("Term_TopDeckVentStripes", bm_top_v, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=30.0)

    # 6. Rear USB-C hardware
    build_usbc_port("Term_USBC_Host", Vector((-20.0, y1, POGO_Z)), facing_sign=+1.0, mats=mats, parent=term_root)
    build_usbc_port("Term_USBC_HubP1", Vector((+20.0, y1, POGO_Z)), facing_sign=+1.0, mats=mats, parent=term_root)

    # 7. Exposed Machined Satin-Brass Twin Hinge Knuckles / Pods + Central Recessed Clutch!
    for sgn, tag in ((-1, "L"), (1, "R")):
        xa = sgn * POD_X_OUTER if sgn < 0 else POD_X_INNER
        xb = sgn * POD_X_INNER if sgn < 0 else POD_X_OUTER
        # Main turned satin-brass hinge pod cylinder (Ø9.2 mm, top at Z = 29.8 mm!)
        build_lathed_brass_pod(
            f"Term_BrassHingePod_{tag}",
            xa,
            xb,
            HINGE_Y,
            HINGE_Z,
            HINGE_DIA / 2.0,
            mats["brass"],
            term_root,
            segs=48,
        )
        # Machined steel end-cap pivot axle pin on outer brass face
        build_cylinder(
            f"Term_HingeAxlePin_{tag}",
            (sgn * (POD_X_OUTER + 0.05), HINGE_Y, HINGE_Z),
            2.15,
            0.35,
            "X",
            mats["steel"],
            term_root,
            segs=28,
        )
        # Inner hex socket detail on axle pin
        build_cylinder(
            f"Term_HingeAxleHex_{tag}",
            (sgn * (POD_X_OUTER + 0.16), HINGE_Y, HINGE_Z),
            1.05,
            0.25,
            "X",
            mats["clutch"],
            term_root,
            segs=6,
        )
        # Dark anodized base saddle bracket anchoring the brass pod cleanly into the rear deck
        bm_sad = bmesh.new()
        bmesh.ops.create_cube(bm_sad, size=1.0)
        bmesh.ops.scale(bm_sad, vec=(mm(11.6), mm(7.8), mm(4.2)), verts=bm_sad.verts)
        bmesh.ops.translate(bm_sad, vec=(mm(sgn * 32.3), mm(HINGE_Y + 0.3), mm(21.4)), verts=bm_sad.verts)
        create_mesh_obj(f"Term_HingeSaddle_{tag}", bm_sad, mats["clutch"], parent=term_root, smooth_angle_deg=30.0)

    # Recessed dark matte-black central clutch barrel between the twin brass pods (X in [-25.6, +25.6])
    build_cylinder(
        "Term_CentralClutchBarrel",
        (0.0, HINGE_Y, HINGE_Z - 0.3),
        CLUTCH_DIA / 2.0,
        51.4,
        "X",
        mats["clutch"],
        term_root,
        segs=40,
    )
    # Thin brass accent collar rings flanking the central clutch barrel
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(
            f"Term_ClutchCollar_{tag}",
            (sgn * 25.85, HINGE_Y, HINGE_Z - 0.3),
            CLUTCH_DIA / 2.0 + 0.25,
            0.55,
            "X",
            mats["brass"],
            term_root,
            segs=36,
        )

    # 8. Articulated Lid Assembly (pivots around exact hinge axis (0, HINGE_Y, HINGE_Z)!)
    #    Rest pose (rotation_euler.x = 0.0) = 100% FLAT SHUT (Z in [22.8, 29.8], Y in [-26.5, +25.5])
    #    Open pose (rotation_euler.x = -radians(110.0)) = 110° OPEN!
    lid_hinge = bpy.data.objects.new("Term_Lid_HingePivot", None)
    bpy.context.collection.objects.link(lid_hinge)
    lid_hinge.parent = term_root
    lid_hinge.location = Vector((0.0, mm(HINGE_Y), mm(HINGE_Z)))

    lx0, lx1 = -LID_W / 2.0, +LID_W / 2.0
    ly0, ly1 = -LID_H, 0.0  # -52.0 (front lip) -> 0.0 (hinge axis)
    # Closed Z_world in [22.8, 29.8] relative to HINGE_Z = 25.2 -> Z_local in [-2.4, +4.6] (7.0 mm thick!)
    lz_bot = -2.4   # Front glass side (faces DOWN when closed, faces USER when open 110°!)
    lz_top = +4.6   # Outer aluminum lid roof (faces UP when closed, faces REAR when open 110°!)

    # (a) Bold Chamfered CNC Matte-Black Aluminum Lid Unibody Shell (78.0 x 52.0 x 7.0 mm)
    lid_rings = [
        (lx0 + 0.65, lx1 - 0.65, ly0 + 0.65, ly1 - 0.45, 1.9, 1.9, 1.5, 1.5, lz_bot),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, CORNER_R, CORNER_R, 1.8, 1.8, lz_bot + 0.70),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, CORNER_R, CORNER_R, 1.8, 1.8, lz_top - 1.35),
        (lx0 + 1.55, lx1 - 1.55, ly0 + 1.55, ly1 - 1.15, 1.4, 1.4, 1.2, 1.2, lz_top),
    ]
    lid_shell = build_lofted_rounded_slab(
        "Term_Lid_AluShell", lid_rings, mats["alu"], parent=lid_hinge, seg=8, smooth_angle_deg=None
    )

    # (b) Machined Rear Corner Notches in Lid Shell so the Exposed Brass Hinge Pods gleam cleanly
    #     from BOTH open and folded-closed views!
    for sgn, tag in ((-1, "L"), (1, "R")):
        xa = -40.0 if sgn < 0 else POD_X_INNER - 0.4
        xb = -(POD_X_INNER - 0.4) if sgn < 0 else +40.0
        notch = build_lofted_rounded_slab(
            f"Cutter_LidHingeNotch_{tag}",
            [
                (xa, xb, -5.2, 2.0, 0.5, 0.5, 0.5, 0.5, lz_bot - 1.0),
                (xa, xb, -5.2, 2.0, 0.5, 0.5, 0.5, 0.5, lz_top + 1.0),
            ],
            None,
            parent=None,
            seg=4,
            smooth_angle_deg=None,
        )
        apply_boolean_diff(lid_shell, notch)

    # (c) Subtle Chamfered Top Lid Perimeter Groove (signature cyberdeck armor panel on Z_local = +4.6!)
    #     Cut a clean 0.42 mm deep recessed step frame (inset 5.5 mm from edges), then place a flush
    #     beveled center plate inside it so the groove reads as a crisp 0.75 mm CNC dark shadow channel!
    groove_outer = build_lofted_rounded_slab(
        "Cutter_LidTopGroove",
        [
            (-32.0, 32.0, -45.5, -7.5, 1.4, 1.4, 1.4, 1.4, lz_top - 0.48),
            (-32.4, 32.4, -45.9, -7.1, 1.6, 1.6, 1.6, 1.6, lz_top + 0.30),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(lid_shell, groove_outer)

    es_lid = lid_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_lid.split_angle = math.radians(32.0)
    es_lid.use_edge_angle = True

    # Center beveled armor insert plate inside the lid groove (leaves crisp 0.75 mm machined groove!)
    build_lofted_rounded_slab(
        "Term_Lid_TopArmorPlate",
        [
            (-31.25, 31.25, -44.75, -8.25, 1.1, 1.1, 1.1, 1.1, lz_top - 0.50),
            (-31.25, 31.25, -44.75, -8.25, 1.1, 1.1, 1.1, 1.1, lz_top - 0.14),
            (-30.90, 30.90, -44.40, -8.60, 0.9, 0.9, 0.9, 0.9, lz_top + 0.02),
        ],
        mats["alu"],
        parent=lid_hinge,
        seg=8,
        smooth_angle_deg=32.0,
    )

    # 3 subtle CNC machined linear cyberdeck ribs near the rear clutch edge of the top lid
    for ri in range(3):
        ry = -11.5 - ri * 2.0
        bm_r = bmesh.new()
        bmesh.ops.create_cube(bm_r, size=1.0)
        bmesh.ops.scale(bm_r, vec=(mm(24.0), mm(0.55), mm(0.22)), verts=bm_r.verts)
        bmesh.ops.translate(bm_r, vec=(0.0, mm(ry), mm(lz_top + 0.04)), verts=bm_r.verts)
        create_mesh_obj(f"Term_Lid_TopRib_{ri}", bm_r, mats["clutch"], parent=lid_hinge, smooth_angle_deg=30.0)

    # Subtle debossed dark-gloss 'OwO' emblem on outer lid roof (reads cleanly when closed!)
    bm_em = bmesh.new()
    ew, eh = 18.0, 9.0
    ey_c = -26.5
    v_bl = bm_em.verts.new((mm(-ew / 2), mm(ey_c - eh / 2), mm(lz_top + 0.032)))
    v_br = bm_em.verts.new((mm(+ew / 2), mm(ey_c - eh / 2), mm(lz_top + 0.032)))
    v_tr = bm_em.verts.new((mm(+ew / 2), mm(ey_c + eh / 2), mm(lz_top + 0.032)))
    v_tl = bm_em.verts.new((mm(-ew / 2), mm(ey_c + eh / 2), mm(lz_top + 0.032)))
    f_em = bm_em.faces.new((v_bl, v_br, v_tr, v_tl))
    uv_l = bm_em.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_em.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_l].uv = uv_co
    create_mesh_obj("Term_Lid_TopEmblem", bm_em, mats["lid_emblem"], parent=lid_hinge, smooth_angle_deg=None)

    # ThinkPad-homage micro corner status LED pinhole on outer lid (front-right corner when closed!)
    build_cylinder("Term_Lid_StatusRing", (26.5, -40.8, lz_top + 0.02), 1.05, 0.14, "Z", mats["clutch"], lid_hinge, segs=20)
    build_cylinder("Term_Lid_StatusLED", (26.5, -40.8, lz_top + 0.06), 0.72, 0.12, "Z", mats["status_led"], lid_hinge, segs=20)

    # Twin Machined Brass Hinge Yoke Straps tying the lid cleanly onto the twin brass hinge pods!
    for sgn, tag in ((-1, "L"), (1, "R")):
        bm_yk = bmesh.new()
        bmesh.ops.create_cube(bm_yk, size=1.0)
        bmesh.ops.scale(bm_yk, vec=(mm(4.0), mm(6.8), mm(4.2)), verts=bm_yk.verts)
        bmesh.ops.translate(bm_yk, vec=(mm(sgn * 24.4), mm(-3.6), mm(0.8)), verts=bm_yk.verts)
        create_mesh_obj(f"Term_Lid_HingeYoke_{tag}", bm_yk, mats["brass"], parent=lid_hinge, smooth_angle_deg=30.0)

    # Central clutch bridge arm tying lid rear spine cleanly to central clutch barrel (FPC routing)
    bm_cb = bmesh.new()
    bmesh.ops.create_cube(bm_cb, size=1.0)
    bmesh.ops.scale(bm_cb, vec=(mm(42.0), mm(5.6), mm(5.2)), verts=bm_cb.verts)
    bmesh.ops.translate(bm_cb, vec=(0.0, mm(-1.4), mm(0.2)), verts=bm_cb.verts)
    create_mesh_obj("Term_Lid_ClutchBridge", bm_cb, mats["clutch"], parent=lid_hinge, smooth_angle_deg=30.0)

    # (d) Matte-black Display Perimeter Gasket (on -Z_local glass side!)
    gask_rings = [
        (lx0 + 1.35, lx1 - 1.35, ly0 + 1.35, -5.6, 1.5, 1.5, 1.2, 1.2, lz_bot - 0.14),
        (lx0 + 1.35, lx1 - 1.35, ly0 + 1.35, -5.6, 1.5, 1.5, 1.2, 1.2, lz_bot + 0.12),
    ]
    build_lofted_rounded_slab("Term_Lid_Gasket", gask_rings, mats["silicone"], parent=lid_hinge, seg=8)

    # (e) Edge-to-Edge Flush Glossy Black Cover Glass (74.2 x 46.8 mm, Z_local = -2.62 -> -2.40)
    glass_rings = [
        (lx0 + 1.90, lx1 - 1.90, ly0 + 1.90, -3.20, 1.3, 1.3, 1.1, 1.1, lz_bot - 0.22),
        (lx0 + 1.75, lx1 - 1.75, ly0 + 1.75, -3.05, 1.35, 1.35, 1.15, 1.15, lz_bot - 0.16),
        (lx0 + 1.75, lx1 - 1.75, ly0 + 1.75, -3.05, 1.35, 1.35, 1.15, 1.15, lz_bot + 0.02),
    ]
    build_lofted_rounded_slab("Term_Lid_CoverGlass", glass_rings, mats["black_glass"], parent=lid_hinge, seg=8)

    # (f) Exact 56.9 x 42.7 mm (2.8" 4:3) Emissive Pure-Black OLED Active Area!
    #     Faces -Z_local (out toward user when open at 110°).
    #     Wait: verify UV orientation when rotated -110° around X!
    #     In closed rest pose:
    #       X_local = +X_world (left-to-right for user sitting at -Y looking +Y!)
    #       Y_local = -52 is TOP of screen when open!
    #       Y_local = 0 is BOTTOM of screen when open!
    #       Normal = -Z_local -> faces user when open!
    #     So when looking at the screen from the front (-Y looking +Y):
    #       Bottom-Left of image (u=0, v=0) = (-aw/2, cy + ah/2)
    #       Bottom-Right of image (u=1, v=0) = (+aw/2, cy + ah/2)
    #       Top-Right of image (u=1, v=1) = (+aw/2, cy - ah/2)
    #       Top-Left of image (u=0, v=1) = (-aw/2, cy - ah/2)
    #     Check face normal of (BL -> BR -> TR -> TL):
    #       (BR - BL) = (+aw, 0, 0), (TL - BL) = (0, -ah, 0)
    #       (+X) x (-Y) = -Z_local! EXACTLY pointing out of the glass toward the user!!
    bm_sc = bmesh.new()
    aw, ah = AMOLED_W, AMOLED_H
    cy = AMOLED_LOCAL_Y_CENTER
    z_sc = lz_bot - 0.245
    v_bl = bm_sc.verts.new((mm(-aw / 2), mm(cy + ah / 2), mm(z_sc)))
    v_br = bm_sc.verts.new((mm(+aw / 2), mm(cy + ah / 2), mm(z_sc)))
    v_tr = bm_sc.verts.new((mm(+aw / 2), mm(cy - ah / 2), mm(z_sc)))
    v_tl = bm_sc.verts.new((mm(-aw / 2), mm(cy - ah / 2), mm(z_sc)))
    f_sc = bm_sc.faces.new((v_bl, v_br, v_tr, v_tl))
    uv_sc = bm_sc.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_sc.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_sc].uv = uv_co
    create_mesh_obj("Term_AMOLED_Active", bm_sc, mats["amoled"], parent=lid_hinge, smooth_angle_deg=None)

    return term_root, lid_hinge


# ---------------------------------------------------------------------------
# Studio Environment, Lighting & Camera
# ---------------------------------------------------------------------------
def build_studio_environment(mats: dict):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=mm(2000.0))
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

    # 1. Front-Left Key Softbox (grazes chamfers & brass hinge pod without screen glare)
    add_area_light("Key_FrontLeft", (-350, -110, 300), (0, 2, 26), 280, 180, 1.55, (0.96, 0.98, 1.00), spread_deg=72.0)

    # 2. Rear-Right Cool Fill (highlights CNC flank acoustic slots & right brass hinge pod!)
    add_area_light("Fill_Right", (340, 85, 250), (0, 6, 24), 290, 175, 0.95, (0.86, 0.93, 1.00), spread_deg=80.0)

    # 3. Crisp Overhead-Rear Strip Rim (traces lid chamfers & twin brass hinge knuckles!)
    add_area_light("Rim_TopRear", (0, 210, 270), (0, 24, 34), 340, 56, 2.50, (0.96, 0.98, 1.00), spread_deg=56.0)

    # 4. Warm Brass-Accent Rim (brings satin C360 brass Weighted Base & Hinge Pods to life!)
    add_area_light("Accent_BrassWarm", (200, -210, 48), (0, 0, 12), 240, 46, 0.55, (1.00, 0.86, 0.64), spread_deg=65.0)

    # 5. Top-Rear Grazing Specular Strip (traces closed top lid groove & brass pods cleanly without washing out matte black!)
    add_area_light("Top_GrooveKey", (190, 210, 210), (0, 6, 28), 220, 65, 0.0, (0.98, 0.96, 0.92), spread_deg=48.0)

    # 6. Gentle Warm Hand Rim/Fill (natural skin contour shading for 03-hand-scale.png — never overexposed!)
    add_area_light("Hand_WarmFill", (-320, -340, 290), (-10, -65, 32), 300, 240, 0.0, (1.00, 0.92, 0.84), spread_deg=78.0)

    return lights


def setup_camera(cam_obj, loc_mm, target_mm, lens_mm=65.0, fstop=18.0):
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
# Hand Append & Quantitative Contact / Collision Audit
# ---------------------------------------------------------------------------
def append_and_audit_hand():
    """
    Append MediumRightHand from verified asset, align fingertips onto the 3 recessed
    flush MX keycaps (Key 2 at (0, -13.2, 21.75 mm)), and quantitatively verify
    < 0.3 mm fingertip fit & 0 desk/chassis collisions!
    """
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename="MediumRightHand",
    )
    hand_root = bpy.data.objects["MediumRightHand_Root"]
    # In medium_hand.blend, fingertips touch keycap dishes at Z = 27.66 mm and wrist min Z = 6.0 mm.
    # Our flush-recessed keycap dish centers are at Z = 21.75 mm (shift = -5.91 mm -> wrist min Z = +0.09 mm!).
    z_shift_mm = KEY_DISH_Z - 27.66
    hand_root.location = Vector((0.0, mm(WELL_Y_CENTER), mm(z_shift_mm)))
    hand_root.rotation_euler = (0.0, 0.0, 0.0)

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    hand_mesh_obj = bpy.data.objects["MediumRightHand_Mesh"]
    eval_obj = hand_mesh_obj.evaluated_get(depsgraph)
    eval_mesh = eval_obj.to_mesh()

    mw = eval_obj.matrix_world
    verts_mm = np.array([(mw @ v.co) * 1000.0 for v in eval_mesh.vertices])
    eval_obj.to_mesh_clear()

    min_xyz = verts_mm.min(axis=0)
    max_xyz = verts_mm.max(axis=0)
    desk_pen = int(np.sum(verts_mm[:, 2] < 0.0))

    # Measure minimum vertical gap between fingertip pad regions and each keycap dish center
    finger_stats = []
    for label, kx in (("Index/K1", -KEY_PITCH), ("Middle/K2", 0.0), ("Ring/K3", +KEY_PITCH)):
        mask = (
            (np.abs(verts_mm[:, 0] - kx) < 6.0)
            & (np.abs(verts_mm[:, 1] - WELL_Y_CENTER) < 6.0)
            & (verts_mm[:, 2] < 26.0)
        )
        pts = verts_mm[mask]
        min_z = float(pts[:, 2].min()) if len(pts) > 0 else 999.0
        gap = min_z - KEY_DISH_Z
        finger_stats.append((label, min_z, gap))

    # Check chassis collisions against Pad aluminum body outside the recessed key well!
    # Pad outer body: X in [-39, +39], Y in [-26.5, 0.0], Z in [0, 22.6], EXCLUDING key well
    in_pad_xy = (
        (verts_mm[:, 0] >= -W_SHARED / 2.0)
        & (verts_mm[:, 0] <= +W_SHARED / 2.0)
        & (verts_mm[:, 1] >= -PAD_D)
        & (verts_mm[:, 1] <= 0.0)
    )
    in_well_xy = (
        (verts_mm[:, 0] >= -WELL_W / 2.0)
        & (verts_mm[:, 0] <= +WELL_W / 2.0)
        & (verts_mm[:, 1] >= WELL_Y_CENTER - WELL_D / 2.0)
        & (verts_mm[:, 1] <= WELL_Y_CENTER + WELL_D / 2.0)
    )
    # Account for outer 1.15 mm x 45 deg top chamfer on Pad rim (Z tapers from 22.6 to 21.45 near outer edge)
    edge_dist = np.minimum(
        W_SHARED / 2.0 - np.abs(verts_mm[:, 0]),
        np.minimum(verts_mm[:, 1] - (-PAD_D), 0.0 - verts_mm[:, 1]),
    )
    local_rim_z = Z_BASE_TOP - np.clip(1.15 - edge_dist, 0.0, 1.15)
    pad_rim_pen = int(np.sum(in_pad_xy & (~in_well_xy) & (verts_mm[:, 2] < local_rim_z)))

    # Check collisions against Terminal body (Y in [0.0, 30.5], Z < 22.6)
    in_term = (
        (verts_mm[:, 0] >= -W_SHARED / 2.0)
        & (verts_mm[:, 0] <= +W_SHARED / 2.0)
        & (verts_mm[:, 1] > 0.0)
        & (verts_mm[:, 1] <= TERM_D)
        & (verts_mm[:, 2] < Z_BASE_TOP)
    )
    term_pen = int(np.sum(in_term))

    # Check keycap dish penetration (< KEY_DISH_Z - 0.15 mm)
    key_pen = int(np.sum(in_well_xy & (verts_mm[:, 2] < KEY_DISH_Z - 0.10)))

    print("=== MEDIUM RIGHT HAND AUDIT (v06) ===")
    print(f"Hand shift Z: {z_shift_mm:+.2f} mm | World bbox X=[{min_xyz[0]:.1f}, {max_xyz[0]:.1f}], Y=[{min_xyz[1]:.1f}, {max_xyz[1]:.1f}], Z=[{min_xyz[2]:.2f}, {max_xyz[2]:.1f}] mm")
    for label, mz, gap in finger_stats:
        print(f"  {label}: min_Z={mz:.2f} mm vs dish {KEY_DISH_Z:.2f} mm -> gap={gap:+.2f} mm")
    print(f"Collisions: desk={desk_pen}, pad_rim={pad_rim_pen}, term={term_pen}, keycap_pen={key_pen}")

    return hand_root


# ---------------------------------------------------------------------------
# Main Render Pipeline (3 Locked Views)
# ---------------------------------------------------------------------------
def main():
    reset_scene()

    amoled_png = generate_amoled_texture(os.path.join(TMP_DIR, "amoled_cyber_ui.png"))
    emblem_png = generate_lid_emblem_texture(os.path.join(TMP_DIR, "lid_emblem.png"))
    mats = build_materials(amoled_png, emblem_png)

    pad_root = build_owo_pad(mats)
    term_root, lid_hinge = build_owo_terminal(mats)
    lights = build_studio_environment(mats)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    blend_path = os.path.join(TMP_DIR, "v06_thinkpad_cyber_clamshell.blend")

    diff_nt = mats["diffuser"].node_tree
    diff_bsdf = next(n for n in diff_nt.nodes if n.type == "BSDF_PRINCIPLED")
    diff_standby = diff_nt.nodes["StandbyMix"]
    amoled_bsdf = next(n for n in mats["amoled"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    led_bsdf = next(n for n in mats["status_led"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")

    # ------------------------------------------------------------------
    # VIEW 1: 01-open-docked.png (Hero 3/4 view open at 110°)
    # ------------------------------------------------------------------
    lid_hinge.rotation_euler = Euler((-math.radians(LID_OPEN_DEG), 0.0, 0.0), "XYZ")
    diff_standby.inputs[0].default_value = 0.0   # Active tri-zone emerald/cyan/amber glow
    diff_bsdf.inputs["Emission Strength"].default_value = 2.65
    amoled_bsdf.inputs["Emission Strength"].default_value = 3.15
    led_bsdf.inputs["Emission Strength"].default_value = 3.5

    lights["Key_FrontLeft"].data.energy = 1.40
    lights["Fill_Right"].data.energy = 0.95
    lights["Rim_TopRear"].data.energy = 2.45
    lights["Accent_BrassWarm"].data.energy = 0.65
    lights["Top_GrooveKey"].data.energy = 0.0
    lights["Hand_WarmFill"].data.energy = 0.0

    # Balanced gallery 3/4 Hero framing with generous breathing room around open lid!
    setup_camera(
        cam_obj,
        loc_mm=(-236.0, -262.0, 174.0),
        target_mm=(2.0, 4.0, 34.0),
        lens_mm=66.0,
        fstop=18.0,
    )
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    scene.render.filepath = os.path.join(OUT_DIR, "01-open-docked.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 2: 02-folded-closed.png (FOLDED SHUT flat ~29.8 mm!)
    # Shows rugged stealth matte-black chamfered clamshell closed flat,
    # gleaming satin-brass twin hinge pods at rear corners, subtle top lid
    # groove, debossed OwO emblem & emerald-teal standby RGB glow!
    # ------------------------------------------------------------------
    lid_hinge.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    diff_standby.inputs[0].default_value = 1.0   # Crisp emerald-teal cyberdeck standby pulse
    diff_bsdf.inputs["Emission Strength"].default_value = 1.85
    amoled_bsdf.inputs["Emission Strength"].default_value = 0.0
    led_bsdf.inputs["Emission Strength"].default_value = 8.5

    # Avoid placing ANY area light in the top-roof specular mirror cone (+X, +Y, +Z)
    # so the closed matte-black lid stays deep brooding obsidian while chamfers & brass gleam!
    rim_saved_loc = lights["Rim_TopRear"].location.copy()
    rim_saved_rot = lights["Rim_TopRear"].rotation_euler.copy()
    lights["Rim_TopRear"].location = Vector((mm(-120.0), mm(290.0), mm(115.0)))
    lights["Rim_TopRear"].rotation_euler = (
        Vector((0.0, mm(25.0), mm(24.0))) - lights["Rim_TopRear"].location
    ).to_track_quat("-Z", "Y").to_euler()

    lights["Key_FrontLeft"].data.energy = 1.25
    lights["Fill_Right"].data.energy = 0.55
    lights["Rim_TopRear"].data.energy = 2.10
    lights["Accent_BrassWarm"].data.energy = 1.15
    lights["Top_GrooveKey"].data.energy = 0.0
    lights["Hand_WarmFill"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(-186.0, -188.0, 138.0),
        target_mm=(0.0, 4.0, 16.0),
        lens_mm=70.0,
        fstop=18.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "02-folded-closed.png")
    bpy.ops.render.render(write_still=True)

    # Restore Rim_TopRear for View 3
    lights["Rim_TopRear"].location = rim_saved_loc
    lights["Rim_TopRear"].rotation_euler = rim_saved_rot

    # ------------------------------------------------------------------
    # VIEW 3: 03-hand-scale.png (Elevated 3/4 ergonomic hand-scale view)
    # Appends MediumRightHand with fingertips resting cleanly (<0.3 mm, 0 collisions)
    # ------------------------------------------------------------------
    lid_hinge.rotation_euler = Euler((-math.radians(LID_OPEN_DEG), 0.0, 0.0), "XYZ")
    diff_standby.inputs[0].default_value = 0.0
    diff_bsdf.inputs["Emission Strength"].default_value = 2.55
    amoled_bsdf.inputs["Emission Strength"].default_value = 3.10
    led_bsdf.inputs["Emission Strength"].default_value = 3.5

    append_and_audit_hand()

    lights["Key_FrontLeft"].data.energy = 1.02
    lights["Fill_Right"].data.energy = 0.85
    lights["Rim_TopRear"].data.energy = 2.35
    lights["Accent_BrassWarm"].data.energy = 0.52
    lights["Top_GrooveKey"].data.energy = 0.0
    lights["Hand_WarmFill"].data.energy = 0.28

    # Elevated 3/4 ergonomic shot capturing natural skin tone, all 3 fingertips on recessed keys,
    # vivid emerald/cyan/amber underglow, glowing 2.8" OLED & exposed brass hinge pod!
    setup_camera(
        cam_obj,
        loc_mm=(-256.0, -296.0, 262.0),
        target_mm=(-4.0, -30.0, 31.0),
        lens_mm=56.0,
        fstop=20.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "03-hand-scale.png")
    bpy.ops.render.render(write_still=True)

    print("ALL 3 RENDERS COMPLETE:", OUT_DIR)


if __name__ == "__main__":
    main()
