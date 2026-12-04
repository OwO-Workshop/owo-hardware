"""Compatibility shim re-exporting hardware/blender/common/cad_import_bridge.py."""

import shutil
import sys
import tempfile
from pathlib import Path

_BLENDER_ROOT = str(Path(__file__).resolve().parent.parent)
if _BLENDER_ROOT not in sys.path:
    sys.path.insert(0, _BLENDER_ROOT)

from common.cad_import_bridge import (  # noqa: E402, F401
    CAD_COMPONENT_ALIASES,
    CANONICAL_FORWARD_AXIS,
    CANONICAL_UP_AXIS,
    DEFAULT_CAD_EXPORT_SUBPATH,
    DEFAULT_EXPORTS_DIR,
    MM,
    NATIVE_MESH_EXTENSIONS,
    ORIGIN_XY_TOLERANCE_M,
    ORIGIN_Z_TOLERANCE_M,
    STEP_CONVERSION_TIMEOUT_SECONDS,
    STEP_EXTENSIONS,
    SUPPORTED_EXTENSIONS,
    CadImportBridge,
    CadImportError,
    apply_cad_overrides,
    convert_step_to_glb,
    finalize_cad_shading,
    find_override_file,
    import_mesh_file,
    join_mesh_objects,
    recenter_object_origin,
    replace_object_mesh_from_file,
    resolve_temp_dir,
)

__all__ = [
    "CAD_COMPONENT_ALIASES",
    "CANONICAL_FORWARD_AXIS",
    "CANONICAL_UP_AXIS",
    "CadImportBridge",
    "CadImportError",
    "DEFAULT_CAD_EXPORT_SUBPATH",
    "DEFAULT_EXPORTS_DIR",
    "MM",
    "NATIVE_MESH_EXTENSIONS",
    "ORIGIN_XY_TOLERANCE_M",
    "ORIGIN_Z_TOLERANCE_M",
    "STEP_CONVERSION_TIMEOUT_SECONDS",
    "STEP_EXTENSIONS",
    "SUPPORTED_EXTENSIONS",
    "apply_cad_overrides",
    "convert_step_to_glb",
    "finalize_cad_shading",
    "find_override_file",
    "import_mesh_file",
    "join_mesh_objects",
    "recenter_object_origin",
    "replace_object_mesh_from_file",
    "resolve_temp_dir",
    "shutil",
    "tempfile",
]
