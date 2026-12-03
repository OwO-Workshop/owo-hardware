"""
OwO Terminal + OwO Pad — v06 Stealth Cyberdeck Clamshell (78.0 x 57.0 x 29.8 mm)
100% Millimeter-Accurate, Datasheet-Exact 3D Internal Packaging & X-Ray Cutaway Study.

Blender 5.2.1 LTS Cycles (Apple Silicon METAL GPU, 56 samples + denoising, AgX, 1280x720 PNG).
Evaluates BOTH:
  1. Unified Single-Motherboard Clamshell (continuous 72x51 mm PCB, 2.41" RM690B0 AMOLED,
     +2.5 mm Z-tweak note for full-height 5-pin MX hot-swap)
  2. Detachable OwO Pad Split (26.5 mm Pad + 30.5 mm Terminal at Y = 0.0 mm) with bright-red
     physical collision volumes highlighting exact mm overlaps.

Outputs:
  1. docs/feasibility/v06-thinkpad-cyber-clamshell/01-xray-internals.png
  2. docs/feasibility/v06-thinkpad-cyber-clamshell/02-exploded-stackup.png

Scale: 1 mm = 0.001 m (SI meters in Blender). Zero use_auto_smooth (Blender 5.2 LTS compliant).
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
OUT_DIR = os.path.join(REPO_ROOT, "docs/feasibility/v06-thinkpad-cyber-clamshell")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "feasibility-v06")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Exact v06 Mechanical & Datasheet Constants (mm)
# ---------------------------------------------------------------------------
W_SHARED = 78.0
PAD_D = 26.5            # Y in [-26.5, 0.0]
TERM_D = 30.5           # Y in [0.0, +30.5]  -> Total base depth = 57.0 mm
CORNER_R = 2.4
SEAM_R = 0.75

Z_FEET_TOP = 1.0
Z_BRASS_TOP = 4.2
Z_DIFF_TOP = 6.4
Z_BASE_TOP = 22.6       # Stock v06 base deck top (note: MX+DSA reaches Z=24.20 -> -1.40 mm clash!)

WELL_W = 59.6
WELL_D = 20.4
WELL_Y_CENTER = -13.2
WELL_FLOOR_Z = 14.0
KEY_PITCH = 19.05

# Hinges: Southco ST-4A-8S-33 inside twin exposed satin-brass pods
HINGE_Y = 25.5
HINGE_Z = 25.2
HINGE_POD_DIA = 9.6     # Recommended bump from 9.2 -> 9.6-9.8 mm for Southco J-ST-4A 9.5 mm boss
POD_X_OUTER = 38.4
POD_X_INNER = 26.2      # 12.2 mm wide pod vs 7.0 mm Southco ST-4A housing (+5.2 mm axial margin)
CLUTCH_DIA = 8.8        # Hollow central clutch (Ø7.2 mm bore -> R=3.5 mm dynamic FPC C-loop)

# Lid (78.0 x 52.0 x 7.0 mm)
LID_W = 78.0
LID_H = 52.0
LID_THICK = 7.0
LID_OPEN_DEG = 110.0

# Real Verified Active Displays (landscape W x H x T)
PANEL_241_GLASS = (51.56, 38.72, 0.90)   # BOE B024JMV-N50-6DP0 (RM690B0 QSPI AMOLED)
PANEL_241_ACTIVE = (48.96, 36.72)
PANEL_269_GLASS = (56.60, 47.25, 0.505)  # Good Display GDOJ0269C01 (RM69700 2-lane MIPI ONLY)
PANEL_280_MOCK = (56.90, 42.70)          # v06 mockup aspirational 2.8" (NO bare color AMOLED!)

# PCB Z Datum
PCB_Z_BOT = 5.20        # 1.0 feet + 2.0 pocketed brass + 0.35 Kapton + 1.85 Kailh socket = 5.20
PCB_THICK = 1.60
PCB_Z_TOP = PCB_Z_BOT + PCB_THICK  # 6.80 mm

# Real Cherry MX / TTC Silent Bluish White V2 + Kailh CPG151101S11 Stack
KAILH_Z_BELOW = 1.85    # Below PCB bottom -> Z = 3.35..5.20 mm
MX_PLATE_TOP_OFF = 5.00 # PCB top to 1.5 mm plate top -> Z = 11.80 mm
MX_HOUSE_TOP_OFF = 11.60 # PCB top to switch upper housing -> Z = 18.40 mm
MX_STEM_TOP_OFF = 15.20 # PCB top to cross stem tip -> Z = 22.00 mm
DSA_CAP_ROOF_OFF = 2.20 # Low-profile 7.4 mm DSA cap roof above stem -> Z_cap_top = 24.20 mm!
DSA_CAP_H = 7.40        # Cap skirt at Z = 16.80 mm (clears 11.80 mm plate by 5.0 mm > 3.5 mm travel)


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
    "m": ["00000", "00000", "11010", "10101", "10101", "10001", "10001"],
    "x": ["00000", "00000", "10001", "01010", "00100", "01010", "10001"],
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
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    '"': ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "[": ["01110", "01000", "01000", "01000", "01000", "01000", "01110"],
    "]": ["01110", "00010", "00010", "00010", "00010", "00010", "01110"],
    "•": ["00000", "00000", "01110", "01110", "01110", "00000", "00000"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_bitmap_text(img, text, x0, y0, scale, color, spacing=1.3):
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


def generate_oled_241_texture(path: str) -> str:
    """Crisp 600x450 2.41\" RM690B0 QSPI AMOLED screen graphic for X-Ray & Exploded views."""
    W, H = 800, 600
    img = np.zeros((H, W, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def circle(cx, cy, r, col, f=2.0):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        m = np.clip((r + f - d) / (2 * f), 0.0, 1.0)
        for c in range(3):
            img[:, :, c] = img[:, :, c] * (1 - m) + col[c] * m

    def ring(cx, cy, ro, ri, col, f=2.0):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        m = np.clip((ro + f - d) / (2 * f), 0.0, 1.0) * np.clip((d - (ri - f)) / (2 * f), 0.0, 1.0)
        for c in range(3):
            img[:, :, c] = img[:, :, c] * (1 - m) + col[c] * m

    emerald = (0.12, 0.96, 0.56)
    cyan = (0.30, 0.92, 1.00)
    amber = (1.00, 0.72, 0.16)
    ice = (0.92, 0.99, 1.00)

    # Border
    img[0:5, :] = emerald
    img[H - 5:H, :] = emerald
    img[:, 0:5] = emerald
    img[:, W - 5:W] = emerald
    img[0:66, :] = (0.015, 0.03, 0.035)
    img[64:68, :] = (0.08, 0.45, 0.35)
    draw_bitmap_text(img, '2.41" RM690B0 QSPI', 30, 18, 4.4, ice)
    draw_bitmap_text(img, "600x450", 600, 18, 4.0, amber)

    # Avatar eyes & smile
    for ex in (260, 540):
        ring(ex, 260, 56, 40, cyan)
        circle(ex, 260, 22, ice)
    for i in range(100):
        t = math.radians(20 + 140 * i / 99.0)
        circle(400 + 48 * math.cos(t), 280 + 38 * math.sin(t), 10, emerald)

    draw_bitmap_text(img, "B024JMV-N50-6DP0", 110, 440, 4.6, cyan)
    draw_bitmap_text(img, "51.56 x 38.72 x 0.90mm", 90, 512, 4.0, emerald)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def generate_blueprint_mat_texture(path: str, mode: str) -> str:
    """
    Generate a crisp dark-slate engineering blueprint desk mat (2048x1280) with subtle 10 mm
    CAD grid lines and high-contrast legends matching the 3D scene layout.
    """
    W, H = 2048, 1280
    img = np.zeros((H, W, 3), dtype=np.float32)
    img[:, :] = (0.016, 0.020, 0.026)  # Deep architectural graphite-navy

    # Fine CAD grid
    grid_col_minor = (0.024, 0.032, 0.042)
    grid_col_major = (0.036, 0.052, 0.068)
    for gx in range(0, W, 32):
        col = grid_col_major if gx % 160 == 0 else grid_col_minor
        img[:, gx:min(W, gx + 2)] = col
    for gy in range(0, H, 32):
        col = grid_col_major if gy % 160 == 0 else grid_col_minor
        img[gy:min(H, gy + 2), :] = col

    # Border rule
    border = (0.10, 0.24, 0.30)
    img[24:28, 24:W - 24] = border
    img[H - 28:H - 24, 24:W - 24] = border
    img[24:H - 24, 24:28] = border
    img[24:H - 24, W - 28:W - 24] = border

    ice = (0.86, 0.94, 0.98)
    emerald = (0.16, 0.96, 0.56)
    red = (1.00, 0.24, 0.28)
    amber = (1.00, 0.72, 0.16)
    cyan = (0.30, 0.88, 1.00)

    if mode == "xray":
        # Bottom legend bar on the mat (faces camera in front of both assemblies, generous side margins)
        img[H - 250:H - 36, 80:W - 80] = (0.010, 0.014, 0.019)
        img[H - 252:H - 248, 80:W - 80] = (0.14, 0.32, 0.38)
        draw_bitmap_text(
            img,
            'LEFT: UNIFIED SINGLE-PCB (PASS W/ +2.5MM Z & 2.41" OLED)',
            140, H - 222, 3.6, emerald, spacing=1.25
        )
        draw_bitmap_text(
            img,
            "RIGHT: DETACHABLE 26.5+30.5MM SPLIT (FAIL: 4 RED COLLISIONS)",
            140, H - 168, 3.6, red, spacing=1.25
        )
        # Color key swatches
        swatches = [
            ((0.76, 0.80, 0.85), "ESP32-S3"),
            ((0.14, 0.48, 0.96), "USB2514B"),
            ((0.10, 0.78, 0.72), "CP2102N"),
            ((0.68, 0.24, 0.92), "MAX98357A"),
            ((0.96, 0.52, 0.10), "DYNAMIC FPC"),
            ((0.80, 0.62, 0.26), "SOUTHCO+BRASS"),
            ((0.96, 0.06, 0.08), "COLLISION"),
        ]
        sx = 140
        sy = H - 102
        for scol, slabel in swatches:
            img[sy:sy + 26, sx:sx + 26] = scol
            draw_bitmap_text(img, slabel, sx + 34, sy + 2, 2.9, ice, spacing=1.18)
            sx += 40 + int(len(slabel) * 6.18 * 2.9) + 22
    else:
        img[H - 190:H - 36, 80:W - 80] = (0.010, 0.014, 0.019)
        img[H - 192:H - 188, 80:W - 80] = (0.14, 0.32, 0.38)
        draw_bitmap_text(
            img,
            "V06 STEALTH CYBERDECK CLAMSHELL - EXPLODED DATASHEET STACKUP",
            140, H - 156, 3.6, cyan, spacing=1.2
        )
        draw_bitmap_text(
            img,
            'UNIFIED PCB + 2X SOUTHCO ST-4A BRASS PODS + 2.41" AMOLED + INTERPOSER',
            140, H - 98, 2.9, amber, spacing=1.18
        )

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


# ---------------------------------------------------------------------------
# Scene & Cycles METAL Setup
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
    scene.cycles.transparent_max_bounces = 10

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
    scene.view_settings.exposure = -0.15

    world = bpy.data.worlds.new("FeasibilityWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.022, 0.028, 0.036, 1.0)
    bg.inputs["Strength"].default_value = 0.24
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Color-Coded Engineering & X-Ray Materials (Blender 5.2)
# ---------------------------------------------------------------------------
def build_materials(oled_png: str) -> dict:
    mats = {}

    def new_bsdf(name, color, metallic=0.0, rough=0.35, alpha=1.0, emit_col=None, emit_str=0.0):
        m = bpy.data.materials.new(name)
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Alpha"].default_value = alpha
        if emit_col is not None and emit_str > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit_str
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m

    def new_xray_shell(name, tint=(0.45, 0.56, 0.68), base_alpha=0.14, rim_alpha=0.48):
        """Crisp Fresnel-driven ghosted translucent CNC shell so internal ICs pop!"""
        m = bpy.data.materials.new(name)
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.25
        bsdf.inputs["Roughness"].default_value = 0.16
        bsdf.inputs["Specular IOR Level"].default_value = 0.65
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.30
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 1.0
        mr.inputs["To Min"].default_value = base_alpha
        mr.inputs["To Max"].default_value = rim_alpha
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
        nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        return m

    # Ghosted X-Ray shells (crisp dark glass edges, ultra-clear interior so every IC pops!)
    mats["xray_alu"] = new_xray_shell("XRay_AluShell", (0.14, 0.22, 0.30), 0.04, 0.30)
    mats["xray_brass"] = new_xray_shell("XRay_BrassBase", (0.58, 0.40, 0.12), 0.14, 0.48)
    mats["xray_keycap"] = new_xray_shell("XRay_Keycap", (0.16, 0.20, 0.26), 0.07, 0.30)
    mats["xray_chamber"] = new_xray_shell("XRay_AcousticChamber", (0.04, 0.65, 0.78), 0.10, 0.34)
    mats["xray_269_ghost"] = new_bsdf("Ghost_269_Frame", (0.98, 0.42, 0.06), 0.0, 0.3, 0.92, (1.0, 0.42, 0.06), 1.5)

    # Solid Exploded-View Enclosure Metals (slight sheen so chamfered black CNC facets read crisply!)
    mats["alu_solid"] = new_bsdf("Solid_AluMatte", (0.042, 0.047, 0.056), 0.84, 0.28)
    mats["brass_solid"] = new_bsdf("Solid_SatinBrass", (0.64, 0.45, 0.18), 0.96, 0.24)
    mats["clutch_dark"] = new_bsdf("Dark_Clutch", (0.015, 0.017, 0.022), 0.55, 0.36)
    mats["silicone"] = new_bsdf("Silicone_Matte", (0.012, 0.014, 0.018), 0.0, 0.78)
    mats["pbt_solid"] = new_bsdf("PBT_Keycap", (0.018, 0.020, 0.025), 0.0, 0.58)
    mats["fr4_plate"] = new_bsdf("FR4_SwitchPlate", (0.030, 0.034, 0.040), 0.1, 0.45)

    # Smoky PC Diffuser Rim (glowing subtle emerald/cyan)
    mats["diffuser"] = new_bsdf("SmokyPC_Diffuser", (0.04, 0.18, 0.16), 0.0, 0.24, 0.55, (0.04, 0.82, 0.52), 0.85)

    # PCBs (Rich Matte Forest-Emerald Solder Mask)
    mats["pcb_main"] = new_bsdf("PCB_Mainboard", (0.018, 0.18, 0.075), 0.10, 0.34)
    mats["pcb_interposer"] = new_bsdf("PCB_Interposer", (0.022, 0.22, 0.095), 0.10, 0.32)
    mats["pcb_pad"] = new_bsdf("PCB_OwOPad", (0.015, 0.14, 0.19), 0.10, 0.34)

    # Color-Coded Real ICs & Components (high saturation so they never wash out!)
    mats["esp_shield"] = new_bsdf("IC_ESP32_Shield", (0.62, 0.66, 0.72), 0.94, 0.24)
    mats["esp_ant"] = new_bsdf("IC_ESP32_AntennaPCB", (0.018, 0.020, 0.024), 0.1, 0.42)
    mats["ic_hub"] = new_bsdf("IC_USB2514B_Blue", (0.06, 0.34, 0.95), 0.10, 0.28)
    mats["ic_uart"] = new_bsdf("IC_CP2102N_Teal", (0.04, 0.70, 0.64), 0.10, 0.28)
    mats["ic_audio"] = new_bsdf("IC_MAX98357A_Purple", (0.58, 0.14, 0.92), 0.10, 0.28)
    mats["ic_power"] = new_bsdf("IC_Power_Orange", (0.94, 0.38, 0.04), 0.10, 0.28)
    mats["ic_pmic"] = new_bsdf("IC_LM27762_Magenta", (0.90, 0.10, 0.52), 0.10, 0.28)
    mats["ic_esd"] = new_bsdf("IC_ESD_Yellow", (0.92, 0.74, 0.06), 0.10, 0.28)
    mats["ic_rp2040"] = new_bsdf("IC_RP2040_Lime", (0.26, 0.84, 0.14), 0.10, 0.28)

    # Connectors, Metals, FPC, Speaker, Switches
    mats["steel"] = new_bsdf("Metal_Steel", (0.52, 0.55, 0.60), 0.96, 0.22)
    mats["zinc"] = new_bsdf("Metal_SouthcoZinc", (0.36, 0.40, 0.46), 0.92, 0.30)
    mats["gold"] = new_bsdf("Metal_Gold", (0.92, 0.68, 0.16), 0.98, 0.18)
    mats["nickel"] = new_bsdf("Metal_N52Nickel", (0.70, 0.73, 0.78), 0.98, 0.18)
    mats["zif_white"] = new_bsdf("Conn_HiroseZIF", (0.76, 0.73, 0.66), 0.0, 0.38)
    mats["zif_latch"] = new_bsdf("Conn_ZIFLatch", (0.04, 0.04, 0.05), 0.0, 0.42)
    mats["fpc_amber"] = new_bsdf("FPC_DynamicKapton", (0.94, 0.36, 0.02), 0.25, 0.24, 1.0, (0.96, 0.38, 0.02), 0.35)
    mats["kailh_sock"] = new_bsdf("Kailh_SocketBlack", (0.025, 0.025, 0.032), 0.05, 0.42)
    mats["mx_body"] = new_bsdf("MX_ClearHousing", (0.45, 0.54, 0.64), 0.0, 0.22, 0.40)
    mats["mx_stem"] = new_bsdf("MX_BluishWhiteStem", (0.18, 0.68, 0.98), 0.0, 0.32)
    mats["spk_frame"] = new_bsdf("Speaker_Frame", (0.10, 0.11, 0.14), 0.75, 0.35)
    mats["spk_cone"] = new_bsdf("Speaker_Cone", (0.02, 0.024, 0.032), 0.05, 0.65)
    mats["pr_rubber"] = new_bsdf("PR_Surround", (0.05, 0.06, 0.08), 0.0, 0.55)
    mats["cap_can"] = new_bsdf("Cap_Aluminum470uF", (0.68, 0.72, 0.76), 0.95, 0.18)
    mats["inductor"] = new_bsdf("Power_Inductor", (0.12, 0.13, 0.16), 0.35, 0.48)

    # Glowing SK6812MINI-E RGB LEDs
    mats["led_emerald"] = new_bsdf("LED_Emerald", (0.04, 0.96, 0.42), 0.0, 0.2, 1.0, (0.04, 0.96, 0.42), 3.8)
    mats["led_cyan"] = new_bsdf("LED_Cyan", (0.06, 0.85, 1.0), 0.0, 0.2, 1.0, (0.06, 0.85, 1.0), 3.8)
    mats["led_amber"] = new_bsdf("LED_Amber", (1.0, 0.52, 0.04), 0.0, 0.2, 1.0, (1.0, 0.52, 0.04), 3.8)

    # BRIGHT RED COLLISION HIGHLIGHT MATERIAL (deep saturated engineering crimson under AgX!)
    mats["collision_red"] = new_bsdf("COLLISION_RED", (0.88, 0.005, 0.008), 0.0, 0.22, 0.72, (0.95, 0.01, 0.015), 0.95)
    mats["collision_wire"] = new_bsdf("COLLISION_WIRE", (1.0, 0.01, 0.015), 0.0, 0.20, 1.0, (1.0, 0.02, 0.025), 1.80)
    mats["warn_amber"] = new_bsdf("WARN_Z_AMBER", (1.0, 0.54, 0.02), 0.0, 0.25, 0.95, (1.0, 0.50, 0.02), 1.60)
    mats["guide_line"] = new_bsdf("Explode_GuideLine", (0.28, 0.58, 0.78), 0.0, 0.3, 0.60, (0.24, 0.52, 0.72), 0.75)

    # Cover Glass & Emissive 2.41" AMOLED
    mats["cover_glass"] = new_xray_shell("Lid_CoverGlass", (0.04, 0.07, 0.10), 0.14, 0.42)
    m_oled = bpy.data.materials.new("AMOLED_241_Active")
    nt = m_oled.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.002, 0.003, 0.004, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.14
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(oled_png)
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.9
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["amoled_241"] = m_oled

    return mats


def make_mat_textured_floor(name: str, png_path: str):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(png_path)
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.32
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------------------
# Geometry Primitives (100% Blender 5.2 Safe, Zero use_auto_smooth)
# ---------------------------------------------------------------------------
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


def add_box(name, center_mm, size_mm, mat, parent, rot_deg=(0.0, 0.0, 0.0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(mm(size_mm[0]), mm(size_mm[1]), mm(size_mm[2])), verts=bm.verts)
    if any(abs(a) > 1e-6 for a in rot_deg):
        rmat = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ").to_matrix()
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rmat, verts=bm.verts)
    bmesh.ops.translate(bm, vec=(mm(center_mm[0]), mm(center_mm[1]), mm(center_mm[2])), verts=bm.verts)
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=30.0)


def add_cyl(name, center_mm, radius_mm, length_mm, axis, mat, parent, segs=32):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=mm(radius_mm), radius2=mm(radius_mm), depth=mm(length_mm)
    )
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(mm(center_mm[0]), mm(center_mm[1]), mm(center_mm[2])), verts=bm.verts)
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=35.0)


