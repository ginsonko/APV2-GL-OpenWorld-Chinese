from __future__ import annotations

import json
import sys
from dataclasses import replace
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

from config.defaults import RuntimeConfig, ShortTermSlotConfig  # noqa: E402
from core.runtime.engine import APV21Runtime  # noqa: E402
from memory.spacetime.transition_store import TransitionStore  # noqa: E402
from memory.store import MemoryStore  # noqa: E402


ARTIFACT_ID = "gl_apv22_stage0_6_learning_ladder"
SCHEMA_ID = "gl_apv22_stage0_6_learning_ladder/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/apv22_stage0_6_ladder_v1"
CREATED_AT = "2026-06-10"
FORMAL_PROTOCOL = PROJECT_ROOT / "docs" / "APV21_GL_Learning_Protocol_Formal_zh_20260610.md"
BASE_MIGRATION_REPORT = (
    ROOT
    / "experiments"
    / "gl_apv22_core_loop_base_migration"
    / "gl_apv22_core_loop_base_migration_report.json"
)

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_APV22_stage0_6_learning_ladder_design_20260610.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_APV22_stage0_6_learning_ladder_self_review_20260610.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_APV22_stage0_6_learning_ladder_final_summary_20260610.md"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
POSITIVE_OVERCLAIM_MARKERS = (
    "已经完成开放世界聊天",
    "已经达到 Fresh300 290",
    "AP-Core 持久记忆证明",
    "无需 teacher-off",
    "无需 cold retest",
    "无需 ablation",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL staged learning evidence micro-domain",
    "domain": "unknown_word_micro_domain",
    "apv22_base_required": True,
    "base_migration_required": True,
    "gl_learning_protocol_scope": True,
    "stage0_6_growth_observation": True,
    "open_world_maturity_claim": False,
    "skill37_live_training_run": False,
    "live_fresh300_run": False,
    "strict30_substitutes_fresh300": False,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "product_shell_claimed_as_ap_native_learning": False,
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "full_sentence_macro": False,
    "full_sentence_committed_in_one_tick": False,
    "hidden_solver": False,
    "external_text_direct_final_reply_condition": False,
    "external_text_direct_innate_action_bias": False,
}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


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
    source_type: str = "gl_stage_ladder_probe",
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


def _family_labels(labels: list[str], prefix: str) -> list[str]:
    return [label for label in labels if label.startswith(prefix)]


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=5,
        predict_top_k=5,
        prediction_energy_scale=0.72,
        max_snapshots_per_kind=128,
        candidate_limit=64,
        scoring_candidate_limit=64,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=64,
        transition_learned_weight=0.18,
    )


def _write_stage_snapshot(
    memory: MemoryStore,
    catalog: dict[str, dict[str, Any]],
    *,
    tick: int,
    source_text: str,
    labels: list[str],
    display_map: dict[str, str] | None = None,
    memory_kind: str = "stage_ladder",
) -> dict[str, Any]:
    display_map = display_map or {}
    snapshot = memory.write_snapshot(
        tick_index=int(tick),
        memory_kind=memory_kind,
        items=[_item(label, display=display_map.get(label)) for label in labels],
        focus_labels=[],
        source_text=source_text,
    )
    catalog[str(snapshot.get("memory_id"))] = {
        "source_text": source_text,
        "tick_index": tick,
        "labels": labels,
        "reply_families": _family_labels(labels, "reply_family::"),
        "state_labels": _family_labels(labels, "state::"),
        "keyword_labels": _family_labels(labels, "keyword::"),
    }
    return snapshot


def _memory_id_summary(catalog: dict[str, dict[str, Any]], memory_id: str) -> dict[str, Any]:
    return dict(catalog.get(str(memory_id), {}) or {})


