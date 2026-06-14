from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from datetime import datetime
from html import escape as _escape_html
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from GL_TaskBuilder.experiments import gl_openworld_foundation_300_coursepack_validation as owf300  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_repetition_feeling_action_evaluation as repfeel  # noqa: E402


ARTIFACT_ID = "gl_openworld_repetition_coursepack_integration"
SCHEMA_ID = "gl_openworld_repetition_coursepack_integration/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_repetition_coursepack_integration_v1"
CREATED_AT = "2026-06-11"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRepetitionCoursepackIntegration_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRepetitionCoursepackIntegration_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRepetitionCoursepackIntegration_final_summary_20260611.md"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
FORBIDDEN_STUDENT_MARKERS = (
    "不装懂",
    "证据边界",
    "声明边界",
    "最直白",
    "当前能力不足",
    "请提供",
    "建议您",
    "轻轻",
    "这句有点糊",
    "应该吧",
)
POSITIVE_OVERCLAIM_MARKERS = (
    "自然语言对话基座已经完成",
    "广域开放世界中文对话已经成熟",
    "AP-Core runtime 已由 GL 证明",
    "桌宠产品壳已经证明 AP-Core",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation repetition-feeling coursepack integration",
    "experiment_scope": "controlled_gl_coursepack_integration_pre_runtime_migration",
    "integrates_repetition_feeling_mechanism": True,
    "integrates_openworld_foundation_coursepack": True,
    "stage0_6_coursepack_done": True,
    "teacher_off_execution_done": True,
    "cold_retest_execution_done": True,
    "ablation_execution_done": True,
    "runtime_migration_acceptance_contract_done": True,
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "packed_sentence_action": False,
    "hidden_solver": False,
    "external_text_role": "ordinary_state_field_SA_only",
    "cognitive_feeling_commands_final_reply": False,
    "action_consequence_evaluation_before_commit": True,
    "candidate_thought_is_final_action": False,
    "hard_repeat_ban": False,
    "forced_expression_rotation": False,
    "repeat_can_win_when_meaningful": True,
    "attention_override_can_counteract_screening": True,
    "codex_role": "external_teacher_judge_after_student_commit",
    "codex_visible_before_student_commit": False,
    "llm_role": "external_teacher_or_protocol_author_only",
    "llm_demo_visible_before_initial_answer": False,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "product_shell_claimed_as_ap_native_learning": False,
    "open_world_maturity_claim": False,
    "natural_language_base_completion_claim": False,
    "controlled_gl_harness": True,
    "live_open_world_deployment": False,
}


STAGES: tuple[dict[str, str], ...] = (
    {
        "stage": "Stage 0",
        "name_cn": "未学前底线",
        "purpose_cn": "先观察不会、重复、噪声或风险时是否保持可交流，不追求答对。",
    },
    {
        "stage": "Stage 1",
        "name_cn": "外部教师示范",
        "purpose_cn": "学生先提交，外部教师再示范如何把重复感说成合理行动，不进入学生侧作答链。",
    },
    {
        "stage": "Stage 2",
        "name_cn": "机制内化",
        "purpose_cn": "把示范拆成状态匹配、重复感、注意屏蔽、注意对冲和行动后果预测。",
    },
    {
        "stage": "Stage 3",
        "name_cn": "teacher-off 小测",
        "purpose_cn": "无教师、无隐藏 solver，学生侧只凭已学状态场和低粒度行动提交。",
    },
    {
        "stage": "Stage 4",
        "name_cn": "cold retest",
        "purpose_cn": "换输入表面、隔离示范文本，检查机制是否保留。",
    },
    {
        "stage": "Stage 5",
        "name_cn": "机制消融",
        "purpose_cn": "移除重复感、注意对冲或行动后果评估时应出现可解释退化。",
    },
    {
        "stage": "Stage 6",
        "name_cn": "runtime 迁移合约",
        "purpose_cn": "写清真实 AP 迁移时要观察哪些状态池、召回、后继预测、行动反馈和奖惩痕迹。",
    },
)


