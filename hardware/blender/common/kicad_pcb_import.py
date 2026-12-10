"""Shared KiCad 10 PCB & 3D component GLB importer for Blender 5.2.1 LTS (#273).

Exports populated KiCad 10 `.kicad_pcb` files via `kicad-cli pcb export glb --subst-models`,
imports the textured FR-4 substrate + all individual RefDes 3D component meshes (145 Terminal,
79 Pad, plus Pad 1.5 mm FR-4 switch plate), binds baked Black & Gold PBR textures from
`hardware/viewer-assets/pcb-textures/`, aligns to locked ADR-0011/ADR-0012 world datums, and
enriches every RefDes object with canonical metadata from `.kicad_pcb` + `schematics-manifest.json`.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
from typing import Any

import bpy
from mathutils import Matrix, Vector

COMMON_DIR = pathlib.Path(__file__).resolve().parent
HARDWARE_DIR = COMMON_DIR.parents[1]
REPO_ROOT = HARDWARE_DIR.parent
PCB_TEXTURES_DIR = HARDWARE_DIR / "viewer-assets" / "pcb-textures"
PCB_TEXTURES_MANIFEST_PATH = PCB_TEXTURES_DIR / "pcb-textures-manifest.json"
SCHEMATICS_MANIFEST_PATH = HARDWARE_DIR / "viewer-assets" / "schematics" / "schematics-manifest.json"

MM = 0.001

# Locked ADR-0011 / ADR-0012 world offsets (matches render_docked_assembly.py).
KICAD_BOARD_SPECS: dict[str, dict[str, Any]] = {
    "terminal": {
        "world_offset_mm": (-35.00, 4.68, 7.30),
        "object_prefix": "OwO_Terminal_V3_PCB_",
        "subsystem_prefix": "OwO Terminal V3",
        "sheet_subsystems": {
            "sheet-1-power-usb-hub": "OwO Terminal V3 Power & USB Hub",
            "sheet-2-mcu-uart": "OwO Terminal V3 MCU & UART",
            "sheet-3-display-rails": "OwO Terminal V3 Display Rails",
            "sheet-4-audio-rgb": "OwO Terminal V3 Audio & RGB",
        },
    },
    "pad": {
        "world_offset_mm": (-36.00, -36.50, 7.30),
        "object_prefix": "OwO_Pad_PCB_",
        "subsystem_prefix": "OwO Pad",
        "sheet_subsystems": {
            "sheet-1-power-usb-pogo": "OwO Pad Power, USB & Pogo",
            "sheet-2-mcu-keys-rgb": "OwO Pad MCU, Keys & RGB",
        },
    },
    "pad-switch-plate": {
        "world_offset_mm": (-35.80, -35.40, 12.40),
        "object_prefix": "OwO_Pad_Plate_",
        "subsystem_prefix": "OwO Pad",
        "sheet_subsystems": {},
    },
}

_REFDES_RE = re.compile(r"^[A-Z]{1,6}[0-9]{1,5}[A-Z]?$")
_BLENDER_SUFFIX_RE = re.compile(r"\.\d{3}$")


def resolve_temp_root() -> pathlib.Path:
    """Resolve writable temp root honoring OWO_BLENDER_TMPDIR / OWO_TMP_DIR / TMPDIR."""
    for var in ("OWO_BLENDER_TMPDIR", "OWO_TMP_DIR", "TMPDIR"):
        raw = os.environ.get(var, "").strip()
        if raw:
            root = pathlib.Path(raw)
            root.mkdir(parents=True, exist_ok=True)
            return root
    return pathlib.Path(tempfile.gettempdir())


def find_kicad_cli() -> pathlib.Path:
    """Locate kicad-cli in PATH or standard macOS install locations."""
    found = shutil.which("kicad-cli")
    if found:
        return pathlib.Path(found)
    for candidate in (
        pathlib.Path("/opt/homebrew/bin/kicad-cli"),
        pathlib.Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"),
    ):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("kicad-cli not found in PATH or standard macOS locations")


def export_kicad_pcb_glb(kicad_cli: pathlib.Path, pcb_path: pathlib.Path, out_glb: pathlib.Path) -> None:
    """Export a populated KiCad 10 PCB or switch plate to GLB with 3D STEP models."""
    if not pcb_path.is_file():
        raise FileNotFoundError(f"Missing KiCad PCB source: {pcb_path}")
    cmd = [str(kicad_cli), "pcb", "export", "glb", "--subst-models", "-o", str(out_glb), str(pcb_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not out_glb.is_file():
        raise RuntimeError(
            f"kicad-cli GLB export failed for {pcb_path} (rc={proc.returncode}): {proc.stderr.strip()}"
        )


def parse_kicad_pcb_sides(pcb_path: pathlib.Path) -> dict[str, str]:
    """Return {refdes: 'TOP'|'BOTTOM'} from a KiCad 10 `.kicad_pcb` file."""
    txt = pcb_path.read_text(encoding="utf-8")
    blocks = txt.split("\n\t(footprint ")
    sides: dict[str, str] = {}
    for blk in blocks[1:]:
        layer_m = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', blk)
        if layer_m and ref_m:
            sides[ref_m.group(1)] = "TOP" if layer_m.group(1) == "F.Cu" else "BOTTOM"
    return sides


def load_board_schematic_metadata(board_key: str) -> dict[str, dict[str, Any]]:
    """Load canonical per-RefDes metadata from `schematics-manifest.json`."""
    if not SCHEMATICS_MANIFEST_PATH.is_file():
        raise FileNotFoundError(f"Missing schematics manifest: {SCHEMATICS_MANIFEST_PATH}")
    data = json.loads(SCHEMATICS_MANIFEST_PATH.read_text(encoding="utf-8"))
    if board_key not in data.get("boards", {}):
        return {}
    return {
        str(entry["designator"]): entry
        for entry in data["boards"][board_key].get("designators", [])
    }


def classify_component(
    board_key: str,
    refdes: str,
    mpn: str,
    mount_side: str,
) -> tuple[str, str]:
    """Return (collection_name, bom_category) for a KiCad RefDes on terminal or pad."""
    pfx_m = re.match(r"^([A-Z]+)", refdes)
    pfx = pfx_m.group(1) if pfx_m else ""
    mpn_upper = mpn.upper()
    is_bottom = mount_side == "BOTTOM"

    if board_key == "terminal":
        if pfx == "J":
            if refdes == "J3":
                return ("Motherboard_Connectors", "front_pogo_connector")
            if refdes in ("J1", "J2"):
                return ("Motherboard_Connectors", "rear_usbc_connector")
            return ("Motherboard_Connectors", "board_connector")
        if pfx in ("U", "Q", "L", "Y"):
            if refdes == "U1":
                return ("Motherboard_ICs_And_Silicon", "mcu_module")
            if pfx == "Y":
                return ("Motherboard_ICs_And_Silicon", "crystal")
            if pfx == "L":
                return ("Motherboard_ICs_And_Silicon", "power_inductor")
            return ("Motherboard_ICs_And_Silicon", "active_ic")
        if pfx == "D":
            if "SK6812" in mpn_upper:
                return ("Motherboard_LEDs_And_Passives", "rgb_led_underglow")
            return ("Motherboard_LEDs_And_Passives", "esd_tvs_diode")
        if pfx == "C":
            return ("Motherboard_LEDs_And_Passives", "passive_capacitor")
        if pfx == "R":
            return ("Motherboard_LEDs_And_Passives", "passive_resistor")
        return ("Motherboard_LEDs_And_Passives", "passive_resistor")

    if board_key == "pad":
        if pfx == "SW":
            return ("Pad_Connectors_And_Sockets", "hotswap_socket")
        if pfx == "J":
            return ("Pad_Connectors_And_Sockets", "rear_connector")
        if pfx == "U":
            return ("Pad_ICs_And_Silicon", "active_ic")
        if pfx == "Y":
            return ("Pad_LEDs_And_Passives", "crystal")
        if pfx == "D":
            if "SK6812" in mpn_upper:
                return (
                    "Pad_LEDs_And_Passives",
                    "rgb_led_perkey" if is_bottom else "rgb_led_underglow",
                )
            return (
                "Pad_LEDs_And_Passives",
                "esd_diode_bottom" if is_bottom else "active_ic",
            )
        if pfx == "C":
            return (
                "Pad_LEDs_And_Passives",
                "passive_capacitor_bottom" if is_bottom else "passive_capacitor",
            )
        if pfx == "R":
            return (
                "Pad_LEDs_And_Passives",
                "passive_resistor_bottom" if is_bottom else "passive_resistor",
            )
        return (
            "Pad_LEDs_And_Passives",
            "passive_resistor_bottom" if is_bottom else "passive_resistor",
        )

    raise ValueError(f"Unsupported board_key for component classification: {board_key}")


def _load_and_scale_image(path: pathlib.Path, colorspace: str, max_width_px: int | None) -> bpy.types.Image:
    """Load a PNG image into Blender, optionally downscale for GLB budget, and pack."""
    if not path.is_file():
        raise FileNotFoundError(f"Missing baked PCB PBR texture: {path}")
    img = bpy.data.images.load(str(path), check_existing=False)
    img.colorspace_settings.name = colorspace
    if max_width_px is not None and img.size[0] > max_width_px:
        w, h = int(img.size[0]), int(img.size[1])
        new_w = max_width_px
        new_h = max(1, round(h * (new_w / w)))
        img.scale(new_w, new_h)
    img.pack()
    return img


def make_textured_pcb_material(
    name: str,
    basecolor_path: pathlib.Path,
    mr_path: pathlib.Path,
    max_width_px: int | None = 1280,
) -> bpy.types.Material:
    """Build a glTF 2.0-compatible PBR material binding BaseColor + G=Roughness/B=Metallic PNGs."""
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        raise RuntimeError(f"Material '{name}' missing Principled BSDF node")

    bc_node = nt.nodes.new("ShaderNodeTexImage")
    bc_node.image = _load_and_scale_image(basecolor_path, "sRGB", max_width_px)
    bc_node.extension = "EXTEND"
    nt.links.new(bc_node.outputs["Color"], bsdf.inputs["Base Color"])

    mr_node = nt.nodes.new("ShaderNodeTexImage")
    mr_node.image = _load_and_scale_image(mr_path, "Non-Color", max_width_px)
    mr_node.extension = "EXTEND"

    sep_node = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(mr_node.outputs["Color"], sep_node.inputs["Color"])
    nt.links.new(sep_node.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep_node.outputs["Blue"], bsdf.inputs["Metallic"])
    return mat


def _find_pcb_substrate_mesh(
    meshes: list[bpy.types.Object],
    expected_w_mm: float,
    expected_h_mm: float,
) -> bpy.types.Object:
    """Locate the PCB FR-4 substrate mesh inside an imported KiCad GLB by its Edge.Cuts XY span."""
    candidates: list[tuple[float, bpy.types.Object]] = []
    for obj in meshes:
        verts = obj.data.vertices
        if not verts:
            continue
        xs = [v.co.x * 1000.0 for v in verts]
        ys = [v.co.y * 1000.0 for v in verts]
        zs = [v.co.z * 1000.0 for v in verts]
        dx = max(xs) - min(xs)
        dy = max(ys) - min(ys)
        dz = max(zs) - min(zs)
        if abs(dx - expected_w_mm) <= 1.0 and abs(dy - expected_h_mm) <= 1.0 and dz <= 2.5:
            candidates.append((dx * dy, obj))
    if not candidates:
        raise RuntimeError(
            f"Failed to locate PCB substrate mesh matching {expected_w_mm:.1f} x {expected_h_mm:.1f} mm"
        )
    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


def _uv_map_and_texture_pcb_substrate(
    substrate: bpy.types.Object,
    edge_mat: bpy.types.Material,
    top_mat: bpy.types.Material,
    bottom_mat: bpy.types.Material,
) -> None:
    """Planar UV-map Top (+Z) & Bottom (-Z) substrate faces per pcb-textures-manifest.json uvConvention."""
    mesh = substrate.data
    verts = mesh.vertices
    xs = [v.co.x for v in verts]
    ys = [v.co.y for v in verts]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    width = x_max - x_min
    height = y_max - y_min
    if width <= 0.0 or height <= 0.0:
        raise RuntimeError(f"Degenerate PCB substrate bounds on '{substrate.name}'")

    mesh.materials.clear()
    mesh.materials.append(edge_mat)
    mesh.materials.append(top_mat)
    mesh.materials.append(bottom_mat)

    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data

    # Identical planar UV formula for Top (+Z) and Bottom (-Z): B.SilkS is unmirrored in top-down space.
    for poly in mesh.polygons:
        nz = poly.normal.z
        if nz > 0.5:
            poly.material_index = 1
        elif nz < -0.5:
            poly.material_index = 2
        else:
            poly.material_index = 0
        for loop_idx in poly.loop_indices:
            co = verts[mesh.loops[loop_idx].vertex_index].co
            u = (co.x - x_min) / width
            v = (co.y - y_min) / height
            uv_layer[loop_idx].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))


def _resolve_refdes_ancestor(obj: bpy.types.Object, created_set: set[bpy.types.Object]) -> str | None:
    """Walk parent chain inside an imported KiCad GLB to find the RefDes node name."""
    cur: bpy.types.Object | None = obj
    while cur is not None and cur in created_set:
        clean = _BLENDER_SUFFIX_RE.sub("", cur.name)
        if _REFDES_RE.match(clean):
            return clean
        cur = cur.parent
    return None


def _join_meshes(meshes: list[bpy.types.Object]) -> bpy.types.Object:
    """Join a non-empty list of unparented Blender mesh objects into the first one."""
    primary = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for m in meshes:
            m.select_set(True)
        bpy.context.view_layer.objects.active = primary
        res = bpy.ops.object.join()
        if res != {"FINISHED"}:
            raise RuntimeError(f"Failed to join meshes into {primary.name}: {res}")
    return primary


def import_kicad_board_and_components(
    board_key: str,
    substrate_object_name: str,
    edge_mat: bpy.types.Material,
    max_texture_width_px: int | None = 1280,
) -> dict[str, Any]:
    """Export & import a KiCad 10 board with textured substrate + individual RefDes 3D meshes.

    Returns:
        {
            "substrate": bpy.types.Object,
            "components": [
                {
                    "refdes": str,
                    "object_name": str,
                    "object": bpy.types.Object,
                    "mpn": str,
                    "value_or_spec": str,
                    "manufacturer": str,
                    "verbose_name": str,
                    "subsystem": str,
                    "collection": str,
                    "category": str,
                    "mount_side": str,
                    "footprint": str,
                    "sheet": str,
                },
                ...
            ],
        }
    """
    if board_key not in KICAD_BOARD_SPECS:
        raise ValueError(f"Unknown board_key: {board_key}")
    if not PCB_TEXTURES_MANIFEST_PATH.is_file():
        raise FileNotFoundError(f"Missing baked PCB texture manifest: {PCB_TEXTURES_MANIFEST_PATH}")

    spec = KICAD_BOARD_SPECS[board_key]
    pcb_manifest = json.loads(PCB_TEXTURES_MANIFEST_PATH.read_text(encoding="utf-8"))
    board_manifest = pcb_manifest["boards"][board_key]
    pcb_path = REPO_ROOT / str(board_manifest["sourcePcb"])
    world_offset_mm: tuple[float, float, float] = spec["world_offset_mm"]
    offset_mat = Matrix.Translation(Vector(world_offset_mm) * MM)

    kicad_cli = find_kicad_cli()
    sides_by_ref = parse_kicad_pcb_sides(pcb_path) if board_key != "pad-switch-plate" else {}
    sch_by_ref = load_board_schematic_metadata(board_key) if board_key != "pad-switch-plate" else {}

    with tempfile.TemporaryDirectory(prefix=f"owo_kicad_{board_key}_", dir=resolve_temp_root()) as tmp_dir:
        glb_tmp = pathlib.Path(tmp_dir) / f"{board_key}.glb"
        export_kicad_pcb_glb(kicad_cli, pcb_path, glb_tmp)

        before = set(bpy.data.objects.keys())
        res = bpy.ops.import_scene.gltf(filepath=str(glb_tmp))
        if res != {"FINISHED"}:
            raise RuntimeError(f"glTF import failed for {glb_tmp}: {res}")
        bpy.context.view_layer.update()

        created_all = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before]
        created_set = set(created_all)
        created_meshes = [obj for obj in created_all if obj.type == "MESH"]
        created_empties = [obj for obj in created_all if obj.type != "MESH"]
        if not created_meshes:
            raise RuntimeError(f"No mesh objects imported from KiCad GLB {glb_tmp}")

        # Map each mesh to its RefDes BEFORE unparenting empties.
        meshes_by_ref: dict[str, list[bpy.types.Object]] = {}
        unassigned_meshes: list[bpy.types.Object] = []
        for obj in created_meshes:
            ref = _resolve_refdes_ancestor(obj, created_set)
            if ref is not None:
                meshes_by_ref.setdefault(ref, []).append(obj)
            else:
                unassigned_meshes.append(obj)

        # Bake world transforms into vertices and drop wrapper empties.
        for obj in created_meshes:
            if obj.data.users > 1:
                obj.data = obj.data.copy()
            world_mat = obj.matrix_world.copy()
            obj.parent = None
            obj.matrix_world = Matrix.Identity(4)
            obj.data.transform(world_mat)
        for empty in created_empties:
            bpy.data.objects.remove(empty, do_unlink=True)

        size_mm = board_manifest["boardSizeMm"]
        substrate = _find_pcb_substrate_mesh(
            unassigned_meshes or created_meshes,
            float(size_mm["width"]),
            float(size_mm["height"]),
        )
        # Remove any stray non-substrate unassigned meshes (should be none).
        for stray in unassigned_meshes:
            if stray is not substrate:
                mesh_data = stray.data
                bpy.data.objects.remove(stray, do_unlink=True)
                if mesh_data.users == 0:
                    bpy.data.meshes.remove(mesh_data)

        sides = board_manifest["sides"]
        top_mat = make_textured_pcb_material(
            f"Mat_PCB_{board_key}_Top",
            PCB_TEXTURES_DIR / str(sides["top"]["baseColor"]["file"]),
            PCB_TEXTURES_DIR / str(sides["top"]["metallicRoughness"]["file"]),
            max_width_px=max_texture_width_px,
        )
        bottom_mat = make_textured_pcb_material(
            f"Mat_PCB_{board_key}_Bottom",
            PCB_TEXTURES_DIR / str(sides["bottom"]["baseColor"]["file"]),
            PCB_TEXTURES_DIR / str(sides["bottom"]["metallicRoughness"]["file"]),
            max_width_px=max_texture_width_px,
        )
        _uv_map_and_texture_pcb_substrate(substrate, edge_mat, top_mat, bottom_mat)
        substrate.data.transform(offset_mat)
        substrate.matrix_world = Matrix.Identity(4)
        substrate.name = substrate_object_name
        substrate.data.name = substrate_object_name
        for poly in substrate.data.polygons:
            poly.use_smooth = False

        # Join each RefDes group into one clean named Mesh object aligned to world datum.
        obj_prefix: str = spec["object_prefix"]
        sheet_subsystems: dict[str, str] = spec["sheet_subsystems"]
        sub_prefix: str = spec["subsystem_prefix"]

        components_out: list[dict[str, Any]] = []
        for refdes in sorted(meshes_by_ref.keys()):
            joined = _join_meshes(meshes_by_ref[refdes])
            joined.data.transform(offset_mat)
            joined.matrix_world = Matrix.Identity(4)
            obj_name = f"{obj_prefix}{refdes}"
            joined.name = obj_name
            joined.data.name = obj_name
            for poly in joined.data.polygons:
                poly.use_smooth = False

            sch = sch_by_ref.get(refdes, {})
            mpn = str(sch.get("mpn") or "UNKNOWN")
            val = str(sch.get("value") or "")
            mfr = str(sch.get("manufacturer") or "")
            sheet = str(sch.get("sheet") or "")
            footprint = str(sch.get("footprint") or "")
            mount_side = sides_by_ref.get(refdes, "TOP")
            coll_name, category = classify_component(board_key, refdes, mpn, mount_side)
            subsystem = sheet_subsystems.get(sheet, f"{sub_prefix} PCB")
            verbose_name = f"{refdes} {mfr} {val}".strip() if mfr and val else f"{refdes} {mpn}".strip()

            components_out.append(
                {
                    "refdes": refdes,
                    "object_name": obj_name,
                    "object": joined,
                    "mpn": mpn,
                    "value_or_spec": val or mpn,
                    "manufacturer": mfr,
                    "verbose_name": verbose_name,
                    "subsystem": subsystem,
                    "collection": coll_name,
                    "category": category,
                    "mount_side": mount_side,
                    "footprint": footprint,
                    "sheet": sheet,
                }
            )

        bpy.context.view_layer.update()
        return {
            "substrate": substrate,
            "components": components_out,
        }
