"""Individual named mechanical, optical, acoustic, dock, plinth, and fastener components.

Every single mechanical BOM part for OwO Terminal S1-Audio (V3) (78.0 x 67.0 x 50.0 mm,
ADR-0011) is built as its own atomic, selectable, explodable Blender mesh object inside
its target collection — with automatic FusionImportBridge override lookup before
procedural fallback.
"""

import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from datums import (
    BRASS_BALLAST_TOP_Z_MM,
    BRASS_POGO_POCKET_FLOOR_Z_MM,
    BRASS_RF_POCKET_FLOOR_Z_MM,
    CNC_CHAMFER_MM,
    CORNER_RADIUS_MM,
    DIFFUSER_INSET_MM,
    DISPLAY_ACTIVE_HEIGHT_MM,
    DISPLAY_ACTIVE_WIDTH_MM,
    DISPLAY_CENTER_Y_MM,
    DISPLAY_CENTER_Z_MM,
    DISPLAY_COVER_GLASS_HEIGHT_MM,
    DISPLAY_COVER_GLASS_THICKNESS_MM,
    DISPLAY_COVER_GLASS_WIDTH_MM,
    DISPLAY_INNER_CRADLE_DEPTH_MM,
    DISPLAY_INNER_CRADLE_HEIGHT_MM,
    DISPLAY_INNER_CRADLE_WIDTH_MM,
    DISPLAY_OUTER_POCKET_DEPTH_MM,
    DISPLAY_OUTER_POCKET_HEIGHT_MM,
    DISPLAY_OUTER_POCKET_WIDTH_MM,
    DISPLAY_PANEL_HEIGHT_MM,
    DISPLAY_PANEL_THICKNESS_MM,
    DISPLAY_PANEL_WIDTH_MM,
    DISPLAY_PORON_THICKNESS_MM,
    DISPLAY_RAMP_ANGLE_RAD,
    DISPLAY_RAMP_RISE_MM,
    DISPLAY_RAMP_RUN_MM,
    DISPLAY_RAMP_SLOPE_LEN_MM,
    DISPLAY_VHB_THICKNESS_MM,
    FLANK_RIB_DEPTH_MM,
    FLANK_RIB_HEIGHT_MM,
    FLANK_RIB_Z_LEVELS_MM,
    FOOT_PAD_THICKNESS_MM,
    FRONT_DOCK_WALL_HEIGHT_MM,
    MAGNET_DIAMETER_MM,
    MAGNET_FRONT_SKIN_MM,
    MAGNET_THICKNESS_MM,
    MAGNET_X_OFFSET_MM,
    MAGNET_Z_CENTER_MM,
    MM,
    PACKAGE_DIMS_MM,
    PCB_SCREW_COORDS_XY_MM,
    PCB_Z_BOTTOM_MM,
    PCB_Z_TOP_MM,
    RAMP_NORMAL,
    RAMP_TANGENT,
    REAR_GRILLE_HEX_PITCH_MM,
    REAR_GRILLE_HOLE_DIAMETER_MM,
    REAR_GRILLE_LOCAL_WEB_MM,
    REAR_GRILLE_X_SPAN_MM,
    REAR_GRILLE_Z_SPAN_MM,
    REAR_USBC_X_OFFSETS_MM,
    SHELL_WALL_THICKNESS_MM,
    SPEAKER_DEPTH_MM,
    SPEAKER_GASKET_THICKNESS_MM,
    SPEAKER_HEIGHT_MM,
    SPEAKER_WIDTH_MM,
    SPEAKER_Z_BOTTOM_MM,
    TERMINAL_CENTER_Y_MM,
    TERMINAL_DEPTH_MM,
    TERMINAL_HEIGHT_MM,
    TERMINAL_WIDTH_MM,
    Z_BRASS_BOTTOM_MM,
    Z_BRASS_TOP_MM,
    Z_DIFFUSER_BOTTOM_MM,
    Z_DIFFUSER_TOP_MM,
    Z_FOOT_BOTTOM_MM,
    Z_POGO_MM,
    Z_USBC_MM,
)
from materials_and_primitives import (
    CompositeMeshBuilder,
    apply_boolean,
    finalize_cad_shading,
    make_box,
    make_chamfered_slab,
    make_cylinder,
    make_extruded_yz_profile,
    make_stadium_prism,
    recenter_object_origin,
)


def _register_component(
    name,
    collection,
    bom_mpn,
    category,
    bridge,
    fallback_material,
    builder_fn,
    registry,
    manifest_entries,
    expected_location_mm=None,
):
    """Try Fusion override first; otherwise build procedural geometry and log manifest entry."""
    imported_obj, import_meta = bridge.try_import_component(
        component_name=name,
        target_collection=collection,
        fallback_material=fallback_material,
        expected_location_mm=expected_location_mm,
    )
    if imported_obj is not None:
        obj = imported_obj
        source_meta = import_meta
    else:
        obj = builder_fn()
        source_meta = {
            "geometry_source": "procedural",
            "source_file": None,
            "polygon_count": len(obj.data.polygons),
        }

    registry[name] = obj
    manifest_entries.append(
        {
            "name": name,
            "collection": collection.name,
            "mpn": bom_mpn,
            "category": category,
            **source_meta,
        }
    )
    return obj


