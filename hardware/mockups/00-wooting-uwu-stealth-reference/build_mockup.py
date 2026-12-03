"""
Wooting UwU RGB Stealth Edition — Clean-Room 1:1 Photorealistic Blender Master
Blender 5.2.1 LTS Cycles (METAL) parametric 3D reference asset & 4-view studio renderer.

Clean-room reconstruction built strictly from dimensional & visual specs:
  - docs/research/wooting-uwu-dimensions.md
  - $OWO_TMP_DIR/owo-terminal/uwu-stealth-visual-spec.md
Zero STEP geometry imported or derived (CERN-OHL-P-2.0 clean).

Coordinate convention (matches OwO Terminal / OwO Pad & medium_hand.blend):
  - Scale: 1 mm = 0.001 m
  - Desk surface: Z = 0.000 mm
  - Front (user / 3 silicone buttons on 17.34° slope): -Y (Y = -29.800 mm)
  - Center keycap row: Y = 0.000 mm, X = -19.05, 0.00, +19.05 mm
  - Rear (smoky PC diffuser 30.9° slope + centered USB-C at Z = 7.48 mm): +Y (Y = +26.800 mm)
  - Width: 75.000 mm (X = -37.500 to +37.500 mm)
  - Case height: 20.000 mm (1.000 mm bottom clearance via 2.000 mm silicone pad)
  - Keycap top height: 28.203 mm (blank matte dark charcoal XDA 1U PBT)

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python build_mockup.py

Outputs:
  - Reusable asset (.blend, clean WootingUwUStealth collection at origin):
      $OWO_TMP_DIR/owo-terminal/assets/wooting_uwu_stealth.blend
  - 4 studio renders (1280x720 PNG) in:
      docs/mockups/00-wooting-uwu-stealth-reference/
"""

import math
import os
import tempfile
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------
REPO_ROOT = str(Path(__file__).resolve().parents[3])
_OWO_TMP_ROOT = os.path.join(os.environ.get("OWO_TMP_DIR", tempfile.gettempdir()), "owo-terminal")
_OWO_ASSET_DIR = os.environ.get("OWO_ASSET_DIR", os.path.join(_OWO_TMP_ROOT, "assets"))
RENDER_DIR = os.path.join(REPO_ROOT, "docs/mockups/00-wooting-uwu-stealth-reference")
ASSET_DIR = _OWO_ASSET_DIR
ASSET_BLEND_PATH = os.path.join(ASSET_DIR, "wooting_uwu_stealth.blend")

os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(ASSET_DIR, exist_ok=True)

MM = 0.001  # 1 mm = 0.001 m in Blender


def mm(val):
    return val * MM


def hex_to_linear(hex_str):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def srgb_to_lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), 1.0)


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def set_smooth_shading(obj, sharp_angle_deg=None):
    """
    Apply smooth shading cleanly in Blender 5.2 (never calls removed use_auto_smooth).
    Optionally marks edges sharper than sharp_angle_deg for crisp CAD boolean seams.
    """
    mesh = obj.data
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if sharp_angle_deg is not None:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.normal_update()
        thresh = math.radians(sharp_angle_deg)
        for e in bm.edges:
            if len(e.link_faces) == 2:
                ang = e.calc_face_angle(0.0)
                e.smooth = ang < thresh
            else:
                e.smooth = False
        bm.to_mesh(mesh)
        bm.free()
    mesh.update()


def add_weighted_normal(obj, keep_sharp=True, weight=50):
    """Add Weighted Normal modifier for crisp faceted CAD shading."""
    mod = obj.modifiers.new(name="WeightedNormal", type="WEIGHTED_NORMAL")
    mod.keep_sharp = keep_sharp
    mod.weight = weight


def link_to_collection(obj, col, parent=None):
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def apply_boolean_diff(target_obj, cutter_obj, solver="EXACT"):
    """Apply boolean difference and remove temporary cutter mesh."""
    mod = target_obj.modifiers.new(name="BoolDiff", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter_obj
    mod.solver = solver
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)


def create_mesh_object(name, bm, col, material=None, parent=None, smooth=True, sharp_angle_deg=None):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col, parent=parent)
    if material is not None:
        obj.data.materials.append(material)
    if smooth:
        set_smooth_shading(obj, sharp_angle_deg=sharp_angle_deg)
    return obj


# ---------------------------------------------------------------------------
# 2D Planform & 3D Lofting Primitives (Exact Asymmetric R11 Rear / R13 Front)
# ---------------------------------------------------------------------------
def rounded_rect_ring_pts(x_half, y_front, y_rear, r_front, r_rear, n_arc=20, n_edge=16):
    """
    Generate ordered CCW 2D points (in mm) around an asymmetric rounded rectangle:
      - Rear (+Y) corners: radius r_rear
      - Front (-Y) corners: radius r_front
    Dense edge subdivisions prevent long n-gons around boolean cutouts (e.g. USB-C).
    """
    rf = max(0.5, min(r_front, x_half - 0.5, (y_rear - y_front) * 0.45))
    rr = max(0.5, min(r_rear, x_half - 0.5, (y_rear - y_front) * 0.45))

    pts = []

    def add_arc(cx, cy, r, a0, a1):
        for i in range(n_arc + 1):
            a = a0 + (a1 - a0) * (i / n_arc)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))

    def add_seg(p0, p1):
        for i in range(1, n_edge):
            t = i / n_edge
            pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))

    c_rr = (x_half - rr, y_rear - rr)
    c_rl = (-x_half + rr, y_rear - rr)
    c_fl = (-x_half + rf, y_front + rf)
    c_fr = (x_half - rf, y_front + rf)

    add_arc(c_rr[0], c_rr[1], rr, 0.0, math.pi * 0.5)
    add_seg((x_half - rr, y_rear), (-x_half + rr, y_rear))
    add_arc(c_rl[0], c_rl[1], rr, math.pi * 0.5, math.pi)
    add_seg((-x_half, y_rear - rr), (-x_half, y_front + rf))
    add_arc(c_fl[0], c_fl[1], rf, math.pi, math.pi * 1.5)
    add_seg((-x_half + rf, y_front), (x_half - rf, y_front))
    add_arc(c_fr[0], c_fr[1], rf, math.pi * 1.5, math.pi * 2.0)
    add_seg((x_half, y_front + rf), (x_half, y_rear - rr))

    return pts


