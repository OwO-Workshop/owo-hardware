"""
OwO Terminal — Buildable Finalist R4:
"Remediated Unified Mini MacBook Pro 2.41\"" (r04-unified-mini-mbp)

Hyper-realistic Apple / Teenage-Engineering-caliber desktop product photography
rendered in Blender 5.2.1 LTS Cycles (Apple Silicon METAL GPU, 96 samples +
OpenImageDenoise, AgX - Punchy / Medium High Contrast, subtle f/5.6 camera DOF,
1280x720 PNG).

100%-Buildable Physical Specs (matching #13 remediated PASS geometry, 1 mm = 0.001 m):
  - Verified Display: 2.41" BOE B024JMV-N50-6DP0 (600x450 4:3, exact 48.96 x 36.72 mm
    active area) filling 66.3% of the 60.0 x 45.5 x 6.5 mm razor-bezel Space Black
    CNC 6061 aluminum lid (73.5% inside the 1.2 mm CNC aluminum rim).
  - Unified Single-Unibody Space Black Chassis (75.0 W x 88.0 D x 31.5 H mm closed):
      * Zero detachable split seam — continuous monolithic 6061-T6 unibody, continuous
        3.0 mm satin C360 brass Weighted Base plinth, continuous 2.2 mm smoky translucent
        polycarbonate Diffuser Rim, circular matte-black silicone MacBook feet.
      * Front keyboard deck (25.0 mm height, raised +2.50 mm per #13 remediation):
        recessed 58.0 x 20.4 mm key well (12.75 mm switch plate floor) with 3x built-in
        5-pin Kailh hot-swap MX switches + blank stealth matte-black XDA PBT keycaps
        (top rim Z = 24.70 mm -> +0.30 mm clear under closed 6.5 mm lid, 3.75 mm real
        press travel), icy-cyan/white MacBook-style backlighting, crisp front thumb scoop.
      * Rear acoustic crown (60.0 x 40.0 mm stepping flush to 31.5 mm closed height):
        houses PUI Audio AS03604MR-N50-R Ø36 mm speaker (~22 cm³ sealed chamber) +
        precision micro-drilled top speaker dots + shifted concealed 2x Southco
        ST-4A-8S-33 hinges (axis Y=+5.25, Z=25.75 mm) + 32 mm hollow center clutch
        (R = 3.0 mm custom 1-layer RA-Cu dynamic FPC).
      * Left-rear twin USB-C ports (X = -28.0 mm Host w/ realistic braided matte-black
        USB-C cable curving naturally across the felt desk mat; X = -15.5 mm open
        Hub Port 1 downstream for external Wooting UwU Stealth / USB-C peripheral).

Outputs (1280x720 PNG):
  1. docs/buildable/r04-unified-mini-mbp/01-hero-desk.png
  2. docs/buildable/r04-unified-mini-mbp/02-hand-in-use.png
  3. docs/buildable/r04-unified-mini-mbp/03-folded-closed.png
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
REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
_OWO_ASSET_DIR = os.environ.get("OWO_ASSET_DIR", "").strip() or os.path.join(_OWO_TMP_ROOT, "assets")
OUT_DIR = os.path.join(REPO_ROOT, "docs/buildable/r04-unified-mini-mbp")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "buildable-r04")
HAND_BLEND = os.path.join(_OWO_ASSET_DIR, "medium_hand.blend")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Exact 100%-Buildable #13 Remediated Dimensions (mm)
# ---------------------------------------------------------------------------
W_CHASSIS = 75.0           # Shared unibody width: X in [-37.5, +37.5]
Y_FRONT = -40.0            # Front edge of unified chassis
Y_REAR = +48.0             # Rear edge of unified chassis (total depth 88.0 mm)
R_CORNER = 5.5             # Continuous outer unibody corner radius

# Vertical stack (Z = 0.0 is top surface of woven charcoal felt desk mat)
Z_FEET_TOP = 0.80          # 0.80 mm shadow gap via circular MacBook silicone feet
Z_BRASS_TOP = 3.80         # 3.00 mm heavy satin C360 brass Weighted Base plinth
Z_DIFF_TOP = 6.00          # 2.20 mm continuous smoky polycarbonate Diffuser Rim
DECK_H = 25.00             # Remediated front keyboard deck (+2.50 mm over old 22.50)
CROWN_H = 31.50            # Rear acoustic crown & folded-flat closed height (25.0 + 6.5)

# Recessed 3-Key Hot-Swap MX Well & XDA Keycaps (real 100% buildable Z-stackup!)
# Un-pocketed math: 0.80 feet + 3.00 brass + 0.50 foam + 1.85 Kailh + 1.60 PCB
#   + 5.00 PCB-to-plate-top (= 12.75 mm WELL_FLOOR_Z)
#   + 10.20 Cherry/TTC MX above plate (= 22.95 mm stem top)
#   + 1.75 XDA roof = 24.70 mm XDA top rim (+0.30 mm clear under 25.00 mm closed lid!)
WELL_W = 58.0
WELL_D = 20.4
WELL_Y_CENTER = -20.60     # Y in [-30.80, -10.40]
WELL_FLOOR_Z = 12.75       # Real 1.5 mm switch plate top surface
KEY_PITCH = 19.05
KEY_H = 8.20               # XDA PBT cap height
KEY_Z_BASE = 16.50         # Skirt 3.75 mm above switch plate -> full real MX press travel!
KEY_RIM_Z = KEY_Z_BASE + KEY_H   # 24.70 mm (+0.30 mm flush below 25.00 mm deck!)
KEY_DISH_Z = KEY_Z_BASE + 7.75   # 24.25 mm spherical dish center (+0.75 mm under lid glass)

# Rear Acoustic Crown (60.0 W x 40.0 D mm, Y in [+8.0, +48.0], flush to 31.50 mm)
CROWN_W = 60.00
CROWN_Y0 = 8.00
CROWN_Y1 = Y_REAR          # +48.00 mm

# Left-Rear Twin USB-C Ports (shifted left to clear right-rear Ø36 mm PUI speaker!)
USBC_HOST_X = -28.00       # Host USB-C (with realistic braided matte-black cable!)
USBC_HUB1_X = -15.50       # Hub Port 1 downstream (external Wooting UwU Stealth / USB-C)
USBC_Z = 9.40              # Real PCB top (7.75 mm) + 1.65 mm USB4105 centerline (+3.4 mm above diffuser!)

# Razor-Bezel Folding Lid (60.0 W x 45.5 H x 6.50 mm THICK)
LID_W = 60.00
LID_H = 45.50
LID_THICK = 6.50
LID_OPEN_DEG = 110.0       # 110 deg open (20 deg reclined from vertical)

# Shifted concealed Southco ST-4A-8S-33 hinge axis (remediated +2.50 mm Z):
HINGE_AXIS_Y = 5.25
HINGE_AXIS_Z = 25.75       # 9.5x9.5 mm boss spans Z = 21.0..30.5 mm (+1.0 mm below 31.5 roof)

# Lid local coordinate frame pivot for clean 0 deg flat-shut / 110 deg open kinematics:
#   At 0 deg CLOSED (Rx = 180 deg):
#     front edge (y_l=+43.5) -> Y = 3.50 - 43.50 = -40.00 mm (flush w/ front edge!)
#     rear edge  (y_l=-2.0)  -> Y = 3.50 + 2.00  = +5.50 mm (2.50 mm clutch shadow gap!)
#     gasket     (z_l=+3.25) -> Z = 28.25 - 3.25 = 25.00 mm (flush on deck, +0.30 clear of caps!)
#     lid back   (z_l=-3.25) -> Z = 28.25 + 3.25 = 31.50 mm (100% flush w/ rear crown!)
#   At 110 deg OPEN (Rx = 70 deg):
#     rear-bottom (-2.0, -3.25) -> Y = +5.87 mm, Z = +25.26 mm (clears deck & crown!)
PIVOT_Y = 3.50
PIVOT_Z = 28.25
LID_Y_MIN_LOCAL = -2.00
LID_Y_MAX_LOCAL = LID_H + LID_Y_MIN_LOCAL  # +43.50 mm
LID_Z_BACK = -LID_THICK * 0.5              # -3.25 mm
LID_Z_FRONT = +LID_THICK * 0.5             # +3.25 mm

# Verified 2.41" BOE B024JMV-N50-6DP0 AMOLED Active Area (48.96 x 36.72 mm, 66.3% of lid!)
AMOLED_W = 48.96
AMOLED_H = 36.72
AMOLED_Y_TOP_LOCAL = LID_Y_MAX_LOCAL - 3.60                 # +39.90 mm (3.60 mm top bezel)
AMOLED_Y_BOT_LOCAL = AMOLED_Y_TOP_LOCAL - AMOLED_H          # +3.18 mm (5.18 mm chin)
AMOLED_Y_CENTER_LOCAL = 0.5 * (AMOLED_Y_TOP_LOCAL + AMOLED_Y_BOT_LOCAL)  # +21.54 mm


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & 2x Retina (1200x900) AMOLED UI Texture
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
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10001", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "w": ["00000", "00000", "10001", "10001", "10101", "10101", "01010"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    '"': ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    "•": ["00000", "00000", "01110", "01110", "01110", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def generate_amoled_texture(path: str) -> str:
    """Generate crisp 1200x900 (2x Retina of 600x450) pure-black OLED UI for OwO R4."""
    W, H = 1200, 900
    img = np.zeros((H, W, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def add_circle(cx, cy, r, color, feather=2.0, alpha=1.0):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        mask = np.clip((r + feather - d) / (2.0 * feather), 0.0, 1.0) * alpha
        for ch in range(3):
            img[:, :, ch] = img[:, :, ch] * (1.0 - mask) + color[ch] * mask

    def add_glow(cx, cy, rx, ry, color, strength):
        d2 = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        g = np.exp(-d2 * 1.85) * strength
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
                add_glow(px, py, thickness * 2.5, thickness * 2.5, glow_color, 0.026)
            add_circle(px, py, thickness, color, feather=1.8)

    def text_width(text, scale, spacing=1.35):
        return (len(text) * (5 + spacing) - spacing) * scale

    def draw_text(text, x0, y0, scale, color, spacing=1.35):
        cursor_x = x0
        for ch in text:
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            for row_i, row in enumerate(glyph):
                for col_i, bit in enumerate(row):
                    if bit == "1":
                        px0 = int(cursor_x + col_i * scale)
                        py0 = int(y0 + row_i * scale)
                        px1 = int(px0 + scale)
                        py1 = int(py0 + scale)
                        img[max(0, py0):min(H, py1), max(0, px0):min(W, px1)] = color
            cursor_x += (5 + spacing) * scale

    # 1. Pure #000000 OLED ink canvas + ultra-subtle cyan center aura
    add_glow(600, 412, 410, 225, (0.03, 0.21, 0.31), 0.30)

    # 2. Subtle hairline outer OLED active-area frame
    add_rounded_rect(
        4, 4, W - 5, H - 5, 16.0,
        color=(0.0, 0.0, 0.0),
        border_w=1.6,
        border_color=(0.06, 0.13, 0.19),
    )

    # 3. Minimal macOS-inspired top status bar (y = 0..86)
    img[0:86, :] = (0.018, 0.026, 0.038)
    img[85:88, :] = (0.08, 0.15, 0.22)

    # macOS window traffic light dots
    add_circle(58, 43, 13.0, (0.95, 0.33, 0.29), feather=1.5)
    add_circle(102, 43, 13.0, (0.96, 0.72, 0.20), feather=1.5)
    add_circle(146, 43, 13.0, (0.20, 0.80, 0.35), feather=1.5)

    # Top-right live status dot + "OwO OS"
    add_circle(922, 43, 8.0, (0.22, 0.98, 0.68), feather=1.5)
    add_glow(922, 43, 24, 24, (0.14, 0.86, 0.56), 0.42)
    draw_text("OwO OS", 954, 24, 5.4, (0.82, 0.95, 1.00), spacing=1.2)

    # 4. Expressive Glowing OwO Face: ( ^ ◡ ^ )
    face_cy = 406
    cyan_bright = (0.72, 0.96, 1.00)
    white_core = (0.96, 0.99, 1.00)
    cyan_glow = (0.16, 0.82, 1.00)

    # Outer parentheses "(" and ")"
    draw_arc(242, face_cy, 70, 148, 122, 238, 16.0, cyan_bright, cyan_glow)
    draw_arc(958, face_cy, 70, 148, -58, 58, 16.0, cyan_bright, cyan_glow)

    # Happy curved eyes "^" and "^"
    draw_arc(415, face_cy + 16, 66, 64, 200, 340, 17.5, white_core, cyan_glow)
    draw_arc(785, face_cy + 16, 66, 64, 200, 340, 17.5, white_core, cyan_glow)

    # Cute glowing smile "◡"
    draw_arc(600, face_cy + 22, 70, 60, 22, 158, 16.5, cyan_bright, cyan_glow)

    # Soft cyan cheek blushes
    add_glow(325, face_cy + 90, 46, 26, (0.30, 0.75, 1.00), 0.50)
    add_glow(875, face_cy + 90, 46, 26, (0.30, 0.75, 1.00), 0.50)
    add_circle(325, face_cy + 90, 11.5, (0.46, 0.88, 1.00), feather=2.5, alpha=0.86)
    add_circle(875, face_cy + 90, 11.5, (0.46, 0.88, 1.00), feather=2.5, alpha=0.86)

    # 5. Crisp Bottom Status Pill: "OwO R4 • MINI MBP"
    add_rounded_rect(
        52, 694, 1148, 836, 24.0,
        color=(0.018, 0.036, 0.056),
        border_w=2.6,
        border_color=(0.16, 0.44, 0.60),
    )

    label = "OwO R4 • MINI MBP"
    scale = 8.4
    spacing = 1.45
    tw = text_width(label, scale, spacing)
    x_start = (W - tw) * 0.5
    y_start = 765 - (7 * scale) * 0.5

    p1 = "OwO R4 "
    p2 = "•"
    p3 = " MINI MBP"
    cx = x_start
    draw_text(p1, cx, y_start, scale, (0.94, 0.98, 1.00), spacing=spacing)
    cx += len(p1) * (5 + spacing) * scale
    draw_text(p2, cx, y_start, scale, (0.28, 0.92, 1.00), spacing=spacing)
    cx += len(p2) * (5 + spacing) * scale
    draw_text(p3, cx, y_start, scale, (0.56, 0.94, 1.00), spacing=spacing)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def generate_lid_emblem_texture(path: str) -> str:
    """Subtle high-res 'OwO' glossy-on-matte debossed emblem for outer Space Black lid."""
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

    mask = np.maximum(mask, ring(320, 256, 76, 52))
    mask = np.maximum(mask, ring(704, 256, 76, 52))
    w_segs = [
        (434, 224, 466, 314),
        (466, 314, 512, 246),
        (512, 246, 558, 314),
        (558, 314, 590, 224),
    ]
    for x0, y0, x1, y1 in w_segs:
        mask = np.maximum(mask, segment(x0, y0, x1, y1, 12.5))

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    v = np.clip(mask * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 0] = v
    rgba[:, :, 1] = v
    rgba[:, :, 2] = v
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


# ---------------------------------------------------------------------------
# Scene & Cycles METAL Setup (Blender 5.2.1 LTS, 96 spp + OIDN, AgX)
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
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    selected_look = "None"
    for look_name in ("AgX - Punchy", "AgX - Medium High Contrast", "Punchy", "Medium High Contrast", "None"):
        try:
            scene.view_settings.look = look_name
            selected_look = look_name
            break
        except TypeError:
            continue
    scene.view_settings.exposure = 0.05
    print(f"[Cycles Setup] device={scene.cycles.device} samples={scene.cycles.samples} look={selected_look}")

    # Subtle architectural warm-cool editorial studio world (keeps black OLED rich!)
    world = bpy.data.worlds.new("EditorialStudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_c = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.022, 0.021, 0.024, 1.0)
    ramp.color_ramp.elements[1].position = 0.42
    ramp.color_ramp.elements[1].color = (0.005, 0.007, 0.011, 1.0)
    nt.links.new(tex_c.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.36
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Hyper-Realistic Materials (Apple / Teenage Engineering Product Grade)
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

    # 1. Space Black Bead-Blasted Anodized 6061 Aluminum (Apple MacBook Pro Space Black!)
    m, nt, bsdf, _ = new_mat("SpaceBlack_Alu")
    bsdf.inputs["Base Color"].default_value = (0.024, 0.027, 0.033, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.91
    bsdf.inputs["Roughness"].default_value = 0.27
    bsdf.inputs["Specular IOR Level"].default_value = 0.54
    bsdf.inputs["Coat Weight"].default_value = 0.06
    bsdf.inputs["Coat Roughness"].default_value = 0.22
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2200.0
    ns.inputs["Detail"].default_value = 8.0
    ns.inputs["Roughness"].default_value = 0.62
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.028
    bm.inputs["Distance"].default_value = 0.00004
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu"] = m

    # 2. Outer Lid Back w/ Subtle Glossy-on-Matte Debossed 'OwO' Emblem
    m, nt, bsdf, _ = new_mat("SpaceBlack_LidBack")
    bsdf.inputs["Metallic"].default_value = 0.91
    bsdf.inputs["Specular IOR Level"].default_value = 0.60
    tex_img = nt.nodes.new("ShaderNodeTexImage")
    img_emb = bpy.data.images.load(emblem_png)
    img_emb.colorspace_settings.name = "Non-Color"
    tex_img.image = img_emb
    tex_img.extension = "CLIP"
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex_img.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (0.024, 0.027, 0.033, 1.0)
    mix_col.inputs[7].default_value = (0.056, 0.062, 0.075, 1.0)
    nt.links.new(tex_img.outputs["Color"], mix_col.inputs[0])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.27
    mr.inputs["To Max"].default_value = 0.035
    nt.links.new(tex_img.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    mc = nt.nodes.new("ShaderNodeMapRange")
    mc.inputs["To Min"].default_value = 0.06
    mc.inputs["To Max"].default_value = 0.85
    nt.links.new(tex_img.outputs["Color"], mc.inputs["Value"])
    nt.links.new(mc.outputs["Result"], bsdf.inputs["Coat Weight"])

    bump_e = nt.nodes.new("ShaderNodeBump")
    bump_e.invert = True
    bump_e.inputs["Strength"].default_value = 0.16
    bump_e.inputs["Distance"].default_value = 0.00014
    nt.links.new(tex_img.outputs["Color"], bump_e.inputs["Height"])
    nt.links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])
    mats["lid_back"] = m

    # 3. Jet-Black Matte Recessed Key Well / Hollow Center Clutch
    m, nt, bsdf, _ = new_mat("JetBlack_Clutch")
    bsdf.inputs["Base Color"].default_value = (0.010, 0.011, 0.014, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.42
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Specular IOR Level"].default_value = 0.42
    mats["clutch"] = m

    # 4. Brushed Satin C360 Brass Weighted Base Plinth
    m, nt, bsdf, _ = new_mat("SatinBrass_Base")
    bsdf.inputs["Base Color"].default_value = (0.60, 0.44, 0.19, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.97
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Specular IOR Level"].default_value = 0.56
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (45.0, 680.0, 680.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 6.0
    ns.inputs["Detail"].default_value = 6.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.026
    bm.inputs["Distance"].default_value = 0.00004
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["brass"] = m

    # 5. Smoky Translucent Polycarbonate 2.2 mm Diffuser Rim (soft cyan glow)
    m, nt, bsdf, _ = new_mat("SmokyPC_Diffuser")
    bsdf.inputs["Base Color"].default_value = (0.035, 0.085, 0.115, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["IOR"].default_value = 1.58
    bsdf.inputs["Transmission Weight"].default_value = 0.45
    bsdf.inputs["Emission Color"].default_value = (0.20, 0.84, 1.00, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.75
    mats["diffuser"] = m
    mats["diffuser_bsdf"] = bsdf

    # 6. Blank Stealth Matte-Black XDA PBT Keycaps (fine tactile PBT micro-texture)
    m, nt, bsdf, _ = new_mat("MatteBlack_PBT")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.009, 0.011, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.54
    bsdf.inputs["Specular IOR Level"].default_value = 0.24
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 3200.0
    ns.inputs["Detail"].default_value = 8.0
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.075
    bm.inputs["Distance"].default_value = 0.00005
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    mats["pbt"] = m

    # 7. Subtle Icy-Cyan/White MacBook-Style Per-Key Backlight
    m, nt, bsdf, _ = new_mat("Key_Backlight")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.94, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = (0.58, 0.93, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 5.4
    mats["key_glow"] = m
    mats["key_glow_bsdf"] = bsdf

    # 8. Matte-Black Silicone Feet & Elastomer Display Gasket
    m, nt, bsdf, _ = new_mat("Silicone_Black")
    bsdf.inputs["Base Color"].default_value = (0.007, 0.008, 0.010, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.80
    bsdf.inputs["Specular IOR Level"].default_value = 0.14
    mats["silicone"] = m

    # 9. Anti-Reflective Obsidian Cover Glass (crisp, ultra-low glare!)
    m, nt, bsdf, _ = new_mat("Display_BlackGlass")
    bsdf.inputs["Base Color"].default_value = (0.001, 0.0012, 0.0018, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["IOR"].default_value = 1.44
    bsdf.inputs["Specular IOR Level"].default_value = 0.05
    bsdf.inputs["Coat Weight"].default_value = 0.06
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    mats["black_glass"] = m

    # 10. Emissive 600x450 BOE RM690B0 AMOLED Display Surface (pure black ink, glare-free!)
    m, nt, bsdf, _ = new_mat("AMOLED_Screen")
    bsdf.inputs["Base Color"].default_value = (0.0003, 0.0003, 0.0006, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.07
    bsdf.inputs["Specular IOR Level"].default_value = 0.045
    bsdf.inputs["Coat Weight"].default_value = 0.05
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(amoled_png)
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.4
    mats["amoled"] = m
    mats["amoled_bsdf"] = bsdf

    # 11. Stainless Steel USB-C Shroud & Gold Pins
    m, nt, bsdf, _ = new_mat("USBC_Steel")
    bsdf.inputs["Base Color"].default_value = (0.60, 0.62, 0.65, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.22
    mats["steel"] = m

    m, nt, bsdf, _ = new_mat("Gold_Contacts")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.72, 0.24, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.16
    mats["gold"] = m

    # 12. Dark Acoustic Micro-Hole Interior (deep light-absorbing cavity)
    m, nt, bsdf, _ = new_mat("Acoustic_Dark")
    bsdf.inputs["Base Color"].default_value = (0.0006, 0.0007, 0.0010, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.98
    bsdf.inputs["Specular IOR Level"].default_value = 0.01
    mats["acoustic_dark"] = m

    # 13. Realistic Braided Matte-Black Nylon USB-C Cable (deep obsidian herringbone weave!)
    m, nt, bsdf, _ = new_mat("Braided_Cable")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.04
        bsdf.inputs["Sheen Roughness"].default_value = 0.65
        bsdf.inputs["Sheen Tint"].default_value = (0.04, 0.045, 0.05, 1.0)

    uv = nt.nodes.new("ShaderNodeUVMap")
    # Diagonal braid pattern 1 (+42 deg) and 2 (-42 deg) in UV space
    mp1 = nt.nodes.new("ShaderNodeMapping")
    mp1.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(42.0))
    mp1.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type = "BANDS"
    w1.bands_direction = "X"
    w1.wave_profile = "SIN"
    w1.inputs["Scale"].default_value = 18.0
    w1.inputs["Distortion"].default_value = 0.12

    mp2 = nt.nodes.new("ShaderNodeMapping")
    mp2.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-42.0))
    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.wave_type = "BANDS"
    w2.bands_direction = "X"
    w2.wave_profile = "SIN"
    w2.inputs["Scale"].default_value = 18.0
    w2.inputs["Distortion"].default_value = 0.12

    math_max = nt.nodes.new("ShaderNodeMath")
    math_max.operation = "MAXIMUM"

    nt.links.new(uv.outputs["UV"], mp1.inputs["Vector"])
    nt.links.new(mp1.outputs["Vector"], w1.inputs["Vector"])
    nt.links.new(uv.outputs["UV"], mp2.inputs["Vector"])
    nt.links.new(mp2.outputs["Vector"], w2.inputs["Vector"])
    nt.links.new(w1.outputs["Fac"], math_max.inputs[0])
    nt.links.new(w2.outputs["Fac"], math_max.inputs[1])

    # Deep matte-black nylon weave contrast
    ramp_c = nt.nodes.new("ShaderNodeValToRGB")
    ramp_c.color_ramp.elements[0].position = 0.18
    ramp_c.color_ramp.elements[0].color = (0.0025, 0.0028, 0.0035, 1.0)
    ramp_c.color_ramp.elements[1].position = 0.90
    ramp_c.color_ramp.elements[1].color = (0.015, 0.016, 0.019, 1.0)
    nt.links.new(math_max.outputs["Value"], ramp_c.inputs["Fac"])
    nt.links.new(ramp_c.outputs["Color"], bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.inputs["To Min"].default_value = 0.72
    mr_r.inputs["To Max"].default_value = 0.46
    nt.links.new(math_max.outputs["Value"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bm_c = nt.nodes.new("ShaderNodeBump")
    bm_c.inputs["Strength"].default_value = 0.58
    bm_c.inputs["Distance"].default_value = 0.00045
    nt.links.new(math_max.outputs["Value"], bm_c.inputs["Height"])
    nt.links.new(bm_c.outputs["Normal"], bsdf.inputs["Normal"])
    mats["braided_cable"] = m

    # 14. Matte Elastomer USB-C Strain Relief
    m, nt, bsdf, _ = new_mat("Cable_StrainRelief")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.009, 0.011, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.62
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
    mats["strain_relief"] = m

    # 15. Dark Charcoal Woven Felt Desk Mat (deep Grovemade-style merino wool felt!)
    m, nt, bsdf, _ = new_mat("Charcoal_FeltMat")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.94
    bsdf.inputs["Specular IOR Level"].default_value = 0.08
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.10
        bsdf.inputs["Sheen Roughness"].default_value = 0.78
        bsdf.inputs["Sheen Tint"].default_value = (0.07, 0.075, 0.085, 1.0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Macro heathered dark-charcoal wool melange
    ns_macro = nt.nodes.new("ShaderNodeTexNoise")
    ns_macro.inputs["Scale"].default_value = 55.0
    ns_macro.inputs["Detail"].default_value = 8.0
    ns_macro.inputs["Roughness"].default_value = 0.72
    # Crisp fine woven felt grain (~0.9 mm tactile tufts)
    ns_fine = nt.nodes.new("ShaderNodeTexNoise")
    ns_fine.inputs["Scale"].default_value = 950.0
    ns_fine.inputs["Detail"].default_value = 12.0
    ns_fine.inputs["Roughness"].default_value = 0.82
    # Subtle woven cross-hatched fabric threads
    w_x = nt.nodes.new("ShaderNodeTexWave")
    w_x.wave_type = "BANDS"
    w_x.bands_direction = "X"
    w_x.inputs["Scale"].default_value = 260.0
    w_x.inputs["Distortion"].default_value = 2.8
    w_x.inputs["Detail"].default_value = 4.0

    w_y = nt.nodes.new("ShaderNodeTexWave")
    w_y.wave_type = "BANDS"
    w_y.bands_direction = "Y"
    w_y.inputs["Scale"].default_value = 260.0
    w_y.inputs["Distortion"].default_value = 2.8
    w_y.inputs["Detail"].default_value = 4.0

    mix_weave = nt.nodes.new("ShaderNodeMix")
    mix_weave.data_type = "FLOAT"
    mix_weave.inputs[0].default_value = 0.50

    mix_n = nt.nodes.new("ShaderNodeMix")
    mix_n.data_type = "FLOAT"
    mix_n.inputs[0].default_value = 0.55

    ramp_f = nt.nodes.new("ShaderNodeValToRGB")
    ramp_f.color_ramp.elements[0].position = 0.25
    ramp_f.color_ramp.elements[0].color = (0.008, 0.009, 0.011, 1.0)
    e_fmid = ramp_f.color_ramp.elements.new(0.55)
    e_fmid.color = (0.017, 0.018, 0.022, 1.0)
    ramp_f.color_ramp.elements[2].position = 0.85
    ramp_f.color_ramp.elements[2].color = (0.032, 0.034, 0.039, 1.0)

    bm_f1 = nt.nodes.new("ShaderNodeBump")
    bm_f1.inputs["Strength"].default_value = 0.45
    bm_f1.inputs["Distance"].default_value = 0.00055
    bm_f2 = nt.nodes.new("ShaderNodeBump")
    bm_f2.inputs["Strength"].default_value = 0.24
    bm_f2.inputs["Distance"].default_value = 0.00028

    nt.links.new(tc.outputs["Object"], ns_macro.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], ns_fine.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], w_x.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], w_y.inputs["Vector"])
    nt.links.new(w_x.outputs["Fac"], mix_weave.inputs[2])
    nt.links.new(w_y.outputs["Fac"], mix_weave.inputs[3])
    nt.links.new(ns_macro.outputs["Fac"], mix_n.inputs[2])
    nt.links.new(ns_fine.outputs["Fac"], mix_n.inputs[3])
    nt.links.new(mix_n.outputs[0], ramp_f.inputs["Fac"])
    nt.links.new(ramp_f.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ns_fine.outputs["Fac"], bm_f1.inputs["Height"])
    nt.links.new(mix_weave.outputs[0], bm_f2.inputs["Height"])
    nt.links.new(bm_f1.outputs["Normal"], bm_f2.inputs["Normal"])
    nt.links.new(bm_f2.outputs["Normal"], bsdf.inputs["Normal"])
    mats["felt_mat"] = m

    # 16. Dark Walnut Wood Desk Surface (visible beyond felt mat edge in soft f/5.6 bokeh!)
    m, nt, bsdf, _ = new_mat("Dark_Walnut_Desk")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.42
    bsdf.inputs["Coat Weight"].default_value = 0.18
    bsdf.inputs["Coat Roughness"].default_value = 0.26

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.8, 18.0, 4.0)
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(6.0))

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 3.2
    wave.inputs["Distortion"].default_value = 6.5
    wave.inputs["Detail"].default_value = 7.0
    wave.inputs["Detail Scale"].default_value = 2.4

    ns_pore = nt.nodes.new("ShaderNodeTexNoise")
    ns_pore.inputs["Scale"].default_value = 48.0
    ns_pore.inputs["Detail"].default_value = 10.0

    ramp_w = nt.nodes.new("ShaderNodeValToRGB")
    ramp_w.color_ramp.elements[0].position = 0.15
    ramp_w.color_ramp.elements[0].color = (0.022, 0.011, 0.006, 1.0)
    e_mid = ramp_w.color_ramp.elements.new(0.55)
    e_mid.color = (0.056, 0.029, 0.014, 1.0)
    ramp_w.color_ramp.elements[2].position = 0.90
    ramp_w.color_ramp.elements[2].color = (0.095, 0.050, 0.024, 1.0)

    mr_wr = nt.nodes.new("ShaderNodeMapRange")
    mr_wr.inputs["To Min"].default_value = 0.32
    mr_wr.inputs["To Max"].default_value = 0.46

    bm_w = nt.nodes.new("ShaderNodeBump")
    bm_w.inputs["Strength"].default_value = 0.055
    bm_w.inputs["Distance"].default_value = 0.00025

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns_pore.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp_w.inputs["Fac"])
    nt.links.new(ramp_w.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(wave.outputs["Fac"], mr_wr.inputs["Value"])
    nt.links.new(mr_wr.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(ns_pore.outputs["Fac"], bm_w.inputs["Height"])
    nt.links.new(bm_w.outputs["Normal"], bsdf.inputs["Normal"])
    mats["walnut_desk"] = m

    # 17. Felt Mat Edge Stitch Thread (dark graphite thread)
    m, nt, bsdf, _ = new_mat("Felt_Stitch")
    bsdf.inputs["Base Color"].default_value = (0.010, 0.011, 0.013, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    mats["felt_stitch"] = m

    return mats


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------
def rounded_rect_2d(x0, x1, y0, y1, r_fl, r_fr, r_rr, r_rl, seg=10):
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
    for spec in rings_spec:
        x0, x1, y0, y1, rfl, rfr, rrr, rrl, z_spec = spec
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


def build_xda_keycap(name, cx_mm, cy_mm, z_base_mm, mats, parent, homing=False):
    """Blank stealth matte-black XDA PBT keycap (rim Z = 24.70 mm, dish Z = 24.25 mm)."""
    bm = bmesh.new()
    stations = [
        (9.05, 1.4, 0.00),
        (9.00, 1.45, 0.42),
        (8.48, 1.65, 3.00),
        (7.72, 1.95, 6.00),
        (7.22, 2.20, 7.65),
        (6.88, 2.30, 8.12),
        (6.38, 2.15, 8.20),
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
        (4.3, 1.5, 7.98),
        (2.0, 0.7, 7.82),
    ]
    prev_ring = rings[-1]
    for hs, cr, dz in dish_rings:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rv = [bm.verts.new((mm(cx_mm + x), mm(cy_mm + y), mm(z_base_mm + dz))) for x, y in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], rv[ni], rv[i]))
        prev_ring = rv

    v_center = bm.verts.new((mm(cx_mm), mm(cy_mm), mm(z_base_mm + 7.75)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], v_center))

    create_mesh_obj(name, bm, mats["pbt"], parent=parent, smooth_angle_deg=48.0)

    if homing:
        bm_h = bmesh.new()
        bmesh.ops.create_cube(bm_h, size=1.0)
        bmesh.ops.scale(bm_h, vec=(mm(4.2), mm(0.52), mm(0.26)), verts=bm_h.verts)
        bmesh.ops.translate(bm_h, vec=(mm(cx_mm), mm(cy_mm - 3.6), mm(z_base_mm + 7.90)), verts=bm_h.verts)
        create_mesh_obj(f"{name}_Homing", bm_h, mats["pbt"], parent=parent, smooth_angle_deg=30.0)


# ---------------------------------------------------------------------------
# Realistic Braided Matte-Black USB-C Cable (Plugged into Left-Rear Host Port!)
# ---------------------------------------------------------------------------
def cubic_bezier(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (u ** 3) * p0 + 3 * (u ** 2) * t * p1 + 3 * u * (t ** 2) * p2 + (t ** 3) * p3


def build_braided_usbc_cable(mats: dict, parent):
    """
    Precision CNC matte-black USB-C plug boot + ribbed strain relief + Ø3.8 mm
    braided matte-black nylon cable exiting Host port (X = -28.0, Y = +48.0, Z = 9.4 mm)
    and sweeping gracefully across the dark charcoal felt desk mat toward the back-left!
    """
    cable_root = bpy.data.objects.new("Braided_USBC_Cable_Root", None)
    bpy.context.collection.objects.link(cable_root)
    cable_root.parent = parent

    px, py, pz = USBC_HOST_X, Y_REAR, USBC_Z

    # 1. Tiny stainless-steel USB-C plug collar seated flush into Host cutout (Y = 47.6..49.2)
    bm_neck = bmesh.new()
    pts_n = rounded_rect_2d(-4.1, 4.1, -1.25, 1.25, 1.15, 1.15, 1.15, 1.15, seg=6)
    v0 = [bm_neck.verts.new((mm(px + u), mm(py - 0.6), mm(pz + v))) for u, v in pts_n]
    v1 = [bm_neck.verts.new((mm(px + u), mm(py + 1.1), mm(pz + v))) for u, v in pts_n]
    n = len(pts_n)
    for i in range(n):
        ni = (i + 1) % n
        bm_neck.faces.new((v0[i], v0[ni], v1[ni], v1[i]))
    bm_neck.faces.new(list(reversed(v0)))
    bm_neck.faces.new(v1)
    create_mesh_obj("USBC_Plug_SteelNeck", bm_neck, mats["steel"], parent=cable_root, smooth_angle_deg=35.0)

    # 2. Precision CNC Space Black Anodized Aluminum Plug Boot (11.2 W x 6.1 H x 15.0 L mm)
    #    Lofted along +Y from Y = 49.0 -> 64.0 mm with crisp chamfered front & rear shoulders!
    boot_stations = [
        (5.10, 2.65, 2.40, 49.0),
        (5.60, 3.05, 2.85, 49.6),
        (5.60, 3.05, 2.85, 62.8),
        (5.15, 2.68, 2.50, 64.0),
    ]
    bm_b = bmesh.new()
    rings = []
    for hw, hh, r, y_pos in boot_stations:
        pts = rounded_rect_2d(-hw, hw, -hh, hh, r, r, r, r, seg=8)
        rings.append([bm_b.verts.new((mm(px + u), mm(y_pos), mm(pz + v))) for u, v in pts])
    nb = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(nb):
            ni = (i + 1) % nb
            bm_b.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm_b.faces.new(list(reversed(rings[0])))
    bm_b.faces.new(rings[-1])
    create_mesh_obj("USBC_Plug_AluBoot", bm_b, mats["alu"], parent=cable_root, smooth_angle_deg=36.0)

    # 3. Tapered Matte-Black Elastomer Strain-Relief Collar w/ 3 Flex Ribs (Y = 64.0..73.5 mm)
    sr_stations = [
        (3.40, 2.40, 2.20, 64.0),
        (3.25, 2.35, 2.15, 66.0),
        (2.85, 2.20, 2.05, 66.7),
        (3.05, 2.30, 2.10, 67.6),
        (2.65, 2.12, 1.98, 68.5),
        (2.85, 2.20, 2.05, 69.4),
        (2.45, 2.05, 1.95, 70.6),
        (2.15, 2.00, 1.95, 73.5),
    ]
    bm_sr = bmesh.new()
    sr_rings = []
    for hw, hh, r, y_pos in sr_stations:
        pts = rounded_rect_2d(-hw, hw, -hh, hh, r, r, r, r, seg=8)
        sr_rings.append([bm_sr.verts.new((mm(px + u), mm(y_pos), mm(pz + v))) for u, v in pts])
    nsr = len(sr_rings[0])
    for ri in range(len(sr_rings) - 1):
        r0, r1 = sr_rings[ri], sr_rings[ri + 1]
        for i in range(nsr):
            ni = (i + 1) % nsr
            bm_sr.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm_sr.faces.new(list(reversed(sr_rings[0])))
    bm_sr.faces.new(sr_rings[-1])
    create_mesh_obj("USBC_Plug_StrainRelief", bm_sr, mats["strain_relief"], parent=cable_root, smooth_angle_deg=42.0)

    # 4. Realistic Ø3.85 mm Braided Matte-Black Nylon Cable Tube w/ Proper Longitudinal UV Map!
    #    Two smooth C1-continuous cubic Bezier segments:
    #    Seg 1: exits strain relief at (-28.0, 73.2, 9.4) -> drops gracefully onto felt mat at Z = 1.95 mm
    #    Seg 2: sweeps naturally back-left across the dark charcoal felt mat and over edge onto walnut desk!
    rad_mm = 1.92  # Ø3.84 mm braided nylon jacket
    seg1_pts = (
        Vector((-28.0, 73.0, pz)),
        Vector((-28.5, 92.0, pz - 1.2)),
        Vector((-44.0, 108.0, rad_mm + 0.15)),
        Vector((-74.0, 114.0, rad_mm + 0.02)),
    )
    seg2_pts = (
        Vector((-74.0, 114.0, rad_mm + 0.02)),
        Vector((-112.0, 121.0, rad_mm + 0.02)),
        Vector((-162.0, 112.0, rad_mm + 0.02)),
        Vector((-225.0, 142.0, -1.25)),  # steps down gently over rear felt mat edge onto walnut desk!
    )
    seg3_pts = (
        Vector((-225.0, 142.0, -1.25)),
        Vector((-270.0, 165.0, -1.28)),
        Vector((-325.0, 195.0, -1.28)),
        Vector((-390.0, 235.0, -1.28)),
    )

    centerline = []
    for seg_i, (p0, p1, p2, p3) in enumerate((seg1_pts, seg2_pts, seg3_pts)):
        steps = 36 if seg_i < 2 else 20
        start_k = 0 if seg_i == 0 else 1
        for k in range(start_k, steps + 1):
            t = k / steps
            pt = cubic_bezier(p0, p1, p2, p3, t)
            # Keep cable cleanly on felt mat (Z >= rad_mm) while inside felt mat (X > -195, Y < 134)
            if pt.x > -188.0 and pt.y < 132.0:
                pt.z = max(pt.z, rad_mm + 0.02)
            centerline.append(pt)

    # Compute arc-length parameter for undistorted braid UV texture
    arc_s = [0.0]
    for i in range(1, len(centerline)):
        arc_s.append(arc_s[-1] + (centerline[i] - centerline[i - 1]).length)

    bm_c = bmesh.new()
    circ_segs = 24
    rings_c = []
    prev_up = Vector((0.0, 0.0, 1.0))

    for i, pt in enumerate(centerline):
        if i == 0:
            tang = (centerline[1] - pt).normalized()
        elif i == len(centerline) - 1:
            tang = (pt - centerline[i - 1]).normalized()
        else:
            tang = (centerline[i + 1] - centerline[i - 1]).normalized()

        # Parallel transport frame to avoid twist kinks
        right = tang.cross(prev_up)
        if right.length < 1e-5:
            right = tang.cross(Vector((1.0, 0.0, 0.0)))
        right.normalize()
        up = right.cross(tang).normalized()
        prev_up = up

        ring_v = []
        for j in range(circ_segs):
            ang = 2.0 * math.pi * (j / circ_segs)
            offset = (right * math.cos(ang) + up * math.sin(ang)) * rad_mm
            vpos = pt + offset
            ring_v.append(bm_c.verts.new((mm(vpos.x), mm(vpos.y), mm(vpos.z))))
        rings_c.append(ring_v)

    uv_layer = bm_c.loops.layers.uv.new("UVMap")
    circ_mm = 2.0 * math.pi * rad_mm
    for ri in range(len(rings_c) - 1):
        r0, r1 = rings_c[ri], rings_c[ri + 1]
        v0_uv = arc_s[ri] / circ_mm
        v1_uv = arc_s[ri + 1] / circ_mm
        for j in range(circ_segs):
            nj = (j + 1) % circ_segs
            f = bm_c.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
            u0 = j / circ_segs
            u1 = (j + 1) / circ_segs
            for loop, uv_co in zip(f.loops, [(u0, v0_uv), (u1, v0_uv), (u1, v1_uv), (u0, v1_uv)]):
                loop[uv_layer].uv = uv_co

    bm_c.faces.new(list(reversed(rings_c[0])))
    bm_c.faces.new(rings_c[-1])
    create_mesh_obj("USBC_Braided_Cable", bm_c, mats["braided_cable"], parent=cable_root, smooth_angle_deg=55.0)

    return cable_root


# ---------------------------------------------------------------------------
# Unified Single-Unibody OwO R4 Assembly (75.0 x 88.0 x 31.5 mm closed)
# ---------------------------------------------------------------------------
def build_owo_r4_unibody(mats: dict):
    root = bpy.data.objects.new("OwO_R4_Unified_Root", None)
    bpy.context.collection.objects.link(root)

    x0, x1 = -W_CHASSIS / 2.0, +W_CHASSIS / 2.0
    y0, y1 = Y_FRONT, Y_REAR

    # 1. Circular Matte-Black Silicone MacBook Feet (Z = 0.00 -> 0.80 mm)
    for idx, (fx, fy) in enumerate([(-27.5, -31.5), (+27.5, -31.5), (-27.5, +39.0), (+27.5, +39.0)]):
        build_cylinder(f"R4_Foot_{idx}", (fx, fy, 0.42), 3.85, 0.84, "Z", mats["silicone"], root, segs=28)
        build_cylinder(f"R4_FootBezel_{idx}", (fx, fy, 0.78), 4.20, 0.40, "Z", mats["clutch"], root, segs=28)

    # 2. Continuous Heavy 3.0 mm Satin C360 Brass Weighted Base Plinth (Z = 0.80 -> 3.80 mm)
    brass_rings = [
        (x0 + 2.6, x1 - 2.6, y0 + 2.6, y1 - 2.6, 3.8, 3.8, 3.8, 3.8, Z_FEET_TOP),
        (x0 + 1.5, x1 - 1.5, y0 + 1.5, y1 - 1.5, 4.5, 4.5, 4.5, 4.5, 1.38),
        (x0 + 0.75, x1 - 0.75, y0 + 0.75, y1 - 0.75, 5.05, 5.05, 5.05, 5.05, 2.35),
        (x0 + 0.46, x1 - 0.46, y0 + 0.46, y1 - 0.46, 5.20, 5.20, 5.20, 5.20, Z_BRASS_TOP),
    ]
    build_lofted_rounded_slab("R4_WeightedBase_Brass", brass_rings, mats["brass"], parent=root, seg=12)

    # 3. Continuous 2.2 mm Smoky Translucent Polycarbonate Diffuser Rim (Z = 3.80 -> 6.00 mm)
    diff_rings = [
        (x0 + 0.46, x1 - 0.46, y0 + 0.46, y1 - 0.46, 5.20, 5.20, 5.20, 5.20, Z_BRASS_TOP - 0.02),
        (x0 + 0.36, x1 - 0.36, y0 + 0.36, y1 - 0.36, 5.28, 5.28, 5.28, 5.28, Z_BRASS_TOP + 0.30),
        (x0 + 0.36, x1 - 0.36, y0 + 0.36, y1 - 0.36, 5.28, 5.28, 5.28, 5.28, Z_DIFF_TOP - 0.30),
        (x0 + 0.46, x1 - 0.46, y0 + 0.46, y1 - 0.46, 5.20, 5.20, 5.20, 5.20, Z_DIFF_TOP + 0.02),
    ]
    build_lofted_rounded_slab("R4_DiffuserRim_PC", diff_rings, mats["diffuser"], parent=root, seg=12)

    # 4. Monolithic Space Black CNC 6061 Aluminum Unibody Lower Shell (75 x 88 mm, Z = 6.00 -> 25.00 mm)
    #    ZERO split seam at Y = 0!
    shell_rings = [
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.42, 5.20, 5.20, 5.20, 5.20, Z_DIFF_TOP),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.00, R_CORNER, R_CORNER, R_CORNER, R_CORNER, Z_DIFF_TOP + 0.55),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.00, R_CORNER, R_CORNER, R_CORNER, R_CORNER, DECK_H - 0.60),
        (x0 + 0.50, x1 - 0.50, y0 + 0.50, y1 - 0.50, 5.05, 5.05, 5.05, 5.05, DECK_H),
    ]
    unibody = build_lofted_rounded_slab(
        "R4_Alu_Unibody", shell_rings, mats["alu"], parent=root, seg=12, smooth_angle_deg=None
    )

    # Boolean cutouts on Unified CNC Unibody:
    # (a) Deep recessed 3-key MX well (58.0 x 20.4 mm, floor at Z = 12.75 mm, chamfered rim)
    well_cut = build_lofted_rounded_slab(
        "Cutter_Well",
        [
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 2.0, 2.0, 2.0, 2.0, WELL_FLOOR_Z),
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 2.0, 2.0, 2.0, 2.0, DECK_H - 0.55),
            (-WELL_W / 2 - 0.50, WELL_W / 2 + 0.50, WELL_Y_CENTER - WELL_D / 2 - 0.60, WELL_Y_CENTER + WELL_D / 2 + 0.50, 2.4, 2.4, 2.4, 2.4, DECK_H + 0.35),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(unibody, well_cut)

    # (b) Crisp MacBook Pro front center thumb-scoop notch (Y = -40.0, Z = 23.0..25.0 mm)
    scoop = make_stadium_prism("Cutter_ThumbScoop", 18.4, 3.8, 5.8, axis="Y")
    scoop.location = (0.0, mm(y0 + 0.7), mm(DECK_H - 0.15))
    apply_boolean_diff(unibody, scoop)

    # (c) Recessed Hinge Clutch Channel (X in [-28.5, +28.5], Y in [+1.2, +7.8], Z = 22.8..25.4 mm)
    clutch_cut = build_lofted_rounded_slab(
        "Cutter_HingeClutch",
        [
            (-28.5, 28.5, 1.2, 7.8, 1.2, 1.2, 1.2, 1.2, DECK_H - 2.2),
            (-28.5, 28.5, 1.2, 7.8, 1.2, 1.2, 1.2, 1.2, DECK_H + 0.6),
        ],
        None,
        parent=None,
        seg=6,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(unibody, clutch_cut)

    # (d) Left-Rear Twin USB-C Port Cutouts (X = -28.0 Host, X = -15.5 Hub P1, Y = +48.0, Z = 9.40 mm)
    for tag, ux in (("Host", USBC_HOST_X), ("HubP1", USBC_HUB1_X)):
        uc = make_stadium_prism(f"Cutter_RearUSBC_{tag}", 9.2, 3.4, 7.5, axis="Y")
        uc.location = (mm(ux), mm(y1 - 1.5), mm(USBC_Z))
        apply_boolean_diff(unibody, uc)

    es_uni = unibody.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_uni.split_angle = math.radians(34.0)
    es_uni.use_edge_angle = True

    # 5. Flush Rear Acoustic Crown (60.0 W x 40.0 D mm, Y in [+8.0, +48.0], Z = 25.00 -> 31.50 mm!)
    cx0, cx1 = -CROWN_W / 2.0, +CROWN_W / 2.0
    crown_rings = [
        (cx0 - 0.28, cx1 + 0.28, CROWN_Y0 - 0.12, CROWN_Y1 - 0.45, 1.8, 1.8, 4.2, 4.2, DECK_H - 0.10),
        (cx0 + 0.00, cx1 - 0.00, CROWN_Y0 + 0.00, CROWN_Y1 - 0.05, 1.8, 1.8, 4.2, 4.2, DECK_H + 0.35),
        (cx0 + 0.00, cx1 - 0.00, CROWN_Y0 + 0.00, CROWN_Y1 - 0.05, 1.8, 1.8, 4.2, 4.2, CROWN_H - 0.55),
        (cx0 + 0.50, cx1 - 0.50, CROWN_Y0 + 0.45, CROWN_Y1 - 0.55, 1.5, 1.5, 3.8, 3.8, CROWN_H),
    ]
    build_lofted_rounded_slab("R4_AcousticCrown", crown_rings, mats["alu"], parent=root, seg=12, smooth_angle_deg=35.0)

    # 6. Precision Micro-Drilled Top Speaker Dots on Rear Acoustic Crown!
    #    Centered over the PUI Audio AS03604MR-N50-R Ø36 mm upward-firing sealed chamber
    #    (and balanced cleanly across the crown top like Apple/Teenage Engineering micro-grilles).
    bm_dots = bmesh.new()
    # Clean symmetric precision dot matrix across crown top (X in [-21.0, +21.0], Y in [16.5, 39.5])
    # Circular outer acoustic boundary (or rounded stadium matrix) so it reads unmistakably crisp!
    pitch_x = 2.05
    pitch_y = 2.05
    for ri in range(-5, 6):
        hy = 28.0 + ri * pitch_y
        for ci in range(-10, 11):
            hx = ci * pitch_x
            # Rounded stadium boundary (44 x 23 mm) so dots frame the crown top with Apple precision
            dx = max(0.0, abs(hx) - 13.5)
            dy = max(0.0, abs(hy - 28.0) - 4.0)
            if math.hypot(dx, dy) <= 7.8:
                res = bmesh.ops.create_cone(
                    bm_dots,
                    cap_ends=True,
                    cap_tris=False,
                    segments=14,
                    radius1=mm(0.52),
                    radius2=mm(0.52),
                    depth=mm(0.16),
                )
                bmesh.ops.translate(bm_dots, vec=(mm(hx), mm(hy), mm(CROWN_H - 0.02)), verts=res["verts"])
    create_mesh_obj("R4_Crown_SpeakerDots", bm_dots, mats["acoustic_dark"], parent=root, smooth_angle_deg=35.0)

    # 7. Recessed Switch Plate Floor + 3x Real MX Switches + Subtle Backlighting + XDA Keycaps
    build_lofted_rounded_slab(
        "R4_WellFloor_Plate",
        [
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.9, 1.9, 1.9, 1.9, WELL_FLOOR_Z - 0.05),
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 1.9, 1.9, 1.9, 1.9, WELL_FLOOR_Z + 0.15),
        ],
        mats["clutch"],
        parent=root,
        seg=8,
    )

    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        # Real MX upper switch housing peeking inside the deep recessed well
        bm_sw = bmesh.new()
        bmesh.ops.create_cube(bm_sw, size=1.0)
        bmesh.ops.scale(bm_sw, vec=(mm(13.6), mm(13.6), mm(5.6)), verts=bm_sw.verts)
        bmesh.ops.translate(bm_sw, vec=(mm(kx), mm(WELL_Y_CENTER), mm(WELL_FLOOR_Z + 2.85)), verts=bm_sw.verts)
        create_mesh_obj(f"R4_MXSwitch_{idx}", bm_sw, mats["clutch"], parent=root, smooth_angle_deg=30.0)

        # Subtle icy-cyan/white MacBook-style per-key SMD backlight glow peeking cleanly around key skirt
        glow_rings = [
            (kx - 9.15, kx + 9.15, WELL_Y_CENTER - 9.15, WELL_Y_CENTER + 9.15, 1.6, 1.6, 1.6, 1.6, WELL_FLOOR_Z + 0.16),
            (kx - 9.15, kx + 9.15, WELL_Y_CENTER - 9.15, WELL_Y_CENTER + 9.15, 1.6, 1.6, 1.6, 1.6, WELL_FLOOR_Z + 1.35),
        ]
        build_lofted_rounded_slab(f"R4_KeyBacklight_{idx}", glow_rings, mats["key_glow"], parent=root, seg=6)

        # Subtle upper diffuser ring tucked inside keycap gap (Z = 20.1..20.7 mm)
        bm_gl = bmesh.new()
        outer_g = rounded_rect_2d(kx - 9.10, kx + 9.10, WELL_Y_CENTER - 9.10, WELL_Y_CENTER + 9.10, 1.7, 1.7, 1.7, 1.7, seg=6)
        inner_g = rounded_rect_2d(kx - 7.80, kx + 7.80, WELL_Y_CENTER - 7.80, WELL_Y_CENTER + 7.80, 1.5, 1.5, 1.5, 1.5, seg=6)
        ng = len(outer_g)
        ob = [bm_gl.verts.new((mm(x), mm(y), mm(20.0))) for x, y in outer_g]
        ot = [bm_gl.verts.new((mm(x), mm(y), mm(20.65))) for x, y in outer_g]
        ib = [bm_gl.verts.new((mm(x), mm(y), mm(20.0))) for x, y in inner_g]
        it = [bm_gl.verts.new((mm(x), mm(y), mm(20.65))) for x, y in inner_g]
        for i in range(ng):
            ni = (i + 1) % ng
            bm_gl.faces.new((ob[i], ob[ni], ot[ni], ot[i]))
            bm_gl.faces.new((it[i], it[ni], ib[ni], ib[i]))
            bm_gl.faces.new((ot[i], ot[ni], it[ni], it[i]))
            bm_gl.faces.new((ib[i], ib[ni], ob[ni], ob[i]))
        create_mesh_obj(f"R4_KeyHalo_{idx}", bm_gl, mats["key_glow"], parent=root, smooth_angle_deg=40.0)

        # Flush-recessed XDA PBT keycap (rim Z = 24.70 mm, +0.30 mm clear under closed lid!)
        build_xda_keycap(f"R4_Keycap_{idx}", kx, WELL_Y_CENTER, KEY_Z_BASE, mats, root, homing=(idx == 1))

    # 8. Left-Rear Twin USB-C Ports (Host + Hub Port 1 downstream)
    build_usbc_port("R4_USBC_Host", Vector((USBC_HOST_X, y1, USBC_Z)), facing_sign=+1.0, mats=mats, parent=root)
    build_usbc_port("R4_USBC_HubP1", Vector((USBC_HUB1_X, y1, USBC_Z)), facing_sign=+1.0, mats=mats, parent=root)

    # 9. Shifted Concealed 2x Southco ST-4A-8S-33 Hinges + 32 mm Hollow Center Clutch
    #    Center 32 mm matte-black hollow clutch sleeve (routes R = 3.0 mm RA-Cu dynamic FPC)
    build_cylinder("R4_HollowCenterClutch", (0.0, HINGE_AXIS_Y - 0.45, HINGE_AXIS_Z + 0.15), 2.70, 32.0, "X", mats["clutch"], root, segs=36)
    #    Concealed left/right anodized hinge knuckle collars housing the shifted ST-4A shafts
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"R4_HingeKnuckle_{tag}", (sgn * 21.8, HINGE_AXIS_Y - 0.45, HINGE_AXIS_Z + 0.15), 2.55, 11.4, "X", mats["alu"], root, segs=32)

    # 10. Razor-Bezel Folding Display Lid (60.0 W x 45.5 H x 6.50 mm THICK)
    lid_root = bpy.data.objects.new("R4_Lid_Root", None)
    bpy.context.collection.objects.link(lid_root)
    lid_root.parent = root
    lid_root.location = Vector((0.0, mm(PIVOT_Y), mm(PIVOT_Z)))

    lx0, lx1 = -LID_W / 2.0, +LID_W / 2.0
    ly0, ly1 = LID_Y_MIN_LOCAL, LID_Y_MAX_LOCAL

    # (a) Space Black CNC Aluminum Lid Shell
    lid_rings = [
        (lx0 + 0.50, lx1 - 0.50, ly0 + 0.45, ly1 - 0.50, 1.5, 1.5, 4.0, 4.0, LID_Z_BACK),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, 1.8, 1.8, 4.5, 4.5, LID_Z_BACK + 0.55),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, 1.8, 1.8, 4.5, 4.5, LID_Z_FRONT - 0.55),
        (lx0 + 0.35, lx1 - 0.35, ly0 + 0.35, ly1 - 0.35, 1.6, 1.6, 4.2, 4.2, LID_Z_FRONT - 0.16),
    ]
    build_lofted_rounded_slab("R4_Lid_AluShell", lid_rings, mats["alu"], parent=lid_root, seg=12, smooth_angle_deg=35.0)

    # (b) Subtle Glossy-on-Matte Debossed 'OwO' Top Lid Emblem (outer lid back!)
    bm_em = bmesh.new()
    ew, eh = 19.5, 9.75
    ey_c = 0.5 * (ly0 + ly1)
    v_bl = bm_em.verts.new((mm(-ew / 2), mm(ey_c + eh / 2), mm(LID_Z_BACK - 0.015)))
    v_br = bm_em.verts.new((mm(+ew / 2), mm(ey_c + eh / 2), mm(LID_Z_BACK - 0.015)))
    v_tr = bm_em.verts.new((mm(+ew / 2), mm(ey_c - eh / 2), mm(LID_Z_BACK - 0.015)))
    v_tl = bm_em.verts.new((mm(-ew / 2), mm(ey_c - eh / 2), mm(LID_Z_BACK - 0.015)))
    f_em = bm_em.faces.new((v_bl, v_br, v_tr, v_tl))
    uv_layer = bm_em.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_em.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv_co
    create_mesh_obj("R4_Lid_BackEmblem", bm_em, mats["lid_back"], parent=lid_root, smooth_angle_deg=None)

    # (c) Hollow Perimeter Elastomer Display Gasket Ring (contacts 25.0 mm deck flush at 0 deg)
    bm_gask = bmesh.new()
    g_out = rounded_rect_2d(lx0 + 0.90, lx1 - 0.90, ly0 + 0.90, ly1 - 0.90, 1.35, 1.35, 3.65, 3.65, seg=10)
    g_in = rounded_rect_2d(lx0 + 1.40, lx1 - 1.40, ly0 + 1.40, ly1 - 1.40, 1.10, 1.10, 3.20, 3.20, seg=10)
    ng = len(g_out)
    z_g0 = LID_Z_FRONT - 0.35
    z_g1 = LID_Z_FRONT
    gob = [bm_gask.verts.new((mm(x), mm(y), mm(z_g0))) for x, y in g_out]
    got = [bm_gask.verts.new((mm(x), mm(y), mm(z_g1))) for x, y in g_out]
    gib = [bm_gask.verts.new((mm(x), mm(y), mm(z_g0))) for x, y in g_in]
    git = [bm_gask.verts.new((mm(x), mm(y), mm(z_g1))) for x, y in g_in]
    for i in range(ng):
        ni = (i + 1) % ng
        bm_gask.faces.new((gob[i], gob[ni], got[ni], got[i]))
        bm_gask.faces.new((git[i], git[ni], gib[ni], gib[i]))
        bm_gask.faces.new((got[i], got[ni], git[ni], git[i]))
        bm_gask.faces.new((gib[i], gib[ni], gob[ni], gob[i]))
    create_mesh_obj("R4_Lid_Gasket", bm_gask, mats["silicone"], parent=lid_root, smooth_angle_deg=35.0)

    # (d) Edge-to-Edge Anti-Reflective Obsidian Cover Glass (57.2 x 42.7 mm, recessed 0.10 mm)
    glass_rings = [
        (lx0 + 1.38, lx1 - 1.38, ly0 + 1.38, ly1 - 1.38, 1.1, 1.1, 3.2, 3.2, LID_Z_FRONT - 0.34),
        (lx0 + 1.38, lx1 - 1.38, ly0 + 1.38, ly1 - 1.38, 1.1, 1.1, 3.2, 3.2, LID_Z_FRONT - 0.14),
        (lx0 + 1.52, lx1 - 1.52, ly0 + 1.52, ly1 - 1.52, 1.0, 1.0, 3.05, 3.05, LID_Z_FRONT - 0.10),
    ]
    build_lofted_rounded_slab("R4_Lid_CoverGlass", glass_rings, mats["black_glass"], parent=lid_root, seg=10)

    # (e) Exact 48.96 x 36.72 mm 2.41" 4:3 Emissive AMOLED Active Area (66.3% of lid!)
    bm_sc = bmesh.new()
    aw, ah = AMOLED_W, AMOLED_H
    z_sc = LID_Z_FRONT - 0.075
    v0 = bm_sc.verts.new((mm(-aw / 2), mm(AMOLED_Y_CENTER_LOCAL - ah / 2), mm(z_sc)))
    v1 = bm_sc.verts.new((mm(+aw / 2), mm(AMOLED_Y_CENTER_LOCAL - ah / 2), mm(z_sc)))
    v2 = bm_sc.verts.new((mm(+aw / 2), mm(AMOLED_Y_CENTER_LOCAL + ah / 2), mm(z_sc)))
    v3 = bm_sc.verts.new((mm(-aw / 2), mm(AMOLED_Y_CENTER_LOCAL + ah / 2), mm(z_sc)))
    f_sc = bm_sc.faces.new((v0, v1, v2, v3))
    uv_sc = bm_sc.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_sc.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_sc].uv = uv_co
    create_mesh_obj("R4_AMOLED_Active", bm_sc, mats["amoled"], parent=lid_root, smooth_angle_deg=None)

    # 11. Realistic Braided Matte-Black USB-C Cable attached to Host Port!
    build_braided_usbc_cable(mats, root)

    return root, lid_root


def set_lid_angle(lid_root, open_deg: float):
    lid_root.rotation_euler = Euler((math.radians(180.0 - open_deg), 0.0, 0.0), "XYZ")


# ---------------------------------------------------------------------------
# Realistic Desk Environment: Dark Charcoal Woven Felt Mat + Dark Walnut Desk
# ---------------------------------------------------------------------------
def build_desk_environment(mats: dict):
    env_root = bpy.data.objects.new("Desk_Environment_Root", None)
    bpy.context.collection.objects.link(env_root)

    # 1. Dark Walnut Wood Desk Top (Z = -3.20 mm top surface, extending wide into soft bokeh)
    walnut_rings = [
        (-1200.0, +1200.0, -700.0, +650.0, 12.0, 12.0, 12.0, 12.0, -28.0),
        (-1200.0, +1200.0, -700.0, +650.0, 12.0, 12.0, 12.0, 12.0, -4.4),
        (-1198.5, +1198.5, -698.5, +648.5, 11.0, 11.0, 11.0, 11.0, -3.20),
    ]
    build_lofted_rounded_slab("Desk_DarkWalnut", walnut_rings, mats["walnut_desk"], parent=env_root, seg=8)

    # 2. Dark Charcoal Woven Felt Desk Mat (top Z = 0.00 mm, thickness 3.20 mm)
    #    Positioned so its clean rounded back-left & rear edge reveals the dark walnut wood desk
    #    in creamy f/5.6 background bokeh while the OwO R4 + braided cable + right hand rest on felt!
    mx0, mx1 = -195.0, +390.0
    my0, my1 = -235.0, +135.0
    mat_rings = [
        (mx0 + 0.8, mx1 - 0.8, my0 + 0.8, my1 - 0.8, 13.5, 13.5, 13.5, 13.5, -3.20),
        (mx0 + 0.0, mx1 - 0.0, my0 + 0.0, my1 - 0.0, 14.0, 14.0, 14.0, 14.0, -2.50),
        (mx0 + 0.0, mx1 - 0.0, my0 + 0.0, my1 - 0.0, 14.0, 14.0, 14.0, 14.0, -0.55),
        (mx0 + 0.9, mx1 - 0.9, my0 + 0.9, my1 - 0.9, 13.4, 13.4, 13.4, 13.4, 0.00),
    ]
    build_lofted_rounded_slab("Desk_CharcoalFeltMat", mat_rings, mats["felt_mat"], parent=env_root, seg=14, smooth_angle_deg=45.0)

    # Subtle inset debossed stitch border on the felt mat (5.5 mm inset from mat edge)
    bm_st = bmesh.new()
    st_out = rounded_rect_2d(mx0 + 5.2, mx1 - 5.2, my0 + 5.2, my1 - 5.2, 10.2, 10.2, 10.2, 10.2, seg=12)
    st_in = rounded_rect_2d(mx0 + 5.9, mx1 - 5.9, my0 + 5.9, my1 - 5.9, 9.6, 9.6, 9.6, 9.6, seg=12)
    ns = len(st_out)
    ob = [bm_st.verts.new((mm(x), mm(y), mm(-0.08))) for x, y in st_out]
    ot = [bm_st.verts.new((mm(x), mm(y), mm(+0.06))) for x, y in st_out]
    ib = [bm_st.verts.new((mm(x), mm(y), mm(-0.08))) for x, y in st_in]
    it = [bm_st.verts.new((mm(x), mm(y), mm(+0.06))) for x, y in st_in]
    for i in range(ns):
        ni = (i + 1) % ns
        bm_st.faces.new((ob[i], ob[ni], ot[ni], ot[i]))
        bm_st.faces.new((it[i], it[ni], ib[ni], ib[i]))
        bm_st.faces.new((ot[i], ot[ni], it[ni], it[i]))
    create_mesh_obj("Desk_FeltMat_Stitch", bm_st, mats["felt_stitch"], parent=env_root, smooth_angle_deg=35.0)

    # 3. Apple-Keynote Warm-Cool Studio Lighting Rig (ZERO glare on pure-black OLED!)
    lights = {}

    def add_area_light(name, loc_mm, target_mm, size_x_mm, size_y_mm, energy, color, spread_deg=72.0):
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

    # Key: Warm-neutral left-grazing softbox (sculpts Space Black chamfers, PBT caps & woven felt; outside OLED specular!)
    add_area_light("Key_WarmLeft", (-400, -95, 310), (-5, 4, 24), 270, 170, 1.55, (1.00, 0.94, 0.87), spread_deg=66.0)

    # Fill: Cool architectural right-rear fill (subtle cool slate reflection on Space Black unibody)
    add_area_light("Fill_CoolRight", (390, 110, 260), (0, 6, 26), 290, 175, 0.82, (0.82, 0.91, 1.00), spread_deg=76.0)

    # Rim: Crisp overhead-rear strip light tracing razor-bezel lid, crown speaker dots, & braided USB-C cable!
    add_area_light("Rim_EdgeStrip", (-20, 255, 295), (-5, 16, 42), 360, 44, 2.55, (0.94, 0.97, 1.00), spread_deg=50.0)

    # Brass Accent: Low warm grazing strip waking up satin C360 brass Weighted Base against dark felt
    add_area_light("Accent_BrassLow", (-135, -255, 19), (0, -20, 2), 210, 26, 0.62, (1.00, 0.84, 0.62), spread_deg=44.0)

    # Overhead Sculpt: Positioned behind screen plane for zero glass glare, illuminates closed lid emblem & walnut desk
    add_area_light("Top_Sculpt", (-110, 65, 370), (-15, 18, 22), 260, 170, 0.35, (0.98, 0.96, 0.94), spread_deg=68.0)

    # Background Walnut Warm Kick: Subtle warm light catching the dark walnut wood edge in soft bokeh!
    add_area_light("Bg_WalnutWarm", (-240, 260, 150), (-140, 175, -3), 240, 110, 0.95, (1.00, 0.86, 0.70), spread_deg=75.0)

    return lights


def setup_camera(cam_obj, loc_mm, target_mm, focus_mm=None, lens_mm=68.0, fstop=5.6):
    cam_obj.location = Vector((mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2])))
    target = Vector((mm(target_mm[0]), mm(target_mm[1]), mm(target_mm[2])))
    direction = target - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens_mm
    cam_obj.data.sensor_width = 36.0
    cam_obj.data.clip_start = mm(2.0)
    cam_obj.data.clip_end = mm(6000.0)
    cam_obj.data.dof.use_dof = True
    if focus_mm is not None:
        focus_pt = Vector((mm(focus_mm[0]), mm(focus_mm[1]), mm(focus_mm[2])))
        cam_obj.data.dof.focus_distance = (focus_pt - cam_obj.location).length
    else:
        cam_obj.data.dof.focus_distance = direction.length
    cam_obj.data.dof.aperture_fstop = fstop


# ---------------------------------------------------------------------------
# Hand Asset Append & Evaluated Subsurf Collision / Fingertip Gap Audit
# ---------------------------------------------------------------------------
def append_and_verify_hand():
    """
    Append verified MediumRightHand from medium_hand.blend, align fingertips
    within < 0.25 mm of the 3 recessed XDA keycaps (Key 2 at (0, -20.6, dish Z = 24.25 mm)),
    and audit every Subsurf-evaluated vertex for 0 collisions!
    """
    bpy.ops.wm.append(
        directory=f"{HAND_BLEND}/Collection/",
        filename="MediumRightHand",
    )
    hand_root = bpy.data.objects["MediumRightHand_Root"]

    # Slightly enrich MediumHand_Skin tone so it never blows out pale under studio AgX key light
    skin_mat = bpy.data.materials.get("MediumHand_Skin")
    if skin_mat and skin_mat.node_tree:
        for node in skin_mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                # Keep authentic natural medium skin tone with realistic roughness & subtle warmth
                if not node.inputs["Base Color"].is_linked:
                    bc = node.inputs["Base Color"].default_value
                    node.inputs["Base Color"].default_value = (bc[0] * 0.78, bc[1] * 0.74, bc[2] * 0.70, 1.0)
                node.inputs["Roughness"].default_value = max(node.inputs["Roughness"].default_value, 0.44)
                node.inputs["Specular IOR Level"].default_value = 0.36
            elif node.type == "MIX" and node.data_type == "RGBA":
                # Darken linked skin color inputs gently (~0.80x) for photorealistic AgX exposure
                for idx in (6, 7):
                    if not node.inputs[idx].is_linked:
                        c = node.inputs[idx].default_value
                        node.inputs[idx].default_value = (c[0] * 0.80, c[1] * 0.76, c[2] * 0.72, 1.0)

    # Measured Middle fingertip in MediumRightHand at origin is Z = 27.73 mm (Index 27.80, Ring 27.74).
    # Our remediated R4 keycap spherical dish center is Z = 24.25 mm!
    # Target Middle fingertip at Z = 24.37 mm (+0.12 mm crisp contact, Index +0.19 mm, Ring +0.13 mm -> all < 0.25 mm!).
    z_offset_mm = (KEY_DISH_Z + 0.12) - 27.73  # -3.36 mm
    hand_root.location = (0.0, mm(WELL_Y_CENTER), mm(z_offset_mm))
    hand_root.rotation_euler = (0.0, 0.0, 0.0)

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    hand_obj = bpy.data.objects["MediumRightHand_Mesh"]
    eval_obj = hand_obj.evaluated_get(depsgraph)
    eval_mesh = eval_obj.to_mesh()
    mw = eval_obj.matrix_world

    verts_mm = [Vector((mw @ v.co) * 1000.0) for v in eval_mesh.vertices]
    eval_obj.to_mesh_clear()

    min_z_all = min(v.z for v in verts_mm)
    desk_hits = sum(1 for v in verts_mm if v.z < 0.0)

    key_centers = [(-KEY_PITCH, WELL_Y_CENTER), (0.0, WELL_Y_CENTER), (+KEY_PITCH, WELL_Y_CENTER)]
    tip_names = ["Index (Key 1)", "Middle (Key 2)", "Ring (Key 3)"]
    print("\n=== R4 MEDIUM RIGHT HAND COLLISION & CONTACT AUDIT ===")
    print(f"Hand root offset: (0.00, {WELL_Y_CENTER:.2f}, {z_offset_mm:.2f}) mm")
    print(f"Lowest hand vertex above felt mat (Z=0): Z = {min_z_all:.2f} mm (desk hits Z<0: {desk_hits})")

    for name, (kx, ky) in zip(tip_names, key_centers):
        local_z = [v.z for v in verts_mm if math.hypot(v.x - kx, v.y - ky) <= 4.5]
        tip_z = min(local_z) if local_z else 999.0
        gap = tip_z - KEY_DISH_Z
        print(f"  {name}: tip_z = {tip_z:.2f} mm | dish_z = {KEY_DISH_Z:.2f} mm | gap = {gap:+.2f} mm")

    # Check outer unified chassis collision (outside 58.0 x 20.4 mm key well, Z < 25.00 mm)
    body_hits = []
    for v in verts_mm:
        in_chassis_xy = (-W_CHASSIS / 2 <= v.x <= W_CHASSIS / 2) and (Y_FRONT <= v.y <= Y_REAR)
        in_well_xy = (-WELL_W / 2 - 0.5 <= v.x <= WELL_W / 2 + 0.5) and (
            WELL_Y_CENTER - WELL_D / 2 - 0.6 <= v.y <= WELL_Y_CENTER + WELL_D / 2 + 0.5
        )
        if in_chassis_xy and (not in_well_xy) and v.z < DECK_H:
            body_hits.append(v)

    front_lip_verts = [
        v.z for v in verts_mm
        if (-W_CHASSIS / 2 <= v.x <= W_CHASSIS / 2) and (Y_FRONT <= v.y <= WELL_Y_CENTER - WELL_D / 2 - 0.6)
    ]
    front_lip_min_z = min(front_lip_verts) if front_lip_verts else 999.0

    print(f"Front lip min Z (deck Z={DECK_H:.2f}): {front_lip_min_z:.2f} mm (clearance {front_lip_min_z - DECK_H:+.2f} mm)")
    print(f"Unified chassis body collisions: {len(body_hits)}")
    if body_hits:
        worst = min(body_hits, key=lambda v: v.z)
        print(f"  WARNING worst body hit: ({worst.x:.2f}, {worst.y:.2f}, {worst.z:.2f}) mm")
    print("======================================================\n")

    return hand_root


# ---------------------------------------------------------------------------
# Main Render Pipeline (3 Photorealistic 1280x720 Shots)
# ---------------------------------------------------------------------------
def main():
    reset_scene()

    amoled_png = generate_amoled_texture(os.path.join(TMP_DIR, "amoled_ui_r4.png"))
    emblem_png = generate_lid_emblem_texture(os.path.join(TMP_DIR, "lid_emblem_r4.png"))
    mats = build_materials(amoled_png, emblem_png)

    r4_root, lid_root = build_owo_r4_unibody(mats)
    lights = build_desk_environment(mats)

    cam_data = bpy.data.cameras.new("ProductCam")
    cam_obj = bpy.data.objects.new("ProductCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    blend_path = os.path.join(TMP_DIR, "r04_unified_mini_mbp.blend")

    # ------------------------------------------------------------------
    # SHOT 1: 01-hero-desk.png — Dramatic 3/4 Desk Hero Open @ 110 deg
    # ------------------------------------------------------------------
    set_lid_angle(lid_root, LID_OPEN_DEG)
    scene.view_settings.exposure = 0.14
    mats["amoled_bsdf"].inputs["Emission Strength"].default_value = 3.6
    mats["diffuser_bsdf"].inputs["Emission Color"].default_value = (0.18, 0.84, 1.00, 1.0)
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 2.35
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 6.4

    lights["Key_WarmLeft"].data.energy = 1.85
    lights["Fill_CoolRight"].data.energy = 0.96
    lights["Rim_EdgeStrip"].data.energy = 2.95
    lights["Accent_BrassLow"].data.energy = 0.86
    lights["Top_Sculpt"].data.energy = 0.36
    lights["Bg_WalnutWarm"].data.energy = 1.35

    setup_camera(
        cam_obj,
        loc_mm=(-176.0, -234.0, 140.0),
        target_mm=(-8.0, 4.0, 31.0),
        focus_mm=(-4.0, -14.0, 26.0),
        lens_mm=54.0,
        fstop=5.6,
    )
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    scene.render.filepath = os.path.join(OUT_DIR, "01-hero-desk.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 3 (rendered before appending hand): 03-folded-closed.png
    # FOLDED FLAT SHUT (31.5 mm Space Black monolith, standby cyan rim!)
    # ------------------------------------------------------------------
    set_lid_angle(lid_root, 0.0)
    scene.view_settings.exposure = 0.14
    mats["amoled_bsdf"].inputs["Emission Strength"].default_value = 0.0
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 0.0
    mats["diffuser_bsdf"].inputs["Emission Color"].default_value = (0.14, 0.76, 1.00, 1.0)
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 1.45

    lights["Key_WarmLeft"].data.energy = 1.65
    lights["Fill_CoolRight"].data.energy = 1.05
    lights["Rim_EdgeStrip"].data.energy = 3.15
    lights["Accent_BrassLow"].data.energy = 0.90
    lights["Top_Sculpt"].data.energy = 1.05
    lights["Bg_WalnutWarm"].data.energy = 1.40

    setup_camera(
        cam_obj,
        loc_mm=(-172.0, -220.0, 118.0),
        target_mm=(-8.0, 6.0, 16.0),
        focus_mm=(-4.0, -10.0, 22.0),
        lens_mm=55.0,
        fstop=5.6,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "03-folded-closed.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # SHOT 2: 02-hand-in-use.png — Seated-Perspective 3/4 w/ MediumRightHand
    # ------------------------------------------------------------------
    set_lid_angle(lid_root, LID_OPEN_DEG)
    scene.view_settings.exposure = -0.02
    mats["amoled_bsdf"].inputs["Emission Strength"].default_value = 4.1
    mats["key_glow_bsdf"].inputs["Emission Strength"].default_value = 7.0
    mats["diffuser_bsdf"].inputs["Emission Color"].default_value = (0.18, 0.84, 1.00, 1.0)
    mats["diffuser_bsdf"].inputs["Emission Strength"].default_value = 2.55

    append_and_verify_hand()

    lights["Key_WarmLeft"].data.energy = 1.38
    lights["Fill_CoolRight"].data.energy = 0.82
    lights["Rim_EdgeStrip"].data.energy = 2.75
    lights["Accent_BrassLow"].data.energy = 0.75
    lights["Top_Sculpt"].data.energy = 0.30
    lights["Bg_WalnutWarm"].data.energy = 1.45

    # Natural seated-user left-3/4 angle: unobstructed AMOLED, crisp fingertip-to-key contact,
    # braided rear USB-C cable & dark charcoal felt mat -> walnut wood desk edge in f/5.6 bokeh!
    setup_camera(
        cam_obj,
        loc_mm=(-274.0, -218.0, 238.0),
        target_mm=(-6.0, -16.0, 29.0),
        focus_mm=(-4.0, -16.0, 27.0),
        lens_mm=52.0,
        fstop=5.6,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "02-hand-in-use.png")
    bpy.ops.render.render(write_still=True)

    print("ALL 3 BUILDABLE R4 RENDERS COMPLETE:", OUT_DIR)


if __name__ == "__main__":
    main()
