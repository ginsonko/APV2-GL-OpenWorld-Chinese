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

from experiments.dailydialogueskill5_relation_memory_charwise_generation import (
    run_dailydialogueskill5_relation_memory_charwise_generation,
)


if __name__ == "__main__":
    print(json.dumps(run_dailydialogueskill5_relation_memory_charwise_generation()["summary"], ensure_ascii=False, indent=2))
