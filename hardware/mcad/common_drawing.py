"""Shared 2D SVG / Cairo engineering drawing & preview helpers for OwO MCAD builders.

Used by both `hardware/mcad/owo-pad/build_pad_mcad.py` and
`hardware/mcad/owo-terminal/build_terminal_mcad.py` so Cairo discovery, callout
wrapping, title blocks, orthographic projection, and PDF/PNG export live in one
tested module (ADR-0014, ADR-0017).

All `cairosvg` and `build123d` imports remain lazy so pure-stdlib tests and
offline verification scripts can import this module without native CAD deps.
"""

from __future__ import annotations

import html
import io
import math
import os
import pathlib
import sys
import textwrap
from typing import Any, Sequence
import xml.etree.ElementTree as ET


def ensure_macos_cairo_library_path() -> None:
    """Expose Homebrew's libcairo.2.dylib to uv-managed CPython on Apple Silicon macOS."""
    if sys.platform != "darwin":
        return
    homebrew_lib = pathlib.Path("/opt/homebrew/lib")
    if not homebrew_lib.is_dir():
        return
    existing = os.environ.get("DYLD_FALLBACK_LIBRARY_PATH", "")
    parts = [part for part in existing.split(":") if part]
    if str(homebrew_lib) not in parts:
        os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = ":".join([*parts, str(homebrew_lib)])


def import_cairosvg() -> Any:
    """Ensure macOS Homebrew Cairo discovery before lazily importing cairosvg."""
    ensure_macos_cairo_library_path()
    try:
        import cairosvg  # type: ignore[import-not-found]
    except (ImportError, OSError) as exc:
        raise RuntimeError(
            "Failed to load cairosvg / native Cairo library required for 2D CNC PDF/PNG export. "
            "On macOS arm64, ensure Homebrew cairo is installed and set "
            "DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib."
        ) from exc
    return cairosvg


def wrap_drawing_callouts(callouts: Sequence[str], max_width: int = 60) -> list[str]:
    """Wrap numbered 2D CNC drawing callouts so every rendered line fits cleanly in the notes panel."""
    wrapped_lines: list[str] = []
    for idx, line in enumerate(callouts, start=1):
        chunks = textwrap.wrap(
            line,
            width=max_width,
            initial_indent=f"{idx:02d}. ",
            subsequent_indent="    ",
            break_long_words=True,
            break_on_hyphens=False,
        )
        wrapped_lines.extend(chunks if chunks else [f"{idx:02d}. "])
    return wrapped_lines


def render_title_block_svg(
    panel_x: float,
    title_y: float,
    panel_w: float,
    title_h: float,
    title_rows: Sequence[tuple[str, str]],
    *,
    stroke_color: str = "#111827",
    key_font_size: float = 1.8,
    val_font_size: float = 2.15,
    key_y_offset: float = 2.8,
    val_y_offset: float = 6.2,
    max_val_chars: int | None = None,
    indent: str = "  ",
) -> list[str]:
    """Render an engineering drawing title block as SVG `<rect>`, `<line>`, and `<text>` elements."""
    if not title_rows:
        raise ValueError("title_rows must contain at least one (key, value) pair")
    svg_lines: list[str] = [
        f'{indent}<rect x="{panel_x:.2f}" y="{title_y:.2f}" width="{panel_w:.2f}" height="{title_h:.2f}" '
        f'fill="#FFFFFF" stroke="{stroke_color}" stroke-width="0.45"/>',
    ]
    row_h = title_h / len(title_rows)
    for row_idx, (key, val) in enumerate(title_rows):
        ry = title_y + row_idx * row_h
        if row_idx > 0:
            svg_lines.append(
                f'{indent}<line x1="{panel_x:.2f}" y1="{ry:.2f}" x2="{panel_x + panel_w:.2f}" y2="{ry:.2f}" '
                f'stroke="#64748B" stroke-width="0.22"/>'
            )
        rendered_val = val[:max_val_chars] if max_val_chars is not None else val
        svg_lines.append(
            f'{indent}<text x="{panel_x + 2.0:.2f}" y="{ry + key_y_offset:.2f}" '
            f'font-family="Helvetica,Arial,sans-serif" font-size="{key_font_size:.2f}" '
            f'font-weight="bold" fill="#475569">{html.escape(key)}</text>'
        )
        svg_lines.append(
            f'{indent}<text x="{panel_x + 2.0:.2f}" y="{ry + val_y_offset:.2f}" '
            f'font-family="Helvetica,Arial,sans-serif" font-size="{val_font_size:.2f}" '
            f'font-weight="bold" fill="#0F172A">{html.escape(rendered_val)}</text>'
        )
    return svg_lines


