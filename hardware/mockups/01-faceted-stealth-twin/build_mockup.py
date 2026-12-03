"""
OwO Terminal + OwO Pad — Concept A: "Faceted Stealth Twin"
Blender 5.2.1 LTS Cycles (METAL) parametric 3D industrial-design mockup generator.

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python build_mockup.py

Outputs:
  - 4 studio renders (1280x720 PNG) in docs/mockups/01-faceted-stealth-twin/
  - Programmatic 600x450 OLED texture + working .blend in $OWO_TMP_DIR/owo-terminal/blender-01/
"""

import math
import os
import tempfile
from pathlib import Path
import struct
import zlib

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------
REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", "").strip() or tempfile.gettempdir(), "owo-terminal")
RENDER_DIR = os.path.join(REPO_ROOT, "docs/mockups/01-faceted-stealth-twin")
TMP_DIR = os.path.join(_OWO_TMP_ROOT, "blender-01")

os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

MM = 0.001  # 1 mm = 0.001 m in Blender


def mm(val):
    return val * MM


def hex_to_linear(hex_str):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def srgb_to_lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), 1.0)


# ---------------------------------------------------------------------------
# Programmatic 600x450 OLED Texture Generator (pure Python PNG)
# ---------------------------------------------------------------------------
FONT_5X7 = {
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "w": ["00000", "00000", "10001", "10101", "10101", "10101", "01010"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "•": ["00000", "00000", "00100", "01110", "00100", "00000", "00000"],
    "c": ["00000", "00000", "01110", "10000", "10000", "10001", "01110"],
    "l": ["01100", "00100", "00100", "00100", "00100", "00100", "01110"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "u": ["00000", "00000", "10001", "10001", "10001", "10011", "01101"],
    "d": ["00001", "00001", "01101", "10011", "10001", "10001", "01111"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "b": ["10000", "10000", "10110", "11001", "10001", "10001", "11110"],
    "i": ["00100", "00000", "01100", "00100", "00100", "00100", "01110"],
    "n": ["00000", "00000", "10110", "11001", "10001", "10001", "10001"],
    "g": ["00000", "00000", "01111", "10001", "01111", "00001", "01110"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
}


def generate_oled_png(filepath):
    """Generate crisp 600x450 pure-black AMOLED face + waveform + status text."""
    W, H = 600, 450
    buf = bytearray(W * H * 3)  # initialized to #000000 pure OLED black

    def set_px(x, y, r, g, b):
        if 0 <= x < W and 0 <= y < H:
            idx = (y * W + x) * 3
            # additive clamp for subtle pixel glow halo
            buf[idx] = min(255, buf[idx] + r)
            buf[idx + 1] = min(255, buf[idx + 1] + g)
            buf[idx + 2] = min(255, buf[idx + 2] + b)

    def fill_rect(x0, y0, w, h, color):
        r, g, b = color
        for yy in range(int(y0), int(y0 + h)):
            if 0 <= yy < H:
                row_off = yy * W * 3
                for xx in range(int(x0), int(x0 + w)):
                    if 0 <= xx < W:
                        idx = row_off + xx * 3
                        buf[idx] = r
                        buf[idx + 1] = g
                        buf[idx + 2] = b

    def draw_glow_block(gx, gy, cell, ox, oy, core_col, halo_col):
        px = ox + gx * cell
        py = oy + gy * cell
        # subtle 2px outer bloom halo
        for dy in range(-2, cell + 2):
            for dx in range(-2, cell + 2):
                if 0 <= dx < cell and 0 <= dy < cell:
                    continue
                set_px(px + dx, py + dy, halo_col[0], halo_col[1], halo_col[2])
        fill_rect(px, py, cell, cell, core_col)

    # Subtle top-right tiny telemetry indicator dots (muted cyan/violet)
    fill_rect(28, 22, 10, 4, (28, 120, 150))
    fill_rect(44, 22, 10, 4, (28, 120, 150))
    fill_rect(60, 22, 10, 4, (110, 58, 175))
    fill_rect(544, 22, 28, 4, (32, 130, 160))

    # Cute pixel-art OwO face:  ^ ◡ ^  with rosy/violet pixel cheeks
    # Grid: 33 cols x 12 rows, cell size = 12 px -> 396 x 144 px, centered cleanly
    cell = 12
    ox = (W - 33 * cell) // 2  # 102
    oy = 76

    # Face bitmap:
    # '#' = bright cyan-white core, '+' = electric cyan accent, 'p' = rosy-violet cheek
    face_rows = [
        "....++.....................++....",
        "...+##+...................+##+...",
        "..+##+##+...............+##+##+..",
        ".+##...##+.............+##...##+.",
        ".+#.....#+.............+#.....#+.",
        "................................",
        "................................",
        "...........+#.......#+...........",
        "............+#.....#+............",
        ".ppp.........+#####+.........ppp.",
        "ppppp..........+++..........ppppp",
        ".ppp.........................ppp.",
    ]

    cyan_core = (225, 255, 255)
    cyan_edge = (55, 232, 255)
    cyan_halo = (16, 72, 95)

    cheek_core = (255, 96, 186)
    cheek_halo = (85, 22, 68)

    for r_idx, row in enumerate(face_rows):
        for c_idx, ch in enumerate(row):
            if ch == "#":
                draw_glow_block(c_idx, r_idx, cell, ox, oy, cyan_core, cyan_halo)
            elif ch == "+":
                draw_glow_block(c_idx, r_idx, cell, ox, oy, cyan_edge, cyan_halo)
            elif ch == "p":
                draw_glow_block(c_idx, r_idx, cell, ox, oy, cheek_core, cheek_halo)

    # Subtle voice/activity equalizer waveform bar below face (21 bars)
    bar_heights = [6, 10, 16, 24, 14, 30, 42, 26, 36, 48, 54, 48, 36, 26, 42, 30, 14, 24, 16, 10, 6]
    bar_w = 8
    bar_gap = 8
    total_bar_w = len(bar_heights) * bar_w + (len(bar_heights) - 1) * bar_gap
    bx0 = (W - total_bar_w) // 2
    by_mid = 290

    for i, bh in enumerate(bar_heights):
        t = i / (len(bar_heights) - 1)
        # Smooth electric cyan -> violet -> cyan gradient across waveform
        r = int(40 + 185 * math.sin(t * math.pi) ** 1.6)
        g = int(235 - 125 * math.sin(t * math.pi) ** 1.4)
        b = 255
        bx = bx0 + i * (bar_w + bar_gap)
        by = by_mid - bh // 2
        fill_rect(bx, by, bar_w, bh, (r, g, b))

    # Crisp status text: "OwO • claude: building..."
    text = "OwO • claude: building..."
    scale = 3
    char_adv = 6 * scale
    text_w = len(text) * char_adv - scale
    tx0 = (W - text_w) // 2 + 8
    ty0 = 362

    # Glowing emerald-cyan live status dot to the left of text
    dot_x = tx0 - 24
    dot_y = ty0 + 5
    fill_rect(dot_x - 2, dot_y - 2, 14, 14, (14, 85, 78))
    fill_rect(dot_x, dot_y, 10, 10, (70, 255, 215))

    for ci, ch in enumerate(text):
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        if ci < 3:
            col = (235, 255, 255)  # bright white-cyan for "OwO"
        elif ch == "•":
            col = (235, 110, 255)  # violet separator dot
        else:
            col = (145, 225, 245)  # crisp cool terminal cyan-white
        gx = tx0 + ci * char_adv
        for r_idx, grow in enumerate(glyph):
            for c_idx, bit in enumerate(grow):
                if bit == "1":
                    fill_rect(gx + c_idx * scale, ty0 + r_idx * scale, scale, scale, col)

    # Encode RGB buffer to standard PNG (pure stdlib zlib/struct)
    raw_rows = bytearray()
    row_bytes = W * 3
    for y in range(H):
        raw_rows.append(0)  # filter type 0
        start = y * row_bytes
        raw_rows.extend(buf[start : start + row_bytes])

    def png_chunk(tag, data):
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=6)
    png_data = b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr) + png_chunk(b"IDAT", idat) + png_chunk(b"IEND", b"")

    with open(filepath, "wb") as f:
        f.write(png_data)


# ---------------------------------------------------------------------------
# 2D Profile & BMesh Geometry Helpers
# ---------------------------------------------------------------------------
def rounded_rect_pts(x0, x1, y0, y1, r_fl, r_fr, r_rr, r_rl, n_arc=14):
    """
    CCW 2D points (in mm) for rectangle [x0, x1] x [y0, y1].
    Corners:
      fl = front-left  (x0, y0)
      fr = front-right (x1, y0)
      rr = rear-right  (x1, y1)
      rl = rear-left   (x0, y1)
    """
    w = x1 - x0
    h = y1 - y0
    max_r = max(0.05, min(w, h) * 0.48)
    r_fl = max(0.05, min(r_fl, max_r))
    r_fr = max(0.05, min(r_fr, max_r))
    r_rr = max(0.05, min(r_rr, max_r))
    r_rl = max(0.05, min(r_rl, max_r))

    corners = [
        (x0 + r_fl, y0 + r_fl, r_fl, math.pi, 1.5 * math.pi),
        (x1 - r_fr, y0 + r_fr, r_fr, 1.5 * math.pi, 2.0 * math.pi),
        (x1 - r_rr, y1 - r_rr, r_rr, 0.0, 0.5 * math.pi),
        (x0 + r_rl, y1 - r_rl, r_rl, 0.5 * math.pi, math.pi),
    ]
    pts = []
    for cx, cy, r, a0, a1 in corners:
        for i in range(n_arc + 1):
            a = a0 + (a1 - a0) * (i / n_arc)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def stadium_pts(w, h, n_arc=12):
    """CCW 2D stadium / pill outline centered at (0, 0), width w >= height h (mm)."""
    r = h * 0.5
    half_straight = max(0.05, (w - h) * 0.5)
    pts = []
    for i in range(n_arc + 1):
        a = -0.5 * math.pi + math.pi * (i / n_arc)
        pts.append((half_straight + r * math.cos(a), r * math.sin(a)))
    for i in range(n_arc + 1):
        a = 0.5 * math.pi + math.pi * (i / n_arc)
        pts.append((-half_straight + r * math.cos(a), r * math.sin(a)))
    return pts


def make_object_from_bmesh(name, bm, material=None, collection=None, smooth_angle_deg=32.0):
    mesh = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    if collection is None:
        bpy.context.collection.objects.link(obj)
    else:
        collection.objects.link(obj)

    if material is not None:
        obj.data.materials.append(material)

    # Smooth shading with sharp CNC creases via EdgeSplit (Blender 5.2 safe, no use_auto_smooth)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if smooth_angle_deg is not None:
        es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        es.split_angle = math.radians(smooth_angle_deg)
        es.use_edge_angle = True
        es.use_edge_sharp = True

    return obj


def build_lofted_solid(name, rings, material=None, collection=None, smooth_angle_deg=26.0):
    """
    Build a watertight lofted solid from rings = [(z_mm, [(x_mm, y_mm), ...]), ...].
    All rings must have equal point counts.
    """
    bm = bmesh.new()
    bm_rings = []
    for z_val, pts in rings:
        ring_verts = [bm.verts.new((mm(x), mm(y), mm(z_val))) for (x, y) in pts]
        bm_rings.append(ring_verts)

    n = len(bm_rings[0])
    for r_i in range(len(bm_rings) - 1):
        r0 = bm_rings[r_i]
        r1 = bm_rings[r_i + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))

    # Cap bottom & top
    bm.faces.new(list(reversed(bm_rings[0])))
    bm.faces.new(bm_rings[-1])

    return make_object_from_bmesh(name, bm, material, collection, smooth_angle_deg)


def apply_boolean_diff(target_obj, cutter_obj):
    """Apply EXACT boolean difference and remove cutter object."""
    mod = target_obj.modifiers.new("BoolCut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    # Move boolean BEFORE EdgeSplit so new cut edges get crisp shading!
    while target_obj.modifiers.find(mod.name) > 0:
        bpy.ops.object.modifier_move_up(modifier=mod.name)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)


def make_box_cutter(name, cx, cy, cz, sx, sy, sz, rot_euler=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= mm(sx)
        v.co.y *= mm(sy)
        v.co.z *= mm(sz)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (mm(cx), mm(cy), mm(cz))
    obj.rotation_euler = Euler(rot_euler, "XYZ")
    return obj


def make_chamfered_pocket_cutter(name, w_inner, h_inner, depth, chamfer, r_inner, loc_mm, rot_euler):
    """
    Build a cutter in local space where -Z is into the part and +Z is proud outside,
    with a crisp 45° chamfer mouth around the opening at Z = 0.
    """
    bm = bmesh.new()
    # Rings along local Z (in mm): from deep inside (-depth) to proud outside (+2.0)
    r_outer = r_inner + chamfer
    rings_def = [
        (-depth, w_inner, h_inner, r_inner),
        (-chamfer, w_inner, h_inner, r_inner),
        (0.0, w_inner + 2 * chamfer, h_inner + 2 * chamfer, r_outer),
        (2.5, w_inner + 2 * chamfer, h_inner + 2 * chamfer, r_outer),
    ]
    bm_rings = []
    for lz, rw, rh, rr in rings_def:
        pts = rounded_rect_pts(-rw / 2, rw / 2, -rh / 2, rh / 2, rr, rr, rr, rr, n_arc=10)
        bm_rings.append([bm.verts.new((mm(x), mm(y), mm(lz))) for (x, y) in pts])
    n = len(bm_rings[0])
    for ri in range(len(bm_rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((bm_rings[ri][i], bm_rings[ri][j], bm_rings[ri + 1][j], bm_rings[ri + 1][i]))
    bm.faces.new(list(reversed(bm_rings[0])))
    bm.faces.new(bm_rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2]))
    obj.rotation_euler = Euler(rot_euler, "XYZ")
    return obj


def make_stadium_pocket_cutter(name, w_inner, h_inner, depth, chamfer, loc_mm, rot_euler):
    """Stadium-shaped chamfered USB-C pocket cutter (local +Z proud outside, -Z into body)."""
    bm = bmesh.new()
    rings_def = [
        (-depth, w_inner, h_inner),
        (-chamfer, w_inner, h_inner),
        (0.0, w_inner + 2 * chamfer, h_inner + 2 * chamfer),
        (2.5, w_inner + 2 * chamfer, h_inner + 2 * chamfer),
    ]
    bm_rings = []
    for lz, rw, rh in rings_def:
        pts = stadium_pts(rw, rh, n_arc=10)
        bm_rings.append([bm.verts.new((mm(x), mm(y), mm(lz))) for (x, y) in pts])
    n = len(bm_rings[0])
    for ri in range(len(bm_rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((bm_rings[ri][i], bm_rings[ri][j], bm_rings[ri + 1][j], bm_rings[ri + 1][i]))
    bm.faces.new(list(reversed(bm_rings[0])))
    bm.faces.new(bm_rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2]))
    obj.rotation_euler = Euler(rot_euler, "XYZ")
    return obj


def make_cyl_pocket_cutter(name, d_inner, depth, chamfer, loc_mm, rot_euler, segs=36):
    """Circular bore cutter with crisp 45° outer chamfer (local +Z proud outside, -Z into body)."""
    bm = bmesh.new()
    r0 = d_inner * 0.5
    r1 = r0 + chamfer
    rings_def = [(-depth, r0), (-chamfer, r0), (0.0, r1), (2.5, r1)]
    bm_rings = []
    for lz, r in rings_def:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ring.append(bm.verts.new((mm(r * math.cos(a)), mm(r * math.sin(a)), mm(lz))))
        bm_rings.append(ring)
    for ri in range(len(bm_rings) - 1):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((bm_rings[ri][i], bm_rings[ri][j], bm_rings[ri + 1][j], bm_rings[ri + 1][i]))
    bm.faces.new(list(reversed(bm_rings[0])))
    bm.faces.new(bm_rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2]))
    obj.rotation_euler = Euler(rot_euler, "XYZ")
    return obj


