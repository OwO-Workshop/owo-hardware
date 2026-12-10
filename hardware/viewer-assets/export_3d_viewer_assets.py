#!/usr/bin/env python3
"""Deterministic 3D Viewer asset pack & JSON blowout offset exporter (#259).

Extracts canonical collision-free blowout vectors from the MCAD/Blender Python
sources without requiring `bpy`, verifies 1:1 node-name parity against every
committed `.glb` scene graph, validates the `ui_hardware_bundle.rs` size budget,
and writes deterministic JSON manifests under `hardware/viewer-assets/models/`.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import pathlib
import struct
import sys
from typing import Any

SCHEMA_VERSION = 1
MM_TO_M = 0.001

# ui_hardware_bundle.rs fail-closed bundle caps (#259)
MAX_FILE_BYTES = 4 * 1024 * 1024  # 4 MiB
MAX_TOTAL_BYTES = 16 * 1024 * 1024  # 16 MiB
MIN_HEADROOM_BYTES = 3 * 1024 * 1024  # >= 3 MiB headroom for schematics + web shell
MAX_FILE_COUNT = 256

VALID_MODES: tuple[str, ...] = ("assembled", "cutaway", "full_blowout", "pcb_ic_blowout")

COORDINATE_SYSTEM = {
    "cad": "right-handed Z-up millimeters",
    "gltf": "right-handed Y-up meters",
    "cadToGltf": "[x * 0.001, z * 0.001, -y * 0.001]",
}

DOCKED_CAD_CABLE_NODES: tuple[str, ...] = (
    "USBC_Cable_Terminal_Host_J1",
    "USBC_Cable_Terminal_Hub1_J2",
)
DOCKED_CAD_PCB_OFFSETS_MM: dict[str, tuple[float, float, float]] = {
    "OwO_Terminal_V3_Main_PCB_FR4_ENIG": (0.0, 0.0, 0.0),
    "OwO_Pad_Main_PCB_FR4_ENIG": (0.0, -48.0, 0.0),
    "OwO_Pad_FR4_Switch_Plate": (0.0, -48.0, 20.0),
}
DOCKED_TERMINAL_PCB_CATEGORIES: frozenset[str] = frozenset(
    {
        "pcb_bare",
        "mcu_module",
        "active_ic",
        "crystal",
        "power_inductor",
        "front_pogo_connector",
        "rear_usbc_connector",
        "board_connector",
        "rgb_led_underglow",
        "esd_tvs_diode",
        "passive_capacitor",
        "passive_resistor",
    }
)
DOCKED_PAD_FORWARD_GAP_MM = 72.0
DOCKED_TERMINAL_DISPLAY_RAMP_OFFSET_MM = 58.0

# 10 calibrated camera presets in CAD Z-up mm (derived from render_docked_assembly.py & ADR-0011/0012).
_CAMERA_PRESETS_CAD: dict[str, dict[str, Any]] = {
    "hero": {
        "label": "Hero 3/4",
        "projection": "perspective",
        "fovDeg": 34.0,
        "positionMm": [-182.0, -196.0, 132.0],
        "targetMm": [0.0, 12.0, 22.0],
    },
    "front": {
        "label": "Front",
        "projection": "perspective",
        "fovDeg": 34.0,
        "positionMm": [0.0, -240.0, 28.0],
        "targetMm": [0.0, 12.0, 24.0],
    },
    "rear": {
        "label": "Rear I/O & Grille",
        "projection": "perspective",
        "fovDeg": 34.0,
        "positionMm": [-176.0, 224.0, 114.0],
        "targetMm": [0.0, 16.0, 22.0],
    },
    "left": {
        "label": "Left Profile",
        "projection": "orthographic",
        "fovDeg": 30.0,
        "positionMm": [-260.0, 13.5, 24.0],
        "targetMm": [0.0, 13.5, 24.0],
    },
    "right": {
        "label": "Right Profile",
        "projection": "orthographic",
        "fovDeg": 30.0,
        "positionMm": [260.0, 13.5, 24.0],
        "targetMm": [0.0, 13.5, 24.0],
    },
    "top": {
        "label": "Top Plan",
        "projection": "perspective",
        "fovDeg": 34.0,
        "positionMm": [0.0, 13.0, 260.0],
        "targetMm": [0.0, 13.5, 20.0],
    },
    "bottom": {
        "label": "Bottom Plinth",
        "projection": "perspective",
        "fovDeg": 34.0,
        "positionMm": [0.0, 13.0, -220.0],
        "targetMm": [0.0, 13.5, 6.0],
    },
    "amoled": {
        "label": "AMOLED Ramp",
        "projection": "perspective",
        "fovDeg": 32.0,
        "positionMm": [0.0, -108.0, 118.0],
        "targetMm": [0.0, 21.4, 35.0],
    },
    "plinth": {
        "label": "Coplanar Plinth",
        "projection": "perspective",
        "fovDeg": 30.0,
        "positionMm": [-155.0, -12.0, 10.0],
        "targetMm": [0.0, 0.0, 5.6],
    },
    "pogo_dock": {
        "label": "5-Pin Pogo Dock",
        "projection": "perspective",
        "fovDeg": 32.0,
        "positionMm": [-48.0, -52.0, 54.0],
        "targetMm": [0.0, 1.0, 11.5],
    },
}


def _clean_float(value: float, digits: int) -> float:
    rounded = round(float(value), digits)
    return 0.0 if rounded == 0.0 else rounded


def cad_mm_to_gltf_m(vec_mm: tuple[float, float, float]) -> list[float]:
    """Convert a CAD/Blender Z-up mm vector (x, y, z) to glTF 2.0 Y-up meters (x, z, -y)."""
    x_mm, y_mm, z_mm = vec_mm
    return [
        _clean_float(x_mm * MM_TO_M, 6),
        _clean_float(z_mm * MM_TO_M, 6),
        _clean_float(-y_mm * MM_TO_M, 6),
    ]


def _format_cad_mm(vec_mm: tuple[float, float, float]) -> list[float]:
    return [_clean_float(v, 3) for v in vec_mm]


def parse_glb_node_names(glb_path: pathlib.Path) -> list[str]:
    """Parse the glTF 2.0 JSON chunk of a `.glb` file and return all named node names."""
    data = glb_path.read_bytes()
    if len(data) < 20:
        raise ValueError(f"GLB file too small ({len(data)} bytes): {glb_path}")
    magic, version, total_length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError(f"Invalid GLB header in {glb_path}: magic={magic!r}, version={version}")
    if total_length > len(data):
        raise ValueError(f"Truncated GLB {glb_path}: header length {total_length} > file size {len(data)}")
    chunk_len, chunk_type = struct.unpack_from("<I4s", data, 12)
    if chunk_type != b"JSON" or 20 + chunk_len > len(data):
        raise ValueError(f"Missing or truncated JSON chunk in {glb_path}")
    gltf = json.loads(data[20 : 20 + chunk_len].decode("utf-8"))
    names = [str(node["name"]) for node in gltf.get("nodes", []) if "name" in node]
    if not names:
        raise ValueError(f"GLB contains no named nodes: {glb_path}")
    if len(names) != len(set(names)):
        dupes = sorted({n for n in names if names.count(n) > 1})
        raise ValueError(f"GLB contains duplicate node names {dupes}: {glb_path}")
    return names


def _sha256_file(path: pathlib.Path) -> tuple[int, str]:
    raw = path.read_bytes()
    return len(raw), hashlib.sha256(raw).hexdigest()


def _parse_module_ast(path: pathlib.Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _eval_ast_expr(node: ast.AST, env: dict[str, Any]) -> Any:
    """Safely evaluate literal, name, container, and +/- arithmetic expressions from AST."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id not in env:
            raise KeyError(f"Unknown symbol {node.id!r} in AST evaluation")
        return env[node.id]
    if isinstance(node, ast.UnaryOp):
        val = _eval_ast_expr(node.operand, env)
        if isinstance(node.op, ast.USub):
            return -val
        if isinstance(node.op, ast.UAdd):
            return +val
        raise ValueError(f"Unsupported unary op: {type(node.op).__name__}")
    if isinstance(node, ast.BinOp):
        left = _eval_ast_expr(node.left, env)
        right = _eval_ast_expr(node.right, env)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        raise ValueError(f"Unsupported binary op: {type(node.op).__name__}")
    if isinstance(node, ast.Tuple):
        return tuple(_eval_ast_expr(elt, env) for elt in node.elts)
    if isinstance(node, ast.List):
        return [_eval_ast_expr(elt, env) for elt in node.elts]
    if isinstance(node, ast.Set):
        return {_eval_ast_expr(elt, env) for elt in node.elts}
    if isinstance(node, ast.Dict):
        return {
            _eval_ast_expr(k, env): _eval_ast_expr(v, env)
            for k, v in zip(node.keys, node.values)
            if k is not None
        }
    raise ValueError(f"Unsupported AST node: {type(node).__name__}")


