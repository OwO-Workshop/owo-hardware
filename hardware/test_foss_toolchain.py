"""Regression and smoke tests for the ADR-0014 100% FOSS hardware toolchain."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
HARDWARE_DIR = REPO_ROOT / "hardware"


def test_pyproject_and_lockfile_declare_foss_toolchain_dependencies() -> None:
    """Verify hardware/pyproject.toml and uv.lock exist and pin required FOSS packages."""
    pyproject_path = HARDWARE_DIR / "pyproject.toml"
    lock_path = HARDWARE_DIR / "uv.lock"
    assert pyproject_path.is_file(), f"Missing {pyproject_path}"
    assert lock_path.is_file(), f"Missing {lock_path}"

    pyproject_text = pyproject_path.read_text(encoding="utf-8")
    for package_name in ("build123d", "cairosvg", "pytest"):
        assert package_name in pyproject_text, f"{package_name} missing from hardware/pyproject.toml"


def test_build123d_creates_solid_and_exports_valid_step() -> None:
    """Verify build123d + OpenCASCADE OCP runs natively and writes ISO-10303-21 STEP."""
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


def test_adr_0014_exists_and_locks_foss_toolchain_without_losing_licenses() -> None:
    """Verify ADR-0014 supersedes ADR-0005 Fusion/EAGLE while preserving licenses and PCBWay."""
    adr_path = REPO_ROOT / "docs" / "adr" / "0014-foss-build123d-kicad-blender-hardware-toolchain.md"
    assert adr_path.is_file(), f"Missing {adr_path}"

    text = adr_path.read_text(encoding="utf-8")
    for required_token in (
        "status: accepted",
        "ADR-0005",
        "build123d",
        "KiCad 10",
        "kicad-cli",
        "Blender 5.2.1 LTS",
        "CERN-OHL-P-2.0",
        "Apache-2.0",
        "GPLv2",
        "PCBWay",
    ):
        assert required_token in text, f"ADR-0014 missing required term: {required_token}"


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
