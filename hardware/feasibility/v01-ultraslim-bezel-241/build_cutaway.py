"""
OwO Terminal — Issue #13: 3D IC & Connector Packaging Feasibility Cutaway
Variant: v01-ultraslim-bezel-241 ("Razor-Bezel 2.41\" Clamshell")

Blender 5.2.1 LTS Cycles (Apple Silicon METAL GPU, 56 spp + denoised, AgX, 1280x720 PNG)
NO use_auto_smooth (Blender 5.2 API compliant — uses EdgeSplit modifier).

Models EVERY real datasheet component at 1:1 millimeter accuracy inside v01's exact
75.0 x 88.0 x 29.0 mm closed envelope (60.0 x 45.5 x 6.5 mm lid, 60.0 x 40.0 mm rear crown):
  - Ghosted translucent CNC 6061 aluminum shell + Satin C360 brass Weighted Base + Smoky PC Diffuser Rim
  - 1.6 mm matte-green FR-4 Unified Single Motherboard + 0.8 mm Lid Interposer PCB (44 x 10 mm)
  - ESP32-S3-WROOM-1-N16R8 (18.0 x 25.5 x 3.1 mm) + translucent red RF keepout (18 x 7 mm)
  - Microchip USB2514B (6x6x0.9 mm) + 24 MHz xtal, Silicon Labs CP2102N (4x4x0.85 mm) + 2x MMBT3904
  - ADI MAX98357A (3x3x0.8 mm) + 470 uF bulk cap (Ø6.3 x 5.8 mm) + JST-GH speaker header
  - TI LM27762DSSR (3x2 mm), TI TPS562201 + 4x4x2 mm shielded inductor, 2x TI TPS2553DBVR,
    TI TPS7A2033, 3x ST USBLC6-2SC6, TI SN74LV1T34, 6x SK6812MINI-E (3.5x2.8 mm)
  - 2x GCT USB4105 USB-C receptacles (8.94 x 7.30 x 3.26 mm)
  - BOE B024JMV-N50-6DP0 2.41" AMOLED (51.56 x 38.72 x 0.90 mm) + Hirose FH35C-45S (15.7x3.5x0.9)
    + 2x Hirose FH12-20S 20-pin ZIF (12.6x5.6x2.0) + copper-orange dynamic 20-pin 10.5 mm FPC C-loop (R = 3.0 mm)
  - 2x Southco ST-4A-8S-33 friction hinges (Ø4.0 mm steel shaft inside 9.5 x 9.5 x 7.0 mm zinc/gold boss L/R)
  - 3x real MX switches (14x14 mm, 5.0 mm below plate + 6.6 mm housing + 3.6 mm stem = 15.2 mm above PCB)
    + XDA keycaps + 3x Kailh CPG151101S11 underside hot-swap sockets (12.0 x 9.5 x 1.85 mm below PCB)
  - PUI Audio AS03604MR-N50-R (Ø36.0 x 18.0 mm) in sealed rear-right crown chamber

Also runs an exhaustive programmatic 3D BVHTree collision & clearance audit across:
  1. Unified Unibody (v01 exact 29.0 mm envelope vs. remediated pivot & +2.5 mm Z)
  2. Detachable OwO Pad (40 mm Pad + 48 mm Terminal w/ Mill-Max 829/399, 4x N52, RP2040, TPS2116, TS3USB221A, 3rd USB-C)
and writes structured JSON results to $OWO_TMP_DIR/owo-terminal/feasibility-v01/bvh_audit.json.

Outputs (1280x720 PNG):
  1. docs/feasibility/v01-ultraslim-bezel-241/01-xray-internals.png
  2. docs/feasibility/v01-ultraslim-bezel-241/02-exploded-stackup.png

Scale: 1 mm = 0.001 m (SI meters).
"""

import json
import math
import os
import tempfile
from pathlib import Path
import struct
import zlib
import bpy
import bmesh
from mathutils import Matrix, Vector, Euler
from mathutils.bvhtree import BVHTree
import numpy as np

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
OUT_DIR = os.path.join(REPO_ROOT, "docs/feasibility/v01-ultraslim-bezel-241")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "feasibility-v01")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def mm(v: float) -> float:
    return v * 0.001


# ---------------------------------------------------------------------------
# Exact v01 Outer Shell Dimensions (mm)
# ---------------------------------------------------------------------------
W_SHARED = 75.0
PAD_D = 40.0               # Y in [-40.0, 0.0]
TERM_D = 48.0              # Y in [0.0, +48.0]
TOTAL_D = PAD_D + TERM_D   # 88.0 mm
DECK_H = 22.50             # Base deck top
CROWN_H = 29.00            # Rear acoustic crown & closed lid top
CROWN_W = 60.00
CROWN_Y0 = 8.00
CROWN_Y1 = TERM_D          # +48.00

Z_FEET_TOP = 0.80
Z_BRASS_TOP = 3.80
Z_DIFF_TOP = 5.80

# Key well & MX switch centers (19.05 mm pitch)
WELL_W = 58.0
WELL_D = 20.4
WELL_Y_CENTER = -20.60
KEY_PITCH = 19.05

# PCB Z datum (Unified Motherboard, locally pocketed brass to Z = 2.30 under 3x Kailh sockets)
Z_BRASS_POCKET = 2.30      # 1.50 mm remaining brass floor under Kailh sockets
Z_PCB_BOT = 4.40           # Clears 1.85 mm Kailh socket (Z = 2.55..4.40) + 0.25 mm Kapton
Z_PCB_TOP = 6.00           # 1.60 mm 4-layer ENIG FR-4
Z_PLATE_BOT = 9.50         # 3.50 mm gap above PCB top
Z_PLATE_TOP = 11.00        # 1.50 mm FR-4 switch plate (exact 5.00 mm PCB top -> plate top!)
# Real Cherry MX1A: stem top = Z_PCB_TOP + 15.20 = 21.20 mm; XDA cap rim = 22.95 mm (+0.45 mm proud of 22.50!)

# Razor-Bezel Folding Lid (60.0 x 45.5 x 6.50 mm)
LID_W = 60.00
LID_H = 45.50
LID_THICK = 6.50
LID_OPEN_DEG = 110.0

# Remediated hinge axis so real 9.5 x 9.5 mm Southco ST-4A-8S-33 fits under Z = 29.0 mm roof!
# (Original mockup pivot was Y=+3.50, Z=25.75 which caused ST-4A to protrude +1.50 mm above 29.0 mm roof!)
HINGE_Y = 5.25
HINGE_Z = 23.25
LID_PIVOT_Y = 3.50
LID_PIVOT_Z = 25.75
LID_Y_MIN_LOCAL = -2.00
LID_Y_MAX_LOCAL = LID_H + LID_Y_MIN_LOCAL  # +43.50 mm
LID_Z_BACK = -LID_THICK * 0.5              # -3.25 mm
LID_Z_FRONT = +LID_THICK * 0.5             # +3.25 mm

# Verified 2.41" BOE B024JMV-N50-6DP0 AMOLED
AMOLED_ACTIVE_W = 48.96
AMOLED_ACTIVE_H = 36.72
AMOLED_GLASS_W = 51.56
AMOLED_GLASS_H = 38.72
AMOLED_GLASS_T = 0.90
AMOLED_Y_TOP_LOCAL = LID_Y_MAX_LOCAL - 3.60                 # +39.90
AMOLED_Y_BOT_LOCAL = AMOLED_Y_TOP_LOCAL - AMOLED_ACTIVE_H   # +3.18
AMOLED_Y_CENTER_LOCAL = 0.5 * (AMOLED_Y_TOP_LOCAL + AMOLED_Y_BOT_LOCAL)  # +21.54


# ---------------------------------------------------------------------------
# Pure-NumPy PNG Writer & AMOLED UI Texture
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