def _extract_top_level_assignments(path: pathlib.Path, names: set[str]) -> dict[str, Any]:
    tree = _parse_module_ast(path)
    env: dict[str, Any] = {}
    for stmt in tree.body:
        target_name: str | None = None
        value_node: ast.AST | None = None
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            target_name = stmt.targets[0].id
            value_node = stmt.value
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name) and stmt.value is not None:
            target_name = stmt.target.id
            value_node = stmt.value
        if target_name in names and value_node is not None:
            env[target_name] = _eval_ast_expr(value_node, env)
    missing = names - set(env.keys())
    if missing:
        raise ValueError(f"Missing expected assignments {sorted(missing)} in {path}")
    return env


def extract_docked_cad_offsets_mm(repo_root: pathlib.Path) -> dict[str, tuple[float, float, float]]:
    """Extract BLOWOUT_OFFSETS_MM from hardware/mcad/assembly/render_docked_assembly.py."""
    script_path = repo_root / "hardware/mcad/assembly/render_docked_assembly.py"
    env = _extract_top_level_assignments(script_path, {"BLOWOUT_OFFSETS_MM"})
    raw: dict[str, tuple[float, float, float]] = env["BLOWOUT_OFFSETS_MM"]
    return {k: (float(v[0]), float(v[1]), float(v[2])) for k, v in raw.items()}