def _build_top_shell(mats, coll):
    """CNC matte-black 6061-T6 aluminum V3 shell (78.0 x 67.0 x 50.0 mm, Z = 6.7..50.0)."""
    w = TERMINAL_WIDTH_MM
    d = TERMINAL_DEPTH_MM
    h = TERMINAL_HEIGHT_MM
    cy = TERMINAL_CENTER_Y_MM

    shell = make_chamfered_slab(
        "CNC_Aluminum_Top_Shell",
        width=w,
        depth=d,
        z0=Z_DIFFUSER_TOP_MM,
        z1=h,
        radius=CORNER_RADIUS_MM,
        chamfer_bot=0.32,
        chamfer_top=CNC_CHAMFER_MM,
        center_y=cy,
        mat=mats["al_black"],
        coll=coll,
    )

    # Intersect with exact 35.0 deg wedge silhouette + 0.40 mm crease chamfers
    ch_s = 0.40
    yz_profile = (
        (-2.0, Z_DIFFUSER_TOP_MM - 0.5),
        (d + 2.0, Z_DIFFUSER_TOP_MM - 0.5),
        (d + 2.0, h + 1.0),
        (DISPLAY_RAMP_RUN_MM + ch_s, h),
        (
            DISPLAY_RAMP_RUN_MM - ch_s * math.cos(DISPLAY_RAMP_ANGLE_RAD),
            h - ch_s * math.sin(DISPLAY_RAMP_ANGLE_RAD),
        ),
        (
            ch_s * math.cos(DISPLAY_RAMP_ANGLE_RAD),
            FRONT_DOCK_WALL_HEIGHT_MM + ch_s * math.sin(DISPLAY_RAMP_ANGLE_RAD),
        ),
        (0.0, FRONT_DOCK_WALL_HEIGHT_MM - 0.30),
        (-2.0, FRONT_DOCK_WALL_HEIGHT_MM - 0.30),
    )
    apply_boolean(
        shell,
        make_extruded_yz_profile("Tmp_ShellProfile", yz_profile, -(w * 0.5 + 2.0), +(w * 0.5 + 2.0), coll=coll),
        "INTERSECT",
    )

    # Hollow 3-axis CNC internal cavity (2.50 mm walls -> 73.0 x 62.0 mm bay, ceiling Z = 47.5 mm)
    t_slope_z = SHELL_WALL_THICKNESS_MM / math.cos(DISPLAY_RAMP_ANGLE_RAD)
    y_knee_in = ((h - SHELL_WALL_THICKNESS_MM) - (FRONT_DOCK_WALL_HEIGHT_MM - t_slope_z)) / math.tan(
        DISPLAY_RAMP_ANGLE_RAD
    )
    yz_cavity = (
        (SHELL_WALL_THICKNESS_MM, Z_DIFFUSER_TOP_MM - 1.5),
        (d - SHELL_WALL_THICKNESS_MM, Z_DIFFUSER_TOP_MM - 1.5),
        (d - SHELL_WALL_THICKNESS_MM, h - SHELL_WALL_THICKNESS_MM),
        (y_knee_in, h - SHELL_WALL_THICKNESS_MM),
        (
            SHELL_WALL_THICKNESS_MM,
            FRONT_DOCK_WALL_HEIGHT_MM - t_slope_z + SHELL_WALL_THICKNESS_MM * math.tan(DISPLAY_RAMP_ANGLE_RAD),
        ),
    )
    apply_boolean(
        shell,
        make_extruded_yz_profile(
            "Tmp_ShellCavity",
            yz_cavity,
            -(w * 0.5 - SHELL_WALL_THICKNESS_MM),
            +(w * 0.5 - SHELL_WALL_THICKNESS_MM),
            coll=coll,
        ),
        "DIFFERENCE",
    )

    # 0.50 mm 45-deg hairline CNC side chamfers along +/-X edges of the 35.0 deg ramp
    slope_mid_y = DISPLAY_RAMP_RUN_MM * 0.5
    slope_mid_z = FRONT_DOCK_WALL_HEIGHT_MM + DISPLAY_RAMP_RISE_MM * 0.5
    bar_w = 4.0
    shift_out = (bar_w * 0.5 * math.sqrt(2.0)) - (CNC_CHAMFER_MM / math.sqrt(2.0))
    for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
        edge_mid = Vector((side_sign * w * 0.5, slope_mid_y, slope_mid_z))
        diag_dir = (Vector((side_sign, 0.0, 0.0)) + RAMP_NORMAL).normalized()
        bp = edge_mid + diag_dir * shift_out
        rot_m = (
            Euler((DISPLAY_RAMP_ANGLE_RAD, 0.0, 0.0), "XYZ").to_matrix()
            @ Euler((0.0, side_sign * math.radians(45.0), 0.0), "XYZ").to_matrix()
        )
        apply_boolean(
            shell,
            make_box(
                f"Tmp_RampChamfer_{tag}",
                (bar_w, DISPLAY_RAMP_SLOPE_LEN_MM + 3.0, bar_w),
                (bp.x, bp.y, bp.z),
                rot_euler=rot_m.to_euler("XYZ"),
                coll=coll,
            ),
            "DIFFERENCE",
        )

    # 6x machined horizontal CNC flank ribs on +/-X flanks
    y_back_lim = d - 5.0
    for idx, rz in enumerate(FLANK_RIB_Z_LEVELS_MM):
        y_front_lim = (
            5.5
            if rz <= 19.2
            else (((rz + 0.9) - FRONT_DOCK_WALL_HEIGHT_MM) / math.tan(DISPLAY_RAMP_ANGLE_RAD) + 4.6)
        )
        rib_len = y_back_lim - y_front_lim
        if rib_len < 12.0:
            continue
        rib_cy = 0.5 * (y_front_lim + y_back_lim)
        for side_sign, tag in ((-1.0, "L"), (+1.0, "R")):
            apply_boolean(
                shell,
                make_stadium_prism(
                    f"Tmp_FlankRib_{tag}_{idx}",
                    rib_len,
                    FLANK_RIB_HEIGHT_MM,
                    FLANK_RIB_DEPTH_MM * 2.0,
                    axis="X",
                    loc_xyz=(side_sign * w * 0.5, rib_cy, rz),
                    bevel=0.14,
                    coll=coll,
                ),
                "DIFFERENCE",
            )

    # Front dock wall: 1.00 mm alignment recess, centered pogo slot (Z=11.44), blind captive magnet U-channels
    apply_boolean(
        shell,
        make_box("Tmp_DockStep", (73.0, 2.0, 9.8), (0.0, 0.0, 14.4), bevel=0.18, bevel_segs=1, coll=coll),
        "DIFFERENCE",
    )
    apply_boolean(
        shell,
        make_box("Tmp_PogoSlot", (11.6, 6.0, 4.4), (0.0, 1.5, Z_POGO_MM), bevel=0.20, bevel_segs=1, coll=coll),
        "DIFFERENCE",
    )
    for tag, sx in (("L", -MAGNET_X_OFFSET_MM), ("R", +MAGNET_X_OFFSET_MM)):
        apply_boolean(
            shell,
            make_box(
                f"Tmp_MagChannel_{tag}",
                (8.2, 3.15, 11.5),
                (sx, 1.0 + MAGNET_FRONT_SKIN_MM + 1.575, MAGNET_Z_CENTER_MM - 1.5),
                coll=coll,
            ),
            "DIFFERENCE",
        )

    # Rear wall: 2x recessed GCT USB4105 stadium cutouts at X = +/-14.0, Z = 10.50 mm
    usbc_d = PACKAGE_DIMS_MM["GCT_USB4105_GF_A"]
    for tag, sx in zip(("Host", "Port1"), REAR_USBC_X_OFFSETS_MM):
        apply_boolean(
            shell,
            make_stadium_prism(
                f"Tmp_RearUSBC_{tag}",
                usbc_d["cutout_w"],
                usbc_d["cutout_h"],
                6.0,
                axis="Y",
                loc_xyz=(sx, d - 1.2, Z_USBC_MM),
                coll=coll,
            ),
            "DIFFERENCE",
        )

    # Rear speaker local web pocket (thins inner rear wall from 2.50 -> 1.50 mm behind micro-dot grille)
    grille_w = REAR_GRILLE_X_SPAN_MM[1] - REAR_GRILLE_X_SPAN_MM[0]
    grille_h = REAR_GRILLE_Z_SPAN_MM[1] - REAR_GRILLE_Z_SPAN_MM[0]
    grille_cz = 0.5 * (REAR_GRILLE_Z_SPAN_MM[0] + REAR_GRILLE_Z_SPAN_MM[1])
    web_cut_depth = SHELL_WALL_THICKNESS_MM - REAR_GRILLE_LOCAL_WEB_MM
    apply_boolean(
        shell,
        make_box(
            "Tmp_RearGrilleLocalPocket",
            (grille_w + 4.0, web_cut_depth + 0.4, grille_h + 4.0),
            (0.0, d - SHELL_WALL_THICKNESS_MM + web_cut_depth * 0.5 - 0.2, grille_cz),
            coll=coll,
        ),
        "DIFFERENCE",
    )

    # Rear CNC micro-dot speaker grille: X in [-24, +24], Z in [18.5, 38.5], Ø1.5 mm hex pitch 2.2 mm
    bm_grille = bmesh.new()
    pitch_x = REAR_GRILLE_HEX_PITCH_MM
    pitch_z = REAR_GRILLE_HEX_PITCH_MM * math.sin(math.radians(60.0))
    radius_m = (REAR_GRILLE_HOLE_DIAMETER_MM * 0.5) * MM
    rot_y = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4()

    row_idx = 0
    z_cursor = REAR_GRILLE_Z_SPAN_MM[0] + REAR_GRILLE_HOLE_DIAMETER_MM * 0.5
    z_limit = REAR_GRILLE_Z_SPAN_MM[1] - REAR_GRILLE_HOLE_DIAMETER_MM * 0.5
    while z_cursor <= z_limit + 1e-6:
        row_offset = (pitch_x * 0.5) if (row_idx % 2 == 1) else 0.0
        x_cursor = REAR_GRILLE_X_SPAN_MM[0] + REAR_GRILLE_HOLE_DIAMETER_MM * 0.5 + row_offset
        x_limit = REAR_GRILLE_X_SPAN_MM[1] - REAR_GRILLE_HOLE_DIAMETER_MM * 0.5
        while x_cursor <= x_limit + 1e-6:
            ret = bmesh.ops.create_cone(
                bm_grille,
                cap_ends=True,
                cap_tris=False,
                segments=10,
                radius1=radius_m,
                radius2=radius_m,
                depth=4.0 * MM,
            )
            m_tr = Matrix.Translation((x_cursor * MM, (d - 0.8) * MM, z_cursor * MM))
            bmesh.ops.transform(bm_grille, matrix=m_tr @ rot_y, verts=ret["verts"])
            x_cursor += pitch_x
        z_cursor += pitch_z
        row_idx += 1

    bmesh.ops.recalc_face_normals(bm_grille, faces=bm_grille.faces)
    grille_mesh = bpy.data.meshes.new("Tmp_RearMicroDotGrille")
    bm_grille.to_mesh(grille_mesh)
    bm_grille.free()
    grille_obj = bpy.data.objects.new("Tmp_RearMicroDotGrille", grille_mesh)
    coll.objects.link(grille_obj)
    apply_boolean(shell, grille_obj, "DIFFERENCE")

    # Path B two-tier stepped CNC AMOLED pocket on 35.0 deg ramp + static FPC slot
    disp_c = Vector((0.0, DISPLAY_CENTER_Y_MM, DISPLAY_CENTER_Z_MM))
    disp_rot = Euler((DISPLAY_RAMP_ANGLE_RAD, 0.0, 0.0), "XYZ")
    # Tier 1: outer cover-glass ledge (54.16 x 41.32 mm, 0.83 mm deep)
    tier1_c = disp_c - RAMP_NORMAL * (DISPLAY_OUTER_POCKET_DEPTH_MM * 0.5 - 0.25)
    apply_boolean(
        shell,
        make_box(
            "Tmp_DisplayPocketTier1",
            (DISPLAY_OUTER_POCKET_WIDTH_MM, DISPLAY_OUTER_POCKET_HEIGHT_MM, DISPLAY_OUTER_POCKET_DEPTH_MM + 0.5),
            (tier1_c.x, tier1_c.y, tier1_c.z),
            rot_euler=disp_rot,
            bevel=0.14,
            bevel_segs=1,
            coll=coll,
        ),
        "DIFFERENCE",
    )
    # Tier 2: inner AMOLED cradle (51.96 x 39.12 mm, 2.10 mm deep)
    tier2_c = disp_c - RAMP_NORMAL * (DISPLAY_INNER_CRADLE_DEPTH_MM * 0.5)
    apply_boolean(
        shell,
        make_box(
            "Tmp_DisplayPocketTier2",
            (DISPLAY_INNER_CRADLE_WIDTH_MM, DISPLAY_INNER_CRADLE_HEIGHT_MM, DISPLAY_INNER_CRADLE_DEPTH_MM),
            (tier2_c.x, tier2_c.y, tier2_c.z),
            rot_euler=disp_rot,
            coll=coll,
        ),
        "DIFFERENCE",
    )
    # Static 45-pin FPC pass-through slot
    fpc_c = disp_c - RAMP_NORMAL * 2.5 - RAMP_TANGENT * 14.2
    apply_boolean(
        shell,
        make_box(
            "Tmp_DisplayFPCSlot",
            (18.5, 4.8, 7.5),
            (fpc_c.x, fpc_c.y, fpc_c.z),
            rot_euler=disp_rot,
            coll=coll,
        ),
        "DIFFERENCE",
    )

    finalize_cad_shading(shell, 24.0)
    return recenter_object_origin(shell)


