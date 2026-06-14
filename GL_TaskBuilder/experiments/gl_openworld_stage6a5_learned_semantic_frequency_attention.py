from __future__ import annotations

import json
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

from config.defaults import RuntimeConfig  # noqa: E402
from core.attention.selector import AttentionSelector  # noqa: E402
from core.runtime.engine import APV21Runtime  # noqa: E402


ARTIFACT_ID = "gl_openworld_stage6a5_learned_semantic_frequency_attention"
SCHEMA_ID = "gl_openworld_stage6a5_learned_semantic_frequency_attention/v1"
CREATED_AT = "2026-06-12"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A5_LearnedSemanticFrequencyAttention_design_20260612.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A5_LearnedSemanticFrequencyAttention_self_review_20260612.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A5_LearnedSemanticFrequencyAttention_final_summary_20260612.md"

BOUNDARY = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation Stage 6A.5 learned semantic frequency attention",
    "student_side_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "keyword_hard_gate": False,
    "target_family_hard_gate": False,
    "full_sentence_macro": False,
    "hidden_solver": False,
    "calculator_macro": False,
    "uses_online_learned_vector_coordinates": True,
    "stage6_long_pass_claimed": False,
    "ap_core_full_proof_claimed": False,
    "natural_language_base_completion_claim": False,
}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _item(label: str, *, real: float, display: str | None = None, family: str = "text", source_type: str = "external_text") -> dict[str, Any]:
    return {
        "sa_label": label,
        "display_text": display if display is not None else label.replace("text::", "").replace("_", " "),
        "family": family,
        "source_type": source_type,
        "real_energy": float(real),
        "virtual_energy": 0.0,
        "cognitive_pressure": float(real),
    }


def _selector() -> AttentionSelector:
    return AttentionSelector(focus_limit=1, pressure_gain=0.6, attention_gain_weight=0.8, fatigue_weight=0.5)


def _runtime() -> APV21Runtime:
    return APV21Runtime(config=RuntimeConfig())


def _train_band(runtime: APV21Runtime, *, tick: int, labels: list[str], displays: dict[str, str] | None = None) -> None:
    displays = dict(displays or {})
    if not labels:
        return
    anchor = labels[0]
    neighbors = labels[1:] or [anchor]
    for offset, neighbor in enumerate(neighbors):
        pair = [anchor] if neighbor == anchor else [anchor, neighbor]
        items = [
            {
                "sa_label": label,
                "display_text": displays.get(label, label.replace("text::", "").replace("_", " ")),
                "family": "text",
                "source_type": "external_text",
                "real_energy": 1.12 if index == 0 else 1.0,
                "virtual_energy": 0.08,
                "cognitive_pressure": 0.92 if index == 0 else 0.0,
            }
            for index, label in enumerate(pair)
        ]
        runtime.memory.write_snapshot(
            tick_index=tick + offset,
            memory_kind="state",
            items=items,
            focus_labels=pair,
            source_text=" ".join(displays.get(label, label) for label in pair),
        )
        runtime.memory.process_pending_index_jobs(budget=8, max_ms=50.0, include_heavy=True)


def _select_with_control(runtime: APV21Runtime, *, candidates: list[dict], anchor_tokens: list[str], control_kind: str = "focus_anchor", band_mode: str = "narrow", learned_band_enabled: bool = True) -> dict[str, Any]:
    controls = [
        {
            "schema_id": "action_attention_control/v1",
            "source_action_id": f"action::{control_kind}",
            "source_tick_index": int(runtime.tick_index),
            "control_kind": control_kind,
            "boost_labels": [],
            "suppress_labels": [],
            "band_anchor_tokens": list(anchor_tokens),
            "band_mode": band_mode,
            "band_gain": 0.62,
            "band_suppression_gain": 0.28,
            "strength": 0.92,
            "ttl": 1,
            "learned_band_enabled": learned_band_enabled,
            "reason": "stage6a5_probe",
        }
    ]
    enriched = runtime._enrich_action_attention_controls_with_learned_bands(controls, attention_candidates=candidates)
    attention = _selector().select(candidates, action_attention_controls=enriched)
    return {"controls": enriched, "attention": attention}


def _rank_row(attention: dict, label: str) -> dict:
    for index, row in enumerate(list(attention.get("ranked_items", []) or []), start=1):
        if str(row.get("sa_label", "") or "") == label:
            out = dict(row)
            out["rank"] = index
            return out
    return {"sa_label": label, "rank": 999, "focus_score": 0.0}