def build_lofted_shell_bm(rings, cap_bottom=True, cap_top=True, inset_cap=True):
    """Build a watertight quad-dominant bmesh from a list of (z_mm, [(x_mm, y_mm), ...])."""
    bm = bmesh.new()
    bm_rings = []
    for z_mm, pts_2d in rings:
        ring_verts = [bm.verts.new((mm(x), mm(y), mm(z_mm))) for (x, y) in pts_2d]
        bm_rings.append(ring_verts)

    n = len(bm_rings[0])
    for r_idx in range(len(bm_rings) - 1):
        r0 = bm_rings[r_idx]
        r1 = bm_rings[r_idx + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))

    if cap_bottom:
        if inset_cap:
            z0, pts0 = rings[0]
            cx = sum(p[0] for p in pts0) / n
            cy = sum(p[1] for p in pts0) / n
            inner_bot = [
                bm.verts.new((mm(cx + (p[0] - cx) * 0.92), mm(cy + (p[1] - cy) * 0.92), mm(z0)))
                for p in pts0
            ]
            r0 = bm_rings[0]
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((r0[j], r0[i], inner_bot[i], inner_bot[j]))
            bm.faces.new(list(reversed(inner_bot)))
        else:
            bm.faces.new(list(reversed(bm_rings[0])))

    if cap_top:
        if inset_cap:
            zt, ptst = rings[-1]
            cx = sum(p[0] for p in ptst) / n
            cy = sum(p[1] for p in ptst) / n
            inner_top = [
                bm.verts.new((mm(cx + (p[0] - cx) * 0.92), mm(cy + (p[1] - cy) * 0.92), mm(zt)))
                for p in ptst
            ]
            rt = bm_rings[-1]
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((rt[i], rt[j], inner_top[j], inner_top[i]))
            bm.faces.new(inner_top)
        else:
            bm.faces.new(bm_rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_stadium_2d(half_w, half_h, r, n_arc=12):
    """Symmetric rounded-rectangle / stadium 2D outline centered at (0, 0)."""
    r = min(r, half_w - 0.05, half_h - 0.05)
    pts = []
    corners = [
        (half_w - r, half_h - r, 0.0, math.pi * 0.5),
        (-half_w + r, half_h - r, math.pi * 0.5, math.pi),
        (-half_w + r, -half_h + r, math.pi, math.pi * 1.5),
        (half_w - r, -half_h + r, math.pi * 1.5, math.pi * 2.0),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(n_arc + 1):
            a = a0 + (a1 - a0) * (i / n_arc)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def eval_filleted_profile(z, z_break, v_at_seam, z_seam, slope_lower, slope_upper, r_fillet):
    """Smooth C1 piecewise-linear wall inset with tangent fillet band around z_break."""
    v_break = v_at_seam + slope_lower * (z_break - z_seam)
    dz = max(0.05, r_fillet)
    if z <= z_break - dz:
        return v_at_seam + slope_lower * (z - z_seam)
    elif z >= z_break + dz:
        return v_break + slope_upper * (z - z_break)
    else:
        u = (z - (z_break - dz)) / (2.0 * dz)
        v0 = v_at_seam + slope_lower * (z_break - dz - z_seam)
        return v0 + (slope_lower * u + 0.5 * (slope_upper - slope_lower) * u * u) * (2.0 * dz)


# ---------------------------------------------------------------------------
# Procedural Cycles Materials (100% self-contained, Object-space coordinates)
# ---------------------------------------------------------------------------
def new_node_material(name):
    """Create a Blender 5.2 node material without triggering deprecated use_nodes warning."""
    mat = bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    return mat


def make_micro_grain_bump(nodes, links, scale=1400.0, detail=6.0, strength=0.025, dist=0.00018, tex_coord=None):
    if tex_coord is None:
        tex_coord = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.65
    links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = dist
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    return bump, noise


def build_materials():
    mats = {}

    # 1. Fine Matte-Textured Dark Charcoal/Black ABS (#16171A, Metallic=0.04, Roughness=0.48)
    m_abs = new_node_material("UwU_Matte_ABS")
    nt = m_abs.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#16171A")
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.48
    bsdf.inputs["IOR"].default_value = 1.50
    bsdf.inputs["Specular IOR Level"].default_value = 0.30
    bsdf.inputs["Coat Weight"].default_value = 0.0
    bump, noise = make_micro_grain_bump(nt.nodes, nt.links, scale=1800.0, detail=7.0, strength=0.036, dist=0.00016)
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = 0.45
    mr.inputs["To Max"].default_value = 0.52
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    mats["abs"] = m_abs

    # 2. Inner Seam Shadow Core (deep matte black so seams never leak light)
    m_seam = new_node_material("UwU_Seam_Black")
    bsdf = m_seam.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#050608")
    bsdf.inputs["Roughness"].default_value = 0.85
    mats["seam_black"] = m_seam

    # 3. Blank Matte Dark Charcoal / Stealth Grey-Black XDA PBT Keycaps (#1D1E22, Roughness=0.58)
    m_pbt = new_node_material("UwU_XDA_PBT_Keycap")
    nt = m_pbt.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#1D1E22")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.58
    bsdf.inputs["IOR"].default_value = 1.48
    bsdf.inputs["Specular IOR Level"].default_value = 0.26
    bump, noise = make_micro_grain_bump(nt.nodes, nt.links, scale=2400.0, detail=8.0, strength=0.050, dist=0.00016)
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = 0.55
    mr.inputs["To Max"].default_value = 0.63
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    mats["pbt_keycap"] = m_pbt

    # 4. Front 17.34° Slope Stealth Grey Silicone Buttons (#26282D, Roughness=0.62)
    m_sil_btn = new_node_material("UwU_Stealth_Silicone_Buttons")
    nt = m_sil_btn.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#26282D")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.62
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    bsdf.inputs["Sheen Weight"].default_value = 0.06
    bsdf.inputs["Sheen Roughness"].default_value = 0.72
    bump, _ = make_micro_grain_bump(nt.nodes, nt.links, scale=3200.0, detail=4.0, strength=0.016, dist=0.0001)
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["silicone_btn"] = m_sil_btn

    # 5. Bottom High-Grip Dark Silicone Pad (07_SILICONE-PAD)
    m_sil_pad = new_node_material("UwU_Silicone_Base_Pad")
    bsdf = m_sil_pad.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#0F1013")
    bsdf.inputs["Roughness"].default_value = 0.82
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    mats["silicone_pad"] = m_sil_pad

    # 6. Rear Smoky Translucent Frosted PC Diffuser Deck (03_PC-PLATE)
    # Authentic dark-smoky frosted PC (#1A1D24, Transmission=0.55, Roughness=0.36) with
    # zero milky white subsurface washout and rich, saturated internal 4-LED RGB scatter.
    m_pc = new_node_material("UwU_Smoky_PC_Diffuser")
    nt = m_pc.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#1A1D24")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["IOR"].default_value = 1.586
    bsdf.inputs["Transmission Weight"].default_value = 0.55
    bsdf.inputs["Specular IOR Level"].default_value = 0.42
    bsdf.inputs["Coat Weight"].default_value = 0.06
    bsdf.inputs["Coat Roughness"].default_value = 0.24
    bsdf.inputs["Subsurface Weight"].default_value = 0.0

    tex_coord = nodes.new("ShaderNodeTexCoord")
    bump, _ = make_micro_grain_bump(
        nodes, links, scale=2800.0, detail=5.0, strength=0.022, dist=0.00012, tex_coord=tex_coord
    )
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tex_coord.outputs["Object"], sep.inputs["Vector"])

    # Horizontal 4-LED gradient: Magenta (#FF0E7A) -> Violet (#8C1BFF) -> Cobalt (#1B66FF) -> Cyan (#00D8F0)
    map_x = nodes.new("ShaderNodeMapRange")
    map_x.inputs["From Min"].default_value = mm(-32.5)
    map_x.inputs["From Max"].default_value = mm(32.5)
    map_x.inputs["To Min"].default_value = 0.0
    map_x.inputs["To Max"].default_value = 1.0
    links.new(sep.outputs["X"], map_x.inputs["Value"])

    ramp = nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "B_SPLINE"
    e0 = cr.elements[0]
    e0.position = 0.10
    e0.color = hex_to_linear("#FF0E7A")
    e1 = cr.elements[1]
    e1.position = 0.90
    e1.color = hex_to_linear("#00D8F0")
    e_mid1 = cr.elements.new(0.38)
    e_mid1.color = hex_to_linear("#8C1BFF")
    e_mid2 = cr.elements.new(0.64)
    e_mid2.color = hex_to_linear("#1B66FF")
    links.new(map_x.outputs["Result"], ramp.inputs["Fac"])

    # Spatial smoky falloff: rich dark smoky edges near seam & corners, glowing core over light-pipe
    mask_y = nodes.new("ShaderNodeMapRange")
    mask_y.interpolation_type = "SMOOTHSTEP"
    mask_y.inputs["From Min"].default_value = mm(14.2)
    mask_y.inputs["From Max"].default_value = mm(21.2)
    mask_y.inputs["To Min"].default_value = 0.10
    mask_y.inputs["To Max"].default_value = 1.0
    links.new(sep.outputs["Y"], mask_y.inputs["Value"])

    mask_z = nodes.new("ShaderNodeMapRange")
    mask_z.interpolation_type = "SMOOTHSTEP"
    mask_z.inputs["From Min"].default_value = mm(11.4)
    mask_z.inputs["From Max"].default_value = mm(16.0)
    mask_z.inputs["To Min"].default_value = 0.10
    mask_z.inputs["To Max"].default_value = 1.0
    links.new(sep.outputs["Z"], mask_z.inputs["Value"])

    abs_x = nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    links.new(sep.outputs["X"], abs_x.inputs[0])

    mask_x = nodes.new("ShaderNodeMapRange")
    mask_x.interpolation_type = "SMOOTHSTEP"
    mask_x.inputs["From Min"].default_value = mm(30.5)
    mask_x.inputs["From Max"].default_value = mm(37.4)
    mask_x.inputs["To Min"].default_value = 1.0
    mask_x.inputs["To Max"].default_value = 0.18
    links.new(abs_x.outputs["Value"], mask_x.inputs["Value"])

    slope_boost = nodes.new("ShaderNodeMapRange")
    slope_boost.interpolation_type = "SMOOTHSTEP"
    slope_boost.inputs["From Min"].default_value = mm(23.5)
    slope_boost.inputs["From Max"].default_value = mm(26.3)
    slope_boost.inputs["To Min"].default_value = 0.85
    slope_boost.inputs["To Max"].default_value = 1.35
    links.new(sep.outputs["Y"], slope_boost.inputs["Value"])

    # Subtle 4-zone prism modulation aligned with X = ±24.47, ±8.77 mm
    cos_scale = nodes.new("ShaderNodeMath")
    cos_scale.operation = "MULTIPLY"
    cos_scale.inputs[1].default_value = (2.0 * math.pi) / mm(16.5)
    links.new(sep.outputs["X"], cos_scale.inputs[0])

    cos_wave = nodes.new("ShaderNodeMath")
    cos_wave.operation = "COSINE"
    links.new(cos_scale.outputs["Value"], cos_wave.inputs[0])

    prism_mod = nodes.new("ShaderNodeMapRange")
    prism_mod.inputs["From Min"].default_value = -1.0
    prism_mod.inputs["From Max"].default_value = 1.0
    prism_mod.inputs["To Min"].default_value = 1.18
    prism_mod.inputs["To Max"].default_value = 0.82
    links.new(cos_wave.outputs["Value"], prism_mod.inputs["Value"])

    m1 = nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    links.new(mask_y.outputs["Result"], m1.inputs[0])
    links.new(mask_z.outputs["Result"], m1.inputs[1])

    m2 = nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    links.new(m1.outputs["Value"], m2.inputs[0])
    links.new(mask_x.outputs["Result"], m2.inputs[1])

    m3 = nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    links.new(m2.outputs["Value"], m3.inputs[0])
    links.new(slope_boost.outputs["Result"], m3.inputs[1])

    m4 = nodes.new("ShaderNodeMath")
    m4.operation = "MULTIPLY"
    links.new(m3.outputs["Value"], m4.inputs[0])
    links.new(prism_mod.outputs["Result"], m4.inputs[1])

    # Calibrated smoky emission strength (deep jewel tones, zero AgX white-clipping!)
    strength_mul = nodes.new("ShaderNodeMath")
    strength_mul.operation = "MULTIPLY"
    strength_mul.inputs[1].default_value = 1.05
    links.new(m4.outputs["Value"], strength_mul.inputs[0])

    links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    links.new(strength_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    mats["smoky_pc"] = m_pc

    # 7. Internal 4-LED Rear Light-Pipe Core
    m_lp = new_node_material("UwU_Rear_LightPipe_RGB")
    nt = m_lp.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#1E222A")
    bsdf.inputs["Roughness"].default_value = 0.25
    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Object"], sep.inputs["Vector"])
    mx = nodes.new("ShaderNodeMapRange")
    mx.inputs["From Min"].default_value = mm(-32.5)
    mx.inputs["From Max"].default_value = mm(32.5)
    links.new(sep.outputs["X"], mx.inputs["Value"])
    rp = nodes.new("ShaderNodeValToRGB")
    cr2 = rp.color_ramp
    cr2.interpolation = "B_SPLINE"
    cr2.elements[0].position = 0.10
    cr2.elements[0].color = hex_to_linear("#FF0E7A")
    cr2.elements[1].position = 0.90
    cr2.elements[1].color = hex_to_linear("#00D8F0")
    c_a = cr2.elements.new(0.38)
    c_a.color = hex_to_linear("#8C1BFF")
    c_b = cr2.elements.new(0.64)
    c_b.color = hex_to_linear("#1B66FF")
    links.new(mx.outputs["Result"], rp.inputs["Fac"])
    links.new(rp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 4.2
    mats["light_pipe_rgb"] = m_lp

    # 8. Internal Frosted Polycarbonate Switch Plate (diffuses 3 per-key RGB halos cleanly)
    m_plate = new_node_material("UwU_PC_Switch_Plate")
    nt = m_plate.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#B8C0CC")
    bsdf.inputs["Roughness"].default_value = 0.45
    bsdf.inputs["Transmission Weight"].default_value = 0.35

    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Object"], sep.inputs["Vector"])
    mx = nodes.new("ShaderNodeMapRange")
    mx.inputs["From Min"].default_value = mm(-24.0)
    mx.inputs["From Max"].default_value = mm(24.0)
    links.new(sep.outputs["X"], mx.inputs["Value"])
    rp = nodes.new("ShaderNodeValToRGB")
    cr3 = rp.color_ramp
    cr3.interpolation = "B_SPLINE"
    cr3.elements[0].position = 0.14
    cr3.elements[0].color = hex_to_linear("#FF0E7A")
    cr3.elements[1].position = 0.86
    cr3.elements[1].color = hex_to_linear("#00D8F0")
    c_m = cr3.elements.new(0.50)
    c_m.color = hex_to_linear("#8C1BFF")
    links.new(mx.outputs["Result"], rp.inputs["Fac"])

    my = nodes.new("ShaderNodeMapRange")
    my.interpolation_type = "SMOOTHSTEP"
    my.inputs["From Min"].default_value = mm(9.5)
    my.inputs["From Max"].default_value = mm(-9.5)
    my.inputs["To Min"].default_value = 0.85
    my.inputs["To Max"].default_value = 2.85
    links.new(sep.outputs["Y"], my.inputs["Value"])

    links.new(rp.outputs["Color"], bsdf.inputs["Emission Color"])
    links.new(my.outputs["Result"], bsdf.inputs["Emission Strength"])
    mats["pc_switch_plate"] = m_plate

    # 9. Lekker Switch Bottom Housing (cool dark gray nylon)
    m_sw_bot = new_node_material("UwU_Lekker_Bottom_Nylon")
    bsdf = m_sw_bot.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#23262C")
    bsdf.inputs["Roughness"].default_value = 0.55
    mats["switch_bottom"] = m_sw_bot

    # 10. Lekker Switch Top Housing (cloudy translucent PC, glowing with per-key color)
    key_hexes = ["#FF0E7A", "#8C1BFF", "#00D8F0"]
    for idx, hx in enumerate(key_hexes):
        m_sw_top = new_node_material(f"UwU_Lekker_Top_PC_{idx + 1}")
        bsdf = m_sw_top.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = hex_to_linear("#CFD5DF")
        bsdf.inputs["Roughness"].default_value = 0.42
        bsdf.inputs["Transmission Weight"].default_value = 0.55
        bsdf.inputs["Emission Color"].default_value = hex_to_linear(hx)
        bsdf.inputs["Emission Strength"].default_value = 3.2
        mats[f"switch_top_{idx}"] = m_sw_top

        m_led = new_node_material(f"UwU_Key_LED_{idx + 1}")
        bsdf = m_led.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = hex_to_linear(hx)
        bsdf.inputs["Emission Color"].default_value = hex_to_linear(hx)
        bsdf.inputs["Emission Strength"].default_value = 14.0
        mats[f"key_led_{idx}"] = m_led

    # 11. Lekker Tikken Light Stem (subtle yellow MX stem)
    m_stem = new_node_material("UwU_Lekker_Yellow_Stem")
    bsdf = m_stem.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#E6C229")
    bsdf.inputs["Roughness"].default_value = 0.40
    mats["switch_stem"] = m_stem

    # 12. Rear USB-C Brushed Stainless Steel Shell
    m_steel = new_node_material("UwU_USBC_Stainless")
    bsdf = m_steel.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#B4BAC4")
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.24
    mats["usbc_steel"] = m_steel

    # 13. USB-C Inner Black Tongue & Gold Pins
    m_tongue = new_node_material("UwU_USBC_Tongue")
    bsdf = m_tongue.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#16171A")
    bsdf.inputs["Roughness"].default_value = 0.45
    mats["usbc_tongue"] = m_tongue

    m_gold = new_node_material("UwU_USBC_Gold_Contacts")
    bsdf = m_gold.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#E4B64B")
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.22
    mats["usbc_gold"] = m_gold

    # 14. Underside Regulatory Label Plate
    m_lbl = new_node_material("UwU_Underside_Label")
    bsdf = m_lbl.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#1B1D22")
    bsdf.inputs["Roughness"].default_value = 0.42
    mats["label"] = m_lbl

    # 15. Rich Dark Matte Studio Desk Surface (in Studio_Stage only)
    m_desk = new_node_material("Studio_Dark_Desk")
    nt = m_desk.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#0C0E12")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.44
    bsdf.inputs["Specular IOR Level"].default_value = 0.42
    bump, noise = make_micro_grain_bump(nt.nodes, nt.links, scale=42.0, detail=6.0, strength=0.012, dist=0.0004)
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = 0.38
    mr.inputs["To Max"].default_value = 0.52
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    mats["desk"] = m_desk

    return mats


# ---------------------------------------------------------------------------
# Bottom Shell + Silicone Pad + Rear USB-C Cutout & Receptacle
# ---------------------------------------------------------------------------
def build_bottom_case(mats, col, parent):
    """
    Build bottom matte ABS shell (Z = 1.00..11.20 mm):
      - Widest envelope 75.00 x 56.60 mm at Z = 11.20 mm parting seam
      - 2.00° inward lower wall draft downward from Z = 11.20 mm
      - 32.1° rear belly chamfer (Z = 1.08..2.94 mm)
      - 38.7° front belly chamfer (Z = 1.11..4.74 mm)
      - R11.0 mm rear / R13.0 mm front corners
      - Rear centered USB-C chamfered cutout at Z = 7.48 mm (zero shading streaks!)
      - Underside silicone pad recess (1.00 mm deep) & regulatory label recess
    """
    tan_draft = math.tan(math.radians(2.00))
    tan_rear_belly = math.tan(math.radians(32.1))
    tan_front_belly = math.tan(math.radians(38.7))
    tan_side_belly = math.tan(math.radians(38.0))

    # Extra Z rings around USB-C port (Z = 4.9..10.1 mm) keep boolean triangles compact & artifact-free
    z_levels = [
        1.00, 1.04, 1.12, 1.28,
        1.65, 2.20, 2.70, 2.94, 3.18,
        3.80, 4.45, 4.74, 5.05,
        5.80, 6.65, 7.48, 8.35, 9.20, 10.10,
        10.95, 11.12, 11.20,
    ]

    rings = []
    for z in z_levels:
        inset_rear = eval_filleted_profile(
            11.20 - z, z_break=11.20 - 2.94, v_at_seam=0.0, z_seam=0.0,
            slope_lower=tan_draft, slope_upper=1.0 / tan_rear_belly, r_fillet=0.30,
        )
        inset_front = eval_filleted_profile(
            11.20 - z, z_break=11.20 - 4.74, v_at_seam=0.0, z_seam=0.0,
            slope_lower=tan_draft, slope_upper=1.0 / tan_front_belly, r_fillet=0.35,
        )
        inset_side = eval_filleted_profile(
            11.20 - z, z_break=11.20 - 3.00, v_at_seam=0.0, z_seam=0.0,
            slope_lower=tan_draft, slope_upper=1.0 / tan_side_belly, r_fillet=0.30,
        )

        if z < 1.30:
            t_bot = (1.30 - z) / 0.30
            f_bot = 0.30 * (1.0 - math.sqrt(max(0.0, 1.0 - t_bot * t_bot)))
            inset_side += f_bot
            inset_front += f_bot
            inset_rear += f_bot

        if z > 11.06:
            t_seam = (z - 11.06) / 0.14
            s_in = 0.14 * (t_seam ** 1.4)
            inset_side += s_in
            inset_front += s_in
            inset_rear += s_in

        x_half = 37.50 - inset_side
        y_front = -29.80 + inset_front
        y_rear = 26.80 - inset_rear
        r_rear = max(2.5, 11.00 - 0.5 * (inset_side + inset_rear))
        r_front = max(2.5, 13.00 - 0.5 * (inset_side + inset_front))

        pts = rounded_rect_ring_pts(x_half, y_front, y_rear, r_front, r_rear, n_arc=20, n_edge=18)
        rings.append((z, pts))

    bm = build_lofted_shell_bm(rings, cap_bottom=True, cap_top=True, inset_cap=True)
    bot_obj = create_mesh_object("UwU_Bottom_Case_ABS", bm, col, material=mats["abs"], parent=parent)

    # 1) Underside silicone pad recess (Z = 0.5..2.00 mm)
    pad_recess_rings = [
        (0.50, rounded_rect_ring_pts(32.8, -23.6, 21.8, 9.2, 7.8, n_arc=14, n_edge=4)),
        (2.00, rounded_rect_ring_pts(32.8, -23.6, 21.8, 9.2, 7.8, n_arc=14, n_edge=4)),
    ]
    bm_pad_cut = build_lofted_shell_bm(pad_recess_rings, cap_bottom=True, cap_top=True, inset_cap=False)
    apply_boolean_diff(bot_obj, create_mesh_object("_tmp_pad_cut", bm_pad_cut, col), solver="EXACT")

    # 2) Underside rear regulatory label recess (34.0 x 9.0 x 0.25 mm)
    bm_lbl_cut = bmesh.new()
    bmesh.ops.create_cube(bm_lbl_cut, size=1.0)
    for v in bm_lbl_cut.verts:
        v.co.x = mm(v.co.x * 34.0)
        v.co.y = mm(v.co.y * 9.0 + 17.0)
        v.co.z = mm((v.co.z + 0.5) * 0.75 + 0.50)
    apply_boolean_diff(bot_obj, create_mesh_object("_tmp_lbl_cut", bm_lbl_cut, col), solver="EXACT")

    # 3) Rear USB-C chamfered port opening at X = 0.00, Z = 7.48 mm
    usbc_cut_rings = [
        (19.00, 4.62, 1.73, 1.41),
        (24.85, 4.62, 1.73, 1.41),
        (26.67, 5.41, 2.52, 1.95),
        (28.50, 6.20, 3.31, 2.40),
    ]
    bm_usbc_cut = bmesh.new()
    ring_verts = []
    for y_mm, hw, hh, r in usbc_cut_rings:
        pts_2d = make_stadium_2d(hw, hh, r, n_arc=10)
        rv = [bm_usbc_cut.verts.new((mm(x), mm(y_mm), mm(7.48 + z))) for (x, z) in pts_2d]
        ring_verts.append(rv)
    n_u = len(ring_verts[0])
    for ri in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[ri], ring_verts[ri + 1]
        for i in range(n_u):
            j = (i + 1) % n_u
            bm_usbc_cut.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm_usbc_cut.faces.new(list(reversed(ring_verts[0])))
    bm_usbc_cut.faces.new(ring_verts[-1])
    bmesh.ops.recalc_face_normals(bm_usbc_cut, faces=bm_usbc_cut.faces)
    apply_boolean_diff(bot_obj, create_mesh_object("_tmp_usbc_cut", bm_usbc_cut, col), solver="EXACT")

    # Crisp edge-sharp angle (26°) eliminates shading streaks around the chamfered USB-C mouth!
    set_smooth_shading(bot_obj, sharp_angle_deg=26.0)
    add_weighted_normal(bot_obj, keep_sharp=True, weight=50)

    # 4) Silicone Base Pad (07_SILICONE-PAD, Z = 0.00..2.00 mm -> exact 1.00 mm bottom clearance)
    pad_rings = [
        (0.00, rounded_rect_ring_pts(32.15, -22.95, 21.15, 8.8, 7.4, n_arc=16, n_edge=6)),
        (0.18, rounded_rect_ring_pts(32.45, -23.25, 21.45, 9.0, 7.6, n_arc=16, n_edge=6)),
        (1.05, rounded_rect_ring_pts(32.55, -23.35, 21.55, 9.0, 7.6, n_arc=16, n_edge=6)),
        (1.98, rounded_rect_ring_pts(32.55, -23.35, 21.55, 9.0, 7.6, n_arc=16, n_edge=6)),
    ]
    bm_pad = build_lofted_shell_bm(pad_rings, cap_bottom=True, cap_top=True, inset_cap=True)
    pad_obj = create_mesh_object(
        "UwU_Silicone_Base_Pad", bm_pad, col, material=mats["silicone_pad"], parent=parent, sharp_angle_deg=35.0
    )
    add_weighted_normal(pad_obj)

    # 5) Subtle underside regulatory label plate
    bm_lbl = bmesh.new()
    bmesh.ops.create_cube(bm_lbl, size=1.0)
    for v in bm_lbl.verts:
        v.co.x = mm(v.co.x * 33.4)
        v.co.y = mm(v.co.y * 8.4 + 17.0)
        v.co.z = mm((v.co.z + 0.5) * 0.16 + 1.09)
    create_mesh_object("UwU_Underside_Label", bm_lbl, col, material=mats["label"], parent=parent, smooth=False)

    # 6) Internal parting-seam core baffle at Z = 11.20 mm (R10.5 rear / R12.5 front)
    baffle_rings = [
        (10.60, rounded_rect_ring_pts(36.85, -29.15, 26.15, 12.4, 10.4, n_arc=16, n_edge=6)),
        (11.65, rounded_rect_ring_pts(36.85, -29.15, 26.15, 12.4, 10.4, n_arc=16, n_edge=6)),
    ]
    bm_baf = build_lofted_shell_bm(baffle_rings, cap_bottom=True, cap_top=True, inset_cap=False)
    create_mesh_object("UwU_Parting_Seam_Baffle", bm_baf, col, material=mats["seam_black"], parent=parent)

    return bot_obj


def build_usbc_receptacle(mats, col, parent):
    """
    Build realistic recessed rear USB-C receptacle (TYPE-C-YS):
      - Center: X = 0.000, Z = 7.480 mm
      - Metal shell: 8.940 x 3.160 mm, front face at Y = +25.250 mm (1.55 mm recessed behind rear seam)
      - Hollow brushed stainless-steel tube + dark inner cavity + central tongue + gold pins
    """
    zc = 7.48
    y_front = 25.25
    y_back = 18.80

    outer_pts = make_stadium_2d(4.47, 1.58, 1.25, n_arc=10)
    inner_pts = make_stadium_2d(4.17, 1.28, 0.98, n_arc=10)
    n = len(outer_pts)

    bm = bmesh.new()
    v_ob = [bm.verts.new((mm(x), mm(y_back), mm(zc + z))) for (x, z) in outer_pts]
    v_of = [bm.verts.new((mm(x), mm(y_front - 0.12), mm(zc + z))) for (x, z) in outer_pts]
    v_lip = [
        bm.verts.new((mm((outer_pts[i][0] + inner_pts[i][0]) * 0.5), mm(y_front), mm(zc + (outer_pts[i][1] + inner_pts[i][1]) * 0.5)))
        for i in range(n)
    ]
    v_if = [bm.verts.new((mm(x), mm(y_front - 0.12), mm(zc + z))) for (x, z) in inner_pts]
    v_ib = [bm.verts.new((mm(x), mm(y_back + 0.40), mm(zc + z))) for (x, z) in inner_pts]

    rings = [v_ob, v_of, v_lip, v_if, v_ib]
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(v_ob)))
    bm.faces.new(v_ib)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    shell_obj = create_mesh_object(
        "UwU_USBC_Metal_Shell", bm, col, material=mats["usbc_steel"], parent=parent, sharp_angle_deg=45.0
    )
    add_weighted_normal(shell_obj)

    bm_back = bmesh.new()
    pts_b = make_stadium_2d(4.12, 1.24, 0.95, n_arc=8)
    vb0 = [bm_back.verts.new((mm(x), mm(y_back + 0.45), mm(zc + z))) for (x, z) in pts_b]
    vb1 = [bm_back.verts.new((mm(x), mm(y_back + 0.90), mm(zc + z))) for (x, z) in pts_b]
    nb = len(pts_b)
    for i in range(nb):
        j = (i + 1) % nb
        bm_back.faces.new((vb0[i], vb0[j], vb1[j], vb1[i]))
    bm_back.faces.new(vb1)
    bm_back.faces.new(list(reversed(vb0)))
    bmesh.ops.recalc_face_normals(bm_back, faces=bm_back.faces)
    create_mesh_object("UwU_USBC_Inner_Cavity", bm_back, col, material=mats["seam_black"], parent=parent)

    bm_t = bmesh.new()
    bmesh.ops.create_cube(bm_t, size=1.0)
    for v in bm_t.verts:
        v.co.x = mm(v.co.x * 6.69)
        v.co.y = mm((v.co.y + 0.5) * 5.20 + (y_front - 5.60))
        v.co.z = mm(zc + v.co.z * 0.70)
    bmesh.ops.bevel(bm_t, geom=list(bm_t.edges), offset=mm(0.12), segments=2, affect="EDGES")
    create_mesh_object("UwU_USBC_Tongue", bm_t, col, material=mats["usbc_tongue"], parent=parent)

    bm_g = bmesh.new()
    for side_z in (-0.36, +0.36):
        for k in range(12):
            px = -2.75 + k * 0.50
            m_tr = Matrix.Translation((mm(px), mm(y_front - 1.35), mm(zc + side_z))) @ Matrix.Diagonal((mm(0.24), mm(1.60), mm(0.06), 1.0))
            bmesh.ops.create_cube(bm_g, size=1.0, matrix=m_tr)
    create_mesh_object("UwU_USBC_Gold_Pins", bm_g, col, material=mats["usbc_gold"], parent=parent, smooth=False)


# ---------------------------------------------------------------------------
# Top Shell (Front/Mid Matte ABS + Rear Smoky PC Diffuser w/ Debossed "W")
# ---------------------------------------------------------------------------
def build_top_shell_rings(inset_extra=0.0, z_min=11.20, z_max=20.00):
    """
    Generate exact parametric loft rings for the full upper shell (Z = 11.20..20.00 mm):
      - 2.00° inward draft from Z = 11.20 to ~15.20 mm
      - 42.5° left/right shoulder chamfers (15.26 to 19.87 mm)
      - 17.34° front palm/button slope (Y = -29.34 to -13.87 mm, Z = 15.14 to 19.98 mm)
      - 30.9° rear PC diffuser slope (Y = +26.60 to +23.95 mm, Z = 15.33 to 19.76 mm)
      - R = 0.50 mm smooth tangent fillets at slope breaks & top deck edge
    """
    tan_draft = math.tan(math.radians(2.00))
    slope_side = math.tan(math.radians(42.5))
    slope_front = 1.0 / math.tan(math.radians(17.34))
    slope_rear = math.tan(math.radians(30.9))

    z_levels = [
        11.20, 11.28, 11.45,
        12.40, 13.60, 14.55,
        14.85, 15.05, 15.22, 15.42, 15.65,
        16.25, 17.00, 17.85, 18.70,
        19.30, 19.55, 19.74, 19.87, 19.95, 20.00,
    ]
    z_levels = [z for z in z_levels if z_min - 1e-4 <= z <= z_max + 1e-4]

    rings = []
    for z in z_levels:
        in_side = eval_filleted_profile(
            z, z_break=15.26, v_at_seam=0.0, z_seam=11.20,
            slope_lower=tan_draft, slope_upper=slope_side, r_fillet=0.45,
        )
        in_front = eval_filleted_profile(
            z, z_break=15.14, v_at_seam=0.0, z_seam=11.20,
            slope_lower=tan_draft, slope_upper=slope_front, r_fillet=0.45,
        )
        in_rear = eval_filleted_profile(
            z, z_break=15.33, v_at_seam=0.0, z_seam=11.20,
            slope_lower=tan_draft, slope_upper=slope_rear, r_fillet=0.45,
        )

        if z > 19.50:
            t_top = (z - 19.50) / 0.50
            f_top = 0.42 * (1.0 - math.sqrt(max(0.0, 1.0 - t_top * t_top)))
            in_side += f_top
            in_front += f_top * 0.65
            in_rear += f_top * 0.85

        if z < 11.34:
            t_s = (11.34 - z) / 0.14
            s_in = 0.14 * (t_s ** 1.4)
            in_side += s_in
            in_front += s_in
            in_rear += s_in

        x_half = 37.50 - in_side - inset_extra
        y_front = -29.80 + in_front + inset_extra
        y_rear = 26.80 - in_rear - inset_extra

        t_u = smoothstep((z - 15.20) / 4.80)
        r_rear = max(2.0, (11.00 - 0.5 * (in_side + in_rear)) * (1.0 - 0.10 * t_u) - inset_extra * 0.7)
        r_front = max(2.2, 13.00 * (1.0 - t_u) + 3.60 * t_u - inset_extra * 0.7)

        pts = rounded_rect_ring_pts(x_half, y_front, y_rear, r_front, r_rear, n_arc=20, n_edge=16)
        rings.append((z, pts))

    return rings


def bisect_keep_side(bm, plane_y_mm, keep_greater=False):
    """Cleanly slice a manifold bmesh at Y = plane_y_mm and fill the cut cap."""
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    res = bmesh.ops.bisect_plane(
        bm,
        geom=geom,
        dist=1e-6,
        plane_co=(0.0, mm(plane_y_mm), 0.0),
        plane_no=(0.0, 1.0 if keep_greater else -1.0, 0.0),
        clear_outer=False,
        clear_inner=True,
    )
    cut_edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if cut_edges:
        bmesh.ops.edgeloop_fill(bm, edges=cut_edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def build_wooting_w_emblem_cutter(col):
    """
    Build exact 13.00 x 8.05 mm monochrome debossed Wooting "W" emblem cutter:
      - Centered at X = 0.00 mm, Y = +14.80..+22.85 mm (center Y = +18.825 mm)
      - Depth: 0.35 mm (Z = 19.65 mm floor to Z = 20.50 mm above deck)
      - Crisp rim chamfer so monochrome molded relief catches studio highlights sharply
    """
    yc = 18.825

    poly_base = [
        (-6.50, +4.025),
        (-3.85, -4.025),
        (-2.05, -4.025),
        (0.00, -0.350),
        (+2.05, -4.025),
        (+3.85, -4.025),
        (+6.50, +4.025),
        (+4.66, +4.025),
        (+2.77, -1.720),
        (0.00, +3.240),
        (-2.77, -1.720),
        (-4.66, +4.025),
    ]

    def offset_poly(pts, dist):
        out = []
        n = len(pts)
        for i in range(n):
            p_prev = Vector(pts[(i - 1) % n])
            p_curr = Vector(pts[i])
            p_next = Vector(pts[(i + 1) % n])
            e1 = (p_curr - p_prev).normalized()
            e2 = (p_next - p_curr).normalized()
            n1 = Vector((e1.y, -e1.x))
            n2 = Vector((e2.y, -e2.x))
            bis = n1 + n2
            if bis.length < 1e-6:
                bis = n1
            else:
                bis.normalize()
                denom = max(0.35, bis.dot(n1))
                bis = bis * (dist / denom)
            out.append((p_curr.x + bis.x, p_curr.y + bis.y))
        return out

    poly_rim = offset_poly(poly_base, 0.09)

    bm = bmesh.new()
    v_bot = [bm.verts.new((mm(u), mm(yc + v), mm(19.65))) for (u, v) in poly_base]
    v_rim = [bm.verts.new((mm(u), mm(yc + v), mm(20.02))) for (u, v) in poly_rim]
    v_hi = [bm.verts.new((mm(u), mm(yc + v), mm(20.60))) for (u, v) in poly_rim]

    n = len(poly_base)
    for r0, r1 in ((v_bot, v_rim), (v_rim, v_hi)):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))

    f_bot = bm.faces.new(list(reversed(v_bot)))
    f_hi = bm.faces.new(v_hi)
    bmesh.ops.triangulate(bm, faces=[f_bot, f_hi])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    return create_mesh_object("_tmp_w_emblem_cut", bm, col, smooth=False)


