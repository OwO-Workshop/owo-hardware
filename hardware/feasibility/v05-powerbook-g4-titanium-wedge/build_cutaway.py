"""
OwO Terminal + OwO Pad — 3D IC & Connector Feasibility Cutaway for v05:
"PowerBook / Air Tapered Wedge Clamshell (3.1\" Wide)" (GitHub Issue #14)

Blender 5.2.1 LTS Cycles (Apple Silicon METAL) 1:1 millimeter-accurate internal
packaging, collision verification, X-Ray cutaway, and exploded stackup generator.

Outputs (1280x720 PNG, 56 samples + denoising, AgX - Medium High Contrast):
  1. docs/feasibility/v05-powerbook-g4-titanium-wedge/01-xray-internals.png
  2. docs/feasibility/v05-powerbook-g4-titanium-wedge/02-exploded-stackup.png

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
from bpy_extras.object_utils import world_to_camera_view
import numpy as np

# ---------------------------------------------------------------------------
# Exclusive Output & Temp Paths (Issue #14)
# ---------------------------------------------------------------------------
REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
OUT_DIR = os.path.join(
    REPO_ROOT, "docs/feasibility/v05-powerbook-g4-titanium-wedge"
)
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "feasibility-v05")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Exact v05 Dimensions (mm) — Matched 1:1 to v05 build_mockup.py & NOTES.md
# ---------------------------------------------------------------------------
W_SHARED = 82.0
LID_W = 82.0
LID_L = 52.0
LID_THICK = 5.5

# Non-existent claimed 3.1" 16:10 panel vs REAL 2.41" RM690B0 QSPI AMOLED
PHANTOM_31_W = 66.8
PHANTOM_31_H = 41.7
REAL_241_GLASS_W = 51.56
REAL_241_GLASS_H = 38.72
REAL_241_ACTIVE_W = 48.96
REAL_241_ACTIVE_H = 36.72
REAL_241_THICK = 0.90
AMOLED_CENTER_Y = 27.2  # Local Y inside lid from hinge edge

# Tapered Wedge Slope: 23.0 mm rear -> 16.0 mm front over 52.0 mm lid hypotenuse
H_REAR = 23.0
H_FRONT = 16.0
WEDGE_SIN = (H_REAR - H_FRONT) / LID_L
WEDGE_RAD = math.asin(WEDGE_SIN)  # 7.7364 deg
WEDGE_COS = math.cos(WEDGE_RAD)
DECK_RUN_Y = LID_L * WEDGE_COS  # 51.527 mm

Y_HINGE_CORNER = 25.50
Y_FRONT = Y_HINGE_CORNER - DECK_RUN_Y  # -26.027 mm
Y_REAR = 30.80
Y_DOCK_SEAM = 1.50  # Pad: [-26.03, +1.50] = 27.53 mm; Term: [+1.50, +30.80] = 29.30 mm

# Vertical Under-Stack
Z_FEET_TOP = 0.85
Z_BRASS_TOP = 3.00      # 2.15 mm satin C360 brass Weighted Base
Z_DIFF_TOP = 4.90       # 1.90 mm smoky PC Diffuser Rim

# Recessed 3-Key MX Well (Pad front half)
WELL_W = 59.6
WELL_D = 20.2
WELL_Y_CENTER = -12.35  # Y in [-22.45, -2.25]
KEY_PITCH = 19.05
KEY_BASE = 18.0
KEY_H = 5.80            # Low-profile PBT MX-stem keycap
KEY_RECESS = 0.65

# Exact MX + Kailh CPG151101S11 Datasheet Stackup (mm)
MX_PCB_TO_CAP_TOP = 13.40  # 11.6 mm MX stem + 1.8 mm low-profile cap crown
MX_PCB_TO_PLATE_TOP = 5.00
MX_PLATE_THICK = 1.50
PCB_THICK = 1.60
KAILH_SOCKET_H = 1.85      # Below PCB bottom
KAILH_INSUL_GAP = 0.50     # Min Kapton/insulator clearance over brass

# Exposed Brushed Brass Hinge Barrel
HINGE_W = 64.0
HINGE_DIA = 7.6
HINGE_Y = 28.10
HINGE_Z = 23.50
LID_OPEN_DEG = 110.0
LID_PHI_OPEN = math.radians(180.0 - LID_OPEN_DEG)  # +70 deg Euler X

# Lid Interposer Stackup (mm)
COVER_GLASS_T = 0.70
VHB_GAP_T = 0.25
PORON_T = 0.30
INTERPOSER_PCB_T = 0.80
FH12_ZIF_H = 2.00          # Hirose FH12-20S-0.5SH(55)
FH35_ZIF_H = 0.90          # Hirose FH35C-45S-0.3SHW(50)
LID_CNC_WALL_MIN = 1.20    # Min non-chatter 6061 wall across 82x52 mm span


def deck_z_at_y(y: float) -> float:
    if y >= Y_HINGE_CORNER:
        t = min(1.0, (y - Y_HINGE_CORNER) / max(0.01, (Y_REAR - Y_HINGE_CORNER)))
        return H_REAR - 0.95 * t
    t = max(0.0, min(1.0, (y - Y_FRONT) / DECK_RUN_Y))
    return H_FRONT + (H_REAR - H_FRONT) * t


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Read/Write & Anti-Aliased Technical Callout Engine
# ---------------------------------------------------------------------------
def write_png_rgba(path: str, img_rgba: np.ndarray) -> None:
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
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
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
    "d": ["00001", "00001", "01111", "10001", "10001", "10001", "01111"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
    "f": ["00110", "01000", "11100", "01000", "01000", "01000", "01000"],
    "g": ["00000", "01111", "10001", "10001", "01111", "00001", "01110"],
    "h": ["10000", "10000", "11110", "10001", "10001", "10001", "10001"],
    "i": ["00100", "00000", "01100", "00100", "00100", "00100", "01110"],
    "k": ["10000", "10000", "10010", "10100", "11000", "10100", "10010"],
    "l": ["01100", "00100", "00100", "00100", "00100", "00100", "01110"],
    "m": ["00000", "00000", "11010", "10101", "10101", "10001", "10001"],
    "n": ["00000", "00000", "11110", "10001", "10001", "10001", "10001"],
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
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "[": ["01110", "01000", "01000", "01000", "01000", "01000", "01110"],
    "]": ["01110", "00010", "00010", "00010", "00010", "00010", "01110"],
    '"': ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    "'": ["00100", "00100", "00000", "00000", "00000", "00000", "00000"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "<": ["00001", "00010", "00100", "01000", "00100", "00010", "00001"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "#": ["01010", "11111", "01010", "01010", "11111", "01010", "00000"],
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "~": ["00000", "00000", "01001", "10110", "00000", "00000", "00000"],
    "*": ["00000", "10101", "01110", "11111", "01110", "10101", "00000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def load_blender_render_rgba(path: str) -> np.ndarray:
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    arr = np.flipud(arr)  # Blender pixels are bottom-to-top; PNG is top-to-bottom
    bpy.data.images.remove(img)
    return arr


def draw_aa_rect(img, x0, y0, x1, y1, color, alpha=1.0, radius=6.0, border_color=None, border_w=1.5):
    h, w, _ = img.shape
    ix0 = max(0, int(math.floor(x0 - 3)))
    iy0 = max(0, int(math.floor(y0 - 3)))
    ix1 = min(w, int(math.ceil(x1 + 3)))
    iy1 = min(h, int(math.ceil(y1 + 3)))
    if ix1 <= ix0 or iy1 <= iy0:
        return
    yy, xx = np.mgrid[iy0:iy1, ix0:ix1].astype(np.float32)
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    hx = max(1.0, 0.5 * (x1 - x0) - radius)
    hy = max(1.0, 0.5 * (y1 - y0) - radius)
    qx = np.maximum(np.abs(xx - cx) - hx, 0.0)
    qy = np.maximum(np.abs(yy - cy) - hy, 0.0)
    sdf = np.sqrt(qx * qx + qy * qy) - radius
    fill = np.clip(0.5 - sdf, 0.0, 1.0) * alpha
    sub = img[iy0:iy1, ix0:ix1, :3]
    for c in range(3):
        sub[:, :, c] = sub[:, :, c] * (1.0 - fill) + color[c] * fill
    if border_color is not None and border_w > 0:
        ring = np.clip(border_w * 0.6 - np.abs(sdf), 0.0, 1.0) * min(1.0, alpha + 0.15)
        for c in range(3):
            sub[:, :, c] = sub[:, :, c] * (1.0 - ring) + border_color[c] * ring


def draw_aa_line(img, x0, y0, x1, y1, color, width=1.6, alpha=0.92):
    h, w, _ = img.shape
    pad = int(math.ceil(width + 3))
    ix0 = max(0, int(min(x0, x1)) - pad)
    iy0 = max(0, int(min(y0, y1)) - pad)
    ix1 = min(w, int(max(x0, x1)) + pad + 1)
    iy1 = min(h, int(max(y0, y1)) + pad + 1)
    if ix1 <= ix0 or iy1 <= iy0:
        return
    yy, xx = np.mgrid[iy0:iy1, ix0:ix1].astype(np.float32)
    dx, dy = x1 - x0, y1 - y0
    l2 = dx * dx + dy * dy + 1e-6
    t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / l2, 0.0, 1.0)
    px = x0 + t * dx
    py = y0 + t * dy
    d = np.sqrt((xx - px) ** 2 + (yy - py) ** 2)
    mask = np.clip((width * 0.5 + 0.6 - d), 0.0, 1.0) * alpha
    sub = img[iy0:iy1, ix0:ix1, :3]
    for c in range(3):
        sub[:, :, c] = sub[:, :, c] * (1.0 - mask) + color[c] * mask


def draw_aa_circle(img, cx, cy, r, color, alpha=1.0):
    h, w, _ = img.shape
    pad = int(math.ceil(r + 2))
    ix0 = max(0, int(cx) - pad)
    iy0 = max(0, int(cy) - pad)
    ix1 = min(w, int(cx) + pad + 1)
    iy1 = min(h, int(cy) + pad + 1)
    if ix1 <= ix0 or iy1 <= iy0:
        return
    yy, xx = np.mgrid[iy0:iy1, ix0:ix1].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    mask = np.clip(r + 0.5 - d, 0.0, 1.0) * alpha
    sub = img[iy0:iy1, ix0:ix1, :3]
    for c in range(3):
        sub[:, :, c] = sub[:, :, c] * (1.0 - mask) + color[c] * mask


def text_pixel_width(text: str, scale: int = 2, gap: int = 2) -> int:
    if not text:
        return 0
    return len(text) * (5 * scale + gap) - gap


def draw_crisp_text(img, text: str, x0: int, y0: int, color, scale: int = 2, gap: int = 2):
    h, w, _ = img.shape
    cx = int(round(x0))
    cy = int(round(y0))
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7.get(ch.upper(), FONT_5X7[" "]))
        for ri, row in enumerate(glyph):
            for ci, bit in enumerate(row):
                if bit == "1":
                    px0 = max(0, cx + ci * scale)
                    py0 = max(0, cy + ri * scale)
                    px1 = min(w, cx + (ci + 1) * scale)
                    py1 = min(h, cy + (ri + 1) * scale)
                    if px1 > px0 and py1 > py0:
                        img[py0:py1, px0:px1, 0] = color[0]
                        img[py0:py1, px0:px1, 1] = color[1]
                        img[py0:py1, px0:px1, 2] = color[2]
        cx += 5 * scale + gap


def project_mm_to_px(scene, cam, pt_mm, res_w=1280, res_h=720):
    co = world_to_camera_view(scene, cam, Vector((mm(pt_mm[0]), mm(pt_mm[1]), mm(pt_mm[2]))))
    return (co.x * res_w, (1.0 - co.y) * res_h)


def draw_callout(img, anchor_px, box_x, box_y, title, subtitle, accent_col, align="left"):
    """Draw anti-aliased leader line with dot and dark glass callout pill."""
    title_w = text_pixel_width(title, scale=2, gap=2)
    sub_w = text_pixel_width(subtitle, scale=1, gap=1) if subtitle else 0
    pad_x = 10
    pad_y = 7
    bw = max(title_w, sub_w) + 2 * pad_x + 6
    bh = (14 + (11 if subtitle else 0)) + 2 * pad_y

    x0 = box_x if align == "left" else box_x - bw
    y0 = box_y - bh * 0.5
    x1 = x0 + bw
    y1 = y0 + bh

    # Elbow point
    edge_x = x1 if align == "left" else x0
    elbow_x = edge_x + (16 if align == "left" else -16)
    edge_y = 0.5 * (y0 + y1)

    # Subtle dark shadow line behind leader for contrast
    draw_aa_line(img, anchor_px[0], anchor_px[1], elbow_x, edge_y, (0.04, 0.05, 0.07), width=3.4, alpha=0.65)
    draw_aa_line(img, elbow_x, edge_y, edge_x, edge_y, (0.04, 0.05, 0.07), width=3.4, alpha=0.65)
    draw_aa_line(img, anchor_px[0], anchor_px[1], elbow_x, edge_y, accent_col, width=1.7, alpha=0.95)
    draw_aa_line(img, elbow_x, edge_y, edge_x, edge_y, accent_col, width=1.7, alpha=0.95)
    draw_aa_circle(img, anchor_px[0], anchor_px[1], 4.8, (0.04, 0.05, 0.07), alpha=0.85)
    draw_aa_circle(img, anchor_px[0], anchor_px[1], 3.2, accent_col, alpha=1.0)

    # Dark translucent pill + colored left accent bar
    draw_aa_rect(img, x0, y0, x1, y1, (0.06, 0.07, 0.10), alpha=0.86, radius=6.0, border_color=accent_col, border_w=1.4)
    draw_aa_rect(img, x0 + 2, y0 + 4, x0 + 5.5, y1 - 4, accent_col, alpha=0.95, radius=1.5)
    draw_crisp_text(img, title, int(x0 + pad_x + 4), int(y0 + pad_y), (0.96, 0.98, 1.0), scale=2, gap=2)
    if subtitle:
        draw_crisp_text(img, subtitle, int(x0 + pad_x + 4), int(y0 + pad_y + 18), (0.78, 0.84, 0.90), scale=1, gap=1)


# ---------------------------------------------------------------------------
# Generate Crisp 2.41" Real AMOLED Texture (600x450 4:3)
# ---------------------------------------------------------------------------
def generate_real_241_amoled_texture(path: str) -> str:
    W, H = 600, 450
    img = np.zeros((H, W, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    # Soft cyan OLED glow
    d2 = ((xx - 300) / 210.0) ** 2 + ((yy - 195) / 130.0) ** 2
    g = np.exp(-d2 * 1.6) * 0.25
    img[:, :, 0] += 0.03 * g
    img[:, :, 1] += 0.24 * g
    img[:, :, 2] += 0.34 * g

    # Top bar
    img[0:38, :] = (0.03, 0.05, 0.08)
    img[38:40, :] = (0.14, 0.28, 0.38)

    def circle(cx, cy, r, col):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        m = np.clip((r + 1.2 - d) / 2.4, 0.0, 1.0)
        for c in range(3):
            img[:, :, c] = img[:, :, c] * (1 - m) + col[c] * m

    def arc(cx, cy, rx, ry, a0, a1, r, col):
        for i in range(90):
            t = math.radians(a0 + (a1 - a0) * i / 89.0)
            circle(cx + rx * math.cos(t), cy + ry * math.sin(t), r, col)

    # OwO face
    arc(165, 200, 26, 75, 130, 230, 6.0, (0.88, 0.97, 1.0))
    arc(435, 200, 26, 75, -50, 50, 6.0, (0.88, 0.97, 1.0))
    arc(238, 196, 26, 24, 195, 345, 7.0, (0.88, 0.97, 1.0))
    arc(362, 196, 26, 24, 195, 345, 7.0, (0.88, 0.97, 1.0))
    arc(300, 224, 24, 22, 18, 162, 6.5, (0.42, 0.92, 1.0))

    # Labels
    rgba = np.ones((H, W, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(img, 0.0, 1.0)
    draw_crisp_text(rgba, "2.41\" RM690B0 REAL", 16, 12, (0.45, 0.95, 1.0), scale=2, gap=2)
    draw_crisp_text(rgba, "600x450 QSPI AMOLED", 118, 345, (0.94, 0.97, 1.0), scale=3, gap=3)
    draw_crisp_text(rgba, "3.1\" AMOLED = NON-EXISTENT", 112, 392, (1.0, 0.42, 0.34), scale=2, gap=2)

    u8 = np.clip(rgba * 255.0, 0, 255).astype(np.uint8)
    write_png_rgba(path, u8)
    return path


# ---------------------------------------------------------------------------
# Scene & Materials (Blender 5.2.1 LTS Metal Cycles)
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
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 18

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.15


def make_principled_mat(
    name,
    color=(0.5, 0.5, 0.5, 1.0),
    metallic=0.0,
    roughness=0.4,
    alpha=1.0,
    emission=None,
    emission_strength=0.0,
    coat=0.0,
):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_xray_shell_mat(name, tint=(0.14, 0.18, 0.24, 1.0), edge_col=(0.45, 0.72, 0.92, 1.0), base_alpha=0.16, edge_alpha=0.58):
    """Crisp architectural X-Ray Fresnel glass shader so shell edges read cleanly while internals shine through."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nodes.new("ShaderNodeMixShader")
    transp = nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    lw = nodes.new("ShaderNodeLayerWeight")
    ramp = nodes.new("ShaderNodeValToRGB")

    lw.inputs["Blend"].default_value = 0.28
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (base_alpha, base_alpha, base_alpha, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (edge_alpha, edge_alpha, edge_alpha, 1.0)

    bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["Metallic"].default_value = 0.35
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Emission Color"].default_value = edge_col
    bsdf.inputs["Emission Strength"].default_value = 0.35

    links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], mix_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_collision_red_mat(name="Collision_Red", strength=2.6, opacity=0.52):
    """High-visibility glowing red volumetric collision highlight."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nodes.new("ShaderNodeMixShader")
    transp = nodes.new("ShaderNodeBsdfTransparent")
    emis = nodes.new("ShaderNodeEmission")
    lw = nodes.new("ShaderNodeLayerWeight")
    math_add = nodes.new("ShaderNodeMath")
    math_add.operation = "MULTIPLY_ADD"
    math_add.inputs[1].default_value = 0.42
    math_add.inputs[2].default_value = opacity
    math_add.use_clamp = True

    lw.inputs["Blend"].default_value = 0.35
    emis.inputs["Color"].default_value = (1.0, 0.06, 0.04, 1.0)
    emis.inputs["Strength"].default_value = strength

    links.new(lw.outputs["Facing"], math_add.inputs[0])
    links.new(math_add.outputs["Value"], mix_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    links.new(emis.outputs["Emission"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_amoled_mat(png_path):
    mat = bpy.data.materials.new("AMOLED_Real_241")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(png_path, check_existing=False)
    bsdf.inputs["Base Color"].default_value = (0.01, 0.01, 0.01, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Emission Strength"].default_value = 2.6
    links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_materials(amoled_png: str) -> dict:
    return {
        "xray_alu": make_xray_shell_mat("XRay_Alu", (0.10, 0.14, 0.20, 1.0), (0.48, 0.78, 0.98, 1.0), 0.055, 0.46),
        "xray_lid": make_xray_shell_mat("XRay_Lid", (0.10, 0.14, 0.20, 1.0), (0.55, 0.82, 1.0, 1.0), 0.055, 0.44),
        "xray_brass": make_xray_shell_mat("XRay_Brass", (0.68, 0.50, 0.20, 1.0), (0.95, 0.76, 0.36, 1.0), 0.22, 0.65),
        "solid_alu": make_principled_mat("Solid_SpaceBlack", (0.045, 0.048, 0.055, 1.0), metallic=0.82, roughness=0.38),
        "solid_brass": make_principled_mat("Solid_Brass", (0.76, 0.58, 0.27, 1.0), metallic=0.95, roughness=0.26),
        "feet": make_principled_mat("Silicone_Feet", (0.03, 0.03, 0.035, 1.0), metallic=0.0, roughness=0.78),
        "diffuser": make_principled_mat(
            "Diffuser_Rim", (0.18, 0.26, 0.30, 1.0), roughness=0.22, alpha=0.55,
            emission=(0.24, 0.84, 0.98, 1.0), emission_strength=1.25
        ),
        "pcb_green": make_principled_mat("PCB_FR4_Green", (0.035, 0.25, 0.10, 1.0), metallic=0.08, roughness=0.32, coat=0.35),
        "pcb_dark": make_principled_mat("PCB_Plate_Matte", (0.06, 0.07, 0.09, 1.0), metallic=0.05, roughness=0.45),
        "pcb_lid": make_principled_mat("PCB_Interposer_Teal", (0.04, 0.34, 0.28, 1.0), metallic=0.10, roughness=0.30, coat=0.3),
        "rf_can": make_principled_mat("ESP32_RF_Can", (0.74, 0.77, 0.80, 1.0), metallic=0.94, roughness=0.24),
        "ic_black": make_principled_mat("IC_Epoxy", (0.05, 0.055, 0.065, 1.0), metallic=0.05, roughness=0.38),
        "ic_cyan": make_principled_mat("IC_USB2514B", (0.08, 0.62, 0.88, 1.0), roughness=0.30, emission=(0.08, 0.62, 0.88, 1.0), emission_strength=0.45),
        "ic_teal": make_principled_mat("IC_CP2102N", (0.10, 0.78, 0.62, 1.0), roughness=0.30, emission=(0.10, 0.78, 0.62, 1.0), emission_strength=0.45),
        "ic_orange": make_principled_mat("IC_MAX98357A", (0.95, 0.45, 0.08, 1.0), roughness=0.30, emission=(0.95, 0.45, 0.08, 1.0), emission_strength=0.50),
        "ic_yellow": make_principled_mat("IC_PowerBuck", (0.95, 0.76, 0.12, 1.0), roughness=0.30, emission=(0.95, 0.76, 0.12, 1.0), emission_strength=0.40),
        "ic_magenta": make_principled_mat("IC_LM27762", (0.85, 0.18, 0.68, 1.0), roughness=0.30, emission=(0.85, 0.18, 0.68, 1.0), emission_strength=0.50),
        "ic_purple": make_principled_mat("IC_RP2040", (0.58, 0.30, 0.96, 1.0), roughness=0.30, emission=(0.58, 0.30, 0.96, 1.0), emission_strength=0.50),
        "steel": make_principled_mat("Stainless_USB", (0.72, 0.74, 0.78, 1.0), metallic=0.95, roughness=0.22),
        "gold": make_principled_mat("Gold_Contacts", (0.92, 0.72, 0.22, 1.0), metallic=0.96, roughness=0.20),
        "nickel": make_principled_mat("Magnet_Nickel", (0.82, 0.84, 0.88, 1.0), metallic=0.98, roughness=0.14),
        "zinc_hinge": make_principled_mat("Southco_Zinc", (0.54, 0.58, 0.64, 1.0), metallic=0.88, roughness=0.32),
        "fpc_amber": make_principled_mat("FPC_Polyimide", (0.85, 0.42, 0.06, 1.0), metallic=0.35, roughness=0.28, emission=(0.85, 0.38, 0.04, 1.0), emission_strength=0.45),
        "keycap": make_principled_mat("Keycap_PBT", (0.09, 0.10, 0.12, 1.0), roughness=0.52),
        "keycap_xray": make_xray_shell_mat("Keycap_XRay", (0.14, 0.16, 0.20, 1.0), (0.60, 0.72, 0.85, 1.0), 0.22, 0.58),
        "mx_body": make_principled_mat("MX_Switch_Body", (0.28, 0.32, 0.38, 1.0), roughness=0.32, alpha=0.72),
        "mx_stem": make_principled_mat("MX_Stem_Blue", (0.14, 0.64, 0.86, 1.0), roughness=0.35),
        "kailh_sock": make_principled_mat("Kailh_Socket", (0.10, 0.10, 0.12, 1.0), roughness=0.40),
        "speaker": make_principled_mat("Speaker_Racetrack", (0.16, 0.18, 0.22, 1.0), metallic=0.45, roughness=0.35),
        "speaker_cone": make_principled_mat("Speaker_Cone", (0.35, 0.38, 0.42, 1.0), metallic=0.30, roughness=0.50),
        "cap_blue": make_principled_mat("Cap_470uF", (0.10, 0.24, 0.62, 1.0), metallic=0.25, roughness=0.28),
        "glass": make_xray_shell_mat("Cover_Glass", (0.18, 0.24, 0.30, 1.0), (0.72, 0.88, 1.0, 1.0), 0.10, 0.42),
        "amoled": make_amoled_mat(amoled_png),
        "phantom_31": make_principled_mat(
            "Phantom_31_Warn", (1.0, 0.38, 0.08, 1.0), roughness=0.3,
            emission=(1.0, 0.38, 0.08, 1.0), emission_strength=2.2
        ),
        "seam_plane": make_xray_shell_mat("Dock_Seam_Plane", (0.05, 0.75, 0.95, 1.0), (0.25, 0.95, 1.0, 1.0), 0.14, 0.55),
        "collision_red": make_collision_red_mat("Collision_Red", strength=2.9, opacity=0.48),
        "collision_solid": make_principled_mat(
            "Collision_Solid_Edge", (1.0, 0.08, 0.06, 1.0), roughness=0.25,
            emission=(1.0, 0.08, 0.05, 1.0), emission_strength=2.8
        ),
        "rgb_led": make_principled_mat("RGB_LED", (0.25, 0.92, 1.0, 1.0), emission=(0.25, 0.92, 1.0, 1.0), emission_strength=3.2),
        "sweep": make_principled_mat("Studio_Sweep", (0.11, 0.125, 0.15, 1.0), roughness=0.68),
    }


# ---------------------------------------------------------------------------
# Geometry Helpers (mm coordinates -> SI meters)
# ---------------------------------------------------------------------------
def link_obj(obj, parent=None, col=None):
    target_col = col if col is not None else bpy.context.scene.collection
    if obj.name not in target_col.objects:
        target_col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_box(name, size_mm, center_mm, mat, parent=None, bevel_mm=0.0, rot_euler=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = mm(size_mm[0]), mm(size_mm[1]), mm(size_mm[2])
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel_mm > 0.0:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=mm(bevel_mm), segments=2,
            affect="EDGES", clamp_overlap=True
        )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector((mm(center_mm[0]), mm(center_mm[1]), mm(center_mm[2])))
    obj.rotation_euler = Euler(rot_euler, "XYZ")
    obj.data.materials.append(mat)
    return link_obj(obj, parent=parent)


def make_cyl(name, dia_mm, len_mm, center_mm, mat, parent=None, axis="Z", segs=32, rot_euler=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=mm(dia_mm * 0.5), radius2=mm(dia_mm * 0.5), depth=mm(len_mm)
    )
    if axis == "X":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"))
    elif axis == "Y":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector((mm(center_mm[0]), mm(center_mm[1]), mm(center_mm[2])))
    if rot_euler is not None:
        obj.rotation_euler = Euler(rot_euler, "XYZ")
    obj.data.materials.append(mat)
    return link_obj(obj, parent=parent)


def make_hollow_tube(name, od_mm, id_mm, len_mm, center_mm, mat, parent=None, axis="X", segs=40):
    bm = bmesh.new()
    r_out = mm(od_mm * 0.5)
    r_in = mm(id_mm * 0.5)
    half_l = mm(len_mm * 0.5)
    ring_o0, ring_o1, ring_i0, ring_i1 = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring_o0.append(bm.verts.new((r_out * ca, r_out * sa, -half_l)))
        ring_o1.append(bm.verts.new((r_out * ca, r_out * sa, +half_l)))
        ring_i0.append(bm.verts.new((r_in * ca, r_in * sa, -half_l)))
        ring_i1.append(bm.verts.new((r_in * ca, r_in * sa, +half_l)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ring_o0[i], ring_o0[j], ring_o1[j], ring_o1[i]))
        bm.faces.new((ring_i0[j], ring_i0[i], ring_i1[i], ring_i1[j]))
        bm.faces.new((ring_o0[j], ring_o0[i], ring_i0[i], ring_i0[j]))
        bm.faces.new((ring_o1[i], ring_o1[j], ring_i1[j], ring_i1[i]))
    if axis == "X":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector((mm(center_mm[0]), mm(center_mm[1]), mm(center_mm[2])))
    obj.data.materials.append(mat)
    return link_obj(obj, parent=parent)


def make_wedge_shell(name, y0, y1, z_bot, mat, parent=None, width=W_SHARED, bevel_mm=1.0):
    """Exact tapered wedge aluminum body from y0..y1 following deck_z_at_y(y)."""
    bm = bmesh.new()
    hw = mm(width * 0.5)
    ys = [y0, min(y1, Y_HINGE_CORNER)] if (y0 < Y_HINGE_CORNER < y1) else [y0, y1]
    if y0 < Y_HINGE_CORNER < y1:
        ys = [y0, Y_HINGE_CORNER, y1]

    # Build 2D profile in YZ and extrude along X
    pts_yz = []
    pts_yz.append((mm(ys[0]), mm(z_bot)))
    for y in ys:
        pts_yz.append((mm(y), mm(deck_z_at_y(y))))
    pts_yz.append((mm(ys[-1]), mm(z_bot)))

    v_left = [bm.verts.new((-hw, y, z)) for (y, z) in pts_yz]
    v_right = [bm.verts.new((+hw, y, z)) for (y, z) in pts_yz]
    bm.faces.new(list(reversed(v_left)))
    bm.faces.new(v_right)
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_left[i], v_left[j], v_right[j], v_right[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_mm > 0.0:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=mm(bevel_mm), segments=2,
            affect="EDGES", clamp_overlap=True
        )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    return link_obj(obj, parent=parent)


def make_frame_outline(name, w_mm, h_mm, border_mm, thick_mm, center_mm, mat, parent=None, rot_euler=(0, 0, 0)):
    """Hollow rectangular warning frame (e.g. phantom 3.1\" AMOLED)."""
    root = bpy.data.objects.new(name, None)
    root.location = Vector((mm(center_mm[0]), mm(center_mm[1]), mm(center_mm[2])))
    root.rotation_euler = Euler(rot_euler, "XYZ")
    link_obj(root, parent=parent)
    make_box(f"{name}_T", (w_mm, border_mm, thick_mm), (0, +(h_mm - border_mm) * 0.5, 0), mat, parent=root)
    make_box(f"{name}_B", (w_mm, border_mm, thick_mm), (0, -(h_mm - border_mm) * 0.5, 0), mat, parent=root)
    make_box(f"{name}_L", (border_mm, h_mm - 2 * border_mm, thick_mm), (-(w_mm - border_mm) * 0.5, 0, 0), mat, parent=root)
    make_box(f"{name}_R", (border_mm, h_mm - 2 * border_mm, thick_mm), (+(w_mm - border_mm) * 0.5, 0, 0), mat, parent=root)
    return root


def make_fpc_ribbon(name, pts_yz_mm, width_mm, thick_mm, mat, parent=None):
    """Sweep a smooth 10.5 mm wide 20-pin dynamic FPC along YZ centerline points."""
    bm = bmesh.new()
    hw = mm(width_mm * 0.5)
    ht = mm(thick_mm * 0.5)
    rings = []
    n = len(pts_yz_mm)
    for i, (y, z) in enumerate(pts_yz_mm):
        if i == 0:
            dy, dz = pts_yz_mm[1][0] - y, pts_yz_mm[1][1] - z
        elif i == n - 1:
            dy, dz = y - pts_yz_mm[i - 1][0], z - pts_yz_mm[i - 1][1]
        else:
            dy, dz = pts_yz_mm[i + 1][0] - pts_yz_mm[i - 1][0], pts_yz_mm[i + 1][1] - pts_yz_mm[i - 1][1]
        ln = math.hypot(dy, dz) + 1e-9
        ny, nz = -dz / ln, dy / ln
        yc, zc = mm(y), mm(z)
        v0 = bm.verts.new((-hw, yc + ny * ht, zc + nz * ht))
        v1 = bm.verts.new((+hw, yc + ny * ht, zc + nz * ht))
        v2 = bm.verts.new((+hw, yc - ny * ht, zc - nz * ht))
        v3 = bm.verts.new((-hw, yc - ny * ht, zc - nz * ht))
        rings.append((v0, v1, v2, v3))
    for i in range(n - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((a[k], a[kn], b[kn], b[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    return link_obj(obj, parent=parent)


def make_textured_quad(name, w_mm, h_mm, center_mm, mat, parent=None):
    bm = bmesh.new()
    hw, hh = mm(w_mm * 0.5), mm(h_mm * 0.5)
    v0 = bm.verts.new((-hw, -hh, 0.0))
    v1 = bm.verts.new((+hw, -hh, 0.0))
    v2 = bm.verts.new((+hw, +hh, 0.0))
    v3 = bm.verts.new((-hw, +hh, 0.0))
    f = bm.faces.new((v0, v1, v2, v3))
    uv = bm.loops.layers.uv.new("UVMap")
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for loop, coord in zip(f.loops, uvs):
        loop[uv].uv = coord
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector((mm(center_mm[0]), mm(center_mm[1]), mm(center_mm[2])))
    obj.data.materials.append(mat)
    return link_obj(obj, parent=parent)


# ---------------------------------------------------------------------------
# Exact Numerical Clearance & Collision Audit (Printed to stdout!)
# ---------------------------------------------------------------------------
def run_numerical_audit() -> dict:
    # 1. Front MX + Kailh Z-Stackup at Key Center (Y = -12.35 mm) and Front Key Edge (Y = -21.35 mm)
    deck_center = deck_z_at_y(WELL_Y_CENTER)  # 17.86 mm
    deck_front_key = deck_z_at_y(WELL_Y_CENTER - 9.0)  # 16.64 mm
    cap_top_center = deck_center - KEY_RECESS  # 17.21 mm
    pcb_top_center = cap_top_center - MX_PCB_TO_CAP_TOP  # 3.81 mm
    pcb_bot_center = pcb_top_center - PCB_THICK  # 2.21 mm
    kailh_bot_center = pcb_bot_center - KAILH_SOCKET_H  # 0.36 mm!
    min_safe_z_v05_brass = Z_BRASS_TOP + KAILH_INSUL_GAP  # 3.50 mm (above 2.15 mm brass + 0.85 mm feet + 0.50 mm gap)
    min_safe_z_spec_brass = 1.00 + 3.50 + KAILH_INSUL_GAP  # 5.00 mm (with standard 3.5 mm brass + 1.0 mm feet)

    mx_clash_v05 = kailh_bot_center - min_safe_z_v05_brass  # -3.14 mm!
    mx_clash_spec = kailh_bot_center - min_safe_z_spec_brass  # -4.64 mm!
    # At front edge of key tilted by 7.74 deg: drops by 9.0 * sin(7.74) = 1.21 mm -> Z = -0.85 mm (below desk!)
    kailh_front_z = kailh_bot_center - 9.0 * WEDGE_SIN

    # 2. Lid 5.5 mm Stackup at Interposer Chin
    lid_stack_fh12 = COVER_GLASS_T + VHB_GAP_T + REAL_241_THICK + PORON_T + INTERPOSER_PCB_T + FH12_ZIF_H + LID_CNC_WALL_MIN
    lid_clash_fh12 = LID_THICK - lid_stack_fh12  # 5.50 - 6.15 = -0.65 mm!
    lid_stack_ips = COVER_GLASS_T + VHB_GAP_T + 2.50 + PORON_T + INTERPOSER_PCB_T + FH12_ZIF_H + LID_CNC_WALL_MIN
    lid_clash_ips = LID_THICK - lid_stack_ips  # 5.50 - 7.75 = -2.25 mm!

    # 3. Hinge Barrel Ø7.6 mm vs Southco ST-4A (9.5x9.5 mm) & Dynamic FPC
    hinge_boss_clash = HINGE_DIA - 9.50  # -1.90 mm
    hinge_ear_w = (W_SHARED - HINGE_W) * 0.5  # 9.0 mm
    hinge_ear_clash = hinge_ear_w - 9.50  # -0.50 mm
    barrel_id = HINGE_DIA - 2.0  # 5.60 mm (1.0 mm brass wall/side)
    fpc_r_max = barrel_id * 0.5  # 2.80 mm
    premoflex_clash = fpc_r_max - 4.00  # -1.20 mm radius (-2.40 mm dia)

    # 4. Detachable Rear Terminal Depth (29.30 mm outer -> 25.30 mm inner)
    rear_inner_d = (Y_REAR - Y_DOCK_SEAM) - 4.0  # 25.30 mm
    esp_vert_clash = rear_inner_d - 25.50  # -0.20 mm before USB-C/pogo/keepout!
    esp_horiz_usbc_clash = rear_inner_d - (18.0 + 8.80)  # -1.50 mm!
    esp_horiz_usbc_mag_clash = rear_inner_d - (18.0 + 8.80 + 4.0)  # -5.50 mm!

    # 5. Detachable Pad 3rd USB-C Clash
    pad_rear_margin = Y_DOCK_SEAM - (WELL_Y_CENTER + WELL_D * 0.5)  # 1.50 - (-2.25) = 3.75 mm
    pad_usbc_clash = pad_rear_margin - 7.30  # -3.55 mm straight into middle MX switch!

    # 6. Speaker Volume & Fit
    dma45_y_clash = rear_inner_d - 46.0  # -20.70 mm
    spk30_y_clash = rear_inner_d - 30.0  # -4.70 mm

    audit = {
        "deck_center_z": deck_center,
        "deck_front_key_z": deck_front_key,
        "pcb_top_center": pcb_top_center,
        "pcb_bot_center": pcb_bot_center,
        "kailh_bot_center": kailh_bot_center,
        "kailh_front_z": kailh_front_z,
        "mx_clash_v05": mx_clash_v05,
        "mx_clash_spec": mx_clash_spec,
        "lid_stack_fh12": lid_stack_fh12,
        "lid_clash_fh12": lid_clash_fh12,
        "lid_stack_ips": lid_stack_ips,
        "lid_clash_ips": lid_clash_ips,
        "hinge_boss_clash": hinge_boss_clash,
        "hinge_ear_clash": hinge_ear_clash,
        "barrel_id": barrel_id,
        "fpc_r_max": fpc_r_max,
        "premoflex_clash": premoflex_clash,
        "rear_inner_d": rear_inner_d,
        "esp_vert_clash": esp_vert_clash,
        "esp_horiz_usbc_clash": esp_horiz_usbc_clash,
        "esp_horiz_usbc_mag_clash": esp_horiz_usbc_mag_clash,
        "pad_rear_margin": pad_rear_margin,
        "pad_usbc_clash": pad_usbc_clash,
        "dma45_y_clash": dma45_y_clash,
        "spk30_y_clash": spk30_y_clash,
    }
    print("\n================ v05 NUMERICAL CLEARANCE AUDIT ================")
    for k, v in audit.items():
        print(f"  {k:28s} = {v:+.2f} mm")
    print("===============================================================\n")
    return audit


# ---------------------------------------------------------------------------
# Build Complete 1:1 Internal Assembly (Supports both X-Ray & Exploded Modes!)
# ---------------------------------------------------------------------------
def build_v05_assembly(mats: dict, exploded: bool = False):
    """
    Build all physical parts of v05 at 1:1 datasheet dimensions.
    If exploded=False: assembled X-Ray cutaway with glowing red collision volumes.
    If exploded=True: crisp vertical Z-exploded stackup + lid normal explosion.
    """
    root = bpy.data.objects.new("v05_Feasibility_Root", None)
    link_obj(root)

    # Vertical explosion offsets (mm) for View 2
    dz_feet = -42.0 if exploded else 0.0
    dz_brass = -31.0 if exploded else 0.0
    dz_diff = -19.0 if exploded else 0.0
    dz_pcb = -4.0 if exploded else 0.0
    dz_shell = +17.0 if exploded else 0.0
    dz_keys = +35.0 if exploded else 0.0
    dz_hinge = +20.0 if exploded else 0.0
    dz_lid_root = +24.0 if exploded else 0.0
    # Local lid normal offsets (along local Z of lid, perpendicular to display face)
    dn_lid_shell = -14.0 if exploded else 0.0
    dn_interposer = -3.0 if exploded else 0.0
    dn_amoled = +7.0 if exploded else 0.0
    dn_glass = +16.0 if exploded else 0.0

    shell_mat = mats["solid_alu"] if exploded else mats["xray_alu"]
    lid_mat = mats["solid_alu"] if exploded else mats["xray_lid"]
    brass_mat = mats["solid_brass"] if exploded else mats["xray_brass"]
    keycap_mat = mats["keycap"] if exploded else mats["keycap_xray"]

    anchors = {}

    # -----------------------------------------------------------------------
    # 1. Silicone Feet (0.85 mm)
    # -----------------------------------------------------------------------
    feet_grp = bpy.data.objects.new("Layer_Feet", None)
    feet_grp.location = Vector((0, 0, mm(dz_feet)))
    link_obj(feet_grp, parent=root)
    for fx in (-31.0, +31.0):
        for fy in (-18.5, +23.0):
            make_cyl(f"Foot_{fx}_{fy}", 9.0, Z_FEET_TOP, (fx, fy, Z_FEET_TOP * 0.5), mats["feet"], parent=feet_grp, axis="Z")
    anchors["feet"] = (31.0, -18.5, Z_FEET_TOP * 0.5 + dz_feet)

    # -----------------------------------------------------------------------
    # 2. Satin C360 Brass Weighted Base (2.15 mm: Z = 0.85..3.00)
    # -----------------------------------------------------------------------
    brass_grp = bpy.data.objects.new("Layer_BrassBase", None)
    brass_grp.location = Vector((0, 0, mm(dz_brass)))
    link_obj(brass_grp, parent=root)
    brass_d = Y_REAR - Y_FRONT
    brass_yc = 0.5 * (Y_FRONT + Y_REAR)
    brass_zc = 0.5 * (Z_FEET_TOP + Z_BRASS_TOP)
    make_box("Brass_WeightedBase", (W_SHARED - 1.2, brass_d - 1.2, Z_BRASS_TOP - Z_FEET_TOP),
             (0, brass_yc, brass_zc), brass_mat, parent=brass_grp, bevel_mm=0.6)
    # Red breakthrough patch on brass base showing Kailh sockets punching right through!
    make_box("RED_Brass_Breakthrough", (54.0, 14.5, 2.55), (0, WELL_Y_CENTER, brass_zc - 0.1),
             mats["collision_red"], parent=brass_grp, bevel_mm=0.3)
    anchors["brass"] = (+14.0, WELL_Y_CENTER, brass_zc + dz_brass)

    # -----------------------------------------------------------------------
    # 3. Smoky PC RGB Diffuser Rim (1.90 mm: Z = 3.00..4.90) + 6x SK6812MINI-E
    # -----------------------------------------------------------------------
    diff_grp = bpy.data.objects.new("Layer_Diffuser", None)
    diff_grp.location = Vector((0, 0, mm(dz_diff)))
    link_obj(diff_grp, parent=root)
    diff_zc = 0.5 * (Z_BRASS_TOP + Z_DIFF_TOP)
    make_frame_outline("Diffuser_Rim_Ring", W_SHARED - 0.4, brass_d - 0.4, 2.8, Z_DIFF_TOP - Z_BRASS_TOP,
                       (0, brass_yc, diff_zc), mats["diffuser"], parent=diff_grp)
    for lx, ly in [(-28, Y_FRONT + 2.5), (0, Y_FRONT + 2.5), (+28, Y_FRONT + 2.5),
                   (-38.5, 10.0), (+38.5, 10.0), (0, Y_REAR - 2.5)]:
        make_box(f"LED_{lx}_{ly}", (3.2, 2.8, 1.4), (lx, ly, diff_zc), mats["rgb_led"], parent=diff_grp)
    anchors["diffuser"] = (-39.0, -8.0, diff_zc + dz_diff)

    # -----------------------------------------------------------------------
    # 4. Outer CNC Aluminum Tapered Wedge Shell (16.0 -> 23.0 mm)
    # -----------------------------------------------------------------------
    shell_grp = bpy.data.objects.new("Layer_TopShell", None)
    shell_grp.location = Vector((0, 0, mm(dz_shell)))
    link_obj(shell_grp, parent=root)
    # Pad front shell & Terminal rear shell
    make_wedge_shell("Shell_Pad_Front", Y_FRONT, Y_DOCK_SEAM - 0.15, Z_DIFF_TOP, shell_mat, parent=shell_grp, bevel_mm=0.9)
    make_wedge_shell("Shell_Term_Rear", Y_DOCK_SEAM + 0.15, Y_REAR, Z_DIFF_TOP, shell_mat, parent=shell_grp, bevel_mm=0.9)
    # Glowing cyan detachable dock seam marker plane at Y = +1.50 mm
    make_box("Dock_Seam_Marker", (W_SHARED + 1.5, 0.25, 15.0), (0, Y_DOCK_SEAM, 12.2),
             mats["seam_plane"], parent=shell_grp)
    anchors["shell"] = (-38.0, 14.0, 18.0 + dz_shell)

    # -----------------------------------------------------------------------
    # 5. Base Electronics Layer (PCBs, ALL Tier-1 ICs, USB-C, Pogo, Speaker)
    # -----------------------------------------------------------------------
    pcb_grp = bpy.data.objects.new("Layer_Electronics", None)
    pcb_grp.location = Vector((0, 0, mm(dz_pcb)))
    link_obj(pcb_grp, parent=root)

    # 5A. Rear OwO Terminal Motherboard (78 x 25.3 x 1.6 mm inside Y in [+3.5, +28.8])
    z_mb_top = 8.40
    z_mb_c = z_mb_top - PCB_THICK * 0.5
    make_box("PCB_Terminal_Mainboard", (77.6, 25.0, PCB_THICK), (0, 16.15, z_mb_c),
             mats["pcb_green"], parent=pcb_grp, bevel_mm=0.15)

    # ESP32-S3-WROOM-1-N16R8 (25.5 x 18.0 x 3.1 mm, horizontal along X so it fits in 25.3 mm Y,
    # STILL colliding with Rear USB-C at X=+24 mm & Front Magnet at X=+16.5 mm!)
    esp_x, esp_y = +20.0, 17.2
    make_box("ESP32_S3_Substrate", (25.5, 18.0, 0.8), (esp_x, esp_y, z_mb_top + 0.4), mats["pcb_dark"], parent=pcb_grp)
    make_box("ESP32_S3_RF_Can", (18.0, 17.6, 2.4), (esp_x - 3.6, esp_y, z_mb_top + 0.8 + 1.2), mats["rf_can"], parent=pcb_grp, bevel_mm=0.2)
    # Gold PCB antenna meander on right +6.5 mm overhang
    for ay in (-5.5, -2.0, +1.5, +5.0):
        make_box(f"ESP32_Ant_{ay}", (5.2, 0.8, 0.15), (esp_x + 9.2, esp_y + ay, z_mb_top + 0.88), mats["gold"], parent=pcb_grp)
    anchors["esp32"] = (esp_x, esp_y, z_mb_top + 3.0 + dz_pcb)

    # 2x Rear GCT USB4105-GF-A USB-C Receptacles (8.94 W x 7.30 D x 3.26 H mm) at X = +-24.0 mm, Y = 25.15 mm
    for sx_label, ux in [("L", -24.0), ("R", +24.0)]:
        make_box(f"USBC_Rear_{sx_label}", (8.94, 7.30, 3.26), (ux, Y_REAR - 2.0 - 3.65, z_mb_top + 1.63),
                 mats["steel"], parent=pcb_grp, bevel_mm=0.35)
        make_box(f"USBC_Tongue_{sx_label}", (6.2, 3.0, 0.8), (ux, Y_REAR - 2.0 - 1.8, z_mb_top + 1.63),
                 mats["ic_black"], parent=pcb_grp)
    anchors["usbc_rear"] = (-24.0, 25.15, z_mb_top + 3.0 + dz_pcb)

    # USB2514B-AEZC (6x6x0.9 mm QFN-36) + 24 MHz xtal
    make_box("IC_USB2514B", (6.0, 6.0, 0.9), (-11.5, 19.5, z_mb_top + 0.45), mats["ic_cyan"], parent=pcb_grp)
    make_box("XTAL_24MHz", (3.2, 2.5, 0.7), (-11.5, 14.0, z_mb_top + 0.35), mats["steel"], parent=pcb_grp)
    anchors["usb2514b"] = (-11.5, 19.5, z_mb_top + 1.0 + dz_pcb)

    # CP2102N-A02-GQFN28 (4x4x0.8 mm) + 2x MMBT3904
    make_box("IC_CP2102N", (4.0, 4.0, 0.8), (-4.0, 14.5, z_mb_top + 0.4), mats["ic_teal"], parent=pcb_grp)
    make_box("Q_MMBT3904_1", (2.9, 2.4, 1.0), (-4.0, 10.5, z_mb_top + 0.5), mats["ic_black"], parent=pcb_grp)

    # TPS562201DDCR + 4x4x2.0 mm Power Inductor + LM27762DSSR (3x2 mm) + TPS7A2033
    make_box("IC_TPS562201", (2.9, 2.8, 1.1), (+3.2, 13.5, z_mb_top + 0.55), mats["ic_yellow"], parent=pcb_grp)
    make_box("L_Power_4x4", (4.0, 4.0, 2.0), (+3.2, 18.0, z_mb_top + 1.0), mats["zinc_hinge"], parent=pcb_grp, bevel_mm=0.2)
    make_box("IC_LM27762", (3.0, 2.0, 0.8), (+3.5, 22.8, z_mb_top + 0.4), mats["ic_magenta"], parent=pcb_grp)
    make_box("IC_TPS7A2033", (2.9, 2.8, 1.1), (-0.5, 22.5, z_mb_top + 0.55), mats["ic_yellow"], parent=pcb_grp)

    # 3x TPS2553 + 3x USBLC6-2SC6 + DRV5032 Hall Sensor
    for idx, (px, py) in enumerate([(-19.0, 18.5), (+8.2, 9.5), (-18.0, 9.0)]):
        make_box(f"IC_TPS2553_{idx}", (2.9, 2.8, 1.1), (px, py, z_mb_top + 0.55), mats["ic_yellow"], parent=pcb_grp)
    for idx, (ex, ey) in enumerate([(-24.0, 19.2), (+24.0, 19.2), (0.0, 10.2)]):
        make_box(f"IC_USBLC6_{idx}", (2.9, 2.8, 1.0), (ex, ey, z_mb_top + 0.5), mats["ic_black"], parent=pcb_grp)
    make_box("IC_DRV5032_Hall", (2.9, 2.4, 1.0), (-16.5, 6.4, z_mb_top + 0.5), mats["ic_teal"], parent=pcb_grp)

    # MAX98357A (3x3 mm) + 470 uF Bulk Cap (Ø8 x 6.5 mm) + Slim 28x14x4.5 mm Racetrack Speaker!
    make_box("IC_MAX98357A", (3.0, 3.0, 0.8), (-29.5, 16.0, z_mb_top + 0.4), mats["ic_orange"], parent=pcb_grp)
    make_cyl("Cap_470uF_10V", 8.0, 6.5, (-33.5, 21.5, z_mb_top + 3.25), mats["cap_blue"], parent=pcb_grp, axis="Z")
    # Slim Laptop Racetrack Speaker (28 x 14 x 4.5 mm) stacked above rear-left bay
    spk_z = z_mb_top + 4.8
    make_box("Speaker_28x14_Frame", (28.0, 14.0, 4.5), (-23.0, 12.0, spk_z), mats["speaker"], parent=pcb_grp, bevel_mm=1.2)
    make_box("Speaker_28x14_Cone", (23.0, 9.5, 0.8), (-23.0, 12.0, spk_z + 2.1), mats["speaker_cone"], parent=pcb_grp, bevel_mm=0.6)
    anchors["speaker"] = (-26.0, 12.0, spk_z + 2.2 + dz_pcb)

    # Base-side 20-pin 0.5 mm ZIF (Hirose FH12-20S: 14.5 x 5.6 x 2.0 mm) centered at rear clutch
    make_box("ZIF_Base_FH12_20S", (14.5, 5.6, 2.0), (0.0, 24.8, z_mb_top + 1.0), mats["ic_black"], parent=pcb_grp)

    # Detachable Dock Interface at Y = +1.50 mm: Mill-Max 829 (4-pin pogo) + 4x N52 Ø6x3 mm Magnets
    make_box("MillMax_829_Body", (10.2, 7.5, 3.5), (0.0, Y_DOCK_SEAM + 4.0, 9.8), mats["ic_black"], parent=pcb_grp)
    for pi in range(4):
        px = (pi - 1.5) * 2.54
        make_cyl(f"Pogo_Pin_{pi}", 1.2, 3.0, (px, Y_DOCK_SEAM + 0.4, 9.8), mats["gold"], parent=pcb_grp, axis="Y")
    for mx in (-16.5, +16.5):
        make_cyl(f"Mag_Term_{mx}", 6.0, 3.0, (mx, Y_DOCK_SEAM + 2.2, 9.8), mats["nickel"], parent=pcb_grp, axis="Y")
        make_cyl(f"Mag_Pad_{mx}", 6.0, 3.0, (mx, Y_DOCK_SEAM - 2.2, 9.8), mats["nickel"], parent=pcb_grp, axis="Y")

    # 5B. Front OwO Pad PCB (76 x 22 x 1.6 mm) + Kailh Hot-Swap Sockets + RP2040/Mux + 3rd USB-C!
    # Placed at exact Z demanded by recessed MX keycaps (PCB top = 3.81 mm -> PCB bottom = 2.21 mm -> Kailh bottom = 0.36 mm!)
    z_pad_pcb_top = deck_z_at_y(WELL_Y_CENTER) - KEY_RECESS - MX_PCB_TO_CAP_TOP  # 3.81 mm!
    z_pad_pcb_c = z_pad_pcb_top - PCB_THICK * 0.5  # 3.01 mm
    pad_tilt = (WEDGE_RAD, 0.0, 0.0)
    make_box("PCB_Pad_Keypad", (76.0, 22.0, PCB_THICK), (0.0, WELL_Y_CENTER, z_pad_pcb_c),
             mats["pcb_green"], parent=pcb_grp, rot_euler=pad_tilt)

    # 3x Kailh CPG151101S11 Underside Hot-Swap Sockets (15.0 x 9.5 x 1.85 mm) -> BUST THROUGH BRASS BASE!
    for ki, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        kz = z_pad_pcb_top - PCB_THICK - KAILH_SOCKET_H * 0.5
        make_box(f"Kailh_Socket_{ki}", (15.0, 9.5, KAILH_SOCKET_H), (kx, WELL_Y_CENTER, kz),
                 mats["kailh_sock"], parent=pcb_grp, rot_euler=pad_tilt)
        make_box(f"Kailh_ClipL_{ki}", (2.4, 3.2, 1.9), (kx - 5.0, WELL_Y_CENTER, kz), mats["gold"], parent=pcb_grp, rot_euler=pad_tilt)
        make_box(f"Kailh_ClipR_{ki}", (2.4, 3.2, 1.9), (kx + 5.0, WELL_Y_CENTER, kz), mats["gold"], parent=pcb_grp, rot_euler=pad_tilt)

    # Detachable OwO Pad Delta Silicon (squeezed into tiny side wings outside 59.6 mm key well!)
    make_box("IC_RP2040", (7.0, 7.0, 0.9), (-34.2, -13.0, z_pad_pcb_top + 0.45), mats["ic_purple"], parent=pcb_grp, rot_euler=pad_tilt)
    make_box("IC_GD25Q16E", (5.0, 6.0, 1.5), (-34.2, -5.0, z_pad_pcb_top + 0.75), mats["ic_black"], parent=pcb_grp, rot_euler=pad_tilt)
    make_box("IC_TPS2116", (2.1, 1.6, 0.6), (+34.0, -7.0, z_pad_pcb_top + 0.3), mats["ic_yellow"], parent=pcb_grp, rot_euler=pad_tilt)
    make_box("IC_TS3USB221A", (2.0, 1.5, 0.55), (+34.0, -11.0, z_pad_pcb_top + 0.28), mats["ic_cyan"], parent=pcb_grp, rot_euler=pad_tilt)
    # 3rd GCT USB4105-GF-A on Pad rear face (Y = +1.5 -> -5.8 mm) PLUNGING -3.55 mm into center MX switch!
    make_box("USBC_Pad_Standalone", (8.94, 7.30, 3.26), (0.0, Y_DOCK_SEAM - 3.65, z_pad_pcb_top + 2.8),
             mats["steel"], parent=pcb_grp, bevel_mm=0.35)

    # RED COLLISION ZONE #1: Front MX + Kailh Socket Floor Breakthrough (-3.14 mm into brass & feet!)
    if not exploded:
        make_box("RED_CLASH_1_MX_FLOOR", (56.5, 16.5, 3.50), (0.0, WELL_Y_CENTER, 1.90),
                 mats["collision_red"], parent=pcb_grp, bevel_mm=0.4)
        # RED COLLISION ZONE #2A: Rear Terminal ESP32-S3 vs Rear USB-C & Magnet (-5.5 mm!)
        make_box("RED_CLASH_2A_ESP_USBC", (11.5, 9.2, 4.2), (+24.0, 23.0, z_mb_top + 2.0),
                 mats["collision_red"], parent=pcb_grp, bevel_mm=0.35)
        # RED COLLISION ZONE #2B: Detachable Pad 3rd USB-C plunging -3.55 mm into middle MX switch!
        make_box("RED_CLASH_2B_PAD_USBC", (10.5, 5.2, 4.4), (0.0, -3.5, z_pad_pcb_top + 3.0),
                 mats["collision_red"], parent=pcb_grp, bevel_mm=0.35)
    anchors["clash_mx"] = (-19.05, WELL_Y_CENTER - 4.0, 1.6 + dz_pcb)
    anchors["clash_esp"] = (+24.0, 23.0, z_mb_top + 2.5 + dz_pcb)
    anchors["clash_pad_usbc"] = (0.0, -3.5, z_pad_pcb_top + 3.5 + dz_pcb)
    anchors["pcb_layer"] = (+32.0, -5.0, z_pad_pcb_c + dz_pcb)

    # -----------------------------------------------------------------------
    # 6. 1.5 mm Switch Plate + 3x Full-Height MX Switches + 5.8 mm Keycaps
    # -----------------------------------------------------------------------
    keys_grp = bpy.data.objects.new("Layer_MX_Keys", None)
    keys_grp.location = Vector((0, 0, mm(dz_keys)))
    link_obj(keys_grp, parent=root)

    z_plate_c = z_pad_pcb_top + MX_PCB_TO_PLATE_TOP - MX_PLATE_THICK * 0.5  # 8.06 mm
    make_box("Switch_Plate_1p5mm", (WELL_W - 0.8, WELL_D - 0.8, MX_PLATE_THICK),
             (0.0, WELL_Y_CENTER, z_plate_c), mats["pcb_dark"], parent=keys_grp, rot_euler=pad_tilt)

    for ki, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        # Lower + Upper MX switch housing (15.6 x 15.6 mm, sits on PCB top -> +8.0 mm)
        make_box(f"MX_Housing_{ki}", (15.0, 15.0, 8.0), (kx, WELL_Y_CENTER, z_pad_pcb_top + 4.0),
                 mats["mx_body"], parent=keys_grp, bevel_mm=0.4, rot_euler=pad_tilt)
        # Tactile Bluish-Teal Stem (extends up to +11.6 mm above PCB top)
        make_box(f"MX_Stem_{ki}", (4.2, 4.2, 4.0), (kx, WELL_Y_CENTER, z_pad_pcb_top + 9.6),
                 mats["mx_stem"], parent=keys_grp, rot_euler=pad_tilt)
        # Low-profile 5.8 mm sculpted PBT MX keycap (top at +13.4 mm above PCB top)
        make_box(f"MX_Keycap_{ki}", (KEY_BASE, KEY_BASE, KEY_H), (kx, WELL_Y_CENTER, z_pad_pcb_top + MX_PCB_TO_CAP_TOP - KEY_H * 0.5),
                 keycap_mat, parent=keys_grp, bevel_mm=1.2, rot_euler=pad_tilt)
    anchors["keys"] = (-19.05, WELL_Y_CENTER, z_pad_pcb_top + 11.5 + dz_keys)

    # -----------------------------------------------------------------------
    # 7. Brushed Brass Hinge Barrel (Ø7.6 mm), 2x Southco ST-4A (9.5x9.5 mm) & 20-pin Dynamic FPC
    # -----------------------------------------------------------------------
    hinge_grp = bpy.data.objects.new("Layer_Hinge_FPC", None)
    hinge_grp.location = Vector((0, 0, mm(dz_hinge)))
    link_obj(hinge_grp, parent=root)

    # Hollow Ø7.6 mm OD / Ø5.6 mm ID Satin-Brass Hinge Barrel
    make_hollow_tube("Hinge_Brass_Barrel", HINGE_DIA, HINGE_DIA - 2.0, HINGE_W,
                     (0.0, HINGE_Y, HINGE_Z), brass_mat, parent=hinge_grp, axis="X")

    # 2x Southco ST-4A-8S-33 (9.5 x 9.5 x 7.0 mm boss envelope + Ø4.0 mm steel shaft)
    for sx_label, hx in [("L", -35.5), ("R", +35.5)]:
        make_box(f"Southco_ST4A_Boss_{sx_label}", (7.0, 9.5, 9.5), (hx, HINGE_Y, HINGE_Z),
                 mats["zinc_hinge"], parent=hinge_grp, bevel_mm=0.5)
        make_cyl(f"Southco_ST4A_Shaft_{sx_label}", 4.0, 14.0, (hx + (-4.5 if hx > 0 else 4.5), HINGE_Y, HINGE_Z),
                 mats["steel"], parent=hinge_grp, axis="X")
        # RED COLLISION ZONE #4: 9.5x9.5 mm Southco boss bursts out of Ø7.6 mm barrel (-1.9 mm)!
        make_box(f"RED_CLASH_4_HINGE_{sx_label}", (7.6, 10.1, 10.1), (hx, HINGE_Y, HINGE_Z),
                 mats["collision_red"], parent=hinge_grp, bevel_mm=0.5)
    anchors["clash_hinge"] = (+35.5, HINGE_Y, HINGE_Z + 3.0 + dz_hinge)

    # 20-Pin 1-Layer RA Polyimide Dynamic FPC C-loop (10.5 mm wide, 0.35 mm visual thickness for clarity)
    fpc_pts = [
        (24.8, z_mb_top + 1.8 - dz_hinge + dz_pcb),
        (27.2, z_mb_top + 3.8 - dz_hinge + dz_pcb),
        (28.5, HINGE_Z - 4.0),
    ]
    # Tight R = 2.65 mm C-loop arc inside Ø5.6 mm hollow barrel bore!
    r_loop = 2.65
    for k in range(17):
        ang = math.radians(-110.0 + 215.0 * (k / 16.0))
        fpc_pts.append((HINGE_Y + r_loop * math.cos(ang), HINGE_Z + r_loop * math.sin(ang)))
    # Exit upward BEHIND the AMOLED glass into the Lid Interposer ZIF (never in front of screen!)
    phi = LID_PHI_OPEN
    for s in (4.0, 7.8, 11.2):
        # Local lid Z = -3.8 mm (rear interposer plane) -> world offset = +3.8*sin(phi) in Y, -3.8*cos(phi) in Z
        fy = Y_HINGE_CORNER + s * math.cos(phi) + 3.8 * math.sin(phi)
        fz = H_REAR + s * math.sin(phi) - 3.8 * math.cos(phi)
        fpc_pts.append((fy, fz))
    make_fpc_ribbon("FPC_Dynamic_20Pin_Loop", fpc_pts, 10.5, 0.45, mats["fpc_amber"], parent=hinge_grp)
    anchors["fpc"] = (0.0, HINGE_Y, HINGE_Z + dz_hinge)

    # -----------------------------------------------------------------------
    # 8. Ultra-Thin 5.5 mm CNC Lid Assembly (Open at 110°)
    # -----------------------------------------------------------------------
    lid_root = bpy.data.objects.new("Layer_Lid_Root", None)
    lid_root.location = Vector((0.0, mm(Y_HINGE_CORNER), mm(H_REAR + dz_lid_root)))
    lid_root.rotation_euler = Euler((LID_PHI_OPEN, 0.0, 0.0), "XYZ")
    link_obj(lid_root, parent=root)

    # Note: In lid local coords (when rotated by +70 deg around X):
    #   +Y_local goes UP along the lid length (0..52 mm)
    #   -Z_local faces the USER (front screen face is at Z_local = 0, rear aluminum back is at Z_local = +5.5 mm!)
    # Wait: let's verify! At rot_x = +70 deg:
    #   local (0, 1, 0) -> world (0, cos 70, sin 70) = (0, +0.342, +0.940) -> UP & slightly REAR (20 deg recline!)
    #   local (0, 0, 1) -> world (0, -sin 70, cos 70) = (0, -0.940, +0.342) -> FORWARD toward user!
    # YES! So +Z_local faces FORWARD toward the user (cover glass at +Z_local), and -Z_local is the REAR aluminum back!
    # Let's place lid thickness in Z_local in [-LID_THICK, 0.0] (back wall at -5.5 mm, front glass at 0.0 mm)!

    # 8A. CNC 6061 Aluminum Lid Back Shell (5.5 mm thick total, Z_local in [-5.5, 0.0])
    make_box("Lid_CNC_BackShell", (LID_W, LID_L, LID_THICK), (0.0, LID_L * 0.5, -LID_THICK * 0.5 + dn_lid_shell),
             lid_mat, parent=lid_root, bevel_mm=0.9)

    # 8B. Mandatory Lid Interposer PCB (44 x 10 x 0.8 mm) + FH35C-45S (0.9 mm) + FH12-20S (2.0 mm)
    # Stacked right behind the lower chin of the AMOLED glass:
    # Front glass [0.0..-0.70], VHB [-0.70..-0.95], AMOLED [-0.95..-1.85], Poron [-1.85..-2.15],
    # Interposer PCB [-2.15..-2.95], FH12-20S ZIF [-2.95..-4.95], Rear CNC Wall [-4.95..-6.15] -> PUNCHES -0.65 mm OUT BACK!
    z_interp_c = -2.55 + dn_interposer
    make_box("Lid_Interposer_PCB", (44.0, 10.0, INTERPOSER_PCB_T), (0.0, 10.5, z_interp_c),
             mats["pcb_lid"], parent=lid_root)
    make_box("Lid_ZIF_FH35C_45S", (18.0, 3.8, FH35_ZIF_H), (0.0, 13.0, z_interp_c - 0.85),
             mats["ic_black"], parent=lid_root)
    make_box("Lid_ZIF_FH12_20S", (14.5, 5.6, FH12_ZIF_H), (0.0, 7.6, z_interp_c - 1.40),
             mats["ic_orange"], parent=lid_root)

    # RED COLLISION ZONE #3: 6.15 mm Lid Interposer Stack vs 5.50 mm Lid (-0.65 mm out back wall!)
    make_box("RED_CLASH_3_LID_THICK", (46.0, 11.5, 2.2), (0.0, 10.5, -5.25 + dn_interposer),
             mats["collision_red"], parent=lid_root, bevel_mm=0.35)

    # 8C. Real 2.41" BOE B024JMV-N50-6DP0 (RM690B0) Bare AMOLED (51.56 x 38.72 x 0.90 mm)
    z_oled_c = -1.40 + dn_amoled
    make_box("AMOLED_Real_241_Glass", (REAL_241_GLASS_W, REAL_241_GLASS_H, REAL_241_THICK),
             (0.0, AMOLED_CENTER_Y, z_oled_c), mats["ic_black"], parent=lid_root)
    make_textured_quad("AMOLED_Real_241_Active", REAL_241_ACTIVE_W, REAL_241_ACTIVE_H,
                       (0.0, AMOLED_CENTER_Y + 0.4, z_oled_c + REAL_241_THICK * 0.5 + 0.04), mats["amoled"], parent=lid_root)

    # Phantom 3.1" (66.8 x 41.7 mm) Amber/Red Warning Frame showing non-existent panel footprint!
    make_frame_outline("Phantom_31_Frame", PHANTOM_31_W, PHANTOM_31_H, 1.35, 0.45,
                       (0.0, AMOLED_CENTER_Y, z_oled_c + 0.55), mats["phantom_31"], parent=lid_root)

    # 8D. 0.70 mm Cover Glass (78.8 x 48.8 mm)
    make_box("Lid_Cover_Glass", (78.8, 48.8, COVER_GLASS_T), (0.0, LID_L * 0.5, -COVER_GLASS_T * 0.5 + dn_glass),
             mats["glass"], parent=lid_root, bevel_mm=0.25)

    # Compute world-space anchors for lid features
    def lid_to_world(pt_local_mm):
        m = Matrix.Translation((0.0, Y_HINGE_CORNER, H_REAR + dz_lid_root)) @ Euler((LID_PHI_OPEN, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
        v = m @ Vector(pt_local_mm)
        return (v.x, v.y, v.z)

    anchors["amoled_real"] = lid_to_world((-18.0, AMOLED_CENTER_Y + 12.0, z_oled_c + 0.5))
    anchors["phantom_31"] = lid_to_world((+33.4, AMOLED_CENTER_Y + 16.0, z_oled_c + 0.6))
    anchors["clash_lid"] = lid_to_world((-20.0, 10.5, -5.0 + dn_interposer) if not exploded else (+20.0, 10.5, -5.0 + dn_interposer))
    anchors["lid_glass"] = lid_to_world((+35.0, 36.0, -0.35 + dn_glass))
    anchors["lid_shell"] = lid_to_world((-39.0, 44.0, -2.8 + dn_lid_shell))

    return root, anchors


# ---------------------------------------------------------------------------
# Studio Environment & Lighting
# ---------------------------------------------------------------------------
def build_studio(mats: dict, floor_z_mm: float = 0.0):
    # Clean dark-slate engineering studio floor & backdrop
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=mm(900.0))
    mesh = bpy.data.meshes.new("Studio_Floor")
    bm.to_mesh(mesh)
    bm.free()
    floor = bpy.data.objects.new("Studio_Floor", mesh)
    floor.location = Vector((0, 0, mm(floor_z_mm)))
    floor.data.materials.append(mats["sweep"])
    link_obj(floor)

    # World subtle ambient gradient
    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.055, 0.072, 1.0)
        bg.inputs["Strength"].default_value = 0.65

    def add_area(name, loc_mm, tgt_mm, sx, sy, energy, col=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = mm(sx)
        ld.size_y = mm(sy)
        ld.energy = energy
        ld.color = col
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector((mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2])))
        lo.rotation_euler = (Vector((mm(tgt_mm[0]), mm(tgt_mm[1]), mm(tgt_mm[2]))) - lo.location).to_track_quat("-Z", "Y").to_euler()
        link_obj(lo)

    add_area("Key_FrontLeft", (-320, -210, 310), (0, 5, 25), 340, 220, 2.2, (0.96, 0.98, 1.0))
    add_area("Fill_Right", (340, -110, 240), (0, 5, 20), 320, 200, 1.35, (0.88, 0.94, 1.0))
    add_area("Rim_RearTop", (40, 270, 280), (0, 20, 30), 360, 120, 2.6, (1.0, 0.95, 0.88))
    add_area("Under_Fill", (-180, -240, 40), (0, -8, 6), 240, 90, 0.55, (0.85, 0.92, 1.0))


def setup_camera(loc_mm, tgt_mm, lens_mm=58.0):
    cd = bpy.data.cameras.new("Cam")
    co = bpy.data.objects.new("Cam", cd)
    link_obj(co)
    co.location = Vector((mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2])))
    tgt = Vector((mm(tgt_mm[0]), mm(tgt_mm[1]), mm(tgt_mm[2])))
    co.rotation_euler = (tgt - co.location).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens_mm
    cd.sensor_width = 36.0
    cd.clip_start = mm(2.0)
    cd.clip_end = mm(5000.0)
    bpy.context.scene.camera = co
    return co


# ---------------------------------------------------------------------------
# Render 1: Isometric 3/4 X-Ray Internals & Red Collision Cutaway
# ---------------------------------------------------------------------------
def render_view1_xray(amoled_png: str):
    reset_scene()
    mats = build_materials(amoled_png)
    build_studio(mats, floor_z_mm=-2.2)
    _, anchors = build_v05_assembly(mats, exploded=False)
    cam = setup_camera(loc_mm=(-214.0, -208.0, 150.0), tgt_mm=(0.0, 4.0, 29.0), lens_mm=51.0)

    scene = bpy.context.scene
    raw_path = os.path.join(TMP_DIR, "01_xray_raw.png")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP_DIR, "v05_xray.blend"))
    scene.render.filepath = raw_path
    bpy.ops.render.render(write_still=True)

    # Composite crisp camera-projected engineering callouts & verdict header
    img = load_blender_render_rgba(raw_path)

    # Top Title Banner
    draw_aa_rect(img, 18, 14, 1262, 62, (0.04, 0.05, 0.08), alpha=0.88, radius=8.0, border_color=(0.35, 0.55, 0.72), border_w=1.3)
    draw_crisp_text(img, "v05 POWERBOOK WEDGE (82x57.9mm, 16->23mm) - 1:1 X-RAY IC & COLLISION AUDIT", 34, 24, (0.96, 0.98, 1.0), scale=2, gap=2)
    draw_crisp_text(img, "UNIFIED: FAIL (4 BLOCKERS)  |  DETACHABLE OWO PAD: HARD FAIL (7 BLOCKERS)  |  PCBWAY SCORE: 3.4/10 (U) / 1.7/10 (D)", 34, 46, (1.0, 0.48, 0.36), scale=1, gap=1)

    # Left Column Callouts
    red = (1.0, 0.24, 0.20)
    amb = (1.0, 0.68, 0.16)
    cyn = (0.30, 0.88, 1.0)
    grn = (0.32, 0.92, 0.52)

    draw_callout(img, project_mm_to_px(scene, cam, anchors["amoled_real"]), 24, 125,
                 "REAL 2.41\" RM690B0", "51.6x38.7mm (42% LID AREA)", cyn, align="left")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["clash_lid"]), 24, 215,
                 "CLASH #3: 5.5mm LID", "6.15mm INTERPOSER (-0.65mm)", red, align="left")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["speaker"]), 24, 315,
                 "TINY 28x14mm SPEAKER", "DMA45/30mm IMPOSSIBLE (<14cm3)", amb, align="left")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["usb2514b"]), 24, 415,
                 "USB2514B + CP2102N", "MAX98357A + 470uF + LM27762", grn, align="left")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["clash_mx"]), 24, 530,
                 "CLASH #1: MX FLOOR", "KAILH BUSTS BRASS (-3.14mm!)", red, align="left")

    # Right Column Callouts
    draw_callout(img, project_mm_to_px(scene, cam, anchors["phantom_31"]), 1256, 125,
                 "3.1\" AMOLED = FAKE", "NO TIER-1 PART (IPS=7.75mm)", amb, align="right")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["clash_hinge"]), 1256, 220,
                 "CLASH #4: ST-4A HINGE", "9.5mm BOSS > O7.6mm (-1.9mm)", red, align="right")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["fpc"]), 1256, 315,
                 "20-PIN DYNAMIC FPC", "O5.6mm ID -> R=2.8mm TIGHT", amb, align="right")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["clash_esp"]), 1256, 420,
                 "CLASH #2A: ESP32/USBC", "25.3mm BAY OVERLAP (-5.5mm)", red, align="right")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["clash_pad_usbc"]), 1256, 530,
                 "CLASH #2B: PAD USB-C", "HITS CENTER MX (-3.55mm!)", red, align="right")

    # Bottom Color Legend Strip
    draw_aa_rect(img, 18, 662, 1262, 706, (0.04, 0.05, 0.08), alpha=0.88, radius=7.0, border_color=(0.30, 0.42, 0.56), border_w=1.2)
    legend_items = [
        ((1.0, 0.14, 0.10), "RED = HARD COLLISION"),
        ((1.0, 0.60, 0.10), "AMBER = 3.1\" PHANTOM / FPC"),
        ((0.76, 0.78, 0.82), "SILVER = ESP32-S3 / USB-C"),
        ((0.08, 0.65, 0.90), "CYAN = USB2514B / SEAM"),
        ((0.58, 0.30, 0.96), "PURPLE = PAD RP2040"),
        ((0.95, 0.45, 0.08), "ORANGE = MAX98357A / ZIF"),
    ]
    lx = 32
    for col, txt in legend_items:
        draw_aa_rect(img, lx, 677, lx + 14, 691, col, alpha=1.0, radius=3.0)
        draw_crisp_text(img, txt, lx + 20, 681, (0.90, 0.94, 0.98), scale=1, gap=1)
        lx += text_pixel_width(txt, scale=1, gap=1) + 42

    out_path = os.path.join(OUT_DIR, "01-xray-internals.png")
    write_png_rgba(out_path, np.clip(img * 255.0, 0, 255).astype(np.uint8))
    print("WROTE VIEW 1:", out_path)


