"""Individual named PCB component builders for 2x1 OwO Pad (72.0 x 34.5 mm, Z = 7.30..8.90 mm).

Every single board component — active silicon, hot-swap sockets, USB-C receptacle,
ADR-0012 5-pin Mill-Max 399-10-105-10-008000 flat gold pogo target header, 12 MHz crystal,
7x dual-side SK6812MINI-E RGB LEDs (3 bottom +Z per-key + 4 top -Z underglow), and
all BOM-mandated 0603/0805 passives — is built as its own standalone verbose-named
multi-material mesh object with visibly laser-marked reference designators (`U1`-`U8`,
`J1`-`J2`, `Y1`, `SW1`-`SW3`, `LED1`-`LED7`, `R1`-`R14`, `C1`-`C23`).
"""

import math

import bpy

from pad_datums import (
    MultiMaterialMeshBuilder,
    PAD_KEY_XS_MM,
    PAD_PCB_CENTER_Y_MM,
    PAD_PCB_D_MM,
    PAD_PCB_W_MM,
    PAD_SCREW_XY_MM,
    PAD_USBC_X_MM,
    PAD_USBC_Z_MM,
    PAD_Y_KEYS_MM,
    POGO_PIN_COUNT,
    POGO_PIN_XS_MM,
    Z_PCB_BOT_MM,
    Z_PCB_TOP_MM,
    Z_POGO_CENTER_MM,
    apply_boolean,
    finalize_cad_shading,
    get_or_create_collection,
    make_chamfered_slab,
    make_cutter_box,
    make_cutter_cylinder,
    make_stadium_prism,
    register_component,
)

# Locked 7x Dual-Side SK6812MINI-E positions (docs/mfg-prep/03-owo-pad-schematic-and-pinout.md)
PER_KEY_LED_SPECS = [
    ("LED1", "SK6812MINI_E_PerKey_LED_01", "Per-Key RGB LED 1 (Left Key)", -19.05, PAD_Y_KEYS_MM - 5.05, "led_cyan", 0.0),
    ("LED2", "SK6812MINI_E_PerKey_LED_02", "Per-Key RGB LED 2 (Center Key)", 0.00, PAD_Y_KEYS_MM - 5.05, "led_cyan", 0.0),
    ("LED3", "SK6812MINI_E_PerKey_LED_03", "Per-Key RGB LED 3 (Right Key)", +19.05, PAD_Y_KEYS_MM - 5.05, "led_amber", 0.0),
]

UNDERGLOW_LED_SPECS = [
    ("LED4", "SK6812MINI_E_Underglow_LED_01", "Coplanar Underglow LED 4 (Front-Right)", +20.00, -34.20, "led_amber", 0.0),
    ("LED5", "SK6812MINI_E_Underglow_LED_02", "Coplanar Underglow LED 5 (Front-Left)", -20.00, -34.20, "led_cyan", 0.0),
    ("LED6", "SK6812MINI_E_Underglow_LED_03", "Coplanar Underglow LED 6 (Left Flank)", -32.80, -23.00, "led_cyan", 90.0),
    ("LED7", "SK6812MINI_E_Underglow_LED_04", "Coplanar Underglow LED 7 (Right Flank)", +32.80, -23.00, "led_amber", -90.0),
]


def _build_pad_main_pcb(mats):
    """Build 72.0 x 34.5 x 1.60 mm 4-layer Matte Black + ENIG FR-4 PCB (Z = 7.30..8.90 mm) with real cutouts."""
    pcb = make_chamfered_slab(
        "OwO_Pad_Main_PCB_FR4_ENIG",
        width_mm=PAD_PCB_W_MM,
        depth_mm=PAD_PCB_D_MM,
        z0_mm=Z_PCB_BOT_MM,
        z1_mm=Z_PCB_TOP_MM,
        radius_mm=1.2,
        chamfer_bot_mm=0.08,
        chamfer_top_mm=0.08,
        center_y_mm=PAD_PCB_CENTER_Y_MM,
        mat=mats["pcb_black"],
    )
    z_mid = 0.5 * (Z_PCB_BOT_MM + Z_PCB_TOP_MM)

    for tag, sx, sy in PAD_SCREW_XY_MM:
        apply_boolean(
            pcb,
            make_cutter_cylinder(f"PCB_MountHole_{tag}", 2.30, 3.0, "Z", (sx, sy, z_mid), segs=16),
            "DIFFERENCE",
        )
    for idx, kx in enumerate(PAD_KEY_XS_MM):
        apply_boolean(
            pcb,
            make_cutter_cylinder(f"PCB_MX_Center_{idx}", 4.00, 3.0, "Z", (kx, PAD_Y_KEYS_MM, z_mid), segs=18),
            "DIFFERENCE",
        )
        for p_idx, px in enumerate((-5.08, +5.08)):
            apply_boolean(
                pcb,
                make_cutter_cylinder(f"PCB_MX_Peg_{idx}_{p_idx}", 1.70, 3.0, "Z", (kx + px, PAD_Y_KEYS_MM, z_mid), segs=12),
                "DIFFERENCE",
            )
    for _desig, led_name, _vname, lx, ly, _lmat, rot_deg in PER_KEY_LED_SPECS + UNDERGLOW_LED_SPECS:
        cw, cd = (3.00, 3.40) if abs(rot_deg) == 90.0 else (3.40, 3.00)
        apply_boolean(
            pcb,
            make_cutter_box(f"PCB_LED_Cut_{led_name}", (cw, cd, 3.0), (lx, ly, z_mid)),
            "DIFFERENCE",
        )
    # Mid-mount rear USB-C notch at X = -27.50 mm so GCT USB4105 sits cleanly at locked Z = 10.00 mm
    apply_boolean(
        pcb,
        make_cutter_box("PCB_USBC_MidMount_Notch", (9.20, 7.60, 1.20), (PAD_USBC_X_MM, -5.80, Z_PCB_TOP_MM)),
        "DIFFERENCE",
    )
    finalize_cad_shading(pcb, 26.0)
    return pcb