# ---------------------------------------------------------------------------
# Materials (Blender 5.2 Principled BSDF compatible)
# ---------------------------------------------------------------------------
def build_materials(oled_png_path):
    mats = {}

    # 1. CNC Bead-Blasted Matte-Black Anodized 6061 Aluminum (#17191D)
    m = bpy.data.materials.new("CNC_MatteBlack_Alu")
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#17191D")
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Specular IOR Level"].default_value = 0.50

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2800.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.3
    map_r.inputs["From Max"].default_value = 0.7
    map_r.inputs["To Min"].default_value = 0.31
    map_r.inputs["To Max"].default_value = 0.37

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.00004

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu"] = m

    # 2. Satin-Brass Weighted Base (#C6A054)
    m = bpy.data.materials.new("Satin_Brass")
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#C6A054")
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["Specular IOR Level"].default_value = 0.65

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 12.0, 12.0)  # fine satin horizontal grain
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 900.0
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.03
    bump.inputs["Distance"].default_value = 0.00003
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["brass"] = m

    # 3. Smoky Translucent Polycarbonate Diffuser Rim (Cyan-Violet Addressable RGB Glow)
    m = bpy.data.materials.new("Smoky_PC_Diffuser_RGB")
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#11131A")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Specular IOR Level"].default_value = 0.65
    bsdf.inputs["Coat Weight"].default_value = 0.60
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    bsdf.inputs["Transmission Weight"].default_value = 0.25

    # Smooth spatial cyan -> violet -> magenta addressable RGB gradient across X & Y
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    math_mul = nt.nodes.new("ShaderNodeMath")
    math_mul.operation = "MULTIPLY"
    math_mul.inputs[1].default_value = 0.55
    math_add = nt.nodes.new("ShaderNodeMath")
    math_add.operation = "ADD"
    map_g = nt.nodes.new("ShaderNodeMapRange")
    map_g.inputs["From Min"].default_value = -0.044
    map_g.inputs["From Max"].default_value = 0.048
    map_g.inputs["To Min"].default_value = 0.0
    map_g.inputs["To Max"].default_value = 1.0
    map_g.clamp = True

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    elems[0].position = 0.08
    elems[0].color = hex_to_linear("#00B8FF")  # rich electric cyan (resists AgX whiteout)
    elems[1].position = 0.90
    elems[1].color = hex_to_linear("#C810FF")  # rich neon violet-magenta
    mid = ramp.color_ramp.elements.new(0.46)
    mid.color = hex_to_linear("#3538FF")  # deep electric indigo-violet

    # Subtle Fresnel edge darkening so grazing edges read like smoky dark polycarbonate
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    em_str = nt.nodes.new("ShaderNodeMapRange")
    em_str.inputs["From Min"].default_value = 0.0
    em_str.inputs["From Max"].default_value = 1.0
    em_str.inputs["To Min"].default_value = 0.9
    em_str.inputs["To Max"].default_value = 3.2

    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Y"], math_mul.inputs[0])
    nt.links.new(sep.outputs["X"], math_add.inputs[0])
    nt.links.new(math_mul.outputs["Value"], math_add.inputs[1])
    nt.links.new(math_add.outputs["Value"], map_g.inputs["Value"])
    nt.links.new(map_g.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    nt.links.new(inv.outputs["Value"], em_str.inputs["Value"])
    nt.links.new(em_str.outputs["Result"], bsdf.inputs["Emission Strength"])
    mats["diffuser"] = m

    # 4. Per-Key Subtle RGB Underglow (under OwO Pad keycaps)
    m = bpy.data.materials.new("Key_RGB_Underglow")
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#10141A")
    bsdf.inputs["Roughness"].default_value = 0.3
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_x = nt.nodes.new("ShaderNodeMapRange")
    map_x.inputs["From Min"].default_value = -0.028
    map_x.inputs["From Max"].default_value = 0.028
    map_x.clamp = True
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.1
    ramp.color_ramp.elements[0].color = hex_to_linear("#00E5FF")
    ramp.color_ramp.elements[1].position = 0.9
    ramp.color_ramp.elements[1].color = hex_to_linear("#C820FF")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], map_x.inputs["Value"])
    nt.links.new(map_x.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3.2
    mats["key_rgb"] = m

    # 5. Matte-Black PBT Keycap Material (deep stealth jet-black tactile micro-grain)
    m = bpy.data.materials.new("PBT_Keycap_Black")
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#07080A")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.54
    bsdf.inputs["Specular IOR Level"].default_value = 0.30
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2400.0
    noise.inputs["Detail"].default_value = 8.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.09
    bump.inputs["Distance"].default_value = 0.00005
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["pbt"] = m

    # 6. Matte Silicone Foot Pad
    m = bpy.data.materials.new("Matte_Silicone_Dark")
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#08090B")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.85
    mats["silicone"] = m

    # 7. Dark Insulator / Switch Well Interior / Pogo Housing
    m = bpy.data.materials.new("Dark_Insulator")
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#06070A")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.62
    mats["insulator"] = m

    # 8. 24k Gold Mill-Max Pogo Pins & Target Pads
    m = bpy.data.materials.new("MillMax_Gold")
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#F2BE3A")
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.16
    mats["gold"] = m

    # 9. Nickel-Plated N52 Neodymium Magnets
    m = bpy.data.materials.new("N52_Nickel")
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#C4CBD6")
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.18
    mats["nickel"] = m

    # 10. Dark Gunmetal USB-C Shield Shell
    m = bpy.data.materials.new("USBC_Gunmetal")
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#353A44")
    bsdf.inputs["Metallic"].default_value = 0.94
    bsdf.inputs["Roughness"].default_value = 0.25
    mats["usbc_metal"] = m

    # 11. Glossy Jet-Black OLED Cover Glass Bezel Frame
    m = bpy.data.materials.new("OLED_Glass_Bezel")
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#020304")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["Specular IOR Level"].default_value = 0.70
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Coat Roughness"].default_value = 0.02
    mats["oled_bezel"] = m

    # 12. Active 600x450 AMOLED Emissive Screen (Emission Strength = 3.2)
    m = bpy.data.materials.new("AMOLED_Emissive_Screen")
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["Specular IOR Level"].default_value = 0.45
    bsdf.inputs["Coat Weight"].default_value = 0.80
    bsdf.inputs["Coat Roughness"].default_value = 0.02
    bsdf.inputs["Emission Strength"].default_value = 3.2

    tex_img = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(oled_png_path)
    img.colorspace_settings.name = "sRGB"
    tex_img.image = img
    tex_img.interpolation = "Closest"  # razor-sharp pixel art!
    tex_img.extension = "CLIP"
    nt.links.new(tex_img.outputs["Color"], bsdf.inputs["Emission Color"])
    mats["oled_screen"] = m

    # 13. Subtle Glossy Cover Glass Reflection Overlay (zero Cycles refraction noise)
    m = bpy.data.materials.new("OLED_Cover_Glass_Coat")
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.95, 0.98, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.03
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.14
    math_mul = nt.nodes.new("ShaderNodeMath")
    math_mul.operation = "MULTIPLY"
    math_mul.inputs[1].default_value = 0.38
    nt.links.new(lw.outputs["Fresnel"], math_mul.inputs[0])
    nt.links.new(math_mul.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mats["oled_glass_coat"] = m

    # 14. Acoustic Passive Radiator Backing (ultra-dark acoustic rubber/cone for crisp grille contrast)
    m = bpy.data.materials.new("Acoustic_PR_Dark")
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#030406")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.85
    mats["acoustic_dark"] = m

    # 15. Matte Dark Graphite Studio Desk (#121418)
    m = bpy.data.materials.new("Studio_Desk_Graphite")
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#121418")
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Specular IOR Level"].default_value = 0.42

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1200.0
    noise.inputs["Detail"].default_value = 6.0
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.3
    map_r.inputs["From Max"].default_value = 0.7
    map_r.inputs["To Min"].default_value = 0.36
    map_r.inputs["To Max"].default_value = 0.42

    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = 2800.0
    noise_fine.inputs["Detail"].default_value = 8.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.015
    bump.inputs["Distance"].default_value = 0.00003

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise_fine.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["desk"] = m

    return mats


# ---------------------------------------------------------------------------
# Sub-Assembly Builders
# ---------------------------------------------------------------------------
def build_usbc_port_assembly(name_prefix, loc_mm, rot_euler, mats, parent=None, col=None):
    """
    Build a detailed recessed USB-C receptacle (metal shield sleeve + dark cavity + tongue + gold pins).
    Local frame: +Z points OUT of the wall, -Z goes INTO the housing.
    """
    created = []
    # Outer metallic shield sleeve (stadium tube, 9.0 x 3.2 mm, wall 0.35 mm, depth 2.6 mm)
    bm = bmesh.new()
    outer_pts = stadium_pts(9.0, 3.2, n_arc=10)
    inner_pts = stadium_pts(8.3, 2.5, n_arc=10)
    z_front = -0.35
    z_back = -3.0
    n = len(outer_pts)

    of_v = [bm.verts.new((mm(x), mm(y), mm(z_front))) for (x, y) in outer_pts]
    ob_v = [bm.verts.new((mm(x), mm(y), mm(z_back))) for (x, y) in outer_pts]
    if_v = [bm.verts.new((mm(x), mm(y), mm(z_front))) for (x, y) in inner_pts]
    ib_v = [bm.verts.new((mm(x), mm(y), mm(z_back))) for (x, y) in inner_pts]

    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((of_v[i], of_v[j], if_v[j], if_v[i]))
        bm.faces.new((of_v[j], of_v[i], ob_v[i], ob_v[j]))
        bm.faces.new((if_v[i], if_v[j], ib_v[j], ib_v[i]))
        bm.faces.new((ib_v[i], ib_v[j], ob_v[j], ob_v[i]))

    sleeve = make_object_from_bmesh(f"{name_prefix}_Shield", bm, mats["usbc_metal"], col, 35.0)
    created.append(sleeve)

    # Dark backplate inside USB-C cavity
    bm = bmesh.new()
    v_back = [bm.verts.new((mm(x), mm(y), mm(z_back + 0.1))) for (x, y) in inner_pts]
    bm.faces.new(v_back)
    back = make_object_from_bmesh(f"{name_prefix}_Back", bm, mats["insulator"], col, 35.0)
    created.append(back)

    # Central horizontal black tongue (6.6 x 0.7 mm, depth 2.4 mm)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= mm(6.6)
        v.co.y *= mm(0.7)
        v.co.z = v.co.z * mm(2.2) + mm(-1.75)
    tongue = make_object_from_bmesh(f"{name_prefix}_Tongue", bm, mats["insulator"], col, 20.0)
    created.append(tongue)

    # Tiny gleaming gold contact strips on top & bottom of tongue
    bm = bmesh.new()
    for sx in (-2.4, -1.6, -0.8, 0.0, 0.8, 1.6, 2.4):
        for sy in (-0.37, 0.37):
            ret = bmesh.ops.create_cube(bm, size=1.0)
            for v in ret["verts"]:
                v.co.x = v.co.x * mm(0.32) + mm(sx)
                v.co.y = v.co.y * mm(0.06) + mm(sy)
                v.co.z = v.co.z * mm(1.4) + mm(-1.55)
    pins = make_object_from_bmesh(f"{name_prefix}_Contacts", bm, mats["gold"], col, 20.0)
    created.append(pins)

    for o in created:
        o.location = (mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2]))
        o.rotation_euler = Euler(rot_euler, "XYZ")
        if parent is not None:
            o.parent = parent
    return created


