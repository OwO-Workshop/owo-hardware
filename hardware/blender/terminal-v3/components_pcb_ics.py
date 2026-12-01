"""Individual named PCB, active IC, connector, LED, crystal, and passive components.

Builds the bare 70.0 x 48.0 x 1.60 mm 4-layer ENIG OwO Terminal S1-Audio (V3)
motherboard (Z = 7.30-8.90 mm) plus EVERY single IC, inductor, crystal, connector,
reverse-mount SK6812MINI-E LED, 0805 audio bulk MLCC, and local 0603 decoupling/bias
passive as its own independent, verbose plain-English named Blender mesh object.
"""

import math

from datums import (
    HALL_SENSOR_X_MM,
    HALL_SENSOR_Y_MM,
    PACKAGE_DIMS_MM,
    PCB_CENTER_Y_MM,
    PCB_CORNER_RADIUS_MM,
    PCB_DEPTH_MM,
    PCB_SCREW_COORDS_XY_MM,
    PCB_WIDTH_MM,
    PCB_Z_BOTTOM_MM,
    PCB_Z_TOP_MM,
    REAR_USBC_X_OFFSETS_MM,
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
    make_stadium_prism,
    recenter_object_origin,
)

# 6x reverse-mount SK6812MINI-E underglow LEDs aligned to coplanar Z = 4.5-6.7 Diffuser Rim
UNDERGLOW_LED_PLACEMENTS = (
    ("SK6812MINI_E_Underglow_LED_01", -32.2, 15.0, "led_cyan", 90.0),
    ("SK6812MINI_E_Underglow_LED_02", -32.2, 43.0, "led_cyan", 90.0),
    ("SK6812MINI_E_Underglow_LED_03", -23.5, 51.4, "led_cyan", 0.0),
    ("SK6812MINI_E_Underglow_LED_04", +32.2, 16.0, "led_amber", -90.0),
    ("SK6812MINI_E_Underglow_LED_05", +32.2, 30.0, "led_amber", -90.0),
    ("SK6812MINI_E_Underglow_LED_06", +23.5, 51.4, "led_amber", 0.0),
)