def _build_ic_package(
    name,
    designator,
    body_x_mm,
    body_y_mm,
    body_z_mm,
    x_mm,
    y_mm,
    z_pcb_top_mm,
    body_mat,
    mats,
    lead_style="QFN",
    lead_span_y_mm=None,
    has_thermal_pad=True,
):
    """Build one clean multi-material IC object with laser-marked reference designator."""
    builder = MultiMaterialMeshBuilder(name)
    builder.add_box(
        (body_x_mm, body_y_mm, body_z_mm),
        (0.0, 0.0, body_z_mm * 0.5 + 0.05),
        bevel_mm=min(0.10, body_z_mm * 0.16),
        mat=body_mat,
    )
    dot_d = max(0.28, min(body_x_mm, body_y_mm) * 0.12)
    builder.add_cylinder(
        dot_d, 0.04, "Z",
        (-body_x_mm * 0.34, -body_y_mm * 0.32, body_z_mm + 0.07),
        segs=10, mat=mats["pcb_silk"],
    )
    # Laser-marked reference designator on IC top face
    builder.add_laser_designator(
        designator,
        center_xy_mm=(body_x_mm * 0.06, 0.0),
        z_surface_mm=body_z_mm + 0.05,
        max_width_mm=body_x_mm * 0.68,
        max_height_mm=body_y_mm * 0.56,
        mat=mats["pcb_silk"],
    )

    if lead_style == "QFN":
        pad_ring_x = body_x_mm + 0.36
        pad_ring_y = body_y_mm + 0.36
        builder.add_box((pad_ring_x, 0.28, 0.08), (0.0, -body_y_mm * 0.5, 0.04), mat=mats["gold"])
        builder.add_box((pad_ring_x, 0.28, 0.08), (0.0, +body_y_mm * 0.5, 0.04), mat=mats["gold"])
        builder.add_box((0.28, pad_ring_y, 0.08), (-body_x_mm * 0.5, 0.0, 0.04), mat=mats["gold"])
        builder.add_box((0.28, pad_ring_y, 0.08), (+body_x_mm * 0.5, 0.0, 0.04), mat=mats["gold"])
        if has_thermal_pad:
            builder.add_box((body_x_mm * 0.48, body_y_mm * 0.48, 0.05), (0.0, 0.0, 0.025), mat=mats["gold"])
    elif lead_style == "SOT23_5":
        span_y = lead_span_y_mm if lead_span_y_mm is not None else (body_y_mm + 1.20)
        lead_len = max(0.45, (span_y - body_y_mm) * 0.5)
        for lx in (-0.95, 0.0, +0.95):
            builder.add_box((0.40, lead_len, 0.18), (lx, -(body_y_mm * 0.5 + lead_len * 0.5), 0.09), mat=mats["steel"])
        for lx in (-0.95, +0.95):
            builder.add_box((0.40, lead_len, 0.18), (lx, +(body_y_mm * 0.5 + lead_len * 0.5), 0.09), mat=mats["steel"])
    elif lead_style in ("SOT23_6", "SOP"):
        span_y = lead_span_y_mm if lead_span_y_mm is not None else (body_y_mm + (1.20 if lead_style == "SOT23_6" else 2.60))
        lead_count = 4 if lead_style == "SOP" else 3
        pitch = 1.27 if lead_style == "SOP" else 0.95
        lead_w = 0.42 if lead_style == "SOP" else 0.38
        lead_len = max(0.45, (span_y - body_y_mm) * 0.5)
        for i in range(lead_count):
            lx = (i - (lead_count - 1) * 0.5) * pitch
            for side in (-1.0, +1.0):
                ly = side * (body_y_mm * 0.5 + lead_len * 0.5)
                builder.add_box((lead_w, lead_len, 0.18), (lx, ly, 0.09), mat=mats["steel"])
    elif lead_style == "SOT583":
        span_y = lead_span_y_mm if lead_span_y_mm is not None else (body_y_mm + 0.50)
        lead_len = (span_y - body_y_mm) * 0.5
        for i in range(4):
            lx = (i - 1.5) * 0.50
            for side in (-1.0, +1.0):
                builder.add_box((0.22, lead_len, 0.14), (lx, side * (body_y_mm * 0.5 + lead_len * 0.5), 0.07), mat=mats["steel"])

    return builder.build(loc_xyz_mm=(x_mm, y_mm, z_pcb_top_mm), split_angle_deg=26.0)


