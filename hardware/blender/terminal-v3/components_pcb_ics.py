"""Individual named PCB, active IC, connector, LED, crystal, and passive components.

Builds the bare 70.0 x 48.0 x 1.60 mm 4-layer ENIG OwO Terminal S1-Audio (V3)
motherboard (Z = 7.30-8.90 mm) plus EVERY single IC, inductor, crystal, connector,
reverse-mount SK6812MINI-E LED, 0805 audio bulk MLCC, and local 0603 decoupling/bias
passive as its own independent, verbose plain-English named Blender mesh object —
with canonical schematic reference designators (U1..U14, Q1..Q2, L1, Y1, J1..J5,
LED1..LED6, C1..C18, R1..R9) visibly laser-marked onto the top face of every part.

Reflects ADR-0012 (5-pin Mill-Max 829-22-005-20-001101 dock: 5V, D-, D+, GND,
POGO_DOCK_ID — no Hall sensor and no Hall inverter transistor).
"""

import math

from datums import (
    PACKAGE_DIMS_MM,
    PCB_CENTER_Y_MM,
    PCB_CORNER_RADIUS_MM,
    PCB_DEPTH_MM,
    PCB_MID_Z_MM,
    PCB_REAR_Y_MM,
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
    join_mesh_objects,
    make_box,
    make_chamfered_slab,
    make_cylinder,
    make_stadium_prism,
    recenter_object_origin,
)

# 6x reverse-mount SK6812MINI-E underglow LEDs aligned to coplanar Z = 4.5-6.7 Diffuser Rim
UNDERGLOW_LED_PLACEMENTS = (
    ("SK6812MINI_E_Underglow_LED_01", "LED1", "Ambient RGB Underglow LED 1 (Front-Left Cyan)", -32.2, 15.0, "led_cyan", 90.0),
    ("SK6812MINI_E_Underglow_LED_02", "LED2", "Ambient RGB Underglow LED 2 (Rear-Left Cyan)", -32.2, 43.0, "led_cyan", 90.0),
    ("SK6812MINI_E_Underglow_LED_03", "LED3", "Ambient RGB Underglow LED 3 (Back-Left Cyan)", -23.5, 51.4, "led_cyan", 0.0),
    ("SK6812MINI_E_Underglow_LED_04", "LED4", "Ambient RGB Underglow LED 4 (Front-Right Amber)", +32.2, 16.0, "led_amber", -90.0),
    ("SK6812MINI_E_Underglow_LED_05", "LED5", "Ambient RGB Underglow LED 5 (Mid-Right Amber)", +32.2, 30.0, "led_amber", -90.0),
    ("SK6812MINI_E_Underglow_LED_06", "LED6", "Ambient RGB Underglow LED 6 (Back-Right Amber)", +23.5, 51.4, "led_amber", 0.0),
)

