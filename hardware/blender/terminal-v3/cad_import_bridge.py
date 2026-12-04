"""Compatibility shim re-exporting hardware/blender/common/cad_import_bridge.py."""

import sys
import tempfile  # noqa: F401 - retained for legacy mock.patch("cad_import_bridge.tempfile.gettempdir")
from pathlib import Path

_BLENDER_ROOT = str(Path(__file__).resolve().parent.parent)
if _BLENDER_ROOT not in sys.path:
    sys.path.insert(0, _BLENDER_ROOT)

from common.cad_import_bridge import *  # noqa: E402, F401, F403
from common.cad_import_bridge import __all__  # noqa: E402, F401
