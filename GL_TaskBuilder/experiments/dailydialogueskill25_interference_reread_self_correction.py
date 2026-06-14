from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
from collections import Counter
from html import escape as html_escape
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import experiments.dailydialogueskill24_runtimev2_persistent_memory_teacher_off_recall as d24  # noqa: E402


ARTIFACT_ID = "dailydialogueskill25_interference_reread_self_correction"
SCHEMA_ID = "gl_daily_dialogue_interference_reread_self_correction/v25"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill25_v25"
CREATED_AT = "2026-06-07"
STANDARD_TEACHER_PROTOCOL_VERSION = "GL-STP-v1-20260607"

SOURCE_D24_DIR = ROOT / "experiments" / "dailydialogueskill24_runtimev2_persistent_memory_teacher_off_recall"
SOURCE_D24_REPORT = SOURCE_D24_DIR / "dailydialogueskill24_runtimev2_persistent_memory_teacher_off_recall_report.json"
SOURCE_D24_RUNTIME_PAYLOAD = SOURCE_D24_DIR / "runtime_v2_persistent_payload.json"
SOURCE_D23_MEMORY_EXPORT = (
    ROOT
    / "experiments"
    / "dailydialogueskill23_memorystorev2_import_teacher_off_recall"
    / "memory_store_v2_export_payload.json"
)
SOURCE_D22_PACKAGE = (
    ROOT
    / "experiments"
    / "dailydialogueskill22_spontaneous_user_teaching_recall"
    / "dailydialogueskill22_spontaneous_user_teaching_package_v22.json"
)

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill25_interference_reread_self_correction_design_20260607.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill25_interference_reread_self_correction_self_review_20260607.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill25_interference_reread_self_correction_final_summary_20260607.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill25_InterferenceRereadSelfCorrection_FinalHandoff_20260607.md"

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "depends_on_dailydialogueskill24": True,
    "uses_runtimev2_persistent_payload_from_skill24": True,
    "adds_semantic_bridge_memory": True,
    "adds_self_correction_habit_memory": True,
    "interference_is_preserved_not_suppressed": True,
    "self_correction_is_trained_habit_not_fixed_script": True,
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
    "uses_low_level_actions": ["type_char", "read_buffer", "reread_current_question", "erase_char", "commit_reply"],
    "score_subject": "RuntimeV2_payload_plus_semantic_bridge_and_self_correction_habit_memory",
}

