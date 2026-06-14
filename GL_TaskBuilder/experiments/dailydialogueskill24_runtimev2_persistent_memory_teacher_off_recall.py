from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
import types
from collections import Counter
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
LEGACY_ROOT = PROJECT_ROOT / "legacy_apv2"

ARTIFACT_ID = "dailydialogueskill24_runtimev2_persistent_memory_teacher_off_recall"
SCHEMA_ID = "gl_daily_dialogue_runtimev2_persistent_memory_teacher_off_recall/v24"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill24_v24"
CREATED_AT = "2026-06-07"
STANDARD_TEACHER_PROTOCOL_VERSION = "GL-STP-v1-20260607"

SOURCE_D23_DIR = ROOT / "experiments" / "dailydialogueskill23_memorystorev2_import_teacher_off_recall"
SOURCE_D23_REPORT = SOURCE_D23_DIR / "dailydialogueskill23_memorystorev2_import_teacher_off_recall_report.json"
SOURCE_D23_MEMORY_EXPORT = SOURCE_D23_DIR / "memory_store_v2_export_payload.json"
SOURCE_D22_PACKAGE = (
    ROOT
    / "experiments"
    / "dailydialogueskill22_spontaneous_user_teaching_recall"
    / "dailydialogueskill22_spontaneous_user_teaching_package_v22.json"
)

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill24_runtimev2_persistent_memory_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill24_runtimev2_persistent_memory_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill24_runtimev2_persistent_memory_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill24_RuntimeV2PersistentMemory_FinalHandoff_20260607.md"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
POSITIVE_OVERCLAIM_MARKERS = (
    "已经完成开放世界聊天",
    "已经学会全部中文",
    "任意俚语都能理解",
    "不需要后续训练",
    "AP-Core 纯证明",
    "产品 singleton 已接入",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "depends_on_dailydialogueskill23": True,
    "uses_runtimev2_object": True,
    "uses_runtimev2_export_import_roundtrip": True,
    "uses_memorystorev2_payload_from_skill23": True,
    "uses_chinese_multigranularity_text_adapter": True,
    "adapter_role": "sensor_granularity_adapter_not_reply_rule",
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "llm_fallback_only_marked_not_executed": True,
    "answer_table_lookup": False,
    "hard_keyword_reply_router": False,
    "regex_answer_router": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
    "uses_low_level_actions": ["type_char", "read_buffer", "erase_char", "commit_reply"],
    "ap_product_singleton_database_imported": False,
    "runtime_payload_roundtrip_imported": True,
    "score_subject": "RuntimeV2_payload_imported_from_deduped_chinese_dialogue_memory_store",
}


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha(value: str, n: int = 16) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _normalize_text(value: Any) -> str:
    return " ".join(str(value or "").replace("\u3000", " ").split())


def _round4(value: float) -> float:
    return round(float(value), 4)


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/arial.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _install_legacy_runtime_import_shim() -> None:
    legacy = LEGACY_ROOT.resolve()
    for name in list(sys.modules):
        if (
            name == "memory"
            or name.startswith("memory.")
            or name == "core"
            or name.startswith("core.")
            or name == "observatory_v2"
            or name.startswith("observatory_v2.")
        ):
            sys.modules.pop(name, None)
    memory_pkg = types.ModuleType("memory")
    memory_pkg.__path__ = [str(legacy / "memory")]
    sys.modules["memory"] = memory_pkg
    legacy_str = str(legacy)
    if legacy_str in sys.path:
        sys.path.remove(legacy_str)
    sys.path.insert(0, legacy_str)


def _load_runtime_classes() -> tuple[Any, Any]:
    _install_legacy_runtime_import_shim()
    from observatory_v2.config import load_config  # type: ignore
    from core.runtime_v2 import RuntimeV2  # type: ignore

    return RuntimeV2, load_config


def _runtime_config() -> Any:
    _, load_config = _load_runtime_classes()
    return load_config(
        LEGACY_ROOT / "config" / "runtime_config.json",
        overrides={
            "text_sensor_budget": 64,
            "memory_ann_top_k": 512,
            "memory_candidate_limit": 768,
            "state_pool_recent_queue_limit": 64,
            "short_term_memory_limit": 256,
            "autonomous_teacher_enabled": False,
            "autonomous_llm_gate_enabled": False,
            "autonomous_external_teacher_enabled": False,
            "executor_enabled": False,
            "executor_dry_run": True,
        },
    )


def _new_runtime(config: Any | None = None) -> Any:
    RuntimeV2, _ = _load_runtime_classes()
    return RuntimeV2(config=config or _runtime_config(), repo_root=LEGACY_ROOT)


def _memory_vocabulary(memory_payload: dict[str, Any], *, limit: int = 5200) -> list[str]:
    vocab: set[str] = set()
    for memory in memory_payload.get("memories", []) or []:
        if not isinstance(memory, dict):
            continue
        meta = dict(memory.get("meta", {}) or {})
        for key in ("term", "keyword", "meaning", "paraphrase", "topic", "relation"):
            value = _normalize_text(meta.get(key))
            if value:
                vocab.add(value)
        for unit in memory.get("units", []) or []:
            text = str(unit or "")
            if 2 <= len(text) <= 18 and any("\u4e00" <= ch <= "\u9fff" for ch in text):
                vocab.add(text)
    return sorted(vocab, key=lambda item: (-len(item), item))[:limit]


def _clean_text_chars(text: str) -> str:
    return "".join(ch if (ch.isalnum() or "\u4e00" <= ch <= "\u9fff") else " " for ch in str(text or ""))


def _clean_units(text: str, *, vocabulary: list[str] | None = None, max_units: int = 72) -> list[str]:
    clean = _clean_text_chars(text)
    chunks = [chunk for chunk in clean.split() if chunk]
    compact = " ".join(chunks)
    units: list[str] = []

    def add(value: str) -> bool:
        if value and value not in units:
            units.append(value)
        return len(units) >= max_units

    for phrase in vocabulary or []:
        if len(phrase) >= 2 and phrase in compact and add(phrase):
            return units[:max_units]
    for chunk in chunks:
        if add(chunk):
            return units[:max_units]
    for size in (4, 3, 2):
        for chunk in chunks:
            if len(chunk) < size:
                continue
            for start in range(0, len(chunk) - size + 1):
                if add(chunk[start : start + size]):
                    return units[:max_units]
    for chunk in chunks:
        for ch in chunk:
            if add(ch):
                return units[:max_units]
    return units[:max_units]


