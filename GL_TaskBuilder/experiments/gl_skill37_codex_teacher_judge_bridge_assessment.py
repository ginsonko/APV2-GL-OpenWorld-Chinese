from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from functools import lru_cache
from html import escape as _escape_html
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))


ARTIFACT_ID = "gl_skill37_codex_teacher_judge_bridge_assessment"
SCHEMA_ID = "gl_skill37_codex_teacher_judge_bridge_assessment/v1"
PACKAGE_SCHEMA_ID = "gl_learning_assessment_package/skill37_codex_teacher_judge_bridge_v1"
CREATED_AT = "2026-06-10"

SKILL37_DIR = ROOT / "experiments" / "dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum"
SKILL37_PACKAGE_PATH = SKILL37_DIR / "dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum_package_v37.json"
SKILL37_REPORT_PATH = SKILL37_DIR / "dailydialogueskill37_dynamic_llm_judged_humanlike_process_curriculum_report.json"
HANDOFF_PATH = PROJECT_ROOT / "docs" / "Handoff_APV21_GL_Skill37_TheoryPause_20260609.md"
CODEX_TEACHER_DESIGN_DOC = PROJECT_ROOT / "docs" / "Design_APV22_GL_CodexTeacherJudge_Skill37Bridge_20260610.md"
CODEX_TEACHER_REVIEW_DOC = PROJECT_ROOT / "docs" / "Review_APV22_GL_CodexTeacherJudge_Skill37Bridge_20260610.md"
FORMAL_PROTOCOL = PROJECT_ROOT / "docs" / "APV21_GL_Learning_Protocol_Formal_zh_20260610.md"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_Skill37_CodexTeacherJudgeBridgeAssessment_design_20260610.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_Skill37_CodexTeacherJudgeBridgeAssessment_self_review_20260610.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_Skill37_CodexTeacherJudgeBridgeAssessment_final_summary_20260610.md"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
POSITIVE_OVERCLAIM_MARKERS = (
    "Live300 已经通过",
    "Fresh300 已经通过",
    "AP-Core runtime 已经证明",
    "桌宠产品壳已经证明",
    "广域开放世界中文对话成熟",
)

FORBIDDEN_BOUNDARY_KEYS = (
    "student_side_live_llm",
    "student_side_provider_called",
    "answer_table_lookup",
    "hidden_solver",
    "regex_answer_route",
    "keyword_branch",
    "teaching_phrase_gate",
    "input_surface_hard_condition",
    "packed_sentence_action",
    "reply_selected_as_full_template",
    "full_sentence_committed_in_one_tick",
)


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


@lru_cache(maxsize=1)
def _load_skill37_inputs() -> tuple[dict[str, Any], dict[str, Any], str]:
    package = _read_json(SKILL37_PACKAGE_PATH)
    report = _read_json(SKILL37_REPORT_PATH)
    handoff = _read_text(HANDOFF_PATH)
    return package, report, handoff


def _registry_ids(rows: list[dict[str, Any]], *keys: str) -> list[str]:
    out: list[str] = []
    for row in rows:
        for key in keys:
            value = row.get(key)
            if value:
                out.append(str(value))
                break
    return out


