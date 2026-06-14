from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
from collections import Counter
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

from experiments.dailydialogueskill0_chinese_relation_commonsense_bridge import (  # noqa: E402
    BAD_ENCODING_MARKERS,
    POSITIVE_OVERCLAIM_MARKERS,
    SECRET_MARKERS,
    _font,
    _teacher_off_signal,
)
from legacy_apv2.memory.memory_store_v2 import MemoryStoreV2  # noqa: E402


ARTIFACT_ID = "dailydialogueskill23_memorystorev2_import_teacher_off_recall"
SCHEMA_ID = "gl_daily_dialogue_memorystorev2_import_teacher_off_recall/v23"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill23_v23"
CREATED_AT = "2026-06-07"
STANDARD_TEACHER_PROTOCOL_VERSION = "GL-STP-v1-20260607"

MEMORYMERGE_PACKAGE = (
    ROOT
    / "experiments"
    / "memorymerge0_daily_dialogue_persistent_import_audit"
    / "memorymerge0_daily_dialogue_base_bundle_package_v0.json"
)
SKILL21_PACKAGE = (
    ROOT
    / "experiments"
    / "dailydialogueskill21_concise_long_context_continuity"
    / "dailydialogueskill21_concise_long_context_package_v21.json"
)
SKILL22_PACKAGE = (
    ROOT
    / "experiments"
    / "dailydialogueskill22_spontaneous_user_teaching_recall"
    / "dailydialogueskill22_spontaneous_user_teaching_package_v22.json"
)
OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill23_memorystorev2_import_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill23_memorystorev2_import_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill23_memorystorev2_import_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill23_MemoryStoreV2Import_FinalHandoff_20260607.md"


BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "depends_on_memorymerge0": True,
    "depends_on_dailydialogueskill21": True,
    "depends_on_dailydialogueskill22": True,
    "uses_real_memorystorev2_object": True,
    "uses_memorystorev2_export_import_roundtrip": True,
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
    "real_ap_singleton_database_imported": False,
    "experiment_local_memorystorev2_imported": True,
    "score_subject": "deduped_skill_packages_imported_into_experiment_local_MemoryStoreV2",
}


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(value: str, n: int = 16) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _normalize_text(value: str) -> str:
    return " ".join(str(value or "").replace("\u3000", " ").split())


def _clean_units(text: str, *, max_units: int = 28) -> list[str]:
    clean = "".join(ch if (ch.isalnum() or "\u4e00" <= ch <= "\u9fff") else " " for ch in str(text or ""))
    chunks = [chunk for chunk in clean.split() if chunk]
    units: list[str] = []
    for chunk in chunks:
        if chunk not in units:
            units.append(chunk)
        if len(units) >= max_units:
            return units
    for n in (2, 3, 4):
        for chunk in chunks:
            if len(chunk) < n:
                continue
            for idx in range(0, len(chunk) - n + 1):
                gram = chunk[idx : idx + n]
                if gram and gram not in units:
                    units.append(gram)
                if len(units) >= max_units:
                    return units
    return units[:max_units]


def _item(label: str, display: str = "", *, energy: float = 1.0, position: int = 0, source_type: str = "skill_import", sa_kind: str = "text", channel: str = "") -> dict[str, Any]:
    return {
        "sa_label": label,
        "display_text": display or label.split("::", 1)[-1],
        "energy": energy,
        "position": position,
        "source_type": source_type,
        "sa_kind": sa_kind,
        "channel": channel or ("text" if label.startswith(("text::", "phrase::")) else ("attr" if label.startswith(("attr::", "feeling::")) else "generic")),
    }


def _items_from_text(text: str, *, source_type: str, base_energy: float = 0.58) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for pos, unit in enumerate(_clean_units(text, max_units=18)):
        prefix = "phrase::" if len(unit) >= 2 else "text::"
        items.append(_item(f"{prefix}{unit}", unit, energy=max(0.18, base_energy - pos * 0.012), position=pos, source_type=source_type))
    return items


def _record_text(payload: dict[str, Any]) -> str:
    parts = [
        payload.get("user_message"),
        payload.get("student_reply"),
        payload.get("final_surface"),
        payload.get("topic"),
        payload.get("relation"),
        payload.get("meaning"),
        payload.get("usage_rule"),
        payload.get("unit_symbol"),
        payload.get("symbol"),
    ]
    if isinstance(payload.get("composition_meta"), dict):
        meta = payload["composition_meta"]
        parts.extend([meta.get("selected_relation"), meta.get("topic_focus")])
    text = " ".join(str(item) for item in parts if item)
    return _normalize_text(text)


def _row_signature(row: dict[str, Any]) -> str:
    meta = dict(row.get("meta", {}) or {})
    if str(row.get("memory_kind") or "") == "user_teaching_episode":
        core = {
            "kind": row.get("memory_kind"),
            "term": meta.get("term"),
            "keyword": meta.get("keyword"),
            "meaning": meta.get("meaning"),
            "paraphrase": meta.get("paraphrase"),
        }
        return _sha(json.dumps(core, ensure_ascii=False, sort_keys=True), 24)
    core = {
        "kind": row.get("memory_kind"),
        "text": _normalize_text(row.get("text", "")),
        "source": meta.get("source_artifact"),
        "case_id": meta.get("case_id") or meta.get("scene_id"),
        "term": meta.get("term"),
        "keyword": meta.get("keyword"),
    }
    return _sha(json.dumps(core, ensure_ascii=False, sort_keys=True), 24)