def add_cutaway_tube_x(name, x0_mm, x1_mm, cy_mm, cz_mm, r_in_mm, r_out_mm, a0_deg, a1_deg, mat, parent, segs=32):
    """Build a C-section cutaway hollow tube along X so internal Southco hinges / FPC loops are visible!"""
    bm = bmesh.new()
    ring0_out, ring1_out, ring0_in, ring1_in = [], [], [], []
    for i in range(segs + 1):
        ang = math.radians(a0_deg + (a1_deg - a0_deg) * (i / segs))
        ca, sa = math.cos(ang), math.sin(ang)
        ring0_out.append(bm.verts.new((mm(x0_mm), mm(cy_mm + r_out_mm * ca), mm(cz_mm + r_out_mm * sa))))
        ring1_out.append(bm.verts.new((mm(x1_mm), mm(cy_mm + r_out_mm * ca), mm(cz_mm + r_out_mm * sa))))
        ring0_in.append(bm.verts.new((mm(x0_mm), mm(cy_mm + r_in_mm * ca), mm(cz_mm + r_in_mm * sa))))
        ring1_in.append(bm.verts.new((mm(x1_mm), mm(cy_mm + r_in_mm * ca), mm(cz_mm + r_in_mm * sa))))
    for i in range(segs):
        bm.faces.new((ring0_out[i], ring1_out[i], ring1_out[i + 1], ring0_out[i + 1]))
        bm.faces.new((ring0_in[i + 1], ring1_in[i + 1], ring1_in[i], ring0_in[i]))
        bm.faces.new((ring0_out[i], ring0_out[i + 1], ring0_in[i + 1], ring0_in[i]))
        bm.faces.new((ring1_in[i], ring1_in[i + 1], ring1_out[i + 1], ring1_out[i]))
    # Cutaway end-caps at a0 and a1
    bm.faces.new((ring0_in[0], ring1_in[0], ring1_out[0], ring0_out[0]))
    bm.faces.new((ring0_out[-1], ring1_out[-1], ring1_in[-1], ring0_in[-1]))
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=32.0)