def extract_pad_offsets_mm(
    repo_root: pathlib.Path,
) -> tuple[dict[str, tuple[float, float, float]], dict[str, tuple[float, float, float]]]:
    """Extract FULL_BLOWOUT_OFFSETS_MM and PCB_IC_BLOWOUT_OFFSETS_MM from blowout_pad.py."""
    script_path = repo_root / "hardware/blender/owo-pad/blowout_pad.py"
    env = _extract_top_level_assignments(
        script_path,
        {"FULL_BLOWOUT_OFFSETS_MM", "PCB_IC_BLOWOUT_OFFSETS_MM"},
    )
    full_map = {k: (float(v[0]), float(v[1]), float(v[2])) for k, v in env["FULL_BLOWOUT_OFFSETS_MM"].items()}
    pcb_map = {k: (float(v[0]), float(v[1]), float(v[2])) for k, v in env["PCB_IC_BLOWOUT_OFFSETS_MM"].items()}
    return full_map, pcb_map


def extract_docked_terminal_category_offsets_mm(
    repo_root: pathlib.Path,
) -> dict[str, tuple[float, float, float]]:
    """Extract TERMINAL_BLOWOUT_CATEGORY_OFFSETS_MM from build_docked_system.py."""
    script_path = repo_root / "hardware/blender/docked/build_docked_system.py"
    env = _extract_top_level_assignments(script_path, {"TERMINAL_BLOWOUT_CATEGORY_OFFSETS_MM"})
    return {
        k: (float(v[0]), float(v[1]), float(v[2]))
        for k, v in env["TERMINAL_BLOWOUT_CATEGORY_OFFSETS_MM"].items()
    }