def _build_usbc_receptacle(name, designator, x_mm, y_mm, z_center_mm, mats):
    """Build GCT USB4105-GF-A 16-pin USB-C receptacle (8.94 x 7.35 x 3.16 mm) with laser-marked J1."""
    shell = make_stadium_prism(
        name,
        width_mm=8.94,
        height_mm=3.16,
        depth_mm=7.35,
        axis="Y",
        loc_xyz_mm=(x_mm, y_mm, z_center_mm),
        segs=10,
        bevel_mm=0.14,
        mat=mats["steel"],
    )
    cavity = make_stadium_prism(
        f"{name}_CavCut",
        width_mm=8.34,
        height_mm=2.56,
        depth_mm=6.20,
        axis="Y",
        loc_xyz_mm=(x_mm, y_mm + 1.10, z_center_mm),
        segs=10,
    )
    apply_boolean(shell, cavity, "DIFFERENCE")

    inner_builder = MultiMaterialMeshBuilder(f"{name}_Inner")
    inner_builder.add_box((6.60, 5.20, 0.72), (0.0, 0.60, 0.0), bevel_mm=0.08, mat=mats["insulator"])
    for sx in (-4.20, +4.20):
        for sy in (-2.20, +1.80):
            inner_builder.add_box((0.46, 1.30, 1.15), (sx, sy, -1.10), mat=mats["steel"])
    # Emboss J1 cleanly on top flat of USB-C stainless shield
    inner_builder.add_laser_designator(
        designator, (0.0, -0.40), 1.58, 3.60, 2.20, mats["pcb_silk"],
    )
    inner_obj = inner_builder.build(loc_xyz_mm=(x_mm, y_mm, z_center_mm))
    inner_mesh = inner_obj.data

    bpy.context.scene.collection.objects.link(shell)
    bpy.context.scene.collection.objects.link(inner_obj)
    try:
        bpy.ops.object.select_all(action="DESELECT")
        shell.select_set(True)
        inner_obj.select_set(True)
        bpy.context.view_layer.objects.active = shell
        bpy.ops.object.join()
    finally:
        if shell.name in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.unlink(shell)
        if inner_mesh.name in bpy.data.meshes and inner_mesh.users == 0:
            bpy.data.meshes.remove(inner_mesh)

    finalize_cad_shading(shell, 32.0)
    return shell


def _build_mill_max_399_pogo_target(name, designator, x_mm, y_mm, z_pogo_mm, mats):
    """Build ADR-0012 5-pin Mill-Max 399-10-105-10-008000 (MM #1940 flat gold targets, Z_pogo = 11.44 mm)."""
    builder = MultiMaterialMeshBuilder(name)
    builder.add_box((12.70, 2.54, 2.794), (0.0, 0.0, 0.0), bevel_mm=0.12, mat=mats["insulator"])
    builder.add_laser_designator(designator, (0.0, 0.0), 1.397, 4.20, 1.60, mats["pcb_silk"])
    tail_bot_local = (Z_PCB_TOP_MM - 3.20) - z_pogo_mm
    tail_len = abs(tail_bot_local)
    for px in POGO_PIN_XS_MM:
        builder.add_cylinder(1.829, 1.40, "Y", (px, 1.35, 0.0), segs=20, bevel_mm=0.06, mat=mats["gold"])
        builder.add_cylinder(0.60, tail_len, "Z", (px, -0.75, tail_bot_local * 0.5), segs=12, mat=mats["gold"])
        builder.add_box((0.60, 1.30, 0.60), (px, -0.35, 0.0), mat=mats["gold"])
    return builder.build(loc_xyz_mm=(x_mm, y_mm, z_pogo_mm), split_angle_deg=30.0)