def build_xda_keycap(name, cx_mm, cy_mm, z_base_mm, mats, parent=None, col=None):
    """
    Build a realistic matte-black XDA PBT keycap:
    18.1 x 18.1 mm base, 14.3 x 14.3 mm top, 8.6 mm height, rounded corners,
    genuine spherical-dish concave top depression (~0.85 mm deep).
    """
    bm = bmesh.new()
    w0, w1 = 18.1, 14.3
    h_total = 8.6

    # Lofted smooth skirt profile (6 vertical steps)
    profile = [
        (0.00, 18.10, 1.6),
        (0.35, 18.02, 1.6),
        (3.00, 16.95, 1.8),
        (6.40, 15.35, 2.0),
        (8.15, 14.55, 2.1),
        (8.60, 14.10, 2.1),
    ]
    bm_rings = []
    for dz, w, r in profile:
        pts = rounded_rect_pts(-w / 2, w / 2, -w / 2, w / 2, r, r, r, r, n_arc=8)
        bm_rings.append([bm.verts.new((mm(x), mm(y), mm(dz))) for (x, y) in pts])

    n = len(bm_rings[0])
    for ri in range(len(bm_rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((bm_rings[ri][i], bm_rings[ri][j], bm_rings[ri + 1][j], bm_rings[ri + 1][i]))

    # Concentric concave XDA spherical dish top rings
    top_ring = bm_rings[-1]
    dish_steps = [
        (0.84, -0.22),
        (0.62, -0.52),
        (0.38, -0.75),
        (0.16, -0.86),
    ]
    prev_ring = top_ring
    for scale_f, dz_dish in dish_steps:
        next_ring = []
        for v in top_ring:
            nv = bm.verts.new((v.co.x * scale_f, v.co.y * scale_f, mm(h_total + dz_dish)))
            next_ring.append(nv)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[j], next_ring[j], next_ring[i]))
        prev_ring = next_ring

    center_v = bm.verts.new((0.0, 0.0, mm(h_total - 0.90)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[j], center_v))

    # Bottom cap
    bm.faces.new(list(reversed(bm_rings[0])))

    obj = make_object_from_bmesh(name, bm, mats["pbt"], col, smooth_angle_deg=48.0)
    obj.location = (mm(cx_mm), mm(cy_mm), mm(z_base_mm))
    if parent is not None:
        obj.parent = parent
    return obj


