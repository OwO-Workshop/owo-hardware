"""Metal Cycles PBR studio materials and atomic BMesh primitives for OwO Terminal V3.

Each BOM component is constructed via CompositeMeshBuilder or BMesh helpers into ONE
clean, multi-material Blender mesh object whose object origin sits at its geometric
bounding center — avoiding loose child fragments and merged monoliths.
"""

import math
import os
import struct
import zlib

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from datums import MM

# 5x7 pixel bitmap font for the pure-#000000 2.41" AMOLED face texture
FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "c": ["00000", "00000", "01110", "10000", "10000", "10000", "01110"],
    "d": ["00001", "00001", "01111", "10001", "10001", "10001", "01111"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
    "l": ["01100", "00100", "00100", "00100", "00100", "00100", "01110"],
    "m": ["00000", "00000", "11010", "10101", "10101", "10101", "10001"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    "r": ["00000", "00000", "10110", "11001", "10000", "10000", "10000"],
    "u": ["00000", "00000", "10001", "10001", "10001", "10001", "01111"],
    "w": ["00000", "00000", "10001", "10101", "10101", "11011", "10001"],
    "y": ["00000", "00000", "10001", "10001", "01111", "00001", "01110"],
    "z": ["00000", "00000", "11111", "00010", "00100", "01000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def _write_png(filepath, width, height, pixels_rgb):
    def png_chunk(chunk_type, data):
        chunk = chunk_type + data
        crc = zlib.crc32(chunk) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk + struct.pack(">I", crc)

    raw = bytearray()
    stride = width * 3
    for row in range(height):
        raw.append(0)
        raw.extend(pixels_rgb[row * stride : (row + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", ihdr)
    png += png_chunk(b"IDAT", zlib.compress(bytes(raw), level=6))
    png += png_chunk(b"IEND", b"")

    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "wb") as handle:
        handle.write(png)


class _PixelCanvas:
    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.buf = bytearray(width * height * 3)

    def blend_px(self, x, y, col, alpha):
        if x < 0 or x >= self.w or y < 0 or y >= self.h or alpha <= 0.0:
            return
        idx = (y * self.w + x) * 3
        a = min(1.0, alpha)
        self.buf[idx] = min(255, int(self.buf[idx] * (1.0 - a) + col[0] * a))
        self.buf[idx + 1] = min(255, int(self.buf[idx + 1] * (1.0 - a) + col[1] * a))
        self.buf[idx + 2] = min(255, int(self.buf[idx + 2] * (1.0 - a) + col[2] * a))

    def add_px(self, x, y, col, strength):
        if x < 0 or x >= self.w or y < 0 or y >= self.h or strength <= 0.0:
            return
        idx = (y * self.w + x) * 3
        self.buf[idx] = min(255, int(self.buf[idx] + col[0] * strength))
        self.buf[idx + 1] = min(255, int(self.buf[idx + 1] + col[1] * strength))
        self.buf[idx + 2] = min(255, int(self.buf[idx + 2] + col[2] * strength))

    def fill_rect(self, x0, y0, x1, y1, col):
        x0, x1 = max(0, int(x0)), min(self.w, int(x1))
        y0, y1 = max(0, int(y0)), min(self.h, int(y1))
        for y in range(y0, y1):
            row = y * self.w * 3
            for x in range(x0, x1):
                i = row + x * 3
                self.buf[i] = col[0]
                self.buf[i + 1] = col[1]
                self.buf[i + 2] = col[2]

    def draw_ring(self, cx, cy, r, thick, col, glow_r=0.0):
        pad = int(r + thick + glow_r + 3)
        for y in range(max(0, int(cy) - pad), min(self.h, int(cy) + pad)):
            for x in range(max(0, int(cx) - pad), min(self.w, int(cx) + pad)):
                d = abs(math.hypot(x - cx, y - cy) - r) - thick * 0.5
                if d <= 0.5:
                    self.blend_px(x, y, col, min(1.0, max(0.0, 0.5 - d)))
                elif glow_r > 0.0 and d < glow_r:
                    g = math.exp(-((d / (glow_r * 0.42)) ** 2)) * 0.32
                    self.add_px(x, y, col, g)

    def draw_circle(self, cx, cy, r, col, glow_r=0.0):
        pad = int(r + glow_r + 3)
        for y in range(max(0, int(cy) - pad), min(self.h, int(cy) + pad)):
            for x in range(max(0, int(cx) - pad), min(self.w, int(cx) + pad)):
                d = math.hypot(x - cx, y - cy) - r
                if d <= 0.5:
                    self.blend_px(x, y, col, min(1.0, max(0.0, 0.5 - d)))
                elif glow_r > 0.0 and d < glow_r:
                    g = math.exp(-((d / (glow_r * 0.42)) ** 2)) * 0.38
                    self.add_px(x, y, col, g)

    def draw_capsule(self, ax, ay, bx, by, r, col, glow_r=0.0):
        minx = max(0, int(min(ax, bx) - r - glow_r - 3))
        maxx = min(self.w, int(max(ax, bx) + r + glow_r + 3))
        miny = max(0, int(min(ay, by) - r - glow_r - 3))
        maxy = min(self.h, int(max(ay, by) + r + glow_r + 3))
        abx, aby = bx - ax, by - ay
        ab2 = max(1e-6, abx * abx + aby * aby)
        for y in range(miny, maxy):
            for x in range(minx, maxx):
                t = max(0.0, min(1.0, ((x - ax) * abx + (y - ay) * aby) / ab2))
                px, py = ax + t * abx, ay + t * aby
                d = math.hypot(x - px, y - py) - r
                if d <= 0.6:
                    self.blend_px(x, y, col, min(1.0, max(0.0, 0.6 - d)))
                elif glow_r > 0.0 and d < glow_r:
                    g = math.exp(-((d / (glow_r * 0.42)) ** 2)) * 0.30
                    self.add_px(x, y, col, g)

    def draw_text(self, text, x, y, scale, col, spacing=1):
        cur_x = x
        for ch in text:
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            for gy, row_str in enumerate(glyph):
                for gx, bit in enumerate(row_str):
                    if bit == "1":
                        self.fill_rect(
                            cur_x + gx * scale,
                            y + gy * scale,
                            cur_x + (gx + 1) * scale,
                            y + (gy + 1) * scale,
                            col,
                        )
            cur_x += (5 + spacing) * scale


def generate_amoled_texture(filepath):
    """Generate a crisp 600x450 pure-#000000 OwO Terminal V3 AMOLED face PNG."""
    width, height = 600, 450
    canvas = _PixelCanvas(width, height)

    teal = (14, 248, 220)
    teal_dim = (10, 82, 84)
    amber = (255, 166, 38)
    amber_dim = (112, 58, 14)
    lime = (74, 255, 134)
    white = (240, 250, 255)

    # Corner registration brackets
    margin, bracket, thick = 18, 24, 2
    for (x0, y0, dx, dy, col) in (
        (margin, margin, 1, 1, teal_dim),
        (width - margin, margin, -1, 1, amber_dim),
        (margin, height - margin, 1, -1, teal_dim),
        (width - margin, height - margin, -1, -1, amber_dim),
    ):
        canvas.fill_rect(min(x0, x0 + dx * bracket), y0, max(x0, x0 + dx * bracket), y0 + thick, col)
        canvas.fill_rect(x0, min(y0, y0 + dy * bracket), x0 + thick, max(y0, y0 + dy * bracket), col)

    # Status header
    canvas.draw_circle(44, 44, 6, teal, glow_r=14)
    canvas.draw_text("OWO S1-AUDIO", 62, 36, 3, white)
    canvas.draw_text("V3", 522, 36, 3, amber)

    # Expressive o_o eyes + mouth
    canvas.draw_ring(200, 185, 44, 14, teal, glow_r=26)
    canvas.draw_circle(214, 174, 8, white, glow_r=8)
    canvas.draw_ring(400, 185, 44, 14, amber, glow_r=26)
    canvas.draw_circle(414, 174, 8, white, glow_r=8)
    canvas.draw_capsule(268, 232, 300, 252, 6, white, glow_r=10)
    canvas.draw_capsule(300, 252, 332, 232, 6, white, glow_r=10)

    # Audio Foley EQ spectrum bars
    bar_heights = (14, 26, 44, 62, 50, 74, 64, 48, 36, 56, 40, 24, 16)
    bar_x0 = 154
    for idx, bar_h in enumerate(bar_heights):
        bx = bar_x0 + idx * 23
        col = teal if idx < 5 else (lime if idx < 8 else amber)
        canvas.fill_rect(bx, 344 - bar_h, bx + 13, 344, col)

    # Footer prompt
    canvas.draw_text("> CLAUDE READY", 54, 386, 3, teal)
    canvas.draw_text("300HZ", 464, 386, 3, amber)

    _write_png(filepath, width, height, canvas.buf)
    return filepath


def _make_principled(
    name,
    base_color,
    metallic=0.0,
    roughness=0.40,
    specular=0.50,
    coat=0.0,
    coat_rough=0.10,
    transmission=0.0,
    ior=1.45,
    emission_col=None,
    emission_str=0.0,
    bump_scale=0.0,
    bump_str=0.0,
):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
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
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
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


def _make_anodized_aluminum():
    mat = bpy.data.materials.new("Aluminum_MatteBlack_6061")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 3400.0
    n_fine.inputs["Detail"].default_value = 8.0
    n_fine.inputs["Roughness"].default_value = 0.65

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.25
    rmap.inputs["From Max"].default_value = 0.75
    rmap.inputs["To Min"].default_value = 0.41
    rmap.inputs["To Max"].default_value = 0.50

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.028
    bump.inputs["Distance"].default_value = 0.00025

    bsdf.inputs["Base Color"].default_value = (0.011, 0.0125, 0.0155, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.68
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34

    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])
    nt.links.new(n_fine.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_xray_shell_material():
    mat = bpy.data.materials.new("Aluminum_XRay_Cutaway")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.28, 0.34, 0.44, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.15
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Alpha"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.45
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_satin_brass():
    mat = bpy.data.materials.new("Brass_Satin_C36000")
    mat.use_nodes = True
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
    rmap.inputs["To Min"].default_value = 0.28
    rmap.inputs["To Max"].default_value = 0.37

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.018
    bump.inputs["Distance"].default_value = 0.0002

    bsdf.inputs["Base Color"].default_value = (0.76, 0.52, 0.19, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.03

    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_diffuser_rim(name="SmokyPC_DiffuserRim", emission_strength=2.4):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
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
    elts[0].position = 0.16
    elts[0].color = (0.00, 0.90, 0.82, 1.0)
    elts[1].position = 0.80
    elts[1].color = (1.00, 0.36, 0.02, 1.0)
    mid = ramp.color_ramp.elements.new(0.50)
    mid.color = (0.28, 0.76, 0.48, 1.0)

    bsdf.inputs["Base Color"].default_value = (0.08, 0.10, 0.12, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["IOR"].default_value = 1.585
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.60
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    bsdf.inputs["Emission Strength"].default_value = emission_strength

    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], mrange.inputs["Value"])
    nt.links.new(mrange.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_amoled_material(tex_path):
    mat = bpy.data.materials.new("AMOLED_Active_V3")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(tex_path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex.image = img
    tex.interpolation = "Cubic"

    bsdf.inputs["Base Color"].default_value = (0.0005, 0.0005, 0.0008, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["IOR"].default_value = 1.52
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.018

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.2
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_studio_grid_floor_mat():
    mat = bpy.data.materials.new("StudioFloor_GraphiteGrid")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    def axis_line(coord_socket, period_m, half_width_m):
        add_h = nt.nodes.new("ShaderNodeMath")
        add_h.operation = "ADD"
        add_h.inputs[1].default_value = period_m * 0.5
        nt.links.new(coord_socket, add_h.inputs[0])

        mod_n = nt.nodes.new("ShaderNodeMath")
        mod_n.operation = "FLOORED_MODULO"
        mod_n.inputs[1].default_value = period_m
        nt.links.new(add_h.outputs["Value"], mod_n.inputs[0])

        sub_h = nt.nodes.new("ShaderNodeMath")
        sub_h.operation = "SUBTRACT"
        sub_h.inputs[1].default_value = period_m * 0.5
        nt.links.new(mod_n.outputs["Value"], sub_h.inputs[0])

        abs_n = nt.nodes.new("ShaderNodeMath")
        abs_n.operation = "ABSOLUTE"
        nt.links.new(sub_h.outputs["Value"], abs_n.inputs[0])

        cmp_n = nt.nodes.new("ShaderNodeMapRange")
        cmp_n.clamp = True
        cmp_n.inputs["From Min"].default_value = half_width_m * 0.7
        cmp_n.inputs["From Max"].default_value = half_width_m * 1.4
        cmp_n.inputs["To Min"].default_value = 1.0
        cmp_n.inputs["To Max"].default_value = 0.0
        nt.links.new(abs_n.outputs["Value"], cmp_n.inputs["Value"])
        return cmp_n.outputs["Result"]

    maj_x = axis_line(sep.outputs["X"], 0.020, 0.00032)
    maj_y = axis_line(sep.outputs["Y"], 0.020, 0.00032)
    maj_or = nt.nodes.new("ShaderNodeMath")
    maj_or.operation = "MAXIMUM"
    nt.links.new(maj_x, maj_or.inputs[0])
    nt.links.new(maj_y, maj_or.inputs[1])

    vec_len = nt.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = "LENGTH"
    nt.links.new(geom.outputs["Position"], vec_len.inputs[0])

    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.clamp = True
    fade.inputs["From Min"].default_value = 0.14
    fade.inputs["From Max"].default_value = 0.42
    fade.inputs["To Min"].default_value = 1.0
    fade.inputs["To Max"].default_value = 0.0
    nt.links.new(vec_len.outputs["Value"], fade.inputs["Value"])

    grid_faded = nt.nodes.new("ShaderNodeMath")
    grid_faded.operation = "MULTIPLY"
    nt.links.new(maj_or.outputs["Value"], grid_faded.inputs[0])
    nt.links.new(fade.outputs["Result"], grid_faded.inputs[1])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (0.0055, 0.0066, 0.0095, 1.0)
    mix_col.inputs["B"].default_value = (0.032, 0.048, 0.068, 1.0)
    nt.links.new(grid_faded.outputs["Value"], mix_col.inputs["Factor"])

    bsdf.inputs["Roughness"].default_value = 0.85
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_material_library(tex_path):
    """Create the complete PBR material dictionary for OwO Terminal S1-Audio V3."""
    return {
        "al_black": _make_anodized_aluminum(),
        "al_xray": _make_xray_shell_material(),
        "brass": _make_satin_brass(),
        "diffuser": _make_diffuser_rim("SmokyPC_DiffuserRim", emission_strength=2.2),
        "diffuser_glow": _make_diffuser_rim("SmokyPC_DiffuserRim_Glow", emission_strength=3.6),
        "silicone": _make_principled(
            "Silicone_Foot_50A", (0.010, 0.011, 0.014), roughness=0.90, specular=0.18,
            bump_scale=1800.0, bump_str=0.020,
        ),
        "poron": _make_principled(
            "Poron_Acoustic_Cushion", (0.018, 0.022, 0.028), roughness=0.94, specular=0.10,
            bump_scale=3800.0, bump_str=0.09,
        ),
        "gasket_teal": _make_principled(
            "Poron_EPDM_SpeakerGasket", (0.015, 0.19, 0.18), roughness=0.82, specular=0.16,
        ),
        "glass": _make_principled(
            "AMOLED_CoverGlass", (0.0012, 0.0015, 0.0022), roughness=0.025,
            specular=0.50, coat=0.88, coat_rough=0.014,
        ),
        "amoled": _make_amoled_material(tex_path),
        "bare_amoled": _make_principled(
            "BOE_BareAMOLED_Substrate", (0.014, 0.022, 0.034), metallic=0.20,
            roughness=0.16, coat=0.55, coat_rough=0.04,
        ),
        "kapton_fpc": _make_principled(
            "Kapton_CopperFPC", (0.72, 0.25, 0.030), metallic=0.45,
            roughness=0.24, coat=0.40, coat_rough=0.12,
        ),
        "vhb_gasket": _make_principled(
            "VHB_3M_DisplayGasket", (0.014, 0.016, 0.020), roughness=0.70, specular=0.25,
        ),
        "speaker_abs": _make_principled(
            "SameSky_CES693118_ABS", (0.08, 0.06, 0.12), roughness=0.42, specular=0.35,
            bump_scale=2200.0, bump_str=0.015,
        ),
        "speaker_cone": _make_principled(
            "Speaker_PU_PaperCone", (0.020, 0.022, 0.026), roughness=0.72,
        ),
        "wire_red": _make_principled("Wire_30AWG_Red", (0.72, 0.05, 0.04), roughness=0.45),
        "wire_black": _make_principled("Wire_30AWG_Black", (0.018, 0.019, 0.022), roughness=0.50),
        "pcb_black": _make_principled(
            "PCB_MatteBlack_ENIG", (0.016, 0.020, 0.026), metallic=0.04, roughness=0.42,
            specular=0.36, coat=0.12, coat_rough=0.24, bump_scale=2600.0, bump_str=0.010,
        ),
        "pcb_keepout": _make_principled(
            "PCB_FR4_RF_Keepout", (0.16, 0.13, 0.055), roughness=0.52,
        ),
        "pcb_trace": _make_principled(
            "PCB_CopperTrace", (0.042, 0.055, 0.068), metallic=0.35, roughness=0.32,
        ),
        "pcb_silk": _make_principled(
            "PCB_WhiteSilkscreen", (0.78, 0.82, 0.84), roughness=0.52,
        ),
        "ic_epoxy": _make_principled(
            "IC_BlackEpoxy", (0.010, 0.012, 0.016), roughness=0.32,
            specular=0.46, coat=0.14, coat_rough=0.22,
        ),
        "ic_ti": _make_principled(
            "IC_TI_CharcoalEpoxy", (0.025, 0.032, 0.044), metallic=0.05, roughness=0.30,
        ),
        "ic_ferrite": _make_principled(
            "Inductor_TDK_Ferrite", (0.11, 0.12, 0.13), metallic=0.18, roughness=0.48,
            bump_scale=2600.0, bump_str=0.022,
        ),
        "rf_shield": _make_principled(
            "ESP32_RF_Shield", (0.76, 0.79, 0.83), metallic=1.0, roughness=0.22,
            bump_scale=1800.0, bump_str=0.008,
        ),
        "esp_pcb": _make_principled(
            "ESP32_Module_Substrate", (0.016, 0.020, 0.025), roughness=0.44,
        ),
        "gold": _make_principled("Gold_ENIG_Contacts", (0.98, 0.74, 0.20), metallic=1.0, roughness=0.16),
        "nickel": _make_principled("Nickel_N52_Magnet", (0.80, 0.83, 0.88), metallic=1.0, roughness=0.18),
        "steel": _make_principled("Stainless_Steel", (0.72, 0.75, 0.80), metallic=1.0, roughness=0.24),
        "steel_keeper": _make_principled("Steel_1018_NiKeeper", (0.58, 0.62, 0.68), metallic=1.0, roughness=0.28),
        "mlcc_tan": _make_principled("MLCC_CeramicTan", (0.52, 0.33, 0.15), roughness=0.30),
        "resistor_body": _make_principled("Resistor_0603_Dark", (0.015, 0.020, 0.032), roughness=0.34),
        "zif_cream": _make_principled("Hirose_FH35C_LCP", (0.82, 0.77, 0.66), roughness=0.38),
        "jst_white": _make_principled("JST_GH_NylonWhite", (0.88, 0.88, 0.86), roughness=0.38),
        "led_ceramic": _make_principled("SK6812_WhiteCeramic", (0.88, 0.89, 0.91), roughness=0.30),
        "led_cyan": _make_principled(
            "LED_Emit_Cyan", (0.02, 0.90, 0.85), roughness=0.20,
            emission_col=(0.04, 0.96, 0.90), emission_str=12.0,
        ),
        "led_amber": _make_principled(
            "LED_Emit_Amber", (1.00, 0.54, 0.08), roughness=0.20,
            emission_col=(1.00, 0.54, 0.06), emission_str=12.0,
        ),
        "insulator": _make_principled("PEEK_Insulator", (0.015, 0.017, 0.020), roughness=0.54),
        "guide_brass": _make_principled(
            "GuideRod_Brass", (0.92, 0.68, 0.28), metallic=0.4, roughness=0.30,
            emission_col=(0.95, 0.68, 0.26), emission_str=1.2,
        ),
        "guide_cyan": _make_principled(
            "GuideRod_Cyan", (0.05, 0.92, 0.88), roughness=0.20,
            emission_col=(0.06, 0.95, 0.90), emission_str=2.6,
        ),
        "studio_floor": _make_studio_grid_floor_mat(),
    }


def finalize_cad_shading(obj, split_angle_deg=26.0):
    """Apply smooth shading + CAD Edge Split modifier (Blender 5.2 compatible)."""
    mesh = obj.data
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.update()
    for mod in list(obj.modifiers):
        if mod.type == "EDGE_SPLIT":
            obj.modifiers.remove(mod)
    mod = obj.modifiers.new(name="CAD_EdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(split_angle_deg)
    mod.use_edge_sharp = True


def recenter_object_origin(obj):
    """Move mesh vertices so object.location equals its world bounding-box center."""
    mesh = obj.data
    if not mesh.vertices:
        return obj
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    local_center = Vector(
        (0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs)))
    )
    if local_center.length > 1e-9:
        for vert in mesh.vertices:
            vert.co -= local_center
        mesh.update()
        world_delta = obj.matrix_world.to_3x3() @ local_center
        obj.location += world_delta
    return obj


def apply_boolean(target_obj, cutter_obj, operation="DIFFERENCE"):
    """Apply an exact boolean modifier and remove the temporary cutter object."""
    for mod in list(target_obj.modifiers):
        if mod.type == "EDGE_SPLIT":
            target_obj.modifiers.remove(mod)
    mod = target_obj.modifiers.new(name=f"Bool_{cutter_obj.name}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    cutter_mesh = cutter_obj.data
    bpy.data.objects.remove(cutter_obj, do_unlink=True)
    if cutter_mesh is not None and cutter_mesh.users == 0:
        bpy.data.meshes.remove(cutter_mesh)


def add_rounded_rect_loop(width, depth, radius, segments=8):
    """Return 2D (x, y) loop points in mm for a rounded rectangle centered at (0, 0)."""
    hw = width * 0.5
    hd = depth * 0.5
    r = min(radius, hw * 0.95, hd * 0.95)
    corners = (
        (hw - r, hd - r, 0.0, math.pi * 0.5),
        (-hw + r, hd - r, math.pi * 0.5, math.pi),
        (-hw + r, -hd + r, math.pi, math.pi * 1.5),
        (hw - r, -hd + r, math.pi * 1.5, math.pi * 2.0),
    )
    pts = []
    for cx, cy, a0, a1 in corners:
        for idx in range(segments + 1):
            angle = a0 + (a1 - a0) * (idx / segments)
            pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    return pts


def make_chamfered_slab(
    name,
    width,
    depth,
    z0,
    z1,
    radius=1.8,
    chamfer_bot=0.0,
    chamfer_top=0.0,
    center_y=0.0,
    center_x=0.0,
    segments=8,
    mat=None,
    coll=None,
):
    """Create a chamfered rounded-rectangle slab mesh in millimeters."""
    bm = bmesh.new()
    rings = []

    def add_ring(w, d, r, z):
        pts = add_rounded_rect_loop(w, d, max(0.15, r), segments=segments)
        return [bm.verts.new(((center_x + x) * MM, (center_y + y) * MM, z * MM)) for (x, y) in pts]

    if chamfer_bot > 0.0:
        rings.append(add_ring(width - 2 * chamfer_bot, depth - 2 * chamfer_bot, radius - chamfer_bot * 0.7, z0))
        rings.append(add_ring(width, depth, radius, z0 + chamfer_bot))
    else:
        rings.append(add_ring(width, depth, radius, z0))

    if chamfer_top > 0.0:
        rings.append(add_ring(width, depth, radius, z1 - chamfer_top))
        rings.append(add_ring(width - 2 * chamfer_top, depth - 2 * chamfer_top, radius - chamfer_top * 0.7, z1))
    else:
        rings.append(add_ring(width, depth, radius, z1))

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for idx in range(n):
            nxt = (idx + 1) % n
            bm.faces.new((r0[idx], r0[nxt], r1[nxt], r1[idx]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    (coll or bpy.context.scene.collection).objects.link(obj)
    finalize_cad_shading(obj, 26.0)
    return obj


def make_box(name, size_xyz, loc_xyz, rot_euler=(0.0, 0.0, 0.0), bevel=0.0, bevel_segs=2, mat=None, coll=None):
    """Create a beveled box object at loc_xyz (mm)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(size_xyz[0] * MM, size_xyz[1] * MM, size_xyz[2] * MM), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=bevel * MM, segments=bevel_segs, affect="EDGES", clamp_overlap=True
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
    (coll or bpy.context.scene.collection).objects.link(obj)
    finalize_cad_shading(obj, 26.0)
    return obj


def make_cylinder(name, diameter, length, axis="Z", loc_xyz=(0, 0, 0), segs=28, bevel=0.0, mat=None, coll=None):
    """Create a cylinder object aligned to axis X, Y, or Z at loc_xyz (mm)."""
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
    (coll or bpy.context.scene.collection).objects.link(obj)
    finalize_cad_shading(obj, 34.0)
    return obj


def make_stadium_prism(
    name, width, height, depth, axis="Y", loc_xyz=(0, 0, 0), segs=10, bevel=0.0, mat=None, coll=None
):
    """Create a stadium (rounded-slot) prism object."""
    r = min(height * 0.5, width * 0.5)
    straight = max(0.0, width - 2.0 * r)
    pts2d = []
    for idx in range(segs + 1):
        angle = -math.pi * 0.5 + math.pi * (idx / segs)
        pts2d.append((straight * 0.5 + r * math.cos(angle), r * math.sin(angle)))
    for idx in range(segs + 1):
        angle = math.pi * 0.5 + math.pi * (idx / segs)
        pts2d.append((-straight * 0.5 + r * math.cos(angle), r * math.sin(angle)))

    bm = bmesh.new()
    hd = depth * 0.5 * MM
    v_bot = [bm.verts.new((px * MM, py * MM, -hd)) for (px, py) in pts2d]
    v_top = [bm.verts.new((px * MM, py * MM, +hd)) for (px, py) in pts2d]
    n = len(pts2d)
    for idx in range(n):
        nxt = (idx + 1) % n
        bm.faces.new((v_bot[idx], v_bot[nxt], v_top[nxt], v_top[idx]))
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
    (coll or bpy.context.scene.collection).objects.link(obj)
    finalize_cad_shading(obj, 34.0)
    return obj


def make_extruded_yz_profile(name, yz_pts, x_min, x_max, mat=None, coll=None):
    """Extrude a 2D (Y, Z) polygon along X from x_min to x_max (mm)."""
    bm = bmesh.new()
    v_left = [bm.verts.new((x_min * MM, y * MM, z * MM)) for (y, z) in yz_pts]
    v_right = [bm.verts.new((x_max * MM, y * MM, z * MM)) for (y, z) in yz_pts]
    n = len(yz_pts)
    for idx in range(n):
        nxt = (idx + 1) % n
        bm.faces.new((v_left[idx], v_left[nxt], v_right[nxt], v_right[idx]))
    bm.faces.new(list(reversed(v_left)))
    bm.faces.new(v_right)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    (coll or bpy.context.scene.collection).objects.link(obj)
    finalize_cad_shading(obj, 26.0)
    return obj


class CompositeMeshBuilder:
    """Builds ONE atomic multi-material Blender mesh object from local sub-primitives.

    Used so each IC, connector, LED, passive, screw, or mechanical sub-part is one
    individually selectable and explodable mesh object rather than scattered child empties.
    """

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.materials = []
        self._mat_index = {}

    def _slot(self, mat):
        if mat.name not in self._mat_index:
            self._mat_index[mat.name] = len(self.materials)
            self.materials.append(mat)
        return self._mat_index[mat.name]

    def add_box(self, size_xyz, loc_xyz, mat, rot_euler=(0.0, 0.0, 0.0), bevel=0.0):
        slot = self._slot(mat)
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=(size_xyz[0] * MM, size_xyz[1] * MM, size_xyz[2] * MM), verts=sub.verts)
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub, geom=list(sub.edges), offset=bevel * MM, segments=1, affect="EDGES", clamp_overlap=True
            )
        self._merge_sub(sub, loc_xyz, rot_euler, slot)

    def add_cylinder(
        self, diameter, length, loc_xyz, mat, axis="Z", segs=18, bevel=0.0, diameter_top=None
    ):
        slot = self._slot(mat)
        sub = bmesh.new()
        r1 = diameter * 0.5 * MM
        r2 = (diameter_top * 0.5 * MM) if diameter_top is not None else r1
        bmesh.ops.create_cone(
            sub, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=length * MM
        )
        if bevel > 0.0:
            cap_edges = [e for e in sub.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
            bmesh.ops.bevel(sub, geom=cap_edges, offset=bevel * MM, segments=1, affect="EDGES", clamp_overlap=True)
        rot = (0.0, 0.0, 0.0)
        if axis == "Y":
            rot = (math.pi * 0.5, 0.0, 0.0)
        elif axis == "X":
            rot = (0.0, math.pi * 0.5, 0.0)
        self._merge_sub(sub, loc_xyz, rot, slot)

    def add_uv_quad(self, width, height, loc_xyz, mat, rot_euler=(0.0, 0.0, 0.0)):
        slot = self._slot(mat)
        uv_layer = self.bm.loops.layers.uv.verify()
        hw, hh = width * 0.5 * MM, height * 0.5 * MM
        xform = (
            Matrix.Translation((loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM))
            @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        )
        local_pts = (
            Vector((-hw, -hh, 0.0)),
            Vector((+hw, -hh, 0.0)),
            Vector((+hw, +hh, 0.0)),
            Vector((-hw, +hh, 0.0)),
        )
        verts = [self.bm.verts.new(xform @ pt) for pt in local_pts]
        face = self.bm.faces.new(verts)
        face.material_index = slot
        for loop, uv_coord in zip(face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            loop[uv_layer].uv = uv_coord

    def _merge_sub(self, sub, loc_xyz, rot_euler, slot):
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
        xform = (
            Matrix.Translation((loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM))
            @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        )
        vert_map = {}
        for vert in sub.verts:
            vert_map[vert.index] = self.bm.verts.new(xform @ vert.co)
        for face in sub.faces:
            new_face = self.bm.faces.new([vert_map[v.index] for v in face.verts])
            new_face.material_index = slot
        sub.free()

    def build(self, coll, loc_xyz=(0.0, 0.0, 0.0), rot_euler=(0.0, 0.0, 0.0), split_angle_deg=28.0):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        obj.location = (loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM)
        obj.rotation_euler = rot_euler
        for mat in self.materials:
            obj.data.materials.append(mat)
        coll.objects.link(obj)
        finalize_cad_shading(obj, split_angle_deg)
        return recenter_object_origin(obj)