def _build_kailh_hotswap_socket(name, designator, kx_mm, ky_mm, z_pcb_bot_mm, mats):
    """Build underside Kailh CPG151101S11 5-pin MX hot-swap socket with embossed SW1-SW3."""
    builder = MultiMaterialMeshBuilder(name)
    builder.add_box(
        (9.55, 4.65, 1.85),
        (-0.60, 0.0, -1.85 * 0.5),
        rot_euler=(0.0, 0.0, math.radians(18.0)),
        bevel_mm=0.25,
        mat=mats["kailh_socket"],
    )
    builder.add_box((2.40, 2.20, 0.60), (-5.80, -1.40, -0.30), mat=mats["gold"])
    builder.add_box((2.40, 2.20, 0.60), (+4.60, +1.40, -0.30), mat=mats["gold"])
    builder.add_laser_designator(designator, (-0.60, 0.0), -1.85, 5.20, 2.00, mats["pcb_silk"], facing_sign=-1.0)
    return builder.build(loc_xyz_mm=(kx_mm, ky_mm + 3.80, z_pcb_bot_mm), split_angle_deg=28.0)


def _build_sk6812_led(name, designator, x_mm, y_mm, mount_side, emit_mat, mats, rot_z_deg=0.0):
    """Build reverse-mount SK6812MINI-E (3.20 x 2.80 x 1.78 mm) with laser-marked LED1-LED7."""
    builder = MultiMaterialMeshBuilder(name)
    if mount_side == "BOTTOM":
        z_anchor = Z_PCB_BOT_MM
        builder.add_box((5.60, 2.20, 0.42), (0.0, 0.0, -0.21), bevel_mm=0.04, mat=mats["gold"])
        builder.add_box((3.20, 2.80, 1.18), (0.0, 0.0, +0.59), bevel_mm=0.08, mat=mats["led_ceramic"])
        builder.add_cylinder(1.70, 0.24, "Z", (0.0, 0.0, +1.15), segs=16, mat=emit_mat)
        builder.add_laser_designator(designator, (0.0, 0.0), -0.42, 2.80, 1.10, mats["pcb_silk"], facing_sign=-1.0)
    else:
        z_anchor = Z_PCB_TOP_MM
        builder.add_box((5.60, 2.20, 0.42), (0.0, 0.0, +0.21), bevel_mm=0.04, mat=mats["gold"])
        builder.add_box((3.20, 2.80, 1.18), (0.0, 0.0, -0.59), bevel_mm=0.08, mat=mats["led_ceramic"])
        builder.add_cylinder(1.70, 0.24, "Z", (0.0, 0.0, -1.15), segs=16, mat=emit_mat)
        builder.add_laser_designator(designator, (0.0, 0.0), +0.42, 2.80, 1.10, mats["pcb_silk"], facing_sign=+1.0)
    return builder.build(
        loc_xyz_mm=(x_mm, y_mm, z_anchor),
        rot_euler=(0.0, 0.0, math.radians(rot_z_deg)),
        split_angle_deg=28.0,
    )


def _build_crystal_3225(name, designator, x_mm, y_mm, z_pcb_top_mm, mats):
    """Build Abracon ABM8-12.000MHZ-B2-T SMD-3225 crystal (3.20 x 2.50 x 0.80 mm) with laser-marked Y1."""
    builder = MultiMaterialMeshBuilder(name)
    builder.add_box((3.20, 2.50, 0.30), (0.0, 0.0, 0.15), bevel_mm=0.05, mat=mats["ic_epoxy"])
    builder.add_box((3.00, 2.30, 0.50), (0.0, 0.0, 0.55), bevel_mm=0.08, mat=mats["rf_shield"])
    for sx in (-1.20, +1.20):
        for sy in (-0.95, +0.95):
            builder.add_box((0.75, 0.55, 0.08), (sx, sy, 0.04), mat=mats["gold"])
    builder.add_laser_designator(designator, (0.0, 0.0), 0.80, 2.10, 1.30, mats["ic_epoxy"])
    return builder.build(loc_xyz_mm=(x_mm, y_mm, z_pcb_top_mm), split_angle_deg=26.0)


def _build_smd_passive(name, designator, x_mm, y_mm, z_surface_mm, mats, is_cap=True, package="0603", rot_z_deg=0.0, mount_side="TOP"):
    """Build an individual 0603 or 0805 passive with laser-marked reference designator."""
    if package == "0805":
        body_l, body_w, body_h, cap_l = 1.25, 1.25, 1.15, 0.42
    else:
        body_l, body_w, body_h, cap_l = 0.96, 0.80, 0.68, 0.32
    body_mat = mats["mlcc_tan"] if is_cap else mats["resistor_body"]
    sign = 1.0 if mount_side == "TOP" else -1.0
    center_z = sign * (body_h * 0.5 + 0.02)

    builder = MultiMaterialMeshBuilder(name)
    builder.add_box((body_l, body_w, body_h), (0.0, 0.0, center_z), bevel_mm=0.05, mat=body_mat)
    end_x = body_l * 0.5 + cap_l * 0.5 - 0.02
    for side in (-1.0, +1.0):
        builder.add_box((cap_l, body_w + 0.04, body_h + 0.04), (side * end_x, 0.0, center_z), bevel_mm=0.04, mat=mats["steel"])
    builder.add_laser_designator(
        designator,
        (0.0, 0.0),
        sign * (body_h + 0.02),
        body_l * 0.86,
        body_w * 0.62,
        mats["pcb_silk"],
        facing_sign=sign,
        relief_mm=0.025,
    )
    return builder.build(
        loc_xyz_mm=(x_mm, y_mm, z_surface_mm),
        rot_euler=(0.0, 0.0, math.radians(rot_z_deg)),
        split_angle_deg=28.0,
    )