def build_hex_perforated_grille(name, outer_r_mm, active_r_mm, hole_r_mm, pitch_mm, thick_mm, mats, col):
    """
    Build a genuine manifold CNC circular micro-perforated acoustic grille disc
    with real extruded hexagonal-grid circular through-holes (zero booleans!).
    Local frame: disc in XY plane, front face at Z = 0, extruded to Z = -thick_mm.
    """
    bm = bmesh.new()
    # Hexagonal cell geometry:
    # Flat-topped or pointy-topped hex tiles of center-to-center pitch `pitch_mm`
    # Circumradius of each regular hex tile = pitch / sqrt(3)
    hex_R = pitch_mm / math.sqrt(3.0)
    n_hole = 12  # 12 verts around each hole -> 2 quads per hex edge = 12 clean quads/cell!

    dx = pitch_mm
    dy = pitch_mm * math.sqrt(3.0) * 0.5

    cells = []
    max_row = int(active_r_mm / dy) + 2
    max_col = int(active_r_mm / dx) + 2
    for row in range(-max_row, max_row + 1):
        for col_i in range(-max_col, max_col + 1):
            cx = col_i * dx + (0.5 * dx if (row % 2) != 0 else 0.0)
            cy = row * dy
            if math.hypot(cx, cy) <= active_r_mm - hole_r_mm * 0.8:
                cells.append((cx, cy))

    # Build each perforated hex cell (front ring, chamfered lip, inner hole barrel, back ring)
    chamf = 0.14  # subtle crisp micro-chamfer on every CNC hole lip
    for cx, cy in cells:
        # 12 outer boundary points along the 6 edges of the regular hexagon (corners + midpoints)
        hex_corners = []
        for k in range(6):
            ang = math.radians(30.0 + k * 60.0)
            hex_corners.append((cx + hex_R * math.cos(ang), cy + hex_R * math.sin(ang)))
        outer_12 = []
        for k in range(6):
            p0 = hex_corners[k]
            p1 = hex_corners[(k + 1) % 6]
            outer_12.append(p0)
            outer_12.append(((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5))

        # 12 inner circle points aligned in angle with outer_12
        chamf_12 = []
        hole_12 = []
        for k in range(n_hole):
            ang = math.radians(30.0 + k * 30.0)
            chamf_12.append((cx + (hole_r_mm + chamf) * math.cos(ang), cy + (hole_r_mm + chamf) * math.sin(ang)))
            hole_12.append((cx + hole_r_mm * math.cos(ang), cy + hole_r_mm * math.sin(ang)))

        v_out_f = [bm.verts.new((mm(x), mm(y), 0.0)) for (x, y) in outer_12]
        v_ch_f = [bm.verts.new((mm(x), mm(y), 0.0)) for (x, y) in chamf_12]
        v_hl_c = [bm.verts.new((mm(x), mm(y), mm(-chamf))) for (x, y) in hole_12]
        v_hl_b = [bm.verts.new((mm(x), mm(y), mm(-thick_mm))) for (x, y) in hole_12]

        for i in range(n_hole):
            j = (i + 1) % n_hole
            # Front web surface
            bm.faces.new((v_out_f[i], v_out_f[j], v_ch_f[j], v_ch_f[i]))
            # 45° CNC micro-chamfer into hole
            bm.faces.new((v_ch_f[i], v_ch_f[j], v_hl_c[j], v_hl_c[i]))
            # Hole barrel wall
            bm.faces.new((v_hl_c[i], v_hl_c[j], v_hl_b[j], v_hl_b[i]))

    # Merge shared hex boundary vertices cleanly
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=mm(0.02))

    # Solid circular surround bezel ring bridging active_r_mm-1.8 out to outer_r_mm
    segs = 72
    r_in_ring = active_r_mm - 1.5
    r_out_ring = outer_r_mm
    ring_in_f = []
    ring_out_f = []
    ring_out_b = []
    ring_in_b = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring_in_f.append(bm.verts.new((mm(r_in_ring * ca), mm(r_in_ring * sa), mm(0.01))))
        ring_out_f.append(bm.verts.new((mm(r_out_ring * ca), mm(r_out_ring * sa), mm(0.01))))
        ring_out_b.append(bm.verts.new((mm(r_out_ring * ca), mm(r_out_ring * sa), mm(-thick_mm))))
        ring_in_b.append(bm.verts.new((mm(r_in_ring * ca), mm(r_in_ring * sa), mm(-thick_mm))))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ring_in_f[i], ring_out_f[i], ring_out_f[j], ring_in_f[j]))
        bm.faces.new((ring_out_f[i], ring_out_b[i], ring_out_b[j], ring_out_f[j]))
        bm.faces.new((ring_in_b[i], ring_in_f[i], ring_in_f[j], ring_in_b[j]))

    return make_object_from_bmesh(name, bm, mats["alu"], col, smooth_angle_deg=30.0)


