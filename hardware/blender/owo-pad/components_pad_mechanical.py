"""Individual named mechanical component builders for 2x1 OwO Pad (ADR-0011 / ADR-0012).

Every physical mechanical part is created as its own standalone verbose-named
Blender mesh object organized under `OwO_Pad`:
  - `Keycaps_And_Switches`
  - `Enclosure_And_Plate`
  - `Dock_Magnet_Assembly`
  - `Plinth_And_Light_Bar`
  - `Fasteners`
"""

import bmesh
import bpy

from pad_datums import (
    BODY_WIDTH_MM,
    CNC_CHAMFER_MM,
    CORNER_RADIUS_MM,
    DIFFUSER_INSET_MM,
    MAGNET_DIAM_MM,
    MAGNET_SKIN_MM,
    MAGNET_THICK_MM,
    MAGNET_X_MM,
    MAGNET_Z_MM,
    MM,
    MultiMaterialMeshBuilder,
    PAD_BRASS_POCKET_FLOOR_Z_MM,
    PAD_CENTER_Y_MM,
    PAD_DEPTH_MM,
    PAD_FOAM_BOT_Z_MM,
    PAD_FOAM_TOP_Z_MM,
    PAD_HEIGHT_MM,
    PAD_KEYCAP_BASE_Z_MM,
    PAD_KEYCAP_HEIGHT_MM,
    PAD_KEY_WELL_D_MM,
    PAD_KEY_WELL_W_MM,
    PAD_KEY_XS_MM,
    PAD_PLATE_BOT_Z_MM,
    PAD_PLATE_TOP_Z_MM,
    PAD_SCREW_XY_MM,
    PAD_USBC_CUTOUT_H_MM,
    PAD_USBC_CUTOUT_W_MM,
    PAD_USBC_X_MM,
    PAD_USBC_Z_MM,
    PAD_Y_KEYS_MM,
    Z_BRASS_BOT_MM,
    Z_BRASS_TOP_MM,
    Z_DESK_MM,
    Z_DIFFUSER_BOT_MM,
    Z_DIFFUSER_TOP_MM,
    Z_FOOT_RECESS_TOP_MM,
    Z_PCB_BOT_MM,
    Z_POGO_CENTER_MM,
    apply_boolean,
    finalize_cad_shading,
    get_or_create_collection,
    make_chamfered_slab,
    make_cutter_box,
    make_cutter_cylinder,
    make_stadium_prism,
    register_component,
    rounded_rect_points,
)


def _build_xda_keycap(name, x_mm, y_mm, z_base_mm, mats):
    """Build a sculpted 1U matte-black XDA PBT keycap (18.2 x 18.2 x 8.80 mm, spherical dish)."""
    bm = bmesh.new()
    base_w, top_w, height_mm = 18.2, 13.8, PAD_KEYCAP_HEIGHT_MM
    levels = [
        (0.0, base_w, 1.5),
        (1.4, 17.9, 1.6),
        (4.8, 16.5, 1.9),
        (7.5, 15.0, 2.2),
        (height_mm, top_w, 2.4),
    ]
    rings = []
    for lz, lw, lr in levels:
        pts = rounded_rect_points(lw, lw, lr, segments=6)
        rings.append([bm.verts.new((px * MM, py * MM, lz * MM)) for (px, py) in pts])

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))

    prev_ring = rings[-1]
    for scale_f, z_dip in [(0.86, -0.14), (0.65, -0.34), (0.40, -0.50), (0.18, -0.58)]:
        pts = rounded_rect_points(top_w * scale_f, top_w * scale_f, 2.4 * scale_f, segments=6)
        cur_ring = [bm.verts.new((px * MM, py * MM, (height_mm + z_dip) * MM)) for (px, py) in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], cur_ring[ni], cur_ring[i]))
        prev_ring = cur_ring
    center_v = bm.verts.new((0.0, 0.0, (height_mm - 0.62) * MM))
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((prev_ring[i], prev_ring[ni], center_v))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (x_mm * MM, y_mm * MM, z_base_mm * MM)
    obj.data.materials.append(mats["pbt"])
    finalize_cad_shading(obj, 52.0)
    return obj


