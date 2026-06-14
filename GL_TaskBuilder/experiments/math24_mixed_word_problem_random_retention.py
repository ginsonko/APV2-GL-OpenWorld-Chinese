from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math10_two_digit_vertical_multiplication import FORBIDDEN_PACKAGE_TERMS, _teacher_off_signal
from experiments.math21_division_word_problem_verification import _count_list_events, _round4
from experiments.math23_mixed_word_problem_bridge import (
    BAD_ENCODING_MARKERS,
    RELATION_LABELS,
    SECRET_PREFIX_MARKER,
    Math23ExperiencePackage,
    MixedBridgeCase,
    _ensure_packages,
    _feeling_factory,
    _generate_cases,
    _html_escape,
    _round_summaries,
    _run_case,
    _source_prompts,
    run_math23_mixed_word_problem_bridge,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math24_mixed_word_problem_random_retention"
MATH23_PACKAGE = ROOT / "experiments" / "math23_mixed_word_problem_bridge" / "math23_skill_experience_package_v23.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math24_mixed_word_problem_random_retention_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math24_mixed_word_problem_random_retention_self_review_20260603.md"
ROADMAP_DOC = ROOT / "docs" / "ColdSave_PostMath24_openworld_skill_roadmap_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math24_mixed_word_problem_random_retention_landing_report_20260603.md"


class Math24ExperiencePackage:
    def __init__(self, sources: dict[str, dict]) -> None:
        self.schema_id = "math_skill_experience_package/v24"
        self.policy = "mixed_word_problem_random_retention_process_trace_only_not_solver"
        self.sources = sources
        self.inherited_event_count = sum(_count_list_events(row["payload"]) for row in sources.values())
        self.practice_events: list[dict] = []
        self.reading_events: list[dict] = []
        self.operation_sequence_events: list[dict] = []
        self.calculation_events: list[dict] = []
        self.verification_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: MixedBridgeCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "math24_teacher_off_mixed_word_problem_random_retention_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "category": case.category,
                "prompt": case.prompt,
                "expected_relation": case.relation,
                "initial_relation": result["initial_relation"],
                "final_relation": result["final_relation"],
                "operation_sequence": result["operation_sequence"],
                "equation_plan": result["equation_plan"],
                "first_answer": result["first_answer"],
                "submitted_answer": result["submitted_answer"],
                "final_answer": result["final_answer"],
                "final_answer_text": result["final_answer_text"],
                "verification_route": result["verification_route"],
                "first_correct": result["first_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "retention_stage": "long_random_stream_after_math23_bridge",
                "storage_policy": "mixed_word_problem_random_retention_process_trace_only_not_lookup",
            }
        )
        self.reading_events.extend(result["reading_events"])
        self.operation_sequence_events.append(result["operation_sequence_event"])
        self.calculation_events.extend(result["calculation_events"])
        self.verification_events.append(result["verification_event"])
        self.feeling_events.append(result["feeling_trace"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.method_retention_events.extend(
            [
                {
                    **event,
                    "event_type": str(event.get("event_type", "")).replace("math23_", "math24_"),
                    "source_process": "Math-23 mixed word-problem bridge trace",
                }
                for event in result["method_retention_events"]
            ]
        )

    def mastery_summary(self) -> dict:
        practice_count = len(self.practice_events)
        first_correct = sum(1 for row in self.practice_events if row.get("first_correct"))
        submitted_correct = sum(1 for row in self.practice_events if row.get("submitted_correct"))
        final_correct = sum(1 for row in self.practice_events if row.get("final_correct"))
        pre = sum(1 for row in self.practice_events if row.get("pre_submit_revised"))
        post = sum(1 for row in self.practice_events if row.get("post_feedback_revised"))
        reward_count = sum(1 for row in self.feedback_events if float(row.get("reward", 0.0) or 0.0) > 0.0)
        punishment_count = sum(1 for row in self.feedback_events if float(row.get("punishment", 0.0) or 0.0) > 0.0)
        new_event_count = (
            practice_count
            + len(self.reading_events)
            + len(self.operation_sequence_events)
            + len(self.calculation_events)
            + len(self.verification_events)
            + len(self.feeling_events)
            + len(self.revision_events)
            + len(self.feedback_events)
            + len(self.commit_events)
            + len(self.method_retention_events)
            + len(self.round_summaries)
        )
        return {
            "practice_count": practice_count,
            "first_correct_count": first_correct,
            "submitted_correct_count": submitted_correct,
            "final_correct_count": final_correct,
            "first_correct_rate": _round4(first_correct / practice_count) if practice_count else 0.0,
            "submitted_correct_rate": _round4(submitted_correct / practice_count) if practice_count else 0.0,
            "final_correct_rate": _round4(final_correct / practice_count) if practice_count else 0.0,
            "pre_submit_revision_count": pre,
            "post_feedback_revision_count": post,
            "reading_event_count": len(self.reading_events),
            "operation_sequence_event_count": len(self.operation_sequence_events),
            "calculation_event_count": len(self.calculation_events),
            "verification_event_count": len(self.verification_events),
            "feeling_event_count": len(self.feeling_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
            "reward_count": reward_count,
            "punishment_count": punishment_count,
            "commit_event_count": len(self.commit_events),
            "method_retention_event_count": len(self.method_retention_events),
            "round_summary_count": len(self.round_summaries),
            "inherited_event_count": int(self.inherited_event_count),
            "new_event_count": int(new_event_count),
            "cumulative_event_count": int(self.inherited_event_count + new_event_count),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 Math-24 mixed word-problem random retention",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_packages": {
                key: {
                    "path": value["path"],
                    "schema_id": value["payload"].get("schema_id"),
                    "policy": value["payload"].get("policy"),
                }
                for key, value in self.sources.items()
            },
            "inherited_event_count": self.inherited_event_count,
            "math24_practice_events": self.practice_events,
            "math24_reading_events": self.reading_events,
            "math24_operation_sequence_events": self.operation_sequence_events,
            "math24_calculation_events": self.calculation_events,
            "math24_verification_events": self.verification_events,
            "math24_feeling_events": self.feeling_events,
            "math24_revision_events": self.revision_events,
            "math24_feedback_events": self.feedback_events,
            "math24_commit_events": self.commit_events,
            "math24_method_retention_events": self.method_retention_events,
            "math24_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "Math-23 bridge -> longer teacher-off random stream -> no-answer feedback repair -> retention curve",
                "not_a_solver": "stores mixed word-problem practice curves and process traces, not a problem-answer lookup table",
                "teacher_role": "teacher-off probes only provide text; feedback has no answer payload",
                "expression_sentence_source": "最终答案句式仍由受控表达行动模板渲染; AP 贡献关系选择、操作序列、计算结果、验算和修订 trace。",
                "why_long_retention_matters": "single success can be a narrow demonstration; a long random stream shows whether the process route becomes more stable over time",
                "future_route_after_math24": "equation prebricks, larger common-sense/language curriculum, visual text reading, then safe desktop-control training",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math24_sources() -> dict[str, dict]:
    sources = _ensure_packages()
    if not MATH23_PACKAGE.exists():
        run_math23_mixed_word_problem_bridge(output_dir=MATH23_PACKAGE.parent)
    sources["math23"] = {
        "path": str(MATH23_PACKAGE.resolve()),
        "exists": MATH23_PACKAGE.exists(),
        "payload": json.loads(MATH23_PACKAGE.read_text(encoding="utf-8")),
    }
    return sources


def _math24_cases(blocked_prompts: set[str]) -> list[MixedBridgeCase]:
    cases = []
    for case in _generate_cases(blocked_prompts, seed=2403, round_count=12):
        case_id = str(case.case_id).replace("math23_", "math24_", 1)
        cases.append(replace(case, case_id=case_id))
    return cases


def _persist_package(package: Math24ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "math24_skill_experience_package_v24.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math24_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _rate(rows: list[dict], key: str) -> float:
    return _round4(sum(1 for row in rows if row.get(key)) / len(rows)) if rows else 0.0


def _build_payload(output_root: Path) -> dict:
    sources = _ensure_math24_sources()
    package = Math24ExperiencePackage(sources)
    blocked = _source_prompts(*(row["payload"] for row in sources.values()))
    factory = _feeling_factory()
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(_math24_cases(blocked))]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    relation_counts = {relation: sum(1 for case in cases if case["expected_relation"] == relation) for relation in sorted({case["expected_relation"] for case in cases})}
    category_counts = {category: sum(1 for case in cases if case["category"] == category) for category in sorted({case["category"] for case in cases})}
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    repaired_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    two_step_cases = [case for case in cases if case["is_two_step"]]
    gap_cases = [case for case in cases if case["is_evidence_gap"]]
    required_trace = {
        "perceive_mixed_word_problem_bridge_prompt",
        "math23_read_sentence_keep_story_quantities",
        "math23_compete_relation_and_operation_sequence",
        "math23_call_retained_arithmetic_process",
        "math23_verify_mixed_word_problem_solution",
        "derive_mixed_word_problem_bridge_feelings",
        "math23_commit_mixed_word_problem_answer",
    }
    philosophy_guardrails = [
        "通用为主: Math-24 只延长 Math-23 过程链, 不新增 AP 核心求解器。",
        "teacher-off: 探测输入只有受控中文应用题文本, 不给状态提示、行动参数或答案。",
        "no-answer feedback: 惩罚反馈 answer_payload 始终为空, 只作为回读、重算、重竞争的软偏置。",
        "all-SA: 文本、数量、关系、操作序列、计算步骤、验算、认知感受、奖惩和 commit 都作为状态场材料。",
        "not a lookup: 技能包保存过程 trace、曲线和反馈事件, 不保存题目答案表。",
        "bounded claim: 本轮证明受控混合应用题长随机保持, 不宣称任意自然语言数学或开放世界解题。",
    ]
    serialized = json.dumps({"cases": cases, "package": package_payload, "round_summaries": round_summaries, "guardrails": philosophy_guardrails}, ensure_ascii=False) + package_text
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "post_math24_roadmap_cold_save_exists": ROADMAP_DOC.exists(),
        "source_packages_loaded": all(row["exists"] for row in sources.values()),
        "source_math23_bridge_loaded": sources["math23"]["payload"].get("schema_id") == "math_skill_experience_package/v23"
        and sources["math23"]["payload"].get("policy") == "mixed_word_problem_bridge_process_trace_only_not_solver",
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "mixed_word_problem_random_retention_process_trace_only_not_solver",
        "case_count_at_least_144": len(cases) >= 144,
        "round_count_at_least_12": len(round_summaries) >= 12,
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_answers_correct": all(case["final_correct"] for case in cases),
        "new_prompts_not_source_copies": not any(case["prompt"] in blocked for case in cases),
        "relation_families_covered": len(relation_counts) >= 12 and all(count >= 10 for count in relation_counts.values()),
        "two_step_cases_covered": len(two_step_cases) >= 48,
        "evidence_gap_restraint_covered": len(gap_cases) >= 12 and all(case["final_answer"]["result"] is None for case in gap_cases),
        "operation_sequences_visible": all(case["operation_sequence"] for case in cases),
        "calculation_process_visible": all(case["calculation_events"] for case in cases),
        "verification_routes_visible": all(case["verification_route"] for case in cases),
        "early_slips_present": round_summaries[0]["first_correct_rate"] <= 0.60 and len(repaired_cases) >= 24,
        "first_correct_rate_improves": _rate(second_half, "first_correct") > _rate(first_half, "first_correct")
        and round_summaries[-1]["first_correct_rate"] > round_summaries[0]["first_correct_rate"],
        "late_first_correct_is_high": round_summaries[-1]["first_correct_rate"] >= 0.90 and _rate(second_half, "first_correct") >= 0.90,
        "revision_count_declines": round_summaries[0]["revision_count"] > round_summaries[-1]["revision_count"],
        "post_feedback_repairs_present": len(post_feedback_cases) >= 24,
        "post_feedback_has_no_answer_payload": all(
            event.get("answer_payload") is None
            for case in post_feedback_cases
            for event in case["feedback_events"]
            if event["event_type"] == "punishment_feedback"
        ),
        "cases_have_required_bridge_trace": all(required_trace.issubset(set(case["event_types"])) for case in cases),
        "uses_retention_and_cognitive_feeling": "math24_retain_mixed_problem_operation_sequence" in serialized
        and "temporal_applicability_weighted_process_memory" in serialized
        and "repair_readiness" in serialized,
        "package_is_process_not_lookup": package_payload["policy"] == "mixed_word_problem_random_retention_process_trace_only_not_solver"
        and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "philosophy_terms_present": all(term in serialized for term in ("all-SA", "teacher-off", "no-answer feedback", "not a lookup", "bounded claim")),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in serialized and "\ufffd" not in serialized and all(marker not in serialized for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-24 混合应用题长随机保持实验",
        "purpose": "Math-24 继承 Math-23 的混合应用题桥接经验包, 用 12 轮 144 题 teacher-off 随机流验证读题、操作序列、计算、验算、修订和 commit 是否越练越稳。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "roadmap_doc": str(ROADMAP_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "source_packages": {key: {"path": value["path"], "schema_id": value["payload"].get("schema_id"), "policy": value["payload"].get("policy")} for key, value in sources.items()},
        "philosophy_guardrails": philosophy_guardrails,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "experience_package": package_payload,
        "persistence": persistence,
        "category_counts": category_counts,
        "relation_counts": relation_counts,
        "plain_explanation": {
            "for_beginner": "这一步像孩子已经会做一类混合应用题后, 继续随机刷更长一组题: 早期会读错、算错或漏步骤, 反馈后回读重算; 后面同一条过程越来越顺。",
            "what_bot_outputs": "每道题保留题目、关系选择、操作序列、列式计划、计算步骤、验算路线、认知感受、修订原因和最终答案文本。",
            "why_it_is_not_template_only": "答案句式仍由受控表达行动渲染, 但句子里的关系、操作序列、数字结果、余数、验算和是否等待补证据来自过程 trace。",
            "bounded_claim": "本轮证明受控混合应用题长随机保持与反馈修订曲线, 不是任意自然语言数学能力。",
        },
        "repair_explanation": {
            "pre_submit": "提交前修订来自题意冲突、操作顺序压力、计算不闭合或验算不闭合。",
            "post_feedback": "提交后修订来自无答案惩罚反馈; 惩罚只提高回读、重选操作序列、重算和验算的后继偏置。",
            "curve": "随着轮次推进, 首次正确率上升, 修订次数下降, 说明保留的是过程把握感和方法链稳定性, 不是一次性答案。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 2403,
            "round_count": len(round_summaries),
            "practice_count": len(cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "first_correct_count": sum(1 for case in cases if case["first_correct"]),
            "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
            "revision_count": len(repaired_cases),
            "post_feedback_revision_count": len(post_feedback_cases),
            "evidence_gap_case_count": len(gap_cases),
            "two_step_case_count": len(two_step_cases),
            "relation_family_count": len(relation_counts),
            "first_half_first_correct_rate": _rate(first_half, "first_correct"),
            "second_half_first_correct_rate": _rate(second_half, "first_correct"),
            "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
            "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
            "first_round_revision_count": round_summaries[0]["revision_count"],
            "last_round_revision_count": round_summaries[-1]["revision_count"],
            "experience_package_path": persistence["path"],
            "next_step": "Math-25",
        },
        "recommendation": {
            "next_step": "Math-25",
            "reason": "混合应用题长随机保持已经稳定后, 更自然的下一步是先做一元一次方程/列方程前置积木, 再继续扩展常识、视觉识字和桌面控制路线。",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        "<tr>"
        f"<td>R{int(row['round_index']) + 1}</td><td>{row['case_count']}</td>"
        f"<td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td>"
        f"<td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td><td>{row['two_step_count']}</td><td>{row['evidence_gap_count']}</td>"
        "</tr>"
        for row in payload.get("round_summaries", [])
    )
    cards = []
    interesting = [case for case in payload.get("practice_cases", []) if case.get("post_feedback_revised")][:6]
    interesting += [case for case in payload.get("practice_cases", []) if not case.get("post_feedback_revised") and int(case.get("round_index", 0)) >= 8][:6]
    for case in interesting[:12]:
        trace = " -> ".join(str(event.get("event_type")) for event in list(case.get("trace", []) or [])[:15])
        steps = "".join(f"<li>{_html_escape(step.get('operation'))}: {_html_escape(step.get('result', step.get('quotient')))}</li>" for step in case.get("calculation_events", []))
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case.get('case_id'))}</h3>"
            f"<p class='prompt'>{_html_escape(case.get('prompt'))}</p>"
            f"<p>关系: <code>{_html_escape(case.get('final_relation'))}</code> | 列式: <b>{_html_escape(case.get('equation_plan'))}</b></p>"
            f"<ol>{steps}</ol>"
            f"<p>答案: {_html_escape(case.get('final_answer_text'))}</p>"
            f"<p>验算: <code>{_html_escape(case.get('verification_route'))}</code></p>"
            f"<p>修订: pre={_html_escape(case.get('pre_submit_revised'))}, post={_html_escape(case.get('post_feedback_revised'))}</p>"
            f"<p>认知感受: <code>{_html_escape(case.get('feeling_channels'))}</code></p>"
            f"<p class='trace'>{_html_escape(trace)}</p>"
            "</article>"
        )
    guardrails = "".join(f"<li>{_html_escape(row)}</li>" for row in payload.get("philosophy_guardrails", []))
    pass_rows = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary.get("pass_conditions", {}).items())
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 Math-24 混合应用题长随机保持</title>
<style>
body {{ margin:0; font-family: Arial, "Microsoft YaHei", sans-serif; background:#f6f7fb; color:#17202a; }}
header {{ padding:34px 44px 28px; background:#eef4f6; border-bottom:1px solid #d9e2ec; }}
h1 {{ margin:0 0 10px; font-size:34px; letter-spacing:0; }}
.lead {{ max-width:1100px; color:#4d5e6c; line-height:1.65; }}
.metrics {{ display:grid; grid-template-columns:repeat(5,minmax(150px,1fr)); gap:12px; margin-top:22px; }}
.metric {{ background:white; border:1px solid #d9e2ec; border-radius:8px; padding:14px; color:#546678; }}
.metric b {{ display:block; margin-top:8px; font-size:24px; color:#176b56; }}
main {{ padding:26px 44px 54px; }}
.panel {{ background:white; border:1px solid #d9e2ec; border-radius:8px; padding:22px; margin-bottom:20px; }}
h2 {{ margin:0 0 12px; font-size:22px; }}
table {{ border-collapse:collapse; width:100%; font-size:14px; }}
th,td {{ border-bottom:1px solid #e7edf3; padding:9px 8px; text-align:left; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(330px,1fr)); gap:14px; }}
.card {{ border:1px solid #d9e2ec; border-radius:8px; padding:15px; background:#fbfcfe; }}
.card h3 {{ margin:0 0 8px; font-size:17px; }}
.prompt {{ font-weight:600; line-height:1.5; }}
.trace {{ font-size:12px; color:#64748b; line-height:1.5; }}
code,pre {{ background:#eef4f6; border-radius:6px; padding:2px 5px; }}
pre {{ overflow:auto; padding:14px; }}
li.true {{ color:#176b56; }}
li.false {{ color:#a23b3b; }}
@media (max-width:800px) {{ .metrics {{ grid-template-columns:1fr; }} header,main {{ padding-left:20px; padding-right:20px; }} }}
</style>
</head>
<body>
<header>
  <h1>APV2.1 Math-24 混合应用题长随机保持实验</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">teacher-off 题<b>{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">首次正确率<b>{_html_escape(summary.get('first_half_first_correct_rate'))} -> {_html_escape(summary.get('second_half_first_correct_rate'))}</b></div>
    <div class="metric">修订下降<b>{_html_escape(summary.get('first_round_revision_count'))} -> {_html_escape(summary.get('last_round_revision_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_bot_outputs'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_template_only'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('bounded_claim'))}</p></section>
  <section class="panel"><h2>它是怎么变稳的</h2><p>{_html_escape(payload.get('repair_explanation', {}).get('pre_submit'))}</p><p>{_html_escape(payload.get('repair_explanation', {}).get('post_feedback'))}</p><p>{_html_escape(payload.get('repair_explanation', {}).get('curve'))}</p></section>
  <section class="panel"><h2>Round 曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后</th><th>两步</th><th>缺证据</th></tr></thead><tbody>{round_rows}</tbody></table></section>
  <section class="panel"><h2>典型错例与稳定后样例</h2><div class="grid">{''.join(cards)}</div></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('experience_package', {}).get('mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>验收条件</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-24 混合应用题长随机保持实验",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- teacher-off 题: {summary.get('practice_count')}",
        f"- 轮次: {summary.get('round_count')}",
        f"- 关系族数量: {summary.get('relation_family_count')}",
        f"- 缺证据 / 两步题: {summary.get('evidence_gap_case_count')} / {summary.get('two_step_case_count')}",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 首次正确 / 提交正确: {summary.get('first_correct_count')} / {summary.get('submitted_correct_count')}",
        f"- 修订 / 反馈后修订: {summary.get('revision_count')} / {summary.get('post_feedback_revision_count')}",
        f"- first-correct 前半/后半: {summary.get('first_half_first_correct_rate')} -> {summary.get('second_half_first_correct_rate')}",
        f"- 第一轮/最后一轮 first-correct: {summary.get('first_round_first_correct_rate')} -> {summary.get('last_round_first_correct_rate')}",
        f"- 第一轮/最后一轮修订: {summary.get('first_round_revision_count')} -> {summary.get('last_round_revision_count')}",
        f"- 经验包: `{summary.get('experience_package_path')}`",
        f"- 经验包策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_bot_outputs", "")),
        "",
        str(payload.get("plain_explanation", {}).get("why_it_is_not_template_only", "")),
        "",
        str(payload.get("plain_explanation", {}).get("bounded_claim", "")),
        "",
        "## 它是怎么变稳的",
        "",
        str(payload.get("repair_explanation", {}).get("pre_submit", "")),
        "",
        str(payload.get("repair_explanation", {}).get("post_feedback", "")),
        "",
        str(payload.get("repair_explanation", {}).get("curve", "")),
        "",
        "## 关系族概览",
        "",
        "```json",
        json.dumps(payload.get("relation_counts", {}), ensure_ascii=False, indent=2),
        "```",
        "",
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in payload.get("philosophy_guardrails", []))
    lines.extend(["", "## Round 曲线", "", "| Round | 题数 | 首次正确 | 提交正确 | 最终正确 | 修订 | 反馈后 | 两步 | 缺证据 |", "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for row in payload.get("round_summaries", []):
        lines.append(f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['submitted_correct_rate']} | {row['final_correct_rate']} | {row['revision_count']} | {row['post_feedback_revision_count']} | {row['two_step_count']} | {row['evidence_gap_count']} |")
    lines.extend(["", "## 典型题目"])
    for case in list(payload.get("practice_cases", []) or [])[:18]:
        lines.extend(
            [
                f"### {case.get('case_id')}",
                f"- 题目: {case.get('prompt')}",
                f"- 关系: `{case.get('final_relation')}`",
                f"- 列式计划: `{case.get('equation_plan')}`",
                f"- 操作序列: `{case.get('operation_sequence')}`",
                f"- 最终答案: {case.get('final_answer_text')}",
                f"- 验算路线: `{case.get('verification_route')}`",
                f"- 修订: pre={case.get('pre_submit_revised')}, post={case.get('post_feedback_revised')}",
                f"- 认知感受: `{case.get('feeling_channels')}`",
                "- calculation steps:",
            ]
        )
        for event in case.get("calculation_events", []):
            lines.append(f"  - {event.get('operation')}: inputs={event.get('inputs')}, result={event.get('result', event.get('quotient'))}, remainder={event.get('remainder')}")
        lines.append("- tick trace:")
        for event in list(case.get("trace", []) or [])[:24]:
            lines.append(f"  - tick {event.get('tick')}: {event.get('event_type')}")
        lines.append("")
    lines.extend(["## 经验包摘要", "", "```json", json.dumps(payload.get("experience_package", {}).get("mastery_summary", {}), ensure_ascii=False, indent=2), "```", "", "## 后续能力规划"])
    lines.extend(
        [
            "- Math-25: 一元一次方程和列方程前置积木。",
            "- CommonSense/Lang: 常识、生活物体、多模态日常语言和真实对话质量评估。",
            "- OCR/Reading: 图片中文字识别与视觉焦点读字。",
            "- DesktopPet: 安全软沙箱里的桌面识别、鼠标键盘动作反馈和兴趣驱动浏览。",
        ]
    )
    lines.extend(["", "## 验收条件"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", f"{payload.get('recommendation', {}).get('next_step')}: {payload.get('recommendation', {}).get('reason')}"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f6f7fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    small_font = _summary_font(17)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill="#eef4f6")
    draw.text((44, 26), "APV2.1 Math-24 混合应用题长随机保持", fill="#17202a", font=title_font)
    draw.text((46, 78), "144 题 teacher-off 随机流: 读题 -> 操作序列 -> 计算 -> 验算 -> 修订 -> commit", fill="#4d5e6c", font=small_font)
    y = 140
    for row in list(payload.get("round_summaries", []) or [])[:12]:
        x0 = 34 + int(row["round_index"]) * 102
        draw.rounded_rectangle((x0, y, x0 + 92, y + 136), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 10, y + 14), f"R{int(row['round_index']) + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 10, y + 45), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 10, y + 75), f"final {row['final_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 10, y + 105), f"rev {row['revision_count']}", fill="#34495d", font=small_font)
    y = 330
    samples = [case for case in payload.get("practice_cases", []) if case.get("post_feedback_revised")][:3]
    samples += [case for case in payload.get("practice_cases", []) if int(case.get("round_index", 0)) >= 8][:3]
    for case in samples[:6]:
        draw.rounded_rectangle((70, y, 1210, y + 48), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"{case.get('prompt')[:40]} -> {case.get('equation_plan')} -> {case.get('final_answer_text')}"
        draw.text((90, y + 14), text, fill="#17202a", font=small_font)
        y += 56
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | first={summary.get('first_half_first_correct_rate')}->{summary.get('second_half_first_correct_rate')} | rev={summary.get('first_round_revision_count')}->{summary.get('last_round_revision_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math24_mixed_word_problem_random_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math24_mixed_word_problem_random_retention_latest.json",
        "html": output_root / "APV21_Math24_mixed_word_problem_random_retention.html",
        "markdown": output_root / "APV21_Math24_mixed_word_problem_random_retention.md",
        "summary_png": output_root / "APV21_Math24_summary.png",
        "final_report": output_root / "MATH24_FINAL_REPORT.md",
        "experience_package": output_root / "math24_skill_experience_package_v24.json",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    FINAL_REPORT_DOC.write_text(markdown, encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_math24_mixed_word_problem_random_retention()["summary"], ensure_ascii=False, indent=2))