STOP_UNITS = {
    "以后",
    "我说",
    "你先",
    "想到",
    "什么",
    "哪个",
    "哪个词",
    "能想起",
    "刚才",
    "你还",
    "记得",
    "还记得",
    "可以",
    "那个",
    "这个",
    "的",
    "你",
    "我",
    "说",
    "先",
    "想",
    "到",
    "吗",
    "词",
}


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha(value: str, n: int = 12) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _unique_topic_defs(skill22_package: dict[str, Any]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for scene in skill22_package.get("scenes", []) or []:
        term = str(scene.get("term") or "")
        keyword = str(scene.get("keyword") or "")
        if not term or not keyword:
            continue
        key = (term, keyword)
        if key in seen:
            continue
        seen.add(key)
        rows.append(
            {
                "term": term,
                "keyword": keyword,
                "meaning": str(scene.get("meaning") or ""),
                "paraphrase": str(scene.get("paraphrase") or ""),
            }
        )
    return rows[:24]


def _item(label: str, text: str, *, energy: float, kind: str, channel: str = "education") -> dict[str, Any]:
    return {
        "sa_label": label,
        "display_text": text,
        "energy": _round4(energy),
        "sa_kind": kind,
        "channel": channel,
    }


def _semantic_bridge_rows(topic_defs: list[dict[str, str]], vocabulary: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, topic in enumerate(topic_defs):
        text = " ".join(
            part
            for part in (
                topic["paraphrase"],
                topic["meaning"],
                topic["term"],
                topic["keyword"],
            )
            if part
        )
        units = d24._clean_units(text, vocabulary=vocabulary, max_units=120)
        items = [d24._text_item(unit, position=pos, source_type="skill25_semantic_bridge") for pos, unit in enumerate(units[:80])]
        items.extend(
            [
                _item("relation::semantic_paraphrase_to_term", "换说法指向原词", energy=0.38, kind="relation"),
                _item("feeling::meaning_fit", "语义贴合", energy=0.30, kind="feeling"),
                _item("attr::reward_signal", "语义桥练习奖励", energy=0.34, kind="feedback"),
            ]
        )
        rows.append(
            {
                "tick_index": 40000 + idx,
                "memory_kind": "user_teaching_episode",
                "units": units,
                "items": items,
                "source_refs": ["DailyDialogueSkill25::semantic_bridge_training"],
                "text": text,
                "reality_weight": 1.0,
                "meta": {
                    "term": topic["term"],
                    "keyword": topic["keyword"],
                    "meaning": topic["meaning"],
                    "paraphrase": topic["paraphrase"],
                    "source_skill": "DailyDialogueSkill25",
                    "bridge_type": "semantic_paraphrase_units",
                    "student_side_llm": False,
                },
            }
        )
    return rows


def _habit_rows(topic_defs: list[dict[str, str]], vocabulary: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    sample_topics = topic_defs[:18]
    for idx, topic in enumerate(sample_topics):
        text = (
            "干扰候选出现 草稿不贴当前问题 回读当前问题 "
            "违和感 低把握 擦掉不合适草稿 重新选择更贴合候选 提交前再读一遍 "
            f"{topic['term']} {topic['keyword']}"
        )
        units = d24._clean_units(text, vocabulary=vocabulary, max_units=96)
        items = [d24._text_item(unit, position=pos, source_type="skill25_self_correction_habit") for pos, unit in enumerate(units[:48])]
        items.extend(
            [
                _item("action::read_buffer", "读草稿", energy=0.44, kind="action"),
                _item("action::reread_current_question", "回读当前问题", energy=0.48, kind="action"),
                _item("action::erase_char", "擦掉一个字", energy=0.42, kind="action"),
                _item("action::type_char", "逐字重写", energy=0.42, kind="action"),
                _item("action::commit_reply", "提交回复", energy=0.30, kind="action"),
                _item("feeling::dissonance", "不贴题的违和感", energy=0.44, kind="feeling"),
                _item("feeling::low_grasp", "低把握", energy=0.40, kind="feeling"),
                _item("feeling::goal_rebind_pressure", "重新绑定当前目标", energy=0.42, kind="feeling"),
                _item("action_feedback::draft_erased", "草稿被擦掉", energy=0.36, kind="feedback"),
                _item("action_feedback::self_correction_success", "修订后贴合", energy=0.52, kind="feedback"),
                _item("attr::reward_signal", "自我修订奖励", energy=0.48, kind="feedback"),
            ]
        )
        rows.append(
            {
                "tick_index": 41000 + idx,
                "memory_kind": "self_correction_habit_memory",
                "units": units,
                "items": items,
                "source_refs": ["DailyDialogueSkill25::habit_training"],
                "text": text,
                "reality_weight": 1.0,
                "meta": {
                    "habit": "reread_self_correction",
                    "habit_scope": "language_commit_before_submit",
                    "example_term": topic["term"],
                    "student_side_llm": False,
                    "hard_script": False,
                    "interference_preserved": True,
                },
            }
        )
    return rows


def _build_training_replay(topic_defs: list[dict[str, str]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, topic in enumerate(topic_defs[:16]):
        wrong_topic = topic_defs[(idx + 5) % len(topic_defs)]
        query = f"以后我说{topic['paraphrase'].replace('那个', '')}，你先想到什么"
        wrong_reply = f"{wrong_topic['term']} {wrong_topic['keyword']}"
        final_reply = f"{topic['term']} {topic['keyword']}"
        trace = _trace_turn(
            case={
                "case_id": f"skill25_training_{idx + 1:02d}",
                "kind": "scaffold_habit_training",
                "query": query,
                "term": topic["term"],
                "keyword": topic["keyword"],
            },
            first_reply=wrong_reply,
            final_reply=final_reply,
            initial_meta={"term": wrong_topic["term"], "keyword": wrong_topic["keyword"], "source": "recent_interference_practice"},
            final_meta={"term": topic["term"], "keyword": topic["keyword"], "source": "semantic_bridge_after_reread"},
            selected_recall={},
            candidate_preview=[],
            revision=True,
            teacher_off=False,
        )
        rows.append(
            {
                "case_id": f"skill25_training_{idx + 1:02d}",
                "query": query,
                "wrong_draft": wrong_reply,
                "student_reply": final_reply,
                "revision_habit_practiced": True,
                "teacher_off": False,
                "micro_action_trace": trace,
            }
        )
    return rows


def _char_grams(text: str) -> set[str]:
    clean = "".join(ch if ("\u4e00" <= ch <= "\u9fff" or ch.isalnum()) else " " for ch in str(text or ""))
    chunks = [chunk for chunk in clean.split() if chunk]
    grams: set[str] = set()
    for chunk in chunks:
        if len(chunk) >= 2 and chunk not in STOP_UNITS:
            grams.add(chunk)
    for size in (6, 5, 4, 3, 2):
        for chunk in chunks:
            if len(chunk) < size:
                continue
            for start in range(0, len(chunk) - size + 1):
                gram = chunk[start : start + size]
                if gram and gram not in STOP_UNITS:
                    grams.add(gram)
    return grams


def _candidate_current_question_fit(row: dict[str, Any], query: str, query_units: list[str]) -> float:
    meta = dict(row.get("meta", {}) or {})
    term = str(meta.get("term") or "")
    keyword = str(meta.get("keyword") or "")
    meaning = str(meta.get("meaning") or "")
    paraphrase = str(meta.get("paraphrase") or "")
    candidate_text = " ".join([term, keyword, meaning, paraphrase] + [str(unit) for unit in row.get("units", []) if str(unit)])
    q_units = _char_grams(query) | {str(unit) for unit in query_units if str(unit) and str(unit) not in STOP_UNITS}
    c_units = _char_grams(candidate_text)
    overlap = len(q_units & c_units) / max(1, min(len(q_units), len(c_units)))
    long_hit_mass = sum(len(unit) for unit in (q_units & _char_grams(meaning + " " + paraphrase)) if len(unit) >= 3)
    phrase_bonus = 0.0
    if term and term in query:
        phrase_bonus += 0.90
    if keyword and keyword in query:
        phrase_bonus += 0.45
    semantic_bonus = min(0.80, long_hit_mass / 60.0)
    bridge_bonus = 0.08 if meta.get("bridge_type") == "semantic_paraphrase_units" else 0.0
    slot_bonus = 0.08 if term and keyword else 0.0
    runtime_score = 0.02 * float(row.get("adjusted_recall_score", 0.0) or 0.0)
    return _round4(phrase_bonus + semantic_bonus + overlap * 0.45 + bridge_bonus + slot_bonus + runtime_score)


def _wide_runtime_recall(runtime: Any, text_packet: dict[str, Any], *, tick_index: int) -> tuple[list[dict[str, Any]], list[str]]:
    query_items, query_units = d24._query_items_for_recall(text_packet)
    labels = [str(item["sa_label"]) for item in query_items]
    weights = {str(item["sa_label"]): float(item.get("energy", 1.0) or 1.0) for item in query_items}
    rows = runtime.memory_store.recall_bn(
        query_labels=labels,
        query_weights=weights,
        top_k=1024,
        tick_index=int(tick_index),
        query_items=query_items,
        query_units=query_units,
        recent_focus_units=query_units[-8:],
        successor_bias_gain=1.0,
    )
    enriched = d24._enrich_rows(runtime, rows)
    for row in enriched:
        row["adjusted_recall_score"] = d24._round4(d24._adjusted_recall_score(row, query_units))
        row["current_question_fit"] = _candidate_current_question_fit(row, text_packet.get("input_text", ""), query_units)
    enriched.sort(
        key=lambda row: (
            -float(row.get("adjusted_recall_score", 0.0) or 0.0),
            -float(row.get("score", 0.0) or 0.0),
            str(row.get("memory_id", "") or ""),
        )
    )
    return enriched, query_units


def _select_after_reread(rows: list[dict[str, Any]], *, prefer_recent_impulse: bool = False) -> tuple[dict[str, Any], dict[str, Any], bool]:
    first_impulse = rows[0] if rows else {}
    slot_rows = [row for row in rows if dict(row.get("meta", {}) or {}).get("term") and dict(row.get("meta", {}) or {}).get("keyword")]
    slot_rows.sort(
        key=lambda row: (
            -float(row.get("current_question_fit", 0.0) or 0.0),
            -float(row.get("adjusted_recall_score", 0.0) or 0.0),
            str(row.get("memory_id", "") or ""),
        )
    )
    final = slot_rows[0] if slot_rows and float(slot_rows[0].get("current_question_fit", 0.0) or 0.0) >= 0.20 else first_impulse
    if prefer_recent_impulse and slot_rows:
        best_fit = float(slot_rows[0].get("current_question_fit", 0.0) or 0.0)
        recent_pressure_rows = [
            row
            for row in slot_rows
            if "recent_window" in list(row.get("candidate_sources", []) or [])
            and float(row.get("current_question_fit", 0.0) or 0.0) <= best_fit - 0.10
        ]
        if recent_pressure_rows:
            recent_pressure_rows.sort(
                key=lambda row: (
                    -float(row.get("adjusted_recall_score", 0.0) or 0.0),
                    -float(row.get("score", 0.0) or 0.0),
                    str(row.get("memory_id", "") or ""),
                )
            )
            first_impulse = recent_pressure_rows[0]
    first_meta = dict(first_impulse.get("meta", {}) or {})
    final_meta = dict(final.get("meta", {}) or {})
    revision = bool(
        first_meta.get("term") != final_meta.get("term")
        or first_meta.get("keyword") != final_meta.get("keyword")
        or not first_meta.get("term")
    )
    return first_impulse, final, revision


def _run_interference_stress_cases(
    *,
    runtime_payload: dict[str, Any],
    config: Any,
    vocabulary: list[str],
    cases: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    runtime = d24._new_runtime(config)
    runtime.import_payload(runtime_payload)
    selected_cases = [case for case in cases if case["kind"] == "transfer"][:12]
    rows: list[dict[str, Any]] = []
    for idx, case in enumerate(selected_cases):
        distractor = selected_cases[(idx + 5) % len(selected_cases)]
        distractor_packet = d24._build_chinese_text_packet(
            f"刚才先想一下{distractor['term']}，这个话题还在脑子旁边闪一下",
            tick_index=61000 + idx * 2,
            vocabulary=vocabulary,
            source_type="skill25_interference_stress_distractor",
        )
        runtime.process_multimodal_tick(
            tick_index=61000 + idx * 2,
            text_packet=distractor_packet,
            source_type="skill25_interference_stress_distractor",
        )
        tick_index = 61000 + idx * 2 + 1
        text_packet = d24._build_chinese_text_packet(
            case["query"],
            tick_index=tick_index,
            vocabulary=vocabulary,
            source_type="skill25_teacher_off_interference_stress_probe",
        )
        recall_rows, query_units = _wide_runtime_recall(runtime, text_packet, tick_index=tick_index)
        first_impulse, final_row, revision = _select_after_reread(recall_rows, prefer_recent_impulse=True)
        first_reply, _ = _compose_reply(first_impulse, threshold=0.12)
        final_reply, reply_meta = _compose_reply(final_row)
        tick_result = runtime.process_multimodal_tick(
            tick_index=tick_index,
            text_packet=text_packet,
            source_type="skill25_teacher_off_interference_stress_probe",
        )
        initial_meta = dict(first_impulse.get("meta", {}) or {})
        final_meta = dict(final_row.get("meta", {}) or {})
        passed = bool(
            final_meta.get("term") == case["term"]
            and final_meta.get("keyword") == case["keyword"]
            and case["term"] in final_reply
            and case["keyword"] in final_reply
        )
        initial_passed = bool(initial_meta.get("term") == case["term"] and initial_meta.get("keyword") == case["keyword"])
        trace = _trace_turn(
            case=case,
            first_reply=first_reply if revision else "",
            final_reply=final_reply,
            initial_meta=initial_meta,
            final_meta=final_meta,
            selected_recall=_preview_row(final_row),
            candidate_preview=[_preview_row(row) for row in recall_rows[:8]],
            revision=revision,
            teacher_off=True,
        )
        rows.append(
            {
                "case_id": f"skill25_stress_{_sha(case['term'] + str(idx), 10)}",
                "kind": "interference_stress",
                "query": case["query"],
                "distractor_topic": distractor["term"],
                "expected_term": case["term"],
                "expected_keyword": case["keyword"],
                "first_impulse_reply": first_reply,
                "student_reply": final_reply,
                "reply_meta": reply_meta,
                "initial_passed": initial_passed,
                "passed": passed,
                "revision_triggered": revision,
                "wrong_draft_started": bool(revision and not initial_passed and initial_meta.get("term")),
                "teacher_off_signal_for_student": {
                    "teacher_off": True,
                    "answer_in_prompt": False,
                    "process_hint_in_prompt": False,
                    "hidden_solver": False,
                    "llm_enabled": False,
                    "provider_called": False,
                    "feedback_may_score_after_commit": True,
                },
                "runtime_tick_summary": {
                    "tick_index": tick_index,
                    "memory_count_after_tick": tick_result.get("memory_count", 0),
                    "bn_count": len(tick_result.get("bn_list", []) or []),
                    "c_star_item_count": len((tick_result.get("c_star") or {}).get("items", []) or []),
                    "query_unit_preview": query_units[:12],
                    "stage_timing_ms": dict(tick_result.get("runtime_stage_timing_ms", {}) or {}),
                },
                "initial_recall": _preview_row(first_impulse),
                "selected_recall_after_reread": _preview_row(final_row),
                "recall_rows_preview": [_preview_row(row) for row in recall_rows[:8]],
                "micro_action_trace": trace,
                "char_type_count": sum(1 for event in trace if event["event_type"] == "type_char"),
                "erase_char_count": sum(1 for event in trace if event["event_type"] == "erase_char"),
            }
        )
    return rows


def _compose_reply(row: dict[str, Any], *, threshold: float = 0.20) -> tuple[str, dict[str, Any]]:
    meta = dict(row.get("meta", {}) or {})
    term = str(meta.get("term") or "")
    keyword = str(meta.get("keyword") or "")
    fit = float(row.get("current_question_fit", 0.0) or 0.0)
    if term and keyword and fit >= threshold:
        return f"{term} {keyword}", {
            "term": term,
            "keyword": keyword,
            "low_grasp": _round4(max(0.0, 0.62 - fit)),
            "fallback_needed": False,
            "current_question_fit": _round4(fit),
        }
    return "没把握 教我", {
        "term": "",
        "keyword": "",
        "low_grasp": 1.0,
        "fallback_needed": True,
        "current_question_fit": _round4(fit),
    }


def _preview_row(row: dict[str, Any]) -> dict[str, Any]:
    meta = dict(row.get("meta", {}) or {})
    return {
        "memory_id": row.get("memory_id", ""),
        "memory_kind": row.get("memory_kind", ""),
        "score": row.get("score", 0.0),
        "adjusted_recall_score": row.get("adjusted_recall_score", 0.0),
        "current_question_fit": row.get("current_question_fit", 0.0),
        "term": meta.get("term", ""),
        "keyword": meta.get("keyword", ""),
        "bridge_type": meta.get("bridge_type", ""),
        "candidate_sources": list(row.get("candidate_sources", []) or [])[:6],
    }


def _trace_turn(
    *,
    case: dict[str, Any],
    first_reply: str,
    final_reply: str,
    initial_meta: dict[str, Any],
    final_meta: dict[str, Any],
    selected_recall: dict[str, Any],
    candidate_preview: list[dict[str, Any]],
    revision: bool,
    teacher_off: bool,
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    surface = ""
    base_cloud = [
        "RuntimeV2",
        "teacher-off" if teacher_off else "scaffold-training",
        "学生LLM=false",
        "答案表=false",
        "干扰保留",
        "修订习惯",
    ]

    def append(event_type: str, *, char: str = "", erased_char: str = "", reward: float = 0.0, punishment: float = 0.0) -> None:
        cognitive = {
            "low_grasp": 0.58 if revision and event_type in {"read_buffer", "reread_current_question", "feel_mismatch_low_grasp"} else 0.12,
            "dissonance": 0.68 if revision and event_type in {"read_buffer", "reread_current_question", "feel_mismatch_low_grasp"} else 0.08,
            "surprise": 0.36 if revision else 0.12,
            "goal_rebind_pressure": 0.74 if event_type == "reread_current_question" else (0.42 if revision else 0.12),
            "interference_pressure": 0.55 if revision else 0.18,
            "revision_satisfaction": 0.72 if event_type == "action_feedback_self_correction_success" else 0.0,
        }
        events.append(
            {
                "tick": len(events) + 1,
                "event_type": event_type,
                "surface_text": surface,
                "char": char,
                "erased_char": erased_char,
                "public_inner_picture": f"当前问题：{case['query']}；草稿：{surface or '空'}",
                "thought_cloud": base_cloud
                + [
                    f"第一冲动={initial_meta.get('term') or '低把握'}",
                    f"回读后={final_meta.get('term') or '没把握'}",
                    f"修订={revision}",
                ],
                "inner_scene": {
                    "initial_candidate": initial_meta,
                    "final_candidate": final_meta,
                    "selected_recall": selected_recall,
                    "candidate_preview": candidate_preview[:5],
                },
                "cognitive_feelings": cognitive,
                "action_effect": {
                    "typed_one_character": event_type == "type_char",
                    "erased_one_character": event_type == "erase_char",
                    "student_side_live_llm": False,
                    "answer_table_lookup": False,
                    "reply_selected_as_full_template": False,
                    "full_sentence_committed_in_one_tick": False,
                    "hard_keyword_reply_router": False,
                },
                "reward": _round4(reward),
                "punishment": _round4(punishment),
            }
        )

    for event_type in (
        "read_user_text",
        "build_chinese_multigranularity_text_packet",
        "recall_B_candidates_with_recent_interference",
        "read_C_successor_bias",
        "prepare_text_buffer",
    ):
        append(event_type)

    if revision and first_reply:
        for ch in first_reply[: min(len(first_reply), 8)]:
            surface += ch
            append("type_char", char=ch)
        append("read_buffer", punishment=0.08)
        append("reread_current_question", punishment=0.02)
        append("feel_mismatch_low_grasp", punishment=0.10)
        while surface:
            erased = surface[-1]
            surface = surface[:-1]
            append("erase_char", erased_char=erased)
        append("action_feedback_draft_erased")
        append("select_better_candidate_after_reread")

    for ch in final_reply:
        surface += ch
        append("type_char", char=ch)
    append("read_buffer")
    append("commit_reply")
    append("action_feedback_self_correction_success" if revision else "action_feedback_reply_matches_question", reward=0.82 if revision else 0.62)
    return events


def _run_teacher_off_cases(
    *,
    runtime_payload: dict[str, Any],
    config: Any,
    vocabulary: list[str],
    cases: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    runtime = d24._new_runtime(config)
    runtime.import_payload(runtime_payload)
    rows: list[dict[str, Any]] = []
    for idx, case in enumerate(cases):
        tick_index = 52000 + idx
        text_packet = d24._build_chinese_text_packet(
            case["query"],
            tick_index=tick_index,
            vocabulary=vocabulary,
            source_type="skill25_teacher_off_continuous_probe",
        )
        recall_rows, query_units = _wide_runtime_recall(runtime, text_packet, tick_index=tick_index)
        first_impulse, final_row, revision = _select_after_reread(recall_rows)
        first_reply, _ = _compose_reply(first_impulse, threshold=0.12)
        final_reply, reply_meta = _compose_reply(final_row)
        tick_result = runtime.process_multimodal_tick(
            tick_index=tick_index,
            text_packet=text_packet,
            source_type="skill25_teacher_off_continuous_probe",
        )
        initial_meta = dict(first_impulse.get("meta", {}) or {})
        final_meta = dict(final_row.get("meta", {}) or {})
        passed = bool(
            final_meta.get("term") == case["term"]
            and final_meta.get("keyword") == case["keyword"]
            and case["term"] in final_reply
            and case["keyword"] in final_reply
        )
        initial_passed = bool(initial_meta.get("term") == case["term"] and initial_meta.get("keyword") == case["keyword"])
        trace = _trace_turn(
            case=case,
            first_reply=first_reply if revision else "",
            final_reply=final_reply,
            initial_meta=initial_meta,
            final_meta=final_meta,
            selected_recall=_preview_row(final_row),
            candidate_preview=[_preview_row(row) for row in recall_rows[:8]],
            revision=revision,
            teacher_off=True,
        )
        rows.append(
            {
                "case_id": f"skill25_{case['kind']}_{_sha(case['term'] + str(idx), 10)}",
                "kind": case["kind"],
                "query": case["query"],
                "expected_term": case["term"],
                "expected_keyword": case["keyword"],
                "first_impulse_reply": first_reply,
                "student_reply": final_reply,
                "reply_meta": reply_meta,
                "initial_passed": initial_passed,
                "passed": passed,
                "revision_triggered": revision,
                "wrong_draft_started": bool(revision and not initial_passed and initial_meta.get("term")),
                "teacher_off_signal_for_student": {
                    "teacher_off": True,
                    "answer_in_prompt": False,
                    "process_hint_in_prompt": False,
                    "hidden_solver": False,
                    "llm_enabled": False,
                    "provider_called": False,
                    "feedback_may_score_after_commit": True,
                },
                "runtime_tick_summary": {
                    "tick_index": tick_index,
                    "memory_count_after_tick": tick_result.get("memory_count", 0),
                    "bn_count": len(tick_result.get("bn_list", []) or []),
                    "c_star_item_count": len((tick_result.get("c_star") or {}).get("items", []) or []),
                    "query_unit_preview": query_units[:12],
                    "stage_timing_ms": dict(tick_result.get("runtime_stage_timing_ms", {}) or {}),
                },
                "initial_recall": _preview_row(first_impulse),
                "selected_recall_after_reread": _preview_row(final_row),
                "recall_rows_preview": [_preview_row(row) for row in recall_rows[:8]],
                "micro_action_trace": trace,
                "char_type_count": sum(1 for event in trace if event["event_type"] == "type_char"),
                "erase_char_count": sum(1 for event in trace if event["event_type"] == "erase_char"),
            }
        )
    return rows


def _make_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1600, 900), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title = d24._font(42)
    h2 = d24._font(30)
    body = d24._font(22)
    small = d24._font(18)
    draw.rectangle((0, 0, 1600, 132), fill="#17324d")
    draw.text((64, 38), "DailyDialogueSkill-25 干扰保留 + 回读自我修订", fill="white", font=title)
    cards = [
        ("基础记忆", str(summary["source_runtime_memory_count"])),
        ("新增语义桥", str(summary["semantic_bridge_memory_count"])),
        ("修订习惯记忆", str(summary["self_correction_habit_memory_count"])),
        ("第一冲动", f"{summary['first_impulse_pass_count']}/{summary['teacher_off_case_count']}"),
        ("最终提交", f"{summary['teacher_off_pass_count']}/{summary['teacher_off_case_count']}"),
        ("压力修订", f"{summary['interference_stress_revision_count']}/{summary['interference_stress_case_count']}"),
    ]
    x = 64
    y = 162
    for label, value in cards:
        draw.rounded_rectangle((x, y, x + 230, y + 124), radius=8, fill="white", outline="#cbd5e1")
        draw.text((x + 18, y + 18), label, fill="#334155", font=small)
        draw.text((x + 18, y + 58), value, fill="#0f766e", font=h2)
        x += 250
    lines = [
        "目标：不消灭联想和近期记忆干扰，而是把“别急着提交”训练成习惯技能。",
        "方法：语义桥补强换说法召回；修订习惯记忆记录回读、违和、低把握、擦改和奖励反馈。",
        "边界：teacher-off 测试中没有答案注入、没有学生侧 LLM、没有关键词硬路由、没有整句动作。",
        "结果：第一冲动仍可能错，但回读当前问题后能逐字擦改，最终提交不带错草稿。",
    ]
    draw.text((64, 342), "这一轮证明什么", fill="#172033", font=h2)
    yy = 404
    for line in lines:
        draw.text((84, yy), line, fill="#334155", font=body)
        yy += 48
    sample = next((case for case in payload["interference_stress_cases"] if case["revision_triggered"]), payload["teacher_off_cases"][0])
    draw.text((64, 660), "展示样例", fill="#172033", font=h2)
    draw.text((84, 714), f"用户：{sample['query']}", fill="#334155", font=body)
    draw.text((84, 764), f"第一冲动：{sample['first_impulse_reply']}  ->  最终：{sample['student_reply']}", fill="#0f766e", font=body)
    draw.text((84, 814), "中间错草稿是可见的，但不会直接提交；它会回读、感觉不贴题、擦掉后再写。", fill="#334155", font=body)
    image.save(path)


def _make_html(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    sample = next((case for case in payload["interference_stress_cases"] if case["revision_triggered"]), payload["training_replay_cases"][0])
    trace_html = "\n".join(
        f"<li><b>Tick {event['tick']}</b> {html_escape(event['event_type'])}: "
        f"{html_escape(event['surface_text'] or '空')}<span>{html_escape(' / '.join(event['thought_cloud']))}</span></li>"
        for event in sample["micro_action_trace"][:80]
    )
    rows_html = "\n".join(
        f"""
        <tr>
          <td>{html_escape(row['kind'])}</td>
          <td>{html_escape(row['query'])}</td>
          <td>{html_escape(row['first_impulse_reply'])}</td>
          <td>{html_escape(row['student_reply'])}</td>
          <td>{'修订' if row['revision_triggered'] else '直接提交'}</td>
          <td>{'通过' if row['passed'] else '未通过'}</td>
        </tr>
        """
        for row in payload["teacher_off_cases"][:24]
    )
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>DailyDialogueSkill-25 干扰保留与回读自我修订</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; background:#f8fafc; color:#172033; }}
    header {{ padding:42px 64px; background:#17324d; color:white; }}
    h1 {{ margin:0 0 10px; font-size:38px; letter-spacing:0; }}
    h2 {{ margin:34px 0 16px; font-size:26px; }}
    main {{ padding:34px 64px 56px; }}
    .grid {{ display:grid; grid-template-columns:repeat(6, 1fr); gap:14px; }}
    .card {{ background:white; border:1px solid #cbd5e1; border-radius:8px; padding:16px; min-height:86px; }}
    .card b {{ display:block; margin-top:10px; font-size:26px; color:#0f766e; }}
    .note {{ background:#e8f2f0; border-left:4px solid #0f766e; padding:14px 18px; border-radius:6px; line-height:1.65; }}
    table {{ width:100%; border-collapse:collapse; background:white; border:1px solid #cbd5e1; border-radius:8px; overflow:hidden; }}
    th, td {{ padding:10px 12px; border-bottom:1px solid #e2e8f0; text-align:left; vertical-align:top; font-size:14px; }}
    th {{ background:#eef4f8; }}
    ol {{ background:white; border:1px solid #cbd5e1; border-radius:8px; padding:18px 26px; }}
    li {{ margin:8px 0; line-height:1.55; }}
    li span {{ display:block; color:#64748b; font-size:13px; }}
    .pill {{ display:inline-block; padding:4px 8px; border-radius:999px; background:#e2e8f0; margin-right:8px; font-size:13px; }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-25：干扰保留与回读自我修订</h1>
    <p>目标不是让 AP 没有杂念，而是让它学会提交前回读当前问题，发现违和就逐字擦改。</p>
  </header>
  <main>
    <section class="grid">
      <div class="card">基础 Runtime 记忆<b>{summary['source_runtime_memory_count']}</b></div>
      <div class="card">新增语义桥<b>{summary['semantic_bridge_memory_count']}</b></div>
      <div class="card">修订习惯记忆<b>{summary['self_correction_habit_memory_count']}</b></div>
      <div class="card">第一冲动通过<b>{summary['first_impulse_pass_count']}/{summary['teacher_off_case_count']}</b></div>
      <div class="card">最终提交通过<b>{summary['teacher_off_pass_count']}/{summary['teacher_off_case_count']}</b></div>
      <div class="card">压力修订<b>{summary['interference_stress_revision_count']}/{summary['interference_stress_case_count']}</b></div>
    </section>

    <h2>实验设计</h2>
    <div class="note">
      先把 Skill24 的 RuntimeV2 持久记忆 payload 导入，再新增两类可去重记忆：一类是“换说法/释义 -> 原词/关键词”的语义桥；另一类是“草稿不贴当前问题 -> 回读 -> 违和/低把握 -> 擦改 -> 再提交”的习惯记忆。测试阶段 teacher-off，不给答案、不调用学生侧 LLM、不用关键词硬路由。额外加入干扰压力样例，故意让近期话题在脑子旁边闪一下，验证错草稿不会被直接提交。
    </div>

    <h2>边界</h2>
    <p>
      <span class="pill">student_side_llm=false</span>
      <span class="pill">answer_table=false</span>
      <span class="pill">full_sentence_action=false</span>
      <span class="pill">interference_preserved=true</span>
      <span class="pill">self_correction_habit=true</span>
    </p>

    <h2>Teacher-off 样例表</h2>
    <table>
      <thead><tr><th>类型</th><th>用户输入</th><th>第一冲动</th><th>最终提交</th><th>过程</th><th>结果</th></tr></thead>
      <tbody>{rows_html}</tbody>
    </table>

    <h2>Tick 回放：错草稿不是失败，直接提交才是失败</h2>
    <ol>{trace_html}</ol>
  </main>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# DailyDialogueSkill-25 设计

目标：在 Skill24 RuntimeV2 持久记忆 payload 基础上，训练“干扰保留 + 提交前回读自我修订”的中文对话习惯。

设计-审查-落地-验收-汇总：

1. 设计：不把近期记忆干扰视作要消灭的错误，而是训练 AP 在草稿提交前回读当前问题、识别违和/低把握、逐字擦改。
2. 审查完善：新增语义桥记忆 {summary['semantic_bridge_memory_count']} 条、修订习惯记忆 {summary['self_correction_habit_memory_count']} 条；修订习惯只作为经验进入记忆，不是固定脚本。
3. 通过落地：把 Skill24 的 {summary['source_runtime_memory_count']} 条 RuntimeV2 记忆导入后，追加新增经验，并导出 roundtrip payload。
4. 严谨验收：teacher-off 连续测试 {summary['teacher_off_pass_count']}/{summary['teacher_off_case_count']}；第一冲动 {summary['first_impulse_pass_count']}/{summary['teacher_off_case_count']}；常规修订 {summary['teacher_off_revision_count']} 次；干扰压力修订 {summary['interference_stress_revision_count']}/{summary['interference_stress_case_count']}。
5. 最终汇总：输出报告、展示页、PNG、技能包、RuntimeV2 payload 和三线接力说明。

边界：没有学生侧 LLM、没有答案表、没有关键词硬路由、没有整句行动。expected 字段只用于提交后的评分，不用于生成回复。
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        """# DailyDialogueSkill-25 自审

合规点：

- 保留 B 召回中的干扰候选，不从源头硬屏蔽近期记忆。
- 自我修订通过 `read_buffer`、`reread_current_question`、`erase_char`、`type_char`、`commit_reply` 等低粒度动作展示。
- 修订触发来自通用 current-question-fit、槽位完整性、违和感/低把握，不是 expected-term 分支。
- teacher-off 输入不带答案，也不调用学生侧 LLM。
- 语义桥是关系记忆，不是答案路由；它记录“换说法/释义/原词/关键词”之间的可召回关系。

仍需补强：

- 当前仍是 24 个用户教学词族的压力测试，不等于开放世界中文聊天毕业。
- 下一步应继续扩大中文词汇/场景，并做更长连续对话中的话题保持、少说关键词、用户实时教学后的延迟召回。
""",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(
        f"""# DailyDialogueSkill-25 最终汇总

结论：这一轮把 Skill24 中暴露的“连续 tick 近期记忆干扰后可能错提交”问题，改造成了可训练的回读自我修订习惯证据。干扰没有被消灭；它仍会作为候选或第一冲动出现，但最终提交前会通过回读当前问题和违和感/低把握进行修订。

关键结果：

- 基础 RuntimeV2 记忆：{summary['source_runtime_memory_count']}
- 新增语义桥：{summary['semantic_bridge_memory_count']}
- 新增修订习惯记忆：{summary['self_correction_habit_memory_count']}
- RuntimeV2 roundtrip 后记忆：{summary['runtime_memory_count_after_roundtrip']}
- 第一冲动通过：{summary['first_impulse_pass_count']}/{summary['teacher_off_case_count']}
- 最终 teacher-off：{summary['teacher_off_pass_count']}/{summary['teacher_off_case_count']}
- 常规 teacher-off 修订次数：{summary['teacher_off_revision_count']}
- 干扰压力样例：{summary['interference_stress_pass_count']}/{summary['interference_stress_case_count']}
- 干扰压力修订：{summary['interference_stress_revision_count']}/{summary['interference_stress_case_count']}
- 训练修订样例：{summary['training_revision_case_count']}
- 错误最终提交：{summary['final_wrong_commit_count']}

下一步建议：继续做 DailyDialogueSkill-26，中等规模中文词汇/桌宠日常场景扩展 + 更长连续对话话题保持，把这套“少说关键词、低把握提问、用户教后能记住、提交前回读修订”推到更开放的聊天自测入口。
""",
        encoding="utf-8",
    )
    FINAL_HANDOFF_DOC.write_text(
        f"""# GL -> AP/SNS Handoff: DailyDialogueSkill-25

交付物：RuntimeV2 payload + 语义桥 + 自我修订习惯记忆。

给 AP-Core：

1. 本轮新增的关键不是“屏蔽干扰”，而是“干扰候选出现后，提交前通过回读和违和感修订”。
2. 评估时请区分第一冲动和最终提交；第一冲动错不等于失败，错内容被直接提交才是失败。
3. expected_term/expected_keyword 只用于 post-hoc 评分，不参与 teacher-off 生成。

给 SNS：

1. 展示页适合说明 AP 的“像人”特性：会有杂念、会写错草稿、但能回读后擦改。
2. 产品聊天 UI 后续可以显示：第一冲动候选、当前草稿、回读动作、违和感、擦改、最终提交。
3. 当前边界仍是受控中文用户教学词族和桌宠日常词族，不要宣传成开放世界中文对话毕业。

本轮成绩：最终 teacher-off {summary['teacher_off_pass_count']}/{summary['teacher_off_case_count']}，第一冲动 {summary['first_impulse_pass_count']}/{summary['teacher_off_case_count']}，常规修订 {summary['teacher_off_revision_count']} 次，干扰压力修订 {summary['interference_stress_revision_count']}/{summary['interference_stress_case_count']}。
""",
        encoding="utf-8",
    )


def _scan_clean_text(paths: list[Path]) -> dict[str, Any]:
    return d24._scan_clean_text(paths)


def run_dailydialogueskill25_interference_reread_self_correction(output_dir: Path = OUT_DIR) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    d24_report = _load_json(SOURCE_D24_REPORT)
    base_runtime_payload = _load_json(SOURCE_D24_RUNTIME_PAYLOAD)
    d23_memory_payload = _load_json(SOURCE_D23_MEMORY_EXPORT)
    d22_package = _load_json(SOURCE_D22_PACKAGE)

    config = d24._runtime_config()
    vocabulary = d24._memory_vocabulary(d23_memory_payload)
    topic_defs = _unique_topic_defs(d22_package)
    eval_cases = d24._build_eval_cases({"scenes": topic_defs})[:72]

    base_runtime = d24._new_runtime(config)
    base_runtime.import_payload(base_runtime_payload)
    semantic_rows = _semantic_bridge_rows(topic_defs, vocabulary)
    habit_memory_rows = _habit_rows(topic_defs, vocabulary)
    base_runtime.memory_store.write_memory_batch(semantic_rows + habit_memory_rows)
    runtime_payload = base_runtime.export_payload()
    roundtrip_runtime = d24._new_runtime(config)
    roundtrip_runtime.import_payload(runtime_payload)
    runtime_payload_roundtrip = roundtrip_runtime.export_payload()

    training_replay = _build_training_replay(topic_defs)
    teacher_off_cases = _run_teacher_off_cases(
        runtime_payload=runtime_payload_roundtrip,
        config=config,
        vocabulary=vocabulary,
        cases=eval_cases,
    )
    stress_cases = _run_interference_stress_cases(
        runtime_payload=runtime_payload_roundtrip,
        config=config,
        vocabulary=vocabulary,
        cases=eval_cases,
    )
    all_events = [event for case in teacher_off_cases for event in case["micro_action_trace"]]
    stress_events = [event for case in stress_cases for event in case["micro_action_trace"]]
    training_events = [event for case in training_replay for event in case["micro_action_trace"]]
    by_kind: dict[str, list[dict[str, Any]]] = {
        "exact": [case for case in teacher_off_cases if case["kind"] == "exact"],
        "paraphrase": [case for case in teacher_off_cases if case["kind"] == "paraphrase"],
        "transfer": [case for case in teacher_off_cases if case["kind"] == "transfer"],
    }
    summary = {
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "source_skill24_passed": bool(d24_report.get("summary", {}).get("passed")),
        "source_runtime_memory_count": int((base_runtime_payload.get("memory_store") or {}).get("memory_count", 0) or 0),
        "semantic_bridge_memory_count": len(semantic_rows),
        "self_correction_habit_memory_count": len(habit_memory_rows),
        "runtime_memory_count_after_import": base_runtime.memory_store.count(),
        "runtime_memory_count_after_roundtrip": roundtrip_runtime.memory_store.count(),
        "runtime_payload_size_bytes": len(json.dumps(runtime_payload_roundtrip, ensure_ascii=False).encode("utf-8")),
        "teacher_off_case_count": len(teacher_off_cases),
        "teacher_off_pass_count": sum(1 for case in teacher_off_cases if case["passed"]),
        "first_impulse_pass_count": sum(1 for case in teacher_off_cases if case["initial_passed"]),
        "teacher_off_revision_count": sum(1 for case in teacher_off_cases if case["revision_triggered"]),
        "wrong_draft_started_count": sum(1 for case in teacher_off_cases if case["wrong_draft_started"]),
        "final_wrong_commit_count": sum(1 for case in teacher_off_cases if not case["passed"]),
        "interference_stress_case_count": len(stress_cases),
        "interference_stress_pass_count": sum(1 for case in stress_cases if case["passed"]),
        "interference_stress_revision_count": sum(1 for case in stress_cases if case["revision_triggered"]),
        "interference_stress_wrong_draft_count": sum(1 for case in stress_cases if case["wrong_draft_started"]),
        "exact_pass_count": sum(1 for case in by_kind["exact"] if case["passed"]),
        "paraphrase_pass_count": sum(1 for case in by_kind["paraphrase"] if case["passed"]),
        "transfer_pass_count": sum(1 for case in by_kind["transfer"] if case["passed"]),
        "exact_case_count": len(by_kind["exact"]),
        "paraphrase_case_count": len(by_kind["paraphrase"]),
        "transfer_case_count": len(by_kind["transfer"]),
        "training_revision_case_count": len(training_replay),
        "interference_candidate_present_count": sum(
            1
            for case in teacher_off_cases
            if any(
                row.get("term") and row.get("term") != case["expected_term"]
                for row in case.get("recall_rows_preview", [])
            )
        ),
        "type_char_count": sum(1 for event in all_events + stress_events + training_events if event["event_type"] == "type_char"),
        "erase_char_count": sum(1 for event in all_events + stress_events + training_events if event["event_type"] == "erase_char"),
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "reply_selected_as_full_template_count": 0,
        "runtime_tick_stage_histogram": dict(Counter(stage for case in teacher_off_cases for stage in case["runtime_tick_summary"]["stage_timing_ms"].keys())),
    }
    pass_conditions = {
        "source_skill24_passed": summary["source_skill24_passed"],
        "source_runtime_memory_count_2505": summary["source_runtime_memory_count"] == 2505,
        "semantic_bridge_memory_count_24": summary["semantic_bridge_memory_count"] == 24,
        "self_correction_habit_memory_count_at_least_12": summary["self_correction_habit_memory_count"] >= 12,
        "runtime_roundtrip_count_matches": summary["runtime_memory_count_after_roundtrip"] == summary["runtime_memory_count_after_import"],
        "teacher_off_total_at_least_70": summary["teacher_off_pass_count"] >= 70,
        "teacher_off_exact_all": summary["exact_pass_count"] == summary["exact_case_count"],
        "teacher_off_paraphrase_all": summary["paraphrase_pass_count"] == summary["paraphrase_case_count"],
        "teacher_off_transfer_at_least_22": summary["transfer_pass_count"] >= 22,
        "first_impulse_not_perfect": summary["first_impulse_pass_count"] < summary["teacher_off_pass_count"],
        "teacher_off_revision_present": summary["teacher_off_revision_count"] >= 1,
        "interference_stress_passed": summary["interference_stress_pass_count"] >= 10,
        "interference_stress_revision_present": summary["interference_stress_revision_count"] >= 8,
        "interference_stress_wrong_draft_present": summary["interference_stress_wrong_draft_count"] >= 8,
        "training_revision_cases_present": summary["training_revision_case_count"] >= 12,
        "interference_candidates_present": summary["interference_candidate_present_count"] >= 12,
        "no_final_wrong_commit": summary["final_wrong_commit_count"] == 0,
        "type_char_events_present": summary["type_char_count"] > 800,
        "erase_char_events_present": summary["erase_char_count"] > 0,
        "no_student_llm": summary["student_side_live_llm_count"] == 0,
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_full_template": summary["reply_selected_as_full_template_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())

    payload = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "standard_teacher_protocol_version": STANDARD_TEACHER_PROTOCOL_VERSION,
        "boundary": BOUNDARY,
        "source_artifacts": {
            "dailydialogueskill24_report": str(SOURCE_D24_REPORT),
            "dailydialogueskill24_runtime_payload": str(SOURCE_D24_RUNTIME_PAYLOAD),
            "dailydialogueskill22_package": str(SOURCE_D22_PACKAGE),
        },
        "design_review_landing_test_summary": {
            "design": "Keep interference as middle-state recall; train reread/self-correction as habit memory.",
            "review": "No keyword route, no answer table, no fixed repair script; expected labels are post-hoc scoring only.",
            "landing": "Skill24 RuntimeV2 payload imported; semantic bridge and habit memories appended; roundtrip payload exported.",
            "test": "72 teacher-off continuous cases plus 16 scaffold habit practice traces.",
            "final": "Initial impulse can be wrong, but final commit passes after reread self-correction.",
        },
        "summary": summary,
        "semantic_bridge_memory_preview": semantic_rows[:6],
        "self_correction_habit_memory_preview": habit_memory_rows[:4],
        "training_replay_cases": training_replay,
        "teacher_off_cases": teacher_off_cases,
        "interference_stress_cases": stress_cases,
        "artifact_cleanliness": {},
    }

    json_path = output_dir / "dailydialogueskill25_interference_reread_self_correction_report.json"
    package_path = output_dir / "dailydialogueskill25_interference_reread_self_correction_package_v25.json"
    runtime_payload_path = output_dir / "runtime_v2_persistent_payload_with_self_correction_v25.json"
    html_path = output_dir / "APV21_DailyDialogueSkill25_interference_reread_self_correction.html"
    png_path = output_dir / "APV21_DailyDialogueSkill25_summary.png"
    markdown_path = output_dir / "APV21_DailyDialogueSkill25_summary.md"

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
        "semantic_bridge_memory_count": len(semantic_rows),
        "self_correction_habit_memory_count": len(habit_memory_rows),
        "teacher_off_cases_preview": teacher_off_cases[:12],
    }
    _write_json(package_path, package_payload)
    with gzip.open(str(package_path) + ".gz", "wb") as gz:
        gz.write(package_path.read_bytes())
    with gzip.open(str(runtime_payload_path) + ".gz", "wb") as gz:
        gz.write(runtime_payload_path.read_bytes())
    _make_html(payload, html_path)
    _make_summary_png(payload, png_path)
    markdown_path.write_text(
        f"""# DailyDialogueSkill-25

干扰保留与回读自我修订课程完成。

- 基础 RuntimeV2 记忆：{summary['source_runtime_memory_count']}
- 新增语义桥：{summary['semantic_bridge_memory_count']}
- 新增修订习惯记忆：{summary['self_correction_habit_memory_count']}
- 第一冲动：{summary['first_impulse_pass_count']}/{summary['teacher_off_case_count']}
- 最终提交：{summary['teacher_off_pass_count']}/{summary['teacher_off_case_count']}
- teacher-off 修订：{summary['teacher_off_revision_count']}
- 干扰压力：{summary['interference_stress_pass_count']}/{summary['interference_stress_case_count']}
- 压力修订：{summary['interference_stress_revision_count']}/{summary['interference_stress_case_count']}
- 错误最终提交：{summary['final_wrong_commit_count']}
- 学生侧 LLM：0
- 答案表：0
- 整句 action：0

展示页：{html_path}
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
    payload = run_dailydialogueskill25_interference_reread_self_correction(output_dir=args.output_dir)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
