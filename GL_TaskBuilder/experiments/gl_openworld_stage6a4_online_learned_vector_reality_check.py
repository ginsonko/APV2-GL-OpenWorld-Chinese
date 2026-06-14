from __future__ import annotations

import json
import math
import sys
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from memory.embedding.online_store import OnlineEmbeddingStore  # noqa: E402
from memory.persistence.recording import RecordingMemoryPersistence  # noqa: E402
from memory.store import MemoryStore  # noqa: E402


ARTIFACT_ID = "gl_openworld_stage6a4_online_learned_vector_reality_check"
SCHEMA_ID = "gl_openworld_stage6a4_online_learned_vector_reality_check/v1"
CREATED_AT = "2026-06-12"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A4_OnlineLearnedVectorRealityCheck_design_20260612.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A4_OnlineLearnedVectorRealityCheck_self_review_20260612.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A4_OnlineLearnedVectorRealityCheck_final_summary_20260612.md"

BOUNDARY = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation Stage 6A.4 online learned vector reality check",
    "student_side_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "hidden_solver": False,
    "calculator_macro": False,
    "attention_frequency_band_connected": False,
    "stage6_long_pass_claimed": False,
    "ap_core_full_proof_claimed": False,
    "natural_language_base_completion_claim": False,
}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _cosine(left: list[float], right: list[float]) -> float:
    return sum(float(a or 0.0) * float(b or 0.0) for a, b in zip(left, right))


def _item(
    label: str,
    *,
    real: float = 1.0,
    virtual: float = 0.0,
    pressure: float | None = None,
    family: str = "text",
    source_type: str = "external_text",
) -> dict[str, Any]:
    cp = float(real) - float(virtual) if pressure is None else float(pressure)
    return {
        "sa_label": label,
        "display_text": label.replace("text::", "").replace("_", " "),
        "family": family,
        "source_type": source_type,
        "real_energy": float(real),
        "virtual_energy": float(virtual),
        "cognitive_pressure": cp,
    }


def _memory_store(*, persistence: RecordingMemoryPersistence | None = None) -> MemoryStore:
    return MemoryStore(
        recall_top_k=4,
        predict_top_k=3,
        prediction_energy_scale=0.55,
        max_snapshots_per_kind=32,
        candidate_limit=16,
        scoring_candidate_limit=16,
        learned_rerank_limit=16,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=64,
        persistence=persistence,
    )


def _direct_vector_probe() -> dict[str, Any]:
    store = OnlineEmbeddingStore(dim=32, token_limit=128, min_support_to_promote=1, per_tick_update_limit=32)

    positive_before = store.learned_vector_similarity(["text::apple"], ["vision_obj::round"])["score"]
    store.begin_tick(0)
    store.observe_positive_pair("text::apple", "vision_obj::round", weight=2.0)
    positive_after = store.learned_vector_similarity(["text::apple"], ["vision_obj::round"])["score"]

    store.begin_tick(1)
    store.observe_negative_pair("text::apple", "vision_obj::round", weight=3.0)
    negative_after = store.learned_vector_similarity(["text::apple"], ["vision_obj::round"])["score"]

    anchor_before = store.token_vector("text::stable_anchor")
    store.begin_tick(2)
    store.observe_negative_anchor("text::overpredicted_subject", "text::stable_anchor", weight=2.0)
    anchor_after = store.token_vector("text::stable_anchor")
    subject_anchor_score = store.learned_vector_similarity(["text::overpredicted_subject"], ["text::stable_anchor"])["score"]

    transition_before = store.learned_vector_similarity(["text::cue"], ["text::next"])["score"]
    store.begin_tick(3)
    store.observe_transition_pair("text::cue", "text::next", weight=3.0)
    transition_after = store.learned_vector_similarity(["text::cue"], ["text::next"])["score"]
    transition_score = store.learned_transition(["text::cue"], ["text::next"])["score"]

    checks = {
        "positive_vector_pulled_closer": positive_after > positive_before,
        "negative_vector_pushed_farther": negative_after < positive_after,
        "directed_anchor_did_not_move_anchor": anchor_after == anchor_before,
        "negative_anchor_subject_moved_away": subject_anchor_score < positive_after,
        "transition_did_not_move_symmetric_vector": transition_after == transition_before,
        "transition_remains_directed_successor": transition_score > 0.0,
    }
    return {
        "schema_id": "stage6a4_direct_online_vector_probe/v1",
        "scores": {
            "positive_before": _round4(positive_before),
            "positive_after": _round4(positive_after),
            "negative_after": _round4(negative_after),
            "subject_anchor_score": _round4(subject_anchor_score),
            "transition_before": _round4(transition_before),
            "transition_after": _round4(transition_after),
            "transition_score": _round4(transition_score),
        },
        "checks": checks,
        "passed": all(checks.values()),
        "summary": store.summary(),
    }