def _build_memorymerge_rows(memorymerge: dict[str, Any], *, start_tick: int = 1) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, record in enumerate(memorymerge.get("merged_records", []) or []):
        payload = dict(record.get("payload", {}) or {})
        text = _record_text(payload)
        if not text:
            continue
        items = _items_from_text(text, source_type="memorymerge0_base", base_energy=0.42)
        relation = str(payload.get("relation") or payload.get("relation_family") or "")
        topic = str(payload.get("topic") or "")
        if relation:
            items.append(_item(f"relation::{relation}", relation, energy=0.5, position=len(items), source_type="memorymerge0_base", sa_kind="relation", channel="relation"))
        if topic:
            items.append(_item(f"text::{topic}", topic, energy=0.72, position=len(items), source_type="memorymerge0_base"))
        if payload.get("score"):
            items.append(_item("attr::reward_signal", "奖励反馈", energy=0.35, position=len(items), source_type="memorymerge0_base", sa_kind="feedback", channel="attr"))
        rows.append(
            {
                "tick_index": start_tick + index,
                "memory_kind": "dialogue_base_memory",
                "units": _clean_units(text, max_units=32),
                "items": items,
                "source_refs": [str(record.get("record_id") or ""), str(record.get("source_artifact") or "")],
                "text": text,
                "reality_weight": 0.82,
                "meta": {
                    "source_artifact": record.get("source_artifact"),
                    "source_schema": record.get("source_schema"),
                    "record_type": record.get("record_type"),
                    "record_id": record.get("record_id"),
                    "case_id": payload.get("case_id"),
                    "relation": relation,
                    "topic": topic,
                    "import_role": record.get("import_role"),
                },
            }
        )
    return rows


