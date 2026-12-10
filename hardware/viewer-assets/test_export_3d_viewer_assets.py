#!/usr/bin/env python3
"""Unit and integration tests for the canonical 3D Viewer asset pack exporter (#259)."""

from __future__ import annotations

import hashlib
import json
import pathlib
import struct
import tempfile
import unittest

import export_3d_viewer_assets as exporter

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
MODELS_DIR = REPO_ROOT / "hardware" / "viewer-assets" / "models"
BLOWOUT_PATH = MODELS_DIR / "blowout-offsets.json"
MANIFEST_PATH = MODELS_DIR / "models-manifest.json"


def _make_minimal_glb(node_names: list[str]) -> bytes:
    """Build a minimal valid glTF 2.0 GLB with the given node names for unit testing."""
    gltf = {
        "asset": {"version": "2.0"},
        "nodes": [{"name": name} for name in node_names],
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    pad = (-len(json_bytes)) % 4
    json_bytes += b" " * pad
    total_length = 12 + 8 + len(json_bytes)
    header = struct.pack("<4sII", b"glTF", 2, total_length)
    chunk_header = struct.pack("<I4s", len(json_bytes), b"JSON")
    return header + chunk_header + json_bytes


class TestCoordinateAndGlbHelpers(unittest.TestCase):
    """Unit tests for coordinate conversion, GLB parsing, and budget checks."""

    def test_cad_mm_to_gltf_m_converts_z_up_to_y_up(self) -> None:
        # CAD (X, Y, Z) mm -> glTF (X, Z, -Y) meters
        self.assertEqual(exporter.cad_mm_to_gltf_m((10.0, -48.0, 146.0)), [0.01, 0.146, 0.048])
        self.assertEqual(exporter.cad_mm_to_gltf_m((0.0, 0.0, 0.0)), [0.0, 0.0, 0.0])
        # Negative zero must normalize to +0.0 for deterministic JSON serialization.
        converted = exporter.cad_mm_to_gltf_m((0.0, 0.0, 0.0))
        self.assertEqual(json.dumps(converted), "[0.0, 0.0, 0.0]")

    def test_parse_glb_node_names_reads_valid_glb(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            glb_path = pathlib.Path(tmpdir) / "sample.glb"
            glb_path.write_bytes(_make_minimal_glb(["Node_A", "Node_B"]))
            self.assertEqual(exporter.parse_glb_node_names(glb_path), ["Node_A", "Node_B"])

    def test_parse_glb_node_names_rejects_corrupt_header(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_path = pathlib.Path(tmpdir) / "bad.glb"
            bad_path.write_bytes(b"NOT_A_GLB_FILE_AT_ALL")
            with self.assertRaises(ValueError):
                exporter.parse_glb_node_names(bad_path)

    def test_parse_glb_node_names_rejects_duplicate_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            dup_path = pathlib.Path(tmpdir) / "dup.glb"
            dup_path.write_bytes(_make_minimal_glb(["Dup_Node", "Dup_Node"]))
            with self.assertRaises(ValueError):
                exporter.parse_glb_node_names(dup_path)

    def test_validate_bundle_budget_rejects_oversized_file(self) -> None:
        entries = [
            {"path": "huge.glb", "bytes": exporter.MAX_FILE_BYTES + 1},
        ]
        with self.assertRaises(ValueError):
            exporter.validate_bundle_budget(entries)

    def test_validate_bundle_budget_rejects_insufficient_headroom(self) -> None:
        entries = [
            {"path": f"part_{i}.glb", "bytes": 3_500_000}
            for i in range(4)  # 14,000,000 bytes > 16 MiB - 3 MiB (13,631,488)
        ]
        with self.assertRaises(ValueError):
            exporter.validate_bundle_budget(entries)

    def test_validate_node_parity_rejects_orphaned_offset(self) -> None:
        with self.assertRaises(ValueError):
            exporter.assert_zero_orphaned_offsets(
                model_id="test_model",
                glb_nodes=["Real_Node"],
                mode_name="full_blowout",
                mode_nodes={"Real_Node": {}, "Ghost_Orphan_Node": {}},
            )


class TestCanonicalViewerAssetPack(unittest.TestCase):
    """Integration tests verifying committed JSON assets match Python sources & GLB scene graphs."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.blowout = json.loads(BLOWOUT_PATH.read_text(encoding="utf-8"))
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    def test_schema_versions_and_required_models(self) -> None:
        self.assertEqual(self.blowout["schemaVersion"], 1)
        self.assertEqual(self.manifest["schemaVersion"], 1)
        expected_models = {
            "docked_cad",
            "docked_components",
            "terminal_components",
            "pad_components",
        }
        self.assertEqual(set(self.blowout["models"].keys()), expected_models)
        self.assertEqual(set(self.manifest["models"].keys()), expected_models)
        expected_modes = ["assembled", "cutaway", "full_blowout", "pcb_ic_blowout"]
        self.assertEqual(self.blowout["modes"], expected_modes)

    def test_every_offset_node_exists_in_target_glb(self) -> None:
        for model_id, model_entry in self.blowout["models"].items():
            glb_path = REPO_ROOT / model_entry["glbPath"]
            self.assertTrue(glb_path.is_file(), f"Missing GLB for {model_id}: {glb_path}")
            glb_nodes = set(exporter.parse_glb_node_names(glb_path))
            self.assertEqual(model_entry["nodeCount"], len(glb_nodes))

            for mode_name in self.blowout["modes"]:
                self.assertIn(mode_name, model_entry["modes"], f"{model_id} missing mode {mode_name}")
                mode_nodes = model_entry["modes"][mode_name]["nodes"]
                # Exact 1:1 coverage: zero orphaned offsets AND zero unmapped GLB nodes.
                self.assertEqual(
                    set(mode_nodes.keys()),
                    glb_nodes,
                    f"Node mismatch in {model_id}.{mode_name}",
                )
                for node_name, spec in mode_nodes.items():
                    self.assertEqual(len(spec["cadOffsetMm"]), 3)
                    self.assertEqual(len(spec["gltfOffsetM"]), 3)
                    self.assertIsInstance(spec["visible"], bool)
                    expected_gltf = exporter.cad_mm_to_gltf_m(tuple(spec["cadOffsetMm"]))
                    for actual, expected in zip(spec["gltfOffsetM"], expected_gltf):
                        self.assertAlmostEqual(
                            actual,
                            expected,
                            places=6,
                            msg=f"{model_id}.{mode_name}.{node_name} gltfOffsetM mismatch",
                        )

            for xray_node in model_entry.get("xrayNodes", []):
                self.assertIn(xray_node, glb_nodes, f"Orphaned xrayNode {xray_node} in {model_id}")

    def test_parity_with_python_blowout_tables(self) -> None:
        # 1. docked_cad full_blowout matches render_docked_assembly.py BLOWOUT_OFFSETS_MM
        cad_table = exporter.extract_docked_cad_offsets_mm(REPO_ROOT)
        cad_full = self.blowout["models"]["docked_cad"]["modes"]["full_blowout"]["nodes"]
        for name, expected_mm in cad_table.items():
            self.assertEqual(cad_full[name]["cadOffsetMm"], [round(v, 3) for v in expected_mm])
            self.assertTrue(cad_full[name]["visible"])

        # 2. terminal_components matches terminal-v3/exports/components_manifest.json (built by blowout_layout.py)
        term_manifest = json.loads(
            (REPO_ROOT / "hardware/blender/terminal-v3/exports/components_manifest.json").read_text(encoding="utf-8")
        )
        term_full = self.blowout["models"]["terminal_components"]["modes"]["full_blowout"]["nodes"]
        term_pcb = self.blowout["models"]["terminal_components"]["modes"]["pcb_ic_blowout"]["nodes"]
        for comp in term_manifest["components"]:
            name = comp["object_name"]
            for actual, expected in zip(term_full[name]["cadOffsetMm"], comp["full_blowout_offset_mm"]):
                self.assertAlmostEqual(actual, expected, places=3, msg=f"terminal full_blowout drift on {name}")
            if comp["pcb_ic_blowout_offset_mm"] is None:
                self.assertFalse(term_pcb[name]["visible"])
            else:
                self.assertTrue(term_pcb[name]["visible"])
                for actual, expected in zip(term_pcb[name]["cadOffsetMm"], comp["pcb_ic_blowout_offset_mm"]):
                    self.assertAlmostEqual(actual, expected, places=3, msg=f"terminal pcb_ic_blowout drift on {name}")

        # 3. pad_components matches blowout_pad.py FULL_BLOWOUT_OFFSETS_MM and PCB_IC_BLOWOUT_OFFSETS_MM
        pad_full_table, pad_pcb_table = exporter.extract_pad_offsets_mm(REPO_ROOT)
        pad_manifest = json.loads(
            (REPO_ROOT / "hardware/blender/owo-pad/exports/components_manifest.json").read_text(encoding="utf-8")
        )
        pad_full = self.blowout["models"]["pad_components"]["modes"]["full_blowout"]["nodes"]
        pad_pcb = self.blowout["models"]["pad_components"]["modes"]["pcb_ic_blowout"]["nodes"]
        for comp in pad_manifest["components"]:
            name = comp["object_name"]
            cat = comp["category"]
            self.assertEqual(pad_full[name]["cadOffsetMm"], [round(v, 3) for v in pad_full_table[cat]])
            if cat in pad_pcb_table:
                self.assertTrue(pad_pcb[name]["visible"])
                self.assertEqual(pad_pcb[name]["cadOffsetMm"], [round(v, 3) for v in pad_pcb_table[cat]])
            else:
                self.assertFalse(pad_pcb[name]["visible"])

        # 4. docked_components matches build_docked_system.py + blowout_pad.py with forward gap
        term_cat_table = exporter.extract_docked_terminal_category_offsets_mm(REPO_ROOT)
        docked_manifest = json.loads(
            (REPO_ROOT / "hardware/blender/docked/exports/components_manifest.json").read_text(encoding="utf-8")
        )
        docked_full = self.blowout["models"]["docked_components"]["modes"]["full_blowout"]["nodes"]
        for comp in docked_manifest["components"]:
            name = comp["object_name"]
            cat = comp["category"]
            if name.startswith("OwO_Terminal_V3_"):
                if cat in term_cat_table:
                    self.assertEqual(docked_full[name]["cadOffsetMm"], [round(v, 3) for v in term_cat_table[cat]])
            else:
                px, py, pz = pad_full_table[cat]
                expected = [round(px, 3), round(py - exporter.DOCKED_PAD_FORWARD_GAP_MM, 3), round(pz, 3)]
                self.assertEqual(docked_full[name]["cadOffsetMm"], expected)

    def test_camera_presets_complete_and_unit_consistent(self) -> None:
        required_presets = {
            "hero",
            "front",
            "rear",
            "left",
            "right",
            "top",
            "bottom",
            "amoled",
            "plinth",
            "pogo_dock",
        }
        presets = self.manifest["cameraPresets"]
        self.assertEqual(set(presets.keys()), required_presets)
        for preset_id, preset in presets.items():
            self.assertEqual(
                preset["positionM"],
                exporter.cad_mm_to_gltf_m(tuple(preset["positionMm"])),
                f"Preset {preset_id} positionM mismatch",
            )
            self.assertEqual(
                preset["targetM"],
                exporter.cad_mm_to_gltf_m(tuple(preset["targetMm"])),
                f"Preset {preset_id} targetM mismatch",
            )

    def test_manifest_sha256_and_bundle_budget(self) -> None:
        staged_files: list[dict[str, object]] = []
        blowout_ref = self.manifest["blowoutOffsets"]
        staged_files.append(blowout_ref)
        for model_entry in self.manifest["models"].values():
            staged_files.append(model_entry["glb"])
            if model_entry["componentsManifest"] is not None:
                staged_files.append(model_entry["componentsManifest"])

        total_bytes = 0
        for item in staged_files:
            file_path = REPO_ROOT / str(item["path"])
            self.assertTrue(file_path.is_file(), f"Missing manifest asset: {file_path}")
            raw = file_path.read_bytes()
            self.assertEqual(item["bytes"], len(raw), f"Byte size mismatch for {item['path']}")
            self.assertEqual(
                item["sha256"],
                hashlib.sha256(raw).hexdigest(),
                f"SHA-256 mismatch for {item['path']}",
            )
            self.assertLessEqual(len(raw), exporter.MAX_FILE_BYTES)
            total_bytes += len(raw)

        manifest_bytes = MANIFEST_PATH.stat().st_size
        self.assertLessEqual(manifest_bytes, exporter.MAX_FILE_BYTES)
        self.assertEqual(self.manifest["bundleBudget"]["totalBytes"], total_bytes)
        self.assertLessEqual(
            total_bytes + manifest_bytes,
            exporter.MAX_TOTAL_BYTES - exporter.MIN_HEADROOM_BYTES,
        )

    def test_exporter_check_mode_is_deterministic(self) -> None:
        self.assertEqual(exporter.main(["--repo-root", str(REPO_ROOT), "--check"]), 0)

    def test_kicad_bom_parity_145_terminal_and_79_pad_refdes(self) -> None:
        """Verify 100% KiCad 10 populated RefDes parity (145 Terminal + 79 Pad) across GLBs & manifests (#273)."""
        schem_manifest = json.loads(
            (REPO_ROOT / "hardware/viewer-assets/schematics/schematics-manifest.json").read_text(encoding="utf-8")
        )
        term_schem_refs = {d["designator"] for d in schem_manifest["boards"]["terminal"]["designators"]}
        pad_schem_refs = {d["designator"] for d in schem_manifest["boards"]["pad"]["designators"]}

        term_manifest = json.loads(
            (REPO_ROOT / "hardware/blender/terminal-v3/exports/components_manifest.json").read_text(encoding="utf-8")
        )
        pad_manifest = json.loads(
            (REPO_ROOT / "hardware/blender/owo-pad/exports/components_manifest.json").read_text(encoding="utf-8")
        )
        docked_manifest = json.loads(
            (REPO_ROOT / "hardware/blender/docked/exports/components_manifest.json").read_text(encoding="utf-8")
        )

        term_pcb_parts = [c for c in term_manifest["components"] if c["object_name"].startswith("OwO_Terminal_V3_PCB_")]
        pad_pcb_parts = [c for c in pad_manifest["components"] if c["object_name"].startswith("OwO_Pad_PCB_")]
        docked_term_parts = [c for c in docked_manifest["components"] if c["object_name"].startswith("OwO_Terminal_V3_PCB_")]
        docked_pad_parts = [c for c in docked_manifest["components"] if c["object_name"].startswith("OwO_Pad_PCB_")]

        self.assertEqual(len(term_pcb_parts), 145)
        self.assertEqual(len(pad_pcb_parts), 79)
        self.assertEqual(len(docked_term_parts), 145)
        self.assertEqual(len(docked_pad_parts), 79)

        term_refs = {c["designator"] for c in term_pcb_parts}
        pad_refs = {c["designator"] for c in pad_pcb_parts}
        self.assertEqual(term_refs, {c["designator"] for c in docked_term_parts})
        self.assertEqual(pad_refs, {c["designator"] for c in docked_pad_parts})
        self.assertTrue(term_refs.issubset(term_schem_refs), f"Unmapped Terminal RefDes: {term_refs - term_schem_refs}")
        self.assertTrue(pad_refs.issubset(pad_schem_refs), f"Unmapped Pad RefDes: {pad_refs - pad_schem_refs}")
        self.assertEqual(pad_manifest["rear_usbc_xz_mm"], [-29.0, 10.63])


if __name__ == "__main__":
    unittest.main()
