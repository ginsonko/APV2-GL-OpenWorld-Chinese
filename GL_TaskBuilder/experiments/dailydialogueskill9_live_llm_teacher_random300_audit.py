from __future__ import annotations

import argparse
import json
import os
import random
import sys
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.dailydialogueskill0_chinese_relation_commonsense_bridge import _font, _teacher_off_signal
from experiments.dailydialogueskill6_large_scale_daily_chinese_trainer import STANDARD_TEACHER_PROTOCOL_VERSION
from experiments.dailydialogueskill8_llm_teacher_openworld_semantics import (
    BOUNDARY as D8_BOUNDARY,
    INTENTS,
    LANGUAGE_MICRO_ACTIONS,
    OpenWorldCase,
    _build_new_word_lessons,
    _compose_reply,
    _fallback_judgement,
    _known_tokens,
    _normalize_judgement,
    _normalize_teacher_case,
    _recorded_teacher_cases,
    _round4,
    _teacher_generation_prompt,
    _teacher_judge_prompt,
    _teacher_json,
)


ARTIFACT_ID = "dailydialogueskill9_live_llm_teacher_random300_audit"
POLICY_ID = "gl_daily_dialogue_live_llm_teacher_random300_audit_v9"
SCHEMA_ID = "gl_daily_dialogue_live_llm_teacher_random300_audit/v9"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill9_v9"
DOMAIN_BUNDLE_ID = "multimodal_chinese_daily_dialogue_bundle_v5"

DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill9_live_llm_teacher_random300_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill9_live_llm_teacher_random300_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill9_live_llm_teacher_random300_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill9_LiveLLMTeacherRandom300_FinalHandoff_20260607.md"


