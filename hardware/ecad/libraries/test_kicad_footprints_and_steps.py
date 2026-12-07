"""Regression tests for OwO-Custom-Parts KiCad 10 footprints, symbols, and 3D STEPs (#100).

Enforces the 14-IC datasheet and Gerber audit invariants across
``hardware/ecad/libraries/OwO-Custom-Parts.pretty/``,
``hardware/ecad/libraries/OwO-Custom-Parts.kicad_sym``, and
``hardware/ecad/libraries/OwO-Custom-Parts.3dshapes/``:

1. Every SMD pad in every footprint has a valid same-side solder-mask opening
   (pad ``F.Mask``/``B.Mask``/``*.Mask`` with positive aperture, or full
   enclosure inside an explicit filled ``fp_rect`` on the matching mask layer).
2. Every non-gang-masked footprint with >= 2 masked SMD pads meets the PCBWay
   Matte Black LPI solder-mask dam (>= 0.127 mm / 5 mil) under exact 2D
   rounded-rectangle Euclidean distance (including QFN/TQFN diagonal corners).
3. ``SOT23_6_0P95MM_PITCH`` matches the 2.60 mm (+/-1.30 mm) span, courtyard,
   and Pin-1 silk dot; ``ESP32_S3_WROOM_1_MODULE_41PIN`` locks inner-layer RF
   keepouts; ``TI_TPS7A2033_LOW_NOISE_3V3_LDO`` Pin 5 (OUT) is ``power_out``.
4. All 23 3D STEP models have zero non-identity transforms, datasheet-accurate
   envelopes, and Z_min == 0.000 mm seating (verified on raw STEP vertices in
   stdlib CI and via ``build123d.import_step()`` when installed), plus live
   ``kicad-cli fp export svg --layers F.Mask`` verification when installed.
"""

from __future__ import annotations

import math
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest
from typing import Any

LIBRARIES_DIR = pathlib.Path(__file__).resolve().parent
PRETTY_DIR = LIBRARIES_DIR / "OwO-Custom-Parts.pretty"
SHAPES_DIR = LIBRARIES_DIR / "OwO-Custom-Parts.3dshapes"
SYM_PATH = LIBRARIES_DIR / "OwO-Custom-Parts.kicad_sym"

MATTE_BLACK_LPI_MIN_DAM_MM = 0.127
EPS = 1e-6

# Expected (dx, dy, z_min, z_max) envelopes for all 26 3D STEP models (mm)
EXPECTED_STEP_BBOXES: dict[str, tuple[float, float, float, float]] = {
    "CRYSTAL_SMD_3225_4PAD_ABM8": (3.20, 2.50, 0.00, 0.80),
    "DIODE_SOD123FL_SMF": (3.60, 1.60, 0.00, 1.08),
    "DIODE_SOD323_SC76": (2.50, 1.25, 0.00, 0.95),
    "ESP32_S3_WROOM_1_MODULE_41PIN": (18.00, 25.50, 0.00, 3.10),
    "GCT_USB4105_GF_A_USBC_16PIN": (8.94, 7.40, 0.00, 3.16),
    "HIROSE_FH35C_45PIN_0P3MM_STAGGERED": (15.10, 3.35, 0.00, 0.95),
    "INDUCTOR_SMD_4441_SPM4020T": (4.40, 4.10, 0.00, 2.00),
    "JST_SM02B_GHS_TB_RA_2PIN": (5.75, 5.40, 0.00, 4.25),
    "KAILH_CPG151101S11_MX_5PIN_HOTSWAP": (16.00, 5.04, -3.45, -1.60),
    "MILL_MAX_399_5PIN_RA_TARGET_THT": (12.70, 6.368, -3.23, 2.54),
    "MILL_MAX_829_5PIN_RA_POGO_THT": (12.70, 10.92, -3.23, 2.54),
    "QFN24_4X4MM_0P50MM_EPAD2P55": (4.00, 4.00, 0.00, 0.75),
    "QFN36_6X6MM_0P50MM_EPAD3P7": (6.00, 6.00, 0.00, 0.90),
    "QFN56_7X7MM_0P40MM_RP2040_GANG_MASK": (7.00, 7.00, 0.00, 0.90),
    "SK6812MINI_E_REVERSE_MOUNT_CUTOUT": (5.60, 2.80, -0.94, 0.84),
    "SMD_0603_METRIC_1608": (1.60, 0.80, 0.00, 0.80),
    "SMD_0805_METRIC_2012": (2.00, 1.25, 0.00, 1.25),
    "SMD_3528_21_TANTALUM_B": (3.50, 2.80, 0.00, 1.90),
    "SOP8_208MIL_WIDE_1P27MM_PITCH": (8.10, 5.28, 0.00, 2.16),
    "SOT23_3_0P95MM_PITCH": (2.90, 2.40, 0.00, 0.95),
    "SOT23_5_0P95MM_PITCH": (2.80, 2.90, 0.00, 1.15),
    "SOT23_6_0P95MM_PITCH": (2.80, 2.90, 0.00, 1.45),
    "SOT583_DRL0008A_NO_EPAD": (1.60, 2.10, 0.00, 0.60),
    "TQFN16_3X3MM_0P50MM_EPAD1P1": (3.00, 3.00, 0.00, 0.75),
    "UQFN10_RSE0010A_GANG_MASK": (1.50, 2.00, 0.00, 0.55),
    "WSON12_DSS0012B_2X3MM_EPAD": (2.00, 3.00, 0.00, 0.75),
}

