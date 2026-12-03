"""
OwO Buildable Finalist R3 — Remediated Unified Cyberdeck Clamshell
Hyper-Realistic Desktop Product Photography Renderer (Blender 5.2.1 LTS, Cycles METAL GPU).

100% Buildable #15 PASS Geometry (1 mm = 0.001 m):
  - Unified Single-Unibody Base: 78.0 W x 57.0 D x 25.1 H mm (NO Y=0 split seam!)
    * 1.0 mm recessed silicone feet (Z = 0.0 -> 1.0)
    * 3.5 mm chamfered C360 satin-brass Weighted Base (Z = 1.0 -> 4.5)
    * 2.2 mm smoky polycarbonate RGB Diffuser Rim (Z = 4.5 -> 6.7)
    * 18.4 mm matte-black bead-blasted CNC 6061 Aluminum unibody shell (Z = 6.7 -> 25.1)
    * 0.2 mm front corner silicone lid bumpers (Z = 25.1 -> 25.3)
  - 3x Built-In 5-Pin Kailh Hot-Swap MX Switches + Sculpted DSA/XDA PBT Keycaps:
    * Recessed flush inside 59.6 x 20.4 mm CNC key well (floor Z = 15.8 mm)
    * Keycap top rim Z = 24.20 mm (dish Z = 23.85 mm) -> +1.10 mm safe air clearance under closed lid glass!
    * Subtle emerald / cyan / amber per-key RGB underglow
  - Verified Display Lid (78.0 x 52.0 x 7.0 mm, Total Closed Height = 32.30 mm exact):
    * Edge-to-edge glossy jet-black MacBook-style optical cover glass (70.0 x 45.0 mm)
    * Real 2.41" BOE B024JMV-N50-6DP0 (600x450 4:3 RM690B0 QSPI AMOLED, exact 48.96 x 36.72 mm active area)
    * Pure #000000 OLED pixels melt seamlessly into the glossy jet-black optical glass!
  - Signature Exposed Hinge Hardware:
    * Twin turned Ø9.8 mm satin-brass corner hinge pods housing 2x Southco ST-4A-8S-33 (0.16 N*m)
    * Matte-black Ø9.0 mm hollow center clutch shroud (Ø7.4 mm bore -> R=3.5 mm dynamic 20-pin RA-Cu FPC)
  - Rear I/O & Realistic Desk Environment:
    * 2x rear USB-C ports (Host at X=-20.0 w/ braided matte-black USB-C cable; Hub Port 1 at X=+20.0)
    * Dark charcoal woven felt desk mat on rich dark walnut wood desk edge in f/5.6 bokeh
    * Subtle emerald-cyan RGB desk halo, glare-free crisp OLED, 96 samples + OpenImageDenoise + AgX

Outputs (1280x720 PNG):
  1. docs/buildable/r03-unified-cyber-clamshell/01-hero-desk.png
  2. docs/buildable/r03-unified-cyber-clamshell/02-hand-in-use.png
  3. docs/buildable/r03-unified-cyber-clamshell/03-folded-closed.png
"""

import math
import os
import tempfile
from pathlib import Path
import struct
import zlib
import bpy
import bmesh
from mathutils import Vector
import numpy as np

# ---------------------------------------------------------------------------
# Exclusive Output & Scratch Paths
# ---------------------------------------------------------------------------
REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
_OWO_ASSET_DIR = os.environ.get("OWO_ASSET_DIR", "").strip() or os.path.join(_OWO_TMP_ROOT, "assets")
OUT_DIR = os.path.join(REPO_ROOT, "docs/buildable/r03-unified-cyber-clamshell")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "buildable-r03")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Exact #15 PASS Buildable Dimensions (mm)
# ---------------------------------------------------------------------------
W_BODY = 78.0                 # X in [-39.0, +39.0]
Y_FRONT = -26.5               # Front edge
Y_REAR = +30.5                # Rear edge -> Total depth D = 57.0 mm exact
D_BODY = Y_REAR - Y_FRONT     # 57.0 mm
CORNER_R = 2.4

# Lower unified Z-stack (zero split seam!)
Z_FEET_TOP = 1.00             # 1.0 mm recessed silicone feet
Z_BRASS_TOP = 4.50            # 3.5 mm satin-brass Weighted Base plinth
Z_DIFF_TOP = 6.70             # 2.2 mm smoky polycarbonate RGB Diffuser Rim
Z_BASE_TOP = 25.10            # +2.5 mm over stock v06 -> clears real 5-pin MX + DSA by +1.10 mm!
Z_BUMPER_TOP = 25.30          # 0.20 mm corner silicone micro-bumpers

# Recessed flush 3-key MX deck
WELL_W = 59.6
WELL_D = 20.4
WELL_Y_CENTER = -13.2
WELL_FLOOR_Z = 15.80          # Dark anodized switch plate floor inside CNC key well
KEY_PITCH = 19.05
KEY_CAP_H = 7.40              # Sculpted low-profile DSA/XDA PBT keycap height
KEY_RIM_Z = 24.20             # Exact #15 PASS MX+DSA roof -> 25.30 - 24.20 = +1.10 mm safe gap!
KEY_DISH_Z = 23.85            # Concave dish center (0.35 mm spherical dish)
KEY_BASE_Z = KEY_RIM_Z - KEY_CAP_H  # 16.80 mm

# Signature Hinge Assembly (Ø9.8 mm brass pods + Ø9.0 mm hollow center clutch)
LID_W = 78.0
LID_H = 52.0                  # Y_local in [-52.0, 0.0] -> front aligns flush at Y = -26.5 mm!
LID_THICK = 7.00              # Closed Z = 25.30 -> 32.30 mm exact!
Z_CLOSED_TOP = Z_BUMPER_TOP + LID_THICK  # 32.30 mm exact

HINGE_POD_DIA = 9.80          # Real Ø9.8 mm satin-brass twin pods (Southco ST-4A-8S-33)
HINGE_POD_R = HINGE_POD_DIA / 2.0  # 4.90 mm
HINGE_Y = 25.50               # Rear bolster center -> 25.5 - 52.0 = -26.5 mm flush front!
HINGE_Z = Z_CLOSED_TOP - HINGE_POD_R  # 27.40 mm -> brass pods sit flush with closed lid top 32.30 mm!
POD_X_OUTER = 38.40
POD_X_INNER = 26.20           # 12.2 mm axial pod width (+5.2 mm over 7.0 mm Southco ST-4A)
CLUTCH_DIA = 9.00             # Real Ø9.0 mm hollow center clutch (Ø7.4 mm bore -> R=3.5 mm FPC)
CLUTCH_R = CLUTCH_DIA / 2.0   # 4.50 mm

LID_OPEN_DEG = 110.0

# Verified Display: 2.41" BOE B024JMV-N50-6DP0 (600x450 4:3 RM690B0 QSPI AMOLED)
# Mounted behind edge-to-edge glossy jet-black MacBook-style optical cover glass (70.0 x 45.0 mm)
GLASS_W = 70.00               # X in [-35.0, +35.0]
GLASS_H = 45.00               # Y_local in [-50.5, -5.5] (1.5 mm top alu rim, clear of hinge pods!)
GLASS_Y_CENTER = -28.00
AMOLED_W = 48.96              # Exact 2.41" 4:3 active area width
AMOLED_H = 36.72              # Exact 2.41" 4:3 active area height
AMOLED_Y_CENTER = -28.00      # Centered symmetrically inside 70.0 x 45.0 mm glossy jet-black glass!

# Rear USB-C Ports (Host w/ braided cable at X=-20.0, Hub Port 1 at X=+20.0)
REAR_USBC_Z = 9.80            # Clean CNC bridge above 6.70 mm diffuser rim, PCB-mounted rear wall


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & Crisp Bitmap Font Renderer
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
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "%": ["11001", "11010", "00100", "01000", "10110", "00110", "00000"],
    "•": ["00000", "00000", "01110", "01110", "01110", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(img, text, x0, y0, scale, color, spacing=1.3):
    H, W = img.shape[:2]
    cx = float(x0)
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7.get(ch.upper(), FONT_5X7[" "]))
        for ri, row in enumerate(glyph):
            for ci, bit in enumerate(row):
                if bit == "1":
                    px0 = int(round(cx + ci * scale))
                    py0 = int(round(y0 + ri * scale))
                    px1 = int(round(cx + (ci + 1) * scale))
                    py1 = int(round(y0 + (ri + 1) * scale))
                    img[max(0, py0):min(H, py1), max(0, px0):min(W, px1)] = color
        cx += (5 + spacing) * scale


