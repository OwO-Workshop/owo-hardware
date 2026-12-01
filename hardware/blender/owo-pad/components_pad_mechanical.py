"""Individual named mechanical component builders for 2x1 OwO Pad (ADR-0011).

Every physical mechanical part is created as its own standalone verbose-named
Blender mesh object organized under `OwO_Pad`:
  - `Keycaps_And_Switches`
  - `Enclosure_And_Plate`
  - `Dock_Magnet_Assembly`
  - `Plinth_And_Light_Bar`
  - `Fasteners`
"""

import math

import bmesh
import bpy

from pad_datums import (
    BODY_WIDTH_MM,
    CNC_CHAMFER_MM,
    CORNER_RADIUS_MM,
    DIFFUSER_INSET_MM,
    HALL_TRIGGER_DIAM_MM,
    HALL_TRIGGER_THICK_MM,
    HALL_TRIGGER_X_MM,
    HALL_TRIGGER_Z_MM,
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
    base_w, top_w, h = 18.2, 13.8, PAD_KEYCAP_HEIGHT_MM
    levels = [
        (0.0, base_w, 1.5),
        (1.4, 17.9, 1.6),
        (4.8, 16.5, 1.9),
        (7.5, 15.0, 2.2),
        (h, top_w, 2.4),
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

    # Spherical concave XDA top dish
    prev_ring = rings[-1]
    for scale_f, z_dip in [(0.86, -0.14), (0.65, -0.34), (0.40, -0.50), (0.18, -0.58)]:
        pts = rounded_rect_points(top_w * scale_f, top_w * scale_f, 2.4 * scale_f, segments=6)
        cur_ring = [bm.verts.new((px * MM, py * MM, (h + z_dip) * MM)) for (px, py) in pts]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((prev_ring[i], prev_ring[ni], cur_ring[ni], cur_ring[i]))
        prev_ring = cur_ring
    center_v = bm.verts.new((0.0, 0.0, (h - 0.62) * MM))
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
    """Build a single multi-material Cherry MX2A-G1NW 5-pin tactile switch object.

    Distinct material zones in one clean selectable mesh:
      - Black nylon bottom housing + 5-pin PCB center post & alignment pegs
      - Translucent clear polycarbonate sloped top housing & plate flange
      - Tactile Cherry MX2A cross stem
      - Gold-plated switch contact pins
    """
    mb = MultiMaterialMeshBuilder(name)

    # Bottom nylon housing sitting beneath plate top (plate thickness 1.50 mm + 3.50 mm to PCB top)
    mb.add_box((13.8, 13.8, 5.0), (0.0, 0.0, -2.5), bevel_mm=0.30, mat=mats["cherry_bottom"])
    mb.add_cylinder(3.9, 3.2, "Z", (0.0, 0.0, -6.5), segs=18, mat=mats["cherry_bottom"])
    for peg_x in (-5.08, +5.08):
        mb.add_cylinder(1.65, 2.8, "Z", (peg_x, 0.0, -6.3), segs=12, mat=mats["cherry_bottom"])

    # Clear polycarbonate top flange & tapered upper housing (0.0..6.60 mm above plate top)
    mb.add_box((15.6, 15.6, 0.90), (0.0, 0.0, 0.45), bevel_mm=0.16, mat=mats["cherry_clear_top"])
    mb.add_lofted_rounded_rings(
        [
            (0.90, 14.0, 14.0, 0.80),
            (6.60, 10.6, 10.6, 0.80),
        ],
        segments=4,
        mat=mats["cherry_clear_top"],
    )

    # Tactile MX2A stem base + standard MX cruciform stem
    mb.add_box((7.2, 5.6, 3.4), (0.0, 0.0, 5.2), bevel_mm=0.20, mat=mats["cherry_stem"])
    mb.add_box((4.1, 1.25, 3.6), (0.0, 0.0, 8.2), bevel_mm=0.08, mat=mats["cherry_stem"])
    mb.add_box((1.25, 4.1, 3.6), (0.0, 0.0, 8.2), bevel_mm=0.08, mat=mats["cherry_stem"])

    # Dual gold-plated leaf contact pins (mating into Kailh CPG151101S11 sockets)
    mb.add_box((0.90, 0.35, 3.30), (-3.81, +2.54, -6.5), mat=mats["gold"])
    mb.add_box((0.90, 0.35, 3.30), (+2.54, +5.08, -6.5), mat=mats["gold"])

    return mb.build(loc_xyz_mm=(x_mm, y_mm, z_plate_top_mm), split_angle_deg=28.0)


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
    # Single-cavity 3-axis CNC interior (73.0 x 35.0 mm, ceiling Z = 17.80 mm)
    apply_boolean(
        shell,
        make_chamfered_slab(
            "Pad_Shell_Inner_Cavity_Cut",
            width_mm=73.0,
            depth_mm=35.0,
            z0_mm=5.5,
            z1_mm=17.80,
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
    # Co-lowered 4-pin pogo target window at Z_pogo = 11.44 mm
    apply_boolean(
        shell,
        make_cutter_box(
            "Pad_Pogo_Window_Cut",
            (11.6, 5.0, 4.0),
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
    for tag, mx in (("Left", -MAGNET_X_MM), ("Right", +MAGNET_X_MM)):
        apply_boolean(
            shell,
            make_cutter_box(
                f"Pad_Magnet_Channel_{tag}_Cut",
                (8.16, 3.12, 12.20),
                (mx, -(MAGNET_SKIN_MM + 3.12 * 0.5), 6.70 + 12.20 * 0.5),
            ),
            "DIFFERENCE",
        )
    # Captive blind pocket for Ø4x2 N52 Hall trigger magnet at X = +28.00, Z = 12.00 mm
    apply_boolean(
        shell,
        make_cutter_box(
            "Pad_Hall_Trigger_Pocket_Cut",
            (4.16, 2.12, 7.60),
            (HALL_TRIGGER_X_MM, -(MAGNET_SKIN_MM + 2.12 * 0.5), 6.70 + 7.60 * 0.5),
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
    # Interior milled pocket floor Z = 3.70 mm (+1.75 mm under Kailh sockets, +2.00 mm under Mill-Max 399 tails)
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
    # Underside 0.45 mm silicone desk-foot pocket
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
    # 4x integral brass PCB standoffs rising to Z = 7.30 mm with M2 clearance bores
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
    diff = make_chamfered_slab(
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
        diff,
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
    finalize_cad_shading(diff, 26.0)
    return diff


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
        center_y_mm=-23.20,  # Rear edge at Y = -11.00 mm (clears rear electronics bay!)
        mat=mats["fr4_black"],
    )
    foam = make_chamfered_slab(
        "OwO_Pad_Poron_Plate_Foam",
        width_mm=62.0,
        depth_mm=20.4,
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
    """Build 1.00 mm Ni-plated AISI 1018 steel bolted L-flange flux keeper behind ±16.5 mm N52 magnets."""
    w, h, t = 46.0, 9.20, 1.00
    flange_d = 4.50
    y_front = -(MAGNET_SKIN_MM + MAGNET_THICK_MM + 0.10)  # -3.60 mm
    z_mid = MAGNET_Z_MM
    z_bot = z_mid - h * 0.5  # 10.20 mm

    plate = make_cutter_box(
        "Dock_Steel_Flux_Keeper_Plate_1018",
        (w, t, h),
        (0.0, y_front - t * 0.5, z_mid),
        bevel_mm=0.06,
    )
    plate.data.materials.append(mats["steel_keeper"])

    flange = make_cutter_box(
        "Keeper_L_Flange_Union",
        (w, flange_d, t),
        (0.0, y_front - flange_d * 0.5, z_bot + t * 0.5),
    )
    apply_boolean(plate, flange, "UNION")

    # Central 14.0 x 6.2 mm pogo clearance U-notch
    notch = make_cutter_box(
        "Keeper_Pogo_Notch_Cut",
        (14.0, flange_d + 4.0, 6.2),
        (0.0, y_front - flange_d * 0.5, z_bot + 3.1 - 0.5),
    )
    apply_boolean(plate, notch, "DIFFERENCE")

    # 2x Ø2.20 mm vertical clamping holes in bottom L-flange at X = ±21.50 mm
    for tag, sx in (("Left", -21.50), ("Right", +21.50)):
        apply_boolean(
            plate,
            make_cutter_cylinder(f"Keeper_Hole_{tag}", 2.20, 4.0, "Z", (sx, y_front - t - 1.8, z_bot + 0.5), segs=16),
            "DIFFERENCE",
        )
    finalize_cad_shading(plate, 28.0)
    return plate


def _build_torx_csk_screw(name, head_d_mm, shank_d_mm, length_mm, loc_xyz_mm, mats):
    """Build an ISO 14581 M2x6 Torx countersunk screw as one clean mesh object."""
    head_h = head_d_mm * 0.32
    mb = MultiMaterialMeshBuilder(name)
    mb.add_frustum(head_d_mm, shank_d_mm, head_h, (0.0, 0.0, head_h * 0.5), segs=20, mat=mats["steel"])
    mb.add_cylinder(
        shank_d_mm, length_mm - head_h, "Z", (0.0, 0.0, head_h + (length_mm - head_h) * 0.5),
        segs=18, bevel_mm=0.14, mat=mats["steel"],
    )
    return mb.build(loc_xyz_mm=loc_xyz_mm, split_angle_deg=34.0)


def _build_torx_cheese_screw(name, head_d_mm, head_h_mm, shank_d_mm, length_mm, loc_xyz_mm, mats):
    """Build an ISO 14580 M2x4 Torx cheese-head keeper clamping screw as one clean mesh object."""
    mb = MultiMaterialMeshBuilder(name)
    mb.add_cylinder(head_d_mm, head_h_mm, "Z", (0.0, 0.0, -head_h_mm * 0.5), segs=18, bevel_mm=0.10, mat=mats["steel"])
    mb.add_cylinder(shank_d_mm, length_mm, "Z", (0.0, 0.0, length_mm * 0.5), segs=16, bevel_mm=0.10, mat=mats["steel"])
    return mb.build(loc_xyz_mm=loc_xyz_mm, split_angle_deg=34.0)


def build_pad_mechanical_components(pad_root_collection, mats, registry):
    """Create all individual verbose-named OwO Pad mechanical components."""
    coll_keys = get_or_create_collection("Keycaps_And_Switches", pad_root_collection)
    coll_enclosure = get_or_create_collection("Enclosure_And_Plate", pad_root_collection)
    coll_magnets = get_or_create_collection("Dock_Magnet_Assembly", pad_root_collection)
    coll_plinth = get_or_create_collection("Plinth_And_Light_Bar", pad_root_collection)
    coll_fasteners = get_or_create_collection("Fasteners", pad_root_collection)

    # 1. Keycaps & Switches (3x XDA PBT + 3x Cherry MX2A-G1NW)
    keycap_names = ("Keycap_Left", "Keycap_Center", "Keycap_Right")
    for idx, (kc_name, kx) in enumerate(zip(keycap_names, PAD_KEY_XS_MM), start=1):
        kc = _build_xda_keycap(kc_name, kx, PAD_Y_KEYS_MM, PAD_KEYCAP_BASE_Z_MM, mats)
        register_component(kc, registry, coll_keys, "XDA-PBT-1U-MATTE-BLK", "keycap")

        sw_name = f"Cherry_MX2A_G1NW_Switch_0{idx}"
        sw = _build_cherry_mx2a_switch(sw_name, kx, PAD_Y_KEYS_MM, PAD_PLATE_TOP_Z_MM, mats)
        register_component(sw, registry, coll_keys, "Cherry MX2A-G1NW", "mechanical_switch")

    # 2. Enclosure, Switch Plate & Poron Foam
    shell = _build_pad_aluminum_shell(mats)
    register_component(shell, registry, coll_enclosure, "OWO-PAD-SHL-001", "cnc_enclosure")

    plate, foam = _build_pad_switch_plate_and_foam(mats)
    register_component(plate, registry, coll_enclosure, "OWO-PAD-PLT-001", "switch_plate")
    register_component(foam, registry, coll_enclosure, "OWO-PAD-PORON-001", "acoustic_foam")

    # 3. Coplanar Plinth & Light Bar Stack (Z = 0.0..6.70 mm)
    diffuser = _build_pad_diffuser_rim(mats)
    register_component(diffuser, registry, coll_plinth, "OWO-PAD-DIF-001", "diffuser_rim")

    brass_base = _build_pad_weighted_base(mats)
    register_component(brass_base, registry, coll_plinth, "OWO-PAD-BAS-001", "weighted_base")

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
    register_component(foot, registry, coll_plinth, "OWO-PAD-FOOT-001", "silicone_foot")

    # 4. Captive Blind Dock Magnets + Hall Trigger + 1018 Steel Keeper
    mag_y = -(MAGNET_SKIN_MM + MAGNET_THICK_MM * 0.5)  # -2.00 mm (behind 0.50 mm Al skin)
    for tag, mx, polarity in (("Left", -MAGNET_X_MM, "South"), ("Right", +MAGNET_X_MM, "North")):
        mb = MultiMaterialMeshBuilder(f"Dock_Alignment_Magnet_{tag}_N52")
        mb.add_cylinder(MAGNET_DIAM_MM, MAGNET_THICK_MM, "Y", (0.0, 0.0, 0.0), segs=32, bevel_mm=0.14, mat=mats["nickel"])
        mag_obj = mb.build(loc_xyz_mm=(mx, mag_y, MAGNET_Z_MM), split_angle_deg=34.0)
        register_component(
            mag_obj, registry, coll_magnets, "METRIC-N52-D8X3", "dock_magnet",
            extra_props={"magnetic_polarity_dock_face": polarity},
        )

    trig_y = -(MAGNET_SKIN_MM + HALL_TRIGGER_THICK_MM * 0.5)  # -1.50 mm
    mb_trig = MultiMaterialMeshBuilder("Dock_Hall_Trigger_Magnet_N52")
    mb_trig.add_cylinder(HALL_TRIGGER_DIAM_MM, HALL_TRIGGER_THICK_MM, "Y", (0.0, 0.0, 0.0), segs=24, bevel_mm=0.10, mat=mats["nickel"])
    trig_obj = mb_trig.build(loc_xyz_mm=(HALL_TRIGGER_X_MM, trig_y, HALL_TRIGGER_Z_MM), split_angle_deg=34.0)
    register_component(trig_obj, registry, coll_magnets, "METRIC-N52-D4X2", "hall_trigger_magnet")

    keeper = _build_steel_keeper_plate(mats)
    register_component(keeper, registry, coll_magnets, "OWO-MAG-KEEPER-1018", "steel_flux_keeper")

    # 5. Fasteners (4x M2.0x6 Base Torx CSK + 2x M2.0x4 Keeper Torx Cheese-Head)
    for tag, sx, sy in PAD_SCREW_XY_MM:
        screw = _build_torx_csk_screw(
            f"Base_Torx_Screw_M2_{tag}",
            head_d_mm=3.8,
            shank_d_mm=2.0,
            length_mm=6.0,
            loc_xyz_mm=(sx, sy, 1.00),
            mats=mats,
        )
        register_component(screw, registry, coll_fasteners, "ISO-14581-M2x6-A2-BLK", "fastener")

    keeper_screw_y = -(MAGNET_SKIN_MM + MAGNET_THICK_MM + 0.10) - 2.80
    keeper_z_bot = MAGNET_Z_MM - 9.20 * 0.5  # 10.20 mm
    for tag, sx in (("Left", -21.50), ("Right", +21.50)):
        kscrew = _build_torx_cheese_screw(
            f"Keeper_Torx_Screw_M2_{tag}",
            head_d_mm=3.70,
            head_h_mm=1.45,
            shank_d_mm=2.00,
            length_mm=4.00,
            loc_xyz_mm=(sx, keeper_screw_y, keeper_z_bot),
            mats=mats,
        )
        register_component(kscrew, registry, coll_fasteners, "ISO-14580-M2x4-A2", "fastener")
