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

from experiments.dailydialogueskill18_desktop_pet_remedial_relation_curriculum import (
    _parse_args,
    run_dailydialogueskill18_desktop_pet_remedial_relation_curriculum,
)


if __name__ == "__main__":
    args = _parse_args()
    payload = run_dailydialogueskill18_desktop_pet_remedial_relation_curriculum(
        output_dir=args.output_dir,
        total=args.total,
        batch_size=args.batch_size,
        seed=args.seed,
        live_teacher=args.live_teacher,
        strict_live_required=args.strict_live,
    )
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
