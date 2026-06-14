from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.longmemory2_slow_focus_fast_snapshot_prefetch import run_longmemory2_slow_focus_fast_snapshot_prefetch


def main() -> None:
    payload = run_longmemory2_slow_focus_fast_snapshot_prefetch()
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
    print(json.dumps(payload["output_paths"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
