"""Unit and integration tests for offline KiCad 10 Black & Gold PBR PCB textures."""

from __future__ import annotations

import hashlib
import json
import pathlib
import struct
import sys
import tempfile
import unittest
import zlib

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parents[2]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import bake_pcb_pbr_textures as baker  # noqa: E402

try:
    import numpy as np
    from PIL import Image

    HAS_PIL_NUMPY = True
except ImportError:
    HAS_PIL_NUMPY = False


def _paeth_predictor(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def read_png_dimensions(png_bytes: bytes) -> tuple[int, int]:
    """Read (width, height) from a PNG IHDR chunk using stdlib only."""
    if len(png_bytes) < 24 or png_bytes[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG signature")
    if png_bytes[12:16] != b"IHDR":
        raise ValueError("Missing PNG IHDR chunk")
    width, height = struct.unpack(">II", png_bytes[16:24])
    return width, height


def decode_png_rgb_pixels(png_path: pathlib.Path) -> tuple[int, int, list[tuple[int, int, int]]]:
    """Decode PNG into (width, height, list_of_rgb_tuples).

    Uses Pillow when available for speed; falls back to a pure-stdlib PNG decoder
    so all pixel-presence assertions run in bare GitHub CI runners without Pillow.
    """
    if HAS_PIL_NUMPY:
        with Image.open(png_path) as img:
            rgb = img.convert("RGB")
            raw_rgb = rgb.tobytes()
            return (
                rgb.width,
                rgb.height,
                [(raw_rgb[i], raw_rgb[i + 1], raw_rgb[i + 2]) for i in range(0, len(raw_rgb), 3)],
            )

    data = png_path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Invalid PNG signature in {png_path}")

    pos = 8
    width = height = bit_depth = color_type = interlace = 0
    palette: list[tuple[int, int, int]] = []
    idat_chunks: list[bytes] = []

    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        chunk_type = data[pos + 4 : pos + 8]
        chunk_data = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if chunk_type == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(
                ">IIBBBBB", chunk_data
            )
        elif chunk_type == b"PLTE":
            palette = [
                (chunk_data[i], chunk_data[i + 1], chunk_data[i + 2])
                for i in range(0, len(chunk_data), 3)
            ]
        elif chunk_type == b"IDAT":
            idat_chunks.append(chunk_data)
        elif chunk_type == b"IEND":
            break

    if bit_depth != 8 or interlace != 0:
        raise ValueError(f"Unsupported PNG format: bit_depth={bit_depth}, interlace={interlace}")
    bpp_map = {2: 3, 3: 1, 6: 4}
    if color_type not in bpp_map:
        raise ValueError(f"Unsupported PNG color_type={color_type}")
    bpp = bpp_map[color_type]

    raw = zlib.decompress(b"".join(idat_chunks))
    stride = width * bpp
    prev_row = bytearray(stride)
    pixels: list[tuple[int, int, int]] = []

    offset = 0
    for _y in range(height):
        filt = raw[offset]
        offset += 1
        row = bytearray(raw[offset : offset + stride])
        offset += stride

        if filt == 1:  # Sub
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif filt == 2:  # Up
            for i in range(stride):
                row[i] = (row[i] + prev_row[i]) & 0xFF
        elif filt == 3:  # Average
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev_row[i]) >> 1)) & 0xFF
        elif filt == 4:  # Paeth
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                up = prev_row[i]
                up_left = prev_row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth_predictor(left, up, up_left)) & 0xFF
        elif filt != 0:
            raise ValueError(f"Unsupported PNG filter type {filt}")

        if color_type == 3:
            pixels.extend(palette[idx] for idx in row)
        elif color_type == 2:
            pixels.extend((row[i], row[i + 1], row[i + 2]) for i in range(0, stride, 3))
        else:  # color_type == 6 (RGBA)
            pixels.extend((row[i], row[i + 1], row[i + 2]) for i in range(0, stride, 4))

        prev_row = row

    return width, height, pixels