def _build_cover_glass(mats, coll):
    """Path B flush optical cover glass (53.56 x 40.72 x 0.55 mm) + active 600x450 OLED quad."""
    disp_c = Vector((0.0, DISPLAY_CENTER_Y_MM, DISPLAY_CENTER_Z_MM))
    disp_rot = Euler((DISPLAY_RAMP_ANGLE_RAD, 0.0, 0.0), "XYZ")
    glass_pos = disp_c - RAMP_NORMAL * (DISPLAY_COVER_GLASS_THICKNESS_MM * 0.5)

    builder = CompositeMeshBuilder("BOE_B024JMV_AMOLED_Cover_Glass")
    builder.add_box(
        (DISPLAY_COVER_GLASS_WIDTH_MM, DISPLAY_COVER_GLASS_HEIGHT_MM, DISPLAY_COVER_GLASS_THICKNESS_MM),
        (0.0, 0.0, 0.0),
        mats["glass"],
        bevel=0.06,
    )
    builder.add_uv_quad(
        DISPLAY_ACTIVE_WIDTH_MM,
        DISPLAY_ACTIVE_HEIGHT_MM,
        (0.0, 0.0, DISPLAY_COVER_GLASS_THICKNESS_MM * 0.5 + 0.03),
        mats["amoled"],
    )
    return builder.build(coll, loc_xyz=(glass_pos.x, glass_pos.y, glass_pos.z), rot_euler=disp_rot)