_TOKEN_RE = re.compile(r'\s*(?:(\()|(\))|"((?:\\.|[^"\\])*)"|([^\s()"]+))')
_STEP_NUM = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?"
_STEP_POINT_RE = re.compile(
    rf"#(\d+)\s*=\s*CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*"
    rf"({_STEP_NUM})\s*,\s*({_STEP_NUM})\s*,\s*({_STEP_NUM})\s*\)\s*\)"
)
_STEP_VERTEX_RE = re.compile(r"VERTEX_POINT\s*\(\s*'[^']*'\s*,\s*#(\d+)\s*\)")
_STEP_TRANSFORM_RE = re.compile(
    r"ITEM_DEFINED_TRANSFORMATION\s*\([^,]*,[^,]*,\s*#(\d+)\s*,\s*#(\d+)\s*\)"
)
_STEP_AXIS_RE = re.compile(
    r"#(\d+)\s*=\s*AXIS2_PLACEMENT_3D\s*\([^,]*,\s*#(\d+)\s*,"
)


def _parse_sexpr(text: str) -> list[Any]:
    """Parse a KiCad S-expression string into a nested Python list."""
    text = text.strip()
    stack: list[list[Any]] = [[]]
    pos = 0
    length = len(text)
    while pos < length:
        match = _TOKEN_RE.match(text, pos)
        if match is None:
            raise ValueError(f"Unexpected token at offset {pos}: {text[pos : pos + 32]!r}")
        pos = match.end()
        lparen, rparen, quoted, atom = match.groups()
        if lparen:
            node: list[Any] = []
            stack[-1].append(node)
            stack.append(node)
        elif rparen:
            if len(stack) == 1:
                raise ValueError(f"Unmatched closing paren at offset {pos}")
            stack.pop()
        elif quoted is not None:
            stack[-1].append(quoted.replace('\\"', '"').replace("\\\\", "\\"))
        elif atom is not None:
            stack[-1].append(atom)
    if len(stack) != 1 or len(stack[0]) != 1 or not isinstance(stack[0][0], list):
        raise ValueError("S-expression must have exactly one balanced top-level list")
    return stack[0][0]


def _load_mod(stem: str) -> list[Any]:
    return _parse_sexpr((PRETTY_DIR / f"{stem}.kicad_mod").read_text(encoding="utf-8"))


def _children(node: list[Any], tag: str) -> list[list[Any]]:
    return [child for child in node[1:] if isinstance(child, list) and child and child[0] == tag]


def _child(node: list[Any], tag: str) -> list[Any] | None:
    for child in node[1:]:
        if isinstance(child, list) and child and child[0] == tag:
            return child
    return None


def _parse_pad(node: list[Any]) -> dict[str, Any]:
    """Extract normalized pad geometry, corner radius, and mask metadata."""
    at = _child(node, "at")
    size = _child(node, "size")
    layers = _child(node, "layers")
    if at is None or size is None or layers is None:
        raise ValueError(f"Malformed pad node: {node[:4]}")
    x = float(at[1])
    y = float(at[2])
    rot = float(at[3]) if len(at) > 3 else 0.0
    if abs(rot % 90.0) > 1e-3:
        raise ValueError(f"Unsupported non-orthogonal pad rotation {rot} on pad {node[1]!r}")
    w = float(size[1])
    h = float(size[2])
    if abs((rot % 180.0) - 90.0) < 1e-3:
        w, h = h, w
    smm_node = _child(node, "solder_mask_margin")
    smm = float(smm_node[1]) if smm_node is not None else 0.0
    shape = str(node[3])
    rratio_node = _child(node, "roundrect_rratio")
    if shape == "circle":
        corner_r = min(w, h) * 0.5
    elif shape == "roundrect" and rratio_node is not None:
        corner_r = min(w, h) * float(rratio_node[1])
    else:
        corner_r = 0.0
    return {
        "name": str(node[1]),
        "type": str(node[2]),
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "corner_r": corner_r,
        "layers": [str(item) for item in layers[1:]],
        "smm": smm,
    }


