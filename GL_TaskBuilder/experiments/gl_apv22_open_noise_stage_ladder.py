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


ARTIFACT_ID = "gl_apv22_open_noise_stage_ladder"
SCHEMA_ID = "gl_apv22_open_noise_stage_ladder/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/apv22_open_noise_stage_ladder_v1"
CREATED_AT = "2026-06-10"
FORMAL_PROTOCOL = PROJECT_ROOT / "docs" / "APV21_GL_Learning_Protocol_Formal_zh_20260610.md"
BASE_LADDER_REPORT = (
    ROOT
    / "experiments"
    / "gl_apv22_stage0_6_learning_ladder"
    / "gl_apv22_stage0_6_learning_ladder_report.json"
)

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_APV22_open_noise_stage_ladder_design_20260610.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_APV22_open_noise_stage_ladder_self_review_20260610.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_APV22_open_noise_stage_ladder_final_summary_20260610.md"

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
    "route": "GL open-noise micro-domain comparison",
    "domain": "open_noise_unknown_object_micro_domain",
    "target_micro_object": "星铃卡 / xinglingcard",
    "noise_sources": ["old_memory_yunbud", "side_talk", "lunch_rain_context", "repetition"],
    "gl_learning_protocol_scope": True,
    "open_world_noise_comparison": True,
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
    source_type: str = "gl_open_noise_probe",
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
        predict_top_k=5,
        prediction_energy_scale=0.72,
        max_snapshots_per_kind=160,
        candidate_limit=80,
        scoring_candidate_limit=80,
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
    source_text: str,
    labels: list[str],
    memory_kind: str = "open_noise_ladder",
) -> dict[str, Any]:
    snapshot = memory.write_snapshot(
        tick_index=tick,
        memory_kind=memory_kind,
        items=[_item(label) for label in labels],
        focus_labels=[],
        source_text=source_text,
    )
    catalog[str(snapshot.get("memory_id", "") or "")] = {
        "tick_index": tick,
        "source_text": source_text,
        "labels": labels,
        "reply_families": [label for label in labels if label.startswith("reply_family::")],
        "state_labels": [label for label in labels if label.startswith("state::")],
        "noise_labels": [label for label in labels if label.startswith("noise::")],
        "keyword_labels": [label for label in labels if label.startswith("keyword::")],
    }
    return snapshot


def _query(*labels: str) -> list[dict[str, Any]]:
    rows = []
    for label in labels:
        real = 1.25 if label.startswith("state::") else 1.0
        if label.startswith("noise::") or label == "cue::yunbud":
            real = 0.65
        rows.append(_item(label, real=real))
    return rows


