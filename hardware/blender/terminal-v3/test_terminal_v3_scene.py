#!/usr/bin/env python3
"""Headless Blender TDD test suite for OwO Terminal S1-Audio (V3).

Verifies component-level granularity, verbose plain-English naming (RULE-029),
ADR-0011 dimensional datums (78.0 x 67.0 x 50.0 mm, coplanar Z = 4.5-6.7 mm
Diffuser Rim), ADR-0012 5-pin Magnetic Pogo Dock (Hall sensor & inverter removed),
laser-marked canonical schematic reference designators on every populated PCB part,
zero bounding-box overlaps in both full_blowout and pcb_ic_blowout modes,
components_manifest.json inspector schema, 1:1 .glb export parity,
CAD-to-Blender .obj override relocation, and error-path fail-fast handling.

Run headlessly inside Blender 5.2.1 LTS:
  /Applications/Blender.app/Contents/MacOS/Blender \
    --background --factory-startup --python \
    hardware/blender/terminal-v3/test_terminal_v3_scene.py
"""

import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import bpy
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from datums import MM
from cad_import_bridge import resolve_temp_dir

REQUIRED_COLLECTIONS = (
    "Enclosure",
    "Display_Assembly",
    "Rear_Audio_Assembly",
    "Dock_Magnet_Assembly",
    "Plinth_And_Light_Bar",
    "Fasteners",
    "Motherboard_PCB",
    "Motherboard_ICs_And_Silicon",
    "Motherboard_Connectors",
    "Motherboard_LEDs_And_Passives",
)

REQUIRED_MECHANICAL_OBJECTS = (
    "CNC_Aluminum_Top_Shell",
    "BOE_B024JMV_AMOLED_Cover_Glass",
    "AMOLED_VHB_Perimeter_Gasket",
    "BOE_B024JMV_AMOLED_Panel_Module",
    "AMOLED_Poron_Backing_Cushion",
    "AMOLED_45Pin_FPC_Flex_Tail",
    "Same_Sky_CES_693118_Rear_Speaker_Module",
    "Speaker_Poron_EPDM_Perimeter_Gasket",
    "Speaker_JST_GH_Wire_Harness",
    "Dock_N52_Magnet_Left",
    "Dock_N52_Magnet_Right",
    "Dock_1018_Steel_Bolted_L_Flange_Keeper",
    "Smoky_Polycarbonate_Diffuser_Rim",
    "CNC_Brass_Weighted_Base",
    "Recessed_Silicone_Desk_Foot_Pad",
    "Base_Torx_Screw_Front_Left",
    "Base_Torx_Screw_Front_Right",
    "Base_Torx_Screw_Rear_Left",
    "Base_Torx_Screw_Rear_Right",
    "Keeper_Torx_Screw_Left",
    "Keeper_Torx_Screw_Right",
)

REQUIRED_PCB_AND_IC_OBJECTS = (
    "Terminal_Motherboard_Four_Layer_PCB",
    "ESP32_S3_WROOM_1_N16R8_Module",
    "USB2514BI_AEZG_Four_Port_USB_Hub",
    "CP2102N_A02_GQFN24R_USB_UART_Bridge",
    "MAX98357AETE_Class_D_Audio_Amplifier",
    "LM27762DSSR_Display_Dual_Supply_PMIC",
    "TPS562201DDCR_Buck_Converter",
    "TDK_SPM4020T_3R3M_Buck_Inductor",
    "TPS2553DBVR_Port1_Power_Switch",
    "TPS2553DBVR_Port4_Pogo_Power_Switch",
    "TPS2553DBVR_Audio_SoftStart_Switch",
    "USBLC6_2SC6_Upstream_ESD",
    "USBLC6_2SC6_Port1_ESD",
    "USBLC6_2SC6_Pogo_ESD",
    "TPS7A2033PDBVR_Display_3V3_LDO",
    "SN74LV1T34DBVR_RGB_Level_Shifter",
    "MMBT3904LT1G_AutoReset_EN",
    "MMBT3904LT1G_AutoReset_GPIO0",
    "Abracon_24MHz_USB_Hub_Crystal",
    "Hirose_FH35C_45Pin_Display_ZIF_Connector",
    "GCT_USB4105_Upstream_USBC_Receptacle",
    "GCT_USB4105_Downstream_Port1_USBC_Receptacle",
    "Mill_Max_829_Spring_Pogo_Header",
    "JST_SM02B_GHS_Speaker_Header",
    "SK6812MINI_E_Underglow_LED_01",
    "SK6812MINI_E_Underglow_LED_02",
    "SK6812MINI_E_Underglow_LED_03",
    "SK6812MINI_E_Underglow_LED_04",
    "SK6812MINI_E_Underglow_LED_05",
    "SK6812MINI_E_Underglow_LED_06",
    "Audio_Bulk_Capacitor_22uF_0805_01",
    "Audio_Bulk_Capacitor_22uF_0805_02",
    "POGO_DOCK_ID_Pullup_Resistor_10k_0603",
)

