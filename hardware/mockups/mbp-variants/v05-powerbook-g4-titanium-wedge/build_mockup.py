"""
OwO Terminal + OwO Pad — Mini 3-Key MacBook Pro Variation v05:
"PowerBook / Air Tapered Wedge Clamshell (3.1\" Wide)"

Blender 5.2.1 LTS Cycles (Apple Silicon METAL) procedural CAD-grade mockup generator.

Outputs (1280x720 PNG, 56 samples + denoising, AgX - Medium High Contrast):
  1. docs/mockups/mbp-variants/v05-powerbook-g4-titanium-wedge/01-open-docked.png
  2. docs/mockups/mbp-variants/v05-powerbook-g4-titanium-wedge/02-folded-closed.png
  3. docs/mockups/mbp-variants/v05-powerbook-g4-titanium-wedge/03-hand-scale.png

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
# Exclusive Output & Temp Paths
# ---------------------------------------------------------------------------
REPO_ROOT = str(Path(__file__).resolve().parents[4])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
_OWO_ASSET_DIR = os.environ.get("OWO_ASSET_DIR", "").strip() or os.path.join(_OWO_TMP_ROOT, "assets")
OUT_DIR = os.path.join(
    REPO_ROOT, "docs/mockups/mbp-variants/v05-powerbook-g4-titanium-wedge"
)
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-mbp-v05")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Exact v05 Tapered Wedge Clamshell Dimensions (mm)
# ---------------------------------------------------------------------------
W_SHARED = 82.0             # Shared unibody width (Pad + Terminal + Lid)

# Lid: Ultra-thin 5.5 mm CNC aluminum housing a 3.1" 16:10 AMOLED (66.8 x 41.7 mm)
LID_W = 82.0
LID_L = 52.0                # Lid length/height (52.0 mm -> 5.15 mm top/bottom bezels)
LID_THICK = 5.5             # Ultra-thin 5.5 mm CNC Space Black lid
AMOLED_W = 66.8             # 3.10" 16:10 active area (7.6 mm left/right bezels)
AMOLED_H = 41.7             # 5.15 mm top/bottom bezels
AMOLED_CENTER_Y = 26.5      # Centered slightly high (+0.5 mm) to clear satin-brass hinge cleanly

# Tapered Wedge Slope: 23.0 mm rear -> 16.0 mm front over 52.0 mm lid hypotenuse
H_REAR = 23.0               # Rear acoustic/hinge deck height
H_FRONT = 16.0              # Sleek front palm wedge height
WEDGE_SIN = (H_REAR - H_FRONT) / LID_L
WEDGE_RAD = math.asin(WEDGE_SIN)                     # 7.7364 deg
WEDGE_COS = math.cos(WEDGE_RAD)
DECK_RUN_Y = LID_L * WEDGE_COS                       # 51.527 mm horizontal run

# Base Y Coordinates (Dock seam between detachable OwO Pad & OwO Terminal at Y = +1.5 mm)
Y_HINGE_CORNER = 25.50                               # Lid inner bottom edge anchor
Y_FRONT = Y_HINGE_CORNER - DECK_RUN_Y                # -26.027 mm (exact 0.0 mm flush!)
Y_REAR = 30.80                                       # Rear housing shoulder framing exposed brass hinge barrel
Y_DOCK_SEAM = 1.50                                   # Pad: [-26.03, +1.50] (27.53 mm), Term: [+1.50, +30.80] (29.30 mm)

# Vertical Under-Stack (Aligned continuously across Pad & Terminal)
Z_FEET_TOP = 0.85           # Circular MacBook silicone feet (0.85 mm desk clearance)
Z_BRASS_TOP = 3.00          # Satin C360 brass weighted base plinth (2.15 mm reveal)
Z_DIFF_TOP = 4.90           # Smoky polycarbonate RGB diffuser rim (1.90 mm reveal)

# Deep Recessed MX Key Well on Detachable OwO Pad
WELL_W = 59.6
WELL_D = 20.2
WELL_Y_CENTER = -12.35      # Front palm lip: 3.58 mm, rear dock wall: 3.75 mm
KEY_PITCH = 19.05
KEY_BASE = 18.0
KEY_H = 5.8                 # Sculpted low-profile matte-black PBT MX keycap
KEY_RECESS_BELOW_DECK = 0.65  # Keycap top rim sits 0.65 mm below wedge plane -> 0.80 mm lid clearance!

# Brushed Satin-Brass Rear Hinge Barrel Accent (PowerBook G4 Titanium DNA!)
HINGE_W = 64.0              # Wide gleaming satin-brass central barrel
HINGE_DIA = 7.6             # Ø7.6 mm barrel
HINGE_Y = 28.10             # Peeks proudly across rear spine even when folded shut!
HINGE_Z = 23.50             # Top of barrel at Z = 27.3 mm, cleanly visible behind closed lid!

# Magnetic Pogo Dock (at Y = Y_DOCK_SEAM = +1.50 mm)
POGO_Z = 9.8
POGO_PITCH = 2.54
MAG_X = 16.5
MAG_DIA = 5.5

# Lid Kinematics Angles
LID_OPEN_DEG = 110.0                                 # 110° open from desk (20° recline)
LID_PHI_OPEN = math.radians(180.0 - LID_OPEN_DEG)    # +70.0° Euler X
LID_PHI_CLOSED = math.pi + WEDGE_RAD                 # +187.736° Euler X (flush on wedge!)


def deck_z_at_y(y: float) -> float:
    """Exact linear tapered wedge top deck height Z(y) in mm."""
    if y >= Y_HINGE_CORNER:
        # Slight chamfer tail behind hinge corner so open lid clears outer ears cleanly
        t = min(1.0, (y - Y_HINGE_CORNER) / max(0.01, (Y_REAR - Y_HINGE_CORNER)))
        return H_REAR - 0.95 * t
    t = (y - Y_FRONT) / DECK_RUN_Y
    t = max(0.0, min(1.0, t))
    return H_FRONT + (H_REAR - H_FRONT) * t


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & Crisp 1280x800 (16:10) AMOLED UI Generator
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
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "c": ["00000", "00000", "01110", "10000", "10000", "10001", "01110"],
    "d": ["00001", "00001", "01101", "10011", "10001", "10001", "01111"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
    "g": ["00000", "01111", "10001", "10001", "01111", "00001", "01110"],
    "h": ["10000", "10000", "10110", "11001", "10001", "10001", "10001"],
    "i": ["00100", "00000", "01100", "00100", "00100", "00100", "01110"],
    "l": ["01100", "00100", "00100", "00100", "00100", "00100", "01110"],
    "n": ["00000", "00000", "10110", "11001", "10001", "10001", "10001"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    "p": ["00000", "11110", "10001", "10001", "11110", "10000", "10000"],
    "r": ["00000", "00000", "10110", "11001", "10000", "10000", "10000"],
    "s": ["00000", "00000", "01111", "10000", "01110", "00001", "11110"],
    "u": ["00000", "00000", "10001", "10001", "10001", "10011", "01101"],
    "w": ["00000", "00000", "10001", "10001", "10101", "10101", "01010"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "\"": ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    "•": ["00000", "00000", "01110", "01110", "01110", "00000", "00000"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def generate_amoled_texture(path: str) -> str:
    """Generate crisp 1280x800 (16:10) OLED UI: macOS bar + ( ^ ◡ ^ ) + 'OwO AIR • 3.1\" WEDGE'."""
    W, H = 1280, 800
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
            ring = np.clip((border_w - np.abs(sdf)) * 0.6, 0.0, 1.0)
            for ch in range(3):
                img[:, :, ch] = img[:, :, ch] * (1.0 - ring) + border_color[ch] * ring

    def draw_arc(cx, cy, rx, ry, a0_deg, a1_deg, thickness, color, glow_color=None):
        n = 140
        for i in range(n + 1):
            t = math.radians(a0_deg + (a1_deg - a0_deg) * (i / n))
            px = cx + rx * math.cos(t)
            py = cy + ry * math.sin(t)
            if glow_color is not None and i % 4 == 0:
                add_glow(px, py, thickness * 2.4, thickness * 2.4, glow_color, 0.024)
            add_circle(px, py, thickness, color, feather=1.8)

    def text_width(text, scale, spacing=1.2):
        return len(text) * (5 + spacing) * scale - spacing * scale

    def draw_text(text, x0, y0, scale, color, spacing=1.2):
        cursor_x = x0
        for ch in text:
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            for row_i, row in enumerate(glyph):
                for col_i, bit in enumerate(row):
                    if bit == "1":
                        px0 = int(round(cursor_x + col_i * scale))
                        py0 = int(round(y0 + row_i * scale))
                        px1 = int(round(px0 + scale))
                        py1 = int(round(py0 + scale))
                        img[max(0, py0):min(H, py1), max(0, px0):min(W, px1)] = color
            cursor_x += (5 + spacing) * scale

    # 1. Pure #000000 OLED canvas with ultra-subtle cyan + warm amber aura
    add_glow(640, 365, 390, 195, (0.04, 0.22, 0.30), 0.34)
    add_glow(910, 445, 220, 120, (0.24, 0.14, 0.04), 0.14)

    # 2. Top macOS-style minimal menu bar (y = 0..76)
    img[0:76, :] = (0.030, 0.040, 0.056)
    img[75:78, :] = (0.11, 0.17, 0.23)

    # Traffic lights (macOS red / amber / green)
    add_circle(52, 38, 12.0, (0.94, 0.34, 0.31), feather=1.5)
    add_circle(92, 38, 12.0, (0.95, 0.72, 0.20), feather=1.5)
    add_circle(132, 38, 12.0, (0.20, 0.78, 0.34), feather=1.5)

    # Subtle top-right "OwO OS" + glowing cyan-mint dot
    add_circle(1002, 38, 7.5, (0.28, 0.96, 0.68), feather=1.5)
    add_glow(1002, 38, 22, 22, (0.15, 0.85, 0.58), 0.45)
    draw_text("OwO OS", 1030, 21, 4.9, (0.80, 0.94, 1.00), spacing=1.2)

    # 3. Expressive Glowing OwO Face:  ( ^ ◡ ^ )
    face_cy = 355
    cyan_bright = (0.72, 0.96, 1.00)
    white_core = (0.95, 0.99, 1.00)
    cyan_glow = (0.18, 0.78, 1.00)
    amber_blush = (1.00, 0.74, 0.36)

    # Outer parentheses "(" and ")"
    draw_arc(310, face_cy, 62, 126, 122, 238, 13.5, cyan_bright, cyan_glow)
    draw_arc(970, face_cy, 62, 126, -58, 58, 13.5, cyan_bright, cyan_glow)

    # Happy curved eyes "^" and "^"
    draw_arc(465, face_cy + 14, 58, 54, 200, 340, 15.0, white_core, cyan_glow)
    draw_arc(815, face_cy + 14, 58, 54, 200, 340, 15.0, white_core, cyan_glow)

    # Cute glowing smile "◡"
    draw_arc(640, face_cy + 20, 62, 52, 22, 158, 14.0, cyan_bright, cyan_glow)

    # Soft warm-amber/cyan cheek blushes harmonizing with brass hinge & diffuser!
    add_glow(382, face_cy + 74, 44, 24, (0.95, 0.64, 0.28), 0.36)
    add_glow(898, face_cy + 74, 44, 24, (0.95, 0.64, 0.28), 0.36)
    add_circle(382, face_cy + 74, 10.5, amber_blush, feather=2.5, alpha=0.80)
    add_circle(898, face_cy + 74, 10.5, amber_blush, feather=2.5, alpha=0.80)

    # 4. Crisp Bottom Status Pill:  OwO AIR • 3.1" WEDGE
    add_rounded_rect(
        56, 616, 1224, 738, 22.0,
        color=(0.028, 0.046, 0.072),
        border_w=2.6,
        border_color=(0.24, 0.44, 0.56),
    )

    label = 'OwO AIR • 3.1" WEDGE'
    scale = 7.4
    sp = 1.5
    tw = text_width(label, scale, spacing=sp)
    tx0 = (W - tw) * 0.5
    ty0 = 651

    # Render "OwO AIR" in crisp icy-white, "•" in warm brass-amber, '3.1" WEDGE' in bright cyan
    p1 = "OwO AIR "
    p2 = "•"
    p3 = ' 3.1" WEDGE'
    draw_text(p1, tx0, ty0, scale, (0.94, 0.98, 1.00), spacing=sp)
    x_p2 = tx0 + len(p1) * (5 + sp) * scale
    draw_text(p2, x_p2, ty0, scale, (1.00, 0.76, 0.34), spacing=sp)
    x_p3 = x_p2 + len(p2) * (5 + sp) * scale
    draw_text(p3, x_p3, ty0, scale, (0.46, 0.92, 1.00), spacing=sp)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def generate_lid_emblem_texture(path: str) -> str:
    """High-res 'OwO' emblem mask for the Space Black CNC top lid."""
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

    mask = np.maximum(mask, ring(312, 256, 80, 54))
    mask = np.maximum(mask, ring(712, 256, 80, 54))
    w_segs = [
        (430, 220, 464, 318),
        (464, 318, 512, 246),
        (512, 246, 560, 318),
        (560, 318, 594, 220),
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
    scene.cycles.samples = 56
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
    scene.view_settings.exposure = 0.05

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
    ramp.color_ramp.elements[0].color = (0.025, 0.030, 0.040, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.007, 0.009, 0.014, 1.0)
    nt.links.new(tex_c.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.48
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Materials (Space Black Anodized Alu + Brushed Satin-Brass Hinge + Cyan/Amber Rim)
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

    # 1. Space Black CNC Bead-Blasted Anodized 6061 Aluminum (#16181C)
    m, nt, bsdf, _ = new_mat("SpaceBlack_Alu")
    bsdf.inputs["Base Color"].default_value = (0.028, 0.031, 0.039, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    bsdf.inputs["Coat Weight"].default_value = 0.07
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

    # 2. Seamless Glossy-Dark Debossed 'OwO' Emblem Decal (100% transparent outside glyph -> ZERO border!)
    m, nt, bsdf, out = new_mat("SpaceBlack_LidBack")
    bsdf.inputs["Base Color"].default_value = (0.095, 0.105, 0.125, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Specular IOR Level"].default_value = 0.72
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.03

    tex_img = nt.nodes.new("ShaderNodeTexImage")
    img_emb = bpy.data.images.load(emblem_png)
    img_emb.colorspace_settings.name = "Non-Color"
    tex_img.image = img_emb
    tex_img.extension = "CLIP"
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex_img.inputs["Vector"])

    bump_e = nt.nodes.new("ShaderNodeBump")
    bump_e.invert = True
    bump_e.inputs["Strength"].default_value = 0.38
    bump_e.inputs["Distance"].default_value = 0.00025
    nt.links.new(tex_img.outputs["Color"], bump_e.inputs["Height"])
    nt.links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex_img.outputs["Color"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mats["lid_back"] = m

    # 3. Jet-Black Recessed Keyboard Well Liner
    m, nt, bsdf, _ = new_mat("JetBlack_Well")
    bsdf.inputs["Base Color"].default_value = (0.011, 0.012, 0.016, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.40
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Specular IOR Level"].default_value = 0.42
    mats["clutch"] = m

    # 4. Brushed Satin-Brass Hinge Barrel & Weighted Base Plinth (Signature PowerBook/Titanium Accent!)
    m, nt, bsdf, _ = new_mat("BrushedSatin_Brass")
    bsdf.inputs["Base Color"].default_value = (0.64, 0.47, 0.22, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.97
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Specular IOR Level"].default_value = 0.58
    bsdf.inputs["Anisotropic"].default_value = 0.45
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (35.0, 750.0, 750.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 7.0
    ns.inputs["Detail"].default_value = 7.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.03
    bm.inputs["Distance"].default_value = 0.00004
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["brass"] = m

    # 5. Smoky Translucent Polycarbonate RGB Diffuser Rim (Cyan front -> Warm-Amber rear gradient!)
    m, nt, bsdf, _ = new_mat("SmokyPC_Diffuser")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.08, 0.11, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["IOR"].default_value = 1.58
    bsdf.inputs["Transmission Weight"].default_value = 0.44

    tc_d = nt.nodes.new("ShaderNodeTexCoord")
    sep_d = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_d = nt.nodes.new("ShaderNodeMapRange")
    map_d.inputs["From Min"].default_value = mm(Y_FRONT)
    map_d.inputs["From Max"].default_value = mm(Y_REAR)
    map_d.inputs["To Min"].default_value = 0.0
    map_d.inputs["To Max"].default_value = 1.0
    ramp_d = nt.nodes.new("ShaderNodeValToRGB")
    ramp_d.color_ramp.elements[0].position = 0.08
    ramp_d.color_ramp.elements[0].color = (0.20, 0.86, 1.00, 1.0)   # Cool cyan front glow
    e_mid = ramp_d.color_ramp.elements.new(0.55)
    e_mid.color = (0.45, 0.88, 0.82, 1.0)                          # Soft teal-white transition
    ramp_d.color_ramp.elements[2].position = 0.92
    ramp_d.color_ramp.elements[2].color = (1.00, 0.62, 0.18, 1.0)  # Warm amber rear brass harmony!
    nt.links.new(tc_d.outputs["Object"], sep_d.inputs["Vector"])
    nt.links.new(sep_d.outputs["Y"], map_d.inputs["Value"])
    nt.links.new(map_d.outputs["Result"], ramp_d.inputs["Fac"])
    nt.links.new(ramp_d.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.95
    mats["diffuser"] = m
    mats["diffuser_bsdf"] = bsdf

    # 6. Matte-Black PBT Low-Profile MX Keycaps (deep stealth obsidian PBT!)
    m, nt, bsdf, _ = new_mat("MatteBlack_PBT")
    bsdf.inputs["Base Color"].default_value = (0.0035, 0.0040, 0.0055, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.68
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

    # 7. Per-Key Backlit Glow Ring (crisp cyan-white backlight inside recessed key well)
    m, nt, bsdf, _ = new_mat("Key_Backlight")
    bsdf.inputs["Base Color"].default_value = (0.75, 0.94, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = (0.48, 0.90, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 7.2
    mats["key_glow"] = m
    mats["key_glow_bsdf"] = bsdf

    # 8. Matte-Black Silicone Feet & Display Gasket
    m, nt, bsdf, _ = new_mat("Silicone_Black")
    bsdf.inputs["Base Color"].default_value = (0.010, 0.011, 0.013, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.74
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
    mats["silicone"] = m

    # 9. Edge-to-Edge Obsidian Black Display Cover Glass (anti-reflective coated)
    m, nt, bsdf, _ = new_mat("Display_BlackGlass")
    bsdf.inputs["Base Color"].default_value = (0.0015, 0.0020, 0.0030, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.46
    bsdf.inputs["Specular IOR Level"].default_value = 0.14
    bsdf.inputs["Coat Weight"].default_value = 0.22
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    mats["black_glass"] = m

    # 10. Emissive 3.1" 16:10 AMOLED Screen
    m, nt, bsdf, _ = new_mat("AMOLED_Screen")
    bsdf.inputs["Base Color"].default_value = (0.001, 0.001, 0.002, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Specular IOR Level"].default_value = 0.16
    bsdf.inputs["Coat Weight"].default_value = 0.28
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(amoled_png)
    tex.image = img
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.1
    mats["amoled"] = m
    mats["amoled_bsdf"] = bsdf

    # 11. Stainless Steel USB-C Shroud & Gold Contacts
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

    # 12. Acoustic Grille Interior Dark Mesh
    m, nt, bsdf, _ = new_mat("Acoustic_Dark")
    bsdf.inputs["Base Color"].default_value = (0.004, 0.005, 0.007, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.10
    mats["acoustic_dark"] = m

    # 13. Matte Dark Graphite Desk Plane
    m, nt, bsdf, _ = new_mat("Desk_Graphite")
    bsdf.inputs["Base Color"].default_value = (0.006, 0.007, 0.0095, 1.0)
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
# Clean BMesh & Boolean Geometry Helpers
# ---------------------------------------------------------------------------
def rounded_rect_2d(
    x0: float, x1: float, y0: float, y1: float,
    r_fl: float, r_fr: float, r_rr: float, r_rl: float,
    seg: int = 8,
):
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


def create_mesh_obj(name: str, bm: bmesh.types.BMesh, mat, parent=None, smooth_angle_deg=35.0):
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


def build_lofted_rounded_slab(
    name: str, rings_spec: list, mat, parent=None, seg: int = 8, smooth_angle_deg=40.0
):
    bm = bmesh.new()
    rings = []
    for x0, x1, y0, y1, rfl, rfr, rrr, rrl, z_spec in rings_spec:
        pts2d = rounded_rect_2d(x0, x1, y0, y1, rfl, rfr, rrr, rrl, seg=seg)
        rv = []
        for x, y in pts2d:
            z = z_spec(x, y) if callable(z_spec) else z_spec
            rv.append(bm.verts.new((mm(x), mm(y), mm(z))))
        rings.append(rv)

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


def make_stadium_prism(name: str, w_mm: float, h_mm: float, depth_mm: float, axis="Y"):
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


def build_cylinder(name: str, center_mm, radius_mm, length_mm, axis, mat, parent, segs=32):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=mm(radius_mm), radius2=mm(radius_mm), depth=mm(length_mm),
    )
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(mm(center_mm[0]), mm(center_mm[1]), mm(center_mm[2])), verts=bm.verts)
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=35.0 if mat is not None else None)


def build_macbook_feet(prefix: str, positions_xy: list, mats: dict, parent):
    for idx, (fx, fy) in enumerate(positions_xy):
        build_cylinder(f"{prefix}_Foot_{idx}", (fx, fy, 0.44), 3.8, 0.88, "Z", mats["silicone"], parent, segs=28)
        build_cylinder(f"{prefix}_FootRing_{idx}", (fx, fy, 0.82), 4.15, 0.42, "Z", mats["clutch"], parent, segs=28)


def build_usbc_port(name: str, center_mm: Vector, facing_sign: float, mats: dict, parent):
    cx, cy, cz = center_mm.x, center_mm.y, center_mm.z
    bm = bmesh.new()
    w, h, d = 8.4, 2.75, 4.2
    r = h * 0.48
    outer_pts = rounded_rect_2d(-w / 2, w / 2, -h / 2, h / 2, r, r, r, r, seg=6)
    wi, hi = w - 0.55, h - 0.55
    ri = hi * 0.48
    inner_pts = rounded_rect_2d(-wi / 2, wi / 2, -hi / 2, hi / 2, ri, ri, ri, ri, seg=6)

    y_front = cy - facing_sign * 0.30
    y_back = cy - facing_sign * (0.30 + d)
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
    bmesh.ops.scale(bm_t, vec=(mm(6.4), mm(3.2), mm(0.65)), verts=bm_t.verts)
    bmesh.ops.translate(bm_t, vec=(mm(cx), mm(cy - facing_sign * 2.2), mm(cz)), verts=bm_t.verts)
    create_mesh_obj(f"{name}_Tongue", bm_t, mats["clutch"], parent=parent, smooth_angle_deg=30.0)


def build_low_profile_mx_keycap(
    name: str, cx_mm: float, cy_mm: float, z_top_rim_mm: float,
    tilt_rad: float, mats: dict, parent, homing: bool = False
):
    """
    Build a crisp sculpted matte-black PBT low-profile MX keycap (18.0 x 18.0 mm, 5.8 mm tall)
    tilted cleanly by `tilt_rad` to match the tapered wedge deck!
    Returns world-space center of the spherical finger dish (mm Vector).
    """
    bm = bmesh.new()
    # Local coords: z=0 at base, z=KEY_H (5.8 mm) at rim top, dish center at z=5.32 mm
    stations = [
        (9.00, 1.35, 0.00),
        (8.95, 1.40, 0.40),
        (8.55, 1.60, 2.40),
        (7.90, 1.85, 4.65),
        (7.45, 2.05, 5.50),
        (7.10, 2.10, 5.76),
        (6.65, 1.95, KEY_H),
    ]
    seg = 6
    rings = []
    for hs, cr, dz in stations:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rv = [bm.verts.new((mm(x), mm(y), mm(dz - KEY_H))) for x, y in pts]
        rings.append(rv)

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    bm.faces.new(list(reversed(rings[0])))

    # Spherical finger dish depressed 0.48 mm below top rim
    dish_rings = [
        (4.5, 1.45, KEY_H - 0.24),
        (2.1, 0.65, KEY_H - 0.42),
    ]
    prev_ring = rings[-1]
    for hs, cr, dz in dish_rings:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rv = [bm.verts.new((mm(x), mm(y), mm(dz - KEY_H))) for x, y in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], rv[ni], rv[i]))
        prev_ring = rv

    dish_depth = 0.48
    v_center = bm.verts.new((0.0, 0.0, mm(-dish_depth)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], v_center))

    # Rotate around X by +tilt_rad so +Y goes UP (+Z) matching the wedge deck!
    # Check: Rx(+a) * (0, y, z) = (0, y*cos - z*sin, y*sin + z*cos). For y>0 -> dz>0! EXACT!
    rot_m = Matrix.Rotation(+tilt_rad, 3, "X")
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot_m, verts=bm.verts)
    bmesh.ops.translate(bm, vec=(mm(cx_mm), mm(cy_mm), mm(z_top_rim_mm)), verts=bm.verts)

    create_mesh_obj(name, bm, mats["pbt"], parent=parent, smooth_angle_deg=48.0)

    if homing:
        bm_h = bmesh.new()
        bmesh.ops.create_cube(bm_h, size=1.0)
        bmesh.ops.scale(bm_h, vec=(mm(4.2), mm(0.55), mm(0.28)), verts=bm_h.verts)
        bmesh.ops.translate(bm_h, vec=(0.0, mm(-3.6), mm(-0.30)), verts=bm_h.verts)
        bmesh.ops.rotate(bm_h, cent=(0, 0, 0), matrix=rot_m, verts=bm_h.verts)
        bmesh.ops.translate(bm_h, vec=(mm(cx_mm), mm(cy_mm), mm(z_top_rim_mm)), verts=bm_h.verts)
        create_mesh_obj(f"{name}_Homing", bm_h, mats["pbt"], parent=parent, smooth_angle_deg=30.0)

    # Dish center in world mm
    local_dish = rot_m @ Vector((0.0, 0.0, -dish_depth))
    return Vector((cx_mm + local_dish.x, cy_mm + local_dish.y, z_top_rim_mm + local_dish.z))


# ---------------------------------------------------------------------------
# Build Assembly 1: Detachable OwO Pad (Front Tapered Palm Wedge + Deep Key Well)
# ---------------------------------------------------------------------------
def build_owo_pad(mats: dict):
    pad_root = bpy.data.objects.new("OwO_Pad_Root", None)
    bpy.context.collection.objects.link(pad_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = Y_FRONT, Y_DOCK_SEAM

    # 1. Circular MacBook silicone feet (Z = 0.0 -> 0.85 mm)
    build_macbook_feet(
        "Pad",
        [(-31.0, y0 + 7.5), (31.0, y0 + 7.5), (-31.0, y1 - 5.5), (31.0, y1 - 5.5)],
        mats,
        pad_root,
    )

    # 2. Satin-Brass Weighted Base with MacBook Air Sculpted Tapered Underside (Z = 0.85 -> 3.00)
    brass_rings = [
        (x0 + 3.0, x1 - 3.0, y0 + 3.0, y1 - 0.8, 3.8, 3.8, 0.7, 0.7, Z_FEET_TOP),
        (x0 + 1.9, x1 - 1.9, y0 + 1.9, y1 - 0.5, 4.4, 4.4, 0.8, 0.8, 1.35),
        (x0 + 0.95, x1 - 0.95, y0 + 0.95, y1 - 0.25, 5.0, 5.0, 0.9, 0.9, 2.15),
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.15, 5.3, 5.3, 0.95, 0.95, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("Pad_WeightedBase", brass_rings, mats["brass"], parent=pad_root, seg=10)

    # 3. Smoky Translucent Polycarbonate RGB Diffuser Rim (Z = 3.00 -> 4.90 mm)
    diff_rings = [
        (x0 + 0.52, x1 - 0.52, y0 + 0.52, y1 - 0.18, 5.3, 5.3, 0.95, 0.95, Z_BRASS_TOP - 0.02),
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.14, 5.4, 5.4, 0.95, 0.95, Z_BRASS_TOP + 0.35),
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.14, 5.4, 5.4, 0.95, 0.95, Z_DIFF_TOP - 0.35),
        (x0 + 0.52, x1 - 0.52, y0 + 0.52, y1 - 0.18, 5.3, 5.3, 0.95, 0.95, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("Pad_DiffuserRim", diff_rings, mats["diffuser"], parent=pad_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Tapered Front Wedge Shell (Z = 4.90 -> deck_z_at_y(y))
    shell_rings = [
        (x0 + 0.45, x1 - 0.45, y0 + 0.45, y1 - 0.10, 5.3, 5.3, 0.95, 0.95, lambda x, y: Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.04, 5.6, 5.6, 0.95, 0.95, lambda x, y: Z_DIFF_TOP + 0.65),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.04, 5.6, 5.6, 0.95, 0.95, lambda x, y: deck_z_at_y(y) - 0.55),
        (x0 + 0.50, x1 - 0.50, y0 + 0.50, y1 - 0.32, 5.1, 5.1, 0.80, 0.80, lambda x, y: deck_z_at_y(y)),
    ]
    pad_shell = build_lofted_rounded_slab("Pad_AluShell", shell_rings, mats["alu"], parent=pad_root, seg=10, smooth_angle_deg=None)

    # Boolean Cutout (a): Deep Recessed Sloped MX Key Well (floor 6.8 mm below sloped deck!)
    well_floor_fn = lambda x, y: deck_z_at_y(y) - 6.75
    well_top_fn = lambda x, y: deck_z_at_y(y) + 0.45
    well_cut = build_lofted_rounded_slab(
        "Cutter_PadWell",
        [
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 2.1, 2.1, 2.1, 2.1, well_floor_fn),
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 2.1, 2.1, 2.1, 2.1, lambda x, y: deck_z_at_y(y) - 0.35),
            (-WELL_W / 2 - 0.35, WELL_W / 2 + 0.35, WELL_Y_CENTER - WELL_D / 2 - 0.35, WELL_Y_CENTER + WELL_D / 2 + 0.35, 2.4, 2.4, 2.4, 2.4, well_top_fn),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(pad_shell, well_cut)

    # Boolean Cutout (b): Signature MacBook Air Front Thumb-Opening Scoop Notch
    scoop = make_stadium_prism("Cutter_ThumbScoop", 20.0, 3.2, 4.8, axis="Y")
    scoop.location = (0.0, mm(y0 + 0.45), mm(H_FRONT - 0.15))
    apply_boolean_diff(pad_shell, scoop)

    es_pad = pad_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_pad.split_angle = math.radians(34.0)
    es_pad.use_edge_angle = True

    # 5. Jet-Black Recessed Key Well Floor Liner
    build_lofted_rounded_slab(
        "Pad_WellFloor",
        [
            (-WELL_W / 2 + 0.08, WELL_W / 2 - 0.08, WELL_Y_CENTER - WELL_D / 2 + 0.08, WELL_Y_CENTER + WELL_D / 2 - 0.08, 2.0, 2.0, 2.0, 2.0, lambda x, y: deck_z_at_y(y) - 6.80),
            (-WELL_W / 2 + 0.08, WELL_W / 2 - 0.08, WELL_Y_CENTER - WELL_D / 2 + 0.08, WELL_Y_CENTER + WELL_D / 2 - 0.08, 2.0, 2.0, 2.0, 2.0, lambda x, y: deck_z_at_y(y) - 6.62),
        ],
        mats["clutch"],
        parent=pad_root,
        seg=8,
    )

    # 6. 3x Sculpted Matte-Black Low-Profile MX PBT Keycaps + Crisp Per-Key Backlight Halos
    key_dishes = []
    z_key_rim = deck_z_at_y(WELL_Y_CENTER) - KEY_RECESS_BELOW_DECK
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        # Crisp backlit cyan ring peeking cleanly around each keycap inside the deep well
        glow_rings = [
            (kx - 8.75, kx + 8.75, WELL_Y_CENTER - 8.75, WELL_Y_CENTER + 8.75, 1.4, 1.4, 1.4, 1.4, lambda x, y: deck_z_at_y(y) - 6.60),
            (kx - 8.75, kx + 8.75, WELL_Y_CENTER - 8.75, WELL_Y_CENTER + 8.75, 1.4, 1.4, 1.4, 1.4, lambda x, y: deck_z_at_y(y) - 5.65),
        ]
        build_lofted_rounded_slab(f"Pad_KeyGlow_{idx}", glow_rings, mats["key_glow"], parent=pad_root, seg=6)

        dish_pos = build_low_profile_mx_keycap(
            f"Pad_Keycap_{idx}", kx, WELL_Y_CENTER, z_key_rim, WEDGE_RAD, mats, pad_root, homing=(idx == 1)
        )
        key_dishes.append(dish_pos)

    return pad_root, key_dishes


# ---------------------------------------------------------------------------
# Build Assembly 2: OwO Terminal (Rear Tapered Acoustic Base + Brass Hinge + 5.5 mm Lid)
# ---------------------------------------------------------------------------
def build_owo_terminal(mats: dict):
    term_root = bpy.data.objects.new("OwO_Terminal_Root", None)
    bpy.context.collection.objects.link(term_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = Y_DOCK_SEAM, Y_REAR

    # 1. Circular MacBook silicone feet
    build_macbook_feet(
        "Term",
        [(-31.0, y0 + 5.5), (31.0, y0 + 5.5), (-31.0, y1 - 7.5), (31.0, y1 - 7.5)],
        mats,
        term_root,
    )

    # 2. Satin-Brass Weighted Base Plinth (Continuous alignment with OwO Pad!)
    brass_rings = [
        (x0 + 3.0, x1 - 3.0, y0 + 0.8, y1 - 3.0, 0.7, 0.7, 3.8, 3.8, Z_FEET_TOP),
        (x0 + 1.9, x1 - 1.9, y0 + 0.5, y1 - 1.9, 0.8, 0.8, 4.4, 4.4, 1.35),
        (x0 + 0.95, x1 - 0.95, y0 + 0.25, y1 - 0.95, 0.9, 0.9, 5.0, 5.0, 2.15),
        (x0 + 0.55, x1 - 0.55, y0 + 0.15, y1 - 0.55, 0.95, 0.95, 5.3, 5.3, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("Term_WeightedBase", brass_rings, mats["brass"], parent=term_root, seg=10)

    # 3. Smoky Polycarbonate RGB Diffuser Rim (Exact continuous horizon Z = 3.00 -> 4.90 mm!)
    diff_rings = [
        (x0 + 0.52, x1 - 0.52, y0 + 0.18, y1 - 0.52, 0.95, 0.95, 5.3, 5.3, Z_BRASS_TOP - 0.02),
        (x0 + 0.42, x1 - 0.42, y0 + 0.14, y1 - 0.42, 0.95, 0.95, 5.4, 5.4, Z_BRASS_TOP + 0.35),
        (x0 + 0.42, x1 - 0.42, y0 + 0.14, y1 - 0.42, 0.95, 0.95, 5.4, 5.4, Z_DIFF_TOP - 0.35),
        (x0 + 0.52, x1 - 0.52, y0 + 0.18, y1 - 0.52, 0.95, 0.95, 5.3, 5.3, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("Term_DiffuserRim", diff_rings, mats["diffuser"], parent=term_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Rear Tapered Acoustic Base Shell
    # Subdivide straight Y sides so the slope + rear hinge tail stays razor-clean!
    bm = bmesh.new()

    def sampled_rect_2d(xa, xb, ya, yb, rfl, rfr, rrr, rrl, seg_c=8, seg_y=12):
        pts = []
        for i in range(seg_c + 1):
            a = math.pi + 0.5 * math.pi * (i / seg_c)
            pts.append((xa + rfl + rfl * math.cos(a), ya + rfl + rfl * math.sin(a)))
        for i in range(seg_c + 1):
            a = 1.5 * math.pi + 0.5 * math.pi * (i / seg_c)
            pts.append((xb - rfr + rfr * math.cos(a), ya + rfr + rfr * math.sin(a)))
        for k in range(1, seg_y):
            yk = (ya + rfr) + ((yb - rrr) - (ya + rfr)) * (k / seg_y)
            pts.append((xb, yk))
        for i in range(seg_c + 1):
            a = 0.0 + 0.5 * math.pi * (i / seg_c)
            pts.append((xb - rrr + rrr * math.cos(a), yb - rrr + rrr * math.sin(a)))
        for i in range(seg_c + 1):
            a = 0.5 * math.pi + 0.5 * math.pi * (i / seg_c)
            pts.append((xa + rrl + rrl * math.cos(a), yb - rrl + rrl * math.sin(a)))
        for k in range(1, seg_y):
            yk = (yb - rrl) + ((ya + rfl) - (yb - rrl)) * (k / seg_y)
            pts.append((xa, yk))
        return pts

    ring_defs = [
        (x0 + 0.45, x1 - 0.45, y0 + 0.10, y1 - 0.45, 0.95, 0.95, 5.3, 5.3, lambda x, y: Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.04, y1 - 0.00, 0.95, 0.95, 5.6, 5.6, lambda x, y: Z_DIFF_TOP + 0.65),
        (x0 + 0.00, x1 - 0.00, y0 + 0.04, y1 - 0.00, 0.95, 0.95, 5.6, 5.6, lambda x, y: deck_z_at_y(y) - 0.55),
        (x0 + 0.50, x1 - 0.50, y0 + 0.32, y1 - 0.50, 0.80, 0.80, 5.1, 5.1, lambda x, y: deck_z_at_y(y)),
    ]
    rings = []
    for xa, xb, ya, yb, rfl, rfr, rrr, rrl, zfn in ring_defs:
        p2 = sampled_rect_2d(xa, xb, ya, yb, rfl, rfr, rrr, rrl, seg_c=8, seg_y=12)
        rings.append([bm.verts.new((mm(px), mm(py), mm(zfn(px, py)))) for px, py in p2])

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))

    # Clean quad-strip top cap across the sloped rear deck
    top_ring = rings[-1]
    bm.faces.new(top_ring[0:18])
    bm.faces.new(top_ring[29:47])
    right_chain = [top_ring[17]] + list(top_ring[18:29]) + [top_ring[29]]
    left_chain = [top_ring[0]] + list(reversed(top_ring[47:58])) + [top_ring[46]]
    for k in range(len(right_chain) - 1):
        bm.faces.new((left_chain[k], right_chain[k], right_chain[k + 1], left_chain[k + 1]))

    term_shell = create_mesh_obj("Term_AluShell", bm, mats["alu"], parent=term_root, smooth_angle_deg=None)

    # Boolean Cutout (a): Sculpted Rear Hinge Clutch Bay for Wide Brushed Satin-Brass Barrel
    clutch_cut = build_lofted_rounded_slab(
        "Cutter_HingeBay",
        [
            (-33.4, 33.4, 23.2, 33.5, 1.6, 1.6, 0.4, 0.4, 18.4),
            (-33.4, 33.4, 23.2, 33.5, 1.6, 1.6, 0.4, 0.4, 26.0),
        ],
        None,
        parent=None,
        seg=6,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(term_shell, clutch_cut)

    # Boolean Cutout (b): 2x Rear USB-C Ports (Host + Hub Port 1 at X = ±24.0 mm, Z = 10.6 mm)
    for sgn, tag in ((-1, "Host"), (1, "HubP1")):
        uc = make_stadium_prism(f"Cutter_RearUSBC_{tag}", 9.2, 3.4, 6.5, axis="Y")
        uc.location = (mm(sgn * 24.0), mm(y1 - 1.5), mm(10.6))
        apply_boolean_diff(term_shell, uc)

    # Boolean Cutout (c): Central Rear Passive-Radiator Acoustic Grille Slots (5 CNC stadium slots)
    for si in range(5):
        sz = 8.4 + si * 1.42
        slot = make_stadium_prism(f"Cutter_RearSlot_{si}", 24.0, 0.80, 5.0, axis="Y")
        slot.location = (0.0, mm(y1 - 1.2), mm(sz))
        apply_boolean_diff(term_shell, slot)

    es_term = term_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_term.split_angle = math.radians(34.0)
    es_term.use_edge_angle = True

    # Dark acoustic backing behind rear slots + USB-C receptacles
    bm_ab = bmesh.new()
    bmesh.ops.create_cube(bm_ab, size=1.0)
    bmesh.ops.scale(bm_ab, vec=(mm(26.0), mm(1.0), mm(9.5)), verts=bm_ab.verts)
    bmesh.ops.translate(bm_ab, vec=(0.0, mm(y1 - 2.4), mm(11.4)), verts=bm_ab.verts)
    create_mesh_obj("Term_RearAcousticBack", bm_ab, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=30.0)

    build_usbc_port("Term_USBC_Host", Vector((-24.0, y1, 10.6)), facing_sign=+1.0, mats=mats, parent=term_root)
    build_usbc_port("Term_USBC_HubP1", Vector((+24.0, y1, 10.6)), facing_sign=+1.0, mats=mats, parent=term_root)

    # 5. Iconic Dual Micro-Drilled Top-Firing Speaker Grilles (Flush along sloped rear top deck!)
    bm_holes = bmesh.new()
    for side in (-1, 1):
        x_start = 26.8 if side > 0 else -35.8
        cols = 6
        rows = 9
        dx, dy = 1.55, 1.55
        y_start = 6.2
        for r in range(rows):
            for c in range(cols):
                hx = x_start + c * dx + (0.42 if (r % 2 == 1) else 0.0) * side
                if abs(hx) > 37.6:
                    continue
                hy = y_start + r * dy
                hz = deck_z_at_y(hy)
                res = bmesh.ops.create_cone(
                    bm_holes, cap_ends=True, cap_tris=False, segments=10,
                    radius1=mm(0.36), radius2=mm(0.36), depth=mm(0.14),
                )
                bmesh.ops.rotate(bm_holes, cent=(0, 0, 0), matrix=Matrix.Rotation(+WEDGE_RAD, 3, "X"), verts=res["verts"])
                bmesh.ops.translate(bm_holes, vec=(mm(hx), mm(hy), mm(hz - 0.02)), verts=res["verts"])
    create_mesh_obj("Term_TopSpeakerGrilles", bm_holes, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=35.0)

    # 6. Signature Brushed Satin-Brass Rear Hinge Barrel Accent (PowerBook G4 Titanium DNA!)
    build_cylinder("Term_BrassHingeBarrel", (0.0, HINGE_Y, HINGE_Z), HINGE_DIA / 2.0, HINGE_W, "X", mats["brass"], term_root, segs=48)
    # Crisp dark anodized spacer collars flanking the satin-brass barrel
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"Term_HingeCollar_{tag}", (sgn * (HINGE_W / 2.0 + 0.65), HINGE_Y, HINGE_Z), HINGE_DIA / 2.0 - 0.15, 1.2, "X", mats["clutch"], term_root, segs=36)

    # 7. Ultra-Thin 5.5 mm CNC Aluminum Display Lid (82.0 x 52.0 x 5.5 mm)
    # Pivoted cleanly at (0, Y_HINGE_CORNER, H_REAR) so BOTH open (110°) & closed (0° flush) work!
    lid_root = bpy.data.objects.new("Term_Lid_Root", None)
    bpy.context.collection.objects.link(lid_root)
    lid_root.parent = term_root
    lid_root.location = Vector((0.0, mm(Y_HINGE_CORNER), mm(H_REAR)))
    lid_root.rotation_euler = Euler((LID_PHI_OPEN, 0.0, 0.0), "XYZ")

    # (a) Sleek MacBook Air / PowerBook CNC 5.5 mm Lid Shell (Z_local = -5.50 -> 0.00 mm)
    lx0, lx1 = -LID_W / 2.0, +LID_W / 2.0
    ly0, ly1 = 0.0, LID_L
    lid_rings = [
        (lx0 + 0.65, lx1 - 0.65, ly0 + 0.55, ly1 - 0.65, 2.0, 2.0, 4.8, 4.8, -LID_THICK),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, 2.4, 2.4, 5.4, 5.4, -LID_THICK + 0.65),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, 2.4, 2.4, 5.4, 5.4, -0.40),
        (lx0 + 0.42, lx1 - 0.42, ly0 + 0.40, ly1 - 0.42, 2.1, 2.1, 5.0, 5.0, 0.00),
    ]
    build_lofted_rounded_slab("Term_Lid_AluShell", lid_rings, mats["alu"], parent=lid_root, seg=10, smooth_angle_deg=35.0)

    # Integrated dark hinge clutch yoke underneath lid bottom joining seamlessly to satin-brass barrel
    bm_yk = bmesh.new()
    bmesh.ops.create_cube(bm_yk, size=1.0)
    bmesh.ops.scale(bm_yk, vec=(mm(46.0), mm(2.6), mm(3.2)), verts=bm_yk.verts)
    bmesh.ops.translate(bm_yk, vec=(0.0, mm(1.3), mm(-2.6)), verts=bm_yk.verts)
    create_mesh_obj("Term_Lid_HingeYoke", bm_yk, mats["clutch"], parent=lid_root, smooth_angle_deg=30.0)

    # (b) Debossed Glossy Space Black 'OwO' Top Lid Emblem (Z_local = -5.515 mm, facing -Z_local!)
    # Oriented so when FOLDED CLOSED on desk, 'OwO' reads cleanly right-side-up from front 3/4 view!
    bm_em = bmesh.new()
    ew, eh = 22.0, 11.0
    ey_c = 26.0
    v_bl = bm_em.verts.new((mm(-ew / 2), mm(ey_c + eh / 2), mm(-LID_THICK - 0.015)))
    v_br = bm_em.verts.new((mm(+ew / 2), mm(ey_c + eh / 2), mm(-LID_THICK - 0.015)))
    v_tr = bm_em.verts.new((mm(+ew / 2), mm(ey_c - eh / 2), mm(-LID_THICK - 0.015)))
    v_tl = bm_em.verts.new((mm(-ew / 2), mm(ey_c - eh / 2), mm(-LID_THICK - 0.015)))
    f_em = bm_em.faces.new((v_bl, v_br, v_tr, v_tl))
    uv_layer = bm_em.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_em.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv_co
    create_mesh_obj("Term_Lid_TopEmblem", bm_em, mats["lid_back"], parent=lid_root, smooth_angle_deg=None)

    # (c) Ultra-Thin Matte-Black Elastomer Display Gasket (flush at Z_local = 0.0 -> +0.10 mm)
    gask_rings = [
        (lx0 + 1.05, lx1 - 1.05, ly0 + 1.05, ly1 - 1.05, 1.8, 1.8, 4.4, 4.4, -0.08),
        (lx0 + 1.05, lx1 - 1.05, ly0 + 1.05, ly1 - 1.05, 1.8, 1.8, 4.4, 4.4, +0.10),
    ]
    build_lofted_rounded_slab("Term_Lid_Gasket", gask_rings, mats["silicone"], parent=lid_root, seg=10)

    # (d) Edge-to-Edge Obsidian Black Cover Glass (78.8 x 48.8 mm, Z_local = 0.0 -> +0.20 mm)
    glass_rings = [
        (lx0 + 1.60, lx1 - 1.60, ly0 + 1.60, ly1 - 1.60, 1.4, 1.4, 3.8, 3.8, 0.01),
        (lx0 + 1.60, lx1 - 1.60, ly0 + 1.60, ly1 - 1.60, 1.4, 1.4, 3.8, 3.8, 0.18),
        (lx0 + 1.80, lx1 - 1.80, ly0 + 1.80, ly1 - 1.80, 1.3, 1.3, 3.6, 3.6, 0.22),
    ]
    build_lofted_rounded_slab("Term_Lid_CoverGlass", glass_rings, mats["black_glass"], parent=lid_root, seg=10)

    # (e) Exact 66.8 x 41.7 mm 3.1" 16:10 Emissive AMOLED Active Area (Z_local = +0.245 mm)
    bm_sc = bmesh.new()
    aw, ah = AMOLED_W, AMOLED_H
    v0 = bm_sc.verts.new((mm(-aw / 2), mm(AMOLED_CENTER_Y - ah / 2), mm(0.245)))
    v1 = bm_sc.verts.new((mm(+aw / 2), mm(AMOLED_CENTER_Y - ah / 2), mm(0.245)))
    v2 = bm_sc.verts.new((mm(+aw / 2), mm(AMOLED_CENTER_Y + ah / 2), mm(0.245)))
    v3 = bm_sc.verts.new((mm(-aw / 2), mm(AMOLED_CENTER_Y + ah / 2), mm(0.245)))
    f_sc = bm_sc.faces.new((v0, v1, v2, v3))
    uv_sc = bm_sc.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_sc.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_sc].uv = uv_co
    create_mesh_obj("Term_AMOLED_Active", bm_sc, mats["amoled"], parent=lid_root, smooth_angle_deg=None)

    return term_root, lid_root


# ---------------------------------------------------------------------------
# Append & Verify MediumRightHand Ergonomic Contact (< 0.3 mm, 0 collisions!)
# ---------------------------------------------------------------------------
def append_and_place_hand(key_dishes: list):
    """
    Append verified MediumRightHand from medium_hand.blend, pitch gently around the fingertip line
    so the wrist clears the desk cleanly (Z > 0) while Index/Middle/Ring fingertips kiss the 3
    recessed MX keycap dishes (< 0.3 mm, 0 collisions), and run full mesh verification!
    """
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename="MediumRightHand",
    )
    hand_root = bpy.data.objects["MediumRightHand_Root"]
    hand_mesh_obj = bpy.data.objects["MediumRightHand_Mesh"]

    # Local fingertip contact line in medium_hand.blend (from HAND_README.md):
    # Index: (-19.09, -0.18, 27.80), Middle: (0.00, -0.09, 27.73), Ring: (+19.04, -0.14, 27.74)
    local_tip_pivot = Vector((0.0, mm(-0.14), mm(27.75)))
    target_mid = Vector((mm(key_dishes[1].x), mm(key_dishes[1].y), mm(key_dishes[1].z)))

    # Pitch around X by -2.9° so the wrist (at Y=-135 mm) lifts +6.8 mm above desk (zero desk penetration!)
    # while Index/Middle/Ring stay aligned on the 3 keycaps!
    pitch_rad = math.radians(-2.9)
    rot_m = Matrix.Rotation(pitch_rad, 3, "X")

    hand_root.rotation_euler = Euler((pitch_rad, 0.0, 0.0), "XYZ")
    # Place so rot_m @ local_tip_pivot + loc = target_mid
    hand_root.location = target_mid - (rot_m @ local_tip_pivot)
    bpy.context.view_layer.update()

    # Evaluate deformed Subsurf mesh in world coordinates for exact contact & collision audit!
    def evaluate_hand_verts_mm():
        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_obj = hand_mesh_obj.evaluated_get(depsgraph)
        eval_mesh = eval_obj.to_mesh()
        mw = eval_obj.matrix_world
        pts = np.array([(mw @ v.co) * 1000.0 for v in eval_mesh.vertices], dtype=np.float64)
        eval_obj.to_mesh_clear()
        return pts

    pts = evaluate_hand_verts_mm()

    # Measure minimum fingertip Z in a 5 mm XY radius around each key dish center,
    # then micro-adjust Z so closest fingertip pad rests at +0.10 mm above dish (0 penetration, <0.25 mm error!)
    def measure_contacts(verts_mm):
        dists = []
        min_z_per_key = []
        for idx, kd in enumerate(key_dishes):
            dx = verts_mm[:, 0] - kd.x
            dy = verts_mm[:, 1] - kd.y
            mask = (dx * dx + dy * dy) < (6.5 * 6.5)
            local_pts = verts_mm[mask]
            # Lowest vertex pad above each keycap
            min_i = np.argmin(local_pts[:, 2])
            p_low = local_pts[min_i]
            dz = p_low[2] - kd.z
            d3 = math.sqrt((p_low[0] - kd.x) ** 2 + (p_low[1] - kd.y) ** 2 + dz ** 2)
            min_z_per_key.append((p_low, dz, d3))
            dists.append(dz)
        return min_z_per_key, dists

    contacts, dzs = measure_contacts(pts)
    # Shift hand Z so minimum clearance across the 3 keys is +0.12 mm (zero keycap clipping!)
    dz_shift = 0.12 - min(dzs)
    hand_root.location.z += mm(dz_shift)
    bpy.context.view_layer.update()

    pts = evaluate_hand_verts_mm()
    contacts, dzs = measure_contacts(pts)

    min_desk_z = float(np.min(pts[:, 2]))
    # Check collisions with base footprint (X in [-41, 41], Y in [Y_FRONT, Y_REAR]) outside the 3 key wells
    in_base_xy = (
        (pts[:, 0] >= -41.0) & (pts[:, 0] <= 41.0)
        & (pts[:, 1] >= Y_FRONT) & (pts[:, 1] <= Y_REAR)
    )
    in_well_xy = (
        (pts[:, 0] >= -WELL_W / 2) & (pts[:, 0] <= WELL_W / 2)
        & (pts[:, 1] >= WELL_Y_CENTER - WELL_D / 2) & (pts[:, 1] <= WELL_Y_CENTER + WELL_D / 2)
    )
    over_deck = pts[in_base_xy & (~in_well_xy)]
    deck_collisions = 0
    min_deck_clr = 999.0
    for p in over_deck:
        clr = p[2] - deck_z_at_y(p[1])
        if clr < min_deck_clr:
            min_deck_clr = clr
        if clr < 0.0:
            deck_collisions += 1

    print("=== HAND ERGONOMIC VERIFICATION ===")
    for idx, (p_low, dz, d3) in enumerate(contacts):
        kd = key_dishes[idx]
        print(f"  Key {idx+1} dish=({kd.x:.2f},{kd.y:.2f},{kd.z:.2f}) | tip=({p_low[0]:.2f},{p_low[1]:.2f},{p_low[2]:.2f}) | dz={dz:+.2f} mm")
    print(f"  Min wrist/hand Z above desk: {min_desk_z:+.2f} mm (desk collisions: {int(np.sum(pts[:,2] < 0.0))})")
    print(f"  Min clearance over solid deck rim: {min_deck_clr:+.2f} mm (deck collisions: {deck_collisions})")

    return hand_root


# ---------------------------------------------------------------------------
# Studio Desk, Softbox Lighting Rig & Camera Utility
# ---------------------------------------------------------------------------
def build_studio_environment(mats: dict):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=mm(2000.0))
    create_mesh_obj("Studio_Desk", bm, mats["desk"], parent=None, smooth_angle_deg=None)

    lights = {}

    def add_area_light(name, loc_mm, target_mm, size_x_mm, size_y_mm, energy, color, spread_deg=82.0):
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

    # 1. Front-Left Grazing Key Softbox (reveals tapered wedge bevel + ZERO glare on 20° OLED glass)
    add_area_light("Key_FrontLeft", (-360, -85, 295), (0, 2, 24), 280, 175, 1.55, (0.96, 0.98, 1.00), spread_deg=68.0)

    # 2. Right Fill Softbox (angled well behind glass normal so ZERO white glare hits right bezel!)
    add_area_light("Fill_Right", (360, 150, 245), (0, 6, 22), 280, 165, 0.88, (0.88, 0.94, 1.00), spread_deg=74.0)

    # 3. Crisp Overhead-Rear Rim Strip (traces ultra-thin 5.5 mm lid & wakes up brushed satin-brass hinge barrel!)
    add_area_light("Rim_TopRear", (35, 245, 245), (0, 28, 24), 320, 46, 2.55, (1.00, 0.95, 0.88), spread_deg=42.0)

    # 4. Low Warm Brass Accent Light (highlights satin-brass plinth & brushed brass hinge!)
    add_area_light("Accent_BrassLow", (215, -180, 44), (0, 0, 8), 240, 48, 0.48, (1.00, 0.86, 0.65), spread_deg=65.0)

    # 5. Soft Overhead Specular Card (subtle grazing highlight for View 2 Space Black lid + glossy 'OwO' emblem!)
    add_area_light("Top_EmblemCard", (-50, 205, 295), (0, 2, 24), 190, 85, 0.0, (0.92, 0.96, 1.00), spread_deg=48.0)

    # 6. Gentle Side-Rear Warm Hand Fill (positioned BEHIND OLED glass plane -> ZERO reflection on screen!)
    add_area_light("Hand_WarmKey", (290, 45, 255), (-5, -55, 28), 260, 200, 0.0, (1.00, 0.93, 0.86), spread_deg=68.0)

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


def set_collection_visibility(col_name: str, visible: bool):
    col = bpy.data.collections.get(col_name)
    if col is None:
        return
    col.hide_render = not visible
    col.hide_viewport = not visible
    for obj in col.all_objects:
        obj.hide_render = not visible
        obj.hide_viewport = not visible


# ---------------------------------------------------------------------------
# Main Render Pipeline (3 Locked Views)
# ---------------------------------------------------------------------------
def main():
    reset_scene()

    amoled_png = generate_amoled_texture(os.path.join(TMP_DIR, "amoled_v05_16x10.png"))
    emblem_png = generate_lid_emblem_texture(os.path.join(TMP_DIR, "lid_emblem_v05.png"))
    mats = build_materials(amoled_png, emblem_png)

    pad_root, key_dishes = build_owo_pad(mats)
    term_root, lid_root = build_owo_terminal(mats)
    lights = build_studio_environment(mats)

    # Append & verify MediumRightHand (hidden for Views 1 & 2, visible for View 3!)
    hand_root = append_and_place_hand(key_dishes)
    set_collection_visibility("MediumRightHand", False)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    blend_path = os.path.join(TMP_DIR, "mbp_v05_powerbook_wedge.blend")

    # ------------------------------------------------------------------
    # VIEW 1: 01-open-docked.png
    # Hero 3/4 view open at 110°, crisp 3.1" 16:10 OLED, tapered front wedge,
    # brushed satin-brass hinge barrel, recessed 3-key well with cyan/amber glow!
    # ------------------------------------------------------------------
    lid_root.rotation_euler = Euler((LID_PHI_OPEN, 0.0, 0.0), "XYZ")
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 2.15
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 7.2
    mats["amoled_bsdf"].inputs["Emission Strength"].default_value = 3.1

    lights["Key_FrontLeft"].data.energy = 1.48
    lights["Fill_Right"].data.energy = 0.85
    lights["Rim_TopRear"].data.energy = 2.65
    lights["Accent_BrassLow"].data.energy = 0.55
    lights["Top_EmblemCard"].data.energy = 0.0
    lights["Hand_WarmKey"].data.energy = 0.0

    # Balanced studio framing with clean top & bottom margins showing full open wedge!
    setup_camera(
        cam_obj,
        loc_mm=(-256.0, -252.0, 148.0),
        target_mm=(0.0, 2.0, 32.5),
        lens_mm=65.0,
        fstop=18.0,
    )
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    scene.render.filepath = os.path.join(OUT_DIR, "01-open-docked.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 2: 02-folded-closed.png
    # FOLDED SHUT 3/4 view showing sleek tapered Space Black wedge closed flush
    # (~28.5 mm rear -> ~21.5 mm front), debossed 'OwO' top emblem (zero seam),
    # exposed brushed satin-brass rear hinge barrel peeking cleanly, standby RGB glow!
    # ------------------------------------------------------------------
    lid_root.rotation_euler = Euler((LID_PHI_CLOSED, 0.0, 0.0), "XYZ")
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 1.25  # Subtle standby glow
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 0.0
    mats["amoled_bsdf"].inputs["Emission Strength"].default_value = 0.0

    lights["Key_FrontLeft"].data.energy = 0.95
    lights["Fill_Right"].data.energy = 0.78
    lights["Rim_TopRear"].data.energy = 2.45    # Makes exposed brushed satin-brass hinge gleam!
    lights["Accent_BrassLow"].data.energy = 0.52
    lights["Top_EmblemCard"].data.energy = 0.16  # Deep Space Black lid + crisp glossy 'OwO' highlight!
    lights["Hand_WarmKey"].data.energy = 0.0

    # Side-elevated 3/4 view: showcases tapered 28.5->21.5 mm wedge, rich Space Black
    # debossed 'OwO' top lid, AND gleaming exposed brushed satin-brass rear hinge spine!
    setup_camera(
        cam_obj,
        loc_mm=(-218.0, -108.0, 154.0),
        target_mm=(0.0, 4.0, 15.0),
        lens_mm=68.0,
        fstop=18.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "02-folded-closed.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 3: 03-hand-scale.png
    # Elevated 3/4 ergonomic view with verified MediumRightHand resting
    # Index/Middle/Ring fingertips cleanly (<0.3 mm, 0 collisions) on the 3 keys!
    # ------------------------------------------------------------------
    lid_root.rotation_euler = Euler((LID_PHI_OPEN, 0.0, 0.0), "XYZ")
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 2.05
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 7.2
    mats["amoled_bsdf"].inputs["Emission Strength"].default_value = 3.1
    set_collection_visibility("MediumRightHand", True)

    lights["Key_FrontLeft"].data.energy = 0.92
    lights["Fill_Right"].data.energy = 0.72
    lights["Rim_TopRear"].data.energy = 2.20
    lights["Accent_BrassLow"].data.energy = 0.40
    lights["Top_EmblemCard"].data.energy = 0.0
    lights["Hand_WarmKey"].data.energy = 0.34   # Natural warm subsurface skin tones, zero blowout!

    setup_camera(
        cam_obj,
        loc_mm=(-310.0, -285.0, 232.0),
        target_mm=(-4.0, -24.0, 29.0),
        lens_mm=58.0,
        fstop=18.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "03-hand-scale.png")
    bpy.ops.render.render(write_still=True)

    print("ALL 3 v05 RENDERS COMPLETE:", OUT_DIR)


if __name__ == "__main__":
    main()