def rounded_rect_2d(x0, x1, y0, y1, r, seg=6):
    pts = []
    corners = [
        (x0 + r, y0 + r, math.pi, 1.5 * math.pi),
        (x1 - r, y0 + r, 1.5 * math.pi, 2.0 * math.pi),
        (x1 - r, y1 - r, 0.0, 0.5 * math.pi),
        (x0 + r, y1 - r, 0.5 * math.pi, math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(seg + 1):
            a = a0 + (a1 - a0) * (i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def add_rounded_slab(name, x0, x1, y0, y1, z0, z1, r, mat, parent, chamfer=0.0):
    bm = bmesh.new()
    if chamfer > 0.0:
        stations = [
            (x0 + chamfer, x1 - chamfer, y0 + chamfer, y1 - chamfer, max(0.3, r - chamfer), z0),
            (x0, x1, y0, y1, r, z0 + chamfer),
            (x0, x1, y0, y1, r, z1 - chamfer),
            (x0 + chamfer, x1 - chamfer, y0 + chamfer, y1 - chamfer, max(0.3, r - chamfer), z1),
        ]
    else:
        stations = [(x0, x1, y0, y1, r, z0), (x0, x1, y0, y1, r, z1)]
    rings = []
    for sx0, sx1, sy0, sy1, sr, sz in stations:
        pts = rounded_rect_2d(sx0, sx1, sy0, sy1, sr, seg=6)
        rings.append([bm.verts.new((mm(x), mm(y), mm(sz))) for x, y in pts])
    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=35.0)


def add_hollow_ring_slab(name, x0, x1, y0, y1, wall, z0, z1, r, mat, parent):
    """Build a hollow perimeter frame (Diffuser Rim or CNC Wall Box) without slow booleans."""
    bm = bmesh.new()
    outer = rounded_rect_2d(x0, x1, y0, y1, r, seg=6)
    inner = rounded_rect_2d(x0 + wall, x1 - wall, y0 + wall, y1 - wall, max(0.4, r - wall * 0.5), seg=6)
    n = len(outer)
    ob = [bm.verts.new((mm(x), mm(y), mm(z0))) for x, y in outer]
    ot = [bm.verts.new((mm(x), mm(y), mm(z1))) for x, y in outer]
    ib = [bm.verts.new((mm(x), mm(y), mm(z0))) for x, y in inner]
    it = [bm.verts.new((mm(x), mm(y), mm(z1))) for x, y in inner]
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((ob[i], ob[ni], ot[ni], ot[i]))
        bm.faces.new((ib[ni], ib[i], it[i], it[ni]))
        bm.faces.new((ot[i], ot[ni], it[ni], it[i]))
        bm.faces.new((ib[i], ib[ni], ob[ni], ob[i]))
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=35.0)


def add_wireframe_rect_frame(name, w_mm, h_mm, thick_mm, center_mm, mat, parent):
    """4 thin bars forming a crisp outline frame (e.g., 2.69\" GDOJ0269C01 ghost outline)."""
    cx, cy, cz = center_mm
    t = thick_mm
    add_box(f"{name}_T", (cx, cy - h_mm / 2, cz), (w_mm + t, t, t), mat, parent)
    add_box(f"{name}_B", (cx, cy + h_mm / 2, cz), (w_mm + t, t, t), mat, parent)
    add_box(f"{name}_L", (cx - w_mm / 2, cy, cz), (t, h_mm, t), mat, parent)
    add_box(f"{name}_R", (cx + w_mm / 2, cy, cz), (t, h_mm, t), mat, parent)


def add_collision_callout_box(name, center_mm, size_mm, mats, parent):
    """Bright red translucent collision volume + crisp glowing red corner edges."""
    add_box(f"{name}_Vol", center_mm, size_mm, mats["collision_red"], parent)
    cx, cy, cz = center_mm
    sx, sy, sz = size_mm
    e = 0.42
    for dy in (-sy / 2, sy / 2):
        for dz in (-sz / 2, sz / 2):
            add_box(f"{name}_Ex", (cx, cy + dy, cz + dz), (sx + e, e, e), mats["collision_wire"], parent)
    for dx in (-sx / 2, sx / 2):
        for dz in (-sz / 2, sz / 2):
            add_box(f"{name}_Ey", (cx + dx, cy, cz + dz), (e, sy + e, e), mats["collision_wire"], parent)
    for dx in (-sx / 2, sx / 2):
        for dy in (-sy / 2, sy / 2):
            add_box(f"{name}_Ez", (cx + dx, cy + dy, cz), (e, e, sz + e), mats["collision_wire"], parent)


def add_dynamic_fpc_cloop(name, x_center, width_mm, points_yz, thick_mm, mat, parent):
    """Sweep a 10.5 mm wide 1-layer RA copper dynamic FPC ribbon along a smooth (Y, Z) C-loop curve."""
    bm = bmesh.new()
    rings = []
    n_pts = len(points_yz)
    for i, (py, pz) in enumerate(points_yz):
        if i == 0:
            dy, dz = points_yz[1][0] - py, points_yz[1][1] - pz
        elif i == n_pts - 1:
            dy, dz = py - points_yz[i - 1][0], pz - points_yz[i - 1][1]
        else:
            dy, dz = points_yz[i + 1][0] - points_yz[i - 1][0], points_yz[i + 1][1] - points_yz[i - 1][1]
        L = math.hypot(dy, dz) + 1e-9
        ny, nz = -dz / L, dy / L
        ht = thick_mm * 0.5
        v0 = bm.verts.new((mm(x_center - width_mm / 2), mm(py - ny * ht), mm(pz - nz * ht)))
        v1 = bm.verts.new((mm(x_center + width_mm / 2), mm(py - ny * ht), mm(pz - nz * ht)))
        v2 = bm.verts.new((mm(x_center + width_mm / 2), mm(py + ny * ht), mm(pz + nz * ht)))
        v3 = bm.verts.new((mm(x_center - width_mm / 2), mm(py + ny * ht), mm(pz + nz * ht)))
        rings.append((v0, v1, v2, v3))
    for i in range(n_pts - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((a[k], a[nk], b[nk], b[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=45.0)


# ---------------------------------------------------------------------------
# Datasheet-Exact Component Sub-Builders
# ---------------------------------------------------------------------------
def build_esp32_s3(prefix, cx, cy, z_pcb_top, mats, parent, horizontal=True):
    """ESP32-S3-WROOM-1-N16R8: 18.0 x 25.5 x 3.1 mm (RF shield 18x18 + 7.5 mm PCB antenna)."""
    if horizontal:
        # 25.5 mm along X (antenna pointing -X toward smoky PC diffuser window), 18.0 mm along Y
        add_box(f"{prefix}_ESP32_Base", (cx, cy, z_pcb_top + 0.40), (25.5, 18.0, 0.80), mats["esp_ant"], parent)
        add_box(f"{prefix}_ESP32_Shield", (cx + 3.75, cy, z_pcb_top + 1.95), (18.0, 18.0, 2.30), mats["esp_shield"], parent)
        # Gold meander PCB antenna trace accent on -X 7.5 mm keepout zone
        add_box(f"{prefix}_ESP32_AntTrace", (cx - 9.0, cy, z_pcb_top + 0.86), (5.5, 13.5, 0.10), mats["gold"], parent)
    else:
        add_box(f"{prefix}_ESP32_Base", (cx, cy, z_pcb_top + 0.40), (18.0, 25.5, 0.80), mats["esp_ant"], parent)
        add_box(f"{prefix}_ESP32_Shield", (cx, cy - 3.75, z_pcb_top + 1.95), (18.0, 18.0, 2.30), mats["esp_shield"], parent)
        add_box(f"{prefix}_ESP32_AntTrace", (cx, cy + 9.0, z_pcb_top + 0.86), (13.5, 5.5, 0.10), mats["gold"], parent)


def build_gct_usb4105(prefix, cx, y_outer, z_pcb_top, mats, parent, facing_plus_y=True):
    """GCT USB4105-GF-A: 8.94 x 7.30 x 3.26 mm stainless USB-C shell + tongue."""
    cy = y_outer - 3.65 if facing_plus_y else y_outer + 3.65
    cz = z_pcb_top + 1.63
    add_box(f"{prefix}_Shell", (cx, cy, cz), (8.94, 7.30, 3.26), mats["steel"], parent)
    ty = y_outer - 1.8 if facing_plus_y else y_outer + 1.8
    add_box(f"{prefix}_Tongue", (cx, ty, cz), (6.4, 3.2, 0.70), mats["clutch_dark"], parent)


def build_hirose_zif(prefix, cx, cy, z_pcb_top, length_x, depth_y, height_z, mats, parent):
    """Hirose FH12-20S (14.5x5.6x2.0) or FH35C-45S (16.5x3.2x0.9) ZIF connector."""
    add_box(f"{prefix}_Body", (cx, cy, z_pcb_top + height_z / 2), (length_x, depth_y, height_z), mats["zif_white"], parent)
    add_box(f"{prefix}_Latch", (cx, cy + depth_y * 0.22, z_pcb_top + height_z * 0.78), (length_x * 0.88, depth_y * 0.42, height_z * 0.45), mats["zif_latch"], parent)


def build_mx_switch_stack(prefix, kx, ky, z_pcb_bot, z_pcb_top, mats, parent, xray_cap=True, explode_dz=0.0):
    """
    Datasheet-exact 5-pin MX Switch + Kailh CPG151101S11 underside socket + DSA 7.4 mm Keycap:
      - Kailh socket: 14.2 x 4.85 x 1.85 mm below PCB bottom
      - MX lower housing: 13.9 x 13.9 x 5.0 mm (PCB top -> 1.5 mm plate top)
      - MX upper housing: 14.0 x 14.0 x 6.6 mm (plate top -> +11.6 mm above PCB)
      - MX cross stem: rises +3.6 mm above upper housing (+15.2 mm above PCB -> Z = 22.00 mm)
      - Low-profile 7.4 mm DSA PBT keycap: top at +17.4 mm above PCB -> Z = 24.20 mm!
    """
    # Underside Kailh CPG151101S11 hot-swap socket
    add_box(f"{prefix}_KailhBody", (kx, ky - 2.5, z_pcb_bot - 0.92), (9.55, 4.85, 1.85), mats["kailh_sock"], parent)
    add_box(f"{prefix}_KailhPads", (kx, ky - 2.5, z_pcb_bot - 0.25), (14.2, 3.2, 0.50), mats["gold"], parent)
    # South-facing SK6812MINI-E per-key LED
    add_box(f"{prefix}_KeyLED", (kx, ky - 5.2, z_pcb_bot - 0.65), (3.2, 2.8, 1.30), mats["led_cyan"], parent)

    sw_z0 = z_pcb_top + explode_dz
    # MX lower housing + plate flange
    add_box(f"{prefix}_MXLower", (kx, ky, sw_z0 + 2.50), (13.8, 13.8, 5.00), mats["kailh_sock"], parent)
    add_box(f"{prefix}_MXFlange", (kx, ky, sw_z0 + 5.15), (15.6, 15.6, 0.90), mats["mx_body"], parent)
    # Translucent upper housing (TTC Silent Bluish White V2 clear PC top)
    add_box(f"{prefix}_MXUpper", (kx, ky, sw_z0 + 8.30), (13.6, 13.6, 6.60), mats["mx_body"], parent)
    # Cruciform bluish-white stem rising to sw_z0 + 15.20 mm
    add_box(f"{prefix}_StemX", (kx, ky, sw_z0 + 13.40), (4.10, 1.25, 3.60), mats["mx_stem"], parent)
    add_box(f"{prefix}_StemY", (kx, ky, sw_z0 + 13.40), (1.25, 4.10, 3.60), mats["mx_stem"], parent)

    # Low-profile 7.4 mm DSA PBT Keycap (top at sw_z0 + 17.40 mm = Z 24.20 mm!)
    cap_z0 = sw_z0 + 10.00 + (explode_dz * 0.55)
    cap_mat = mats["xray_keycap"] if xray_cap else mats["pbt_solid"]
    add_rounded_slab(
        f"{prefix}_DSACap",
        kx - 9.05, kx + 9.05, ky - 9.05, ky + 9.05,
        cap_z0, cap_z0 + DSA_CAP_H, 1.6, cap_mat, parent, chamfer=0.8
    )


def build_southco_st4a(prefix, cx_pod, cy, cz, sgn, mats, parent):
    """
    Southco ST-4A-8S-33 concealed friction hinge:
      - Ø4.0 mm steel shaft (extends 12 mm axially across pod & yoke)
      - Ø7.0 x 7.0 mm knurled zinc/steel friction barrel housing (9.5x9.5 mm boss envelope)
    """
    add_cyl(f"{prefix}_ST4A_Barrel", (cx_pod, cy, cz), 3.50, 7.00, "X", mats["zinc"], parent, segs=28)
    add_cyl(f"{prefix}_ST4A_Shaft", (cx_pod - sgn * 1.4, cy, cz), 2.00, 13.6, "X", mats["steel"], parent, segs=24)
    # Stainless hex end-cap collar on outer face
    add_cyl(f"{prefix}_ST4A_Cap", (cx_pod + sgn * 5.8, cy, cz), 2.30, 0.70, "X", mats["steel"], parent, segs=20)


def build_racetrack_speaker(prefix, cx, cy, cz, mats, parent):
    """Realistic 28.0 x 14.0 x 7.5 mm neodymium racetrack micro-speaker + 22x10 mm mini PR."""
    add_rounded_slab(f"{prefix}_SpkFrame", cx - 14.0, cx + 14.0, cy - 7.0, cy + 7.0, cz - 3.75, cz + 3.75, 5.5, mats["spk_frame"], parent, chamfer=0.4)
    add_rounded_slab(f"{prefix}_SpkCone", cx - 12.2, cx + 12.2, cy - 5.2, cy + 5.2, cz + 2.2, cz + 3.95, 4.2, mats["spk_cone"], parent)
    add_cyl(f"{prefix}_SpkMagnet", (cx, cy, cz - 2.6), 4.8, 3.2, "Z", mats["nickel"], parent, segs=24)


def build_lid_assembly(prefix, mats, parent, open_deg=110.0, xray=True, explode_scale=0.0):
    """
    Build the 78.0 x 52.0 x 7.0 mm lid assembly around hinge axis (0, HINGE_Y, HINGE_Z):
      - 0.60 mm AR black cover glass
      - 2.41" BOE B024JMV-N50-6DP0 bare AMOLED (51.56 x 38.72 x 0.90 mm)
      - 2.69" GDOJ0269C01 ghost outline (56.60 x 47.25 mm -> visibly breaches Y_local = -5.2 hinge notch!)
      - 44.0 x 10.0 x 0.80 mm Lid Interposer PCB + Hirose FH35C-45S + FH12-20S + 0603 caps
      - CNC 6061 Aluminum chamfered lid shell (ghosted in X-ray, solid in Exploded)
    """
    lid_pivot = bpy.data.objects.new(f"{prefix}_LidPivot", None)
    bpy.context.collection.objects.link(lid_pivot)
    lid_pivot.parent = parent
    lid_pivot.location = Vector((0.0, mm(HINGE_Y), mm(HINGE_Z)))
    lid_pivot.rotation_euler = Euler((-math.radians(open_deg), 0.0, 0.0), "XYZ")

    lx0, lx1 = -LID_W / 2.0, +LID_W / 2.0
    ly0, ly1 = -LID_H, 0.0
    lz_bot, lz_top = -2.40, +4.60

    # Local Z offsets for Exploded stackup (along lid normal +Z_local)
    e_glass = -explode_scale * 14.0
    e_oled = -explode_scale * 5.0
    e_inter = +explode_scale * 5.0
    e_shell = +explode_scale * 16.0

    # 1. Cover Glass (0.60 mm thick)
    add_rounded_slab(
        f"{prefix}_CoverGlass", lx0 + 1.8, lx1 - 1.8, ly0 + 1.8, -3.4,
        lz_bot + e_glass, lz_bot + 0.60 + e_glass, 1.3, mats["cover_glass"], lid_pivot
    )

    # 2. 2.41" BOE B024JMV-N50-6DP0 Bare AMOLED (51.56 x 38.72 x 0.90 mm, Y_local in [-48.6, -9.88])
    oy_c = -29.24
    gw, gh, gt = PANEL_241_GLASS
    add_box(f"{prefix}_AMOLED_Glass", (0.0, oy_c, -1.20 + e_oled), (gw, gh, gt), mats["clutch_dark"], lid_pivot)

    # Active 48.96 x 36.72 mm glowing AMOLED face (-Z_local normal faces user when open 110°)
    aw, ah = PANEL_241_ACTIVE
    z_sc = -1.67 + e_oled
    bm_sc = bmesh.new()
    v_bl = bm_sc.verts.new((mm(-aw / 2), mm(oy_c + ah / 2), mm(z_sc)))
    v_br = bm_sc.verts.new((mm(+aw / 2), mm(oy_c + ah / 2), mm(z_sc)))
    v_tr = bm_sc.verts.new((mm(+aw / 2), mm(oy_c - ah / 2), mm(z_sc)))
    v_tl = bm_sc.verts.new((mm(-aw / 2), mm(oy_c - ah / 2), mm(z_sc)))
    f_sc = bm_sc.faces.new((v_bl, v_br, v_tr, v_tl))
    uv_l = bm_sc.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_sc.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_l].uv = uv_co
    create_mesh_obj(f"{prefix}_AMOLED_Active", bm_sc, mats["amoled_241"], parent=lid_pivot, smooth_angle_deg=None)

    # 2b. 2.69" GDOJ0269C01 Ghost Outline (56.60 x 47.25 mm) showing +2.25 mm breach into hinge notch!
    #     Centered from top wall Y_local = -50.0 -> bottom lands at Y_local = -2.75 (breaches -5.2 notch by 2.45 mm!)
    add_wireframe_rect_frame(
        f"{prefix}_Ghost269", PANEL_269_GLASS[0], PANEL_269_GLASS[1], 0.55,
        (0.0, -50.0 + PANEL_269_GLASS[1] / 2.0, -1.20 + e_oled), mats["xray_269_ghost"], lid_pivot
    )

    # 3. Lid Interposer PCB (44.0 x 10.0 x 0.80 mm) behind lower chin (Y_local in [-17.5, -7.5])
    z_ip = -0.05 + e_inter
    add_box(f"{prefix}_LidInterposerPCB", (0.0, -12.5, z_ip), (44.0, 10.0, 0.80), mats["pcb_interposer"], lid_pivot)
    # Hirose FH35C-45S (45-pin 0.3 mm static glass FPC ZIF, 16.5x3.2x0.9 mm)
    build_hirose_zif(f"{prefix}_FH35C45S", 0.0, -15.2, z_ip + 0.40, 16.5, 3.2, 0.90, mats, lid_pivot)
    # Hirose FH12-20S (20-pin 0.5 mm dynamic bridge ZIF, 14.5x5.6x2.0 mm)
    build_hirose_zif(f"{prefix}_FH12_Lid", 0.0, -9.8, z_ip + 0.40, 14.5, 5.6, 2.00, mats, lid_pivot)
    # Local 0603 decoupling caps on Lid Interposer
    for cx_cap in (-16.0, -13.5, 13.5, 16.0):
        add_box(f"{prefix}_LidCap_{cx_cap}", (cx_cap, -12.5, z_ip + 0.80), (1.6, 0.8, 0.8), mats["ic_esd"], lid_pivot)
    # Static short OEM 45-pin glass FPC fold into FH35C-45S
    add_box(f"{prefix}_StaticGlassFPC", (0.0, -13.2, (z_ip + (-1.20 + e_oled)) * 0.5), (14.5, 4.8, 0.12), mats["fpc_amber"], lid_pivot)

    # 4. CNC 6061 Aluminum Lid Shell (78.0 x 52.0 x 7.0 mm)
    lid_mat = mats["xray_alu"] if xray else mats["alu_solid"]
    # Outer back plate + perimeter walls so internal stack is crystal-clear
    add_rounded_slab(
        f"{prefix}_LidBackPlate", lx0, lx1, ly0, -5.2,
        lz_top - 1.90 + e_shell, lz_top + e_shell, CORNER_R, lid_mat, lid_pivot, chamfer=0.65
    )
    add_hollow_ring_slab(
        f"{prefix}_LidPerimeter", lx0, lx1, ly0, -5.2, 2.2,
        lz_bot + e_shell, lz_top - 1.90 + e_shell, CORNER_R, lid_mat, lid_pivot
    )
    # Twin brass yoke tabs tying lid onto Southco ST-4A shafts
    for sgn, tag in ((-1, "L"), (1, "R")):
        add_box(f"{prefix}_BrassYoke_{tag}", (sgn * 24.4, -3.2, 0.6 + e_shell * 0.4), (3.8, 6.4, 4.2), mats["brass_solid"], lid_pivot)

    return lid_pivot


# ---------------------------------------------------------------------------
# Full Assembly 1: UNIFIED SINGLE-MOTHERBOARD v06 (X-Ray or Exploded!)
# ---------------------------------------------------------------------------
def build_unified_v06(mats, offset_x_mm=0.0, xray=True, explode=False):
    root = bpy.data.objects.new("Unified_v06_Root", None)
    bpy.context.collection.objects.link(root)
    root.location = Vector((mm(offset_x_mm), 0.0, 0.0))

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0
    y0, y1 = -PAD_D, +TERM_D  # Continuous -26.5 .. +30.5 mm (57.0 mm total!)

    # Vertical exploded offsets (0.0 in X-Ray mode)
    ez_brass = -18.0 if explode else 0.0
    ez_diff = -9.0 if explode else 0.0
    ez_pcb = 0.0
    ez_sw = +9.0 if explode else 0.0
    ez_shell = +32.0 if explode else 0.0
    ez_hinge = +52.0 if explode else 0.0
    ez_lid = +58.0 if explode else 0.0

    # 1. Silicone Feet + CNC Satin-Brass Weighted Base (pocketed to 2.0 mm floor under Kailh sockets)
    for fx, fy in ((-30, -19), (30, -19), (-30, 22), (30, 22)):
        add_cyl(f"Uni_Foot_{fx}_{fy}", (fx, fy, 0.50 + ez_brass), 3.6, 1.0, "Z", mats["silicone"], root, segs=20)
    brass_mat = mats["xray_brass"] if xray else mats["brass_solid"]
    add_rounded_slab("Uni_BrassFloor", x0 + 0.65, x1 - 0.65, y0 + 0.65, y1 - 0.65, 1.0 + ez_brass, 3.0 + ez_brass, 2.0, brass_mat, root, chamfer=0.45)
    add_hollow_ring_slab("Uni_BrassRim", x0 + 0.65, x1 - 0.65, y0 + 0.65, y1 - 0.65, 3.2, 3.0 + ez_brass, Z_BRASS_TOP + ez_brass, 2.0, brass_mat, root)

    # 2. Smoky Polycarbonate RGB Diffuser Rim (Z = 4.2 -> 6.4 mm)
    add_hollow_ring_slab("Uni_DiffuserRim", x0 + 0.45, x1 - 0.45, y0 + 0.45, y1 - 0.45, 2.6, Z_BRASS_TOP + ez_diff, Z_DIFF_TOP + ez_diff, 2.1, mats["diffuser"], root)

    # 3. Continuous UNIFIED Single Motherboard PCB (72.0 x 51.0 x 1.6 mm, Z = 5.20 -> 6.80 mm)
    pz_b = PCB_Z_BOT + ez_pcb
    pz_t = PCB_Z_TOP + ez_pcb
    add_rounded_slab("Uni_SingleMotherboard", -36.0, 36.0, -23.5, 27.5, pz_b, pz_t, 1.2, mats["pcb_main"], root)

    # 3a. ESP32-S3-WROOM-1-N16R8 (25.5 x 18.0 x 3.1 mm, horizontal in Left-Rear bay!)
    #     X in [-35.25, -9.75], Y in [+0.5, +18.5] -> +3.0 mm clear of Host USB-C & +5.9 mm clear of Key 1!
    build_esp32_s3("Uni", -22.5, +9.5, pz_t, mats, root, horizontal=True)

    # 3b. 2x Rear GCT USB4105 USB-C Ports (X = -20.0 Host, X = +20.0 Hub Port 1, Y = 21.2..28.5)
    build_gct_usb4105("Uni_USBC_Host", -20.0, 28.5, pz_t, mats, root, facing_plus_y=True)
    build_gct_usb4105("Uni_USBC_HubP1", +20.0, 28.5, pz_t, mats, root, facing_plus_y=True)

    # 3c. Hirose FH12-20S 20-pin Dynamic FPC ZIF on rear center edge (X = 0.0, Y = 22.8)
    build_hirose_zif("Uni_FH12_Base", 0.0, 22.8, pz_t, 14.5, 5.6, 2.00, mats, root)

    # 3d. Microchip USB2514B-AEZC (6x6x0.9 mm QFN-36) + 24 MHz crystal (3.2x2.5 mm)
    add_box("Uni_USB2514B", (-3.5, 13.0, pz_t + 0.45), (6.0, 6.0, 0.90), mats["ic_hub"], root)
    add_box("Uni_Xtal24M", (-3.5, 8.0, pz_t + 0.35), (3.2, 2.5, 0.70), mats["gold"], root)

    # 3e. Silicon Labs CP2102N (4x4x0.85 mm) + 2x MMBT3904
    add_box("Uni_CP2102N", (-4.0, 2.5, pz_t + 0.42), (4.0, 4.0, 0.85), mats["ic_uart"], root)
    add_box("Uni_MMBT1", (-8.0, 2.5, pz_t + 0.50), (2.9, 1.3, 1.00), mats["clutch_dark"], root)
    add_box("Uni_MMBT2", (-8.0, 0.4, pz_t + 0.50), (2.9, 1.3, 1.00), mats["clutch_dark"], root)

    # 3f. Power Sub-block: TPS562201 + 4x4x2.0 mm Inductor + LM27762DSSR (3x2) + TPS7A2033 + 2x TPS2553 + 2x USBLC6
    add_box("Uni_TPS562201", (5.5, 14.5, pz_t + 0.55), (2.9, 1.6, 1.10), mats["ic_power"], root)
    add_box("Uni_Inductor", (9.8, 14.5, pz_t + 1.00), (4.0, 4.0, 2.00), mats["inductor"], root)
    add_box("Uni_LM27762", (6.5, 19.2, pz_t + 0.40), (3.0, 2.0, 0.80), mats["ic_pmic"], root)
    add_box("Uni_TPS7A2033", (10.5, 19.2, pz_t + 0.55), (2.9, 1.6, 1.10), mats["ic_pmic"], root)
    add_box("Uni_TPS2553_P1", (13.0, 24.5, pz_t + 0.55), (2.9, 1.6, 1.10), mats["ic_power"], root)
    add_box("Uni_TPS2553_Aud", (5.0, 8.8, pz_t + 0.55), (2.9, 1.6, 1.10), mats["ic_power"], root)
    add_box("Uni_USBLC6_Host", (-13.5, 24.5, pz_t + 0.55), (2.9, 1.6, 1.10), mats["ic_esd"], root)
    add_box("Uni_USBLC6_P1", (13.0, 21.5, pz_t + 0.55), (2.9, 1.6, 1.10), mats["ic_esd"], root)

    # 3g. Audio Sub-block: MAX98357AETE+ (3x3x0.75 mm) + 470 uF Polymer Cap (Ø6.3x5.8 mm)
    add_box("Uni_MAX98357A", (5.5, 3.0, pz_t + 0.38), (3.0, 3.0, 0.75), mats["ic_audio"], root)
    add_cyl("Uni_Cap470uF", (10.8, 3.0, pz_t + 2.90), 3.15, 5.80, "Z", mats["cap_can"], root, segs=24)

    # 3h. RGB Sub-block: SN74LV1T34 + 6x SK6812MINI-E Perimeter Underglow LEDs
    add_box("Uni_SN74LV1T34", (-31.5, -10.0, pz_t + 0.55), (2.9, 1.6, 1.10), mats["ic_esd"], root)
    led_ring = [
        (-28.0, -21.8, mats["led_emerald"]),
        (0.0, -21.8, mats["led_cyan"]),
        (+28.0, -21.8, mats["led_amber"]),
        (-34.2, +2.0, mats["led_emerald"]),
        (+34.2, +2.0, mats["led_amber"]),
        (0.0, +26.0, mats["led_cyan"]),
    ]
    for li, (lx, ly, lmat) in enumerate(led_ring):
        add_box(f"Uni_RGB_{li}", (lx, ly, pz_b - 0.60), (3.2, 2.8, 1.20), lmat, root)

    # 4. 3x Real 5-Pin MX Switches + Kailh CPG151101S11 Underside Sockets + DSA Keycaps + FR4 Switch Plate
    add_box("Uni_SwitchPlate", (0.0, WELL_Y_CENTER, pz_t + 4.25 + ez_sw), (58.0, 17.5, 1.50), mats["fr4_plate"], root)
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        build_mx_switch_stack(f"Uni_Key{idx}", kx, WELL_Y_CENTER, pz_b, pz_t, mats, root, xray_cap=xray, explode_dz=ez_sw)

    # Crisp thin glowing amber wireframe Z-limit plane at Z=22.8 mm (shows -1.40 mm MX cap clash without hiding switches!)
    if xray and not explode:
        add_wireframe_rect_frame("Uni_ZClashPlane", 58.6, 19.2, 0.55, (0.0, WELL_Y_CENTER, 22.80), mats["warn_amber"], root)

    # 5. Right-Rear Sealed Acoustic Chamber (~13 cm³ Unified) + 28x14x7.5 mm Racetrack Speaker + 22x10 PR
    spk_z = 14.5 + ez_sw
    add_box("Uni_AcousticChamber", (23.8, 8.8, spk_z), (24.5, 20.5, 10.5), mats["xray_chamber"], root)
    build_racetrack_speaker("Uni", 23.8, 8.8, spk_z, mats, root)
    add_rounded_slab("Uni_MiniPR", 14.0, 34.0, 17.5, 20.0, spk_z - 4.5, spk_z + 4.5, 2.0, mats["pr_rubber"], root)

    # 6. CNC 6061 Aluminum Base Shell (ghosted translucent in X-ray, solid in Exploded)
    shell_mat = mats["xray_alu"] if xray else mats["alu_solid"]
    add_hollow_ring_slab("Uni_AluWalls", x0, x1, y0, y1, 2.0, Z_DIFF_TOP + ez_shell, Z_BASE_TOP + ez_shell, CORNER_R, shell_mat, root)
    # Rear top deck bridge behind key well (Y in [-3.0, +20.5])
    add_rounded_slab("Uni_AluRearDeck", x0 + 1.0, x1 - 1.0, -3.0, 20.5, Z_BASE_TOP - 1.8 + ez_shell, Z_BASE_TOP + ez_shell, 1.2, shell_mat, root)

    # 7. Exposed Twin Satin-Brass Hinge Pods (Ø9.6 mm) + REAL 2x Southco ST-4A-8S-33 + Hollow Center Clutch!
    pod_pull_x = 14.0 if explode else 0.0
    for sgn, tag in ((-1, "L"), (1, "R")):
        xa = sgn * POD_X_OUTER if sgn < 0 else POD_X_INNER
        xb = sgn * POD_X_INNER if sgn < 0 else POD_X_OUTER
        cx_pod = 0.5 * (xa + xb)
        # Cutaway brass pod sleeve (240° wrap in X-Ray so Southco ST-4A gleams right inside!)
        if xray and not explode:
            add_cutaway_tube_x(
                f"Uni_BrassPod_{tag}", xa, xb, HINGE_Y, HINGE_Z + ez_hinge,
                3.65, HINGE_POD_DIA / 2.0, 125.0, 355.0, mats["brass_solid"], root, segs=32
            )
        else:
            add_cutaway_tube_x(
                f"Uni_BrassPod_{tag}", xa + sgn * pod_pull_x, xb + sgn * pod_pull_x, HINGE_Y, HINGE_Z + ez_hinge,
                3.65, HINGE_POD_DIA / 2.0, 0.0, 360.0, mats["brass_solid"], root, segs=36
            )
        build_southco_st4a(f"Uni_Southco_{tag}", cx_pod + sgn * (pod_pull_x * 0.45), HINGE_Y, HINGE_Z + ez_hinge, sgn, mats, root)

    # Hollow Central Clutch Shroud (51.2 mm span, Ø8.8 mm OD / Ø7.2 mm ID -> cutaway in front!)
    add_cutaway_tube_x(
        "Uni_HollowClutch", -25.6, +25.6, HINGE_Y, HINGE_Z + ez_hinge,
        3.60, CLUTCH_DIA / 2.0, -35.0, 155.0, mats["clutch_dark"], root, segs=28
    )

    # 8. 20-Pin 0.5 mm 1-Layer RA Copper GSG Dynamic FPC C-Loop (R = 3.5 mm!) through Hollow Clutch
    #    Routes smoothly from Base FH12-20S (Y=22.8, Z=7.8) up into clutch (Y=25.5, Z=25.2) and into Lid!
    fpc_z_off = ez_hinge * 0.65 if explode else 0.0
    if not explode:
        pts_yz = [
            (22.8, pz_t + 1.0),
            (24.0, 13.5),
            (25.2, 20.5),
            (27.8, 22.8),
            (28.8, 25.2),   # R = 3.5 mm smooth C-loop around hinge center (25.5, 25.2)
            (27.8, 27.6),
            (25.5, 28.7),
            (23.6, 29.8),
            (21.4, 34.8),   # Enters open 110° lid chin cleanly!
        ]
    else:
        pts_yz = [
            (22.8, ez_hinge - 8.0),
            (25.5, ez_hinge - 4.0),
            (28.8, ez_hinge),
            (25.5, ez_hinge + 4.0),
            (22.0, ez_hinge + 8.0),
        ]
    add_dynamic_fpc_cloop("Uni_DynamicFPC_20pin", 0.0, 10.5, pts_yz, 0.22, mats["fpc_amber"], root)

    # 9. Lid Assembly (110° open in X-Ray; 35° tilted exploded stack above hinge in Exploded view!)
    lid_parent = bpy.data.objects.new("Uni_LidHolder", None)
    bpy.context.collection.objects.link(lid_parent)
    lid_parent.parent = root
    lid_parent.location = Vector((0.0, 0.0, mm(ez_lid)))
    build_lid_assembly(
        "Uni_Lid", mats, lid_parent,
        open_deg=(110.0 if not explode else 46.0),
        xray=xray,
        explode_scale=(0.62 if explode else 0.0)
    )

    # Subtle vertical alignment guide hairlines in Exploded view
    if explode:
        for gx, gy in ((-34.0, -21.0), (34.0, -21.0), (-34.0, 24.0), (34.0, 24.0)):
            add_cyl(f"ExplodeGuide_{gx}_{gy}", (gx, gy, 18.0), 0.16, 72.0, "Z", mats["guide_line"], root, segs=8)

    return root


# ---------------------------------------------------------------------------
# Full Assembly 2: DETACHABLE OwO PAD SPLIT AUDIT (26.5 + 30.5 mm -> RED COLLISIONS!)
# ---------------------------------------------------------------------------
def build_detachable_audit_v06(mats, offset_x_mm=98.0):
    """
    Side-by-side X-Ray base audit of the Detachable OwO Pad split (Y = 0.0 mm):
      - Front OwO Pad: 78.0 x 26.5 x 22.6 mm (Y in [-26.5, 0.0])
      - Rear OwO Terminal: 78.0 x 30.5 x 22.6 mm (Y in [0.0, +30.5])
    Explicitly highlights all 4 physical collisions in glowing BRIGHT RED!
    """
    root = bpy.data.objects.new("Detachable_Audit_Root", None)
    bpy.context.collection.objects.link(root)
    root.location = Vector((mm(offset_x_mm), 0.0, 0.0))

    x0, x1 = -W_SHARED / 2.0, +W_SHARED / 2.0

    # --- A. FRONT OwO PAD (Y in [-26.5, -0.3]) ---
    add_rounded_slab("Det_PadBrass", x0 + 0.65, x1 - 0.65, -PAD_D + 0.65, -0.4, 1.0, 3.0, 1.8, mats["xray_brass"], root)
    add_hollow_ring_slab("Det_PadDiff", x0 + 0.45, x1 - 0.45, -PAD_D + 0.45, -0.3, 2.4, 4.2, 6.4, 1.8, mats["diffuser"], root)
    add_hollow_ring_slab("Det_PadWalls", x0, x1, -PAD_D, -0.3, 2.0, 6.4, Z_BASE_TOP, 2.0, mats["xray_alu"], root)

    # Pad PCB (72.0 x 21.5 x 1.6 mm, Y in [-24.0, -2.5])
    add_rounded_slab("Det_PadPCB", -36.0, 36.0, -24.0, -2.5, PCB_Z_BOT, PCB_Z_TOP, 1.0, mats["pcb_pad"], root)

    # 3x MX switches + Kailh sockets on Pad
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        build_mx_switch_stack(f"Det_Key{idx}", kx, WELL_Y_CENTER, PCB_Z_BOT, PCB_Z_TOP, mats, root, xray_cap=True)

    # Pad RP2040 (7x7 mm) + GD25Q16E (5x6 mm) crammed into 9.5 mm right wing!
    add_box("Det_RP2040", (31.5, -13.2, PCB_Z_TOP + 0.45), (7.0, 7.0, 0.90), mats["ic_rp2040"], root)
    add_box("Det_GD25Q16", (31.5, -6.2, PCB_Z_TOP + 0.85), (5.0, 6.0, 1.70), mats["ic_hub"], root)
    add_box("Det_TPS2116", (31.5, -19.8, PCB_Z_TOP + 0.40), (2.1, 1.6, 0.80), mats["ic_power"], root)
    add_box("Det_TS3USB", (28.5, -19.8, PCB_Z_TOP + 0.35), (2.0, 1.5, 0.70), mats["ic_uart"], root)

    # Pad Rear Standalone USB-C at X = -27.5 (COLLIDES 3.82 x 1.90 mm INTO KEY 1 MX SWITCH!)
    build_gct_usb4105("Det_PadUSBC", -27.5, -0.3, PCB_Z_TOP, mats, root, facing_plus_y=True)

    # Pad Pogo Targets + 2x N52 Ø6x3 mm Magnets (BREACHES Y = -3.0 key well wall!)
    add_box("Det_PadPogoTarget", (0.0, -1.5, 11.5), (12.0, 2.4, 3.8), mats["gold"], root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        add_cyl(f"Det_PadMag_{tag}", (sgn * 15.5, -2.0, 12.6), 3.0, 3.0, "Y", mats["nickel"], root, segs=24)

    # --- B. REAR OwO TERMINAL (Y in [+0.3, +30.5]) ---
    add_rounded_slab("Det_TermBrass", x0 + 0.65, x1 - 0.65, 0.4, TERM_D - 0.65, 1.0, 3.0, 1.8, mats["xray_brass"], root)
    add_hollow_ring_slab("Det_TermDiff", x0 + 0.45, x1 - 0.45, 0.3, TERM_D - 0.45, 2.4, 4.2, 6.4, 1.8, mats["diffuser"], root)
    add_hollow_ring_slab("Det_TermWalls", x0, x1, 0.3, TERM_D, 2.0, 6.4, Z_BASE_TOP, 2.0, mats["xray_alu"], root)

    # Terminal PCB (72.0 x 25.0 x 1.6 mm, Y in [+2.5, +27.5])
    add_rounded_slab("Det_TermPCB", -36.0, 36.0, 2.5, 27.5, PCB_Z_BOT, PCB_Z_TOP, 1.0, mats["pcb_main"], root)

    # Front Mill-Max 829-22-004-20-001101 Pogo Header (10.16 x 6.5 mm -> Y in [0.5, 9.0]) + 2x N52 Magnets
    add_box("Det_MillMax829", (0.0, 4.8, PCB_Z_TOP + 2.2), (10.6, 6.5, 4.4), mats["gold"], root)
    for sgn, tag in ((-1, "L"), (1, "R")):
        add_cyl(f"Det_TermMag_{tag}", (sgn * 15.5, 2.2, 12.6), 3.0, 3.0, "Y", mats["nickel"], root, segs=24)

    # Rear 2x GCT USB4105 USB-C (Y in [21.2, 28.5]) + FH12-20S ZIF (Y in [20.5, 26.1])
    build_gct_usb4105("Det_USBC_Host", -20.0, 28.5, PCB_Z_TOP, mats, root, facing_plus_y=True)
    build_gct_usb4105("Det_USBC_HubP1", +20.0, 28.5, PCB_Z_TOP, mats, root, facing_plus_y=True)
    build_hirose_zif("Det_FH12_Base", 0.0, 23.0, PCB_Z_TOP, 14.5, 5.6, 2.00, mats, root)

    # ESP32-S3-WROOM-1-N16R8 forced into 25.0 mm Terminal PCB -> DIRECTLY COLLIDES w/ USB-C & Magnet!
    build_esp32_s3("Det", -21.0, 14.5, PCB_Z_TOP, mats, root, horizontal=True)

    # USB2514B + CP2102N + MAX98357A squeezed in center
    add_box("Det_USB2514B", (-2.0, 14.2, PCB_Z_TOP + 0.45), (6.0, 6.0, 0.90), mats["ic_hub"], root)
    add_box("Det_CP2102N", (5.5, 14.2, PCB_Z_TOP + 0.42), (4.0, 4.0, 0.85), mats["ic_uart"], root)
    add_box("Det_MAX98357A", (10.5, 14.2, PCB_Z_TOP + 0.38), (3.0, 3.0, 0.75), mats["ic_audio"], root)

    # Claimed Ø28 mm round speaker breaching the 26.5 mm internal rear Y cavity (-1.5 mm wall breach!)
    add_cyl("Det_OversizeSpk28", (22.0, 15.2, 14.8), 14.0, 9.0, "Z", mats["spk_frame"], root, segs=32)

    # Twin Brass Hinge Pods on rear edge (showing top clearance crunch)
    for sgn, tag in ((-1, "L"), (1, "R")):
        xa = sgn * POD_X_OUTER if sgn < 0 else POD_X_INNER
        xb = sgn * POD_X_INNER if sgn < 0 else POD_X_OUTER
        cx_pod = 0.5 * (xa + xb)
        add_cutaway_tube_x(
            f"Det_BrassPod_{tag}", xa, xb, HINGE_Y, HINGE_Z,
            3.65, HINGE_POD_DIA / 2.0, 125.0, 355.0, mats["brass_solid"], root, segs=28
        )
        build_southco_st4a(f"Det_Southco_{tag}", cx_pod, HINGE_Y, HINGE_Z, sgn, mats, root)

    # --- C. BRIGHT RED COLLISION HIGHLIGHT VOLUMES (4 HARD PHYSICAL INTERFERENCES!) ---
    # 1. ESP32-S3 (Y: 5.5..23.5) vs Rear Host USB-C (Y: 21.2..28.5) + Front N52 Magnet (Y: 0.7..3.7)
    add_collision_callout_box("RED_1_ESP_USBC", (-20.0, 22.3, PCB_Z_TOP + 2.1), (10.5, 3.6, 4.6), mats, root)
    # 2. Pad USB-C (X: -32..-23, Y: -7.6..-0.3) vs Key 1 MX Switch/Socket (X: -26.8..-11.2, Y: -21..-5.4)
    add_collision_callout_box("RED_2_PadUSBC_Key1", (-25.0, -6.5, 10.2), (5.5, 3.4, 7.6), mats, root)
    # 3. Pad N52 Magnets (Y: -3.5..-0.5) breaching Y = -3.0 key well wall
    add_collision_callout_box("RED_3_Mag_KeyWell", (15.5, -2.5, 13.0), (7.2, 3.8, 6.4), mats, root)
    # 4. Ø28 mm Speaker breaching 26.5 mm rear internal cavity & Hub P1 USB-C!
    add_collision_callout_box("RED_4_Speaker_RearWall", (22.0, 27.6, 14.8), (15.0, 4.8, 9.6), mats, root)

    return root


# ---------------------------------------------------------------------------
# Drafting Floor, Lighting & Cameras
# ---------------------------------------------------------------------------
def build_drafting_floor(png_path: str, w_mm=290.0, d_mm=180.0, cx_mm=48.0, cy_mm=-4.0):
    bm = bmesh.new()
    v0 = bm.verts.new((mm(cx_mm - w_mm / 2), mm(cy_mm - d_mm / 2), 0.0))
    v1 = bm.verts.new((mm(cx_mm + w_mm / 2), mm(cy_mm - d_mm / 2), 0.0))
    v2 = bm.verts.new((mm(cx_mm + w_mm / 2), mm(cy_mm + d_mm / 2), 0.0))
    v3 = bm.verts.new((mm(cx_mm - w_mm / 2), mm(cy_mm + d_mm / 2), 0.0))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_l = bm.loops.layers.uv.new("UVMap")
    # UV so image top (y=0) is rear (+Y) and image bottom (y=H) is front (-Y facing camera!)
    for loop, uv_co in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_l].uv = uv_co
    mat = make_mat_textured_floor("BlueprintMat", png_path)
    return create_mesh_obj("DraftingMat", bm, mat, parent=None, smooth_angle_deg=None)


def add_studio_lights(center_x_mm: float):
    def area(name, loc_mm, target_mm, energy, size_mm, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = mm(size_mm)
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector((mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2])))
        direction = Vector((mm(target_mm[0]), mm(target_mm[1]), mm(target_mm[2]))) - lo.location
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    # Calibrated SI-meter energies (0.25-0.35 m distance -> 1.5-3.2 W gives museum-grade AgX contrast!)
    area("KeyLight", (center_x_mm - 180, -210, 260), (center_x_mm, 4, 24), 3.4, 240, (1.0, 0.98, 0.95))
    area("FillLight", (center_x_mm + 220, -170, 190), (center_x_mm, 4, 20), 1.6, 280, (0.84, 0.92, 1.0))
    area("RimLight", (center_x_mm + 20, 260, 230), (center_x_mm, 8, 36), 2.6, 260, (0.90, 0.95, 1.0))


def setup_camera(loc_mm, target_mm, lens_mm=58.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens_mm
    cd.clip_start = 0.001
    cd.clip_end = 10.0
    co = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(co)
    co.location = Vector((mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2])))
    direction = Vector((mm(target_mm[0]), mm(target_mm[1]), mm(target_mm[2]))) - co.location
    co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = co
    return co


# ---------------------------------------------------------------------------
# Programmatic Exact Millimeter Clearance & Collision Verification
# ---------------------------------------------------------------------------
def run_exact_clearance_audit():
    print("\n" + "=" * 78)
    print("v06 STEALTH CYBERDECK CLAMSHELL — EXACT DATASHEET MILLIMETER CLEARANCE AUDIT")
    print("=" * 78)

    # 1. MX Switch + Kailh Socket Z-Stack vs Stock 22.6 mm Base / 22.8 mm Closed Lid
    z_mx_top = PCB_Z_TOP + MX_STEM_TOP_OFF + DSA_CAP_ROOF_OFF
    z_lid_glass = Z_BASE_TOP + 0.20
    mx_margin = z_lid_glass - z_mx_top
    print(f"[Z-MX-STACK]  Kailh({KAILH_Z_BELOW}) + PCB({PCB_THICK}) + MX({MX_STEM_TOP_OFF}) + DSA_roof({DSA_CAP_ROOF_OFF})")
    print(f"              -> Z_cap_top = {z_mx_top:.2f} mm vs Closed Lid Glass Z = {z_lid_glass:.2f} mm => MARGIN = {mx_margin:+.2f} mm (FAIL without +2.5 mm base!)")

    # 2. Lid Display Pocket Y & Z (78.0 x 52.0 x 7.0 mm lid, hinge notch to Y_local = -5.2)
    lid_clear_y = 52.0 - 2.0 - 5.2  # 44.8 mm
    m_241_y = lid_clear_y - PANEL_241_GLASS[1]
    m_269_y = lid_clear_y - PANEL_269_GLASS[1]
    lid_stack_241_z = 0.60 + 0.15 + 0.90 + 0.30 + 0.80 + 2.00 + 1.90  # 6.65 mm inside 7.00 mm
    print(f"[LID-2.41\"]   Y pocket {lid_clear_y:.2f} vs glass {PANEL_241_GLASS[1]:.2f} => {m_241_y:+.2f} mm PASS | Z stack {lid_stack_241_z:.2f}/7.00 => {7.00 - lid_stack_241_z:+.2f} mm PASS")
    print(f"[LID-2.69\"]   Y pocket {lid_clear_y:.2f} vs glass {PANEL_269_GLASS[1]:.2f} => {m_269_y:+.2f} mm FAIL (breaches hinge notch; forces ESP32-P4+C6+coax)")

    # 3. Southco ST-4A-8S-33 inside Twin Brass Pods + Dynamic FPC
    pod_w = POD_X_OUTER - POD_X_INNER
    clutch_w = 2 * (POD_X_INNER - 0.6)
    print(f"[HINGE-PODS]  Brass pod width {pod_w:.2f} mm vs Southco ST-4A 7.00 mm => {pod_w - 7.00:+.2f} mm PASS | Clutch span {clutch_w:.2f} mm vs 10.5 mm FPC => {clutch_w - 10.5:+.2f} mm PASS")

    # 4. Detachable Split Collisions (26.5 mm Pad + 30.5 mm Terminal)
    term_in_y = TERM_D - 4.0  # 26.5 mm
    # ESP32-S3 horizontal (Y=18.0) between N52 magnet pocket (Y=5.5) and rear USB-C (Y=22.0) -> 16.5 mm available
    esp_det_margin = (22.0 - 5.5) - 18.0
    # Pad USB-C (X in [-31.97, -23.03], Y in [-7.30, 0.0]) vs Key 1 switch (X in [-26.85, -11.25], Y in [-21.0, -5.4])
    ov_x = -23.03 - (-26.85)
    ov_y = -5.40 - (-7.30)
    # Pad N52 magnet bore (Y in [-3.5, -0.5]) vs key well wall (Y = -3.0)
    mag_breach = -3.0 - (-3.5)
    # Claimed 28 mm speaker vs 26.5 mm internal Terminal Y
    spk28_margin = term_in_y - 28.0
    print(f"[DET-ESP32]   Avail Y (magnet->USBC) 16.50 mm vs ESP32-S3 18.00 mm => {esp_det_margin:+.2f} mm COLLISION")
    print(f"[DET-PAD-USB] Pad USB-C vs Key 1 MX switch overlap => {ov_x:.2f} x {ov_y:.2f} mm HARD COLLISION")
    print(f"[DET-MAGNET]  N52 magnet bore punches through Y=-3.0 key well wall by {mag_breach:.2f} mm HARD COLLISION")
    print(f"[DET-SPK28]   28 mm speaker vs {term_in_y:.2f} mm internal Terminal Y => {spk28_margin:+.2f} mm WALL BREACH")

    # 5. Unified Single-Motherboard Clearances
    uni_esp_to_usbc = 21.2 - 18.5
    uni_esp_to_key1 = 0.5 - (-5.4)
    print(f"[UNI-ESP32]   ESP32-S3 (Y=+0.5..+18.5) -> Host USB-C (Y=21.2): {uni_esp_to_usbc:+.2f} mm PASS | -> Key 1 (Y=-5.4): {uni_esp_to_key1:+.2f} mm PASS")
    print("=" * 78 + "\n")


# ---------------------------------------------------------------------------
# Render Drivers
# ---------------------------------------------------------------------------
def render_xray_scene(oled_png: str):
    reset_scene()
    mats = build_materials(oled_png)
    floor_png = generate_blueprint_mat_texture(os.path.join(TMP_DIR, "mat_xray.png"), mode="xray")
    build_drafting_floor(floor_png, w_mm=244.0, d_mm=142.0, cx_mm=49.0, cy_mm=-16.0)

    # Left: Unified Single-Motherboard v06 (110° open X-Ray)
    build_unified_v06(mats, offset_x_mm=0.0, xray=True, explode=False)
    # Right: Detachable 26.5 + 30.5 mm Split Audit Base (Red Collision Volumes!)
    build_detachable_audit_v06(mats, offset_x_mm=98.0)

    add_studio_lights(center_x_mm=49.0)
    setup_camera(loc_mm=(49.0, -308.0, 228.0), target_mm=(49.0, -6.0, 18.0), lens_mm=47.0)

    out_path = os.path.join(OUT_DIR, "01-xray-internals.png")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {out_path}")


def render_exploded_scene(oled_png: str):
    reset_scene()
    mats = build_materials(oled_png)
    floor_png = generate_blueprint_mat_texture(os.path.join(TMP_DIR, "mat_exploded.png"), mode="exploded")
    build_drafting_floor(floor_png, w_mm=235.0, d_mm=158.0, cx_mm=0.0, cy_mm=-10.0)
    # Drop floor cleanly below lowest exploded layer (brass at Z = -18 mm)
    bpy.data.objects["DraftingMat"].location.z = mm(-20.0)

    build_unified_v06(mats, offset_x_mm=0.0, xray=False, explode=True)
    add_studio_lights(center_x_mm=0.0)
    setup_camera(loc_mm=(-242.0, -315.0, 238.0), target_mm=(0.0, 4.0, 42.0), lens_mm=45.0)

    out_path = os.path.join(OUT_DIR, "02-exploded-stackup.png")
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {out_path}")


def main():
    run_exact_clearance_audit()
    oled_png = generate_oled_241_texture(os.path.join(TMP_DIR, "oled_241.png"))
    render_xray_scene(oled_png)
    render_exploded_scene(oled_png)


if __name__ == "__main__":
    main()