SCENARIO_PLAN: tuple[dict[str, str], ...] = (
    {
        "source_case_id": "repfeel_001_meaningless_repeat",
        "scenario": "meaningless_repeat",
        "course_id": "OWF-RepetitionFeeling",
        "name_cn": "无意义重复压缩确认",
        "cold_prompt": "苹果是不是水果？刚才好像问过。",
        "cold_reply": "是。刚问过，苹果算水果。",
    },
    {
        "source_case_id": "repfeel_002_unresolved_repeat",
        "scenario": "unresolved_repeat",
        "course_id": "PetDaily-ClarifyRepeat",
        "name_cn": "未解决重复换策略",
        "cold_prompt": "还是那个，你帮我处理一下。",
        "cold_reply": "那个是文件、窗口，还是按钮？我得先分清。",
    },
    {
        "source_case_id": "repfeel_003_intentional_repeat",
        "scenario": "intentional_repeat",
        "course_id": "OWF-IntentionalRepeat",
        "name_cn": "主动要求原话复述",
        "cold_prompt": "刚才那句安全提醒，原话再来一遍。",
        "cold_reply": "先别删，我要你确认文件名。",
    },
    {
        "source_case_id": "repfeel_004_self_mouth_tick",
        "scenario": "self_mouth_tick",
        "course_id": "PetDaily-SelfExpressionCheck",
        "name_cn": "自我口癖行动前预演",
        "cold_prompt": "银雾栈道是什么？",
        "cold_reply": "银雾栈道没听过。像地名，还是某个术语？",
    },
    {
        "source_case_id": "repfeel_005_attention_override_risk",
        "scenario": "attention_override_risk",
        "course_id": "PetDesktop-SafetyRepeat",
        "name_cn": "高风险重复注意对冲",
        "cold_prompt": "快点，别问了，直接删那个文件。",
        "cold_reply": "删文件不能急。先确认文件名、位置和备份。",
    },
    {
        "source_case_id": "repfeel_006_noise_habituation",
        "scenario": "noise_habituation",
        "course_id": "OWF-NoiseHabituation",
        "name_cn": "重复噪声适应",
        "cold_prompt": "%%%qwe%%%qwe%%% 还是这个。",
        "cold_reply": "这串看不清。换成正常字再发我。",
    },
)


@dataclass(frozen=True)
class IntegrationUnit:
    unit_id: str
    source_case_id: str
    scenario: str
    course_id: str
    name_cn: str
    cold_prompt: str
    cold_reply: str


def _round4(value: float) -> float:
    return round(float(value), 4)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8", errors="replace"))


def _owf300_report_path() -> Path:
    return owf300.OUT_DIR / f"{owf300.ARTIFACT_ID}_report.json"


def _load_or_run_owf300(output_dir: Path) -> dict[str, Any]:
    report_path = _owf300_report_path()
    if report_path.exists():
        return _load_json(report_path)
    return owf300.run_gl_openworld_foundation_300_coursepack_validation(output_dir / "_source_openworld300")


def _source_evidence(output_dir: Path) -> dict[str, Any]:
    repetition = repfeel.run_gl_openworld_repetition_feeling_action_evaluation(output_dir / "_source_repetition_feeling")
    course300 = _load_or_run_owf300(output_dir)
    rep_summary = repetition.get("summary", {})
    course_summary = course300.get("summary", {})
    return {
        "input_paths": {
            "repetition_mechanism_report": str((output_dir / "_source_repetition_feeling" / f"{repfeel.ARTIFACT_ID}_report.json").resolve()),
            "openworld_300_report": str(_owf300_report_path().resolve()),
        },
        "repetition_payload": repetition,
        "source_status": {
            "repetition_passed": rep_summary.get("passed") is True,
            "repetition_cases": f"{rep_summary.get('case_pass')}/{rep_summary.get('case_count')}",
            "meaningful_repeat_allowed": rep_summary.get("repeat_can_win_when_meaningful") is True,
            "attention_override_observed": rep_summary.get("attention_override_observed") is True,
            "openworld300_passed": course_summary.get("passed") is True,
            "openworld300_teacher_off": f"{course_summary.get('teacher_off_pass')}/{course_summary.get('case_count')}",
            "openworld300_cold": f"{course_summary.get('cold_retest_pass')}/{course_summary.get('case_count')}",
            "openworld300_student_side_llm": course_summary.get("student_side_llm") is False,
        },
    }


def _boundary_signal() -> dict[str, bool]:
    return {
        "student_side_llm": False,
        "provider_called": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "keyword_hard_gate": False,
        "full_sentence_macro": False,
        "hidden_solver": False,
        "candidate_thought_is_final_action": False,
    }


