#!/usr/bin/env python3
"""Offline KiCad 10 Black & Gold PBR PCB texture baker for OwO Hardware Viewer.

Exports Edge.Cuts-aligned F/B.Cu, F/B.Mask, and F/B.SilkS layers via headless
`kicad-cli pcb export svg` (ADR-0014, 100% offline), rasterizes with `cairosvg`
+ Pillow/numpy, and composites deterministic glTF 2.0 PBR BaseColor (sRGB) and
MetallicRoughness (linear: G=Roughness, B=Metallic) PNG maps under
`hardware/viewer-assets/pcb-textures/`.
"""

from __future__ import annotations

import argparse
import ctypes.util
import hashlib
import io
import json
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from typing import Any

SCHEMA_VERSION = 1
LONG_EDGE_PX = 2048
MAX_TEXTURE_BYTES = 450 * 1024  # 450 KiB hard cap per baked PNG

# Locked OwO Black & Gold PBR finish values (ADR-0011 / #271)
MATERIALS: dict[str, dict[str, Any]] = {
    "substrate": {
        "label": "Matte Black LPI Solder Mask",
        "hex": "#0B0D10",
        "rgb": (0x0B, 0x0D, 0x10),
        "metallic": 0.04,
        "roughness": 0.40,
    },
    "masked_copper": {
        "label": "Masked Copper Traces (Cu \\ Mask)",
        "hex": "#14181E",
        "rgb": (0x14, 0x18, 0x1E),
        "metallic": 0.08,
        "roughness": 0.33,
    },
    "enig_gold": {
        "label": 'Exposed ENIG 2U" Immersion Gold (Cu ∩ Mask)',
        "hex": "#E6B84C",
        "rgb": (0xE6, 0xB8, 0x4C),
        "metallic": 0.96,
        "roughness": 0.18,
    },
    "silkscreen": {
        "label": "Crisp Matte White Silkscreen (SilkS \\ Mask)",
        "hex": "#F2F4F7",
        "rgb": (0xF2, 0xF4, 0xF7),
        "metallic": 0.0,
        "roughness": 0.68,
    },
}

BOARD_SPECS: dict[str, dict[str, Any]] = {
    "terminal": {
        "name": "OwO Terminal S1-Audio V3 Motherboard",
        "source_pcb": "hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.kicad_pcb",
        "width_mm": 70.0,
        "height_mm": 48.0,
        "file_prefix": "owo-terminal-v3",
    },
    "pad": {
        "name": "OwO Pad 2x1 Main PCB",
        "source_pcb": "hardware/ecad/owo-pad/OwO-Pad-2x1.kicad_pcb",
        "width_mm": 72.0,
        "height_mm": 34.5,
        "file_prefix": "owo-pad-2x1",
    },
    "pad-switch-plate": {
        "name": "OwO Pad 1.5mm FR-4 Switch Plate",
        "source_pcb": "hardware/ecad/owo-pad/switch-plate/OwO-Pad-Switch-Plate-1p5mm.kicad_pcb",
        "width_mm": 71.6,
        "height_mm": 24.4,
        "file_prefix": "owo-pad-switch-plate",
    },
}

UV_CONVENTION: dict[str, Any] = {
    "bottomMirrored": False,
    "svgCoordinateSpace": "top-down (+X right, +Y down from top-left)",
    "blenderPlanarUv": (
        "u = (x_mm - x_min_mm) / width_mm, v = (y_mm - y_min_mm) / height_mm "
        "(identical for Top +Z and Bottom -Z faces; B.SilkS is unmirrored in top-down "
        "space so it reads left-to-right when viewed from -Z)"
    ),
    "gltfPlanarUv": (
        "u = (x_mm - x_min_mm) / width_mm, v = 1.0 - (y_mm - y_min_mm) / height_mm "
        "(identical for Top +Z and Bottom -Z faces)"
    ),
}

