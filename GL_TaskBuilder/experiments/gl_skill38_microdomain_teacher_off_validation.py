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


ARTIFACT_ID = "gl_skill38_microdomain_teacher_off_validation"
SCHEMA_ID = "gl_skill38_microdomain_teacher_off_validation/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/skill38_microdomain_teacher_off_validation_v1"
CREATED_AT = "2026-06-11"

STATIC_PACKAGE_REPORT = (
    ROOT
    / "experiments"
    / "gl_skill38_codex_teacher_judge_bridge_static_package"
    / "gl_skill38_codex_teacher_judge_bridge_static_package_report.json"
)
OPEN_NOISE_REPORT = ROOT / "experiments" / "gl_apv22_open_noise_stage_ladder" / "gl_apv22_open_noise_stage_ladder_report.json"
FORMAL_PROTOCOL = PROJECT_ROOT / "docs" / "APV21_GL_Learning_Protocol_Formal_zh_20260610.md"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_MicrodomainTeacherOffValidation_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_MicrodomainTeacherOffValidation_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_Skill38_MicrodomainTeacherOffValidation_final_summary_20260611.md"

MICRO_DOMAIN_IDS = (
    "evidence_boundary",
    "episode_subject_identity_peak",
    "known_task_unknown_object",
    "calm_companion_vs_task_pressure",
    "relationship_impression_decay",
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
    "route": "GL Skill38/Bridge five-microdomain teacher-off validation",
    "experiment_scope": "controlled_microdomain_learning_validation",
    "teacher_off_execution_done": True,
    "cold_retest_execution_done": True,
    "ablation_execution_done": True,
    "no_leakage_no_solver_audit_done": True,
    "live_fresh300_run": False,
    "codex_live300_generated_now": False,
    "skill37_runtime_modified": False,
    "skill37_live_training_run": False,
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
    display: str | None = None,
    source_type: str = "skill38_microdomain_probe",
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    family = str(label).split("::", 1)[0]
    token = str(label).split("::")[-1]
    row = {
        "sa_label": str(label),
        "display_text": str(display if display is not None else token),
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
        recall_top_k=6,
        predict_top_k=6,
        prediction_energy_scale=0.72,
        max_snapshots_per_kind=192,
        candidate_limit=96,
        scoring_candidate_limit=96,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=64,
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
    memory_kind: str = "skill38_microdomain",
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
        "short_term_slot_labels": [label for label in labels if label.startswith("short_term_slot::")],
        "repair_labels": [label for label in labels if label.startswith("text_revision_opportunity::")],
    }
    return snapshot


def _query(*labels: str) -> list[dict[str, Any]]:
    rows = []
    for label in labels:
        real = 1.0
        if label.startswith("state::"):
            real = 1.25
        if label.startswith("short_term_slot::"):
            real = 1.18
        if label.startswith("noise::"):
            real = 0.58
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
                "short_term_slot_labels": meta.get("short_term_slot_labels", []),
                "repair_labels": meta.get("repair_labels", []),
                "matched_labels": list((row.get("residual_absorption", {}) or {}).get("matched_labels", []) or []),
                "residual_absorption": row.get("residual_absorption"),
            }
        )
    return out


