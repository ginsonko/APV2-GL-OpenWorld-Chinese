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

from experiments.dailydialogueskill6_large_scale_daily_chinese_trainer import (
    _parse_args,
    run_dailydialogueskill6_large_scale_daily_chinese_trainer,
)


if __name__ == "__main__":
    args = _parse_args()
    rounds = max(args.rounds, 72) if args.profile == "overnight" else args.rounds
    payload = run_dailydialogueskill6_large_scale_daily_chinese_trainer(
        output_dir=args.output_dir,
        rounds=rounds,
        tests_per_round=args.tests_per_round,
        seed=args.seed,
    )
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
