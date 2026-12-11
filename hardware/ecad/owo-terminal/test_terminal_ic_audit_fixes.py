"""Regression tests for OwO Terminal V3 IC-audit electrical, via-in-pad, mask-dam, and routing fixes (#101)."""

from __future__ import annotations

import csv
import json
import math
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from collections import defaultdict

TERM_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = TERM_DIR.parents[2]
PCB_PATH = TERM_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pcb"
PRO_PATH = TERM_DIR / "OwO-Terminal-S1-Audio-V3.kicad_pro"
DRU_PATH = TERM_DIR / "OwO-Terminal-S1-Audio-V3.kicad_dru"
SCH_ROOT = TERM_DIR / "OwO-Terminal-S1-Audio-V3.kicad_sch"
BOM_MD = REPO_ROOT / "hardware" / "BOM.md"
PKG_DIR = TERM_DIR / "pcbway-kicad10" / "01-pcb-pcba"
GERBER_ZIP = PKG_DIR / "owo-terminal-v3-kicad10-gerbers.zip"
BOM_CSV = PKG_DIR / "owo-terminal-v3-kicad10-BOM.csv"
CPL_CSV = PKG_DIR / "owo-terminal-v3-kicad10-CPL.csv"
FAB_NOTES = PKG_DIR / "FAB-NOTES.txt"
CONNECTIVITY_TOML = TERM_DIR / "connectivity-tests.toml"


def _rot_pt(x: float, y: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return x * c + y * s, -x * s + y * c


def _find_kicad_cli() -> str | None:
    for candidate in (
        shutil.which("kicad-cli"),
        "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
    ):
        if candidate and pathlib.Path(candidate).is_file():
            return candidate
    return None


def _parse_pcb_geometry(pcb_text: str):
    """Extract footprints, pads, segments, vias, and SK6812MINI-E cutouts from KiCad 10 PCB text."""
    fp_pos: dict[str, tuple[str, str, float, float, float, str]] = {}
    pads: list[dict] = []
    cutouts: list[tuple[float, float, float, float]] = []

    for fm in re.finditer(r'\t\(footprint "OwO-Custom-Parts:([^"]+)"(.*?)\n\t\)', pcb_text, re.S):
        fp_name, body = fm.group(1), fm.group(2)
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', body)
        am = re.search(r'\n\t\t\(at ([^ ]+) ([^ )]+)(?: ([^ )]+))?\)', body)
        lm = re.search(r'\n\t\t\(layer "([^"]+)"\)', body)
        if not (ref_m and am and lm):
            raise ValueError(f"Malformed footprint block for {fp_name}")
        ref = ref_m.group(1)
        val_m = re.search(r'\(property "Value" "([^"]+)"', body)
        val = val_m.group(1) if val_m else ""
        fx, fy, frot = float(am.group(1)), float(am.group(2)), float(am.group(3) or 0.0)
        flayer = lm.group(1)
        fp_pos[ref] = (fp_name, flayer, fx, fy, frot, val)

        if fp_name == "SK6812MINI_E_REVERSE_MOUNT_CUTOUT":
            pts = [_rot_pt(lx, ly, frot) for lx in (-1.80, 1.80) for ly in (-1.60, 1.60)]
            cutouts.append((
                fx + min(p[0] for p in pts),
                fy + min(p[1] for p in pts),
                fx + max(p[0] for p in pts),
                fy + max(p[1] for p in pts),
            ))

        for pm in re.finditer(
            r'\(pad "([^"]*)" (smd|thru_hole|np_thru_hole) (\w+)\s+'
            r'\(at ([^ ]+) ([^ )]+)(?: ([^ )]+))?\)\s+\(size ([^ ]+) ([^ )]+)\)(.*?)\n\t+\)',
            body,
            re.S,
        ):
            pnum, ptype, _shape, lpx, lpy, prot, pw, ph, prest = pm.groups()
            if ptype == "np_thru_hole":
                continue
            lpx_f, lpy_f, pw_f, ph_f = float(lpx), float(lpy), float(pw), float(ph)
            prot_f = float(prot or 0.0)
            dx, dy = _rot_pt(lpx_f, lpy_f, frot)
            wx, wy = fx + dx, fy + dy
            ang = round(prot_f) % 180
            ew, eh = (ph_f, pw_f) if ang == 90 else (pw_f, ph_f)
            nm = re.search(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)', prest)
            nnet = nm.group(1) if nm else ""
            lmask = 3 if ptype == "thru_hole" else (2 if flayer == "B.Cu" else 1)
            is_epad = (pnum in ("17", "25", "37", "13") and ref in ("U2", "U3", "U7", "U13")) or pnum.startswith("EPAD")
            pads.append({
                "ref": ref,
                "pnum": pnum,
                "ptype": ptype,
                "x": wx,
                "y": wy,
                "w": ew,
                "h": eh,
                "lmask": lmask,
                "net": nnet,
                "is_epad": is_epad,
            })

    segs = [
        (m.group(6), float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)), m.group(7))
        for m in re.finditer(
            r'\(segment\s+\(start ([^ ]+) ([^ )]+)\)\s+\(end ([^ ]+) ([^ )]+)\)\s+'
            r'\(width ([^ )]+)\)\s+\(layer "([^"]+)"\)\s+\(net "([^"]+)"\)',
            pcb_text,
        )
    ]
    vias = [
        (float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)), m.group(5))
        for m in re.finditer(
            r'\(via\s+\(at ([^ ]+) ([^ )]+)\)\s+\(size ([^ )]+)\)\s+\(drill ([^ )]+)\).*?\(net "([^"]+)"\)',
            pcb_text,
            re.S,
        )
    ]
    return fp_pos, pads, segs, vias, cutouts


def _parse_gts_flashes(gts_text: str) -> list[tuple[float, float, float, float]]:
    """Parse RS-274X / Gerber X2 aperture flashes (C, R, O, RoundRect) from a .GTS mask file."""
    aps: dict[int, tuple[float, float]] = {}
    for m in re.finditer(r"%ADD(\d+)([A-Za-z0-9_]+),([^%*]+)\*%", gts_text):
        code, shape = int(m.group(1)), m.group(2)
        params = [float(x) for x in m.group(3).split("X")]
        if shape == "C":
            aps[code] = (params[0], params[0])
        elif shape in ("R", "O"):
            aps[code] = (params[0], params[1])
        elif shape == "RoundRect":
            rad = params[0]
            xs, ys = params[1:9:2], params[2:9:2]
            aps[code] = (2.0 * (max(abs(x) for x in xs) + rad), 2.0 * (max(abs(y) for y in ys) + rad))

    fm = re.search(r"%FSLAX(\d)(\d)Y(\d)(\d)\*%", gts_text)
    scale = 10.0 ** (-int(fm.group(2))) if fm else 1e-5
    flashes: list[tuple[float, float, float, float]] = []
    cur_ap: int | None = None
    cx = cy = 0.0
    for line in gts_text.splitlines():
        dm = re.match(r"D(\d+)\*", line)
        if dm and int(dm.group(1)) >= 10:
            cur_ap = int(dm.group(1))
            continue
        pm = re.match(r"(?:X(-?\d+))?(?:Y(-?\d+))?D03\*", line)
        if pm and cur_ap in aps:
            if pm.group(1):
                cx = int(pm.group(1)) * scale
            if pm.group(2):
                cy = int(pm.group(2)) * scale
            flashes.append((cx, cy, aps[cur_ap][0], aps[cur_ap][1]))
    return flashes


