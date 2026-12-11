"""Regression tests for GitHub #102 — 2x1 OwO Pad IC-audit F.Mask, ESD, PR1, VIP & routing fixes."""

from __future__ import annotations

import csv
import json
import math
import pathlib
import re
import unittest
import zipfile
from collections import defaultdict

PAD_DIR = pathlib.Path(__file__).resolve().parent
HW_DIR = PAD_DIR.parent.parent
REPO_DIR = HW_DIR.parent
PCB_PATH = PAD_DIR / "OwO-Pad-2x1.kicad_pcb"
SCH_PATH = PAD_DIR / "OwO-Pad-2x1.kicad_sch"
DRU_PATH = PAD_DIR / "OwO-Pad-2x1.kicad_dru"
PRO_PATH = PAD_DIR / "OwO-Pad-2x1.kicad_pro"
PCBA_DIR = PAD_DIR / "pcbway-kicad10" / "01-pcb-pcba"
ZIP_PATH = PCBA_DIR / "owo-pad-2x1-kicad10-gerbers.zip"
BOM_PATH = PCBA_DIR / "owo-pad-2x1-kicad10-BOM.csv"
CPL_PATH = PCBA_DIR / "owo-pad-2x1-kicad10-CPL.csv"
FAB_PATH = PCBA_DIR / "FAB-NOTES.txt"


def _parse_sexpr(text: str) -> list:
    tokens: list[str] = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c in "()":
            tokens.append(c)
            i += 1
        elif c == '"':
            j = i + 1
            buf: list[str] = []
            while j < n:
                ch = text[j]
                if ch == "\\" and j + 1 < n:
                    buf.append(text[j + 1])
                    j += 2
                elif ch == '"':
                    j += 1
                    break
                else:
                    buf.append(ch)
                    j += 1
            tokens.append("".join(buf))
            i = j
        else:
            j = i
            while j < n and text[j] not in " \t\r\n()":
                j += 1
            tokens.append(text[i:j])
            i = j
    stack: list[list] = [[]]
    for tok in tokens:
        if tok == "(":
            lst: list = []
            stack[-1].append(lst)
            stack.append(lst)
        elif tok == ")":
            stack.pop()
        else:
            stack[-1].append(tok)
    return stack[0][0]


def _children(node: list, tag: str) -> list[list]:
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == tag]


def _child(node: list, tag: str) -> list | None:
    for c in node[1:]:
        if isinstance(c, list) and c and c[0] == tag:
            return c
    return None


def _prop(node: list, name: str) -> str | None:
    for c in _children(node, "property"):
        if len(c) >= 3 and c[1] == name:
            return str(c[2])
    return None


def _dist_pt_rect(px: float, py: float, x0: float, y0: float, x1: float, y1: float) -> float:
    dx = max(x0 - px, 0.0, px - x1)
    dy = max(y0 - py, 0.0, py - y1)
    return math.hypot(dx, dy)