def _extract_mask_rects(root: list[Any], layer_name: str) -> list[tuple[float, float, float, float]]:
    """Return bounding boxes of explicitly filled fp_rect openings on layer_name."""
    boxes: list[tuple[float, float, float, float]] = []
    for node in _children(root, "fp_rect"):
        layer_node = _child(node, "layer")
        if layer_node is None or layer_node[1] != layer_name:
            continue
        fill_node = _child(node, "fill")
        if fill_node is None or fill_node[1] not in ("yes", "solid"):
            continue
        start = _child(node, "start")
        end = _child(node, "end")
        if start is None or end is None:
            raise ValueError(f"Malformed fp_rect on {layer_name}")
        xs = (float(start[1]), float(end[1]))
        ys = (float(start[2]), float(end[2]))
        boxes.append((min(xs), min(ys), max(xs), max(ys)))
    return boxes


def _mask_opening_distance(p1: dict[str, Any], p2: dict[str, Any]) -> float:
    """Compute exact 2D Euclidean clearance between two rounded-rectangle mask openings."""
    r1 = p1["corner_r"] + p1["smm"]
    r2 = p2["corner_r"] + p2["smm"]
    hx1 = max(0.0, p1["w"] * 0.5 - p1["corner_r"])
    hy1 = max(0.0, p1["h"] * 0.5 - p1["corner_r"])
    hx2 = max(0.0, p2["w"] * 0.5 - p2["corner_r"])
    hy2 = max(0.0, p2["h"] * 0.5 - p2["corner_r"])
    dx = max(0.0, abs(p1["x"] - p2["x"]) - hx1 - hx2)
    dy = max(0.0, abs(p1["y"] - p2["y"]) - hy1 - hy2)
    return math.hypot(dx, dy) - r1 - r2


def _min_2d_mask_dam(pads: list[dict[str, Any]], mask_layer: str) -> tuple[float, tuple[str, str] | None]:
    """Compute minimum 2D Matte Black LPI solder-mask web across all SMD pads on mask_layer."""
    masked = [
        p
        for p in pads
        if p["type"] == "smd" and (mask_layer in p["layers"] or "*.Mask" in p["layers"])
    ]
    min_dam = float("inf")
    worst: tuple[str, str] | None = None
    for idx, p1 in enumerate(masked):
        for p2 in masked[idx + 1 :]:
            dam = _mask_opening_distance(p1, p2)
            if dam < min_dam:
                min_dam = dam
                worst = (p1["name"], p2["name"])
    return min_dam, worst


def _box_to_box_clearance(
    a: tuple[float, float, float, float], b: tuple[float, float, float, float]
) -> float:
    dx = max(0.0, max(a[0], b[0]) - min(a[2], b[2]))
    dy = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
    return math.hypot(dx, dy)


def _raw_step_bbox(step_path: pathlib.Path) -> tuple[float, float, float, float, float, float]:
    """Compute world-space B-Rep VERTEX_POINT bounds and assert zero assembly offset."""
    text = step_path.read_text(encoding="utf-8")
    points = {
        int(m.group(1)): (float(m.group(2)), float(m.group(3)), float(m.group(4)))
        for m in _STEP_POINT_RE.finditer(text)
    }
    axis_origins = {int(m.group(1)): int(m.group(2)) for m in _STEP_AXIS_RE.finditer(text)}
    for m in _STEP_TRANSFORM_RE.finditer(text):
        for axis_id in (int(m.group(1)), int(m.group(2))):
            origin_id = axis_origins.get(axis_id)
            if origin_id not in points:
                raise ValueError(f"{step_path.name}: unresolved AXIS2_PLACEMENT_3D #{axis_id}")
            ox, oy, oz = points[origin_id]
            if max(abs(ox), abs(oy), abs(oz)) > 1e-4:
                raise ValueError(
                    f"{step_path.name}: non-zero assembly transform ({ox}, {oy}, {oz}) on #{axis_id}"
                )

    vertices: list[tuple[float, float, float]] = []
    for m in _STEP_VERTEX_RE.finditer(text):
        vid = int(m.group(1))
        if vid not in points:
            raise ValueError(f"{step_path.name}: VERTEX_POINT references missing point #{vid}")
        vertices.append(points[vid])
    if not vertices:
        raise ValueError(f"No 3D VERTEX_POINT entries found in {step_path}")
    xs = [p[0] for p in vertices]
    ys = [p[1] for p in vertices]
    zs = [p[2] for p in vertices]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