def extract_terminal_blowout_spec(repo_root: pathlib.Path) -> dict[str, Any]:
    """Extract constants, mechanical table, and ramp offsets from terminal-v3/blowout_layout.py."""
    datums_path = repo_root / "hardware/blender/terminal-v3/datums.py"
    datums_env = _extract_top_level_assignments(datums_path, {"DISPLAY_RAMP_ANGLE_DEG"})
    ramp_rad = math.radians(float(datums_env["DISPLAY_RAMP_ANGLE_DEG"]))
    ramp_normal = (0.0, -math.sin(ramp_rad), math.cos(ramp_rad))

    layout_path = repo_root / "hardware/blender/terminal-v3/blowout_layout.py"
    top_env = _extract_top_level_assignments(
        layout_path,
        {
            "PCB_GROUP_COLLECTIONS",
            "FULL_BLOWOUT_SHELL_DZ_MM",
            "FULL_BLOWOUT_PCB_DZ_MM",
            "FULL_BLOWOUT_DISPLAY_MAX_NORMAL_MM",
            "CONNECTOR_EXPLODE_DZ_MM",
        },
    )

    tree = _parse_module_ast(layout_path)
    mech_fn = next(
        (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_full_blowout_mechanical_delta_mm"),
        None,
    )
    if mech_fn is None:
        raise ValueError(f"Missing _full_blowout_mechanical_delta_mm in {layout_path}")

    fn_env = dict(top_env)
    fn_env["shell_dz"] = top_env["FULL_BLOWOUT_SHELL_DZ_MM"]
    mech_table: dict[str, tuple[float, float, float]] | None = None
    ramp_offsets: dict[str, float] | None = None
    for stmt in mech_fn.body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            var_name = stmt.targets[0].id
            if var_name == "table":
                mech_table = _eval_ast_expr(stmt.value, fn_env)
            elif var_name == "ramp_offsets":
                ramp_offsets = _eval_ast_expr(stmt.value, fn_env)

    if mech_table is None or ramp_offsets is None:
        raise ValueError(f"Could not extract mechanical table/ramp_offsets from {layout_path}")

    return {
        "ramp_normal": ramp_normal,
        "pcb_group_collections": set(top_env["PCB_GROUP_COLLECTIONS"]),
        "shell_dz_mm": float(top_env["FULL_BLOWOUT_SHELL_DZ_MM"]),
        "pcb_dz_mm": float(top_env["FULL_BLOWOUT_PCB_DZ_MM"]),
        "connector_dz_mm": float(top_env["CONNECTOR_EXPLODE_DZ_MM"]),
        "mechanical_table": {k: (float(v[0]), float(v[1]), float(v[2])) for k, v in mech_table.items()},
        "ramp_offsets": {k: float(v) for k, v in ramp_offsets.items()},
    }


def _terminal_board_delta_mm(
    name: str,
    coll_name: str,
    pcb_z_offset_mm: float,
    connector_dz_mm: float,
    full_mode: bool,
) -> tuple[float, float, float]:
    """Mirror `_board_component_blowout_delta_mm` from terminal-v3/blowout_layout.py."""
    if coll_name == "Motherboard_PCB":
        return (0.0, 0.0, pcb_z_offset_mm)
    if name.startswith("SK6812MINI_E_") or name in (
        "OwO_Terminal_V3_PCB_D1",
        "OwO_Terminal_V3_PCB_D2",
        "OwO_Terminal_V3_PCB_D3",
        "OwO_Terminal_V3_PCB_D4",
        "OwO_Terminal_V3_PCB_D5",
        "OwO_Terminal_V3_PCB_D6",
    ):
        return (0.0, 0.0, pcb_z_offset_mm - (10.0 if full_mode else 12.0))
    if coll_name == "Motherboard_LEDs_And_Passives":
        return (0.0, 0.0, pcb_z_offset_mm + (9.0 if full_mode else 10.0))
    if coll_name == "Motherboard_Connectors":
        if name in ("Mill_Max_829_Spring_Pogo_Header", "OwO_Terminal_V3_PCB_J3"):
            return (0.0, -5.0, pcb_z_offset_mm + connector_dz_mm)
        if name.startswith("GCT_USB4105_") or name in ("OwO_Terminal_V3_PCB_J1", "OwO_Terminal_V3_PCB_J2"):
            return (0.0, 4.0, pcb_z_offset_mm + connector_dz_mm)
        if name in ("JST_SM02B_GHS_Speaker_Header", "OwO_Terminal_V3_PCB_J5"):
            return (2.0, 0.0, pcb_z_offset_mm + connector_dz_mm)
        return (0.0, 0.0, pcb_z_offset_mm + connector_dz_mm)
    if name in ("ESP32_S3_WROOM_1_N16R8_Module", "OwO_Terminal_V3_PCB_U1"):
        return (0.0, 0.0, pcb_z_offset_mm + (29.0 if full_mode else 28.0))
    return (0.0, 0.0, pcb_z_offset_mm + (28.0 if full_mode else 26.0))


def _node_entry(offset_mm: tuple[float, float, float], visible: bool) -> dict[str, Any]:
    return {
        "cadOffsetMm": _format_cad_mm(offset_mm),
        "gltfOffsetM": cad_mm_to_gltf_m(offset_mm),
        "visible": visible,
    }


def assert_zero_orphaned_offsets(
    model_id: str,
    glb_nodes: list[str],
    mode_name: str,
    mode_nodes: dict[str, Any],
) -> None:
    """Fail closed if any offset target is missing from the GLB or any GLB node is unmapped."""
    glb_set = set(glb_nodes)
    offset_set = set(mode_nodes.keys())
    orphaned = sorted(offset_set - glb_set)
    missing = sorted(glb_set - offset_set)
    if orphaned or missing:
        raise ValueError(
            f"GLB node parity failure for {model_id}.{mode_name}: "
            f"orphaned={orphaned}, unmapped={missing}"
        )


def validate_bundle_budget(staged_entries: list[dict[str, Any]], extra_bytes: int = 0) -> dict[str, Any]:
    """Verify staged 3D viewer assets stay within ui_hardware_bundle.rs caps with >= 3 MiB headroom."""
    if not staged_entries:
        raise ValueError("No staged entries provided for bundle budget check")
    if len(staged_entries) + (1 if extra_bytes > 0 else 0) > MAX_FILE_COUNT:
        raise ValueError(f"Staged file count exceeds {MAX_FILE_COUNT}")

    largest = max(staged_entries, key=lambda item: int(item["bytes"]))
    largest_bytes = int(largest["bytes"])
    if largest_bytes > MAX_FILE_BYTES:
        raise ValueError(
            f"Staged asset {largest['path']} ({largest_bytes} bytes) exceeds "
            f"MAX_FILE_BYTES ({MAX_FILE_BYTES})"
        )
    if extra_bytes > MAX_FILE_BYTES:
        raise ValueError(f"Manifest ({extra_bytes} bytes) exceeds MAX_FILE_BYTES ({MAX_FILE_BYTES})")

    total_bytes = sum(int(item["bytes"]) for item in staged_entries)
    total_with_extra = total_bytes + extra_bytes
    max_allowed = MAX_TOTAL_BYTES - MIN_HEADROOM_BYTES
    if total_with_extra > max_allowed:
        raise ValueError(
            f"Total staged 3D asset pack ({total_with_extra} bytes) exceeds "
            f"budget ceiling with {MIN_HEADROOM_BYTES}-byte headroom ({max_allowed} bytes)"
        )

    return {
        "maxFileBytes": MAX_FILE_BYTES,
        "maxTotalBytes": MAX_TOTAL_BYTES,
        "minHeadroomBytes": MIN_HEADROOM_BYTES,
        "maxFileCount": MAX_FILE_COUNT,
        "stagedFileCount": len(staged_entries),
        "largestFilePath": str(largest["path"]),
        "largestFileBytes": largest_bytes,
        "totalBytes": total_bytes,
        "headroomBytes": MAX_TOTAL_BYTES - total_bytes,
    }


def _build_docked_cad_model(repo_root: pathlib.Path) -> dict[str, Any]:
    glb_rel = "hardware/mcad/assembly/OwO-Docked-System-Assembly.glb"
    glb_nodes = parse_glb_node_names(repo_root / glb_rel)
    blowout_table = extract_docked_cad_offsets_mm(repo_root)
    cable_set = set(DOCKED_CAD_CABLE_NODES)
    xray_nodes = ["OwO_Terminal_V3_Aluminum_Top_Shell", "OwO_Pad_Aluminum_Top_Shell"]

    assembled = {name: _node_entry((0.0, 0.0, 0.0), visible=(name not in cable_set)) for name in glb_nodes}
    cutaway = {name: _node_entry((0.0, 0.0, 0.0), visible=(name not in cable_set)) for name in glb_nodes}
    full_blowout: dict[str, Any] = {}
    for name in glb_nodes:
        if name in cable_set:
            full_blowout[name] = _node_entry((0.0, 0.0, 0.0), visible=False)
        elif name in blowout_table:
            full_blowout[name] = _node_entry(blowout_table[name], visible=True)
        else:
            raise KeyError(f"docked_cad GLB node '{name}' missing from BLOWOUT_OFFSETS_MM")

    pcb_blowout = {
        name: _node_entry(
            DOCKED_CAD_PCB_OFFSETS_MM.get(name, (0.0, 0.0, 0.0)),
            visible=(name in DOCKED_CAD_PCB_OFFSETS_MM),
        )
        for name in glb_nodes
    }

    modes = {
        "assembled": {"nodes": assembled},
        "cutaway": {"xrayNodes": xray_nodes, "nodes": cutaway},
        "full_blowout": {"nodes": full_blowout},
        "pcb_ic_blowout": {"nodes": pcb_blowout},
    }
    for mode_name, mode_data in modes.items():
        assert_zero_orphaned_offsets("docked_cad", glb_nodes, mode_name, mode_data["nodes"])

    return {
        "glbPath": glb_rel,
        "sourceScript": "hardware/mcad/assembly/render_docked_assembly.py",
        "nodeCount": len(glb_nodes),
        "toggleableNodes": {"cables": list(DOCKED_CAD_CABLE_NODES)},
        "xrayNodes": xray_nodes,
        "modes": modes,
    }


def _build_terminal_components_model(repo_root: pathlib.Path) -> dict[str, Any]:
    glb_rel = "hardware/blender/terminal-v3/exports/owo_terminal_v3_components.glb"
    manifest_rel = "hardware/blender/terminal-v3/exports/components_manifest.json"
    glb_nodes = parse_glb_node_names(repo_root / glb_rel)
    manifest = json.loads((repo_root / manifest_rel).read_text(encoding="utf-8"))
    comp_by_name = {c["object_name"]: c for c in manifest["components"]}
    spec = extract_terminal_blowout_spec(repo_root)
    xray_nodes = ["CNC_Aluminum_Top_Shell"]

    assembled = {name: _node_entry((0.0, 0.0, 0.0), visible=True) for name in glb_nodes}
    cutaway = {name: _node_entry((0.0, 0.0, 0.0), visible=True) for name in glb_nodes}
    full_blowout: dict[str, Any] = {}
    pcb_blowout: dict[str, Any] = {}

    nx, ny, nz = spec["ramp_normal"]
    shell_dz = spec["shell_dz_mm"]
    for name in glb_nodes:
        if name not in comp_by_name:
            raise KeyError(f"terminal_components GLB node '{name}' missing from {manifest_rel}")
        coll_name = comp_by_name[name]["collection"]
        if coll_name in spec["pcb_group_collections"]:
            full_delta = _terminal_board_delta_mm(
                name, coll_name, spec["pcb_dz_mm"], spec["connector_dz_mm"], full_mode=True
            )
            pcb_delta = _terminal_board_delta_mm(
                name, coll_name, 0.0, spec["connector_dz_mm"], full_mode=False
            )
            full_blowout[name] = _node_entry(full_delta, visible=True)
            pcb_blowout[name] = _node_entry(pcb_delta, visible=True)
        else:
            if name in spec["mechanical_table"]:
                full_delta = spec["mechanical_table"][name]
            elif name in spec["ramp_offsets"]:
                dist = spec["ramp_offsets"][name]
                full_delta = (nx * dist, ny * dist, shell_dz + nz * dist)
            else:
                raise KeyError(f"No terminal full_blowout offset registered for '{name}'")
            full_blowout[name] = _node_entry(full_delta, visible=True)
            pcb_blowout[name] = _node_entry((0.0, 0.0, 0.0), visible=False)

    modes = {
        "assembled": {"nodes": assembled},
        "cutaway": {"xrayNodes": xray_nodes, "nodes": cutaway},
        "full_blowout": {"nodes": full_blowout},
        "pcb_ic_blowout": {"nodes": pcb_blowout},
    }
    for mode_name, mode_data in modes.items():
        assert_zero_orphaned_offsets("terminal_components", glb_nodes, mode_name, mode_data["nodes"])

    return {
        "glbPath": glb_rel,
        "sourceScript": "hardware/blender/terminal-v3/blowout_layout.py",
        "nodeCount": len(glb_nodes),
        "xrayNodes": xray_nodes,
        "modes": modes,
    }


def _build_pad_components_model(repo_root: pathlib.Path) -> dict[str, Any]:
    glb_rel = "hardware/blender/owo-pad/exports/owo_pad_components.glb"
    manifest_rel = "hardware/blender/owo-pad/exports/components_manifest.json"
    glb_nodes = parse_glb_node_names(repo_root / glb_rel)
    manifest = json.loads((repo_root / manifest_rel).read_text(encoding="utf-8"))
    comp_by_name = {c["object_name"]: c for c in manifest["components"]}
    full_table, pcb_table = extract_pad_offsets_mm(repo_root)
    xray_nodes = ["OwO_Pad_Aluminum_Top_Shell"]

    assembled = {name: _node_entry((0.0, 0.0, 0.0), visible=True) for name in glb_nodes}
    cutaway = {name: _node_entry((0.0, 0.0, 0.0), visible=True) for name in glb_nodes}
    full_blowout: dict[str, Any] = {}
    pcb_blowout: dict[str, Any] = {}

    for name in glb_nodes:
        if name not in comp_by_name:
            raise KeyError(f"pad_components GLB node '{name}' missing from {manifest_rel}")
        cat = str(comp_by_name[name]["category"])
        if cat not in full_table:
            raise KeyError(f"Unknown Pad category '{cat}' for '{name}'")
        full_blowout[name] = _node_entry(full_table[cat], visible=True)
        if cat in pcb_table:
            pcb_blowout[name] = _node_entry(pcb_table[cat], visible=True)
        else:
            pcb_blowout[name] = _node_entry((0.0, 0.0, 0.0), visible=False)

    modes = {
        "assembled": {"nodes": assembled},
        "cutaway": {"xrayNodes": xray_nodes, "nodes": cutaway},
        "full_blowout": {"nodes": full_blowout},
        "pcb_ic_blowout": {"nodes": pcb_blowout},
    }
    for mode_name, mode_data in modes.items():
        assert_zero_orphaned_offsets("pad_components", glb_nodes, mode_name, mode_data["nodes"])

    return {
        "glbPath": glb_rel,
        "sourceScript": "hardware/blender/owo-pad/blowout_pad.py",
        "nodeCount": len(glb_nodes),
        "xrayNodes": xray_nodes,
        "modes": modes,
    }


def _build_docked_components_model(repo_root: pathlib.Path) -> dict[str, Any]:
    glb_rel = "hardware/blender/docked/exports/owo_docked_system_components.glb"
    manifest_rel = "hardware/blender/docked/exports/components_manifest.json"
    glb_nodes = parse_glb_node_names(repo_root / glb_rel)
    manifest = json.loads((repo_root / manifest_rel).read_text(encoding="utf-8"))
    comp_by_name = {c["object_name"]: c for c in manifest["components"]}
    pad_full_table, pad_pcb_table = extract_pad_offsets_mm(repo_root)
    term_cat_table = extract_docked_terminal_category_offsets_mm(repo_root)
    term_spec = extract_terminal_blowout_spec(repo_root)
    nx, ny, nz = term_spec["ramp_normal"]
    term_pcb_base_dz = term_cat_table["pcb_bare"][2]
    xray_nodes = ["OwO_Terminal_V3_Aluminum_Top_Shell", "OwO_Pad_Aluminum_Top_Shell"]

    assembled = {name: _node_entry((0.0, 0.0, 0.0), visible=True) for name in glb_nodes}
    cutaway = {name: _node_entry((0.0, 0.0, 0.0), visible=True) for name in glb_nodes}
    full_blowout: dict[str, Any] = {}
    pcb_blowout: dict[str, Any] = {}

    for name in glb_nodes:
        if name not in comp_by_name:
            raise KeyError(f"docked_components GLB node '{name}' missing from {manifest_rel}")
        cat = str(comp_by_name[name]["category"])
        is_terminal = name.startswith("OwO_Terminal_V3_")
        if is_terminal:
            if cat == "display_module":
                d = DOCKED_TERMINAL_DISPLAY_RAMP_OFFSET_MM
                full_delta = (nx * d, ny * d, 118.0 + nz * d)
            elif cat in term_cat_table:
                full_delta = term_cat_table[cat]
            else:
                full_delta = (0.0, 0.0, 74.0)
            full_blowout[name] = _node_entry(full_delta, visible=True)

            if cat in DOCKED_TERMINAL_PCB_CATEGORIES:
                pcb_delta = (full_delta[0], full_delta[1], full_delta[2] - term_pcb_base_dz)
                pcb_blowout[name] = _node_entry(pcb_delta, visible=True)
            else:
                pcb_blowout[name] = _node_entry((0.0, 0.0, 0.0), visible=False)
        else:
            if cat not in pad_full_table:
                raise KeyError(f"Unknown docked Pad category '{cat}' for '{name}'")
            px, py, pz = pad_full_table[cat]
            full_blowout[name] = _node_entry((px, py - DOCKED_PAD_FORWARD_GAP_MM, pz), visible=True)
            if cat in pad_pcb_table:
                bx, by, bz = pad_pcb_table[cat]
                pcb_blowout[name] = _node_entry((bx, by - DOCKED_PAD_FORWARD_GAP_MM, bz), visible=True)
            else:
                pcb_blowout[name] = _node_entry((0.0, 0.0, 0.0), visible=False)

    modes = {
        "assembled": {"nodes": assembled},
        "cutaway": {"xrayNodes": xray_nodes, "nodes": cutaway},
        "full_blowout": {"nodes": full_blowout},
        "pcb_ic_blowout": {"nodes": pcb_blowout},
    }
    for mode_name, mode_data in modes.items():
        assert_zero_orphaned_offsets("docked_components", glb_nodes, mode_name, mode_data["nodes"])

    return {
        "glbPath": glb_rel,
        "sourceScript": "hardware/blender/docked/build_docked_system.py",
        "nodeCount": len(glb_nodes),
        "xrayNodes": xray_nodes,
        "modes": modes,
    }


def build_blowout_offsets(repo_root: pathlib.Path) -> dict[str, Any]:
    """Build the complete `blowout-offsets.json` payload across all 4 viewer models."""
    return {
        "schemaVersion": SCHEMA_VERSION,
        "coordinateSystem": COORDINATE_SYSTEM,
        "modes": list(VALID_MODES),
        "models": {
            "docked_cad": _build_docked_cad_model(repo_root),
            "docked_components": _build_docked_components_model(repo_root),
            "terminal_components": _build_terminal_components_model(repo_root),
            "pad_components": _build_pad_components_model(repo_root),
        },
    }


def _build_camera_presets() -> dict[str, Any]:
    presets: dict[str, Any] = {}
    for preset_id, spec in _CAMERA_PRESETS_CAD.items():
        pos_mm = tuple(float(v) for v in spec["positionMm"])
        tgt_mm = tuple(float(v) for v in spec["targetMm"])
        presets[preset_id] = {
            "label": spec["label"],
            "projection": spec["projection"],
            "fovDeg": float(spec["fovDeg"]),
            "positionMm": _format_cad_mm(pos_mm),
            "targetMm": _format_cad_mm(tgt_mm),
            "positionM": cad_mm_to_gltf_m(pos_mm),
            "targetM": cad_mm_to_gltf_m(tgt_mm),
        }
    return presets


def _serialize_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def build_models_manifest(
    repo_root: pathlib.Path,
    blowout_payload: dict[str, Any],
    blowout_json_text: str,
) -> dict[str, Any]:
    """Build `models-manifest.json` with digests, camera presets, and bundle-budget metrics."""
    blowout_bytes = blowout_json_text.encode("utf-8")
    blowout_ref = {
        "path": "hardware/viewer-assets/models/blowout-offsets.json",
        "stagedName": "models/blowout-offsets.json",
        "bytes": len(blowout_bytes),
        "sha256": hashlib.sha256(blowout_bytes).hexdigest(),
    }

    model_specs = [
        (
            "docked_cad",
            "OwO Docked System (Real CAD)",
            "docked",
            "cad",
            "hardware/mcad/assembly/OwO-Docked-System-Assembly.glb",
            "models/OwO-Docked-System-Assembly.glb",
            None,
            None,
            [78.0, 107.0, 50.0],
        ),
        (
            "docked_components",
            "OwO Docked System (Components)",
            "docked",
            "components",
            "hardware/blender/docked/exports/owo_docked_system_components.glb",
            "models/owo_docked_system_components.glb",
            "hardware/blender/docked/exports/components_manifest.json",
            "models/docked_components_manifest.json",
            [78.0, 107.0, 50.0],
        ),
        (
            "terminal_components",
            "OwO Terminal S1-Audio V3 (Components)",
            "terminal",
            "components",
            "hardware/blender/terminal-v3/exports/owo_terminal_v3_components.glb",
            "models/owo_terminal_v3_components.glb",
            "hardware/blender/terminal-v3/exports/components_manifest.json",
            "models/terminal_components_manifest.json",
            [78.0, 67.0, 50.0],
        ),
        (
            "pad_components",
            "OwO Pad 2x1 (Components)",
            "pad",
            "components",
            "hardware/blender/owo-pad/exports/owo_pad_components.glb",
            "models/owo_pad_components.glb",
            "hardware/blender/owo-pad/exports/components_manifest.json",
            "models/pad_components_manifest.json",
            [78.0, 40.0, 20.0],
        ),
    ]

    staged_entries: list[dict[str, Any]] = [blowout_ref]
    models_map: dict[str, Any] = {}

    for (
        model_id,
        label,
        unit,
        granularity,
        glb_rel,
        glb_staged,
        comp_rel,
        comp_staged,
        envelope_mm,
    ) in model_specs:
        glb_size, glb_sha = _sha256_file(repo_root / glb_rel)
        glb_entry = {
            "path": glb_rel,
            "stagedName": glb_staged,
            "bytes": glb_size,
            "sha256": glb_sha,
            "nodeCount": blowout_payload["models"][model_id]["nodeCount"],
        }
        staged_entries.append(glb_entry)

        comp_entry: dict[str, Any] | None = None
        if comp_rel is not None and comp_staged is not None:
            comp_path = repo_root / comp_rel
            comp_size, comp_sha = _sha256_file(comp_path)
            comp_json = json.loads(comp_path.read_text(encoding="utf-8"))
            comp_entry = {
                "path": comp_rel,
                "stagedName": comp_staged,
                "bytes": comp_size,
                "sha256": comp_sha,
                "componentCount": len(comp_json.get("components", [])),
            }
            staged_entries.append(comp_entry)

        models_map[model_id] = {
            "id": model_id,
            "label": label,
            "unit": unit,
            "granularity": granularity,
            "glb": glb_entry,
            "componentsManifest": comp_entry,
            "envelopeMm": envelope_mm,
            "defaultCameraPreset": "hero",
            "modes": list(VALID_MODES),
        }

    bundle_budget = validate_bundle_budget(staged_entries)
    manifest = {
        "schemaVersion": SCHEMA_VERSION,
        "coordinateSystem": COORDINATE_SYSTEM,
        "defaultModelId": "docked_cad",
        "blowoutOffsets": blowout_ref,
        "models": models_map,
        "cameraPresets": _build_camera_presets(),
        "bundleBudget": bundle_budget,
    }
    # Re-validate budget including models-manifest.json's own serialized byte size.
    manifest_size = len(_serialize_json(manifest).encode("utf-8"))
    validate_bundle_budget(staged_entries, extra_bytes=manifest_size)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export canonical 3D Viewer asset pack & blowout JSON.")
    parser.add_argument(
        "--repo-root",
        type=pathlib.Path,
        default=pathlib.Path(__file__).resolve().parents[2],
        help="Path to the owo-hardware repository root.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify committed JSON files match deterministic export without writing.",
    )
    args = parser.parse_args(argv)
    repo_root = args.repo_root.resolve()
    models_dir = repo_root / "hardware" / "viewer-assets" / "models"
    blowout_path = models_dir / "blowout-offsets.json"
    manifest_path = models_dir / "models-manifest.json"

    blowout_payload = build_blowout_offsets(repo_root)
    blowout_text = _serialize_json(blowout_payload)
    manifest_payload = build_models_manifest(repo_root, blowout_payload, blowout_text)
    manifest_text = _serialize_json(manifest_payload)

    if args.check:
        for path, expected in ((blowout_path, blowout_text), (manifest_path, manifest_text)):
            if not path.is_file():
                print(f"[FAIL] Missing committed viewer asset: {path}", file=sys.stderr)
                return 1
            actual = path.read_text(encoding="utf-8")
            if actual != expected:
                print(f"[FAIL] Stale viewer asset (re-run export_3d_viewer_assets.py): {path}", file=sys.stderr)
                return 1
        print("[OK] 3D viewer asset pack matches deterministic export.")
        return 0

    models_dir.mkdir(parents=True, exist_ok=True)
    blowout_path.write_text(blowout_text, encoding="utf-8")
    manifest_path.write_text(manifest_text, encoding="utf-8")
    budget = manifest_payload["bundleBudget"]
    print(
        f"[OK] Exported {blowout_path.relative_to(repo_root)} and {manifest_path.relative_to(repo_root)} "
        f"(total={budget['totalBytes'] / (1024 * 1024):.2f} MiB, "
        f"headroom={budget['headroomBytes'] / (1024 * 1024):.2f} MiB)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
