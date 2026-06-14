from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from gl_runtime.product_kernel_contracts import run_gl_productkernel1_contract_demo


def main() -> None:
    payload = run_gl_productkernel1_contract_demo(output_dir=ROOT / "outputs")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
    print(json.dumps(payload.get("output_paths", {}), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

