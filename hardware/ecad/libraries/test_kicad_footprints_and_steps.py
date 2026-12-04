"""Regression tests for OwO-Custom-Parts KiCad 10 footprints and 3D STEP models (#100).

Enforces the 14-IC datasheet and Gerber audit invariants across
``hardware/ecad/libraries/OwO-Custom-Parts.pretty/`` and
``hardware/ecad/libraries/OwO-Custom-Parts.3dshapes/``:

1. Every SMD pad in every footprint has a valid solder-mask opening (either
   ``F.Mask``/``B.Mask``/``*.Mask`` on the pad itself or full enclosure inside
   an explicit filled ``fp_rect``/``fp_poly`` on ``F.Mask``).
2. Every non-gang-masked IC footprint with pitch >= 0.50 mm meets the mandatory
   PCBWay Matte Black LPI solder-mask dam (>= 0.127 mm / 5 mil).
3. ``SOT23_6_0P95MM_PITCH`` matches the 2.60 mm (+/-1.30 mm) TI DBV/DDC span
   and ``ESP32_S3_WROOM_1_MODULE_41PIN`` locks tracks, vias, pads, and pours on
   all copper layers inside its RF antenna keepout.
4. All 3D STEP models have datasheet-accurate orientations, outer envelopes,
   and Z_min == 0.000 mm seating (verified on both raw STEP geometry in stdlib
   CI and via OpenCASCADE ``build123d.import_step()`` when installed).
"""

from __future__ import annotations

import pathlib
import re
import unittest
from typing import Any

LIBRARIES_DIR = pathlib.Path(__file__).resolve().parent
PRETTY_DIR = LIBRARIES_DIR / "OwO-Custom-Parts.pretty"
SHAPES_DIR = LIBRARIES_DIR / "OwO-Custom-Parts.3dshapes"

MATTE_BLACK_LPI_MIN_DAM_MM = 0.127
EPS = 1e-6

# Footprints intentionally extending below Z=0 through/under the 1.60 mm PCB
INTENTIONAL_NEGATIVE_Z_STEPS = {
    "KAILH_CPG151101S11_MX_5PIN_HOTSWAP",
    "MILL_MAX_399_5PIN_RA_TARGET_THT",
    "MILL_MAX_829_5PIN_RA_POGO_THT",
    "SK6812MINI_E_REVERSE_MOUNT_CUTOUT",
}

# Non-gang-masked IC & crystal packages with pitch >= 0.50 mm
NON_GANG_IC_FOOTPRINTS = (
    "CRYSTAL_SMD_3225_4PAD_ABM8",
    "ESP32_S3_WROOM_1_MODULE_41PIN",
    "QFN24_4X4MM_0P50MM_EPAD2P55",
    "QFN36_6X6MM_0P50MM_EPAD3P7",
    "SOP8_208MIL_WIDE_1P27MM_PITCH",
    "SOT23_3_0P95MM_PITCH",
    "SOT23_5_0P95MM_PITCH",
    "SOT23_6_0P95MM_PITCH",
    "SOT583_DRL0008A_NO_EPAD",
    "TQFN16_3X3MM_0P50MM_EPAD1P1",
    "UQFN10_RSE0010A_GANG_MASK",
    "WSON12_DSS0012B_2X3MM_EPAD",
)

# Expected (dx, dy, z_min, z_max) envelopes for all 23 3D STEP models (mm)
EXPECTED_STEP_BBOXES: dict[str, tuple[float, float, float, float]] = {
    "CRYSTAL_SMD_3225_4PAD_ABM8": (3.20, 2.50, 0.00, 0.80),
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
    "SOP8_208MIL_WIDE_1P27MM_PITCH": (8.10, 5.28, 0.00, 2.16),
    "SOT23_3_0P95MM_PITCH": (2.90, 2.40, 0.00, 0.95),
    "SOT23_5_0P95MM_PITCH": (2.80, 2.90, 0.00, 1.15),
    "SOT23_6_0P95MM_PITCH": (2.80, 2.90, 0.00, 1.45),
    "SOT583_DRL0008A_NO_EPAD": (1.60, 2.10, 0.00, 0.60),
    "TQFN16_3X3MM_0P50MM_EPAD1P1": (3.00, 3.00, 0.00, 0.75),
    "UQFN10_RSE0010A_GANG_MASK": (1.50, 2.00, 0.00, 0.55),
    "WSON12_DSS0012B_2X3MM_EPAD": (2.00, 3.00, 0.00, 0.75),
}