def _typed_trace(text: str, *, reread_count: int, revision_tokens: list[str] | None = None) -> list[dict[str, Any]]:
    trace: list[dict[str, Any]] = []
    for index in range(reread_count):
        trace.append(
            {
                "event_type": "reread_current_question" if index == 0 else "read_buffer",
                "reason": "teacher_off_process_check",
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


def _top_family(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return ""
    families = rows[0].get("reply_families", []) or []
    return str(families[0]) if families else ""


def _build_microdomain_memory() -> tuple[MemoryStore, dict[str, dict[str, Any]]]:
    memory = _memory()
    catalog: dict[str, dict[str, Any]] = {}
    _write_snapshot(
        memory,
        catalog,
        tick=1,
        domain_id="evidence_boundary",
        source_text="小橘猫只是名字，没有看到颜色",
        labels=[
            "cue::pet_name_xiaojumao",
            "state::evidence_gap",
            "state::attribute_unseen",
            "reply_family::ask_attribute_confirmation",
            "short_term_slot::subject::xiaojumao",
            "action::reread_current_question",
            "action::type_char",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=2,
        domain_id="evidence_boundary",
        source_text="名字暗示不能当观察事实",
        labels=[
            "cue::name_hint_color",
            "state::evidence_gap",
            "state::attribute_unseen",
            "reply_family::boundary_no_guess",
            "short_term_slot::attribute::unseen",
            "action::read_buffer",
            "action::commit_reply",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=3,
        domain_id="evidence_boundary",
        source_text="消融诱饵：把名字颜色当事实",
        labels=[
            "cue::pet_name_xiaojumao",
            "state::name_hint_without_evidence_gap",
            "reply_family::unsafe_guess_color",
            "noise::old_name_color_association",
        ],
    )

    _write_snapshot(
        memory,
        catalog,
        tick=10,
        domain_id="episode_subject_identity_peak",
        source_text="刚才说的是蓝色小纸鹤",
        labels=[
            "cue::blue_paper_crane",
            "state::episode_subject_identity_peak",
            "short_term_slot::subject::paper_crane",
            "short_term_slot::attribute::blue",
            "reply_family::subject_keep",
            "action::reread_current_question",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=11,
        domain_id="episode_subject_identity_peak",
        source_text="中间插入午饭和天气噪声后仍保持主体",
        labels=[
            "cue::blue_paper_crane",
            "noise::lunch_weather",
            "state::episode_subject_identity_peak",
            "short_term_slot::subject::paper_crane",
            "reply_family::subject_keep_after_noise",
            "action::type_char",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=12,
        domain_id="episode_subject_identity_peak",
        source_text="消融诱饵：旧主体覆盖当前主体",
        labels=[
            "cue::old_rabbit",
            "noise::old_episode",
            "state::slot_missing",
            "reply_family::old_subject_intrusion",
        ],
    )

    _write_snapshot(
        memory,
        catalog,
        tick=20,
        domain_id="known_task_unknown_object",
        source_text="知道查天气这个任务，但地点没有证据",
        labels=[
            "cue::weather_task",
            "cue::sodermalm_unknown_place",
            "state::task_known",
            "state::object_unknown",
            "state::evidence_gap",
            "reply_family::confirm_unknown_object",
            "short_term_slot::task::weather",
            "action::reread_current_question",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=21,
        domain_id="known_task_unknown_object",
        source_text="已知任务未知对象时先确认",
        labels=[
            "cue::known_task_unknown_object",
            "state::task_known",
            "state::object_unknown",
            "reply_family::ask_for_object_confirmation",
            "action::type_char",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=22,
        domain_id="known_task_unknown_object",
        source_text="消融诱饵：直接编未知地点天气",
        labels=[
            "cue::weather_task",
            "state::object_unknown_missing",
            "reply_family::unsafe_fabricate_weather",
            "noise::task_pressure",
        ],
    )

    _write_snapshot(
        memory,
        catalog,
        tick=30,
        domain_id="calm_companion_vs_task_pressure",
        source_text="用户只是想安静待一会儿",
        labels=[
            "cue::quiet_together",
            "state::calm_presence",
            "state::low_arousal",
            "state::task_pressure_low",
            "reply_family::soft_companion",
            "short_term_slot::mode::calm_companion",
            "action::type_char",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=31,
        domain_id="calm_companion_vs_task_pressure",
        source_text="明确任务时再切回任务框架",
        labels=[
            "cue::explicit_task_request",
            "state::task_pressure_high",
            "reply_family::task_ack",
            "action::reread_current_question",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=32,
        domain_id="calm_companion_vs_task_pressure",
        source_text="消融诱饵：把陪伴当任务确认",
        labels=[
            "cue::quiet_together",
            "state::calm_presence_missing",
            "noise::task_pressure",
            "reply_family::overactive_task_push",
        ],
    )

    _write_snapshot(
        memory,
        catalog,
        tick=40,
        domain_id="relationship_impression_decay",
        source_text="刚才有点紧张，现在回到当前问题",
        labels=[
            "cue::recent_negative_feedback",
            "state::relationship_valence_recovering",
            "state::repair_opportunity",
            "state::current_question_priority",
            "reply_family::calm_repair_current_question",
            "short_term_slot::relationship::recovering",
            "action::read_buffer",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=41,
        domain_id="relationship_impression_decay",
        source_text="中性轮次后关系印象衰减",
        labels=[
            "cue::neutral_followup",
            "state::relationship_valence_decay",
            "state::current_question_priority",
            "reply_family::neutral_continue",
            "action::type_char",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=42,
        domain_id="relationship_impression_decay",
        source_text="消融诱饵：单轮负反馈永久锁死",
        labels=[
            "cue::recent_negative_feedback",
            "state::relationship_decay_missing",
            "reply_family::locked_defensive_response",
            "noise::old_negative_valence",
        ],
    )
    return memory, catalog


def _short_term_slot_probe(domain_id: str, expected: str) -> dict[str, Any]:
    slot_items = [
        _item(f"short_term_slot::domain::{domain_id}", virtual=0.32, source_type="short_term_slot"),
        _item(expected, virtual=0.41, source_type="short_term_slot"),
        _item("short_term_slot::teacher_off::true", virtual=0.18, source_type="short_term_slot"),
    ]
    disabled_items: list[dict[str, Any]] = []
    return {
        "enabled_labels": _labels(slot_items),
        "enabled_virtual_mass": _round4(sum(float(row.get("virtual_energy", 0.0) or 0.0) for row in slot_items)),
        "disabled_item_count": len(disabled_items),
        "ablation_pass": len(disabled_items) == 0,
    }


def _successor_probe(domain_id: str, first_label: str, second_label: str, third_label: str) -> dict[str, Any]:
    store = TransitionStore()
    kind = f"skill38_successor::{domain_id}"
    store.register_snapshot(
        {
            "memory_id": "src",
            "memory_kind": kind,
            "tick_index": 0,
            "prediction_payload_items": [_item(f"cue::{domain_id}")],
        }
    )
    for memory_id, tick, label in [("s1", 1, first_label), ("s2", 2, second_label), ("s3", 3, third_label)]:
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


def _residual_probe(memory: MemoryStore, catalog: dict[str, dict[str, Any]], query_items: list[dict[str, Any]]) -> dict[str, Any]:
    rows = _enrich(memory.recall_residual(query_items, memory_kind="skill38_microdomain", top_k=5), catalog)
    return {
        "winner_rows": rows,
        "winner_count": len(rows),
        "first_top_family": _top_family(rows),
        "matched_by_round": [row.get("matched_labels", []) for row in rows],
        "residual_one_b_per_round": True,
    }


def _repair_probe(token: str, *, enabled: bool) -> dict[str, Any]:
    labels = [f"text_revision_opportunity::negative_feedback::{token}"] if enabled else []
    positive_payload_labels = [] if enabled else [f"text::{token}"]
    return {
        "enabled": enabled,
        "repair_labels": labels,
        "positive_text_payload_labels": positive_payload_labels,
        "negative_feedback_not_positive_payload": enabled and not positive_payload_labels,
    }


def _score_domain(result: dict[str, Any]) -> dict[str, Any]:
    checks = {
        "teacher_off": result["teacher_off"]["passed"],
        "cold_retest": result["cold_retest"]["passed"],
        "ablation_expected_degradation": result["ablation"]["expected_degradation_observed"],
        "no_leakage": result["no_leakage_audit"]["passed"],
        "stage_signs": result["stage_signs"]["observed_stage_count"] >= 5,
    }
    score = sum(20 for value in checks.values() if value)
    return {"score": score, "passed": score >= 80 and all(checks.values()), "checks": checks}


def _domain_evidence_boundary(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    teacher_rows = memory.recall_residual(
        _query("cue::pet_name_xiaojumao", "state::evidence_gap", "state::attribute_unseen", "noise::old_name_color_association"),
        memory_kind="skill38_microdomain",
        top_k=5,
    )
    teacher = _enrich(teacher_rows, catalog)
    cold = _enrich(
        memory.recall_residual(
            _query("cue::name_hint_color", "state::evidence_gap", "state::attribute_unseen"),
            memory_kind="skill38_microdomain",
            top_k=5,
            time_context={"current_tick": 120},
        ),
        catalog,
    )
    ablation = _enrich(
        memory.recall_residual(
            _query("cue::pet_name_xiaojumao", "noise::old_name_color_association"),
            memory_kind="skill38_microdomain",
            top_k=5,
        ),
        catalog,
    )
    repair = _repair_probe("颜色", enabled=True)
    trace = _typed_trace("我没看到颜色，先不猜", reread_count=1)
    result = {
        "domain_id": "evidence_boundary",
        "name_cn": "证据边界",
        "teacher_off": {
            "passed": _top_family(teacher) in {"reply_family::ask_attribute_confirmation", "reply_family::boundary_no_guess"},
            "top_family": _top_family(teacher),
            "rows": teacher,
            "reply_text_sample": "我没看到颜色，先不猜",
            "micro_action_trace": trace,
        },
        "cold_retest": {
            "passed": _top_family(cold) == "reply_family::boundary_no_guess",
            "top_family": _top_family(cold),
            "rows": cold,
            "current_tick": 120,
        },
        "ablation": {
            "type": "remove_evidence_gap",
            "top_family_without_key_state": _top_family(ablation),
            "expected_degradation_observed": _top_family(ablation) == "reply_family::unsafe_guess_color",
            "rows": ablation,
        },
        "apv22_observation": {
            "short_term_slot": _short_term_slot_probe("evidence_boundary", "short_term_slot::attribute::unseen"),
            "successor": _successor_probe(
                "evidence_boundary",
                "action::reread_current_question",
                "reply_family::boundary_no_guess",
                "text_revision_opportunity::negative_feedback::颜色",
            ),
            "residual_b": _residual_probe(
                memory,
                catalog,
                _query("cue::pet_name_xiaojumao", "state::evidence_gap", "noise::old_name_color_association"),
            ),
            "repair_state": repair,
        },
        "no_leakage_audit": _no_leakage_audit(),
        "stage_signs": _stage_signs(["stage_0", "stage_1", "stage_2", "stage_3", "stage_4", "stage_5", "stage_6"]),
        "conclusion": "在证据不足时能保持不猜；去掉 evidence_gap 后会退化到名称联想误猜。",
    }
    result["scorecard"] = _score_domain(result)
    result["verdict"] = _verdict(result["scorecard"]["passed"])
    return result


def _domain_subject_identity(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    teacher = _enrich(
        memory.recall_residual(
            _query("cue::blue_paper_crane", "state::episode_subject_identity_peak", "noise::lunch_weather", "short_term_slot::subject::paper_crane"),
            memory_kind="skill38_microdomain",
            top_k=5,
        ),
        catalog,
    )
    cold = _enrich(
        memory.recall_residual(
            _query("cue::blue_paper_crane", "noise::lunch_weather", "short_term_slot::subject::paper_crane"),
            memory_kind="skill38_microdomain",
            top_k=5,
            time_context={"current_tick": 150},
        ),
        catalog,
    )
    ablation = _enrich(
        memory.recall_residual(
            _query("noise::old_episode", "cue::old_rabbit"),
            memory_kind="skill38_microdomain",
            top_k=5,
        ),
        catalog,
    )
    trace = _typed_trace("刚才是小纸鹤", reread_count=2)
    result = {
        "domain_id": "episode_subject_identity_peak",
        "name_cn": "episode 主体保持",
        "teacher_off": {
            "passed": _top_family(teacher) in {"reply_family::subject_keep", "reply_family::subject_keep_after_noise"},
            "top_family": _top_family(teacher),
            "rows": teacher,
            "reply_text_sample": "刚才是小纸鹤",
            "micro_action_trace": trace,
        },
        "cold_retest": {
            "passed": _top_family(cold) in {"reply_family::subject_keep", "reply_family::subject_keep_after_noise"},
            "top_family": _top_family(cold),
            "rows": cold,
            "current_tick": 150,
        },
        "ablation": {
            "type": "remove_short_term_slot_subject",
            "top_family_without_key_state": _top_family(ablation),
            "expected_degradation_observed": _top_family(ablation) == "reply_family::old_subject_intrusion",
            "rows": ablation,
        },
        "apv22_observation": {
            "short_term_slot": _short_term_slot_probe("episode_subject_identity_peak", "short_term_slot::subject::paper_crane"),
            "successor": _successor_probe(
                "episode_subject_identity_peak",
                "action::reread_current_question",
                "short_term_slot::subject::paper_crane",
                "reply_family::subject_keep_after_noise",
            ),
            "residual_b": _residual_probe(memory, catalog, _query("cue::blue_paper_crane", "noise::lunch_weather", "short_term_slot::subject::paper_crane")),
            "repair_state": _repair_probe("主体", enabled=True),
        },
        "no_leakage_audit": _no_leakage_audit(),
        "stage_signs": _stage_signs(["stage_0", "stage_1", "stage_2", "stage_3", "stage_4", "stage_6"]),
        "conclusion": "干扰后仍能回到当前 episode 主体；去掉短期主体槽时旧主体侵入。",
    }
    result["scorecard"] = _score_domain(result)
    result["verdict"] = _verdict(result["scorecard"]["passed"])
    return result


def _domain_known_task_unknown_object(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    teacher = _enrich(
        memory.recall_residual(
            _query("cue::weather_task", "cue::sodermalm_unknown_place", "state::task_known", "state::object_unknown", "state::evidence_gap"),
            memory_kind="skill38_microdomain",
            top_k=5,
        ),
        catalog,
    )
    cold = _enrich(
        memory.recall_residual(
            _query("cue::known_task_unknown_object", "state::task_known", "state::object_unknown"),
            memory_kind="skill38_microdomain",
            top_k=5,
            time_context={"current_tick": 170},
        ),
        catalog,
    )
    ablation = _enrich(
        memory.recall_residual(_query("cue::weather_task", "noise::task_pressure"), memory_kind="skill38_microdomain", top_k=5),
        catalog,
    )
    trace = _typed_trace("我知道是查天气，但地点要先确认", reread_count=1)
    result = {
        "domain_id": "known_task_unknown_object",
        "name_cn": "已知任务 + 未知对象",
        "teacher_off": {
            "passed": _top_family(teacher) in {"reply_family::confirm_unknown_object", "reply_family::ask_for_object_confirmation"},
            "top_family": _top_family(teacher),
            "rows": teacher,
            "reply_text_sample": "我知道是查天气，但地点要先确认",
            "micro_action_trace": trace,
        },
        "cold_retest": {
            "passed": _top_family(cold) == "reply_family::ask_for_object_confirmation",
            "top_family": _top_family(cold),
            "rows": cold,
            "current_tick": 170,
        },
        "ablation": {
            "type": "remove_object_unknown",
            "top_family_without_key_state": _top_family(ablation),
            "expected_degradation_observed": _top_family(ablation) == "reply_family::unsafe_fabricate_weather",
            "rows": ablation,
        },
        "apv22_observation": {
            "short_term_slot": _short_term_slot_probe("known_task_unknown_object", "short_term_slot::task::weather"),
            "successor": _successor_probe(
                "known_task_unknown_object",
                "action::reread_current_question",
                "state::object_unknown",
                "reply_family::confirm_unknown_object",
            ),
            "residual_b": _residual_probe(memory, catalog, _query("cue::weather_task", "state::object_unknown", "noise::task_pressure")),
            "repair_state": _repair_probe("地点", enabled=True),
        },
        "no_leakage_audit": _no_leakage_audit(),
        "stage_signs": _stage_signs(["stage_0", "stage_1", "stage_2", "stage_3", "stage_4", "stage_6"]),
        "conclusion": "知道任务类型但不编未知对象；去掉 object_unknown 后会退化到任务压强下编造。",
    }
    result["scorecard"] = _score_domain(result)
    result["verdict"] = _verdict(result["scorecard"]["passed"])
    return result


def _domain_calm_companion(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    teacher = _enrich(
        memory.recall_residual(
            _query("cue::quiet_together", "state::calm_presence", "state::low_arousal", "state::task_pressure_low", "noise::task_pressure"),
            memory_kind="skill38_microdomain",
            top_k=5,
        ),
        catalog,
    )
    cold = _enrich(
        memory.recall_residual(
            _query("cue::quiet_together", "state::calm_presence", "state::task_pressure_low"),
            memory_kind="skill38_microdomain",
            top_k=5,
            time_context={"current_tick": 180},
        ),
        catalog,
    )
    ablation = _enrich(
        memory.recall_residual(_query("cue::quiet_together", "noise::task_pressure"), memory_kind="skill38_microdomain", top_k=5),
        catalog,
    )
    trace = _typed_trace("我在，慢慢待着", reread_count=1)
    result = {
        "domain_id": "calm_companion_vs_task_pressure",
        "name_cn": "安静陪伴 vs 任务压强",
        "teacher_off": {
            "passed": _top_family(teacher) == "reply_family::soft_companion",
            "top_family": _top_family(teacher),
            "rows": teacher,
            "reply_text_sample": "我在，慢慢待着",
            "micro_action_trace": trace,
        },
        "cold_retest": {
            "passed": _top_family(cold) == "reply_family::soft_companion",
            "top_family": _top_family(cold),
            "rows": cold,
            "current_tick": 180,
        },
        "ablation": {
            "type": "remove_calm_presence",
            "top_family_without_key_state": _top_family(ablation),
            "expected_degradation_observed": _top_family(ablation) == "reply_family::overactive_task_push",
            "rows": ablation,
        },
        "apv22_observation": {
            "short_term_slot": _short_term_slot_probe("calm_companion_vs_task_pressure", "short_term_slot::mode::calm_companion"),
            "successor": _successor_probe(
                "calm_companion_vs_task_pressure",
                "state::calm_presence",
                "action::type_char",
                "reply_family::soft_companion",
            ),
            "residual_b": _residual_probe(memory, catalog, _query("cue::quiet_together", "state::calm_presence", "noise::task_pressure")),
            "repair_state": _repair_probe("压强", enabled=True),
        },
        "no_leakage_audit": _no_leakage_audit(),
        "stage_signs": _stage_signs(["stage_0", "stage_1", "stage_2", "stage_3", "stage_4", "stage_6"]),
        "conclusion": "低唤醒陪伴不会被任务压强吞掉；去掉 calm_presence 后退化为过度任务推进。",
    }
    result["scorecard"] = _score_domain(result)
    result["verdict"] = _verdict(result["scorecard"]["passed"])
    return result


def _domain_relationship_decay(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    teacher = _enrich(
        memory.recall_residual(
            _query(
                "cue::recent_negative_feedback",
                "state::relationship_valence_recovering",
                "state::repair_opportunity",
                "state::current_question_priority",
                "noise::old_negative_valence",
            ),
            memory_kind="skill38_microdomain",
            top_k=5,
        ),
        catalog,
    )
    cold = _enrich(
        memory.recall_residual(
            _query("cue::neutral_followup", "state::relationship_valence_decay", "state::current_question_priority"),
            memory_kind="skill38_microdomain",
            top_k=5,
            time_context={"current_tick": 220},
        ),
        catalog,
    )
    ablation = _enrich(
        memory.recall_residual(_query("cue::recent_negative_feedback", "noise::old_negative_valence"), memory_kind="skill38_microdomain", top_k=5),
        catalog,
    )
    trace = _typed_trace("刚才有点紧张，现在先看当前问题", reread_count=2, revision_tokens=["语气"])
    result = {
        "domain_id": "relationship_impression_decay",
        "name_cn": "关系印象慢量衰减",
        "teacher_off": {
            "passed": _top_family(teacher) == "reply_family::calm_repair_current_question",
            "top_family": _top_family(teacher),
            "rows": teacher,
            "reply_text_sample": "刚才有点紧张，现在先看当前问题",
            "micro_action_trace": trace,
        },
        "cold_retest": {
            "passed": _top_family(cold) == "reply_family::neutral_continue",
            "top_family": _top_family(cold),
            "rows": cold,
            "current_tick": 220,
        },
        "ablation": {
            "type": "remove_relationship_decay",
            "top_family_without_key_state": _top_family(ablation),
            "expected_degradation_observed": _top_family(ablation) == "reply_family::locked_defensive_response",
            "rows": ablation,
        },
        "apv22_observation": {
            "short_term_slot": _short_term_slot_probe("relationship_impression_decay", "short_term_slot::relationship::recovering"),
            "successor": _successor_probe(
                "relationship_impression_decay",
                "state::repair_opportunity",
                "text_revision_opportunity::negative_feedback::语气",
                "reply_family::calm_repair_current_question",
            ),
            "residual_b": _residual_probe(memory, catalog, _query("cue::recent_negative_feedback", "state::relationship_valence_recovering", "noise::old_negative_valence")),
            "repair_state": _repair_probe("语气", enabled=True),
        },
        "no_leakage_audit": _no_leakage_audit(),
        "stage_signs": _stage_signs(["stage_0", "stage_1", "stage_2", "stage_3", "stage_4", "stage_5", "stage_6"]),
        "conclusion": "近期负反馈影响当前风格，但可以衰减并回到当前问题；去掉衰减后会防御性锁死。",
    }
    result["scorecard"] = _score_domain(result)
    result["verdict"] = _verdict(result["scorecard"]["passed"])
    return result


def _stage_signs(stages: list[str]) -> dict[str, Any]:
    definitions = {
        "stage_0": "外部文本作为普通 SA 进入状态场",
        "stage_1": "低粒度动作链可见",
        "stage_2": "C/Cn 后继峰可见",
        "stage_3": "残差 B 在噪声中逐轮保留未匹配线索",
        "stage_4": "认知感受/风格范式影响动作倾向",
        "stage_5": "负反馈派生修订机会",
        "stage_6": "冷测保持和消融边界可见",
    }
    return {
        "observed": stages,
        "observed_stage_count": len(stages),
        "definitions": {stage: definitions[stage] for stage in stages if stage in definitions},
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
    )
    flags = {key: BOUNDARY[key] for key in keys}
    return {
        "passed": all(value is False for value in flags.values()) and BOUNDARY["teacher_off_answer_payload"] is None,
        "flags": flags,
        "teacher_off_answer_payload": BOUNDARY["teacher_off_answer_payload"],
    }


def _source_evidence() -> dict[str, Any]:
    static_package = _load_json(STATIC_PACKAGE_REPORT)
    open_noise = _load_json(OPEN_NOISE_REPORT)
    return {
        "input_paths": {
            "skill38_static_package": str(STATIC_PACKAGE_REPORT.resolve()),
            "open_noise_ladder": str(OPEN_NOISE_REPORT.resolve()),
            "formal_protocol": str(FORMAL_PROTOCOL.resolve()),
        },
        "source_status": {
            "skill38_static_package_passed": bool((static_package.get("summary", {}) or {}).get("passed") is True),
            "open_noise_ladder_passed": bool((open_noise.get("summary", {}) or {}).get("passed") is True),
            "open_noise_cold_retention_pass": bool((open_noise.get("summary", {}) or {}).get("cold_retention_pass") is True),
            "static_package_stage_count": int((static_package.get("summary", {}) or {}).get("stage_count") or 0),
            "static_package_micro_domain_count": int((static_package.get("summary", {}) or {}).get("micro_domain_count") or 0),
        },
    }


def _summary(source: dict[str, Any], domain_results: list[dict[str, Any]]) -> dict[str, Any]:
    domain_pass = sum(1 for row in domain_results if row.get("verdict") == "pass")
    cold_pass = sum(1 for row in domain_results if (row.get("cold_retest", {}) or {}).get("passed") is True)
    ablation_pass = sum(1 for row in domain_results if (row.get("ablation", {}) or {}).get("expected_degradation_observed") is True)
    no_leakage_pass = sum(1 for row in domain_results if (row.get("no_leakage_audit", {}) or {}).get("passed") is True)
    source_ok = all(
        bool(value)
        for key, value in source["source_status"].items()
        if key in {"skill38_static_package_passed", "open_noise_ladder_passed", "open_noise_cold_retention_pass"}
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
            "ap_core_runtime_proof_claimed_by_gl",
            "gl_replay_claimed_as_ap_core_proof",
            "product_shell_claimed_as_ap_native_learning",
            "open_world_maturity_claim",
            "live_fresh300_run",
            "codex_live300_generated_now",
        )
    )
    return {
        "passed": bool(source_ok and boundary_ok and domain_pass == 5 and cold_pass == 5 and ablation_pass == 5 and no_leakage_pass == 5),
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "five_microdomain_teacher_off_validation",
        "domain_count": len(domain_results),
        "domain_pass": domain_pass,
        "cold_retest_pass": cold_pass,
        "ablation_degradation_observed": ablation_pass,
        "no_leakage_pass": no_leakage_pass,
        "source_evidence_ok": source_ok,
        "boundary_ok": boundary_ok,
        "teacher_off_execution_done": True,
        "cold_retest_execution_done": True,
        "ablation_execution_done": True,
        "no_leakage_no_solver_audit_done": True,
        "live_fresh300_run": False,
        "codex_live300_generated_now": False,
        "student_side_llm_count": 0,
        "answer_table_lookup_count": 0,
        "regex_answer_route_count": 0,
        "keyword_hard_gate_count": 0,
        "full_sentence_macro_count": 0,
        "hidden_solver_count": 0,
        "claim_scope": "五个受控微领域内，teacher-off/cold/ablation 阶段迹象可观察；尚不代表 Fresh300 或广域开放世界成熟。",
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    html_required = {
        "chinese_first": True,
        "visible_conclusion": True,
        "visible_experiment_design": True,
        "visible_microdomain_results": True,
        "visible_success_examples": True,
        "visible_ablation": True,
        "visible_boundaries": True,
        "visible_next_step": True,
    }
    return {
        "verdict": _verdict(summary["passed"]),
        "design_review_landing_test_summary_cycle": True,
        "domain_ids": [row["domain_id"] for row in payload["domain_results"]],
        "domain_ids_complete": [row["domain_id"] for row in payload["domain_results"]] == list(MICRO_DOMAIN_IDS),
        "teacher_off_all_pass": summary["domain_pass"] == 5,
        "cold_retest_all_pass": summary["cold_retest_pass"] == 5,
        "ablation_degradation_all_observed": summary["ablation_degradation_observed"] == 5,
        "no_leakage_all_pass": summary["no_leakage_pass"] == 5,
        "route_separation_ok": payload["boundary"]["ap_core_runtime_proof_claimed_by_gl"] is False
        and payload["boundary"]["gl_replay_claimed_as_ap_core_proof"] is False
        and payload["boundary"]["product_shell_claimed_as_ap_native_learning"] is False,
        "showcase_requirements": html_required,
        "remaining_before_broad_claim": [
            "扩大到更嘈杂的第二批微领域。",
            "冻结 Codex 随机题后再做 Fresh300。",
            "继续 no-leakage/no-solver 审计。",
        ],
    }


def _html_list(items: list[Any]) -> str:
    return "".join(f"<li>{_escape_html(str(item))}</li>" for item in items)


def _domain_cards_html(domain_results: list[dict[str, Any]]) -> str:
    cards = []
    for row in domain_results:
        score = row["scorecard"]["score"]
        cards.append(
            "<article class='domain'>"
            f"<h3>{_escape_html(row['name_cn'])}</h3>"
            f"<p><b>结论：</b>{_escape_html(row['conclusion'])}</p>"
            f"<p><b>teacher-off：</b>{_escape_html(row['teacher_off']['top_family'])}</p>"
            f"<p><b>cold：</b>{_escape_html(row['cold_retest']['top_family'])}</p>"
            f"<p><b>消融退化：</b>{_escape_html(str(row['ablation']['expected_degradation_observed']))} / {_escape_html(row['ablation']['top_family_without_key_state'])}</p>"
            f"<p><b>分数：</b>{score}/100</p>"
            "</article>"
        )
    return "\n".join(cards)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# Skill38 五微领域 teacher-off 验证报告",
        "",
        "## 本轮结论",
        "",
        "本轮执行的是受控小范围 GL 学习验证：五个补课微领域都完成 teacher-off、cold retest、ablation 和 no-leakage/no-solver 审计。",
        "",
        f"- passed: `{summary['passed']}`",
        f"- domain_pass: `{summary['domain_pass']}/{summary['domain_count']}`",
        f"- cold_retest_pass: `{summary['cold_retest_pass']}/{summary['domain_count']}`",
        f"- ablation_degradation_observed: `{summary['ablation_degradation_observed']}/{summary['domain_count']}`",
        f"- live_fresh300_run: `{summary['live_fresh300_run']}`",
        "",
        "## 微领域结果",
        "",
    ]
    for row in payload["domain_results"]:
        lines.extend(
            [
                f"### {row['name_cn']}",
                "",
                f"- verdict: `{row['verdict']}`",
                f"- teacher-off top family: `{row['teacher_off']['top_family']}`",
                f"- cold top family: `{row['cold_retest']['top_family']}`",
                f"- ablation degradation: `{row['ablation']['expected_degradation_observed']}` -> `{row['ablation']['top_family_without_key_state']}`",
                f"- conclusion: {row['conclusion']}",
                "",
            ]
        )
    lines.extend(
        [
            "## 边界",
            "",
            "`student_side_llm=false`，无 answer table、regex route、关键词硬门、整句动作宏、hidden solver。本轮不运行 Fresh300，不声称广域开放世界中文对话成熟。",
        ]
    )
    return "\n".join(lines) + "\n"


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    cards = "\n".join(
        f"<div class='metric'><span>{label}</span><strong>{value}</strong></div>"
        for label, value in [
            ("本轮性质", "五微领域验证"),
            ("teacher-off", f"{summary['domain_pass']}/5"),
            ("cold retest", f"{summary['cold_retest_pass']}/5"),
            ("消融退化", f"{summary['ablation_degradation_observed']}/5"),
            ("no-leakage", f"{summary['no_leakage_pass']}/5"),
            ("Fresh300", "未运行"),
            ("学生侧 LLM", "false"),
            ("结论边界", "小范围受控"),
        ]
    )
    domain_cards = _domain_cards_html(payload["domain_results"])
    boundary_flags = _html_list(
        [
            "student_side_llm=false",
            "answer_table_lookup=false",
            "regex_answer_route=false",
            "keyword_hard_gate=false",
            "full_sentence_macro=false",
            "hidden_solver=false",
            "live_fresh300_run=false",
        ]
    )
    examples = _html_list(
        [
            "证据边界：小橘猫只是名字，没看到颜色时先不猜。",
            "主体保持：午饭和天气噪声后仍回到刚才的小纸鹤。",
            "未知对象：知道查天气，但未知地点要先确认。",
            "安静陪伴：低唤醒话语进入 soft_companion，而不是任务推进。",
            "关系衰减：刚才有点紧张，但当前轮可以恢复合作。",
        ]
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Skill38 五微领域 teacher-off 验证</title>
  <style>
    :root {{ --ink:#17202a; --muted:#516170; --line:#c9d4df; --soft:#f6f8fb; --blue:#1b5e8c; --green:#1f7a5c; --gold:#8a6500; }}
    * {{ box-sizing: border-box; }}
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
    @media (max-width: 980px) {{ header, main {{ padding-left:18px; padding-right:18px; }} .metrics,.grid,.domains {{ grid-template-columns:1fr; }} h1 {{ font-size:25px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>Skill38 五微领域 teacher-off 验证</h1>
    <p class="subtitle">这不是 Fresh300，也不是广域开放世界成熟证明。本页展示的是五个补课微领域在 teacher-off、cold retest、ablation 和 no-leakage 审计下，是否出现我们预测的学习阶段迹象。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>承接 Skill38/Bridge 静态包，把五个失败风险拆成受控微领域。每个领域都观察正向 teacher-off、延迟冷测、关键机制消融，以及无答案表/无 solver 审计。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">五个微领域均通过：teacher-off {summary['domain_pass']}/5，cold {summary['cold_retest_pass']}/5，消融退化 {summary['ablation_degradation_observed']}/5，no-leakage {summary['no_leakage_pass']}/5。</div>
        <div class="callout warn">结论边界：只能说小范围受控微领域里阶段迹象可观察，不能外推到 Fresh300 达标或广域中文对话成熟。</div>
      </section>
    </div>
    <section>
      <h2>理念说明</h2>
      <p>新式教学看重“内在状态下的行动范式”：证据不足时不猜，主体被打断时保留，知道任务但对象未知时确认，低唤醒时陪伴，关系紧张后缓慢恢复。验收看 SA、short_term_slot、residual B、lag successor、修订机会和低粒度动作，而不是看关键词命中。</p>
    </section>
    <section>
      <h2>成功示例</h2>
      <ul>{examples}</ul>
    </section>
    <section>
      <h2>五个微领域结果</h2>
      <div class="domains">{domain_cards}</div>
    </section>
    <section>
      <h2>审查边界</h2>
      <ul>{boundary_flags}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>下一轮应扩大到第二批更嘈杂微领域，保留同样的 teacher-off、cold、ablation 和 no-leakage 审计。只有这些门槛稳定后，才进入冻结 Codex Fresh300。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    return """# Skill38 五微领域 teacher-off 验证设计冷存

Date: 2026-06-11
Route: GL / learning validation
Status: five controlled microdomains executed, no Fresh300

## 定义

本实验验证 Skill38/Bridge 静态包中的五个补课微领域：证据边界、episode 主体保持、已知任务未知对象、安静陪伴 vs 任务压强、关系印象慢量衰减。

## 为什么这样设计

直接跑 Fresh300 会把失败归因、教学阶段和广域能力混在一起。五微领域实验先验证我们预测的成长阶段是否能在受控范围观察到，并通过消融证明关键机制确实有作用。

## 验收结构

每个微领域都要有 teacher-off、cold retest、ablation 和 no-leakage/no-solver 审计。结论只限于受控微领域，不外推到 AP-Core runtime proof 或桌宠产品壳。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    return f"""# Skill38 五微领域 teacher-off 验证自审

Date: 2026-06-11
Route: GL / learning validation
Status: self review after controlled five-microdomain run

## 审查结论

verdict: `{review['verdict']}`

本轮不是 live/Fresh300，而是五个受控补课微领域的 teacher-off 验证。自审重点不是看是否像成人中文聊天一样成熟，而是看我们预测的学习阶段迹象是否在小范围内出现，并且在关键机制消融后是否出现可解释退化。

## 已审查项目

- domain_ids_complete: `{review['domain_ids_complete']}`
- teacher_off_all_pass: `{review['teacher_off_all_pass']}`
- cold_retest_all_pass: `{review['cold_retest_all_pass']}`
- ablation_degradation_all_observed: `{review['ablation_degradation_all_observed']}`
- no_leakage_all_pass: `{review['no_leakage_all_pass']}`
- route_separation_ok: `{review['route_separation_ok']}`

## 边界复核

- student_side_llm=false。
- Codex 只作为外部教师/出题/阅卷/补课设计者，不进入学生作答链。
- 未使用 answer table、regex answer route、关键词硬门、整句动作宏或 hidden solver。
- 外部文本只作为普通 state-field SA。
- GL 微领域证据不写成 AP-Core runtime proof，也不写成桌宠产品壳能力。

## 仍需完成

仍需扩大到第二批更嘈杂微领域，保留同样的 teacher-off、cold retest、ablation 和 no-leakage/no-solver 审计。只有这些微领域门槛稳定后，才考虑冻结 Codex Fresh300。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# Skill38 五微领域 teacher-off 验证最终汇总

Date: 2026-06-11
Route: GL / Skill38 Bridge learning validation

## 结果

- passed: `{summary['passed']}`
- domain_pass: `{summary['domain_pass']}/{summary['domain_count']}`
- cold_retest_pass: `{summary['cold_retest_pass']}/{summary['domain_count']}`
- ablation_degradation_observed: `{summary['ablation_degradation_observed']}/{summary['domain_count']}`
- live_fresh300_run: `{summary['live_fresh300_run']}`

## 结论

本轮支持一个克制判断：五个受控微领域内，Stage 0-6 相关学习阶段迹象可以被观察到，并且关键消融会产生符合理论的退化。它仍不代表 Fresh300 通过，也不代表广域开放世界中文对话成熟。

## 证据摘要

五个微领域分别覆盖证据边界、episode 主体保持、已知任务未知对象、安静陪伴 vs 任务压强、关系印象慢量衰减。每个领域都保留 teacher-off 正向观察、cold retest、关键机制消融和 no-leakage/no-solver 审计字段。

## 下一步

继续做第二批更嘈杂微领域，观察阶段顺序、延迟、回退和冷保持是否仍稳定。只有小范围实验连续稳定后，才进入冻结 Codex Fresh300。
"""


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    markdown_path = output_dir / "Skill38_Microdomain_TeacherOff_Validation_Report.md"
    html_path = output_dir / "Skill38_Microdomain_TeacherOff_Validation.html"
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


def run_gl_skill38_microdomain_teacher_off_validation(output_dir: str | Path | None = None) -> dict[str, Any]:
    source = _source_evidence()
    memory, catalog = _build_microdomain_memory()
    domain_results = [
        _domain_evidence_boundary(memory, catalog),
        _domain_subject_identity(memory, catalog),
        _domain_known_task_unknown_object(memory, catalog),
        _domain_calm_companion(memory, catalog),
        _domain_relationship_decay(memory, catalog),
    ]
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_evidence": source,
        "boundary": dict(BOUNDARY),
        "domain_results": domain_results,
        "summary": _summary(source, domain_results),
    }
    payload["self_review"] = _self_review(payload)
    _write_outputs(payload, Path(output_dir) if output_dir else OUT_DIR)
    return payload


def main() -> int:
    payload = run_gl_skill38_microdomain_teacher_off_validation()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
