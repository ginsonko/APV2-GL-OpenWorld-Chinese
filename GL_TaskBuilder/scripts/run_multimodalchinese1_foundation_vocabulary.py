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

from experiments.multimodalchinese1_foundation_vocabulary import run_multimodalchinese1_foundation_vocabulary


if __name__ == "__main__":
    print(json.dumps(run_multimodalchinese1_foundation_vocabulary()["summary"], ensure_ascii=False, indent=2))