def generate_amoled_texture(path: str) -> str:
    W, H = 800, 600
    img = np.zeros((H, W, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def add_circle(cx, cy, r, color, feather=1.8, alpha=1.0):
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        mask = np.clip((r + feather - d) / (2.0 * feather), 0.0, 1.0) * alpha
        for ch in range(3):
            img[:, :, ch] = img[:, :, ch] * (1.0 - mask) + color[ch] * mask

    def add_glow(cx, cy, rx, ry, color, strength):
        d2 = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        g = np.exp(-d2 * 1.8) * strength
        for ch in range(3):
            img[:, :, ch] = np.clip(img[:, :, ch] + color[ch] * g, 0.0, 1.0)

    def draw_arc(cx, cy, rx, ry, a0_deg, a1_deg, thickness, color, glow_color=None):
        n = 120
        for i in range(n + 1):
            t = math.radians(a0_deg + (a1_deg - a0_deg) * (i / n))
            px = cx + rx * math.cos(t)
            py = cy + ry * math.sin(t)
            if glow_color is not None and i % 4 == 0:
                add_glow(px, py, thickness * 2.4, thickness * 2.4, glow_color, 0.03)
            add_circle(px, py, thickness, color, feather=1.5)

    # Dark OLED background + subtle engineering grid
    img[:, :, :] = (0.005, 0.012, 0.018)
    for gx in range(0, W, 40):
        img[:, gx:gx + 1, :] = (0.018, 0.055, 0.080)
    for gy in range(0, H, 40):
        img[gy:gy + 1, :, :] = (0.018, 0.055, 0.080)

    add_glow(400, 300, 280, 180, (0.05, 0.25, 0.36), 0.35)
    cyan_b = (0.70, 0.96, 1.00)
    white_c = (0.96, 0.99, 1.00)
    cyan_g = (0.16, 0.80, 1.00)

    cy = 290
    draw_arc(170, cy, 46, 98, 122, 238, 11.0, cyan_b, cyan_g)
    draw_arc(630, cy, 46, 98, -58, 58, 11.0, cyan_b, cyan_g)
    draw_arc(280, cy + 12, 44, 42, 200, 340, 12.0, white_c, cyan_g)
    draw_arc(520, cy + 12, 44, 42, 200, 340, 12.0, white_c, cyan_g)
    draw_arc(400, cy + 16, 46, 40, 22, 158, 11.5, cyan_b, cyan_g)

    # Active border hairline
    img[0:4, :, :] = (0.20, 0.78, 0.96)
    img[H - 4:H, :, :] = (0.20, 0.78, 0.96)
    img[:, 0:4, :] = (0.20, 0.78, 0.96)
    img[:, W - 4:W, :] = (0.20, 0.78, 0.96)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    write_png_rgba(path, rgba)
    return path


# ---------------------------------------------------------------------------
# Scene & Cycles METAL Setup (Blender 5.2.1 LTS)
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
    scene.cycles.transparent_max_bounces = 14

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

    # Clean dark-slate engineering studio gradient world
    world = bpy.data.worlds.new("CADStudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_c = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.022, 0.028, 0.038, 1.0)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.007, 0.009, 0.014, 1.0)
    nt.links.new(tex_c.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.65
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Color-Coded Engineering Materials (Blender 5.2 Principled BSDF)
# ---------------------------------------------------------------------------
def build_materials(amoled_png: str) -> dict:
    mats = {}

    def make_principled(name, color, metallic=0.0, roughness=0.35, alpha=1.0,
                        transmission=0.0, emission=None, emission_strength=0.0, ior=1.45):
        m = bpy.data.materials.new(name)
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Alpha"].default_value = alpha
        bsdf.inputs["IOR"].default_value = ior
        bsdf.inputs["Transmission Weight"].default_value = transmission
        if emission is not None and emission_strength > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m

    # 1. Ghosted Translucent CNC Aluminum Shell (Dark tinted smoke-glass: ultra-clear flats, crisp rim silhouette!)
    m_ghost = bpy.data.materials.new("Ghost_CNC_Alu")
    nt = m_ghost.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.30
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.07   # Crystal-clear interior faces so EVERY IC & speaker pops!
    mr.inputs["To Max"].default_value = 0.48   # Crisp architectural edge outline!
    bsdf.inputs["Base Color"].default_value = (0.045, 0.055, 0.072, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.35
    bsdf.inputs["Roughness"].default_value = 0.12
    bsdf.inputs["Specular IOR Level"].default_value = 0.65
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mats["ghost_alu"] = m_ghost

    # 2. Space Black CNC Aluminum (for Exploded Stackup shells)
    mats["solid_alu"] = make_principled("Solid_CNC_Alu", (0.035, 0.040, 0.050), metallic=0.88, roughness=0.26)

    # 3. Ghosted Translucent Keycap (ultra-clear smoke outline so real MX switches & cyan stems shine through!)
    m_gcap = bpy.data.materials.new("Ghost_Keycap")
    nt = m_gcap.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.07
    mr.inputs["To Max"].default_value = 0.38
    bsdf.inputs["Base Color"].default_value = (0.06, 0.08, 0.11, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.15
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mats["ghost_cap"] = m_gcap

    # 4. Matte Black PBT Keycaps (Exploded view)
    mats["pbt"] = make_principled("MatteBlack_PBT", (0.018, 0.020, 0.025), metallic=0.0, roughness=0.48)

    # 5. Deep Matte Emerald Green FR-4 PCB (Mainboard & Lid Interposer)
    mats["pcb_green"] = make_principled("FR4_MatteGreen", (0.015, 0.26, 0.085), metallic=0.06, roughness=0.38)
    mats["plate_fr4"] = make_principled("FR4_MatteBlackPlate", (0.025, 0.032, 0.040), metallic=0.12, roughness=0.44)

    # 6. Satin C360 Brass Weighted Base
    mats["brass"] = make_principled("Satin_C360_Brass", (0.76, 0.56, 0.20), metallic=0.96, roughness=0.24)

    # 7. Smoky Polycarbonate RGB Diffuser Rim
    mats["diffuser"] = make_principled(
        "Smoky_PC_Diffuser", (0.04, 0.18, 0.26), metallic=0.0, roughness=0.22,
        alpha=0.58, transmission=0.45, emission=(0.14, 0.78, 1.00), emission_strength=1.35, ior=1.58
    )

    # 8. ESP32-S3 RF Shield (Brushed Nickel/Silver) & Vivid Translucent Red RF Antenna Keepout!
    mats["rf_shield"] = make_principled("ESP32_RF_Shield", (0.80, 0.82, 0.86), metallic=0.96, roughness=0.20)
    mats["rf_keepout"] = make_principled(
        "RF_Keepout_Red", (0.98, 0.08, 0.08), metallic=0.0, roughness=0.20,
        alpha=0.42, emission=(0.98, 0.08, 0.06), emission_strength=1.15
    )

    # 9. ICs (High-contrast saturated color-coded packages!)
    mats["ic_qfn"] = make_principled("IC_Dark_QFN", (0.028, 0.030, 0.036), metallic=0.08, roughness=0.34)
    mats["ic_usb_hub"] = make_principled("IC_USB2514B_Blue", (0.04, 0.20, 0.68), metallic=0.15, roughness=0.28)
    mats["ic_uart"] = make_principled("IC_CP2102N_Teal", (0.03, 0.48, 0.56), metallic=0.15, roughness=0.28)
    mats["ic_amp"] = make_principled("IC_MAX98357A_Violet", (0.48, 0.10, 0.78), metallic=0.15, roughness=0.28)
    mats["ic_pmic"] = make_principled("IC_Power_Crimson", (0.78, 0.10, 0.20), metallic=0.12, roughness=0.30)
    mats["ic_esd"] = make_principled("IC_ESD_Slate", (0.12, 0.18, 0.28), metallic=0.12, roughness=0.34)
    mats["inductor"] = make_principled("Power_Inductor", (0.14, 0.16, 0.19), metallic=0.45, roughness=0.42)
    mats["cap_blue"] = make_principled("Cap_470uF_Blue", (0.06, 0.34, 0.90), metallic=0.38, roughness=0.20)
    mats["cap_silver"] = make_principled("Cap_Alu_Top", (0.86, 0.88, 0.92), metallic=0.96, roughness=0.16)

    # 10. Connectors: USB-C Brushed Steel, Hirose Ivory ZIF, Copper-Orange Dynamic FPC
    mats["usbc_steel"] = make_principled("USBC_BrushedSteel", (0.78, 0.80, 0.84), metallic=0.98, roughness=0.18)
    mats["zif_ivory"] = make_principled("Hirose_ZIF_Ivory", (0.90, 0.85, 0.72), metallic=0.0, roughness=0.34)
    mats["zif_lock"] = make_principled("Hirose_ZIF_Lock", (0.04, 0.04, 0.05), metallic=0.0, roughness=0.40)
    mats["fpc_copper"] = make_principled(
        "Dynamic_FPC_CopperOrange", (0.96, 0.38, 0.05), metallic=0.68, roughness=0.24,
        emission=(0.90, 0.30, 0.03), emission_strength=0.24
    )

    # 11. Southco ST-4A Hinges (Gold/Zinc Boss + Polished Steel Shaft)
    mats["hinge_gold"] = make_principled("Southco_ST4A_Boss", (0.92, 0.70, 0.18), metallic=0.96, roughness=0.20)
    mats["hinge_steel"] = make_principled("Southco_ST4A_Shaft", (0.86, 0.88, 0.92), metallic=0.98, roughness=0.14)

    # 12. MX Switches & Kailh Hot-Swap Sockets
    mats["sw_housing"] = make_principled("MX_ClearTop", (0.52, 0.74, 0.88), metallic=0.0, roughness=0.16, alpha=0.44)
    mats["sw_bottom"] = make_principled("MX_BottomNylon", (0.09, 0.11, 0.14), metallic=0.0, roughness=0.42)
    mats["sw_stem"] = make_principled(
        "MX_Stem_Cyan", (0.06, 0.82, 0.96), metallic=0.0, roughness=0.24,
        emission=(0.06, 0.65, 0.85), emission_strength=0.45
    )
    mats["kailh_yellow"] = make_principled("Kailh_Socket_Amber", (0.98, 0.68, 0.04), metallic=0.05, roughness=0.30)
    mats["gold_pin"] = make_principled("Gold_Contacts", (0.96, 0.76, 0.20), metallic=1.0, roughness=0.15)

    # 13. SK6812MINI-E Addressable RGB LEDs
    mats["led_body"] = make_principled("SK6812_WhiteBody", (0.90, 0.90, 0.92), metallic=0.0, roughness=0.32)
    mats["led_emit"] = make_principled(
        "SK6812_CyanLens", (0.25, 0.94, 1.00), roughness=0.14,
        emission=(0.20, 0.92, 1.00), emission_strength=6.5
    )

    # 14. Speaker (PUI AS03604MR-N50-R) & Acoustic Bulkhead
    mats["spk_basket"] = make_principled("PUI_Speaker_Basket", (0.06, 0.07, 0.09), metallic=0.80, roughness=0.28)
    mats["spk_cone"] = make_principled("PUI_Speaker_Cone", (0.18, 0.20, 0.25), metallic=0.60, roughness=0.32)
    mats["spk_magnet"] = make_principled("PUI_Neo_Magnet", (0.88, 0.42, 0.14), metallic=0.94, roughness=0.22)
    mats["bulkhead"] = make_principled(
        "Acoustic_Chamber_Wall", (0.08, 0.58, 0.78), metallic=0.10, roughness=0.18, alpha=0.18
    )

    # 15. AMOLED Display Glass + Active Screen
    mats["amoled_back"] = make_principled("AMOLED_GlassBack", (0.03, 0.05, 0.09), metallic=0.25, roughness=0.16)
    m_scr = bpy.data.materials.new("AMOLED_Active_Screen")
    nt = m_scr.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.002, 0.004, 0.006, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.10
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(amoled_png)
    uv = nt.nodes.new("ShaderNodeUVMap")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2.8
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["amoled_screen"] = m_scr

    # 16. Silicone Feet, Guide Lines, Desk
    mats["silicone"] = make_principled("Silicone_Feet", (0.02, 0.022, 0.026), roughness=0.78)
    mats["guide_line"] = make_principled(
        "Explode_GuideLine", (0.45, 0.74, 0.96), roughness=0.25,
        alpha=0.50, emission=(0.35, 0.70, 0.98), emission_strength=0.75
    )
    mats["desk"] = make_principled("Studio_Desk", (0.012, 0.015, 0.021), metallic=0.0, roughness=0.58)

    return mats


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------
def rounded_rect_2d(x0, x1, y0, y1, r_fl, r_fr, r_rr, r_rl, seg=8):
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


def make_box(name, cx, cy, cz, sx, sy, sz, mat, parent=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(mm(sx), mm(sy), mm(sz)), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=mm(bevel), segments=2, affect="EDGES")
    bmesh.ops.translate(bm, vec=(mm(cx), mm(cy), mm(cz)), verts=bm.verts)
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=32.0)


def make_cyl(name, cx, cy, cz, radius, length, axis, mat, parent=None, segs=32):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=mm(radius), radius2=mm(radius), depth=mm(length),
    )
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(mm(cx), mm(cy), mm(cz)), verts=bm.verts)
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=35.0)


def build_lofted_slab(name, rings_spec, mat, parent=None, seg=8, smooth_angle_deg=38.0):
    bm = bmesh.new()
    rings = []
    for spec in rings_spec:
        x0, x1, y0, y1, rfl, rfr, rrr, rrl, z = spec
        pts2d = rounded_rect_2d(x0, x1, y0, y1, rfl, rfr, rrr, rrl, seg=seg)
        rings.append([bm.verts.new((mm(x), mm(y), mm(z))) for x, y in pts2d])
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


def build_extruded_poly(name, pts_xy, z0, z1, mat, parent=None):
    bm = bmesh.new()
    v_bot = [bm.verts.new((mm(x), mm(y), mm(z0))) for x, y in pts_xy]
    v_top = [bm.verts.new((mm(x), mm(y), mm(z1))) for x, y in pts_xy]
    n = len(pts_xy)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((v_bot[i], v_bot[ni], v_top[ni], v_top[i]))
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=30.0)


def build_hollow_wall_ring(name, outer_pts, inner_pts, z0, z1, mat, parent=None):
    bm = bmesh.new()
    assert len(outer_pts) == len(inner_pts)
    n = len(outer_pts)
    ob = [bm.verts.new((mm(x), mm(y), mm(z0))) for x, y in outer_pts]
    ot = [bm.verts.new((mm(x), mm(y), mm(z1))) for x, y in outer_pts]
    ib = [bm.verts.new((mm(x), mm(y), mm(z0))) for x, y in inner_pts]
    it = [bm.verts.new((mm(x), mm(y), mm(z1))) for x, y in inner_pts]
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((ob[i], ob[ni], ot[ni], ot[i]))
        bm.faces.new((it[i], it[ni], ib[ni], ib[i]))
        bm.faces.new((ot[i], ot[ni], it[ni], it[i]))
        bm.faces.new((ib[i], ib[ni], ob[ni], ob[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat, parent=parent, smooth_angle_deg=35.0)


def apply_boolean_diff(target_obj, cutter_obj):
    mod = target_obj.modifiers.new(name="BoolDiff", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)


# ---------------------------------------------------------------------------
# Subassembly Builders (Structured into 5 Clean Groups for X-Ray + Exploded!)
# ---------------------------------------------------------------------------
def build_layer5_base(mats, parent):
    """Layer 5: Silicone Feet + Satin-Brass C360 Weighted Base + Smoky PC Diffuser Rim."""
    g = bpy.data.objects.new("Layer5_Base_And_Diffuser", None)
    bpy.context.collection.objects.link(g)
    g.parent = parent

    x0, x1 = -W_SHARED / 2, W_SHARED / 2
    y0, y1 = -PAD_D, TERM_D

    # 4x Silicone desk feet (Z = 0.0 -> 0.80 mm)
    for idx, (fx, fy) in enumerate([(-27.5, -31.5), (27.5, -31.5), (-27.5, 39.0), (27.5, 39.0)]):
        make_cyl(f"Foot_{idx}", fx, fy, 0.40, 4.0, 0.80, "Z", mats["silicone"], g, segs=24)

    # Satin C360 Brass Weighted Base (Z = 0.80 -> 3.80 mm, w/ local 1.50 mm Kailh pocket to Z = 2.30)
    brass = build_lofted_slab(
        "WeightedBase_Brass",
        [
            (x0 + 2.2, x1 - 2.2, y0 + 2.2, y1 - 2.2, 4.0, 4.0, 4.0, 4.0, Z_FEET_TOP),
            (x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5, 5.2, 5.2, 5.2, 5.2, Z_BRASS_TOP),
        ],
        mats["brass"], parent=g, seg=10,
    )
    # Pocket under 3x Kailh hot-swap sockets (X in [-27, +27], Y in [-29, -15], Z = 2.30 -> 4.0)
    pocket_cut = make_box("Cutter_BrassKailhPocket", 0.0, -22.5, 3.20, 56.0, 14.0, 1.80, None)
    apply_boolean_diff(brass, pocket_cut)

    # Smoky Translucent PC RGB Diffuser Rim (hollow perimeter ring Z = 3.80 -> 5.80 mm)
    outer_d = rounded_rect_2d(x0 + 0.4, x1 - 0.4, y0 + 0.4, y1 - 0.4, 5.2, 5.2, 5.2, 5.2, seg=10)
    inner_d = rounded_rect_2d(x0 + 2.8, x1 - 2.8, y0 + 2.8, y1 - 2.8, 3.6, 3.6, 3.6, 3.6, seg=10)
    build_hollow_wall_ring("DiffuserRim_PC", outer_d, inner_d, Z_BRASS_TOP, Z_DIFF_TOP, mats["diffuser"], g)

    return g


def build_layer4_motherboard_and_audio(mats, parent):
    """
    Layer 4: Unified Single Motherboard (1.6 mm FR-4) w/ EVERY real datasheet IC,
    connector, underside Kailh socket, and right-rear PUI AS03604MR-N50-R speaker!
    Returns (group_obj, audit_objects_dict) for BVHTree verification.
    """
    g = bpy.data.objects.new("Layer4_Motherboard_And_Audio", None)
    bpy.context.collection.objects.link(g)
    g.parent = parent
    audit = {}

    # 1. Unified Single Motherboard (L-notched 1.60 mm green FR-4 clearing Ø36 mm speaker chamber!)
    # Front/mid: X in [-34.5, +34.5], Y in [-36.5, +8.8]
    # Rear-left USB/Hub wing: X in [-34.5, -10.0], Y in [+8.8, +45.5]
    pcb_poly = [
        (-34.5, -36.5),
        (+34.5, -36.5),
        (+34.5, +8.8),
        (-10.0, +8.8),
        (-10.0, +45.5),
        (-34.5, +45.5),
    ]
    audit["Main_PCB"] = build_extruded_poly("Mainboard_FR4_1p6mm", pcb_poly, Z_PCB_BOT, Z_PCB_TOP, mats["pcb_green"], g)

    # 2. 3x Underside Kailh CPG151101S11 Hot-Swap Sockets (12.0 x 9.5 x 1.85 mm below PCB: Z = 2.55 -> 4.40)
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        ks = make_box(f"Kailh_CPG151101S11_{idx}", kx, WELL_Y_CENTER - 2.5, Z_PCB_BOT - 0.925,
                      12.0, 9.5, 1.85, mats["kailh_yellow"], g, bevel=0.18)
        audit[f"Kailh_{idx}"] = ks
        # Gold clip contacts on sides of Kailh socket
        for sx in (-5.2, +5.2):
            make_box(f"Kailh_Clip_{idx}_{sx:+.0f}", kx + sx, WELL_Y_CENTER - 2.5, Z_PCB_BOT - 0.55,
                     1.8, 2.6, 1.1, mats["gold_pin"], g)

    # 3. ESP32-S3-WROOM-1-N16R8 (18.0 x 25.5 x 3.1 mm, rotated so 7.0 mm PCB antenna faces left -X Diffuser Rim!)
    # Center (-20.75, -2.5), X in [-33.5, -8.0], Y in [-11.5, +6.5]
    # Metal RF Shield (18.5 x 18.0 x 2.3 mm on 0.8 mm substrate) + PCB Antenna (7.0 x 18.0 x 0.8 mm)
    esp_sub = make_box("ESP32_S3_Substrate", -20.75, -2.5, Z_PCB_TOP + 0.40,
                       25.5, 18.0, 0.80, mats["ic_qfn"], g)
    esp_can = make_box("ESP32_S3_RFShield", -17.25, -2.5, Z_PCB_TOP + 1.95,
                       18.5, 17.6, 2.30, mats["rf_shield"], g, bevel=0.20)
    audit["ESP32_S3"] = esp_can
    # Translucent Red RF Antenna Keep-Out Zone (7.0 x 18.0 x 3.5 mm facing left Diffuser Rim, 0.15 mm gap from shield!)
    rf_ko = make_box("ESP32_RF_Keepout_18x7", -30.15, -2.5, Z_PCB_TOP + 1.75,
                     7.0, 18.0, 3.50, mats["rf_keepout"], g)
    audit["RF_Keepout"] = rf_ko

    # 4. Microchip USB2514B (6.0 x 6.0 x 0.9 mm QFN-36) + 24 MHz Crystal (3.2 x 2.5 x 0.7 mm)
    audit["USB2514B"] = make_box("IC_USB2514B_6x6", -22.5, 28.0, Z_PCB_TOP + 0.45,
                                 6.0, 6.0, 0.90, mats["ic_usb_hub"], g, bevel=0.08)
    make_box("XTAL_24MHz_3225", -29.5, 28.0, Z_PCB_TOP + 0.35, 3.2, 2.5, 0.70, mats["rf_shield"], g)

    # 5. Silicon Labs CP2102N (4.0 x 4.0 x 0.85 mm QFN-28) + 2x MMBT3904 SOT-23
    audit["CP2102N"] = make_box("IC_CP2102N_4x4", -22.5, 19.5, Z_PCB_TOP + 0.425,
                                4.0, 4.0, 0.85, mats["ic_uart"], g, bevel=0.06)
    make_box("Q1_MMBT3904", -29.0, 20.5, Z_PCB_TOP + 0.50, 2.9, 2.4, 1.00, mats["ic_qfn"], g)
    make_box("Q2_MMBT3904", -29.0, 16.5, Z_PCB_TOP + 0.50, 2.9, 2.4, 1.00, mats["ic_qfn"], g)

    # 6. ADI MAX98357A (3.0 x 3.0 x 0.8 mm) + 470 uF Bulk Cap (Ø6.3 x 5.8 mm) + JST-GH 2-pin
    audit["MAX98357A"] = make_box("IC_MAX98357A_3x3", 14.0, 3.5, Z_PCB_TOP + 0.40,
                                  3.0, 3.0, 0.80, mats["ic_amp"], g, bevel=0.06)
    cap_base = make_box("Cap470uF_Base", 23.5, 2.5, Z_PCB_TOP + 0.40, 6.6, 6.6, 0.80, mats["ic_qfn"], g)
    cap_body = make_cyl("Cap470uF_Body_6p3x5p8", 23.5, 2.5, Z_PCB_TOP + 2.90, 3.15, 5.80, "Z", mats["cap_blue"], g, segs=28)
    make_cyl("Cap470uF_Top", 23.5, 2.5, Z_PCB_TOP + 5.82, 2.95, 0.12, "Z", mats["cap_silver"], g, segs=28)
    audit["Cap_470uF"] = cap_body
    audit["JST_Speaker"] = make_box("Conn_JST_GH_Spk", 28.5, -5.5, Z_PCB_TOP + 2.10,
                                    5.5, 4.3, 4.20, mats["zif_ivory"], g, bevel=0.10)

    # 7. Power Tree: TI LM27762DSSR (3x2 mm), TI TPS562201 + 4x4x2 mm Shielded Inductor,
    #    2x TI TPS2553DBVR, TI TPS7A2033, 3x ST USBLC6-2SC6, TI SN74LV1T34
    audit["LM27762"] = make_box("IC_LM27762DSSR_3x2", 0.0, -4.5, Z_PCB_TOP + 0.40,
                                3.0, 2.0, 0.80, mats["ic_pmic"], g)
    audit["TPS562201"] = make_box("IC_TPS562201", 11.5, -4.5, Z_PCB_TOP + 0.55,
                                  2.9, 2.8, 1.10, mats["ic_pmic"], g)
    audit["Inductor_4x4"] = make_box("L1_Inductor_4x4x2", 17.5, -4.5, Z_PCB_TOP + 1.00,
                                     4.0, 4.0, 2.00, mats["inductor"], g, bevel=0.15)
    audit["TPS2553_P1"] = make_box("IC_TPS2553_Port1", -14.5, 31.0, Z_PCB_TOP + 0.55,
                                   2.9, 2.8, 1.10, mats["ic_pmic"], g)
    audit["TPS2553_Aud"] = make_box("IC_TPS2553_AudioSS", -14.5, 13.5, Z_PCB_TOP + 0.55,
                                    2.9, 2.8, 1.10, mats["ic_pmic"], g)
    audit["TPS7A2033"] = make_box("IC_TPS7A2033_LDO", 12.0, -32.0, Z_PCB_TOP + 0.55,
                                  2.9, 2.8, 1.10, mats["ic_pmic"], g)
    audit["SN74LV1T34"] = make_box("IC_SN74LV1T34_RGB", -12.0, -32.0, Z_PCB_TOP + 0.55,
                                   2.9, 2.8, 1.10, mats["ic_esd"], g)
    audit["USBLC6_Host"] = make_box("IC_USBLC6_Host", -28.0, 36.5, Z_PCB_TOP + 0.55,
                                    2.9, 2.8, 1.10, mats["ic_esd"], g)
    audit["USBLC6_P1"] = make_box("IC_USBLC6_Port1", -15.5, 36.5, Z_PCB_TOP + 0.55,
                                  2.9, 2.8, 1.10, mats["ic_esd"], g)
    audit["USBLC6_Aux"] = make_box("IC_USBLC6_Aux", -21.5, 13.5, Z_PCB_TOP + 0.55,
                                   2.9, 2.8, 1.10, mats["ic_esd"], g)

    # 8. 6x SK6812MINI-E Addressable RGB LEDs (3.5 x 2.8 x 1.4 mm, aligned to Diffuser Rim!)
    led_coords = [
        (-24.0, -34.2), (0.0, -34.2), (24.0, -34.2),
        (-32.2, -16.0), (32.2, -16.0), (-32.2, 24.0),
    ]
    for li, (lx, ly) in enumerate(led_coords):
        lb = make_box(f"SK6812_Body_{li}", lx, ly, Z_PCB_BOT + 0.70, 3.5, 2.8, 1.40, mats["led_body"], g)
        make_box(f"SK6812_Lens_{li}", lx, ly, Z_PCB_BOT - 0.05, 2.4, 2.0, 0.30, mats["led_emit"], g)
        audit[f"LED_{li}"] = lb

    # 9. 2x GCT USB4105 USB-C Receptacles (8.94 x 7.30 x 3.26 mm brushed steel, rear-left wing!)
    for tag, ux in (("Host", -28.0), ("HubP1", -15.5)):
        u = make_box(f"GCT_USB4105_{tag}", ux, 43.85, Z_PCB_TOP + 1.63,
                     8.94, 7.30, 3.26, mats["usbc_steel"], g, bevel=0.35)
        make_box(f"GCT_USB4105_{tag}_Tongue", ux, 45.8, Z_PCB_TOP + 1.63, 6.2, 3.5, 0.70, mats["zif_lock"], g)
        audit[f"USBC_{tag}"] = u

    # 10. Base-side Hirose FH12-20S 20-pin 0.5 mm ZIF Connector (12.6 x 5.6 x 2.0 mm)
    zif_b = make_box("Hirose_FH12_20S_Base", 0.0, 4.0, Z_PCB_TOP + 1.00,
                     12.6, 5.6, 2.00, mats["zif_ivory"], g, bevel=0.10)
    make_box("Hirose_FH12_20S_BaseLock", 0.0, 6.1, Z_PCB_TOP + 1.75, 11.4, 1.4, 0.70, mats["zif_lock"], g)
    audit["FH12_Base"] = zif_b

    # 11. PUI Audio AS03604MR-N50-R Speaker (Ø36.0 x 18.0 mm) in Right-Rear Sealed Crown Chamber!
    # Center (X = +10.0, Y = +27.5), Z = 4.80 -> 22.80 mm (+1.0 mm above 3.80 brass, +4.2 mm cone excursion to 27.0 roof)
    spk_x, spk_y, spk_z0 = 10.0, 27.5, 4.80
    # Lower neodymium motor magnet pot (Ø22 x 8.5 mm)
    make_cyl("PUI_AS03604_Magnet", spk_x, spk_y, spk_z0 + 4.25, 11.0, 8.5, "Z", mats["spk_magnet"], g, segs=36)
    # Upper acoustic basket & surround flange (Ø36.0 x 9.5 mm)
    spk_main = make_cyl("PUI_AS03604_Basket_36x18", spk_x, spk_y, spk_z0 + 13.25, 18.0, 9.5, "Z", mats["spk_basket"], g, segs=44)
    # Metallic cone dish
    make_cyl("PUI_AS03604_Cone", spk_x, spk_y, spk_z0 + 17.5, 14.5, 1.2, "Z", mats["spk_cone"], g, segs=40)
    # Full collision envelope proxy for exact BVH audit (Ø36.0 x 18.0 mm cylinder)
    audit["Speaker_PUI36"] = spk_main

    # Subtle translucent cyan acoustic bulkhead partition separating speaker from PCB (X = -9.0, Y = +9.2..+45.5)
    make_box("Acoustic_Bulkhead_L", -9.2, 27.5, 14.5, 1.2, 36.2, 21.0, mats["bulkhead"], g)
    make_box("Acoustic_Bulkhead_F", 10.0, 9.2, 13.5, 38.0, 1.2, 19.0, mats["bulkhead"], g)

    return g, audit


def build_layer3_top_shell_and_switches(mats, parent, ghost_mode=True):
    """
    Layer 3: CNC 6061 Aluminum Top Shell (Unified 75 x 88 x 22.5/29.0 mm) +
    1.5 mm FR-4 Switch Plate + 3x Real Cherry/TTC MX Switches + XDA Keycaps!
    """
    g = bpy.data.objects.new("Layer3_TopShell_And_Switches", None)
    bpy.context.collection.objects.link(g)
    g.parent = parent
    audit = {}

    shell_mat = mats["ghost_alu"] if ghost_mode else mats["solid_alu"]
    cap_mat = mats["ghost_cap"] if ghost_mode else mats["pbt"]

    x0, x1 = -W_SHARED / 2, W_SHARED / 2
    y0, y1 = -PAD_D, TERM_D

    # 1. Lower Unified CNC Aluminum Chassis (75.0 x 88.0 mm, Z = 5.80 -> 22.50 mm, hollowed inside!)
    outer_pts = rounded_rect_2d(x0, x1, y0, y1, 5.5, 5.5, 5.5, 5.5, seg=10)
    inner_pts = rounded_rect_2d(x0 + 2.2, x1 - 2.2, y0 + 2.2, y1 - 2.2, 3.8, 3.8, 3.8, 3.8, seg=10)
    shell_walls = build_hollow_wall_ring("Shell_Alu_PerimeterWalls", outer_pts, inner_pts, Z_DIFF_TOP, DECK_H, shell_mat, g)

    # Top deck roof (Z = 20.8 -> 22.5 mm) with cutout for 58.0 x 20.4 mm key well & 60.0 x 40.0 mm crown!
    deck_slab = build_lofted_slab(
        "Shell_Alu_TopDeck",
        [
            (x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, 5.4, 5.4, 5.4, 5.4, DECK_H - 1.6),
            (x0 + 0.4, x1 - 0.4, y0 + 0.4, y1 - 0.4, 5.1, 5.1, 5.1, 5.1, DECK_H),
        ],
        shell_mat, parent=g, seg=10, smooth_angle_deg=None,
    )
    well_cut = make_box("Cutter_KeyWell", 0.0, WELL_Y_CENTER, DECK_H - 0.6, WELL_W, WELL_D, 4.0, None)
    apply_boolean_diff(deck_slab, well_cut)
    crown_open = make_box("Cutter_CrownOpen", 0.0, 0.5 * (CROWN_Y0 + CROWN_Y1) - 1.0, DECK_H - 0.6,
                          CROWN_W - 4.0, (CROWN_Y1 - CROWN_Y0) - 2.0, 4.0, None)
    apply_boolean_diff(deck_slab, crown_open)
    es = deck_slab.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.split_angle = math.radians(34.0)

    # 2. Rear Acoustic Crown (60.0 x 40.0 mm, Y in [+8.0, +48.0], Z = 22.50 -> 29.00 mm, hollow!)
    cx0, cx1 = -CROWN_W / 2, CROWN_W / 2
    c_out = rounded_rect_2d(cx0, cx1, CROWN_Y0, CROWN_Y1, 1.8, 1.8, 4.2, 4.2, seg=8)
    c_in = rounded_rect_2d(cx0 + 2.0, cx1 - 2.0, CROWN_Y0 + 2.0, CROWN_Y1 - 2.0, 1.0, 1.0, 2.8, 2.8, seg=8)
    build_hollow_wall_ring("Shell_Crown_Walls", c_out, c_in, DECK_H, CROWN_H - 1.8, shell_mat, g)
    build_lofted_slab(
        "Shell_Crown_Roof",
        [
            (cx0, cx1, CROWN_Y0, CROWN_Y1, 1.8, 1.8, 4.2, 4.2, CROWN_H - 1.8),
            (cx0 + 0.5, cx1 - 0.5, CROWN_Y0 + 0.4, CROWN_Y1 - 0.5, 1.5, 1.5, 3.8, 3.8, CROWN_H),
        ],
        shell_mat, parent=g, seg=8,
    )

    # 3. 1.5 mm Matte-Black FR-4 Switch Plate (Z = 9.50 -> 11.00 mm, exact 5.0 mm above PCB top!)
    plate = make_box("SwitchPlate_FR4_1p5mm", 0.0, WELL_Y_CENTER, 0.5 * (Z_PLATE_BOT + Z_PLATE_TOP),
                     62.0, 20.0, 1.50, mats["plate_fr4"], g)
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        sc = make_box(f"Cutter_SwPlate_{idx}", kx, WELL_Y_CENTER, 10.25, 14.0, 14.0, 3.0, None)
        apply_boolean_diff(plate, sc)
    audit["Switch_Plate"] = plate

    # 4. 3x Real Cherry/TTC MX Switches (14x14 mm: 5.0 mm below plate + 6.6 mm upper housing + 3.6 mm cross stem)
    #    + XDA Keycaps at TRUE physical datasheet Z (Z_top = 22.95 mm, demonstrating the exact +0.45 mm proud height!)
    for idx, kx in enumerate((-KEY_PITCH, 0.0, +KEY_PITCH)):
        # Bottom housing below plate (Z = 6.00 -> 11.00 mm = 5.00 mm)
        sw_bot = make_box(f"MX_BottomHousing_{idx}", kx, WELL_Y_CENTER, Z_PCB_TOP + 2.50,
                          13.9, 13.9, 5.00, mats["sw_bottom"], g, bevel=0.15)
        # Upper clear PC housing above plate (Z = 11.00 -> 17.60 mm = 6.60 mm)
        sw_top = make_box(f"MX_UpperHousing_{idx}", kx, WELL_Y_CENTER, Z_PLATE_TOP + 3.30,
                          13.2, 13.2, 6.60, mats["sw_housing"], g, bevel=0.35)
        # Cyan cruciform MX cross stem (Z = 17.60 -> 21.20 mm = 3.60 mm; total 15.20 mm above PCB top!)
        make_box(f"MX_StemBarX_{idx}", kx, WELL_Y_CENTER, Z_PLATE_TOP + 6.60 + 1.80,
                 4.10, 1.25, 3.60, mats["sw_stem"], g)
        make_box(f"MX_StemBarY_{idx}", kx, WELL_Y_CENTER, Z_PLATE_TOP + 6.60 + 1.80,
                 1.25, 4.10, 3.60, mats["sw_stem"], g)
        audit[f"MX_Switch_{idx}"] = sw_bot

        # XDA PBT Keycap (8.20 mm tall, roof 1.75 mm above 21.20 mm stem -> Z = 14.75 -> 22.95 mm!)
        cap = build_lofted_slab(
            f"XDA_Keycap_{idx}",
            [
                (kx - 9.0, kx + 9.0, WELL_Y_CENTER - 9.0, WELL_Y_CENTER + 9.0, 1.4, 1.4, 1.4, 1.4, 14.75),
                (kx - 7.3, kx + 7.3, WELL_Y_CENTER - 7.3, WELL_Y_CENTER + 7.3, 2.0, 2.0, 2.0, 2.0, 22.95),
            ],
            cap_mat, parent=g, seg=6,
        )
        audit[f"Keycap_{idx}"] = cap

    return g, audit


def build_layer2_hinges_and_fpc(mats, parent):
    """
    Layer 2: 2x Southco ST-4A-8S-33 Friction Hinges (9.5 x 9.5 x 7.0 mm L/R bosses + Ø4.0 mm steel shafts)
    + Copper-Orange Dynamic 20-pin 10.5 mm FPC C-Loop (R = 3.0 mm) through the 32.0 mm hollow center clutch!
    """
    g = bpy.data.objects.new("Layer2_Hinges_And_FPC", None)
    bpy.context.collection.objects.link(g)
    g.parent = parent
    audit = {}

    # 1. 2x Southco ST-4A-8S-33 (Remediated axis Y = +5.25, Z = 23.25 -> Z in [18.50, 28.00], 1.0 mm below 29.0 roof!)
    # Outer housing boss: X in [±21.5, ±28.5] (7.0 mm axial length, 9.5 x 9.5 mm cross section)
    # Protruding Ø4.0 mm steel shaft into lid knuckle: X in [±16.5, ±21.5] (5.0 mm shaft engagement)
    for sgn, tag in ((-1, "L"), (1, "R")):
        boss = make_box(
            f"Southco_ST4A_Boss_{tag}",
            sgn * 25.0, HINGE_Y, HINGE_Z,
            7.0, 9.5, 9.5, mats["hinge_gold"], g, bevel=0.35,
        )
        shaft = make_cyl(
            f"Southco_ST4A_Shaft_{tag}",
            sgn * 19.2, HINGE_Y, HINGE_Z,
            2.0, 5.6, "X", mats["hinge_steel"], g, segs=32,
        )
        audit[f"Hinge_Boss_{tag}"] = boss
        audit[f"Hinge_Shaft_{tag}"] = shaft

    # 2. Copper-Orange Dynamic 20-pin 0.5 mm (10.5 mm wide x 0.18 mm visible thickness) FPC C-Loop (R = 3.0 mm!)
    # Routes from Motherboard Hirose FH12-20S (Y = 4.0, Z = 7.0) straight up through hollow center clutch
    # (R = 3.0 mm C-loop centered at Y = 5.5, Z = 21.5) into the Lid Interposer FH12-20S (open at 110 deg!)
    path_yz = []
    # Vertical exit from base FH12-20S (Y = 4.0, Z = 7.2 -> 18.5)
    for i in range(8):
        t = i / 7.0
        path_yz.append((4.0 - 0.5 * math.sin(t * math.pi * 0.5), 7.2 + t * 11.3))
    # Smooth C-loop arc around hollow clutch (center Y = 6.5, Z = 21.5, R = 3.0 mm, sweeping 180 deg -> +70 deg)
    arc_cy, arc_cz, arc_r = 6.5, 21.5, 3.0
    for i in range(1, 22):
        ang = math.radians(180.0 - i * (165.0 / 21.0))  # 180 deg (front) -> 15 deg (rear-up into open lid)
        path_yz.append((arc_cy + arc_r * math.cos(ang), arc_cz + arc_r * math.sin(ang)))
    # Straight strain-relief run into open 110 deg Lid Interposer FH12-20S (local y_l = 4.5, z_l = -0.7)
    # Compute exact world YZ of Lid Interposer FH12-20S at 110 deg open (Rx = 70 deg):
    rx = math.radians(180.0 - LID_OPEN_DEG)
    for yl in (0.5, 2.5, 5.0):
        zl = -0.70
        wy = LID_PIVOT_Y + yl * math.cos(rx) - zl * math.sin(rx)
        wz = LID_PIVOT_Z + yl * math.sin(rx) + zl * math.cos(rx)
        path_yz.append((wy, wz))

    # Build ribbon mesh (10.5 mm wide in X, 0.28 mm thick for crisp render visibility)
    bm = bmesh.new()
    half_w = 5.25
    half_t = 0.14
    rings = []
    for idx, (py, pz) in enumerate(path_yz):
        if idx == 0:
            dy, dz = path_yz[1][0] - py, path_yz[1][1] - pz
        elif idx == len(path_yz) - 1:
            dy, dz = py - path_yz[idx - 1][0], pz - path_yz[idx - 1][1]
        else:
            dy, dz = path_yz[idx + 1][0] - path_yz[idx - 1][0], path_yz[idx + 1][1] - path_yz[idx - 1][1]
        ln = max(1e-6, math.hypot(dy, dz))
        ny, nz = -dz / ln, dy / ln
        v0 = bm.verts.new((mm(-half_w), mm(py - ny * half_t), mm(pz - nz * half_t)))
        v1 = bm.verts.new((mm(+half_w), mm(py - ny * half_t), mm(pz - nz * half_t)))
        v2 = bm.verts.new((mm(+half_w), mm(py + ny * half_t), mm(pz + nz * half_t)))
        v3 = bm.verts.new((mm(-half_w), mm(py + ny * half_t), mm(pz + nz * half_t)))
        rings.append((v0, v1, v2, v3))

    for ri in range(len(rings) - 1):
        a, b = rings[ri], rings[ri + 1]
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((a[k], a[nk], b[nk], b[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fpc_obj = create_mesh_obj("Dynamic_FPC_20pin_CLoop", bm, mats["fpc_copper"], parent=g, smooth_angle_deg=45.0)
    audit["Dynamic_FPC"] = fpc_obj

    return g, audit


def build_layer1_lid(mats, parent, ghost_mode=True):
    """
    Layer 1: 60.0 x 45.5 x 6.50 mm Razor-Bezel CNC Aluminum Lid +
    BOE B024JMV-N50-6DP0 2.41" AMOLED (51.56 x 38.72 x 0.90 mm) +
    Lid Interposer PCB (44 x 10 x 0.80 mm) + Hirose FH35C-45S + Hirose FH12-20S!
    """
    g = bpy.data.objects.new("Layer1_Lid_And_AMOLED", None)
    bpy.context.collection.objects.link(g)
    g.parent = parent
    g.location = Vector((0.0, mm(LID_PIVOT_Y), mm(LID_PIVOT_Z)))
    g.rotation_euler = Euler((math.radians(180.0 - LID_OPEN_DEG), 0.0, 0.0), "XYZ")
    audit = {}

    shell_mat = mats["ghost_alu"] if ghost_mode else mats["solid_alu"]
    lx0, lx1 = -LID_W / 2, LID_W / 2
    ly0, ly1 = LID_Y_MIN_LOCAL, LID_Y_MAX_LOCAL

    # 1. Ghosted / Solid CNC Lid Shell (hollowed with 1.2 mm side walls & 1.45 mm backplate!)
    l_out = rounded_rect_2d(lx0, lx1, ly0, ly1, 1.8, 1.8, 4.5, 4.5, seg=8)
    l_in = rounded_rect_2d(lx0 + 1.2, lx1 - 1.2, ly0 + 1.2, ly1 - 1.2, 1.0, 1.0, 3.4, 3.4, seg=8)
    build_hollow_wall_ring("Lid_Alu_Walls", l_out, l_in, LID_Z_BACK + 1.45, LID_Z_FRONT - 0.15, shell_mat, g)
    build_lofted_slab(
        "Lid_Alu_Backplate",
        [
            (lx0 + 0.4, lx1 - 0.4, ly0 + 0.4, ly1 - 0.4, 1.5, 1.5, 4.0, 4.0, LID_Z_BACK),
            (lx0, lx1, ly0, ly1, 1.8, 1.8, 4.5, 4.5, LID_Z_BACK + 1.45),
        ],
        shell_mat, parent=g, seg=8,
    )

    # 2. BOE B024JMV-N50-6DP0 Bare AMOLED Glass (51.56 x 38.72 x 0.90 mm, Z_l = +1.40 -> +2.30)
    amoled_glass = make_box(
        "BOE_B024JMV_AMOLED_Glass",
        0.0, AMOLED_Y_CENTER_LOCAL - 0.25, 1.85,
        AMOLED_GLASS_W, AMOLED_GLASS_H, AMOLED_GLASS_T,
        mats["amoled_back"], g,
    )
    audit["AMOLED_Glass"] = amoled_glass

    # Active 48.96 x 36.72 mm Emissive AMOLED Face (Z_l = +2.34 mm)
    bm_sc = bmesh.new()
    aw, ah = AMOLED_ACTIVE_W, AMOLED_ACTIVE_H
    z_sc = 2.35
    v0 = bm_sc.verts.new((mm(-aw / 2), mm(AMOLED_Y_CENTER_LOCAL - ah / 2), mm(z_sc)))
    v1 = bm_sc.verts.new((mm(+aw / 2), mm(AMOLED_Y_CENTER_LOCAL - ah / 2), mm(z_sc)))
    v2 = bm_sc.verts.new((mm(+aw / 2), mm(AMOLED_Y_CENTER_LOCAL + ah / 2), mm(z_sc)))
    v3 = bm_sc.verts.new((mm(-aw / 2), mm(AMOLED_Y_CENTER_LOCAL + ah / 2), mm(z_sc)))
    f_sc = bm_sc.faces.new((v0, v1, v2, v3))
    uv_sc = bm_sc.loops.layers.uv.new("UVMap")
    for loop, uv_co in zip(f_sc.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_sc].uv = uv_co
    create_mesh_obj("BOE_B024JMV_ActiveUI", bm_sc, mats["amoled_screen"], parent=g, smooth_angle_deg=None)

    # 3. Lid Interposer PCB (trimmed to 38.0 x 11.0 x 0.80 mm to clear L/R Southco ST-4A bosses by +2.50 mm!)
    interposer = make_box("Lid_Interposer_PCB_38x11", 0.0, 7.7, 0.70, 38.0, 11.0, 0.80, mats["pcb_green"], g)
    audit["Lid_Interposer"] = interposer

    # 4. Hirose FH35C-45S-0.3SHW(50) (15.7 x 3.5 x 0.90 mm on rear face of interposer: Y_l in [8.85, 12.35])
    fh35 = make_box("Hirose_FH35C_45S", 0.0, 10.6, -0.15, 15.7, 3.5, 0.90, mats["zif_ivory"], g)
    make_box("Hirose_FH35C_Lock", 0.0, 11.9, -0.35, 14.8, 0.9, 0.50, mats["zif_lock"], g)
    audit["FH35C_45S"] = fh35

    # Stock static 45-pin panel FPC folding statically from bottom glass chin (+1.93) onto FH35C-45S
    make_box("Static_45pin_PanelFPC", 0.0, 11.2, 0.95, 14.0, 4.2, 0.16, mats["fpc_copper"], g)

    # 5. Hirose FH12-20S 20-pin 0.5 mm ZIF (12.6 x 5.6 x 2.00 mm on rear face: Y_l in [2.60, 8.20], +0.65 mm clear of FH35C!)
    fh12_lid = make_box("Hirose_FH12_20S_Lid", 0.0, 5.4, -0.70, 12.6, 5.6, 2.00, mats["zif_ivory"], g, bevel=0.08)
    make_box("Hirose_FH12_20S_LidLock", 0.0, 3.0, -1.35, 11.4, 1.2, 0.70, mats["zif_lock"], g)
    audit["FH12_Lid"] = fh12_lid

    return g, audit


# ---------------------------------------------------------------------------
# Programmatic 3D BVHTree Collision & Detachable Feasibility Audit
# ---------------------------------------------------------------------------
def run_bvh_and_analytical_audit(all_audit_objs: dict):
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    trees = {}
    bboxes_mm = {}
    for key, obj in all_audit_objs.items():
        if obj is None:
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        mesh = eval_obj.to_mesh()
        mw = eval_obj.matrix_world
        verts = [mw @ v.co for v in mesh.vertices]
        polys = [tuple(p.vertices) for p in mesh.polygons]
        # Triangulate quads/ngons for exact BVHTree
        tris = []
        for p in polys:
            for i in range(1, len(p) - 1):
                tris.append((p[0], p[i], p[i + 1]))
        trees[key] = BVHTree.FromPolygons(verts, tris)
        xs = [v.x * 1000.0 for v in verts]
        ys = [v.y * 1000.0 for v in verts]
        zs = [v.z * 1000.0 for v in verts]
        bboxes_mm[key] = {
            "x": [round(min(xs), 2), round(max(xs), 2)],
            "y": [round(min(ys), 2), round(max(ys), 2)],
            "z": [round(min(zs), 2), round(max(zs), 2)],
        }
        eval_obj.to_mesh_clear()

    # Check pairwise BVHTree overlaps across all internal components (excluding intentional PCB contact)
    intentional_touch = {
        ("Main_PCB", "Kailh_0"), ("Main_PCB", "Kailh_1"), ("Main_PCB", "Kailh_2"),
        ("Main_PCB", "MX_Switch_0"), ("Main_PCB", "MX_Switch_1"), ("Main_PCB", "MX_Switch_2"),
        ("Main_PCB", "LED_0"), ("Main_PCB", "LED_1"), ("Main_PCB", "LED_2"),
        ("Main_PCB", "LED_3"), ("Main_PCB", "LED_4"), ("Main_PCB", "LED_5"),
        ("Switch_Plate", "MX_Switch_0"), ("Switch_Plate", "MX_Switch_1"), ("Switch_Plate", "MX_Switch_2"),
        ("Lid_Interposer", "FH35C_45S"), ("Lid_Interposer", "FH12_Lid"),
        ("FH12_Base", "Dynamic_FPC"), ("FH12_Lid", "Dynamic_FPC"),
        ("Hinge_Boss_L", "Hinge_Shaft_L"), ("Hinge_Boss_R", "Hinge_Shaft_R"),
    }
    # All SMD components sitting flush on Main_PCB Z_PCB_TOP touch Main_PCB by 0.00 mm
    smd_on_main = {
        "ESP32_S3", "RF_Keepout", "USB2514B", "CP2102N", "MAX98357A", "Cap_470uF", "JST_Speaker",
        "LM27762", "TPS562201", "Inductor_4x4", "TPS2553_P1", "TPS2553_Aud", "TPS7A2033",
        "SN74LV1T34", "USBLC6_Host", "USBLC6_P1", "USBLC6_Aux", "USBC_Host", "USBC_HubP1", "FH12_Base",
    }

    keys = sorted(trees.keys())
    unexpected_overlaps = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            if (a, b) in intentional_touch or (b, a) in intentional_touch:
                continue
            if (a == "Main_PCB" and b in smd_on_main) or (b == "Main_PCB" and a in smd_on_main):
                continue
            ov = trees[a].overlap(trees[b])
            if ov:
                unexpected_overlaps.append({"pair": [a, b], "tri_hits": len(ov)})

    # Exact engineering clearance & stackup calculations (Unified vs Detachable)
    # 1. Lid 6.50 mm Z stackup
    lid_stack = {
        "outer_thickness_mm": 6.50,
        "gasket_recess_mm": 0.10,
        "cover_glass_mm": 0.70,
        "oca_tape_mm": 0.15,
        "amoled_glass_mm": 0.90,
        "poron_pad_mm": 0.30,
        "interposer_pcb_mm": 0.80,
        "fh12_20s_zif_mm": 2.00,
        "kapton_insulator_mm": 0.10,
        "remaining_alu_backwall_mm": round(6.50 - (0.10 + 0.70 + 0.15 + 0.90 + 0.30 + 0.80 + 2.00 + 0.10), 2),
        "remaining_alu_w_fh34srj_1mm_zif": round(6.50 - (0.10 + 0.70 + 0.15 + 0.90 + 0.30 + 0.80 + 1.00 + 0.10), 2),
        "verdict": "TIGHT",
    }

    # 2. Southco ST-4A-8S-33 (9.5 x 9.5 x 7.0 mm) check: Original mockup pivot vs Remediated axis
    hinge_audit = {
        "mockup_pivot_yz_mm": [3.50, 25.75],
        "mockup_boss_z_span_mm": [25.75 - 4.75, 25.75 + 4.75],
        "mockup_roof_overshoot_mm": round((25.75 + 4.75) - 29.00, 2),       # +1.50 mm FAIL
        "mockup_pad_seam_overshoot_mm": round(0.0 - (3.50 - 4.75), 2),     # +1.25 mm FAIL
        "remediated_axis_yz_mm": [HINGE_Y, HINGE_Z],
        "remediated_boss_z_span_mm": [HINGE_Z - 4.75, HINGE_Z + 4.75],     # [18.50, 28.00]
        "remediated_roof_margin_mm": round(29.00 - (HINGE_Z + 4.75), 2),   # +1.00 mm PASS
        "remediated_front_wall_to_y0_mm": round(HINGE_Y - 4.75, 2),        # +0.50 mm (FAIL detachable, OK unified)
        "lid_knuckle_radial_wall_mm": round((6.50 - 4.00) / 2.0, 2),       # 1.25 mm around Ø4.0 mm shaft (TIGHT)
        "hollow_center_fpc_span_mm": 32.00,                                # X in [-16, +16] vs 10.5 mm ribbon (+21.5 mm)
        "fpc_cloop_radius_mm": 3.00,                                       # >= 2.5 mm RA Cu floor; < 4.0 mm Premo-Flex
        "fpc_total_length_mm": 41.5,                                       # <= 60 mm 40 MHz QSPI limit
    }

    # 3. MX Switch-to-Base Z Stackup (Desk 0.0 -> Deck 22.50 mm)
    mx_unpocketed = 0.80 + 3.00 + 0.50 + 1.85 + 1.60 + 15.20 + 1.75        # 24.70 mm
    mx_pocketed = 0.80 + 1.50 + 0.25 + 1.85 + 1.60 + 15.20 + 1.75          # 22.95 mm
    mx_audit = {
        "deck_height_mm": DECK_H,
        "unpocketed_3mm_brass_cap_top_mm": round(mx_unpocketed, 2),
        "unpocketed_lid_clearance_mm": round(DECK_H - mx_unpocketed, 2),   # -2.20 mm COLLISION
        "pocketed_1p5mm_brass_cap_top_mm": round(mx_pocketed, 2),
        "pocketed_lid_clearance_mm": round(DECK_H - mx_pocketed, 2),       # -0.45 mm COLLISION
        "recommended_base_height_mm": 25.00,                               # +2.50 mm -> 31.50 mm closed
        "verdict_at_22p5mm": "FAIL (-2.20 mm unpocketed / -0.45 mm pocketed)",
    }

    # 4. Speaker & Passive Radiator Audit inside Rear Crown (29.0 mm outer -> 23.20 mm internal Z above 3.80 brass)
    speaker_audit = {
        "crown_internal_z_mm": 23.20,
        "crown_internal_y_mm": 36.00,
        "dma45_4_required_z_mm": 32.60,
        "dma45_4_margin_mm": round(23.20 - 32.60, 2),                      # -9.40 mm IMPOSSIBLE
        "pui_as03604_z_required_mm": 21.00,
        "pui_as03604_z_margin_mm": round(23.20 - 21.00, 2),                # +2.20 mm PASS
        "pui_as03604_to_hinge_boss_mm": round(math.hypot(21.5 - 10.0, 10.0 - 27.5) - 18.0, 2),  # +2.94 mm
        "pui_as03604_to_fpc_cloop_mm": round(math.hypot(5.25 - 10.0, 9.0 - 27.5) - 18.0, 2),    # +1.10 mm
        "pui_as03604_to_rear_wall_mm": round(46.0 - (27.5 + 18.0), 2),     # +0.50 mm TIGHT
        "apr050so_r_minor_axis_vs_crown_y_mm": round(36.0 - 37.0, 2),      # -1.00 mm FAIL
        "apr050so_r_stacked_z_margin_mm": round(23.20 - (18.0 + 3.35 + 4.0), 2),  # -2.15 mm FAIL
        "net_sealed_volume_cm3_est": 22.0,                                 # vs 150 cm3 spec target
    }

    # 5. PCB Area Utilization: Unified vs Detachable OwO Pad
    unified_pcb_area = 69.0 * 45.5 + 24.0 * 36.5  # 4,015.5 mm2
    unified_courtyard = 1980.0                    # All Terminal ICs + 3x MX + 2x USB-C + passives + RF keepout
    detach_term_gross = 70.6 * 43.6               # 3,078.2 mm2 inside 48 mm Terminal
    detach_term_speaker_blk = 1600.0              # 40 x 40 mm sealed Ø36 mm speaker + walls
    detach_term_avail = detach_term_gross - detach_term_speaker_blk  # 1,478.2 mm2 fragmented
    detach_term_req_courtyard = 1728.0            # ESP32+RF(585)+2xUSBC(170)+FH12(126)+Hub(121)+UART(81)+Amp/Cap(110)+Pwr(430)+Pogo829(105)
    detach_pad_avail = 1532.0                     # 70x35 mm minus 3x MX switch wells
    detach_pad_req = 380.0                        # RP2040+Flash+TPS2116+TS3USB221A+LDO+ESD+LEDs+USBC+399

    detachable_audit = {
        "pad_depth_mm": 40.0,
        "pad_rear_bay_behind_well_internal_mm": 8.4,
        "pad_usbc_depth_mm": 7.30,
        "pad_usbc_to_well_margin_mm": round(10.4 - 7.30, 2),               # +3.10 mm (1.6 mm to pads)
        "pad_pcb_utilization_pct": round(100.0 * detach_pad_req / detach_pad_avail, 1),
        "pogo_mated_depth_mm": 11.4,                                       # Mill-Max 829 (8.6) + 399 (2.8)
        "terminal_48mm_avail_pcb_mm2": round(detach_term_avail, 1),
        "terminal_48mm_req_courtyard_mm2": round(detach_term_req_courtyard, 1),
        "terminal_48mm_courtyard_density_pct": round(100.0 * detach_term_req_courtyard / detach_term_avail, 1),
        "terminal_48mm_hinge_front_wall_mm": 0.50,                         # FAIL press-fit reaming!
        "unified_pcb_area_mm2": round(unified_pcb_area, 1),
        "unified_courtyard_density_pct": round(100.0 * unified_courtyard / unified_pcb_area, 1),
        "verdict_unified": "TIGHT (PASS with +2.5 mm base height & shifted ST-4A pivot)",
        "verdict_detachable": "FAIL (IMPOSSIBLE inside 40+48x29 mm; needs 46+62x31.5 mm)",
    }

    report = {
        "bvh_mesh_count": len(trees),
        "bvh_unexpected_overlaps": unexpected_overlaps,
        "bboxes_mm": bboxes_mm,
        "lid_stack": lid_stack,
        "hinge_audit": hinge_audit,
        "mx_audit": mx_audit,
        "speaker_audit": speaker_audit,
        "detachable_audit": detachable_audit,
    }
    audit_path = os.path.join(TMP_DIR, "bvh_audit.json")
    with open(audit_path, "w") as f:
        json.dump(report, f, indent=2)

    print("\n================ v01 3D BVH & FEASIBILITY AUDIT ================")
    print(f"BVH meshes audited: {len(trees)} | Unexpected overlaps: {len(unexpected_overlaps)}")
    for ov in unexpected_overlaps:
        print(f"  OVERLAP: {ov['pair']} ({ov['tri_hits']} tri hits)")
    print(f"Lid 6.5 mm backwall remaining: {lid_stack['remaining_alu_backwall_mm']} mm (FH12-20S) / {lid_stack['remaining_alu_w_fh34srj_1mm_zif']} mm (FH34SRJ)")
    print(f"Hinge ST-4A mockup roof overshoot: +{hinge_audit['mockup_roof_overshoot_mm']} mm | Remediated roof margin: +{hinge_audit['remediated_roof_margin_mm']} mm")
    print(f"MX Keycap Z (22.50 mm deck): unpocketed {mx_audit['unpocketed_3mm_brass_cap_top_mm']} mm ({mx_audit['unpocketed_lid_clearance_mm']:+.2f}) | pocketed {mx_audit['pocketed_1p5mm_brass_cap_top_mm']} mm ({mx_audit['pocketed_lid_clearance_mm']:+.2f})")
    print(f"Speaker: DMA45-4 {speaker_audit['dma45_4_margin_mm']:+.2f} mm | PUI AS03604 Z {speaker_audit['pui_as03604_z_margin_mm']:+.2f} mm | APR050SO Y {speaker_audit['apr050so_r_minor_axis_vs_crown_y_mm']:+.2f} mm")
    print(f"Unified PCB density: {detachable_audit['unified_courtyard_density_pct']}% | Detachable 48 mm Term PCB density: {detachable_audit['terminal_48mm_courtyard_density_pct']}% (OVERFLOW!)")
    print(f"Audit JSON written to: {audit_path}")
    print("================================================================\n")
    return report


# ---------------------------------------------------------------------------
# Studio Lighting & Camera
# ---------------------------------------------------------------------------
def build_studio(mats):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=mm(2400.0))
    desk = create_mesh_obj("Studio_Desk", bm, mats["desk"], parent=None, smooth_angle_deg=None)

    def add_light(name, loc, target, sx, sy, energy, color, spread=75.0):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = mm(sx)
        ld.size_y = mm(sy)
        ld.energy = energy
        ld.color = color
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spread)
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector((mm(loc[0]), mm(loc[1]), mm(loc[2])))
        lo.rotation_euler = (Vector((mm(target[0]), mm(target[1]), mm(target[2]))) - lo.location).to_track_quat("-Z", "Y").to_euler()
        return lo

    lights = {
        "key": add_light("Key_Left", (-360, -240, 380), (0, 0, 35), 320, 220, 2.8, (0.98, 0.99, 1.00), 75.0),
        "fill": add_light("Fill_Right", (380, -140, 260), (0, 5, 35), 320, 200, 1.7, (0.90, 0.95, 1.00), 82.0),
        "rim": add_light("Rim_Back", (40, 320, 340), (0, 10, 40), 360, 100, 2.6, (0.96, 0.98, 1.00), 60.0),
        "top": add_light("Top_Fill", (-60, 20, 480), (0, 0, 30), 280, 260, 1.2, (1.00, 0.99, 0.97), 85.0),
    }
    return desk, lights


def setup_camera(cam, loc_mm, target_mm, lens_mm=58.0, fstop=22.0):
    cam.location = Vector((mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2])))
    target = Vector((mm(target_mm[0]), mm(target_mm[1]), mm(target_mm[2])))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens_mm
    cam.data.sensor_width = 36.0
    cam.data.clip_start = mm(2.0)
    cam.data.clip_end = mm(6000.0)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = direction.length
    cam.data.dof.aperture_fstop = fstop


# ---------------------------------------------------------------------------
# Main Pipeline (Render 1: X-Ray Cutaway + BVH Audit | Render 2: Exploded Stackup)
# ---------------------------------------------------------------------------
def main():
    reset_scene()
    amoled_png = generate_amoled_texture(os.path.join(TMP_DIR, "amoled_v01_xray.png"))
    mats = build_materials(amoled_png)
    desk, lights = build_studio(mats)

    cam_data = bpy.data.cameras.new("FeasibilityCam")
    cam = bpy.data.objects.new("FeasibilityCam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    # -----------------------------------------------------------------------
    # VIEW 1: 01-xray-internals.png (Ghosted Translucent Shell X-Ray Cutaway)
    # -----------------------------------------------------------------------
    root_xray = bpy.data.objects.new("v01_XRay_Root", None)
    bpy.context.collection.objects.link(root_xray)

    l5 = build_layer5_base(mats, root_xray)
    l4, audit4 = build_layer4_motherboard_and_audio(mats, root_xray)
    l3, audit3 = build_layer3_top_shell_and_switches(mats, root_xray, ghost_mode=True)
    l2, audit2 = build_layer2_hinges_and_fpc(mats, root_xray)
    l1, audit1 = build_layer1_lid(mats, root_xray, ghost_mode=True)

    all_audit = {}
    all_audit.update(audit4)
    all_audit.update(audit3)
    all_audit.update(audit2)
    all_audit.update(audit1)
    run_bvh_and_analytical_audit(all_audit)

    # Isometric 3/4 X-Ray angle (elevated left-front) framing FULL lid + base with generous headroom,
    # showing keys/Kailh sockets, ESP32-S3 + red RF keepout, USB-C/Hub wing, PUI speaker in rear crown,
    # L/R Southco ST-4A gold hinges, copper FPC C-loop, and trimmed 38x11 Lid Interposer!
    setup_camera(
        cam,
        loc_mm=(-202.0, -212.0, 186.0),
        target_mm=(0.0, 4.0, 29.0),
        lens_mm=60.0,
        fstop=22.0,
    )
    scene = bpy.context.scene
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP_DIR, "v01_xray_internals.blend"))
    scene.render.filepath = os.path.join(OUT_DIR, "01-xray-internals.png")
    bpy.ops.render.render(write_still=True)

    # -----------------------------------------------------------------------
    # VIEW 2: 02-exploded-stackup.png (Crisp 5-Layer Vertical Exploded Assembly)
    # -----------------------------------------------------------------------
    for obj in list(bpy.data.objects):
        if obj not in (cam, desk) and obj.type != "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    root_exp = bpy.data.objects.new("v01_Exploded_Root", None)
    bpy.context.collection.objects.link(root_exp)

    e5 = build_layer5_base(mats, root_exp)
    e4, _ = build_layer4_motherboard_and_audio(mats, root_exp)
    e3, _ = build_layer3_top_shell_and_switches(mats, root_exp, ghost_mode=True)
    e2, _ = build_layer2_hinges_and_fpc(mats, root_exp)
    e1, _ = build_layer1_lid(mats, root_exp, ghost_mode=True)

    # In Exploded view, give the 3 XDA keycaps solid matte-black PBT & lift them +8 mm above MX stems
    # so the cyan MX stems, FR-4 switch plate, and PBT keycaps read like an iFixit CAD teardown!
    for idx in range(3):
        cap_obj = bpy.data.objects.get(f"XDA_Keycap_{idx}")
        if cap_obj is not None:
            cap_obj.data.materials.clear()
            cap_obj.data.materials.append(mats["pbt"])
            cap_obj.location.z += mm(7.0)

    # In Exploded view, also gently separate the Lid Interposer PCB + Lid Backplate behind the AMOLED
    # so the 38x11 mm green Lid Interposer + FH35C-45S + FH12-20S are clearly visible inside Layer 1!
    for lname, dz_local in (
        ("Lid_Alu_Backplate", -11.0),
        ("Lid_Alu_Walls", -11.0),
        ("Lid_Interposer_PCB_38x11", -5.5),
        ("Hirose_FH35C_45S", -5.5),
        ("Hirose_FH35C_Lock", -5.5),
        ("Hirose_FH12_20S_Lid", -5.5),
        ("Hirose_FH12_20S_LidLock", -5.5),
        ("Static_45pin_PanelFPC", -3.0),
    ):
        o = bpy.data.objects.get(lname)
        if o is not None:
            o.location.z += mm(dz_local)

    # Compact, balanced vertical exploded offsets so ALL 5 layers (Silicone Feet -> Lid Top) fit 100% in frame!
    #   Layer 5 (Brass Base + Diffuser Rim + Feet): Z + 0.0 mm
    #   Layer 4 (Motherboard + All ICs + Speaker + Kailh Sockets): Z + 25.0 mm
    #   Layer 3 (Top CNC Shell + Switch Plate + 3x MX Switches/PBT Caps): Z + 58.0 mm
    #   Layer 2 (2x Southco ST-4A Hinges + Dynamic Copper FPC C-Loop): Z + 86.0 mm
    #   Layer 1 (Exploded CNC Lid + Lid Interposer PCB + 2.41" AMOLED): Z + 109.0 mm
    e5.location.z = mm(0.0)
    e4.location.z = mm(25.0)
    e3.location.z = mm(58.0)
    e2.location.z = mm(86.0)
    e1.location.z = mm(LID_PIVOT_Z + 107.0)
    e1.rotation_euler = Euler((math.radians(180.0 - 104.0), 0.0, 0.0), "XYZ")

    # 4 corner hairline vertical alignment guide rods connecting Layers 5 -> 3
    for gx, gy in ((-34.0, -36.0), (34.0, -36.0), (-34.0, 44.0), (34.0, 44.0)):
        make_cyl(f"GuideRod_{gx:+.0f}_{gy:+.0f}", gx, gy, 42.0, 0.20, 80.0, "Z", mats["guide_line"], root_exp, segs=8)
    # 2 hinge-axis alignment rods connecting Layer 3 -> Layer 2 -> Layer 1
    for gx in (-25.0, 25.0):
        make_cyl(f"HingeGuide_{gx:+.0f}", gx, HINGE_Y, 108.0, 0.22, 58.0, "Z", mats["guide_line"], root_exp, segs=8)

    # Re-aim lights cleanly at mid-height of the exploded stack (Z ~ 84 mm)
    lights["key"].location = Vector((mm(-420), mm(-310), mm(440)))
    lights["fill"].location = Vector((mm(440), mm(-190), mm(310)))
    lights["rim"].location = Vector((mm(60), mm(360), mm(400)))
    for lo in lights.values():
        lo.rotation_euler = (Vector((0.0, 0.0, mm(84.0))) - lo.location).to_track_quat("-Z", "Y").to_euler()

    setup_camera(
        cam,
        loc_mm=(-355.0, -405.0, 232.0),
        target_mm=(0.0, 4.0, 85.0),
        lens_mm=54.0,
        fstop=22.0,
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP_DIR, "v01_exploded_stackup.blend"))
    scene.render.filepath = os.path.join(OUT_DIR, "02-exploded-stackup.png")
    bpy.ops.render.render(write_still=True)

    print("ALL 2 FEASIBILITY RENDERS COMPLETE:", OUT_DIR)


if __name__ == "__main__":
    main()
