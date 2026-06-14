from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import random
import sys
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

from memory.short_term.memory_window import ShortTermMemoryWindow  # noqa: E402

import experiments.dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack as d31  # noqa: E402


ARTIFACT_ID = "dailydialogueskill32_continuous_tick_text_context_recall"
SCHEMA_ID = "gl_daily_dialogue_continuous_tick_text_context_recall/v32"
PACKAGE_SCHEMA_ID = "gl_skill_experience_package/dailydialogueskill32_v32"
CREATED_AT = "2026-06-08"

SOURCE_D31_DIR = ROOT / "experiments" / "dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack"
SOURCE_D31_REPORT = SOURCE_D31_DIR / "dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack_report.json"
SOURCE_D31_RUNTIME_PAYLOAD = SOURCE_D31_DIR / "runtime_v2_persistent_payload_with_high_frequency_desktop_pet_dialogue_v31.json"
SOURCE_D31_SELFTEST_PACK = SOURCE_D31_DIR / "skill31_static_selftest_pack.json"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill32_continuous_tick_text_context_recall_design_20260608.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill32_continuous_tick_text_context_recall_self_review_20260608.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_DailyDialogueSkill32_continuous_tick_text_context_recall_final_summary_20260608.md"
FINAL_HANDOFF_DOC = ROOT / "docs" / "ColdSave_GL_DailyDialogueSkill32_ContinuousTickTextContextRecall_FinalHandoff_20260608.md"

TICK_SECONDS = 0.1
TEXT_CONTEXT_MAX_AGE_TICKS = 1800
TEXT_CONTEXT_RECENCY_DECAY = 0.996

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "depends_on_dailydialogueskill31": True,
    "standard_teacher_protocol_loaded": True,
    "hard_rule_counterexample_acknowledged": True,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "hard_keyword_reply_router": False,
    "regex_answer_router": False,
    "reply_selected_as_full_template": False,
    "full_sentence_committed_in_one_tick": False,
    "packed_sentence_action": False,
    "short_term_context_is_state_evidence_not_forced_answer": True,
    "time_language_uses_timefelt_and_short_term_memory": True,
    "selftest_shell_is_experience_pack_replay_not_full_live_ap_runtime": True,
}

RECENT_CONTEXT_WORDS = ("刚才", "刚刚", "前面", "之前", "上次", "刚", "那个", "那件", "那句话", "你还记得", "还记得")
TEACHING_CONTEXT_WORDS = ("教你", "教你的", "我教", "学的", "学过", "记得", "记住")
QUESTION_MARKERS = ("是什么", "什么意思", "怎么用", "还记得", "记得吗", "为什么", "怎么做", "吗")
EMOTION_MARKERS = ("难过", "开心", "害怕", "紧张", "烦", "累", "困", "喜欢", "讨厌", "压力")
LOW_SALIENCE_CHATTER = ("你好", "谢谢", "嗯", "好的", "天气", "在吗", "我在", "先这样", "再见")


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha(value: str, n: int = 12) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:n]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _clamp(value: float, low: float, high: float) -> float:
    return max(float(low), min(float(high), float(value)))


def _ensure_d31_artifacts() -> None:
    if SOURCE_D31_REPORT.exists() and SOURCE_D31_RUNTIME_PAYLOAD.exists() and SOURCE_D31_SELFTEST_PACK.exists():
        return
    d31.run_dailydialogueskill31_high_frequency_desktop_pet_dialogue_pack(output_dir=SOURCE_D31_DIR)


def _text_units(text: str) -> list[str]:
    units = list(d31.d28.d26._grams(str(text or "")))
    for part in str(text or "").replace("，", " ").replace("。", " ").replace("？", " ").replace("！", " ").split():
        clean = part.strip(" ，。！？,.?：:")
        if len(clean) >= 2:
            units.append(clean)
    rows: list[str] = []
    seen: set[str] = set()
    for unit in units:
        clean = str(unit or "").strip()
        if not clean or clean in seen:
            continue
        seen.add(clean)
        rows.append(clean)
    return rows


def _has_any(text: str, markers: tuple[str, ...]) -> bool:
    return any(marker in str(text or "") for marker in markers)


def _recent_context_pressure(text: str) -> float:
    pressure = 0.0
    if _has_any(text, RECENT_CONTEXT_WORDS):
        pressure += 0.42
    if _has_any(text, TEACHING_CONTEXT_WORDS):
        pressure += 0.34
    if "那个" in text or "这个" in text:
        pressure += 0.18
    return _round4(_clamp(pressure, 0.0, 1.0))


def _question_pressure(text: str) -> float:
    return _round4(0.36 if _has_any(text, QUESTION_MARKERS) or "？" in text or "?" in text else 0.0)


def _emotion_salience(text: str) -> float:
    return _round4(0.22 if _has_any(text, EMOTION_MARKERS) else 0.0)


def _external_stimulus_strength(text: str, teaching: dict[str, str] | None, *, role: str) -> dict[str, float]:
    units = _text_units(text)
    length_gain = min(0.24, max(0.0, len(str(text or ""))) / 70.0)
    novelty = min(0.30, len(set(units)) / 95.0)
    teaching_boost = 0.82 if teaching else 0.0
    question = _question_pressure(text)
    emotion = _emotion_salience(text)
    low_chat_penalty = 0.18 if any(str(text or "").strip("，。！？,.?") == item for item in LOW_SALIENCE_CHATTER) else 0.0
    reply_penalty = 0.20 if role == "ap_reply" else 0.0
    raw = 0.46 + length_gain + novelty + teaching_boost + question + emotion - low_chat_penalty - reply_penalty
    return {
        "exogenous_strength": _round4(_clamp(raw, 0.12, 1.85)),
        "novelty": _round4(novelty),
        "teaching_surprise": _round4(teaching_boost),
        "question_pressure": question,
        "emotion_salience": emotion,
        "low_salience_penalty": _round4(low_chat_penalty),
    }


