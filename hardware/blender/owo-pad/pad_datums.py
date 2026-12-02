"""Locked ADR-0011 / ADR-0012 dimensional datums, materials, and BMesh builders for OwO Pad.

All geometric coordinates are authored in millimeters (Z-up right-handed world frame:
X in [-39.0, +39.0], Y = 0.0 at flush Terminal-to-Pad dock seam, Z = 0.0 on desk)
and converted to Blender meters via MM = 0.001.
"""

import math
import os
import struct
import tempfile
import zlib
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

MM = 0.001

# ---------------------------------------------------------------------------
# Locked ADR-0011 / ADR-0012 Coplanar Plinth & 2x1 OwO Pad Datums (mm)
# ---------------------------------------------------------------------------

BODY_WIDTH_MM = 78.0
CORNER_RADIUS_MM = 1.80
CNC_CHAMFER_MM = 0.50

# Shared Coplanar Exterior Plinth Stack (Terminal V3 & OwO Pad identical)
Z_DESK_MM = 0.00
Z_FOOT_RECESS_TOP_MM = 1.45
Z_BRASS_BOT_MM = 1.00
Z_BRASS_TOP_MM = 4.50
Z_DIFFUSER_BOT_MM = 4.50
Z_DIFFUSER_TOP_MM = 6.70
DIFFUSER_INSET_MM = 0.60

# OwO Pad Shell & Switch Stack (78.0 x 40.0 x 20.0 mm; 28.80 mm to XDA PBT keycaps)
PAD_DEPTH_MM = 40.0
PAD_HEIGHT_MM = 20.0
PAD_CENTER_Y_MM = -PAD_DEPTH_MM * 0.5  # -20.0 mm (Y in [-40.0, 0.0])
PAD_KEY_WELL_W_MM = 59.0
PAD_KEY_WELL_D_MM = 19.6
PAD_Y_KEYS_MM = -22.50
PAD_KEY_PITCH_MM = 19.05
PAD_KEY_XS_MM = (-PAD_KEY_PITCH_MM, 0.0, +PAD_KEY_PITCH_MM)
PAD_BRASS_POCKET_FLOOR_Z_MM = 3.70

# Co-leveled 4-Layer ENIG PCB Datum (Z = 7.30..8.90 mm on BOTH Pad and Terminal)
Z_PCB_BOT_MM = 7.30
Z_PCB_TOP_MM = 8.90
PAD_PCB_W_MM = 72.0
PAD_PCB_D_MM = 34.5
PAD_PCB_CENTER_Y_MM = -19.50  # Y in [-36.75, -2.25] -> +0.25 mm clear of rear cavity wall Y=-2.00
PAD_SCREW_XY_MM = [
    ("Front_Left", -33.0, -33.2),
    ("Front_Right", +33.0, -33.2),
    ("Rear_Left", -33.0, -13.0),
    ("Rear_Right", +33.0, -13.0),
]

# Switch Plate, Poron Foam & Keycap Stack (Cherry MX 5.00 mm plate-top-to-PCB-top)
PAD_PLATE_BOT_Z_MM = 12.40
PAD_PLATE_TOP_Z_MM = 13.90
PAD_FOAM_BOT_Z_MM = 8.95
PAD_FOAM_TOP_Z_MM = 12.35
PAD_KEYCAP_BASE_Z_MM = 20.00
PAD_KEYCAP_HEIGHT_MM = 8.80  # Top Z = 28.80 mm (center of ADR-0011 28.6..29.0 mm lock)

# ADR-0012 5-Pin Magnetic Pogo Dock (5V, D-, D+, GND, POGO_DOCK_ID) & Shifted Rear USB-C
Z_POGO_CENTER_MM = 11.44  # 8.90 + 2.54 mm direct-solder Mill-Max 399 / 829 centerline
POGO_PIN_COUNT = 5
POGO_PIN_XS_MM = (-5.08, -2.54, 0.0, +2.54, +5.08)
MAGNET_X_MM = 16.50
MAGNET_Z_MM = 14.80
MAGNET_DIAM_MM = 8.00
MAGNET_THICK_MM = 3.00
MAGNET_SKIN_MM = 0.50

PAD_USBC_X_MM = -27.50  # >=2.12 mm solid aluminum web to left Ø8 mm magnet channel
PAD_USBC_Z_MM = 10.00   # Locked ADR-0011 Pad standalone USB-C centerline
PAD_USBC_CUTOUT_W_MM = 9.60
PAD_USBC_CUTOUT_H_MM = 3.70

# Terminal S1-Audio (V3) Master Envelope Datums (78.0 x 67.0 x 50.0 mm)
TERM_DEPTH_MM = 67.0
TERM_HEIGHT_MM = 50.0
TERM_CENTER_Y_MM = TERM_DEPTH_MM * 0.5  # +33.5 mm (Y in [0.0, +67.0])
TERM_FRONT_WALL_H_MM = 20.0
TERM_SLOPE_DEG = 35.0
TERM_SLOPE_RAD = math.radians(TERM_SLOPE_DEG)
TERM_SLOPE_RISE_MM = TERM_HEIGHT_MM - TERM_FRONT_WALL_H_MM  # 30.00 mm
TERM_SLOPE_RUN_MM = TERM_SLOPE_RISE_MM / math.tan(TERM_SLOPE_RAD)  # 42.8444 mm
TERM_SLOPE_LEN_MM = TERM_SLOPE_RISE_MM / math.sin(TERM_SLOPE_RAD)  # 52.3034 mm
TERM_RAMP_NORMAL = Vector((0.0, -math.sin(TERM_SLOPE_RAD), math.cos(TERM_SLOPE_RAD)))
TERM_USBC_Z_MM = 10.50
TERM_PCB_W_MM = 70.0
TERM_PCB_D_MM = 48.0
TERM_PCB_CENTER_Y_MM = 30.0