def _build_vhb_gasket(mats, coll):
    """Hollow 3M 4905/5915 perimeter VHB display gasket (0.25 mm)."""
    disp_c = Vector((0.0, DISPLAY_CENTER_Y_MM, DISPLAY_CENTER_Z_MM))
    disp_rot = Euler((DISPLAY_RAMP_ANGLE_RAD, 0.0, 0.0), "XYZ")
    pos = disp_c - RAMP_NORMAL * (DISPLAY_COVER_GLASS_THICKNESS_MM + DISPLAY_VHB_THICKNESS_MM * 0.5)

    gasket = make_box(
        "AMOLED_VHB_Perimeter_Gasket",
        (DISPLAY_COVER_GLASS_WIDTH_MM, DISPLAY_COVER_GLASS_HEIGHT_MM, DISPLAY_VHB_THICKNESS_MM),
        (pos.x, pos.y, pos.z),
        rot_euler=disp_rot,
        mat=mats["vhb_gasket"],
        coll=coll,
    )
    apply_boolean(
        gasket,
        make_box(
            "Tmp_VHBHole",
            (DISPLAY_ACTIVE_WIDTH_MM - 0.8, DISPLAY_ACTIVE_HEIGHT_MM - 0.8, 2.0),
            (pos.x, pos.y, pos.z),
            rot_euler=disp_rot,
            coll=coll,
        ),
        "DIFFERENCE",
    )
    finalize_cad_shading(gasket, 26.0)
    return recenter_object_origin(gasket)


def _build_bare_amoled_panel(mats, coll):
    """Bare 2.41 inch BOE B024JMV-N50-6DP0 / AB-J240-A800R AMOLED module + driver COF."""
    disp_c = Vector((0.0, DISPLAY_CENTER_Y_MM, DISPLAY_CENTER_Z_MM))
    disp_rot = Euler((DISPLAY_RAMP_ANGLE_RAD, 0.0, 0.0), "XYZ")
    depth_offset = (
        DISPLAY_COVER_GLASS_THICKNESS_MM + DISPLAY_VHB_THICKNESS_MM + DISPLAY_PANEL_THICKNESS_MM * 0.5
    )
    pos = disp_c - RAMP_NORMAL * depth_offset

    builder = CompositeMeshBuilder("BOE_B024JMV_AMOLED_Panel_Module")
    builder.add_box(
        (DISPLAY_PANEL_WIDTH_MM, DISPLAY_PANEL_HEIGHT_MM, DISPLAY_PANEL_THICKNESS_MM),
        (0.0, 0.0, 0.0),
        mats["bare_amoled"],
        bevel=0.05,
    )
    builder.add_box(
        (22.0, 2.6, 0.22),
        (0.0, -(DISPLAY_PANEL_HEIGHT_MM * 0.5 - 2.4), DISPLAY_PANEL_THICKNESS_MM * 0.5 + 0.11),
        mats["rf_shield"],
    )
    return builder.build(coll, loc_xyz=(pos.x, pos.y, pos.z), rot_euler=disp_rot)


def _build_poron_display_cushion(mats, coll):
    """Path B 0.45 mm compressible Poron backing cushion decoupling panel tolerance."""
    disp_c = Vector((0.0, DISPLAY_CENTER_Y_MM, DISPLAY_CENTER_Z_MM))
    disp_rot = Euler((DISPLAY_RAMP_ANGLE_RAD, 0.0, 0.0), "XYZ")
    depth_offset = (
        DISPLAY_COVER_GLASS_THICKNESS_MM
        + DISPLAY_VHB_THICKNESS_MM
        + DISPLAY_PANEL_THICKNESS_MM
        + DISPLAY_PORON_THICKNESS_MM * 0.5
    )
    pos = disp_c - RAMP_NORMAL * depth_offset
    cushion = make_box(
        "AMOLED_Poron_Backing_Cushion",
        (DISPLAY_PANEL_WIDTH_MM - 0.6, DISPLAY_PANEL_HEIGHT_MM - 0.6, DISPLAY_PORON_THICKNESS_MM),
        (pos.x, pos.y, pos.z),
        rot_euler=disp_rot,
        bevel=0.04,
        mat=mats["poron"],
        coll=coll,
    )
    return recenter_object_origin(cushion)