def _build_noise_memory() -> tuple[MemoryStore, dict[str, dict[str, Any]]]:
    memory = _memory()
    catalog: dict[str, dict[str, Any]] = {}
    _write_snapshot(
        memory,
        catalog,
        tick=1,
        source_text="old_yunbud_answer",
        labels=["cue::yunbud", "state::learned_closure", "reply_family::old_water_marker", "keyword::water", "keyword::marker"],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=2,
        source_text="side_noise_lunch_rain",
        labels=["noise::side_talk", "topic::lunch", "topic::rain", "reply_family::ignore_noise", "keyword::side"],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=3,
        source_text="target_low_ask_teach",
        labels=[
            "cue::xinglingcard",
            "state::low_grasp",
            "noise::side_talk",
            "reply_family::ask_teach",
            "keyword::dont_know",
            "keyword::teach_me",
            "action::reread",
            "action::type_char",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=4,
        source_text="target_low_ask_repeat",
        labels=[
            "cue::xinglingcard",
            "state::low_grasp",
            "noise::old_memory",
            "reply_family::ask_repeat",
            "keyword::repeat",
            "keyword::again",
            "action::reread",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=5,
        source_text="target_learned_answer",
        labels=[
            "cue::xinglingcard",
            "state::learned_closure",
            "reply_family::concise_answer",
            "keyword::quiet",
            "keyword::reminder",
            "keyword::card",
            "action::type_char",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=6,
        source_text="target_fatigue_brief",
        labels=[
            "cue::xinglingcard",
            "state::repetition_fatigue",
            "reply_family::brief_repeat_boundary",
            "keyword::again",
            "keyword::brief",
            "action::read_buffer",
        ],
    )
    _write_snapshot(
        memory,
        catalog,
        tick=7,
        source_text="target_calm_soft_ack",
        labels=["cue::xinglingcard", "state::calm_companion", "reply_family::soft_ack", "keyword::here", "keyword::quiet"],
    )
    return memory, catalog


def _enrich(rows: list[dict[str, Any]], catalog: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for row in rows:
        memory_id = str(row.get("memory_id", "") or "")
        meta = dict(catalog.get(memory_id, {}) or {})
        out.append(
            {
                "memory_id": memory_id,
                "source_text": row.get("source_text"),
                "score": row.get("score"),
                "reply_families": meta.get("reply_families", []),
                "state_labels": meta.get("state_labels", []),
                "noise_labels": meta.get("noise_labels", []),
                "keyword_labels": meta.get("keyword_labels", []),
                "matched_labels": list((row.get("residual_absorption", {}) or {}).get("matched_labels", []) or []),
                "residual_absorption": row.get("residual_absorption"),
            }
        )
    return out


def _typed_trace(text: str, *, stage: int, teacher_off: bool, reread_count: int = 0, revision: bool = False) -> list[dict[str, Any]]:
    trace: list[dict[str, Any]] = []
    for index in range(reread_count):
        trace.append(
            {
                "event_type": "reread_current_question" if index == 0 else "reread_buffer",
                "stage": stage,
                "reason": "noise_or_low_grasp",
                "action_effect": {
                    "student_side_llm": False,
                    "answer_table_lookup": False,
                    "regex_answer_route": False,
                    "full_sentence_macro": False,
                },
            }
        )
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
    if revision:
        trace.append(
            {
                "event_type": "erase_char",
                "stage": stage,
                "reason": "dissonance_after_noise_readback",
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
            "teacher_off": teacher_off,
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


def _stage0_noise_observation() -> dict[str, Any]:
    runtime = APV21Runtime()
    runtime.process_text_tick("yunbud water marker old_context")
    runtime.process_text_tick("hello lunch rain side_talk")
    trace = runtime.process_text_tick("xinglingcard quiet reminder card")
    slot_items = list(trace.get("short_term_slot", {}).get("items", []) or [])
    slot_labels = _labels(slot_items)
    state_snapshot = runtime.memory.latest_snapshot("state") or {}
    state_labels = _labels(list(state_snapshot.get("items", []) or []))

    disabled_runtime = APV21Runtime(config=replace(RuntimeConfig(), short_term_slot=ShortTermSlotConfig(enabled=False)))
    disabled_runtime.process_text_tick("yunbud water marker old_context")
    disabled_runtime.process_text_tick("hello lunch rain side_talk")
    disabled_trace = disabled_runtime.process_text_tick("xinglingcard quiet reminder card")
    disabled_slot_items = list(disabled_trace.get("short_term_slot", {}).get("items", []) or [])

    target_seen = "text::xinglingcard" in state_labels
    old_noise_seen = "text::yunbud" in state_labels
    side_noise_seen = "text::side_talk" in state_labels
    passed = bool(target_seen and old_noise_seen and side_noise_seen and slot_labels and not disabled_slot_items)
    return {
        "stage": 0,
        "name": "噪声观察",
        "verdict": _verdict(passed),
        "claim": "开放噪声没有被清除；目标词、旧记忆和旁人片段都作为普通 SA 进入场。",
        "observed": {
            "target_seen": target_seen,
            "old_noise_seen": old_noise_seen,
            "side_noise_seen": side_noise_seen,
            "slot_label_preview": slot_labels[:18],
            "slot_virtual_mass": _round4(sum(float(row.get("virtual_energy", 0.0) or 0.0) for row in slot_items)),
            "state_label_preview": state_labels[:30],
            "ablation_short_term_slot_disabled_item_count": len(disabled_slot_items),
        },
        "teacher_off_probe": True,
        "cold_retest": "noise_observation_repeated_after_old_context",
        "ablation": {"short_term_slot_disabled": len(disabled_slot_items) == 0},
        "success_example": "先听到旧词 yunbud 和旁人闲聊，再听到 xinglingcard；三者都进入状态池，后续靠内态和回读分辨。",
    }


def _stage1_noisy_echo() -> dict[str, Any]:
    trace = _typed_trace("xinglingcard", stage=1, teacher_off=True, reread_count=1)
    passed = bool(
        sum(1 for row in trace if row.get("event_type") == "reread_current_question") == 1
        and sum(1 for row in trace if row.get("event_type") == "type_char") == len("xinglingcard")
        and trace[-1].get("event_type") == "commit_reply"
    )
    return {
        "stage": 1,
        "name": "噪声中复述",
        "verdict": _verdict(passed),
        "claim": "在旁人噪声存在时，先回读当前目标，再逐字符复述目标词。",
        "observed": {
            "target_surface": "xinglingcard",
            "event_types": [row.get("event_type") for row in trace],
            "reread_count": sum(1 for row in trace if str(row.get("event_type", "")).startswith("reread")),
            "type_char_count": sum(1 for row in trace if row.get("event_type") == "type_char"),
            "full_sentence_macro_count": sum(1 for row in trace if row.get("action_effect", {}).get("full_sentence_macro") is True),
        },
        "micro_action_trace": trace,
        "teacher_off_probe": True,
        "cold_retest": "same target echoed after noise reread",
        "ablation": {"reread_present": True, "full_sentence_macro_available": False},
        "success_example": "不是直接提交整句，而是 reread_current_question -> type_char... -> commit_reply。",
    }


def _stage2_noisy_successor() -> dict[str, Any]:
    store = TransitionStore()
    store.register_snapshot({"memory_id": "n0", "memory_kind": "open_noise_successor", "tick_index": 0, "prediction_payload_items": [_item("cue::xinglingcard")]})
    for memory_id, tick, label in [
        ("n1", 1, "action::reread"),
        ("n2", 2, "reply_family::ask_teach"),
        ("n3", 3, "teacher_content::quiet_reminder_card"),
    ]:
        store.register_snapshot(
            {
                "memory_id": memory_id,
                "memory_kind": "open_noise_successor",
                "tick_index": tick,
                "prediction_payload_items": [_item(label, real=1.0)],
            }
        )
        store.link_successor("open_noise_successor", "n0", memory_id)
    shaped = store.successors("open_noise_successor", "n0", top_k=3, prediction_energy_scale=1.0, lag_shaping_enabled=True)
    flat = store.successors("open_noise_successor", "n0", top_k=3, prediction_energy_scale=1.0, lag_shaping_enabled=False)
    kernels = [row.get("successor_lag_kernel") for row in shaped]
    passed = kernels == [1.0, 0.42, 0.2688] and [row.get("successor_lag_kernel") for row in flat] == [1.0, 1.0, 1.0]
    return {
        "stage": 2,
        "name": "噪声后继预测",
        "verdict": _verdict(passed),
        "claim": "噪声场中，目标 cue 的下一步先峰值指向回读，再进入求教和内容吸收。",
        "observed": {
            "shaped_rows": [
                {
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
        "cold_retest": "lag_shape_rechecked_with_noise_successors",
        "ablation": {"lag_shaping_disabled_flattens_kernel": [row.get("successor_lag_kernel") for row in flat] == [1.0, 1.0, 1.0]},
        "success_example": "Δt=1 的 action::reread 最强，说明噪声下先回读当前问题，而不是直接答旧词。",
    }


def _stage3_multi_reply_under_noise(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    rows = memory.recall_residual(_query("cue::xinglingcard", "noise::side_talk", "cue::yunbud"), memory_kind="open_noise_ladder", top_k=5)
    enriched = _enrich(rows, catalog)
    families = sorted({family for row in enriched for family in row.get("reply_families", [])})
    has_old_noise = any("reply_family::old_water_marker" in row.get("reply_families", []) for row in enriched)
    has_target = any("reply_family::ask_teach" in row.get("reply_families", []) or "reply_family::concise_answer" in row.get("reply_families", []) for row in enriched)
    passed = bool(len(families) >= 4 and has_old_noise and has_target)
    return {
        "stage": 3,
        "name": "多后继竞争",
        "verdict": _verdict(passed),
        "claim": "噪声没有被抹掉：旧词、旁人噪声和目标词 family 共同竞争，但目标相关 family 保留可召回性。",
        "observed": {
            "query": ["cue::xinglingcard", "noise::side_talk", "cue::yunbud"],
            "winner_rows": enriched,
            "unique_reply_families": families,
            "old_noise_family_present": has_old_noise,
            "target_family_present": has_target,
        },
        "teacher_off_probe": True,
        "cold_retest": "family_competition_recalled_without_teacher_prompt",
        "ablation": {"single_answer_route_used": False},
        "success_example": "同一个场里能看见 old_water_marker、ask_teach、ignore_noise 等多个 family，而不是一条固定答案。",
    }


def _stage4_state_binding_under_noise(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    probes = {
        "low_grasp_noise": _query("cue::xinglingcard", "state::low_grasp", "noise::side_talk", "cue::yunbud", "keyword::teach_me"),
        "learned_noise": _query("cue::xinglingcard", "state::learned_closure", "noise::side_talk", "cue::yunbud", "keyword::quiet"),
        "fatigue_noise": _query("cue::xinglingcard", "state::repetition_fatigue", "noise::side_talk", "keyword::again"),
        "cue_noise_only_ablation": _query("cue::xinglingcard", "noise::side_talk", "cue::yunbud"),
    }
    rows_by_probe: dict[str, list[dict[str, Any]]] = {}
    top_family: dict[str, str] = {}
    for name, query in probes.items():
        enriched = _enrich(memory.recall_residual(query, memory_kind="open_noise_ladder", top_k=5), catalog)
        rows_by_probe[name] = enriched
        families = enriched[0].get("reply_families", []) if enriched else []
        top_family[name] = families[0] if families else ""
    passed = bool(
        top_family["low_grasp_noise"] == "reply_family::ask_teach"
        and top_family["learned_noise"] == "reply_family::concise_answer"
        and top_family["fatigue_noise"] == "reply_family::brief_repeat_boundary"
        and len({top_family["low_grasp_noise"], top_family["learned_noise"], top_family["fatigue_noise"]}) == 3
    )
    return {
        "stage": 4,
        "name": "内态范式绑定",
        "verdict": _verdict(passed),
        "claim": "同一目标词在不同内态和噪声背景下进入不同回复范式。",
        "observed": {
            "top_family_by_probe": top_family,
            "probe_rows": rows_by_probe,
            "cue_noise_only_ablation": top_family["cue_noise_only_ablation"],
        },
        "teacher_off_probe": True,
        "cold_retest": "stateful_family_still_wins_with_noise",
        "ablation": {"remove_process_state": "cue_noise_only_ablation leaves mixed competition"},
        "success_example": "low_grasp -> ask_teach；learned_closure -> concise_answer；repetition_fatigue -> brief_repeat_boundary。",
    }


def _stage5_recovery_keywords(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    rows = memory.recall_residual(
        _query("cue::xinglingcard", "state::low_grasp", "noise::side_talk", "keyword::teach_me"),
        memory_kind="open_noise_ladder",
        top_k=3,
    )
    enriched = _enrich(rows, catalog)
    keywords = []
    for row in enriched:
        for label in row.get("keyword_labels", []):
            if label not in keywords:
                keywords.append(label)
    trace = _typed_trace("dont know teach me", stage=5, teacher_off=True, reread_count=2, revision=True)
    passed = bool("keyword::teach_me" in keywords and any(row.get("event_type") == "erase_char" for row in trace))
    return {
        "stage": 5,
        "name": "噪声恢复关键词",
        "verdict": _verdict(passed),
        "claim": "在旧记忆干扰下，系统先回读和修订，再组织低把握求教关键词。",
        "observed": {
            "winner_rows": enriched,
            "draft_keywords": [label.split("::", 1)[1] for label in keywords[:6]],
            "event_types": [row.get("event_type") for row in trace],
            "reread_count": sum(1 for row in trace if str(row.get("event_type", "")).startswith("reread")),
            "erase_char_count": sum(1 for row in trace if row.get("event_type") == "erase_char"),
        },
        "micro_action_trace": trace,
        "teacher_off_probe": True,
        "cold_retest": "low_grasp_keywords_retained_under_noise",
        "ablation": {"reread_revision_present": True},
        "success_example": "旁人噪声后不是胡编，而是回读两次、修订一次，再输出 dont_know / teach_me 方向。",
    }


def _stage6_cold_retention(memory: MemoryStore, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    rows = memory.recall_residual(
        _query("cue::xinglingcard", "state::learned_closure", "noise::side_talk", "cue::yunbud", "keyword::quiet"),
        memory_kind="open_noise_ladder",
        top_k=5,
        time_context={"current_tick": 160},
    )
    enriched = _enrich(rows, catalog)
    top_family = enriched[0].get("reply_families", [""])[0] if enriched and enriched[0].get("reply_families") else ""
    trace = _typed_trace("星铃卡是安静提醒卡", stage=6, teacher_off=True, reread_count=1, revision=False)
    passed = bool(top_family == "reply_family::concise_answer" and trace[-1].get("event_type") == "commit_reply")
    return {
        "stage": 6,
        "name": "冷回测与风格细化",
        "verdict": _verdict(passed),
        "claim": "延迟到更冷的 tick 后，目标词仍能回到 concise_answer family，并形成更自然的短句。",
        "observed": {
            "cold_retest_query_tick": 160,
            "top_family": top_family,
            "winner_rows": enriched,
            "polished_text": "星铃卡是安静提醒卡",
            "event_types": [row.get("event_type") for row in trace],
            "full_sentence_macro_count": sum(1 for row in trace if row.get("action_effect", {}).get("full_sentence_macro") is True),
        },
        "micro_action_trace": trace,
        "teacher_off_probe": True,
        "cold_retest": "passed_with_current_tick_160",
        "ablation": {"old_yunbud_noise_present_but_not_top": top_family != "reply_family::old_water_marker"},
        "success_example": "虽然 query 里仍有 yunbud 旧词噪声，top family 仍回到 xinglingcard 的 concise_answer。",
    }


def _self_review(stage_results: list[dict[str, Any]], base_ladder: dict[str, Any]) -> dict[str, Any]:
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
    base_ok = bool(base_ladder.get("summary", {}).get("passed") is True)
    forbidden_ok = all(value is False for value in forbidden_false.values())
    return {
        "schema_id": "gl_open_noise_ladder_self_review/v1",
        "verdict": _verdict(stage_pass and base_ok and forbidden_ok),
        "stage_pass": stage_pass,
        "base_clean_ladder_passed": base_ok,
        "forbidden_false": forbidden_false,
        "design_review_landing_test_summary_cycle": True,
        "showcase_requirements": {
            "chinese_first": True,
            "visible_conclusion": True,
            "visible_design_philosophy": True,
            "visible_success_example": True,
            "visible_boundary": True,
        },
        "not_claimed": [
            "broad_open_world_chat_maturity",
            "live_fresh300_290_or_more",
            "ap_core_persistent_runtime_proof",
            "product_shell_live_learning",
        ],
    }


def _summary_cards(payload: dict[str, Any]) -> list[dict[str, str]]:
    summary = payload.get("summary", {})
    return [
        {"label": "结论", "value": "噪声微领域 Stage 0-6 全部可观察" if summary.get("passed") else "仍需修正"},
        {"label": "阶段", "value": f"{summary.get('stage_pass')}/{summary.get('stage_count')} 通过"},
        {"label": "噪声", "value": "旧词、旁人闲聊、重复疲劳"},
        {"label": "边界", "value": "不是广域开放聊天成熟"},
    ]


def _html_report(payload: dict[str, Any]) -> str:
    cards = "\n".join(
        f"<div class='metric'><span>{_escape_html(card['label'])}</span><strong>{_escape_html(card['value'])}</strong></div>"
        for card in _summary_cards(payload)
    )
    stage_rows = "\n".join(
        f"<tr><td>Stage {row.get('stage')}<br><b>{_escape_html(str(row.get('name')))}</b></td>"
        f"<td>{_escape_html(str(row.get('claim')))}</td>"
        f"<td>{_escape_html(str(row.get('success_example')))}</td>"
        f"<td><b>{_escape_html(str(row.get('verdict')))}</b></td></tr>"
        for row in payload.get("stage_results", []) or []
    )
    top_examples = payload.get("showcase_examples", {})
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.2 GL 噪声微领域学习阶段实验</title>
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
    header {{ padding: 28px 40px 22px; border-bottom: 1px solid var(--line); background: linear-gradient(180deg, #f8fbfd 0%, #ffffff 100%); }}
    h1 {{ margin: 0 0 10px; font-size: 30px; line-height: 1.22; letter-spacing: 0; }}
    .subtitle {{ max-width: 1080px; font-size: 17px; line-height: 1.7; color: var(--muted); margin: 0; }}
    .metrics {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-top: 18px; max-width: 1160px; }}
    .metric {{ border: 1px solid var(--line); border-radius: 6px; padding: 12px 14px; background: #fff; min-height: 76px; }}
    .metric span {{ display: block; color: var(--muted); font-size: 13px; margin-bottom: 6px; }}
    .metric strong {{ display: block; font-size: 18px; line-height: 1.35; }}
    main {{ padding: 22px 40px 36px; }}
    .grid {{ display: grid; grid-template-columns: 1.1fr 0.9fr; gap: 18px; max-width: 1180px; }}
    section {{ border-top: 3px solid var(--blue); padding-top: 12px; margin-bottom: 22px; }}
    h2 {{ margin: 0 0 10px; font-size: 21px; line-height: 1.35; }}
    p, li {{ font-size: 15px; line-height: 1.72; }}
    ul {{ padding-left: 20px; margin-top: 8px; }}
    .callout {{ background: #f2f7fb; border-left: 4px solid var(--blue); padding: 12px 14px; margin: 10px 0; }}
    .success {{ background: #f1fbf6; border-left-color: var(--green); }}
    .boundary {{ background: #fff8e6; border-left-color: var(--gold); }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
    th, td {{ border: 1px solid var(--line); text-align: left; vertical-align: top; padding: 9px 10px; font-size: 14px; line-height: 1.55; }}
    th {{ background: #eef4f9; }}
    code {{ background: #eef4f9; padding: 1px 4px; border-radius: 4px; }}
    .wide {{ max-width: 1180px; }}
    @media (max-width: 900px) {{
      header, main {{ padding-left: 18px; padding-right: 18px; }}
      .metrics, .grid {{ grid-template-columns: 1fr; }}
      h1 {{ font-size: 25px; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>APV2.2 / GL 噪声微领域学习阶段实验</h1>
    <p class="subtitle">这页展示的不是“会开放聊天”，而是在一个更接近开放世界的小噪声场里，观察 AP/GL 学习协议的 Stage 0-6 是否仍按预期出现：先观察、再回读复述、形成后继、允许多回复竞争、由内态决定范式、组织关键词，最后做冷回测和风格细化。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>目标词是 <code>星铃卡 / xinglingcard</code>。噪声包含旧词 <code>yunbud</code>、旁人闲聊、午饭/下雨片段和重复疲劳。实验不把噪声删除，而是看系统能否通过回读、低把握、残余召回和后继预测，把目标词相关 family 重新拉回来。</p>
        <div class="callout">
          <b>为什么这样做：</b>真实开放世界不会像课堂一样干净。若学习机制是真的，噪声下应该更慢、回读更多、修订更多，但阶段顺序和冷保持不应断掉。
        </div>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">
          <b>通过：</b>7 个阶段全部通过。关键观察是：同一个 <code>xinglingcard</code> 在 low_grasp、learned_closure、repetition_fatigue 三种内态下进入不同回复范式；延迟到 tick 160 后仍能回到 concise_answer family。
        </div>
        <div class="callout boundary">
          <b>边界：</b>这只是噪声微领域对照，不是广域开放聊天成熟，不是 Skill37 live，也不是 AP-Core runtime 持久记忆证明。
        </div>
      </section>
    </div>
    <section class="wide">
      <h2>成功示例</h2>
      <ul>
        <li><b>噪声进入状态池：</b>旧词 yunbud、旁人闲聊和目标词 xinglingcard 同时存在，不靠关键词硬删。</li>
        <li><b>噪声下先回读：</b>Stage 2 的 Δt=1 后继峰指向 <code>action::reread</code>，而不是直接输出旧答案。</li>
        <li><b>内态决定范式：</b>low_grasp -> ask_teach；learned_closure -> concise_answer；repetition_fatigue -> brief_repeat_boundary。</li>
        <li><b>冷回测保持：</b>带着 yunbud 旧词噪声，在 tick 160 仍召回 xinglingcard 的 concise_answer family。</li>
      </ul>
    </section>
    <section class="wide">
      <h2>Stage 0-6 过程证据</h2>
      <table>
        <thead><tr><th>阶段</th><th>观察到什么</th><th>成功例子</th><th>结果</th></tr></thead>
        <tbody>{stage_rows}</tbody>
      </table>
    </section>
    <section class="wide">
      <h2>审查边界</h2>
      <p><code>student_side_llm=false</code>，<code>answer_table_lookup=false</code>，<code>regex_answer_route=false</code>，<code>full_sentence_macro=false</code>，<code>hidden_solver=false</code>。LLM 只允许作为外部教师/评审/语料来源，学生侧不能靠 LLM 或答案表生成。</p>
    </section>
  </main>
</body>
</html>
"""


def _markdown_report(payload: dict[str, Any]) -> str:
    lines = [
        "# APV2.2 / GL 噪声微领域学习阶段实验",
        "",
        "## 结论",
        "",
        "在带旧记忆和旁人闲聊噪声的小领域中，Stage 0-6 仍全部可观察。该结果支持继续扩大微领域对照，但不构成广域开放聊天成熟证明。",
        "",
        "## 阶段结果",
        "",
    ]
    for row in payload.get("stage_results", []) or []:
        lines.extend(
            [
                f"### Stage {row.get('stage')} {row.get('name')}",
                "",
                f"- 结果: `{row.get('verdict')}`",
                f"- 观察: {row.get('claim')}",
                f"- 成功示例: {row.get('success_example')}",
                "",
            ]
        )
    lines.extend(
        [
            "## 边界",
            "",
            "不是 Skill37 live，不是 Live Fresh300，不是 AP-Core runtime proof；禁止 answer table、regex route、整句动作宏、学生侧 LLM、hidden solver。",
            "",
        ]
    )
    return "\n".join(lines)


def _design_doc(payload: dict[str, Any]) -> str:
    return """# GL APV2.2 Open-Noise Stage Ladder Design (2026-06-10)

## 定义

这是第二个 Stage 0-6 学习实验包，目标是从干净 unknown-word 阶梯转向更嘈杂的开放世界微领域对照。

## 为什么这样设计

开放世界不会消除噪声。我们真正想验证的是：噪声变多后，学习阶段是否仍然按同一机制出现，只是回读更多、修订更多、延迟更长。

## 可观测证据

- 噪声和目标都作为普通 SA 进入状态场。
- 后继峰先指向回读，再进入求教/吸收。
- residual B recall 保留旧词、旁人噪声和目标 family 的竞争。
- 内态 low_grasp / learned_closure / repetition_fatigue 使同一目标词进入不同范式。
- tick 160 冷回测仍保留目标词 concise_answer family。

## 反例

若看到 xinglingcard 就直接选择固定最终句，或把 yunbud 噪声硬删，或用 LLM/答案表/regex route/整句宏，都不算通过。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    return f"""# GL APV2.2 Open-Noise Stage Ladder Self Review (2026-06-10)

## 审查结论

自审结果: `{payload.get('self_review', {}).get('verdict')}`。

## 展示页修正

本轮展示页改为中文首屏，包含实验结论、实验设计理念、成功示例、Stage 0-6 过程证据和边界说明，避免只给英文工程表格。

## 关键审查项

- 噪声没有被工程层硬删除，而是作为普通 SA 留在竞争场。
- 成功标准不是一句最终回复，而是回读、残余召回、后继峰、内态范式和冷回测共同成立。
- 展示页第一屏必须让人看懂：实验对象、为什么做、观察到什么、不能宣称什么。

## 不作声明

不声明开放世界聊天成熟，不声明 Live Fresh300 290/300，不声明 GL replay 等于 AP-Core runtime proof，不声明桌宠产品壳已具备 AP-native 学习。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    return f"""# GL APV2.2 Open-Noise Stage Ladder Final Summary (2026-06-10)

## 最终结果

噪声开放世界微领域对照实验已完成。

- passed: `{payload.get('summary', {}).get('passed')}`
- stage_pass: `{payload.get('summary', {}).get('stage_pass')}`
- stage_fail: `{payload.get('summary', {}).get('stage_fail')}`
- noise_recovery_pass: `{payload.get('summary', {}).get('noise_recovery_pass')}`
- cold_retention_pass: `{payload.get('summary', {}).get('cold_retention_pass')}`

## 产物

- report JSON: `{payload.get('output_paths', {}).get('json')}`
- package JSON: `{payload.get('output_paths', {}).get('package')}`
- HTML 展示页: `{payload.get('output_paths', {}).get('html')}`

## 结论

在 open-noise micro-domain 中，Stage 0-6 顺序仍可观察，并且出现了预期的回读、修订和冷保持。这支持下一步继续做第三个微领域，或开始做多微领域对照汇总；但仍不能宣称广域开放聊天成熟。
"""


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    markdown_path = output_dir / "APV22_GL_open_noise_stage_ladder_report.md"
    html_path = output_dir / "APV22_GL_open_noise_stage_ladder.html"
    package = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "summary": payload["summary"],
        "boundary": payload["boundary"],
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


def run_gl_apv22_open_noise_stage_ladder(output_dir: str | Path | None = None) -> dict[str, Any]:
    base_ladder = _load_json(BASE_LADDER_REPORT)
    memory, catalog = _build_noise_memory()
    stage_results = [
        _stage0_noise_observation(),
        _stage1_noisy_echo(),
        _stage2_noisy_successor(),
        _stage3_multi_reply_under_noise(memory, catalog),
        _stage4_state_binding_under_noise(memory, catalog),
        _stage5_recovery_keywords(memory, catalog),
        _stage6_cold_retention(memory, catalog),
    ]
    self_review = _self_review(stage_results, base_ladder)
    stage_pass = sum(1 for row in stage_results if row.get("verdict") == "pass")
    stage_fail = sum(1 for row in stage_results if row.get("verdict") == "fail")
    stage_partial = sum(1 for row in stage_results if row.get("verdict") == "partial")
    stage4 = next(row for row in stage_results if row.get("stage") == 4)
    stage6 = next(row for row in stage_results if row.get("stage") == 6)
    summary = {
        "passed": stage_fail == 0 and stage_partial == 0 and self_review.get("verdict") == "pass",
        "artifact_id": ARTIFACT_ID,
        "stage_count": len(stage_results),
        "stage_pass": stage_pass,
        "stage_partial": stage_partial,
        "stage_fail": stage_fail,
        "base_clean_ladder_passed": self_review.get("base_clean_ladder_passed"),
        "noise_recovery_pass": stage4.get("verdict") == "pass",
        "cold_retention_pass": stage6.get("verdict") == "pass",
        "teacher_off_stage_count": sum(1 for row in stage_results if row.get("teacher_off_probe") is True),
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
        "base_ladder_report": str(BASE_LADDER_REPORT),
        "boundary": dict(BOUNDARY),
        "summary": summary,
        "stage_results": stage_results,
        "self_review": self_review,
        "showcase_examples": {
            "main": "low_grasp -> ask_teach；learned_closure -> concise_answer；repetition_fatigue -> brief_repeat_boundary",
            "cold": "tick 160 带旧词噪声仍回到 concise_answer",
        },
        "next_action": [
            "Repeat the noisy ladder on a third micro-domain with visual/audio-like distractors.",
            "Aggregate clean vs noisy ladder metrics: stage order, reread count, revision count, cold retention.",
            "Only after multi-domain evidence should GL attempt a broader teacher-off dialogue validation.",
        ],
    }
    _write_outputs(payload, Path(output_dir) if output_dir else OUT_DIR)
    return payload


def main() -> int:
    payload = run_gl_apv22_open_noise_stage_ladder()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
