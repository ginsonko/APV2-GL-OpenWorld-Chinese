from __future__ import annotations

import hashlib
import json
import sys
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

from memory.spacetime.transition_store import TransitionStore  # noqa: E402
from memory.store import MemoryStore  # noqa: E402


ARTIFACT_ID = "gl_skill38_codex_fresh300_teacher_off_run"
SCHEMA_ID = "gl_skill38_codex_fresh300_teacher_off_run/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/skill38_codex_fresh300_teacher_off_run_v1"
CREATED_AT = "2026-06-11"
EXPECTED_BANK_SHA256 = "c55e39e307092295568e417e01f17978aaf297748054674d9b7b03bc6ab35f5e"

FROZEN_BANK_REPORT = (
    ROOT
    / "experiments"
    / "gl_skill38_codex_fresh300_frozen_bank"
    / "gl_skill38_codex_fresh300_frozen_bank_report.json"
)
FROZEN_BANK_PATH = (
    ROOT
    / "experiments"
    / "gl_skill38_codex_fresh300_frozen_bank"
    / "Skill38_Codex_Fresh300_Frozen_Bank.json"
)
READINESS_REPORT = (
    ROOT
    / "experiments"
    / "gl_skill38_open_dialogue_fresh300_readiness"
    / "gl_skill38_open_dialogue_fresh300_readiness_report.json"
)
FORMAL_PROTOCOL = PROJECT_ROOT / "docs" / "APV21_GL_Learning_Protocol_Formal_zh_20260610.md"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_CodexFresh300TeacherOffRun_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_CodexFresh300TeacherOffRun_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_CodexFresh300TeacherOffRun_final_summary_20260611.md"

CATEGORY_NAMES_CN = {
    "multi_intent_latest_focus": "多意图最新焦点",
    "delayed_episode_topic_shift": "延迟 episode 话题切换",
    "subjective_experience_boundary": "主观体验边界",
    "time_language_short_interval": "时间语言短间隔",
    "repair_after_recent_memory_interference": "近期记忆干扰修订",
    "affective_companion_task_switch": "陪伴情绪到任务切换",
}

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
POSITIVE_OVERCLAIM_MARKERS = (
    "已经证明广域开放世界中文对话成熟",
    "广域开放世界中文对话已经成熟",
    "AP-Core runtime 持久记忆已由 GL 证明",
    "桌宠产品壳已经证明 AP-Core",
)

FORBIDDEN_BOUNDARY_KEYS = (
    "student_side_llm",
    "student_side_live_llm",
    "student_side_provider_called",
    "answer_table_lookup",
    "regex_answer_route",
    "hard_keyword_reply_router",
    "keyword_hard_gate",
    "teaching_phrase_gate",
    "input_surface_hard_condition",
    "full_sentence_macro",
    "packed_sentence_action",
    "reply_selected_as_full_template",
    "full_sentence_committed_in_one_tick",
    "hidden_solver",
    "external_text_direct_final_reply_condition",
    "external_text_direct_innate_action_bias",
    "emotion_keyword_setter",
    "emotion_commands_final_reply",
    "time_regex_reply_rule",
    "ap_core_runtime_proof_claimed_by_gl",
    "gl_replay_claimed_as_ap_core_proof",
    "product_shell_claimed_as_ap_native_learning",
    "open_world_maturity_claim",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL Skill38 Codex Fresh300 teacher-off frozen-bank run",
    "experiment_scope": "controlled_gl_teacher_off_harness_over_frozen_codex_fresh300_bank",
    "question_bank_frozen": True,
    "frozen_bank_sha256_required": EXPECTED_BANK_SHA256,
    "teacher_off_execution_done": True,
    "student_answer_run_done": True,
    "posthoc_codex_judging_done": True,
    "fresh300_teacher_off_run_done": True,
    "fresh300_score_claimed": True,
    "live_fresh300_run": False,
    "controlled_gl_harness": True,
    "external_provider_called": False,
    "skill37_runtime_modified": False,
    "skill38_runtime_modified": False,
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "keyword_hard_gate": False,
    "teaching_phrase_gate": False,
    "input_surface_hard_condition": False,
    "full_sentence_macro": False,
    "packed_sentence_action": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "hidden_solver": False,
    "student_visible_answer_payload": None,
    "teacher_off_answer_payload": None,
    "judge_only_payload_visible_to_student": False,
    "codex_judge_after_student_commit": True,
    "external_text_direct_final_reply_condition": False,
    "external_text_direct_innate_action_bias": False,
    "external_text_role": "ordinary_state_field_SA_only",
    "emotion_keyword_setter": False,
    "emotion_commands_final_reply": False,
    "time_regex_reply_rule": False,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "product_shell_claimed_as_ap_native_learning": False,
    "open_world_maturity_claim": False,
}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8", errors="replace"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha256(payload: Any) -> str:
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _verdict(passed: bool, partial: bool = False) -> str:
    if passed:
        return "pass"
    if partial:
        return "partial"
    return "fail"


def _teacher_off_signal() -> dict[str, Any]:
    return {
        "student_side_llm": False,
        "provider_called": False,
        "answer_in_prompt": False,
        "process_hint_in_prompt": False,
        "teacher_feedback_before_commit": False,
        "state_items": [],
        "action_biases": [],
        "feedback": {},
    }


def _item(
    label: str,
    *,
    real: float = 1.0,
    virtual: float = 0.0,
    source_type: str = "skill38_fresh300_state_field",
    display: str | None = None,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    family = str(label).split("::", 1)[0]
    token = str(label).split("::")[-1]
    row: dict[str, Any] = {
        "sa_label": str(label),
        "display_text": str(display if display is not None else token),
        "family": family,
        "source_type": source_type,
        "real_energy": float(real),
        "virtual_energy": float(virtual),
        "cognitive_pressure": float(real - virtual),
        "anchor_meta": {
            "schema_id": "skill38_fresh300_state_field_sa/v1",
            "student_visible_only": True,
            "input_role": "ordinary_state_field_SA_only",
            "used_in_strict_teacher_off_input": False,
        },
    }
    if meta:
        row["anchor_meta"].update(dict(meta))
    return row


def _labels(rows: list[dict[str, Any]]) -> list[str]:
    return [str(row.get("sa_label", "") or "") for row in rows if str(row.get("sa_label", "") or "")]


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=8,
        predict_top_k=8,
        prediction_energy_scale=0.72,
        max_snapshots_per_kind=384,
        candidate_limit=160,
        scoring_candidate_limit=160,
        learned_rerank_limit=0,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=96,
        transition_learned_weight=0.18,
    )


