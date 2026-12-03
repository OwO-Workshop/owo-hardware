"""
OwO Terminal S4 — Speakerless Slim Wedge "Exact 5.00x User-Screenshot LEGO Part 3039 + Part 2412b"
+ 5.00x Part 2412b OwO Pad S4 (80.0 x 40.0 x 16.0 mm, 22.2 mm low-profile PBT caps)
+ True 1:1 Real-Size LEGO Part 3039 (2x2 45.0 deg Rock Raiders Slope, 15.8 x 15.8 x 9.6 mm, 2x studs)
  & Part 2412b (1x2 3-Bar Grille Tile, 15.8 x 7.8 x 3.2 mm, 3 parallel bars + 2 open slots!)
Photorealistic Product Photography Renderer (Blender 5.2.1 LTS, Cycles METAL GPU).

100% Exact 5.00x Scale Millimeter Geometry (1 mm = 0.001 m; 1 stud = 40.0 mm; 1 plate = 16.0 mm; 1 brick = 48.0 mm):
  1. OwO Terminal S4 (Studless 5.00x LEGO Part 3039 2x2 45.0 deg Slope): 80.0 W x 80.0 D x 48.0 H mm
       * ZERO speaker, ZERO acoustic chamber, ZERO studs, ZERO flank ribs, ZERO external buttons
       * R1.0 mm crisp vertical corners, 0.45 mm 45 deg hairline LEGO CNC chamfers
       * 1.0 mm recessed silicone desk gap (72 x 72 mm foot pad, Z = 0.0..1.0 mm)
       * 3.5 mm exposed C36000 satin-brass Weighted Base (80 x 80 mm, Z = 1.0..4.5 mm)
       * 2.0 mm smoky translucent PC Diffuser Rim (78.8 x 78.8 mm, 0.60 mm inset, Z = 4.5..6.5 mm)
       * Bead-blasted matte-black anodized 6061-T6 aluminum monolith (#16181C, Z = 6.5..48.0 mm):
         - Exact 8.0 mm front vertical toe lip (1.6 mm x 5; Y = 0.0, Z = 0.0..8.0 mm)
         - Pure unbroken 45.0 deg flat slope (Y = 0.0..40.0 mm, Z = 8.0..48.0 mm, 56.57 mm face)
         - Exact 40.0 mm flat horizontal smooth top plateau (Y = 40.0..80.0 mm, Z = 48.0 mm)
       * Verified 2.41" BOE B024JMV-N50-6DP0 4:3 AMOLED flush on 45.0 deg slope:
         - 3.50 mm top brow along slope -> s = 14.35..53.07 mm
         - Cover glass (51.56 x 38.72 mm): Y_glass = [10.15, 37.53], Z_glass = [18.15, 45.53] mm
         - Active OLED (48.96 x 36.72 mm): Y_active = [10.85, 36.82], Z_active = [18.85, 44.82] mm
           (+2.85 mm completely above the 16.0 mm OwO Pad deck!)
         - Pure #000000 OLED ink with Rock Raiders UI ("OwO S4 • 5X 3039", ( ◉ ◡ ◉ ), "> claude: ready")
       * Sleek unbroken rear wall (Y = +80.0 mm): ONLY 2x recessed stainless USB-C ports at
         X = ±14.0 mm, Z = 10.5 mm (braided matte-black Host USB-C cable plugged into X = -14.0).
  2. OwO Pad S4 (Studless 5.00x LEGO Part 2412b 1x2 Tile): 80.0 W x 40.0 D x 16.0 H mm (1/3 Terminal height!)
       * Combined docked footprint: EXACT 80.0 x 120.0 x 48.0 mm (100.0% 5.00x user screenshot replica!)
       * 1.0 mm silicone desk gap, 2.5 mm satin-brass Weighted Base (Z = 1.0..3.5 mm),
         1.8 mm smoky PC Diffuser Rim (78.8 x 38.8 mm, Z = 3.5..5.3 mm),
         10.7 mm bead-blasted matte-black CNC aluminum tile body (Z = 5.3..16.0 mm, R1.0, 0.45 mm chamfers).
       * 3x matte-black sculpted low-profile/DSA PBT keycaps (18.14 x 18.14 mm, 19.05 mm pitch,
         Y_keys = -20.0 mm, rim Z = 22.20 mm, dish Z = 21.75 mm) + subtle teal/amber per-key glow.
  3. True 1:1 Real-Size LEGO Twin Matching User Screenshot (15.8 x 23.8 x 9.6 mm):
       * Part 3039 (2x2 45.0 deg Rock Raiders Slope): 15.8 x 15.8 x 9.6 mm, 1.6 mm toe, 45.0 deg
         slope with subtle matte molded texture + miniature Rock Raiders console print, 2x real
         Ø4.8 x 1.8 mm studs on 8.0 mm pitch, Dark Bluish Grey ABS.
       * Part 2412b (1x2 3-Bar Grille Tile): 15.8 x 7.8 x 3.2 mm, glossy black/graphite LEGO ABS,
         3 parallel longitudinal bars, 2 full open slots, notched end walls, central underside peg,
         0.2 mm real LEGO seam directly in front of Part 3039!

Outputs (1280x720 PNG, 96 samples + OpenImageDenoise, AgX - Punchy, f/5.6 DoF):
  1. docs/slim-wedges/s04-exact-lego-3039-2412/01-hero-with-lego.png
  2. docs/slim-wedges/s04-exact-lego-3039-2412/02-hand-in-use.png
  3. docs/slim-wedges/s04-exact-lego-3039-2412/03-side-with-lego.png
Packed .blend for Wave 2 lineup append:
  $OWO_TMP_DIR/owo-terminal/slim-s04/s04_slim.blend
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
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

MM = 0.001

REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
_OWO_ASSET_DIR = os.environ.get("OWO_ASSET_DIR", "").strip() or os.path.join(_OWO_TMP_ROOT, "assets")
OUT_DIR = os.path.join(REPO_ROOT, "docs/slim-wedges/s04-exact-lego-3039-2412")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "slim-s04")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")
HAND_COLLECTION = "MediumRightHand"
HAND_ROOT_NAME = "MediumRightHand_Root"
HAND_MESH_NAME = "MediumRightHand_Mesh"
PRODUCT_COLLECTION = "S4_ExactLego3039_2412"

# ---------------------------------------------------------------------------
# Exact 5.00x User-Screenshot LEGO Part 3039 + Part 2412b Datums (all in mm)
# ---------------------------------------------------------------------------
TERM_W = 80.0
TERM_D = 80.0
TERM_H = 48.0
TERM_TOE_Z = 8.0                                  # Exact 5.00x Part 3039 1.6 mm front toe!
TERM_SLOPE_DEG = 45.0
TERM_SLOPE_RAD = math.radians(TERM_SLOPE_DEG)
TERM_SLOPE_RISE = TERM_H - TERM_TOE_Z             # 40.0000 mm
TERM_SLOPE_RUN = TERM_SLOPE_RISE                  # 40.0000 mm (exact 45.0 deg)
TERM_SLOPE_LEN = TERM_SLOPE_RUN * math.sqrt(2.0)  # 56.56854 mm
TERM_CROWN_D = TERM_D - TERM_SLOPE_RUN            # 40.0000 mm exact flat top plateau
LEGO_CORNER_R = 1.0                               # Crisp R1.0 mm vertical corners
LEGO_CHAMFER = 0.45                               # Hairline 0.45 mm LEGO CNC chamfers

# Terminal Base Stack (Z = 0.0..6.5 mm, leaving 1.5 mm alu front toe lip up to Z = 8.0 mm)
TERM_FOOT_Z = 1.0
TERM_BRASS_H = 3.5                                # Z = 1.0..4.5 mm
TERM_BRASS_TOP = TERM_FOOT_Z + TERM_BRASS_H       # 4.5 mm
TERM_DIFF_H = 2.0                                 # Z = 4.5..6.5 mm
TERM_DIFF_TOP = TERM_BRASS_TOP + TERM_DIFF_H      # 6.5 mm
TERM_USBC_Z = 10.5                                # 2x rear USB-C at X = ±14.0 mm, Z = 10.5 mm

# Verified 2.41" BOE B024JMV-N50-6DP0 4:3 AMOLED flush on exact 45.0 deg slope
GLASS_W = 51.56
GLASS_H = 38.72
ACTIVE_W = 48.96
ACTIVE_H = 36.72
DISP_TOP_BROW_SLOPE = 3.50                        # 3.50 mm top brow along the 56.57 mm slope
DISP_S_TOP = TERM_SLOPE_LEN - DISP_TOP_BROW_SLOPE # 53.06854 mm
DISP_S_BOT = DISP_S_TOP - GLASS_H                 # 14.34854 mm
DISP_S_MID = 0.5 * (DISP_S_BOT + DISP_S_TOP)      # 33.70854 mm
DISP_CENTER_Y = DISP_S_MID * math.cos(TERM_SLOPE_RAD)               # 23.8355 mm
DISP_CENTER_Z = TERM_TOE_Z + DISP_S_MID * math.sin(TERM_SLOPE_RAD)  # 31.8355 mm

# OwO Pad S4 (Exact 5.00x Part 2412b / 3069: 80.0 W x 40.0 D x 16.0 H mm = 1/3 Terminal height!)
PAD_W = 80.0
PAD_D = 40.0
PAD_H = 16.0
PAD_CY = -PAD_D * 0.5                             # -20.0 mm
PAD_FOOT_Z = 1.0
PAD_BRASS_H = 2.5                                 # Z = 1.0..3.5 mm
PAD_BRASS_TOP = PAD_FOOT_Z + PAD_BRASS_H          # 3.5 mm
PAD_DIFF_H = 1.8                                  # Z = 3.5..5.3 mm
PAD_DIFF_TOP = PAD_BRASS_TOP + PAD_DIFF_H         # 5.3 mm
KEY_Y = -20.0                                     # Centered cleanly on the 40.0 mm Pad deck!
KEY_PITCH = 19.05
KEY_TOP_Z = 22.20                                 # Low-profile/DSA rim (+6.2 mm proud of 16 mm deck)
KEY_CAP_H = 6.60                                  # Seated slightly recessed at Z = 15.60..22.20 mm

# True 1:1 Real-Size LEGO Dimensions (mm)
LEGO_W = 15.8                                     # 2 studs (16.0 - 0.2 clearance)
LEGO_3039_D = 15.8                                # Part 3039 2x2 45 deg slope
LEGO_2412_D = 7.8                                 # Part 2412b 1x2 3-bar grille tile
LEGO_3039_H = 9.6                                 # 1 brick = 3 plates
LEGO_2412_H = 3.2                                 # 1 plate = 1/3 brick
LEGO_SKIRT_H = 1.6                                # Part 3039 lower vertical lip
LEGO_STUD_D = 4.8                                 # Real LEGO stud diameter
LEGO_STUD_H = 1.8                                 # Real LEGO stud height
LEGO_STUD_PITCH = 8.0                             # Real 1 LU = 8.0 mm
LEGO_GAP = 0.2                                    # Real inter-brick clearance


# ---------------------------------------------------------------------------
# 1. Pure-Python High-Res PNG Generators (AMOLED UI + LEGO 3039 Console Print)
# ---------------------------------------------------------------------------

FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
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
    "c": ["00000", "00000", "01110", "10000", "10000", "10000", "01110"],
    "d": ["00001", "00001", "01111", "10001", "10001", "10001", "01111"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
    "l": ["01100", "00100", "00100", "00100", "00100", "00100", "01110"],
    "m": ["00000", "00000", "11010", "10101", "10101", "10001", "10001"],
    "r": ["00000", "00000", "10110", "11001", "10000", "10000", "10000"],
    "u": ["00000", "00000", "10001", "10001", "10001", "10001", "01111"],
    "w": ["00000", "00000", "10001", "10101", "10101", "11011", "10001"],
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
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def write_png(filepath, width, height, pixels_rgb):
    def png_chunk(chunk_type, data):
        chunk = chunk_type + data
        crc = zlib.crc32(chunk) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk + struct.pack(">I", crc)

    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw.extend(pixels_rgb[y * stride:(y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", ihdr)
    png += png_chunk(b"IDAT", zlib.compress(bytes(raw), level=6))
    png += png_chunk(b"IEND", b"")

    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "wb") as f:
        f.write(png)


class PixelCanvas:
    def __init__(self, width, height, bg=(0, 0, 0)):
        self.w = width
        self.h = height
        self.buf = bytearray(width * height * 3)
        if bg != (0, 0, 0):
            r, g, b = bg
            for i in range(0, len(self.buf), 3):
                self.buf[i] = r
                self.buf[i + 1] = g
                self.buf[i + 2] = b

    def blend_px(self, x, y, col, alpha):
        if x < 0 or x >= self.w or y < 0 or y >= self.h or alpha <= 0.0:
            return
        idx = (y * self.w + x) * 3
        a = min(1.0, alpha)
        self.buf[idx] = min(255, int(self.buf[idx] * (1.0 - a) + col[0] * a))
        self.buf[idx + 1] = min(255, int(self.buf[idx + 1] * (1.0 - a) + col[1] * a))
        self.buf[idx + 2] = min(255, int(self.buf[idx + 2] * (1.0 - a) + col[2] * a))

    def add_px(self, x, y, col, strength):
        if x < 0 or x >= self.w or y < 0 or y >= self.h or strength <= 0.0:
            return
        idx = (y * self.w + x) * 3
        self.buf[idx] = min(255, int(self.buf[idx] + col[0] * strength))
        self.buf[idx + 1] = min(255, int(self.buf[idx + 1] + col[1] * strength))
        self.buf[idx + 2] = min(255, int(self.buf[idx + 2] + col[2] * strength))

    def fill_rect(self, x0, y0, x1, y1, col):
        x0, x1 = max(0, int(x0)), min(self.w, int(x1))
        y0, y1 = max(0, int(y0)), min(self.h, int(y1))
        for y in range(y0, y1):
            row = y * self.w * 3
            for x in range(x0, x1):
                i = row + x * 3
                self.buf[i] = col[0]
                self.buf[i + 1] = col[1]
                self.buf[i + 2] = col[2]

    def draw_rounded_rect(self, x0, y0, x1, y1, r, col, glow_r=0.0, glow_col=None, glow_str=0.35):
        pad = int(glow_r + 3)
        cx0, cy0 = x0 + r, y0 + r
        cx1, cy1 = x1 - r, y1 - r
        for y in range(max(0, int(y0) - pad), min(self.h, int(y1) + pad)):
            for x in range(max(0, int(x0) - pad), min(self.w, int(x1) + pad)):
                qx = max(cx0 - x, 0.0, x - cx1)
                qy = max(cy0 - y, 0.0, y - cy1)
                d = math.hypot(qx, qy) - r
                if d <= 0.5:
                    self.blend_px(x, y, col, min(1.0, max(0.0, 0.5 - d)))
                elif glow_r > 0.0 and d < glow_r:
                    g = math.exp(-((d / (glow_r * 0.42)) ** 2)) * glow_str
                    self.add_px(x, y, glow_col or col, g)

    def draw_circle(self, cx, cy, r, col, glow_r=0.0, glow_col=None, glow_str=0.35):
        pad = int(r + glow_r + 3)
        for y in range(max(0, int(cy) - pad), min(self.h, int(cy) + pad)):
            for x in range(max(0, int(cx) - pad), min(self.w, int(cx) + pad)):
                d = math.hypot(x - cx, y - cy) - r
                if d <= 0.5:
                    self.blend_px(x, y, col, min(1.0, max(0.0, 0.5 - d)))
                elif glow_r > 0.0 and d < glow_r:
                    g = math.exp(-((d / (glow_r * 0.42)) ** 2)) * glow_str
                    self.add_px(x, y, glow_col or col, g)

    def draw_ring(self, cx, cy, r, thick, col, glow_r=0.0, glow_col=None, glow_str=0.32):
        pad = int(r + thick + glow_r + 3)
        for y in range(max(0, int(cy) - pad), min(self.h, int(cy) + pad)):
            for x in range(max(0, int(cx) - pad), min(self.w, int(cx) + pad)):
                d = abs(math.hypot(x - cx, y - cy) - r) - thick * 0.5
                if d <= 0.5:
                    self.blend_px(x, y, col, min(1.0, max(0.0, 0.5 - d)))
                elif glow_r > 0.0 and d < glow_r:
                    g = math.exp(-((d / (glow_r * 0.42)) ** 2)) * glow_str
                    self.add_px(x, y, glow_col or col, g)

    def draw_capsule(self, ax, ay, bx, by, r, col, glow_r=0.0, glow_col=None, glow_str=0.32):
        minx = max(0, int(min(ax, bx) - r - glow_r - 3))
        maxx = min(self.w, int(max(ax, bx) + r + glow_r + 3))
        miny = max(0, int(min(ay, by) - r - glow_r - 3))
        maxy = min(self.h, int(max(ay, by) + r + glow_r + 3))
        abx, aby = bx - ax, by - ay
        ab2 = max(1e-6, abx * abx + aby * aby)
        for y in range(miny, maxy):
            for x in range(minx, maxx):
                t = max(0.0, min(1.0, ((x - ax) * abx + (y - ay) * aby) / ab2))
                px, py = ax + t * abx, ay + t * aby
                d = math.hypot(x - px, y - py) - r
                if d <= 0.6:
                    self.blend_px(x, y, col, min(1.0, max(0.0, 0.6 - d)))
                elif glow_r > 0.0 and d < glow_r:
                    g = math.exp(-((d / (glow_r * 0.42)) ** 2)) * glow_str
                    self.add_px(x, y, glow_col or col, g)

    def fill_poly(self, pts, col):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        minx, maxx = max(0, int(min(xs)) - 1), min(self.w, int(max(xs)) + 2)
        miny, maxy = max(0, int(min(ys)) - 1), min(self.h, int(max(ys)) + 2)
        n = len(pts)
        for y in range(miny, maxy):
            py = y + 0.5
            for x in range(minx, maxx):
                px = x + 0.5
                inside = False
                j = n - 1
                for i in range(n):
                    xi, yi = pts[i]
                    xj, yj = pts[j]
                    if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi):
                        inside = not inside
                    j = i
                if inside:
                    self.blend_px(x, y, col, 1.0)

    def draw_text(self, text, x, y, scale, col, spacing=1):
        cur_x = x
        for ch in text:
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            for gy, row_str in enumerate(glyph):
                for gx, bit in enumerate(row_str):
                    if bit == "1":
                        self.fill_rect(
                            cur_x + gx * scale,
                            y + gy * scale,
                            cur_x + (gx + 1) * scale,
                            y + (gy + 1) * scale,
                            col,
                        )
            cur_x += (5 + spacing) * scale


def generate_amoled_texture(filepath):
    """
    Generate crisp 1200x900 (2x supersampled 600x450) pure-#000000 OLED artwork:
    'OwO S4 • 5X 3039', expressive glowing OwO face ( ◉ ◡ ◉ ), Rock Raiders Energy Crystal
    telemetry, and '> claude: ready' + '48mm' status bar!
    """
    W, H = 1200, 900
    cv = PixelCanvas(W, H, bg=(0, 0, 0))  # Pure #000000 OLED ink!

    TEAL = (14, 248, 220)
    TEAL_CORE = (210, 255, 248)
    TEAL_DIM = (8, 64, 66)
    CRYSTAL_LIME = (70, 255, 130)
    CRYSTAL_CORE = (215, 255, 225)
    AMBER = (255, 166, 38)
    AMBER_BRIGHT = (255, 218, 128)
    AMBER_DIM = (110, 58, 14)
    WHITE = (242, 252, 255)

    # 1. Subtle retro LEGO Space / Rock Raiders corner HUD brackets + micro radar ticks
    m, bk, th = 34, 48, 4
    for (x0, y0, dx, dy, col) in [
        (m, m, 1, 1, TEAL_DIM),
        (W - m, m, -1, 1, AMBER_DIM),
        (m, H - m, 1, -1, TEAL_DIM),
        (W - m, H - m, -1, -1, AMBER_DIM),
    ]:
        cv.fill_rect(min(x0, x0 + dx * bk), y0, max(x0, x0 + dx * bk), y0 + th, col)
        cv.fill_rect(x0, min(y0, y0 + dy * bk), x0 + th, max(y0, y0 + dy * bk), col)

    for gx in range(110, W - 90, 96):
        cv.fill_rect(gx, 142, gx + 4, 146, (8, 42, 46))
        cv.fill_rect(gx, 742, gx + 4, 746, (8, 42, 46))
    for gy in range(210, 700, 96):
        cv.fill_rect(64, gy, 74, gy + 3, (12, 52, 54))
        cv.fill_rect(W - 74, gy, W - 64, gy + 3, (56, 32, 10))

    # 2. Top Header: glowing status dot + "OwO S4" • "5X 3039" + "48mm"
    cv.draw_circle(82, 90, 11, TEAL, glow_r=26, glow_col=TEAL, glow_str=0.45)
    cv.draw_circle(82, 90, 5, TEAL_CORE)
    cv.draw_text("OwO S4", 116, 68, 6, WHITE, spacing=1)
    cv.draw_circle(362, 89, 7, AMBER, glow_r=16, glow_col=AMBER, glow_str=0.45)
    cv.draw_text("5X 3039", 392, 68, 6, TEAL, spacing=1)
    cv.draw_text("48mm", 988, 68, 6, AMBER_BRIGHT, spacing=1)

    cv.fill_rect(64, 134, 420, 137, (10, 72, 74))
    cv.fill_rect(780, 134, W - 64, 137, (92, 52, 14))

    # 3. Centerpiece: Expressive Glowing OwO Face ( ◉ ◡ ◉ )
    eye_y = 408
    left_ex, right_ex = 398, 802
    for ex in (left_ex, right_ex):
        cv.draw_circle(ex, eye_y, 82, TEAL_DIM, glow_r=48, glow_col=TEAL, glow_str=0.42)
        cv.draw_ring(ex, eye_y, 76, 16, TEAL, glow_r=26, glow_col=TEAL, glow_str=0.45)
        cv.draw_ring(ex, eye_y, 76, 5, TEAL_CORE)
        cv.draw_circle(ex, eye_y, 40, TEAL, glow_r=18, glow_col=TEAL_CORE, glow_str=0.35)
        cv.draw_circle(ex, eye_y, 26, TEAL_CORE)
        cv.draw_circle(ex - 20, eye_y - 22, 13, WHITE)
        cv.draw_circle(ex + 18, eye_y + 18, 6, WHITE)

    smile_cx, smile_cy = 600, 444
    smile_rx, smile_ry = 76, 46
    pts = []
    for k in range(25):
        ang = math.radians(15.0 + 150.0 * (k / 24.0))
        pts.append((smile_cx + smile_rx * math.cos(ang), smile_cy + smile_ry * math.sin(ang)))
    for k in range(len(pts) - 1):
        ax, ay = pts[k]
        bx, by = pts[k + 1]
        cv.draw_capsule(ax, ay, bx, by, 12.0, WHITE, glow_r=26, glow_col=AMBER, glow_str=0.32)
        cv.draw_capsule(ax, ay, bx, by, 6.5, TEAL_CORE)

    for bx in (264, 902):
        for k in range(3):
            ox = bx + k * 22
            cv.draw_capsule(ox, 524, ox + 10, 506, 5.5, AMBER, glow_r=14, glow_col=AMBER, glow_str=0.36)

    # 4. Rock Raiders Glowing Energy Crystal Icon (lower-left telemetry)
    cx_cry, cy_cry = 166, 650
    crystal_outer = [
        (cx_cry, cy_cry - 58),
        (cx_cry + 30, cy_cry - 22),
        (cx_cry + 24, cy_cry + 46),
        (cx_cry, cy_cry + 60),
        (cx_cry - 24, cy_cry + 46),
        (cx_cry - 30, cy_cry - 22),
    ]
    crystal_inner = [
        (cx_cry, cy_cry - 36),
        (cx_cry + 16, cy_cry - 12),
        (cx_cry + 12, cy_cry + 28),
        (cx_cry, cy_cry + 38),
        (cx_cry - 12, cy_cry + 28),
        (cx_cry - 16, cy_cry - 12),
    ]
    cv.draw_circle(cx_cry, cy_cry, 22, CRYSTAL_LIME, glow_r=64, glow_col=CRYSTAL_LIME, glow_str=0.36)
    cv.fill_poly(crystal_outer, CRYSTAL_LIME)
    cv.fill_poly(crystal_inner, CRYSTAL_CORE)
    cv.draw_capsule(cx_cry, cy_cry - 56, cx_cry, cy_cry + 58, 2.0, WHITE)
    cv.draw_capsule(cx_cry - 28, cy_cry - 20, cx_cry + 28, cy_cry - 20, 2.0, TEAL_CORE)

    # 5. Telemetry Bar Array + Rock Raiders Hazard Chevrons
    bars = [24, 42, 66, 90, 56, 78, 102, 68, 48, 84, 62, 36, 54, 72, 44, 28]
    bar_w, bar_gap = 20, 14
    start_x = 340
    base_y = 696
    for i, bh in enumerate(bars):
        bx0 = start_x + i * (bar_w + bar_gap)
        t = i / (len(bars) - 1)
        col = (
            int(TEAL[0] * (1 - t) + AMBER[0] * t),
            int(TEAL[1] * (1 - t) + AMBER[1] * t),
            int(TEAL[2] * (1 - t) + AMBER[2] * t),
        )
        cv.draw_rounded_rect(bx0, base_y - bh, bx0 + bar_w, base_y, 5, col, glow_r=12, glow_col=col, glow_str=0.22)

    for k in range(4):
        hx = 948 + k * 34
        cv.fill_poly([(hx, 696), (hx + 18, 696), (hx + 30, 668), (hx + 12, 668)], AMBER)

    # 6. Bottom Status Bar: "> claude: ready" + "45 DEG"
    cv.draw_circle(78, 796, 8, CRYSTAL_LIME, glow_r=18, glow_col=CRYSTAL_LIME, glow_str=0.45)
    cv.draw_text("> claude: ready", 104, 776, 6, WHITE, spacing=1)
    cv.draw_text("45 DEG", 914, 776, 6, AMBER_BRIGHT, spacing=1)

    write_png(filepath, W, H, cv.buf)


def generate_lego_3039_console_texture(filepath):
    """
    Authentic classic LEGO Rock Raiders Part 3039 2x2 45 deg Computer Slope pad-print on
    Dark Bluish Grey ABS (#4B5158 -> sRGB 75, 81, 88).
    """
    S = 512
    DBG = (75, 81, 88)
    BLACK_INK = (18, 20, 24)
    NAVY_SCR = (10, 26, 36)
    TEAL = (16, 224, 198)
    LIME = (84, 242, 108)
    YELLOW = (245, 200, 18)
    RED = (232, 46, 38)
    SILVER = (176, 186, 196)
    WHITE = (242, 248, 252)

    cv = PixelCanvas(S, S, bg=DBG)

    cv.draw_rounded_rect(34, 34, S - 34, S - 34, 16, BLACK_INK)
    cv.draw_rounded_rect(46, 46, S - 46, S - 46, 10, (54, 60, 68))

    # Top-left radar screen
    cv.draw_rounded_rect(64, 66, 274, 286, 12, NAVY_SCR)
    rcx, rcy = 169, 176
    cv.draw_ring(rcx, rcy, 82, 5, TEAL)
    cv.draw_ring(rcx, rcy, 52, 3, (14, 138, 126))
    cv.draw_ring(rcx, rcy, 24, 3, (14, 138, 126))
    cv.fill_rect(rcx - 84, rcy - 2, rcx + 84, rcy + 2, (14, 138, 126))
    cv.fill_rect(rcx - 2, rcy - 84, rcx + 2, rcy + 84, (14, 138, 126))
    cv.draw_capsule(rcx, rcy, rcx + 56, rcy - 54, 4.0, LIME)
    cv.draw_circle(rcx + 36, rcy - 32, 11, LIME)
    cv.draw_circle(rcx + 36, rcy - 32, 5, WHITE)
    cv.draw_circle(rcx - 42, rcy + 28, 8, YELLOW)

    # Top-right telemetry bars
    cv.draw_rounded_rect(294, 66, 448, 286, 12, NAVY_SCR)
    gauge_cols = [LIME, TEAL, TEAL, YELLOW, RED]
    gauge_w = [118, 96, 126, 82, 58]
    for i, (gc, gw) in enumerate(zip(gauge_cols, gauge_w)):
        gy = 86 + i * 38
        cv.fill_rect(310, gy, 434, gy + 22, (24, 38, 48))
        cv.fill_rect(310, gy, 310 + gw, gy + 22, gc)

    # Lower console buttons
    cv.draw_rounded_rect(64, 306, 448, 396, 10, BLACK_INK)
    btn_colors = [TEAL, TEAL, YELLOW, YELLOW, RED, LIME, SILVER, SILVER]
    for i, bc in enumerate(btn_colors):
        bx = 78 + i * 45
        cv.draw_rounded_rect(bx, 320, bx + 34, 350, 5, bc)
    for i in range(6):
        bx = 78 + i * 60
        cv.draw_rounded_rect(bx, 360, bx + 48, 384, 4, SILVER if i < 4 else TEAL)

    # Iconic Rock Raiders yellow/black diagonal hazard stripe along bottom edge
    cv.fill_rect(48, 412, S - 48, 464, BLACK_INK)
    for k in range(-1, 10):
        sx = 56 + k * 48
        poly = [(sx, 462), (sx + 24, 462), (sx + 40, 414), (sx + 16, 414)]
        clipped = [(max(50, min(S - 50, px)), py) for (px, py) in poly]
        cv.fill_poly(clipped, YELLOW)

    write_png(filepath, S, S, cv.buf)


# ---------------------------------------------------------------------------
# 2. Physically Calibrated PBR Materials (Blender 5.2 Cycles)
# ---------------------------------------------------------------------------

def make_anodized_aluminum_black(name="Aluminum_6061_MatteBlack"):
    """Bead-blasted matte-black anodized 6061-T6 aluminum (#16181C) with fine micro-grain."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 3400.0
    n_fine.inputs["Detail"].default_value = 10.0
    n_fine.inputs["Roughness"].default_value = 0.65

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 65.0
    n_macro.inputs["Detail"].default_value = 3.0

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.25
    rmap.inputs["From Max"].default_value = 0.75
    rmap.inputs["To Min"].default_value = 0.35
    rmap.inputs["To Max"].default_value = 0.44

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.028
    bump.inputs["Distance"].default_value = 0.00025

    bsdf.inputs["Base Color"].default_value = (0.0090, 0.0102, 0.0130, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.80
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.06
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    nt.links.new(tex_coord.outputs["Object"], n_fine.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], n_macro.inputs["Vector"])
    nt.links.new(n_macro.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_satin_brass(name="Brass_Satin_C360"):
    """Champagne satin-brushed C36000 weighted brass plinth."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 14.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1100.0
    noise.inputs["Detail"].default_value = 6.0

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.30
    rmap.inputs["From Max"].default_value = 0.70
    rmap.inputs["To Min"].default_value = 0.20
    rmap.inputs["To Max"].default_value = 0.28

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.015
    bump.inputs["Distance"].default_value = 0.0002

    bsdf.inputs["Base Color"].default_value = (0.80, 0.57, 0.23, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.08
        bsdf.inputs["Coat Roughness"].default_value = 0.16

    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_rgb_gradient_mat(name, emission_strength=6.5, smoky_pc=False):
    """Rock Raiders neon-teal (#00F0DC) -> warm-amber (#FF9824) diffuser rim / LED glow."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")

    mrange = nt.nodes.new("ShaderNodeMapRange")
    mrange.inputs["From Min"].default_value = -0.040
    mrange.inputs["From Max"].default_value = 0.032
    mrange.inputs["To Min"].default_value = 0.0
    mrange.inputs["To Max"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    elts[0].position = 0.18
    elts[0].color = (0.00, 0.94, 0.84, 1.0)
    elts[1].position = 0.82
    elts[1].color = (1.00, 0.44, 0.04, 1.0)
    mid = ramp.color_ramp.elements.new(0.52)
    mid.color = (0.28, 0.82, 0.56, 1.0)

    if smoky_pc:
        bsdf.inputs["Base Color"].default_value = (0.04, 0.05, 0.06, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.25
        bsdf.inputs["IOR"].default_value = 1.585
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.54
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.36
            bsdf.inputs["Coat Roughness"].default_value = 0.13
    else:
        bsdf.inputs["Base Color"].default_value = (0.03, 0.03, 0.03, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.35

    bsdf.inputs["Emission Strength"].default_value = emission_strength

    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], mrange.inputs["Value"])
    nt.links.new(mrange.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_amoled_material(tex_path):
    """Pure-#000000 BOE OLED ink with crisp optical glass clearcoat."""
    mat = bpy.data.materials.new("AMOLED_Active_S4")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(tex_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.interpolation = "Cubic"

    bsdf.inputs["Base Color"].default_value = (0.0005, 0.0005, 0.0008, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["IOR"].default_value = 1.52
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.40
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.68
        bsdf.inputs["Coat Roughness"].default_value = 0.015

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.6
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_lego_abs_material(name, base_linear, roughness=0.14, coat=0.35):
    """Authentic glossy injection-molded LEGO ABS plastic with subtle mold sheen."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 320.0
    noise.inputs["Detail"].default_value = 3.0

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.25
    rmap.inputs["From Max"].default_value = 0.75
    rmap.inputs["To Min"].default_value = max(0.06, roughness - 0.025)
    rmap.inputs["To Max"].default_value = roughness + 0.025

    bsdf.inputs["Base Color"].default_value = (*base_linear, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.54
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.56
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.07

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_lego_printed_slope_material(tex_path):
    """Pad-printed Rock Raiders console on authentic matte-grained molded LEGO 3039 slope ABS."""
    mat = bpy.data.materials.new("LEGO_ABS_3039_MattePrint")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(tex_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.interpolation = "Linear"

    # Authentic subtle LEGO molded slope pebble grain!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    grain = nt.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 2600.0
    grain.inputs["Detail"].default_value = 6.0
    grain.inputs["Roughness"].default_value = 0.65

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.055
    bump.inputs["Distance"].default_value = 0.00018

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["IOR"].default_value = 1.54
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.48
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.22
        bsdf.inputs["Coat Roughness"].default_value = 0.14

    nt.links.new(tc.outputs["Object"], grain.inputs["Vector"])
    nt.links.new(grain.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_felt_desk_mat():
    """Realistic woven dark charcoal wool-felt desk mat."""
    mat = bpy.data.materials.new("DeskMat_CharcoalFelt")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")

    n_fiber = nt.nodes.new("ShaderNodeTexNoise")
    n_fiber.inputs["Scale"].default_value = 1900.0
    n_fiber.inputs["Detail"].default_value = 12.0
    n_fiber.inputs["Roughness"].default_value = 0.78

    n_heather = nt.nodes.new("ShaderNodeTexNoise")
    n_heather.inputs["Scale"].default_value = 260.0
    n_heather.inputs["Detail"].default_value = 6.0

    wave_a = nt.nodes.new("ShaderNodeTexWave")
    wave_a.wave_type = "BANDS"
    wave_a.bands_direction = "DIAGONAL"
    wave_a.inputs["Scale"].default_value = 420.0
    wave_a.inputs["Distortion"].default_value = 2.4
    wave_a.inputs["Detail"].default_value = 4.0

    mix_b = nt.nodes.new("ShaderNodeMix")
    mix_b.data_type = "FLOAT"
    mix_b.inputs["Factor"].default_value = 0.35

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    elts[0].position = 0.22
    elts[0].color = (0.0058, 0.0065, 0.0080, 1.0)
    elts[1].position = 0.82
    elts[1].color = (0.0165, 0.0182, 0.0220, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.00065

    bsdf.inputs["Roughness"].default_value = 0.94
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.12
        bsdf.inputs["Sheen Roughness"].default_value = 0.65
    if "Sheen Tint" in bsdf.inputs:
        bsdf.inputs["Sheen Tint"].default_value = (0.06, 0.065, 0.075, 1.0)

    nt.links.new(tex_coord.outputs["Object"], n_fiber.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], n_heather.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], wave_a.inputs["Vector"])
    nt.links.new(n_heather.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(n_fiber.outputs["Fac"], mix_b.inputs["A"])
    nt.links.new(wave_a.outputs["Fac"], mix_b.inputs["B"])
    nt.links.new(mix_b.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_walnut_wood():
    """Oiled dark American walnut desktop visible past the felt mat edge in bokeh."""
    mat = bpy.data.materials.new("Desk_DarkWalnut")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.6, 11.0, 2.0)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 7.5
    wave.inputs["Distortion"].default_value = 5.5
    wave.inputs["Detail"].default_value = 6.0
    wave.inputs["Detail Roughness"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    elts[0].position = 0.15
    elts[0].color = (0.015, 0.006, 0.003, 1.0)
    elts[1].position = 0.85
    elts[1].color = (0.056, 0.026, 0.011, 1.0)

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.0
    rmap.inputs["From Max"].default_value = 1.0
    rmap.inputs["To Min"].default_value = 0.30
    rmap.inputs["To Max"].default_value = 0.44

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.0004

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.18
        bsdf.inputs["Coat Roughness"].default_value = 0.25

    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(wave.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_braided_cable_mat():
    """Matte-black diagonal braided nylon USB-C cable sleeve."""
    mat = bpy.data.materials.new("Cable_BraidedBlack")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")

    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type = "BANDS"
    w1.bands_direction = "DIAGONAL"
    w1.inputs["Scale"].default_value = 260.0
    w1.inputs["Detail"].default_value = 2.0

    map2 = nt.nodes.new("ShaderNodeMapping")
    map2.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(90.0))

    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.wave_type = "BANDS"
    w2.bands_direction = "DIAGONAL"
    w2.inputs["Scale"].default_value = 260.0
    w2.inputs["Detail"].default_value = 2.0

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.5

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = (0.008, 0.009, 0.011, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.028, 0.030, 0.035, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.00045

    bsdf.inputs["Roughness"].default_value = 0.62
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.38
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.35

    nt.links.new(tex_coord.outputs["Object"], w1.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], map2.inputs["Vector"])
    nt.links.new(map2.outputs["Vector"], w2.inputs["Vector"])
    nt.links.new(w1.outputs["Fac"], mix.inputs["A"])
    nt.links.new(w2.outputs["Fac"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(mix.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_simple_principled(
    name,
    base_color,
    metallic=0.0,
    roughness=0.5,
    specular=0.45,
    coat=0.0,
    coat_rough=0.1,
    bump_scale=0.0,
    bump_str=0.0,
):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough

    if bump_str > 0.0 and bump_scale > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.0003
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_materials(amoled_tex_path, lego_tex_path):
    return {
        "al_black": make_anodized_aluminum_black(),
        "al_recess": make_simple_principled(
            "Aluminum_Recess", (0.006, 0.007, 0.009), metallic=0.68, roughness=0.48,
            bump_scale=2200.0, bump_str=0.022,
        ),
        "brass": make_satin_brass(),
        "diffuser": make_rgb_gradient_mat("Polycarb_DiffuserRim", emission_strength=6.5, smoky_pc=True),
        "led_core": make_rgb_gradient_mat("RGB_LED_Core", emission_strength=24.0, smoky_pc=False),
        "key_rgb": make_rgb_gradient_mat("RGB_PerKey", emission_strength=10.5, smoky_pc=False),
        "silicone": make_simple_principled(
            "Silicone_Foot", (0.007, 0.008, 0.009), metallic=0.0, roughness=0.90, specular=0.18,
        ),
        "pbt": make_simple_principled(
            "PBT_Keycap_StealthBlack", (0.0058, 0.0063, 0.0076), metallic=0.0, roughness=0.58,
            specular=0.30, bump_scale=2400.0, bump_str=0.036,
        ),
        "glass": make_simple_principled(
            "AMOLED_CoverGlass", (0.0012, 0.0014, 0.0020), metallic=0.0, roughness=0.022,
            specular=0.52, coat=0.88, coat_rough=0.012,
        ),
        "amoled": make_amoled_material(amoled_tex_path),
        "lego_dbg": make_lego_abs_material(
            "LEGO_ABS_DarkBluishGrey", (0.068, 0.080, 0.095), roughness=0.20, coat=0.18,
        ),
        "lego_grille_black": make_lego_abs_material(
            "LEGO_ABS_2412b_DarkGraphite", (0.014, 0.016, 0.020), roughness=0.17, coat=0.22,
        ),
        "lego_print": make_lego_printed_slope_material(lego_tex_path),
        "steel": make_simple_principled(
            "Steel_USBC", (0.64, 0.67, 0.72), metallic=1.0, roughness=0.22,
        ),
        "insulator": make_simple_principled(
            "PEEK_Insulator", (0.008, 0.009, 0.011), metallic=0.0, roughness=0.62,
        ),
        "cable_braid": make_braided_cable_mat(),
        "cable_boot": make_simple_principled(
            "Cable_RubberBoot", (0.012, 0.013, 0.015), metallic=0.0, roughness=0.72, specular=0.25,
        ),
        "cable_hood": make_simple_principled(
            "Cable_AnodizedHood", (0.014, 0.016, 0.020), metallic=0.85, roughness=0.32,
            bump_scale=2800.0, bump_str=0.016,
        ),
        "felt_mat": make_felt_desk_mat(),
        "walnut": make_walnut_wood(),
        "backdrop": make_simple_principled(
            "Desk_Backdrop", (0.018, 0.019, 0.022), metallic=0.0, roughness=0.85, specular=0.12,
        ),
    }


# ---------------------------------------------------------------------------
# 3. CAD Geometry Helpers (BMesh in Millimeters, Blender 5.2 Safe)
# ---------------------------------------------------------------------------

def link_obj(obj, parent=None, coll=None):
    target_coll = coll if coll is not None else bpy.context.collection
    target_coll.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def finalize_cad_shading(obj, split_angle_deg=26.0):
    mesh = obj.data
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.update()
    for m in list(obj.modifiers):
        if m.type == "EDGE_SPLIT":
            obj.modifiers.remove(m)
    mod = obj.modifiers.new(name="CAD_EdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(split_angle_deg)
    mod.use_edge_sharp = True


def apply_boolean(target_obj, cutter_obj, operation="DIFFERENCE"):
    for m in list(target_obj.modifiers):
        if m.type == "EDGE_SPLIT":
            target_obj.modifiers.remove(m)
    mod = target_obj.modifiers.new(name=f"Bool_{cutter_obj.name}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)


def add_rounded_rect_loop(width, depth, radius, segments=10):
    hw = width * 0.5
    hd = depth * 0.5
    r = min(radius, hw * 0.95, hd * 0.95)
    corners = [
        (hw - r, hd - r, 0.0, math.pi * 0.5),
        (-hw + r, hd - r, math.pi * 0.5, math.pi),
        (-hw + r, -hd + r, math.pi, math.pi * 1.5),
        (hw - r, -hd + r, math.pi * 1.5, math.pi * 2.0),
    ]
    pts = []
    for cx, cy, a0, a1 in corners:
        for i in range(segments + 1):
            a = a0 + (a1 - a0) * (i / segments)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def make_chamfered_slab(
    name,
    width,
    depth,
    z0,
    z1,
    radius=1.0,
    chamfer_bot=0.0,
    chamfer_top=0.0,
    center_y=0.0,
    center_x=0.0,
    segments=10,
    mat=None,
    parent=None,
    coll=None,
):
    bm = bmesh.new()
    rings = []

    def add_ring(w, d, r, z):
        pts = add_rounded_rect_loop(w, d, max(0.15, r), segments=segments)
        return [bm.verts.new(((center_x + x) * MM, (center_y + y) * MM, z * MM)) for (x, y) in pts]

    if chamfer_bot > 0.0:
        rings.append(add_ring(width - 2.0 * chamfer_bot, depth - 2.0 * chamfer_bot, radius - chamfer_bot, z0))
        rings.append(add_ring(width, depth, radius, z0 + chamfer_bot))
    else:
        rings.append(add_ring(width, depth, radius, z0))

    if chamfer_top > 0.0:
        rings.append(add_ring(width, depth, radius, z1 - chamfer_top))
        rings.append(add_ring(width - 2.0 * chamfer_top, depth - 2.0 * chamfer_top, radius - chamfer_top, z1))
    else:
        rings.append(add_ring(width, depth, radius, z1))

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
    if mat is not None:
        obj.data.materials.append(mat)
    finalize_cad_shading(obj, 26.0)
    return link_obj(obj, parent, coll=coll)


def make_box(
    name,
    size_xyz,
    loc_xyz,
    rot_euler=(0.0, 0.0, 0.0),
    bevel=0.0,
    bevel_segs=2,
    mat=None,
    parent=None,
    coll=None,
):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz[0] * MM, size_xyz[1] * MM, size_xyz[2] * MM
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel * MM,
            segments=bevel_segs,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
    obj.rotation_euler = rot_euler
    if mat is not None:
        obj.data.materials.append(mat)
    finalize_cad_shading(obj, 26.0)
    return link_obj(obj, parent, coll=coll)


def make_cylinder(
    name,
    diameter,
    length,
    axis="Z",
    loc_xyz=(0, 0, 0),
    segs=36,
    bevel=0.0,
    mat=None,
    parent=None,
    coll=None,
):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=diameter * 0.5 * MM,
        radius2=diameter * 0.5 * MM,
        depth=length * MM,
    )
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel * MM, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
    if axis == "Y":
        obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    elif axis == "X":
        obj.rotation_euler = (0.0, math.pi * 0.5, 0.0)
    if mat is not None:
        obj.data.materials.append(mat)
    finalize_cad_shading(obj, 34.0)
    return link_obj(obj, parent, coll=coll)


def make_stadium_prism(
    name,
    width,
    height,
    depth,
    axis="Y",
    loc_xyz=(0, 0, 0),
    segs=12,
    bevel=0.0,
    mat=None,
    parent=None,
    coll=None,
):
    r = min(height * 0.5, width * 0.5)
    straight = max(0.0, width - 2.0 * r)
    pts2d = []
    for i in range(segs + 1):
        a = -math.pi * 0.5 + math.pi * (i / segs)
        pts2d.append((straight * 0.5 + r * math.cos(a), r * math.sin(a)))
    for i in range(segs + 1):
        a = math.pi * 0.5 + math.pi * (i / segs)
        pts2d.append((-straight * 0.5 + r * math.cos(a), r * math.sin(a)))

    bm = bmesh.new()
    hd = depth * 0.5 * MM
    v_bot = [bm.verts.new((px * MM, py * MM, -hd)) for (px, py) in pts2d]
    v_top = [bm.verts.new((px * MM, py * MM, +hd)) for (px, py) in pts2d]
    n = len(pts2d)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((v_bot[i], v_bot[ni], v_top[ni], v_top[i]))
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel * MM, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
    if axis == "Y":
        obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    elif axis == "X":
        obj.rotation_euler = (math.pi * 0.5, 0.0, math.pi * 0.5)
    if mat is not None:
        obj.data.materials.append(mat)
    finalize_cad_shading(obj, 34.0)
    return link_obj(obj, parent, coll=coll)


def make_extruded_yz_profile(name, yz_pts, x_min, x_max, mat=None, parent=None, coll=None):
    bm = bmesh.new()
    v_left = [bm.verts.new((x_min * MM, y * MM, z * MM)) for (y, z) in yz_pts]
    v_right = [bm.verts.new((x_max * MM, y * MM, z * MM)) for (y, z) in yz_pts]
    n = len(yz_pts)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((v_left[i], v_left[ni], v_right[ni], v_right[i]))
    bm.faces.new(list(reversed(v_left)))
    bm.faces.new(v_right)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    finalize_cad_shading(obj, 26.0)
    return link_obj(obj, parent, coll=coll)


def add_usbc_port_assembly(name, x_mm, y_face_mm, z_mm, facing_sign, body_to_cut, mats, parent, coll=None):
    cut = make_stadium_prism(
        f"{name}_Cut", width=9.5, height=3.7, depth=4.0, axis="Y",
        loc_xyz=(x_mm, y_face_mm - facing_sign * 1.0, z_mm),
        coll=coll,
    )
    apply_boolean(body_to_cut, cut, "DIFFERENCE")

    shell = make_stadium_prism(
        f"{name}_Shield", width=8.94, height=3.16, depth=2.6, axis="Y",
        loc_xyz=(x_mm, y_face_mm - facing_sign * 1.75, z_mm),
        mat=mats["steel"], parent=parent, coll=coll,
    )
    inner_cut = make_stadium_prism(
        f"{name}_InnerCut", width=8.2, height=2.45, depth=3.2, axis="Y",
        loc_xyz=(x_mm, y_face_mm - facing_sign * 1.4, z_mm),
        coll=coll,
    )
    apply_boolean(shell, inner_cut, "DIFFERENCE")
    finalize_cad_shading(shell, 32.0)

    make_stadium_prism(
        f"{name}_DarkBack", width=8.3, height=2.5, depth=0.6, axis="Y",
        loc_xyz=(x_mm, y_face_mm - facing_sign * 3.1, z_mm),
        mat=mats["insulator"], parent=parent, coll=coll,
    )
    make_box(
        f"{name}_Tongue", size_xyz=(6.6, 2.2, 0.7),
        loc_xyz=(x_mm, y_face_mm - facing_sign * 2.0, z_mm),
        bevel=0.1, mat=mats["insulator"], parent=parent, coll=coll,
    )


# ---------------------------------------------------------------------------
# 4. Build OwO Terminal S4 — Exact 5.00x LEGO Part 3039 (80 x 80 x 48 mm)
# ---------------------------------------------------------------------------

def build_owo_terminal_s4(mats, prod_coll):
    root = bpy.data.objects.new("OwO_Terminal_S4_Root", None)
    link_obj(root, coll=prod_coll)

    W = TERM_W       # 80.0 mm
    D = TERM_D       # 80.0 mm
    CY = D * 0.5     # +40.0 mm (front toe at Y = 0.0, rear I/O at Y = +80.0)

    # 1. Recessed 1.0 mm black silicone desk foot (72 x 72 mm, Z = 0.0..1.0 mm)
    make_chamfered_slab(
        "Term_SiliconeFoot", width=72.0, depth=72.0,
        z0=0.0, z1=1.06, radius=1.0, chamfer_bot=0.20,
        center_y=CY, mat=mats["silicone"], parent=root, coll=prod_coll,
    )

    # 2. 3.5 mm exposed C36000 satin-brass Weighted Base (80 x 80 mm, Z = 1.0..4.5 mm)
    make_chamfered_slab(
        "Term_BrassBase", width=W, depth=D,
        z0=TERM_FOOT_Z, z1=TERM_BRASS_TOP, radius=LEGO_CORNER_R,
        chamfer_bot=0.65, chamfer_top=0.40,
        center_y=CY, mat=mats["brass"], parent=root, coll=prod_coll,
    )

    # 3. 2.0 mm smoky translucent PC Diffuser Rim (78.8 x 78.8 mm, 0.60 mm inset, Z = 4.5..6.5 mm)
    make_chamfered_slab(
        "Term_DiffuserRim", width=W - 1.2, depth=D - 1.2,
        z0=TERM_BRASS_TOP - 0.05, z1=TERM_DIFF_TOP + 0.05,
        radius=max(0.4, LEGO_CORNER_R - 0.35),
        chamfer_bot=0.14, chamfer_top=0.14,
        center_y=CY, mat=mats["diffuser"], parent=root, coll=prod_coll,
    )
    make_chamfered_slab(
        "Term_RGB_Core", width=W - 3.6, depth=D - 3.6,
        z0=TERM_BRASS_TOP + 0.30, z1=TERM_DIFF_TOP - 0.30, radius=0.5,
        center_y=CY, mat=mats["led_core"], parent=root, coll=prod_coll,
    )

    # 4. Bead-Blasted Matte-Black 6061-T6 Aluminum Upper Shell (Z = 6.5..48.0 mm)
    #    EXACT 5.00x Part 3039 silhouette:
    #    - 8.0 mm vertical front toe lip (Y = 0.0, Z = 0.0..8.0 mm -> 1.5 mm alu lip above Diffuser Rim)
    #    - Pure unbroken 45.0 deg flat slope (Y = 0.0..40.0 mm, Z = 8.0..48.0 mm, 56.57 mm face)
    #    - Exact 40.0 mm flat horizontal smooth top plateau (Y = 40.0..80.0 mm, Z = 48.0 mm)
    #    - ZERO studs, ZERO speaker holes, ZERO flank ribs!
    shell = make_chamfered_slab(
        "Term_AluminumShell", width=W, depth=D,
        z0=TERM_DIFF_TOP, z1=TERM_H, radius=LEGO_CORNER_R,
        chamfer_bot=0.25, chamfer_top=LEGO_CHAMFER,
        center_y=CY, mat=mats["al_black"], parent=root, coll=prod_coll,
    )

    yz_profile = [
        (-2.0, TERM_DIFF_TOP - 0.5),
        (D + 2.0, TERM_DIFF_TOP - 0.5),
        (D + 2.0, TERM_H + 1.0),
        (TERM_SLOPE_RUN + 0.36, TERM_H),                  # Top crown crest chamfer
        (TERM_SLOPE_RUN - 0.40, TERM_H - 0.40),           # 45 deg top ramp edge
        (0.28, TERM_TOE_Z + 0.28),                        # 45 deg front toe crease chamfer
        (0.0, TERM_TOE_Z - 0.25),                         # Exact 8.0 mm vertical front toe lip
        (-2.0, TERM_TOE_Z - 0.25),
    ]
    profile_solid = make_extruded_yz_profile(
        "Term_ProfileClip", yz_profile, x_min=-(W * 0.5 + 2.0), x_max=+(W * 0.5 + 2.0),
        coll=prod_coll,
    )
    apply_boolean(shell, profile_solid, "INTERSECT")

    # Crisp 0.45 mm 45-degree hairline LEGO CNC side chamfers along ±X edges of the 45.0 deg slope!
    cham = LEGO_CHAMFER
    n_slope = Vector((0.0, -math.sin(TERM_SLOPE_RAD), math.cos(TERM_SLOPE_RAD)))
    slope_mid_y = TERM_SLOPE_RUN * 0.5                    # 20.0 mm
    slope_mid_z = TERM_TOE_Z + TERM_SLOPE_RISE * 0.5      # 28.0 mm
    bar_w = 4.0
    shift_out = (bar_w * 0.5 * math.sqrt(2.0)) - (cham / math.sqrt(2.0))
    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        edge_mid = Vector((side_sign * (W * 0.5), slope_mid_y, slope_mid_z))
        diag_dir = (Vector((side_sign, 0.0, 0.0)) + n_slope).normalized()
        bar_pos = edge_mid + diag_dir * shift_out
        rot_slope = Euler((TERM_SLOPE_RAD, 0.0, 0.0), "XYZ").to_matrix()
        rot_45 = Euler((0.0, side_sign * math.radians(45.0), 0.0), "XYZ").to_matrix()
        rot_final = (rot_slope @ rot_45).to_euler("XYZ")
        cham_cut = make_box(
            f"SlopeSideCham_{tag}",
            size_xyz=(bar_w, TERM_SLOPE_LEN + 3.0, bar_w),
            loc_xyz=(bar_pos.x, bar_pos.y, bar_pos.z),
            rot_euler=rot_final,
            coll=prod_coll,
        )
        apply_boolean(shell, cham_cut, "DIFFERENCE")

    # 5. Sleek Unbroken Rear Wall (Y = +80.0 mm): ONLY 2x Recessed Stainless USB-C Ports (NO SPEAKER!)
    add_usbc_port_assembly(
        "Term_USBC_Host", x_mm=-14.0, y_face_mm=D, z_mm=TERM_USBC_Z,
        facing_sign=+1.0, body_to_cut=shell, mats=mats, parent=root, coll=prod_coll,
    )
    add_usbc_port_assembly(
        "Term_USBC_Hub1", x_mm=+14.0, y_face_mm=D, z_mm=TERM_USBC_Z,
        facing_sign=+1.0, body_to_cut=shell, mats=mats, parent=root, coll=prod_coll,
    )

    # 6. Flush 2.41" BOE B024JMV-N50-6DP0 4:3 AMOLED on exact 45.0 deg Slope
    #    3.50 mm top brow along slope -> Y_glass=[10.15, 37.53], Z_glass=[18.15, 45.53] mm
    #    Active OLED -> Y_active=[10.85, 36.82], Z_active=[18.85, 44.82] mm (> 16.0 mm Pad deck!)
    disp_rot = Euler((TERM_SLOPE_RAD, 0.0, 0.0), "XYZ")
    disp_center = Vector((0.0, DISP_CENTER_Y, DISP_CENTER_Z))

    pocket_center = disp_center - n_slope * 0.10
    glass_pocket_cut = make_box(
        "AMOLED_PocketCut",
        size_xyz=(52.16, 39.32, 1.50),
        loc_xyz=(pocket_center.x, pocket_center.y, pocket_center.z),
        rot_euler=disp_rot,
        bevel=0.14, bevel_segs=1,
        coll=prod_coll,
    )
    apply_boolean(shell, glass_pocket_cut, "DIFFERENCE")

    finalize_cad_shading(shell, 24.0)

    gasket_pos = disp_center - n_slope * 0.56
    make_box(
        "AMOLED_GasketBed",
        size_xyz=(52.0, 39.16, 0.24),
        loc_xyz=(gasket_pos.x, gasket_pos.y, gasket_pos.z),
        rot_euler=disp_rot,
        mat=mats["insulator"], parent=root, coll=prod_coll,
    )

    glass_pos = disp_center - n_slope * 0.25
    glass_obj = make_box(
        "AMOLED_CoverGlass",
        size_xyz=(GLASS_W, GLASS_H, 0.50),
        loc_xyz=(glass_pos.x, glass_pos.y, glass_pos.z),
        rot_euler=disp_rot,
        bevel=0.07, bevel_segs=2,
        mat=mats["glass"], parent=root, coll=prod_coll,
    )

    # Pure-#000000 active glowing OLED plane (48.96 x 36.72 mm, 0.035 mm proud of cover glass)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw_a = ACTIVE_W * 0.5 * MM
    hh_a = ACTIVE_H * 0.5 * MM
    v0 = bm.verts.new((-hw_a, -hh_a, 0.0))
    v1 = bm.verts.new((+hw_a, -hh_a, 0.0))
    v2 = bm.verts.new((+hw_a, +hh_a, 0.0))
    v3 = bm.verts.new((-hw_a, +hh_a, 0.0))
    face = bm.faces.new((v0, v1, v2, v3))
    for loop, uv in zip(face.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    screen_mesh = bpy.data.meshes.new("AMOLED_ActiveScreen")
    bm.to_mesh(screen_mesh)
    bm.free()

    screen_obj = bpy.data.objects.new("AMOLED_ActiveScreen", screen_mesh)
    screen_pos = disp_center + n_slope * 0.035
    screen_obj.location = (screen_pos.x * MM, screen_pos.y * MM, screen_pos.z * MM)
    screen_obj.rotation_euler = disp_rot
    screen_obj.data.materials.append(mats["amoled"])
    link_obj(screen_obj, parent=root, coll=prod_coll)

    return root, shell, screen_obj, glass_obj


# ---------------------------------------------------------------------------
# 5. Build OwO Pad S4 — Exact 5.00x LEGO Part 2412b (80 x 40 x 16 mm!)
# ---------------------------------------------------------------------------

def make_low_profile_dsa_keycap(name, loc_xyz, mat, parent, coll=None):
    """
    Sleek matte-black sculpted low-profile / DSA PBT keycap:
    18.14 x 18.14 mm base -> 14.80 x 14.80 mm top, 6.60 mm tall (seated 0.40 mm in well
    -> sticks just 6.20 mm proud of the 16.0 mm deck to Z = 22.20 mm rim / 21.75 mm dish!).
    """
    bm = bmesh.new()
    base_w = 18.14
    top_w = 14.80
    h = KEY_CAP_H  # 6.60 mm
    levels = [
        (0.0, base_w, 1.35),
        (1.0, 17.86, 1.45),
        (3.4, 16.70, 1.75),
        (5.5, 15.55, 2.05),
        (h, top_w, 2.25),
    ]
    rings = []
    for lz, lw, lr in levels:
        pts = add_rounded_rect_loop(lw, lw, lr, segments=6)
        rings.append([bm.verts.new((x * MM, y * MM, lz * MM)) for (x, y) in pts])

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))

    # Tactile spherical concave DSA dish: rim Z = 22.20 mm, dish center Z = 21.75 mm (-0.45 mm)
    dish_steps = [
        (0.86, -0.10),
        (0.64, -0.25),
        (0.40, -0.37),
        (0.18, -0.43),
    ]
    prev_ring = rings[-1]
    for scale_f, z_dip in dish_steps:
        pts = add_rounded_rect_loop(top_w * scale_f, top_w * scale_f, 2.25 * scale_f, segments=6)
        cur_ring = [bm.verts.new((x * MM, y * MM, (h + z_dip) * MM)) for (x, y) in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], cur_ring[ni], cur_ring[i]))
        prev_ring = cur_ring

    center_v = bm.verts.new((0.0, 0.0, (h - 0.45) * MM))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], center_v))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
    obj.data.materials.append(mat)
    finalize_cad_shading(obj, 52.0)
    return link_obj(obj, parent, coll=coll)


def build_owo_pad_s4(mats, prod_coll):
    rig = bpy.data.objects.new("OwO_Pad_S4_Rig", None)
    link_obj(rig, coll=prod_coll)

    W, D, CY = PAD_W, PAD_D, PAD_CY  # 80.0, 40.0, -20.0 mm

    # 1. Recessed 1.0 mm silicone desk foot (72 x 32 mm, Z = 0.0..1.0 mm)
    make_chamfered_slab(
        "Pad_SiliconeFoot", width=72.0, depth=32.0,
        z0=0.0, z1=1.06, radius=1.0, chamfer_bot=0.20,
        center_y=CY, mat=mats["silicone"], parent=rig, coll=prod_coll,
    )

    # 2. 2.5 mm satin-brass Weighted Base plinth (80 x 40 mm, Z = 1.0..3.5 mm)
    make_chamfered_slab(
        "Pad_BrassBase", width=W, depth=D,
        z0=PAD_FOOT_Z, z1=PAD_BRASS_TOP, radius=LEGO_CORNER_R,
        chamfer_bot=0.60, chamfer_top=0.35,
        center_y=CY, mat=mats["brass"], parent=rig, coll=prod_coll,
    )

    # 3. 1.8 mm smoky PC Diffuser Rim (78.8 x 38.8 mm, 0.60 mm inset, Z = 3.5..5.3 mm)
    make_chamfered_slab(
        "Pad_DiffuserRim", width=W - 1.2, depth=D - 1.2,
        z0=PAD_BRASS_TOP - 0.05, z1=PAD_DIFF_TOP + 0.05,
        radius=max(0.4, LEGO_CORNER_R - 0.35),
        chamfer_bot=0.14, chamfer_top=0.14,
        center_y=CY, mat=mats["diffuser"], parent=rig, coll=prod_coll,
    )
    make_chamfered_slab(
        "Pad_RGB_Core", width=W - 3.6, depth=D - 3.6,
        z0=PAD_BRASS_TOP + 0.25, z1=PAD_DIFF_TOP - 0.25, radius=0.5,
        center_y=CY, mat=mats["led_core"], parent=rig, coll=prod_coll,
    )

    # 4. 10.7 mm bead-blasted matte-black 6061 aluminum tile shell (Z = 5.3..16.0 mm!)
    pad_shell = make_chamfered_slab(
        "Pad_AluminumShell", width=W, depth=D,
        z0=PAD_DIFF_TOP, z1=PAD_H, radius=LEGO_CORNER_R,
        chamfer_bot=0.25, chamfer_top=LEGO_CHAMFER,
        center_y=CY, mat=mats["al_black"], parent=rig, coll=prod_coll,
    )

    # Unified CNC key well centered at Y_keys = -20.0 mm (echoes centered 3-bar symmetry!)
    well_cut = make_box(
        "Pad_KeyWellCut", size_xyz=(58.50, 19.00, 2.8),
        loc_xyz=(0.0, KEY_Y, 16.0), bevel=0.30, bevel_segs=2,
        coll=prod_coll,
    )
    apply_boolean(pad_shell, well_cut, "DIFFERENCE")

    make_box(
        "Pad_SwitchPlate", size_xyz=(58.0, 18.6, 0.7),
        loc_xyz=(0.0, KEY_Y, 14.4), mat=mats["al_recess"], parent=rig, coll=prod_coll,
    )

    key_base_z = KEY_TOP_Z - KEY_CAP_H  # 15.60 mm -> rim Z = 22.20 mm (+6.2 mm proud of 16 mm deck!)
    keycaps = []
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        make_box(
            f"Pad_KeyRGB_{i}", size_xyz=(15.4, 15.4, 0.75),
            loc_xyz=(kx, KEY_Y, 15.10), bevel=0.18,
            mat=mats["key_rgb"], parent=rig, coll=prod_coll,
        )
        kc = make_low_profile_dsa_keycap(
            f"Pad_Keycap_{i}", loc_xyz=(kx, KEY_Y, key_base_z),
            mat=mats["pbt"], parent=rig, coll=prod_coll,
        )
        keycaps.append(kc)

    finalize_cad_shading(pad_shell, 25.0)
    return rig, pad_shell, keycaps


# ---------------------------------------------------------------------------
# 6. Build TRUE 1:1 Real-Size LEGO Twin Matching User Screenshot!
#    Part 3039 (2x2 45 deg Slope, 15.8 x 15.8 x 9.6 mm)
#    + Part 2412b (1x2 3-Bar Grille Tile, 15.8 x 7.8 x 3.2 mm)
# ---------------------------------------------------------------------------

def make_lego_stud(name, cx_mm, cy_mm, z_base_mm, mat, parent):
    """Exact real 1:1 LEGO stud: Ø4.8 x 1.8 mm with crisp 0.14 mm molded bevel + subtle top ring."""
    stud = make_cylinder(
        name, diameter=LEGO_STUD_D, length=LEGO_STUD_H, axis="Z",
        loc_xyz=(cx_mm, cy_mm, z_base_mm + LEGO_STUD_H * 0.5),
        segs=40, bevel=0.14, mat=mat, parent=parent,
    )
    make_cylinder(
        f"{name}_CapDetail", diameter=2.4, length=0.12, axis="Z",
        loc_xyz=(cx_mm, cy_mm, z_base_mm + LEGO_STUD_H + 0.04),
        segs=28, bevel=0.04, mat=mat, parent=parent,
    )
    return stud


def build_real_1to1_lego_3039_and_2412b(mats):
    """
    Exact 1:1 real-world millimeter LEGO bricks matching $OWO_TMP_DIR/owo-terminal/user-lego-ref.png:
      - Part 3039 (2x2 45.0 deg Rock Raiders Slope): 15.8 x 15.8 x 9.6 mm (Y = 0.0..15.8 mm)
        * 1.6 mm front vertical toe, 45.0 deg slope rising 8.0 mm, 7.8 mm flat top plateau
        * 2x real Ø4.8 x 1.8 mm studs on 8.0 mm pitch (X = ±4.0, Y = 11.9 mm)
        * Dark Bluish Grey ABS + matte molded slope texture & miniature Rock Raiders console print!
      - Part 2412b (1x2 3-Bar Grille Tile): 15.8 x 7.8 x 3.2 mm (Y = -8.0..-0.2 mm, 0.2 mm real seam!)
        * 3 parallel longitudinal bars along X (1.6 mm each) separated by 2 full open slots (1.5 mm each)
        * Notched crenellated end walls (solid lower half Z = 0..1.7 mm, slotted top half Z = 1.7..3.2 mm)
        * Authentic bottom fingernail micro-groove + central cylindrical anti-stud tube visible in slots!
    Combined 1:1 footprint = 15.8 W x 23.8 D x 9.6 H mm (exact 1/5th of OwO S4's 80 x 120 x 48 mm!).
    """
    lego_root = bpy.data.objects.new("LEGO_1to1_3039_2412b_Root", None)
    link_obj(lego_root)

    # --- A. LEGO Part 3039: 2x2 45 deg Slope (Y = 0.0..15.8 mm, Z = 0.0..9.6 mm) ---
    w = LEGO_W           # 15.8 mm
    d = LEGO_3039_D      # 15.8 mm
    h = LEGO_3039_H      # 9.6 mm
    lip = LEGO_SKIRT_H   # 1.6 mm
    run = h - lip        # 8.0 mm -> exact 45.0 deg!

    yz_3039 = [
        (0.0, 0.0),
        (d, 0.0),
        (d, h),
        (run, h),
        (0.0, lip),
    ]
    bm = bmesh.new()
    v_l = [bm.verts.new((-w * 0.5 * MM, y * MM, z * MM)) for (y, z) in yz_3039]
    v_r = [bm.verts.new((+w * 0.5 * MM, y * MM, z * MM)) for (y, z) in yz_3039]
    n = len(yz_3039)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((v_l[i], v_l[ni], v_r[ni], v_r[i]))
    bm.faces.new(list(reversed(v_l)))
    bm.faces.new(v_r)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.09 * MM, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh_3039 = bpy.data.meshes.new("LEGO_3039_Slope")
    bm.to_mesh(mesh_3039)
    bm.free()
    obj_3039 = bpy.data.objects.new("LEGO_3039_Slope", mesh_3039)
    obj_3039.data.materials.append(mats["lego_dbg"])
    finalize_cad_shading(obj_3039, 30.0)
    link_obj(obj_3039, parent=lego_root)

    # 2x Real Ø4.8 x 1.8 mm Studs on Part 3039 top plateau (X = ±4.0, Y = 11.9 mm)
    for sx in (-LEGO_STUD_PITCH * 0.5, +LEGO_STUD_PITCH * 0.5):
        make_lego_stud(
            f"LEGO_3039_Stud_{'L' if sx < 0 else 'R'}",
            cx_mm=sx, cy_mm=11.9, z_base_mm=h,
            mat=mats["lego_dbg"], parent=lego_root,
        )

    # Matte molded slope texture + miniature Rock Raiders console pad-print on 45.0 deg face
    print_w = 14.8
    print_h = 10.6
    slope_mid_y = 4.0
    slope_mid_z = 5.6
    n_s = Vector((0.0, -math.sin(math.radians(45.0)), math.cos(math.radians(45.0))))

    bm_p = bmesh.new()
    uv_layer = bm_p.loops.layers.uv.new("UVMap")
    hw_p = print_w * 0.5 * MM
    hh_p = print_h * 0.5 * MM
    pv0 = bm_p.verts.new((-hw_p, -hh_p, 0.0))
    pv1 = bm_p.verts.new((+hw_p, -hh_p, 0.0))
    pv2 = bm_p.verts.new((+hw_p, +hh_p, 0.0))
    pv3 = bm_p.verts.new((-hw_p, +hh_p, 0.0))
    pface = bm_p.faces.new((pv0, pv1, pv2, pv3))
    for loop, uv in zip(pface.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
    pmesh = bpy.data.meshes.new("LEGO_3039_RockRaidersPrint")
    bm_p.to_mesh(pmesh)
    bm_p.free()
    pobj = bpy.data.objects.new("LEGO_3039_RockRaidersPrint", pmesh)
    ppos = Vector((0.0, slope_mid_y, slope_mid_z)) + n_s * 0.025
    pobj.location = (ppos.x * MM, ppos.y * MM, ppos.z * MM)
    pobj.rotation_euler = Euler((math.radians(45.0), 0.0, 0.0), "XYZ")
    pobj.data.materials.append(mats["lego_print"])
    link_obj(pobj, parent=lego_root)

    # --- B. LEGO Part 2412b: 1x2 3-Bar Grille Tile (15.8 x 7.8 x 3.2 mm, Y = -8.0..-0.2 mm!) ---
    tile_cy = -(LEGO_GAP + LEGO_2412_D * 0.5)   # -4.1 mm (spans Y = -8.0..-0.2 mm)
    tile_h = LEGO_2412_H                        # 3.2 mm

    # Start with crisp beveled 15.8 x 7.8 x 3.2 mm tile block
    obj_2412 = make_box(
        "LEGO_2412b_GrilleTile",
        size_xyz=(LEGO_W, LEGO_2412_D, tile_h),
        loc_xyz=(0.0, tile_cy, tile_h * 0.5),
        bevel=0.07, bevel_segs=2,
        mat=mats["lego_grille_black"], parent=lego_root,
    )

    # Cut 2 authentic full-depth open slots between the 3 parallel bars!
    # Y spans [-8.0, -0.2]:
    #   Bar 1: [-8.0, -6.4] (1.6 mm)
    #   Slot 1: [-6.4, -4.9] (1.5 mm, center Y = -5.65 mm)
    #   Bar 2: [-4.9, -3.3] (1.6 mm, center Y = -4.10 mm)
    #   Slot 2: [-3.3, -1.8] (1.5 mm, center Y = -2.55 mm)
    #   Bar 3: [-1.8, -0.2] (1.6 mm)
    slot_w_inner = LEGO_W - 2.8  # 13.0 mm through-slots leaving 1.4 mm end walls
    for idx, sy in enumerate((-5.65, -2.55)):
        # Full through-slot between end walls
        s_cut = make_box(
            f"GrilleSlotThrough_{idx}",
            size_xyz=(slot_w_inner, 1.50, tile_h + 1.0),
            loc_xyz=(0.0, sy, tile_h * 0.5),
        )
        apply_boolean(obj_2412, s_cut, "DIFFERENCE")

        # Iconic LEGO 2412b upper crenellation notches cutting across the two short end walls!
        n_cut = make_box(
            f"GrilleEndNotch_{idx}",
            size_xyz=(LEGO_W + 1.0, 1.50, 1.65),
            loc_xyz=(0.0, sy, tile_h - 0.72),
        )
        apply_boolean(obj_2412, n_cut, "DIFFERENCE")

    # Subtle authentic 2412b bottom fingernail groove around base perimeter (Z = 0.0..0.40 mm)
    groove_outer = make_box(
        "GrilleGrooveOut", size_xyz=(LEGO_W + 0.8, LEGO_2412_D + 0.8, 0.42),
        loc_xyz=(0.0, tile_cy, 0.18),
    )
    groove_keep = make_box(
        "GrilleGrooveKeep", size_xyz=(LEGO_W - 0.36, LEGO_2412_D - 0.36, 0.90),
        loc_xyz=(0.0, tile_cy, 0.18),
    )
    apply_boolean(groove_outer, groove_keep, "DIFFERENCE")
    apply_boolean(obj_2412, groove_outer, "DIFFERENCE")
    finalize_cad_shading(obj_2412, 28.0)

    # Central underside anti-stud peg visible peeking beneath the center bar just like the screenshot!
    peg = make_cylinder(
        "LEGO_2412b_CenterPeg", diameter=3.1, length=2.4, axis="Z",
        loc_xyz=(0.0, tile_cy, 1.2), segs=28, bevel=0.05,
        mat=mats["lego_grille_black"], parent=lego_root,
    )
    peg_hole = make_cylinder(
        "LEGO_2412b_PegHole", diameter=1.7, length=2.8, axis="Z",
        loc_xyz=(0.0, tile_cy, 1.0), segs=24,
    )
    apply_boolean(peg, peg_hole, "DIFFERENCE")
    finalize_cad_shading(peg, 32.0)

    return lego_root, [obj_3039, obj_2412]


# ---------------------------------------------------------------------------
# 7. Realistic Braided Matte-Black USB-C Cable + Desk Environment
# ---------------------------------------------------------------------------

def build_braided_usbc_cable(mats):
    """Braided matte-black USB-C cable plugged cleanly into rear Host USB-C (-14, 80, 10.5)."""
    root = bpy.data.objects.new("Braided_USBC_Cable", None)
    link_obj(root)

    cx = -14.0
    cy_port = TERM_D     # 80.0 mm
    cz = TERM_USBC_Z     # 10.5 mm

    make_stadium_prism(
        "Cable_PlugNeck", width=8.2, height=2.5, depth=3.0, axis="Y",
        loc_xyz=(cx, cy_port + 0.5, cz), mat=mats["steel"], parent=root,
    )
    make_stadium_prism(
        "Cable_PlugHood", width=11.2, height=6.2, depth=15.5, axis="Y",
        loc_xyz=(cx, cy_port + 8.8, cz), bevel=0.65,
        mat=mats["cable_hood"], parent=root,
    )
    make_stadium_prism(
        "Cable_BrassRing", width=11.35, height=6.35, depth=1.1, axis="Y",
        loc_xyz=(cx, cy_port + 1.6, cz), bevel=0.15,
        mat=mats["brass"], parent=root,
    )
    for k in range(4):
        diam = 6.0 - k * 0.38
        make_cylinder(
            f"Cable_StrainRib_{k}", diameter=diam, length=1.6, axis="Y",
            loc_xyz=(cx, cy_port + 17.6 + k * 2.2, cz), bevel=0.25,
            mat=mats["cable_boot"], parent=root,
        )
    make_cylinder(
        "Cable_StrainCore", diameter=4.5, length=9.5, axis="Y",
        loc_xyz=(cx, cy_port + 20.5, cz), mat=mats["cable_boot"], parent=root,
    )

    curve_data = bpy.data.curves.new("Cable_Cord_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 28
    curve_data.bevel_depth = 2.15 * MM
    curve_data.bevel_resolution = 8
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new("BEZIER")
    pts = [
        ((-14.0, 104.5, 10.5), (-14.0, 96.0, 10.5), (-14.0, 116.0, 9.8)),
        ((-26.0, 126.0, 3.3),  (-18.0, 119.0, 6.2), (-38.0, 134.0, 2.2)),
        ((-68.0, 144.0, 2.18), (-48.0, 140.0, 2.18), (-92.0, 148.0, 2.18)),
        ((-128.0, 158.0, 2.18), (-108.0, 152.0, 2.18), (-154.0, 168.0, 2.18)),
        ((-202.0, 208.0, -1.2), (-174.0, 184.0, 1.4), (-230.0, 236.0, -3.5)),
    ]
    spline.bezier_points.add(len(pts) - 1)
    for bp, (co, hl, hr) in zip(spline.bezier_points, pts):
        bp.co = (co[0] * MM, co[1] * MM, co[2] * MM)
        bp.handle_left = (hl[0] * MM, hl[1] * MM, hl[2] * MM)
        bp.handle_right = (hr[0] * MM, hr[1] * MM, hr[2] * MM)
        bp.handle_left_type = "FREE"
        bp.handle_right_type = "FREE"

    cord_obj = bpy.data.objects.new("Cable_BraidedCord", curve_data)
    cord_obj.data.materials.append(mats["cable_braid"])
    link_obj(cord_obj, parent=root)
    return root


def build_realistic_desk_environment(mats):
    env = bpy.data.objects.new("Desk_Environment", None)
    link_obj(env)

    # Woven charcoal wool-felt desk mat (top Z = 0.0 mm exactly)
    make_chamfered_slab(
        "DeskMat_Felt", width=860.0, depth=400.0,
        z0=-3.6, z1=0.0, radius=18.0, chamfer_bot=0.4, chamfer_top=0.85,
        center_x=-25.0, center_y=-14.0, segments=12,
        mat=mats["felt_mat"], parent=env,
    )

    # Oiled dark American walnut desktop slab peeking in warm bokeh past rear felt mat edge
    make_chamfered_slab(
        "Desk_WalnutSurface", width=1900.0, depth=1100.0,
        z0=-28.0, z1=-3.6, radius=12.0, chamfer_top=1.2,
        center_x=0.0, center_y=120.0, segments=8,
        mat=mats["walnut"], parent=env,
    )

    make_box(
        "Desk_FarMonitorRiser", size_xyz=(680.0, 140.0, 52.0),
        loc_xyz=(140.0, 440.0, 22.0), bevel=3.0,
        mat=mats["al_recess"], parent=env,
    )
    make_box(
        "Desk_BackWall", size_xyz=(3400.0, 20.0, 1400.0),
        loc_xyz=(0.0, 800.0, 460.0),
        mat=mats["backdrop"], parent=env,
    )
    make_box(
        "Desk_SideStudioSweep", size_xyz=(20.0, 2800.0, 1400.0),
        loc_xyz=(680.0, 60.0, 420.0),
        mat=mats["backdrop"], parent=env,
    )
    return env


# ---------------------------------------------------------------------------
# 8. Lighting, World, Camera & Cycles METAL GPU Setup
# ---------------------------------------------------------------------------

def add_area_light(name, loc_mm, target_mm, energy, size_x_mm, size_y_mm, color, spread_deg=85.0):
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.energy = energy
    ldata.size = size_x_mm * MM
    ldata.size_y = size_y_mm * MM
    ldata.color = color
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)
    lobj = bpy.data.objects.new(name, ldata)
    bpy.context.scene.collection.objects.link(lobj)
    lobj.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    direction = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM)) - lobj.location
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


def setup_studio_lighting_and_world(scene):
    world = bpy.data.worlds.new("S4_EditorialWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.008, 0.010, 0.014, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.038, 0.044, 0.056, 1.0)
    bg.inputs["Strength"].default_value = 0.25
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    key_light = add_area_light(
        "Key_WindowSoftbox",
        loc_mm=(-420.0, -140.0, 295.0),
        target_mm=(10.0, 12.0, 24.0),
        energy=4.0,
        size_x_mm=340.0,
        size_y_mm=240.0,
        color=(0.91, 0.96, 1.00),
        spread_deg=72.0,
    )

    rim_light = add_area_light(
        "Rim_WarmDeskEdge",
        loc_mm=(360.0, 250.0, 185.0),
        target_mm=(15.0, 18.0, 26.0),
        energy=3.4,
        size_x_mm=260.0,
        size_y_mm=150.0,
        color=(1.00, 0.79, 0.54),
        spread_deg=66.0,
    )

    fill_light = add_area_light(
        "Fill_RightCard",
        loc_mm=(310.0, -240.0, 165.0),
        target_mm=(24.0, -12.0, 14.0),
        energy=1.10,
        size_x_mm=300.0,
        size_y_mm=180.0,
        color=(0.97, 0.95, 0.92),
        spread_deg=96.0,
    )

    top_light = add_area_light(
        "Top_EdgeStrip",
        loc_mm=(-20.0, 225.0, 370.0),
        target_mm=(10.0, 10.0, 22.0),
        energy=0.95,
        size_x_mm=400.0,
        size_y_mm=65.0,
        color=(0.95, 0.98, 1.00),
        spread_deg=62.0,
    )

    bg_walnut = add_area_light(
        "BG_WalnutAccent",
        loc_mm=(140.0, 340.0, 210.0),
        target_mm=(120.0, 235.0, 0.0),
        energy=2.8,
        size_x_mm=340.0,
        size_y_mm=180.0,
        color=(1.00, 0.76, 0.48),
        spread_deg=82.0,
    )

    side_rim = add_area_light(
        "SideProfile_RimKicker",
        loc_mm=(160.0, -260.0, 175.0),
        target_mm=(0.0, -6.0, 22.0),
        energy=2.5,
        size_x_mm=280.0,
        size_y_mm=160.0,
        color=(0.96, 0.98, 1.00),
        spread_deg=76.0,
    )
    side_rim.hide_render = True

    side_bg = add_area_light(
        "SideProfile_StudioBackdrop",
        loc_mm=(320.0, 20.0, 220.0),
        target_mm=(680.0, 10.0, 120.0),
        energy=18.0,
        size_x_mm=500.0,
        size_y_mm=260.0,
        color=(0.76, 0.84, 0.96),
        spread_deg=95.0,
    )
    side_bg.hide_render = True

    return {
        "key": key_light,
        "rim": rim_light,
        "fill": fill_light,
        "top": top_light,
        "bg_walnut": bg_walnut,
        "side_rim": side_rim,
        "side_bg": side_bg,
    }


def configure_cycles_metal(scene, samples=96, width=1280, height=720, exposure=-0.12):
    scene.render.engine = "CYCLES"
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

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    metal_ok = False
    for dev in prefs.devices:
        if dev.type == "METAL":
            dev.use = True
            metal_ok = True
        else:
            dev.use = False
    scene.cycles.device = "GPU" if metal_ok else "CPU"
    print(f"[Cycles] Device={scene.cycles.device} (METAL={metal_ok}), samples={samples}")

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    for look in ("AgX - Punchy", "AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            scene.view_settings.look = look
            print(f"[Color] AgX look = '{look}'")
            break
        except TypeError:
            continue
    scene.view_settings.exposure = exposure


def create_camera(scene):
    cdata = bpy.data.cameras.new("ProductCam")
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.005
    cdata.clip_end = 25.0
    cam = bpy.data.objects.new("ProductCam", cdata)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def aim_camera(cam, loc_mm, target_mm, focus_mm=None, lens_mm=58.0, fstop=5.6):
    cam.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    target = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens_mm
    cam.data.dof.use_dof = True
    if focus_mm is not None:
        f_pt = Vector((focus_mm[0] * MM, focus_mm[1] * MM, focus_mm[2] * MM))
        cam.data.dof.focus_distance = (f_pt - cam.location).length
    else:
        cam.data.dof.focus_distance = direction.length
    cam.data.dof.aperture_fstop = fstop


# ---------------------------------------------------------------------------
# 9. Hand Integration (Adjusted to Z = 22.2 mm Low-Profile Keys),
#    Zero-Collision Audit & Honest Seated Sightline Verification
# ---------------------------------------------------------------------------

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


def append_and_place_hand(keycaps, pad_shell, term_shell, lego_objs, screen_obj):
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename=HAND_COLLECTION,
    )
    hand_root = bpy.data.objects[HAND_ROOT_NAME]
    hand_mesh = bpy.data.objects[HAND_MESH_NAME]
    coll = bpy.data.collections.get(HAND_COLLECTION)
    if coll and coll.name not in [c.name for c in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(coll)

    # Warm natural skin shading calibrated for editorial studio lighting
    skin_mat = bpy.data.materials.get("MediumHand_Skin")
    if skin_mat and skin_mat.node_tree:
        for node in skin_mat.node_tree.nodes:
            if node.type == "VALTORGB" and len(node.color_ramp.elements) == 3:
                for el in node.color_ramp.elements:
                    el.color = (el.color[0] * 0.50, el.color[1] * 0.46, el.color[2] * 0.42, 1.0)
            elif node.type == "BSDF_PRINCIPLED":
                if "Subsurface Weight" in node.inputs:
                    node.inputs["Subsurface Weight"].default_value = 0.28
                if "Specular IOR Level" in node.inputs:
                    node.inputs["Specular IOR Level"].default_value = 0.24
                if "Coat Weight" in node.inputs:
                    node.inputs["Coat Weight"].default_value = 0.02
            elif node.type == "MIX" and node.blend_type == "MULTIPLY":
                node.inputs["Factor"].default_value = 0.68

    # Align Key 2 center directly at (0.0, KEY_Y = -20.0 mm) and drop Z cleanly for Z = 22.2 mm
    # low-profile keycaps while keeping wrist >= 0.35 mm above the Z = 0.0 mm charcoal felt desk mat!
    # In medium_hand.blend: resting fingertips sit at Z = 27.73 mm, wrist heel at Z = 6.02 mm.
    # Dropping -5.65 mm places wrist cleanly at Z = +0.37 mm and fingertips at Z = 22.08 mm;
    # then step up in 0.05 mm increments until ZERO overlaps with keycaps, pad_shell, or term_shell!
    start_z_mm = -5.65
    hand_root.location = (0.0, KEY_Y * MM, start_z_mm * MM)
    hand_root.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    deps = bpy.context.evaluated_depsgraph_get()
    pad_bvh = build_bvh(pad_shell, deps)
    term_bvh = build_bvh(term_shell, deps)
    key_bvhs = [build_bvh(kc, deps) for kc in keycaps]

    for step in range(0, 60):
        z_try_mm = start_z_mm + step * 0.05
        hand_root.location.z = z_try_mm * MM
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        hand_bvh = build_bvh(hand_mesh, deps)
        hand_verts = get_eval_world_verts(hand_mesh, deps)
        min_z_mm = min(v.z / MM for v in hand_verts)
        key_ov = sum(len(hand_bvh.overlap(kb)) for kb in key_bvhs)
        p_ov = len(hand_bvh.overlap(pad_bvh))
        t_ov = len(hand_bvh.overlap(term_bvh))
        if min_z_mm >= 0.25 and key_ov == 0 and p_ov == 0 and t_ov == 0:
            break

    deps = bpy.context.evaluated_depsgraph_get()
    hand_verts = get_eval_world_verts(hand_mesh, deps)
    hand_bvh = build_bvh(hand_mesh, deps)

    key_metrics = []
    for kc, kbvh in zip(keycaps, key_bvhs):
        ov = len(hand_bvh.overlap(kbvh))
        kverts = get_eval_world_verts(kc, deps)
        kcx = 0.5 * (min(v.x for v in kverts) + max(v.x for v in kverts))
        kcy = 0.5 * (min(v.y for v in kverts) + max(v.y for v in kverts))
        min_d = 999.0
        for hv in hand_verts:
            if abs(hv.x - kcx) < 0.011 and abs(hv.y - kcy) < 0.011 and hv.z < 0.032:
                _, _, _, d = kbvh.find_nearest(hv)
                if d is not None and d < min_d:
                    min_d = d
        key_metrics.append({"key": kc.name, "overlaps": ov, "gap_mm": round(min_d / MM, 3)})

    pad_ov = len(hand_bvh.overlap(pad_bvh))
    term_ov = len(hand_bvh.overlap(term_bvh))
    lego_ov = sum(len(hand_bvh.overlap(build_bvh(lo, deps))) for lo in lego_objs)
    wrist_min_z = round(min(v.z / MM for v in hand_verts), 2)
    knuckle_max_z = round(max(v.z / MM for v in hand_verts), 2)
    fwd_tip_y = round(max(v.y / MM for v in hand_verts), 2)

    sverts = get_eval_world_verts(screen_obj, deps)
    s_ymin = min(v.y / MM for v in sverts)
    s_ymax = max(v.y / MM for v in sverts)
    s_zmin = min(v.z / MM for v in sverts)
    s_zmax = max(v.z / MM for v in sverts)
    s_ymid = 0.5 * (s_ymin + s_ymax)
    s_zmid = 0.5 * (s_zmin + s_zmax)

    in_cone = [v for v in hand_verts if -28.0 <= (v.x / MM) <= 28.0]

    def compute_sightline(eye_back_mm, eye_z_mm, target_y, target_z):
        eye_y = KEY_Y - eye_back_mm
        min_margin = 999.0
        blocker = None
        for hv in in_cone:
            vy, vz = hv.y / MM, hv.z / MM
            if eye_y < vy < target_y:
                t = (vy - eye_y) / (target_y - eye_y)
                ray_z = eye_z_mm + t * (target_z - eye_z_mm)
                margin = ray_z - vz
                if margin < min_margin:
                    min_margin = margin
                    blocker = (round(hv.x / MM, 1), round(vy, 1), round(vz, 1), round(ray_z, 1))
        return round(min_margin, 2), blocker

    upright_bot, upright_bot_pt = compute_sightline(450.0, 420.0, s_ymin, s_zmin)
    upright_mid, upright_mid_pt = compute_sightline(450.0, 420.0, s_ymid, s_zmid)
    upright_top, upright_top_pt = compute_sightline(450.0, 420.0, s_ymax, s_zmax)
    slouch_bot, slouch_bot_pt = compute_sightline(500.0, 320.0, s_ymin, s_zmin)
    slouch_mid, slouch_mid_pt = compute_sightline(500.0, 320.0, s_ymid, s_zmid)
    slouch_top, slouch_top_pt = compute_sightline(500.0, 320.0, s_ymax, s_zmax)

    report = {
        "hand_z_offset_mm": round(hand_root.location.z / MM, 3),
        "key_metrics": key_metrics,
        "pad_overlaps": pad_ov,
        "term_overlaps": term_ov,
        "lego_overlaps": lego_ov,
        "desk_clearance_min_z_mm": wrist_min_z,
        "knuckle_max_z_mm": knuckle_max_z,
        "fwd_fingertip_y_mm": fwd_tip_y,
        "fwd_tip_to_terminal_clearance_mm": round(0.0 - fwd_tip_y, 2),
        "active_screen_y_mm": [round(s_ymin, 2), round(s_ymax, 2)],
        "active_screen_z_mm": [round(s_zmin, 2), round(s_zmax, 2)],
        "fwd_tip_to_screen_bottom_dy_mm": round(s_ymin - fwd_tip_y, 2),
        "upright_420mm_bottom_sightline_mm": upright_bot,
        "upright_420mm_bottom_pt": upright_bot_pt,
        "upright_420mm_center_sightline_mm": upright_mid,
        "upright_420mm_top_sightline_mm": upright_top,
        "slouched_320mm_bottom_sightline_mm": slouch_bot,
        "slouched_320mm_bottom_pt": slouch_bot_pt,
        "slouched_320mm_center_sightline_mm": slouch_mid,
        "slouched_320mm_top_sightline_mm": slouch_top,
    }
    print("[AUDIT] S4 Exact 5.00x LEGO 3039+2412b Hand & Sightline Telemetry:")
    print(json.dumps(report, indent=2))
    return hand_root, hand_mesh, report


# ---------------------------------------------------------------------------
# 10. Main Orchestrator — Render All 3 Photorealistic Shots + Pack .blend
# ---------------------------------------------------------------------------

def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    samples = 96
    only = None
    for i, a in enumerate(argv):
        if a == "--samples" and i + 1 < len(argv):
            samples = int(argv[i + 1])
        elif a == "--only" and i + 1 < len(argv):
            only = set(argv[i + 1].split(","))
    return samples, only


def set_collection_visible(coll_name, visible):
    coll = bpy.data.collections.get(coll_name)
    if coll:
        coll.hide_render = not visible
        coll.hide_viewport = not visible


def main():
    samples, only = parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # Dedicated clean product collection for Wave 2 1:1 lineup append!
    prod_coll = bpy.data.collections.new(PRODUCT_COLLECTION)
    scene.collection.children.link(prod_coll)

    amoled_tex = os.path.join(TMP_DIR, "amoled_s04_1200x900.png")
    lego_tex = os.path.join(TMP_DIR, "lego_3039_rockraiders_512x512.png")
    generate_amoled_texture(amoled_tex)
    generate_lego_3039_console_texture(lego_tex)
    print(f"[Texture] Generated AMOLED -> {amoled_tex}")
    print(f"[Texture] Generated LEGO 3039 print -> {lego_tex}")

    mats = create_materials(amoled_tex, lego_tex)

    build_realistic_desk_environment(mats)
    term_root, term_shell, screen_obj, glass_obj = build_owo_terminal_s4(mats, prod_coll)
    pad_rig, pad_shell, keycaps = build_owo_pad_s4(mats, prod_coll)
    lego_root, lego_objs = build_real_1to1_lego_3039_and_2412b(mats)
    build_braided_usbc_cable(mats)

    # Default desk placement for 1:1 Real LEGO Part 3039 + Part 2412b grille tile
    lego_root.location = (70.0 * MM, -16.0 * MM, 0.0)
    lego_root.rotation_euler = (0.0, 0.0, math.radians(-24.0))
    bpy.context.view_layer.update()

    lights = setup_studio_lighting_and_world(scene)
    configure_cycles_metal(scene, samples=samples, width=1280, height=720, exposure=-0.12)
    cam = create_camera(scene)

    hand_root, hand_mesh, audit = append_and_place_hand(
        keycaps, pad_shell, term_shell, lego_objs, screen_obj
    )
    with open(os.path.join(TMP_DIR, "audit_telemetry.json"), "w") as f:
        json.dump(audit, f, indent=2)

    def set_hierarchy_visible(root_obj, visible):
        root_obj.hide_render = not visible
        root_obj.hide_viewport = not visible
        for ch in root_obj.children_recursive:
            ch.hide_render = not visible
            ch.hide_viewport = not visible

    def reset_base_lights():
        lights["key"].data.energy = 4.0
        lights["rim"].data.energy = 3.4
        lights["rim"].hide_render = False
        lights["fill"].data.energy = 1.10
        lights["fill"].hide_render = False
        lights["top"].data.energy = 0.95
        lights["bg_walnut"].data.energy = 2.8
        lights["bg_walnut"].hide_render = False
        lights["side_rim"].hide_render = True
        lights["side_bg"].hide_render = True

    # ------------------------------------------------------------------
    # SHOT 1: 01-hero-with-lego.png — Hero 3/4 + 1:1 LEGO 3039 & 2412b Grille!
    # ------------------------------------------------------------------
    if only is None or "1" in only:
        set_collection_visible(HAND_COLLECTION, False)
        set_hierarchy_visible(lego_root, True)
        reset_base_lights()
        # Keep matte-black anodized crown deep & LEGO studs/grille bars sculpted with zero glare!
        lights["fill"].data.energy = 0.72
        lights["top"].data.energy = 0.52
        lights["rim"].data.energy = 2.75
        pad_rig.location = (0.0, 0.0, 0.0)
        pad_rig.rotation_euler = (0.0, 0.0, 0.0)
        # Placed cleanly forward-right of OwO S4, angled -28 deg so Part 2412b's 3-bar grille
        # AND Part 3039's printed 45 deg console + 2x studs read completely unobstructed & sharp!
        lego_root.location = (74.0 * MM, -22.0 * MM, 0.0)
        lego_root.rotation_euler = (0.0, 0.0, math.radians(-28.0))
        bpy.context.view_layer.update()

        aim_camera(
            cam,
            loc_mm=(-198.0, -242.0, 160.0),
            target_mm=(15.0, 10.0, 19.0),
            focus_mm=(12.0, -2.0, 20.0),
            lens_mm=58.0,
            fstop=6.3,
        )
        scene.render.filepath = os.path.join(OUT_DIR, "01-hero-with-lego.png")
        print(f"[Render 1/3] Rendering {scene.render.filepath} ...")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 2: 02-hand-in-use.png — Seated 3/4 Hand + S4 + 1:1 LEGO 3039 & 2412b!
    # ------------------------------------------------------------------
    if only is None or "2" in only:
        set_collection_visible(HAND_COLLECTION, True)
        set_hierarchy_visible(lego_root, True)
        reset_base_lights()
        lights["top"].data.energy = 0.62
        lights["rim"].data.energy = 2.90
        pad_rig.location = (0.0, 0.0, 0.0)
        pad_rig.rotation_euler = (0.0, 0.0, 0.0)
        # Cleanly on the open left-front desk mat beside S4 (unobstructed by hand, 0 collisions!)
        lego_root.location = (-72.0 * MM, 4.0 * MM, 0.0)
        lego_root.rotation_euler = (0.0, 0.0, math.radians(-16.0))
        bpy.context.view_layer.update()

        deps = bpy.context.evaluated_depsgraph_get()
        hbvh = build_bvh(hand_mesh, deps)
        s2_lego_ov = sum(len(hbvh.overlap(build_bvh(lo, deps))) for lo in lego_objs)
        print(f"[AUDIT] Shot 2 hand-to-LEGO overlaps = {s2_lego_ov}")

        aim_camera(
            cam,
            loc_mm=(-202.0, -326.0, 226.0),
            target_mm=(-8.0, -8.0, 22.0),
            focus_mm=(-4.0, 8.0, 26.0),
            lens_mm=52.0,
            fstop=5.6,
        )
        scene.render.filepath = os.path.join(OUT_DIR, "02-hand-in-use.png")
        print(f"[Render 2/3] Rendering {scene.render.filepath} ...")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 3: 03-side-with-lego.png — Zero-Parallax 135 mm Telephoto Side Profile!
    # ------------------------------------------------------------------
    if only is None or "3" in only:
        set_collection_visible(HAND_COLLECTION, False)
        set_hierarchy_visible(lego_root, True)
        reset_base_lights()
        lights["side_rim"].hide_render = False
        lights["side_bg"].hide_render = False
        lights["top"].data.energy = 0.72
        pad_rig.location = (0.0, 0.0, 0.0)
        pad_rig.rotation_euler = (0.0, 0.0, 0.0)
        # Exact same X = 0 focal plane & Z = 0 desk baseline, cleanly forward of OwO Pad
        # (LEGO spans Y = -78.0..-54.2 mm -> 14.2 mm clean gap in front of OwO Pad Y = -40 mm!)
        lego_root.location = (0.0, -70.0 * MM, 0.0)
        lego_root.rotation_euler = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()

        aim_camera(
            cam,
            loc_mm=(-840.0, 4.0, 42.0),
            target_mm=(0.0, 10.0, 22.0),
            focus_mm=(0.0, 8.0, 22.0),
            lens_mm=135.0,
            fstop=5.6,
        )
        scene.render.filepath = os.path.join(OUT_DIR, "03-side-with-lego.png")
        print(f"[Render 3/3] Rendering {scene.render.filepath} ...")
        bpy.ops.render.render(write_still=True)

    # Restore clean default hero state & pack ALL external textures for Wave 2 lineup append!
    set_collection_visible(HAND_COLLECTION, False)
    set_hierarchy_visible(lego_root, True)
    reset_base_lights()
    pad_rig.location = (0.0, 0.0, 0.0)
    pad_rig.rotation_euler = (0.0, 0.0, 0.0)
    lego_root.location = (74.0 * MM, -22.0 * MM, 0.0)
    lego_root.rotation_euler = (0.0, 0.0, math.radians(-28.0))
    bpy.context.view_layer.update()

    bpy.ops.file.pack_all()
    blend_out = os.path.join(TMP_DIR, "s04_slim.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print(f"[Done] Saved packed blend -> {blend_out}")


if __name__ == "__main__":
    main()