REMOVED_ADR0012_OBJECTS = (
    "DRV5032FADBZR_Dock_Hall_Sensor",
    "MMBT3904LT1G_Hall_Inverter",
    "Hall_Sensor_Decoupling_Capacitor_100nF_0603",
)

POPULATED_PCB_COLLECTIONS = {
    "Motherboard_ICs_And_Silicon",
    "Motherboard_Connectors",
    "Motherboard_LEDs_And_Passives",
}

PCB_REFDES_PATTERN = re.compile(r"^(U|Q|L|Y|J|LED|C|R)\d+$")
REQUIRED_MANIFEST_KEYS = (
    "object_name",
    "designator",
    "verbose_name",
    "mpn",
    "value_or_spec",
    "subsystem",
    "category",
    "full_blowout_offset_mm",
    "pcb_ic_blowout_offset_mm",
)

FORBIDDEN_NAME_PATTERNS = (
    re.compile(r"^(Cube|Cylinder|Plane|Sphere|Cone|Mesh|Empty)(\.\d+)?$"),
    re.compile(r"\.\d{3}$"),
    re.compile(r"^[A-Za-z]{1,2}_"),
)

MM_PER_M = 1.0 / MM


def world_aabb_mm(obj):
    """Return (min_xyz_mm, max_xyz_mm) axis-aligned bounding box in millimeters."""
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    xs = [point.x * MM_PER_M for point in corners]
    ys = [point.y * MM_PER_M for point in corners]
    zs = [point.z * MM_PER_M for point in corners]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def aabbs_overlap(a_min, a_max, b_min, b_max, margin_mm=0.05):
    """Return True if two 3D AABBs intersect by more than margin_mm on all axes."""
    return (
        a_min[0] < b_max[0] - margin_mm
        and a_max[0] > b_min[0] + margin_mm
        and a_min[1] < b_max[1] - margin_mm
        and a_max[1] > b_min[1] + margin_mm
        and a_min[2] < b_max[2] - margin_mm
        and a_max[2] > b_min[2] + margin_mm
    )


def find_overlaps(objects, margin_mm=0.05):
    """Return list of (name_a, name_b) pairs whose world AABBs overlap."""
    boxes = [(obj.name, *world_aabb_mm(obj)) for obj in objects if not obj.hide_viewport]
    overlaps = []
    for idx_a in range(len(boxes)):
        name_a, min_a, max_a = boxes[idx_a]
        for idx_b in range(idx_a + 1, len(boxes)):
            name_b, min_b, max_b = boxes[idx_b]
            if aabbs_overlap(min_a, max_a, min_b, max_b, margin_mm=margin_mm):
                overlaps.append((name_a, name_b))
    return overlaps