def build_top_shells(mats, col, parent):
    """
    Build both upper shell halves cleanly split at Y = +13.80 mm:
      1. UwU_Top_Case_ABS (Y = -29.80..+13.78 mm): matte ABS with 58.50 x 20.40 mm key well
         (floor Z = 13.05 mm) and front 17.34° silicone button recess.
      2. UwU_Rear_PC_Diffuser (03_PC-PLATE, Y = +13.82..+26.80 mm): hollow smoky frosted PC
         with monochrome debossed 13.00 x 8.05 x 0.35 mm Wooting "W" emblem.
    """
    rings_outer = build_top_shell_rings(inset_extra=0.0, z_min=11.20, z_max=20.00)

    # --- 1. Front/Mid Matte ABS Top Shell ---
    bm_front = build_lofted_shell_bm(rings_outer, cap_bottom=True, cap_top=True, inset_cap=True)
    bisect_keep_side(bm_front, plane_y_mm=13.78, keep_greater=False)
    top_abs_obj = create_mesh_object("UwU_Top_Case_ABS", bm_front, col, material=mats["abs"], parent=parent)

    # Key well (58.50 x 20.40 mm, floor Z = 13.05 mm, R0.30 mm lip bevel)
    well_rings = [
        (13.05, make_stadium_2d(29.15, 10.10, 1.15, n_arc=8)),
        (19.65, make_stadium_2d(29.25, 10.20, 1.20, n_arc=8)),
        (20.00, make_stadium_2d(29.55, 10.50, 1.45, n_arc=8)),
        (21.00, make_stadium_2d(29.55, 10.50, 1.45, n_arc=8)),
    ]
    bm_well = build_lofted_shell_bm(well_rings, cap_bottom=True, cap_top=True, inset_cap=False)
    apply_boolean_diff(top_abs_obj, create_mesh_object("_tmp_well_cut", bm_well, col), solver="EXACT")

    # Front 17.34° silicone button recess (X = ±18.95, Y = -23.25..-17.35, center Y = -20.30)
    slope_ang = math.radians(17.34)
    y_btn_c = -20.30
    z_btn_c = 19.98 - (-13.87 - y_btn_c) * math.tan(slope_ang)

    bm_btn_cut = bmesh.new()
    pts_bcut = make_stadium_2d(19.05, 3.10, 2.35, n_arc=10)
    r_lo = [bm_btn_cut.verts.new((mm(x), mm(y), mm(-1.80))) for (x, y) in pts_bcut]
    r_mid = [bm_btn_cut.verts.new((mm(x), mm(y), mm(0.05))) for (x, y) in pts_bcut]
    pts_bcut_hi = make_stadium_2d(19.30, 3.35, 2.55, n_arc=10)
    r_hi = [bm_btn_cut.verts.new((mm(x), mm(y), mm(1.50))) for (x, y) in pts_bcut_hi]
    nb = len(pts_bcut)
    for r0, r1 in ((r_lo, r_mid), (r_mid, r_hi)):
        for i in range(nb):
            j = (i + 1) % nb
            bm_btn_cut.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm_btn_cut.faces.new(list(reversed(r_lo)))
    bm_btn_cut.faces.new(r_hi)
    m_slope = Matrix.Translation((0.0, mm(y_btn_c), mm(z_btn_c))) @ Matrix.Rotation(slope_ang, 4, "X")
    bmesh.ops.transform(bm_btn_cut, matrix=m_slope, verts=bm_btn_cut.verts)
    bmesh.ops.recalc_face_normals(bm_btn_cut, faces=bm_btn_cut.faces)
    apply_boolean_diff(top_abs_obj, create_mesh_object("_tmp_btn_cut", bm_btn_cut, col), solver="EXACT")

    # Crisp 34° edge-sharp threshold eliminates shading smear across the Y=+13.78 seam & cutouts!
    set_smooth_shading(top_abs_obj, sharp_angle_deg=34.0)
    add_weighted_normal(top_abs_obj, keep_sharp=True, weight=50)

    # --- 2. Rear Smoky Translucent Frosted PC Diffuser Deck (03_PC-PLATE) ---
    bm_rear = build_lofted_shell_bm(rings_outer, cap_bottom=True, cap_top=True, inset_cap=True)
    bisect_keep_side(bm_rear, plane_y_mm=13.82, keep_greater=True)
    rear_pc_obj = create_mesh_object("UwU_Rear_PC_Diffuser", bm_rear, col, material=mats["smoky_pc"], parent=parent)

    # Hollow interior cavity (~2.1 mm polycarbonate wall thickness)
    rings_inner = build_top_shell_rings(inset_extra=2.10, z_min=11.20, z_max=17.90)
    rings_inner.insert(0, (10.50, rings_inner[0][1]))
    bm_rear_cav = build_lofted_shell_bm(rings_inner, cap_bottom=True, cap_top=True, inset_cap=False)
    bisect_keep_side(bm_rear_cav, plane_y_mm=15.30, keep_greater=True)
    apply_boolean_diff(rear_pc_obj, create_mesh_object("_tmp_rear_cav_cut", bm_rear_cav, col), solver="EXACT")

    # Debossed 13.00 x 8.05 x 0.35 mm Wooting "W" emblem (monochrome molded relief, no paint fill!)
    w_cutter = build_wooting_w_emblem_cutter(col)
    apply_boolean_diff(rear_pc_obj, w_cutter, solver="EXACT")

    # Sharp 32° threshold keeps the debossed "W" walls & Y=+13.82 seam razor-crisp!
    set_smooth_shading(rear_pc_obj, sharp_angle_deg=32.0)
    add_weighted_normal(rear_pc_obj, keep_sharp=True, weight=50)

    return top_abs_obj, rear_pc_obj