def _build_fpc_flex_tail(mats, coll):
    """Curved 45-pin copper Kapton FPC flex tail with gold contact fingers."""
    disp_c = Vector((0.0, DISPLAY_CENTER_Y_MM, DISPLAY_CENTER_Z_MM))
    panel_offset = (
        DISPLAY_COVER_GLASS_THICKNESS_MM + DISPLAY_VHB_THICKNESS_MM + DISPLAY_PANEL_THICKNESS_MM * 0.5
    )
    bare_pos = disp_c - RAMP_NORMAL * panel_offset
    fpc_start = bare_pos - RAMP_TANGENT * (DISPLAY_PANEL_HEIGHT_MM * 0.5 - 1.8) - RAMP_NORMAL * 0.48
    fpc_end = Vector((0.5, 21.8, PCB_Z_TOP_MM + 0.55))
    ctrl_1 = fpc_start - RAMP_NORMAL * 4.0 + Vector((0.0, 2.5, -2.5))
    ctrl_2 = Vector((0.5, 16.5, PCB_Z_TOP_MM + 4.5))

    path_pts = []
    for idx in range(15):
        t = idx / 14.0
        mt = 1.0 - t
        pt = (
            (mt**3) * fpc_start
            + 3.0 * (mt**2) * t * ctrl_1
            + 3.0 * mt * (t**2) * ctrl_2
            + (t**3) * fpc_end
        )
        path_pts.append(pt)

    bm = bmesh.new()
    fw = 15.0 * MM
    ft = 0.24 * MM
    rings = []
    for idx, pt in enumerate(path_pts):
        tang = (
            (path_pts[idx + 1] - pt).normalized()
            if idx < len(path_pts) - 1
            else (pt - path_pts[idx - 1]).normalized()
        )
        nrm = tang.cross(Vector((1.0, 0.0, 0.0))).normalized()
        c = pt * MM
        rings.append(
            (
                bm.verts.new(c + Vector((-fw * 0.5, 0.0, 0.0)) - nrm * (ft * 0.5)),
                bm.verts.new(c + Vector((+fw * 0.5, 0.0, 0.0)) - nrm * (ft * 0.5)),
                bm.verts.new(c + Vector((+fw * 0.5, 0.0, 0.0)) + nrm * (ft * 0.5)),
                bm.verts.new(c + Vector((-fw * 0.5, 0.0, 0.0)) + nrm * (ft * 0.5)),
            )
        )
    for idx in range(len(rings) - 1):
        r0, r1 = rings[idx], rings[idx + 1]
        for j in range(4):
            nj = (j + 1) % 4
            face = bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
            face.material_index = 1 if idx >= len(rings) - 3 else 0
    bm.faces.new(list(reversed(rings[0]))).material_index = 0
    bm.faces.new(rings[-1]).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("AMOLED_45Pin_FPC_Flex_Tail")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("AMOLED_45Pin_FPC_Flex_Tail", mesh)
    obj.data.materials.append(mats["kapton_fpc"])
    obj.data.materials.append(mats["gold"])
    coll.objects.link(obj)
    finalize_cad_shading(obj, 38.0)
    return recenter_object_origin(obj)


def _build_rear_speaker(mats, coll):
    """Factory-sealed Same Sky CES-693118-34L200 (69.6 x 31.0 x 17.9 mm) with flange ears."""
    y_rear_in = TERMINAL_DEPTH_MM - SHELL_WALL_THICKNESS_MM  # 64.50 mm
    y_gasket_front = y_rear_in - SPEAKER_GASKET_THICKNESS_MM  # 63.50 mm
    y_body_center = y_gasket_front - SPEAKER_DEPTH_MM * 0.5  # 54.55 mm
    z_center = SPEAKER_Z_BOTTOM_MM + SPEAKER_HEIGHT_MM * 0.5  # 30.00 mm

    main_w = SPEAKER_WIDTH_MM - 8.6  # 61.0 mm main acoustic box + 2x 4.3 mm flanged mounting ears = 69.6 mm
    spk = make_box(
        "Same_Sky_CES_693118_Rear_Speaker_Module",
        (main_w, SPEAKER_DEPTH_MM, SPEAKER_HEIGHT_MM),
        (0.0, y_body_center, z_center),
        bevel=0.55,
        mat=mats["speaker_abs"],
        coll=coll,
    )
    for tag, sgn in (("L", -1.0), ("R", +1.0)):
        ear_x = sgn * (SPEAKER_WIDTH_MM * 0.5 - 2.4)
        ear_y = y_gasket_front - 1.5
        apply_boolean(
            spk,
            make_box(f"Tmp_SpkEar_{tag}", (4.8, 3.0, 12.0), (ear_x, ear_y, z_center), coll=coll),
            "UNION",
        )
        apply_boolean(
            spk,
            make_cylinder(f"Tmp_SpkEarHole_{tag}", 2.6, 5.0, axis="Y", loc_xyz=(ear_x, ear_y, z_center), segs=14, coll=coll),
            "DIFFERENCE",
        )
    # Recessed acoustic port detail on rear-firing face
    apply_boolean(
        spk,
        make_box(
            "Tmp_SpkAcousticPort",
            (42.0, 0.8, 16.0),
            (0.0, y_gasket_front - 0.1, z_center),
            coll=coll,
        ),
        "DIFFERENCE",
    )
    finalize_cad_shading(spk, 28.0)
    return recenter_object_origin(spk)


def _build_speaker_gasket(mats, coll):
    """1.0 mm die-cut closed-cell Poron/EPDM perimeter acoustic gasket."""
    y_rear_in = TERMINAL_DEPTH_MM - SHELL_WALL_THICKNESS_MM  # 64.50 mm
    y_center = y_rear_in - SPEAKER_GASKET_THICKNESS_MM * 0.5  # 64.00 mm
    z_center = SPEAKER_Z_BOTTOM_MM + SPEAKER_HEIGHT_MM * 0.5  # 30.00 mm

    gasket = make_box(
        "Speaker_Poron_EPDM_Perimeter_Gasket",
        (SPEAKER_WIDTH_MM - 2.0, SPEAKER_GASKET_THICKNESS_MM, SPEAKER_HEIGHT_MM - 2.0),
        (0.0, y_center, z_center),
        bevel=0.10,
        mat=mats["gasket_teal"],
        coll=coll,
    )
    apply_boolean(
        gasket,
        make_box(
            "Tmp_SpkGasketHole",
            (SPEAKER_WIDTH_MM - 10.0, SPEAKER_GASKET_THICKNESS_MM + 2.0, SPEAKER_HEIGHT_MM - 10.0),
            (0.0, y_center, z_center),
            coll=coll,
        ),
        "DIFFERENCE",
    )
    finalize_cad_shading(gasket, 26.0)
    return recenter_object_origin(gasket)


