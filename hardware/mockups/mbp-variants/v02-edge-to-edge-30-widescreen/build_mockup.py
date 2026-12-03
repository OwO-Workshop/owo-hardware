"""
OwO Terminal + OwO Pad — Mini 3-Key MacBook Pro Variation v02:
"Edge-to-Edge 3.0\" 16:10 Mini MacBook Pro"

Blender 5.2 LTS Cycles (Apple Silicon METAL) procedural CAD-grade mockup generator.

Key Engineering Highlights:
  - 3.0" 16:10 widescreen AMOLED active area: 64.6 x 40.4 mm (76.19 mm / 3.00" diag)
  - Razor-bezel Space Black CNC aluminum lid: 75.0 x 49.0 x 6.5 mm
      * 5.2 mm side bezels, 4.3 mm top/bottom bezels, 71.0% screen-to-lid area ratio
      * Subtle OLED software micro-notch / status-bar illusion at top center
  - Seamless 75.0 x 49.0 mm Space Black unibody base (21.5 mm deck height):
      * Front detachable OwO Pad: 75.0 x 24.5 x 21.5 mm with recessed flush MX key well
        (keycap dishes at Z = 20.85 mm, rims at Z = 21.25 mm — 0.25 mm below flush deck!)
      * Rear OwO Terminal deck: 75.0 x 24.5 x 21.5 mm with twin MacBook-style left-rear
        flank USB-C ports, micro-drilled top speaker grilles, rear acoustic stadium slots,
        and recessed black-anodized folding hinge clutch
  - Real folding hinge kinematics:
      * Open at 110 deg (20 deg recline) in Views 1 & 3
      * Folded 100% flush and flat at 0 deg (75.0 x 49.0 x 28.2 mm) in View 2
  - Verified 50th-percentile Medium Adult Right Hand (medium_hand.blend) resting Index,
    Middle, and Ring fingertips cleanly (<0.3 mm, 0 collisions) on the 3 MX keys in View 3.

Outputs (1280x720 PNG, 64 samples + denoising, AgX Medium High Contrast):
  1. docs/mockups/mbp-variants/v02-edge-to-edge-30-widescreen/01-open-docked.png
  2. docs/mockups/mbp-variants/v02-edge-to-edge-30-widescreen/02-folded-closed.png
  3. docs/mockups/mbp-variants/v02-edge-to-edge-30-widescreen/03-hand-scale.png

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
OUT_DIR = os.path.join(REPO_ROOT, "docs/mockups/mbp-variants/v02-edge-to-edge-30-widescreen")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-mbp-v02")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Shared Millimeter Dimensions (75.0 x 49.0 mm 100% Flush Clamshell!)
# ---------------------------------------------------------------------------
W_SHARED = 75.0          # Shared Space Black unibody width
TOTAL_D = 49.0           # Exact 49.0 mm closed clamshell depth matching lid height!

# Magnetic dock seam at Y = 0.0
PAD_D = 24.5             # OwO Pad front detachable keyboard deck: Y in [-24.5, 0.0]
TERM_D = 24.5            # OwO Terminal rear hub/acoustic/hinge deck: Y in [0.0, +24.5]
BASE_H = 21.5            # Uniform flat unibody top deck height (flush clamshell!)

# Authentic 1:4 scaled MacBook Pro corner radii (12 mm / 4 ≈ 3.5 mm)
R_OUTER = 3.5            # Front & rear outer unibody corners
R_SEAM = 0.5             # Crisp hairline magnetic dock seam corners at Y = 0

# Continuous lower vertical stack across Pad + Terminal
Z_FEET_TOP = 1.0         # 1.0 mm circular MacBook silicone feet
Z_BRASS_TOP = 4.3        # 3.3 mm visible satin-brass Weighted Base plinth
Z_DIFF_TOP = 6.5         # 2.2 mm smoky translucent polycarbonate RGB Diffuser Rim
# Space Black CNC 6061 Aluminum shell: Z = 6.5 -> 21.5 mm (15.0 mm)

# Recessed Flush MX Key Well on OwO Pad (keys sit 0.25 mm below Z = 21.5 mm deck!)
WELL_W = 58.8            # 3 x 19.05 + margins
WELL_D = 19.6            # Y in [-22.1, -2.5] -> 2.4 mm front rim, 2.5 mm rear bulkhead
WELL_Y_CENTER = -12.3
WELL_FLOOR_Z = 13.8      # Deep recessed well (7.7 mm deep) for flush MX keycaps
KEY_PITCH = 19.05
KEY_BASE = 18.0
KEY_H = 7.25             # Low-profile sculpted DSA/XDA MX-stem PBT keycap
KEY_BASE_Z = 14.00       # Rim top at Z = 21.25 mm, spherical dish center at Z = 20.85 mm

# Twin MacBook-style USB-C ports on rear-left flank of OwO Terminal (X = -37.5 mm)
USBC_Y_FRONT = 6.2       # Upstream Host USB-C (left-rear flank)
USBC_Y_REAR = 16.4       # Hub Port 1 Downstream USB-C (left-rear flank, 10.2 mm pitch)
USBC_Z = 13.0            # Centered cleanly in the 15.0 mm aluminum wall

# Real Folding Hinge & Razor-Bezel 3.0" 16:10 Display Lid
LID_W = 75.0
LID_H = 49.0             # Exact match to TOTAL_D -> 100% flush shut!
LID_THICK = 6.5          # Razor-thin 6.5 mm CNC aluminum lid
GASKET_STANDOFF = 0.18   # Ultra-thin matte-black elastomer perimeter gasket
# Total closed height = 21.50 + 0.18 + 6.50 = 28.18 mm (~28.2 mm!)

HINGE_Y = 23.2           # Pivot axis 1.3 mm forward of rear edge (+24.5 mm)
HINGE_Z = BASE_H + GASKET_STANDOFF  # 21.68 mm
HINGE_BARREL_Y = 22.0
HINGE_BARREL_Z = 20.1
HINGE_BARREL_DIA = 6.4
HINGE_BARREL_W = 50.0

LID_OPEN_DEG = 110.0     # Open 110 deg (20 deg reclined back from vertical)

# 3.0" 16:10 Widescreen AMOLED Active Area (64.6 x 40.4 mm -> 76.19 mm = 3.00" diag)
AMOLED_W = 64.6          # 5.2 mm left & right bezels on 75.0 mm lid
AMOLED_H = 40.4          # 4.3 mm top & bottom bezels on 49.0 mm lid
# Lid local Y spans [-47.7, +1.3] (center at -23.2 mm -> world Y in [-24.5, +24.5] when closed!)
LID_Y_FRONT = -(TOTAL_D - (TERM_D - HINGE_Y))  # -47.7 mm
LID_Y_REAR = TERM_D - HINGE_Y                  # +1.3 mm
LID_Y_CENTER = 0.5 * (LID_Y_FRONT + LID_Y_REAR)  # -23.2 mm


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & 1280x800 (16:10) Widescreen OLED UI Generator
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
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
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
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "b": ["10000", "10000", "11110", "10001", "10001", "10001", "11110"],
    "c": ["00000", "00000", "01110", "10000", "10000", "10001", "01110"],
    "d": ["00001", "00001", "01101", "10011", "10001", "10001", "01111"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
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
    "x": ["00000", "00000", "10001", "01010", "00100", "01010", "10001"],
    "y": ["00000", "00000", "10001", "10001", "01111", "00001", "01110"],
    "z": ["00000", "00000", "11111", "00010", "00100", "01000", "11111"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    '"': ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    "•": ["00000", "00000", "01110", "01110", "01110", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def generate_amoled_texture_16x10(path: str) -> str:
    """
    Generate a crisp 1280x800 (16:10) pure-black OLED UI:
      - macOS menu bar with subtle centered micro-notch OLED illusion
      - Left stage: glowing cyan/white OwO face ( ^ ◡ ^ )
      - Right stage: sleek mini terminal/MCP widget
      - Bottom status pill: 'OwO v02 • 3.0" 16:10'
    """
    W, H = 1280, 800
    img = np.zeros((H, W, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def add_circle(cx, cy, r, color, feather=1.8, alpha=1.0):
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
        n = 150
        for i in range(n + 1):
            t = math.radians(a0_deg + (a1_deg - a0_deg) * (i / n))
            px = cx + rx * math.cos(t)
            py = cy + ry * math.sin(t)
            if glow_color is not None and i % 4 == 0:
                add_glow(px, py, thickness * 2.5, thickness * 2.5, glow_color, 0.028)
            add_circle(px, py, thickness, color, feather=1.8)

    def draw_text(text, x0, y0, scale, color, spacing=1.2):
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
            cursor_x += (5.0 + spacing) * scale

    # 1. Pure #000000 OLED canvas with subtle cyan aura behind left OwO companion face
    add_glow(415, 388, 300, 200, (0.04, 0.24, 0.34), 0.36)

    # 2. Top macOS-inspired menu bar (y = 0..68) + subtle centered MacBook Pro micro-notch!
    img[0:68, :] = (0.032, 0.044, 0.064)
    img[67:70, :] = (0.11, 0.19, 0.27)

    # Subtle pure-black MacBook Pro software micro-notch pill centered at top
    add_rounded_rect(544, -22, 736, 62, 18.0, color=(0.0, 0.0, 0.0), border_w=1.4, border_color=(0.07, 0.11, 0.15))
    # Tiny dark glossy camera/sensor illusion inside notch
    add_circle(640, 30, 8.5, (0.04, 0.07, 0.11), feather=1.2)
    add_circle(640, 30, 3.8, (0.08, 0.22, 0.34), feather=1.0)
    # Subtle green privacy micro-LED right of lens
    add_circle(668, 30, 3.0, (0.20, 0.92, 0.56), feather=1.0)

    # Left menu bar: macOS traffic lights + "OwO OS"
    add_circle(44, 34, 10.5, (0.94, 0.34, 0.31), feather=1.4)
    add_circle(80, 34, 10.5, (0.95, 0.72, 0.20), feather=1.4)
    add_circle(116, 34, 10.5, (0.20, 0.78, 0.34), feather=1.4)
    draw_text("OwO OS", 154, 20, 4.2, (0.82, 0.95, 1.00), spacing=1.2)

    # Right menu bar: live status dot + "USB-C" + "11:08"
    add_circle(970, 34, 6.5, (0.26, 0.98, 0.66), feather=1.4)
    add_glow(970, 34, 20, 20, (0.15, 0.85, 0.55), 0.45)
    draw_text("MCP", 996, 20, 4.0, (0.64, 0.90, 1.00), spacing=1.1)
    draw_text("11:08", 1116, 20, 4.0, (0.86, 0.95, 1.00), spacing=1.1)

    # 3. Left Main Stage: Glowing Cyan/White OwO Face ( ^ ◡ ^ ) centered at (412, 385)
    fcx, fcy = 412, 385
    cyan_bright = (0.72, 0.96, 1.00)
    white_core = (0.96, 1.00, 1.00)
    cyan_glow = (0.18, 0.80, 1.00)

    # Outer parentheses "(" and ")"
    draw_arc(fcx - 245, fcy, 54, 122, 122, 238, 13.5, cyan_bright, cyan_glow)
    draw_arc(fcx + 245, fcy, 54, 122, -58, 58, 13.5, cyan_bright, cyan_glow)

    # Happy curved eyes "^" and "^"
    draw_arc(fcx - 128, fcy + 10, 52, 50, 200, 340, 14.5, white_core, cyan_glow)
    draw_arc(fcx + 128, fcy + 10, 52, 50, 200, 340, 14.5, white_core, cyan_glow)

    # Cute glowing smile "◡"
    draw_arc(fcx, fcy + 18, 54, 48, 22, 158, 13.5, cyan_bright, cyan_glow)

    # Soft cyan-ice cheek blushes
    add_glow(fcx - 190, fcy + 72, 38, 22, (0.35, 0.78, 1.00), 0.52)
    add_glow(fcx + 190, fcy + 72, 38, 22, (0.35, 0.78, 1.00), 0.52)
    add_circle(fcx - 190, fcy + 72, 10.0, (0.50, 0.88, 1.00), feather=2.4, alpha=0.85)
    add_circle(fcx + 190, fcy + 72, 10.0, (0.50, 0.88, 1.00), feather=2.4, alpha=0.85)

    # Subtle status subtitle right beneath face
    draw_text("LISTENING", 308, 558, 3.8, (0.45, 0.84, 0.96), spacing=1.5)

    # 4. Right Side Terminal Widget (x = 776..1244, y = 104..646)
    add_rounded_rect(
        776, 104, 1244, 646, 22.0,
        color=(0.024, 0.038, 0.058),
        border_w=2.4,
        border_color=(0.18, 0.46, 0.62),
    )
    # Widget header bar
    img[158:161, 790:1230] = (0.12, 0.24, 0.34)
    add_circle(808, 132, 6.2, (0.94, 0.34, 0.31), feather=1.0)
    add_circle(830, 132, 6.2, (0.95, 0.72, 0.20), feather=1.0)
    add_circle(852, 132, 6.2, (0.20, 0.78, 0.34), feather=1.0)
    draw_text("terminal", 884, 121, 3.3, (0.62, 0.84, 0.96), spacing=1.2)

    # Terminal lines inside side widget
    draw_text(">", 804, 192, 4.2, (0.28, 0.92, 1.00), spacing=1.1)
    draw_text("claude run", 844, 192, 4.2, (0.92, 0.99, 1.00), spacing=1.1)

    draw_text("pad:  3x MX", 804, 258, 3.8, (0.56, 0.88, 0.98), spacing=1.1)
    draw_text("dock: pogo OK", 804, 314, 3.8, (0.38, 0.95, 0.72), spacing=1.1)
    draw_text("rgb:  cyan", 804, 370, 3.8, (0.56, 0.88, 0.98), spacing=1.1)
    draw_text("oled: 16:10", 804, 426, 3.8, (0.76, 0.92, 1.00), spacing=1.1)

    # Mini glowing audio spectrum / telemetry bars inside widget (y = 500..605)
    bar_heights = [28, 52, 76, 44, 88, 64, 96, 58, 82, 46, 68, 36]
    for bi, bh in enumerate(bar_heights):
        bx0 = 810 + bi * 34
        bx1 = bx0 + 20
        by1 = 608
        by0 = by1 - bh
        col = (0.26, 0.86, 1.00) if bi % 2 == 0 else (0.58, 0.96, 1.00)
        add_rounded_rect(bx0, by0, bx1, by1, 5.0, color=col)
        add_glow((bx0 + bx1) * 0.5, (by0 + by1) * 0.5, 20, bh * 0.65, (0.14, 0.68, 0.92), 0.16)

    # 5. Bottom Wide Status Pill: 'OwO v02 • 3.0" 16:10'
    add_rounded_rect(
        36, 680, 1244, 768, 20.0,
        color=(0.026, 0.044, 0.068),
        border_w=2.4,
        border_color=(0.18, 0.44, 0.60),
    )
    draw_text('OwO v02 • 3.0" 16:10', 76, 706, 5.2, (0.92, 0.99, 1.00), spacing=1.3)
    # Glowing cyan live pill indicator on right
    add_circle(970, 724, 7.5, (0.30, 0.96, 1.00), feather=1.5)
    add_glow(970, 724, 24, 24, (0.18, 0.82, 1.00), 0.55)
    draw_text("DOCKED", 1000, 710, 4.4, (0.58, 0.92, 1.00), spacing=1.2)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def generate_lid_emblem_texture(path: str) -> str:
    """Generate a crisp minimal glossy-on-matte 'OwO' emblem mask for the Space Black top lid."""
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

    mask = np.maximum(mask, ring(320, 256, 78, 53))
    mask = np.maximum(mask, ring(704, 256, 78, 53))
    w_segs = [
        (432, 222, 466, 316),
        (466, 316, 512, 246),
        (512, 246, 558, 316),
        (558, 316, 592, 222),
    ]
    for x0, y0, x1, y1 in w_segs:
        mask = np.maximum(mask, segment(x0, y0, x1, y1, 13.0))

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
    ramp.color_ramp.elements[0].color = (0.024, 0.030, 0.040, 1.0)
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

    # 1. Space Black CNC Bead-Blasted Anodized 6061 Aluminum
    m, nt, bsdf, _ = new_mat("SpaceBlack_Alu")
    bsdf.inputs["Base Color"].default_value = (0.026, 0.029, 0.036, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Specular IOR Level"].default_value = 0.54
    bsdf.inputs["Coat Weight"].default_value = 0.06
    bsdf.inputs["Coat Roughness"].default_value = 0.22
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

    # 2. Top Lid Space Black Aluminum w/ Subtle Debossed Glossy-on-Matte 'OwO' Emblem
    # Applied directly to the top face of Term_Lid_AluShell (zero floating patch seam!)
    m, nt, bsdf, _ = new_mat("SpaceBlack_LidBack")
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.56
    tex_img = nt.nodes.new("ShaderNodeTexImage")
    img_emb = bpy.data.images.load(emblem_png)
    img_emb.colorspace_settings.name = "Non-Color"
    tex_img.image = img_emb
    tex_img.extension = "CLIP"
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex_img.inputs["Vector"])

    # Exact parity with SpaceBlack_Alu outside emblem; subtle tonal sheen inside emblem
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (0.026, 0.029, 0.036, 1.0)
    mix_col.inputs[7].default_value = (0.072, 0.080, 0.098, 1.0)
    nt.links.new(tex_img.outputs["Color"], mix_col.inputs[0])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.28
    mr.inputs["To Max"].default_value = 0.045
    nt.links.new(tex_img.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    mc = nt.nodes.new("ShaderNodeMapRange")
    mc.inputs["To Min"].default_value = 0.06
    mc.inputs["To Max"].default_value = 0.85
    nt.links.new(tex_img.outputs["Color"], mc.inputs["Value"])
    nt.links.new(mc.outputs["Result"], bsdf.inputs["Coat Weight"])

    # Chain bead-blast micro-grain bump + crisp subtle deboss emblem bump
    tc_l = nt.nodes.new("ShaderNodeTexCoord")
    ns_l = nt.nodes.new("ShaderNodeTexNoise")
    ns_l.inputs["Scale"].default_value = 1800.0
    ns_l.inputs["Detail"].default_value = 8.0
    ns_l.inputs["Roughness"].default_value = 0.6
    bump_grain = nt.nodes.new("ShaderNodeBump")
    bump_grain.inputs["Strength"].default_value = 0.032
    bump_grain.inputs["Distance"].default_value = 0.00005
    nt.links.new(tc_l.outputs["Object"], ns_l.inputs["Vector"])
    nt.links.new(ns_l.outputs["Fac"], bump_grain.inputs["Height"])

    bump_e = nt.nodes.new("ShaderNodeBump")
    bump_e.invert = True
    bump_e.inputs["Strength"].default_value = 0.34
    bump_e.inputs["Distance"].default_value = 0.00024
    nt.links.new(tex_img.outputs["Color"], bump_e.inputs["Height"])
    nt.links.new(bump_grain.outputs["Normal"], bump_e.inputs["Normal"])
    nt.links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])
    mats["lid_back"] = m

    # 3. Jet-Black Recessed Well / Hinge Clutch
    m, nt, bsdf, _ = new_mat("JetBlack_Clutch")
    bsdf.inputs["Base Color"].default_value = (0.011, 0.012, 0.016, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Specular IOR Level"].default_value = 0.45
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
    bsdf.inputs["Base Color"].default_value = (0.025, 0.065, 0.095, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["IOR"].default_value = 1.58
    bsdf.inputs["Transmission Weight"].default_value = 0.48
    bsdf.inputs["Emission Color"].default_value = (0.14, 0.78, 1.00, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.15
    mats["diffuser"] = m
    mats["diffuser_bsdf"] = bsdf

    # 6. Matte-Black PBT Keycaps (deep stealth PBT, low glare)
    m, nt, bsdf, _ = new_mat("MatteBlack_PBT")
    bsdf.inputs["Base Color"].default_value = (0.0032, 0.0038, 0.0048, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.58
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

    # 7. Per-Key Backlight Halo
    m, nt, bsdf, _ = new_mat("Key_Backlight")
    bsdf.inputs["Base Color"].default_value = (0.75, 0.94, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = (0.58, 0.92, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 5.4
    mats["key_glow"] = m
    mats["key_glow_bsdf"] = bsdf

    # 8. Matte-Black Silicone Feet & Elastomer Display Gasket
    m, nt, bsdf, _ = new_mat("Silicone_Black")
    bsdf.inputs["Base Color"].default_value = (0.010, 0.011, 0.013, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.74
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
    mats["silicone"] = m

    # 9. Glossy Black Edge-to-Edge Cover Glass
    m, nt, bsdf, _ = new_mat("Display_BlackGlass")
    bsdf.inputs["Base Color"].default_value = (0.0018, 0.0022, 0.0030, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.035
    bsdf.inputs["IOR"].default_value = 1.48
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    bsdf.inputs["Coat Weight"].default_value = 0.40
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    mats["black_glass"] = m

    # 10. Emissive 3.0" 16:10 AMOLED Display Surface
    m, nt, bsdf, _ = new_mat("AMOLED_Screen")
    bsdf.inputs["Base Color"].default_value = (0.001, 0.001, 0.002, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.045
    bsdf.inputs["Specular IOR Level"].default_value = 0.16
    bsdf.inputs["Coat Weight"].default_value = 0.28
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(amoled_png)
    tex.image = img
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.3
    mats["amoled"] = m
    mats["amoled_bsdf"] = bsdf

    # 11. Gold Contacts
    m, nt, bsdf, _ = new_mat("MillMax_Gold")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.72, 0.24, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.16
    mats["gold"] = m

    # 12. Stainless Steel USB-C Shroud
    m, nt, bsdf, _ = new_mat("USBC_Steel")
    bsdf.inputs["Base Color"].default_value = (0.62, 0.65, 0.69, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.22
    mats["steel"] = m

    # 13. Acoustic Dark Interior
    m, nt, bsdf, _ = new_mat("Acoustic_Dark")
    bsdf.inputs["Base Color"].default_value = (0.005, 0.006, 0.008, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.10
    mats["acoustic_dark"] = m

    # 14. Matte Dark Graphite Desk Plane
    m, nt, bsdf, _ = new_mat("Desk_Graphite")
    bsdf.inputs["Base Color"].default_value = (0.0058, 0.0068, 0.0090, 1.0)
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
    """Counter-clockwise 2D rounded rectangle vertices (in mm)."""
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


def create_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat,
    parent=None,
    smooth_angle_deg: float = 35.0,
    recalc_normals: bool = True,
):
    mesh = bpy.data.meshes.new(name)
    if recalc_normals:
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
    smooth_angle_deg: float = 42.0,
):
    bm = bmesh.new()
    rings = []
    for spec in rings_spec:
        x0, x1, y0, y1, rfl, rfr, rrr, rrl, z_val = spec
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
    """Create a rounded stadium/pill prism centered at origin along axis ('X', 'Y', or 'Z')."""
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
    return create_mesh_obj(name, bm, None, parent=None, smooth_angle_deg=None)


def build_side_usbc_port(name: str, center_mm: Vector, facing_x_sign: float, mats: dict, parent):
    """Build recessed MacBook-style side-flank USB-C receptacle (facing -X or +X)."""
    cx, cy, cz = center_mm.x, center_mm.y, center_mm.z
    bm = bmesh.new()
    w, h, d = 8.4, 2.75, 4.4
    r = h * 0.48
    outer_pts = rounded_rect_2d(-w / 2, w / 2, -h / 2, h / 2, r, r, r, r, seg=6)
    wi, hi = w - 0.55, h - 0.55
    ri = hi * 0.48
    inner_pts = rounded_rect_2d(-wi / 2, wi / 2, -hi / 2, hi / 2, ri, ri, ri, ri, seg=6)

    x_front = cx - facing_x_sign * 0.25
    x_back = cx - facing_x_sign * (0.25 + d)
    n = len(outer_pts)

    of = [bm.verts.new((mm(x_front), mm(cy + u), mm(cz + v))) for u, v in outer_pts]
    ob = [bm.verts.new((mm(x_back), mm(cy + u), mm(cz + v))) for u, v in outer_pts]
    inf = [bm.verts.new((mm(x_front), mm(cy + u), mm(cz + v))) for u, v in inner_pts]
    inb = [bm.verts.new((mm(x_back), mm(cy + u), mm(cz + v))) for u, v in inner_pts]

    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((of[i], of[ni], ob[ni], ob[i]))
        bm.faces.new((inf[i], inb[i], inb[ni], inf[ni]))
        bm.faces.new((of[i], inf[i], inf[ni], of[ni]))
    bm.faces.new(inb)
    create_mesh_obj(f"{name}_Shroud", bm, mats["steel"], parent=parent, smooth_angle_deg=40.0)

    # Tongue
    bm_t = bmesh.new()
    bmesh.ops.create_cube(bm_t, size=1.0)
    bmesh.ops.scale(bm_t, vec=(mm(3.4), mm(6.4), mm(0.65)), verts=bm_t.verts)
    bmesh.ops.translate(bm_t, vec=(mm(cx - facing_x_sign * 2.2), mm(cy), mm(cz)), verts=bm_t.verts)
    create_mesh_obj(f"{name}_Tongue", bm_t, mats["clutch"], parent=parent, smooth_angle_deg=30.0)

    # Gold pins
    bm_g = bmesh.new()
    bmesh.ops.create_cube(bm_g, size=1.0)
    bmesh.ops.scale(bm_g, vec=(mm(1.2), mm(5.4), mm(0.72)), verts=bm_g.verts)
    bmesh.ops.translate(bm_g, vec=(mm(cx - facing_x_sign * 1.15), mm(cy), mm(cz)), verts=bm_g.verts)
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
    for idx, (fx, fy) in enumerate(positions_xy):
        build_cylinder(f"{prefix}_Foot_{idx}", (fx, fy, 0.52), 3.6, 1.04, "Z", mats["silicone"], parent, segs=28)
        build_cylinder(f"{prefix}_FootRing_{idx}", (fx, fy, 0.95), 3.95, 0.48, "Z", mats["clutch"], parent, segs=28)


def build_flush_mx_keycap(name: str, cx_mm: float, cy_mm: float, z_base_mm: float, mats: dict, parent, homing: bool = False):
    """
    Build a sculpted low-profile DSA/XDA MX-stem matte-black PBT keycap
    (18.0 x 18.0 mm base, 7.25 mm tall -> rim at Z = 21.25 mm, dish center at Z = 20.85 mm).
    Sits 0.25 mm below the 21.50 mm unibody aluminum rim so the lid folds 100% flush!
    """
    bm = bmesh.new()
    stations = [
        (9.00, 1.35, 0.00),
        (8.95, 1.40, 0.45),
        (8.40, 1.60, 2.75),
        (7.70, 1.90, 5.45),
        (7.25, 2.15, 6.80),
        (6.90, 2.25, 7.18),
        (6.45, 2.10, 7.25),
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

    # Spherical finger dish (center depressed 0.40 mm to z_base + 6.85 = 20.85 mm)
    dish_rings = [
        (4.4, 1.5, 7.04),
        (2.1, 0.7, 6.90),
    ]
    prev_ring = rings[-1]
    for hs, cr, dz in dish_rings:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rv = [bm.verts.new((mm(cx_mm + x), mm(cy_mm + y), mm(z_base_mm + dz))) for x, y in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], rv[ni], rv[i]))
        prev_ring = rv

    v_center = bm.verts.new((mm(cx_mm), mm(cy_mm), mm(z_base_mm + 6.85)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], v_center))

    create_mesh_obj(name, bm, mats["pbt"], parent=parent, smooth_angle_deg=48.0)

    if homing:
        bm_h = bmesh.new()
        bmesh.ops.create_cube(bm_h, size=1.0)
        bmesh.ops.scale(bm_h, vec=(mm(4.2), mm(0.55), mm(0.26)), verts=bm_h.verts)
        bmesh.ops.translate(bm_h, vec=(mm(cx_mm), mm(cy_mm - 3.6), mm(z_base_mm + 7.03)), verts=bm_h.verts)
        create_mesh_obj(f"{name}_Homing", bm_h, mats["pbt"], parent=parent, smooth_angle_deg=30.0)


# ---------------------------------------------------------------------------
# Assembly 1: OwO Pad (Front Detachable 3-Key Deck, Y in [-24.5, 0.0])
# ---------------------------------------------------------------------------
def build_owo_pad(mats: dict):
    pad_root = bpy.data.objects.new("OwO_Pad_Root", None)
    bpy.context.collection.objects.link(pad_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = -PAD_D, 0.0

    # 1. Circular MacBook Pro silicone feet
    build_macbook_feet(
        "Pad",
        [(-28.0, -17.5), (28.0, -17.5)],
        mats,
        pad_root,
    )

    # 2. Satin-Brass Weighted Base plinth with MacBook underside curved belly (Z = 1.0 -> 4.3)
    brass_rings = [
        (x0 + 2.4, x1 - 2.4, y0 + 2.4, y1 - 0.5, 2.2, 2.2, 0.4, 0.4, 1.00),
        (x0 + 1.5, x1 - 1.5, y0 + 1.5, y1 - 0.3, 2.6, 2.6, 0.45, 0.45, 1.55),
        (x0 + 0.8, x1 - 0.8, y0 + 0.8, y1 - 0.15, 3.0, 3.0, 0.5, 0.5, 2.55),
        (x0 + 0.45, x1 - 0.45, y0 + 0.45, y1 - 0.08, 3.2, 3.2, 0.5, 0.5, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("Pad_WeightedBase", brass_rings, mats["brass"], parent=pad_root, seg=10)

    # 3. Smoky Translucent Polycarbonate RGB Diffuser Rim (Z = 4.3 -> 6.5)
    diff_rings = [
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.10, 3.2, 3.2, 0.5, 0.5, Z_BRASS_TOP - 0.02),
        (x0 + 0.34, x1 - 0.34, y0 + 0.34, y1 - 0.08, 3.25, 3.25, 0.5, 0.5, Z_BRASS_TOP + 0.35),
        (x0 + 0.34, x1 - 0.34, y0 + 0.34, y1 - 0.08, 3.25, 3.25, 0.5, 0.5, Z_DIFF_TOP - 0.35),
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.10, 3.2, 3.2, 0.5, 0.5, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("Pad_DiffuserRim", diff_rings, mats["diffuser"], parent=pad_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Top Shell (Z = 6.5 -> 21.5 mm)
    shell_rings = [
        (x0 + 0.40, x1 - 0.40, y0 + 0.40, y1 - 0.12, 3.2, 3.2, R_SEAM, R_SEAM, Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.05, R_OUTER, R_OUTER, R_SEAM, R_SEAM, Z_DIFF_TOP + 0.50),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.05, R_OUTER, R_OUTER, R_SEAM, R_SEAM, BASE_H - 0.50),
        (x0 + 0.45, x1 - 0.45, y0 + 0.45, y1 - 0.25, 3.1, 3.1, 0.4, 0.4, BASE_H),
    ]
    pad_shell = build_lofted_rounded_slab("Pad_AluShell", shell_rings, mats["alu"], parent=pad_root, seg=10, smooth_angle_deg=None)

    # Boolean (a): Deep recessed flush MX key well (58.8 x 19.6 x 7.7 mm deep, floor at Z = 13.8)
    well_cut = build_lofted_rounded_slab(
        "Cutter_FlushWell",
        [
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 1.8, 1.8, 1.8, 1.8, WELL_FLOOR_Z),
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 1.8, 1.8, 1.8, 1.8, BASE_H - 0.35),
            (-WELL_W / 2 - 0.35, WELL_W / 2 + 0.35, WELL_Y_CENTER - WELL_D / 2 - 0.35, WELL_Y_CENTER + WELL_D / 2 + 0.35, 2.1, 2.1, 2.1, 2.1, BASE_H + 0.30),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(pad_shell, well_cut)

    # Boolean (b): Iconic MacBook Pro front center thumb-scoop notch (clean 1.2 mm cut into 2.4 mm front rim!)
    scoop = make_stadium_prism("Cutter_ThumbScoop", 16.5, 2.8, 2.4, axis="Y")
    scoop.location = (0.0, mm(y0 + 0.0), mm(BASE_H + 0.10))
    apply_boolean_diff(pad_shell, scoop)

    es_pad = pad_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_pad.split_angle = math.radians(34.0)
    es_pad.use_edge_angle = True

    # 5. Jet-Black Well Floor Liner (Z = 13.75 -> 13.90 mm)
    build_lofted_rounded_slab(
        "Pad_WellFloor",
        [
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.7, 1.7, 1.7, 1.7, WELL_FLOOR_Z - 0.05),
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.7, 1.7, 1.7, 1.7, WELL_FLOOR_Z + 0.10),
        ],
        mats["clutch"],
        parent=pad_root,
        seg=8,
    )

    # 6. 3x Recessed Flush Matte-Black PBT MX Keycaps + Crisp Per-Key Backlight Halo
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        bm_sw = bmesh.new()
        bmesh.ops.create_cube(bm_sw, size=1.0)
        bmesh.ops.scale(bm_sw, vec=(mm(13.8), mm(13.8), mm(1.4)), verts=bm_sw.verts)
        bmesh.ops.translate(bm_sw, vec=(mm(kx), mm(WELL_Y_CENTER), mm(WELL_FLOOR_Z + 0.75)), verts=bm_sw.verts)
        create_mesh_obj(f"Pad_Switch_{idx}", bm_sw, mats["clutch"], parent=pad_root, smooth_angle_deg=30.0)

        # Subtle MacBook-style per-key white/cyan backlight peeking cleanly around key skirt
        glow_rings = [
            (kx - 8.55, kx + 8.55, WELL_Y_CENTER - 8.55, WELL_Y_CENTER + 8.55, 1.4, 1.4, 1.4, 1.4, WELL_FLOOR_Z + 0.12),
            (kx - 8.55, kx + 8.55, WELL_Y_CENTER - 8.55, WELL_Y_CENTER + 8.55, 1.4, 1.4, 1.4, 1.4, WELL_FLOOR_Z + 0.65),
        ]
        build_lofted_rounded_slab(f"Pad_KeyGlow_{idx}", glow_rings, mats["key_glow"], parent=pad_root, seg=6)

        build_flush_mx_keycap(f"Pad_Keycap_{idx}", kx, WELL_Y_CENTER, KEY_BASE_Z, mats, pad_root, homing=(idx == 1))

    return pad_root


# ---------------------------------------------------------------------------
# Assembly 2: OwO Terminal (Rear Base + Real Folding Hinge + 3.0" 16:10 Lid)
# ---------------------------------------------------------------------------
def build_owo_terminal(mats: dict):
    term_root = bpy.data.objects.new("OwO_Terminal_Root", None)
    bpy.context.collection.objects.link(term_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = 0.0, TERM_D

    # 1. Circular MacBook Pro silicone feet
    build_macbook_feet(
        "Term",
        [(-28.0, 17.5), (28.0, 17.5)],
        mats,
        term_root,
    )

    # 2. Satin-Brass Weighted Base plinth (exact continuous alignment with Pad!)
    brass_rings = [
        (x0 + 2.4, x1 - 2.4, y0 + 0.5, y1 - 2.4, 0.4, 0.4, 2.2, 2.2, 1.00),
        (x0 + 1.5, x1 - 1.5, y0 + 0.3, y1 - 1.5, 0.45, 0.45, 2.6, 2.6, 1.55),
        (x0 + 0.8, x1 - 0.8, y0 + 0.15, y1 - 0.8, 0.5, 0.5, 3.0, 3.0, 2.55),
        (x0 + 0.45, x1 - 0.45, y0 + 0.08, y1 - 0.45, 0.5, 0.5, 3.2, 3.2, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("Term_WeightedBase", brass_rings, mats["brass"], parent=term_root, seg=10)

    # 3. Smoky Translucent Polycarbonate RGB Diffuser Rim (exact continuous alignment!)
    diff_rings = [
        (x0 + 0.42, x1 - 0.42, y0 + 0.10, y1 - 0.42, 0.5, 0.5, 3.2, 3.2, Z_BRASS_TOP - 0.02),
        (x0 + 0.34, x1 - 0.34, y0 + 0.08, y1 - 0.34, 0.5, 0.5, 3.25, 3.25, Z_BRASS_TOP + 0.35),
        (x0 + 0.34, x1 - 0.34, y0 + 0.08, y1 - 0.34, 0.5, 0.5, 3.25, 3.25, Z_DIFF_TOP - 0.35),
        (x0 + 0.42, x1 - 0.42, y0 + 0.10, y1 - 0.42, 0.5, 0.5, 3.2, 3.2, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("Term_DiffuserRim", diff_rings, mats["diffuser"], parent=term_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Rear Deck Shell (flat Z = 6.5 -> 21.5 mm, rear hinge relief!)
    shell_rings = [
        (x0 + 0.40, x1 - 0.40, y0 + 0.12, y1 - 0.40, R_SEAM, R_SEAM, 3.2, 3.2, Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.05, y1 - 0.00, R_SEAM, R_SEAM, R_OUTER, R_OUTER, Z_DIFF_TOP + 0.50),
        (x0 + 0.00, x1 - 0.00, y0 + 0.05, y1 - 0.00, R_SEAM, R_SEAM, R_OUTER, R_OUTER, BASE_H - 0.50),
        (x0 + 0.45, x1 - 0.45, y0 + 0.25, y1 - 0.45, 0.4, 0.4, 3.1, 3.1, BASE_H),
    ]
    term_shell = build_lofted_rounded_slab("Term_AluShell", shell_rings, mats["alu"], parent=term_root, seg=10, smooth_angle_deg=None)

    # Boolean (a): Recessed MacBook folding hinge clutch bay (52.0 W x 6.5 D, Z = 16.5..22.5)
    clutch_cut = build_lofted_rounded_slab(
        "Cutter_HingeClutch",
        [
            (-26.0, 26.0, 18.6, 26.0, 1.4, 1.4, 0.4, 0.4, 16.4),
            (-26.0, 26.0, 18.6, 26.0, 1.4, 1.4, 0.4, 0.4, 23.0),
        ],
        None,
        parent=None,
        seg=6,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(term_shell, clutch_cut)

    # Boolean (b): Twin MacBook-style USB-C cutouts on left-rear flank (X = -37.5 mm)
    for tag, uy in (("Host", USBC_Y_FRONT), ("HubP1", USBC_Y_REAR)):
        uc = make_stadium_prism(f"Cutter_SideUSBC_{tag}", 8.9, 3.25, 6.4, axis="X")
        uc.location = (mm(x0 + 1.5), mm(uy), mm(USBC_Z))
        apply_boolean_diff(term_shell, uc)

    # Boolean (c): Rear passive-radiator acoustic stadium slots (Y = +24.5 mm)
    for si in range(5):
        sz = 9.0 + si * 1.45
        slot = make_stadium_prism(f"Cutter_RearSlot_{si}", 28.0, 0.80, 4.5, axis="Y")
        slot.location = (0.0, mm(y1 - 1.0), mm(sz))
        apply_boolean_diff(term_shell, slot)

    es_term = term_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_term.split_angle = math.radians(34.0)
    es_term.use_edge_angle = True

    # Dark acoustic backing plate behind rear slots
    bm_ab = bmesh.new()
    bmesh.ops.create_cube(bm_ab, size=1.0)
    bmesh.ops.scale(bm_ab, vec=(mm(30.0), mm(1.0), mm(9.0)), verts=bm_ab.verts)
    bmesh.ops.translate(bm_ab, vec=(0.0, mm(y1 - 2.2), mm(12.0)), verts=bm_ab.verts)
    create_mesh_obj("Term_RearAcousticBack", bm_ab, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=30.0)

    # 5. Twin Recessed MacBook-Style Left-Rear Flank USB-C Ports (Host + Hub Port 1)
    build_side_usbc_port("Term_USBC_Host", Vector((x0, USBC_Y_FRONT, USBC_Z)), facing_x_sign=-1.0, mats=mats, parent=term_root)
    build_side_usbc_port("Term_USBC_HubP1", Vector((x0, USBC_Y_REAR, USBC_Z)), facing_x_sign=-1.0, mats=mats, parent=term_root)

    # 6. Dual Precision Micro-Drilled Top Speaker Grilles flanking the rear deck (Y in [2.8, 16.5])
    bm_holes = bmesh.new()
    for side in (-1, 1):
        x_start = 20.0 if side > 0 else -33.2
        cols = 9
        rows = 9
        dx = 1.50
        dy = 1.48
        y_start = 3.2
        for r in range(rows):
            for c in range(cols):
                hx = x_start + c * dx + (0.40 if (r % 2 == 1) else 0.0) * side
                if abs(hx) > 34.2:
                    continue
                hy = y_start + r * dy
                res = bmesh.ops.create_cone(
                    bm_holes,
                    cap_ends=True,
                    cap_tris=False,
                    segments=12,
                    radius1=mm(0.36),
                    radius2=mm(0.36),
                    depth=mm(0.14),
                )
                bmesh.ops.translate(bm_holes, vec=(mm(hx), mm(hy), mm(BASE_H - 0.03)), verts=res["verts"])
    create_mesh_obj("Term_TopSpeakerGrilles", bm_holes, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=35.0)

    # 7. Real Black-Anodized Folding Hinge Barrel inside clutch bay (50.0 W x Ø6.4 mm)
    build_cylinder(
        "Term_HingeBarrel",
        (0.0, HINGE_BARREL_Y, HINGE_BARREL_Z),
        HINGE_BARREL_DIA / 2.0,
        HINGE_BARREL_W,
        "X",
        mats["clutch"],
        term_root,
        segs=40,
    )
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(
            f"Term_HingeCap_{tag}",
            (sgn * (HINGE_BARREL_W / 2.0 + 0.18), HINGE_BARREL_Y, HINGE_BARREL_Z),
            HINGE_BARREL_DIA / 2.0 - 0.30,
            0.35,
            "X",
            mats["alu"],
            term_root,
            segs=32,
        )

    # 8. Real Folding Razor-Bezel 3.0" 16:10 Display Lid (75.0 x 49.0 x 6.5 mm!)
    # Built in CLOSED reference pose (angle = 0 deg -> 100% flush on top of base!):
    #   - Pivot at (0, HINGE_Y=23.2, HINGE_Z=21.68)
    #   - Local X in [-37.5, +37.5] (75.0 mm)
    #   - Local Y in [-47.7, +1.3]  (49.0 mm -> world Y in [-24.5, +24.5] when closed!)
    #   - Local Z in [0.0, +6.5]    (6.5 mm -> world Z in [21.68, 28.18] when closed!)
    #   - Screen faces -Z_local (down when closed; forward toward user at Rx(-110 deg) when open!)
    lid_root = bpy.data.objects.new("Term_Lid_Root", None)
    bpy.context.collection.objects.link(lid_root)
    lid_root.parent = term_root
    lid_root.location = Vector((0.0, mm(HINGE_Y), mm(HINGE_Z)))
    lid_root.rotation_euler = Euler((math.radians(-LID_OPEN_DEG), 0.0, 0.0), "XYZ")

    lx0, lx1 = -LID_W / 2.0, +LID_W / 2.0
    ly0, ly1 = LID_Y_FRONT, LID_Y_REAR

    # (a) CNC Space Black Aluminum Lid Shell (Z_local = 0.0 -> +6.5 mm)
    # Tapered subtle chamfer at rear hinge edge (ly1) for zero-interference 110 deg swing!
    lid_rings = [
        (lx0 + 0.40, lx1 - 0.40, ly0 + 0.40, ly1 - 0.80, 3.1, 3.1, 2.8, 2.8, 0.00),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, R_OUTER, R_OUTER, R_OUTER, R_OUTER, 0.55),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, R_OUTER, R_OUTER, R_OUTER, R_OUTER, LID_THICK - 0.55),
        (lx0 + 0.48, lx1 - 0.48, ly0 + 0.48, ly1 - 0.48, 3.1, 3.1, 3.1, 3.1, LID_THICK),
    ]
    lid_shell = build_lofted_rounded_slab("Term_Lid_AluShell", lid_rings, mats["alu"], parent=lid_root, seg=10, smooth_angle_deg=36.0)

    # Apply SpaceBlack_LidBack directly onto the top planar cap of Term_Lid_AluShell!
    # Zero floating sticker seam — pure machined debossed glossy-on-matte 'OwO' emblem!
    lid_shell.data.materials.append(mats["lid_back"])
    uv_lid = lid_shell.data.uv_layers.new(name="UVMap")
    ew, eh = 22.0, 11.0
    ey_c = LID_Y_CENTER
    for poly in lid_shell.data.polygons:
        # Top cap is the planar face at Z_local = LID_THICK with normal +Z
        if poly.normal.z > 0.98 and poly.center.z > mm(LID_THICK - 0.1):
            poly.material_index = 1
            for loop_idx in poly.loop_indices:
                vco = lid_shell.data.vertices[lid_shell.data.loops[loop_idx].vertex_index].co
                u = (vco.x / mm(ew)) + 0.5
                v = ((vco.y - mm(ey_c)) / mm(eh)) + 0.5
                uv_lid.data[loop_idx].uv = (u, v)

    # (b) Internal hinge clutch bridge lug attached to lid (tucks cleanly into clutch barrel!)
    bm_lug = bmesh.new()
    bmesh.ops.create_cube(bm_lug, size=1.0)
    bmesh.ops.scale(bm_lug, vec=(mm(44.0), mm(4.2), mm(3.4)), verts=bm_lug.verts)
    bmesh.ops.translate(bm_lug, vec=(0.0, mm(-1.1), mm(1.7)), verts=bm_lug.verts)
    create_mesh_obj("Term_Lid_HingeLug", bm_lug, mats["clutch"], parent=lid_root, smooth_angle_deg=30.0)

    # (c) Ultra-Thin Matte-Black Elastomer Perimeter Display Gasket (frames cover glass, recessed behind glass front!)
    gask_rings = [
        (lx0 + 0.75, lx1 - 0.75, ly0 + 0.75, ly1 - 0.90, 2.8, 2.8, 2.5, 2.5, -0.06),
        (lx0 + 0.75, lx1 - 0.75, ly0 + 0.75, ly1 - 0.90, 2.8, 2.8, 2.5, 2.5, +0.10),
    ]
    build_lofted_rounded_slab("Term_Lid_Gasket", gask_rings, mats["silicone"], parent=lid_root, seg=10)

    # (d) Edge-to-Edge Flush Glossy Black Cover Glass (72.5 x 46.5 mm, Z_local = -0.14 -> +0.02 mm)
    glass_rings = [
        (lx0 + 1.35, lx1 - 1.35, ly0 + 1.35, ly1 - 1.35, 2.25, 2.25, 2.25, 2.25, -0.14),
        (lx0 + 1.25, lx1 - 1.25, ly0 + 1.25, ly1 - 1.25, 2.35, 2.35, 2.35, 2.35, -0.09),
        (lx0 + 1.25, lx1 - 1.25, ly0 + 1.25, ly1 - 1.25, 2.35, 2.35, 2.35, 2.35, +0.04),
    ]
    build_lofted_rounded_slab("Term_Lid_CoverGlass", glass_rings, mats["black_glass"], parent=lid_root, seg=10)

    # (e) Exact 64.6 x 40.4 mm (3.0" 16:10) Emissive AMOLED Active Area (Z_local = -0.168 mm, in front of cover glass!)
    bm_sc = bmesh.new()
    aw, ah = AMOLED_W, AMOLED_H
    ly_bot = LID_Y_CENTER + ah / 2.0
    ly_top = LID_Y_CENTER - ah / 2.0
    v_bl = bm_sc.verts.new((mm(-aw / 2), mm(ly_bot), mm(-0.168)))
    v_br = bm_sc.verts.new((mm(+aw / 2), mm(ly_bot), mm(-0.168)))
    v_tr = bm_sc.verts.new((mm(+aw / 2), mm(ly_top), mm(-0.168)))
    v_tl = bm_sc.verts.new((mm(-aw / 2), mm(ly_top), mm(-0.168)))
    f_sc = bm_sc.faces.new((v_bl, v_br, v_tr, v_tl))
    uv_sc = bm_sc.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_sc.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_sc].uv = uv_co
    create_mesh_obj("Term_AMOLED_Active", bm_sc, mats["amoled"], parent=lid_root, smooth_angle_deg=None, recalc_normals=False)

    return term_root, lid_root


# ---------------------------------------------------------------------------
# Load & Precision-Fit Verified Medium Adult Right Hand (View 3)
# ---------------------------------------------------------------------------
def load_and_fit_medium_hand():
    """
    Append MediumRightHand from medium_hand.blend, align Index/Middle/Ring fingertips
    cleanly (<0.3 mm, 0 collisions) onto the 3 recessed flush MX keycaps at
    Y = WELL_Y_CENTER (-12.3 mm), Z_dish = 20.85 mm, with wrist safely above desk (Z > 0).
    """
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename="MediumRightHand",
    )
    hand_root = bpy.data.objects["MediumRightHand_Root"]
    hand_mesh = bpy.data.objects["MediumRightHand_Mesh"]

    # First measure default fingertip pads & wrist in rest pose at origin
    bpy.context.view_layer.update()

    def eval_hand_verts_mm():
        deps = bpy.context.evaluated_depsgraph_get()
        eval_obj = hand_mesh.evaluated_get(deps)
        mesh = eval_obj.to_mesh()
        mat_w = eval_obj.matrix_world
        pts = np.array([(mat_w @ v.co) * 1000.0 for v in mesh.vertices], dtype=np.float64)
        eval_obj.to_mesh_clear()
        return pts

    # Rotate hand gently by -2.4 deg around X pivoted at fingertips (0, 0, 27.75 mm)
    # so wrist lifts ~+6.3 mm when lowering fingertips from 27.75 mm to 20.95 mm!
    tilt_rad = math.radians(-2.4)
    # Compute exact root translation to map local pivot (0, 0, 27.75) -> world (0, WELL_Y_CENTER, 20.95)
    pivot_local = Vector((0.0, 0.0, mm(27.75)))
    target_world = Vector((0.0, mm(WELL_Y_CENTER), mm(20.98)))
    rot_mat = Euler((tilt_rad, 0.0, 0.0), "XYZ").to_matrix()
    hand_root.rotation_euler = Euler((tilt_rad, 0.0, 0.0), "XYZ")
    hand_root.location = target_world - (rot_mat @ pivot_local)
    bpy.context.view_layer.update()

    # Measure evaluated Subsurf mesh fingertip lows over each of the 3 keys!
    pts = eval_hand_verts_mm()
    key_xs = (-KEY_PITCH, 0.0, +KEY_PITCH)
    tip_zs = []
    for kx in key_xs:
        mask = (np.abs(pts[:, 0] - kx) < 5.0) & (np.abs(pts[:, 1] - WELL_Y_CENTER) < 5.0) & (pts[:, 2] < 26.0)
        tip_zs.append(float(np.min(pts[mask, 2])))

    # Fine-tune Z so the lowest of the 3 fingertip pads kisses Z = 20.92 mm (+0.07 mm above 20.85 mm dish!)
    target_lowest_tip = 20.92
    dz_fix = target_lowest_tip - min(tip_zs)
    hand_root.location.z += mm(dz_fix)
    bpy.context.view_layer.update()

    # Final verification audit!
    pts = eval_hand_verts_mm()
    min_z_all = float(np.min(pts[:, 2]))
    front_lip_mask = (np.abs(pts[:, 0]) < 37.5) & (pts[:, 1] > -24.5) & (pts[:, 1] < -21.5)
    min_z_front_lip = float(np.min(pts[front_lip_mask, 2])) if np.any(front_lip_mask) else 999.0

    # Check zero collisions with Pad body (outside the key well) & Terminal body (Y >= 0, Z <= 21.5)
    pad_rim_collide = np.sum(
        (np.abs(pts[:, 0]) < 37.4)
        & (pts[:, 1] > -24.4)
        & (pts[:, 1] < 0.0)
        & (pts[:, 2] < BASE_H - 0.05)
        & ~((np.abs(pts[:, 0]) < WELL_W / 2.0) & (pts[:, 1] > WELL_Y_CENTER - WELL_D / 2.0) & (pts[:, 1] < WELL_Y_CENTER + WELL_D / 2.0))
    )
    term_collide = np.sum(
        (np.abs(pts[:, 0]) < 37.4)
        & (pts[:, 1] >= 0.0)
        & (pts[:, 1] < 24.4)
        & (pts[:, 2] < BASE_H - 0.05)
    )

    final_tips = []
    for name_f, kx in zip(("Index", "Middle", "Ring"), key_xs):
        mask = (np.abs(pts[:, 0] - kx) < 5.0) & (np.abs(pts[:, 1] - WELL_Y_CENTER) < 5.0) & (pts[:, 2] < 26.0)
        z_min = float(np.min(pts[mask, 2]))
        final_tips.append((name_f, z_min, z_min - 20.85))

    print("=== HAND FIT VERIFICATION (v02) ===")
    for name_f, z_min, gap in final_tips:
        print(f"  {name_f:6s}: min_Z = {z_min:.2f} mm (gap to 20.85 mm dish = {gap:+.2f} mm)")
    print(f"  Overall min Z (desk = 0.00): {min_z_all:.2f} mm")
    print(f"  Front lip clearance (deck = {BASE_H:.2f}): min_Z = {min_z_front_lip:.2f} mm (gap = {min_z_front_lip - BASE_H:+.2f} mm)")
    print(f"  Collisions: desk={int(np.sum(pts[:, 2] < 0.0))}, pad_rim={int(pad_rim_collide)}, term={int(term_collide)}")

    return hand_root


def set_collection_hidden(col_name: str, hidden: bool):
    col = bpy.data.collections.get(col_name)
    if col is None:
        return
    col.hide_render = hidden
    col.hide_viewport = hidden
    for obj in col.all_objects:
        obj.hide_render = hidden
        obj.hide_viewport = hidden


# ---------------------------------------------------------------------------
# Studio Environment, Lighting Rig & Camera Utility
# ---------------------------------------------------------------------------
def build_studio_environment(mats: dict):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=mm(2000.0))
    create_mesh_obj("Studio_Desk", bm, mats["desk"], parent=None, smooth_angle_deg=None)

    lights = {}

    def add_area_light(name, loc_mm, target_mm, size_x_mm, size_y_mm, energy, color, spread_deg=85.0):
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

    # 1. Front-Left Key Softbox (clean grazing highlight, zero glare on 20 deg reclined OLED!)
    add_area_light("Key_FrontLeft", (-340, -90, 290), (0, 0, 26), 280, 180, 1.45, (0.96, 0.98, 1.00), spread_deg=72.0)

    # 2. Right Fill Softbox
    add_area_light("Fill_Right", (340, 50, 250), (0, 0, 22), 300, 180, 0.85, (0.86, 0.93, 1.00), spread_deg=82.0)

    # 3. Overhead-Rear Rim Strip (traces razor-thin 6.5 mm lid bevel & top-lid emblem sheen!)
    add_area_light("Rim_TopRear", (15, 195, 250), (0, 0, 32), 320, 75, 2.35, (0.95, 0.98, 1.00), spread_deg=58.0)

    # 4. Low Warm Brass Accent Light (wakes up satin-brass Weighted Base & left-flank USB-C ports!)
    add_area_light("Accent_BrassLow", (-210, -180, 42), (-15, 0, 8), 220, 48, 0.55, (1.00, 0.90, 0.74), spread_deg=65.0)

    # 5. Soft Warm Overhead Skin Key (for View 3 hand-scale render)
    add_area_light("Key_HandWarm", (180, -240, 290), (-5, -55, 35), 260, 200, 0.0, (1.00, 0.95, 0.90), spread_deg=75.0)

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
# Main Render Pipeline (3 Locked Views)
# ---------------------------------------------------------------------------
def main():
    reset_scene()

    amoled_png = generate_amoled_texture_16x10(os.path.join(TMP_DIR, "amoled_ui_16x10.png"))
    emblem_png = generate_lid_emblem_texture(os.path.join(TMP_DIR, "lid_emblem.png"))
    mats = build_materials(amoled_png, emblem_png)

    pad_root = build_owo_pad(mats)
    term_root, lid_root = build_owo_terminal(mats)
    lights = build_studio_environment(mats)
    hand_root = load_and_fit_medium_hand()

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    blend_path = os.path.join(TMP_DIR, "mbp_v02_edge_to_edge_30.blend")

    # ------------------------------------------------------------------
    # VIEW 1: 01-open-docked.png (Hero 3/4 Open at 110 deg, huge 3.0" 16:10 OLED!)
    # ------------------------------------------------------------------
    set_collection_hidden("MediumRightHand", True)
    lid_root.rotation_euler = Euler((math.radians(-LID_OPEN_DEG), 0.0, 0.0), "XYZ")
    mats["amoled_bsdf"].inputs["Emission Strength"].default_value = 3.2
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 1.15
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 4.6

    lights["Key_FrontLeft"].data.energy = 1.35
    lights["Fill_Right"].data.energy = 0.78
    lights["Rim_TopRear"].data.energy = 2.15
    lights["Accent_BrassLow"].data.energy = 0.52
    lights["Key_HandWarm"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(-178.0, -252.0, 148.0),
        target_mm=(0.0, 3.0, 34.0),
        lens_mm=64.0,
        fstop=18.0,
    )
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    scene.render.filepath = os.path.join(OUT_DIR, "01-open-docked.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 2: 02-folded-closed.png (FOLDED SHUT 100% Flush — 75 x 49 x 28.2 mm!)
    # Shows debossed Space Black 'OwO' emblem, front thumb scoop, twin left-rear
    # USB-C ports peeking cleanly, satin-brass base, standby smoky RGB glow!
    # ------------------------------------------------------------------
    set_collection_hidden("MediumRightHand", True)
    lid_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    mats["amoled_bsdf"].inputs["Emission Strength"].default_value = 0.0  # Display off while closed!
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 0.0
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 1.35  # Rich standby smoky cyan glow!

    lights["Key_FrontLeft"].data.energy = 1.30
    lights["Fill_Right"].data.energy = 0.68
    lights["Rim_TopRear"].data.energy = 3.15  # Catches glossy-on-matte debossed 'OwO' emblem!
    lights["Accent_BrassLow"].data.energy = 0.74  # Illuminates brass plinth + twin USB-C ports!
    lights["Key_HandWarm"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(-162.0, -154.0, 106.0),
        target_mm=(-2.0, -1.0, 13.5),
        lens_mm=70.0,
        fstop=18.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "02-folded-closed.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 3: 03-hand-scale.png (Elevated 3/4 with MediumRightHand on 3 Keys!)
    # ------------------------------------------------------------------
    set_collection_hidden("MediumRightHand", False)
    lid_root.rotation_euler = Euler((math.radians(-LID_OPEN_DEG), 0.0, 0.0), "XYZ")
    mats["amoled_bsdf"].inputs["Emission Strength"].default_value = 3.2
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 1.15
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 4.6

    lights["Key_FrontLeft"].data.energy = 1.05
    lights["Fill_Right"].data.energy = 0.55
    lights["Rim_TopRear"].data.energy = 1.85
    lights["Accent_BrassLow"].data.energy = 0.40
    lights["Key_HandWarm"].data.energy = 0.35

    setup_camera(
        cam_obj,
        loc_mm=(-258.0, -308.0, 265.0),
        target_mm=(-4.0, -30.0, 28.0),
        lens_mm=56.0,
        fstop=16.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "03-hand-scale.png")
    bpy.ops.render.render(write_still=True)

    print("ALL 3 RENDERS COMPLETE:", OUT_DIR)


if __name__ == "__main__":
    main()
