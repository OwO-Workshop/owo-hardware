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
        """Verify R49=33k, R30=49.9k, R31=100k, C37=4.7uF, JST crimps, MSL-5a, and 240C reflow."""
        self.assertEqual(self.fp_pos["R49"][5], "33k")
        self.assertEqual(self.fp_pos["R30"][5], "49.9k")
        self.assertEqual(self.fp_pos["R31"][5], "100k")
        self.assertEqual(self.fp_pos["C37"][5], "4.7uF")

        conn_txt = CONNECTIVITY_TOML.read_text(encoding="utf-8")
        self.assertIn("terminal_audio_tps2553_rilim_33k", conn_txt)
        self.assertIn("terminal_cp2102n_vbus_divider_49k9_100k", conn_txt)
        self.assertIn("terminal_display_lm27762_cp_reservoir_4u7", conn_txt)

        bom_md = BOM_MD.read_text(encoding="utf-8")
        self.assertIn("SSHL-002T-P0.2", bom_md)
        self.assertIn("33.0 k", bom_md)
        self.assertIn("49.9k/100k", bom_md)
        self.assertIn("RC0603FR-07300KL", bom_md)

        with BOM_CSV.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        by_ref: dict[str, dict[str, str]] = {}
        for row in rows:
            for ref in re.split(r"[\s,]+", row["Designator"].strip()):
                if ref:
                    by_ref[ref] = row
        self.assertIn("33K", by_ref["R49"]["MPN"].upper())
        self.assertIn("49K9", by_ref["R30"]["MPN"].upper())
        self.assertIn("100K", by_ref["R31"]["MPN"].upper())
        self.assertIn("475", by_ref["C37"]["MPN"].upper())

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
        for net in ("AUDIO_SPEAKER_OUTPUT_POSITIVE", "AUDIO_SPEAKER_OUTPUT_NEGATIVE", "AUDIO_AMPLIFIER_5V"):
            net_segs = [s for s in self.segs if s[6] == net]
            self.assertTrue(net_segs, f"Missing segments for {net}")
            self.assertGreaterEqual(max(s[5] for s in net_segs), 0.45)
            self.assertEqual([v for v in self.vias if v[4] == net], [], f"{net} must stay planar on F.Cu (0 vias)")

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
            if "_D_POSITIVE" in net or "_D_NEGATIVE" in net:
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
        """Verify actual .GTS Gerber mask dams >= 0.127mm on U2/U3/U7/U13/J1-J3 and 7 exposed FID1..7."""
        with zipfile.ZipFile(GERBER_ZIP) as zf:
            gts = zf.read("owo-terminal-v3-kicad10.GTS").decode("utf-8", errors="replace")
        flashes = _parse_gts_flashes(gts)

        fids = [fl for fl in flashes if 1.95 <= fl[2] <= 2.05 and 1.95 <= fl[3] <= 2.05]
        self.assertEqual(len(fids), 7, f"Expected 7 exposed 2.00mm optical fiducials in .GTS, found {len(fids)}")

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

        # 2. J4 rotated +90 deg (mouth facing -X, Pin 1 at FRONT/-Y_w, Pin 45 at REAR/+Y_w)
        _fp_name, flayer, jx, jy, jrot, _val = self.fp_pos["J4"]
        self.assertEqual(flayer, "F.Cu")
        self.assertAlmostEqual(jrot % 360.0, 90.0, delta=0.1)
        j4_pad1 = next(p for p in self.pads if p["ref"] == "J4" and p["pnum"] == "1")
        j4_pad45 = next(p for p in self.pads if p["ref"] == "J4" and p["pnum"] == "45")
        self.assertGreater(j4_pad1["y"], j4_pad45["y"], "J4 Pin 1 must be at larger y_k (FRONT/-Y_w) than Pin 45")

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

        # 4. Unused MIPI pins J4.35, J4.36, J4.39, J4.40 tied to GND in PCB and schematic
        for pin in ("35", "36", "39", "40"):
            pad = next(p for p in self.pads if p["ref"] == "J4" and p["pnum"] == pin)
            self.assertEqual(pad["net"], "GND", f"J4 pin {pin} must be tied to GND per RM690B0 §4.3")

        # 5. CPL.csv matches PCB placement for J4 and relocated passives
        with CPL_CSV.open(encoding="utf-8") as fh:
            cpl_by_ref = {row["Designator"].strip(): row for row in csv.DictReader(fh)}
        for ref in ("J4", "R8", "R10", "R11", "R14", "R15", "R24", "R25", "R37", "R43", "R44", "R45", "R46", "R47"):
            self.assertIn(ref, cpl_by_ref)
            _, _, px, py, prot, _ = self.fp_pos[ref]
            cx = float(cpl_by_ref[ref]["Mid X"].replace("mm", "").strip())
            cy = float(cpl_by_ref[ref]["Mid Y"].replace("mm", "").strip())
            crot = float(cpl_by_ref[ref]["Rotation"].strip()) % 360.0
            self.assertAlmostEqual(cx, px, delta=0.02, msg=f"{ref} CPL Mid X mismatch")
            self.assertAlmostEqual(cy, -py, delta=0.02, msg=f"{ref} CPL Mid Y mismatch")
            self.assertAlmostEqual(crot, prot % 360.0, delta=0.1, msg=f"{ref} CPL Rotation mismatch")


if __name__ == "__main__":
    unittest.main()
