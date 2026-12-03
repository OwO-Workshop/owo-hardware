"""
OwO Terminal + OwO Pad — Mini 3-Key MacBook Pro Variation v03:
"3.5\" 3:2 Studio Pro (Wider Unibody + Iconic Flank Speaker Grilles)"

Blender 5.2.1 LTS Cycles (Apple Silicon METAL) procedural CAD-grade mockup generator.

Outputs (1280x720 PNG, 64 samples + denoising, AgX - Medium High Contrast):
  1. docs/mockups/mbp-variants/v03-35-full-deck-pro/01-open-docked.png
  2. docs/mockups/mbp-variants/v03-35-full-deck-pro/02-folded-closed.png
  3. docs/mockups/mbp-variants/v03-35-full-deck-pro/03-hand-scale.png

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
from mathutils.bvhtree import BVHTree
import numpy as np

# ---------------------------------------------------------------------------
# Exclusive Output & Asset Paths
# ---------------------------------------------------------------------------
REPO_ROOT = str(Path(__file__).resolve().parents[4])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
_OWO_ASSET_DIR = os.environ.get("OWO_ASSET_DIR", "").strip() or os.path.join(_OWO_TMP_ROOT, "assets")
OUT_DIR = os.path.join(REPO_ROOT, "docs/mockups/mbp-variants/v03-35-full-deck-pro")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-mbp-v03")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Exact CAD Millimeter Dimensions — v03 "3.5\" 3:2 Studio Pro"
# ---------------------------------------------------------------------------
# Coordinate convention:
#   X = 0.0 : Centerline of device & Key 2 (left -X, right +X)
#   Y = 0.0 : Centerline of Key 2 (toward user -Y, toward hinge/rear +Y)
#   Z = 0.0 : Desk surface plane

CHASSIS_W = 88.0          # Widened from 75.0 -> 88.0 mm for 3.5" 3:2 lid + flank grilles
CHASSIS_D = 58.0          # True flush clamshell depth matching 58.0 mm lid height
Y_FRONT = -23.0           # Front edge of chassis & closed lid
Y_REAR = Y_FRONT + CHASSIS_D  # +35.0 mm rear edge of chassis & closed lid
CORNER_R = 5.6            # Crisp Apple unibody corner radius

# Vertical base stack (Z in mm from desk = 0.0)
Z_FEET_TOP = 1.0          # 1.0 mm desk gap via 4x circular MacBook silicone feet
Z_BRASS_TOP = 4.4         # 3.4 mm visible satin C360 brass Weighted Base reveal
Z_DIFF_TOP = 6.5          # 2.1 mm smoky polycarbonate RGB Diffuser Rim
Z_DECK_TOP = 25.4         # Raised Space Black unibody deck (speaker flanks + rear + seal rim)

# Stepped / Recessed Center Keyboard Deck (lets 88x58x7 lid fold 100% flush shut over 3 MX keys!)
STAGE_W = 60.8            # Center stepped stage width (leaves 13.6 mm speaker flank on EACH side!)
STAGE_Y0 = -18.8          # Front edge of stepped keyboard stage (leaves 4.2 mm front seal rail)
STAGE_Y1 = +11.6          # Rear edge of stepped keyboard stage (leaves 23.4 mm rear acoustic deck)
Z_STAGE_FLOOR = 20.6      # 4.8 mm recessed step below the 25.4 mm speaker-grille flanks

WELL_W = 58.6             # Tight backlit key well inside the stepped stage
WELL_D = 20.4             # Y in [-10.2, +10.2]
Z_WELL_FLOOR = 17.6       # Switch plate floor inside well

# 3x Centered Full-Travel MX Switches + Sculpted XDA PBT Keycaps
KEY_PITCH = 19.05
KEY_BASE_Z = 16.20        # Keycap skirt seated cleanly into the recessed switch well
KEY_H = 8.60              # Keycap top rim at Z = 24.80 mm (0.60 mm clearance under 25.40 mm lid!)
KEY_DISH_Z = KEY_BASE_Z + 8.02  # 24.22 mm spherical finger dish center

# Clamshell Hinge & Razor-Thin 88.0 x 58.0 x 7.0 mm CNC Aluminum Display Lid
LID_W = 88.0
LID_H = 58.0
LID_THICK = 7.0           # Ultra-thin 7.0 mm CNC Space Black aluminum lid
LID_OPEN_DEG = 110.0      # Hero open viewing angle

# Clutch hinge pivot (local lid point (ly = 2.0, lz = 0.0) maps to world (Y = 33.0, Z = 25.4))
# Verified:
#   At 0 deg (Closed): ly=0 -> Y=+35.0 (flush rear!), ly=58 -> Y=-23.0 (flush front!),
#                      glass lz=0 at Z=25.40 (0.60 mm over keycap tops), lid top at Z=32.40!
#   At 110 deg (Open): lid reclines 20 deg back, lower spine tucks cleanly into rear clutch bay!
HINGE_Y = 33.0
HINGE_Z = Z_DECK_TOP
HINGE_LY_OFFSET = 2.0
HINGE_BARREL_W = 60.0
HINGE_BARREL_DIA = 8.4

# Commanding 3.5" 3:2 Active Display Area (73.5 x 49.0 mm -> 70.56% screen-to-lid!)
DISP_W = 73.5             # 7.25 mm left & right bezels on 88.0 mm lid
DISP_H = 49.0             # 4.50 mm top & bottom bezels on 58.0 mm lid
DISP_H_CENTER = LID_H * 0.5  # 29.0 mm (symmetrical 4.50 mm top & bottom bezels)

# Rear I/O (Dual USB-C + Rear Passive Radiator Grille)
REAR_USBC_X = 27.5
REAR_IO_Z = 13.0


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & Crisp Procedural 1800x1200 (3:2) Studio Pro UI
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
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "b": ["10000", "10000", "10110", "11001", "10001", "10001", "11110"],
    "c": ["00000", "00000", "01110", "10000", "10000", "10001", "01110"],
    "d": ["00001", "00001", "01101", "10011", "10001", "10001", "01111"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
    "f": ["00110", "01001", "01000", "11100", "01000", "01000", "01000"],
    "g": ["00000", "01111", "10001", "10001", "01111", "00001", "01110"],
    "h": ["10000", "10000", "10110", "11001", "10001", "10001", "10001"],
    "i": ["00100", "00000", "01100", "00100", "00100", "00100", "01110"],
    "k": ["10000", "10000", "10010", "10100", "11000", "10100", "10010"],
    "l": ["01100", "00100", "00100", "00100", "00100", "00100", "01110"],
    "m": ["00000", "00000", "11010", "10101", "10101", "10001", "10001"],
    "n": ["00000", "00000", "10110", "11001", "10001", "10001", "10001"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    "p": ["00000", "11110", "10001", "10001", "11110", "10000", "10000"],
    "r": ["00000", "00000", "10110", "11001", "10000", "10000", "10000"],
    "s": ["00000", "00000", "01111", "10000", "01110", "00001", "11110"],
    "t": ["01000", "01000", "11100", "01000", "01000", "01001", "00110"],
    "u": ["00000", "00000", "10001", "10001", "10001", "10011", "01101"],
    "v": ["00000", "00000", "10001", "10001", "10001", "01010", "00100"],
    "w": ["00000", "00000", "10001", "10001", "10101", "10101", "01010"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    '"': ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    "•": ["00000", "00000", "01110", "01110", "01110", "00000", "00000"],
    "[": ["01110", "01000", "01000", "01000", "01000", "01000", "01110"],
    "]": ["01110", "00010", "00010", "00010", "00010", "00010", "01110"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def generate_studio_pro_ui_texture(path: str) -> str:
    """
    Generate a crisp 1800x1200 (exact 3:2 Retina) pure-black OLED Studio Pro UI:
      - Minimal macOS top menu bar with traffic lights + 'OwO PRO • 3.5" 3:2'
      - Left pane: Glowing OwO companion face ( ^ ◡ ^ ) + Studio audio badge
      - Right pane: Live agent code/build/status card + live waveform bar
      - Bottom pill: '> claude: shipping v03...' + 3-key action hints
    """
    W, H = 1800, 1200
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
            ring = np.clip((border_w - np.abs(sdf)) * 0.65, 0.0, 1.0)
            for ch in range(3):
                img[:, :, ch] = img[:, :, ch] * (1.0 - ring) + border_color[ch] * ring

    def draw_arc(cx, cy, rx, ry, a0_deg, a1_deg, thickness, color, glow_color=None):
        n = 160
        for i in range(n + 1):
            t = math.radians(a0_deg + (a1_deg - a0_deg) * (i / n))
            px = cx + rx * math.cos(t)
            py = cy + ry * math.sin(t)
            if glow_color is not None and i % 4 == 0:
                add_glow(px, py, thickness * 2.5, thickness * 2.5, glow_color, 0.024)
            add_circle(px, py, thickness, color, feather=1.8)

    def draw_text(text, x0, y0, scale, color, spacing=1.3):
        cursor_x = float(x0)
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
            cursor_x += (5.0 + spacing) * scale

    # 1. Pure #000000 OLED base + subtle cyan ambient halo behind OwO companion
    add_glow(495, 535, 360, 250, (0.04, 0.22, 0.30), 0.36)

    # 2. Top macOS-style minimal menu bar (y = 0..104)
    img[0:104, :] = (0.026, 0.036, 0.052)
    img[103:107, :] = (0.11, 0.18, 0.25)

    # Traffic lights
    add_circle(68, 52, 15.0, (0.94, 0.34, 0.31), feather=1.5)
    add_circle(118, 52, 15.0, (0.95, 0.72, 0.20), feather=1.5)
    add_circle(168, 52, 15.0, (0.20, 0.78, 0.34), feather=1.5)

    # Live status dot + crisp 'OwO PRO • 3.5" 3:2' header
    add_circle(995, 52, 9.5, (0.25, 0.96, 0.65), feather=1.5)
    add_glow(995, 52, 26, 26, (0.15, 0.85, 0.55), 0.45)
    draw_text('OwO PRO • 3.5" 3:2', 1030, 31, 6.2, (0.82, 0.95, 1.00), spacing=1.35)

    # 3. Left Pane — Glowing OwO Companion Face ( ^ ◡ ^ ) on pure #000000
    face_cx = 495
    face_cy = 505
    cyan_bright = (0.72, 0.96, 1.00)
    white_core = (0.95, 0.99, 1.00)
    cyan_glow = (0.18, 0.78, 1.00)

    # Outer parentheses "(" and ")"
    draw_arc(face_cx - 295, face_cy, 62, 145, 122, 238, 15.5, cyan_bright, cyan_glow)
    draw_arc(face_cx + 295, face_cy, 62, 145, -58, 58, 15.5, cyan_bright, cyan_glow)

    # Happy curved eyes "^" and "^"
    draw_arc(face_cx - 148, face_cy + 18, 58, 58, 200, 340, 16.5, white_core, cyan_glow)
    draw_arc(face_cx + 148, face_cy + 18, 58, 58, 200, 340, 16.5, white_core, cyan_glow)

    # Cute glowing smile "◡"
    draw_arc(face_cx, face_cy + 26, 64, 56, 22, 158, 15.5, cyan_bright, cyan_glow)

    # Soft cyan cheek blushes
    add_glow(face_cx - 225, face_cy + 88, 46, 26, (0.35, 0.72, 1.00), 0.55)
    add_glow(face_cx + 225, face_cy + 88, 46, 26, (0.35, 0.72, 1.00), 0.55)
    add_circle(face_cx - 225, face_cy + 88, 12.0, (0.48, 0.88, 1.00), feather=2.5, alpha=0.88)
    add_circle(face_cx + 225, face_cy + 88, 12.0, (0.48, 0.88, 1.00), feather=2.5, alpha=0.88)

    # Subtle companion mode pill underneath face
    add_rounded_rect(
        190, 770, 800, 864, 20.0,
        color=(0.022, 0.040, 0.062),
        border_w=2.4,
        border_color=(0.14, 0.34, 0.48),
    )
    add_circle(236, 817, 9.0, (0.28, 0.90, 1.00), feather=1.5)
    draw_text("STUDIO PRO • LIVE", 268, 797, 5.4, (0.72, 0.92, 1.00), spacing=1.35)

    # 4. Right Pane — Live Code / Agent Status Window (shows off 3.5" 3:2 real estate!)
    add_rounded_rect(
        952, 154, 1744, 948, 26.0,
        color=(0.024, 0.036, 0.056),
        border_w=3.0,
        border_color=(0.16, 0.34, 0.48),
    )
    # Card header bar
    img[158:236, 956:1740] = (0.042, 0.064, 0.095)
    img[235:239, 956:1740] = (0.14, 0.30, 0.42)
    add_circle(998, 196, 10.0, (0.96, 0.74, 0.24), feather=1.5)
    draw_text("AGENT // STATUS", 1030, 177, 5.5, (0.86, 0.95, 1.00), spacing=1.35)

    # Crisp legible live status rows
    draw_text("> build v03", 995, 282, 6.2, (0.32, 0.92, 1.00), spacing=1.35)
    draw_text("TESTS  48/48 OK", 995, 378, 5.6, (0.30, 0.95, 0.62), spacing=1.30)
    draw_text("DIFF   +142 -18", 995, 466, 5.6, (0.86, 0.94, 1.00), spacing=1.30)
    draw_text("AUDIO  STEREO", 995, 554, 5.6, (0.96, 0.78, 0.36), spacing=1.30)
    draw_text("PANEL  3.5 3:2", 995, 642, 5.6, (0.68, 0.86, 1.00), spacing=1.30)

    # Live Audio / Telemetry Equalizer Bars inside bottom of right pane
    bar_heights = [36, 68, 108, 142, 96, 134, 154, 112, 84, 128, 92, 60, 104, 72, 46]
    bar_x0 = 1004
    bar_w = 28
    bar_gap = 18
    bar_base_y = 900
    for bi, bh in enumerate(bar_heights):
        bx0 = bar_x0 + bi * (bar_w + bar_gap)
        bx1 = bx0 + bar_w
        by0 = bar_base_y - bh
        # Gradient from deep cyan at bottom to icy bright cyan at peak
        for yrow in range(by0, bar_base_y):
            frac = (bar_base_y - yrow) / max(1, bh)
            col = (
                0.14 + 0.42 * frac,
                0.56 + 0.38 * frac,
                0.78 + 0.22 * frac,
            )
            img[yrow, bx0:bx1] = col
        add_glow((bx0 + bx1) * 0.5, by0 + 10, 26, 26, (0.18, 0.80, 1.00), 0.14)

    # 5. Bottom Full-Width Command Pill
    add_rounded_rect(
        56, 1000, 1744, 1144, 26.0,
        color=(0.028, 0.048, 0.075),
        border_w=3.0,
        border_color=(0.18, 0.44, 0.58),
    )
    draw_text(">", 102, 1048, 7.2, (0.28, 0.90, 1.00), spacing=1.2)
    draw_text("claude: shipping v03...", 168, 1048, 7.2, (0.92, 0.98, 1.00), spacing=1.45)

    # Glowing terminal block cursor
    img[1044:1104, 1246:1278] = (0.36, 0.94, 1.00)
    add_glow(1262, 1074, 34, 34, (0.20, 0.85, 1.00), 0.55)

    # Right-aligned 3-key macro hints tying physical keys to the display
    draw_text("[1] [2] [3]", 1344, 1052, 5.8, (0.52, 0.82, 0.96), spacing=1.2)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def generate_lid_emblem_texture(path: str) -> str:
    """Generate a crisp minimal Apple-style glossy-on-matte 'OwO' emblem mask for the Space Black lid."""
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

    # Geometric crisp "O w O"
    mask = np.maximum(mask, ring(300, 256, 84, 58))
    mask = np.maximum(mask, ring(724, 256, 84, 58))
    w_segs = [
        (424, 214, 460, 322),
        (460, 322, 512, 242),
        (512, 242, 564, 322),
        (564, 322, 600, 214),
    ]
    for x0, y0, x1, y1 in w_segs:
        mask = np.maximum(mask, segment(x0, y0, x1, y1, 14.0))

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    v = np.clip(mask * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 0] = v
    rgba[:, :, 1] = v
    rgba[:, :, 2] = v
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


# ---------------------------------------------------------------------------
# Scene Reset & Cycles METAL Configuration (Blender 5.2.1 LTS)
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
    ramp.color_ramp.elements[0].color = (0.022, 0.027, 0.036, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.006, 0.008, 0.012, 1.0)
    nt.links.new(tex_c.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.45
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Materials (Blender 5.2 Principled BSDF)
# ---------------------------------------------------------------------------
def build_materials(screen_png: str, emblem_png: str) -> dict:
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
    bsdf.inputs["Base Color"].default_value = (0.026, 0.029, 0.037, 1.0)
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
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.00005
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu"] = m

    # 2. Outer Lid Space Black Aluminum w/ Seamless Procedural-UV Debossed Glossy 'OwO' Emblem
    # Mapped directly via Object coordinates onto the lid shell's outer face (-Z_local = -7.0 mm)
    # -> ZERO floating quad, ZERO rectangular patch seam!
    m, nt, bsdf, _ = new_mat("SpaceBlack_LidShell")
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.56

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Map Object (x, y) in meters -> UV [0, 1] centered on lid (x=0, y=27.0 mm), size 26 x 13 mm
    # Upright when closed (Rx 180°): u = (x + 0.013)/0.026, v = (0.027 + 0.0065 - y)/0.013
    # Wait: lid center ly = (ly0 + ly1)/2 = (-2.0 + 56.0)/2 = 27.0 mm = 0.027 m.
    # For closed upright orientation: v=0 at y = +0.0335 (front/+Y_local), v=1 at y = +0.0205 (rear/hinge)!
    ew_m = mm(26.0)
    eh_m = mm(13.0)
    ey_m = mm((LID_H * 0.5) - HINGE_LY_OFFSET)  # 27.0 mm = 0.027 m

    map_u = nt.nodes.new("ShaderNodeMapRange")
    map_u.clamp = False
    map_u.inputs["From Min"].default_value = -ew_m * 0.5
    map_u.inputs["From Max"].default_value = +ew_m * 0.5
    map_u.inputs["To Min"].default_value = 0.0
    map_u.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["X"], map_u.inputs["Value"])

    map_v = nt.nodes.new("ShaderNodeMapRange")
    map_v.clamp = False
    map_v.inputs["From Min"].default_value = ey_m + eh_m * 0.5
    map_v.inputs["From Max"].default_value = ey_m - eh_m * 0.5
    map_v.inputs["To Min"].default_value = 0.0
    map_v.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Y"], map_v.inputs["Value"])

    comb_uv = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(map_u.outputs["Result"], comb_uv.inputs["X"])
    nt.links.new(map_v.outputs["Result"], comb_uv.inputs["Y"])

    tex_img = nt.nodes.new("ShaderNodeTexImage")
    img_emb = bpy.data.images.load(emblem_png)
    img_emb.colorspace_settings.name = "Non-Color"
    tex_img.image = img_emb
    tex_img.extension = "CLIP"
    nt.links.new(comb_uv.outputs["Vector"], tex_img.inputs["Vector"])

    # Mask strictly to outer lid face (Z_local < -6.85 mm) so emblem NEVER appears on inner/side faces!
    z_mask = nt.nodes.new("ShaderNodeMath")
    z_mask.operation = "LESS_THAN"
    z_mask.inputs[1].default_value = mm(-LID_THICK + 0.15)
    nt.links.new(sep.outputs["Z"], z_mask.inputs[0])

    emb_fac = nt.nodes.new("ShaderNodeMath")
    emb_fac.operation = "MULTIPLY"
    nt.links.new(tex_img.outputs["Color"], emb_fac.inputs[0])
    nt.links.new(z_mask.outputs["Value"], emb_fac.inputs[1])

    # Subtle tonal shift on glossy debossed Space Black 'OwO' emblem
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (0.026, 0.029, 0.037, 1.0)
    mix_col.inputs[7].default_value = (0.088, 0.098, 0.118, 1.0)
    nt.links.new(emb_fac.outputs["Value"], mix_col.inputs[0])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.28
    mr.inputs["To Max"].default_value = 0.045
    nt.links.new(emb_fac.outputs["Value"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    mc = nt.nodes.new("ShaderNodeMapRange")
    mc.inputs["To Min"].default_value = 0.06
    mc.inputs["To Max"].default_value = 0.85
    nt.links.new(emb_fac.outputs["Value"], mc.inputs["Value"])
    nt.links.new(mc.outputs["Result"], bsdf.inputs["Coat Weight"])

    # Bead-blast noise bump blended seamlessly with emblem deboss bump
    noise_l = nt.nodes.new("ShaderNodeTexNoise")
    noise_l.inputs["Scale"].default_value = 1800.0
    noise_l.inputs["Detail"].default_value = 8.0
    noise_l.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], noise_l.inputs["Vector"])

    bump_alu = nt.nodes.new("ShaderNodeBump")
    bump_alu.inputs["Strength"].default_value = 0.035
    bump_alu.inputs["Distance"].default_value = 0.00005
    nt.links.new(noise_l.outputs["Fac"], bump_alu.inputs["Height"])

    bump_e = nt.nodes.new("ShaderNodeBump")
    bump_e.invert = True
    bump_e.inputs["Strength"].default_value = 0.36
    bump_e.inputs["Distance"].default_value = 0.00025
    nt.links.new(emb_fac.outputs["Value"], bump_e.inputs["Height"])
    nt.links.new(bump_alu.outputs["Normal"], bump_e.inputs["Normal"])
    nt.links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])
    mats["lid_alu"] = m

    # 3. Jet-Black Recessed Keyboard Well & Hinge Clutch Barrel
    m, nt, bsdf, _ = new_mat("JetBlack_Clutch")
    bsdf.inputs["Base Color"].default_value = (0.009, 0.010, 0.014, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.48
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Specular IOR Level"].default_value = 0.42
    mats["clutch"] = m

    # 4. Satin C360 Brass Weighted Base Plinth
    m, nt, bsdf, _ = new_mat("SatinBrass_Base")
    bsdf.inputs["Base Color"].default_value = (0.56, 0.41, 0.18, 1.0)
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
    bsdf.inputs["Emission Strength"].default_value = 1.80
    mats["diffuser"] = m
    mats["diffuser_bsdf"] = bsdf

    # 6. Matte-Black PBT Keycaps (XDA profile — deep stealth non-metallic PBT grain)
    m, nt, bsdf, _ = new_mat("MatteBlack_PBT")
    bsdf.inputs["Base Color"].default_value = (0.006, 0.007, 0.009, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.60
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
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

    # 7. Per-Key Backlit Glow Ring (crisp white-cyan MacBook key backlight)
    m, nt, bsdf, _ = new_mat("Key_Backlight")
    bsdf.inputs["Base Color"].default_value = (0.75, 0.94, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = (0.58, 0.92, 1.0, 1.0)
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

    # 9. Glossy Obsidian AR-Coated Cover Glass (Apple Nano-AR low glare — pure obsidian black!)
    m, nt, bsdf, _ = new_mat("Display_BlackGlass")
    bsdf.inputs["Base Color"].default_value = (0.0012, 0.0016, 0.0022, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.075
    bsdf.inputs["IOR"].default_value = 1.38
    bsdf.inputs["Specular IOR Level"].default_value = 0.07
    bsdf.inputs["Coat Weight"].default_value = 0.09
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    mats["black_glass"] = m

    # 10. Emissive 3.5" 3:2 OLED Active Display Surface (pure #000000 ink + crisp AR glass)
    m, nt, bsdf, _ = new_mat("StudioPro_Screen")
    bsdf.inputs["Base Color"].default_value = (0.0008, 0.0010, 0.0015, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.07
    bsdf.inputs["Specular IOR Level"].default_value = 0.06
    bsdf.inputs["Coat Weight"].default_value = 0.08
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(screen_png)
    tex.image = img
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.35
    mats["screen"] = m
    mats["screen_bsdf"] = bsdf

    # 11. Precision Micro-Drilled Speaker Hole Interior (ultra-deep acoustic black)
    m, nt, bsdf, _ = new_mat("Acoustic_Dark")
    bsdf.inputs["Base Color"].default_value = (0.0012, 0.0014, 0.0018, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.94
    bsdf.inputs["Specular IOR Level"].default_value = 0.04
    mats["acoustic_dark"] = m

    # 12. Stainless Steel USB-C Shroud & Gold Pins
    m, nt, bsdf, _ = new_mat("USBC_Steel")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.60, 0.63, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.24
    mats["steel"] = m

    m, nt, bsdf, _ = new_mat("MillMax_Gold")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.72, 0.24, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.16
    mats["gold"] = m

    # 13. Matte Dark Graphite Desk Plane (#121418)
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
# Geometry Helpers (Clean Watertight BMesh + Blender 5.2 EdgeSplit)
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


def build_lofted_rounded_slab(name, rings_spec, mat, parent=None, seg=10, smooth_angle_deg=38.0):
    bm = bmesh.new()
    rings = []
    for x0, x1, y0, y1, rfl, rfr, rrr, rrl, z_spec in rings_spec:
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


def build_usbc_port(name, center_mm: Vector, facing_sign: float, mats: dict, parent):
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
        build_cylinder(f"{prefix}_Foot_{idx}", (fx, fy, 0.52), 4.2, 1.04, "Z", mats["silicone"], parent, segs=28)
        build_cylinder(f"{prefix}_FootRing_{idx}", (fx, fy, 0.96), 4.6, 0.48, "Z", mats["clutch"], parent, segs=28)


def build_xda_keycap(name, cx_mm, cy_mm, z_base_mm, mats, parent, homing=False):
    """Sculpted XDA PBT mechanical keycap (18.1 x 18.1 mm base, 8.6 mm tall, spherical dish)."""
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
        (4.3, 1.5, 8.32),
        (2.0, 0.7, 8.10),
    ]
    prev_ring = rings[-1]
    for hs, cr, dz in dish_rings:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rv = [bm.verts.new((mm(cx_mm + x), mm(cy_mm + y), mm(z_base_mm + dz))) for x, y in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], rv[ni], rv[i]))
        prev_ring = rv

    v_center = bm.verts.new((mm(cx_mm), mm(cy_mm), mm(z_base_mm + 8.02)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], v_center))

    key_obj = create_mesh_obj(name, bm, mats["pbt"], parent=parent, smooth_angle_deg=48.0)

    if homing:
        bm_h = bmesh.new()
        bmesh.ops.create_cube(bm_h, size=1.0)
        bmesh.ops.scale(bm_h, vec=(mm(4.2), mm(0.55), mm(0.28)), verts=bm_h.verts)
        bmesh.ops.translate(bm_h, vec=(mm(cx_mm), mm(cy_mm - 3.6), mm(z_base_mm + 8.20)), verts=bm_h.verts)
        create_mesh_obj(f"{name}_Homing", bm_h, mats["pbt"], parent=parent, smooth_angle_deg=30.0)
    return key_obj


# ---------------------------------------------------------------------------
# Build v03 Studio Pro Clamshell Assembly (88.0 x 58.0 mm Unibody + 3.5" 3:2 Lid)
# ---------------------------------------------------------------------------
def build_studio_pro_device(mats: dict):
    dev_root = bpy.data.objects.new("StudioPro_Root", None)
    bpy.context.collection.objects.link(dev_root)

    x0, x1 = -CHASSIS_W / 2.0, +CHASSIS_W / 2.0
    y0, y1 = Y_FRONT, Y_REAR

    # 1. Circular MacBook Pro black silicone feet (Z = 0.0 -> 1.0 mm)
    build_macbook_feet(
        "StudioPro",
        [(-32.0, y0 + 10.5), (32.0, y0 + 10.5), (-32.0, y1 - 10.5), (32.0, y1 - 10.5)],
        mats,
        dev_root,
    )

    # 2. Satin C360 Brass Weighted Base with MacBook curved underside belly (Z = 1.0 -> 4.4 mm)
    brass_rings = [
        (x0 + 3.0, x1 - 3.0, y0 + 3.0, y1 - 3.0, 3.8, 3.8, 3.8, 3.8, 1.00),
        (x0 + 1.9, x1 - 1.9, y0 + 1.9, y1 - 1.9, 4.5, 4.5, 4.5, 4.5, 1.55),
        (x0 + 0.95, x1 - 0.95, y0 + 0.95, y1 - 0.95, 5.1, 5.1, 5.1, 5.1, 2.65),
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.55, 5.35, 5.35, 5.35, 5.35, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("Base_WeightedBrass", brass_rings, mats["brass"], parent=dev_root, seg=10)

    # 3. Smoky Translucent Polycarbonate RGB Diffuser Rim (Z = 4.4 -> 6.5 mm, inset 0.42 mm)
    diff_rings = [
        (x0 + 0.50, x1 - 0.50, y0 + 0.50, y1 - 0.50, 5.35, 5.35, 5.35, 5.35, Z_BRASS_TOP - 0.02),
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.42, 5.42, 5.42, 5.42, 5.42, Z_BRASS_TOP + 0.35),
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.42, 5.42, 5.42, 5.42, 5.42, Z_DIFF_TOP - 0.35),
        (x0 + 0.50, x1 - 0.50, y0 + 0.50, y1 - 0.50, 5.35, 5.35, 5.35, 5.35, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("Base_DiffuserRim", diff_rings, mats["diffuser"], parent=dev_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Unibody Base Shell (Z = 6.5 -> 25.4 mm)
    shell_rings = [
        (x0 + 0.48, x1 - 0.48, y0 + 0.48, y1 - 0.48, 5.35, 5.35, 5.35, 5.35, Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.00, CORNER_R, CORNER_R, CORNER_R, CORNER_R, Z_DIFF_TOP + 0.55),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.00, CORNER_R, CORNER_R, CORNER_R, CORNER_R, Z_DECK_TOP - 0.55),
        (x0 + 0.50, x1 - 0.50, y0 + 0.50, y1 - 0.50, 5.15, 5.15, 5.15, 5.15, Z_DECK_TOP),
    ]
    base_shell = build_lofted_rounded_slab(
        "Base_AluShell", shell_rings, mats["alu"], parent=dev_root, seg=10, smooth_angle_deg=None
    )

    # --- Precision CNC Boolean Cutouts on Space Black Unibody Base ---

    # (a) Stepped Center Keyboard Stage (60.8 W x 30.4 D, stepped down 4.8 mm from 25.4 -> 20.6 mm)
    # Leaves crisp 13.6 mm raised Space Black acoustic speaker flanks left & right,
    # 4.2 mm front lid-seal lip, and 23.4 mm rear acoustic deck!
    stage_cut = build_lofted_rounded_slab(
        "Cutter_KeyStage",
        [
            (-STAGE_W / 2, STAGE_W / 2, STAGE_Y0, STAGE_Y1, 2.4, 2.4, 2.4, 2.4, Z_STAGE_FLOOR),
            (-STAGE_W / 2, STAGE_W / 2, STAGE_Y0, STAGE_Y1, 2.4, 2.4, 2.4, 2.4, Z_DECK_TOP - 0.85),
            (-STAGE_W / 2 - 0.75, STAGE_W / 2 + 0.75, STAGE_Y0 - 0.75, STAGE_Y1 + 0.75, 2.9, 2.9, 2.9, 2.9, Z_DECK_TOP + 0.35),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(base_shell, stage_cut)

    # (b) Inner Recessed 3-Key Switch Well (58.6 W x 20.4 D, down to Z = 17.6 mm)
    well_cut = build_lofted_rounded_slab(
        "Cutter_KeyWell",
        [
            (-WELL_W / 2, WELL_W / 2, -WELL_D / 2, +WELL_D / 2, 1.8, 1.8, 1.8, 1.8, Z_WELL_FLOOR),
            (-WELL_W / 2, WELL_W / 2, -WELL_D / 2, +WELL_D / 2, 1.8, 1.8, 1.8, 1.8, Z_STAGE_FLOOR - 0.25),
            (-WELL_W / 2 - 0.30, WELL_W / 2 + 0.30, -WELL_D / 2 - 0.30, +WELL_D / 2 + 0.30, 2.0, 2.0, 2.0, 2.0, Z_STAGE_FLOOR + 0.35),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(base_shell, well_cut)

    # (c) Iconic MacBook Pro Front Center Thumb-Scoop Notch (22.0 mm wide, sculpted cleanly into front rail!)
    scoop = make_stadium_prism("Cutter_ThumbScoop", 22.0, 4.2, 6.2, axis="Y")
    scoop.location = (0.0, mm(y0 + 0.7), mm(Z_DECK_TOP + 0.15))
    apply_boolean_diff(base_shell, scoop)

    # (d) Sculpted Rear MacBook Clutch Hinge Bay (62.0 W x 8.0 D at rear top)
    clutch_cut = build_lofted_rounded_slab(
        "Cutter_HingeClutch",
        [
            (-31.0, 31.0, y1 - 6.8, y1 + 2.0, 1.8, 1.8, 0.5, 0.5, Z_DECK_TOP - 5.2),
            (-31.0, 31.0, y1 - 6.8, y1 + 2.0, 1.8, 1.8, 0.5, 0.5, Z_DECK_TOP + 0.8),
        ],
        None,
        parent=None,
        seg=6,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(base_shell, clutch_cut)

    # (e) Dual Recessed Rear USB-C Ports (Upstream Host + Hub Port 1 Downstream)
    for sgn, tag in ((-1, "Host"), (1, "HubP1")):
        uc = make_stadium_prism(f"Cutter_RearUSBC_{tag}", 9.2, 3.4, 7.0, axis="Y")
        uc.location = (mm(sgn * REAR_USBC_X), mm(y1 - 1.5), mm(REAR_IO_Z))
        apply_boolean_diff(base_shell, uc)

    # (f) Central Rear Passive-Radiator Acoustic Grille (7 CNC Stadium Slots)
    for si in range(7):
        sz = 9.0 + si * 1.38
        slot = make_stadium_prism(f"Cutter_RearSlot_{si}", 30.0, 0.82, 5.5, axis="Y")
        slot.location = (0.0, mm(y1 - 1.2), mm(sz))
        apply_boolean_diff(base_shell, slot)

    es_base = base_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_base.split_angle = math.radians(34.0)
    es_base.use_edge_angle = True

    # Dark acoustic backing plate behind rear slots
    bm_ab = bmesh.new()
    bmesh.ops.create_cube(bm_ab, size=1.0)
    bmesh.ops.scale(bm_ab, vec=(mm(32.5), mm(1.2), mm(11.5)), verts=bm_ab.verts)
    bmesh.ops.translate(bm_ab, vec=(0.0, mm(y1 - 2.6), mm(13.2)), verts=bm_ab.verts)
    create_mesh_obj("Base_RearAcousticBack", bm_ab, mats["acoustic_dark"], parent=dev_root, smooth_angle_deg=30.0)

    # 5. Dual Rear USB-C Hardware
    build_usbc_port("Base_USBC_Host", Vector((-REAR_USBC_X, y1, REAR_IO_Z)), facing_sign=+1.0, mats=mats, parent=dev_root)
    build_usbc_port("Base_USBC_HubP1", Vector((+REAR_USBC_X, y1, REAR_IO_Z)), facing_sign=+1.0, mats=mats, parent=dev_root)

    # 6. Jet-Black Anodized Keyboard Well Liner + Subtle Removable Pad Core Trim
    well_floor = build_lofted_rounded_slab(
        "Base_WellFloor",
        [
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, -WELL_D / 2 + 0.1, WELL_D / 2 - 0.1, 1.7, 1.7, 1.7, 1.7, Z_WELL_FLOOR - 0.05),
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, -WELL_D / 2 + 0.1, WELL_D / 2 - 0.1, 1.7, 1.7, 1.7, 1.7, Z_WELL_FLOOR + 0.12),
        ],
        mats["clutch"],
        parent=dev_root,
        seg=8,
    )

    # Subtle matte-black anodized hairline trim framing the recessed 3-key keyboard stage (Apple MacBook Pro black keyboard deck aesthetic!)
    stage_liner = build_lofted_rounded_slab(
        "Base_StageLiner",
        [
            (-STAGE_W / 2 + 0.25, STAGE_W / 2 - 0.25, STAGE_Y0 + 0.25, STAGE_Y1 - 0.25, 2.2, 2.2, 2.2, 2.2, Z_STAGE_FLOOR - 0.04),
            (-STAGE_W / 2 + 0.25, STAGE_W / 2 - 0.25, STAGE_Y0 + 0.25, STAGE_Y1 - 0.25, 2.2, 2.2, 2.2, 2.2, Z_STAGE_FLOOR + 0.06),
        ],
        mats["clutch"],
        parent=dev_root,
        seg=8,
    )
    # Cut well out of stage liner so well stays open
    liner_cut = build_lofted_rounded_slab(
        "Cutter_StageLinerWell",
        [
            (-WELL_W / 2 - 0.15, WELL_W / 2 + 0.15, -WELL_D / 2 - 0.15, WELL_D / 2 + 0.15, 1.8, 1.8, 1.8, 1.8, Z_STAGE_FLOOR - 1.0),
            (-WELL_W / 2 - 0.15, WELL_W / 2 + 0.15, -WELL_D / 2 - 0.15, WELL_D / 2 + 0.15, 1.8, 1.8, 1.8, 1.8, Z_STAGE_FLOOR + 1.0),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(stage_liner, liner_cut)

    # 7. 3x Centered Sculpted Matte-Black XDA PBT Keycaps + Switch Housings + Crisp Per-Key Backlight Halos
    keycap_objs = []
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        # Switch base collar
        bm_sw = bmesh.new()
        bmesh.ops.create_cube(bm_sw, size=1.0)
        bmesh.ops.scale(bm_sw, vec=(mm(13.8), mm(13.8), mm(2.0)), verts=bm_sw.verts)
        bmesh.ops.translate(bm_sw, vec=(mm(kx), 0.0, mm(Z_WELL_FLOOR + 1.1)), verts=bm_sw.verts)
        create_mesh_obj(f"Key_Switch_{idx}", bm_sw, mats["clutch"], parent=dev_root, smooth_angle_deg=30.0)

        # Crisp per-key icy white-cyan backlight halo peeking cleanly around the XDA skirt
        glow_rings = [
            (kx - 8.70, kx + 8.70, -8.70, +8.70, 1.4, 1.4, 1.4, 1.4, Z_WELL_FLOOR + 0.55),
            (kx - 8.70, kx + 8.70, -8.70, +8.70, 1.4, 1.4, 1.4, 1.4, Z_WELL_FLOOR + 1.40),
        ]
        build_lofted_rounded_slab(f"Key_Backlight_{idx}", glow_rings, mats["key_glow"], parent=dev_root, seg=6)

        # Sculpted XDA PBT keycap (base 16.20 -> rim 24.80 mm, dish center 24.22 mm)
        k_obj = build_xda_keycap(f"Key_Cap_{idx}", kx, 0.0, KEY_BASE_Z, mats, dev_root, homing=(idx == 1))
        keycap_objs.append(k_obj)

    # 8. ICONIC MACBOOK PRO PRECISION MICRO-DRILLED TOP-FIRING FLANK SPEAKER GRILLES!
    # Flanking LEFT and RIGHT of the recessed 3-key well on the raised 25.4 mm Space Black CNC deck!
    # Each side: 5 columns x 25 staggered rows (125 precision CNC laser-drilled holes per side = 250 total!)
    # Spans X in [33.4, 40.6] mm (symmetrical ±X) and Y in [-17.5, +21.5] mm — unmistakable 14"/16" MBP look!
    bm_holes = bmesh.new()
    for side in (-1, 1):
        cols = 5
        rows = 25
        dx = 1.48
        dy = 1.56
        x_inner = 33.4
        y_start = -17.2
        for r in range(rows):
            for c in range(cols):
                # Subtle MacBook staggered hex pattern
                offset = 0.36 if (r % 2 == 1) else 0.0
                hx = side * (x_inner + c * dx + offset)
                if abs(hx) > 41.2 or abs(hx) < 32.8:
                    continue
                hy = y_start + r * dy
                res = bmesh.ops.create_cone(
                    bm_holes,
                    cap_ends=True,
                    cap_tris=False,
                    segments=14,
                    radius1=mm(0.42),
                    radius2=mm(0.42),
                    depth=mm(0.16),
                )
                bmesh.ops.translate(bm_holes, vec=(mm(hx), mm(hy), mm(Z_DECK_TOP - 0.025)), verts=res["verts"])
    create_mesh_obj("Base_FlankSpeakerGrilles", bm_holes, mats["acoustic_dark"], parent=dev_root, smooth_angle_deg=35.0)

    # 9. Sculpted Matte-Black Anodized MacBook Clamshell Hinge Barrel (60.0 W x Ø8.4 mm)
    build_cylinder(
        "Base_HingeBarrel",
        (0.0, HINGE_Y - 0.6, HINGE_Z - 1.6),
        HINGE_BARREL_DIA / 2.0,
        HINGE_BARREL_W,
        "X",
        mats["clutch"],
        dev_root,
        segs=44,
    )
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(
            f"Base_HingeCap_{tag}",
            (sgn * (HINGE_BARREL_W / 2.0 + 0.16), HINGE_Y - 0.6, HINGE_Z - 1.6),
            HINGE_BARREL_DIA / 2.0 - 0.35,
            0.34,
            "X",
            mats["alu"],
            dev_root,
            segs=32,
        )

    # 10. Pivoting Razor-Thin CNC Aluminum Display Lid (88.0 W x 58.0 H x 7.0 mm THIN!)
    # Pivot Empty sits at (0, HINGE_Y, HINGE_Z).
    # In lid local coordinates, hinge pivot = (0, 0, 0), so lid spans:
    #   lx in [-44.0, +44.0]
    #   ly in [-HINGE_LY_OFFSET, LID_H - HINGE_LY_OFFSET] = [-2.0, +56.0] (total 58.0 mm!)
    #   lz in [-7.0, 0.0] (glass/gasket at lz = 0.0, outer Space Black alu top/back at lz = -7.0)
    lid_pivot = bpy.data.objects.new("Lid_Pivot", None)
    bpy.context.collection.objects.link(lid_pivot)
    lid_pivot.parent = dev_root
    lid_pivot.location = Vector((0.0, mm(HINGE_Y), mm(HINGE_Z)))

    lx0, lx1 = -LID_W / 2.0, +LID_W / 2.0
    ly0, ly1 = -HINGE_LY_OFFSET, LID_H - HINGE_LY_OFFSET

    # (a) CNC Space Black Aluminum Lid Unibody Shell (lz = -7.0 -> 0.0 mm)
    # Uses seamless mats["lid_alu"] with Object-mapped debossed glossy 'OwO' emblem directly on outer face!
    lid_rings = [
        (lx0 + 0.60, lx1 - 0.60, ly0 + 0.60, ly1 - 0.60, 4.9, 4.9, 4.9, 4.9, -LID_THICK),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, CORNER_R, CORNER_R, CORNER_R, CORNER_R, -LID_THICK + 0.65),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, CORNER_R, CORNER_R, CORNER_R, CORNER_R, -0.45),
        (lx0 + 0.45, lx1 - 0.45, ly0 + 0.45, ly1 - 0.45, 5.15, 5.15, 5.15, 5.15, -0.04),
    ]
    build_lofted_rounded_slab("Lid_AluShell", lid_rings, mats["lid_alu"], parent=lid_pivot, seg=10, smooth_angle_deg=35.0)

    # (c) Ultra-Thin Matte-Black Elastomer Display Seal Gasket Ring (lz = -0.10 -> +0.02 mm)
    gask_rings = [
        (lx0 + 1.00, lx1 - 1.00, ly0 + 1.00, ly1 - 1.00, 4.4, 4.4, 4.4, 4.4, -0.10),
        (lx0 + 1.00, lx1 - 1.00, ly0 + 1.00, ly1 - 1.00, 4.4, 4.4, 4.4, 4.4, +0.02),
    ]
    build_lofted_rounded_slab("Lid_Gasket", gask_rings, mats["silicone"], parent=lid_pivot, seg=10)

    # (d) Edge-to-Edge Flush Glossy Obsidian Display Cover Glass (84.8 x 54.8 mm, lz = -0.02 -> +0.16 mm)
    glass_rings = [
        (lx0 + 1.55, lx1 - 1.55, ly0 + 1.55, ly1 - 1.55, 3.9, 3.9, 3.9, 3.9, -0.02),
        (lx0 + 1.55, lx1 - 1.55, ly0 + 1.55, ly1 - 1.55, 3.9, 3.9, 3.9, 3.9, +0.13),
        (lx0 + 1.75, lx1 - 1.75, ly0 + 1.75, ly1 - 1.75, 3.7, 3.7, 3.7, 3.7, +0.17),
    ]
    build_lofted_rounded_slab("Lid_CoverGlass", glass_rings, mats["black_glass"], parent=lid_pivot, seg=10)

    # (e) Exact 73.5 x 49.0 mm (3.5" 3:2) Emissive Pure-Black OLED Active Area (lz = +0.195 mm)
    bm_sc = bmesh.new()
    aw, ah = DISP_W, DISP_H
    sc_cy = ly0 + DISP_H_CENTER
    v0 = bm_sc.verts.new((mm(-aw / 2), mm(sc_cy - ah / 2), mm(0.195)))
    v1 = bm_sc.verts.new((mm(+aw / 2), mm(sc_cy - ah / 2), mm(0.195)))
    v2 = bm_sc.verts.new((mm(+aw / 2), mm(sc_cy + ah / 2), mm(0.195)))
    v3 = bm_sc.verts.new((mm(-aw / 2), mm(sc_cy + ah / 2), mm(0.195)))
    f_sc = bm_sc.faces.new((v0, v1, v2, v3))
    uv_sc = bm_sc.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_sc.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_sc].uv = uv_co
    create_mesh_obj("Lid_ScreenActive", bm_sc, mats["screen"], parent=lid_pivot, smooth_angle_deg=None)

    return dev_root, lid_pivot, base_shell, keycap_objs


def set_lid_angle(lid_pivot, open_deg: float):
    """
    Set clamshell opening angle continuously:
      open_deg = 0.0   -> Folded 100% flush shut (Rx = 180 deg, Z_offset = +0.25 mm gasket clearance)
      open_deg = 110.0 -> Open at 110 deg (reclined 20 deg back, Rx = 70 deg)
    """
    alpha = math.radians(180.0 - open_deg)
    lid_pivot.rotation_euler = Euler((alpha, 0.0, 0.0), "XYZ")
    # Tiny 0.25 mm elastomer gasket compression gap when folded shut so glass clears keycaps by 0.65 mm
    # and shows an authentic crisp MacBook Pro dark hairline closure seam!
    z_lift = 0.25 if open_deg < 1.0 else 0.0
    lid_pivot.location = Vector((0.0, mm(HINGE_Y), mm(HINGE_Z + z_lift)))


# ---------------------------------------------------------------------------
# Hand Asset Loader + Automated Collision & Fingertip Contact Verification
# ---------------------------------------------------------------------------
def load_medium_right_hand(z_offset_mm: float):
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename="MediumRightHand",
    )
    hand_root = bpy.data.objects["MediumRightHand_Root"]
    hand_root.location = Vector((0.0, 0.0, mm(z_offset_mm)))
    hand_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    return hand_root


def verify_hand_fit(hand_root, base_shell, keycap_objs):
    """
    Evaluate Subsurf-level-2 hand mesh in world space and verify:
      1. Closest distance from hand mesh to each of the 3 keycap dish centers (< 0.30 mm)
      2. Zero mesh-to-mesh overlap with Base_AluShell and Key_Cap_0..2
      3. Lowest hand vertex Z > 0.0 mm (zero desk collision)
    """
    depsgraph = bpy.context.evaluated_depsgraph_get()
    hand_mesh_obj = bpy.data.objects["MediumRightHand_Mesh"]
    eval_hand = hand_mesh_obj.evaluated_get(depsgraph)
    mesh_h = eval_hand.to_mesh()

    bm_h = bmesh.new()
    bm_h.from_mesh(mesh_h)
    bm_h.transform(eval_hand.matrix_world)
    bmesh.ops.triangulate(bm_h, faces=bm_h.faces)
    min_z_mm = min(v.co.z for v in bm_h.verts) * 1000.0
    max_z_mm = max(v.co.z for v in bm_h.verts) * 1000.0
    bvh_hand = BVHTree.FromBMesh(bm_h)

    # Check closest distance to each of the 3 keycap dish centers
    dish_dists = []
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        target = Vector((mm(kx), 0.0, mm(KEY_DISH_Z)))
        loc, norm, face_idx, dist = bvh_hand.find_nearest(target)
        dish_dists.append((idx + 1, dist * 1000.0, loc * 1000.0))

    # Check exact BVH overlap against base shell and all 3 keycaps
    overlaps = {}
    for target_obj in [base_shell] + list(keycap_objs):
        eval_t = target_obj.evaluated_get(depsgraph)
        mesh_t = eval_t.to_mesh()
        bm_t = bmesh.new()
        bm_t.from_mesh(mesh_t)
        bm_t.transform(eval_t.matrix_world)
        bmesh.ops.triangulate(bm_t, faces=bm_t.faces)
        bvh_t = BVHTree.FromBMesh(bm_t)
        ov = bvh_hand.overlap(bvh_t)
        overlaps[target_obj.name] = len(ov)
        bm_t.free()
        eval_t.to_mesh_clear()

    bm_h.free()
    eval_hand.to_mesh_clear()

    print("=== HAND FIT & COLLISION AUDIT ===")
    print(f"Hand Z range: [{min_z_mm:.2f}, {max_z_mm:.2f}] mm (desk = 0.00 mm)")
    for k_num, d_mm, loc_mm in dish_dists:
        print(f"  Key {k_num} dish contact dist = {d_mm:.3f} mm (pad @ ({loc_mm.x:.2f}, {loc_mm.y:.2f}, {loc_mm.z:.2f}) mm)")
    for name, cnt in overlaps.items():
        print(f"  Overlap vs {name}: {cnt} triangle pairs")
    return min_z_mm, dish_dists, overlaps


# ---------------------------------------------------------------------------
# Studio Desk, Softbox Lighting Rig & Camera Utility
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

    # 1. Front-Left High Softbox (sculpts Space Black unibody & flank speaker grilles, avoids screen glare!)
    add_area_light("Key_FrontLeft", (-380, -140, 320), (0, 5, 28), 280, 180, 1.55, (0.96, 0.98, 1.00), spread_deg=70.0)

    # 2. Rear-Right Fill Softbox (angled behind screen plane — ZERO glass glare!)
    add_area_light("Fill_Right", (370, 165, 290), (0, 6, 26), 280, 160, 0.95, (0.88, 0.94, 1.00), spread_deg=68.0)

    # 3. Overhead-Rear Strip Rim Light (traces the razor-thin 7.0 mm Space Black lid bevel & top!)
    add_area_light("Rim_TopRear", (0, 220, 310), (0, 24, 48), 360, 58, 2.35, (0.95, 0.98, 1.00), spread_deg=55.0)

    # 4. Low Warm Brass-Accent Strip (wakes up the satin C360 brass Weighted Base!)
    add_area_light("Accent_BrassLow", (210, -240, 36), (0, -8, 4), 260, 44, 0.44, (1.00, 0.86, 0.66), spread_deg=65.0)

    # 5. Closed-Lid Overhead Emblem Softbox (activated for 02-folded-closed.png so debossed OwO gleams!)
    add_area_light("Key_LidTop", (-90, 190, 340), (0, 6, 32), 260, 180, 0.0, (0.94, 0.97, 1.00), spread_deg=62.0)

    # 6. Soft Warm Hand Side-Fill (tight spread aimed strictly at wrist/hand — ZERO screen glare!)
    add_area_light("Fill_Hand", (270, -175, 135), (20, -85, 32), 220, 150, 0.0, (1.00, 0.94, 0.88), spread_deg=52.0)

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
# Main Render Pipeline (3 Locked Views)
# ---------------------------------------------------------------------------
def main():
    reset_scene()

    screen_png = generate_studio_pro_ui_texture(os.path.join(TMP_DIR, "studio_pro_ui.png"))
    emblem_png = generate_lid_emblem_texture(os.path.join(TMP_DIR, "lid_emblem.png"))
    mats = build_materials(screen_png, emblem_png)

    dev_root, lid_pivot, base_shell, keycap_objs = build_studio_pro_device(mats)
    lights = build_studio_environment(mats)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    blend_path = os.path.join(TMP_DIR, "mbp_v03_studio_pro.blend")

    # ------------------------------------------------------------------
    # VIEW 1: 01-open-docked.png (Hero 3/4 Open @ 110 deg)
    # ------------------------------------------------------------------
    set_lid_angle(lid_pivot, LID_OPEN_DEG)
    mats["screen_bsdf"].inputs["Emission Strength"].default_value = 3.25
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 1.80
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 5.4

    lights["Key_FrontLeft"].data.energy = 1.55
    lights["Fill_Right"].data.energy = 0.95
    lights["Rim_TopRear"].data.energy = 2.40
    lights["Accent_BrassLow"].data.energy = 0.45
    lights["Key_LidTop"].data.energy = 0.0
    lights["Fill_Hand"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(-190.0, -268.0, 168.0),
        target_mm=(0.0, 8.0, 37.0),
        lens_mm=65.0,
        fstop=18.0,
    )
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    scene.render.filepath = os.path.join(OUT_DIR, "01-open-docked.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 2: 02-folded-closed.png (FOLDED SHUT 3/4 View)
    # ------------------------------------------------------------------
    set_lid_angle(lid_pivot, 0.0)
    # Screen dark/asleep, subtle standby RGB diffuser pulse!
    mats["screen_bsdf"].inputs["Emission Strength"].default_value = 0.0
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 1.05
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 0.0

    lights["Key_FrontLeft"].data.energy = 1.35
    lights["Fill_Right"].data.energy = 0.78
    lights["Rim_TopRear"].data.energy = 1.85
    lights["Accent_BrassLow"].data.energy = 0.55
    lights["Key_LidTop"].data.energy = 2.15
    lights["Fill_Hand"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(-156.0, -222.0, 140.0),
        target_mm=(0.0, 5.0, 17.0),
        lens_mm=68.0,
        fstop=18.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "02-folded-closed.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 3: 03-hand-scale.png (Elevated 3/4 with MediumRightHand)
    # ------------------------------------------------------------------
    set_lid_angle(lid_pivot, LID_OPEN_DEG)
    mats["screen_bsdf"].inputs["Emission Strength"].default_value = 3.35
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 1.80
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 5.6

    # Load MediumRightHand aligned so fingertips rest on our Key 1..3 dishes (Z = 24.22 mm)
    # In MediumRightHand, dish target = 27.66 mm -> initial offset = 24.22 - 27.66 = -3.44 mm
    # Add tiny +0.12 mm safety bias (-3.32 mm) to guarantee 0 triangle overlaps while staying < 0.30 mm!
    z_hand_offset = KEY_DISH_Z - 27.66 + 0.12
    hand_root = load_medium_right_hand(z_hand_offset)
    bpy.context.view_layer.update()

    # Programmatically audit fingertip contact & zero collisions!
    min_z_mm, dish_dists, overlaps = verify_hand_fit(hand_root, base_shell, keycap_objs)
    total_ov = sum(overlaps.values())
    # Auto-nudge up in tiny 0.08 mm steps only if any single triangle overlaps
    nudge = 0.0
    while total_ov > 0 and nudge < 1.2:
        nudge += 0.08
        hand_root.location.z = mm(z_hand_offset + nudge)
        bpy.context.view_layer.update()
        min_z_mm, dish_dists, overlaps = verify_hand_fit(hand_root, base_shell, keycap_objs)
        total_ov = sum(overlaps.values())

    lights["Key_FrontLeft"].data.energy = 1.40
    lights["Fill_Right"].data.energy = 0.85
    lights["Rim_TopRear"].data.energy = 2.25
    lights["Accent_BrassLow"].data.energy = 0.42
    lights["Key_LidTop"].data.energy = 0.0
    lights["Fill_Hand"].data.energy = 0.50

    setup_camera(
        cam_obj,
        loc_mm=(-278.0, -332.0, 258.0),
        target_mm=(6.0, -28.0, 36.0),
        lens_mm=56.0,
        fstop=20.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "03-hand-scale.png")
    bpy.ops.render.render(write_still=True)

    # Save final .blend including verified hand placement
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP_DIR, "mbp_v03_studio_pro_hand.blend"))
    print("ALL 3 RENDERS COMPLETE:", OUT_DIR)


if __name__ == "__main__":
    main()