# ---------------------------------------------------------------------------
# Device 1: Shared OwO Pad (75.0 x 56.6 x 20.0 mm)
# ---------------------------------------------------------------------------
def build_owo_pad(mats, col):
    """
    Build OwO Pad rooted at an Empty pivot at (0, 0, 0) so we can cleanly
    dock (Y=0, rot=0) or detach (Y=-35mm, rot=+12°).
    Pad local coordinates (docked):
      X in [-37.5, +37.5] (75.0 mm W)
      Y in [-56.6,   0.0] (56.6 mm D, rear mating face at Y=0.0)
      Z in [  0.0,  20.0] (20.0 mm body H, keycap tops at Z=28.2 mm)
    """
    root = bpy.data.objects.new("OwO_Pad_Root", None)
    col.objects.link(root)

    def pad_pts(inset=0.0):
        return rounded_rect_pts(
            -37.5 + inset,
            37.5 - inset,
            -56.6 + inset,
            0.0 - inset,
            max(1.0, 13.0 - inset),  # front-left R13
            max(1.0, 13.0 - inset),  # front-right R13
            max(1.0, 11.0 - inset),  # rear-right R11
            max(1.0, 11.0 - inset),  # rear-left R11
            n_arc=14,
        )

    # 1. Recessed Matte-Black Silicone Foot Pad (1.0 mm desk gap)
    foot_rings = [
        (0.0, pad_pts(5.0)),
        (1.4, pad_pts(4.6)),
    ]
    foot = build_lofted_solid("Pad_Silicone_Foot", foot_rings, mats["silicone"], col, 30.0)
    foot.parent = root

    # 2. Satin-Brass Weighted Base Plinth (3.5 mm thick: Z = 1.0..4.5 mm)
    brass_rings = [
        (1.0, pad_pts(0.60)),
        (1.6, pad_pts(0.00)),
        (4.1, pad_pts(0.00)),
        (4.5, pad_pts(0.40)),
    ]
    brass = build_lofted_solid("Pad_Brass_Base", brass_rings, mats["brass"], col, 24.0)
    brass.parent = root

    # 3. Smoky Translucent Polycarbonate Diffuser Rim (2.2 mm: Z = 4.5..6.7 mm)
    diff_rings = [
        (4.50, pad_pts(0.40)),
        (4.68, pad_pts(0.12)),
        (6.52, pad_pts(0.12)),
        (6.70, pad_pts(0.40)),
    ]
    diff = build_lofted_solid("Pad_Diffuser_Rim", diff_rings, mats["diffuser"], col, 28.0)
    diff.parent = root

    # 4. CNC Matte-Black Aluminum Upper Shell (Z = 6.7..20.0 mm, crisp 42.5° top shoulder chamfers)
    # 42.5° chamfer: dz = 2.95 mm -> dxy = 2.95 / tan(42.5°) = 3.22 mm
    shell_rings = [
        (6.70, pad_pts(0.35)),
        (7.00, pad_pts(0.00)),
        (16.95, pad_pts(0.00)),
        (17.05, pad_pts(0.10)),
        (19.90, pad_pts(3.22)),  # exact 42.5° faceted shoulder
        (20.00, pad_pts(3.36)),  # razor-crisp micro-bevel at top ridge
    ]
    shell = build_lofted_solid("Pad_Alu_Shell", shell_rings, mats["alu"], col, 22.0)

    # Boolean cuts into Pad Aluminum Shell (clean planar faces!)
    # (a) Top switch well cutout (58.6 x 20.6 mm, centered at X=0, Y=-27.0 mm, chamfered rim)
    well_cut = make_chamfered_pocket_cutter(
        "Tmp_Pad_WellCut", 58.6, 20.6, depth=4.5, chamfer=0.55, r_inner=2.4, loc_mm=(0.0, -27.0, 20.0), rot_euler=(0, 0, 0)
    )
    apply_boolean_diff(shell, well_cut)

    # (b) Rear 1.05 mm alignment relief step matching Terminal's 1.0 mm lip (Z = 8.4..9.9 mm, X in [-25.2, +25.2])
    lip_cut = make_box_cutter("Tmp_Pad_LipCut", 0.0, -0.5, 9.15, 50.6, 2.2, 1.55)
    apply_boolean_diff(shell, lip_cut)

    # (c) Rear pogo target insulator recess (13.6 x 5.2 mm at X=0, Y=0, Z=13.5 mm)
    pogo_cut = make_chamfered_pocket_cutter(
        "Tmp_Pad_PogoCut",
        13.6,
        5.2,
        depth=1.6,
        chamfer=0.25,
        r_inner=0.9,
        loc_mm=(0.0, 0.0, 13.5),
        rot_euler=(-math.pi / 2, 0, 0),
    )
    apply_boolean_diff(shell, pogo_cut)

    # (d) Rear 2x flanking Ø6.0 mm N52 magnet bores (X = ±22.0 mm, Z = 13.5 mm)
    for sx in (-22.0, 22.0):
        mc = make_cyl_pocket_cutter(
            f"Tmp_Pad_MagCut_{sx}",
            d_inner=6.1,
            depth=1.6,
            chamfer=0.25,
            loc_mm=(sx, 0.0, 13.5),
            rot_euler=(-math.pi / 2, 0, 0),
        )
        apply_boolean_diff(shell, mc)

    # (e) Standalone USB-C port on LEFT REAR FLANK (X = -37.5 mm, Y = -18.0 mm, Z = 11.8 mm)
    # Local +Z points outward (-X) -> rot_euler = (math.pi/2, 0, math.pi/2) -> wait: let's verify axis!
    # We want local +Z -> world -X, local +X -> world -Y (horizontal port width), local +Y -> world +Z (port height)!
    # Check Euler (math.pi/2, 0, math.pi/2) in XYZ:
    #   Rx(90): (x, y, z) -> (x, -z, y)
    #   Rz(90): (x, -z, y) -> (z, x, y) -> local +Z -> +X! So Rz(-90) gives local +Z -> -X!
    # Let's verify Rx(90) then Rz(-90):
    #   local (1,0,0) -> (1,0,0) -> (0,-1,0) [-Y, horizontal along flank!]
    #   local (0,1,0) -> (0,0,1) -> (0,0,1)  [+Z, vertical port height!]
    #   local (0,0,1) -> (0,-1,0)-> (-1,0,0) [-X, pointing outward left!]  EXACT!
    usbc_rot_left = (math.pi / 2, 0.0, -math.pi / 2)
    pad_usbc_cut = make_stadium_pocket_cutter(
        "Tmp_Pad_USBC_Cut",
        w_inner=9.2,
        h_inner=3.4,
        depth=3.0,
        chamfer=0.65,
        loc_mm=(-37.5, -18.0, 11.8),
        rot_euler=usbc_rot_left,
    )
    apply_boolean_diff(shell, pad_usbc_cut)
    shell.parent = root

    # Standalone USB-C receptacle inside left rear flank pocket
    build_usbc_port_assembly("Pad_Standalone_USBC", (-37.5, -18.0, 11.8), usbc_rot_left, mats, parent=root, col=col)

    # 5. Switch Plate + Per-Key Subtle RGB Underglow + 3x XDA PBT Keycaps (Z top = 28.2 mm)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= mm(58.4)
        v.co.y = v.co.y * mm(20.4) + mm(-27.0)
        v.co.z = v.co.z * mm(1.2) + mm(16.6)
    plate = make_object_from_bmesh("Pad_Switch_Plate", bm, mats["insulator"], col, 20.0)
    plate.parent = root

    # Subtle per-key RGB underglow bars peeking beneath the 3 keycaps
    for idx, kx in enumerate((-19.05, 0.0, 19.05)):
        # Dark switch housing collar
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x = v.co.x * mm(14.0) + mm(kx)
            v.co.y = v.co.y * mm(14.0) + mm(-27.0)
            v.co.z = v.co.z * mm(3.2) + mm(18.6)
        sw = make_object_from_bmesh(f"Pad_Switch_{idx}", bm, mats["insulator"], col, 20.0)
        sw.parent = root

        # Subtle glowing cyan/violet SMD LED diffuser ring around switch base
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x = v.co.x * mm(15.6) + mm(kx)
            v.co.y = v.co.y * mm(15.6) + mm(-27.0)
            v.co.z = v.co.z * mm(1.2) + mm(17.8)
        glow = make_object_from_bmesh(f"Pad_KeyGlow_{idx}", bm, mats["key_rgb"], col, 20.0)
        glow.parent = root

        # Matte-black XDA PBT Keycap (base at Z=19.6 mm -> top rim at exact Z=28.2 mm!)
        build_xda_keycap(f"Pad_Keycap_{idx}", kx, -27.0, 19.6, mats, parent=root, col=col)

    # 6. Rear Mating Face Details on OwO Pad (Y = 0.0 mm):
    # Centered dark insulator block + 4x flush gold Mill-Max target contact pads (2.54 mm pitch)
    bm = bmesh.new()
    pts = rounded_rect_pts(-6.75, 6.75, -2.55, 2.55, 0.85, 0.85, 0.85, 0.85, n_arc=8)
    r0 = [bm.verts.new((mm(x), mm(-1.4), mm(z + 13.5))) for (x, z) in pts]
    r1 = [bm.verts.new((mm(x), mm(-0.08), mm(z + 13.5))) for (x, z) in pts]
    n = len(r0)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r1)
    ins = make_object_from_bmesh("Pad_Pogo_Insulator", bm, mats["insulator"], col, 25.0)
    ins.parent = root

    for pi, px in enumerate((-3.81, -1.27, 1.27, 3.81)):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=24, radius1=mm(1.0), radius2=mm(0.95), depth=mm(0.4)
        )
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(mm(px), mm(-0.12), mm(13.5)))
        pad_disc = make_object_from_bmesh(f"Pad_TargetPad_{pi}", bm, mats["gold"], col, 30.0)
        pad_disc.parent = root

    # 2x flanking flush circular nickel-plated Ø6.0 mm N52 magnet seats (X = ±22.0 mm, Z = 13.5 mm)
    for mi, mx in enumerate((-22.0, 22.0)):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=36, radius1=mm(3.0), radius2=mm(2.92), depth=mm(1.5)
        )
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(mm(mx), mm(-0.72), mm(13.5)))
        mag = make_object_from_bmesh(f"Pad_N52_Magnet_{mi}", bm, mats["nickel"], col, 30.0)
        mag.parent = root

    return root