_KICAD_EXPORT_LAYERS = "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts"
_HOMEBREW_LIB_DIR = pathlib.Path("/opt/homebrew/lib")


def find_kicad_cli() -> pathlib.Path:
    """Locate kicad-cli in PATH or standard macOS install locations."""
    found = shutil.which("kicad-cli")
    if found:
        return pathlib.Path(found)
    candidates = [
        pathlib.Path("/opt/homebrew/bin/kicad-cli"),
        pathlib.Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("kicad-cli not found in PATH or standard macOS locations")


def _import_cairosvg() -> Any:
    """Import cairosvg, falling back to Homebrew libcairo on macOS if needed."""
    try:
        import cairosvg  # type: ignore[import-not-found]

        return cairosvg
    except OSError:
        if sys.platform != "darwin" or not _HOMEBREW_LIB_DIR.is_dir():
            raise
        orig_find_library = ctypes.util.find_library

        def _homebrew_find_library(name: str) -> str | None:
            found = orig_find_library(name)
            if found:
                return found
            for candidate in (
                _HOMEBREW_LIB_DIR / f"lib{name}.2.dylib",
                _HOMEBREW_LIB_DIR / f"lib{name}.dylib",
                _HOMEBREW_LIB_DIR / name,
            ):
                if candidate.is_file():
                    return str(candidate)
            return None

        ctypes.util.find_library = _homebrew_find_library
        try:
            sys.modules.pop("cairocffi", None)
            sys.modules.pop("cairosvg", None)
            sys.modules.pop("cairosvg.surface", None)
            import cairosvg  # type: ignore[import-not-found]

            return cairosvg
        finally:
            ctypes.util.find_library = orig_find_library


def has_bake_dependencies() -> bool:
    """Return True if kicad-cli, cairosvg, Pillow, and numpy are all available."""
    try:
        find_kicad_cli()
        _import_cairosvg()
        import numpy  # noqa: F401
        from PIL import Image  # noqa: F401
    except (FileNotFoundError, ImportError, OSError):
        return False
    return True


def _parse_svg_viewbox(svg_path: pathlib.Path) -> dict[str, float]:
    root = ET.parse(svg_path).getroot()
    raw = root.attrib.get("viewBox", "")
    parts = [float(tok) for tok in re.split(r"[\s,]+", raw.strip()) if tok]
    if len(parts) != 4:
        raise ValueError(f"Invalid SVG viewBox in {svg_path}: {raw!r}")
    return {"x": parts[0], "y": parts[1], "width": parts[2], "height": parts[3]}


def compute_texture_size(width_mm: float, height_mm: float, long_edge_px: int = LONG_EDGE_PX) -> tuple[int, int]:
    """Compute integer (width_px, height_px) matching Edge.Cuts aspect ratio."""
    if width_mm <= 0 or height_mm <= 0:
        raise ValueError(f"Board dimensions must be positive: {width_mm} x {height_mm}")
    if width_mm >= height_mm:
        return long_edge_px, max(1, round(long_edge_px * height_mm / width_mm))
    return max(1, round(long_edge_px * width_mm / height_mm)), long_edge_px


def composite_pbr_arrays(cu: Any, mask: Any, silk: Any) -> tuple[Any, Any]:
    """Composite float32 [0, 1] Cu, Mask, SilkS coverage arrays into RGB uint8 maps.

    Returns (base_color_rgb, metallic_roughness_rgb) where metallic_roughness follows
    glTF 2.0: R=255 (unused), G=Roughness, B=Metallic.
    """
    import numpy as np

    cu_c = np.clip(np.asarray(cu, dtype=np.float32), 0.0, 1.0)
    mask_c = np.clip(np.asarray(mask, dtype=np.float32), 0.0, 1.0)
    silk_c = np.clip(np.asarray(silk, dtype=np.float32), 0.0, 1.0)

    enig_w = cu_c * mask_c
    silk_w = silk_c * (1.0 - mask_c)

    sub = MATERIALS["substrate"]
    cop = MATERIALS["masked_copper"]
    enig = MATERIALS["enig_gold"]
    slk = MATERIALS["silkscreen"]

    def _lerp_channel(base_val: float, cop_val: float, enig_val: float, silk_val: float) -> Any:
        out = np.full(cu_c.shape, base_val, dtype=np.float32)
        out = out * (1.0 - cu_c) + cop_val * cu_c
        out = out * (1.0 - enig_w) + enig_val * enig_w
        out = out * (1.0 - silk_w) + silk_val * silk_w
        return np.clip(np.rint(out), 0, 255).astype(np.uint8)

    albedo = np.stack(
        [
            _lerp_channel(sub["rgb"][0], cop["rgb"][0], enig["rgb"][0], slk["rgb"][0]),
            _lerp_channel(sub["rgb"][1], cop["rgb"][1], enig["rgb"][1], slk["rgb"][1]),
            _lerp_channel(sub["rgb"][2], cop["rgb"][2], enig["rgb"][2], slk["rgb"][2]),
        ],
        axis=-1,
    )

    # glTF 2.0 MetallicRoughness: R=255 (unused/AO=1), G=Roughness, B=Metallic
    mr_r = np.full(cu_c.shape, 255, dtype=np.uint8)
    mr_g = _lerp_channel(
        sub["roughness"] * 255.0,
        cop["roughness"] * 255.0,
        enig["roughness"] * 255.0,
        slk["roughness"] * 255.0,
    )
    mr_b = _lerp_channel(
        sub["metallic"] * 255.0,
        cop["metallic"] * 255.0,
        enig["metallic"] * 255.0,
        slk["metallic"] * 255.0,
    )
    mr = np.stack([mr_r, mr_g, mr_b], axis=-1)
    return albedo, mr


def _rasterize_svg_coverage(svg_path: pathlib.Path, width_px: int, height_px: int) -> Any:
    """Rasterize a black-and-white KiCad layer SVG onto white and return [0, 1] coverage."""
    import numpy as np
    from PIL import Image

    cairosvg = _import_cairosvg()
    png_bytes = cairosvg.svg2png(
        bytestring=svg_path.read_bytes(),
        output_width=width_px,
        output_height=height_px,
        background_color="white",
    )
    with Image.open(io.BytesIO(png_bytes)) as img:
        gray = np.asarray(img.convert("L"), dtype=np.float32)
    return (255.0 - gray) / 255.0


def _encode_deterministic_png(rgb_array: Any, max_bytes: int = MAX_TEXTURE_BYTES) -> bytes:
    """Encode an RGB uint8 numpy array to a deterministic PNG within max_bytes.

    Tries lossless 24-bit RGB first; if over max_bytes, falls back to a deterministic
    no-dither indexed palette (128 -> 64 -> 32 colors) preserving exact material tones.
    """
    from PIL import Image

    img = Image.fromarray(rgb_array, mode="RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True, compress_level=9)
    raw = buf.getvalue()
    if len(raw) <= max_bytes:
        return raw

    for colors in (128, 64, 32):
        quantized = img.quantize(
            colors=colors,
            method=Image.Quantize.MEDIANCUT,
            dither=Image.Dither.NONE,
        )
        qbuf = io.BytesIO()
        quantized.save(qbuf, format="PNG", optimize=True, compress_level=9)
        qraw = qbuf.getvalue()
        if len(qraw) <= max_bytes:
            return qraw

    raise RuntimeError(
        f"Baked PNG exceeded {max_bytes} byte cap even after 32-color quantization ({len(qraw)} bytes)"
    )


def _export_board_layer_svgs(
    pcb_path: pathlib.Path,
    out_dir: pathlib.Path,
    kicad_cli: pathlib.Path,
) -> dict[str, pathlib.Path]:
    cmd = [
        str(kicad_cli),
        "pcb",
        "export",
        "svg",
        "--output",
        str(out_dir),
        "--layers",
        _KICAD_EXPORT_LAYERS,
        "--page-size-mode",
        "2",
        "--exclude-drawing-sheet",
        "--mode-multi",
        "--black-and-white",
        "--drill-shape-opt",
        "0",
        "--subtract-soldermask",
        str(pcb_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(
            f"kicad-cli pcb export svg failed for {pcb_path} (rc={result.returncode}):\n"
            f"{result.stderr or result.stdout}"
        )

    stem = pcb_path.stem
    suffix_map = {
        "F.Cu": f"{stem}-F_Cu.svg",
        "B.Cu": f"{stem}-B_Cu.svg",
        "F.Mask": f"{stem}-F_Mask.svg",
        "B.Mask": f"{stem}-B_Mask.svg",
        "F.SilkS": f"{stem}-F_Silkscreen.svg",
        "B.SilkS": f"{stem}-B_Silkscreen.svg",
        "Edge.Cuts": f"{stem}-Edge_Cuts.svg",
    }
    resolved: dict[str, pathlib.Path] = {}
    for layer, filename in suffix_map.items():
        path = out_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Expected KiCad SVG export {path} for layer {layer}")
        resolved[layer] = path
    return resolved


def bake_all_boards(
    repo_root: pathlib.Path,
    out_dir: pathlib.Path,
    kicad_cli: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Bake Top/Bottom BaseColor & MetallicRoughness PNGs and manifest for all 3 boards."""
    cli = kicad_cli or find_kicad_cli()
    out_dir.mkdir(parents=True, exist_ok=True)

    boards_manifest: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="owo-pcb-svg-") as tmp_str:
        tmp_root = pathlib.Path(tmp_str)
        for board_id, spec in BOARD_SPECS.items():
            pcb_path = repo_root / spec["source_pcb"]
            if not pcb_path.is_file():
                raise FileNotFoundError(f"Missing KiCad PCB source: {pcb_path}")

            svg_dir = tmp_root / board_id
            svg_dir.mkdir(parents=True, exist_ok=True)
            svgs = _export_board_layer_svgs(pcb_path, svg_dir, cli)
            viewbox = _parse_svg_viewbox(svgs["Edge.Cuts"])

            width_mm = float(spec["width_mm"])
            height_mm = float(spec["height_mm"])
            width_px, height_px = compute_texture_size(width_mm, height_mm)

            sides_manifest: dict[str, Any] = {}
            side_layers = {
                "top": ("F.Cu", "F.Mask", "F.SilkS"),
                "bottom": ("B.Cu", "B.Mask", "B.SilkS"),
            }
            for side, (cu_layer, mask_layer, silk_layer) in side_layers.items():
                cu = _rasterize_svg_coverage(svgs[cu_layer], width_px, height_px)
                mask = _rasterize_svg_coverage(svgs[mask_layer], width_px, height_px)
                silk = _rasterize_svg_coverage(svgs[silk_layer], width_px, height_px)
                albedo_arr, mr_arr = composite_pbr_arrays(cu, mask, silk)

                albedo_bytes = _encode_deterministic_png(albedo_arr)
                mr_bytes = _encode_deterministic_png(mr_arr)

                albedo_name = f"{spec['file_prefix']}-{side}-basecolor.png"
                mr_name = f"{spec['file_prefix']}-{side}-metallic-roughness.png"
                (out_dir / albedo_name).write_bytes(albedo_bytes)
                (out_dir / mr_name).write_bytes(mr_bytes)

                sides_manifest[side] = {
                    "baseColor": {
                        "file": albedo_name,
                        "sizeBytes": len(albedo_bytes),
                        "sha256": hashlib.sha256(albedo_bytes).hexdigest(),
                    },
                    "metallicRoughness": {
                        "file": mr_name,
                        "sizeBytes": len(mr_bytes),
                        "sha256": hashlib.sha256(mr_bytes).hexdigest(),
                    },
                }

            boards_manifest[board_id] = {
                "name": spec["name"],
                "sourcePcb": spec["source_pcb"],
                "boardSizeMm": {"width": width_mm, "height": height_mm},
                "svgViewBoxMm": {
                    "width": round(viewbox["width"], 4),
                    "height": round(viewbox["height"], 4),
                },
                "textureSizePx": {"width": width_px, "height": height_px},
                "sides": sides_manifest,
            }

    manifest: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "pbrFormat": {
            "baseColorColorSpace": "sRGB",
            "metallicRoughnessColorSpace": "linear",
            "metallicRoughnessChannels": {
                "r": "unused_255",
                "g": "roughness",
                "b": "metallic",
            },
        },
        "uvConvention": UV_CONVENTION,
        "materials": {
            key: {
                "label": val["label"],
                "hex": val["hex"],
                "metallic": val["metallic"],
                "roughness": val["roughness"],
            }
            for key, val in MATERIALS.items()
        },
        "boards": boards_manifest,
    }

    manifest_path = out_dir / "pcb-textures-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def _read_png_dimensions_stdlib(png_bytes: bytes) -> tuple[int, int]:
    if len(png_bytes) < 24 or png_bytes[:8] != b"\x89PNG\r\n\x1a\n" or png_bytes[12:16] != b"IHDR":
        raise ValueError("Invalid PNG header")
    width, height = struct.unpack(">II", png_bytes[16:24])
    return width, height


def verify_committed_assets(repo_root: pathlib.Path, textures_dir: pathlib.Path) -> list[str]:
    """Validate committed PCB textures & manifest using stdlib only (CI-safe)."""
    errors: list[str] = []
    manifest_path = textures_dir / "pcb-textures-manifest.json"
    if not manifest_path.is_file():
        return [f"Missing manifest: {manifest_path}"]

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON in {manifest_path}: {exc}"]

    if manifest.get("schemaVersion") != SCHEMA_VERSION:
        errors.append(f"Unexpected schemaVersion: {manifest.get('schemaVersion')!r}")

    boards = manifest.get("boards")
    if not isinstance(boards, dict):
        return errors + ["Manifest missing 'boards' object"]

    expected_boards = set(BOARD_SPECS.keys())
    actual_boards = set(boards.keys())
    if actual_boards != expected_boards:
        errors.append(f"Board keys mismatch: expected {sorted(expected_boards)}, got {sorted(actual_boards)}")

    for board_id, spec in BOARD_SPECS.items():
        board = boards.get(board_id)
        if not isinstance(board, dict):
            continue
        source_pcb = repo_root / board.get("sourcePcb", "")
        if not source_pcb.is_file():
            errors.append(f"{board_id}: sourcePcb missing on disk: {board.get('sourcePcb')}")

        size_mm = board.get("boardSizeMm", {})
        w_mm, h_mm = float(size_mm.get("width", 0)), float(size_mm.get("height", 0))
        if abs(w_mm - spec["width_mm"]) > 0.01 or abs(h_mm - spec["height_mm"]) > 0.01:
            errors.append(
                f"{board_id}: boardSizeMm {w_mm}x{h_mm} != expected {spec['width_mm']}x{spec['height_mm']}"
            )

        size_px = board.get("textureSizePx", {})
        w_px, h_px = int(size_px.get("width", 0)), int(size_px.get("height", 0))
        if w_px <= 0 or h_px <= 0:
            errors.append(f"{board_id}: invalid textureSizePx {w_px}x{h_px}")
            continue

        expected_aspect = w_mm / h_mm
        actual_aspect = w_px / h_px
        if abs(actual_aspect - expected_aspect) / expected_aspect > 0.005:
            errors.append(
                f"{board_id}: aspect ratio {actual_aspect:.5f} differs from Edge.Cuts {expected_aspect:.5f}"
            )

        sides = board.get("sides", {})
        for side in ("top", "bottom"):
            side_obj = sides.get(side, {})
            for map_key in ("baseColor", "metallicRoughness"):
                entry = side_obj.get(map_key, {})
                rel_file = entry.get("file", "")
                png_path = textures_dir / rel_file
                if not png_path.is_file():
                    errors.append(f"{board_id}/{side}/{map_key}: missing file {rel_file}")
                    continue
                raw = png_path.read_bytes()
                if len(raw) > MAX_TEXTURE_BYTES:
                    errors.append(
                        f"{rel_file}: {len(raw)} bytes exceeds {MAX_TEXTURE_BYTES} byte cap"
                    )
                if entry.get("sizeBytes") != len(raw):
                    errors.append(
                        f"{rel_file}: manifest sizeBytes={entry.get('sizeBytes')} != actual {len(raw)}"
                    )
                digest = hashlib.sha256(raw).hexdigest()
                if entry.get("sha256") != digest:
                    errors.append(
                        f"{rel_file}: manifest sha256={entry.get('sha256')} != actual {digest}"
                    )
                try:
                    actual_w, actual_h = _read_png_dimensions_stdlib(raw)
                except ValueError as exc:
                    errors.append(f"{rel_file}: {exc}")
                    continue
                if (actual_w, actual_h) != (w_px, h_px):
                    errors.append(
                        f"{rel_file}: PNG dims {actual_w}x{actual_h} != manifest {w_px}x{h_px}"
                    )

    return errors


def check_drift(repo_root: pathlib.Path, textures_dir: pathlib.Path) -> list[str]:
    """Verify committed textures match manifest and fresh KiCad bake if tools are available."""
    errors = verify_committed_assets(repo_root, textures_dir)
    if errors:
        return errors

    with tempfile.TemporaryDirectory(prefix="owo-pcb-check-") as tmp_str:
        fresh_dir = pathlib.Path(tmp_str) / "pcb-textures"
        fresh_manifest = bake_all_boards(repo_root, fresh_dir)
        committed_manifest = json.loads(
            (textures_dir / "pcb-textures-manifest.json").read_text(encoding="utf-8")
        )
        if fresh_manifest != committed_manifest:
            errors.append(
                "Committed pcb-textures-manifest.json drifted from fresh KiCad 10 bake; "
                "re-run hardware/ecad/scripts/bake_pcb_pbr_textures.py"
            )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Bake offline KiCad 10 Black & Gold PBR PCB textures for OwO Hardware Viewer."
    )
    parser.add_argument(
        "--output-dir",
        type=pathlib.Path,
        default=None,
        help="Output directory (defaults to hardware/viewer-assets/pcb-textures)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify committed textures match manifest and fresh KiCad 10 bake (exits non-zero on drift)",
    )
    args = parser.parse_args(argv)

    repo_root = pathlib.Path(__file__).resolve().parents[3]
    out_dir = args.output_dir or (repo_root / "hardware/viewer-assets/pcb-textures")

    if args.check:
        errors = check_drift(repo_root, out_dir)
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        print(f"OK: {out_dir} matches fresh KiCad 10 PBR texture bake (0 drift).")
        return 0

    manifest = bake_all_boards(repo_root, out_dir)
    total_bytes = 0
    for board_id, board in manifest["boards"].items():
        dims = board["textureSizePx"]
        for side in ("top", "bottom"):
            bc = board["sides"][side]["baseColor"]
            mr = board["sides"][side]["metallicRoughness"]
            total_bytes += bc["sizeBytes"] + mr["sizeBytes"]
            print(
                f"  {board_id:16s} {side:6s} {dims['width']}x{dims['height']}  "
                f"BaseColor={bc['sizeBytes'] / 1024:6.1f} KiB  "
                f"MR={mr['sizeBytes'] / 1024:6.1f} KiB"
            )
    print(f"Wrote {out_dir / 'pcb-textures-manifest.json'} (total textures: {total_bytes / 1024:.1f} KiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