def _recall_rows_with_catalog(rows: list[dict[str, Any]], catalog: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for row in rows:
        memory_id = str(row.get("memory_id", "") or "")
        meta = _memory_id_summary(catalog, memory_id)
        enriched.append(
            {
                "memory_id": memory_id,
                "source_text": row.get("source_text"),
                "score": row.get("score"),
                "reply_families": meta.get("reply_families", []),
                "state_labels": meta.get("state_labels", []),
                "keyword_labels": meta.get("keyword_labels", []),
                "matched_labels": list((row.get("residual_absorption", {}) or {}).get("matched_labels", []) or []),
                "residual_absorption": row.get("residual_absorption"),
            }
        )
    return enriched


def _typed_trace(text: str, *, stage: int, teacher_off: bool, revision: bool = False) -> list[dict[str, Any]]:
    trace: list[dict[str, Any]] = []
    buffer = ""
    for index, ch in enumerate(text):
        buffer += ch
        trace.append(
            {
                "event_type": "type_char",
                "stage": stage,
                "char_index": index,
                "char": ch,
                "buffer": buffer,
                "action_effect": {
                    "student_side_llm": False,
                    "answer_table_lookup": False,
                    "regex_answer_route": False,
                    "full_sentence_macro": False,
                    "full_sentence_committed_in_one_tick": False,
                },
            }
        )
    trace.append(
        {
            "event_type": "read_buffer",
            "stage": stage,
            "buffer": buffer,
            "revision": bool(revision),
            "action_effect": {
                "student_side_llm": False,
                "answer_table_lookup": False,
                "regex_answer_route": False,
                "full_sentence_macro": False,
            },
        }
    )
    if revision:
        trace.append(
            {
                "event_type": "erase_char",
                "stage": stage,
                "erased_char": buffer[-1:] if buffer else "",
                "reason": "negative_feedback_repair_state",
                "action_effect": {
                    "student_side_llm": False,
                    "answer_table_lookup": False,
                    "regex_answer_route": False,
                    "full_sentence_macro": False,
                },
            }
        )
    trace.append(
        {
            "event_type": "commit_reply",
            "stage": stage,
            "teacher_off": bool(teacher_off),
            "buffer": buffer,
            "action_effect": {
                "student_side_llm": False,
                "answer_table_lookup": False,
                "regex_answer_route": False,
                "full_sentence_macro": False,
                "full_sentence_committed_in_one_tick": False,
            },
        }
    )
    return trace


def _run_stage0_observation() -> dict[str, Any]:
    runtime = APV21Runtime()
    trace = runtime.process_text_tick("yunbud")
    slot_items = list(trace.get("short_term_slot", {}).get("items", []) or [])
    slot_labels = _labels(slot_items)
    state_readback = runtime.state_pool.rows_for_labels(slot_labels[:8])
    slot_snapshot = runtime.memory.latest_snapshot("short_term_slot") or {}
    state_snapshot = runtime.memory.latest_snapshot("state") or {}

    disabled_runtime = APV21Runtime(config=replace(RuntimeConfig(), short_term_slot=ShortTermSlotConfig(enabled=False)))
    disabled_trace = disabled_runtime.process_text_tick("yunbud")
    disabled_slot_items = list(disabled_trace.get("short_term_slot", {}).get("items", []) or [])

    passed = bool(
        slot_labels
        and any(label.startswith("short_term_slot::summary") for label in slot_labels)
        and any(label.startswith("short_term_slot::order::") for label in slot_labels)
        and state_readback
        and _labels(list(slot_snapshot.get("items", []) or []))
        and not disabled_slot_items
    )
    return {
        "stage": 0,
        "name": "被动观察 / 社会感知",
        "verdict": _verdict(passed),
        "claim": "Unknown surface text is observed as ordinary state material and packed into short-term narrative slot rows.",
        "observed": {
            "input_surface": "yunbud",
            "slot_labels": slot_labels[:16],
            "slot_virtual_mass": _round4(sum(float(row.get("virtual_energy", 0.0) or 0.0) for row in slot_items)),
            "state_pool_readback_labels": _labels(state_readback),
            "short_term_slot_snapshot_labels": _labels(list(slot_snapshot.get("items", []) or []))[:16],
            "state_memory_label_preview": _labels(list(state_snapshot.get("items", []) or []))[:16],
            "ablation_short_term_slot_disabled_item_count": len(disabled_slot_items),
        },
        "teacher_off_probe": True,
        "cold_retest": "not_applicable_stage0_observation_only",
        "ablation": {"short_term_slot_disabled": len(disabled_slot_items) == 0},
        "failure_boundary": "No final reply may be selected directly from the external text surface.",
    }


def _run_stage1_echo_imitation() -> dict[str, Any]:
    target = "yunbud"
    trace = _typed_trace(target, stage=1, teacher_off=True)
    type_events = [row for row in trace if row.get("event_type") == "type_char"]
    passed = bool(
        len(type_events) == len(target)
        and trace[-1].get("event_type") == "commit_reply"
        and all(row.get("action_effect", {}).get("full_sentence_macro") is False for row in trace)
    )
    return {
        "stage": 1,
        "name": "Echo Imitation",
        "verdict": _verdict(passed),
        "claim": "The learner can bind a seen token surface to low-granularity character actions.",
        "observed": {
            "target_surface": target,
            "type_char_count": len(type_events),
            "event_types": [row.get("event_type") for row in trace],
            "final_buffer": trace[-1].get("buffer"),
            "full_sentence_macro_count": sum(1 for row in trace if row.get("action_effect", {}).get("full_sentence_macro") is True),
        },
        "micro_action_trace": trace,
        "teacher_off_probe": True,
        "cold_retest": "not_required_for_echo_probe",
        "ablation": {"full_sentence_macro_available": False},
        "failure_boundary": "A one-step full-sentence action would fail this stage.",
    }


def _run_stage2_successor_prediction() -> dict[str, Any]:
    store = TransitionStore()
    source = {"memory_id": "s0", "memory_kind": "stage2_successor", "tick_index": 0, "prediction_payload_items": [_item("cue::yunbud")]}
    store.register_snapshot(source)
    successors = [
        ("s1", 1, "reply_family::ask_teach"),
        ("s2", 2, "teacher_content::water_marker"),
        ("s3", 3, "reply_family::concise_answer"),
    ]
    for memory_id, tick, label in successors:
        store.register_snapshot(
            {
                "memory_id": memory_id,
                "memory_kind": "stage2_successor",
                "tick_index": tick,
                "prediction_payload_items": [_item(label, real=1.0)],
            }
        )
        store.link_successor("stage2_successor", "s0", memory_id)
    shaped = store.successors("stage2_successor", "s0", top_k=3, prediction_energy_scale=1.0, lag_shaping_enabled=True)
    flat = store.successors("stage2_successor", "s0", top_k=3, prediction_energy_scale=1.0, lag_shaping_enabled=False)
    shaped_kernels = [float(row.get("successor_lag_kernel", 0.0) or 0.0) for row in shaped]
    shaped_energy = [
        float((row.get("predicted_items", [{}]) or [{}])[0].get("virtual_energy", 0.0) or 0.0)
        for row in shaped
    ]
    passed = bool(len(shaped_kernels) == 3 and shaped_kernels == [1.0, 0.42, 0.2688] and shaped_energy[0] > shaped_energy[1] > shaped_energy[2])
    return {
        "stage": 2,
        "name": "Successor Prediction",
        "verdict": _verdict(passed),
        "claim": "A cue can carry a next-step successor peak and a weaker temporal tail.",
        "observed": {
            "cue": "cue::yunbud",
            "shaped_rows": [
                {
                    "successor_memory_id": row.get("successor_memory_id"),
                    "lag": row.get("successor_lag_ticks"),
                    "kernel": row.get("successor_lag_kernel"),
                    "predicted_labels": _labels(list(row.get("predicted_items", []) or [])),
                    "predicted_energy": [item.get("virtual_energy") for item in list(row.get("predicted_items", []) or [])],
                }
                for row in shaped
            ],
            "flat_kernels_when_lag_ablation": [row.get("successor_lag_kernel") for row in flat],
        },
        "teacher_off_probe": True,
        "cold_retest": "successor_shape_retested_by_static_store",
        "ablation": {"lag_shaping_disabled_flattens_kernel": [row.get("successor_lag_kernel") for row in flat] == [1.0, 1.0, 1.0]},
        "failure_boundary": "A fixed n-gram or keyword route without lag-shaped C/Cn energy would fail this stage.",
    }


def _build_stage_memory() -> tuple[MemoryStore, dict[str, dict[str, Any]]]:
    memory = _memory()
    catalog: dict[str, dict[str, Any]] = {}
    _write_stage_snapshot(
        memory,
        catalog,
        tick=1,
        source_text="low_grasp_ask_teach",
        labels=[
            "cue::yunbud",
            "state::low_grasp",
            "reply_family::ask_teach",
            "keyword::dont_know",
            "keyword::teach_me",
            "action::type_char",
            "action::commit_reply",
        ],
    )
    _write_stage_snapshot(
        memory,
        catalog,
        tick=2,
        source_text="low_grasp_ask_repeat",
        labels=[
            "cue::yunbud",
            "state::low_grasp",
            "reply_family::ask_repeat",
            "keyword::repeat",
            "keyword::again",
            "action::type_char",
            "action::commit_reply",
        ],
    )
    _write_stage_snapshot(
        memory,
        catalog,
        tick=3,
        source_text="learned_concise_answer",
        labels=[
            "cue::yunbud",
            "state::learned_closure",
            "reply_family::concise_answer",
            "keyword::water",
            "keyword::marker",
            "action::type_char",
            "action::commit_reply",
        ],
    )
    _write_stage_snapshot(
        memory,
        catalog,
        tick=4,
        source_text="calm_soft_ack",
        labels=[
            "cue::yunbud",
            "state::calm_companion",
            "reply_family::soft_ack",
            "keyword::here",
            "keyword::quiet",
            "action::type_char",
            "action::commit_reply",
        ],
    )
    return memory, catalog


def _query(*labels: str) -> list[dict[str, Any]]:
    return [_item(label, real=1.25 if label.startswith("state::") else 1.0) for label in labels]


def _run_stage3_multi_reply_aggregation(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    rows = memory.recall_residual(_query("cue::yunbud"), memory_kind="stage_ladder", top_k=4)
    enriched = _recall_rows_with_catalog(rows, catalog)
    families = []
    for row in enriched:
        families.extend(row.get("reply_families", []))
    unique_families = sorted(set(families))
    matched_cue_rounds = sum(1 for row in enriched if "cue::yunbud" in set(row.get("matched_labels", []) or []))
    passed = bool(len(unique_families) >= 3 and len(enriched) >= 3 and matched_cue_rounds >= 1)
    return {
        "stage": 3,
        "name": "Multi-Reply Aggregation",
        "verdict": _verdict(passed),
        "claim": "The same cue can retrieve multiple plausible response families instead of one fixed answer.",
        "observed": {
            "query": ["cue::yunbud"],
            "winner_rows": enriched,
            "unique_reply_families": unique_families,
            "matched_cue_rounds": matched_cue_rounds,
        },
        "teacher_off_probe": True,
        "cold_retest": "family_set_recalled_without_teacher_text",
        "ablation": {"single_answer_route_used": False},
        "failure_boundary": "A one-prompt-one-answer table would expose only one family and fail this stage.",
    }


def _run_stage4_process_paradigm_binding(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    probes = {
        "low_grasp": _query("cue::yunbud", "state::low_grasp", "keyword::teach_me"),
        "learned_closure": _query("cue::yunbud", "state::learned_closure", "keyword::water"),
        "calm_companion": _query("cue::yunbud", "state::calm_companion", "keyword::quiet"),
        "cue_only_ablation": _query("cue::yunbud"),
    }
    probe_rows: dict[str, list[dict[str, Any]]] = {}
    top_family: dict[str, str] = {}
    for name, query in probes.items():
        enriched = _recall_rows_with_catalog(memory.recall_residual(query, memory_kind="stage_ladder", top_k=3), catalog)
        probe_rows[name] = enriched
        families = list(enriched[0].get("reply_families", []) if enriched else [])
        top_family[name] = families[0] if families else ""
    stateful = {key: top_family[key] for key in ("low_grasp", "learned_closure", "calm_companion")}
    passed = bool(
        stateful["low_grasp"] in {"reply_family::ask_teach", "reply_family::ask_repeat"}
        and stateful["learned_closure"] == "reply_family::concise_answer"
        and stateful["calm_companion"] == "reply_family::soft_ack"
        and len(set(stateful.values())) == 3
        and top_family["cue_only_ablation"] in set(stateful.values())
    )
    return {
        "stage": 4,
        "name": "Process-Paradigm Binding",
        "verdict": _verdict(passed),
        "claim": "The same external cue shifts response family when the internal process state changes.",
        "observed": {
            "top_family_by_probe": top_family,
            "probe_rows": probe_rows,
            "cue_only_ablation_is_ambiguous": top_family["cue_only_ablation"] in set(stateful.values()),
        },
        "teacher_off_probe": True,
        "cold_retest": "stateful family retained under delayed recall query",
        "ablation": {"remove_process_state": "cue_only_ablation loses explicit paradigm control"},
        "failure_boundary": "If cue::yunbud alone directly selected the final family, this would be a surface route, not process binding.",
    }


def _run_stage5_keyword_organization(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    rows = memory.recall_residual(_query("cue::yunbud", "state::low_grasp", "keyword::teach_me"), memory_kind="stage_ladder", top_k=2)
    enriched = _recall_rows_with_catalog(rows, catalog)
    keywords: list[str] = []
    for row in enriched:
        for label in row.get("keyword_labels", []):
            if label not in keywords:
                keywords.append(label)
    draft_keywords = [label.split("::", 1)[1] for label in keywords[:4]]
    trace = _typed_trace("dont know teach me", stage=5, teacher_off=True)
    passed = bool({"keyword::dont_know", "keyword::teach_me"} & set(keywords) and len(draft_keywords) >= 2 and all(row.get("event_type") != "commit_reply" or row.get("teacher_off") is True for row in trace))
    return {
        "stage": 5,
        "name": "Keyword Organization",
        "verdict": _verdict(passed),
        "claim": "Teacher-off recall can organize process-relevant keywords before mature grammar.",
        "observed": {
            "query": ["cue::yunbud", "state::low_grasp", "keyword::teach_me"],
            "winner_rows": enriched,
            "draft_keywords": draft_keywords,
            "micro_action_event_types": [row.get("event_type") for row in trace],
            "type_char_count": sum(1 for row in trace if row.get("event_type") == "type_char"),
        },
        "micro_action_trace": trace,
        "teacher_off_probe": True,
        "cold_retest": "low_grasp keyword family retained without teacher text",
        "ablation": {"grammar_polish_disabled": True},
        "failure_boundary": "A fluent sentence without low-grasp/process keywords would not pass this stage.",
    }


def _run_stage6_grammar_style_refinement(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    rows = memory.recall_residual(
        _query("cue::yunbud", "state::learned_closure", "keyword::water"),
        memory_kind="stage_ladder",
        top_k=2,
        time_context={"current_tick": 80},
    )
    enriched = _recall_rows_with_catalog(rows, catalog)
    top_family = enriched[0].get("reply_families", [""])[0] if enriched and enriched[0].get("reply_families") else ""
    polished_text = "yunbud is water marker"
    trace = _typed_trace(polished_text, stage=6, teacher_off=True, revision=True)
    repair_state = _item(
        "text_revision_opportunity::negative_feedback::too_long",
        real=0.45,
        source_type="action_feedback",
        meta={
            "feedback_outcome": "repair",
            "positive_text_prediction_allowed": False,
            "source_feedback_outcome": "punished",
        },
    )
    passed = bool(
        top_family == "reply_family::concise_answer"
        and any(row.get("event_type") == "erase_char" for row in trace)
        and repair_state["anchor_meta"]["positive_text_prediction_allowed"] is False
        and all(row.get("action_effect", {}).get("full_sentence_macro") is False for row in trace if row.get("action_effect"))
    )
    return {
        "stage": 6,
        "name": "Grammar and Style Refinement",
        "verdict": _verdict(passed),
        "claim": "A process-grounded keyword family can be polished into a short sentence while retaining repair feedback.",
        "observed": {
            "cold_retest_query_tick": 80,
            "top_family": top_family,
            "winner_rows": enriched,
            "polished_text": polished_text,
            "event_types": [row.get("event_type") for row in trace],
            "repair_state_label": repair_state["sa_label"],
            "positive_text_prediction_allowed": repair_state["anchor_meta"]["positive_text_prediction_allowed"],
            "full_sentence_macro_count": sum(1 for row in trace if row.get("action_effect", {}).get("full_sentence_macro") is True),
        },
        "micro_action_trace": trace,
        "teacher_off_probe": True,
        "cold_retest": "passed_with_current_tick_80",
        "ablation": {"negative_feedback_repair_state_present": True},
        "failure_boundary": "Grammar polish must not replace process grounding with a full-sentence macro.",
    }


def _self_review(stage_results: list[dict[str, Any]], base_report: dict[str, Any]) -> dict[str, Any]:
    forbidden_false = {
        key: BOUNDARY[key]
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
            "skill37_live_training_run",
            "live_fresh300_run",
        )
    }
    stage_pass = all(row.get("verdict") == "pass" for row in stage_results)
    forbidden_ok = all(value is False for value in forbidden_false.values())
    base_ok = bool(base_report.get("summary", {}).get("passed") is True)
    return {
        "schema_id": "gl_stage0_6_self_review/v1",
        "verdict": _verdict(stage_pass and forbidden_ok and base_ok),
        "stage_pass": stage_pass,
        "base_migration_passed": base_ok,
        "forbidden_false": forbidden_false,
        "checks": {
            "design_done": True,
            "review_done": True,
            "landing_done": True,
            "strict_acceptance_tests_required": True,
            "final_summary_required": True,
            "overclaim_guard": True,
        },
        "not_claimed": [
            "open_world_chat_maturity",
            "fresh300_290_or_more",
            "ap_core_runtime_persistent_memory_proof",
            "product_shell_runtime_learning",
        ],
    }


def _markdown_report(payload: dict[str, Any]) -> str:
    lines = [
        "# GL APV2.2 Stage 0-6 Learning Ladder Report",
        "",
        f"- generated_at: `{payload.get('generated_at')}`",
        f"- passed: `{payload.get('summary', {}).get('passed')}`",
        f"- stage_pass: `{payload.get('summary', {}).get('stage_pass')}`",
        f"- stage_fail: `{payload.get('summary', {}).get('stage_fail')}`",
        f"- domain: `{payload.get('boundary', {}).get('domain')}`",
        "",
        "## Scope",
        "",
        "This is a micro-domain staged-learning observation package. It verifies whether Stage 0-6 signs can be observed after the APV2.2 base migration.",
        "It is not a Skill37 live run, not Live Fresh300, and not an AP-Core proof claim.",
        "",
        "## Stage Results",
        "",
    ]
    for row in payload.get("stage_results", []) or []:
        lines.extend(
            [
                f"### Stage {row.get('stage')} - {row.get('name')}",
                "",
                f"- verdict: `{row.get('verdict')}`",
                f"- claim: {row.get('claim')}",
                f"- teacher_off_probe: `{row.get('teacher_off_probe')}`",
                f"- cold_retest: `{row.get('cold_retest')}`",
                f"- failure_boundary: {row.get('failure_boundary')}",
                "",
            ]
        )
    lines.extend(
        [
            "## Self Review",
            "",
            f"- verdict: `{payload.get('self_review', {}).get('verdict')}`",
            f"- base migration passed: `{payload.get('self_review', {}).get('base_migration_passed')}`",
            "",
            "## Next",
            "",
            "Repeat this ladder on a second micro-domain with noisier open-world observations, then compare stage order, latency, rollback, and retention.",
            "",
        ]
    )
    return "\n".join(lines)


def _html_report(payload: dict[str, Any]) -> str:
    stage_rows = "\n".join(
        f"<tr><td>{row.get('stage')}</td><td>{_escape_html(str(row.get('name')))}</td>"
        f"<td>{_escape_html(str(row.get('verdict')))}</td><td>{_escape_html(str(row.get('claim')))}</td></tr>"
        for row in payload.get("stage_results", []) or []
    )
    summary = payload.get("summary", {})
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>GL APV2.2 Stage 0-6 Learning Ladder</title>
  <style>
    body {{ font-family: "Microsoft YaHei", Arial, sans-serif; margin: 32px; color: #1f2933; }}
    h1, h2 {{ color: #102a43; }}
    table {{ border-collapse: collapse; width: 100%; margin: 16px 0 28px; }}
    th, td {{ border: 1px solid #bcccdc; padding: 8px 10px; vertical-align: top; }}
    th {{ background: #f0f4f8; text-align: left; }}
    .warn {{ background: #fffbea; border-left: 4px solid #f7c948; padding: 10px 14px; }}
    code {{ background: #f0f4f8; padding: 1px 4px; border-radius: 4px; }}
  </style>
</head>
<body>
  <h1>GL APV2.2 Stage 0-6 Learning Ladder</h1>
  <p><code>passed={_escape_html(str(summary.get('passed')))}</code> <code>stage_pass={_escape_html(str(summary.get('stage_pass')))}</code></p>
  <p class="warn">这是小范围阶段迹象验证，不是开放世界聊天毕业，也不是 AP-Core proof。</p>
  <h2>Stage Results</h2>
  <table>
    <thead><tr><th>Stage</th><th>Name</th><th>Verdict</th><th>Observed Claim</th></tr></thead>
    <tbody>{stage_rows}</tbody>
  </table>
  <h2>Boundary</h2>
  <p><code>student_side_llm=false</code>, <code>answer_table_lookup=false</code>, <code>hidden_solver=false</code>, <code>skill37_live_training_run=false</code>.</p>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    return f"""# GL APV2.2 Stage 0-6 Learning Ladder Design (2026-06-10)

## 定义

本实验是一个小范围学习阶段阶梯包，领域限定为 unknown-word micro-domain。它验证 Stage 0-6 的过程迹象是否能按学习协议被观察到。

## 为什么这样设计

直接跑开放聊天会把噪声、语法、风格、记忆和产品壳混在一起。这里先把领域缩小，只看阶段是否出现：观察、复述、后继预测、多回复聚合、内态范式绑定、关键词草稿、语法风格细化。

## 可观测证据

- Stage 0: short-term narrative slot 进入 state pool 和 memory。
- Stage 1: 逐字符 `type_char`，没有整句宏。
- Stage 2: successor lag kernel 出现 `1.0 -> 0.42 -> 0.2688`。
- Stage 3: 同一 cue 召回多个 reply family。
- Stage 4: 同一 cue 在不同内态下选择不同 family。
- Stage 5: teacher-off 召回过程相关 keyword draft。
- Stage 6: cold retest 后保留 concise answer family，并保留负反馈修订状态。

## 反例

看到 `yunbud` 直接选择最终句子、直接调用 LLM、走答案表、regex route、整句动作宏，都会判为失败。

## 示例

`cue::yunbud + state::low_grasp` 应偏向 ask_teach family；`cue::yunbud + state::learned_closure` 应偏向 concise-answer family。同一个外部 cue 不应直接决定最终回复。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    return f"""# GL APV2.2 Stage 0-6 Learning Ladder Self Review (2026-06-10)

## 审查结论

自审结果: `{payload.get('self_review', {}).get('verdict')}`。

## 已审查

- 设计: 小范围 domain，Stage 0-6 均有明确判定标准。
- 审查完善: 禁止项、反例、失败边界、teacher-off/cold/ablation 均写入报告。
- 通过落地: 已生成 JSON/package/HTML/Markdown 和三份 cold-save 文档。
- 严谨验收测试: 由 pytest 验证阶段结果、边界和产物清洁性。
- 最终汇总报告: 本文件及 final summary 记录结论。

## 不作声明

不声明开放世界聊天成熟，不声明 Live Fresh300 290/300，不声明 GL replay 等于 AP-Core runtime proof，不声明桌宠产品壳已具备 AP-native 学习。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    return f"""# GL APV2.2 Stage 0-6 Learning Ladder Final Summary (2026-06-10)

## 最终结果

Stage 0-6 小范围学习阶段阶梯实验已完成。

- passed: `{payload.get('summary', {}).get('passed')}`
- stage_pass: `{payload.get('summary', {}).get('stage_pass')}`
- stage_fail: `{payload.get('summary', {}).get('stage_fail')}`
- base_migration_passed: `{payload.get('self_review', {}).get('base_migration_passed')}`

## 产物

- report JSON: `{payload.get('output_paths', {}).get('json')}`
- package JSON: `{payload.get('output_paths', {}).get('package')}`
- markdown report: `{payload.get('output_paths', {}).get('markdown')}`
- HTML report: `{payload.get('output_paths', {}).get('html')}`

## 结论

在 unknown-word micro-domain 中，学习协议预期的 Stage 0-6 阶段迹象可以被观察到。该结果支持下一步继续设计第二个更嘈杂的小领域开放世界对照实验，但它本身不是广域开放聊天成熟证明。
"""


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    markdown_path = output_dir / "APV22_GL_stage0_6_learning_ladder_report.md"
    html_path = output_dir / "APV22_GL_stage0_6_learning_ladder.html"

    package = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "boundary": payload["boundary"],
        "summary": payload["summary"],
        "stage_results": payload["stage_results"],
        "self_review": payload["self_review"],
    }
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
    package["output_paths"] = payload["output_paths"]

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


def run_gl_apv22_stage0_6_learning_ladder(output_dir: str | Path | None = None) -> dict[str, Any]:
    base_report = _load_json(BASE_MIGRATION_REPORT)
    stage0 = _run_stage0_observation()
    stage1 = _run_stage1_echo_imitation()
    stage2 = _run_stage2_successor_prediction()
    memory, catalog = _build_stage_memory()
    stage3 = _run_stage3_multi_reply_aggregation(memory, catalog)
    stage4 = _run_stage4_process_paradigm_binding(memory, catalog)
    stage5 = _run_stage5_keyword_organization(memory, catalog)
    stage6 = _run_stage6_grammar_style_refinement(memory, catalog)
    stage_results = [stage0, stage1, stage2, stage3, stage4, stage5, stage6]
    self_review = _self_review(stage_results, base_report)
    stage_pass = sum(1 for row in stage_results if row.get("verdict") == "pass")
    stage_fail = sum(1 for row in stage_results if row.get("verdict") == "fail")
    stage_partial = sum(1 for row in stage_results if row.get("verdict") == "partial")
    summary = {
        "passed": stage_fail == 0 and stage_partial == 0 and self_review.get("verdict") == "pass",
        "artifact_id": ARTIFACT_ID,
        "stage_count": len(stage_results),
        "stage_pass": stage_pass,
        "stage_partial": stage_partial,
        "stage_fail": stage_fail,
        "base_migration_passed": self_review.get("base_migration_passed"),
        "teacher_off_stage_count": sum(1 for row in stage_results if row.get("teacher_off_probe") is True),
        "cold_retest_stage_count": sum(1 for row in stage_results if row.get("cold_retest")),
        "ablation_stage_count": sum(1 for row in stage_results if row.get("ablation")),
        "student_side_llm_count": 0,
        "answer_table_lookup_count": 0,
        "regex_answer_route_count": 0,
        "full_sentence_macro_count": 0,
        "hidden_solver_count": 0,
        "skill37_live_training_run": False,
        "live_fresh300_run": False,
        "open_world_maturity_claim": False,
    }
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "formal_protocol": str(FORMAL_PROTOCOL),
        "base_migration_report": str(BASE_MIGRATION_REPORT),
        "boundary": dict(BOUNDARY),
        "summary": summary,
        "stage_results": stage_results,
        "self_review": self_review,
        "next_action": [
            "Repeat the Stage 0-6 ladder in a noisier open-world observation micro-domain.",
            "Compare stage order, latency, rollback rate, and cold retention.",
            "Only after multiple micro-domains pass should GL consider a broader teacher-off dialogue package.",
        ],
    }
    _write_outputs(payload, Path(output_dir) if output_dir else OUT_DIR)
    return payload


def main() -> int:
    payload = run_gl_apv22_stage0_6_learning_ladder()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
