"""
OwO Terminal + OwO Pad — Buildable Finalist R1: "Cyberdeck Wedge Pro"
6-Stage Step-by-Step Blowout & Exploded Assembly Engineering Renderer
(Blender 5.2.1 LTS, Cycles METAL GPU, 64 samples + OpenImageDenoise,
AgX - Medium High Contrast, 1280x720 PNG).

Exact datasheet millimeter scale (1 mm = 0.001 m) matching locked R1 geometry:
  - OwO Terminal ("Cyberdeck Wedge Pro"): 78.0 W x 86.0 D mm, 20 -> 36 -> 70 mm
    * Silicone foot pad (1.0 mm) + 4x M2.5 Torx countersunk fasteners
    * CNC 5.0 mm C360 satin-brass Weighted Base w/ internal pocket & bosses
    * Continuous hollow 2.5 mm smoky PC Diffuser Rim w/ RGB light-guide channel
    * Single Modular Motherboard (1.6 mm matte-green ENIG FR-4, 70 x 76 mm)
      populated with exact datasheet-sized Tier-1 ICs, connectors & passives:
        - ESP32-S3-WROOM-1-N16R8 (18.0 x 25.5 x 3.1 mm, antenna -> Diffuser Rim)
        - Microchip USB2514B (6x6) + 24 MHz crystal
        - Silicon Labs CP2102N (4x4) + 2x MMBT3904
        - ADI MAX98357A (3x3) + 470 uF radial cap + 2-pin JST-PH speaker header
        - TI LM27762DSSR (3x2), TI TPS562201 + 4x4 inductor, 3x TI TPS2553,
          TI TPS7A2033, 3x ST USBLC6-2SC6, TI SN74LV1T34, TI DRV5032 Hall sensor
        - 6x SK6812MINI-E perimeter RGB LEDs (cyan -> warm amber)
        - 2x GCT USB4105 rear stainless USB-C receptacles (8.94 x 7.3 x 3.26 mm)
        - Hirose FH35C-45S-0.3SHW(50) 45-pin 0.3 mm ZIF connector
        - Front Mill-Max 829-22-004 4-pin R/A spring pogo header + 2x Ø6x3 N52
    * Sealed Acoustic Chamber (~142.2 cm^3 above Z = 16.5 mm bulkhead):
        - Isolation bulkhead plate + black EPDM O-ring face seal + wire grommet
        - Dayton Audio DMA58-PR (56x56 mm passive radiator w/ tuned mass plate)
        - Dayton Audio DMA45-4 (46x46x26.1 mm driver + copper coil/cone + EPDM gasket)
        - 2-wire twisted JST-PH speaker lead
    * Hollow CNC bead-blasted matte-black 6061-T6 aluminum upper shell
      (20 mm dock lip -> 36 mm ledge -> 32 deg display ramp -> 70 mm crown,
      10x flank tactical ribs, 20-slot rear acoustic grille, zero buttons)
    * 2.41" BOE B024JMV-N50-6DP0 bare AMOLED (51.56 x 38.72 x 0.90 mm) +
      gold-copper static 45-pin FPC tail + VHB perimeter gasket + flush pure-black
      optical cover glass (48.96 x 36.72 mm active glowing OLED)
  - Detachable OwO Pad (75.0 x 56.6 x 20.0 mm / 28.2 mm keycap tops):
    * Silicone foot + 4x M2 Torx screws + 3.5 mm satin-brass Weighted Base
    * Hollow 2.2 mm smoky PC Diffuser Rim
    * 1.6 mm matte-green FR-4 PCB w/ RP2040 (7x7), GD25Q16E, TPS2116, TS3USB221A,
      TPS7A2033, 2x USBLC6, SN74LV1T34, 3x underside Kailh CPG151101S11 hot-swap
      sockets, 6x SK6812MINI-E LEDs, rear GCT USB4105 standalone USB-C, flush
      Mill-Max 399 4-pin gold target strip & 2x Ø6x3 mm N52 magnets
    * 1.5 mm matte-black FR-4 switch plate + Poron acoustic foam
    * 3x TTC Silent Bluish White V2 switches (clear top + bluish-white stem!)
    * Hollow CNC matte-black 6061 aluminum upper housing
    * 3x sculpted blank matte-black XDA PBT keycaps

Outputs (docs/blowout/r01-cyberdeck-wedge-pro/):
  1. 01-full-blowout.png
  2. 02-step1-base-acoustics.png
  3. 03-step2-motherboard-dock.png
  4. 04-step3-shell-display.png
  5. 05-step4-owo-pad-blowout.png
  6. 06-step5-final-dock.png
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

MM = 0.001

REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
OUT_DIR = os.path.join(REPO_ROOT, "docs/blowout/r01-cyberdeck-wedge-pro")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blowout-r01")

# Locked R1 dimensional parameters (mm)
TERM_W = 78.0
TERM_D = 86.0
TERM_CY = TERM_D * 0.5  # +43.0 mm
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
RAMP_NORMAL = Vector((0.0, -math.sin(RAMP_RAD), math.cos(RAMP_RAD)))

# Verified BOE B024JMV-N50-6DP0 2.41" 4:3 AMOLED
GLASS_W = 51.56
GLASS_H = 38.72
ACTIVE_W = 48.96
ACTIVE_H = 36.72
DISP_S_CENTER = 29.5

# OwO Pad shared standard
PAD_W = 75.0
PAD_D = 56.6
PAD_CY = -PAD_D * 0.5  # -28.3 mm
KEY_PITCH = 19.05
KEY_TOP_Z = 28.2
POGO_Z = 14.8


# ---------------------------------------------------------------------------
# 1. Pure-Black AMOLED Texture Generator (1200x900)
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
    W, H = 1200, 900
    buf = bytearray(W * H * 3)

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
                    blend_px(x, y, col, min(1.0, max(0.0, 0.5 - d)))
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
                            cur_x + gx * scale, y + gy * scale,
                            cur_x + (gx + 1) * scale, y + (gy + 1) * scale, col,
                        )
            cur_x += (5 + spacing) * scale

    bk, th, m = 46, 4, 36
    for (x0, y0, dx, dy, col) in [
        (m, m, 1, 1, CYAN_DIM),
        (W - m, m, -1, 1, AMBER_DIM),
        (m, H - m, 1, -1, CYAN_DIM),
        (W - m, H - m, -1, -1, AMBER_DIM),
    ]:
        fill_rect(min(x0, x0 + dx * bk), y0, max(x0, x0 + dx * bk), y0 + th, col)
        fill_rect(x0, min(y0, y0 + dy * bk), x0 + th, max(y0, y0 + dy * bk), col)

    draw_circle(84, 92, 11, CYAN, glow_r=26, glow_col=CYAN, glow_str=0.45)
    draw_circle(84, 92, 5, CYAN_CORE)
    draw_text("OwO R1", 118, 70, 6, WHITE, spacing=1)
    draw_circle(356, 91, 6, AMBER, glow_r=14, glow_col=AMBER, glow_str=0.4)
    draw_text("WEDGE PRO", 386, 70, 6, CYAN, spacing=1)
    draw_text("142cc", 936, 70, 6, AMBER_BRIGHT, spacing=1)

    for x in range(72, W - 72):
        t = (x - 72) / (W - 144)
        c = (
            int(CYAN_DIM[0] * (1 - t) + AMBER_DIM[0] * t),
            int(CYAN_DIM[1] * (1 - t) + AMBER_DIM[1] * t),
            int(CYAN_DIM[2] * (1 - t) + AMBER_DIM[2] * t),
        )
        fill_rect(x, 134, x + 1, 137, c)

    eye_y = 398
    eye_rx, eye_ry = 82, 108
    for ex in (356, 844):
        pad = 155
        for y in range(eye_y - pad, eye_y + pad):
            for x in range(ex - pad, ex + pad):
                nx = (x - ex) / eye_rx
                ny = (y - eye_y) / eye_ry
                r_se = (abs(nx) ** 2.6 + abs(ny) ** 2.6) ** (1.0 / 2.6)
                d = (r_se - 1.0) * 90.0
                if d <= 0.6:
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
        draw_circle(ex + 24, eye_y - 38, 22, WHITE)
        draw_circle(ex - 20, eye_y + 28, 10, CYAN_CORE)

    for bx_base in (212, 988):
        for k in (-1, 0, 1):
            cx = bx_base + k * 24
            cy = 548
            draw_capsule(cx - 8, cy + 12, cx + 8, cy - 12, 5.5, AMBER, glow_r=18, glow_col=AMBER, glow_str=0.35)

    mouth_pts = []
    for i in range(25):
        a = math.pi * (i / 24.0)
        mouth_pts.append((557 - 43 * math.cos(a), 458 + 52 * math.sin(a)))
    for i in range(1, 25):
        a = math.pi * (i / 24.0)
        mouth_pts.append((643 - 43 * math.cos(a), 458 + 52 * math.sin(a)))
    for i in range(len(mouth_pts) - 1):
        ax, ay = mouth_pts[i]
        bx, by = mouth_pts[i + 1]
        draw_capsule(ax, ay, bx, by, 10.5, WHITE, glow_r=26, glow_col=AMBER_BRIGHT, glow_str=0.22)

    bar_heights = [22, 34, 58, 44, 78, 96, 68, 52, 86, 104, 92, 64, 74, 88, 54, 42, 60, 36, 26, 18]
    n_bars = len(bar_heights)
    bar_w, bar_gap = 24, 20
    bx0 = (W - (n_bars * bar_w + (n_bars - 1) * bar_gap)) // 2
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

    draw_text("DMA45-4 FOLEY", 160, 816, 4, CYAN_MID, spacing=1)
    draw_circle(536, 830, 5, AMBER)
    draw_text("P04 DOCKED", 562, 816, 4, WHITE, spacing=1)
    draw_circle(856, 830, 5, CYAN)
    draw_text("READY", 882, 816, 4, AMBER_BRIGHT, spacing=1)

    write_png(filepath, W, H, buf)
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
    """Bead-blasted matte-black Type-II anodized 6061-T6 aluminum (#16181C) tuned for dark studio legibility."""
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
    rmap.inputs["To Min"].default_value = 0.34
    rmap.inputs["To Max"].default_value = 0.42

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.028
    bump.inputs["Distance"].default_value = 0.00025

    # Deep stealth anodized #16181C (exact match to R1 hero renders)
    bsdf.inputs["Base Color"].default_value = (0.0085, 0.0096, 0.0122, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.80
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.44
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.08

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
    rmap.inputs["To Min"].default_value = 0.20
    rmap.inputs["To Max"].default_value = 0.28

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.016
    bump.inputs["Distance"].default_value = 0.0002

    bsdf.inputs["Base Color"].default_value = (0.82, 0.59, 0.24, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.08
        bsdf.inputs["Coat Roughness"].default_value = 0.16

    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_rgb_gradient_mat(name, emission_strength=4.5, smoky_pc=False):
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
    elts[0].position = 0.14
    elts[0].color = (0.00, 0.92, 0.86, 1.0)
    elts[1].position = 0.80
    elts[1].color = (1.00, 0.44, 0.04, 1.0)
    mid = ramp.color_ramp.elements.new(0.48)
    mid.color = (0.38, 0.78, 0.56, 1.0)

    if smoky_pc:
        bsdf.inputs["Base Color"].default_value = (0.09, 0.11, 0.13, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.24
        bsdf.inputs["IOR"].default_value = 1.585
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.62
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.40
            bsdf.inputs["Coat Roughness"].default_value = 0.12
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

    bsdf.inputs["Base Color"].default_value = (0.0005, 0.0005, 0.0008, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["IOR"].default_value = 1.52
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.42
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.72
        bsdf.inputs["Coat Roughness"].default_value = 0.015

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.1
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_studio_grid_floor_mat():
    """
    Crisp #14171D dark-graphite technical engineering studio floor with subtle
    architectural CAD grid (major 20 mm lines, faint 10 mm lines, smooth radial fade).
    """
    mat = bpy.data.materials.new("StudioFloor_GraphiteGrid")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")

    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    def axis_grid_line(coord_socket, period_m, half_width_m):
        # Compute abs(mod(coord + period/2, period) - period/2) < half_width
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

    # Major 20 mm grid + minor 10 mm grid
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

    # Smooth radial fade out beyond 260 mm so studio horizon stays seamless
    vec_len = nt.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = "LENGTH"
    nt.links.new(geom.outputs["Position"], vec_len.inputs[0])

    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.clamp = True
    fade.inputs["From Min"].default_value = 0.14
    fade.inputs["From Max"].default_value = 0.34
    fade.inputs["To Min"].default_value = 1.0
    fade.inputs["To Max"].default_value = 0.0
    nt.links.new(vec_len.outputs["Value"], fade.inputs["Value"])

    # Combine grid intensity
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

    # Base #14171D -> deep dark-graphite technical engineering studio floor + crisp blueprint grid
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (0.0055, 0.0066, 0.0095, 1.0)
    mix_col.inputs["B"].default_value = (0.032, 0.048, 0.068, 1.0)
    nt.links.new(grid_faded.outputs["Value"], mix_col.inputs["Factor"])

    bsdf.inputs["Roughness"].default_value = 0.82
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.16

    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_materials(tex_path):
    return {
        "al_black": make_anodized_aluminum_black(),
        "al_recess": make_simple_principled(
            "Aluminum_Recess", (0.011, 0.013, 0.017), metallic=0.72, roughness=0.45,
            bump_scale=2200.0, bump_str=0.022,
        ),
        "al_bulkhead": make_simple_principled(
            "Bulkhead_SlateAnodized", (0.032, 0.038, 0.048), metallic=0.72, roughness=0.38,
            bump_scale=2600.0, bump_str=0.018,
        ),
        "brass": make_satin_brass(),
        "diffuser": make_rgb_gradient_mat("Polycarb_DiffuserRim", emission_strength=1.8, smoky_pc=True),
        "diffuser_glow": make_rgb_gradient_mat("Polycarb_DiffuserRim_Glow", emission_strength=3.6, smoky_pc=True),
        "led_core": make_rgb_gradient_mat("RGB_LED_Core", emission_strength=10.0, smoky_pc=False),
        "silicone": make_simple_principled(
            "Silicone_Foot", (0.009, 0.010, 0.012), metallic=0.0, roughness=0.90, specular=0.18,
            bump_scale=1800.0, bump_str=0.020,
        ),
        "epdm": make_simple_principled(
            "EPDM_RubberGasket", (0.006, 0.007, 0.008), metallic=0.0, roughness=0.45, specular=0.42,
            coat=0.22, coat_rough=0.26,
        ),
        "poron": make_simple_principled(
            "Poron_AcousticFoam", (0.014, 0.016, 0.019), metallic=0.0, roughness=0.95, specular=0.10,
            bump_scale=4200.0, bump_str=0.12,
        ),
        "pbt": make_simple_principled(
            "PBT_Keycap_StealthBlack", (0.0055, 0.0060, 0.0072), metallic=0.0, roughness=0.56,
            specular=0.30, bump_scale=2400.0, bump_str=0.034,
        ),
        "glass": make_simple_principled(
            "AMOLED_CoverGlass", (0.0012, 0.0015, 0.0022), metallic=0.0, roughness=0.022,
            specular=0.55, coat=0.92, coat_rough=0.012,
        ),
        "amoled": make_amoled_material(tex_path),
        "bare_amoled": make_simple_principled(
            "BOE_BareAMOLED_Substrate", (0.014, 0.020, 0.030), metallic=0.20, roughness=0.14,
            specular=0.65, coat=0.60, coat_rough=0.04,
        ),
        "kapton_fpc": make_simple_principled(
            "Kapton_CopperFPC", (0.72, 0.25, 0.030), metallic=0.45, roughness=0.22,
            coat=0.45, coat_rough=0.10,
        ),
        "vhb_gasket": make_simple_principled(
            "VHB_DisplayGasket", (0.012, 0.014, 0.016), metallic=0.0, roughness=0.72, specular=0.25,
        ),
        # PCB & Electronics (rich emerald matte-green FR-4 so silver ESP32, black ICs & gold pads pop!)
        "pcb_green": make_simple_principled(
            "PCB_MatteGreen_FR4", (0.006, 0.088, 0.026), metallic=0.02, roughness=0.44,
            specular=0.38, coat=0.14, coat_rough=0.24, bump_scale=2800.0, bump_str=0.012,
        ),
        "pcb_trace": make_simple_principled(
            "PCB_CopperTrace_Mask", (0.016, 0.165, 0.052), metallic=0.22, roughness=0.32,
        ),
        "pcb_silk": make_simple_principled(
            "PCB_WhiteSilkscreen", (0.72, 0.78, 0.75), metallic=0.0, roughness=0.55,
        ),
        "fr4_black": make_simple_principled(
            "FR4_SwitchPlate_MatteBlack", (0.008, 0.009, 0.011), metallic=0.04, roughness=0.48,
            specular=0.34, bump_scale=2400.0, bump_str=0.018,
        ),
        "ic_epoxy": make_simple_principled(
            "IC_BlackEpoxy", (0.009, 0.010, 0.013), metallic=0.0, roughness=0.34,
            specular=0.44, coat=0.12, coat_rough=0.24,
        ),
        "ic_power": make_simple_principled(
            "IC_PowerTI_Charcoal", (0.018, 0.022, 0.028), metallic=0.05, roughness=0.32,
        ),
        "ic_ferrite": make_simple_principled(
            "Inductor_FerriteGray", (0.095, 0.102, 0.112), metallic=0.15, roughness=0.52,
            bump_scale=2600.0, bump_str=0.025,
        ),
        "rf_shield": make_simple_principled(
            "ESP32_RF_Shield_Silver", (0.76, 0.79, 0.83), metallic=1.0, roughness=0.22,
            bump_scale=1800.0, bump_str=0.010,
        ),
        "esp_pcb": make_simple_principled(
            "ESP32_ModuleBlackPCB", (0.014, 0.016, 0.020), metallic=0.0, roughness=0.44,
        ),
        "gold": make_simple_principled(
            "Gold_ENIG_MillMax", (0.98, 0.74, 0.20), metallic=1.0, roughness=0.14,
        ),
        "copper": make_simple_principled(
            "Copper_VoiceCoil", (0.88, 0.40, 0.18), metallic=1.0, roughness=0.20,
        ),
        "nickel": make_simple_principled(
            "Nickel_N52_Magnet", (0.78, 0.81, 0.86), metallic=1.0, roughness=0.18,
            bump_scale=1600.0, bump_str=0.008,
        ),
        "steel": make_simple_principled(
            "Stainless_USBC_Screws", (0.70, 0.73, 0.78), metallic=1.0, roughness=0.22,
        ),
        "cap_alu": make_simple_principled(
            "Cap_AluminumCan", (0.80, 0.83, 0.87), metallic=1.0, roughness=0.16,
        ),
        "cap_stripe": make_simple_principled(
            "Cap_PolarityBlueBlack", (0.020, 0.045, 0.110), metallic=0.1, roughness=0.28,
        ),
        "mlcc_tan": make_simple_principled(
            "MLCC_CeramicTan", (0.48, 0.31, 0.15), metallic=0.0, roughness=0.32,
        ),
        "zif_cream": make_simple_principled(
            "Hirose_JST_CreamLCP", (0.78, 0.73, 0.62), metallic=0.0, roughness=0.40,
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
        # Acoustics
        "speaker_basket": make_simple_principled(
            "Dayton_CastBasketBlack", (0.020, 0.022, 0.026), metallic=0.55, roughness=0.42,
            bump_scale=2200.0, bump_str=0.024,
        ),
        "speaker_cone": make_simple_principled(
            "Dayton_AluCone", (0.12, 0.13, 0.15), metallic=0.90, roughness=0.26,
        ),
        "pr_mass": make_simple_principled(
            "Dayton_PR_TunedMass", (0.48, 0.51, 0.56), metallic=0.95, roughness=0.24,
        ),
        "wire_red": make_simple_principled(
            "Wire_RedSilicone", (0.68, 0.04, 0.03), metallic=0.0, roughness=0.48,
        ),
        "wire_blk": make_simple_principled(
            "Wire_BlackSilicone", (0.015, 0.016, 0.018), metallic=0.0, roughness=0.52,
        ),
        "acoustic_mesh": make_simple_principled(
            "Acoustic_Mesh", (0.008, 0.009, 0.011), metallic=0.0, roughness=0.92,
            bump_scale=3000.0, bump_str=0.14,
        ),
        # TTC Silent Bluish White V2 Switch Materials (crisp translucent clear top + unmistakable bluish-white stem!)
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
            emission_col=(0.06, 0.95, 0.90), emission_str=2.6,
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
    name, width, depth, z0, z1, radius=3.0, chamfer_bot=0.0, chamfer_top=0.0,
    center_y=0.0, center_x=0.0, segments=10, mat=None, parent=None,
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


def make_rounded_rect_oring(name, width, depth, corner_r, tube_d, z_mm, center_y, center_x=0.0, mat=None, parent=None):
    """Smooth closed rounded-rectangle EPDM O-ring cord using a 3D bevelled NURBS/POLY curve."""
    pts = add_rounded_rect_loop(width, depth, corner_r, segments=8)
    cdata = bpy.data.curves.new(name, type="CURVE")
    cdata.dimensions = "3D"
    cdata.bevel_depth = tube_d * 0.5 * MM
    cdata.bevel_resolution = 6
    cdata.use_fill_caps = False
    sp = cdata.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, (x, y) in zip(sp.points, pts):
        p.co = ((center_x + x) * MM, (center_y + y) * MM, z_mm * MM, 1.0)
    sp.use_cyclic_u = True
    obj = bpy.data.objects.new(name, cdata)
    if mat is not None:
        obj.data.materials.append(mat)
    return link_obj(obj, parent)


def make_torx_screw(name, head_d, shank_d, length, loc_xyz, mat, parent, inverted=False):
    """Realistic stainless Torx countersunk screw (head facing -Z for base screws, +Z if inverted)."""
    rig = make_empty(name, parent)
    rig.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
    if inverted:
        rig.rotation_euler = (math.pi, 0.0, 0.0)
    head_h = head_d * 0.34
    # Countersunk frustum head (bottom flat at z=0, tapers up into shank)
    make_cone_frustum(
        f"{name}_Head", d_bot=head_d, d_top=shank_d, length=head_h,
        axis="Z", loc_xyz=(0.0, 0.0, head_h * 0.5), segs=24, mat=mat, parent=rig,
    )
    # Threaded shank going upward (+Z)
    make_cylinder(
        f"{name}_Shank", diameter=shank_d, length=length - head_h,
        axis="Z", loc_xyz=(0.0, 0.0, head_h + (length - head_h) * 0.5),
        segs=20, bevel=0.18, mat=mat, parent=rig,
    )
    return rig


def make_usbc_receptacle(name, loc_xyz, facing_sign, mats, parent):
    """Real GCT USB4105 stainless USB-C receptacle (8.94 x 7.3 x 3.26 mm) mounted on PCB."""
    rig = make_empty(name, parent)
    rig.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
    # Outer brushed stainless shield
    shell = make_stadium_prism(
        f"{name}_Shield", width=8.94, height=3.26, depth=7.30, axis="Y",
        loc_xyz=(0.0, 0.0, 0.0), segs=10, bevel=0.14, mat=mats["steel"], parent=rig,
    )
    cav = make_stadium_prism(
        f"{name}_Cav", width=8.24, height=2.56, depth=6.20, axis="Y",
        loc_xyz=(0.0, facing_sign * 1.1, 0.0), segs=10,
    )
    apply_boolean(shell, cav, "DIFFERENCE")
    finalize_cad_shading(shell, 32.0)
    # Inner dark tongue + gold contact pins
    make_box(
        f"{name}_Tongue", size_xyz=(6.6, 5.2, 0.72),
        loc_xyz=(0.0, facing_sign * 0.6, 0.0), bevel=0.10, mat=mats["insulator"], parent=rig,
    )
    # 4 side TH mounting tabs anchoring into PCB
    for sx in (-4.4, +4.4):
        for sy in (-2.4, +2.0):
            make_box(
                f"{name}_Tab_{sx}_{sy}", size_xyz=(0.5, 1.4, 1.8),
                loc_xyz=(sx, sy, -1.5), mat=mats["steel"], parent=rig,
            )
    return rig


def add_ic_package(name, sx, sy, sz, x_mm, y_mm, z_pcb_top, mat_body, mats, parent, lead_style="QFN"):
    """Detailed SMD IC package with Pin-1 marker dot and realistic silver/gold pad perimeter."""
    make_box(
        name, size_xyz=(sx, sy, sz),
        loc_xyz=(x_mm, y_mm, z_pcb_top + sz * 0.5 + 0.06),
        bevel=min(0.12, sz * 0.18), bevel_segs=1, mat=mat_body, parent=parent,
    )
    # Subtle laser-marked Pin-1 dot in front-left corner
    make_cylinder(
        f"{name}_Pin1", diameter=max(0.38, min(sx, sy) * 0.14), length=0.06,
        axis="Z", loc_xyz=(x_mm - sx * 0.30, y_mm - sy * 0.30, z_pcb_top + sz + 0.08),
        segs=12, mat=mats["pcb_silk"], parent=parent,
    )
    # Perimeter solder leads / QFN exposed gold pad apron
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
    """Crisp 0603 (1.6 x 0.8 x 0.7 mm) MLCC capacitor or black thick-film resistor."""
    body_mat = mats["mlcc_tan"] if is_cap else mats["ic_epoxy"]
    rig = make_empty(name, parent)
    rig.location = (x_mm * MM, y_mm * MM, (z_pcb_top + 0.36) * MM)
    rig.rotation_euler = (0.0, 0.0, math.radians(rot_z))
    make_box(f"{name}_Body", size_xyz=(1.0, 0.80, 0.68), loc_xyz=(0.0, 0.0, 0.0), bevel=0.06, mat=body_mat, parent=rig)
    for sx in (-0.65, +0.65):
        make_box(f"{name}_Cap_{sx}", size_xyz=(0.35, 0.84, 0.72), loc_xyz=(sx, 0.0, 0.0), bevel=0.05, mat=mats["steel"], parent=rig)


def add_sk6812_led(name, x_mm, y_mm, z_pcb_top, emit_mat, mats, parent, rot_z=0.0):
    """SK6812MINI-E (3.2 x 2.8 x 1.1 mm) white ceramic body + glowing cyan/amber emitter window."""
    rig = make_empty(name, parent)
    rig.location = (x_mm * MM, y_mm * MM, (z_pcb_top + 0.55) * MM)
    rig.rotation_euler = (0.0, 0.0, math.radians(rot_z))
    make_box(f"{name}_Pkg", size_xyz=(3.2, 2.8, 1.05), loc_xyz=(0.0, 0.0, 0.0), bevel=0.10, mat=mats["led_ceramic"], parent=rig)
    make_cylinder(f"{name}_Die", diameter=1.75, length=0.25, axis="Z", loc_xyz=(0.0, 0.0, 0.48), segs=18, mat=emit_mat, parent=rig)


# ---------------------------------------------------------------------------
# 4. Build OwO Terminal R1 Sub-Assembly Rigs (Explodable!)
# ---------------------------------------------------------------------------

def build_terminal_rigs(mats):
    t_root = make_empty("Terminal_MasterRoot")
    W, D, CY = TERM_W, TERM_D, TERM_CY
    rigs = {}

    # 4x M2.5 corner screw XY locations (matching brass base & PCB standoffs)
    screw_xy = [(-31.2, CY - 34.8), (+31.2, CY - 34.8), (-31.2, CY + 34.8), (+31.2, CY + 34.8)]

    # --- 4.0 Fasteners: 4x M2.5x8 Torx Countersunk Base Screws ---
    r_screws = make_empty("T_Screws_Rig", t_root)
    for idx, (sx, sy) in enumerate(screw_xy):
        make_torx_screw(f"T_BaseScrew_{idx}", head_d=4.7, shank_d=2.5, length=8.0,
                        loc_xyz=(sx, sy, 1.0), mat=mats["steel"], parent=r_screws)
    rigs["screws"] = r_screws

    # --- 4.1 Recessed Matte-Black Silicone Foot Pad (Z = 0.0..1.0 mm) ---
    r_foot = make_empty("T_Foot_Rig", t_root)
    make_chamfered_slab(
        "T_SiliconeFoot", width=W - 8.0, depth=D - 8.0,
        z0=0.0, z1=1.05, radius=3.0, chamfer_bot=0.25,
        center_y=CY, mat=mats["silicone"], parent=r_foot,
    )
    rigs["foot"] = r_foot

    # --- 4.2 CNC 5.0 mm Chamfered Satin-Brass Weighted Base (Z = 1.0..6.0 mm) ---
    r_brass = make_empty("T_BrassBase_Rig", t_root)
    brass = make_chamfered_slab(
        "T_BrassBase", width=W, depth=D,
        z0=1.0, z1=6.0, radius=TERM_CORNER_R, chamfer_bot=1.0, chamfer_top=0.60,
        center_y=CY, mat=mats["brass"], parent=r_brass,
    )
    # Machined internal PCB bay pocket & acoustic floor relief
    brass_pocket = make_chamfered_slab(
        "T_BrassPocketCut", width=W - 7.6, depth=D - 7.6,
        z0=3.4, z1=7.0, radius=2.4, center_y=CY,
    )
    apply_boolean(brass, brass_pocket, "DIFFERENCE")
    # Center weight-tuned acoustic relief oval pocket
    relief_cut = make_stadium_prism(
        "T_BrassReliefCut", width=46.0, height=34.0, depth=1.6, axis="Z",
        loc_xyz=(0.0, CY + 6.0, 3.2),
    )
    apply_boolean(brass, relief_cut, "DIFFERENCE")
    # 4x corner M2.5 screw bosses rising to Z = 8.95 mm to support the motherboard
    for idx, (sx, sy) in enumerate(screw_xy):
        make_cylinder(
            f"T_BrassBoss_{idx}", diameter=5.8, length=5.55, axis="Z",
            loc_xyz=(sx, sy, 3.4 + 2.775), segs=24, bevel=0.18, mat=mats["brass"], parent=r_brass,
        )
        hole = make_cylinder(
            f"T_BrassHole_{idx}", diameter=2.6, length=8.0, axis="Z",
            loc_xyz=(sx, sy, 4.0), segs=18,
        )
        apply_boolean(brass, hole, "DIFFERENCE")
    finalize_cad_shading(brass, 26.0)
    rigs["brass"] = r_brass

    # --- 4.3 Continuous Hollow 2.5 mm Smoky PC Diffuser Rim (Z = 6.0..8.5 mm) ---
    r_diff = make_empty("T_Diffuser_Rig", t_root)
    diff = make_chamfered_slab(
        "T_DiffuserRim", width=W - 1.2, depth=D - 1.2,
        z0=6.0, z1=8.5, radius=TERM_CORNER_R - 0.5, chamfer_bot=0.18, chamfer_top=0.18,
        center_y=CY, mat=mats["diffuser"], parent=r_diff,
    )
    diff_hole = make_chamfered_slab(
        "T_DiffuserHoleCut", width=W - 8.4, depth=D - 8.4,
        z0=5.0, z1=9.5, radius=2.4, center_y=CY,
    )
    apply_boolean(diff, diff_hole, "DIFFERENCE")
    finalize_cad_shading(diff, 26.0)
    rigs["diffuser"] = r_diff
    rigs["diffuser_mesh"] = diff

    # --- 4.4 Single Modular Motherboard (1.6 mm matte-green FR-4, 70 x 76 mm, Z = 9.0..10.6 mm) ---
    r_pcb = make_empty("T_Motherboard_Rig", t_root)
    PCB_W, PCB_D = 70.0, 76.0
    PCB_CY = 43.0  # Y = 5.0..81.0 mm
    Z_PCB_BOT = 9.0
    Z_PCB_TOP = 10.6

    pcb = make_chamfered_slab(
        "T_MainPCB", width=PCB_W, depth=PCB_D,
        z0=Z_PCB_BOT, z1=Z_PCB_TOP, radius=2.2, chamfer_bot=0.12, chamfer_top=0.12,
        center_y=PCB_CY, mat=mats["pcb_green"], parent=r_pcb,
    )
    # 4x M2.5 mounting holes + ENIG gold annular rings
    for idx, (sx, sy) in enumerate(screw_xy):
        h = make_cylinder(f"T_PCBHole_{idx}", diameter=2.7, length=3.0, axis="Z", loc_xyz=(sx, sy, 9.8), segs=18)
        apply_boolean(pcb, h, "DIFFERENCE")
        ring = make_cylinder(f"T_PCBRing_{idx}", diameter=4.6, length=0.08, axis="Z",
                             loc_xyz=(sx, sy, Z_PCB_TOP + 0.04), segs=20, mat=mats["gold"], parent=r_pcb)
        h2 = make_cylinder(f"T_PCBRingCut_{idx}", diameter=2.7, length=0.5, axis="Z",
                           loc_xyz=(sx, sy, Z_PCB_TOP + 0.04), segs=18)
        apply_boolean(ring, h2, "DIFFERENCE")
    finalize_cad_shading(pcb, 26.0)

    # Subtle raised modular sub-block silkscreen dividers & copper differential bus traces
    for (bx, by, bw, bd) in [
        (0.0, 48.0, 62.0, 0.35),   # Hub/IO vs MCU/Display divider
        (+12.0, 29.0, 0.35, 36.0), # Audio sub-block divider
        (-14.0, 64.0, 0.85, 16.0), # Host USB differential trace
        (+14.0, 64.0, 0.85, 16.0), # Hub Port 1 USB trace
        (0.0, 23.0, 0.85, 18.0),   # Port 4 Pogo USB trace
        (-6.0, 34.0, 14.0, 1.4),   # QSPI bus ESP32 -> FH35C
        (+8.0, 41.0, 16.0, 0.9),   # I2S bus ESP32 -> MAX98357A
        (0.0, 56.0, 26.0, 0.9),    # Hub -> CP2102N & Buck rail
    ]:
        tmat = mats["pcb_silk"] if (bw == 0.35 or bd == 0.35) else mats["pcb_trace"]
        make_box(f"T_Trace_{bx}_{by}", size_xyz=(bw, bd, 0.06),
                 loc_xyz=(bx, by, Z_PCB_TOP + 0.03), mat=tmat, parent=r_pcb)

    # Bench-only recovery pads (GND / EN / GPIO0) in gold ENIG
    for i, rx in enumerate((-4.0, 0.0, +4.0)):
        make_cylinder(f"T_BenchPad_{i}", diameter=1.6, length=0.08, axis="Z",
                      loc_xyz=(rx, 24.0, Z_PCB_TOP + 0.04), segs=14, mat=mats["gold"], parent=r_pcb)

    # 1) ESP32-S3-WROOM-1-N16R8 (18.0 x 25.5 x 3.1 mm, PCB antenna facing left/front Diffuser Rim!)
    esp_cx, esp_cy = -21.0, 27.0
    make_box("IC_ESP32_BasePCB", size_xyz=(18.0, 25.5, 0.85),
             loc_xyz=(esp_cx, esp_cy, Z_PCB_TOP + 0.44), bevel=0.10, mat=mats["esp_pcb"], parent=r_pcb)
    # Silver RF shield can (18.0 x 18.0 x 2.3 mm) on +Y side, antenna at -Y facing Diffuser Rim
    make_box("IC_ESP32_RFShield", size_xyz=(17.6, 18.0, 2.30),
             loc_xyz=(esp_cx, esp_cy + 3.6, Z_PCB_TOP + 0.85 + 1.15), bevel=0.25, mat=mats["rf_shield"], parent=r_pcb)
    # Embossed shield detail frame + gold meander PCB antenna trace!
    make_box("IC_ESP32_ShieldMark", size_xyz=(10.5, 6.2, 0.08),
             loc_xyz=(esp_cx, esp_cy + 3.6, Z_PCB_TOP + 3.18), mat=mats["steel"], parent=r_pcb)
    for k in range(5):
        make_box(f"IC_ESP32_Ant_{k}", size_xyz=(1.4, 5.2, 0.08),
                 loc_xyz=(esp_cx - 6.0 + k * 3.0, esp_cy - 9.0, Z_PCB_TOP + 0.88), mat=mats["gold"], parent=r_pcb)

    # 2) Microchip USB2514B-AEZC (6x6 mm QFN-36) + 24 MHz crystal
    add_ic_package("IC_USB2514B", 6.0, 6.0, 0.90, 0.0, 58.0, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "QFN")
    make_box("XTAL_24MHz", size_xyz=(3.2, 2.5, 0.80),
             loc_xyz=(6.4, 58.2, Z_PCB_TOP + 0.42), bevel=0.12, mat=mats["rf_shield"], parent=r_pcb)

    # 3) Silicon Labs CP2102N (4x4 mm QFN-28) + 2x MMBT3904 auto-reset transistors
    add_ic_package("IC_CP2102N", 4.0, 4.0, 0.85, -14.5, 58.0, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "QFN")
    add_ic_package("Q_MMBT3904_1", 2.9, 1.3, 0.95, -22.0, 56.5, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "SOT")
    add_ic_package("Q_MMBT3904_2", 2.9, 1.3, 0.95, -22.0, 60.0, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "SOT")

    # 4) ADI MAX98357A (3x3 mm TQFN-16) + 470 uF radial polymer bulk cap + JST-PH 2-pin speaker header
    add_ic_package("IC_MAX98357A", 3.0, 3.0, 0.78, +18.5, 41.0, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "QFN")
    # 470 uF radial SMD cap (Ø6.3 x 5.8 mm aluminum can w/ polarity crescent)
    make_box("CAP_470uF_Base", size_xyz=(6.6, 6.6, 0.65),
             loc_xyz=(+26.0, 44.5, Z_PCB_TOP + 0.34), bevel=0.12, mat=mats["ic_epoxy"], parent=r_pcb)
    make_cylinder("CAP_470uF_Can", diameter=6.3, length=5.4, axis="Z",
                  loc_xyz=(+26.0, 44.5, Z_PCB_TOP + 0.65 + 2.7), segs=28, bevel=0.22, mat=mats["cap_alu"], parent=r_pcb)
    make_box("CAP_470uF_Stripe", size_xyz=(5.0, 1.6, 0.12),
             loc_xyz=(+26.0, 46.2, Z_PCB_TOP + 6.08), mat=mats["cap_stripe"], parent=r_pcb)
    # 2-pin JST-PH speaker header (cream housing + 2 gold pins)
    make_box("CONN_JST_PH", size_xyz=(6.2, 4.6, 5.2),
             loc_xyz=(+24.5, 31.5, Z_PCB_TOP + 2.65), bevel=0.16, mat=mats["zif_cream"], parent=r_pcb)
    for px in (+23.5, +25.5):
        make_box(f"CONN_JST_Pin_{px}", size_xyz=(0.55, 0.55, 3.2),
                 loc_xyz=(px, 31.5, Z_PCB_TOP + 3.4), mat=mats["gold"], parent=r_pcb)

    # 5) Power & Display Rails: TI TPS562201 + 4x4 inductor, TI LM27762, TI TPS7A2033, 3x TI TPS2553, 3x ST USBLC6, SN74LV1T34, DRV5032
    add_ic_package("IC_TPS562201", 2.9, 1.6, 1.10, +16.0, 62.5, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")
    # 4x4 mm shielded power inductor
    make_box("L_4x4_Buck", size_xyz=(4.0, 4.0, 2.1),
             loc_xyz=(+23.0, 62.5, Z_PCB_TOP + 1.08), bevel=0.24, mat=mats["ic_ferrite"], parent=r_pcb)
    make_box("L_4x4_Caps", size_xyz=(4.2, 2.8, 0.5),
             loc_xyz=(+23.0, 62.5, Z_PCB_TOP + 0.28), mat=mats["steel"], parent=r_pcb)

    add_ic_package("IC_LM27762", 3.0, 2.0, 0.80, -4.0, 44.5, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "QFN")
    add_ic_package("IC_TPS7A2033", 2.9, 1.6, 1.05, +3.5, 44.5, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")

    # 3x TI TPS2553 (Port 1 rear USB-C, Port 4 front pogo dock, Audio soft-start)
    add_ic_package("IC_TPS2553_P1", 2.9, 1.6, 1.05, +14.0, 68.5, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")
    add_ic_package("IC_TPS2553_P4", 2.9, 1.6, 1.05, +3.5, 17.5, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")
    add_ic_package("IC_TPS2553_Aud", 2.9, 1.6, 1.05, +18.5, 51.5, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")

    # 3x ST USBLC6-2SC6 (Host, Port 1, Port 4 ESD protection)
    add_ic_package("IC_USBLC6_Host", 2.9, 1.6, 1.05, -14.0, 71.0, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "SOT")
    add_ic_package("IC_USBLC6_P1", 2.9, 1.6, 1.05, +14.0, 73.0, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "SOT")
    add_ic_package("IC_USBLC6_P4", 2.9, 1.6, 1.05, -4.5, 17.5, Z_PCB_TOP, mats["ic_epoxy"], mats, r_pcb, "SOT")

    # TI SN74LV1T34 RGB Level Shifter + TI DRV5032 Hall Dock Sensor
    add_ic_package("IC_SN74LV1T34", 2.9, 1.6, 1.05, -25.5, 47.0, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")
    add_ic_package("IC_DRV5032_Hall", 2.9, 1.3, 1.00, -22.0, 9.2, Z_PCB_TOP, mats["ic_power"], mats, r_pcb, "SOT")

    # 6) Hirose FH35C-45S-0.3SHW(50) 45-pin 0.3 mm ZIF Display Connector (center)
    make_box("CONN_FH35C_Body", size_xyz=(15.6, 3.8, 1.00),
             loc_xyz=(+1.5, 34.0, Z_PCB_TOP + 0.52), bevel=0.10, mat=mats["zif_cream"], parent=r_pcb)
    make_box("CONN_FH35C_Latch", size_xyz=(15.2, 1.4, 0.35),
             loc_xyz=(+1.5, 35.1, Z_PCB_TOP + 1.08), bevel=0.05, mat=mats["ic_epoxy"], parent=r_pcb)
    make_box("CONN_FH35C_Pins", size_xyz=(13.6, 0.9, 0.16),
             loc_xyz=(+1.5, 31.8, Z_PCB_TOP + 0.10), mat=mats["gold"], parent=r_pcb)

    # 7) 6x SK6812MINI-E Perimeter RGB LEDs (3 cyan left, 3 amber right)
    led_coords = [
        (-31.8, 22.0, mats["led_cyan"], 90),
        (-31.8, 43.0, mats["led_cyan"], 90),
        (-31.8, 64.0, mats["led_cyan"], 90),
        (+31.8, 22.0, mats["led_amber"], -90),
        (+31.8, 43.0, mats["led_amber"], -90),
        (+31.8, 64.0, mats["led_amber"], -90),
    ]
    for i, (lx, ly, lmat, lrot) in enumerate(led_coords):
        add_sk6812_led(f"T_SK6812_{i}", lx, ly, Z_PCB_TOP, lmat, mats, r_pcb, lrot)

    # 8) 2x GCT USB4105 Rear Stainless USB-C Receptacles (X = ±14.0, Y = 79.2, Z = 12.4 mm)
    make_usbc_receptacle("T_USBC_Host", (-14.0, 78.6, 12.4), +1.0, mats, r_pcb)
    make_usbc_receptacle("T_USBC_Hub1", (+14.0, 78.6, 12.4), +1.0, mats, r_pcb)

    # 9) Front Mill-Max 829-22-004 4-Pin Spring Pogo Header + Flanking 2x Ø6x3 mm N52 Magnets
    make_box("T_PogoRiser", size_xyz=(14.4, 5.2, 4.2),
             loc_xyz=(0.0, 6.0, Z_PCB_TOP + 2.1), bevel=0.18, mat=mats["insulator"], parent=r_pcb)
    make_box("T_PogoHeaderBody", size_xyz=(14.4, 4.8, 4.2),
             loc_xyz=(0.0, 3.0, POGO_Z), bevel=0.18, mat=mats["insulator"], parent=r_pcb)
    pogo_tips = []
    for i, px in enumerate((-3.81, -1.27, +1.27, +3.81)):
        # Right-angle gold PCB tail legs
        make_cylinder(f"T_PogoLeg_{i}", diameter=0.65, length=4.6, axis="Z",
                      loc_xyz=(px, 6.2, Z_PCB_TOP + 2.1), segs=12, mat=mats["gold"], parent=r_pcb)
        make_cylinder(f"T_PogoBarrel_{i}", diameter=1.38, length=2.4, axis="Y",
                      loc_xyz=(px, 0.55, POGO_Z), bevel=0.10, mat=mats["gold"], parent=r_pcb)
        tip = make_cylinder(f"T_PogoTip_{i}", diameter=0.88, length=1.65, axis="Y",
                            loc_xyz=(px, -0.45, POGO_Z), bevel=0.30, mat=mats["gold"], parent=r_pcb)
        pogo_tips.append(tip)

    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        mx = side_sign * 22.0
        # Compact magnet retention pocket bracket + Ø6x3 mm nickel N52 disc magnet
        make_cylinder(f"T_Magnet_N52_{tag}", diameter=6.0, length=3.0, axis="Y",
                      loc_xyz=(mx, 2.2, POGO_Z), segs=32, bevel=0.18, mat=mats["nickel"], parent=r_pcb)

    # 10) Consolidated 0603 passives (realistic dense SMT population)
    passives = [
        (-8.5, 58.0, True, 0), (-8.5, 55.5, True, 0), (-5.5, 62.5, False, 90),
        (+4.8, 52.5, True, 0), (+7.8, 52.5, False, 0), (-14.5, 51.5, True, 90),
        (-11.5, 51.5, False, 90), (-8.5, 44.5, True, 0), (-8.5, 42.0, True, 0),
        (+0.0, 44.5, True, 90), (+7.5, 44.5, True, 90), (+13.5, 41.0, True, 0),
        (+13.5, 38.5, False, 0), (+16.0, 57.5, True, 0), (+19.5, 57.5, True, 0),
        (+23.0, 57.5, True, 0), (-21.0, 47.0, True, 90), (+0.0, 17.5, False, 0),
        (-9.0, 17.5, True, 0), (+8.5, 17.5, True, 0), (-3.5, 38.0, False, 90),
        (+0.5, 38.0, False, 90), (+4.5, 38.0, False, 90), (+8.5, 38.0, False, 90),
    ]
    for idx, (px, py, is_cap, rz) in enumerate(passives):
        add_0603_passive(f"T_0603_{idx}", px, py, Z_PCB_TOP, mats, r_pcb, is_cap=is_cap, rot_z=rz)

    rigs["pcb"] = r_pcb
    rigs["pogo_tips"] = pogo_tips

    # --- 4.5 Sealed Acoustic Isolation Bulkhead + EPDM O-Ring + Wire Grommet (Z = 14.5..16.5 mm) ---
    r_bulk = make_empty("T_Bulkhead_Rig", t_root)
    BULK_W, BULK_D, BULK_CY = 72.4, 67.6, 50.0  # Y = 16.2..83.8 mm (above Z=16.5 mm acoustic chamber)
    bulk = make_chamfered_slab(
        "T_AcousticBulkhead", width=BULK_W, depth=BULK_D,
        z0=14.5, z1=16.5, radius=2.4, chamfer_bot=0.18, chamfer_top=0.18,
        center_y=BULK_CY, mat=mats["al_bulkhead"], parent=r_bulk,
    )
    # Recessed circular acoustic coupling opening for DMA58-PR + wire pass-through hole
    pr_cut = make_cylinder("T_BulkPRCut", diameter=44.0, length=4.0, axis="Z",
                           loc_xyz=(0.0, 46.0, 15.5), segs=36)
    apply_boolean(bulk, pr_cut, "DIFFERENCE")
    # FPC pass-through slot at Y = 29.0 mm (sealed w/ silicone lip)
    fpc_slot = make_box("T_BulkFPCSlot", size_xyz=(18.5, 2.4, 4.0), loc_xyz=(+1.5, 22.0, 15.5))
    apply_boolean(bulk, fpc_slot, "DIFFERENCE")
    finalize_cad_shading(bulk, 26.0)

    # Black EPDM Perimeter O-Ring Face Seal sitting cleanly in top perimeter groove (Z = 16.85 mm)
    make_rounded_rect_oring(
        "T_EPDM_ORing", width=BULK_W - 2.6, depth=BULK_D - 2.6, corner_r=2.0,
        tube_d=1.65, z_mm=16.85, center_y=BULK_CY, mat=mats["epdm"], parent=r_bulk,
    )
    # Silicone wire pass-through grommet at (+24.5, 31.5) above JST-PH header
    make_cylinder("T_WireGrommet", diameter=5.4, length=2.8, axis="Z",
                  loc_xyz=(+24.5, 31.5, 15.7), segs=20, bevel=0.35, mat=mats["epdm"], parent=r_bulk)
    # 4x M2.5 bulkhead corner sealing screws
    for idx, (bx, by) in enumerate([(-31.2, 21.0), (+31.2, 21.0), (-31.2, 78.5), (+31.2, 78.5)]):
        make_cylinder(f"T_BulkScrew_{idx}", diameter=4.2, length=1.6, axis="Z",
                      loc_xyz=(bx, by, 17.3), segs=18, bevel=0.2, mat=mats["steel"], parent=r_bulk)
    rigs["bulkhead"] = r_bulk

    # --- 4.6 Dayton Audio DMA58-PR Passive Radiator (56 x 56 mm, horizontal on bulkhead acoustic bay) ---
    r_pr = make_empty("T_DMA58_PR_Rig", t_root)
    PR_CY, PR_Z = 46.0, 18.8
    # Black EPDM perimeter gasket beneath PR frame
    pr_gask = make_chamfered_slab("PR_EPDM_Gasket", width=56.0, depth=56.0, z0=PR_Z - 1.2, z1=PR_Z,
                                  radius=4.5, center_y=PR_CY, mat=mats["epdm"], parent=r_pr)
    pr_gask_hole = make_cylinder("PR_GaskHole", diameter=46.0, length=3.0, axis="Z",
                                 loc_xyz=(0.0, PR_CY, PR_Z - 0.6), segs=32)
    apply_boolean(pr_gask, pr_gask_hole, "DIFFERENCE")
    finalize_cad_shading(pr_gask, 28.0)

    # 56 x 56 mm black cast square frame with 4 corner mounting ears
    pr_frame = make_chamfered_slab("PR_Frame", width=56.0, depth=56.0, z0=PR_Z, z1=PR_Z + 3.2,
                                   radius=4.5, chamfer_top=0.35, center_y=PR_CY,
                                   mat=mats["speaker_basket"], parent=r_pr)
    pr_inner = make_cylinder("PR_InnerCut", diameter=47.5, length=6.0, axis="Z",
                             loc_xyz=(0.0, PR_CY, PR_Z + 1.6), segs=36)
    apply_boolean(pr_frame, pr_inner, "DIFFERENCE")
    for idx, (ex, ey) in enumerate([(-23.0, PR_CY - 23.0), (+23.0, PR_CY - 23.0),
                                    (-23.0, PR_CY + 23.0), (+23.0, PR_CY + 23.0)]):
        eh = make_cylinder(f"PR_Hole_{idx}", diameter=3.2, length=6.0, axis="Z",
                           loc_xyz=(ex, ey, PR_Z + 1.6), segs=16)
        apply_boolean(pr_frame, eh, "DIFFERENCE")
    finalize_cad_shading(pr_frame, 28.0)

    # Half-roll black rubber surround (torus ring)
    bm = bmesh.new()
    segs_maj, segs_min = 48, 14
    R_maj, R_min = 21.0 * MM, 3.0 * MM
    verts_grid = []
    for i in range(segs_maj):
        th = 2.0 * math.pi * i / segs_maj
        ring = []
        for j in range(segs_min):
            ph = 2.0 * math.pi * j / segs_min
            rr = R_maj + R_min * math.cos(ph)
            x = rr * math.cos(th)
            y = PR_CY * MM + rr * math.sin(th)
            z = (PR_Z + 2.8) * MM + R_min * 0.65 * math.sin(ph)
            ring.append(bm.verts.new((x, y, z)))
        verts_grid.append(ring)
    for i in range(segs_maj):
        ni = (i + 1) % segs_maj
        for j in range(segs_min):
            nj = (j + 1) % segs_min
            bm.faces.new((verts_grid[i][j], verts_grid[ni][j], verts_grid[ni][nj], verts_grid[i][nj]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_sur = bpy.data.meshes.new("PR_RubberSurround")
    bm.to_mesh(m_sur)
    bm.free()
    o_sur = bpy.data.objects.new("PR_RubberSurround", m_sur)
    o_sur.data.materials.append(mats["epdm"])
    finalize_cad_shading(o_sur, 45.0)
    link_obj(o_sur, r_pr)

    # Central brushed stainless tuned mass diaphragm plate
    make_cylinder("PR_TunedMassPlate", diameter=36.0, length=2.4, axis="Z",
                  loc_xyz=(0.0, PR_CY, PR_Z + 3.0), segs=40, bevel=0.35, mat=mats["pr_mass"], parent=r_pr)
    make_cylinder("PR_CenterMassWeight", diameter=18.0, length=1.4, axis="Z",
                  loc_xyz=(0.0, PR_CY, PR_Z + 4.4), segs=32, bevel=0.25, mat=mats["brass"], parent=r_pr)
    rigs["pr"] = r_pr

    # --- 4.7 Dayton Audio DMA45-4 Driver (46 x 46 x 26.1 mm, facing +Y rear grille) + EPDM Gasket + 2-Wire JST Lead ---
    r_spk = make_empty("T_DMA45_Driver_Rig", t_root)
    SPK_Y = 79.0   # front flange at Y = 79..81 mm facing +Y rear grille; motor extends to Y = 54.9 mm
    SPK_Z = 44.5   # clears PR completely (motor Ø28 mm bottom at Z = 30.5 mm!)

    # EPDM front flange gasket (46 x 46 mm, 1.5 mm thick)
    spk_gask = make_box("SPK_EPDM_Gasket", size_xyz=(46.0, 1.6, 46.0),
                        loc_xyz=(0.0, SPK_Y + 2.0, SPK_Z), bevel=3.8, bevel_segs=4,
                        mat=mats["epdm"], parent=r_spk)
    sg_hole = make_cylinder("SPK_GaskCut", diameter=38.0, length=4.0, axis="Y",
                            loc_xyz=(0.0, SPK_Y + 2.0, SPK_Z), segs=36)
    apply_boolean(spk_gask, sg_hole, "DIFFERENCE")
    finalize_cad_shading(spk_gask, 28.0)

    # 46 x 46 mm cast black aluminum square mounting flange
    spk_flange = make_box("SPK_CastFlange", size_xyz=(46.0, 3.2, 46.0),
                          loc_xyz=(0.0, SPK_Y, SPK_Z), bevel=3.8, bevel_segs=4,
                          mat=mats["speaker_basket"], parent=r_spk)
    sf_hole = make_cylinder("SPK_FlangeCut", diameter=38.2, length=6.0, axis="Y",
                            loc_xyz=(0.0, SPK_Y, SPK_Z), segs=36)
    apply_boolean(spk_flange, sf_hole, "DIFFERENCE")
    for idx, (ex, ez) in enumerate([(-18.5, SPK_Z - 18.5), (+18.5, SPK_Z - 18.5),
                                    (-18.5, SPK_Z + 18.5), (+18.5, SPK_Z + 18.5)]):
        sh = make_cylinder(f"SPK_Hole_{idx}", diameter=3.2, length=6.0, axis="Y",
                           loc_xyz=(ex, SPK_Y, ez), segs=16)
        apply_boolean(spk_flange, sh, "DIFFERENCE")
    finalize_cad_shading(spk_flange, 28.0)

    # Open 4-spoke vented cast basket tapering toward neodymium motor (Y = 77.4 -> 63.0 mm)
    for ang_deg in (45, 135, 225, 315):
        ang = math.radians(ang_deg)
        spoke = make_box(
            f"SPK_Spoke_{ang_deg}", size_xyz=(4.0, 14.8, 2.2),
            loc_xyz=(14.5 * math.cos(ang), SPK_Y - 8.2, SPK_Z + 14.5 * math.sin(ang)),
            rot_euler=(0.0, -ang, 0.0), bevel=0.25, mat=mats["speaker_basket"], parent=r_spk,
        )
        # Tilt inward slightly toward motor
        spoke.rotation_euler = (math.radians(16.0) * math.sin(ang), -ang, math.radians(-16.0) * math.cos(ang))

    # Visible bright copper voice coil bobbin inside basket!
    make_cylinder("SPK_CopperVoiceCoil", diameter=21.5, length=10.5, axis="Y",
                  loc_xyz=(0.0, SPK_Y - 12.2, SPK_Z), segs=36, mat=mats["copper"], parent=r_spk)
    # Aluminum cone (frustum facing +Y) + gleaming copper center dust cap
    make_cone_frustum("SPK_AluCone", d_bot=36.0, d_top=17.5, length=9.0, axis="Y",
                      loc_xyz=(0.0, SPK_Y - 3.6, SPK_Z), segs=40, mat=mats["speaker_cone"], parent=r_spk)
    make_cylinder("SPK_RubberSurround", diameter=38.8, length=2.0, axis="Y",
                  loc_xyz=(0.0, SPK_Y + 0.6, SPK_Z), segs=40, bevel=0.75, mat=mats["epdm"], parent=r_spk)
    make_cone_frustum("SPK_CopperDustCap", d_bot=16.5, d_top=11.0, length=3.2, axis="Y",
                      loc_xyz=(0.0, SPK_Y - 0.8, SPK_Z), segs=32, mat=mats["copper"], parent=r_spk)
    # Rear nickel-plated neodymium motor pot (Y = 54.9..64.5 mm, total depth = 26.1 mm!)
    make_cylinder("SPK_NeoMotor", diameter=28.0, length=10.2, axis="Y",
                  loc_xyz=(0.0, SPK_Y - 19.6, SPK_Z), segs=36, bevel=0.80, mat=mats["nickel"], parent=r_spk)
    make_cylinder("SPK_MotorVent", diameter=10.0, length=1.2, axis="Y",
                  loc_xyz=(0.0, SPK_Y - 24.8, SPK_Z), segs=24, mat=mats["speaker_basket"], parent=r_spk)
    # Gold speaker solder spade terminals on right flank of basket
    for tz in (SPK_Z - 3.2, SPK_Z + 3.2):
        make_box(f"SPK_Term_{tz}", size_xyz=(5.5, 2.2, 1.0),
                 loc_xyz=(+16.8, SPK_Y - 11.5, tz), mat=mats["gold"], parent=r_spk)

    # 2-Wire Twisted Red/Black JST-PH Speaker Lead descending from terminals toward grommet!
    for w_name, w_mat, dx, dz in [
        ("SPK_Lead_Red", mats["wire_red"], 0.0, +2.8),
        ("SPK_Lead_Blk", mats["wire_blk"], +1.3, -2.8),
    ]:
        cd = bpy.data.curves.new(w_name, type="CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = 0.62 * MM
        cd.bevel_resolution = 6
        cd.use_fill_caps = True
        sp = cd.splines.new("BEZIER")
        wpts = [
            ((18.8 + dx, SPK_Y - 11.5, SPK_Z + dz), (17.0 + dx, SPK_Y - 11.5, SPK_Z + dz), (23.5 + dx, SPK_Y - 12.5, SPK_Z + dz)),
            ((26.2 + dx, 55.0, 34.0 + dz * 0.4),    (26.0 + dx, 63.0, 40.0 + dz * 0.4),    (26.0 + dx, 46.0, 28.0 + dz * 0.4)),
            ((24.5 + dx * 0.6, 31.5, 20.5),         (25.2 + dx * 0.6, 36.0, 24.0),         (24.5 + dx * 0.6, 31.5, 16.5)),
        ]
        sp.bezier_points.add(len(wpts) - 1)
        for bp, (co, hl, hr) in zip(sp.bezier_points, wpts):
            bp.co = (co[0] * MM, co[1] * MM, co[2] * MM)
            bp.handle_left = (hl[0] * MM, hl[1] * MM, hl[2] * MM)
            bp.handle_right = (hr[0] * MM, hr[1] * MM, hr[2] * MM)
            bp.handle_left_type = "FREE"
            bp.handle_right_type = "FREE"
        wo = bpy.data.objects.new(w_name, cd)
        wo.data.materials.append(w_mat)
        link_obj(wo, r_spk)
    rigs["speaker"] = r_spk

    # --- 4.8 Hollow CNC Bead-Blasted Matte-Black 6061 Aluminum Upper Shell (Z = 8.5..70.0 mm) ---
    r_shell = make_empty("T_Shell_Rig", t_root)
    shell = make_chamfered_slab(
        "T_AluminumShell", width=W, depth=D,
        z0=8.5, z1=CROWN_Z, radius=TERM_CORNER_R, chamfer_bot=0.38, chamfer_top=0.85,
        center_y=CY, mat=mats["al_black"], parent=r_shell,
    )

    def ramp_z(y_mm):
        return LEDGE_TOP_Z + (y_mm - DOCK_LIP_Y) * math.tan(RAMP_RAD)

    yz_profile = [
        (-2.0, 8.0), (D + 2.0, 8.0), (D + 2.0, CROWN_Z + 1.0),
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
    prof_solid = make_extruded_yz_profile("T_ProfClip", yz_profile, -(W * 0.5 + 2.0), +(W * 0.5 + 2.0))
    apply_boolean(shell, prof_solid, "INTERSECT")

    # Hollow out real CNC internal cavity from -Z (2.5 mm walls!) so underside looks truly machined!
    yz_cavity = [
        (3.0, 7.0), (D - 3.2, 7.0), (D - 3.2, CROWN_Z - 3.0),
        (CROWN_START_Y + 0.2, CROWN_Z - 3.0),
        (DOCK_LIP_Y + 2.8, ramp_z(DOCK_LIP_Y + 2.8) - 3.2),
        (DOCK_LIP_Y + 2.8, DOCK_LIP_Z - 2.6),
        (3.0, DOCK_LIP_Z - 2.6),
    ]
    cav_solid = make_extruded_yz_profile("T_InnerCav", yz_cavity, -(W * 0.5 - 2.6), +(W * 0.5 - 2.6))
    apply_boolean(shell, cav_solid, "DIFFERENCE")

    # 0.80 mm 45-deg CNC side chamfers along ramp & front dock lip
    cham = 0.80
    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        ramp_mid_y = 0.5 * (DOCK_LIP_Y + CROWN_START_Y)
        ramp_mid_z = 0.5 * (LEDGE_TOP_Z + CROWN_Z)
        edge_mid = Vector((side_sign * (W * 0.5), ramp_mid_y, ramp_mid_z))
        bar_w = 4.0
        shift_out = (bar_w * 0.5 * math.sqrt(2.0)) - (cham / math.sqrt(2.0))
        diag_dir = (Vector((side_sign, 0.0, 0.0)) + RAMP_NORMAL).normalized()
        bar_pos = edge_mid + diag_dir * shift_out
        rot_ramp = Euler((RAMP_RAD, 0.0, 0.0), "XYZ").to_matrix()
        rot_45 = Euler((0.0, side_sign * math.radians(45.0), 0.0), "XYZ").to_matrix()
        cham_cut = make_box(
            f"RampCham_{tag}", size_xyz=(bar_w, RAMP_SLOPE_LEN + 3.0, bar_w),
            loc_xyz=(bar_pos.x, bar_pos.y, bar_pos.z), rot_euler=(rot_ramp @ rot_45).to_euler("XYZ"),
        )
        apply_boolean(shell, cham_cut, "DIFFERENCE")

        lip_pos = Vector((
            side_sign * (W * 0.5 + shift_out / math.sqrt(2.0)),
            DOCK_LIP_Y * 0.5,
            DOCK_LIP_Z + shift_out / math.sqrt(2.0),
        ))
        lip_cut = make_box(
            f"LipCham_{tag}", size_xyz=(bar_w, DOCK_LIP_Y + 2.0, bar_w),
            loc_xyz=(lip_pos.x, lip_pos.y, lip_pos.z), rot_euler=(0.0, side_sign * math.radians(45.0), 0.0),
        )
        apply_boolean(shell, lip_cut, "DIFFERENCE")

    # Raised Ledge horizontal shadow groove
    ledge_groove = make_stadium_prism(
        "Ledge_Groove", width=52.0, height=1.5, depth=2.2, axis="Y",
        loc_xyz=(0.0, DOCK_LIP_Y, 28.0), bevel=0.16,
    )
    apply_boolean(shell, ledge_groove, "DIFFERENCE")

    # 10x Horizontal CNC Flank Tactical Ribs (both ±X flanks)
    rib_z_levels = [14.0, 23.0, 27.6, 32.2, 36.8, 41.4, 46.0, 50.6, 55.2, 59.8]
    y_back_lim = D - 6.0
    for idx, rz in enumerate(rib_z_levels):
        if rz < 18.0:
            y_front_lim = 6.2
        elif rz + 5.0 <= LEDGE_TOP_Z:
            y_front_lim = DOCK_LIP_Y + 4.8
        else:
            y_front_lim = DOCK_LIP_Y + ((rz + 5.2) - LEDGE_TOP_Z) / math.tan(RAMP_RAD) + 2.2
        rib_len = y_back_lim - y_front_lim
        if rib_len < 13.0:
            continue
        rib_cy = 0.5 * (y_front_lim + y_back_lim)
        for side_sign, side_tag in ((-1.0, "L"), (+1.0, "R")):
            cutter = make_stadium_prism(
                f"RibCut_{side_tag}_{idx}", width=rib_len, height=1.95, depth=3.1,
                axis="X", loc_xyz=(side_sign * (W * 0.5), rib_cy, rz), bevel=0.18,
            )
            apply_boolean(shell, cutter, "DIFFERENCE")

    # Front Dock alignment step + pogo window + magnet bores
    apply_boolean(shell, make_box("DockStepCut", (73.4, 2.0, 9.8), (0.0, 0.0, 14.6), bevel=0.22, bevel_segs=1), "DIFFERENCE")
    apply_boolean(shell, make_box("DockPogoWindow", (15.0, 6.0, 4.8), (0.0, 1.5, POGO_Z)), "DIFFERENCE")
    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        apply_boolean(shell, make_cylinder(f"DockMagHole_{tag}", 6.35, 6.0, "Y", (side_sign * 22.0, 1.5, POGO_Z)), "DIFFERENCE")

    # Rear dual USB-C cutouts + 20-slot CNC Acoustic Grille
    for sx, tag in ((-14.0, "Host"), (+14.0, "Hub1")):
        apply_boolean(shell, make_stadium_prism(f"RearUSBC_{tag}", 9.6, 3.8, 6.0, "Y", (sx, D - 1.5, 12.4)), "DIFFERENCE")

    for r in range(10):
        sz = 28.0 + r * 3.35
        for col_x in (-13.6, +13.6):
            apply_boolean(shell, make_stadium_prism(f"RearSlot_{r}_{col_x}", 23.4, 1.95, 7.0, "Y", (col_x, D - 1.6, sz)), "DIFFERENCE")

    # Display 0.65 mm flush CNC pocket + FPC drop slot inside pocket
    disp_y = DOCK_LIP_Y + DISP_S_CENTER * math.cos(RAMP_RAD)
    disp_z = LEDGE_TOP_Z + DISP_S_CENTER * math.sin(RAMP_RAD)
    disp_rot = Euler((RAMP_RAD, 0.0, 0.0), "XYZ")
    pocket_center = Vector((0.0, disp_y, disp_z)) - RAMP_NORMAL * 0.12
    apply_boolean(
        shell,
        make_box("AMOLED_PocketCut", (GLASS_W + 0.55, GLASS_H + 0.55, 1.5),
                 (pocket_center.x, pocket_center.y, pocket_center.z), rot_euler=disp_rot, bevel=0.16, bevel_segs=1),
        "DIFFERENCE",
    )
    # Through-slot in pocket floor for static FPC tail drop
    fpc_hole_c = Vector((0.0, disp_y, disp_z)) - RAMP_NORMAL * 2.0 + Vector((0.0, -math.cos(RAMP_RAD), -math.sin(RAMP_RAD))) * 14.0
    apply_boolean(
        shell,
        make_box("AMOLED_FPCSlotCut", (19.0, 5.5, 7.0),
                 (fpc_hole_c.x, fpc_hole_c.y, fpc_hole_c.z), rot_euler=disp_rot),
        "DIFFERENCE",
    )
    finalize_cad_shading(shell, 25.0)
    rigs["shell"] = r_shell

    # --- 4.9 2.41" BOE B024JMV-N50-6DP0 Bare AMOLED + Gold-Copper Static 45-pin FPC Tail ---
    r_bare = make_empty("T_BareAMOLED_Rig", t_root)
    bare_pos = Vector((0.0, disp_y, disp_z)) - RAMP_NORMAL * 0.90
    make_box("BOE_BareAMOLED", (GLASS_W - 0.8, GLASS_H - 0.8, 0.90),
             (bare_pos.x, bare_pos.y, bare_pos.z), rot_euler=disp_rot, bevel=0.06,
             mat=mats["bare_amoled"], parent=r_bare)
    # Metallic RM690B0 driver COF strip along bottom chin of bare panel
    chin_dir = Vector((0.0, -math.cos(RAMP_RAD), -math.sin(RAMP_RAD)))
    cof_pos = bare_pos + chin_dir * (GLASS_H * 0.5 - 2.6) + RAMP_NORMAL * 0.48
    make_box("BOE_DriverCOF", (22.0, 2.6, 0.25),
             (cof_pos.x, cof_pos.y, cof_pos.z), rot_euler=disp_rot, mat=mats["rf_shield"], parent=r_bare)

    # Gold-copper Kapton static 45-pin FPC flex tail folding cleanly downward toward FH35C!
    fpc_start = bare_pos + chin_dir * (GLASS_H * 0.5 - 1.5) - RAMP_NORMAL * 0.45
    bm = bmesh.new()
    fpc_w = 15.2 * MM
    fpc_th = 0.22 * MM
    # Smooth curved S-drop path (in mm) from panel bottom straight down toward motherboard ZIF
    path_pts = []
    for k in range(13):
        t = k / 12.0
        # Exit along chin_dir, curl smoothly downward (-Z) and slightly +Y toward ZIF
        p = (
            fpc_start
            + chin_dir * (3.0 * math.sin(t * math.pi * 0.65))
            + Vector((0.0, +4.5 * (t ** 1.7), -18.5 * (t ** 1.15)))
        )
        path_pts.append(p)
    rings = []
    for idx, p in enumerate(path_pts):
        if idx < len(path_pts) - 1:
            tang = (path_pts[idx + 1] - p).normalized()
        else:
            tang = (p - path_pts[idx - 1]).normalized()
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
    # Gold contact fingers at tip of FPC
    tip_p = path_pts[-1]
    make_box("BOE_FPC_GoldFingers", (14.4, 0.45, 2.2), (tip_p.x, tip_p.y, tip_p.z - 0.6),
             mat=mats["gold"], parent=r_bare)
    rigs["bare_amoled"] = r_bare

    # --- 4.10 Black VHB Perimeter Display Mounting Gasket ---
    r_vhb = make_empty("T_VHB_Gasket_Rig", t_root)
    vhb_pos = Vector((0.0, disp_y, disp_z)) - RAMP_NORMAL * 0.56
    vhb = make_box("AMOLED_VHB_Gasket", (GLASS_W + 0.2, GLASS_H + 0.2, 0.30),
                   (vhb_pos.x, vhb_pos.y, vhb_pos.z), rot_euler=disp_rot,
                   mat=mats["vhb_gasket"], parent=r_vhb)
    vhb_cut = make_box("VHB_InnerCut", (ACTIVE_W - 1.5, ACTIVE_H - 1.5, 2.0),
                       (vhb_pos.x, vhb_pos.y, vhb_pos.z), rot_euler=disp_rot)
    apply_boolean(vhb, vhb_cut, "DIFFERENCE")
    finalize_cad_shading(vhb, 26.0)
    rigs["vhb"] = r_vhb

    # --- 4.11 Flush Glossy Optical Cover Glass + Active Glowing 2.41" OLED ---
    r_glass = make_empty("T_CoverGlass_Rig", t_root)
    glass_pos = Vector((0.0, disp_y, disp_z)) - RAMP_NORMAL * 0.26
    make_box("AMOLED_CoverGlass", (GLASS_W, GLASS_H, 0.52),
             (glass_pos.x, glass_pos.y, glass_pos.z), rot_euler=disp_rot,
             bevel=0.08, bevel_segs=2, mat=mats["glass"], parent=r_glass)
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
    rigs["root"] = t_root
    return rigs


# ---------------------------------------------------------------------------
# 5. Build Detachable OwO Pad Sub-Assembly Rigs (Explodable!)
# ---------------------------------------------------------------------------

def make_xda_keycap(name, loc_xyz, mat, parent):
    bm = bmesh.new()
    base_w, top_w, h = 18.1, 14.3, 8.6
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
    """
    Detailed TTC Silent Bluish White V2 5-pin MX switch:
      - Pale-blue opaque bottom housing + 5-pin center/stabilizer posts + 2 gold contact pins
      - Translucent crystal-clear polycarbonate top housing w/ LED condenser window
      - Signature pastel bluish-white dustproof/cross MX tactile stem!
    """
    sw = make_empty(name, parent)
    sw.location = (x_mm * MM, y_mm * MM, z_plate_top * MM)

    # Bottom housing extending -5.0 mm below plate lip
    make_box(f"{name}_BotBody", (13.8, 13.8, 5.0), (0.0, 0.0, -2.5), bevel=0.35, mat=mats["ttc_bottom"], parent=sw)
    # Mid plate-snap flange (15.6 x 15.6 x 0.9 mm)
    make_box(f"{name}_Flange", (15.6, 15.6, 0.9), (0.0, 0.0, 0.45), bevel=0.18, mat=mats["ttc_clear_top"], parent=sw)
    # Translucent crystal-clear sloped MX top housing (Z = 0.9..6.5 mm)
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

    # Signature pastel bluish-white MX tactile stem (base block + crisp + cross!)
    make_box(f"{name}_StemBase", (7.2, 5.6, 3.6), (0.0, 0.0, 5.2), bevel=0.22, mat=mats["ttc_bluish_stem"], parent=sw)
    make_box(f"{name}_CrossX", (4.1, 1.25, 3.8), (0.0, 0.0, 8.2), bevel=0.10, mat=mats["ttc_bluish_stem"], parent=sw)
    make_box(f"{name}_CrossY", (1.25, 4.1, 3.8), (0.0, 0.0, 8.2), bevel=0.10, mat=mats["ttc_bluish_stem"], parent=sw)
    # 5-pin underside legs (center stem + 2 plastic stabilizer pins + 2 gold contact pins)
    make_cylinder(f"{name}_CenterPin", 3.9, 3.2, "Z", (0.0, 0.0, -6.5), segs=18, mat=mats["ttc_bottom"], parent=sw)
    for sx in (-5.08, +5.08):
        make_cylinder(f"{name}_StabPin_{sx}", 1.65, 2.8, "Z", (sx, 0.0, -6.3), segs=12, mat=mats["ttc_bottom"], parent=sw)
    make_box(f"{name}_GoldPin1", (0.9, 0.35, 3.3), (-3.81, +2.54, -6.5), mat=mats["gold"], parent=sw)
    make_box(f"{name}_GoldPin2", (0.9, 0.35, 3.3), (+2.54, +5.08, -6.5), mat=mats["gold"], parent=sw)
    return sw


def build_owo_pad_rigs(mats):
    p_root = make_empty("Pad_MasterRoot")
    W, D, CY = PAD_W, PAD_D, PAD_CY
    rigs = {}
    screw_xy = [(-30.5, CY - 21.5), (+30.5, CY - 21.5), (-30.5, CY + 21.5), (+30.5, CY + 21.5)]

    # --- 5.0 4x M2x6 Stainless Torx Countersunk Base Screws ---
    r_screws = make_empty("P_Screws_Rig", p_root)
    for idx, (sx, sy) in enumerate(screw_xy):
        make_torx_screw(f"P_BaseScrew_{idx}", head_d=3.8, shank_d=2.0, length=6.0,
                        loc_xyz=(sx, sy, 1.0), mat=mats["steel"], parent=r_screws)
    rigs["screws"] = r_screws

    # --- 5.1 Recessed Silicone Foot Pad (Z = 0.0..1.0 mm) ---
    r_foot = make_empty("P_Foot_Rig", p_root)
    make_chamfered_slab(
        "P_SiliconeFoot", width=W - 7.0, depth=D - 7.0,
        z0=0.0, z1=1.05, radius=2.5, chamfer_bot=0.25,
        center_y=CY, mat=mats["silicone"], parent=r_foot,
    )
    rigs["foot"] = r_foot

    # --- 5.2 CNC 3.5 mm Chamfered Satin-Brass Weighted Base (Z = 1.0..4.5 mm) ---
    r_brass = make_empty("P_BrassBase_Rig", p_root)
    p_brass = make_chamfered_slab(
        "P_BrassBase", width=W, depth=D,
        z0=1.0, z1=4.5, radius=3.0, chamfer_bot=0.85, chamfer_top=0.45,
        center_y=CY, mat=mats["brass"], parent=r_brass,
    )
    apply_boolean(p_brass, make_chamfered_slab("P_BrassPocket", W - 7.0, D - 7.0, 2.6, 5.5, 2.0, center_y=CY), "DIFFERENCE")
    for idx, (sx, sy) in enumerate(screw_xy):
        make_cylinder(f"P_BrassBoss_{idx}", 4.8, 4.6, "Z", (sx, sy, 2.6 + 2.3), segs=20, bevel=0.14, mat=mats["brass"], parent=r_brass)
        apply_boolean(p_brass, make_cylinder(f"P_BrassHole_{idx}", 2.2, 6.0, "Z", (sx, sy, 3.0), segs=16), "DIFFERENCE")
    finalize_cad_shading(p_brass, 26.0)
    rigs["brass"] = r_brass

    # --- 5.3 Hollow Continuous 2.2 mm Smoky PC Diffuser Rim (Z = 4.5..6.7 mm) ---
    r_diff = make_empty("P_Diffuser_Rig", p_root)
    p_diff = make_chamfered_slab(
        "P_DiffuserRim", width=W - 1.1, depth=D - 1.1,
        z0=4.5, z1=6.7, radius=2.6, chamfer_bot=0.18, chamfer_top=0.18,
        center_y=CY, mat=mats["diffuser"], parent=r_diff,
    )
    apply_boolean(p_diff, make_chamfered_slab("P_DiffCut", W - 8.0, D - 8.0, 3.5, 8.0, 2.0, center_y=CY), "DIFFERENCE")
    finalize_cad_shading(p_diff, 26.0)
    rigs["diffuser"] = r_diff
    rigs["diffuser_mesh"] = p_diff

    # --- 5.4 OwO Pad 1.6 mm Matte-Green FR-4 PCB (68 x 48 mm, Z = 7.2..8.8 mm) ---
    r_pcb = make_empty("P_PCB_Rig", p_root)
    Z_PBOT, Z_PTOP = 7.2, 8.8
    p_pcb = make_chamfered_slab(
        "P_MainPCB", width=68.0, depth=48.0,
        z0=Z_PBOT, z1=Z_PTOP, radius=2.0, chamfer_bot=0.10, chamfer_top=0.10,
        center_y=CY, mat=mats["pcb_green"], parent=r_pcb,
    )
    for idx, (sx, sy) in enumerate(screw_xy):
        apply_boolean(p_pcb, make_cylinder(f"P_PCBHole_{idx}", 2.3, 3.0, "Z", (sx, sy, 8.0), segs=16), "DIFFERENCE")
    # 3x MX switch center stem + stabilizer thru-holes
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        apply_boolean(p_pcb, make_cylinder(f"P_SwHole_{i}", 4.0, 3.0, "Z", (kx, CY, 8.0), segs=18), "DIFFERENCE")
    finalize_cad_shading(p_pcb, 26.0)

    # Copper traces & silkscreen
    for (bx, by, bw, bd) in [
        (0.0, CY + 13.0, 48.0, 0.7),
        (-24.0, CY + 18.0, 0.8, 12.0),
        (0.0, CY + 18.0, 0.8, 12.0),
        (0.0, CY - 12.0, 42.0, 0.7),
    ]:
        make_box(f"P_Trace_{bx}_{by}", (bw, bd, 0.06), (bx, by, Z_PTOP + 0.03), mat=mats["pcb_trace"], parent=r_pcb)

    # RP2040 (7x7 mm QFN-56) + 12 MHz crystal + GigaDevice GD25Q16E (SOP-8)
    add_ic_package("IC_RP2040", 7.0, 7.0, 0.90, +4.0, CY + 14.5, Z_PTOP, mats["ic_epoxy"], mats, r_pcb, "QFN")
    make_box("P_XTAL_12MHz", (3.2, 2.5, 0.75), (+11.2, CY + 14.5, Z_PTOP + 0.40), bevel=0.10, mat=mats["rf_shield"], parent=r_pcb)
    add_ic_package("IC_GD25Q16E", 5.0, 4.0, 1.45, +17.5, CY + 14.5, Z_PTOP, mats["ic_epoxy"], mats, r_pcb, "SOP")

    # TI TPS2116 Power Mux, TI TS3USB221A USB Mux, TPS7A2033, 2x USBLC6, SN74LV1T34
    add_ic_package("IC_TPS2116", 2.4, 1.8, 0.65, -9.0, CY + 17.0, Z_PTOP, mats["ic_power"], mats, r_pcb, "QFN")
    add_ic_package("IC_TS3USB221A", 2.6, 1.8, 0.60, -14.5, CY + 17.0, Z_PTOP, mats["ic_power"], mats, r_pcb, "QFN")
    add_ic_package("IC_P_TPS7A2033", 2.9, 1.6, 1.00, +13.0, CY + 20.0, Z_PTOP, mats["ic_power"], mats, r_pcb, "SOT")
    add_ic_package("IC_P_USBLC6_C", 2.9, 1.6, 1.00, -24.0, CY + 14.0, Z_PTOP, mats["ic_epoxy"], mats, r_pcb, "SOT")
    add_ic_package("IC_P_USBLC6_P", 2.9, 1.6, 1.00, -2.5, CY + 20.5, Z_PTOP, mats["ic_epoxy"], mats, r_pcb, "SOT")
    add_ic_package("IC_P_SN74LV1T34", 2.9, 1.6, 1.00, -14.5, CY + 12.0, Z_PTOP, mats["ic_power"], mats, r_pcb, "SOT")

    # 3x Underside Kailh CPG151101S11 5-Pin MX Hot-Swap Sockets (mounted on underside Z_PBOT!)
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        # Distinctive matte-black dual-cup angled hot-swap body + silver solder wings
        make_box(f"Kailh_Body_{i}", (10.5, 4.6, 1.85), (kx - 0.6, CY + 3.8, Z_PBOT - 0.95),
                 rot_euler=(0.0, 0.0, math.radians(16.0)), bevel=0.35, mat=mats["kailh_socket"], parent=r_pcb)
        make_box(f"Kailh_PadL_{i}", (2.4, 2.2, 0.65), (kx - 6.0, CY + 2.4, Z_PBOT - 0.35), mat=mats["gold"], parent=r_pcb)
        make_box(f"Kailh_PadR_{i}", (2.4, 2.2, 0.65), (kx + 4.8, CY + 5.2, Z_PBOT - 0.35), mat=mats["gold"], parent=r_pcb)

    # 6x SK6812MINI-E LEDs (3 south-facing per-key + 3 perimeter Diffuser Rim!)
    for i, (kx, lmat) in enumerate([(-KEY_PITCH, mats["led_cyan"]), (0.0, mats["led_cyan"]), (+KEY_PITCH, mats["led_amber"])]):
        add_sk6812_led(f"P_KeyLED_{i}", kx, CY - 5.2, Z_PTOP, lmat, mats, r_pcb, 0)
    for i, (lx, ly, lmat) in enumerate([(-30.0, CY - 14.0, mats["led_cyan"]), (0.0, CY - 20.5, mats["led_cyan"]), (+30.0, CY - 14.0, mats["led_amber"])]):
        add_sk6812_led(f"P_RimLED_{i}", lx, ly, Z_PTOP, lmat, mats, r_pcb, 0)

    # Rear Standalone GCT USB4105 USB-C Receptacle (X = -24.0, Y = -4.0, Z = 9.2 mm)
    make_usbc_receptacle("P_USBC_Standalone", (-24.0, -4.0, 9.2), +1.0, mats, r_pcb)

    # Rear Flush Mill-Max 399 4-Pin Gold Target Strip + 2x Ø6x3 mm N52 Magnets
    make_box("P_TargetRiser", (13.6, 3.2, 6.2), (0.0, -2.0, Z_PTOP + 3.1), bevel=0.14, mat=mats["insulator"], parent=r_pcb)
    make_box("P_TargetCarrier", (13.4, 1.4, 3.6), (0.0, -0.7, POGO_Z), bevel=0.14, mat=mats["insulator"], parent=r_pcb)
    for i, px in enumerate((-3.81, -1.27, +1.27, +3.81)):
        make_cylinder(f"P_TargetGold_{i}", 1.75, 0.70, "Y", (px, -0.10, POGO_Z), segs=20, bevel=0.06, mat=mats["gold"], parent=r_pcb)
    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        make_cylinder(f"P_Magnet_N52_{tag}", 6.0, 3.0, "Y", (side_sign * 22.0, -1.8, POGO_Z),
                      segs=32, bevel=0.16, mat=mats["nickel"], parent=r_pcb)

    # Pad 0603 passives
    for idx, (px, py, is_cap) in enumerate([
        (-5.0, CY + 14.5, True), (+9.5, CY + 19.5, True), (+17.5, CY + 19.5, False),
        (-19.0, CY + 17.0, True), (-19.0, CY + 14.0, False), (+23.5, CY + 14.5, True),
        (-11.0, CY - 14.0, False), (+11.0, CY - 14.0, False), (0.0, CY - 14.0, True),
    ]):
        add_0603_passive(f"P_0603_{idx}", px, py, Z_PTOP, mats, r_pcb, is_cap=is_cap)
    rigs["pcb"] = r_pcb

    # --- 5.5 1.5 mm Matte-Black FR-4 Switch Plate + Poron Plate Foam (Z = 13.8..15.3 mm) ---
    r_plate = make_empty("P_Plate_Rig", p_root)
    p_plate = make_chamfered_slab(
        "P_SwitchPlate_FR4", width=67.6, depth=47.6,
        z0=13.8, z1=15.3, radius=2.0, chamfer_top=0.12,
        center_y=CY, mat=mats["fr4_black"], parent=r_plate,
    )
    p_foam = make_chamfered_slab(
        "P_PoronFoam", width=65.0, depth=44.5,
        z0=11.6, z1=13.7, radius=1.8,
        center_y=CY, mat=mats["poron"], parent=r_plate,
    )
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        apply_boolean(p_plate, make_box(f"PlateCut_{i}", (14.0, 14.0, 4.0), (kx, CY, 14.5)), "DIFFERENCE")
        apply_boolean(p_foam, make_box(f"FoamCut_{i}", (14.4, 14.4, 4.0), (kx, CY, 12.6)), "DIFFERENCE")
    finalize_cad_shading(p_plate, 26.0)
    finalize_cad_shading(p_foam, 26.0)
    # Corner ENIG mounting accents on switch plate
    for idx, (sx, sy) in enumerate(screw_xy):
        make_cylinder(f"PlateRing_{idx}", 4.2, 0.12, "Z", (sx, sy, 15.36), segs=18, mat=mats["gold"], parent=r_plate)
    rigs["plate"] = r_plate

    # --- 5.6 3x TTC Silent Bluish White V2 Switches ---
    r_sw = make_empty("P_Switches_Rig", p_root)
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        make_ttc_silent_bluish_white_switch(f"TTC_Switch_{i}", kx, CY, 15.3, mats, r_sw)
    rigs["switches"] = r_sw

    # --- 5.7 Hollow CNC Matte-Black 6061 Aluminum Upper Housing (Z = 6.7..20.0 mm) ---
    r_shell = make_empty("P_Shell_Rig", p_root)
    p_shell = make_chamfered_slab(
        "P_AluminumShell", width=W, depth=D,
        z0=6.7, z1=20.0, radius=3.0, chamfer_bot=0.35, chamfer_top=0.90,
        center_y=CY, mat=mats["al_black"], parent=r_shell,
    )
    # Hollow internal underside cavity
    apply_boolean(p_shell, make_chamfered_slab("P_InnerCav", W - 6.0, D - 6.0, 5.5, 17.5, 2.2, center_y=CY), "DIFFERENCE")
    # Through-cut 3-key switch well on top face
    apply_boolean(p_shell, make_box("P_KeyWellCut", (58.8, 20.6, 8.0), (0.0, CY, 19.0), bevel=0.45, bevel_segs=2), "DIFFERENCE")
    # Rear mating cutouts (target strip, magnets, standalone USB-C)
    apply_boolean(p_shell, make_box("P_TargetCut", (13.8, 4.0, 4.0), (0.0, -0.5, POGO_Z)), "DIFFERENCE")
    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        apply_boolean(p_shell, make_cylinder(f"P_MagHole_{tag}", 6.35, 5.0, "Y", (side_sign * 22.0, -1.0, POGO_Z)), "DIFFERENCE")
    apply_boolean(p_shell, make_stadium_prism("P_USBCCut", 9.6, 3.8, 5.0, "Y", (-24.0, -1.0, 9.2)), "DIFFERENCE")
    finalize_cad_shading(p_shell, 26.0)
    rigs["shell"] = r_shell

    # --- 5.8 3x Sculpted Blank Matte-Black XDA PBT Keycaps ---
    r_caps = make_empty("P_Keycaps_Rig", p_root)
    key_base_z = KEY_TOP_Z - 8.6  # 19.6 mm -> rim at 28.2 mm
    for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        make_xda_keycap(f"P_Keycap_{i}", (kx, CY, key_base_z), mats["pbt"], r_caps)
    rigs["keycaps"] = r_caps
    rigs["root"] = p_root
    return rigs


# ---------------------------------------------------------------------------
# 6. Thin Brass & Cyan Dashed Explosion Guide Rods Builder
# ---------------------------------------------------------------------------

def make_dashed_guide_rod(name, p0_mm, p1_mm, diam_mm, dash_mm, gap_mm, mat, parent):
    """Build crisp thin dashed cylindrical guide segments between p0 and p1 (in mm)."""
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
# 7. Technical Dark-Graphite Studio Environment, Lighting & Cycles Setup
# ---------------------------------------------------------------------------

def build_studio_floor(mats):
    env = make_empty("Studio_Environment")
    # Large seamless matte-graphite engineering grid plane at Z = 0.0 mm
    bm = bmesh.new()
    s = 2.6  # 2.6 m radius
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
    world = bpy.data.worlds.new("R1_BlowoutStudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.005, 0.006, 0.009, 1.0)   # #14171D graphite horizon
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (0.014, 0.018, 0.025, 1.0)
    bg.inputs["Strength"].default_value = 0.22
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Calibrated macro studio softboxes: rich dark-graphite floor (#14171D), true matte-black 6061,
    # gleaming satin brass, emerald green PCB, crisp silver ESP32 shield, and pastel bluish-white TTC switches!
    # 1. Broad Front-Left Key Softbox
    add_area_light(
        "Key_FrontLeft", loc_mm=(-440.0, -300.0, 380.0), target_mm=(0.0, 10.0, 75.0),
        energy=2.8, size_x_mm=440.0, size_y_mm=320.0, color=(0.92, 0.96, 1.00), spread_deg=76.0,
    )
    # 2. Overhead Technical Softbox (illuminates PCB top, brass pocket, speaker cone & passive radiator cleanly)
    add_area_light(
        "Top_OverheadPanel", loc_mm=(20.0, 25.0, 560.0), target_mm=(0.0, 15.0, 70.0),
        energy=1.7, size_x_mm=420.0, size_y_mm=360.0, color=(0.98, 0.98, 1.00), spread_deg=72.0,
    )
    # 3. Warm Right-Rear Rim Light (carves matte-black silhouettes & makes satin brass gleam!)
    add_area_light(
        "Rim_WarmBackRight", loc_mm=(420.0, 320.0, 290.0), target_mm=(0.0, 20.0, 80.0),
        energy=2.6, size_x_mm=340.0, size_y_mm=260.0, color=(1.00, 0.80, 0.56), spread_deg=68.0,
    )
    # 4. Low Front-Right Fill Card (keeps underside Kailh sockets & matte-black flanks readable without washing out!)
    add_area_light(
        "Fill_FrontRight", loc_mm=(350.0, -320.0, 130.0), target_mm=(0.0, 0.0, 60.0),
        energy=0.95, size_x_mm=380.0, size_y_mm=220.0, color=(0.92, 0.96, 1.00), spread_deg=90.0,
    )
    # 5. Subtle Left-Rear Rim for Shot 5 (rear-left view of OwO Pad)
    add_area_light(
        "Rim_BackLeft", loc_mm=(-380.0, 320.0, 260.0), target_mm=(0.0, -20.0, 75.0),
        energy=1.4, size_x_mm=320.0, size_y_mm=220.0, color=(0.92, 0.96, 1.00), spread_deg=74.0,
    )


def configure_cycles_metal(scene, samples=64, width=1280, height=720, exposure=0.10):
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

    for k in ("screws", "foot", "brass", "diffuser", "pcb", "bulkhead", "pr", "speaker",
              "shell", "bare_amoled", "vhb", "cover_glass"):
        t_rigs[k].location = (0.0, 0.0, 0.0)
        set_hierarchy_visible(t_rigs[k], True)
    for k in ("screws", "foot", "brass", "diffuser", "pcb", "plate", "switches", "shell", "keycaps"):
        p_rigs[k].location = (0.0, 0.0, 0.0)
        set_hierarchy_visible(p_rigs[k], True)

    # Default pogo tips extended in exploded views
    for tip in t_rigs["pogo_tips"]:
        tip.location.y = -0.45 * MM

    # Default diffuser material (subtle glow)
    t_rigs["diffuser_mesh"].data.materials[0] = mats["diffuser"]
    p_rigs["diffuser_mesh"].data.materials[0] = mats["diffuser"]


def set_dz(rig, dz_mm):
    rig.location = (0.0, 0.0, dz_mm * MM)


def set_offset(rig, vec_mm):
    rig.location = (vec_mm[0] * MM, vec_mm[1] * MM, vec_mm[2] * MM)


# ---------------------------------------------------------------------------
# 9. Main Orchestrator — Render All 6 Studio Engineering Views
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

    tex_path = os.path.join(TMP_DIR, "amoled_r1_1200x900.png")
    generate_amoled_texture(tex_path)
    mats = create_materials(tex_path)

    floor_obj = build_studio_floor(mats)
    t_rigs = build_terminal_rigs(mats)
    p_rigs = build_owo_pad_rigs(mats)
    guide_root = make_empty("Explosion_GuideRods")

    setup_engineering_studio_lighting(scene)
    configure_cycles_metal(scene, samples=samples, width=1280, height=720, exposure=-0.28)
    cam = create_camera(scene)

    t_screw_xy = [(-31.2, TERM_CY - 34.8), (+31.2, TERM_CY - 34.8),
                  (-31.2, TERM_CY + 34.8), (+31.2, TERM_CY + 34.8)]
    p_screw_xy = [(-30.5, PAD_CY - 21.5), (+30.5, PAD_CY - 21.5),
                  (-30.5, PAD_CY + 21.5), (+30.5, PAD_CY + 21.5)]

    # ------------------------------------------------------------------
    # SHOT 1: 01-full-blowout.png — Full Hero Isometric Blowout
    # ------------------------------------------------------------------
    if only is None or "1" in only:
        reset_all_rigs(t_rigs, p_rigs, floor_obj, guide_root, mats)
        floor_obj.location.z = -20.0 * MM

        # Terminal exploded tiers (strictly zero overlap between every single tier!)
        # Note: speaker local Z spans [21.5, 67.5] mm; shell local Z spans [8.5, 70.0] mm.
        set_dz(t_rigs["screws"], -12.0)
        set_dz(t_rigs["foot"], 0.0)
        set_dz(t_rigs["brass"], 14.0)       # Z = 15..20
        set_dz(t_rigs["diffuser"], 30.0)    # Z = 36..38.5
        set_dz(t_rigs["pcb"], 48.0)         # Z = 57..64
        set_dz(t_rigs["bulkhead"], 74.0)    # Z = 88.5..90.5
        set_dz(t_rigs["pr"], 92.0)          # Z = 110..115
        set_dz(t_rigs["speaker"], 104.0)    # Z = 125.5..171.5 (clears PR & clears Shell!)
        set_dz(t_rigs["shell"], 172.0)      # Z = 180.5..242.0

        shell_z = Vector((0.0, 0.0, 172.0))
        set_offset(t_rigs["bare_amoled"], shell_z + RAMP_NORMAL * 18.0)
        set_offset(t_rigs["vhb"], shell_z + RAMP_NORMAL * 29.0)
        set_offset(t_rigs["cover_glass"], shell_z + RAMP_NORMAL * 40.0)

        # OwO Pad shifted forward -38 mm along -Y so both exploded towers read cleanly side-by-side!
        pad_dy = -38.0
        p_rigs["root"].location = (0.0, pad_dy * MM, 0.0)
        set_dz(p_rigs["screws"], -11.0)
        set_dz(p_rigs["foot"], 0.0)
        set_dz(p_rigs["brass"], 13.0)
        set_dz(p_rigs["diffuser"], 28.0)
        set_dz(p_rigs["pcb"], 46.0)
        set_dz(p_rigs["plate"], 70.0)
        set_dz(p_rigs["switches"], 94.0)
        set_dz(p_rigs["shell"], 124.0)
        set_dz(p_rigs["keycaps"], 156.0)

        # Crisp thin brass vertical corner guide rods + cyan display normal guide rods
        for i, (sx, sy) in enumerate(t_screw_xy):
            make_dashed_guide_rod(f"S1_TGuide_{i}", (sx, sy, -12.0), (sx, sy, 182.0), 0.45, 4.0, 3.5, mats["guide_brass"], guide_root)
        for i, (sx, sy) in enumerate(p_screw_xy):
            make_dashed_guide_rod(f"S1_PGuide_{i}", (sx, sy + pad_dy, -11.0), (sx, sy + pad_dy, 136.0), 0.42, 3.8, 3.4, mats["guide_brass"], guide_root)
        dc = t_rigs["disp_center"] + shell_z
        tangent_s = Vector((0.0, math.cos(RAMP_RAD), math.sin(RAMP_RAD)))
        for i, (dx, ds) in enumerate([(-23.0, -17.0), (+23.0, -17.0), (-23.0, +17.0), (+23.0, +17.0)]):
            p_base = dc + Vector((dx, 0.0, 0.0)) + tangent_s * ds
            make_dashed_guide_rod(f"S1_DispGuide_{i}", p_base, p_base + RAMP_NORMAL * 40.0, 0.42, 2.8, 2.6, mats["guide_cyan"], guide_root)

        bpy.context.view_layer.update()
        # Generous hero framing: zero clipping from bottom screws (-12 mm) to top AMOLED glass (~266 mm)!
        aim_camera(cam, loc_mm=(-640.0, -560.0, 385.0), target_mm=(-4.0, -8.0, 124.0), lens_mm=52.0, use_dof=False)
        scene.render.filepath = os.path.join(OUT_DIR, "01-full-blowout.png")
        print(f"[Render 1/6] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 2: 02-step1-base-acoustics.png — Step 1: Weighted Base, Diffuser & Acoustics
    # ------------------------------------------------------------------
    if only is None or "2" in only:
        reset_all_rigs(t_rigs, p_rigs, floor_obj, guide_root, mats)
        floor_obj.location.z = -18.0 * MM
        set_hierarchy_visible(p_rigs["root"], False)
        for k in ("pcb", "shell", "bare_amoled", "vhb", "cover_glass"):
            set_hierarchy_visible(t_rigs[k], False)

        # Clean zero-overlap vertical stack from M2.5 screws (-10) to DMA45-4 top (147.5 mm)
        set_dz(t_rigs["screws"], -10.0)
        set_dz(t_rigs["foot"], 0.0)
        set_dz(t_rigs["brass"], 13.0)       # Z = 14..19
        set_dz(t_rigs["diffuser"], 29.0)    # Z = 35..37.5
        set_dz(t_rigs["bulkhead"], 46.0)    # Z = 60.5..62.5
        set_dz(t_rigs["pr"], 68.0)          # Z = 86..91
        set_dz(t_rigs["speaker"], 82.0)     # Z = 103.5..149.5 (12.5 mm daylight above PR!)

        for i, (sx, sy) in enumerate(t_screw_xy):
            make_dashed_guide_rod(f"S2_Guide_{i}", (sx, sy, -10.0), (sx, sy, 66.0), 0.42, 3.2, 2.8, mats["guide_brass"], guide_root)
        make_dashed_guide_rod("S2_PR_Axis", (0.0, 46.0, 62.0), (0.0, 46.0, 96.0), 0.45, 2.8, 2.5, mats["guide_cyan"], guide_root)

        bpy.context.view_layer.update()
        aim_camera(cam, loc_mm=(-360.0, -255.0, 232.0), target_mm=(2.0, 46.0, 68.0), lens_mm=50.0, use_dof=False)
        scene.render.filepath = os.path.join(OUT_DIR, "02-step1-base-acoustics.png")
        print(f"[Render 2/6] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 3: 03-step2-motherboard-dock.png — Step 2: Single Modular Motherboard & Pogo Dock
    # ------------------------------------------------------------------
    if only is None or "3" in only:
        reset_all_rigs(t_rigs, p_rigs, floor_obj, guide_root, mats)
        set_hierarchy_visible(p_rigs["root"], False)
        for k in ("screws", "bulkhead", "pr", "speaker", "shell", "bare_amoled", "vhb", "cover_glass"):
            set_hierarchy_visible(t_rigs[k], False)

        # Foot + Brass Base + Diffuser Rim seated cleanly at Z = 0; Motherboard hovering +22 mm above!
        set_dz(t_rigs["pcb"], 22.0)
        for i, (sx, sy) in enumerate(t_screw_xy):
            make_dashed_guide_rod(f"S3_Guide_{i}", (sx, sy, 8.5), (sx, sy, 31.0), 0.40, 2.5, 2.2, mats["guide_brass"], guide_root)
        for i, mx in enumerate((-22.0, +22.0)):
            make_dashed_guide_rod(f"S3_Mag_{i}", (mx, -14.0, POGO_Z + 22.0), (mx, 0.5, POGO_Z + 22.0), 0.42, 2.2, 2.0, mats["guide_cyan"], guide_root)

        bpy.context.view_layer.update()
        aim_camera(cam, loc_mm=(-184.0, -150.0, 208.0), target_mm=(1.0, 41.0, 19.0), lens_mm=60.0, use_dof=False)
        scene.render.filepath = os.path.join(OUT_DIR, "03-step2-motherboard-dock.png")
        print(f"[Render 3/6] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 4: 04-step3-shell-display.png — Step 3: CNC Matte-Black Shell & 2.41" AMOLED Lamination
    # ------------------------------------------------------------------
    if only is None or "4" in only:
        reset_all_rigs(t_rigs, p_rigs, floor_obj, guide_root, mats)
        set_hierarchy_visible(p_rigs["root"], False)
        set_hierarchy_visible(t_rigs["screws"], False)

        # Lower chassis + motherboard + bulkhead + acoustics assembled at Z = 0 (speaker top = 67.5 mm);
        # Shell hovers cleanly at shell_dz = 68.0 (bottom = 76.5 mm -> 9.0 mm daylight above speaker!)
        shell_dz = 68.0
        set_dz(t_rigs["shell"], shell_dz)
        shell_v = Vector((0.0, 0.0, shell_dz))
        set_offset(t_rigs["bare_amoled"], shell_v + RAMP_NORMAL * 22.0)
        set_offset(t_rigs["vhb"], shell_v + RAMP_NORMAL * 34.0)
        set_offset(t_rigs["cover_glass"], shell_v + RAMP_NORMAL * 46.0)

        for i, (sx, sy) in enumerate(t_screw_xy):
            make_dashed_guide_rod(f"S4_ShellGuide_{i}", (sx, sy, 8.5), (sx, sy, 76.0), 0.42, 3.2, 2.8, mats["guide_brass"], guide_root)
        dc = t_rigs["disp_center"] + shell_v
        tangent_s = Vector((0.0, math.cos(RAMP_RAD), math.sin(RAMP_RAD)))
        for i, (dx, ds) in enumerate([(-24.0, -18.0), (+24.0, -18.0), (-24.0, +18.0), (+24.0, +18.0)]):
            p_base = dc + Vector((dx, 0.0, 0.0)) + tangent_s * ds
            make_dashed_guide_rod(f"S4_DispGuide_{i}", p_base, p_base + RAMP_NORMAL * 46.0, 0.42, 2.8, 2.6, mats["guide_cyan"], guide_root)

        bpy.context.view_layer.update()
        aim_camera(cam, loc_mm=(-385.0, -300.0, 275.0), target_mm=(2.0, 38.0, 88.0), lens_mm=52.0, use_dof=False)
        scene.render.filepath = os.path.join(OUT_DIR, "04-step3-shell-display.png")
        print(f"[Render 4/6] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 5: 05-step4-owo-pad-blowout.png — Step 4: Detachable OwO Pad Exploded Assembly
    # ------------------------------------------------------------------
    if only is None or "5" in only:
        reset_all_rigs(t_rigs, p_rigs, floor_obj, guide_root, mats)
        floor_obj.location.z = -18.0 * MM
        set_hierarchy_visible(t_rigs["root"], False)

        # Center OwO Pad cleanly over world origin (0, 0) with compact zero-overlap vertical spacing
        p_rigs["root"].location = (0.0, -PAD_CY * MM, 0.0)
        set_dz(p_rigs["screws"], -10.0)
        set_dz(p_rigs["foot"], 0.0)
        set_dz(p_rigs["brass"], 12.0)       # Z = 13..16.5
        set_dz(p_rigs["diffuser"], 26.0)    # Z = 30.5..32.7
        set_dz(p_rigs["pcb"], 44.0)         # Z = 51.2..52.8 (Kailh sockets visible underneath!)
        set_dz(p_rigs["plate"], 68.0)       # Z = 79.6..83.3
        set_dz(p_rigs["switches"], 94.0)    # Z = 103..119
        set_dz(p_rigs["shell"], 124.0)      # Z = 130.7..144
        set_dz(p_rigs["keycaps"], 154.0)    # Z = 173.6..182.2

        for i, (sx, sy) in enumerate(p_screw_xy):
            make_dashed_guide_rod(f"S5_PGuide_{i}", (sx, sy - PAD_CY, -10.0), (sx, sy - PAD_CY, 136.0), 0.42, 3.6, 3.2, mats["guide_brass"], guide_root)
        for i, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
            make_dashed_guide_rod(f"S5_SwAxis_{i}", (kx, 0.0, 52.0), (kx, 0.0, 178.0), 0.36, 3.0, 2.8, mats["guide_cyan"], guide_root)

        bpy.context.view_layer.update()
        # Full framing from bottom M2 screws (-10) to top XDA PBT keycaps (182.2) with generous margins!
        aim_camera(cam, loc_mm=(-380.0, 330.0, 285.0), target_mm=(0.0, 0.0, 86.0), lens_mm=48.0, use_dof=False)
        scene.render.filepath = os.path.join(OUT_DIR, "05-step4-owo-pad-blowout.png")
        print(f"[Render 5/6] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 6: 06-step5-final-dock.png — Step 5: Final Assembled Pair + Magnetic Snap-Dock (20 mm gap)
    # ------------------------------------------------------------------
    if only is None or "6" in only:
        reset_all_rigs(t_rigs, p_rigs, floor_obj, guide_root, mats)
        set_hierarchy_visible(t_rigs["screws"], False)
        set_hierarchy_visible(p_rigs["screws"], False)
        set_hierarchy_visible(t_rigs["bare_amoled"], False)
        set_hierarchy_visible(t_rigs["vhb"], False)
        t_rigs["diffuser_mesh"].data.materials[0] = mats["diffuser_glow"]
        p_rigs["diffuser_mesh"].data.materials[0] = mats["diffuser_glow"]

        dock_gap = 20.0
        p_rigs["root"].location = (0.0, -dock_gap * MM, 0.0)

        for i, mx in enumerate((-22.0, +22.0)):
            make_dashed_guide_rod(
                f"S6_MagAlign_{i}", (mx, -dock_gap - 0.5, POGO_Z), (mx, +0.5, POGO_Z),
                0.70, 2.4, 1.8, mats["guide_cyan"], guide_root,
            )
        make_dashed_guide_rod(
            "S6_PogoAlign", (0.0, -dock_gap + 0.2, POGO_Z), (0.0, -0.5, POGO_Z),
            0.42, 1.8, 1.8, mats["guide_brass"], guide_root,
        )

        bpy.context.view_layer.update()
        aim_camera(cam, loc_mm=(-286.0, -166.0, 162.0), target_mm=(0.0, 6.0, 28.0), lens_mm=54.0, use_dof=True, fstop=10.0)
        scene.render.filepath = os.path.join(OUT_DIR, "06-step5-final-dock.png")
        print(f"[Render 6/6] {scene.render.filepath}")
        bpy.ops.render.render(write_still=True)

    blend_out = os.path.join(TMP_DIR, "r01_blowout.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print(f"[Done] Saved blend -> {blend_out}")


if __name__ == "__main__":
    main()