_TOKEN_RE = re.compile(r'\s*(?:(\()|(\))|"((?:\\.|[^"\\])*)"|([^\s()]+))')
_STEP_NUM = r"[-+]?\d+(?:\.\d*)?(?:[Ee][-+]?\d+)?"
_STEP_POINT_RE = re.compile(
    rf"#(\d+)\s*=\s*CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*"
    rf"({_STEP_NUM})\s*,\s*({_STEP_NUM})\s*,\s*({_STEP_NUM})\s*\)\s*\)"
)
_STEP_VERTEX_RE = re.compile(r"VERTEX_POINT\s*\(\s*'[^']*'\s*,\s*#(\d+)\s*\)")


def _parse_sexpr(text: str) -> list[Any]:
    """Parse a KiCad S-expression string into nested Python lists and atoms."""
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
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError("S-expression must have exactly one balanced top-level form")
    return stack[0][0]


def _children(node: list[Any], tag: str) -> list[list[Any]]:
    return [child for child in node[1:] if isinstance(child, list) and child and child[0] == tag]


def _child(node: list[Any], tag: str) -> list[Any] | None:
    for child in node[1:]:
        if isinstance(child, list) and child and child[0] == tag:
            return child
    return None


def _parse_pad(node: list[Any]) -> dict[str, Any]:
    """Extract normalized pad geometry and mask metadata from a KiCad pad S-expr."""
    at = _child(node, "at")
    size = _child(node, "size")
    layers = _child(node, "layers")
    if at is None or size is None or layers is None:
        raise ValueError(f"Malformed pad node: {node[:4]}")
    x = float(at[1])
    y = float(at[2])
    rot = float(at[3]) if len(at) > 3 else 0.0
    w = float(size[1])
    h = float(size[2])
    if abs((rot % 180.0) - 90.0) < 1e-3:
        w, h = h, w
    smm_node = _child(node, "solder_mask_margin")
    smm = float(smm_node[1]) if smm_node is not None else 0.0
    return {
        "name": str(node[1]),
        "type": str(node[2]),
        "shape": str(node[3]),
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "layers": [str(item) for item in layers[1:]],
        "smm": smm,
    }


def _extract_mask_rects(root: list[Any], layer_name: str) -> list[tuple[float, float, float, float]]:
    """Return axis-aligned filled bounding boxes of fp_rect/fp_poly shapes on layer_name."""
    boxes: list[tuple[float, float, float, float]] = []
    for tag in ("fp_rect", "fp_poly"):
        for node in _children(root, tag):
            layer_node = _child(node, "layer")
            if layer_node is None or layer_node[1] != layer_name:
                continue
            fill_node = _child(node, "fill")
            if fill_node is not None and fill_node[1] not in ("yes", "solid"):
                continue
            if tag == "fp_rect":
                start = _child(node, "start")
                end = _child(node, "end")
                if start is None or end is None:
                    raise ValueError(f"Malformed fp_rect on {layer_name}")
                xs = (float(start[1]), float(end[1]))
                ys = (float(start[2]), float(end[2]))
                boxes.append((min(xs), min(ys), max(xs), max(ys)))
            else:
                pts_node = _child(node, "pts")
                if pts_node is None:
                    raise ValueError(f"Malformed fp_poly on {layer_name}")
                pts = [(float(p[1]), float(p[2])) for p in _children(pts_node, "xy")]
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                boxes.append((min(xs), min(ys), max(xs), max(ys)))
    return boxes