def _build_cherry_mx2a_switch(name, x_mm, y_mm, z_plate_top_mm, mats):
    """Build a single multi-material Cherry MX2A-G1NW 5-pin tactile switch object."""
    builder = MultiMaterialMeshBuilder(name)

    # Bottom nylon housing + 5-pin PCB center post & alignment pegs
    builder.add_box((13.8, 13.8, 5.0), (0.0, 0.0, -2.5), bevel_mm=0.30, mat=mats["cherry_bottom"])
    builder.add_cylinder(3.9, 3.2, "Z", (0.0, 0.0, -6.5), segs=18, mat=mats["cherry_bottom"])
    for peg_x in (-5.08, +5.08):
        builder.add_cylinder(1.65, 2.8, "Z", (peg_x, 0.0, -6.3), segs=12, mat=mats["cherry_bottom"])

    # Clear polycarbonate top flange & tapered upper housing (0.0..6.60 mm above plate top)
    builder.add_box((15.6, 15.6, 0.90), (0.0, 0.0, 0.45), bevel_mm=0.16, mat=mats["cherry_clear_top"])
    builder.add_lofted_rounded_rings(
        [(0.90, 14.0, 14.0, 0.80), (6.60, 10.6, 10.6, 0.80)],
        segments=4,
        mat=mats["cherry_clear_top"],
    )

    # Tactile MX2A stem base + standard MX cruciform stem
    builder.add_box((7.2, 5.6, 3.4), (0.0, 0.0, 5.2), bevel_mm=0.20, mat=mats["cherry_stem"])
    builder.add_box((4.1, 1.25, 3.6), (0.0, 0.0, 8.2), bevel_mm=0.08, mat=mats["cherry_stem"])
    builder.add_box((1.25, 4.1, 3.6), (0.0, 0.0, 8.2), bevel_mm=0.08, mat=mats["cherry_stem"])

    # Dual gold-plated leaf contact pins (mating into Kailh CPG151101S11 sockets)
    builder.add_box((0.90, 0.35, 3.30), (-3.81, +2.54, -6.5), mat=mats["gold"])
    builder.add_box((0.90, 0.35, 3.30), (+2.54, +5.08, -6.5), mat=mats["gold"])

    return builder.build(loc_xyz_mm=(x_mm, y_mm, z_plate_top_mm), split_angle_deg=28.0)


def _build_pad_aluminum_shell(mats):
    """Build 78.0 x 40.0 x 20.0 mm CNC matte-black 6061-T6 Pad shell (Z = 6.70..20.00 mm)."""
    shell = make_chamfered_slab(
        "OwO_Pad_Aluminum_Top_Shell",
        width_mm=BODY_WIDTH_MM,
        depth_mm=PAD_DEPTH_MM,
        z0_mm=Z_DIFFUSER_TOP_MM,
        z1_mm=PAD_HEIGHT_MM,
        radius_mm=CORNER_RADIUS_MM,
        chamfer_bot_mm=0.30,
        chamfer_top_mm=CNC_CHAMFER_MM,
        center_y_mm=PAD_CENTER_Y_MM,
        mat=mats["al_black"],
    )
    # Single-cavity 3-axis CNC interior (74.0 x 36.0 mm, Y in [-38.0, -2.0], ceiling Z = 18.00 mm)
    apply_boolean(
        shell,
        make_chamfered_slab(
            "Pad_Shell_Inner_Cavity_Cut",
            width_mm=74.0,
            depth_mm=36.0,
            z0_mm=5.5,
            z1_mm=18.00,
            radius_mm=1.6,
            center_y_mm=PAD_CENTER_Y_MM,
        ),
        "DIFFERENCE",
    )
    # Widened 59.0 x 19.6 mm CNC key well at Y_keys = -22.50 mm (ADR-0011)
    apply_boolean(
        shell,
        make_cutter_box(
            "Pad_Key_Well_Cut",
            (PAD_KEY_WELL_W_MM, PAD_KEY_WELL_D_MM, 8.0),
            (0.0, PAD_Y_KEYS_MM, 19.0),
            bevel_mm=0.35,
        ),
        "DIFFERENCE",
    )
    # ADR-0012 5-pin pogo target window at Z_pogo = 11.44 mm (14.2 x 4.0 mm clears 12.70 mm 5-pin body)
    apply_boolean(
        shell,
        make_cutter_box(
            "Pad_Pogo_Window_Cut",
            (14.2, 5.0, 4.0),
            (0.0, -1.0, Z_POGO_CENTER_MM),
            bevel_mm=0.20,
        ),
        "DIFFERENCE",
    )
    # Shifted standalone rear USB-C cutout at X = -27.50, Z = 10.00 mm (>=2.12 mm web to left magnet channel)
    apply_boolean(
        shell,
        make_stadium_prism(
            "Pad_Rear_USBC_Cut",
            width_mm=PAD_USBC_CUTOUT_W_MM,
            height_mm=PAD_USBC_CUTOUT_H_MM,
            depth_mm=6.0,
            axis="Y",
            loc_xyz_mm=(PAD_USBC_X_MM, -1.0, PAD_USBC_Z_MM),
        ),
        "DIFFERENCE",
    )
    # Bottom-loaded captive blind U-channels for 2x Ø8x3 N52 magnets behind 0.50 mm solid Al skin
    # (No Hall trigger magnet pocket per ADR-0012 5-pin POGO_DOCK_ID)
    for tag, mx in (("Left", -MAGNET_X_MM), ("Right", +MAGNET_X_MM)):
        apply_boolean(
            shell,
            make_cutter_box(
                f"Pad_Magnet_Channel_{tag}_Cut",
                (8.16, 3.12, 12.22),
                (mx, -(MAGNET_SKIN_MM + 3.12 * 0.5), 6.70 + 12.22 * 0.5),
            ),
            "DIFFERENCE",
        )
    # Rear steel keeper upper relief pocket (Z up to 18.90 mm so keeper sits flush with zero roof clash)
    apply_boolean(
        shell,
        make_cutter_box(
            "Pad_Steel_Keeper_Pocket_Cut",
            (44.4, 1.30, 12.22),
            (0.0, -(MAGNET_SKIN_MM + MAGNET_THICK_MM + 0.10 + 0.55), 6.70 + 12.22 * 0.5),
        ),
        "DIFFERENCE",
    )
    finalize_cad_shading(shell, 26.0)
    return shell