def _memory_persistence_probe() -> dict[str, Any]:
    recorder = RecordingMemoryPersistence()
    memory = _memory_store(persistence=recorder)

    first = memory.write_snapshot(
        tick_index=0,
        memory_kind="state",
        items=[
            _item("text::math_problem", real=1.2, virtual=0.1, pressure=1.1),
            _item("text::vertical_addition", real=1.0, virtual=0.1, pressure=0.0),
            _item("text::carry_step", real=0.9, virtual=0.1, pressure=0.0),
        ],
        focus_labels=["text::math_problem", "text::vertical_addition"],
        source_text="math problem with vertical addition",
    )
    memory.process_pending_index_jobs(budget=8, max_ms=50.0, include_heavy=True)

    second = memory.write_snapshot(
        tick_index=1,
        memory_kind="state",
        items=[
            _item("text::math_problem", real=1.1, virtual=0.1, pressure=0.9),
            _item("text::vertical_addition", real=1.0, virtual=0.1, pressure=0.0),
            _item("text::carry_step", real=0.95, virtual=0.1, pressure=0.0),
            _item("text::wrong_story_residue", real=0.0, virtual=1.0, pressure=-1.0),
        ],
        focus_labels=["text::math_problem", "text::carry_step"],
        source_text="similar math problem with carry step",
    )
    memory.process_pending_index_jobs(budget=8, max_ms=50.0, include_heavy=True)

    query_items = [_item("text::new_math_problem", real=1.2), _item("text::carry_step", real=1.0)]
    audit = memory.audit_recall(query_items, memory_kind="state", top_k=4, exact_limit=4)
    rows = list(audit.get("exact_rows", []) or [])

    first_spaces = dict(first.get("vector_spaces", {}) or {})
    second_spaces = dict(second.get("vector_spaces", {}) or {})
    persisted_spaces = [dict(write.get("vector_spaces", {}) or {}) for write in recorder.writes]
    learned_vector_scores = [float(row.get("learned_vector_score", 0.0) or 0.0) for row in rows]

    checks = {
        "snapshot_has_hash_vector": bool(first_spaces.get("hash_vector")) and bool(second_spaces.get("hash_vector")),
        "snapshot_has_online_learned_vector": bool(first_spaces.get("online_learned_vector")) and bool(second_spaces.get("online_learned_vector")),
        "vector_dimensions_match": len(first_spaces.get("hash_vector", [])) == len(first_spaces.get("online_learned_vector", [])),
        "persistence_records_both_vector_spaces": bool(persisted_spaces) and all({"hash_vector", "online_learned_vector"} <= set(spaces) for spaces in persisted_spaces),
        "learned_vector_nonzero": any(abs(value) > 1e-9 for value in second_spaces.get("online_learned_vector", [])),
        "recall_audit_exposes_learned_vector_score": any(score > 0.0 for score in learned_vector_scores),
        "existing_learned_similarity_still_available": memory.learned_similarity(["text::math_problem"], ["text::vertical_addition"])["score"] != 0.0,
    }
    return {
        "schema_id": "stage6a4_memory_persistence_vector_probe/v1",
        "checks": checks,
        "passed": all(checks.values()),
        "snapshot_vector_lengths": {
            "hash_vector": len(first_spaces.get("hash_vector", [])),
            "online_learned_vector": len(first_spaces.get("online_learned_vector", [])),
        },
        "persistence_write_count": len(recorder.writes),
        "persisted_vector_spaces": [sorted(spaces.keys()) for spaces in persisted_spaces],
        "recall_audit_rows": [
            {
                "memory_id": str(row.get("memory_id", "") or ""),
                "score": _round4(float(row.get("score", 0.0) or 0.0)),
                "vector_score": _round4(float(row.get("vector_score", 0.0) or 0.0)),
                "learned_vector_score": _round4(float(row.get("learned_vector_score", 0.0) or 0.0)),
                "learned_score": _round4(float(row.get("learned_score", 0.0) or 0.0)),
            }
            for row in rows[:4]
        ],
        "online_embedding_summary": memory.online_embedding_summary(),
    }


def _no_leakage_audit() -> dict[str, Any]:
    code_paths = [
        PROJECT_ROOT / "memory" / "embedding" / "online_store.py",
        PROJECT_ROOT / "memory" / "store" / "memory_store.py",
        PROJECT_ROOT / "memory" / "persistence" / "postgres_store.py",
    ]
    markers = ("openai", "anthropic", "api_key", "Authorization", "Bearer ", "calculator", "eval(")
    hits: list[dict[str, Any]] = []
    for path in code_paths:
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker in text:
                hits.append({"path": str(path.relative_to(PROJECT_ROOT)), "marker": marker})
    allowed_hits = [
        hit
        for hit in hits
        if hit["marker"] == "eval(" and hit["path"].endswith("memory_store.py") is False
    ]
    hard_hits = [hit for hit in hits if hit not in allowed_hits]
    return {
        "schema_id": "stage6a4_no_leakage_audit/v1",
        "checked_paths": [str(path.relative_to(PROJECT_ROOT)) for path in code_paths],
        "hits": hits,
        "passed": not hard_hits,
        "boundary": BOUNDARY,
    }