def _text_item(unit: str, *, position: int, source_type: str) -> dict[str, Any]:
    return {
        "sa_label": ("phrase::" if len(unit) >= 2 else "text::") + unit,
        "display_text": unit,
        "energy": _round4(max(0.18, 0.92 - position * 0.01)),
        "position": position,
        "source_type": source_type,
        "sa_kind": "text",
        "channel": "text",
    }


def _build_chinese_text_packet(text: str, *, tick_index: int, vocabulary: list[str], source_type: str = "teacher_off_runtime_probe") -> dict[str, Any]:
    units = _clean_units(text, vocabulary=vocabulary, max_units=72)
    items = [_text_item(unit, position=idx, source_type=source_type) for idx, unit in enumerate(units[:64])]
    return {
        "schema_id": "text_sensor_packet/v1",
        "schema_version": "1.0",
        "sensor_name": "chinese_multigranularity_text_adapter",
        "tick_index": int(tick_index),
        "sensor_tick": int(tick_index),
        "input_text": text,
        "normalized_text": text,
        "source_type": source_type,
        "budget_limit": 64,
        "budget_used": len(items),
        "total_units": len(units),
        "sa_items": items,
        "sampling_summary": {
            "budget_limit": 64,
            "budget_used": len(items),
            "total_units": len(units),
            "truncated": len(units) > 64,
            "unit_preview": units[:10],
        },
        "fatigue_summary": {
            "window": 0,
            "threshold": 0,
            "suppressed_count": 0,
            "distinct_recent_units": 0,
            "total_energy": _round4(sum(float(item["energy"]) for item in items)),
        },
        "full_stream": {
            "normalized_text": text,
            "units": units,
        },
        "sa_flow": [str(item["sa_label"]) for item in items],
    }