def _build_pad_weighted_base(mats):
    """Build 78.0 x 40.0 mm C36000 satin-brass base (Z = 1.00..4.50 mm skirt, Z = 3.70 mm pocket)."""
    base = make_chamfered_slab(
        "OwO_Pad_Weighted_Base_Brass",
        width_mm=BODY_WIDTH_MM,
        depth_mm=PAD_DEPTH_MM,
        z0_mm=Z_BRASS_BOT_MM,
        z1_mm=Z_BRASS_TOP_MM,
        radius_mm=CORNER_RADIUS_MM,
        chamfer_bot_mm=0.68,
        chamfer_top_mm=0.40,
        center_y_mm=PAD_CENTER_Y_MM,
        mat=mats["brass"],
    )
    apply_boolean(
        base,
        make_chamfered_slab(
            "Pad_Brass_Interior_Pocket_Cut",
            width_mm=72.4,
            depth_mm=34.8,
            z0_mm=PAD_BRASS_POCKET_FLOOR_Z_MM,
            z1_mm=5.5,
            radius_mm=1.2,
            center_y_mm=PAD_CENTER_Y_MM,
        ),
        "DIFFERENCE",
    )
    apply_boolean(
        base,
        make_chamfered_slab(
            "Pad_Brass_Foot_Recess_Cut",
            width_mm=70.4,
            depth_mm=32.4,
            z0_mm=0.4,
            z1_mm=1.50,
            radius_mm=1.2,
            center_y_mm=PAD_CENTER_Y_MM,
        ),
        "DIFFERENCE",
    )
    standoff_h = Z_PCB_BOT_MM - PAD_BRASS_POCKET_FLOOR_Z_MM
    for tag, sx, sy in PAD_SCREW_XY_MM:
        boss = make_cutter_cylinder(
            f"Pad_Brass_Boss_{tag}",
            diameter_mm=4.2,
            length_mm=standoff_h,
            axis="Z",
            loc_xyz_mm=(sx, sy, PAD_BRASS_POCKET_FLOOR_Z_MM + standoff_h * 0.5),
            segs=20,
        )
        apply_boolean(base, boss, "UNION")
        apply_boolean(
            base,
            make_cutter_cylinder(
                f"Pad_Brass_Hole_{tag}",
                diameter_mm=2.2,
                length_mm=8.0,
                axis="Z",
                loc_xyz_mm=(sx, sy, 4.0),
                segs=16,
            ),
            "DIFFERENCE",
        )
    finalize_cad_shading(base, 26.0)
    return base


