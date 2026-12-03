"""
OwO Terminal + OwO Pad — Buildable Finalist R1: "Cyberdeck Wedge Pro"
Realistic Product Photography Renderer (Blender 5.2.1 LTS, Cycles METAL GPU).

100% verified, collision-free, PCBWay-manufacturable physical geometry (1 mm = 0.001 m):
  - Verified Display: 2.41" BOE B024JMV-N50-6DP0 (600x450 4:3, 48.96 x 36.72 mm active
    inside flush 51.56 x 38.72 mm pure-black optical cover glass).
  - OwO Terminal ("Cyberdeck Wedge Pro"): 78.0 W x 86.0 D mm
      * 1.0 mm recessed silicone foot (Z = 0.0..1.0 mm)
      * 5.0 mm chamfered satin-brass Weighted Base (Z = 1.0..6.0 mm)
      * 2.5 mm smoky translucent PC RGB Diffuser Rim (Z = 6.0..8.5 mm)
      * Front dock lip: Y = 0..14 mm, Z = 0..20.0 mm (flush with OwO Pad, 1.0 mm CNC
        alignment step, 4-pin gold Mill-Max 829 pogo pins, 2x Ø6 mm N52 magnets)
      * Raised Sightline Ledge Fix: crisp vertical step at Y = 14.0 mm from Z = 20.0 -> 36.0 mm
      * 32.0 deg display ramp: (Y = 14.0, Z = 36.0) -> (Y = 68.41, Z = 70.0) mm,
        flat rear crown Y = 68.41..86.0 mm at Z = 70.0 mm -> ~142 cm^3 net sealed
        acoustic chamber for Dayton DMA45-4 + DMA58-PR!
      * Bead-blasted matte-black anodized 6061-T6 aluminum (#16181C), horizontal CNC
        flank tactical ribs, rear dual USB-C + slotted acoustic grille, braided matte-black
        USB-C cable plugged into rear Host port.
  - Detachable OwO Pad: 75.0 W x 56.6 D x 20.0 H mm (28.2 mm XDA PBT keycap tops)
      * 1.0 mm silicone foot, 3.5 mm satin-brass plinth, 2.2 mm smoky PC Diffuser Rim,
        13.3 mm matte-black CNC 6061 aluminum upper, 3x sculpted blank XDA PBT keycaps
        (19.05 mm pitch, subtle per-key teal/amber glow), rear 4-pin gold Mill-Max target
        pads, 2x Ø6 mm N52 magnets, standalone rear USB-C port.

Outputs (1280x720 PNG, 96 samples + OpenImageDenoise, AgX, realistic f/5.6 DOF):
  1. docs/buildable/r01-cyberdeck-wedge-pro/01-hero-desk.png
  2. docs/buildable/r01-cyberdeck-wedge-pro/02-hand-in-use.png
  3. docs/buildable/r01-cyberdeck-wedge-pro/03-detached-pad.png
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
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

MM = 0.001

REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
_OWO_ASSET_DIR = os.environ.get("OWO_ASSET_DIR", "").strip() or os.path.join(_OWO_TMP_ROOT, "assets")
OUT_DIR = os.path.join(REPO_ROOT, "docs/buildable/r01-cyberdeck-wedge-pro")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "buildable-r01")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")
HAND_COLLECTION = "MediumRightHand"
HAND_ROOT_NAME = "MediumRightHand_Root"
HAND_MESH_NAME = "MediumRightHand_Mesh"

# Locked R1 dimensional parameters (all in mm)
TERM_W = 78.0
TERM_D = 86.0
TERM_CORNER_R = 4.2
DOCK_LIP_Y = 14.0
DOCK_LIP_Z = 20.0
LEDGE_TOP_Z = 36.0
CROWN_Z = 70.0
RAMP_DEG = 32.0
RAMP_RAD = math.radians(RAMP_DEG)
RAMP_RUN_Y = (CROWN_Z - LEDGE_TOP_Z) / math.tan(RAMP_RAD)  # 54.4114 mm
CROWN_START_Y = DOCK_LIP_Y + RAMP_RUN_Y                     # 68.4114 mm
RAMP_SLOPE_LEN = (CROWN_Z - LEDGE_TOP_Z) / math.sin(RAMP_RAD)  # 64.1607 mm

# Verified BOE B024JMV-N50-6DP0 2.41" 4:3 AMOLED
GLASS_W = 51.56
GLASS_H = 38.72
ACTIVE_W = 48.96
ACTIVE_H = 36.72
DISP_S_CENTER = 29.5  # along 64.16 mm slope -> active Z = 41.9..61.4 mm, glass Z = 41.4..61.9 mm

# OwO Pad shared standard
PAD_W = 75.0
PAD_D = 56.6
PAD_CY = -PAD_D * 0.5  # -28.3 mm
KEY_PITCH = 19.05
KEY_TOP_Z = 28.2
POGO_Z = 14.8


# ---------------------------------------------------------------------------
# 1. High-Res Pure-Black AMOLED Texture Generator (1200x900 = 2x 600x450)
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
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "w": ["00000", "00000", "10001", "10101", "10101", "11011", "10001"],
    "c": ["00000", "00000", "01110", "10000", "10000", "10000", "01110"],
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
    "*": ["00000", "00000", "01110", "01110", "01110", "00000", "00000"],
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


def generate_amoled_texture(filepath):
    """
    Generate crisp 1200x900 (2x supersampled 600x450) pure-#000000 OLED artwork:
    Cute glowing cyan/amber OwO mascot + 'OwO R1 * WEDGE PRO' + Foley spectrum.
    """
    W, H = 1200, 900
    buf = bytearray(W * H * 3)  # pure #000000 OLED ink!

    CYAN = (18, 245, 224)
    CYAN_CORE = (195, 255, 250)
    CYAN_MID = (0, 175, 168)
    CYAN_DIM = (8, 72, 74)
    AMBER = (255, 168, 46)
    AMBER_BRIGHT = (255, 212, 128)
    AMBER_DIM = (112, 62, 16)
    WHITE = (242, 252, 255)

    def blend_px(x, y, col, alpha):
        if x < 0 or x >= W or y < 0 or y >= H or alpha <= 0.0:
            return
        idx = (y * W + x) * 3
        a = min(1.0, alpha)
        buf[idx] = min(255, int(buf[idx] * (1.0 - a) + col[0] * a))
        buf[idx + 1] = min(255, int(buf[idx + 1] * (1.0 - a) + col[1] * a))
        buf[idx + 2] = min(255, int(buf[idx + 2] * (1.0 - a) + col[2] * a))

    def add_px(x, y, col, strength):
        if x < 0 or x >= W or y < 0 or y >= H or strength <= 0.0:
            return
        idx = (y * W + x) * 3
        buf[idx] = min(255, int(buf[idx] + col[0] * strength))
        buf[idx + 1] = min(255, int(buf[idx + 1] + col[1] * strength))
        buf[idx + 2] = min(255, int(buf[idx + 2] + col[2] * strength))

    def fill_rect(x0, y0, x1, y1, col):
        x0, x1 = max(0, int(x0)), min(W, int(x1))
        y0, y1 = max(0, int(y0)), min(H, int(y1))
        for y in range(y0, y1):
            row = y * W * 3
            for x in range(x0, x1):
                i = row + x * 3
                buf[i] = col[0]
                buf[i + 1] = col[1]
                buf[i + 2] = col[2]

    def draw_rounded_rect(x0, y0, x1, y1, r, col, glow_r=0.0, glow_col=None, glow_str=0.35):
        pad = int(glow_r + 3)
        cx0, cy0 = x0 + r, y0 + r
        cx1, cy1 = x1 - r, y1 - r
        for y in range(max(0, int(y0) - pad), min(H, int(y1) + pad)):
            for x in range(max(0, int(x0) - pad), min(W, int(x1) + pad)):
                qx = max(cx0 - x, 0.0, x - cx1)
                qy = max(cy0 - y, 0.0, y - cy1)
                d = math.hypot(qx, qy) - r
                if d <= 0.5:
                    alpha = min(1.0, max(0.0, 0.5 - d))
                    blend_px(x, y, col, alpha)
                elif glow_r > 0.0 and d < glow_r:
                    g = math.exp(-((d / (glow_r * 0.42)) ** 2)) * glow_str
                    add_px(x, y, glow_col or col, g)

    def draw_circle(cx, cy, r, col, glow_r=0.0, glow_col=None, glow_str=0.35):
        pad = int(r + glow_r + 3)
        for y in range(max(0, int(cy) - pad), min(H, int(cy) + pad)):
            for x in range(max(0, int(cx) - pad), min(W, int(cx) + pad)):
                d = math.hypot(x - cx, y - cy) - r
                if d <= 0.5:
                    blend_px(x, y, col, min(1.0, max(0.0, 0.5 - d)))
                elif glow_r > 0.0 and d < glow_r:
                    g = math.exp(-((d / (glow_r * 0.42)) ** 2)) * glow_str
                    add_px(x, y, glow_col or col, g)

    def draw_capsule(ax, ay, bx, by, r, col, glow_r=0.0, glow_col=None, glow_str=0.32):
        minx = max(0, int(min(ax, bx) - r - glow_r - 3))
        maxx = min(W, int(max(ax, bx) + r + glow_r + 3))
        miny = max(0, int(min(ay, by) - r - glow_r - 3))
        maxy = min(H, int(max(ay, by) + r + glow_r + 3))
        abx, aby = bx - ax, by - ay
        ab2 = max(1e-6, abx * abx + aby * aby)
        for y in range(miny, maxy):
            for x in range(minx, maxx):
                t = max(0.0, min(1.0, ((x - ax) * abx + (y - ay) * aby) / ab2))
                px, py = ax + t * abx, ay + t * aby
                d = math.hypot(x - px, y - py) - r
                if d <= 0.6:
                    blend_px(x, y, col, min(1.0, max(0.0, 0.6 - d)))
                elif glow_r > 0.0 and d < glow_r:
                    g = math.exp(-((d / (glow_r * 0.42)) ** 2)) * glow_str
                    add_px(x, y, glow_col or col, g)

    def draw_text(text, x, y, scale, col, spacing=1):
        cur_x = x
        for ch in text:
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            for gy, row_str in enumerate(glyph):
                for gx, bit in enumerate(row_str):
                    if bit == "1":
                        fill_rect(
                            cur_x + gx * scale,
                            y + gy * scale,
                            cur_x + (gx + 1) * scale,
                            y + (gy + 1) * scale,
                            col,
                        )
            cur_x += (5 + spacing) * scale

    # Subtle outer corner tactical brackets (pure #000000 everywhere else!)
    bk = 46
    th = 4
    m = 36
    for (x0, y0, dx, dy, col) in [
        (m, m, 1, 1, CYAN_DIM),
        (W - m, m, -1, 1, AMBER_DIM),
        (m, H - m, 1, -1, CYAN_DIM),
        (W - m, H - m, -1, -1, AMBER_DIM),
    ]:
        fill_rect(min(x0, x0 + dx * bk), y0, max(x0, x0 + dx * bk), y0 + th * (1 if dy > 0 else -1) if False else y0 + th, col)
        fill_rect(x0, min(y0, y0 + dy * bk), x0 + th, max(y0, y0 + dy * bk), col)

    # Top header bar: glowing cyan status dot + "OwO R1 * WEDGE PRO" + "142cc"
    draw_circle(84, 92, 11, CYAN, glow_r=26, glow_col=CYAN, glow_str=0.45)
    draw_circle(84, 92, 5, CYAN_CORE)
    draw_text("OwO R1", 118, 70, 6, WHITE, spacing=1)
    draw_circle(356, 91, 6, AMBER, glow_r=14, glow_col=AMBER, glow_str=0.4)
    draw_text("WEDGE PRO", 386, 70, 6, CYAN, spacing=1)
    draw_text("142cc", 936, 70, 6, AMBER_BRIGHT, spacing=1)

    # Fine gradient divider line under header
    for x in range(72, W - 72):
        t = (x - 72) / (W - 144)
        c = (
            int(CYAN_DIM[0] * (1 - t) + AMBER_DIM[0] * t),
            int(CYAN_DIM[1] * (1 - t) + AMBER_DIM[1] * t),
            int(CYAN_DIM[2] * (1 - t) + AMBER_DIM[2] * t),
        )
        fill_rect(x, 134, x + 1, 137, c)

    # Cute expressive OwO Mascot in center (pure OLED black canvas!)
    # Expressive vertical-oval cyan eyes with luminous soft halo + cute bright catchlights
    eye_y = 398
    eye_rx, eye_ry = 82, 108
    for ex in (356, 844):
        # Soft OLED cyan halo + crisp filled luminous oval eye + dark inner smile cutout?
        # Even cuter: rich glowing luminous pill-oval eyes with pure-black inner pupil?
        # Wait: solid glowing cyan cute anime/companion OLED eyes with huge sparkling catchlights!
        pad = 155
        for y in range(eye_y - pad, eye_y + pad):
            for x in range(ex - pad, ex + pad):
                nx = (x - ex) / eye_rx
                ny = (y - eye_y) / eye_ry
                # Superellipse (n=2.6) for friendly modern companion eyes
                r_se = (abs(nx) ** 2.6 + abs(ny) ** 2.6) ** (1.0 / 2.6)
                d = (r_se - 1.0) * 90.0
                if d <= 0.6:
                    # Slight subtle vertical gradient inside eye for jewel-like depth
                    vt = max(0.0, min(1.0, (y - (eye_y - eye_ry)) / (2.0 * eye_ry)))
                    ecol = (
                        int(CYAN[0] * (1.0 - 0.25 * vt) + CYAN_CORE[0] * (0.25 * (1.0 - vt))),
                        int(CYAN[1] * (1.0 - 0.12 * vt) + CYAN_CORE[1] * (0.12 * (1.0 - vt))),
                        int(CYAN[2] * (1.0 - 0.08 * vt) + CYAN_CORE[2] * (0.08 * (1.0 - vt))),
                    )
                    blend_px(x, y, ecol, min(1.0, max(0.0, 0.6 - d)))
                elif d < 42.0:
                    g = math.exp(-((d / 16.0) ** 2)) * 0.28
                    add_px(x, y, CYAN, g)

        # Cute dark inner crescent at bottom of eye + dual sparkling pure-white catchlights
        draw_circle(ex + 24, eye_y - 38, 22, WHITE)
        draw_circle(ex - 20, eye_y + 28, 10, CYAN_CORE)

    # Warm-amber glowing cheek blush strokes (3 cute slanted capsules per side!)
    for side, bx_base in ((-1, 212), (+1, 988)):
        for k in (-1, 0, 1):
            cx = bx_base + k * 24
            cy = 548
            draw_capsule(cx - 8, cy + 12, cx + 8, cy - 12, 5.5, AMBER, glow_r=18, glow_col=AMBER, glow_str=0.35)

    # Expressive cute rounded 'w' cat mouth right between the eyes
    # Built from smooth twin U-arcs meeting cleanly at center!
    mouth_pts = []
    # Left lobe: x from 514 -> 600
    for i in range(25):
        a = math.pi * (i / 24.0)  # 0 to pi
        px = 557 - 43 * math.cos(a)
        py = 458 + 52 * math.sin(a)
        mouth_pts.append((px, py))
    # Right lobe: x from 600 -> 686
    for i in range(1, 25):
        a = math.pi * (i / 24.0)
        px = 643 - 43 * math.cos(a)
        py = 458 + 52 * math.sin(a)
        mouth_pts.append((px, py))
    for i in range(len(mouth_pts) - 1):
        ax, ay = mouth_pts[i]
        bx, by = mouth_pts[i + 1]
        draw_capsule(ax, ay, bx, by, 10.5, WHITE, glow_r=26, glow_col=AMBER_BRIGHT, glow_str=0.22)

    # Bottom Foley Audio Spectrum Bar (20 sleek pill bars in cyan -> warm amber gradient)
    bar_heights = [22, 34, 58, 44, 78, 96, 68, 52, 86, 104, 92, 64, 74, 88, 54, 42, 60, 36, 26, 18]
    n_bars = len(bar_heights)
    bar_w = 24
    bar_gap = 20
    total_bw = n_bars * bar_w + (n_bars - 1) * bar_gap
    bx0 = (W - total_bw) // 2
    base_y = 780
    for idx, bh in enumerate(bar_heights):
        t = idx / max(1, n_bars - 1)
        bcol = (
            int(CYAN[0] * (1.0 - t) + AMBER[0] * t),
            int(CYAN[1] * (1.0 - t) + AMBER[1] * t),
            int(CYAN[2] * (1.0 - t) + AMBER[2] * t),
        )
        x0 = bx0 + idx * (bar_w + bar_gap)
        draw_rounded_rect(x0, base_y - bh, x0 + bar_w, base_y, 8, bcol, glow_r=14, glow_col=bcol, glow_str=0.24)

    # Clean bottom micro telemetry row
    draw_text("DMA45-4 FOLEY", 160, 816, 4, CYAN_MID, spacing=1)
    draw_circle(536, 830, 5, AMBER)
    draw_text("P04 DOCKED", 562, 816, 4, WHITE, spacing=1)
    draw_circle(856, 830, 5, CYAN)
    draw_text("READY", 882, 816, 4, AMBER_BRIGHT, spacing=1)

    write_png(filepath, W, H, buf)
    return filepath


# ---------------------------------------------------------------------------
# 2. Realistic Cycles Material Library
# ---------------------------------------------------------------------------

def make_anodized_aluminum_black(name="Aluminum_MatteBlack_6061"):
    """Bead-blasted matte-black Type-II anodized 6061-T6 aluminum (#16181C)."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")

    # Fine glass-bead-blast micro texture (dual scale noise)
    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 3400.0
    n_fine.inputs["Detail"].default_value = 8.0
    n_fine.inputs["Roughness"].default_value = 0.65

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 65.0
    n_macro.inputs["Detail"].default_value = 3.0

    # Subtle roughness modulation (0.37 .. 0.45) so anodized planes shimmer subtly
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.25
    rmap.inputs["From Max"].default_value = 0.75
    rmap.inputs["To Min"].default_value = 0.36
    rmap.inputs["To Max"].default_value = 0.45

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.030
    bump.inputs["Distance"].default_value = 0.00025

    # Deep anodized #16181C sRGB -> linear ~(0.0082, 0.0092, 0.0118)
    bsdf.inputs["Base Color"].default_value = (0.0085, 0.0096, 0.0122, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.80
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.44
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.08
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
    # Stretch along X/Y for subtle horizontal CNC brush grain
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 14.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1100.0
    noise.inputs["Detail"].default_value = 6.0

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.30
    rmap.inputs["From Max"].default_value = 0.70
    rmap.inputs["To Min"].default_value = 0.21
    rmap.inputs["To Max"].default_value = 0.29

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.016
    bump.inputs["Distance"].default_value = 0.0002

    bsdf.inputs["Base Color"].default_value = (0.78, 0.56, 0.23, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.08
        bsdf.inputs["Coat Roughness"].default_value = 0.18

    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_rgb_gradient_mat(name, emission_strength=4.5, smoky_pc=False):
    """Smooth cyan (#00E5D4) -> warm-amber (#FF9828) diffuser rim / LED glow."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")

    # Map X across [-38 mm, +28 mm] so left glows cyber cyan and front-right glows warm amber!
    mrange = nt.nodes.new("ShaderNodeMapRange")
    mrange.inputs["From Min"].default_value = -0.038
    mrange.inputs["From Max"].default_value = 0.028
    mrange.inputs["To Min"].default_value = 0.0
    mrange.inputs["To Max"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elts = ramp.color_ramp.elements
    elts[0].position = 0.15
    elts[0].color = (0.00, 0.92, 0.86, 1.0)  # Cyber cyan (left flank)
    elts[1].position = 0.78
    elts[1].color = (1.00, 0.42, 0.04, 1.0)  # Warm tungsten amber (front-right & right flank)
    mid = ramp.color_ramp.elements.new(0.48)
    mid.color = (0.42, 0.76, 0.56, 1.0)      # Smooth cyan->amber transition

    if smoky_pc:
        bsdf.inputs["Base Color"].default_value = (0.04, 0.05, 0.06, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.26
        bsdf.inputs["IOR"].default_value = 1.585
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.52
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.35
            bsdf.inputs["Coat Roughness"].default_value = 0.14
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
    """Pure-#000000 BOE OLED ink with subtle glossy optical glass clearcoat."""
    mat = bpy.data.materials.new("AMOLED_Active_R1")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(tex_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.interpolation = "Cubic"

    # Pure #000000 OLED ink base with crisp specular optical glass sheen
    bsdf.inputs["Base Color"].default_value = (0.0005, 0.0005, 0.0008, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["IOR"].default_value = 1.52
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.42
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.72
        bsdf.inputs["Coat Roughness"].default_value = 0.015

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.4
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

    # Fine wool-felt fiber noise + subtle heather flecks
    n_fiber = nt.nodes.new("ShaderNodeTexNoise")
    n_fiber.inputs["Scale"].default_value = 1900.0
    n_fiber.inputs["Detail"].default_value = 12.0
    n_fiber.inputs["Roughness"].default_value = 0.78

    n_heather = nt.nodes.new("ShaderNodeTexNoise")
    n_heather.inputs["Scale"].default_value = 260.0
    n_heather.inputs["Detail"].default_value = 6.0

    # Woven subtle diagonal grid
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
    elts[0].color = (0.0055, 0.0062, 0.0076, 1.0)
    elts[1].position = 0.82
    elts[1].color = (0.0155, 0.0170, 0.0205, 1.0)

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
    elts[0].color = (0.014, 0.006, 0.003, 1.0)  # Deep espresso walnut grain
    elts[1].position = 0.85
    elts[1].color = (0.052, 0.024, 0.010, 1.0)  # Rich oiled dark walnut heartwood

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

    # Crossed diagonal wave bands create authentic paracord diamond weave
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


def create_materials(tex_path):
    return {
        "al_black": make_anodized_aluminum_black(),
        "al_recess": make_simple_principled(
            "Aluminum_Recess", (0.006, 0.007, 0.009), metallic=0.68, roughness=0.48,
            bump_scale=2200.0, bump_str=0.022,
        ),
        "brass": make_satin_brass(),
        "diffuser": make_rgb_gradient_mat("Polycarb_DiffuserRim", emission_strength=6.2, smoky_pc=True),
        "led_core": make_rgb_gradient_mat("RGB_LED_Core", emission_strength=22.0, smoky_pc=False),
        "key_rgb": make_rgb_gradient_mat("RGB_PerKey", emission_strength=10.0, smoky_pc=False),
        "silicone": make_simple_principled(
            "Silicone_Foot", (0.007, 0.008, 0.009), metallic=0.0, roughness=0.90, specular=0.18,
        ),
        "pbt": make_simple_principled(
            "PBT_Keycap_StealthBlack", (0.0055, 0.0060, 0.0072), metallic=0.0, roughness=0.58,
            specular=0.30, bump_scale=2400.0, bump_str=0.036,
        ),
        "glass": make_simple_principled(
            "AMOLED_CoverGlass", (0.0012, 0.0014, 0.0020), metallic=0.0, roughness=0.022,
            specular=0.55, coat=0.90, coat_rough=0.012,
        ),
        "amoled": make_amoled_material(tex_path),
        "gold": make_simple_principled(
            "Gold_MillMax", (0.98, 0.74, 0.20), metallic=1.0, roughness=0.14,
        ),
        "nickel": make_simple_principled(
            "Nickel_N52", (0.74, 0.77, 0.82), metallic=1.0, roughness=0.20,
            bump_scale=1600.0, bump_str=0.008,
        ),
        "steel": make_simple_principled(
            "Steel_USBC", (0.64, 0.67, 0.72), metallic=1.0, roughness=0.22,
        ),
        "insulator": make_simple_principled(
            "PEEK_Insulator", (0.008, 0.009, 0.011), metallic=0.0, roughness=0.62,
        ),
        "acoustic_mesh": make_simple_principled(
            "Acoustic_Mesh", (0.004, 0.005, 0.006), metallic=0.0, roughness=0.95,
            bump_scale=3000.0, bump_str=0.12,
        ),
        "speaker_cone": make_simple_principled(
            "Speaker_DMA45", (0.045, 0.050, 0.060), metallic=0.88, roughness=0.30,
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
# 3. CAD Geometry Helpers (BMesh in millimeters)
# ---------------------------------------------------------------------------

def link_obj(obj, parent=None):
    bpy.context.collection.objects.link(obj)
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
    # Remove any prior EDGE_SPLIT so Boolean applies cleanly first on manifold geometry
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
    radius=3.0,
    chamfer_bot=0.0,
    chamfer_top=0.0,
    center_y=0.0,
    center_x=0.0,
    segments=10,
    mat=None,
    parent=None,
):
    bm = bmesh.new()
    rings = []

    def add_ring(w, d, r, z):
        pts = add_rounded_rect_loop(w, d, max(0.2, r), segments=segments)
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
    return link_obj(obj, parent)


def make_box(name, size_xyz, loc_xyz, rot_euler=(0.0, 0.0, 0.0), bevel=0.0, bevel_segs=2, mat=None, parent=None):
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
    return link_obj(obj, parent)


def make_cylinder(name, diameter, length, axis="Z", loc_xyz=(0, 0, 0), segs=36, bevel=0.0, mat=None, parent=None):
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
    return link_obj(obj, parent)


def make_stadium_prism(name, width, height, depth, axis="Y", loc_xyz=(0, 0, 0), segs=12, bevel=0.0, mat=None, parent=None):
    """Stadium-shaped prism (rounded ends along width, thickness along depth)."""
    r = min(height * 0.5, width * 0.5)
    straight = max(0.0, width - 2.0 * r)
    pts2d = []
    # Right semicircle
    for i in range(segs + 1):
        a = -math.pi * 0.5 + math.pi * (i / segs)
        pts2d.append((straight * 0.5 + r * math.cos(a), r * math.sin(a)))
    # Left semicircle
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
    """Extrude a counter-clockwise 2D (Y, Z) polygon along X from x_min to x_max (mm)."""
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


def add_usbc_port_assembly(name, x_mm, y_face_mm, z_mm, facing_sign, body_to_cut, mats, parent):
    """Recessed CNC USB-C bezel cutout + stainless shield + central tongue."""
    cut = make_stadium_prism(
        f"{name}_Cut", width=9.6, height=3.8, depth=4.0, axis="Y",
        loc_xyz=(x_mm, y_face_mm - facing_sign * 1.0, z_mm),
    )
    apply_boolean(body_to_cut, cut, "DIFFERENCE")

    # Stainless USB-C outer collar recessed 0.45 mm
    shell = make_stadium_prism(
        f"{name}_Shield", width=9.0, height=3.2, depth=2.6, axis="Y",
        loc_xyz=(x_mm, y_face_mm - facing_sign * 1.75, z_mm),
        mat=mats["steel"], parent=parent,
    )
    inner_cut = make_stadium_prism(
        f"{name}_InnerCut", width=8.2, height=2.45, depth=3.2, axis="Y",
        loc_xyz=(x_mm, y_face_mm - facing_sign * 1.4, z_mm),
    )
    apply_boolean(shell, inner_cut, "DIFFERENCE")
    finalize_cad_shading(shell, 32.0)

    # Dark cavity + central contact tongue
    make_stadium_prism(
        f"{name}_DarkBack", width=8.3, height=2.5, depth=0.6, axis="Y",
        loc_xyz=(x_mm, y_face_mm - facing_sign * 3.1, z_mm),
        mat=mats["insulator"], parent=parent,
    )
    make_box(
        f"{name}_Tongue", size_xyz=(6.6, 2.2, 0.7),
        loc_xyz=(x_mm, y_face_mm - facing_sign * 2.0, z_mm),
        bevel=0.1, mat=mats["insulator"], parent=parent,
    )


# ---------------------------------------------------------------------------
# 4. Build OwO Terminal — R1 "Cyberdeck Wedge Pro"
# ---------------------------------------------------------------------------

def build_owo_terminal_r1(mats):
    root = bpy.data.objects.new("OwO_Terminal_R1_Root", None)
    link_obj(root)

    W = TERM_W
    D = TERM_D
    CY = D * 0.5  # +43.0 mm (front dock face at Y = 0.0, rear I/O face at Y = 86.0)

    # 1. Recessed 1.0 mm silicone foot pad (Z = 0.0..1.05 mm)
    make_chamfered_slab(
        "Term_SiliconeFoot", width=W - 8.0, depth=D - 8.0,
        z0=0.0, z1=1.08, radius=3.0, chamfer_bot=0.25,
        center_y=CY, mat=mats["silicone"], parent=root,
    )

    # 2. 5.0 mm chamfered satin-brass Weighted Base plinth (Z = 1.0..6.0 mm)
    make_chamfered_slab(
        "Term_BrassBase", width=W, depth=D,
        z0=1.0, z1=6.0, radius=TERM_CORNER_R, chamfer_bot=1.0, chamfer_top=0.60,
        center_y=CY, mat=mats["brass"], parent=root,
    )

    # 3. 2.5 mm smoky translucent PC RGB Diffuser Rim (Z = 6.0..8.5 mm, 0.6 mm inset)
    make_chamfered_slab(
        "Term_DiffuserRim", width=W - 1.2, depth=D - 1.2,
        z0=5.95, z1=8.55, radius=TERM_CORNER_R - 0.5, chamfer_bot=0.18, chamfer_top=0.18,
        center_y=CY, mat=mats["diffuser"], parent=root,
    )
    make_chamfered_slab(
        "Term_RGB_Core", width=W - 3.8, depth=D - 3.8,
        z0=6.35, z1=8.15, radius=TERM_CORNER_R - 1.2,
        center_y=CY, mat=mats["led_core"], parent=root,
    )

    # 4. Bead-Blasted Matte-Black 6061-T6 Aluminum Upper Shell (Z = 8.5..70.0 mm)
    # Start from exact R4.2 rounded-corner block matching Brass Base, then intersect
    # with the exact chamfered (Y, Z) Raised-Ledge + 32.0 deg Ramp silhouette!
    shell = make_chamfered_slab(
        "Term_AluminumShell", width=W, depth=D,
        z0=8.5, z1=CROWN_Z, radius=TERM_CORNER_R, chamfer_bot=0.38, chamfer_top=0.85,
        center_y=CY, mat=mats["al_black"], parent=root,
    )

    # Exact (Y, Z) silhouette profile with crisp CNC bevels at every break line:
    # - Front lip chamfer: (0.0, 19.35) -> (0.65, 20.0)
    # - Dock lip flat: (0.65, 20.0) -> (13.45, 20.0)
    # - Crisp inner step fillet: (13.45, 20.0) -> (14.0, 20.55)
    # - Raised Sightline Ledge vertical riser: (14.0, 20.55) -> (14.0, 35.30)
    # - Ledge brow chamfer onto 32.0 deg ramp: (14.0, 35.30) -> (14.65, 36.406)
    # - 32.0 deg display ramp: Z(y) = 36.0 + (y - 14.0) * tan(32 deg)
    # - Rear crown crest chamfer: (CROWN_START_Y - 0.70, Z(CROWN_START_Y - 0.70)) -> (CROWN_START_Y + 0.55, 70.0)
    def ramp_z(y_mm):
        return LEDGE_TOP_Z + (y_mm - DOCK_LIP_Y) * math.tan(RAMP_RAD)

    yz_profile = [
        (-2.0, 8.0),
        (D + 2.0, 8.0),
        (D + 2.0, CROWN_Z + 1.0),
        (CROWN_START_Y + 0.60, CROWN_Z),
        (CROWN_START_Y - 0.75, ramp_z(CROWN_START_Y - 0.75)),
        (DOCK_LIP_Y + 0.65, ramp_z(DOCK_LIP_Y + 0.65)),
        (DOCK_LIP_Y, LEDGE_TOP_Z - 0.70),
        (DOCK_LIP_Y, DOCK_LIP_Z + 0.55),
        (DOCK_LIP_Y - 0.55, DOCK_LIP_Z),
        (0.65, DOCK_LIP_Z),
        (0.0, DOCK_LIP_Z - 0.65),
        (-2.0, DOCK_LIP_Z - 0.65),
    ]
    profile_solid = make_extruded_yz_profile(
        "Term_ProfileClip", yz_profile, x_min=-(W * 0.5 + 2.0), x_max=+(W * 0.5 + 2.0)
    )
    apply_boolean(shell, profile_solid, "INTERSECT")

    # Add crisp 0.80 mm 45-degree CNC side chamfers along the ±X edges of:
    # (a) the 32.0 deg display ramp, and (b) the front 20.0 mm dock lip!
    cham = 0.80
    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        # Ramp side chamfer cutter aligned to 32.0 deg slope
        ramp_mid_y = 0.5 * (DOCK_LIP_Y + CROWN_START_Y)
        ramp_mid_z = 0.5 * (LEDGE_TOP_Z + CROWN_Z)
        # Normal to ramp is (0, -sin(RAMP_RAD), cos(RAMP_RAD))
        # Position a 45-deg rotated bar along the exact X = ±W/2 edge on the ramp
        n_ramp = Vector((0.0, -math.sin(RAMP_RAD), math.cos(RAMP_RAD)))
        edge_mid = Vector((side_sign * (W * 0.5), ramp_mid_y, ramp_mid_z))
        # Shift diagonally outward by (bar_half_diag - cham/sqrt(2)) so it trims exact 0.80 mm chamfer
        bar_w = 4.0
        shift_out = (bar_w * 0.5 * math.sqrt(2.0)) - (cham / math.sqrt(2.0))
        diag_dir = (Vector((side_sign, 0.0, 0.0)) + n_ramp).normalized()
        bar_pos = edge_mid + diag_dir * shift_out
        # Build rotated box in ramp local frame: local Y along ramp, local Z along n_ramp
        rot_ramp = Euler((RAMP_RAD, 0.0, 0.0), "XYZ").to_matrix()
        rot_45 = Euler((0.0, side_sign * math.radians(45.0), 0.0), "XYZ").to_matrix()
        rot_final = (rot_ramp @ rot_45).to_euler("XYZ")
        cham_cut = make_box(
            f"RampSideCham_{tag}",
            size_xyz=(bar_w, RAMP_SLOPE_LEN + 3.0, bar_w),
            loc_xyz=(bar_pos.x, bar_pos.y, bar_pos.z),
            rot_euler=rot_final,
        )
        apply_boolean(shell, cham_cut, "DIFFERENCE")

        # Front dock lip ±X top chamfer (Y = 0..14.0, Z = 20.0)
        lip_pos = Vector((
            side_sign * (W * 0.5 + shift_out / math.sqrt(2.0)),
            DOCK_LIP_Y * 0.5,
            DOCK_LIP_Z + shift_out / math.sqrt(2.0),
        ))
        lip_cut = make_box(
            f"LipSideCham_{tag}",
            size_xyz=(bar_w, DOCK_LIP_Y + 2.0, bar_w),
            loc_xyz=(lip_pos.x, lip_pos.y, lip_pos.z),
            rot_euler=(0.0, side_sign * math.radians(45.0), 0.0),
        )
        apply_boolean(shell, lip_cut, "DIFFERENCE")

    # 5. Subtle sculptural horizontal accent reveal on the vertical 20 -> 36 mm Raised Ledge
    ledge_groove = make_stadium_prism(
        "Ledge_ShadowGroove", width=52.0, height=1.5, depth=2.2, axis="Y",
        loc_xyz=(0.0, DOCK_LIP_Y, 28.0), bevel=0.16,
    )
    apply_boolean(shell, ledge_groove, "DIFFERENCE")

    # 6. Signature CNC Horizontal Flank Tactical Ribs (both ±X flanks)
    # 1 lower continuous rib spanning dock-to-rear (Z = 14.0 mm) + 9 stacked wedge ribs!
    rib_z_levels = [14.0, 23.0, 27.6, 32.2, 36.8, 41.4, 46.0, 50.6, 55.2, 59.8]
    rib_h = 1.95
    rib_depth = 1.55
    y_back_lim = D - 6.0
    for idx, rz in enumerate(rib_z_levels):
        if rz < 18.0:
            y_front_lim = 6.2
        elif rz + 5.0 <= LEDGE_TOP_Z:
            y_front_lim = DOCK_LIP_Y + 4.8
        else:
            # Stay cleanly 5.2 mm behind the 32.0 deg ramp face
            y_front_lim = DOCK_LIP_Y + ((rz + 5.2) - LEDGE_TOP_Z) / math.tan(RAMP_RAD) + 2.2
        rib_len = y_back_lim - y_front_lim
        if rib_len < 13.0:
            continue
        rib_cy = 0.5 * (y_front_lim + y_back_lim)
        for side_sign, side_tag in ((-1.0, "L"), (+1.0, "R")):
            cutter = make_stadium_prism(
                f"RibCut_{side_tag}_{idx}",
                width=rib_len, height=rib_h, depth=rib_depth * 2.0,
                axis="X",
                loc_xyz=(side_sign * (W * 0.5), rib_cy, rz),
                bevel=0.18,
            )
            apply_boolean(shell, cutter, "DIFFERENCE")

    # 7. Front 20 mm Dock Wall: 1.0 mm CNC alignment step + 4-pin gold Mill-Max 829 pogo + 2x N52 magnets
    dock_pocket_cut = make_box(
        "Dock_AlignStepCut",
        size_xyz=(73.4, 2.0, 9.8),
        loc_xyz=(0.0, 0.0, 14.6),
        bevel=0.22, bevel_segs=1,
    )
    apply_boolean(shell, dock_pocket_cut, "DIFFERENCE")

    # Pogo carrier (matte PEEK) + 4 spring gold pins
    make_box(
        "Dock_PogoCarrier",
        size_xyz=(14.4, 1.4, 4.2),
        loc_xyz=(0.0, 1.15, POGO_Z),
        bevel=0.18, mat=mats["insulator"], parent=root,
    )
    pogo_tips = []
    for i, px in enumerate((-3.81, -1.27, +1.27, +3.81)):
        make_cylinder(
            f"Dock_PogoBarrel_{i}", diameter=1.38, length=1.6, axis="Y",
            loc_xyz=(px, 0.45, POGO_Z), bevel=0.10,
            mat=mats["gold"], parent=root,
        )
        tip = make_cylinder(
            f"Dock_PogoTip_{i}", diameter=0.88, length=1.55, axis="Y",
            loc_xyz=(px, -0.45, POGO_Z), bevel=0.30,
            mat=mats["gold"], parent=root,
        )
        pogo_tips.append(tip)

    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        mx = side_sign * 22.0
        mag_cut = make_cylinder(
            f"Dock_MagCut_{tag}", diameter=6.35, length=3.0, axis="Y",
            loc_xyz=(mx, 1.6, POGO_Z),
        )
        apply_boolean(shell, mag_cut, "DIFFERENCE")
        make_cylinder(
            f"Dock_Magnet_{tag}", diameter=6.0, length=2.4, axis="Y",
            loc_xyz=(mx, 2.05, POGO_Z), bevel=0.18,
            mat=mats["nickel"], parent=root,
        )

    # 8. Rear 70 mm Wall: Dual USB-C ports + Tall CNC Slotted Acoustic Grille
    add_usbc_port_assembly(
        "Term_USBC_Host", x_mm=-14.0, y_face_mm=D, z_mm=12.6,
        facing_sign=+1.0, body_to_cut=shell, mats=mats, parent=root,
    )
    add_usbc_port_assembly(
        "Term_USBC_Hub1", x_mm=+14.0, y_face_mm=D, z_mm=12.6,
        facing_sign=+1.0, body_to_cut=shell, mats=mats, parent=root,
    )

    bay_cut = make_box(
        "Rear_AcousticBayCut",
        size_xyz=(58.0, 8.0, 36.0),
        loc_xyz=(0.0, D - 2.6, 43.0),
        bevel=0.45, bevel_segs=1,
    )
    apply_boolean(shell, bay_cut, "DIFFERENCE")

    grille_plate = make_box(
        "Rear_AcousticGrillePlate",
        size_xyz=(57.4, 1.6, 35.4),
        loc_xyz=(0.0, D - 1.6, 43.0),
        bevel=0.12, mat=mats["al_black"], parent=root,
    )
    for r in range(10):
        sz = 28.0 + r * 3.35
        for col_x in (-13.6, +13.6):
            slot_cut = make_stadium_prism(
                f"SlotCut_{r}_{col_x}",
                width=23.4, height=1.95, depth=4.0, axis="Y",
                loc_xyz=(col_x, D - 1.6, sz),
            )
            apply_boolean(grille_plate, slot_cut, "DIFFERENCE")
    finalize_cad_shading(grille_plate, 28.0)

    make_box(
        "Rear_AcousticMesh", size_xyz=(56.4, 0.5, 34.8),
        loc_xyz=(0.0, D - 3.6, 43.0), mat=mats["acoustic_mesh"], parent=root,
    )
    make_cylinder(
        "Rear_SpeakerCone", diameter=32.0, length=1.2, axis="Y",
        loc_xyz=(-14.5, D - 4.6, 43.0), mat=mats["speaker_cone"], parent=root,
    )
    make_stadium_prism(
        "Rear_PassiveRadiator", width=26.0, height=22.0, depth=1.2, axis="Y",
        loc_xyz=(+14.5, D - 4.6, 43.0), mat=mats["speaker_cone"], parent=root,
    )

    # 9. Flush 2.41" BOE B024JMV-N50-6DP0 4:3 AMOLED on the exact 32.0 deg Ramp
    disp_y = DOCK_LIP_Y + DISP_S_CENTER * math.cos(RAMP_RAD)
    disp_z = LEDGE_TOP_Z + DISP_S_CENTER * math.sin(RAMP_RAD)
    n_vec = Vector((0.0, -math.sin(RAMP_RAD), math.cos(RAMP_RAD)))
    disp_rot = Euler((RAMP_RAD, 0.0, 0.0), "XYZ")

    # Precision 0.65 mm CNC pocket with 0.25 mm dark hairline reveal around flush cover glass
    pocket_center = Vector((0.0, disp_y, disp_z)) - n_vec * 0.12
    glass_pocket_cut = make_box(
        "AMOLED_PocketCut",
        size_xyz=(GLASS_W + 0.55, GLASS_H + 0.55, 1.5),
        loc_xyz=(pocket_center.x, pocket_center.y, pocket_center.z),
        rot_euler=disp_rot,
        bevel=0.16, bevel_segs=1,
    )
    apply_boolean(shell, glass_pocket_cut, "DIFFERENCE")

    # Finalize razor-sharp CNC shading AFTER all Booleans!
    finalize_cad_shading(shell, 25.0)

    # Dark gasket bed under flush glass
    gasket_pos = Vector((0.0, disp_y, disp_z)) - n_vec * 0.58
    make_box(
        "AMOLED_GasketBed",
        size_xyz=(GLASS_W + 0.45, GLASS_H + 0.45, 0.25),
        loc_xyz=(gasket_pos.x, gasket_pos.y, gasket_pos.z),
        rot_euler=disp_rot,
        mat=mats["insulator"], parent=root,
    )

    # Flush glossy pure-black optical cover glass (51.56 x 38.72 mm)
    glass_pos = Vector((0.0, disp_y, disp_z)) - n_vec * 0.26
    glass_obj = make_box(
        "AMOLED_CoverGlass",
        size_xyz=(GLASS_W, GLASS_H, 0.52),
        loc_xyz=(glass_pos.x, glass_pos.y, glass_pos.z),
        rot_euler=disp_rot,
        bevel=0.08, bevel_segs=2,
        mat=mats["glass"], parent=root,
    )

    # Active 48.96 x 36.72 mm pure-black emissive AMOLED plane (0.04 mm proud of glass face for zero Z-fighting)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw_a = ACTIVE_W * 0.5 * MM
    hh_a = ACTIVE_H * 0.5 * MM
    v0 = bm.verts.new((-hw_a, -hh_a, 0.0))
    v1 = bm.verts.new((+hw_a, -hh_a, 0.0))
    v2 = bm.verts.new((+hw_a, +hh_a, 0.0))
    v3 = bm.verts.new((-hw_a, +hh_a, 0.0))
    face = bm.faces.new((v0, v1, v2, v3))
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    screen_mesh = bpy.data.meshes.new("AMOLED_ActiveScreen")
    bm.to_mesh(screen_mesh)
    bm.free()
    screen_obj = bpy.data.objects.new("AMOLED_ActiveScreen", screen_mesh)
    screen_pos = Vector((0.0, disp_y, disp_z)) + n_vec * 0.04
    screen_obj.location = (screen_pos.x * MM, screen_pos.y * MM, screen_pos.z * MM)
    screen_obj.rotation_euler = disp_rot
    screen_obj.data.materials.append(mats["amoled"])
    link_obj(screen_obj, parent=root)

    return root, shell, screen_obj, glass_obj, pogo_tips


# ---------------------------------------------------------------------------
# 5. Build Detachable OwO Pad (75.0 x 56.6 x 20.0 mm + 3x XDA PBT Keycaps)
# ---------------------------------------------------------------------------

def make_xda_keycap(name, loc_xyz, mat, parent):
    """Sculpted blank stealth matte-black XDA PBT keycap (18.1 mm base, 8.6 mm tall, concave dish)."""
    bm = bmesh.new()
    base_w = 18.1
    top_w = 14.3
    h = 8.6
    levels = [
        (0.0, base_w, 1.5),
        (1.4, 17.8, 1.6),
        (4.8, 16.5, 1.9),
        (7.5, 15.1, 2.2),
        (h, top_w, 2.4),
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

    # Concave spherical XDA dish: rim at Z = 28.2 mm, dish center at Z = 27.60 mm (matches HAND_README)
    dish_steps = [
        (0.86, -0.14),
        (0.65, -0.34),
        (0.40, -0.50),
        (0.18, -0.58),
    ]
    prev_ring = rings[-1]
    for scale_f, z_dip in dish_steps:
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


def build_owo_pad(mats):
    rig = bpy.data.objects.new("OwO_Pad_Rig", None)
    link_obj(rig)

    W, D, CY = PAD_W, PAD_D, PAD_CY

    # 1. Recessed 1.0 mm silicone foot pad
    make_chamfered_slab(
        "Pad_SiliconeFoot", width=W - 7.0, depth=D - 7.0,
        z0=0.0, z1=1.08, radius=2.5, chamfer_bot=0.25,
        center_y=CY, mat=mats["silicone"], parent=rig,
    )

    # 2. 3.5 mm chamfered satin-brass plinth (Z = 1.0..4.5 mm)
    make_chamfered_slab(
        "Pad_BrassBase", width=W, depth=D,
        z0=1.0, z1=4.5, radius=3.0, chamfer_bot=0.85, chamfer_top=0.45,
        center_y=CY, mat=mats["brass"], parent=rig,
    )

    # 3. 2.2 mm smoky PC RGB Diffuser Rim (Z = 4.5..6.7 mm)
    make_chamfered_slab(
        "Pad_DiffuserRim", width=W - 1.1, depth=D - 1.1,
        z0=4.45, z1=6.75, radius=2.6, chamfer_bot=0.18, chamfer_top=0.18,
        center_y=CY, mat=mats["diffuser"], parent=rig,
    )
    make_chamfered_slab(
        "Pad_RGB_Core", width=W - 3.6, depth=D - 3.6,
        z0=4.80, z1=6.40, radius=2.0,
        center_y=CY, mat=mats["led_core"], parent=rig,
    )

    # 4. Bead-blasted matte-black 6061 aluminum upper shell (Z = 6.7..20.0 mm)
    pad_shell = make_chamfered_slab(
        "Pad_AluminumShell", width=W, depth=D,
        z0=6.7, z1=20.0, radius=3.0, chamfer_bot=0.35, chamfer_top=0.90,
        center_y=CY, mat=mats["al_black"], parent=rig,
    )

    # Recessed 3-key switch well
    well_cut = make_box(
        "Pad_KeyWellCut", size_xyz=(58.8, 20.6, 3.0),
        loc_xyz=(0.0, CY, 20.1), bevel=0.45, bevel_segs=2,
    )
    apply_boolean(pad_shell, well_cut, "DIFFERENCE")

    make_box(
        "Pad_SwitchPlate", size_xyz=(58.2, 20.0, 0.8),
        loc_xyz=(0.0, CY, 18.3), mat=mats["al_recess"], parent=rig,
    )

    key_base_z = KEY_TOP_Z - 8.6  # 19.6 mm -> keycap rim at 28.2 mm
    keycaps = []
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        make_box(
            f"Pad_KeyRGB_{i}", size_xyz=(15.4, 15.4, 0.9),
            loc_xyz=(kx, CY, 19.05), bevel=0.2,
            mat=mats["key_rgb"], parent=rig,
        )
        kc = make_xda_keycap(
            f"Pad_Keycap_{i}", loc_xyz=(kx, CY, key_base_z),
            mat=mats["pbt"], parent=rig,
        )
        keycaps.append(kc)

    # 5. Rear mating face (Y = 0.0 local): 4 gold Mill-Max target pads + 2x N52 magnets + standalone USB-C
    target_cut = make_box(
        "Pad_TargetStripCut", size_xyz=(13.6, 1.4, 3.8),
        loc_xyz=(0.0, -0.3, POGO_Z),
    )
    apply_boolean(pad_shell, target_cut, "DIFFERENCE")
    make_box(
        "Pad_TargetStrip", size_xyz=(13.4, 1.0, 3.6),
        loc_xyz=(0.0, -0.50, POGO_Z), bevel=0.15,
        mat=mats["insulator"], parent=rig,
    )
    for i, px in enumerate((-3.81, -1.27, +1.27, +3.81)):
        make_cylinder(
            f"Pad_TargetPad_{i}", diameter=1.75, length=0.55, axis="Y",
            loc_xyz=(px, -0.10, POGO_Z), bevel=0.06,
            mat=mats["gold"], parent=rig,
        )

    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        mx = side_sign * 22.0
        mag_cut = make_cylinder(
            f"Pad_MagCut_{tag}", diameter=6.35, length=2.8, axis="Y",
            loc_xyz=(mx, -0.8, POGO_Z),
        )
        apply_boolean(pad_shell, mag_cut, "DIFFERENCE")
        make_cylinder(
            f"Pad_Magnet_{tag}", diameter=6.0, length=2.2, axis="Y",
            loc_xyz=(mx, -1.10, POGO_Z), bevel=0.15,
            mat=mats["nickel"], parent=rig,
        )

    # Standalone rear USB-C port at X = -24.0 mm, Z = 9.2 mm (clean 1.3 mm aluminum bridge below left magnet!)
    add_usbc_port_assembly(
        "Pad_USBC_Standalone", x_mm=-24.0, y_face_mm=0.0, z_mm=9.2,
        facing_sign=+1.0, body_to_cut=pad_shell, mats=mats, parent=rig,
    )

    finalize_cad_shading(pad_shell, 26.0)
    return rig, pad_shell, keycaps


# ---------------------------------------------------------------------------
# 6. Realistic Braided Matte-Black USB-C Cable + Desk Environment
# ---------------------------------------------------------------------------

def build_braided_usbc_cable(mats):
    """Braided matte-black USB-C cable plugged cleanly into rear Host USB-C (-14, 86, 12.6)."""
    root = bpy.data.objects.new("Braided_USBC_Cable", None)
    link_obj(root)

    cx = -14.0
    cy_port = TERM_D  # 86.0 mm
    cz = 12.6

    # Stainless plug neck entering port slightly
    make_stadium_prism(
        "Cable_PlugNeck", width=8.2, height=2.5, depth=3.0, axis="Y",
        loc_xyz=(cx, cy_port + 0.5, cz), mat=mats["steel"], parent=root,
    )
    # Machined matte-black anodized aluminum USB-C plug hood (11.2 x 16.0 x 6.4 mm)
    make_stadium_prism(
        "Cable_PlugHood", width=11.2, height=6.2, depth=15.5, axis="Y",
        loc_xyz=(cx, cy_port + 8.8, cz), bevel=0.65,
        mat=mats["cable_hood"], parent=root,
    )
    # Subtle brass collar ring accent at base of plug hood (industrial craft touch!)
    make_stadium_prism(
        "Cable_BrassRing", width=11.35, height=6.35, depth=1.1, axis="Y",
        loc_xyz=(cx, cy_port + 1.6, cz), bevel=0.15,
        mat=mats["brass"], parent=root,
    )
    # Ribbed rubber strain relief boot (Y = 102.5..112.5 mm)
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

    # Smooth Bezier braided cord draping naturally onto felt mat (Z = 2.15 mm) and sweeping back-left!
    curve_data = bpy.data.curves.new("Cable_Cord_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 28
    curve_data.bevel_depth = 2.15 * MM   # Ø4.3 mm realistic braided USB-C cable
    curve_data.bevel_resolution = 8
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new("BEZIER")
    # Control points: (co_mm, handle_left_mm, handle_right_mm)
    # Exits straight from rear Host USB-C (-14, 110.5, 12.6), drapes smoothly onto felt mat,
    # and sweeps gracefully left into the hero frame's soft bokeh!
    pts = [
        ((-14.0, 110.5, 12.6), (-14.0, 102.0, 12.6), (-14.0, 122.0, 12.0)),
        ((-26.0, 132.0, 3.6),  (-18.0, 125.0, 7.2),  (-38.0, 140.0, 2.2)),
        ((-66.0, 148.0, 2.18), (-48.0, 144.0, 2.18), (-90.0, 152.0, 2.18)),
        ((-126.0, 162.0, 2.18), (-106.0, 156.0, 2.18), (-150.0, 172.0, 2.18)),
        ((-198.0, 212.0, -1.2), (-172.0, 188.0, 1.4), (-228.0, 240.0, -3.5)),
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
    """Woven charcoal felt desk mat (top Z = 0.0) on oiled dark walnut desk + deep bokeh horizon."""
    env = bpy.data.objects.new("Desk_Environment", None)
    link_obj(env)

    # 1. Woven charcoal felt desk mat (820 W x 380 D x 3.6 mm, top exactly at Z = 0.0 mm)
    # Rear edge at Y = +172 mm, right edge at X = +355 mm, left edge at X = -465 mm
    # so the warm walnut desk edge peeks gracefully behind the device in soft f/5.6 bokeh!
    make_chamfered_slab(
        "DeskMat_Felt", width=820.0, depth=380.0,
        z0=-3.6, z1=0.0, radius=18.0, chamfer_bot=0.4, chamfer_top=0.85,
        center_x=-55.0, center_y=-18.0, segments=12,
        mat=mats["felt_mat"], parent=env,
    )

    # 2. Dark oiled American walnut desk slab beneath the felt mat (Z = -28.0..-3.6 mm)
    make_chamfered_slab(
        "Desk_WalnutSurface", width=1800.0, depth=1050.0,
        z0=-28.0, z1=-3.6, radius=12.0, chamfer_top=1.2,
        center_x=0.0, center_y=120.0, segments=8,
        mat=mats["walnut"], parent=env,
    )

    # 3. Subtle out-of-focus studio architectural wall/riser far behind desk (pure bokeh depth)
    make_box(
        "Desk_FarMonitorRiser", size_xyz=(620.0, 140.0, 52.0),
        loc_xyz=(120.0, 440.0, 22.0), bevel=3.0,
        mat=mats["al_recess"], parent=env,
    )
    make_box(
        "Desk_BackWall", size_xyz=(3200.0, 20.0, 1400.0),
        loc_xyz=(0.0, 780.0, 460.0),
        mat=mats["backdrop"], parent=env,
    )
    return env


# ---------------------------------------------------------------------------
# 7. Lighting, World, Camera & Cycles METAL GPU Setup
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
    # Deep moody warm-cool editorial world so metallic chamfers gleam against stealth matte-black
    world = bpy.data.worlds.new("R1_EditorialWorld")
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
    ramp.color_ramp.elements[1].color = (0.036, 0.042, 0.054, 1.0)
    bg.inputs["Strength"].default_value = 0.24
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # 1. Primary Natural Cool-Daylight Studio Window Key (left-front-high, grazing side ribs & brass;
    #    calibrated for macro distance so felt stays rich charcoal & aluminum stays stealth #16181C!)
    add_area_light(
        "Key_WindowSoftbox",
        loc_mm=(-420.0, -140.0, 290.0),
        target_mm=(0.0, 12.0, 28.0),
        energy=3.8,
        size_x_mm=340.0,
        size_y_mm=240.0,
        color=(0.90, 0.95, 1.00),
        spread_deg=72.0,
    )

    # 2. Warm Golden-Hour Desk Rim Light (back-right, carving 70 mm crown, brass bevel & braided cable!)
    add_area_light(
        "Rim_WarmDeskEdge",
        loc_mm=(350.0, 260.0, 175.0),
        target_mm=(0.0, 28.0, 32.0),
        energy=3.4,
        size_x_mm=260.0,
        size_y_mm=150.0,
        color=(1.00, 0.78, 0.52),
        spread_deg=64.0,
    )

    # 3. Subtle Front-Right Fill Card (keeps shadow side & keycap sculpt readable without washing out)
    add_area_light(
        "Fill_RightCard",
        loc_mm=(320.0, -240.0, 150.0),
        target_mm=(0.0, -10.0, 24.0),
        energy=0.95,
        size_x_mm=320.0,
        size_y_mm=180.0,
        color=(0.96, 0.94, 0.90),
        spread_deg=100.0,
    )

    # 4. Crisp Grazing Overhead Hairline Strip (catches the raised 36 mm ledge chamfer & XDA keycap rims)
    add_area_light(
        "Top_EdgeStrip",
        loc_mm=(-40.0, 220.0, 360.0),
        target_mm=(0.0, 10.0, 28.0),
        energy=1.15,
        size_x_mm=380.0,
        size_y_mm=65.0,
        color=(0.94, 0.97, 1.00),
        spread_deg=62.0,
    )

    # 5. Subtle Warm Ambient Accent on Background Walnut Wood (rich photographic depth separation)
    add_area_light(
        "BG_WalnutAccent",
        loc_mm=(140.0, 340.0, 210.0),
        target_mm=(110.0, 235.0, 0.0),
        energy=2.6,
        size_x_mm=320.0,
        size_y_mm=180.0,
        color=(1.00, 0.76, 0.48),
        spread_deg=82.0,
    )

    # 6. Dedicated subtle jewelry-box accent light for Shot 3's exposed pogo dock + Pad rear USB-C
    dock_light = add_area_light(
        "Dock_DetailGlint",
        loc_mm=(-145.0, -18.0, 62.0),
        target_mm=(0.0, -16.0, 14.0),
        energy=0.45,
        size_x_mm=90.0,
        size_y_mm=50.0,
        color=(1.00, 0.95, 0.88),
        spread_deg=68.0,
    )
    dock_light.hide_render = True
    return dock_light


def configure_cycles_metal(scene, samples=96, width=1280, height=720, exposure=0.22):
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


def aim_camera(cam, loc_mm, target_mm, focus_mm=None, lens_mm=62.0, fstop=5.6):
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
# 8. Hand Integration, Collision Audit & Seated Sightline Verification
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


def append_and_place_hand(keycaps, pad_shell, term_shell, screen_obj):
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename=HAND_COLLECTION,
    )
    hand_root = bpy.data.objects[HAND_ROOT_NAME]
    hand_mesh = bpy.data.objects[HAND_MESH_NAME]
    coll = bpy.data.collections.get(HAND_COLLECTION)
    if coll and coll.name not in [c.name for c in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(coll)

    # Calibrate warm natural skin shading under our editorial lighting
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

    # Position hand root directly over Key 2 center (0.0, PAD_CY, 0.0)
    hand_root.location = (0.0, PAD_CY * MM, 0.0)
    hand_root.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    # Check fingertip contact & ensure 0 overlaps with <0.25 mm kiss!
    deps = bpy.context.evaluated_depsgraph_get()
    hand_bvh = build_bvh(hand_mesh, deps)
    total_key_ov = sum(len(hand_bvh.overlap(build_bvh(kc, deps))) for kc in keycaps)
    if total_key_ov > 0:
        # Lift incrementally in 0.04 mm steps until 0 overlaps
        for step in range(1, 20):
            hand_root.location.z = step * 0.04 * MM
            bpy.context.view_layer.update()
            deps = bpy.context.evaluated_depsgraph_get()
            hand_bvh = build_bvh(hand_mesh, deps)
            if sum(len(hand_bvh.overlap(build_bvh(kc, deps))) for kc in keycaps) == 0:
                break

    # Full telemetry audit: keycap gaps, overlaps, desk clearance, upright & slouched sightlines!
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
    wrist_min_z = round(min(v.z / MM for v in hand_verts), 2)
    knuckle_max_z = round(max(v.z / MM for v in hand_verts), 2)
    fwd_tip_y = round(max(v.y / MM for v in hand_verts), 2)

    # Exact apples-to-apples seated sightline math matching render_hand_scale.py!
    sverts = get_eval_world_verts(screen_obj, deps)
    s_ymin = min(v.y / MM for v in sverts)
    s_ymax = max(v.y / MM for v in sverts)
    s_zmin = min(v.z / MM for v in sverts)
    s_zmax = max(v.z / MM for v in sverts)

    in_cone = [v for v in hand_verts if -28.0 <= (v.x / MM) <= 28.0]
    key2_y = PAD_CY  # -28.3 mm

    def compute_sightline(eye_back_mm, eye_z_mm):
        eye_y = key2_y - eye_back_mm
        min_margin = 999.0
        blocker = None
        for hv in in_cone:
            vy, vz = hv.y / MM, hv.z / MM
            if eye_y < vy < s_ymin:
                t = (vy - eye_y) / (s_ymin - eye_y)
                ray_z = eye_z_mm + t * (s_zmin - eye_z_mm)
                margin = ray_z - vz
                if margin < min_margin:
                    min_margin = margin
                    blocker = (round(hv.x / MM, 1), round(vy, 1), round(vz, 1), round(ray_z, 1))
        return round(min_margin, 2), blocker

    upright_margin, upright_pt = compute_sightline(450.0, 420.0)
    slouch_margin, slouch_pt = compute_sightline(500.0, 320.0)

    report = {
        "hand_z_offset_mm": round(hand_root.location.z / MM, 3),
        "key_metrics": key_metrics,
        "pad_overlaps": pad_ov,
        "term_overlaps": term_ov,
        "wrist_min_z_mm": wrist_min_z,
        "knuckle_max_z_mm": knuckle_max_z,
        "fwd_fingertip_y_mm": fwd_tip_y,
        "active_screen_y_mm": [round(s_ymin, 2), round(s_ymax, 2)],
        "active_screen_z_mm": [round(s_zmin, 2), round(s_zmax, 2)],
        "fwd_tip_to_screen_bottom_dy_mm": round(s_ymin - fwd_tip_y, 2),
        "upright_420mm_sightline_mm": upright_margin,
        "upright_limiting_pt": upright_pt,
        "slouched_320mm_sightline_mm": slouch_margin,
        "slouched_limiting_pt": slouch_pt,
    }
    print("[AUDIT] Hand & Sightline Telemetry:")
    print(json.dumps(report, indent=2))
    return hand_root, hand_mesh, report


# ---------------------------------------------------------------------------
# 9. Main Orchestrator — Render All 3 Photorealistic Shots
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

    # Reset clean factory scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    tex_path = os.path.join(TMP_DIR, "amoled_r1_1200x900.png")
    generate_amoled_texture(tex_path)
    print(f"[Texture] Generated 1200x900 pure-black AMOLED art -> {tex_path}")

    mats = create_materials(tex_path)

    # Build desk environment, hardware & braided USB-C cable
    build_realistic_desk_environment(mats)
    term_root, term_shell, screen_obj, glass_obj, pogo_tips = build_owo_terminal_r1(mats)
    pad_rig, pad_shell, keycaps = build_owo_pad(mats)
    build_braided_usbc_cable(mats)

    dock_light = setup_studio_lighting_and_world(scene)
    configure_cycles_metal(scene, samples=samples, width=1280, height=720, exposure=-0.15)
    cam = create_camera(scene)

    # Append & audit MediumRightHand once while Pad is docked
    hand_root, hand_mesh, audit = append_and_place_hand(keycaps, pad_shell, term_shell, screen_obj)
    with open(os.path.join(TMP_DIR, "audit_telemetry.json"), "w") as f:
        json.dump(audit, f, indent=2)

    # Helper to toggle pogo tips (retracted flush when docked, extended when detached)
    def set_pogo_extended(extended):
        y_pos = -0.45 if extended else +0.35
        for tip in pogo_tips:
            tip.location.y = y_pos * MM

    # ------------------------------------------------------------------
    # SHOT 1: 01-hero-desk.png — Dramatic Photoreal 3/4 Desk Hero
    # ------------------------------------------------------------------
    if only is None or "1" in only:
        set_collection_visible(HAND_COLLECTION, False)
        dock_light.hide_render = True
        pad_rig.location = (0.0, 0.0, 0.0)
        pad_rig.rotation_euler = (0.0, 0.0, 0.0)
        set_pogo_extended(False)
        bpy.context.view_layer.update()

        aim_camera(
            cam,
            loc_mm=(-234.0, -252.0, 156.0),
            target_mm=(-4.0, 16.0, 29.0),
            focus_mm=(0.0, 26.0, 44.0),
            lens_mm=58.0,
            fstop=5.6,
        )
        scene.render.filepath = os.path.join(OUT_DIR, "01-hero-desk.png")
        print(f"[Render 1/3] Rendering {scene.render.filepath} ...")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 2: 02-hand-in-use.png — Realistic Seated-Perspective 3/4 Hand-in-Use
    # ------------------------------------------------------------------
    if only is None or "2" in only:
        set_collection_visible(HAND_COLLECTION, True)
        dock_light.hide_render = True
        pad_rig.location = (0.0, 0.0, 0.0)
        pad_rig.rotation_euler = (0.0, 0.0, 0.0)
        set_pogo_extended(False)
        bpy.context.view_layer.update()

        # Realistic seated user's slightly-left 3/4 eye angle proving zero knuckle occlusion!
        aim_camera(
            cam,
            loc_mm=(-208.0, -338.0, 238.0),
            target_mm=(-4.0, -14.0, 35.0),
            focus_mm=(0.0, 16.0, 42.0),
            lens_mm=52.0,
            fstop=5.6,
        )
        scene.render.filepath = os.path.join(OUT_DIR, "02-hand-in-use.png")
        print(f"[Render 2/3] Rendering {scene.render.filepath} ...")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 3: 03-detached-pad.png — Elevated 3/4 Detached Magnetic Pogo Dock
    # ------------------------------------------------------------------
    if only is None or "3" in only:
        set_collection_visible(HAND_COLLECTION, False)
        dock_light.hide_render = False
        # Pop OwO Pad ~42 mm forward along -Y and angle +20 deg CCW so its rear face
        # (4 gold Mill-Max target pads, 2x N52 magnets, standalone rear USB-C at X=-24)
        # turns cleanly toward the elevated left-side 3/4 camera alongside Terminal's pogo dock!
        pad_rig.location = (-8.0 * MM, -42.0 * MM, 0.0)
        pad_rig.rotation_euler = (0.0, 0.0, math.radians(+20.0))
        set_pogo_extended(True)
        bpy.context.view_layer.update()

        aim_camera(
            cam,
            loc_mm=(-322.0, -40.0, 166.0),
            target_mm=(-4.0, -10.0, 26.0),
            focus_mm=(0.0, -6.0, 18.0),
            lens_mm=54.0,
            fstop=5.6,
        )
        scene.render.filepath = os.path.join(OUT_DIR, "03-detached-pad.png")
        print(f"[Render 3/3] Rendering {scene.render.filepath} ...")
        bpy.ops.render.render(write_still=True)

    # Save assembled .blend in temp directory for reproducibility
    blend_out = os.path.join(TMP_DIR, "r01_cyberdeck_wedge_pro.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print(f"[Done] Saved blend -> {blend_out}")


if __name__ == "__main__":
    main()