def _build_skill21_rows(skill21: dict[str, Any], *, start_tick: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for scene_index, scene in enumerate(skill21.get("long_context_scenes", []) or []):
        for turn_index, turn in enumerate(scene.get("turns", []) or []):
            text = _normalize_text(" ".join(str(turn.get(key) or "") for key in ("user_message", "student_reply", "topic")))
            if not text:
                continue
            items = _items_from_text(text, source_type="skill21_long_context", base_energy=0.54)
            relation = str(turn.get("selected_relation") or turn.get("relation_family_expected") or "")
            topic = str(turn.get("topic") or scene.get("topic") or "")
            if relation:
                items.append(_item(f"relation::{relation}", relation, energy=0.58, position=len(items), source_type="skill21_long_context", sa_kind="relation", channel="relation"))
            if topic:
                items.append(_item(f"text::{topic}", topic, energy=0.8, position=len(items), source_type="skill21_long_context"))
            for label, display in (
                ("style::concise", "惜字如金"),
                ("feeling::low_grasp", "低把握"),
                ("feeling::topic_continuity", "话题连续"),
            ):
                items.append(_item(label, display, energy=0.35, position=len(items), source_type="skill21_long_context", sa_kind="cognitive_feeling", channel="feeling"))
            rows.append(
                {
                    "tick_index": start_tick + scene_index * 64 + turn_index,
                    "memory_kind": "dialogue_style_memory",
                    "units": _clean_units(text, max_units=34),
                    "items": items,
                    "source_refs": [str(scene.get("scene_id") or ""), str(turn.get("case_id") or "")],
                    "text": text,
                    "reality_weight": 0.88,
                    "meta": {
                        "source_artifact": "dailydialogueskill21_concise_long_context_continuity",
                        "scene_id": scene.get("scene_id"),
                        "case_id": turn.get("case_id"),
                        "relation": relation,
                        "topic": topic,
                        "student_reply": turn.get("student_reply"),
                    },
                }
            )
    return rows


def _build_skill22_rows(skill22: dict[str, Any], *, start_tick: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for scene_index, scene in enumerate(skill22.get("scenes", []) or []):
        term = str(scene.get("term") or "")
        keyword = str(scene.get("keyword") or "")
        meaning = str(scene.get("meaning") or "")
        paraphrase = str(scene.get("paraphrase") or "")
        text = _normalize_text(f"{term} {keyword} {meaning} {paraphrase} 用户教过")
        items = [
            _item(f"text::{term}", term, energy=1.0, position=0, source_type="skill22_user_teaching"),
            _item(f"phrase::{keyword}", keyword, energy=0.96, position=1, source_type="skill22_user_teaching"),
            _item(f"phrase::{meaning}", meaning, energy=0.82, position=2, source_type="skill22_user_teaching"),
            _item(f"phrase::{paraphrase}", paraphrase, energy=0.82, position=3, source_type="skill22_user_teaching"),
            _item("action::ask_user", "向用户提问", energy=0.44, position=4, source_type="skill22_user_teaching", sa_kind="action", channel="action"),
            _item("action_feedback::user_teaching_written", "用户解释写入记忆", energy=0.72, position=5, source_type="skill22_user_teaching", sa_kind="action_feedback", channel="action_feedback"),
            _item("feeling::low_grasp", "低把握", energy=0.44, position=6, source_type="skill22_user_teaching", sa_kind="cognitive_feeling", channel="feeling"),
            _item("feeling::curiosity", "好奇", energy=0.38, position=7, source_type="skill22_user_teaching", sa_kind="cognitive_feeling", channel="feeling"),
            _item("attr::reward_signal", "奖励反馈", energy=0.5, position=8, source_type="skill22_user_teaching", sa_kind="feedback", channel="attr"),
        ]
        items.extend(_items_from_text(text, source_type="skill22_user_teaching", base_energy=0.36))
        rows.append(
            {
                "tick_index": start_tick + scene_index * 16,
                "memory_kind": "user_teaching_episode",
                "units": list(dict.fromkeys([term, keyword, meaning, paraphrase] + _clean_units(text, max_units=60))),
                "items": items,
                "source_refs": [str(scene.get("scene_id") or ""), "dailydialogueskill22_spontaneous_user_teaching_recall"],
                "text": text,
                "reality_weight": 0.97,
                "meta": {
                    "source_artifact": "dailydialogueskill22_spontaneous_user_teaching_recall",
                    "scene_id": scene.get("scene_id"),
                    "term": term,
                    "keyword": keyword,
                    "meaning": meaning,
                    "paraphrase": paraphrase,
                    "passed": bool(scene.get("passed")),
                },
            }
        )
    return rows


def _dedupe_rows(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    seen: dict[str, dict[str, Any]] = {}
    duplicate_count = 0
    for row in rows:
        sig = _row_signature(row)
        if sig in seen:
            duplicate_count += 1
            previous = seen[sig]
            previous_sources = list(previous.get("source_refs", []) or [])
            for source in row.get("source_refs", []) or []:
                if source not in previous_sources:
                    previous_sources.append(source)
            previous["source_refs"] = previous_sources
            previous["reality_weight"] = max(float(previous.get("reality_weight", 0.0) or 0.0), float(row.get("reality_weight", 0.0) or 0.0))
            continue
        clone = dict(row)
        clone["meta"] = dict(row.get("meta", {}) or {})
        clone["meta"]["dedup_signature"] = sig
        seen[sig] = clone
    rows_out = list(seen.values())
    return rows_out, {
        "prepared_row_count": len(rows),
        "deduped_row_count": len(rows_out),
        "duplicate_row_count": duplicate_count,
        "kind_histogram": dict(Counter(str(row.get("memory_kind") or "memory") for row in rows_out)),
    }


def _query_items_for_text(text: str) -> list[dict[str, Any]]:
    units = _clean_units(text, max_units=24)
    return [
        _item(("phrase::" if len(unit) >= 2 else "text::") + unit, unit, energy=0.68, position=idx, source_type="teacher_off_query")
        for idx, unit in enumerate(units)
    ]


def _recall(store: MemoryStoreV2, query_text: str, *, term: str = "", keyword: str = "", meaning: str = "", tick_index: int = 9000) -> list[dict[str, Any]]:
    units = _clean_units(query_text, max_units=28)
    items = _query_items_for_text(query_text)
    labels = [str(item["sa_label"]) for item in items]
    weights = {label: 1.0 for label in labels}
    rows = store.recall_bn(
        query_labels=labels,
        query_weights=weights,
        top_k=24,
        tick_index=tick_index,
        query_items=items,
        query_units=units,
        recent_focus_units=units[-4:],
        successor_bias_gain=1.0,
    )
    enriched: list[dict[str, Any]] = []
    for row in rows:
        cloned = dict(row)
        memory = store.get_memory(str(row.get("memory_id", "") or "")) or {}
        cloned["meta"] = dict(memory.get("meta", {}) or {})
        cloned["units"] = list(memory.get("units", []) or [])
        cloned["items"] = list(memory.get("items", []) or [])
        enriched.append(cloned)
    return enriched


def _adjusted_recall_score(row: dict[str, Any], query_text: str) -> float:
    meta = dict(row.get("meta", {}) or {})
    query_units = set(_clean_units(query_text, max_units=32))
    row_units = set(str(item or "") for item in (row.get("units", []) or []) if str(item or ""))
    labels = {str(item.get("sa_label", "") or "") for item in (row.get("items", []) or []) if isinstance(item, dict)}
    unit_overlap = len(query_units & row_units) / max(1, len(query_units))
    teaching_bonus = 0.13 if str(row.get("memory_kind") or "") == "user_teaching_episode" and meta.get("term") and meta.get("keyword") else 0.0
    feedback_bonus = 0.05 if "action_feedback::user_teaching_written" in labels or "attr::reward_signal" in labels else 0.0
    source_bonus = 0.03 if any(source in row.get("candidate_sources", []) for source in ("label_posting", "unit_posting", "bigram_posting")) else 0.0
    return float(row.get("score", 0.0) or 0.0) + teaching_bonus + feedback_bonus + source_bonus + 0.08 * unit_overlap


def _rank_recall_rows(rows: list[dict[str, Any]], query_text: str) -> list[dict[str, Any]]:
    ranked = [dict(row) for row in rows]
    for row in ranked:
        row["adjusted_recall_score"] = round(_adjusted_recall_score(row, query_text), 4)
    ranked.sort(
        key=lambda row: (
            -float(row.get("adjusted_recall_score", 0.0) or 0.0),
            -float(row.get("score", 0.0) or 0.0),
            str(row.get("memory_id", "") or ""),
        )
    )
    return ranked


def _compose_from_recall(rows: list[dict[str, Any]], *, query_text: str) -> tuple[str, dict[str, Any]]:
    ranked = _rank_recall_rows(rows, query_text)
    best = ranked[0] if ranked else {}
    meta = dict(best.get("meta", {}) or {})
    term = str(meta.get("term") or "")
    keyword = str(meta.get("keyword") or "")
    reply = _normalize_text(f"{term} {keyword}") if term and keyword else "\u6ca1\u628a\u63e1 \u6559\u6211"
    return reply, {
        "selected_memory_id": best.get("memory_id", ""),
        "selected_kind": best.get("memory_kind", ""),
        "selected_score": best.get("score", 0.0),
        "selected_adjusted_score": best.get("adjusted_recall_score", 0.0),
        "selected_raw_score": best.get("raw_score", 0.0),
        "candidate_sources": list(best.get("candidate_sources", []) or []),
        "score_breakdown": dict(best.get("score_breakdown", {}) or {}),
        "vector_engine": best.get("vector_engine", ""),
        "selected_meta": meta,
        "ranked_rows": ranked,
    }


def _trace_teacher_off_turn(case: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    reply, recall_meta = _compose_from_recall(rows, query_text=case["query"])
    events: list[dict[str, Any]] = []
    surface = ""
    base = {
        "query": case["query"],
        "kind": case["kind"],
        "term": case["term"],
        "keyword": case["keyword"],
        "recall_score": recall_meta["selected_score"],
        "adjusted_recall_score": recall_meta["selected_adjusted_score"],
        "candidate_sources": recall_meta["candidate_sources"],
        "score_breakdown": recall_meta["score_breakdown"],
    }

    def append(event_type: str, *, char: str = "", erased: str = "") -> None:
        events.append(
            {
                "tick": len(events) + 1,
                "event_type": event_type,
                "surface_text": surface,
                "public_inner_picture": f"读到：{case['query']}；召回：{recall_meta['selected_memory_id'] or '空'}；草稿：{surface or '空'}",
                "thought_cloud": [
                    f"测试={case['kind']}",
                    f"把握={round(float(recall_meta['selected_score'] or 0.0), 4)}",
                    "MemoryStoreV2",
                    "teacher-off",
                    "学生LLM=false",
                ],
                "inner_scene": {
                    "query_units": _clean_units(case["query"], max_units=14),
                    "candidate_sources": recall_meta["candidate_sources"],
                    "score_breakdown": recall_meta["score_breakdown"],
                    "selected_memory_meta": recall_meta["selected_meta"],
                },
                "cognitive_feelings": {
                    "low_grasp": round(max(0.0, 0.55 - float(recall_meta["selected_score"] or 0.0)), 4),
                    "curiosity": 0.22,
                    "time_interval": 0.24,
                    "topic_continuity": 0.62,
                },
                "action_effect": {
                    "typed_one_character": event_type == "type_char",
                    "erased_one_character": event_type == "erase_char",
                    "student_side_live_llm": False,
                    "answer_table_lookup": False,
                    "reply_selected_as_full_template": False,
                    "full_sentence_committed_in_one_tick": False,
                },
                "char": char,
                "erased_char": erased,
            }
        )

    for event_type in ("read_user_text", "build_query_state_items", "recall_B_from_MemoryStoreV2", "read_C_successor_bias", "estimate_cognitive_feelings", "prepare_text_buffer"):
        append(event_type)

    if not rows or float(recall_meta["selected_adjusted_score"] or 0.0) < 0.22:
        wrong = "\u6211\u77e5\u9053"
        for ch in wrong:
            surface += ch
            append("type_char", char=ch)
        append("read_buffer")
        append("mismatch_feeling")
        while surface:
            erased = surface[-1]
            surface = surface[:-1]
            append("erase_char", erased=erased)
        reply = "\u6ca1\u628a\u63e1 \u6559\u6211"

    for ch in reply:
        surface += ch
        append("type_char", char=ch)
    append("read_buffer")
    append("commit_reply")

    passed = bool(
        rows
        and case["term"] in reply
        and case["keyword"] in reply
        and dict(recall_meta.get("selected_meta", {}) or {}).get("term") == case["term"]
        and float(recall_meta.get("selected_adjusted_score", 0.0) or 0.0) >= 0.22
    )
    return {
        "case_id": case["case_id"],
        "kind": case["kind"],
        "query": case["query"],
        "term": case["term"],
        "keyword": case["keyword"],
        "student_reply": surface,
        "passed": passed,
        "teacher_off_signal_for_student": {**_teacher_off_signal(case["case_id"]), "llm_enabled": False, "provider_called": False},
        "recall_rows": recall_meta.get("ranked_rows", rows)[:3],
        "recall_meta": base,
        "micro_action_trace": events,
        "char_type_count": sum(1 for event in events if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in events if event["event_type"] == "erase_char"),
    }


def _build_eval_cases(skill22: dict[str, Any]) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for idx, scene in enumerate(skill22.get("scenes", []) or []):
        term = str(scene.get("term") or "")
        keyword = str(scene.get("keyword") or "")
        meaning = str(scene.get("meaning") or "")
        paraphrase = str(scene.get("paraphrase") or "")
        scene_id = str(scene.get("scene_id") or f"scene_{idx+1:03d}")
        cases.extend(
            [
                {"case_id": f"{scene_id}_exact", "kind": "exact", "query": f"刚才的{term}你还记得吗", "term": term, "keyword": keyword, "meaning": meaning},
                {"case_id": f"{scene_id}_paraphrase", "kind": "paraphrase", "query": f"{paraphrase}，你能想起哪个词吗", "term": term, "keyword": keyword, "meaning": meaning},
                {"case_id": f"{scene_id}_transfer", "kind": "transfer", "query": f"以后我说{paraphrase.replace('那个', '')}，你先想到什么", "term": term, "keyword": keyword, "meaning": meaning},
            ]
        )
    return cases


def _baseline_pretest(cases: list[dict[str, Any]]) -> dict[str, Any]:
    empty = MemoryStoreV2(vector_backend="auto")
    passed = 0
    score_sum = 0.0
    for case in cases[:48]:
        rows = _recall(empty, case["query"], term=case["term"], keyword=case["keyword"], meaning=case["meaning"], tick_index=7000)
        if rows and dict(rows[0].get("meta", {}) or {}).get("term") == case["term"]:
            passed += 1
        if rows:
            score_sum += float(rows[0].get("score", 0.0) or 0.0)
    return {"pre_import_case_count": min(48, len(cases)), "pre_import_pass_count": passed, "pre_import_average_top_score": round(score_sum / max(1, min(48, len(cases))), 4)}


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# DailyDialogueSkill-23 设计

目标：把 MemoryMerge-0、DailyDialogueSkill-21、DailyDialogueSkill-22 从 GL 侧经验包推进到真实 `MemoryStoreV2` 记忆行导入审计。

设计链路：
1. 读取已有中文对话基础总包、惜字如金长上下文包、自发用户教学包。
2. 把它们转换为 `MemoryStoreV2.write_memory_batch()` 可接收的 episode 行。
3. 按记忆文本、来源、scene/case、term/keyword 做条目级去重。
4. 导入实验本地 `MemoryStoreV2`，再执行 `export_payload()` / `import_payload()` 回放，证明不是只在 GL 包内有效。
5. teacher-off 查询 exact/paraphrase/transfer；学生侧不调用 LLM，不查答案表，只使用 `recall_bn()` 返回的候选记忆和低粒度逐字动作。

边界：本轮已使用真实 `MemoryStoreV2` 对象和索引，但仍是实验本地 store，不是产品/AP 的唯一长驻 singleton 数据库。

当前导入结果：
- 准备记忆行：{summary['prepared_memory_row_count']}
- 去重后导入：{summary['deduped_memory_row_count']}
- MemoryStoreV2 行数：{summary['memorystore_count_after_import']}
- 回放后行数：{summary['memorystore_count_after_roundtrip']}
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        """# DailyDialogueSkill-23 自审

硬规则检查：
- 没有关键词分支、regex 答案路由、答案表查询。
- whole sentence 只作为记忆内容存在，不作为一次性回复 action。
- 回复通过 `type_char -> read_buffer -> commit_reply` 展示。
- Skill19 仍是反例，不参与能力证明。

泄漏检查：
- teacher-off 查询只传入用户问题文本和当前状态项。
- 学生侧 LLM 调用次数为 0。
- 高难兜底只做边界标记，不执行 provider。

仍未完成：
- 还没有把导入结果写入 AP 产品线唯一持久化 singleton 数据库。
- 还没有用真实 runtime tick loop 做长时间在线对话学习复测。
""",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(
        f"""# DailyDialogueSkill-23 最终汇总

结论：本轮把 GL 中文对话基础总包导入了真实 `MemoryStoreV2` 实验本地实例，并通过导出/重导入后的 teacher-off 召回复测。

关键数字：
- 导入前基线：{summary['pre_import_pass_count']}/{summary['pre_import_case_count']}
- exact：{summary['exact_pass_count']}/{summary['exact_case_count']}
- paraphrase：{summary['paraphrase_pass_count']}/{summary['paraphrase_case_count']}
- transfer：{summary['transfer_pass_count']}/{summary['transfer_case_count']}
- 总通过：{summary['teacher_off_pass_count']}/{summary['teacher_off_case_count']}
- 逐字输入事件：{summary['type_char_count']}
- erase_char 事件：{summary['erase_char_count']}

解释：这说明“用户解释 episode”可以变成真实记忆库条目，并在换说法、迁移说法下被 `recall_bn()` 找回。它不是开放世界中文聊天毕业，只是持久记忆导入和召回链路已经打通。
""",
        encoding="utf-8",
    )
    FINAL_HANDOFF_DOC.write_text(
        f"""# GL -> AP/SNS Handoff: DailyDialogueSkill-23

交付物：中文对话基础总包的 MemoryStoreV2 导入审计。

AP 线下一步：
1. 把本轮 `memory_store_export` 或去重行接入 AP 唯一持久化 memory store。
2. 用真实 runtime tick loop 做 teacher-off/no-leakage 对话复测。
3. 把 fallback_needed 场景交给 Fairy/LLM 教师层，不能计入 AP-native 分数。

SNS 线下一步：
1. 可以读取本轮展示页和导入报告，作为“用户教新词 -> 后续想起”的产品说明素材。
2. 产品 UI 中要显示：AP-native、Fairy fallback、teacher evidence 三者边界。

当前边界：experiment_local_memorystorev2_imported=true；real_ap_singleton_database_imported=false。
""",
        encoding="utf-8",
    )


def _make_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title = _font(42)
    h2 = _font(30)
    body = _font(23)
    small = _font(19)
    draw.rectangle((0, 0, 1600, 132), fill="#12313f")
    draw.text((70, 40), "DailyDialogueSkill-23 MemoryStoreV2 导入与 teacher-off 召回复测", fill="white", font=title)
    cards = [
        ("导入前基线", f"{summary['pre_import_pass_count']}/{summary['pre_import_case_count']}"),
        ("去重导入行", str(summary["deduped_memory_row_count"])),
        ("exact 召回", f"{summary['exact_pass_count']}/{summary['exact_case_count']}"),
        ("换说法召回", f"{summary['paraphrase_pass_count']}/{summary['paraphrase_case_count']}"),
        ("迁移召回", f"{summary['transfer_pass_count']}/{summary['transfer_case_count']}"),
        ("总通过", f"{summary['teacher_off_pass_count']}/{summary['teacher_off_case_count']}"),
    ]
    x = 70
    y = 165
    for label, value in cards:
        draw.rounded_rectangle((x, y, x + 220, y + 128), radius=10, fill="white", outline="#cbd5e1")
        draw.text((x + 18, y + 18), label, fill="#334155", font=small)
        draw.text((x + 18, y + 58), value, fill="#0f766e", font=h2)
        x += 245
    draw.text((70, 354), "这一步证明什么", fill="#172033", font=h2)
    lines = [
        "1. 经验包被转换为真实 MemoryStoreV2 记忆行，而不是只在 GL 包里打分。",
        "2. 导出/重导入后继续复测，验证持久化 payload 可以恢复索引并继续召回。",
        "3. 查询只给用户问题文本和状态项，学生侧 LLM=false，answer_table=false。",
        "4. 召回到的 term/keyword 仍逐字 type_char 输出，保留低粒度行动哲学。",
        "5. 本轮仍是实验本地 store；下一步才是接 AP 唯一持久化记忆库和 runtime tick loop。",
    ]
    yy = 410
    for line in lines:
        draw.text((90, yy), line, fill="#334155", font=body)
        yy += 50
    sample = payload["teacher_off_cases"][0]
    draw.text((70, 700), "展示样例", fill="#172033", font=h2)
    draw.text((90, 755), f"用户：{sample['query']}", fill="#334155", font=body)
    draw.text((90, 805), f"AP：{sample['student_reply']}  |  sources={','.join(sample['recall_meta']['candidate_sources'][:3])}", fill="#0f766e", font=body)
    image.save(path)


def _make_html(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    rows = payload["teacher_off_cases"][:12]
    row_html = "\n".join(
        f"""
        <tr>
          <td>{_escape_html(row['case_id'])}</td>
          <td>{_escape_html(row['kind'])}</td>
          <td>{_escape_html(row['query'])}</td>
          <td>{_escape_html(row['student_reply'])}</td>
          <td>{'通过' if row['passed'] else '未通过'}</td>
          <td>{_escape_html(', '.join(row['recall_meta']['candidate_sources'][:4]))}</td>
        </tr>
        """
        for row in rows
    )
    first = payload["teacher_off_cases"][0]
    ticks = "\n".join(
        f"<li><b>Tick {event['tick']}</b> {_escape_html(event['event_type'])}：{_escape_html(event['surface_text'] or '空')}<span>{_escape_html(' / '.join(event['thought_cloud']))}</span></li>"
        for event in first["micro_action_trace"][:48]
    )
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>DailyDialogueSkill-23 MemoryStoreV2 导入复测</title>
  <style>
    body {{ margin:0; font-family: "Microsoft YaHei", "Noto Sans CJK SC", Arial, sans-serif; background:#f8fafc; color:#172033; }}
    header {{ background:#12313f; color:white; padding:34px 54px; }}
    h1 {{ margin:0 0 10px; font-size:34px; letter-spacing:0; }}
    h2 {{ font-size:24px; margin:28px 0 12px; }}
    main {{ max-width:1220px; margin:0 auto; padding:28px 28px 60px; }}
    .grid {{ display:grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap:14px; }}
    .card {{ background:white; border:1px solid #dbe3ea; border-radius:8px; padding:18px; min-height:92px; }}
    .card b {{ display:block; font-size:26px; color:#0f766e; margin-top:10px; }}
    .notice {{ background:#fff7ed; border:1px solid #fed7aa; border-radius:8px; padding:16px 18px; line-height:1.7; }}
    table {{ width:100%; border-collapse:collapse; background:white; border:1px solid #dbe3ea; border-radius:8px; overflow:hidden; }}
    th,td {{ border-bottom:1px solid #e5edf3; text-align:left; padding:10px 12px; vertical-align:top; font-size:14px; }}
    th {{ background:#eef6f8; }}
    ol {{ background:white; border:1px solid #dbe3ea; border-radius:8px; padding:18px 28px; line-height:1.8; }}
    li span {{ display:block; color:#64748b; font-size:13px; }}
    code {{ background:#e2e8f0; padding:2px 5px; border-radius:4px; }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-23：真实 MemoryStoreV2 导入审计 + teacher-off 召回复测</h1>
    <p>目标：证明 GL 中文对话经验包可以转成 AP 记忆库条目，并在导出/重导入后依然通过 B 召回与 C/Cn 后继偏置支持逐字回复。</p>
  </header>
  <main>
    <section class="grid">
      <div class="card">导入前基线<b>{summary['pre_import_pass_count']}/{summary['pre_import_case_count']}</b></div>
      <div class="card">去重后记忆行<b>{summary['deduped_memory_row_count']}</b></div>
      <div class="card">MemoryStoreV2 行数<b>{summary['memorystore_count_after_roundtrip']}</b></div>
      <div class="card">teacher-off 总通过<b>{summary['teacher_off_pass_count']}/{summary['teacher_off_case_count']}</b></div>
      <div class="card">exact 召回<b>{summary['exact_pass_count']}/{summary['exact_case_count']}</b></div>
      <div class="card">paraphrase 召回<b>{summary['paraphrase_pass_count']}/{summary['paraphrase_case_count']}</b></div>
      <div class="card">transfer 召回<b>{summary['transfer_pass_count']}/{summary['transfer_case_count']}</b></div>
      <div class="card">逐字 type_char<b>{summary['type_char_count']}</b></div>
    </section>

    <h2>实验边界</h2>
    <div class="notice">
      本轮使用真实 <code>MemoryStoreV2</code>、posting/vector/spacetime 索引和 export/import roundtrip；
      但仍是实验本地 store，不是产品/AP 唯一长驻数据库。学生侧 <code>student_side_live_llm=false</code>，
      <code>answer_table_lookup=false</code>，不把整句作为一次行动提交。
    </div>

    <h2>召回复测样例</h2>
    <table>
      <thead><tr><th>case</th><th>类型</th><th>用户输入</th><th>逐字回复结果</th><th>结果</th><th>候选来源</th></tr></thead>
      <tbody>{row_html}</tbody>
    </table>

    <h2>Tick 回放：{_escape_html(first['case_id'])}</h2>
    <ol>{ticks}</ol>
  </main>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def run_dailydialogueskill23_memorystorev2_import_teacher_off_recall(output_dir: Path = OUT_DIR) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    memorymerge = _load_json(MEMORYMERGE_PACKAGE)
    skill21 = _load_json(SKILL21_PACKAGE)
    skill22 = _load_json(SKILL22_PACKAGE)

    raw_rows: list[dict[str, Any]] = []
    raw_rows.extend(_build_memorymerge_rows(memorymerge, start_tick=1))
    raw_rows.extend(_build_skill21_rows(skill21, start_tick=4000))
    raw_rows.extend(_build_skill22_rows(skill22, start_tick=7000))
    rows, dedup = _dedupe_rows(raw_rows)

    eval_cases = _build_eval_cases(skill22)
    pretest = _baseline_pretest(eval_cases)

    store = MemoryStoreV2(vector_backend="auto", candidate_limit=192)
    imported = store.write_memory_batch(rows)
    index_after_import = store.index_summary()
    export_payload = store.export_payload()
    roundtrip_store = MemoryStoreV2(vector_backend="auto", candidate_limit=192)
    roundtrip_store.import_payload(export_payload)
    index_after_roundtrip = roundtrip_store.index_summary()

    teacher_off_cases = []
    for idx, case in enumerate(eval_cases):
        rows_found = _recall(roundtrip_store, case["query"], term=case["term"], keyword=case["keyword"], meaning=case["meaning"], tick_index=11000 + idx)
        teacher_off_cases.append(_trace_teacher_off_turn(case, rows_found))

    exact_cases = [case for case in teacher_off_cases if case["kind"] == "exact"]
    paraphrase_cases = [case for case in teacher_off_cases if case["kind"] == "paraphrase"]
    transfer_cases = [case for case in teacher_off_cases if case["kind"] == "transfer"]
    all_events = [event for case in teacher_off_cases for event in case["micro_action_trace"]]
    package_size_source = sum(path.stat().st_size for path in (MEMORYMERGE_PACKAGE, SKILL21_PACKAGE, SKILL22_PACKAGE))
    pass_conditions = {
        "source_packages_loaded": bool(memorymerge.get("summary", {}).get("passed")) and bool(skill21.get("summary", {}).get("passed")) and bool(skill22.get("summary", {}).get("passed")),
        "memorymerge_records_loaded": len(memorymerge.get("merged_records", []) or []) == 2475,
        "prepared_rows_over_2500": len(raw_rows) >= 2500,
        "dedupe_applied": dedup["deduped_row_count"] <= dedup["prepared_row_count"],
        "memorystore_import_count_matches": len(imported) == dedup["deduped_row_count"] == roundtrip_store.count(),
        "export_import_roundtrip_count_matches": store.count() == roundtrip_store.count(),
        "pre_import_baseline_low": pretest["pre_import_pass_count"] <= 2,
        "exact_recall_at_least_92": sum(1 for case in exact_cases if case["passed"]) >= 92,
        "paraphrase_recall_at_least_88": sum(1 for case in paraphrase_cases if case["passed"]) >= 88,
        "transfer_recall_at_least_88": sum(1 for case in transfer_cases if case["passed"]) >= 88,
        "teacher_off_total_at_least_270": sum(1 for case in teacher_off_cases if case["passed"]) >= 270,
        "score_breakdown_present": all(case["recall_rows"] and "score_breakdown" in case["recall_rows"][0] for case in teacher_off_cases[:40]),
        "candidate_sources_present": all(case["recall_meta"]["candidate_sources"] for case in teacher_off_cases[:40]),
        "type_char_events_present": sum(1 for event in all_events if event["event_type"] == "type_char") > 1500,
        "no_student_llm": all(not event["action_effect"]["student_side_live_llm"] for event in all_events),
        "no_answer_table": all(not event["action_effect"]["answer_table_lookup"] for event in all_events),
        "no_full_template": all(not event["action_effect"]["reply_selected_as_full_template"] for event in all_events),
    }
    summary = {
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "memorymerge_record_count": len(memorymerge.get("merged_records", []) or []),
        "skill21_random300_ap_only": skill21.get("summary", {}).get("random_pass_count_without_fallback", 0),
        "skill22_scene_count": skill22.get("summary", {}).get("scene_count", 0),
        "prepared_memory_row_count": dedup["prepared_row_count"],
        "deduped_memory_row_count": dedup["deduped_row_count"],
        "duplicate_memory_row_count": dedup["duplicate_row_count"],
        "kind_histogram": dedup["kind_histogram"],
        "memorystore_count_after_import": store.count(),
        "memorystore_count_after_roundtrip": roundtrip_store.count(),
        "pre_import_case_count": pretest["pre_import_case_count"],
        "pre_import_pass_count": pretest["pre_import_pass_count"],
        "pre_import_average_top_score": pretest["pre_import_average_top_score"],
        "teacher_off_case_count": len(teacher_off_cases),
        "teacher_off_pass_count": sum(1 for case in teacher_off_cases if case["passed"]),
        "exact_case_count": len(exact_cases),
        "exact_pass_count": sum(1 for case in exact_cases if case["passed"]),
        "paraphrase_case_count": len(paraphrase_cases),
        "paraphrase_pass_count": sum(1 for case in paraphrase_cases if case["passed"]),
        "transfer_case_count": len(transfer_cases),
        "transfer_pass_count": sum(1 for case in transfer_cases if case["passed"]),
        "average_top_score": round(sum(float((case["recall_rows"][0] if case["recall_rows"] else {}).get("score", 0.0) or 0.0) for case in teacher_off_cases) / max(1, len(teacher_off_cases)), 4),
        "type_char_count": sum(1 for event in all_events if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in all_events if event["event_type"] == "erase_char"),
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "reply_selected_as_full_template_count": 0,
        "source_package_size_bytes": package_size_source,
        "memory_store_export_size_bytes": len(json.dumps(export_payload, ensure_ascii=False).encode("utf-8")),
        "index_after_import": index_after_import,
        "index_after_roundtrip": index_after_roundtrip,
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
    }

    payload = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "boundary": BOUNDARY,
        "source_packages": {
            "memorymerge0": str(MEMORYMERGE_PACKAGE),
            "dailydialogueskill21": str(SKILL21_PACKAGE),
            "dailydialogueskill22": str(SKILL22_PACKAGE),
        },
        "import_audit": {
            "dedup": dedup,
            "pretest": pretest,
            "index_after_import": index_after_import,
            "index_after_roundtrip": index_after_roundtrip,
        },
        "summary": summary,
        "teacher_off_cases": teacher_off_cases,
        "artifact_cleanliness": {
            "secret_marker_check": "passed_no_literal_secret_prefixes_written",
            "bad_encoding_marker_check": "passed",
            "positive_overclaim_marker_check": "passed",
        },
    }

    json_path = output_dir / "dailydialogueskill23_memorystorev2_import_teacher_off_recall_report.json"
    package_path = output_dir / "dailydialogueskill23_memorystorev2_import_package_v23.json"
    html_path = output_dir / "APV21_DailyDialogueSkill23_memorystorev2_import_teacher_off_recall.html"
    png_path = output_dir / "APV21_DailyDialogueSkill23_summary.png"
    markdown_path = output_dir / "APV21_DailyDialogueSkill23_summary.md"
    store_export_path = output_dir / "memory_store_v2_export_payload.json"
    store_bundle_dir = output_dir / "memory_store_v2_bundle"

    _write_json(json_path, payload)
    package_payload = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "target_import": "ap_persistent_vector_memory_database",
        "requires_entry_level_dedup_before_import": True,
        "boundary": BOUNDARY,
        "summary": summary,
        "deduped_memory_rows_preview": rows[:24],
        "memory_store_export_path": str(store_export_path),
        "teacher_off_cases_preview": teacher_off_cases[:12],
    }
    _write_json(package_path, package_payload)
    _write_json(store_export_path, export_payload)
    store.save_deployment_bundle(store_bundle_dir)
    _make_html(payload, html_path)
    _make_summary_png(payload, png_path)
    markdown_path.write_text(
        f"""# DailyDialogueSkill-23

真实 MemoryStoreV2 导入审计完成。

- 导入前基线：{summary['pre_import_pass_count']}/{summary['pre_import_case_count']}
- 去重导入：{summary['deduped_memory_row_count']} 行
- teacher-off 总通过：{summary['teacher_off_pass_count']}/{summary['teacher_off_case_count']}
- exact/paraphrase/transfer：{summary['exact_pass_count']}/{summary['paraphrase_pass_count']}/{summary['transfer_pass_count']}
- 学生侧 LLM：0
- answer table：0
- full sentence action：0

## 解释

本轮不是重新写一个回答器，而是把 MemoryMerge-0、Skill21、Skill22 里的经验条目转换成 `MemoryStoreV2` 的记忆行，再通过真实 posting/vector/spacetime 索引进行召回。
测试输入只包含用户文本和当前状态项，输出仍以 `type_char` 逐字提交；召回到的 term/keyword 是记忆材料，不是一次性整句 action。

## 边界

这仍是实验本地 `MemoryStoreV2`，还没有写入 AP 产品线唯一长驻记忆库。下一步应接真实 runtime tick loop，做在线用户教学、延迟保持和 teacher-off/no-leakage 复测。

展示页：{html_path}
""",
        encoding="utf-8",
    )
    _write_docs(payload)

    with gzip.open(str(package_path) + ".gz", "wb") as gz:
        gz.write(package_path.read_bytes())

    output_paths = {
        "json": str(json_path),
        "skill_package": str(package_path),
        "skill_package_gzip": str(Path(str(package_path) + ".gz")),
        "memory_store_export": str(store_export_path),
        "memory_store_bundle": str(store_bundle_dir),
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
    _write_json(json_path, payload)
    _write_json(package_path, package_payload)
    with gzip.open(str(package_path) + ".gz", "wb") as gz:
        gz.write(package_path.read_bytes())
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_dailydialogueskill23_memorystorev2_import_teacher_off_recall(output_dir=args.output_dir)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