def _min_orthogonal_mask_dam(pads: list[dict[str, Any]]) -> tuple[float, tuple[str, str] | None]:
    """Compute minimum Matte Black LPI solder-mask dam between any two opposing SMD pads.

    Measures the clear mask web between every pair of masked pads whose copper
    projections overlap along either X or Y (covering collinear pin-to-pin rows
    as well as perimeter-pad-to-EPAD and side-to-end gaps).
    """
    masked = [p for p in pads if p["type"] == "smd" and any("Mask" in lay for lay in p["layers"])]
    min_dam = float("inf")
    worst: tuple[str, str] | None = None
    for idx, p1 in enumerate(masked):
        x1_lo, x1_hi = p1["x"] - p1["w"] * 0.5, p1["x"] + p1["w"] * 0.5
        y1_lo, y1_hi = p1["y"] - p1["h"] * 0.5, p1["y"] + p1["h"] * 0.5
        for p2 in masked[idx + 1 :]:
            x2_lo, x2_hi = p2["x"] - p2["w"] * 0.5, p2["x"] + p2["w"] * 0.5
            y2_lo, y2_hi = p2["y"] - p2["h"] * 0.5, p2["y"] + p2["h"] * 0.5

            x_overlap = min(x1_hi, x2_hi) - max(x1_lo, x2_lo)
            y_overlap = min(y1_hi, y2_hi) - max(y1_lo, y2_lo)

            if x_overlap > EPS:
                cu_gap = max(y1_lo, y2_lo) - min(y1_hi, y2_hi)
                dam = cu_gap - p1["smm"] - p2["smm"]
            elif y_overlap > EPS:
                cu_gap = max(x1_lo, x2_lo) - min(x1_hi, x2_hi)
                dam = cu_gap - p1["smm"] - p2["smm"]
            else:
                continue

            if dam < min_dam:
                min_dam = dam
                worst = (p1["name"], p2["name"])
    return min_dam, worst


def _raw_step_bbox(step_path: pathlib.Path) -> tuple[float, float, float, float, float, float]:
    """Compute world-space B-Rep VERTEX_POINT bounds from an ISO-10303-21 STEP file."""
    text = step_path.read_text(encoding="utf-8")
    points = {
        int(m.group(1)): (float(m.group(2)), float(m.group(3)), float(m.group(4)))
        for m in _STEP_POINT_RE.finditer(text)
    }
    vertices = [
        points[int(m.group(1))]
        for m in _STEP_VERTEX_RE.finditer(text)
        if int(m.group(1)) in points
    ]
    if not vertices:
        raise ValueError(f"No 3D VERTEX_POINT entries found in {step_path}")
    xs = [p[0] for p in vertices]
    ys = [p[1] for p in vertices]
    zs = [p[2] for p in vertices]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


