from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments import dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum as d37


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=300)
    parser.add_argument("--live-judge", action="store_true", help="Use LLM as posthoc judge after AP commits.")
    parser.add_argument("--judge-batch-size", type=int, default=8)
    parser.add_argument("--output", type=Path, default=Path("GL_TaskBuilder/experiments/dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum/live_llm_dynamic_eval_sanitized.json"))
    args = parser.parse_args()
    memories, _ = d37._load_skill37_memories()
    generated = d37.generate_dynamic_llm_cases(args.count, allow_live=True)
    result = d37._run_dynamic_cases(
        memories,
        generated["cases"],
        live_llm_judge=args.live_judge,
        live_llm_judge_batch_size=args.judge_batch_size,
    )
    live_judge = result.get("live_llm_judge", {})
    sanitized = {
        "source": generated["source"],
        "live_llm_used_for_teacher_generation": generated["live_llm_used_for_teacher_generation"],
        "live_llm_used_for_posthoc_judging": live_judge.get("live_llm_used_for_posthoc_judging", False),
        "live_llm_judge_source": live_judge.get("judge_source", ""),
        "provider_error": generated.get("provider_error", ""),
        "judge_provider_error": live_judge.get("provider_error", ""),
        "case_count": result["case_count"],
        "pass_count": result["pass_count"],
        "live_llm_judge_pass_count": live_judge.get("pass_count", 0),
        "threshold": 290 if args.count >= 300 else None,
        "student_side_llm": False,
        "answer_table_lookup": False,
        "cases": result["cases"][:30],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(sanitized, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: sanitized[k] for k in ["source", "live_llm_used_for_teacher_generation", "live_llm_used_for_posthoc_judging", "case_count", "pass_count", "live_llm_judge_pass_count", "threshold"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