class TestKiCadFootprintsAndSteps(unittest.TestCase):
    """Audit regression suite for OwO-Custom-Parts footprints, symbols, and 3D STEPs."""

    def _assert_step_bbox(
        self,
        stem: str,
        dx: float,
        dy: float,
        z_min: float,
        z_max: float,
        *,
        label: str,
        dy_tol: float = 0.02,
    ) -> None:
        exp_dx, exp_dy, exp_zmin, exp_zmax = EXPECTED_STEP_BBOXES[stem]
        zmin_tol = 0.002 if exp_zmin == 0.0 else 0.01
        self.assertAlmostEqual(z_min, exp_zmin, delta=zmin_tol, msg=f"{label} {stem} Z_min mismatch")
        self.assertAlmostEqual(z_max, exp_zmax, delta=0.01, msg=f"{label} {stem} Z_max mismatch")
        self.assertAlmostEqual(dx, exp_dx, delta=0.02, msg=f"{label} {stem} X span mismatch")
        self.assertAlmostEqual(dy, exp_dy, delta=dy_tol, msg=f"{label} {stem} Y span mismatch")

    def test_01_every_smd_pad_has_solder_mask_opening(self) -> None:
        mod_files = sorted(PRETTY_DIR.glob("*.kicad_mod"))
        self.assertGreaterEqual(len(mod_files), 27)

        for mod_path in mod_files:
            root = _parse_sexpr(mod_path.read_text(encoding="utf-8"))
            pads = [_parse_pad(p) for p in _children(root, "pad")]
            f_mask_rects = _extract_mask_rects(root, "F.Mask")
            b_mask_rects = _extract_mask_rects(root, "B.Mask")

            for pad in pads:
                if pad["type"] != "smd":
                    continue
                is_back = "B.Cu" in pad["layers"] and "F.Cu" not in pad["layers"]
                expected_mask = "B.Mask" if is_back else "F.Mask"
                if expected_mask in pad["layers"] or "*.Mask" in pad["layers"]:
                    self.assertGreater(
                        min(pad["w"], pad["h"]) + 2.0 * pad["smm"],
                        0.0,
                        f"{mod_path.name} pad {pad['name']!r} has collapsed solder-mask opening",
                    )
                    continue
                target_rects = b_mask_rects if is_back else f_mask_rects
                px0, px1 = pad["x"] - pad["w"] * 0.5, pad["x"] + pad["w"] * 0.5
                py0, py1 = pad["y"] - pad["h"] * 0.5, pad["y"] + pad["h"] * 0.5
                covered = any(
                    rx0 <= px0 + EPS and rx1 >= px1 - EPS and ry0 <= py0 + EPS and ry1 >= py1 - EPS
                    for rx0, ry0, rx1, ry1 in target_rects
                )
                self.assertTrue(
                    covered,
                    f"{mod_path.name} SMD pad {pad['name']!r} lacks {expected_mask} or an enclosing filled fp_rect",
                )

        qfn56_root = _load_mod("QFN56_7X7MM_0P40MM_RP2040_GANG_MASK")
        qfn56_windows = _extract_mask_rects(qfn56_root, "F.Mask")
        self.assertEqual(len(qfn56_windows), 4, "RP2040 QFN56 must define 4 F.Mask gang-window rectangles")
        epad = next(p for p in (_parse_pad(n) for n in _children(qfn56_root, "pad")) if p["name"] == "57")
        epad_box = (
            epad["x"] - epad["w"] * 0.5 - epad["smm"],
            epad["y"] - epad["h"] * 0.5 - epad["smm"],
            epad["x"] + epad["w"] * 0.5 + epad["smm"],
            epad["y"] + epad["h"] * 0.5 + epad["smm"],
        )
        for win in qfn56_windows:
            self.assertGreaterEqual(
                _box_to_box_clearance(win, epad_box),
                MATTE_BLACK_LPI_MIN_DAM_MM,
                f"RP2040 gang window {win} encroaches within 0.127 mm of EPAD mask {epad_box}",
            )

        uqfn10_pads = [_parse_pad(n) for n in _children(_load_mod("UQFN10_RSE0010A_GANG_MASK"), "pad")]
        self.assertEqual(len(uqfn10_pads), 10)
        for pad in uqfn10_pads:
            self.assertIn("F.Mask", pad["layers"], f"UQFN10 pad {pad['name']} missing F.Mask")
            self.assertLessEqual(pad["smm"], 0.05 + EPS, f"UQFN10 pad {pad['name']} smm > 0.05 mm")

        fid_pad = next(
            p for p in (_parse_pad(n) for n in _children(_load_mod("OPTICAL_FIDUCIAL_ENIG_1P0MM"), "pad"))
            if p["name"] == "FID"
        )
        self.assertIn("F.Mask", fid_pad["layers"], "OPTICAL_FIDUCIAL pad FID missing F.Mask")
        self.assertAlmostEqual(fid_pad["smm"], 0.50, places=4, msg="OPTICAL_FIDUCIAL must expose Ø2.00 mm")

    def test_02_matte_black_lpi_solder_mask_dam_ge_0p127mm_all_footprints(self) -> None:
        expected_min_dams = {
            "GCT_USB4105_GF_A_USBC_16PIN": 0.130,
            "QFN24_4X4MM_0P50MM_EPAD2P55": 0.135,
            "QFN36_6X6MM_0P50MM_EPAD3P7": 0.140,
            "SOT583_DRL0008A_NO_EPAD": 0.130,
            "TQFN16_3X3MM_0P50MM_EPAD1P1": 0.140,
            "UQFN10_RSE0010A_GANG_MASK": 0.150,
            "WSON12_DSS0012B_2X3MM_EPAD": 0.130,
        }

        checked = 0
        for mod_path in sorted(PRETTY_DIR.glob("*.kicad_mod")):
            stem = mod_path.stem
            root = _parse_sexpr(mod_path.read_text(encoding="utf-8"))
            if _extract_mask_rects(root, "F.Mask") or _extract_mask_rects(root, "B.Mask"):
                continue
            pads = [_parse_pad(n) for n in _children(root, "pad")]
            for mask_layer in ("F.Mask", "B.Mask"):
                masked_count = sum(
                    1
                    for p in pads
                    if p["type"] == "smd" and (mask_layer in p["layers"] or "*.Mask" in p["layers"])
                )
                if masked_count < 2:
                    continue
                checked += 1
                min_dam, worst = _min_2d_mask_dam(pads, mask_layer)
                self.assertIsNotNone(worst, f"{stem} ({mask_layer}) produced no pad pair")
                floor = expected_min_dams.get(stem, MATTE_BLACK_LPI_MIN_DAM_MM)
                self.assertGreaterEqual(
                    min_dam + EPS,
                    floor,
                    f"{stem} ({mask_layer}) 2D Matte Black LPI dam {min_dam:.4f} mm < {floor:.3f} mm (worst: {worst})",
                )
        self.assertGreaterEqual(checked, 18)

        for pad in (_parse_pad(n) for n in _children(_load_mod("QFN24_4X4MM_0P50MM_EPAD2P55"), "pad")):
            if pad["name"] != "25":
                self.assertAlmostEqual(min(pad["w"], pad["h"]), 0.27, places=4)

    def test_03_sot23_6_esp32_keepout_and_tps7a2033_pin5(self) -> None:
        sot6_root = _load_mod("SOT23_6_0P95MM_PITCH")
        sot6_pads = [_parse_pad(n) for n in _children(sot6_root, "pad")]
        self.assertEqual(len(sot6_pads), 6)
        self.assertEqual(sorted({round(p["x"], 4) for p in sot6_pads}), [-1.3, 1.3])
        crtyd_xs = sorted(
            {
                round(float(pt[1]), 4)
                for line in _children(sot6_root, "fp_line")
                if (_child(line, "layer") or ["", ""])[1] == "F.CrtYd"
                for pt in (_child(line, "start"), _child(line, "end"))
                if pt is not None
            }
        )
        self.assertEqual(crtyd_xs, [-2.1, 2.1], "SOT23_6 courtyard must widen to +/-2.10 mm")
        pin1_circle = _child(sot6_root, "fp_circle")
        self.assertIsNotNone(pin1_circle)
        center = _child(pin1_circle, "center")
        self.assertEqual((float(center[1]), float(center[2])), (-2.15, -1.65))

        esp_root = _load_mod("ESP32_S3_WROOM_1_MODULE_41PIN")
        descr_node = _child(esp_root, "descr")
        self.assertIsNotNone(descr_node)
        self.assertNotIn("Y=+6.75..+12.75", str(descr_node[1]))

        inner_keepout_found = False
        for zone in _children(esp_root, "zone"):
            layers_node = _child(zone, "layers")
            if layers_node is None:
                continue
            if {"In1.Cu", "In2.Cu"}.issubset({str(item) for item in layers_node[1:]}):
                inner_keepout_found = True
                keepout = _child(zone, "keepout")
                self.assertIsNotNone(keepout)
                rules = {child[0]: child[1] for child in keepout[1:] if isinstance(child, list)}
                for key in ("tracks", "vias", "pads", "copperpour"):
                    self.assertEqual(rules.get(key), "not_allowed")
        self.assertTrue(inner_keepout_found, "ESP32-S3 footprint missing inner-layer RF keepout zone")

        sym_root = _parse_sexpr(SYM_PATH.read_text(encoding="utf-8"))
        tps = next(
            s for s in _children(sym_root, "symbol") if s[1] == "TI_TPS7A2033_LOW_NOISE_3V3_LDO"
        )
        pin5 = next(
            pin
            for unit in _children(tps, "symbol")
            for pin in _children(unit, "pin")
            if (_child(pin, "number") or ["", ""])[1] == "5"
        )
        self.assertEqual(pin5[1], "power_out", "TPS7A2033 Pin 5 (OUT) must be power_out")

    def test_04_step_raw_geometry_z_origin_and_envelope_stdlib(self) -> None:
        step_files = sorted(SHAPES_DIR.glob("*.step"))
        self.assertEqual(len(step_files), len(EXPECTED_STEP_BBOXES))
        for step_path in step_files:
            stem = step_path.stem
            self.assertIn(stem, EXPECTED_STEP_BBOXES, f"Unexpected STEP file {stem}")
            x0, x1, y0, y1, z0, z1 = _raw_step_bbox(step_path)
            # Cylindrical THT tails place seam vertices at cylinder center-Y, 0.38 mm inside arc extreme
            dy_tol = 0.40 if stem.startswith("MILL_MAX_") else 0.02
            self._assert_step_bbox(stem, x1 - x0, y1 - y0, z0, z1, label="raw STEP", dy_tol=dy_tol)

    def test_05_build123d_import_step_exact_bboxes_when_installed(self) -> None:
        try:
            from build123d import import_step
        except ImportError:
            self.skipTest("build123d not installed in this Python environment (CI stdlib runner)")

        for stem in sorted(EXPECTED_STEP_BBOXES):
            bb = import_step(str(SHAPES_DIR / f"{stem}.step")).bounding_box()
            self._assert_step_bbox(stem, bb.size.X, bb.size.Y, bb.min.Z, bb.max.Z, label="OCP STEP")

    def test_06_kicad_cli_renders_p0_fmask_openings_when_installed(self) -> None:
        kicad_cli = shutil.which("kicad-cli")
        if kicad_cli is None:
            self.skipTest("kicad-cli not installed in this environment (CI stdlib runner)")

        expected_primitives = {
            "QFN56_7X7MM_0P40MM_RP2040_GANG_MASK": 5,
            "UQFN10_RSE0010A_GANG_MASK": 10,
            "OPTICAL_FIDUCIAL_ENIG_1P0MM": 1,
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            for fp, expected_count in expected_primitives.items():
                proc = subprocess.run(
                    [
                        kicad_cli,
                        "fp",
                        "export",
                        "svg",
                        "--layers",
                        "F.Mask",
                        "--output",
                        tmpdir,
                        "--fp",
                        fp,
                        str(PRETTY_DIR),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, f"kicad-cli failed on {fp}: {proc.stderr}")
                svg_text = (pathlib.Path(tmpdir) / f"{fp}.svg").read_text(encoding="utf-8")
                primitives = len(re.findall(r"<(?:path|circle|rect)\b", svg_text))
                self.assertEqual(
                    primitives,
                    expected_count,
                    f"{fp} F.Mask SVG rendered {primitives} primitives, expected {expected_count}",
                )


if __name__ == "__main__":
    unittest.main()
