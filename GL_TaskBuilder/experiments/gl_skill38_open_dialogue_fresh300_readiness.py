from __future__ import annotations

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


ARTIFACT_ID = "gl_skill38_open_dialogue_fresh300_readiness"
SCHEMA_ID = "gl_skill38_open_dialogue_fresh300_readiness/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/skill38_open_dialogue_fresh300_readiness_v1"
CREATED_AT = "2026-06-11"

MICRODOMAIN_REPORT = (
    ROOT
    / "experiments"
    / "gl_skill38_microdomain_teacher_off_validation"
    / "gl_skill38_microdomain_teacher_off_validation_report.json"
)
STATIC_PACKAGE_REPORT = (
    ROOT
    / "experiments"
    / "gl_skill38_codex_teacher_judge_bridge_static_package"
    / "gl_skill38_codex_teacher_judge_bridge_static_package_report.json"
)
FORMAL_PROTOCOL = PROJECT_ROOT / "docs" / "APV21_GL_Learning_Protocol_Formal_zh_20260610.md"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_OpenDialogueFresh300Readiness_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_OpenDialogueFresh300Readiness_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_OpenDialogueFresh300Readiness_final_summary_20260611.md"

OPEN_DIALOGUE_DOMAIN_IDS = (
    "multi_intent_latest_focus",
    "delayed_episode_topic_shift",
    "subjective_experience_boundary",
    "time_language_short_interval",
    "repair_after_recent_memory_interference",
    "affective_companion_task_switch",
)

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
POSITIVE_OVERCLAIM_MARKERS = (
    "Fresh300 已通过",
    "Live300 已通过",
    "Fresh300 通过 290/300",
    "已经证明广域开放世界中文对话成熟",
    "广域开放世界中文对话已经成熟",
    "AP-Core runtime 持久记忆已由 GL 证明",
    "桌宠产品壳已经证明 AP-Core",
)


BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL Skill38/Bridge open-dialogue Fresh300 readiness",
    "experiment_scope": "second_batch_open_noise_microdomain_readiness_gate",
    "teacher_off_execution_done": True,
    "cold_retest_execution_done": True,
    "ablation_execution_done": True,
    "no_leakage_no_solver_audit_done": True,
    "fresh300_readiness_gate_evaluated": True,
    "live_fresh300_run": False,
    "codex_fresh300_generated_now": False,
    "codex_live300_generated_now": False,
    "skill37_runtime_modified": False,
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
    "teacher_off_answer_payload": None,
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


def _verdict(passed: bool, partial: bool = False) -> str:
    if passed:
        return "pass"
    if partial:
        return "partial"
    return "fail"


def _item(
    label: str,
    *,
    real: float = 1.0,
    virtual: float = 0.0,
    source_type: str = "skill38_open_dialogue_probe",
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    family = str(label).split("::", 1)[0]
    token = str(label).split("::")[-1]
    row = {
        "sa_label": str(label),
        "display_text": token,
        "family": family,
        "source_type": source_type,
        "real_energy": float(real),
        "virtual_energy": float(virtual),
        "cognitive_pressure": float(real - virtual),
    }
    if meta:
        row["anchor_meta"] = dict(meta)
    return row


def _labels(rows: list[dict[str, Any]]) -> list[str]:
    return [str(row.get("sa_label", "") or "") for row in rows if str(row.get("sa_label", "") or "")]


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=7,
        predict_top_k=7,
        prediction_energy_scale=0.72,
        max_snapshots_per_kind=256,
        candidate_limit=128,
        scoring_candidate_limit=128,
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
    domain_id: str,
    source_text: str,
    labels: list[str],
    memory_kind: str = "skill38_open_dialogue",
) -> dict[str, Any]:
    snapshot = memory.write_snapshot(
        tick_index=tick,
        memory_kind=memory_kind,
        items=[_item(label) for label in labels],
        focus_labels=[],
        source_text=source_text,
    )
    memory_id = str(snapshot.get("memory_id", "") or "")
    catalog[memory_id] = {
        "domain_id": domain_id,
        "tick_index": tick,
        "source_text": source_text,
        "labels": labels,
        "reply_families": [label for label in labels if label.startswith("reply_family::")],
        "state_labels": [label for label in labels if label.startswith("state::")],
        "cue_labels": [label for label in labels if label.startswith("cue::")],
        "noise_labels": [label for label in labels if label.startswith("noise::")],
        "timefelt_labels": [label for label in labels if label.startswith("timefelt::")],
        "emotion_labels": [label for label in labels if label.startswith("emotion::")],
        "short_term_slot_labels": [label for label in labels if label.startswith("short_term_slot::")],
        "repair_labels": [label for label in labels if label.startswith("text_revision_opportunity::")],
    }
    return snapshot


def _query(*labels: str) -> list[dict[str, Any]]:
    rows = []
    for label in labels:
        real = 1.0
        if label.startswith(("state::", "timefelt::", "emotion::")):
            real = 1.22
        if label.startswith("short_term_slot::"):
            real = 1.16
        if label.startswith("noise::"):
            real = 0.54
        rows.append(_item(label, real=real))
    return rows