# ---------------------------------------------------------------------------
# Device 2: OwO Terminal — Concept A: "Faceted Stealth Twin" (75 x 74 x 72 mm)
# ---------------------------------------------------------------------------
def build_owo_terminal(mats, col):
    """
    Build OwO Terminal Concept A ("Faceted Stealth Twin"):
      X in [-37.5, +37.5] (75.0 mm W — exact twin match to OwO Pad)
      Y in [  0.0, +74.0] (74.0 mm D — front mating dock face at Y = 0.0)
      Z in [  0.0, +72.0] (72.0 mm H — 10° backward-tilted front screen face above Z=20 mm)
    """
    root = bpy.data.objects.new("OwO_Terminal_Root", None)
    col.objects.link(root)

    tilt_rad = math.radians(10.0)
    tan_tilt = math.tan(tilt_rad)
    cos_tilt = math.cos(tilt_rad)
    sin_tilt = math.sin(tilt_rad)

    def term_pts(z_mm, inset_x=0.0, inset_front=0.0, inset_rear=0.0):
        # Front face vertical (Y=0) up to Z=20.0 mm, then 10° backward tilt above Z=20.0 mm
        y_front = 0.0 if z_mm <= 20.0 else (z_mm - 20.0) * tan_tilt
        x0 = -37.5 + inset_x
        x1 = 37.5 - inset_x
        y0 = y_front + inset_front
        y1 = 74.0 - inset_rear
        r_front = max(1.0, 6.0 - 0.5 * (inset_x + inset_front))
        r_rear = max(1.0, 11.0 - 0.5 * (inset_x + inset_rear))
        return rounded_rect_pts(x0, x1, y0, y1, r_front, r_front, r_rear, r_rear, n_arc=14)

    # 1. Recessed Silicone Foot Pad (1.0 mm desk shadow gap matching OwO Pad)
    foot_rings = [
        (0.0, term_pts(0.0, 5.2, 5.2, 5.2)),
        (1.5, term_pts(1.5, 4.8, 4.8, 4.8)),
    ]
    foot = build_lofted_solid("Term_Silicone_Foot", foot_rings, mats["silicone"], col, 30.0)
    foot.parent = root

    # 2. Heavy 5.0 mm Chamfered Satin-Brass Weighted Base Plinth (Z = 1.0..6.0 mm)
    brass_rings = [
        (1.0, term_pts(1.0, 0.80, 0.80, 0.80)),
        (1.8, term_pts(1.8, 0.00, 0.00, 0.00)),
        (5.45, term_pts(5.45, 0.00, 0.00, 0.00)),
        (6.0, term_pts(6.0, 0.50, 0.50, 0.50)),
    ]
    brass = build_lofted_solid("Term_Brass_Base", brass_rings, mats["brass"], col, 24.0)
    brass.parent = root

    # 3. Continuous 2.5 mm Smoky Polycarbonate Diffuser Rim (Z = 6.0..8.5 mm)
    diff_rings = [
        (6.00, term_pts(6.00, 0.45, 0.45, 0.45)),
        (6.20, term_pts(6.20, 0.12, 0.12, 0.12)),
        (8.30, term_pts(8.30, 0.12, 0.12, 0.12)),
        (8.50, term_pts(8.50, 0.45, 0.45, 0.45)),
    ]
    diff = build_lofted_solid("Term_Diffuser_Rim", diff_rings, mats["diffuser"], col, 28.0)
    diff.parent = root

    # 4. CNC Matte-Black Anodized 6061 Aluminum Upper Monolith (Z = 8.5..72.0 mm)
    # Signature 42.5° faceted top shoulder chamfers: dz = 4.5 mm -> dxy = 4.91 mm
    chamf_xy = 4.50 / math.tan(math.radians(42.5))  # 4.911 mm
    shell_rings = [
        (8.50, term_pts(8.50, 0.35, 0.35, 0.35)),
        (8.85, term_pts(8.85, 0.00, 0.00, 0.00)),
        (19.70, term_pts(19.70, 0.00, 0.00, 0.00)),
        (20.30, term_pts(20.30, 0.00, 0.00, 0.00)),  # crisp 10° tilt transition
        (67.35, term_pts(67.35, 0.00, 0.00, 0.00)),
        (67.50, term_pts(67.50, 0.12, 0.12, 0.12)),  # micro-break into 42.5° shoulder
        (71.85, term_pts(71.85, chamf_xy, chamf_xy, chamf_xy)),
        (72.00, term_pts(72.00, chamf_xy + 0.18, chamf_xy + 0.18, chamf_xy + 0.18)),
    ]
    shell = build_lofted_solid("Term_Alu_Shell", shell_rings, mats["alu"], col, 20.0)

    # --- Boolean Cuts into Terminal Aluminum Shell ---
    # (a) Front 2.41" 4:3 AMOLED Recessed Chamfered Bezel Pocket on 10°-tilted face
    # Front face normal n = (0, -cos(10°), +sin(10°)), up tangent u = (0, +sin(10°), +cos(10°))
    # Screen center at s = 26.2 mm up the tilted face from (0, 0, 20.0)
    s_ctr = 26.2
    scr_y = s_ctr * sin_tilt
    scr_z = 20.0 + s_ctr * cos_tilt
    # Local frame where +Z = outward front normal (0, -cos10, +sin10), +Y = face up (0, +sin10, +cos10), +X = world +X:
    # Rx(80°) maps (0,0,1) -> (0, -sin80, cos80) = (0, -cos10, sin10) AND (0,1,0) -> (0, cos80, sin80) = (0, sin10, cos10)!
    scr_rot = (math.radians(80.0), 0.0, 0.0)

    oled_cut = make_chamfered_pocket_cutter(
        "Tmp_Term_OLED_Cut",
        w_inner=51.66,
        h_inner=38.82,
        depth=2.8,
        chamfer=1.35,  # generous crisp 45° CNC aluminum bezel catching OLED glow!
        r_inner=2.2,
        loc_mm=(0.0, scr_y, scr_z),
        rot_euler=scr_rot,
    )
    apply_boolean_diff(shell, oled_cut)

    # (b) Front dock pogo insulator recess (13.6 x 5.2 mm at X=0, Y=0, Z=13.5 mm)
    # Local +Z -> -Y: Rx(90°) maps (0,0,1) -> (0,-1,0) and (0,1,0) -> (0,0,1)!
    front_rot = (math.pi / 2, 0.0, 0.0)
    pogo_cut = make_chamfered_pocket_cutter(
        "Tmp_Term_PogoCut",
        13.6,
        5.2,
        depth=1.8,
        chamfer=0.25,
        r_inner=0.9,
        loc_mm=(0.0, 0.0, 13.5),
        rot_euler=front_rot,
    )
    apply_boolean_diff(shell, pogo_cut)

    # (c) Front dock 2x flanking Ø6.0 mm N52 magnet bores (X = ±22.0 mm, Z = 13.5 mm)
    for sx in (-22.0, 22.0):
        mc = make_cyl_pocket_cutter(
            f"Tmp_Term_MagCut_{sx}",
            d_inner=6.1,
            depth=1.8,
            chamfer=0.25,
            loc_mm=(sx, 0.0, 13.5),
            rot_euler=front_rot,
        )
        apply_boolean_diff(shell, mc)

    # (d) Rear face 2x USB-C ports (Upstream Host X=-13.0, Hub Port 1 X=+13.0, Z=12.2 mm, Y=74.0 mm)
    # Local +Z -> +Y: Rx(-90°) maps (0,0,1) -> (0,+1,0), (0,1,0) -> (0,0,-1), (1,0,0) -> (1,0,0)
    rear_rot = (-math.pi / 2, 0.0, 0.0)
    for idx, ux in enumerate((-13.0, 13.0)):
        uc = make_stadium_pocket_cutter(
            f"Tmp_Term_USBC_Cut_{idx}",
            w_inner=9.2,
            h_inner=3.4,
            depth=3.2,
            chamfer=0.70,
            loc_mm=(ux, 74.0, 12.2),
            rot_euler=rear_rot,
        )
        apply_boolean_diff(shell, uc)

    # (e) Rear face Ø50 mm CNC circular acoustic grille bay (X=0, Y=74.0, Z=42.0 mm)
    grille_cut = make_cyl_pocket_cutter(
        "Tmp_Term_GrilleBay",
        d_inner=50.6,
        depth=3.2,
        chamfer=0.55,
        loc_mm=(0.0, 74.0, 42.0),
        rot_euler=rear_rot,
        segs=72,
    )
    apply_boolean_diff(shell, grille_cut)
    shell.parent = root

    # --- Front 1.0 mm Precision Alignment Lip (Z = 8.5..9.8 mm, X in [-24.8, +24.8], protrudes to Y = -1.0 mm) ---
    lip_rings = [
        (8.55, rounded_rect_pts(-24.4, 24.4, -0.75, 0.8, 0.4, 0.4, 0.4, 0.4, n_arc=6)),
        (8.80, rounded_rect_pts(-24.8, 24.8, -1.00, 0.8, 0.5, 0.5, 0.4, 0.4, n_arc=6)),
        (9.55, rounded_rect_pts(-24.8, 24.8, -1.00, 0.8, 0.5, 0.5, 0.4, 0.4, n_arc=6)),
        (9.80, rounded_rect_pts(-24.4, 24.4, -0.75, 0.8, 0.4, 0.4, 0.4, 0.4, n_arc=6)),
    ]
    lip = build_lofted_solid("Term_Alignment_Lip", lip_rings, mats["alu"], col, 24.0)
    lip.parent = root

    # --- Front Dock Pogo Insulator + 4x Gold Spring-Loaded Mill-Max Pogo Pins (2.54 mm pitch) ---
    bm = bmesh.new()
    pts = rounded_rect_pts(-6.75, 6.75, -2.55, 2.55, 0.85, 0.85, 0.85, 0.85, n_arc=8)
    r0 = [bm.verts.new((mm(x), mm(0.10), mm(z + 13.5))) for (x, z) in pts]
    r1 = [bm.verts.new((mm(x), mm(1.60), mm(z + 13.5))) for (x, z) in pts]
    n = len(r0)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r1)
    ins = make_object_from_bmesh("Term_Pogo_Insulator", bm, mats["insulator"], col, 25.0)
    ins.parent = root

    pogo_plungers = []
    for pi, px in enumerate((-3.81, -1.27, 1.27, 3.81)):
        # Fixed gold collar/barrel
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=24, radius1=mm(0.84), radius2=mm(0.80), depth=mm(1.2)
        )
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(mm(px), mm(0.25), mm(13.5)))
        collar = make_object_from_bmesh(f"Term_PogoCollar_{pi}", bm, mats["gold"], col, 35.0)
        collar.parent = root

        # Spring-loaded gold plunger (protrudes 1.45 mm forward to Y = -1.45 mm when detached!)
        bm = bmesh.new()
        # Stepped plunger cylinder + hemispherical rounded gold tip
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=24, radius1=mm(0.48), radius2=mm(0.48), depth=mm(1.5)
        )
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(mm(0.0), mm(-0.40), mm(0.0)))
        tip = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=mm(0.48))
        bmesh.ops.translate(bm, verts=tip["verts"], vec=(mm(0.0), mm(-1.12), mm(0.0)))
        plunger = make_object_from_bmesh(f"Term_PogoPlunger_{pi}", bm, mats["gold"], col, 45.0)
        plunger.location = (mm(px), 0.0, mm(13.5))
        plunger.parent = root
        pogo_plungers.append(plunger)

    # --- Front Dock 2x Flanking Flush Nickel-Plated Ø6.0 mm N52 Magnets ---
    for mi, mx in enumerate((-22.0, 22.0)):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=36, radius1=mm(2.96), radius2=mm(3.0), depth=mm(1.6)
        )
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(mm(mx), mm(0.75), mm(13.5)))
        mag = make_object_from_bmesh(f"Term_N52_Magnet_{mi}", bm, mats["nickel"], col, 30.0)
        mag.parent = root

    # --- 2.41" 4:3 Landscape AMOLED Assembly on 10°-Tilted Front Face ---
    # 1. Glossy jet-black cover glass bezel backing (51.56 x 38.72 mm, recessed 1.35 mm)
    n_vec = Vector((0.0, -cos_tilt, sin_tilt))
    ctr_pos = Vector((0.0, scr_y, scr_z))

    def screen_loc(depth_mm):
        p = ctr_pos - n_vec * depth_mm
        return (mm(p.x), mm(p.y), mm(p.z))

    bm = bmesh.new()
    pts = rounded_rect_pts(-25.78, 25.78, -19.36, 19.36, 2.1, 2.1, 2.1, 2.1, n_arc=10)
    r0 = [bm.verts.new((mm(x), mm(y), mm(-0.8))) for (x, y) in pts]
    r1 = [bm.verts.new((mm(x), mm(y), mm(0.0))) for (x, y) in pts]
    n = len(r0)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r1)
    bezel = make_object_from_bmesh("Term_OLED_CoverGlass_Bezel", bm, mats["oled_bezel"], col, 25.0)
    bezel.location = screen_loc(1.38)
    bezel.rotation_euler = Euler(scr_rot, "XYZ")
    bezel.parent = root

    # 2. Active Emissive 600x450 AMOLED Quad (48.96 x 36.72 mm) with exact 1:1 UV mapping
    bm = bmesh.new()
    hw, hh = mm(48.96 * 0.5), mm(36.72 * 0.5)
    v0 = bm.verts.new((-hw, -hh, 0.0))
    v1 = bm.verts.new((hw, -hh, 0.0))
    v2 = bm.verts.new((hw, hh, 0.0))
    v3 = bm.verts.new((-hw, hh, 0.0))
    face = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv
    oled_quad = make_object_from_bmesh("Term_AMOLED_Active", bm, mats["oled_screen"], col, None)
    oled_quad.location = screen_loc(1.33)
    oled_quad.rotation_euler = Euler(scr_rot, "XYZ")
    oled_quad.parent = root

    # 3. Ultra-clean glossy cover glass reflection sheet (51.56 x 38.72 mm, 0.08 mm proud of active OLED)
    bm = bmesh.new()
    pts = rounded_rect_pts(-25.78, 25.78, -19.36, 19.36, 2.1, 2.1, 2.1, 2.1, n_arc=10)
    verts = [bm.verts.new((mm(x), mm(y), 0.0)) for (x, y) in pts]
    bm.faces.new(verts)
    glass_coat = make_object_from_bmesh("Term_OLED_Glass_Reflection", bm, mats["oled_glass_coat"], col, None)
    glass_coat.location = screen_loc(1.25)
    glass_coat.rotation_euler = Euler(scr_rot, "XYZ")
    glass_coat.parent = root

    # --- Rear Face USB-C Receptacles (Upstream Host PC + Hub Port 1 Downstream) ---
    build_usbc_port_assembly("Term_Rear_USBC_Host", (-13.0, 74.0, 12.2), rear_rot, mats, parent=root, col=col)
    build_usbc_port_assembly("Term_Rear_USBC_Hub1", (13.0, 74.0, 12.2), rear_rot, mats, parent=root, col=col)

    # --- Rear Face Ø50 mm CNC Circular Micro-Perforated Acoustic Grille Array ---
    grille = build_hex_perforated_grille(
        "Term_Rear_Acoustic_Grille",
        outer_r_mm=25.4,
        active_r_mm=24.4,
        hole_r_mm=0.72,
        pitch_mm=2.45,
        thick_mm=1.8,
        mats=mats,
        col=col,
    )
    grille.location = (0.0, mm(73.75), mm(42.0))  # subtly stepped 0.25 mm inside chamfered CNC bay!
    grille.rotation_euler = Euler(rear_rot, "XYZ")
    grille.parent = root

    # Dark acoustic passive radiator diaphragm behind the CNC micro-perforated grille (DMA58-PR depth!)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=48, radius1=mm(25.2), radius2=mm(25.2), depth=mm(0.8)
    )
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
    pr_back = make_object_from_bmesh("Term_Acoustic_PR_Backing", bm, mats["acoustic_dark"], col, 30.0)
    pr_back.location = (0.0, mm(71.5), mm(42.0))
    pr_back.parent = root

    return root, pogo_plungers