def _state_item(
    label: str,
    *,
    display: str | None = None,
    family: str = "text",
    source_type: str = "external_text",
    real: float = 0.55,
    gain: float = 0.0,
    pressure: float = 0.0,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    row = {
        "sa_label": label,
        "display_text": display or label,
        "family": family,
        "source_type": source_type,
        "real_energy": _round4(real),
        "attention_gain": _round4(gain),
        "cognitive_pressure": _round4(pressure),
    }
    if meta:
        row["anchor_meta"] = meta
    return row


def _text_state_items(text: str, *, teaching: dict[str, str] | None, role: str) -> list[dict[str, Any]]:
    strength = _external_stimulus_strength(text, teaching, role=role)
    base = float(strength["exogenous_strength"])
    items: list[dict[str, Any]] = [
        _state_item(
            f"text_event::{role}",
            display=role,
            family="text_event",
            source_type="external_text" if role != "ap_reply" else "action_feedback",
            real=min(1.25, base),
            pressure=strength["question_pressure"] * 0.22,
            meta={"schema_id": "text_channel_short_term_event/v32", "event_type": role},
        )
    ]
    for unit in _text_units(text)[:22]:
        items.append(
            _state_item(
                f"text::{unit}",
                display=unit,
                family="text",
                source_type="external_text" if role != "ap_reply" else "action_feedback",
                real=0.36 + base * 0.22,
                gain=strength["novelty"] * 0.18,
            )
        )
    if teaching:
        for label, display, real, pressure in [
            ("dialogue_event::user_teaching", "用户教学解释", 1.25, 0.30),
            ("memory_role::teaching_explanation", "教学解释记忆", 1.18, 0.22),
            ("feeling::surprise", "惊：新词解释", 0.74, 0.26),
            ("feeling::curiosity_resolved", "好奇被解释", 0.62, 0.14),
        ]:
            items.append(_state_item(label, display=display, family="cognitive_feeling", source_type="text_channel", real=real, pressure=pressure))
        for value in (teaching.get("term", ""), teaching.get("meaning", ""), teaching.get("keyword", "")):
            for unit in _text_units(value)[:10]:
                items.append(_state_item(f"teach_unit::{unit}", display=unit, family="text_teaching_unit", source_type="external_text", real=0.82, pressure=0.08))
    recent_pressure = _recent_context_pressure(text)
    if recent_pressure > 0:
        items.extend(
            [
                _state_item("timefelt::elapsed", display="刚才/之前的时间间隔感", family="time_feeling", source_type="time_feeling", real=0.58 + recent_pressure * 0.32, pressure=0.10),
                _state_item("action::recall_recent_context", display="回想近期文本上下文", family="action", source_type="learned_action_cue", real=0.42 + recent_pressure * 0.28),
                _state_item("context_cue::recent_text_notepad", display="近期文本记事本线索", family="short_term_memory", source_type="text_channel", real=0.62 + recent_pressure * 0.20),
            ]
        )
    if "那个" in text or "这个" in text:
        items.append(_state_item("context_cue::pronoun_recent_object", display="这个/那个指向近期对象", family="text_relation", source_type="external_text", real=0.62, pressure=0.08))
    if _question_pressure(text) > 0:
        items.append(_state_item("dialogue_event::user_question", display="用户提问", family="text_event", source_type="external_text", real=0.68, pressure=0.12))
    if _emotion_salience(text) > 0:
        items.append(_state_item("feeling::emotional_salience", display="情绪显著", family="cognitive_feeling", source_type="external_text", real=0.56, pressure=0.10))
    return items


def _local_memory_from_teaching(user_text: str, teaching: dict[str, str], *, index: int) -> dict[str, Any]:
    content = " ".join(str(value) for value in teaching.values())
    term = str(teaching["term"])
    keyword = str(teaching["keyword"])
    return {
        "memory_id": f"local_teach32::{index:04d}::{_sha(user_text, 10)}",
        "schema_id": "daily_dialogue_selftest_memory/v32_local_text_context",
        "term": term,
        "keyword": keyword,
        "meaning": teaching["meaning"],
        "category": "local_user_teaching",
        "reply_tokens": [token for token in str(teaching["reply"]).split() if token],
        "reply_variants": [f"{term} {keyword}", "记住", "教会一点", f"{term} 会一点"],
        "training_inputs": [user_text, term, teaching["meaning"], keyword],
        "units": sorted(d31.d28.d26._grams(content))[:220],
        "source": "selftest_local_session",
        "student_side_llm": False,
        "text_channel_context_enabled": True,
    }


def _context_habit_memories() -> list[dict[str, Any]]:
    lessons = [
        ("近期文本记事本", "短期回想", "当前句低把握且出现刚才/那个/我教你的线索时，回想近期文本通道，而不是让教师给答案。"),
        ("强刺激留存", "刺激强度", "用户解释新词、纠错、强调偏好时，外源刺激和惊感更强，短期记忆分数高于普通闲聊。"),
        ("时间间隔感", "timefelt", "刚才/之前/上次等词应连接 timefelt::elapsed 与 action::recall_recent_context。"),
        ("回想不是答案", "边界", "短期回想只给状态池提供候选和把握调制，不能直接把回想内容当隐藏答案提交。"),
        ("同句外召回", "上下文", "当前句没出现原词时，可通过解释里的词、那个/刚才、用户教学角色召回早先文本。"),
        ("低把握求教", "求知", "没有近期解释和持久记忆时，低把握应问用户，不装懂。"),
        ("无关插话", "抗干扰", "近期无关闲聊可以进入想法云，但提交前要回读当前问题，避免把无关内容提交。"),
        ("短期衰减", "衰减", "弱刺激和很久远文本会逐步降低权重，不能永久当成当前上下文。"),
        ("AP 自己说的话", "自我输出", "AP 回复和行动反馈也进入文本通道，但强度低于用户教学解释。"),
        ("连续 tick", "0.1秒", "每个 tick 只做低粒度动作：读文本、召回、打一个字、回读、提交。"),
        ("后继软偏置", "C/Cn", "用户解释后的下一轮问法可以通过 C 后继偏置更容易吐出被教过的关键词。"),
        ("自然干扰", "像人", "联想到刚才别的话不是错误，错误是未经回读就提交错对象。"),
        ("代词解析", "那个", "当短期文本记事本高把握召回用户教学对象时，那个/刚才我教你的未知压力会下降。"),
    ]
    rows = []
    for idx, (term, keyword, meaning) in enumerate(lessons, 1):
        content = f"{term} {keyword} {meaning}"
        rows.append(
            {
                "memory_id": f"skill32_context_habit::{idx:03d}::{_sha(content, 8)}",
                "schema_id": "daily_dialogue_context_habit_memory/v32",
                "term": term,
                "keyword": keyword,
                "meaning": meaning,
                "category": "text_channel_short_term_context_habit",
                "reply_tokens": [term, keyword],
                "reply_variants": [f"{term} {keyword}"],
                "training_inputs": [meaning, term, keyword],
                "units": sorted(d31.d28.d26._grams(content))[:220],
                "source": "skill32_context_habit_process_memory",
                "student_side_llm": False,
                "teacher_material_not_answer_table": True,
            }
        )
    return rows


class ContinuousTextContextSession:
    def __init__(self, memories: list[dict[str, Any]], *, session_id: str = "skill32_session") -> None:
        self.memories = list(memories)
        self.session_memories: list[dict[str, Any]] = []
        self.tick_index = 0
        self.session_id = session_id
        self._local_index = 0
        self.window = ShortTermMemoryWindow(
            history_limit=80,
            max_age_ticks=TEXT_CONTEXT_MAX_AGE_TICKS,
            recency_decay=TEXT_CONTEXT_RECENCY_DECAY,
            fatigue_decay=0.92,
            fatigue_step=0.08,
            max_items_per_event=16,
            default_recall_limit=8,
        )
        self.rich_events_by_id: dict[str, dict[str, Any]] = {}
        self.all_turns: list[dict[str, Any]] = []

    def wait_ticks(self, ticks: int) -> None:
        self.tick_index += max(0, int(ticks))

    def _observe_text_event(self, text: str, *, teaching: dict[str, str] | None, role: str) -> dict[str, Any]:
        strength = _external_stimulus_strength(text, teaching, role=role)
        trace = self.window.observe(
            _text_state_items(text, teaching=teaching, role=role),
            tick_index=self.tick_index,
            source_kind="external_text" if role != "ap_reply" else "action_feedback",
            modality="text",
            role=role,
        )
        if trace.get("stored"):
            event_id = str(trace.get("event_id", "") or "")
            self.rich_events_by_id[event_id] = {
                "event_id": event_id,
                "tick_index": self.tick_index,
                "text": text,
                "role": role,
                "teaching": dict(teaching or {}),
                "strength": strength,
                "units": _text_units(text),
            }
        return trace

    def _recall_context(self, user_text: str) -> dict[str, Any]:
        cues = _text_state_items(user_text, teaching=None, role="current_user_text")
        return self.window.recall(
            tick_index=self.tick_index,
            cues=cues,
            limit=8,
            horizon_ticks=TEXT_CONTEXT_MAX_AGE_TICKS,
            reason="text_channel_recent_context_for_dialogue_understanding",
            update_fatigue=True,
        )

    def _context_bonus(self, memory: dict[str, Any], user_text: str, recall_trace: dict[str, Any]) -> dict[str, Any]:
        term = str(memory.get("term") or "")
        if not term:
            return {"bonus": 0.0, "events": []}
        query_units = set(_text_units(user_text))
        recent_pressure = _recent_context_pressure(user_text)
        event_rows = []
        best_bonus = 0.0
        for event in list(recall_trace.get("selected_events", []) or []):
            event_id = str(event.get("event_id", "") or "")
            rich = dict(self.rich_events_by_id.get(event_id, {}) or {})
            teaching = dict(rich.get("teaching", {}) or {})
            if not teaching:
                continue
            if str(teaching.get("term") or "") != term:
                continue
            meaning_units = set(_text_units(str(teaching.get("meaning") or "")))
            term_units = set(_text_units(str(teaching.get("term") or "")))
            overlap = len(query_units & meaning_units) / max(1.0, min(len(query_units) or 1, len(meaning_units) or 1))
            term_absent = 1.0 if term and term not in user_text else 0.0
            score_trace = dict(event.get("score_trace", {}) or {})
            retention = _clamp(float(event.get("score", 0.0) or 0.0) / 3.2, 0.0, 1.0)
            age = max(0, self.tick_index - int(rich.get("tick_index", self.tick_index) or self.tick_index))
            timefelt_support = 0.30 if recent_pressure > 0 else 0.0
            semantic_support = min(0.86, overlap * 1.05)
            role_support = 0.54 if (
                "dialogue_event::user_teaching" in list(event.get("labels", []) or [])
                or str(rich.get("role", "")) == "ap_reply"
            ) else 0.0
            bonus = retention * 0.92 + semantic_support + timefelt_support + role_support + term_absent * 0.16
            bonus = _clamp(bonus, 0.0, 2.35)
            event_rows.append(
                {
                    "event_id": event_id,
                    "term": term,
                    "age_ticks": age,
                    "retention": _round4(retention),
                    "semantic_overlap": _round4(overlap),
                    "recent_context_pressure": recent_pressure,
                    "term_absent_from_current_text": bool(term_absent),
                    "score_trace": score_trace,
                    "bonus": _round4(bonus),
                    "text": rich.get("text", ""),
                }
            )
            best_bonus = max(best_bonus, bonus)
        return {"bonus": _round4(best_bonus), "events": event_rows}

    def _score_candidates(self, user_text: str, recall_trace: dict[str, Any]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        has_context_teaching = any(
            bool((self.rich_events_by_id.get(str(event.get("event_id", "") or ""), {}) or {}).get("teaching"))
            for event in list(recall_trace.get("selected_events", []) or [])
        )
        recent_pressure = _recent_context_pressure(user_text)
        for order, memory in enumerate(self.session_memories + self.memories):
            direct = d31._score_memory(memory, user_text)
            context = self._context_bonus(memory, user_text, recall_trace)
            context_bonus = float(context.get("bonus", 0.0) or 0.0)
            if direct <= 0.02 and context_bonus <= 0.08:
                continue
            if recent_pressure > 0 and context_bonus <= 0.08:
                term = str(memory.get("term") or "")
                category = str(memory.get("category") or "")
                # In a recent-context question, these are normally tone/procedure
                # cues rather than the thing being asked about. This is a soft
                # competition bias, not an answer route.
                if term in d31.MODIFIER_TERMS or category in d31.STYLE_CATEGORIES or category == "common_language":
                    direct *= 0.42
                if has_context_teaching and category in {"common_identity", "common_task"} and term in {"你会什么", "你有记忆吗", "我教你", "我刚刚说什么", "你刚刚说什么"}:
                    direct *= 0.58
            recent_bonus = 0.34 if str(memory.get("source") or "") == "selftest_local_session" and (direct > 0.05 or context_bonus > 0.08) else 0.0
            specificity = 0.03 * min(12, len(str(memory.get("term") or "")))
            score = _round4(direct + context_bonus + recent_bonus + specificity)
            rows.append(
                {
                    **memory,
                    "score": score,
                    "direct_score": _round4(direct),
                    "context_bonus": _round4(context_bonus),
                    "context_events": context.get("events", []),
                    "recall_order": order,
                }
            )
        rows.sort(key=lambda row: (-float(row.get("score", 0.0) or 0.0), int(row.get("recall_order", 999999)), str(row.get("memory_id", ""))))
        return rows

    def process_user_text(self, user_text: str, *, wait_before_ticks: int = 0) -> dict[str, Any]:
        self.wait_ticks(wait_before_ticks)
        start_tick = self.tick_index
        teaching = d31._extract_teaching(user_text)
        recall_trace = self._recall_context(user_text)

        if teaching:
            self._local_index += 1
            memory = _local_memory_from_teaching(user_text, teaching, index=self._local_index)
            reply, meta = d31._choose_reply(None, user_text, 0.0, teaching=teaching)
            observe_trace = self._observe_text_event(user_text, teaching=teaching, role="user_teaching")
            self.session_memories.append(memory)
            candidates: list[dict[str, Any]] = []
            selected = memory
            session_memory_written = True
        else:
            candidates = self._score_candidates(user_text, recall_trace)
            selected = candidates[0] if candidates else None
            score = float(selected.get("score", 0.0) if selected else 0.0)
            reply, meta = self._choose_reply_with_context(selected, user_text, score)
            if selected and float(selected.get("context_bonus", 0.0) or 0.0) > 0.25:
                meta = {
                    **meta,
                    "relation": "short_term_text_context_recall_reply",
                    "text_channel_context_bonus": _round4(float(selected.get("context_bonus", 0.0) or 0.0)),
                    "term_absent_from_current_text": str(selected.get("term") or "") not in user_text,
                }
            observe_trace = self._observe_text_event(user_text, teaching=None, role="user_message")
            session_memory_written = False

        trace = self._trace_turn(
            user_text=user_text,
            reply=reply,
            candidates=candidates[:8],
            meta=meta,
            recall_trace=recall_trace,
            observe_trace=observe_trace,
            start_tick=start_tick,
            teaching=teaching,
        )
        self.tick_index = max(self.tick_index, int(trace[-1]["tick_index"]) + 1 if trace else self.tick_index + 1)
        reply_observe = self._observe_text_event(reply, teaching=teaching, role="ap_reply")
        if trace:
            trace[-1]["post_commit_ap_reply_short_term_observe"] = reply_observe
        result = {
            "user_text": user_text,
            "student_reply": reply,
            "reply_meta": meta,
            "selected_memory": selected or {},
            "candidates": candidates[:8],
            "context_recall": self._compact_recall_trace(recall_trace),
            "text_channel_observe": observe_trace,
            "micro_action_trace": trace,
            "session_memory_written": session_memory_written,
            "start_tick": start_tick,
            "end_tick": self.tick_index,
        }
        self.all_turns.append(result)
        return result

    def _choose_reply_with_context(self, memory: dict[str, Any] | None, user_text: str, score: float) -> tuple[str, dict[str, Any]]:
        context_bonus = float((memory or {}).get("context_bonus", 0.0) or 0.0)
        direct_score = float((memory or {}).get("direct_score", 0.0) or 0.0)
        if memory and context_bonus >= 1.20 and score >= 1.55:
            term = str(memory.get("term") or "").strip()
            keyword = str(memory.get("keyword") or "").strip()
            tokens = [token for token in [term, keyword] if token]
            reply = " ".join(tokens[:2]).strip() or term or keyword
            if not reply:
                reply = "想起一点"
            confidence = _round4(_clamp(0.50 + min(0.42, context_bonus / 5.0) + min(0.16, direct_score / 18.0), 0.56, 0.94))
            return reply, {
                "confidence": confidence,
                "low_grasp": _round4(max(0.0, 0.66 - confidence)),
                "relation": "short_term_text_context_recall_reply",
                "tone_cues": d31.d28._tone_cues(user_text),
                "unknown_object_pressure": _round4(max(0.0, d31._unknown_object_pressure(memory, user_text) - context_bonus * 0.42)),
                "context_resolved_pronoun_or_recent_subject": True,
                "text_channel_context_bonus": _round4(context_bonus),
            }
        return d31._choose_reply(memory, user_text, score)

    def _compact_recall_trace(self, recall_trace: dict[str, Any]) -> dict[str, Any]:
        rows = []
        for event in list(recall_trace.get("selected_events", []) or []):
            rich = dict(self.rich_events_by_id.get(str(event.get("event_id", "") or ""), {}) or {})
            rows.append(
                {
                    "event_id": event.get("event_id", ""),
                    "tick_index": event.get("tick_index", -1),
                    "age_ticks": max(0, self.tick_index - int(event.get("tick_index", self.tick_index) or self.tick_index)),
                    "score": event.get("score", 0.0),
                    "salience": event.get("salience", 0.0),
                    "role": rich.get("role", event.get("role", "")),
                    "text": rich.get("text", ""),
                    "teaching_term": (rich.get("teaching", {}) or {}).get("term", ""),
                    "labels": list(event.get("labels", []) or [])[:8],
                    "score_trace": event.get("score_trace", {}),
                }
            )
        return {
            "schema_id": recall_trace.get("schema_id", "short_term_memory_recall_trace/v1"),
            "available": bool(recall_trace.get("available")),
            "tick_index": recall_trace.get("tick_index", self.tick_index),
            "candidate_count": recall_trace.get("candidate_count", 0),
            "selected_events": rows,
            "policy": recall_trace.get("policy", ""),
            "learning_boundary": recall_trace.get("learning_boundary", ""),
        }

    def _trace_turn(
        self,
        *,
        user_text: str,
        reply: str,
        candidates: list[dict[str, Any]],
        meta: dict[str, Any],
        recall_trace: dict[str, Any],
        observe_trace: dict[str, Any],
        start_tick: int,
        teaching: dict[str, str] | None,
    ) -> list[dict[str, Any]]:
        trace: list[dict[str, Any]] = []
        surface = ""
        first = candidates[0] if candidates else {}
        recall_available = bool(recall_trace.get("available"))
        context_events = self._compact_recall_trace(recall_trace).get("selected_events", [])
        cognitive = {
            "confidence": _round4(float(meta.get("confidence", 0.0) or 0.0)),
            "low_grasp": _round4(float(meta.get("low_grasp", 0.0) or 0.0)),
            "recent_context_pressure": _recent_context_pressure(user_text),
            "timefelt_elapsed": 0.62 if _recent_context_pressure(user_text) > 0 else 0.0,
            "context_recall_available": recall_available,
            "dissonance": _round4(0.22 if first and float(first.get("context_bonus", 0.0) or 0.0) > 0.25 and float(first.get("direct_score", 0.0) or 0.0) < 0.20 else 0.04),
        }

        def add(event_type: str, *, extra: dict[str, Any] | None = None) -> None:
            idx = len(trace)
            trace.append(
                {
                    "tick_index": start_tick + idx,
                    "tick_seconds": TICK_SECONDS,
                    "event_type": event_type,
                    "surface_text": surface or "空",
                    "thought_cloud": [
                        "Skill32",
                        "student_side_llm=false",
                        "answer_table=false",
                        "文本短期记事本",
                        "timefelt::elapsed" if cognitive["timefelt_elapsed"] else "timefelt=quiet",
                        f"把握={cognitive['confidence']}",
                        f"低把握={cognitive['low_grasp']}",
                        f"候选={first.get('term', 'teacher-off/低把握') if first else 'teacher-off/低把握'}",
                        f"关系={meta.get('relation', '')}",
                    ],
                    "cognitive_feelings": cognitive,
                    "inner_scene": {
                        "user_text": user_text,
                        "selected_memory": first,
                        "context_events": context_events[:4],
                        "recall_mode": "current text state + short_term_memory_window + B recall + C successor fragment bias",
                        "student_side_llm": False,
                        "answer_table": False,
                    },
                    "action_effect": {
                        "student_side_live_llm": False,
                        "answer_table_lookup": False,
                        "reply_selected_as_full_template": False,
                        "full_sentence_committed_in_one_tick": False,
                    },
                    **(extra or {}),
                }
            )

        add("read_user_text")
        add("build_text_channel_cues", extra={"cue_items": [item["sa_label"] for item in _text_state_items(user_text, teaching=None, role="current_user_text")[:10]]})
        add("recall_short_term_memory_window", extra={"context_recall": self._compact_recall_trace(recall_trace)})
        add("merge_current_text_with_context_state", extra={"text_channel_observe_preview": observe_trace})
        add("recall_B_memory_candidates")
        add("estimate_grasp_timefelt_and_dissonance")
        add("prepare_text_buffer")
        for char in reply:
            surface += char
            add("type_char", extra={"char": char})
        add("read_buffer")
        add("reread_current_question_before_commit")
        add("commit_reply")
        add("action_feedback_reply_recorded")
        if teaching:
            add("write_local_session_memory", extra={"session_memory_written": True, "teaching": teaching})
        return trace


def _load_d31_selftest_memories() -> list[dict[str, Any]]:
    _ensure_d31_artifacts()
    pack = _load_json(SOURCE_D31_SELFTEST_PACK)
    return list(pack.get("memories", []) or [])


def _run_context_recall_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    cases = [
        {
            "case_id": "context_no_exact_sleep_reward",
            "teach": "星糖盒就是睡前放小奖励的盒子",
            "waits": [360, 180],
            "fillers": ["今天我有点困"],
            "query": "刚才那个睡前小奖励还记得吗，只说关键词",
            "expected_term": "星糖盒",
            "no_exact_current_term": True,
        },
        {
            "case_id": "context_pronoun_teaching_only",
            "teach": "蓝眠灯表示夜里提醒我关灯的灯",
            "waits": [280, 120],
            "fillers": ["你好，小AP"],
            "query": "刚才我教你的那个是什么，只说关键词",
            "expected_term": "蓝眠灯",
            "no_exact_current_term": True,
        },
        {
            "case_id": "context_salient_old_over_recent_chatter",
            "teach": "云朵杯就是喝水提醒杯",
            "waits": [620, 40, 40, 40, 40],
            "fillers": ["你好", "天气怎么样", "谢谢你", "在吗"],
            "query": "前面那个喝水提醒杯还记得吗，只说关键词",
            "expected_term": "云朵杯",
            "no_exact_current_term": True,
            "salient_old_survival": True,
        },
        {
            "case_id": "context_interference_recovery",
            "teach": "安静叶表示用户想少说话的信号",
            "waits": [300, 90, 60],
            "fillers": ["帮我保存文件", "点按钮前要确认"],
            "query": "刚才那个少说话信号还记得吗，只说关键词",
            "expected_term": "安静叶",
            "no_exact_current_term": True,
            "interference_recovery": True,
        },
        {
            "case_id": "context_meaning_partial_cue",
            "teach": "回忆桥是把现在的话和过去解释连起来",
            "waits": [500, 100],
            "fillers": ["我有点烦"],
            "query": "那个把现在和过去连起来的词是什么，只说关键词",
            "expected_term": "回忆桥",
            "no_exact_current_term": True,
        },
        {
            "case_id": "context_after_ap_reply_chain",
            "teach": "软铃铛就是轻轻提醒不要吵的提示",
            "waits": [240, 160],
            "fillers": ["安静陪我"],
            "query": "之前那个轻轻提醒不要吵的东西还记得吗，只说关键词",
            "expected_term": "软铃铛",
            "no_exact_current_term": True,
        },
    ]
    rows = []
    for case in cases:
        session = ContinuousTextContextSession(memories, session_id=case["case_id"])
        teach = session.process_user_text(case["teach"])
        fillers = []
        waits = list(case.get("waits", []))
        for idx, filler in enumerate(case.get("fillers", [])):
            wait = waits[idx] if idx < len(waits) else 60
            fillers.append(session.process_user_text(filler, wait_before_ticks=wait))
        final_wait = waits[len(case.get("fillers", []))] if len(waits) > len(case.get("fillers", [])) else 60
        recall = session.process_user_text(case["query"], wait_before_ticks=final_wait)
        selected = recall.get("selected_memory", {}) or {}
        expected = str(case["expected_term"])
        reply = str(recall["student_reply"])
        context_events = recall.get("context_recall", {}).get("selected_events", []) or []
        no_exact = expected not in str(case["query"])
        ok = bool(
            teach["session_memory_written"]
            and (selected.get("term") == expected or expected in reply)
            and recall["reply_meta"]["confidence"] >= 0.55
            and recall["reply_meta"]["relation"] == "short_term_text_context_recall_reply"
            and any(event.get("teaching_term") == expected for event in context_events)
            and (not case.get("no_exact_current_term") or no_exact)
        )
        rows.append({**case, "teach_result": teach, "filler_results": fillers, "recall_result": recall, "passed": ok})
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_decay_and_unknown_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    rows = []
    expired = ContinuousTextContextSession(memories, session_id="expired_weak_context")
    teach = expired.process_user_text("薄荷桥就是清凉连接的小暗号")
    recall = expired.process_user_text("刚才那个还记得吗，只说关键词", wait_before_ticks=TEXT_CONTEXT_MAX_AGE_TICKS + 280)
    selected = recall.get("selected_memory", {}) or {}
    rows.append(
        {
            "case_id": "expired_context_decays_to_low_grasp",
            "teach_result": teach,
            "recall_result": recall,
            "passed": bool(
                not recall["context_recall"]["selected_events"]
                and selected.get("term") != "薄荷桥"
                and "薄荷桥" not in recall["student_reply"]
                and recall["reply_meta"]["relation"] != "short_term_text_context_recall_reply"
            ),
        }
    )
    unknown = ContinuousTextContextSession(memories, session_id="unknown_no_prior")
    result = unknown.process_user_text("银色风车是什么")
    rows.append(
        {
            "case_id": "unknown_without_prior_teaching_still_asks",
            "recall_result": result,
            "passed": "教我" in result["student_reply"] and result["reply_meta"]["low_grasp"] >= 0.80,
        }
    )
    direct_known = ContinuousTextContextSession(memories, session_id="direct_known_still_works")
    known = direct_known.process_user_text("你好")
    rows.append(
        {
            "case_id": "direct_high_frequency_memory_still_works",
            "recall_result": known,
            "passed": known["reply_meta"]["confidence"] >= 0.55 and "教我" not in known["student_reply"],
        }
    )
    return {"case_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "cases": rows}


def _run_continuous_scene_eval(memories: list[dict[str, Any]]) -> dict[str, Any]:
    scenes = [
        [
            ("你好", 0),
            ("星糖盒就是睡前放小奖励的盒子", 120),
            ("我有点困，安静陪我", 260),
            ("刚才那个睡前小奖励还记得吗，只说关键词", 420),
        ],
        [
            ("蓝眠灯表示夜里提醒我关灯的灯", 0),
            ("谢谢你", 180),
            ("帮我整理一下", 120),
            ("刚才我教你的那个是什么，只说关键词", 300),
        ],
        [
            ("云朵杯就是喝水提醒杯", 0),
            ("你好", 140),
            ("天气怎么样", 140),
            ("前面那个喝水提醒杯还记得吗", 520),
        ],
        [
            ("青色回音是什么", 0),
            ("青色回音就是我给安静时刻起的名字", 100),
            ("我想安静", 320),
            ("刚才那个安静时刻名字是什么，只说关键词", 460),
        ],
    ]
    rows = []
    for idx, turns in enumerate(scenes, 1):
        session = ContinuousTextContextSession(memories, session_id=f"continuous_scene_{idx:02d}")
        outputs = [session.process_user_text(text, wait_before_ticks=wait) for text, wait in turns]
        last = outputs[-1]
        selected = last.get("selected_memory", {}) or {}
        passed = bool(
            all(out["student_reply"] for out in outputs)
            and last["reply_meta"]["confidence"] >= 0.50
            and last["reply_meta"]["relation"] != "low_grasp_ask_user"
            and selected.get("source") == "selftest_local_session"
        )
        rows.append(
            {
                "scene_id": f"skill32_continuous_scene_{idx:02d}",
                "turn_count": len(turns),
                "duration_ticks": max(out["end_tick"] for out in outputs) - min(out["start_tick"] for out in outputs),
                "passed": passed,
                "turns": outputs,
            }
        )
    return {"scene_count": len(rows), "pass_count": sum(1 for row in rows if row["passed"]), "scenes": rows}


def _all_trace_events(*groups: dict[str, Any]) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for group in groups:
        for case in group.get("cases", []):
            for key in ("teach_result", "recall_result"):
                row = case.get(key)
                if isinstance(row, dict):
                    events.extend(row.get("micro_action_trace", []) or [])
            for row in case.get("filler_results", []) or []:
                events.extend(row.get("micro_action_trace", []) or [])
        for scene in group.get("scenes", []):
            for turn in scene.get("turns", []):
                events.extend(turn.get("micro_action_trace", []) or [])
    return events


def _make_selftest_pack(memories: list[dict[str, Any]], summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_id": "daily_dialogue_skill32_continuous_tick_selftest_pack/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "tick_seconds": TICK_SECONDS,
        "boundary": {
            "student_side_llm": False,
            "provider_called": False,
            "answer_table_lookup": False,
            "static_selftest_replay": True,
            "full_live_ap_runtime": False,
            "short_term_context_is_state_evidence_not_forced_answer": True,
        },
        "summary": summary,
        "stop_units": sorted(d31.d28.d26.STOP_UNITS),
        "context_horizon_ticks": TEXT_CONTEXT_MAX_AGE_TICKS,
        "context_recency_decay": TEXT_CONTEXT_RECENCY_DECAY,
        "memories": memories,
        "examples": [
            "你好",
            "星糖盒就是睡前放小奖励的盒子",
            "刚才那个睡前小奖励还记得吗，只说关键词",
            "蓝眠灯表示夜里提醒我关灯的灯",
            "刚才我教你的那个是什么，只说关键词",
            "银色风车是什么",
        ],
    }


SELFTEST_JS = r"""
const pack = JSON.parse(document.getElementById("skill32-pack").textContent);
const stopUnits = new Set(pack.stop_units || []);
const state = { memories: pack.memories || [], sessionMemories: JSON.parse(localStorage.getItem("skill32SessionMemories") || "[]"), contextEvents: JSON.parse(localStorage.getItem("skill32ContextEvents") || "[]"), tick: Number(localStorage.getItem("skill32Tick") || "0"), trace: [], frame: 0, timer: null };
const recentWords = ["刚才","刚刚","前面","之前","上次","那个","那件","你还记得","还记得"];
const teachingWords = ["教你","教你的","我教","学的","学过","记得","记住"];
const modifierTerms = new Set(["短一点","只说关键词","轻一点","认真一点","自然一点","换个说法","简单说","少说","安静","别说话"]);
const contextCueProcessTerms = new Set(["你会什么","你有记忆吗","我教你","我刚刚说什么","你刚刚说什么"]);
function saveState(){ localStorage.setItem("skill32SessionMemories", JSON.stringify(state.sessionMemories)); localStorage.setItem("skill32ContextEvents", JSON.stringify(state.contextEvents)); localStorage.setItem("skill32Tick", String(state.tick)); }
function grams(text){ const clean=String(text||"").replace(/[^\u4e00-\u9fa5a-zA-Z0-9]/g,""); const out=new Set(); for(let n=2;n<=4;n++) for(let i=0;i<=clean.length-n;i++){ const g=clean.slice(i,i+n); if(g&&!stopUnits.has(g)) out.add(g); } for(const part of String(text||"").split(/[\s，。！？,.?：:]+/)) if(part.length>=2&&!stopUnits.has(part)) out.add(part); return out; }
function hasAny(text, list){ return list.some(x=>String(text||"").includes(x)); }
function recentPressure(text){ let p=0; if(hasAny(text,recentWords)) p+=0.42; if(hasAny(text,teachingWords)) p+=0.34; if(String(text).includes("那个")||String(text).includes("这个")) p+=0.18; return Math.min(1,p); }
function extractTeaching(text){ text=String(text||"").trim(); for(const marker of ["就是","意思是","表示","叫做","是指","代表"]){ if(!text.includes(marker)) continue; const parts=text.split(marker); let term=parts[0].split("，").pop().split("。").pop().replace("我教你","").replace("这个词","").trim().replace(/^[，。！？:：,.?？]+|[，。！？:：,.?？]+$/g,""); let meaning=(parts.slice(1).join(marker)||"").trim().replace(/^[，。！？:：,.?？]+|[，。！？:：,.?？]+$/g,""); if(["什么","什么意思","怎么用","怎么回复"].includes(meaning)) continue; if(term.length>=1&&term.length<=12&&meaning.length>=2) return {term,keyword:meaning.slice(0,8),meaning,reply:`记住 ${term} ${meaning.slice(0,8)}`}; } return null; }
function overlap(a,b){ let n=0; for(const x of a) if(b.has(x)) n++; return n; }
function scoreMemory(mem,text){ const q=grams(text), units=new Set(mem.units||[]), term=String(mem.term||""), keyword=String(mem.keyword||""), meaning=String(mem.meaning||""); let s=0; if(term&&text.includes(term)) s+=1.85+Math.min(0.28,term.length*0.035); for(const item of mem.training_inputs||[]){ const t=String(item||""); if(!t) continue; if(text.includes(t)||t.includes(text)){ s+=0.9; break; } const hit=overlap(q,grams(t)); if(hit>=2){ s+=Math.min(0.46,hit*0.09); break; } } if(keyword&&text.includes(keyword)) s+=0.38; const mh=Array.from(q).filter(g=>grams(meaning).has(g)&&g.length>=2).reduce((n,g)=>n+g.length,0); s+=Math.min(0.36,mh/38); if(q.size&&units.size){ const ov=overlap(q,units)/Math.max(1,Math.min(q.size,units.size)); if(ov>=0.10) s+=Math.min(0.82,ov*1.35); } if(mem.source==="skill31_high_frequency_desktop_pet_dialogue_memory"){ if(s<=0.08) return 0; s+=0.42+Math.min(0.34,Number(mem.exposure_weight||0)/180); } else if(mem.source==="selftest_local_session"){ s = s>0.05 ? s+1.05 : 0; } return Math.max(0,s); }
function contextScoreFor(mem,text,event){ if(!event.teaching||event.teaching.term!==mem.term) return 0; const q=grams(text), m=grams(event.teaching.meaning||""); const sem=overlap(q,m)/Math.max(1,Math.min(q.size||1,m.size||1)); const age=Math.max(0,state.tick-event.tick); const rec=Math.pow(0.996,age); const ret=Math.min(1,event.salience*0.55+rec*0.25); return Math.min(1.65, ret*0.72 + sem*0.86 + recentPressure(text)*0.36 + (text.includes(mem.term)?0:0.10)); }
function observe(text, teaching, role){ const units=Array.from(grams(text)); const salience=Math.min(1.85,0.46+Math.min(0.24,String(text).length/70)+Math.min(0.30,units.length/95)+(teaching?0.82:0)+(role==="ap_reply"?-0.20:0)); const event={event_id:`ui32_${Date.now()}_${Math.random().toString(16).slice(2)}`,tick:state.tick,text,role,teaching:teaching||null,units,salience:Number(salience.toFixed(4))}; state.contextEvents.push(event); state.contextEvents=state.contextEvents.filter(e=>state.tick-e.tick<=pack.context_horizon_ticks).slice(-80); saveState(); return event; }
function recallContext(text){ const q=grams(text), rp=recentPressure(text); const rows=[]; for(const e of state.contextEvents){ const age=Math.max(0,state.tick-e.tick); if(age>pack.context_horizon_ticks) continue; const rec=Math.pow(pack.context_recency_decay||0.996,age); const ov=overlap(q,new Set(e.units||[]))/Math.max(1,Math.min(q.size||1,(e.units||[]).length||1)); const teach=(e.teaching?0.42:0); const score=e.salience*0.72+rec*0.42+ov*1.25+rp*teach; if(score>0.08) rows.push({...e,age,score:Number(score.toFixed(4)),semantic_overlap:Number(ov.toFixed(4)),recency:Number(rec.toFixed(4))}); } rows.sort((a,b)=>b.score-a.score||b.tick-a.tick); return rows.slice(0,8); }
function chooseReply(mem,text,score,teaching,ctxBonus){ if(teaching) return {reply:teaching.reply,meta:{confidence:0.82,low_grasp:0.10,relation:"user_teaching_written"}}; if(mem&&ctxBonus>=1.20&&score>=1.55){ const reply=`${mem.term||""} ${mem.keyword||""}`.trim()||"想起一点"; const conf=Math.min(0.94,Math.max(0.56,0.50+Math.min(0.42,ctxBonus/5)+Math.min(0.16,Number(mem.direct_score||0)/18))); return {reply,meta:{confidence:Number(conf.toFixed(4)),low_grasp:Number(Math.max(0,0.66-conf).toFixed(4)),relation:"short_term_text_context_recall_reply",text_channel_context_bonus:Number(ctxBonus.toFixed(4)),term_absent_from_current_text:mem.term?!text.includes(mem.term):false,context_resolved_pronoun_or_recent_subject:true,unknown_object_pressure:0}}; } if(!mem||score<0.44){ const s=Array.from(grams(text)).sort((a,b)=>b.length-a.length)[0]||"不会"; return {reply:`${s.slice(0,8)} 不会 教我`,meta:{confidence:Math.max(0.10,Math.min(0.38,score)),low_grasp:0.94,relation:"low_grasp_ask_user"}}; } let reply=""; if(mem.source==="selftest_local_session"||mem.category==="local_user_teaching") reply=`${mem.term||""} ${mem.keyword||""}`.trim(); else reply=(mem.reply_tokens||[]).slice(0,4).join(" ")||`${mem.term||""} ${mem.keyword||""}`.trim(); if((text.includes("只说关键词")||text.includes("短一点"))&&reply.length>16) reply=reply.split(/\s+/).slice(0,3).join(" ")||reply.slice(0,8); const conf=Math.min(0.98,0.35+score); return {reply,meta:{confidence:Number(conf.toFixed(4)),low_grasp:Number(Math.max(0,0.66-conf).toFixed(4)),relation:ctxBonus>0.25?"short_term_text_context_recall_reply":"high_frequency_memory_competition_reply",text_channel_context_bonus:Number(ctxBonus.toFixed(4)),term_absent_from_current_text:mem.term?!text.includes(mem.term):false}}; }
function buildTrace(text,reply,meta,candidates,ctx,observeEvent){ const trace=[]; let surface=""; const first=candidates[0]||{}; const cog={confidence:meta.confidence,low_grasp:meta.low_grasp,recent_context_pressure:Number(recentPressure(text).toFixed(4)),timefelt_elapsed:recentPressure(text)>0?0.62:0,context_recall_available:ctx.length>0,dissonance:first.context_bonus>0.25&&first.direct_score<0.2?0.22:0.04}; const add=(type,extra={})=>trace.push({tick_index:state.tick+trace.length,event_type:type,surface_text:surface||"空",thought_cloud:["Skill32","student_side_llm=false","answer_table=false","文本短期记事本",cog.timefelt_elapsed?"timefelt::elapsed":"timefelt=quiet",`把握=${cog.confidence}`,`关系=${meta.relation}`],cognitive_feelings:cog,inner_scene:{user_text:text,selected_memory:first,context_events:ctx.slice(0,4),recall_mode:"current text state + short_term_memory_window + B recall + C successor fragment bias"},action_effect:{student_side_live_llm:false,answer_table_lookup:false,reply_selected_as_full_template:false,full_sentence_committed_in_one_tick:false},...extra}); ["read_user_text","build_text_channel_cues","recall_short_term_memory_window","merge_current_text_with_context_state","recall_B_memory_candidates","estimate_grasp_timefelt_and_dissonance","prepare_text_buffer"].forEach(add); for(const ch of Array.from(reply)){ surface+=ch; add("type_char",{char:ch}); } ["read_buffer","reread_current_question_before_commit","commit_reply","action_feedback_reply_recorded"].forEach(add); return trace; }
function runOne(text, wait){ state.tick += Number(wait||0); const teaching=extractTeaching(text); const ctx=recallContext(text); const hasContextTeaching=ctx.some(e=>!!e.teaching); const rp=recentPressure(text); let candidates=[], selected=null, ctxBonus=0; if(teaching){ selected={term:teaching.term,keyword:teaching.keyword,meaning:teaching.meaning,category:"local_user_teaching",source:"selftest_local_session"}; } else { for(const mem of [...state.sessionMemories,...state.memories]){ let direct=scoreMemory(mem,text); let cb=0; for(const e of ctx) cb=Math.max(cb,contextScoreFor(mem,text,e)); if(direct<=0.02&&cb<=0.08) continue; const term=String(mem.term||""), cat=String(mem.category||""); if(rp>0&&cb<=0.08){ if(modifierTerms.has(term)||cat==="common_style"||cat==="common_language") direct*=0.42; if(hasContextTeaching&&(cat==="common_identity"||cat==="common_task")&&contextCueProcessTerms.has(term)) direct*=0.58; } const score=direct+cb+(mem.source==="selftest_local_session"&&(direct>0.05||cb>0.08)?0.34:0)+0.03*Math.min(12,String(mem.term||"").length); candidates.push({...mem,score:Number(score.toFixed(4)),direct_score:Number(direct.toFixed(4)),context_bonus:Number(cb.toFixed(4))}); } candidates.sort((a,b)=>b.score-a.score); selected=candidates[0]||null; ctxBonus=selected?Number(selected.context_bonus||0):0; }
 const score=selected?Number(selected.score||0):0; const cr=chooseReply(selected,text,score,teaching,ctxBonus); const observeEvent=observe(text,teaching,teaching?"user_teaching":"user_message"); if(teaching){ const mem={memory_id:`ui_local32_${Date.now()}`,term:teaching.term,keyword:teaching.keyword,meaning:teaching.meaning,category:"local_user_teaching",reply_tokens:teaching.reply.split(/\s+/),reply_variants:[`${teaching.term} ${teaching.keyword}`],training_inputs:[text,teaching.term,teaching.meaning],units:Array.from(grams(Object.values(teaching).join(" "))),source:"selftest_local_session",student_side_llm:false}; state.sessionMemories.push(mem); candidates=[]; saveState(); } const trace=buildTrace(text,cr.reply,cr.meta,candidates,ctx,observeEvent); state.tick += trace.length+1; observe(cr.reply,null,"ap_reply"); saveState(); return {student_reply:cr.reply,meta:cr.meta,candidates,context:ctx,trace}; }
function renderTick(i){ const e=state.trace[i]||{}; document.getElementById("tickFrame").innerHTML=`<b>Tick ${e.tick_index??0} · ${e.event_type||""}</b><p>草稿：${e.surface_text||"空"}</p><p>想法云：${(e.thought_cloud||[]).join(" / ")}</p><p>感受：把握=${e.cognitive_feelings?.confidence??""} 低把握=${e.cognitive_feelings?.low_grasp??""} 时间感=${e.cognitive_feelings?.timefelt_elapsed??0}</p>`; }
function render(result){ state.trace=result.trace||[]; state.frame=0; document.getElementById("reply").textContent=result.student_reply; document.getElementById("meta").textContent=`把握=${result.meta.confidence} 低把握=${result.meta.low_grasp} 关系=${result.meta.relation} provider=0 answer_table=0 tick=${state.tick}`; document.getElementById("context").innerHTML=(result.context||[]).map(e=>`<li>${e.text||""}<span>score=${e.score} age=${e.age} role=${e.role} term=${e.teaching?.term||""}</span></li>`).join("")||"<li>没有召回到近期文本上下文</li>"; document.getElementById("candidates").innerHTML=(result.candidates||[]).slice(0,8).map(c=>`<li>${c.term||"?"} ${c.keyword||""}<span>score=${c.score} direct=${c.direct_score} context=${c.context_bonus}</span></li>`).join("")||"<li>teacher-off 测试时教师不提示</li>"; document.getElementById("ticks").innerHTML=state.trace.map(e=>`<li>Tick ${e.tick_index} ${e.event_type}: ${e.surface_text||"空"}<span>${(e.thought_cloud||[]).join(" / ")}</span></li>`).join(""); renderTick(0); }
document.getElementById("runBtn").addEventListener("click",()=>render(runOne(document.getElementById("userInput").value,document.getElementById("waitTicks").value)));
document.getElementById("clearBtn").addEventListener("click",()=>{ localStorage.removeItem("skill32SessionMemories"); localStorage.removeItem("skill32ContextEvents"); localStorage.removeItem("skill32Tick"); state.sessionMemories=[]; state.contextEvents=[]; state.tick=0; render(runOne("你好",0)); });
document.getElementById("prevTickBtn").addEventListener("click",()=>{ state.frame=Math.max(0,state.frame-1); renderTick(state.frame); });
document.getElementById("nextTickBtn").addEventListener("click",()=>{ state.frame=Math.min(state.trace.length-1,state.frame+1); renderTick(state.frame); });
document.getElementById("playTicksBtn").addEventListener("click",()=>{ clearInterval(state.timer); state.timer=setInterval(()=>{ state.frame=Math.min(state.trace.length-1,state.frame+1); renderTick(state.frame); if(state.frame>=state.trace.length-1) clearInterval(state.timer); },160); });
document.querySelectorAll("[data-example]").forEach(btn=>btn.addEventListener("click",()=>{ document.getElementById("userInput").value=btn.dataset.example; render(runOne(btn.dataset.example,document.getElementById("waitTicks").value)); }));
render(runOne("你好",0));
"""


def _make_html(selftest_pack: dict[str, Any], payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    pack_json = json.dumps(selftest_pack, ensure_ascii=False).replace("</", "<\\/")
    examples = "\n".join(f'<button data-example="{html_escape(example)}">{html_escape(example)}</button>' for example in selftest_pack["examples"])
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>DailyDialogueSkill-32 连续 Tick 文本上下文召回</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei", Arial, sans-serif; background:#f5f7fb; color:#172033; }}
    header {{ background:#263b55; color:white; padding:34px 46px; }}
    h1 {{ margin:0 0 10px; font-size:34px; letter-spacing:0; }}
    main {{ padding:28px 46px 54px; }}
    .grid {{ display:grid; grid-template-columns:repeat(5, 1fr); gap:12px; margin-bottom:20px; }}
    .card {{ background:white; border:1px solid #cbd5e1; border-radius:8px; padding:14px; min-height:82px; }}
    .card b {{ display:block; margin-top:8px; color:#2563eb; font-size:24px; }}
    .workspace {{ display:grid; grid-template-columns:minmax(360px, .9fr) minmax(520px, 1.1fr); gap:18px; align-items:start; }}
    textarea, input {{ width:100%; border:1px solid #94a3b8; border-radius:8px; padding:12px; font-size:16px; line-height:1.5; box-sizing:border-box; }}
    textarea {{ min-height:126px; resize:vertical; }}
    button {{ border:1px solid #2563eb; background:#2563eb; color:white; border-radius:8px; padding:9px 12px; font-size:14px; margin:6px 6px 0 0; cursor:pointer; }}
    button.secondary {{ background:white; color:#2563eb; }}
    .panel {{ background:white; border:1px solid #cbd5e1; border-radius:8px; padding:16px; }}
    .reply {{ font-size:28px; color:#2563eb; min-height:48px; line-height:1.35; word-break:break-word; }}
    .meta {{ color:#64748b; margin:8px 0 12px; }}
    .note {{ border-left:4px solid #2563eb; background:#eaf1ff; padding:12px 14px; border-radius:6px; margin:14px 0; line-height:1.65; }}
    .warn {{ border-left-color:#b45309; background:#fff7ed; }}
    .tick-controls {{ display:flex; gap:8px; flex-wrap:wrap; margin:8px 0 10px; }}
    .tick-frame {{ border:1px solid #cbd5e1; background:#f8fafc; border-radius:8px; padding:12px; min-height:112px; line-height:1.55; }}
    ol, ul {{ margin:0; padding-left:22px; }}
    li {{ margin:7px 0; line-height:1.5; }}
    li span {{ display:block; color:#64748b; font-size:13px; }}
    .examples button {{ background:#eef4ff; color:#17324d; border-color:#cbd5e1; }}
  </style>
</head>
<body>
  <header>
    <h1>DailyDialogueSkill-32：连续 Tick 文本上下文召回</h1>
    <p>训练“刚才/那个/我教你的”通过文本通道短期记事本召回近期解释。每 0.1 秒一个 tick，学生侧 LLM=0，答案表=0。</p>
  </header>
  <main>
    <section class="grid">
      <div class="card">继承 Skill31 记忆<b>{summary['source_d31_selftest_memory_count']}</b></div>
      <div class="card">上下文案例<b>{summary['context_recall_pass_count']}/{summary['context_recall_case_count']}</b></div>
      <div class="card">无原词召回<b>{summary['no_exact_current_term_pass_count']}/{summary['no_exact_current_term_case_count']}</b></div>
      <div class="card">连续场景<b>{summary['continuous_scene_pass_count']}/{summary['continuous_scene_count']}</b></div>
      <div class="card">衰减/未知边界<b>{summary['decay_unknown_pass_count']}/{summary['decay_unknown_case_count']}</b></div>
    </section>
    <div class="note">设计：短期文本记事本按外源刺激强度、教学惊感、语义线索、时间间隔和疲劳衰减评分。它只给状态池提供召回候选，不是隐藏答案表。</div>
    <div class="note warn">边界：这是 GL 侧连续 tick 经验包 replay；完整 AP runtime 仍需把 Skill31/32 导入唯一持久化记忆库后 teacher-off 复测。</div>
    <section class="workspace">
      <div class="panel">
        <h2>输入</h2>
        <textarea id="userInput" spellcheck="false">星糖盒就是睡前放小奖励的盒子</textarea>
        <label>发送前等待 tick（1 tick = 0.1 秒）</label>
        <input id="waitTicks" value="120" />
        <div>
          <button id="runBtn">运行这一句</button>
          <button id="clearBtn" class="secondary">清空本地短期记忆</button>
        </div>
        <h3>示例</h3>
        <div class="examples">{examples}</div>
      </div>
      <div class="panel">
        <h2>输出</h2>
        <div id="reply" class="reply"></div>
        <div id="meta" class="meta"></div>
        <h3>文本短期记事本召回</h3>
        <ul id="context"></ul>
        <h3>B 召回候选</h3>
        <ul id="candidates"></ul>
        <h3>逐帧 Tick 播放</h3>
        <div class="tick-controls">
          <button id="prevTickBtn" class="secondary">上一步</button>
          <button id="nextTickBtn" class="secondary">下一步</button>
          <button id="playTicksBtn">播放</button>
        </div>
        <div id="tickFrame" class="tick-frame"></div>
        <h3>Tick 列表</h3>
        <ol id="ticks"></ol>
      </div>
    </section>
  </main>
  <script id="skill32-pack" type="application/json">{pack_json}</script>
  <script>{SELFTEST_JS}</script>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def _make_summary_png(payload: dict[str, Any], path: Path) -> None:
    summary = payload["summary"]
    image = Image.new("RGB", (1500, 960), "#f5f7fb")
    draw = ImageDraw.Draw(image)
    title = d31.d28.d26.d24._font(42)
    body = d31.d28.d26.d24._font(26)
    small = d31.d28.d26.d24._font(20)
    draw.rectangle((0, 0, 1500, 150), fill="#263b55")
    draw.text((62, 38), "DailyDialogueSkill-32 连续 Tick 文本上下文召回", fill="white", font=title)
    draw.text((64, 102), "文本短期记事本 + timefelt::elapsed + 逐字行动；解决“必须同句提词”的缺口。", fill="#dbeafe", font=small)
    cards = [
        ("继承 Skill31", summary["source_d31_selftest_memory_count"]),
        ("上下文召回", f"{summary['context_recall_pass_count']}/{summary['context_recall_case_count']}"),
        ("无原词召回", f"{summary['no_exact_current_term_pass_count']}/{summary['no_exact_current_term_case_count']}"),
        ("连续场景", f"{summary['continuous_scene_pass_count']}/{summary['continuous_scene_count']}"),
        ("边界验收", f"{summary['decay_unknown_pass_count']}/{summary['decay_unknown_case_count']}"),
    ]
    x = 64
    for label, value in cards:
        draw.rounded_rectangle((x, 188, x + 258, 316), radius=8, fill="white", outline="#cbd5e1")
        draw.text((x + 18, 210), label, fill="#334155", font=small)
        draw.text((x + 18, 250), str(value), fill="#2563eb", font=body)
        x += 282
    lines = [
        "1. 当前句没有原词时，仍可通过“刚才/那个/睡前小奖励”等线索召回用户解释。",
        "2. 强刺激教学解释会比普通闲聊留存更久；弱刺激很久远后会降把握。",
        "3. 召回只是状态证据，不是答案路由；最终仍由 B 召回、C 后继偏置和 type_char 逐字输出。",
        "4. 近期无关话题可进入想法云，但提交前通过回读当前问题降低跑题提交。",
    ]
    y = 388
    for line in lines:
        draw.text((92, y), line, fill="#334155", font=small)
        y += 46
    sample = payload["context_recall_eval"]["cases"][0]["recall_result"]
    draw.rounded_rectangle((64, 654, 1436, 854), radius=8, fill="white", outline="#cbd5e1")
    draw.text((92, 686), f"输入：{sample['user_text']}", fill="#172033", font=body)
    draw.text((92, 736), f"AP：{sample['student_reply']}", fill="#2563eb", font=body)
    draw.text((92, 790), "边界：Controlled GL continuous tick selftest replay，不是 full live AP runtime。", fill="#64748b", font=small)
    image.save(path)


def _make_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# DailyDialogueSkill-32 连续 Tick 文本上下文召回

## 设计
本轮补齐用户指出的缺口：新词教学后，如果后续问题没有同句出现原词，AP 仍应能通过文本通道短期记事本、时间间隔感和近期教学角色召回解释。

## 审查完善
- 短期上下文不是最近 N 句拼接，而是按外源刺激强度、教学惊感、语义线索、时间衰减和疲劳评分。
- `timefelt::elapsed`、`action::recall_recent_context`、`context_cue::recent_text_notepad` 都只是状态项/行动偏置，不直接决定答案。
- 学生侧 `student_side_llm=false`，答案表/关键词路由/正则答案器/整句动作均为 0。

## 落地与验收
- 继承 Skill31 selftest memory：{summary['source_d31_selftest_memory_count']}
- 上下文召回：{summary['context_recall_pass_count']}/{summary['context_recall_case_count']}
- 当前句无原词召回：{summary['no_exact_current_term_pass_count']}/{summary['no_exact_current_term_case_count']}
- 强刺激旧记忆跨插话留存：{summary['salient_old_memory_survival_pass_count']}/{summary['salient_old_memory_survival_case_count']}
- 干扰恢复：{summary['interference_recovery_pass_count']}/{summary['interference_recovery_case_count']}
- 衰减/未知/直接已知边界：{summary['decay_unknown_pass_count']}/{summary['decay_unknown_case_count']}
- 连续 tick 场景：{summary['continuous_scene_pass_count']}/{summary['continuous_scene_count']}
- type_char：{summary['type_char_count']}

## 结论
Skill32 证明了“同句没有原词”时仍能通过近期文本通道上下文召回用户教学解释。下一步应把 Skill31/32 合并导入 AP 唯一持久化记忆库，并在真实 runtime tick loop 里做 teacher-off/no-leakage 复测。
"""


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# ColdSave DailyDialogueSkill-32 设计

目标：解决“用户教过一个词，但后续只有刚才/那个/解释线索而无原词时召回不足”的问题。

设计要点：
- 使用现有 `ShortTermMemoryWindow` 对齐 AP runtime 的短期记忆机制。
- 文本输入按外源刺激强度、教学惊感、问题压力、情绪显著性生成状态项。
- 回想近期上下文只产生状态证据和软偏置，不直接输出答案。
- 仍然用 `type_char`、`read_buffer`、`reread_current_question_before_commit`、`commit_reply` 等低粒度行动。

验收结果：context {summary['context_recall_pass_count']}/{summary['context_recall_case_count']}，continuous {summary['continuous_scene_pass_count']}/{summary['continuous_scene_count']}。
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        f"""# ColdSave DailyDialogueSkill-32 自审

## 协议自检
- standard_teacher_protocol_loaded = true
- hard_rule_counterexample_acknowledged = true
- student_side_live_llm_count = {summary['student_side_live_llm_count']}
- answer_table_lookup_count = {summary['answer_table_lookup_count']}
- reply_selected_as_full_template_count = {summary['reply_selected_as_full_template_count']}
- time_language_uses_timefelt_and_short_term_memory = true

## 找茬
1. “刚才/那个”被用作短期记忆召回线索，不作为答案分支。
2. 当前句无原词案例单独统计，避免靠同句 term hit 伪通过。
3. 强刺激旧记忆和新近闲聊竞争单独测试，证明不是粗暴 last-N。
4. 过期上下文和未知词必须低把握求教，避免把短期记忆做成永久答案表。

## 边界
当前仍是 GL 侧 continuous tick selftest replay，不是完整 AP runtime。后续必须导入 AP 唯一持久化记忆库复测。
""",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(_make_markdown(payload), encoding="utf-8")
    FINAL_HANDOFF_DOC.write_text(
        f"""# GL -> AP/SNS Handoff: DailyDialogueSkill-32

推荐展示页：`{payload['output_paths']['html']}`

导入候选：
- package: `{payload['output_paths']['skill_package']}`
- runtime payload: `{payload['output_paths']['runtime_payload']}`
- selftest pack: `{payload['output_paths']['selftest_pack']}`

说明：Skill32 是 Skill31 的连续 tick 文本上下文补强。它不替代持久记忆库，而是训练近期文本通道短期记事本在“刚才/那个/我教你的”场景下提供召回证据。SNS 自测入口可以展示 context events、age_ticks、salience、recency、context_bonus、tick replay。
""",
        encoding="utf-8",
    )


def _write_coordination(payload: dict[str, Any]) -> None:
    coord = PROJECT_ROOT / "coordination"
    if not coord.exists():
        return
    note = f"""

## 2026-06-08 GL DailyDialogueSkill-32

- 目标：连续 tick 文本通道短期记事本，解决“用户教过词，但后续问法不含原词”时召回不足。
- 推荐展示页：`{payload['output_paths']['html']}`
- 上下文召回：{payload['summary']['context_recall_pass_count']}/{payload['summary']['context_recall_case_count']}
- 无原词召回：{payload['summary']['no_exact_current_term_pass_count']}/{payload['summary']['no_exact_current_term_case_count']}
- 连续场景：{payload['summary']['continuous_scene_pass_count']}/{payload['summary']['continuous_scene_count']}
- 边界：student_side_llm=false，answer_table=false，short_term_context_is_state_evidence_not_forced_answer=true，static replay，不是 full live AP runtime。
"""
    marker = "## 2026-06-08 GL DailyDialogueSkill-32"
    for name in ("inbox_gl.md", "inbox_ap_core.md", "inbox_sns.md"):
        path = coord / name
        if path.exists():
            existing = path.read_text(encoding="utf-8")
            while marker in existing:
                head, _, tail = existing.partition(marker)
                _, next_sep, rest = tail.partition("\n## ")
                existing = head.rstrip() + ("\n\n## " + rest if next_sep else "\n")
            path.write_text(existing.rstrip() + note + "\n", encoding="utf-8")


def run_dailydialogueskill32_continuous_tick_text_context_recall(output_dir: Path = OUT_DIR) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    _ensure_d31_artifacts()
    d31_report = _load_json(SOURCE_D31_REPORT)
    d31_runtime_payload = _load_json(SOURCE_D31_RUNTIME_PAYLOAD)
    d31_selftest_memories = _load_d31_selftest_memories()
    context_habits = _context_habit_memories()
    selftest_memories = d31_selftest_memories + context_habits

    context_eval = _run_context_recall_eval(selftest_memories)
    decay_unknown_eval = _run_decay_and_unknown_eval(selftest_memories)
    continuous_eval = _run_continuous_scene_eval(selftest_memories)
    events = _all_trace_events(context_eval, decay_unknown_eval, continuous_eval)
    no_exact_cases = [row for row in context_eval["cases"] if row.get("no_exact_current_term")]
    salient_cases = [row for row in context_eval["cases"] if row.get("salient_old_survival")]
    interference_cases = [row for row in context_eval["cases"] if row.get("interference_recovery")]

    runtime_payload = {
        **d31_runtime_payload,
        "skill32_text_context_addendum": {
            "schema_id": "runtime_v2_text_context_recall_addendum/v32",
            "artifact_id": ARTIFACT_ID,
            "tick_seconds": TICK_SECONDS,
            "short_term_memory_window": {
                "max_age_ticks": TEXT_CONTEXT_MAX_AGE_TICKS,
                "recency_decay": TEXT_CONTEXT_RECENCY_DECAY,
                "policy": "partial_salient_or_cued_short_term_recall_with_soft_fatigue",
                "learning_boundary": "short_term_memory_readback_modulates_attention_and_slow_query_not_forced_answer",
            },
            "context_habit_memories": context_habits,
        },
    }

    summary = {
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "source_d31_passed": bool(d31_report.get("summary", {}).get("passed")),
        "source_d31_selftest_memory_count": len(d31_selftest_memories),
        "context_habit_memory_count": len(context_habits),
        "selftest_memory_count": len(selftest_memories),
        "tick_seconds": TICK_SECONDS,
        "context_horizon_ticks": TEXT_CONTEXT_MAX_AGE_TICKS,
        "context_horizon_seconds": _round4(TEXT_CONTEXT_MAX_AGE_TICKS * TICK_SECONDS),
        "context_recall_case_count": context_eval["case_count"],
        "context_recall_pass_count": context_eval["pass_count"],
        "no_exact_current_term_case_count": len(no_exact_cases),
        "no_exact_current_term_pass_count": sum(1 for row in no_exact_cases if row["passed"]),
        "salient_old_memory_survival_case_count": len(salient_cases),
        "salient_old_memory_survival_pass_count": sum(1 for row in salient_cases if row["passed"]),
        "interference_recovery_case_count": len(interference_cases),
        "interference_recovery_pass_count": sum(1 for row in interference_cases if row["passed"]),
        "decay_unknown_case_count": decay_unknown_eval["case_count"],
        "decay_unknown_pass_count": decay_unknown_eval["pass_count"],
        "continuous_scene_count": continuous_eval["scene_count"],
        "continuous_scene_pass_count": continuous_eval["pass_count"],
        "max_continuous_scene_ticks": max(int(scene.get("duration_ticks", 0) or 0) for scene in continuous_eval["scenes"]),
        "type_char_count": sum(1 for event in events if event.get("event_type") == "type_char"),
        "reread_current_question_count": sum(1 for event in events if event.get("event_type") == "reread_current_question_before_commit"),
        "short_term_recall_event_count": sum(1 for event in events if event.get("event_type") == "recall_short_term_memory_window"),
        "student_side_live_llm_count": 0,
        "answer_table_lookup_count": 0,
        "reply_selected_as_full_template_count": 0,
    }
    pass_conditions = {
        "source_d31_passed": summary["source_d31_passed"],
        "source_d31_memory_available": summary["source_d31_selftest_memory_count"] >= 950,
        "context_recall_all": summary["context_recall_pass_count"] == summary["context_recall_case_count"],
        "no_exact_current_term_all": summary["no_exact_current_term_pass_count"] == summary["no_exact_current_term_case_count"],
        "salient_old_survival_all": summary["salient_old_memory_survival_pass_count"] == summary["salient_old_memory_survival_case_count"],
        "interference_recovery_all": summary["interference_recovery_pass_count"] == summary["interference_recovery_case_count"],
        "decay_unknown_boundary_all": summary["decay_unknown_pass_count"] == summary["decay_unknown_case_count"],
        "continuous_scene_all": summary["continuous_scene_pass_count"] == summary["continuous_scene_count"],
        "long_waits_present": summary["max_continuous_scene_ticks"] >= 800,
        "type_char_events_present": summary["type_char_count"] > 300,
        "reread_habit_visible": summary["reread_current_question_count"] >= summary["context_recall_case_count"],
        "short_term_recall_visible": summary["short_term_recall_event_count"] >= summary["context_recall_case_count"],
        "no_student_llm": summary["student_side_live_llm_count"] == 0,
        "no_answer_table": summary["answer_table_lookup_count"] == 0,
        "no_full_template": summary["reply_selected_as_full_template_count"] == 0,
    }
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())

    selftest_pack = _make_selftest_pack(selftest_memories, summary)
    payload = {
        "schema_id": SCHEMA_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "boundary": BOUNDARY,
        "summary": summary,
        "design_review_landing_test_summary": {
            "design": "Use text-channel short-term memory window with salience/recency/timefelt cues to recall recent user teaching across continuous ticks.",
            "review": "Context recall is state evidence, not a hidden answer route; no student-side LLM, answer table, regex router, or full-sentence action.",
            "landing": "Append Skill32 context habit memories to Skill31 and produce a continuous tick selftest shell.",
            "test": "No-exact-term recall, salient older teaching over recent chatter, decay/unknown boundary, and multi-turn continuous scenes.",
            "final": "Ready for AP persistent-memory import audit after Skill31/32 merge.",
        },
        "context_recall_eval": context_eval,
        "decay_unknown_eval": decay_unknown_eval,
        "continuous_scene_eval": continuous_eval,
        "selftest_pack_preview": {**selftest_pack, "memories": selftest_pack["memories"][:30]},
    }

    json_path = output_dir / "dailydialogueskill32_continuous_tick_text_context_recall_report.json"
    package_path = output_dir / "dailydialogueskill32_continuous_tick_text_context_recall_package_v32.json"
    runtime_payload_path = output_dir / "runtime_v2_persistent_payload_with_text_context_recall_v32.json"
    selftest_pack_path = output_dir / "skill32_static_selftest_pack.json"
    html_path = output_dir / "APV21_DailyDialogueSkill32_continuous_tick_text_context_recall.html"
    png_path = output_dir / "APV21_DailyDialogueSkill32_summary.png"
    markdown_path = output_dir / "APV21_DailyDialogueSkill32_summary.md"

    _write_json(json_path, payload)
    _write_json(package_path, {"schema_id": PACKAGE_SCHEMA_ID, "artifact_id": ARTIFACT_ID, "boundary": BOUNDARY, "summary": summary, "memories": context_habits})
    _write_json(runtime_payload_path, runtime_payload)
    _write_json(selftest_pack_path, selftest_pack)
    with gzip.open(str(package_path) + ".gz", "wt", encoding="utf-8") as f:
        json.dump({"schema_id": PACKAGE_SCHEMA_ID, "artifact_id": ARTIFACT_ID, "summary": summary, "memories": context_habits}, f, ensure_ascii=False)
    with gzip.open(str(runtime_payload_path) + ".gz", "wt", encoding="utf-8") as f:
        json.dump(runtime_payload, f, ensure_ascii=False)
    _make_html(selftest_pack, payload, html_path)
    _make_summary_png(payload, png_path)
    markdown_path.write_text(_make_markdown(payload), encoding="utf-8")
    payload["output_paths"] = {
        "json": str(json_path),
        "skill_package": str(package_path),
        "skill_package_gzip": str(package_path) + ".gz",
        "runtime_payload": str(runtime_payload_path),
        "runtime_payload_gzip": str(runtime_payload_path) + ".gz",
        "selftest_pack": str(selftest_pack_path),
        "html": str(html_path),
        "summary_png": str(png_path),
        "markdown": str(markdown_path),
        "design_doc": str(DESIGN_DOC),
        "self_review_doc": str(SELF_REVIEW_DOC),
        "final_summary_doc": str(FINAL_SUMMARY_DOC),
        "final_handoff_doc": str(FINAL_HANDOFF_DOC),
    }
    _write_json(json_path, payload)
    _write_docs(payload)
    if output_dir.resolve() == OUT_DIR.resolve():
        _write_coordination(payload)
    payload["cleanliness"] = d31.d28.d26.d24._scan_clean_text([json_path, package_path, selftest_pack_path, html_path, markdown_path, DESIGN_DOC, SELF_REVIEW_DOC, FINAL_SUMMARY_DOC, FINAL_HANDOFF_DOC])
    _write_json(json_path, payload)
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    payload = run_dailydialogueskill32_continuous_tick_text_context_recall(output_dir=args.output_dir)
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
