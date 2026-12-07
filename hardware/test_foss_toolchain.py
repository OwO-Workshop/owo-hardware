"""Behavioral smoke and regression tests for the ADR-0014 FOSS hardware toolchain."""

from __future__ import annotations

import os
import sys
import tempfile
import tomllib
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
HARDWARE_DIR = REPO_ROOT / "hardware"


def _ensure_macos_cairo_library_path() -> None:
    """Expose Homebrew's libcairo.2.dylib to uv-managed CPython on Apple Silicon macOS."""
    if sys.platform != "darwin":
        return
    homebrew_lib = Path("/opt/homebrew/lib")
    if not homebrew_lib.is_dir():
        return
    existing = os.environ.get("DYLD_FALLBACK_LIBRARY_PATH", "")
    parts = [p for p in existing.split(":") if p]
    if str(homebrew_lib) not in parts:
        os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = ":".join([*parts, str(homebrew_lib)])


def test_pyproject_and_lockfile_are_valid_and_complete() -> None:
    """Verify hardware/pyproject.toml parses cleanly and pairs with uv.lock."""
    pyproject_path = HARDWARE_DIR / "pyproject.toml"
    lock_path = HARDWARE_DIR / "uv.lock"
    assert lock_path.is_file(), f"Missing {lock_path}"

    data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    deps = data["project"]["dependencies"]
    dev_deps = data["dependency-groups"]["dev"]
    assert any(dep.startswith("build123d") for dep in deps)
    assert any(dep.startswith("cairosvg") for dep in deps)
    assert any(dep.startswith("pytest") for dep in dev_deps)


def test_build123d_creates_solid_and_exports_valid_step() -> None:
    """Verify build123d + OpenCASCADE OCP builds a solid and writes ISO-10303-21 STEP."""
    from build123d import Box, export_step

    solid = Box(78.0, 40.0, 20.0)
    assert solid.volume == pytest.approx(78.0 * 40.0 * 20.0, rel=1e-6)

    with tempfile.TemporaryDirectory(prefix="owo_b123d_step_") as tmp_dir:
        step_path = Path(tmp_dir) / "smoke_block.step"
        export_step(solid, str(step_path))
        assert step_path.is_file()
        header = step_path.read_text(encoding="utf-8", errors="replace")[:256]
        assert "ISO-10303-21;" in header, f"Invalid STEP header: {header!r}"


def test_cairosvg_renders_vector_svg_to_pdf() -> None:
    """Verify cairosvg renders a 2D CNC engineering drawing SVG into valid PDF bytes."""
    _ensure_macos_cairo_library_path()
    import cairosvg

    svg_payload = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="50mm" viewBox="0 0 100 50">'
        '<rect x="5" y="5" width="90" height="40" fill="none" stroke="black" stroke-width="0.5"/>'
        "</svg>"
    )
    pdf_bytes = cairosvg.svg2pdf(bytestring=svg_payload.encode("utf-8"))
    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF-"), "cairosvg output did not start with %PDF-"
    assert len(pdf_bytes) > 200


def test_blender_cad_import_bridge_renamed_everywhere() -> None:
    """Verify fusion_import_bridge.py is renamed to cad_import_bridge.py with zero stale imports."""
    for sub in ("terminal-v3", "owo-pad"):
        bridge_dir = HARDWARE_DIR / "blender" / sub
        assert (bridge_dir / "cad_import_bridge.py").is_file(), f"Missing {bridge_dir / 'cad_import_bridge.py'}"
        assert not (bridge_dir / "fusion_import_bridge.py").exists(), (
            f"Legacy {bridge_dir / 'fusion_import_bridge.py'} must be removed"
        )

    for py_file in sorted((HARDWARE_DIR / "blender").rglob("*.py")):
        source = py_file.read_text(encoding="utf-8")
        assert "fusion_import_bridge" not in source, f"Stale fusion_import_bridge reference in {py_file}"


FORBIDDEN_LEGACY_CAD_SUFFIXES = (".lbr", ".flbr", ".f3d", ".sch", ".brd")


def test_no_legacy_autodesk_eagle_or_fusion_files_under_hardware() -> None:
    """Enforce ADR-0014: zero legacy EAGLE/Fusion .lbr/.flbr/.f3d/.sch/.brd files under hardware/."""
    offenders = [
        path.relative_to(REPO_ROOT).as_posix()
        for path in sorted(HARDWARE_DIR.rglob("*"))
        if path.is_file() and path.suffix.lower() in FORBIDDEN_LEGACY_CAD_SUFFIXES
    ]
    assert offenders == [], f"Legacy Autodesk EAGLE/Fusion files must be removed per ADR-0014: {offenders}"

