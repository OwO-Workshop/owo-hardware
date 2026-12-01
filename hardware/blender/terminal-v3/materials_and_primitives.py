"""Metal Cycles PBR studio materials and atomic BMesh primitives for OwO Terminal V3.

Each BOM component is constructed via CompositeMeshBuilder or BMesh helpers into ONE
clean, multi-material Blender mesh object whose object origin sits at its geometric
bounding center — avoiding loose child fragments and merged monoliths.
"""

import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from datums import MM

# Compact 5x7 bitmap font covering every character rendered on the AMOLED face
FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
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
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}

# Compact stroke-vector glyph set (normalized 0..1 x 0..1 segments) for ultra-low-poly
# 3D laser-etched reference designator relief on top of every PCB IC, connector, LED & passive.
VECTOR_GLYPHS = {
    "C": (((1.0, 0.0), (0.0, 0.0)), ((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (1.0, 1.0))),
    "D": (((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (0.7, 1.0)), ((0.7, 1.0), (1.0, 0.7)), ((1.0, 0.7), (1.0, 0.3)), ((1.0, 0.3), (0.7, 0.0)), ((0.7, 0.0), (0.0, 0.0))),
    "E": (((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (1.0, 1.0)), ((0.0, 0.5), (0.85, 0.5)), ((0.0, 0.0), (1.0, 0.0))),
    "J": (((0.2, 1.0), (1.0, 1.0)), ((0.75, 1.0), (0.75, 0.15)), ((0.75, 0.15), (0.4, 0.0)), ((0.4, 0.0), (0.0, 0.25))),
    "L": (((0.0, 1.0), (0.0, 0.0)), ((0.0, 0.0), (1.0, 0.0))),
    "Q": (((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (1.0, 1.0)), ((1.0, 1.0), (1.0, 0.0)), ((1.0, 0.0), (0.0, 0.0)), ((0.55, 0.35), (1.05, -0.08))),
    "R": (((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (0.85, 1.0)), ((0.85, 1.0), (0.85, 0.52)), ((0.85, 0.52), (0.0, 0.52)), ((0.45, 0.52), (1.0, 0.0))),
    "U": (((0.0, 1.0), (0.0, 0.0)), ((0.0, 0.0), (1.0, 0.0)), ((1.0, 0.0), (1.0, 1.0))),
    "Y": (((0.0, 1.0), (0.5, 0.48)), ((1.0, 1.0), (0.5, 0.48)), ((0.5, 0.48), (0.5, 0.0))),
    "0": (((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (1.0, 1.0)), ((1.0, 1.0), (1.0, 0.0)), ((1.0, 0.0), (0.0, 0.0))),
    "1": (((0.2, 0.8), (0.55, 1.0)), ((0.55, 1.0), (0.55, 0.0)), ((0.15, 0.0), (0.95, 0.0))),
    "2": (((0.0, 1.0), (1.0, 1.0)), ((1.0, 1.0), (1.0, 0.5)), ((1.0, 0.5), (0.0, 0.5)), ((0.0, 0.5), (0.0, 0.0)), ((0.0, 0.0), (1.0, 0.0))),
    "3": (((0.0, 1.0), (1.0, 1.0)), ((1.0, 1.0), (1.0, 0.0)), ((0.15, 0.5), (1.0, 0.5)), ((0.0, 0.0), (1.0, 0.0))),
    "4": (((0.0, 1.0), (0.0, 0.45)), ((0.0, 0.45), (1.0, 0.45)), ((0.85, 1.0), (0.85, 0.0))),
    "5": (((1.0, 1.0), (0.0, 1.0)), ((0.0, 1.0), (0.0, 0.52)), ((0.0, 0.52), (1.0, 0.52)), ((1.0, 0.52), (1.0, 0.0)), ((1.0, 0.0), (0.0, 0.0))),
    "6": (((1.0, 1.0), (0.0, 1.0)), ((0.0, 1.0), (0.0, 0.0)), ((0.0, 0.0), (1.0, 0.0)), ((1.0, 0.0), (1.0, 0.5)), ((1.0, 0.5), (0.0, 0.5))),
    "7": (((0.0, 1.0), (1.0, 1.0)), ((1.0, 1.0), (0.4, 0.0))),
    "8": (((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (1.0, 1.0)), ((1.0, 1.0), (1.0, 0.0)), ((1.0, 0.0), (0.0, 0.0)), ((0.0, 0.5), (1.0, 0.5))),
    "9": (((1.0, 0.0), (1.0, 1.0)), ((1.0, 1.0), (0.0, 1.0)), ((0.0, 1.0), (0.0, 0.5)), ((0.0, 0.5), (1.0, 0.5)), ((0.0, 0.0), (1.0, 0.0))),
}


class _PixelCanvas:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.buffer = bytearray(width * height * 3)

    def blend_pixel(self, x_px, y_px, color, alpha):
        if x_px < 0 or x_px >= self.width or y_px < 0 or y_px >= self.height or alpha <= 0.0:
            return
        idx = (y_px * self.width + x_px) * 3
        weight = min(1.0, alpha)
        self.buffer[idx] = min(255, int(self.buffer[idx] * (1.0 - weight) + color[0] * weight))
        self.buffer[idx + 1] = min(255, int(self.buffer[idx + 1] * (1.0 - weight) + color[1] * weight))
        self.buffer[idx + 2] = min(255, int(self.buffer[idx + 2] * (1.0 - weight) + color[2] * weight))

    def add_pixel(self, x_px, y_px, color, strength):
        if x_px < 0 or x_px >= self.width or y_px < 0 or y_px >= self.height or strength <= 0.0:
            return
        idx = (y_px * self.width + x_px) * 3
        self.buffer[idx] = min(255, int(self.buffer[idx] + color[0] * strength))
        self.buffer[idx + 1] = min(255, int(self.buffer[idx + 1] + color[1] * strength))
        self.buffer[idx + 2] = min(255, int(self.buffer[idx + 2] + color[2] * strength))

    def fill_rect(self, x0, y0, x1, y1, color):
        x0, x1 = max(0, int(x0)), min(self.width, int(x1))
        y0, y1 = max(0, int(y0)), min(self.height, int(y1))
        for y_px in range(y0, y1):
            row = y_px * self.width * 3
            for x_px in range(x0, x1):
                idx = row + x_px * 3
                self.buffer[idx] = color[0]
                self.buffer[idx + 1] = color[1]
                self.buffer[idx + 2] = color[2]

    def draw_ring(self, center_x, center_y, radius, thickness, color, glow_radius=0.0):
        pad = int(radius + thickness + glow_radius + 3)
        for y_px in range(max(0, int(center_y) - pad), min(self.height, int(center_y) + pad)):
            for x_px in range(max(0, int(center_x) - pad), min(self.width, int(center_x) + pad)):
                dist = abs(math.hypot(x_px - center_x, y_px - center_y) - radius) - thickness * 0.5
                if dist <= 0.5:
                    self.blend_pixel(x_px, y_px, color, min(1.0, max(0.0, 0.5 - dist)))
                elif glow_radius > 0.0 and dist < glow_radius:
                    glow = math.exp(-((dist / (glow_radius * 0.42)) ** 2)) * 0.32
                    self.add_pixel(x_px, y_px, color, glow)

    def draw_circle(self, center_x, center_y, radius, color, glow_radius=0.0):
        pad = int(radius + glow_radius + 3)
        for y_px in range(max(0, int(center_y) - pad), min(self.height, int(center_y) + pad)):
            for x_px in range(max(0, int(center_x) - pad), min(self.width, int(center_x) + pad)):
                dist = math.hypot(x_px - center_x, y_px - center_y) - radius
                if dist <= 0.5:
                    self.blend_pixel(x_px, y_px, color, min(1.0, max(0.0, 0.5 - dist)))
                elif glow_radius > 0.0 and dist < glow_radius:
                    glow = math.exp(-((dist / (glow_radius * 0.42)) ** 2)) * 0.38
                    self.add_pixel(x_px, y_px, color, glow)

    def draw_capsule(self, ax, ay, bx, by, radius, color, glow_radius=0.0):
        min_x = max(0, int(min(ax, bx) - radius - glow_radius - 3))
        max_x = min(self.width, int(max(ax, bx) + radius + glow_radius + 3))
        min_y = max(0, int(min(ay, by) - radius - glow_radius - 3))
        max_y = min(self.height, int(max(ay, by) + radius + glow_radius + 3))
        seg_x, seg_y = bx - ax, by - ay
        seg_len_sq = max(1e-6, seg_x * seg_x + seg_y * seg_y)
        for y_px in range(min_y, max_y):
            for x_px in range(min_x, max_x):
                param = max(0.0, min(1.0, ((x_px - ax) * seg_x + (y_px - ay) * seg_y) / seg_len_sq))
                proj_x, proj_y = ax + param * seg_x, ay + param * seg_y
                dist = math.hypot(x_px - proj_x, y_px - proj_y) - radius
                if dist <= 0.6:
                    self.blend_pixel(x_px, y_px, color, min(1.0, max(0.0, 0.6 - dist)))
                elif glow_radius > 0.0 and dist < glow_radius:
                    glow = math.exp(-((dist / (glow_radius * 0.42)) ** 2)) * 0.30
                    self.add_pixel(x_px, y_px, color, glow)

    def draw_text(self, text, start_x, start_y, scale, color, spacing=1):
        cursor_x = start_x
        for char in text:
            glyph = FONT_5X7.get(char, FONT_5X7[" "])
            for gy, row_str in enumerate(glyph):
                for gx, bit in enumerate(row_str):
                    if bit == "1":
                        self.fill_rect(
                            cursor_x + gx * scale,
                            start_y + gy * scale,
                            cursor_x + (gx + 1) * scale,
                            start_y + (gy + 1) * scale,
                            color,
                        )
            cursor_x += (5 + spacing) * scale


def create_amoled_image_in_memory():
    """Generate the 600x450 pure-#000000 OwO Terminal V3 AMOLED image directly in Blender memory."""
    width, height = 600, 450
    canvas = _PixelCanvas(width, height)

    teal = (14, 248, 220)
    teal_dim = (10, 82, 84)
    amber = (255, 166, 38)
    amber_dim = (112, 58, 14)
    lime = (74, 255, 134)
    white = (240, 250, 255)

    margin, bracket, thick = 18, 24, 2
    for (x0, y0, dx, dy, color) in (
        (margin, margin, 1, 1, teal_dim),
        (width - margin, margin, -1, 1, amber_dim),
        (margin, height - margin, 1, -1, teal_dim),
        (width - margin, height - margin, -1, -1, amber_dim),
    ):
        canvas.fill_rect(min(x0, x0 + dx * bracket), y0, max(x0, x0 + dx * bracket), y0 + thick, color)
        canvas.fill_rect(x0, min(y0, y0 + dy * bracket), x0 + thick, max(y0, y0 + dy * bracket), color)

    canvas.draw_circle(44, 44, 6, teal, glow_radius=14)
    canvas.draw_text("OWO S1-AUDIO", 62, 36, 3, white)
    canvas.draw_text("V3", 522, 36, 3, amber)

    canvas.draw_ring(200, 185, 44, 14, teal, glow_radius=26)
    canvas.draw_circle(214, 174, 8, white, glow_radius=8)
    canvas.draw_ring(400, 185, 44, 14, amber, glow_radius=26)
    canvas.draw_circle(414, 174, 8, white, glow_radius=8)
    canvas.draw_capsule(268, 232, 300, 252, 6, white, glow_radius=10)
    canvas.draw_capsule(300, 252, 332, 232, 6, white, glow_radius=10)

    bar_heights = (14, 26, 44, 62, 50, 74, 64, 48, 36, 56, 40, 24, 16)
    for idx, bar_height in enumerate(bar_heights):
        bx = 154 + idx * 23
        color = teal if idx < 5 else (lime if idx < 8 else amber)
        canvas.fill_rect(bx, 344 - bar_height, bx + 13, 344, color)

    canvas.draw_text("> CLAUDE READY", 54, 386, 3, teal)
    canvas.draw_text("300HZ", 464, 386, 3, amber)

    # Blender images store RGBA bottom-to-top in [0.0, 1.0] float sRGB space
    existing = bpy.data.images.get("AMOLED_Active_V3_600x450")
    if existing is not None:
        bpy.data.images.remove(existing)
    image = bpy.data.images.new("AMOLED_Active_V3_600x450", width=width, height=height, alpha=True)
    image.colorspace_settings.name = "sRGB"

    rgba = [0.0] * (width * height * 4)
    inv_255 = 1.0 / 255.0
    src = canvas.buffer
    for row in range(height):
        src_row = (height - 1 - row) * width * 3
        dst_row = row * width * 4
        for col in range(width):
            s_idx = src_row + col * 3
            d_idx = dst_row + col * 4
            rgba[d_idx] = src[s_idx] * inv_255
            rgba[d_idx + 1] = src[s_idx + 1] * inv_255
            rgba[d_idx + 2] = src[s_idx + 2] * inv_255
            rgba[d_idx + 3] = 1.0
    image.pixels.foreach_set(rgba)
    image.pack()
    return image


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
    node_tree = mat.node_tree
    node_tree.nodes.clear()
    out_node = node_tree.nodes.new("ShaderNodeOutputMaterial")
    bsdf = node_tree.nodes.new("ShaderNodeBsdfPrincipled")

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
        tex_coord = node_tree.nodes.new("ShaderNodeTexCoord")
        noise = node_tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = node_tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.00028
        node_tree.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    node_tree.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
    return mat


def _make_anodized_aluminum():
    mat = bpy.data.materials.new("Aluminum_MatteBlack_6061")
    node_tree = mat.node_tree
    node_tree.nodes.clear()
    out_node = node_tree.nodes.new("ShaderNodeOutputMaterial")
    bsdf = node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = node_tree.nodes.new("ShaderNodeTexCoord")

    noise_fine = node_tree.nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = 3400.0
    noise_fine.inputs["Detail"].default_value = 8.0
    noise_fine.inputs["Roughness"].default_value = 0.65

    rough_map = node_tree.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.25
    rough_map.inputs["From Max"].default_value = 0.75
    rough_map.inputs["To Min"].default_value = 0.41
    rough_map.inputs["To Max"].default_value = 0.50

    bump = node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.028
    bump.inputs["Distance"].default_value = 0.00025

    bsdf.inputs["Base Color"].default_value = (0.011, 0.0125, 0.0155, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.68
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34

    node_tree.links.new(tex_coord.outputs["Object"], noise_fine.inputs["Vector"])
    node_tree.links.new(noise_fine.outputs["Fac"], rough_map.inputs["Value"])
    node_tree.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    node_tree.links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
    node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    node_tree.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
    return mat


def _make_xray_shell_material():
    mat = bpy.data.materials.new("Aluminum_XRay_Cutaway")
    node_tree = mat.node_tree
    node_tree.nodes.clear()
    out_node = node_tree.nodes.new("ShaderNodeOutputMaterial")
    bsdf = node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.28, 0.34, 0.44, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.15
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Alpha"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.45
    node_tree.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
    return mat


def _make_satin_brass():
    mat = bpy.data.materials.new("Brass_Satin_C36000")
    node_tree = mat.node_tree
    node_tree.nodes.clear()
    out_node = node_tree.nodes.new("ShaderNodeOutputMaterial")
    bsdf = node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = node_tree.nodes.new("ShaderNodeTexCoord")
    mapping = node_tree.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 14.0)

    noise = node_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1100.0
    noise.inputs["Detail"].default_value = 6.0

    rough_map = node_tree.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.30
    rough_map.inputs["From Max"].default_value = 0.70
    rough_map.inputs["To Min"].default_value = 0.28
    rough_map.inputs["To Max"].default_value = 0.37

    bump = node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.018
    bump.inputs["Distance"].default_value = 0.0002

    bsdf.inputs["Base Color"].default_value = (0.76, 0.52, 0.19, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.03

    node_tree.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    node_tree.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    node_tree.links.new(noise.outputs["Fac"], rough_map.inputs["Value"])
    node_tree.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    node_tree.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
    return mat


def _make_diffuser_rim(name="SmokyPC_DiffuserRim", emission_strength=2.4):
    mat = bpy.data.materials.new(name)
    node_tree = mat.node_tree
    node_tree.nodes.clear()
    out_node = node_tree.nodes.new("ShaderNodeOutputMaterial")
    bsdf = node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    geom = node_tree.nodes.new("ShaderNodeNewGeometry")
    separate_xyz = node_tree.nodes.new("ShaderNodeSeparateXYZ")

    map_range = node_tree.nodes.new("ShaderNodeMapRange")
    map_range.inputs["From Min"].default_value = -0.036
    map_range.inputs["From Max"].default_value = 0.030
    map_range.inputs["To Min"].default_value = 0.0
    map_range.inputs["To Max"].default_value = 1.0

    ramp = node_tree.nodes.new("ShaderNodeValToRGB")
    stops = ramp.color_ramp.elements
    stops[0].position = 0.16
    stops[0].color = (0.00, 0.90, 0.82, 1.0)
    stops[1].position = 0.80
    stops[1].color = (1.00, 0.36, 0.02, 1.0)
    mid_stop = ramp.color_ramp.elements.new(0.50)
    mid_stop.color = (0.28, 0.76, 0.48, 1.0)

    bsdf.inputs["Base Color"].default_value = (0.08, 0.10, 0.12, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["IOR"].default_value = 1.585
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.60
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    bsdf.inputs["Emission Strength"].default_value = emission_strength

    node_tree.links.new(geom.outputs["Position"], separate_xyz.inputs["Vector"])
    node_tree.links.new(separate_xyz.outputs["X"], map_range.inputs["Value"])
    node_tree.links.new(map_range.outputs["Result"], ramp.inputs["Fac"])
    node_tree.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    node_tree.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
    return mat


def _make_amoled_material():
    mat = bpy.data.materials.new("AMOLED_Active_V3")
    node_tree = mat.node_tree
    node_tree.nodes.clear()
    out_node = node_tree.nodes.new("ShaderNodeOutputMaterial")
    bsdf = node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    tex_node = node_tree.nodes.new("ShaderNodeTexImage")
    tex_node.image = create_amoled_image_in_memory()
    tex_node.interpolation = "Cubic"

    bsdf.inputs["Base Color"].default_value = (0.0005, 0.0005, 0.0008, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["IOR"].default_value = 1.52
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.018

    node_tree.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.2
    node_tree.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
    return mat


def _make_studio_grid_floor_mat():
    mat = bpy.data.materials.new("StudioFloor_GraphiteGrid")
    node_tree = mat.node_tree
    node_tree.nodes.clear()
    out_node = node_tree.nodes.new("ShaderNodeOutputMaterial")
    bsdf = node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    geom = node_tree.nodes.new("ShaderNodeNewGeometry")
    separate_xyz = node_tree.nodes.new("ShaderNodeSeparateXYZ")
    node_tree.links.new(geom.outputs["Position"], separate_xyz.inputs["Vector"])

    def axis_line(coord_socket, period_m, half_width_m):
        add_half = node_tree.nodes.new("ShaderNodeMath")
        add_half.operation = "ADD"
        add_half.inputs[1].default_value = period_m * 0.5
        node_tree.links.new(coord_socket, add_half.inputs[0])

        mod_node = node_tree.nodes.new("ShaderNodeMath")
        mod_node.operation = "FLOORED_MODULO"
        mod_node.inputs[1].default_value = period_m
        node_tree.links.new(add_half.outputs["Value"], mod_node.inputs[0])

        sub_half = node_tree.nodes.new("ShaderNodeMath")
        sub_half.operation = "SUBTRACT"
        sub_half.inputs[1].default_value = period_m * 0.5
        node_tree.links.new(mod_node.outputs["Value"], sub_half.inputs[0])

        abs_node = node_tree.nodes.new("ShaderNodeMath")
        abs_node.operation = "ABSOLUTE"
        node_tree.links.new(sub_half.outputs["Value"], abs_node.inputs[0])

        clamp_map = node_tree.nodes.new("ShaderNodeMapRange")
        clamp_map.clamp = True
        clamp_map.inputs["From Min"].default_value = half_width_m * 0.7
        clamp_map.inputs["From Max"].default_value = half_width_m * 1.4
        clamp_map.inputs["To Min"].default_value = 1.0
        clamp_map.inputs["To Max"].default_value = 0.0
        node_tree.links.new(abs_node.outputs["Value"], clamp_map.inputs["Value"])
        return clamp_map.outputs["Result"]

    maj_x = axis_line(separate_xyz.outputs["X"], 0.020, 0.00032)
    maj_y = axis_line(separate_xyz.outputs["Y"], 0.020, 0.00032)
    maj_or = node_tree.nodes.new("ShaderNodeMath")
    maj_or.operation = "MAXIMUM"
    node_tree.links.new(maj_x, maj_or.inputs[0])
    node_tree.links.new(maj_y, maj_or.inputs[1])

    vec_len = node_tree.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = "LENGTH"
    node_tree.links.new(geom.outputs["Position"], vec_len.inputs[0])

    fade = node_tree.nodes.new("ShaderNodeMapRange")
    fade.clamp = True
    fade.inputs["From Min"].default_value = 0.14
    fade.inputs["From Max"].default_value = 0.42
    fade.inputs["To Min"].default_value = 1.0
    fade.inputs["To Max"].default_value = 0.0
    node_tree.links.new(vec_len.outputs["Value"], fade.inputs["Value"])

    grid_faded = node_tree.nodes.new("ShaderNodeMath")
    grid_faded.operation = "MULTIPLY"
    node_tree.links.new(maj_or.outputs["Value"], grid_faded.inputs[0])
    node_tree.links.new(fade.outputs["Result"], grid_faded.inputs[1])

    mix_col = node_tree.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (0.0055, 0.0066, 0.0095, 1.0)
    mix_col.inputs["B"].default_value = (0.032, 0.048, 0.068, 1.0)
    node_tree.links.new(grid_faded.outputs["Value"], mix_col.inputs["Factor"])

    bsdf.inputs["Roughness"].default_value = 0.85
    node_tree.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    node_tree.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
    return mat


def create_material_library():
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
        "amoled": _make_amoled_material(),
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
        "laser_mark": _make_principled(
            "LaserMark_TopText", (0.86, 0.89, 0.92), metallic=0.10, roughness=0.38,
            emission_col=(0.86, 0.90, 0.95), emission_str=0.22,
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


def _strip_edge_split(obj):
    for mod in list(obj.modifiers):
        if mod.type == "EDGE_SPLIT":
            obj.modifiers.remove(mod)


def finalize_cad_shading(obj, split_angle_deg=26.0):
    """Apply smooth shading + CAD Edge Split modifier (Blender 5.2 compatible)."""
    mesh = obj.data
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.update()
    _strip_edge_split(obj)
    mod = obj.modifiers.new(name="CAD_EdgeSplit", type="EDGE_SPLIT")
    mod.use_edge_angle = True
    mod.split_angle = math.radians(split_angle_deg)
    mod.use_edge_sharp = True


def recenter_object_origin(obj):
    """Move mesh vertices so object.location equals its world bounding-box center."""
    mesh = obj.data
    if not mesh.vertices:
        return obj
    xs = [vert.co.x for vert in mesh.vertices]
    ys = [vert.co.y for vert in mesh.vertices]
    zs = [vert.co.z for vert in mesh.vertices]
    local_center = Vector(
        (0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs)))
    )
    if local_center.length > 1e-9:
        for vert in mesh.vertices:
            vert.co -= local_center
        mesh.update()
        # Use matrix_basis so rotation/scale are honored immediately without a depsgraph flush
        world_delta = obj.matrix_basis.to_3x3() @ local_center
        obj.location += world_delta
    return obj


def join_mesh_objects(primary_obj, secondary_objs):
    """Join secondary_objs into primary_obj and purge orphaned secondary Mesh datablocks."""
    if not secondary_objs:
        return primary_obj
    orphan_meshes = [obj.data for obj in secondary_objs if obj.data is not None]
    bpy.ops.object.select_all(action="DESELECT")
    primary_obj.select_set(True)
    for obj in secondary_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = primary_obj
    result = bpy.ops.object.join()
    if result != {"FINISHED"}:
        raise RuntimeError(f"bpy.ops.object.join() failed for {primary_obj.name}: {result}")
    for mesh in orphan_meshes:
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    return primary_obj


def apply_boolean(target_obj, cutter_obj, operation="DIFFERENCE"):
    """Apply an exact boolean modifier on watertight meshes and always clean up the cutter."""
    cutter_mesh = cutter_obj.data
    try:
        _strip_edge_split(target_obj)
        _strip_edge_split(cutter_obj)
        mod = target_obj.modifiers.new(name=f"Bool_{cutter_obj.name}", type="BOOLEAN")
        mod.operation = operation
        mod.solver = "EXACT"
        mod.object = cutter_obj
        bpy.context.view_layer.objects.active = target_obj
        result = bpy.ops.object.modifier_apply(modifier=mod.name)
        if result != {"FINISHED"}:
            raise RuntimeError(f"Boolean {operation} failed on {target_obj.name}: {result}")
    finally:
        if cutter_obj.name in bpy.data.objects:
            bpy.data.objects.remove(cutter_obj, do_unlink=True)
        if cutter_mesh is not None and cutter_mesh.users == 0:
            bpy.data.meshes.remove(cutter_mesh)


def add_rounded_rect_loop(width, depth, radius, segments=8):
    """Return 2D (x, y) loop points in mm for a rounded rectangle centered at (0, 0)."""
    half_w = width * 0.5
    half_d = depth * 0.5
    clamped_r = min(radius, half_w * 0.95, half_d * 0.95)
    corners = (
        (half_w - clamped_r, half_d - clamped_r, 0.0, math.pi * 0.5),
        (-half_w + clamped_r, half_d - clamped_r, math.pi * 0.5, math.pi),
        (-half_w + clamped_r, -half_d + clamped_r, math.pi, math.pi * 1.5),
        (half_w - clamped_r, -half_d + clamped_r, math.pi * 1.5, math.pi * 2.0),
    )
    points = []
    for cx, cy, start_a, end_a in corners:
        for idx in range(segments + 1):
            angle = start_a + (end_a - start_a) * (idx / segments)
            points.append((cx + clamped_r * math.cos(angle), cy + clamped_r * math.sin(angle)))
    return points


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
    if z1 <= z0:
        raise ValueError(f"make_chamfered_slab({name}): z1 ({z1}) must exceed z0 ({z0})")
    if chamfer_bot + chamfer_top >= (z1 - z0):
        raise ValueError(
            f"make_chamfered_slab({name}): chamfers ({chamfer_bot + chamfer_top}) exceed height ({z1 - z0})"
        )

    bm = bmesh.new()
    rings = []

    def add_ring(ring_w, ring_d, ring_r, ring_z):
        pts = add_rounded_rect_loop(ring_w, ring_d, max(0.15, ring_r), segments=segments)
        return [bm.verts.new(((center_x + x) * MM, (center_y + y) * MM, ring_z * MM)) for (x, y) in pts]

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

    count = len(rings[0])
    for ring_idx in range(len(rings) - 1):
        ring_a, ring_b = rings[ring_idx], rings[ring_idx + 1]
        for idx in range(count):
            next_idx = (idx + 1) % count
            bm.faces.new((ring_a[idx], ring_a[next_idx], ring_b[next_idx], ring_b[idx]))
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
        cap_edges = [edge for edge in bm.edges if abs(edge.verts[0].co.z - edge.verts[1].co.z) < 1e-6]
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
    """Create a stadium (rounded-slot) prism object without duplicate seam vertices."""
    radius = min(height * 0.5, width * 0.5)
    straight = max(0.0, width - 2.0 * radius)
    pts2d = []
    for idx in range(segs + 1):
        angle = -math.pi * 0.5 + math.pi * (idx / segs)
        pts2d.append((straight * 0.5 + radius * math.cos(angle), radius * math.sin(angle)))
    start_idx = 1 if straight < 1e-6 else 0
    end_idx = segs if straight < 1e-6 else segs + 1
    for idx in range(start_idx, end_idx):
        angle = math.pi * 0.5 + math.pi * (idx / segs)
        pts2d.append((-straight * 0.5 + radius * math.cos(angle), radius * math.sin(angle)))

    bm = bmesh.new()
    half_depth = depth * 0.5 * MM
    v_bot = [bm.verts.new((px * MM, py * MM, -half_depth)) for (px, py) in pts2d]
    v_top = [bm.verts.new((px * MM, py * MM, +half_depth)) for (px, py) in pts2d]
    count = len(pts2d)
    for idx in range(count):
        next_idx = (idx + 1) % count
        bm.faces.new((v_bot[idx], v_bot[next_idx], v_top[next_idx], v_top[idx]))
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    if bevel > 0.0:
        cap_edges = [edge for edge in bm.edges if abs(edge.verts[0].co.z - edge.verts[1].co.z) < 1e-6]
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
    count = len(yz_pts)
    for idx in range(count):
        next_idx = (idx + 1) % count
        bm.faces.new((v_left[idx], v_left[next_idx], v_right[next_idx], v_right[idx]))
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
    """Builds ONE atomic multi-material Blender mesh object from local sub-primitives."""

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
        try:
            bmesh.ops.create_cube(sub, size=1.0)
            bmesh.ops.scale(sub, vec=(size_xyz[0] * MM, size_xyz[1] * MM, size_xyz[2] * MM), verts=sub.verts)
            if bevel > 0.0:
                bmesh.ops.bevel(
                    sub, geom=list(sub.edges), offset=bevel * MM, segments=1, affect="EDGES", clamp_overlap=True
                )
            self._merge_sub(sub, loc_xyz, rot_euler, slot)
        finally:
            sub.free()

    def add_cylinder(
        self, diameter, length, loc_xyz, mat, axis="Z", segs=18, bevel=0.0, diameter_top=None
    ):
        slot = self._slot(mat)
        sub = bmesh.new()
        try:
            r1 = diameter * 0.5 * MM
            r2 = (diameter_top * 0.5 * MM) if diameter_top is not None else r1
            bmesh.ops.create_cone(
                sub, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=length * MM
            )
            if bevel > 0.0:
                cap_edges = [edge for edge in sub.edges if abs(edge.verts[0].co.z - edge.verts[1].co.z) < 1e-6]
                bmesh.ops.bevel(sub, geom=cap_edges, offset=bevel * MM, segments=1, affect="EDGES", clamp_overlap=True)
            rot = (0.0, 0.0, 0.0)
            if axis == "Y":
                rot = (math.pi * 0.5, 0.0, 0.0)
            elif axis == "X":
                rot = (0.0, math.pi * 0.5, 0.0)
            self._merge_sub(sub, loc_xyz, rot, slot)
        finally:
            sub.free()

    def add_uv_quad(self, width, height, loc_xyz, mat, rot_euler=(0.0, 0.0, 0.0)):
        slot = self._slot(mat)
        uv_layer = self.bm.loops.layers.uv.verify()
        half_w, half_h = width * 0.5 * MM, height * 0.5 * MM
        xform = (
            Matrix.Translation((loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM))
            @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        )
        local_pts = (
            Vector((-half_w, -half_h, 0.0)),
            Vector((+half_w, -half_h, 0.0)),
            Vector((+half_w, +half_h, 0.0)),
            Vector((-half_w, +half_h, 0.0)),
        )
        verts = [self.bm.verts.new(xform @ pt) for pt in local_pts]
        face = self.bm.faces.new(verts)
        face.material_index = slot
        for loop, uv_coord in zip(face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            loop[uv_layer].uv = uv_coord

    def add_laser_text(self, text, center_xy, z_top, max_w, max_h, mat, relief_h=0.03):
        """Emboss crisp low-poly 3D vector-stroke reference designator onto a component top face."""
        chars = [ch for ch in text.upper() if ch in VECTOR_GLYPHS]
        if not chars:
            return
        char_count = len(chars)
        gap_ratio = 0.34
        aspect = 0.62
        unit_w = char_count * aspect + max(0, char_count - 1) * gap_ratio * aspect
        scale_h = min(max_h, max_w / max(unit_w, 1e-4))
        char_w = scale_h * aspect
        gap_w = char_w * gap_ratio
        total_w = char_count * char_w + max(0, char_count - 1) * gap_w
        stroke_w = max(0.055, min(0.24, scale_h * 0.16))

        start_x = center_xy[0] - total_w * 0.5
        base_y = center_xy[1] - scale_h * 0.5
        z_mid = z_top + relief_h * 0.5

        for idx, ch in enumerate(chars):
            ox = start_x + idx * (char_w + gap_w)
            for (ax, ay), (bx, by) in VECTOR_GLYPHS[ch]:
                p0x, p0y = ox + ax * char_w, base_y + ay * scale_h
                p1x, p1y = ox + bx * char_w, base_y + by * scale_h
                dx, dy = p1x - p0x, p1y - p0y
                seg_len = math.hypot(dx, dy) + stroke_w * 0.65
                angle = math.atan2(dy, dx)
                self.add_box(
                    (seg_len, stroke_w, relief_h),
                    (0.5 * (p0x + p1x), 0.5 * (p0y + p1y), z_mid),
                    mat,
                    rot_euler=(0.0, 0.0, angle),
                )

    def _merge_sub(self, sub, loc_xyz, rot_euler, slot):
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
        xform = (
            Matrix.Translation((loc_xyz[0] * MM, loc_xyz[1] * MM, loc_xyz[2] * MM))
            @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        )
        vert_map = {vert: self.bm.verts.new(xform @ vert.co) for vert in sub.verts}
        for face in sub.faces:
            new_face = self.bm.faces.new([vert_map[vert] for vert in face.verts])
            new_face.material_index = slot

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