def generate_r3_amoled_texture(path: str) -> str:
    """
    Generate razor-sharp laminated 70.0 x 45.0 mm optical cover-glass texture containing
    the exact 2.41" BOE B024JMV-N50-6DP0 (48.96 x 36.72 mm, 600x450 4:3) active OLED
    pixel matrix centered inside pure #000000 glossy jet-black MacBook-style bezel glass!
    Zero geometric seam between active OLED and surrounding cover glass!
    """
    # Active OLED 2x supersampled pixel buffer: 1200 x 900 px (= 48.96 x 36.72 mm -> 24.5098 px/mm)
    W, H = 1200, 900
    img = np.zeros((H, W, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def blend_mask(m, col):
        for c in range(3):
            img[:, :, c] = np.clip(img[:, :, c] * (1.0 - m) + col[c] * m, 0.0, 1.0)

    def add_glow(m, col, strength=1.0):
        for c in range(3):
            img[:, :, c] = np.clip(img[:, :, c] + m * col[c] * strength, 0.0, 1.0)

    def circle(cx, cy, r, col, f=2.2):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        m = np.clip((r + f - d) / (2.0 * f), 0.0, 1.0)
        blend_mask(m, col)

    def ring(cx, cy, ro, ri, col, f=2.2):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        m = np.clip((ro + f - d) / (2.0 * f), 0.0, 1.0) * np.clip((d - (ri - f)) / (2.0 * f), 0.0, 1.0)
        blend_mask(m, col)

    def draw_capsule(x0, y0, x1, y1, r, t, col):
        dx = np.maximum(np.maximum(x0 + r - xx, xx - (x1 - r)), 0.0)
        dy = np.maximum(np.maximum(y0 + r - yy, yy - (y1 - r)), 0.0)
        sd = np.sqrt(dx * dx + dy * dy) - r
        m = np.clip((t * 0.5 + 1.5 - np.abs(sd)) / 2.5, 0.0, 1.0)
        blend_mask(m, col)

    # Palette (crisp emerald-cyan cyberdeck + warm amber accent on pure #000000)
    emerald = (0.14, 0.96, 0.58)
    emerald_dim = (0.04, 0.36, 0.24)
    cyan = (0.28, 0.93, 1.00)
    cyan_dim = (0.06, 0.34, 0.42)
    amber = (1.00, 0.72, 0.18)
    ice = (0.94, 0.99, 1.00)
    mint = (0.68, 0.98, 0.86)

    # 1. Top Status Bar (y = 26..104)
    circle(56, 62, 11.0, emerald, f=2.5)
    add_glow(np.exp(-((xx - 56) ** 2 + (yy - 62) ** 2) / (2 * 24.0 ** 2)), emerald, 0.45)
    draw_text(img, 'OwO R3 • CYBER 2.41"', 86, 44, 5.4, ice, spacing=1.25)

    # Amber status pill at top-right
    draw_capsule(948, 30, 1164, 92, 12.0, 4.0, amber)
    draw_text(img, "SYS:OK", 974, 45, 4.6, amber, spacing=1.2)

    # Thin hair-line divider beneath header
    img[118:121, 36:1164] = emerald_dim

    # 2. Corner Cyberdeck Reticle Brackets around OwO Avatar
    b_len, b_t = 44, 4
    img[154:154 + b_t, 70:70 + b_len] = emerald_dim
    img[154:154 + b_len, 70:70 + b_t] = emerald_dim
    img[154:154 + b_t, 1130 - b_len:1130] = emerald_dim
    img[154:154 + b_len, 1130 - b_t:1130] = emerald_dim
    img[540 - b_t:540, 70:70 + b_len] = emerald_dim
    img[540 - b_len:540, 70:70 + b_t] = emerald_dim
    img[540 - b_t:540, 1130 - b_len:1130] = emerald_dim
    img[540 - b_len:540, 1130 - b_t:1130] = emerald_dim

    # Flanking vertical equalizer/activity pips
    for side_x, levels in ((128, [1, 1, 1, 1, 1, 0, 0]), (1054, [1, 1, 1, 1, 0, 0, 0])):
        for idx in range(7):
            py = 442 - idx * 34
            col = amber if idx >= 5 else (emerald if idx >= 3 else cyan)
            if levels[idx]:
                img[py:py + 16, side_x:side_x + 18] = col
            else:
                img[py:py + 16, side_x:side_x + 18] = (0.03, 0.10, 0.12)

    # 3. Expressive Glowing OwO Avatar (◉ ◡ ◉)
    for ex in (418, 782):
        add_glow(np.exp(-((xx - ex) ** 2 + (yy - 344) ** 2) / (2 * 96.0 ** 2)), cyan, 0.14)
        ring(ex, 344, 76.0, 52.0, cyan, f=2.6)
        circle(ex, 344, 30.0, ice, f=2.2)
        circle(ex - 11.0, 333.0, 7.5, (1.0, 1.0, 1.0), f=1.6)

    # Cheek accent dashes (warm amber)
    img[438:450, 316:362] = amber
    img[438:450, 838:884] = amber

    # Curved happy emerald smile
    add_glow(np.exp(-((xx - 600) ** 2 + (yy - 406) ** 2) / (2 * 82.0 ** 2)), emerald, 0.14)
    for i in range(140):
        t = math.radians(18.0 + 144.0 * i / 139.0)
        sx = 600.0 + 70.0 * math.cos(t)
        sy = 374.0 + 56.0 * math.sin(t)
        circle(sx, sy, 13.5, emerald, f=2.2)

    # 4. Lower Telemetry Console Box (y = 576..866)
    draw_capsule(44, 574, 1156, 868, 16.0, 4.0, cyan_dim)
    draw_text(img, "> ESP32-S3   MEM:8M   I2S:48K", 82, 608, 4.6, ice, spacing=1.2)
    draw_text(img, "> UNIFIED    HUB:P1   MCP:OK", 82, 678, 4.6, mint, spacing=1.2)
    img[678:710, 1082:1106] = emerald

    pills = [
        (76, 408, "K1:BUILD", emerald),
        (434, 766, "K2:CLAUDE", cyan),
        (792, 1124, "K3:SHIP", amber),
    ]
    for x0, x1, label, col in pills:
        draw_capsule(x0, 756, x1, 836, 14.0, 4.0, col)
        circle(x0 + 28, 796, 7.5, col, f=1.8)
        draw_text(img, label, x0 + 50, 779, 4.4, ice, spacing=1.1)

    # Embed exact 48.96 x 36.72 mm active OLED inside exact 70.00 x 45.00 mm optical glass canvas!
    px_per_mm = W / AMOLED_W  # 24.5098039 px/mm
    GW = int(round(GLASS_W * px_per_mm))  # 1716 px
    GH = int(round(GLASS_H * px_per_mm))  # 1103 px
    canvas = np.zeros((GH, GW, 3), dtype=np.float32)
    ox = (GW - W) // 2
    oy = (GH - H) // 2
    canvas[oy:oy + H, ox:ox + W, :] = img

    rgba = np.zeros((GH, GW, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(canvas * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def generate_lid_emblem_texture(path: str) -> str:
    """Clean alpha mask for subtle dark-gloss debossed 'OwO' emblem on outer lid roof."""
    W, H = 640, 320
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    mask = np.zeros((H, W), dtype=np.float32)

    def add_ring(cx, cy, ro, ri):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        m = np.clip((ro + 1.5 - d) / 3.0, 0.0, 1.0) * np.clip((d - (ri - 1.5)) / 3.0, 0.0, 1.0)
        np.maximum(mask, m, out=mask)

    def add_seg(p0, p1, r):
        ax, ay = p0
        bx, by = p1
        vx, vy = bx - ax, by - ay
        l2 = vx * vx + vy * vy + 1e-6
        t = np.clip(((xx - ax) * vx + (yy - ay) * vy) / l2, 0.0, 1.0)
        px, py = ax + t * vx, ay + t * vy
        d = np.sqrt((xx - px) ** 2 + (yy - py) ** 2)
        m = np.clip((r + 1.5 - d) / 3.0, 0.0, 1.0)
        np.maximum(mask, m, out=mask)

    # Geometric minimalist 'OwO'
    add_ring(168, 160, 62, 42)
    add_ring(472, 160, 62, 42)
    pts = [(256, 134), (284, 214), (320, 152), (356, 214), (384, 134)]
    for i in range(len(pts) - 1):
        add_seg(pts[i], pts[i + 1], 10.5)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    val = np.clip(mask * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 0] = val
    rgba[:, :, 1] = val
    rgba[:, :, 2] = val
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


# ---------------------------------------------------------------------------
# Scene & Cycles Metal GPU Setup (96 samples + OpenImageDenoise + AgX)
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
    scene.cycles.samples = 96
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.012
    scene.cycles.use_denoising = True
    if hasattr(scene.cycles, "denoiser"):
        try:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        except TypeError:
            pass
    if hasattr(scene.cycles, "denoising_input_passes"):
        try:
            scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        except TypeError:
            pass
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.sample_clamp_indirect = 8.0

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    for look_name in ("AgX - Punchy", "AgX - Medium High Contrast", "Punchy", "None"):
        try:
            scene.view_settings.look = look_name
            print(f"Color management: AgX / look='{look_name}'")
            break
        except TypeError:
            continue
    scene.view_settings.exposure = -0.15

    # Moody dark-architectural studio world (rich deep contrast, zero screen washout)
    world = bpy.data.worlds.new("EditorialDeskWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_c = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.014, 0.016, 0.020, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.003, 0.004, 0.006, 1.0)
    nt.links.new(tex_c.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.24
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Photorealistic Procedural & Image Materials (Blender 5.2 Principled BSDF)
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

    # 1. Matte-Black CNC Bead-Blasted Anodized 6061 Aluminum (deep stealth satin finish)
    m, nt, bsdf, _ = new_mat("R3_MatteBlack_Alu")
    bsdf.inputs["Base Color"].default_value = (0.017, 0.019, 0.022, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Specular IOR Level"].default_value = 0.46
    bsdf.inputs["Coat Weight"].default_value = 0.03
    bsdf.inputs["Coat Roughness"].default_value = 0.30
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2400.0
    ns.inputs["Detail"].default_value = 8.0
    ns.inputs["Roughness"].default_value = 0.65
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.048
    bm.inputs["Distance"].default_value = 0.00004
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu"] = m

    # 2. Lid Top Emblem Overlay (alpha-masked dark-gloss debossed OwO)
    m, nt, bsdf, _ = new_mat("R3_LidEmblem")
    bsdf.inputs["Base Color"].default_value = (0.055, 0.058, 0.065, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Roughness"].default_value = 0.10
    bsdf.inputs["Specular IOR Level"].default_value = 0.58
    bsdf.inputs["Coat Weight"].default_value = 0.60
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
    bump_e.inputs["Strength"].default_value = 0.34
    bump_e.inputs["Distance"].default_value = 0.00022
    nt.links.new(tex_img.outputs["Color"], bump_e.inputs["Height"])
    nt.links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])
    mats["lid_emblem"] = m

    # 3. Ultra-Dark Anodized Titanium-Black (center clutch barrel, key well plate, grooves)
    m, nt, bsdf, _ = new_mat("R3_DarkClutch")
    bsdf.inputs["Base Color"].default_value = (0.011, 0.012, 0.015, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.65
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Specular IOR Level"].default_value = 0.44
    mats["clutch"] = m

    # 4. Turned Satin C360 Brass (Weighted Base Plinth & Exposed Ø9.8 mm Twin Hinge Pods!)
    m, nt, bsdf, _ = new_mat("R3_SatinBrass")
    bsdf.inputs["Base Color"].default_value = (0.64, 0.46, 0.20, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.97
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Specular IOR Level"].default_value = 0.60
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (30.0, 620.0, 620.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 7.5
    ns.inputs["Detail"].default_value = 6.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.030
    bm.inputs["Distance"].default_value = 0.00004
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["brass"] = m

    # 5. Smoky Polycarbonate RGB Diffuser Rim (subtle emerald-cyan gradient -> soft desk halo!)
    m, nt, bsdf, _ = new_mat("R3_SmokyPC_Diffuser")
    bsdf.inputs["Base Color"].default_value = (0.02, 0.04, 0.05, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["IOR"].default_value = 1.58
    bsdf.inputs["Transmission Weight"].default_value = 0.38

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.040
    mr.inputs["From Max"].default_value = +0.040
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.08, 0.92, 0.56, 1.0)  # Emerald left
    e_mid = ramp.color_ramp.elements.new(0.55)
    e_mid.color = (0.14, 0.88, 0.92, 1.0)                         # Cyan center
    ramp.color_ramp.elements[2].position = 1.0
    ramp.color_ramp.elements[2].color = (0.18, 0.85, 0.72, 1.0)  # Mint-teal right

    standby_mix = nt.nodes.new("ShaderNodeMix")
    standby_mix.name = "StandbyMix"
    standby_mix.data_type = "RGBA"
    standby_mix.inputs["Factor"].default_value = 0.0
    standby_mix.inputs["B"].default_value = (0.08, 0.82, 0.62, 1.0)  # Calm standby emerald-cyan

    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], standby_mix.inputs["A"])
    nt.links.new(standby_mix.outputs["Result"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2.6
    mats["diffuser"] = m

    # 6. Edge-to-Edge Glossy Jet-Black MacBook-Style Optical Cover Glass (70.0 x 45.0 mm)
    #    Ultra-low-reflectance AR-coated optical glass: deep glossy black without washing out OLED!
    m, nt, bsdf, _ = new_mat("R3_BlackCoverGlass")
    bsdf.inputs["Base Color"].default_value = (0.001, 0.001, 0.0014, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.46
    bsdf.inputs["Specular IOR Level"].default_value = 0.14  # Multi-layer AR optical coating!
    bsdf.inputs["Coat Weight"].default_value = 0.18
    bsdf.inputs["Coat Roughness"].default_value = 0.025
    mats["black_glass"] = m

    # 7. Real 2.41" RM690B0 QSPI AMOLED Active Surface (48.96 x 36.72 mm)
    #    IDENTICAL AR-coated jet-black base BSDF as R3_BlackCoverGlass so #000000 pixels
    #    disappear 100% seamlessly into the edge-to-edge glossy black glass bezel!
    m, nt, bsdf, _ = new_mat("R3_AMOLED_241")
    bsdf.inputs["Base Color"].default_value = (0.001, 0.001, 0.0014, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.46
    bsdf.inputs["Specular IOR Level"].default_value = 0.14
    bsdf.inputs["Coat Weight"].default_value = 0.18
    bsdf.inputs["Coat Roughness"].default_value = 0.025
    tex_sc = nt.nodes.new("ShaderNodeTexImage")
    img_sc = bpy.data.images.load(amoled_png)
    tex_sc.image = img_sc
    tex_sc.extension = "CLIP"
    uv_sc = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv_sc.outputs["UV"], tex_sc.inputs["Vector"])
    nt.links.new(tex_sc.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.2
    mats["amoled"] = m

    # 8. Matte-Black Sculpted PBT Keycaps (deep charcoal-black PBT with tactile micro-grain)
    m, nt, bsdf, _ = new_mat("R3_PBT_Keycap")
    bsdf.inputs["Base Color"].default_value = (0.015, 0.016, 0.019, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.50
    bsdf.inputs["Specular IOR Level"].default_value = 0.34
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 3400.0
    ns.inputs["Detail"].default_value = 7.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.06
    bm.inputs["Distance"].default_value = 0.00004
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["pbt"] = m

    # 9. Per-Key Subtle RGB Backlight Light-Pipes (Emerald / Cyan / Amber)
    for kname, col in (
        ("key_emerald", (0.10, 0.96, 0.56, 1.0)),
        ("key_cyan", (0.20, 0.90, 1.00, 1.0)),
        ("key_amber", (1.00, 0.68, 0.14, 1.0)),
    ):
        m, nt, bsdf, _ = new_mat(f"R3_{kname}")
        bsdf.inputs["Base Color"].default_value = (0.04, 0.04, 0.04, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.25
        bsdf.inputs["Emission Color"].default_value = col
        bsdf.inputs["Emission Strength"].default_value = 4.5
        mats[kname] = m

    # 10. Lid Micro Status LED (crisp emerald-cyan standby pinhole dot)
    m, nt, bsdf, _ = new_mat("R3_StatusLED")
    bsdf.inputs["Base Color"].default_value = (0.06, 0.06, 0.06, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.14, 0.98, 0.66, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 9.0
    mats["status_led"] = m

    # 11. Brushed Stainless Steel (USB-C shrouds, hinge hex axle pins)
    m, nt, bsdf, _ = new_mat("R3_Stainless")
    bsdf.inputs["Base Color"].default_value = (0.64, 0.66, 0.70, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.24
    mats["steel"] = m

    # 12. Matte Silicone (feet, display gasket, lid bumpers, USB-C strain relief boot)
    m, nt, bsdf, _ = new_mat("R3_Silicone")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.019, 0.022, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.72
    bsdf.inputs["Specular IOR Level"].default_value = 0.30
    mats["silicone"] = m

    # 13. Dark Acoustic Mesh Backing (inside flank & rear vents)
    m, nt, bsdf, _ = new_mat("R3_AcousticMesh")
    bsdf.inputs["Base Color"].default_value = (0.004, 0.005, 0.006, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    mats["acoustic_dark"] = m

    # 14. Realistic Braided Matte-Black Nylon USB-C Cable (deep charcoal-black herringbone weave!)
    m, nt, bsdf, _ = new_mat("R3_BraidedCable")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.009, 0.011, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.64
    bsdf.inputs["Specular IOR Level"].default_value = 0.28
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.10
        bsdf.inputs["Sheen Roughness"].default_value = 0.55
        bsdf.inputs["Sheen Tint"].default_value = (0.14, 0.15, 0.18, 1.0)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp1 = nt.nodes.new("ShaderNodeMapping")
    mp1.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    mp1.inputs["Scale"].default_value = (440.0, 440.0, 440.0)
    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type = "BANDS"
    w1.bands_direction = "X"
    w1.inputs["Scale"].default_value = 1.8
    w1.inputs["Distortion"].default_value = 0.35
    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.wave_type = "BANDS"
    w2.bands_direction = "Y"
    w2.inputs["Scale"].default_value = 1.8
    w2.inputs["Distortion"].default_value = 0.35
    math_add = nt.nodes.new("ShaderNodeMath")
    math_add.operation = "MULTIPLY_ADD"
    math_add.inputs[1].default_value = 0.5
    bm_c = nt.nodes.new("ShaderNodeBump")
    bm_c.inputs["Strength"].default_value = 0.38
    bm_c.inputs["Distance"].default_value = 0.00026
    nt.links.new(tc.outputs["Object"], mp1.inputs["Vector"])
    nt.links.new(mp1.outputs["Vector"], w1.inputs["Vector"])
    nt.links.new(mp1.outputs["Vector"], w2.inputs["Vector"])
    nt.links.new(w1.outputs["Fac"], math_add.inputs[0])
    nt.links.new(w2.outputs["Fac"], math_add.inputs[2])
    nt.links.new(math_add.outputs["Value"], bm_c.inputs["Height"])
    nt.links.new(bm_c.outputs["Normal"], bsdf.inputs["Normal"])
    mats["braided_cable"] = m

    # 15. Dark Charcoal Woven Felt Desk Mat (rich deep charcoal merino-felt fibers!)
    m, nt, bsdf, _ = new_mat("R3_CharcoalFeltMat")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Specular IOR Level"].default_value = 0.14
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.12
        bsdf.inputs["Sheen Roughness"].default_value = 0.72
        bsdf.inputs["Sheen Tint"].default_value = (0.10, 0.11, 0.13, 1.0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Macro wool mottling
    ns_macro = nt.nodes.new("ShaderNodeTexNoise")
    ns_macro.inputs["Scale"].default_value = 22.0
    ns_macro.inputs["Detail"].default_value = 10.0
    ns_macro.inputs["Roughness"].default_value = 0.72
    # Fine woven wool fibers
    ns_fiber = nt.nodes.new("ShaderNodeTexNoise")
    ns_fiber.inputs["Scale"].default_value = 320.0
    ns_fiber.inputs["Detail"].default_value = 12.0
    ns_fiber.inputs["Roughness"].default_value = 0.85
    # Directional weave micro-grid
    mp_f = nt.nodes.new("ShaderNodeMapping")
    mp_f.inputs["Scale"].default_value = (180.0, 180.0, 180.0)
    wv_x = nt.nodes.new("ShaderNodeTexWave")
    wv_x.wave_type = "BANDS"
    wv_x.bands_direction = "X"
    wv_x.inputs["Scale"].default_value = 2.4
    wv_x.inputs["Distortion"].default_value = 3.2
    wv_x.inputs["Detail"].default_value = 5.0

    ramp_felt = nt.nodes.new("ShaderNodeValToRGB")
    ramp_felt.color_ramp.elements[0].position = 0.22
    ramp_felt.color_ramp.elements[0].color = (0.008, 0.009, 0.011, 1.0)
    ramp_felt.color_ramp.elements[1].position = 0.80
    ramp_felt.color_ramp.elements[1].color = (0.022, 0.024, 0.028, 1.0)

    mix_tex = nt.nodes.new("ShaderNodeMix")
    mix_tex.data_type = "FLOAT"
    mix_tex.inputs["Factor"].default_value = 0.50

    mix_bump = nt.nodes.new("ShaderNodeMix")
    mix_bump.data_type = "FLOAT"
    mix_bump.inputs["Factor"].default_value = 0.40

    bm_felt = nt.nodes.new("ShaderNodeBump")
    bm_felt.inputs["Strength"].default_value = 0.36
    bm_felt.inputs["Distance"].default_value = 0.00045

    nt.links.new(tc.outputs["Object"], ns_macro.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], ns_fiber.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], mp_f.inputs["Vector"])
    nt.links.new(mp_f.outputs["Vector"], wv_x.inputs["Vector"])
    nt.links.new(ns_macro.outputs["Fac"], mix_tex.inputs["A"])
    nt.links.new(ns_fiber.outputs["Fac"], mix_tex.inputs["B"])
    nt.links.new(mix_tex.outputs["Result"], ramp_felt.inputs["Fac"])
    nt.links.new(ramp_felt.outputs["Color"], bsdf.inputs["Base Color"])

    nt.links.new(ns_fiber.outputs["Fac"], mix_bump.inputs["A"])
    nt.links.new(wv_x.outputs["Fac"], mix_bump.inputs["B"])
    nt.links.new(mix_bump.outputs["Result"], bm_felt.inputs["Height"])
    nt.links.new(bm_felt.outputs["Normal"], bsdf.inputs["Normal"])
    mats["felt_mat"] = m

    # 16. Rich Oiled American Dark Walnut Wood Desk (smooth natural dark espresso-walnut grain!)
    m, nt, bsdf, _ = new_mat("R3_DarkWalnutDesk")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.38
    bsdf.inputs["Coat Weight"].default_value = 0.10
    bsdf.inputs["Coat Roughness"].default_value = 0.34

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp_w = nt.nodes.new("ShaderNodeMapping")
    mp_w.inputs["Scale"].default_value = (1.6, 26.0, 2.0)  # Fine longitudinal walnut wood grain along X
    ns_w = nt.nodes.new("ShaderNodeTexNoise")
    ns_w.inputs["Scale"].default_value = 3.8
    ns_w.inputs["Detail"].default_value = 10.0
    ns_w.inputs["Roughness"].default_value = 0.62
    ns_w.inputs["Distortion"].default_value = 1.25

    ramp_w = nt.nodes.new("ShaderNodeValToRGB")
    ramp_w.color_ramp.elements[0].position = 0.22
    ramp_w.color_ramp.elements[0].color = (0.014, 0.007, 0.004, 1.0)  # Deep espresso walnut
    e_w = ramp_w.color_ramp.elements.new(0.55)
    e_w.color = (0.032, 0.016, 0.008, 1.0)                             # Rich American walnut
    ramp_w.color_ramp.elements[2].position = 0.88
    ramp_w.color_ramp.elements[2].color = (0.052, 0.026, 0.013, 1.0)  # Warm satin walnut highlight

    ramp_r = nt.nodes.new("ShaderNodeMapRange")
    ramp_r.inputs["To Min"].default_value = 0.34
    ramp_r.inputs["To Max"].default_value = 0.50

    bm_w = nt.nodes.new("ShaderNodeBump")
    bm_w.inputs["Strength"].default_value = 0.06
    bm_w.inputs["Distance"].default_value = 0.0002

    nt.links.new(tc.outputs["Object"], mp_w.inputs["Vector"])
    nt.links.new(mp_w.outputs["Vector"], ns_w.inputs["Vector"])
    nt.links.new(ns_w.outputs["Fac"], ramp_w.inputs["Fac"])
    nt.links.new(ramp_w.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ns_w.outputs["Fac"], ramp_r.inputs["Value"])
    nt.links.new(ramp_r.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(ns_w.outputs["Fac"], bm_w.inputs["Height"])
    nt.links.new(bm_w.outputs["Normal"], bsdf.inputs["Normal"])
    mats["walnut_desk"] = m

    return mats


# ---------------------------------------------------------------------------
# Geometry Helpers (1 mm = 0.001 m, Blender 5.2 Compliant — No use_auto_smooth)
# ---------------------------------------------------------------------------
def rounded_rect_2d(x0, x1, y0, y1, r_fl, r_fr, r_rr, r_rl, seg=6):
    corners = [
        (x0 + r_fl, y0 + r_fl, r_fl, math.pi, 1.5 * math.pi),
        (x1 - r_fr, y0 + r_fr, r_fr, 1.5 * math.pi, 2.0 * math.pi),
        (x1 - r_rr, y1 - r_rr, r_rr, 0.0, 0.5 * math.pi),
        (x0 + r_rl, y1 - r_rl, r_rl, 0.5 * math.pi, math.pi),
    ]
    pts = []
    for cx, cy, r, a0, a1 in corners:
        for i in range(seg + 1):
            ang = a0 + (a1 - a0) * (i / seg)
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def create_mesh_obj(name, bm, mat, parent=None, smooth_angle_deg=35.0):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    if smooth_angle_deg is not None:
        for p in mesh.polygons:
            p.use_smooth = True
        es = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
        es.split_angle = math.radians(smooth_angle_deg)
        es.use_edge_angle = True
    return obj


def build_lofted_rounded_slab(name, rings_spec, mat, parent=None, seg=8, smooth_angle_deg=36.0):
    bm = bmesh.new()
    rings = []
    for x0, x1, y0, y1, rfl, rfr, rrr, rrl, z in rings_spec:
        pts = rounded_rect_2d(x0, x1, y0, y1, rfl, rfr, rrr, rrl, seg=seg)
        rings.append([bm.verts.new((mm(px), mm(py), mm(z))) for px, py in pts])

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
    mod.object = cutter_obj
    mod.solver = "EXACT"
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)


def make_stadium_prism(name, w_mm, h_mm, depth_mm, axis="Y"):
    bm = bmesh.new()
    r = h_mm / 2.0
    pts = rounded_rect_2d(-w_mm / 2, w_mm / 2, -h_mm / 2, h_mm / 2, r, r, r, r, seg=6)
    hd = depth_mm / 2.0
    if axis == "Y":
        v0 = [bm.verts.new((mm(u), mm(-hd), mm(v))) for u, v in pts]
        v1 = [bm.verts.new((mm(u), mm(+hd), mm(v))) for u, v in pts]
    elif axis == "X":
        v0 = [bm.verts.new((mm(-hd), mm(u), mm(v))) for u, v in pts]
        v1 = [bm.verts.new((mm(+hd), mm(u), mm(v))) for u, v in pts]
    else:
        v0 = [bm.verts.new((mm(u), mm(v), mm(-hd))) for u, v in pts]
        v1 = [bm.verts.new((mm(u), mm(v), mm(+hd))) for u, v in pts]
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
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Vector((0, 1, 0)).to_track_quat("Z", "Y").to_matrix(), verts=bm.verts)
        # Simpler exact rotation around Y by 90 deg:
        bm.free()
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=mm(radius_mm), radius2=mm(radius_mm), depth=mm(length_mm))
        from mathutils import Matrix
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        from mathutils import Matrix
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(mm(center_mm[0]), mm(center_mm[1]), mm(center_mm[2])), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=35.0)


def build_lathed_brass_pod(name, x0_mm, x1_mm, cy_mm, cz_mm, r_mm, mat, parent, segs=56):
    """
    Precision CNC-turned Ø9.8 mm C360 satin-brass hinge pod housing Southco ST-4A-8S-33.
    Crisp 45-deg end chamfers + twin machined lathe grip grooves!
    """
    bm = bmesh.new()
    g1 = x0_mm + 2.4
    g2 = x1_mm - 2.4
    stations = [
        (x0_mm, r_mm - 0.65),
        (x0_mm + 0.55, r_mm),
        (g1 - 0.36, r_mm),
        (g1 - 0.20, r_mm - 0.40),
        (g1 + 0.20, r_mm - 0.40),
        (g1 + 0.36, r_mm),
        (g2 - 0.36, r_mm),
        (g2 - 0.20, r_mm - 0.40),
        (g2 + 0.20, r_mm - 0.40),
        (g2 + 0.36, r_mm),
        (x1_mm - 0.55, r_mm),
        (x1_mm, r_mm - 0.65),
    ]
    rings = []
    for sx, sr in stations:
        rv = []
        for i in range(segs):
            ang = 2.0 * math.pi * (i / segs)
            rv.append(bm.verts.new((mm(sx), mm(cy_mm + sr * math.cos(ang)), mm(cz_mm + sr * math.sin(ang)))))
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


def build_cyber_keycap(name, cx_mm, cy_mm, z_base_mm, mats, parent, homing=False):
    """
    Sculpted low-profile DSA/XDA blank stealth matte-black PBT keycap (18.1 x 18.1 mm base,
    7.40 mm tall -> top rim Z = 24.20 mm, concave spherical dish Z = 23.85 mm).
    Recessed 0.90 mm below the 25.10 mm deck rim (+1.10 mm safe gap under closed cover glass!).
    """
    bm = bmesh.new()
    stations = [
        (9.05, 1.35, 0.00),
        (9.00, 1.40, 0.45),
        (8.46, 1.55, 2.75),
        (7.70, 1.80, 5.40),
        (7.12, 2.00, 6.92),
        (6.72, 2.05, 7.32),
        (6.28, 1.95, 7.40),  # Top rim = z_base + 7.40 = 24.20 mm exact!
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

    # Smooth spherical concave dish down to z_base + 7.05 = 23.85 mm
    dish_rings = [
        (4.3, 1.4, 7.22),
        (2.0, 0.7, 7.10),
    ]
    prev_ring = rings[-1]
    for hs, cr, dz in dish_rings:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rv = [bm.verts.new((mm(cx_mm + x), mm(cy_mm + y), mm(z_base_mm + dz))) for x, y in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], rv[ni], rv[i]))
        prev_ring = rv

    v_center = bm.verts.new((mm(cx_mm), mm(cy_mm), mm(z_base_mm + 7.05)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], v_center))

    create_mesh_obj(name, bm, mats["pbt"], parent=parent, smooth_angle_deg=48.0)

    if homing:
        bm_h = bmesh.new()
        bmesh.ops.create_cube(bm_h, size=1.0)
        bmesh.ops.scale(bm_h, vec=(mm(4.2), mm(0.55), mm(0.28)), verts=bm_h.verts)
        bmesh.ops.translate(bm_h, vec=(mm(cx_mm), mm(cy_mm - 3.5), mm(z_base_mm + 7.24)), verts=bm_h.verts)
        create_mesh_obj(f"{name}_Homing", bm_h, mats["pbt"], parent=parent, smooth_angle_deg=30.0)


# ---------------------------------------------------------------------------
# Realistic Braided Matte-Black USB-C Cable (Plugged into Rear Host Port!)
# ---------------------------------------------------------------------------
def build_braided_usbc_cable(mats: dict, parent):
    """
    Build a realistic matte-black CNC aluminum USB-C connector shell + ribbed TPE
    strain relief boot + smoothly curving woven braided nylon cable (Ø4.2 mm)
    exiting rear Host USB-C (X=-20.0, Y=+30.5, Z=9.8 mm) and sweeping gracefully
    onto the charcoal woven felt desk mat toward the rear-left bokeh!
    """
    cx = -20.0
    y0 = Y_REAR
    cz = REAR_USBC_Z

    # 1. Brushed stainless USB-C metallic neck collar seated into rear port
    collar = make_stadium_prism("Cable_USBC_Neck", 8.0, 2.5, 1.8, axis="Y")
    collar.location = (mm(cx), mm(y0 + 0.5), mm(cz))
    collar.data.materials.append(mats["steel"])
    collar.parent = parent

    # 2. Anodized matte-black aluminum USB-C plug housing (11.2 x 6.2 x 16.5 mm)
    bm_plug = bmesh.new()
    plug_stations = [
        (y0 + 0.8, 5.2, 2.8, 2.2),
        (y0 + 1.6, 5.6, 3.1, 2.4),
        (y0 + 15.8, 5.6, 3.1, 2.4),
        (y0 + 17.2, 4.9, 2.6, 2.0),
    ]
    rings = []
    for py, hx, hz, cr in plug_stations:
        pts = rounded_rect_2d(-hx, hx, -hz, hz, cr, cr, cr, cr, seg=6)
        rings.append([bm_plug.verts.new((mm(cx + u), mm(py), mm(cz + v))) for u, v in pts])
    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm_plug.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm_plug.faces.new(list(reversed(rings[0])))
    bm_plug.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_plug, faces=bm_plug.faces)
    create_mesh_obj("Cable_USBC_PlugHousing", bm_plug, mats["alu"], parent=parent, smooth_angle_deg=35.0)

    # Subtle satin-brass trim ring near cable boot (bespoke OwO cable detail!)
    bm_tr = bmesh.new()
    tr_pts = rounded_rect_2d(-5.65, 5.65, -3.15, 3.15, 2.45, 2.45, 2.45, 2.45, seg=6)
    r_a = [bm_tr.verts.new((mm(cx + u), mm(y0 + 14.0), mm(cz + v))) for u, v in tr_pts]
    r_b = [bm_tr.verts.new((mm(cx + u), mm(y0 + 14.9), mm(cz + v))) for u, v in tr_pts]
    for i in range(len(tr_pts)):
        ni = (i + 1) % len(tr_pts)
        bm_tr.faces.new((r_a[i], r_a[ni], r_b[ni], r_b[i]))
    bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces)
    create_mesh_obj("Cable_USBC_BrassRing", bm_tr, mats["brass"], parent=parent, smooth_angle_deg=40.0)

    # 3. Molded ribbed matte-black TPE strain-relief boot (Y = 47.7 -> 59.5 mm)
    bm_sr = bmesh.new()
    sr_stations = [
        (y0 + 17.0, 2.85),
        (y0 + 19.2, 2.75),
        (y0 + 20.0, 2.42),
        (y0 + 21.2, 2.68),
        (y0 + 22.0, 2.36),
        (y0 + 23.2, 2.58),
        (y0 + 24.0, 2.30),
        (y0 + 25.4, 2.48),
        (y0 + 27.6, 2.24),
        (y0 + 29.0, 2.12),
    ]
    segs = 28
    sr_rings = []
    for py, sr in sr_stations:
        rv = []
        for i in range(segs):
            ang = 2.0 * math.pi * (i / segs)
            rv.append(bm_sr.verts.new((mm(cx + sr * math.cos(ang)), mm(py), mm(cz + sr * math.sin(ang)))))
        sr_rings.append(rv)
    for ri in range(len(sr_rings) - 1):
        r0, r1 = sr_rings[ri], sr_rings[ri + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm_sr.faces.new((r0[i], r1[i], r1[ni], r0[ni]))
    bm_sr.faces.new(list(reversed(sr_rings[0])))
    bm_sr.faces.new(sr_rings[-1])
    bmesh.ops.recalc_face_normals(bm_sr, faces=bm_sr.faces)
    create_mesh_obj("Cable_StrainRelief", bm_sr, mats["silicone"], parent=parent, smooth_angle_deg=45.0)

    # 4. Smoothly curving Ø4.2 mm braided nylon cable resting naturally on the Z=0 felt desk mat!
    #    Uses a NURBS/Bezier curve with bevel_depth = 2.1 mm.
    curve_data = bpy.data.curves.new("Cable_BraidedSpline", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 32
    curve_data.bevel_depth = mm(2.10)
    curve_data.bevel_resolution = 10
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new("BEZIER")
    # Control points in mm: starts straight out of strain relief, gently arcs down to desk mat (Z=2.15),
    # then sweeps rearward & slightly right-then-left so it reads beautifully in both hero and closed shots!
    ctrl_pts = [
        (cx,        y0 + 28.5, cz),
        (cx - 4.0,  y0 + 46.0, 5.5),
        (cx - 22.0, y0 + 68.0, 2.20),
        (cx - 60.0, y0 + 88.0, 2.15),
        (cx - 118.0, y0 + 112.0, 2.15),
        (cx - 210.0, y0 + 150.0, 2.15),
    ]
    spline.bezier_points.add(len(ctrl_pts) - 1)
    for idx, (px, py, pz) in enumerate(ctrl_pts):
        bp = spline.bezier_points[idx]
        bp.co = Vector((mm(px), mm(py), mm(pz)))
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"

    # Keep first handle aligned straight along +Y so cable leaves strain relief cleanly
    bp0 = spline.bezier_points[0]
    bp0.handle_left_type = "FREE"
    bp0.handle_right_type = "FREE"
    bp0.handle_left = bp0.co + Vector((0.0, mm(-8.0), 0.0))
    bp0.handle_right = bp0.co + Vector((0.0, mm(+9.0), mm(-0.5)))

    cable_obj = bpy.data.objects.new("Cable_BraidedNylon", curve_data)
    bpy.context.collection.objects.link(cable_obj)
    cable_obj.data.materials.append(mats["braided_cable"])
    cable_obj.parent = parent


# ---------------------------------------------------------------------------
# Unified Single-Unibody OwO R3 Assembly (Base + Brass Hinge Pods + 2.41" Lid)
# ---------------------------------------------------------------------------
def build_owo_r3(mats: dict):
    root = bpy.data.objects.new("OwO_R3_Root", None)
    bpy.context.collection.objects.link(root)

    x0, x1 = -W_BODY / 2.0, +W_BODY / 2.0
    y0, y1 = Y_FRONT, Y_REAR  # -26.5 -> +30.5 (continuous 57.0 mm unified depth!)

    # 1. 4x Recessed Silicone Feet (Z = 0.0 -> 1.0 mm)
    for idx, (fx, fy) in enumerate(((-29.5, -19.5), (29.5, -19.5), (-29.5, +23.5), (29.5, +23.5))):
        build_cylinder(f"R3_Foot_{idx}", (fx, fy, 0.52), 4.0, 1.04, "Z", mats["silicone"], root, segs=24)
        build_cylinder(f"R3_FootRing_{idx}", (fx, fy, 0.95), 4.35, 0.45, "Z", mats["clutch"], root, segs=24)

    # 2. Continuous Heavy 3.5 mm Chamfered C360 Satin-Brass Weighted Base (Z = 1.0 -> 4.5 mm)
    brass_rings = [
        (x0 + 2.00, x1 - 2.00, y0 + 2.00, y1 - 2.00, 1.4, 1.4, 1.4, 1.4, Z_FEET_TOP),
        (x0 + 0.65, x1 - 0.65, y0 + 0.65, y1 - 0.65, 2.0, 2.0, 2.0, 2.0, Z_FEET_TOP + 1.35),
        (x0 + 0.65, x1 - 0.65, y0 + 0.65, y1 - 0.65, 2.0, 2.0, 2.0, 2.0, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("R3_WeightedBase", brass_rings, mats["brass"], parent=root, seg=10)

    # 3. Continuous 2.2 mm Smoky Polycarbonate RGB Diffuser Rim (Z = 4.5 -> 6.7 mm)
    diff_rings = [
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.55, 2.05, 2.05, 2.05, 2.05, Z_BRASS_TOP - 0.02),
        (x0 + 0.40, x1 - 0.40, y0 + 0.40, y1 - 0.40, 2.15, 2.15, 2.15, 2.15, Z_BRASS_TOP + 0.35),
        (x0 + 0.40, x1 - 0.40, y0 + 0.40, y1 - 0.40, 2.15, 2.15, 2.15, 2.15, Z_DIFF_TOP - 0.35),
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.55, 2.05, 2.05, 2.05, 2.05, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("R3_DiffuserRim", diff_rings, mats["diffuser"], parent=root, seg=10)

    # 4. Unified Single-Unibody CNC 6061 Matte-Black Aluminum Base Shell (Z = 6.7 -> 25.1 mm)
    shell_rings = [
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.55, 2.05, 2.05, 2.05, 2.05, Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.00, CORNER_R, CORNER_R, CORNER_R, CORNER_R, Z_DIFF_TOP + 0.72),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.00, CORNER_R, CORNER_R, CORNER_R, CORNER_R, Z_BASE_TOP - 1.15),
        (x0 + 1.15, x1 - 1.15, y0 + 1.15, y1 - 1.15, 1.55, 1.55, 1.55, 1.55, Z_BASE_TOP),
    ]
    base_shell = build_lofted_rounded_slab(
        "R3_UnibodyBaseShell", shell_rings, mats["alu"], parent=root, seg=10, smooth_angle_deg=None
    )

    # Boolean Cutouts on Unified Base Shell:
    # (a) Recessed flush 3-key MX well (59.6 x 20.4 mm, floor Z = 15.8 mm, chamfered rim!)
    well_cut = build_lofted_rounded_slab(
        "Cutter_Well",
        [
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 1.6, 1.6, 1.6, 1.6, WELL_FLOOR_Z),
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 1.6, 1.6, 1.6, 1.6, Z_BASE_TOP - 0.72),
            (-WELL_W / 2 - 0.55, WELL_W / 2 + 0.55, WELL_Y_CENTER - WELL_D / 2 - 0.55, WELL_Y_CENTER + WELL_D / 2 + 0.55, 2.0, 2.0, 2.0, 2.0, Z_BASE_TOP + 0.45),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(base_shell, well_cut)

    # (b) Industrial chamfered front center thumb-lift notch (Y = -26.5 mm, Z = 25.1 mm)
    scoop = make_stadium_prism("Cutter_ThumbNotch", 19.0, 2.8, 4.0, axis="Y")
    scoop.location = (0.0, mm(y0 + 0.55), mm(Z_BASE_TOP - 0.15))
    apply_boolean_diff(base_shell, scoop)

    # (c) Rear hinge & clutch bay across top-rear edge (Y in [20.2, 32.0], Z in [22.4, 27.5])
    clutch_bay = build_lofted_rounded_slab(
        "Cutter_RearClutchBay",
        [
            (-39.6, 39.6, 20.2, 32.0, 0.6, 0.6, 0.6, 0.6, 22.4),
            (-39.6, 39.6, 20.2, 32.0, 0.6, 0.6, 0.6, 0.6, 27.5),
        ],
        None,
        parent=None,
        seg=6,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(base_shell, clutch_bay)

    # (d) CNC Side Flank Acoustic Vents on BOTH Left & Right rear flanks (5 crisp stadium slots/side!)
    for sgn, tag in ((-1, "L"), (1, "R")):
        for si in range(5):
            sz = 11.6 + si * 1.95
            slot = make_stadium_prism(f"Cutter_FlankVent_{tag}_{si}", 15.0, 1.00, 5.2, axis="X")
            slot.location = (mm(sgn * (W_BODY / 2.0 - 1.2)), mm(11.4), mm(sz))
            apply_boolean_diff(base_shell, slot)

    # (e) 2x Rear USB-C Port Cutouts (Host at X=-20.0, Hub Port 1 at X=+20.0, Y=30.5, Z=9.8 mm)
    for sgn, tag in ((-1, "Host"), (1, "HubP1")):
        uc = make_stadium_prism(f"Cutter_RearUSBC_{tag}", 9.2, 3.4, 6.5, axis="Y")
        uc.location = (mm(sgn * 20.0), mm(y1 - 1.4), mm(REAR_USBC_Z))
        apply_boolean_diff(base_shell, uc)

    # (f) Central Rear Micro-Racetrack Acoustic Vent Slots (5 slots, X in [-11.0, +11.0])
    for si in range(5):
        sz = 10.6 + si * 1.80
        slot = make_stadium_prism(f"Cutter_RearBassSlot_{si}", 21.8, 0.94, 5.2, axis="Y")
        slot.location = (0.0, mm(y1 - 1.2), mm(sz))
        apply_boolean_diff(base_shell, slot)

    es_base = base_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_base.split_angle = math.radians(32.0)
    es_base.use_edge_angle = True

    # Dark acoustic mesh backing behind both flank vent arrays & rear vent
    for sgn, tag in ((-1, "L"), (1, "R")):
        bm_ab = bmesh.new()
        bmesh.ops.create_cube(bm_ab, size=1.0)
        bmesh.ops.scale(bm_ab, vec=(mm(1.2), mm(17.5), mm(11.5)), verts=bm_ab.verts)
        bmesh.ops.translate(bm_ab, vec=(mm(sgn * (W_BODY / 2.0 - 2.6)), mm(11.4), mm(15.5)), verts=bm_ab.verts)
        create_mesh_obj(f"R3_FlankMesh_{tag}", bm_ab, mats["acoustic_dark"], parent=root, smooth_angle_deg=30.0)

    bm_rb = bmesh.new()
    bmesh.ops.create_cube(bm_rb, size=1.0)
    bmesh.ops.scale(bm_rb, vec=(mm(24.5), mm(1.2), mm(11.0)), verts=bm_rb.verts)
    bmesh.ops.translate(bm_rb, vec=(0.0, mm(y1 - 2.5), mm(14.2)), verts=bm_rb.verts)
    create_mesh_obj("R3_RearMesh", bm_rb, mats["acoustic_dark"], parent=root, smooth_angle_deg=30.0)

    # Subtle CNC machined top-deck acoustic micro-slit accents flanking center behind key well
    bm_top_v = bmesh.new()
    for side in (-1, 1):
        for r in range(6):
            vy = 4.2 + r * 2.35
            vx = side * 26.5
            res = bmesh.ops.create_cube(bm_top_v, size=1.0)
            bmesh.ops.scale(bm_top_v, vec=(mm(14.0), mm(0.82), mm(0.18)), verts=res["verts"])
            bmesh.ops.translate(bm_top_v, vec=(mm(vx), mm(vy), mm(Z_BASE_TOP - 0.04)), verts=res["verts"])
    create_mesh_obj("R3_TopDeckVentStripes", bm_top_v, mats["acoustic_dark"], parent=root, smooth_angle_deg=30.0)

    # 5. Dark Anodized Switch-Plate Floor Inside Recessed Key Well
    build_lofted_rounded_slab(
        "R3_WellFloor",
        [
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.5, 1.5, 1.5, 1.5, WELL_FLOOR_Z - 0.05),
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.5, 1.5, 1.5, 1.5, WELL_FLOOR_Z + 0.18),
        ],
        mats["clutch"],
        parent=root,
        seg=8,
    )

    # 6. 3x Built-In 5-Pin MX Switches + Sculpted DSA/XDA PBT Keycaps + Per-Key RGB Backlight!
    key_glow_mats = [mats["key_emerald"], mats["key_cyan"], mats["key_amber"]]
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        # MX switch upper housing collar
        bm_sw = bmesh.new()
        bmesh.ops.create_cube(bm_sw, size=1.0)
        bmesh.ops.scale(bm_sw, vec=(mm(13.8), mm(13.8), mm(2.6)), verts=bm_sw.verts)
        bmesh.ops.translate(bm_sw, vec=(mm(kx), mm(WELL_Y_CENTER), mm(WELL_FLOOR_Z + 1.25)), verts=bm_sw.verts)
        create_mesh_obj(f"R3_MXSwitch_{idx}", bm_sw, mats["clutch"], parent=root, smooth_angle_deg=30.0)

        # Subtle per-key RGB backlight light-pipe collar peeking cleanly around each keycap skirt!
        glow_rings = [
            (kx - 9.35, kx + 9.35, WELL_Y_CENTER - 9.60, WELL_Y_CENTER + 9.60, 1.3, 1.3, 1.3, 1.3, WELL_FLOOR_Z + 0.22),
            (kx - 9.35, kx + 9.35, WELL_Y_CENTER - 9.60, WELL_Y_CENTER + 9.60, 1.3, 1.3, 1.3, 1.3, WELL_FLOOR_Z + 4.30),
        ]
        build_lofted_rounded_slab(f"R3_KeyGlow_{idx}", glow_rings, key_glow_mats[idx], parent=root, seg=6)

        # Sculpted flush-recessed PBT keycap (rim Z = 24.20 mm, dish Z = 23.85 mm)
        build_cyber_keycap(f"R3_Keycap_{idx}", kx, WELL_Y_CENTER, KEY_BASE_Z, mats, root, homing=(idx == 1))

    # 7. Front Corner 0.20 mm Micro Silicone Lid-Stop Bumpers (Z = 25.10 -> 25.30 mm)
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"R3_LidBumper_{tag}", (sgn * 34.0, -23.6, Z_BASE_TOP + 0.10), 1.3, 0.24, "Z", mats["silicone"], root, segs=18)

    # 8. Rear USB-C Hardware + Braided Matte-Black Host USB-C Cable!
    build_usbc_port("R3_USBC_Host", Vector((-20.0, y1, REAR_USBC_Z)), facing_sign=+1.0, mats=mats, parent=root)
    build_usbc_port("R3_USBC_HubP1", Vector((+20.0, y1, REAR_USBC_Z)), facing_sign=+1.0, mats=mats, parent=root)
    build_braided_usbc_cable(mats, root)

    # 9. Exposed Machined Ø9.8 mm Satin-Brass Twin Hinge Pods + Ø9.0 mm Hollow Center Clutch!
    for sgn, tag in ((-1, "L"), (1, "R")):
        xa = sgn * POD_X_OUTER if sgn < 0 else POD_X_INNER
        xb = sgn * POD_X_INNER if sgn < 0 else POD_X_OUTER
        build_lathed_brass_pod(
            f"R3_BrassHingePod_{tag}",
            xa,
            xb,
            HINGE_Y,
            HINGE_Z,
            HINGE_POD_R,
            mats["brass"],
            root,
            segs=56,
        )
        # Machined stainless steel axle end-cap pin on outer brass face
        build_cylinder(
            f"R3_HingeAxlePin_{tag}",
            (sgn * (POD_X_OUTER + 0.05), HINGE_Y, HINGE_Z),
            2.30,
            0.35,
            "X",
            mats["steel"],
            root,
            segs=32,
        )
        # Inner hex socket detail on axle pin
        build_cylinder(
            f"R3_HingeAxleHex_{tag}",
            (sgn * (POD_X_OUTER + 0.16), HINGE_Y, HINGE_Z),
            1.12,
            0.25,
            "X",
            mats["clutch"],
            root,
            segs=6,
        )
        # Dark anodized base saddle bracket anchoring the brass pod into the rear deck
        bm_sad = bmesh.new()
        bmesh.ops.create_cube(bm_sad, size=1.0)
        bmesh.ops.scale(bm_sad, vec=(mm(11.6), mm(8.2), mm(4.4)), verts=bm_sad.verts)
        bmesh.ops.translate(bm_sad, vec=(mm(sgn * 32.3), mm(HINGE_Y + 0.3), mm(23.6)), verts=bm_sad.verts)
        create_mesh_obj(f"R3_HingeSaddle_{tag}", bm_sad, mats["clutch"], parent=root, smooth_angle_deg=30.0)

    # Matte-black Ø9.0 mm hollow center clutch shroud (X in [-25.6, +25.6], concealing 20-pin RA-Cu FPC!)
    build_cylinder(
        "R3_CentralClutchShroud",
        (0.0, HINGE_Y, HINGE_Z - 0.18),
        CLUTCH_R,
        51.2,
        "X",
        mats["clutch"],
        root,
        segs=48,
    )
    # Thin satin-brass accent collar rings flanking the hollow center clutch
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(
            f"R3_ClutchCollar_{tag}",
            (sgn * 25.88, HINGE_Y, HINGE_Z - 0.18),
            CLUTCH_R + 0.22,
            0.55,
            "X",
            mats["brass"],
            root,
            segs=40,
        )

    # 10. Articulated Chamfered CNC Lid (78.0 x 52.0 x 7.0 mm) w/ Real 2.41" OLED + 70x45 mm Black Glass!
    lid_hinge = bpy.data.objects.new("R3_Lid_HingePivot", None)
    bpy.context.collection.objects.link(lid_hinge)
    lid_hinge.parent = root
    lid_hinge.location = Vector((0.0, mm(HINGE_Y), mm(HINGE_Z)))

    lx0, lx1 = -LID_W / 2.0, +LID_W / 2.0
    ly0, ly1 = -LID_H, 0.0
    # Relative to HINGE_Z = 27.40 mm:
    # Closed glass bottom = 25.30 mm -> lz_bot = -2.10 mm
    # Closed roof top     = 32.30 mm -> lz_top = +4.90 mm (exact 7.00 mm lid thickness!)
    lz_bot = Z_BUMPER_TOP - HINGE_Z  # -2.10 mm
    lz_top = Z_CLOSED_TOP - HINGE_Z  # +4.90 mm

    lid_rings = [
        (lx0 + 0.65, lx1 - 0.65, ly0 + 0.65, ly1 - 0.45, 1.9, 1.9, 1.5, 1.5, lz_bot),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, CORNER_R, CORNER_R, 1.8, 1.8, lz_bot + 0.72),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, CORNER_R, CORNER_R, 1.8, 1.8, lz_top - 1.35),
        (lx0 + 1.55, lx1 - 1.55, ly0 + 1.55, ly1 - 1.15, 1.4, 1.4, 1.2, 1.2, lz_top),
    ]
    lid_shell = build_lofted_rounded_slab(
        "R3_Lid_AluShell", lid_rings, mats["alu"], parent=lid_hinge, seg=10, smooth_angle_deg=None
    )

    # Rear corner notches in lid shell so exposed Ø9.8 mm brass hinge pods gleam cleanly open & closed!
    for sgn, tag in ((-1, "L"), (1, "R")):
        xa = -40.0 if sgn < 0 else POD_X_INNER - 0.4
        xb = -(POD_X_INNER - 0.4) if sgn < 0 else +40.0
        notch = build_lofted_rounded_slab(
            f"Cutter_LidHingeNotch_{tag}",
            [
                (xa, xb, -5.25, 2.0, 0.5, 0.5, 0.5, 0.5, lz_bot - 1.0),
                (xa, xb, -5.25, 2.0, 0.5, 0.5, 0.5, 0.5, lz_top + 1.0),
            ],
            None,
            parent=None,
            seg=4,
            smooth_angle_deg=None,
        )
        apply_boolean_diff(lid_shell, notch)

    # Top lid chamfered cyberdeck armor perimeter groove (on outer lid roof Z_local = +4.90 mm)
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

    # Flush beveled center armor plate inside the top lid groove
    build_lofted_rounded_slab(
        "R3_Lid_TopArmorPlate",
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

    # 3 subtle CNC linear cyberdeck ribs near rear clutch edge of top lid
    for ri in range(3):
        ry = -11.5 - ri * 2.0
        bm_r = bmesh.new()
        bmesh.ops.create_cube(bm_r, size=1.0)
        bmesh.ops.scale(bm_r, vec=(mm(24.0), mm(0.55), mm(0.22)), verts=bm_r.verts)
        bmesh.ops.translate(bm_r, vec=(0.0, mm(ry), mm(lz_top + 0.04)), verts=bm_r.verts)
        create_mesh_obj(f"R3_Lid_TopRib_{ri}", bm_r, mats["clutch"], parent=lid_hinge, smooth_angle_deg=30.0)

    # Subtle debossed dark-gloss 'OwO' emblem on outer lid roof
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
    create_mesh_obj("R3_Lid_TopEmblem", bm_em, mats["lid_emblem"], parent=lid_hinge, smooth_angle_deg=None)

    # Micro corner standby status LED pinhole on outer lid (front-right corner when closed)
    build_cylinder("R3_Lid_StatusRing", (26.5, -40.8, lz_top + 0.02), 1.05, 0.14, "Z", mats["clutch"], lid_hinge, segs=24)
    build_cylinder("R3_Lid_StatusLED", (26.5, -40.8, lz_top + 0.06), 0.72, 0.12, "Z", mats["status_led"], lid_hinge, segs=24)

    # Twin Machined Satin-Brass Hinge Yoke Straps tying lid cleanly onto the twin Ø9.8 mm brass pods
    for sgn, tag in ((-1, "L"), (1, "R")):
        bm_yk = bmesh.new()
        bmesh.ops.create_cube(bm_yk, size=1.0)
        bmesh.ops.scale(bm_yk, vec=(mm(4.0), mm(7.0), mm(4.4)), verts=bm_yk.verts)
        bmesh.ops.translate(bm_yk, vec=(mm(sgn * 24.4), mm(-3.6), mm(0.9)), verts=bm_yk.verts)
        create_mesh_obj(f"R3_Lid_HingeYoke_{tag}", bm_yk, mats["brass"], parent=lid_hinge, smooth_angle_deg=30.0)

    # Central clutch bridge arm tying lid rear spine cleanly into Ø9.0 mm center clutch shroud
    bm_cb = bmesh.new()
    bmesh.ops.create_cube(bm_cb, size=1.0)
    bmesh.ops.scale(bm_cb, vec=(mm(42.0), mm(5.6), mm(5.4)), verts=bm_cb.verts)
    bmesh.ops.translate(bm_cb, vec=(0.0, mm(-1.4), mm(0.3)), verts=bm_cb.verts)
    create_mesh_obj("R3_Lid_ClutchBridge", bm_cb, mats["clutch"], parent=lid_hinge, smooth_angle_deg=30.0)

    # Matte-black perimeter display seal gasket framing the 70.0 x 45.0 mm cover glass
    gx0, gx1 = -GLASS_W / 2.0, +GLASS_W / 2.0
    gy0, gy1 = GLASS_Y_CENTER - GLASS_H / 2.0, GLASS_Y_CENTER + GLASS_H / 2.0
    gask_rings = [
        (gx0 - 0.65, gx1 + 0.65, gy0 - 0.65, gy1 + 0.65, 1.5, 1.5, 1.5, 1.5, lz_bot - 0.14),
        (gx0 - 0.65, gx1 + 0.65, gy0 - 0.65, gy1 + 0.65, 1.5, 1.5, 1.5, 1.5, lz_bot + 0.12),
    ]
    build_lofted_rounded_slab("R3_Lid_GlassGasket", gask_rings, mats["silicone"], parent=lid_hinge, seg=8)

    # Edge-to-Edge Laminated Glossy Jet-Black MacBook-Style Optical Cover Glass (exact 70.0 x 45.0 mm!)
    # Side chamfer bevels use R3_BlackCoverGlass; the continuous flat 70.0 x 45.0 mm front optical face
    # carries R3_AMOLED_241 (exact 48.96 x 36.72 mm active 2.41" OLED embedded seamlessly inside pure #000000
    # cover glass — ZERO geometric seam anywhere on the glass!)
    glass_rings = [
        (gx0 + 0.18, gx1 - 0.18, gy0 + 0.18, gy1 - 0.18, 1.25, 1.25, 1.25, 1.25, lz_bot - 0.22),
        (gx0,        gx1,        gy0,        gy1,        1.35, 1.35, 1.35, 1.35, lz_bot - 0.14),
        (gx0,        gx1,        gy0,        gy1,        1.35, 1.35, 1.35, 1.35, lz_bot + 0.04),
    ]
    glass_obj = build_lofted_rounded_slab("R3_Lid_CoverGlass_70x45", glass_rings, mats["black_glass"], parent=lid_hinge, seg=10)
    # Assign seamless laminated OLED material to the flat front (-Z_local) face with exact planar UV mapping!
    glass_obj.data.materials.append(mats["amoled"])
    bm_g = bmesh.new()
    bm_g.from_mesh(glass_obj.data)
    uv_g = bm_g.loops.layers.uv.verify()
    for f in bm_g.faces:
        if f.normal.z < -0.95:
            f.material_index = 1
            for loop in f.loops:
                vx_mm = loop.vert.co.x * 1000.0
                vy_mm = loop.vert.co.y * 1000.0
                u = (vx_mm - gx0) / GLASS_W
                v = (gy1 - vy_mm) / GLASS_H  # vy_mm=gy1 (bottom near hinge)->v=0; vy_mm=gy0 (top lip)->v=1!
                loop[uv_g].uv = (u, v)
    bm_g.to_mesh(glass_obj.data)
    bm_g.free()

    return root, lid_hinge


# ---------------------------------------------------------------------------
# Realistic Desk Environment (Charcoal Felt Mat on Dark Walnut Wood Desk)
# ---------------------------------------------------------------------------
def build_desk_environment(mats: dict):
    # 1. Dark Charcoal Woven Felt Desk Mat (top surface at exact Z = 0.0 mm, 3.2 mm thick)
    #    Positioned so its crisp rear-right chamfered edge reveals the warm dark walnut wood desk
    #    in soft background bokeh!
    felt_rings = [
        (-380.0, 125.0, -260.0, 108.0, 12.0, 12.0, 12.0, 12.0, -3.20),
        (-380.0, 125.0, -260.0, 108.0, 12.0, 12.0, 12.0, 12.0, -0.55),
        (-379.2, 124.2, -259.2, 107.2, 11.4, 11.4, 11.4, 11.4,  0.00),
    ]
    build_lofted_rounded_slab("Desk_CharcoalFeltMat", felt_rings, mats["felt_mat"], parent=None, seg=12, smooth_angle_deg=38.0)

    # 2. Rich Dark Walnut Wood Desk Slab underneath & extending cleanly behind/right (Z = -3.2 mm)
    walnut_rings = [
        (-850.0, 750.0, -450.0, 480.0, 6.0, 6.0, 6.0, 6.0, -28.0),
        (-850.0, 750.0, -450.0, 480.0, 6.0, 6.0, 6.0, 6.0, -3.20),
    ]
    build_lofted_rounded_slab("Desk_DarkWalnut", walnut_rings, mats["walnut_desk"], parent=None, seg=8, smooth_angle_deg=35.0)

    # 3. Studio Lighting Rig — Moody Apple/TE Editorial Contrast + ZERO OLED Glare!
    lights = {}

    def add_area_light(name, loc_mm, target_mm, sx_mm, sy_mm, energy, color, spread_deg=68.0):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = mm(sx_mm)
        ldata.size_y = mm(sy_mm)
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

    # 1. Left Studio Key Softbox (carves matte-black chamfers, flank acoustic vents & left brass pod;
    #    at 460 mm distance so irradiance stays moody and never blows out horizontal top surfaces!)
    add_area_light("Key_HighLeft", (-420, -140, 320), (0, 2, 28), 280, 180, 1.35, (0.97, 0.99, 1.00), spread_deg=62.0)

    # 2. Rear-Right Cool Rim (catches right satin-brass hinge pod, lid edge & braided cable — BEHIND lid!)
    add_area_light("Rim_RearRight", (360, 260, 210), (4, 14, 24), 240, 95, 1.25, (0.90, 0.96, 1.00), spread_deg=58.0)

    # 3. Overhead-Rear Strip Rim (crisp metallic edge trace along lid chamfer & twin brass knuckles!)
    add_area_light("Rim_TopRear", (-25, 290, 280), (0, 24, 34), 320, 48, 1.65, (0.98, 0.99, 1.00), spread_deg=48.0)

    # 4. Low Grazing Warm-Brass Accent (placed at front-left/low side outside the 110° OLED glass
    #    mirror-reflection cone so the 3.5 mm brass base & twin pods gleam with ZERO glare over K3:SHIP!)
    add_area_light("Accent_BrassLow", (260, 110, 26), (0, -6, 8), 210, 36, 0.46, (1.00, 0.84, 0.60), spread_deg=54.0)

    # 5. Subtle Warm Walnut Desk Bokeh Accent (reveals warm wood grain behind the charcoal felt mat!)
    add_area_light("Desk_WalnutGlow", (190, 320, 170), (95, 165, -3), 240, 140, 0.95, (1.00, 0.88, 0.72), spread_deg=60.0)

    # 6. Low-Grazing Closed Lid Strip (enabled ONLY for 03-folded-closed.png; gentle metallic sheen!)
    add_area_light("Top_ClosedStrip", (240, 260, 185), (0, 2, 31), 240, 64, 0.0, (0.99, 0.97, 0.94), spread_deg=42.0)

    # 7. Gentle Natural Hand Key (enabled ONLY for 02-hand-in-use.png; warm lifelike skin shading!)
    add_area_light("Hand_NaturalKey", (-360, -340, 310), (14, -58, 32), 260, 200, 0.0, (1.00, 0.92, 0.84), spread_deg=64.0)

    # 8. Subtle Emerald-Cyan RGB Underglow Desk-Halo Helper Lights tucked beneath the 2.2 mm Diffuser Rim
    halo_specs = [
        ("Halo_Front", (0.0, -29.0, 5.2), (0.0, -48.0, 0.0), 68.0, 3.0, 0.075, (0.10, 0.95, 0.72)),
        ("Halo_Left",  (-41.0, 2.0, 5.2), (-60.0, 2.0, 0.0), 50.0, 3.0, 0.068, (0.08, 0.96, 0.56)),
        ("Halo_Right", (+41.0, 2.0, 5.2), (+60.0, 2.0, 0.0), 50.0, 3.0, 0.065, (0.16, 0.90, 0.90)),
        ("Halo_Rear",  (0.0, +33.0, 5.2), (0.0, +52.0, 0.0), 68.0, 3.0, 0.055, (0.12, 0.92, 0.80)),
    ]
    for hname, hloc, htgt, hsx, hsy, henergy, hcol in halo_specs:
        add_area_light(hname, hloc, htgt, hsx, hsy, henergy, hcol, spread_deg=115.0)

    return lights


def setup_camera(cam_obj, loc_mm, target_mm, lens_mm=65.0, fstop=5.6, focus_mm=None):
    cam_obj.location = Vector((mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2])))
    target = Vector((mm(target_mm[0]), mm(target_mm[1]), mm(target_mm[2])))
    direction = target - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens_mm
    cam_obj.data.sensor_width = 36.0
    cam_obj.data.clip_start = mm(2.0)
    cam_obj.data.clip_end = mm(5000.0)
    cam_obj.data.dof.use_dof = True
    if focus_mm is not None:
        focus_pt = Vector((mm(focus_mm[0]), mm(focus_mm[1]), mm(focus_mm[2])))
        cam_obj.data.dof.focus_distance = (focus_pt - cam_obj.location).length
    else:
        cam_obj.data.dof.focus_distance = direction.length
    cam_obj.data.dof.aperture_fstop = fstop


# ---------------------------------------------------------------------------
# Hand Append & Quantitative <0.25 mm Contact + 0-Collision Audit
# ---------------------------------------------------------------------------
def append_and_audit_hand():
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename="MediumRightHand",
    )
    hand_root = bpy.data.objects["MediumRightHand_Root"]
    # In medium_hand.blend, fingertips touch keycap dishes at Z = 27.66 mm, wrist bottom Z = 6.0 mm.
    # Our R3 keycap dish center is at Z = 23.85 mm -> shift = -3.81 mm (wrist sits cleanly at Z = +2.2 mm!).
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

    finger_stats = []
    for label, kx in (("Index/K1", -KEY_PITCH), ("Middle/K2", 0.0), ("Ring/K3", +KEY_PITCH)):
        mask = (
            (np.abs(verts_mm[:, 0] - kx) < 6.0)
            & (np.abs(verts_mm[:, 1] - WELL_Y_CENTER) < 6.0)
            & (verts_mm[:, 2] < 28.0)
        )
        pts = verts_mm[mask]
        min_z = float(pts[:, 2].min()) if len(pts) > 0 else 999.0
        gap = min_z - KEY_DISH_Z
        finger_stats.append((label, min_z, gap))

    in_base_xy = (
        (verts_mm[:, 0] >= -W_BODY / 2.0)
        & (verts_mm[:, 0] <= +W_BODY / 2.0)
        & (verts_mm[:, 1] >= Y_FRONT)
        & (verts_mm[:, 1] <= Y_REAR)
    )
    in_well_xy = (
        (verts_mm[:, 0] >= -WELL_W / 2.0)
        & (verts_mm[:, 0] <= +WELL_W / 2.0)
        & (verts_mm[:, 1] >= WELL_Y_CENTER - WELL_D / 2.0)
        & (verts_mm[:, 1] <= WELL_Y_CENTER + WELL_D / 2.0)
    )
    edge_dist = np.minimum(
        W_BODY / 2.0 - np.abs(verts_mm[:, 0]),
        np.minimum(verts_mm[:, 1] - Y_FRONT, Y_REAR - verts_mm[:, 1]),
    )
    local_rim_z = Z_BASE_TOP - np.clip(1.15 - edge_dist, 0.0, 1.15)
    base_rim_pen = int(np.sum(in_base_xy & (~in_well_xy) & (verts_mm[:, 2] < local_rim_z)))
    key_pen = int(np.sum(in_well_xy & (verts_mm[:, 2] < KEY_DISH_Z - 0.10)))

    print("=== MEDIUM RIGHT HAND AUDIT (R3 UNIFIED CYBER CLAMSHELL) ===")
    print(f"Hand shift Z: {z_shift_mm:+.2f} mm | World bbox X=[{min_xyz[0]:.1f}, {max_xyz[0]:.1f}], Y=[{min_xyz[1]:.1f}, {max_xyz[1]:.1f}], Z=[{min_xyz[2]:.2f}, {max_xyz[2]:.2f}] mm")
    for label, mz, gap in finger_stats:
        print(f"  {label}: min_Z={mz:.2f} mm vs dish {KEY_DISH_Z:.2f} mm -> gap={gap:+.2f} mm")
    print(f"Collisions: desk={desk_pen}, base_rim={base_rim_pen}, keycap_pen={key_pen}")

    assert desk_pen == 0, f"Desk collision detected: {desk_pen}"
    assert base_rim_pen == 0, f"Base rim collision detected: {base_rim_pen}"
    assert key_pen == 0, f"Keycap penetration detected: {key_pen}"
    for label, mz, gap in finger_stats:
        assert abs(gap) < 0.25, f"{label} fingertip gap {gap:+.2f} mm exceeds 0.25 mm!"

    return hand_root


def set_collection_visibility(col_name: str, visible: bool):
    col = bpy.data.collections.get(col_name)
    if col is None:
        return
    col.hide_render = not visible
    col.hide_viewport = not visible
    for obj in col.all_objects:
        obj.hide_render = not visible
        obj.hide_viewport = not visible


def set_standby_mode(mats: dict, lights: dict, standby: bool):
    nt = mats["diffuser"].node_tree
    mix_node = nt.nodes.get("StandbyMix")
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if standby:
        if mix_node:
            mix_node.inputs["Factor"].default_value = 1.0
        bsdf.inputs["Emission Strength"].default_value = 2.2
        for h in ("Halo_Front", "Halo_Left", "Halo_Right", "Halo_Rear"):
            lights[h].data.energy = 0.052
    else:
        if mix_node:
            mix_node.inputs["Factor"].default_value = 0.0
        bsdf.inputs["Emission Strength"].default_value = 2.8
        lights["Halo_Front"].data.energy = 0.075
        lights["Halo_Left"].data.energy = 0.068
        lights["Halo_Right"].data.energy = 0.065
        lights["Halo_Rear"].data.energy = 0.055


# ---------------------------------------------------------------------------
# Main Render Pipeline (3 Hyper-Realistic Product Shots)
# ---------------------------------------------------------------------------
def main():
    reset_scene()

    amoled_png = os.path.join(TMP_DIR, "r3_amoled_241.png")
    emblem_png = os.path.join(TMP_DIR, "r3_lid_emblem.png")
    generate_r3_amoled_texture(amoled_png)
    generate_lid_emblem_texture(emblem_png)

    mats = build_materials(amoled_png, emblem_png)
    root, lid_hinge = build_owo_r3(mats)
    lights = build_desk_environment(mats)

    cam_data = bpy.data.cameras.new("MainCamera")
    cam_obj = bpy.data.objects.new("MainCamera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    hand_root = append_and_audit_hand()

    # Quantitative geometry sanity print
    print("=== R3 GEOMETRY SANITY CHECK ===")
    print(f"Unified Base: {W_BODY:.1f} W x {D_BODY:.1f} D x {Z_BASE_TOP:.1f} H mm (0 split seam)")
    print(f"Closed Height: {Z_CLOSED_TOP:.2f} mm (25.10 base + 0.20 bumper + 7.00 lid)")
    print(f"Keycap Clearance Closed: {Z_BUMPER_TOP - KEY_RIM_Z:+.2f} mm (lid glass {Z_BUMPER_TOP:.2f} vs keycap rim {KEY_RIM_Z:.2f})")
    print(f"Display: 2.41\" RM690B0 ({AMOLED_W:.2f} x {AMOLED_H:.2f} mm) behind {GLASS_W:.1f} x {GLASS_H:.1f} mm glossy jet-black glass")
    print(f"Hinges: Twin Ø{HINGE_POD_DIA:.1f} mm satin-brass pods + Ø{CLUTCH_DIA:.1f} mm hollow center clutch")

    # -----------------------------------------------------------------------
    # SHOT 1: 01-hero-desk.png — Dramatic Photoreal 3/4 Desk Hero (Open 110°)
    # -----------------------------------------------------------------------
    set_collection_visibility("MediumRightHand", False)
    lid_hinge.rotation_euler = (-math.radians(LID_OPEN_DEG), 0.0, 0.0)
    set_standby_mode(mats, lights, standby=False)
    lights["Top_ClosedStrip"].data.energy = 0.0
    lights["Hand_NaturalKey"].data.energy = 0.0
    lights["Key_HighLeft"].data.energy = 1.35
    lights["Rim_RearRight"].data.energy = 1.25
    lights["Rim_TopRear"].data.energy = 1.65
    lights["Accent_BrassLow"].data.energy = 0.38
    lights["Desk_WalnutGlow"].data.energy = 0.72

    # Full editorial product framing: ENTIRE 78x74x77 mm open clamshell sharp at f/5.6,
    # braided USB-C cable sweeping back-left across dark charcoal felt, walnut desk bokeh rear-right!
    setup_camera(
        cam_obj,
        loc_mm=(-192.0, -242.0, 152.0),
        target_mm=(-4.0, 6.0, 35.0),
        lens_mm=54.0,
        fstop=5.6,
        focus_mm=(0.0, 4.0, 36.0),
    )
    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, "01-hero-desk.png")
    bpy.ops.render.render(write_still=True)

    # -----------------------------------------------------------------------
    # SHOT 2: 02-hand-in-use.png — Realistic Seated 3/4 Hand-In-Use Shot
    # -----------------------------------------------------------------------
    set_collection_visibility("MediumRightHand", True)
    lid_hinge.rotation_euler = (-math.radians(LID_OPEN_DEG), 0.0, 0.0)
    set_standby_mode(mats, lights, standby=False)
    lights["Top_ClosedStrip"].data.energy = 0.0
    lights["Hand_NaturalKey"].data.energy = 0.65
    lights["Key_HighLeft"].data.energy = 1.15
    lights["Rim_RearRight"].data.energy = 1.20
    lights["Rim_TopRear"].data.energy = 1.55
    lights["Accent_BrassLow"].data.energy = 0.32
    lights["Desk_WalnutGlow"].data.energy = 0.72

    # Natural seated-perspective 3/4 framing: full uncropped glowing 2.41" OLED + brass pods +
    # MediumRightHand fingertips kissing the 3 recessed keys (<0.15 mm, 0 collisions), wrist exiting cleanly off bottom-right!
    setup_camera(
        cam_obj,
        loc_mm=(-195.0, -268.0, 206.0),
        target_mm=(10.0, -22.0, 30.0),
        lens_mm=50.0,
        fstop=5.6,
        focus_mm=(-2.0, -8.0, 28.0),
    )
    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, "02-hand-in-use.png")
    bpy.ops.render.render(write_still=True)

    # -----------------------------------------------------------------------
    # SHOT 3: 03-folded-closed.png — Folded Flat Shut (32.3 mm Monolith!)
    # -----------------------------------------------------------------------
    # Note: Keep lights OUT of the horizontal lid's direct mirror-reflection cone (+178, +196, +118)
    # so the chamfered matte-black CNC lid stays deep stealth satin-black with crisp metallic edge
    # highlights, visible recessed armor groove, debossed OwO & jewel-like glowing emerald-cyan LED!
    set_collection_visibility("MediumRightHand", False)
    lid_hinge.rotation_euler = (0.0, 0.0, 0.0)
    set_standby_mode(mats, lights, standby=True)
    lights["Hand_NaturalKey"].data.energy = 0.0
    lights["Key_HighLeft"].data.energy = 1.05
    lights["Rim_RearRight"].data.energy = 0.14     # Keeps flat closed lid rich deep matte-black!
    lights["Rim_TopRear"].data.energy = 0.42       # Clean rim on rear brass pods without washing out lid!
    lights["Top_ClosedStrip"].location = Vector((mm(-280.0), mm(240.0), mm(295.0)))
    dir_top = Vector((0.0, mm(4.0), mm(31.0))) - lights["Top_ClosedStrip"].location
    lights["Top_ClosedStrip"].rotation_euler = dir_top.to_track_quat("-Z", "Y").to_euler()
    lights["Top_ClosedStrip"].data.energy = 0.28   # Subtle metallic sheen on top armor groove & OwO!
    lights["Accent_BrassLow"].data.energy = 0.48
    lights["Desk_WalnutGlow"].data.energy = 0.68

    setup_camera(
        cam_obj,
        loc_mm=(-178.0, -196.0, 118.0),
        target_mm=(-2.0, 4.0, 17.5),
        lens_mm=54.0,
        fstop=5.6,
        focus_mm=(0.0, 4.0, 22.0),
    )
    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, "03-folded-closed.png")
    bpy.ops.render.render(write_still=True)

    # Save .blend into scratch folder for quick re-inspection if needed
    blend_out = os.path.join(TMP_DIR, "r03_unified_cyber_clamshell.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print(f"Saved scene: {blend_out}")
    print("ALL 3 R3 RENDERS COMPLETE!")


if __name__ == "__main__":
    main()