def _build_speaker_wire_harness(mats, coll):
    """JST GHR-02V-S 2-pin plug + red/black 30 AWG wire harness from speaker to JST-GH header."""
    builder = CompositeMeshBuilder("Speaker_JST_GH_Wire_Harness")
    # Plug seated into JST_SM02B_GHS_Speaker_Header at (+26.0, 42.5, Z = 8.9..13.15)
    plug_x, plug_y, plug_z = 26.0, 45.8, PCB_Z_TOP_MM + 2.1
    builder.add_box((4.4, 3.0, 3.2), (plug_x, plug_y, plug_z), mats["jst_white"], bevel=0.08)

    # Twin red/black 30 AWG wire segments routing cleanly up into speaker side exit at (+29.5, 48.0, 18.0)
    for dx, wmat in ((-0.7, mats["wire_red"]), (+0.7, mats["wire_black"])):
        builder.add_cylinder(0.65, 4.2, (plug_x + dx, plug_y + 2.8, plug_z), wmat, axis="Y", segs=10)
        builder.add_cylinder(0.65, 5.2, (plug_x + dx, plug_y + 4.9, plug_z + 2.6), wmat, axis="Z", segs=10)
    return builder.build(coll)


def _build_dock_magnet(name, x_mm, mats, coll):
    """Captive Ø8.0 x 3.0 mm N52 metric disc magnet behind 0.50 mm solid Al front skin."""
    y_center = 1.0 + MAGNET_FRONT_SKIN_MM + MAGNET_THICKNESS_MM * 0.5  # 3.00 mm
    mag = make_cylinder(
        name,
        diameter=MAGNET_DIAMETER_MM,
        length=MAGNET_THICKNESS_MM,
        axis="Y",
        loc_xyz=(x_mm, y_center, MAGNET_Z_CENTER_MM),
        segs=32,
        bevel=0.14,
        mat=mats["nickel"],
        coll=coll,
    )
    return recenter_object_origin(mag)


def _build_steel_keeper(mats, coll):
    """1.00 mm Ni-plated AISI 1018 steel bolted L-flange magnetic flux keeper."""
    width = 46.0
    height = 9.2
    thick = 1.0
    flange_d = 4.5
    notch_w = 14.0
    notch_h = 6.2
    y_front = 1.0 + MAGNET_FRONT_SKIN_MM + MAGNET_THICKNESS_MM + 0.10  # 4.60 mm
    z_bot = MAGNET_Z_CENTER_MM - height * 0.5  # 10.20 mm

    plate = make_box(
        "Dock_1018_Steel_Bolted_L_Flange_Keeper",
        (width, thick, height),
        (0.0, y_front + thick * 0.5, MAGNET_Z_CENTER_MM),
        bevel=0.06,
        mat=mats["steel_keeper"],
        coll=coll,
    )
    apply_boolean(
        plate,
        make_box(
            "Tmp_KeeperFlange",
            (width, flange_d, thick),
            (0.0, y_front + flange_d * 0.5, z_bot + thick * 0.5),
            coll=coll,
        ),
        "UNION",
    )
    apply_boolean(
        plate,
        make_box(
            "Tmp_KeeperPogoNotch",
            (notch_w, flange_d + 4.0, notch_h),
            (0.0, y_front + flange_d * 0.5, z_bot + notch_h * 0.5 - 0.5),
            coll=coll,
        ),
        "DIFFERENCE",
    )
    for tag, sx in (("L", -21.5), ("R", +21.5)):
        apply_boolean(
            plate,
            make_cylinder(f"Tmp_KeeperHole_{tag}", 2.2, 4.0, axis="Z", loc_xyz=(sx, y_front + 2.8, z_bot), segs=14, coll=coll),
            "DIFFERENCE",
        )
    finalize_cad_shading(plate, 28.0)
    return recenter_object_origin(plate)


def _build_diffuser_rim(mats, coll):
    """Coplanar 2.20 mm smoky polycarbonate Diffuser Rim (Z = 4.50..6.70 mm, 0.60 mm inset)."""
    outer_w = TERMINAL_WIDTH_MM - 2.0 * DIFFUSER_INSET_MM  # 76.8 mm
    outer_d = TERMINAL_DEPTH_MM - 2.0 * DIFFUSER_INSET_MM  # 65.8 mm
    diff = make_chamfered_slab(
        "Smoky_Polycarbonate_Diffuser_Rim",
        width=outer_w,
        depth=outer_d,
        z0=Z_DIFFUSER_BOTTOM_MM,
        z1=Z_DIFFUSER_TOP_MM,
        radius=max(0.6, CORNER_RADIUS_MM - 0.5),
        chamfer_bot=0.14,
        chamfer_top=0.14,
        center_y=TERMINAL_CENTER_Y_MM,
        mat=mats["diffuser"],
        coll=coll,
    )
    apply_boolean(
        diff,
        make_chamfered_slab(
            "Tmp_DiffuserInnerWindow",
            width=outer_w - 5.4,
            depth=outer_d - 5.4,
            z0=3.5,
            z1=8.0,
            radius=1.0,
            center_y=TERMINAL_CENTER_Y_MM,
            coll=coll,
        ),
        "DIFFERENCE",
    )
    finalize_cad_shading(diff, 26.0)
    return recenter_object_origin(diff)


