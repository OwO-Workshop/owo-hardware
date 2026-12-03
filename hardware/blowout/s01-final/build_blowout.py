"""
OwO Terminal S1 + OwO Pad — Locked ADR-0010 Speakerless Pure 02 Slim Cyberdeck Wedge
(78.0 x 58.0 x 47.0 mm, 35.0 deg Slope, 6x Flank Ribs, NO Speaker)
+ 2x1 Smooth-Top OwO Pad (78.0 x 40.0 x 20.0 mm)
+ Coplanar Z = 4.5..6.7 mm Smoky PC RGB Light Bar
5-Stage Zero-Solder Step-by-Step Blowout & Assembly Engineering Renderer
(Blender 5.2.1 LTS, Cycles METAL GPU, 64 samples + OpenImageDenoise,
AgX - Medium High Contrast, 1280x720 PNG).

Exact ADR-0010 datasheet millimeter scale (1 mm = 0.001 m):
  - COPLANAR EXTERIOR PLINTH on BOTH OwO Terminal S1 AND OwO Pad:
      * Z = 0.0..1.0 mm: Recessed matte-black silicone foot
      * Z = 1.0..4.5 mm: 3.5 mm exterior satin-brass C36000 skirt
        (Terminal features an extra stepped internal brass ballast block rising cleanly
        to Z = 6.2 mm inside the diffuser opening for solid desk heft while keeping
        the exterior brass/diffuser seam laser-level with OwO Pad!)
      * Z = 4.5..6.7 mm: Coplanar 2.2 mm smoky polycarbonate Diffuser Rim (0.60 mm inset)
        forming an unbroken continuous teal -> amber RGB light bar across the docked pair!
  - OwO Terminal S1 (78.0 W x 58.0 D x 47.0 H mm — 100% SPEAKERLESS):
      * NO speaker, NO passive radiator, NO acoustic bulkhead, NO EPDM O-ring,
        NO MAX98357A, NO 470 uF cap, NO rear acoustic grille!
      * 4x M2.5x8 Torx countersunk base screws + 70.0 x 50.0 mm silicone foot
      * CNC satin-brass Weighted Base (3.5 mm exterior skirt + stepped internal ballast)
      * 2.2 mm hollow smoky PC Diffuser Rim (76.8 x 56.8 mm, Z = 4.5..6.7 mm)
      * 70.0 x 48.0 mm 4-layer Emerald FR-4 Single Modular Motherboard (Z = 7.3..8.9 mm)
        populated strictly with core speakerless Tier-1 silicon:
          - ESP32-S3-WROOM-1-N16R8 (25.5 x 18.0 x 3.1 mm, gold antenna facing -X Diffuser Rim)
          - Microchip USB2514B (6x6 QFN) + 24 MHz crystal
          - Silicon Labs CP2102N (4x4 QFN) + 2x MMBT3904 auto-reset transistors
          - TI LM27762DSSR (3x2 WSON), TI TPS562201 + 4x4 mm ferrite inductor
          - 2x TI TPS2553 (Hub Port 1 + Dock Port 4), TI TPS7A2033, 3x ST USBLC6-2SC6
          - TI SN74LV1T34 RGB level shifter, TI DRV5032 Hall dock sensor behind X = -16.5 mm magnet
          - 6x SK6812MINI-E perimeter RGB LEDs (cyan -> warm amber)
          - 2x rear GCT USB4105 stainless USB-C receptacles (X = +/-14.0 mm, Z = 10.5 mm)
          - Hirose FH35C-45S-0.3SHW(50) 45-pin 0.3 mm ZIF display connector
          - Front Mill-Max 829 4-pin spring pogo header (X = 0, Z = 14.8 mm)
            + keyed 2x dia-6x3 mm N52 magnets (X = +/-16.5 mm, Z = 14.8 mm)
      * CNC Bead-Blasted Matte-Black 6061-T6 Aluminum S1 Upper Shell (Z = 6.7..47.0 mm):
          - 20.0 mm vertical front dock wall, continuous 35.0 deg ramp, 19.44 mm flat top crown,
            6x iconic precision-milled horizontal flank ribs, clean unbroken rear wall with ONLY 2x USB-C cutouts
      * 2.41" BOE B024JMV-N50-6DP0 bare AMOLED (51.56 x 38.72 x 0.90 mm) + short copper static FPC
        folding straight into FH35C ZIF + VHB gasket + flush pure-#000000 optical cover glass
  - OwO Pad (2x1 Smooth-Top: 78.0 W x 40.0 D x 20.0 H mm / 28.20 mm XDA keycaps):
      * 4x M2x6 Torx CSK screws + 70 x 32 mm silicone foot + 3.5 mm satin-brass base (Z = 1.0..4.5)
      * 2.2 mm coplanar smoky PC Diffuser Rim (76.8 x 38.8 mm, Z = 4.5..6.7)
      * 72.0 x 34.5 mm 4-layer Emerald FR-4 PCB (Z = 6.80..8.40 mm):
          RP2040, GD25Q16E, 12 MHz xtal, TPS2116, TS3USB221A, 2x USBLC6, TPS7A2033, SN74LV1T34,
          3x underside Kailh CPG151101S11 hot-swap sockets, 6x SK6812MINI-E,
          standalone rear GCT USB4105 (X = -26.0, Z = 10.0), flush gold Mill-Max 399 targets (X = 0, Z = 14.8),
          keyed 2x dia-6x3 mm N52 magnets (X = +/-16.5, Z = 14.8)
      * Rear-cleared 1.5 mm matte-black FR-4 switch plate + 3.5 mm Poron plate foam
      * 3x translucent bluish-white TTC Silent Bluish White V2 switches
      * Smooth-top 78.0 x 40.0 x 20.0 mm CNC matte-black 6061 aluminum shell + 3x blank XDA PBT keycaps

Outputs (docs/blowout/s01-final/):
  1. 01-full-blowout.png
  2. 02-step1-base-motherboard.png
  3. 03-step2-shell-display.png
  4. 04-step3-owo-pad-blowout.png
  5. 05-step4-final-dock.png
"""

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
OUT_DIR = os.path.join(REPO_ROOT, "docs/blowout/s01-final")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blowout-s01-final")

# ---------------------------------------------------------------------------
# Locked ADR-0010 Speakerless S1 + 2x1 OwO Pad Dimensional Datums (mm)
# ---------------------------------------------------------------------------

# OwO Terminal S1: Pure 02 Slim Cyberdeck Wedge (Speakerless)
TERM_W = 78.0
TERM_D = 58.0
TERM_H = 47.0
TERM_CY = TERM_D * 0.5                                    # +29.0 mm (Y in [0.0, +58.0])
CORNER_R = 1.8
CNC_CHAMFER = 0.50
TERM_SKIRT_Z = 20.0                                       # 20.0 mm vertical front dock wall
TERM_SLOPE_DEG = 35.0
TERM_SLOPE_RAD = math.radians(TERM_SLOPE_DEG)
TERM_RISE = TERM_H - TERM_SKIRT_Z                         # 27.00 mm
TERM_SLOPE_RUN = TERM_RISE / math.tan(TERM_SLOPE_RAD)     # 38.5600 mm
TERM_SLOPE_LEN = TERM_RISE / math.sin(TERM_SLOPE_RAD)     # 47.0731 mm
TERM_CROWN_D = TERM_D - TERM_SLOPE_RUN                    # 19.4400 mm flat top crown
RAMP_NORMAL = Vector((0.0, -math.sin(TERM_SLOPE_RAD), math.cos(TERM_SLOPE_RAD)))
RAMP_TANGENT = Vector((0.0, math.cos(TERM_SLOPE_RAD), math.sin(TERM_SLOPE_RAD)))

# Coplanar Exterior Plinth Z-Stack (IDENTICAL on both Terminal S1 and OwO Pad!)
Z_FOOT_TOP = 1.0
Z_BRASS_TOP = 4.5       # 3.5 mm exterior satin-brass skirt
Z_DIFF_TOP = 6.7        # 2.2 mm coplanar smoky PC Diffuser Rim (Z = 4.5..6.7 mm)

# Verified 2.41" BOE B024JMV-N50-6DP0 4:3 AMOLED centered cleanly on 35.0 deg ramp
GLASS_W = 51.56
GLASS_H = 38.72
ACTIVE_W = 48.96
ACTIVE_H = 36.72
DISP_S_CENTER = TERM_SLOPE_LEN * 0.5                      # 23.5365 mm (4.18 mm top/bot margin)
DISP_CENTER_Y = DISP_S_CENTER * math.cos(TERM_SLOPE_RAD)  # 19.2800 mm
DISP_CENTER_Z = TERM_SKIRT_Z + DISP_S_CENTER * math.sin(TERM_SLOPE_RAD)  # 33.5000 mm

# OwO Pad: Exact 2x1 Smooth-Top Matching 78.0 mm Width
PAD_W = 78.0
PAD_D = 40.0
PAD_H = 20.0
PAD_CY = -PAD_D * 0.5                                     # -20.0 mm (Y in [-40.0, 0.0])
Y_KEYS = -22.5                                            # 3-key centerline (8.0 mm front bezel, 13.0 mm rear bay)
KEY_PITCH = 19.05
KEY_TOP_Z = 28.20                                         # XDA PBT keycap rim top

# Shared Magnetic Pogo Dock & Rear I/O Datums
POGO_Z = 14.8
MAG_X = 16.5                                              # Keyed 2x dia-6x3 mm N52 magnets at X = +/-16.5 mm
TERM_USBC_Z = 10.5                                        # Rear dual USB-C ports at X = +/-14.0 mm, Z = 10.5 mm
PAD_USBC_X = -26.0
PAD_USBC_Z = 10.0


# ---------------------------------------------------------------------------
# 1. Pure-#000000 S1 AMOLED Texture Generator (1200x900)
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
    "°": ["01110", "10001", "10001", "01110", "00000", "00000", "00000"],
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
                            cur_x + gx * scale, y + gy * scale,
                            cur_x + (gx + 1) * scale, y + (gy + 1) * scale, col,
                        )
            cur_x += (5 + spacing) * scale


def generate_amoled_texture(filepath):
    """Pure-#000000 1200x900 S1 speakerless cyberdeck OLED UI ('OwO S1 • SLIM 35°', '> claude: ready')."""
    W, H = 1200, 900
    cv = PixelCanvas(W, H, bg=(0, 0, 0))

    TEAL = (14, 248, 220)
    TEAL_CORE = (210, 255, 248)
    TEAL_DIM = (8, 64, 66)
    CRYSTAL_LIME = (70, 255, 130)
    CRYSTAL_CORE = (215, 255, 225)
    AMBER = (255, 166, 38)
    AMBER_BRIGHT = (255, 218, 128)
    AMBER_DIM = (110, 58, 14)
    WHITE = (242, 252, 255)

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

    cv.draw_circle(82, 90, 11, TEAL, glow_r=26, glow_col=TEAL, glow_str=0.45)
    cv.draw_circle(82, 90, 5, TEAL_CORE)
    cv.draw_text("OwO S1", 116, 68, 6, WHITE, spacing=1)
    cv.draw_circle(362, 89, 8, AMBER, glow_r=18, glow_col=AMBER, glow_str=0.48)
    cv.draw_text("SLIM 35°", 396, 68, 6, TEAL, spacing=1)
    cv.draw_text("02", 1044, 68, 6, AMBER_BRIGHT, spacing=1)

    cv.fill_rect(64, 134, 460, 137, (10, 72, 74))
    cv.fill_rect(760, 134, W - 64, 137, (92, 52, 14))

    eye_y = 406
    for ex in (398, 802):
        cv.draw_circle(ex, eye_y, 82, TEAL_DIM, glow_r=48, glow_col=TEAL, glow_str=0.42)
        cv.draw_ring(ex, eye_y, 76, 16, TEAL, glow_r=26, glow_col=TEAL, glow_str=0.45)
        cv.draw_ring(ex, eye_y, 76, 5, TEAL_CORE)
        cv.draw_circle(ex, eye_y, 40, TEAL, glow_r=18, glow_col=TEAL_CORE, glow_str=0.35)
        cv.draw_circle(ex, eye_y, 26, TEAL_CORE)
        cv.draw_circle(ex - 20, eye_y - 22, 13, WHITE)
        cv.draw_circle(ex + 18, eye_y + 18, 6, WHITE)

    smile_cx, smile_cy = 600, 442
    pts = []
    for k in range(25):
        ang = math.radians(15.0 + 150.0 * (k / 24.0))
        pts.append((smile_cx + 76 * math.cos(ang), smile_cy + 46 * math.sin(ang)))
    for k in range(len(pts) - 1):
        ax, ay = pts[k]
        bx, by = pts[k + 1]
        cv.draw_capsule(ax, ay, bx, by, 12.0, WHITE, glow_r=26, glow_col=AMBER, glow_str=0.32)
        cv.draw_capsule(ax, ay, bx, by, 6.5, TEAL_CORE)

    for bx in (264, 902):
        for k in range(3):
            ox = bx + k * 22
            cv.draw_capsule(ox, 522, ox + 10, 504, 5.5, AMBER, glow_r=14, glow_col=AMBER, glow_str=0.36)

    cx_cry, cy_cry = 166, 648
    crystal_outer = [
        (cx_cry, cy_cry - 56), (cx_cry + 29, cy_cry - 21), (cx_cry + 23, cy_cry + 45),
        (cx_cry, cy_cry + 58), (cx_cry - 23, cy_cry + 45), (cx_cry - 29, cy_cry - 21),
    ]
    crystal_inner = [
        (cx_cry, cy_cry - 35), (cx_cry + 15, cy_cry - 11), (cx_cry + 12, cy_cry + 27),
        (cx_cry, cy_cry + 36), (cx_cry - 12, cy_cry + 27), (cx_cry - 15, cy_cry - 11),
    ]
    cv.draw_circle(cx_cry, cy_cry, 22, CRYSTAL_LIME, glow_r=62, glow_col=CRYSTAL_LIME, glow_str=0.36)
    cv.fill_poly(crystal_outer, CRYSTAL_LIME)
    cv.fill_poly(crystal_inner, CRYSTAL_CORE)
    cv.draw_capsule(cx_cry, cy_cry - 54, cx_cry, cy_cry + 56, 2.0, WHITE)
    cv.draw_capsule(cx_cry - 27, cy_cry - 19, cx_cry + 27, cy_cry - 19, 2.0, TEAL_CORE)

    bars = [26, 48, 34, 72, 92, 60, 84, 54, 76, 44, 66, 38, 52, 30]
    bar_w, bar_gap = 22, 16
    start_x, base_y = 346, 694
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
        cv.fill_poly([(hx, 694), (hx + 18, 694), (hx + 30, 666), (hx + 12, 666)], AMBER)

    cv.draw_circle(78, 796, 8, CRYSTAL_LIME, glow_r=18, glow_col=CRYSTAL_LIME, glow_str=0.45)
    cv.draw_text("> claude: ready", 104, 776, 6, WHITE, spacing=1)
    cv.draw_text("47mm", 982, 776, 6, AMBER_BRIGHT, spacing=1)

    write_png(filepath, W, H, cv.buf)
    return filepath