# Individual 0805 & 0603 decoupling capacitors, bulk caps, and precision bias/CC resistors
# Placed directly adjacent to each IC power/bias pin (PCB Layout Rule 1) with clean XY separation.
PASSIVE_PLACEMENTS = (
    # 2x 22 uF 10V 0805 audio bulk MLCCs right next to MAX98357AETE
    ("Audio_Bulk_Capacitor_22uF_0805_01", "GRM21BR61A226ME44L", +18.5, 43.2, "0805", True, 0.0),
    ("Audio_Bulk_Capacitor_22uF_0805_02", "GRM21BR61A226ME44L", +21.5, 43.2, "0805", True, 0.0),
    # 2x 22 uF 10V 0805 TPS562201 buck output bulk MLCCs + 1x Port 1 VBUS holdup
    ("Buck_Output_Bulk_Capacitor_22uF_0805_01", "GRM21BR61A226ME44L", +25.2, 33.8, "0805", True, 0.0),
    ("Buck_Output_Bulk_Capacitor_22uF_0805_02", "GRM21BR61A226ME44L", +25.2, 31.2, "0805", True, 0.0),
    ("Port1_Switch_Output_Capacitor_22uF_0805", "GRM21BR61A226ME44L", +25.2, 48.0, "0805", True, 0.0),
    # ESP32-S3 local 10 uF + 100 nF decoupling at Pin 2 (3V3)
    ("ESP32_Power_Decoupling_Capacitor_10uF_0603", "GRM188R61A106ME69D", -7.2, 34.5, "0603", True, 90.0),
    ("ESP32_HighFreq_Bypass_Capacitor_100nF_0603", "GRM188R71C104KA01D", -7.2, 31.8, "0603", True, 90.0),
    # USB2514BI local decoupling (VDD33, PLLFILT, CRFILT) + 12.0 kOhm 1% RBIAS
    ("USB_Hub_Core_Bulk_Capacitor_4p7uF_0603", "GRM188R61A475KE15D", -4.8, 43.2, "0603", True, 90.0),
    ("USB_Hub_PLLFILT_Capacitor_1uF_0603", "GRM188R71A105KA61D", +4.8, 39.2, "0603", True, 0.0),
    ("USB_Hub_CRFILT_Capacitor_1uF_0603", "GRM188R71A105KA61D", +1.8, 38.6, "0603", True, 0.0),
    ("USB_Hub_RBIAS_Precision_Resistor_12k_0603", "RC0603FR-0712KL", +7.4, 39.2, "0603", False, 0.0),
    # CP2102N decoupling + mandatory VBUS divider (33.0 kOhm / 49.9 kOhm)
    ("CP2102N_Power_Decoupling_Capacitor_1uF_0603", "GRM188R71A105KA61D", -14.0, 38.8, "0603", True, 0.0),
    ("CP2102N_VBUS_Divider_Resistor_Top_0603", "RC0603FR-0733KL", -17.8, 43.4, "0603", False, 90.0),
    ("CP2102N_VBUS_Divider_Resistor_Bottom_0603", "RC0603FR-0749K9L", -17.8, 40.6, "0603", False, 90.0),
    # LM27762 display PMIC flying cap + ELVDD/ELVSS 10 uF output caps
    ("LM27762_Flying_Capacitor_1uF_0603", "GRM188R71A105KA61D", +0.8, 31.8, "0603", True, 90.0),
    ("LM27762_ELVDD_Output_Capacitor_10uF_0603", "GRM188R61A106ME69D", -2.5, 28.4, "0603", True, 0.0),
    ("LM27762_ELVSS_Output_Capacitor_10uF_0603", "GRM188R61A106ME69D", +1.2, 28.4, "0603", True, 0.0),
    # TPS562201 input decoupling + Display 3.3V LDO output cap + Audio HF bypass
    ("Buck_Input_Decoupling_Capacitor_4p7uF_0603", "GRM188R61A475KE15D", +10.2, 32.5, "0603", True, 90.0),
    ("Display_LDO_Output_Capacitor_10uF_0603", "GRM188R61A106ME69D", +10.2, 25.0, "0603", True, 90.0),
    ("Audio_Amp_HighFreq_Bypass_Capacitor_100nF_0603", "GRM188R71C104KA01D", +15.8, 36.2, "0603", True, 0.0),
    # Port 4 Pogo switch output cap + DRV5032 Hall bypass + SN74LV1T34 bypass
    ("Port4_Switch_Output_Capacitor_10uF_0603", "GRM188R61A106ME69D", +7.5, 10.2, "0603", True, 0.0),
    ("Hall_Sensor_Decoupling_Capacitor_100nF_0603", "GRM188R71C104KA01D", +23.8, 7.8, "0603", True, 0.0),
    ("RGB_Shifter_Decoupling_Capacitor_100nF_0603", "GRM188R71C104KA01D", +26.4, 22.0, "0603", True, 90.0),
    # Independent USB-C CC1/CC2 resistors (5.1 kOhm upstream Rd, 56 kOhm Port 1 Rp)
    ("Upstream_USBC_CC1_Resistor_5k1_0603", "RC0603FR-075K1L", -7.8, 51.0, "0603", False, 0.0),
    ("Upstream_USBC_CC2_Resistor_5k1_0603", "RC0603FR-075K1L", -7.8, 48.6, "0603", False, 0.0),
    ("Port1_USBC_CC1_Resistor_56k_0603", "RC0603FR-0756KL", +7.8, 51.0, "0603", False, 0.0),
    ("Port1_USBC_CC2_Resistor_56k_0603", "RC0603FR-0756KL", +7.8, 48.6, "0603", False, 0.0),
)