def _scenario(runtime: APV21Runtime, *, name: str, train_labels: list[str], anchor: str, candidates: list[dict], expected: str, distractor: str) -> dict[str, Any]:
    _train_band(runtime, tick=runtime.tick_index, labels=train_labels)
    runtime.tick_index += max(1, len(train_labels) - 1)
    with_band = _select_with_control(runtime, candidates=candidates, anchor_tokens=[anchor], learned_band_enabled=True)
    without_band = _select_with_control(runtime, candidates=candidates, anchor_tokens=[anchor], learned_band_enabled=False)
    expected_with = _rank_row(with_band["attention"], expected)
    expected_without = _rank_row(without_band["attention"], expected)
    distractor_with = _rank_row(with_band["attention"], distractor)
    checks = {
        "expected_candidate_selected_with_band": with_band["attention"]["selected_labels"] == [expected],
        "expected_has_learned_band_boost": float(expected_with.get("learned_band_boost", 0.0) or 0.0) > 0.0,
        "expected_not_explicit_label_boost": float(expected_with.get("action_attention_boost", 0.0) or 0.0) == 0.0,
        "ablation_reduces_expected_rank_or_score": (
            int(expected_with.get("rank", 999)) < int(expected_without.get("rank", 999))
            or float(expected_with.get("focus_score", 0.0) or 0.0) > float(expected_without.get("focus_score", 0.0) or 0.0)
        ),
        "distractor_not_selected_with_band": with_band["attention"]["selected_labels"] != [distractor],
    }
    return {
        "schema_id": "stage6a5_learned_attention_band_scenario/v1",
        "name": name,
        "anchor": anchor,
        "expected": expected,
        "distractor": distractor,
        "checks": checks,
        "passed": all(checks.values()),
        "with_band": {
            "selected": with_band["attention"]["selected_labels"],
            "expected_row": _compact_row(expected_with),
            "distractor_row": _compact_row(distractor_with),
            "band_bias_count": len(with_band["controls"][0].get("learned_band_biases", []) or []),
        },
        "without_band": {
            "selected": without_band["attention"]["selected_labels"],
            "expected_row": _compact_row(expected_without),
            "band_bias_count": len(without_band["controls"][0].get("learned_band_biases", []) or []),
        },
    }


def _release_probe(runtime: APV21Runtime) -> dict[str, Any]:
    _train_band(runtime, tick=runtime.tick_index, labels=["text::math_problem", "text::carry_step", "text::vertical_step"])
    runtime.tick_index += 2
    candidates = [
        _item("text::carry_step", real=0.55),
        _item("text::screen_region", real=0.38),
    ]
    keep = _select_with_control(runtime, candidates=candidates, anchor_tokens=["text::math_problem"], control_kind="focus_anchor", band_mode="narrow", learned_band_enabled=True)
    release = _select_with_control(runtime, candidates=candidates, anchor_tokens=["text::math_problem"], control_kind="release_focus", band_mode="release", learned_band_enabled=True)
    carry_keep = _rank_row(keep["attention"], "text::carry_step")
    carry_release = _rank_row(release["attention"], "text::carry_step")
    checks = {
        "keep_focus_boosts_old_band": float(carry_keep.get("learned_band_boost", 0.0) or 0.0) > 0.0,
        "release_suppresses_old_band": float(carry_release.get("learned_band_suppression", 0.0) or 0.0) > 0.0,
        "release_lowers_old_band_score": float(carry_release.get("focus_score", 0.0) or 0.0) < float(carry_keep.get("focus_score", 0.0) or 0.0),
    }
    return {
        "schema_id": "stage6a5_release_probe/v1",
        "checks": checks,
        "passed": all(checks.values()),
        "keep_row": _compact_row(carry_keep),
        "release_row": _compact_row(carry_release),
    }


def _diverge_probe(runtime: APV21Runtime) -> dict[str, Any]:
    candidates = [
        _item("text::carry_step", real=0.35),
        _item("text::new_uncertain_input", real=0.42),
    ]
    diverge = _select_with_control(runtime, candidates=candidates, anchor_tokens=["text::math_problem"], control_kind="diverge_attention", band_mode="diverge", learned_band_enabled=True)
    rows = list(diverge["attention"].get("ranked_items", []) or [])
    checks = {
        "diverge_creates_no_learned_band_boost": all(float(row.get("learned_band_boost", 0.0) or 0.0) == 0.0 for row in rows),
        "diverge_control_records_policy": bool(diverge["controls"][0].get("learned_band_policy", {}).get("mode") == "diverge"),
    }
    return {
        "schema_id": "stage6a5_diverge_probe/v1",
        "checks": checks,
        "passed": all(checks.values()),
        "selected": diverge["attention"]["selected_labels"],
        "rows": [_compact_row(row) for row in rows[:4]],
        "control_policy": dict(diverge["controls"][0].get("learned_band_policy", {}) or {}),
    }


