"""TDD verification suite for the Unified Docked OwO Terminal V3 + OwO Pad System Assembly (#31/#108).

Verifies:
  - ADR-0011 locked 78.0 x 107.0 x 50.0 mm docked monolith & coplanar Z = 4.50-6.70 mm Diffuser Rim
    (0.00 mm nominal step across the Y = 0.00 mm dock seam)
  - ADR-0012 5-pin Mill-Max 829 <-> 399 pogo mate at Z_pogo = 10.17 mm centerline (11.44 mm insulator top)
    with +1.47 mm Terminal tail clearance and +2.00 mm Pad tail clearance
  - Exact OpenCASCADE B-Rep `.intersect()` zero unintended interference across ALL 8 build123d enclosure
    solids, ALL 3 populated KiCad 10 PCB/plate STEP models (630 solids), and ALL COTS internal models
  - Exported OwO-Docked-System-Assembly.step, OwO-USBC-Cable-Clearance-Models.step, named .obj Blender
    bridge meshes, assembly-signoff.json SHA-256 parity, assembly-verification-report.md, 8 studio PNG
    renders (incl. USB-C, Pad USB-C, and pogo/magnet cutaway close-ups), and compact real-CAD .glb (<= 4 MB)
  - ADR-0014 Step 4 full Autodesk Fusion 360 / EAGLE decommission (0 proprietary files, 0 Autodesk URNs)
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import struct
import subprocess
import unittest

ASSEMBLY_DIR = pathlib.Path(__file__).resolve().parent
HARDWARE_DIR = ASSEMBLY_DIR.parents[1]
REPO_ROOT = HARDWARE_DIR.parent
RENDERS_DIR = ASSEMBLY_DIR / "renders"

STEP_PATH = ASSEMBLY_DIR / "OwO-Docked-System-Assembly.step"
CABLES_STEP_PATH = ASSEMBLY_DIR / "OwO-USBC-Cable-Clearance-Models.step"
GLB_PATH = ASSEMBLY_DIR / "OwO-Docked-System-Assembly.glb"
SIGNOFF_PATH = ASSEMBLY_DIR / "assembly-signoff.json"
REPORT_PATH = ASSEMBLY_DIR / "assembly-verification-report.md"

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
GLB_MAGIC = b"glTF"
MAX_GLB_BYTES = 4 * 1024 * 1024
AUTODESK_URN_PREFIX = "urn:" + "adsk"
EXPECTED_RENDER_DIMENSIONS = (1920, 1080)
EXPECTED_COMPONENT_COUNT = 26

EXPECTED_RENDERS = (
    "01-docked-hero-front34.png",
    "02-docked-rear-grille-io.png",
    "03-docked-xray-cutaway.png",
    "04-docked-exploded-blowout.png",
    "05-docked-side-profile-datum.png",
    "06-usbc-cables-rear-clearance.png",
    "07-pad-usbc-cable-clearance.png",
    "08-pogo-and-magnet-dock-cutaway.png",
)

EXPECTED_EXPORT_COMPONENTS = (
    "OwO_Terminal_V3_Aluminum_Top_Shell",
    "OwO_Terminal_V3_Weighted_Base_Brass",
    "OwO_Terminal_V3_Diffuser_Rim_Polycarbonate",
    "OwO_Terminal_V3_Steel_Magnet_Keeper",
    "OwO_Terminal_V3_Silicone_Desk_Foot",
    "OwO_Terminal_V3_Main_PCB_FR4_ENIG",
    "OwO_Terminal_V3_Speaker_CES693118",
    "OwO_Terminal_V3_Speaker_Poron_Gasket",
    "OwO_Terminal_V3_AMOLED_Cover_Glass",
    "OwO_Terminal_V3_AMOLED_Panel_Module",
    "OwO_Terminal_V3_AMOLED_Poron_Cushion",
    "OwO_Terminal_V3_Dock_Magnet_Left_N52",
    "OwO_Terminal_V3_Dock_Magnet_Right_N52",
    "OwO_Pad_Aluminum_Top_Shell",
    "OwO_Pad_Weighted_Base_Brass",
    "OwO_Pad_Diffuser_Rim_Polycarbonate",
    "OwO_Pad_Steel_Magnet_Keeper",
    "OwO_Pad_Silicone_Desk_Foot",
    "OwO_Pad_Main_PCB_FR4_ENIG",
    "OwO_Pad_FR4_Switch_Plate",
    "OwO_Pad_Dock_Magnet_Left_N52",
    "OwO_Pad_Dock_Magnet_Right_N52",
    "OwO_Pad_Cherry_MX2A_Switches",
    "OwO_Pad_XDA_PBT_Keycaps",
    "USBC_Cable_Terminal_Host_J1",
    "USBC_Cable_Terminal_Hub1_J2",
)

STANDALONE_EXPORT_COMPONENTS = ("USBC_Cable_Pad_Standalone_J1",)

FORBIDDEN_AUTODESK_EXTENSIONS = (".f3d", ".fprj", ".fsch", ".fbrd", ".flbr", ".dru")


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _parse_glb_json_chunk(glb_path: pathlib.Path) -> dict:
    raw = glb_path.read_bytes()
    if len(raw) < 20 or raw[:4] != GLB_MAGIC:
        raise AssertionError(f"Invalid GLB header in {glb_path}")
    version, total_len = struct.unpack_from("<II", raw, 4)
    if version != 2 or total_len != len(raw):
        raise AssertionError(f"Corrupt GLB header version={version}, len={total_len} vs {len(raw)}")
    chunk_len, chunk_type = struct.unpack_from("<I4s", raw, 12)
    if chunk_type != b"JSON":
        raise AssertionError(f"Expected first GLB chunk JSON, got {chunk_type!r}")
    return json.loads(raw[20 : 20 + chunk_len].decode("utf-8"))


class TestUnifiedDockedAssemblySignoff(unittest.TestCase):
    """Validate sign-off manifest, datums, STEP/OBJ/GLB/PNG deliverables, and Autodesk purge."""

    def test_01_signoff_manifest_datums_and_zero_unintended_interferences(self) -> None:
        self.assertTrue(SIGNOFF_PATH.is_file(), f"Missing {SIGNOFF_PATH}")
        raw = SIGNOFF_PATH.read_text(encoding="utf-8")
        self.assertNotIn(AUTODESK_URN_PREFIX, raw.lower(), "Autodesk URN forbidden in assembly-signoff.json")

        data = json.loads(raw)
        self.assertEqual(data["engine"], "build123d + KiCad 10 + Blender 5.2.1 LTS")
        self.assertEqual(data["unintended_interference_count"], 0)
        self.assertEqual(data["unintended_interference_pairs"], [])

        # Locked ADR-0011 & ADR-0012 shared world datums
        datums = data["shared_world_datums_mm"]
        self.assertAlmostEqual(datums["docked_envelope_x_mm"], 78.0, places=2)
        self.assertAlmostEqual(datums["docked_envelope_y_mm"], 107.0, places=2)
        self.assertAlmostEqual(datums["docked_envelope_z_mm"], 50.0, places=2)
        self.assertAlmostEqual(datums["desk_plane_z_mm"], 0.0, places=3)
        self.assertAlmostEqual(datums["silicone_desk_gap_mm"], 1.0, places=3)
        self.assertAlmostEqual(datums["brass_skirt_z_min_mm"], 1.0, places=3)
        self.assertAlmostEqual(datums["brass_skirt_z_max_mm"], 4.5, places=3)
        self.assertAlmostEqual(datums["diffuser_rim_z_min_mm"], 4.5, places=3)
        self.assertAlmostEqual(datums["diffuser_rim_z_max_mm"], 6.62, places=3)
        self.assertAlmostEqual(datums["coplanar_diffuser_step_mm"], 0.0, places=3)
        self.assertAlmostEqual(datums["coplanar_brass_step_mm"], 0.0, places=3)
        self.assertAlmostEqual(datums["pcb_z_bottom_mm"], 7.3, places=2)
        self.assertAlmostEqual(datums["pcb_component_seat_z_mm"], 8.91, delta=0.05)
        self.assertAlmostEqual(datums["pogo_contact_centerline_z_mm"], 10.17, delta=0.02)
        self.assertAlmostEqual(datums["pogo_insulator_top_z_mm"], 11.44, delta=0.02)
        self.assertAlmostEqual(datums["terminal_pogo_tail_clearance_mm"], 1.47, delta=0.02)
        self.assertAlmostEqual(datums["pad_pogo_tail_clearance_mm"], 2.00, delta=0.05)
        self.assertAlmostEqual(datums["pogo_mid_stroke_compression_mm"], 0.698, delta=0.02)
        self.assertAlmostEqual(datums["pad_switch_plate_z_min_mm"], 12.40, places=2)
        self.assertAlmostEqual(datums["pad_switch_plate_z_max_mm"], 13.90, places=2)
        self.assertGreaterEqual(datums["pad_keycap_top_z_mm"], 28.6)
        self.assertLessEqual(datums["pad_keycap_top_z_mm"], 29.0)
        self.assertEqual(data["component_count"], EXPECTED_COMPONENT_COUNT)
        self.assertEqual(len(data["gate1_dfm_findings"]), 0, "All 4 blind magnet fillet pinches must be 0.0000 mm^3")
        self.assertEqual(len(data["intentional_compliant_contacts"]), 3)
        # Switches must be 3 manifold solids (not 6 disconnected solids).
        switches_meta = next(c for c in data["components"] if c["name"] == "OwO_Pad_Cherry_MX2A_Switches")
        self.assertEqual(switches_meta["solid_count"], 3)
        # Path B cover glass must match locked 0.55 mm Option A stackup (#135).
        cover_glass_meta = next(c for c in data["components"] if c["name"] == "OwO_Terminal_V3_AMOLED_Cover_Glass")
        self.assertIn("0.55 mm", cover_glass_meta["material"])
        self.assertNotIn("0.70 mm", cover_glass_meta["material"])
        self.assertAlmostEqual(cover_glass_meta["volume_cm3"], 1.199, delta=0.02)

        # #136 Speaker + factory T1.0 mm EVA depth reconciled to 17.90 mm (not double-counted 18.90 mm)
        # and Brass Base USB-C cradles provide positive Z-datum support at Z = 14.95 mm.
        speaker_meta = next(c for c in data["components"] if c["name"] == "OwO_Terminal_V3_Speaker_CES693118")
        eva_meta = next(c for c in data["components"] if c["name"] == "OwO_Terminal_V3_Speaker_Poron_Gasket")
        brass_meta = next(c for c in data["components"] if c["name"] == "OwO_Terminal_V3_Weighted_Base_Brass")
        self.assertAlmostEqual(speaker_meta["bbox_min_mm"][1], 47.60, delta=0.02)
        self.assertAlmostEqual(eva_meta["bbox_max_mm"][1] - speaker_meta["bbox_min_mm"][1], 17.88, delta=0.05)
        self.assertAlmostEqual(brass_meta["bbox_max_mm"][2], speaker_meta["bbox_min_mm"][2], delta=0.02)

        # #140 / #176 COTS 1/16" (1.59 mm) 50A silicone feet w/ factory silicone PSA (zero 3M 467MP) in 0.59 mm brass pockets
        # and COTS 1.00 mm (0.039") Rogers PORON 4701-30 AMOLED backing cushion.
        for foot_name in ("OwO_Terminal_V3_Silicone_Desk_Foot", "OwO_Pad_Silicone_Desk_Foot"):
            foot_meta = next(c for c in data["components"] if c["name"] == foot_name)
            self.assertNotIn("467MP", foot_meta["material"])
            self.assertIn("1.59 mm", foot_meta["material"])
            self.assertAlmostEqual(foot_meta["bbox_min_mm"][2], 0.00, delta=0.01)
            self.assertAlmostEqual(foot_meta["bbox_max_mm"][2], 1.59, delta=0.01)
        poron_meta = next(c for c in data["components"] if c["name"] == "OwO_Terminal_V3_AMOLED_Poron_Cushion")
        self.assertIn("1.00 mm", poron_meta["material"])
        self.assertIn("PORON 4701-30", poron_meta["material"])

        # #108 USB-C cable clearance verification on all 3 ports (both USB-IF max & chunky braided).
        usbc = data["usbc_cable_clearance"]
        self.assertTrue(usbc["all_passed"])
        self.assertGreaterEqual(usbc["terminal_j1_j2_side_by_side_gap_chunky_mm"], 14.0)
        for port_key in ("terminal_host_j1", "terminal_hub1_j2", "pad_standalone_j1"):
            port_data = usbc["ports"][port_key]
            self.assertGreater(port_data["axial_engagement_margin_mm"], 0.0)
            for prof in ("usb_if_r23_max", "chunky_braided"):
                pdata = port_data["profiles"][prof]
                self.assertTrue(pdata["passed"], f"{port_key}/{prof} failed")
                self.assertAlmostEqual(pdata["max_brep_clash_mm3"], 0.0, places=4)
        self.assertGreaterEqual(usbc["ports"]["pad_standalone_j1"]["pad_inner_web_to_left_magnet_mm"], 2.05)
        self.assertGreaterEqual(usbc["ports"]["pad_standalone_j1"]["pad_outer_web_to_left_magnet_mm"], 0.30)

        # #108 / #175 5-pin pogo 3-state kinematics & real IPC/Mill-Max stackup verification.
        pogo = data["pogo_kinematics"]
        self.assertTrue(pogo["all_passed"])
        self.assertAlmostEqual(pogo["states_mm"]["unmated_compression_mm"], 0.0, places=3)
        self.assertAlmostEqual(pogo["states_mm"]["nominal_docked_compression_mm"], 0.698, delta=0.02)
        self.assertGreaterEqual(pogo["states_mm"]["wc_min_compression_mm"], 0.25)
        self.assertLessEqual(pogo["states_mm"]["wc_max_compression_mm"], 1.30)
        self.assertLessEqual(pogo["radial_alignment_mm"]["rss_mm"], pogo["radial_alignment_mm"]["allowable_mm"])
        self.assertLessEqual(pogo["radial_alignment_mm"]["z_rss_mm"], pogo["radial_alignment_mm"]["allowable_mm"])
        self.assertLessEqual(pogo["radial_alignment_mm"]["x_wc_mm"], pogo["radial_alignment_mm"]["allowable_mm"])
        self.assertIn("mill_max_829_insulator_height_mm", pogo["radial_alignment_mm"]["z_contributors_mm"])
        self.assertIn("mill_max_829_plunger_length_mm", pogo["states_mm"]["axial_contributors_mm"])

        # #108 Magnet force balance & 0.0000 mm^3 clash verification.
        mag = data["magnet_force_and_clearance"]
        self.assertTrue(mag["all_passed"])
        self.assertAlmostEqual(mag["max_brep_clash_mm3"], 0.0, places=4)
        self.assertGreaterEqual(mag["force_balance"]["worst_case_gap_1p45mm"]["safety_factor_vs_pogo"], 3.5)
        self.assertGreaterEqual(mag["force_balance"]["nominal_dp420_gap_1p20mm"]["safety_factor_vs_pogo"], 5.0)

        # Realistic assembled mass (Terminal + Pad brass bases, CNC shells, PCBs, speaker, magnets)
        self.assertGreater(data["total_assembly_mass_g"], 320.0)
        self.assertLess(data["total_assembly_mass_g"], 550.0)

    def test_02_step_and_named_obj_exports_exist_and_match_sha256(self) -> None:
        self.assertTrue(STEP_PATH.is_file(), f"Missing {STEP_PATH}")
        step_head = STEP_PATH.read_text(encoding="utf-8", errors="ignore")[:4096]
        self.assertTrue(step_head.startswith("ISO-10303-21;"), "Invalid STEP header")
        self.assertGreater(STEP_PATH.stat().st_size, 500_000, "Unified STEP assembly unexpectedly small")

        signoff = json.loads(SIGNOFF_PATH.read_text(encoding="utf-8"))
        sha_map = signoff["exported_sha256"]
        self.assertEqual(sha_map[STEP_PATH.name], _sha256(STEP_PATH))
        self.assertTrue(CABLES_STEP_PATH.is_file(), f"Missing {CABLES_STEP_PATH}")
        self.assertEqual(sha_map[CABLES_STEP_PATH.name], _sha256(CABLES_STEP_PATH))

        for comp_name in (*EXPECTED_EXPORT_COMPONENTS, *STANDALONE_EXPORT_COMPONENTS):
            obj_rel = f"exports/{comp_name}.obj"
            obj_path = ASSEMBLY_DIR / obj_rel
            self.assertTrue(obj_path.is_file(), f"Missing component OBJ {obj_path}")
            self.assertGreater(obj_path.stat().st_size, 100, f"Empty component OBJ {obj_path}")
            sample = obj_path.read_text(encoding="utf-8", errors="ignore")
            self.assertIn("\nv ", f"\n{sample}", f"OBJ missing vertices: {obj_path}")
            self.assertIn("\nf ", f"\n{sample}", f"OBJ missing faces: {obj_path}")
            self.assertIn(obj_rel, sha_map, f"Missing SHA-256 entry for {obj_rel}")
            self.assertEqual(sha_map[obj_rel], _sha256(obj_path), f"SHA-256 drift on {obj_rel}")

    def test_03_verification_report_and_eight_studio_renders(self) -> None:
        self.assertTrue(REPORT_PATH.is_file(), f"Missing {REPORT_PATH}")
        report = REPORT_PATH.read_text(encoding="utf-8")
        self.assertIn("0.00 mm", report)
        self.assertIn("GATE 1 #22 HOLD", report)
        self.assertIn("10.17 mm", report)
        self.assertNotIn(AUTODESK_URN_PREFIX, report.lower())

        for render_name in EXPECTED_RENDERS:
            png_path = RENDERS_DIR / render_name
            self.assertTrue(png_path.is_file(), f"Missing studio render {png_path}")
            raw = png_path.read_bytes()
            self.assertTrue(raw.startswith(PNG_MAGIC), f"Invalid PNG header in {png_path}")
            self.assertGreater(len(raw), 50_000, f"Suspiciously small PNG render {png_path}")
            width, height = struct.unpack_from(">II", raw, 16)
            self.assertEqual(
                (width, height),
                EXPECTED_RENDER_DIMENSIONS,
                f"Expected {EXPECTED_RENDER_DIMENSIONS} render for {render_name}, got {(width, height)}",
            )

    def test_04_real_cad_glb_compact_and_named_nodes(self) -> None:
        self.assertTrue(GLB_PATH.is_file(), f"Missing real-CAD GLB {GLB_PATH}")
        size_bytes = GLB_PATH.stat().st_size
        self.assertGreater(size_bytes, 20_000, "GLB unexpectedly small")
        self.assertLessEqual(
            size_bytes,
            MAX_GLB_BYTES,
            f"GLB size {size_bytes / (1024 * 1024):.2f} MB exceeds {MAX_GLB_BYTES / (1024 * 1024):.1f} MB budget",
        )
        gltf = _parse_glb_json_chunk(GLB_PATH)
        self.assertNotIn(
            "KHR_draco_mesh_compression",
            gltf.get("extensionsRequired", []),
            "GLB must stay uncompressed glTF 2.0 for stock Three.js loaders",
        )
        node_names = {node.get("name", "") for node in gltf.get("nodes", [])}
        for required_node in EXPECTED_EXPORT_COMPONENTS:
            self.assertIn(required_node, node_names, f"GLB missing named node '{required_node}'")

        # Verify docked hardware chassis unit-scale (meters) glTF bounding envelope (~78 x 107 x 50 mm in glTF Y-up),
        # excluding the rear toggleable USBC_Cable_* tails which protrude past Y = +67.0 mm.
        meshes = gltf.get("meshes", [])
        accessors = gltf.get("accessors", [])
        chassis_pos_accessors = []
        for node in gltf.get("nodes", []):
            node_name = node.get("name", "")
            if node_name.startswith("USBC_Cable_") or "mesh" not in node:
                continue
            mesh = meshes[node["mesh"]]
            for prim in mesh.get("primitives", []):
                pos_idx = prim.get("attributes", {}).get("POSITION")
                if pos_idx is not None:
                    acc = accessors[pos_idx]
                    if acc.get("type") == "VEC3" and "min" in acc and "max" in acc:
                        chassis_pos_accessors.append(acc)
        self.assertGreater(len(chassis_pos_accessors), 0, "GLB missing chassis VEC3 position accessors")
        spans_mm = [
            (max(a["max"][i] for a in chassis_pos_accessors) - min(a["min"][i] for a in chassis_pos_accessors)) * 1000.0
            for i in range(3)
        ]
        # glTF converts Blender Z-up -> Y-up, so sorted spans must match (50.0, 78.0, 107.0 mm).
        spans_sorted = sorted(spans_mm)
        self.assertAlmostEqual(spans_sorted[0], 50.0, delta=0.5)
        self.assertAlmostEqual(spans_sorted[1], 78.0, delta=0.5)
        self.assertAlmostEqual(spans_sorted[2], 107.0, delta=1.5)

    def test_05_autodesk_fusion_and_eagle_completely_decommissioned(self) -> None:
        ls_proc = subprocess.run(
            ["git", "ls-files"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
        tracked_files = ls_proc.stdout.splitlines()
        bad_files = [
            f
            for f in tracked_files
            if f.lower().endswith(FORBIDDEN_AUTODESK_EXTENSIONS)
            or pathlib.Path(f).name in ("fusion-signoff.json", "fusion-mcad-signoff.json")
        ]
        self.assertEqual(bad_files, [], f"Legacy Autodesk files still tracked in Git: {bad_files}")

        grep_proc = subprocess.run(
            ["git", "grep", "-i", AUTODESK_URN_PREFIX],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            grep_proc.returncode,
            1,
            f"git grep for Autodesk URNs expected exit code 1 (no matches), got {grep_proc.returncode}:\n{grep_proc.stdout}\n{grep_proc.stderr}",
        )
        self.assertEqual(grep_proc.stdout.strip(), "")

    def test_06_live_build123d_brep_datums_and_zero_interference(self) -> None:
        try:
            import build123d  # noqa: F401
        except ImportError:
            self.skipTest("build123d not installed in stdlib runner")

        import sys

        if str(ASSEMBLY_DIR) not in sys.path:
            sys.path.insert(0, str(ASSEMBLY_DIR))
        import build_docked_assembly as asm

        components = asm.assemble_docked_system()
        self.assertEqual(tuple(c.name for c in components), asm.EXPECTED_COMPONENT_NAMES)
        by_name = {c.name: c for c in components}
        self.assertEqual(len(by_name["OwO_Pad_Cherry_MX2A_Switches"].shape.solids()), 3)
        glass_vol_cm3 = by_name["OwO_Terminal_V3_AMOLED_Cover_Glass"].shape.volume / 1000.0
        self.assertAlmostEqual(glass_vol_cm3, 1.199, delta=0.02)

        # Verify all 4 N52 alignment magnets at X = +/-16.50, Z = 14.80 mm.
        for mag_name, expected_x in (
            ("OwO_Terminal_V3_Dock_Magnet_Left_N52", -16.50),
            ("OwO_Terminal_V3_Dock_Magnet_Right_N52", +16.50),
            ("OwO_Pad_Dock_Magnet_Left_N52", -16.50),
            ("OwO_Pad_Dock_Magnet_Right_N52", +16.50),
        ):
            mbb = by_name[mag_name].shape.bounding_box()
            self.assertAlmostEqual(0.5 * (mbb.min.X + mbb.max.X), expected_x, places=2)
            self.assertAlmostEqual(0.5 * (mbb.min.Z + mbb.max.Z), 14.80, places=2)

        datums = asm.verify_shared_world_datums(components)
        self.assertAlmostEqual(datums["docked_envelope_x_mm"], 78.0, places=2)
        self.assertAlmostEqual(datums["docked_envelope_y_mm"], 107.0, places=2)
        self.assertAlmostEqual(datums["docked_envelope_z_mm"], 50.0, places=2)
        self.assertAlmostEqual(datums["desk_plane_z_mm"], 0.0, places=3)
        self.assertAlmostEqual(datums["silicone_desk_gap_mm"], 1.0, places=3)
        self.assertAlmostEqual(datums["brass_skirt_z_min_mm"], 1.0, places=3)
        self.assertAlmostEqual(datums["brass_skirt_z_max_mm"], 4.5, places=3)
        self.assertAlmostEqual(datums["diffuser_rim_z_min_mm"], 4.5, places=3)
        self.assertAlmostEqual(datums["diffuser_rim_z_max_mm"], 6.62, places=3)
        self.assertAlmostEqual(datums["coplanar_diffuser_step_mm"], 0.0, places=3)
        self.assertAlmostEqual(datums["coplanar_brass_step_mm"], 0.0, places=3)
        self.assertAlmostEqual(datums["shell_bottom_datum_a_z_mm"], 6.7, places=3)
        self.assertAlmostEqual(datums["pcb_z_bottom_mm"], 7.3, places=2)
        self.assertAlmostEqual(datums["pogo_contact_centerline_z_mm"], 10.17, delta=0.02)
        self.assertAlmostEqual(datums["pogo_insulator_top_z_mm"], 11.44, delta=0.02)
        self.assertAlmostEqual(datums["terminal_pogo_tail_clearance_mm"], 1.47, delta=0.02)
        self.assertAlmostEqual(datums["pad_pogo_tail_clearance_mm"], 2.00, delta=0.05)
        self.assertAlmostEqual(datums["pad_switch_plate_z_min_mm"], 12.40, places=2)
        self.assertAlmostEqual(datums["pad_switch_plate_z_max_mm"], 13.90, places=2)
        self.assertGreaterEqual(datums["pad_keycap_top_z_mm"], 28.6)
        self.assertLessEqual(datums["pad_keycap_top_z_mm"], 29.0)

        report = asm.run_brep_interference_analysis(components)
        self.assertEqual(
            report["unintended_interference_count"],
            0,
            f"Unintended B-Rep interferences detected: {report['unintended_interference_pairs']}",
        )
        self.assertEqual(len(report["intentional_compliant_contacts"]), 3)
        self.assertEqual(len(report["gate1_dfm_findings"]), 0)
        pogo_contact = next(
            c
            for c in report["intentional_compliant_contacts"]
            if set(c["pair"]) == {"OwO_Terminal_V3_Main_PCB_FR4_ENIG", "OwO_Pad_Main_PCB_FR4_ENIG"}
        )
        self.assertGreaterEqual(pogo_contact["bbox_min_mm"][0], -6.4)
        self.assertLessEqual(pogo_contact["bbox_max_mm"][0], 6.4)
        self.assertGreaterEqual(pogo_contact["bbox_min_mm"][1], -0.90)
        self.assertLessEqual(pogo_contact["bbox_max_mm"][1], 0.35)
        self.assertGreaterEqual(pogo_contact["bbox_min_mm"][2], 9.50)
        self.assertLessEqual(pogo_contact["bbox_max_mm"][2], 10.90)

        # Live verification of #108 USB-C, pogo kinematics & magnet clearance/force balance.
        usbc = asm.verify_usbc_cable_clearances(components)
        self.assertTrue(usbc["all_passed"])
        pogo_kin = asm.verify_pogo_kinematics(datums)
        self.assertTrue(pogo_kin["all_passed"])
        mag_ver = asm.verify_magnet_force_and_clearance(components)
        self.assertTrue(mag_ver["all_passed"])
        self.assertAlmostEqual(mag_ver["max_brep_clash_mm3"], 0.0, places=4)

    def test_07_real_cad_glb_has_textured_kicad_pcbs_and_switch_plate(self) -> None:
        """Verify all 3 KiCad 10 PCB/plate nodes embed real Top+Bottom PBR PNGs & AMOLED face stays intact (#272)."""
        raw = GLB_PATH.read_bytes()
        gltf = _parse_glb_json_chunk(GLB_PATH)
        json_chunk_len, _ = struct.unpack_from("<I4s", raw, 12)
        bin_header_off = 20 + json_chunk_len
        bin_len, bin_type = struct.unpack_from("<I4s", raw, bin_header_off)
        self.assertEqual(bin_type, b"BIN\x00", "Expected binary BIN chunk after JSON chunk")
        bin_data = raw[bin_header_off + 8 : bin_header_off + 8 + bin_len]

        nodes_by_name = {node.get("name", ""): node for node in gltf.get("nodes", [])}
        meshes = gltf.get("meshes", [])
        materials = gltf.get("materials", [])
        textures = gltf.get("textures", [])
        images = gltf.get("images", [])
        buffer_views = gltf.get("bufferViews", [])
        accessors = gltf.get("accessors", [])

        self.assertGreaterEqual(len(images), 13, "Expected >= 13 embedded PNGs (12 PCB PBR + 1 AMOLED face)")

        def _decode_embedded_png(img_idx: int) -> tuple[int, int, int]:
            img = images[img_idx]
            self.assertNotIn("uri", img, f"GLB image[{img_idx}] must be embedded, not external uri={img.get('uri')}")
            self.assertIn("bufferView", img, f"GLB image[{img_idx}] missing bufferView")
            bv = buffer_views[img["bufferView"]]
            off = int(bv.get("byteOffset", 0))
            length = int(bv["byteLength"])
            png_bytes = bin_data[off : off + length]
            self.assertTrue(png_bytes.startswith(PNG_MAGIC), f"GLB image[{img_idx}] is not a valid PNG")
            w, h = struct.unpack_from(">II", png_bytes, 16)
            return w, h, length

        # Verify Mat_AMOLED_OwO_Face keeps its embedded 600x450 emissiveTexture (no white-screen regression).
        amoled_mat = next((m for m in materials if m.get("name") == "Mat_AMOLED_OwO_Face"), None)
        self.assertIsNotNone(amoled_mat, "Missing Mat_AMOLED_OwO_Face material")
        self.assertIn("emissiveTexture", amoled_mat, "Mat_AMOLED_OwO_Face missing emissiveTexture")
        amoled_img_idx = textures[amoled_mat["emissiveTexture"]["index"]]["source"]
        amoled_w, amoled_h, amoled_len = _decode_embedded_png(amoled_img_idx)
        self.assertEqual((amoled_w, amoled_h), (600, 450))
        self.assertGreater(amoled_len, 1000)

        board_specs = (
            ("OwO_Terminal_V3_Main_PCB_FR4_ENIG", True, 7.30),
            ("OwO_Pad_Main_PCB_FR4_ENIG", True, 7.30),
            ("OwO_Pad_FR4_Switch_Plate", False, 12.40),
        )
        for node_name, expect_3d_components, expected_z_min_mm in board_specs:
            self.assertIn(node_name, nodes_by_name, f"Missing node {node_name}")
            node = nodes_by_name[node_name]
            self.assertIn("mesh", node, f"Node {node_name} has no mesh")
            mesh = meshes[node["mesh"]]
            prims = mesh.get("primitives", [])
            self.assertGreater(len(prims), 0, f"Node {node_name} has no primitives")

            pbr_textured_mat_indices: set[int] = set()
            untextured_mat_indices: set[int] = set()
            textured_z_mins_mm: list[float] = []
            for prim in prims:
                pos_idx = prim.get("attributes", {}).get("POSITION")
                mat_idx = prim.get("material")
                if mat_idx is None:
                    continue
                pbr = materials[mat_idx].get("pbrMetallicRoughness", {})
                has_bc = "baseColorTexture" in pbr
                has_mr = "metallicRoughnessTexture" in pbr
                if has_bc and has_mr:
                    self.assertIn(
                        "TEXCOORD_0",
                        prim.get("attributes", {}),
                        f"Textured primitive on {node_name} missing TEXCOORD_0",
                    )
                    if pos_idx is not None and "min" in accessors[pos_idx]:
                        # glTF Y-up meters -> CAD Z is glTF Y (index 1).
                        textured_z_mins_mm.append(float(accessors[pos_idx]["min"][1]) * 1000.0)
                    for tex_key in ("baseColorTexture", "metallicRoughnessTexture"):
                        img_idx = textures[pbr[tex_key]["index"]]["source"]
                        w, h, nbytes = _decode_embedded_png(img_idx)
                        self.assertGreaterEqual(w, 512, f"{node_name} {tex_key} width {w} < 512")
                        self.assertGreaterEqual(h, 128, f"{node_name} {tex_key} height {h} < 128")
                        self.assertGreaterEqual(nbytes, 2048, f"{node_name} {tex_key} size {nbytes} < 2048 B")
                    pbr_textured_mat_indices.add(mat_idx)
                else:
                    untextured_mat_indices.add(mat_idx)

            self.assertGreaterEqual(
                len(pbr_textured_mat_indices),
                2,
                f"{node_name} must bind both Top and Bottom PBR BaseColor+MetallicRoughness textures",
            )
            self.assertAlmostEqual(
                min(textured_z_mins_mm),
                expected_z_min_mm,
                delta=0.15,
                msg=f"{node_name} textured substrate bottom Z mismatch",
            )
            if expect_3d_components:
                self.assertGreaterEqual(
                    len(untextured_mat_indices),
                    4,
                    f"{node_name} must retain KiCad 10 3D component materials alongside textured substrate",
                )


    def test_07_kinematic_terminal_shell_vertical_assembly_sweep_and_fpc_ribbon(self) -> None:
        """Regression (#304): Terminal Top Shell lowers straight -Z onto bolted PCB+Base+Diffuser+Speaker with 0 clash."""
        try:
            from build123d import Pos
        except ImportError:
            self.skipTest("build123d not installed in stdlib runner")

        import sys

        if str(ASSEMBLY_DIR) not in sys.path:
            sys.path.insert(0, str(ASSEMBLY_DIR))
        import build_docked_assembly as asm

        components = asm.assemble_docked_system()
        by_name = {c.name: c for c in components}

        # 1. Verify 3D 45-pin AMOLED COF FPC ribbon geometry is present and routes down to J4 mouth (~Z=9.65 mm).
        panel_comp = by_name["OwO_Terminal_V3_AMOLED_Panel_Module"]
        self.assertGreaterEqual(
            len(panel_comp.shape.solids()),
            3,
            "AMOLED panel module must include bare panel + 180-deg COF bend + cavity FPC tail to J4",
        )
        pbb = panel_comp.shape.bounding_box()
        self.assertLessEqual(pbb.min.Z, 10.2, f"FPC ribbon must route down to J4 (~Z=9.65 mm), got min Z={pbb.min.Z:.2f}")
        self.assertGreaterEqual(pbb.max.X, 26.0, f"180-deg COF bend must occupy +X relief pocket, got max X={pbb.max.X:.2f}")

        # 2. Kinematic -Z vertical lowering sweep of OWO-V3-SHL-001 onto bolted Base+Diffuser+PCB+Speaker.
        #    Bottom-open front pogo arch (Z=6.70..11.95 mm) eliminates assembly deadlock over Mill-Max 829 J3 & dowels.
        #    Filter PCB STEP solids to the real soldered board envelope (Z < 20 mm; excludes a stray floating 0.83 mm^3
        #    KiCad ECAD artifact at X=-37.8..-36.5, Z=32.4..33.2 outside the board).
        from build123d import Compound

        shell = by_name["OwO_Terminal_V3_Aluminum_Top_Shell"].shape
        # Check every real PCB solid in the front dock/pogo zone, rear USB-C zone, perimeter, or tall > 10 mm
        # (excludes a stray floating 0.83 mm^3 KiCad ECAD artifact at X=-37.8..-36.5, Z=32.4..33.2 outside the board).
        pcb_sweep_solids = [
            s
            for s in by_name["OwO_Terminal_V3_Main_PCB_FR4_ENIG"].shape.solids()
            if s.bounding_box().max.Z < 20.0
            and (
                s.bounding_box().min.Y < 11.0
                or s.bounding_box().max.Y > 47.0
                or s.bounding_box().min.X < -32.0
                or s.bounding_box().max.X > 32.0
                or s.bounding_box().max.Z > 10.5
            )
        ]
        self.assertGreater(len(pcb_sweep_solids), 20)
        base_subassembly = [
            ("OwO_Terminal_V3_Weighted_Base_Brass", by_name["OwO_Terminal_V3_Weighted_Base_Brass"].shape),
            ("OwO_Terminal_V3_Diffuser_Rim_Polycarbonate", by_name["OwO_Terminal_V3_Diffuser_Rim_Polycarbonate"].shape),
            ("OwO_Terminal_V3_Speaker_CES693118", by_name["OwO_Terminal_V3_Speaker_CES693118"].shape),
        ]
        for dz_mm in (20.0, 10.0, 5.0, 3.0, 1.5, 0.5, 0.0):
            shifted_shell = Pos(0.0, 0.0, dz_mm) * shell
            sbb = shifted_shell.bounding_box()
            for target_name, target_shape in base_subassembly:
                tbb = target_shape.bounding_box()
                if (
                    sbb.max.X <= tbb.min.X + 1e-4
                    or tbb.max.X <= sbb.min.X + 1e-4
                    or sbb.max.Y <= tbb.min.Y + 1e-4
                    or tbb.max.Y <= sbb.min.Y + 1e-4
                    or sbb.max.Z <= tbb.min.Z + 1e-4
                    or tbb.max.Z <= sbb.min.Z + 1e-4
                ):
                    continue
                inter = shifted_shell.intersect(target_shape)
                vol = sum(s.volume for s in inter.solids()) if inter else 0.0
                self.assertLessEqual(
                    vol,
                    1e-3,
                    f"Kinematic -Z assembly clash at dz=+{dz_mm:.1f} mm between Top Shell and {target_name}: {vol:.4f} mm^3",
                )
            pcb_clash_mm3 = 0.0
            for sol in pcb_sweep_solids:
                tbb = sol.bounding_box()
                if (
                    sbb.max.X <= tbb.min.X + 1e-4
                    or tbb.max.X <= sbb.min.X + 1e-4
                    or sbb.max.Y <= tbb.min.Y + 1e-4
                    or tbb.max.Y <= sbb.min.Y + 1e-4
                    or sbb.max.Z <= tbb.min.Z + 1e-4
                    or tbb.max.Z <= sbb.min.Z + 1e-4
                ):
                    continue
                inter = shifted_shell.intersect(sol)
                pcb_clash_mm3 += sum(s.volume for s in inter.solids()) if inter else 0.0
            self.assertLessEqual(
                pcb_clash_mm3,
                1e-3,
                f"Kinematic -Z assembly clash at dz=+{dz_mm:.1f} mm between Top Shell and PCB: {pcb_clash_mm3:.4f} mm^3",
            )


if __name__ == "__main__":
    unittest.main()