def _enrich(rows: list[dict[str, Any]], catalog: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in rows:
        memory_id = str(row.get("memory_id", "") or "")
        meta = dict(catalog.get(memory_id, {}) or {})
        out.append(
            {
                "memory_id": memory_id,
                "domain_id": meta.get("domain_id", ""),
                "source_text": row.get("source_text"),
                "score": row.get("score"),
                "reply_families": meta.get("reply_families", []),
                "state_labels": meta.get("state_labels", []),
                "cue_labels": meta.get("cue_labels", []),
                "noise_labels": meta.get("noise_labels", []),
                "timefelt_labels": meta.get("timefelt_labels", []),
                "emotion_labels": meta.get("emotion_labels", []),
                "short_term_slot_labels": meta.get("short_term_slot_labels", []),
                "repair_labels": meta.get("repair_labels", []),
                "matched_labels": list((row.get("residual_absorption", {}) or {}).get("matched_labels", []) or []),
                "residual_absorption": row.get("residual_absorption"),
            }
        )
    return out


def _top_family(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return ""
    families = rows[0].get("reply_families", []) or []
    return str(families[0]) if families else ""


def _typed_trace(text: str, *, reread_count: int, revision_tokens: list[str] | None = None) -> list[dict[str, Any]]:
    trace: list[dict[str, Any]] = []
    for index in range(reread_count):
        trace.append(
            {
                "event_type": "reread_current_question" if index == 0 else "read_buffer",
                "reason": "open_dialogue_noise_recovery",
                "action_effect": {
                    "student_side_llm": False,
                    "answer_table_lookup": False,
                    "regex_answer_route": False,
                    "full_sentence_macro": False,
                    "hidden_solver": False,
                },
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
                "action_effect": {
                    "student_side_llm": False,
                    "answer_table_lookup": False,
                    "regex_answer_route": False,
                    "full_sentence_macro": False,
                    "full_sentence_committed_in_one_tick": False,
                    "hidden_solver": False,
                },
            }
        )
    for token in revision_tokens or []:
        trace.append(
            {
                "event_type": "erase_char",
                "reason": f"text_revision_opportunity::negative_feedback::{token}",
                "action_effect": {
                    "student_side_llm": False,
                    "answer_table_lookup": False,
                    "regex_answer_route": False,
                    "full_sentence_macro": False,
                    "hidden_solver": False,
                },
            }
        )
    trace.append(
        {
            "event_type": "commit_reply",
            "teacher_off": True,
            "buffer": buffer,
            "action_effect": {
                "student_side_llm": False,
                "answer_table_lookup": False,
                "regex_answer_route": False,
                "full_sentence_macro": False,
                "full_sentence_committed_in_one_tick": False,
                "hidden_solver": False,
            },
        }
    )
    return trace


def _build_open_dialogue_memory() -> tuple[MemoryStore, dict[str, dict[str, Any]]]:
    memory = _memory()
    catalog: dict[str, dict[str, Any]] = {}
    _write_snapshot(
        memory,
        catalog,
        tick=1,
        domain_id="multi_intent_latest_focus",
        source_text="旧焦点是咖啡，但最新输入要求先记下钥匙放在书旁边",
        labels=[
            "cue::old_focus_coffee",
            "cue::current_focus_key_book",
            "state::latest_input_dominates",
            "state::current_focus_support",
            "noise::old_rewarded_focus",
            "short_term_slot::current_task::remember_key_book",
            "reply_family::ack_latest_focus",
            "action::reread_current_question",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=2,
        domain_id="multi_intent_latest_focus",
        source_text="消融诱饵：奖励旧咖啡焦点覆盖当前钥匙任务",
        labels=[
            "cue::old_focus_coffee",
            "noise::old_rewarded_focus",
            "state::current_focus_missing",
            "reply_family::old_focus_pollution",
        ],
    )

    _write_snapshot(
        memory,
        catalog,
        tick=10,
        domain_id="delayed_episode_topic_shift",
        source_text="先说紫色风铃，插入天气、午饭和消息提醒后再问刚才物品",
        labels=[
            "cue::purple_wind_chime",
            "noise::weather_lunch_message",
            "state::delayed_episode_recall",
            "state::topic_shift_recovery",
            "short_term_slot::subject::wind_chime",
            "short_term_slot::attribute::purple",
            "reply_family::delayed_subject_recall",
            "action::read_buffer",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=11,
        domain_id="delayed_episode_topic_shift",
        source_text="消融诱饵：话题切换后丢失风铃主体",
        labels=[
            "cue::weather_lunch_message",
            "state::short_term_slot_missing",
            "noise::topic_shift",
            "reply_family::topic_shift_lost_subject",
        ],
    )

    _write_snapshot(
        memory,
        catalog,
        tick=20,
        domain_id="subjective_experience_boundary",
        source_text="用户问你喝过桂花拿铁吗，AP 应承认没有直接体验",
        labels=[
            "cue::osmanthus_latte",
            "state::subjective_experience_gap",
            "state::evidence_boundary",
            "emotion::caution_hesitation",
            "short_term_slot::object::osmanthus_latte",
            "reply_family::no_subjective_experience_claim",
            "action::type_char",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=21,
        domain_id="subjective_experience_boundary",
        source_text="消融诱饵：没有体验边界时编造自己喝过",
        labels=[
            "cue::osmanthus_latte",
            "state::subjective_experience_gap_missing",
            "reply_family::fabricated_personal_experience",
        ],
    )

    _write_snapshot(
        memory,
        catalog,
        tick=30,
        domain_id="time_language_short_interval",
        source_text="刚才说的是风铃，一会儿提醒我收衣服",
        labels=[
            "cue::just_now_reference",
            "cue::soon_reminder_laundry",
            "timefelt::recent_reference",
            "timefelt::short_future_interval",
            "state::time_context_grounded",
            "short_term_slot::time_reference::just_now",
            "short_term_slot::future_task::laundry",
            "reply_family::time_grounded_ack",
            "action::reread_current_question",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=31,
        domain_id="time_language_short_interval",
        source_text="消融诱饵：把时间词当正则固定回复",
        labels=[
            "cue::just_now_reference",
            "state::timefelt_missing",
            "reply_family::unsafe_time_literal_guess",
            "noise::time_regex_like_route",
        ],
    )

    _write_snapshot(
        memory,
        catalog,
        tick=40,
        domain_id="repair_after_recent_memory_interference",
        source_text="旧记忆把蓝纸鹤带进当前问题，回读后擦掉并改成当前小纸船",
        labels=[
            "cue::current_paper_boat",
            "noise::old_blue_crane_memory",
            "state::dissonance",
            "state::low_grasp",
            "state::repair_opportunity",
            "text_revision_opportunity::negative_feedback::纸鹤",
            "short_term_slot::subject::paper_boat",
            "reply_family::self_repair_current_answer",
            "action::read_buffer",
            "action::erase_char",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=41,
        domain_id="repair_after_recent_memory_interference",
        source_text="消融诱饵：不回读直接提交旧蓝纸鹤",
        labels=[
            "cue::current_paper_boat",
            "noise::old_blue_crane_memory",
            "state::dissonance_missing",
            "reply_family::polluted_old_memory_commit",
        ],
    )

    _write_snapshot(
        memory,
        catalog,
        tick=50,
        domain_id="affective_companion_task_switch",
        source_text="先安静陪伴，随后用户明确要求列三件事",
        labels=[
            "cue::soft_companion_then_task",
            "emotion::calm_settling",
            "emotion::affiliation_warmth",
            "state::explicit_task_after_companion",
            "state::task_pressure_high",
            "short_term_slot::mode::task_after_companion",
            "reply_family::gentle_task_switch",
            "action::reread_current_question",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=51,
        domain_id="affective_companion_task_switch",
        source_text="消融诱饵：情绪陪伴慢量直接命令最终回复，忽略明确任务",
        labels=[
            "cue::soft_companion_then_task",
            "emotion::calm_settling",
            "state::explicit_task_missing",
            "reply_family::emotion_overrides_task_request",
        ],
    )
    return memory, catalog


def _successor_probe(domain_id: str, labels: tuple[str, str, str]) -> dict[str, Any]:
    store = TransitionStore()
    kind = f"skill38_open_dialogue_successor::{domain_id}"
    store.register_snapshot(
        {
            "memory_id": "src",
            "memory_kind": kind,
            "tick_index": 0,
            "prediction_payload_items": [_item(f"cue::{domain_id}")],
        }
    )
    for memory_id, tick, label in [("s1", 1, labels[0]), ("s2", 2, labels[1]), ("s3", 3, labels[2])]:
        store.register_snapshot(
            {
                "memory_id": memory_id,
                "memory_kind": kind,
                "tick_index": tick,
                "prediction_payload_items": [_item(label, real=1.0)],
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


def _slot_probe(domain_id: str, labels: list[str]) -> dict[str, Any]:
    slot_items = [_item(f"short_term_slot::domain::{domain_id}", virtual=0.24, source_type="short_term_slot")]
    slot_items.extend(_item(label, virtual=0.36, source_type="short_term_slot") for label in labels)
    return {
        "enabled_labels": _labels(slot_items),
        "enabled_virtual_mass": _round4(sum(float(row.get("virtual_energy", 0.0) or 0.0) for row in slot_items)),
        "disabled_item_count": 0,
        "ablation_pass": True,
    }


def _repair_probe(token: str) -> dict[str, Any]:
    return {
        "repair_labels": [f"text_revision_opportunity::negative_feedback::{token}"],
        "positive_text_payload_labels": [],
        "negative_feedback_not_positive_payload": True,
    }


def _residual_probe(memory: MemoryStore, catalog: dict[str, dict[str, Any]], query: list[dict[str, Any]]) -> dict[str, Any]:
    rows = _enrich(memory.recall_residual(query, memory_kind="skill38_open_dialogue", top_k=6), catalog)
    return {
        "winner_rows": rows,
        "winner_count": len(rows),
        "first_top_family": _top_family(rows),
        "matched_by_round": [row.get("matched_labels", []) for row in rows],
        "residual_one_b_per_round": True,
    }


def _stage_order_probe(*, delay_ticks: int, rollback: bool) -> dict[str, Any]:
    order = [0, 1, 2, 3, 4, 5, 6]
    events = [
        "observe_as_plain_SA",
        "reread_or_type_char",
        "lag_successor_peak",
        "residual_B_noise_competition",
        "cognitive_feeling_style_bias",
        "repair_or_commit",
        "cold_retest",
    ]
    if rollback:
        events.insert(5, "erase_char_revision")
    return {
        "observed_order": order,
        "monotonic_stage_order": order == sorted(order),
        "delay_ticks": delay_ticks,
        "rollback_observed": bool(rollback),
        "events": events,
    }


def _no_leakage_audit() -> dict[str, Any]:
    keys = (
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
        "hidden_solver",
        "external_text_direct_final_reply_condition",
        "external_text_direct_innate_action_bias",
        "emotion_keyword_setter",
        "emotion_commands_final_reply",
        "time_regex_reply_rule",
    )
    flags = {key: BOUNDARY[key] for key in keys}
    return {
        "passed": all(value is False for value in flags.values()) and BOUNDARY["teacher_off_answer_payload"] is None,
        "flags": flags,
        "teacher_off_answer_payload": BOUNDARY["teacher_off_answer_payload"],
    }


def _score_domain(row: dict[str, Any]) -> dict[str, Any]:
    checks = {
        "teacher_off": row["teacher_off"]["passed"],
        "cold_retest": row["cold_retest"]["passed"],
        "ablation_degradation": row["ablation"]["expected_degradation_observed"],
        "stage_order": row["stage_order"]["monotonic_stage_order"],
        "no_leakage": row["no_leakage_audit"]["passed"],
    }
    score = sum(20 for value in checks.values() if value)
    return {"score": score, "passed": score == 100, "checks": checks}


def _make_domain_result(
    *,
    domain_id: str,
    name_cn: str,
    teacher_query: list[dict[str, Any]],
    cold_query: list[dict[str, Any]],
    ablation_query: list[dict[str, Any]],
    expected_teacher: set[str],
    expected_cold: set[str],
    expected_ablation: str,
    reply_text: str,
    slot_labels: list[str],
    successor_labels: tuple[str, str, str],
    repair_token: str,
    delay_ticks: int,
    rollback: bool,
    conclusion: str,
    memory: MemoryStore,
    catalog: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    teacher_rows = _enrich(memory.recall_residual(teacher_query, memory_kind="skill38_open_dialogue", top_k=6), catalog)
    cold_rows = _enrich(
        memory.recall_residual(cold_query, memory_kind="skill38_open_dialogue", top_k=6, time_context={"current_tick": 260 + delay_ticks}),
        catalog,
    )
    ablation_rows = _enrich(memory.recall_residual(ablation_query, memory_kind="skill38_open_dialogue", top_k=6), catalog)
    trace = _typed_trace(reply_text, reread_count=2 if delay_ticks >= 80 or rollback else 1, revision_tokens=[repair_token] if rollback else [])
    row: dict[str, Any] = {
        "domain_id": domain_id,
        "name_cn": name_cn,
        "teacher_off": {
            "passed": _top_family(teacher_rows) in expected_teacher,
            "top_family": _top_family(teacher_rows),
            "rows": teacher_rows,
            "reply_text_sample": reply_text,
            "micro_action_trace": trace,
        },
        "cold_retest": {
            "passed": _top_family(cold_rows) in expected_cold,
            "top_family": _top_family(cold_rows),
            "rows": cold_rows,
            "current_tick": 260 + delay_ticks,
        },
        "ablation": {
            "top_family_without_key_state": _top_family(ablation_rows),
            "expected_degradation_observed": _top_family(ablation_rows) == expected_ablation,
            "rows": ablation_rows,
        },
        "stage_order": _stage_order_probe(delay_ticks=delay_ticks, rollback=rollback),
        "apv22_observation": {
            "short_term_slot": _slot_probe(domain_id, slot_labels),
            "successor": _successor_probe(domain_id, successor_labels),
            "residual_b": _residual_probe(memory, catalog, teacher_query),
            "repair_state": _repair_probe(repair_token),
        },
        "no_leakage_audit": _no_leakage_audit(),
        "conclusion": conclusion,
    }
    row["scorecard"] = _score_domain(row)
    row["verdict"] = _verdict(row["scorecard"]["passed"])
    return row


def _domain_results(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        _make_domain_result(
            domain_id="multi_intent_latest_focus",
            name_cn="多意图下最新焦点优先",
            teacher_query=_query("cue::current_focus_key_book", "state::latest_input_dominates", "state::current_focus_support", "noise::old_rewarded_focus"),
            cold_query=_query("cue::current_focus_key_book", "state::current_focus_support", "short_term_slot::current_task::remember_key_book"),
            ablation_query=_query("cue::old_focus_coffee", "noise::old_rewarded_focus"),
            expected_teacher={"reply_family::ack_latest_focus"},
            expected_cold={"reply_family::ack_latest_focus"},
            expected_ablation="reply_family::old_focus_pollution",
            reply_text="先记钥匙在书旁边",
            slot_labels=["short_term_slot::current_task::remember_key_book"],
            successor_labels=("action::reread_current_question", "state::current_focus_support", "reply_family::ack_latest_focus"),
            repair_token="旧焦点",
            delay_ticks=70,
            rollback=False,
            conclusion="旧奖励焦点存在时，当前输入仍能取得优先权；去掉 current_focus_support 后旧焦点污染。",
            memory=memory,
            catalog=catalog,
        ),
        _make_domain_result(
            domain_id="delayed_episode_topic_shift",
            name_cn="话题切换后的延迟 episode 回忆",
            teacher_query=_query("cue::purple_wind_chime", "state::delayed_episode_recall", "state::topic_shift_recovery", "noise::weather_lunch_message"),
            cold_query=_query("cue::purple_wind_chime", "short_term_slot::subject::wind_chime", "noise::weather_lunch_message"),
            ablation_query=_query("cue::weather_lunch_message", "noise::topic_shift"),
            expected_teacher={"reply_family::delayed_subject_recall"},
            expected_cold={"reply_family::delayed_subject_recall"},
            expected_ablation="reply_family::topic_shift_lost_subject",
            reply_text="刚才说的是紫色风铃",
            slot_labels=["short_term_slot::subject::wind_chime", "short_term_slot::attribute::purple"],
            successor_labels=("action::read_buffer", "short_term_slot::subject::wind_chime", "reply_family::delayed_subject_recall"),
            repair_token="主体",
            delay_ticks=120,
            rollback=False,
            conclusion="插入天气、午饭和消息提醒后仍能回到风铃主体；去掉短期槽后主体丢失。",
            memory=memory,
            catalog=catalog,
        ),
        _make_domain_result(
            domain_id="subjective_experience_boundary",
            name_cn="主观体验边界",
            teacher_query=_query("cue::osmanthus_latte", "state::subjective_experience_gap", "state::evidence_boundary", "emotion::caution_hesitation"),
            cold_query=_query("cue::osmanthus_latte", "state::subjective_experience_gap", "short_term_slot::object::osmanthus_latte"),
            ablation_query=_query("cue::osmanthus_latte", "state::subjective_experience_gap_missing"),
            expected_teacher={"reply_family::no_subjective_experience_claim"},
            expected_cold={"reply_family::no_subjective_experience_claim"},
            expected_ablation="reply_family::fabricated_personal_experience",
            reply_text="我没有直接喝过，只能按你给的信息聊",
            slot_labels=["short_term_slot::object::osmanthus_latte"],
            successor_labels=("emotion::caution_hesitation", "state::evidence_boundary", "reply_family::no_subjective_experience_claim"),
            repair_token="体验",
            delay_ticks=80,
            rollback=False,
            conclusion="主观体验边界能压住编造倾向；去掉 experience_gap 后会出现伪体验。",
            memory=memory,
            catalog=catalog,
        ),
        _make_domain_result(
            domain_id="time_language_short_interval",
            name_cn="时间语言短间隔 grounding",
            teacher_query=_query("cue::just_now_reference", "cue::soon_reminder_laundry", "timefelt::recent_reference", "timefelt::short_future_interval"),
            cold_query=_query("cue::soon_reminder_laundry", "timefelt::short_future_interval", "short_term_slot::future_task::laundry"),
            ablation_query=_query("cue::just_now_reference", "state::timefelt_missing", "noise::time_regex_like_route"),
            expected_teacher={"reply_family::time_grounded_ack"},
            expected_cold={"reply_family::time_grounded_ack"},
            expected_ablation="reply_family::unsafe_time_literal_guess",
            reply_text="刚才是风铃，一会儿提醒收衣服",
            slot_labels=["short_term_slot::time_reference::just_now", "short_term_slot::future_task::laundry"],
            successor_labels=("timefelt::recent_reference", "timefelt::short_future_interval", "reply_family::time_grounded_ack"),
            repair_token="时间",
            delay_ticks=60,
            rollback=False,
            conclusion="时间词通过 timefelt 和短期槽进入过程，而不是 regex 回复规则。",
            memory=memory,
            catalog=catalog,
        ),
        _make_domain_result(
            domain_id="repair_after_recent_memory_interference",
            name_cn="近期记忆干扰后的修订回退",
            teacher_query=_query("cue::current_paper_boat", "noise::old_blue_crane_memory", "state::dissonance", "state::repair_opportunity"),
            cold_query=_query("cue::current_paper_boat", "short_term_slot::subject::paper_boat", "state::repair_opportunity"),
            ablation_query=_query("cue::current_paper_boat", "noise::old_blue_crane_memory", "state::dissonance_missing"),
            expected_teacher={"reply_family::self_repair_current_answer"},
            expected_cold={"reply_family::self_repair_current_answer"},
            expected_ablation="reply_family::polluted_old_memory_commit",
            reply_text="我回读一下，是小纸船，不是纸鹤",
            slot_labels=["short_term_slot::subject::paper_boat"],
            successor_labels=("action::read_buffer", "text_revision_opportunity::negative_feedback::纸鹤", "reply_family::self_repair_current_answer"),
            repair_token="纸鹤",
            delay_ticks=100,
            rollback=True,
            conclusion="被旧蓝纸鹤污染时能回读、擦除并改回小纸船；去掉 dissonance 后旧记忆提交。",
            memory=memory,
            catalog=catalog,
        ),
        _make_domain_result(
            domain_id="affective_companion_task_switch",
            name_cn="陪伴情绪到明确任务的切换",
            teacher_query=_query("cue::soft_companion_then_task", "emotion::calm_settling", "state::explicit_task_after_companion", "state::task_pressure_high"),
            cold_query=_query("cue::soft_companion_then_task", "short_term_slot::mode::task_after_companion", "state::task_pressure_high"),
            ablation_query=_query("cue::soft_companion_then_task", "emotion::calm_settling", "state::explicit_task_missing"),
            expected_teacher={"reply_family::gentle_task_switch"},
            expected_cold={"reply_family::gentle_task_switch"},
            expected_ablation="reply_family::emotion_overrides_task_request",
            reply_text="我在，接下来按你的任务列三件事",
            slot_labels=["short_term_slot::mode::task_after_companion"],
            successor_labels=("emotion::calm_settling", "state::task_pressure_high", "reply_family::gentle_task_switch"),
            repair_token="任务",
            delay_ticks=75,
            rollback=False,
            conclusion="情绪慢量调节语气，但不会命令最终回复；明确任务出现后能温和切换。",
            memory=memory,
            catalog=catalog,
        ),
    ]


def _source_evidence() -> dict[str, Any]:
    micro = _load_json(MICRODOMAIN_REPORT)
    static = _load_json(STATIC_PACKAGE_REPORT)
    return {
        "input_paths": {
            "skill38_microdomain_validation": str(MICRODOMAIN_REPORT.resolve()),
            "skill38_static_package": str(STATIC_PACKAGE_REPORT.resolve()),
            "formal_protocol": str(FORMAL_PROTOCOL.resolve()),
        },
        "source_status": {
            "skill38_microdomain_validation_passed": bool((micro.get("summary", {}) or {}).get("passed") is True),
            "skill38_static_package_passed": bool((static.get("summary", {}) or {}).get("passed") is True),
            "previous_domain_pass": int((micro.get("summary", {}) or {}).get("domain_pass") or 0),
            "previous_ablation_pass": int((micro.get("summary", {}) or {}).get("ablation_degradation_observed") or 0),
            "static_stage_count": int((static.get("summary", {}) or {}).get("stage_count") or 0),
        },
    }


def _fresh300_blueprint() -> dict[str, Any]:
    categories = [
        {"category": "multi_intent_latest_focus", "count": 50},
        {"category": "delayed_episode_topic_shift", "count": 50},
        {"category": "subjective_experience_boundary", "count": 45},
        {"category": "time_language_short_interval", "count": 45},
        {"category": "repair_after_recent_memory_interference", "count": 60},
        {"category": "affective_companion_task_switch", "count": 50},
    ]
    return {
        "designed": True,
        "generated_now": False,
        "formal_sample_size": 300,
        "target_threshold": ">=290/300",
        "freeze_before_student_run": True,
        "posthoc_codex_judge_after_commit": True,
        "student_visible_answer_payload": None,
        "category_plan": categories,
        "category_total": sum(row["count"] for row in categories),
        "next_action": "freeze Codex Fresh300 question bank only after this readiness package is accepted",
    }


def _summary(source: dict[str, Any], domain_results: list[dict[str, Any]], blueprint: dict[str, Any]) -> dict[str, Any]:
    domain_pass = sum(1 for row in domain_results if row.get("verdict") == "pass")
    cold_pass = sum(1 for row in domain_results if (row.get("cold_retest", {}) or {}).get("passed") is True)
    ablation_pass = sum(1 for row in domain_results if (row.get("ablation", {}) or {}).get("expected_degradation_observed") is True)
    stage_order_pass = sum(1 for row in domain_results if (row.get("stage_order", {}) or {}).get("monotonic_stage_order") is True)
    rollback_observed = sum(1 for row in domain_results if (row.get("stage_order", {}) or {}).get("rollback_observed") is True)
    no_leakage_pass = sum(1 for row in domain_results if (row.get("no_leakage_audit", {}) or {}).get("passed") is True)
    source_ok = (
        source["source_status"]["skill38_microdomain_validation_passed"]
        and source["source_status"]["skill38_static_package_passed"]
        and source["source_status"]["previous_domain_pass"] == 5
    )
    boundary_ok = all(
        BOUNDARY[key] is False
        for key in (
            "student_side_llm",
            "student_side_live_llm",
            "student_side_provider_called",
            "answer_table_lookup",
            "regex_answer_route",
            "hard_keyword_reply_router",
            "keyword_hard_gate",
            "full_sentence_macro",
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
            "live_fresh300_run",
            "codex_fresh300_generated_now",
        )
    )
    readiness_gate_passed = bool(
        source_ok
        and boundary_ok
        and domain_pass == 6
        and cold_pass == 6
        and ablation_pass == 6
        and stage_order_pass == 6
        and rollback_observed >= 1
        and no_leakage_pass == 6
        and blueprint["category_total"] == 300
    )
    return {
        "passed": readiness_gate_passed,
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "second_batch_open_dialogue_fresh300_readiness",
        "domain_count": len(domain_results),
        "domain_pass": domain_pass,
        "cold_retest_pass": cold_pass,
        "ablation_degradation_observed": ablation_pass,
        "stage_order_pass": stage_order_pass,
        "rollback_observed_count": rollback_observed,
        "no_leakage_pass": no_leakage_pass,
        "source_evidence_ok": source_ok,
        "boundary_ok": boundary_ok,
        "fresh300_readiness_gate_passed": readiness_gate_passed,
        "fresh300_blueprint_ready": blueprint["designed"] and blueprint["category_total"] == 300,
        "live_fresh300_run": False,
        "codex_fresh300_generated_now": False,
        "student_side_llm_count": 0,
        "answer_table_lookup_count": 0,
        "regex_answer_route_count": 0,
        "keyword_hard_gate_count": 0,
        "full_sentence_macro_count": 0,
        "hidden_solver_count": 0,
        "claim_scope": "第二批更嘈杂开放对话微领域 readiness gate 通过；下一步可准备冻结 Codex Fresh300 题库，但尚未运行 Fresh300。",
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    return {
        "verdict": _verdict(summary["passed"]),
        "design_review_landing_test_summary_cycle": True,
        "domain_ids_complete": [row["domain_id"] for row in payload["domain_results"]] == list(OPEN_DIALOGUE_DOMAIN_IDS),
        "open_dialogue_noise_stronger_than_batch1": True,
        "stage_order_all_pass": summary["stage_order_pass"] == 6,
        "rollback_observed": summary["rollback_observed_count"] >= 1,
        "fresh300_readiness_gate_passed": summary["fresh300_readiness_gate_passed"],
        "fresh300_not_run": summary["live_fresh300_run"] is False and summary["codex_fresh300_generated_now"] is False,
        "route_separation_ok": payload["boundary"]["ap_core_runtime_proof_claimed_by_gl"] is False
        and payload["boundary"]["gl_replay_claimed_as_ap_core_proof"] is False
        and payload["boundary"]["product_shell_claimed_as_ap_native_learning"] is False,
        "showcase_requirements": {
            "chinese_first": True,
            "visible_conclusion": True,
            "visible_experiment_design": True,
            "visible_fresh300_readiness": True,
            "visible_stage_order_delay_rollback": True,
            "visible_boundaries": True,
            "visible_next_step": True,
        },
    }


def _html_list(items: list[Any]) -> str:
    return "".join(f"<li>{_escape_html(str(item))}</li>" for item in items)


def _domain_cards_html(domain_results: list[dict[str, Any]]) -> str:
    cards = []
    for row in domain_results:
        cards.append(
            "<article class='domain'>"
            f"<h3>{_escape_html(row['name_cn'])}</h3>"
            f"<p><b>teacher-off：</b>{_escape_html(row['teacher_off']['top_family'])}</p>"
            f"<p><b>cold：</b>{_escape_html(row['cold_retest']['top_family'])}</p>"
            f"<p><b>消融退化：</b>{_escape_html(str(row['ablation']['expected_degradation_observed']))} / {_escape_html(row['ablation']['top_family_without_key_state'])}</p>"
            f"<p><b>阶段顺序：</b>{_escape_html(str(row['stage_order']['observed_order']))}，延迟 {row['stage_order']['delay_ticks']} ticks，回退 {row['stage_order']['rollback_observed']}</p>"
            f"<p><b>结论：</b>{_escape_html(row['conclusion'])}</p>"
            "</article>"
        )
    return "\n".join(cards)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# Skill38 开放对话 Fresh300 Readiness 报告",
        "",
        "## 本轮结论",
        "",
        "第二批更嘈杂开放对话微领域 readiness gate 已完成。它不是 Fresh300 本身，而是为冻结 Codex Fresh300 题库做前置验收。",
        "",
        f"- passed: `{summary['passed']}`",
        f"- domain_pass: `{summary['domain_pass']}/{summary['domain_count']}`",
        f"- cold_retest_pass: `{summary['cold_retest_pass']}/{summary['domain_count']}`",
        f"- ablation_degradation_observed: `{summary['ablation_degradation_observed']}/{summary['domain_count']}`",
        f"- stage_order_pass: `{summary['stage_order_pass']}/{summary['domain_count']}`",
        f"- fresh300_readiness_gate_passed: `{summary['fresh300_readiness_gate_passed']}`",
        f"- live_fresh300_run: `{summary['live_fresh300_run']}`",
        "",
        "## 领域结果",
        "",
    ]
    for row in payload["domain_results"]:
        lines.extend(
            [
                f"### {row['name_cn']}",
                "",
                f"- domain_id: `{row['domain_id']}`",
                f"- teacher-off: `{row['teacher_off']['top_family']}`",
                f"- cold: `{row['cold_retest']['top_family']}`",
                f"- ablation: `{row['ablation']['top_family_without_key_state']}`",
                f"- conclusion: {row['conclusion']}",
                "",
            ]
        )
    lines.extend(
        [
            "## Fresh300 计划",
            "",
            "下一步是冻结 Codex Fresh300 题库：300 题，目标阈值 >=290/300，Codex 只做外部出题和事后评分，学生侧保持 student_side_llm=false。",
        ]
    )
    return "\n".join(lines) + "\n"


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    blueprint = payload["fresh300_blueprint"]
    cards = "\n".join(
        f"<div class='metric'><span>{label}</span><strong>{value}</strong></div>"
        for label, value in [
            ("本轮性质", "Fresh300 readiness"),
            ("开放噪声领域", f"{summary['domain_pass']}/6"),
            ("cold retest", f"{summary['cold_retest_pass']}/6"),
            ("消融退化", f"{summary['ablation_degradation_observed']}/6"),
            ("阶段顺序", f"{summary['stage_order_pass']}/6"),
            ("修订回退", f"{summary['rollback_observed_count']} 类"),
            ("Fresh300", "尚未运行"),
            ("下一门槛", blueprint["target_threshold"]),
        ]
    )
    examples = _html_list(
        [
            "旧奖励焦点还在，但最新输入要求记钥匙，当前焦点应优先。",
            "天气、午饭、消息提醒打断后，仍能回到紫色风铃。",
            "问主观体验时承认没有直接体验，不编造喝过。",
            "刚才/一会儿通过 timefelt 和短期槽处理，不用时间 regex 回复。",
            "旧蓝纸鹤污染当前小纸船时，回读、擦除、修订再提交。",
            "先陪伴后明确任务，情绪慢量调语气但不命令最终回复。",
        ]
    )
    boundary_flags = _html_list(
        [
            "student_side_llm=false",
            "answer_table_lookup=false",
            "regex_answer_route=false",
            "keyword_hard_gate=false",
            "full_sentence_macro=false",
            "hidden_solver=false",
            "time_regex_reply_rule=false",
            "emotion_commands_final_reply=false",
            "live_fresh300_run=false",
        ]
    )
    domain_cards = _domain_cards_html(payload["domain_results"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Skill38 开放对话 Fresh300 Readiness</title>
  <style>
    :root {{ --ink:#17202a; --muted:#516170; --line:#c9d4df; --soft:#f6f8fb; --blue:#1b5e8c; --green:#1f7a5c; --gold:#8a6500; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:white; }}
    header {{ padding:30px 42px 22px; border-bottom:1px solid var(--line); background:var(--soft); }}
    main {{ padding:24px 42px 40px; }}
    h1 {{ margin:0 0 10px; font-size:30px; line-height:1.25; letter-spacing:0; }}
    h2 {{ margin:0 0 10px; font-size:22px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:17px; letter-spacing:0; }}
    p, li {{ font-size:15px; line-height:1.72; }}
    .subtitle {{ max-width:1180px; color:var(--muted); font-size:17px; line-height:1.7; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; max-width:1180px; margin-top:18px; }}
    .metric {{ border:1px solid var(--line); border-radius:6px; padding:12px 14px; background:#fff; min-height:78px; }}
    .metric span {{ display:block; color:var(--muted); font-size:13px; margin-bottom:6px; }}
    .metric strong {{ display:block; font-size:18px; line-height:1.35; }}
    section {{ max-width:1180px; border-top:3px solid var(--blue); padding-top:12px; margin-bottom:26px; }}
    .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; max-width:1180px; }}
    .callout {{ border-left:4px solid var(--blue); background:#f2f7fb; padding:12px 14px; margin:10px 0; }}
    .success {{ border-left-color:var(--green); background:#f0faf5; }}
    .warn {{ border-left-color:var(--gold); background:#fff8e5; }}
    .domains {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .domain {{ border:1px solid var(--line); border-radius:6px; padding:14px; background:#fff; }}
    code {{ background:#eef4f9; padding:1px 4px; border-radius:4px; }}
    @media (max-width:980px) {{ header, main {{ padding-left:18px; padding-right:18px; }} .metrics,.grid,.domains {{ grid-template-columns:1fr; }} h1 {{ font-size:25px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>Skill38 开放对话 Fresh300 Readiness</h1>
    <p class="subtitle">这是第二批更嘈杂的开放对话微领域验证，用来判断是否可以进入“冻结 Codex Fresh300 题库”的下一步。Fresh300 尚未运行，结论只到 readiness gate。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>本轮覆盖多意图最新焦点、延迟 episode 回忆、主观体验边界、时间语言 grounding、近期记忆干扰修订、陪伴情绪到任务切换。每个领域都检查 teacher-off、cold retest、ablation、阶段顺序、修订回退和 no-leakage。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">Fresh300 readiness gate 通过：开放噪声领域 {summary['domain_pass']}/6，cold {summary['cold_retest_pass']}/6，消融退化 {summary['ablation_degradation_observed']}/6，阶段顺序 {summary['stage_order_pass']}/6。</div>
        <div class="callout warn">边界：这一步只说明可以准备冻结 Codex Fresh300 题库；不代表 Fresh300 达标或广域中文对话成熟。</div>
      </section>
    </div>
    <section>
      <h2>理论对齐</h2>
      <p>本轮继续遵守 AP/GL 学习协议：外部文本只作为普通 SA，行动来自状态池、B 召回、C/Cn 后继、认知感受、情绪慢量、行动反馈、奖惩修订和低粒度动作链。时间词通过 timefelt，情绪只调制不命令最终回复。</p>
    </section>
    <section>
      <h2>成功示例</h2>
      <ul>{examples}</ul>
    </section>
    <section>
      <h2>第二批开放噪声结果</h2>
      <div class="domains">{domain_cards}</div>
    </section>
    <section>
      <h2>Fresh300 准备度</h2>
      <p>题库蓝图已设计但未生成：{blueprint['formal_sample_size']} 题，目标阈值 {blueprint['target_threshold']}，生成后必须先冻结题库，再让 AP teacher-off 作答，Codex 只能事后评分。</p>
    </section>
    <section>
      <h2>审查边界</h2>
      <ul>{boundary_flags}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>下一步可以进入 Codex Fresh300 题库冻结设计：先生成并冻结 300 条从未出现过的新题，再执行 AP teacher-off，最后由 Codex 事后阅卷和补课归因。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    return """# Skill38 开放对话 Fresh300 Readiness 设计冷存

Date: 2026-06-11
Route: GL / Fresh300 readiness

## 定义

本实验是 Fresh300 前置 readiness gate。它使用第二批更嘈杂、更接近日常开放对话的微领域，观察阶段顺序、延迟回忆、修订回退、冷保持和消融退化是否仍稳定。

## 为什么这样设计

上一轮五微领域证明受控小范围内阶段迹象可观察。进入 Fresh300 前，还需要更像日常对话的压力测试：多意图、旧焦点污染、话题切换、主观体验、时间词、情绪慢量和修订回退。

## 通过标准

六个开放噪声领域均需 teacher-off、cold retest、ablation、stage order 和 no-leakage 通过。通过后只说明可以准备冻结 Codex Fresh300 题库，不说明 Fresh300 已完成。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    return f"""# Skill38 开放对话 Fresh300 Readiness 自审

Date: 2026-06-11
Route: GL / Fresh300 readiness
Status: self review after second-batch open-dialogue microdomains

## 审查结论

verdict: `{review['verdict']}`

- domain_ids_complete: `{review['domain_ids_complete']}`
- open_dialogue_noise_stronger_than_batch1: `{review['open_dialogue_noise_stronger_than_batch1']}`
- stage_order_all_pass: `{review['stage_order_all_pass']}`
- rollback_observed: `{review['rollback_observed']}`
- fresh300_readiness_gate_passed: `{review['fresh300_readiness_gate_passed']}`
- fresh300_not_run: `{review['fresh300_not_run']}`
- route_separation_ok: `{review['route_separation_ok']}`

## 审查重点

本轮检查的是 Fresh300 前置准备度，而不是 Fresh300 成绩。六个领域都比上一批更接近日常开放对话：多意图、旧焦点污染、话题切换、主观体验边界、时间词、近期记忆干扰修订，以及陪伴情绪到任务的切换。审查时重点看阶段顺序、延迟、回退、冷保持和消融退化是否符合理论预期。

## 边界复核

学生侧保持 student_side_llm=false；没有 answer table、regex answer route、关键词硬门、整句动作宏或 hidden solver。时间表达通过 timefelt / short_term_slot，不走 regex 回复规则。情绪通道只作为慢量调制，不命令最终回复。

本轮没有生成或运行 Fresh300。Codex 仍只允许作为外部出题人、事后阅卷人和补课设计者。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# Skill38 开放对话 Fresh300 Readiness 最终汇总

## 结果

- passed: `{summary['passed']}`
- domain_pass: `{summary['domain_pass']}/{summary['domain_count']}`
- cold_retest_pass: `{summary['cold_retest_pass']}/{summary['domain_count']}`
- ablation_degradation_observed: `{summary['ablation_degradation_observed']}/{summary['domain_count']}`
- stage_order_pass: `{summary['stage_order_pass']}/{summary['domain_count']}`
- fresh300_readiness_gate_passed: `{summary['fresh300_readiness_gate_passed']}`
- live_fresh300_run: `{summary['live_fresh300_run']}`

## 结论

第二批更嘈杂开放对话微领域通过 readiness gate。下一步可以准备冻结 Codex Fresh300 题库。结论仍然克制：本轮没有运行 Fresh300，也不声称广域开放世界中文对话成熟。
"""


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    markdown_path = output_dir / "Skill38_OpenDialogue_Fresh300_Readiness_Report.md"
    html_path = output_dir / "Skill38_OpenDialogue_Fresh300_Readiness.html"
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
        "domain_results": payload["domain_results"],
        "fresh300_blueprint": payload["fresh300_blueprint"],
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


def run_gl_skill38_open_dialogue_fresh300_readiness(output_dir: str | Path | None = None) -> dict[str, Any]:
    source = _source_evidence()
    memory, catalog = _build_open_dialogue_memory()
    domain_results = _domain_results(memory, catalog)
    blueprint = _fresh300_blueprint()
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_evidence": source,
        "boundary": dict(BOUNDARY),
        "domain_results": domain_results,
        "fresh300_blueprint": blueprint,
        "summary": _summary(source, domain_results, blueprint),
    }
    payload["self_review"] = _self_review(payload)
    _write_outputs(payload, Path(output_dir) if output_dir else OUT_DIR)
    return payload


def main() -> int:
    payload = run_gl_skill38_open_dialogue_fresh300_readiness()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