def _build_pad_diffuser_rim(mats):
    """Build coplanar 2.20 mm smoky polycarbonate Diffuser Rim (76.8 x 38.8 mm, Z = 4.50..6.70 mm)."""
    diffuser = make_chamfered_slab(
        "OwO_Pad_Diffuser_Rim_Polycarbonate",
        width_mm=BODY_WIDTH_MM - 2.0 * DIFFUSER_INSET_MM,
        depth_mm=PAD_DEPTH_MM - 2.0 * DIFFUSER_INSET_MM,
        z0_mm=Z_DIFFUSER_BOT_MM,
        z1_mm=Z_DIFFUSER_TOP_MM,
        radius_mm=CORNER_RADIUS_MM - 0.50,
        chamfer_bot_mm=0.16,
        chamfer_top_mm=0.16,
        center_y_mm=PAD_CENTER_Y_MM,
        mat=mats["diffuser"],
    )
    apply_boolean(
        diffuser,
        make_chamfered_slab(
            "Pad_Diffuser_Inner_Window_Cut",
            width_mm=71.6,
            depth_mm=33.6,
            z0_mm=3.5,
            z1_mm=8.0,
            radius_mm=1.0,
            center_y_mm=PAD_CENTER_Y_MM,
        ),
        "DIFFERENCE",
    )
    finalize_cad_shading(diffuser, 26.0)
    return diffuser


def _build_pad_switch_plate_and_foam(mats):
    """Build 1.50 mm rear-cleared matte-black FR-4 switch plate + 3.40 mm Poron plate foam."""
    plate = make_chamfered_slab(
        "OwO_Pad_FR4_Switch_Plate",
        width_mm=71.6,
        depth_mm=24.4,
        z0_mm=PAD_PLATE_BOT_Z_MM,
        z1_mm=PAD_PLATE_TOP_Z_MM,
        radius_mm=1.2,
        chamfer_top_mm=0.10,
        center_y_mm=-23.20,
        mat=mats["fr4_black"],
    )
    # 60.0 x 19.0 mm Poron foam (X in [-30.0, +30.0], Y in [-32.0, -13.0]) clears all perimeter LEDs & ICs
    foam = make_chamfered_slab(
        "OwO_Pad_Poron_Plate_Foam",
        width_mm=60.0,
        depth_mm=19.0,
        z0_mm=PAD_FOAM_BOT_Z_MM,
        z1_mm=PAD_FOAM_TOP_Z_MM,
        radius_mm=1.0,
        center_y_mm=PAD_Y_KEYS_MM,
        mat=mats["poron"],
    )
    for idx, kx in enumerate(PAD_KEY_XS_MM):
        apply_boolean(
            plate,
            make_cutter_box(f"Pad_Plate_MX_Cut_{idx}", (14.0, 14.0, 4.0), (kx, PAD_Y_KEYS_MM, 13.15)),
            "DIFFERENCE",
        )
        apply_boolean(
            foam,
            make_cutter_box(f"Pad_Foam_MX_Cut_{idx}", (14.4, 14.4, 5.0), (kx, PAD_Y_KEYS_MM, 10.65)),
            "DIFFERENCE",
        )
    for tag, sx, sy in PAD_SCREW_XY_MM:
        apply_boolean(
            plate,
            make_cutter_cylinder(f"Pad_Plate_Screw_{tag}", 2.3, 4.0, "Z", (sx, sy, 13.15), segs=16),
            "DIFFERENCE",
        )
    finalize_cad_shading(plate, 26.0)
    finalize_cad_shading(foam, 26.0)
    return plate, foam