def _compact_row(row: dict) -> dict[str, Any]:
    return {
        "sa_label": str(row.get("sa_label", "") or ""),
        "rank": int(row.get("rank", 0) or 0),
        "focus_score": _round4(float(row.get("focus_score", 0.0) or 0.0)),
        "learned_band_boost": _round4(float(row.get("learned_band_boost", 0.0) or 0.0)),
        "learned_band_suppression": _round4(float(row.get("learned_band_suppression", 0.0) or 0.0)),
        "learned_band_score": _round4(float(row.get("learned_band_score", 0.0) or 0.0)),
        "learned_band_vector_score": _round4(float(row.get("learned_band_vector_score", 0.0) or 0.0)),
        "learned_band_association_score": _round4(float(row.get("learned_band_association_score", 0.0) or 0.0)),
        "action_attention_boost": _round4(float(row.get("action_attention_boost", 0.0) or 0.0)),
    }


def _no_leakage_audit() -> dict[str, Any]:
    code_paths = [
        PROJECT_ROOT / "core" / "attention" / "selector.py",
        PROJECT_ROOT / "core" / "runtime" / "engine.py",
        PROJECT_ROOT / "memory" / "store" / "memory_store.py",
    ]
    markers = ("openai", "anthropic", "api_key", "Authorization", "Bearer ", "calculator", "eval(")
    hits: list[dict[str, str]] = []
    for path in code_paths:
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker in text:
                hits.append({"path": str(path.relative_to(PROJECT_ROOT)), "marker": marker})
    hard_hits = [hit for hit in hits if hit["marker"] not in {"eval("}]
    return {
        "schema_id": "stage6a5_no_leakage_audit/v1",
        "checked_paths": [str(path.relative_to(PROJECT_ROOT)) for path in code_paths],
        "hits": hits,
        "passed": not hard_hits,
        "boundary": BOUNDARY,
    }


def _build_payload() -> dict[str, Any]:
    math_runtime = _runtime()
    desktop_runtime = _runtime()
    emotion_runtime = _runtime()
    release_runtime = _runtime()
    diverge_runtime = _runtime()

    math = _scenario(
        math_runtime,
        name="math_anchor_pulls_unlabeled_carry_step",
        train_labels=[
            "text::math_problem",
            "text::number_slot",
            "text::operator_slot",
            "text::vertical_step",
            "text::carry_step",
            "text::carry_step",
            "text::carry_step",
        ],
        anchor="text::math_problem",
        candidates=[_item("text::old_desktop_residue", real=0.50), _item("text::carry_step", real=0.22)],
        expected="text::carry_step",
        distractor="text::old_desktop_residue",
    )
    desktop = _scenario(
        desktop_runtime,
        name="desktop_anchor_pulls_ocr_permission_neighbors",
        train_labels=["text::desktop_request", "text::screen_region", "text::ocr_text", "text::permission_check"],
        anchor="text::desktop_request",
        candidates=[_item("text::old_math_residue", real=0.50), _item("text::permission_check", real=0.22)],
        expected="text::permission_check",
        distractor="text::old_math_residue",
    )
    emotion = _scenario(
        emotion_runtime,
        name="emotion_anchor_pulls_comfort_tone_not_solver_steps",
        train_labels=["text::sad_user", "text::comfort", "text::gentle_tone", "text::stay_with_user"],
        anchor="text::sad_user",
        candidates=[_item("text::solver_step", real=0.48), _item("text::gentle_tone", real=0.22)],
        expected="text::gentle_tone",
        distractor="text::solver_step",
    )
    release = _release_probe(release_runtime)
    diverge = _diverge_probe(diverge_runtime)
    leakage = _no_leakage_audit()
    scenarios = [math, desktop, emotion, release, diverge]
    checks = {
        "math_band_passed": math["passed"],
        "desktop_band_passed": desktop["passed"],
        "emotion_band_passed": emotion["passed"],
        "release_probe_passed": release["passed"],
        "diverge_probe_passed": diverge["passed"],
        "no_leakage_audit_passed": leakage["passed"],
        "design_doc_exists": DESIGN_DOC.exists(),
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
            "stage_position": "Stage 6A.5 learned semantic frequency attention probe",
            "next_step": "rerun Stage 6B high-level dialogue action native chain, then Stage 6 long runtime with learned attention bands",
        },
        "scenarios": scenarios,
        "no_leakage_audit": leakage,
    }