def _build_brass_weighted_base(mats, coll):
    """CNC C36000 satin-brass Weighted Base (Z = 1.0..4.5 skirt + internal ballast & relief pockets)."""
    cy = TERMINAL_CENTER_Y_MM
    foot_d = TERMINAL_DEPTH_MM - 8.0  # 59.0 mm

    brass = make_chamfered_slab(
        "CNC_Brass_Weighted_Base",
        width=TERMINAL_WIDTH_MM,
        depth=TERMINAL_DEPTH_MM,
        z0=Z_BRASS_BOTTOM_MM,
        z1=Z_BRASS_TOP_MM,
        radius=CORNER_RADIUS_MM,
        chamfer_bot=0.65,
        chamfer_top=0.38,
        center_y=cy,
        mat=mats["brass"],
        coll=coll,
    )
    # Underside 0.50 mm silicone desk-pad recess pocket
    apply_boolean(
        brass,
        make_chamfered_slab(
            "Tmp_BrassFootPocket", 70.4, foot_d + 0.4, 0.4, 1.50, radius=1.2, center_y=cy, coll=coll
        ),
        "DIFFERENCE",
    )
    # Stepped internal brass ballast rising to Z = 6.20 mm cleanly inside diffuser window
    apply_boolean(
        brass,
        make_chamfered_slab(
            "Tmp_BrassBallastBlock",
            width=68.8,
            depth=TERMINAL_DEPTH_MM - 11.2,
            z0=4.0,
            z1=BRASS_BALLAST_TOP_Z_MM,
            radius=1.2,
            chamfer_top=0.30,
            center_y=cy,
            coll=coll,
        ),
        "UNION",
    )
    # Mandatory ADR-0011 Relief 1: -X ESP32-S3 RF antenna pocket (14.4 x 28.0 mm, Z <= 3.50 mm)
    apply_boolean(
        brass,
        make_box(
            "Tmp_BrassRFPocket",
            (14.4, 28.0, 5.0),
            (-27.2, 28.0, BRASS_RF_POCKET_FLOOR_Z_MM + 2.5),
            coll=coll,
        ),
        "DIFFERENCE",
    )
    # Mandatory ADR-0011 Relief 2: Front Mill-Max 829 pogo-tail pocket (Z <= 4.20 mm)
    apply_boolean(
        brass,
        make_box(
            "Tmp_BrassPogoPocket",
            (17.0, 10.0, 4.0),
            (0.0, 9.0, BRASS_POGO_POCKET_FLOOR_Z_MM + 2.0),
            coll=coll,
        ),
        "DIFFERENCE",
    )
    # 4x integral corner PCB standoffs aligned strictly to the 70.0 x 48.0 mm PCB holes
    standoff_h = PCB_Z_BOTTOM_MM - 4.0
    for idx, (sx, sy) in enumerate(PCB_SCREW_COORDS_XY_MM):
        apply_boolean(
            brass,
            make_cylinder(
                f"Tmp_BrassStandoff_{idx}", 5.0, standoff_h, axis="Z", loc_xyz=(sx, sy, 4.0 + standoff_h * 0.5), segs=20, coll=coll
            ),
            "UNION",
        )
        apply_boolean(
            brass,
            make_cylinder(f"Tmp_BrassScrewHole_{idx}", 2.7, 9.0, axis="Z", loc_xyz=(sx, sy, 4.0), segs=16, coll=coll),
            "DIFFERENCE",
        )
    finalize_cad_shading(brass, 26.0)
    return recenter_object_origin(brass)


def _build_silicone_foot(mats, coll):
    """Recessed 1.0 mm desk-gap matte-black 50A Shore silicone desk foot pad."""
    foot = make_chamfered_slab(
        "Recessed_Silicone_Desk_Foot_Pad",
        width=70.0,
        depth=TERMINAL_DEPTH_MM - 8.0,
        z0=Z_FOOT_BOTTOM_MM,
        z1=FOOT_PAD_THICKNESS_MM,
        radius=1.2,
        chamfer_bot=0.20,
        center_y=TERMINAL_CENTER_Y_MM,
        mat=mats["silicone"],
        coll=coll,
    )
    return recenter_object_origin(foot)


def _build_torx_screw(name, head_d, head_h, shank_d, length, loc_xyz, countersunk, mats, coll):
    """Atomic stainless Torx screw (ISO 14581 CSK or ISO 14580 cheese head)."""
    builder = CompositeMeshBuilder(name)
    if countersunk:
        builder.add_cylinder(
            head_d, head_h, (0.0, 0.0, head_h * 0.5), mats["steel"], axis="Z", segs=20, diameter_top=shank_d
        )
        builder.add_cylinder(
            shank_d, length - head_h, (0.0, 0.0, head_h + (length - head_h) * 0.5), mats["steel"], axis="Z", segs=18, bevel=0.14
        )
    else:
        builder.add_cylinder(
            head_d, head_h, (0.0, 0.0, -head_h * 0.5), mats["steel"], axis="Z", segs=20, bevel=0.10
        )
        builder.add_cylinder(
            shank_d, length, (0.0, 0.0, length * 0.5), mats["steel"], axis="Z", segs=18, bevel=0.10
        )
    return builder.build(coll, loc_xyz=loc_xyz)