def _build_steel_keeper_plate(mats):
    """Build 1.00 mm Ni-plated AISI 1018 steel L-flange flux keeper clearing 5-pin pogo & rear ICs."""
    width_mm, height_mm, thick_mm = 44.0, 8.20, 1.00
    flange_depth_mm = 2.50
    y_front = -(MAGNET_SKIN_MM + MAGNET_THICK_MM + 0.10)  # -3.60 mm
    z_bot = 10.60
    z_mid = z_bot + height_mm * 0.5  # 14.70 mm -> spans [10.60, 18.80] inside shell pocket!

    plate = make_cutter_box(
        "Dock_Steel_Flux_Keeper_Plate_1018",
        (width_mm, thick_mm, height_mm),
        (0.0, y_front - thick_mm * 0.5, z_mid),
        bevel_mm=0.06,
    )
    plate.data.materials.append(mats["steel_keeper"])

    flange = make_cutter_box(
        "Keeper_L_Flange_Union",
        (width_mm, flange_depth_mm, thick_mm),
        (0.0, y_front - flange_depth_mm * 0.5, z_bot + thick_mm * 0.5),
    )
    apply_boolean(plate, flange, "UNION")

    # Central 16.6 x 6.2 mm pogo U-notch clearing ADR-0012 5-pin Mill-Max 399 (12.70 mm body) by >=1.95 mm/side
    notch = make_cutter_box(
        "Keeper_Pogo_Notch_Cut",
        (16.6, flange_depth_mm + 4.0, 6.2),
        (0.0, y_front - flange_depth_mm * 0.5, z_bot + 3.1 - 0.5),
    )
    apply_boolean(plate, notch, "DIFFERENCE")

    # 2x Ø2.20 mm vertical clamping holes in bottom L-flange at X = ±19.50 mm
    for tag, sx in (("Left", -19.50), ("Right", +19.50)):
        apply_boolean(
            plate,
            make_cutter_cylinder(f"Keeper_Hole_{tag}", 2.20, 4.0, "Z", (sx, y_front - 1.75, z_bot + 0.5), segs=16),
            "DIFFERENCE",
        )
    finalize_cad_shading(plate, 28.0)
    return plate


def _build_torx_csk_screw(name, head_d_mm, shank_d_mm, length_mm, loc_xyz_mm, mats):
    """Build an ISO 14581 M2x6 Torx countersunk screw as one clean mesh object."""
    head_h = head_d_mm * 0.32
    builder = MultiMaterialMeshBuilder(name)
    builder.add_frustum(head_d_mm, shank_d_mm, head_h, (0.0, 0.0, head_h * 0.5), segs=20, mat=mats["steel"])
    builder.add_cylinder(
        shank_d_mm, length_mm - head_h, "Z", (0.0, 0.0, head_h + (length_mm - head_h) * 0.5),
        segs=18, bevel_mm=0.14, mat=mats["steel"],
    )
    return builder.build(loc_xyz_mm=loc_xyz_mm, split_angle_deg=34.0)


def _build_torx_cheese_screw(name, head_d_mm, head_h_mm, shank_d_mm, length_mm, loc_xyz_mm, mats):
    """Build an ISO 14580 M2x4 Torx cheese-head keeper clamping screw as one clean mesh object."""
    builder = MultiMaterialMeshBuilder(name)
    builder.add_cylinder(head_d_mm, head_h_mm, "Z", (0.0, 0.0, -head_h_mm * 0.5), segs=18, bevel_mm=0.10, mat=mats["steel"])
    builder.add_cylinder(shank_d_mm, length_mm, "Z", (0.0, 0.0, length_mm * 0.5), segs=16, bevel_mm=0.10, mat=mats["steel"])
    return builder.build(loc_xyz_mm=loc_xyz_mm, split_angle_deg=34.0)