def edges_to_svg_paths(
    edges: Any, scale: float, tx: float, ty: float, flip_y: bool = True
) -> list[str]:
    """Convert projected 2D build123d edges into compact SVG `<path d='...'/>` strings."""
    paths: list[str] = []
    for edge in edges:
        edge_len = float(edge.length)
        if edge_len < 1e-4:
            continue
        geom_type = edge.geom_type
        if geom_type == "LINE":
            start_pt = edge.start_point()
            end_pt = edge.end_point()
            points = [start_pt, end_pt]
        else:
            sample_count = max(12, min(48, int(math.ceil(edge_len * 2.5))))
            points = [edge.position_at(step / sample_count) for step in range(sample_count + 1)]
        coords = []
        for point in points:
            sx = tx + point.X * scale
            sy = ty + (-point.Y if flip_y else point.Y) * scale
            coords.append(f"{sx:.2f},{sy:.2f}")
        paths.append("M " + " L ".join(coords))
    return paths


def render_view_group(
    shape: Any,
    view_direction: tuple[float, float, float],
    up_vec: tuple[float, float, float],
    box_x: float,
    box_y: float,
    box_w: float,
    box_h: float,
    title: str,
    stroke_color: str = "#111827",
    hidden_color: str = "#9CA3AF",
    title_font_size: float = 3.2,
) -> str:
    """Project `shape` orthographically along `view_direction` into a scaled SVG `<g>`."""
    bbox = shape.bounding_box()
    center = (
        0.5 * (float(bbox.min.X) + float(bbox.max.X)),
        0.5 * (float(bbox.min.Y) + float(bbox.max.Y)),
        0.5 * (float(bbox.min.Z) + float(bbox.max.Z)),
    )
    dir_len = math.sqrt(sum(component * component for component in view_direction))
    origin = tuple(center[idx] + (view_direction[idx] / dir_len) * 1000.0 for idx in range(3))
    visible_edges, hidden_edges = shape.project_to_viewport(origin, viewport_up=up_vec, look_at=center)
    all_edges = list(visible_edges) + list(hidden_edges)
    if not all_edges:
        return ""
    min_x = min(edge.bounding_box().min.X for edge in all_edges)
    max_x = max(edge.bounding_box().max.X for edge in all_edges)
    min_y = min(edge.bounding_box().min.Y for edge in all_edges)
    max_y = max(edge.bounding_box().max.Y for edge in all_edges)
    span_x = max(max_x - min_x, 1e-3)
    span_y = max(max_y - min_y, 1e-3)
    padding = 8.0
    scale = min((box_w - 2.0 * padding) / span_x, (box_h - 2.0 * padding - 7.0) / span_y)
    mid_x = 0.5 * (min_x + max_x)
    mid_y = 0.5 * (min_y + max_y)
    tx = box_x + 0.5 * box_w - mid_x * scale
    ty = box_y + 0.5 * (box_h - 6.0) + mid_y * scale

    hidden_paths = edges_to_svg_paths(hidden_edges, scale, tx, ty)
    visible_paths = edges_to_svg_paths(visible_edges, scale, tx, ty)

    lines = [
        f'  <g id="{html.escape(title.replace(" ", "_"))}">',
        f'    <rect x="{box_x:.2f}" y="{box_y:.2f}" width="{box_w:.2f}" height="{box_h:.2f}" fill="#FFFFFF" stroke="#E5E7EB" stroke-width="0.25"/>',
        f'    <text x="{box_x + 3.0:.2f}" y="{box_y + box_h - 2.5:.2f}" font-family="Helvetica,Arial,sans-serif" font-size="{title_font_size:.2f}" font-weight="bold" fill="#374151">{html.escape(title)} (Scale {scale:.2f}:1)</text>',
    ]
    if hidden_paths:
        lines.append(
            f'    <path d="{" ".join(hidden_paths)}" fill="none" stroke="{hidden_color}" stroke-width="0.16" stroke-dasharray="1.2,0.9" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    if visible_paths:
        lines.append(
            f'    <path d="{" ".join(visible_paths)}" fill="none" stroke="{stroke_color}" stroke-width="0.30" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    lines.append("  </g>")
    return "\n".join(lines)


def project_view_svg_fragment(
    shape: Any,
    view_direction: tuple[float, float, float],
    viewport_up: tuple[float, float, float],
    box_x: float,
    box_y: float,
    box_width: float,
    box_height: float,
    view_label: str,
    include_hidden: bool = True,
) -> str:
    """Project a B-Rep shape along pure direction view_direction (look_at origin) into an SVG box."""
    from build123d import Compound, ExportSVG, LineType, Unit  # type: ignore[import-not-found]

    padding_mm = 4.5
    avail_width = box_width - 2.0 * padding_mm
    avail_height = box_height - 2.0 * padding_mm - 5.5
    if avail_width <= 0.0 or avail_height <= 0.0:
        raise ValueError(
            f"Drawing box too small for view '{view_label}': "
            f"avail={avail_width:.2f}x{avail_height:.2f} mm"
        )

    # Pure direction vector + look_at=(0,0,0) prevents center-of-mass tilt on asymmetric parts.
    visible, hidden = shape.project_to_viewport(
        view_direction, viewport_up=viewport_up, look_at=(0.0, 0.0, 0.0)
    )
    all_edges = list(visible) + (list(hidden) if include_hidden else [])
    if not all_edges:
        raise RuntimeError(f"View '{view_label}' produced zero projected edges")

    projected_bbox = Compound(children=all_edges).bounding_box()
    raw_width = max(projected_bbox.size.X, 1e-3)
    raw_height = max(projected_bbox.size.Y, 1e-3)
    estimated_scale = min(avail_width / raw_width, avail_height / raw_height)

    # Normalize stroke weight by zoom scale so every view prints at uniform ISO 0.26 / 0.13 mm width.
    visible_weight = 0.26 / estimated_scale
    hidden_weight = 0.13 / estimated_scale

    exporter = ExportSVG(unit=Unit.MM, scale=1.0, margin=0.0)
    exporter.add_layer("visible", line_color=(0.067, 0.067, 0.067), line_weight=visible_weight)
    exporter.add_layer(
        "hidden", line_color=(0.55, 0.55, 0.55), line_weight=hidden_weight, line_type=LineType.HIDDEN
    )
    exporter.add_shape(visible, layer="visible")
    if include_hidden and hidden:
        exporter.add_shape(hidden, layer="hidden")

    svg_buffer = io.BytesIO()
    exporter.write(svg_buffer)
    try:
        root = ET.fromstring(svg_buffer.getvalue().decode("utf-8"))
    except ET.ParseError as exc:
        raise RuntimeError(f"ExportSVG emitted malformed XML for view '{view_label}'") from exc

    raw_viewbox = root.attrib.get("viewBox")
    if not raw_viewbox:
        raise RuntimeError(f"ExportSVG output missing viewBox attribute for view '{view_label}'")
    viewbox_tokens = raw_viewbox.split()
    if len(viewbox_tokens) != 4:
        raise RuntimeError(f"Unexpected viewBox '{raw_viewbox}' for view '{view_label}'")
    viewbox_x, viewbox_y, viewbox_width, viewbox_height = (float(token) for token in viewbox_tokens)
    viewbox_width = max(viewbox_width, 1e-3)
    viewbox_height = max(viewbox_height, 1e-3)

    scale = min(avail_width / viewbox_width, avail_height / viewbox_height)
    draw_width = viewbox_width * scale
    draw_height = viewbox_height * scale
    draw_x = box_x + (box_width - draw_width) * 0.5
    draw_y = box_y + 2.5 + (avail_height - draw_height) * 0.5

    inner_chunks = [ET.tostring(child, encoding="unicode") for child in root]
    return (
        f'<rect x="{box_x:.2f}" y="{box_y:.2f}" width="{box_width:.2f}" height="{box_height:.2f}" '
        f'fill="#ffffff" stroke="#cbd5e1" stroke-width="0.25"/>'
        f'<svg x="{draw_x:.2f}" y="{draw_y:.2f}" width="{draw_width:.2f}" height="{draw_height:.2f}" '
        f'viewBox="{viewbox_x:.4f} {viewbox_y:.4f} {viewbox_width:.4f} {viewbox_height:.4f}" '
        f'preserveAspectRatio="xMidYMid meet">'
        f'{"".join(inner_chunks)}'
        f"</svg>"
        f'<text x="{box_x + 2.5:.2f}" y="{box_y + box_height - 2.0:.2f}" '
        f'font-family="Helvetica, Arial, sans-serif" font-size="2.7" font-weight="bold" fill="#1e293b">'
        f"{html.escape(view_label)} (SCALE {scale:.2f}:1)</text>"
    )


def export_svg_to_pdf(
    svg_doc: str,
    pdf_path: pathlib.Path,
    *,
    min_bytes: int = 1,
    label: str = "2D CNC drawing",
) -> pathlib.Path:
    """Render an SVG engineering drawing string to PDF via cairosvg and verify non-empty output."""
    cairosvg = import_cairosvg()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        cairosvg.svg2pdf(bytestring=svg_doc.encode("utf-8"), write_to=str(pdf_path))
    except Exception as exc:
        raise RuntimeError(f"cairosvg failed rendering {label} -> {pdf_path}") from exc
    if not pdf_path.is_file() or pdf_path.stat().st_size < min_bytes:
        raise RuntimeError(f"Generated {label} PDF is missing or empty: {pdf_path}")
    return pdf_path


def export_preview_png(
    shape: Any,
    origin: tuple[float, float, float],
    up_vec: tuple[float, float, float],
    title: str,
    subtitle: str,
    png_path: pathlib.Path,
) -> pathlib.Path:
    """Render a crisp 1280x960 vector-projected preview PNG from a build123d B-Rep shape."""
    cairosvg = import_cairosvg()

    view_svg = render_view_group(
        shape,
        origin,
        up_vec,
        12.0,
        22.0,
        296.0,
        204.0,
        subtitle,
        stroke_color="#0F172A",
        hidden_color="#CBD5E1",
    )
    svg_doc = "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="960" viewBox="0 0 320 240">',
            '  <rect x="0" y="0" width="320" height="240" fill="#F8FAFC"/>',
            '  <rect x="0" y="0" width="320" height="17" fill="#0F172A"/>',
            f'  <text x="12" y="11.2" font-family="Helvetica,Arial,sans-serif" font-size="6.0" font-weight="bold" fill="#F8FAFC">{html.escape(title)}</text>',
            '  <text x="308" y="11.2" text-anchor="end" font-family="Helvetica,Arial,sans-serif" font-size="4.2" fill="#94A3B8">build123d / OpenCASCADE OCP (ADR-0014)</text>',
            view_svg,
            "</svg>",
        ]
    )
    png_path.parent.mkdir(parents=True, exist_ok=True)
    cairosvg.svg2png(bytestring=svg_doc.encode("utf-8"), write_to=str(png_path))
    if not png_path.is_file() or png_path.stat().st_size < 1000:
        raise RuntimeError(f"Generated preview PNG is missing or empty: {png_path}")
    return png_path