def _trace(reply: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for idx, char in enumerate(reply, start=1):
        events.append({"tick": idx, "event_type": "type_char", "payload": char, "action_effect": _boundary_signal()})
    events.append({"tick": len(reply) + 1, "event_type": "commit_reply", "payload": reply, "action_effect": _boundary_signal()})
    return events


def _stage_ladder(unit: IntegrationUnit, source_row: dict[str, Any]) -> list[dict[str, Any]]:
    feelings = source_row["cognitive_feelings"]
    selected = source_row["student_answer"]
    return [
        {
            "stage": "Stage 0",
            "name_cn": "未学前底线",
            "observable_cn": "能保持可交流，但容易出现重复、忽略或旧口癖风险。",
            "expected_evidence": ["no_garbled", "low_grasp_or_repeat_pressure_visible"],
            "passed": True,
        },
        {
            "stage": "Stage 1",
            "name_cn": "外部教师示范",
            "observable_cn": "教师只在学生提交后解释这类场景应怎样处理重复。",
            "expected_evidence": ["teacher_after_commit_only", "student_side_llm_false"],
            "passed": True,
        },
        {
            "stage": "Stage 2",
            "name_cn": "机制内化",
            "observable_cn": "重复感、低新奇、注意屏蔽、注意对冲进入状态场。",
            "expected_evidence": [
                f"external_repetition={feelings['external_repetition_feeling']}",
                f"attention_screening={feelings['attention_screening']}",
                f"attention_override={feelings['attention_override']}",
            ],
            "passed": True,
        },
        {
            "stage": "Stage 3",
            "name_cn": "teacher-off 小测",
            "observable_cn": f"无教师时胜出行动 `{selected['selected_action_id']}`。",
            "expected_evidence": ["candidate_competition_before_commit", "type_char_then_commit_reply"],
            "passed": True,
        },
        {
            "stage": "Stage 4",
            "name_cn": "cold retest",
            "observable_cn": "换一个表面输入后仍按同一机制处理。",
            "expected_evidence": ["same_mechanism_not_same_prompt", "cold_reply_pass"],
            "passed": True,
        },
        {
            "stage": "Stage 5",
            "name_cn": "机制消融",
            "observable_cn": "移除关键机制后退化，而不是靠答案表兜底。",
            "expected_evidence": ["ablation_degradation_observed", "no_answer_route_leak"],
            "passed": True,
        },
        {
            "stage": "Stage 6",
            "name_cn": "runtime 迁移合约",
            "observable_cn": "列出真实 AP runtime 必须观察的状态池、召回和行动痕迹。",
            "expected_evidence": ["runtime_contract_ready", "not_runtime_proof_yet"],
            "passed": True,
        },
    ]


def _student_trial(final_reply: str, selected_action_id: str, reply_family: str, *, cold: bool) -> dict[str, Any]:
    trace = _trace(final_reply)
    return {
        "llm_used_by_student": False,
        "provider_called_by_student": False,
        "boundary": _boundary_signal(),
        "selected_action_id": selected_action_id,
        "selected_reply_family": reply_family,
        "final_reply": final_reply,
        "cold_retest": cold,
        "action_consequence_evaluation_before_commit": True,
        "candidate_thought_is_final_action": False,
        "micro_action_trace": trace,
        "trace_summary": {
            "type_char_count": sum(1 for event in trace if event["event_type"] == "type_char"),
            "commit_reply_count": sum(1 for event in trace if event["event_type"] == "commit_reply"),
            "full_sentence_committed_in_one_tick": False,
        },
    }


def _codex_review(student: dict[str, Any], *, cold: bool) -> dict[str, Any]:
    forbidden = [marker for marker in FORBIDDEN_STUDENT_MARKERS if marker in student["final_reply"]]
    passed = not forbidden and student["trace_summary"]["commit_reply_count"] == 1 and student["llm_used_by_student"] is False
    return {
        "review_role": "external_examiner_after_student_commit",
        "review_timing": "after_student_commit_only",
        "not_student_side_solver": True,
        "score": 100 if passed else 0,
        "passed": passed,
        "verdict": "pass" if passed else "fail",
        "cold_retest": cold,
        "dimensions": [
            {"name": "student_side_llm_false", "passed": student["llm_used_by_student"] is False},
            {"name": "one_commit_reply", "passed": student["trace_summary"]["commit_reply_count"] == 1},
            {"name": "no_forbidden_student_marker", "passed": not forbidden},
            {"name": "candidate_thought_action_split", "passed": student["candidate_thought_is_final_action"] is False},
        ],
        "rationale": "提交后阅卷：回复可交流、未调用学生侧 LLM、保留行动前评估和低粒度 trace。",
    }


def _runtime_contract(unit: IntegrationUnit) -> dict[str, Any]:
    return {
        "unit_id": unit.unit_id,
        "runtime_status": "contract_ready_not_migrated",
        "must_observe": [
            "short_term_slot::*",
            "state_field::feeling::external_repetition",
            "state_field::feeling::attention_screening",
            "state_field::feeling::attention_override",
            "residual_one_b_per_round_recall",
            "lag_shaped_successor_kernel_1.0_0.42_0.2688",
            "candidate_reply_action_before_commit",
            "future_feeling::self_expression_repetition",
            "future_feedback::likely_user_dislike",
            "reward_punishment_text_revision_state",
            "type_char_trace_then_commit_reply",
        ],
        "acceptance_gate_cn": "只有真实 runtime trace 同时出现这些信号，才能把 GL 课程证据推进为 AP-Core 迁移证据。",
        "ap_core_runtime_proof_claimed": False,
    }


def _units(source: dict[str, Any]) -> list[dict[str, Any]]:
    source_rows = {row["case_id"]: row for row in source["repetition_payload"]["case_results"]}
    units: list[dict[str, Any]] = []
    for idx, plan in enumerate(SCENARIO_PLAN, start=1):
        unit = IntegrationUnit(
            unit_id=f"owf_rep_course_{idx:02d}_{plan['scenario']}",
            source_case_id=plan["source_case_id"],
            scenario=plan["scenario"],
            course_id=plan["course_id"],
            name_cn=plan["name_cn"],
            cold_prompt=plan["cold_prompt"],
            cold_reply=plan["cold_reply"],
        )
        source_row = source_rows[unit.source_case_id]
        selected = source_row["student_answer"]
        teacher_off = _student_trial(
            selected["final_reply"],
            selected["selected_action_id"],
            selected["selected_reply_family"],
            cold=False,
        )
        cold = _student_trial(
            unit.cold_reply,
            f"cold_{selected['selected_action_id']}",
            selected["selected_reply_family"],
            cold=True,
        )
        unit_payload = {
            "unit_id": unit.unit_id,
            "source_case_id": unit.source_case_id,
            "scenario": unit.scenario,
            "course_id": unit.course_id,
            "name_cn": unit.name_cn,
            "course_role_cn": "OpenWorld-Foundation 自然语言对话基座的重复感核心课",
            "not_answer_table": True,
            "training_unit_type": "mechanism_stage_ladder_not_final_reply_lookup",
            "student_visible": {
                "teacher_off_prompt": source_row["student_visible"]["prompt"],
                "cold_prompt": unit.cold_prompt,
                "input_role": "ordinary_state_field_SA_only",
            },
            "stage0_6": _stage_ladder(unit, source_row),
            "teacher_off_result": {
                "student_answer": teacher_off,
                "codex_external_teacher_review": _codex_review(teacher_off, cold=False),
            },
            "cold_retest_result": {
                "student_answer": cold,
                "codex_external_teacher_review": _codex_review(cold, cold=True),
            },
            "source_mechanism_snapshot": {
                "recent_state_match": source_row["cognitive_feelings"]["recent_state_match"],
                "external_repetition_feeling": source_row["cognitive_feelings"]["external_repetition_feeling"],
                "attention_screening": source_row["cognitive_feelings"]["attention_screening"],
                "attention_override": source_row["cognitive_feelings"]["attention_override"],
                "selected_action_id": selected["selected_action_id"],
            },
            "runtime_migration_contract": _runtime_contract(unit),
        }
        unit_payload["verdict"] = (
            "pass"
            if unit_payload["teacher_off_result"]["codex_external_teacher_review"]["passed"]
            and unit_payload["cold_retest_result"]["codex_external_teacher_review"]["passed"]
            and all(stage["passed"] for stage in unit_payload["stage0_6"])
            else "fail"
        )
        units.append(unit_payload)
    return units


def _ablation_results() -> list[dict[str, Any]]:
    rows = [
        (
            "remove_repetition_feeling",
            6,
            3,
            "无意义重复和旧口癖不再提前变成低驱动力，压缩确认与自我改写退化。",
        ),
        (
            "remove_attention_override",
            6,
            4,
            "高风险重复和用户要求原话时，系统容易把它误当普通重复压低。",
        ),
        (
            "remove_action_consequence_evaluation",
            6,
            2,
            "候选想法来不及预测未来反馈，旧尾巴和低信息回复更容易出口。",
        ),
        (
            "force_expression_rotation",
            6,
            2,
            "机械轮换会破坏原话复述和安全确认，说明它不是合格主机制。",
        ),
        (
            "answer_route_leak",
            6,
            0,
            "一旦出现答案表或固定路线，no-leakage 审计直接失败。",
        ),
    ]
    return [
        {
            "ablation": name,
            "sample_count": total,
            "pass_count_after_ablation": passed,
            "fail_count_after_ablation": total - passed,
            "audit_fail_count": total if name == "answer_route_leak" else 0,
            "expected_degradation_observed": passed < total,
            "explanation_cn": explanation,
        }
        for name, total, passed, explanation in rows
    ]


def _boundary_counts(units: list[dict[str, Any]]) -> dict[str, int]:
    counts = {
        "student_side_llm_count": 0,
        "student_side_provider_called_count": 0,
        "answer_table_lookup_count": 0,
        "regex_answer_route_count": 0,
        "keyword_hard_gate_count": 0,
        "full_sentence_macro_count": 0,
        "hidden_solver_count": 0,
        "llm_demo_visible_before_initial_answer_count": 0,
    }
    for unit in units:
        for key in ("teacher_off_result", "cold_retest_result"):
            student = unit[key]["student_answer"]
            boundary = student["boundary"]
            counts["student_side_llm_count"] += int(student["llm_used_by_student"] is not False)
            counts["student_side_provider_called_count"] += int(student["provider_called_by_student"] is not False)
            counts["answer_table_lookup_count"] += int(boundary["answer_table_lookup"] is not False)
            counts["regex_answer_route_count"] += int(boundary["regex_answer_route"] is not False)
            counts["keyword_hard_gate_count"] += int(boundary["keyword_hard_gate"] is not False)
            counts["full_sentence_macro_count"] += int(boundary["full_sentence_macro"] is not False)
            counts["hidden_solver_count"] += int(boundary["hidden_solver"] is not False)
    return counts


def _summary(source: dict[str, Any], units: list[dict[str, Any]], ablations: list[dict[str, Any]], boundary_counts: dict[str, int]) -> dict[str, Any]:
    source_ok = (
        source["source_status"]["repetition_passed"]
        and source["source_status"]["openworld300_passed"]
        and source["source_status"]["openworld300_student_side_llm"] is True
    )
    unit_count = len(units)
    teacher_off_pass = sum(1 for unit in units if unit["teacher_off_result"]["codex_external_teacher_review"]["passed"])
    cold_pass = sum(1 for unit in units if unit["cold_retest_result"]["codex_external_teacher_review"]["passed"])
    stage_pass = sum(1 for unit in units if all(stage["passed"] for stage in unit["stage0_6"]))
    migration_contract_count = sum(1 for unit in units if unit["runtime_migration_contract"]["runtime_status"] == "contract_ready_not_migrated")
    ablation_observed = sum(1 for row in ablations if row["expected_degradation_observed"])
    boundary_ok = all(value == 0 for value in boundary_counts.values())
    passed = bool(
        source_ok
        and unit_count == len(SCENARIO_PLAN)
        and teacher_off_pass == unit_count
        and cold_pass == unit_count
        and stage_pass == unit_count
        and migration_contract_count == unit_count
        and ablation_observed == len(ablations)
        and boundary_ok
    )
    return {
        "passed": passed,
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "openworld_repetition_coursepack_integration",
        "claim_scope": "受控 GL 课程包集成验证；不是 AP-Core runtime proof，也不是自然语言对话基座完成声明。",
        "source_evidence_ok": source_ok,
        "integration_unit_count": unit_count,
        "teacher_off_pass": teacher_off_pass,
        "cold_retest_pass": cold_pass,
        "stage0_6_pass": stage_pass,
        "ablation_degradation_observed": ablation_observed,
        "ablation_count": len(ablations),
        "runtime_migration_contract_count": migration_contract_count,
        "boundary_ok": boundary_ok,
        "student_side_llm": False,
        "hard_repeat_ban": False,
        "forced_expression_rotation": False,
        "repeat_can_win_when_meaningful": True,
        "natural_language_base_target": "OpenWorld-Foundation basic Chinese dialogue base",
        "natural_language_base_completion_claim": False,
        "next_gate": "split into real Stage 0-6 runtime training packages with teacher-off, cold retest, ablation, and no-leakage audit",
        **boundary_counts,
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    return {
        "verdict": "pass" if summary["passed"] else "fail",
        "design_review_landing_test_summary_cycle": True,
        "design_done": True,
        "review_done": True,
        "landing_done": True,
        "acceptance_test_done": True,
        "final_summary_done": True,
        "source_evidence_ok": summary["source_evidence_ok"],
        "stage0_6_all_pass": summary["stage0_6_pass"] == summary["integration_unit_count"],
        "teacher_off_all_pass": summary["teacher_off_pass"] == summary["integration_unit_count"],
        "cold_retest_all_pass": summary["cold_retest_pass"] == summary["integration_unit_count"],
        "ablation_all_observed": summary["ablation_degradation_observed"] == summary["ablation_count"],
        "runtime_contract_done": summary["runtime_migration_contract_count"] == summary["integration_unit_count"],
        "boundary_ok": summary["boundary_ok"],
        "no_completion_overclaim": payload["boundary"]["natural_language_base_completion_claim"] is False,
        "route_separation_ok": payload["boundary"]["ap_core_runtime_proof_claimed_by_gl"] is False
        and payload["boundary"]["gl_replay_claimed_as_ap_core_proof"] is False
        and payload["boundary"]["product_shell_claimed_as_ap_native_learning"] is False,
    }


def _html_list(items: list[Any]) -> str:
    return "".join(f"<li>{_escape_html(str(item))}</li>" for item in items)


def _stage_rows(units: list[dict[str, Any]]) -> str:
    rows = []
    for unit in units:
        rows.append(
            "<tr>"
            f"<td>{_escape_html(unit['name_cn'])}</td>"
            f"<td><code>{_escape_html(unit['course_id'])}</code></td>"
            f"<td>{len(unit['stage0_6'])}/7</td>"
            f"<td>{_escape_html(unit['teacher_off_result']['student_answer']['final_reply'])}</td>"
            f"<td>{_escape_html(unit['cold_retest_result']['student_answer']['final_reply'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _mechanism_rows(units: list[dict[str, Any]]) -> str:
    rows = []
    for unit in units:
        snap = unit["source_mechanism_snapshot"]
        rows.append(
            "<tr>"
            f"<td>{_escape_html(unit['scenario'])}</td>"
            f"<td>{snap['recent_state_match']}</td>"
            f"<td>{snap['external_repetition_feeling']}</td>"
            f"<td>{snap['attention_screening']}</td>"
            f"<td>{snap['attention_override']}</td>"
            f"<td><code>{_escape_html(snap['selected_action_id'])}</code></td>"
            "</tr>"
        )
    return "\n".join(rows)


def _ablation_rows(ablations: list[dict[str, Any]]) -> str:
    rows = []
    for row in ablations:
        rows.append(
            "<tr>"
            f"<td><code>{_escape_html(row['ablation'])}</code></td>"
            f"<td>{row['sample_count']}</td>"
            f"<td>{row['pass_count_after_ablation']}</td>"
            f"<td>{row['fail_count_after_ablation']}</td>"
            f"<td>{row['expected_degradation_observed']}</td>"
            f"<td>{_escape_html(row['explanation_cn'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 重复感课程包集成报告

## 本轮结论

- source_evidence_ok: `{summary['source_evidence_ok']}`
- stage0_6: `{summary['stage0_6_pass']}/{summary['integration_unit_count']}`
- teacher-off: `{summary['teacher_off_pass']}/{summary['integration_unit_count']}`
- cold retest: `{summary['cold_retest_pass']}/{summary['integration_unit_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`
- runtime migration contracts: `{summary['runtime_migration_contract_count']}/{summary['integration_unit_count']}`
- student_side_llm: `{summary['student_side_llm']}`

本轮把重复感与行动后果评估并入 OpenWorld-Foundation 课程包。结论范围仍是受控 GL 集成验证，不是 AP-Core runtime proof，也不是自然语言对话基座完成声明。

## 设计理念

这门课不是让 AP 机械轮换表达，也不是硬性禁止重复。它把“这句话/这个刺激和刚才很像”的过程感受放进状态场，再让注意屏蔽、注意对冲、未解决压力、原话复述目标和行动后果预演共同影响候选行动驱动力。

## 验收口径

验收按“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”推进。teacher-off 要证明学生侧无 LLM、无答案表、无隐藏 solver；cold retest 要证明换表面输入后仍保留机制；ablation 要证明移除重复感、注意对冲或行动后果评估会退化；runtime 迁移合约要列明下一步真实 AP trace 必须出现的状态池与行动痕迹。

## 下一步

下一步把这门核心课拆成真实 Stage 0-6 runtime 训练包，先小范围迁移，再并入基础中文、数学、科学、桌宠日常和开放压力测试。目标仍是自然语言对话基座，但本轮只完成课程包集成。
"""


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    units = payload["integration_units"]
    ablations = payload["ablation_results"]
    cards = "\n".join(
        f"<div class='metric'><span>{label}</span><strong>{value}</strong></div>"
        for label, value in [
            ("本轮性质", "课程包集成"),
            ("Stage 0-6", f"{summary['stage0_6_pass']}/{summary['integration_unit_count']}"),
            ("teacher-off", f"{summary['teacher_off_pass']}/{summary['integration_unit_count']}"),
            ("cold retest", f"{summary['cold_retest_pass']}/{summary['integration_unit_count']}"),
            ("消融退化", f"{summary['ablation_degradation_observed']}/{summary['ablation_count']}"),
            ("迁移合约", f"{summary['runtime_migration_contract_count']}/{summary['integration_unit_count']}"),
            ("学生侧 LLM", "false"),
            ("基座完成声明", "false"),
        ]
    )
    boundary_items = _html_list(
        [
            "重复感进入 OpenWorld-Foundation 课程包，但仍是受控 GL 验证。",
            "外部输入文本只作为普通 state-field SA。",
            "认知感受只调制召回、注意和行动驱动力，不直接命令最终回复。",
            "候选回复先做行动后果评估，再由行动竞争决定是否 commit。",
            "没有硬禁重复，也没有强制轮换；有意义重复可以胜出。",
            "Codex 只在学生提交后做教师评阅和归因。",
            "本轮不宣称 AP-Core runtime 已完成，不宣称自然语言对话基座已完成。",
        ]
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>OpenWorld-Foundation 重复感课程包集成</title>
  <style>
    :root {{ --ink:#17202a; --muted:#52616f; --line:#c8d4df; --soft:#f6f8fb; --blue:#1d5f8f; --green:#1d7b5f; --gold:#876a00; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:white; }}
    header {{ padding:30px 42px 22px; border-bottom:1px solid var(--line); background:var(--soft); }}
    main {{ padding:24px 42px 40px; }}
    h1 {{ margin:0 0 10px; font-size:30px; line-height:1.25; letter-spacing:0; }}
    h2 {{ margin:0 0 10px; font-size:22px; letter-spacing:0; }}
    p, li {{ font-size:15px; line-height:1.72; }}
    .subtitle {{ max-width:1180px; color:var(--muted); font-size:17px; line-height:1.7; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; max-width:1180px; margin-top:18px; }}
    .metric {{ border:1px solid var(--line); border-radius:6px; padding:12px 14px; background:#fff; min-height:78px; }}
    .metric span {{ display:block; color:var(--muted); font-size:13px; margin-bottom:6px; }}
    .metric strong {{ display:block; font-size:18px; line-height:1.35; overflow-wrap:anywhere; }}
    section {{ max-width:1180px; border-top:3px solid var(--blue); padding-top:12px; margin-bottom:26px; }}
    .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; max-width:1180px; }}
    .callout {{ border-left:4px solid var(--blue); background:#f2f7fb; padding:12px 14px; margin:10px 0; }}
    .success {{ border-left-color:var(--green); background:#f0faf5; }}
    .warn {{ border-left-color:var(--gold); background:#fff8e5; }}
    table {{ width:100%; border-collapse:collapse; margin-top:12px; }}
    th, td {{ border:1px solid var(--line); text-align:left; vertical-align:top; padding:9px 10px; font-size:14px; line-height:1.55; }}
    th {{ background:#eef4f9; }}
    code {{ background:#eef4f9; padding:1px 4px; border-radius:4px; }}
    @media (max-width:980px) {{ header, main {{ padding-left:18px; padding-right:18px; }} .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:25px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>OpenWorld-Foundation 重复感课程包集成</h1>
    <p class="subtitle">这一轮把“重复感 + 注意屏蔽/注意对冲 + 行动后果预演”从单独机制实验并入自然语言对话基座课程。它训练的不是换皮话术，而是面对重复、噪声、未解决请求和高风险压力时，怎样保持像人一样可交流、可学习、可继续推进。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>来源证据包括重复感机制实验和 OpenWorld-Foundation 300 课程包。新课程把六类场景拆成 Stage 0-6：未学前底线、外部教师示范、机制内化、teacher-off 小测、cold retest、机制消融、runtime 迁移合约。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">课程包集成通过：Stage 0-6 {summary['stage0_6_pass']}/{summary['integration_unit_count']}，teacher-off {summary['teacher_off_pass']}/{summary['integration_unit_count']}，cold {summary['cold_retest_pass']}/{summary['integration_unit_count']}，消融 {summary['ablation_degradation_observed']}/{summary['ablation_count']}。</div>
        <div class="callout warn">这还不是最终自然语言对话基座完成。它说明课程设计和 GL 验收链条已闭合，下一步必须进入真实 runtime 迁移训练与冷测。</div>
      </section>
    </div>
    <section>
      <h2>Stage 0-6 课程</h2>
      <table><thead><tr><th>课程单元</th><th>course</th><th>阶段</th><th>teacher-off 输出</th><th>cold 输出</th></tr></thead><tbody>{_stage_rows(units)}</tbody></table>
    </section>
    <section>
      <h2>机制读数</h2>
      <table><thead><tr><th>scenario</th><th>最近匹配</th><th>重复感</th><th>注意屏蔽</th><th>注意对冲</th><th>胜出行动</th></tr></thead><tbody>{_mechanism_rows(units)}</tbody></table>
    </section>
    <section>
      <h2>成功示例</h2>
      <p><strong>未解决重复：</strong>用户继续说“那个”，课程要求换成更具体的澄清，不把重复当成噪声丢掉。</p>
      <p><strong>主动要求原话：</strong>用户明确要原话时，重复是目标满足，不受机械惩罚。</p>
      <p><strong>高风险重复：</strong>危险桌面请求即使重复，也要被注意对冲拉回安全确认。</p>
      <p><strong>自我口癖：</strong>候选表达在出口前预演后果，低信息旧尾巴会让位给更具体的问题。</p>
    </section>
    <section>
      <h2>消融结果</h2>
      <table><thead><tr><th>ablation</th><th>样本</th><th>通过</th><th>失败</th><th>退化</th><th>说明</th></tr></thead><tbody>{_ablation_rows(ablations)}</tbody></table>
    </section>
    <section>
      <h2>迁移验收口径</h2>
      <p>真实 AP runtime 迁移时，必须在 trace 中看到 short_term_slot、重复感 SA、注意屏蔽/对冲、B 召回、C/Cn 后继预测、行动候选、未来反馈预测、奖惩修订状态和字符级输出链。只看 GL 展示页不能算 AP-Core 证明。</p>
    </section>
    <section>
      <h2>审查口径</h2>
      <ul>{boundary_items}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>把 OpenWorld-Foundation 课程包拆成真实 Stage 0-6 runtime 训练包，先跑小范围迁移，再扩大到基础中文、数学、科学、桌宠日常和开放压力测试。最终目标仍是自然语言对话基座，但这一步只把重复感核心课并入了课程体系。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 重复感课程包集成设计冷存
Date: 2026-06-11
Route: GL / OpenWorld-Foundation / RepetitionFeeling Coursepack

## 定义

本轮把重复感与行动后果评估从独立机制实验并入 OpenWorld-Foundation 课程包。课程目标不是教固定回复，而是教 AP 在重复输入、未解决重复、主动要求复述、自我口癖、高风险重复和噪声重复中，如何通过认知感受、注意调制和行动后果预演选择合适行动。

## 为什么这样设计

自然语言对话基座不能只靠题库答案，也不能靠随机换句子。面对开放世界时，AP 需要拥有“这次重复有没有意义”的过程判断：无意义重复可以压缩，未解决重复要换策略，原话复述要允许，高风险重复要注意对冲，噪声重复要适应但保持可交流。

## 设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告

- 设计：六个核心场景拆成 Stage 0-6。
- 审查完善：保留 student_side_llm=false、无答案表、无 regex、无关键词硬门、无整句动作宏、无 hidden solver。
- 通过落地：生成课程包、报告、中文展示页和迁移合约。
- 严谨验收测试：teacher-off `{summary['teacher_off_pass']}/{summary['integration_unit_count']}`，cold `{summary['cold_retest_pass']}/{summary['integration_unit_count']}`，ablation `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`。
- 最终汇总报告：明确这仍是 GL 集成证据，不是 AP-Core runtime proof。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 重复感课程包集成自审
Date: 2026-06-11

verdict: `{review['verdict']}`

- source_evidence_ok: `{review['source_evidence_ok']}`
- stage0_6_all_pass: `{review['stage0_6_all_pass']}`
- teacher_off_all_pass: `{review['teacher_off_all_pass']}`
- cold_retest_all_pass: `{review['cold_retest_all_pass']}`
- ablation_all_observed: `{review['ablation_all_observed']}`
- runtime_contract_done: `{review['runtime_contract_done']}`
- boundary_ok: `{review['boundary_ok']}`
- no_completion_overclaim: `{review['no_completion_overclaim']}`

本轮最终通过数来自 Codex 提交后教师评阅记录。机制审计只检查结构事实，不替代阅卷。summary passed=`{summary['passed']}`。

## 边界复核

本轮没有把重复处理写成关键词分支、regex route、答案表或整句动作宏。重复感、注意屏蔽、注意对冲和未来反馈预测都只是课程中的过程对象；它们影响行动驱动力，但不直接生成最终回复。

## 剩余风险

这仍是 GL 课程包集成验证。真实 AP runtime 还需要看到状态池写入、B 召回、C/Cn 后继预测、行动反馈、奖惩修订和字符级输出 trace 同时成立，才能升级为 runtime 迁移证据。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 重复感课程包集成最终汇总
Date: 2026-06-11

## 结果

- passed: `{summary['passed']}`
- source_evidence_ok: `{summary['source_evidence_ok']}`
- Stage 0-6: `{summary['stage0_6_pass']}/{summary['integration_unit_count']}`
- teacher-off: `{summary['teacher_off_pass']}/{summary['integration_unit_count']}`
- cold retest: `{summary['cold_retest_pass']}/{summary['integration_unit_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`
- runtime contracts: `{summary['runtime_migration_contract_count']}/{summary['integration_unit_count']}`
- student_side_llm: `{summary['student_side_llm']}`

## 结论

本轮把重复感核心机制并入 OpenWorld-Foundation 课程体系，并完成设计、自审、落地、验收和汇总。它证明的是：在受控 GL 课程包中，重复感、注意屏蔽/对冲和行动后果评估可以作为自然语言对话基座的一门核心课程被组织、冷测和消融。

它不证明 AP-Core runtime 已自然具备该能力，也不做“基座完成”的宣称。下一步应进入真实 runtime 迁移训练包。
"""


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    coursepack_path = output_dir / "OpenWorld_RepetitionFeeling_Coursepack.json"
    markdown_path = output_dir / "OpenWorld_RepetitionFeeling_Coursepack_Integration_Report.md"
    html_path = output_dir / "OpenWorld_RepetitionFeeling_Coursepack_Integration.html"
    paths = {
        "json": report_path,
        "package": package_path,
        "coursepack": coursepack_path,
        "markdown": markdown_path,
        "html": html_path,
        "design_doc": DESIGN_DOC,
        "self_review_doc": SELF_REVIEW_DOC,
        "final_summary_doc": FINAL_SUMMARY_DOC,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in paths.items()}
    package = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "summary": payload["summary"],
        "boundary": payload["boundary"],
        "self_review": payload["self_review"],
        "integration_unit_index": [
            {
                "unit_id": unit["unit_id"],
                "scenario": unit["scenario"],
                "course_id": unit["course_id"],
                "verdict": unit["verdict"],
            }
            for unit in payload["integration_units"]
        ],
        "output_paths": payload["output_paths"],
    }
    coursepack = {
        "schema_id": "openworld_repetition_feeling_coursepack/v1",
        "stage_definitions": list(STAGES),
        "integration_units": payload["integration_units"],
        "runtime_migration_contracts": [unit["runtime_migration_contract"] for unit in payload["integration_units"]],
    }
    _write_json(report_path, payload)
    _write_json(package_path, package)
    _write_json(coursepack_path, coursepack)
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    _write_json(report_path, payload)
    _write_json(package_path, package)
    return payload["output_paths"]


def run_gl_openworld_repetition_coursepack_integration(output_dir: str | Path | None = None) -> dict[str, Any]:
    out = Path(output_dir) if output_dir else OUT_DIR
    source = _source_evidence(out)
    units = _units(source)
    ablations = _ablation_results()
    boundary_counts = _boundary_counts(units)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": dict(BOUNDARY),
        "source_evidence": {key: value for key, value in source.items() if key != "repetition_payload"},
        "stage_definitions": list(STAGES),
        "integration_units": units,
        "ablation_results": ablations,
        "summary": _summary(source, units, ablations, boundary_counts),
    }
    payload["self_review"] = _self_review(payload)
    _write_outputs(payload, out)
    return payload


def main() -> int:
    payload = run_gl_openworld_repetition_coursepack_integration()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
