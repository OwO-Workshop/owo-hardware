"""
OwO Terminal S2 + OwO Pad — Speakerless Slim Wedge S2:
"Subtle +10 mm Sightline-Chin Slim Wedge" (78.0 x 58.0 x 55.0 mm, 35.0 deg ramp,
7x CNC horizontal flank ribs, NO SPEAKER, NO REAR GRILLE)
+ Smooth-Top 2x1 OwO Pad (78.0 x 40.0 x 20.0 mm, 28.2 mm XDA caps)
+ True 1:1 Real-Size LEGO Part 3298 (2x3 33 deg Rock Raiders Slope, 15.8 x 23.8 x 9.6 mm)
  & Part 3069 (2x1 Smooth Flat Tile, 15.8 x 7.8 x 3.2 mm, ZERO studs!)

Photorealistic Product Photography Renderer (Blender 5.2.1 LTS, Cycles METAL GPU).

100%-buildable speakerless millimeter geometry (1 mm = 0.001 m):
  1. OwO Terminal S2 (78.0 W x 58.0 D x 55.0 H mm — ZERO speaker, ZERO rear grille):
       * R1.2 mm vertical corners, crisp 0.45-0.50 mm 45 deg CNC chamfers
       * 1.0 mm recessed silicone desk foot (70 x 50 mm, Z = 0.0..1.0 mm)
       * 4.0 mm exposed C36000 satin-brass Weighted Base (78 x 58 mm, Z = 1.0..5.0 mm)
       * 2.2 mm smoky translucent PC Diffuser Rim (76.8 x 56.8 mm, 0.60 mm inset, Z = 5.0..7.2 mm)
       * Bead-blasted matte-black anodized 6061-T6 aluminum body (#16181C, Z = 7.2..55.0 mm):
         - 20.0 mm front dock nose (Y = 0.0..8.0 mm, flush 0.00 mm step to OwO Pad)
         - Crisp subtle +10 mm chamfered vertical sightline chin (Z = 20.0 -> 30.0 mm at Y = 8.0 mm)
         - Continuous 35.0 deg smooth-top display ramp (Y = 8.0..43.70 mm, Z = 30.0 -> 55.0 mm,
           43.59 mm slope length)
         - Smooth flat 14.30 mm top crown plateau (Y = 43.70..58.0 mm, Z = 55.0 mm)
         - Signature 7x machined horizontal CNC flank ribs on both +-X flanks
         - Zero external buttons/knobs; unbroken rear wall (Y = +58.0 mm) with ONLY 2x recessed
           stainless USB-C ports at X = +-14.0 mm, Z = 10.5 mm (braided Host USB-C cable plugged
           into X = -14.0 mm)
       * Verified 2.41" BOE B024JMV-N50-6DP0 4:3 AMOLED flush on 35.0 deg ramp:
         - Cover glass: 51.56 x 38.72 mm, Y = [9.99, 41.71], Z = [31.40, 53.60] mm
         - Active OLED: 48.96 x 36.72 mm, Y = [10.81, 40.89], Z = [31.97, 53.03] mm
         - Pure-#000000 Rock Raiders / Cyberdeck OwO UI ("OwO S2 * CHIN 35", "( o u o )", "> claude: ready")
  2. OwO Pad (2x1 Smooth-Top Brick/Tile — 78.0 W x 40.0 D x 20.0 H mm, 28.2 mm XDA caps):
       * Exact 78.0 mm width match to OwO Terminal S2 -> combined docked footprint 78.0 x 98.0 x 55.0 mm
       * 1.0 mm silicone foot, 3.5 mm satin-brass plinth, 2.2 mm smoky PC Diffuser Rim (76.8 x 38.8 mm),
         smooth-top bead-blasted matte-black 6061 aluminum upper
       * 3x sculpted blank matte-black XDA PBT keycaps (Y_keys = -22.5 mm, 19.05 mm pitch, 28.20 mm top)
       * Rear mating face (Y = 0): Mill-Max 399 4-pin gold target strip (X = 0, Z = 14.8 mm),
         2x Ø6x3 mm N52 magnets (X = +-16.5 mm, Z = 14.8 mm), standalone USB-C (X = -26.0, Z = 10.0 mm)
  3. True 1:1 Real-Size LEGO Part 3298 (2x3 33 deg Rock Raiders Slope, 15.8 x 23.8 x 9.6 mm, 2 rear studs)
     + Part 3069 (2x1 Smooth Flat Tile, 15.8 x 7.8 x 3.2 mm, ZERO studs on top!)

Outputs (1280x720 PNG, 96 samples + OpenImageDenoise, AgX - Punchy, f/5.6 DoF):
  1. docs/slim-wedges/s02-subtle-chin-slim/01-hero-with-lego.png
  2. docs/slim-wedges/s02-subtle-chin-slim/02-hand-in-use.png
  3. docs/slim-wedges/s02-subtle-chin-slim/03-side-with-lego.png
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
OUT_DIR = os.path.join(REPO_ROOT, "docs/slim-wedges/s02-subtle-chin-slim")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "slim-s02")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")
HAND_COLLECTION = "MediumRightHand"
HAND_ROOT_NAME = "MediumRightHand_Root"
HAND_MESH_NAME = "MediumRightHand_Mesh"

# ---------------------------------------------------------------------------
# Locked S2 Speakerless Slim Wedge Dimensional Datums (all in mm)
# ---------------------------------------------------------------------------
TERM_W = 78.0
TERM_D = 58.0
TERM_H = 55.0

DOCK_NOSE_Y = 8.0          # Flush 20.0 mm front dock nose Y = 0.0..8.0 mm
DOCK_NOSE_Z = 20.0
CHIN_TOP_Z = 30.0          # Subtle +10.0 mm vertical sightline chin at Y = 8.0 mm
RAMP_DEG = 35.0
RAMP_RAD = math.radians(RAMP_DEG)
RAMP_RISE = TERM_H - CHIN_TOP_Z                     # 25.0 mm
RAMP_RUN = RAMP_RISE / math.tan(RAMP_RAD)           # 35.7037 mm
RAMP_LEN = RAMP_RISE / math.sin(RAMP_RAD)           # 43.5862 mm
CROWN_START_Y = DOCK_NOSE_Y + RAMP_RUN              # 43.7037 mm
CROWN_D = TERM_D - CROWN_START_Y                    # 14.2963 mm

CORNER_R = 1.2
CHAMFER = 0.45

# Terminal base stack (Z = 0.0..7.2 mm)
TERM_FOOT_Z = 1.0
TERM_BRASS_Z0 = 1.0
TERM_BRASS_Z1 = 5.0        # 4.0 mm C36000 satin-brass Weighted Base
TERM_DIFF_Z0 = 5.0
TERM_DIFF_Z1 = 7.2         # 2.2 mm smoky PC Diffuser Rim (76.8 x 56.8 mm)
TERM_USBC_Z = 10.5         # Dual recessed rear USB-C at X = +-14.0, Z = 10.5 mm

# Verified 2.41" BOE B024JMV-N50-6DP0 4:3 AMOLED centered on the 35.0 deg ramp
GLASS_W = 51.56
GLASS_H = 38.72
ACTIVE_W = 48.96
ACTIVE_H = 36.72
# Centered along 43.586 mm ramp -> 2.433 mm bottom brow, 2.433 mm top brow
# Active OLED bounds: Y_active = [10.81, 40.89], Z_active = [31.97, 53.03] mm
DISP_S_CENTER = RAMP_LEN * 0.5                      # 21.7931 mm from (Y=8, Z=30)
DISP_CENTER_Y = DOCK_NOSE_Y + DISP_S_CENTER * math.cos(RAMP_RAD)  # 25.8519 mm
DISP_CENTER_Z = CHIN_TOP_Z + DISP_S_CENTER * math.sin(RAMP_RAD)   # 42.5000 mm

# OwO Pad (Smooth-Top 2x1 Brick/Tile — exact 78.0 mm width match!)
PAD_W = 78.0
PAD_D = 40.0
PAD_H = 20.0
PAD_CY = -PAD_D * 0.5      # -20.0 mm (Y = -40.0..0.0 mm)
KEY_Y = -22.5              # Locked 3-key centerline
KEY_PITCH = 19.05
KEY_TOP_Z = 28.20          # XDA keycap rim (dish center = 27.60 mm)

# Shared Magnetic Pogo Dock Datum
POGO_Z = 14.8
MAGNET_X = 16.5            # Keyed 2x Ø6x3 mm N52 magnets at X = +-16.5 mm
PAD_USBC_X = -26.0
PAD_USBC_Z = 10.0

# True 1:1 Real-Size LEGO Part 3298 (2x3 33 deg Slope) + Part 3069 (2x1 Smooth Flat Tile)
LEGO_W = 15.8              # 2 LU (16.0 - 0.2 clearance)
LEGO_3298_D = 23.8         # 3 LU (24.0 - 0.2 clearance)
LEGO_3298_H = 9.6          # 1 standard LEGO brick (3 plates)
LEGO_3298_LIP = 1.2        # Front lower skirt lip
LEGO_3298_DEG = 33.0       # Authentic 33 deg slope
LEGO_3298_RAD = math.radians(LEGO_3298_DEG)
LEGO_3298_RUN = (LEGO_3298_H - LEGO_3298_LIP) / math.tan(LEGO_3298_RAD)  # 12.935 mm
LEGO_3069_D = 7.8          # 1 LU (8.0 - 0.2 clearance)
LEGO_3069_H = 3.2          # 1 standard LEGO plate (ZERO studs on top!)
LEGO_STUD_D = 4.8
LEGO_STUD_H = 1.8
LEGO_STUD_PITCH = 8.0
LEGO_GAP = 0.2


# ---------------------------------------------------------------------------
# 1. Pure-Python High-Res PNG Generators (AMOLED UI + LEGO 3298 Console Print)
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
    "m": ["00000", "00000", "11010", "10101", "10101", "10101", "10001"],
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
    "°": ["01100", "10010", "01100", "00000", "00000", "00000", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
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
    Rock Raiders / Cyberdeck OwO pixel UI:
      - Header: "OwO S2 * CHIN 35°" + "58mm"
      - Center: expressive glowing ( ◉ ◡ ◉ ) OwO face with neon-teal iris rings & warm amber smile
      - Lower telemetry: Rock Raiders Energy Crystal + sleek cyberdeck telemetry pulse bars + chevrons
      - Bottom status: "> claude: ready" + "SLIM"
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

    # 1. Retro Cyberdeck / Rock Raiders corner HUD brackets + perimeter micro ticks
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

    # 2. Top Header: glowing status dot + "OwO S2 • CHIN 35°" + "58MM"
    cv.draw_circle(82, 90, 11, TEAL, glow_r=26, glow_col=TEAL, glow_str=0.45)
    cv.draw_circle(82, 90, 5, TEAL_CORE)
    cv.draw_text("OwO S2", 114, 68, 6, WHITE, spacing=1)
    cv.draw_circle(356, 89, 7, AMBER, glow_r=16, glow_col=AMBER, glow_str=0.45)
    cv.draw_text("CHIN 35°", 386, 68, 6, TEAL, spacing=1)
    cv.draw_text("58MM", 988, 68, 6, AMBER_BRIGHT, spacing=1)

    cv.fill_rect(64, 134, 460, 137, (10, 72, 74))
    cv.fill_rect(760, 134, W - 64, 137, (92, 52, 14))

    # 3. Centerpiece: Expressive Glowing OwO Face  ( ◉ ◡ ◉ )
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

    # Expressive glowing ◡ smile centered between eyes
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

    # Cute warm-amber pixel blush dashes under outer cheeks
    for bx in (264, 902):
        for k in range(3):
            ox = bx + k * 22
            cv.draw_capsule(ox, 524, ox + 10, 506, 5.5, AMBER, glow_r=14, glow_col=AMBER, glow_str=0.36)

    # 4. Classic LEGO Rock Raiders Glowing Energy Crystal Icon (lower-left)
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

    # 5. Sleek Cyberdeck Agent-Activity Telemetry Pulse Bars (teal -> amber)
    bars = [22, 38, 58, 84, 52, 74, 96, 62, 46, 80, 58, 34, 50, 68, 40, 26]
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

    # Mini Rock Raiders hazard chevrons on lower-right corner
    for k in range(4):
        hx = 948 + k * 34
        cv.fill_poly([(hx, 696), (hx + 18, 696), (hx + 30, 668), (hx + 12, 668)], AMBER)

    # 6. Bottom Status Bar: "> claude: ready" + "+10MM"
    cv.draw_circle(78, 796, 8, CRYSTAL_LIME, glow_r=18, glow_col=CRYSTAL_LIME, glow_str=0.45)
    cv.draw_text("> claude: ready", 104, 776, 6, WHITE, spacing=1)
    cv.draw_text("+10MM", 954, 776, 6, AMBER_BRIGHT, spacing=1)

    write_png(filepath, W, H, cv.buf)


def generate_lego_3298_console_texture(filepath):
    """
    Generate authentic classic LEGO Rock Raiders Part 3298 (2x3 33 deg Slope) pad-print!
    Base matches LEGO Dark Bluish Grey ABS (#4B5158 -> sRGB 75, 81, 88) with crisp printed
    neon-teal radar screen, energy-crystal blip, telemetry bars, and yellow/black hazard stripes.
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

    # Outer printed frame matching authentic LEGO Part 3298 pad-print inset
    cv.draw_rounded_rect(30, 30, S - 30, S - 30, 16, BLACK_INK)
    cv.draw_rounded_rect(42, 42, S - 42, S - 42, 10, (54, 60, 68))

    # Top-left circular Rock Raiders radar screen
    cv.draw_rounded_rect(60, 62, 272, 282, 12, NAVY_SCR)
    rcx, rcy = 166, 172
    cv.draw_ring(rcx, rcy, 82, 5, TEAL)
    cv.draw_ring(rcx, rcy, 52, 3, (14, 138, 126))
    cv.draw_ring(rcx, rcy, 24, 3, (14, 138, 126))
    cv.fill_rect(rcx - 84, rcy - 2, rcx + 84, rcy + 2, (14, 138, 126))
    cv.fill_rect(rcx - 2, rcy - 84, rcx + 2, rcy + 84, (14, 138, 126))
    cv.draw_capsule(rcx, rcy, rcx + 56, rcy - 54, 4.0, LIME)
    cv.draw_circle(rcx + 36, rcy - 32, 11, LIME)
    cv.draw_circle(rcx + 36, rcy - 32, 5, WHITE)
    cv.draw_circle(rcx - 42, rcy + 28, 8, YELLOW)

    # Top-right energy crystal telemetry gauges
    cv.draw_rounded_rect(292, 62, 452, 282, 12, NAVY_SCR)
    gauge_cols = [LIME, TEAL, TEAL, YELLOW, RED]
    gauge_w = [122, 98, 130, 84, 60]
    for i, (gc, gw) in enumerate(zip(gauge_cols, gauge_w)):
        gy = 82 + i * 38
        cv.fill_rect(308, gy, 438, gy + 22, (24, 38, 48))
        cv.fill_rect(308, gy, 308 + gw, gy + 22, gc)

    # Lower console keyboard / colorful LEGO indicator keys
    cv.draw_rounded_rect(60, 302, 452, 396, 10, BLACK_INK)
    btn_colors = [TEAL, TEAL, YELLOW, YELLOW, RED, LIME, SILVER, SILVER]
    for i, bc in enumerate(btn_colors):
        bx = 76 + i * 46
        cv.draw_rounded_rect(bx, 316, bx + 34, 346, 5, bc)
    for i in range(6):
        bx = 76 + i * 61
        cv.draw_rounded_rect(bx, 358, bx + 48, 382, 4, SILVER if i < 4 else TEAL)

    # Iconic LEGO Rock Raiders Yellow & Black Diagonal Hazard Stripe along bottom edge
    cv.fill_rect(44, 412, S - 44, 468, BLACK_INK)
    for k in range(-1, 10):
        sx = 52 + k * 48
        poly = [(sx, 466), (sx + 24, 466), (sx + 40, 414), (sx + 16, 414)]
        clipped = [(max(46, min(S - 46, px)), py) for (px, py) in poly]
        cv.fill_poly(clipped, YELLOW)

    write_png(filepath, S, S, cv.buf)


# ---------------------------------------------------------------------------
# 2. Physically Calibrated PBR Materials (Blender 5.2 Cycles)
# ---------------------------------------------------------------------------

def make_anodized_aluminum_black(name="S2_Aluminum_6061_MatteBlack"):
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
    rmap.inputs["To Min"].default_value = 0.34
    rmap.inputs["To Max"].default_value = 0.43

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.028
    bump.inputs["Distance"].default_value = 0.00025

    bsdf.inputs["Base Color"].default_value = (0.0092, 0.0104, 0.0132, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.80
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.46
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


def make_satin_brass(name="S2_Brass_Satin_C360"):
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
    mrange.inputs["From Min"].default_value = -0.039
    mrange.inputs["From Max"].default_value = 0.032
    mrange.inputs["To Min"].default_value = 0.0
    mrange.inputs["To Max"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    elts[0].position = 0.18
    elts[0].color = (0.00, 0.94, 0.84, 1.0)  # Neon teal (left flank)
    elts[1].position = 0.82
    elts[1].color = (1.00, 0.44, 0.04, 1.0)  # Warm tungsten amber (right flank)
    mid = ramp.color_ramp.elements.new(0.52)
    mid.color = (0.28, 0.82, 0.56, 1.0)      # Smooth teal->amber transition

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
    mat = bpy.data.materials.new("S2_AMOLED_Active")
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


def make_lego_abs_material(name, base_linear, roughness=0.15, coat=0.28):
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
    """Pad-printed Rock Raiders console graphic on glossy Dark Bluish Grey LEGO ABS."""
    mat = bpy.data.materials.new("LEGO_ABS_3298_Print")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(tex_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.interpolation = "Linear"

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["IOR"].default_value = 1.54
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.52
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.34
        bsdf.inputs["Coat Roughness"].default_value = 0.09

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
    mat = bpy.data.materials.new("S2_Cable_BraidedBlack")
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
            "S2_Aluminum_Recess", (0.006, 0.007, 0.009), metallic=0.68, roughness=0.48,
            bump_scale=2200.0, bump_str=0.022,
        ),
        "brass": make_satin_brass(),
        "diffuser": make_rgb_gradient_mat("S2_Polycarb_DiffuserRim", emission_strength=6.5, smoky_pc=True),
        "led_core": make_rgb_gradient_mat("S2_RGB_LED_Core", emission_strength=24.0, smoky_pc=False),
        "key_rgb": make_rgb_gradient_mat("S2_RGB_PerKey", emission_strength=10.5, smoky_pc=False),
        "silicone": make_simple_principled(
            "S2_Silicone_Foot", (0.007, 0.008, 0.009), metallic=0.0, roughness=0.90, specular=0.18,
        ),
        "pbt": make_simple_principled(
            "S2_PBT_Keycap_StealthBlack", (0.0058, 0.0063, 0.0076), metallic=0.0, roughness=0.58,
            specular=0.30, bump_scale=2400.0, bump_str=0.036,
        ),
        "glass": make_simple_principled(
            "S2_AMOLED_CoverGlass", (0.0012, 0.0014, 0.0020), metallic=0.0, roughness=0.022,
            specular=0.52, coat=0.88, coat_rough=0.012,
        ),
        "amoled": make_amoled_material(amoled_tex_path),
        "lego_dbg": make_lego_abs_material(
            "LEGO_ABS_DarkBluishGrey", (0.072, 0.084, 0.100), roughness=0.18, coat=0.22,
        ),
        "lego_black": make_lego_abs_material(
            "LEGO_ABS_GlossBlack", (0.0075, 0.0082, 0.0102), roughness=0.22, coat=0.14,
        ),
        "lego_print": make_lego_printed_slope_material(lego_tex_path),
        "gold": make_simple_principled(
            "S2_Gold_MillMax", (0.98, 0.74, 0.20), metallic=1.0, roughness=0.14,
        ),
        "nickel": make_simple_principled(
            "S2_Nickel_N52", (0.76, 0.79, 0.84), metallic=1.0, roughness=0.18,
            bump_scale=1600.0, bump_str=0.008,
        ),
        "steel": make_simple_principled(
            "S2_Steel_USBC", (0.64, 0.67, 0.72), metallic=1.0, roughness=0.22,
        ),
        "insulator": make_simple_principled(
            "S2_PEEK_Insulator", (0.008, 0.009, 0.011), metallic=0.0, roughness=0.62,
        ),
        "cable_braid": make_braided_cable_mat(),
        "cable_boot": make_simple_principled(
            "S2_Cable_RubberBoot", (0.012, 0.013, 0.015), metallic=0.0, roughness=0.72, specular=0.25,
        ),
        "cable_hood": make_simple_principled(
            "S2_Cable_AnodizedHood", (0.014, 0.016, 0.020), metallic=0.85, roughness=0.32,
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

def get_or_create_collection(name):
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    return coll


def link_obj(obj, parent=None, coll=None):
    target_coll = coll if coll is not None else bpy.context.scene.collection
    if obj.name not in target_coll.objects:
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
    radius=1.2,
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
    return link_obj(obj, parent=parent, coll=coll)


def make_box(
    name, size_xyz, loc_xyz, rot_euler=(0.0, 0.0, 0.0),
    bevel=0.0, bevel_segs=2, mat=None, parent=None, coll=None,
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
    return link_obj(obj, parent=parent, coll=coll)


def make_cylinder(
    name, diameter, length, axis="Z", loc_xyz=(0, 0, 0),
    segs=36, bevel=0.0, mat=None, parent=None, coll=None,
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
    return link_obj(obj, parent=parent, coll=coll)


def make_stadium_prism(
    name, width, height, depth, axis="Y", loc_xyz=(0, 0, 0),
    segs=12, bevel=0.0, mat=None, parent=None, coll=None,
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
    return link_obj(obj, parent=parent, coll=coll)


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
    return link_obj(obj, parent=parent, coll=coll)


def add_usbc_port_assembly(name, x_mm, y_face_mm, z_mm, facing_sign, body_to_cut, mats, parent, coll):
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
# 4. Build OwO Terminal S2 — Subtle +10 mm Sightline-Chin Slim Wedge (78x58x55 mm)
# ---------------------------------------------------------------------------

def build_owo_terminal_s2(mats, assembly_root, coll):
    root = bpy.data.objects.new("OwO_Terminal_S2_Root", None)
    link_obj(root, parent=assembly_root, coll=coll)

    W = TERM_W       # 78.0 mm
    D = TERM_D       # 58.0 mm
    CY = D * 0.5     # +29.0 mm (front dock at Y = 0.0, rear I/O at Y = +58.0 mm)

    # 1. Recessed 1.0 mm black silicone desk foot (70 x 50 mm, Z = 0.0..1.0 mm)
    foot_obj = make_chamfered_slab(
        "S2_Term_SiliconeFoot", width=70.0, depth=50.0,
        z0=0.0, z1=1.08, radius=1.0, chamfer_bot=0.20,
        center_y=CY, mat=mats["silicone"], parent=root, coll=coll,
    )

    # 2. 4.0 mm exposed C36000 satin-brass Weighted Base (78 x 58 mm, Z = 1.0..5.0 mm)
    brass_obj = make_chamfered_slab(
        "S2_Term_BrassBase", width=W, depth=D,
        z0=TERM_BRASS_Z0, z1=TERM_BRASS_Z1,
        radius=CORNER_R, chamfer_bot=0.70, chamfer_top=0.45,
        center_y=CY, mat=mats["brass"], parent=root, coll=coll,
    )

    # 3. 2.2 mm smoky translucent PC Diffuser Rim (76.8 x 56.8 mm, 0.60 mm inset, Z = 5.0..7.2 mm)
    diff_obj = make_chamfered_slab(
        "S2_Term_DiffuserRim", width=W - 1.2, depth=D - 1.2,
        z0=TERM_DIFF_Z0 - 0.05, z1=TERM_DIFF_Z1 + 0.05,
        radius=max(0.4, CORNER_R - 0.4), chamfer_bot=0.14, chamfer_top=0.14,
        center_y=CY, mat=mats["diffuser"], parent=root, coll=coll,
    )
    make_chamfered_slab(
        "S2_Term_RGB_Core", width=W - 3.6, depth=D - 3.6,
        z0=TERM_DIFF_Z0 + 0.35, z1=TERM_DIFF_Z1 - 0.35, radius=0.6,
        center_y=CY, mat=mats["led_core"], parent=root, coll=coll,
    )

    # 4. CNC Bead-Blasted Matte-Black 6061-T6 Aluminum Body (Z = 7.2..55.0 mm):
    #    - 20.0 mm front dock nose (Y = 0.0..8.0 mm)
    #    - Crisp subtle +10 mm chamfered sightline chin (Z = 20.0 -> 30.0 mm at Y = 8.0 mm)
    #    - Continuous 35.0 deg smooth-top display ramp (Y = 8.0..43.70, Z = 30.0 -> 55.0 mm)
    #    - Smooth flat 14.30 mm top crown plateau (Y = 43.70..58.0, Z = 55.0 mm)
    shell = make_chamfered_slab(
        "S2_Term_AluminumShell", width=W, depth=D,
        z0=TERM_DIFF_Z1, z1=TERM_H, radius=CORNER_R,
        chamfer_bot=0.30, chamfer_top=CHAMFER,
        center_y=CY, mat=mats["al_black"], parent=root, coll=coll,
    )

    # Exact (Y, Z) profile with razor-crisp CNC chamfers at every slope/chin crease!
    c_chin = 0.42
    c_crown = 0.42
    yz_profile = [
        (-2.0, TERM_DIFF_Z1 - 0.5),
        (D + 2.0, TERM_DIFF_Z1 - 0.5),
        (D + 2.0, TERM_H + 1.0),
        (CROWN_START_Y + c_crown, TERM_H),                                       # Top crown crest chamfer
        (CROWN_START_Y - c_crown * math.cos(RAMP_RAD),
         TERM_H - c_crown * math.sin(RAMP_RAD)),                                 # 35.0 deg ramp top
        (DOCK_NOSE_Y + c_chin * math.cos(RAMP_RAD),
         CHIN_TOP_Z + c_chin * math.sin(RAMP_RAD)),                              # 35.0 deg ramp bottom
        (DOCK_NOSE_Y, CHIN_TOP_Z - c_chin),                                      # +10 mm vertical chin top chamfer
        (DOCK_NOSE_Y, DOCK_NOSE_Z + 0.18),                                       # +10 mm chin base
        (DOCK_NOSE_Y - 0.18, DOCK_NOSE_Z),                                       # Dock lip inner corner
        (0.30, DOCK_NOSE_Z),                                                     # Flush 20.0 mm front dock nose
        (0.0, DOCK_NOSE_Z - 0.30),                                               # Front dock lip chamfer
        (-2.0, DOCK_NOSE_Z - 0.30),
    ]
    profile_solid = make_extruded_yz_profile(
        "S2_Term_ProfileClip", yz_profile,
        x_min=-(W * 0.5 + 2.0), x_max=+(W * 0.5 + 2.0),
        coll=coll,
    )
    apply_boolean(shell, profile_solid, "INTERSECT")

    # Crisp 0.45 mm CNC side chamfers along +-X edges of the 35.0 deg ramp & front dock nose!
    n_ramp = Vector((0.0, -math.sin(RAMP_RAD), math.cos(RAMP_RAD)))
    ramp_mid_y = DOCK_NOSE_Y + RAMP_RUN * 0.5
    ramp_mid_z = CHIN_TOP_Z + RAMP_RISE * 0.5
    bar_w = 4.0
    shift_out = (bar_w * 0.5 * math.sqrt(2.0)) - (CHAMFER / math.sqrt(2.0))

    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        # 35.0 deg ramp +-X chamfers
        edge_mid = Vector((side_sign * (W * 0.5), ramp_mid_y, ramp_mid_z))
        diag_dir = (Vector((side_sign, 0.0, 0.0)) + n_ramp).normalized()
        bar_pos = edge_mid + diag_dir * shift_out
        rot_ramp = Euler((RAMP_RAD, 0.0, 0.0), "XYZ").to_matrix()
        rot_45 = Euler((0.0, side_sign * math.radians(45.0), 0.0), "XYZ").to_matrix()
        rot_final = (rot_ramp @ rot_45).to_euler("XYZ")
        cham_cut = make_box(
            f"S2_RampSideCham_{tag}",
            size_xyz=(bar_w, RAMP_LEN + 2.0, bar_w),
            loc_xyz=(bar_pos.x, bar_pos.y, bar_pos.z),
            rot_euler=rot_final,
            coll=coll,
        )
        apply_boolean(shell, cham_cut, "DIFFERENCE")

        # Front 20.0 mm dock nose +-X top chamfer (Y = 0.0..8.0 mm, Z = 20.0 mm)
        lip_pos = Vector((
            side_sign * (W * 0.5 + shift_out / math.sqrt(2.0)),
            DOCK_NOSE_Y * 0.5,
            DOCK_NOSE_Z + shift_out / math.sqrt(2.0),
        ))
        lip_cut = make_box(
            f"S2_LipSideCham_{tag}",
            size_xyz=(bar_w, DOCK_NOSE_Y + 1.5, bar_w),
            loc_xyz=(lip_pos.x, lip_pos.y, lip_pos.z),
            rot_euler=(0.0, side_sign * math.radians(45.0), 0.0),
            coll=coll,
        )
        apply_boolean(shell, lip_cut, "DIFFERENCE")

    # 5. Signature 7x Machined Horizontal CNC Flank Ribs on BOTH +-X Flanks!
    #    1 lower continuous rib (Z = 14.0 mm) + 6 tapered Cyberdeck ribs (Z = 23.0..46.0 mm)
    rib_z_levels = [14.0, 23.0, 27.6, 32.2, 36.8, 41.4, 46.0]
    rib_h = 1.85
    rib_depth = 1.50
    y_back_lim = D - 4.8   # 53.2 mm (4.8 mm solid rear flank frame)

    for idx, rz in enumerate(rib_z_levels):
        if rz < 18.0:
            y_front_lim = 5.2
        elif rz + rib_h * 0.5 <= CHIN_TOP_Z:
            # Cleanly behind the Y = 8.0 mm +10 mm sightline chin
            y_front_lim = DOCK_NOSE_Y + 4.4
        else:
            # Stay cleanly 4.6 mm behind the 35.0 deg ramp surface at top of rib
            y_ramp_at_top = DOCK_NOSE_Y + ((rz + rib_h * 0.5) - CHIN_TOP_Z) / math.tan(RAMP_RAD)
            y_front_lim = y_ramp_at_top + 4.6
        rib_len = y_back_lim - y_front_lim
        assert rib_len >= 12.0, f"Flank rib {idx} at Z={rz} too short ({rib_len:.2f} mm)"
        rib_cy = 0.5 * (y_front_lim + y_back_lim)
        for side_sign, side_tag in ((-1.0, "L"), (+1.0, "R")):
            cutter = make_stadium_prism(
                f"S2_RibCut_{side_tag}_{idx}",
                width=rib_len, height=rib_h, depth=rib_depth * 2.0,
                axis="X",
                loc_xyz=(side_sign * (W * 0.5), rib_cy, rz),
                bevel=0.16,
                coll=coll,
            )
            apply_boolean(shell, cutter, "DIFFERENCE")

    # 6. Front Magnetic Pogo Dock (Y = 0.0, Z = 14.8 mm):
    #    1.0 mm CNC alignment recess, Mill-Max 829 4-pin gold pogo at X=0, keyed 2x Ø6x3 mm N52 at X=+-16.5 mm
    dock_pocket_cut = make_box(
        "S2_Dock_AlignStepCut",
        size_xyz=(73.0, 2.0, 9.8),
        loc_xyz=(0.0, 0.0, 14.4),
        bevel=0.20, bevel_segs=1,
        coll=coll,
    )
    apply_boolean(shell, dock_pocket_cut, "DIFFERENCE")

    make_box(
        "S2_Dock_PogoCarrier",
        size_xyz=(12.6, 1.4, 3.8),
        loc_xyz=(0.0, 1.15, POGO_Z),
        bevel=0.16, mat=mats["insulator"], parent=root, coll=coll,
    )
    pogo_tips = []
    for i, px in enumerate((-3.81, -1.27, +1.27, +3.81)):
        make_cylinder(
            f"S2_Dock_PogoBarrel_{i}", diameter=1.35, length=1.6, axis="Y",
            loc_xyz=(px, 0.45, POGO_Z), bevel=0.10,
            mat=mats["gold"], parent=root, coll=coll,
        )
        tip = make_cylinder(
            f"S2_Dock_PogoTip_{i}", diameter=0.86, length=1.55, axis="Y",
            loc_xyz=(px, +0.35, POGO_Z), bevel=0.28,
            mat=mats["gold"], parent=root, coll=coll,
        )
        pogo_tips.append(tip)

    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        mx = side_sign * MAGNET_X
        mag_cut = make_cylinder(
            f"S2_Dock_MagCut_{tag}", diameter=6.25, length=3.0, axis="Y",
            loc_xyz=(mx, 1.6, POGO_Z), coll=coll,
        )
        apply_boolean(shell, mag_cut, "DIFFERENCE")
        make_cylinder(
            f"S2_Dock_Magnet_{tag}", diameter=6.0, length=2.4, axis="Y",
            loc_xyz=(mx, 2.05, POGO_Z), bevel=0.16,
            mat=mats["nickel"], parent=root, coll=coll,
        )

    # 7. Sleek Unbroken Rear Wall (Y = +58.0 mm) — ZERO speaker, ZERO rear grille!
    #    ONLY 2x recessed stainless USB-C ports at X = +-14.0 mm, Z = 10.5 mm!
    add_usbc_port_assembly(
        "S2_Term_USBC_Host", x_mm=-14.0, y_face_mm=D, z_mm=TERM_USBC_Z,
        facing_sign=+1.0, body_to_cut=shell, mats=mats, parent=root, coll=coll,
    )
    add_usbc_port_assembly(
        "S2_Term_USBC_Hub1", x_mm=+14.0, y_face_mm=D, z_mm=TERM_USBC_Z,
        facing_sign=+1.0, body_to_cut=shell, mats=mats, parent=root, coll=coll,
    )

    # 8. Flush 2.41" BOE B024JMV-N50-6DP0 4:3 AMOLED on exact 35.0 deg Ramp
    #    Cover glass: 51.56 x 38.72 mm, Active: 48.96 x 36.72 mm (Z_active = 31.97..53.03 mm)
    disp_rot = Euler((RAMP_RAD, 0.0, 0.0), "XYZ")
    disp_center = Vector((0.0, DISP_CENTER_Y, DISP_CENTER_Z))

    pocket_center = disp_center - n_ramp * 0.10
    glass_pocket_cut = make_box(
        "S2_AMOLED_PocketCut",
        size_xyz=(52.16, 39.32, 1.50),
        loc_xyz=(pocket_center.x, pocket_center.y, pocket_center.z),
        rot_euler=disp_rot,
        bevel=0.14, bevel_segs=1,
        coll=coll,
    )
    apply_boolean(shell, glass_pocket_cut, "DIFFERENCE")

    finalize_cad_shading(shell, 24.0)

    gasket_pos = disp_center - n_ramp * 0.56
    make_box(
        "S2_AMOLED_GasketBed",
        size_xyz=(52.0, 39.16, 0.24),
        loc_xyz=(gasket_pos.x, gasket_pos.y, gasket_pos.z),
        rot_euler=disp_rot,
        mat=mats["insulator"], parent=root, coll=coll,
    )

    glass_pos = disp_center - n_ramp * 0.25
    glass_obj = make_box(
        "S2_AMOLED_CoverGlass",
        size_xyz=(GLASS_W, GLASS_H, 0.50),
        loc_xyz=(glass_pos.x, glass_pos.y, glass_pos.z),
        rot_euler=disp_rot,
        bevel=0.07, bevel_segs=2,
        mat=mats["glass"], parent=root, coll=coll,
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
    screen_mesh = bpy.data.meshes.new("S2_AMOLED_ActiveScreen")
    bm.to_mesh(screen_mesh)
    bm.free()

    screen_obj = bpy.data.objects.new("S2_AMOLED_ActiveScreen", screen_mesh)
    screen_pos = disp_center + n_ramp * 0.035
    screen_obj.location = (screen_pos.x * MM, screen_pos.y * MM, screen_pos.z * MM)
    screen_obj.rotation_euler = disp_rot
    screen_obj.data.materials.append(mats["amoled"])
    link_obj(screen_obj, parent=root, coll=coll)

    vol_objs = [foot_obj, brass_obj, diff_obj, shell]
    return root, shell, screen_obj, glass_obj, pogo_tips, vol_objs


# ---------------------------------------------------------------------------
# 5. Build OwO Pad — Smooth-Top 2x1 Companion Keypad (78.0 x 40.0 x 20.0 mm)
# ---------------------------------------------------------------------------

def make_xda_keycap(name, loc_xyz, mat, parent, coll):
    """Sculpted blank matte-black XDA PBT keycap (18.14 x 18.14 x 8.58 mm, concave dish)."""
    bm = bmesh.new()
    base_w = 18.14
    top_w = 14.34
    h = 8.58
    levels = [
        (0.0, base_w, 1.45),
        (1.4, 17.84, 1.55),
        (4.8, 16.54, 1.85),
        (7.5, 15.14, 2.15),
        (h, top_w, 2.35),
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

    dish_steps = [
        (0.86, -0.14),
        (0.65, -0.34),
        (0.40, -0.50),
        (0.18, -0.58),
    ]
    prev_ring = rings[-1]
    for scale_f, z_dip in dish_steps:
        pts = add_rounded_rect_loop(top_w * scale_f, top_w * scale_f, 2.35 * scale_f, segments=6)
        cur_ring = [bm.verts.new((x * MM, y * MM, (h + z_dip) * MM)) for (x, y) in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], cur_ring[ni], cur_ring[i]))
        prev_ring = cur_ring

    center_v = bm.verts.new((0.0, 0.0, (h - 0.60) * MM))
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
    return link_obj(obj, parent=parent, coll=coll)


def build_owo_pad_2x1(mats, assembly_root, coll):
    rig = bpy.data.objects.new("OwO_Pad_S2_Rig", None)
    link_obj(rig, parent=assembly_root, coll=coll)

    W, D, CY = PAD_W, PAD_D, PAD_CY  # 78.0, 40.0, -20.0 mm

    # 1. Recessed 1.0 mm silicone desk foot (70 x 32 mm)
    make_chamfered_slab(
        "S2_Pad_SiliconeFoot", width=70.0, depth=32.0,
        z0=0.0, z1=1.08, radius=1.0, chamfer_bot=0.20,
        center_y=CY, mat=mats["silicone"], parent=rig, coll=coll,
    )

    # 2. 3.5 mm satin-brass Weighted Base plinth (78 x 40 mm, Z = 1.0..4.5 mm)
    make_chamfered_slab(
        "S2_Pad_BrassBase", width=W, depth=D,
        z0=1.0, z1=4.5, radius=CORNER_R, chamfer_bot=0.70, chamfer_top=0.45,
        center_y=CY, mat=mats["brass"], parent=rig, coll=coll,
    )

    # 3. 2.2 mm smoky PC Diffuser Rim (76.8 x 38.8 mm, 0.60 mm inset, Z = 4.5..6.7 mm)
    make_chamfered_slab(
        "S2_Pad_DiffuserRim", width=W - 1.2, depth=D - 1.2,
        z0=4.45, z1=6.75, radius=max(0.4, CORNER_R - 0.4),
        chamfer_bot=0.14, chamfer_top=0.14,
        center_y=CY, mat=mats["diffuser"], parent=rig, coll=coll,
    )
    make_chamfered_slab(
        "S2_Pad_RGB_Core", width=W - 3.6, depth=D - 3.6,
        z0=4.80, z1=6.40, radius=0.6,
        center_y=CY, mat=mats["led_core"], parent=rig, coll=coll,
    )

    # 4. Flat smooth-top matte-black bead-blasted 6061 aluminum upper shell (78 x 40 mm, Z = 6.7..20.0 mm)
    pad_shell = make_chamfered_slab(
        "S2_Pad_AluminumShell", width=W, depth=D,
        z0=6.7, z1=PAD_H, radius=CORNER_R,
        chamfer_bot=0.30, chamfer_top=CHAMFER,
        center_y=CY, mat=mats["al_black"], parent=rig, coll=coll,
    )

    # Unified CNC key well: 58.50 x 19.00 mm centered at Y_keys = -22.5 mm
    well_cut = make_box(
        "S2_Pad_KeyWellCut", size_xyz=(58.50, 19.00, 3.0),
        loc_xyz=(0.0, KEY_Y, 20.1), bevel=0.35, bevel_segs=2,
        coll=coll,
    )
    apply_boolean(pad_shell, well_cut, "DIFFERENCE")

    make_box(
        "S2_Pad_SwitchPlate", size_xyz=(58.0, 18.6, 0.8),
        loc_xyz=(0.0, KEY_Y, 18.3), mat=mats["al_recess"], parent=rig, coll=coll,
    )

    key_base_z = KEY_TOP_Z - 8.58  # 19.62 mm -> XDA rim exactly 28.20 mm
    keycaps = []
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        make_box(
            f"S2_Pad_KeyRGB_{i}", size_xyz=(15.4, 15.4, 0.9),
            loc_xyz=(kx, KEY_Y, 19.05), bevel=0.2,
            mat=mats["key_rgb"], parent=rig, coll=coll,
        )
        kc = make_xda_keycap(
            f"S2_Pad_Keycap_{i}", loc_xyz=(kx, KEY_Y, key_base_z),
            mat=mats["pbt"], parent=rig, coll=coll,
        )
        keycaps.append(kc)

    # 5. Rear mating face (Y = 0.0): Mill-Max 399 target strip, +-16.5 mm N52 magnets, standalone USB-C
    target_cut = make_box(
        "S2_Pad_TargetStripCut", size_xyz=(12.2, 1.4, 3.6),
        loc_xyz=(0.0, -0.3, POGO_Z), coll=coll,
    )
    apply_boolean(pad_shell, target_cut, "DIFFERENCE")
    make_box(
        "S2_Pad_TargetStrip", size_xyz=(12.0, 1.0, 3.4),
        loc_xyz=(0.0, -0.50, POGO_Z), bevel=0.14,
        mat=mats["insulator"], parent=rig, coll=coll,
    )
    for i, px in enumerate((-3.81, -1.27, +1.27, +3.81)):
        make_cylinder(
            f"S2_Pad_TargetPad_{i}", diameter=1.70, length=0.55, axis="Y",
            loc_xyz=(px, -0.10, POGO_Z), bevel=0.06,
            mat=mats["gold"], parent=rig, coll=coll,
        )

    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        mx = side_sign * MAGNET_X
        mag_cut = make_cylinder(
            f"S2_Pad_MagCut_{tag}", diameter=6.25, length=2.8, axis="Y",
            loc_xyz=(mx, -0.8, POGO_Z), coll=coll,
        )
        apply_boolean(pad_shell, mag_cut, "DIFFERENCE")
        make_cylinder(
            f"S2_Pad_Magnet_{tag}", diameter=6.0, length=2.2, axis="Y",
            loc_xyz=(mx, -1.10, POGO_Z), bevel=0.14,
            mat=mats["nickel"], parent=rig, coll=coll,
        )

    add_usbc_port_assembly(
        "S2_Pad_USBC_Standalone", x_mm=PAD_USBC_X, y_face_mm=0.0, z_mm=PAD_USBC_Z,
        facing_sign=+1.0, body_to_cut=pad_shell, mats=mats, parent=rig, coll=coll,
    )

    finalize_cad_shading(pad_shell, 25.0)
    return rig, pad_shell, keycaps


# ---------------------------------------------------------------------------
# 6. Build TRUE 1:1 Real-Size LEGO Part 3298 (2x3 33 deg Slope) + Part 3069 (2x1 Smooth Tile)
# ---------------------------------------------------------------------------

def make_lego_stud(name, cx_mm, cy_mm, z_base_mm, mat, parent, coll):
    """Exact real 1:1 LEGO stud: Ø4.8 x 1.8 mm with crisp 0.14 mm molded bevel + subtle cap ring."""
    stud = make_cylinder(
        name, diameter=LEGO_STUD_D, length=LEGO_STUD_H, axis="Z",
        loc_xyz=(cx_mm, cy_mm, z_base_mm + LEGO_STUD_H * 0.5),
        segs=40, bevel=0.14, mat=mat, parent=parent, coll=coll,
    )
    make_cylinder(
        f"{name}_CapDetail", diameter=2.4, length=0.12, axis="Z",
        loc_xyz=(cx_mm, cy_mm, z_base_mm + LEGO_STUD_H + 0.04),
        segs=28, bevel=0.04, mat=mat, parent=parent, coll=coll,
    )
    return stud


def build_real_1to1_lego_3298_3069(mats, coll):
    """
    TRUE 1:1 real-world millimeter LEGO scale reference pair:
      - Part 3298 (2x3 33.0 deg Rock Raiders Slope): 15.8 W x 23.8 D x 9.6 H mm
        * 1.2 mm front skirt lip, true 33.0 deg slope rising 8.4 mm over 12.935 mm run,
          10.865 mm flat rear top with 2x real Ø4.8 x 1.8 mm LEGO studs at X = +-4.0 mm, Y = 19.9 mm!
        * Glossy Dark Bluish Grey ABS + pad-printed Rock Raiders computer console on 33 deg face!
      - Part 3069 (2x1 Smooth Flat Tile): 15.8 W x 7.8 D x 3.2 H mm, ZERO studs on top!
        * Directly in front of Part 3298 with exact 0.2 mm real LEGO clearance gap (Y = -8.0..-0.2 mm)
        * Glossy Black ABS with authentic LEGO 3069b bottom nail-pry micro-groove!
    Combined 1:1 footprint = 15.8 W x 31.8 D x 9.6 H mm (11.4 mm to Part 3298 rear stud tops).
    """
    lego_root = bpy.data.objects.new("LEGO_3298_3069_Root", None)
    link_obj(lego_root, coll=coll)

    # --- A. LEGO Part 3298: 2x3 33.0 deg Rock Raiders Slope (Y = 0.0..23.8 mm) ---
    w = LEGO_W               # 15.8 mm
    d = LEGO_3298_D          # 23.8 mm
    h = LEGO_3298_H          # 9.6 mm
    lip = LEGO_3298_LIP      # 1.2 mm
    run = LEGO_3298_RUN      # 12.935 mm -> exact 33.0 deg slope!

    yz_3298 = [
        (0.0, 0.0),
        (d, 0.0),
        (d, h),
        (run, h),
        (0.0, lip),
    ]
    bm = bmesh.new()
    v_l = [bm.verts.new((-w * 0.5 * MM, y * MM, z * MM)) for (y, z) in yz_3298]
    v_r = [bm.verts.new((+w * 0.5 * MM, y * MM, z * MM)) for (y, z) in yz_3298]
    n = len(yz_3298)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((v_l[i], v_l[ni], v_r[ni], v_r[i]))
    bm.faces.new(list(reversed(v_l)))
    bm.faces.new(v_r)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.09 * MM, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh_3298 = bpy.data.meshes.new("LEGO_3298_Slope33")
    bm.to_mesh(mesh_3298)
    bm.free()
    obj_3298 = bpy.data.objects.new("LEGO_3298_Slope33", mesh_3298)
    obj_3298.data.materials.append(mats["lego_dbg"])
    finalize_cad_shading(obj_3298, 30.0)
    link_obj(obj_3298, parent=lego_root, coll=coll)

    # 2x Real LEGO Studs on Part 3298 rear top row (X = +-4.0 mm, Y = 19.9 mm, Z = 9.6..11.4 mm)
    for sx in (-LEGO_STUD_PITCH * 0.5, +LEGO_STUD_PITCH * 0.5):
        make_lego_stud(
            f"LEGO_3298_Stud_{'L' if sx < 0 else 'R'}",
            cx_mm=sx, cy_mm=19.9, z_base_mm=h,
            mat=mats["lego_dbg"], parent=lego_root, coll=coll,
        )

    # Crisp pad-printed Rock Raiders computer-console graphic flush on the 33.0 deg slope!
    slope_len = math.hypot(run, h - lip)  # 15.423 mm
    print_w = 14.6
    print_h = slope_len - 1.1             # 14.32 mm
    slope_mid_y = run * 0.5
    slope_mid_z = lip + (h - lip) * 0.5
    n_s = Vector((0.0, -math.sin(LEGO_3298_RAD), math.cos(LEGO_3298_RAD)))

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
    pmesh = bpy.data.meshes.new("LEGO_3298_RockRaidersPrint")
    bm_p.to_mesh(pmesh)
    bm_p.free()
    pobj = bpy.data.objects.new("LEGO_3298_RockRaidersPrint", pmesh)
    ppos = Vector((0.0, slope_mid_y, slope_mid_z)) + n_s * 0.025
    pobj.location = (ppos.x * MM, ppos.y * MM, ppos.z * MM)
    pobj.rotation_euler = Euler((LEGO_3298_RAD, 0.0, 0.0), "XYZ")
    pobj.data.materials.append(mats["lego_print"])
    link_obj(pobj, parent=lego_root, coll=coll)

    # --- B. LEGO Part 3069: 2x1 Smooth Flat Tile (15.8 x 7.8 x 3.2 mm, ZERO STUDS!) ---
    tile_cy = -(LEGO_GAP + LEGO_3069_D * 0.5)  # -4.1 mm (exact 0.2 mm real LEGO gap!)
    # Authentic LEGO 3069b bottom pry-groove (0.38 mm tall x 0.22 mm perimeter inset)
    make_box(
        "LEGO_3069_TileBaseGroove",
        size_xyz=(LEGO_W - 0.44, LEGO_3069_D - 0.44, 0.42),
        loc_xyz=(0.0, tile_cy, 0.21),
        bevel=0.05, bevel_segs=1,
        mat=mats["lego_black"], parent=lego_root, coll=coll,
    )
    obj_3069 = make_box(
        "LEGO_3069_SmoothTile2x1",
        size_xyz=(LEGO_W, LEGO_3069_D, LEGO_3069_H - 0.36),
        loc_xyz=(0.0, tile_cy, 0.36 + (LEGO_3069_H - 0.36) * 0.5),
        bevel=0.09, bevel_segs=2,
        mat=mats["lego_black"], parent=lego_root, coll=coll,
    )
    finalize_cad_shading(obj_3069, 30.0)

    return lego_root, [obj_3298, obj_3069]


# ---------------------------------------------------------------------------
# 7. Realistic Braided Matte-Black USB-C Cable + Desk Environment
# ---------------------------------------------------------------------------

def build_braided_usbc_cable(mats, assembly_root, coll):
    """Braided matte-black USB-C cable plugged cleanly into rear Host USB-C (-14, 58.0, 10.5)."""
    root = bpy.data.objects.new("S2_Braided_USBC_Cable", None)
    link_obj(root, parent=assembly_root, coll=coll)

    cx = -14.0
    cy_port = TERM_D        # 58.0 mm
    cz = TERM_USBC_Z        # 10.5 mm

    make_stadium_prism(
        "S2_Cable_PlugNeck", width=8.2, height=2.5, depth=3.0, axis="Y",
        loc_xyz=(cx, cy_port + 0.5, cz), mat=mats["steel"], parent=root, coll=coll,
    )
    make_stadium_prism(
        "S2_Cable_PlugHood", width=11.2, height=6.2, depth=15.5, axis="Y",
        loc_xyz=(cx, cy_port + 8.8, cz), bevel=0.65,
        mat=mats["cable_hood"], parent=root, coll=coll,
    )
    make_stadium_prism(
        "S2_Cable_BrassRing", width=11.35, height=6.35, depth=1.1, axis="Y",
        loc_xyz=(cx, cy_port + 1.6, cz), bevel=0.15,
        mat=mats["brass"], parent=root, coll=coll,
    )
    for k in range(4):
        diam = 6.0 - k * 0.38
        make_cylinder(
            f"S2_Cable_StrainRib_{k}", diameter=diam, length=1.6, axis="Y",
            loc_xyz=(cx, cy_port + 17.6 + k * 2.2, cz), bevel=0.25,
            mat=mats["cable_boot"], parent=root, coll=coll,
        )
    make_cylinder(
        "S2_Cable_StrainCore", diameter=4.5, length=9.5, axis="Y",
        loc_xyz=(cx, cy_port + 20.5, cz), mat=mats["cable_boot"], parent=root, coll=coll,
    )

    curve_data = bpy.data.curves.new("S2_Cable_Cord_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 28
    curve_data.bevel_depth = 2.15 * MM
    curve_data.bevel_resolution = 8
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new("BEZIER")
    # Exits cleanly at (cx=-14, y=82.5, z=10.5), drapes smoothly onto Z=2.18 mm felt mat
    pts = [
        ((-14.0, cy_port + 24.5, cz),    (-14.0, cy_port + 16.0, cz),    (-14.0, cy_port + 35.0, cz - 0.5)),
        ((-26.0, cy_port + 46.0, 3.5),   (-18.0, cy_port + 39.0, 6.4),   (-38.0, cy_port + 54.0, 2.2)),
        ((-66.0, cy_port + 66.0, 2.18),  (-48.0, cy_port + 62.0, 2.18),  (-90.0, cy_port + 70.0, 2.18)),
        ((-126.0, cy_port + 82.0, 2.18), (-106.0, cy_port + 75.0, 2.18), (-154.0, cy_port + 92.0, 2.18)),
        ((-202.0, cy_port + 132.0, -1.2), (-174.0, cy_port + 108.0, 1.4), (-230.0, cy_port + 160.0, -3.5)),
    ]
    spline.bezier_points.add(len(pts) - 1)
    for bp, (co, hl, hr) in zip(spline.bezier_points, pts):
        bp.co = (co[0] * MM, co[1] * MM, co[2] * MM)
        bp.handle_left = (hl[0] * MM, hl[1] * MM, hl[2] * MM)
        bp.handle_right = (hr[0] * MM, hr[1] * MM, hr[2] * MM)
        bp.handle_left_type = "FREE"
        bp.handle_right_type = "FREE"

    cord_obj = bpy.data.objects.new("S2_Cable_BraidedCord", curve_data)
    cord_obj.data.materials.append(mats["cable_braid"])
    link_obj(cord_obj, parent=root, coll=coll)
    return root


def build_realistic_desk_environment(mats, coll):
    env = bpy.data.objects.new("Desk_Environment", None)
    link_obj(env, coll=coll)

    # Woven charcoal wool-felt desk mat (top Z = 0.0 mm exact)
    make_chamfered_slab(
        "DeskMat_Felt", width=860.0, depth=400.0,
        z0=-3.6, z1=0.0, radius=18.0, chamfer_bot=0.4, chamfer_top=0.85,
        center_x=-25.0, center_y=-24.0, segments=12,
        mat=mats["felt_mat"], parent=env, coll=coll,
    )

    # Oiled dark American walnut desktop slab peeking in warm bokeh past rear felt mat edge
    make_chamfered_slab(
        "Desk_WalnutSurface", width=1900.0, depth=1100.0,
        z0=-28.0, z1=-3.6, radius=12.0, chamfer_top=1.2,
        center_x=0.0, center_y=110.0, segments=8,
        mat=mats["walnut"], parent=env, coll=coll,
    )

    make_box(
        "Desk_FarMonitorRiser", size_xyz=(680.0, 140.0, 52.0),
        loc_xyz=(140.0, 420.0, 22.0), bevel=3.0,
        mat=mats["al_recess"], parent=env, coll=coll,
    )
    make_box(
        "Desk_BackWall", size_xyz=(3400.0, 20.0, 1400.0),
        loc_xyz=(0.0, 800.0, 460.0),
        mat=mats["backdrop"], parent=env, coll=coll,
    )
    make_box(
        "Desk_SideStudioSweep", size_xyz=(20.0, 2800.0, 1400.0),
        loc_xyz=(680.0, 40.0, 420.0),
        mat=mats["backdrop"], parent=env, coll=coll,
    )
    return env


# ---------------------------------------------------------------------------
# 8. Lighting, World, Camera & Cycles METAL GPU Setup
# ---------------------------------------------------------------------------

def add_area_light(name, loc_mm, target_mm, energy, size_x_mm, size_y_mm, color, spread_deg=85.0, coll=None):
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.energy = energy
    ldata.size = size_x_mm * MM
    ldata.size_y = size_y_mm * MM
    ldata.color = color
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)
    lobj = bpy.data.objects.new(name, ldata)
    link_obj(lobj, coll=coll)
    lobj.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    direction = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM)) - lobj.location
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


def setup_studio_lighting_and_world(scene, coll):
    world = bpy.data.worlds.new("S2_EditorialWorld")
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

    # 1. Primary Studio Window Key (left-front-high, carving 7x CNC flank ribs, +10 mm chin & brass!)
    key_light = add_area_light(
        "Key_WindowSoftbox",
        loc_mm=(-410.0, -145.0, 252.0),
        target_mm=(8.0, 8.0, 24.0),
        energy=4.35,
        size_x_mm=330.0,
        size_y_mm=230.0,
        color=(0.91, 0.96, 1.00),
        spread_deg=70.0,
        coll=coll,
    )

    # 2. Warm Golden-Hour Desk Rim Light (back-right, carving 55 mm crown, chin chamfer & braided cable)
    rim_light = add_area_light(
        "Rim_WarmDeskEdge",
        loc_mm=(345.0, 235.0, 170.0),
        target_mm=(12.0, 12.0, 26.0),
        energy=3.4,
        size_x_mm=250.0,
        size_y_mm=145.0,
        color=(1.00, 0.79, 0.54),
        spread_deg=65.0,
        coll=coll,
    )

    # 3. Clean Front-Right Fill Card (illuminates 1:1 LEGO 3298 Rock Raiders print & keycap sculpt!)
    fill_light = add_area_light(
        "Fill_RightCard",
        loc_mm=(300.0, -230.0, 155.0),
        target_mm=(18.0, -12.0, 18.0),
        energy=0.92,
        size_x_mm=290.0,
        size_y_mm=170.0,
        color=(0.97, 0.95, 0.92),
        spread_deg=92.0,
        coll=coll,
    )

    # 4. Crisp Grazing Overhead Hairline Strip (catches 0.45 mm CNC chamfers without glaring flat tile)
    top_light = add_area_light(
        "Top_EdgeStrip",
        loc_mm=(-15.0, 245.0, 360.0),
        target_mm=(8.0, 14.0, 26.0),
        energy=0.65,
        size_x_mm=360.0,
        size_y_mm=60.0,
        color=(0.95, 0.98, 1.00),
        spread_deg=58.0,
        coll=coll,
    )

    # 5. Subtle Warm Ambient Accent on Background Walnut Wood
    bg_walnut = add_area_light(
        "BG_WalnutAccent",
        loc_mm=(135.0, 320.0, 200.0),
        target_mm=(115.0, 220.0, 0.0),
        energy=2.8,
        size_x_mm=340.0,
        size_y_mm=180.0,
        color=(1.00, 0.76, 0.48),
        spread_deg=82.0,
        coll=coll,
    )

    # 6. Dedicated soft studio wash + grazing rib rim for Shot 3 side profile comparison
    side_rim = add_area_light(
        "SideProfile_RimKicker",
        loc_mm=(-255.0, -195.0, 195.0),
        target_mm=(-24.0, 2.0, 28.0),
        energy=3.2,
        size_x_mm=240.0,
        size_y_mm=145.0,
        color=(0.94, 0.97, 1.00),
        spread_deg=68.0,
        coll=coll,
    )
    side_rim.hide_render = True

    side_bg = add_area_light(
        "SideProfile_StudioBackdrop",
        loc_mm=(320.0, 10.0, 210.0),
        target_mm=(680.0, 10.0, 110.0),
        energy=18.0,
        size_x_mm=500.0,
        size_y_mm=260.0,
        color=(0.76, 0.84, 0.96),
        spread_deg=95.0,
        coll=coll,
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


def configure_cycles_metal(scene, samples=96, width=1280, height=720, exposure=-0.10):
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


def create_camera(scene, coll):
    cdata = bpy.data.cameras.new("ProductCam")
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.005
    cdata.clip_end = 25.0
    cam = bpy.data.objects.new("ProductCam", cdata)
    link_obj(cam, coll=coll)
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
# 9. Volume Measurement, Hand Integration, Collision Audit & Sightline Check
# ---------------------------------------------------------------------------

def measure_mesh_volume_cm3(objs):
    """Exact closed-mesh volume in cm^3 using BMesh.calc_volume()."""
    deps = bpy.context.evaluated_depsgraph_get()
    total_m3 = 0.0
    for obj in objs:
        eval_obj = obj.evaluated_get(deps)
        mesh = eval_obj.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.transform(eval_obj.matrix_world)
        total_m3 += abs(bm.calc_volume())
        bm.free()
        eval_obj.to_mesh_clear()
    return round(total_m3 * 1e6, 2)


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

    # Align Key 2 center directly at (0.0, KEY_Y = -22.5 mm, 0.0)
    hand_root.location = (0.0, KEY_Y * MM, 0.0)
    hand_root.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    deps = bpy.context.evaluated_depsgraph_get()
    hand_bvh = build_bvh(hand_mesh, deps)
    total_key_ov = sum(len(hand_bvh.overlap(build_bvh(kc, deps))) for kc in keycaps)
    if total_key_ov > 0:
        for step in range(1, 20):
            hand_root.location.z = step * 0.04 * MM
            bpy.context.view_layer.update()
            deps = bpy.context.evaluated_depsgraph_get()
            hand_bvh = build_bvh(hand_mesh, deps)
            if sum(len(hand_bvh.overlap(build_bvh(kc, deps))) for kc in keycaps) == 0:
                break

    deps = bpy.context.evaluated_depsgraph_get()
    hand_verts = get_eval_world_verts(hand_mesh, deps)
    hand_bvh = build_bvh(hand_mesh, deps)

    key_metrics = []
    for kc in keycaps:
        kbvh = build_bvh(kc, deps)
        ov = len(hand_bvh.overlap(kbvh))
        kverts = get_eval_world_verts(kc, deps)
        kcx = 0.5 * (min(v.x for v in kverts) + max(v.x for v in kverts))
        kcy = 0.5 * (min(v.y for v in kverts) + max(v.y for v in kverts))
        min_d = 999.0
        for hv in hand_verts:
            if abs(hv.x - kcx) < 0.011 and abs(hv.y - kcy) < 0.011 and hv.z < 0.036:
                _, _, _, d = kbvh.find_nearest(hv)
                if d is not None and d < min_d:
                    min_d = d
        key_metrics.append({"key": kc.name, "overlaps": ov, "gap_mm": round(min_d / MM, 3)})

    pad_ov = len(hand_bvh.overlap(build_bvh(pad_shell, deps)))
    term_ov = len(hand_bvh.overlap(build_bvh(term_shell, deps)))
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

    def compute_sightline(eye_back_mm, eye_z_mm, target_y_mm, target_z_mm):
        eye_y = KEY_Y - eye_back_mm
        min_margin = 999.0
        blocker = None
        for hv in in_cone:
            vy, vz = hv.y / MM, hv.z / MM
            if eye_y < vy < target_y_mm:
                t = (vy - eye_y) / (target_y_mm - eye_y)
                ray_z = eye_z_mm + t * (target_z_mm - eye_z_mm)
                margin = ray_z - vz
                if margin < min_margin:
                    min_margin = margin
                    blocker = (round(hv.x / MM, 1), round(vy, 1), round(vz, 1), round(ray_z, 1))
        return round(min_margin, 2), blocker

    upright_bot_margin, upright_bot_pt = compute_sightline(450.0, 420.0, s_ymin, s_zmin)
    slouch_bot_margin, slouch_bot_pt = compute_sightline(500.0, 320.0, s_ymin, s_zmin)
    upright_mid_margin, _ = compute_sightline(450.0, 420.0, s_ymid, s_zmid)
    slouch_mid_margin, _ = compute_sightline(500.0, 320.0, s_ymid, s_zmid)

    # Also compute visible fraction of the 36.72 mm active screen height in upright & slouched postures
    def compute_visible_pct(eye_back_mm, eye_z_mm):
        n_steps = 200
        vis = 0
        for i in range(n_steps + 1):
            f = i / n_steps
            ty = s_ymin + f * (s_ymax - s_ymin)
            tz = s_zmin + f * (s_zmax - s_zmin)
            m, _ = compute_sightline(eye_back_mm, eye_z_mm, ty, tz)
            if m >= 0.0:
                vis += 1
        return round(100.0 * vis / (n_steps + 1), 1)

    upright_vis_pct = compute_visible_pct(450.0, 420.0)
    slouch_vis_pct = compute_visible_pct(500.0, 320.0)

    report = {
        "hand_z_offset_mm": round(hand_root.location.z / MM, 3),
        "key_metrics": key_metrics,
        "pad_overlaps": pad_ov,
        "term_overlaps": term_ov,
        "lego_overlaps": lego_ov,
        "wrist_min_z_mm": wrist_min_z,
        "knuckle_max_z_mm": knuckle_max_z,
        "fwd_fingertip_y_mm": fwd_tip_y,
        "fwd_tip_to_terminal_clearance_mm": round(0.0 - fwd_tip_y, 2),
        "active_screen_y_mm": [round(s_ymin, 2), round(s_ymax, 2)],
        "active_screen_z_mm": [round(s_zmin, 2), round(s_zmax, 2)],
        "fwd_tip_to_screen_bottom_dy_mm": round(s_ymin - fwd_tip_y, 2),
        "upright_420mm_bottom_sightline_mm": upright_bot_margin,
        "upright_limiting_pt": upright_bot_pt,
        "upright_center_sightline_mm": upright_mid_margin,
        "upright_visible_screen_pct": upright_vis_pct,
        "slouched_320mm_bottom_sightline_mm": slouch_bot_margin,
        "slouched_limiting_pt": slouch_bot_pt,
        "slouched_center_sightline_mm": slouch_mid_margin,
        "slouched_visible_screen_pct": slouch_vis_pct,
    }
    print("[AUDIT] S2 Subtle-Chin Slim Wedge Hand & Sightline Telemetry:")
    print(json.dumps(report, indent=2))
    return hand_root, hand_mesh, report


# ---------------------------------------------------------------------------
# 10. Main Orchestrator — Render All 3 Photorealistic Shots + Pack s02_slim.blend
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

    # Clean collection separation so Wave 2 can cleanly append "OwO_S2_Slim"!
    coll_s2 = get_or_create_collection("OwO_S2_Slim")
    coll_lego = get_or_create_collection("LEGO_3298_3069_Pair")
    coll_env = get_or_create_collection("Studio_Environment")

    amoled_tex = os.path.join(TMP_DIR, "amoled_s02_1200x900.png")
    lego_tex = os.path.join(TMP_DIR, "lego_3298_rockraiders_512x512.png")
    generate_amoled_texture(amoled_tex)
    generate_lego_3298_console_texture(lego_tex)
    print(f"[Texture] Generated AMOLED -> {amoled_tex}")
    print(f"[Texture] Generated LEGO 3298 print -> {lego_tex}")

    mats = create_materials(amoled_tex, lego_tex)

    build_realistic_desk_environment(mats, coll_env)

    # Single parent root for the entire S2 docked hardware assembly (Wave 2 append-ready!)
    assembly_root = bpy.data.objects.new("OwO_S2_Assembly_Root", None)
    link_obj(assembly_root, coll=coll_s2)

    term_root, term_shell, screen_obj, glass_obj, pogo_tips, vol_objs = build_owo_terminal_s2(
        mats, assembly_root, coll_s2
    )
    pad_rig, pad_shell, keycaps = build_owo_pad_2x1(mats, assembly_root, coll_s2)
    cable_root = build_braided_usbc_cable(mats, assembly_root, coll_s2)
    lego_root, lego_objs = build_real_1to1_lego_3298_3069(mats, coll_lego)

    # Default hero desk placement for the 1:1 LEGO 3298 + 3069 pair
    lego_root.location = (70.0 * MM, -24.0 * MM, 0.0)
    lego_root.rotation_euler = (0.0, 0.0, math.radians(-26.0))
    bpy.context.view_layer.update()

    # Exact volume measurements vs ADR-0009 baseline
    s2_mesh_vol_cm3 = measure_mesh_volume_cm3(vol_objs)
    adr0009_wedge_vol_cm3 = 360.96   # Exact (80*76 - 0.5*56*56) * 80 / 1000
    adr0009_bbox_vol_cm3 = 486.40    # 80 * 80 * 76 / 1000
    s2_bbox_vol_cm3 = round((TERM_W * TERM_D * TERM_H) / 1000.0, 2)  # 248.82 cm^3
    # Analytic swept wedge volume (Z = 0..55 mm)
    s2_analytic_vol_cm3 = round(
        (DOCK_NOSE_Y * DOCK_NOSE_Z
         + RAMP_RUN * 0.5 * (CHIN_TOP_Z + TERM_H)
         + CROWN_D * TERM_H) * TERM_W / 1000.0,
        2,
    )
    vol_metrics = {
        "s2_terminal_dims_mm": [TERM_W, TERM_D, TERM_H],
        "s2_docked_dims_mm": [TERM_W, TERM_D + PAD_D, TERM_H],
        "s2_analytic_wedge_vol_cm3": s2_analytic_vol_cm3,
        "s2_measured_mesh_vol_cm3": s2_mesh_vol_cm3,
        "s2_bbox_vol_cm3": s2_bbox_vol_cm3,
        "adr0009_wedge_vol_cm3": adr0009_wedge_vol_cm3,
        "adr0009_bbox_vol_cm3": adr0009_bbox_vol_cm3,
        "reduction_vs_adr0009_analytic_pct": round(100.0 * (1.0 - s2_analytic_vol_cm3 / adr0009_wedge_vol_cm3), 2),
        "reduction_vs_adr0009_mesh_pct": round(100.0 * (1.0 - s2_mesh_vol_cm3 / adr0009_wedge_vol_cm3), 2),
        "reduction_vs_adr0009_bbox_pct": round(100.0 * (1.0 - s2_bbox_vol_cm3 / adr0009_bbox_vol_cm3), 2),
    }
    print("[VOLUME] S2 vs ADR-0009:")
    print(json.dumps(vol_metrics, indent=2))

    lights = setup_studio_lighting_and_world(scene, coll_env)
    configure_cycles_metal(scene, samples=samples, width=1280, height=720, exposure=-0.10)
    cam = create_camera(scene, coll_env)

    # Append & audit MediumRightHand
    hand_root, hand_mesh, audit = append_and_place_hand(
        keycaps, pad_shell, term_shell, lego_objs, screen_obj
    )
    audit["volume"] = vol_metrics
    with open(os.path.join(TMP_DIR, "audit_telemetry.json"), "w") as f:
        json.dump(audit, f, indent=2)

    def reset_base_lights():
        lights["key"].data.energy = 4.35
        lights["rim"].data.energy = 3.4
        lights["rim"].hide_render = False
        lights["fill"].data.energy = 0.92
        lights["fill"].hide_render = False
        lights["top"].data.energy = 0.65
        lights["bg_walnut"].data.energy = 2.8
        lights["bg_walnut"].hide_render = False
        lights["side_rim"].hide_render = True
        lights["side_bg"].hide_render = True

    # ------------------------------------------------------------------
    # SHOT 1: 01-hero-with-lego.png — Hero 3/4 with 1:1 LEGO 3298 + 3069!
    # ------------------------------------------------------------------
    if only is None or "1" in only:
        set_collection_visible(HAND_COLLECTION, False)
        set_collection_visible("LEGO_3298_3069_Pair", True)
        reset_base_lights()
        lights["fill"].data.energy = 0.78
        lights["top"].data.energy = 0.56
        # Place 1:1 LEGO Part 3298 (2x3 33 deg) + Part 3069 (2x1 smooth tile) beside front-right!
        lego_root.location = (67.0 * MM, -22.0 * MM, 0.0)
        lego_root.rotation_euler = (0.0, 0.0, math.radians(-21.0))
        bpy.context.view_layer.update()

        aim_camera(
            cam,
            loc_mm=(-192.0, -228.0, 148.0),
            target_mm=(14.0, 4.0, 21.0),
            focus_mm=(18.0, 2.0, 24.0),
            lens_mm=58.0,
            fstop=5.6,
        )
        scene.render.filepath = os.path.join(OUT_DIR, "01-hero-with-lego.png")
        print(f"[Render 1/3] Rendering {scene.render.filepath} ...")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 2: 02-hand-in-use.png — Seated 3/4 Hand + OwO S2 + 1:1 LEGO!
    # ------------------------------------------------------------------
    if only is None or "2" in only:
        set_collection_visible(HAND_COLLECTION, True)
        set_collection_visible("LEGO_3298_3069_Pair", True)
        reset_base_lights()
        lights["top"].data.energy = 0.58
        # Placed cleanly on open left-front desk mat beside OwO Terminal S2 (zero hand collision!)
        lego_root.location = (-71.0 * MM, 4.0 * MM, 0.0)
        lego_root.rotation_euler = (0.0, 0.0, math.radians(-16.0))
        bpy.context.view_layer.update()

        deps = bpy.context.evaluated_depsgraph_get()
        hbvh = build_bvh(hand_mesh, deps)
        s2_lego_ov = sum(len(hbvh.overlap(build_bvh(lo, deps))) for lo in lego_objs)
        print(f"[AUDIT] Shot 2 hand-to-LEGO overlaps = {s2_lego_ov}")

        aim_camera(
            cam,
            loc_mm=(-198.0, -322.0, 224.0),
            target_mm=(-8.0, -12.0, 26.0),
            focus_mm=(-4.0, 6.0, 32.0),
            lens_mm=52.0,
            fstop=5.6,
        )
        scene.render.filepath = os.path.join(OUT_DIR, "02-hand-in-use.png")
        print(f"[Render 2/3] Rendering {scene.render.filepath} ...")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 3: 03-side-with-lego.png — Crisp 135 mm Telephoto Side Profile!
    # ------------------------------------------------------------------
    if only is None or "3" in only:
        set_collection_visible(HAND_COLLECTION, False)
        set_collection_visible("LEGO_3298_3069_Pair", True)
        reset_base_lights()
        lights["side_rim"].hide_render = False
        lights["side_bg"].hide_render = False
        lights["key"].data.energy = 3.2
        lights["top"].data.energy = 0.78
        # Align 1:1 LEGO left edge coplanar with S2's -39.0 mm ribbed flank (X_center = -31.1 mm)
        # on the exact same Z=0 baseline so BOTH the 7x CNC flank ribs & 1:1 LEGO are tack-sharp at f/5.6!
        lego_root.location = (-31.1 * MM, -81.8 * MM, 0.0)
        lego_root.rotation_euler = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()

        # 135 mm telephoto at 820 mm distance -> clean zero-parallax silhouette of S2's 7x flank ribs,
        # +10 mm chin, 35 deg ramp, unbroken speakerless rear wall, 2x1 Pad, and 1:1 LEGO 3298 + 3069!
        aim_camera(
            cam,
            loc_mm=(-820.0, -28.0, 44.0),
            target_mm=(-24.0, -14.0, 26.0),
            focus_mm=(-36.0, -12.0, 26.0),
            lens_mm=135.0,
            fstop=5.6,
        )
        scene.render.filepath = os.path.join(OUT_DIR, "03-side-with-lego.png")
        print(f"[Render 3/3] Rendering {scene.render.filepath} ...")
        bpy.ops.render.render(write_still=True)

    # Restore clean hero state & PACK ALL TEXTURES before saving s02_slim.blend for Wave 2!
    set_collection_visible(HAND_COLLECTION, False)
    set_collection_visible("LEGO_3298_3069_Pair", True)
    reset_base_lights()
    lego_root.location = (67.0 * MM, -22.0 * MM, 0.0)
    lego_root.rotation_euler = (0.0, 0.0, math.radians(-21.0))
    bpy.context.view_layer.update()

    bpy.ops.file.pack_all()
    blend_out = os.path.join(TMP_DIR, "s02_slim.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print(f"[Done] Packed & saved blend -> {blend_out}")


if __name__ == "__main__":
    main()
