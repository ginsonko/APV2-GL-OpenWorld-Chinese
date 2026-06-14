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

from experiments.dailydialogueskill24_runtimev2_persistent_memory_teacher_off_recall import (  # noqa: E402
    OUT_DIR,
    run_dailydialogueskill24_runtimev2_persistent_memory_teacher_off_recall,
)


def main() -> None:
    payload = run_dailydialogueskill24_runtimev2_persistent_memory_teacher_off_recall(output_dir=OUT_DIR)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
