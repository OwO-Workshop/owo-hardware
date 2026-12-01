"""Individual named PCB component builders for 2x1 OwO Pad (72.0 x 34.5 mm, Z = 7.30..8.90 mm).

Every single board component — active silicon, hot-swap sockets, USB-C receptacle,
Mill-Max 399 flat gold pogo target header, 12 MHz crystal, 7x dual-side SK6812MINI-E
RGB LEDs (3 bottom +Z per-key + 4 top -Z underglow), and individual 0603/0805 passives —
is built as its own standalone verbose-named multi-material mesh object under `OwO_Pad`:
  - `Pad_PCB`
  - `Pad_ICs_And_Silicon`
  - `Pad_Connectors_And_Sockets`
  - `Pad_LEDs_And_Passives`
"""

import math

import bpy

from pad_datums import (
    MM,
    MultiMaterialMeshBuilder,
    PAD_KEY_XS_MM,
    PAD_PCB_CENTER_Y_MM,
    PAD_PCB_D_MM,
    PAD_PCB_W_MM,
    PAD_SCREW_XY_MM,
    PAD_USBC_X_MM,
    PAD_USBC_Z_MM,
    PAD_Y_KEYS_MM,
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
    ("SK6812MINI_E_PerKey_LED_01", -19.05, PAD_Y_KEYS_MM - 5.05, "led_cyan", 0.0),
    ("SK6812MINI_E_PerKey_LED_02", 0.00, PAD_Y_KEYS_MM - 5.05, "led_cyan", 0.0),
    ("SK6812MINI_E_PerKey_LED_03", +19.05, PAD_Y_KEYS_MM - 5.05, "led_amber", 0.0),
]

UNDERGLOW_LED_SPECS = [
    ("SK6812MINI_E_Underglow_LED_01", +20.00, -34.20, "led_amber", 0.0),
    ("SK6812MINI_E_Underglow_LED_02", -20.00, -34.20, "led_cyan", 0.0),
    ("SK6812MINI_E_Underglow_LED_03", -32.80, -23.00, "led_cyan", 90.0),
    ("SK6812MINI_E_Underglow_LED_04", +32.80, -23.00, "led_amber", -90.0),
]


def _build_pad_main_pcb(mats):
    """Build 72.0 x 34.5 x 1.60 mm 4-layer ENIG FR-4 PCB (Z = 7.30..8.90 mm) with real cutouts."""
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
        mat=mats["pcb_green"],
    )
    z_mid = 0.5 * (Z_PCB_BOT_MM + Z_PCB_TOP_MM)

    # 4x M2 mounting holes
    for tag, sx, sy in PAD_SCREW_XY_MM:
        apply_boolean(
            pcb,
            make_cutter_cylinder(f"PCB_MountHole_{tag}", 2.30, 3.0, "Z", (sx, sy, z_mid), segs=16),
            "DIFFERENCE",
        )
    # 3x Cherry MX 5-pin center post & alignment peg holes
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
    # 7x reverse-mount SK6812MINI-E 3.40 x 3.00 mm milled PCB cutouts (3 per-key + 4 underglow)
    for led_name, lx, ly, _lmat, rot_deg in PER_KEY_LED_SPECS + UNDERGLOW_LED_SPECS:
        cw, cd = (3.00, 3.40) if abs(rot_deg) == 90.0 else (3.40, 3.00)
        apply_boolean(
            pcb,
            make_cutter_box(f"PCB_LED_Cut_{led_name}", (cw, cd, 3.0), (lx, ly, z_mid)),
            "DIFFERENCE",
        )
    finalize_cad_shading(pcb, 26.0)
    return pcb