# ---------------------------------------------------------------------------
# Front 17.34° Slope Stealth-Grey Silicone Menu Strip (3 Blank Unlit Pills)
# ---------------------------------------------------------------------------
def build_front_silicone_buttons(mats, col, parent):
    """
    Unified matte "stealth grey" silicone strip (#26282D) in the 17.34° front slope recess:
      - X = -18.95..+18.95 mm, Y = -23.25..-17.35 mm (center Y = -20.30 mm)
      - 3 completely blank, unlit low-profile capsule/pill tactile pads at X = -12, 0, +12 mm
    """
    slope_ang = math.radians(17.34)
    y_c = -20.30
    z_c = 19.98 - (-13.87 - y_c) * math.tan(slope_ang)
    m_slope = Matrix.Translation((0.0, mm(y_c), mm(z_c))) @ Matrix.Rotation(slope_ang, 4, "X")

    base_rings = [
        (-1.50, make_stadium_2d(18.88, 2.95, 2.25, n_arc=10)),
        (-0.22, make_stadium_2d(18.88, 2.95, 2.25, n_arc=10)),
        (-0.14, make_stadium_2d(18.65, 2.75, 2.08, n_arc=10)),
    ]
    bm_base = build_lofted_shell_bm(base_rings, cap_bottom=True, cap_top=True, inset_cap=False)
    bmesh.ops.transform(bm_base, matrix=m_slope, verts=bm_base.verts)
    strip_obj = create_mesh_object(
        "UwU_Front_Silicone_Strip", bm_base, col, material=mats["silicone_btn"], parent=parent, sharp_angle_deg=38.0
    )
    add_weighted_normal(strip_obj)

    for idx, bx in enumerate((-12.0, 0.0, +12.0)):
        pill_rings = [
            (-0.30, make_stadium_2d(4.78, 2.08, 1.78, n_arc=12)),
            (0.14, make_stadium_2d(4.74, 2.04, 1.74, n_arc=12)),
            (0.38, make_stadium_2d(4.52, 1.86, 1.56, n_arc=12)),
            (0.54, make_stadium_2d(4.15, 1.56, 1.30, n_arc=12)),
            (0.62, make_stadium_2d(3.55, 1.12, 0.90, n_arc=12)),
            (0.66, make_stadium_2d(2.55, 0.62, 0.42, n_arc=12)),
        ]
        bm_p = build_lofted_shell_bm(pill_rings, cap_bottom=True, cap_top=True, inset_cap=False)
        m_pill = m_slope @ Matrix.Translation((mm(bx), 0.0, 0.0))
        bmesh.ops.transform(bm_p, matrix=m_pill, verts=bm_p.verts)
        pill_obj = create_mesh_object(
            f"UwU_Front_Button_{idx + 1}", bm_p, col, material=mats["silicone_btn"], parent=parent
        )
        add_weighted_normal(pill_obj)