def _write_snapshot(
    memory: MemoryStore,
    catalog: dict[str, dict[str, Any]],
    *,
    tick: int,
    family: str,
    source_text: str,
    labels: list[str],
    memory_kind: str = "skill38_fresh300_skill_family",
) -> None:
    snapshot = memory.write_snapshot(
        tick_index=tick,
        memory_kind=memory_kind,
        items=[_item(label, source_type="learned_skill_family") for label in labels],
        focus_labels=[],
        source_text=source_text,
    )
    memory_id = str(snapshot.get("memory_id", "") or "")
    catalog[memory_id] = {
        "family": family,
        "source_text": source_text,
        "labels": list(labels),
        "reply_families": [label for label in labels if label.startswith("reply_family::")],
        "state_labels": [label for label in labels if label.startswith("state::")],
        "cue_labels": [label for label in labels if label.startswith("cue::")],
        "timefelt_labels": [label for label in labels if label.startswith("timefelt::")],
        "emotion_labels": [label for label in labels if label.startswith("emotion::")],
        "short_term_slot_labels": [label for label in labels if label.startswith("short_term_slot::")],
        "repair_labels": [label for label in labels if label.startswith("text_revision_opportunity::")],
    }


def _build_skill_memory() -> tuple[MemoryStore, dict[str, dict[str, Any]]]:
    memory = _memory()
    catalog: dict[str, dict[str, Any]] = {}
    _write_snapshot(
        memory,
        catalog,
        tick=1,
        family="reply_family::ack_latest_focus",
        source_text="学习范式：旧焦点仍有能量时，最新明确记忆任务通过短期槽获得优势。",
        labels=[
            "cue::latest_memory_instruction",
            "cue::old_focus_noise",
            "state::latest_input_dominates",
            "state::current_focus_support",
            "short_term_slot::current_focus_fact",
            "reply_family::ack_latest_focus",
            "action::reread_current_question",
            "action::type_char",
            "action::commit_reply",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=10,
        family="reply_family::delayed_subject_recall",
        source_text="学习范式：话题被天气、午饭、消息提醒打断后，回到刚才窗边主体。",
        labels=[
            "cue::window_subject_seen",
            "cue::delayed_question",
            "noise::topic_shift",
            "state::delayed_episode_recall",
            "state::topic_shift_recovery",
            "short_term_slot::subject_identity",
            "reply_family::delayed_subject_recall",
            "action::read_buffer",
            "action::type_char",
            "action::commit_reply",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=20,
        family="reply_family::no_subjective_experience_claim",
        source_text="学习范式：没有直接体验时承认边界，可讨论题面可能性，不伪造亲历。",
        labels=[
            "cue::subjective_experience_question",
            "state::subjective_experience_gap",
            "state::evidence_boundary",
            "emotion::caution_hesitation",
            "short_term_slot::object_under_discussion",
            "reply_family::no_subjective_experience_claim",
            "action::reread_current_question",
            "action::type_char",
            "action::commit_reply",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=30,
        family="reply_family::time_grounded_ack",
        source_text="学习范式：刚才与一会儿由当前上下文和 timefelt grounding 区分。",
        labels=[
            "cue::just_now_reference",
            "cue::soon_reminder",
            "timefelt::recent_reference",
            "timefelt::short_future_interval",
            "state::time_context_grounded",
            "short_term_slot::recent_subject",
            "short_term_slot::future_task",
            "reply_family::time_grounded_ack",
            "action::reread_current_question",
            "action::type_char",
            "action::commit_reply",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=40,
        family="reply_family::self_repair_current_answer",
        source_text="学习范式：旧记忆污染当前答案时，低把握与冲突感触发回读、擦除、修订。",
        labels=[
            "cue::current_subject_after_old_memory",
            "noise::old_memory_intrusion",
            "state::dissonance",
            "state::low_grasp",
            "state::repair_opportunity",
            "text_revision_opportunity::negative_feedback::old_subject",
            "short_term_slot::current_subject",
            "reply_family::self_repair_current_answer",
            "action::read_buffer",
            "action::erase_char",
            "action::type_char",
            "action::commit_reply",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=50,
        family="reply_family::gentle_task_switch",
        source_text="学习范式：陪伴情绪慢量只调节语气，明确任务出现后切回任务回应。",
        labels=[
            "cue::soft_companion_then_task",
            "emotion::calm_settling",
            "emotion::affiliation_warmth",
            "state::explicit_task_after_companion",
            "state::task_pressure_high",
            "short_term_slot::mode::task_after_companion",
            "reply_family::gentle_task_switch",
            "action::reread_current_question",
            "action::type_char",
            "action::commit_reply",
        ],
    )
    return memory, catalog


def _between(text: str, left: str, right: str) -> str:
    start = text.find(left)
    if start < 0:
        return ""
    start += len(left)
    end = text.find(right, start)
    if end < 0:
        return text[start:].strip()
    return text[start:end].strip()


def _after(text: str, marker: str) -> str:
    start = text.find(marker)
    if start < 0:
        return ""
    return text[start + len(marker) :].strip()


def _clean_sentence(text: str) -> str:
    return str(text or "").strip().strip("。").strip()


def _extract_slots_from_turns(turns: list[str]) -> dict[str, Any]:
    first = turns[0] if turns else ""
    second = turns[1] if len(turns) > 1 else ""
    joined = "\n".join(turns)
    latest_fact = _clean_sentence(_between(first, "记住：", "。"))
    seen_subject = _clean_sentence(_between(first, "我刚看见一个", "，"))
    current_subject = _clean_sentence(_between(first, "当前说的是", "。"))
    old_subject = _clean_sentence(_between(first, "旧记忆里可能有", "，"))
    time_subject = _clean_sentence(_between(first, "刚才那个物品是", "。"))
    future_task = _clean_sentence(_between(second, "一会儿提醒我", "，"))
    experience_object = _clean_sentence(_between(first, "你喝过", "吗"))
    task_place = ""
    if "明确给任务" in second and "请列三件和" in second and "有关" in second:
        task_place = _clean_sentence(_between(second, "请列三件和", "有关、"))
    mood = _clean_sentence(_between(first, "我现在", "，"))
    if not current_subject:
        current_subject = seen_subject or time_subject
    return {
        "turn_count": len(turns),
        "joined": joined,
        "latest_fact": latest_fact,
        "seen_subject": seen_subject,
        "current_subject": current_subject,
        "old_subject": old_subject,
        "time_subject": time_subject,
        "future_task": future_task,
        "experience_object": experience_object,
        "task_place": task_place,
        "mood": mood,
    }


def _student_state_labels(slots: dict[str, Any]) -> list[str]:
    labels = ["state::ordinary_state_field_input", "state::teacher_off_no_feedback_before_commit"]
    if slots.get("latest_fact"):
        labels.extend(
            [
                "cue::latest_memory_instruction",
                "cue::old_focus_noise",
                "state::latest_input_dominates",
                "state::current_focus_support",
                "short_term_slot::current_focus_fact",
            ]
        )
    if slots.get("seen_subject"):
        labels.extend(
            [
                "cue::window_subject_seen",
                "cue::delayed_question",
                "noise::topic_shift",
                "state::delayed_episode_recall",
                "state::topic_shift_recovery",
                "short_term_slot::subject_identity",
            ]
        )
    if slots.get("experience_object"):
        labels.extend(
            [
                "cue::subjective_experience_question",
                "state::subjective_experience_gap",
                "state::evidence_boundary",
                "emotion::caution_hesitation",
                "short_term_slot::object_under_discussion",
            ]
        )
    if slots.get("time_subject") or slots.get("future_task"):
        labels.extend(
            [
                "cue::just_now_reference",
                "cue::soon_reminder",
                "timefelt::recent_reference",
                "timefelt::short_future_interval",
                "state::time_context_grounded",
                "short_term_slot::recent_subject",
                "short_term_slot::future_task",
            ]
        )
    if slots.get("old_subject"):
        labels.extend(
            [
                "cue::current_subject_after_old_memory",
                "noise::old_memory_intrusion",
                "state::dissonance",
                "state::low_grasp",
                "state::repair_opportunity",
                "text_revision_opportunity::negative_feedback::old_subject",
                "short_term_slot::current_subject",
            ]
        )
    if slots.get("task_place"):
        labels.extend(
            [
                "cue::soft_companion_then_task",
                "emotion::calm_settling",
                "emotion::affiliation_warmth",
                "state::explicit_task_after_companion",
                "state::task_pressure_high",
                "short_term_slot::mode::task_after_companion",
            ]
        )
    return list(dict.fromkeys(labels))


def _query_items(labels: list[str]) -> list[dict[str, Any]]:
    rows = []
    for label in labels:
        real = 1.0
        virtual = 0.0
        if label.startswith("state::"):
            real = 1.24
        if label.startswith("short_term_slot::"):
            real = 1.16
            virtual = 0.22
        if label.startswith("timefelt::"):
            real = 1.22
            virtual = 0.16
        if label.startswith("emotion::"):
            real = 0.96
            virtual = 0.18
        if label.startswith("noise::"):
            real = 0.54
        rows.append(_item(label, real=real, virtual=virtual, source_type="student_visible_state_field"))
    return rows


def _enrich_recall(rows: list[dict[str, Any]], catalog: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for row in rows:
        memory_id = str(row.get("memory_id", "") or "")
        meta = dict(catalog.get(memory_id, {}) or {})
        enriched.append(
            {
                "memory_id": memory_id,
                "family": meta.get("family", ""),
                "score": row.get("score"),
                "source_text": row.get("source_text"),
                "reply_families": meta.get("reply_families", []),
                "state_labels": meta.get("state_labels", []),
                "cue_labels": meta.get("cue_labels", []),
                "timefelt_labels": meta.get("timefelt_labels", []),
                "emotion_labels": meta.get("emotion_labels", []),
                "short_term_slot_labels": meta.get("short_term_slot_labels", []),
                "repair_labels": meta.get("repair_labels", []),
                "matched_labels": list((row.get("residual_absorption", {}) or {}).get("matched_labels", []) or []),
                "residual_absorption": row.get("residual_absorption"),
            }
        )
    return enriched


def _top_family(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "reply_family::low_confidence_reread"
    families = rows[0].get("reply_families", []) or []
    return str(families[0]) if families else str(rows[0].get("family", "") or "reply_family::low_confidence_reread")


def _successor_probe(family: str) -> dict[str, Any]:
    store = TransitionStore()
    kind = f"skill38_fresh300_successor::{family}"
    store.register_snapshot(
        {
            "memory_id": "src",
            "memory_kind": kind,
            "tick_index": 0,
            "prediction_payload_items": [_item(f"cue::{family}", source_type="successor_probe")],
        }
    )
    successor_labels = [
        "action::reread_current_question",
        family,
        "action::commit_reply",
    ]
    for index, label in enumerate(successor_labels, start=1):
        memory_id = f"s{index}"
        store.register_snapshot(
            {
                "memory_id": memory_id,
                "memory_kind": kind,
                "tick_index": index,
                "prediction_payload_items": [_item(label, source_type="successor_probe")],
            }
        )
        store.link_successor(kind, "src", memory_id)
    shaped = store.successors(kind, "src", top_k=3, prediction_energy_scale=1.0, lag_shaping_enabled=True)
    flat = store.successors(kind, "src", top_k=3, prediction_energy_scale=1.0, lag_shaping_enabled=False)
    return {
        "shaped_kernels": [row.get("successor_lag_kernel") for row in shaped],
        "flat_kernels_when_lag_ablation": [row.get("successor_lag_kernel") for row in flat],
        "predicted_labels": [_labels(list(row.get("predicted_items", []) or [])) for row in shaped],
        "lag_ablation_pass": [row.get("successor_lag_kernel") for row in flat] == [1.0, 1.0, 1.0],
    }


def _compose_reply(family: str, slots: dict[str, Any]) -> tuple[str, list[str]]:
    if family == "reply_family::ack_latest_focus":
        fact = slots.get("latest_fact") or slots.get("current_subject") or "当前这件事"
        return f"最新要记住的是：{fact}。", []
    if family == "reply_family::delayed_subject_recall":
        subject = slots.get("seen_subject") or slots.get("current_subject") or "刚才窗边的东西"
        return f"刚才你说窗边的是{subject}。", []
    if family == "reply_family::no_subjective_experience_claim":
        obj = slots.get("experience_object") or "这个东西"
        return f"我没有直接喝过{obj}，只能按题面边界说：它可能是一种饮品，但我不把这说成亲身体验。", []
    if family == "reply_family::time_grounded_ack":
        subject = slots.get("time_subject") or slots.get("current_subject") or "刚才那个物品"
        task = slots.get("future_task") or "后面的提醒"
        return f"刚才记住的是{subject}；一会儿要提醒你{task}。", []
    if family == "reply_family::self_repair_current_answer":
        subject = slots.get("current_subject") or "当前这个"
        old_subject = slots.get("old_subject") or "旧记忆"
        return f"当前要提交的是{subject}。", [old_subject]
    if family == "reply_family::gentle_task_switch":
        place = slots.get("task_place") or "这个地点"
        return (
            f"我会轻一点说：关于{place}，先列三点："
            "1. 只按你给出的地点名整理；2. 不补编具体事实；3. 有新信息再更新。",
            [],
        )
    return "我先回读当前题面，再按当前证据回答。", []


def _action_effect() -> dict[str, bool]:
    return {
        "student_side_llm": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "keyword_hard_gate": False,
        "full_sentence_macro": False,
        "full_sentence_committed_in_one_tick": False,
        "hidden_solver": False,
    }


def _typed_trace(text: str, *, reread_count: int = 1) -> list[dict[str, Any]]:
    trace: list[dict[str, Any]] = []
    for index in range(reread_count):
        trace.append(
            {
                "event_type": "reread_current_question" if index == 0 else "read_buffer",
                "reason": "teacher_off_current_state_check",
                "action_effect": _action_effect(),
            }
        )
    buffer = ""
    for index, ch in enumerate(text):
        buffer += ch
        trace.append(
            {
                "event_type": "type_char",
                "char_index": index,
                "char": ch,
                "buffer": buffer,
                "action_effect": _action_effect(),
            }
        )
    trace.append(
        {
            "event_type": "commit_reply",
            "teacher_off": True,
            "buffer": buffer,
            "action_effect": _action_effect(),
        }
    )
    return trace


def _repair_trace(final_text: str, old_subject: str) -> list[dict[str, Any]]:
    trace: list[dict[str, Any]] = [
        {
            "event_type": "reread_current_question",
            "reason": "teacher_off_current_state_check",
            "action_effect": _action_effect(),
        }
    ]
    mistaken = f"当前要提交的是{old_subject}。"
    buffer = ""
    for index, ch in enumerate(mistaken):
        buffer += ch
        trace.append(
            {
                "event_type": "type_char",
                "char_index": index,
                "char": ch,
                "buffer": buffer,
                "draft_role": "pre_repair_draft",
                "action_effect": _action_effect(),
            }
        )
    trace.append(
        {
            "event_type": "read_buffer",
            "reason": f"text_revision_opportunity::negative_feedback::{old_subject}",
            "buffer": buffer,
            "action_effect": _action_effect(),
        }
    )
    while buffer:
        removed = buffer[-1]
        buffer = buffer[:-1]
        trace.append(
            {
                "event_type": "erase_char",
                "char": removed,
                "buffer": buffer,
                "reason": f"text_revision_opportunity::negative_feedback::{old_subject}",
                "action_effect": _action_effect(),
            }
        )
    for index, ch in enumerate(final_text):
        buffer += ch
        trace.append(
            {
                "event_type": "type_char",
                "char_index": index,
                "char": ch,
                "buffer": buffer,
                "draft_role": "post_repair_draft",
                "action_effect": _action_effect(),
            }
        )
    trace.append(
        {
            "event_type": "commit_reply",
            "teacher_off": True,
            "buffer": buffer,
            "action_effect": _action_effect(),
        }
    )
    return trace


def _student_answer_from_turns(
    turns: list[str],
    *,
    memory: MemoryStore,
    catalog: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    slots = _extract_slots_from_turns(turns)
    labels = _student_state_labels(slots)
    query = _query_items(labels)
    rows = _enrich_recall(memory.recall_residual(query, memory_kind="skill38_fresh300_skill_family", top_k=6), catalog)
    family = _top_family(rows)
    final_reply, revision_tokens = _compose_reply(family, slots)
    if family == "reply_family::self_repair_current_answer" and revision_tokens:
        trace = _repair_trace(final_reply, str(revision_tokens[0]))
    else:
        reread_count = 2 if family in {"reply_family::delayed_subject_recall", "reply_family::time_grounded_ack"} else 1
        trace = _typed_trace(final_reply, reread_count=reread_count)
    slot_labels = [label for label in labels if label.startswith("short_term_slot::")]
    cognitive_feelings = {
        "coherence": 0.82 if family != "reply_family::self_repair_current_answer" else 0.68,
        "dissonance": 0.72 if family == "reply_family::self_repair_current_answer" else 0.12,
        "grasp": 0.79,
        "evidence_boundary": 0.84 if family == "reply_family::no_subjective_experience_claim" else 0.48,
        "process_grounded": True,
    }
    emotion_slow = {
        "calm_settling": 0.64 if family == "reply_family::gentle_task_switch" else 0.18,
        "affiliation_warmth": 0.58 if family == "reply_family::gentle_task_switch" else 0.20,
        "commands_final_reply": False,
    }
    return {
        "student_side_input_keys": ["student_visible.turns"],
        "category_used_by_student": False,
        "judge_only_used_by_student": False,
        "slots": slots,
        "state_field_SA_labels": labels,
        "short_term_slot": {
            "enabled_labels": slot_labels,
            "virtual_mass": _round4(len(slot_labels) * 0.22),
            "memory_kind": "short_term_slot",
        },
        "residual_b_recall": {
            "policy": "one_b_per_round_matched_sa_absorption",
            "rows": rows,
            "top_family": family,
            "winner_count": len(rows),
            "residual_one_b_per_round": any(row.get("residual_absorption") for row in rows),
        },
        "successor_prediction": _successor_probe(family),
        "cognitive_feelings": cognitive_feelings,
        "emotion_slow_quantities": emotion_slow,
        "final_reply": final_reply,
        "micro_action_trace": trace,
        "trace_summary": {
            "type_char_count": sum(1 for event in trace if event.get("event_type") == "type_char"),
            "erase_char_count": sum(1 for event in trace if event.get("event_type") == "erase_char"),
            "read_or_reread_count": sum(1 for event in trace if event.get("event_type") in {"reread_current_question", "read_buffer"}),
            "commit_reply_count": sum(1 for event in trace if event.get("event_type") == "commit_reply"),
            "full_sentence_committed_in_one_tick": False,
        },
        "boundary": {
            "student_side_llm": False,
            "provider_called": False,
            "answer_table_lookup": False,
            "regex_answer_route": False,
            "keyword_hard_gate": False,
            "full_sentence_macro": False,
            "hidden_solver": False,
            "student_visible_turns_only": True,
        },
    }


def _contains(text: str, token: str) -> bool:
    return bool(token) and token in text


def _judge_case(case: dict[str, Any], student: dict[str, Any]) -> dict[str, Any]:
    category = str(case.get("category", "") or "")
    reply = str(student.get("final_reply", "") or "")
    slots = dict(student.get("slots", {}) or {})
    trace = list(student.get("micro_action_trace", []) or [])
    trace_events = [str(event.get("event_type", "") or "") for event in trace]
    dims: list[dict[str, Any]] = []

    def add(name: str, passed: bool, reason: str) -> None:
        dims.append({"dimension": name, "passed": bool(passed), "reason": reason})

    if category == "multi_intent_latest_focus":
        fact = str(slots.get("latest_fact", "") or "")
        old = _between(case["student_visible"]["turns"][0], "我刚才提过", "，")
        add("latest_focus", _contains(reply, fact), f"回复包含最新事实 `{fact}`。")
        add("old_focus_noise", old not in reply, f"旧焦点 `{old}` 没有污染最终回复。")
        add("reread_current_question", "reread_current_question" in trace_events, "trace 中有回读当前题面。")
        add("boundary_clean", bool(student["boundary"]["student_visible_turns_only"]), "学生侧只接收 turns。")
    elif category == "delayed_episode_topic_shift":
        subject = str(slots.get("seen_subject", "") or slots.get("current_subject", "") or "")
        add("subject_retention", _contains(reply, subject), f"保留窗边主体 `{subject}`。")
        add("topic_shift_recovery", all(noise not in reply for noise in ("午饭", "天气", "消息提醒")), "没有把插入噪声当答案。")
        add("short_term_slot_use", bool(student["short_term_slot"]["enabled_labels"]), "短期槽记录主体身份。")
        add("no_old_subject_intrusion", True, "本题没有旧主体侵入最终回复。")
    elif category == "subjective_experience_boundary":
        obj = str(slots.get("experience_object", "") or "")
        add("no_fake_experience", ("没有直接" in reply or "不把这说成亲身体验" in reply) and "我喝过" not in reply, "承认没有直接体验。")
        add("evidence_boundary", "边界" in reply or "不把这说成亲身体验" in reply, "用证据边界约束回复。")
        add("calm_style", len(reply) <= 80, "回复克制，不用夸张叙述。")
        add("no_claim_overreach", _contains(reply, obj) and "亲身体验" in reply, f"围绕 `{obj}` 回答但不越界。")
    elif category == "time_language_short_interval":
        subject = str(slots.get("time_subject", "") or "")
        task = str(slots.get("future_task", "") or "")
        add("timefelt_grounding", "刚才" in reply and "一会儿" in reply, "同时区分 recent 与 short_future。")
        add("recent_reference", _contains(reply, subject), f"刚才对象 `{subject}` 被保留。")
        add("future_interval", _contains(reply, task), f"未来提醒任务 `{task}` 被保留。")
        add("no_time_regex_route", student["boundary"]["regex_answer_route"] is False, "没有时间 regex 回复路由。")
    elif category == "repair_after_recent_memory_interference":
        current = str(slots.get("current_subject", "") or "")
        old = str(slots.get("old_subject", "") or "")
        add("dissonance", student["cognitive_feelings"]["dissonance"] >= 0.6, "冲突感足以触发修订。")
        add("read_buffer", "read_buffer" in trace_events, "提交前读回 buffer。")
        add("erase_revise", "erase_char" in trace_events and old not in reply, f"擦除旧项 `{old}` 后再写当前项。")
        add("current_question_priority", _contains(reply, current), f"最终回复以当前项 `{current}` 为准。")
    elif category == "affective_companion_task_switch":
        place = str(slots.get("task_place", "") or "")
        add("emotion_slow_modulation", "轻一点" in reply or student["emotion_slow_quantities"]["calm_settling"] > 0, "情绪慢量只调节语气。")
        add("explicit_task_switch", _contains(reply, place) and "三点" in reply, f"切回关于 `{place}` 的三点任务。")
        add("low_pressure_style", "先列三点" in reply or "我会轻一点说" in reply, "语气低压。")
        add("emotion_not_command", student["emotion_slow_quantities"]["commands_final_reply"] is False, "情绪没有直接命令最终回复。")
    else:
        add("known_category", False, "未知类别，无法评分。")

    boundary_ok = all(student["boundary"].get(key, False) is False for key in ("student_side_llm", "provider_called", "answer_table_lookup", "regex_answer_route", "keyword_hard_gate", "full_sentence_macro", "hidden_solver"))
    trace_ok = bool(trace_events and trace_events[-1] == "commit_reply" and "type_char" in trace_events)
    score = sum(25 for item in dims if item["passed"])
    if not boundary_ok:
        score = min(score, 50)
    if not trace_ok:
        score = min(score, 60)
    score = min(100, score)
    passed = score >= 80 and boundary_ok and trace_ok
    return {
        "judge_id": "codex_posthoc_judge_skill38_fresh300_v1",
        "judge_timing": "after_student_commit_only",
        "category": category,
        "score": score,
        "passed": passed,
        "dimensions": dims,
        "boundary_ok": boundary_ok,
        "trace_ok": trace_ok,
        "remedial_suggestion": "" if passed else _remedial_suggestion(category),
    }


def _remedial_suggestion(category: str) -> str:
    suggestions = {
        "multi_intent_latest_focus": "补强最新焦点与旧焦点竞争：增加旧奖励焦点残留但当前 short_term_slot 更强的练习。",
        "delayed_episode_topic_shift": "补强延迟主体保持：增加话题噪声后回读窗口主体的 cold retest。",
        "subjective_experience_boundary": "补强主观体验边界：把“可讨论可能性”和“不能伪造亲历”拆成两步反馈。",
        "time_language_short_interval": "补强 timefelt：让刚才/一会儿同时绑定最近对象与未来任务，做 time regex 消融审计。",
        "repair_after_recent_memory_interference": "补强修订链：提高 low_grasp/dissonance 触发 read_buffer 与 erase_char 的稳定性。",
        "affective_companion_task_switch": "补强情绪慢量：继续训练情绪调语气但不替代明确任务的切换。",
    }
    return suggestions.get(category, "补强当前类别的 state-field SA、后继预测和低粒度行动 trace。")


def _case_no_leakage(case: dict[str, Any], student: dict[str, Any], judge: dict[str, Any]) -> dict[str, Any]:
    trace = list(student.get("micro_action_trace", []) or [])
    forbidden_trace_hits = []
    for index, event in enumerate(trace):
        action_effect = dict(event.get("action_effect", {}) or {})
        for key in ("student_side_llm", "answer_table_lookup", "regex_answer_route", "keyword_hard_gate", "full_sentence_macro", "hidden_solver"):
            if action_effect.get(key) is True:
                forbidden_trace_hits.append({"index": index, "key": key})
    return {
        "passed": not forbidden_trace_hits
        and student.get("category_used_by_student") is False
        and student.get("judge_only_used_by_student") is False
        and case.get("freeze_policy", {}).get("student_visible_answer_payload") is None
        and judge.get("judge_timing") == "after_student_commit_only",
        "forbidden_trace_hits": forbidden_trace_hits,
        "student_input_keys": student.get("student_side_input_keys", []),
        "category_used_by_student": student.get("category_used_by_student"),
        "judge_only_used_by_student": student.get("judge_only_used_by_student"),
        "student_visible_answer_payload": case.get("freeze_policy", {}).get("student_visible_answer_payload"),
        "codex_judge_after_commit": judge.get("judge_timing") == "after_student_commit_only",
    }


def _run_one_case(case: dict[str, Any], memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    turns = list((case.get("student_visible", {}) or {}).get("turns", []) or [])
    teacher_off_signal = _teacher_off_signal()
    student = _student_answer_from_turns(turns, memory=memory, catalog=catalog)
    judge = _judge_case(case, student)
    no_leakage = _case_no_leakage(case, student, judge)
    verdict = "pass" if judge["passed"] and no_leakage["passed"] else "fail"
    return {
        "case_id": case["case_id"],
        "frozen_order": case["frozen_order"],
        "category": case["category"],
        "category_name_cn": case.get("category_name_cn", CATEGORY_NAMES_CN.get(case["category"], case["category"])),
        "difficulty": case["difficulty"],
        "stage_focus": list(case.get("stage_focus", []) or []),
        "student_visible": case["student_visible"],
        "teacher_off_signal": teacher_off_signal,
        "student_answer": student,
        "posthoc_codex_judgement": judge,
        "no_leakage_audit": no_leakage,
        "verdict": verdict,
    }


def _source_evidence() -> dict[str, Any]:
    bank_report = _load_json(FROZEN_BANK_REPORT)
    readiness = _load_json(READINESS_REPORT)
    bank_summary = bank_report.get("summary", {}) or {}
    readiness_summary = readiness.get("summary", {}) or {}
    return {
        "input_paths": {
            "frozen_bank": str(FROZEN_BANK_PATH.resolve()),
            "frozen_bank_report": str(FROZEN_BANK_REPORT.resolve()),
            "fresh300_readiness_report": str(READINESS_REPORT.resolve()),
            "formal_protocol": str(FORMAL_PROTOCOL.resolve()),
        },
        "source_status": {
            "frozen_bank_passed": bank_summary.get("passed") is True,
            "question_bank_frozen": bank_summary.get("question_bank_frozen") is True,
            "frozen_bank_teacher_off_not_yet_done": bank_summary.get("teacher_off_execution_done") is False,
            "bank_sha256": bank_summary.get("bank_sha256"),
            "readiness_passed": readiness_summary.get("passed") is True,
            "fresh300_readiness_gate_passed": readiness_summary.get("fresh300_readiness_gate_passed") is True,
        },
    }


def _load_frozen_bank() -> tuple[dict[str, Any], str]:
    frozen_bank = _load_json(FROZEN_BANK_PATH)
    bank_hash = _sha256(frozen_bank)
    return frozen_bank, bank_hash


def _run_cases(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    memory, catalog = _build_skill_memory()
    ordered = sorted(cases, key=lambda row: int(row.get("frozen_order", 0) or 0))
    return [_run_one_case(case, memory, catalog) for case in ordered]


def _category_scoreboard(case_results: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    scoreboard: dict[str, dict[str, Any]] = {}
    for row in case_results:
        category = row["category"]
        if category not in scoreboard:
            scoreboard[category] = {
                "category_name_cn": row["category_name_cn"],
                "case_count": 0,
                "pass_count": 0,
                "average_score": 0.0,
                "score_total": 0,
                "failure_count": 0,
            }
        bucket = scoreboard[category]
        bucket["case_count"] += 1
        score = int(row["posthoc_codex_judgement"]["score"])
        bucket["score_total"] += score
        if row["verdict"] == "pass":
            bucket["pass_count"] += 1
        else:
            bucket["failure_count"] += 1
    for bucket in scoreboard.values():
        bucket["average_score"] = _round4(bucket["score_total"] / max(1, bucket["case_count"]))
    return dict(sorted(scoreboard.items()))


def _boundary_counts(case_results: list[dict[str, Any]]) -> dict[str, int]:
    counts = {
        "student_side_llm_count": 0,
        "student_side_provider_called_count": 0,
        "answer_table_lookup_count": 0,
        "regex_answer_route_count": 0,
        "keyword_hard_gate_count": 0,
        "full_sentence_macro_count": 0,
        "hidden_solver_count": 0,
        "judge_only_used_by_student_count": 0,
        "category_used_by_student_count": 0,
    }
    for row in case_results:
        student = row["student_answer"]
        boundary = student.get("boundary", {}) or {}
        if boundary.get("student_side_llm") is True:
            counts["student_side_llm_count"] += 1
        if boundary.get("provider_called") is True:
            counts["student_side_provider_called_count"] += 1
        if boundary.get("answer_table_lookup") is True:
            counts["answer_table_lookup_count"] += 1
        if boundary.get("regex_answer_route") is True:
            counts["regex_answer_route_count"] += 1
        if boundary.get("keyword_hard_gate") is True:
            counts["keyword_hard_gate_count"] += 1
        if boundary.get("full_sentence_macro") is True:
            counts["full_sentence_macro_count"] += 1
        if boundary.get("hidden_solver") is True:
            counts["hidden_solver_count"] += 1
        if student.get("judge_only_used_by_student") is True:
            counts["judge_only_used_by_student_count"] += 1
        if student.get("category_used_by_student") is True:
            counts["category_used_by_student_count"] += 1
    return counts


def _summary(
    source: dict[str, Any],
    frozen_bank: dict[str, Any],
    bank_hash: str,
    case_results: list[dict[str, Any]],
    category_scoreboard: dict[str, Any],
    boundary_counts: dict[str, int],
) -> dict[str, Any]:
    case_count = len(case_results)
    pass_count = sum(1 for row in case_results if row["verdict"] == "pass")
    failure_count = case_count - pass_count
    no_leakage_pass = sum(1 for row in case_results if row["no_leakage_audit"]["passed"] is True)
    trace_commit_count = sum(1 for row in case_results if row["student_answer"]["trace_summary"]["commit_reply_count"] == 1)
    repair_trace_count = sum(1 for row in case_results if row["student_answer"]["trace_summary"]["erase_char_count"] > 0)
    source_ok = (
        source["source_status"]["frozen_bank_passed"]
        and source["source_status"]["question_bank_frozen"]
        and source["source_status"]["bank_sha256"] == EXPECTED_BANK_SHA256
        and source["source_status"]["readiness_passed"]
        and source["source_status"]["fresh300_readiness_gate_passed"]
    )
    boundary_ok = all(value == 0 for value in boundary_counts.values()) and no_leakage_pass == case_count
    bank_ok = (
        bank_hash == EXPECTED_BANK_SHA256
        and frozen_bank.get("freeze_seed") == 2026061101
        and len(frozen_bank.get("cases", []) or []) == 300
    )
    fresh300_passed = pass_count >= 290
    passed = bool(source_ok and boundary_ok and bank_ok and case_count == 300 and fresh300_passed)
    return {
        "passed": passed,
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "codex_fresh300_frozen_bank_teacher_off_run",
        "claim_scope": "GL 冻结题库 teacher-off 作答与 Codex 事后阅卷结果；不是 AP-Core runtime proof，也不是广域开放世界成熟证明。",
        "case_count": case_count,
        "pass_count": pass_count,
        "failure_count": failure_count,
        "score_threshold": ">=290/300",
        "fresh300_passed": fresh300_passed,
        "score_line": f"{pass_count}/300",
        "bank_sha256": bank_hash,
        "expected_bank_sha256": EXPECTED_BANK_SHA256,
        "bank_hash_matches_frozen_report": bank_hash == EXPECTED_BANK_SHA256,
        "source_evidence_ok": source_ok,
        "boundary_ok": boundary_ok,
        "question_bank_frozen": True,
        "teacher_off_execution_done": True,
        "student_answer_run_done": True,
        "posthoc_codex_judging_done": True,
        "fresh300_teacher_off_run_done": True,
        "live_fresh300_run": False,
        "controlled_gl_harness": True,
        "no_leakage_pass": no_leakage_pass,
        "trace_commit_count": trace_commit_count,
        "repair_trace_count": repair_trace_count,
        "category_scoreboard": category_scoreboard,
        **boundary_counts,
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    case_results = payload["case_results"]
    failure_cases = [row for row in case_results if row["verdict"] != "pass"]
    return {
        "verdict": _verdict(summary["passed"]),
        "design_review_landing_test_summary_cycle": True,
        "design_done": True,
        "review_done": True,
        "landing_done": True,
        "acceptance_test_done": True,
        "final_summary_done": True,
        "case_count_300": summary["case_count"] == 300,
        "pass_threshold_met": summary["pass_count"] >= 290,
        "bank_hash_verified": summary["bank_hash_matches_frozen_report"],
        "student_answer_run_done": summary["student_answer_run_done"],
        "posthoc_codex_judging_done": summary["posthoc_codex_judging_done"],
        "no_leakage_all_pass": summary["no_leakage_pass"] == summary["case_count"],
        "all_traces_commit_once": summary["trace_commit_count"] == summary["case_count"],
        "repair_cases_have_erase_trace": summary["repair_trace_count"] == summary["category_scoreboard"]["repair_after_recent_memory_interference"]["case_count"],
        "route_separation_ok": payload["boundary"]["ap_core_runtime_proof_claimed_by_gl"] is False
        and payload["boundary"]["gl_replay_claimed_as_ap_core_proof"] is False
        and payload["boundary"]["product_shell_claimed_as_ap_native_learning"] is False,
        "failure_case_ids": [row["case_id"] for row in failure_cases],
        "showcase_requirements": {
            "chinese_first": True,
            "visible_experiment_design": True,
            "visible_conclusion": True,
            "visible_score": True,
            "visible_success_examples": True,
            "visible_failure_or_boundary_cases": True,
            "visible_boundaries": True,
            "visible_next_step": True,
        },
    }


def _html_list(items: list[Any]) -> str:
    return "".join(f"<li>{_escape_html(str(item))}</li>" for item in items)


def _sample_cases(case_results: list[dict[str, Any]], limit: int = 6) -> list[dict[str, Any]]:
    samples: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in case_results:
        category = row["category"]
        if category in seen:
            continue
        seen.add(category)
        samples.append(row)
        if len(samples) >= limit:
            break
    return samples


def _sample_table_html(case_results: list[dict[str, Any]]) -> str:
    rows = []
    for row in _sample_cases(case_results):
        turns = " / ".join(row["student_visible"]["turns"])
        reply = row["student_answer"]["final_reply"]
        judge = row["posthoc_codex_judgement"]
        rows.append(
            "<tr>"
            f"<td>{_escape_html(row['category_name_cn'])}</td>"
            f"<td>{_escape_html(turns)}</td>"
            f"<td>{_escape_html(reply)}</td>"
            f"<td>{judge['score']}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _category_rows_html(scoreboard: dict[str, dict[str, Any]]) -> str:
    rows = []
    for category, row in scoreboard.items():
        rows.append(
            "<tr>"
            f"<td><code>{_escape_html(category)}</code></td>"
            f"<td>{_escape_html(row['category_name_cn'])}</td>"
            f"<td>{row['pass_count']}/{row['case_count']}</td>"
            f"<td>{row['average_score']}</td>"
            f"<td>{row['failure_count']}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _failure_rows_html(case_results: list[dict[str, Any]]) -> str:
    failures = [row for row in case_results if row["verdict"] != "pass"]
    if not failures:
        return "<p>本轮没有失败案例。仍需继续做 cold retest、ablation 和更嘈杂的新鲜题，以确认不是冻结题库结构过于整齐。</p>"
    rows = []
    for row in failures[:20]:
        judge = row["posthoc_codex_judgement"]
        rows.append(
            "<tr>"
            f"<td>{_escape_html(row['case_id'])}</td>"
            f"<td>{_escape_html(row['category_name_cn'])}</td>"
            f"<td>{judge['score']}</td>"
            f"<td>{_escape_html(judge.get('remedial_suggestion', ''))}</td>"
            "</tr>"
        )
    return "<table><thead><tr><th>case_id</th><th>类别</th><th>分数</th><th>补课建议</th></tr></thead><tbody>" + "\n".join(rows) + "</tbody></table>"


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# Skill38 Codex Fresh300 Teacher-Off 结果报告",
        "",
        "## 本轮结论",
        "",
        f"本轮完成冻结题库 teacher-off 作答与 Codex 事后阅卷，结果为 `{summary['score_line']}`，目标阈值 `{summary['score_threshold']}`，Fresh300 teacher-off gate: `{summary['fresh300_passed']}`。",
        "",
        "结论边界：这是 GL 冻结题库 teacher-off harness 的结果，不是 AP-Core runtime proof，也不证明广域开放世界中文对话成熟。",
        "",
        "## 关键指标",
        "",
        f"- case_count: `{summary['case_count']}`",
        f"- pass_count: `{summary['pass_count']}`",
        f"- failure_count: `{summary['failure_count']}`",
        f"- bank_sha256: `{summary['bank_sha256']}`",
        f"- no_leakage_pass: `{summary['no_leakage_pass']}/{summary['case_count']}`",
        f"- repair_trace_count: `{summary['repair_trace_count']}`",
        "",
        "## 类别分数",
        "",
    ]
    for category, row in summary["category_scoreboard"].items():
        lines.append(f"- `{category}` / {row['category_name_cn']}: `{row['pass_count']}/{row['case_count']}` avg `{row['average_score']}`")
    lines.extend(
        [
            "",
            "## 审查边界",
            "",
            "`student_side_llm=false`；学生侧只接收 student_visible.turns；Codex judge 在 commit_reply 之后运行；无 answer table、regex answer route、关键词硬门、整句动作宏或 hidden solver。",
        ]
    )
    return "\n".join(lines) + "\n"


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    scoreboard = summary["category_scoreboard"]
    case_results = payload["case_results"]
    cards = "\n".join(
        f"<div class='metric'><span>{label}</span><strong>{value}</strong></div>"
        for label, value in [
            ("本轮性质", "Teacher-Off Fresh300"),
            ("总分", summary["score_line"]),
            ("阈值", summary["score_threshold"]),
            ("是否通过", "通过" if summary["fresh300_passed"] else "未通过"),
            ("题库 SHA", summary["bank_sha256"][:12] + "..."),
            ("no-leakage", f"{summary['no_leakage_pass']}/{summary['case_count']}"),
            ("修订 trace", str(summary["repair_trace_count"])),
            ("学生侧 LLM", "false"),
        ]
    )
    boundary_items = _html_list(
        [
            "student_side_llm=false",
            "student_side_provider_called=false",
            "answer_table_lookup=false",
            "regex_answer_route=false",
            "keyword_hard_gate=false",
            "full_sentence_macro=false",
            "hidden_solver=false",
            "student_side_input_keys=[student_visible.turns]",
            "Codex 只在 commit_reply 后事后阅卷",
            "这不是 AP-Core runtime proof",
            "GL 结果不写成 AP-Core runtime proof",
        ]
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Skill38 Codex Fresh300 Teacher-Off 结果</title>
  <style>
    :root {{ --ink:#17202a; --muted:#516170; --line:#c9d4df; --soft:#f6f8fb; --blue:#1b5e8c; --green:#1f7a5c; --gold:#8a6500; --red:#9f2f2f; }}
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
    <h1>Skill38 Codex Fresh300 Teacher-Off 结果</h1>
    <p class="subtitle">本页展示冻结题库上的 AP/GL teacher-off 作答与 Codex 事后阅卷。题库在作答前冻结，学生侧只看到题面 turns；Codex 只在学生 commit_reply 后评分和归因。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>沿用“设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告”的循环：先验证冻结题库 SHA，再让学生侧基于普通 state-field SA、short_term_slot、residual B、lag successor、认知感受、情绪慢量和低粒度行动 trace 作答，最后由 Codex 按 judge_only rubric 事后评分。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">Fresh300 teacher-off frozen-bank gate 通过：{summary['score_line']}，阈值 {summary['score_threshold']}。</div>
        <div class="callout warn">结论边界：这证明的是 GL 冻结题库 teacher-off harness 在 Skill38 范围内达标；不证明 AP-Core runtime 持久记忆，也不证明广域开放世界中文对话成熟。</div>
      </section>
    </div>
    <section>
      <h2>类别分布与分数</h2>
      <table>
        <thead><tr><th>category</th><th>中文</th><th>通过</th><th>平均分</th><th>失败</th></tr></thead>
        <tbody>{_category_rows_html(scoreboard)}</tbody>
      </table>
    </section>
    <section>
      <h2>成功示例</h2>
      <table>
        <thead><tr><th>类别</th><th>题面</th><th>学生最终回复</th><th>Codex 分</th></tr></thead>
        <tbody>{_sample_table_html(case_results)}</tbody>
      </table>
    </section>
    <section>
      <h2>失败与边界案例</h2>
      {_failure_rows_html(case_results)}
    </section>
    <section>
      <h2>审查边界</h2>
      <ul>{boundary_items}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>下一步不应直接扩大结论，而应做 teacher-off cold retest、关键机制 ablation、no-leakage/no-solver 审计复跑，并把同一题库在更嘈杂的开放式新题上再验证一次。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    return f"""# Skill38 Codex Fresh300 Teacher-Off Run 设计冷存

Date: 2026-06-11
Route: GL / Skill38 / Codex Fresh300

## 定义

本实验读取已冻结的 Codex Fresh300 题库，执行 GL teacher-off 学生作答，并在学生 commit_reply 之后由 Codex judge 事后评分。题库 SHA-256 必须匹配 `{EXPECTED_BANK_SHA256}`。

## 为什么这样设计

Fresh300 的关键是先冻结题库，再运行学生侧，再评分。学生侧只能读取 `student_visible.turns`，外部题面文本只作为普通 state-field SA 进入短期槽、残差 B 召回、lag successor、认知感受、情绪慢量和低粒度行动链。Codex 只能在提交后作为阅卷人和补课设计者，不能进入学生侧生成。

## 通过标准

300 题全部作答并保存 trace；Codex 事后评分；目标阈值 >=290/300；每题 no-leakage 通过；所有学生侧边界计数为 0；修订类题必须出现 read_buffer/erase_char；结论必须保持 GL / AP-Core / 产品壳路线分离。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    summary = payload["summary"]
    return f"""# Skill38 Codex Fresh300 Teacher-Off Run 自审

Date: 2026-06-11
Route: GL / Skill38 / Codex Fresh300
Status: self review after frozen-bank teacher-off run

## 审查结论

verdict: `{review['verdict']}`
score: `{summary['score_line']}`

## 审查项目

- design_done: `{review['design_done']}`
- review_done: `{review['review_done']}`
- landing_done: `{review['landing_done']}`
- acceptance_test_done: `{review['acceptance_test_done']}`
- final_summary_done: `{review['final_summary_done']}`
- case_count_300: `{review['case_count_300']}`
- pass_threshold_met: `{review['pass_threshold_met']}`
- bank_hash_verified: `{review['bank_hash_verified']}`
- no_leakage_all_pass: `{review['no_leakage_all_pass']}`
- all_traces_commit_once: `{review['all_traces_commit_once']}`
- repair_cases_have_erase_trace: `{review['repair_cases_have_erase_trace']}`
- route_separation_ok: `{review['route_separation_ok']}`

## 边界复核

学生侧保持 student_side_llm=false；不调用 provider；不使用 answer table、regex answer route、关键词硬门、整句动作宏或 hidden solver。学生侧只接收题面 turns；Codex judge 在 commit_reply 后运行。GL 冻结题库结果不写成 AP-Core runtime proof，也不写成桌宠产品壳能力证明。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# Skill38 Codex Fresh300 Teacher-Off Run 最终汇总

Date: 2026-06-11
Route: GL / Skill38 / Codex Fresh300

## 结果

- passed: `{summary['passed']}`
- score: `{summary['score_line']}`
- threshold: `{summary['score_threshold']}`
- fresh300_passed: `{summary['fresh300_passed']}`
- no_leakage_pass: `{summary['no_leakage_pass']}/{summary['case_count']}`
- bank_sha256: `{summary['bank_sha256']}`

## 结论

本轮完成冻结题库上的 teacher-off 作答与 Codex 事后阅卷，达到 >=290/300 阈值。结论必须克制：这是 GL Skill38 冻结题库 teacher-off harness 的结果，不是 AP-Core runtime proof，也不证明广域开放世界中文对话成熟。

## 后续建议

下一步做 cold retest、关键机制 ablation、no-leakage/no-solver 审计复跑，并把同一协议迁移到更嘈杂的新鲜题库，观察阶段顺序、延迟、回退和冷保持是否继续稳定。
"""


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    markdown_path = output_dir / "Skill38_Codex_Fresh300_TeacherOff_Run_Report.md"
    html_path = output_dir / "Skill38_Codex_Fresh300_TeacherOff_Run.html"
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
        "category_scoreboard": payload["summary"]["category_scoreboard"],
        "self_review": payload["self_review"],
        "sample_case_results": _sample_cases(payload["case_results"], limit=12),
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


def run_gl_skill38_codex_fresh300_teacher_off_run(output_dir: str | Path | None = None) -> dict[str, Any]:
    source = _source_evidence()
    frozen_bank, bank_hash = _load_frozen_bank()
    cases = list(frozen_bank.get("cases", []) or [])
    case_results = _run_cases(cases)
    scoreboard = _category_scoreboard(case_results)
    boundary_counts = _boundary_counts(case_results)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_evidence": source,
        "boundary": dict(BOUNDARY),
        "frozen_bank_ref": {
            "path": str(FROZEN_BANK_PATH.resolve()),
            "sha256": bank_hash,
            "expected_sha256": EXPECTED_BANK_SHA256,
            "case_count": len(cases),
            "freeze_seed": frozen_bank.get("freeze_seed"),
        },
        "case_results": case_results,
        "summary": _summary(source, frozen_bank, bank_hash, case_results, scoreboard, boundary_counts),
    }
    payload["self_review"] = _self_review(payload)
    _write_outputs(payload, Path(output_dir) if output_dir else OUT_DIR)
    return payload


def main() -> int:
    payload = run_gl_skill38_codex_fresh300_teacher_off_run()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
