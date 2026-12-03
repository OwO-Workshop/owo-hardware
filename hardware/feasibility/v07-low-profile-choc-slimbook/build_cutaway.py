"""
OwO Terminal + OwO Pad — 3D IC & Connector Feasibility Cutaway (GitHub #16):
Variant v07: "Low-Profile Choc SlimBook 3.0\" — 21.6 mm Closed"
(78.0 x 52.2 x 21.6 mm closed: 14.8 mm base deck + 6.0 mm razor-thin lid)

Blender 5.2.1 LTS Cycles (Apple Silicon METAL GPU), 56 samples + denoising,
AgX, 1280x720 PNG, strictly 1:1 millimeter datasheet geometry (1 mm = 0.001 m).

Outputs:
  1. docs/feasibility/v07-low-profile-choc-slimbook/01-xray-internals.png
     Side-by-side 3/4 Isometric X-Ray Translucent Cutaway:
       LEFT  = Unified Single-Motherboard v07 (110 deg open)
       RIGHT = Detachable OwO Pad Split v07 (26.0 + 26.2 mm, 110 deg open)
     Every real IC, USB-C, Choc V1 hot-swap switch, hinge, dynamic FPC loop,
     and micro-speaker at 1:1 datasheet dimensions with glowing RED highlights
     on every verified physical collision / pinch point.

  2. docs/feasibility/v07-low-profile-choc-slimbook/02-exploded-stackup.png
     Crisp Vertical Exploded Assembly Stackup of v07 (closed 21.6 mm stack)
     plus 1:1 Scale Impossibility Proofs on the right:
       - Standard 5-Pin MX + XDA keycap (21.45 mm) smashing through 14.8/21.6 mm envelope
       - Baseline Dayton DMA45-4 (46x46x26.1 mm) & PUI AS03604MR (Ø36x18 mm)
         vs. v07's 10.6 mm internal cavity & tiny 28x14x4.5 mm laptop micro-speaker.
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
OUT_DIR = os.path.join(
    REPO_ROOT, "docs/feasibility/v07-low-profile-choc-slimbook"
)
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "feasibility-v07")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Exact Millimeter Datums — v07 Low-Profile Choc SlimBook
# ---------------------------------------------------------------------------
W_SHARED = 78.0       # X in [-39.0, +39.0]
PAD_D = 26.0          # Y in [-26.0, 0.0]
TERM_D = 26.2         # Y in [0.0, +26.2]
TOTAL_D = 52.2        # Y in [-26.0, +26.2]

Z_FEET_TOP = 0.80     # 0.80 mm silicone feet
Z_BRASS_TOP = 3.00    # 2.20 mm C360 satin brass weighted base
Z_DIFF_TOP = 4.60     # 1.60 mm smoky polycarbonate diffuser rim
DECK_H = 14.80        # 14.80 mm deck top (10.20 mm CNC alu above diffuser)
WALL_T = 2.00         # 2.00 mm CNC perimeter wall
CEIL_T = 1.20         # 1.20 mm CNC top deck thickness -> Z_ceil = 13.60 mm

# Choc V1 Z-Stack (derived downward from v07 keycap rim Z = 14.95 mm)
# MBK cap + PG1350 Choc V1 = 9.00 mm above PCB top -> PCB top = 5.95 mm
PCB_T = 1.60
PCB_Z_TOP = 5.95
PCB_Z_BOT = PCB_Z_TOP - PCB_T          # 4.35 mm
CHOC_SOCK_H = 1.85                     # CPG135001S30 below PCB -> Z = 2.50 mm (-0.50 mm into 3.0 mm brass!)
WELL_Y_CENTER = -12.60
KEY_PITCH = 19.05
KEY_XS = (-KEY_PITCH, 0.0, KEY_PITCH)

# Rear I/O & Hinge Datums
USBC_XS = (-21.5, 21.5)
USBC_W, USBC_D, USBC_H = 8.94, 7.30, 3.26
HINGE_Y = 23.00
HINGE_Z = 15.60
HINGE_DIA = 6.00
HINGE_W = 54.00

LID_W = 78.00
LID_H = 49.00
LID_THICK = 6.00
LID_OPEN_DEG = 110.0  # 20 deg back from vertical -> alpha = 70 deg above +Y

# Real Verified 2.41" RM690B0 AMOLED vs Fantasy 3.0" 16:10
OLED241_GLASS_W, OLED241_GLASS_H, OLED241_T = 51.56, 38.72, 0.90
OLED241_ACT_W, OLED241_ACT_H = 48.96, 36.72
OLED300_ACT_W, OLED300_ACT_H = 64.60, 40.40


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Texture Writer + Crisp Bitmap Typography for CAD Plaques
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
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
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
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    '"': ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "x": ["00000", "00000", "10001", "01010", "00100", "01010", "10001"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def make_label_texture(path: str, lines: list, bg=(0.04, 0.05, 0.07), border=(0.25, 0.30, 0.38), W=1024, H=256) -> str:
    """Create a crisp high-contrast engineering plaque PNG texture."""
    img = np.zeros((H, W, 3), dtype=np.float32)
    img[:, :, 0] = bg[0]
    img[:, :, 1] = bg[1]
    img[:, :, 2] = bg[2]
    # Crisp 6 px border
    bw = 6
    img[:bw, :] = border
    img[-bw:, :] = border
    img[:, :bw] = border
    img[:, -bw:] = border

    def draw_text(text, x0, y0, scale, color, spacing=1.35):
        cx = x0
        for ch in text:
            key = ch if ch in FONT_5X7 else ch.upper()
            glyph = FONT_5X7.get(key, FONT_5X7[" "])
            for r_i, row in enumerate(glyph):
                for c_i, bit in enumerate(row):
                    if bit == "1":
                        px0 = int(round(cx + c_i * scale))
                        py0 = int(round(y0 + r_i * scale))
                        px1 = int(round(px0 + scale))
                        py1 = int(round(py0 + scale))
                        img[max(0, py0):min(H, py1), max(0, px0):min(W, px1)] = color
            adv = 3.2 if key in (".", ":", '"', " ", "!", "|") else 5.0
            cx += (adv + spacing) * scale

    def text_w(text, scale, spacing=1.35):
        tot = 0.0
        for ch in text:
            key = ch if ch in FONT_5X7 else ch.upper()
            adv = 3.2 if key in (".", ":", '"', " ", "!", "|") else 5.0
            tot += (adv + spacing) * scale
        return tot - spacing * scale

    for (text, y_frac, scale, color, align) in lines:
        tw = text_w(text, scale)
        if align == "center":
            x0 = (W - tw) * 0.5
        elif align == "left":
            x0 = 32.0
        else:
            x0 = W - tw - 32.0
        y0 = y_frac * H
        draw_text(text, x0, y0, scale, color)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


def make_legend_texture(path: str) -> str:
    """Create a wide crisp color-coded legend strip for the X-ray cutaway floor."""
    W, H = 2048, 220
    img = np.zeros((H, W, 3), dtype=np.float32)
    img[:, :] = (0.035, 0.042, 0.055)
    img[:5, :] = (0.20, 0.26, 0.34)
    img[-5:, :] = (0.20, 0.26, 0.34)
    img[:, :5] = (0.20, 0.26, 0.34)
    img[:, -5:] = (0.20, 0.26, 0.34)

    items = [
        ((0.95, 0.04, 0.04), "RED = COLLISION / PINCH"),
        ((0.78, 0.82, 0.88), "SILVER = ESP32-S3 / USB-C"),
        ((0.12, 0.56, 0.28), "GREEN = 1.6MM PCB + ICS"),
        ((0.88, 0.42, 0.10), "ORANGE = CHOC V1 SWITCH"),
        ((0.92, 0.62, 0.08), "AMBER = 20-PIN DYNAMIC FPC"),
        ((0.15, 0.65, 0.90), "BLUE = MICRO-SPK (28X14)"),
    ]

    def draw_text(text, x0, y0, scale, color, spacing=1.30):
        cx = x0
        for ch in text:
            key = ch if ch in FONT_5X7 else ch.upper()
            glyph = FONT_5X7.get(key, FONT_5X7[" "])
            for r_i, row in enumerate(glyph):
                for c_i, bit in enumerate(row):
                    if bit == "1":
                        px0 = int(round(cx + c_i * scale))
                        py0 = int(round(y0 + r_i * scale))
                        px1 = int(round(px0 + scale))
                        py1 = int(round(py0 + scale))
                        img[max(0, py0):min(H, py1), max(0, px0):min(W, px1)] = color
            adv = 3.2 if key in (".", ":", '"', " ", "!", "(", ")") else 5.0
            cx += (adv + spacing) * scale

    for idx, (swatch, label) in enumerate(items):
        col = idx % 3
        row = idx // 3
        x0 = 36 + col * 676
        y0 = 40 + row * 94
        # Color swatch box
        img[y0:y0 + 38, x0:x0 + 38] = swatch
        img[y0:y0 + 3, x0:x0 + 38] = (0.95, 0.95, 0.95)
        img[y0 + 35:y0 + 38, x0:x0 + 38] = (0.95, 0.95, 0.95)
        draw_text(label, x0 + 54, y0 + 8, 3.1, (0.92, 0.95, 0.98))

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


# ---------------------------------------------------------------------------
# Scene Reset & Blender 5.2 Cycles METAL Configuration (56 spp + Denoising)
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
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 12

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

    # Clean technical studio dark-slate world
    world = bpy.data.worlds.new("FeasibilityWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.025, 0.032, 0.045, 1.0)
    bg.inputs["Strength"].default_value = 0.35
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Material Library (Color-Coded CAD + X-Ray Ghost Shells + Red Collisions)
# ---------------------------------------------------------------------------
def build_materials() -> dict:
    mats = {}

    def make_bsdf(name, color, metallic=0.0, roughness=0.35, alpha=1.0,
                  emission_color=None, emission_strength=0.0, coat=0.0):
        m = bpy.data.materials.new(name)
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Alpha"].default_value = alpha
        if coat > 0.0:
            bsdf.inputs["Coat Weight"].default_value = coat
        if emission_color is not None and emission_strength > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*emission_color, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m

    def make_xray_glass(name, tint, rim_tint, base_alpha=0.14, rim_alpha=0.58):
        """Fresnel-driven X-Ray architectural ghost material — crystal-clear interiors with crisp edges."""
        m = bpy.data.materials.new(name)
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        mix = nt.nodes.new("ShaderNodeMixShader")
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        transp.inputs["Color"].default_value = (0.94, 0.96, 0.99, 1.0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.25
        bsdf.inputs["Roughness"].default_value = 0.18
        bsdf.inputs["Emission Color"].default_value = (*rim_tint, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.28

        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.35
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 1.0
        mr.inputs["To Min"].default_value = base_alpha
        mr.inputs["To Max"].default_value = rim_alpha

        nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
        nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        return m

    # Ghost / X-Ray Shells (crisp architectural Fresnel — zero washout!)
    mats["xray_alu"] = make_xray_glass("XRay_Alu", (0.14, 0.20, 0.28), (0.28, 0.44, 0.68), 0.08, 0.44)
    mats["xray_brass"] = make_xray_glass("XRay_Brass", (0.72, 0.52, 0.18), (0.82, 0.60, 0.20), 0.14, 0.46)
    mats["xray_lid"] = make_xray_glass("XRay_Lid", (0.14, 0.20, 0.30), (0.30, 0.48, 0.72), 0.07, 0.40)
    mats["xray_cap"] = make_xray_glass("XRay_Keycap", (0.28, 0.34, 0.42), (0.45, 0.56, 0.70), 0.10, 0.36)

    # Solid Mechanicals (Exploded View)
    mats["solid_alu"] = make_bsdf("Solid_Alu", (0.045, 0.052, 0.066), metallic=0.88, roughness=0.30)
    mats["solid_brass"] = make_bsdf("Solid_Brass", (0.78, 0.60, 0.26), metallic=0.92, roughness=0.26)
    mats["diffuser"] = make_bsdf("Diffuser_PC", (0.16, 0.78, 0.92), metallic=0.0, roughness=0.25,
                                 alpha=0.72, emission_color=(0.12, 0.78, 0.95), emission_strength=0.65)
    mats["silicone"] = make_bsdf("Silicone_Foot", (0.05, 0.05, 0.06), metallic=0.0, roughness=0.82)
    mats["keycap_solid"] = make_bsdf("Keycap_PBT", (0.08, 0.09, 0.11), metallic=0.0, roughness=0.42)
    mats["plate_fr4"] = make_bsdf("Plate_FR4", (0.10, 0.12, 0.15), metallic=0.1, roughness=0.45)

    # Electronics Color Coding
    mats["pcb"] = make_bsdf("PCB_Green", (0.035, 0.24, 0.11), metallic=0.05, roughness=0.38, coat=0.25)
    mats["pcb_pad"] = make_bsdf("PCB_Teal", (0.03, 0.22, 0.24), metallic=0.05, roughness=0.38, coat=0.25)
    mats["pcb_interposer"] = make_bsdf("PCB_Interposer", (0.06, 0.30, 0.16), metallic=0.05, roughness=0.36)
    mats["rf_can"] = make_bsdf("ESP32_RFCan", (0.76, 0.79, 0.83), metallic=0.95, roughness=0.22)
    mats["rf_pcb"] = make_bsdf("ESP32_AntPCB", (0.05, 0.06, 0.08), metallic=0.0, roughness=0.45)
    mats["ic_qfn"] = make_bsdf("IC_QFN", (0.06, 0.065, 0.075), metallic=0.08, roughness=0.35)
    mats["ic_accent"] = make_bsdf("IC_RP2040", (0.28, 0.14, 0.44), metallic=0.12, roughness=0.35,
                                  emission_color=(0.35, 0.15, 0.55), emission_strength=0.35)
    mats["usbc_steel"] = make_bsdf("USBC_Steel", (0.72, 0.75, 0.80), metallic=0.96, roughness=0.18)
    mats["usbc_tongue"] = make_bsdf("USBC_Tongue", (0.05, 0.05, 0.06), metallic=0.0, roughness=0.45)
    mats["gold"] = make_bsdf("Gold_ENIG", (0.95, 0.74, 0.20), metallic=0.98, roughness=0.18)
    mats["magnet"] = make_bsdf("Magnet_N52", (0.82, 0.85, 0.90), metallic=0.98, roughness=0.12)
    mats["choc_switch"] = make_bsdf("Choc_Orange", (0.88, 0.34, 0.06), metallic=0.0, roughness=0.36)
    mats["choc_socket"] = make_bsdf("Choc_Socket", (0.20, 0.21, 0.24), metallic=0.10, roughness=0.42)
    mats["mx_switch"] = make_bsdf("MX_Teal", (0.14, 0.58, 0.62), metallic=0.0, roughness=0.35)
    mats["fpc_amber"] = make_bsdf("FPC_Polyimide", (0.92, 0.52, 0.04), metallic=0.18, roughness=0.28,
                                  emission_color=(0.95, 0.48, 0.02), emission_strength=0.35)
    mats["zif_white"] = make_bsdf("ZIF_Connector", (0.86, 0.84, 0.78), metallic=0.0, roughness=0.42)
    mats["hinge_reell"] = make_bsdf("Hinge_Reell", (0.36, 0.40, 0.48), metallic=0.92, roughness=0.25)
    mats["speaker_micro"] = make_bsdf("MicroSpeaker_Blue", (0.10, 0.52, 0.86), metallic=0.20, roughness=0.32,
                                      emission_color=(0.08, 0.45, 0.82), emission_strength=0.25)
    mats["speaker_cone"] = make_bsdf("Speaker_Cone", (0.12, 0.13, 0.15), metallic=0.35, roughness=0.38)
    mats["oled_241"] = make_bsdf("OLED_241", (0.04, 0.18, 0.24), metallic=0.15, roughness=0.10,
                                 emission_color=(0.12, 0.75, 0.95), emission_strength=0.65)
    mats["cover_glass"] = make_xray_glass("Cover_Glass", (0.18, 0.22, 0.28), (0.45, 0.60, 0.78), 0.16, 0.42)
    mats["led_rgb"] = make_bsdf("RGB_LED", (0.18, 0.92, 1.0), metallic=0.0, roughness=0.20,
                                emission_color=(0.18, 0.92, 1.0), emission_strength=2.8)
    mats["guide_rod"] = make_bsdf("Guide_Rod", (0.32, 0.42, 0.56), metallic=0.2, roughness=0.4,
                                  alpha=0.45, emission_color=(0.30, 0.55, 0.85), emission_strength=0.35)

    # BRIGHT GLOWING CRIMSON RED COLLISION MATERIALS (deep crimson under AgX, zero salmon desat!)
    mats["collision_red"] = make_bsdf(
        "Collision_Red_Glow", (0.95, 0.01, 0.01), metallic=0.0, roughness=0.22,
        alpha=0.76, emission_color=(0.98, 0.015, 0.01), emission_strength=1.25
    )
    mats["collision_wire"] = make_bsdf(
        "Collision_Red_Solid", (1.0, 0.015, 0.01), metallic=0.0, roughness=0.20,
        alpha=1.0, emission_color=(1.0, 0.02, 0.01), emission_strength=1.85
    )

    # Studio Floor (rich dark matte engineering bench)
    m_floor = make_bsdf("Studio_Floor", (0.022, 0.026, 0.035), metallic=0.04, roughness=0.72)
    mats["floor"] = m_floor

    return mats


def make_image_mat(name: str, png_path: str, emit_strength: float = 0.85) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.45
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(png_path)
    tex.image = img
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------------------
# Clean CAD Primitive Helpers (mm coordinates, zero deprecated Blender 5.2 APIs)
# ---------------------------------------------------------------------------
def ensure_collection(name: str):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def set_flat(mesh):
    n = len(mesh.polygons)
    if n:
        mesh.polygons.foreach_set("use_smooth", [False] * n)


def set_smooth(mesh):
    n = len(mesh.polygons)
    if n:
        mesh.polygons.foreach_set("use_smooth", [True] * n)


def add_box(name, cx, cy, cz, sx, sy, sz, mat, col, bevel=0.0, parent=None):
    """Create box centered at (cx, cy, cz) with size (sx, sy, sz) in mm."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(mm(sx), mm(sy), mm(sz)), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=mm(bevel),
            segments=2, affect="EDGES", clamp_overlap=True
        )
    bm.to_mesh(mesh)
    bm.free()
    set_flat(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (mm(cx), mm(cy), mm(cz))
    obj.data.materials.append(mat)
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def add_wireframe_box(name, cx, cy, cz, sx, sy, sz, wire_t, mat, col, parent=None):
    """Create crisp 12-edge wireframe cage in mm (ideal for red collision envelopes!)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    # 4 X bars, 4 Y bars, 4 Z bars
    for sy_s in (-1, 1):
        for sz_s in (-1, 1):
            m = Matrix.Translation((0, mm(sy_s * hy), mm(sz_s * hz))) @ Matrix.Diagonal((mm(sx + wire_t), mm(wire_t), mm(wire_t), 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for sx_s in (-1, 1):
        for sz_s in (-1, 1):
            m = Matrix.Translation((mm(sx_s * hx), 0, mm(sz_s * hz))) @ Matrix.Diagonal((mm(wire_t), mm(sy + wire_t), mm(wire_t), 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for sx_s in (-1, 1):
        for sy_s in (-1, 1):
            m = Matrix.Translation((mm(sx_s * hx), mm(sy_s * hy), 0)) @ Matrix.Diagonal((mm(wire_t), mm(wire_t), mm(sz + wire_t), 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    bm.to_mesh(mesh)
    bm.free()
    set_flat(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (mm(cx), mm(cy), mm(cz))
    obj.data.materials.append(mat)
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def add_cylinder(name, cx, cy, cz, dia, length, axis, mat, col, segs=32, parent=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=mm(dia * 0.5), radius2=mm(dia * 0.5), depth=mm(length)
    )
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, "X"), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (mm(cx), mm(cy), mm(cz))
    obj.data.materials.append(mat)
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def add_rounded_slab(name, x0, x1, y0, y1, z0, z1, r_front, r_rear, mat, col, parent=None, segs=10):
    """Extrude a rounded-corner slab in XY from z0 to z1 (all mm)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    pts = []
    # 4 corners: FL (x0, y0, r_front), FR (x1, y0, r_front), RR (x1, y1, r_rear), RL (x0, y1, r_rear)
    corners = [
        (x0 + r_front, y0 + r_front, r_front, 180.0, 270.0),
        (x1 - r_front, y0 + r_front, r_front, 270.0, 360.0),
        (x1 - r_rear,  y1 - r_rear,  r_rear,  0.0,   90.0),
        (x0 + r_rear,  y1 - r_rear,  r_rear,  90.0,  180.0),
    ]
    for ccx, ccy, r, a0, a1 in corners:
        for i in range(segs + 1):
            ang = math.radians(a0 + (a1 - a0) * (i / segs))
            pts.append((mm(ccx + r * math.cos(ang)), mm(ccy + r * math.sin(ang))))

    bot_v = [bm.verts.new((px, py, mm(z0))) for (px, py) in pts]
    top_v = [bm.verts.new((px, py, mm(z1))) for (px, py) in pts]
    bm.faces.new(list(reversed(bot_v)))
    bm.faces.new(top_v)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot_v[i], bot_v[j], top_v[j], top_v[i]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    set_flat(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def add_plaque(name, cx, cy, cz, w, h, rot_xyz_deg, png_path, col, emit=0.85):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    hw, hh = mm(w * 0.5), mm(h * 0.5)
    v0 = bm.verts.new((-hw, -hh, 0.0))
    v1 = bm.verts.new((hw, -hh, 0.0))
    v2 = bm.verts.new((hw, hh, 0.0))
    v3 = bm.verts.new((-hw, hh, 0.0))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (mm(cx), mm(cy), mm(cz))
    obj.rotation_euler = tuple(math.radians(a) for a in rot_xyz_deg)
    obj.data.materials.append(make_image_mat(f"Mat_{name}", png_path, emit_strength=emit))
    link_obj(obj, col)
    return obj


# ---------------------------------------------------------------------------
# Datasheet-Exact Electronic & Mechanical Sub-Builders
# ---------------------------------------------------------------------------
def build_esp32_wroom(prefix, cx, cy, z_pcb_top, horizontal, mat_can, mat_pcb, col, parent=None, red_collision=False, mats=None):
    """ESP32-S3-WROOM-1-N16R8: 18.0 x 25.5 x 3.10 mm (RF shield 18 x 19.5 + 6.0 mm PCB antenna)."""
    w, d = (25.5, 18.0) if horizontal else (18.0, 25.5)
    if red_collision and mats is not None:
        add_box(f"{prefix}_WROOM_Body", cx, cy, z_pcb_top + 1.55, w, d, 3.10, mats["collision_red"], col, bevel=0.15, parent=parent)
        add_wireframe_box(f"{prefix}_WROOM_Cage", cx, cy, z_pcb_top + 1.55, w + 0.3, d + 0.3, 3.40, 0.35, mats["collision_wire"], col, parent=parent)
        return
    # Base PCB carrier (0.8 mm)
    add_box(f"{prefix}_WROOM_Base", cx, cy, z_pcb_top + 0.40, w, d, 0.80, mat_pcb, col, parent=parent)
    if horizontal:
        # Antenna on -X end (6.0 mm), metallic RF shield on +X side (19.5 mm)
        add_box(f"{prefix}_WROOM_Can", cx + 3.0, cy, z_pcb_top + 1.95, 19.2, 17.4, 2.30, mat_can, col, bevel=0.18, parent=parent)
        if mats:
            add_box(f"{prefix}_WROOM_Ant", cx - 9.8, cy, z_pcb_top + 0.86, 4.8, 12.0, 0.10, mats["gold"], col, parent=parent)
    else:
        add_box(f"{prefix}_WROOM_Can", cx, cy - 3.0, z_pcb_top + 1.95, 17.4, 19.2, 2.30, mat_can, col, bevel=0.18, parent=parent)
        if mats:
            add_box(f"{prefix}_WROOM_Ant", cx, cy + 9.8, z_pcb_top + 0.86, 12.0, 4.8, 0.10, mats["gold"], col, parent=parent)


def build_usbc(prefix, cx, y_port_edge, z_pcb_top, facing_plus_y, mats, col, parent=None, red_collision=False):
    """GCT USB4105-GF-A: 8.94 W x 7.30 D x 3.26 H mm."""
    cy = (y_port_edge - USBC_D * 0.5) if facing_plus_y else (y_port_edge + USBC_D * 0.5)
    cz = z_pcb_top + USBC_H * 0.5
    mat_body = mats["collision_red"] if red_collision else mats["usbc_steel"]
    add_box(f"{prefix}_USBC", cx, cy, cz, USBC_W, USBC_D, USBC_H, mat_body, col, bevel=0.45, parent=parent)
    if red_collision:
        add_wireframe_box(f"{prefix}_USBC_Cage", cx, cy, cz, USBC_W + 0.3, USBC_D + 0.3, USBC_H + 0.3, 0.35, mats["collision_wire"], col, parent=parent)
    else:
        ty = y_port_edge - 0.6 if facing_plus_y else y_port_edge + 0.6
        add_box(f"{prefix}_USBC_Tongue", cx, ty, cz, 6.6, 1.2, 0.8, mats["usbc_tongue"], col, parent=parent)


def build_choc_switch_unit(prefix, cx, cy, z_pcb_top, z_pcb_bot, mats, col, parent=None,
                           ghost_cap=True, socket_red=True, explode_plate_dz=0.0, explode_cap_dz=0.0):
    """Kailh Choc V1 (PG1350) + CPG135001S30 bottom hot-swap socket + MBK 3.0 mm keycap."""
    # Bottom hot-swap socket CPG135001S30 (14.0 x 6.5 x 1.85 mm below PCB bottom)
    sock_z = z_pcb_bot - CHOC_SOCK_H * 0.5
    if socket_red:
        add_box(f"{prefix}_ChocSock", cx, cy, sock_z, 13.8, 6.2, CHOC_SOCK_H, mats["collision_red"], col, parent=parent)
        add_wireframe_box(f"{prefix}_ChocSock_Cage", cx, cy, sock_z, 14.2, 6.6, CHOC_SOCK_H + 0.2, 0.25, mats["collision_wire"], col, parent=parent)
    else:
        add_box(f"{prefix}_ChocSock", cx, cy, sock_z, 13.8, 6.2, CHOC_SOCK_H, mats["choc_socket"], col, parent=parent)
        add_box(f"{prefix}_ChocPadL", cx - 6.8, cy, sock_z, 1.6, 3.0, 1.4, mats["gold"], col, parent=parent)
        add_box(f"{prefix}_ChocPadR", cx + 6.8, cy, sock_z, 1.6, 3.0, 1.4, mats["gold"], col, parent=parent)

    # Choc V1 switch housing (15.0 x 15.0 x 5.0 mm above PCB top) + stem (3.0 mm)
    sw_z0 = z_pcb_top + explode_plate_dz
    add_box(f"{prefix}_ChocBody", cx, cy, sw_z0 + 2.50, 15.0, 15.0, 5.00, mats["choc_switch"], col, bevel=0.35, parent=parent)
    add_box(f"{prefix}_ChocStem", cx, cy, sw_z0 + 6.50, 7.2, 4.2, 3.00, mats["zif_white"], col, bevel=0.15, parent=parent)

    # Ultra-slim MBK PBT Keycap (17.6 x 17.6 x 3.0 mm -> top at z_pcb_top + 9.00 = 14.95 mm!)
    cap_mat = mats["xray_cap"] if ghost_cap else mats["keycap_solid"]
    add_box(f"{prefix}_ChocCap", cx, cy, z_pcb_top + 7.50 + explode_cap_dz, 17.6, 17.6, 3.00, cap_mat, col, bevel=0.65, parent=parent)


def build_dynamic_fpc_loop(prefix, y_zif, z_pcb_top, hinge_y, hinge_z, lid_open_deg, mats, col, parent=None, pinch_red=True):
    """20-pin 0.5 mm pitch (10.5 mm wide) dynamic RA copper FPC looping through Ø6.0 mm clutch."""
    # Straight exit from rear ZIF toward hinge barrel
    add_box(f"{prefix}_FPC_BaseRun", 0.0, (y_zif + hinge_y) * 0.5, z_pcb_top + 0.8, 10.5, abs(hinge_y - y_zif), 0.18, mats["fpc_amber"], col, parent=parent)

    # Curved 180-deg tight loop inside the Ø6.0 mm (Ø4.4 mm ID) clutch barrel -> R = 2.15 mm (< 2.5 mm floor!)
    mesh = bpy.data.meshes.new(f"{prefix}_FPC_Loop")
    bm = bmesh.new()
    segs = 28
    r_loop = 2.15  # forced below 2.5 mm minimum inside Ø4.4 mm bore!
    half_w = mm(5.25)
    t_fpc = mm(0.18)
    prev_ring = None
    for i in range(segs + 1):
        # Arc from -110 deg (entering from base) around to +110 deg (exiting up into open lid)
        ang = math.radians(-120.0 + 240.0 * (i / segs))
        py = mm(hinge_y + r_loop * math.cos(ang))
        pz = mm(hinge_z - 0.6 + r_loop * math.sin(ang))
        ny = math.cos(ang) * t_fpc
        nz = math.sin(ang) * t_fpc
        ring = [
            bm.verts.new((-half_w, py, pz)),
            bm.verts.new((half_w, py, pz)),
            bm.verts.new((half_w, py + ny, pz + nz)),
            bm.verts.new((-half_w, py + ny, pz + nz)),
        ]
        if prev_ring is not None:
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([prev_ring[k], prev_ring[kn], ring[kn], ring[k]])
        prev_ring = ring
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh)
    obj = bpy.data.objects.new(f"{prefix}_FPC_Loop", mesh)
    obj.data.materials.append(mats["fpc_amber"])
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent

    # RED PINCH ZONE highlighting Ø4.4 mm inner bore violating R >= 2.5 mm (Ø5.0 mm min) / R=4.0 (Ø8.0 mm target)
    if pinch_red:
        add_cylinder(f"{prefix}_FPC_PinchRing", 0.0, hinge_y, hinge_z, 5.4, 12.2, "X", mats["collision_red"], col, segs=32, parent=parent)
        add_wireframe_box(f"{prefix}_FPC_Target8mm", 0.0, hinge_y, hinge_z, 13.0, 8.0, 8.0, 0.26, mats["collision_wire"], col, parent=parent)


def build_lid_assembly(prefix, lid_open_deg, mats, col, parent_base, xray=True, lid_dz_explode=0.0):
    """Build v07's 78 x 49 x 6.0 mm CNC lid rotated around (0, HINGE_Y, HINGE_Z) + internal AMOLED & Interposer."""
    piv = bpy.data.objects.new(f"{prefix}_LidPivot", None)
    piv.location = (0.0, mm(HINGE_Y), mm(HINGE_Z + lid_dz_explode))
    # Lid local frame:
    #   X = width [-39, +39]
    #   Y = along lid length [0, -49] when closed (rot_x = 0) -> front edge at 23 - 49 = -26 mm!
    #   Z = lid thickness [0, +6.0] when closed -> closed top at 15.6 + 6.0 = 21.6 mm!
    # Right-hand rule: rotating -110 deg around +X lifts -Y lid UP to +Z (61.6 mm) & 20 deg reclined!
    piv.rotation_euler = (math.radians(-lid_open_deg), 0.0, 0.0)
    link_obj(piv, col)
    if parent_base is not None:
        piv.parent = parent_base

    shell_mat = mats["xray_lid"] if xray else mats["solid_alu"]
    # Outer 6.0 mm lid shell (Y in [-49.0, 0.0], Z in [0.0, 6.0])
    add_rounded_slab(f"{prefix}_LidShell", -39.0, 39.0, -49.0, 0.0, 0.0, LID_THICK, 5.0, 2.0, shell_mat, col, parent=piv)

    # Verified 2.41" BOE RM690B0 AMOLED glass (51.56 x 38.72 x 0.90 mm) — the ONLY real QSPI AMOLED!
    # Centered at Y = -26.5 mm (leaving 7.1 mm chin for interposer, 3.1 mm top)
    add_box(f"{prefix}_OLED241", 0.0, -26.5, 1.35, OLED241_GLASS_W, OLED241_GLASS_H, OLED241_T, mats["oled_241"], col, parent=piv)

    # RED wireframe showing fantasy 3.0" 16:10 panel (64.6 x 40.4 mm) — DOES NOT EXIST as Tier-1 AMOLED!
    add_wireframe_box(f"{prefix}_No3InchAMOLED", 0.0, -25.0, 1.40, OLED300_ACT_W, OLED300_ACT_H, 1.10, 0.30, mats["collision_wire"], col, parent=piv)

    # Lid Interposer PCB (44 x 10 x 0.8 mm) + Hirose FH35C-45S (0.9 mm) + FH12-20S ZIF (2.0 mm)
    # Placed in lower chin (Y = -7.5 mm) -> stacks Z = 1.2 + 0.8 + 2.0 + 0.9 + 0.8 = 5.7..6.0 mm (COLLIDES w/ 0.76 mm gasket!)
    add_box(f"{prefix}_LidInterposer", 0.0, -6.8, 3.60, 44.0, 9.5, 0.80, mats["pcb_interposer"], col, parent=piv)
    add_box(f"{prefix}_FH35C_45pin", 0.0, -9.2, 2.75, 16.5, 3.8, 0.90, mats["zif_white"], col, parent=piv)
    add_box(f"{prefix}_FH12_20pin", 0.0, -4.2, 2.20, 14.5, 5.6, 2.00, mats["collision_red"], col, parent=piv)
    add_wireframe_box(f"{prefix}_LidZIF_Collision", 0.0, -4.2, 2.20, 14.9, 6.0, 2.40, 0.25, mats["collision_wire"], col, parent=piv)

    # Cover glass (75 x 46 x 0.7 mm)
    add_rounded_slab(f"{prefix}_CoverGlass", -37.5, 37.5, -47.5, -1.5, -0.25, 0.45, 3.8, 1.6, mats["cover_glass"], col, parent=piv)

    # Hinge clutch barrel Ø6.0 mm (center X=0, Y=0, Z=0 in pivot frame)
    add_cylinder(f"{prefix}_ClutchBarrel", 0.0, 0.0, 0.0, HINGE_DIA, HINGE_W, "X", shell_mat, col, segs=32, parent=piv)

    return piv


def build_hinges(prefix, mats, col, parent_base):
    """
    Left side (X = -30.5 mm): Southco ST-4A-8S-33 (9.5 x 9.5 x 6.5 mm boss) -> RED COLLISION!
      Bursts -3.5 mm out of 6.0 mm lid/Ø6.0 barrel AND -1.55 mm out the Y=+26.2 rear wall!
    Right side (X = +31.0 mm): Reell TI-C5M-0.15-02 (5.0 x 11.0 x 5.0 mm slim insert) -> tight/rear wall clip!
    """
    # LEFT: Southco ST-4A-8S-33 (9.5 x 9.5 mm envelope centered on hinge pivot!)
    add_box(f"{prefix}_Southco_ST4A_Boss", -30.5, HINGE_Y, HINGE_Z, 6.8, 9.5, 9.5, mats["collision_red"], col, bevel=0.3, parent=parent_base)
    add_wireframe_box(f"{prefix}_Southco_ST4A_Cage", -30.5, HINGE_Y, HINGE_Z, 7.2, 9.8, 9.8, 0.30, mats["collision_wire"], col, parent=parent_base)
    add_cylinder(f"{prefix}_Southco_Shaft", -24.5, HINGE_Y, HINGE_Z, 4.0, 7.0, "X", mats["usbc_steel"], col, segs=24, parent=parent_base)

    # RIGHT: Reell TI-C5M-0.15-02 (5.0 mm profile, 11.0 mm body depth along Y -> clips rear 2.0 mm wall!)
    add_box(f"{prefix}_Reell_TIC5M", 31.0, HINGE_Y - 2.0, HINGE_Z - 3.2, 5.5, 11.0, 5.0, mats["hinge_reell"], col, bevel=0.2, parent=parent_base)
    add_cylinder(f"{prefix}_Reell_Shaft", 25.0, HINGE_Y, HINGE_Z, 3.5, 7.0, "X", mats["usbc_steel"], col, segs=24, parent=parent_base)
    # Red highlight at rear wall intrusion (Y > 24.2 mm)
    add_box(f"{prefix}_Reell_WallClip", 31.0, 25.3, HINGE_Z - 3.2, 5.8, 2.2, 5.2, mats["collision_red"], col, parent=parent_base)


# ---------------------------------------------------------------------------
# UNIT 1: UNIFIED SINGLE-MOTHERBOARD v07 (Left side of 01-xray-internals.png)
# ---------------------------------------------------------------------------
def build_v07_unified_xray(x_offset: float, mats: dict, col):
    root = bpy.data.objects.new("V07_Unified_Root", None)
    root.location = (mm(x_offset), 0.0, 0.0)
    link_obj(root, col)

    # Translucent outer shell stack (14.8 mm deck)
    for fx, fy in ((-30, -19), (30, -19), (-30, 19), (30, 19)):
        add_cylinder(f"U_Foot_{fx}_{fy}", fx, fy, 0.40, 7.0, 0.80, "Z", mats["silicone"], col, parent=root)
    add_rounded_slab("U_BrassBase", -39.0, 39.0, -26.0, 26.2, Z_FEET_TOP, Z_BRASS_TOP, 5.0, 5.0, mats["xray_brass"], col, parent=root)
    add_rounded_slab("U_Diffuser", -38.6, 38.6, -25.6, 25.8, Z_BRASS_TOP, Z_DIFF_TOP, 4.8, 4.8, mats["diffuser"], col, parent=root)
    add_rounded_slab("U_AluShell", -39.0, 39.0, -26.0, 26.2, Z_DIFF_TOP, DECK_H, 5.0, 5.0, mats["xray_alu"], col, parent=root)

    # Single Unified Motherboard (73.0 x 47.0 x 1.60 mm, Z = 4.35..5.95 mm)
    add_rounded_slab("U_SinglePCB", -36.5, 36.5, -23.5, 23.5, PCB_Z_BOT, PCB_Z_TOP, 3.0, 3.0, mats["pcb"], col, parent=root)

    # 3x Kailh Choc V1 + CPG135001S30 bottom sockets (RED bottom clip -0.50 mm into 3.0 mm brass!)
    for idx, kx in enumerate(KEY_XS):
        build_choc_switch_unit(f"U_Key{idx+1}", kx, WELL_Y_CENTER, PCB_Z_TOP, PCB_Z_BOT, mats, col, parent=root, ghost_cap=True, socket_red=True)

    # 6x SK6812MINI-E Perimeter RGB LEDs (3.2 x 2.8 x 1.6 mm)
    for idx, (lx, ly) in enumerate(((-33.5, -18), (0, -22.2), (33.5, -18), (-33.5, 10), (33.5, 10), (0, 21.8))):
        add_box(f"U_LED{idx}", lx, ly, PCB_Z_BOT - 0.5, 3.2, 2.8, 1.4, mats["led_rgb"], col, parent=root)

    # Rear Half Electronics (28.0 mm unbroken Y depth -> FITS TIGHT in Unified!)
    # ESP32-S3-WROOM-1-N16R8 rotated horizontally (25.5 x 18.0 x 3.1 mm) at X = -14.5, Y = +5.2
    build_esp32_wroom("U", -14.5, 5.2, PCB_Z_TOP, True, mats["rf_can"], mats["rf_pcb"], col, parent=root, red_collision=False, mats=mats)

    # USB2514B (6x6), CP2102N (4x4), TPS562201 + 4x4 inductor, MAX98357A (3x3), LM27762 (3x2), TPS2553, USBLC6
    add_box("U_USB2514B", 3.5, 10.5, PCB_Z_TOP + 0.45, 6.0, 6.0, 0.90, mats["ic_qfn"], col, parent=root)
    add_box("U_Xtal24M", 3.5, 5.2, PCB_Z_TOP + 0.40, 3.2, 2.5, 0.80, mats["gold"], col, parent=root)
    add_box("U_CP2102N", 10.5, 11.2, PCB_Z_TOP + 0.40, 4.0, 4.0, 0.80, mats["ic_qfn"], col, parent=root)
    add_box("U_MAX98357A", 10.5, 5.2, PCB_Z_TOP + 0.40, 3.0, 3.0, 0.80, mats["ic_qfn"], col, parent=root)
    add_box("U_TPS562201", 3.5, 0.5, PCB_Z_TOP + 0.50, 3.0, 3.0, 1.00, mats["ic_qfn"], col, parent=root)
    add_box("U_Inductor", 9.0, 0.0, PCB_Z_TOP + 1.00, 4.0, 4.0, 2.00, mats["choc_socket"], col, parent=root)
    add_box("U_LM27762", -31.5, 2.0, PCB_Z_TOP + 0.40, 3.0, 2.0, 0.80, mats["ic_qfn"], col, parent=root)
    add_box("U_TPS2553_1", -21.5, 14.5, PCB_Z_TOP + 0.55, 2.9, 2.8, 1.10, mats["ic_qfn"], col, parent=root)
    add_box("U_TPS2553_2", 21.5, 14.5, PCB_Z_TOP + 0.55, 2.9, 2.8, 1.10, mats["ic_qfn"], col, parent=root)

    # 2x Rear GCT USB4105 USB-C ports (8.94 x 7.30 x 3.26 mm)
    for idx, ux in enumerate(USBC_XS):
        build_usbc(f"U_Port{idx+1}", ux, 24.4, PCB_Z_TOP, True, mats, col, parent=root, red_collision=False)

    # Rear Center 20-pin 0.5 mm FPC ZIF (Hirose FH12-20S: 14.5 x 5.6 x 2.0 mm)
    add_box("U_BaseZIF20", 0.0, 19.2, PCB_Z_TOP + 1.00, 14.5, 5.6, 2.00, mats["zif_white"], col, parent=root)

    # Tiny Laptop Racetrack Micro-Speaker (28.0 x 14.0 x 4.5 mm) — ONLY speaker that fits 10.6 mm Z!
    add_box("U_MicroSpk", 21.5, 2.5, PCB_Z_TOP + 4.30, 28.0, 14.0, 4.50, mats["speaker_micro"], col, bevel=0.8, parent=root)
    add_box("U_MicroSpkCone", 21.5, 2.5, PCB_Z_TOP + 6.65, 22.0, 9.0, 0.40, mats["speaker_cone"], col, bevel=0.2, parent=root)

    # Hinges (Left Southco ST-4A RED BURST, Right Reell TI-C5M rear wall clip)
    build_hinges("U", mats, col, root)

    # Dynamic FPC Loop (RED pinch inside Ø6.0 mm clutch barrel!)
    build_dynamic_fpc_loop("U", 19.2, PCB_Z_TOP, HINGE_Y, HINGE_Z, LID_OPEN_DEG, mats, col, parent=root, pinch_red=True)

    # 6.0 mm Lid open at 110 deg
    build_lid_assembly("U", LID_OPEN_DEG, mats, col, root, xray=True)

    return root


# ---------------------------------------------------------------------------
# UNIT 2: DETACHABLE OwO PAD SPLIT v07 (Right side of 01-xray-internals.png)
# ---------------------------------------------------------------------------
def build_v07_detachable_xray(x_offset: float, mats: dict, col):
    root = bpy.data.objects.new("V07_Detachable_Root", None)
    root.location = (mm(x_offset), 0.0, 0.0)
    link_obj(root, col)

    # --- FRONT HALF: Detachable OwO Pad (Y in [-26.0, -0.3], 26.0 mm deep) ---
    add_rounded_slab("D_PadBrass", -39.0, 39.0, -26.0, -0.3, Z_FEET_TOP, Z_BRASS_TOP, 5.0, 0.8, mats["xray_brass"], col, parent=root)
    add_rounded_slab("D_PadDiff", -38.6, 38.6, -25.6, -0.5, Z_BRASS_TOP, Z_DIFF_TOP, 4.8, 0.6, mats["diffuser"], col, parent=root)
    add_rounded_slab("D_PadAlu", -39.0, 39.0, -26.0, -0.3, Z_DIFF_TOP, DECK_H, 5.0, 0.8, mats["xray_alu"], col, parent=root)

    # Pad PCB (73.0 x 21.0 x 1.60 mm, Y in [-23.5, -2.5])
    add_rounded_slab("D_PadPCB", -36.5, 36.5, -23.5, -2.5, PCB_Z_BOT, PCB_Z_TOP, 2.8, 0.6, mats["pcb_pad"], col, parent=root)

    # 3x Choc V1 switches + sockets (sockets clip brass floor!)
    for idx, kx in enumerate(KEY_XS):
        build_choc_switch_unit(f"D_Key{idx+1}", kx, WELL_Y_CENTER, PCB_Z_TOP, PCB_Z_BOT, mats, col, parent=root, ghost_cap=True, socket_red=True)

    # HARD COLLISION #1 ON PAD: Standalone Rear USB-C at X = -26.8 mm smashes -4.25 mm into Left Choc switch!
    build_usbc("D_PadUSBC", -26.8, -0.3, PCB_Z_TOP, True, mats, col, parent=root, red_collision=True)

    # HARD COLLISION #2 ON PAD: RP2040 (7.0 x 7.0 mm) + GD25Q16E (5 x 6 mm) cannot fit in 3.1 mm front/rear margin!
    add_box("D_RP2040_COLLIDE", 0.0, -21.8, PCB_Z_TOP + 0.55, 7.0, 7.0, 1.10, mats["collision_red"], col, parent=root)
    add_wireframe_box("D_RP2040_Cage", 0.0, -21.8, PCB_Z_TOP + 0.55, 7.4, 7.4, 1.40, 0.28, mats["collision_wire"], col, parent=root)
    add_box("D_Flash_COLLIDE", 9.5, -21.8, PCB_Z_TOP + 0.85, 5.0, 6.0, 1.70, mats["collision_red"], col, parent=root)
    add_box("D_TPS2116", -10.0, -3.6, PCB_Z_TOP + 0.45, 2.5, 2.0, 0.90, mats["ic_accent"], col, parent=root)

    # Pad-side 4-pin pogo targets + 2x Ø5x2 mm N52 magnets at X = ±15.5 (clip switch well rear wall!)
    for i in range(4):
        px = (-1.5 + i) * 2.54
        add_cylinder(f"D_PadTgt_{i}", px, -0.6, 9.7, 1.7, 1.2, "Y", mats["gold"], col, segs=16, parent=root)
    for mx in (-15.5, 15.5):
        add_cylinder(f"D_PadMag_{mx}", mx, -2.5, 9.7, 5.0, 3.0, "Y", mats["magnet"], col, segs=24, parent=root)
        # Red collision highlight where magnet boss clips rear edge of switch housing (Y = -5.1 mm)
        add_box(f"D_PadMagClip_{mx}", mx, -4.4, 9.2, 5.4, 2.2, 4.4, mats["collision_red"], col, parent=root)

    # --- REAR HALF: Detachable OwO Terminal (Y in [+0.3, +26.2], ONLY 26.2 mm deep!) ---
    add_rounded_slab("D_TermBrass", -39.0, 39.0, 0.3, 26.2, Z_FEET_TOP, Z_BRASS_TOP, 0.8, 5.0, mats["xray_brass"], col, parent=root)
    add_rounded_slab("D_TermDiff", -38.6, 38.6, 0.5, 25.8, Z_BRASS_TOP, Z_DIFF_TOP, 0.6, 4.8, mats["diffuser"], col, parent=root)
    add_rounded_slab("D_TermAlu", -39.0, 39.0, 0.3, 26.2, Z_DIFF_TOP, DECK_H, 0.8, 5.0, mats["xray_alu"], col, parent=root)

    # Rear Terminal PCB (73.0 x 21.5 x 1.60 mm, Y in [+2.3, +23.8])
    add_rounded_slab("D_TermPCB", -36.5, 36.5, 2.3, 23.8, PCB_Z_BOT, PCB_Z_TOP, 0.6, 3.0, mats["pcb"], col, parent=root)

    # Front Mill-Max 829-22-004-20-001101 4-pin R/A Pogo Header (10.16 x 7.0 x 4.0 mm) + 2x N52 magnets
    add_box("D_MillMaxBody", 0.0, 4.5, 8.6, 10.2, 6.8, 4.0, mats["choc_socket"], col, parent=root)
    for i in range(4):
        px = (-1.5 + i) * 2.54
        add_cylinder(f"D_PogoPin_{i}", px, 0.8, 9.7, 1.1, 2.6, "Y", mats["gold"], col, segs=14, parent=root)
    for mx in (-15.5, 15.5):
        add_cylinder(f"D_TermMag_{mx}", mx, 2.5, 9.7, 5.0, 3.0, "Y", mats["magnet"], col, segs=24, parent=root)

    # 2x Rear USB-C (Y = +17.1..24.4) & Center 20-pin ZIF (Y = +16.4..22.0)
    for idx, ux in enumerate(USBC_XS):
        build_usbc(f"D_Port{idx+1}", ux, 24.4, PCB_Z_TOP, True, mats, col, parent=root, red_collision=False)
    add_box("D_BaseZIF20", 0.0, 19.2, PCB_Z_TOP + 1.00, 14.5, 5.6, 2.00, mats["zif_white"], col, parent=root)

    # MASSIVE HARD COLLISION #3 ON TERMINAL:
    # ESP32-S3-WROOM-1-N16R8 (25.5 x 18.0 x 3.1 mm) centered at Y = +13.0 smashes -12.5 mm into
    # BOTH Front Mill-Max Pogo Header (Y=8.0) AND Rear 20-pin ZIF (Y=16.4) + USB-C!
    build_esp32_wroom("D", -4.0, 12.8, PCB_Z_TOP, True, mats["rf_can"], mats["rf_pcb"], col, parent=root, red_collision=True, mats=mats)

    # USB2514B + CP2102N + MAX98357A crammed into right pocket — colliding with Micro-Speaker & Right USB-C!
    add_box("D_USB2514B", 13.5, 11.5, PCB_Z_TOP + 0.45, 6.0, 6.0, 0.90, mats["ic_qfn"], col, parent=root)
    add_box("D_CP2102N", 13.5, 5.5, PCB_Z_TOP + 0.40, 4.0, 4.0, 0.80, mats["ic_qfn"], col, parent=root)
    add_box("D_MicroSpk_COLLIDE", 23.0, 11.0, PCB_Z_TOP + 3.20, 24.0, 14.0, 4.50, mats["collision_red"], col, bevel=0.5, parent=root)
    add_wireframe_box("D_MicroSpk_Cage", 23.0, 11.0, PCB_Z_TOP + 3.20, 24.4, 14.4, 4.80, 0.30, mats["collision_wire"], col, parent=root)

    # Hinges + Dynamic FPC Loop (same hard failures as Unified!)
    build_hinges("D", mats, col, root)
    build_dynamic_fpc_loop("D", 19.2, PCB_Z_TOP, HINGE_Y, HINGE_Z, LID_OPEN_DEG, mats, col, parent=root, pinch_red=True)

    # 6.0 mm Lid open at 110 deg
    build_lid_assembly("D", LID_OPEN_DEG, mats, col, root, xray=True)

    return root


# ---------------------------------------------------------------------------
# RENDER 1: 01-xray-internals.png
# ---------------------------------------------------------------------------
def render_xray_internals(mats: dict) -> str:
    reset_scene()
    mats = build_materials()
    col_scene = ensure_collection("Scene_XRay")

    # Studio floor
    add_box("Floor", 0.0, 10.0, -1.0, 520.0, 380.0, 2.0, mats["floor"], col_scene)

    # Left: Unified v07 (-50 mm) | Right: Detachable v07 (+50 mm)
    build_v07_unified_xray(-50.0, mats, col_scene)
    build_v07_detachable_xray(50.0, mats, col_scene)

    # Crisp Floor CAD Plaques directly in front of each unit
    p_left = make_label_texture(
        os.path.join(TMP_DIR, "plaque_unified.png"),
        [
            ("UNIFIED SINGLE-PCB (v07)", 0.14, 5.2, (0.95, 0.98, 1.00), "center"),
            ("PCB: TIGHT  |  HINGE/FPC/AUDIO/3\" OLED: FAIL", 0.56, 3.2, (1.00, 0.38, 0.32), "center"),
        ],
        border=(0.95, 0.55, 0.15),
    )
    p_right = make_label_texture(
        os.path.join(TMP_DIR, "plaque_detachable.png"),
        [
            ("DETACHABLE OWO PAD (26+26MM)", 0.14, 4.8, (0.95, 0.98, 1.00), "center"),
            ("HARD FAIL: WROOM/PAD USB-C/RP2040/SPK COLLIDE!", 0.56, 3.0, (1.00, 0.22, 0.22), "center"),
        ],
        border=(1.00, 0.18, 0.18),
    )
    p_legend = make_legend_texture(os.path.join(TMP_DIR, "plaque_legend.png"))

    add_plaque("Plaque_Unified", -50.0, -40.5, 0.2, 82.0, 17.5, (0, 0, 0), p_left, col_scene, emit=0.65)
    add_plaque("Plaque_Detach", 50.0, -40.5, 0.2, 82.0, 17.5, (0, 0, 0), p_right, col_scene, emit=0.65)
    add_plaque("Plaque_Legend", 0.0, -61.5, 0.2, 182.0, 19.5, (0, 0, 0), p_legend, col_scene, emit=0.65)

    # Clean Technical 3-Point Studio Lighting (macro mm scale -> 1-2 W!)
    def add_area_light(name, loc_mm, rot_deg, energy, sx_mm, sy_mm, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.shape = "RECTANGLE"
        ld.size = mm(sx_mm)
        ld.size_y = mm(sy_mm)
        lo = bpy.data.objects.new(name, ld)
        lo.location = tuple(mm(v) for v in loc_mm)
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        link_obj(lo, col_scene)

    add_area_light("KeyLight", (-110, -175, 225), (38, 0, -28), 2.1, 200, 130, (1.0, 0.99, 0.97))
    add_area_light("FillLight", (150, -135, 160), (48, 0, 42), 0.95, 190, 130, (0.86, 0.93, 1.0))
    add_area_light("RimLight", (0, 165, 150), (-52, 0, 0), 1.35, 260, 100, (0.88, 0.94, 1.0))

    # Elevated Isometric-like 3/4 Camera framing BOTH open units + plaques + full legend!
    cam_d = bpy.data.cameras.new("Cam_XRay")
    cam_d.lens = 50.0
    cam_d.sensor_width = 36.0
    cam_o = bpy.data.objects.new("Cam_XRay", cam_d)
    cam_o.location = (mm(0.0), mm(-330.0), mm(215.0))
    target = Vector((mm(0.0), mm(-8.0), mm(22.0)))
    direction = target - cam_o.location
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    link_obj(cam_o, col_scene)
    bpy.context.scene.camera = cam_o

    out_png = os.path.join(OUT_DIR, "01-xray-internals.png")
    bpy.context.scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    return out_png


# ---------------------------------------------------------------------------
# RENDER 2: 02-exploded-stackup.png (Exploded Z-Stack + Scale Impossibility Proofs)
# ---------------------------------------------------------------------------
def render_exploded_stackup() -> str:
    reset_scene()
    mats = build_materials()
    col_scene = ensure_collection("Scene_Exploded")

    add_box("Floor", 0.0, 0.0, -1.0, 560.0, 420.0, 2.0, mats["floor"], col_scene)

    # =========================================================================
    # LEFT HERO (X = -38 mm): Exploded Vertical Z-Stackup of v07 Unified (Folded Closed)
    # =========================================================================
    ex_root = bpy.data.objects.new("Exploded_Root", None)
    ex_root.location = (mm(-38.0), 0.0, 0.0)
    link_obj(ex_root, col_scene)

    # Vertical Z offsets (mm) for clean exploded separation
    dz_feet = 0.0
    dz_brass = 4.5
    dz_diff = 11.0
    dz_pcb = 19.0
    dz_sw = 37.5
    dz_alu = 51.0
    dz_hinge = 65.0
    dz_oled = 77.0
    dz_lid = 88.5

    # 4 corner alignment guide rods (subtle blue translucent rods linking the exploded stack)
    for gx, gy in ((-34.0, -21.0), (34.0, -21.0), (-34.0, 21.0), (34.0, 21.0)):
        add_cylinder(f"Guide_{gx}_{gy}", gx, gy, 47.0, 0.45, 94.0, "Z", mats["guide_rod"], col_scene, segs=12, parent=ex_root)

    # Layer 1: 0.8 mm Silicone Feet
    for fx, fy in ((-30, -19), (30, -19), (-30, 19), (30, 19)):
        add_cylinder(f"E_Foot_{fx}_{fy}", fx, fy, dz_feet + 0.40, 7.0, 0.80, "Z", mats["silicone"], col_scene, parent=ex_root)

    # Layer 2: 2.2 mm Satin Brass Base (with forced 1.0 mm RED pocket zone to clear Choc sockets!)
    add_rounded_slab("E_Brass", -39.0, 39.0, -26.0, 26.2, dz_brass, dz_brass + 2.2, 5.0, 5.0, mats["solid_brass"], col_scene, parent=ex_root)
    add_box("E_BrassPocket_Red", 0.0, WELL_Y_CENTER, dz_brass + 2.25, 58.0, 14.0, 0.40, mats["collision_red"], col_scene, parent=ex_root)

    # Layer 3: 1.6 mm Smoky PC Diffuser Rim + 6x SK6812MINI-E LEDs
    add_rounded_slab("E_Diffuser", -38.6, 38.6, -25.6, 25.8, dz_diff, dz_diff + 1.6, 4.8, 4.8, mats["diffuser"], col_scene, parent=ex_root)

    # Layer 4: 1.6 mm Single Motherboard + All Real Tier-1 ICs + USB-C + Micro-Speaker + Bottom Choc Sockets
    add_rounded_slab("E_PCB", -36.5, 36.5, -23.5, 23.5, dz_pcb, dz_pcb + PCB_T, 3.0, 3.0, mats["pcb"], col_scene, parent=ex_root)
    z_top = dz_pcb + PCB_T
    build_esp32_wroom("E", -14.5, 5.2, z_top, True, mats["rf_can"], mats["rf_pcb"], col_scene, parent=ex_root, red_collision=False, mats=mats)
    add_box("E_USB2514B", 3.5, 10.5, z_top + 0.45, 6.0, 6.0, 0.90, mats["ic_qfn"], col_scene, parent=ex_root)
    add_box("E_CP2102N", 10.5, 11.2, z_top + 0.40, 4.0, 4.0, 0.80, mats["ic_qfn"], col_scene, parent=ex_root)
    add_box("E_MAX98357A", 10.5, 5.2, z_top + 0.40, 3.0, 3.0, 0.80, mats["ic_qfn"], col_scene, parent=ex_root)
    add_box("E_TPS562201", 3.5, 0.5, z_top + 0.50, 3.0, 3.0, 1.00, mats["ic_qfn"], col_scene, parent=ex_root)
    add_box("E_Inductor", 9.0, 0.0, z_top + 1.00, 4.0, 4.0, 2.00, mats["choc_socket"], col_scene, parent=ex_root)
    for idx, ux in enumerate(USBC_XS):
        build_usbc(f"E_Port{idx+1}", ux, 24.4, z_top, True, mats, col_scene, parent=ex_root, red_collision=False)
    add_box("E_BaseZIF", 0.0, 19.2, z_top + 1.0, 14.5, 5.6, 2.0, mats["zif_white"], col_scene, parent=ex_root)
    add_box("E_MicroSpk", 21.5, 2.5, z_top + 3.2, 28.0, 14.0, 4.5, mats["speaker_micro"], col_scene, bevel=0.8, parent=ex_root)
    for idx, kx in enumerate(KEY_XS):
        add_box(f"E_Sock{idx}", kx, WELL_Y_CENTER, dz_pcb - 0.95, 13.8, 6.2, 1.85, mats["collision_red"], col_scene, parent=ex_root)

    # Layer 5: 1.2 mm Switch Plate + 3x Kailh Choc V1 Switches + Slim MBK Keycaps
    add_box("E_SwitchPlate", 0.0, WELL_Y_CENTER, dz_sw, 60.0, 18.8, 1.20, mats["plate_fr4"], col_scene, parent=ex_root)
    for idx, kx in enumerate(KEY_XS):
        add_box(f"E_ChocBody{idx}", kx, WELL_Y_CENTER, dz_sw + 2.6, 15.0, 15.0, 5.0, mats["choc_switch"], col_scene, bevel=0.35, parent=ex_root)
        add_box(f"E_ChocCap{idx}", kx, WELL_Y_CENTER, dz_sw + 7.2, 17.6, 17.6, 3.0, mats["keycap_solid"], col_scene, bevel=0.65, parent=ex_root)

    # Layer 6: 10.2 mm CNC Space Black Aluminum Unibody Base Shell (translucent so internal bay reads)
    add_rounded_slab("E_AluShell", -39.0, 39.0, -26.0, 26.2, dz_alu, dz_alu + 10.2, 5.0, 5.0, mats["xray_alu"], col_scene, parent=ex_root)

    # Layer 7: Rear Hinge & Dynamic FPC Assembly (Southco ST-4A RED vs Reell TI-C5M + pinched FPC)
    add_box("E_Southco_RED", -30.5, HINGE_Y, dz_hinge + 2.5, 6.8, 9.5, 9.5, mats["collision_red"], col_scene, bevel=0.3, parent=ex_root)
    add_wireframe_box("E_Southco_Cage", -30.5, HINGE_Y, dz_hinge + 2.5, 7.2, 9.8, 9.8, 0.30, mats["collision_wire"], col_scene, parent=ex_root)
    add_box("E_Reell", 31.0, HINGE_Y - 1.5, dz_hinge + 2.5, 5.5, 11.0, 5.0, mats["hinge_reell"], col_scene, bevel=0.2, parent=ex_root)
    add_cylinder("E_FPC_Clutch", 0.0, HINGE_Y, dz_hinge + 2.5, 6.0, 52.0, "X", mats["xray_lid"], col_scene, parent=ex_root)
    add_cylinder("E_FPC_Pinch", 0.0, HINGE_Y, dz_hinge + 2.5, 5.4, 12.2, "X", mats["collision_red"], col_scene, parent=ex_root)
    add_box("E_FPC_Ribbon", 0.0, 13.0, dz_hinge + 2.5, 10.5, 20.0, 0.25, mats["fpc_amber"], col_scene, parent=ex_root)

    # Layer 8: Lid Interposer PCB + Verified 2.41" RM690B0 AMOLED vs RED Dashed Fantasy 3.0" 16:10 Panel!
    add_box("E_Interposer", 0.0, 15.5, dz_oled, 44.0, 9.5, 0.80, mats["pcb_interposer"], col_scene, parent=ex_root)
    add_box("E_OLED241", 0.0, -3.5, dz_oled + 1.8, OLED241_GLASS_W, OLED241_GLASS_H, 0.90, mats["oled_241"], col_scene, parent=ex_root)
    add_wireframe_box("E_No3Inch", 0.0, -2.0, dz_oled + 1.8, OLED300_ACT_W, OLED300_ACT_H, 1.40, 0.35, mats["collision_wire"], col_scene, parent=ex_root)

    # Layer 9: 6.0 mm CNC Space Black Aluminum Lid Shell (closed orientation)
    add_rounded_slab("E_LidShell", -39.0, 39.0, -26.0, 23.0, dz_lid, dz_lid + 6.0, 5.0, 2.0, mats["solid_alu"], col_scene, parent=ex_root)

    # =========================================================================
    # RIGHT COLUMN (X = +56 mm): 1:1 Scale Impossibility Proofs (Acoustics & MX!)
    # =========================================================================
    # Proof A (Front-Right, X = +56, Y = -22): Baseline 5-Pin MX + XDA vs v07 14.8 mm Deck / 21.6 mm Closed Lid!
    mx_root = bpy.data.objects.new("Proof_MX_Root", None)
    mx_root.location = (mm(56.0), mm(-24.0), 0.0)
    link_obj(mx_root, col_scene)

    # Ghost 14.8 mm deck + 21.6 mm closed lid reference cage (44 x 30 mm slice)
    add_box("MX_BaseSlice", 0.0, 0.0, DECK_H * 0.5, 48.0, 26.0, DECK_H, mats["xray_alu"], col_scene, parent=mx_root)
    add_box("MX_LidSlice", 0.0, 0.0, 15.6 + 3.0, 48.0, 26.0, 6.0, mats["xray_lid"], col_scene, parent=mx_root)
    add_box("MX_PCB", 0.0, 0.0, 3.8 + 0.8, 42.0, 20.0, 1.60, mats["pcb"], col_scene, parent=mx_root)

    # Left switch inside slice: Choc V1 (fits under 15.35 mm lid glass)
    build_choc_switch_unit("Ref_Choc", -11.5, 0.0, 5.95, 4.35, mats, col_scene, parent=mx_root, ghost_cap=False, socket_red=False)

    # Right switch inside slice: Baseline 5-Pin MX (CPG151101S11 + 11.6 mm switch + 8.6 mm XDA cap -> Z = 23.45 mm!)
    # Protrudes +8.65 mm above 14.8 mm deck and smashes -8.10 mm straight through closed 6.0 mm lid!
    add_box("Ref_MXSock", 11.5, 0.0, 2.9, 13.5, 6.5, 1.85, mats["choc_socket"], col_scene, parent=mx_root)
    add_box("Ref_MXBody", 11.5, 0.0, 5.4 + 5.8, 15.6, 15.6, 11.6, mats["mx_switch"], col_scene, bevel=0.3, parent=mx_root)
    add_box("Ref_XDACap_CRASH", 11.5, 0.0, 15.0 + 4.3, 18.1, 18.1, 8.6, mats["collision_red"], col_scene, bevel=0.8, parent=mx_root)
    add_wireframe_box("Ref_XDA_Cage", 11.5, 0.0, 15.0 + 4.3, 18.6, 18.6, 9.0, 0.35, mats["collision_wire"], col_scene, parent=mx_root)

    # Proof B (Rear-Right, X = +56, Y = +24): Baseline Foley Speakers vs v07's 10.6 mm Internal Height!
    spk_root = bpy.data.objects.new("Proof_Spk_Root", None)
    spk_root.location = (mm(56.0), mm(24.0), 0.0)
    link_obj(spk_root, col_scene)

    # Ghost 10.6 mm internal cavity height reference slab (Z = 3.0..13.6 mm)
    add_box("Spk_CavitySlice", 0.0, 0.0, 8.3, 84.0, 48.0, 10.6, mats["xray_alu"], col_scene, parent=spk_root)

    # 1. Dayton DMA45-4 (46 x 46 x 26.1 mm) -> MASSIVE RED OVERFLOW (-15.5 mm!)
    add_box("Spk_DMA45_Flange", -20.0, 0.0, 3.0 + 13.05, 46.0, 46.0, 26.1, mats["collision_red"], col_scene, bevel=1.5, parent=spk_root)
    add_wireframe_box("Spk_DMA45_Cage", -20.0, 0.0, 3.0 + 13.05, 46.6, 46.6, 26.6, 0.40, mats["collision_wire"], col_scene, parent=spk_root)

    # 2. PUI AS03604MR-N50-R (Ø36.0 x 18.0 mm) -> RED OVERFLOW (-7.4 mm!)
    add_cylinder("Spk_PUI36", 18.0, 10.0, 3.0 + 9.0, 36.0, 18.0, "Z", mats["collision_red"], col_scene, segs=32, parent=spk_root)

    # 3. Tiny Laptop Racetrack Micro-Speaker (28 x 14 x 4.5 mm) -> ONLY ONE THAT FITS (BLUE!)
    add_box("Spk_MicroFit", 22.0, -14.0, 3.0 + 2.25, 28.0, 14.0, 4.5, mats["speaker_micro"], col_scene, bevel=0.8, parent=spk_root)

    # Crisp Floor Plaques for Exploded View
    p_exp = make_label_texture(
        os.path.join(TMP_DIR, "plaque_exploded.png"),
        [
            ("v07 EXPLODED Z-STACK (21.6MM CLOSED)", 0.14, 4.4, (0.95, 0.98, 1.00), "center"),
            ("RED: NO 3\" OLED / ST-4A BURST / FPC PINCH / SOCKETS", 0.56, 2.8, (1.00, 0.35, 0.30), "center"),
        ],
        border=(0.30, 0.60, 0.95),
    )
    p_mx = make_label_texture(
        os.path.join(TMP_DIR, "plaque_mx.png"),
        [
            ("CHOC V1 (LEFT) VS 5-PIN MX (RIGHT)", 0.14, 4.3, (0.95, 0.98, 1.00), "center"),
            ("5-PIN MX + XDA SMASHES -8.1MM THRU 6MM LID!", 0.56, 3.1, (1.00, 0.22, 0.22), "center"),
        ],
        border=(1.00, 0.20, 0.20),
    )
    p_spk = make_label_texture(
        os.path.join(TMP_DIR, "plaque_spk.png"),
        [
            ("ACOUSTICS VS 10.6MM CAVITY", 0.14, 4.8, (0.95, 0.98, 1.00), "center"),
            ("DMA45 (26MM) & PUI (18MM) FAIL! ONLY 4.5MM BLUE FITS", 0.56, 2.7, (0.35, 0.78, 1.00), "center"),
        ],
        border=(0.20, 0.65, 0.95),
    )

    add_plaque("Plaque_Exploded", -38.0, -44.0, 0.2, 86.0, 17.5, (0, 0, 0), p_exp, col_scene, emit=0.65)
    add_plaque("Plaque_MX", 56.0, -49.0, 0.2, 82.0, 17.5, (0, 0, 0), p_mx, col_scene, emit=0.65)
    add_plaque("Plaque_Spk", 60.0, 62.0, 42.0, 88.0, 18.0, (55, 0, 0), p_spk, col_scene, emit=0.72)

    # Studio Lighting (macro mm scale -> 1-2.5 W!)
    def add_area_light(name, loc_mm, rot_deg, energy, sx_mm, sy_mm, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.shape = "RECTANGLE"
        ld.size = mm(sx_mm)
        ld.size_y = mm(sy_mm)
        lo = bpy.data.objects.new(name, ld)
        lo.location = tuple(mm(v) for v in loc_mm)
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        link_obj(lo, col_scene)

    add_area_light("E_Key", (-130, -190, 240), (42, 0, -32), 2.6, 220, 150, (1.0, 0.99, 0.97))
    add_area_light("E_Fill", (180, -150, 180), (46, 0, 48), 1.15, 200, 140, (0.86, 0.93, 1.0))
    add_area_light("E_Rim", (10, 185, 200), (-45, 0, 0), 1.5, 280, 120, (0.90, 0.95, 1.0))

    # Crisp 3/4 Elevated Isometric Camera framing FULL exploded stack + BOTH impossibility proofs + plaques
    cam_d = bpy.data.cameras.new("Cam_Exploded")
    cam_d.lens = 46.0
    cam_d.sensor_width = 36.0
    cam_o = bpy.data.objects.new("Cam_Exploded", cam_d)
    cam_o.location = (mm(62.0), mm(-335.0), mm(215.0))
    target = Vector((mm(8.0), mm(2.0), mm(36.0)))
    direction = target - cam_o.location
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    link_obj(cam_o, col_scene)
    bpy.context.scene.camera = cam_o

    out_png = os.path.join(OUT_DIR, "02-exploded-stackup.png")
    bpy.context.scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    return out_png


def main():
    p1 = render_xray_internals({})
    print(f"[OK] Rendered: {p1}")
    p2 = render_exploded_stackup()
    print(f"[OK] Rendered: {p2}")


if __name__ == "__main__":
    main()