# ---------------------------------------------------------------------------
# Studio Stage, Cameras & Lighting
# ---------------------------------------------------------------------------
def build_studio_desk(mats, col):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=8, y_segments=8, size=1.4)
    desk = make_object_from_bmesh("Studio_Desk", bm, mats["desk"], col, None)
    desk.location = (0.0, 0.0, 0.0)
    return desk


def make_area_light(name, loc_mm, target_mm, energy, size_x_m, size_y_m, color_hex, col):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.shape = "RECTANGLE"
    ld.size = size_x_m
    ld.size_y = size_y_m
    ld.color = hex_to_linear(color_hex)[:3]
    ld.spread = math.radians(105.0)
    obj = bpy.data.objects.new(name, ld)
    col.objects.link(obj)
    obj.location = (mm(loc_mm[0]), mm(loc_mm[1]), mm(loc_mm[2]))
    aim_at(obj, target_mm)
    return obj


def aim_at(obj, target_mm):
    direction = Vector((mm(target_mm[0]), mm(target_mm[1]), mm(target_mm[2]))) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def setup_studio_lights(col):
    """Create 3-point + top softbox dark-studio lighting (retunable per shot)."""
    lights = {}
    lights["key"] = make_area_light("Light_Key", (280, -300, 310), (0, 5, 32), 3.4, 0.36, 0.24, "#FFF4E8", col)
    lights["rim"] = make_area_light("Light_Rim", (-260, 270, 260), (0, 12, 42), 5.8, 0.44, 0.10, "#C8E6FF", col)
    lights["fill"] = make_area_light("Light_Fill", (-320, -240, 160), (0, 5, 28), 0.9, 0.44, 0.30, "#DCE8FF", col)
    lights["top"] = make_area_light("Light_TopStrip", (0, 10, 380), (0, 10, 40), 1.3, 0.40, 0.09, "#F0F6FF", col)
    lights["dock_accent"] = make_area_light(
        "Light_DockAccent", (-90, -160, 75), (0, 0, 13), 0.0, 0.14, 0.10, "#FFF7EC", col
    )
    return lights