# Individual 0805 & 0603 decoupling capacitors (C1..C18) and resistors (R1..R9)
# Tuple: (object_name, designator, verbose_name, mpn, value_or_spec, subsystem, x_mm, y_mm, pkg_code, is_cap, rot_z)
PASSIVE_PLACEMENTS = (
    ("Audio_Bulk_Capacitor_22uF_0805_01", "C1", "Audio Amp Bulk Capacitor 1", "GRM21BR61A226ME44L", "22 uF 10V X5R 0805", "Rear Audio", +18.5, 43.2, "0805", True, 0.0),
    ("Audio_Bulk_Capacitor_22uF_0805_02", "C2", "Audio Amp Bulk Capacitor 2", "GRM21BR61A226ME44L", "22 uF 10V X5R 0805", "Rear Audio", +21.5, 43.2, "0805", True, 0.0),
    ("Buck_Output_Bulk_Capacitor_22uF_0805_01", "C3", "3.3V Buck Output Bulk Capacitor 1", "GRM21BR61A226ME44L", "22 uF 10V X5R 0805", "Power & ESD", +25.2, 33.8, "0805", True, 0.0),
    ("Buck_Output_Bulk_Capacitor_22uF_0805_02", "C4", "3.3V Buck Output Bulk Capacitor 2", "GRM21BR61A226ME44L", "22 uF 10V X5R 0805", "Power & ESD", +25.2, 31.2, "0805", True, 0.0),
    ("Port1_Switch_Output_Capacitor_22uF_0805", "C5", "Port 1 USB-C VBUS Holdup Capacitor", "GRM21BR61A226ME44L", "22 uF 10V X5R 0805", "Power & ESD", +25.2, 48.0, "0805", True, 0.0),
    ("ESP32_Power_Decoupling_Capacitor_10uF_0603", "C6", "ESP32-S3 3.3V Bulk Decoupling Capacitor", "GRM188R61A106ME69D", "10 uF 10V X5R 0603", "MCU", -7.2, 34.5, "0603", True, 90.0),
    ("ESP32_HighFreq_Bypass_Capacitor_100nF_0603", "C7", "ESP32-S3 3.3V High-Freq Bypass Capacitor", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", "MCU", -7.2, 31.8, "0603", True, 90.0),
    ("USB_Hub_Core_Bulk_Capacitor_4p7uF_0603", "C8", "USB2514B VDD33 Core Bulk Capacitor", "GRM188R61A475KE15D", "4.7 uF 10V X5R 0603", "USB Hub & IO", -4.8, 43.2, "0603", True, 90.0),
    ("USB_Hub_PLLFILT_Capacitor_1uF_0603", "C9", "USB2514B PLLFILT Low-ESR Capacitor", "GRM188R71A105KA61D", "1.0 uF 10V X7R 0603", "USB Hub & IO", +4.8, 39.2, "0603", True, 0.0),
    ("USB_Hub_CRFILT_Capacitor_1uF_0603", "C10", "USB2514B CRFILT Low-ESR Capacitor", "GRM188R71A105KA61D", "1.0 uF 10V X7R 0603", "USB Hub & IO", +1.8, 38.6, "0603", True, 0.0),
    ("CP2102N_Power_Decoupling_Capacitor_1uF_0603", "C11", "CP2102N 3.3V Decoupling Capacitor", "GRM188R71A105KA61D", "1.0 uF 10V X7R 0603", "USB Hub & IO", -14.0, 38.8, "0603", True, 0.0),
    ("LM27762_Flying_Capacitor_1uF_0603", "C12", "LM27762 Charge-Pump Flying Capacitor", "GRM188R71A105KA61D", "1.0 uF 10V X7R 0603", "Display Rails", +0.8, 31.8, "0603", True, 90.0),
    ("LM27762_ELVDD_Output_Capacitor_10uF_0603", "C13", "AMOLED ELVDD (+3.6V) Output Capacitor", "GRM188R61A106ME69D", "10 uF 10V X5R 0603", "Display Rails", -2.5, 28.4, "0603", True, 0.0),
    ("LM27762_ELVSS_Output_Capacitor_10uF_0603", "C14", "AMOLED ELVSS (-3.6V) Output Capacitor", "GRM188R61A106ME69D", "10 uF 10V X5R 0603", "Display Rails", +1.2, 28.4, "0603", True, 0.0),
    ("Buck_Input_Decoupling_Capacitor_4p7uF_0603", "C15", "TPS562201 VBUS Input Capacitor", "GRM188R61A475KE15D", "4.7 uF 10V X5R 0603", "Power & ESD", +10.2, 32.5, "0603", True, 90.0),
    ("Display_LDO_Output_Capacitor_10uF_0603", "C16", "Display 3.3V LDO Output Capacitor", "GRM188R61A106ME69D", "10 uF 10V X5R 0603", "Display Rails", +10.2, 25.0, "0603", True, 90.0),
    ("Audio_Amp_HighFreq_Bypass_Capacitor_100nF_0603", "C17", "MAX98357A High-Freq Bypass Capacitor", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", "Rear Audio", +15.8, 36.2, "0603", True, 0.0),
    ("Port4_Switch_Output_Capacitor_10uF_0603", "C18", "Port 4 Pogo Dock VBUS Output Capacitor", "GRM188R61A106ME69D", "10 uF 10V X5R 0603", "Power & ESD", +7.5, 10.2, "0603", True, 0.0),
    ("RGB_Shifter_Decoupling_Capacitor_100nF_0603", "C19", "RGB Level Shifter Bypass Capacitor", "GRM188R71C104KA01D", "100 nF 16V X7R 0603", "Ambient RGB", +26.4, 22.0, "0603", True, 90.0),
    ("USB_Hub_RBIAS_Precision_Resistor_12k_0603", "R1", "USB2514B RBIAS Precision Resistor", "RC0603FR-0712KL", "12.0 kOhm 1% 0603", "USB Hub & IO", +7.4, 39.2, "0603", False, 0.0),
    ("CP2102N_VBUS_Divider_Resistor_Top_0603", "R2", "CP2102N VBUS Divider Top Resistor", "RC0603FR-0733KL", "33.0 kOhm 1% 0603", "USB Hub & IO", -17.8, 43.4, "0603", False, 90.0),
    ("CP2102N_VBUS_Divider_Resistor_Bottom_0603", "R3", "CP2102N VBUS Divider Bottom Resistor", "RC0603FR-0749K9L", "49.9 kOhm 1% 0603", "USB Hub & IO", -17.8, 40.6, "0603", False, 90.0),
    ("POGO_DOCK_ID_Pullup_Resistor_10k_0603", "R4", "5-Pin POGO_DOCK_ID Pull-Up Resistor", "RC0603FR-0710KL", "10.0 kOhm 1% 0603", "Magnetic Dock", +11.2, 10.2, "0603", False, 0.0),
    ("Upstream_USBC_CC1_Resistor_5k1_0603", "R5", "Host USB-C CC1 Sink Rd Resistor", "RC0603FR-075K1L", "5.1 kOhm 1% 0603", "USB Hub & IO", -7.8, 51.0, "0603", False, 0.0),
    ("Upstream_USBC_CC2_Resistor_5k1_0603", "R6", "Host USB-C CC2 Sink Rd Resistor", "RC0603FR-075K1L", "5.1 kOhm 1% 0603", "USB Hub & IO", -7.8, 48.6, "0603", False, 0.0),
    ("Port1_USBC_CC1_Resistor_56k_0603", "R7", "Port 1 USB-C CC1 Source Rp Resistor", "RC0603FR-0756KL", "56.0 kOhm 1% 0603", "USB Hub & IO", +7.8, 51.0, "0603", False, 0.0),
    ("Port1_USBC_CC2_Resistor_56k_0603", "R8", "Port 1 USB-C CC2 Source Rp Resistor", "RC0603FR-0756KL", "56.0 kOhm 1% 0603", "USB Hub & IO", +7.8, 48.6, "0603", False, 0.0),
)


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
    for idx, (screw_x, screw_y) in enumerate(PCB_SCREW_COORDS_XY_MM):
        apply_boolean(
            pcb,
            make_cylinder(
                f"Tmp_PCBHole_{idx}", 2.7, 3.0, axis="Z", loc_xyz=(screw_x, screw_y, PCB_MID_Z_MM), segs=16, coll=coll
            ),
            "DIFFERENCE",
        )
    for idx, (_, _, _, led_x, led_y, _, rot_z) in enumerate(UNDERGLOW_LED_PLACEMENTS):
        cut_x, cut_y = (2.9, 3.5) if abs(rot_z) > 45.0 else (3.5, 2.9)
        apply_boolean(
            pcb,
            make_box(f"Tmp_LEDCutout_{idx}", (cut_x, cut_y, 3.0), (led_x, led_y, PCB_MID_Z_MM), coll=coll),
            "DIFFERENCE",
        )

    overlay = CompositeMeshBuilder("Tmp_PCBOverlay")
    # Exact ADR-0011 -X 9.5 x 23.0 mm 4-layer copper-free RF antenna keepout zone
    overlay.add_box((9.5, 23.0, 0.02), (-30.25, 28.0, PCB_Z_TOP_MM + 0.01), mats["pcb_keepout"])
    overlay.add_box((62.0, 0.30, 0.02), (0.0, 37.5, PCB_Z_TOP_MM + 0.01), mats["pcb_silk"])
    overlay.add_box((0.30, 27.0, 0.02), (+9.2, 23.5, PCB_Z_TOP_MM + 0.01), mats["pcb_silk"])
    for size_xyz, loc_xyz in (
        ((0.85, 8.5, 0.02), (-14.0, 48.0, PCB_Z_TOP_MM + 0.01)),
        ((0.85, 8.5, 0.02), (+14.0, 48.0, PCB_Z_TOP_MM + 0.01)),
        ((0.85, 13.0, 0.02), (0.0, 14.5, PCB_Z_TOP_MM + 0.01)),
        ((11.5, 1.3, 0.02), (-5.5, 24.0, PCB_Z_TOP_MM + 0.01)),
        ((22.0, 0.8, 0.02), (+6.0, 36.2, PCB_Z_TOP_MM + 0.01)),
    ):
        overlay.add_box(size_xyz, loc_xyz, mats["pcb_trace"])
    for pad_x in (+16.5, +19.5, +22.5):
        overlay.add_cylinder(1.5, 0.035, (pad_x, 15.8, PCB_Z_TOP_MM + 0.0175), mats["gold"], axis="Z", segs=14)
    overlay_obj = overlay.build(coll)

    join_mesh_objects(pcb, [overlay_obj])
    finalize_cad_shading(pcb, 26.0)
    return recenter_object_origin(pcb)


def _build_esp32_module(designator, mats, coll):
    """Espressif ESP32-S3-WROOM-1-N16R8 (25.5 x 18.0 x 3.10 mm) with laser-marked U1 on RF shield."""
    dims = PACKAGE_DIMS_MM["ESP32_S3_WROOM_1_N16R8"]
    center_x, center_y = -21.75, 28.00
    builder = CompositeMeshBuilder("ESP32_S3_WROOM_1_N16R8_Module")
    builder.add_box(
        (dims["x"], dims["y"], dims["pcb_z"]), (0.0, 0.0, dims["pcb_z"] * 0.5), mats["esp_pcb"], bevel=0.06
    )
    shield_x = dims["x"] * 0.5 - dims["shield_x"] * 0.5
    shield_h = dims["z"] - dims["pcb_z"]
    builder.add_box(
        (dims["shield_x"], dims["shield_y"], shield_h),
        (shield_x, 0.0, dims["pcb_z"] + shield_h * 0.5),
        mats["rf_shield"],
        bevel=0.18,
    )
    builder.add_laser_text(designator, (shield_x, 0.0), dims["z"], 8.0, 4.6, mats["laser_mark"], relief_h=0.04)
    antenna_x = -dims["x"] * 0.5 + dims["antenna_x"] * 0.5
    for idx in range(5):
        builder.add_box((5.8, 1.1, 0.08), (antenna_x, -6.0 + idx * 3.0, dims["pcb_z"] + 0.04), mats["gold"])
    return builder.build(coll, loc_xyz=(center_x, center_y, PCB_Z_TOP_MM))


def _build_ic_package(name, designator, package_key, x_mm, y_mm, body_mat, mats, coll):
    """Atomic multi-material QFN/WSON/SOT IC package with Pin-1 dot, leads, and laser-etched RefDes."""
    dims = PACKAGE_DIMS_MM[package_key]
    size_x, size_y, size_z = dims["x"], dims["y"], dims["z"]
    style = dims["style"]

    builder = CompositeMeshBuilder(name)
    builder.add_box((size_x, size_y, size_z), (0.0, 0.0, size_z * 0.5), body_mat, bevel=min(0.10, size_z * 0.16))
    builder.add_cylinder(
        max(0.28, min(size_x, size_y) * 0.12),
        0.04,
        (-size_x * 0.34, -size_y * 0.32, size_z + 0.02),
        mats["pcb_silk"],
        axis="Z",
        segs=10,
    )
    builder.add_laser_text(
        designator, (0.08, 0.0), size_z, size_x * 0.68, size_y * 0.54, mats["laser_mark"], relief_h=0.035
    )
    if style == "QFN":
        builder.add_box((size_x + 0.40, size_y + 0.40, 0.06), (0.0, 0.0, 0.03), mats["gold"])
    else:
        span_y = dims.get("lead_span_y", size_y + 1.1)
        builder.add_box((size_x * 0.85, span_y, 0.16), (0.0, 0.0, 0.08), mats["steel"])
    return builder.build(coll, loc_xyz=(x_mm, y_mm, PCB_Z_TOP_MM))


def _build_buck_inductor(designator, mats, coll):
    """TDK SPM4020T-3R3M-LR (4.40 x 4.10 x 2.00 mm) shielded power inductor with laser-marked L1."""
    dims = PACKAGE_DIMS_MM["TDK_SPM4020T_3R3M"]
    builder = CompositeMeshBuilder("TDK_SPM4020T_3R3M_Buck_Inductor")
    builder.add_box((dims["x"], dims["y"], dims["z"]), (0.0, 0.0, dims["z"] * 0.5), mats["ic_ferrite"], bevel=0.22)
    builder.add_box((dims["x"] + 0.12, dims["y"] * 0.65, 0.42), (0.0, 0.0, 0.21), mats["steel"])
    builder.add_laser_text(designator, (0.0, 0.0), dims["z"], 2.8, 1.8, mats["laser_mark"], relief_h=0.04)
    return builder.build(coll, loc_xyz=(+21.0, 32.5, PCB_Z_TOP_MM))


def _build_hub_crystal(designator, mats, coll):
    """Abracon ABM8-24.000MHZ-B2-T SMD-3225 (3.20 x 2.50 x 0.80 mm) crystal with laser-marked Y1."""
    dims = PACKAGE_DIMS_MM["ABRACON_ABM8_24MHZ"]
    builder = CompositeMeshBuilder("Abracon_24MHz_USB_Hub_Crystal")
    builder.add_box((dims["x"], dims["y"], 0.24), (0.0, 0.0, 0.12), mats["esp_pcb"])
    builder.add_box(
        (dims["x"] - 0.16, dims["y"] - 0.16, dims["z"] - 0.24),
        (0.0, 0.0, 0.24 + (dims["z"] - 0.24) * 0.5),
        mats["rf_shield"],
        bevel=0.08,
    )
    builder.add_laser_text(designator, (0.0, 0.0), dims["z"], 2.1, 1.3, mats["laser_mark"], relief_h=0.035)
    return builder.build(coll, loc_xyz=(+6.4, 43.2, PCB_Z_TOP_MM))


def _build_hirose_zif(designator, mats, coll):
    """Hirose FH35C-45S-0.3SHW(50) 45-pin 0.3 mm ZIF display connector with laser-marked J4."""
    dims = PACKAGE_DIMS_MM["HIROSE_FH35C_45S"]
    builder = CompositeMeshBuilder("Hirose_FH35C_45Pin_Display_ZIF_Connector")
    builder.add_box((dims["x"], dims["y"], dims["z"]), (0.0, 0.0, dims["z"] * 0.5), mats["zif_cream"], bevel=0.08)
    builder.add_box((dims["x"] - 0.6, 1.3, 0.25), (0.0, +1.1, dims["z"] + 0.08), mats["ic_epoxy"])
    builder.add_box((dims["pad_span_x"], 0.8, 0.12), (0.0, -2.1, 0.06), mats["gold"])
    builder.add_laser_text(designator, (0.0, -0.55), dims["z"], 4.0, 1.4, mats["laser_mark"], relief_h=0.04)
    return builder.build(coll, loc_xyz=(+0.5, 21.8, PCB_Z_TOP_MM))


def _build_usbc_receptacle(name, designator, x_mm, mats, coll):
    """Atomic GCT USB4105-GF-A 16-pin stainless USB-C receptacle with laser-marked J1/J2."""
    dims = PACKAGE_DIMS_MM["GCT_USB4105_GF_A"]
    y_center = PCB_REAR_Y_MM + dims["rear_overhang"] - dims["y"] * 0.5

    shell = make_stadium_prism(
        name,
        width=dims["x"],
        height=dims["z"],
        depth=dims["y"],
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
            width=dims["inner_w"],
            height=dims["inner_h"],
            depth=dims["y"] - 0.9,
            axis="Y",
            loc_xyz=(x_mm, y_center + 0.9, Z_USBC_MM),
            segs=10,
            coll=coll,
        ),
        "DIFFERENCE",
    )

    detail_builder = CompositeMeshBuilder("Tmp_USBCDetail")
    detail_builder.add_box((6.6, 5.2, 0.72), (x_mm, y_center + 0.6, Z_USBC_MM), mats["insulator"], bevel=0.06)
    detail_builder.add_laser_text(
        designator, (x_mm, y_center), Z_USBC_MM + dims["z"] * 0.5, 4.2, 2.2, mats["laser_mark"], relief_h=0.04
    )
    detail_obj = detail_builder.build(coll)

    join_mesh_objects(shell, [detail_obj])
    finalize_cad_shading(shell, 32.0)
    return recenter_object_origin(shell)


def _build_mill_max_pogo_header(designator, mats, coll):
    """Mill-Max 829-22-005-20-001101 direct-solder 5-pin R/A spring pogo header with laser-marked J3."""
    dims = PACKAGE_DIMS_MM["MILL_MAX_829_5PIN"]
    y_rear = 7.80
    insulator_depth = dims["insulator_y"]
    insulator_center_y = y_rear - insulator_depth * 0.5
    tail_bottom_z = PCB_Z_TOP_MM - dims["tail_depth_below_pcb_top"]

    builder = CompositeMeshBuilder("Mill_Max_829_Spring_Pogo_Header")
    builder.add_box(
        (dims["x"], insulator_depth, dims["insulator_z"]),
        (0.0, insulator_center_y, PCB_Z_TOP_MM + dims["insulator_z"] * 0.5),
        mats["insulator"],
        bevel=0.14,
    )
    builder.add_laser_text(
        designator,
        (0.0, insulator_center_y),
        PCB_Z_TOP_MM + dims["insulator_z"],
        4.6,
        2.0,
        mats["laser_mark"],
        relief_h=0.04,
    )
    for pin_x in dims["pin_x_offsets"]:
        builder.add_cylinder(
            0.65,
            Z_POGO_MM - tail_bottom_z,
            (pin_x, y_rear - 0.5, 0.5 * (Z_POGO_MM + tail_bottom_z)),
            mats["gold"],
            axis="Z",
            segs=12,
        )
        barrel_len = 2.60
        builder.add_cylinder(
            1.45,
            barrel_len,
            (pin_x, insulator_center_y - insulator_depth * 0.5 - barrel_len * 0.5, Z_POGO_MM),
            mats["gold"],
            axis="Y",
            segs=16,
        )
        tip_len = max(0.8, dims["mid_stroke_reach_y"] - insulator_depth - barrel_len)
        builder.add_cylinder(
            dims["plunger_dia"],
            tip_len,
            (pin_x, y_rear - dims["mid_stroke_reach_y"] + tip_len * 0.5, Z_POGO_MM),
            mats["gold"],
            axis="Y",
            segs=14,
            bevel=0.22,
        )
    return builder.build(coll)


def _build_jst_speaker_header(designator, mats, coll):
    """Right-angle JST SM02B-GHS-TB 2-pin speaker header with laser-marked J5."""
    dims = PACKAGE_DIMS_MM["JST_SM02B_GHS_TB"]
    builder = CompositeMeshBuilder("JST_SM02B_GHS_Speaker_Header")
    builder.add_box((dims["x"], dims["y"], dims["z"]), (0.0, 0.0, dims["z"] * 0.5), mats["jst_white"], bevel=0.12)
    for pin_x in (-0.625, +0.625):
        builder.add_cylinder(0.45, 2.2, (pin_x, +1.2, dims["z"] * 0.48), mats["gold"], axis="Y", segs=10)
    builder.add_laser_text(designator, (0.0, 0.0), dims["z"], 3.4, 2.0, mats["laser_mark"], relief_h=0.04)
    return builder.build(coll, loc_xyz=(+26.0, 42.5, PCB_Z_TOP_MM))


def _build_sk6812_led(name, designator, x_mm, y_mm, emit_mat_key, rot_z_deg, mats, coll):
    """Reverse-mount Opsco SK6812MINI-E addressable RGB LED with laser-marked LED1..LED6."""
    dims = PACKAGE_DIMS_MM["SK6812MINI_E"]
    builder = CompositeMeshBuilder(name)
    builder.add_box(
        (dims["x"], dims["y"], dims["above_pcb_z"]), (0.0, 0.0, dims["above_pcb_z"] * 0.5), mats["led_ceramic"], bevel=0.05
    )
    builder.add_laser_text(designator, (0.0, 0.0), dims["above_pcb_z"], 2.5, 1.2, mats["laser_mark"], relief_h=0.03)
    for wing_x in (-2.25, +2.25):
        builder.add_box((1.30, 2.20, 0.16), (wing_x, 0.0, 0.08), mats["steel"])
    builder.add_box(
        (dims["x"] - 0.25, dims["y"] - 0.25, dims["drop_through_z"]),
        (0.0, 0.0, -dims["drop_through_z"] * 0.5),
        mats[emit_mat_key],
    )
    return builder.build(coll, loc_xyz=(x_mm, y_mm, PCB_Z_TOP_MM), rot_euler=(0.0, 0.0, math.radians(rot_z_deg)))


def _build_smd_passive(name, designator, x_mm, y_mm, pkg_code, is_capacitor, rot_z_deg, mats, coll):
    """Atomic 0805 or 0603 SMD MLCC capacitor or thick-film resistor with laser-marked C*/R*."""
    dims = PACKAGE_DIMS_MM["PASSIVE_0805" if pkg_code == "0805" else "PASSIVE_0603"]
    body_mat = mats["mlcc_tan"] if is_capacitor else mats["resistor_body"]
    cap_len = dims["x"] * 0.22
    body_len = dims["x"] - 2.0 * cap_len

    builder = CompositeMeshBuilder(name)
    builder.add_box((body_len, dims["y"], dims["z"]), (0.0, 0.0, dims["z"] * 0.5), body_mat, bevel=0.04)
    for sign in (-1.0, +1.0):
        builder.add_box(
            (cap_len, dims["y"] + 0.04, dims["z"] + 0.04),
            (sign * (body_len * 0.5 + cap_len * 0.5), 0.0, dims["z"] * 0.5),
            mats["steel"],
            bevel=0.03,
        )
    builder.add_laser_text(
        designator, (0.0, 0.0), dims["z"] + 0.02, body_len * 0.85, dims["y"] * 0.62, mats["laser_mark"], relief_h=0.028
    )
    return builder.build(coll, loc_xyz=(x_mm, y_mm, PCB_Z_TOP_MM), rot_euler=(0.0, 0.0, math.radians(rot_z_deg)))


def build_pcb_and_ic_components(collections, mats, bridge, registry, manifest_entries):
    """Build bare 70.0 x 48.0 mm PCB plus all 56 laser-marked board components (ADR-0011 + ADR-0012)."""
    bridge.register_component(
        "Terminal_Motherboard_Four_Layer_PCB",
        collections["Motherboard_PCB"],
        "OWO-V3-PCB-4L-ENIG",
        "pcb_bare",
        mats["pcb_black"],
        lambda: _build_bare_motherboard_pcb(mats, collections["Motherboard_PCB"]),
        registry,
        manifest_entries,
        designator="PCB1",
        verbose_name="OwO Terminal V3 4-Layer ENIG Motherboard PCB",
        value_or_spec="70.0x48.0x1.60 mm 4-Layer FR-4 ENIG 2U (Z=7.30-8.90 mm)",
        subsystem="Motherboard PCB",
    )

    ic_coll = collections["Motherboard_ICs_And_Silicon"]
    bridge.register_component(
        "ESP32_S3_WROOM_1_N16R8_Module",
        ic_coll,
        "ESP32-S3-WROOM-1-N16R8",
        "active_ic",
        mats["rf_shield"],
        lambda: _build_esp32_module("U1", mats, ic_coll),
        registry,
        manifest_entries,
        expected_location_mm=(-21.75, 28.00, PCB_Z_TOP_MM + 1.55),
        designator="U1",
        verbose_name="ESP32-S3-WROOM-1-N16R8 Main MCU Module",
        value_or_spec="16 MB Quad Flash, 8 MB Octal PSRAM, Wi-Fi/BLE, PCB Antenna",
        subsystem="MCU",
    )

    # 15 individual active ICs & transistors (U2..U14, Q1..Q2; Hall sensor & inverter removed per ADR-0012)
    ic_specs = (
        ("USB2514BI_AEZG_Four_Port_USB_Hub", "U2", "Microchip 4-Port High-Speed USB 2.0 Hub", "USB2514B-AEZC (2nd src USB2514BI-AEZG)", "4-Port HS USB 2.0 Hub QFN-36", "USB Hub & IO", "USB2514BI_AEZG", 0.0, 43.2, "ic_epoxy"),
        ("CP2102N_A02_GQFN24R_USB_UART_Bridge", "U3", "Silicon Labs USB-to-UART0 Auto-Reset Bridge", "CP2102N-A02-GQFN24R", "USB-UART Bridge QFN-24 (4x4 mm)", "USB Hub & IO", "CP2102N_A02_GQFN24R", -14.0, 42.5, "ic_epoxy"),
        ("MAX98357AETE_Class_D_Audio_Amplifier", "U4", "Analog Devices I2S Class-D Audio Amplifier", "MAX98357AETE+T", "3.2 W Filterless Class-D TQFN-16 (6 dB gain)", "Rear Audio", "MAX98357AETE", +18.5, 39.5, "ic_epoxy"),
        ("LM27762DSSR_Display_Dual_Supply_PMIC", "U5", "TI Bipolar AMOLED Charge-Pump PMIC", "LM27762DSSR", "ELVDD +3.60V / ELVSS -3.61V 12-WSON", "Display Rails", "LM27762DSSR", -2.5, 31.8, "ic_ti"),
        ("TPS562201DDCR_Buck_Converter", "U6", "TI 5V-to-3.3V 2A Synchronous Buck Regulator", "TPS562201DDCR", "3.30V 2.0A Sync Buck SOT-23-6", "Power & ESD", "TPS562201DDCR", +14.0, 32.5, "ic_ti"),
        ("TPS2553DBVR_Port1_Power_Switch", "U7", "TI Port 1 Rear USB-C Current-Limit Switch", "TPS2553DBVR", "506 mA Current-Limited 5V Switch SOT-23-6", "Power & ESD", "TPS2553DBVR", +21.5, 48.0, "ic_ti"),
        ("TPS2553DBVR_Port4_Pogo_Power_Switch", "U8", "TI Port 4 Magnetic Pogo Current-Limit Switch", "TPS2553DBVR", "506 mA Current-Limited 5V Switch SOT-23-6", "Power & ESD", "TPS2553DBVR", +7.5, 13.5, "ic_ti"),
        ("TPS2553DBVR_Audio_SoftStart_Switch", "U9", "TI Audio Rail Soft-Start Load Switch", "TPS2553DBVR", "500 mA Soft-Start 5V Switch SOT-23-6", "Rear Audio", "TPS2553DBVR", +12.5, 39.2, "ic_ti"),
        ("USBLC6_2SC6_Upstream_ESD", "U10", "ST Upstream Host USB-C ESD Protection Array", "USBLC6-2SC6", "Dual-Line USB 2.0 ESD SOT-23-6", "Power & ESD", "USBLC6_2SC6", -14.0, 46.2, "ic_epoxy"),
        ("USBLC6_2SC6_Port1_ESD", "U11", "ST Port 1 Downstream USB-C ESD Array", "USBLC6-2SC6", "Dual-Line USB 2.0 ESD SOT-23-6", "Power & ESD", "USBLC6_2SC6", +14.0, 46.2, "ic_epoxy"),
        ("USBLC6_2SC6_Pogo_ESD", "U12", "ST Port 4 Magnetic Pogo Dock ESD Array", "USBLC6-2SC6", "Dual-Line USB 2.0 ESD SOT-23-6", "Power & ESD", "USBLC6_2SC6", -5.5, 13.5, "ic_epoxy"),
        ("TPS7A2033PDBVR_Display_3V3_LDO", "U13", "TI Ultra-Low-Noise Display 3.3V LDO", "TPS7A2033PDBVR", "3.30V VCI/VDDIO Isolated LDO SOT-23-5", "Display Rails", "TPS7A2033PDBVR", +14.0, 25.0, "ic_ti"),
        ("SN74LV1T34DBVR_RGB_Level_Shifter", "U14", "TI 3.3V-to-5V RGB Data Level Shifter", "SN74LV1T34DBVR", "Single-Gate 3.3V->5V Buffer SOT-23-5", "Ambient RGB", "SN74LV1T34DBVR", +22.5, 22.0, "ic_ti"),
        ("MMBT3904LT1G_AutoReset_EN", "Q1", "onsemi Auto-Reset EN NPN Transistor", "MMBT3904LT1G", "NPN Transistor SOT-23-3 (CP2102N RTS->EN)", "MCU", "MMBT3904LT1G", -21.5, 41.2, "ic_epoxy"),
        ("MMBT3904LT1G_AutoReset_GPIO0", "Q2", "onsemi Auto-Reset GPIO0 NPN Transistor", "MMBT3904LT1G", "NPN Transistor SOT-23-3 (CP2102N DTR->IO0)", "MCU", "MMBT3904LT1G", -21.5, 45.2, "ic_epoxy"),
    )
    for name, desig, vname, mpn, spec, subsys, package_key, x_mm, y_mm, mat_key in ic_specs:
        bridge.register_component(
            name,
            ic_coll,
            mpn,
            "active_ic",
            mats[mat_key],
            lambda n=name, dg=desig, pk=package_key, x=x_mm, y=y_mm, mk=mat_key: _build_ic_package(
                n, dg, pk, x, y, mats[mk], mats, ic_coll
            ),
            registry,
            manifest_entries,
            expected_location_mm=(x_mm, y_mm, PCB_Z_TOP_MM + 0.5),
            designator=desig,
            verbose_name=vname,
            value_or_spec=spec,
            subsystem=subsys,
        )

    bridge.register_component(
        "TDK_SPM4020T_3R3M_Buck_Inductor",
        ic_coll,
        "SPM4020T-3R3M-LR",
        "power_inductor",
        mats["ic_ferrite"],
        lambda: _build_buck_inductor("L1", mats, ic_coll),
        registry,
        manifest_entries,
        expected_location_mm=(+21.0, 32.5, PCB_Z_TOP_MM + 1.0),
        designator="L1",
        verbose_name="TDK 3.3 uH Shielded Buck Power Inductor",
        value_or_spec="3.3 uH 3.5-5.0 A Isat SMD 4.4x4.1x2.0 mm",
        subsystem="Power & ESD",
    )
    bridge.register_component(
        "Abracon_24MHz_USB_Hub_Crystal",
        ic_coll,
        "ABM8-24.000MHZ-B2-T",
        "timing_crystal",
        mats["rf_shield"],
        lambda: _build_hub_crystal("Y1", mats, ic_coll),
        registry,
        manifest_entries,
        expected_location_mm=(+6.4, 43.2, PCB_Z_TOP_MM + 0.4),
        designator="Y1",
        verbose_name="Abracon 24.000 MHz USB Hub Crystal",
        value_or_spec="24.000 MHz +/-20 ppm 18 pF SMD-3225",
        subsystem="USB Hub & IO",
    )

    conn_coll = collections["Motherboard_Connectors"]
    connector_specs = (
        ("GCT_USB4105_Upstream_USBC_Receptacle", "J1", "Host Upstream USB-C Receptacle", "USB4105-GF-A", "16-Pin USB 2.0 Type-C (X=-14.0, Z=10.5 mm)", "USB Hub & IO", "steel",
         lambda: _build_usbc_receptacle("GCT_USB4105_Upstream_USBC_Receptacle", "J1", REAR_USBC_X_OFFSETS_MM[0], mats, conn_coll)),
        ("GCT_USB4105_Downstream_Port1_USBC_Receptacle", "J2", "Hub Port 1 Downstream USB-C Receptacle", "USB4105-GF-A", "16-Pin USB 2.0 Type-C (X=+14.0, Z=10.5 mm)", "USB Hub & IO", "steel",
         lambda: _build_usbc_receptacle("GCT_USB4105_Downstream_Port1_USBC_Receptacle", "J2", REAR_USBC_X_OFFSETS_MM[1], mats, conn_coll)),
        ("Mill_Max_829_Spring_Pogo_Header", "J3", "Mill-Max 5-Pin Magnetic Dock Spring Pogo Header", "829-22-005-20-001101", "5-Pin 2.54 mm R/A Spring Pogo (5V,D-,D+,GND,ID; Z=11.44 mm)", "Magnetic Dock", "gold",
         lambda: _build_mill_max_pogo_header("J3", mats, conn_coll)),
        ("Hirose_FH35C_45Pin_Display_ZIF_Connector", "J4", "Hirose 45-Pin AMOLED FPC ZIF Connector", "FH35C-45S-0.3SHW(50)", "45-Pos 0.3 mm Pitch Back-Flip ZIF (0.90 mm H)", "Display", "zif_cream",
         lambda: _build_hirose_zif("J4", mats, conn_coll)),
        ("JST_SM02B_GHS_Speaker_Header", "J5", "JST-GH 2-Pin Right-Angle Speaker Header", "SM02B-GHS-TB", "2-Pin 1.25 mm Pitch R/A Header (4.25 mm mated H)", "Rear Audio", "jst_white",
         lambda: _build_jst_speaker_header("J5", mats, conn_coll)),
    )
    for name, desig, vname, mpn, spec, subsys, mat_key, builder_fn in connector_specs:
        bridge.register_component(
            name,
            conn_coll,
            mpn,
            "connector",
            mats[mat_key],
            builder_fn,
            registry,
            manifest_entries,
            designator=desig,
            verbose_name=vname,
            value_or_spec=spec,
            subsystem=subsys,
        )

    led_coll = collections["Motherboard_LEDs_And_Passives"]
    for led_name, desig, vname, led_x, led_y, emit_key, rot_z in UNDERGLOW_LED_PLACEMENTS:
        bridge.register_component(
            led_name,
            led_coll,
            "SK6812MINI-E",
            "rgb_led",
            mats["led_ceramic"],
            lambda n=led_name, dg=desig, x=led_x, y=led_y, ek=emit_key, rz=rot_z: _build_sk6812_led(
                n, dg, x, y, ek, rz, mats, led_coll
            ),
            registry,
            manifest_entries,
            designator=desig,
            verbose_name=vname,
            value_or_spec="Reverse-Mount 3228 Addressable RGB LED",
            subsystem="Ambient RGB",
        )

    for passive_name, desig, vname, passive_mpn, spec, subsys, px, py, pkg_code, is_cap, rot_z in PASSIVE_PLACEMENTS:
        bridge.register_component(
            passive_name,
            led_coll,
            passive_mpn,
            "passive_capacitor" if is_cap else "passive_resistor",
            mats["mlcc_tan"] if is_cap else mats["resistor_body"],
            lambda n=passive_name, dg=desig, x=px, y=py, pk=pkg_code, ic=is_cap, rz=rot_z: _build_smd_passive(
                n, dg, x, y, pk, ic, rz, mats, led_coll
            ),
            registry,
            manifest_entries,
            designator=desig,
            verbose_name=vname,
            value_or_spec=spec,
            subsystem=subsys,
        )