def collect_root_mesh_objects(root_collection_name="OwO_Terminal_V3"):
    """Return all MESH objects nested under root_collection_name."""
    root = bpy.data.collections.get(root_collection_name)
    if root is None:
        return []
    seen = {}

    def walk(coll):
        for obj in coll.objects:
            if obj.type == "MESH":
                seen[obj.name] = obj
        for child in coll.children:
            walk(child)

    walk(root)
    return list(seen.values())


class TerminalV3SceneTests(unittest.TestCase):
    """Verifies the ADR-0011 + ADR-0012 OwO Terminal S1-Audio V3 Blender build system."""

    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def test_individual_named_components_and_adr0012_updates(self):
        from build_terminal_v3 import build_terminal_v3_scene

        result = build_terminal_v3_scene()
        root = bpy.data.collections.get("OwO_Terminal_V3")
        self.assertIsNotNone(root, "Root collection OwO_Terminal_V3 missing")

        child_names = {coll.name for coll in root.children}
        for required_coll in REQUIRED_COLLECTIONS:
            self.assertIn(required_coll, child_names, f"Missing collection: {required_coll}")

        mesh_objects = collect_root_mesh_objects("OwO_Terminal_V3")
        mesh_names = {obj.name for obj in mesh_objects}

        for expected in REQUIRED_MECHANICAL_OBJECTS + REQUIRED_PCB_AND_IC_OBJECTS:
            self.assertIn(expected, mesh_names, f"Missing individual mesh object: {expected}")

        # ADR-0012: Hall sensor, Hall inverter, and Hall decoupling cap must be removed
        for removed in REMOVED_ADR0012_OBJECTS:
            self.assertNotIn(removed, mesh_names, f"Removed ADR-0012 part still present: {removed}")

        # Verify representative individual 0603 decoupling/bias passives exist (not merged)
        passive_0603_names = [name for name in mesh_names if name.endswith("_0603")]
        self.assertGreaterEqual(
            len(passive_0603_names),
            12,
            f"Expected >= 12 individual 0603 passive objects, found {len(passive_0603_names)}",
        )

        # Verify zero Blender default / cryptic / duplicate-suffix object names
        for obj in mesh_objects:
            for pattern in FORBIDDEN_NAME_PATTERNS:
                self.assertIsNone(
                    pattern.search(obj.name),
                    f"Object name violates RULE-029 verbose naming: {obj.name}",
                )
            self.assertGreater(len(obj.data.polygons), 0, f"Empty mesh on {obj.name}")

        self.assertEqual(len(result["manifest"]["components"]), len(mesh_objects))
        self.assertEqual(len(mesh_objects), 78)

    def test_assembled_envelope_coplanar_diffuser_and_5pin_pogo_datums(self):
        from blowout_layout import apply_scene_mode
        from build_terminal_v3 import build_terminal_v3_scene

        result = build_terminal_v3_scene()
        apply_scene_mode(result["registry"], mode="assembled")
        bpy.context.view_layer.update()

        exterior_names = (
            "CNC_Aluminum_Top_Shell",
            "Smoky_Polycarbonate_Diffuser_Rim",
            "CNC_Brass_Weighted_Base",
            "Recessed_Silicone_Desk_Foot_Pad",
        )
        all_mins = []
        all_maxs = []
        for name in exterior_names:
            bmin, bmax = world_aabb_mm(result["registry"][name])
            all_mins.append(bmin)
            all_maxs.append(bmax)

        width_x = max(p[0] for p in all_maxs) - min(p[0] for p in all_mins)
        depth_y = max(p[1] for p in all_maxs) - min(p[1] for p in all_mins)
        height_z = max(p[2] for p in all_maxs) - min(p[2] for p in all_mins)

        self.assertAlmostEqual(width_x, 78.0, delta=0.2, msg=f"X envelope {width_x:.3f} != 78.0 mm")
        self.assertAlmostEqual(depth_y, 67.0, delta=0.2, msg=f"Y envelope {depth_y:.3f} != 67.0 mm")
        self.assertAlmostEqual(height_z, 50.0, delta=0.2, msg=f"Z envelope {height_z:.3f} != 50.0 mm")

        # Mandatory coplanar smoky PC Diffuser Rim at Z = 4.5-6.7 mm
        diff_min, diff_max = world_aabb_mm(result["registry"]["Smoky_Polycarbonate_Diffuser_Rim"])
        self.assertAlmostEqual(diff_min[2], 4.5, delta=0.05)
        self.assertAlmostEqual(diff_max[2], 6.7, delta=0.05)

        # Bare 70.0 x 48.0 mm motherboard at Z = 7.30-8.90 mm
        pcb_min, pcb_max = world_aabb_mm(result["registry"]["Terminal_Motherboard_Four_Layer_PCB"])
        self.assertAlmostEqual(pcb_max[0] - pcb_min[0], 70.0, delta=0.15)
        self.assertAlmostEqual(pcb_max[1] - pcb_min[1], 48.0, delta=0.15)
        self.assertAlmostEqual(pcb_min[2], 7.3, delta=0.05)
        self.assertAlmostEqual(pcb_max[2], 8.9, delta=0.05)

        # ADR-0012 5-pin Mill-Max 829-22-005 header width (12.70 mm)
        pogo_min, pogo_max = world_aabb_mm(result["registry"]["Mill_Max_829_Spring_Pogo_Header"])
        self.assertAlmostEqual(pogo_max[0] - pogo_min[0], 12.70, delta=0.2)

        # Keeper screws must clear the top of the 4-layer PCB cleanly in assembled mode
        for screw_name in ("Keeper_Torx_Screw_Left", "Keeper_Torx_Screw_Right"):
            s_min, _ = world_aabb_mm(result["registry"][screw_name])
            self.assertGreater(
                s_min[2],
                pcb_max[2] + 0.15,
                f"{screw_name} bottom Z={s_min[2]:.2f} encroaches on PCB top Z={pcb_max[2]:.2f}",
            )

    def test_pcb_reference_designators_laser_marks_and_manifest_schema(self):
        from build_terminal_v3 import build_terminal_v3_scene

        result = build_terminal_v3_scene()
        entries = result["manifest"]["components"]
        registry = result["registry"]

        seen_designators = set()
        seen_names = set()
        pcb_component_count = 0

        for entry in entries:
            for key in REQUIRED_MANIFEST_KEYS:
                self.assertIn(key, entry, f"Manifest entry missing key '{key}': {entry}")

            obj_name = entry["object_name"]
            designator = entry["designator"]
            self.assertNotIn(obj_name, seen_names, f"Duplicate object_name in manifest: {obj_name}")
            seen_names.add(obj_name)

            self.assertTrue(designator, f"Empty designator on {obj_name}")
            self.assertNotIn(designator, seen_designators, f"Duplicate designator '{designator}' on {obj_name}")
            seen_designators.add(designator)

            if entry["collection"] in POPULATED_PCB_COLLECTIONS:
                pcb_component_count += 1
                self.assertRegex(
                    designator,
                    PCB_REFDES_PATTERN,
                    f"Non-canonical schematic RefDes '{designator}' on PCB component {obj_name}",
                )
                obj = registry[obj_name]
                mat_names = [m.name for m in obj.data.materials if m is not None]
                self.assertIn(
                    "LaserMark_TopText",
                    mat_names,
                    f"PCB component {obj_name} ({designator}) missing LaserMark_TopText material",
                )
                laser_slot = mat_names.index("LaserMark_TopText")
                laser_poly_count = sum(1 for poly in obj.data.polygons if poly.material_index == laser_slot)
                self.assertGreater(
                    laser_poly_count,
                    0,
                    f"PCB component {obj_name} ({designator}) has zero laser-marked RefDes polygons",
                )

        self.assertEqual(pcb_component_count, 56)

    def test_full_blowout_has_zero_overlapping_bounding_boxes(self):
        from blowout_layout import apply_scene_mode
        from build_terminal_v3 import build_terminal_v3_scene

        result = build_terminal_v3_scene()
        apply_scene_mode(result["registry"], mode="full_blowout")
        bpy.context.view_layer.update()

        mesh_objects = collect_root_mesh_objects("OwO_Terminal_V3")
        overlaps = find_overlaps(mesh_objects, margin_mm=0.05)
        self.assertEqual(
            overlaps,
            [],
            f"Found overlapping bounding boxes in full_blowout mode: {overlaps[:10]}",
        )

        # Confirm active ICs actually lifted cleanly above the bare PCB in full_blowout
        _, pcb_max = world_aabb_mm(result["registry"]["Terminal_Motherboard_Four_Layer_PCB"])
        esp_min, _ = world_aabb_mm(result["registry"]["ESP32_S3_WROOM_1_N16R8_Module"])
        hub_min, _ = world_aabb_mm(result["registry"]["USB2514BI_AEZG_Four_Port_USB_Hub"])
        amp_min, _ = world_aabb_mm(result["registry"]["MAX98357AETE_Class_D_Audio_Amplifier"])
        self.assertGreater(esp_min[2], pcb_max[2] + 5.0)
        self.assertGreater(hub_min[2], pcb_max[2] + 5.0)
        self.assertGreater(amp_min[2], pcb_max[2] + 5.0)

    def test_pcb_ic_blowout_floats_every_board_component_without_overlaps(self):
        from blowout_layout import apply_scene_mode
        from build_terminal_v3 import build_terminal_v3_scene

        result = build_terminal_v3_scene()
        apply_scene_mode(result["registry"], mode="pcb_ic_blowout")
        bpy.context.view_layer.update()

        # Mechanical enclosure parts should be hidden in dedicated PCB IC blowout mode
        self.assertTrue(result["registry"]["CNC_Aluminum_Top_Shell"].hide_viewport)
        self.assertFalse(result["registry"]["Terminal_Motherboard_Four_Layer_PCB"].hide_viewport)

        visible_objects = [
            obj for obj in collect_root_mesh_objects("OwO_Terminal_V3") if not obj.hide_viewport
        ]
        self.assertGreaterEqual(len(visible_objects), len(REQUIRED_PCB_AND_IC_OBJECTS))

        overlaps = find_overlaps(visible_objects, margin_mm=0.05)
        self.assertEqual(
            overlaps,
            [],
            f"Found overlapping bounding boxes in pcb_ic_blowout mode: {overlaps[:10]}",
        )

        pcb_min, pcb_max = world_aabb_mm(result["registry"]["Terminal_Motherboard_Four_Layer_PCB"])
        for obj in visible_objects:
            if obj.name == "Terminal_Motherboard_Four_Layer_PCB":
                continue
            cmin, cmax = world_aabb_mm(obj)
            is_above = cmin[2] > pcb_max[2] + 1.0
            is_below = cmax[2] < pcb_min[2] - 1.0
            self.assertTrue(
                is_above or is_below,
                f"Board component {obj.name} did not explode off PCB (Z={cmin[2]:.2f}..{cmax[2]:.2f})",
            )

    def test_cad_import_bridge_overrides_and_relocates_matching_obj_fixture(self):
        from build_terminal_v3 import build_terminal_v3_scene

        tmp_root = resolve_temp_dir()
        with tempfile.TemporaryDirectory(dir=tmp_root) as tmp_dir:
            # Create a distinctive 5-face pyramid .obj fixture anchored at Z=0..1.2 mm
            fixture_path = Path(tmp_dir) / "USB2514BI_AEZG_Four_Port_USB_Hub.obj"
            fixture_obj_text = "\n".join(
                [
                    "# Synthetic CAD OBJ override fixture (mm units)",
                    "v -3.0 -3.0 0.0",
                    "v  3.0 -3.0 0.0",
                    "v  3.0  3.0 0.0",
                    "v -3.0  3.0 0.0",
                    "v  0.0  0.0 1.2",
                    "f 1 2 3 4",
                    "f 1 2 5",
                    "f 2 3 5",
                    "f 3 4 5",
                    "f 4 1 5",
                ]
            )
            fixture_path.write_text(fixture_obj_text, encoding="utf-8")

            result = build_terminal_v3_scene(cad_export_dir=tmp_dir, require_export_dir=True)
            manifest_by_name = {
                entry["object_name"]: entry for entry in result["manifest"]["components"]
            }

            self.assertEqual(
                manifest_by_name["USB2514BI_AEZG_Four_Port_USB_Hub"]["geometry_source"],
                "cad_import",
            )
            self.assertEqual(
                manifest_by_name["ESP32_S3_WROOM_1_N16R8_Module"]["geometry_source"],
                "procedural",
            )
            hub_obj = result["registry"]["USB2514BI_AEZG_Four_Port_USB_Hub"]
            self.assertEqual(
                len(hub_obj.data.polygons),
                5,
                "Expected imported 5-face fixture mesh on overridden component",
            )
            # Confirm origin-anchored CAD export relocated cleanly to the U2 PCB datum (0.0, 43.2, 9.4 mm)
            bpy.context.view_layer.update()
            self.assertAlmostEqual(hub_obj.location.x * MM_PER_M, 0.0, delta=0.2)
            self.assertAlmostEqual(hub_obj.location.y * MM_PER_M, 43.2, delta=0.2)
            self.assertAlmostEqual(hub_obj.location.z * MM_PER_M, 9.4, delta=0.25)

    def test_cad_import_bridge_preserves_world_y_orientation_without_z_flip(self):
        """Regression (#73/#31): world-placed build123d OBJs (+Y rearward, +Z up) must not flip 180 deg."""
        from cad_import_bridge import CadImportBridge

        bpy.ops.wm.read_factory_settings(use_empty=True)
        tmp_root = resolve_temp_dir()
        with tempfile.TemporaryDirectory(dir=tmp_root) as tmp_dir:
            # Asymmetric wedge in world mm: X in [10, 20], Y in [40, 60], Z in [15, 25]
            fixture_path = Path(tmp_dir) / "Asymmetric_World_Fixture.obj"
            fixture_path.write_text(
                "\n".join(
                    [
                        "v 10.0 40.0 15.0",
                        "v 20.0 40.0 15.0",
                        "v 20.0 60.0 15.0",
                        "v 10.0 40.0 25.0",
                        "f 1 2 3",
                        "f 1 2 4",
                        "f 2 3 4",
                        "f 3 1 4",
                    ]
                ),
                encoding="utf-8",
            )
            bridge = CadImportBridge(export_dir=tmp_dir, require_export_dir=True)
            coll = bpy.data.collections.new("Test_Orientation")
            bpy.context.scene.collection.children.link(coll)
            obj, _meta = bridge.try_import_component("Asymmetric_World_Fixture", coll)
            self.assertIsNotNone(obj)
            bpy.context.view_layer.update()
            bmin, bmax = world_aabb_mm(obj)
            self.assertAlmostEqual(bmin[0], 10.0, delta=0.05)
            self.assertAlmostEqual(bmax[0], 20.0, delta=0.05)
            self.assertAlmostEqual(bmin[1], 40.0, delta=0.05)
            self.assertAlmostEqual(bmax[1], 60.0, delta=0.05)
            self.assertAlmostEqual(bmin[2], 15.0, delta=0.05)
            self.assertAlmostEqual(bmax[2], 25.0, delta=0.05)

    def test_manifest_and_glb_export_roundtrip_parity(self):
        from build_terminal_v3 import build_terminal_v3_scene, export_glb, write_manifest_files

        tmp_root = resolve_temp_dir()
        with tempfile.TemporaryDirectory(dir=tmp_root) as tmp_dir:
            docs_dir = Path(tmp_dir) / "docs"
            exports_dir = Path(tmp_dir) / "exports"
            result = build_terminal_v3_scene()
            docs_json, md_path, exports_json = write_manifest_files(
                result["manifest"], docs_dir, exports_out_dir=exports_dir
            )
            self.assertTrue(docs_json.is_file())
            self.assertTrue(md_path.is_file())
            self.assertIsNotNone(exports_json)
            self.assertTrue(exports_json.is_file())
            self.assertEqual(
                docs_json.read_text(encoding="utf-8"),
                exports_json.read_text(encoding="utf-8"),
            )

            loaded = json.loads(exports_json.read_text(encoding="utf-8"))
            self.assertEqual(loaded["envelope_mm"], [78.0, 67.0, 50.0])
            self.assertEqual(loaded["component_count"], 78)

            glb_path = exports_dir / "owo_terminal_v3_components.glb"
            export_glb(glb_path)
            self.assertTrue(glb_path.is_file())
            self.assertGreater(glb_path.stat().st_size, 1024)

            # Re-import .glb into a fresh empty scene and verify 1:1 mesh parity with manifest
            bpy.ops.wm.read_factory_settings(use_empty=True)
            imp_res = bpy.ops.import_scene.gltf(filepath=str(glb_path))
            self.assertEqual(imp_res, {"FINISHED"})
            imported_meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
            self.assertEqual(
                len(imported_meshes),
                loaded["component_count"],
                f"GLB mesh count {len(imported_meshes)} != manifest component_count {loaded['component_count']}",
            )

    def test_invalid_mode_and_missing_cad_dir_fail_fast(self):
        from blowout_layout import apply_scene_mode
        from build_terminal_v3 import build_terminal_v3_scene

        with tempfile.TemporaryDirectory(dir=str(resolve_temp_dir()), prefix="test-missing-cad-") as tmp_dir:
            missing_dir = Path(tmp_dir) / "definitely-missing-cad-dir-32"
            with self.assertRaises(FileNotFoundError):
                build_terminal_v3_scene(
                    cad_export_dir=str(missing_dir),
                    require_export_dir=True,
                )

        result = build_terminal_v3_scene()
        with self.assertRaises(ValueError):
            apply_scene_mode(result["registry"], mode="not_a_real_mode")

    def test_resolve_temp_dir_env_precedence_and_whitespace_fallback(self):
        with tempfile.TemporaryDirectory(dir=str(resolve_temp_dir()), prefix="test-resolve-tmp-") as tmp_dir:
            root = Path(tmp_dir)
            blender_dir = root / "blender-override"
            owo_dir = root / "owo-override"
            sys_tmpdir = root / "tmpdir-override"
            fallback_dir = root / "system-fallback"
            fallback_dir.mkdir(parents=True, exist_ok=True)

            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ["OWO_BLENDER_TMPDIR"] = f"  {blender_dir}  "
                os.environ["OWO_TMP_DIR"] = str(owo_dir)
                os.environ["TMPDIR"] = str(sys_tmpdir)
                self.assertEqual(resolve_temp_dir(), blender_dir)
                self.assertTrue(blender_dir.is_dir())

                os.environ["OWO_BLENDER_TMPDIR"] = "   "
                self.assertEqual(resolve_temp_dir(), owo_dir / "owo-terminal" / "32-blender-terminal-v3")
                self.assertTrue((owo_dir / "owo-terminal" / "32-blender-terminal-v3").is_dir())

                os.environ["OWO_TMP_DIR"] = ""
                self.assertEqual(resolve_temp_dir(), sys_tmpdir / "owo-terminal" / "32-blender-terminal-v3")
                self.assertTrue((sys_tmpdir / "owo-terminal" / "32-blender-terminal-v3").is_dir())

                os.environ["TMPDIR"] = "   "
                with mock.patch("cad_import_bridge.tempfile.gettempdir", return_value=str(fallback_dir)):
                    expected = fallback_dir / "owo-terminal" / "32-blender-terminal-v3"
                    self.assertEqual(resolve_temp_dir(), expected)
                    self.assertTrue(expected.is_dir())


def run_suite():
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TerminalV3SceneTests)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    run_suite()