def _color_dist(a: tuple[int, int, int], b: tuple[int, int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


class TestPbrMaterialSpec(unittest.TestCase):
    def test_locked_black_and_gold_material_constants(self) -> None:
        self.assertEqual(baker.MATERIALS["substrate"]["rgb"], (0x0B, 0x0D, 0x10))
        self.assertAlmostEqual(baker.MATERIALS["substrate"]["metallic"], 0.04)
        self.assertAlmostEqual(baker.MATERIALS["substrate"]["roughness"], 0.40)

        self.assertEqual(baker.MATERIALS["masked_copper"]["rgb"], (0x14, 0x18, 0x1E))
        self.assertAlmostEqual(baker.MATERIALS["masked_copper"]["metallic"], 0.08)
        self.assertAlmostEqual(baker.MATERIALS["masked_copper"]["roughness"], 0.33)

        self.assertEqual(baker.MATERIALS["enig_gold"]["rgb"], (0xE6, 0xB8, 0x4C))
        self.assertAlmostEqual(baker.MATERIALS["enig_gold"]["metallic"], 0.96)
        self.assertAlmostEqual(baker.MATERIALS["enig_gold"]["roughness"], 0.18)

        self.assertEqual(baker.MATERIALS["silkscreen"]["rgb"], (0xF2, 0xF4, 0xF7))
        self.assertAlmostEqual(baker.MATERIALS["silkscreen"]["metallic"], 0.0)
        self.assertAlmostEqual(baker.MATERIALS["silkscreen"]["roughness"], 0.68)

    @unittest.skipUnless(HAS_PIL_NUMPY, "numpy/Pillow not installed")
    def test_composite_pcb_pbr_layers_and_gltf_mr_channels(self) -> None:
        # 1x5 strip testing all 5 combinations:
        # 0: substrate, 1: masked copper, 2: ENIG gold (Cu ∩ Mask),
        # 3: silkscreen over substrate, 4: silkscreen clipped by mask opening over ENIG
        cu = np.array([[0.0, 1.0, 1.0, 0.0, 1.0]], dtype=np.float32)
        mask = np.array([[0.0, 0.0, 1.0, 0.0, 1.0]], dtype=np.float32)
        silk = np.array([[0.0, 0.0, 0.0, 1.0, 1.0]], dtype=np.float32)

        albedo, mr = baker.composite_pbr_arrays(cu, mask, silk)

        # BaseColor RGB
        self.assertEqual(tuple(int(v) for v in albedo[0, 0]), (0x0B, 0x0D, 0x10))
        self.assertEqual(tuple(int(v) for v in albedo[0, 1]), (0x14, 0x18, 0x1E))
        self.assertEqual(tuple(int(v) for v in albedo[0, 2]), (0xE6, 0xB8, 0x4C))
        self.assertEqual(tuple(int(v) for v in albedo[0, 3]), (0xF2, 0xF4, 0xF7))
        # Mask opening clips silkscreen so ENIG gold remains exposed
        self.assertEqual(tuple(int(v) for v in albedo[0, 4]), (0xE6, 0xB8, 0x4C))

        # glTF 2.0 MetallicRoughness: R=255, G=Roughness, B=Metallic
        self.assertEqual(tuple(int(v) for v in mr[0, 0]), (255, round(0.40 * 255), round(0.04 * 255)))
        self.assertEqual(tuple(int(v) for v in mr[0, 1]), (255, round(0.33 * 255), round(0.08 * 255)))
        self.assertEqual(tuple(int(v) for v in mr[0, 2]), (255, round(0.18 * 255), round(0.96 * 255)))
        self.assertEqual(tuple(int(v) for v in mr[0, 3]), (255, round(0.68 * 255), round(0.00 * 255)))
        self.assertEqual(tuple(int(v) for v in mr[0, 4]), (255, round(0.18 * 255), round(0.96 * 255)))


class TestCommittedPcbTextures(unittest.TestCase):
    def setUp(self) -> None:
        self.textures_dir = REPO_ROOT / "hardware/viewer-assets/pcb-textures"
        self.manifest_path = self.textures_dir / "pcb-textures-manifest.json"

    def test_verify_committed_assets_passes(self) -> None:
        errors = baker.verify_committed_assets(REPO_ROOT, self.textures_dir)
        self.assertEqual(errors, [], "Committed PCB textures failed checks:\n" + "\n".join(errors))

    def test_manifest_schema_aspect_ratios_hashes_and_size_caps(self) -> None:
        self.assertTrue(self.manifest_path.is_file(), f"Missing {self.manifest_path}")
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))

        self.assertEqual(manifest.get("schemaVersion"), 1)
        uv = manifest.get("uvConvention", {})
        self.assertIn("bottomMirrored", uv)
        self.assertFalse(uv["bottomMirrored"])
        self.assertEqual(
            set(manifest.get("boards", {}).keys()),
            {"terminal", "pad", "pad-switch-plate"},
        )

        for board_id, board in manifest["boards"].items():
            width_mm = board["boardSizeMm"]["width"]
            height_mm = board["boardSizeMm"]["height"]
            expected_aspect = width_mm / height_mm
            expected_w_px = board["textureSizePx"]["width"]
            expected_h_px = board["textureSizePx"]["height"]
            actual_aspect = expected_w_px / expected_h_px
            rel_err = abs(actual_aspect - expected_aspect) / expected_aspect
            self.assertLessEqual(
                rel_err,
                0.005,
                f"{board_id}: texture aspect {actual_aspect:.5f} != Edge.Cuts aspect {expected_aspect:.5f}",
            )

            for side in ("top", "bottom"):
                side_obj = board["sides"][side]
                for map_key in ("baseColor", "metallicRoughness"):
                    entry = side_obj[map_key]
                    png_path = self.textures_dir / entry["file"]
                    self.assertTrue(png_path.is_file(), f"Missing {png_path}")
                    raw = png_path.read_bytes()
                    self.assertLessEqual(
                        len(raw),
                        baker.MAX_TEXTURE_BYTES,
                        f"{entry['file']} is {len(raw)} bytes > {baker.MAX_TEXTURE_BYTES} bytes",
                    )
                    self.assertEqual(entry["sizeBytes"], len(raw))
                    self.assertEqual(entry["sha256"], hashlib.sha256(raw).hexdigest())
                    w_px, h_px = read_png_dimensions(raw)
                    self.assertEqual((w_px, h_px), (expected_w_px, expected_h_px))

    def test_pixel_presence_enig_copper_silkscreen_and_gltf_mr_channels(self) -> None:
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))

        # Terminal and Pad must have ENIG gold, masked copper traces, white silkscreen, and Matte Black LPI
        for board_id in ("terminal", "pad"):
            for side in ("top", "bottom"):
                side_obj = manifest["boards"][board_id]["sides"][side]
                albedo_path = self.textures_dir / side_obj["baseColor"]["file"]
                mr_path = self.textures_dir / side_obj["metallicRoughness"]["file"]

                _w, _h, albedo_px = decode_png_rgb_pixels(albedo_path)
                _mw, _mh, mr_px = decode_png_rgb_pixels(mr_path)

                substrate_count = 0
                copper_count = 0
                enig_count = 0
                silk_count = 0
                for rgb in albedo_px:
                    if _color_dist(rgb, (0x0B, 0x0D, 0x10)) <= 6:
                        substrate_count += 1
                    elif _color_dist(rgb, (0x14, 0x18, 0x1E)) <= 6:
                        copper_count += 1
                    elif _color_dist(rgb, (0xE6, 0xB8, 0x4C)) <= 30:
                        enig_count += 1
                    elif _color_dist(rgb, (0xF2, 0xF4, 0xF7)) <= 30:
                        silk_count += 1

                self.assertGreater(substrate_count, 1000, f"{board_id}/{side}: missing Matte Black LPI")
                self.assertGreater(copper_count, 500, f"{board_id}/{side}: missing masked copper traces")
                self.assertGreater(enig_count, 100, f"{board_id}/{side}: missing ENIG gold pads")
                self.assertGreater(silk_count, 100, f"{board_id}/{side}: missing white silkscreen")

                # Verify glTF 2.0 MetallicRoughness (G=Roughness, B=Metallic) has both ENIG gold and matte LPI
                mr_enig = sum(1 for _r, g, b in mr_px if b >= 200 and g <= 70)
                mr_lpi = sum(1 for _r, g, b in mr_px if b <= 25 and 80 <= g <= 120)
                self.assertGreater(mr_enig, 100, f"{board_id}/{side}: MR map missing metallic ENIG (B>=200, G<=70)")
                self.assertGreater(mr_lpi, 1000, f"{board_id}/{side}: MR map missing Matte Black LPI (B<=25, G~102)")

        # Switch plate top must have Matte Black LPI and white silkscreen
        plate_top = manifest["boards"]["pad-switch-plate"]["sides"]["top"]
        _pw, _ph, plate_px = decode_png_rgb_pixels(self.textures_dir / plate_top["baseColor"]["file"])
        plate_lpi = sum(1 for rgb in plate_px if _color_dist(rgb, (0x0B, 0x0D, 0x10)) <= 6)
        plate_silk = sum(1 for rgb in plate_px if _color_dist(rgb, (0xF2, 0xF4, 0xF7)) <= 30)
        self.assertGreater(plate_lpi, 1000, "pad-switch-plate/top: missing Matte Black LPI")
        self.assertGreater(plate_silk, 100, "pad-switch-plate/top: missing white silkscreen")


class TestKicadCliBakeDeterminism(unittest.TestCase):
    @unittest.skipUnless(
        baker.has_bake_dependencies(),
        "kicad-cli, cairosvg, Pillow, or numpy not installed in this environment",
    )
    def test_rebake_matches_committed_manifest_deterministically(self) -> None:
        committed_dir = REPO_ROOT / "hardware/viewer-assets/pcb-textures"
        with tempfile.TemporaryDirectory(prefix="owo-pcb-pbr-test-") as tmp:
            out_dir = pathlib.Path(tmp) / "pcb-textures"
            baker.bake_all_boards(REPO_ROOT, out_dir)

            committed_manifest = json.loads(
                (committed_dir / "pcb-textures-manifest.json").read_text(encoding="utf-8")
            )
            fresh_manifest = json.loads(
                (out_dir / "pcb-textures-manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(fresh_manifest, committed_manifest)

    @unittest.skipUnless(
        baker.has_bake_dependencies(),
        "kicad-cli, cairosvg, Pillow, or numpy not installed in this environment",
    )
    def test_check_cli_mode_exits_zero(self) -> None:
        rc = baker.main(["--check"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
