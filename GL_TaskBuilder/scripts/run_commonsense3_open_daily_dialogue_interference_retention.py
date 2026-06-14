from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.commonsense3_open_daily_dialogue_interference_retention import run_commonsense3_open_daily_dialogue_interference_retention


def main() -> None:
    payload = run_commonsense3_open_daily_dialogue_interference_retention()
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
    print(json.dumps(payload["output_paths"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