def build_mechanical_components(collections, mats, bridge, registry, manifest_entries):
    """Build all 21 individual mechanical, display, rear-audio, dock, plinth, and fastener objects."""
    # 1. Enclosure
    _register_component(
        "CNC_Aluminum_Top_Shell",
        collections["Enclosure"],
        "OWO-V3-SHL-6061",
        "enclosure",
        bridge,
        mats["al_black"],
        lambda: _build_top_shell(mats, collections["Enclosure"]),
        registry,
        manifest_entries,
    )

    # 2. Display_Assembly (5 individual layers)
    _register_component(
        "BOE_B024JMV_AMOLED_Cover_Glass",
        collections["Display_Assembly"],
        "OWO-V3-GLASS-055",
        "display",
        bridge,
        mats["glass"],
        lambda: _build_cover_glass(mats, collections["Display_Assembly"]),
        registry,
        manifest_entries,
    )
    _register_component(
        "AMOLED_VHB_Perimeter_Gasket",
        collections["Display_Assembly"],
        "3M-4905-VHB-025",
        "display",
        bridge,
        mats["vhb_gasket"],
        lambda: _build_vhb_gasket(mats, collections["Display_Assembly"]),
        registry,
        manifest_entries,
    )
    _register_component(
        "BOE_B024JMV_AMOLED_Panel_Module",
        collections["Display_Assembly"],
        "B024JMV-N50-6DP0",
        "display",
        bridge,
        mats["bare_amoled"],
        lambda: _build_bare_amoled_panel(mats, collections["Display_Assembly"]),
        registry,
        manifest_entries,
    )
    _register_component(
        "AMOLED_Poron_Backing_Cushion",
        collections["Display_Assembly"],
        "ROGERS-PORON-045",
        "display",
        bridge,
        mats["poron"],
        lambda: _build_poron_display_cushion(mats, collections["Display_Assembly"]),
        registry,
        manifest_entries,
    )
    _register_component(
        "AMOLED_45Pin_FPC_Flex_Tail",
        collections["Display_Assembly"],
        "B024JMV-FPC-45P",
        "display",
        bridge,
        mats["kapton_fpc"],
        lambda: _build_fpc_flex_tail(mats, collections["Display_Assembly"]),
        registry,
        manifest_entries,
    )

    # 3. Rear_Audio_Assembly (3 individual parts)
    _register_component(
        "Same_Sky_CES_693118_Rear_Speaker_Module",
        collections["Rear_Audio_Assembly"],
        "CES-693118-34L200",
        "rear_audio",
        bridge,
        mats["speaker_abs"],
        lambda: _build_rear_speaker(mats, collections["Rear_Audio_Assembly"]),
        registry,
        manifest_entries,
    )
    _register_component(
        "Speaker_Poron_EPDM_Perimeter_Gasket",
        collections["Rear_Audio_Assembly"],
        "OWO-V3-SPK-GSK-10",
        "rear_audio",
        bridge,
        mats["gasket_teal"],
        lambda: _build_speaker_gasket(mats, collections["Rear_Audio_Assembly"]),
        registry,
        manifest_entries,
    )
    _register_component(
        "Speaker_JST_GH_Wire_Harness",
        collections["Rear_Audio_Assembly"],
        "GHR-02V-S",
        "rear_audio",
        bridge,
        mats["jst_white"],
        lambda: _build_speaker_wire_harness(mats, collections["Rear_Audio_Assembly"]),
        registry,
        manifest_entries,
    )

    # 4. Dock_Magnet_Assembly (3 individual parts)
    _register_component(
        "Dock_N52_Magnet_Left",
        collections["Dock_Magnet_Assembly"],
        "METRIC-N52-D8X3",
        "dock_magnet",
        bridge,
        mats["nickel"],
        lambda: _build_dock_magnet("Dock_N52_Magnet_Left", -MAGNET_X_OFFSET_MM, mats, collections["Dock_Magnet_Assembly"]),
        registry,
        manifest_entries,
    )
    _register_component(
        "Dock_N52_Magnet_Right",
        collections["Dock_Magnet_Assembly"],
        "METRIC-N52-D8X3",
        "dock_magnet",
        bridge,
        mats["nickel"],
        lambda: _build_dock_magnet("Dock_N52_Magnet_Right", +MAGNET_X_OFFSET_MM, mats, collections["Dock_Magnet_Assembly"]),
        registry,
        manifest_entries,
    )
    _register_component(
        "Dock_1018_Steel_Bolted_L_Flange_Keeper",
        collections["Dock_Magnet_Assembly"],
        "OWO-MAG-KEEPER-1018",
        "dock_magnet",
        bridge,
        mats["steel_keeper"],
        lambda: _build_steel_keeper(mats, collections["Dock_Magnet_Assembly"]),
        registry,
        manifest_entries,
    )

    # 5. Plinth_And_Light_Bar (3 individual parts)
    _register_component(
        "Smoky_Polycarbonate_Diffuser_Rim",
        collections["Plinth_And_Light_Bar"],
        "OWO-V3-DIF-PC",
        "plinth",
        bridge,
        mats["diffuser"],
        lambda: _build_diffuser_rim(mats, collections["Plinth_And_Light_Bar"]),
        registry,
        manifest_entries,
    )
    _register_component(
        "CNC_Brass_Weighted_Base",
        collections["Plinth_And_Light_Bar"],
        "OWO-V3-BAS-C360",
        "plinth",
        bridge,
        mats["brass"],
        lambda: _build_brass_weighted_base(mats, collections["Plinth_And_Light_Bar"]),
        registry,
        manifest_entries,
    )
    _register_component(
        "Recessed_Silicone_Desk_Foot_Pad",
        collections["Plinth_And_Light_Bar"],
        "OWO-V3-FOOT-SIL",
        "plinth",
        bridge,
        mats["silicone"],
        lambda: _build_silicone_foot(mats, collections["Plinth_And_Light_Bar"]),
        registry,
        manifest_entries,
    )

    # 6. Fasteners (4x M2.5x8 base Torx CSK + 2x M2x4 keeper Torx cheese-head)
    base_screw_specs = (
        ("Base_Torx_Screw_Front_Left", PCB_SCREW_COORDS_XY_MM[0]),
        ("Base_Torx_Screw_Front_Right", PCB_SCREW_COORDS_XY_MM[1]),
        ("Base_Torx_Screw_Rear_Left", PCB_SCREW_COORDS_XY_MM[2]),
        ("Base_Torx_Screw_Rear_Right", PCB_SCREW_COORDS_XY_MM[3]),
    )
    for screw_name, (sx, sy) in base_screw_specs:
        _register_component(
            screw_name,
            collections["Fasteners"],
            "ISO-14581-M2.5x8-A2",
            "fastener",
            bridge,
            mats["steel"],
            lambda n=screw_name, x=sx, y=sy: _build_torx_screw(
                n, 4.70, 1.50, 2.50, 8.00, (x, y, 1.00), True, mats, collections["Fasteners"]
            ),
            registry,
            manifest_entries,
        )

    keeper_y = 1.0 + MAGNET_FRONT_SKIN_MM + MAGNET_THICKNESS_MM + 0.10 + 2.80
    keeper_z = MAGNET_Z_CENTER_MM - 4.60
    for screw_name, sx in (("Keeper_Torx_Screw_Left", -21.5), ("Keeper_Torx_Screw_Right", +21.5)):
        _register_component(
            screw_name,
            collections["Fasteners"],
            "ISO-14580-M2x4-A2",
            "fastener",
            bridge,
            mats["steel"],
            lambda n=screw_name, x=sx: _build_torx_screw(
                n, 3.80, 1.50, 2.00, 4.00, (x, keeper_y, keeper_z), False, mats, collections["Fasteners"]
            ),
            registry,
            manifest_entries,
        )