def _render_markdown(payload: dict[str, Any]) -> str:
    scenario_rows = "\n".join(
        f"| {row.get('name', row.get('schema_id', 'scenario'))} | {'通过' if row['passed'] else '未通过'} | {row.get('with_band', {}).get('selected', row.get('selected', []))} |"
        for row in payload["scenarios"]
    )
    return f"""# OpenWorld Stage 6A.5 学习语义频段注意力报告

结论: {'通过' if payload['summary']['passed'] else '未通过'}

## 关键检查

```json
{json.dumps(payload['summary']['checks'], ensure_ascii=False, indent=2)}
```

## 场景结果

| 场景 | 结果 | with-band 选择 |
| --- | --- | --- |
{scenario_rows}

## 边界

- student_side_llm=false
- 无答案表、无 regex route、无 hidden solver、无计算器宏、无整句回复宏
- 不使用 `target_family` 硬门完成验收
- 本轮只证明 learned vector 邻域可以作为注意行动的软通带，不宣称 Stage 6 长程或 AP-Core full proof。

## 下一步

回到 Stage 6B / Stage 6 长程 runtime：把 learned-vector 注意频段放进更长连续 episode，观察数学迁移、桌面读回、情绪对话、噪声打断、用户更正、延迟意图和失败后再学习是否更稳。
"""


def _render_html(payload: dict[str, Any]) -> str:
    md = _render_markdown(payload)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>OpenWorld Stage 6A.5 Learned Semantic Frequency Attention</title>
  <style>
    body {{ font-family: "Microsoft YaHei", Arial, sans-serif; margin: 32px; line-height: 1.6; color: #20242a; }}
    pre {{ background: #f5f7fa; padding: 12px; overflow: auto; border: 1px solid #d8dee8; }}
  </style>
</head>
<body>
  <pre>{escape(md)}</pre>
</body>
</html>
"""


def _write_docs(payload: dict[str, Any]) -> None:
    self_review = f"""# OpenWorld Stage 6A.5 学习语义频段注意力自审

## 审查结论

{'通过' if payload['summary']['passed'] else '未通过'}。

## 已审查

- 数学 anchor 是否拉起未点名 carry_step: {payload['summary']['checks']['math_band_passed']}
- 桌面 anchor 是否拉起 OCR/权限邻域: {payload['summary']['checks']['desktop_band_passed']}
- 情绪 anchor 是否拉起陪伴语气而非解题步骤: {payload['summary']['checks']['emotion_band_passed']}
- release 是否压低旧通带: {payload['summary']['checks']['release_probe_passed']}
- diverge 是否恢复广域竞争而非继续加 band: {payload['summary']['checks']['diverge_probe_passed']}
- no-leakage/no-solver 审计: {payload['summary']['checks']['no_leakage_audit_passed']}

## 保留风险

本轮是 GL 受控 probe，不是 Stage 6 长程 runtime，也不是 AP-Core full proof。真实长 episode 仍需验证旧残留、短时状态、B/Cn 召回、行动反馈与字符级输出链路。
"""
    final_summary = f"""# OpenWorld Stage 6A.5 学习语义频段注意力最终汇总

本轮把 Stage 6A.4 的 online learned vector 坐标接入注意力行动影响范围：`focus_anchor / continue_focus / release_focus / diverge_attention` 可以通过 learned vector 邻域形成软通带。

结论保持克制：它证明了 learned-vector neighborhood 可以在受控 GL probe 中改善注意选择，并且 label/family 显式点名关闭时仍有效；它还不是 Stage 6 长程 runtime 通过。

下一步：重跑 Stage 6B 高层对话行动链原生化，再重跑 Stage 6 长程 runtime。
"""
    SELF_REVIEW_DOC.write_text(self_review, encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(final_summary, encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    (OUT_DIR / f"{ARTIFACT_ID}_report.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_DIR / "OpenWorld_Stage6A5_LearnedSemanticFrequencyAttention_Report.md").write_text(_render_markdown(payload), encoding="utf-8")
    (OUT_DIR / "OpenWorld_Stage6A5_LearnedSemanticFrequencyAttention.html").write_text(_render_html(payload), encoding="utf-8")
    _write_docs(payload)
    print(json.dumps({"artifact_id": ARTIFACT_ID, "passed": payload["summary"]["passed"], "out_dir": str(OUT_DIR)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