# ---------------------------------------------------------------------------
# Key Well Internals: PC Switch Plate, 3x Lekker Switches, 3x Blank XDA Caps
# ---------------------------------------------------------------------------
def build_xda_keycap_bm():
    """
    Exact XDA 1U PBT keycap centered at X = 0, Y = 0:
      - Base skirt at Z = 19.623 mm (0.38 mm below 20.00 mm top deck inside key well)
      - Footprint: 18.14 x 18.14 mm
      - Top rim height: Z = 28.203 mm (total keycap height = 8.580 mm)
      - Pole-free pure-quad spherical concave top dish (zero center pinch!)
      - Hollow interior skirt (1.35 mm wall thickness)
    """
    z_bot = 19.623
    h_total = 8.580
    z_top = z_bot + h_total  # 28.203 mm

    # C-infinity smooth elliptical-disk -> superellipse mapping:
    # Eliminates all corner creases/pinches on XDA walls AND spherical concave top dish!
    def superellipse_pt(u, v, half_w, power_p):
        # Classic Shirley-Chiu / elliptical grid map from [-1, 1]^2 -> unit disk (zero corner kinks!)
        cx = u * math.sqrt(max(0.0, 1.0 - 0.5 * v * v))
        cy = v * math.sqrt(max(0.0, 1.0 - 0.5 * u * u))
        r = math.hypot(cx, cy)
        if r < 1e-8:
            return (0.0, 0.0)
        dx = cx / r
        dy = cy / r
        denom = (abs(dx) ** power_p + abs(dy) ** power_p) ** (1.0 / power_p)
        scale = r * half_w / max(1e-8, denom)
        return (dx * scale, dy * scale)

    # Perimeter loop order for an N x N grid (N = 20 -> 80 boundary vertices per ring!)
    N = 20
    grid_uvs = []
    for j in range(N + 1):
        v = -1.0 + 2.0 * (j / N)
        row = []
        for i in range(N + 1):
            u = -1.0 + 2.0 * (i / N)
            row.append((u, v))
        grid_uvs.append(row)

    b_indices = []
    for i in range(N):
        b_indices.append((i, 0))
    for j in range(N):
        b_indices.append((N, j))
    for i in range(N, 0, -1):
        b_indices.append((i, N))
    for j in range(N, 0, -1):
        b_indices.append((0, j))

    bm = bmesh.new()

    # 1) Pure-quad spherical concave top dish grid (at Z = z_top - dish_dz)
    top_hw = 6.380
    top_p = 3.8
    top_grid = []
    for j in range(N + 1):
        v_row = []
        for i in range(N + 1):
            u, v = grid_uvs[j][i]
            x, y = superellipse_pt(u, v, top_hw, top_p)
            r_norm = math.hypot(x, y) / 6.45
            dish_dz = 0.62 * max(0.0, 1.0 - r_norm * r_norm) ** 1.35
            v_row.append(bm.verts.new((mm(x), mm(y), mm(z_top - dish_dz))))
        top_grid.append(v_row)

    for j in range(N):
        for i in range(N):
            bm.faces.new((top_grid[j][i], top_grid[j][i + 1], top_grid[j + 1][i + 1], top_grid[j + 1][i]))

    top_ring = [top_grid[j][i] for (i, j) in b_indices]

    # 2) Outer XDA skirt loft descending smoothly from top_ring down to base skirt (Z = 19.623 mm)
    skirt_stations = [
        # (t_h, half_w, superellipse_power)
        (0.985, 6.720, 4.0),
        (0.950, 7.040, 4.2),
        (0.890, 7.340, 4.5),
        (0.770, 7.660, 4.9),
        (0.580, 8.100, 5.4),
        (0.380, 8.520, 5.9),
        (0.180, 8.870, 6.4),
        (0.030, 9.055, 6.8),
        (0.000, 9.070, 7.0),
    ]

    prev_ring = top_ring
    nb = len(b_indices)
    for t_h, hw, p_exp in skirt_stations:
        z = z_bot + t_h * h_total
        ring_v = []
        for (i, j) in b_indices:
            u, v = grid_uvs[j][i]
            x, y = superellipse_pt(u, v, hw, p_exp)
            ring_v.append(bm.verts.new((mm(x), mm(y), mm(z))))
        for k in range(nb):
            kn = (k + 1) % nb
            bm.faces.new((ring_v[k], ring_v[kn], prev_ring[kn], prev_ring[k]))
        prev_ring = ring_v

    # 3) Hollow underside rim (1.35 mm wall thickness) rising cleanly up into keycap cavity
    in_bot = []
    in_top = []
    for (i, j) in b_indices:
        u, v = grid_uvs[j][i]
        xb, yb = superellipse_pt(u, v, 7.72, 6.5)
        xt, yt = superellipse_pt(u, v, 6.30, 5.0)
        in_bot.append(bm.verts.new((mm(xb), mm(yb), mm(z_bot))))
        in_top.append(bm.verts.new((mm(xt), mm(yt), mm(z_bot + 6.30))))

    for k in range(nb):
        kn = (k + 1) % nb
        bm.faces.new((prev_ring[kn], prev_ring[k], in_bot[k], in_bot[kn]))
        bm.faces.new((in_bot[kn], in_bot[k], in_top[k], in_top[kn]))
    bm.faces.new(list(reversed(in_top)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_keys_and_switches(mats, col, parent):
    """
    Build key well internals & 3 blank stealth XDA keycaps at X = -19.05, 0.00, +19.05 mm:
      - Translucent frosted PC switch plate at Z = 13.05 mm
      - 3x Lekker switches (dark nylon bottom + cloudy translucent PC top + subtle yellow stem)
      - 3x south-facing per-key RGB LEDs + localized key-well bounce lights
      - 3x blank matte dark charcoal XDA 1U PBT keycaps (top at Z = 28.203 mm)
    """
    plate_rings = [
        (12.90, make_stadium_2d(29.20, 10.15, 1.15, n_arc=8)),
        (13.28, make_stadium_2d(29.20, 10.15, 1.15, n_arc=8)),
    ]
    bm_plate = build_lofted_shell_bm(plate_rings, cap_bottom=True, cap_top=True, inset_cap=False)
    create_mesh_object("UwU_PC_Switch_Plate", bm_plate, col, material=mats["pc_switch_plate"], parent=parent)

    key_xs = (-19.05, 0.0, +19.05)
    key_colors = ("#FF0E7A", "#8C1BFF", "#00D8F0")

    for idx, kx in enumerate(key_xs):
        sw_bot_rings = [
            (13.20, make_stadium_2d(6.95, 6.95, 0.70, n_arc=6)),
            (16.20, make_stadium_2d(6.85, 6.85, 0.70, n_arc=6)),
        ]
        bm_sb = build_lofted_shell_bm(sw_bot_rings, cap_bottom=True, cap_top=True, inset_cap=False)
        bmesh.ops.transform(bm_sb, matrix=Matrix.Translation((mm(kx), 0.0, 0.0)), verts=bm_sb.verts)
        create_mesh_object(f"UwU_Lekker_Switch_Bot_{idx + 1}", bm_sb, col, material=mats["switch_bottom"], parent=parent)

        sw_top_rings = [
            (16.20, make_stadium_2d(6.85, 6.85, 0.70, n_arc=6)),
            (17.80, make_stadium_2d(6.25, 6.25, 0.65, n_arc=6)),
            (19.50, make_stadium_2d(5.20, 5.20, 0.55, n_arc=6)),
        ]
        bm_st = build_lofted_shell_bm(sw_top_rings, cap_bottom=True, cap_top=True, inset_cap=False)
        bmesh.ops.transform(bm_st, matrix=Matrix.Translation((mm(kx), 0.0, 0.0)), verts=bm_st.verts)
        create_mesh_object(
            f"UwU_Lekker_Switch_Top_{idx + 1}", bm_st, col, material=mats[f"switch_top_{idx}"], parent=parent
        )

        bm_stem = bmesh.new()
        m_s1 = Matrix.Translation((mm(kx), 0.0, mm(20.9))) @ Matrix.Diagonal((mm(4.1), mm(1.25), mm(3.4), 1.0))
        m_s2 = Matrix.Translation((mm(kx), 0.0, mm(20.9))) @ Matrix.Diagonal((mm(1.25), mm(4.1), mm(3.4), 1.0))
        bmesh.ops.create_cube(bm_stem, size=1.0, matrix=m_s1)
        bmesh.ops.create_cube(bm_stem, size=1.0, matrix=m_s2)
        create_mesh_object(f"UwU_Lekker_Stem_{idx + 1}", bm_stem, col, material=mats["switch_stem"], parent=parent, smooth=False)

        bm_led = bmesh.new()
        m_led = Matrix.Translation((mm(kx), mm(-5.6), mm(13.65))) @ Matrix.Diagonal((mm(3.4), mm(2.6), mm(0.9), 1.0))
        bmesh.ops.create_cube(bm_led, size=1.0, matrix=m_led)
        create_mesh_object(f"UwU_PerKey_LED_{idx + 1}", bm_led, col, material=mats[f"key_led_{idx}"], parent=parent, smooth=False)

        l_data = bpy.data.lights.new(name=f"UwU_PerKey_Light_{idx + 1}", type="POINT")
        l_data.energy = 0.015
        l_data.color = hex_to_linear(key_colors[idx])[:3]
        l_data.shadow_soft_size = mm(3.2)
        l_obj = bpy.data.objects.new(name=f"UwU_PerKey_Light_{idx + 1}", object_data=l_data)
        l_obj.location = (mm(kx), mm(-6.8), mm(16.8))
        link_to_collection(l_obj, col, parent=parent)

        bm_cap = build_xda_keycap_bm()
        bmesh.ops.transform(bm_cap, matrix=Matrix.Translation((mm(kx), 0.0, 0.0)), verts=bm_cap.verts)
        cap_obj = create_mesh_object(
            f"UwU_XDA_Keycap_{idx + 1}", bm_cap, col, material=mats["pbt_keycap"], parent=parent
        )
        # Crease the bottom skirt rim sharply so Catmull-Clark subdiv makes the sides & concave dish
        # 100% silky-smooth while keeping the bottom rim at exact Z = 19.623 mm!
        subsurf = cap_obj.modifiers.new(name="Subsurf", type="SUBSURF")
        subsurf.levels = 1
        subsurf.render_levels = 1
        subsurf.boundary_smooth = "PRESERVE_CORNERS"
        add_weighted_normal(cap_obj)


# ---------------------------------------------------------------------------
# Rear 4-LED Internal Light Pipe & Desk Spill Glow Emitters
# ---------------------------------------------------------------------------
def build_rear_light_pipe(mats, col, parent):
    """
    Internal 4-LED polycarbonate light pipe (69.00 x 8.30 x 4.20 mm) beneath 03_PC-PLATE,
    with 4 prism stations at X = -24.47, -8.77, +8.77, +24.47 mm projecting a lush
    Wooting magenta-to-cyan gradient upward through the smoky deck and rearward out
    the 30.9° rear slope onto the dark desk surface.
    """
    lp_rings = [
        (12.20, make_stadium_2d(32.0, 3.30, 2.20, n_arc=8)),
        (15.60, make_stadium_2d(30.5, 2.80, 1.90, n_arc=8)),
    ]
    bm_lp = build_lofted_shell_bm(lp_rings, cap_bottom=True, cap_top=True, inset_cap=False)
    bmesh.ops.transform(bm_lp, matrix=Matrix.Translation((0.0, mm(19.60), 0.0)), verts=bm_lp.verts)
    create_mesh_object("UwU_Rear_Light_Pipe", bm_lp, col, material=mats["light_pipe_rgb"], parent=parent)

    rear_zones = [
        (-24.47, "#FF0E7A", 0.040),
        (-8.77, "#8C1BFF", 0.038),
        (+8.77, "#1B66FF", 0.038),
        (+24.47, "#00D8F0", 0.042),
    ]
    for idx, (lx, hx, energy) in enumerate(rear_zones):
        a_data = bpy.data.lights.new(name=f"UwU_Rear_Glow_Zone_{idx + 1}", type="AREA")
        a_data.shape = "RECTANGLE"
        a_data.size = mm(14.0)
        a_data.size_y = mm(4.2)
        a_data.energy = energy
        a_data.color = hex_to_linear(hx)[:3]
        a_data.spread = math.radians(122.0)
        a_obj = bpy.data.objects.new(name=f"UwU_Rear_Glow_Zone_{idx + 1}", object_data=a_data)
        a_obj.location = (mm(lx), mm(26.45), mm(16.65))
        direction = Vector((0.0, 0.82, -0.57)).normalized()
        a_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        a_obj.visible_camera = False
        a_obj.visible_glossy = True
        a_obj.visible_diffuse = True
        link_to_collection(a_obj, col, parent=parent)


# ---------------------------------------------------------------------------
# Studio Stage, Lighting & Camera Helpers (Separate Collection: Studio_Stage)
# ---------------------------------------------------------------------------
def aim_at(obj, target_mm):
    target = Vector((mm(target_mm[0]), mm(target_mm[1]), mm(target_mm[2])))
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_studio_desk(mats, stage_col):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=16, y_segments=16, size=mm(900.0))
    desk_obj = create_mesh_object("Studio_Desk_Plane", bm, stage_col, material=mats["desk"], smooth=False)
    desk_obj.location = (0.0, 0.0, 0.0)
    return desk_obj


def setup_studio_lights(stage_col):
    lights = {}

    def make_area(name, size_x_mm, size_y_mm, color_hex, energy, spread_deg=115.0):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = mm(size_x_mm)
        ld.size_y = mm(size_y_mm)
        ld.color = hex_to_linear(color_hex)[:3]
        ld.energy = energy
        ld.spread = math.radians(spread_deg)
        lo = bpy.data.objects.new(name=name, object_data=ld)
        stage_col.objects.link(lo)
        return lo

    lights["key"] = make_area("Studio_Key", 260, 180, "#FFF9F2", 1.1, spread_deg=115.0)
    lights["rim"] = make_area("Studio_Rim", 300, 120, "#DCEBFF", 1.5, spread_deg=110.0)
    lights["fill"] = make_area("Studio_Fill", 320, 220, "#E4ECFF", 0.35, spread_deg=125.0)
    lights["top"] = make_area("Studio_Top", 240, 180, "#F4F7FF", 0.30, spread_deg=115.0)
    lights["accent"] = make_area("Studio_Accent", 90, 55, "#FFFDF8", 0.0, spread_deg=85.0)
    return lights


def configure_lights_for_view(lights, mode):
    if mode == "front":
        # Moody dark-studio photography: deep stealth charcoal-black ABS & PBT, crisp bevel rims!
        lights["key"].location = (mm(-380), mm(-340), mm(310))
        aim_at(lights["key"], (0, -4, 14))
        lights["key"].data.energy = 1.65

        lights["rim"].location = (mm(340), mm(360), mm(240))
        aim_at(lights["rim"], (0, 6, 16))
        lights["rim"].data.energy = 2.40

        lights["fill"].location = (mm(380), mm(-340), mm(180))
        aim_at(lights["fill"], (0, -8, 12))
        lights["fill"].data.energy = 0.55

        lights["top"].location = (mm(-35), mm(-30), mm(460))
        aim_at(lights["top"], (0, 0, 18))
        lights["top"].data.energy = 0.45

        lights["accent"].data.energy = 0.0

    elif mode == "rear":
        # Dark studio showcasing smoky PC diffuser, crisp debossed "W", 4-LED desk spill & USB-C!
        lights["key"].location = (mm(-370), mm(360), mm(290))
        aim_at(lights["key"], (0, 10, 15))
        lights["key"].data.energy = 1.55

        lights["rim"].location = (mm(360), mm(-330), mm(265))
        aim_at(lights["rim"], (0, 2, 16))
        lights["rim"].data.energy = 2.15

        lights["fill"].location = (mm(340), mm(340), mm(210))
        aim_at(lights["fill"], (0, 14, 14))
        lights["fill"].data.energy = 0.45

        lights["top"].location = (mm(0), mm(45), mm(480))
        aim_at(lights["top"], (0, 14, 18))
        lights["top"].data.energy = 0.40

        # Focused grazing accent to light up recessed stainless USB-C shell + gold pins cleanly
        lights["accent"].location = (mm(42), mm(175), mm(24))
        aim_at(lights["accent"], (0, 25, 7.5))
        lights["accent"].data.energy = 0.50

    elif mode == "side":
        # Architectural 135 mm profile: deep stealth black case + crisp 1 mm silicone foot gap!
        lights["key"].location = (mm(380), mm(-330), mm(285))
        aim_at(lights["key"], (0, 0, 14))
        lights["key"].data.energy = 1.75

        lights["rim"].location = (mm(-360), mm(180), mm(310))
        aim_at(lights["rim"], (0, 0, 15))
        lights["rim"].data.energy = 2.40

        lights["fill"].location = (mm(410), mm(300), mm(170))
        aim_at(lights["fill"], (0, 4, 12))
        lights["fill"].data.energy = 0.60

        lights["top"].location = (mm(30), mm(0), mm(470))
        aim_at(lights["top"], (0, 0, 16))
        lights["top"].data.energy = 0.55

        # Gentle low back-floor rim so the 1.00 mm clearance gap under the ABS belly reads cleanly
        lights["accent"].location = (mm(-320), mm(-10), mm(16))
        aim_at(lights["accent"], (0, -2, 2))
        lights["accent"].data.energy = 0.75

    elif mode == "top":
        # Low-angle raking studio lights (avoiding specular glare off top PC deck!) so smoky PC
        # stays rich dark-tinted, debossed "W" pops with crisp rim shadows, & XDA dish reads deep!
        lights["key"].location = (mm(-420), mm(-240), mm(215))
        aim_at(lights["key"], (0, 0, 18))
        lights["key"].data.energy = 2.30

        lights["rim"].location = (mm(390), mm(320), mm(195))
        aim_at(lights["rim"], (0, 12, 19))
        lights["rim"].data.energy = 1.75

        lights["fill"].location = (mm(320), mm(-360), mm(270))
        aim_at(lights["fill"], (0, -6, 18))
        lights["fill"].data.energy = 0.55

        lights["top"].location = (mm(0), mm(-120), mm(520))
        aim_at(lights["top"], (0, 0, 18))
        lights["top"].data.energy = 0.22

        lights["accent"].data.energy = 0.0


def configure_render_engine():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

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

    world = bpy.data.worlds.new("Studio_World")
    scene.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = hex_to_linear("#05070B")
    bg.inputs["Strength"].default_value = 0.05

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
            scene.view_settings.look = "Medium High Contrast"
        except Exception:
            pass
    scene.view_settings.exposure = -0.25


def make_camera(stage_col):
    cam_data = bpy.data.cameras.new("Studio_Camera")
    cam_data.clip_start = 0.002
    cam_data.clip_end = 10.0
    cam_obj = bpy.data.objects.new("Studio_Camera", cam_data)
    stage_col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    return cam_obj


# ---------------------------------------------------------------------------
# Dimensional Audit Utility
# ---------------------------------------------------------------------------
def audit_dimensions(uwu_col):
    """Print exact world-space bounding box of WootingUwUStealth meshes in mm."""
    bpy.context.view_layer.update()
    xs, ys, zs = [], [], []
    case_zs = []
    for obj in uwu_col.objects:
        if obj.type != "MESH":
            continue
        mw = obj.matrix_world
        for corner in obj.bound_box:
            p = mw @ Vector(corner)
            xs.append(p.x / MM)
            ys.append(p.y / MM)
            zs.append(p.z / MM)
            if "Case" in obj.name or "Diffuser" in obj.name:
                case_zs.append(p.z / MM)

    print("[UwU Audit] ---------------------------------------------------")
    print(f"[UwU Audit] X span: {min(xs):.3f} .. {max(xs):.3f} mm  (width = {max(xs) - min(xs):.3f} mm, spec = 75.000)")
    print(f"[UwU Audit] Y span: {min(ys):.3f} .. {max(ys):.3f} mm  (depth = {max(ys) - min(ys):.3f} mm, spec = 56.600)")
    print(f"[UwU Audit] Z span (total): {min(zs):.3f} .. {max(zs):.3f} mm  (spec = 0.000 .. 28.203)")
    print(f"[UwU Audit] Z span (case):  {min(case_zs):.3f} .. {max(case_zs):.3f} mm  (spec = 1.000 .. 20.000)")
    print(f"[UwU Audit] Objects in WootingUwUStealth: {len(uwu_col.objects)}")
    print("[UwU Audit] ---------------------------------------------------")


# ---------------------------------------------------------------------------
# Main Build, Asset Save & 4-View Studio Render Pipeline
# ---------------------------------------------------------------------------
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root_col = bpy.context.scene.collection

    # Dedicated clean asset collection (appendable by downstream mockups)
    uwu_col = bpy.data.collections.new("WootingUwUStealth")
    root_col.children.link(uwu_col)

    # Separate studio stage collection
    stage_col = bpy.data.collections.new("Studio_Stage")
    root_col.children.link(stage_col)

    # Origin root empty at (0, 0, 0) (desk directly below center keycap)
    uwu_root = bpy.data.objects.new("UwU_Root", None)
    uwu_root.empty_display_type = "PLAIN_AXES"
    uwu_root.empty_display_size = mm(15.0)
    uwu_root.location = (0.0, 0.0, 0.0)
    uwu_col.objects.link(uwu_root)

    # 1. Build materials & all Wooting UwU Stealth geometry
    mats = build_materials()
    build_bottom_case(mats, uwu_col, uwu_root)
    build_usbc_receptacle(mats, uwu_col, uwu_root)
    build_top_shells(mats, uwu_col, uwu_root)
    build_front_silicone_buttons(mats, uwu_col, uwu_root)
    build_keys_and_switches(mats, uwu_col, uwu_root)
    build_rear_light_pipe(mats, uwu_col, uwu_root)

    # 2. Verify exact millimeter dimensions
    audit_dimensions(uwu_col)

    # 3. Build studio stage, lights, camera & Cycles Metal GPU config
    build_studio_desk(mats, stage_col)
    lights = setup_studio_lights(stage_col)
    cam = make_camera(stage_col)
    configure_render_engine()

    # 4. Save clean reusable .blend asset
    bpy.ops.wm.save_as_mainfile(filepath=ASSET_BLEND_PATH)
    print(f"[UwU] Saved reusable asset: {ASSET_BLEND_PATH}")

    def render_persp(filename, cam_loc_mm, target_mm, lens_mm, light_mode):
        configure_lights_for_view(lights, light_mode)
        cam.data.type = "PERSP"
        cam.data.lens = lens_mm
        cam.location = (mm(cam_loc_mm[0]), mm(cam_loc_mm[1]), mm(cam_loc_mm[2]))
        aim_at(cam, target_mm)
        out_path = os.path.join(RENDER_DIR, filename)
        bpy.context.scene.render.filepath = out_path
        print(f"[UwU] Rendering {filename} ...")
        bpy.ops.render.render(write_still=True)
        print(f"[UwU] Saved {out_path}")

    def render_ortho_top(filename, target_mm, ortho_scale_mm, light_mode):
        configure_lights_for_view(lights, light_mode)
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = mm(ortho_scale_mm)
        cam.location = (mm(target_mm[0]), mm(target_mm[1]), mm(260.0))
        cam.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        out_path = os.path.join(RENDER_DIR, filename)
        bpy.context.scene.render.filepath = out_path
        print(f"[UwU] Rendering {filename} ...")
        bpy.ops.render.render(write_still=True)
        print(f"[UwU] Saved {out_path}")

    # View 1: Front 3/4 Studio Hero
    render_persp(
        "01-front-hero.png",
        cam_loc_mm=(-122, -168, 102),
        target_mm=(0, -2, 13.5),
        lens_mm=75.0,
        light_mode="front",
    )

    # View 2: Rear 3/4 Diffuser & USB-C View
    render_persp(
        "02-rear-diffuser-usbc.png",
        cam_loc_mm=(112, 178, 92),
        target_mm=(0, 6, 13.0),
        lens_mm=75.0,
        light_mode="rear",
    )

    # View 3: 135 mm Telephoto Side Profile (Front -Y on left, Rear +Y on right)
    render_persp(
        "03-side-profile.png",
        cam_loc_mm=(310, -1.5, 14.5),
        target_mm=(0, -1.5, 13.5),
        lens_mm=135.0,
        light_mode="side",
    )

    # View 4: Orthographic Top-Down Plan (+Y rear at top, -Y front at bottom)
    render_ortho_top(
        "04-top-down.png",
        target_mm=(0, -1.5, 0),
        ortho_scale_mm=132.0,
        light_mode="top",
    )

    print("[UwU] All 4 studio reference renders completed successfully.")


if __name__ == "__main__":
    main()