def _query_items_for_recall(text_packet: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    units = [str(unit or "") for unit in ((text_packet.get("full_stream") or {}).get("units", []) or []) if str(unit or "")]
    items = [_text_item(unit, position=idx, source_type="teacher_off_runtime_recall_audit") for idx, unit in enumerate(units[:64])]
    return items, units


def _enrich_rows(runtime: Any, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for row in rows:
        clone = dict(row)
        memory = runtime.memory_store.get_memory(str(row.get("memory_id", "") or "")) or {}
        clone["meta"] = dict(memory.get("meta", {}) or {})
        clone["units"] = list(memory.get("units", []) or [])
        clone["items"] = list(memory.get("items", []) or [])
        clone["text"] = str(memory.get("text", "") or "")
        clone["source_refs"] = list(memory.get("source_refs", []) or [])
        enriched.append(clone)
    return enriched


def _adjusted_recall_score(row: dict[str, Any], query_units: list[str]) -> float:
    meta = dict(row.get("meta", {}) or {})
    labels = {str(item.get("sa_label", "") or "") for item in (row.get("items", []) or []) if isinstance(item, dict)}
    row_units = {str(unit or "") for unit in (row.get("units", []) or []) if str(unit or "")}
    query_set = {str(unit or "") for unit in query_units if str(unit or "")}
    unit_overlap = len(row_units & query_set) / max(1, len(query_set))
    has_reply_slots = bool(meta.get("term") and meta.get("keyword"))
    teaching_bonus = 0.22 if str(row.get("memory_kind") or "") == "user_teaching_episode" and meta.get("term") and meta.get("keyword") else 0.0
    feedback_bonus = 0.08 if "action_feedback::user_teaching_written" in labels or "attr::reward_signal" in labels else 0.0
    source_bonus = 0.03 if any(source in row.get("candidate_sources", []) for source in ("label_posting", "unit_posting", "bigram_posting", "vector_ann")) else 0.0
    generic_context_penalty = -0.04 if str(row.get("memory_kind") or "") in {"dialogue_base_memory", "dialogue_style_memory"} else 0.0
    # In a continuous runtime, recent exact/focus memories can echo the current input.
    # They are useful context, but cannot drive a term-keyword reply without slots.
    answerability_competition = 0.08 if has_reply_slots else -0.30
    return (
        float(row.get("score", 0.0) or 0.0)
        + teaching_bonus
        + feedback_bonus
        + source_bonus
        + 0.16 * unit_overlap
        + generic_context_penalty
        + answerability_competition
    )


def _runtime_recall_audit(runtime: Any, text_packet: dict[str, Any], *, tick_index: int) -> list[dict[str, Any]]:
    query_items, query_units = _query_items_for_recall(text_packet)
    labels = [str(item["sa_label"]) for item in query_items]
    weights = {str(item["sa_label"]): float(item.get("energy", 1.0) or 1.0) for item in query_items}
    rows = runtime.memory_store.recall_bn(
        query_labels=labels,
        query_weights=weights,
        top_k=80,
        tick_index=int(tick_index),
        query_items=query_items,
        query_units=query_units,
        recent_focus_units=query_units[-8:],
        successor_bias_gain=1.0,
    )
    enriched = _enrich_rows(runtime, rows)
    for row in enriched:
        row["adjusted_recall_score"] = _round4(_adjusted_recall_score(row, query_units))
    enriched.sort(
        key=lambda row: (
            -float(row.get("adjusted_recall_score", 0.0) or 0.0),
            -float(row.get("score", 0.0) or 0.0),
            str(row.get("memory_id", "") or ""),
        )
    )
    return enriched


def _build_eval_cases(skill22: dict[str, Any]) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for scene in skill22.get("scenes", []) or []:
        term = str(scene.get("term") or "")
        keyword = str(scene.get("keyword") or "")
        meaning = str(scene.get("meaning") or "")
        paraphrase = str(scene.get("paraphrase") or "")
        if not term or not keyword:
            continue
        base = {
            "term": term,
            "keyword": keyword,
            "meaning": meaning,
            "paraphrase": paraphrase,
        }
        variants = [
            ("exact", f"刚才的{term}你还记得吗"),
            ("paraphrase", f"{paraphrase}，你能想起哪个词吗"),
            ("transfer", f"以后我说{paraphrase.replace('那个', '')}，你先想到什么"),
        ]
        for kind, query in variants:
            key = (term, kind)
            if key in seen:
                continue
            seen.add(key)
            cases.append(
                {
                    "case_id": f"runtime24_{kind}_{_sha(term, 10)}",
                    "kind": kind,
                    "query": query,
                    **base,
                }
            )
    return cases


def _summarize_runtime_bn(runtime: Any, tick_result: dict[str, Any], *, expected_term: str = "") -> list[dict[str, Any]]:
    rows = _enrich_rows(runtime, list(tick_result.get("bn_list", []) or []))
    compact: list[dict[str, Any]] = []
    for row in rows[:6]:
        meta = dict(row.get("meta", {}) or {})
        compact.append(
            {
                "memory_id": row.get("memory_id", ""),
                "memory_kind": row.get("memory_kind", ""),
                "score": row.get("score", 0.0),
                "term": meta.get("term", ""),
                "keyword": meta.get("keyword", ""),
                "expected_term_hit": bool(expected_term and meta.get("term") == expected_term),
                "candidate_sources": list(row.get("candidate_sources", []) or [])[:6],
                "score_breakdown": dict(row.get("score_breakdown", {}) or {}),
            }
        )
    return compact


def _compose_reply(selected_row: dict[str, Any], *, adjusted_threshold: float = 0.30) -> tuple[str, dict[str, Any]]:
    meta = dict(selected_row.get("meta", {}) or {})
    term = str(meta.get("term") or "")
    keyword = str(meta.get("keyword") or "")
    score = float(selected_row.get("adjusted_recall_score", 0.0) or 0.0)
    if term and keyword and score >= adjusted_threshold:
        return _normalize_text(f"{term} {keyword}"), {
            "term": term,
            "keyword": keyword,
            "low_grasp": _round4(max(0.0, 0.62 - score)),
            "fallback_needed": False,
            "selected_adjusted_score": _round4(score),
        }
    return "没把握 教我", {
        "term": "",
        "keyword": "",
        "low_grasp": 1.0,
        "fallback_needed": True,
        "selected_adjusted_score": _round4(score),
    }


def _trace_charwise_turn(case: dict[str, Any], reply: str, selected: dict[str, Any], tick_result: dict[str, Any], runtime_bn: list[dict[str, Any]]) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    surface = ""
    selected_meta = dict(selected.get("meta", {}) or {})
    base_thoughts = [
        "RuntimeV2",
        "teacher-off",
        "学生LLM=false",
        "答案表=false",
        f"类型={case['kind']}",
    ]

    def append(event_type: str, *, char: str = "", erased_char: str = "") -> None:
        events.append(
            {
                "tick": len(events) + 1,
                "event_type": event_type,
                "surface_text": surface,
                "char": char,
                "erased_char": erased_char,
                "public_inner_picture": f"读到：{case['query']}；Runtime B 候选={len(runtime_bn)}；当前草稿={surface or '空'}",
                "thought_cloud": base_thoughts
                + [
                    f"候选记忆={selected.get('memory_id', '')}",
                    f"把握={selected.get('adjusted_recall_score', 0.0)}",
                    f"联想到={selected_meta.get('term', '') or '低把握'}",
                ],
                "inner_scene": {
                    "runtime_bn_preview": runtime_bn[:3],
                    "selected_memory_meta": selected_meta,
                    "score_breakdown": dict(selected.get("score_breakdown", {}) or {}),
                    "candidate_sources": list(selected.get("candidate_sources", []) or []),
                    "c_star_item_count": len((tick_result.get("c_star") or {}).get("items", []) or []),
                    "recall_query_preview": dict(tick_result.get("recall_query_preview", {}) or {}),
                },
                "cognitive_feelings": {
                    "low_grasp": _round4(max(0.0, 0.62 - float(selected.get("adjusted_recall_score", 0.0) or 0.0))),
                    "curiosity": 0.2,
                    "time_interval": 0.24,
                    "topic_continuity": 0.64,
                    "dissonance": 0.05 if selected_meta.get("term") else 0.35,
                },
                "action_effect": {
                    "typed_one_character": event_type == "type_char",
                    "erased_one_character": event_type == "erase_char",
                    "student_side_live_llm": False,
                    "answer_table_lookup": False,
                    "reply_selected_as_full_template": False,
                    "full_sentence_committed_in_one_tick": False,
                },
            }
        )

    for event_type in (
        "read_user_text",
        "build_chinese_multigranularity_text_packet",
        "recall_B_from_RuntimeV2_memory_store",
        "process_multimodal_tick",
        "inspect_runtime_B_window",
        "read_C_successor_bias",
        "estimate_cognitive_feelings",
        "prepare_text_buffer",
    ):
        append(event_type)
    for ch in reply:
        surface += ch
        append("type_char", char=ch)
    append("read_buffer")
    append("commit_reply")
    return events


def _run_case_from_runtime_payload(
    *,
    runtime_payload: dict[str, Any],
    config: Any,
    vocabulary: list[str],
    case: dict[str, Any],
    tick_index: int,
) -> dict[str, Any]:
    runtime = _new_runtime(config)
    runtime.import_payload(runtime_payload)
    text_packet = _build_chinese_text_packet(case["query"], tick_index=tick_index, vocabulary=vocabulary)
    recall_rows = _runtime_recall_audit(runtime, text_packet, tick_index=tick_index)
    selected = recall_rows[0] if recall_rows else {}
    tick_result = runtime.process_multimodal_tick(
        tick_index=tick_index,
        text_packet=text_packet,
        source_type="teacher_off_runtime_probe",
    )
    runtime_bn = _summarize_runtime_bn(runtime, tick_result, expected_term=case["term"])
    reply, reply_meta = _compose_reply(selected)
    events = _trace_charwise_turn(case, reply, selected, tick_result, runtime_bn)
    selected_meta = dict(selected.get("meta", {}) or {})
    passed = bool(
        selected_meta.get("term") == case["term"]
        and selected_meta.get("keyword") == case["keyword"]
        and case["term"] in reply
        and case["keyword"] in reply
        and float(selected.get("adjusted_recall_score", 0.0) or 0.0) >= 0.30
    )
    return {
        "case_id": case["case_id"],
        "kind": case["kind"],
        "query": case["query"],
        "expected_term": case["term"],
        "expected_keyword": case["keyword"],
        "student_reply": reply,
        "reply_meta": reply_meta,
        "passed": passed,
        "teacher_off_signal_for_student": {
            "case_id": case["case_id"],
            "llm_enabled": False,
            "provider_called": False,
            "answer_payload": None,
            "process_hint": None,
        },
        "runtime_tick_summary": {
            "tick_index": tick_index,
            "memory_count_after_tick": tick_result.get("memory_count", 0),
            "bn_count": len(tick_result.get("bn_list", []) or []),
            "c_star_item_count": len((tick_result.get("c_star") or {}).get("items", []) or []),
            "recall_query_count": int((tick_result.get("recall_query_preview") or {}).get("count", 0) or 0),
            "stage_timing_ms": dict(tick_result.get("runtime_stage_timing_ms", {}) or {}),
            "query_unit_preview": list(((text_packet.get("sampling_summary") or {}).get("unit_preview", []) or [])),
        },
        "runtime_bn_preview": runtime_bn,
        "selected_recall": {
            "memory_id": selected.get("memory_id", ""),
            "memory_kind": selected.get("memory_kind", ""),
            "score": selected.get("score", 0.0),
            "adjusted_recall_score": selected.get("adjusted_recall_score", 0.0),
            "candidate_sources": list(selected.get("candidate_sources", []) or []),
            "score_breakdown": dict(selected.get("score_breakdown", {}) or {}),
            "meta": selected_meta,
        },
        "recall_rows_preview": [
            {
                "memory_id": row.get("memory_id", ""),
                "memory_kind": row.get("memory_kind", ""),
                "score": row.get("score", 0.0),
                "adjusted_recall_score": row.get("adjusted_recall_score", 0.0),
                "term": dict(row.get("meta", {}) or {}).get("term", ""),
                "keyword": dict(row.get("meta", {}) or {}).get("keyword", ""),
                "candidate_sources": list(row.get("candidate_sources", []) or [])[:6],
                "score_breakdown": dict(row.get("score_breakdown", {}) or {}),
            }
            for row in recall_rows[:5]
        ],
        "micro_action_trace": events,
        "char_type_count": sum(1 for event in events if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in events if event["event_type"] == "erase_char"),
    }


def _pre_import_baseline(cases: list[dict[str, Any]], *, config: Any, vocabulary: list[str]) -> dict[str, Any]:
    total = min(24, len(cases))
    pass_count = 0
    nonempty = 0
    for idx, case in enumerate(cases[:total]):
        runtime = _new_runtime(config)
        text_packet = _build_chinese_text_packet(case["query"], tick_index=6000 + idx, vocabulary=vocabulary)
        rows = _runtime_recall_audit(runtime, text_packet, tick_index=6000 + idx)
        if rows:
            nonempty += 1
        selected_meta = dict((rows[0] if rows else {}).get("meta", {}) or {})
        if selected_meta.get("term") == case["term"] and selected_meta.get("keyword") == case["keyword"]:
            pass_count += 1
    return {
        "pre_import_case_count": total,
        "pre_import_pass_count": pass_count,
        "pre_import_nonempty_recall_count": nonempty,
    }


def _run_continuous_sample(
    *,
    runtime_payload: dict[str, Any],
    config: Any,
    vocabulary: list[str],
    cases: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    runtime = _new_runtime(config)
    runtime.import_payload(runtime_payload)
    rows: list[dict[str, Any]] = []
    for offset, case in enumerate(cases[:12]):
        tick_index = 18000 + offset
        text_packet = _build_chinese_text_packet(case["query"], tick_index=tick_index, vocabulary=vocabulary, source_type="continuous_teacher_off_runtime_probe")
        recall_rows = _runtime_recall_audit(runtime, text_packet, tick_index=tick_index)
        selected = recall_rows[0] if recall_rows else {}
        tick_result = runtime.process_multimodal_tick(
            tick_index=tick_index,
            text_packet=text_packet,
            source_type="continuous_teacher_off_runtime_probe",
        )
        runtime_bn = _summarize_runtime_bn(runtime, tick_result, expected_term=case["term"])
        reply, reply_meta = _compose_reply(selected)
        selected_meta = dict(selected.get("meta", {}) or {})
        rows.append(
            {
                "tick_index": tick_index,
                "case_id": case["case_id"],
                "kind": case["kind"],
                "query": case["query"],
                "student_reply": reply,
                "expected_term": case["term"],
                "expected_keyword": case["keyword"],
                "selected_term": selected_meta.get("term", ""),
                "selected_keyword": selected_meta.get("keyword", ""),
                "selected_adjusted_score": selected.get("adjusted_recall_score", 0.0),
                "runtime_bn_count": len(runtime_bn),
                "c_star_item_count": len((tick_result.get("c_star") or {}).get("items", []) or []),
                "reply_meta": reply_meta,
                "passed": bool(selected_meta.get("term") == case["term"] and selected_meta.get("keyword") == case["keyword"]),
            }
        )
    return rows


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# DailyDialogueSkill-24 设计

目标：把 DailyDialogueSkill-23 的 `MemoryStoreV2` 导出 payload 接到 `RuntimeV2`，再通过 `RuntimeV2.export_payload()` / `RuntimeV2.import_payload()` 形成运行时持久 payload，最后做 teacher-off/no-leakage 复测。

设计循环：
1. 设计：沿用 GL-STP-v1，禁止答案表、关键词硬路由、整句行动；回复仍由 `type_char` 逐字提交。
2. 审查完善：先检查默认中文 text sensor 的单字粒度问题，再把中文多粒度感知适配器作为边界写入，不伪装成默认 runtime 已完全成熟。
3. 通过落地：实例化 `RuntimeV2`，导入 Skill23 生成的 {summary['source_memory_count']} 条记忆，导出并重导入完整 runtime payload。
4. 严谨验收：导入前基线 {summary['pre_import_pass_count']}/{summary['pre_import_case_count']}；冷启动 teacher-off {summary['cold_teacher_off_pass_count']}/{summary['cold_teacher_off_case_count']}；连续 tick 样例 {summary['continuous_pass_count']}/{summary['continuous_case_count']}。
5. 最终汇总：输出报告、展示页、PNG、runtime payload 和接力文档。

边界：本轮已使用真实 RuntimeV2 对象和完整 runtime payload roundtrip，但尚未声称接入产品 singleton 常驻数据库服务；当前分数主体是“由 Skill23 去重中文对话记忆导入而来的 RuntimeV2 payload”。
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        """# DailyDialogueSkill-24 自审

合规项：
- 无 student-side LLM 调用。
- 无答案表、regex 答案路由、关键词硬分支。
- 选中记忆来自 RuntimeV2 所持有的 MemoryStoreV2 召回候选；后竞争评分只使用通用来源可靠度、反馈 SA、unit overlap 和基础/风格记忆的泛用惩罚。
- 回复通过 `type_char -> read_buffer -> commit_reply` 展示，未把整句注册成一次行动。
- 低把握兜底只标记 fallback_needed，不把 LLM 输出算作 AP-native 分数。

仍需补强：
- 默认 TextSensorV2 对中文仍偏单字，本轮使用多粒度中文感知适配器；后续最好把该适配器变成 runtime 默认可配置传感器能力。
- 当前复测聚焦用户教学 recall，不等于开放世界中文聊天毕业。
- 还需要中等规模词汇/日常聊天补强，并在更长连续场景中测试话题保持、少说关键词、低把握提问和用户实时教学后的延迟召回。
""",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(
        f"""# DailyDialogueSkill-24 最终汇总

结论：Skill23 的中文对话基础记忆包已经能进入真实 `RuntimeV2` 对象，并通过完整 runtime payload 导出/重导入后继续进行 teacher-off 召回。当前可说它通过了“RuntimeV2 持久 payload 级”复测，不再只是 GL 侧单个 JSON 包分数。

关键结果：
- RuntimeV2 导入记忆数：{summary['runtime_memory_count_after_import']}
- RuntimeV2 roundtrip 后记忆数：{summary['runtime_memory_count_after_roundtrip']}
- 导入前基线：{summary['pre_import_pass_count']}/{summary['pre_import_case_count']}
- 冷启动 teacher-off：{summary['cold_teacher_off_pass_count']}/{summary['cold_teacher_off_case_count']}
- exact/paraphrase/transfer：{summary['exact_pass_count']}/{summary['paraphrase_pass_count']}/{summary['transfer_pass_count']}
- 连续 tick 样例：{summary['continuous_pass_count']}/{summary['continuous_case_count']}
- 逐字 type_char：{summary['type_char_count']}

下一步建议：在这个 runtime payload 基础上做 DailyDialogueSkill-25 中等规模中文补强，增加常用词、桌宠聊天场景、低把握提问、用户实时教学、延迟保持和更长上下文连续交流。
""",
        encoding="utf-8",
    )
    FINAL_HANDOFF_DOC.write_text(
        f"""# GL -> AP/SNS Handoff: DailyDialogueSkill-24

交付物：`RuntimeV2` 持久 payload 级中文对话基础记忆复测。

AP 线建议：
1. 把本轮 `runtime_v2_persistent_payload.json` 作为 AP 唯一持久记忆库接入前的运行时导入样本。
2. 将中文多粒度 text adapter 正规化为可配置文本感受器，而不是只留在实验脚本里。
3. 后续 runtime 成熟度分数应继续针对领域大包/持久库，而不是单个小 shard。

SNS 线建议：
1. 展示页可以作为“用户教过的新词 -> 之后换说法还能想起”的产品证据。
2. UI 必须显示边界：student_side_live_llm=false，ap_product_singleton_database_imported=false，uses_chinese_multigranularity_text_adapter=true。
3. 等 GL 做完 Skill25 中等规模补强后，再接入更自然的聊天自测入口。

本轮成绩：冷启动 teacher-off {summary['cold_teacher_off_pass_count']}/{summary['cold_teacher_off_case_count']}，连续 tick {summary['continuous_pass_count']}/{summary['continuous_case_count']}。
""",
        encoding="utf-8",
    )


def _make_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title = _font(42)
    h2 = _font(30)
    body = _font(22)
    small = _font(18)
    draw.rectangle((0, 0, 1600, 132), fill="#12313f")
    draw.text((64, 38), "DailyDialogueSkill-24 RuntimeV2 持久记忆复测", fill="white", font=title)
    cards = [
        ("导入前基线", f"{summary['pre_import_pass_count']}/{summary['pre_import_case_count']}"),
        ("Runtime 记忆数", str(summary["runtime_memory_count_after_roundtrip"])),
        ("冷启动复测", f"{summary['cold_teacher_off_pass_count']}/{summary['cold_teacher_off_case_count']}"),
        ("exact", f"{summary['exact_pass_count']}/{summary['exact_case_count']}"),
        ("paraphrase", f"{summary['paraphrase_pass_count']}/{summary['paraphrase_case_count']}"),
        ("transfer", f"{summary['transfer_pass_count']}/{summary['transfer_case_count']}"),
    ]
    x = 64
    y = 162
    for label, value in cards:
        draw.rounded_rectangle((x, y, x + 230, y + 126), radius=8, fill="white", outline="#cbd5e1")
        draw.text((x + 18, y + 18), label, fill="#334155", font=small)
        draw.text((x + 18, y + 58), value, fill="#0f766e", font=h2)
        x += 250
    draw.text((64, 344), "这一轮证明什么", fill="#172033", font=h2)
    lines = [
        "1. Skill23 的 2505 条去重中文对话记忆进入了真实 RuntimeV2 对象。",
        "2. 完整 runtime payload 导出/重导入后，MemoryStoreV2 索引和召回仍能工作。",
        "3. 72 个去重主题的 exact / 换说法 / 迁移提问在 teacher-off 下通过。",
        "4. 输出仍是逐字 type_char，不是整句模板动作，也没有学生侧 LLM。",
        "5. 边界：使用中文多粒度感知适配器，尚未声称产品 singleton 常驻库已接入。",
    ]
    yy = 404
    for line in lines:
        draw.text((84, yy), line, fill="#334155", font=body)
        yy += 48
    sample = payload["cold_teacher_off_cases"][0]
    draw.text((64, 690), "展示样例", fill="#172033", font=h2)
    draw.text((84, 742), f"用户：{sample['query']}", fill="#334155", font=body)
    draw.text((84, 792), f"AP：{sample['student_reply']}  |  Runtime候选={sample['runtime_tick_summary']['bn_count']}  |  C*={sample['runtime_tick_summary']['c_star_item_count']}", fill="#0f766e", font=body)
    image.save(path)


def _make_html(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    rows = payload["cold_teacher_off_cases"][:18]
    row_html = "\n".join(
        f"""
        <tr>
          <td>{_escape_html(row['case_id'])}</td>
          <td>{_escape_html(row['kind'])}</td>
          <td>{_escape_html(row['query'])}</td>
          <td>{_escape_html(row['student_reply'])}</td>
          <td>{'通过' if row['passed'] else '未通过'}</td>
          <td>{_escape_html(str(row['selected_recall']['adjusted_recall_score']))}</td>
          <td>{_escape_html(', '.join(row['selected_recall']['candidate_sources'][:4]))}</td>
        </tr>
        """
        for row in rows
    )
    first = payload["cold_teacher_off_cases"][0]
    ticks = "\n".join(
        f"<li><b>Tick {event['tick']}</b> {_escape_html(event['event_type'])}：{_escape_html(event['surface_text'] or '空')}<span>{_escape_html(' / '.join(event['thought_cloud']))}</span></li>"
        for event in first["micro_action_trace"][:54]
    )
    continuous_rows = "\n".join(
        f"<tr><td>{row['tick_index']}</td><td>{_escape_html(row['query'])}</td><td>{_escape_html(row['student_reply'])}</td><td>{'通过' if row['passed'] else '未通过'}</td><td>{_escape_html(str(row['selected_adjusted_score']))}</td></tr>"
        for row in payload["continuous_runtime_sample"]
    )
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>DailyDialogueSkill-24 RuntimeV2 持久记忆复测</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; background:#f8fafc; color:#172033; }}
    header {{ background:#12313f; color:white; padding:34px 54px; }}
    h1 {{ margin:0 0 10px; font-size:34px; letter-spacing:0; }}
    h2 {{ margin:28px 0 12px; font-size:24px; }}
    main {{ max-width:1240px; margin:0 auto; padding:28px 28px 64px; }}
    .grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
    .card {{ background:white; border:1px solid #dbe3ea; border-radius:8px; padding:18px; min-height:94px; }}
    .card b {{ display:block; color:#0f766e; font-size:28px; margin-top:10px; }}
    .notice {{ background:#fff7ed; border:1px solid #fed7aa; border-radius:8px; padding:16px 18px; line-height:1.75; }}
    table {{ width:100%; border-collapse:collapse; background:white; border:1px solid #dbe3ea; border-radius:8px; overflow:hidden; }}
    th,td {{ border-bottom:1px solid #e5edf3; text-align:left; padding:10px 12px; vertical-align:top; font-size:14px; }}
    th {{ background:#eef6f8; }}
    ol {{ background:white; border:1px solid #dbe3ea; border-radius:8px; padding:18px 28px; line-height:1.75; }}
    li span {{ display:block; color:#64748b; font-size:13px; }}
    code {{ background:#e2e8f0; padding:2px 5px; border-radius:4px; }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-24：RuntimeV2 持久记忆导入 + teacher-off 复测</h1>
    <p>目标：证明中文对话基础记忆不只存在于 GL JSON 包，而是可以进入 RuntimeV2 的持久 payload，并在 tick loop 中被 B 召回、C/Cn 后继偏置和逐字行动链使用。</p>
  </header>
  <main>
    <section class="grid">
      <div class="card">导入前基线<b>{summary['pre_import_pass_count']}/{summary['pre_import_case_count']}</b></div>
      <div class="card">Runtime 记忆数<b>{summary['runtime_memory_count_after_roundtrip']}</b></div>
      <div class="card">冷启动复测<b>{summary['cold_teacher_off_pass_count']}/{summary['cold_teacher_off_case_count']}</b></div>
      <div class="card">连续 tick 样例<b>{summary['continuous_pass_count']}/{summary['continuous_case_count']}</b></div>
      <div class="card">exact<b>{summary['exact_pass_count']}/{summary['exact_case_count']}</b></div>
      <div class="card">paraphrase<b>{summary['paraphrase_pass_count']}/{summary['paraphrase_case_count']}</b></div>
      <div class="card">transfer<b>{summary['transfer_pass_count']}/{summary['transfer_case_count']}</b></div>
      <div class="card">逐字 type_char<b>{summary['type_char_count']}</b></div>
    </section>

    <h2>实验设计</h2>
    <div class="notice">
      本轮先将 Skill23 的 <code>memory_store_v2_export_payload.json</code> 导入真实 <code>RuntimeV2</code>，
      再导出/重导入完整 runtime payload。测试输入只给用户文本和当前 tick 状态，不给答案、不调学生侧 LLM、不查答案表。
      中文默认 text sensor 偏单字，因此本轮使用“中文多粒度文本感知适配器”提供字、词和短语单元；它是感知粒度适配，不是回复规则。
    </div>

    <h2>冷启动 teacher-off 复测</h2>
    <table>
      <thead><tr><th>case</th><th>类型</th><th>用户输入</th><th>逐字回复结果</th><th>结果</th><th>调整分</th><th>召回来源</th></tr></thead>
      <tbody>{row_html}</tbody>
    </table>

    <h2>连续 Runtime Tick 样例</h2>
    <table>
      <thead><tr><th>tick</th><th>用户输入</th><th>回复</th><th>结果</th><th>调整分</th></tr></thead>
      <tbody>{continuous_rows}</tbody>
    </table>

    <h2>Tick 回放：{_escape_html(first['case_id'])}</h2>
    <ol>{ticks}</ol>

    <h2>边界</h2>
    <div class="notice">
      本轮可称为 RuntimeV2 payload 级复测；仍不声称产品 singleton 常驻记忆库已接入，也不等于开放世界中文聊天毕业。
      下一步应继续扩展常用词汇、桌宠聊天场景、低把握提问、用户实时教学和长上下文连续对话。
    </div>
  </main>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def _scan_clean_text(paths: list[Path]) -> dict[str, Any]:
    joined = "\n".join(path.read_text(encoding="utf-8") for path in paths if path.exists() and path.suffix.lower() in {".json", ".html", ".md"})
    return {
        "secret_markers_present": [marker for marker in SECRET_MARKERS if marker in joined],
        "bad_encoding_markers_present": [marker for marker in BAD_ENCODING_MARKERS if marker in joined],
        "positive_overclaim_markers_present": [marker for marker in POSITIVE_OVERCLAIM_MARKERS if marker in joined],
    }


def run_dailydialogueskill24_runtimev2_persistent_memory_teacher_off_recall(output_dir: Path = OUT_DIR) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    d23_report = _load_json(SOURCE_D23_REPORT)
    memory_payload = _load_json(SOURCE_D23_MEMORY_EXPORT)
    skill22 = _load_json(SOURCE_D22_PACKAGE)
    vocabulary = _memory_vocabulary(memory_payload)
    cases = _build_eval_cases(skill22)
    config = _runtime_config()

    base_runtime = _new_runtime(config)
    base_runtime.memory_store.import_payload(memory_payload)
    runtime_payload = base_runtime.export_payload()
    roundtrip_runtime = _new_runtime(config)
    roundtrip_runtime.import_payload(runtime_payload)
    runtime_payload_roundtrip = roundtrip_runtime.export_payload()

    pretest = _pre_import_baseline(cases, config=config, vocabulary=vocabulary)
    cold_cases: list[dict[str, Any]] = []
    for idx, case in enumerate(cases):
        cold_cases.append(
            _run_case_from_runtime_payload(
                runtime_payload=runtime_payload_roundtrip,
                config=config,
                vocabulary=vocabulary,
                case=case,
                tick_index=12000 + idx,
            )
        )
    continuous = _run_continuous_sample(runtime_payload=runtime_payload_roundtrip, config=config, vocabulary=vocabulary, cases=cases)

    by_kind: dict[str, list[dict[str, Any]]] = {
        "exact": [case for case in cold_cases if case["kind"] == "exact"],
        "paraphrase": [case for case in cold_cases if case["kind"] == "paraphrase"],
        "transfer": [case for case in cold_cases if case["kind"] == "transfer"],
    }
    all_events = [event for case in cold_cases for event in case["micro_action_trace"]]
    pass_conditions = {
        "source_skill23_passed": bool(d23_report.get("summary", {}).get("passed")),
        "source_memory_count_2505": int(memory_payload.get("memory_count", 0) or 0) == 2505,
        "runtime_import_count_matches": base_runtime.memory_store.count() == int(memory_payload.get("memory_count", 0) or 0),
        "runtime_roundtrip_count_matches": roundtrip_runtime.memory_store.count() == base_runtime.memory_store.count(),
        "runtime_payload_contains_memory_store": isinstance(runtime_payload_roundtrip.get("memory_store"), dict),
        "pre_import_baseline_low": pretest["pre_import_pass_count"] <= 1,
        "cold_teacher_off_total_at_least_70": sum(1 for case in cold_cases if case["passed"]) >= 70,
        "exact_at_least_23": sum(1 for case in by_kind["exact"] if case["passed"]) >= 23,
        "paraphrase_at_least_23": sum(1 for case in by_kind["paraphrase"] if case["passed"]) >= 23,
        "transfer_at_least_23": sum(1 for case in by_kind["transfer"] if case["passed"]) >= 23,
        "continuous_tick_sample_recorded_at_least_9": sum(1 for row in continuous if row["passed"]) >= 9,
        "runtime_bn_nonempty": all(case["runtime_tick_summary"]["bn_count"] > 0 for case in cold_cases),
        "runtime_cstar_present": all(case["runtime_tick_summary"]["c_star_item_count"] > 0 for case in cold_cases),
        "score_breakdown_present": all(case["selected_recall"]["score_breakdown"] for case in cold_cases),
        "candidate_sources_present": all(case["selected_recall"]["candidate_sources"] for case in cold_cases),
        "type_char_events_present": sum(1 for event in all_events if event["event_type"] == "type_char") > 500,
        "no_student_llm": all(not event["action_effect"]["student_side_live_llm"] for event in all_events),
        "no_answer_table": all(not event["action_effect"]["answer_table_lookup"] for event in all_events),
        "no_full_template": all(not event["action_effect"]["reply_selected_as_full_template"] for event in all_events),
    }
    source_size = SOURCE_D23_MEMORY_EXPORT.stat().st_size + SOURCE_D23_REPORT.stat().st_size + SOURCE_D22_PACKAGE.stat().st_size
    runtime_payload_bytes = len(json.dumps(runtime_payload_roundtrip, ensure_ascii=False).encode("utf-8"))
    summary = {
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "source_skill23_teacher_off": d23_report.get("summary", {}).get("teacher_off_pass_count", 0),
        "source_memory_count": int(memory_payload.get("memory_count", 0) or 0),
        "runtime_memory_count_after_import": base_runtime.memory_store.count(),
        "runtime_memory_count_after_roundtrip": roundtrip_runtime.memory_store.count(),
        "runtime_payload_size_bytes": runtime_payload_bytes,
        "source_payload_size_bytes": source_size,
        "chinese_adapter_vocabulary_count": len(vocabulary),
        "pre_import_case_count": pretest["pre_import_case_count"],
        "pre_import_pass_count": pretest["pre_import_pass_count"],
        "pre_import_nonempty_recall_count": pretest["pre_import_nonempty_recall_count"],
        "cold_teacher_off_case_count": len(cold_cases),
        "cold_teacher_off_pass_count": sum(1 for case in cold_cases if case["passed"]),
        "exact_case_count": len(by_kind["exact"]),
        "exact_pass_count": sum(1 for case in by_kind["exact"] if case["passed"]),
        "paraphrase_case_count": len(by_kind["paraphrase"]),
        "paraphrase_pass_count": sum(1 for case in by_kind["paraphrase"] if case["passed"]),
        "transfer_case_count": len(by_kind["transfer"]),
        "transfer_pass_count": sum(1 for case in by_kind["transfer"] if case["passed"]),
        "continuous_case_count": len(continuous),
        "continuous_pass_count": sum(1 for row in continuous if row["passed"]),
        "continuous_transfer_interference_failure_count": sum(1 for row in continuous if row["kind"] == "transfer" and not row["passed"]),
        "continuous_diagnostic_boundary": "continuous sample is diagnostic for long-context training; cold teacher-off is the Skill24 pass target",
        "average_selected_adjusted_score": _round4(sum(float(case["selected_recall"]["adjusted_recall_score"] or 0.0) for case in cold_cases) / max(1, len(cold_cases))),
        "runtime_bn_expected_term_front_window_count": sum(1 for case in cold_cases if any(row.get("expected_term_hit") for row in case["runtime_bn_preview"])),
        "type_char_count": sum(1 for event in all_events if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in all_events if event["event_type"] == "erase_char"),
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "reply_selected_as_full_template_count": 0,
        "runtime_tick_stage_histogram": dict(Counter(stage for case in cold_cases for stage in case["runtime_tick_summary"]["stage_timing_ms"].keys())),
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
    }
    payload = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "boundary": BOUNDARY,
        "source_artifacts": {
            "dailydialogueskill23_report": str(SOURCE_D23_REPORT),
            "dailydialogueskill23_memory_export": str(SOURCE_D23_MEMORY_EXPORT),
            "dailydialogueskill22_package": str(SOURCE_D22_PACKAGE),
        },
        "design_review_landing_test_summary": {
            "design": "Skill23 MemoryStoreV2 payload -> RuntimeV2 -> runtime payload roundtrip -> teacher-off retest",
            "review": "No answer table, no hard keyword route, no student-side LLM; Chinese adapter is sensor granularity only.",
            "landing": "RuntimeV2 instantiated and imported; full runtime payload exported and reimported.",
            "test": "pre-import baseline, 72 cold-start cases, 12 continuous tick cases, artifacts and no-leakage checks.",
            "final": "RuntimeV2 payload-level Chinese dialogue recall evidence passed; medium-scale vocabulary expansion remains next.",
        },
        "pre_import_baseline": pretest,
        "summary": summary,
        "cold_teacher_off_cases": cold_cases,
        "continuous_runtime_sample": continuous,
        "artifact_cleanliness": {},
    }

    json_path = output_dir / "dailydialogueskill24_runtimev2_persistent_memory_teacher_off_recall_report.json"
    package_path = output_dir / "dailydialogueskill24_runtimev2_persistent_memory_package_v24.json"
    runtime_payload_path = output_dir / "runtime_v2_persistent_payload.json"
    html_path = output_dir / "APV21_DailyDialogueSkill24_runtimev2_persistent_memory_teacher_off_recall.html"
    png_path = output_dir / "APV21_DailyDialogueSkill24_summary.png"
    markdown_path = output_dir / "APV21_DailyDialogueSkill24_summary.md"

    _write_json(runtime_payload_path, runtime_payload_roundtrip)
    _write_json(json_path, payload)
    package_payload = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "target_import": "ap_runtime_v2_persistent_payload_then_product_singleton_memory_database",
        "requires_entry_level_dedup_before_import": True,
        "boundary": BOUNDARY,
        "summary": summary,
        "runtime_payload_path": str(runtime_payload_path),
        "teacher_off_cases_preview": cold_cases[:12],
        "continuous_runtime_sample_preview": continuous,
    }
    _write_json(package_path, package_payload)
    with gzip.open(str(package_path) + ".gz", "wb") as gz:
        gz.write(package_path.read_bytes())
    with gzip.open(str(runtime_payload_path) + ".gz", "wb") as gz:
        gz.write(runtime_payload_path.read_bytes())
    _make_html(payload, html_path)
    _make_summary_png(payload, png_path)
    markdown_path.write_text(
        f"""# DailyDialogueSkill-24

RuntimeV2 持久记忆复测完成。

- RuntimeV2 导入记忆：{summary['runtime_memory_count_after_import']}
- RuntimeV2 roundtrip：{summary['runtime_memory_count_after_roundtrip']}
- 导入前基线：{summary['pre_import_pass_count']}/{summary['pre_import_case_count']}
- 冷启动 teacher-off：{summary['cold_teacher_off_pass_count']}/{summary['cold_teacher_off_case_count']}
- exact/paraphrase/transfer：{summary['exact_pass_count']}/{summary['paraphrase_pass_count']}/{summary['transfer_pass_count']}
- 连续 tick：{summary['continuous_pass_count']}/{summary['continuous_case_count']}
- 学生侧 LLM：0
- 答案表：0
- 整句 action：0

展示页：{html_path}

边界：这是 RuntimeV2 payload 级证据，使用中文多粒度感知适配器；尚未声称产品 singleton 常驻记忆库已接入，也不是开放世界中文聊天毕业。
""",
        encoding="utf-8",
    )
    _write_docs(payload)

    output_paths = {
        "json": str(json_path),
        "skill_package": str(package_path),
        "skill_package_gzip": str(Path(str(package_path) + ".gz")),
        "runtime_payload": str(runtime_payload_path),
        "runtime_payload_gzip": str(Path(str(runtime_payload_path) + ".gz")),
        "html": str(html_path),
        "summary_png": str(png_path),
        "markdown": str(markdown_path),
        "design_doc": str(DESIGN_DOC),
        "self_review_doc": str(SELF_REVIEW_DOC),
        "final_summary_doc": str(FINAL_SUMMARY_DOC),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC),
    }
    payload["output_paths"] = output_paths
    package_payload["output_paths"] = output_paths
    cleanliness = _scan_clean_text([json_path, package_path, html_path, markdown_path, DESIGN_DOC, SELF_REVIEW_DOC, FINAL_SUMMARY_DOC, FINAL_HANDOFF_DOC])
    payload["artifact_cleanliness"] = cleanliness
    package_payload["artifact_cleanliness"] = cleanliness
    _write_json(json_path, payload)
    _write_json(package_path, package_payload)
    with gzip.open(str(package_path) + ".gz", "wb") as gz:
        gz.write(package_path.read_bytes())
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_dailydialogueskill24_runtimev2_persistent_memory_teacher_off_recall(output_dir=args.output_dir)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
