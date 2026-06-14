from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.desktoptext3_synthetic_content_browse_preference import run_desktoptext3_synthetic_content_browse_preference


def main() -> None:
    payload = run_desktoptext3_synthetic_content_browse_preference()
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
    print(json.dumps(payload["output_paths"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