# ---------------------------------------------------------------------------
# 2. Technical Engineering Studio Material Library
# ---------------------------------------------------------------------------

def make_simple_principled(
    name,
    base_color,
    metallic=0.0,
    roughness=0.5,
    specular=0.45,
    coat=0.0,
    coat_rough=0.1,
    transmission=0.0,
    ior=1.45,
    emission_col=None,
    emission_str=0.0,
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
    bsdf.inputs["IOR"].default_value = ior
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if "Transmission Weight" in bsdf.inputs and transmission > 0.0:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission_col is not None and emission_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission_col, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_str

    if bump_str > 0.0 and bump_scale > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.00028
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_anodized_aluminum_black(name="Aluminum_MatteBlack_6061"):
    """Bead-blasted matte-black Type-II anodized 6061-T6 aluminum (#16181C) with glare-free satin response."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 3400.0
    n_fine.inputs["Detail"].default_value = 8.0
    n_fine.inputs["Roughness"].default_value = 0.65

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 65.0
    n_macro.inputs["Detail"].default_value = 3.0

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.25
    rmap.inputs["From Max"].default_value = 0.75
    rmap.inputs["To Min"].default_value = 0.41
    rmap.inputs["To Max"].default_value = 0.50

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.030
    bump.inputs["Distance"].default_value = 0.00025

    bsdf.inputs["Base Color"].default_value = (0.0095, 0.0108, 0.0136, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.68
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.06

    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])
    nt.links.new(n_macro.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_satin_brass(name="Brass_Satin_C360"):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 14.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1100.0
    noise.inputs["Detail"].default_value = 6.0

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.30
    rmap.inputs["From Max"].default_value = 0.70
    rmap.inputs["To Min"].default_value = 0.29
    rmap.inputs["To Max"].default_value = 0.38

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.020
    bump.inputs["Distance"].default_value = 0.0002

    bsdf.inputs["Base Color"].default_value = (0.76, 0.52, 0.19, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.03
        bsdf.inputs["Coat Roughness"].default_value = 0.24

    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_rgb_gradient_mat(name, emission_strength=4.2, smoky_pc=False):
    """Continuous neon-teal -> warm-amber coplanar light bar gradient along X."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")

    mrange = nt.nodes.new("ShaderNodeMapRange")
    mrange.inputs["From Min"].default_value = -0.036
    mrange.inputs["From Max"].default_value = 0.030
    mrange.inputs["To Min"].default_value = 0.0
    mrange.inputs["To Max"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    elts[0].position = 0.16
    elts[0].color = (0.00, 0.90, 0.82, 1.0)
    elts[1].position = 0.80
    elts[1].color = (1.00, 0.34, 0.01, 1.0)
    mid = ramp.color_ramp.elements.new(0.50)
    mid.color = (0.28, 0.76, 0.48, 1.0)

    if smoky_pc:
        bsdf.inputs["Base Color"].default_value = (0.08, 0.10, 0.12, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.24
        bsdf.inputs["IOR"].default_value = 1.585
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.62
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.36
            bsdf.inputs["Coat Roughness"].default_value = 0.14
    else:
        bsdf.inputs["Base Color"].default_value = (0.04, 0.04, 0.05, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.30

    bsdf.inputs["Emission Strength"].default_value = emission_strength

    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], mrange.inputs["Value"])
    nt.links.new(mrange.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_amoled_material(tex_path):
    mat = bpy.data.materials.new("AMOLED_Active_S01")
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
        bsdf.inputs["Specular IOR Level"].default_value = 0.38
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.018

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.4
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_studio_grid_floor_mat():
    """Crisp #14171D dark-graphite technical engineering studio floor with 20 mm / 10 mm CAD grid."""
    mat = bpy.data.materials.new("StudioFloor_GraphiteGrid")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")

    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    def axis_grid_line(coord_socket, period_m, half_width_m):
        add_half = nt.nodes.new("ShaderNodeMath")
        add_half.operation = "ADD"
        add_half.inputs[1].default_value = period_m * 0.5
        nt.links.new(coord_socket, add_half.inputs[0])

        mod_n = nt.nodes.new("ShaderNodeMath")
        mod_n.operation = "FLOORED_MODULO"
        mod_n.inputs[1].default_value = period_m
        nt.links.new(add_half.outputs["Value"], mod_n.inputs[0])

        sub_half = nt.nodes.new("ShaderNodeMath")
        sub_half.operation = "SUBTRACT"
        sub_half.inputs[1].default_value = period_m * 0.5
        nt.links.new(mod_n.outputs["Value"], sub_half.inputs[0])

        abs_n = nt.nodes.new("ShaderNodeMath")
        abs_n.operation = "ABSOLUTE"
        nt.links.new(sub_half.outputs["Value"], abs_n.inputs[0])

        cmp_n = nt.nodes.new("ShaderNodeMapRange")
        cmp_n.clamp = True
        cmp_n.inputs["From Min"].default_value = half_width_m * 0.7
        cmp_n.inputs["From Max"].default_value = half_width_m * 1.4
        cmp_n.inputs["To Min"].default_value = 1.0
        cmp_n.inputs["To Max"].default_value = 0.0
        nt.links.new(abs_n.outputs["Value"], cmp_n.inputs["Value"])
        return cmp_n.outputs["Result"]

    maj_x = axis_grid_line(sep.outputs["X"], 0.020, 0.00032)
    maj_y = axis_grid_line(sep.outputs["Y"], 0.020, 0.00032)
    maj_or = nt.nodes.new("ShaderNodeMath")
    maj_or.operation = "MAXIMUM"
    nt.links.new(maj_x, maj_or.inputs[0])
    nt.links.new(maj_y, maj_or.inputs[1])

    min_x = axis_grid_line(sep.outputs["X"], 0.010, 0.00018)
    min_y = axis_grid_line(sep.outputs["Y"], 0.010, 0.00018)
    min_or = nt.nodes.new("ShaderNodeMath")
    min_or.operation = "MAXIMUM"
    nt.links.new(min_x, min_or.inputs[0])
    nt.links.new(min_y, min_or.inputs[1])

    vec_len = nt.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = "LENGTH"
    nt.links.new(geom.outputs["Position"], vec_len.inputs[0])

    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.clamp = True
    fade.inputs["From Min"].default_value = 0.14
    fade.inputs["From Max"].default_value = 0.36
    fade.inputs["To Min"].default_value = 1.0
    fade.inputs["To Max"].default_value = 0.0
    nt.links.new(vec_len.outputs["Value"], fade.inputs["Value"])

    min_scaled = nt.nodes.new("ShaderNodeMath")
    min_scaled.operation = "MULTIPLY"
    min_scaled.inputs[1].default_value = 0.35
    nt.links.new(min_or.outputs["Value"], min_scaled.inputs[0])

    grid_max = nt.nodes.new("ShaderNodeMath")
    grid_max.operation = "MAXIMUM"
    nt.links.new(maj_or.outputs["Value"], grid_max.inputs[0])
    nt.links.new(min_scaled.outputs["Value"], grid_max.inputs[1])

    grid_faded = nt.nodes.new("ShaderNodeMath")
    grid_faded.operation = "MULTIPLY"
    nt.links.new(grid_max.outputs["Value"], grid_faded.inputs[0])
    nt.links.new(fade.outputs["Result"], grid_faded.inputs[1])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (0.0055, 0.0066, 0.0095, 1.0)
    mix_col.inputs["B"].default_value = (0.032, 0.048, 0.068, 1.0)
    nt.links.new(grid_faded.outputs["Value"], mix_col.inputs["Factor"])

    bsdf.inputs["Roughness"].default_value = 0.85
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14

    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_materials(tex_path):
    return {
        "al_black": make_anodized_aluminum_black(),
        "brass": make_satin_brass(),
        "diffuser": make_rgb_gradient_mat("Polycarb_DiffuserRim", emission_strength=1.7, smoky_pc=True),
        "diffuser_glow": make_rgb_gradient_mat("Polycarb_DiffuserRim_Glow", emission_strength=3.4, smoky_pc=True),
        "silicone": make_simple_principled(
            "Silicone_Foot", (0.009, 0.010, 0.012), metallic=0.0, roughness=0.90, specular=0.18,
            bump_scale=1800.0, bump_str=0.020,
        ),
        "poron": make_simple_principled(
            "Poron_PlateFoam", (0.014, 0.016, 0.019), metallic=0.0, roughness=0.95, specular=0.10,
            bump_scale=4200.0, bump_str=0.12,
        ),
        "pbt": make_simple_principled(
            "PBT_Keycap_StealthBlack", (0.0060, 0.0066, 0.0078), metallic=0.0, roughness=0.58,
            specular=0.26, bump_scale=2400.0, bump_str=0.034,
        ),
        "glass": make_simple_principled(
            "AMOLED_CoverGlass", (0.0012, 0.0015, 0.0022), metallic=0.0, roughness=0.025,
            specular=0.50, coat=0.88, coat_rough=0.014,
        ),
        "amoled": make_amoled_material(tex_path),
        "bare_amoled": make_simple_principled(
            "BOE_BareAMOLED_Substrate", (0.014, 0.020, 0.030), metallic=0.20, roughness=0.16,
            specular=0.60, coat=0.55, coat_rough=0.04,
        ),
        "kapton_fpc": make_simple_principled(
            "Kapton_CopperFPC", (0.72, 0.25, 0.030), metallic=0.45, roughness=0.24,
            coat=0.40, coat_rough=0.12,
        ),
        "vhb_gasket": make_simple_principled(
            "VHB_DisplayGasket", (0.012, 0.014, 0.016), metallic=0.0, roughness=0.72, specular=0.25,
        ),
        # Rich emerald matte-green 4-layer FR-4 PCB
        "pcb_green": make_simple_principled(
            "PCB_MatteGreen_FR4", (0.006, 0.092, 0.027), metallic=0.02, roughness=0.45,
            specular=0.35, coat=0.12, coat_rough=0.26, bump_scale=2800.0, bump_str=0.012,
        ),
        "pcb_trace": make_simple_principled(
            "PCB_CopperTrace_Mask", (0.016, 0.175, 0.054), metallic=0.22, roughness=0.34,
        ),
        "pcb_silk": make_simple_principled(
            "PCB_WhiteSilkscreen", (0.74, 0.80, 0.77), metallic=0.0, roughness=0.55,
        ),
        "fr4_black": make_simple_principled(
            "FR4_SwitchPlate_MatteBlack", (0.010, 0.011, 0.014), metallic=0.04, roughness=0.50,
            specular=0.32, bump_scale=2400.0, bump_str=0.018,
        ),
        "ic_epoxy": make_simple_principled(
            "IC_BlackEpoxy", (0.009, 0.010, 0.013), metallic=0.0, roughness=0.34,
            specular=0.44, coat=0.12, coat_rough=0.24,
        ),
        "ic_power": make_simple_principled(
            "IC_PowerTI_Charcoal", (0.022, 0.027, 0.035), metallic=0.05, roughness=0.32,
        ),
        "ic_ferrite": make_simple_principled(
            "Inductor_FerriteGray", (0.095, 0.102, 0.112), metallic=0.15, roughness=0.52,
            bump_scale=2600.0, bump_str=0.025,
        ),
        "rf_shield": make_simple_principled(
            "ESP32_RF_Shield_Silver", (0.74, 0.77, 0.81), metallic=1.0, roughness=0.24,
            bump_scale=1800.0, bump_str=0.010,
        ),
        "esp_pcb": make_simple_principled(
            "ESP32_ModuleBlackPCB", (0.014, 0.016, 0.020), metallic=0.0, roughness=0.44,
        ),
        "gold": make_simple_principled(
            "Gold_ENIG_MillMax", (0.98, 0.74, 0.20), metallic=1.0, roughness=0.16,
        ),
        "nickel": make_simple_principled(
            "Nickel_N52_Magnet", (0.78, 0.81, 0.86), metallic=1.0, roughness=0.20,
            bump_scale=1600.0, bump_str=0.008,
        ),
        "steel": make_simple_principled(
            "Stainless_USBC_Screws", (0.70, 0.73, 0.78), metallic=1.0, roughness=0.24,
        ),
        "mlcc_tan": make_simple_principled(
            "MLCC_CeramicTan", (0.48, 0.31, 0.15), metallic=0.0, roughness=0.32,
        ),
        "zif_cream": make_simple_principled(
            "Hirose_FH35C_CreamLCP", (0.78, 0.73, 0.62), metallic=0.0, roughness=0.40,
        ),
        "led_ceramic": make_simple_principled(
            "SK6812_WhiteCeramic", (0.85, 0.86, 0.88), metallic=0.0, roughness=0.32,
        ),
        "led_cyan": make_simple_principled(
            "LED_Emit_Cyan", (0.02, 0.90, 0.85), roughness=0.2,
            emission_col=(0.04, 0.96, 0.90), emission_str=14.0,
        ),
        "led_amber": make_simple_principled(
            "LED_Emit_Amber", (1.00, 0.54, 0.08), roughness=0.2,
            emission_col=(1.00, 0.54, 0.06), emission_str=14.0,
        ),
        "insulator": make_simple_principled(
            "PEEK_Insulator", (0.014, 0.016, 0.019), metallic=0.0, roughness=0.56,
        ),
        # TTC Silent Bluish White V2 Switch Materials
        "ttc_clear_top": make_simple_principled(
            "TTC_ClearPC_Top", (0.76, 0.88, 0.98), metallic=0.0, roughness=0.10,
            specular=0.65, transmission=0.86, ior=1.54, coat=0.45, coat_rough=0.05,
        ),
        "ttc_bluish_stem": make_simple_principled(
            "TTC_BluishWhite_Stem", (0.18, 0.54, 0.92), metallic=0.0, roughness=0.28,
            specular=0.50, coat=0.25, coat_rough=0.15,
        ),
        "ttc_bottom": make_simple_principled(
            "TTC_PaleBlue_Bottom", (0.38, 0.58, 0.80), metallic=0.0, roughness=0.42,
            specular=0.38,
        ),
        "kailh_socket": make_simple_principled(
            "Kailh_HotSwapBlack", (0.010, 0.012, 0.015), metallic=0.0, roughness=0.36,
        ),
        # Explosion Guide Lines & Studio Floor
        "guide_brass": make_simple_principled(
            "GuideRod_Brass", (0.92, 0.68, 0.28), metallic=0.4, roughness=0.3,
            emission_col=(0.95, 0.68, 0.26), emission_str=1.2,
        ),
        "guide_cyan": make_simple_principled(
            "GuideRod_Cyan", (0.05, 0.92, 0.88), metallic=0.0, roughness=0.2,
            emission_col=(0.06, 0.95, 0.90), emission_str=2.8,
        ),
        "studio_floor": make_studio_grid_floor_mat(),
    }


# ---------------------------------------------------------------------------
# 3. CAD Geometry Primitives (BMesh in millimeters, Blender 5.2 compatible)
# ---------------------------------------------------------------------------

def link_obj(obj, parent=None):
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_empty(name, parent=None):
    e = bpy.data.objects.new(name, None)
    return link_obj(e, parent)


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


def add_rounded_rect_loop(width, depth, radius, segments=8):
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
    name, width, depth, z0, z1, radius=1.8, chamfer_bot=0.0, chamfer_top=0.0,
    center_y=0.0, center_x=0.0, segments=8, mat=None, parent=None,
):
    bm = bmesh.new()
    rings = []

    def add_ring(w, d, r, z):
        pts = add_rounded_rect_loop(w, d, max(0.15, r), segments=segments)
        return [bm.verts.new(((center_x + x) * MM, (center_y + y) * MM, z * MM)) for (x, y) in pts]

    if chamfer_bot > 0.0:
        rings.append(add_ring(width - 2.0 * chamfer_bot, depth - 2.0 * chamfer_bot, radius - chamfer_bot * 0.7, z0))
        rings.append(add_ring(width, depth, radius, z0 + chamfer_bot))
    else:
        rings.append(add_ring(width, depth, radius, z0))

    if chamfer_top > 0.0:
        rings.append(add_ring(width, depth, radius, z1 - chamfer_top))
        rings.append(add_ring(width - 2.0 * chamfer_top, depth - 2.0 * chamfer_top, radius - chamfer_top * 0.7, z1))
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
    return link_obj(obj, parent)


def make_box(name, size_xyz, loc_xyz, rot_euler=(0.0, 0.0, 0.0), bevel=0.0, bevel_segs=2, mat=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(size_xyz[0] * MM, size_xyz[1] * MM, size_xyz[2] * MM), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=bevel * MM,
            segments=bevel_segs, affect="EDGES", clamp_overlap=True,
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
    return link_obj(obj, parent)


def make_cylinder(name, diameter, length, axis="Z", loc_xyz=(0, 0, 0), segs=32, bevel=0.0, mat=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=diameter * 0.5 * MM, radius2=diameter * 0.5 * MM, depth=length * MM,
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
    return link_obj(obj, parent)


def make_cone_frustum(name, d_bot, d_top, length, axis="Z", loc_xyz=(0, 0, 0), segs=32, mat=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=d_bot * 0.5 * MM, radius2=d_top * 0.5 * MM, depth=length * MM,
    )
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
    finalize_cad_shading(obj, 38.0)
    return link_obj(obj, parent)


def make_stadium_prism(name, width, height, depth, axis="Y", loc_xyz=(0, 0, 0), segs=10, bevel=0.0, mat=None, parent=None):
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
    return link_obj(obj, parent)


def make_extruded_yz_profile(name, yz_pts, x_min, x_max, mat=None, parent=None):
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
    return link_obj(obj, parent)


def make_torx_screw(name, head_d, shank_d, length, loc_xyz, mat, parent, inverted=False):
    rig = make_empty(name, parent)
    rig.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
    if inverted:
        rig.rotation_euler = (math.pi, 0.0, 0.0)
    head_h = head_d * 0.34
    make_cone_frustum(
        f"{name}_Head", d_bot=head_d, d_top=shank_d, length=head_h,
        axis="Z", loc_xyz=(0.0, 0.0, head_h * 0.5), segs=24, mat=mat, parent=rig,
    )
    make_cylinder(
        f"{name}_Shank", diameter=shank_d, length=length - head_h,
        axis="Z", loc_xyz=(0.0, 0.0, head_h + (length - head_h) * 0.5),
        segs=20, bevel=0.18, mat=mat, parent=rig,
    )
    return rig


def make_usbc_receptacle(name, loc_xyz, facing_sign, mats, parent):
    """Real GCT USB4105-GF-A stainless USB-C receptacle (8.94 x 7.30 x 3.16 mm)."""
    rig = make_empty(name, parent)
    rig.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
    shell = make_stadium_prism(
        f"{name}_Shield", width=8.94, height=3.16, depth=7.30, axis="Y",
        loc_xyz=(0.0, 0.0, 0.0), segs=10, bevel=0.14, mat=mats["steel"], parent=rig,
    )
    cav = make_stadium_prism(
        f"{name}_Cav", width=8.24, height=2.46, depth=6.20, axis="Y",
        loc_xyz=(0.0, facing_sign * 1.1, 0.0), segs=10,
    )
    apply_boolean(shell, cav, "DIFFERENCE")
    finalize_cad_shading(shell, 32.0)
    make_box(
        f"{name}_Tongue", size_xyz=(6.6, 5.2, 0.72),
        loc_xyz=(0.0, facing_sign * 0.6, 0.0), bevel=0.10, mat=mats["insulator"], parent=rig,
    )
    for sx in (-4.4, +4.4):
        for sy in (-2.4, +2.0):
            make_box(
                f"{name}_Tab_{sx}_{sy}", size_xyz=(0.5, 1.4, 1.8),
                loc_xyz=(sx, sy, -1.45), mat=mats["steel"], parent=rig,
            )
    return rig


def add_ic_package(name, sx, sy, sz, x_mm, y_mm, z_pcb_top, mat_body, mats, parent, lead_style="QFN"):
    make_box(
        name, size_xyz=(sx, sy, sz),
        loc_xyz=(x_mm, y_mm, z_pcb_top + sz * 0.5 + 0.06),
        bevel=min(0.12, sz * 0.18), bevel_segs=1, mat=mat_body, parent=parent,
    )
    make_cylinder(
        f"{name}_Pin1", diameter=max(0.38, min(sx, sy) * 0.14), length=0.06,
        axis="Z", loc_xyz=(x_mm - sx * 0.30, y_mm - sy * 0.30, z_pcb_top + sz + 0.08),
        segs=12, mat=mats["pcb_silk"], parent=parent,
    )
    if lead_style == "QFN":
        make_box(
            f"{name}_Pads", size_xyz=(sx + 0.55, sy + 0.55, 0.09),
            loc_xyz=(x_mm, y_mm, z_pcb_top + 0.045), mat=mats["gold"], parent=parent,
        )
    elif lead_style == "SOT":
        make_box(
            f"{name}_Leads", size_xyz=(sx + 0.25, sy + 0.95, 0.18),
            loc_xyz=(x_mm, y_mm, z_pcb_top + 0.10), mat=mats["steel"], parent=parent,
        )
    elif lead_style == "SOP":
        make_box(
            f"{name}_Leads", size_xyz=(sx + 0.2, sy + 1.5, 0.22),
            loc_xyz=(x_mm, y_mm, z_pcb_top + 0.12), mat=mats["steel"], parent=parent,
        )


def add_0603_passive(name, x_mm, y_mm, z_pcb_top, mats, parent, is_cap=True, rot_z=0.0):
    body_mat = mats["mlcc_tan"] if is_cap else mats["ic_epoxy"]
    rig = make_empty(name, parent)
    rig.location = (x_mm * MM, y_mm * MM, (z_pcb_top + 0.36) * MM)
    rig.rotation_euler = (0.0, 0.0, math.radians(rot_z))
    make_box(f"{name}_Body", size_xyz=(1.0, 0.80, 0.68), loc_xyz=(0.0, 0.0, 0.0), bevel=0.06, mat=body_mat, parent=rig)
    for sx in (-0.65, +0.65):
        make_box(f"{name}_Cap_{sx}", size_xyz=(0.35, 0.84, 0.72), loc_xyz=(sx, 0.0, 0.0), bevel=0.05, mat=mats["steel"], parent=rig)


def add_sk6812_led(name, x_mm, y_mm, z_pcb_top, emit_mat, mats, parent, rot_z=0.0):
    rig = make_empty(name, parent)
    rig.location = (x_mm * MM, y_mm * MM, (z_pcb_top + 0.55) * MM)
    rig.rotation_euler = (0.0, 0.0, math.radians(rot_z))
    make_box(f"{name}_Pkg", size_xyz=(3.2, 2.8, 1.05), loc_xyz=(0.0, 0.0, 0.0), bevel=0.10, mat=mats["led_ceramic"], parent=rig)
    make_cylinder(f"{name}_Die", diameter=1.75, length=0.25, axis="Z", loc_xyz=(0.0, 0.0, 0.48), segs=18, mat=emit_mat, parent=rig)


# ---------------------------------------------------------------------------
# 4. Build ADR-0010 Speakerless OwO Terminal S1 (78 x 58 x 47 mm)
#    Coplanar Z=1.0..4.5 brass skirt + stepped internal brass ballast
#    + Coplanar Z=4.5..6.7 Diffuser Rim + 70x48 Speakerless Motherboard
# ---------------------------------------------------------------------------

def build_terminal_rigs(mats):
    t_root = make_empty("Terminal_S01_MasterRoot")
    W, D, CY = TERM_W, TERM_D, TERM_CY
    rigs = {}

    # 4x M2.5 corner screw XY locations inside 70x48 PCB (Y in [6.0, 54.0]) & 73.2x53.2 inner cavity
    screw_xy = [(-30.5, 10.0), (+30.5, 10.0), (-30.5, 50.0), (+30.5, 50.0)]

    # --- 4.0 Fasteners: 4x M2.5x8 Torx Countersunk Base Screws ---
    r_screws = make_empty("T_Screws_Rig", t_root)
    for idx, (sx, sy) in enumerate(screw_xy):
        make_torx_screw(
            f"T_BaseScrew_{idx}", head_d=4.7, shank_d=2.5, length=8.0,
            loc_xyz=(sx, sy, 1.0), mat=mats["steel"], parent=r_screws,
        )
    rigs["screws"] = r_screws

    # --- 4.1 Recessed Silicone Foot Pad (70.0 x 50.0 mm, Z = 0.0..1.45 mm, 1.0 mm desk gap) ---
    r_foot = make_empty("T_Foot_Rig", t_root)
    make_chamfered_slab(
        "T_SiliconeFoot", width=70.0, depth=50.0,
        z0=0.0, z1=1.45, radius=1.2, chamfer_bot=0.22,
        center_y=CY, mat=mats["silicone"], parent=r_foot,
    )
    rigs["foot"] = r_foot

    # --- 4.2 Coplanar 3.5 mm Exterior Satin-Brass Weighted Base + Stepped Internal Brass Ballast ---
    # Exterior skirt is laser-level Z = 1.0..4.5 mm (matching OwO Pad!), while a machined stepped
    # internal brass ballast rises to Z = 6.2 mm cleanly inside the 71.4 x 51.4 mm diffuser opening!
    r_brass = make_empty("T_BrassBase_Rig", t_root)
    brass = make_chamfered_slab(
        "T_BrassBase_Skirt", width=W, depth=D,
        z0=Z_FOOT_TOP, z1=Z_BRASS_TOP, radius=CORNER_R, chamfer_bot=0.70, chamfer_top=0.42,
        center_y=CY, mat=mats["brass"], parent=r_brass,
    )
    # Underside 0.50 mm silicone foot recess pocket
    apply_boolean(
        brass,
        make_chamfered_slab("T_BrassFootRecess", 70.4, 50.4, 0.4, 1.50, 1.2, center_y=CY),
        "DIFFERENCE",
    )
    # Stepped internal brass ballast block rising cleanly inside diffuser opening (Z = 4.2..6.2 mm)
    ballast = make_chamfered_slab(
        "T_BrassBallastStep", width=68.8, depth=46.8,
        z0=4.1, z1=6.2, radius=1.2, chamfer_top=0.35,
        center_y=CY, mat=mats["brass"], parent=r_brass,
    )
    # Crisp CNC central relief recess on top of internal brass ballast (gives realistic machined character!)
    apply_boolean(
        ballast,
        make_chamfered_slab("T_BallastRelief", 46.0, 24.0, 5.1, 7.0, 2.0, center_y=CY),
        "DIFFERENCE",
    )
    for idx, (sx, sy) in enumerate(screw_xy):
        # Corner PCB standoffs rising to Z = 7.3 mm (exact PCB bottom datum)
        make_cylinder(
            f"T_BrassBoss_{idx}", diameter=5.2, length=3.2, axis="Z",
            loc_xyz=(sx, sy, 4.1 + 1.6), segs=24, bevel=0.16, mat=mats["brass"], parent=r_brass,
        )
        apply_boolean(
            brass,
            make_cylinder(f"T_BrassHole_{idx}", 2.6, 8.0, "Z", (sx, sy, 3.0), segs=18),
            "DIFFERENCE",
        )
        apply_boolean(
            ballast,
            make_cylinder(f"T_BallastHole_{idx}", 2.6, 8.0, "Z", (sx, sy, 5.0), segs=18),
            "DIFFERENCE",
        )
    finalize_cad_shading(brass, 26.0)
    finalize_cad_shading(ballast, 26.0)
    rigs["brass"] = r_brass

    # --- 4.3 Coplanar Continuous Hollow 2.2 mm Smoky PC Diffuser Rim (76.8 x 56.8 mm, Z = 4.5..6.7 mm) ---
    r_diff = make_empty("T_Diffuser_Rig", t_root)
    diff = make_chamfered_slab(
        "T_DiffuserRim", width=W - 1.2, depth=D - 1.2,
        z0=Z_BRASS_TOP, z1=Z_DIFF_TOP, radius=max(0.6, CORNER_R - 0.5),
        chamfer_bot=0.16, chamfer_top=0.16,
        center_y=CY, mat=mats["diffuser"], parent=r_diff,
    )
    diff_hole = make_chamfered_slab(
        "T_DiffuserHoleCut", width=71.4, depth=51.4,
        z0=3.5, z1=8.0, radius=1.0, center_y=CY,
    )
    apply_boolean(diff, diff_hole, "DIFFERENCE")
    finalize_cad_shading(diff, 26.0)
    rigs["diffuser"] = r_diff
    rigs["diffuser_mesh"] = diff

    # --- 4.4 70.0 x 48.0 mm 4-Layer Emerald FR-4 Speakerless Single Modular Motherboard (Z = 7.3..8.9 mm) ---
    # Notice how clean and airy this board is with NO MAX98357A, NO 470 uF cap, and NO JST-PH!
    r_pcb = make_empty("T_Motherboard_Rig", t_root)
    PCB_W, PCB_D = 70.0, 48.0
    PCB_CY = 30.0  # Y in [6.0, 54.0] mm
    Z_PCB_BOT = 7.3
    Z_PCB_TOP = 8.9  # GCT USB4105 (H=3.16 mm) sits directly on Z=8.9 -> exact center at Z=10.5 mm!

    pcb = make_chamfered_slab(
        "T_MainPCB", width=PCB_W, depth=PCB_D,
        z0=Z_PCB_BOT, z1=Z_PCB_TOP, radius=1.4, chamfer_bot=0.10, chamfer_top=0.10,
        center_y=PCB_CY, mat=mats["pcb_green"], parent=r_pcb,
    )
    for idx, (sx, sy) in enumerate(screw_xy):
        apply_boolean(pcb, make_cylinder(f"T_PCBHole_{idx}", 2.7, 3.0, "Z", (sx, sy, 8.1), segs=18), "DIFFERENCE")
        ring = make_cylinder(
            f"T_PCBRing_{idx}", diameter=4.5, length=0.08, axis="Z",
            loc_xyz=(sx, sy, Z_PCB_TOP + 0.04), segs=20, mat=mats["gold"], parent=r_pcb,
        )
        apply_boolean(ring, make_cylinder(f"T_PCBRingCut_{idx}", 2.7, 0.5, "Z", (sx, sy, Z_PCB_TOP + 0.04), segs=18), "DIFFERENCE")
    finalize_cad_shading(pcb, 26.0)

    # Modular sub-block silkscreen dividers & copper differential bus traces (USB Hub/IO, MCU, Display, RGB)
    for (bx, by, bw, bd) in [
        (0.0, 38.2, 62.0, 0.35),     # Hub/IO vs MCU/Display sub-block divider
        (+10.8, 23.0, 0.35, 29.0),   # Power/RGB sub-block divider
        (-14.0, 48.5, 0.85, 9.0),    # Host USB-C differential bus
        (+14.0, 48.5, 0.85, 9.0),    # Hub Port 1 USB-C differential bus
        (0.0, 14.5, 0.85, 14.0),     # Hub Port 4 Pogo USB bus
        (-5.5, 24.5, 11.5, 1.3),     # QSPI bus ESP32 -> FH35C ZIF
        (+5.0, 38.2, 24.0, 0.85),    # 5V -> 3.3V buck rail bus
        (+22.5, 28.0, 0.80, 12.0),   # RGB RMT data line
    ]:
        tmat = mats["pcb_silk"] if (bw == 0.35 or bd == 0.35) else mats["pcb_trace"]
        make_box(f"T_Trace_{bx}_{by}", (bw, bd, 0.06), (bx, by, Z_PCB_TOP + 0.03), mat=tmat, parent=r_pcb)

    # Bench-only recovery pads (GND / EN / GPIO0) in gold ENIG (no external buttons!)
    for i, rx in enumerate((+15.0, +19.0, +23.0)):
        make_cylinder(
            f"T_BenchPad_{i}", diameter=1.6, length=0.08, axis="Z",
            loc_xyz=(rx, 15.0, Z_PCB_TOP + 0.04), segs=14, mat=mats["gold"], parent=r_pcb,
        )

    # 1) ESP32-S3-WROOM-1-N16R8 (25.5 x 18.0 x 3.1 mm, gold meander antenna facing -X Diffuser Rim!)
    esp_cx, esp_cy = -21.8, 28.0
    make_box(
        "IC_ESP32_BasePCB", (25.5, 18.0, 0.85),
        (esp_cx, esp_cy, Z_PCB_TOP + 0.44), bevel=0.10, mat=mats["esp_pcb"], parent=r_pcb,
    )
    make_box(
        "IC_ESP32_RFShield", (18.0, 17.6, 2.30),
        (esp_cx + 3.6, esp_cy, Z_PCB_TOP + 0.85 + 1.15), bevel=0.25, mat=mats["rf_shield"], parent=r_pcb,
    )
    make_box(
        "IC_ESP32_ShieldMark", (6.2, 10.5, 0.08),
        (esp_cx + 3.6, esp_cy, Z_PCB_TOP + 3.18), mat=mats["steel"], parent=r_pcb,
    )
    for k in range(5):
        make_box(
            f"IC_ESP32_Ant_{k}", (5.2, 1.4, 0.08),
            (esp_cx - 9.0, esp_cy - 6.0 + k * 3.0, Z_PCB_TOP + 0.88), mat=mats["gold"], parent=r_pcb,
        )

    # 2) Microchip USB2514B-AEZC (6x6 mm QFN-36) + 24 MHz crystal
    add_ic_package("IC_USB2514B", 6.0, 6.0, 0.90, 0.0, 43.2, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "QFN")
    make_box("XTAL_24MHz", (3.2, 2.5, 0.80), (+6.3, 43.2, Z_PCB_TOP + 0.42), bevel=0.12, mat=mats["rf_shield"], parent=r_pcb)

    # 3) Silicon Labs CP2102N (4x4 mm QFN-28) + 2x MMBT3904 auto-reset transistors
    add_ic_package("IC_CP2102N", 4.0, 4.0, 0.85, -14.0, 43.0, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "QFN")
    add_ic_package("Q_MMBT3904_1", 2.9, 1.3, 0.95, -21.5, 41.8, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "SOT")
    add_ic_package("Q_MMBT3904_2", 2.9, 1.3, 0.95, -21.5, 45.0, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "SOT")

    # 4) Display Rails & Power: TI LM27762DSSR, TI TPS562201 + 4x4 inductor, 2x TI TPS2553, TI TPS7A2033, 3x ST USBLC6
    add_ic_package("IC_LM27762", 3.0, 2.0, 0.80, -2.5, 31.5, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "QFN")
    add_ic_package("IC_TPS562201", 2.9, 1.6, 1.10, +15.5, 33.5, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")
    make_box("L_4x4_Buck", (4.0, 4.0, 2.1), (+22.5, 33.5, Z_PCB_TOP + 1.08), bevel=0.24, mat=mats["ic_ferrite"], parent=r_pcb)
    make_box("L_4x4_Caps", (4.2, 2.8, 0.5), (+22.5, 33.5, Z_PCB_TOP + 0.28), mat=mats["steel"], parent=r_pcb)
    add_ic_package("IC_TPS7A2033", 2.9, 1.6, 1.05, +15.5, 25.0, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")

    # Strictly 2x TI TPS2553 (Hub Port 1 + Dock Port 4 — zero audio TPS2553!)
    add_ic_package("IC_TPS2553_P1", 2.9, 1.6, 1.05, +21.5, 45.8, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")
    add_ic_package("IC_TPS2553_P4", 2.9, 1.6, 1.05, +5.5, 13.5, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")

    # 3x ST USBLC6-2SC6 ESD protection (Host, Port 1, Port 4)
    add_ic_package("IC_USBLC6_Host", 2.9, 1.6, 1.05, -14.0, 48.0, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "SOT")
    add_ic_package("IC_USBLC6_P1", 2.9, 1.6, 1.05, +14.0, 48.0, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "SOT")
    add_ic_package("IC_USBLC6_P4", 2.9, 1.6, 1.05, -5.5, 13.5, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "SOT")

    # TI SN74LV1T34 RGB Level Shifter + TI DRV5032 Hall Dock Sensor DIRECTLY behind left X = -16.5 mm magnet!
    add_ic_package("IC_SN74LV1T34", 2.9, 1.6, 1.05, +24.0, 23.5, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")
    add_ic_package("IC_DRV5032_Hall", 2.9, 1.3, 1.00, -MAG_X, 9.2, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")

    # 5) Hirose FH35C-45S-0.3SHW(50) 45-pin 0.3 mm ZIF Display Connector (centered directly under AMOLED FPC drop)
    make_box("CONN_FH35C_Body", (15.6, 3.8, 1.00), (+0.8, 21.8, Z_PCB_TOP + 0.52), bevel=0.10, mat=mats["zif_cream"], parent=r_pcb)
    make_box("CONN_FH35C_Latch", (15.2, 1.4, 0.35), (+0.8, 22.9, Z_PCB_TOP + 1.08), bevel=0.05, mat=mats["ic_epoxy"], parent=r_pcb)
    make_box("CONN_FH35C_Pins", (13.6, 0.9, 0.16), (+0.8, 19.6, Z_PCB_TOP + 0.10), mat=mats["gold"], parent=r_pcb)

    # 6) 6x SK6812MINI-E Perimeter RGB LEDs (3 cyan left clearing ESP32 antenna, 3 amber right)
    led_coords = [
        (-32.2, 15.0, mats["led_cyan"], 90),
        (-32.2, 42.0, mats["led_cyan"], 90),
        (-22.5, 51.2, mats["led_cyan"], 0),
        (+32.2, 16.0, mats["led_amber"], -90),
        (+32.2, 30.0, mats["led_amber"], -90),
        (+32.2, 44.0, mats["led_amber"], -90),
    ]
    for i, (lx, ly, lmat, lrot) in enumerate(led_coords):
        add_sk6812_led(f"T_SK6812_{i}", lx, ly, Z_PCB_TOP, lmat, mats, r_pcb, lrot)

    # 7) 2x Rear GCT USB4105 Stainless USB-C Receptacles (X = +/-14.0 mm, Z = 10.5 mm!)
    make_usbc_receptacle("T_USBC_Host", (-14.0, 53.9, TERM_USBC_Z), +1.0, mats, r_pcb)
    make_usbc_receptacle("T_USBC_Hub1", (+14.0, 53.9, TERM_USBC_Z), +1.0, mats, r_pcb)

    # 8) Front Mill-Max 829 4-Pin Spring Pogo Header (X = 0, Z = 14.8 mm) + Keyed 2x dia-6x3 N52 Magnets (X = +/-16.5 mm)
    make_box("T_PogoRiser", (14.0, 4.6, 5.9), (0.0, 6.2, Z_PCB_TOP + 2.95), bevel=0.16, mat=mats["insulator"], parent=r_pcb)
    make_box("T_PogoHeaderBody", (14.0, 4.4, 4.0), (0.0, 2.8, POGO_Z), bevel=0.16, mat=mats["insulator"], parent=r_pcb)
    pogo_tips = []
    for i, px in enumerate((-3.81, -1.27, +1.27, +3.81)):
        make_cylinder(f"T_PogoLeg_{i}", 0.65, 6.0, "Z", (px, 6.2, Z_PCB_TOP + 2.9), segs=12, mat=mats["gold"], parent=r_pcb)
        make_cylinder(f"T_PogoBarrel_{i}", 1.38, 2.4, "Y", (px, 0.55, POGO_Z), bevel=0.10, mat=mats["gold"], parent=r_pcb)
        tip = make_cylinder(f"T_PogoTip_{i}", 0.88, 1.65, "Y", (px, -0.45, POGO_Z), bevel=0.30, mat=mats["gold"], parent=r_pcb)
        pogo_tips.append(tip)

    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        mx = side_sign * MAG_X
        make_cylinder(
            f"T_Magnet_N52_{tag}", diameter=6.0, length=3.0, axis="Y",
            loc_xyz=(mx, 2.0, POGO_Z), segs=32, bevel=0.18, mat=mats["nickel"], parent=r_pcb,
        )

    # 9) Clean consolidated 0603 SMT passives
    passives = [
        (-8.0, 43.0, True, 0), (-8.0, 40.5, True, 0), (-5.5, 47.2, False, 90),
        (+4.8, 39.5, True, 0), (+7.8, 39.5, False, 0), (-14.0, 38.8, True, 90),
        (-7.0, 31.5, True, 0), (+2.0, 31.5, True, 90), (+6.5, 31.5, True, 90),
        (+15.5, 29.2, True, 0), (+19.5, 29.2, True, 0), (+23.5, 29.2, True, 0),
        (+15.5, 42.5, True, 0), (+19.5, 42.5, False, 0), (+0.0, 13.5, False, 0),
        (-10.0, 13.5, True, 0), (+10.0, 13.5, True, 0), (-3.5, 26.8, False, 90),
        (+0.5, 26.8, False, 90), (+4.5, 26.8, False, 90),
    ]
    for idx, (px, py, is_cap, rz) in enumerate(passives):
        add_0603_passive(f"T_0603_{idx}", px, py, Z_PCB_TOP, mats, r_pcb, is_cap=is_cap, rot_z=rz)

    rigs["pcb"] = r_pcb
    rigs["pogo_tips"] = pogo_tips

    # --- 4.5 CNC Bead-Blasted Matte-Black 6061-T6 Aluminum S1 Upper Shell (78 x 58 x 47 mm) ---
    # 20.0 mm vertical front dock wall, continuous 35.0 deg ramp, 19.44 mm flat top crown,
    # 6x iconic horizontal flank ribs, clean UNBROKEN rear wall with ONLY 2x USB-C cutouts!
    r_shell = make_empty("T_Shell_Rig", t_root)
    shell = make_chamfered_slab(
        "T_AluminumShell_S01", width=W, depth=D,
        z0=Z_DIFF_TOP, z1=TERM_H, radius=CORNER_R,
        chamfer_bot=0.35, chamfer_top=CNC_CHAMFER,
        center_y=CY, mat=mats["al_black"], parent=r_shell,
    )

    # Exact (Y, Z) 35.0 deg profile with crisp 0.40 mm CNC crease chamfers at front skirt & top crown
    ch_s = 0.40
    yz_profile = [
        (-2.0, Z_DIFF_TOP - 0.4),
        (D + 2.0, Z_DIFF_TOP - 0.4),
        (D + 2.0, TERM_H + 1.0),
        (TERM_SLOPE_RUN + ch_s, TERM_H),
        (TERM_SLOPE_RUN - ch_s * math.cos(TERM_SLOPE_RAD), TERM_H - ch_s * math.sin(TERM_SLOPE_RAD)),
        (ch_s * math.cos(TERM_SLOPE_RAD), TERM_SKIRT_Z + ch_s * math.sin(TERM_SLOPE_RAD)),
        (0.0, TERM_SKIRT_Z - 0.30),
        (-2.0, TERM_SKIRT_Z - 0.30),
    ]
    prof_solid = make_extruded_yz_profile("T_ProfClip", yz_profile, -(W * 0.5 + 2.0), +(W * 0.5 + 2.0))
    apply_boolean(shell, prof_solid, "INTERSECT")

    # Hollow 3-axis CNC internal cavity (2.4 mm walls -> 73.2 x 53.2 mm inner bay; 1.25 mm solid wall behind ribs!)
    yz_cavity = [
        (2.4, Z_DIFF_TOP - 1.5),
        (D - 2.4, Z_DIFF_TOP - 1.5),
        (D - 2.4, TERM_H - 2.5),
        (TERM_SLOPE_RUN + 1.8, TERM_H - 2.5),
        (2.4, 17.6),
    ]
    cav_solid = make_extruded_yz_profile("T_InnerCav", yz_cavity, -(W * 0.5 - 2.4), +(W * 0.5 - 2.4))
    apply_boolean(shell, cav_solid, "DIFFERENCE")

    # Crisp 0.50 mm 45-deg hairline CNC side chamfers along ±X edges of the 35.0 deg ramp
    cham = CNC_CHAMFER
    slope_mid_y = TERM_SLOPE_RUN * 0.5
    slope_mid_z = TERM_SKIRT_Z + TERM_RISE * 0.5
    bar_w = 4.0
    shift_out = (bar_w * 0.5 * math.sqrt(2.0)) - (cham / math.sqrt(2.0))
    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        edge_mid = Vector((side_sign * (W * 0.5), slope_mid_y, slope_mid_z))
        diag_dir = (Vector((side_sign, 0.0, 0.0)) + RAMP_NORMAL).normalized()
        bar_pos = edge_mid + diag_dir * shift_out
        rot_ramp = Euler((TERM_SLOPE_RAD, 0.0, 0.0), "XYZ").to_matrix()
        rot_45 = Euler((0.0, side_sign * math.radians(45.0), 0.0), "XYZ").to_matrix()
        cham_cut = make_box(
            f"RampCham_{tag}", (bar_w, TERM_SLOPE_LEN + 3.0, bar_w),
            (bar_pos.x, bar_pos.y, bar_pos.z), rot_euler=(rot_ramp @ rot_45).to_euler("XYZ"),
        )
        apply_boolean(shell, cham_cut, "DIFFERENCE")

    # Iconic 6x Precision-Milled Horizontal CNC Flank Ribs on both ±X flanks
    rib_z_levels = [13.5, 18.8, 23.8, 28.8, 33.8, 38.8]
    rib_h = 1.65
    rib_depth = 1.15
    y_back_lim = D - 5.0  # 53.0 mm
    for idx, rz in enumerate(rib_z_levels):
        if rz <= 19.2:
            y_front_lim = 5.5
        else:
            y_front_lim = ((rz + 0.9) - TERM_SKIRT_Z) / math.tan(TERM_SLOPE_RAD) + 4.6
        rib_len = y_back_lim - y_front_lim
        if rib_len < 12.0:
            continue
        rib_cy = 0.5 * (y_front_lim + y_back_lim)
        for side_sign, side_tag in ((-1.0, "L"), (+1.0, "R")):
            cutter = make_stadium_prism(
                f"S01_RibCut_{side_tag}_{idx}",
                width=rib_len, height=rib_h, depth=rib_depth * 2.0,
                axis="X", loc_xyz=(side_sign * (W * 0.5), rib_cy, rz), bevel=0.16,
            )
            apply_boolean(shell, cutter, "DIFFERENCE")

    # Front Dock 1.0 mm CNC alignment step (73.0 x 9.8 mm, Z = 9.5..19.3) + pogo window + magnet bores
    apply_boolean(shell, make_box("DockStepCut", (73.0, 2.0, 9.8), (0.0, 0.0, 14.4), bevel=0.20, bevel_segs=1), "DIFFERENCE")
    apply_boolean(shell, make_box("DockPogoWindow", (14.6, 6.0, 4.6), (0.0, 1.5, POGO_Z)), "DIFFERENCE")
    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        apply_boolean(shell, make_cylinder(f"DockMagHole_{tag}", 6.30, 6.0, "Y", (side_sign * MAG_X, 1.5, POGO_Z)), "DIFFERENCE")

    # Rear Wall (Y = +58.0 mm): CLEAN UNBROKEN WALL with ONLY 2x USB-C cutouts (X = +/-14.0 mm, Z = 10.5 mm)!
    for sx, tag in ((-14.0, "Host"), (+14.0, "Hub1")):
        apply_boolean(shell, make_stadium_prism(f"RearUSBC_{tag}", 9.6, 3.8, 6.0, "Y", (sx, D - 1.5, TERM_USBC_Z)), "DIFFERENCE")

    # Flush 52.16 x 39.32 mm CNC AMOLED pocket on 35.0 deg ramp + static FPC pass-through slot
    disp_y, disp_z = DISP_CENTER_Y, DISP_CENTER_Z
    disp_rot = Euler((TERM_SLOPE_RAD, 0.0, 0.0), "XYZ")
    pocket_center = Vector((0.0, disp_y, disp_z)) - RAMP_NORMAL * 0.10
    apply_boolean(
        shell,
        make_box("AMOLED_PocketCut", (52.16, 39.32, 1.50),
                 (pocket_center.x, pocket_center.y, pocket_center.z), rot_euler=disp_rot, bevel=0.14, bevel_segs=1),
        "DIFFERENCE",
    )
    fpc_hole_c = Vector((0.0, disp_y, disp_z)) - RAMP_NORMAL * 2.4 - RAMP_TANGENT * 14.2
    apply_boolean(
        shell,
        make_box("AMOLED_FPCSlotCut", (18.5, 4.8, 7.5),
                 (fpc_hole_c.x, fpc_hole_c.y, fpc_hole_c.z), rot_euler=disp_rot),
        "DIFFERENCE",
    )
    finalize_cad_shading(shell, 24.0)
    rigs["shell"] = r_shell

    # --- 4.6 2.41" BOE B024JMV-N50-6DP0 Bare AMOLED + Short Copper Static 45-Pin FPC Tail ---
    r_bare = make_empty("T_BareAMOLED_Rig", t_root)
    bare_pos = Vector((0.0, disp_y, disp_z)) - RAMP_NORMAL * 0.88
    make_box(
        "BOE_BareAMOLED", (GLASS_W - 0.8, GLASS_H - 0.8, 0.90),
        (bare_pos.x, bare_pos.y, bare_pos.z), rot_euler=disp_rot, bevel=0.06,
        mat=mats["bare_amoled"], parent=r_bare,
    )
    chin_dir = -RAMP_TANGENT
    cof_pos = bare_pos + chin_dir * (GLASS_H * 0.5 - 2.6) + RAMP_NORMAL * 0.48
    make_box("BOE_DriverCOF", (22.0, 2.6, 0.25), (cof_pos.x, cof_pos.y, cof_pos.z), rot_euler=disp_rot, mat=mats["rf_shield"], parent=r_bare)

    # Short ~18 mm static copper Kapton FPC folding smoothly straight into FH35C ZIF!
    fpc_start = bare_pos + chin_dir * (GLASS_H * 0.5 - 1.8) - RAMP_NORMAL * 0.45
    bm = bmesh.new()
    fpc_w = 15.0 * MM
    fpc_th = 0.22 * MM
    path_pts = []
    for k in range(13):
        t = k / 12.0
        p = (
            fpc_start
            + chin_dir * (1.8 * math.sin(t * math.pi * 0.65))
            + Vector((0.0, +7.2 * (t ** 1.35), -13.5 * (t ** 1.10)))
        )
        path_pts.append(p)
    rings = []
    for idx, p in enumerate(path_pts):
        tang = (path_pts[idx + 1] - p).normalized() if idx < len(path_pts) - 1 else (p - path_pts[idx - 1]).normalized()
        nrm = tang.cross(Vector((1.0, 0.0, 0.0))).normalized()
        c = p * MM
        v0 = bm.verts.new(c + Vector((-fpc_w * 0.5, 0.0, 0.0)) - nrm * (fpc_th * 0.5))
        v1 = bm.verts.new(c + Vector((+fpc_w * 0.5, 0.0, 0.0)) - nrm * (fpc_th * 0.5))
        v2 = bm.verts.new(c + Vector((+fpc_w * 0.5, 0.0, 0.0)) + nrm * (fpc_th * 0.5))
        v3 = bm.verts.new(c + Vector((-fpc_w * 0.5, 0.0, 0.0)) + nrm * (fpc_th * 0.5))
        rings.append((v0, v1, v2, v3))
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for j in range(4):
            nj = (j + 1) % 4
            bm.faces.new((a[j], a[nj], b[nj], b[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_fpc = bpy.data.meshes.new("BOE_StaticFPC_Tail")
    bm.to_mesh(m_fpc)
    bm.free()
    o_fpc = bpy.data.objects.new("BOE_StaticFPC_Tail", m_fpc)
    o_fpc.data.materials.append(mats["kapton_fpc"])
    finalize_cad_shading(o_fpc, 38.0)
    link_obj(o_fpc, r_bare)
    tip_p = path_pts[-1]
    make_box("BOE_FPC_GoldFingers", (14.2, 0.45, 2.0), (tip_p.x, tip_p.y, tip_p.z - 0.5), mat=mats["gold"], parent=r_bare)
    rigs["bare_amoled"] = r_bare

    # --- 4.7 Black VHB Perimeter Display Mounting Gasket ---
    r_vhb = make_empty("T_VHB_Gasket_Rig", t_root)
    vhb_pos = Vector((0.0, disp_y, disp_z)) - RAMP_NORMAL * 0.54
    vhb = make_box("AMOLED_VHB_Gasket", (GLASS_W + 0.2, GLASS_H + 0.2, 0.30),
                   (vhb_pos.x, vhb_pos.y, vhb_pos.z), rot_euler=disp_rot,
                   mat=mats["vhb_gasket"], parent=r_vhb)
    apply_boolean(
        vhb,
        make_box("VHB_InnerCut", (ACTIVE_W - 1.5, ACTIVE_H - 1.5, 2.0),
                 (vhb_pos.x, vhb_pos.y, vhb_pos.z), rot_euler=disp_rot),
        "DIFFERENCE",
    )
    finalize_cad_shading(vhb, 26.0)
    rigs["vhb"] = r_vhb

    # --- 4.8 Flush Pure-#000000 Optical Cover Glass + Active Glowing 2.41" OLED ---
    r_glass = make_empty("T_CoverGlass_Rig", t_root)
    glass_pos = Vector((0.0, disp_y, disp_z)) - RAMP_NORMAL * 0.25
    make_box(
        "AMOLED_CoverGlass", (GLASS_W, GLASS_H, 0.50),
        (glass_pos.x, glass_pos.y, glass_pos.z), rot_euler=disp_rot,
        bevel=0.07, bevel_segs=2, mat=mats["glass"], parent=r_glass,
    )
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw_a, hh_a = ACTIVE_W * 0.5 * MM, ACTIVE_H * 0.5 * MM
    vs = [bm.verts.new((-hw_a, -hh_a, 0.0)), bm.verts.new((+hw_a, -hh_a, 0.0)),
          bm.verts.new((+hw_a, +hh_a, 0.0)), bm.verts.new((-hw_a, +hh_a, 0.0))]
    f = bm.faces.new(vs)
    for lp, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    smesh = bpy.data.meshes.new("AMOLED_ActiveScreen")
    bm.to_mesh(smesh)
    bm.free()
    sobj = bpy.data.objects.new("AMOLED_ActiveScreen", smesh)
    spos = Vector((0.0, disp_y, disp_z)) + RAMP_NORMAL * 0.04
    sobj.location = (spos.x * MM, spos.y * MM, spos.z * MM)
    sobj.rotation_euler = disp_rot
    sobj.data.materials.append(mats["amoled"])
    link_obj(sobj, r_glass)
    rigs["cover_glass"] = r_glass

    rigs["disp_center"] = Vector((0.0, disp_y, disp_z))
    rigs["screw_xy"] = screw_xy
    rigs["root"] = t_root
    return rigs


# ---------------------------------------------------------------------------
# 5. Build ADR-0010 2x1 Smooth-Top OwO Pad (78.0 x 40.0 x 20.0 mm)
#    Coplanar Z=1.0..4.5 brass + Coplanar Z=4.5..6.7 Diffuser Rim + 72x34.5 PCB
# ---------------------------------------------------------------------------

def make_xda_keycap(name, loc_xyz, mat, parent):
    bm = bmesh.new()
    base_w, top_w, h = 18.1, 14.3, 8.58
    levels = [(0.0, base_w, 1.5), (1.4, 17.8, 1.6), (4.8, 16.5, 1.9), (7.5, 15.1, 2.2), (h, top_w, 2.4)]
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

    prev_ring = rings[-1]
    for scale_f, z_dip in [(0.86, -0.14), (0.65, -0.34), (0.40, -0.50), (0.18, -0.58)]:
        pts = add_rounded_rect_loop(top_w * scale_f, top_w * scale_f, 2.4 * scale_f, segments=6)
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
    return link_obj(obj, parent)


def make_ttc_silent_bluish_white_switch(name, x_mm, y_mm, z_plate_top, mats, parent):
    """TTC Silent Bluish White V2 5-pin MX quiet tactile switch (translucent top + bluish-white stem)."""
    sw = make_empty(name, parent)
    sw.location = (x_mm * MM, y_mm * MM, z_plate_top * MM)

    make_box(f"{name}_BotBody", (13.8, 13.8, 5.0), (0.0, 0.0, -2.5), bevel=0.35, mat=mats["ttc_bottom"], parent=sw)
    make_box(f"{name}_Flange", (15.6, 15.6, 0.9), (0.0, 0.0, 0.45), bevel=0.18, mat=mats["ttc_clear_top"], parent=sw)

    bm = bmesh.new()
    r0 = add_rounded_rect_loop(14.0, 14.0, 0.8, segments=4)
    r1 = add_rounded_rect_loop(10.6, 10.6, 0.8, segments=4)
    v0 = [bm.verts.new((x * MM, y * MM, 0.9 * MM)) for (x, y) in r0]
    v1 = [bm.verts.new((x * MM, y * MM, 6.4 * MM)) for (x, y) in r1]
    n = len(v0)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((v0[i], v0[ni], v1[ni], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    tm = bpy.data.meshes.new(f"{name}_ClearTop")
    bm.to_mesh(tm)
    bm.free()
    to = bpy.data.objects.new(f"{name}_ClearTop", tm)
    to.data.materials.append(mats["ttc_clear_top"])
    finalize_cad_shading(to, 28.0)
    link_obj(to, sw)

    make_box(f"{name}_StemBase", (7.2, 5.6, 3.6), (0.0, 0.0, 5.2), bevel=0.22, mat=mats["ttc_bluish_stem"], parent=sw)
    make_box(f"{name}_CrossX", (4.1, 1.25, 3.8), (0.0, 0.0, 8.2), bevel=0.10, mat=mats["ttc_bluish_stem"], parent=sw)
    make_box(f"{name}_CrossY", (1.25, 4.1, 3.8), (0.0, 0.0, 8.2), bevel=0.10, mat=mats["ttc_bluish_stem"], parent=sw)
    make_cylinder(f"{name}_CenterPin", 3.9, 3.2, "Z", (0.0, 0.0, -6.5), segs=18, mat=mats["ttc_bottom"], parent=sw)
    for sx in (-5.08, +5.08):
        make_cylinder(f"{name}_StabPin_{sx}", 1.65, 2.8, "Z", (sx, 0.0, -6.3), segs=12, mat=mats["ttc_bottom"], parent=sw)
    make_box(f"{name}_GoldPin1", (0.9, 0.35, 3.3), (-3.81, +2.54, -6.5), mat=mats["gold"], parent=sw)
    make_box(f"{name}_GoldPin2", (0.9, 0.35, 3.3), (+2.54, +5.08, -6.5), mat=mats["gold"], parent=sw)
    return sw


def build_owo_pad_rigs(mats):
    p_root = make_empty("Pad_S01_MasterRoot")
    W, D, CY = PAD_W, PAD_D, PAD_CY  # 78.0, 40.0, -20.0 mm
    rigs = {}

    # 4x M2.0x6 corner screws cleanly inside 72.0 x 34.5 mm PCB & clearing 13 mm rear bay + key well
    screw_xy = [(-33.0, -33.2), (+33.0, -33.2), (-33.0, -13.0), (+33.0, -13.0)]

    # --- 5.0 4x M2x6 Stainless Torx Countersunk Base Screws ---
    r_screws = make_empty("P_Screws_Rig", p_root)
    for idx, (sx, sy) in enumerate(screw_xy):
        make_torx_screw(
            f"P_BaseScrew_{idx}", head_d=3.8, shank_d=2.0, length=6.0,
            loc_xyz=(sx, sy, 1.0), mat=mats["steel"], parent=r_screws,
        )
    rigs["screws"] = r_screws

    # --- 5.1 Recessed Silicone Foot Pad (70.0 x 32.0 mm, Z = 0.0..1.45 mm, 1.0 mm desk gap) ---
    r_foot = make_empty("P_Foot_Rig", p_root)
    make_chamfered_slab(
        "P_SiliconeFoot", width=70.0, depth=32.0,
        z0=0.0, z1=1.45, radius=1.2, chamfer_bot=0.22,
        center_y=CY, mat=mats["silicone"], parent=r_foot,
    )
    rigs["foot"] = r_foot

    # --- 5.2 Coplanar 3.5 mm C36000 Satin-Brass Base (78 x 40 mm, Z = 1.0..4.5 mm) ---
    r_brass = make_empty("P_BrassBase_Rig", p_root)
    p_brass = make_chamfered_slab(
        "P_BrassBase", width=W, depth=D,
        z0=Z_FOOT_TOP, z1=Z_BRASS_TOP, radius=CORNER_R, chamfer_bot=0.70, chamfer_top=0.42,
        center_y=CY, mat=mats["brass"], parent=r_brass,
    )
    apply_boolean(p_brass, make_chamfered_slab("P_BrassPocket", 72.4, 34.5, 3.70, 5.5, 1.0, center_y=CY), "DIFFERENCE")
    apply_boolean(p_brass, make_chamfered_slab("P_BrassFootRecess", 70.4, 32.4, 0.5, 1.50, 1.2, center_y=CY), "DIFFERENCE")
    for idx, (sx, sy) in enumerate(screw_xy):
        make_cylinder(f"P_BrassBoss_{idx}", 4.2, 3.1, "Z", (sx, sy, 3.70 + 1.55), segs=20, bevel=0.14, mat=mats["brass"], parent=r_brass)
        apply_boolean(p_brass, make_cylinder(f"P_BrassHole_{idx}", 2.2, 6.0, "Z", (sx, sy, 3.0), segs=16), "DIFFERENCE")
    finalize_cad_shading(p_brass, 26.0)
    rigs["brass"] = r_brass

    # --- 5.3 Coplanar Hollow 2.2 mm Smoky PC Diffuser Rim (76.8 x 38.8 mm, Z = 4.5..6.7 mm) ---
    r_diff = make_empty("P_Diffuser_Rig", p_root)
    p_diff = make_chamfered_slab(
        "P_DiffuserRim", width=W - 1.2, depth=D - 1.2,
        z0=Z_BRASS_TOP, z1=Z_DIFF_TOP, radius=max(0.6, CORNER_R - 0.5),
        chamfer_bot=0.16, chamfer_top=0.16,
        center_y=CY, mat=mats["diffuser"], parent=r_diff,
    )
    apply_boolean(p_diff, make_chamfered_slab("P_DiffCut", 71.6, 33.6, 3.5, 8.0, 1.0, center_y=CY), "DIFFERENCE")
    finalize_cad_shading(p_diff, 26.0)
    rigs["diffuser"] = r_diff
    rigs["diffuser_mesh"] = p_diff

    # --- 5.4 OwO Pad 72.0 x 34.5 mm 4-Layer Emerald FR-4 PCB (Y in [-36.5, -2.0], Z = 6.80..8.40 mm) ---
    r_pcb = make_empty("P_PCB_Rig", p_root)
    Z_PBOT, Z_PTOP = 6.80, 8.40
    PCB_CY = -19.25
    p_pcb = make_chamfered_slab(
        "P_MainPCB", width=72.0, depth=34.5,
        z0=Z_PBOT, z1=Z_PTOP, radius=1.2, chamfer_bot=0.10, chamfer_top=0.10,
        center_y=PCB_CY, mat=mats["pcb_green"], parent=r_pcb,
    )
    for idx, (sx, sy) in enumerate(screw_xy):
        apply_boolean(p_pcb, make_cylinder(f"P_PCBHole_{idx}", 2.3, 3.0, "Z", (sx, sy, 7.6), segs=16), "DIFFERENCE")
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        apply_boolean(p_pcb, make_cylinder(f"P_SwHole_{i}", 4.0, 3.0, "Z", (kx, Y_KEYS, 7.6), segs=18), "DIFFERENCE")
    finalize_cad_shading(p_pcb, 26.0)

    # Copper traces & silkscreen separating 13.0 mm rear bay from 3x Kailh switch matrix
    for (bx, by, bw, bd) in [
        (0.0, -13.2, 64.0, 0.35),
        (-15.5, -7.8, 22.0, 0.70),
        (+12.0, -7.2, 24.0, 0.70),
        (0.0, -31.0, 54.0, 0.70),
    ]:
        tmat = mats["pcb_silk"] if bd == 0.35 else mats["pcb_trace"]
        make_box(f"P_Trace_{bx}_{by}", (bw, bd, 0.06), (bx, by, Z_PTOP + 0.03), mat=tmat, parent=r_pcb)

    # RP2040 + 12 MHz xtal + GD25Q16E (right-rear bay)
    add_ic_package("IC_RP2040", 7.0, 7.0, 0.90, +12.0, -10.0, Z_PTOP, mats["ic_epoxy"], mats, r_pcb, "QFN")
    make_box("P_XTAL_12MHz", (3.2, 2.5, 0.75), (+4.5, -10.5, Z_PTOP + 0.40), bevel=0.10, mat=mats["rf_shield"], parent=r_pcb)
    add_ic_package("IC_GD25Q16E", 5.0, 6.0, 1.45, +24.0, -10.5, Z_PTOP, mats["ic_epoxy"], mats, r_pcb, "SOP")

    # Left-rear bay: TPS2116 + TS3USB221A + 2x USBLC6
    add_ic_package("IC_TPS2116", 2.4, 1.8, 0.65, -10.2, -10.2, Z_PTOP, mats["ic_power"], mats, r_pcb, "QFN")
    add_ic_package("IC_TS3USB221A", 2.6, 1.8, 0.60, -15.5, -10.2, Z_PTOP, mats["ic_power"], mats, r_pcb, "QFN")
    add_ic_package("IC_P_USBLC6_C", 2.9, 1.6, 1.00, -26.0, -10.8, Z_PTOP, mats["ic_epoxy"], mats, r_pcb, "SOT")
    add_ic_package("IC_P_USBLC6_P", 2.9, 1.6, 1.00, -4.5, -9.8, Z_PTOP, mats["ic_epoxy"], mats, r_pcb, "SOT")

    # Right wing: TPS7A2033 + SN74LV1T34
    add_ic_package("IC_P_TPS7A2033", 2.9, 1.6, 1.00, +32.0, -19.5, Z_PTOP, mats["ic_power"], mats, r_pcb, "SOT")
    add_ic_package("IC_P_SN74LV1T34", 2.9, 1.6, 1.00, +32.0, -25.0, Z_PTOP, mats["ic_power"], mats, r_pcb, "SOT")

    # 3x Underside Kailh CPG151101S11 5-Pin MX Hot-Swap Sockets
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        make_box(
            f"Kailh_Body_{i}", (10.5, 4.6, 1.85), (kx - 0.6, Y_KEYS + 3.6, Z_PBOT - 0.925),
            rot_euler=(0.0, 0.0, math.radians(15.0)), bevel=0.35, mat=mats["kailh_socket"], parent=r_pcb,
        )
        make_box(f"Kailh_PadL_{i}", (2.4, 2.2, 0.65), (kx - 6.0, Y_KEYS + 2.2, Z_PBOT - 0.32), mat=mats["gold"], parent=r_pcb)
        make_box(f"Kailh_PadR_{i}", (2.4, 2.2, 0.65), (kx + 4.8, Y_KEYS + 5.0, Z_PBOT - 0.32), mat=mats["gold"], parent=r_pcb)

    # 6x SK6812MINI-E LEDs (3 south-facing per-key + 3 front perimeter underglow)
    for i, (kx, lmat) in enumerate([(-KEY_PITCH, mats["led_cyan"]), (0.0, mats["led_cyan"]), (+KEY_PITCH, mats["led_amber"])]):
        add_sk6812_led(f"P_KeyLED_{i}", kx, Y_KEYS - 5.0, Z_PTOP, lmat, mats, r_pcb, 0)
    for i, (lx, ly, lmat) in enumerate([(-26.0, -34.0, mats["led_cyan"]), (0.0, -34.0, mats["led_cyan"]), (+26.0, -34.0, mats["led_amber"])]):
        add_sk6812_led(f"P_RimLED_{i}", lx, ly, Z_PTOP, lmat, mats, r_pcb, 0)

    # Standalone Rear GCT USB4105 USB-C (X = -26.0 mm, Z = 10.0 mm)
    make_usbc_receptacle("P_USBC_Standalone", (PAD_USBC_X, -4.15, PAD_USBC_Z), +1.0, mats, r_pcb)

    # Flush Gold Mill-Max 399 4-Pin Target Strip (X = 0, Z = 14.8 mm) + Keyed 2x dia-6x3 N52 Magnets (X = +/-16.5 mm)
    make_box("P_TargetRiser", (11.0, 3.2, 6.4), (0.0, -3.6, Z_PTOP + 3.2), bevel=0.14, mat=mats["insulator"], parent=r_pcb)
    make_box("P_TargetCarrier", (11.0, 2.0, 3.6), (0.0, -1.0, POGO_Z), bevel=0.14, mat=mats["insulator"], parent=r_pcb)
    for i, px in enumerate((-3.81, -1.27, +1.27, +3.81)):
        make_cylinder(f"P_TargetGold_{i}", 1.75, 0.70, "Y", (px, -0.10, POGO_Z), segs=20, bevel=0.06, mat=mats["gold"], parent=r_pcb)
    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        make_cylinder(
            f"P_Magnet_N52_{tag}", diameter=6.0, length=3.0, axis="Y",
            loc_xyz=(side_sign * MAG_X, -2.0, POGO_Z), segs=32, bevel=0.16, mat=mats["nickel"], parent=r_pcb,
        )

    for idx, (px, py, is_cap) in enumerate([
        (-20.0, -10.5, True), (-7.0, -7.2, True), (+1.0, -10.5, False),
        (+18.5, -10.5, True), (+29.5, -10.5, True), (+29.5, -7.5, False),
        (-30.5, -22.5, True), (-10.0, -32.0, False), (+10.0, -32.0, False),
    ]):
        add_0603_passive(f"P_0603_{idx}", px, py, Z_PTOP, mats, r_pcb, is_cap=is_cap)
    rigs["pcb"] = r_pcb

    # --- 5.5 Rear-Cleared 1.5 mm Matte-Black FR-4 Switch Plate + 3.5 mm Poron Plate Foam ---
    r_plate = make_empty("P_Plate_Rig", p_root)
    PLATE_D = 24.4
    PLATE_CY = -23.2
    p_plate = make_chamfered_slab(
        "P_SwitchPlate_FR4", width=71.6, depth=PLATE_D,
        z0=11.90, z1=13.40, radius=1.2, chamfer_top=0.10,
        center_y=PLATE_CY, mat=mats["fr4_black"], parent=r_plate,
    )
    p_foam = make_chamfered_slab(
        "P_PoronFoam", width=64.0, depth=20.0,
        z0=8.50, z1=11.80, radius=1.0,
        center_y=Y_KEYS, mat=mats["poron"], parent=r_plate,
    )
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        apply_boolean(p_plate, make_box(f"PlateCut_{i}", (14.0, 14.0, 4.0), (kx, Y_KEYS, 12.65)), "DIFFERENCE")
        apply_boolean(p_foam, make_box(f"FoamCut_{i}", (14.4, 14.4, 5.0), (kx, Y_KEYS, 10.15)), "DIFFERENCE")
    finalize_cad_shading(p_plate, 26.0)
    finalize_cad_shading(p_foam, 26.0)
    for idx, (sx, sy) in enumerate(screw_xy):
        make_cylinder(f"PlateRing_{idx}", 3.8, 0.12, "Z", (sx, sy, 13.46), segs=18, mat=mats["gold"], parent=r_plate)
    rigs["plate"] = r_plate

    # --- 5.6 3x TTC Silent Bluish White V2 Switches ---
    r_sw = make_empty("P_Switches_Rig", p_root)
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        make_ttc_silent_bluish_white_switch(f"TTC_Switch_{i}", kx, Y_KEYS, 13.40, mats, r_sw)
    rigs["switches"] = r_sw

    # --- 5.7 Hollow 78.0 x 40.0 x 20.0 mm Smooth-Top 2x1 CNC Matte-Black 6061 Aluminum Shell ---
    r_shell = make_empty("P_Shell_Rig", p_root)
    p_shell = make_chamfered_slab(
        "P_AluminumShell", width=W, depth=D,
        z0=Z_DIFF_TOP, z1=PAD_H, radius=CORNER_R, chamfer_bot=0.30, chamfer_top=CNC_CHAMFER,
        center_y=CY, mat=mats["al_black"], parent=r_shell,
    )
    apply_boolean(p_shell, make_chamfered_slab("P_InnerCav", 74.0, 36.0, 5.5, 17.8, 1.0, center_y=CY), "DIFFERENCE")
    apply_boolean(p_shell, make_box("P_KeyWellCut", (58.50, 19.00, 8.0), (0.0, Y_KEYS, 19.0), bevel=0.35, bevel_segs=2), "DIFFERENCE")
    apply_boolean(p_shell, make_box("P_TargetCut", (11.6, 4.0, 4.0), (0.0, -0.5, POGO_Z)), "DIFFERENCE")
    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        apply_boolean(p_shell, make_cylinder(f"P_MagHole_{tag}", 6.20, 4.5, "Y", (side_sign * MAG_X, -1.2, POGO_Z)), "DIFFERENCE")
    apply_boolean(p_shell, make_stadium_prism("P_USBCCut", 9.6, 3.6, 5.0, "Y", (PAD_USBC_X, -1.0, PAD_USBC_Z)), "DIFFERENCE")
    finalize_cad_shading(p_shell, 26.0)
    rigs["shell"] = r_shell

    # --- 5.8 3x Sculpted Blank Matte-Black XDA PBT Keycaps (Z = 19.62..28.20 mm) ---
    r_caps = make_empty("P_Keycaps_Rig", p_root)
    key_base_z = KEY_TOP_Z - 8.58
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        make_xda_keycap(f"P_Keycap_{i}", (kx, Y_KEYS, key_base_z), mats["pbt"], r_caps)
    rigs["keycaps"] = r_caps
    rigs["screw_xy"] = screw_xy
    rigs["root"] = p_root
    return rigs


# ---------------------------------------------------------------------------
# 6. Thin Brass & Cyan Dashed Explosion Guide Rods Builder
# ---------------------------------------------------------------------------

def make_dashed_guide_rod(name, p0_mm, p1_mm, diam_mm, dash_mm, gap_mm, mat, parent):
    v0 = Vector(p0_mm)
    v1 = Vector(p1_mm)
    delta = v1 - v0
    total_len = delta.length
    if total_len < 1.0:
        return None
    u = delta / total_len
    rot_q = Vector((0.0, 0.0, 1.0)).rotation_difference(u)
    rot_e = rot_q.to_euler("XYZ")

    bm = bmesh.new()
    step = dash_mm + gap_mm
    dist = 0.0
    while dist < total_len:
        seg_len = min(dash_mm, total_len - dist)
        if seg_len < 0.4:
            break
        mid = v0 + u * (dist + seg_len * 0.5)
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=10,
            radius1=diam_mm * 0.5 * MM, radius2=diam_mm * 0.5 * MM, depth=seg_len * MM,
        )
        m_rot = rot_e.to_matrix().to_4x4()
        m_tr = Matrix.Translation((mid.x * MM, mid.y * MM, mid.z * MM))
        bmesh.ops.transform(bm, matrix=m_tr @ m_rot, verts=ret["verts"])
        dist += step

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    return link_obj(obj, parent)


def clear_guides(guide_root):
    for child in list(guide_root.children):
        mesh = child.data
        bpy.data.objects.remove(child, do_unlink=True)
        if mesh and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


# ---------------------------------------------------------------------------
# 7. Technical Dark-Graphite Studio Environment, Glare-Controlled Lighting & Cycles
# ---------------------------------------------------------------------------

def build_studio_floor(mats):
    env = make_empty("Studio_Environment")
    bm = bmesh.new()
    s = 2.6
    v0 = bm.verts.new((-s, -s, 0.0))
    v1 = bm.verts.new((+s, -s, 0.0))
    v2 = bm.verts.new((+s, +s, 0.0))
    v3 = bm.verts.new((-s, +s, 0.0))
    bm.faces.new((v0, v1, v2, v3))
    mesh = bpy.data.meshes.new("StudioFloor_Plane")
    bm.to_mesh(mesh)
    bm.free()
    floor = bpy.data.objects.new("StudioFloor_Plane", mesh)
    floor.data.materials.append(mats["studio_floor"])
    link_obj(floor, env)
    return floor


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


def setup_engineering_studio_lighting(scene):
    world = bpy.data.worlds.new("ADR0010_S01_BlowoutStudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.005, 0.006, 0.009, 1.0)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (0.014, 0.018, 0.025, 1.0)
    bg.inputs["Strength"].default_value = 0.24
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Glare-controlled studio softboxes kept STRICTLY off the (+X, +Y, +Z) mirror reflection cone
    # of horizontal surfaces: deep obsidian matte-black aluminum crowns, rich champagne satin brass,
    # brushed silver ESP32 shield, crisp 6x flank ribs, and vivid emerald PCBs!
    add_area_light(
        "Key_FrontLeft", loc_mm=(-470.0, -290.0, 340.0), target_mm=(0.0, 8.0, 58.0),
        energy=2.45, size_x_mm=480.0, size_y_mm=340.0, color=(0.93, 0.96, 1.00), spread_deg=78.0,
    )
    # Soft fill canopy shifted toward -X side (off the horizontal mirror-reflection axis!)
    add_area_light(
        "Top_OverheadCanopy", loc_mm=(-360.0, 120.0, 620.0), target_mm=(0.0, 8.0, 58.0),
        energy=0.45, size_x_mm=560.0, size_y_mm=440.0, color=(0.98, 0.98, 1.00), spread_deg=85.0,
    )
    # Low-angle lateral warm rim (sculpts right edges & brass chamfers WITHOUT glaring off top faces!)
    add_area_light(
        "Rim_WarmRightEdge", loc_mm=(560.0, 85.0, 118.0), target_mm=(0.0, 12.0, 48.0),
        energy=1.35, size_x_mm=320.0, size_y_mm=200.0, color=(1.00, 0.80, 0.56), spread_deg=54.0,
    )
    # Gentle low front-right fill card (illuminates underside Kailh sockets & front dock pogo details)
    add_area_light(
        "Fill_FrontRight", loc_mm=(340.0, -370.0, 125.0), target_mm=(0.0, 0.0, 46.0),
        energy=1.05, size_x_mm=380.0, size_y_mm=220.0, color=(0.92, 0.96, 1.00), spread_deg=88.0,
    )
    # Subtle left-rear rim for Shot 4 (rear-left 3/4 view of OwO Pad rear bay & keycaps)
    add_area_light(
        "Rim_BackLeft", loc_mm=(-420.0, 340.0, 195.0), target_mm=(0.0, -10.0, 60.0),
        energy=1.15, size_x_mm=340.0, size_y_mm=220.0, color=(0.92, 0.96, 1.00), spread_deg=68.0,
    )


def configure_cycles_metal(scene, samples=64, width=1280, height=720, exposure=-0.20):
    scene.render.engine = "CYCLES"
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
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8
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
    for look in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Punchy"):
        try:
            scene.view_settings.look = look
            print(f"[Color] AgX look = '{look}'")
            break
        except TypeError:
            continue
    scene.view_settings.exposure = exposure


def create_camera(scene):
    cdata = bpy.data.cameras.new("BlowoutCam")
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.005
    cdata.clip_end = 25.0
    cam = bpy.data.objects.new("BlowoutCam", cdata)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def aim_camera(cam, loc_mm, target_mm, lens_mm=65.0, use_dof=False, fstop=11.0):
    cam.location = Vector((loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM))
    target = Vector((target_mm[0] * MM, target_mm[1] * MM, target_mm[2] * MM))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens_mm
    cam.data.dof.use_dof = use_dof
    if use_dof:
        cam.data.dof.focus_distance = direction.length
        cam.data.dof.aperture_fstop = fstop


# ---------------------------------------------------------------------------
# 8. Rig State Helpers & Visibility Control
# ---------------------------------------------------------------------------

def set_hierarchy_visible(obj, visible):
    obj.hide_render = not visible
    obj.hide_viewport = not visible
    for ch in obj.children:
        set_hierarchy_visible(ch, visible)


def reset_all_rigs(t_rigs, p_rigs, floor_obj, guide_root, mats):
    clear_guides(guide_root)
    floor_obj.location = (0.0, 0.0, 0.0)
    t_rigs["root"].location = (0.0, 0.0, 0.0)
    p_rigs["root"].location = (0.0, 0.0, 0.0)
    p_rigs["root"].rotation_euler = (0.0, 0.0, 0.0)

    for k in ("screws", "foot", "brass", "diffuser", "pcb", "shell", "bare_amoled", "vhb", "cover_glass"):
        t_rigs[k].location = (0.0, 0.0, 0.0)
        set_hierarchy_visible(t_rigs[k], True)
    for k in ("screws", "foot", "brass", "diffuser", "pcb", "plate", "switches", "shell", "keycaps"):
        p_rigs[k].location = (0.0, 0.0, 0.0)
        set_hierarchy_visible(p_rigs[k], True)

    for tip in t_rigs["pogo_tips"]:
        tip.location.y = -0.45 * MM

    t_rigs["diffuser_mesh"].data.materials[0] = mats["diffuser"]
    p_rigs["diffuser_mesh"].data.materials[0] = mats["diffuser"]


def set_dz(rig, dz_mm):
    rig.location = (0.0, 0.0, dz_mm * MM)


def set_offset(rig, vec_mm):
    rig.location = (vec_mm[0] * MM, vec_mm[1] * MM, vec_mm[2] * MM)


# ---------------------------------------------------------------------------
# 9. Main Orchestrator — Render All 5 ADR-0010 Speakerless Studio Blowouts
# ---------------------------------------------------------------------------

def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    samples = 64
    only = None
    for i, a in enumerate(argv):
        if a == "--samples" and i + 1 < len(argv):
            samples = int(argv[i + 1])
        elif a == "--only" and i + 1 < len(argv):
            only = set(argv[i + 1].split(","))
    return samples, only


def main():
    samples, only = parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    tex_path = os.path.join(TMP_DIR, "amoled_s01_1200x900.png")
    generate_amoled_texture(tex_path)
    mats = create_materials(tex_path)

    floor_obj = build_studio_floor(mats)
    t_rigs = build_terminal_rigs(mats)
    p_rigs = build_owo_pad_rigs(mats)
    guide_root = make_empty("Explosion_GuideRods")

    setup_engineering_studio_lighting(scene)
    configure_cycles_metal(scene, samples=samples, width=1280, height=720, exposure=-0.20)
    cam = create_camera(scene)

    t_screw_xy = t_rigs["screw_xy"]
    p_screw_xy = p_rigs["screw_xy"]

    # ------------------------------------------------------------------
    # SHOT 1: 01-full-blowout.png — Full Hero Isometric Blowout
    # Ultra-clean speakerless S1 Terminal + 2x1 Smooth-Top OwO Pad!
    # ------------------------------------------------------------------
    if only is None or "1" in only:
        reset_all_rigs(t_rigs, p_rigs, floor_obj, guide_root, mats)
        floor_obj.location.z = -18.0 * MM

        # Terminal S1 exploded tiers — remarkably few parts without speaker/PR/bulkhead!
        set_dz(t_rigs["screws"], -11.0)
        set_dz(t_rigs["foot"], 0.0)
        set_dz(t_rigs["brass"], 13.0)       # Z = 14..19.2 (coplanar skirt + stepped internal brass ballast)
        set_dz(t_rigs["diffuser"], 30.0)    # Z = 34.5..36.7
        set_dz(t_rigs["pcb"], 48.0)         # Z = 55.3..63.0
        set_dz(t_rigs["shell"], 86.0)       # Z = 92.7..133.0 (generous daylight over PCB!)

        shell_z = Vector((0.0, 0.0, 86.0))
        set_offset(t_rigs["bare_amoled"], shell_z + RAMP_NORMAL * 16.0)
        set_offset(t_rigs["vhb"], shell_z + RAMP_NORMAL * 26.0)
        set_offset(t_rigs["cover_glass"], shell_z + RAMP_NORMAL * 36.0)

        # 2x1 OwO Pad shifted forward -68 mm along -Y so both exploded towers sit cleanly side-by-side with ZERO overlap
        pad_dy = -68.0
        p_rigs["root"].location = (0.0, pad_dy * MM, 0.0)
        set_dz(p_rigs["screws"], -11.0)
        set_dz(p_rigs["foot"], 0.0)
        set_dz(p_rigs["brass"], 13.0)
        set_dz(p_rigs["diffuser"], 28.0)
        set_dz(p_rigs["pcb"], 45.0)
        set_dz(p_rigs["plate"], 66.0)
        set_dz(p_rigs["switches"], 88.0)
        set_dz(p_rigs["shell"], 114.0)
        set_dz(p_rigs["keycaps"], 140.0)

        for i, (sx, sy) in enumerate(t_screw_xy):
            make_dashed_guide_rod(f"S1_TGuide_{i}", (sx, sy, -11.0), (sx, sy, 96.0), 0.44, 3.6, 3.2, mats["guide_brass"], guide_root)
        for i, (sx, sy) in enumerate(p_screw_xy):
            make_dashed_guide_rod(f"S1_PGuide_{i}", (sx, sy + pad_dy, -11.0), (sx, sy + pad_dy, 122.0), 0.42, 3.6, 3.2, mats["guide_brass"], guide_root)
        dc = t_rigs["disp_center"] + shell_z
        for i, (dx, ds) in enumerate([(-23.0, -17.0), (+23.0, -17.0), (-23.0, +17.0), (+23.0, +17.0)]):
            p_base = dc + Vector((dx, 0.0, 0.0)) + RAMP_TANGENT * ds
            make_dashed_guide_rod(f"S1_DispGuide_{i}", p_base, p_base + RAMP_NORMAL * 36.0, 0.42, 2.8, 2.6, mats["guide_cyan"], guide_root)

        bpy.context.view_layer.update()
        aim_camera(cam, loc_mm=(-545.0, -475.0, 330.0), target_mm=(-2.0, -24.0, 80.0), lens_mm=49.0, use_dof=False)
        scene.render.filepath = os.path.join(OUT_DIR, "01-full-blowout.png")
        print(f"[Render 1/5] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 2: 02-step1-base-motherboard.png
    # Step 1: Weighted Base, Coplanar Diffuser Rim & Speakerless Motherboard
    # ------------------------------------------------------------------
    if only is None or "2" in only:
        reset_all_rigs(t_rigs, p_rigs, floor_obj, guide_root, mats)
        floor_obj.location.z = -14.0 * MM
        set_hierarchy_visible(p_rigs["root"], False)
        for k in ("shell", "bare_amoled", "vhb", "cover_glass"):
            set_hierarchy_visible(t_rigs[k], False)

        set_dz(t_rigs["screws"], -9.0)
        set_dz(t_rigs["foot"], 0.0)
        set_dz(t_rigs["brass"], 11.0)       # Z = 12..17.2 (stepped internal ballast + 3.5 mm exterior skirt!)
        set_dz(t_rigs["diffuser"], 28.0)    # Z = 32.5..34.7
        set_dz(t_rigs["pcb"], 46.0)         # Z = 53.3..61.0 (full top-down 3/4 view of all Tier-1 ICs!)

        for i, (sx, sy) in enumerate(t_screw_xy):
            make_dashed_guide_rod(f"S2_Guide_{i}", (sx, sy, -9.0), (sx, sy, 54.0), 0.40, 2.8, 2.4, mats["guide_brass"], guide_root)
        for i, mx in enumerate((-MAG_X, +MAG_X)):
            make_dashed_guide_rod(f"S2_Mag_{i}", (mx, -14.0, POGO_Z + 46.0), (mx, 0.5, POGO_Z + 46.0), 0.44, 2.2, 2.0, mats["guide_cyan"], guide_root)

        bpy.context.view_layer.update()
        aim_camera(cam, loc_mm=(-212.0, -152.0, 214.0), target_mm=(0.0, 28.0, 32.0), lens_mm=56.0, use_dof=False)
        scene.render.filepath = os.path.join(OUT_DIR, "02-step1-base-motherboard.png")
        print(f"[Render 2/5] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 3: 03-step2-shell-display.png
    # Step 2: S1 CNC Shell (35 deg + 6x Flank Ribs) & 2.41" AMOLED Lamination
    # ------------------------------------------------------------------
    if only is None or "3" in only:
        reset_all_rigs(t_rigs, p_rigs, floor_obj, guide_root, mats)
        set_hierarchy_visible(p_rigs["root"], False)
        set_hierarchy_visible(t_rigs["screws"], False)

        # Lower base + coplanar diffuser + speakerless motherboard assembled cleanly at Z = 0;
        # S1 CNC upper shell hovers directly above at shell_dz = 40.0 mm (Z = 46.7..87.0 mm)
        shell_dz = 40.0
        set_dz(t_rigs["shell"], shell_dz)
        shell_v = Vector((0.0, 0.0, shell_dz))
        set_offset(t_rigs["bare_amoled"], shell_v + RAMP_NORMAL * 17.0)
        set_offset(t_rigs["vhb"], shell_v + RAMP_NORMAL * 27.0)
        set_offset(t_rigs["cover_glass"], shell_v + RAMP_NORMAL * 37.0)

        for i, (sx, sy) in enumerate(t_screw_xy):
            make_dashed_guide_rod(f"S3_ShellGuide_{i}", (sx, sy, 8.9), (sx, sy, 47.0), 0.40, 2.8, 2.4, mats["guide_brass"], guide_root)
        dc = t_rigs["disp_center"] + shell_v
        for i, (dx, ds) in enumerate([(-23.0, -17.0), (+23.0, -17.0), (-23.0, +17.0), (+23.0, +17.0)]):
            p_base = dc + Vector((dx, 0.0, 0.0)) + RAMP_TANGENT * ds
            make_dashed_guide_rod(f"S3_DispGuide_{i}", p_base, p_base + RAMP_NORMAL * 37.0, 0.42, 2.6, 2.4, mats["guide_cyan"], guide_root)

        bpy.context.view_layer.update()
        aim_camera(cam, loc_mm=(-286.0, -226.0, 206.0), target_mm=(1.0, 22.0, 54.0), lens_mm=54.0, use_dof=False)
        scene.render.filepath = os.path.join(OUT_DIR, "03-step2-shell-display.png")
        print(f"[Render 3/5] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 4: 04-step3-owo-pad-blowout.png
    # Step 3: Detachable 2x1 Smooth-Top OwO Pad Full Blowout
    # ------------------------------------------------------------------
    if only is None or "4" in only:
        reset_all_rigs(t_rigs, p_rigs, floor_obj, guide_root, mats)
        floor_obj.location.z = -18.0 * MM
        set_hierarchy_visible(t_rigs["root"], False)

        # Center OwO Pad over world origin & inspect from elevated rear-left 3/4 to show rear bay + hot-swap stack
        p_rigs["root"].location = (0.0, -PAD_CY * MM, 0.0)
        set_dz(p_rigs["screws"], -10.0)
        set_dz(p_rigs["foot"], 0.0)
        set_dz(p_rigs["brass"], 12.0)       # Z = 13..16.5
        set_dz(p_rigs["diffuser"], 26.0)    # Z = 30.5..32.7
        set_dz(p_rigs["pcb"], 45.0)         # Z = 51.8..53.4
        set_dz(p_rigs["plate"], 74.0)       # Z = 82.5..87.4
        set_dz(p_rigs["switches"], 100.0)   # Z = 107..125
        set_dz(p_rigs["shell"], 130.0)      # Z = 136.7..150
        set_dz(p_rigs["keycaps"], 160.0)    # Z = 179.6..188.2

        for i, (sx, sy) in enumerate(p_screw_xy):
            make_dashed_guide_rod(f"S4_PGuide_{i}", (sx, sy - PAD_CY, -10.0), (sx, sy - PAD_CY, 140.0), 0.42, 3.6, 3.2, mats["guide_brass"], guide_root)
        for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
            make_dashed_guide_rod(f"S4_SwAxis_{i}", (kx, Y_KEYS - PAD_CY, 53.0), (kx, Y_KEYS - PAD_CY, 184.0), 0.36, 3.0, 2.8, mats["guide_cyan"], guide_root)

        bpy.context.view_layer.update()
        aim_camera(cam, loc_mm=(-372.0, 332.0, 296.0), target_mm=(0.0, 0.0, 88.0), lens_mm=46.5, use_dof=False)
        scene.render.filepath = os.path.join(OUT_DIR, "04-step3-owo-pad-blowout.png")
        print(f"[Render 4/5] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 5: 05-step4-final-dock.png
    # Step 4: Final Magnetic Snap-Dock (Unbroken Coplanar Z=4.5..6.7 RGB Light Bar!)
    # ------------------------------------------------------------------
    if only is None or "5" in only:
        reset_all_rigs(t_rigs, p_rigs, floor_obj, guide_root, mats)
        set_hierarchy_visible(t_rigs["screws"], False)
        set_hierarchy_visible(p_rigs["screws"], False)
        set_hierarchy_visible(t_rigs["bare_amoled"], False)
        set_hierarchy_visible(t_rigs["vhb"], False)
        t_rigs["diffuser_mesh"].data.materials[0] = mats["diffuser_glow"]
        p_rigs["diffuser_mesh"].data.materials[0] = mats["diffuser_glow"]

        # Floating 18.0 mm apart along twin cyan magnetic alignment guides!
        dock_gap = 18.0
        p_rigs["root"].location = (0.0, -dock_gap * MM, 0.0)

        for i, mx in enumerate((-MAG_X, +MAG_X)):
            make_dashed_guide_rod(
                f"S5_MagAlign_{i}", (mx, -dock_gap - 0.5, POGO_Z), (mx, +0.5, POGO_Z),
                0.70, 2.3, 1.7, mats["guide_cyan"], guide_root,
            )
        make_dashed_guide_rod(
            "S5_PogoAlign", (0.0, -dock_gap + 0.2, POGO_Z), (0.0, -0.5, POGO_Z),
            0.42, 1.8, 1.8, mats["guide_brass"], guide_root,
        )

        bpy.context.view_layer.update()
        aim_camera(cam, loc_mm=(-242.0, -152.0, 114.0), target_mm=(0.0, 2.0, 21.0), lens_mm=56.0, use_dof=True, fstop=10.0)
        scene.render.filepath = os.path.join(OUT_DIR, "05-step4-final-dock.png")
        print(f"[Render 5/5] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    blend_out = os.path.join(TMP_DIR, "adr0010_s01_final_blowout.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print(f"[Done] Saved blend -> {blend_out}")


if __name__ == "__main__":
    main()