def _register_board_component(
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


def _build_bare_motherboard_pcb(mats, coll):
    """Bare 70.0 x 48.0 x 1.60 mm 4-layer matte-black ENIG motherboard PCB (Z = 7.30-8.90 mm)."""
    pcb = make_chamfered_slab(
        "Terminal_Motherboard_Four_Layer_PCB",
        width=PCB_WIDTH_MM,
        depth=PCB_DEPTH_MM,
        z0=PCB_Z_BOTTOM_MM,
        z1=PCB_Z_TOP_MM,
        radius=PCB_CORNER_RADIUS_MM,
        chamfer_bot=0.08,
        chamfer_top=0.08,
        center_y=PCB_CENTER_Y_MM,
        mat=mats["pcb_black"],
        coll=coll,
    )
    # 4x M2.5 mounting holes
    for idx, (sx, sy) in enumerate(PCB_SCREW_COORDS_XY_MM):
        apply_boolean(
            pcb,
            make_cylinder(f"Tmp_PCBHole_{idx}", 2.7, 3.0, axis="Z", loc_xyz=(sx, sy, 8.1), segs=16, coll=coll),
            "DIFFERENCE",
        )
    # 6x milled 3.40 x 3.00 mm reverse-mount cutouts for SK6812MINI-E underglow LEDs
    for idx, (_, lx, ly, _, rot_z) in enumerate(UNDERGLOW_LED_PLACEMENTS):
        sx, sy = (3.0, 3.4) if abs(rot_z) > 45.0 else (3.4, 3.0)
        apply_boolean(
            pcb,
            make_box(f"Tmp_LEDCutout_{idx}", (sx, sy, 3.0), (lx, ly, 8.1), coll=coll),
            "DIFFERENCE",
        )

    # Bake surface copper traces, -X RF keepout visual cue, ENIG rings, and 3x bench pads onto board mesh
    overlay = CompositeMeshBuilder("Tmp_PCBOverlay")
    # -X 9.5 x 23.0 mm antenna copper-free keepout visual zone
    overlay.add_box((9.0, 21.0, 0.02), (-30.0, 28.0, PCB_Z_TOP_MM + 0.01), mats["pcb_keepout"])
    # Modular sub-block silkscreen dividers
    overlay.add_box((62.0, 0.30, 0.02), (0.0, 37.5, PCB_Z_TOP_MM + 0.01), mats["pcb_silk"])
    overlay.add_box((0.30, 27.0, 0.02), (+9.2, 23.5, PCB_Z_TOP_MM + 0.01), mats["pcb_silk"])
    # Differential USB, QSPI, and power bus traces
    for size_xyz, loc_xyz in (
        ((0.85, 8.5, 0.02), (-14.0, 48.0, PCB_Z_TOP_MM + 0.01)),
        ((0.85, 8.5, 0.02), (+14.0, 48.0, PCB_Z_TOP_MM + 0.01)),
        ((0.85, 13.0, 0.02), (0.0, 14.5, PCB_Z_TOP_MM + 0.01)),
        ((11.5, 1.3, 0.02), (-5.5, 24.0, PCB_Z_TOP_MM + 0.01)),
        ((22.0, 0.8, 0.02), (+6.0, 36.2, PCB_Z_TOP_MM + 0.01)),
    ):
        overlay.add_box(size_xyz, loc_xyz, mats["pcb_trace"])
    # 3x internal bench recovery pads (GND / EN / GPIO0) in gold ENIG (0.035 mm 1-oz copper)
    for rx in (+16.5, +19.5, +22.5):
        overlay.add_cylinder(1.5, 0.035, (rx, 15.8, PCB_Z_TOP_MM + 0.0175), mats["gold"], axis="Z", segs=14)
    overlay_obj = overlay.build(coll)

    # Join overlay cleanly into the single Terminal_Motherboard_Four_Layer_PCB object
    import bpy

    bpy.ops.object.select_all(action="DESELECT")
    pcb.select_set(True)
    overlay_obj.select_set(True)
    bpy.context.view_layer.objects.active = pcb
    bpy.ops.object.join()

    finalize_cad_shading(pcb, 26.0)
    return recenter_object_origin(pcb)


def _build_esp32_module(mats, coll):
    """Espressif ESP32-S3-WROOM-1-N16R8 (25.5 x 18.0 x 3.10 mm) with -X gold meander antenna."""
    d = PACKAGE_DIMS_MM["ESP32_S3_WROOM_1_N16R8"]
    cx, cy = -21.75, 28.00
    builder = CompositeMeshBuilder("ESP32_S3_WROOM_1_N16R8_Module")
    # Module dark substrate
    builder.add_box((d["x"], d["y"], d["pcb_z"]), (0.0, 0.0, d["pcb_z"] * 0.5), mats["esp_pcb"], bevel=0.06)
    # Brushed metal RF shield can on +X side of module
    shield_x = d["x"] * 0.5 - d["shield_x"] * 0.5
    shield_h = d["z"] - d["pcb_z"]
    builder.add_box(
        (d["shield_x"], d["shield_y"], shield_h),
        (shield_x, 0.0, d["pcb_z"] + shield_h * 0.5),
        mats["rf_shield"],
        bevel=0.18,
    )
    # Gold meander PCB antenna overhanging the -X copper keepout zone
    ant_x = -d["x"] * 0.5 + d["antenna_x"] * 0.5
    for k in range(5):
        builder.add_box((5.8, 1.1, 0.08), (ant_x, -6.0 + k * 3.0, d["pcb_z"] + 0.04), mats["gold"])
    return builder.build(coll, loc_xyz=(cx, cy, PCB_Z_TOP_MM))


def _build_ic_package(name, pkg_key, x_mm, y_mm, body_mat, mats, coll):
    """Atomic multi-material QFN/WSON/SOT IC package with Pin-1 dot and pads/leads."""
    d = PACKAGE_DIMS_MM[pkg_key]
    sx, sy, sz = d["x"], d["y"], d["z"]
    style = d["style"]

    builder = CompositeMeshBuilder(name)
    builder.add_box((sx, sy, sz), (0.0, 0.0, sz * 0.5), body_mat, bevel=min(0.10, sz * 0.16))
    builder.add_cylinder(
        max(0.32, min(sx, sy) * 0.14),
        0.05,
        (-sx * 0.28, -sy * 0.28, sz + 0.025),
        mats["pcb_silk"],
        axis="Z",
        segs=10,
    )
    if style == "QFN":
        builder.add_box((sx + 0.40, sy + 0.40, 0.06), (0.0, 0.0, 0.03), mats["gold"])
    else:
        span_y = d.get("lead_span_y", sy + 1.1)
        builder.add_box((sx * 0.85, span_y, 0.16), (0.0, 0.0, 0.08), mats["steel"])
    return builder.build(coll, loc_xyz=(x_mm, y_mm, PCB_Z_TOP_MM))


def _build_buck_inductor(mats, coll):
    """TDK SPM4020T-3R3M-LR (4.40 x 4.10 x 2.00 mm) shielded metal-composite power inductor."""
    d = PACKAGE_DIMS_MM["TDK_SPM4020T_3R3M"]
    builder = CompositeMeshBuilder("TDK_SPM4020T_3R3M_Buck_Inductor")
    builder.add_box((d["x"], d["y"], d["z"]), (0.0, 0.0, d["z"] * 0.5), mats["ic_ferrite"], bevel=0.22)
    builder.add_box((d["x"] + 0.12, d["y"] * 0.65, 0.42), (0.0, 0.0, 0.21), mats["steel"])
    return builder.build(coll, loc_xyz=(+21.0, 32.5, PCB_Z_TOP_MM))


def _build_hub_crystal(mats, coll):
    """Abracon ABM8-24.000MHZ-B2-T SMD-3225 (3.20 x 2.50 x 0.80 mm) crystal."""
    d = PACKAGE_DIMS_MM["ABRACON_ABM8_24MHZ"]
    builder = CompositeMeshBuilder("Abracon_24MHz_USB_Hub_Crystal")
    builder.add_box((d["x"], d["y"], 0.24), (0.0, 0.0, 0.12), mats["esp_pcb"])
    builder.add_box((d["x"] - 0.16, d["y"] - 0.16, d["z"] - 0.24), (0.0, 0.0, 0.24 + (d["z"] - 0.24) * 0.5), mats["rf_shield"], bevel=0.08)
    return builder.build(coll, loc_xyz=(+6.4, 43.2, PCB_Z_TOP_MM))


def _build_hirose_zif(mats, coll):
    """Hirose FH35C-45S-0.3SHW(50) 45-pin 0.3 mm ZIF display FPC connector."""
    d = PACKAGE_DIMS_MM["HIROSE_FH35C_45S"]
    builder = CompositeMeshBuilder("Hirose_FH35C_45Pin_Display_ZIF_Connector")
    builder.add_box((d["x"], d["y"], d["z"]), (0.0, 0.0, d["z"] * 0.5), mats["zif_cream"], bevel=0.08)
    builder.add_box((d["x"] - 0.6, 1.3, 0.25), (0.0, +1.1, d["z"] + 0.08), mats["ic_epoxy"])
    builder.add_box((d["pad_span_x"], 0.8, 0.12), (0.0, -2.1, 0.06), mats["gold"])
    return builder.build(coll, loc_xyz=(+0.5, 21.8, PCB_Z_TOP_MM))


def _build_usbc_receptacle(name, x_mm, mats, coll):
    """Atomic GCT USB4105-GF-A 16-pin stainless USB-C receptacle (8.94 x 7.35 x 3.16 mm)."""
    d = PACKAGE_DIMS_MM["GCT_USB4105_GF_A"]
    y_center = 54.0 + d["rear_overhang"] - d["y"] * 0.5  # 51.825 mm -> mouth at 55.50 mm

    shell = make_stadium_prism(
        name,
        width=d["x"],
        height=d["z"],
        depth=d["y"],
        axis="Y",
        loc_xyz=(x_mm, y_center, Z_USBC_MM),
        segs=10,
        bevel=0.12,
        mat=mats["steel"],
        coll=coll,
    )
    apply_boolean(
        shell,
        make_stadium_prism(
            "Tmp_USBCCavity",
            width=d["inner_w"],
            height=d["inner_h"],
            depth=d["y"] - 0.9,
            axis="Y",
            loc_xyz=(x_mm, y_center + 0.9, Z_USBC_MM),
            segs=10,
            coll=coll,
        ),
        "DIFFERENCE",
    )

    tongue_builder = CompositeMeshBuilder("Tmp_USBCTongue")
    tongue_builder.add_box((6.6, 5.2, 0.72), (x_mm, y_center + 0.6, Z_USBC_MM), mats["insulator"], bevel=0.06)
    tongue_obj = tongue_builder.build(coll)

    import bpy

    bpy.ops.object.select_all(action="DESELECT")
    shell.select_set(True)
    tongue_obj.select_set(True)
    bpy.context.view_layer.objects.active = shell
    bpy.ops.object.join()

    finalize_cad_shading(shell, 32.0)
    return recenter_object_origin(shell)


def _build_mill_max_pogo_header(mats, coll):
    """Mill-Max 829-22-004-20-001101 direct-solder 4-pin R/A spring pogo header (Z_pogo=11.44 mm)."""
    d = PACKAGE_DIMS_MM["MILL_MAX_829"]
    y_rear = 7.80
    ins_d = d["insulator_y"]
    ins_y_c = y_rear - ins_d * 0.5
    tail_bot = PCB_Z_TOP_MM - d["tail_depth_below_pcb_top"]  # Z = 5.85 mm (clears Z=4.20 brass pocket!)

    builder = CompositeMeshBuilder("Mill_Max_829_Spring_Pogo_Header")
    builder.add_box(
        (d["x"], ins_d, d["insulator_z"]),
        (0.0, ins_y_c, PCB_Z_TOP_MM + d["insulator_z"] * 0.5),
        mats["insulator"],
        bevel=0.14,
    )
    for px in (-3.81, -1.27, +1.27, +3.81):
        builder.add_cylinder(0.65, Z_POGO_MM - tail_bot, (px, y_rear - 0.5, 0.5 * (Z_POGO_MM + tail_bot)), mats["gold"], axis="Z", segs=12)
        barrel_len = 2.60
        builder.add_cylinder(1.45, barrel_len, (px, ins_y_c - ins_d * 0.5 - barrel_len * 0.5, Z_POGO_MM), mats["gold"], axis="Y", segs=16)
        tip_len = max(0.8, d["mid_stroke_reach_y"] - ins_d - barrel_len)
        builder.add_cylinder(
            d["plunger_dia"],
            tip_len,
            (px, y_rear - d["mid_stroke_reach_y"] + tip_len * 0.5, Z_POGO_MM),
            mats["gold"],
            axis="Y",
            segs=14,
            bevel=0.22,
        )
    return builder.build(coll)


def _build_jst_speaker_header(mats, coll):
    """Right-angle JST SM02B-GHS-TB 2-pin speaker header (4.25 mm H -> Z = 13.15 mm)."""
    d = PACKAGE_DIMS_MM["JST_SM02B_GHS_TB"]
    builder = CompositeMeshBuilder("JST_SM02B_GHS_Speaker_Header")
    builder.add_box((d["x"], d["y"], d["z"]), (0.0, 0.0, d["z"] * 0.5), mats["jst_white"], bevel=0.12)
    for px in (-0.625, +0.625):
        builder.add_cylinder(0.45, 2.2, (px, +1.2, d["z"] * 0.48), mats["gold"], axis="Y", segs=10)
    return builder.build(coll, loc_xyz=(+26.0, 42.5, PCB_Z_TOP_MM))


def _build_sk6812_led(name, x_mm, y_mm, emit_mat_key, rot_z_deg, mats, coll):
    """Reverse-mount Opsco SK6812MINI-E addressable RGB LED (3.20 x 2.80 x 1.78 mm)."""
    d = PACKAGE_DIMS_MM["SK6812MINI_E"]
    builder = CompositeMeshBuilder(name)
    # Solder-side ceramic flange above PCB top (0.58 mm) + metal wings
    builder.add_box((d["x"], d["y"], d["above_pcb_z"]), (0.0, 0.0, d["above_pcb_z"] * 0.5), mats["led_ceramic"], bevel=0.05)
    for sx in (-2.25, +2.25):
        builder.add_box((1.30, 2.20, 0.16), (sx, 0.0, 0.08), mats["steel"])
    # Drop-through emitting body recessed 1.20 mm inside 1.60 mm PCB (shines -Z into Diffuser Rim)
    builder.add_box(
        (d["x"] - 0.25, d["y"] - 0.25, d["drop_through_z"]),
        (0.0, 0.0, -d["drop_through_z"] * 0.5),
        mats[emit_mat_key],
    )
    return builder.build(coll, loc_xyz=(x_mm, y_mm, PCB_Z_TOP_MM), rot_euler=(0.0, 0.0, math.radians(rot_z_deg)))


def _build_smd_passive(name, x_mm, y_mm, pkg_code, is_capacitor, rot_z_deg, mats, coll):
    """Atomic 0805 or 0603 SMD MLCC capacitor or thick-film resistor with tin endcaps."""
    d = PACKAGE_DIMS_MM["PASSIVE_0805" if pkg_code == "0805" else "PASSIVE_0603"]
    body_mat = mats["mlcc_tan"] if is_capacitor else mats["resistor_body"]
    cap_len = d["x"] * 0.22
    body_len = d["x"] - 2.0 * cap_len

    builder = CompositeMeshBuilder(name)
    builder.add_box((body_len, d["y"], d["z"]), (0.0, 0.0, d["z"] * 0.5), body_mat, bevel=0.04)
    for sgn in (-1.0, +1.0):
        builder.add_box(
            (cap_len, d["y"] + 0.04, d["z"] + 0.04),
            (sgn * (body_len * 0.5 + cap_len * 0.5), 0.0, d["z"] * 0.5),
            mats["steel"],
            bevel=0.03,
        )
    return builder.build(coll, loc_xyz=(x_mm, y_mm, PCB_Z_TOP_MM), rot_euler=(0.0, 0.0, math.radians(rot_z_deg)))


def build_pcb_and_ic_components(collections, mats, bridge, registry, manifest_entries):
    """Build bare 70.0 x 48.0 mm PCB plus all 58 individual board-level components."""
    # 1. Bare 4-Layer ENIG Motherboard PCB
    _register_board_component(
        "Terminal_Motherboard_Four_Layer_PCB",
        collections["Motherboard_PCB"],
        "OWO-V3-PCB-4L-ENIG",
        "pcb_bare",
        bridge,
        mats["pcb_black"],
        lambda: _build_bare_motherboard_pcb(mats, collections["Motherboard_PCB"]),
        registry,
        manifest_entries,
    )

    # 2. Active ICs, Silicon, Inductor & Crystal (20 individual named objects)
    ic_coll = collections["Motherboard_ICs_And_Silicon"]
    _register_board_component(
        "ESP32_S3_WROOM_1_N16R8_Module",
        ic_coll,
        "ESP32-S3-WROOM-1-N16R8",
        "active_ic",
        bridge,
        mats["rf_shield"],
        lambda: _build_esp32_module(mats, ic_coll),
        registry,
        manifest_entries,
        expected_location_mm=(-21.75, 28.00, PCB_Z_TOP_MM + 1.55),
    )

    ic_specs = (
        ("USB2514BI_AEZG_Four_Port_USB_Hub", "USB2514BI-AEZG", "USB2514BI_AEZG", 0.0, 43.2, "ic_epoxy"),
        ("CP2102N_A02_GQFN24R_USB_UART_Bridge", "CP2102N-A02-GQFN24R", "CP2102N_A02_GQFN24R", -14.0, 42.5, "ic_epoxy"),
        ("MAX98357AETE_Class_D_Audio_Amplifier", "MAX98357AETE+T", "MAX98357AETE", +18.5, 39.5, "ic_epoxy"),
        ("LM27762DSSR_Display_Dual_Supply_PMIC", "LM27762DSSR", "LM27762DSSR", -2.5, 31.8, "ic_ti"),
        ("TPS562201DDCR_Buck_Converter", "TPS562201DDCR", "TPS562201DDCR", +14.0, 32.5, "ic_ti"),
        ("TPS2553DBVR_Port1_Power_Switch", "TPS2553DBVR", "TPS2553DBVR", +21.5, 48.0, "ic_ti"),
        ("TPS2553DBVR_Port4_Pogo_Power_Switch", "TPS2553DBVR", "TPS2553DBVR", +7.5, 13.5, "ic_ti"),
        ("TPS2553DBVR_Audio_SoftStart_Switch", "TPS2553DBVR", "TPS2553DBVR", +12.5, 39.2, "ic_ti"),
        ("USBLC6_2SC6_Upstream_ESD", "USBLC6-2SC6", "USBLC6_2SC6", -14.0, 46.2, "ic_epoxy"),
        ("USBLC6_2SC6_Port1_ESD", "USBLC6-2SC6", "USBLC6_2SC6", +14.0, 46.2, "ic_epoxy"),
        ("USBLC6_2SC6_Pogo_ESD", "USBLC6-2SC6", "USBLC6_2SC6", -5.5, 13.5, "ic_epoxy"),
        ("TPS7A2033PDBVR_Display_3V3_LDO", "TPS7A2033PDBVR", "TPS7A2033PDBVR", +14.0, 25.0, "ic_ti"),
        ("SN74LV1T34DBVR_RGB_Level_Shifter", "SN74LV1T34DBVR", "SN74LV1T34DBVR", +22.5, 22.0, "ic_ti"),
        ("DRV5032FADBZR_Dock_Hall_Sensor", "DRV5032FADBZR", "DRV5032FADBZR", HALL_SENSOR_X_MM, HALL_SENSOR_Y_MM, "ic_ti"),
        ("MMBT3904LT1G_AutoReset_EN", "MMBT3904LT1G", "MMBT3904LT1G", -21.5, 41.2, "ic_epoxy"),
        ("MMBT3904LT1G_AutoReset_GPIO0", "MMBT3904LT1G", "MMBT3904LT1G", -21.5, 45.2, "ic_epoxy"),
        ("MMBT3904LT1G_Hall_Inverter", "MMBT3904LT1G", "MMBT3904LT1G", +13.0, 12.2, "ic_epoxy"),
    )
    for name, mpn, pkg_key, x_mm, y_mm, mat_key in ic_specs:
        _register_board_component(
            name,
            ic_coll,
            mpn,
            "active_ic",
            bridge,
            mats[mat_key],
            lambda n=name, pk=pkg_key, x=x_mm, y=y_mm, mk=mat_key: _build_ic_package(
                n, pk, x, y, mats[mk], mats, ic_coll
            ),
            registry,
            manifest_entries,
            expected_location_mm=(x_mm, y_mm, PCB_Z_TOP_MM + 0.5),
        )

    _register_board_component(
        "TDK_SPM4020T_3R3M_Buck_Inductor",
        ic_coll,
        "SPM4020T-3R3M-LR",
        "power_inductor",
        bridge,
        mats["ic_ferrite"],
        lambda: _build_buck_inductor(mats, ic_coll),
        registry,
        manifest_entries,
        expected_location_mm=(+21.0, 32.5, PCB_Z_TOP_MM + 1.0),
    )
    _register_board_component(
        "Abracon_24MHz_USB_Hub_Crystal",
        ic_coll,
        "ABM8-24.000MHZ-B2-T",
        "timing_crystal",
        bridge,
        mats["rf_shield"],
        lambda: _build_hub_crystal(mats, ic_coll),
        registry,
        manifest_entries,
        expected_location_mm=(+6.4, 43.2, PCB_Z_TOP_MM + 0.4),
    )

    # 3. Motherboard Connectors (5 individual named objects)
    conn_coll = collections["Motherboard_Connectors"]
    _register_board_component(
        "Hirose_FH35C_45Pin_Display_ZIF_Connector",
        conn_coll,
        "FH35C-45S-0.3SHW(50)",
        "connector",
        bridge,
        mats["zif_cream"],
        lambda: _build_hirose_zif(mats, conn_coll),
        registry,
        manifest_entries,
    )
    _register_board_component(
        "GCT_USB4105_Upstream_USBC_Receptacle",
        conn_coll,
        "USB4105-GF-A",
        "connector",
        bridge,
        mats["steel"],
        lambda: _build_usbc_receptacle(
            "GCT_USB4105_Upstream_USBC_Receptacle", REAR_USBC_X_OFFSETS_MM[0], mats, conn_coll
        ),
        registry,
        manifest_entries,
    )
    _register_board_component(
        "GCT_USB4105_Downstream_Port1_USBC_Receptacle",
        conn_coll,
        "USB4105-GF-A",
        "connector",
        bridge,
        mats["steel"],
        lambda: _build_usbc_receptacle(
            "GCT_USB4105_Downstream_Port1_USBC_Receptacle", REAR_USBC_X_OFFSETS_MM[1], mats, conn_coll
        ),
        registry,
        manifest_entries,
    )
    _register_board_component(
        "Mill_Max_829_Spring_Pogo_Header",
        conn_coll,
        "829-22-004-20-001101",
        "connector",
        bridge,
        mats["gold"],
        lambda: _build_mill_max_pogo_header(mats, conn_coll),
        registry,
        manifest_entries,
    )
    _register_board_component(
        "JST_SM02B_GHS_Speaker_Header",
        conn_coll,
        "SM02B-GHS-TB",
        "connector",
        bridge,
        mats["jst_white"],
        lambda: _build_jst_speaker_header(mats, conn_coll),
        registry,
        manifest_entries,
    )

    # 4. Motherboard LEDs & Passives (6x SK6812MINI-E + 27 individual named 0805/0603 passives)
    led_coll = collections["Motherboard_LEDs_And_Passives"]
    for led_name, lx, ly, emit_key, rot_z in UNDERGLOW_LED_PLACEMENTS:
        _register_board_component(
            led_name,
            led_coll,
            "SK6812MINI-E",
            "rgb_led",
            bridge,
            mats["led_ceramic"],
            lambda n=led_name, x=lx, y=ly, ek=emit_key, rz=rot_z: _build_sk6812_led(
                n, x, y, ek, rz, mats, led_coll
            ),
            registry,
            manifest_entries,
        )

    for p_name, p_mpn, px, py, pkg_code, is_cap, rot_z in PASSIVE_PLACEMENTS:
        _register_board_component(
            p_name,
            led_coll,
            p_mpn,
            "passive_capacitor" if is_cap else "passive_resistor",
            bridge,
            mats["mlcc_tan"] if is_cap else mats["resistor_body"],
            lambda n=p_name, x=px, y=py, pk=pkg_code, ic=is_cap, rz=rot_z: _build_smd_passive(
                n, x, y, pk, ic, rz, mats, led_coll
            ),
            registry,
            manifest_entries,
        )