class TerminalICAuditFixesTest(unittest.TestCase):
    """Verify all OwO Terminal V3 IC-audit electrical, layout, Gerber, and DRC fixes."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.pcb_text = PCB_PATH.read_text(encoding="utf-8")
        cls.pro_data = json.loads(PRO_PATH.read_text(encoding="utf-8"))
        cls.dru_text = DRU_PATH.read_text(encoding="utf-8")
        cls.fp_pos, cls.pads, cls.segs, cls.vias, cls.cutouts = _parse_pcb_geometry(cls.pcb_text)

    def test_01_electrical_bom_schematic_and_fab_notes_updates(self) -> None:
        """Verify R49=33k, R30=33k (#303), R31=100k, C37=10uF (#303), JST leads, MSL-5a, and 240C reflow."""
        self.assertEqual(self.fp_pos["R49"][5], "33k")
        self.assertEqual(self.fp_pos["R30"][5], "33k")
        self.assertEqual(self.fp_pos["R31"][5], "100k")
        self.assertEqual(self.fp_pos["C37"][5], "10uF")

        conn_txt = CONNECTIVITY_TOML.read_text(encoding="utf-8")
        self.assertIn("terminal_audio_tps2553_rilim_33k", conn_txt)
        self.assertIn("terminal_cp2102n_vbus_divider_33k_100k", conn_txt)
        self.assertIn("terminal_display_lm27762_cp_reservoir_10u", conn_txt)

        bom_md = BOM_MD.read_text(encoding="utf-8")
        self.assertIn("AGHGH28K51", bom_md)
        self.assertIn("33.0 k", bom_md)
        self.assertIn("33.0k/100k", bom_md)
        self.assertIn("T520B157M006ATE070", bom_md)

        with BOM_CSV.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        by_ref: dict[str, dict[str, str]] = {}
        for row in rows:
            for ref in re.split(r"[\s,]+", row["Designator"].strip()):
                if ref:
                    by_ref[ref] = row
        self.assertIn("33K", by_ref["R49"]["MPN"].upper())
        self.assertIn("33K", by_ref["R30"]["MPN"].upper())
        self.assertIn("100K", by_ref["R31"]["MPN"].upper())
        self.assertIn("106", by_ref["C37"]["MPN"].upper())

        fab_txt = FAB_NOTES.read_text(encoding="utf-8")
        for token in ("MSL-5a", "24 h", "240", "9.20", "0.30 mm", "VIPPO"):
            self.assertIn(token, fab_txt, f"FAB-NOTES.txt missing '{token}'")
        with zipfile.ZipFile(GERBER_ZIP) as zf:
            zip_fab = zf.read("FAB-NOTES.txt").decode("utf-8")
        self.assertEqual(zip_fab, fab_txt)

    def test_02_strict_pcb_pro_and_dru_settings(self) -> None:
        """Verify no footprint mask bridges, >=0.30mm cutout clearance, VIP rule, and speaker netclass."""
        self.assertIn("(allow_soldermask_bridges_in_footprints no)", self.pcb_text)
        self.assertGreaterEqual(self.pro_data["board"]["design_settings"]["rules"]["min_copper_edge_clearance"], 0.3)
        net_classes = {nc["name"]: nc for nc in self.pro_data["net_settings"]["classes"]}
        self.assertIn("AUDIO_CLASS_D_SPEAKER", net_classes)
        self.assertGreaterEqual(net_classes["AUDIO_CLASS_D_SPEAKER"]["track_width"], 0.5)
        self.assertIn("PCBWay_No_Unfilled_Via_In_Pad", self.dru_text)
        self.assertIn("(constraint edge_clearance (min 0.30mm))", self.dru_text)

    def test_03_zero_unfilled_via_in_pad_on_smd_pads(self) -> None:
        """Verify every non-EPAD SMD pad clears every via (physical >= 0.05mm, hole >= 0.15mm)."""
        violations: list[str] = []
        non_epad_smd = [p for p in self.pads if p["ptype"] == "smd" and not p["is_epad"]]
        for vx, vy, vsz, vdr, vnet in self.vias:
            vr, dr = vsz / 2.0, vdr / 2.0
            for p in non_epad_smd:
                dx = max(abs(vx - p["x"]) - p["w"] / 2.0, 0.0)
                dy = max(abs(vy - p["y"]) - p["h"] / 2.0, 0.0)
                d = math.hypot(dx, dy)
                if d < vr + 0.049 or d < dr + 0.149:
                    violations.append(f"via({vx:.2f},{vy:.2f},{vnet}) vs {p['ref']}.{p['pnum']} d={d:.3f}mm")
        self.assertEqual(violations, [], f"Unfilled via-in-pad found: {violations[:5]}")

    def test_04_u1_thermal_vias_and_epad_paste_clearance(self) -> None:
        """Verify U1 uses 4 mask-covered intersection vias and U7 EPAD vias stay clear of -5V Pad 5."""
        expected_u1 = {(18.01, -19.80), (18.01, -21.20), (19.41, -19.80), (19.41, -21.20)}
        u1_vias = {
            (round(vx, 2), round(vy, 2))
            for vx, vy, _sz, _dr, vnet in self.vias
            if vnet == "GND" and 16.0 <= vx <= 22.0 and -23.0 <= vy <= -18.0
        }
        self.assertTrue(expected_u1.issubset(u1_vias), f"Missing U1 intersection vias: {expected_u1 - u1_vias}")

        u7x, u7y = self.fp_pos["U7"][2], self.fp_pos["U7"][3]
        u7_epad_vias = [
            (vx, vy)
            for vx, vy, _sz, _dr, vnet in self.vias
            if vnet == "GND" and abs(vx - u7x) < 0.8 and abs(vy - u7y) < 1.0
        ]
        self.assertEqual(len(u7_epad_vias), 2, f"Expected 2 centered U7 EPAD vias, got {u7_epad_vias}")
        u7_pad5 = next(p for p in self.pads if p["ref"] == "U7" and p["pnum"] == "5")
        for vx, vy in u7_epad_vias:
            self.assertAlmostEqual(vx, u7x, delta=0.02)
            dx = max(abs(vx - u7_pad5["x"]) - u7_pad5["w"] / 2.0, 0.0)
            dy = max(abs(vy - u7_pad5["y"]) - u7_pad5["h"] / 2.0, 0.0)
            self.assertGreaterEqual(math.hypot(dx, dy) - 0.20, 0.20)

    def test_05_zero_right_angle_or_acute_free_space_bends_and_solid_l2_gnd(self) -> None:
        """Verify 0 free-space 90-degree/acute trace bends and 0 copper traces on In1.Cu L2 GND."""
        in1_segs = [s for s in self.segs if s[0] == "In1.Cu"]
        self.assertEqual(len(in1_segs), 0, "In1.Cu L2 GND plane must remain 100% solid (0 signal traces)")

        via_pts = {(round(vx, 3), round(vy, 3)) for vx, vy, *_ in self.vias}

        by_nl: dict[tuple[str, str], list[tuple[float, float, float, float]]] = defaultdict(list)
        for lay, x1, y1, x2, y2, _w, net in self.segs:
            by_nl[(net, lay)].append((x1, y1, x2, y2))

        bad_bends: list[str] = []
        for (net, lay), ls in by_nl.items():
            pts: dict[tuple[float, float], list[tuple[float, float]]] = defaultdict(list)
            for x1, y1, x2, y2 in ls:
                if math.hypot(x2 - x1, y2 - y1) < 1e-4:
                    continue
                pts[(round(x1, 3), round(y1, 3))].append((x2 - x1, y2 - y1))
                pts[(round(x2, 3), round(y2, 3))].append((x1 - x2, y1 - y2))
            for pt, vecs in pts.items():
                if len(vecs) < 2 or pt in via_pts:
                    continue
                for i in range(len(vecs)):
                    for j in range(i + 1, len(vecs)):
                        d1, d2 = math.hypot(*vecs[i]), math.hypot(*vecs[j])
                        cos_a = max(-1.0, min(1.0, (vecs[i][0] * vecs[j][0] + vecs[i][1] * vecs[j][1]) / (d1 * d2)))
                        ang = math.degrees(math.acos(cos_a))
                        if ang < 130.0 - 1e-3:
                            bad_bends.append(f"{net} {lay} @{pt} ({ang:.1f} deg)")
        self.assertEqual(bad_bends, [], f"Found <130-deg bends: {bad_bends[:5]}")

    def test_06_audio_buck_usb_and_rf_keepout_invariants(self) -> None:
        """Verify symmetric >=0.45mm speaker traces, U4 body clearance, USB min width, and clean RF keepout."""
        for net in ("AUDIO_SPEAKER_OUTPUT_POSITIVE", "AUDIO_SPEAKER_OUTPUT_NEGATIVE"):
            net_segs = [s for s in self.segs if s[6] == net]
            self.assertTrue(net_segs, f"Missing segments for {net}")
            self.assertGreaterEqual(max(s[5] for s in net_segs), 0.45)
            self.assertEqual([v for v in self.vias if v[4] == net], [], f"{net} must stay planar on F.Cu (0 vias)")
        aud5v_segs = [s for s in self.segs if s[6] == "AUDIO_AMPLIFIER_5V"]
        self.assertTrue(aud5v_segs, "Missing segments for AUDIO_AMPLIFIER_5V")
        self.assertGreaterEqual(max(s[5] for s in aud5v_segs), 0.45)

        u4x, u4y = self.fp_pos["U4"][2], self.fp_pos["U4"][3]
        for net in ("SYSTEM_BUCK_SWITCH_NODE", "SYSTEM_BUCK_FEEDBACK_NODE"):
            for _lay, x1, y1, x2, y2, _w, n in self.segs:
                if n != net:
                    continue
                steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / 0.05))
                for k in range(steps + 1):
                    px = x1 + (x2 - x1) * k / steps
                    py = y1 + (y2 - y1) * k / steps
                    self.assertFalse(
                        u4x - 0.75 <= px <= u4x + 0.75 and u4y - 1.35 <= py <= u4y + 1.35,
                        f"{net} intrudes under U4 body at ({px:.2f}, {py:.2f})",
                    )

        for _lay, _x1, _y1, _x2, _y2, w, net in self.segs:
            if net.endswith("_D_P") or net.endswith("_D_N"):
                self.assertGreaterEqual(w, 0.15, f"USB diff net {net} below 0.15mm minimum width: {w}")

        # U1 -X RF antenna keepout [0.0..9.5, -33.5..-10.5] must be 100% copper-free across all 4 layers
        for vx, vy, _sz, _dr, vnet in self.vias:
            self.assertFalse(0.0 <= vx <= 9.5 and -33.5 <= vy <= -10.5, f"Via {vnet} in RF keepout ({vx},{vy})")
        for lay, x1, y1, x2, y2, _w, net in self.segs:
            steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / 0.10))
            for k in range(steps + 1):
                px = x1 + (x2 - x1) * k / steps
                py = y1 + (y2 - y1) * k / steps
                self.assertFalse(
                    0.0 <= px <= 9.5 and -33.5 <= py <= -10.5,
                    f"Track {net} on {lay} enters RF keepout at ({px:.2f},{py:.2f})",
                )

    def test_07_gerber_gts_mask_dams_and_exposed_fiducials(self) -> None:
        """Verify actual .GTS Gerber mask dams >= 0.127mm on U2/U3/U7/U13/J1-J3 and 9 exposed FID1..9 (#305)."""
        with zipfile.ZipFile(GERBER_ZIP) as zf:
            gts = zf.read("owo-terminal-v3-kicad10.GTS").decode("utf-8", errors="replace")
        flashes = _parse_gts_flashes(gts)

        fids = [fl for fl in flashes if 1.95 <= fl[2] <= 2.05 and 1.95 <= fl[3] <= 2.05]
        self.assertEqual(len(fids), 9, f"Expected 9 exposed 2.00mm optical fiducials in .GTS, found {len(fids)}")

        boxes = [
            ("U2", 34.0, 41.0, 32.0, 39.0, 36),
            ("U3", 23.0, 28.5, 32.5, 38.0, 24),
            ("U7", 36.8, 40.8, 23.2, 27.2, 12),
            ("U13", 58.4, 62.4, 27.6, 31.6, 16),
            ("J1", 16.5, 25.5, 39.5, 42.0, 12),
            ("J2", 44.5, 53.5, 39.5, 42.0, 12),
        ]
        for label, x0, x1, y0, y1, exp_n in boxes:
            sub = [
                fl for fl in flashes
                if x0 <= fl[0] <= x1 and y0 <= fl[1] <= y1
                and max(fl[2], fl[3]) < 1.8
                and not (abs(fl[2] - fl[3]) < 0.05 and fl[2] > 1.0)
            ]
            self.assertEqual(len(sub), exp_n, f"{label}: expected {exp_n} .GTS signal pad openings, got {len(sub)}")
            min_dam = 99.0
            for i, a in enumerate(sub):
                for b in sub[i + 1:]:
                    if abs(a[0] - b[0]) < 0.05 or abs(a[1] - b[1]) < 0.05:
                        dx = max(abs(a[0] - b[0]) - (a[2] + b[2]) / 2.0, 0.0)
                        dy = max(abs(a[1] - b[1]) - (a[3] + b[3]) / 2.0, 0.0)
                        min_dam = min(min_dam, math.hypot(dx, dy))
            self.assertGreaterEqual(min_dam, 0.127, f"{label}: .GTS solder mask dam {min_dam:.4f}mm < 0.127mm")

        j3_pads = [fl for fl in flashes if 28.0 <= fl[0] <= 42.0 and 3.5 <= fl[1] <= 6.5 and fl[2] >= 1.5]
        self.assertEqual(len(j3_pads), 5, f"J3: expected 5 pogo pad .GTS openings, got {len(j3_pads)}")
        j3_min = min(
            math.hypot(a[0] - b[0], a[1] - b[1]) - (a[2] + b[2]) / 2.0
            for i, a in enumerate(j3_pads)
            for b in j3_pads[i + 1:]
        )
        self.assertGreaterEqual(j3_min, 0.127, f"J3: .GTS mask dam {j3_min:.4f}mm < 0.127mm")

    def test_08_sk6812mini_e_cutout_copper_clearance(self) -> None:
        """Verify tracks and vias stay >= 0.30mm clear of all 6 SK6812MINI-E reverse-mount cutouts."""
        self.assertEqual(len(self.cutouts), 6)
        for vx, vy, vsz, _dr, vnet in self.vias:
            vr = vsz / 2.0
            for cx0, cy0, cx1, cy1 in self.cutouts:
                dx = max(cx0 - vx, 0.0, vx - cx1)
                dy = max(cy0 - vy, 0.0, vy - cy1)
                self.assertGreaterEqual(
                    math.hypot(dx, dy) - vr,
                    0.295,
                    f"Via {vnet} ({vx},{vy}) too close to SK6812 cutout",
                )
        for lay, x1, y1, x2, y2, w, net in self.segs:
            hr = w / 2.0
            steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / 0.10))
            for k in range(steps + 1):
                px = x1 + (x2 - x1) * k / steps
                py = y1 + (y2 - y1) * k / steps
                for cx0, cy0, cx1, cy1 in self.cutouts:
                    dx = max(cx0 - px, 0.0, px - cx1)
                    dy = max(cy0 - py, 0.0, py - cy1)
                    self.assertGreaterEqual(
                        math.hypot(dx, dy) - hr,
                        0.295,
                        f"Track {net} on {lay} ({px:.2f},{py:.2f}) too close to SK6812 cutout",
                    )

    def test_09_live_kicad_erc_and_drc_zero_dangling_vias(self) -> None:
        """When KiCad 10 CLI is installed, verify 0 ERC errors, 0 DRC errors, 0 unconnected, and 0 dangling vias."""
        kicad = _find_kicad_cli()
        if not kicad:
            self.skipTest("kicad-cli not installed in this environment")
        with tempfile.TemporaryDirectory() as tmp:
            erc_json = pathlib.Path(tmp) / "erc.json"
            drc_json = pathlib.Path(tmp) / "drc.json"
            r_erc = subprocess.run(
                [kicad, "sch", "erc", "--format", "json", "--severity-error", "--exit-code-violations", "-o", str(erc_json), str(SCH_ROOT)],
                text=True,
                capture_output=True,
            )
            self.assertEqual(r_erc.returncode, 0, f"ERC failed:\n{r_erc.stderr}\n{r_erc.stdout}")
            r_drc = subprocess.run(
                [kicad, "pcb", "drc", "--schematic-parity", "--refill-zones", "--format", "json", "--severity-all", "-o", str(drc_json), str(PCB_PATH)],
                text=True,
                capture_output=True,
            )
            self.assertEqual(r_drc.returncode, 0, f"DRC execution failed:\n{r_drc.stderr}")
            d = json.loads(drc_json.read_text(encoding="utf-8"))
            errors = [v for v in d.get("violations", []) if v.get("severity") == "error"]
            dangling_vias = [v for v in d.get("violations", []) if v.get("type") == "via_dangling"]
            dangling_tracks = [v for v in d.get("violations", []) if v.get("type") == "track_dangling"]
            parity_errors = [p for p in d.get("schematic_parity", []) if p.get("severity") == "error"]
            self.assertEqual(errors, [], f"DRC errors: {errors[:5]}")
            self.assertEqual(d.get("unconnected_items", []), [], "DRC reported unconnected items")
            self.assertEqual(parity_errors, [], f"Schematic parity errors: {parity_errors[:5]}")
            self.assertEqual(dangling_vias, [], f"Dangling vias found: {len(dangling_vias)}")
            self.assertEqual(dangling_tracks, [], f"Dangling tracks found: {len(dangling_tracks)}")

    def test_10_j5_speaker_plug_mating_courtyard_and_clearance(self) -> None:
        """Regression guard (#127): J5 footprint has mating courtyard/4.35mm height and clears all F.Cu parts."""
        mod_path = REPO_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.pretty" / "JST_SM02B_GHS_TB_RA_2PIN.kicad_mod"
        mod_text = mod_path.read_text(encoding="utf-8")
        self.assertIn("4.35 mm mated H", mod_text)
        self.assertNotIn("4.25 mm mated H", mod_text)

        crtyd_ys = [
            float(y)
            for m in re.finditer(
                r'\(fp_line\s+\(start [^ ]+ ([^ )]+)\)\s+\(end [^ ]+ ([^ )]+)\).*?\(layer "F\.CrtYd"\)',
                mod_text,
                re.S,
            )
            for y in (m.group(1), m.group(2))
        ]
        self.assertTrue(crtyd_ys, "JST_SM02B_GHS_TB_RA_2PIN.kicad_mod missing F.CrtYd lines")
        self.assertGreaterEqual(max(crtyd_ys), 8.50, f"J5 mating courtyard max Y_local={max(crtyd_ys):.2f} < 8.50 mm")

        # Verify J5 mating plug + wire-exit envelope (X_local in [-2.40, 2.40], Y_local in [2.70, 8.80])
        # stays inside board [0..70, -48..0] and clear of every other F.Cu footprint's courtyard.
        _fp_name, flayer, jx, jy, jrot, _val = self.fp_pos["J5"]
        self.assertEqual(flayer, "F.Cu")
        env_corners = [
            (jx + dx, jy + dy)
            for lx in (-2.40, 2.40)
            for ly in (2.70, 8.80)
            for dx, dy in (_rot_pt(lx, ly, jrot),)
        ]
        ex0, ex1 = min(p[0] for p in env_corners), max(p[0] for p in env_corners)
        ey0, ey1 = min(p[1] for p in env_corners), max(p[1] for p in env_corners)
        self.assertGreaterEqual(ex0, 0.0, f"J5 mating envelope X_min={ex0:.2f} outside board")
        self.assertLessEqual(ex1, 70.0, f"J5 mating envelope X_max={ex1:.2f} outside board")
        self.assertGreaterEqual(ey0, -48.0, f"J5 mating envelope Y_min={ey0:.2f} outside board")
        self.assertLessEqual(ey1, 0.0, f"J5 mating envelope Y_max={ey1:.2f} outside board")

        collisions: list[str] = []
        for fm in re.finditer(r'\t\(footprint "OwO-Custom-Parts:([^"]+)"(.*?)\n\t\)', self.pcb_text, re.S):
            body = fm.group(2)
            ref_m = re.search(r'\(property "Reference" "([^"]+)"', body)
            am = re.search(r'\n\t\t\(at ([^ ]+) ([^ )]+)(?: ([^ )]+))?\)', body)
            lm = re.search(r'\n\t\t\(layer "([^"]+)"\)', body)
            if not (ref_m and am and lm) or lm.group(1) != "F.Cu":
                continue
            ref = ref_m.group(1)
            if ref == "J5":
                continue
            fx, fy, frot = float(am.group(1)), float(am.group(2)), float(am.group(3) or 0.0)
            cpts = [
                (fx + dx, fy + dy)
                for cm in re.finditer(
                    r'\(fp_line\s+\(start ([^ ]+) ([^ )]+)\)\s+\(end ([^ ]+) ([^ )]+)\).*?\(layer "F\.CrtYd"\)',
                    body,
                    re.S,
                )
                for lx, ly in ((float(cm.group(1)), float(cm.group(2))), (float(cm.group(3)), float(cm.group(4))))
                for dx, dy in (_rot_pt(lx, ly, frot),)
            ]
            if not cpts:
                continue
            bx0, bx1 = min(p[0] for p in cpts), max(p[0] for p in cpts)
            by0, by1 = min(p[1] for p in cpts), max(p[1] for p in cpts)
            if not (bx1 <= ex0 or bx0 >= ex1 or by1 <= ey0 or by0 >= ey1):
                collisions.append(f"{ref}@({fx:.2f},{fy:.2f})")
        self.assertEqual(collisions, [], f"J5 mating envelope collides with F.Cu components: {collisions}")

        # Verify CPL.csv matches PCB placement for J5 and its neighboring components.
        with CPL_CSV.open(encoding="utf-8") as fh:
            cpl_by_ref = {row["Designator"].strip(): row for row in csv.DictReader(fh)}
        for ref in ("J5", "C21", "C22", "R13", "R20", "R56"):
            self.assertIn(ref, cpl_by_ref)
            _, _, px, py, prot, _ = self.fp_pos[ref]
            cx = float(cpl_by_ref[ref]["Mid X"].replace("mm", "").strip())
            cy = float(cpl_by_ref[ref]["Mid Y"].replace("mm", "").strip())
            crot = float(cpl_by_ref[ref]["Rotation"].strip()) % 360.0
            self.assertAlmostEqual(cx, px, delta=0.02, msg=f"{ref} CPL Mid X mismatch")
            self.assertAlmostEqual(cy, -py, delta=0.02, msg=f"{ref} CPL Mid Y mismatch")
            self.assertAlmostEqual(crot, prot % 360.0, delta=0.1, msg=f"{ref} CPL Rotation mismatch")

    def test_11_j4_amoled_fpc_orientation_keepout_and_mipi_gnd(self) -> None:
        """Regression guard (#128): FH35C footprint descr/keepout, J4 +90 deg orientation, clear 6mm corridor, MIPI GND."""
        mod_path = REPO_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.pretty" / "HIROSE_FH35C_45PIN_0P3MM_STAGGERED.kicad_mod"
        mod_text = mod_path.read_text(encoding="utf-8")
        # 1. Footprint descr matches actual KiCad Y-down pad coordinates (odd=-1.400, even=+1.475, tabs=-1.125)
        self.assertIn("Odd row (-Y FRONT/FPC-entry): 0.30x0.80 @ Y=-1.400", mod_text)
        self.assertIn("Even row (+Y REAR/actuator): 0.30x0.65 @ Y=+1.475", mod_text)
        self.assertIn("Hold-down tabs 46/47: 0.40x0.95 @ (±7.30, -1.125)", mod_text)
        self.assertIn("FPC_ENTRY_SIDE_(-Y_ODD_1..45)", mod_text)
        self.assertIn("FPC_STIFFENER_6MM_KEEPOUT", mod_text)
        crtyd_ys = [
            float(y)
            for m in re.finditer(
                r'\(fp_line\s+\(start [^ ]+ ([^ )]+)\)\s+\(end [^ ]+ ([^ )]+)\).*?\(layer "F\.CrtYd"\)',
                mod_text,
                re.S,
            )
            for y in (m.group(1), m.group(2))
        ]
        self.assertLessEqual(min(crtyd_ys), -7.675, f"J4 FPC insertion courtyard min Y_local={min(crtyd_ys):.2f} > -7.675 mm")

        # 2. J4 rotated 270 deg (-90 deg, mouth facing +X toward #198 AMOLED FPC slot, k <-> 46-k mirrored):
        #    Panel Pin 1 (physical pad 45) at larger y_k (FRONT/-Y_w), Panel Pin 45 (physical pad 1) at smaller y_k (REAR/+Y_w).
        _fp_name, flayer, jx, jy, jrot, _val = self.fp_pos["J4"]
        self.assertEqual(flayer, "F.Cu")
        self.assertAlmostEqual(jrot % 360.0, 270.0, delta=0.1)
        j4_pad1 = next(p for p in self.pads if p["ref"] == "J4" and p["pnum"] == "1")
        j4_pad45 = next(p for p in self.pads if p["ref"] == "J4" and p["pnum"] == "45")
        self.assertGreater(j4_pad45["y"], j4_pad1["y"], "J4 Panel Pin 1 (pad 45) must be at larger y_k (FRONT/-Y_w) than Panel Pin 45 (pad 1)")
        self.assertIn("PANEL PIN 1", self.pcb_text, "J4 silkscreen must mark PANEL PIN 1 (PAD 45) at -Y_w front end")

        # 3. Zero F.Cu components inside the 13.8 mm wide x >= 6.0 mm deep FPC insertion & stiffener corridor
        env_corners = [
            (jx + dx, jy + dy)
            for lx in (-6.90, 6.90)
            for ly in (-7.675, -1.675)
            for dx, dy in (_rot_pt(lx, ly, jrot),)
        ]
        ex0, ex1 = min(p[0] for p in env_corners), max(p[0] for p in env_corners)
        ey0, ey1 = min(p[1] for p in env_corners), max(p[1] for p in env_corners)
        collisions: list[str] = []
        for fm in re.finditer(r'\t\(footprint "OwO-Custom-Parts:([^"]+)"(.*?)\n\t\)', self.pcb_text, re.S):
            body = fm.group(2)
            ref_m = re.search(r'\(property "Reference" "([^"]+)"', body)
            am = re.search(r'\n\t\t\(at ([^ ]+) ([^ )]+)(?: ([^ )]+))?\)', body)
            lm = re.search(r'\n\t\t\(layer "([^"]+)"\)', body)
            if not (ref_m and am and lm) or lm.group(1) != "F.Cu" or ref_m.group(1) == "J4":
                continue
            ref = ref_m.group(1)
            fx, fy, frot = float(am.group(1)), float(am.group(2)), float(am.group(3) or 0.0)
            cpts = [
                (fx + dx, fy + dy)
                for cm in re.finditer(
                    r'\(fp_line\s+\(start ([^ ]+) ([^ )]+)\)\s+\(end ([^ ]+) ([^ )]+)\).*?\(layer "F\.CrtYd"\)',
                    body,
                    re.S,
                )
                for lx, ly in ((float(cm.group(1)), float(cm.group(2))), (float(cm.group(3)), float(cm.group(4))))
                for dx, dy in (_rot_pt(lx, ly, frot),)
            ]
            if not cpts:
                continue
            bx0, bx1 = min(p[0] for p in cpts), max(p[0] for p in cpts)
            by0, by1 = min(p[1] for p in cpts), max(p[1] for p in cpts)
            if not (bx1 <= ex0 or bx0 >= ex1 or by1 <= ey0 or by0 >= ey1):
                collisions.append(f"{ref}@({fx:.2f},{fy:.2f})")
        self.assertEqual(collisions, [], f"J4 FPC insertion corridor collides with F.Cu components: {collisions}")

        # 4. Mirrored unused MIPI pins (panel 35,36,39,40 -> J4 pads 11,10,7,6) tied to GND in PCB and schematic
        for pin in ("11", "10", "7", "6"):
            pad = next(p for p in self.pads if p["ref"] == "J4" and p["pnum"] == pin)
            self.assertEqual(pad["net"], "GND", f"J4 mirrored MIPI pad {pin} must be tied to GND per RM690B0 §4.3")

        # 5. CPL.csv matches PCB placement for J4 and relocated passives (including R33-R39)
        with CPL_CSV.open(encoding="utf-8") as fh:
            cpl_by_ref = {row["Designator"].strip(): row for row in csv.DictReader(fh)}
        for ref in ("J4", "R8", "R10", "R11", "R14", "R15", "R24", "R25", "R33", "R34", "R35", "R36", "R37", "R38", "R39", "R43", "R44", "R45", "R46", "R47"):
            self.assertIn(ref, cpl_by_ref)
            _, _, px, py, prot, _ = self.fp_pos[ref]
            cx = float(cpl_by_ref[ref]["Mid X"].replace("mm", "").strip())
            cy = float(cpl_by_ref[ref]["Mid Y"].replace("mm", "").strip())
            crot = float(cpl_by_ref[ref]["Rotation"].strip()) % 360.0
            self.assertAlmostEqual(cx, px, delta=0.02, msg=f"{ref} CPL Mid X mismatch")
            self.assertAlmostEqual(cy, -py, delta=0.02, msg=f"{ref} CPL Mid Y mismatch")
            self.assertAlmostEqual(crot, prot % 360.0, delta=0.1, msg=f"{ref} CPL Rotation mismatch")

    def test_12_terminal_pcb_usb_si_vbus_epad_paste_and_qfn_mask_dams(self) -> None:
        """Regression guard (#129): USB 2.0 HS skew/layer, VBUS width/vias, QFN EPAD via-to-paste, Matte Black mask dams."""
        # 1 & 2. USB 2.0 HS differential pairs: zero In2.Cu segments, F.Cu primary, intra-pair skew <= 1.25 mm.
        segs_by_net: dict[str, list[tuple[float, float, float, float, float, str]]] = defaultdict(list)
        for m in re.finditer(
            r'\(segment\s+\(start ([^ ]+) ([^ )]+)\)\s+\(end ([^ ]+) ([^ )]+)\)\s+'
            r'\(width ([^ )]+)\)\s+\(layer "([^"]+)"\)\s+\(net "([^"]*)"\)',
            self.pcb_text,
        ):
            segs_by_net[m.group(7)].append((
                float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)),
                float(m.group(5)), m.group(6),
            ))

        vias_by_net: dict[str, list[tuple[float, float, float, float]]] = defaultdict(list)
        all_vias: list[tuple[float, float, float, float, str]] = []
        for m in re.finditer(
            r'\(via\s+\(at ([^ ]+) ([^ )]+)\)\s+\(size ([^ )]+)\)\s+\(drill ([^ )]+)\)\s+'
            r'\(layers "[^"]+" "[^"]+"\)(.*?)\n\t\)',
            self.pcb_text,
            re.S,
        ):
            nm = re.search(r'\(net "([^"]*)"\)', m.group(5))
            nnet = nm.group(1) if nm else ""
            v = (float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)))
            vias_by_net[nnet].append(v)
            all_vias.append((*v, nnet))

        def _net_len(net_name: str, layer: str | None = None) -> float:
            return sum(
                math.hypot(x2 - x1, y2 - y1)
                for x1, y1, x2, y2, _w, lyr in segs_by_net[net_name]
                if layer is None or lyr == layer
            )

        usb_subpairs = [
            ("USB_UPSTREAM_HOST_CONNECTOR_D_N", "USB_UPSTREAM_HOST_CONNECTOR_D_P"),
            ("USB_UPSTREAM_HUB_D_N", "USB_UPSTREAM_HUB_D_P"),
            ("USB_DOWNSTREAM_PORT1_CONNECTOR_D_N", "USB_DOWNSTREAM_PORT1_CONNECTOR_D_P"),
            ("USB_DOWNSTREAM_PORT1_HUB_D_N", "USB_DOWNSTREAM_PORT1_HUB_D_P"),
            ("USB_PORT2_ESP32_NATIVE_D_N", "USB_PORT2_ESP32_NATIVE_D_P"),
            ("USB_PORT3_CP2102N_BRIDGE_D_N", "USB_PORT3_CP2102N_BRIDGE_D_P"),
            ("USB_PORT4_POGO_HUB_D_N", "USB_PORT4_POGO_HUB_D_P"),
            ("POGO_DOCK_CONNECTOR_D_N", "POGO_DOCK_CONNECTOR_D_P"),
        ]
        for dn, dp in usb_subpairs:
            for n in (dn, dp):
                in2_len = _net_len(n, "In2.Cu")
                self.assertEqual(in2_len, 0.0, f"{n} has {in2_len:.2f} mm routed on In2.Cu power plane")
                in1_len = _net_len(n, "In1.Cu")
                self.assertEqual(in1_len, 0.0, f"{n} has {in1_len:.2f} mm routed on In1.Cu GND plane")
            skew = abs(_net_len(dn) - _net_len(dp))
            self.assertLessEqual(skew, 1.25, f"USB pair {dn}/{dp} skew {skew:.3f} mm > 1.25 mm")

        # #305: Upstream & Port 1 Hub pairs route strictly on outer layers (F.Cu over unbroken In1.Cu GND,
        # and any B.Cu bridge strictly within unbroken In2.Cu SYSTEM_3V3 Y in [-39.5, -10.0]).
        for dn, dp in (
            ("USB_UPSTREAM_HUB_D_N", "USB_UPSTREAM_HUB_D_P"),
            ("USB_DOWNSTREAM_PORT1_HUB_D_N", "USB_DOWNSTREAM_PORT1_HUB_D_P"),
        ):
            for n in (dn, dp):
                total = _net_len(n)
                fcu = _net_len(n, "F.Cu")
                self.assertGreater(total, 0.0, f"{n} has zero routed length")
                self.assertGreaterEqual(fcu / total, 0.25, f"{n} outer-layer F.Cu ratio {fcu/total:.2f} < 0.25")
                for x1, y1, x2, y2, _w, lyr in segs_by_net[n]:
                    if lyr == "B.Cu":
                        self.assertGreaterEqual(min(y1, y2), -39.50, f"{n} B.Cu crosses In2.Cu plane split at Y=-39.5")
                        self.assertLessEqual(max(y1, y2), -10.00, f"{n} B.Cu leaves In2.Cu SYSTEM_3V3 plane")
        hs_nets = (
            "USB_UPSTREAM_HUB_D_N", "USB_UPSTREAM_HUB_D_P",
            "USB_DOWNSTREAM_PORT1_HUB_D_N", "USB_DOWNSTREAM_PORT1_HUB_D_P",
            "USB_PORT2_ESP32_NATIVE_D_N", "USB_PORT2_ESP32_NATIVE_D_P",
            "USB_PORT4_POGO_HUB_D_N", "USB_PORT4_POGO_HUB_D_P",
        )
        hs_fcu = sum(_net_len(n, "F.Cu") for n in hs_nets)
        hs_tot = sum(_net_len(n) for n in hs_nets)
        self.assertGreaterEqual(hs_fcu / hs_tot, 0.50, f"Aggregate 480 Mbps USB HS F.Cu ratio {hs_fcu/hs_tot:.2f} < 0.50")

        # Verify In2.Cu SYSTEM_3V3 reference plane under Port 1 Hub USB is unbroken (no In2.Cu strap jumper).
        self.assertEqual(
            _net_len("USB_HUB_STRAP_CONFIG_SELECT_0", "In2.Cu"),
            0.0,
            "USB_HUB_STRAP_CONFIG_SELECT_0 must not slice In2.Cu reference plane under Port 1 USB",
        )

        # End-to-end combined channel skew (connector + hub) <= 1.25 mm
        for label, dn_nets, dp_nets in (
            (
                "Upstream",
                ("USB_UPSTREAM_HOST_CONNECTOR_D_N", "USB_UPSTREAM_HUB_D_N"),
                ("USB_UPSTREAM_HOST_CONNECTOR_D_P", "USB_UPSTREAM_HUB_D_P"),
            ),
            (
                "Port1",
                ("USB_DOWNSTREAM_PORT1_CONNECTOR_D_N", "USB_DOWNSTREAM_PORT1_HUB_D_N"),
                ("USB_DOWNSTREAM_PORT1_CONNECTOR_D_P", "USB_DOWNSTREAM_PORT1_HUB_D_P"),
            ),
            (
                "Port4",
                ("POGO_DOCK_CONNECTOR_D_N", "USB_PORT4_POGO_HUB_D_N"),
                ("POGO_DOCK_CONNECTOR_D_P", "USB_PORT4_POGO_HUB_D_P"),
            ),
        ):
            ln = sum(_net_len(n) for n in dn_nets)
            lp = sum(_net_len(n) for n in dp_nets)
            self.assertLessEqual(abs(ln - lp), 1.25, f"{label} end-to-end USB skew {abs(ln - lp):.3f} mm > 1.25 mm")

        # 3. VBUS power integrity: J1 entry >= 0.80 mm + >= 4x 0.30 mm drill vias; USB_PORT1_5V_VBUS >= 0.50 mm outer / >= 0.80 mm In2.Cu.
        j1_vbus_pads = [(p["x"], p["y"]) for p in self.pads if p["ref"] == "J1" and p["net"] == "USB_HOST_5V_VBUS"]
        self.assertEqual(len(j1_vbus_pads), 2)
        for px, py in j1_vbus_pads:
            attached = [
                w
                for x1, y1, x2, y2, w, lyr in segs_by_net["USB_HOST_5V_VBUS"]
                if lyr == "F.Cu" and (math.hypot(x1 - px, y1 - py) <= 0.60 or math.hypot(x2 - px, y2 - py) <= 0.60)
            ]
            self.assertTrue(attached, f"No F.Cu USB_HOST_5V_VBUS trace attached to J1 pad ({px:.2f},{py:.2f})")
            self.assertGreaterEqual(
                min(attached),
                0.80 - 1e-6,
                f"J1 VBUS entry trace at ({px:.2f},{py:.2f}) is {min(attached):.3f} mm < 0.80 mm",
            )
        j1_vbus_vias = [
            v for v in vias_by_net["USB_HOST_5V_VBUS"]
            if 16.5 <= v[0] <= 25.5 and -43.0 <= v[1] <= -38.0 and v[3] >= 0.30 - 1e-6
        ]
        self.assertGreaterEqual(len(j1_vbus_vias), 4, f"J1 VBUS needs >=4x 0.30 mm drill vias, found {len(j1_vbus_vias)}")

        for x1, y1, x2, y2, w, lyr in segs_by_net["USB_PORT1_5V_VBUS"]:
            self.assertNotEqual(lyr, "In2.Cu", "USB_PORT1_5V_VBUS must not route on 0.5 oz In2.Cu plane")
            if lyr in ("F.Cu", "B.Cu"):
                # Power trunk (U5.6, J2, U11, C21-C23, R20 at X >= 45.70) must be >= 0.50 mm;
                # R21.1 (32.50, -27.70) is an 89 uA 56k CC2 pull-up sense branch strictly west of C23.1 (X < 45.70).
                if min(x1, x2) >= 45.70 - 1e-3:
                    self.assertGreaterEqual(w, 0.50 - 1e-6, f"USB_PORT1_5V_VBUS power trunk {lyr} width {w:.3f} mm < 0.50 mm")
                else:
                    self.assertGreaterEqual(w, 0.14 - 1e-6, f"USB_PORT1_5V_VBUS R21 sense branch {lyr} width {w:.3f} mm < 0.14 mm")
        p1_vbus_big_vias = [v for v in vias_by_net["USB_PORT1_5V_VBUS"] if v[3] >= 0.30 - 1e-6]
        self.assertGreaterEqual(len(p1_vbus_big_vias), 2, f"USB_PORT1_5V_VBUS needs >=2x 0.30 mm drill vias, found {len(p1_vbus_big_vias)}")

        # 4. QFN/WSON EPAD thermal via-to-F.Paste clearance >= 0.15 mm (NO-VIPPO safe) on U2, U3, U7, U13.
        def _pt_to_poly_dist(px: float, py: float, poly: list[tuple[float, float]]) -> float:
            # Ray-casting inside check
            inside = False
            n = len(poly)
            for i in range(n):
                ax, ay = poly[i]
                bx, by = poly[(i + 1) % n]
                if ((ay > py) != (by > py)) and (px < (bx - ax) * (py - ay) / (by - ay) + ax):
                    inside = not inside
            min_d = float("inf")
            for i in range(n):
                ax, ay = poly[i]
                bx, by = poly[(i + 1) % n]
                vx, vy = bx - ax, by - ay
                l2 = vx * vx + vy * vy
                t = 0.0 if l2 == 0.0 else max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / l2))
                min_d = min(min_d, math.hypot(px - (ax + t * vx), py - (ay + t * vy)))
            return -min_d if inside else min_d

        # U2/U3/U7 use offset EPAD thermal vias outside F.Paste; U13 Pad 17 fans out outside the 1.1x1.1 mm EPAD (#196)
        for ref_target, epad_pnum in (("U2", "37"), ("U3", "25"), ("U7", "13")):
            fm = next(
                m for m in re.finditer(r'\t\(footprint "OwO-Custom-Parts:([^"]+)"(.*?)\n\t\)', self.pcb_text, re.S)
                if re.search(rf'\(property "Reference" "{ref_target}"', m.group(2))
            )
            body = fm.group(2)
            am = re.search(r'\n\t\t\(at ([^ ]+) ([^ )]+)(?: ([^ )]+))?\)', body)
            fx, fy, frot = float(am.group(1)), float(am.group(2)), float(am.group(3) or 0.0)
            epad = next(p for p in self.pads if p["ref"] == ref_target and p["pnum"] == epad_pnum)
            pastes: list[list[tuple[float, float]]] = []
            for pm in re.finditer(r'\(fp_poly\s+\(pts(.*?)\)\s+\(stroke.*?\(layer "F\.Paste"\)', body, re.S):
                pts = [(float(x), float(y)) for x, y in re.findall(r'\(xy ([^ ]+) ([^ )]+)\)', pm.group(1))]
                if pts:
                    pastes.append([(fx + _rot_pt(x, y, frot)[0], fy + _rot_pt(x, y, frot)[1]) for x, y in pts])
            self.assertTrue(pastes, f"{ref_target} missing F.Paste polygons")
            evias = [
                v for v in all_vias
                if abs(v[0] - epad["x"]) <= epad["w"] / 2.0 + 0.1 and abs(v[1] - epad["y"]) <= epad["h"] / 2.0 + 0.1
            ]
            self.assertTrue(evias, f"{ref_target} EPAD has no thermal vias")
            for vx, vy, _vsz, vdr, _vnet in evias:
                clr = min(_pt_to_poly_dist(vx, vy, poly) for poly in pastes) - vdr / 2.0
                self.assertGreaterEqual(
                    clr,
                    0.15 - 1e-4,
                    f"{ref_target} EPAD via@({vx:.2f},{vy:.2f}) drill-to-F.Paste clearance {clr:.4f} mm < 0.15 mm",
                )

        # 5. Matte Black LPI conservative rectangular corner & inter-pad mask dam >= 0.127 mm on U2, U3, U7, U13
        #    in BOTH OwO-Custom-Parts.pretty/*.kicad_mod AND embedded footprints in OwO-Terminal-S1-Audio-V3.kicad_pcb.
        def _min_rect_mask_dam(fp_block: str) -> tuple[float, tuple[str, str]]:
            boxes: list[tuple[str, float, float, float, float]] = []
            for pm in re.finditer(
                r'\(pad "([^"]*)" smd \w+\s+\(at ([^ ]+) ([^ )]+)(?: ([^ )]+))?\)\s+\(size ([^ ]+) ([^ )]+)\)(.*?)\n\t+\)',
                fp_block,
                re.S,
            ):
                pnum, px, py, prot, pw, ph, prest = pm.groups()
                if "F.Mask" not in prest:
                    continue
                mm = re.search(r'\(solder_mask_margin ([^ )]+)\)', prest)
                margin = float(mm.group(1)) if mm else 0.0
                px_f, py_f, pw_f, ph_f = float(px), float(py), float(pw), float(ph)
                if round(float(prot or 0.0)) % 180 == 90:
                    pw_f, ph_f = ph_f, pw_f
                boxes.append((pnum, px_f - pw_f / 2 - margin, py_f - ph_f / 2 - margin, px_f + pw_f / 2 + margin, py_f + ph_f / 2 + margin))
            min_dam = float("inf")
            worst = ("", "")
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    b1, b2 = boxes[i], boxes[j]
                    dx = max(b1[1] - b2[3], b2[1] - b1[3], 0.0)
                    dy = max(b1[2] - b2[4], b2[2] - b1[4], 0.0)
                    d = math.hypot(dx, dy)
                    if d < min_dam:
                        min_dam = d
                        worst = (b1[0], b2[0])
            return min_dam, worst

        pretty_dir = REPO_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.pretty"
        for fp_stem in (
            "QFN36_6X6MM_0P50MM_EPAD3P7",
            "QFN24_4X4MM_0P50MM_EPAD2P55",
            "WSON12_DSS0012B_2X3MM_EPAD",
            "TQFN16_3X3MM_0P50MM_EPAD1P1",
        ):
            lib_dam, lib_worst = _min_rect_mask_dam((pretty_dir / f"{fp_stem}.kicad_mod").read_text(encoding="utf-8"))
            self.assertGreaterEqual(
                lib_dam,
                0.127 - 1e-4,
                f"{fp_stem}.kicad_mod rectangular F.Mask dam {lib_dam:.4f} mm < 0.127 mm (pads {lib_worst[0]}-{lib_worst[1]})",
            )
            emb_m = re.search(rf'\t\(footprint "OwO-Custom-Parts:{re.escape(fp_stem)}"(.*?)\n\t\)', self.pcb_text, re.S)
            self.assertIsNotNone(emb_m, f"Missing embedded {fp_stem} in PCB")
            emb_dam, emb_worst = _min_rect_mask_dam(emb_m.group(1))
            self.assertGreaterEqual(
                emb_dam,
                0.127 - 1e-4,
                f"Embedded {fp_stem} in PCB rectangular F.Mask dam {emb_dam:.4f} mm < 0.127 mm (pads {emb_worst[0]}-{emb_worst[1]})",
            )

    def test_13_issue_193_evt_power_integrity_and_cc_adc_sensing(self) -> None:
        """Regression guard (#193): Port-1 150uF polymer + R19=33k, audio 150uF polymer, C2<=2.5mm from U4, CC1/CC2 ADC."""
        # 1. C21 & C46 upgraded to EIA 3528-21 150 uF 10 V polymer tantalum (0% DC-bias derating at 5 V)
        for ref in ("C21", "C46"):
            fp_name, flayer, _x, _y, _rot, val = self.fp_pos[ref]
            self.assertEqual(fp_name, "SMD_3528_21_TANTALUM_B", f"{ref} must use SMD_3528_21_TANTALUM_B")
            self.assertEqual(flayer, "F.Cu")
            self.assertEqual(val, "150uF")

        # 2. Port 1 TPS2553DBVR (U5) current-limit resistor R19 = 33k (I_OSmin = 716 mA >= 550 mA)
        self.assertEqual(self.fp_pos["R19"][5], "33k")

        # 3. C2 (4.7 uF) relocated directly adjacent to U4 (<= 2.50 mm center-to-center) and C35/C49 removed
        _, _, u4x, u4y, _, _ = self.fp_pos["U4"]
        _, _, c2x, c2y, _, c2val = self.fp_pos["C2"]
        self.assertEqual(c2val, "4.7uF")
        dist_u4_c2 = math.hypot(c2x - u4x, c2y - u4y)
        self.assertLessEqual(dist_u4_c2, 2.50, f"C2 center-to-center distance to U4 is {dist_u4_c2:.2f} mm > 2.50 mm")
        self.assertNotIn("C35", self.fp_pos, "Redundant C35 must be removed to keep unswitched VBUS <= 9.00 uF nom")
        self.assertNotIn("C49", self.fp_pos, "Redundant C49 must be removed to keep unswitched VBUS <= 9.00 uF nom")

        # 4. Upstream USB-C host CC1/CC2 ADC1 sensing series resistors R57 & R58 (10k) placed on F.Cu
        for ref in ("R57", "R58"):
            self.assertIn(ref, self.fp_pos, f"Missing CC ADC sensing resistor {ref}")
            self.assertEqual(self.fp_pos[ref][0], "SMD_0603_METRIC_1608")
            self.assertEqual(self.fp_pos[ref][5], "10k")

    def test_14_issue_199_qspi_si_r33_r39_placement_and_vddio_notes(self) -> None:
        """Regression guard (#199): Zero QSPI/RESX In2.Cu segments, F.Cu QSPI <= 2.0 mm skew, R33-R39 near U1, VDDIO notes."""
        segs_by_net: dict[str, list[tuple[float, float, float, float, str]]] = defaultdict(list)
        for m in re.finditer(
            r'\(segment\s+\(start ([^ ]+) ([^ )]+)\)\s+\(end ([^ ]+) ([^ )]+)\)\s+'
            r'\(width [^ )]+\)\s+\(layer "([^"]+)"\)\s+\(net "([^"]*)"\)',
            self.pcb_text,
        ):
            segs_by_net[m.group(6)].append((
                float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)), m.group(5),
            ))

        def _net_len(net: str) -> float:
            return sum(math.hypot(x2 - x1, y2 - y1) for x1, y1, x2, y2, _ in segs_by_net.get(net, []))

        qspi_pairs = [
            ("R33", "DISPLAY_QSPI_CHIP_SELECT_N", "DISPLAY_QSPI_CHIP_SELECT_FPC_N"),
            ("R34", "DISPLAY_QSPI_CLOCK", "DISPLAY_QSPI_CLOCK_FPC"),
            ("R35", "DISPLAY_QSPI_DATA0", "DISPLAY_QSPI_DATA0_FPC"),
            ("R36", "DISPLAY_QSPI_DATA1", "DISPLAY_QSPI_DATA1_FPC"),
            ("R37", "DISPLAY_QSPI_DATA2", "DISPLAY_QSPI_DATA2_FPC"),
            ("R38", "DISPLAY_QSPI_DATA3", "DISPLAY_QSPI_DATA3_FPC"),
        ]
        # 1. Zero In2.Cu segments on any DISPLAY_QSPI_* or DISPLAY_RESET_* net, and QSPI strictly on F.Cu
        for _, src_net, fpc_net in qspi_pairs:
            for net in (src_net, fpc_net):
                layers = {layer for *_, layer in segs_by_net.get(net, [])}
                self.assertNotIn("In2.Cu", layers, f"{net} must not route on In2.Cu split power plane")
                self.assertEqual(layers, {"F.Cu"}, f"{net} must route strictly on F.Cu over unbroken L2 GND (got {layers})")
        for reset_net in ("DISPLAY_RESET_ACTIVE_LOW_N", "DISPLAY_RESET_FPC_DAMPED_N"):
            layers = {layer for *_, layer in segs_by_net.get(reset_net, [])}
            self.assertNotIn("In2.Cu", layers, f"{reset_net} must not route on In2.Cu split power plane")

        # 2. R33-R38 trace distance to U1 < 6.0 mm (strictly before midpoint) and R39 near U1.12
        for ref, src_net, fpc_net in qspi_pairs:
            src_len = _net_len(src_net)
            fpc_len = _net_len(fpc_net)
            self.assertLess(src_len, 6.0, f"{ref} ({src_net}) trace to U1 is {src_len:.2f} mm >= 6.0 mm")
            self.assertLess(src_len, fpc_len, f"{ref} ({src_net}) must sit before midpoint ({src_len:.2f} vs {fpc_len:.2f} mm)")
        u1_p12 = next(p for p in self.pads if p["ref"] == "U1" and p["pnum"] == "12")
        _, _, r39x, r39y, _, _ = self.fp_pos["R39"]
        self.assertLessEqual(
            math.hypot(r39x - u1_p12["x"], r39y - u1_p12["y"]),
            6.0,
            f"R39 must sit within 6.0 mm of U1.12 ({u1_p12['x']:.2f},{u1_p12['y']:.2f}), got ({r39x:.2f},{r39y:.2f})",
        )
        reset_src_len = _net_len("DISPLAY_RESET_ACTIVE_LOW_N")
        reset_fpc_len = _net_len("DISPLAY_RESET_FPC_DAMPED_N")
        self.assertLess(reset_src_len, 7.5, f"R39 source trace {reset_src_len:.2f} mm >= 7.5 mm")
        self.assertLess(reset_src_len, reset_fpc_len, "R39 must sit strictly before DISPLAY_RESET midpoint")

        # 3. Total QSPI CLK/D0-D3 length skew <= 2.0 mm
        clk_data_lens = {
            src_net: _net_len(src_net) + _net_len(fpc_net)
            for ref, src_net, fpc_net in qspi_pairs
            if ref != "R33"
        }
        skew = max(clk_data_lens.values()) - min(clk_data_lens.values())
        self.assertLessEqual(skew, 2.0, f"QSPI CLK/D0-D3 total length skew {skew:.2f} mm > 2.0 mm: {clk_data_lens}")

        # 4. Sheet3-Display.kicad_sch documents k<->46-k mirror + VDDIO 3.30 V headroom & boot sequencing
        sch3 = (TERM_DIR / "OwO-Terminal-S1-Audio-V3-Sheet3-Display.kicad_sch").read_text(encoding="utf-8")
        self.assertIn("46 - k", sch3, "Sheet3 must document FH35C k <-> 46 - k mirror rationale")
        self.assertIn("VDDIO", sch3, "Sheet3 must document VDDIO 3.30 V headroom")
        self.assertIn("DISPLAY_VDD_POWER_ENABLE", sch3, "Sheet3 must document DISPLAY_VDD_POWER_ENABLE boot sequence")
        self.assertIn("DISPLAY_EL_BIPOLAR_ENABLE", sch3, "Sheet3 must document DISPLAY_EL_BIPOLAR_ENABLE boot sequence")

    def test_14_issue192_pogo_pinout_reorder_tvs_esd_and_chassis_gnd(self) -> None:
        """#192: J3 safety pinout (1=5V, 2=GND, 3=D-, 4=D+, 5=ID), D7 SMF5.0A VBUS TVS, D8 PESD5V0S1BA Pin-5 ESD, H4 PTH GND."""
        j3_pads = {p["pnum"]: p["net"] for p in self.pads if p["ref"] == "J3" and p["pnum"]}
        self.assertEqual(
            j3_pads,
            {
                "1": "POGO_DOCK_PORT4_5V_VBUS",
                "2": "GND",
                "3": "POGO_DOCK_CONNECTOR_D_N",
                "4": "POGO_DOCK_CONNECTOR_D_P",
                "5": "POGO_DOCK_ID_PIN5_RAW",
            },
            "J3 must enforce #192 safety pinout (GND separating 5V from D-/D+)",
        )
        # D7 SMF5.0A on USB_HOST_5V_VBUS -> GND adjacent to J1
        d7_pads = {p["pnum"]: p["net"] for p in self.pads if p["ref"] == "D7"}
        self.assertEqual(d7_pads, {"1": "USB_HOST_5V_VBUS", "2": "GND"})
        _, _, d7x, d7y, _, _ = self.fp_pos["D7"]
        _, _, j1x, j1y, _, _ = self.fp_pos["J1"]
        self.assertLessEqual(math.hypot(d7x - j1x, d7y - j1y), 8.0, "D7 SMF5.0A must sit adjacent to J1")
        # D8 PESD5V0S1BA on POGO_DOCK_ID_PIN5_RAW -> GND adjacent to J3.5
        d8_pads = {p["pnum"]: p["net"] for p in self.pads if p["ref"] == "D8"}
        self.assertEqual(d8_pads, {"1": "POGO_DOCK_ID_PIN5_RAW", "2": "GND"})
        _, _, d8x, d8y, _, _ = self.fp_pos["D8"]
        j3_p5 = next(p for p in self.pads if p["ref"] == "J3" and p["pnum"] == "5")
        self.assertLessEqual(math.hypot(d8x - j3_p5["x"], d8y - j3_p5["y"]), 5.0, "D8 PESD5V0S1BA must sit adjacent to J3.5")
        # H4 converted to single-point PTH GND chassis boss
        h4_pads = [p for p in self.pads if p["ref"] == "H4" and p["pnum"] == "1"]
        self.assertEqual(len(h4_pads), 1, "H4 must be a single-point PTH GND chassis mounting hole")
        self.assertEqual(h4_pads[0]["net"], "GND")

    def test_15_issue305_usb_hs_detours_fiducials_and_zero_warnings(self) -> None:
        """Issue #305: R8/C10 <5mm U2.26, R9 <=4mm F.Cu, FID8/FID9 local J4 fiducials, D7 edge, 4.6 Gerbers, 0 ERC/DRC warnings."""
        # 1. R8/C10 within < 5.0 mm of U2.26 (USB2514B RESET_N)
        u2_26 = next(p for p in self.pads if p["ref"] == "U2" and p["pnum"] == "26")
        for ref in ("R8", "C10"):
            _, _, rx, ry, _, _ = self.fp_pos[ref]
            dist = math.hypot(rx - u2_26["x"], ry - u2_26["y"])
            self.assertLess(dist, 5.0, f"{ref} is {dist:.2f} mm from U2.26 (must be < 5.0 mm per #305)")

        # 2. R9 (USB_HUB_RBIAS_NODE) <= 4.0 mm total on F.Cu, >= 0.15 mm width, 0 vias
        rbias_segs = [s for s in self.segs if s[6] == "USB_HUB_RBIAS_NODE"]
        self.assertTrue(rbias_segs, "Missing USB_HUB_RBIAS_NODE segments")
        rbias_len = sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in rbias_segs)
        self.assertLessEqual(rbias_len, 4.0, f"USB_HUB_RBIAS_NODE length {rbias_len:.2f} mm > 4.0 mm")
        self.assertTrue(all(s[0] == "F.Cu" for s in rbias_segs), "USB_HUB_RBIAS_NODE must stay strictly on F.Cu")
        self.assertGreaterEqual(min(s[5] for s in rbias_segs), 0.15 - 1e-6, "USB_HUB_RBIAS_NODE width < 0.15 mm")
        self.assertEqual([v for v in self.vias if v[4] == "USB_HUB_RBIAS_NODE"], [], "USB_HUB_RBIAS_NODE must have 0 vias")

        # 3. FID8 & FID9 diagonal local fiducials for J4 (0.30 mm FH35C)
        self.assertIn("FID8", self.fp_pos, "Missing J4 local fiducial FID8")
        self.assertIn("FID9", self.fp_pos, "Missing J4 local fiducial FID9")
        _, _, f8x, f8y, _, _ = self.fp_pos["FID8"]
        _, _, f9x, f9y, _, _ = self.fp_pos["FID9"]
        _, _, j4x, j4y, _, _ = self.fp_pos["J4"]
        # Opposite quadrants around J4 center
        self.assertLess(f8x, j4x)
        self.assertGreater(f8y, j4y)
        self.assertGreater(f9x, j4x)
        self.assertLess(f9y, j4y)

        # 4. D7 pad bottom edge >= 1.00 mm inward from -Y = -48.0 mm board edge
        d7_pads = [p for p in self.pads if p["ref"] == "D7"]
        self.assertEqual(len(d7_pads), 2)
        min_edge_y = min(p["y"] - p["h"] / 2.0 for p in d7_pads)
        self.assertGreaterEqual(min_edge_y - (-48.0), 1.0 - 1e-3, f"D7 pad edge {min_edge_y:.2f} is < 1.0 mm from -Y=-48.0")

        # 5. FAB-NOTES.txt mandates selective/manual THT touch-up on GCT USB4105-GF-A PIH shield slots
        term_dir = pathlib.Path(__file__).resolve().parent
        fab_txt = (term_dir / "pcbway-kicad10" / "01-pcb-pcba" / "FAB-NOTES.txt").read_text(encoding="utf-8")
        self.assertIn("PIH", fab_txt)
        self.assertIn("selective", fab_txt.lower())

        # 6. .kicad_jobset locks Gerber precision 4.6 and exported .GTL uses %FSLAX46Y46*%
        jobset = json.loads((term_dir / "OwO-Terminal-S1-Audio-V3.kicad_jobset").read_text(encoding="utf-8"))
        gerb_job = next(j for j in jobset["jobs"] if j["id"] == "pcbway_gerbers")
        self.assertEqual(gerb_job["settings"].get("precision"), 6, "pcbway_gerbers jobset must lock precision=6 (4.6)")
        with zipfile.ZipFile(term_dir / "pcbway-kicad10" / "01-pcb-pcba" / "owo-terminal-v3-kicad10-gerbers.zip") as zf:
            gtl = zf.read("owo-terminal-v3-kicad10.GTL").decode("utf-8", errors="ignore")
            self.assertIn("%FSLAX46Y46*%", gtl, "Exported .GTL must use 4.6 Gerber coordinate precision")


if __name__ == "__main__":
    unittest.main()
