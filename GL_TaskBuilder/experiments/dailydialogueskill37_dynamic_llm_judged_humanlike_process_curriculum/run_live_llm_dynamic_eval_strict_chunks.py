from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments import dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum as d37


def _load_existing(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _compact_case(row: dict[str, Any]) -> dict[str, Any]:
    live = dict(row.get("live_llm_judge", {}) or {})
    compact_turns = [
        d37._compact_turn_for_llm_judge(turn, idx)
        for idx, turn in enumerate(list(row.get("turn_results", []) or []), 1)
    ]
    return {
        "case_id": str(row.get("case_id", "")),
        "kind": str(row.get("kind", "")),
        "turn_count": len(compact_turns),
        "judge_focus": list(row.get("judge_focus", []) or []),
        "expected_process": str(row.get("expected_process", ""))[:600],
        "offline_passed": bool(row.get("judge", {}).get("passed")),
        "live_passed": bool(live.get("passed")),
        "live_llm_judge": {
            "case_id": str(live.get("case_id", "")),
            "passed": bool(live.get("passed")),
            "scores": dict(live.get("scores", {}) or {}),
            "reason": str(live.get("reason", ""))[:800],
            "remedial_suggestions": [str(item)[:320] for item in list(live.get("remedial_suggestions", []) or [])[:5]],
        },
        "turns": compact_turns,
        "student_side_llm": False,
        "answer_table_lookup": False,
    }


def _write_progress(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", type=int, default=300)
    parser.add_argument("--threshold", type=int, default=290)
    parser.add_argument("--chunk-size", type=int, default=12)
    parser.add_argument("--judge-batch-size", type=int, default=3)
    parser.add_argument("--max-attempts", type=int, default=80)
    parser.add_argument("--sleep-seconds", type=float, default=1.5)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "GL_TaskBuilder/experiments/dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum/"
            "live_llm_dynamic_eval_strict_chunks_300.json"
        ),
    )
    args = parser.parse_args()

    existing = _load_existing(args.output)
    cases: list[dict[str, Any]] = list(existing.get("cases", []) or [])
    chunk_summaries: list[dict[str, Any]] = list(existing.get("chunks", []) or [])
    errors: list[dict[str, Any]] = list(existing.get("provider_errors", []) or [])
    seen = {str(row.get("case_id", "")) for row in cases}
    memories, _ = d37._load_skill37_memories()

    started_at = existing.get("started_at") or time.strftime("%Y-%m-%dT%H:%M:%S")
    attempts_done = int(existing.get("attempts", 0) or 0)

    while len(cases) < int(args.target) and attempts_done < int(args.max_attempts):
        attempts_done += 1
        want = min(int(args.chunk_size), int(args.target) - len(cases))
        generated = d37.generate_dynamic_llm_cases(want, allow_live=True, live_batch_size=want)
        if not generated.get("live_llm_used_for_teacher_generation"):
            errors.append(
                {
                    "attempt": attempts_done,
                    "stage": "teacher_generation",
                    "source": generated.get("source", ""),
                    "provider_error": str(generated.get("provider_error", ""))[:1200],
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                }
            )
            _write_progress(
                args.output,
                _build_payload(started_at, attempts_done, cases, chunk_summaries, errors, args),
            )
            time.sleep(max(0.0, float(args.sleep_seconds)))
            continue

        result = d37._run_dynamic_cases(
            memories,
            list(generated.get("cases", []) or []),
            live_llm_judge=True,
            live_llm_judge_batch_size=int(args.judge_batch_size),
        )
        live_judge = dict(result.get("live_llm_judge", {}) or {})
        if not live_judge.get("live_llm_used_for_posthoc_judging"):
            errors.append(
                {
                    "attempt": attempts_done,
                    "stage": "posthoc_judge",
                    "source": generated.get("source", ""),
                    "judge_source": live_judge.get("judge_source", ""),
                    "provider_error": str(live_judge.get("provider_error", ""))[:1200],
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                }
            )
            _write_progress(
                args.output,
                _build_payload(started_at, attempts_done, cases, chunk_summaries, errors, args),
            )
            time.sleep(max(0.0, float(args.sleep_seconds)))
            continue

        added = 0
        pass_count = 0
        for row in list(result.get("cases", []) or []):
            case_id = str(row.get("case_id", ""))
            if not case_id or case_id in seen:
                continue
            compact = _compact_case(row)
            seen.add(case_id)
            cases.append(compact)
            added += 1
            pass_count += int(bool(compact.get("live_passed")))
            if len(cases) >= int(args.target):
                break
        chunk_summaries.append(
            {
                "attempt": attempts_done,
                "source": generated.get("source", ""),
                "judge_source": live_judge.get("judge_source", ""),
                "requested": want,
                "added": added,
                "live_pass_count": pass_count,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            }
        )
        payload = _build_payload(started_at, attempts_done, cases, chunk_summaries, errors, args)
        _write_progress(args.output, payload)
        print(
            json.dumps(
                {
                    "attempt": attempts_done,
                    "live_cases": payload["live_generated_count"],
                    "pass_count": payload["live_llm_judge_pass_count"],
                    "strict_passed": payload["strict_passed"],
                    "last_added": added,
                    "last_pass": pass_count,
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
        time.sleep(max(0.0, float(args.sleep_seconds)))

    final_payload = _build_payload(started_at, attempts_done, cases, chunk_summaries, errors, args)
    _write_progress(args.output, final_payload)
    print(
        json.dumps(
            {
                "live_generated_count": final_payload["live_generated_count"],
                "live_judged_count": final_payload["live_judged_count"],
                "live_llm_judge_pass_count": final_payload["live_llm_judge_pass_count"],
                "threshold": final_payload["threshold"],
                "strict_passed": final_payload["strict_passed"],
                "attempts": final_payload["attempts"],
                "provider_error_count": len(final_payload["provider_errors"]),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def _build_payload(
    started_at: str,
    attempts_done: int,
    cases: list[dict[str, Any]],
    chunks: list[dict[str, Any]],
    errors: list[dict[str, Any]],
    args: argparse.Namespace,
) -> dict[str, Any]:
    target = int(args.target)
    threshold = int(args.threshold)
    pass_count = sum(1 for row in cases if row.get("live_passed"))
    failures = [row for row in cases if not row.get("live_passed")]
    return {
        "schema_id": "skill37_strict_live_chunked_eval/v1",
        "started_at": started_at,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "attempts": attempts_done,
        "target": target,
        "threshold": threshold,
        "strict_passed": bool(len(cases) >= target and pass_count >= threshold),
        "live_generated_count": len(cases),
        "live_judged_count": len(cases),
        "live_llm_judge_pass_count": pass_count,
        "live_llm_judge_fail_count": len(failures),
        "student_side_llm": False,
        "answer_table_lookup": False,
        "offline_fixture_counted": False,
        "chunks": chunks,
        "provider_errors": errors[-40:],
        "failure_cases": failures[:30],
        "cases": cases,
    }


if __name__ == "__main__":
    main()