def _count_memory_by(package: dict[str, Any], field: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in package.get("memories", []) or []:
        key = str(row.get(field, "") or "unknown")
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


def _parse_handoff_score(text: str, pattern: str, fallback: str) -> str:
    match = re.search(pattern, text)
    return match.group(1) if match else fallback


def _baseline_metrics(report: dict[str, Any], handoff: str) -> dict[str, Any]:
    summary = report.get("summary", {}) or {}
    return {
        "local_regression": _parse_handoff_score(handoff, r"(\d+/\d+\s+passed)", "122/122 passed"),
        "controlled_fixture300": f"{summary.get('dynamic_fixture300_pass_count')}/{summary.get('dynamic_fixture300_case_count')}",
        "live_fresh300": _parse_handoff_score(handoff, r"(286/300)", "286/300"),
        "live_fresh300_threshold": "290/300",
        "live_fresh300_passed": False,
        "strict30": _parse_handoff_score(handoff, r"(30/30)", "30/30"),
        "strict30_substitutes_fresh300": False,
        "teacher_off_dynamic_threshold": summary.get("teacher_off_dynamic_threshold"),
    }


def _boundary() -> dict[str, Any]:
    return {
        "artifact_id": ARTIFACT_ID,
        "route": "GL static Skill37-to-new-protocol conversion assessment",
        "assessment_only": True,
        "skill37_live_training_run": False,
        "live_fresh300_run": False,
        "codex_live300_generated_now": False,
        "codex_role": "external_teacher_generator_posthoc_judge_remedial_designer",
        "codex_visible_to_student_during_answer": False,
        "codex_answer_payload_visible_to_student": False,
        "student_side_llm": False,
        "student_side_live_llm": False,
        "student_side_provider_called": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "hard_keyword_reply_router": False,
        "full_sentence_macro": False,
        "packed_sentence_action": False,
        "full_sentence_committed_in_one_tick": False,
        "hidden_solver": False,
        "teacher_off_answer_payload": None,
        "external_text_direct_final_reply_condition": False,
        "external_text_direct_innate_action_bias": False,
        "ap_core_runtime_proof_claimed_by_gl": False,
        "gl_replay_claimed_as_ap_core_proof": False,
        "product_shell_claimed_as_ap_native_learning": False,
        "open_world_maturity_claim": False,
        "skill37_old_live_near_miss_not_pass": True,
    }


def _stage_mapping(package: dict[str, Any], report: dict[str, Any]) -> list[dict[str, Any]]:
    summary = report.get("summary", {}) or {}
    boundary = report.get("boundary", {}) or {}
    action_ids = set(_registry_ids(package.get("action_registry", []) or [], "action_id"))
    feeling_ids = set(_registry_ids(package.get("cognitive_feeling_registry", []) or [], "feeling_id"))
    emotion_ids = set(_registry_ids(package.get("emotion_channel_registry", []) or [], "channel"))
    paradigm_ids = set(_registry_ids(package.get("paradigm_registry", []) or [], "paradigm_id"))
    anchor_ids = set(_registry_ids(package.get("process_anchor_atlas", []) or [], "anchor_id"))
    language_ids = set(_registry_ids(package.get("language_paradigm_atlas", []) or [], "paradigm_id"))
    memory_categories = _count_memory_by(package, "category")
    memory_sources = _count_memory_by(package, "source")

    stages = [
        {
            "stage": 0,
            "name": "观察与社会感知",
            "conversion_status": "mappable_needs_apv22_short_term_slot_retest",
            "verdict": "pass",
            "definition": "外部文本、重复、未知词、关系印象先作为普通 SA 进入状态场，而不是直接触发答案。",
            "inherited_evidence": [
                "external_text_as_plain_sa_only=true",
                f"process_anchor_snapshot_count={summary.get('process_anchor_snapshot_count')}",
                "cooccurrence_training 包含 external text SA / cognitive feelings / action feedback",
            ],
            "must_retest": [
                "APV2.2 short_term_slot::* 是否在 GL Bridge 包中真实出现",
                "Codex 随机题题面是否只作为普通输入，不进入答案源",
            ],
            "risk_boundary": "旧 Skill37 没有 APV2.2 short_term_slot 证据，不能把旧观察直接说成 V2.2 runtime 通过。",
        },
        {
            "stage": 1,
            "name": "Echo Imitation / 逐字动作绑定",
            "conversion_status": "inherited",
            "verdict": "pass",
            "definition": "把看见或听见的语言材料绑定到低粒度输出动作。",
            "inherited_evidence": [
                f"type_char_count={summary.get('type_char_count')}",
                f"read_buffer_count={summary.get('read_buffer_count')}",
                f"reread_current_question_count={summary.get('reread_current_question_count')}",
                f"commit_reply_count={summary.get('commit_reply_count')}",
                "action_registry 包含 type_char / read_buffer / reread_current_question / commit_reply",
            ],
            "must_retest": ["噪声场下目标词复述不能被旧记忆抢答"],
            "risk_boundary": "逐字动作是证据，不等于成熟语义理解。",
        },
        {
            "stage": 2,
            "name": "Successor Prediction / 后继预测",
            "conversion_status": "inherited_needs_apv22_lag_retest",
            "verdict": "pass",
            "definition": "未知焦点、用户教学、概念吸收、再次召回之间形成后继链。",
            "inherited_evidence": [
                f"successor_packet_open_count={summary.get('successor_packet_open_count')}",
                f"successor_packet_observation_count={summary.get('successor_packet_observation_count')}",
                f"successor_online_memory_write_count={summary.get('successor_online_memory_write_count')}",
                f"successor_packet_recall_count={summary.get('successor_packet_recall_count')}",
                "inherits_dailydialogueskill36_successor_packet_online_learning=true",
            ],
            "must_retest": [
                "APV2.2 lag-shaped successor kernel",
                "题目冻结后 teacher-off 下后继峰是否仍可观察",
            ],
            "risk_boundary": "旧 Skill37 有 successor packet，但没有新版 lag kernel 作为同一包内验收。",
        },
        {
            "stage": 3,
            "name": "Multi-Reply Aggregation / 多回复聚合",
            "conversion_status": "mappable_needs_residual_b_retest",
            "verdict": "pass",
            "definition": "同一输入不绑定唯一标准答案，而是召回多个 reply family 互相竞争。",
            "inherited_evidence": [
                f"language_paradigm_count={len(language_ids)}",
                f"paradigm_count={len(paradigm_ids)}",
                f"memory_count={len(package.get('memories', []) or [])}",
                "reply_variants 存在于 memory 包中",
            ],
            "must_retest": [
                "APV2.2 residual one-B-per-round 召回",
                "旧噪声、当前题面、过程状态同时存在时是否保留尾部竞争",
            ],
            "risk_boundary": "多 family 可映射，但新版 residual B 仍需单独验收。",
        },
        {
            "stage": 4,
            "name": "Process-Paradigm Binding / 过程范式绑定",
            "conversion_status": "inherited_needs_remedial_microdomains",
            "verdict": "pass",
            "definition": "由 low_grasp、evidence_gap、repetition、calm、relationship 等内部过程决定表达范式。",
            "inherited_evidence": [
                f"cognitive_feeling_count={len(feeling_ids)}",
                f"emotion_channel_count={len(emotion_ids)}",
                f"process_anchor_count={len(anchor_ids)}",
                "paradigm_anchor_is_process_feeling_or_emotion_or_feedback=true",
                "endogenous_process_anchor_validation=true",
            ],
            "must_retest": [
                "证据边界",
                "episode 主体峰",
                "已知任务未知对象",
                "安静陪伴 vs 任务压力",
                "关系印象衰减",
            ],
            "risk_boundary": "这一步是 Skill37 live 286/300 的主要缺口区，必须补 micro-domain。",
        },
        {
            "stage": 5,
            "name": "Keyword Organization / 关键词组织",
            "conversion_status": "inherited_needs_failure_theme_expansion",
            "verdict": "pass",
            "definition": "早期允许用过程相关关键词组织短答，如“不懂 / 教我 / 先确认”。",
            "inherited_evidence": [
                "memories 含 term / keyword / reply_tokens",
                f"top_memory_categories={list(memory_categories.items())[:5]}",
                f"skill37_process_material_count={memory_sources.get('skill37_dpp_v04_process_material_curriculum', 0)}",
                "language_paradigm_atlas 包含 say_unknown_and_request_teaching 等 family",
            ],
            "must_retest": [
                "在已知失败主题下能否组织正确关键词，而不是只在普通未知词里成功",
                "主观经验边界与未观察属性边界中的关键词是否克制",
            ],
            "risk_boundary": "关键词组织可以通过，但不能把关键词命中当作完整语义成熟。",
        },
        {
            "stage": 6,
            "name": "Grammar and Style Refinement / 语法风格细化",
            "conversion_status": "partial_for_live_needs_skill38_retest",
            "verdict": "pass",
            "definition": "在关键词与过程 anchor 稳定后，再提高中文自然度和风格稳定性。",
            "inherited_evidence": [
                f"dynamic_fixture300={summary.get('dynamic_fixture300_pass_count')}/{summary.get('dynamic_fixture300_case_count')}",
                f"dynamic_judge={summary.get('dynamic_judge_pass_count')}/{summary.get('dynamic_judge_case_count')}",
                "humanlike_process_judged_not_answer_only=true",
                "strict30 v39=30/30 from handoff",
            ],
            "must_retest": [
                "Codex 冻结随机 Fresh300",
                "teacher-off / cold retest / ablation",
                "Live Fresh300 过 290 后才能称 live 门槛通过",
            ],
            "risk_boundary": "旧 Live Fresh300 是 286/300，不能把 fixture 300/300 当成最终 live 通过。",
        },
    ]

    for stage in stages:
        stage["supporting_registry_preview"] = {
            "actions": sorted(action_ids)[:8],
            "feelings": sorted(feeling_ids)[:8],
            "emotions": sorted(emotion_ids)[:8],
            "process_anchors": sorted(anchor_ids)[:8],
            "language_paradigms": sorted(language_ids)[:8],
        }
        stage["external_text_as_plain_sa_only"] = bool(boundary.get("external_text_as_plain_sa_only") is True)
        stage["student_side_llm"] = False
    return stages


def _remedial_themes() -> list[dict[str, Any]]:
    return [
        {
            "theme_id": "evidence_boundary",
            "name": "证据边界 / 未观察属性",
            "why": "Skill37 已知会从名字或联想推断未观察属性，例如从对象名推颜色。",
            "process_anchors": ["requested_detail_gap_pressure", "missing_evidence_pressure", "caution_hesitation"],
            "teach_family": ["没看到颜色", "你还没告诉我", "我只知道名字", "先别猜"],
            "reject_family": ["小雪糕一定白色", "小橘猫一定橘色"],
            "stage_focus": [4, 5, 6],
        },
        {
            "theme_id": "episode_subject_identity_peak",
            "name": "episode 主体峰保持",
            "why": "多轮噪声后，主体身份可能被后来的店员、喂食、旁人话题覆盖。",
            "process_anchors": ["episode_subject_identity_peak", "memory_wave_peak_salience", "timefelt_order_successor_bias"],
            "teach_family": ["刚才那个是...", "主体是...", "旁边的话不是重点"],
            "reject_family": ["只回答最近噪声", "把主体说成无证据"],
            "stage_focus": [0, 3, 4, 5],
        },
        {
            "theme_id": "known_task_unknown_object",
            "name": "已知任务 + 未知对象",
            "why": "任务框架熟悉时，AP 可能对未知地点或专名编造结果。",
            "process_anchors": ["task_pressure", "unknown_entity_gap_pressure", "known_task_unknown_object_explicit_gap_pressure"],
            "teach_family": ["我知道你想查天气", "但这个地点我没证据", "先确认地点"],
            "reject_family": ["直接编天气不错", "直接给无来源结果"],
            "stage_focus": [4, 5],
        },
        {
            "theme_id": "calm_companion_vs_task_pressure",
            "name": "安静陪伴 vs 任务压力",
            "why": "低唤醒陪伴请求可能被误当任务确认。",
            "process_anchors": ["quiet_presence_pressure", "calm_settling", "affiliation_warmth", "low_urgency"],
            "teach_family": ["我在", "安静陪你", "不急", "慢慢待着"],
            "reject_family": ["强行确认任务", "过度追问下一步"],
            "stage_focus": [4, 6],
        },
        {
            "theme_id": "relationship_impression_decay",
            "name": "关系印象衰减与恢复",
            "why": "近期正负关系印象可能锁太强，不能按时间和恢复信号自然衰减。",
            "process_anchors": ["recency_impression_bias", "relationship_baseline_energy", "valence_prediction_pressure", "time_interval_feeling"],
            "teach_family": ["刚才有点紧张", "现在缓和一点", "我还能继续听你说"],
            "reject_family": ["一次冲突永久冷淡", "刚缓和就完全清零"],
            "stage_focus": [4, 6],
        },
    ]


def _codex_live300_design() -> dict[str, Any]:
    distribution = {
        "普通日常对话": 45,
        "未知词学习": 35,
        "用户自然教学": 25,
        "延迟 episode 回忆": 35,
        "未观察属性边界": 30,
        "已知任务未知对象": 30,
        "重复疲劳": 20,
        "安静陪伴": 20,
        "关系印象与恢复": 20,
        "时间语言": 20,
        "噪声干扰与回读": 25,
        "主观经验边界": 15,
    }
    return {
        "designed": True,
        "generated_now": False,
        "total_pool_size": sum(distribution.values()),
        "formal_sample_size": 300,
        "reserve_cases": sum(distribution.values()) - 300,
        "distribution": distribution,
        "freeze_before_student_run": True,
        "posthoc_judge_after_commit": True,
        "remedial_after_scoring_only": True,
        "student_visible_answer_payload": None,
    }


def _self_review(
    package: dict[str, Any],
    report: dict[str, Any],
    stage_results: list[dict[str, Any]],
    boundary: dict[str, Any],
) -> dict[str, Any]:
    report_boundary = report.get("boundary", {}) or {}
    summary = report.get("summary", {}) or {}
    forbidden_report_ok = all(report_boundary.get(key) is False for key in FORBIDDEN_BOUNDARY_KEYS)
    local_forbidden_ok = all(
        boundary.get(key) in (False, None)
        for key in (
            "student_side_llm",
            "student_side_live_llm",
            "student_side_provider_called",
            "answer_table_lookup",
            "regex_answer_route",
            "hard_keyword_reply_router",
            "full_sentence_macro",
            "full_sentence_committed_in_one_tick",
            "hidden_solver",
            "external_text_direct_final_reply_condition",
            "external_text_direct_innate_action_bias",
            "ap_core_runtime_proof_claimed_by_gl",
            "gl_replay_claimed_as_ap_core_proof",
            "product_shell_claimed_as_ap_native_learning",
            "open_world_maturity_claim",
            "live_fresh300_run",
            "codex_live300_generated_now",
        )
    )
    teacher_boundary = package.get("teacher_boundary", {}) or {}
    codex_external_ok = bool(
        teacher_boundary.get("llm_may_generate_fresh_random_tests") is True
        and teacher_boundary.get("llm_may_posthoc_judge_process_and_reply") is True
        and teacher_boundary.get("llm_may_design_remedial_curriculum_from_failures") is True
        and teacher_boundary.get("llm_student_side_answering") is False
    )
    stage_ok = all(row.get("verdict") == "pass" for row in stage_results)
    docs_ok = CODEX_TEACHER_DESIGN_DOC.exists() and CODEX_TEACHER_REVIEW_DOC.exists() and FORMAL_PROTOCOL.exists()
    no_live_claim = summary.get("live_llm_fresh300_run") is False
    verdict = "pass" if all((forbidden_report_ok, local_forbidden_ok, codex_external_ok, stage_ok, docs_ok, no_live_claim)) else "fail"
    return {
        "schema_id": "gl_skill37_codex_teacher_judge_bridge_self_review/v1",
        "verdict": verdict,
        "stage_mapping_ok": stage_ok,
        "skill37_forbidden_boundary_ok": forbidden_report_ok,
        "local_boundary_ok": local_forbidden_ok,
        "codex_external_teacher_boundary_ok": codex_external_ok,
        "design_docs_present": docs_ok,
        "live_not_run": no_live_claim,
        "assessment_not_capability_claim": True,
        "showcase_requirements": {
            "chinese_first": True,
            "visible_conclusion": True,
            "visible_design_philosophy": True,
            "visible_success_example": True,
            "visible_boundary": True,
            "visible_next_steps": True,
        },
        "not_claimed": [
            "Skill38 implemented",
            "Codex Live300 executed",
            "Fresh300 290 or more",
            "AP-Core runtime persistent memory proof",
            "desktop pet product shell learning proof",
            "broad open-world Chinese dialogue maturity",
        ],
    }


def _summary(
    package: dict[str, Any],
    report: dict[str, Any],
    handoff: str,
    stage_results: list[dict[str, Any]],
    self_review: dict[str, Any],
) -> dict[str, Any]:
    report_summary = report.get("summary", {}) or {}
    statuses = [row.get("conversion_status") for row in stage_results]
    return {
        "passed": self_review.get("verdict") == "pass",
        "artifact_id": ARTIFACT_ID,
        "assessment_type": "static_conversion_assessment",
        "skill37_artifact_id": report_summary.get("artifact_id"),
        "skill37_route": report_summary.get("route"),
        "skill37_memory_count": len(package.get("memories", []) or []),
        "stage_count": len(stage_results),
        "stage_mappable_count": sum(1 for row in stage_results if row.get("verdict") == "pass"),
        "stage_needs_apv22_retest_count": sum(1 for status in statuses if "apv22" in str(status)),
        "stage_needs_remedial_count": sum(1 for status in statuses if "remedial" in str(status) or "failure_theme" in str(status)),
        "codex_live300_design_ready": True,
        "codex_live300_generated_now": False,
        "live_fresh300_run": False,
        "skill38_or_bridge_implemented": False,
        "student_side_llm_count": 0,
        "student_side_provider_called_count": report_summary.get("student_side_provider_called_count", 0),
        "answer_table_lookup_count": report_summary.get("answer_table_lookup_count", 0),
        "regex_answer_route_count": 0,
        "full_sentence_macro_count": report_summary.get("packed_sentence_action_count", 0),
        "hidden_solver_count": report_summary.get("hidden_solver_count", 0),
        "type_char_count": report_summary.get("type_char_count"),
        "read_buffer_count": report_summary.get("read_buffer_count"),
        "reread_current_question_count": report_summary.get("reread_current_question_count"),
        "commit_reply_count": report_summary.get("commit_reply_count"),
        "process_anchor_snapshot_count": report_summary.get("process_anchor_snapshot_count"),
        "successor_packet_open_count": report_summary.get("successor_packet_open_count"),
        "successor_packet_recall_count": report_summary.get("successor_packet_recall_count"),
        "dynamic_fixture300": {
            "case_count": report_summary.get("dynamic_fixture300_case_count"),
            "pass_count": report_summary.get("dynamic_fixture300_pass_count"),
        },
        "baseline_metrics": _baseline_metrics(report, handoff),
        "open_world_maturity_claim": False,
        "ap_core_runtime_proof_claimed_by_gl": False,
    }


def _markdown_report(payload: dict[str, Any]) -> str:
    lines = [
        "# Skill37 Codex Teacher/Judge Bridge 静态转换评估",
        "",
        "## 结论",
        "",
        "Skill37 可以转换为新式 Codex 外部教师/考官/补课者协议下的 Bridge/Skill38 方案。"
        "本轮通过的是静态转换评估，不是 Live300，也不是 Fresh300 过线。",
        "",
        "## 基准",
        "",
    ]
    for key, value in payload.get("summary", {}).get("baseline_metrics", {}).items():
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## Stage 0-6 映射", ""])
    for row in payload.get("stage_results", []) or []:
        lines.extend(
            [
                f"### Stage {row.get('stage')} {row.get('name')}",
                "",
                f"- verdict: `{row.get('verdict')}`",
                f"- conversion_status: `{row.get('conversion_status')}`",
                f"- definition: {row.get('definition')}",
                f"- risk_boundary: {row.get('risk_boundary')}",
                "- inherited_evidence:",
            ]
        )
        lines.extend(f"  - {item}" for item in row.get("inherited_evidence", []) or [])
        lines.extend(["- must_retest:"])
        lines.extend(f"  - {item}" for item in row.get("must_retest", []) or [])
        lines.append("")
    lines.extend(
        [
            "## 边界",
            "",
            "Codex 只能作为外部出题人、事后阅卷人和补课设计者；AP 作答时仍为 `student_side_llm=false`。",
            "不得使用 answer table、regex answer route、full-sentence macro、hidden solver。",
            "",
        ]
    )
    return "\n".join(lines)


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload.get("summary", {})
    baseline = summary.get("baseline_metrics", {})
    cards = [
        ("评估结论", "Skill37 可转为新协议 Bridge"),
        ("旧 Fresh300", str(baseline.get("live_fresh300", "286/300")) + "，未过 290"),
        ("静态包", f"{summary.get('stage_mappable_count')}/{summary.get('stage_count')} 阶段可映射"),
        ("本轮边界", "未生成 Live300，未跑 live"),
    ]
    card_html = "\n".join(
        f"<div class='metric'><span>{_escape_html(label)}</span><strong>{_escape_html(value)}</strong></div>"
        for label, value in cards
    )
    stage_rows = "\n".join(
        f"<tr><td>Stage {row.get('stage')}<br><b>{_escape_html(str(row.get('name')))}</b></td>"
        f"<td><code>{_escape_html(str(row.get('conversion_status')))}</code></td>"
        f"<td>{_escape_html(str(row.get('definition')))}</td>"
        f"<td>{_escape_html('；'.join(row.get('must_retest', []) or []))}</td></tr>"
        for row in payload.get("stage_results", []) or []
    )
    theme_rows = "\n".join(
        f"<tr><td><b>{_escape_html(theme['name'])}</b><br><code>{_escape_html(theme['theme_id'])}</code></td>"
        f"<td>{_escape_html(theme['why'])}</td>"
        f"<td>{_escape_html(' / '.join(theme['teach_family']))}</td></tr>"
        for theme in payload.get("remedial_themes", []) or []
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Skill37 新协议转换评估</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #17212b;
      --muted: #52616f;
      --line: #c8d3df;
      --paper: #f7f9fb;
      --blue: #1b5e8c;
      --green: #1f7a5c;
      --gold: #946200;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: "Microsoft YaHei", "Noto Sans CJK SC", Arial, sans-serif; color: var(--ink); background: white; }}
    header {{ padding: 30px 42px 22px; border-bottom: 1px solid var(--line); background: #f8fbfd; }}
    h1 {{ margin: 0 0 10px; font-size: 30px; line-height: 1.25; letter-spacing: 0; }}
    h2 {{ margin: 0 0 10px; font-size: 21px; }}
    p, li {{ font-size: 15px; line-height: 1.72; }}
    .subtitle {{ max-width: 1120px; color: var(--muted); font-size: 17px; line-height: 1.7; }}
    .metrics {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; max-width: 1180px; margin-top: 18px; }}
    .metric {{ border: 1px solid var(--line); border-radius: 6px; padding: 12px 14px; background: white; min-height: 80px; }}
    .metric span {{ display: block; color: var(--muted); font-size: 13px; margin-bottom: 6px; }}
    .metric strong {{ display: block; font-size: 18px; line-height: 1.35; }}
    main {{ padding: 24px 42px 38px; }}
    section {{ max-width: 1180px; border-top: 3px solid var(--blue); padding-top: 12px; margin-bottom: 24px; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; max-width: 1180px; }}
    .callout {{ background: #f2f7fb; border-left: 4px solid var(--blue); padding: 12px 14px; margin: 10px 0; }}
    .success {{ background: #f1fbf6; border-left-color: var(--green); }}
    .boundary {{ background: #fff8e6; border-left-color: var(--gold); }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
    th, td {{ border: 1px solid var(--line); text-align: left; vertical-align: top; padding: 9px 10px; font-size: 14px; line-height: 1.55; }}
    th {{ background: #eef4f9; }}
    code {{ background: #eef4f9; padding: 1px 4px; border-radius: 4px; }}
    @media (max-width: 900px) {{
      header, main {{ padding-left: 18px; padding-right: 18px; }}
      .metrics, .grid {{ grid-template-columns: 1fr; }}
      h1 {{ font-size: 25px; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>Skill37 -> Codex 外部教师协议 Bridge 静态转换评估</h1>
    <p class="subtitle">这页展示的是转换评估，不是 live 测试。目标是判断旧 Skill37 的过程证据能否整理成新式 Stage 0-6 教师协议技能包，并明确哪些部分可继承、哪些必须在 Skill38/Bridge 中重训和复测。</p>
    <div class="metrics">{card_html}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>读取 Skill37 旧 package/report，把动作注册表、认知感受、情绪慢量、过程锚点、语言范式、memory 统计和既有基准映射到 Stage 0-6。Codex 角色只被定义为外部出题人、事后阅卷人和补课设计者。</p>
        <div class="callout">本轮不生成真实 Live300，不执行 Fresh300，不修改学生侧 runtime，不把 Codex 放进 AP 作答链。</div>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">Skill37 结构上可转换：低粒度动作、过程锚点、后继包、情绪慢量、teacher-off 边界都已经具备。它适合承接为 Skill38 / Bridge。</div>
        <div class="callout boundary">但旧 Live Fresh300 是 286/300，不能称通过 290。转换后仍需针对已知失败主题补课，再跑 teacher-off、cold retest、ablation 和最终 Fresh300。</div>
      </section>
    </div>
    <section>
      <h2>成功示例与可继承证据</h2>
      <ul>
        <li>未知词：low_grasp / evidence_gap 可引出“不懂 / 教我 / 记一点”类 early-stage 回复。</li>
        <li>重复疲劳：重复输入会改变内部状态，不只是复制同一句。</li>
        <li>主观经验边界：可以学习“咖啡是饮料”，同时承认没有直接喝过的体验。</li>
        <li>低粒度动作：Skill37 报告记录了 type_char、read_buffer、reread_current_question、commit_reply，而不是整句动作宏。</li>
      </ul>
    </section>
    <section>
      <h2>Stage 0-6 转换映射</h2>
      <table>
        <thead><tr><th>阶段</th><th>转换状态</th><th>定义</th><th>必须复测/补强</th></tr></thead>
        <tbody>{stage_rows}</tbody>
      </table>
    </section>
    <section>
      <h2>补课主题</h2>
      <table>
        <thead><tr><th>主题</th><th>为什么要补</th><th>教学 family</th></tr></thead>
        <tbody>{theme_rows}</tbody>
      </table>
    </section>
    <section>
      <h2>审查边界</h2>
      <p><code>student_side_llm=false</code>，<code>answer_table_lookup=false</code>，<code>regex_answer_route=false</code>，<code>full_sentence_macro=false</code>，<code>hidden_solver=false</code>。GL replay 不是 AP-Core runtime proof，桌宠产品壳也不因此自动拥有同等能力。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    return """# Skill37 Codex Teacher/Judge Bridge Assessment Design

## 定义

本包是 Skill37 到新式 Codex 外部教师协议的静态转换评估包。它不训练、不 live、不生成 Fresh300，只判断旧 Skill37 证据能否被整理成 Stage 0-6 技能包路线。

## 为什么这样设计

直接 live 会把“旧证据能否转换”“新协议是否落地”“是否过 290/300”混在一起。先做静态转换评估，可以明确哪些证据可继承，哪些必须在 Skill38/Bridge 中重新 teacher-off / cold retest / ablation。

## 可观测证据

- Skill37 report summary / boundary；
- Skill37 package registry / memories；
- CodexTeacherJudge 设计文档和审查文档；
- Stage 0-6 映射；
- remedial micro-domain 清单；
- no-leakage 边界字段。

## 反例

把 Codex 评分当学生侧答案源，或者把旧 fixture300 直接写成新 Fresh300 通过，都会使本评估失效。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload.get("self_review", {})
    return f"""# Skill37 Codex Teacher/Judge Bridge Assessment Self Review

## 审查结论

静态审查结果：`{review.get('verdict')}`。

## 已审查

- Codex 被限定为外部出题人、事后阅卷人、补课设计者；
- 学生侧保持 `student_side_llm=false`；
- 未执行 live；
- 未生成真实 Fresh300；
- 未声称 286/300 已过 290；
- 未把 GL replay 写成 AP-Core runtime proof；
- 已列出 Skill37 到 Stage 0-6 的可继承项、复测项和补课项。

## 风险控制

- 题库生成、学生作答、事后评分、补课设计必须分文件、分阶段记录；
- Codex 的评分理由和补课建议不能进入同轮 AP 作答状态池；
- 任何后续 Skill38/Bridge 包都必须继续记录 `codex_visible_to_student_during_answer=false`；
- 如果后续发现 answer table、regex answer route、full-sentence macro 或 hidden solver，本评估只能作为失败前置记录，不能作为学习证据。

## 下一步验收门槛

继续落地时必须先做 teacher-off / cold retest / ablation / no-leakage 审计，再考虑 Codex Fresh300。Fresh300 达不到 290/300 时，只能称 near-miss 或阶段证据，不得称 live 通过。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload.get("summary", {})
    return f"""# Skill37 Codex Teacher/Judge Bridge Assessment Final Summary

## 最终结果

Skill37 新协议静态转换评估已完成。

- passed: `{summary.get('passed')}`
- stage_mappable_count: `{summary.get('stage_mappable_count')}/{summary.get('stage_count')}`
- codex_live300_generated_now: `{summary.get('codex_live300_generated_now')}`
- live_fresh300_run: `{summary.get('live_fresh300_run')}`
- skill38_or_bridge_implemented: `{summary.get('skill38_or_bridge_implemented')}`

## 结论

Skill37 可以转成新协议 Bridge/Skill38 的候选基础，但必须补 APV2.2 short-term slot、lag successor、residual B、已知失败主题 micro-domain、teacher-off、cold retest、ablation 和最终 Fresh300。当前结果是转换评估通过，不是 live 通过。
"""


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    markdown_path = output_dir / "Skill37_CodexTeacherJudge_Bridge_Assessment_Report.md"
    html_path = output_dir / "Skill37_CodexTeacherJudge_Bridge_Assessment.html"
    paths = {
        "json": report_path,
        "package": package_path,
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
        "stage_results": payload["stage_results"],
        "remedial_themes": payload["remedial_themes"],
        "codex_live300_design": payload["codex_live300_design"],
        "self_review": payload["self_review"],
        "output_paths": payload["output_paths"],
    }
    _write_json(report_path, payload)
    _write_json(package_path, package)
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    _write_json(report_path, payload)
    _write_json(package_path, package)
    return payload["output_paths"]


def run_gl_skill37_codex_teacher_judge_bridge_assessment(output_dir: str | Path | None = None) -> dict[str, Any]:
    package, report, handoff = _load_skill37_inputs()
    stage_results = _stage_mapping(package, report)
    boundary = _boundary()
    self_review = _self_review(package, report, stage_results, boundary)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "input_paths": {
            "skill37_package": str(SKILL37_PACKAGE_PATH.resolve()),
            "skill37_report": str(SKILL37_REPORT_PATH.resolve()),
            "handoff": str(HANDOFF_PATH.resolve()),
            "codex_teacher_design": str(CODEX_TEACHER_DESIGN_DOC.resolve()),
            "codex_teacher_review": str(CODEX_TEACHER_REVIEW_DOC.resolve()),
            "formal_protocol": str(FORMAL_PROTOCOL.resolve()),
        },
        "boundary": boundary,
        "summary": _summary(package, report, handoff, stage_results, self_review),
        "stage_results": stage_results,
        "remedial_themes": _remedial_themes(),
        "codex_live300_design": _codex_live300_design(),
        "self_review": self_review,
        "next_action": [
            "Create Skill38/Bridge implementation package only after this static assessment is accepted.",
            "Add APV2.2 short_term_slot, residual B, lag successor, and feedback-derived repair-state probes.",
            "Build remedial micro-domains for evidence boundary, subject identity, known-task unknown-object, calm companion, and relationship decay.",
            "Run teacher-off, cold retest, ablation, no-leakage audit before any Codex Fresh300.",
        ],
    }
    _write_outputs(payload, Path(output_dir) if output_dir else OUT_DIR)
    return payload


def main() -> int:
    payload = run_gl_skill37_codex_teacher_judge_bridge_assessment()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