def get_owo_temp_dir(subdir=None):
    """Return a portable temporary directory honoring OWO_TMP_DIR, TMPDIR, Tabletop, or system temp."""
    env_override = os.environ.get("OWO_TMP_DIR") or os.environ.get("TMPDIR")
    if env_override:
        base = Path(env_override) / "owo-terminal"
    elif Path("/Volumes/Tabletop/.tmp").is_dir():
        base = Path("/Volumes/Tabletop/.tmp/owo-terminal")
    else:
        base = Path(tempfile.gettempdir()) / "owo-terminal"
    target = base / subdir if subdir else base
    target.mkdir(parents=True, exist_ok=True)
    return target


# ---------------------------------------------------------------------------
# Collection & Metadata Helpers
# ---------------------------------------------------------------------------

def get_or_create_collection(name, parent_collection=None):
    """Return existing collection by name or create and link it under parent_collection."""
    collection = bpy.data.collections.get(name)
    if collection is None:
        collection = bpy.data.collections.new(name)
    target_parent = parent_collection if parent_collection is not None else bpy.context.scene.collection
    if collection.name not in target_parent.children:
        target_parent.children.link(collection)
    return collection


def link_object_to_collection(obj, collection):
    """Link object exclusively into the given Blender collection."""
    for existing in list(obj.users_collection):
        existing.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def register_component(
    obj,
    registry,
    collection,
    bom_mpn,
    bom_category,
    designator="",
    verbose_name="",
    value_or_spec="",
    subsystem="OwO Pad",
    extra_props=None,
):
    """Place object in its collection, record nominal transform & BOM/inspector metadata."""
    link_object_to_collection(obj, collection)
    obj["bom_mpn"] = str(bom_mpn)
    obj["bom_category"] = str(bom_category)
    obj["designator"] = str(designator)
    obj["verbose_name"] = str(verbose_name or obj.name.replace("_", " "))
    obj["value_or_spec"] = str(value_or_spec)
    obj["subsystem"] = str(subsystem)
    obj["geometry_source"] = "procedural_adr0012"
    obj["nominal_location_mm"] = [
        round(obj.location.x / MM, 4),
        round(obj.location.y / MM, 4),
        round(obj.location.z / MM, 4),
    ]
    if extra_props:
        for key, val in extra_props.items():
            obj[key] = val
    registry[obj.name] = obj
    return obj


# Ultra-lean geometric vector stroke font for laser-marked PCB reference designators
# Each glyph maps to line segments ((x0, y0), (x1, y1)) in normalized [0..1] x [0..1] box
_STROKE_GLYPHS = {
    "0": [((0.1, 0.0), (0.9, 0.0)), ((0.9, 0.0), (0.9, 1.0)), ((0.9, 1.0), (0.1, 1.0)), ((0.1, 1.0), (0.1, 0.0))],
    "1": [((0.5, 0.0), (0.5, 1.0)), ((0.2, 0.8), (0.5, 1.0)), ((0.2, 0.0), (0.8, 0.0))],
    "2": [((0.1, 1.0), (0.9, 1.0)), ((0.9, 1.0), (0.9, 0.5)), ((0.9, 0.5), (0.1, 0.5)), ((0.1, 0.5), (0.1, 0.0)), ((0.1, 0.0), (0.9, 0.0))],
    "3": [((0.1, 1.0), (0.9, 1.0)), ((0.9, 1.0), (0.9, 0.0)), ((0.1, 0.5), (0.9, 0.5)), ((0.1, 0.0), (0.9, 0.0))],
    "4": [((0.1, 1.0), (0.1, 0.5)), ((0.1, 0.5), (0.9, 0.5)), ((0.9, 1.0), (0.9, 0.0))],
    "5": [((0.9, 1.0), (0.1, 1.0)), ((0.1, 1.0), (0.1, 0.5)), ((0.1, 0.5), (0.9, 0.5)), ((0.9, 0.5), (0.9, 0.0)), ((0.9, 0.0), (0.1, 0.0))],
    "6": [((0.9, 1.0), (0.1, 1.0)), ((0.1, 1.0), (0.1, 0.0)), ((0.1, 0.0), (0.9, 0.0)), ((0.9, 0.0), (0.9, 0.5)), ((0.9, 0.5), (0.1, 0.5))],
    "7": [((0.1, 1.0), (0.9, 1.0)), ((0.9, 1.0), (0.4, 0.0))],
    "8": [((0.1, 0.0), (0.9, 0.0)), ((0.9, 0.0), (0.9, 1.0)), ((0.9, 1.0), (0.1, 1.0)), ((0.1, 1.0), (0.1, 0.0)), ((0.1, 0.5), (0.9, 0.5))],
    "9": [((0.1, 0.0), (0.9, 0.0)), ((0.9, 0.0), (0.9, 1.0)), ((0.9, 1.0), (0.1, 1.0)), ((0.1, 1.0), (0.1, 0.5)), ((0.1, 0.5), (0.9, 0.5))],
    "C": [((0.9, 1.0), (0.1, 1.0)), ((0.1, 1.0), (0.1, 0.0)), ((0.1, 0.0), (0.9, 0.0))],
    "D": [((0.1, 0.0), (0.1, 1.0)), ((0.1, 1.0), (0.7, 1.0)), ((0.7, 1.0), (0.9, 0.75)), ((0.9, 0.75), (0.9, 0.25)), ((0.9, 0.25), (0.7, 0.0)), ((0.7, 0.0), (0.1, 0.0))],
    "E": [((0.9, 1.0), (0.1, 1.0)), ((0.1, 1.0), (0.1, 0.0)), ((0.1, 0.0), (0.9, 0.0)), ((0.1, 0.5), (0.75, 0.5))],
    "J": [((0.2, 1.0), (0.9, 1.0)), ((0.7, 1.0), (0.7, 0.15)), ((0.7, 0.15), (0.4, 0.0)), ((0.4, 0.0), (0.1, 0.2))],
    "L": [((0.1, 1.0), (0.1, 0.0)), ((0.1, 0.0), (0.9, 0.0))],
    "R": [((0.1, 0.0), (0.1, 1.0)), ((0.1, 1.0), (0.85, 1.0)), ((0.85, 1.0), (0.85, 0.52)), ((0.85, 0.52), (0.1, 0.52)), ((0.45, 0.52), (0.9, 0.0))],
    "S": [((0.9, 1.0), (0.1, 1.0)), ((0.1, 1.0), (0.1, 0.5)), ((0.1, 0.5), (0.9, 0.5)), ((0.9, 0.5), (0.9, 0.0)), ((0.9, 0.0), (0.1, 0.0))],
    "U": [((0.1, 1.0), (0.1, 0.0)), ((0.1, 0.0), (0.9, 0.0)), ((0.9, 0.0), (0.9, 1.0))],
    "W": [((0.05, 1.0), (0.25, 0.0)), ((0.25, 0.0), (0.5, 0.55)), ((0.5, 0.55), (0.75, 0.0)), ((0.75, 0.0), (0.95, 1.0))],
    "Y": [((0.1, 1.0), (0.5, 0.5)), ((0.9, 1.0), (0.5, 0.5)), ((0.5, 0.5), (0.5, 0.0))],
}