class TestKiCadFootprintsAndSteps(unittest.TestCase):
    """Audit regression suite for OwO-Custom-Parts footprints and 3D STEP models."""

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
                if any(lay in ("F.Mask", "B.Mask", "*.Mask") for lay in pad["layers"]):
                    continue
                target_rects = b_mask_rects if "B.Cu" in pad["layers"] else f_mask_rects
                px0, px1 = pad["x"] - pad["w"] * 0.5, pad["x"] + pad["w"] * 0.5
                py0, py1 = pad["y"] - pad["h"] * 0.5, pad["y"] + pad["h"] * 0.5
                covered = any(
                    rx0 <= px0 + EPS and rx1 >= px1 - EPS and ry0 <= py0 + EPS and ry1 >= py1 - EPS
                    for rx0, ry0, rx1, ry1 in target_rects
                )
                self.assertTrue(
                    covered,
                    f"{mod_path.name} SMD pad {pad['name']!r} has neither a Mask layer nor an enclosing F.Mask/B.Mask shape",
                )

        # Specific P0 checks: QFN56 gang windows, UQFN10 individual NSMD, Fiducial Ø2.00 mm
        qfn56_root = _parse_sexpr(
            (PRETTY_DIR / "QFN56_7X7MM_0P40MM_RP2040_GANG_MASK.kicad_mod").read_text(encoding="utf-8")
        )
        qfn56_windows = _extract_mask_rects(qfn56_root, "F.Mask")
        self.assertEqual(len(qfn56_windows), 4, "RP2040 QFN56 must define 4 F.Mask gang-window rectangles")
        epad = next(p for p in (_parse_pad(n) for n in _children(qfn56_root, "pad")) if p["name"] == "57")
        epad_mask_half = epad["w"] * 0.5 + epad["smm"]
        for rx0, ry0, rx1, ry1 in qfn56_windows:
            inner_edge = min(abs(rx0), abs(rx1)) if abs(rx0) > 2.0 else min(abs(ry0), abs(ry1))
            self.assertGreaterEqual(
                inner_edge - epad_mask_half,
                MATTE_BLACK_LPI_MIN_DAM_MM,
                "RP2040 gang window must keep >= 0.127 mm mask dam to EPAD",
            )

        uqfn10_root = _parse_sexpr(
            (PRETTY_DIR / "UQFN10_RSE0010A_GANG_MASK.kicad_mod").read_text(encoding="utf-8")
        )
        uqfn10_pads = [_parse_pad(n) for n in _children(uqfn10_root, "pad")]
        self.assertEqual(len(uqfn10_pads), 10)
        for pad in uqfn10_pads:
            self.assertIn("F.Mask", pad["layers"], f"UQFN10 pad {pad['name']} missing F.Mask")
            self.assertLessEqual(pad["smm"], 0.05 + EPS, f"UQFN10 pad {pad['name']} smm > 0.05 mm")

        fid_root = _parse_sexpr(
            (PRETTY_DIR / "OPTICAL_FIDUCIAL_ENIG_1P0MM.kicad_mod").read_text(encoding="utf-8")
        )
        fid_pad = next(p for p in (_parse_pad(n) for n in _children(fid_root, "pad")) if p["name"] == "FID")
        self.assertIn("F.Mask", fid_pad["layers"], "OPTICAL_FIDUCIAL pad FID missing F.Mask")
        self.assertAlmostEqual(fid_pad["smm"], 0.50, places=4, msg="OPTICAL_FIDUCIAL must expose Ø2.00 mm (smm=0.50)")

    def test_02_matte_black_lpi_solder_mask_dam_ge_0p127mm_on_ic_packages(self) -> None:
        expected_min_dams = {
            "QFN36_6X6MM_0P50MM_EPAD3P7": 0.140,
            "QFN24_4X4MM_0P50MM_EPAD2P55": 0.140,
            "TQFN16_3X3MM_0P50MM_EPAD1P1": 0.140,
            "WSON12_DSS0012B_2X3MM_EPAD": 0.130,
            "SOT583_DRL0008A_NO_EPAD": 0.130,
            "UQFN10_RSE0010A_GANG_MASK": 0.150,
        }

        for stem in NON_GANG_IC_FOOTPRINTS:
            root = _parse_sexpr((PRETTY_DIR / f"{stem}.kicad_mod").read_text(encoding="utf-8"))
            pads = [_parse_pad(n) for n in _children(root, "pad")]
            min_dam, worst = _min_orthogonal_mask_dam(pads)
            floor = expected_min_dams.get(stem, MATTE_BLACK_LPI_MIN_DAM_MM)
            self.assertGreaterEqual(
                min_dam + EPS,
                floor,
                f"{stem} Matte Black LPI solder-mask dam {min_dam:.4f} mm < {floor:.3f} mm (worst pair: {worst})",
            )

        # Verify QFN24 perimeter pad width narrowed 0.30 -> 0.27 mm
        qfn24_root = _parse_sexpr(
            (PRETTY_DIR / "QFN24_4X4MM_0P50MM_EPAD2P55.kicad_mod").read_text(encoding="utf-8")
        )
        for pad in (_parse_pad(n) for n in _children(qfn24_root, "pad")):
            if pad["name"] == "25":
                continue
            self.assertAlmostEqual(
                min(pad["w"], pad["h"]),
                0.27,
                places=4,
                msg=f"QFN24 pad {pad['name']} width must be 0.27 mm",
            )

    def test_03_sot23_6_row_span_and_esp32_antenna_keepout(self) -> None:
        sot6_root = _parse_sexpr(
            (PRETTY_DIR / "SOT23_6_0P95MM_PITCH.kicad_mod").read_text(encoding="utf-8")
        )
        sot6_pads = [_parse_pad(n) for n in _children(sot6_root, "pad")]
        self.assertEqual(len(sot6_pads), 6)
        xs = sorted({round(p["x"], 4) for p in sot6_pads})
        self.assertEqual(xs, [-1.3, 1.3], "SOT23_6 row span must be 2.60 mm (+/-1.30 mm)")

        esp_root = _parse_sexpr(
            (PRETTY_DIR / "ESP32_S3_WROOM_1_MODULE_41PIN.kicad_mod").read_text(encoding="utf-8")
        )
        descr_node = _child(esp_root, "descr")
        self.assertIsNotNone(descr_node)
        self.assertNotIn("Y=+6.75..+12.75", str(descr_node[1]))

        inner_keepout_found = False
        for zone in _children(esp_root, "zone"):
            layers_node = _child(zone, "layers")
            if layers_node is None:
                continue
            layer_set = {str(item) for item in layers_node[1:]}
            if {"In1.Cu", "In2.Cu"}.issubset(layer_set):
                inner_keepout_found = True
                keepout = _child(zone, "keepout")
                self.assertIsNotNone(keepout)
                rules = {child[0]: child[1] for child in keepout[1:] if isinstance(child, list)}
                self.assertEqual(rules.get("tracks"), "not_allowed")
                self.assertEqual(rules.get("vias"), "not_allowed")
                self.assertEqual(rules.get("pads"), "not_allowed")
                self.assertEqual(rules.get("copperpour"), "not_allowed")
        self.assertTrue(inner_keepout_found, "ESP32-S3 footprint missing inner-layer RF keepout zone")

    def test_04_step_raw_geometry_z_origin_and_envelope_stdlib(self) -> None:
        step_files = sorted(SHAPES_DIR.glob("*.step"))
        self.assertEqual(len(step_files), len(EXPECTED_STEP_BBOXES))

        for step_path in step_files:
            stem = step_path.stem
            self.assertIn(stem, EXPECTED_STEP_BBOXES, f"Unexpected STEP file {stem}")
            exp_dx, exp_dy, exp_zmin, exp_zmax = EXPECTED_STEP_BBOXES[stem]
            x0, x1, y0, y1, z0, z1 = _raw_step_bbox(step_path)
            dx, dy = x1 - x0, y1 - y0

            if stem not in INTENTIONAL_NEGATIVE_Z_STEPS:
                self.assertAlmostEqual(
                    z0,
                    0.0,
                    delta=0.002,
                    msg=f"{stem}.step raw Z_min={z0:.4f} mm must sit flush at 0.000 mm",
                )
            self.assertAlmostEqual(z0, exp_zmin, delta=0.01, msg=f"{stem}.step Z_min mismatch")
            self.assertAlmostEqual(z1, exp_zmax, delta=0.01, msg=f"{stem}.step Z_max mismatch")
            self.assertAlmostEqual(dx, exp_dx, delta=0.02, msg=f"{stem}.step X span mismatch")
            # Cylindrical THT tails place seam vertices at the cylinder center-Y, 0.38 mm inside the arc extreme
            dy_tol = 0.40 if stem.startswith("MILL_MAX_") else 0.02
            self.assertAlmostEqual(dy, exp_dy, delta=dy_tol, msg=f"{stem}.step Y span mismatch")

        # Explicitly verify SOT23-3 long axis is along X (dx > dy)
        x0, x1, y0, y1, z0, z1 = _raw_step_bbox(SHAPES_DIR / "SOT23_3_0P95MM_PITCH.step")
        self.assertGreater(x1 - x0, y1 - y0, "SOT23_3 STEP long axis must lie along X matching pads")

    def test_05_build123d_import_step_exact_bboxes_when_installed(self) -> None:
        try:
            from build123d import import_step
        except ImportError:
            self.skipTest("build123d not installed in this Python environment (CI stdlib runner)")

        for stem, (exp_dx, exp_dy, exp_zmin, exp_zmax) in sorted(EXPECTED_STEP_BBOXES.items()):
            step_path = SHAPES_DIR / f"{stem}.step"
            shape = import_step(str(step_path))
            bb = shape.bounding_box()
            if stem not in INTENTIONAL_NEGATIVE_Z_STEPS:
                self.assertAlmostEqual(
                    bb.min.Z,
                    0.0,
                    delta=0.002,
                    msg=f"OCP bbox {stem}.step Z_min={bb.min.Z:.4f} mm must equal 0.000 mm",
                )
            self.assertAlmostEqual(bb.min.Z, exp_zmin, delta=0.01, msg=f"OCP {stem} Z_min mismatch")
            self.assertAlmostEqual(bb.max.Z, exp_zmax, delta=0.01, msg=f"OCP {stem} Z_max mismatch")
            self.assertAlmostEqual(bb.size.X, exp_dx, delta=0.02, msg=f"OCP {stem} X span mismatch")
            self.assertAlmostEqual(bb.size.Y, exp_dy, delta=0.02, msg=f"OCP {stem} Y span mismatch")


if __name__ == "__main__":
    unittest.main()