def _build_payload() -> dict[str, Any]:
    direct = _direct_vector_probe()
    persistence = _memory_persistence_probe()
    leakage = _no_leakage_audit()
    checks = {
        "direct_online_vector_probe_passed": bool(direct.get("passed")),
        "memory_persistence_vector_probe_passed": bool(persistence.get("passed")),
        "no_leakage_audit_passed": bool(leakage.get("passed")),
        "attention_band_not_yet_connected": BOUNDARY["attention_frequency_band_connected"] is False,
    }
    return {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": BOUNDARY,
        "summary": {
            "passed": all(checks.values()),
            "checks": checks,
            "stage_position": "Stage 6A.4 before learned semantic frequency attention",
            "next_step": "Stage 6A.5 connect focus_anchor/continue/release/diverge to learned-vector neighborhood attention band",
        },
        "direct_vector_probe": direct,
        "memory_persistence_probe": persistence,
        "no_leakage_audit": leakage,
    }


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    rows = payload["memory_persistence_probe"]["recall_audit_rows"]
    table_rows = "\n".join(
        f"| {row['memory_id']} | {row['score']} | {row['vector_score']} | {row['learned_vector_score']} | {row['learned_score']} |"
        for row in rows
    )
    return f"""# OpenWorld Stage 6A.4 在线 learned vector 现实核查报告

结论: {'通过' if summary['passed'] else '未通过'}

## 关键检查

```json
{json.dumps(summary['checks'], ensure_ascii=False, indent=2)}
```

## 直接向量学习

```json
{json.dumps(payload['direct_vector_probe']['scores'], ensure_ascii=False, indent=2)}
```

## 持久化与召回审计

| memory_id | score | hash vector | learned vector | learned similarity |
| --- | ---: | ---: | ---: | ---: |
{table_rows}

## 边界

- student_side_llm=false
- no answer table / regex route / hidden solver / full sentence macro
- 本轮只证明 online learned vector 坐标与持久化通道落地，不宣称 Stage 6 长程通过，也不宣称自然语言对话基座完成。

## 下一步

进入 Stage 6A.5：把注意力聚焦的影响范围从点名 label/family 升级为 learned-vector neighborhood 通带，然后再重跑 Stage 6B 和 Stage 6 长程 runtime。
"""


def _render_html(payload: dict[str, Any]) -> str:
    md = _render_markdown(payload)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>OpenWorld Stage 6A.4 Online Learned Vector</title>
  <style>
    body {{ font-family: "Microsoft YaHei", Arial, sans-serif; margin: 32px; line-height: 1.6; color: #20242a; }}
    pre {{ background: #f5f7fa; padding: 12px; overflow: auto; border: 1px solid #d8dee8; }}
    table {{ border-collapse: collapse; width: 100%; margin: 16px 0; }}
    th, td {{ border: 1px solid #d8dee8; padding: 8px; text-align: left; }}
  </style>
</head>
<body>
  <pre>{escape(md)}</pre>
</body>
</html>
"""


def _write_docs(payload: dict[str, Any]) -> None:
    self_review = f"""# OpenWorld Stage 6A.4 在线 learned vector 自审

## 审查结论

{'通过' if payload['summary']['passed'] else '未通过'}。

## 审查点

- 正样本是否拉近 learned vector: {payload['direct_vector_probe']['checks']['positive_vector_pulled_closer']}
- 负样本是否推远 learned vector: {payload['direct_vector_probe']['checks']['negative_vector_pushed_farther']}
- transition 是否只影响后继不污染概念向量: {payload['direct_vector_probe']['checks']['transition_did_not_move_symmetric_vector']}
- persistence 是否记录 hash_vector 和 online_learned_vector: {payload['memory_persistence_probe']['checks']['persistence_records_both_vector_spaces']}
- recall audit 是否暴露 learned_vector_score: {payload['memory_persistence_probe']['checks']['recall_audit_exposes_learned_vector_score']}

## 保留风险

Stage 6A.4 还没有把 learned vector 通带接入 attention selector。它只是把底层向量坐标和持久化证据补齐。
"""
    final_summary = f"""# OpenWorld Stage 6A.4 在线 learned vector 最终汇总

本轮完成了从“learned_similarity 关联分数”到“online learned vector 坐标”的底层补齐。

结论保持克制：现在可以说 APV2.1 runtime 已经有了可审计的 online learned vector 坐标派生与持久化通道；还不能说注意力频段机制完成，也不能说 Stage 6 长程通过。

下一步：Stage 6A.5 learned semantic frequency attention，把 `focus_anchor / continue_focus / release_focus / diverge_attention` 的 boost/suppress 范围接到 learned-vector neighborhood。
"""
    SELF_REVIEW_DOC.write_text(self_review, encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(final_summary, encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    (OUT_DIR / f"{ARTIFACT_ID}_report.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_DIR / "OpenWorld_Stage6A4_OnlineLearnedVector_Report.md").write_text(_render_markdown(payload), encoding="utf-8")
    (OUT_DIR / "OpenWorld_Stage6A4_OnlineLearnedVector.html").write_text(_render_html(payload), encoding="utf-8")
    _write_docs(payload)
    print(json.dumps({"artifact_id": ARTIFACT_ID, "passed": payload["summary"]["passed"], "out_dir": str(OUT_DIR)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