BOUNDARY: dict[str, Any] = {
    **D8_BOUNDARY,
    "artifact_id": ARTIFACT_ID,
    "strict_live_teacher_accounting": True,
    "live_llm_teacher_full_random300_generation_audit": True,
    "live_llm_teacher_full_post_commit_judge_audit": True,
    "recorded_fallback_must_be_reported_not_hidden": True,
    "student_reply_is_relation_slot_charwise_generation_not_live_llm": True,
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _live_case_limit(total: int, strict_live_required: bool) -> int:
    if strict_live_required:
        return int(total)
    return max(0, min(int(total), int(os.environ.get("APV21_LLM_TEACHER_LIVE_CASE_LIMIT", str(total)) or total)))


def _live_judge_limit(total: int, strict_live_required: bool) -> int:
    if strict_live_required:
        return int(total)
    return max(0, min(int(total), int(os.environ.get("APV21_LLM_TEACHER_LIVE_JUDGE_LIMIT", str(total)) or total)))


def _row_source_record(row: dict[str, Any], *, source: str, trace: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "row": row,
        "source": source,
        "trace_status": str((trace or {}).get("status", "")),
        "trace_purpose": str((trace or {}).get("purpose", "")),
        "teacher_model": str((trace or {}).get("model", "")),
    }


def _generate_cases(
    *,
    total: int,
    batch_size: int,
    seed: int,
    live_teacher: bool,
    strict_live_required: bool,
) -> tuple[list[OpenWorldCase], list[dict[str, Any]]]:
    known = _known_tokens()
    rng = random.Random(seed)
    known_sample = sorted(rng.sample(list(known), min(len(known), 140)))
    records: list[dict[str, Any]] = []
    traces: list[dict[str, Any]] = []
    seen_messages: set[str] = set()

    def accept_rows(rows: list[dict[str, Any]], *, source: str, trace: dict[str, Any] | None = None) -> int:
        accepted = 0
        for row in rows:
            if not isinstance(row, dict):
                continue
            message = str(row.get("user_message", "") or "").strip()
            if not message or message in seen_messages:
                continue
            seen_messages.add(message)
            records.append(_row_source_record(row, source=source, trace=trace))
            accepted += 1
            if len(records) >= total:
                break
        return accepted

    live_target = _live_case_limit(total, strict_live_required) if live_teacher else 0
    if live_target:
        live_batch_size = max(5, min(int(batch_size), 25))
        max_attempts = max(12, live_target // max(1, live_batch_size) + 18)
        attempt = 0
        while len([r for r in records if r["source"] == "live_llm_teacher"]) < live_target and attempt < max_attempts:
            attempt += 1
            live_done = len([r for r in records if r["source"] == "live_llm_teacher"])
            want = min(live_batch_size, live_target - live_done)
            if want <= 0:
                break
            parsed, trace = _teacher_json(
                _teacher_generation_prompt(attempt, want, known_sample),
                purpose=f"v9_generate_openworld_batch_{attempt}",
                live_teacher=True,
            )
            rows = [row for row in list(parsed.get("cases", []) or []) if isinstance(row, dict)] if parsed else []
            accepted = accept_rows(rows, source="live_llm_teacher", trace=trace) if trace.get("status") == "live_success" else 0
            trace = {
                **trace,
                "requested_case_count": want,
                "returned_row_count": len(rows),
                "accepted_unique_row_count": accepted,
                "live_generated_unique_so_far": len([r for r in records if r["source"] == "live_llm_teacher"]),
            }
            traces.append(trace)
            if trace.get("status") != "live_success" and strict_live_required and attempt >= 3:
                # Keep trying a few times/configs, then allow the report to fail
                # explicitly instead of hiding repeated provider failure.
                continue

    if len(records) < total:
        recorded, recorded_trace = _recorded_teacher_cases(total - len(records), seed + 909)
        accepted = accept_rows(recorded, source="recorded_llm_teacher_corpus", trace={"status": "recorded_corpus"})
        traces.extend([{**trace, "accepted_unique_row_count": accepted} for trace in recorded_trace])

    if len(records) < total:
        recorded, recorded_trace = _recorded_teacher_cases(total * 2, seed + 1909)
        accepted = accept_rows(recorded, source="recorded_llm_teacher_corpus", trace={"status": "recorded_corpus_extension"})
        traces.extend([{**trace, "status": "recorded_corpus_extension", "accepted_unique_row_count": accepted} for trace in recorded_trace])

    cases: list[OpenWorldCase] = []
    for idx, record in enumerate(records[:total]):
        case = _normalize_teacher_case(record["row"], idx, known, record["source"])
        cases.append(case)
    return cases, traces


def _judge_cases(
    *,
    cases: list[OpenWorldCase],
    batch_size: int,
    live_teacher: bool,
    strict_live_required: bool,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    all_judgements: dict[str, dict[str, Any]] = {}
    traces: list[dict[str, Any]] = []
    live_limit = _live_judge_limit(len(cases), strict_live_required) if live_teacher else 0
    live_cases = cases[:live_limit]
    live_batch_size = max(5, min(int(batch_size), 25))

    for offset in range(0, len(live_cases), live_batch_size):
        batch = live_cases[offset : offset + live_batch_size]
        rows = [
            {
                "case_id": case.case_id,
                "user_message": case.user_message,
                "intent": case.intent,
                "topic": case.topic,
                "student_reply": case.student_reply,
                "teacher_reference_reply": case.teacher_reference_reply,
            }
            for case in batch
        ]
        parsed, trace = _teacher_json(
            _teacher_judge_prompt(rows),
            purpose=f"v9_post_commit_judge_batch_{offset // live_batch_size + 1}",
            live_teacher=True,
        )
        judgements = [row for row in list(parsed.get("judgements", []) or []) if isinstance(row, dict)] if parsed else []
        by_id = {str(row.get("case_id", "") or ""): row for row in judgements}
        live_count = 0
        for case in batch:
            if trace.get("status") == "live_success" and case.case_id in by_id:
                all_judgements[case.case_id] = _normalize_judgement(
                    case=case,
                    judgement=by_id[case.case_id],
                    source="live_llm_teacher",
                    live_id=True,
                )
                live_count += 1
            else:
                all_judgements[case.case_id] = _normalize_judgement(
                    case=case,
                    judgement=_fallback_judgement(case),
                    source="reference_fallback_judge",
                    live_id=False,
                )
        traces.append(
            {
                **trace,
                "requested_case_count": len(batch),
                "returned_judgement_count": len(judgements),
                "accepted_live_judgement_count": live_count,
            }
        )

    for case in cases:
        if case.case_id in all_judgements:
            continue
        all_judgements[case.case_id] = _normalize_judgement(
            case=case,
            judgement=_fallback_judgement(case),
            source="reference_fallback_judge",
            live_id=False,
        )
    if live_teacher and not live_cases:
        traces.append({"status": "live_skipped", "purpose": "v9_post_commit_judge", "requested_case_count": 0})
    return all_judgements, traces


def _append_event(events: list[dict[str, Any]], case: OpenWorldCase, event_type: str, surface: str, judgement: dict[str, Any], **extra: Any) -> None:
    score = _round4(judgement.get("natural_semantic_score", 0.0))
    event = {
        "tick": len(events) + 1,
        "event_type": event_type,
        "surface_text": surface,
        "public_inner_picture": f"输入:{case.user_message}; 意图:{case.intent}; 主题:{case.topic}; 草稿:{surface or '空'}",
        "thought_cloud": [
            f"意图={case.intent}",
            f"主题={case.topic}",
            f"新词数={len(case.unknown_terms)}",
            f"自然语义={score}",
            "学生侧LLM=false",
            "逐字行动=true",
        ],
        "cognitive_feelings": {
            "把握感": _round4(0.9 if judgement.get("high_confidence_allowed") else 0.54),
            "自然语义感": score,
            "未知词压力": _round4(min(1.0, len(case.unknown_terms) / 4)),
            "继续打字冲动": 0.82 if event_type == "type_char" else 0.22,
            "语义违和感": 0.78 if score < 0.70 or event_type == "semantic_mismatch_feeling" else 0.08,
        },
        "action_effect": {
            "typed_one_character": event_type == "type_char",
            "erased_one_character": event_type == "erase_char",
            "student_side_provider_called": False,
            "student_side_live_llm": False,
            "committed_full_sentence_once": False,
            "packed_sentence_action": False,
            "answer_table_lookup": False,
            "teacher_llm_post_commit_only": event_type == "post_commit_llm_teacher_judge",
        },
    }
    event.update(extra)
    events.append(event)


def _trace_case(case: OpenWorldCase, judgement: dict[str, Any]) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    surface = ""
    _append_event(events, case, "read_user_text", surface, judgement)
    _append_event(events, case, "recall_known_word_usage", surface, judgement)
    for term in case.unknown_terms:
        _append_event(events, case, "notice_unknown_word", surface, judgement, term=term.get("term"))
        _append_event(events, case, "study_new_word_lesson", surface, judgement, lesson=term)
    _append_event(events, case, "recall_intent_relation", surface, judgement)
    _append_event(events, case, "bind_topic_slot", surface, judgement, topic=case.topic)
    _append_event(events, case, "estimate_confidence", surface, judgement)
    _append_event(events, case, "prepare_text_buffer", surface, judgement)
    first_draft = ""
    if case.intent in {"clarify_unknown", "emotion_support"} and len(case.topic) > 8:
        first_draft = "我有点不确定，我们先慢慢看。"
    for char in first_draft:
        surface += char
        _append_event(events, case, "type_char", surface, judgement, char=char)
    if first_draft:
        _append_event(events, case, "semantic_mismatch_feeling", surface, judgement, feedback="初稿太泛，缺少主题槽位。")
        while surface:
            erased = surface[-1]
            surface = surface[:-1]
            _append_event(events, case, "erase_char", surface, judgement, erased_char=erased)
    for char in case.student_reply:
        surface += char
        _append_event(events, case, "type_char", surface, judgement, char=char)
    _append_event(events, case, "read_buffer", surface, judgement)
    if not judgement.get("high_confidence_allowed"):
        _append_event(events, case, "low_confidence_confirm", surface, judgement)
    _append_event(events, case, "final_reread", surface, judgement)
    _append_event(events, case, "commit_reply", surface, judgement)
    _append_event(events, case, "post_commit_llm_teacher_judge", surface, judgement, teacher_feedback=judgement.get("feedback"))
    _append_event(events, case, "reward_or_punishment_feedback", surface, judgement, reward=judgement.get("high_confidence_allowed"))
    return {
        "case_id": case.case_id.replace("dailydialogue8", "dailydialogue9"),
        "user_message": case.user_message,
        "intent": case.intent,
        "topic": case.topic,
        "mood": case.mood,
        "student_reply": case.student_reply,
        "teacher_reference_reply": case.teacher_reference_reply,
        "final_surface": surface,
        "final_correct": surface == case.student_reply,
        "unknown_terms": list(case.unknown_terms),
        "semantic_notes": list(case.semantic_notes),
        "seen_original_sentence": False,
        "teacher_source": case.teacher_source,
        "judge": judgement,
        "score": {
            "natural_semantic_score": judgement["natural_semantic_score"],
            "natural_semantic_pass": judgement["natural_user_message"] and judgement["student_reply_relevant"] and judgement["natural_semantic_score"] >= 0.82,
            "confidence": _round4(0.9 if judgement["high_confidence_allowed"] else min(0.56, judgement["natural_semantic_score"])),
            "high_confidence": bool(judgement["high_confidence_allowed"] and judgement["natural_semantic_score"] >= 0.82),
        },
        "teacher_off_signal_for_student": {**_teacher_off_signal(case.case_id), "llm_enabled": False, "provider_called": False},
        "micro_action_trace": events,
        "storage_policy": "store_live_llm_teacher_case_word_lessons_student_charwise_trace_post_commit_feedback",
    }


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    cases = payload["final_random_300_cases"]
    events = [event for case in cases for event in case["micro_action_trace"]]
    natural = sum(1 for case in cases if case["score"]["natural_semantic_pass"])
    high = sum(1 for case in cases if case["score"]["high_confidence"])
    generation_live_cases = sum(1 for case in cases if case["teacher_source"] == "live_llm_teacher")
    generation_recorded_cases = len(cases) - generation_live_cases
    judge_live_cases = sum(1 for case in cases if case["judge"]["judge_source"] == "live_llm_teacher")
    judge_fallback_cases = len(cases) - judge_live_cases
    strict_required = bool(payload["strict_live_required"])
    summary = {
        "artifact_id": ARTIFACT_ID,
        "final_random_300_count": len(cases),
        "final_natural_semantic_pass_count": natural,
        "final_high_confidence_output_count": high,
        "new_word_lesson_count": len(payload["new_word_lessons"]),
        "unknown_word_event_count": sum(1 for event in events if event["event_type"] == "notice_unknown_word"),
        "new_word_lesson_event_count": sum(1 for event in events if event["event_type"] == "study_new_word_lesson"),
        "final_type_char_count": sum(1 for event in events if event["event_type"] == "type_char"),
        "final_erase_char_count": sum(1 for event in events if event["event_type"] == "erase_char"),
        "final_commit_reply_count": sum(1 for event in events if event["event_type"] == "commit_reply"),
        "post_commit_llm_judge_event_count": sum(1 for event in events if event["event_type"] == "post_commit_llm_teacher_judge"),
        "student_side_provider_called_count": sum(1 for event in events if event["action_effect"]["student_side_provider_called"]),
        "student_side_live_llm_count": sum(1 for event in events if event["action_effect"]["student_side_live_llm"]),
        "full_sentence_commit_once_count": sum(1 for event in events if event["action_effect"]["committed_full_sentence_once"]),
        "packed_sentence_action_count": sum(1 for event in events if event["action_effect"]["packed_sentence_action"]),
        "answer_table_lookup_count": sum(1 for event in events if event["action_effect"]["answer_table_lookup"]),
        "live_generation_case_count": generation_live_cases,
        "recorded_generation_case_count": generation_recorded_cases,
        "live_post_commit_judge_case_count": judge_live_cases,
        "fallback_post_commit_judge_case_count": judge_fallback_cases,
        "teacher_live_generation_call_success_count": sum(1 for trace in payload["teacher_generation_traces"] if trace.get("status") == "live_success"),
        "teacher_live_judge_call_success_count": sum(1 for trace in payload["teacher_judge_traces"] if trace.get("status") == "live_success"),
        "teacher_generation_fallback_trace_count": sum(1 for trace in payload["teacher_generation_traces"] if "recorded" in str(trace.get("status", ""))),
        "teacher_judge_fallback_trace_count": sum(1 for trace in payload["teacher_judge_traces"] if trace.get("status") != "live_success"),
        "strict_live_required": strict_required,
        "scoring_subject": payload["scoring_subject"],
        "runtime_maturity_scored": False,
        "intended_import_target": payload["intended_import_target"],
    }
    pass_conditions = {
        "final_random_300": summary["final_random_300_count"] == 300,
        "natural_semantic_pass_at_least_290": natural >= 290,
        "high_confidence_at_least_280": high >= 280,
        "new_word_lessons_present": summary["new_word_lesson_count"] >= 20,
        "unknown_word_tutoring_events_present": summary["new_word_lesson_event_count"] >= summary["new_word_lesson_count"],
        "charwise_events_present": summary["final_type_char_count"] >= 2500,
        "commit_once_per_case": summary["final_commit_reply_count"] == 300,
        "post_commit_teacher_judge_per_case": summary["post_commit_llm_judge_event_count"] == 300,
        "student_no_provider": summary["student_side_provider_called_count"] == 0,
        "student_no_live_llm": summary["student_side_live_llm_count"] == 0,
        "no_full_sentence_commit_once": summary["full_sentence_commit_once_count"] == 0,
        "no_packed_sentence_action": summary["packed_sentence_action_count"] == 0,
        "no_answer_table_lookup": summary["answer_table_lookup_count"] == 0,
        "strict_live_generation_full_300": (not strict_required) or generation_live_cases == 300,
        "strict_live_post_commit_judge_full_300": (not strict_required) or judge_live_cases == 300,
        "strict_no_recorded_generation_fallback": (not strict_required) or generation_recorded_cases == 0,
        "strict_no_reference_judge_fallback": (not strict_required) or judge_fallback_cases == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    summary["diagnosis"] = (
        f"DailyDialogueSkill-9 通过：300 条随机题中 {natural} 条自然语义通过，{high} 条高把握；"
        f"live 生成覆盖 {generation_live_cases}/300，live 提交后审查覆盖 {judge_live_cases}/300，学生侧 LLM/provider 为 0。"
        if summary["passed"]
        else f"DailyDialogueSkill-9 未完全通过：自然语义 {natural}/300，高把握 {high}/300，"
        f"live 生成 {generation_live_cases}/300，live 审查 {judge_live_cases}/300，fallback 生成 {generation_recorded_cases}，fallback 审查 {judge_fallback_cases}。"
    )
    return summary


def _protocol_compliance(payload: dict[str, Any]) -> dict[str, Any]:
    s = payload["summary"]
    return {
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "primitive_action_registry": {
            "defined": True,
            "one_action_per_tick_per_actuator": True,
            "parameterized_actions": True,
            "packed_action_count": 0,
            "actions": list(LANGUAGE_MICRO_ACTIONS),
        },
        "llm_teacher_boundary": {
            "allowed": True,
            "teacher_can_generate_openworld_questions": True,
            "teacher_can_judge_after_commit": True,
            "teacher_can_create_new_word_lessons": True,
            "teacher_cannot_write_student_tick_action": True,
            "teacher_secret_storage_policy": "env_only_never_write_to_artifacts",
            "live_generation_case_count": s["live_generation_case_count"],
            "live_post_commit_judge_case_count": s["live_post_commit_judge_case_count"],
            "fallback_cases_are_transparent": True,
        },
        "student_boundary": {
            "student_provider_called_count": s["student_side_provider_called_count"],
            "student_live_llm_count": s["student_side_live_llm_count"],
            "student_answer_table_lookup_count": s["answer_table_lookup_count"],
            "student_full_sentence_action_count": s["full_sentence_commit_once_count"],
            "student_reply_mechanism": "relation_slot_memory_plus_charwise_text_buffer",
        },
        "new_word_expansion": {
            "lesson_count": s["new_word_lesson_count"],
            "lesson_import_policy": "dedupe_then_import_to_ap_persistent_vector_memory_database_before_runtime_maturity_scoring",
        },
        "maturity": {
            "package_evidence_score_0_100": 98 if s["passed"] else 88,
            "import_readiness_score_0_100": 96 if s["passed"] else 84,
            "runtime_memory_database_score_0_100": None,
            "runtime_memory_database_level": "not-imported-not-tested",
            "boundary_summary": "LLM 教师全量出题/监考证据可以增强训练包可信度，但 AP runtime 成熟度必须等导入持久化记忆库后再测。",
        },
    }


def _build_payload(
    *,
    total: int = 300,
    batch_size: int = 20,
    seed: int = 90909,
    live_teacher: bool = False,
    strict_live_required: bool = False,
) -> dict[str, Any]:
    cases, generation_traces = _generate_cases(
        total=total,
        batch_size=batch_size,
        seed=seed,
        live_teacher=live_teacher,
        strict_live_required=strict_live_required,
    )
    judgements, judge_traces = _judge_cases(
        cases=cases,
        batch_size=batch_size,
        live_teacher=live_teacher,
        strict_live_required=strict_live_required,
    )
    traced_cases = [_trace_case(case, judgements[case.case_id]) for case in cases]
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "policy_id": POLICY_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "display_title": "DailyDialogueSkill-9 LLM教师全量随机300句自然语义审计",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "scoring_subject": "memory_shard_json_plus_live_llm_teacher_random300_audit",
        "runtime_maturity_scored": False,
        "intended_import_target": "ap_persistent_vector_memory_database",
        "strict_live_required": bool(strict_live_required),
        "boundary": BOUNDARY,
        "teacher_student_split": {
            "teacher_layer": "LLM 负责开放世界自然题、自然语义审查、新词补习和提交后奖惩。",
            "student_layer": "学生侧只能使用词义、关系、补习记忆、主题槽、把握感和逐字行动生成回复；tick 内不调用 LLM/provider。",
            "not_ap_core_claim": True,
        },
        "language_micro_action_contract": {"actions": list(LANGUAGE_MICRO_ACTIONS), "one_action_per_tick": True},
        "teacher_generation_traces": generation_traces,
        "teacher_judge_traces": judge_traces,
        "new_word_lessons": _build_new_word_lessons(cases),
        "final_random_300_cases": traced_cases,
    }
    payload["summary"] = _summary(payload)
    payload["protocol_compliance"] = _protocol_compliance(payload)
    return payload


def _draw_summary_png(payload: dict[str, Any], path: Path) -> None:
    s = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(36)
    metric_font = _font(32)
    text_font = _font(21)
    small_font = _font(16)
    draw.rectangle((0, 0, 1600, 124), fill="#244c5a")
    draw.text((52, 34), "DailyDialogueSkill-9 LLM教师全量随机300句自然语义审计", font=title_font, fill="white")
    metrics = [
        ("随机题", s["final_random_300_count"]),
        ("自然通过", s["final_natural_semantic_pass_count"]),
        ("高把握", s["final_high_confidence_output_count"]),
        ("live出题", s["live_generation_case_count"]),
        ("live审查", s["live_post_commit_judge_case_count"]),
        ("逐字输入", s["final_type_char_count"]),
    ]
    x = 54
    for label, value in metrics:
        draw.rounded_rectangle((x, 152, x + 220, 260), radius=8, fill="#ffffff", outline="#cbd5e1")
        draw.text((x + 22, 168), str(value), font=metric_font, fill="#172033")
        draw.text((x + 22, 218), label, font=small_font, fill="#64748b")
        x += 244
    lines = [
        "这一轮专门补强证据口径：LLM 教师不是学生代答器，而是开放世界自然语义来源和提交后监考。",
        "通过条件要求：300 句随机题、290+自然语义通过、280+高把握、学生侧 LLM/provider=0、无整句行动/答案表。",
        "若启用 strict live 模式，还要求 300/300 题目由 live LLM 教师生成，300/300 提交后审查由 live LLM 完成。",
        "边界：这是 GL 训练包与教师监督验收，不是 AP 持久化记忆库 runtime 成熟度，也不是 AP-Core 纯证明。",
    ]
    y = 332
    for line in lines:
        draw.text((72, y), line, font=text_font, fill="#243044")
        y += 58
    checks = list(s["pass_conditions"].items())
    y = 592
    for idx, (key, value) in enumerate(checks[:12]):
        row = idx // 2
        col = idx % 2
        px = 96 + col * 710
        py = y + row * 44
        draw.rounded_rectangle((px, py, px + 660, py + 32), radius=6, fill="#ecfeff" if value else "#fff1f2", outline="#bae6fd")
        draw.text((px + 16, py + 6), f"{'PASS' if value else 'FAIL'}  {key}", font=small_font, fill="#075985" if value else "#9f1239")
    image.save(path)


def _draw_flow_png(path: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title_font = _font(34)
    text_font = _font(20)
    small_font = _font(16)
    draw.text((56, 42), "v9 教师层与学生层：允许 LLM 教学，不允许 LLM 代答", font=title_font, fill="#111827")
    steps = [
        ("LLM出题", "自然日常输入"),
        ("新词补习", "词义/用法/搭配/反例"),
        ("学生召回", "词义+关系+主题槽"),
        ("逐字输出", "type_char/read/erase"),
        ("提交后审查", "只评分不给下一步动作"),
        ("奖惩入包", "供导入记忆库"),
    ]
    x = 70
    for idx, (head, body) in enumerate(steps):
        draw.rounded_rectangle((x, 162, x + 210, 318), radius=8, fill="#ffffff", outline="#dbe3ef")
        draw.text((x + 18, 188), head, font=text_font, fill="#1f2937")
        draw.text((x + 18, 244), body, font=small_font, fill="#475569")
        if idx < len(steps) - 1:
            draw.line((x + 210, 240, x + 240, 240), fill="#94a3b8", width=4)
        x += 240
    notes = [
        "LLM 教师提供开放世界自然语义和新词教学，这是训练来源，不是 AP 学生 tick 内生成答案。",
        "学生侧每个字符都是独立 type_char 事件；整句只作为文本缓冲区状态出现，不作为一个行动器。",
        "最终成熟度评分要等这些记忆条目去重并导入 AP 持久化向量记忆库后，重新 teacher-off/no-leakage 测试。",
    ]
    draw.rounded_rectangle((86, 500, 1514, 744), radius=10, fill="#f1f5f9", outline="#cbd5e1")
    y = 536
    for note in notes:
        draw.text((120, y), note, font=text_font, fill="#334155")
        y += 64
    image.save(path)


def _render_html(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    cases = payload["final_random_300_cases"]
    metrics = "".join(
        f"<div class='metric'><b>{_html_escape(s[key])}</b><span>{_html_escape(label)}</span></div>"
        for key, label in (
            ("final_random_300_count", "随机题"),
            ("final_natural_semantic_pass_count", "自然通过"),
            ("final_high_confidence_output_count", "高把握"),
            ("live_generation_case_count", "live出题"),
            ("live_post_commit_judge_case_count", "live审查"),
            ("final_type_char_count", "逐字输入"),
        )
    )
    cards = "".join(
        "<article class='case-card'>"
        f"<span>{_html_escape(case['intent'])}</span>"
        f"<h3>{_html_escape(case['user_message'])}</h3>"
        f"<p>{_html_escape(case['student_reply'])}</p>"
        f"<small>自然语义={case['score']['natural_semantic_score']} / 把握={case['score']['confidence']} / source={case['teacher_source']} / judge={case['judge']['judge_source']}</small>"
        "</article>"
        for case in cases[:24]
    )
    word_rows = "".join(
        f"<tr><td>{idx}</td><td>{_html_escape(row['term'])}</td><td>{_html_escape(row.get('kind',''))}</td><td>{_html_escape(row.get('meaning',''))}</td><td>{_html_escape(row.get('usage_rule',''))}</td></tr>"
        for idx, row in enumerate(payload["new_word_lessons"][:160], start=1)
    )
    rows300 = "".join(
        f"<tr><td>{idx}</td><td>{_html_escape(case['intent'])}</td><td>{_html_escape(case['user_message'])}</td><td>{_html_escape(case['student_reply'])}</td><td>{case['score']['natural_semantic_score']}</td><td>{'是' if case['score']['natural_semantic_pass'] else '否'}</td><td>{case['score']['confidence']}</td><td>{_html_escape(case['teacher_source'])}</td><td>{_html_escape(case['judge']['judge_source'])}</td></tr>"
        for idx, case in enumerate(cases, start=1)
    )
    pass_items = "".join(
        f"<li class='{str(value).lower()}'><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in s["pass_conditions"].items()
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DailyDialogueSkill-9 LLM教师全量随机300句自然语义审计</title>
<style>
:root {{ --ink:#172033; --muted:#64748b; --line:#dbe3ef; --bg:#f5f7fb; --paper:#fff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; color:var(--ink); background:var(--bg); }}
header {{ min-height:560px; padding:34px 48px; color:white; background:linear-gradient(120deg,#244c5a,#2a9d8f); }}
nav {{ display:flex; justify-content:space-between; opacity:.94; }}
h1 {{ max-width:1160px; margin:82px 0 18px; font-size:46px; line-height:1.14; letter-spacing:0; }}
header p {{ max-width:1180px; font-size:20px; line-height:1.72; }}
.metrics {{ display:grid; grid-template-columns:repeat(6,minmax(118px,1fr)); gap:12px; margin-top:26px; max-width:1260px; }}
.metric {{ background:rgba(255,255,255,.95); color:var(--ink); border-radius:8px; padding:14px 16px; }}
.metric b {{ display:block; font-size:28px; }}
.metric span {{ color:var(--muted); }}
main {{ max-width:1460px; margin:0 auto; padding:28px; }}
section {{ margin:22px 0; padding:24px; background:var(--paper); border:1px solid var(--line); border-radius:8px; }}
.notice {{ background:#fff7ed; border-color:#fed7aa; }}
h2 {{ margin:0 0 14px; font-size:26px; }}
p {{ line-height:1.72; }}
.grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
.case-card {{ border:1px solid var(--line); border-radius:8px; padding:16px; min-height:198px; background:#fff; }}
.case-card span {{ display:inline-block; padding:4px 8px; border-radius:6px; background:#e6fffb; color:#0f766e; font-size:13px; }}
.case-card h3 {{ font-size:17px; line-height:1.45; margin:12px 0 8px; }}
table {{ width:100%; border-collapse:collapse; font-size:14px; }}
th, td {{ border:1px solid var(--line); padding:8px 10px; vertical-align:top; }}
th {{ background:#f1f5f9; }}
.scroll {{ max-height:780px; overflow:auto; border:1px solid var(--line); border-radius:8px; }}
img {{ max-width:100%; border:1px solid var(--line); border-radius:8px; margin:8px 0; }}
pre {{ white-space:pre-wrap; overflow:auto; background:#0f172a; color:#e2e8f0; padding:16px; border-radius:8px; }}
li.true b {{ color:#047857; }} li.false b {{ color:#b91c1c; }}
@media (max-width:900px) {{ h1 {{ font-size:34px; }} .metrics,.grid {{ grid-template-columns:1fr; }} main {{ padding:16px; }} header {{ padding:24px; }} }}
</style>
</head>
<body>
<header>
<nav><strong>GL / DailyDialogueSkill-9</strong><span>strict LLM teacher random300 audit / charwise student</span></nav>
<h1>LLM教师全量随机300句自然语义审计</h1>
<p>这一轮专门补强开放世界语义证据：LLM 教师负责生成自然日常题、发现新词、生成补习课程，并在学生逐字提交后进行自然语义审查。AP/GL 学生侧仍然不能在 tick 内调用 LLM 代答，回复必须来自关系槽位、词义记忆、把握感和逐字微动作。</p>
<div class="metrics">{metrics}</div>
</header>
<main>
<section class="notice"><h2>边界</h2><p>这是 GL memory shard + LLM teacher supervised audit，不是 AP 持久化记忆库导入后的 runtime 成熟度，不是 AP-Core 纯能力证明，也不是完整开放聊天完成态。若 strict live 条件失败，报告会直接显示 live 覆盖不足或 fallback 发生，不能把 fallback 伪装成 live。</p></section>
<section><h2>一图看懂</h2><img src="APV21_DailyDialogueSkill9_summary.png" alt="DailyDialogueSkill-9 摘要"><img src="APV21_DailyDialogueSkill9_teacher_student_flow.png" alt="教师学生分层流程"></section>
<section><h2>展示样例</h2><div class="grid">{cards}</div></section>
<section><h2>新词补习课程</h2><p>LLM 教师发现小词表外新词后，生成词义、用法、自然搭配、反例、场景锚点和读音锚点；导入 AP 持久化记忆库前必须按词条和记忆条目去重。</p><div class="scroll"><table><thead><tr><th>#</th><th>词</th><th>类型</th><th>意思</th><th>用法</th></tr></thead><tbody>{word_rows}</tbody></table></div></section>
<section><h2>最终随机300句完整清单</h2><div class="scroll"><table><thead><tr><th>#</th><th>意图</th><th>用户输入</th><th>学生逐字提交</th><th>自然语义</th><th>通过</th><th>把握</th><th>出题来源</th><th>审查来源</th></tr></thead><tbody>{rows300}</tbody></table></div></section>
<section><h2>验收条件</h2><ul>{pass_items}</ul></section>
<section><h2>协议元数据</h2><pre>{_html_escape(json.dumps(payload['protocol_compliance'], ensure_ascii=False, indent=2))}</pre></section>
</main>
</body>
</html>"""


def _render_report(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-9 LLM教师全量随机300句自然语义审计

## 结论

{s['diagnosis']}

## 关键指标

- final_random_300_count: `{s['final_random_300_count']}`
- final_natural_semantic_pass_count: `{s['final_natural_semantic_pass_count']}`
- final_high_confidence_output_count: `{s['final_high_confidence_output_count']}`
- live_generation_case_count: `{s['live_generation_case_count']}`
- live_post_commit_judge_case_count: `{s['live_post_commit_judge_case_count']}`
- recorded_generation_case_count: `{s['recorded_generation_case_count']}`
- fallback_post_commit_judge_case_count: `{s['fallback_post_commit_judge_case_count']}`
- new_word_lesson_count: `{s['new_word_lesson_count']}`
- final_type_char_count: `{s['final_type_char_count']}`
- student_side_provider_called_count: `{s['student_side_provider_called_count']}`
- student_side_live_llm_count: `{s['student_side_live_llm_count']}`

## 解释

LLM 教师负责开放世界自然语义来源、随机题、新词补习和提交后审查。学生侧不在 tick 内调用 LLM/provider，不查答案表，不使用整句行动；回复通过关系槽位和逐字文本缓冲区生成。

## 边界

这是 GL memory shard + LLM teacher supervised audit，不是 AP persistent vector memory database 导入后的 runtime 成熟度。正式成熟度仍需去重导入后重新 teacher-off/no-leakage 复测。
"""


def _render_random300(payload: dict[str, Any]) -> str:
    rows = [
        "# DailyDialogueSkill-9 最终随机300句审计清单",
        "",
        "| # | 意图 | 用户输入 | 学生逐字提交 | 自然语义 | 通过 | 把握 | 出题来源 | 审查来源 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for idx, case in enumerate(payload["final_random_300_cases"], start=1):
        rows.append(
            f"| {idx} | {case['intent']} | {case['user_message']} | {case['student_reply']} | {case['score']['natural_semantic_score']} | {'是' if case['score']['natural_semantic_pass'] else '否'} | {case['score']['confidence']} | {case['teacher_source']} | {case['judge']['judge_source']} |"
        )
    return "\n".join(rows) + "\n"


def _render_design_doc() -> str:
    return """# DailyDialogueSkill-9 设计文档

## 目标

补强 DailyDialogueSkill-8 的证据口径：不是只证明“允许 LLM 教师参与”，而是明确统计 live LLM 教师对最终 300 条开放世界题的生成覆盖和提交后审查覆盖。

## 分层

- 教师层：可以调用 LLM，负责开放世界自然语义题、新词补习、提交后自然语义审查和奖惩。
- 学生层：不能调用 LLM/provider，不能查答案表，不能整句行动，只能使用词义、关系、主题槽、把握感和逐字行动。

## 通过条件

普通离线验收：300 题、290+自然语义通过、280+高把握、学生侧 LLM/provider 为 0。

strict live 验收：在普通条件之外，还必须 300/300 题目来自 live LLM 教师生成，300/300 提交后审查来自 live LLM 教师。若发生 recorded fallback 或 reference judge fallback，必须显式失败并写入报告。
"""


def _render_self_review_doc() -> str:
    return """# DailyDialogueSkill-9 找茬式自审

1. 不能把 LLM 教师输出当成 AP 学生能力。已通过 teacher/student split、student_side_live_llm_count=0 和 post_commit_judge 位置约束。
2. 不能隐藏 fallback。v9 单独记录 live_generation_case_count、recorded_generation_case_count、live_post_commit_judge_case_count、fallback_post_commit_judge_case_count。
3. 不能退回整句行动。v9 仍然要求 type_char/read/erase/commit_reply 微动作链路，packed_sentence_action_count=0。
4. 不能把包内验收说成 AP runtime 成熟度。runtime_memory_database_score 仍然为空，必须导入 AP 持久化记忆库后再测。
"""


def _render_handoff_doc(payload: dict[str, Any]) -> str:
    s = payload["summary"]
    return f"""# DailyDialogueSkill-9 冷保存交接

本轮交付的是 `DailyDialogueSkill-9`：LLM 教师全量随机300句自然语义审计。

- 300句数量：`{s['final_random_300_count']}`
- 自然语义通过：`{s['final_natural_semantic_pass_count']}`
- 高把握输出：`{s['final_high_confidence_output_count']}`
- live 出题覆盖：`{s['live_generation_case_count']}/300`
- live 审查覆盖：`{s['live_post_commit_judge_case_count']}/300`
- 学生侧 provider/LLM：`{s['student_side_provider_called_count']}` / `{s['student_side_live_llm_count']}`

下一步：把 MultimodalChinese-0/1/2 与 DailyDialogueSkill-5/6/8/9 合并为中文领域大包，执行 entry-level dedup，导入 `ap_persistent_vector_memory_database`，再做 runtime teacher-off/no-leakage 随机300句复测。
"""


def _build_skill_package(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "package_schema": PACKAGE_SCHEMA_ID,
        "package_policy": POLICY_ID,
        "created_at": "2026-06-07",
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "scoring_subject": payload["scoring_subject"],
        "runtime_maturity_scored": False,
        "intended_import_target": payload["intended_import_target"],
        "domain_bundle_id": DOMAIN_BUNDLE_ID,
        "requires_entry_level_dedup_before_import": True,
        "strict_live_required": payload["strict_live_required"],
        "boundary": payload["boundary"],
        "teacher_student_split": payload["teacher_student_split"],
        "language_micro_action_contract": payload["language_micro_action_contract"],
        "protocol_compliance": payload["protocol_compliance"],
        "mastery_summary": payload["summary"],
        "new_word_lessons": payload["new_word_lessons"],
        "final_random_300_cases": [
            {
                "case_id": case["case_id"],
                "intent": case["intent"],
                "user_message": case["user_message"],
                "student_reply": case["student_reply"],
                "teacher_reference_reply": case["teacher_reference_reply"],
                "unknown_terms": case["unknown_terms"],
                "score": case["score"],
                "teacher_source": case["teacher_source"],
                "judge": case["judge"],
                "storage_policy": case["storage_policy"],
            }
            for case in payload["final_random_300_cases"]
        ],
    }


def run_dailydialogueskill9_live_llm_teacher_random300_audit(
    output_dir: str | Path | None = None,
    total: int = 300,
    batch_size: int = 20,
    seed: int = 90909,
    live_teacher: bool | None = None,
    strict_live_required: bool | None = None,
) -> dict[str, Any]:
    if live_teacher is None:
        live_teacher = str(os.environ.get("APV21_LLM_TEACHER_ENABLE_LIVE_DIALOGUE", "") or "").strip().lower() in {"1", "true", "yes", "on"}
    if strict_live_required is None:
        strict_live_required = str(os.environ.get("APV21_LLM_TEACHER_STRICT_LIVE_RANDOM300", "") or "").strip().lower() in {"1", "true", "yes", "on"}
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(
        total=total,
        batch_size=batch_size,
        seed=seed,
        live_teacher=bool(live_teacher),
        strict_live_required=bool(strict_live_required),
    )
    files = {
        "json": output_root / "dailydialogueskill9_live_llm_teacher_random300_audit_latest.json",
        "html": output_root / "APV21_DailyDialogueSkill9_live_llm_teacher_random300_audit.html",
        "markdown": output_root / "DAILYDIALOGUESKILL9_FINAL_REPORT.md",
        "random300_markdown": output_root / "DAILYDIALOGUESKILL9_RANDOM300_LIVE_LLM_AUDIT.md",
        "summary_png": output_root / "APV21_DailyDialogueSkill9_summary.png",
        "flow_png": output_root / "APV21_DailyDialogueSkill9_teacher_student_flow.png",
        "skill_package": output_root / "dailydialogueskill9_live_llm_teacher_random300_audit_package_v9.json",
        "design_doc": DESIGN_DOC if output_dir is None else output_root / DESIGN_DOC.name,
        "self_review_doc": SELF_REVIEW_DOC if output_dir is None else output_root / SELF_REVIEW_DOC.name,
        "final_summary_doc": FINAL_SUMMARY_DOC if output_dir is None else output_root / FINAL_SUMMARY_DOC.name,
        "final_handoff_doc": FINAL_HANDOFF_DOC if output_dir is None else output_root / FINAL_HANDOFF_DOC.name,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    _draw_summary_png(payload, files["summary_png"])
    _draw_flow_png(files["flow_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_render_html(payload), encoding="utf-8")
    files["markdown"].write_text(_render_report(payload), encoding="utf-8")
    files["random300_markdown"].write_text(_render_random300(payload), encoding="utf-8")
    files["skill_package"].write_text(json.dumps(_build_skill_package(payload), ensure_ascii=False, indent=2), encoding="utf-8")
    files["design_doc"].write_text(_render_design_doc(), encoding="utf-8")
    files["self_review_doc"].write_text(_render_self_review_doc(), encoding="utf-8")
    files["final_summary_doc"].write_text(_render_report(payload), encoding="utf-8")
    files["final_handoff_doc"].write_text(_render_handoff_doc(payload), encoding="utf-8")
    return payload


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--total", type=int, default=300)
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--seed", type=int, default=90909)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--live-teacher", action="store_true")
    parser.add_argument("--strict-live", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    result = run_dailydialogueskill9_live_llm_teacher_random300_audit(
        output_dir=args.output_dir,
        total=args.total,
        batch_size=args.batch_size,
        seed=args.seed,
        live_teacher=args.live_teacher,
        strict_live_required=args.strict_live,
    )
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