def configure_lights_for_view(lights, mode):
    if mode == "front":
        lights["key"].location = (mm(280), mm(-290), mm(290))
        aim_at(lights["key"], (0, 8, 32))
        lights["key"].data.energy = 3.2

        lights["rim"].location = (mm(-250), mm(260), mm(250))
        aim_at(lights["rim"], (0, 12, 42))
        lights["rim"].data.energy = 5.8

        lights["fill"].location = (mm(-320), mm(-240), mm(160))
        aim_at(lights["fill"], (0, 0, 28))
        lights["fill"].data.energy = 0.85

        lights["top"].location = (mm(20), mm(20), mm(380))
        aim_at(lights["top"], (0, 15, 35))
        lights["top"].data.energy = 1.35

        lights["dock_accent"].data.energy = 0.0

    elif mode == "pogo":
        lights["key"].location = (mm(270), mm(-310), mm(280))
        aim_at(lights["key"], (0, -12, 24))
        lights["key"].data.energy = 3.2

        lights["rim"].location = (mm(-260), mm(240), mm(255))
        aim_at(lights["rim"], (0, 5, 38))
        lights["rim"].data.energy = 5.4

        lights["fill"].location = (mm(-320), mm(-260), mm(155))
        aim_at(lights["fill"], (-15, -24, 20))
        lights["fill"].data.energy = 1.15

        lights["top"].location = (mm(0), mm(-10), mm(380))
        aim_at(lights["top"], (0, -10, 22))
        lights["top"].data.energy = 1.3

        # Crisp warm-white accent angled directly onto the gold pogo pins, nickel N52 magnets & 1.0 mm step
        lights["dock_accent"].location = (mm(-85), mm(-155), mm(72))
        aim_at(lights["dock_accent"], (-4, -2, 13))
        lights["dock_accent"].data.energy = 1.05

    elif mode == "rear":
        # Mirror dark-studio 3-point rig for the rear CNC grille, USB-C ports, brass plinth & 42.5° chamfers
        lights["key"].location = (mm(-260), mm(320), mm(275))
        aim_at(lights["key"], (0, 58, 36))
        lights["key"].data.energy = 3.5

        lights["rim"].location = (mm(270), mm(-210), mm(255))
        aim_at(lights["rim"], (0, 40, 42))
        lights["rim"].data.energy = 6.2

        lights["fill"].location = (mm(320), mm(260), mm(160))
        aim_at(lights["fill"], (0, 55, 28))
        lights["fill"].data.energy = 1.1

        lights["top"].location = (mm(0), mm(45), mm(380))
        aim_at(lights["top"], (0, 45, 38))
        lights["top"].data.energy = 1.4

        # Subtle low-angle bounce to clearly illuminate the recessed rear USB-C ports
        lights["dock_accent"].location = (mm(75), mm(200), mm(52))
        aim_at(lights["dock_accent"], (0, 74, 13))
        lights["dock_accent"].data.energy = 0.75

    elif mode == "side":
        lights["key"].location = (mm(-320), mm(-260), mm(260))
        aim_at(lights["key"], (0, 8, 34))
        lights["key"].data.energy = 3.2

        lights["rim"].location = (mm(220), mm(280), mm(270))
        aim_at(lights["rim"], (0, 12, 42))
        lights["rim"].data.energy = 6.0

        lights["fill"].location = (mm(-340), mm(240), mm(145))
        aim_at(lights["fill"], (0, 20, 30))
        lights["fill"].data.energy = 1.05

        lights["top"].location = (mm(-30), mm(10), mm(380))
        aim_at(lights["top"], (0, 10, 40))
        lights["top"].data.energy = 1.5

        lights["dock_accent"].data.energy = 0.0


def configure_render_engine():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

    # Enable Apple M4 METAL GPU
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "METAL"
    scene.cycles.device = "GPU"

    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # Subtle dark studio ambient world
    world = bpy.data.worlds.new("Studio_World")
    scene.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = hex_to_linear("#06080C")
    bg.inputs["Strength"].default_value = 0.08

    # AgX + Medium High Contrast color management
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
            scene.view_settings.look = "Medium High Contrast"
        except Exception:
            pass
    scene.view_settings.exposure = 0.0


def make_camera(col):
    cam_data = bpy.data.cameras.new("Studio_Camera")
    cam_data.clip_start = 0.005
    cam_data.clip_end = 20.0
    cam_obj = bpy.data.objects.new("Studio_Camera", cam_data)
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    return cam_obj


# ---------------------------------------------------------------------------
# Main Build & 4-View Render Pipeline
# ---------------------------------------------------------------------------
def main():
    # Reset scene cleanly
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.context.scene.collection

    # 1. Generate crisp programmatic 600x450 AMOLED PNG texture
    oled_png = os.path.join(TMP_DIR, "owo_amoled_600x450.png")
    generate_oled_png(oled_png)
    print(f"[OwO] Generated 600x450 OLED texture: {oled_png}")

    # 2. Build materials, stage, and both devices
    mats = build_materials(oled_png)
    build_studio_desk(mats, col)
    pad_root = build_owo_pad(mats, col)
    term_root, pogo_plungers = build_owo_terminal(mats, col)
    lights = setup_studio_lights(col)
    cam = make_camera(col)
    configure_render_engine()

    # Save working .blend file in TMP_DIR for inspection/iteration
    blend_path = os.path.join(TMP_DIR, "01-faceted-stealth-twin.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[OwO] Saved working blend: {blend_path}")

    def set_docked(docked=True):
        if docked:
            pad_root.location = (0.0, 0.0, 0.0)
            pad_root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
            # Compress spring-loaded pogo plungers flush inside dock when docked
            for p in pogo_plungers:
                p.location.y = mm(1.1)
        else:
            # Pull OwO Pad 35 mm forward (-Y) & rotate +12° around Z so left rear flank USB-C + dock face shine!
            pad_root.location = (mm(-2.0), mm(-35.0), 0.0)
            pad_root.rotation_euler = Euler((0.0, 0.0, math.radians(12.0)), "XYZ")
            # Extend spring-loaded pogo plungers forward
            for p in pogo_plungers:
                p.location.y = 0.0
        bpy.context.view_layer.update()

    def render_shot(filename, cam_loc_mm, target_mm, lens_mm, light_mode, docked=True, fstop=None):
        set_docked(docked)
        configure_lights_for_view(lights, light_mode)
        cam.data.lens = lens_mm
        cam.location = (mm(cam_loc_mm[0]), mm(cam_loc_mm[1]), mm(cam_loc_mm[2]))
        aim_at(cam, target_mm)
        if fstop is not None:
            cam.data.dof.use_dof = True
            cam.data.dof.focus_distance = (
                Vector((mm(target_mm[0]), mm(target_mm[1]), mm(target_mm[2]))) - cam.location
            ).length
            cam.data.dof.aperture_fstop = fstop
        else:
            cam.data.dof.use_dof = False

        out_path = os.path.join(RENDER_DIR, filename)
        bpy.context.scene.render.filepath = out_path
        print(f"[OwO] Rendering {filename} ...")
        bpy.ops.render.render(write_still=True)
        print(f"[OwO] Saved {out_path}")

    # View 1: 3/4 Front Hero (Docked — flush, zero gap, zero cables)
    render_shot(
        "01-hero-docked.png",
        cam_loc_mm=(-255, -310, 212),
        target_mm=(0, 8, 30),
        lens_mm=65.0,
        light_mode="front",
        docked=True,
        fstop=None,
    )

    # View 2: Elevated 3/4 Detached Pogo View (Pad pulled 35 mm forward & rotated +12°)
    render_shot(
        "02-detached-pogo.png",
        cam_loc_mm=(-268, -335, 224),
        target_mm=(-2, -16, 25),
        lens_mm=65.0,
        light_mode="pogo",
        docked=False,
        fstop=None,
    )

    # View 3: Rear 3/4 I/O & Acoustics View (both USB-C ports, Ø50 mm CNC grille, brass base, diffuser rim)
    render_shot(
        "03-rear-io-acoustics.png",
        cam_loc_mm=(232, 345, 188),
        target_mm=(0, 30, 32),
        lens_mm=65.0,
        light_mode="rear",
        docked=True,
        fstop=None,
    )

    # View 4: Clean Architectural Side Profile (135 mm telephoto)
    render_shot(
        "04-side-profile.png",
        cam_loc_mm=(-765, 9, 36),
        target_mm=(0, 9, 35),
        lens_mm=135.0,
        light_mode="side",
        docked=True,
        fstop=None,
    )

    print("[OwO] All 4 studio renders completed successfully.")


if __name__ == "__main__":
    main()
