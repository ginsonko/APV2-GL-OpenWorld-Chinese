from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.memorymerge0_daily_dialogue_persistent_import_audit import (
    OUT_DIR,
    run_memorymerge0_daily_dialogue_persistent_import_audit,
)


if __name__ == "__main__":
    payload = run_memorymerge0_daily_dialogue_persistent_import_audit(output_dir=OUT_DIR)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
