#!/usr/bin/env python3
"""Unit tests for scripts/check-override-ratchet.py (ADR-0017)."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import tempfile
import unittest

SCRIPT_PATH = pathlib.Path(__file__).resolve().parent / "check-override-ratchet.py"


def load_ratchet_module():
    spec = importlib.util.spec_from_file_location("check_override_ratchet", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OverrideRatchetTest(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = load_ratchet_module()

    def _write(self, root: pathlib.Path, rel: str, content: str) -> None:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_passes_at_exact_ceiling_and_reports_ratchet_available(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self._write(root, "hardware/blowout/a.py", "x = 1\ny = 2\n")
            self._write(root, "hardware/mcad/owo-pad/build_pad_mcad.py", "a\nb\nc\n")
            self._write(root, "hardware/mcad/owo-terminal/build_terminal_mcad.py", "d\n")
            self._write(root, "host/web/src/demo.ts", "const x = y as unknown as number;\n")
            self._write(root, "host/web/tests/demo.test.ts", "const z = w as unknown as string;\n")
            self._write(
                root,
                "host/web/src/pad-hid-transport.ts",
                "dispatchPromise.catch(() => {});\n",
            )
            ceiling_path = root / "scripts" / "override-ceiling.json"
            self._write(
                root,
                "scripts/override-ceiling.json",
                json.dumps(
                    {
                        "schema_version": 1,
                        "ceilings": {
                            "legacy_blender_py_loc": 2,
                            "mcad_god_files_loc": 5,
                            "ts_as_unknown_as_src": 1,
                            "silent_drop_sites": 1,
                        },
                    }
                ),
            )
            passed, lines, actuals, _ = self.mod.evaluate_ratchet(root, ceiling_path)
            self.assertTrue(passed)
            self.assertEqual(actuals["legacy_blender_py_loc"], 2)
            self.assertEqual(actuals["mcad_god_files_loc"], 4)
            self.assertEqual(actuals["ts_as_unknown_as_src"], 1)
            self.assertEqual(actuals["silent_drop_sites"], 1)
            self.assertTrue(any("ratchet available: -1" in line for line in lines))

    def test_fails_when_ceiling_exceeded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self._write(root, "hardware/mockups/old.py", "line1\nline2\nline3\n")
            ceiling_path = root / "scripts" / "override-ceiling.json"
            self._write(
                root,
                "scripts/override-ceiling.json",
                json.dumps(
                    {
                        "schema_version": 1,
                        "ceilings": {
                            "legacy_blender_py_loc": 2,
                            "mcad_god_files_loc": 0,
                            "ts_as_unknown_as_src": 0,
                            "silent_drop_sites": 0,
                        },
                    }
                ),
            )
            passed, lines, _, _ = self.mod.evaluate_ratchet(root, ceiling_path)
            self.assertFalse(passed)
            self.assertTrue(any("FAIL  legacy_blender_py_loc" in line for line in lines))


if __name__ == "__main__":
    unittest.main()
