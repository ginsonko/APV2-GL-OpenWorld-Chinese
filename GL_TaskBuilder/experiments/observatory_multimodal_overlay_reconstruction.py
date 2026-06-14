from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_PATH = PROJECT_ROOT / "experiments" / "observatory_multimodal_overlay_reconstruction.py"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

_spec = importlib.util.spec_from_file_location("_apv21_root_observatory_multimodal_overlay_reconstruction", SOURCE_PATH)
if _spec is None or _spec.loader is None:
    raise ImportError(f"Cannot load root observatory helper from {SOURCE_PATH}")

_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)


def _vision_payload(*, shape: str, rgb: tuple[float, float, float]) -> dict[str, Any]:
    return _module._vision_payload(shape=shape, rgb=rgb)


def _audio_payload(kind: str) -> dict[str, Any]:
    return _module._audio_payload(kind)