# ---------------------------------------------------------------------------
# Multi-Material BMesh Builder (1 Physical BOM Component = 1 Clean Mesh)
# ---------------------------------------------------------------------------

class MultiMaterialMeshBuilder:
    """Accumulates CAD sub-primitives into one clean multi-material Blender mesh."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.materials = []
        self._mat_index = {}

    def _slot(self, mat):
        key = mat.name
        if key not in self._mat_index:
            self._mat_index[key] = len(self.materials)
            self.materials.append(mat)
        return self._mat_index[key]

    def _assign_mat(self, geom_verts, mat):
        idx = self._slot(mat)
        vert_set = set(geom_verts)
        for face in self.bm.faces:
            if all(v in vert_set for v in face.verts):
                face.material_index = idx

    def add_box(self, size_xyz_mm, offset_xyz_mm=(0.0, 0.0, 0.0), rot_euler=(0.0, 0.0, 0.0), bevel_mm=0.0, mat=None):
        """Append a beveled box in local millimeter coordinates."""
        before_verts = set(self.bm.verts)
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = ret["verts"]
        scale_mat = Matrix.Diagonal((size_xyz_mm[0] * MM, size_xyz_mm[1] * MM, size_xyz_mm[2] * MM, 1.0))
        bmesh.ops.transform(self.bm, matrix=scale_mat, verts=verts)

        if bevel_mm > 0.0:
            vert_set = set(verts)
            edges = [e for e in self.bm.edges if e.verts[0] in vert_set and e.verts[1] in vert_set]
            bmesh.ops.bevel(
                self.bm, geom=edges, offset=bevel_mm * MM, segments=2,
                affect="EDGES", clamp_overlap=True,
            )

        new_verts = [v for v in self.bm.verts if v not in before_verts]
        rot_mat = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        tr_mat = Matrix.Translation((offset_xyz_mm[0] * MM, offset_xyz_mm[1] * MM, offset_xyz_mm[2] * MM))
        bmesh.ops.transform(self.bm, matrix=tr_mat @ rot_mat, verts=new_verts)
        if mat is not None:
            self._assign_mat(new_verts, mat)

    def add_cylinder(self, diameter_mm, length_mm, axis="Z", offset_xyz_mm=(0.0, 0.0, 0.0), segs=24, bevel_mm=0.0, mat=None):
        """Append a cylinder oriented along X, Y, or Z in local millimeter coordinates."""
        if axis not in ("X", "Y", "Z"):
            raise ValueError(f"Unsupported cylinder axis '{axis}'; expected 'X', 'Y', or 'Z'")
        before_verts = set(self.bm.verts)
        ret = bmesh.ops.create_cone(
            self.bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=diameter_mm * 0.5 * MM, radius2=diameter_mm * 0.5 * MM, depth=length_mm * MM,
        )
        verts = ret["verts"]
        if bevel_mm > 0.0:
            vert_set = set(verts)
            cap_edges = [
                e for e in self.bm.edges
                if e.verts[0] in vert_set and e.verts[1] in vert_set
                and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6
            ]
            bmesh.ops.bevel(
                self.bm, geom=cap_edges, offset=bevel_mm * MM, segments=2,
                affect="EDGES", clamp_overlap=True,
            )

        new_verts = [v for v in self.bm.verts if v not in before_verts]
        rot = (0.0, 0.0, 0.0)
        if axis == "Y":
            rot = (math.pi * 0.5, 0.0, 0.0)
        elif axis == "X":
            rot = (0.0, math.pi * 0.5, 0.0)
        rot_mat = Euler(rot, "XYZ").to_matrix().to_4x4()
        tr_mat = Matrix.Translation((offset_xyz_mm[0] * MM, offset_xyz_mm[1] * MM, offset_xyz_mm[2] * MM))
        bmesh.ops.transform(self.bm, matrix=tr_mat @ rot_mat, verts=new_verts)
        if mat is not None:
            self._assign_mat(new_verts, mat)

    def add_frustum(self, d_bot_mm, d_top_mm, length_mm, offset_xyz_mm=(0.0, 0.0, 0.0), segs=24, mat=None):
        """Append a Z-axis cone frustum (e.g. countersunk Torx screw head)."""
        ret = bmesh.ops.create_cone(
            self.bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=d_bot_mm * 0.5 * MM, radius2=d_top_mm * 0.5 * MM, depth=length_mm * MM,
        )
        verts = ret["verts"]
        tr_mat = Matrix.Translation((offset_xyz_mm[0] * MM, offset_xyz_mm[1] * MM, offset_xyz_mm[2] * MM))
        bmesh.ops.transform(self.bm, matrix=tr_mat, verts=verts)
        if mat is not None:
            self._assign_mat(verts, mat)

    def add_lofted_rounded_rings(self, ring_specs, segments=6, mat=None):
        """Append a closed loft across (z_mm, width_mm, depth_mm, radius_mm) rings."""
        rings = []
        all_verts = []
        for z_mm, w_mm, d_mm, r_mm in ring_specs:
            pts = rounded_rect_points(w_mm, d_mm, r_mm, segments=segments)
            ring = [self.bm.verts.new((px * MM, py * MM, z_mm * MM)) for (px, py) in pts]
            rings.append(ring)
            all_verts.extend(ring)
        n = len(rings[0])
        for ri in range(len(rings) - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            for i in range(n):
                ni = (i + 1) % n
                self.bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
        self.bm.faces.new(list(reversed(rings[0])))
        self.bm.faces.new(rings[-1])
        if mat is not None:
            self._assign_mat(all_verts, mat)

    def add_laser_designator(
        self,
        text,
        center_xy_mm,
        z_surface_mm,
        max_width_mm,
        max_height_mm,
        mat,
        facing_sign=1.0,
        relief_mm=0.035,
    ):
        """Emboss crisp, low-poly laser-marked reference designator text onto a component face."""
        clean = str(text).upper()
        if not clean:
            return
        n_chars = len(clean)
        char_aspect = 0.62
        gap_ratio = 0.30
        total_units = n_chars * char_aspect + max(0, n_chars - 1) * gap_ratio
        char_h = min(max_height_mm, max_width_mm / max(0.1, total_units))
        char_w = char_h * char_aspect
        gap = char_h * gap_ratio
        stroke_w = max(0.055, char_h * 0.16)
        total_w = n_chars * char_w + max(0, n_chars - 1) * gap
        x_cursor = center_xy_mm[0] - total_w * 0.5
        y_base = center_xy_mm[1] - char_h * 0.5
        z_mid = z_surface_mm + facing_sign * (relief_mm * 0.5)

        for ch in clean:
            segs = _STROKE_GLYPHS.get(ch, [])
            for (u0, v0), (u1, v1) in segs:
                px0 = x_cursor + u0 * char_w
                py0 = y_base + v0 * char_h
                px1 = x_cursor + u1 * char_w
                py1 = y_base + v1 * char_h
                dx, dy = px1 - px0, py1 - py0
                seg_len = math.hypot(dx, dy)
                if seg_len < 1e-4:
                    continue
                ang = math.atan2(dy, dx)
                self.add_box(
                    (seg_len + stroke_w * 0.6, stroke_w, relief_mm),
                    ((px0 + px1) * 0.5, (py0 + py1) * 0.5, z_mid),
                    rot_euler=(0.0, 0.0, ang),
                    mat=mat,
                )
            x_cursor += char_w + gap

    def build(self, loc_xyz_mm=(0.0, 0.0, 0.0), rot_euler=(0.0, 0.0, 0.0), split_angle_deg=28.0):
        """Finalize BMesh into a Blender Object with CAD edge-split shading."""
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for mat in self.materials:
            mesh.materials.append(mat)
        obj = bpy.data.objects.new(self.name, mesh)
        obj.location = (loc_xyz_mm[0] * MM, loc_xyz_mm[1] * MM, loc_xyz_mm[2] * MM)
        obj.rotation_euler = rot_euler
        finalize_cad_shading(obj, split_angle_deg)
        return obj


# ---------------------------------------------------------------------------
# Standalone CAD Primitives & Boolean Helpers (Blender 5.2 Compatible)
# ---------------------------------------------------------------------------

def finalize_cad_shading(obj, split_angle_deg=26.0):
    """Apply smooth shading + crisp EdgeSplit modifier (Blender 5.2 compatible)."""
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


def apply_boolean(target_obj, cutter_obj, operation="DIFFERENCE"):
    """Apply an EXACT boolean modifier and always clean up the temporary cutter object."""
    for mod in list(target_obj.modifiers):
        if mod.type == "EDGE_SPLIT":
            target_obj.modifiers.remove(mod)
    linked_temp = False
    if target_obj.name not in bpy.context.scene.collection.objects and not target_obj.users_collection:
        bpy.context.scene.collection.objects.link(target_obj)
        linked_temp = True
    try:
        mod = target_obj.modifiers.new(name=f"Bool_{cutter_obj.name}", type="BOOLEAN")
        mod.operation = operation
        mod.solver = "EXACT"
        mod.object = cutter_obj
        bpy.context.view_layer.objects.active = target_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    finally:
        if cutter_obj.name in bpy.data.objects:
            cutter_mesh = cutter_obj.data
            bpy.data.objects.remove(cutter_obj, do_unlink=True)
            if cutter_mesh is not None and cutter_mesh.users == 0:
                bpy.data.meshes.remove(cutter_mesh)
        if linked_temp and target_obj.name in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.unlink(target_obj)


def rounded_rect_points(width_mm, depth_mm, radius_mm, segments=8):
    """Return 2D CCW loop points (x, y) in mm for a rounded rectangle centered at (0, 0)."""
    hw = width_mm * 0.5
    hd = depth_mm * 0.5
    r = min(max(0.05, radius_mm), hw * 0.95, hd * 0.95)
    corners = [
        (hw - r, hd - r, 0.0, math.pi * 0.5),
        (-hw + r, hd - r, math.pi * 0.5, math.pi),
        (-hw + r, -hd + r, math.pi, math.pi * 1.5),
        (hw - r, -hd + r, math.pi * 1.5, math.pi * 2.0),
    ]
    pts = []
    for cx, cy, a0, a1 in corners:
        for i in range(segments + 1):
            ang = a0 + (a1 - a0) * (i / segments)
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def make_chamfered_slab(
    name,
    width_mm,
    depth_mm,
    z0_mm,
    z1_mm,
    radius_mm=1.8,
    chamfer_bot_mm=0.0,
    chamfer_top_mm=0.0,
    center_x_mm=0.0,
    center_y_mm=0.0,
    segments=8,
    mat=None,
):
    """Create a chamfered rounded-rectangle slab centered in local coords at (0, 0, z_mid)."""
    if chamfer_bot_mm + chamfer_top_mm >= (z1_mm - z0_mm):
        raise ValueError(f"Slab '{name}' chamfers exceed height ({z1_mm - z0_mm:.3f} mm)")
    z_mid = 0.5 * (z0_mm + z1_mm)
    lz0 = z0_mm - z_mid
    lz1 = z1_mm - z_mid

    ring_specs = []
    if chamfer_bot_mm > 0.0:
        ring_specs.append((lz0, width_mm - 2.0 * chamfer_bot_mm, depth_mm - 2.0 * chamfer_bot_mm, max(0.15, radius_mm - chamfer_bot_mm * 0.7)))
        ring_specs.append((lz0 + chamfer_bot_mm, width_mm, depth_mm, max(0.15, radius_mm)))
    else:
        ring_specs.append((lz0, width_mm, depth_mm, max(0.15, radius_mm)))

    if chamfer_top_mm > 0.0:
        ring_specs.append((lz1 - chamfer_top_mm, width_mm, depth_mm, max(0.15, radius_mm)))
        ring_specs.append((lz1, width_mm - 2.0 * chamfer_top_mm, depth_mm - 2.0 * chamfer_top_mm, max(0.15, radius_mm - chamfer_top_mm * 0.7)))
    else:
        ring_specs.append((lz1, width_mm, depth_mm, max(0.15, radius_mm)))

    builder = MultiMaterialMeshBuilder(name)
    builder.add_lofted_rounded_rings(ring_specs, segments=segments, mat=mat)
    return builder.build(loc_xyz_mm=(center_x_mm, center_y_mm, z_mid), split_angle_deg=26.0)


def make_cutter_box(name, size_xyz_mm, loc_xyz_mm, rot_euler=(0.0, 0.0, 0.0), bevel_mm=0.0):
    """Create a temporary boolean cutter box positioned in world mm."""
    builder = MultiMaterialMeshBuilder(name)
    builder.add_box(size_xyz_mm, bevel_mm=bevel_mm)
    return builder.build(loc_xyz_mm=loc_xyz_mm, rot_euler=rot_euler, split_angle_deg=26.0)


def make_cutter_cylinder(name, diameter_mm, length_mm, axis="Z", loc_xyz_mm=(0.0, 0.0, 0.0), segs=24):
    """Create a temporary boolean cutter cylinder positioned in world mm."""
    builder = MultiMaterialMeshBuilder(name)
    builder.add_cylinder(diameter_mm, length_mm, axis=axis, segs=segs)
    return builder.build(loc_xyz_mm=loc_xyz_mm, split_angle_deg=34.0)


def make_stadium_prism(name, width_mm, height_mm, depth_mm, axis="Y", loc_xyz_mm=(0.0, 0.0, 0.0), segs=10, bevel_mm=0.0, mat=None):
    """Create a rounded-end stadium prism with baked axis orientation (identity object rotation)."""
    if axis not in ("X", "Y", "Z"):
        raise ValueError(f"Unsupported stadium axis '{axis}'; expected 'X', 'Y', or 'Z'")
    r = min(height_mm * 0.5, width_mm * 0.5)
    straight = max(0.0, width_mm - 2.0 * r)
    pts2d = []
    if straight > 1e-6:
        for i in range(segs + 1):
            ang = -math.pi * 0.5 + math.pi * (i / segs)
            pts2d.append((straight * 0.5 + r * math.cos(ang), r * math.sin(ang)))
        for i in range(segs + 1):
            ang = math.pi * 0.5 + math.pi * (i / segs)
            pts2d.append((-straight * 0.5 + r * math.cos(ang), r * math.sin(ang)))
    else:
        for i in range(segs * 2):
            ang = 2.0 * math.pi * (i / (segs * 2))
            pts2d.append((r * math.cos(ang), r * math.sin(ang)))

    bm = bmesh.new()
    hd = depth_mm * 0.5 * MM
    v_bot = [bm.verts.new((px * MM, py * MM, -hd)) for (px, py) in pts2d]
    v_top = [bm.verts.new((px * MM, py * MM, +hd)) for (px, py) in pts2d]
    n = len(pts2d)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((v_bot[i], v_bot[ni], v_top[ni], v_top[i]))
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    if bevel_mm > 0.0:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel_mm * MM, segments=2, affect="EDGES", clamp_overlap=True)

    # Bake axis rotation directly into vertices so object keeps clean identity rotation_euler
    if axis == "Y":
        bmesh.ops.transform(bm, matrix=Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4(), verts=bm.verts)
    elif axis == "X":
        bmesh.ops.transform(bm, matrix=Euler((math.pi * 0.5, 0.0, math.pi * 0.5), "XYZ").to_matrix().to_4x4(), verts=bm.verts)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (loc_xyz_mm[0] * MM, loc_xyz_mm[1] * MM, loc_xyz_mm[2] * MM)
    if mat is not None:
        obj.data.materials.append(mat)
    finalize_cad_shading(obj, 34.0)
    return obj


def make_extruded_yz_profile(name, yz_pts_mm, x_min_mm, x_max_mm, mat=None):
    """Extrude a 2D (Y, Z) polygon along X in world coordinates."""
    bm = bmesh.new()
    v_left = [bm.verts.new((x_min_mm * MM, y * MM, z * MM)) for (y, z) in yz_pts_mm]
    v_right = [bm.verts.new((x_max_mm * MM, y * MM, z * MM)) for (y, z) in yz_pts_mm]
    n = len(yz_pts_mm)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((v_left[i], v_left[ni], v_right[ni], v_right[i]))
    bm.faces.new(list(reversed(v_left)))
    bm.faces.new(v_right)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    finalize_cad_shading(obj, 26.0)
    return obj


# ---------------------------------------------------------------------------
# Proven Metal Cycles Studio Material Library
# ---------------------------------------------------------------------------

def _make_principled(
    name,
    base_color,
    metallic=0.0,
    roughness=0.5,
    specular=0.45,
    coat=0.0,
    coat_rough=0.1,
    transmission=0.0,
    ior=1.45,
    emission_col=None,
    emission_str=0.0,
    bump_scale=0.0,
    bump_str=0.0,
):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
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
    if "Coat Weight" in bsdf.inputs:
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


def _make_anodized_aluminum_black(name="Aluminum_6061_MatteBlack"):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 3400.0
    n_fine.inputs["Detail"].default_value = 8.0
    n_fine.inputs["Roughness"].default_value = 0.65

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 65.0
    n_macro.inputs["Detail"].default_value = 3.0

    roughness_map = nt.nodes.new("ShaderNodeMapRange")
    roughness_map.inputs["From Min"].default_value = 0.25
    roughness_map.inputs["From Max"].default_value = 0.75
    roughness_map.inputs["To Min"].default_value = 0.41
    roughness_map.inputs["To Max"].default_value = 0.50

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.030
    bump.inputs["Distance"].default_value = 0.00025

    bsdf.inputs["Base Color"].default_value = (0.0095, 0.0108, 0.0136, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.68
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34

    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])
    nt.links.new(n_macro.outputs["Fac"], roughness_map.inputs["Value"])
    nt.links.new(roughness_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_satin_brass(name="Brass_Satin_C36000"):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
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

    roughness_map = nt.nodes.new("ShaderNodeMapRange")
    roughness_map.inputs["From Min"].default_value = 0.30
    roughness_map.inputs["From Max"].default_value = 0.70
    roughness_map.inputs["To Min"].default_value = 0.29
    roughness_map.inputs["To Max"].default_value = 0.38

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.020
    bump.inputs["Distance"].default_value = 0.0002

    bsdf.inputs["Base Color"].default_value = (0.76, 0.52, 0.19, 1.0)
    bsdf.inputs["Metallic"].default_value = 1.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.03
        bsdf.inputs["Coat Roughness"].default_value = 0.24

    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], roughness_map.inputs["Value"])
    nt.links.new(roughness_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_rgb_diffuser(name, emission_strength=2.4):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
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
    elts[1].color = (1.00, 0.34, 0.01, 1.0)
    mid = ramp.color_ramp.elements.new(0.50)
    mid.color = (0.28, 0.76, 0.48, 1.0)

    bsdf.inputs["Base Color"].default_value = (0.08, 0.10, 0.12, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["IOR"].default_value = 1.585
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.62
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.36
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    bsdf.inputs["Emission Strength"].default_value = emission_strength

    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], mrange.inputs["Value"])
    nt.links.new(mrange.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_studio_floor_mat(name="StudioFloor_GraphiteGrid"):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    def axis_grid_line(coord_socket, period_m, half_width_m):
        add_half = nt.nodes.new("ShaderNodeMath")
        add_half.operation = "ADD"
        add_half.inputs[1].default_value = period_m * 0.5
        nt.links.new(coord_socket, add_half.inputs[0])

        mod_n = nt.nodes.new("ShaderNodeMath")
        mod_n.operation = "FLOORED_MODULO"
        mod_n.inputs[1].default_value = period_m
        nt.links.new(add_half.outputs["Value"], mod_n.inputs[0])

        sub_half = nt.nodes.new("ShaderNodeMath")
        sub_half.operation = "SUBTRACT"
        sub_half.inputs[1].default_value = period_m * 0.5
        nt.links.new(mod_n.outputs["Value"], sub_half.inputs[0])

        abs_n = nt.nodes.new("ShaderNodeMath")
        abs_n.operation = "ABSOLUTE"
        nt.links.new(sub_half.outputs["Value"], abs_n.inputs[0])

        cmp_n = nt.nodes.new("ShaderNodeMapRange")
        cmp_n.clamp = True
        cmp_n.inputs["From Min"].default_value = half_width_m * 0.7
        cmp_n.inputs["From Max"].default_value = half_width_m * 1.4
        cmp_n.inputs["To Min"].default_value = 1.0
        cmp_n.inputs["To Max"].default_value = 0.0
        nt.links.new(abs_n.outputs["Value"], cmp_n.inputs["Value"])
        return cmp_n.outputs["Result"]

    maj_x = axis_grid_line(sep.outputs["X"], 0.020, 0.00032)
    maj_y = axis_grid_line(sep.outputs["Y"], 0.020, 0.00032)
    maj_or = nt.nodes.new("ShaderNodeMath")
    maj_or.operation = "MAXIMUM"
    nt.links.new(maj_x, maj_or.inputs[0])
    nt.links.new(maj_y, maj_or.inputs[1])

    min_x = axis_grid_line(sep.outputs["X"], 0.010, 0.00018)
    min_y = axis_grid_line(sep.outputs["Y"], 0.010, 0.00018)
    min_or = nt.nodes.new("ShaderNodeMath")
    min_or.operation = "MAXIMUM"
    nt.links.new(min_x, min_or.inputs[0])
    nt.links.new(min_y, min_or.inputs[1])

    vec_len = nt.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = "LENGTH"
    nt.links.new(geom.outputs["Position"], vec_len.inputs[0])

    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.clamp = True
    fade.inputs["From Min"].default_value = 0.14
    fade.inputs["From Max"].default_value = 0.38
    fade.inputs["To Min"].default_value = 1.0
    fade.inputs["To Max"].default_value = 0.0
    nt.links.new(vec_len.outputs["Value"], fade.inputs["Value"])

    min_scaled = nt.nodes.new("ShaderNodeMath")
    min_scaled.operation = "MULTIPLY"
    min_scaled.inputs[1].default_value = 0.35
    nt.links.new(min_or.outputs["Value"], min_scaled.inputs[0])

    grid_max = nt.nodes.new("ShaderNodeMath")
    grid_max.operation = "MAXIMUM"
    nt.links.new(maj_or.outputs["Value"], grid_max.inputs[0])
    nt.links.new(min_scaled.outputs["Value"], grid_max.inputs[1])

    grid_faded = nt.nodes.new("ShaderNodeMath")
    grid_faded.operation = "MULTIPLY"
    nt.links.new(grid_max.outputs["Value"], grid_faded.inputs[0])
    nt.links.new(fade.outputs["Result"], grid_faded.inputs[1])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (0.0055, 0.0066, 0.0095, 1.0)
    mix_col.inputs["B"].default_value = (0.032, 0.048, 0.068, 1.0)
    nt.links.new(grid_faded.outputs["Value"], mix_col.inputs["Factor"])

    bsdf.inputs["Roughness"].default_value = 0.85
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _write_simple_amoled_png(filepath):
    """Generate a crisp pure-#000000 600x450 OwO avatar face PNG for Terminal V3 AMOLED."""
    w, h = 600, 450
    buf = bytearray(w * h * 3)

    def blend(x, y, col, alpha):
        if 0 <= x < w and 0 <= y < h and alpha > 0.0:
            i = (y * w + x) * 3
            a = min(1.0, alpha)
            buf[i] = min(255, int(buf[i] * (1.0 - a) + col[0] * a))
            buf[i + 1] = min(255, int(buf[i + 1] * (1.0 - a) + col[1] * a))
            buf[i + 2] = min(255, int(buf[i + 2] * (1.0 - a) + col[2] * a))

    def draw_rounded_eye(cx, cy, rx, ry, col):
        for y in range(max(0, int(cy - ry - 18)), min(h, int(cy + ry + 18))):
            for x in range(max(0, int(cx - rx - 18)), min(w, int(cx + rx + 18))):
                nx = (x - cx) / rx
                ny = (y - cy) / ry
                d = math.hypot(nx, ny)
                if d <= 1.0:
                    blend(x, y, col, 1.0)
                elif d < 1.38:
                    g = math.exp(-(((d - 1.0) / 0.16) ** 2)) * 0.45
                    blend(x, y, col, g)

    cyan = (48, 245, 224)
    amber = (255, 168, 42)
    draw_rounded_eye(195, 195, 48, 66, cyan)
    draw_rounded_eye(405, 195, 48, 66, cyan)

    for deg in range(20, 160):
        rad = math.radians(deg)
        for mx_off in (-34, +34):
            mx = 300 + mx_off + 34 * math.cos(rad)
            my = 278 + 22 * math.sin(rad)
            for dy in range(-5, 6):
                for dx in range(-5, 6):
                    if dx * dx + dy * dy <= 20:
                        blend(int(mx + dx), int(my + dy), amber, 0.92)

    for y in range(32, 46):
        for x in range(180, 420):
            blend(x, y, cyan if x < 300 else amber, 0.65)

    def chunk(ctype, data):
        c = ctype + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw.extend(buf[y * stride:(y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
    target = Path(filepath)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(png)


def _make_amoled_material(tex_path, name="AMOLED_Active_V3"):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    target = Path(tex_path)
    if not target.is_file():
        _write_simple_amoled_png(target)
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(target), check_existing=True)
    img.colorspace_settings.name = "sRGB"
    tex.image = img
    tex.interpolation = "Cubic"

    bsdf.inputs["Base Color"].default_value = (0.0005, 0.0005, 0.0008, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["IOR"].default_value = 1.52
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.018
    bsdf.inputs["Emission Strength"].default_value = 3.2
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_studio_materials(amoled_tex_path=None):
    """Build and return the complete dictionary of calibrated Cycles Metal PBR materials."""
    if amoled_tex_path is None:
        amoled_tex_path = get_owo_temp_dir("assets") / "amoled_v3_600x450.png"
    return {
        "al_black": _make_anodized_aluminum_black(),
        "brass": _make_satin_brass(),
        "diffuser": _make_rgb_diffuser("Polycarbonate_Diffuser_Rim", emission_strength=2.2),
        "diffuser_glow": _make_rgb_diffuser("Polycarbonate_Diffuser_Rim_Glow", emission_strength=3.8),
        "silicone": _make_principled(
            "Silicone_Desk_Foot", (0.009, 0.010, 0.012), roughness=0.90, specular=0.18,
            bump_scale=1800.0, bump_str=0.020,
        ),
        "poron": _make_principled(
            "Poron_Plate_Foam", (0.016, 0.018, 0.022), roughness=0.95, specular=0.10,
            bump_scale=4200.0, bump_str=0.10,
        ),
        "pbt": _make_principled(
            "PBT_Keycap_MatteBlack", (0.007, 0.008, 0.010), roughness=0.56, specular=0.28,
            bump_scale=2400.0, bump_str=0.032,
        ),
        "fr4_black": _make_principled(
            "FR4_Switch_Plate_MatteBlack", (0.012, 0.014, 0.018), metallic=0.04, roughness=0.48,
            specular=0.32, bump_scale=2400.0, bump_str=0.016,
        ),
        "cherry_bottom": _make_principled(
            "Cherry_MX2A_Bottom_Nylon", (0.018, 0.020, 0.024), roughness=0.44, specular=0.35,
        ),
        "cherry_clear_top": _make_principled(
            "Cherry_MX2A_Clear_Top", (0.86, 0.90, 0.94), roughness=0.10, specular=0.65,
            transmission=0.84, ior=1.54, coat=0.42, coat_rough=0.05,
        ),
        "cherry_stem": _make_principled(
            "Cherry_MX2A_Tactile_Stem", (0.42, 0.22, 0.10), roughness=0.28, specular=0.48,
            coat=0.20, coat_rough=0.14,
        ),
        "pcb_black": _make_principled(
            "PCB_MatteBlack_ENIG", (0.016, 0.020, 0.026), metallic=0.04, roughness=0.42,
            specular=0.36, coat=0.12, coat_rough=0.24, bump_scale=2600.0, bump_str=0.010,
        ),
        "pcb_silk": _make_principled(
            "PCB_White_Silkscreen", (0.78, 0.82, 0.80), roughness=0.52,
        ),
        "ic_epoxy": _make_principled(
            "IC_Black_Epoxy", (0.010, 0.011, 0.014), roughness=0.34, specular=0.44,
            coat=0.12, coat_rough=0.24,
        ),
        "ic_power": _make_principled(
            "IC_TI_Charcoal", (0.026, 0.032, 0.042), metallic=0.06, roughness=0.32,
        ),
        "rf_shield": _make_principled(
            "Metal_RF_Shield_Silver", (0.76, 0.79, 0.83), metallic=1.0, roughness=0.22,
        ),
        "gold": _make_principled(
            "Gold_ENIG_Plating", (0.98, 0.74, 0.20), metallic=1.0, roughness=0.16,
        ),
        "nickel": _make_principled(
            "Magnet_N52_Nickel", (0.80, 0.83, 0.88), metallic=1.0, roughness=0.18,
        ),
        "steel": _make_principled(
            "Stainless_Steel_Brushed", (0.70, 0.73, 0.78), metallic=1.0, roughness=0.24,
        ),
        "steel_keeper": _make_principled(
            "Steel_Keeper_1018_Nickel", (0.58, 0.62, 0.68), metallic=1.0, roughness=0.28,
        ),
        "mlcc_tan": _make_principled(
            "MLCC_Ceramic_Tan", (0.52, 0.34, 0.16), roughness=0.30,
        ),
        "resistor_body": _make_principled(
            "Resistor_0603_Body", (0.025, 0.030, 0.045), roughness=0.34,
        ),
        "kailh_socket": _make_principled(
            "Kailh_Socket_Housing", (0.012, 0.014, 0.018), roughness=0.36,
        ),
        "insulator": _make_principled(
            "PEEK_Black_Insulator", (0.016, 0.018, 0.022), roughness=0.54,
        ),
        "led_ceramic": _make_principled(
            "SK6812_Ceramic_Body", (0.86, 0.88, 0.90), roughness=0.30,
        ),
        "led_cyan": _make_principled(
            "LED_Emit_Cyan", (0.02, 0.92, 0.86), roughness=0.20,
            emission_col=(0.04, 0.96, 0.90), emission_str=12.0,
        ),
        "led_amber": _make_principled(
            "LED_Emit_Amber", (1.00, 0.54, 0.08), roughness=0.20,
            emission_col=(1.00, 0.54, 0.06), emission_str=12.0,
        ),
        "speaker_abs": _make_principled(
            "Speaker_CES693118_ABS", (0.020, 0.022, 0.026), roughness=0.42, specular=0.38,
        ),
        "glass": _make_principled(
            "AMOLED_CoverGlass", (0.0012, 0.0015, 0.0022), roughness=0.025,
            specular=0.50, coat=0.88, coat_rough=0.014,
        ),
        "amoled": _make_amoled_material(amoled_tex_path),
        "guide_brass": _make_principled(
            "GuideRod_Brass", (0.92, 0.68, 0.28), metallic=0.4, roughness=0.3,
            emission_col=(0.95, 0.68, 0.26), emission_str=1.2,
        ),
        "guide_cyan": _make_principled(
            "GuideRod_Cyan", (0.05, 0.92, 0.88), roughness=0.2,
            emission_col=(0.06, 0.95, 0.90), emission_str=2.6,
        ),
        "studio_floor": _make_studio_floor_mat(),
    }
