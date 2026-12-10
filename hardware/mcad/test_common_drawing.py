#!/usr/bin/env python3
"""Unit tests for shared hardware/mcad/common_drawing.py helpers."""

from __future__ import annotations

import os
import pathlib
import sys
import unittest
from unittest import mock

MCAD_ROOT = pathlib.Path(__file__).resolve().parent
if str(MCAD_ROOT) not in sys.path:
    sys.path.insert(0, str(MCAD_ROOT))

import common_drawing  # noqa: E402


class CommonDrawingTest(unittest.TestCase):
    def test_wrap_drawing_callouts_numbers_and_wraps(self) -> None:
        wrapped = common_drawing.wrap_drawing_callouts(
            ["DATUM A: bottom base plane +/-0.05 mm across full 78 mm footprint"],
            max_width=36,
        )
        self.assertGreaterEqual(len(wrapped), 2)
        self.assertTrue(wrapped[0].startswith("01. "))
        self.assertTrue(all(len(line) <= 36 for line in wrapped))
        self.assertTrue(wrapped[1].startswith("    "))

    def test_render_title_block_svg_escapes_xml_and_truncates(self) -> None:
        svg_lines = common_drawing.render_title_block_svg(
            198.0,
            144.0,
            90.0,
            57.0,
            [("PART & REV", "OWO-TEST <A> " + "X" * 80), ("MATERIAL", "6061-T6")],
            max_val_chars=20,
        )
        joined = "\n".join(svg_lines)
        self.assertIn("PART &amp; REV", joined)
        self.assertIn("OWO-TEST &lt;A&gt;", joined)
        self.assertIn("<line ", joined)

    def test_render_title_block_svg_rejects_empty_rows(self) -> None:
        with self.assertRaises(ValueError):
            common_drawing.render_title_block_svg(0.0, 0.0, 90.0, 50.0, [])

    def test_ensure_macos_cairo_library_path_idempotent(self) -> None:
        with mock.patch.object(sys, "platform", "darwin"):
            with mock.patch.object(pathlib.Path, "is_dir", return_value=True):
                with mock.patch.dict(os.environ, {"DYLD_FALLBACK_LIBRARY_PATH": ""}, clear=False):
                    common_drawing.ensure_macos_cairo_library_path()
                    first = os.environ["DYLD_FALLBACK_LIBRARY_PATH"]
                    common_drawing.ensure_macos_cairo_library_path()
                    second = os.environ["DYLD_FALLBACK_LIBRARY_PATH"]
                    self.assertEqual(first, "/opt/homebrew/lib")
                    self.assertEqual(second, "/opt/homebrew/lib")


if __name__ == "__main__":
    unittest.main()