def _build_ic_package(
    name,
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
    """Build one clean multi-material IC object (epoxy body + leads/pads + pin-1 dot)."""
    mb = MultiMaterialMeshBuilder(name)
    mb.add_box(
        (body_x_mm, body_y_mm, body_z_mm),
        (0.0, 0.0, body_z_mm * 0.5 + 0.05),
        bevel_mm=min(0.10, body_z_mm * 0.16),
        mat=body_mat,
    )
    # Pin-1 silkscreen orientation dot
    dot_d = max(0.32, min(body_x_mm, body_y_mm) * 0.14)
    mb.add_cylinder(
        dot_d, 0.05, "Z",
        (-body_x_mm * 0.30, -body_y_mm * 0.30, body_z_mm + 0.075),
        segs=12, mat=mats["pcb_silk"],
    )

    if lead_style == "QFN":
        # Perimeter QFN pads
        pad_ring_x = body_x_mm + 0.36
        pad_ring_y = body_y_mm + 0.36
        mb.add_box((pad_ring_x, 0.28, 0.08), (0.0, -body_y_mm * 0.5, 0.04), mat=mats["gold"])
        mb.add_box((pad_ring_x, 0.28, 0.08), (0.0, +body_y_mm * 0.5, 0.04), mat=mats["gold"])
        mb.add_box((0.28, pad_ring_y, 0.08), (-body_x_mm * 0.5, 0.0, 0.04), mat=mats["gold"])
        mb.add_box((0.28, pad_ring_y, 0.08), (+body_x_mm * 0.5, 0.0, 0.04), mat=mats["gold"])
        if has_thermal_pad:
            mb.add_box((body_x_mm * 0.48, body_y_mm * 0.48, 0.05), (0.0, 0.0, 0.025), mat=mats["gold"])
    elif lead_style in ("SOT", "SOP"):
        span_y = lead_span_y_mm if lead_span_y_mm is not None else (body_y_mm + (1.20 if lead_style == "SOT" else 2.60))
        lead_count_per_side = 4 if lead_style == "SOP" else 3
        pitch = body_x_mm / (lead_count_per_side + 0.4)
        lead_w = min(0.45, pitch * 0.48)
        lead_len = max(0.45, (span_y - body_y_mm) * 0.5)
        for i in range(lead_count_per_side):
            lx = (i - (lead_count_per_side - 1) * 0.5) * pitch
            for side in (-1.0, +1.0):
                ly = side * (body_y_mm * 0.5 + lead_len * 0.5)
                mb.add_box((lead_w, lead_len, 0.18), (lx, ly, 0.09), mat=mats["steel"])
    elif lead_style == "SOT583":
        # 8-pin perimeter leaded SOT-583 (TPS2116DRLR — strictly NO exposed center thermal pad!)
        span_y = lead_span_y_mm if lead_span_y_mm is not None else (body_y_mm + 0.50)
        lead_len = (span_y - body_y_mm) * 0.5
        for i in range(4):
            lx = (i - 1.5) * 0.50
            for side in (-1.0, +1.0):
                mb.add_box((0.22, lead_len, 0.14), (lx, side * (body_y_mm * 0.5 + lead_len * 0.5), 0.07), mat=mats["steel"])

    return mb.build(loc_xyz_mm=(x_mm, y_mm, z_pcb_top_mm), split_angle_deg=26.0)


def _build_usbc_receptacle(name, x_mm, y_mm, z_center_mm, mats):
    """Build GCT USB4105-GF-A 16-pin USB-C receptacle (8.94 x 7.35 x 3.16 mm) as one mesh."""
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
    cav = make_stadium_prism(
        f"{name}_CavCut",
        width_mm=8.34,
        height_mm=2.56,
        depth_mm=6.20,
        axis="Y",
        loc_xyz_mm=(x_mm, y_mm + 1.10, z_center_mm),
        segs=10,
    )
    apply_boolean(shell, cav, "DIFFERENCE")

    # Add inner PEEK tongue + 4x stainless PCB retention tabs via clean boolean union / single object
    mb_inner = MultiMaterialMeshBuilder(f"{name}_Inner")
    mb_inner.add_box((6.60, 5.20, 0.72), (0.0, 0.60, 0.0), bevel_mm=0.08, mat=mats["insulator"])
    for sx in (-4.40, +4.40):
        for sy in (-2.40, +2.00):
            mb_inner.add_box((0.50, 1.40, 1.25), (sx, sy, -1.20), mat=mats["steel"])
    inner_obj = mb_inner.build(loc_xyz_mm=(x_mm, y_mm, z_center_mm))

    # Join inner details directly into shell so USB4105 stays ONE clean selectable component
    bpy.context.scene.collection.objects.link(shell)
    bpy.context.scene.collection.objects.link(inner_obj)
    bpy.ops.object.select_all(action="DESELECT")
    shell.select_set(True)
    inner_obj.select_set(True)
    bpy.context.view_layer.objects.active = shell
    bpy.ops.object.join()
    bpy.context.scene.collection.objects.unlink(shell)
    finalize_cad_shading(shell, 32.0)
    return shell


def _build_mill_max_399_pogo_target(name, x_mm, y_mm, z_pogo_mm, mats):
    """Build Mill-Max 399-10-104-10-008000 (MM #1940 flat gold target header, Z_pogo = 11.44 mm)."""
    mb = MultiMaterialMeshBuilder(name)
    # 4-pin 2.54 mm pitch PEEK insulator (10.16 x 2.54 x 2.794 mm)
    mb.add_box((10.16, 2.54, 2.794), (0.0, 0.0, 0.0), bevel_mm=0.12, mat=mats["insulator"])
    # 4x flat gold #1940 target faces (Ø1.829 mm) + right-angle through-hole tails to Z = 5.70 mm
    tail_bot_local = (Z_PCB_TOP_MM - 3.20) - z_pogo_mm  # 5.70 - 11.44 = -5.74 mm
    tail_len = abs(tail_bot_local)
    for px in POGO_PIN_XS_MM:
        mb.add_cylinder(1.829, 1.75, "Y", (px, 1.50, 0.0), segs=20, bevel_mm=0.06, mat=mats["gold"])
        mb.add_cylinder(0.60, tail_len, "Z", (px, -0.80, tail_bot_local * 0.5), segs=12, mat=mats["gold"])
        mb.add_box((0.60, 1.40, 0.60), (px, -0.35, 0.0), mat=mats["gold"])
    return mb.build(loc_xyz_mm=(x_mm, y_mm, z_pogo_mm), split_angle_deg=30.0)


def _build_kailh_hotswap_socket(name, kx_mm, ky_mm, z_pcb_bot_mm, mats):
    """Build underside Kailh CPG151101S11 5-pin MX hot-swap socket (1.85 mm below PCB bottom)."""
    mb = MultiMaterialMeshBuilder(name)
    # Angled dark plastic socket housing (9.55 x 4.65 x 1.85 mm)
    mb.add_box(
        (9.55, 4.65, 1.85),
        (-0.60, 0.0, -1.85 * 0.5),
        rot_euler=(0.0, 0.0, math.radians(18.0)),
        bevel_mm=0.25,
        mat=mats["kailh_socket"],
    )
    # Left and right gold SMD solder wings
    mb.add_box((2.40, 2.20, 0.60), (-5.80, -1.40, -0.30), mat=mats["gold"])
    mb.add_box((2.40, 2.20, 0.60), (+4.60, +1.40, -0.30), mat=mats["gold"])
    return mb.build(loc_xyz_mm=(kx_mm, ky_mm + 3.80, z_pcb_bot_mm), split_angle_deg=28.0)


def _build_sk6812_led(name, x_mm, y_mm, mount_side, emit_mat, mats, rot_z_deg=0.0):
    """Build a reverse-mount SK6812MINI-E (3.20 x 2.80 x 1.78 mm) on TOP (-Z emit) or BOTTOM (+Z emit)."""
    mb = MultiMaterialMeshBuilder(name)
    if mount_side == "BOTTOM":
        # Soldered on PCB bottom (Z = 7.30), drops +1.20 mm UP through PCB cutout shining +Z!
        z_anchor = Z_PCB_BOT_MM
        mb.add_box((5.60, 2.20, 0.42), (0.0, 0.0, -0.21), bevel_mm=0.04, mat=mats["gold"])
        mb.add_box((3.20, 2.80, 1.18), (0.0, 0.0, +0.59), bevel_mm=0.08, mat=mats["led_ceramic"])
        mb.add_cylinder(1.70, 0.24, "Z", (0.0, 0.0, +1.15), segs=16, mat=emit_mat)
    else:
        # Soldered on PCB top (Z = 8.90), drops -1.20 mm DOWN through PCB cutout shining -Z into Diffuser Rim!
        z_anchor = Z_PCB_TOP_MM
        mb.add_box((5.60, 2.20, 0.42), (0.0, 0.0, +0.21), bevel_mm=0.04, mat=mats["gold"])
        mb.add_box((3.20, 2.80, 1.18), (0.0, 0.0, -0.59), bevel_mm=0.08, mat=mats["led_ceramic"])
        mb.add_cylinder(1.70, 0.24, "Z", (0.0, 0.0, -1.15), segs=16, mat=emit_mat)
    return mb.build(
        loc_xyz_mm=(x_mm, y_mm, z_anchor),
        rot_euler=(0.0, 0.0, math.radians(rot_z_deg)),
        split_angle_deg=28.0,
    )


def _build_crystal_3225(name, x_mm, y_mm, z_pcb_top_mm, mats):
    """Build Abracon ABM8-12.000MHZ-B2-T SMD-3225 crystal (3.20 x 2.50 x 0.80 mm)."""
    mb = MultiMaterialMeshBuilder(name)
    mb.add_box((3.20, 2.50, 0.30), (0.0, 0.0, 0.15), bevel_mm=0.05, mat=mats["ic_epoxy"])
    mb.add_box((3.00, 2.30, 0.50), (0.0, 0.0, 0.55), bevel_mm=0.08, mat=mats["rf_shield"])
    for sx in (-1.20, +1.20):
        for sy in (-0.95, +0.95):
            mb.add_box((0.75, 0.55, 0.08), (sx, sy, 0.04), mat=mats["gold"])
    return mb.build(loc_xyz_mm=(x_mm, y_mm, z_pcb_top_mm), split_angle_deg=26.0)


def _build_smd_passive(name, x_mm, y_mm, z_pcb_top_mm, mats, is_cap=True, package="0603", rot_z_deg=0.0):
    """Build an individual 0603 or 0805 MLCC capacitor or thick-film resistor."""
    if package == "0805":
        body_l, body_w, body_h, cap_l = 1.25, 1.25, 1.15, 0.42
    else:
        body_l, body_w, body_h, cap_l = 0.96, 0.80, 0.68, 0.32
    body_mat = mats["mlcc_tan"] if is_cap else mats["resistor_body"]
    mb = MultiMaterialMeshBuilder(name)
    mb.add_box((body_l, body_w, body_h), (0.0, 0.0, body_h * 0.5), bevel_mm=0.05, mat=body_mat)
    end_x = body_l * 0.5 + cap_l * 0.5 - 0.02
    for side in (-1.0, +1.0):
        mb.add_box((cap_l, body_w + 0.04, body_h + 0.04), (side * end_x, 0.0, body_h * 0.5), bevel_mm=0.04, mat=mats["steel"])
    return mb.build(
        loc_xyz_mm=(x_mm, y_mm, z_pcb_top_mm),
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
    register_component(pcb, registry, coll_pcb, "OWO-PAD-PCB-001", "pcb_bare")

    # 2. Active Silicon (all 8 BOM ICs at 1:1 datasheet dimensions!)
    ic_specs = [
        (
            "RP2040_Microcontroller", "SC0914(7)",
            7.00, 7.00, 0.85, +12.50, -7.80, "ic_epoxy", "QFN", None, True,
        ),
        (
            "GigaDevice_GD25Q16ESIGR_QSPI_Flash", "GD25Q16ESIGR",
            5.28, 5.28, 2.00, +24.20, -7.80, "ic_epoxy", "SOP", 7.90, False,
        ),
        (
            "TPS2116DRLR_Dual_Power_Mux", "TPS2116DRLR",
            2.10, 1.60, 0.60, -11.50, -8.50, "ic_power", "SOT583", 2.10, False,
        ),
        (
            "TS3USB221ARSER_USB_Data_Mux", "TS3USB221ARSER",
            2.00, 1.50, 0.55, -17.50, -8.50, "ic_power", "QFN", None, False,
        ),
        (
            "TPS7A2033PDBVR_System_3V3_LDO", "TPS7A2033PDBVR",
            2.90, 1.60, 1.15, +31.80, -19.20, "ic_power", "SOT", 2.80, False,
        ),
        (
            "USBLC6_2SC6_USBC_ESD_Protection", "USBLC6-2SC6",
            2.90, 1.60, 1.10, PAD_USBC_X_MM, -10.20, "ic_epoxy", "SOT", 2.80, False,
        ),
        (
            "USBLC6_2SC6_Pogo_ESD_Protection", "USBLC6-2SC6",
            2.90, 1.60, 1.10, -5.50, -8.50, "ic_epoxy", "SOT", 2.80, False,
        ),
        (
            "SN74LV1T34DBVR_RGB_Level_Shifter", "SN74LV1T34DBVR",
            2.90, 1.60, 1.15, +31.80, -25.80, "ic_power", "SOT", 2.80, False,
        ),
    ]
    for name, mpn, bx, by, bz, x_mm, y_mm, mat_k, style, span_y, has_ep in ic_specs:
        ic_obj = _build_ic_package(
            name, bx, by, bz, x_mm, y_mm, Z_PCB_TOP_MM, mats[mat_k], mats,
            lead_style=style, lead_span_y_mm=span_y, has_thermal_pad=has_ep,
        )
        register_component(
            ic_obj, registry, coll_ics, mpn, "active_ic",
            extra_props={"mount_side": "TOP", "has_thermal_pad": has_ep},
        )

    # 3. Connectors & Underside Kailh Hot-Swap Sockets
    for idx, kx in enumerate(PAD_KEY_XS_MM, start=1):
        sock = _build_kailh_hotswap_socket(
            f"Kailh_CPG151101S11_HotSwap_Socket_0{idx}", kx, PAD_Y_KEYS_MM, Z_PCB_BOT_MM, mats,
        )
        register_component(
            sock, registry, coll_conns, "CPG151101S11", "hotswap_socket",
            extra_props={"mount_side": "BOTTOM"},
        )

    usbc = _build_usbc_receptacle(
        "GCT_USB4105_Standalone_USBC_Receptacle",
        PAD_USBC_X_MM,
        -4.18,
        PAD_USBC_Z_MM,
        mats,
    )
    register_component(
        usbc, registry, coll_conns, "USB4105-GF-A", "connector",
        extra_props={"mount_side": "TOP", "port_role": "standalone_usbc"},
    )

    pogo = _build_mill_max_399_pogo_target(
        "Mill_Max_399_Flat_Pogo_Target_Header",
        0.00,
        -2.40,
        Z_POGO_CENTER_MM,
        mats,
    )
    register_component(
        pogo, registry, coll_conns, "399-10-104-10-008000", "connector",
        extra_props={"mount_side": "TOP", "target_pin_series": "MM-1940"},
    )

    # 4. 12.000 MHz Crystal + 7x Dual-Side SK6812MINI-E RGB LEDs
    xtal = _build_crystal_3225("Abracon_12MHz_RP2040_Crystal", +4.20, -8.20, Z_PCB_TOP_MM, mats)
    register_component(
        xtal, registry, coll_leds_pass, "ABM8-12.000MHZ-B2-T", "crystal",
        extra_props={"mount_side": "TOP"},
    )

    for led_name, lx, ly, lmat_key, rot_deg in PER_KEY_LED_SPECS:
        led_obj = _build_sk6812_led(led_name, lx, ly, "BOTTOM", mats[lmat_key], mats, rot_z_deg=rot_deg)
        register_component(
            led_obj, registry, coll_leds_pass, "SK6812MINI-E", "rgb_led_perkey",
            extra_props={"mount_side": "BOTTOM", "emit_direction": "+Z"},
        )

    for led_name, lx, ly, lmat_key, rot_deg in UNDERGLOW_LED_SPECS:
        led_obj = _build_sk6812_led(led_name, lx, ly, "TOP", mats[lmat_key], mats, rot_z_deg=rot_deg)
        register_component(
            led_obj, registry, coll_leds_pass, "SK6812MINI-E", "rgb_led_underglow",
            extra_props={"mount_side": "TOP", "emit_direction": "-Z"},
        )

    # 5. Individual Named 0603 / 0805 Decoupling Capacitors & Critical Resistors
    passive_specs = [
        # (name, mpn, x_mm, y_mm, is_cap, package, rot_z)
        ("Bulk_Cap_0805_5V_SYS_22uF", "GRM21BR61A226ME51L", -11.50, -5.20, True, "0805", 0.0),
        ("Decoupling_Cap_0603_TPS2116_VIN1_10uF", "GRM188R61A106ME69D", -14.50, -5.20, True, "0603", 0.0),
        ("Decoupling_Cap_0603_TPS2116_VIN2_10uF", "GRM188R61A106ME69D", -8.50, -5.20, True, "0603", 0.0),
        ("Decoupling_Cap_0603_USBLC6_USBC_100nF", "GRM188R71C104KA01D", -23.60, -10.20, True, "0603", 0.0),
        ("Decoupling_Cap_0603_USBLC6_Pogo_100nF", "GRM188R71C104KA01D", -5.50, -5.20, True, "0603", 0.0),
        ("Decoupling_Cap_0603_TS3USB221A_VCC_100nF", "GRM188R71C104KA01D", -17.50, -5.20, True, "0603", 0.0),
        ("Decoupling_Cap_0603_RP2040_IOVDD_01_100nF", "GRM188R71C104KA01D", +10.20, -3.40, True, "0603", 0.0),
        ("Decoupling_Cap_0603_RP2040_IOVDD_02_100nF", "GRM188R71C104KA01D", +14.80, -3.40, True, "0603", 0.0),
        ("Decoupling_Cap_0603_RP2040_VREG_IN_1uF", "GRM188R61A105KA61D", +10.20, -12.60, True, "0603", 0.0),
        ("Decoupling_Cap_0603_RP2040_DVDD_1uF", "GRM188R61A105KA61D", +14.80, -12.60, True, "0603", 0.0),
        ("Decoupling_Cap_0603_GD25Q16E_VCC_100nF", "GRM188R71C104KA01D", +29.50, -7.80, True, "0603", 90.0),
        ("Decoupling_Cap_0603_TPS7A2033_IN_1uF", "GRM188R61A105KA61D", +31.80, -15.80, True, "0603", 0.0),
        ("Decoupling_Cap_0603_TPS7A2033_OUT_2u2F", "GRM188R61A225KE34D", +31.80, -22.20, True, "0603", 0.0),
        ("Decoupling_Cap_0603_SN74LV1T34_VCC_100nF", "GRM188R71C104KA01D", +31.80, -29.20, True, "0603", 0.0),
        ("Crystal_Load_Cap_0603_12MHz_C1_27pF", "GRM1885C1H270JA01D", +3.00, -5.20, True, "0603", 0.0),
        ("Crystal_Load_Cap_0603_12MHz_C2_27pF", "GRM1885C1H270JA01D", +5.80, -5.20, True, "0603", 0.0),
        ("Resistor_0603_USBC_CC1_5K1", "RC0603FR-075K1L", -32.20, -7.80, False, "0603", 90.0),
        ("Resistor_0603_USBC_CC2_5K1", "RC0603FR-075K1L", -32.20, -10.40, False, "0603", 90.0),
        ("Resistor_0603_TPS2116_PR1_330K", "RC0603FR-07330KL", -13.00, -11.40, False, "0603", 0.0),
        ("Resistor_0603_TPS2116_PR1_100K", "RC0603FR-07100KL", -10.00, -11.40, False, "0603", 0.0),
        ("Resistor_0603_RP2040_USB_DP_27R4", "RC0603FR-0727R4L", +6.50, -11.40, False, "0603", 0.0),
        ("Resistor_0603_RP2040_USB_DM_27R4", "RC0603FR-0727R4L", +3.50, -11.40, False, "0603", 0.0),
        ("Resistor_0603_RGB_Data_Series_220R", "RC0603FR-07220RL", +29.50, -25.80, False, "0603", 90.0),
    ]
    for p_name, mpn, px, py, is_cap, pkg, rot_z in passive_specs:
        p_obj = _build_smd_passive(p_name, px, py, Z_PCB_TOP_MM, mats, is_cap=is_cap, package=pkg, rot_z_deg=rot_z)
        register_component(
            p_obj, registry, coll_leds_pass, mpn,
            "passive_capacitor" if is_cap else "passive_resistor",
            extra_props={"mount_side": "TOP", "package": pkg},
        )