def build_pad_mechanical_components(pad_root_collection, mats, registry):
    """Create all individual verbose-named OwO Pad mechanical components."""
    coll_keys = get_or_create_collection("Keycaps_And_Switches", pad_root_collection)
    coll_enclosure = get_or_create_collection("Enclosure_And_Plate", pad_root_collection)
    coll_magnets = get_or_create_collection("Dock_Magnet_Assembly", pad_root_collection)
    coll_plinth = get_or_create_collection("Plinth_And_Light_Bar", pad_root_collection)
    coll_fasteners = get_or_create_collection("Fasteners", pad_root_collection)

    # 1. Keycaps & Switches (3x XDA PBT + 3x Cherry MX2A-G1NW)
    keycap_names = (("Keycap_Left", "Left"), ("Keycap_Center", "Center"), ("Keycap_Right", "Right"))
    for idx, ((kc_name, label), kx) in enumerate(zip(keycap_names, PAD_KEY_XS_MM), start=1):
        keycap = _build_xda_keycap(kc_name, kx, PAD_Y_KEYS_MM, PAD_KEYCAP_BASE_Z_MM, mats)
        register_component(
            keycap, registry, coll_keys, "XDA-PBT-1U-MATTE-BLK", "keycap",
            designator=f"CAP{idx}", verbose_name=f"1U Matte-Black XDA PBT Keycap ({label})",
            value_or_spec="18.2 x 18.2 x 8.80 mm (Z_top = 28.80 mm)", subsystem="OwO Pad Key Stack",
        )

        switch_name = f"Cherry_MX2A_G1NW_Switch_0{idx}"
        switch_obj = _build_cherry_mx2a_switch(switch_name, kx, PAD_Y_KEYS_MM, PAD_PLATE_TOP_Z_MM, mats)
        register_component(
            switch_obj, registry, coll_keys, "Cherry MX2A-G1NW", "mechanical_switch",
            designator=f"MX{idx}", verbose_name=f"Cherry MX2A-G1NW 5-Pin Tactile Switch ({label})",
            value_or_spec="5-Pin PCB-Mount Tactile MX (TTC Silent Bluish White V2 compatible)",
            subsystem="OwO Pad Key Stack",
        )

    # 2. Enclosure, Switch Plate & Poron Foam
    shell = _build_pad_aluminum_shell(mats)
    register_component(
        shell, registry, coll_enclosure, "OWO-PAD-SHL-001", "cnc_enclosure",
        designator="MECH-PAD-SHL", verbose_name="OwO Pad CNC 6061-T6 Matte-Black Top Shell",
        value_or_spec="78.0 x 40.0 x 20.0 mm (59.0 x 19.6 mm key well, 5-pin pogo window)",
        subsystem="OwO Pad Enclosure",
    )

    plate, foam = _build_pad_switch_plate_and_foam(mats)
    register_component(
        plate, registry, coll_enclosure, "OWO-PAD-PLT-001", "switch_plate",
        designator="MECH-PAD-PLT", verbose_name="OwO Pad 1.5 mm Matte-Black ENIG FR-4 Switch Plate",
        value_or_spec="71.6 x 24.4 x 1.50 mm Rear-Cleared Matte Black LPI + ENIG 2U\" FR-4 Plate", subsystem="OwO Pad Enclosure",
    )
    register_component(
        foam, registry, coll_enclosure, "OWO-PAD-PORON-001", "acoustic_foam",
        designator="MECH-PAD-FOAM", verbose_name="OwO Pad Poron Plate Acoustic Foam",
        value_or_spec="60.0 x 19.0 x 3.40 mm Die-Cut Poron", subsystem="OwO Pad Enclosure",
    )

    # 3. Coplanar Plinth & Light Bar Stack (Z = 0.0..6.70 mm)
    diffuser = _build_pad_diffuser_rim(mats)
    register_component(
        diffuser, registry, coll_plinth, "OWO-PAD-DIF-001", "diffuser_rim",
        designator="MECH-PAD-DIF", verbose_name="OwO Pad Coplanar Smoky PC Diffuser Rim",
        value_or_spec="76.8 x 38.8 x 2.20 mm (Z = 4.50-6.70 mm, 0.00 mm step)", subsystem="OwO Pad Plinth",
    )

    brass_base = _build_pad_weighted_base(mats)
    register_component(
        brass_base, registry, coll_plinth, "OWO-PAD-BAS-001", "weighted_base",
        designator="MECH-PAD-BAS", verbose_name="OwO Pad CNC Satin-Brass C36000 Weighted Base",
        value_or_spec="78.0 x 40.0 mm (Z = 1.00-4.50 mm skirt, Z = 3.70 mm pocket)", subsystem="OwO Pad Plinth",
    )

    foot = make_chamfered_slab(
        "OwO_Pad_Silicone_Desk_Foot",
        width_mm=70.0,
        depth_mm=32.0,
        z0_mm=Z_DESK_MM,
        z1_mm=Z_FOOT_RECESS_TOP_MM,
        radius_mm=1.2,
        chamfer_bot_mm=0.20,
        center_y_mm=PAD_CENTER_Y_MM,
        mat=mats["silicone"],
    )
    register_component(
        foot, registry, coll_plinth, "OWO-PAD-FOOT-001", "silicone_foot",
        designator="MECH-PAD-FOOT", verbose_name="OwO Pad Recessed Silicone Desk Foot",
        value_or_spec="70.0 x 32.0 x 1.45 mm 50A Silicone (1.00 mm desk gap)", subsystem="OwO Pad Plinth",
    )

    # 4. Captive Blind 2x Ø8x3 N52 Dock Magnets + 1018 Steel Keeper (Hall trigger magnet removed per ADR-0012)
    mag_y = -(MAGNET_SKIN_MM + MAGNET_THICK_MM * 0.5)  # -2.00 mm behind 0.50 mm Al skin
    for tag, mx, polarity in (("Left", -MAGNET_X_MM, "South"), ("Right", +MAGNET_X_MM, "North")):
        builder = MultiMaterialMeshBuilder(f"Dock_Alignment_Magnet_{tag}_N52")
        builder.add_cylinder(MAGNET_DIAM_MM, MAGNET_THICK_MM, "Y", (0.0, 0.0, 0.0), segs=32, bevel_mm=0.14, mat=mats["nickel"])
        mag_obj = builder.build(loc_xyz_mm=(mx, mag_y, MAGNET_Z_MM), split_angle_deg=34.0)
        register_component(
            mag_obj, registry, coll_magnets, "METRIC-N52-D8X3", "dock_magnet",
            designator=f"MAG-PAD-{tag[0]}", verbose_name=f"OwO Pad Captive N52 Dock Magnet ({tag})",
            value_or_spec=f"Dia 8.0 x 3.0 mm N52 Ni-Cu-Ni ({polarity} pole)", subsystem="OwO Pad Dock Mechanics",
            extra_props={"magnetic_polarity_dock_face": polarity},
        )

    keeper = _build_steel_keeper_plate(mats)
    register_component(
        keeper, registry, coll_magnets, "OWO-MAG-KEEPER-1018", "steel_flux_keeper",
        designator="MECH-PAD-KEEP", verbose_name="OwO Pad AISI 1018 Steel Flux Keeper L-Plate",
        value_or_spec="44.0 x 8.2 x 1.00 mm Ni-Plated 1018 Steel (16.6 mm 5-pin pogo notch)",
        subsystem="OwO Pad Dock Mechanics",
    )

    # 5. Fasteners (4x M2.0x6 Base Torx CSK seated at Z = 1.50 mm above foot + 2x M2.0x4 Keeper Torx)
    for idx, (tag, sx, sy) in enumerate(PAD_SCREW_XY_MM, start=1):
        screw = _build_torx_csk_screw(
            f"Base_Torx_Screw_M2_{tag}",
            head_d_mm=3.8,
            shank_d_mm=2.0,
            length_mm=6.0,
            loc_xyz_mm=(sx, sy, 1.50),
            mats=mats,
        )
        register_component(
            screw, registry, coll_fasteners, "ISO-14581-M2x6-A2-BLK", "base_fastener",
            designator=f"SCR-PAD-B{idx}", verbose_name=f"OwO Pad Base Torx Screw ({tag.replace('_', ' ')})",
            value_or_spec="M2.0 x 6.0 mm ISO 14581 Torx T6 CSK", subsystem="OwO Pad Fasteners",
        )

    keeper_screw_y = -(MAGNET_SKIN_MM + MAGNET_THICK_MM + 0.10) - 1.75  # -5.35 mm
    keeper_z_bot = 10.60  # Head bottom = 10.60 - 1.20 = 9.40 mm (+0.50 mm clear above PCB top 8.90 mm!)
    for idx, (tag, sx) in enumerate((("Left", -19.50), ("Right", +19.50)), start=1):
        keeper_screw = _build_torx_cheese_screw(
            f"Keeper_Torx_Screw_M2_{tag}",
            head_d_mm=3.40,
            head_h_mm=1.20,
            shank_d_mm=2.00,
            length_mm=4.00,
            loc_xyz_mm=(sx, keeper_screw_y, keeper_z_bot),
            mats=mats,
        )
        register_component(
            keeper_screw, registry, coll_fasteners, "ISO-14580-M2x4-A2", "keeper_fastener",
            designator=f"SCR-PAD-K{idx}", verbose_name=f"OwO Pad Steel Keeper Torx Screw ({tag})",
            value_or_spec="M2.0 x 4.0 mm ISO 14580 Torx T6 Cheese Head", subsystem="OwO Pad Fasteners",
        )
