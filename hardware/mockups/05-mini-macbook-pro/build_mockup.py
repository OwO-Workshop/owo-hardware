"""
OwO Terminal + OwO Pad — Concept E: "Mini 3-Key MacBook Pro"
Blender 5.2 LTS Cycles (Apple Silicon METAL) procedural CAD-grade mockup generator.

Outputs (1280x720 PNG, 64 samples + denoising, AgX Medium High Contrast):
  1. docs/mockups/05-mini-macbook-pro/01-hero-docked.png
  2. docs/mockups/05-mini-macbook-pro/02-detached-pogo.png
  3. docs/mockups/05-mini-macbook-pro/03-rear-io-acoustics.png
  4. docs/mockups/05-mini-macbook-pro/04-side-profile.png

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
REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
OUT_DIR = os.path.join(REPO_ROOT, "docs/mockups/05-mini-macbook-pro")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-05")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Shared Millimeter Dimensions
# ---------------------------------------------------------------------------
W_SHARED = 75.0           # Shared unibody width (Pad + Terminal base + lid)

# OwO Pad (front detachable keyboard deck: Y in [-56.6, 0.0])
PAD_D = 56.6
PAD_H = 20.0
PAD_R_FRONT = 6.0
PAD_R_REAR = 1.0

# OwO Terminal rear unibody base (Y in [0.0, +62.0])
TERM_D = 62.0
TERM_H_FRONT = 20.0       # Flush match to OwO Pad at Y = 0
TERM_H_REAR = 24.0        # Rear acoustic/hinge deck height
TERM_R_FRONT = 1.0
TERM_R_REAR = 6.0

# Shared vertical stack (aligned across Pad & Terminal for continuous horizon!)
Z_FEET_TOP = 1.0          # 1.0 mm desk gap via circular MacBook silicone feet
Z_BRASS_TOP = 4.5         # 3.5 mm visible satin-brass plinth (4.5 mm internal on Terminal)
Z_DIFF_TOP = 6.7          # 2.2 mm smoky polycarbonate RGB Diffuser Rim

# Keyboard well & XDA keycaps on OwO Pad
WELL_W = 59.0
WELL_D = 21.0
WELL_DEPTH = 1.5          # Floor at Z = 18.5 mm
WELL_Y_CENTER = -23.0     # Leaves 23.1 mm front palm rest, 12.5 mm rear border
KEY_PITCH = 19.05
KEY_BASE = 18.1
KEY_H = 8.6               # Base at Z = 19.2 -> Top at Z = 27.8 mm

# Magnetic Pogo Dock & Pad Rear I/O (at Y = 0.0 seam)
POGO_Z = 12.2
POGO_PITCH = 2.54
MAG_X = 15.5              # Symmetric ±15.5 mm (3.4 mm CNC wall clearance from Pad USB-C!)
MAG_DIA = 6.0
PAD_USBC_X = -26.5        # Clear of left magnet (-15.5 ± 3.0) with solid 3.4 mm web

# Sculpted MacBook Clamshell Hinge & Razor-Thin Display Lid
HINGE_W = 52.0
HINGE_DIA = 9.0
HINGE_Y = 54.5
HINGE_Z = 23.0

LID_W = 75.0
LID_H = 54.0
LID_THICK = 7.5           # Razor-thin 7.5 mm CNC Space Black aluminum lid
LID_OPEN_DEG = 108.0      # 108° open laptop angle -> 18° reclined back from vertical
LID_RECLINE_RAD = math.radians(LID_OPEN_DEG - 90.0)  # 18°
LID_ORIGIN = Vector((0.0, mm(53.5), mm(23.5)))       # Bottom-center front glass anchor

# 2.41" 4:3 AMOLED active area (48.96 x 36.72 mm)
AMOLED_W = 48.96
AMOLED_H = 36.72
AMOLED_H_CENTER = 28.0    # Local height center on 54 mm lid (bottom at 9.64 mm -> Z ~ 32.7 mm)


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & Crisp Procedural 1200x900 AMOLED UI Generator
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
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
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
    "s": ["00000", "00000", "01111", "10000", "01110", "00001", "11110"],
    "u": ["00000", "00000", "10001", "10001", "10001", "10011", "01101"],
    "w": ["00000", "00000", "10001", "10001", "10101", "10101", "01010"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def generate_amoled_texture(path: str) -> str:
    """Generate a crisp 1200x900 (2x Retina of 600x450) dark-mode OwO OS AMOLED UI."""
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
        # Sample dense points along elliptical arc and stamp smooth discs
        n = 140
        for i in range(n + 1):
            t = math.radians(a0_deg + (a1_deg - a0_deg) * (i / n))
            px = cx + rx * math.cos(t)
            py = cy + ry * math.sin(t)
            if glow_color is not None and i % 4 == 0:
                add_glow(px, py, thickness * 2.4, thickness * 2.4, glow_color, 0.025)
            add_circle(px, py, thickness, color, feather=1.8)

    def draw_text(text, x0, y0, scale, color, spacing=1):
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
                        # Slight crisp rounding by inset 0.5px on large scales
                        img[max(0, py0):min(H, py1), max(0, px0):min(W, px1)] = color
            cursor_x += (5 + spacing) * scale

    # 1. Pure #000000 OLED canvas with ultra-subtle cyan ambient aura behind OwO face
    add_glow(600, 415, 360, 200, (0.04, 0.22, 0.30), 0.35)

    # 2. Top macOS-inspired minimal menu bar (y = 0..86)
    img[0:86, :] = (0.032, 0.042, 0.060)
    img[85:88, :] = (0.10, 0.16, 0.22)

    # Traffic lights (muted macOS red / amber / green)
    add_circle(54, 43, 12.5, (0.94, 0.34, 0.31), feather=1.5)
    add_circle(96, 43, 12.5, (0.95, 0.72, 0.20), feather=1.5)
    add_circle(138, 43, 12.5, (0.20, 0.78, 0.34), feather=1.5)

    # Subtle top-right "OwO OS" + green live dot
    add_circle(935, 43, 7.5, (0.25, 0.96, 0.65), feather=1.5)
    add_glow(935, 43, 22, 22, (0.15, 0.85, 0.55), 0.45)
    draw_text("OwO OS", 965, 25, 5.2, (0.76, 0.93, 1.00), spacing=1.2)

    # 3. Charming Glowing Pixel-Art / Vector OwO Face:  ( ^ ◡ ^ )
    face_cy = 405
    cyan_bright = (0.72, 0.96, 1.00)
    white_core = (0.94, 0.99, 1.00)
    cyan_glow = (0.18, 0.78, 1.00)

    # Outer parentheses "(" and ")"
    draw_arc(285, face_cy, 62, 130, 122, 238, 14.0, cyan_bright, cyan_glow)
    draw_arc(915, face_cy, 62, 130, -58, 58, 14.0, cyan_bright, cyan_glow)

    # Happy curved eyes "^" and "^" (inverted U arches)
    draw_arc(435, face_cy + 14, 58, 56, 200, 340, 15.5, white_core, cyan_glow)
    draw_arc(765, face_cy + 14, 58, 56, 200, 340, 15.5, white_core, cyan_glow)

    # Cute glowing smile "◡"
    draw_arc(600, face_cy + 20, 62, 54, 22, 158, 14.5, cyan_bright, cyan_glow)

    # Soft rosy-cyan pixel cheek blushes
    add_glow(355, face_cy + 78, 42, 24, (0.35, 0.72, 1.00), 0.50)
    add_glow(845, face_cy + 78, 42, 24, (0.35, 0.72, 1.00), 0.50)
    add_circle(355, face_cy + 78, 11.0, (0.45, 0.86, 1.00), feather=2.5, alpha=0.85)
    add_circle(845, face_cy + 78, 11.0, (0.45, 0.86, 1.00), feather=2.5, alpha=0.85)

    # 4. Crisp Terminal Status Pill at Bottom: "> claude: shipping..."
    add_rounded_rect(
        58, 692, 1142, 828, 22.0,
        color=(0.030, 0.050, 0.078),
        border_w=2.6,
        border_color=(0.16, 0.40, 0.54),
    )

    # Prompt ">" in bright cyan
    draw_text(">", 96, 737, 6.4, (0.28, 0.90, 1.00), spacing=1.2)
    # "claude: shipping..." in crisp icy white-cyan monospace
    draw_text("claude: shipping...", 154, 737, 6.4, (0.90, 0.98, 1.00), spacing=1.6)
    # Glowing terminal block cursor
    img[733:787, 1020:1050] = (0.35, 0.94, 1.00)
    add_glow(1035, 760, 32, 32, (0.20, 0.85, 1.00), 0.55)

    # Convert to uint8 RGBA
    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def generate_lid_emblem_texture(path: str) -> str:
    """Generate a subtle minimal high-res 'OwO' emblem mask for the rear Space Black lid."""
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

    # Geometric crisp "O w O" minimal emblem (apple-style dark gloss on matte)
    mask = np.maximum(mask, ring(320, 256, 76, 52))
    mask = np.maximum(mask, ring(704, 256, 76, 52))
    # Minimal "w"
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

    # Moody dark studio world with subtle vertical horizon gradient (so Space Black lid silhouette pops!)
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
    ramp.color_ramp.elements[0].color = (0.022, 0.027, 0.036, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.006, 0.008, 0.012, 1.0)
    nt.links.new(tex_c.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.45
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

    # 1. Space Black CNC Bead-Blasted Anodized 6061 Aluminum (#16181C)
    m, nt, bsdf, _ = new_mat("SpaceBlack_Alu")
    bsdf.inputs["Base Color"].default_value = (0.024, 0.027, 0.034, 1.0)  # Deep M4 Space Black (#16181C)
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Roughness"].default_value = 0.29
    bsdf.inputs["Specular IOR Level"].default_value = 0.52
    bsdf.inputs["Coat Weight"].default_value = 0.06
    bsdf.inputs["Coat Roughness"].default_value = 0.24
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1800.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.6
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.00005
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu"] = m

    # 2. Rear Lid Space Black Aluminum w/ Subtle Glossy Dark 'OwO' Debossed Emblem
    m, nt, bsdf, _ = new_mat("SpaceBlack_LidBack")
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.58
    tex_img = nt.nodes.new("ShaderNodeTexImage")
    img_emb = bpy.data.images.load(emblem_png)
    img_emb.colorspace_settings.name = "Non-Color"
    tex_img.image = img_emb
    tex_img.extension = "CLIP"
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex_img.inputs["Vector"])

    # Mix Base Color: subtle tonal shift on debossed Space Black 'OwO' emblem
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (0.024, 0.027, 0.034, 1.0)
    mix_col.inputs[7].default_value = (0.055, 0.062, 0.075, 1.0)
    nt.links.new(tex_img.outputs["Color"], mix_col.inputs[0])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    # Mix Roughness: 0.29 bead-blasted alu vs 0.06 glossy dark emblem (classic Space Black MacBook logo!)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.29
    mr.inputs["To Max"].default_value = 0.06
    nt.links.new(tex_img.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Subtle Coat Weight on emblem
    mc = nt.nodes.new("ShaderNodeMapRange")
    mc.inputs["To Min"].default_value = 0.06
    mc.inputs["To Max"].default_value = 0.75
    nt.links.new(tex_img.outputs["Color"], mc.inputs["Value"])
    nt.links.new(mc.outputs["Result"], bsdf.inputs["Coat Weight"])

    # Crisp subtle deboss bump
    bump_e = nt.nodes.new("ShaderNodeBump")
    bump_e.invert = True
    bump_e.inputs["Strength"].default_value = 0.28
    bump_e.inputs["Distance"].default_value = 0.00022
    nt.links.new(tex_img.outputs["Color"], bump_e.inputs["Height"])
    nt.links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])
    mats["lid_back"] = m

    # 3. Jet-Black Recessed Keyboard Well / Hinge Barrel (ultra-matte MacBook clutch)
    m, nt, bsdf, _ = new_mat("JetBlack_Clutch")
    bsdf.inputs["Base Color"].default_value = (0.012, 0.013, 0.017, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Specular IOR Level"].default_value = 0.45
    mats["clutch"] = m

    # 4. Satin C360 Brass Weighted Base Plinth
    m, nt, bsdf, _ = new_mat("SatinBrass_Base")
    bsdf.inputs["Base Color"].default_value = (0.52, 0.38, 0.17, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.95
    bsdf.inputs["Roughness"].default_value = 0.27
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

    # 5. Smoky Translucent Polycarbonate RGB Diffuser Rim (subtle icy-cyan/white glow)
    m, nt, bsdf, _ = new_mat("SmokyPC_Diffuser")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.09, 0.12, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["IOR"].default_value = 1.58
    bsdf.inputs["Transmission Weight"].default_value = 0.42
    bsdf.inputs["Emission Color"].default_value = (0.24, 0.84, 1.00, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.75
    mats["diffuser"] = m

    # 6. Matte-Black PBT Keycaps (XDA profile — deep stealth non-metallic PBT grain)
    m, nt, bsdf, _ = new_mat("MatteBlack_PBT")
    bsdf.inputs["Base Color"].default_value = (0.005, 0.006, 0.008, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.62
    bsdf.inputs["Specular IOR Level"].default_value = 0.16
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

    # 7. Per-Key Backlit Glow Ring (crisp white-cyan MacBook key backlight peeking under caps)
    m, nt, bsdf, _ = new_mat("Key_Backlight")
    bsdf.inputs["Base Color"].default_value = (0.75, 0.94, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = (0.58, 0.92, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 5.8
    mats["key_glow"] = m

    # 8. Matte-Black Silicone Feet & Display Gasket
    m, nt, bsdf, _ = new_mat("Silicone_Black")
    bsdf.inputs["Base Color"].default_value = (0.010, 0.011, 0.013, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.74
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
    mats["silicone"] = m

    # 9. Glossy Black Edge-to-Edge Cover Glass (controlled low-glare obsidian black glass)
    m, nt, bsdf, _ = new_mat("Display_BlackGlass")
    bsdf.inputs["Base Color"].default_value = (0.002, 0.003, 0.004, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.48
    bsdf.inputs["Specular IOR Level"].default_value = 0.24
    bsdf.inputs["Coat Weight"].default_value = 0.42
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    mats["black_glass"] = m

    # 10. Emissive 600x450 AMOLED Display Surface (Emission Strength = 3.2)
    m, nt, bsdf, _ = new_mat("AMOLED_Screen")
    bsdf.inputs["Base Color"].default_value = (0.001, 0.001, 0.002, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    bsdf.inputs["Coat Weight"].default_value = 0.30
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(amoled_png)
    tex.image = img
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.2
    mats["amoled"] = m

    # 11. Gold-Plated Mill-Max Pogo Pins & Target Pads
    m, nt, bsdf, _ = new_mat("MillMax_Gold")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.72, 0.24, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.16
    mats["gold"] = m

    # 12. Brushed Nickel-Plated N52 Alignment Magnets
    m, nt, bsdf, _ = new_mat("N52_Nickel")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.78, 0.81, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.20
    mats["nickel"] = m

    # 13. Stainless Steel USB-C Shroud
    m, nt, bsdf, _ = new_mat("USBC_Steel")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.60, 0.63, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.24
    mats["steel"] = m

    # 14. Acoustic Grille Interior Dark Mesh / Micro-Drilled Hole Interior
    m, nt, bsdf, _ = new_mat("Acoustic_Dark")
    bsdf.inputs["Base Color"].default_value = (0.005, 0.006, 0.008, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.10
    mats["acoustic_dark"] = m

    # 15. Matte Dark Graphite Desk Plane (#121418)
    m, nt, bsdf, _ = new_mat("Desk_Graphite")
    bsdf.inputs["Base Color"].default_value = (0.0055, 0.0065, 0.0085, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.66
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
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
# Geometry Helpers (Clean BMesh Extrusions, Rounded Rects & Lofted Profiles)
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
    # Corners: front-left (x0, y0), front-right (x1, y0), rear-right (x1, y1), rear-left (x0, y1)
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


def create_mesh_obj(name: str, bm: bmesh.types.BMesh, mat, parent=None, smooth_angle_deg: float = 35.0):
    mesh = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    # Smooth shading on faces with sharp creases where angle > threshold via edge split or per-face smooth
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent

    # Add WeightedNormal + EdgeSplit? Wait: EdgeSplit creates crisp machined chamfers on Blender 5.2
    # without needing removed use_auto_smooth!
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
    """
    Build a watertight lofted rounded-rectangle slab from a list of rings:
      rings_spec = [(x0, x1, y0, y1, r_fl, r_fr, r_rr, r_rl, z_fn_or_float), ...]
    where z can be a float (constant Z) or callable f(x, y) -> z (in mm).
    """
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
        r0 = rings[ri]
        r1 = rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    # Bottom cap (reversed for downward normal)
    bm.faces.new(list(reversed(rings[0])))
    # Top cap
    bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=smooth_angle_deg)


def apply_boolean_diff(target_obj, cutter_obj):
    """Apply exact boolean difference and remove cutter object cleanly."""
    mod = target_obj.modifiers.new(name="BoolDiff", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)


def make_stadium_prism(name: str, w_mm: float, h_mm: float, depth_mm: float, axis="Y"):
    """Create a rounded stadium/pill prism centered at origin (for USB-C cutouts, slots, thumb scoop)."""
    bm = bmesh.new()
    r = min(w_mm, h_mm) * 0.49
    pts = rounded_rect_2d(-w_mm / 2, w_mm / 2, -h_mm / 2, h_mm / 2, r, r, r, r, seg=6)
    v0 = []
    v1 = []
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


def build_usbc_port(name: str, center_mm: Vector, facing_sign: float, mats: dict, parent):
    """
    Build realistic recessed USB-C receptacle (stainless shroud + centered tongue + gold pins).
    facing_sign: +1 for +Y rear face, -1 for -Y front face.
    """
    cx, cy, cz = center_mm.x, center_mm.y, center_mm.z
    # Outer stainless stadium shell inset slightly inside the cutout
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

    # Dark cavity backplate & centered PCB tongue
    bm_t = bmesh.new()
    bmesh.ops.create_cube(bm_t, size=1.0)
    bmesh.ops.scale(bm_t, vec=(mm(6.4), mm(3.6), mm(0.65)), verts=bm_t.verts)
    bmesh.ops.translate(bm_t, vec=(mm(cx), mm(cy - facing_sign * 2.4), mm(cz)), verts=bm_t.verts)
    create_mesh_obj(f"{name}_Tongue", bm_t, mats["clutch"], parent=parent, smooth_angle_deg=30.0)

    # Tiny gold contact strip along tongue
    bm_g = bmesh.new()
    bmesh.ops.create_cube(bm_g, size=1.0)
    bmesh.ops.scale(bm_g, vec=(mm(5.4), mm(1.2), mm(0.72)), verts=bm_g.verts)
    bmesh.ops.translate(bm_g, vec=(mm(cx), mm(cy - facing_sign * 1.3), mm(cz)), verts=bm_g.verts)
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
    """Build circular MacBook Pro silicone feet (Z = 0.0 -> 1.0 mm) with dark anodized ring."""
    for idx, (fx, fy) in enumerate(positions_xy):
        # Silicone foot pad
        build_cylinder(f"{prefix}_Foot_{idx}", (fx, fy, 0.52), 4.0, 1.04, "Z", mats["silicone"], parent, segs=28)
        # Subtle metallic retaining ring at Z = 0.7 -> 1.15
        build_cylinder(f"{prefix}_FootRing_{idx}", (fx, fy, 0.95), 4.35, 0.5, "Z", mats["clutch"], parent, segs=28)


def build_xda_keycap(name: str, cx_mm: float, cy_mm: float, z_base_mm: float, mats: dict, parent, homing: bool = False):
    """
    Build an authentic sculpted XDA PBT keycap (18.1 x 18.1 mm base, 8.6 mm tall)
    with gentle taper to 14.0 mm top and subtle spherical finger dish.
    """
    bm = bmesh.new()
    # Profile stations: (half_size_mm, corner_r_mm, z_offset_mm)
    stations = [
        (9.05, 1.4, 0.00),
        (9.00, 1.45, 0.45),
        (8.45, 1.65, 3.20),
        (7.70, 1.95, 6.40),
        (7.20, 2.20, 8.05),
        (6.85, 2.30, 8.52),
        (6.35, 2.15, 8.60),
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

    # Bottom cap
    bm.faces.new(list(reversed(rings[0])))

    # Spherical dish top (2 concentric inner rings + center vertex depressed by 0.55 mm)
    dish_rings = [
        (4.3, 1.5, 8.32),
        (2.0, 0.7, 8.10),
    ]
    prev_ring = rings[-1]
    for hs, cr, dz in dish_rings:
        pts = rounded_rect_2d(-hs, hs, -hs, hs, cr, cr, cr, cr, seg=seg)
        rv = [bm.verts.new((mm(cx_mm + x), mm(cy_mm + y), mm(z_base_mm + dz))) for x, y in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], rv[ni], rv[i]))
        prev_ring = rv

    v_center = bm.verts.new((mm(cx_mm), mm(cy_mm), mm(z_base_mm + 8.02)))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], v_center))

    create_mesh_obj(name, bm, mats["pbt"], parent=parent, smooth_angle_deg=48.0)

    # Subtle tactile homing bar on center keycap
    if homing:
        bm_h = bmesh.new()
        bmesh.ops.create_cube(bm_h, size=1.0)
        bmesh.ops.scale(bm_h, vec=(mm(4.2), mm(0.55), mm(0.30)), verts=bm_h.verts)
        bmesh.ops.translate(bm_h, vec=(mm(cx_mm), mm(cy_mm - 3.6), mm(z_base_mm + 8.22)), verts=bm_h.verts)
        create_mesh_obj(f"{name}_Homing", bm_h, mats["pbt"], parent=parent, smooth_angle_deg=30.0)


# ---------------------------------------------------------------------------
# Build Assembly 1: OwO Pad (Front Detachable Keyboard Deck)
# ---------------------------------------------------------------------------
def build_owo_pad(mats: dict):
    pad_root = bpy.data.objects.new("OwO_Pad_Root", None)
    bpy.context.collection.objects.link(pad_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = -PAD_D, 0.0

    # 1. Circular MacBook-style black silicone feet (Z = 0.0 -> 1.0)
    build_macbook_feet(
        "Pad",
        [(-27.0, -47.0), (27.0, -47.0), (-27.0, -9.5), (27.0, -9.5)],
        mats,
        pad_root,
    )

    # 2. Satin-Brass Weighted Base with MacBook underside curved belly (Z = 1.0 -> 4.5)
    brass_rings = [
        (x0 + 2.8, x1 - 2.8, y0 + 2.8, y1 - 1.2, 4.2, 4.2, 0.8, 0.8, 1.00),
        (x0 + 1.8, x1 - 1.8, y0 + 1.8, y1 - 0.7, 4.8, 4.8, 0.9, 0.9, 1.55),
        (x0 + 0.9, x1 - 0.9, y0 + 0.9, y1 - 0.35, 5.4, 5.4, 0.95, 0.95, 2.65),
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.2, 5.65, 5.65, 1.0, 1.0, 4.50),
    ]
    build_lofted_rounded_slab("Pad_WeightedBase", brass_rings, mats["brass"], parent=pad_root, seg=10)

    # 3. Smoky Translucent Polycarbonate RGB Diffuser Rim (Z = 4.5 -> 6.7, inset 0.4 mm)
    diff_rings = [
        (x0 + 0.50, x1 - 0.50, y0 + 0.50, y1 - 0.25, 5.65, 5.65, 1.0, 1.0, 4.48),
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.20, 5.72, 5.72, 1.0, 1.0, 4.85),
        (x0 + 0.42, x1 - 0.42, y0 + 0.42, y1 - 0.20, 5.72, 5.72, 1.0, 1.0, 6.35),
        (x0 + 0.50, x1 - 0.50, y0 + 0.50, y1 - 0.25, 5.65, 5.65, 1.0, 1.0, 6.72),
    ]
    build_lofted_rounded_slab("Pad_DiffuserRim", diff_rings, mats["diffuser"], parent=pad_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Top Shell (Z = 6.7 -> 20.0)
    shell_rings = [
        (x0 + 0.45, x1 - 0.45, y0 + 0.45, y1 - 0.15, 5.65, 5.65, 1.0, 1.0, 6.70),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.05, PAD_R_FRONT, PAD_R_FRONT, PAD_R_REAR, PAD_R_REAR, 7.25),
        (x0 + 0.00, x1 - 0.00, y0 + 0.00, y1 - 0.05, PAD_R_FRONT, PAD_R_FRONT, PAD_R_REAR, PAD_R_REAR, 19.35),
        (x0 + 0.55, x1 - 0.55, y0 + 0.55, y1 - 0.45, 5.55, 5.55, 0.85, 0.85, 20.00),
    ]
    pad_shell = build_lofted_rounded_slab("Pad_AluShell", shell_rings, mats["alu"], parent=pad_root, seg=10, smooth_angle_deg=None)

    # Boolean cutouts on Pad CNC shell:
    # (a) Crisp recessed keyboard well (59.0 x 21.0 x 1.5 mm deep, floor at Z = 18.5 mm)
    well_cut = build_lofted_rounded_slab(
        "Cutter_Well",
        [
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 2.2, 2.2, 2.2, 2.2, 18.50),
            (-WELL_W / 2, WELL_W / 2, WELL_Y_CENTER - WELL_D / 2, WELL_Y_CENTER + WELL_D / 2, 2.2, 2.2, 2.2, 2.2, 19.65),
            (-WELL_W / 2 - 0.35, WELL_W / 2 + 0.35, WELL_Y_CENTER - WELL_D / 2 - 0.35, WELL_Y_CENTER + WELL_D / 2 + 0.35, 2.5, 2.5, 2.5, 2.5, 20.20),
        ],
        None,
        parent=None,
        seg=8,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(pad_shell, well_cut)

    # (b) Iconic MacBook Pro front center thumb-scoop notch at Y = -56.6 mm, Z = 18.1..20.3 mm
    scoop = make_stadium_prism("Cutter_ThumbScoop", 18.0, 3.6, 5.2, axis="Y")
    scoop.location = (0.0, mm(y0 + 0.6), mm(19.95))
    apply_boolean_diff(pad_shell, scoop)

    # (c) Rear standalone USB-C cutout at X = -26.5 mm, Y = 0.0, Z = 12.2 mm
    usbc_cut = make_stadium_prism("Cutter_PadUSBC", 9.2, 3.4, 7.0, axis="Y")
    usbc_cut.location = (mm(PAD_USBC_X), mm(y1 - 1.5), mm(POGO_Z))
    apply_boolean_diff(pad_shell, usbc_cut)

    # (d) Rear pogo insulator pocket (13.4 x 4.8 mm at X = 0, Y = 0, Z = 12.2 mm)
    pogo_cut = make_stadium_prism("Cutter_PadPogo", 13.4, 4.8, 3.5, axis="Y")
    pogo_cut.location = (0.0, mm(y1 - 0.8), mm(POGO_Z))
    apply_boolean_diff(pad_shell, pogo_cut)

    # (e) Flanking N52 magnet counterbores at X = ±15.5 mm, Z = 12.2 mm
    for sgn, tag in ((-1, "L"), (1, "R")):
        mc = build_cylinder(f"Cutter_PadMag_{tag}", (sgn * MAG_X, y1 - 0.8, POGO_Z), MAG_DIA / 2 + 0.15, 3.0, "Y", None, None, segs=28)
        apply_boolean_diff(pad_shell, mc)

    es_pad = pad_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_pad.split_angle = math.radians(34.0)
    es_pad.use_edge_angle = True

    # 5. Jet-Black Anodized Keyboard Well Floor Liner (Z = 18.5 -> 18.62 mm)
    well_floor = build_lofted_rounded_slab(
        "Pad_WellFloor",
        [
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 2.1, 2.1, 2.1, 2.1, 18.45),
            (-WELL_W / 2 + 0.1, WELL_W / 2 - 0.1, WELL_Y_CENTER - WELL_D / 2 + 0.1, WELL_Y_CENTER + WELL_D / 2 - 0.1, 2.1, 2.1, 2.1, 2.1, 18.60),
        ],
        mats["clutch"],
        parent=pad_root,
        seg=8,
    )

    # 6. 3x Matte-Black XDA PBT Keycaps + Switch Bases + Crisp Per-Key Backlight Glow
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        # Switch base collar inside well
        bm_sw = bmesh.new()
        bmesh.ops.create_cube(bm_sw, size=1.0)
        bmesh.ops.scale(bm_sw, vec=(mm(13.8), mm(13.8), mm(1.6)), verts=bm_sw.verts)
        bmesh.ops.translate(bm_sw, vec=(mm(kx), mm(WELL_Y_CENTER), mm(19.35)), verts=bm_sw.verts)
        create_mesh_obj(f"Pad_Switch_{idx}", bm_sw, mats["clutch"], parent=pad_root, smooth_angle_deg=30.0)

        # Crisp per-key white/cyan backlight halo peeking cleanly beneath the XDA skirt
        glow_rings = [
            (kx - 8.45, kx + 8.45, WELL_Y_CENTER - 8.45, WELL_Y_CENTER + 8.45, 1.4, 1.4, 1.4, 1.4, 18.62),
            (kx - 8.45, kx + 8.45, WELL_Y_CENTER - 8.45, WELL_Y_CENTER + 8.45, 1.4, 1.4, 1.4, 1.4, 19.12),
        ]
        build_lofted_rounded_slab(f"Pad_KeyGlow_{idx}", glow_rings, mats["key_glow"], parent=pad_root, seg=6)

        # XDA PBT keycap (18.1 x 18.1 x 8.6 mm -> top at Z = 27.8 mm)
        build_xda_keycap(f"Pad_Keycap_{idx}", kx, WELL_Y_CENTER, 19.20, mats, pad_root, homing=(idx == 1))

    # 7. Rear Mating Hardware on OwO Pad (Y = 0.0 mm face)
    # Dark LCP insulator bar
    pogo_ins = make_stadium_prism("Pad_PogoInsulator", 13.0, 4.4, 1.6, axis="Y")
    pogo_ins.location = (0.0, mm(y1 - 0.85), mm(POGO_Z))
    pogo_ins.data.materials.append(mats["clutch"])
    pogo_ins.parent = pad_root

    # 4x flush gold-plated Mill-Max target pads (2.54 mm pitch)
    for pi in range(4):
        px = (pi - 1.5) * POGO_PITCH
        build_cylinder(f"Pad_TargetPad_{pi}", (px, y1 - 0.12, POGO_Z), 0.85, 0.35, "Y", mats["gold"], pad_root, segs=24)

    # 2x flush brushed nickel N52 alignment magnets (Ø6.0 mm at X = ±15.5 mm)
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"Pad_Magnet_{tag}", (sgn * MAG_X, y1 - 0.45, POGO_Z), MAG_DIA / 2.0, 0.90, "Y", mats["nickel"], pad_root, segs=32)

    # Standalone Rear USB-C Receptacle (X = -26.5 mm, clearly visible in Detached view!)
    build_usbc_port("Pad_USBC", Vector((PAD_USBC_X, y1, POGO_Z)), facing_sign=+1.0, mats=mats, parent=pad_root)

    return pad_root


# ---------------------------------------------------------------------------
# Build Assembly 2: OwO Terminal (Rear Unibody Base + Hinge + Razor-Thin Lid)
# ---------------------------------------------------------------------------
def term_top_z(x: float, y: float) -> float:
    """Smooth sculpted top height of Terminal rear base: 20.0 mm flush at dock seam -> 24.0 mm rear deck."""
    if y <= 4.0:
        return TERM_H_FRONT
    if y >= 18.0:
        return TERM_H_REAR
    t = (y - 4.0) / 14.0
    # Cosine ease for silky CNC machined S-ramp
    s = 0.5 * (1.0 - math.cos(math.pi * t))
    return TERM_H_FRONT + (TERM_H_REAR - TERM_H_FRONT) * s


def build_owo_terminal(mats: dict):
    term_root = bpy.data.objects.new("OwO_Terminal_Root", None)
    bpy.context.collection.objects.link(term_root)

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = 0.0, TERM_D

    # 1. Circular MacBook-style silicone feet (Z = 0.0 -> 1.0 mm)
    build_macbook_feet(
        "Term",
        [(-27.0, 10.0), (27.0, 10.0), (-27.0, 52.0), (27.0, 52.0)],
        mats,
        term_root,
    )

    # 2. Satin-Brass Weighted Base (same exterior MacBook belly reveal Z = 1.0 -> 4.5 mm!)
    brass_rings = [
        (x0 + 2.8, x1 - 2.8, y0 + 1.2, y1 - 2.8, 0.8, 0.8, 4.2, 4.2, 1.00),
        (x0 + 1.8, x1 - 1.8, y0 + 0.7, y1 - 1.8, 0.9, 0.9, 4.8, 4.8, 1.55),
        (x0 + 0.9, x1 - 0.9, y0 + 0.35, y1 - 0.9, 0.95, 0.95, 5.4, 5.4, 2.65),
        (x0 + 0.55, x1 - 0.55, y0 + 0.2, y1 - 0.55, 1.0, 1.0, 5.65, 5.65, 4.50),
    ]
    build_lofted_rounded_slab("Term_WeightedBase", brass_rings, mats["brass"], parent=term_root, seg=10)

    # 3. Smoky Translucent Polycarbonate RGB Diffuser Rim (exact continuous alignment Z = 4.5 -> 6.7 mm!)
    diff_rings = [
        (x0 + 0.50, x1 - 0.50, y0 + 0.25, y1 - 0.50, 1.0, 1.0, 5.65, 5.65, 4.48),
        (x0 + 0.42, x1 - 0.42, y0 + 0.20, y1 - 0.42, 1.0, 1.0, 5.72, 5.72, 4.85),
        (x0 + 0.42, x1 - 0.42, y0 + 0.20, y1 - 0.42, 1.0, 1.0, 5.72, 5.72, 6.35),
        (x0 + 0.50, x1 - 0.50, y0 + 0.25, y1 - 0.50, 1.0, 1.0, 5.65, 5.65, 6.72),
    ]
    build_lofted_rounded_slab("Term_DiffuserRim", diff_rings, mats["diffuser"], parent=term_root, seg=10)

    # 4. Space Black CNC 6061 Aluminum Rear Unibody Base Shell
    # Build via clean Y-sliced mesh so the front 20 mm -> rear 24 mm sculpted ramp has crisp geometry!
    bm = bmesh.new()
    # We'll loft vertically using densely sampled Y along the straight edges so term_top_z curves smoothly!
    def sampled_rect_2d(xa, xb, ya, yb, rfl, rfr, rrr, rrl, seg_c=8, seg_y=14):
        pts = []
        # Front-left corner
        for i in range(seg_c + 1):
            a = math.pi + 0.5 * math.pi * (i / seg_c)
            pts.append((xa + rfl + rfl * math.cos(a), ya + rfl + rfl * math.sin(a)))
        # Front-right corner
        for i in range(seg_c + 1):
            a = 1.5 * math.pi + 0.5 * math.pi * (i / seg_c)
            pts.append((xb - rfr + rfr * math.cos(a), ya + rfr + rfr * math.sin(a)))
        # Right straight edge subdivided along Y (critical for smooth ramp!)
        y_start = ya + rfr
        y_end = yb - rrr
        for k in range(1, seg_y):
            yk = y_start + (y_end - y_start) * (k / seg_y)
            pts.append((xb, yk))
        # Rear-right corner
        for i in range(seg_c + 1):
            a = 0.0 + 0.5 * math.pi * (i / seg_c)
            pts.append((xb - rrr + rrr * math.cos(a), yb - rrr + rrr * math.sin(a)))
        # Rear-left corner
        for i in range(seg_c + 1):
            a = 0.5 * math.pi + 0.5 * math.pi * (i / seg_c)
            pts.append((xa + rrl + rrl * math.cos(a), yb - rrl + rrl * math.sin(a)))
        # Left straight edge subdivided along Y (descending)
        y_start_l = yb - rrl
        y_end_l = ya + rfl
        for k in range(1, seg_y):
            yk = y_start_l + (y_end_l - y_start_l) * (k / seg_y)
            pts.append((xa, yk))
        return pts

    ring_defs = [
        (x0 + 0.45, x1 - 0.45, y0 + 0.15, y1 - 0.45, 1.0, 1.0, 5.65, 5.65, lambda x, y: 6.70),
        (x0 + 0.00, x1 - 0.00, y0 + 0.05, y1 - 0.00, TERM_R_FRONT, TERM_R_FRONT, TERM_R_REAR, TERM_R_REAR, lambda x, y: 7.25),
        (x0 + 0.00, x1 - 0.00, y0 + 0.05, y1 - 0.00, TERM_R_FRONT, TERM_R_FRONT, TERM_R_REAR, TERM_R_REAR, lambda x, y: term_top_z(x, y) - 0.65),
        (x0 + 0.55, x1 - 0.55, y0 + 0.45, y1 - 0.55, 0.85, 0.85, 5.55, 5.55, lambda x, y: term_top_z(x, y)),
    ]
    rings = []
    for xa, xb, ya, yb, rfl, rfr, rrr, rrl, zfn in ring_defs:
        p2 = sampled_rect_2d(xa, xb, ya, yb, rfl, rfr, rrr, rrl, seg_c=8, seg_y=16)
        rings.append([bm.verts.new((mm(px), mm(py), mm(zfn(px, py)))) for px, py in p2])

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))

    # Clean quad-strip top cap across the Y-ramp (zero diagonal shading creases!)
    # With seg_c=8 (9 pts/corner) and seg_y=16 (15 interior pts/side):
    #   FL: 0..8, FR: 9..17, Right(front->rear): 18..32, RR: 33..41, RL: 42..50, Left(rear->front): 51..65
    top_ring = rings[-1]
    bm.faces.new(top_ring[0:18])    # Planar front seam strip (Z = 20.0)
    bm.faces.new(top_ring[33:51])   # Planar rear corner cap (Z = 24.0)
    right_chain = [top_ring[17]] + list(top_ring[18:33]) + [top_ring[33]]
    left_chain = [top_ring[0]] + list(reversed(top_ring[51:66])) + [top_ring[50]]
    for k in range(len(right_chain) - 1):
        bm.faces.new((left_chain[k], right_chain[k], right_chain[k + 1], left_chain[k + 1]))

    term_shell = create_mesh_obj("Term_AluShell", bm, mats["alu"], parent=term_root, smooth_angle_deg=None)

    # Boolean cutouts on Terminal rear base shell:
    # (a) Sculpted MacBook hinge clutch pocket at rear top (54.0 W x 12.8 D, Z = 19.2..26.0)
    clutch_cut = build_lofted_rounded_slab(
        "Cutter_HingeClutch",
        [
            (-27.0, 27.0, 49.4, 63.5, 1.8, 1.8, 0.5, 0.5, 19.2),
            (-27.0, 27.0, 49.4, 63.5, 1.8, 1.8, 0.5, 0.5, 25.5),
        ],
        None,
        parent=None,
        seg=6,
        smooth_angle_deg=None,
    )
    apply_boolean_diff(term_shell, clutch_cut)

    # (b) Front pogo header pocket (13.4 x 4.8 mm at X = 0, Y = 0, Z = 12.2 mm)
    fpogo_cut = make_stadium_prism("Cutter_TermPogo", 13.4, 4.8, 3.5, axis="Y")
    fpogo_cut.location = (0.0, mm(0.8), mm(POGO_Z))
    apply_boolean_diff(term_shell, fpogo_cut)

    # (c) Front N52 magnet counterbores (X = ±15.5 mm, Z = 12.2 mm)
    for sgn, tag in ((-1, "L"), (1, "R")):
        mc = build_cylinder(f"Cutter_TermMag_{tag}", (sgn * MAG_X, 0.8, POGO_Z), MAG_DIA / 2 + 0.15, 3.0, "Y", None, None, segs=28)
        apply_boolean_diff(term_shell, mc)

    # (d) 2x Recessed Rear USB-C Port Cutouts (Upstream Host + Port 1 Downstream, X = ±21.0, Z = 12.2)
    for sgn, tag in ((-1, "Host"), (1, "HubP1")):
        uc = make_stadium_prism(f"Cutter_RearUSBC_{tag}", 9.2, 3.4, 7.0, axis="Y")
        uc.location = (mm(sgn * 21.0), mm(y1 - 1.5), mm(POGO_Z))
        apply_boolean_diff(term_shell, uc)

    # (e) Central Rear Passive-Radiator Acoustic Grille Recess + 7 CNC Stadium Slots
    # First recess a subtle backing chamber pocket behind the slots (25.0 x 11.2 mm)
    for si in range(7):
        sz = 9.4 + si * 1.48
        slot = make_stadium_prism(f"Cutter_RearSlot_{si}", 23.2, 0.86, 5.5, axis="Y")
        slot.location = (0.0, mm(y1 - 1.2), mm(sz))
        apply_boolean_diff(term_shell, slot)

    es_term = term_shell.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    es_term.split_angle = math.radians(34.0)
    es_term.use_edge_angle = True

    # Dark acoustic backing plate behind rear slots (so slots look deep & crisp)
    bm_ab = bmesh.new()
    bmesh.ops.create_cube(bm_ab, size=1.0)
    bmesh.ops.scale(bm_ab, vec=(mm(26.0), mm(1.2), mm(12.0)), verts=bm_ab.verts)
    bmesh.ops.translate(bm_ab, vec=(0.0, mm(y1 - 2.6), mm(13.8)), verts=bm_ab.verts)
    create_mesh_obj("Term_RearAcousticBack", bm_ab, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=30.0)

    # 5. Front Magnetic Pogo Dock Hardware (Y = 0.0 mm face)
    # Dark Mill-Max 829 housing
    fp_ins = make_stadium_prism("Term_PogoInsulator", 13.0, 4.4, 1.8, axis="Y")
    fp_ins.location = (0.0, mm(0.75), mm(POGO_Z))
    fp_ins.data.materials.append(mats["clutch"])
    fp_ins.parent = term_root

    # 4x protruding spring-loaded gold Mill-Max pogo pins (2.54 mm pitch, protruding 1.5 mm forward!)
    for pi in range(4):
        px = (pi - 1.5) * POGO_PITCH
        # Collar barrel
        build_cylinder(f"Term_PogoBarrel_{pi}", (px, -0.35, POGO_Z), 0.52, 1.0, "Y", mats["gold"], term_root, segs=20)
        # Spring plunger tip
        build_cylinder(f"Term_PogoPin_{pi}", (px, -1.05, POGO_Z), 0.36, 0.95, "Y", mats["gold"], term_root, segs=20)
        # Domed gold tip sphere
        bm_s = bmesh.new()
        bmesh.ops.create_uvsphere(bm_s, u_segments=16, v_segments=10, radius=mm(0.36))
        bmesh.ops.translate(bm_s, vec=(mm(px), mm(-1.52), mm(POGO_Z)), verts=bm_s.verts)
        create_mesh_obj(f"Term_PogoTip_{pi}", bm_s, mats["gold"], parent=term_root, smooth_angle_deg=60.0)

    # 2x N52 alignment magnets (brushed nickel)
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"Term_Magnet_{tag}", (sgn * MAG_X, 0.45, POGO_Z), MAG_DIA / 2.0, 0.90, "Y", mats["nickel"], term_root, segs=32)

    # Crisp 1.0 mm CNC self-centering alignment lip along lower front seam (Z = 7.6 -> 8.5 mm)
    lip = make_stadium_prism("Term_AlignLip", 52.0, 0.95, 1.5, axis="Y")
    lip.location = (0.0, mm(-0.25), mm(8.05))
    lip.data.materials.append(mats["alu"])
    lip.parent = term_root

    # 6. 2x Recessed Rear USB-C Ports (X = ±21.0 mm, Y = 62.0 mm, Z = 12.2 mm)
    build_usbc_port("Term_USBC_Host", Vector((-21.0, y1, POGO_Z)), facing_sign=+1.0, mats=mats, parent=term_root)
    build_usbc_port("Term_USBC_HubP1", Vector((+21.0, y1, POGO_Z)), facing_sign=+1.0, mats=mats, parent=term_root)

    # 7. Iconic MacBook Pro Dual Precision Micro-Drilled Top-Firing Speaker Grilles!
    # Left & Right arrays flanking the rear top deck (Z = 24.0 mm, Y in [21.0, 47.0])
    # Built as a single merged dark-hole mesh flush at Z = 24.015 mm with subtle chamfered depth illusion!
    bm_holes = bmesh.new()
    for side in (-1, 1):
        x_start = 24.8 if side > 0 else -33.2
        cols = 6
        rows = 16
        dx = 1.55
        dy = 1.55
        y_start = 21.8
        for r in range(rows):
            for c in range(cols):
                hx = x_start + c * dx + (0.42 if (r % 2 == 1) else 0.0) * side
                # Keep cleanly inside outer chamfer
                if abs(hx) > 34.4:
                    continue
                hy = y_start + r * dy
                res = bmesh.ops.create_cone(
                    bm_holes,
                    cap_ends=True,
                    cap_tris=False,
                    segments=12,
                    radius1=mm(0.38),
                    radius2=mm(0.38),
                    depth=mm(0.14),
                )
                bmesh.ops.translate(bm_holes, vec=(mm(hx), mm(hy), mm(TERM_H_REAR - 0.03)), verts=res["verts"])
    create_mesh_obj("Term_TopSpeakerGrilles", bm_holes, mats["acoustic_dark"], parent=term_root, smooth_angle_deg=35.0)

    # 8. Sculpted Black Anodized MacBook Clamshell Hinge Barrel (52.0 W x Ø9.0 mm)
    # Recessed smoothly inside the 54.0 mm clutch bay
    build_cylinder("Term_HingeBarrel", (0.0, HINGE_Y, HINGE_Z), HINGE_DIA / 2.0, HINGE_W, "X", mats["clutch"], term_root, segs=40)
    # Subtle anodized hinge end-caps (tiny metallic chamfer rings)
    for sgn, tag in ((-1, "L"), (1, "R")):
        build_cylinder(f"Term_HingeCap_{tag}", (sgn * (HINGE_W / 2.0 + 0.15), HINGE_Y, HINGE_Z), HINGE_DIA / 2.0 - 0.35, 0.35, "X", mats["alu"], term_root, segs=32)

    # Rigid internal 108° bridge stalk connecting hinge barrel into lower lid spine (zero moving-hinge FPC flex!)
    bm_br = bmesh.new()
    bmesh.ops.create_cube(bm_br, size=1.0)
    bmesh.ops.scale(bm_br, vec=(mm(44.0), mm(5.6), mm(7.0)), verts=bm_br.verts)
    bmesh.ops.rotate(bm_br, cent=(0, 0, 0), matrix=Matrix.Rotation(-LID_RECLINE_RAD, 3, "X"), verts=bm_br.verts)
    bmesh.ops.translate(bm_br, vec=(0.0, mm(HINGE_Y + 0.8), mm(HINGE_Z + 1.2)), verts=bm_br.verts)
    create_mesh_obj("Term_FixedHingeBridge", bm_br, mats["clutch"], parent=term_root, smooth_angle_deg=30.0)

    # 9. Razor-Thin CNC Aluminum Laptop Display Lid (75.0 W x 54.0 H x 7.5 mm THIN @ 108° open!)
    lid_root = bpy.data.objects.new("Term_Lid_Root", None)
    bpy.context.collection.objects.link(lid_root)
    lid_root.parent = term_root
    lid_root.location = LID_ORIGIN
    # Local lid frame:
    #   +X = right
    #   +Y_local = upward along lid height (0 -> 54 mm)
    #   +Z_local = front normal pointing out of glass toward user (0 = glass front, -7.5 = rear alu back)
    # To map local (+Y -> dir_H = (0, sin18, cos18), +Z -> dir_N = (0, -cos18, sin18)):
    #   Rotate around world X by +(90° - 18°) = +72°? Let's verify:
    #   Rx(a) * (0,1,0) = (0, cos a, sin a); for a = 72°, cos72 = 0.3090 (sin18), sin72 = 0.9511 (cos18)!
    #   Rx(a) * (0,0,1) = (0, -sin a, cos a); for a = 72°, -sin72 = -0.9511 (-cos18), cos72 = 0.3090 (sin18)!
    # EXACT MATCH!
    lid_root.rotation_euler = Euler((math.radians(90.0) - LID_RECLINE_RAD, 0.0, 0.0), "XYZ")

    # (a) CNC Space Black Aluminum Lid Unibody Shell (Z_local = -7.5 -> 0.0 mm)
    lx0, lx1 = -LID_W / 2.0, +LID_W / 2.0
    ly0, ly1 = 0.0, LID_H
    lid_rings = [
        (lx0 + 0.55, lx1 - 0.55, ly0 + 0.55, ly1 - 0.55, 2.2, 2.2, 4.5, 4.5, -LID_THICK),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, 2.5, 2.5, 5.0, 5.0, -LID_THICK + 0.60),
        (lx0 + 0.00, lx1 - 0.00, ly0 + 0.00, ly1 - 0.00, 2.5, 2.5, 5.0, 5.0, -0.45),
        (lx0 + 0.40, lx1 - 0.40, ly0 + 0.40, ly1 - 0.40, 2.2, 2.2, 4.65, 4.65, 0.00),
    ]
    lid_shell = build_lofted_rounded_slab("Term_Lid_AluShell", lid_rings, mats["alu"], parent=lid_root, seg=10, smooth_angle_deg=35.0)

    # (b) Subtle Rear Lid Debossed 'OwO' Emblem Plane flush on back of lid (Z_local = -7.51 mm, facing -Z_local!)
    bm_em = bmesh.new()
    ew, eh = 18.0, 9.0
    ey_c = 28.0
    # Oriented so normal points -Z_local (out the back of the lid) and text reads left-to-right from behind!
    # Looking from behind (+Y_world toward -Y_world), viewer's left is +X, viewer's right is -X!
    v_bl = bm_em.verts.new((mm(+ew / 2), mm(ey_c - eh / 2), mm(-LID_THICK - 0.015)))
    v_br = bm_em.verts.new((mm(-ew / 2), mm(ey_c - eh / 2), mm(-LID_THICK - 0.015)))
    v_tr = bm_em.verts.new((mm(-ew / 2), mm(ey_c + eh / 2), mm(-LID_THICK - 0.015)))
    v_tl = bm_em.verts.new((mm(+ew / 2), mm(ey_c + eh / 2), mm(-LID_THICK - 0.015)))
    f_em = bm_em.faces.new((v_bl, v_br, v_tr, v_tl))
    uv_layer = bm_em.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv_co in zip(f_em.loops, uvs):
        loop[uv_layer].uv = uv_co
    create_mesh_obj("Term_Lid_BackEmblem", bm_em, mats["lid_back"], parent=lid_root, smooth_angle_deg=None)

    # (c) Ultra-thin Matte-Black Elastomer Display Gasket Ring (Z_local = -0.15 -> +0.16 mm)
    gask_rings = [
        (lx0 + 1.05, lx1 - 1.05, ly0 + 1.05, ly1 - 1.05, 1.9, 1.9, 4.1, 4.1, -0.10),
        (lx0 + 1.05, lx1 - 1.05, ly0 + 1.05, ly1 - 1.05, 1.9, 1.9, 4.1, 4.1, +0.16),
    ]
    build_lofted_rounded_slab("Term_Lid_Gasket", gask_rings, mats["silicone"], parent=lid_root, seg=10)

    # (d) Edge-to-Edge Flush Glossy Black Display Cover Glass (71.6 x 50.6 mm, Z_local = 0.0 -> +0.28 mm)
    glass_rings = [
        (lx0 + 1.65, lx1 - 1.65, ly0 + 1.65, ly1 - 1.65, 1.5, 1.5, 3.6, 3.6, 0.02),
        (lx0 + 1.65, lx1 - 1.65, ly0 + 1.65, ly1 - 1.65, 1.5, 1.5, 3.6, 3.6, 0.25),
        (lx0 + 1.85, lx1 - 1.85, ly0 + 1.85, ly1 - 1.85, 1.4, 1.4, 3.45, 3.45, 0.30),
    ]
    build_lofted_rounded_slab("Term_Lid_CoverGlass", glass_rings, mats["black_glass"], parent=lid_root, seg=10)

    # (e) Exact 48.96 x 36.72 mm 2.41" 4:3 Emissive AMOLED Active Area (flush at Z_local = +0.325 mm)
    bm_sc = bmesh.new()
    aw, ah = AMOLED_W, AMOLED_H
    v0 = bm_sc.verts.new((mm(-aw / 2), mm(AMOLED_H_CENTER - ah / 2), mm(0.325)))
    v1 = bm_sc.verts.new((mm(+aw / 2), mm(AMOLED_H_CENTER - ah / 2), mm(0.325)))
    v2 = bm_sc.verts.new((mm(+aw / 2), mm(AMOLED_H_CENTER + ah / 2), mm(0.325)))
    v3 = bm_sc.verts.new((mm(-aw / 2), mm(AMOLED_H_CENTER + ah / 2), mm(0.325)))
    f_sc = bm_sc.faces.new((v0, v1, v2, v3))
    uv_sc = bm_sc.loops.layers.uv.new("UVMap")
    # Note: PNG row 0 is top of image -> UV v = 1.0 at top!
    for loop, uv_co in zip(f_sc.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_sc].uv = uv_co
    create_mesh_obj("Term_AMOLED_Active", bm_sc, mats["amoled"], parent=lid_root, smooth_angle_deg=None)

    return term_root


# ---------------------------------------------------------------------------
# Studio Desk, Softbox Lighting Rig & Camera Utility
# ---------------------------------------------------------------------------
def build_studio_environment(mats: dict):
    # Infinite matte dark graphite desk plane at Z = 0.0
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=mm(1800.0))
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

    # 1. Front-Left Key Softbox (high-left grazing softbox — ZERO specular glare on 18° AMOLED glass!)
    add_area_light("Key_FrontLeft", (-360, -110, 310), (0, 5, 28), 280, 180, 1.35, (0.96, 0.98, 1.00), spread_deg=72.0)

    # 2. Right Fill Softbox (angled from rear-right high — ZERO glare stripe on front glass bezel!)
    add_area_light("Fill_Right", (360, 60, 260), (0, 5, 24), 300, 180, 0.78, (0.86, 0.93, 1.00), spread_deg=82.0)

    # 3. Crisp Overhead-Rear Strip Rim Light (traces the razor-thin 7.5 mm Space Black lid bevel & hinge barrel!)
    add_area_light("Rim_TopRear", (0, 230, 290), (0, 35, 50), 340, 52, 2.20, (0.95, 0.98, 1.00), spread_deg=55.0)

    # 4. Low Warm Brass-Accent Rim (subtle warm reflection waking up satin-brass Weighted Base!)
    add_area_light("Accent_BrassLow", (190, -230, 38), (0, -12, 4), 240, 42, 0.36, (1.00, 0.87, 0.68), spread_deg=65.0)

    # 5. Rear Hero Key Light (boosted specifically for 03-rear-io-acoustics.png)
    add_area_light("Key_Rear", (230, 320, 210), (0, 52, 34), 280, 190, 0.25, (0.95, 0.98, 1.00), spread_deg=75.0)

    # 6. Dedicated Pogo Dock Catchlight (boosted specifically for 02-detached-pogo.png)
    add_area_light("Catch_Pogo", (-190, -70, 95), (-4, -14, 12), 130, 75, 0.0, (1.00, 0.96, 0.88), spread_deg=60.0)

    return lights


def setup_camera(cam_obj, loc_mm, target_mm, lens_mm=68.0, fstop=5.6):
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
# Main Render Pipeline (4 Locked Views)
# ---------------------------------------------------------------------------
def main():
    reset_scene()

    amoled_png = generate_amoled_texture(os.path.join(TMP_DIR, "amoled_ui.png"))
    emblem_png = generate_lid_emblem_texture(os.path.join(TMP_DIR, "lid_emblem.png"))
    mats = build_materials(amoled_png, emblem_png)

    pad_root = build_owo_pad(mats)
    term_root = build_owo_terminal(mats)
    lights = build_studio_environment(mats)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene

    # Save debug .blend in temp dir for quick inspection/iteration if needed
    blend_path = os.path.join(TMP_DIR, "concept_05_mini_macbook_pro.blend")

    # ------------------------------------------------------------------
    # VIEW 1: 01-hero-docked.png (Unmistakable Space Black 3-Key MacBook Pro!)
    # ------------------------------------------------------------------
    pad_root.location = (0.0, 0.0, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, 0.0)
    lights["Key_FrontLeft"].data.energy = 1.45
    lights["Fill_Right"].data.energy = 0.78
    lights["Rim_TopRear"].data.energy = 2.40
    lights["Accent_BrassLow"].data.energy = 0.42
    lights["Key_Rear"].data.energy = 0.25
    lights["Catch_Pogo"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(-232.0, -300.0, 178.0),
        target_mm=(0.0, 8.0, 32.0),
        lens_mm=65.0,
        fstop=18.0,
    )
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    scene.render.filepath = os.path.join(OUT_DIR, "01-hero-docked.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 2: 02-detached-pogo.png (Pad slid 35 mm forward & rotated 12°)
    # Shows BOTH Terminal front 4-pin gold pogo dock + magnets AND Pad rear USB-C + targets!
    # ------------------------------------------------------------------
    pad_root.location = (mm(6.0), mm(-35.0), 0.0)
    pad_root.rotation_euler = (0.0, 0.0, math.radians(12.0))
    lights["Key_FrontLeft"].data.energy = 1.30
    lights["Fill_Right"].data.energy = 0.85
    lights["Rim_TopRear"].data.energy = 2.20
    lights["Accent_BrassLow"].data.energy = 0.35
    lights["Key_Rear"].data.energy = 0.25
    lights["Catch_Pogo"].data.energy = 0.90

    setup_camera(
        cam_obj,
        loc_mm=(-336.0, -64.0, 184.0),
        target_mm=(-2.0, -6.0, 31.0),
        lens_mm=62.0,
        fstop=20.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "02-detached-pogo.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 3: 03-rear-io-acoustics.png (Rear lid back + hinge + 2x USB-C + acoustic grille)
    # ------------------------------------------------------------------
    pad_root.location = (0.0, 0.0, 0.0)
    pad_root.rotation_euler = (0.0, 0.0, 0.0)
    lights["Key_FrontLeft"].data.energy = 0.60
    lights["Fill_Right"].data.energy = 0.55
    lights["Rim_TopRear"].data.energy = 1.40
    lights["Accent_BrassLow"].data.energy = 0.20
    lights["Key_Rear"].data.energy = 1.95
    lights["Catch_Pogo"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(192.0, 298.0, 148.0),
        target_mm=(-2.0, 26.0, 34.0),
        lens_mm=65.0,
        fstop=18.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "03-rear-io-acoustics.png")
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # VIEW 4: 04-side-profile.png (135 mm telephoto elevation showing iconic 108° open silhouette!)
    # ------------------------------------------------------------------
    lights["Key_FrontLeft"].data.energy = 1.35
    lights["Fill_Right"].data.energy = 0.55
    lights["Rim_TopRear"].data.energy = 2.60
    lights["Accent_BrassLow"].data.energy = 0.45
    lights["Key_Rear"].data.energy = 0.50
    lights["Catch_Pogo"].data.energy = 0.0

    setup_camera(
        cam_obj,
        loc_mm=(-695.0, 10.0, 56.0),
        target_mm=(0.0, 10.0, 38.0),
        lens_mm=135.0,
        fstop=22.0,
    )
    scene.render.filepath = os.path.join(OUT_DIR, "04-side-profile.png")
    bpy.ops.render.render(write_still=True)

    print("ALL 4 RENDERS COMPLETE:", OUT_DIR)


if __name__ == "__main__":
    main()