def build_pad_pcb_components(pad_root_collection, mats, registry):
    """Create the bare OwO Pad PCB and every individual IC, socket, connector, LED, crystal & passive."""
    coll_pcb = get_or_create_collection("Pad_PCB", pad_root_collection)
    coll_ics = get_or_create_collection("Pad_ICs_And_Silicon", pad_root_collection)
    coll_conns = get_or_create_collection("Pad_Connectors_And_Sockets", pad_root_collection)
    coll_leds_pass = get_or_create_collection("Pad_LEDs_And_Passives", pad_root_collection)

    # 1. Bare 72.0 x 34.5 x 1.60 mm 4-Layer ENIG PCB (Z = 7.30..8.90 mm)
    pcb = _build_pad_main_pcb(mats)
    register_component(
        pcb, registry, coll_pcb, "OWO-PAD-PCB-001", "pcb_bare",
        designator="PCB1",
        verbose_name="OwO Pad 4-Layer Matte Black ENIG PCB",
        value_or_spec="72.0 x 34.5 x 1.60 mm FR-4 TG150 Matte Black LPI + ENIG 2U\" + White Silk",
        subsystem="OwO Pad PCB",
    )

    # 2. Active Silicon (all 8 BOM ICs with canonical U1-U8 reference designators)
    ic_specs = [
        ("U1", "RP2040_Microcontroller", "Raspberry Pi RP2040 Microcontroller", "SC0914(7)", "Dual Cortex-M0+ 133 MHz QFN-56", 7.00, 7.00, 0.85, +12.50, -7.80, "ic_epoxy", "QFN", None, True),
        ("U2", "GigaDevice_GD25Q16ESIGR_QSPI_Flash", "GigaDevice 2 MB QSPI NOR Flash", "GD25Q16ESIGR", "16 Mbit 208-mil SOP-8 (W25Q128 alt)", 5.28, 5.28, 2.00, +26.50, -8.50, "ic_epoxy", "SOP", 7.90, False),
        ("U3", "TPS2116DRLR_Dual_Power_Mux", "TI TPS2116 Priority Power Mux", "TPS2116DRLR", "2.5 A Dual-Input Power Mux SOT-583 (no EPAD)", 2.10, 1.60, 0.60, -11.50, -8.80, "ic_power", "SOT583", 2.10, False),
        ("U4", "TS3USB221ARSER_USB_Data_Mux", "TI TS3USB221A USB 2.0 Data Mux", "TS3USB221ARSER", "1.1 GHz 1:2 USB Data Switch UQFN-10", 2.00, 1.50, 0.55, -17.50, -8.80, "ic_power", "QFN", None, False),
        ("U5", "TPS7A2033PDBVR_System_3V3_LDO", "TI TPS7A2033 Ultra-Low-Noise 3.3V LDO", "TPS7A2033PDBVR", "3.3 V 300 mA LDO SOT-23-5", 2.90, 1.60, 1.15, +32.40, -16.50, "ic_power", "SOT23_5", 2.80, False),
        ("U6", "USBLC6_2SC6_USBC_ESD_Protection", "ST USBLC6-2SC6 USB-C ESD Protection", "USBLC6-2SC6", "Dual-Line USB 2.0 ESD Array SOT-23-6", 2.90, 1.60, 1.10, PAD_USBC_X_MM, -11.20, "ic_epoxy", "SOT23_6", 2.80, False),
        ("U7", "USBLC6_2SC6_Pogo_ESD_Protection", "ST USBLC6-2SC6 Pogo ESD Protection", "USBLC6-2SC6", "Dual-Line USB 2.0 ESD Array SOT-23-6", 2.90, 1.60, 1.10, -5.50, -8.80, "ic_epoxy", "SOT23_6", 2.80, False),
        ("U8", "SN74LV1T34DBVR_RGB_Level_Shifter", "TI SN74LV1T34 3.3V-to-5V RGB Shifter", "SN74LV1T34DBVR", "Single-Gate Level Shifter SOT-23-5", 2.90, 1.60, 1.15, +32.40, -29.20, "ic_power", "SOT23_5", 2.80, False),
    ]
    for desig, name, vname, mpn, spec, bx, by, bz, x_mm, y_mm, mat_k, style, span_y, has_ep in ic_specs:
        ic_obj = _build_ic_package(
            name, desig, bx, by, bz, x_mm, y_mm, Z_PCB_TOP_MM, mats[mat_k], mats,
            lead_style=style, lead_span_y_mm=span_y, has_thermal_pad=has_ep,
        )
        register_component(
            ic_obj, registry, coll_ics, mpn, "active_ic",
            designator=desig, verbose_name=vname, value_or_spec=spec, subsystem="OwO Pad Silicon",
            extra_props={"mount_side": "TOP", "has_thermal_pad": has_ep},
        )

    # 3. Connectors (J1, J2) & Underside Kailh Hot-Swap Sockets (SW1-SW3)
    for idx, (kx, label) in enumerate(zip(PAD_KEY_XS_MM, ("Left", "Center", "Right")), start=1):
        desig = f"SW{idx}"
        socket_obj = _build_kailh_hotswap_socket(
            f"Kailh_CPG151101S11_HotSwap_Socket_0{idx}", desig, kx, PAD_Y_KEYS_MM, Z_PCB_BOT_MM, mats,
        )
        register_component(
            socket_obj, registry, coll_conns, "CPG151101S11", "hotswap_socket",
            designator=desig,
            verbose_name=f"Kailh 5-Pin MX Hot-Swap Socket {idx} ({label})",
            value_or_spec="5-Pin MX SMD Socket (Bottom Mount, 1.85 mm height)",
            subsystem="OwO Pad Connectors",
            extra_props={"mount_side": "BOTTOM"},
        )

    usbc = _build_usbc_receptacle(
        "GCT_USB4105_Standalone_USBC_Receptacle", "J1", PAD_USBC_X_MM, -5.80, PAD_USBC_Z_MM, mats,
    )
    register_component(
        usbc, registry, coll_conns, "USB4105-GF-A", "rear_connector",
        designator="J1",
        verbose_name="GCT Standalone Rear USB-C Receptacle",
        value_or_spec="16-Pin USB 2.0 Type-C (X = -27.5 mm, Z = 10.0 mm)",
        subsystem="OwO Pad Connectors",
        extra_props={"mount_side": "TOP", "port_role": "standalone_usbc"},
    )

    pogo = _build_mill_max_399_pogo_target(
        "Mill_Max_399_Flat_Pogo_Target_Header", "J2", 0.00, -2.20, Z_POGO_CENTER_MM, mats,
    )
    register_component(
        pogo, registry, coll_conns, "399-10-105-10-008000", "rear_connector",
        designator="J2",
        verbose_name="Mill-Max 399 5-Pin Flat Gold Pogo Target Header",
        value_or_spec="5-Pin 2.54 mm Pitch MM #1940 Targets (5V/D-/D+/GND/POGO_DOCK_ID, Z = 11.44 mm)",
        subsystem="OwO Pad Connectors",
        extra_props={"mount_side": "TOP", "target_pin_series": "MM-1940", "pin_count": POGO_PIN_COUNT},
    )

    # 4. 12.000 MHz Crystal (Y1) + 7x Dual-Side SK6812MINI-E RGB LEDs (LED1-LED7)
    crystal = _build_crystal_3225("Abracon_12MHz_RP2040_Crystal", "Y1", +4.20, -8.20, Z_PCB_TOP_MM, mats)
    register_component(
        crystal, registry, coll_leds_pass, "ABM8-12.000MHZ-B2-T", "crystal",
        designator="Y1",
        verbose_name="Abracon 12.000 MHz RP2040 Crystal",
        value_or_spec="12.000 MHz +/-20 ppm 18 pF SMD-3225",
        subsystem="OwO Pad Timing & RGB",
        extra_props={"mount_side": "TOP"},
    )

    for desig, led_name, vname, lx, ly, lmat_key, rot_deg in PER_KEY_LED_SPECS:
        led_obj = _build_sk6812_led(led_name, desig, lx, ly, "BOTTOM", mats[lmat_key], mats, rot_z_deg=rot_deg)
        register_component(
            led_obj, registry, coll_leds_pass, "SK6812MINI-E", "rgb_led_perkey",
            designator=desig, verbose_name=vname, value_or_spec="Reverse-Mount 3228 RGB LED (BOTTOM -> +Z)",
            subsystem="OwO Pad Timing & RGB",
            extra_props={"mount_side": "BOTTOM", "emit_direction": "+Z"},
        )

    for desig, led_name, vname, lx, ly, lmat_key, rot_deg in UNDERGLOW_LED_SPECS:
        led_obj = _build_sk6812_led(led_name, desig, lx, ly, "TOP", mats[lmat_key], mats, rot_z_deg=rot_deg)
        register_component(
            led_obj, registry, coll_leds_pass, "SK6812MINI-E", "rgb_led_underglow",
            designator=desig, verbose_name=vname, value_or_spec="Reverse-Mount 3228 RGB LED (TOP -> -Z)",
            subsystem="OwO Pad Timing & RGB",
            extra_props={"mount_side": "TOP", "emit_direction": "-Z"},
        )

    # 5. Individual Named 0603 / 0805 Passives (C1-C23, R1-R14)
    top_passive_specs = [
        # Capacitors C1..C20 (TOP)
        ("C1", "Decoupling_Cap_0603_TPS2116_VIN1_10uF", "TPS2116 VIN1 Bulk Cap", "GRM188R61A106ME69D", "10 uF 10V X5R 0603", -14.50, -6.70, True, "0603", 0.0),
        ("C2", "Decoupling_Cap_0603_USBLC6_USBC_100nF", "USB-C ESD Bypass Cap", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", -23.60, -11.20, True, "0603", 0.0),
        ("C3", "Decoupling_Cap_0603_TPS2116_VIN2_10uF", "TPS2116 VIN2 Bulk Cap", "GRM188R61A106ME69D", "10 uF 10V X5R 0603", -8.50, -6.70, True, "0603", 0.0),
        ("C4", "Decoupling_Cap_0603_USBLC6_Pogo_100nF", "Pogo ESD Bypass Cap", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", -5.50, -6.70, True, "0603", 0.0),
        ("C5", "Bulk_Cap_0805_5V_SYS_22uF", "5V_SYS Switchover Holdup Cap", "GRM21BR61A226ME51L", "22 uF 10V X5R 0805", -11.50, -6.70, True, "0805", 0.0),
        ("C6", "Decoupling_Cap_0603_TS3USB221A_VCC_100nF", "TS3USB221A VCC Bypass Cap", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", -20.20, -11.20, True, "0603", 0.0),
        ("C7", "Decoupling_Cap_0603_TPS7A2033_OUT_2u2F", "TPS7A2033 3V3 Output Cap", "GRM188R61A225KE34D", "2.2 uF 10V X5R 0603", +32.40, -19.20, True, "0603", 0.0),
        ("C8", "Decoupling_Cap_0603_TPS7A2033_IN_1uF", "TPS7A2033 5V Input Cap", "GRM188R61A105KA61D", "1.0 uF 10V X5R 0603", +32.40, -13.60, True, "0603", 0.0),
        ("C9", "Decoupling_Cap_0603_RP2040_IOVDD_01_100nF", "RP2040 IOVDD Bypass Cap 1", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", +10.20, -3.20, True, "0603", 0.0),
        ("C10", "Decoupling_Cap_0603_RP2040_IOVDD_02_100nF", "RP2040 IOVDD Bypass Cap 2", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", +14.80, -3.20, True, "0603", 0.0),
        ("C11", "Decoupling_Cap_0603_RP2040_VREG_IN_1uF", "RP2040 VREG_VIN Cap", "GRM188R61A105KA61D", "1.0 uF 10V X5R 0603", +10.20, -12.15, True, "0603", 0.0),
        ("C12", "Decoupling_Cap_0603_RP2040_DVDD_1uF", "RP2040 1V1 DVDD Cap", "GRM188R61A105KA61D", "1.0 uF 10V X5R 0603", +14.80, -12.15, True, "0603", 0.0),
        ("C13", "Decoupling_Cap_0603_GD25Q16E_VCC_100nF", "QSPI Flash VCC Bypass Cap", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", +31.80, -8.50, True, "0603", 90.0),
        ("C14", "Decoupling_Cap_0603_SN74LV1T34_VCC_100nF", "RGB Shifter VCC Bypass Cap", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", +32.40, -32.20, True, "0603", 0.0),
        ("C15", "Crystal_Load_Cap_0603_12MHz_C1_27pF", "12 MHz Crystal Load Cap 1", "GRM1885C1H270JA01D", "27 pF 50V C0G 0603", +3.00, -5.80, True, "0603", 0.0),
        ("C16", "Crystal_Load_Cap_0603_12MHz_C2_27pF", "12 MHz Crystal Load Cap 2", "GRM1885C1H270JA01D", "27 pF 50V C0G 0603", +5.80, -5.80, True, "0603", 0.0),
        ("C17", "Decoupling_Cap_0603_Underglow_LED_01_100nF", "Underglow LED4 Bypass Cap", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", +15.80, -34.20, True, "0603", 0.0),
        ("C18", "Decoupling_Cap_0603_Underglow_LED_02_100nF", "Underglow LED5 Bypass Cap", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", -15.80, -34.20, True, "0603", 0.0),
        ("C19", "Decoupling_Cap_0603_Underglow_LED_03_100nF", "Underglow LED6 Bypass Cap", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", -32.80, -18.50, True, "0603", 0.0),
        ("C20", "Decoupling_Cap_0603_Underglow_LED_04_100nF", "Underglow LED7 Bypass Cap", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", +32.40, -26.20, True, "0603", 0.0),
        # Resistors R1..R14 (TOP)
        ("R1", "Resistor_0603_USBC_CC1_5K1", "USB-C CC1 Pull-Down Resistor", "RC0603FR-075K1L", "5.1 kOhm 1% 0603", -33.20, -5.50, False, "0603", 90.0),
        ("R2", "Resistor_0603_USBC_CC2_5K1", "USB-C CC2 Pull-Down Resistor", "RC0603FR-075K1L", "5.1 kOhm 1% 0603", -33.20, -8.50, False, "0603", 90.0),
        ("R3", "Resistor_0603_TPS2116_PR1_330K", "TPS2116 PR1 Top Divider Resistor", "RC0603FR-07330KL", "330 kOhm 1% 0603", -13.00, -11.50, False, "0603", 0.0),
        ("R4", "Resistor_0603_TPS2116_PR1_100K", "TPS2116 PR1 Bottom Divider Resistor", "RC0603FR-07100KL", "100 kOhm 1% 0603", -10.00, -11.50, False, "0603", 0.0),
        ("R5", "Resistor_0603_TPS2116_ST_PullUp_10K", "TPS2116 ST Pull-Up to 3V3_SYS", "RC0603FR-0710KL", "10 kOhm 1% 0603", -16.50, -11.50, False, "0603", 0.0),
        ("R6", "Resistor_0603_USB_SrcDet_Series_1K", "USB Source Detect Series Resistor", "RC0603FR-071KL", "1.0 kOhm 1% 0603", -2.20, -11.50, False, "0603", 0.0),
        ("R7", "Resistor_0603_RP2040_USB_DP_27R4", "RP2040 USB D+ Series Resistor", "RC0603FR-0727R4L", "27.4 Ohm 1% 0603", +6.50, -11.50, False, "0603", 0.0),
        ("R8", "Resistor_0603_RP2040_USB_DM_27R4", "RP2040 USB D- Series Resistor", "RC0603FR-0727R4L", "27.4 Ohm 1% 0603", +3.50, -11.50, False, "0603", 0.0),
        ("R9", "Resistor_0603_XTAL_XOUT_Damp_1K", "12 MHz Crystal XOUT Damping Resistor", "RC0603FR-071KL", "1.0 kOhm 1% 0603", +0.80, -8.20, False, "0603", 0.0),
        ("R10", "Resistor_0603_QSPI_CS_PullUp_10K", "QSPI Flash CS# Pull-Up Resistor", "RC0603FR-0710KL", "10 kOhm 1% 0603", +21.50, -11.50, False, "0603", 0.0),
        ("R11", "Resistor_0603_BOOTSEL_Tap_1K", "BOOTSEL Test-Pad Series Resistor", "RC0603FR-071KL", "1.0 kOhm 1% 0603", +21.50, -8.50, False, "0603", 0.0),
        ("R12", "Resistor_0603_RP2040_RUN_PullUp_10K", "RP2040 RUN Reset Pull-Up Resistor", "RC0603FR-0710KL", "10 kOhm 1% 0603", +18.20, -11.50, False, "0603", 0.0),
        ("R13", "Resistor_0603_RGB_Data_Series_220R", "5V RGB Data Series Damping Resistor", "RC0603FR-07220RL", "220 Ohm 1% 0603", +34.50, -29.20, False, "0603", 90.0),
        ("R14", "Resistor_0603_RGB_Data_PullDown_10K", "RGB Shifter Input Pull-Down Resistor", "RC0603FR-0710KL", "10 kOhm 1% 0603", +29.50, -34.20, False, "0603", 0.0),
    ]
    for desig, p_name, vname, mpn, spec, px, py, is_cap, pkg, rot_z in top_passive_specs:
        passive_obj = _build_smd_passive(
            p_name, desig, px, py, Z_PCB_TOP_MM, mats, is_cap=is_cap, package=pkg, rot_z_deg=rot_z, mount_side="TOP",
        )
        register_component(
            passive_obj, registry, coll_leds_pass, mpn,
            "passive_capacitor" if is_cap else "passive_resistor",
            designator=desig, verbose_name=vname, value_or_spec=spec, subsystem="OwO Pad Passives",
            extra_props={"mount_side": "TOP", "package": pkg},
        )

    # Bottom-side per-LED 100 nF decoupling caps C21..C23 next to LED1..LED3
    for idx, kx in enumerate(PAD_KEY_XS_MM, start=1):
        desig = f"C{20 + idx}"
        cap_obj = _build_smd_passive(
            f"Decoupling_Cap_0603_PerKey_LED_0{idx}_100nF",
            desig, kx, PAD_Y_KEYS_MM - 8.20, Z_PCB_BOT_MM, mats,
            is_cap=True, package="0603", rot_z_deg=0.0, mount_side="BOTTOM",
        )
        register_component(
            cap_obj, registry, coll_leds_pass, "GRM188R71C104KA01D",
            "passive_capacitor_bottom",
            designator=desig,
            verbose_name=f"Per-Key LED{idx} Bypass Cap",
            value_or_spec="100 nF 16V X7R 0603 (Bottom Mount)",
            subsystem="OwO Pad Passives",
            extra_props={"mount_side": "BOTTOM", "package": "0603"},
        )