# ---------------------------------------------------------------------------
# Render 2: Isometric Exploded Stackup with Exact mm Layer Callouts
# ---------------------------------------------------------------------------
def render_view2_exploded(amoled_png: str):
    reset_scene()
    mats = build_materials(amoled_png)
    build_studio(mats, floor_z_mm=-48.0)
    _, anchors = build_v05_assembly(mats, exploded=True)
    cam = setup_camera(loc_mm=(-278.0, -272.0, 186.0), tgt_mm=(0.0, 8.0, 26.0), lens_mm=46.0)

    scene = bpy.context.scene
    raw_path = os.path.join(TMP_DIR, "02_exploded_raw.png")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP_DIR, "v05_exploded.blend"))
    scene.render.filepath = raw_path
    bpy.ops.render.render(write_still=True)

    img = load_blender_render_rgba(raw_path)

    # Top Title Banner
    draw_aa_rect(img, 18, 14, 1262, 62, (0.04, 0.05, 0.08), alpha=0.88, radius=8.0, border_color=(0.35, 0.55, 0.72), border_w=1.3)
    draw_crisp_text(img, "v05 EXPLODED Z-STACKUP - EXACT DATASHEET LAYER THICKNESSES & COLLISIONS", 34, 24, (0.96, 0.98, 1.0), scale=2, gap=2)
    draw_crisp_text(img, "FRONT WEDGE: 21.00mm REQ vs 17.86mm AVAIL (-3.14mm FAIL)  |  5.5mm LID: 6.15mm REQ vs 5.50mm AVAIL (-0.65mm FAIL)", 34, 46, (1.0, 0.52, 0.34), scale=1, gap=1)

    red = (1.0, 0.24, 0.20)
    amb = (1.0, 0.68, 0.16)
    cyn = (0.30, 0.88, 1.0)
    grn = (0.32, 0.92, 0.52)
    slv = (0.76, 0.82, 0.90)

    # Left Stackup Labels (Top -> Bottom)
    draw_callout(img, project_mm_to_px(scene, cam, anchors["lid_shell"]), 24, 118,
                 "5.50mm CNC LID SHELL", "1.2mm WALL = CNC CHATTER RISK", amb, align="left")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["amoled_real"]), 24, 205,
                 "0.90mm 2.41\" AMOLED", "RM690B0 (3.1\" DOES NOT EXIST)", cyn, align="left")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["keys"]), 24, 305,
                 "MX + 1.5mm PLATE", "5.8mm CAP + 11.6mm STEM = 13.4mm", grn, align="left")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["shell"]), 24, 405,
                 "CNC 6061 TOP SHELL", "16.0->23.0mm (7.74 DEG TAPER)", slv, align="left")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["diffuser"]), 24, 515,
                 "1.90mm DIFFUSER RIM", "SMOKY PC + 6x SK6812MINI-E", cyn, align="left")

    # Right Stackup Labels (Top -> Bottom)
    draw_callout(img, project_mm_to_px(scene, cam, anchors["lid_glass"]), 1256, 118,
                 "0.70mm COVER GLASS", "+0.25mm VHB/OCA GAP", slv, align="right")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["clash_lid"]), 1256, 205,
                 "LID INTERPOSER: FAIL", "0.8 PCB + 2.0 ZIF = 6.15mm!", red, align="right")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["clash_hinge"]), 1256, 300,
                 "O7.6mm BARREL + ST-4A", "9.5mm BOSS (-1.9mm) + FPC LOOP", red, align="right")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["pcb_layer"]), 1256, 405,
                 "1.6mm PCB + 1.85 KAILH", "ESP32-S3, HUB, AMP, RP2040", grn, align="right")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["brass"]), 1256, 510,
                 "2.15mm BRASS: FAIL", "KAILH PUNCHES THROUGH BASE!", red, align="right")
    draw_callout(img, project_mm_to_px(scene, cam, anchors["feet"]), 1256, 602,
                 "0.85mm SILICONE FEET", "FRONT KAILH DROPS TO Z=-0.85mm", slv, align="right")

    # Bottom Summary Scorecard Strip
    draw_aa_rect(img, 18, 656, 1262, 706, (0.04, 0.05, 0.08), alpha=0.88, radius=7.0, border_color=(0.35, 0.55, 0.72), border_w=1.2)
    draw_crisp_text(img, "REQUIRED FIXES FOR VIABLE UNIFIED v05-R2:  1) FRONT HEIGHT +4mm (OR CHOC)   2) LID 5.5->6.8mm   3) BARREL O7.6->O9.5mm   4) 2.41\" RM690B0", 34, 668, (0.94, 0.97, 1.0), scale=1, gap=1)
    draw_crisp_text(img, "BENCHMARK PCBWAY SCORE:  02 CYBERDECK WEDGE = 9.2/10  |  04 SLIM PEDESTAL = 8.3/10  |  v05 UNIFIED = 3.4/10  |  v05 DETACHABLE = 1.7/10", 34, 686, (0.45, 0.92, 1.0), scale=1, gap=1)

    out_path = os.path.join(OUT_DIR, "02-exploded-stackup.png")
    write_png_rgba(out_path, np.clip(img * 255.0, 0, 255).astype(np.uint8))
    print("WROTE VIEW 2:", out_path)


def main():
    run_numerical_audit()
    amoled_png = generate_real_241_amoled_texture(os.path.join(TMP_DIR, "real_241_amoled.png"))
    render_view1_xray(amoled_png)
    render_view2_exploded(amoled_png)
    print("ALL v05 FEASIBILITY RENDERS COMPLETE!")


if __name__ == "__main__":
    main()