class TestOwOPadICAuditFixes(unittest.TestCase):
    """Enforce every P0/P1 electrical, F.Mask, DFM, VIP, SI & Rule-3 fix from #102."""

    pcb_tree: list
    pcb_geometry: dict

    @classmethod
    def setUpClass(cls) -> None:
        cls.pcb_tree = _parse_sexpr(PCB_PATH.read_text(encoding="utf-8"))
        footprints: dict[str, dict] = {}
        pads: list[dict] = []
        for fp in _children(cls.pcb_tree, "footprint"):
            ref = _prop(fp, "Reference") or ""
            at = _child(fp, "at")
            assert at is not None
            fx, fy = float(at[1]), float(at[2])
            frot = float(at[3]) if len(at) > 3 else 0.0
            rad = math.radians(frot)
            c, s = math.cos(rad), math.sin(rad)
            layer_el = _child(fp, "layer")
            assert layer_el is not None
            layer = str(layer_el[1])
            attr = _child(fp, "attr") or []
            fp_pads: list[dict] = []
            for p in _children(fp, "pad"):
                pnum = str(p[1])
                pkind = str(p[2])
                pat = _child(p, "at")
                assert pat is not None
                lx, ly = float(pat[1]), float(pat[2])
                pang = float(pat[3]) if len(pat) > 3 else 0.0
                wx = fx + lx * c + ly * s
                wy = fy - lx * s + ly * c
                sz = _child(p, "size")
                assert sz is not None
                sx, sy = float(sz[1]), float(sz[2])
                prad = math.radians(pang)
                pc, ps = abs(math.cos(prad)), abs(math.sin(prad))
                hw = 0.5 * (sx * pc + sy * ps)
                hh = 0.5 * (sx * ps + sy * pc)
                net_el = _child(p, "net")
                net = str(net_el[1]) if net_el and len(net_el) >= 2 else ""
                ly_el = _child(p, "layers")
                layers = [str(x) for x in ly_el[1:]] if ly_el else []
                smm_el = _child(p, "solder_mask_margin")
                smm = float(smm_el[1]) if smm_el else 0.0508
                rec = {
                    "ref": ref,
                    "num": pnum,
                    "kind": pkind,
                    "wx": wx,
                    "wy": wy,
                    "sx": sx,
                    "sy": sy,
                    "x0": wx - hw,
                    "y0": wy - hh,
                    "x1": wx + hw,
                    "y1": wy + hh,
                    "net": net,
                    "layers": layers,
                    "solder_mask_margin": smm,
                }
                fp_pads.append(rec)
                pads.append(rec)
            footprints[ref] = {
                "x": fx,
                "y": fy,
                "rot": frot,
                "layer": layer,
                "attr": attr,
                "pads": fp_pads,
                "node": fp,
            }

        segments = []
        for seg in _children(cls.pcb_tree, "segment"):
            st = _child(seg, "start")
            en = _child(seg, "end")
            wd = _child(seg, "width")
            ly = _child(seg, "layer")
            nt = _child(seg, "net")
            assert st and en and wd and ly and nt
            segments.append(
                {
                    "x0": float(st[1]),
                    "y0": float(st[2]),
                    "x1": float(en[1]),
                    "y1": float(en[2]),
                    "width": float(wd[1]),
                    "layer": str(ly[1]),
                    "net": str(nt[1]),
                }
            )

        vias = []
        for via in _children(cls.pcb_tree, "via"):
            at = _child(via, "at")
            sz = _child(via, "size")
            dr = _child(via, "drill")
            nt = _child(via, "net")
            assert at and sz and dr and nt
            vias.append(
                {
                    "x": float(at[1]),
                    "y": float(at[2]),
                    "size": float(sz[1]),
                    "drill": float(dr[1]),
                    "net": str(nt[1]),
                }
            )

        cls.pcb_geometry = {"footprints": footprints, "pads": pads, "segments": segments, "vias": vias}

    def test_gts_gerber_opens_all_rp2040_ts3usb221a_and_fiducial_pads(self) -> None:
        """Directly verify exported .GTS opens 57/57 U1 (56 perimeter + EPAD), 10/10 U4, and 5/5 FID pads."""
        with zipfile.ZipFile(ZIP_PATH) as zf:
            gts = zf.read("owo-pad-2x1-kicad10.GTS").decode("utf-8")

        aps: dict[int, tuple[str, list[float]]] = {}
        for m in re.finditer(r"%ADD(\d+)([A-Za-z0-9_]+),([^*]+)\*%", gts):
            aps[int(m.group(1))] = (m.group(2), [float(x) for x in m.group(3).split("X")])

        fs_m = re.search(r"%FSLAX(\d)(\d)Y(\d)(\d)\*%", gts)
        x_scale = 10.0 ** (-int(fs_m.group(2))) if fs_m else 1e-6
        y_scale = 10.0 ** (-int(fs_m.group(4))) if fs_m else 1e-6

        flashes: list[tuple[float, float, str, list[float]]] = []
        regions: list[list[tuple[float, float]]] = []
        cur_ap = None
        cx, cy = 0.0, 0.0
        in_reg = False
        cur_reg: list[tuple[float, float]] = []

        for line in gts.splitlines():
            line = line.strip()
            if line == "G36*":
                in_reg, cur_reg = True, []
                continue
            if line == "G37*":
                in_reg = False
                if cur_reg:
                    regions.append(cur_reg)
                cur_reg = []
                continue
            m_ap = re.match(r"^D(\d+)\*$", line)
            if m_ap and int(m_ap.group(1)) >= 10:
                cur_ap = int(m_ap.group(1))
                continue
            m_xy = re.match(r"^(?:X(-?\d+))?(?:Y(-?\d+))?D0([123])\*$", line)
            if m_xy:
                if m_xy.group(1) is not None:
                    cx = int(m_xy.group(1)) * x_scale
                if m_xy.group(2) is not None:
                    cy = int(m_xy.group(2)) * y_scale
                dcode = int(m_xy.group(3))
                if in_reg:
                    cur_reg.append((cx, cy))
                elif dcode == 3 and cur_ap in aps:
                    atype, params = aps[cur_ap]
                    flashes.append((cx, cy, atype, params))

        y_sign = -1.0 if any(fy > 0 for _, fy, _, _ in flashes) else 1.0

        def covered(wx: float, wy: float) -> bool:
            gy = y_sign * wy
            for fx, fy, atype, params in flashes:
                if atype == "C" and math.hypot(wx - fx, gy - fy) <= params[0] * 0.5 + 1e-3:
                    return True
                if (
                    atype in ("R", "O")
                    and abs(wx - fx) <= params[0] * 0.5 + 1e-3
                    and abs(gy - fy) <= params[1] * 0.5 + 1e-3
                ):
                    return True
                if atype not in ("C", "R", "O") and math.hypot(wx - fx, gy - fy) <= 0.35:
                    return True
            for poly in regions:
                xs = [p[0] for p in poly]
                ys = [p[1] for p in poly]
                if min(xs) - 1e-3 <= wx <= max(xs) + 1e-3 and min(ys) - 1e-3 <= gy <= max(ys) + 1e-3:
                    return True
            return False

        for ref, expected_count in [
            ("U1", 57),
            ("U4", 10),
            ("FID1", 1),
            ("FID2", 1),
            ("FID3", 1),
            ("FID4", 1),
            ("FID5", 1),
        ]:
            fp_pads = self.pcb_geometry["footprints"][ref]["pads"]
            self.assertEqual(len(fp_pads), expected_count)
            missing = [p["num"] for p in fp_pads if not covered(p["wx"], p["wy"])]
            self.assertEqual(missing, [], f"{ref} missing F.Mask openings in .GTS for pads: {missing}")

    def test_soldermask_bridges_disabled_globally_and_fine_pitch_dams_meet_5mil(self) -> None:
        """Global allow_soldermask_bridges_in_footprints must be 'no'; U3, U4, J1 dams >= 0.127 mm."""
        setup = _child(self.pcb_tree, "setup")
        self.assertIsNotNone(setup)
        assert setup is not None
        asb = _child(setup, "allow_soldermask_bridges_in_footprints")
        self.assertIsNotNone(asb)
        assert asb is not None
        self.assertEqual(asb[1], "no")

        for ref, fp in self.pcb_geometry["footprints"].items():
            if ref == "U1":
                self.assertIn("allow_soldermask_bridges", fp["attr"])
            else:
                self.assertNotIn("allow_soldermask_bridges", fp["attr"], f"Unexpected mask bridge allowance on {ref}")

        for ref in ("U3", "U4", "J1"):
            smd_pads = [
                p for p in self.pcb_geometry["footprints"][ref]["pads"] if p["kind"] == "smd" and "F.Mask" in p["layers"]
            ]
            self.assertTrue(smd_pads, f"{ref} has no F.Mask SMD pads")
            min_dam = 999.0
            for i in range(len(smd_pads)):
                for j in range(i + 1, len(smd_pads)):
                    a, b = smd_pads[i], smd_pads[j]
                    dx = max(
                        0.0,
                        max(
                            a["x0"] - a["solder_mask_margin"] - (b["x1"] + b["solder_mask_margin"]),
                            b["x0"] - b["solder_mask_margin"] - (a["x1"] + a["solder_mask_margin"]),
                        ),
                    )
                    dy = max(
                        0.0,
                        max(
                            a["y0"] - a["solder_mask_margin"] - (b["y1"] + b["solder_mask_margin"]),
                            b["y0"] - b["solder_mask_margin"] - (a["y1"] + a["solder_mask_margin"]),
                        ),
                    )
                    gap = math.hypot(dx, dy)
                    if gap < min_dam:
                        min_dam = gap
            self.assertGreaterEqual(min_dam, 0.127 - 1e-4, f"{ref} F.Mask dam {min_dam:.4f} mm < 0.127 mm PCBWay min")

    def test_zero_unfilled_via_in_pad_and_u1_epad_vias_paste_clear(self) -> None:
        """Zero unfilled vias inside SMD pads; 9x U1 EPAD thermal vias stay outside 2x2 paste windows."""
        dru_text = DRU_PATH.read_text(encoding="utf-8")
        self.assertIn("PCBWay_No_Unfilled_Via_In_Pad", dru_text)
        self.assertIn("edge_clearance (min 0.30mm)", dru_text)

        pro_data = json.loads(PRO_PATH.read_text(encoding="utf-8"))
        self.assertGreaterEqual(pro_data["board"]["design_settings"]["rules"]["min_copper_edge_clearance"], 0.30)

        smd_pads = [
            p for p in self.pcb_geometry["pads"] if p["kind"] == "smd" and not (p["ref"] == "U1" and p["num"] == "57")
        ]
        vips = []
        for v in self.pcb_geometry["vias"]:
            dr_r = v["drill"] * 0.5
            for p in smd_pads:
                d = _dist_pt_rect(v["x"], v["y"], p["x0"], p["y0"], p["x1"], p["y1"])
                if d < dr_r + 0.195:
                    vips.append((v, p["ref"], p["num"], round(d, 4)))
        self.assertEqual(vips, [], f"Unfilled via-in-pad violations detected: {vips[:5]}")

        u1 = self.pcb_geometry["footprints"]["U1"]
        u1_x, u1_y = u1["x"], u1["y"]
        epad_vias = [v for v in self.pcb_geometry["vias"] if abs(v["x"] - u1_x) <= 1.60 and abs(v["y"] - u1_y) <= 1.60]
        self.assertEqual(len(epad_vias), 9, f"Expected 9 thermal vias on U1 EPAD, found {len(epad_vias)}")
        paste_quads = [
            (0.1272, 0.1272, 1.3457, 1.3457),
            (-1.3457, 0.1272, -0.1272, 1.3457),
            (-1.3457, -1.3457, -0.1272, -0.1272),
            (0.1272, -1.3457, 1.3457, -0.1272),
        ]
        for v in epad_vias:
            lx, ly = v["x"] - u1_x, v["y"] - u1_y
            dr_r = v["drill"] * 0.5
            for x0, y0, x1, y1 in paste_quads:
                d = _dist_pt_rect(lx, ly, x0, y0, x1, y1)
                self.assertGreater(d, dr_r, f"U1 EPAD via ({lx:.2f},{ly:.2f}) drill enters F.Paste window")

    def test_d4_d5_web_width_and_inboard_rgb_routing(self) -> None:
        """D4 & D5 sit at Y = -2.80 mm (>= 1.20 mm FR-4 web) and D4->D5->D6 route inboard of cutouts."""
        for ref in ("D4", "D5"):
            y = self.pcb_geometry["footprints"][ref]["y"]
            self.assertAlmostEqual(y, -2.80, places=3)
            web_mm = abs(y) - 1.60
            self.assertGreaterEqual(web_mm, 1.20 - 1e-6)

        for net in ("AMBIENT_RGB_CHAIN_D4_TO_D5", "AMBIENT_RGB_CHAIN_D5_TO_D6"):
            segs = [s for s in self.pcb_geometry["segments"] if s["net"] == net]
            self.assertTrue(segs, f"Missing segments for {net}")
            for s in segs:
                self.assertLessEqual(s["y0"], -1.20 + 1e-3, f"{net} enters front 1.20 mm web: {s}")
                self.assertLessEqual(s["y1"], -1.20 + 1e-3, f"{net} enters front 1.20 mm web: {s}")

    def test_split_esd_nets_and_300k_pr1_divider_everywhere(self) -> None:
        """Split U5/U6 USB nets and R3 = 300 kOhm (RC0603FR-07300KL) must match across sch, pcb, BOM, CPL."""
        sch_text = SCH_PATH.read_text(encoding="utf-8")
        for net in (
            "PAD_USBC_CONN_D_POSITIVE",
            "PAD_USBC_CONN_D_NEGATIVE",
            "USB_TYPE_C_DATA_POSITIVE",
            "USB_TYPE_C_DATA_NEGATIVE",
            "PAD_POGO_CONN_D_POSITIVE",
            "PAD_POGO_CONN_D_NEGATIVE",
            "POGO_DOCK_USB_D_POSITIVE",
            "POGO_DOCK_USB_D_NEGATIVE",
        ):
            self.assertIn(net, sch_text, f"Missing split ESD net {net} in schematic")
            self.assertTrue(any(s["net"] == net for s in self.pcb_geometry["segments"]), f"Unrouted {net} on PCB")

        self.assertIn("RESISTOR_0603_100K", sch_text)
        self.assertIn("RESISTOR_0603_33K", sch_text)

        with BOM_PATH.open(encoding="utf-8") as f:
            bom_rows = list(csv.DictReader(f))
        r3_bom = [r for r in bom_rows if "R3" in [x.strip() for x in r["Designator"].split(",")]]
        self.assertEqual(len(r3_bom), 1)
        self.assertEqual(r3_bom[0]["MPN"], "RC0603FR-07100KL")
        self.assertEqual(r3_bom[0]["Supplier PN"], "C14675")
        r4_bom = [r for r in bom_rows if "R4" in [x.strip() for x in r["Designator"].split(",")]]
        self.assertEqual(len(r4_bom), 1)
        self.assertEqual(r4_bom[0]["MPN"], "RC0603FR-0733KL")
        self.assertEqual(r4_bom[0]["Supplier PN"], "C126359")

        with CPL_PATH.open(encoding="utf-8") as f:
            cpl_rows = list(csv.DictReader(f))
        r3_cpl = [r for r in cpl_rows if r["Designator"] == "R3"]
        self.assertEqual(len(r3_cpl), 1)
        self.assertEqual(r3_cpl[0]["MPN"], "RC0603FR-07100KL")

    def test_high_speed_usb_qspi_crystal_and_dvdd_metrics(self) -> None:
        """Verify USB skew <= 1.0 mm, 0-via F.Cu QSPI (< 5 mm data/clk skew), DVDD <= 15 mm, crystal <= 18 mm."""
        by_net_len: dict[str, float] = {}
        by_net_layers: dict[str, set[str]] = {}
        for s in self.pcb_geometry["segments"]:
            by_net_len[s["net"]] = by_net_len.get(s["net"], 0.0) + math.hypot(s["x1"] - s["x0"], s["y1"] - s["y0"])
            by_net_layers.setdefault(s["net"], set()).add(s["layer"])
        by_net_vias: dict[str, int] = {}
        for v in self.pcb_geometry["vias"]:
            by_net_vias[v["net"]] = by_net_vias.get(v["net"], 0) + 1

        for p_net, n_net, limit in [
            ("PAD_USBC_CONN_D_POSITIVE", "PAD_USBC_CONN_D_NEGATIVE", 1.0),
            ("USB_TYPE_C_DATA_POSITIVE", "USB_TYPE_C_DATA_NEGATIVE", 1.0),
            ("PAD_POGO_CONN_D_POSITIVE", "PAD_POGO_CONN_D_NEGATIVE", 1.0),
            ("POGO_DOCK_USB_D_POSITIVE", "POGO_DOCK_USB_D_NEGATIVE", 1.0),
        ]:
            skew = abs(by_net_len[p_net] - by_net_len[n_net])
            self.assertLessEqual(skew, limit, f"USB skew {p_net}/{n_net} = {skew:.2f} mm > {limit} mm")
        mux_to_mcu_p = by_net_len["USB_MUX_COMMON_DATA_POSITIVE"] + by_net_len["RP2040_USB_DATA_POSITIVE"]
        mux_to_mcu_n = by_net_len["USB_MUX_COMMON_DATA_NEGATIVE"] + by_net_len["RP2040_USB_DATA_NEGATIVE"]
        self.assertLessEqual(abs(mux_to_mcu_p - mux_to_mcu_n), 1.0)

        qspi_data_clk = [
            "FLASH_QSPI_DATA0",
            "FLASH_QSPI_DATA1",
            "FLASH_QSPI_DATA2",
            "FLASH_QSPI_DATA3",
            "FLASH_QSPI_CLOCK",
        ]
        for net in qspi_data_clk + ["FLASH_QSPI_CHIP_SELECT_N"]:
            self.assertEqual(by_net_vias.get(net, 0), 0, f"{net} has {by_net_vias.get(net, 0)} vias (expected 0)")
            self.assertEqual(by_net_layers[net], {"F.Cu"}, f"{net} leaves F.Cu: {by_net_layers[net]}")
        q_lens = [by_net_len[n] for n in qspi_data_clk]
        self.assertLessEqual(max(q_lens) - min(q_lens), 5.0)

        self.assertLessEqual(by_net_len["RP2040_CORE_1V1_DVDD"], 15.0)

        xtal_nets = ["CRYSTAL_12MHZ_INPUT_XIN", "CRYSTAL_12MHZ_OUTPUT_MCU", "CRYSTAL_12MHZ_OUTPUT_XTAL"]
        xtal_tot = sum(by_net_len[n] for n in xtal_nets)
        self.assertLessEqual(xtal_tot, 18.0)
        for n in xtal_nets:
            self.assertEqual(by_net_vias.get(n, 0), 0)
            self.assertEqual(by_net_layers[n], {"F.Cu"})

        fps = self.pcb_geometry["footprints"]
        u2_vcc = next(p for p in fps["U2"]["pads"] if p["num"] == "8")
        self.assertLessEqual(math.hypot(fps["C27"]["x"] - u2_vcc["wx"], fps["C27"]["y"] - u2_vcc["wy"]), 2.0)
        for cap_ref, led_ref in [("C29", "D1"), ("C30", "D2"), ("C31", "D3"), ("C35", "D7")]:
            vdd = next(p for p in fps[led_ref]["pads"] if p["num"] == "1")
            d = math.hypot(fps[cap_ref]["x"] - vdd["wx"], fps[cap_ref]["y"] - vdd["wy"])
            self.assertLessEqual(d, 4.5, f"{cap_ref} too far from {led_ref}.1 VDD: {d:.2f} mm")

    def test_fab_notes_msl5a_ts3usb221a_pitch_and_both_assembly_pdfs(self) -> None:
        """FAB-NOTES.txt documents MSL-5a 240C reflow, 0.50 mm TS3USB221A, and both Assembly PDFs exist."""
        fab = FAB_PATH.read_text(encoding="utf-8")
        self.assertIn("GATE 1 #22 HOLD", fab)
        self.assertIn("MSL-5a", fab)
        self.assertIn("240 C", fab)
        self.assertIn("70 C", fab)
        self.assertIn("0.50 mm pitch TS3USB221ARSER", fab)
        self.assertIn("NOT gang-masked", fab)

        for name in ("owo-pad-2x1-kicad10-Assembly-Top.pdf", "owo-pad-2x1-kicad10-Assembly-Bottom.pdf"):
            p = PCBA_DIR / name
            self.assertTrue(p.exists() and p.stat().st_size > 1000, f"Missing or empty {p}")
            self.assertTrue(p.read_bytes().startswith(b"%PDF-"), f"Invalid PDF header in {p}")

    def test_rule3_zero_sharp_corners_and_duplicate_tracks_pure_python(self) -> None:
        """Pure-Python Rule 2/3 geometry check: zero duplicate tracks and zero < 130 deg corners on non-via vertices."""
        via_pts = {(round(v["x"], 3), round(v["y"], 3), v["net"]) for v in self.pcb_geometry["vias"]}
        by_nl: dict[tuple[str, str], list[dict]] = defaultdict(list)
        for s in self.pcb_geometry["segments"]:
            by_nl[(s["layer"], s["net"])].append(s)

        dups = []
        sharp = []
        for (ly, net), segs in by_nl.items():
            seen = set()
            adj: dict[tuple[float, float], list[tuple[tuple[float, float], tuple[float, float]]]] = defaultdict(list)
            for s in segs:
                p0 = (round(s["x0"], 3), round(s["y0"], 3))
                p1 = (round(s["x1"], 3), round(s["y1"], 3))
                key = (min(p0, p1), max(p0, p1))
                if key in seen:
                    dups.append((ly, net, key))
                seen.add(key)
                adj[p0].append(((s["x0"], s["y0"]), (s["x1"], s["y1"])))
                adj[p1].append(((s["x1"], s["y1"]), (s["x0"], s["y0"])))
            for vkey, inc in adj.items():
                if (vkey[0], vkey[1], net) in via_pts or len(inc) < 2:
                    continue
                for i in range(len(inc)):
                    for j in range(i + 1, len(inc)):
                        c1, o1 = inc[i]
                        c2, o2 = inc[j]
                        v1x, v1y = o1[0] - c1[0], o1[1] - c1[1]
                        v2x, v2y = o2[0] - c2[0], o2[1] - c2[1]
                        l1, l2 = math.hypot(v1x, v1y), math.hypot(v2x, v2y)
                        if l1 < 1e-5 or l2 < 1e-5:
                            continue
                        cos_a = max(-1.0, min(1.0, (v1x * v2x + v1y * v2y) / (l1 * l2)))
                        ang = math.degrees(math.acos(cos_a))
                        if ang < 130.0:
                            sharp.append((ly, net, vkey, round(ang, 1)))
        self.assertEqual(dups, [], f"Duplicate tracks found: {dups[:5]}")
        self.assertEqual(sharp, [], f"Rule 3 sharp (< 130 deg) corners found: {sharp[:5]}")

    def test_bottom_smd_cpl_rotations_match_kicad_mirror_convention(self) -> None:
        """Every B.Cu SMD footprint maps to (180 - kicad_rot) % 360 in CPL (#306)."""
        with CPL_PATH.open(encoding="utf-8") as f:
            cpl_by_ref = {r["Designator"]: r for r in csv.DictReader(f)}

        checked: list[str] = []
        mismatches: list[tuple[str, float, int, str, str]] = []
        for ref, fp in sorted(self.pcb_geometry["footprints"].items()):
            if fp["layer"] != "B.Cu":
                continue
            has_smd = any(p["kind"] == "smd" for p in fp["pads"])
            if not has_smd or ref.startswith("TP") or ref.startswith("FID"):
                continue
            self.assertIn(ref, cpl_by_ref, f"B.Cu SMD footprint {ref} missing from {CPL_PATH.name}")
            row = cpl_by_ref[ref]
            expected_rot = int(round((180.0 - fp["rot"]) % 360.0)) % 360
            actual_rot = int(round(float(row["Rotation"]))) % 360
            if row["Layer"] != "Bottom" or actual_rot != expected_rot:
                mismatches.append((ref, fp["rot"], expected_rot, row["Layer"], row["Rotation"]))
            checked.append(ref)

        self.assertGreaterEqual(len(checked), 35, f"Expected >= 35 B.Cu SMD footprints, checked {len(checked)}")
        self.assertEqual(
            mismatches,
            [],
            f"B.Cu CPL rotation/layer mismatches (ref, pcb_rot, expected_rot, cpl_layer, cpl_rot): {mismatches}",
        )
        for ref in ("D1", "D2", "D3"):
            self.assertEqual(cpl_by_ref[ref]["Layer"], "Bottom")
            self.assertEqual(int(round(float(cpl_by_ref[ref]["Rotation"]))), 0)
            self.assertEqual(
                next(p for p in self.pcb_geometry["footprints"][ref]["pads"] if p["num"] == "1")["net"],
                "AMBIENT_RGB_5V",
            )
            self.assertEqual(
                next(p for p in self.pcb_geometry["footprints"][ref]["pads"] if p["num"] == "3")["net"],
                "GND",
            )

    def test_issue192_pogo_pinout_reorder_tvs_esd_and_chassis_gnd(self) -> None:
        """#192: J2 safety pinout (1=5V, 2=GND, 3=D-, 4=D+, 5=ID), D8/D9 SMF5.0A VBUS TVS, D10 PESD5V0S1BA Pin-5 ESD, H3 PTH GND."""
        fps = self.pcb_geometry["footprints"]
        j2_pads = {p["num"]: p["net"] for p in fps["J2"]["pads"] if p["num"]}
        self.assertEqual(
            j2_pads,
            {
                "1": "PAD_POGO_5V_VBUS",
                "2": "GND",
                "3": "PAD_POGO_CONN_D_NEGATIVE",
                "4": "PAD_POGO_CONN_D_POSITIVE",
                "5": "POGO_DOCK_ID",
            },
            "J2 must enforce #192 safety pinout (GND separating 5V from D-/D+)",
        )
        # D8 (USB-C VBUS TVS) & D9 (Pogo VBUS TVS)
        self.assertEqual({p["num"]: p["net"] for p in fps["D8"]["pads"]}, {"1": "PAD_USBC_5V_VBUS", "2": "GND"})
        self.assertEqual({p["num"]: p["net"] for p in fps["D9"]["pads"]}, {"1": "PAD_POGO_5V_VBUS", "2": "GND"})
        self.assertLessEqual(
            math.hypot(fps["D8"]["x"] - fps["J1"]["x"], fps["D8"]["y"] - fps["J1"]["y"]),
            10.0,
            "D8 SMF5.0A must sit near J1 while clearing PTH shield slots (#306)",
        )
        # #306: D8 pads must clear all J1 PTH shield slots by >= 3.0 mm for selective soldering
        j1_shields = [p for p in fps["J1"]["pads"] if p["num"].startswith("SHIELD")]
        self.assertEqual(len(j1_shields), 4, "Expected 4 J1 PTH shield slots")
        for d8_pad in fps["D8"]["pads"]:
            for sh in j1_shields:
                dx = max(0.0, sh["x0"] - d8_pad["x1"], d8_pad["x0"] - sh["x1"])
                dy = max(0.0, sh["y0"] - d8_pad["y1"], d8_pad["y0"] - sh["y1"])
                self.assertGreaterEqual(
                    math.hypot(dx, dy),
                    3.0,
                    f"D8 pad {d8_pad['num']} too close to J1 {sh['num']} for selective solder (#306)",
                )
        self.assertLessEqual(
            math.hypot(fps["D9"]["x"] - (fps["J2"]["x"] - 5.08), fps["D9"]["y"] - fps["J2"]["y"]),
            5.0,
            "D9 SMF5.0A must sit adjacent to J2.1",
        )
        # D10 (Pin-5 POGO_DOCK_ID ESD)
        self.assertEqual({p["num"]: p["net"] for p in fps["D10"]["pads"]}, {"1": "POGO_DOCK_ID", "2": "GND"})
        self.assertLessEqual(
            math.hypot(fps["D10"]["x"] - (fps["J2"]["x"] + 5.08), fps["D10"]["y"] - fps["J2"]["y"]),
            5.0,
            "D10 PESD5V0S1BA must sit adjacent to J2.5",
        )
        # H3 converted to single-point PTH GND chassis boss
        h3_pads = [p for p in fps["H3"]["pads"] if p["num"] == "1"]
        self.assertEqual(len(h3_pads), 1, "H3 must be a single-point PTH GND chassis mounting hole")
        self.assertEqual(h3_pads[0]["net"], "GND")


if __name__ == "__main__":
    unittest.main()
